# Firmware

Ready to use: [release/dj_diy-1.0-pico.uf2](release). Hold BOOTSEL, plug the Pico in, copy the file.

## Build

Needs [pico-sdk 2.1.1](https://github.com/raspberrypi/pico-sdk), CMake, arm-none-eabi-gcc.

```
export PICO_SDK_PATH=/path/to/pico-sdk
cmake -S . -B build -DPICO_BOARD=pico -DCMAKE_BUILD_TYPE=Release
cmake --build build
```

`-DPICO_BOARD=pico2` also compiles, but only the Pico version was run in the emulator.

## Test

```
gcc -O1 -fsanitize=address,undefined -Isrc test/test_logic.c src/logic.c -o t && ./t
cd test/emulator && npm install && npm run bootrom && npm test
```

## Files

| File | Role |
|---|---|
| `src/board.h` | pins and options (AUX knobs, LED current) |
| `src/protocol.h` | MIDI numbers |
| `src/logic.c` | filtering and decoding, no hardware access, tested on the PC |
| `src/main.c` | hardware and main loop |
| `src/dj_diy.pio` | LED output and touch measurement |

The USB id 0x1209:0x0001 is the [pid.codes](https://pid.codes/1209/0001/) test id: fine for your own table. Ask for a real one before giving or selling tables.
