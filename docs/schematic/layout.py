"""Top view of the base plate: where the modules sit, a suggested protoboard placement, and the wire runs.

Run from the repository root:
  uv run --no-project --python 3.12 --with matplotlib -- python docs/schematic/layout.py

Writes docs/schematic/layout.png and layout.svg and prints the wire lengths. Positions are in the body
frame of design/cad/body_parts.py (X across, Y front 0 to back 137.5, Z up from the bottom) and are
copied from its constants: BATT, BATT_C, DCDC, DCDC_C, SD_X0, PROTO, SLIDE_C, LAMP_C, the OLED and
endstop positions. Re-check them here if those change.
"""
from math import dist
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle

OUT = Path(__file__).resolve().parent
SIZE, LIP = 137.5, (4.12, 133.38)
PLATE_TOP, STAND = 2.75, 5.0
BOARD_Z = PLATE_TOP + STAND + 1.6                 # protoboard top surface

# modules on the plate (x0, y0, x1, y1)
BATT = (37.5, 8.0, 100.0, 68.0)
DCDC = (15.15, 19.5, 32.45, 56.5)
SD = (20.0, 94.3, 44.22, 136.1)
PROTO = (52.0, 72.0, 122.0, 122.0)
# parts in the body: (x, y, z)
OLED = (69.1, 59.7, 54.5)                         # header edge of the module, in the dial
LED = (114.1, 16.1, 27.1)                         # status-LED board under the lens
HOOK = (56.1, 111.0, 76.2)                        # endstop connector, in the cradle housing
SW1 = (100.0, 137.5, 14.6)                        # slide switch, back wall
CORD = (127.5, 137.5, 14.5)                       # Ø8.2 cord hole, back wall

# suggested protoboard placement (x0, y0, x1, y1, label)
ON_BOARD = [
    (96.0, 76.5, 118.5, 94.5, "ESP32-C3\nSuper Mini\n(sockets)\nUSB-C →"),
    (76.0, 96.0, 94.0, 114.0, "MAX98357A"),
    (61.0, 81.0, 71.0, 91.0, "1000µF"),
    (73.0, 82.0, 93.0, 92.0, "Q1 Q2 U1\nrail switch"),
    (78.0, 76.0, 84.0, 80.5, "U2"),
    (101.5, 108.0, 107.5, 113.0, "U3"),
    (57.0, 76.5, 62.5, 79.5, "F1"),
    (63.5, 76.5, 69.5, 79.5, "100µF"),
]
# connectors on the protoboard: name -> (x, y, w, h, pins, label side)
CONN = {
    "BATT": (54.0, 72.5, 5.5, 3.0, 2, "below"),
    "DC-DC": (52.5, 80.0, 3.0, 10.5, 4, "left"),
    "SD": (52.5, 92.0, 3.0, 15.5, 6, "left"),
    "OLED": (62.0, 72.5, 10.5, 3.0, 4, "below"),
    "LED": (86.0, 72.5, 8.0, 3.0, 3, "below"),
    "HOOK": (56.0, 118.5, 5.5, 3.0, 2, "above"),
    "SW1": (88.0, 118.5, 5.5, 3.0, 2, "above"),
    "J1 CORD": (98.0, 118.5, 20.5, 3.0, 8, "above"),
}


def cpt(name):
    x, y, w, h, *_ = CONN[name]
    return (x + w / 2, y + h / 2, BOARD_Z)


# wires: (from connector, to point (x, y, z), waypoints in top view, colour, label, conductors)
DC_IN = ((DCDC[0] + DCDC[2]) / 2, DCDC[3] - 1.5, 9.0)
DC_OUT = ((DCDC[0] + DCDC[2]) / 2, DCDC[1] + 0.5, 9.0)
BATT_LEADS = (BATT[0] + 2.0, BATT[3] - 4.0, 12.0)
WIRES = [
    ("BATT", BATT_LEADS, [(48.0, 70.0)], "#c0392b", "battery leads", 2, "plate"),
    ("DC-DC", DC_IN, [(46.0, 84.0), (30.0, 62.0)], "#c0392b", "VIN+ / VIN−", 2, "plate"),
    ("DC-DC", DC_OUT, [(46.0, 86.5), (10.0, 64.0), (10.0, 14.0), (23.8, 14.0)], "#e67e22", "VOUT+ / VOUT− (5 V)", 2, "plate"),
    ("SD", ((SD[0] + SD[2]) / 2, SD[1] + 1.0, 8.0), [(48.0, 104.0)], "#2e86c1", "SD: VCC GND CS SCK MOSI MISO", 6, "plate"),
    ("OLED", OLED, [(67.0, 66.0)], "#2e86c1", "OLED: VCC GND SCL SDA", 4, "body"),
    ("LED", LED, [(105.0, 70.0), (114.0, 30.0)], "#2e86c1", "LED: 5V_SW GND DIN", 3, "body"),
    ("HOOK", HOOK, [], "#2e86c1", "hook: COM NC", 2, "body"),
    ("SW1", SW1, [(94.0, 130.0)], "#c0392b", "SW1 (in the battery + line)", 2, "body"),
    ("J1 CORD", CORD, [(122.0, 130.0)], "#8e44ad", "handset cord (8 wires)", 8, "body"),
]
SLACK_BODY = 150.0          # the plate must come out and lie next to the body with the wires attached
SLACK_PLATE = 20.0


def path_len(a, way, b):
    pts = [a] + [(x, y, a[2] + (b[2] - a[2]) * 0.5) for x, y in way] + [b]
    return sum(dist(p, q) for p, q in zip(pts, pts[1:]))


