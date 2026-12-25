"""Single source of truth for the DJ_DIY electronics.

Both the schematics and the PCBs are generated from the tables below, so they
cannot drift apart. Each part: ref -> (value, footprint, {pin: net}, note).
Net "" means intentionally unconnected.
"""
R0805 = "Resistor_SMD:R_0805_2012Metric_Pad1.20x1.40mm_HandSolder"
C0805 = "Capacitor_SMD:C_0805_2012Metric_Pad1.18x1.45mm_HandSolder"
SO16 = "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm"
SO14 = "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm"
IDC10 = "Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical"
XH = "Connector_JST:JST_XH_B{0}B-XH-A_1x{0:02d}_P2.50mm_Vertical"
PICO = "dj_diy:RPi_Pico_Socket"
HDR6 = "Connector_PinSocket_2.54mm:PinSocket_1x06_P2.54mm_Vertical"

PIN_NAMES = {
    "HC165": {1: "~{PL}", 2: "CP", 3: "D4", 4: "D5", 5: "D6", 6: "D7", 7: "~{Q7}", 8: "GND",
              9: "Q7", 10: "DS", 11: "D0", 12: "D1", 13: "D2", 14: "D3", 15: "~{CE}", 16: "VCC"},
    "HC4051": {1: "Y4", 2: "Y6", 3: "Z", 4: "Y7", 5: "Y5", 6: "~{E}", 7: "VEE", 8: "GND",
               9: "S2", 10: "S1", 11: "S0", 12: "Y3", 13: "Y0", 14: "Y1", 15: "Y2", 16: "VCC"},
    "AHCT125": {1: "~{1OE}", 2: "1A", 3: "1Y", 4: "~{2OE}", 5: "2A", 6: "2Y", 7: "GND",
                8: "3Y", 9: "3A", 10: "~{3OE}", 11: "4Y", 12: "4A", 13: "~{4OE}", 14: "VCC"},
    "PICO": {1: "GP0", 2: "GP1", 3: "GND", 4: "GP2", 5: "GP3", 6: "GP4", 7: "GP5", 8: "GND",
             9: "GP6", 10: "GP7", 11: "GP8", 12: "GP9", 13: "GND", 14: "GP10", 15: "GP11",
             16: "GP12", 17: "GP13", 18: "GND", 19: "GP14", 20: "GP15", 21: "GP16", 22: "GP17",
             23: "GND", 24: "GP18", 25: "GP19", 26: "GP20", 27: "GP21", 28: "GND", 29: "GP22",
             30: "RUN", 31: "GP26", 32: "GP27", 33: "AGND", 34: "GP28", 35: "ADC_VREF",
             36: "3V3", 37: "3V3_EN", 38: "GND", 39: "VSYS", 40: "VBUS"},
    "DAC": {1: "SCK", 2: "BCK", 3: "DIN", 4: "LCK", 5: "GND", 6: "VIN"},
    "LED": {1: "VDD", 2: "DOUT", 3: "GND", 4: "DIN"},
    "BAT54S": {1: "A", 2: "K", 3: "COM"},
}
KIND = {}


def _pins(names, **kw):
    """Map pin names to nets and return {pin number: net}, all pins present."""
    inv = {v.strip("~{}"): k for k, v in names.items()}
    out = {k: "" for k in names}
    for name, net in kw.items():
        out[inv[name.lstrip("_")]] = net
    return out


# ------------------------------------------------------------------ KEY board
# 4 x 4 grid, 24 mm pitch, 96 x 96 mm. Rows from the top (far side) down.
# K1 K2 K3 [encoder] / K4..K7 / K8..K11 / K12 and K13 (wide caps, half columns)
KEY_PITCH = 24.0
KEY_SIZE = 96.0
KEY_POS = {}
for i in range(3):
    KEY_POS[1 + i] = (12 + 24 * i, 12)
for i in range(4):
    KEY_POS[4 + i] = (12 + 24 * i, 36)
    KEY_POS[8 + i] = (12 + 24 * i, 60)
KEY_POS[12] = (24, 84)
KEY_POS[13] = (72, 84)
ENC_POS = (84, 12)


