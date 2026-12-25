"""DJ_DIY enclosure: every dimension and every printed part (CadQuery).

Coordinates of a tile, in mm: x to the right, y away from the user, z up. z = 0 is the top face of the panel.
Values marked MEASURE depend on the seller: check them on the received part, then run build.py again.
"""
import math
import os
import sys

import cadquery as cq

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../pcb/generator"))
from design import ENC_POS, KEY_POS  # noqa: E402  same source as the PCB: keys always line up

# ---- tiles
W, L = 170, 270            # one tile, three tiles side by side = 510 x 270
PANEL = 3.0                # top panel thickness
WALL = 3.0
FLOOR = -47.0              # inside face of the bottom plate
BOTTOM = 2.4               # bottom plate thickness
INSERT_D, INSERT_H = 4.0, 7.0    # M3 heat-set insert, 4.2 to 4.6 mm outside (MEASURE)
BOSSES = [(8, 8), (W - 8, 8), (8, L - 8), (W - 8, L - 8), (W / 2, 6.5), (W / 2, L - 6.5)]
JOINTS = [(30, -38), (90, -38), (180, -38), (240, -38)]     # y, z of the bolts between tiles
WINDOW = (118, 160, -42, -18)                            # y0, y1, z0, z1 of the cable window

# ---- keys
KEY_BOARD = 96.0
MX_HOLE, MX_CLIP, MX_POCKET = 14.0, 1.5, 16.2
PCB_TOP = -5.0             # switch standard: PCB is 5.0 mm under the top of the plate
ENC_HOLE = 14.8

# ---- pots and faders
POT_HOLE = 9.4             # RK11, M9x0.75
SMALL_POT_HOLE = 7.4       # RK097G, M7
SLOT_W = 3.2
TEMPO = dict(travel=100, holes=120, body=(128, 13, 12))   # MEASURE hole distance
FADER = dict(travel=60, holes=80, body=(88, 13, 12))      # MEASURE
FADER_PLAY = 1.5           # screw slots accept +-1.5 mm

# ---- deck layout
DECK_KEYS = (14, 12)
JOG = (74, 184)
TEMPO_POS = (152, 80)
FX_POS = (152, 235)

# ---- mixer layout
MIX_KEYS = (37, 50)
STRIP_X = (18, 152)
STRIP_Y = (250, 226, 202, 178, 154)
STRIP_NAMES = ("GAIN", "HIGH", "MID", "LOW", "FILTER")
VOLUME_Y = 88
XFADER = (85, 28)
CENTER_KNOBS = ((52, "MASTER"), (85, "CUE MIX"), (118, "PHONES"))
CENTER_Y = 235
AUX_Y, AUX_X = 187, (43, 64, 85, 106, 127)               # knock-outs for five more pots
PCB_POS = (35, 26)         # main board corner on the bottom plate, 100 x 100 mm
PCB_LIFT = 4.0
PCB = 100.0

# ---- jog wheel stack
PLATTER_D, PLATTER_H, PLATTER_Z = 128.0, 10.0, 1.5
BEARING_D, BEARING_H, SEAT = 22.0, 7.0, 0.12
HOUSING_Z = -22.0          # lower face of the second bearing
SENSOR_PCB = (23.2, 22.7, 1.6)   # MEASURE
SENSOR_IC_H = 1.6
MAGNET = (6.0, 2.5)
MAGNET_FACE = -38.0
AIR_GAP = 1.5
SENSOR_TOP = MAGNET_FACE - AIR_GAP - SENSOR_IC_H          # component side of the AS5600 board
JOG_SCREWS = [(19.5 * math.cos(math.radians(a)), 19.5 * math.sin(math.radians(a))) for a in (90, 210, 330)]


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY", origin=((x0 + x1) / 2, (y0 + y1) / 2, z0)).box(x1 - x0, y1 - y0, z1 - z0, centered=(True, True, False))


def cyl(x, y, d, z0, z1):
    return cq.Workplane("XY", origin=(x, y, z0)).circle(d / 2).extrude(z1 - z0)


def cyls(points, d, z0, z1):
    return cq.Workplane("XY", origin=(0, 0, z0)).pushPoints(points).circle(d / 2).extrude(z1 - z0)


