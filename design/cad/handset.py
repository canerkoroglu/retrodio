"""Retro guestbook handset, two printable halves (ahize-sol / ahize-sag).

Run from the repository root:
  uv run --no-project --python 3.12 --with cadquery --with trimesh --with manifold3d \
      --with shapely --with mapbox_earcut --with rtree --with networkx -- python design/cad/handset.py

Frame: X along the handset, Y up (handle on top, earpiece and mouthpiece facing -Y), Z across.
The halves split at Z = 0 and print on that face (flat, nothing sticks out of it). The cavity
ceilings inside the bells are arches: use tree supports touching the build plate only; they come
out through the open split face and leave no marks on the outside.
  ahize-sol = Z <= 0: M3 heat-set inserts
  ahize-sag = Z >= 0: M3 socket head screws in counterbores
Alignment: 4 pieces of 1.75 mm filament (9 mm long) in matching holes, plus the 4 screws.
The outer edge of the seam has a small stepped chamfer on both halves: it hides elephant's foot
and turns the joint into a clean, even groove line.

The outer skin is one smooth loft through superellipse sections along a spine: earpiece bell,
bend, straight handle, bend, mouthpiece bell. The cavity is the same loft shrunk by WALL, so the
wall is even everywhere. The handle bottom is flat and straight over |X| <= 60: the part that rests
in the cradle forks (they sit 33..52 mm either side of the centre).
"""
import math
import os

import cadquery as cq
import numpy as np
import trimesh
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "revize"))

# ---------------------------------------------------------------- parameters (mm)
CUP_X = 84.0          # bell axes at X = +-CUP_X; the hung-up cups clear the body by about 3 mm
BEND_R = 22.0         # spine radius of the two bends
HANDLE_H = 24.0       # handle height (Y)
HANDLE_W = 23.0       # handle width (Z); the cradle notch is 27 mm
HANDLE_N = 3.2        # superellipse exponent of the handle section (2 = ellipse)
CUP_R = 29.5          # bell radius at its widest (Ø59): room for a Ø50 speaker at the face
FACE_Y = -46.0        # earpiece / mouthpiece face plane
WALL = 2.8            # wall thickness
FACE_WALL = 2.2       # perforated faces
RIM_FILLET = 2.5      # rounding of the face rims

CRADLE_X, CRADLE_Y, NOTCH_FLOOR = 68.75, 111.5, 86.6  # cradle notch in telefon.stl (body frame)

SPK_D, SPK_H = 50.0, 12.0  # earpiece speaker: frame Ø, total depth with the magnet (depth ASSUMED)
SPK_BACK_D = 32.0          # largest Ø behind the frame (magnet / basket), for the fit check
SPK_SEAT = 4.0             # height of the ring that grips the frame
MIC_D = 14.25              # INMP441 breakout, round PCB
CABLE_D = 5.6             # cord hole; the cord (~6 mm) is clamped between the halves
CABLE_Y = FACE_Y + 16.0

# M3 screws into heat-set inserts (sol), heads in counterbores (sag)
BOSSES = [(-32.0, 0.0), (32.0, 0.0), (-CUP_X, -24.0), (CUP_X, -24.0)]  # bell bosses above the speaker
BOSS_D = 8.0
INSERT_D, INSERT_L = 4.2, 6.5   # hole for a common M3 heat-set insert (OD 4.6-5.0)
SCREW_D, HEAD_D = 3.4, 6.6     # M3 socket head (DIN 912, head Ø5.5), driven with a 2.5 mm hex key
HEAD_BOSS_D = HEAD_D + 3.2
HEAD_SEAT = 4.0                 # screw head this far from the split face: M3x10 into the insert

# earpiece pin above the speaker (the frame fills the face), mouthpiece pin next to the face
PINS = [(-(CUP_X + 18.0), FACE_Y + 18.0), (CUP_X + 23.2, FACE_Y + 5.0), (-45.0, 7.2), (45.0, 7.2)]
PIN_BOSS_D, PIN_BOSS_H = 5.0, 6.5
PIN_HOLE_D, PIN_DEPTH = 1.9, 5.0  # 1.75 mm filament pins, 9 mm long
SEAM = ((0.2, 0.6), (0.4, 0.4), (0.6, 0.2))  # (|Z| up to, inset): 45 deg chamfer in 0.2 mm layers


