# Circuit boards

| Board | Size | Quantity used | To order |
|---|---|---|---|
| key_board | 96 x 96 mm | 3 | [key_board-gerbers.zip](fabrication/key_board-gerbers.zip) |
| main_board | 100 x 100 mm | 1 | [main_board-gerbers.zip](fabrication/main_board-gerbers.zip) |

Order settings: 2 layers, 1.6 mm, 1 oz copper, any colour, everything else on default.

**Before ordering**, put the real Pico, encoder, switch and DAC module on a 1:1 paper print of the board.

- Schematics: [key board](previews/key_board-schematic.pdf), [main board](previews/main_board-schematic.pdf)
- Sources: `.kicad_sch` and `.kicad_pcb`, KiCad 7 format
- **EasyEDA Pro:** *File > Import > KiCad*, choose the project files. Keep the KiCad files as reference, and compare the Gerbers if you export from EasyEDA. We have not tried this import.
- `generator/` holds the Python source of the boards. The nets are described once in `design.py`; schematic, board, wiring diagram and enclosure all read it.
