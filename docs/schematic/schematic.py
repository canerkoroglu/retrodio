"""Circuit schematic of the phone: 4 x AA + buck-boost power, ESP32-C3 Super Mini and the modules.

Run from the repository root:
  uv run --no-project --python 3.12 --with schemdraw --with matplotlib -- python docs/schematic/schematic.py

Writes docs/schematic/schematic.svg and schematic.png. Pin map and part values follow
docs/phase1-hardware-validation.md (sections 3 and 4.1); only the power entry differs (batteries).
"""
from pathlib import Path

import schemdraw
import schemdraw.elements as elm

schemdraw.use("matplotlib")
OUT = Path(__file__).resolve().parent
NET = "#1f4e9e"              # net tag colour
NOTE = "#444444"
FS, FS_NOTE, FS_PIN = 13, 12, 12

d = schemdraw.Drawing(show=False)
d.config(unit=2, fontsize=FS, lw=1.2)


# ------------------------------------------------------------------ helpers
def add(e):
    return d.add(e)


def line(a, b):
    return add(elm.Line().at(a).to(b))


def dot(p):
    add(elm.Dot().at(p))


def gnd(p):
    add(elm.Ground().at(p).theta(0))


def rail(p, name):
    add(elm.Vdd().at(p).theta(0).label(name, fontsize=FS))


def tag(p, name, side="left"):
    t = elm.Tag(width=0.19 * len(name) + 0.8, height=0.7).at(p).color(NET)
    t = t.left() if side == "left" else t.right()
    add(t.label(name, fontsize=FS_PIN, color=NET))


def wire_tag(p, name, side="left", length=1.0):
    q = (p[0] - length if side == "left" else p[0] + length, p[1])
    line(p, q)
    tag(q, name, side)


def text(p, s, size=FS_NOTE, color=NOTE, halign="left", valign="top"):
    add(elm.Label().at(p).label(s, fontsize=size, color=color, halign=halign, valign=valign))


def res(p, direction, value, length=1.8, loc=None):
    e = getattr(elm.Resistor().at(p), direction)().length(length)
    return add(e.label(value, fontsize=FS, loc=loc) if loc else e.label(value, fontsize=FS))


def cap(p, value, length=1.8, polar=False, loc="bottom"):
    return add(elm.Capacitor(polar=polar).at(p).down().length(length).label(value, fontsize=FS, loc=loc))


def module(title, at, w=4.0, sp=1.6, left=(), right=(), top=(), bottom=(), anchor=None, title_dy=None):
    """Box with pins; left/right lists are top-to-bottom. A pin may be (name, anchor key)."""
    def pins(side, names):
        out = []
        for n in names:
            name, key = (n if isinstance(n, tuple) else (n, n))
            out.append(elm.IcPin(name=name, side=side, anchorname=key))
        return out
    p = pins("left", list(reversed(left))) + pins("right", list(reversed(right))) + pins("top", top) + pins("bottom", bottom)
    ic = elm.Ic(pins=p, w=w, pinspacing=sp, edgepadH=0.7, edgepadW=0.7, lsize=FS_PIN).right()
    ic = add(ic.anchor(anchor).at(at) if anchor else ic.at(at))
    b = ic.get_bbox(transform=True)
    dy = title_dy if title_dy is not None else (1.9 if top else 0.45)
    text(((b.xmin + b.xmax) / 2, b.ymax + dy), title, size=FS + 1, color="black", halign="center", valign="bottom")
    return ic


def a(el, key):
    return el.absanchors[key]


def decoupling(p, rail_name, values, note=None, dx=1.9):
    """Rail symbol with caps to ground, drawn beside a module (same net by name)."""
    x, y = p
    rail((x, y), rail_name)
    if len(values) > 1:
        line((x, y), (x + dx * (len(values) - 1), y))
    for i, v in enumerate(values):
        xi = x + dx * i
        if len(values) > 1 and i < len(values) - 1:
            dot((xi, y))
        cap((xi, y), v, length=1.6, polar=v.endswith("µF") and float(v[:-2]) >= 47)
        gnd((xi, y - 1.6))
    if note:
        text((x - 0.2, y - 2.5), note)