def rects(points, w, h, z0, z1):
    return cq.Workplane("XY", origin=(0, 0, z0)).pushPoints(points).rect(w, h).extrude(z1 - z0)


def label(shape, text, x, y, size=4.2, depth=0.4, z=0.0, align="center"):
    t = cq.Workplane("XY", origin=(x, y, z - depth)).text(text, size, depth + 0.1, combine=False, kind="bold", halign=align)
    return shape.cut(t)


def key_points(corner):
    return {k: (corner[0] + x, corner[1] + KEY_BOARD - y) for k, (x, y) in KEY_POS.items()}


def encoder_point(corner):
    return corner[0] + ENC_POS[0], corner[1] + KEY_BOARD - ENC_POS[1]


# ------------------------------------------------------------------ top shells
def shell(windows, joints):
    s = box(0, W, 0, L, FLOOR, 0).edges("|Z").fillet(4)
    s = s.cut(box(WALL, W - WALL, WALL, L - WALL, FLOOR - 1, -PANEL))
    s = s.faces(">Z").edges().chamfer(0.8)
    body = box(0, W, 0, L, FLOOR, -1).edges("|Z").fillet(4)
    s = s.union(cyls(BOSSES[:4], 11, FLOOR, -PANEL).union(cyls(BOSSES[4:], 10, FLOOR, -PANEL)).intersect(body))
    s = s.union(box(W / 2 - 5, W / 2 + 5, 1, 7, FLOOR, -PANEL)).union(box(W / 2 - 5, W / 2 + 5, L - 7, L - 1, FLOOR, -PANEL))
    s = s.cut(cyls(BOSSES, INSERT_D, FLOOR - 1, FLOOR + INSERT_H))
    s = s.cut(cyls(BOSSES, 3.2, FLOOR, FLOOR + 12))
    for side in ("left", "right"):
        x0 = -1 if side == "left" else W - WALL - 1
        if side in windows:
            y0, y1, z0, z1 = WINDOW
            s = s.cut(box(x0, x0 + WALL + 2, y0, y1, z0, z1).edges("|X").fillet(4))
        if side in joints:
            s = s.cut(cq.Workplane("YZ", origin=(x0, 0, 0)).pushPoints(JOINTS).circle(1.7).extrude(WALL + 2))
    return s


def cut_keys(s, corner):
    pts = list(key_points(corner).values())
    s = s.cut(rects(pts, MX_HOLE, MX_HOLE, -PANEL - 1, 1))
    s = s.cut(rects(pts, MX_POCKET, MX_POCKET, -PANEL - 1, -MX_CLIP))
    return s.cut(rects([encoder_point(corner)], ENC_HOLE, ENC_HOLE, -PANEL - 1, 1))


def cut_fader(s, x, y, f, vertical):
    a = 90 if vertical else 0
    wp = lambda pts, length, w: (cq.Workplane("XY", origin=(x, y, -PANEL - 1)).transformed(rotate=(0, 0, a))
                                 .pushPoints(pts).slot2D(length, w).extrude(PANEL + 2))
    s = s.cut(wp([(0, 0)], f["travel"] + 6 + SLOT_W, SLOT_W))
    s = s.cut(wp([(-f["holes"] / 2, 0), (f["holes"] / 2, 0)], 3.4 + 2 * FADER_PLAY, 3.4))
    for e in (-1, 1):  # countersink so that the screw heads stay flush
        px, py = (x, y + e * f["holes"] / 2) if vertical else (x + e * f["holes"] / 2, y)
        s = s.cut(cq.Workplane("XY", origin=(px, py, -1.7)).circle(1.7).workplane(offset=1.8).circle(3.5).loft())
    # scale marks
    for i in range(-5, 6):
        d = f["travel"] / 10 * i
        n = 5 if i % 5 == 0 else 3
        for e in (-1, 1):
            m = box(-n / 2, n / 2, -0.35, 0.35, -0.4, 1)
            px, py = (e * 10.5, d) if vertical else (d, e * 10.5)
            m = m if vertical else m.rotate((0, 0, 0), (0, 0, 1), 90)
            s = s.cut(m.translate((x + px, y + py, 0)))
    return s


