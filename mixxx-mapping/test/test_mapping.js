// Runs the mapping against a fake Mixxx. Usage: node test/test_mapping.js
// Control names below were checked against the Mixxx 2.5 and 2.6 sources; an unknown name fails the test.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const assert = require("assert");

const KNOWN = [
    [/^\[Channel[12]\]$/, /^(play|play_indicator|end_of_track|cue_default|cue_indicator|start_stop|reverseroll|sync_enabled|beatsync|loop_enabled|reloop_toggle|beatloop_activate|beatloop_[\d.]+_enabled|beatlooproll_[\d.]+_activate|loop_double|loop_halve|beatjump_forward|beatjump_backward|beatjump_\d+_(forward|backward)|hotcue_[1-8]_(activate|clear|status|color)|keylock|quantize|slip_enabled|beats_translate_curpos|pitch_up|pitch_down|reset_key|rate|rate_dir|rateRange|volume|pregain|playposition|jog|track_loaded|LoadSelectedTrack|pfl)$/],
    [/^\[Sampler[1-4]\]$/, /^(play|play_indicator|track_loaded|LoadSelectedTrack|cue_gotoandplay|stop|eject)$/],
    [/^\[EqualizerRack1_\[Channel[12]\]_Effect1\]$/, /^parameter[123]$/],
    [/^\[QuickEffectRack1_\[Channel[12]\]\]$/, /^super1$/],
    [/^\[EffectRack1_EffectUnit[12]\]$/, /^(mix|group_\[Channel[12]\]_enable)$/],
    [/^\[EffectRack1_EffectUnit[12]_Effect[12]\]$/, /^(enabled|next_effect)$/],
    [/^\[Library\]$/, /^(MoveVertical|MoveFocusForward|MoveFocusBackward|GoToItem)$/],
    [/^\[Master\]$/, /^(crossfader|gain|headMix)$/],
];

function start(settings = {}) {
    const values = {"[Channel1]rate_dir": -1, "[Channel2]rate_dir": -1, "[Channel1]rateRange": 0.08};
    const log = [], sent = [], handlers = {}, connections = {}, timers = [], scratch = {}, warnings = [], takeover = [];
    const id = (g, c) => {
        assert(KNOWN.some(([group, control]) => group.test(g) && control.test(c)), `unknown control ${g},${c}`);
        return g + c;
    };
    const set = (g, c, v) => {
        assert(Number.isFinite(v), `${g},${c} = ${v}`);
        const k = id(g, c), changed = (values[k] || 0) !== v;
        values[k] = v;
        log.push([c, v, g]);
        if (changed) { (connections[k] || []).forEach(f => f(v, g, c)); }
    };
    const engine = {
        getSetting: n => settings[n],
        getValue: (g, c) => values[id(g, c)] || 0,
        setValue: set,
        setParameter: (g, c, v) => { assert(v >= 0 && v <= 1); set(g, c, v); },
        softTakeover: (g, c) => { id(g, c); takeover.push(g + c); },
        beginTimer: (_ms, f, once) => { assert(once); timers.push(f); },
        makeConnection: (g, c, f) => {
            (connections[id(g, c)] = connections[id(g, c)] || []).push(f);
            return {trigger: () => f(values[g + c] || 0, g, c)};
        },
        scratchEnable: (deck, ticks, rpm) => { assert(ticks === 4096 && Math.abs(rpm - 33.333) < 0.01); scratch[deck] = 0; },
        scratchTick: (deck, n) => { assert(Number.isInteger(n) && deck in scratch); scratch[deck] += n; },
        scratchDisable: deck => { delete scratch[deck]; },
    };
    const midi = {
        sendShortMsg: (...m) => { assert(m.length === 3 && m[0] >= 0x80 && m[0] <= 0xFF && m.slice(1).every(b => Number.isInteger(b) && b >= 0 && b <= 127), `bad message ${m}`); sent.push(m); },
        makeInputHandler: (s, c, f) => { const k = s << 8 | c; assert(!handlers[k], "bound twice"); handlers[k] = f; },
    };
    const context = vm.createContext({engine, midi, console: {warn: m => warnings.push(m), log() {}}});
    vm.runInContext(fs.readFileSync(path.join(__dirname, "../DJ_DIY-scripts.js"), "utf8"), context);
    vm.runInContext("DJ_DIY.init()", context);
    const input = (s, c, v) => { assert(handlers[s << 8 | c], `no handler for ${s.toString(16)} ${c}`); handlers[s << 8 | c](s & 15, c, v, s); };
    const press = (ch, k) => input(0x90 + ch, k, 127), release = (ch, k) => input(0x80 + ch, k, 0);
    return {
        values, log, sent, handlers, timers, scratch, warnings, takeover, input, press, release, set,
        tap: (ch, k) => { press(ch, k); release(ch, k); },
        knob: (ch, cc, v) => { input(0xB0 + ch, cc, v >> 7); input(0xB0 + ch, cc + 32, v & 127); },
        get: (g, c) => values[id(g, c)] || 0,
        led: (ch, k) => (sent.filter(m => m[0] === 0x90 + ch && m[1] === k).pop() || [])[2],
        shutdown: () => vm.runInContext("DJ_DIY.shutdown()", context),
    };
}

