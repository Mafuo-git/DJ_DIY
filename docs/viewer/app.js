// Interactive viewer of the DJ_DIY controller. Units: mm, Z up, origin = front left corner of deck A.
(() => {
'use strict';
const $ = id => document.getElementById(id);
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
let lang = (navigator.language || 'en').toLowerCase().startsWith('fr') ? 1 : 0;
const t = pair => pair[lang];
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const num = (v, d = 0) => v.toLocaleString(lang ? 'fr-FR' : 'en-GB', { minimumFractionDigits: d, maximumFractionDigits: d });

const state = {
  tab: 0, explode: 0, mods: 'AMB', off: new Set(), ghostShell: false, byFunction: false,
  hidden: new Set(), alone: null, selected: null, step: 0, demo: 'jog', section: null, playing: false,
  cut: { x: { on: false, v: 255, flip: false }, y: { on: false, v: 135, flip: false }, z: { on: false, v: -13, flip: false } },
  tags: []
};
const RANGE = { x: [-1, 511], y: [-1, 271], z: [-52, 24] };
let scene, camera, renderer, controls, root, items = [], wires = [], dirty = true, draws = 0;

/* ---------- loading ---------- */
async function loadData() {
  if (location.protocol === 'file:') {
    await new Promise((ok, ko) => document.head.append(el('script', { src: 'data.js', onload: ok, onerror: ko })));
    return window.DJ_DATA;
  }
  const r = await fetch('data.js');
  if (!r.ok) throw new Error('HTTP ' + r.status);
  const TOTAL = 2470000; // size of data.js: the header is unreliable when the server compresses
  const reader = r.body.getReader(), parts = []; let got = 0;
  for (;;) {
    const { done, value } = await reader.read(); if (done) break;
    parts.push(value); got += value.length; $('bar').value = Math.min(1, got / TOTAL);
    $('loadText').textContent = `${t(TEXT.loading)}: ${num(got / 1e6, 1)} / ${num(Math.max(got, TOTAL) / 1e6, 1)} MB`;
  }
  const s = await new Blob(parts).text();
  return JSON.parse(s.slice(s.indexOf('=') + 1, s.lastIndexOf(';')));
}
async function unzip(b64) {
  const bin = atob(b64), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
  return new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
}

/* ---------- materials ---------- */
// name: [linear r, g, b, roughness, metalness]
const MAT = {
  shell: [.05, .053, .06, .55, 0], grip: [.028, .028, .031, .5, 0], orange: [.75, .19, .02, .5, 0], ink: [.8, .8, .78, .6, 0], steel: [.6, .61, .63, .3, .85], inox: [.68, .69, .7, .24, .85],
  tin: [.7, .7, .68, .35, .85], gold: [.9, .62, .25, .3, .85], brass: [.78, .5, .16, .32, .85], alu_shaft: [.72, .72, .74, .32, .85], black_pl: [.022, .022, .025, .42, 0], white_pl: [.8, .8, .77, .45, 0], green_pl: [.02, .2, .09, .45, 0],
  bolt_black: [.03, .03, .03, .4, .5], nylon: [.7, .74, .85, .45, 0], rubber: [.02, .02, .022, .8, 0], ic: [.022, .022, .025, .5, 0], ic_mark: [.3, .3, .3, .6, 0], smd: [.32, .22, .15, .5, 0], silk: [.85, .85, .85, .6, 0], hole: [.004, .004, .004, .9, 0],
  sw_low: [.025, .025, .028, .45, 0], sw_up: [.05, .05, .055, .4, 0], sw_stem: [.6, .025, .025, .4, 0], pcb_pico: [.012, .16, .06, .4, 0], pcb_purple: [.09, .02, .2, .4, 0], pcb_blue: [.01, .05, .25, .4, 0], pcb_red: [.32, .015, .02, .4, 0],
  led_g: [.2, 1, .3, .4, 0], tape: [.72, .73, .75, .36, .8], fr4: [.28, .25, .12, .6, 0],
  red: [.5, .01, .01, .5, 0], yellow: [.75, .45, .02, .5, 0], green: [.02, .28, .05, .5, 0], blue: [.02, .08, .5, .5, 0], white: [.7, .7, .68, .5, 0], grey: [.33, .33, .34, .5, 0], black: [.016, .016, .018, .5, 0], ribbon: [1, 1, 1, .55, 0]
};
const planes = [], anyCut = { value: 0 }, cache = new Map(), textures = {};
function material(kind, name, led, look, own = '') {
  const key = [kind, name, led || '', look, state.byFunction ? 1 : 0, own].join('|');
  if (cache.has(key)) return cache.get(key);
  const [r, g, b, rough, metal] = MAT[name] || MAT.ink, fn = new THREE.Color(KINDS[kind][0]);
  const m = new THREE.MeshStandardMaterial({ roughness: rough, metalness: metal, side: THREE.DoubleSide, clippingPlanes: planes });
  m.color.setRGB(r, g, b);
  const cutColour = fn.clone().lerp(m.color, name === 'shell' || name === 'grip' ? 0 : .3);
  if (textures[name]) { m.map = textures[name]; m.color.set('#fff'); }
  if (led && (name === 'cap' || name === 'legend')) {
    m.color.setRGB(...(name === 'legend' ? [.9, .9, .9] : led.map(c => .05 + .42 * c))); m.roughness = .5;
    m.emissive.setRGB(...led.map(c => name === 'legend' ? .35 + .65 * c : c)); m.emissiveIntensity = name === 'legend' ? 1 : .2;
  }
  if (name === 'led_g') { m.emissive.set('#25ff55'); m.emissiveIntensity = .8; }
  if (state.byFunction && name !== 'ink' && name !== 'legend') { m.color.copy(fn).lerp(new THREE.Color().setRGB(r, g, b), .15); m.metalness = 0; m.map = null; m.emissiveIntensity = 0; }
  if (name === 'ribbon') m.vertexColors = true;
  if (look === 'ghost') { m.transparent = true; m.opacity = .09; m.depthWrite = false; }
  if (look === 'pick') { m.emissive.set('#0a86c0'); m.emissiveIntensity = .55; }
  // A closed solid opened by a cutting plane shows its inner faces: painting them flat and hatched looks like cut material.
  m.onBeforeCompile = s => {
    s.uniforms.uCutColour = { value: cutColour.clone().convertLinearToSRGB() }; s.uniforms.uAnyCut = anyCut;
    s.fragmentShader = 'uniform vec3 uCutColour; uniform float uAnyCut;\n' + s.fragmentShader.replace(/}\s*$/, `
      gl_FragDepth = gl_FragCoord.z;
      if (uAnyCut > .5 && !gl_FrontFacing) {
        float stripe = step(.72, fract((gl_FragCoord.x + gl_FragCoord.y) / 11.));
        gl_FragColor.rgb = uCutColour * (1. - .22 * stripe); gl_FragDepth -= 1e-5;
      }
    }`);
  };
  m.customProgramCacheKey = () => 'cut';
  cache.set(key, m); return m;
}

/* ---------- scene ---------- */
async function build(D) {
  const buf = await unzip(D.geo), parts = {};
  for (const [n, v] of Object.entries(D.wm)) MAT[n] = [...v.map(c => Math.pow(c, 2.2)), .4, n.includes('PIN') ? .8 : 0];
  for (const [n, url] of Object.entries(D.tex)) {
    const img = new Image(); img.src = url; await img.decode();
    const tx = new THREE.Texture(img); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 8; tx.needsUpdate = true; textures[n] = tx;
  }
  for (const [name, p] of Object.entries(D.parts)) parts[name] = p.g.map(([mat, oq, nv, on, oi, ni, big]) => {
    const q = new Uint16Array(buf, oq, nv * 3), nn = new Int8Array(buf, on, nv * 3), pos = new Float32Array(nv * 3), nor = new Float32Array(nv * 3);
    for (let i = 0; i < nv * 3; i++) { pos[i] = q[i] * p.s + p.o[i % 3]; nor[i] = nn[i] / 127; }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
    g.setIndex(new THREE.BufferAttribute(big ? new Uint32Array(buf, oi, ni) : new Uint16Array(buf, oi, ni), 1));
    if (mat.startsWith('tx_')) {
      const size = p.b[1][0], uv = new Float32Array(nv * 2), W = mat.includes('key') ? 96 : 100;
      for (let i = 0; i < nv; i++) { uv[2 * i] = pos[3 * i] / W; uv[2 * i + 1] = pos[3 * i + 1] / W; }
      g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    }
    g.computeBoundingSphere(); return { mat, g };
  });
  scene = new THREE.Scene(); root = new THREE.Group(); scene.add(root);
  for (const d of D.items) {
    const o = new THREE.Group(); root.add(o);
    const it = { d, k: d.k, mod: d.m, o, meshes: [], ex: 0, from: 0, shift: [0, 0, 0], spin: 0, own: d.n === 'PLAY' && d.m === 'A' && d.k === 'cap' ? 'play' : '' };
    for (const { mat, g } of parts[d.p]) { const m = new THREE.Mesh(g); m.userData.it = it; m.userData.mat = mat; o.add(m); it.meshes.push(m); }
    items.push(it);
  }
  for (const w of D.wires) {
    const pts = w.pts.map(p => new THREE.Vector3(...p)), curve = new THREE.CatmullRomCurve3(pts, false, 'centripetal');
    const g = w.flat ? ribbonGeometry(curve) : new THREE.TubeGeometry(curve, pts.length * 9, w.r, w.out ? 12 : 7);
    const o = new THREE.Group(), m = new THREE.Mesh(g); o.add(m); root.add(o); g.computeBoundingSphere();
    const mid = pts[pts.length - 1].x, mod = mid < 170 ? 'A' : mid > 340 ? 'B' : 'M';
    const it = { d: { k: w.k, u: w.u, m: mod, s: 14, e: [0, 0, 0], t: [0, 0, 0], rz: 0, rx: 0 }, k: w.k, mod, o, wire: true, out: w.out, meshes: [m], ex: 0, from: 0, shift: [0, 0, 0], spin: 0, own: '' };
    m.userData.it = it; m.userData.mat = w.flat ? 'ribbon' : w.c; items.push(it); wires.push(it);
  }
  routes = makeRoutes(D.paths);
}
function ribbonGeometry(curve) {
  const N = 90, pos = [], col = [], idx = [], up = new THREE.Vector3(0, 0, 1); let side = new THREE.Vector3(1, 0, 0);
  for (let i = 0; i <= N; i++) {
    const p = curve.getPointAt(i / N), tan = curve.getTangentAt(i / N), want = new THREE.Vector3().crossVectors(tan, up);
    if (want.length() > .45 && i < N - 4) { want.normalize(); if (want.dot(side) < 0) want.negate(); side.lerp(want, .22).normalize(); }
    else if (i >= N - 12) side.lerp(new THREE.Vector3(Math.sign(side.x) || 1, 0, 0), .3).normalize();
    const nor = new THREE.Vector3().crossVectors(side, tan).normalize();
    for (let k = 0; k < 10; k++) for (const e of [[-.5, 0], [0, .5], [.5, 0], [0, -.5]]) {
      const v = p.clone().addScaledVector(side, (k - 4.5 + e[0]) * 1.27).addScaledVector(nor, e[1] * .9);
      pos.push(v.x, v.y, v.z); col.push(...(k === 0 ? [.55, .02, .02] : [.38, .39, .4]));
    }
    if (i) for (let k = 0; k < 10; k++) for (let e = 0; e < 4; e++) {
      const a = (i - 1) * 40 + k * 4 + e, b = (i - 1) * 40 + k * 4 + (e + 1) % 4; idx.push(a, b, a + 40, b, b + 40, a + 40);
    }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
}

/* ---------- what is shown, and how ---------- */
const layerOf = {}; LAYERS.forEach(([id, , kinds]) => kinds.forEach(k => layerOf[k] = id));
// entries: 'kind', 'kind:module' or 'wire:name'
const inList = (list, it) => list.some(e => { const [k, m] = e.split(':'); return k === 'wire' ? m === it.d.u : k === it.k && (!m || m === it.mod); });
function refresh() {
  const asm = state.tab === 2 ? STEPS[state.step] : null, demo = state.tab === 3 ? DEMOS[state.demo] : null, sec = SECTIONS[state.section];
  const mods = asm ? asm.mods : state.mods || 'AMB', apart = !asm && !demo && state.explode > .02;
  for (const it of items) {
    let show = mods.includes(it.mod) || (it.k === 'm3join' && mods === 'AMB') || (demo && it.wire), look = 'plain';
    if (it.k === 'm3join' && mods.length < 3) show = false;
    if (it.wire && mods === 'M' && (it.k === 'ribbon' && it.mod !== 'M')) show = true;
    if (asm) { if (it.d.s > state.step + 1) show = false; if (asm.ghost && it.d.s <= state.step && inList(asm.ghost, it)) look = 'ghost'; }
    else {
      if (state.off.has(layerOf[it.k])) show = false;
      if (sec && sec.hide && sec.hide.includes(it.k)) show = false;
      if (state.ghostShell && layerOf[it.k] === 'shell') look = 'ghost';
    }
    if (demo && demo.keep) { if (!inList(demo.keep, it)) look = 'ghost'; if (look === 'ghost' && (it.wire || !['top', 'bottom', 'platter'].includes(it.k))) show = false; }
    if (it.wire && apart) show = false;
    if (it.out && !(demo && demo.route)) show = false;
    if (state.hidden.has(it)) show = false;
    if (state.alone && it !== state.alone) { if (it.wire) show = false; look = 'ghost'; }
    if (it === state.selected) look = 'pick';
    it.o.visible = !!show; it.look = look;
    for (const m of it.meshes) { m.material = material(it.k, m.userData.mat, it.d.led, look, it.own); m.renderOrder = look === 'ghost' ? 2 : 0; }
  }
  updatePlanes(); place(); dirty = true;
}
function updatePlanes() {
  planes.length = 0;
  const N = { x: [-1, 0, 0], y: [0, 1, 0], z: [0, 0, -1] };
  for (const a of 'xyz') { const c = state.cut[a]; if (!c.on) continue; const n = new THREE.Vector3(...N[a]).multiplyScalar(c.flip ? -1 : 1); planes.push(new THREE.Plane(n, -n[a] * c.v)); }
  anyCut.value = planes.length ? 1 : 0; dirty = true;
}
const rotZ = new THREE.Quaternion(), rotX = new THREE.Quaternion(), Z = new THREE.Vector3(0, 0, 1), X = new THREE.Vector3(1, 0, 0);
function place() {
  const spread = { A: -70, M: 0, B: 70 };
  for (const it of items) {
    const d = it.d, e = it.ex, apart = state.tab === 2 ? 0 : Math.min(1, state.explode * 1.6);
    it.o.position.set(d.t[0] + e * d.e[0] + spread[it.mod] * apart + it.shift[0], d.t[1] + e * d.e[1] + it.shift[1], d.t[2] + e * d.e[2] + it.shift[2]);
    rotZ.setFromAxisAngle(Z, d.rz * Math.PI / 180 + it.spin); rotX.setFromAxisAngle(X, d.rx * Math.PI / 180); it.o.quaternion.copy(rotZ).multiply(rotX);
  }
  dirty = true;
}
function setExplode(v) {
  if (draws) { const k = (1 + v * .55) / (1 + state.explode * .55); camera.position.sub(controls.target).multiplyScalar(k).add(controls.target); fly = null; }
  state.explode = v; for (const it of items) it.ex = v; refresh(); }

/* ---------- camera ---------- */
let fly = null;
function goTo(at, r, look) {
  const dir = new THREE.Vector3(...look).normalize(), half = camera.fov * Math.PI / 360, a = camera.aspect;
  const dist = r / Math.sin(Math.atan(Math.tan(half) * Math.min(1, a))) * (a < 1 ? 1 : .93);
  const target = new THREE.Vector3(...at), pos = target.clone().addScaledVector(dir, dist);
  if (calm || !draws) { camera.position.copy(pos); controls.target.copy(target); fly = null; }
  else fly = { t: 0, p0: camera.position.clone(), q0: controls.target.clone(), p1: pos, q1: target };
  dirty = true;
}
const VIEWS = [[.28, -.85, .8], [0, -.02, 1], [0, -1, .22], [.25, 1, .6], [.25, -.75, -.9]];
function frame(look) {
  const m = state.tab === 2 ? STEPS[state.step].mods : state.mods || 'AMB', one = m.length === 1, x = one ? { A: 85, M: 255, B: 425 }[m] : 255, e = state.tab === 2 ? 0 : state.explode;
  goTo([x, 135, -18 - 45 * e], (one ? 158 : 272) + e * 110, look);
}

/* ---------- signal routes ---------- */
let routes = {}, dots;
function makeRoutes(P) {
  const rev = k => [...P[k]].reverse(), HUB = [228, 185, -40];
  const poly = pts => { const c = new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p)), false, 'centripetal'); c.arcLengthDivisions = 600; return { c, n: Math.round(c.getLength() / 34) }; };
  const usb = [...rev('usbOut'), ...rev('usbIn'), HUB, ...rev('usbPico2'), [290.5, 98, -26]];
  return {
    midi: poly([[62, 60, -4], ...rev('ribA'), [232, 112, -38], [219.5, 98, -26], ...P.usbPico, HUB, ...P.usbIn, ...P.usbOut]),
    master: poly([...usb, [293.4, 66, -26], ...P.master, [290, 272, -24]]),
    phones: poly([...usb, [274.6, 66, -26], ...P.dacPot, [250, 78, -38], ...P.pot, [288, 235, -12], [286, 205, -17], ...rev('pot').slice(1), [248, 77, -38], ...P.ampIn, [290, 194, -40], ...P.ampOut, [192, -6, -24]])
  };
}

