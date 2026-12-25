"""Draws the two visual wiring diagrams (SVG + PNG). Nets come from the PCB source, so the pins cannot drift."""
import os
import sys

import cairosvg  # pip install cairosvg

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../pcb/generator"))
from design import main_board  # noqa: E402

NETS = {k: v[2] for k, v in main_board().items()}
PIN1 = {"J4": (4, 95), "J5": (28, 95), "J6": (52, 95), "J7": (68.5, 95), "J8": (84.5, 95), "J9": (4.5, 69), "J10": (4.5, 86),
        "J11": (57, 21), "J12": (61.6, 50), "J13": (28.6, 50), "J14": (47.7, 50)}  # mm on the board, from the PCB file
S, BX, BY = 7.0, 750, 420   # board scale and position
COLOR = {"+3V3": "#d62828", "+5V": "#e85d04", "+5V_IN": "#e85d04", "+5VA": "#e85d04", "GND": "#111"}
SIGNAL = ["#1d6fd1", "#2a9d3a", "#c9a400", "#8a3fc9", "#0aa5a5", "#d6408f", "#8b5a2b"]
FRIENDLY = {"HI": "HIGH", "FILT": "FILTER", "VOL": "VOLUME", "HPMIX": "CUE MIX", "XFADER": "CROSSFADER"}
out = []


def a(s):
    out.append(s)


