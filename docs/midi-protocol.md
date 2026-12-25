# MIDI protocol

USB MIDI device `DJ_DIY Controller`. Channel 1 = deck A, 2 = deck B, 3 = mixer.

| Message | Meaning |
|---|---|
| Note 1 to 13 | keys, numbered left to right, top to bottom |
| Note 14 | push of the encoder |
| Note 0x20 | touch of the jog wheel (channels 1, 2) |
| CC n and n + 0x20 | 14-bit knob or fader: high part first, then low part. Centre click = 8192 |
| CC 0x40 | encoder, 64 + steps, clockwise positive |
| CC 0x41 | jog wheel, 64 + ticks, 4096 ticks per turn |

| CC | Deck channels | Mixer channel |
|---|---|---|
| 1 | tempo | crossfader |
| 2 | volume | master |
| 3 | gain | headphone mix |
| 4 to 8 | high, mid, low, filter, FX | AUX 1 to 5 (disabled by default) |

## From the PC to the table

| Message | Meaning |
|---|---|
| Note On 1 to 13, velocity = colour | key light. Bits 5..4 red, 3..2 green, 1..0 blue, bit 6 = blink. 0 = off |
| CC 0x7D, channel 3 | brightness 0 to 127 |
| CC 0x7F, channel 3 | send every position again |

The table answers with CC 0x7E on channel 3: bit 0 = jog sensor A found, bit 1 = jog sensor B found.

Any software that speaks MIDI can use the table, not only Mixxx.
