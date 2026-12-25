// DJ_DIY mapping for Mixxx 2.5 and newer.
// Message numbers: see docs/midi-protocol.md. Every binding is made in init().
"use strict";

// eslint-disable-next-line no-var
var DJ_DIY = {};

// ------------------------------------------------------------ constants
DJ_DIY.MIXER = 2; // MIDI channel of the centre section
DJ_DIY.TICKS_PER_TURN = 4096;
DJ_DIY.CC = {ENCODER: 0x40, JOG: 0x41, BRIGHTNESS: 0x7D, STATUS: 0x7E, SYNC: 0x7F};
DJ_DIY.NOTE_JOG = 0x20;

// LED colours, 2 bits per component: 0bRRGGBB. Add BLINK to flash.
DJ_DIY.BLINK = 0x40;
DJ_DIY.COLOR = {
    OFF: 0b000000, WHITE: 0b111111, GREY: 0b010101,
    RED: 0b110000, DIM_RED: 0b010000,
    GREEN: 0b001100, DIM_GREEN: 0b000100,
    BLUE: 0b000011, DIM_BLUE: 0b000001,
    ORANGE: 0b110100, DIM_ORANGE: 0b100100,
    CYAN: 0b001111, DIM_CYAN: 0b000101,
    PINK: 0b110010, DIM_PINK: 0b010001,
};

// ------------------------------------------------------------ helpers
DJ_DIY.led = function(ch, key, color) {
    const id = ch * 16 + key;
    if (DJ_DIY.ledState[id] !== color) { // only send real changes
        DJ_DIY.ledState[id] = color;
        midi.sendShortMsg(0x90 + ch, key, color);
    }
};
DJ_DIY.connect = function(group, control, callback) {
    const connection = engine.makeConnection(group, control, callback);
    if (connection) { connection.trigger(); }
};
DJ_DIY.pulse = function(group, control) {
    engine.setValue(group, control, 1);
    engine.setValue(group, control, 0);
};
DJ_DIY.toggle = function(group, control) {
    engine.setValue(group, control, engine.getValue(group, control) ? 0 : 1);
};
DJ_DIY.onKey = function(ch, key, callback) {
    midi.makeInputHandler(0x90 + ch, key, (_ch, _ctl, value) => callback(value > 0));
    midi.makeInputHandler(0x80 + ch, key, (_ch, _ctl, _value) => callback(false));
};
// 14-bit control. callback gets 0..1 with exactly 0.5 on the centre click.
DJ_DIY.onKnob = function(ch, cc, callback) {
    let msb = 0;
    midi.makeInputHandler(0xB0 + ch, cc, (_ch, _ctl, value) => { msb = value; });
    midi.makeInputHandler(0xB0 + ch, cc + 0x20, (_ch, _ctl, value) => {
        const v = msb * 128 + value;
        callback(v < 8192 ? v / 16384 : 0.5 + (v - 8192) / 16382);
    });
};
DJ_DIY.onRelative = function(ch, cc, callback) {
    midi.makeInputHandler(0xB0 + ch, cc, (_ch, _ctl, value) => callback(value - 64));
};
DJ_DIY.encoderSteps = steps => (DJ_DIY.setting.encoderInvert ? -steps : steps);
DJ_DIY.anyShift = () => DJ_DIY.decks.some(deck => deck.shift);
// 24-bit colour from Mixxx -> nearest of the 64 LED colours, never black
DJ_DIY.fromRgb = function(rgb) {
    const two = shift => Math.round(((rgb >> shift) & 0xFF) / 85);
    return (two(16) << 4 | two(8) << 2 | two(0)) || DJ_DIY.COLOR.GREY;
};

// ------------------------------------------------------------ deck
DJ_DIY.MODES = ["HOTCUE", "ROLL", "JUMP", "TOOLS"];
DJ_DIY.MODE_COLOR = [DJ_DIY.COLOR.GREEN, DJ_DIY.COLOR.ORANGE, DJ_DIY.COLOR.BLUE, DJ_DIY.COLOR.PINK];
DJ_DIY.ROLL_SIZES = ["0.125", "0.25", "0.5", "1", "2", "4", "8", "16"];
DJ_DIY.JUMP_SIZES = ["1", "4", "8", "16"]; // pads 1-4 back, 5-8 forward

