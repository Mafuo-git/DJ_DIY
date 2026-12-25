# Enclosure

Files in `stl/` are already in printing position. No supports needed. `step/` opens in SolidWorks or Fusion 360.

| STL | Copies | Material | Settings | About |
|---|---|---|---|---|
| fit_test_coupon | 1 | same as enclosure | 0.2 mm | 22 g |
| deck_a_top, deck_b_top | 1 each | PETG or PLA | 0.2 mm, 4 walls, 20 % | 280 g each |
| mixer_top | 1 | PETG or PLA | same | 264 g |
| deck_bottom | 2 | PETG or PLA | same | 136 g each |
| mixer_bottom | 1 | PETG or PLA | same | 138 g |
| jog_platter | 2 | PETG or PLA | same | 69 g each |
| jog_sensor_mount | 2 | PETG | 0.16 mm | 9 g each |
| jog_spacer_top, jog_spacer_middle | 2 each | PETG | 100 % | 1 g |
| jog_magnet_cup | 2 | any | 0.12 mm | 1 g |
| knob_pot | 14 | any | 0.12 mm | 3 g each |
| knob_encoder | 3 | any | 0.12 mm | 4 g each |
| knob_phones | 1 | any | 0.12 mm | 2 g |
| fader_cap_tempo_* | 2 | any | choose the lever thickness | 3 g each |
| fader_cap_60mm_* | 3 | any | choose the lever thickness | 2 g each |
| keycaps_deck_set | 2 | **translucent** | 0.12 mm | 21 g each |
| keycaps_mixer_set | 1 | **translucent** | 0.12 mm | 21 g |

About 1.5 kg in total. Weights are estimates, your slicer gives the real ones.

- Visible faces lie on the plate: a textured plate gives a clean grained finish.
- Keep the table out of a hot car if you print in PLA, it softens near 60 degrees. PETG is safer.
- To colour the labels, pause after 0.4 mm and change filament, or fill them with paint.

## Change something

All sizes are in [generator/parts.py](generator/parts.py). `python3 build.py` rebuilds everything and refuses to finish if two parts collide. `python3 build.py mixer_top` rebuilds one part. Needs `pip install cadquery trimesh`.
