# DJ_DIY

An open source 2-deck DJ controller for [Mixxx](https://mixxx.org) that you print, solder and repair yourself. One USB-C cable carries the controls, the main sound output and the headphone output.

### [Explore it in 3D in your browser](https://mafuo-git.github.io/DJ_DIY/viewer/)

![DJ_DIY](docs/images/table.png)

*All pictures are 3D renders made from the real CAD and PCB files, no photo yet. Bought modules and cable runs are drawn as examples, and the labels are shown filled with white paint (optional).*

| ![On a desk](docs/images/desk.png) | ![Jog wheel and keys](docs/images/closeup_deck.png) |
|---|---|
| ![Mixer](docs/images/closeup_mixer.png) | ![Rear connectors](docs/images/rear.png) |

## See it in 3D

[![3D viewer](docs/images/viewer.jpg)](https://mafuo-git.github.io/DJ_DIY/viewer/)

**[Open the 3D viewer](https://mafuo-git.github.io/DJ_DIY/viewer/)**, in English or French, nothing to install. Turn the controller around, cut it open, take it apart, follow the assembly step by step and see how each part works.

Offline: download the repository and open `docs/viewer/index.html` in a browser.

> **Status: design complete, first prototype not built yet.** Everything here was checked on a computer (see [validation](docs/validation.md)). Nothing has been tested on real hardware. Follow the order of the build guide: it tests the risky points first, for a few euros.

## What you get

- 2 decks with 128 mm jog wheels on ball bearings, contactless magnetic sensors (4096 steps per turn), touch-sensitive top
- 39 mechanical keys with RGB light: hot cues, loop rolls, beat jumps, effects, samplers, transport
- 3-band EQ, gain and filter per channel with centre clicks, two 60 mm volume faders, crossfader, two 100 mm tempo faders
- Built-in sound card: separate master and headphone outputs, headphone volume knob
- 510 x 270 x 50 mm, made of three 170 x 270 mm modules that fit common printers
- Control messages computed in the controller: Mixxx only receives what changed

## Folders

| Folder | Content |
|---|---|
| [docs](docs) | [Build guide](docs/build-guide.md), [user guide](docs/user-guide.md), [validation](docs/validation.md), [design notes](docs/design-notes.md), [MIDI protocol](docs/midi-protocol.md), [3D viewer](https://mafuo-git.github.io/DJ_DIY/viewer/) |
| [bom](bom) | Shopping list with links, prices and honest total |
| [hardware/enclosure](hardware/enclosure) | STL files ready to print, STEP files, parametric CadQuery source |
| [hardware/pcb](hardware/pcb) | Schematics, boards, Gerber files (KiCad format, import into EasyEDA Pro not tested yet) |
| [hardware/wiring](hardware/wiring) | Visual wiring diagrams |
| [firmware](firmware) | Controller firmware, tests and ready-to-flash file |
| [mixxx-mapping](mixxx-mapping) | Mixxx mapping and tests |

## Start here

1. Read the [validation page](docs/validation.md): what is proven, what is not.
2. Buy one Pico 2 and do the [audio gate test](docs/build-guide.md#step-0---audio-gate-test-before-buying-the-rest).
3. Follow the [build guide](docs/build-guide.md), then the [user guide](docs/user-guide.md).

## Room to grow

The main board has an expansion header with 5 analog inputs, I2C, a serial port and one more LED line. The mixer panel hides 5 knock-outs for extra knobs. Each module can be replaced alone.

## License

[CC BY-NC 4.0](LICENSE). The sound card runs the separate [DSPi firmware](https://github.com/WeebLabs/DSPi) (GPL-3.0), which is not included here. The renders use component models from the [KiCad library](https://gitlab.com/kicad/libraries/kicad-packages3D) (CC BY-SA 4.0 with exception for designs), and so does the 3D viewer, which includes [three.js](https://threejs.org) (MIT).