/* ---------- demos ---------- */
const sim = { angle: 0, rpm: 100 / 3, press: 0, phase: 0, pos: .7 };
function resetSim() { for (const it of items) { it.spin = 0; it.shift = [0, 0, 0]; } for (const m of stems) m.position.z = 0; }
let stems = [];
function runDemo(dt) {
  const id = state.demo, D = DEMOS[id];
  if (id === 'jog') {
    if (state.playing) sim.angle += dt * sim.rpm / 60 * 2 * Math.PI;
    for (const it of items) if (it.d.spin && it.mod === 'A') it.spin = -sim.angle;
    const g = $('dial'); if (g) g.setAttribute('transform', `rotate(${sim.angle * 180 / Math.PI % 360})`);
    const turns = sim.angle / (2 * Math.PI), a = ((turns % 1) + 1) % 1;
    readout([[['Angle', 'Angle'], num(a * 360) + '°'], [['Sensor value', 'Valeur du capteur'], num(Math.floor(a * 4096)) + ' / 4096'], [['Steps per second', 'Pas par seconde'], state.playing ? num(sim.rpm / 60 * 4096) : '0'], [['MIDI message', 'Message MIDI'], ['CC 65, channel 1', 'CC 65, canal 1'][lang]]]);
  } else if (id === 'key') {
    if (state.playing) { sim.phase = (sim.phase + dt / 2.4) % 1; sim.press = 3.5 * clamp(1.6 * Math.sin(sim.phase * 2 * Math.PI), 0, 1); }
    const on = sim.press > 2;
    for (const it of items) if (it.mod === 'A' && it.d.n === 'PLAY') { if (it.k === 'cap') it.shift[2] = -sim.press; if (it.k === 'switch') for (const m of it.meshes) if (m.userData.mat === 'sw_stem') { m.position.z = -sim.press; stems.includes(m) || stems.push(m); } }
    for (const it of items) if (it.own === 'play') for (const m of it.meshes) m.material.emissiveIntensity = (m.userData.mat === 'legend' ? 1.2 : .7) * (on ? 1 : .08);
    readout([[['Travel', 'Course'], num(sim.press, 1) + ' mm'], [['Contact', 'Contact'], on ? ['closed', 'fermé'][lang] : ['open', 'ouvert'][lang]], [['MIDI message', 'Message MIDI'], on ? ['Note 13 on, channel 1', 'Note 13 active, canal 1'][lang] : ['Note 13 off, channel 1', 'Note 13 relâchée, canal 1'][lang]]]);
  } else if (id === 'fader') {
    if (state.playing) { sim.phase += dt * .9; sim.pos = .5 - .5 * Math.cos(sim.phase); const s = $('pos'); if (s) s.value = sim.pos; }
    const y = 88 - 29 + 58 * sim.pos;
    for (const it of items) if (it.mod === 'M' && it.d.n === 'VOLUME A' && (it.k === 'fcap' || it.d.p === 'fader60_lev')) it.shift[1] = y - it.d.t[1];
    const v = Math.round(sim.pos * 16383);
    readout([[['Voltage', 'Tension'], num(sim.pos * 3.3, 2) + ' V'], [['Value sent', 'Valeur envoyée'], num(v) + ' / ' + num(16383)], [['Coarse message', 'Message gros'], `CC 2 = ${v >> 7}`], [['Fine message', 'Message fin'], `CC 34 = ${v & 127}`]]);
    const tags = state.tags.filter(g => g.move); for (const g of tags) g.p[1] = y;
  }
  if (D.route) {
    const R = routes[D.route]; if (state.playing) sim.phase = (sim.phase + dt * 55 / R.c.getLength()) % 1;
    const M = new THREE.Matrix4(); dots.count = R.n;
    for (let i = 0; i < R.n; i++) dots.setMatrixAt(i, M.setPosition(R.c.getPointAt((i / R.n + sim.phase) % 1)));
    dots.instanceMatrix.needsUpdate = true;
  }
  place();
}
function readout(rows) {
  const r = $('read'); if (!r) return;
  if (r.children.length !== rows.length * 2) r.replaceChildren(...rows.flatMap(() => [el('span'), el('output')]));
  rows.forEach(([k, v], i) => { r.children[2 * i].textContent = t(k); if (r.children[2 * i + 1].textContent !== v) r.children[2 * i + 1].textContent = v; });
}