def main():
    fig, ax = plt.subplots(figsize=(15, 12))
    ax.set_aspect("equal")
    ax.add_patch(FancyBboxPatch((0, 0), SIZE, SIZE, boxstyle="round,pad=0,rounding_size=9", fc="#f4f4f4", ec="#888", lw=1.5))
    ax.add_patch(Rectangle((LIP[0], LIP[0]), LIP[1] - LIP[0], LIP[1] - LIP[0], fc="#dfe8f1", ec="#6c8aa8", lw=1.2))
    ax.text(SIZE / 2, -6.5, "FRONT (dial side)", ha="center", fontsize=12, weight="bold")
    ax.text(SIZE / 2, SIZE + 4.0, "BACK (SD slot, on/off switch, cord hole)", ha="center", fontsize=12, weight="bold")

    def block(r, label, fc, ec="#333", fs=10, ls="-"):
        x0, y0, x1, y1 = r
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=fc, ec=ec, lw=1.2, ls=ls))
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, label, ha="center", va="center", fontsize=fs)

    block(BATT, "BT1  4 × AA holder\n62.5 × 60, 2 × M3 screws\n(leads at one side)", "#f7e3a6")
    block(DCDC, "M1\nbuck-\nboost\n5 V\n(guides:\n17.3 × 37)", "#a9cce3")
    block(SD, "microSD\nmodule\n\ncard slot\n↓ back", "#a9cce3")
    ax.text((SD[0] + SD[2]) / 2, SD[1] + 2.5, "header", ha="center", fontsize=8)
    block(PROTO, "", "#d5f5e3", ec="#1e8449")
    ax.text((PROTO[0] + PROTO[2]) / 2, PROTO[3] + 7.4, "protoboard 70 × 50 (5 mm standoffs)", ha="center", fontsize=10, color="#1e8449")
    for x0, y0, x1, y1, lab in ON_BOARD:
        block((x0, y0, x1, y1), lab, "#ffffff", ec="#1e8449", fs=8)
    for name, (x, y, w, h, n, side) in CONN.items():
        ax.add_patch(Rectangle((x, y), w, h, fc="#1e8449", ec="#145a32"))
        off = {"below": (x + w / 2, y - 1.2, "center", "top"), "above": (x + w / 2, y + h + 0.8, "center", "bottom"),
               "left": (x - 0.8, y + h / 2, "right", "center")}[side]
        ax.text(off[0], off[1], f"{name} ({n})", ha=off[2], va=off[3], fontsize=8, color="#145a32", weight="bold")

    # parts in the body (dashed), with their height above the bottom
    for (x, y, z), lab, r in ((OLED, "OLED in the dial\n(header edge)", 3.0), (LED, "status LED\nunder the lens", 3.0),
                              (HOOK, "hook switch\n(cradle housing)", 3.0)):
        ax.add_patch(Circle((x, y), r, fc="none", ec="#7d3c98", ls="--", lw=1.5))
        ax.text(x + r + 1.0, y, f"{lab}\nz {z:.0f} mm", fontsize=9, va="center", color="#7d3c98")
    ax.add_patch(Rectangle((SW1[0] - 5.3, SIZE - 2.75), 10.6, 2.75, fc="#7d3c98"))
    ax.text(SW1[0], SIZE + 1.0, "SW1", ha="center", fontsize=9, color="#7d3c98", weight="bold")
    ax.add_patch(Circle((CORD[0], SIZE - 1.4), 4.1, fc="#7d3c98"))
    ax.text(CORD[0] - 5.5, SIZE + 1.0, "cord Ø8.2", ha="right", fontsize=9, color="#7d3c98", weight="bold")
    ax.add_patch(Rectangle((16.5, SIZE - 2.75), 31.5, 2.75, fc="#2e86c1"))
    ax.text(32.0, SIZE + 1.0, "SD port panel", ha="center", fontsize=9, color="#2e86c1", weight="bold")

    print(f"{'wire':34s} {'conductors':>10s} {'run mm':>7s} {'cut mm':>7s}")
    rows = []
    for name, dst, way, col, lab, ncond, where in WIRES:
        a = cpt(name)
        pts = [a[:2]] + way + [dst[:2]]
        xs, ys = zip(*pts)
        ax.plot(xs, ys, color=col, lw=2.2 if ncond > 3 else 1.6, alpha=0.85, solid_capstyle="round")
        ax.plot(*dst[:2], "o", color=col, ms=4)
        run = path_len(a, way, dst)
        cut = run + (SLACK_BODY if where == "body" else SLACK_PLATE)
        cut = 10 * round(cut / 10 + 0.49)
        rows.append((lab, ncond, run, cut))
        print(f"{lab:34s} {ncond:>10d} {run:>7.0f} {cut:>7.0f}")

    ax.text(0, -14, "Suggested placement, top view, body frame (mm). Dashed purple: parts mounted in the body, "
                    "wired to the protoboard with enough slack\nthat the plate can come out and lie next to the body "
                    "(battery change). Red: battery and DC-DC input, orange: 5 V, blue: signals, purple: handset cord.",
            fontsize=10, va="top")
    ax.set_xlim(-12, SIZE + 12)
    ax.set_ylim(-24, SIZE + 10)
    ax.set_xticks(range(0, 140, 20)); ax.set_yticks(range(0, 140, 20))
    ax.grid(alpha=0.15)
    ax.set_title("Base plate: modules, protoboard and wiring (4 × AA, ESP32-C3 Super Mini)", fontsize=15, weight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "layout.png", dpi=110)
    fig.savefig(OUT / "layout.svg")
    return rows


if __name__ == "__main__":
    main()