def section(p, s):
    text(p, s, size=17, color="black", valign="bottom")


# ------------------------------------------------------------------ title
text((0, 7.6), "Retro Audio Guestbook: circuit (4 × AA, ESP32-C3 Super Mini)", size=24, color="black", valign="bottom")
text((0, 7.0), "Pin map and values: docs/phase1-hardware-validation.md §3–4.  Nets with the same name are connected.  "
               "5V_SW and 3V3_SW are switched off in deep sleep.", size=14)

# ------------------------------------------------------------------ power entry
section((0, 3.6), "POWER")
add(elm.Battery().up().at((0, -3)).length(2).label("BT1\n4 × AA\n4.0–6.4 V", loc="bottom"))
gnd((0, -3))
line((0, -1), (0, 0))
add(elm.Fuse().right().at((0, 0)).length(3.0).label("F1 PTC\n1.5 A hold"))
add(elm.Switch().right().at((3.0, 0)).length(3.0).label("SW1 on/off\n(back wall)"))
line((6.0, 0), (8.6, 0))
dot((7.2, 0)); cap((7.2, 0), "100µF", polar=True); gnd((7.2, -1.8))
dc = module("M1  buck-boost  5 V", (8.6, 0), w=4.6, left=[("VIN+", "VINP"), ("VIN−", "VINM")],
            right=[("VOUT+", "VOUTP"), ("VOUT−", "VOUTM")], anchor="VINP")
for k, dx in (("VINM", -0.6), ("VOUTM", 0.6)):
    p = a(dc, k)
    q = (p[0] + dx, p[1])
    line(p, q); line(q, (q[0], q[1] - 0.8)); gnd((q[0], q[1] - 0.8))
bdc = dc.get_bbox(transform=True)
text(((bdc.xmin + bdc.xmax) / 2 - 1.0, bdc.ymin - 1.4), "Must step down AND up (4.0–6.4 V in).\nThe MT3608 boost module cannot:\nwith 4 fresh AA it gives ≈6 V.",
     halign="center", color="#a02020")
xo = a(dc, "VOUTP")[0]
xs = xo + 8.2                                       # Q1 source
line(a(dc, "VOUTP"), (xs, 0))
dot((xo + 1.4, 0)); cap((xo + 1.4, 0), "1000µF", polar=True); gnd((xo + 1.4, -1.8))
dot((xo + 3.4, 0)); cap((xo + 3.4, 0), "100nF"); gnd((xo + 3.4, -1.8))
dot((xo + 4.6, 0)); rail((xo + 4.6, 0), "5V")
text((xo + 0.9, -3.4), "5 V bus, always on\n(also the Super Mini 5V pin)")