def key_board():
    p = {}
    n165 = PIN_NAMES["HC165"]
    # input index 0..15 -> net. Index = bit position in the 16-bit word.
    inputs = [f"KEY{i}" for i in range(1, 14)] + ["ENC_A", "ENC_B", "ENC_SW"]
    # U1 is shifted out first: its D7 is the first bit on the wire (bit 15).
    lo, hi = inputs[:8], inputs[8:]
    p["U1"] = ("74HC165D", SO16, _pins(n165, PL="SR_LOAD", CP="SR_CLK", CE="GND", GND="GND", VCC="+3V3",
               DS="SR_CASC", Q7="SR_Q", **{f"D{i}": hi[i] for i in range(8)}), "inputs 8-15")
    p["U2"] = ("74HC165D", SO16, _pins(n165, PL="SR_LOAD", CP="SR_CLK", CE="GND", GND="GND", VCC="+3V3",
               DS="GND", Q7="SR_CASC", **{f"D{i}": lo[i] for i in range(8)}), "inputs 0-7")
    for i, net in enumerate(inputs):
        p[f"R{i+1}"] = ("10k", R0805, {1: "+3V3", 2: net}, "pull-up")
    p["R17"] = ("330R", R0805, {1: "LED_IN", 2: "LED_D0"}, "LED series")
    p["R18"] = ("100R", R0805, {1: "SR_Q", 2: "SR_DATA"}, "data series")
    for i in range(1, 14):
        p[f"SW{i}"] = ("MX", "Button_Switch_Keyboard:SW_Cherry_MX_1.00u_PCB", {1: f"KEY{i}", 2: "GND"}, "key")
    p["ENC1"] = ("EC11", "Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm",
                 {"A": "ENC_A", "B": "ENC_B", "C": "GND", "S1": "ENC_SW", "S2": "GND", "MP": "GND"}, "encoder")
    # LED chain follows the shortest snake through the grid, order = LED_ORDER
    for n, k in enumerate(LED_ORDER):
        p[f"D{k}"] = ("SK6812MINI-E", "dj_diy:SK6812MINI-E_Reverse",
                      {1: "+5V", 2: f"LED_D{n+1}" if n < 12 else "", 3: "GND", 4: f"LED_D{n}"}, f"LED of SW{k}")
    p["C1"] = ("100n", C0805, {1: "+3V3", 2: "GND"}, "U1 decoupling")
    p["C2"] = ("100n", C0805, {1: "+3V3", 2: "GND"}, "U2 decoupling")
    p["C3"] = ("10u", C0805, {1: "+5V", 2: "GND"}, "LED bulk")
    for i, _ in enumerate(range(4)):
        p[f"C{4+i}"] = ("100n", C0805, {1: "+5V", 2: "GND"}, "LED decoupling")
    p["J1"] = ("KEYS", IDC10, KEY_CABLE_LOCAL, "ribbon to main board")
    return p


LED_ORDER = [1, 2, 3, 7, 6, 5, 4, 8, 9, 10, 11, 13, 12]
# Same pin-out on both ends of the ribbon. Every signal sits next to a GND or a supply.
KEY_CABLE_LOCAL = {1: "+5V", 2: "+5V", 3: "GND", 4: "SR_CLK", 5: "GND", 6: "SR_LOAD",
                   7: "+3V3", 8: "SR_DATA", 9: "GND", 10: "LED_IN"}

# ----------------------------------------------------------------- MAIN board
# (mux, channel) -> net; must match firmware/src/board.h
ANALOG = {
    (0, 0): "A_GAIN", (0, 1): "A_HI", (0, 2): "A_MID", (0, 3): "A_LOW", (0, 4): "A_FILT", (0, 5): "A_VOL",
    (0, 6): "A_TEMPO", (0, 7): "A_FX",
    (1, 0): "B_GAIN", (1, 1): "B_HI", (1, 2): "B_MID", (1, 3): "B_LOW", (1, 4): "B_FILT", (1, 5): "B_VOL",
    (1, 6): "B_TEMPO", (1, 7): "B_FX",
    (2, 0): "MASTER", (2, 1): "HPMIX", (2, 2): "XFADER",
    (2, 3): "AUX1", (2, 4): "AUX2", (2, 5): "AUX3", (2, 6): "AUX4", (2, 7): "AUX5",
}