# ---------------------------------------------------------------- outer skin: one loft
def superellipse(a, b, n, count=64):
    pts = []
    for k in range(count):
        t = 2 * math.pi * (k + 0.5) / count  # no point on Z = 0: the split plane cuts between knots
        c, s = math.cos(t), math.sin(t)
        pts.append((math.copysign(abs(c) ** (2 / n), c) * a, math.copysign(abs(s) ** (2 / n), s) * b))
    return pts


def section(center, tangent, a, b, n):
    """Closed spline in the plane normal to `tangent` (in XY). a: half-size in that plane's XY
    direction (left normal of the tangent, continuous along the spine), b: half-size in Z."""
    tx, ty = tangent
    ux, uy = -ty, tx
    cx, cy = center
    pts = [cq.Vector(cx + u * ux, cy + u * uy, v) for u, v in superellipse(a, b, n)]
    return cq.Wire.assembleEdges([cq.Edge.makeSpline(pts, periodic=True)])


def sections(shrink=0.0, face_y=FACE_Y):
    hh, hw = HANDLE_H / 2 - shrink, HANDLE_W / 2 - shrink
    bell = [  # (Y, a, b, n) on a bell axis, face upwards
        (face_y, CUP_R - 1.2 - shrink, CUP_R - 1.2 - shrink, 2.0),
        (FACE_Y + 3.5, CUP_R - shrink, CUP_R - shrink, 2.0),
        (FACE_Y + 9.0, CUP_R - shrink, CUP_R - shrink, 2.0),
        (FACE_Y + 15.0, CUP_R - 4.0 - shrink, CUP_R - 4.0 - shrink, 2.0),
        (FACE_Y + 20.0, 17.5 - shrink, 16.0 - shrink, 2.5),
        (-BEND_R, hh, hw, HANDLE_N),
    ]
    out = [section((-CUP_X, y), (0, 1), a, b, n) for y, a, b, n in bell]
    cx, cy = -CUP_X + BEND_R, -BEND_R
    for deg in (15, 30, 45, 60, 75):  # left bend, going up and over; dense so the spline loft cannot wave
        th = math.radians(180 - deg)
        out.append(section((cx + BEND_R * math.cos(th), cy + BEND_R * math.sin(th)),
                           (math.sin(math.radians(deg)), math.cos(math.radians(deg))), hh, hw, HANDLE_N))
    for x in np.linspace(-CUP_X + BEND_R, CUP_X - BEND_R, 9):  # straight handle
        out.append(section((float(x), 0), (1, 0), hh, hw, HANDLE_N))
    cx = CUP_X - BEND_R
    for deg in (75, 60, 45, 30, 15):  # right bend, going over and down
        th = math.radians(deg)
        out.append(section((cx + BEND_R * math.cos(th), cy + BEND_R * math.sin(th)),
                           (math.sin(th), -math.cos(th)), hh, hw, HANDLE_N))
    out += [section((CUP_X, y), (0, -1), a, b, n) for y, a, b, n in reversed(bell)]
    return out


def loft(shrink=0.0, face_y=FACE_Y):
    return cq.Workplane().add(cq.Solid.makeLoft(sections(shrink, face_y), ruled=False))


# ---------------------------------------------------------------- features
def xz(x, y, z=0.0):  # workplane parallel to the faces; extrude(-h) goes up (+Y)
    return cq.Workplane("XZ", origin=(x, y, z))


def yz(x, y, z=0.0):  # workplane facing +X
    return cq.Workplane("YZ", origin=(x, y, z))


def interior(outer):
    face_in = FACE_Y + FACE_WALL
    f = cq.Workplane()
    # earpiece (left): speaker ring with 6 crush ribs; the speaker rests on the inside of the face.
    # The ring fills the gap to the bell wall (it is cut to the skin below).
    r_in = SPK_D / 2 + 0.3
    f = f.union(xz(-CUP_X, face_in).circle(r_in + 4.0).circle(r_in).extrude(-SPK_SEAT))
    for k in range(6):
        a = 2 * math.pi * (k + 0.5) / 6  # no rib on the split plane
        f = f.union(xz(-CUP_X + r_in * math.cos(a), face_in, r_in * math.sin(a)).circle(0.65).extrude(-SPK_SEAT))
    # mouthpiece (right): seat ring for the INMP441 board, sound port side against the face
    f = f.union(xz(CUP_X, face_in).circle(MIC_D / 2 + 1.5).circle(MIC_D / 2 + 0.25).extrude(-3.2))
    # cord saddle: a plate across the bell with a hole slightly smaller than the cord
    sad_x = CUP_X + CUP_R - WALL - 8.0
    f = f.union(yz(sad_x, CABLE_Y).rect(10.0, 60.0).extrude(2.4)
                .cut(yz(sad_x - 1, CABLE_Y).circle(CABLE_D / 2 - 0.4).extrude(5)))
    # handle ribs with a wire passage
    for x in (-12.0, 12.0):
        f = f.union(yz(x - 0.8, 0).rect(40, 40).extrude(1.6).cut(yz(x - 2, -3.0).rect(10.0, 9.0).extrude(4)))
    return f.intersect(outer)