/* ---------- labels with lines ---------- */
function setTags(list) {
  state.tags = (list || []).map(([x, y, z, en, fr, right]) => ({ p: [x, y, z], text: [en, fr], right, move: state.section === 'fader' && y === 100 }));
  $('tags').replaceChildren(...state.tags.map(g => g.el = el('span', { textContent: t(g.text) })));
  $('lines').innerHTML = state.tags.map(() => '<line/><circle r="4"/>').join(''); dirty = true;
}
function drawTags() {
  const w = $('stage').clientWidth, h = $('stage').clientHeight, v = new THREE.Vector3(), narrow = w < 560;
  for (const g of state.tags) { v.set(...g.p).project(camera); g.x = (v.x + 1) / 2 * w; g.y = (1 - v.y) / 2 * h; g.seen = v.z < 1; }
  for (const side of [0, 1]) {
    const col = state.tags.filter(g => (g.right ? 1 : 0) === side).sort((a, b) => a.y - b.y); if (!col.length) continue;
    const gap = narrow ? 26 : 34, room = h - (narrow ? 86 : 100); let y = narrow ? 12 : 20;
    const xs = col.map(g => g.x), edge = side ? Math.min(w - 8, Math.max(...xs) + w * .24) : Math.max(8, Math.min(...xs) - w * .24);
    for (const g of col) { g.ly = Math.max(y, g.y - 12); y = g.ly + Math.max(gap, g.el.offsetHeight + 6); }
    let over = Math.max(0, y - gap - room); for (let i = col.length - 1; i >= 0 && over > 0; i--) { col[i].ly = Math.min(col[i].ly, room - (col.length - 1 - i) * gap); }
    for (const g of col) {
      const bw = g.el.offsetWidth, x = side ? clamp(edge - bw, g.x + 14, w - bw - 6) : clamp(edge, 6, Math.max(6, g.x - bw - 14));
      g.el.style.transform = `translate(${x}px,${g.ly}px)`; g.lx = side ? x : x + bw;
    }
  }
  const L = $('lines').children;
  state.tags.forEach((g, i) => {
    const a = L[2 * i], c = L[2 * i + 1], ty = g.ly + g.el.offsetHeight / 2;
    a.setAttribute('x1', g.lx); a.setAttribute('y1', ty); a.setAttribute('x2', g.x); a.setAttribute('y2', g.y); c.setAttribute('cx', g.x); c.setAttribute('cy', g.y);
    g.el.style.visibility = a.style.visibility = c.style.visibility = g.seen ? '' : 'hidden';
  });
}