def deck_top(name):
    side = "right" if name == "A" else "left"       # wall that touches the mixer
    s = shell({side}, {side})
    s = cut_keys(s, DECK_KEYS)
    s = cut_fader(s, *TEMPO_POS, TEMPO, True)
    s = s.cut(cyl(*FX_POS, POT_HOLE, -PANEL - 1, 1))
    # bearing housing
    x, y = JOG
    screws = [(x + a, y + b) for a, b in JOG_SCREWS]
    h = cyl(x, y, 31, HOUSING_Z, -PANEL + 0.1).union(cyls(screws, 10, HOUSING_Z, -PANEL + 0.1))
    for a in (90, 210, 330):
        h = h.union(box(10, 19.5, -5, 5, HOUSING_Z, -PANEL + 0.1).rotate((0, 0, 0), (0, 0, 1), a).translate((x, y, 0)))
    for a in range(0, 360, 60):  # ribs: the panel must not flex under the hand
        r = box(14, 46, -1.5, 1.5, -13, -PANEL + 0.1).rotate((0, 0, 0), (0, 0, 1), a + 30)
        h = h.union(r.translate((x, y, 0)))
    s = s.union(h)
    s = s.cut(cyl(x, y, BEARING_D + SEAT, HOUSING_Z - 1, -PANEL)).cut(cyl(x, y, 14, -PANEL - 1, 1))
    s = s.cut(cyls(screws, INSERT_D, HOUSING_Z - 1, HOUSING_Z + INSERT_H))
    s = label(s, "FX", FX_POS[0], FX_POS[1] - 14)
    s = label(s, "TEMPO", TEMPO_POS[0], TEMPO_POS[1] + 70)
    s = label(s, "+", TEMPO_POS[0], TEMPO_POS[1] - 68, 6)
    s = label(s, name, 154, 258, 9)
    return label(s, "LOOP", encoder_point(DECK_KEYS)[0] + 21, encoder_point(DECK_KEYS)[1], 4)


def mixer_top():
    s = shell({"left", "right"}, {"left", "right"})
    s = cut_keys(s, MIX_KEYS)
    for x in STRIP_X:
        s = s.cut(cyls([(x, y) for y in STRIP_Y], POT_HOLE, -PANEL - 1, 1))
        for y, n in zip(STRIP_Y, STRIP_NAMES):
            if n == "FILTER":   # nothing in front of the last knob
                s = label(s, n, x, y - 12, 3.6)
            elif x < W / 2:     # beside the knob: below it, the next knob would hide the text
                s = label(s, n, x + 10.5, y, 3.6, align="left")
            else:
                s = label(s, n, x - 10.5, y, 3.6, align="right")
        s = cut_fader(s, x, VOLUME_Y, FADER, True)
    s = cut_fader(s, *XFADER, FADER, False)
    for x, n in CENTER_KNOBS:
        s = s.cut(cyl(x, CENTER_Y, SMALL_POT_HOLE if n == "PHONES" else POT_HOLE, -PANEL - 1, 1))
        s = label(s, n, x, CENTER_Y - 14)
    # knock-outs for the AUX pots: 0.6 mm skin on the visible side, drill it out when needed
    s = s.cut(cyls([(x, AUX_Y) for x in AUX_X], POT_HOLE, -PANEL - 1, -0.6))
    s = label(s, "DJ_DIY", W / 2, 212, 11)
    s = label(s, "BROWSE", encoder_point(MIX_KEYS)[0] + 13, encoder_point(MIX_KEYS)[1], 3.6, align="left")
    # headphone jack, front wall. The wall is thinned to 2 mm for the short thread.
    front = lambda x, d, y0, y1: cq.Workplane("XZ", origin=(x, y1, -24)).circle(d / 2).extrude(y1 - y0)
    s = s.cut(front(22, 6.3, -1, 5)).cut(front(22, 15, 2, 5))
    # USB-C and master output, rear wall
    s = s.cut(cq.Workplane("XZ", origin=(52, L + 1, -24)).slot2D(9.8, 4.0).extrude(5))
    s = s.cut(cq.Workplane("XZ", origin=(52, L + 1, -24)).pushPoints([(-9, 0), (9, 0)]).slot2D(5.2, 3.2).extrude(5))  # MEASURE
    s = s.cut(front(120, 6.3, L - 5, L + 1)).cut(front(120, 15, L - 5, L - 2))
    return s