def holes():
    cut = cq.Workplane()
    pts = [(0.0, 0.0)]
    pts += [(6.5 * math.cos(2 * math.pi * k / 6), 6.5 * math.sin(2 * math.pi * k / 6)) for k in range(6)]
    pts += [(13 * math.cos(2 * math.pi * (k + .5) / 12), 13 * math.sin(2 * math.pi * (k + .5) / 12)) for k in range(12)]
    pts += [(19.5 * math.cos(2 * math.pi * (k + .5) / 18), 19.5 * math.sin(2 * math.pi * (k + .5) / 18)) for k in range(18)]
    for x, z in pts:  # earpiece grille
        cut = cut.union(xz(-CUP_X + x, FACE_Y - 1, z).circle(1.1).extrude(-(FACE_WALL + 2)))
    cut = cut.union(xz(CUP_X, FACE_Y - 1).circle(1.4).extrude(-(FACE_WALL + 2)))  # mic port
    for k in range(8):
        a = 2 * math.pi * k / 8
        cut = cut.union(xz(CUP_X + 4.2 * math.cos(a), FACE_Y - 1, 4.2 * math.sin(a)).circle(0.9).extrude(-(FACE_WALL + 2)))
    # cord hole through the mouthpiece bell's outer side, centred on the split face
    cut = cut.union(yz(CUP_X + CUP_R - WALL - 4.0, CABLE_Y).circle(CABLE_D / 2).extrude(20))
    return cut


# ---------------------------------------------------------------- mesh stage
def to_mesh(wp, tol=0.03, ang=0.12):
    verts, faces = wp.val().tessellate(tol, ang)
    m = trimesh.Trimesh([(v.x, v.y, v.z) for v in verts], faces, process=True)
    assert m.is_volume, "tessellation is not a closed volume"
    return m


def extrude_poly(poly, z0, z1):
    parts = [trimesh.creation.extrude_polygon(p, z1 - z0).apply_translation((0, 0, z0))
             for p in getattr(poly, "geoms", [poly]) if p.area > 0.05]
    return trimesh.util.concatenate(parts)


def section_polygon(mesh, z=0.0):
    s = mesh.section(plane_origin=(0, 0, z), plane_normal=(0, 0, 1))
    planar, _ = s.to_2D(to_2D=np.eye(4))
    return unary_union(list(planar.polygons_full))


def U(*m): return trimesh.boolean.union(list(m), engine="manifold")
def D(a, b): return trimesh.boolean.difference([a, b], engine="manifold")
def I(a, b): return trimesh.boolean.intersection([a, b], engine="manifold")


def cyl(x, y, d, z0, z1):
    c = trimesh.creation.cylinder(radius=d / 2, height=z1 - z0, sections=48)
    c.apply_transform(trimesh.transformations.rotation_matrix(math.radians(3.75), (0, 0, 1)))  # no facet edge on Y = 0
    return c.apply_translation((x, y, (z0 + z1) / 2))


