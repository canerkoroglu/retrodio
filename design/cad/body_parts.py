"""Phone body rework and the parts that go into it: dial-centre OLED insert, hook-switch housing,
base plate with the electronics mounts, and the openings in the back.

Run from the repository root:
  uv run --no-project --python 3.12 --with cadquery --with trimesh --with manifold3d \
      --with shapely --with mapbox_earcut --with rtree --with networkx --with scipy -- python design/cad/body_parts.py

Inputs:  design/telefon.stl (original body, not modified)
Outputs: design/revize/telefon.stl          reworked body
         design/revize/oled-cerceve.stl     dial-centre bezel (print face down)
         design/revize/oled-arka-kapak.stl  back clamp plate (print as is)
         design/revize/switch-yuva.stl      hook-switch housing (print as is)
         design/revize/switch-kapak.stl     housing lid with the lever slot (print top face down)
         design/revize/taban.stl            base plate with the SD port panel (print bottom face down)
         design/revize/montaj/*.stl         parts in place (body frame), for checks and renders

Body frame (telefon.stl): X across, Y front (0) to back (137.5), Z up. Bottom open.

Underside: the toothed ring and the post under the dial and the old slide-in rails are removed. The
open slot at the bottom of the back wall is closed with a mirror image of the front wall's bottom strip,
so all four sides end in the same 2.75 mm lip. Four corner bosses with M3 heat-set inserts hang from
the walls; their undersides are flush with the lip top.

Base plate: drops into the lip opening from below, flush with the bottom, 4 x M3x8 countersunk screws.
It carries the electronics (protoboard and SD module standoffs, a seat for the battery holder) and the SD port
panel: a piece of the back wall that fills a notch in the body when the plate is in. The SD module's
card edge sits in a pocket in that panel, so the card slot is always aligned and the card ends up
close to the outer face. A module fixed to the plate could not reach the wall otherwise: the plate
goes in from below through the lip opening.

Back wall: rectangular opening for the slide switch (the body passes through from outside, the flange
stays on the back face, 2 x M2 screws into bosses). The original round hole (8.2 mm) stays.

OLED (0.96" SSD1306 128x64, board GM009605 v4.2, 24.7 x 27 x 1.2):
  The module cannot pass the dial's 13.7 mm centre hole, so the body gets a 25.5 x 27.6 opening
  in the dial panel. The bezel fills the 45 mm recess flush with the dial and shows the active
  area through a bevelled window; two legs pass through the panel. The module goes in from
  behind, then the back plate clamps it and the panel: 2 x M2x6 screws into the legs.
  Header pins at the top (up the slope): the firmware draws upright that way (0xA1 / 0xC8).

Hook switch (MakerBot-style endstop board, 40 x 16.25 x 1.6, KW12 lever):
  The lever swings in the plane of the board, so the board stands on edge across the cradle,
  between the ears, lever up. The handset handle presses the lever tip ~2.9 mm down.
  The board sits on two pegs in the housing's back wall (its two M3 holes); the lid holds it
  there. The lower part of the board and the cable pass through an opening in the cradle
  platform. The housing is fixed from below: 2 x M3x8 into heat-set inserts.
"""
import math
import os

import cadquery as cq
import numpy as np
import trimesh
from shapely.geometry import Point, Polygon
from shapely.geometry import box as sbox
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
DESIGN = os.path.normpath(os.path.join(HERE, ".."))
OUT = os.path.join(DESIGN, "revize")

# ---------------------------------------------------------------- dial (measured on telefon.stl)
DIAL_TILT = -29.998                  # deg about X: body frame -> dial frame (dial normal -> +Z)
DIAL_C = (69.07, 65.50)              # dial centre in the dial frame
PANEL_TOP, PANEL_BOT, DISC_TOP = 20.38, 17.63, 23.13
# below in the dial-local frame: origin at the dial centre on the panel top, +Y up the slope
SKIN = 1.0                           # bezel thickness over the glass
DEPTH = DISC_TOP - PANEL_TOP         # 2.75: bezel height, flush with the dial
PANEL_T = PANEL_TOP - PANEL_BOT      # 2.75
POCKET = (25.5, 27.6)                # module pocket and panel opening (board 24.7 x 27, glass ~24.8)
ACTIVE_C = (0.0, 1.55)               # active area centre on the module (header side +Y)
WINDOW = (23.2, 12.3)                # active area 21.74 x 10.86 + margin, at the skin's underside
BEVEL = 1.0                          # window grows by this per side at the top face
LEG_X, LEG_D, LEG_HOLE = 17.0, 5.0, 1.7   # legs through the panel, pilot for M2 self-tapping
GLASS_STACK = 1.7                    # glass + tape in front of the board
BOARD_T = 1.2
PLATE_T = 2.4
PLATE = (43.0, 35.0, 5.0)            # back plate outline w, h, corner radius
CABLE_WIN = (14.0, (9.0, 15.5))      # back plate opening for the header and plugs: width, y range
PAD = ((8.7, 12.4), (9.9, 13.3))     # corner pads under the board: |x| range, |y| range