/* ---------- modes ---------- */
function setCuts(cut) { for (const a of 'xyz') { const c = cut && cut[a]; state.cut[a].on = !!c; if (c) { state.cut[a].v = c[0]; state.cut[a].flip = !!c[1]; } } }
function clearPick() { state.selected = null; state.alone = null; $('card').hidden = true; }
function openTab(i) {
  state.tab = i; clearPick(); resetSim(); state.section = null; state.playing = false; setCuts(null); setTags([]); state.mods = 'AMB'; dots.visible = false;
  if (i === 0) { setExplode(0); frame(VIEWS[0]); }
  if (i === 1) { setExplode(0); openSection('jog'); }
  if (i === 2) { state.hidden.clear(); openStep(state.step); }
  if (i === 3) { state.hidden.clear(); setExplode(0); openDemo(state.demo); }
  drawTabs(); drawPanel(); $('panel').scrollTop = 0;
}
function openSection(id) {
  const s = SECTIONS[id]; state.section = id; state.mods = s.mods || 'AMB'; if (state.explode) setExplode(0);
  setCuts(s.cut); setTags(s.tags); refresh(); goTo(s.at, s.r, s.look);
}
let anim = null;
function openStep(i) {
  state.step = i; const s = STEPS[i]; state.explode = 0; clearPick(); setCuts(s.cut);
  const fresh = items.filter(it => it.d.s === i + 1 && s.mods.includes(it.mod) || it.k === 'm3join' && i === 14), order = [...new Set(fresh.map(it => it.d.p))];
  if (i === 8) fresh.push(...items.filter(it => it.mod === 'M' && it.d.s === 1 && it.k === 'insert'));
  for (const it of items) it.ex = 0;
  anim = calm ? null : { t: 0, fresh: fresh.filter(it => !it.wire).map(it => ({ it, wait: .45 + Math.min(.6, .3 * Math.max(0, order.indexOf(it.d.p))) * (order.length > 6 ? .5 : 1.6) })) };
  if (anim) for (const f of anim.fresh) f.it.ex = 1;
  refresh(); goTo(s.at, s.r, s.look);
}
function openDemo(id) {
  state.demo = id; const d = DEMOS[id]; clearPick(); resetSim(); sim.phase = 0; state.playing = !calm; sim.pos = .7;
  dots.visible = !!d.route;
  if (d.sec) { openSection(d.sec); if (d.look) goTo(SECTIONS[d.sec].at, SECTIONS[d.sec].r * 1.2, d.look); } else { state.section = null; state.mods = d.mods; setCuts(null); setTags(d.tags); refresh(); goTo(d.at, d.r, d.look); }
  if (id === 'jog') refresh();
  runDemo(0);
}