def build():
    outer = loft()
    try:
        outer = outer.faces("<Y").edges().fillet(RIM_FILLET)
    except Exception as e:
        print("rim fillet skipped:", e)
    inner = loft(WALL, FACE_Y + FACE_WALL)
    plain = outer.cut(inner)
    body = plain.union(interior(outer))

    m_outer, m_body, m_holes = to_mesh(outer), to_mesh(body), to_mesh(holes())
    print("skin watertight", m_outer.is_watertight, "| shell", m_body.is_watertight, round(m_body.volume), "mm3")

    # Boss and pin columns are added to the whole shell before the split, so nothing is unioned onto
    # the split face, and they stop 0.4 mm inside the skin, so no surface of theirs coincides with it.
    # (Coincident faces leave sliver edges that turn non-manifold in a float32 STL.)
    m_core = to_mesh(loft(0.4))
    pins = I(U(*[cyl(x, y, PIN_BOSS_D, -PIN_BOSS_H, PIN_BOSS_H) for x, y in PINS]), m_core)
    def columns(d):
        return I(U(*[cyl(x, y, d, -40, 40) for x, y in BOSSES]), m_core)

    big = 300.0
    neg = trimesh.creation.box((big, big, big)).apply_translation((0, 0, -big / 2))
    pos = trimesh.creation.box((big, big, big)).apply_translation((0, 0, big / 2))
    sol = I(U(m_body, columns(BOSS_D), pins), neg)
    sag = I(U(m_body, columns(HEAD_BOSS_D), pins), pos)

    outline = section_polygon(m_outer, 0.0)
    z0 = 0.0
    for z1, inset in SEAM:  # remove a thin band along the outer edge of both split faces
        band = outline.buffer(1.0, join_style=2).difference(outline.buffer(-inset, join_style=2))
        sol = D(sol, extrude_poly(band, -z1, -z0 + 0.01))
        sag = D(sag, extrude_poly(band, z0 - 0.01, z1))
        z0 = z1

    for x, y in PINS:
        sol = D(sol, cyl(x, y, PIN_HOLE_D, -PIN_DEPTH, 0.1))
        sag = D(sag, cyl(x, y, PIN_HOLE_D, -0.1, PIN_DEPTH))
    for x, y in BOSSES:
        sol = D(D(sol, cyl(x, y, INSERT_D, -INSERT_L, 0.1)), cyl(x, y, 2.6, -INSERT_L - 3, 0.1))
        sag = D(D(sag, cyl(x, y, SCREW_D, -0.1, 50)), cyl(x, y, HEAD_D, HEAD_SEAT, 50))
    sol, sag = D(sol, m_holes), D(sag, m_holes)
    return m_outer, sol, sag


def speaker(depth, back_d=SPK_BACK_D, frame_d=SPK_D - 0.8):
    """Speaker envelope on the earpiece face: frame, basket taper, magnet. frame_d stays inside the ribs."""
    face_in = FACE_Y + FACE_WALL
    wp = (xz(-CUP_X, face_in).circle(frame_d / 2).extrude(-3.0)
          .union(xz(-CUP_X, face_in + 3.0).circle(frame_d / 2).workplane(offset=-5.0).circle(back_d / 2).loft()))
    if depth > 8.0:
        wp = wp.union(xz(-CUP_X, face_in + 8.0).circle(back_d / 2).extrude(-(depth - 8.0)))
    return to_mesh(wp)


def check_fit(sol, sag):
    shell = U(sol, sag)
    spk = I(speaker(SPK_H), shell).volume
    deepest = max((d for d in np.arange(8.0, 30.1, 0.5) if I(speaker(d), shell).volume < 0.05), default=0.0)
    face_in = FACE_Y + FACE_WALL
    mic = to_mesh(xz(CUP_X, face_in).circle(MIC_D / 2).extrude(-1.6))
    print(f"speaker Ø{SPK_D} x {SPK_H} (back Ø{SPK_BACK_D}) vs shell: {spk:.3f} mm3; "
          f"deepest that fits with a Ø{SPK_BACK_D} back: {deepest} mm")
    print(f"mic board Ø{MIC_D} vs shell: {I(mic, shell).volume:.3f} mm3")


def main():
    os.makedirs(OUT, exist_ok=True)
    m_outer, sol, sag = build()
    os.makedirs(os.path.join(OUT, "montaj"), exist_ok=True)
    # assembled and hung up on the body (body frame of telefon.stl): handle centred in the cradle
    # notch, its flat bottom on the notch floor
    hang = np.array([[1, 0, 0, CRADLE_X], [0, 0, 1, CRADLE_Y], [0, 1, 0, NOTCH_FLOOR + HANDLE_H / 2], [0, 0, 0, 1]], float)
    U(sol, sag).apply_transform(hang).export(os.path.join(OUT, "montaj", "ahize.stl"))
    check_fit(sol, sag)
    sol_p = sol.copy().apply_transform(trimesh.transformations.rotation_matrix(math.pi, (1, 0, 0)))
    for name, m in (("ahize-sol", sol_p), ("ahize-sag", sag.copy())):
        m.apply_translation(-m.bounds[0])  # split face on the bed
        path = os.path.join(OUT, f"{name}.stl")
        m.export(path)
        r = trimesh.load(path)  # what a slicer sees: float32, vertices merged
        print(f"{name}: {np.round(m.extents, 1)} mm, {round(m.volume)} mm3, reloaded STL is a closed manifold: {r.is_volume}")


if __name__ == "__main__":
    main()