const A = "[Channel1]", B = "[Channel2]";
const tests = {
    "init lights the table and asks for positions"() {
        const t = start();
        assert.deepStrictEqual([...t.sent.pop()], [0xB2, 0x7F, 1]);
        assert.deepStrictEqual([...t.sent[0]], [0xB2, 0x7D, 64]);
        for (let ch = 0; ch < 2; ch++) { [1, 2, 3, 12, 13].forEach(k => assert(t.led(ch, k) > 0)); }
        for (let k = 1; k <= 13; k++) { assert(t.led(2, k) > 0, `mixer key ${k} dark`); }
        t.timers.forEach(f => f());
        assert.strictEqual(t.takeover.length, 4);
        assert(t.get("[EffectRack1_EffectUnit1]", `group_${A}_enable`) === 1 && t.get("[EffectRack1_EffectUnit1]", `group_${B}_enable`) === 0);
    },
    "every message of the firmware has a handler"() {
        const t = start();
        for (let ch = 0; ch < 3; ch++) {
            for (let k = 1; k <= 14; k++) { t.tap(ch, k); }
            for (let cc = 1; cc <= (ch < 2 ? 8 : 3); cc++) { [0, 1, 8191, 8192, 8193, 16383].forEach(v => t.knob(ch, cc, v)); }
            [1, 127, 63, 65].forEach(v => t.input(0xB0 + ch, 0x40, v));
            if (ch < 2) { t.tap(ch, 0x20); t.input(0xB0 + ch, 0x41, 60); }
        }
        t.input(0xB2, 0x7E, 1);
        assert.strictEqual(t.warnings.length, 1);
    },
    "knobs: ends and exact centre"() {
        const t = start();
        for (const [v, want] of [[0, 0], [8192, 0.5], [16383, 1]]) {
            t.knob(0, 6, v); assert.strictEqual(t.get(`[EqualizerRack1_${A}_Effect1]`, "parameter1"), want);
            t.knob(2, 1, v); assert.strictEqual(t.get("[Master]", "crossfader"), want);
        }
    },
    "tempo fader direction does not depend on the Mixxx preference"() {
        for (const dir of [-1, 1]) for (const invert of [false, true]) {
            const t = start({tempoInvert: invert});
            t.set(A, "rate_dir", dir);
            t.knob(0, 1, 16383);
            assert.strictEqual(t.get(A, "rate") * dir, invert ? -1 : 1);
            t.knob(0, 1, 8192);
            assert(t.get(A, "rate") === 0 || Object.is(t.get(A, "rate"), -0));
        }
    },
    "play, cue, reverse"() {
        const t = start();
        t.tap(0, 13); assert.strictEqual(t.get(A, "play"), 1);
        t.tap(0, 13); assert.strictEqual(t.get(A, "play"), 0);
        t.press(1, 12); assert.strictEqual(t.get(B, "cue_default"), 1);
        t.release(1, 12); assert.strictEqual(t.get(B, "cue_default"), 0);
        t.press(0, 1); t.press(0, 13); t.release(0, 1);
        assert(t.get(A, "reverseroll") === 1 && t.get(A, "play") === 0);
        t.release(0, 13); assert.strictEqual(t.get(A, "reverseroll"), 0); // shift released first: still ends
    },
    "pads in the four modes, release always ends a hold"() {
        const t = start();
        t.press(0, 4); assert.strictEqual(t.get(A, "hotcue_1_activate"), 1);
        t.press(0, 2); t.press(0, 5); t.release(0, 5); t.release(0, 2); // choose ROLL while pad 1 is held
        t.release(0, 4); assert.strictEqual(t.get(A, "hotcue_1_activate"), 0);
        t.press(0, 6); assert.strictEqual(t.get(A, "beatlooproll_0.5_activate"), 1);
        t.release(0, 6); assert.strictEqual(t.get(A, "beatlooproll_0.5_activate"), 0);
        t.tap(0, 2); t.log.length = 0; t.tap(0, 11);
        assert.strictEqual(t.log[0][0], "beatjump_16_forward");
        t.tap(0, 2); t.tap(0, 4); assert.strictEqual(t.get(A, "keylock"), 1);
        t.tap(0, 11); assert.strictEqual(t.get(A, "rateRange"), 0.16);
        t.tap(0, 2); t.press(0, 1); t.log.length = 0; t.tap(0, 4);
        assert.strictEqual(t.log[0][0], "hotcue_1_clear");
    },
    "jog: scratch, nudge, search, never stuck"() {
        const t = start();
        t.input(0xB0, 0x41, 70); assert(t.get(A, "jog") > 0 && !(1 in t.scratch));
        t.press(0, 0x20); t.input(0xB0, 0x41, 127); t.input(0xB0, 0x41, 1);
        assert.strictEqual(t.scratch[1], 0);
        t.press(0, 1); t.input(0xB0, 0x41, 74); assert.strictEqual(t.scratch[1], 10); // shift during a scratch changes nothing
        t.release(0, 0x20); assert(!(1 in t.scratch));
        t.press(0, 0x20); t.input(0xB0, 0x41, 127); assert(t.get(A, "playposition") > 0 && !(1 in t.scratch));
        t.release(0, 0x20); t.release(0, 1);
        const u = start({jogTouch: false});
        u.press(1, 0x20); assert(!(2 in u.scratch));
        u.press(1, 1); assert(2 in u.scratch); u.release(1, 1); assert(!(2 in u.scratch));
    },
    "load protection"() {
        const t = start();
        t.tap(0, 13); t.log.length = 0;
        t.tap(2, 1); assert(!t.log.some(l => l[0] === "LoadSelectedTrack"));
        t.press(1, 1); t.tap(2, 1); assert(t.log.some(l => l[0] === "LoadSelectedTrack" && l[2] === A));
    },
    "loops and library encoder"() {
        const t = start();
        t.input(0xB0, 0x40, 66); assert.strictEqual(t.log.filter(l => l[0] === "loop_double" && l[1] === 1).length, 2);
        t.input(0xB2, 0x40, 62); assert.strictEqual(t.get("[Library]", "MoveVertical"), -2);
        t.press(0, 1); t.input(0xB2, 0x40, 65); assert.strictEqual(t.get("[Library]", "MoveVertical"), 10);
    },
    "LED feedback follows Mixxx, repeats are not sent"() {
        const t = start();
        t.set(A, "hotcue_3_color", 0xFF0000); t.set(A, "hotcue_3_status", 1);
        assert.strictEqual(t.led(0, 6), 0b110000);
        t.set(A, "play_indicator", 1); assert.strictEqual(t.led(0, 13), 0b001100);
        t.set(A, "end_of_track", 1); assert.strictEqual(t.led(0, 13), 0b1110000);
        const n = t.sent.length; t.set(A, "end_of_track", 1); t.press(0, 2); t.release(0, 2);
        assert(t.sent.length - n < 25);
        t.shutdown(); assert.strictEqual(t.led(0, 13), 0);
    },
    "random session: 200 000 messages, everything released at the end"() {
        const t = start();
        let seed = 7;
        const rnd = n => (seed = (seed * 48271) % 2147483647) % n;
        const down = new Set();
        for (let i = 0; i < 200000; i++) {
            const ch = rnd(3), what = rnd(10);
            if (what < 5) {
                const k = rnd(ch < 2 ? 15 : 14) + 1, note = k === 15 ? 0x20 : k, key = ch * 256 + note;
                if (down.delete(key)) { t.release(ch, note); } else { down.add(key); t.press(ch, note); }
            } else if (what < 7) { t.knob(ch, rnd(ch < 2 ? 8 : 3) + 1, rnd(16384)); } else if (ch < 2 && what < 9) { t.input(0xB0 + ch, 0x41, rnd(127) + 1); } else { t.input(0xB0 + ch, 0x40, rnd(127) + 1); }
            if (i % 1000 === 0) { t.log.length = 0; t.sent.length = 0; }
        }
        down.forEach(key => t.release(key >> 8, key & 255));
        assert.strictEqual(Object.keys(t.scratch).length, 0);
        Object.keys(t.values).filter(k => /_activate$|reverseroll|cue_default/.test(k)).forEach(k => assert.strictEqual(t.values[k], 0, k));
    },
};

let failed = 0;
for (const [name, test] of Object.entries(tests)) {
    try { test(); console.log("ok   " + name); } catch (e) { failed++; console.log(`FAIL ${name}\n     ${e.message}`); }
}
console.log(`${Object.keys(tests).length} tests, ${failed} failed`);
process.exit(failed ? 1 : 0);
