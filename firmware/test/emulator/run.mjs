// Runs the real UF2 in the rp2040js emulator with simulated hardware around it:
// 74HC165 key chains, 74HC4051 multiplexers, AS5600 sensors, touch plates, LED chains and a USB host.
// Usage: npm install && npm run bootrom && npm test
import { readFileSync } from 'node:fs';
import { RP2040, SimulationClock, setDeviceAddressPacket, getDescriptorPacket, setDeviceConfigurationPacket } from './lib.mjs';

const [uf2, bootrom] = process.argv.slice(2);
const clock = new SimulationClock();
const mcu = new RP2040(clock);
mcu.logger = { debug() {}, info() {}, warn() {}, error: (c, m) => { throw new Error(`${c}: ${m}`); } };
mcu.loadBootrom(new Uint32Array(readFileSync(bootrom, 'utf8').match(/\b0x[0-9a-f]{8}\b/g).map(Number)));
const file = readFileSync(uf2);
for (let o = 0; o < file.length; o += 512)
  mcu.flash.set(file.subarray(o + 32, o + 32 + file.readUInt32LE(o + 16)), file.readUInt32LE(o + 12) - 0x10000000);
mcu.core.PC = 0x10000000;

let checks = 0, failed = 0;
const check = (ok, what) => { checks++; if (!ok) failed++; console.log(`${ok ? 'ok  ' : 'FAIL'} ${what}`); };
const ms = () => clock.nanos / 1e6;

// ---- keys: 16 bits per board, 1 = released
const LOAD = 3, CLK = 2, words = [0xffff, 0xffff, 0xffff], shift = [0, 0, 0];
const ticks = []; // [start, end] of every scan
const out = () => words.forEach((_, b) => mcu.gpio[8 + b].setInputValue(!!(shift[b] & 0x8000)));
mcu.gpio[LOAD].addListener((s) => { if (s === 0) { shift.splice(0, 3, ...words); out(); ticks.push([clock.nanos, 0]); } });
mcu.gpio[CLK].addListener((s) => { if (s === 1) { for (let b = 0; b < 3; b++) shift[b] = ((shift[b] << 1) | 1) & 0xffff; out(); } });

// ---- knobs: pot[mux][channel] in 12-bit counts, +-2 LSB of noise
const pot = [0, 1, 2].map(() => Array(8).fill(2048));
const addr = () => [0, 1, 2].reduce((a, i) => a | (mcu.gpio[16 + i].outputValue ? 1 << i : 0), 0);
[16, 17, 18].forEach((p) => mcu.gpio[p].addListener(() => { if (ticks.length) ticks.at(-1)[1] = clock.nanos; }));
for (let m = 0; m < 3; m++)
  Object.defineProperty(mcu.adc.channelValues, m, {
    get: () => Math.max(0, Math.min(4095, pot[m][addr()] + Math.floor(Math.random() * 5) - 2)),
  });

// ---- AS5600: realistic 400 kHz timing, 22.5 us per byte
const angle = [100, 3000], present = [true, true];
mcu.i2c.forEach((bus, d) => {
  let reg = 0, first = true, step = 0, next = null;
  const alarm = clock.createAlarm(() => next());
  const later = (us, f) => { next = f; alarm.schedule(us * 1000); };
  bus.onStart = () => later(2.5, () => bus.completeStart());
  bus.onConnect = (a, mode) => { first = mode === 0; step = 0; later(22.5, () => bus.completeConnect(present[d] && a === 0x36)); };
  bus.onWriteByte = (v) => { if (first) { reg = v; first = false; } later(22.5, () => bus.completeWrite(true)); };
  bus.onReadByte = () => { const v = reg === 0x0c ? (step++ ? angle[d] & 255 : (angle[d] >> 8) & 15) : 0xff; later(22.5, () => bus.completeRead(v)); };
  bus.onStop = () => later(2.5, () => bus.completeStop());
});

// The emulator ignores peripheral resets, and i2c_init() relies on them to clear old errors.
const resets = mcu.peripherals[0x4000c], resetWrite = resets.writeUint32.bind(resets);
resets.writeUint32 = (offset, value) => {
  if (offset === 0) mcu.i2c.forEach((bus, d) => {
    if (value & (8 << d)) {
      Object.assign(bus, { abortSource: 0, intRaw: 0, state: 0, busy: false, stop: false, pendingRestart: false, enable: 0 });
      bus.rxFIFO.reset();
      bus.txFIFO.reset();
    }
  });
  resetWrite(offset, value);
};