DJ_DIY.Deck = class {
    constructor(index) {
        this.ch = index;
        this.number = index + 1;
        this.group = `[Channel${this.number}]`;
        this.unit = `[EffectRack1_EffectUnit${this.number}]`;
        this.shift = false;
        this.touched = false;
        this.scratching = false;
        this.mode = 0;
        this.modeHeld = false;
        this.modeUsed = false;
        this.held = {}; // pad -> function to call on release
        this.bindKeys();
        this.bindKnobs();
        this.bindJog();
        this.bindLeds();
    }

    bindKeys() {
        const g = this.group;
        DJ_DIY.onKey(this.ch, 1, down => {
            this.shift = down;
            DJ_DIY.led(this.ch, 1, down ? DJ_DIY.COLOR.WHITE : DJ_DIY.COLOR.GREY);
            if (!DJ_DIY.setting.jogTouch) { this.updateScratch(); }
        });
        DJ_DIY.onKey(this.ch, 2, down => {
            // short press: next mode. Hold + pad 1-4: choose directly.
            if (down) {
                this.modeUsed = false;
            } else if (this.modeHeld && !this.modeUsed) {
                this.setMode((this.mode + (this.shift ? 3 : 1)) % 4);
            }
            this.modeHeld = down;
            this.drawPads();
        });
        DJ_DIY.onKey(this.ch, 3, down => {
            if (!down) { return; }
            if (this.shift) {
                DJ_DIY.toggle(g, "sync_enabled"); // sync lock
            } else if (engine.getValue(g, "sync_enabled")) {
                engine.setValue(g, "sync_enabled", 0);
            } else {
                DJ_DIY.pulse(g, "beatsync"); // match tempo and phase once
            }
        });
        for (let pad = 1; pad <= 8; pad++) {
            DJ_DIY.onKey(this.ch, pad + 3, down => this.onPad(pad, down));
        }
        DJ_DIY.onKey(this.ch, 12, down => {
            if (down && this.shift) {
                DJ_DIY.pulse(g, "start_stop"); // back to the beginning
            } else {
                engine.setValue(g, "cue_default", down ? 1 : 0);
            }
        });
        DJ_DIY.onKey(this.ch, 13, down => {
            if (this.censoring && !down) {
                this.censoring = false;
                engine.setValue(g, "reverseroll", 0);
            } else if (down && this.shift) {
                this.censoring = true;
                engine.setValue(g, "reverseroll", 1); // play backwards while held
            } else if (down) {
                DJ_DIY.toggle(g, "play");
            }
        });
        DJ_DIY.onKey(this.ch, 14, down => {
            if (!down) { return; }
            const looping = engine.getValue(g, "loop_enabled");
            DJ_DIY.pulse(g, looping || this.shift ? "reloop_toggle" : "beatloop_activate");
        });
        DJ_DIY.onRelative(this.ch, DJ_DIY.CC.ENCODER, raw => {
            const steps = DJ_DIY.encoderSteps(raw);
            const up = steps > 0;
            const control = this.shift ? (up ? "beatjump_forward" : "beatjump_backward") : (up ? "loop_double" : "loop_halve");
            for (let i = Math.min(Math.abs(steps), 4); i > 0; i--) { DJ_DIY.pulse(g, control); }
        });
    }

    onPad(pad, down) {
        if (!down) {
            const release = this.held[pad];
            delete this.held[pad];
            if (release) { release(); }
            return;
        }
        if (this.modeHeld) {
            this.modeUsed = true;
            if (pad <= 4) { this.setMode(pad - 1); }
            return;
        }
        const g = this.group;
        const hold = control => {
            engine.setValue(g, control, 1);
            this.held[pad] = () => engine.setValue(g, control, 0);
        };
        switch (DJ_DIY.MODES[this.mode]) {
        case "HOTCUE":
            if (this.shift) { DJ_DIY.pulse(g, `hotcue_${pad}_clear`); } else { hold(`hotcue_${pad}_activate`); }
            break;
        case "ROLL":
            hold(`beatlooproll_${DJ_DIY.ROLL_SIZES[pad - 1]}_activate`);
            break;
        case "JUMP":
            DJ_DIY.pulse(g, `beatjump_${DJ_DIY.JUMP_SIZES[(pad - 1) % 4]}_${pad <= 4 ? "backward" : "forward"}`);
            break;
        case "TOOLS":
            switch (pad) {
            case 1: DJ_DIY.toggle(g, "keylock"); break;
            case 2: DJ_DIY.toggle(g, "quantize"); break;
            case 3: DJ_DIY.toggle(g, "slip_enabled"); break;
            case 4: DJ_DIY.pulse(g, "beats_translate_curpos"); break;
            case 5: DJ_DIY.pulse(g, "pitch_down"); break;
            case 6: DJ_DIY.pulse(g, "pitch_up"); break;
            case 7: DJ_DIY.pulse(g, "reset_key"); break;
            case 8: this.nextRateRange(); break;
            }
        }
    }

    nextRateRange() {
        const ranges = [0.08, 0.16, 0.5];
        const now = engine.getValue(this.group, "rateRange");
        const i = ranges.findIndex(r => Math.abs(r - now) < 0.001);
        engine.setValue(this.group, "rateRange", ranges[(i + 1) % ranges.length]);
    }

    setMode(mode) {
        this.mode = mode;
        this.drawPads();
    }

    bindKnobs() {
        const g = this.group;
        const eq = `[EqualizerRack1_${g}_Effect1]`;
        const param = (cc, group, control) => DJ_DIY.onKnob(this.ch, cc, v => engine.setParameter(group, control, v));
        DJ_DIY.onKnob(this.ch, 1, v => {
            // rate_dir carries the "up/down increases speed" preference of Mixxx: cancel it, so that
            // the fader always works in the direction printed on the panel
            const speed = (v * 2 - 1) * (DJ_DIY.setting.tempoInvert ? -1 : 1);
            engine.setValue(g, "rate", speed * engine.getValue(g, "rate_dir"));
        });
        param(2, g, "volume");
        param(3, g, "pregain");
        param(4, eq, "parameter3");
        param(5, eq, "parameter2");
        param(6, eq, "parameter1");
        param(7, `[QuickEffectRack1_${g}]`, "super1");
        param(8, this.unit, "mix");
    }

    bindJog() {
        DJ_DIY.onKey(this.ch, DJ_DIY.NOTE_JOG, down => {
            this.touched = down;
            this.updateScratch();
        });
        DJ_DIY.onRelative(this.ch, DJ_DIY.CC.JOG, ticks => {
            const g = this.group;
            if (this.scratching) {
                engine.scratchTick(this.number, ticks);
            } else if (this.shift && DJ_DIY.setting.jogTouch) {
                // fast search: one turn = one eighth of the track
                const p = engine.getValue(g, "playposition") + ticks / DJ_DIY.TICKS_PER_TURN / 8;
                engine.setValue(g, "playposition", Math.max(0, Math.min(1, p)));
            } else {
                // Mixxx adds up "jog" and clears it at each audio buffer, so add instead of overwriting
                engine.setValue(g, "jog", engine.getValue(g, "jog") + ticks * 0.03 * DJ_DIY.setting.nudgeSpeed);
            }
        });
    }

    updateScratch() {
        // with SHIFT held the top of the platter searches through the track instead
        const wanted = DJ_DIY.setting.jogTouch ? this.touched && (this.scratching || !this.shift) : this.shift;
        if (wanted === this.scratching) { return; }
        this.scratching = wanted;
        if (wanted) {
            const alpha = 1 / 8;
            engine.scratchEnable(this.number, DJ_DIY.TICKS_PER_TURN, 100 / 3, alpha, alpha / 32);
        } else {
            engine.scratchDisable(this.number);
        }
    }

    bindLeds() {
        const g = this.group;
        const C = DJ_DIY.COLOR;
        DJ_DIY.led(this.ch, 1, C.GREY);
        DJ_DIY.connect(g, "sync_enabled", v => DJ_DIY.led(this.ch, 3, v ? C.CYAN : C.DIM_CYAN));
        DJ_DIY.connect(g, "cue_indicator", v => DJ_DIY.led(this.ch, 12, v ? C.ORANGE : C.DIM_ORANGE));
        const drawPlay = () => {
            const playing = engine.getValue(g, "play_indicator");
            const ending = engine.getValue(g, "end_of_track");
            DJ_DIY.led(this.ch, 13, playing ? (ending ? C.RED | DJ_DIY.BLINK : C.GREEN) : C.DIM_GREEN);
        };
        DJ_DIY.connect(g, "play_indicator", drawPlay);
        DJ_DIY.connect(g, "end_of_track", drawPlay);
        const watched = ["keylock", "quantize", "slip_enabled", "track_loaded"];
        for (let i = 1; i <= 8; i++) {
            watched.push(`hotcue_${i}_status`, `hotcue_${i}_color`, `beatloop_${DJ_DIY.ROLL_SIZES[i - 1]}_enabled`);
        }
        watched.forEach(control => engine.makeConnection(g, control, () => this.drawPads()));
        this.drawPads();
    }

    drawPads() {
        const C = DJ_DIY.COLOR;
        const g = this.group;
        DJ_DIY.led(this.ch, 2, DJ_DIY.MODE_COLOR[this.mode] | (this.modeHeld ? DJ_DIY.BLINK : 0));
        for (let pad = 1; pad <= 8; pad++) {
            let color = C.OFF;
            const on = control => engine.getValue(g, control) > 0;
            if (this.modeHeld) {
                color = pad <= 4 ? DJ_DIY.MODE_COLOR[pad - 1] : C.OFF;
            } else if (this.mode === 0) {
                color = on(`hotcue_${pad}_status`) ? DJ_DIY.fromRgb(engine.getValue(g, `hotcue_${pad}_color`)) : C.OFF;
            } else if (this.mode === 1) {
                color = on(`beatloop_${DJ_DIY.ROLL_SIZES[pad - 1]}_enabled`) ? C.WHITE : C.DIM_ORANGE;
            } else if (this.mode === 2) {
                color = pad <= 4 ? C.DIM_BLUE : C.BLUE;
            } else if (pad <= 3) {
                color = on(["keylock", "quantize", "slip_enabled"][pad - 1]) ? C.PINK : C.DIM_PINK;
            } else {
                color = C.GREY;
            }
            DJ_DIY.led(this.ch, pad + 3, color);
        }
    }
};