# ------------------------------------------------------------------ bottom plates
def bottom_plate():
    s = box(0, W, 0, L, FLOOR - BOTTOM, FLOOR).edges("|Z").fillet(4)
    s = s.cut(cyls(BOSSES, 3.4, FLOOR - BOTTOM - 1, FLOOR + 1))
    for p in BOSSES:
        s = s.cut(cq.Workplane("XY", origin=(*p, FLOOR - BOTTOM)).circle(3.4).workplane(offset=1.8).circle(1.7).loft())
    # shallow marks for the rubber feet
    return s.cut(cyls([(22, 22), (W - 22, 22), (22, L - 22), (W - 22, L - 22)], 10.5, FLOOR - BOTTOM - 1, FLOOR - BOTTOM + 0.6))


def mixer_bottom():
    s = bottom_plate()
    x0, y0 = PCB_POS
    lift = FLOOR + PCB_LIFT
    c = 0.4
    for sx in (0, 1):
        for sy in (0, 1):
            cx, cy = x0 + sx * PCB, y0 + sy * PCB
            dx, dy = (1 if sx else -1), (1 if sy else -1)
            post = box(*sorted((cx - dx * 2.2, cx + dx * 9)), *sorted((cy - dy * 2.2, cy + dy * 6)), FLOOR - 0.1, lift + 1.4)
            post = post.cut(box(*sorted((cx - dx * 5, cx + dx * c)), *sorted((cy - dy * 5, cy + dy * c)), lift, lift + 5))
            # M3 screw next to the corner: its head holds the board
            s = s.union(post).cut(cyl(cx + dx * 2.6, cy - dy * 0.1 + dy * 2.6, 2.7, FLOOR - BOTTOM + 0.8, lift + 5))
        ex = x0 + sx * PCB
        s = s.union(box(*sorted((ex + (2.0 if not sx else -2.0), ex + (-4 if not sx else 4))), y0 + 48, y0 + 53, FLOOR - 0.1, lift))
    # cable tie slots for the USB hub and the headphone amplifier
    for hx, hy in ((58, 185), (118, 195)):
        for d in (-13, 13):
            s = s.cut(rects([(hx + d - 4, hy), (hx + d + 4, hy)], 2, 6, FLOOR - BOTTOM - 1, FLOOR + 1))
    return s


# ------------------------------------------------------------------ jog wheel
def platter():
    z0, z1 = PLATTER_Z, PLATTER_Z + PLATTER_H
    s = cyl(0, 0, PLATTER_D, z0, z1).edges().chamfer(1.0)
    n = 72  # finger grip on the rim
    s = s.cut(cyls([(PLATTER_D / 2 * math.cos(2 * math.pi * i / n), PLATTER_D / 2 * math.sin(2 * math.pi * i / n)) for i in range(n)], 2.4, z0 - 1, z1 + 1))
    s = s.cut(cyl(0, 0, 8.2, z0 - 1, z1 + 1))
    s = s.cut(cq.Workplane("XY", origin=(0, 0, z1 - 6)).polygon(6, 13.25 / math.cos(math.pi / 6)).extrude(7))
    # finger dimple, and 12 optional pockets for M8 nuts (ballast) under the rim
    s = s.cut(cq.Workplane("XY").sphere(22).translate((0, 46, z1 + 19.5)))
    ring = [(50 * math.cos(math.radians(a)), 50 * math.sin(math.radians(a))) for a in range(15, 375, 30)]
    return s.cut(cq.Workplane("XY", origin=(0, 0, z0 - 1)).pushPoints(ring).polygon(6, 13.3 / math.cos(math.pi / 6)).extrude(6.8 + 1))


def spacer(length, od):
    return cyl(0, 0, od, 0, length).cut(cyl(0, 0, 8.3, -1, length + 1))


TOP_SPACER = PLATTER_Z + PANEL             # platter to first bearing
MID_SPACER = -HOUSING_Z - PANEL - 2 * BEARING_H


