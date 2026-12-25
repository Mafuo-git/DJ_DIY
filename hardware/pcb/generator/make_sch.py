"""Generate KiCad 7 schematics from design.py (net labels on every pin), then
`check` proves that the exported schematic netlist equals the PCB netlist.

    python3 make_sch.py          -> key_board.kicad_sch, main_board.kicad_sch
    /usr/bin/python3 make_sch.py check
"""
import os
import re
import subprocess
import sys
import uuid
import design

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
G = 2.54
NS = uuid.UUID("6f1f3c1e-6d0a-4d53-9d27-d1d1d1d1d1d1")

# block title -> refs, in drawing order
BLOCKS = {
    "key_board": [
        ("Shift registers (16 inputs, read as one word)", ["U1", "U2", "C1", "C2", "R18"]),
        ("Ribbon to the main board", ["J1", "C3", "C4", "C5", "C6", "C7"]),
        ("Keys (closed = 0) and encoder", [f"SW{i}" for i in range(1, 14)] + ["ENC1"]),
        ("10k pull-ups", [f"R{i}" for i in range(1, 17)]),
        ("RGB LEDs (5 V, one data chain)", ["R17"] + [f"D{k}" for k in design.LED_ORDER]),
    ],
    "main_board": [
        ("Control microcontroller (USB MIDI)", ["A1", "R9", "R10", "R23", "R24", "R25"]),
        ("Audio microcontroller (USB sound card, 4 outputs)", ["A2", "R11", "R12", "R13", "R14", "A3", "A4"]),
        ("5 V input: fuse, surge clamp, bulk", ["J11", "F1", "D1", "C26", "FB1", "C25", "C27", "C24"]),
        ("Headphone level: limit, volume, amplifier", ["J12", "R15", "R16", "J13", "R17", "R18", "J14"]),
        ("Analog inputs: 3 x 8 channels", ["U1", "U2", "U3", "C1", "C2", "C3"]),
        ("Knob and fader connectors", ["J4", "J5", "J6", "J7", "J8"]),
        ("Wiper filters", [f"C{i}" for i in range(5, 24)]),
        ("Key boards and LED level shifter", ["J1", "J2", "J3", "U4", "C4", "R19", "R20", "R21", "R22"]),
        ("Jog wheels: angle sensor and touch", ["J9", "R1", "R2", "R5", "R6", "D2", "J10", "R3", "R4", "R7", "R8", "D3"]),
        ("Expansion", ["J15"]),
    ],
}
NAMES = {"74HC165D": "HC165", "74HC4051D": "HC4051", "74AHCT125D": "AHCT125", "SK6812MINI-E": "LED",
         "BAT54S": "BAT54S", "GY-PCM5102 - master": "DAC", "GY-PCM5102 - phones": "DAC",
         "Pico RP2040 - control": "PICO", "Pico 2 RP2350 - audio": "PICO"}


def uid(*a):
    return str(uuid.uuid5(NS, "/".join(map(str, a))))


def symbol_kind(ref, val, pins):
    if ref[0] in "RCF" and len(pins) == 2:
        return ref.rstrip("0123456789"), 2
    if ref == "D1" and val.startswith("SMBJ"):
        return "TVS", 2
    if val == "MX":
        return "SW", 2
    return re.sub(r"[^A-Za-z0-9]+", "_", val), len(pins)


GRAPHICS = {
    "R": "(rectangle (start -2.54 1.016) (end 2.54 -1.016) (stroke (width 0.254) (type default)) (fill (type none)))",
    "FB": "(rectangle (start -2.54 1.016) (end 2.54 -1.016) (stroke (width 0.254) (type default)) (fill (type background)))",
    "F": "(rectangle (start -2.54 0.762) (end 2.54 -0.762) (stroke (width 0.254) (type default)) (fill (type none)))"
         "(polyline (pts (xy -2.54 0) (xy 2.54 0)) (stroke (width 0.2) (type default)) (fill (type none)))",
    "C": "(polyline (pts (xy -0.508 1.778) (xy -0.508 -1.778)) (stroke (width 0.4) (type default)) (fill (type none)))"
         "(polyline (pts (xy 0.508 1.778) (xy 0.508 -1.778)) (stroke (width 0.4) (type default)) (fill (type none)))"
         "(polyline (pts (xy -2.54 0) (xy -0.508 0)) (stroke (width 0) (type default)) (fill (type none)))"
         "(polyline (pts (xy 2.54 0) (xy 0.508 0)) (stroke (width 0) (type default)) (fill (type none)))",
    "TVS": "(polyline (pts (xy 1.27 1.27) (xy 1.27 -1.27) (xy -1.27 0) (xy 1.27 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))"
           "(polyline (pts (xy -1.27 1.27) (xy -1.27 -1.27)) (stroke (width 0.254) (type default)) (fill (type none)))"
           "(polyline (pts (xy -2.54 0) (xy 2.54 0)) (stroke (width 0) (type default)) (fill (type none)))",
    "SW": "(polyline (pts (xy -2.032 0) (xy 1.778 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))"
          "(circle (center -2.032 0) (radius 0.4) (stroke (width 0) (type default)) (fill (type none)))"
          "(circle (center 2.032 0) (radius 0.4) (stroke (width 0) (type default)) (fill (type none)))",
}