# rail switch: Q1 P-MOSFET high side, Q2 gate driver
q1 = add(elm.PFet().theta(90).reverse().anchor("source").at((xs, 0)))
text((xs + 0.75, 0.9), "Q1 AO3401A", halign="center", valign="bottom", size=FS, color="black")
g, dr = a(q1, "gate"), a(q1, "drain")
yg = -2.8
xa, xb = xs - 2.9, xs - 1.4
line(g, (g[0], yg)); dot((g[0], yg))
dot((xa, 0)); dot((xb, 0))
cap((xa, 0), "470nF", length=abs(yg), loc="top")
res((xb, 0), "down", "100k", length=abs(yg), loc="bottom")
line((xa, yg), (g[0], yg))
res((g[0], yg), "down", "10k", length=2.0, loc="bottom")
q2 = add(elm.NFet().theta(0).reverse().anchor("drain").at((g[0], yg - 2.0)))
text((g[0] - 0.4, yg - 2.1), "Q2 2N7002", halign="right", valign="bottom", size=FS, color="black")
gnd(a(q2, "source"))
gq = a(q2, "gate")
n = (gq[0] - 1.4, gq[1])
line(gq, n); dot(n)
res(n, "down", "100k", length=1.6, loc="top"); gnd((n[0], n[1] - 1.6))
wire_tag(n, "PWR_EN", length=1.6)
text((g[0] + 1.6, yg - 2.4), "PWR_EN high: rail on.\nLow / high-Z (boot, deep\nsleep): rail off.\n470 nF: soft start ≈ 5 ms.")
# switched rails
x5 = dr[0] + 1.4
line(dr, (x5 + 3.0, 0)); dot((x5, 0)); rail((x5, 0), "5V_SW")
dot((x5 + 1.6, 0)); cap((x5 + 1.6, 0), "1µF"); gnd((x5 + 1.6, -1.8))
u1 = add(elm.VoltageRegulator().right().anchor("in").at((x5 + 3.0, 0)).label("U1 XC6206P332\nor MCP1700-3302", loc="top"))
gnd(a(u1, "gnd"))
uo = a(u1, "out")
line(uo, (uo[0] + 2.6, 0)); dot((uo[0] + 1.2, 0)); cap((uo[0] + 1.2, 0), "1µF"); gnd((uo[0] + 1.2, -1.8))
rail((uo[0] + 2.6, 0), "3V3_SW")
text((a(u1, "gnd")[0], -3.0), "mic supply, Iq 1–2 µA", halign="center")

# ------------------------------------------------------------------ MCU
section((0, -10.6), "CONTROLLER")
mcu_left = [("5V", "P5V"), "GND", ("3V3", "P3V3"), "GPIO4", "GPIO3", "GPIO2", "GPIO1", "GPIO0"]
mcu_right = ["GPIO5", "GPIO6", "GPIO7", "GPIO8", "GPIO9", "GPIO10", "GPIO20", "GPIO21"]
mcu = module("ESP32-C3 Super Mini (on sockets)", (12.0, -14.4), w=6.0, sp=3.2, left=mcu_left, right=mcu_right, anchor="P5V",
             title_dy=0.5)
xl, xr = a(mcu, "P5V")[0], a(mcu, "GPIO5")[0]


def yp(k):
    return a(mcu, k)[1]


line(a(mcu, "P5V"), (xl - 1.2, yp("P5V"))); rail((xl - 1.2, yp("P5V")), "5V")
line(a(mcu, "GND"), (xl - 1.2, yp("GND"))); gnd((xl - 1.2, yp("GND")))
line(a(mcu, "P3V3"), (xl - 1.2, yp("P3V3"))); rail((xl - 1.2, yp("P3V3")), "3V3")
XT = xl - 7.4                                        # tag column, left
wire_tag(a(mcu, "GPIO4"), "SD_SCK", length=xl - XT)
# GPIO3: hook input with 10k pull-up, 100 nF and 1k series
y = yp("GPIO3"); nx = xl - 1.4
line(a(mcu, "GPIO3"), (nx, y)); dot((nx, y))
res((nx, y), "up", "10k", length=1.6, loc="bottom"); rail((nx, y + 1.6), "3V3")
cap((nx, y), "100nF", length=1.6); gnd((nx, y - 1.6))
line((nx, y), (xl - 2.6, y)); res((xl - 2.6, y), "left", "1k", length=2.4); line((xl - 5.0, y), (XT, y)); tag((XT, y), "HOOK")
# GPIO2: SD CS with 100k pull-up
y = yp("GPIO2"); nx = xl - 4.4
line(a(mcu, "GPIO2"), (XT, y)); dot((nx, y)); res((nx, y), "up", "100k", length=1.6, loc="bottom"); rail((nx, y + 1.6), "3V3")
tag((XT, y), "SD_CS")
# GPIO1 / GPIO0: I2S clocks with 100k pull-down and 47R series
for k, net in (("GPIO1", "WS"), ("GPIO0", "BCLK")):
    y = yp(k); nx = xl - 1.4
    line(a(mcu, k), (nx, y)); dot((nx, y)); res((nx, y), "down", "100k", length=1.6, loc="bottom"); gnd((nx, y - 1.6))
    line((nx, y), (xl - 2.6, y)); res((xl - 2.6, y), "left", "47Ω", length=2.4); line((xl - 5.0, y), (XT, y)); tag((XT, y), net)