# ---------------------------------------------------------------- cradle (body frame)
PLAT_TOP = 72.66                     # platform between the cradle ears (2.75 thick)
NOTCH_FLOOR = 86.6                   # handset handle bottom when hung up
SW_L, SW_H, PCB_T = 40.0, 16.25, 1.6
SW_X0 = 48.75                        # board left edge (connector end); centred between the ears
SW_ZTOP = 83.8                       # board top edge; lever tip (free ~5.6 above) pressed ~2.9 mm
SW_YB = 116.0                        # PCB back face; components towards -Y, lever plane ~ Y 111.5
PEG_X = (17.6, 36.5)                 # board holes from the left edge, 2.8 below the top edge
PEG_D, PEG_L = 2.5, 1.3
WALL = 1.8
IN_X = (40.5, 90.75)                 # housing interior: plug + cable room on the left
IN_Y = (106.6, SW_YB)                # room to swing the board onto the pegs
IN_ZTOP = 84.3                       # lid underside
LID_T = 1.2
OUT_Y = (97.7, 125.3)                # housing footprint, centred under the handle (Y 111.5)
BOSSES = ((44.0, 102.0), (88.5, 121.0))  # M3 heat-set inserts, screws from under the platform
INSERT_D, INSERT_L, BOSS_D = 4.2, 6.5, 8.0
SLOT = ((68.5, 87.6), (108.0, 114.2))    # lever slot in the lid

# ---------------------------------------------------------------- underside and back (body frame)
SIZE = 137.5                         # outer footprint, square
WALL_IN = 2.75                       # inner wall faces at 2.75 and SIZE - 2.75
LIP_Z = 2.75                         # bottom lip height = base plate thickness (plate flush with the bottom)
BAND = (6.0, 6.5)                    # front wall strip (depth, height), mirrored to close the old back slot
RAIL_X, RAIL_Z = 5.6, (5.6, 8.7)     # old slide-in rails along the side walls: removed
RING_R, RING_Z = (35.2, 41.8), -12.4  # dial-local: toothed ring under the dial panel, removed
POST_C, POST_D, POST_Z = (42.0, 39.2), 16.0, -28.5   # dial-local: post under the dial panel, removed
CORNER, CORNER_R, CORNER_TOP = 9.0, 4.5, 10.25  # plate screw bosses: centre from the outer faces, round, top z
PLATE_GAP = 0.2                      # plate edge to the lip
RIM_W, RIM_H, RIM_IN = 1.6, 3.0, 0.3  # stiffening rim on the plate
CSK_D, SCREW3 = 6.3, 3.4             # M3 countersunk (DIN 7991) seat and clearance
FEET = ((20.0, 22.0), (117.5, 22.0), (20.0, 110.0), (117.5, 110.0))
FOOT_D, FOOT_T = 10.5, 1.0           # recesses for stick-on bumpers
STAND_D, PILOT_M2 = 5.5, 1.7         # standoffs, pilot holes for M2 self-tapping screws

# microSD SPI module, 24.22 x 41.8, card edge at the back wall (seen from above: socket edge up)
SD_W, SD_L, SD_T = 24.22, 41.8, 1.6
SD_X0 = 20.0                         # board left edge
SD_HOLE = (1.86, 1.8, 20.5)          # hole inset from the side and the header edge, hole pitch across
SD_CARD_X = 12.25                    # card centre from the board's left edge
SD_SOCKET = (4.5, 19.9, 1.57, 1.9)   # socket x range from the left edge, inset from the card edge, height
SD_STAND = 4.0                       # board bottom above the plate
PORT_X, PORT_TOP, PORT_GAP = (16.5, 48.0), 13.5, 0.2  # piece of the back wall that belongs to the plate
POCKET_D = 1.55                      # board edge sits in this pocket in the port panel (1.2 mm skin left)
CARD_SLOT = (14.0, 2.3, 0.6)         # width, height, outside chamfer

# slide switch through the back wall (body 10.6 x 5.66 without the flange ears)
SLIDE = (10.6, 5.66)
SLIDE_C = (100.0, 14.6)              # x, z of the centre on the back face (same height as the round hole)
SLIDE_FIT = 0.3
SLIDE_PITCH = 15.0                   # flange screw holes: ASSUMED, measure the switch
SLIDE_BOSS = (5.0, 3.0)              # inner bosses behind the screw holes: diameter, length

