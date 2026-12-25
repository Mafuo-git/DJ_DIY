"""Single source for the shopping list. Writes bom.csv and README.md. Usage: python3 make_bom.py"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
A = "https://fr.aliexpress.com/item/{}.html"
# group, part, needed, what to order, lots, price per lot (EUR), source, kind, note
#   kind: P = price read on the page on 2026-12-25, E = our estimate, no page read
#   own = many makers already have it
R = [
    ("Electronics", "Raspberry Pi Pico (RP2040)", 1, "1 board", 1, 4.43, "1005006839247100", "P", "", "control, USB MIDI"),
    ("Electronics", "Raspberry Pi Pico 2 (RP2350)", 1, "1 board", 1, 5.29, "1005012177080804", "P", "", "sound card. Must be an RP2350"),
    ("Electronics", "PCM5102A I2S DAC module (GY-PCM5102, 6-pin side header)", 2, "1 module", 2, 2.62, "1005010706776515", "P", "", "master and headphones"),
    ("Electronics", "TPA6132A2 headphone amplifier module", 1, "1 module", 1, 3.59, "1005006311597693", "P", "", ""),
    ("Electronics", "FE1.1s USB 2.0 hub module", 1, "1 module", 1, 2.16, "1005011685692963", "P", "", "one cable to the PC"),
    ("Electronics", "AS5600 sensor board with 6 x 2.5 mm diametric magnet", 2, "1 set", 2, 1.76, "1005007002350783", "P", "", "jog wheels"),
    ("Electronics", "SK6812MINI-E reverse-mount RGB LED", 39, "100 pcs", 1, 4.09, "1005007576573654", "P", "", ""),
    ("Electronics", "74HC165D SO-16", 6, "10 pcs", 1, 2.14, "33001341239", "P", "", ""),
    ("Electronics", "74HC4051D SO-16", 3, "10 pcs", 1, 1.70, "1005005900594578", "P", "", ""),
    ("Electronics", "74AHCT125D SO-14", 1, "10 pcs", 1, 3.39, "1005010022053816", "P", "", "the T matters: 3.3 V to 5 V"),
    ("Electronics", "BAT54S SOT-23", 2, "100 pcs", 1, 1.84, "1005004981707573", "P", "", "touch ESD clamp"),
    ("Electronics", "PTC fuse 1812, 0.5 A hold", 1, "20 pcs", 1, 2.46, "1005003196244161", "P", "", ""),
    ("Electronics", "SMBJ5.0A, 600 ohm 0805 ferrite, 2 x 47 uF 16 V radial (6.3 mm)", 1, "small lots", 1, 3.00, "", "E", "", ""),
    ("Electronics", "0805 resistor + capacitor kit (33R 100R 330R 2k2 4k7 10k 100k 1M, 10n 100n 10u)", 1, "1 kit", 1, 11.79, "1005003333136932", "P", "own", "check that 10 uF is in the kit"),
    ("Electronics", "2.54 mm female headers: 4 x 1x20, 2 x 1x6; 1 x 2x7 pin header", 1, "1 lot", 1, 2.00, "", "E", "own", ""),
    ("Electronics", "PCB, 2 designs x 5 pcs, 100 x 100 mm, 2 layers, 1.6 mm", 1, "1 order", 1, 13.00, "https://jlcpcb.com", "E", "", "3 key boards and 1 main board used. 4 USD + shipping + VAT"),
    ("Controls", "Outemu MX switch, 3-pin or 5-pin", 39, "50 pcs", 1, 11.39, "1005006396423418", "P", "", "Red = quiet and light, Brown = small bump"),
    ("Controls", "EC11 encoder with push, 20 mm D shaft", 3, "5 pcs", 1, 2.94, "1005008583446552", "P", "", ""),
    ("Controls", "RK11 10k linear pot, centre click, 23 mm D shaft, M9 thread", 14, "15 pcs", 1, 13.69, "1005009828823831", "P", "", "check that nuts are included"),
    ("Controls", "RK097G dual 10k pot, 15 mm shaft", 1, "5 pcs", 1, 1.13, "1005008338544173", "P", "", "headphone volume"),
    ("Controls", "100 mm slide pot 10k linear, 15 mm lever (SC1009N)", 2, "1 pc", 2, 3.49, "1005010542118774", "P", "", "tempo"),
    ("Controls", "60 mm slide pot 10k linear, 10 mm lever, 88 mm body", 3, "5 pcs", 1, 5.29, "1005006151894946", "P", "", "volumes and crossfader"),
    ("Mechanics", "608-2RS bearing", 4, "10 pcs", 1, 5.19, "1005008537901204", "P", "", ""),
    ("Mechanics", "M8 x 40 A2 hex bolt, full thread (ISO 4017)", 2, "2 pcs", 1, 2.00, "", "E", "", "stainless A2: steel would disturb the magnet"),
    ("Mechanics", "M8 A2 nyloc nut", 2, "1 lot", 1, 2.00, "32988995881", "P", "", ""),
    ("Mechanics", "M3 heat-set insert, 4.2 to 4.6 mm outside, 5 mm long", 24, "1 lot", 1, 3.99, "1005006838108683", "P", "own", ""),
    ("Mechanics", "M3 screws 6 / 8 / 10 / 12 mm and nuts", 1, "1 kit", 1, 8.01, "1005005685685750", "P", "own", ""),
    ("Mechanics", "Rubber feet 10 mm", 12, "1 lot", 1, 2.42, "1005009513504427", "P", "", ""),
    ("Mechanics", "Copper or aluminium tape with conductive glue", 1, "1 roll", 1, 2.00, "", "E", "own", "touch surface of the platters"),
    ("Mechanics", "PETG or PLA, about 1.5 kg + 60 g translucent", 1, "1.5 kg", 1, 24.00, "", "E", "own", "16 EUR per kg assumed"),
    ("Cables", "2x5 IDC ribbon cable, 2.54 mm, 30 to 40 cm", 3, "1 pc", 3, 1.51, "1005002761667996", "P", "", ""),
    ("Cables", "2x5 box header, 2.54 mm", 6, "10 pcs", 1, 3.19, "1005005509699672", "P", "", ""),
    ("Cables", "3.5 mm stereo panel jack", 2, "5 pcs", 1, 1.99, "1005012792705671", "P", "", ""),
    ("Cables", "USB-C panel socket, 4 wires, with 5.1k resistors", 1, "1 pc", 1, 1.25, "1005007574749029", "P", "", "without the resistors a C-to-C cable gives no power"),
    ("Cables", "USB pigtail: 1 x male plug for the Pico, 1 x for the Pico 2", 2, "1 pc", 2, 1.06, "1005013464939745", "P", "", "match the socket of your boards"),
    ("Cables", "28 AWG stranded wire, several colours", 1, "1 kit", 1, 6.99, "1005006350734418", "P", "own", ""),
]
FEE = 5                   # EUR per tariff category: 3 customs duty + 2 Union handling fee
TYPES = (8, 18)           # our guess: half of the list bought inside the EU / everything from outside
TYPES_OWN = (8, 13)       # same, without the (*) lines


def main():
    total = sum(r[4] * r[5] for r in R)
    own = sum(r[4] * r[5] for r in R if r[8] == "own")
    est = sum(r[4] * r[5] for r in R if r[7] == "E")
    link = lambda s: "" if not s else s if s.startswith("http") else A.format(s)
    with open(os.path.join(HERE, "bom.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["group", "part", "needed", "order as", "lots", "EUR per lot", "EUR", "price type", "often already owned", "link", "note"])
        for g, p, n, o, l, e, s, k, ow, note in R:
            w.writerow([g, p, n, o, l, f"{e:.2f}", f"{l * e:.2f}", "read 2026-12-25" if k == "P" else "estimate", "yes" if ow else "", link(s), note])
    md = ["# Bill of materials", "",
          "Prices include VAT and were read on AliExpress France on 2026-12-25. They move every day, and shipping depends on the basket. Lines marked *est.* are estimates, no shop page was read. The same list is in [bom.csv](bom.csv).", ""]
    for g in dict.fromkeys(r[0] for r in R):
        md += [f"## {g}", "", "| Part | Needed | Order as | Lots | EUR | Note |", "|---|---|---|---|---|---|"]
        for _, p, n, o, l, e, s, k, ow, note in (r for r in R if r[0] == g):
            name = f"[{p}]({link(s)})" if s else p
            md.append(f"| {name}{' (*)' if ow else ''} | {n} | {o} | {l} | {l * e:.2f}{' est.' if k == 'E' else ''} | {note} |")
        md += ["", f"Subtotal: **{sum(r[4] * r[5] for r in R if r[0] == g):.2f} EUR**", ""]
    lo, hi = TYPES[0] * FEE, TYPES[1] * FEE
    olo, ohi = TYPES_OWN[0] * FEE, TYPES_OWN[1] * FEE
    md += ["(*) Often already in a maker's workshop.", "", "## Real total", "", "| | Starting from nothing | With the (*) lines already owned |", "|---|---|---|",
           f"| Parts | {total:.0f} EUR | {total - own:.0f} EUR |",
           f"| EU import fees, {TYPES[0]} to {TYPES[1]} / {TYPES_OWN[0]} to {TYPES_OWN[1]} categories assumed | {lo} to {hi} EUR | {olo} to {ohi} EUR |",
           f"| **Total** | **{total + lo:.0f} to {total + hi:.0f} EUR** | **{total - own + olo:.0f} to {total - own + ohi:.0f} EUR** |", "",
           f"Of this, {est:.0f} EUR are estimates.", "",
           "**The target was 100 EUR, 150 EUR at most: this list does not meet it as it stands.** The parts alone fit if you own the usual consumables. The import fees push it over.", "",
           "Why the fees: since 1 July 2026 the EU charges 3 EUR per tariff category on parcels under 150 EUR from outside the EU ([Council of the EU](https://www.consilium.europa.eu/ro/press/press-releases/2026/02/11/council-gives-final-green-light-to-new-customs-duty-rules-for-small-parcels/pdf/)). Since 1 November 2026 a 2 EUR handling fee comes on top ([Irish Revenue](https://www.revenue.ie/en/customs/individuals/union-handling-fee/index.aspx)), also counted per category ([NeoTeo](https://www.neoteo.com/en/the-eus-eur2-parcel-fee-applies-per-article-category)). Two different switches are one category, a switch and a bearing are two. The number of categories is our guess: the shop shows the real amount at checkout.", "",
           "## How to spend less", "",
           "| Change | Saves about | What you lose |", "|---|---|---|",
           "| 10 x RV09 centre-click pots + 4 RK11 instead of 15 RK11 | 7 EUR | no threaded nut: the knobs wobble more |",
           "| 30 + 10 switches instead of 50 | 1 EUR | no spares |",
           "| Screws, bearings, nuts, tape, fuse, feet from a local shop or an EU warehouse | 5 EUR per category | slightly higher prices |",
           "| Group everything of one category in one order | 5 EUR per avoided repeat | a little planning |",
           "| Skip the TPA6132A2 board and use powered headphones or a small amp you own | 4 EUR | headphone socket on the table |",
           "| Share the PCB order: 5 key boards make one table and 2 spares, 5 main boards make 5 tables | up to 10 EUR | need other builders |", "",
           "## Order in this sequence", "",
           "1. **Pico 2 first (5 EUR).** Do the [audio gate test](../docs/build-guide.md#step-0---audio-gate-test-before-buying-the-rest) before buying the rest.",
           "2. Pots, faders, encoder, switches, sensor, bearings. Measure them, print the fit coupon.",
           "3. PCBs, only after the fit test and a last look at the footprints with the real parts in hand.", "",
           "Edit the prices in `make_bom.py`, then run it to refresh both files.", ""]
    open(os.path.join(HERE, "README.md"), "w", encoding="utf-8").write("\n".join(md))
    print(f"total {total:.2f}, owned {own:.2f}, estimates {est:.2f}")


main()