// ------------------------------------------------------------ centre section
DJ_DIY.initMixer = function() {
    const ch = DJ_DIY.MIXER;
    const C = DJ_DIY.COLOR;

    // K1, K2: load the selected track
    DJ_DIY.decks.forEach((deck, i) => {
        const g = deck.group;
        DJ_DIY.onKey(ch, 1 + i, down => {
            if (!down) { return; }
            if (DJ_DIY.setting.loadProtection && engine.getValue(g, "play") && !DJ_DIY.anyShift()) { return; }
            DJ_DIY.pulse(g, "LoadSelectedTrack");
        });
        DJ_DIY.connect(g, "track_loaded", v => DJ_DIY.led(ch, 1 + i, v ? C.WHITE : C.GREY));

        // K12, K13: listen to the deck in the headphones
        DJ_DIY.onKey(ch, 12 + i, down => { if (down) { DJ_DIY.toggle(g, "pfl"); } });
        DJ_DIY.connect(g, "pfl", v => DJ_DIY.led(ch, 12 + i, v ? C.ORANGE : C.DIM_ORANGE));

        // K4-K5 and K6-K7: two effects per deck
        for (let fx = 1; fx <= 2; fx++) {
            const key = 3 + i * 2 + fx;
            const slot = `[EffectRack1_EffectUnit${deck.number}_Effect${fx}]`;
            DJ_DIY.onKey(ch, key, down => {
                if (!down) { return; }
                if (DJ_DIY.anyShift()) { DJ_DIY.pulse(slot, "next_effect"); } else { DJ_DIY.toggle(slot, "enabled"); }
            });
            DJ_DIY.connect(slot, "enabled", v => DJ_DIY.led(ch, key, v ? C.PINK : C.DIM_PINK));
        }
        // effect unit 1 works on deck A, unit 2 on deck B
        DJ_DIY.decks.forEach(other => engine.setValue(deck.unit, `group_${other.group}_enable`, other === deck ? 1 : 0));
    });

    // K3 and encoder: library
    DJ_DIY.onKey(ch, 3, down => {
        if (down) { DJ_DIY.pulse("[Library]", DJ_DIY.anyShift() ? "MoveFocusBackward" : "MoveFocusForward"); }
    });
    DJ_DIY.led(ch, 3, C.GREY);
    DJ_DIY.onKey(ch, 14, down => { if (down) { DJ_DIY.pulse("[Library]", "GoToItem"); } });
    DJ_DIY.onRelative(ch, DJ_DIY.CC.ENCODER, raw => {
        engine.setValue("[Library]", "MoveVertical", DJ_DIY.encoderSteps(raw) * (DJ_DIY.anyShift() ? 10 : 1));
    });

    // K8-K11: samplers 1-4. Empty: load. Loaded: play from the start. Shift: stop.
    for (let s = 1; s <= 4; s++) {
        const g = `[Sampler${s}]`;
        DJ_DIY.onKey(ch, 7 + s, down => {
            if (!down) { return; }
            if (!engine.getValue(g, "track_loaded")) {
                DJ_DIY.pulse(g, "LoadSelectedTrack");
            } else if (DJ_DIY.anyShift()) {
                DJ_DIY.pulse(g, engine.getValue(g, "play") ? "stop" : "eject");
            } else {
                DJ_DIY.pulse(g, "cue_gotoandplay");
            }
        });
        const draw = () => DJ_DIY.led(ch, 7 + s,
            engine.getValue(g, "play_indicator") ? C.BLUE | DJ_DIY.BLINK : engine.getValue(g, "track_loaded") ? C.BLUE : C.DIM_BLUE);
        DJ_DIY.connect(g, "track_loaded", draw);
        DJ_DIY.connect(g, "play_indicator", draw);
    }

    DJ_DIY.onKnob(ch, 1, v => engine.setParameter("[Master]", "crossfader", v));
    DJ_DIY.onKnob(ch, 2, v => engine.setParameter("[Master]", "gain", v));
    DJ_DIY.onKnob(ch, 3, v => engine.setParameter("[Master]", "headMix", v));

    midi.makeInputHandler(0xB0 + ch, DJ_DIY.CC.STATUS, (_ch, _ctl, value) => {
        ["A", "B"].forEach((name, i) => {
            if (!(value >> i & 1)) { console.warn(`DJ_DIY: jog wheel ${name} sensor not found, check its cable`); }
        });
    });
};