/* ---------- panel ---------- */
const button = (label, on, extra = {}) => { const b = el('button', { type: 'button', className: 'btn', textContent: label, onclick: on, ...extra }); return b; };
const toggle = (label, active, on) => { const b = button(label, on); b.setAttribute('aria-pressed', active); return b; };
const check = (label, value, on, colour) => { const i = el('input', { type: 'checkbox', checked: value, onchange: () => on(i.checked) }); const l = el('label', { className: 'chk' }, i); if (colour) l.append(Object.assign(el('span', { className: 'sw' }), { style: 'background:' + colour })); l.append(label); return l; };
const range = (label, min, max, step, value, on, id = '') => { const i = el('input', { type: 'range', min, max, step, value, id, oninput: () => on(+i.value) }); i.value = value; i.setAttribute('aria-label', label); return i; };
const h3 = s => el('h3', { textContent: s }), para = (s, c = '') => el('p', { textContent: s, className: c }), row = (...k) => el('div', { className: 'row' }, ...k);
function drawTabs() {
  $('tabs').replaceChildren(...TEXT.tabs[lang].map((s, i) => { const b = el('button', { type: 'button', textContent: s, onclick: () => openTab(i) }); b.setAttribute('role', 'tab'); b.setAttribute('aria-selected', i === state.tab); return b; }));
  $('views').replaceChildren(...TEXT.views[lang].map((s, i) => button(s, () => frame(VIEWS[i]))));
}
function drawPanel() {
  const P = $('panel'), again = document.activeElement && P.contains(document.activeElement) ? document.activeElement.textContent : null;
  P.replaceChildren(...[explorePanel, sectionPanel, assemblyPanel, demoPanel][state.tab]());
  if (state.tab === 3) runDemo(0);
  if (again) { const b = [...P.querySelectorAll('button')].find(e => e.textContent === again); if (b) b.focus({ preventScroll: true }); }
}
function explorePanel() {
  const note = para(t(TEXT.cablesOff), 'note'); note.hidden = state.explode <= .02;
  return [para(t(TEXT.help)), h3(t(TEXT.explode)), range(t(TEXT.explode), 0, 1, .005, state.explode, v => { setExplode(v); note.hidden = v <= .02; }), note,
    h3(t(TEXT.modules)), row(...[['AMB', TEXT.all], ['A', TEXT.A], ['M', TEXT.M], ['B', TEXT.B]].map(([m, s]) => toggle(t(s), state.mods === m, () => { state.mods = m; refresh(); frame(VIEWS[0]); drawPanel(); }))),
    h3(t(TEXT.show)), ...LAYERS.map(([id, name]) => check(t(name), !state.off.has(id), v => { v ? state.off.delete(id) : state.off.add(id); refresh(); })),
    check(t(TEXT.ghost), state.ghostShell, v => { state.ghostShell = v; refresh(); }), check(t(TEXT.colours), state.byFunction, v => { state.byFunction = v; refresh(); }),
    ...(state.hidden.size ? [button(t(TEXT.restore), () => { state.hidden.clear(); refresh(); drawPanel(); })] : []), para(t(TEXT.cableNote), 'note')];
}
function sectionPanel() {
  const s = SECTIONS[state.section], out = [h3(t(TEXT.secReady)), row(...Object.entries(SECTIONS).map(([id, q]) => toggle(t(q.name), state.section === id, () => { openSection(id); drawPanel(); })))];
  if (s) out.push(para(t(s.text)));
  out.push(para(t(TEXT.secNote), 'note'), h3(t(TEXT.secFree)));
  ['x', 'y', 'z'].forEach((a, i) => {
    const c = state.cut[a], val = el('output', { textContent: num(c.v) + ' mm' }), LOOK = { x: [1, -.1, .15], y: [.08, -1, .15], z: [0, -.05, 1] }[a];
    const free = () => { if (state.section) { state.section = null; setTags([]); refresh(); } };
    const slide = range(TEXT.axes[lang][i], ...RANGE[a], .5, c.v, v => { c.v = v; val.textContent = num(v) + ' mm'; free(); updatePlanes(); });
    const box = el('div', { className: 'axis' }, el('div', { className: 'top' }, check(TEXT.axes[lang][i], c.on, v => { c.on = v; free(); refresh(); drawPanel(); }), val));
    if (c.on) box.append(slide, row(button(t(TEXT.flip), () => { c.flip = !c.flip; free(); updatePlanes(); drawPanel(); }), button(t(TEXT.face), () => { const at = controls.target.toArray(); at['xyz'.indexOf(a)] = c.v; const l = LOOK.map((q, k) => k === 'xyz'.indexOf(a) && c.flip ? -q : q); goTo(at, clamp(camera.position.distanceTo(controls.target) * .3, 20, 280), l); })));
    else val.hidden = true;
    out.push(box);
  });
  out.push(row(...(planes.length ? [button(t(TEXT.noCut), () => { setCuts(null); state.section = null; state.mods = 'AMB'; setTags([]); refresh(); frame(VIEWS[0]); drawPanel(); })] : []), ...[['AMB', TEXT.all], ['A', TEXT.A], ['M', TEXT.M], ['B', TEXT.B]].map(([m, q]) => toggle(t(q), state.mods === m, () => { state.mods = m; refresh(); drawPanel(); }))));
  return out;
}
function assemblyPanel() {
  const i = state.step, s = STEPS[i], go = k => { openStep(k); drawPanel(); };
  const prev = button('‹', () => go(i - 1), { disabled: i === 0 }), next = button('›', () => go(i + 1), { disabled: i === STEPS.length - 1 }); prev.setAttribute('aria-label', t(TEXT.prev)); next.setAttribute('aria-label', t(TEXT.next));
  return [el('div', { className: 'steps' }, prev, el('div', { textContent: `${t(TEXT.step)} ${i + 1} / ${STEPS.length}` }), next),
    range(t(TEXT.step), 1, STEPS.length, 1, i + 1, v => { if (v - 1 !== state.step) { go(v - 1); const r = $('stepRange'); if (r) r.focus(); } }, 'stepRange'),
    h3(t(s.t)), para(t(s.d)), el('div', { className: 'check' }, el('strong', { textContent: t(TEXT.check) }), t(s.c)), row(button(t(TEXT.replay), () => openStep(state.step))), para(t(TEXT.asmNote), 'note')];
}
function demoPanel() {
  const d = DEMOS[state.demo], out = [row(...Object.entries(DEMOS).map(([id, q]) => toggle(t(q.name), state.demo === id, () => { openDemo(id); drawPanel(); }))), el('div', { style: 'height:12px' }), para(t(d.text))];
  const pp = button(t(state.playing ? TEXT.pause : TEXT.play), () => { state.playing = !state.playing; pp.textContent = t(state.playing ? TEXT.pause : TEXT.play); }, { id: 'pp' }); pp.classList.add('main'); out.push(pp);
  const stop = () => { state.playing = false; pp.textContent = t(TEXT.play); };
  if (d.control === 'speed') { const lab = h3(`${t(TEXT.speed)}: ${num(sim.rpm)} tr/min`.replace('tr/min', lang ? 'tr/min' : 'rpm')); out.push(lab, range(t(TEXT.speed), -60, 60, 1, sim.rpm, v => { sim.rpm = v; lab.textContent = `${t(TEXT.speed)}: ${num(v)} ${lang ? 'tr/min' : 'rpm'}`; })); }
  if (d.control === 'press') out.push(h3(t(TEXT.position)), range(t(TEXT.position), 0, 3.5, .1, sim.press, v => { stop(); sim.press = v; runDemo(0); }));
  if (d.control === 'pos') out.push(h3(t(TEXT.position)), range(t(TEXT.position), 0, 1, .002, sim.pos, v => { stop(); sim.pos = v; sim.phase = Math.acos(1 - 2 * v); runDemo(0); }, 'pos'));
  if (d.control === 'speed') {
    const dial = el('div', { className: 'dial' });
    dial.innerHTML = '<svg viewBox="-50 -50 100 100" width="96" height="96" aria-hidden="true"><g id="dial"><path d="M-40 0A40 40 0 0 1 40 0Z" fill="#c8453b"/><path d="M-40 0A40 40 0 0 0 40 0Z" fill="#2f66b0"/><g fill="#fff" font-size="22" font-weight="700" text-anchor="middle"><text y="-13">N</text><text y="28">S</text></g></g></svg>';
    dial.append(el('span', { textContent: t(TEXT.dial) })); out.push(dial);
  }
  if (d.control) out.push(el('div', { className: 'read', id: 'read' }));
  out.push(para(t(d.more))); return out;
}