XR = xr + 6.4                                        # tag column, right
for k, net, pull in (("GPIO5", "MIC_SD", "100k"), ("GPIO6", "AMP_DIN", None), ("GPIO7", "LED_DATA", "10k"),
                     ("GPIO8", "SDA", None), ("GPIO9", "SCL", None), ("GPIO10", "PWR_EN", None),
                     ("GPIO20", "SD_MISO", None), ("GPIO21", "SD_MOSI", None)):
    y = yp(k)
    wire_tag(a(mcu, k), net, side="right", length=XR - xr)
    if pull:
        nx = xr + 1.4
        dot((nx, y)); res((nx, y), "down", pull, length=1.6, loc="bottom"); gnd((nx, y - 1.6))
b = mcu.get_bbox(transform=True)
text((52.0, 3.6), "NOTES", size=17, color="black", valign="bottom")
text((52.0, 2.6),
     "• USB-C: flash and debug only with SW1 OFF. The Super Mini ties USB VBUS to its 5V pin, so USB then\n"
     "   powers the whole phone; with SW1 on, M1 and the PC would both drive the 5 V bus.\n"
     "• Desolder the Super Mini's red power LED (1–3 mA, always on).\n"
     "• SDA / SCL: 4.7k to 3V3 only if the OLED module has no pull-ups.\n"
     "• SD_MISO / SD_MOSI: 10k to 3V3_SW only if the SD module has no pull-ups.")

# ------------------------------------------------------------------ modules on the base plate
X0 = 38.0
section((X0 - 2.6, -10.6), "MODULES (base plate)")
sd = module("microSD module (5 V in)", (X0 + 3.2, -15.8), w=4.4, left=["CS", "SCK", "MOSI", "MISO"],
            top=["VCC"], bottom=["GND"], anchor="CS")
for k, net in (("CS", "SD_CS"), ("SCK", "SD_SCK"), ("MOSI", "SD_MOSI"), ("MISO", "SD_MISO")):
    wire_tag(a(sd, k), net)
rail(a(sd, "VCC"), "5V_SW"); gnd(a(sd, "GND"))
bsd = sd.get_bbox(transform=True)
decoupling((bsd.xmax + 1.6, -15.4), "5V_SW", ["47µF", "100nF"], "at the module")

amp = module("MAX98357A amplifier", (X0 + 3.2, -30.0), w=4.4, left=["BCLK", "LRC", "DIN", "GAIN", "SD"],
             right=[("OUT+", "OUTP"), ("OUT−", "OUTM")], top=["VIN"], bottom=["GND"], anchor="BCLK")
for k, net in (("BCLK", "BCLK"), ("LRC", "WS"), ("DIN", "AMP_DIN")):
    wire_tag(a(amp, k), net)
p = a(amp, "GAIN")
res(p, "left", "100k", length=2.4, loc="bottom"); rail((p[0] - 2.4, p[1]), "5V_SW")
text((p[0] - 2.9, p[1]), "gain\n3 dB", halign="right", valign="center")
p = a(amp, "SD")
add(elm.NoConnect().at(p))
text((p[0] - 0.5, p[1] - 0.1), "open (1 MΩ to VIN\non the board)", halign="right")
for k, net in (("OUTP", "SPK+"), ("OUTM", "SPK−")):
    wire_tag(a(amp, k), net, side="right")
rail(a(amp, "VIN"), "5V_SW"); gnd(a(amp, "GND"))
bam = amp.get_bbox(transform=True)
decoupling((bam.xmax + 4.6, -27.4), "5V_SW", ["100µF", "10µF", "100nF"], "at VIN")