def rect(x, y, w, h, fill, r=6, stroke="#222", sw=2, extra=""):
    a(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')


def circle(x, y, r, fill, stroke="#222", sw=2):
    a(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')


def text(x, y, s, size=17, fill="#111", anchor="middle", bold=False):
    a(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-family="DejaVu Sans, Arial" font-weight="{"bold" if bold else "normal"}">{s}</text>')


def wire(p, q, color, bend="v", w=3.4):
    (x0, y0), (x1, y1) = p, q
    d = (y1 - y0) * 0.55 if bend == "v" else (x1 - x0) * 0.55
    c = (x0, y0 + d, x1, y1 - d) if bend == "v" else (x0 + d, y0, x1 - d, y1)
    path = f'M{x0:.1f},{y0:.1f} C{c[0]:.1f},{c[1]:.1f} {c[2]:.1f},{c[3]:.1f} {x1:.1f},{y1:.1f}'
    a(f'<path d="{path}" fill="none" stroke="#fff" stroke-width="{w + 2.6}"/><path d="{path}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round"/>')


def pin(j, n):
    x, y = PIN1[j]
    return (BX + S * x, BY + S * (y - 2.5 * (n - 1))) if j in ("J9", "J10") else (BX + S * (x + 2.5 * (n - 1)), BY + S * y)


def net_color(j, n):
    net = NETS[j][n]
    if net in COLOR:
        return COLOR[net]
    others = [v for v in NETS[j].values() if v not in COLOR]
    return SIGNAL[others.index(net) % len(SIGNAL)]


# ---------------------------------------------------------------- pictures of the parts
def pico(x, y, name, rp):
    w, h = 21 * S, 51 * S
    rect(x, y, w, h, "#1b7a43", 8)
    rect(x + w / 2 - 27, y - 8, 54, 40, "#c9ccd1", 4)
    rect(x + w / 2 - 30, y + 150, 60, 60, "#1c1c1f", 3)
    text(x + w / 2, y + 185, rp, 13, "#ddd")
    rect(x + w / 2 - 42, y + 62, 22, 14, "#f2f2f2", 3)
    for i in range(20):
        for s in (0, 1):
            circle(x + 9 + s * (w - 18), y + 12 + i * 17.4, 5, "#e4bd57", "#8a6d1f", 1.5)
    for i, t in enumerate(name.split("|")):
        text(x + w / 2, y + 250 + 22 * i, t, 16, "#fff", bold=True)


def main_board_picture():
    rect(BX, BY, 100 * S, 100 * S, "#14532d", 10, "#0b2e19", 4)
    text(BX + 210, BY + 100 * S - 72, "DJ_DIY main board", 20, "#bfe5cb", bold=True)
    pico(BX + 3.8 * S, BY + 2.4 * S, "A1 PICO|control", "RP2040")
    pico(BX + 75 * S, BY + 2.4 * S, "A2 PICO 2|audio", "RP2350")
    for j, x, y in (("J1", 26, 1.8), ("J2", 48, 1.8), ("J3", 26, 14.8)):
        rect(BX + S * x, BY + S * y, 21.4 * S, 9 * S, "#26262a", 4)
        for i in range(10):
            circle(BX + S * (x + 5.7 + 2.54 * (i // 2)), BY + S * (y + 6 - 2.54 * (i % 2)), 4, "#e4bd57", "#6d5619", 1)
        text(BX + S * (x + 3), BY + S * (y + 5.6), j, 14, "#fff", bold=True)
    for x, n in ((61.5, "A4 DAC|phones"), (80.3, "A3 DAC|master")):
        rect(BX + S * x, BY + S * 58.5, 16.8 * S, 31 * S, "#5b2a86", 5)
        for i in range(6):
            circle(BX + S * (x + 2 + 2.54 * i), BY + S * 60.2, 5, "#e4bd57", "#6d5619", 1)
        rect(BX + S * (x + 3), BY + S * 80, 10.8 * S, 9.5 * S, "#1c1c1f", 4)
        for i, t in enumerate(n.split("|")):
            text(BX + S * (x + 8.4), BY + S * (69 + 3.2 * i), t, 14, "#fff", bold=True)
    for u, x in (("U1", 11.7), ("U2", 29.7), ("U3", 47.7)):
        rect(BX + S * x, BY + S * 77.5, 10.6 * S, 5 * S, "#1c1c1f", 2)
        text(BX + S * (x + 5.3), BY + S * 81, u, 13, "#ddd")
    rect(BX + 53.5 * S, BY + 30 * S, 7 * S, 8.6 * S, "#1c1c1f", 2)
    text(BX + 57 * S, BY + 35 * S, "U4", 13, "#ddd")
    rect(BX + 29.3 * S, BY + 31 * S, 18.6 * S, 5.4 * S, "#26262a", 2)
    text(BX + 38.6 * S, BY + 34.7 * S, "J15 expansion", 12, "#fff")
    for j in PIN1:
        n = len(NETS[j])
        (x0, y0), (x1, y1) = pin(j, 1), pin(j, n)
        rect(min(x0, x1) - 14, min(y0, y1) - 16, abs(x1 - x0) + 28, abs(y1 - y0) + 30, "#f4f1e6", 4)
        for i in range(1, n + 1):
            px, py = pin(j, i)
            rect(px - 4.5, py - 4.5, 9, 9, "#b9bcc2", 1, "#444", 1)
        if j in ("J9", "J10"):
            text(x0 + 32, (y0 + y1) / 2 + 5, j, 16, "#fff", bold=True)
        elif j in ("J4", "J5", "J6", "J7", "J8"):
            text((x0 + x1) / 2, y0 - 22, j, 16, "#fff", bold=True)
        else:
            text((x0 + x1) / 2, y0 - 21, j, 15, "#fff", bold=True)
        text(x0, y0 + (27 if j not in ("J9", "J10") else 26), "1", 12, "#fff")


def pot(x, y, label):
    circle(x, y, 34, "#8d9299")
    circle(x, y, 17, "#d9dce0")
    a(f'<path d="M{x},{y} L{x},{y - 15}" stroke="#222" stroke-width="4"/>')
    pts = []
    for d in (-20, 0, 20):
        rect(x + d - 5, y + 30, 10, 24, "#c9ccd1", 1, "#555", 1)
        pts.append((x + d, y + 54))
    text(x, y - 42, label, 15, bold=True)
    return pts  # GND side, wiper, 3V3 side


def fader(x, y, label, w=210):
    rect(x - w / 2, y - 24, w, 48, "#b9bcc2", 4)
    rect(x - w / 2 + 14, y - 4, w - 28, 8, "#333", 3)
    rect(x - 10, y - 18, 20, 36, "#26262a", 3)
    pts = []
    for d in (-w / 2 + 26, 0, w / 2 - 26):
        rect(x + d - 5, y + 22, 10, 20, "#c9ccd1", 1, "#555", 1)
        pts.append((x + d, y + 42))
    text(x, y - 34, label, 15, bold=True)
    return pts


def jack(x, y, label):
    rect(x - 44, y - 30, 66, 60, "#26262a", 5)
    rect(x + 22, y - 14, 24, 28, "#c9ccd1", 2)
    text(x, y + 52, label, 15, bold=True)
    return [(x - 44, y - 18), (x - 44, y), (x - 44, y + 18)]


def key_board(x, y, label):
    rect(x, y, 230, 190, "#14532d", 8)
    for r in range(3):
        for c in range(4):
            cx, cy = x + 40 + 50 * c, y + 32 + 40 * r
            circle(cx, cy, 15, "#8d9299") if (r, c) == (0, 3) else rect(cx - 15, cy - 15, 30, 30, "#f3f3f3", 5)
    for c in (0, 1):
        rect(x + 30 + 100 * c, y + 137, 60, 30, "#f3f3f3", 5)
    text(x + 115, y - 12, label, 18, bold=True)


def as5600(x, y, label):
    rect(x, y, 130, 126, "#1b4fa0", 8)
    rect(x + 45, y + 44, 40, 36, "#1c1c1f", 3)
    circle(x + 65, y + 62, 11, "none", "#9ad", 2)
    text(x + 40, y + 114, "AS5600", 14, "#fff", bold=True)
    text(x + 65, y - 12, label, 17, bold=True)
    pts = {}
    for i, n in enumerate(("VCC", "GND", "SDA", "SCL")):
        py = y + 24 + 26 * i
        circle(x + 118, py, 7, "#e4bd57")
        text(x + 106, py + 5, n, 12, "#fff", "end")
        pts[n] = (x + 118, py)
    return pts


def legend(x, y):
    for i, (t, c) in enumerate((("3.3 V", "#d62828"), ("5 V", "#e85d04"), ("GND", "#111"), ("signals: any colour, one per wire", "#1d6fd1"))):
        a(f'<path d="M{x},{y + 26 * i} h46" stroke="{c}" stroke-width="6"/>')
        text(x + 58, y + 6 + 26 * i, t, 16, anchor="start")


def start(title, sub):
    out.clear()
    a('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2200 1640" width="2200" height="1640">')
    a('<rect width="2200" height="1640" fill="#fbfaf6"/>')
    text(60, 62, title, 34, anchor="start", bold=True)
    text(60, 96, sub, 19, "#444", "start")


def save(name, height=1640):
    a("</svg>")
    s = "\n".join(out).replace('0 0 2200 1640" width="2200" height="1640"', f'0 0 2200 {height}" width="2200" height="{height}"')
    open(os.path.join(HERE, name + ".svg"), "w").write(s)
    cairosvg.svg2png(bytestring=s.encode(), write_to=os.path.join(HERE, name + ".png"))


def digital():
    start("DJ_DIY wiring 1/2 - USB, power, keys, jog wheels", "Main board seen from the component side. Pin 1 of each connector is marked. Unplug USB before touching any wire.")
    main_board_picture()
    # ribbons
    for (x, y, label), j, tx, ty in (((420, 150, "KEYS A (deck A)"), "J1", 37, 2), ((985, 150, "KEYS MIX (mixer)"), "J3", 37, 15), ((1360, 150, "KEYS B (deck B)"), "J2", 59, 2)):
        key_board(x, y, label)
        p, q = (x + 115, y + 190), (BX + S * tx, BY + S * ty)
        wire(p, q, "#9a9ea5", w=26)
        wire((p[0] - 10, p[1]), (q[0] - 10, q[1]), "#d62828", w=3)
    text(790, 215, "10-way ribbons,", 15, "#444")
    text(790, 235, "red edge = pin 1", 15, "#444")
    # hub
    hx, hy = 1700, 470
    rect(hx, hy, 330, 210, "#1d3f8f", 8)
    rect(hx + 125, hy + 75, 80, 60, "#1c1c1f", 3)
    text(hx + 165, hy + 110, "FE1.1s", 15, "#ddd")
    text(hx + 340, hy + 60, "USB 2.0", 18, anchor="start", bold=True)
    text(hx + 340, hy + 84, "HUB", 18, anchor="start", bold=True)
    text(hx + 14, hy + 40, "UPSTREAM", 13, "#fff", "start", True)
    text(hx + 14, hy + 58, "5V D- D+ GND", 12, "#fff", "start")
    text(hx + 52, hy + 182, "PORT 1", 14, "#fff", bold=True)
    text(hx + 140, hy + 182, "PORT 2", 14, "#fff", bold=True)
    text(hx + 250, hy + 182, "5V / GND OUT", 13, "#fff", bold=True)
    for i, c in enumerate(("#e85d04", "#f4f4f4", "#2a9d3a", "#111")):
        for sx, sy in ((hx + 120 + 30 * i, hy + 52), (hx + 24 + 18 * i, hy + 200), (hx + 113 + 18 * i, hy + 200)):
            circle(sx, sy, 6, "#e4bd57")
        wire((hx + 120 + 30 * i, hy + 52), (1840 + 16 * i, 330), c if c != "#f4f4f4" else "#9a9ea5")
    rect(1810, 262, 110, 70, "#c9ccd1", 14)
    rect(1835, 282, 60, 26, "#26262a", 12)
    text(1865, 248, "USB-C PANEL SOCKET, rear wall", 17, bold=True)
    text(2050, 300, "to the PC", 16, "#444")
    for px, tx, name in ((hx + 51, 14.3, "USB to A1"), (hx + 140, 85.5, "USB to A2")):
        q = (BX + S * tx, BY + 14)
        a(f'<path d="M{px},{hy + 206} C{px},{hy + 330} {px - 60},{hy + 330} {px - 120},{hy + 270 if tx > 50 else hy + 300} S{q[0] + (90 if tx > 50 else 200)},{BY - (50 if tx > 50 else 84)} {q[0]},{q[1]}" fill="none" stroke="#fff" stroke-width="17"/>')
        a(f'<path d="M{px},{hy + 206} C{px},{hy + 330} {px - 60},{hy + 330} {px - 120},{hy + 270 if tx > 50 else hy + 300} S{q[0] + (90 if tx > 50 else 200)},{BY - (50 if tx > 50 else 84)} {q[0]},{q[1]}" fill="none" stroke="#33363c" stroke-width="12"/>')
        rect(q[0] - 24, q[1] - 40, 48, 34, "#33363c", 4)
    text(1545, 372, "short USB leads", 15, "#444")
    for n, dx, c in ((1, 235, "#e85d04"), (2, 270, "#111")):
        circle(hx + dx, hy + 200, 6, "#e4bd57")
        x1, y1 = pin("J11", n)
        a(f'<path d="M{hx + dx},{hy + 206} V{1160 + 10 * n} H{BX + 100 * S + 40 + 12 * n} V{BY + 395 + 10 * n} H{x1:.0f} V{y1:.0f}" fill="none" stroke="#fff" stroke-width="7"/>')
        a(f'<path d="M{hx + dx},{hy + 206} V{1160 + 10 * n} H{BX + 100 * S + 40 + 12 * n} V{BY + 395 + 10 * n} H{x1:.0f} V{y1:.0f}" fill="none" stroke="{c}" stroke-width="4"/>')
    text(1690, 1200, "J11: 5 V for the board, pin 1 = 5 V, pin 2 = GND", 16, "#444")
    # jogs
    for j, y, label in (("J9", 640, "JOG A sensor"), ("J10", 960, "JOG B sensor")):
        pts = as5600(230, y, label)
        plate = (300, y + 200)
        a(f'<path d="M190,{y + 186} h180 l-14,30 h-152 z" fill="#c98f4a" stroke="#222" stroke-width="2"/>')
        text(280, y + 238, "bearing contact (touch)", 14)
        for n, t in ((1, "VCC"), (2, "GND"), (3, "SDA"), (4, "SCL")):
            wire(pts[t], pin(j, n), net_color(j, n), "h")
        wire((366, y + 200), pin(j, 5), net_color(j, 5), "h")
    text(480, 1300, "Never run the jog cables next to the USB leads: the touch wire is sensitive.", 16, "#444")
    text(1100, 1190, "J9 / J10, from pin 1: 3V3, GND, SDA, SCL, PLATE", 16, "#444")
    text(1100, 1216, "J1 / J2 / J3: keyed, they only fit one way", 16, "#444")
    text(1100, 1242, "All J connectors on this side: 2.5 mm pitch (JST XH) or wires soldered directly", 16, "#444")
    legend(1650, 1260)
    save("wiring_1_usb_keys_jogs", 1380)


def strip_wires(j, targets, y_bus):
    """targets: pin -> wiper point; supply and ground are daisy-chained along two buses."""
    for n, q in targets.items():
        wire(pin(j, n), q, net_color(j, n))


def analog():
    global BY
    start("DJ_DIY wiring 2/2 - knobs, faders, headphones, master output", "Every knob and fader is a 10 k linear potentiometer: outer legs to 3V3 and GND, middle leg (wiper) to its own pin.")
    keep, BY = BY, 210
    main_board_picture()
    groups = (("J4", "MIXER, LEFT STRIP (A)", 50, ["GAIN", "HIGH", "MID", "LOW", "FILTER"], "VOLUME A"),
              ("J5", "MIXER, RIGHT STRIP (B)", 1130, ["GAIN", "HIGH", "MID", "LOW", "FILTER"], "VOLUME B"))
    for j, title, x0, names, vol in groups:
        y = 1190
        rect(x0, y - 100, 1010, 210, "#eef2f7", 12, "#b9c3d0", 2)
        text(x0 + 20, y - 74, title, 17, anchor="start", bold=True)
        g3, gg = y + 80, y + 95
        pts = [pot(x0 + 70 + 122 * i, y, n) for i, n in enumerate(names)] + [fader(x0 + 810, y + 12, vol)]
        for i, p in enumerate(pts):
            top = y - 100
            a(f'<path d="M{p[0][0]},{p[0][1]} V{gg}" stroke="#111" stroke-width="4"/><path d="M{p[2][0]},{p[2][1]} V{g3}" stroke="#d62828" stroke-width="4"/>')
            wx, wy = p[1]
            c = net_color(j, i + 2)
            a(f'<path d="M{wx},{wy} v12 h32 V{top}" fill="none" stroke="{c}" stroke-width="4"/>' if i < 5 else f'<path d="M{wx},{wy} v12 h125 V{top}" fill="none" stroke="{c}" stroke-width="4"/>')
            wire(pin(j, i + 2), (wx + (32 if i < 5 else 125), top), c)
        a(f'<path d="M{x0 + 14},{gg} H{pts[-1][0][0]}" stroke="#111" stroke-width="4"/><path d="M{x0 + 28},{g3} H{pts[-1][2][0]}" stroke="#d62828" stroke-width="4"/>')
        a(f'<path d="M{x0 + 14},{gg} V{y - 100}" stroke="#111" stroke-width="4"/><path d="M{x0 + 28},{g3} V{y - 100}" stroke="#d62828" stroke-width="4"/>')
        wire(pin(j, 8), (x0 + 14, y - 100), "#111")
        wire(pin(j, 1), (x0 + 28, y - 100), "#d62828")
    # centre and decks: same principle, drawn as boxes with a pin list
    boxes = (("J6", 60, "MIXER, CENTRE", "MASTER knob, CUE MIX knob, CROSSFADER"), ("J7", 790, "DECK A", "TEMPO fader, FX knob"), ("J8", 1420, "DECK B", "TEMPO fader, FX knob"))
    for j, x0, title, what in boxes:
        y = 1430
        n = len(NETS[j])
        w = 700 if j == "J6" else 600
        rect(x0, y - 90, w, 270, "#eef2f7", 12, "#b9c3d0", 2)
        text(x0 + 20, y - 62, f"{title} - {j}", 17, anchor="start", bold=True)
        names = [NETS[j][i] for i in range(2, n)]
        pts = []
        for i, net in enumerate(names):
            nice = net.split("_")[-1]
            nice = FRIENDLY.get(nice, nice)
            cx = x0 + (80 + 150 * i if j == "J6" else 440)
            pts.append(fader(x0 + (560 if j == "J6" else 170), y + 22, nice) if nice in ("CROSSFADER", "TEMPO") else pot(cx, y + 10, nice))
        for i, p in enumerate(pts):
            a(f'<path d="M{p[0][0]},{p[0][1]} V{y + 105}" stroke="#111" stroke-width="4"/><path d="M{p[2][0]},{p[2][1]} V{y + 90}" stroke="#d62828" stroke-width="4"/>')
            a(f'<path d="M{p[1][0]},{p[1][1]} V{y + 126}" stroke="{net_color(j, i + 2)}" stroke-width="4"/>')
            text(p[1][0], y + 146, f"{j} pin {i + 2}", 14)
        xs = [q[0] for p in pts for q in p]
        a(f'<path d="M{min(xs)},{y + 105} H{x0 + w - 24}" stroke="#111" stroke-width="4"/><path d="M{min(xs) + 40},{y + 90} H{x0 + w - 24}" stroke="#d62828" stroke-width="4"/>')
        text(x0 + w - 20, y + 128, f"GND {j} pin {n}", 13, anchor="end")
        text(x0 + w - 20, y + 80, f"3V3 {j} pin 1", 13, "#d62828", "end")
    # headphone chain on the right side
    jx = 1960
    pts = jack(jx, 960, "MASTER OUT, rear jack")
    lx = BX + S * 97
    for i, (n, c) in enumerate((("L", "#1d6fd1"), ("GND", "#111"), ("R", "#d6408f"))):
        circle(lx, BY + S * (82 + 2.4 * i), 5, "#e4bd57")
        wire((lx, BY + S * (82 + 2.4 * i)), pts[i], c, "h")
        text(pts[i][0] - 8, pts[i][1] - 6, n, 13, "#333", "end")
    text(1660, 880, "A3 line out: L, G, R pads of the module", 15, "#444")
    text(1660, 902, "to the rear jack", 15, "#444")
    # DAC2 to J12, left of the board
    bx = 60
    text(bx, 170, "HEADPHONE CHAIN", 20, anchor="start", bold=True)
    rect(bx, 200, 210, 96, "#5b2a86", 6)
    text(bx + 105, 240, "A4 DAC line out", 16, "#fff", bold=True)
    text(bx + 105, 264, "(module on the board)", 13, "#fff")
    pot_y = 440
    circle(bx + 80, pot_y, 40, "#8d9299"); circle(bx + 80, pot_y, 20, "#d9dce0")
    text(bx + 80, pot_y - 52, "PHONES volume, dual 10 k", 16, bold=True)
    rect(bx, 600, 170, 110, "#a11d2b", 6)
    text(bx + 85, 648, "TPA6132A2", 16, "#fff", bold=True)
    text(bx + 85, 672, "headphone amp", 14, "#fff")
    hp = jack(bx + 60, 850, "PHONES, front jack")
    sides = {"J12": (bx + 210, 222, 26, ["L", "GND", "R"]), "J13": (bx + 130, 402, 17, ["L top", "L wiper", "L end", "R top", "R wiper", "R end"]), "J14": (bx + 170, 618, 24, ["5V", "GND", "IN L", "IN R"])}
    for j, (x, y, step, names) in sides.items():
        for i, nme in enumerate(names):
            circle(x, y + step * i, 5, "#e4bd57")
            text(x + 10, y + step * i - 5, nme, 12, "#333", "start")
            a(f'<path d="M{x},{y + step * i} H{x + 170}" stroke="{net_color(j, i + 1)}" stroke-width="4"/>')
            text(x + 180, y + step * i + 5, f"{j} pin {i + 1}", 14, anchor="start")
    for i, (n, c) in enumerate((("OUT L", "#1d6fd1"), ("GND", "#111"), ("OUT R", "#d6408f"))):
        wire((bx + 30 + 40 * i, 710), hp[i], c, "v", 3)
    rect(1530, 330, 610, 190, "#fff7e6", 12, "#e0b050", 2)
    for i, t in enumerate(("Keep the headphone wires short and away from the LED ribbons.",
                           "Potentiometer turns the wrong way? Swap its two outer wires.",
                           "PCM5102 modules: SCK is tied to GND on the main board.",
                           "Set the jumpers on the back: 1=L, 2=L, 3=H, 4=L.",
                           "Check the module labels: some sellers change the pin order.")):
        text(1550, 364 + 32 * i, "- " + t, 16, "#5a3d00", "start")
    legend(1560, 600)
    text(60, 960, 'J12, J13 and J14 are in the middle of the main board.', 15, '#444', 'start')
    BY = keep
    save("wiring_2_knobs_audio")


digital()
analog()
