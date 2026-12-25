"""Builds STL (print orientation), STEP and the checked assembly. Usage: python3 build.py [part names] [--check-only]"""
import itertools
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import cadquery as cq
import trimesh

import parts as p
from parts import box, cyl, cyls, rects

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..")
FLIP = ((0, 0, 0), (1, 0, 0), 180)


def plate_of_caps(caps):
    out = None
    for n, (k, text) in enumerate(caps.items()):
        c = p.cap_for(k, text).rotate(*FLIP)
        x, y = (n % 4) * 24, (n // 4) * 24
        if k >= 12:
            x, y = 30 + (k - 12) * 40, 80
        c = c.translate((x, y, 8))
        out = c if out is None else out.add(c)
    return cq.Workplane(obj=cq.Compound.makeCompound(out.vals()))


# name: (function, turned over for printing, copies)
PRINTS = {
    "fit_test_coupon": (p.fit_coupon, True, 1),
    "deck_a_top": (lambda: p.deck_top("A"), True, 1),
    "deck_b_top": (lambda: p.deck_top("B"), True, 1),
    "mixer_top": (p.mixer_top, True, 1),
    "deck_bottom": (p.bottom_plate, False, 2),
    "mixer_bottom": (p.mixer_bottom, False, 1),
    "jog_platter": (p.platter, True, 2),
    "jog_sensor_mount": (p.sensor_mount, True, 2),
    "jog_spacer_top": (lambda: p.spacer(p.TOP_SPACER, 11.5), False, 2),
    "jog_spacer_middle": (lambda: p.spacer(p.MID_SPACER, 11.5), False, 2),
    "jog_magnet_cup": (p.magnet_cup, True, 2),
    "knob_pot": (p.knob_pot, True, 14),
    "knob_phones": (p.knob_phones, True, 1),
    "knob_encoder": (p.knob_encoder, True, 3),
    "fader_cap_tempo_1.3": (lambda: p.fader_cap(1.3, 10.5), True, 2),
    "fader_cap_tempo_1.6": (lambda: p.fader_cap(1.6, 10.5), True, 0),
    "fader_cap_tempo_2.1": (lambda: p.fader_cap(2.1, 10.5), True, 0),
    "fader_cap_60mm_1.3": (lambda: p.fader_cap(1.3, 5.5), True, 3),
    "fader_cap_60mm_1.6": (lambda: p.fader_cap(1.6, 5.5), True, 0),
    "fader_cap_60mm_2.1": (lambda: p.fader_cap(2.1, 5.5), True, 0),
    "keycaps_deck_set": (lambda: plate_of_caps(p.DECK_CAPS), False, 2),
    "keycaps_mixer_set": (lambda: plate_of_caps(p.MIXER_CAPS), False, 1),
}


# ------------------------------------------------------------------ bought parts, as simple volumes
def key_board(corner):
    x0, y0 = corner
    t = p.PCB_TOP
    out = {"pcb": box(x0, x0 + 96, y0, y0 + 96, t - 1.6, t),
           "header": box(x0 + 37.3, x0 + 58.7, y0 + 96 - 87.5, y0 + 96 - 76.5, t - 1.6 - 15, t - 1.6),
           "solder": box(x0 + 2, x0 + 94, y0 + 2, y0 + 94, t - 1.6 - 3.3, t - 1.6)}
    pts = list(p.key_points(corner).values())
    out["switches"] = rects(pts, 13.9, 13.9, t, 0).union(rects(pts, 15.6, 15.6, 0.01, 6.6)).cut(cyls(pts, 6.0, 2, 7))  # opening of the stem
    ex, ey = p.encoder_point(corner)
    out["encoder"] = box(ex - 6.5, ex + 6.5, ey - 7, ey + 7, t, t + 7).union(cyl(ex, ey, 7, t + 7, t + 13.5)).union(d_shaft(ex, ey, t, t + 20))
    return out


def d_shaft(x, y, z0, z1):
    return cyl(x, y, 6, z0, z1).cut(box(x - 4, x + 4, y + 1.5, y + 4, z1 - 12, z1 + 1))


def fader(x, y, f, vertical, lever):
    l, w, h = f["body"]
    b = box(-l / 2, l / 2, -w / 2, w / 2, -p.PANEL - h, -p.PANEL).union(box(-2, 2, -0.6, 0.6, -p.PANEL, -p.PANEL + lever))
    return (b.rotate((0, 0, 0), (0, 0, 1), 90) if vertical else b).translate((x, y, 0))


def pot(x, y, shaft=23, bush=9, body=(12, 13, 9), flat=True):
    a, b, c = body
    return box(x - a / 2, x + a / 2, y - b / 2, y + b / 2, -p.PANEL - c, -p.PANEL).union(cyl(x, y, bush, -p.PANEL, 2.5)).union((d_shaft if flat else lambda a, b, c, d: cyl(a, b, 6, c, d))(x, y, 0, shaft - p.PANEL))


def deck_assembly(name):
    j = lambda s: s.translate((*p.JOG, 0))
    a = {f"deck_{name}_top": p.deck_top(name), "bottom": p.bottom_plate(),
         "platter": j(p.platter()), "top_spacer": j(p.spacer(p.TOP_SPACER, 11.5).translate((0, 0, -p.PANEL))),
         "middle_spacer": j(p.spacer(p.MID_SPACER, 11.5).translate((0, 0, -15))),
         "magnet_cup": j(p.magnet_cup()), "sensor_mount": j(p.sensor_mount())}
    b = {f"board_{k}": v for k, v in key_board(p.DECK_KEYS).items()}
    ring = lambda z: cyl(0, 0, 22, z - 7, z).cut(cyl(0, 0, 8, z - 8, z + 1))
    b["bearings"] = j(ring(-3).union(ring(-15)))
    head = p.PLATTER_Z + p.PLATTER_H - 6
    b["bolt"] = j(cq.Workplane("XY", origin=(0, 0, head)).polygon(6, 15).extrude(5.3).union(cyl(0, 0, 8, head - 40, head))
                  .union(cq.Workplane("XY", origin=(0, 0, -30)).polygon(6, 15).extrude(8)))
    b["magnet"] = j(cyl(0, 0, 6, p.MAGNET_FACE, p.MAGNET_FACE + 2.5))
    sx, sy, st = p.SENSOR_PCB
    b["sensor"] = j(box(-sx / 2, sx / 2, -sy / 2, sy / 2, p.SENSOR_TOP - st, p.SENSOR_TOP).union(box(-3, 3, -2.5, 2.5, p.SENSOR_TOP, p.SENSOR_TOP + 1.6)))
    b["sensor_screws"] = j(cyls([(-sx / 2 - 2.2, 0), (sx / 2 + 2.2, 0)], 5.6, p.SENSOR_TOP - st - 2, p.SENSOR_TOP - st))
    b["tempo_fader"] = fader(*p.TEMPO_POS, p.TEMPO, True, 15)
    b["fx_pot"] = pot(*p.FX_POS)
    a["fx_knob"] = p.knob_pot().translate((*p.FX_POS, p.KNOB_GAP))
    a["tempo_cap"] = p.fader_cap(1.3, 10.5).translate((*p.TEMPO_POS, 1.5))
    a.update(caps(p.DECK_KEYS, p.DECK_CAPS))
    return a, b


def caps(corner, names):
    pts = p.key_points(corner)
    out = {f"cap_{k}": p.cap_for(k, t).translate((*pts[k], p.CAP_Z)) for k, t in names.items()}
    out["encoder_knob"] = p.knob_encoder().translate((*p.encoder_point(corner), p.KNOB_GAP))
    return out


def mixer_assembly():
    a = {"mixer_top": p.mixer_top(), "bottom": p.mixer_bottom()}
    b = {f"board_{k}": v for k, v in key_board(p.MIX_KEYS).items()}
    for i, x in enumerate(p.STRIP_X):
        for y in p.STRIP_Y:
            b[f"pot_{i}_{y}"] = pot(x, y)
            a[f"knob_{i}_{y}"] = p.knob_pot().translate((x, y, p.KNOB_GAP))
        b[f"volume_{i}"] = fader(x, p.VOLUME_Y, p.FADER, True, 10)
        a[f"volume_cap_{i}"] = p.fader_cap(1.3, 5.5).translate((x, p.VOLUME_Y, 1.5))
    b["xfader"] = fader(*p.XFADER, p.FADER, False, 10)
    a["xfader_cap"] = p.fader_cap(1.3, 5.5).rotate((0, 0, 0), (0, 0, 1), 90).translate((*p.XFADER, 1.5))
    for x, n in p.CENTER_KNOBS:
        phones = n == "PHONES"
        b["pot_" + n] = pot(x, p.CENTER_Y, 15, 7, (10, 12, 12), False) if phones else pot(x, p.CENTER_Y)
        a["knob_" + n] = (p.knob_phones() if phones else p.knob_pot()).translate((x, p.CENTER_Y, p.KNOB_GAP))
    x0, y0 = p.PCB_POS
    z = p.FLOOR + p.PCB_LIFT
    y = lambda v: y0 + 100 - v  # PCB drawings count y from the rear edge
    b["main_pcb"] = box(x0, x0 + 100, y0, y0 + 100, z, z + 1.6)
    t = z + 1.6
    b["picos"] = box(x0 + 3.5, x0 + 25.6, y(54), y(1), t, t + 14).union(box(x0 + 74.5, x0 + 96.6, y(54), y(1), t, t + 14))
    b["usb_plugs"] = box(x0 + 8.5, x0 + 20.5, y(1), y(-26), t + 8, t + 16).union(box(x0 + 79.5, x0 + 91.5, y(1), y(-26), t + 8, t + 16))
    b["dac_modules"] = box(x0 + 61.6, x0 + 96.7, y(94), y(58), t, t + 13)
    b["idc_plugs"] = box(x0 + 26, x0 + 69.5, y(26), y(1.8), t, t + 15)
    b["hub"] = box(38, 78, 175, 196, p.FLOOR, p.FLOOR + 14)
    b["phones_amp"] = box(105, 131, 182, 208, p.FLOOR, p.FLOOR + 10)
    b["phones_jack"] = box(17, 27, 2.1, 18, -29, -19)
    b["usb_c"] = box(42, 62, p.L - 22, p.L - 3.1, -29, -19)
    b["master_jack"] = box(115, 125, p.L - 18, p.L - 2.1, -29, -19)
    a.update(caps(p.MIX_KEYS, p.MIXER_CAPS))
    return a, b


ALLOWED = {("magnet_cup", "bolt"), ("magnet_cup", "magnet"), ("bearings", "bolt")}


def volume(a, b):
    ba, bb = a.combine().val().BoundingBox(), b.combine().val().BoundingBox()
    for lo, hi in (("xmin", "xmax"), ("ymin", "ymax"), ("zmin", "zmax")):
        if getattr(ba, hi) <= getattr(bb, lo) + 1e-3 or getattr(bb, hi) <= getattr(ba, lo) + 1e-3:
            return 0.0
    r = a.intersect(b)
    return sum(s.Volume() for s in r.solids().vals())


def check(which):
    printed, bought = mixer_assembly() if which == "mixer" else deck_assembly(which)
    parts = {**printed, **bought}
    problems = []
    for (na, a), (nb, b) in itertools.combinations(parts.items(), 2):
        if na.startswith("board_") and nb.startswith("board_"):
            continue  # one soldered board
        v = volume(a, b)
        if v > 0.5 and (na, nb) not in ALLOWED and (nb, na) not in ALLOWED:
            problems.append(f"{which}: {na} / {nb}: {v:.1f} mm3")
    # keys fully pressed (4 mm) must not hit the panel or the switch housing
    for n, c in printed.items():
        if n.startswith("cap_"):
            for other in (next(iter(printed)), "board_switches"):
                v = volume(c.translate((0, 0, -4.0)), parts[other])
                if v > 0.5:
                    problems.append(f"{which}: pressed {n} / {other}: {v:.1f} mm3")
    if which == "B":  # same as deck A, mirrored side openings only
        return which, len(parts), problems
    asm = cq.Assembly(name=which)
    for n, s in parts.items():
        color = (0.15, 0.16, 0.18) if n.endswith("_top") else (0.25, 0.26, 0.28) if n == "bottom" else (0.95, 0.95, 0.92) if n.startswith("cap_") else (0.1, 0.1, 0.1) if n in printed else (0.1, 0.45, 0.25) if "pcb" in n else (0.65, 0.66, 0.68)
        asm.add(s, name=n, color=cq.Color(*color))
    asm.export(os.path.join(OUT, "step", f"assembly_{'mixer' if which == 'mixer' else 'deck_' + which.lower()}.step"))
    return which, len(parts), problems


def export(name):
    fn, flip, copies = PRINTS[name]
    s = fn()
    solids = s.solids().vals()
    if not name.startswith("keycaps"):
        cq.exporters.export(s, os.path.join(OUT, "step", name + ".step"))
        assert len(solids) == 1, f"{name}: {len(solids)} separate bodies"
    assert all(x.isValid() for x in solids), name
    if flip:
        s = s.rotate(*FLIP)
    bb = s.combine().val().BoundingBox() if not name.startswith("keycaps") else s.val().BoundingBox()
    s = s.translate((-bb.xmin, -bb.ymin, -bb.zmin))
    path = os.path.join(OUT, "stl", name + ".stl")
    cq.exporters.export(s, path, tolerance=0.03, angularTolerance=0.15)
    mesh = trimesh.load(path)
    mesh.merge_vertices(digits_vertex=4)
    mesh.update_faces(mesh.nondegenerate_faces())
    mesh.export(path)
    assert mesh.is_watertight, f"{name}: open mesh"
    return name, copies, (round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)), sum(x.Volume() for x in solids) / 1000, sum(x.Area() for x in solids) / 100


if __name__ == "__main__":
    bad = []
    only = [a for a in sys.argv[1:] if not a.startswith("-")]  # names of the parts to rebuild, default all
    with ProcessPoolExecutor(4) as ex:
        checks = [ex.submit(check, w) for w in ("mixer", "A", "B")]
        builds = [] if "--check-only" in sys.argv else [ex.submit(export, n) for n in PRINTS if not only or n in only]
        total = 0
        for b in builds:
            name, copies, size, cm3, cm2 = b.result()
            grams = 1.24 * min(cm3, cm2 * 0.12 + max(0, cm3 - cm2 * 0.12) * 0.2)  # 3 walls of 0.4 + 20 % infill
            total += grams * copies
            print(f"{name:22} x{copies:<2} {str(size):24} {cm3:7.1f} cm3  ~{grams:5.0f} g each")
        if builds:
            print(f"filament, all copies: ~{total:.0f} g (estimate, the slicer decides)")
        for c in checks:
            which, n, problems = c.result()
            print(f"assembly {which}: {n} bodies checked, {len(problems)} collisions")
            bad += problems
    print("\n".join(bad))
    sys.exit(bool(bad))