ls = module("U2 74AHCT1G125", (X0 + 3.2, -46.0), w=3.6, left=["A", ("OE̅", "OE")], right=["Y"], top=["VCC"], bottom=["GND"], anchor="A")
wire_tag(a(ls, "A"), "LED_DATA")
p = a(ls, "OE"); line(p, (p[0] - 0.8, p[1])); gnd((p[0] - 0.8, p[1]))
rail(a(ls, "VCC"), "5V_SW"); gnd(a(ls, "GND"))
py = a(ls, "Y")
res(py, "right", "330Ω", length=4.6)
led = module("WS2812B (dial lamp)", (py[0] + 4.6, py[1]), w=3.6, left=["DIN"], right=["DOUT"], top=["VDD"], bottom=["GND"], anchor="DIN")
add(elm.NoConnect().at(a(led, "DOUT")))
rail(a(led, "VDD"), "5V_SW"); gnd(a(led, "GND"))
bl, bls = led.get_bbox(transform=True), ls.get_bbox(transform=True)
decoupling((bl.xmax + 1.6, -45.4), "5V_SW", ["10µF", "100nF"], "at the LED")
decoupling((bls.xmin - 3.2, -41.6), "5V_SW", ["100nF"], None)
text((bls.xmin - 3.7, -42.4), "at U2", valign="center", halign="right")
text((py[0] + 0.3, py[1] - 1.0), "330 Ω next\nto the LED")

# ------------------------------------------------------------------ body and handset
X1 = 66.0
section((X1 - 2.6, -10.6), "DISPLAY, HOOK SWITCH, CORD")
oled = module("OLED SSD1306 128×64 (dial centre)", (X1 + 1.4, -15.8), w=3.6, left=["SCL", "SDA"], top=["VCC"], bottom=["GND"], anchor="SCL")
for k in ("SCL", "SDA"):
    wire_tag(a(oled, k), k)
rail(a(oled, "VCC"), "3V3"); gnd(a(oled, "GND"))

sw2 = add(elm.SwitchSpdt2().right().scale(2.0).at((X1 + 12.0, -18.0)))
pb, pc, pa = a(sw2, "b"), a(sw2, "c"), a(sw2, "a")
line(pa, (pa[0] - 0.8, pa[1])); gnd((pa[0] - 0.8, pa[1]))
wire_tag(pb, "HOOK", side="right", length=1.2)
add(elm.NoConnect().at(pc))
text((pb[0] - 0.2, pb[1] + 0.35), "NC", valign="bottom", halign="right")
text((pc[0] - 0.2, pc[1] - 0.35), "NO", valign="top", halign="right")
text((pa[0] - 0.2, pa[1] + 0.35), "COM", valign="bottom", halign="right")
text((X1 + 9.4, -14.0), "SW2 hook switch (cradle)", size=FS + 1, color="black", valign="bottom")
text((X1 + 9.4, -20.4), "Endstop board, its LED removed.\nDrawn with the handset lifted.\n"
                        "On the cradle: lever pressed, NC open,\nHOOK high (sleep). Lifted: NC closed,\nHOOK low (wake).")

cord = [("1 wh/or", "1", "BCLK"), ("2 or", "2", "GND"), ("3 wh/gn", "3", "MIC_SD"), ("4 bl", "4", "SPK+"),
        ("5 wh/bl", "5", "SPK−"), ("6 gn", "6", "GND"), ("7 wh/br", "7", "WS"), ("8 br", "8", "3V3_SW")]
j1 = module("J1 cord connector (protoboard)", (X1 + 1.4, -30.0), w=3.6, sp=1.6,
            left=[(nm, "L" + k) for nm, k, _ in cord], right=[(k, "R" + k) for _, k, _ in cord], anchor="L1")
for nm, k, net in cord:
    p = a(j1, "L" + k)
    if net == "GND":
        line(p, (p[0] - 0.7, p[1])); gnd((p[0] - 0.7, p[1]))
    else:
        wire_tag(p, net)
