"""Generate the two PCBs from design.py with KiCad 7's pcbnew API.

    /usr/bin/python3 make_pcb.py place    -> <board>.kicad_pcb + .dsn
    (route the .dsn with Freerouting, save .ses next to it)
    /usr/bin/python3 make_pcb.py finish   -> imports .ses, pours GND, writes the DRC report
"""
import os
import re
import sys
import pcbnew
from pcbnew import VECTOR2I, FromMM, EDA_ANGLE, DEGREES_T
import design

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
LIBS = "/usr/share/kicad/footprints"
ORIGIN = (40.0, 40.0)


def mm(x, y):
    return VECTOR2I(FromMM(ORIGIN[0] + x), FromMM(ORIGIN[1] + y))


def load(fpid):
    lib, name = fpid.split(":")
    base = os.path.join(OUT, "dj_diy.pretty") if lib == "dj_diy" else f"{LIBS}/{lib}.pretty"
    fp = pcbnew.FootprintLoad(base, name)
    assert fp, fpid
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def key_layout():
    pos = {}
    for k, (x, y) in design.KEY_POS.items():
        pos[f"SW{k}"] = (x + 2.54, y - 5.08, 0, "F")
        pos[f"D{k}"] = (x, y + 5.08, 0, "F")       # pads are on the back copper in the footprint
    pos["ENC1"] = (design.ENC_POS[0] - 7.5, design.ENC_POS[1] - 2.5, 0, "F")
    pos["U1"] = (48, 24, 90, "B")
    pos["U2"] = (48, 48, 90, "B")
    for i in range(8):
        pos[f"R{i+1}"] = (13 + i * 3.0, 48, 90, "B")
        pos[f"R{i+9}"] = (13 + i * 3.0, 24, 90, "B")
    pos["R17"] = (84, 71.5, 0, "B")
    pos["R18"] = (58, 24, 90, "B")
    pos["C1"] = (61.5, 24, 90, "B")
    pos["C2"] = (58, 48, 90, "B")
    pos["C3"] = (62, 48, 90, "B")
    pos["C4"] = (72, 24, 0, "B")
    pos["C5"] = (84, 48, 0, "B")
    pos["C6"] = (24, 71.5, 0, "B")
    pos["C7"] = (72, 71.5, 0, "B")
    pos["J1"] = (48 + 5.08, 84 - 1.27, 90, "B")
    return pos


def main_layout():
    pos = {"A1": (14.5, 28, 0, "F"), "A2": (85.5, 28, 0, "F")}
    # DAC modules plug in component side up, the board hangs towards the front edge
    pos["A3"] = (94.8, 60, 270, "F")
    pos["A4"] = (76.0, 60, 270, "F")
    pos["J1"] = (31.7, 8, 90, "F")
    pos["J2"] = (53.6, 8, 90, "F")
    pos["J3"] = (31.7, 21, 90, "F")
    pos["J11"] = (57, 21, 0, "F")
    pos["J15"] = (31, 35, 90, "F")
    for ref, x in (("J4", 4), ("J5", 28), ("J6", 52), ("J7", 68.5), ("J8", 84.5)):
        pos[ref] = (x, 95, 0, "F")
    pos["J9"] = (4.5, 69, 90, "F")
    pos["J10"] = (4.5, 86, 90, "F")
    pos["J13"] = (28.6, 50, 0, "F")
    pos["J14"] = (47.7, 50, 0, "F")
    pos["J12"] = (61.6, 50, 0, "F")
    for i in range(3):
        pos[f"U{i+1}"] = (17 + 18 * i, 80, 90, "F")
        pos[f"C{i+1}"] = (17 + 18 * i, 73.2, 0, "F")
    pos["U4"] = (57, 34, 0, "F")
    pos["C4"] = (57.5, 27.6, 0, "F")
    pos["F1"] = (67.5, 19.4, 90, "F")
    pos["D1"] = (67.5, 28.2, 90, "F")
    pos["C26"] = (66.5, 37.2, 0, "F")    # 5 V bulk
    pos["C27"] = (48.5, 57.5, 0, "F")    # analog 5 V bulk
    pos["FB1"] = (62.6, 41.5, 90, "F")
    pos["C25"] = (58.5, 44, 0, "F")
    pos["C24"] = (51.5, 44, 0, "F")
    for i in range(19):
        pos[f"C{5+i}"] = (10.6 + i * 2.6, 88.2, 90, "F")
    rows = {1: (13, 58), 2: (13, 61), 5: (13, 64), 6: (13, 67), 3: (20, 58), 4: (20, 61), 7: (20, 64), 8: (20, 67),
            9: (28, 27.5), 10: (33, 27.5), 23: (38, 27.5), 24: (43, 27.5), 25: (48, 27.5),
            11: (71.5, 8.5), 12: (71.5, 11), 13: (71.5, 13.5), 14: (71.5, 16),
            15: (30, 44.0), 16: (37.5, 44.0), 17: (30, 57), 18: (37.5, 57),
            19: (50.2, 30.4), 20: (50.2, 33), 21: (50.2, 35.6), 22: (50.2, 38.2)}
    for k, (x, y) in rows.items():
        pos[f"R{k}"] = (x, y, 0, "F")
    pos["D2"] = (28, 63, 0, "F")
    pos["D3"] = (36, 63, 0, "F")
    return pos