def magnet_cup():
    """Slides on the end of the M8 bolt (glue) and centres the magnet."""
    z0, z1 = MAGNET_FACE, -30.4
    s = cyl(0, 0, 14, z0, z1).cut(cyl(0, 0, 8.15, -35.0, z1 + 1))
    return s.cut(cyl(0, 0, MAGNET[0] + 0.15, z0 - 1, z0 + MAGNET[1]))


def sensor_mount():
    """Holds the bearings in the housing and the AS5600 board under the magnet."""
    top, low = HOUSING_Z, SENSOR_TOP + 1.0
    s = cyl(0, 0, 31, low, top).union(cyls(JOG_SCREWS, 10, top - 5, top))
    for a in (90, 210, 330):
        s = s.union(box(10, 19.5, -5, 5, top - 5, top).rotate((0, 0, 0), (0, 0, 1), a))
    s = s.union(box(-19.5, 19.5, -4.5, 4.5, low, top))
    s = s.cut(cyl(0, 0, 19, low - 1, top + 1))
    s = s.cut(cyls(JOG_SCREWS, 3.4, top - 6, top + 1)).cut(cyls(JOG_SCREWS, 7, low - 5, top - 5))
    # four feet: the solder joints of the sensor board do not touch the plastic
    a, b = SENSOR_PCB[0] / 2 - 1.2, SENSOR_PCB[1] / 2 - 1.2
    s = s.union(rects([(x, y) for x in (-a, a) for y in (-b, b)], 2.4, 2.4, SENSOR_TOP, low + 2).intersect(cyl(0, 0, 36, SENSOR_TOP, low + 2)))
    s = s.union(rects([(x, y) for x in (-a, a) for y in (-b, b)], 4, 4, low, low + 6).cut(cyl(0, 0, 19, low - 1, top)))
    # two self-tapping M3 screws, their heads clamp the board edges
    return s.cut(cyls([(-SENSOR_PCB[0] / 2 - 2.2, 0), (SENSOR_PCB[0] / 2 + 2.2, 0)], 2.7, low - 1, low + 12))


# ------------------------------------------------------------------ knobs and caps
def knob(d, h, bore, bore_top, cavity, pointer=True):
    """bore(h0, h1) returns the shaft hole; cavity = (diameter, height) for nut or bushing."""
    s = cyl(0, 0, d, 0, h).faces(">Z").edges().chamfer(1.2)
    n = round(d * 1.25)
    s = s.cut(cyls([((d / 2 + 0.35) * math.cos(2 * math.pi * i / n), (d / 2 + 0.35) * math.sin(2 * math.pi * i / n)) for i in range(n)], 1.6, 3, h + 1))
    s = s.cut(bore(-1, bore_top)).cut(cyl(0, 0, cavity[0], -1, cavity[1]))
    if pointer:
        s = s.cut(box(-0.8, 0.8, d / 2 - 6, d / 2 + 1, h - 0.8, h + 1)).cut(box(-0.8, 0.8, d / 2 - 0.9, d / 2 + 1, 2, h + 1))
    return s


def d_bore(play=0.1, flat=9.0):
    """6 mm shaft, 4.5 mm across the flat, flat on the last millimetres only."""
    return lambda z0, z1: cyl(0, 0, 6 + play, z0, z1).cut(box(-5, 5, 1.5 + play / 2, 5, z1 - flat, z1 + 1))


def round_bore(d=6.05):
    return lambda z0, z1: cyl(0, 0, d, z0, z1).union(box(-0.5, 0.5, -d / 2 - 1, d / 2 + 1, z0, z1))


KNOB_GAP = 1.0             # knob to panel
knob_pot = lambda play=0.1: knob(16, 20.5, d_bore(play), 23 - PANEL - KNOB_GAP + 0.4, (13.6, 4.0))     # RK11, 23 mm shaft
knob_phones = lambda: knob(16, 14, round_bore(), 15 - PANEL - KNOB_GAP + 0.4, (12.5, 3.6))              # RK097G, 15 mm shaft
knob_encoder = lambda: knob(23, 16.5, d_bore(0.1, 6.0), 20 + PCB_TOP - KNOB_GAP + 0.4, (7.8, 9.0), False).cut(
    cyl(0, 0, 20, -1, 2.0))                                                                              # EC11, 20 mm


