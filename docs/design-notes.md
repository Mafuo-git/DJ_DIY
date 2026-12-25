# Design notes

## Architecture

```
PC -- USB-C -- FE1.1s hub --+-- Pico (RP2040): keys, knobs, jogs, LEDs   = USB MIDI
                            +-- Pico 2 (RP2350): DSPi firmware           = USB sound card
                                   +-- PCM5102A --> master jack
                                   +-- PCM5102A --> volume pot --> TPA6132A2 --> headphone jack
```

Two small computers instead of one, on purpose. The sound does not depend on our code: if the control side ever stopped, the music would continue. Think of a car whose radio keeps playing when the dashboard fails.

Both outputs come from one device with one clock. With two separate USB sound cards, each has its own quartz and the PC must constantly correct the drift.

## Why it stays light and safe during a set

- One loop at 1 kHz, no operating system, no dynamic memory, so no slow memory leak.
- The controller filters noise and sends only changes. A resting table sends nothing.
- If the PC is busy, unsent changes wait and the newest position goes out: nothing is lost.
- A watchdog restarts the control side in 1 s if it ever hangs, then sends every position again.
- A missing jog sensor or key board is detected and ignored, the rest keeps working.
- LED current is capped in firmware at 180 mA.

## Main choices

| Choice | Reason |
|---|---|
| AS5600 magnetic sensor | 12 bits, 4096 steps per turn, no contact and no wear, works with a 0.5 to 3 mm gap ([datasheet](https://www.infineon.com/assets/row/public/documents/24/49/infineon-as5600-datasheet-en.pdf)) |
| Two 608 bearings and an M8 bolt | cheap, solid, turns freely. A2 stainless so that it does not disturb the magnet |
| MX switches | standard 14 mm hole, replaceable, many feels available |
| 74HC165 shift registers | 16 keys on 3 wires, no ghost keys, simpler than a matrix |
| 74HC4051 multiplexers | 24 knobs on 3 analog pins |
| Same key board for all modules | the factory minimum is 5 boards: one design uses 3 of them and leaves 2 spares |

## Electrical safety

- 0.5 A resettable fuse and a surge clamp at the 5 V input of the main board
- Separate filtered 5 V for the audio parts
- Resistor and clamp diodes on the touch inputs against static shocks
- Resistors before the headphone volume limit the maximum level whatever the software does
- Everything runs on USB 5 V: no dangerous voltage

The hub and the two Picos are upstream of that fuse. Your PC port protects them.

## Power budget (estimate, to be measured)

| Load | mA |
|---|---|
| Pico | 30 |
| Pico 2 with DSPi | 80 |
| Two DACs | 50 |
| Headphone amplifier | 30 |
| Hub | 80 |
| Knobs and jog sensors | 19 |
| LEDs, firmware limit | 180 |
| **Total** | **469 of 500** |

The margin is small. If the PC reports a power problem, lower `LED_BUDGET_MA` in `firmware/src/board.h`.

## Alternatives considered

- CM6206 USB sound box: 15 to 34 USD and uncertain Windows 11 driver.
- A second CM108 USB sound card for headphones: two clocks, average quality.
- Our own USB audio firmware: months of work to redo what DSPi already does.