def sym_pins(ref, val, pins):
    """Return {pin: (x, y, angle, name)} in symbol space (y up) and box half sizes."""
    kind, n = symbol_kind(ref, val, pins)
    keys = list(pins)
    if n == 2 and kind in GRAPHICS:
        return {keys[0]: (-5.08, 0, 0, "~"), keys[1]: (5.08, 0, 180, "~")}, None
    names = design.PIN_NAMES.get(NAMES.get(val, ""), {})
    if len(keys) > 8:
        half = (len(keys) + 1) // 2
        if ref.startswith("J"):
            left, right = keys[0::2], keys[1::2]
        else:
            left, right = keys[:half], keys[half:][::-1]
    else:
        left, right = keys, []
    rows = max(len(left), len(right))
    w = 4 * G if right or names else 3 * G
    top = (rows - 1) // 2 * G
    out = {}
    for i, k in enumerate(left):
        out[k] = (-w - G, top - i * G, 0, names.get(k, str(k) if isinstance(k, str) else "~"))
    for i, k in enumerate(right):
        out[k] = (w + G, top - i * G, 180, names.get(k, "~"))
    return out, (w, top + G, top - rows * G)


def lib_symbol(ref, val, pins):
    kind, _ = symbol_kind(ref, val, pins)
    layout, box = sym_pins(ref, val, pins)
    name = f"dj_diy:{kind}_{len(pins)}" + ("" if box is None else f"_{'J' if ref[0]=='J' else 'U'}")
    base = name.split(":")[1]
    g = GRAPHICS[kind] if box is None else (
        f"(rectangle (start {-box[0]:.2f} {box[1]:.2f}) (end {box[0]:.2f} {box[2]:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))")
    pl = "\n".join(f'(pin passive line (at {x:.2f} {y:.2f} {a}) (length {2.54}) (name "{nm}" (effects (font (size 1.1 1.1)))) '
                   f'(number "{k}" (effects (font (size 1 1)))))' for k, (x, y, a, nm) in layout.items())
    hide = "(pin_numbers hide) (pin_names hide)" if box is None else "(pin_names (offset 0.6))"
    text = (f'(symbol "{name}" {hide} (in_bom yes) (on_board yes)\n'
            f'(property "Reference" "{ref.rstrip("0123456789")}" (at 0 0 0) (effects (font (size 1.27 1.27))))\n'
            f'(property "Value" "{val}" (at 0 0 0) (effects (font (size 1.27 1.27))))\n'
            f'(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'(symbol "{base}_0_1" {g})\n(symbol "{base}_1_1" {pl}))')
    return name, text