for _, k, _ in cord:
    p = a(j1, "R" + k)
    line(p, (p[0] + 1.2, p[1]))
bj = j1.get_bbox(transform=True)
text((bj.xmax + 1.5, (bj.ymin + bj.ymax) / 2), "cord to\nthe handset\n(pairs 1+2, 3+6,\n4+5, 7+8)", valign="center")

tv = module("U3 SRV05-4 ESD (at J1)", (X1 + 1.4, -46.0), w=3.6, sp=1.6,
            left=[("I/O1", "IO1"), ("I/O2", "IO2"), ("I/O3", "IO3"), ("I/O4", "IO4")], top=["VP"], bottom=["GND"], anchor="IO1")
for k, net in (("IO1", "BCLK"), ("IO2", "WS"), ("IO3", "MIC_SD"), ("IO4", "3V3_SW")):
    wire_tag(a(tv, k), net)
rail(a(tv, "VP"), "3V3_SW"); gnd(a(tv, "GND"))

# handset
XH = X1 + 20.0
section((XH - 2.6, -26.4), "IN THE HANDSET")
mic = module("", (XH + 3.6, -31.0), w=3.6, sp=1.6, left=["SCK", "WS", "SD", ("L/R", "LR")],
             top=["VDD"], bottom=["GND"], anchor="SCK")
bm = mic.get_bbox(transform=True)
text(((bm.xmin + bm.xmax) / 2, bm.ymin - 1.6), "INMP441 mic (Ø14.25)", size=FS + 1, color="black", halign="center")
pv = a(mic, "VDD")
nd = (pv[0], pv[1] + 0.7)
line(pv, nd); dot(nd)
add(elm.Inductor2(loops=2).up().at(nd).length(2.0))
text((nd[0] + 0.6, nd[1] + 1.0), "FB1 ferrite", valign="center")
wire_tag((nd[0], nd[1] + 2.0), "cord 8", length=0.01)
line(nd, (bm.xmax + 1.4, nd[1]))
for i, v in enumerate(("10µF", "100nF")):
    xi = bm.xmax + 1.4 + 2.0 * i
    if i == 0:
        dot((xi, nd[1])); line((xi, nd[1]), (xi + 2.0, nd[1]))
    cap((xi, nd[1]), v, length=1.6); gnd((xi, nd[1] - 1.6))
text((bm.xmax + 1.2, nd[1] - 2.5), "at the mic")
for k, pin in (("SCK", "1"), ("WS", "7"), ("SD", "3")):
    wire_tag(a(mic, k), "cord " + pin, length=1.2)
p = a(mic, "LR"); line(p, (p[0] - 0.8, p[1])); gnd((p[0] - 0.8, p[1]))
gnd(a(mic, "GND"))
spk = add(elm.Speaker().right().scale(1.5).at((XH + 3.0, -44.0)))
text((XH + 5.6, -44.4), "LS1 Ø50 speaker\n(4–8 Ω)", valign="center")
i1p, i2p = spk.absanchors["in1"], spk.absanchors["in2"]
line(i1p, (i1p[0] - 0.8, i1p[1])); line((i1p[0] - 0.8, i1p[1]), (i1p[0] - 0.8, i1p[1] + 0.8)); wire_tag((i1p[0] - 0.8, i1p[1] + 0.8), "cord 4", length=0.6)
line(i2p, (i2p[0] - 0.8, i2p[1])); line((i2p[0] - 0.8, i2p[1]), (i2p[0] - 0.8, i2p[1] - 0.8)); wire_tag((i2p[0] - 0.8, i2p[1] - 0.8), "cord 5", length=0.6)
text((XH - 2.6, -48.6), "cord n = wire n of J1;\ncord 2 and 6 = GND")

d.save(str(OUT / "schematic.svg"))
d.save(str(OUT / "schematic.png"), dpi=90)
print("wrote", OUT / "schematic.svg", OUT / "schematic.png")