# electronics on the plate
PROTO = (52.0, 72.0, 70.0, 50.0)     # protoboard x0, y0, width, depth (4.5 mm in front of the switch lugs)
PROTO_HOLE = 2.0                     # hole centres from the board edges
PROTO_STAND = 5.0
BATT = (62.5, 60.0, 16.0)            # 4 x AA flat holder: across the cells, along the cells, height (height ASSUMED)
BATT_C = (SIZE / 2, 38.0)            # holder centre on the plate, at the front under the dial
BATT_RISER = (2.5, 3.0)              # the holder sits on a ring this high and wide: room for the screw tips
BATT_SCREW = (46.0, 2.5, 8.0)        # holder floor holes (across the cells, mid-length): pitch, pilot, boss Ø
DCDC = (17.3, 37.0)                  # DC-DC module, pads at both short ends
DCDC_C = (23.8, 38.0)                # left of the batteries, long side along Y
DCDC_GUIDE = (0.3, 1.2, 5.0, 4.0)    # clearance, corner guide thickness, leg, height

# status LED (WS2812B on a Ø10 round board) under a lens in the dial panel, lower right of the dial
LAMP_C = (45.0, -38.0)               # dial-local, 17 mm outside the dial disc
LAMP_HOLE, LENS = 8.1, (8.0, 11.0, 1.5)  # panel hole; lens plug Ø, cap Ø, cap height
LED_PCB, LED_H = (10.0, 1.6), 1.6    # board Ø and thickness, LED height above the board
LED_CUP = (10.5, 14.0)               # cup under the panel: bore, outer Ø

def mesh(wp, tol=0.02, ang=0.1):
    v, f = wp.val().tessellate(tol, ang)
    m = trimesh.Trimesh([(p.x, p.y, p.z) for p in v], f, process=True)
    assert m.is_volume, "tessellation is not a closed volume"
    return m