def make(board):
    parts = design.BOARDS[board]()
    libs, body = {}, []
    listed = [r for _, refs in BLOCKS[board] for r in refs]
    assert sorted(listed) == sorted(parts), set(listed) ^ set(parts)
    page = uid(board, "page")
    paper, W, H = ('"A2"', 574, 384) if board == "key_board" else ('"User" 841 330', 820, 300)
    X0, Y0 = 15.24, 25.4
    x, y, row_h = X0, Y0, 0
    for title, refs in BLOCKS[board]:
        # lay parts of one block on a small grid, big parts first
        items = []
        for r in refs:
            v, fp, pins, note = parts[r]
            lay, box = sym_pins(r, v, pins)
            up = (box[1] if box else 2.54) + 5.08
            dn = (-box[2] if box else 2.54) + 2.54
            half = max(abs(p[0]) for p in lay.values()) + 15.24
            items.append((r, half, up, dn))
        big = [i for i in items if i[2] + i[3] > 14]
        small = [i for i in items if i[2] + i[3] <= 14]
        cx, bh, places = 2.54, 0, []
        for r, half, up, dn in big:
            places.append((r, cx + half, 7.62 + up)); cx += 2 * half; bh = max(bh, 7.62 + up + dn)
        if small:
            per_col = max(5, min(8, int(bh // 12.7) or 5))
            for i in range(0, len(small), per_col):
                col = small[i:i + per_col]
                half = max(c[1] for c in col)
                for j, c in enumerate(col):
                    places.append((c[0], cx + half, 7.62 + 7.62 + j * 12.7))
                bh = max(bh, 7.62 + len(col) * 12.7 + 2.54)
                cx += 2 * half
        bw = cx + 2.54
        if x + bw > W:
            x, y, row_h = X0, y + row_h + 7.62, 0
        sn = lambda v: round(v / 1.27) * 1.27
        bx, by = sn(x), sn(y)
        body.append(f'(rectangle (start {bx:.2f} {by:.2f}) (end {bx+bw:.2f} {by+bh:.2f}) (stroke (width 0.2) (type dash)) (fill (type none)) (uuid {uid(board,title,"r")}))')
        body.append(f'(text "{title}" (at {bx+2.54:.2f} {by+5.08:.2f} 0) (effects (font (size 2.2 2.2) bold) (justify left bottom)) (uuid {uid(board,title,"t")}))')
        for r, px, py in places:
            emit(board, page, parts, r, sn(bx + px), sn(by + py), libs, body)
        x += bw + 7.62
        row_h = max(row_h, bh)
    assert y + row_h < H + 20, (board, y + row_h)
    nice = {"key_board": "Key board (3 identical boards: deck A, deck B, mixer)", "main_board": "Main board: control, sound card, power"}[board]
    out = (f'(kicad_sch (version 20230121) (generator dj_diy)\n(uuid {page})\n(paper {paper})\n'
           f'(title_block (title "DJ_DIY - {nice}") (rev "1.0") (company "CC BY-NC 4.0 - github.com/Mafuo-git/DJ_DIY"))\n'
           f'(lib_symbols\n' + "\n".join(libs.values()) + "\n)\n" + "\n".join(body) +
           '\n(sheet_instances (path "/" (page "1")))\n)\n')
    open(f"{OUT}/{board}.kicad_sch", "w").write(out)
    pro = f"{OUT}/{board}.kicad_pro"
    if not os.path.exists(pro):
        open(pro, "w").write('{"meta": {"filename": "%s.kicad_pro", "version": 1}}\n' % board)
    print("wrote", board, len(parts), "parts")


def emit(board, page, parts, ref, x, y, libs, body):
    val, fp, pins, note = parts[ref]
    name, text = lib_symbol(ref, val, pins)
    libs[name] = text
    lay, box = sym_pins(ref, val, pins)
    ty = y - (box[1] if box else 2.0) - 0.8
    pl = "\n".join(f'(pin "{k}" (uuid {uid(board, ref, k)}))' for k in pins)
    body.append(
        f'(symbol (lib_id "{name}") (at {x:.2f} {y:.2f} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {uid(board, ref)})\n'
        f'(property "Reference" "{ref}" (at {x-0.5:.2f} {ty:.2f} 0) (effects (font (size 1.27 1.27) bold) (justify right bottom)))\n'
        f'(property "Value" "{val}" (at {x+0.5:.2f} {ty:.2f} 0) (effects (font (size 1.27 1.27)) (justify left bottom)))\n'
        f'(property "Footprint" "{fp}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))\n'
        f'(property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))\n'
        f'(property "Note" "{note}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))\n{pl}\n'
        f'(instances (project "{board}" (path "/{page}" (reference "{ref}") (unit 1)))))')
    for k, net in pins.items():
        px, py, ang, _ = lay[k]
        gx, gy = x + px, y - py
        if not net:
            body.append(f'(no_connect (at {gx:.2f} {gy:.2f}) (uuid {uid(board, ref, k, "nc")}))')
            continue
        a, just = (180, "right") if ang == 0 else (0, "left")
        body.append(f'(global_label "{net}" (shape passive) (at {gx:.2f} {gy:.2f} {a}) (fields_autoplaced) '
                    f'(effects (font (size 1.1 1.1)) (justify {just})) (uuid {uid(board, ref, k, "l")}))')


def check():
    import pcbnew
    bad = 0
    for board in design.BOARDS:
        net = f"{HERE}/build/{board}.net"
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "-o", net, f"{OUT}/{board}.kicad_sch"], check=True, capture_output=True)
        sch = {}
        for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]*)"\)(.*?)(?=\n    \(net |\Z)', open(net).read(), re.S):
            for r, p in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', m.group(2)):
                sch[(r, p)] = "" if m.group(1).startswith("unconnected") else m.group(1).lstrip("/")
        pcb = {}
        for fp in pcbnew.LoadBoard(f"{OUT}/{board}.kicad_pcb").GetFootprints():
            for pad in fp.Pads():
                if pad.GetNumber():
                    pcb[(fp.GetReference(), pad.GetNumber())] = pad.GetNetname()
        diff = [k for k in set(sch) | set(pcb) if sch.get(k, "") != pcb.get(k, "")]
        print(f"{board}: {len(sch)} schematic pins, {len(pcb)} pads, {len(set(filter(None, pcb.values())))} nets, {len(diff)} differences", diff[:8])
        bad += len(diff)
    sys.exit(bool(bad))


if __name__ == "__main__":
    check() if "check" in sys.argv else [make(b) for b in design.BOARDS]