/* ---------- picking ---------- */
const ray = new THREE.Raycaster();
function pick(x, y) {
  const b = renderer.domElement.getBoundingClientRect(); ray.setFromCamera(new THREE.Vector2((x - b.left) / b.width * 2 - 1, 1 - (y - b.top) / b.height * 2), camera);
  const meshes = items.filter(it => it.o.visible && it.look !== 'ghost').flatMap(it => it.meshes);
  const hit = ray.intersectObjects(meshes, false).find(h => planes.every(p => p.distanceToPoint(h.point) >= -.01));
  select(hit ? hit.object.userData.it : null);
}
function select(it) {
  if (state.alone && it !== state.alone) state.alone = null;
  state.selected = it; refresh(); const c = $('card'); c.hidden = !it; if (it) drawCard();
}
function drawCard() {
  const it = state.selected, K = KINDS[it.k], n = it.d.n, c = $('card'), count = items.filter(o => o.k === it.k && !/_lev$/.test(o.d.p || '')).length;
  const act = n && (ACTIONS[n] || ACTIONS[n.replace(/ [AB\d]$/, '')] || (/^S\d/.test(n) ? ACTIONS.S : null));
  const x = el('button', { type: 'button', className: 'x', textContent: '×', onclick: () => select(null) }); x.setAttribute('aria-label', t(TEXT.close));
  c.replaceChildren(x, el('h2', { textContent: K[1 + lang] }), el('p', { className: 'where', textContent: [t(TEXT[it.mod]), n, it.wire ? '' : `${count} ${t(TEXT.qty)}`].filter(Boolean).join(', ') }));
  if (act) c.append(el('p', {}, el('strong', { textContent: n + ' ' }), act[lang]));
  c.append(para(K[3 + lang]));
  c.append(row(button(t(state.alone ? TEXT.unisolate : TEXT.isolate), () => { state.alone = state.alone ? null : it; refresh(); drawCard(); }), button(t(TEXT.centre), () => { const b = new THREE.Box3().setFromObject(it.o), s = b.getBoundingSphere(new THREE.Sphere()); goTo(s.center.toArray(), Math.max(12, s.radius * 1.25), camera.position.clone().sub(controls.target).toArray()); }), button(t(TEXT.hide), () => { state.hidden.add(it); state.alone = null; select(null); drawPanel(); })));
}