// ------------------------------------------------------------ entry points called by Mixxx
DJ_DIY.init = function() {
    DJ_DIY.ledState = {};
    DJ_DIY.setting = {};
    const defaults = {jogTouch: true, nudgeSpeed: 1, tempoInvert: false, encoderInvert: false, brightness: 64, loadProtection: true};
    Object.keys(defaults).forEach(name => {
        const value = engine.getSetting(name);
        DJ_DIY.setting[name] = value === undefined ? defaults[name] : value;
    });
    midi.sendShortMsg(0xB0 + DJ_DIY.MIXER, DJ_DIY.CC.BRIGHTNESS, DJ_DIY.setting.brightness);
    DJ_DIY.decks = [];
    DJ_DIY.decks.push(new DJ_DIY.Deck(0), new DJ_DIY.Deck(1));
    DJ_DIY.initMixer();
    // ask for the position of every knob and fader, so that the screen matches the table
    midi.sendShortMsg(0xB0 + DJ_DIY.MIXER, DJ_DIY.CC.SYNC, 1);
    // Mixxx moves these two by itself (sync, new track). The fader takes over again when it
    // meets the on-screen value, instead of making the sound jump.
    engine.beginTimer(1000, () => DJ_DIY.decks.forEach(deck => {
        engine.softTakeover(deck.group, "rate", true);
        engine.softTakeover(deck.group, "pregain", true);
    }), true);
};

DJ_DIY.shutdown = function() {
    DJ_DIY.decks.forEach(deck => { if (deck.scratching) { engine.scratchDisable(deck.number); } });
    for (let ch = 0; ch < 3; ch++) {
        for (let key = 1; key <= 13; key++) { midi.sendShortMsg(0x90 + ch, key, 0); }
    }
};