def main_board():
    p = {}
    np = PIN_NAMES["PICO"]
    gnds = {k: "GND" for k, v in np.items() if v == "GND"}
    a1 = _pins(np, GP0="EXP_TX", GP1="EXP_RX", GP2="SR_CLK_P", GP3="SR_LOAD_P", GP4="SDA_A", GP5="SCL_A",
               GP6="SDA_B", GP7="SCL_B", GP8="SR_D0", GP9="SR_D1", GP10="SR_D2", GP11="LED0", GP12="LED1",
               GP13="LED2", GP14="TOUCH_A", GP15="TOUCH_B", GP16="MUX_S0", GP17="MUX_S1", GP18="MUX_S2",
               GP20="EXP_SDA", GP21="EXP_SCL", GP22="LED3",
               GP26="MUX_Z0", GP27="MUX_Z1", GP28="MUX_Z2", AGND="GND", _3V3="+3V3")
    a1.update(gnds)
    p["A1"] = ("Pico RP2040 - control", PICO, a1, "Raspberry Pi Pico in a 2x20 socket")
    a2 = _pins(np, GP6="I2S_D0_P", GP7="I2S_D1_P", GP14="I2S_BCK_P", GP15="I2S_LCK_P", AGND="GND")
    a2.update(gnds)
    p["A2"] = ("Pico 2 RP2350 - audio", PICO, a2, "Raspberry Pi Pico 2 in a 2x20 socket, DSPi firmware")
    n = PIN_NAMES["DAC"]
    p["A3"] = ("GY-PCM5102 - master", HDR6, _pins(n, SCK="GND", BCK="I2S_BCK", DIN="I2S_D0", LCK="I2S_LCK",
               GND="GND", VIN="+5VA"), "master DAC module")
    p["A4"] = ("GY-PCM5102 - phones", HDR6, _pins(n, SCK="GND", BCK="I2S_BCK", DIN="I2S_D1", LCK="I2S_LCK",
               GND="GND", VIN="+5VA"), "headphone DAC module")
    n = PIN_NAMES["HC4051"]
    for m in range(3):
        ch = {f"Y{c}": ANALOG[(m, c)] for c in range(8)}
        p[f"U{m+1}"] = ("74HC4051D", SO16, _pins(n, Z=f"MUX_Z{m}", E="GND", VEE="GND", GND="GND", VCC="+3V3",
                        S0="MUX_S0", S1="MUX_S1", S2="MUX_S2", **ch), f"analog mux {m}")
    p["U4"] = ("74AHCT125D", SO14, {1: "GND", 2: "LED0", 3: "LEDK0", 4: "GND", 5: "LED1", 6: "LEDK1", 7: "GND",
               8: "LEDK2", 9: "LED2", 10: "GND", 11: "LEDK3", 12: "LED3", 13: "GND", 14: "+5V"}, "3.3 V to 5 V LED buffer")
    for i, side in enumerate("ABM"):
        nets = dict(KEY_CABLE_LOCAL)
        nets.update({4: "SR_CLK", 6: "SR_LOAD", 8: f"SR_D{i}", 10: f"LEDK{i}"})
        p[f"J{i+1}"] = (["KEYS A", "KEYS B", "KEYS MIX"][i], IDC10, nets, "ribbon to key board")
    x = lambda k: XH.format(k)
    p["J4"] = ("STRIP A", x(8), {1: "+3V3", 2: "A_GAIN", 3: "A_HI", 4: "A_MID", 5: "A_LOW", 6: "A_FILT", 7: "A_VOL", 8: "GND"}, "channel strip A")
    p["J5"] = ("STRIP B", x(8), {1: "+3V3", 2: "B_GAIN", 3: "B_HI", 4: "B_MID", 5: "B_LOW", 6: "B_FILT", 7: "B_VOL", 8: "GND"}, "channel strip B")
    p["J6"] = ("CENTER", x(5), {1: "+3V3", 2: "MASTER", 3: "HPMIX", 4: "XFADER", 5: "GND"}, "master, headphone mix, crossfader")
    p["J7"] = ("DECK A", x(4), {1: "+3V3", 2: "A_TEMPO", 3: "A_FX", 4: "GND"}, "tempo fader and FX knob, deck A")
    p["J8"] = ("DECK B", x(4), {1: "+3V3", 2: "B_TEMPO", 3: "B_FX", 4: "GND"}, "tempo fader and FX knob, deck B")
    p["J9"] = ("JOG A", x(5), {1: "+3V3", 2: "GND", 3: "SDA_A", 4: "SCL_A", 5: "PLATE_A"}, "AS5600 and touch, deck A")
    p["J10"] = ("JOG B", x(5), {1: "+3V3", 2: "GND", 3: "SDA_B", 4: "SCL_B", 5: "PLATE_B"}, "AS5600 and touch, deck B")
    p["J11"] = ("5V IN", x(2), {1: "+5V_IN", 2: "GND"}, "5 V from the USB hub board")
    p["J12"] = ("DAC2 IN", x(3), {1: "DAC_L", 2: "GND", 3: "DAC_R"}, "line out of the headphone DAC module")
    p["J13"] = ("HP VOL", x(6), {1: "VOL_LT", 2: "HP_L", 3: "GND", 4: "VOL_RT", 5: "HP_R", 6: "GND"}, "dual 10k headphone volume pot")
    p["J14"] = ("HP AMP", x(4), {1: "+5VA", 2: "GND", 3: "HP_L", 4: "HP_R"}, "TPA6132A2 module")
    p["J15"] = ("EXPANSION", "Connector_PinHeader_2.54mm:PinHeader_2x07_P2.54mm_Vertical",
                {1: "+3V3", 2: "+5V", 3: "GND", 4: "LEDK3", 5: "EXP_TX", 6: "EXP_RX", 7: "EXP_SDA", 8: "EXP_SCL",
                 9: "AUX1", 10: "AUX2", 11: "AUX3", 12: "AUX4", 13: "AUX5", 14: "GND"}, "future add-ons")
    r = 1

    def res(val, a, b, note):
        nonlocal r
        p[f"R{r}"] = (val, R0805, {1: a, 2: b}, note)
        r += 1
    res("4k7", "+3V3", "SDA_A", "I2C pull-up"); res("4k7", "+3V3", "SCL_A", "I2C pull-up")
    res("4k7", "+3V3", "SDA_B", "I2C pull-up"); res("4k7", "+3V3", "SCL_B", "I2C pull-up")
    res("1M", "+3V3", "TOUCH_A", "touch charge"); res("10k", "TOUCH_A", "PLATE_A", "touch ESD series")
    res("1M", "+3V3", "TOUCH_B", "touch charge"); res("10k", "TOUCH_B", "PLATE_B", "touch ESD series")
    res("33R", "SR_CLK_P", "SR_CLK", "clock damping"); res("33R", "SR_LOAD_P", "SR_LOAD", "load damping")
    res("33R", "I2S_BCK_P", "I2S_BCK", "I2S damping"); res("33R", "I2S_LCK_P", "I2S_LCK", "I2S damping")
    res("33R", "I2S_D0_P", "I2S_D0", "I2S damping"); res("33R", "I2S_D1_P", "I2S_D1", "I2S damping")
    res("2k2", "DAC_L", "VOL_LT", "headphone level limit"); res("2k2", "DAC_R", "VOL_RT", "headphone level limit")
    res("2k2", "HP_L", "GND", "volume taper"); res("2k2", "HP_R", "GND", "volume taper")
    for i in range(3):
        res("10k", f"LED{i}", "GND", "LED line default low")
    res("10k", "LED3", "GND", "LED line default low")
    for i in range(3):
        res("100k", f"SR_D{i}", "GND", "input default when a key board is unplugged")
    c = 1

    def cap(val, a, note, fp=C0805):
        nonlocal c
        p[f"C{c}"] = (val, fp, {1: a, 2: "GND"}, note)
        c += 1
    for i in range(3):
        cap("100n", "+3V3", f"U{i+1} decoupling")
    cap("100n", "+5V", "U4 decoupling")
    for net in [ANALOG[(m, k)] for m in range(3) for k in range(8) if not ANALOG[(m, k)].startswith("AUX")]:
        cap("10n", net, "wiper filter")
    cap("10u", "+3V3", "3.3 V bulk")
    cap("100n", "+5VA", "analog 5 V")
    cap("47u", "+5V", "5 V bulk", "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm")
    cap("47u", "+5VA", "analog 5 V bulk", "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm")
    p["F1"] = ("PTC 0.5A", "Fuse:Fuse_1812_4532Metric_Pad1.30x3.40mm_HandSolder", {1: "+5V_IN", 2: "+5V"}, "resettable fuse")
    p["D1"] = ("SMBJ5.0A", "Diode_SMD:D_SMB_Handsoldering", {1: "+5V", 2: "GND"}, "TVS surge clamp")
    p["FB1"] = ("600R ferrite", R0805, {1: "+5V", 2: "+5VA"}, "analog supply filter")
    for i, s in enumerate("AB"):
        p[f"D{2+i}"] = ("BAT54S", "Package_TO_SOT_SMD:SOT-23_Handsoldering", {1: "GND", 2: "+3V3", 3: f"TOUCH_{s}"}, "touch ESD clamp")
    return p


BOARDS = {"key_board": key_board, "main_board": main_board}