/* ---------- main loop ---------- */
let last = 0;
function tick(now) {
  const dt = Math.min(.05, (now - last) / 1000 || 0); last = now; step(dt); requestAnimationFrame(tick);
}
function step(dt) {
  if (fly) { fly.t = Math.min(1, fly.t + dt / .75); const e = fly.t * fly.t * (3 - 2 * fly.t); camera.position.lerpVectors(fly.p0, fly.p1, e); controls.target.lerpVectors(fly.q0, fly.q1, e); if (fly.t === 1) fly = null; dirty = true; }
  if (anim) { anim.t += dt; let busy = false; for (const f of anim.fresh) { const u = clamp((anim.t - f.wait) / 1.1, 0, 1); f.it.ex = Math.pow(1 - u, 3); if (u < 1) busy = true; } place(); if (!busy) anim = null; }
  if (state.tab === 3 && state.playing) runDemo(dt);
  controls.update(); if (dirty) draw();
}
function draw() { dirty = false; draws++; renderer.render(scene, camera); drawTags(); }
function resize() { const s = $('stage'), w = s.clientWidth, h = s.clientHeight; if (!w || !h) return; renderer.setPixelRatio(Math.min(2, devicePixelRatio || 1)); renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); draw(); }
function setLang() {
  document.documentElement.lang = lang ? 'fr' : 'en'; $('title').textContent = t(TEXT.title); $('lang').textContent = t(TEXT.other); if ($('loadText')) $('loadText').textContent = t(TEXT.loading);
  if (renderer) { renderer.domElement.setAttribute('aria-label', t(TEXT.canvas)); drawTabs(); drawPanel(); for (const g of state.tags) g.el.textContent = t(g.text); if (state.selected) drawCard(); if (state.tab === 3) runDemo(0); dirty = true; }
}
async function start() {
  setLang(); $('lang').onclick = () => { lang = 1 - lang; setLang(); };
  const cv = el('canvas'); let D;
  try { renderer = new THREE.WebGLRenderer({ canvas: cv, antialias: true, alpha: true }); } catch (e) { $('loadText').textContent = t(TEXT.nogl); $('bar').hidden = true; return; }
  const r = renderer; renderer = null;
  try { D = await loadData(); await build(D); } catch (e) { console.error(e); $('loadText').textContent = t(TEXT.failed); $('bar').hidden = true; return; }
  renderer = r; renderer.localClippingEnabled = true; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1;
  $('stage').prepend(cv); cv.tabIndex = 0; cv.setAttribute('role', 'img');
  const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(new THREE.RoomEnvironment(), .04).texture; scene.environmentIntensity = .6; scene.environmentRotation.x = Math.PI / 2;
  const key = new THREE.DirectionalLight('#fff', 1.7); key.position.set(-300, -500, 900); const low = new THREE.DirectionalLight('#dfe9f5', 1.1); low.position.set(300, -400, -600); scene.add(key, low);
  camera = new THREE.PerspectiveCamera(32, 1, 20, 6000); camera.up.set(0, 0, 1); camera.position.set(500, -900, 700);
  controls = new THREE.OrbitControls(camera, cv); controls.enableDamping = !calm; controls.dampingFactor = .12; controls.minDistance = 45; controls.maxDistance = 3000; controls.zoomToCursor = true;
  controls.addEventListener('change', () => dirty = true); controls.addEventListener('start', () => fly = null);
  dots = new THREE.InstancedMesh(new THREE.SphereGeometry(2.3, 14, 10), new THREE.MeshBasicMaterial({ color: '#ff7a00', depthTest: false, transparent: true, toneMapped: false }), 80); dots.frustumCulled = false; dots.renderOrder = 9; scene.add(dots);
  let down = null; cv.addEventListener('pointerdown', e => down = [e.clientX, e.clientY]);
  cv.addEventListener('pointerup', e => { if (down && Math.hypot(e.clientX - down[0], e.clientY - down[1]) < 5 && e.button === 0) pick(e.clientX, e.clientY); down = null; });
  cv.addEventListener('keydown', e => {
    const K = { ArrowLeft: [-.12, 0], ArrowRight: [.12, 0], ArrowUp: [0, -.1], ArrowDown: [0, .1], '+': 1 / 1.12, '=': 1 / 1.12, '-': 1.12 }[e.key]; if (!K) return; e.preventDefault(); fly = null;
    const v = camera.position.clone().sub(controls.target); if (typeof K === 'number') v.multiplyScalar(K); else { const s = new THREE.Spherical().setFromVector3(new THREE.Vector3(v.x, v.z, -v.y)); s.theta += K[0]; s.phi = clamp(s.phi + K[1], .02, 3.12); const q = new THREE.Vector3().setFromSpherical(s); v.set(q.x, -q.z, q.y); }
    camera.position.copy(controls.target).add(v); dirty = true;
  });
  addEventListener('keydown', e => { if (e.key === 'Escape' && state.selected) select(null); });
  $('load').remove(); $('views').hidden = false; setLang(); resize(); draws = 0; openTab(0); new ResizeObserver(resize).observe($('stage'));
  window.viewer = { state, step, draw, select, items, openTab, openSection, openStep, openDemo, setExplode, drawPanel }; // for tests and the browser console
  requestAnimationFrame(tick);
}
start();
})();