def load(path):
    m = trimesh.load(path)
    m.merge_vertices()
    m.update_faces(m.nondegenerate_faces())
    m.update_faces(m.unique_faces())
    m.remove_unreferenced_vertices()
    assert m.is_volume, path
    return m


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane().box(x1 - x0, y1 - y0, z1 - z0).translate(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def bx(x0, x1, y0, y1, z0, z1):
    return trimesh.creation.box(bounds=[[x0, y0, z0], [x1, y1, z1]])


def U(*m):
    return trimesh.boolean.union(list(m), engine="manifold")


def D(a, *m):
    return trimesh.boolean.difference([a, *m], engine="manifold")


def I(*m):
    return trimesh.boolean.intersection(list(m), engine="manifold")


def prism(poly, z0, z1):
    return trimesh.creation.extrude_polygon(poly, z1 - z0).apply_translation((0, 0, z0))


def y_cyl(x, z, d, y0, y1):
    """Cylinder along Y from y0 to y1 (y0 > y1: the XZ workplane normal is -Y)."""
    return mesh(cq.Workplane("XZ", origin=(0, y0, 0)).center(x, z).circle(d / 2).extrude(y0 - y1))


def z_cyl(x, y, d, z0, z1):
    return mesh(cq.Workplane().workplane(offset=z0).center(x, y).circle(d / 2).extrude(z1 - z0))


def dial_to_body():
    """dial-local (origin on the panel top at the dial centre) -> body frame"""
    T = np.eye(4)
    T[:3, 3] = (DIAL_C[0], DIAL_C[1], PANEL_TOP)
    R = trimesh.transformations.rotation_matrix(math.radians(DIAL_TILT), (1, 0, 0))
    return np.linalg.inv(R) @ T


# ---------------------------------------------------------------- OLED
def recess_outline(body):
    """The dial's centre recess as a polygon in the dial-local frame."""
    R = trimesh.transformations.rotation_matrix(math.radians(DIAL_TILT), (1, 0, 0))
    d = body.copy().apply_transform(R)
    s = d.section(plane_origin=(0, 0, PANEL_TOP + DEPTH / 2), plane_normal=(0, 0, 1))
    for loop in s.discrete:
        p = loop[:, :2] - DIAL_C
        if np.hypot(*p.T).max() < 30:
            return Polygon(p).buffer(0)
    raise RuntimeError("centre recess not found")


def oled_parts(body):
    outline = recess_outline(body).buffer(-0.2, join_style=2).simplify(0.05)
    pts = list(outline.exterior.coords)[:-1]
    bezel = cq.Workplane().polyline(pts).close().extrude(DEPTH)
    try:
        bezel = bezel.faces(">Z").edges().chamfer(0.4)
    except Exception as e:  # cosmetic only
        print("bezel edge chamfer skipped:", e)
    under = DEPTH - SKIN
    bezel = bezel.cut(box(-POCKET[0] / 2, POCKET[0] / 2, -POCKET[1] / 2, POCKET[1] / 2, -1, under))
    wx, wy = WINDOW
    window = (cq.Workplane().workplane(offset=under - 0.01).center(*ACTIVE_C).rect(wx, wy)
              .workplane(offset=SKIN + 0.02).rect(wx + 2 * BEVEL + 0.04, wy + 2 * BEVEL + 0.04).loft())
    bezel = bezel.cut(window)
    for sx in (-1, 1):
        leg = cq.Workplane().center(sx * LEG_X, 0).circle(LEG_D / 2).extrude(-(PANEL_T - 0.1))
        bezel = bezel.union(leg).cut(
            cq.Workplane().workplane(offset=-PANEL_T).center(sx * LEG_X, 0).circle(LEG_HOLE / 2).extrude(PANEL_T + DEPTH - 0.8))

    board_back = under - GLASS_STACK - BOARD_T
    z0 = -PANEL_T - PLATE_T
    w, h, r = PLATE
    plate = cq.Workplane().workplane(offset=z0).rect(w, h).extrude(PLATE_T).edges("|Z").fillet(r)
    cw, (cy0, cy1) = CABLE_WIN
    plate = plate.cut(box(-cw / 2, cw / 2, cy0, cy1, z0 - 1, 0))
    (px0, px1), (py0, py1) = PAD
    for sx in (-1, 1):
        for sy in (-1, 1):
            xs, ys = sorted((sx * px0, sx * px1)), sorted((sy * py0, sy * py1))
            plate = plate.union(box(*xs, *ys, -PANEL_T - 0.01, board_back))
        hole = cq.Workplane().workplane(offset=z0 - 1).center(sx * LEG_X, 0)
        plate = plate.cut(hole.circle(2.4 / 2).extrude(PLATE_T + 2))
        plate = plate.cut(cq.Workplane().workplane(offset=z0 - 1).center(sx * LEG_X, 0).circle(4.2 / 2).extrude(1 + 1.2))

    cut = box(-POCKET[0] / 2, POCKET[0] / 2, -POCKET[1] / 2, POCKET[1] / 2, -PANEL_T - 1, 0.5)
    for sx in (-1, 1):
        cut = cut.union(cq.Workplane().workplane(offset=-PANEL_T - 1).center(sx * LEG_X, 0)
                        .circle((LEG_D + 0.4) / 2).extrude(PANEL_T + 1.5))
    T = dial_to_body()
    return {k: mesh(v).apply_transform(T) for k, v in (("bezel", bezel), ("plate", plate), ("cut", cut))}


# ---------------------------------------------------------------- hook switch
def switch_parts():
    x0, x1 = IN_X[0] - WALL, IN_X[1] + WALL
    y0, y1 = OUT_Y
    # outer shell open at the bottom, plus the two walls of the board well
    housing = box(x0, x1, y0, y1, PLAT_TOP, IN_ZTOP).edges("|Z").fillet(2.0)
    housing = housing.cut(box(x0 + WALL, x1 - WALL, y0 + WALL, y1 - WALL, PLAT_TOP - 1, IN_ZTOP + 1))
    housing = housing.union(box(x0, x1, IN_Y[0] - WALL, IN_Y[0], PLAT_TOP, IN_ZTOP))
    housing = housing.union(box(x0, x1, IN_Y[1], IN_Y[1] + WALL, PLAT_TOP, IN_ZTOP))
    for bx, by in BOSSES:  # full-height columns, hidden under the lid
        housing = housing.union(cq.Workplane().workplane(offset=PLAT_TOP).center(bx, by).circle(BOSS_D / 2).extrude(IN_ZTOP - PLAT_TOP))
        housing = housing.cut(cq.Workplane().workplane(offset=PLAT_TOP - 1).center(bx, by).circle(INSERT_D / 2).extrude(INSERT_L + 1))
    housing = housing.cut(box(*IN_X, *IN_Y, PLAT_TOP - 1, IN_ZTOP + 1))
    zp = SW_ZTOP - 2.8
    for px in PEG_X:
        peg = cq.Workplane("XZ", origin=(0, SW_YB + 0.01, 0)).center(SW_X0 + px, zp).circle(PEG_D / 2).extrude(PEG_L)
        housing = housing.union(peg)  # XZ normal is -Y: the peg grows from the back wall towards the board

    lid = box(x0, x1, y0, y1, IN_ZTOP, IN_ZTOP + LID_T).edges("|Z").fillet(2.0)
    try:
        lid = lid.faces(">Z").edges().fillet(0.6)
    except Exception as e:
        print("lid edge fillet skipped:", e)
    c = 0.1  # lip clearance
    lip_z = (IN_ZTOP - 1.2, IN_ZTOP + 0.01)
    lid = lid.union(box(IN_X[0] + c, IN_X[1] - c, IN_Y[0] + c, IN_Y[0] + c + 1.2, *lip_z))   # front
    lid = lid.union(box(IN_X[0] + c, IN_X[0] + c + 1.2, IN_Y[0] + c, SW_YB - PCB_T - 2.0, *lip_z))  # left
    lid = lid.union(box(IN_X[1] - c - 1.2, IN_X[1] - c, IN_Y[0] + c, SW_YB - PCB_T - 1.6, *lip_z))  # right
    tab_y = (SW_YB - PCB_T - 1.6, SW_YB - PCB_T - 0.1)
    lid = lid.union(box(61.0, 68.0, *tab_y, SW_ZTOP - 5.3, IN_ZTOP + 0.01))          # holds the board on the pegs
    lid = lid.union(box(SW_X0 + SW_L - 0.7, IN_X[1] - c, *tab_y, SW_ZTOP - 5.3, IN_ZTOP + 0.01))
    (sx0, sx1), (sy0, sy1) = SLOT
    w = sy1 - sy0
    lid = lid.cut(cq.Workplane().workplane(offset=IN_ZTOP - 2).center((sx0 + sx1) / 2, (sy0 + sy1) / 2)
                  .slot2D(sx1 - sx0, w).extrude(LID_T + 4))

    cut = box(*IN_X, *IN_Y, PLAT_TOP - 5, PLAT_TOP + 0.5)
    for bx, by in BOSSES:
        cut = cut.union(cq.Workplane().workplane(offset=PLAT_TOP - 5).center(bx, by).circle(3.4 / 2).extrude(5.5))
    return {"housing": mesh(housing), "lid": mesh(lid), "cut": mesh(cut)}


# ---------------------------------------------------------------- underside, back panel, base plate
def corner_bosses():
    """Plate screw bosses in the four inner corners, hanging from the walls (print: support from the bed)."""
    a, c, r = WALL_IN - 0.05, CORNER, CORNER_R
    foot = unary_union([sbox(a, a, c + r, c), sbox(a, a, c, c + r), Point(c, c).buffer(r, 64)])
    # over the bottom lip the boss reaches 0.15 lower, so its underside never lies in the lip's top face
    strip = foot.intersection(unary_union([sbox(a, a, 4.3, SIZE), sbox(a, a, SIZE, 4.3)]))
    out = []
    for fx in (False, True):
        for fy in (False, True):
            M = np.eye(4)
            if fx:
                M[0, 0], M[0, 3] = -1, SIZE
            if fy:
                M[1, 1], M[1, 3] = -1, SIZE
            m = U(prism(foot, LIP_Z, CORNER_TOP), prism(strip, LIP_Z - 0.15, CORNER_TOP)).apply_transform(M)
            if m.volume < 0:
                m.invert()
            hole = z_cyl(c, c, INSERT_D, LIP_Z - 1, LIP_Z + INSERT_L).apply_transform(M)
            out.append((m, hole))
    return out


def corner_points():
    return [(x, y) for x in (CORNER, SIZE - CORNER) for y in (CORNER, SIZE - CORNER)]


def underside(body):
    """Clean the underside, close the back, add the plate bosses and the back openings.

    Returns the reworked body (before the OLED and hook-switch cuts) and the base plate."""
    # 1. close the old slide-in slot at the back with a mirror image of the front wall's bottom strip
    band = I(body, bx(-1, SIZE + 1, -1, BAND[0], -1, BAND[1]))
    M = np.eye(4)
    M[1, 1], M[1, 3] = -1, SIZE
    band.apply_transform(M)
    if band.volume < 0:
        band.invert()
    body = U(body, band)

    # 2. remove the side rails, the toothed ring and the post under the dial
    T = dial_to_body()
    ring = mesh(cq.Workplane().workplane(offset=RING_Z).circle(RING_R[1]).circle(RING_R[0])
                .extrude(-PANEL_T - RING_Z)).apply_transform(T)
    post = mesh(cq.Workplane().workplane(offset=POST_Z).center(*POST_C).circle(POST_D / 2)
                .extrude(-PANEL_T - POST_Z)).apply_transform(T)
    lo, hi = WALL_IN - 0.05, SIZE - WALL_IN + 0.05
    rails = [bx(lo, RAIL_X, lo, hi, *RAIL_Z), bx(SIZE - RAIL_X, hi, lo, hi, *RAIL_Z)]
    print("removed (mm3): ring", round(I(body, ring).volume), "post", round(I(body, post).volume),
          "rails", round(sum(I(body, r).volume for r in rails)))
    body = D(body, ring, post, *rails)

    # 3. the plate fits the lip opening, measured on the body itself
    sec = body.section(plane_origin=(0, 0, LIP_Z / 2), plane_normal=(0, 0, 1))
    lip = min((Polygon(l[:, :2]) for l in sec.discrete if Polygon(l[:, :2]).area > 5000), key=lambda p: p.area)
    outline = lip.buffer(-PLATE_GAP, join_style=2)
    x0, y0, x1, y1 = outline.bounds
    print("lip opening", np.round(lip.bounds, 2), "plate", np.round(outline.bounds, 2))

    # 4. the port panel: a piece of the back wall with the SD card slot, carried by the plate
    port = I(body, bx(*PORT_X, SIZE - 6.5, SIZE + 1, -1, PORT_TOP))
    g = PORT_GAP
    notch = bx(PORT_X[0] - g, PORT_X[1] + g, SIZE - 6.5, SIZE + 1, -1, PORT_TOP + g)

    # 5. plate screw bosses, the slide switch opening with two screw bosses behind it
    bosses = corner_bosses()
    sx, sz = SLIDE_C
    yin = SIZE - WALL_IN
    sw_boss = [y_cyl(sx + k * SLIDE_PITCH / 2, sz, SLIDE_BOSS[0], yin + 0.05, yin - SLIDE_BOSS[1]) for k in (-1, 1)]
    w, h = SLIDE[0] + SLIDE_FIT, SLIDE[1] + SLIDE_FIT
    sw_cut = [bx(sx - w / 2, sx + w / 2, yin - 10, SIZE + 1, sz - h / 2, sz + h / 2)]
    sw_cut += [y_cyl(sx + k * SLIDE_PITCH / 2, sz, PILOT_M2, SIZE + 1, yin - SLIDE_BOSS[1] - 1) for k in (-1, 1)]
    body = U(body, *[m for m, _ in bosses], *sw_boss)
    body = D(body, notch, *[hole for _, hole in bosses], *sw_cut)

    # 6. base plate
    shape = unary_union([outline, sbox(PORT_X[0], y1 - 1, PORT_X[1], lip.bounds[3] + 0.02)])
    plate = prism(shape, 0, LIP_Z)
    e = CORNER + CORNER_R + 0.4
    r0, r1 = RIM_IN, RIM_IN + RIM_W
    zr = (LIP_Z - 0.5, LIP_Z + RIM_H)
    adds = [bx(e, SIZE - e, y0 + r0, y0 + r1, *zr), bx(e, SIZE - e, y1 - r1, y1 - r0, *zr),
            bx(x0 + r0, x0 + r1, e, SIZE - e, *zr), bx(x1 - r1, x1 - r0, e, SIZE - e, *zr)]
    sd_y1 = yin + POCKET_D - 0.2                     # board's card edge, 0.2 short of the pocket bottom
    sd_holes = [(SD_X0 + SD_HOLE[0] + k * SD_HOLE[2], sd_y1 - SD_L + SD_HOLE[1]) for k in (0, 1)]
    px, py, pw, pd = PROTO
    proto_holes = [(px + PROTO_HOLE + i * (pw - 2 * PROTO_HOLE), py + PROTO_HOLE + j * (pd - 2 * PROTO_HOLE))
                   for i in (0, 1) for j in (0, 1)]
    stands = [(x, y, SD_STAND) for x, y in sd_holes] + [(x, y, PROTO_STAND) for x, y in proto_holes]
    adds += [z_cyl(x, y, STAND_D, LIP_Z - 0.5, LIP_Z + hgt) for x, y, hgt in stands]
    # battery holder: a riser ring under its edge and two screw bosses under its floor holes
    bw, bl = BATT[0] / 2, BATT[1] / 2
    rh, rw = BATT_RISER
    bxc, byc = BATT_C
    ring = sbox(bxc - bw, byc - bl, bxc + bw, byc + bl).difference(sbox(bxc - bw + rw, byc - bl + rw, bxc + bw - rw, byc + bl - rw))
    adds.append(prism(ring, LIP_Z - 0.5, LIP_Z + rh))
    batt_holes = [(bxc + k * BATT_SCREW[0] / 2, byc) for k in (-1, 1)]
    adds += [z_cyl(x, y, BATT_SCREW[2], LIP_Z - 0.5, LIP_Z + rh) for x, y in batt_holes]
    # DC-DC module: four L-shaped corner guides, the short ends stay open for the wires
    c, t, leg, gh = DCDC_GUIDE
    hw, hl = DCDC[0] / 2 + c, DCDC[1] / 2 + c
    for kx in (-1, 1):
        for ky in (-1, 1):
            cx, cy = DCDC_C[0] + kx * hw, DCDC_C[1] + ky * hl
            adds.append(bx(*sorted((cx + kx * t, cx - kx * leg)), *sorted((cy, cy + ky * t)), LIP_Z - 0.5, LIP_Z + gh))
            adds.append(bx(*sorted((cx, cx + kx * t)), *sorted((cy + ky * t, cy - ky * leg)), LIP_Z - 0.5, LIP_Z + gh))
    plate = U(plate, port, *adds)

    cuts = [z_cyl(x, y, PILOT_M2, LIP_Z - 1.0, LIP_Z + hgt + 1) for x, y, hgt in stands]
    cuts += [z_cyl(x, y, BATT_SCREW[1], 0.75, LIP_Z + rh + 1) for x, y in batt_holes]  # M3 self-tapping, tip 0.75 above the bottom
    for x, y in corner_points():
        # one CAD solid, so the cone and the bore are not tessellated separately
        r0 = CSK_D / 2 + 0.5
        cone = cq.Workplane().workplane(offset=-0.5).center(x, y).circle(r0).workplane(offset=r0 - 1.5).circle(1.5).loft()
        bore = cq.Workplane().workplane(offset=-1).center(x, y).circle(SCREW3 / 2).extrude(LIP_Z + 2)
        cuts.append(mesh(bore.union(cone)))
    cuts += [z_cyl(x, y, FOOT_D, -1, FOOT_T) for x, y in FEET]
    # SD: pocket for the board edge, card slot with an outside chamfer
    zb = LIP_Z + SD_STAND
    ztop = zb + SD_T
    cuts.append(bx(SD_X0 - 0.3, SD_X0 + SD_W + 0.3, yin - 0.75, yin + POCKET_D, zb, ztop + 2.25))
    cx = SD_X0 + SD_CARD_X
    cw, ch, cc = CARD_SLOT
    cz = ztop - 0.15 + ch / 2
    cuts.append(bx(cx - cw / 2, cx + cw / 2, yin + POCKET_D - 0.3, SIZE + 1, cz - ch / 2, cz + ch / 2))
    cuts.append(mesh(cq.Workplane("XZ", origin=(0, SIZE + 0.01, 0)).center(cx, cz)
                     .rect(cw + 2 * cc + 0.02, ch + 2 * cc + 0.02).workplane(offset=cc + 0.01).rect(cw, ch).loft()))
    plate = D(plate, *cuts)
    return body, {"plate": plate, "lip": lip, "notch": notch, "sd_y1": sd_y1}


# ---------------------------------------------------------------- status LED lamp
def lamp_parts():
    """Cup for the LED board under the dial panel, the panel hole, and the lens (print it in clear or
    white). Dial-local frame at the lamp centre: +Z out of the panel."""
    zb = -PANEL_T
    pcb_d, pcb_t = LED_PCB
    bottom = zb - LED_H - pcb_t - 0.4
    bore, outer = LED_CUP
    cup = cq.Workplane().workplane(offset=bottom).circle(outer / 2).extrude(zb + 0.25 - bottom)
    cut = (cq.Workplane().workplane(offset=bottom - 1).circle(bore / 2).extrude(zb - bottom + 1)
           .union(cq.Workplane().workplane(offset=zb - 0.5).circle(LAMP_HOLE / 2).extrude(PANEL_T + 1.5)))
    for k in (-1, 1):  # wire slots on both sides, where the board's pads are
        cut = cut.union(box(k * bore / 2 - 2.0, k * bore / 2 + 2.0, -2.0, 2.0, bottom - 1, zb - 0.6))
    plug, cap_d, cap_h = LENS
    lens = (cq.Workplane().workplane(offset=zb).circle(plug / 2).extrude(PANEL_T + 0.01)
            .union(cq.Workplane().circle(cap_d / 2).extrude(cap_h).faces(">Z").edges().chamfer(0.6)))
    led = (cq.Workplane().workplane(offset=zb - LED_H - pcb_t).circle(pcb_d / 2).extrude(pcb_t)
           .union(box(-2.5, 2.5, -2.5, 2.5, zb - LED_H, zb)))
    T = dial_to_body() @ trimesh.transformations.translation_matrix((*LAMP_C, 0))
    return {k: mesh(v).apply_transform(T) for k, v in (("cup", cup), ("cut", cut), ("lens", lens), ("led", led))}


def stand_ins(sd_y1):
    """Rough blocks for the modules, for the interference check only."""
    T = dial_to_body()
    under = DEPTH - SKIN
    g = trimesh.creation.box((24.8, 16.9, GLASS_STACK)).apply_translation((0, 0, under - GLASS_STACK / 2))
    b = trimesh.creation.box((24.7, 27.0, BOARD_T)).apply_translation((0, 0, under - GLASS_STACK - BOARD_T / 2))
    hdr = trimesh.creation.box((10.2, 2.5, 2.5)).apply_translation((0, 12.05, under - GLASS_STACK - BOARD_T - 1.25))
    oled = trimesh.util.concatenate([g, b, hdr]).apply_transform(T)
    pcb = trimesh.creation.box((SW_L, PCB_T, SW_H)).apply_translation((SW_X0 + SW_L / 2, SW_YB - PCB_T / 2, SW_ZTOP - SW_H / 2))
    sw = trimesh.creation.box((13.5, 5.8, 6.0)).apply_translation((SW_X0 + 27.4, SW_YB - PCB_T - 2.9, SW_ZTOP - 2.8))
    jst = trimesh.creation.box((7.3, 6.8, 13.4)).apply_translation((SW_X0 + 7.35, SW_YB - PCB_T - 3.4, SW_ZTOP - 7.6))
    zb = LIP_Z + SD_STAND
    zt = zb + SD_T
    s0, s1, si, sh = SD_SOCKET
    cx = SD_X0 + SD_CARD_X
    card_end = sd_y1 - si + 2.0  # push-push socket: a latched card sticks out about 2 mm (assumed)
    sd = trimesh.util.concatenate([
        bx(SD_X0, SD_X0 + SD_W, sd_y1 - SD_L, sd_y1, zb, zt),
        bx(SD_X0 + s0, SD_X0 + s1, sd_y1 - si - 14.5, sd_y1 - si, zt, zt + sh),
        bx(cx - 5.5, cx + 5.5, card_end - 15.0, card_end, zt + 0.3, zt + 1.1),
        bx(SD_X0 + 4.0, SD_X0 + 20.5, sd_y1 - SD_L - 8.0, sd_y1 - SD_L + 2.5, zt, zt + 2.5)])
    sx, sz = SLIDE_C
    w, h = SLIDE
    slide = trimesh.util.concatenate([
        bx(sx - w / 2, sx + w / 2, SIZE - 7.0, SIZE, sz - h / 2, sz + h / 2),       # body, through the wall
        bx(sx - 4.0, sx + 4.0, SIZE - 11.0, SIZE - 7.0, sz - 0.5, sz + 0.5),       # lugs
        bx(sx - 10.4, sx + 10.4, SIZE, SIZE + 0.8, sz - 3.3, sz + 3.3),            # flange, outside
        bx(sx - 1.75, sx + 1.75, SIZE + 0.8, SIZE + 6.0, sz - 1.5, sz + 1.5)])     # knob
    bw, bl = BATT[0] / 2, BATT[1] / 2
    z = LIP_Z + BATT_RISER[0]
    batt = bx(BATT_C[0] - bw, BATT_C[0] + bw, BATT_C[1] - bl, BATT_C[1] + bl, z, z + BATT[2])
    dw, dl = DCDC[0] / 2, DCDC[1] / 2
    dcdc = bx(DCDC_C[0] - dw, DCDC_C[0] + dw, DCDC_C[1] - dl, DCDC_C[1] + dl, LIP_Z, LIP_Z + 1.6 + 5.5)
    return {"oled": oled, "endstop": trimesh.util.concatenate([pcb, sw, jst]), "sd": sd, "slide": slide, "batt": batt, "dcdc": dcdc}


def overlap(a, b):
    try:
        return trimesh.boolean.intersection([a, b], engine="manifold").volume
    except Exception:
        return float("nan")


def main():
    os.makedirs(OUT, exist_ok=True)
    body = load(os.path.join(DESIGN, "telefon.stl"))
    o, s = oled_parts(body), switch_parts()
    reworked, base = underside(body)
    lamp = lamp_parts()
    new_body = D(U(reworked, lamp["cup"]), o["cut"], s["cut"], lamp["cut"])
    print("body:", body.volume.round(), "->", new_body.volume.round(), "mm3, volume", new_body.is_volume,
          "pieces", len(new_body.split(only_watertight=False)))

    parts = {"bezel": o["bezel"], "plate": o["plate"], "housing": s["housing"], "lid": s["lid"], "base": base["plate"],
             "lens": lamp["lens"]}
    print("interference with the new body (mm3, want 0):",
          {k: round(overlap(v, new_body), 3) for k, v in parts.items()})
    st = stand_ins(base["sd_y1"])
    st["led"] = lamp["led"]
    print("module stand-ins vs parts and body (mm3, want ~0):",
          {f"{a}~{b}": round(overlap(st[a], m), 3) for a in st for b, m in (*parts.items(), ("body", new_body))})

    # the plate goes in from below: everything on it must pass the lip opening or the port notch
    room = unary_union([base["lip"], Polygon(base["notch"].vertices[:, :2]).convex_hull])
    for name, m in (("plate", base["plate"]), ("sd module", st["sd"]), ("battery", st["batt"]),
                    ("dc-dc", st["dcdc"])):
        shadow = trimesh.path.polygons.projected(m, normal=(0, 0, 1))
        print(f"{name} outside the insertion path (mm2, want 0):", round(shadow.difference(room).area, 3))

    new_body.export(os.path.join(OUT, "telefon.stl"))
    asm = os.path.join(OUT, "montaj")
    os.makedirs(asm, exist_ok=True)
    names = {"bezel": "oled-cerceve", "plate": "oled-arka-kapak", "housing": "switch-yuva", "lid": "switch-kapak",
             "base": "taban", "lens": "led-lens"}
    for k, v in parts.items():
        v.export(os.path.join(asm, f"{names[k]}.stl"))  # in place, body frame

    T = np.linalg.inv(dial_to_body())
    flip = trimesh.transformations.rotation_matrix(math.pi, (1, 0, 0))
    prints = {
        "oled-cerceve": o["bezel"].copy().apply_transform(T).apply_transform(flip),
        "oled-arka-kapak": o["plate"].copy().apply_transform(T),
        "switch-yuva": s["housing"].copy(),
        "switch-kapak": s["lid"].copy().apply_transform(flip),
        "taban": base["plate"].copy(),
        # cap down on the bed
        "led-lens": lamp["lens"].copy().apply_transform(np.linalg.inv(
            dial_to_body() @ trimesh.transformations.translation_matrix((*LAMP_C, 0)))).apply_transform(flip),
    }
    for name, m in prints.items():
        m.apply_translation(-m.bounds[0])
        m.export(os.path.join(OUT, f"{name}.stl"))
    for name in ["telefon", *prints]:
        m = trimesh.load(os.path.join(OUT, f"{name}.stl"))
        print(f"{name}: reloaded volume {m.is_volume}, {np.round(m.extents, 1)} mm, {round(m.volume)} mm3")


if __name__ == "__main__":
    main()