// ---- PIO: stepped by this script at 8 MHz. Touch plates are RC circuits, LEDs are decoded bit by bit.
mcu.pio.forEach((p) => { p.run = () => {}; });
const charge = [60, 60], rc = [0, 0]; // plate charge time in PIO cycles
const led = [0, 1, 2].map(() => ({ hi: 0, lo: 0, bits: [], frame: null }));
let pioCycle = 0;
function pioStep() {
  pioCycle++;
  for (const p of mcu.pio) {
    for (const m of p.machines) {
      if (!m.enabled) continue;
      if (m.waiting) m.cycles = pioCycle; // the emulator does not idle during delay slots: do it here
      if (m.cycles <= pioCycle) m.step();
    }
    p.checkChangedPins();
  }
  for (let d = 0; d < 2; d++) {
    const pin = 14 + d;
    if (mcu.pio[1].pinDirections & (1 << pin)) rc[d] = 0; else rc[d]++;
    const v = rc[d] > charge[d] + Math.floor(Math.random() * 5);
    if (v !== mcu.gpio[pin].rawInputValue) mcu.gpio[pin].setInputValue(v);
  }
  for (let b = 0; b < 3; b++) {
    const l = led[b];
    if (mcu.pio[0].pinValues & (1 << (11 + b))) { l.hi++; l.lo = 0; }
    else {
      if (l.hi) { l.bits.push(l.hi); l.hi = 0; }
      if (++l.lo > 640 && l.bits.length) { l.frame = l.bits; l.bits = []; } // 80 us pause = latch
    }
  }
}
const pixel = (b, i) => led[b].frame.slice(i * 24, i * 24 + 24).reduce((a, w) => a * 2 + (w > 4 ? 1 : 0), 0);

// ---- USB host
const midi = [];
const status = () => midi.filter((m) => m.b[0] === 0xb2 && m.b[1] === 0x7e).map((m) => m.t.toFixed(0) + ':' + m.b[2]).join(' '); // {t, b: [status, d1, d2]}
let mounted = false, armed = false, hostOpen = true, held = [], descriptor = [], stage = 0;
const usb = mcu.usbCtrl;
usb.onUSBEnabled = () => usb.resetDevice();
usb.onResetReceived = () => { stage = 0; usb.sendSetupPacket(setDeviceAddressPacket(1)); };
const take = (buf) => { for (let i = 0; i + 3 < buf.length; i += 4) midi.push({ t: ms(), b: [...buf.slice(i + 1, i + 4)] }); };
const schedule = usb.endpointWriteAlarms[1].schedule.bind(usb.endpointWriteAlarms[1]);
usb.endpointWriteAlarms[1].schedule = (buf, delay) => (hostOpen ? schedule(buf, delay) : held.push([buf, delay]));
usb.onEndpointWrite = (ep, buf) => {
  if (ep === 1) return take(buf);
  if (ep !== 0) return;
  if (stage === 0) { stage = 1; usb.sendSetupPacket(getDescriptorPacket(2, 9)); }
  else if (stage === 1 && buf.length) { stage = 2; usb.sendSetupPacket(getDescriptorPacket(2, buf[2] | (buf[3] << 8))); descriptor = []; descriptor.size = buf[2] | (buf[3] << 8); }
  else if (stage === 2 && buf.length) { descriptor.push(...buf); if (descriptor.length >= descriptor.size) { stage = 3; usb.sendSetupPacket(setDeviceConfigurationPacket(1)); } }
  else if (stage === 3) { stage = 4; mounted = true; }
};
usb.onEndpointRead = (ep) => { if (ep === 1) armed = true; };
const cin = (s) => s >> 4;
function send(...msgs) {
  if (!armed) run(2, () => armed);
  armed = false;
  usb.endpointReadDone(1, Uint8Array.from(msgs.flatMap((m) => [cin(m[0]), ...m])));
}

// ---- main loop
let pioTime = 0;
function run(duration, until) {
  const end = clock.nanos + duration * 1e6;
  while (clock.nanos < end) {
    if (mcu.core.waiting) clock.tick(Math.min(clock.nanosToNextAlarm || 1000, 1000));
    else clock.tick(mcu.core.executeInstruction() * 8);
    while (pioTime < clock.nanos) { pioStep(); pioTime += 125; }
    if (until && until()) return true;
  }
  return !until;
}
let watchdog = false;
Object.values(mcu.peripherals).find((p) => 'onWatchdogTrigger' in p).onWatchdogTrigger = () => { watchdog = true; };
const since = (n, f) => midi.slice(n).filter((m) => f(m.b));
const cc14 = (n, ch, cc) => {
  const h = since(n, (b) => b[0] === (0xb0 | ch) && b[1] === cc).at(-1), l = since(n, (b) => b[0] === (0xb0 | ch) && b[1] === cc + 32).at(-1);
  return h && l ? h.b[2] * 128 + l.b[2] : -1;
};

