# Build guide

Allow one or two weekends plus printing time. You need: soldering iron, 0.5 mm solder, tweezers, multimeter, 3D printer (170 x 270 mm or larger), hex keys, 13 mm spanner. Smallest solder joint: SO-16 chips and 0805 parts, fine by hand.

**Before you start**

- Unplug USB before touching a wire.
- Never plug headphones in, or put them on your ears, before the sound test of step 6.
- Do the steps in order. Each one ends with a check. Do not go on if it fails.
- To see how the parts fit, open the *Assembly* tab of the [3D viewer](https://mafuo-git.github.io/DJ_DIY/viewer/).

![Exploded deck](images/exploded_deck.png)

## Step 0 - Audio gate test, before buying the rest

The one real unknown is how Windows shows the 4-channel sound card. Test it with a bare Pico 2 (about 5 EUR).

1. Download `DSPi-RP2350-v1.1.6.uf2` from the [DSPi releases](https://github.com/WeebLabs/DSPi/releases). We chose 1.1.6 because 1.1.7 was still a beta when this was written.
2. Hold BOOTSEL on the Pico 2, plug it in, copy the file to the drive that appears.
3. In the Windows sound settings, open the properties of the new output device and look for a 4-channel, 48 kHz format.
4. In Mixxx, *Preferences > Sound Hardware*, look for the DSPi device. Try *Main* on channels 1-2 and *Headphones* on channels 3-4.

| Result | What to do |
|---|---|
| Channels 3-4 can be chosen | Perfect, use the normal set-up of step 6 |
| Only channels 1-2 | Use the fallback of step 6: same hardware, but master and headphones become mono |
| The device does not appear at all | Stop and open an issue before spending more |

## Step 1 - Measure and print the fit coupon

Print `fit_test_coupon.stl` in the filament of the enclosure. With the real parts, check:

| Zone of the coupon | Must be |
|---|---|
| Square hole | a switch clips in and stays |
| Holes 9.4 / 7.4 / 6.3 mm | big pot / headphone pot / 3.5 mm jack go through |
| Round seat | bearing pushes in by hand, without play |
| Three posts, left | choose the insert hole that holds best (3.9, 4.0, 4.1 mm) |
| Three D holes | choose the knob fit |
| Three slits | thickness of the fader levers: 1.3, 1.6 or 2.1 mm |

Measure also the distance between the fader screw holes (120 and 80 mm assumed, 1.5 mm play each side), the AS5600 board (23.2 x 22.7 mm assumed) and the screws of the USB-C socket. If something differs, change the value in [parts.py](../hardware/enclosure/generator/parts.py) and run `python3 build.py`.

## Step 2 - Print

See the table in [hardware/enclosure](../hardware/enclosure/README.md). Print one deck first: you will learn from it before printing the rest.

Then, with the iron at about 220 degrees, push the M3 inserts into the 6 bosses of each module and the 3 holes of each jog housing. Go slowly, stop flush.

## Step 3 - Key boards (3 identical)

![Key board](../hardware/pcb/previews/key_board-bottom.png)

1. Solder the bottom side first: U1, U2, then resistors and capacitors. The dot on each chip must match pin 1.
2. RGB LEDs, also on the bottom, shining up through the cut-out. **The cut corner of the LED is GND**: match it with the mark on the board. Use little heat (max 3 s per pad), these LEDs are fragile.
3. Ribbon header J1 on the bottom, notch as drawn.
4. **Check:** no short between +5V and GND, nor between +3V3 and GND, with the multimeter.
5. Clip the 13 switches into the printed panel first, then push the board onto their pins, put the encoder in, and only then solder. This keeps everything aligned.

## Step 4 - Main board

![Main board](../hardware/pcb/previews/main_board-top.png)

1. Smallest parts first: U1 to U4, D1 to D3, resistors, capacitors, F1, FB1. Then the two 47 uF capacitors (long leg = +), connectors, sockets for the Picos and the DAC modules.
2. **Compare the labels of your DAC modules with the board**: SCK, BCK, DIN, LCK, GND, VIN. If the order differs, wire the module by hand.
3. Set the solder jumpers on the back of each DAC module: 1 = L, 2 = L, 3 = H, 4 = L. This selects normal filter, no de-emphasis, sound on, I2S format.
4. **Check without the Picos:** no short between +5V and GND, nor between +3V3 and GND.

Resistor and capacitor values are printed next to each part in the [schematics](../hardware/pcb/previews).

## Step 5 - Wiring and first power-up

![Wiring 1](../hardware/wiring/wiring_1_usb_keys_jogs.png)
![Wiring 2](../hardware/wiring/wiring_2_knobs_audio.png)

1. Control Pico: hold BOOTSEL, plug it in, copy [dj_diy-1.0-pico.uf2](../firmware/release). Audio Pico 2: already done in step 0.
2. Before connecting the hub to the main board, plug the hub alone and measure 5 V on its output.
3. Connect only J11 and the control Pico. The Pico LED blinks, then stays on when the PC has recognised it. Measure 3.3 V between pins 1 and 8 of J4.
4. Add one part at a time: key board A, then B, then mixer, then one jog sensor, then the knobs. **If something gets hot or the LED goes off, unplug and look for the last thing you added.**
5. Measure the USB current with a cheap USB meter, with every light on. It should stay under 500 mA.

You can watch the messages with [MIDI-OX](http://www.midiox.com) on Windows or `aseqdump` on Linux.

### Jog wheels

![Section of the jog wheel](images/jog_section.png)

From top to bottom, on one M8 x 40 bolt: platter (blue), short spacer 4.5 mm (orange), bearing, long spacer 5 mm (orange), bearing, nyloc nut, magnet cup (red), then the sensor (dark blue) on its mount (green).

1. Cover the top of the platter with conductive tape, and let the tape go under the bolt head: this is how the touch signal reaches the bearing.
2. Push the first bearing in the housing, then the long spacer, then the second bearing.
3. Put bolt, platter and short spacer through. Tighten the nut until the play disappears, then a quarter turn back: the platter must turn freely for several seconds.
4. Glue the magnet in its cup and the cup on the end of the bolt.
5. Put a strip of copper tape on the rim of the lower bearing's outer ring and solder the PLATE wire to it. Screw the sensor mount over it.
6. Screw the sensor board, chip facing the magnet. The gap must be 1 to 2 mm.
7. **Check:** the MIDI monitor shows CC 65 when you turn, note 32 when you touch the top.

Optional: glue 12 M8 nuts under the platter for more inertia.

## Step 6 - Sound

**Volume at zero, headphones on the table, not on your ears.**

1. Install [DSPi Console for Windows](https://github.com/WeebLabs/DSPi-Console-Windows) and connect to the Pico 2.
2. Set output slots 1-2 and 3-4 to **I2S** (they start as S/PDIF). Keep the default pins: data GP6 and GP7, BCK GP14, LRCLK GP15.
3. In the matrix mixer: input 1 to output 1, input 2 to output 2, **input 3 to output 3, input 4 to output 4**, all at 0 dB, everything else off.
4. Save as a preset and make it load at start.
5. Play music, turn the headphone volume up slowly, listen from a distance, then put the headphones on.

**Fallback if Windows only offers 2 channels:** in the matrix, send input 1 to outputs 1 and 2, and input 2 to outputs 3 and 4. In Mixxx choose Main on channel 1 only and Headphones on channel 2 only. Both are mono.

## Step 7 - Close

![Inside the mixer](images/inside_mixer.png)

*Mixer opened: the top shell is upside down on the left, the bottom plate is on the right. 3D render, cable colours and routes are examples: follow the [wiring diagrams](../hardware/wiring).*

1. Main board on the mixer bottom plate: 4 M3 x 6 screws beside its corners, their heads hold it. Hub and headphone amplifier with cable ties.
2. Pass the cables of the decks through the side windows, then join the modules with M3 x 12 bolts and nuts, 4 per side.
3. Bottom plates: 6 countersunk M3 x 8 per module. Rubber feet in the round marks.
4. Push on keycaps, knobs and fader caps.

Then go to the [user guide](user-guide.md).

## If something does not work

| Problem | Look at |
|---|---|
| Windows does not see the table | USB lead with power only, D+ and D- swapped, C-to-C cable with a socket without 5.1k resistors |
| One key board is dead | ribbon reversed, or the 3V3 pin |
| Lights stop after key n | LED n or n+1 is reversed or badly soldered. Data order: 1 2 3 7 6 5 4 8 9 10 11 13 12 |
| A knob works backwards | swap its two outer wires |
| A knob jumps | missing GND on that pot |
| Jog wheel silent, Mixxx log says "sensor not found" | SDA and SCL swapped, or no 3.3 V |
| Jog turns but jumps | magnet too far, off centre, or not a diametric magnet |
| Touch never or always on | PLATE wire, tape under the bolt head. You can switch the touch off in the mapping settings |
| Buzz in the headphones | move the audio wires away from the LED ribbons |
| Buzz only when the laptop charges | ground loop through the charger: try on battery |