LAYOUT = {"key_board": (key_layout, 96, 96), "main_board": (main_layout, 100, 100)}
# no mounting holes: corner posts in the enclosure clamp the board edge
TITLE = {"key_board": "DJ_DIY KEY BOARD v1.0", "main_board": "DJ_DIY MAIN BOARD v1.0"}


def place(name):
    layout, w, h = LAYOUT[name]
    pos = layout()
    parts = design.BOARDS[name]()
    b = pcbnew.BOARD()
    ds = b.GetDesignSettings()
    ds.m_TrackMinWidth = FromMM(0.2)
    ds.m_MinClearance = FromMM(0.2)
    ds.m_CopperEdgeClearance = FromMM(0.3)
    ns = ds.m_NetSettings.m_DefaultNetClass if hasattr(ds.m_NetSettings, "m_DefaultNetClass") else b.GetAllNetClasses()["Default"]
    ns.SetTrackWidth(FromMM(0.3)); ns.SetClearance(FromMM(0.2))
    ns.SetViaDiameter(FromMM(0.8)); ns.SetViaDrill(FromMM(0.4))
    nets = {}
    for ref, (val, fpid, pins, note) in parts.items():
        fp = load(fpid)
        fp.SetReference(ref)
        fp.SetValue(val)
        x, y, rot, side = pos[ref]
        b.Add(fp)
        fp.SetPosition(mm(x, y))
        if side == "B":
            fp.Flip(mm(x, y), False)
        fp.SetOrientation(EDA_ANGLE(rot, DEGREES_T))
        fp.Value().SetVisible(False)
        t = fp.Reference()
        t.SetTextSize(VECTOR2I(FromMM(0.8), FromMM(0.8))); t.SetTextThickness(FromMM(0.13))
        for pad in fp.Pads():
            num = pad.GetNumber()
            key = int(num) if num.isdigit() else num
            net = pins.get(key, "")
            if not net:
                continue
            if net not in nets:
                nets[net] = pcbnew.NETINFO_ITEM(b, net)
                b.Add(nets[net])
            pad.SetNet(nets[net])
    for a, c in (((0, 0), (w, 0)), ((w, 0), (w, h)), ((w, h), (0, h)), ((0, h), (0, 0))):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(mm(*a)); s.SetEnd(mm(*c)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(FromMM(0.1)); b.Add(s)
    text(b, TITLE[name], *( (48, 93.6) if name == "key_board" else (48, 66.5)), 1.2)
    text(b, "CC BY-NC 4.0  github.com/Mafuo-git/DJ_DIY", *((48, 1.6) if name == "key_board" else (45.5, 69)), 0.8)
    path = f"{OUT}/{name}.kicad_pcb"
    pcbnew.SaveBoard(path, b)
    # routing view only: grow the LED cut-outs so that tracks keep 0.3 mm from the milled edge
    for fp in b.GetFootprints():
        for g in fp.GraphicalItems():
            if g.GetLayer() == pcbnew.Edge_Cuts:
                g.SetStart(g.GetStart() - VECTOR2I(FromMM(0.12), FromMM(0.12)))
                g.SetEnd(g.GetEnd() + VECTOR2I(FromMM(0.12), FromMM(0.12)))
    dsn = f"{HERE}/build/{name}.dsn"
    assert pcbnew.ExportSpecctraDSN(b, dsn)
    widen_power(dsn)
    print("placed", name)


def widen_power(dsn):
    """Put the supplies in their own 0.5 mm net class."""
    t = open(dsn).read()
    i = t.index("(class kicad_default")
    head, tail = t[:i], t[i:]
    found = []
    for net in ("+5V_IN", "+5VA", "+5V", "+3V3"):
        tail, n = re.subn(r'(\s)"?' + re.escape(net) + r'"?(?=[\s)])', r"\1", tail, count=1)
        if n:
            found.append(net)
    via = re.search(r"\(use_via ([^)]+)\)", tail).group(1)
    cls = (f"(class power {' '.join(found)}\n      (circuit\n        (use_via {via})\n      )\n"
           "      (rule\n        (width 500)\n        (clearance 200.1)\n      )\n    )\n    ")
    open(dsn, "w").write(head + cls + tail)


def text(b, s, x, y, size, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetPosition(mm(x, y)); t.SetLayer(layer)
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))); t.SetTextThickness(FromMM(size * 0.15)); b.Add(t)