// ================================================================ scenario
check(run(400, () => mounted), `USB MIDI device enumerates (${ms().toFixed(0)} ms after power-up)`);
check(descriptor.length === descriptor.size && descriptor[8] === 50, `configuration descriptor ${descriptor.size} bytes, asks for ${descriptor[8] * 2} mA`);
run(120);
let ok = true;
for (const ch of [0, 1]) for (let cc = 1; cc <= 8; cc++) ok &&= cc14(0, ch, cc) === 8192;
for (let cc = 1; cc <= 3; cc++) ok &&= cc14(0, 2, cc) === 8192;
check(ok, '19 knobs and faders report their position, exact centre = 8192');
check(since(0, (b) => b[0] === 0xb2 && b[1] >= 4 && b[1] <= 8).length === 0, 'unused AUX inputs stay silent');
check(since(0, (b) => b[0] === 0xb2 && b[1] === 0x7e).at(-1)?.b[2] === 3, `status message: both jog sensors found (${status()})`);
run(550); // touch baseline
let n = midi.length;
run(200);
check(midi.length === n, 'nothing is sent while nothing moves (200 ms with ADC and touch noise)');

// every key of every board, and nothing else
ok = true;
let worst = 0;
for (let k = 0; k < 14; k++) {
  n = midi.length;
  const t = ms();
  for (let b = 0; b < 3; b++) words[b] = 0xffff & ~(1 << (k < 13 ? k : 15));
  run(9);
  words.fill(0xffff);
  run(9);
  const got = midi.slice(n).map((m) => m.b.join());
  for (let b = 0; b < 3; b++) ok &&= got.includes(`${0x90 | b},${k + 1},127`) && got.includes(`${0x80 | b},${k + 1},0`);
  ok &&= got.length === 6;
  worst = Math.max(worst, midi[n]?.t - t);
}
check(ok, `42 keys and encoder pushes: one Note On + one Note Off each (key to USB: ${worst.toFixed(1)} ms worst)`);

n = midi.length;
for (const ab of [1, 0, 2, 3, 1, 0, 2, 3]) { words[2] = (0xffff & ~0x6000) | ((ab >> 1) << 13) | ((ab & 1) << 14); run(3); }
const enc = since(n, (b) => b[0] === 0xb2 && b[1] === 0x40).reduce((a, m) => a + m.b[2] - 64, 0);
check(enc === 2, `encoder: two clicks clockwise = ${enc} steps`);

words[1] = 0; n = midi.length; run(20); words[1] = 0xffff; run(20);
check(midi.length === n, 'unplugged key board (all zeros) sends nothing');

for (const [m, c, ch, cc] of [[0, 6, 0, 1], [1, 5, 1, 2], [2, 2, 2, 1]]) {
  n = midi.length; pot[m][c] = 4095; run(60); const hi = cc14(n, ch, cc);
  n = midi.length; pot[m][c] = 0; run(60); const lo = cc14(n, ch, cc);
  pot[m][c] = 2048; run(60);
  check(hi === 16383 && lo === 0, `fader ch${ch + 1} CC${cc}: full travel 0..16383, no other control moves: ${since(n, (b) => (b[1] & 31) !== cc && b[1] < 0x40).length === 0}`);
}

// jog: 1/2 turn at 33 rpm speed
n = midi.length;
const steps = 450, t0 = ms();
for (let i = 0; i < steps; i++) { angle[0] = (100 + Math.round((i + 1) * 2.2756)) & 4095; run(1); }
run(10);
const jog = since(n, (b) => b[0] === 0xb0 && b[1] === 0x41);
const total = jog.reduce((a, m) => a + m.b[2] - 64, 0);
check(total === Math.round(steps * 2.2756), `jog at 33.3 rpm: ${total} ticks sent for ${Math.round(steps * 2.2756)} (${(jog.length / (ms() - t0) * 1000).toFixed(0)} messages/s)`);
n = midi.length;
for (let i = 0; i < 40; i++) { angle[1] = (angle[1] - 60) & 4095; run(1); } // hard spin backwards, 14 turns/s, through zero
run(80);
check(since(n, (b) => b[0] === 0xb1 && b[1] === 0x41).reduce((a, m) => a + m.b[2] - 64, 0) === -2400, 'fast backspin through zero: no tick lost');