def fader_cap(thick, depth):
    """Cap for a flat lever 4 mm wide. depth = how much lever is available above the panel, minus 1.5 mm."""
    h = depth + 4
    s = box(-6, 6, -11, 11, 0, h).edges("|Z").fillet(2).faces(">Z").edges().chamfer(1)
    s = s.cut(cq.Workplane("YZ", origin=(-7, 0, h + 17.2)).circle(20).extrude(14))
    s = s.cut(box(-6, 6, -0.6, 0.6, h - 3.4, h + 1))
    return s.cut(box(-thick / 2, thick / 2, -2.05, 2.05, -1, depth))


CAP_Z = 5.0                # lower edge of a released key cap, above the panel


def key_cap(text, w=20.0, size=5.0):
    """z = 0 at the lower edge. Printed upside down in a translucent filament."""
    h, wall, roof = 8.0, 1.2, 1.6
    s = box(-w / 2, w / 2, -10, 10, 0, h).edges("|Z").fillet(3).faces(">Z").edges().chamfer(0.8)
    s = s.cut(box(-w / 2 + wall, w / 2 - wall, -10 + wall, 10 - wall, -1, h - roof).edges("|Z").fillet(2))
    post = cyl(0, 0, 5.5, 1.4, h - roof + 0.1)
    cross = rects([(0, 0)], 4.15, 1.30, 1, 1.4 + 3.9).union(rects([(0, 0)], 1.25, 4.15, 1, 1.4 + 3.9))
    s = s.union(post).cut(cross)
    for i, line in enumerate(reversed(text.split("\n"))):
        n = text.count("\n")
        s = label(s, line, 0, (i - n / 2) * (size + 1), size, 0.8, h)
    return s


DECK_CAPS = {1: "SHIFT", 2: "MODE", 3: "SYNC", **{i + 3: str(i) for i in range(1, 9)}, 12: "CUE", 13: "PLAY"}
MIXER_CAPS = {1: "LOAD\nA", 2: "LOAD\nB", 3: "LIB", 4: "FX1\nA", 5: "FX2\nA", 6: "FX1\nB", 7: "FX2\nB",
              8: "S1", 9: "S2", 10: "S3", 11: "S4", 12: "PHONES A", 13: "PHONES B"}


def cap_for(k, text):
    if k >= 12:
        return key_cap(text, 34.0, 4.6 if len(text) > 5 else 7)
    return key_cap(text, 20.0, 8 if len(text) <= 2 else 4.2 if len(text) >= 5 else 4.8)


# ------------------------------------------------------------------ fit test
def fit_coupon():
    """Print this first (about 15 min): it checks every fit before the 5 hour parts."""
    s = box(0, 96, 0, 58, -PANEL, 0).edges("|Z").fillet(3)
    s = s.cut(rects([(12, 14)], MX_HOLE, MX_HOLE, -9, 1)).cut(rects([(12, 14)], MX_POCKET, MX_POCKET, -9, -MX_CLIP))
    s = s.cut(cyl(30, 14, POT_HOLE, -9, 1)).cut(cyl(43, 14, SMALL_POT_HOLE, -9, 1)).cut(cyl(54, 14, 6.3, -9, 1))
    s = s.cut(cyl(63, 14, 3.4, -9, 1))
    s = s.union(cyl(80, 17, 31, -PANEL - 7, 0)).cut(cyl(80, 17, BEARING_D + SEAT, -PANEL - 8, -PANEL)).cut(cyl(80, 17, 14, -9, 1))
    for i, d in enumerate((3.9, 4.0, 4.1)):   # insert holes
        s = s.union(cyl(12 + 13 * i, 44, 9, -PANEL - 6, 0)).cut(cyl(12 + 13 * i, 44, d, -PANEL - 7, 1))
    for i, p in enumerate((0.05, 0.15, 0.25)):  # D shaft
        s = s.union(cyl(51 + 11 * i, 44, 9.5, -PANEL - 6, 0)).cut(d_bore(p, 30)(-20, 1).translate((51 + 11 * i, 44, 0)))
    for i, t in enumerate((1.3, 1.6, 2.1)):   # fader levers
        s = s.cut(box(84 + 4 * i - t / 2, 84 + 4 * i + t / 2, 42, 46.1, -9, 1))
    return s