def import_ses(b, path):
    """Minimal Specctra session reader (KiCad 7 only exposes its own to the GUI). Unit: 0.1 um, y up."""
    tok = re.findall(r'"[^"]*"|[()]|[^\s()]+', open(path).read())
    conv = lambda x, y: VECTOR2I(int(x) * 100, -int(y) * 100)
    layers = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu}
    i, net = tok.index("network_out"), None
    while i < len(tok):
        if tok[i] == "(" and tok[i + 1] == "net":
            net = b.FindNet(tok[i + 2].strip('"'))
        elif tok[i] == "(" and tok[i + 1] == "path":
            layer, width, j, pts = layers[tok[i + 2]], int(tok[i + 3]) * 100, i + 4, []
            while tok[j] != ")":
                pts.append(conv(tok[j], tok[j + 1])); j += 2
            for a, c in zip(pts, pts[1:]):
                t = pcbnew.PCB_TRACK(b); t.SetStart(a); t.SetEnd(c); t.SetWidth(width)
                t.SetLayer(layer); t.SetNet(net); b.Add(t)
        elif tok[i] == "(" and tok[i + 1] == "via":
            v = pcbnew.PCB_VIA(b); v.SetPosition(conv(tok[i + 3], tok[i + 4]))
            v.SetWidth(FromMM(0.8)); v.SetDrill(FromMM(0.4)); v.SetNet(net); b.Add(v)
        i += 1


def finish(name):
    _, w, h = LAYOUT[name]
    path = f"{OUT}/{name}.kicad_pcb"
    b = pcbnew.LoadBoard(path)
    import_ses(b, f"{HERE}/build/{name}.ses")
    gnd = b.FindNet("GND")
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(gnd)
        o = z.Outline(); o.NewOutline()
        for x, y in ((0.5, 0.5), (w - 0.5, 0.5), (w - 0.5, h - 0.5), (0.5, h - 0.5)):
            o.Append(mm(x, y))
        z.SetLocalClearance(FromMM(0.25)); z.SetMinThickness(FromMM(0.25))
        z.SetThermalReliefGap(FromMM(0.3)); z.SetThermalReliefSpokeWidth(FromMM(0.4))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        b.Add(z)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(path, b)
    pcbnew.WriteDRCReport(b, f"{HERE}/build/{name}_drc.txt", pcbnew.EDA_UNITS_MILLIMETRES, True)
    print("finished", name)


if __name__ == "__main__":
    os.makedirs(f"{HERE}/build", exist_ok=True)
    for board in (sys.argv[2:] or LAYOUT):
        {"place": place, "finish": finish}[sys.argv[1]](board)