n = midi.length; let t = ms(); charge[0] = 110; run(40);
const on = since(n, (b) => b.join() === '144,32,127')[0];
n = midi.length; charge[0] = 60; run(60);
check(on && since(n, (b) => b.join() === '128,32,0').length === 1, `jog touch on and off (${(on?.t - t).toFixed(0)} ms)`);

// LEDs
send([0x90, 1, 0x30], [0x92, 13, 0x03], [0xb2, 0x7d, 127]);
run(40);
check(led.every((l) => l.frame?.length === 312), '39 LEDs refreshed, 24 bits each');
check(pixel(0, 0) === 0x00ff00 && pixel(2, 11) === 0x0000ff && pixel(1, 0) === 0, 'right colour on the right key (GRB order)');
const w = new Set(led.flatMap((l) => l.frame));
check([...w].sort().join() === '3,6', `LED pulse widths: ${[...w].sort().map((x) => x * 125).join(' / ')} ns`);
send(...Array.from({ length: 13 }, (_, i) => [0x90, i + 1, 0x3f]));
run(3);
send(...Array.from({ length: 13 }, (_, i) => [0x91, i + 1, 0x3f]));
run(3);
send(...Array.from({ length: 13 }, (_, i) => [0x92, i + 1, 0x3f]));
run(40);
let sum = 0;
for (let b = 0; b < 3; b++) for (let i = 0; i < 13; i++) for (let s = 0; s < 24; s += 8) sum += (pixel(b, i) >> s) & 255;
check(sum * 12 / 255 + 39 <= 180, `all LEDs white at full brightness: limited to ${(sum * 12 / 255 + 39).toFixed(0)} mA`);

// PC stops reading for 300 ms while everything moves, then comes back
hostOpen = false;
for (let i = 0; i < 300; i++) { pot[0][6] = 1000 + i * 5; angle[0] = (angle[0] + 9) & 4095; if (i === 100) words[0] = 0xffff & ~4; run(1); }
hostOpen = true; n = midi.length;
held.splice(0).forEach((h) => schedule(...h));
run(120);
const key = since(0, (b) => (b[0] & 0xef) === 0x80 && b[1] === 3).at(-1);
const v = cc14(0, 0, 1);
check(key.b[0] === 0x90, 'stalled PC: held key is known after recovery');
check(Math.abs(v - (2495 * 16 - 500) * 16383 / 64520) < 40, `stalled PC: fader ends at the right value (${v})`);
words[0] = 0xffff; run(20);

// sensor unplugged and plugged again
present[0] = false; run(40); n = midi.length;
send([0xb2, 0x7f, 1]); run(150);
check(since(n, (b) => b[0] === 0xb2 && b[1] === 0x7e).at(-1)?.b[2] === 2, 'jog A cable out: reported, everything else alive');
check([1, 2, 3, 4, 5, 6, 7, 8].every((cc) => cc14(n, 0, cc) >= 0), 'sync request: every position sent again');
present[0] = true; run(2100); n = midi.length;
for (let i = 0; i < 50; i++) { angle[0] = (angle[0] + 10) & 4095; run(1); }
check(since(n, (b) => b[0] === 0xb0 && b[1] === 0x41).length > 10, `jog A cable back in: works again without reset (${status()})`);

// timing over the whole run
const gaps = ticks.slice(100).map((x, i, a) => (i ? x[0] - a[i - 1][0] : 1e6) / 1000), busy = ticks.slice(100, -1).map((x) => (x[1] - x[0]) / 1000).filter((x) => x > 0);
gaps.sort((a, b) => a - b); busy.sort((a, b) => a - b);
console.log(`     scan period: median ${gaps[gaps.length >> 1].toFixed(0)} us, worst ${gaps.at(-1).toFixed(0)} us over ${gaps.length} scans; scan + ADC work: median ${busy[busy.length >> 1].toFixed(0)} us, worst ${busy.at(-1).toFixed(0)} us`);
check(gaps.at(-1) < 2000, 'no scan is ever late by more than 1 ms');
check(!watchdog, 'watchdog never fired');
console.log(`${checks} checks, ${failed} failed, ${(ms() / 1000).toFixed(1)} s simulated`);
process.exit(failed ? 1 : 0);
