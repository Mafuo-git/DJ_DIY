# Validation: what is proven and what is not

Checked on 2026-12-25, on a computer only. **No part of this project has been built yet.**

## Checked

| Item | Method | Result |
|---|---|---|
| Firmware logic | PC unit tests with address and undefined-behaviour sanitizers | 4188 checks, 0 failed |
| Firmware binary (Pico) | The real UF2 run in the [rp2040js](https://github.com/wokwi/rp2040js) emulator with simulated keys, knobs, jog sensors, touch, LEDs and USB host | 26 checks, 0 failed |
| Scan timing | Same emulation, 5183 scans | 1000 us period, worst 1101 us. Scan work: 126 us median, 202 us worst, so about 80 % of the time is spare |
| Key to USB delay | Same emulation | 1.8 ms worst |
| PC that stops reading for 300 ms | Same emulation | no control stuck, final positions right |
| Mixxx mapping | Fake Mixxx in node, including 200 000 random messages | 11 tests, 0 failed |
| Mapping language level | Loaded in Qt's own JavaScript engine (Qt 6.12) | no error |
| Mixxx control names | Compared with the Mixxx 2.5 and 2.6 sources | all found |
| Schematic and board agree | Netlist comparison | 0 differences (544 pins) |
| Board rules | KiCad 7 DRC | 0 unconnected, 0 shorts, 0 clearance errors. Silkscreen overlaps and 4 thermal-relief notices remain, cosmetic |
| Gerber files | Read back with an independent tool | sizes and drills as expected |
| Enclosure | Solid intersection of every pair of parts, also with keys pressed | 0 collisions in the 3 modules |
| STL files | Closed mesh test | all closed |

## Not checked: your prototype must answer these

| Question | Why it matters | When |
|---|---|---|
| Does Windows give Mixxx 4 channels from the DSPi sound card? | Without it, master and headphones are not independent. A fallback with the same hardware exists | Step 0, before buying the rest |
| Real size of pots, faders, encoder, sensor boards | Seller drawings are missing or vague. Values marked `MEASURE` in `parts.py` | Step 1, before the big prints |
| Real pin order of the PCM5102A, AS5600, TPA6132A2 modules | Sellers change it. A wrong order can destroy a module | Before soldering |
| Jog touch through the bearing | Depends on grease, tape and wiring | First deck |
| Jog feel, nudge strength, knob grip | A matter of taste and friction | First deck |
| Noise and level of the outputs | Cannot be judged on a computer | First sound |
| USB current with everything lit | Estimated at 470 mA out of 500 mA, see design notes | Step 5 |
| Long set stability | Run a 2 hour session at home before playing in public | End |
| Import of the KiCad files in EasyEDA Pro | Not tried | Before changing the boards there |

KiCad's electrical rule check (ERC) was not run: KiCad 7 has no command line for it. Open the schematic and run it once.
