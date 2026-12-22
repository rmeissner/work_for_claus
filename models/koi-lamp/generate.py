"""A koi carp windsock as the stand of a table lamp, after a traditional koinobori.

Run from the repository root: ``python models/koi-lamp/generate.py``.
All dimensions are in millimeters. The koi faces -Y and stands on Z = 0.

The koi stands on its open round mouth. Its body rises as a hollow, gently tapering
tube, slightly fuller at the head and belly, and is cut off flat under the lampshade:
the tail is left out. Inside, a cone-shaped roof (steeper than 45 degrees, so it prints
without supports) meets a solid top plate. A "Loopy Lamp" connector stands on the plate
with the middle of its hub on the Z axis; two D-shaped holes take its pegs and the cable
channel opens the plate into the hollow body. The cable leaves through a notch in the
mouth lip at the back. Two pectoral fins are part of the body.

The body is a surface of revolution, ``radius(z)``. Stamps (scales, gill line, mouth
markings, fin rays) and the two eye pockets are cut into it, each as a chain of small
cones that follow the surface: flat floors, 45 degree walls.
"""

import math
import sys
import time
from collections.abc import Callable
from itertools import pairwise
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, OpType
from stlkit import (
    assert_printable,
    assert_supported,
    layout_on_plate,
    write_colored_stl,
    write_stl,
)
from stlkit.lamps import (
    CABLE_GROOVE,
    balance_point,
    build_peg,
    channel_profile,
    check_connector,
    connector_preview,
    material_grams,
    peg_holes,
    support_edges,
)

MIN_PIECE_VOLUME = 1.0  # mm3; smaller pieces are numerical specks
SEGMENTS = 128

# Tube: a short neck above the mouth lip, then fuller head and belly, widest at BELLY_Z,
# then tapering gently to the top.
HEIGHT = 150.0  # table to the flat top of the tube
NECK_RADIUS, BELLY_RADIUS, TOP_RADIUS = 27.2, 30.8, 20.2
NECK_Z, BELLY_Z = 8.0, 45.0  # the neck is straight up to NECK_Z
WALL = 3.0
PLATE = 5.0  # solid top plate
ROOF_ANGLE = 50.0  # of the inner cone from the horizontal; at least 45
# The mouth lip is a round bead that stands LIP_OUT proud of the neck. It has a flat foot
# and a steep underside, so it stands on the table and prints without supports.
LIP_RADIUS, LIP_OUT, LIP_FOOT = 1.9, 2.0, 0.7

# Pectoral fins: a soft fan that follows the body, a little in front of the side. It
# starts narrow at the root, then widens into a lobed trailing edge sweeping up and back.
# The outline is (distance along the surface, z) with the lobes as (s, z, radius).
FIN_ANGLE = -25.0  # of the root from the side (x axis); negative is towards the front
FIN_LIFT = 0.45  # the fin leaves the surface by this much per mm along it
FIN_SINK = 1.3  # the fin sits this deep in the wall at its root
FIN_HALF_THICKNESS = (1.5, 0.75)  # at the root and at the edge
FIN_ROOT = ((-3.0, 56.5, 1.5), (-3.0, 62.0, 1.5))
FIN_LOBES = ((19.0, 85.0, 3.5), (12.0, 88.0, 2.8), (4.0, 84.0, 2.8))
FIN_LENGTH = 24.0  # of the thinning from the root to the edge

# Stamps (debossed, so they can be colored with a pen). Angles are degrees around the Z
# axis, the face is at -90; ``u`` below is the angle away from the face on the right side.
STAMP_DEPTH, RAY_DEPTH = (
    0.7,
    0.5,
)  # RAY_DEPTH: the fins are only 1.5 mm thick at the edge
STAMP_FLOOR = 1.2  # width of a stroke's flat floor; the walls are 45 degrees
MIN_WALL = 1.8  # at least this much is left under every stamp
MIN_POCKET_WALL = 1.7  # radially: 1.2 mm along the normal of the slanted belly
MIN_FIN = 1.0  # and this much of a fin under a ray
SCALES_PER_ROW, SCALE_FILL = 16, 0.95
SCALE_SPAN = (195.0, 345.0)  # degrees of the arc: a cup open towards the tail
SCALE_TOP = HEIGHT - 3.5  # scales stop here, clear of the top plate
FIN_MARGIN = 3.0  # scales keep this far from a fin
HEAD_TOP = 50.0  # above this the scales run all the way round
GILL = (
    (58, 15),
    (68, 17.5),
    (75, 22),
    (79, 30),
    (83, 40),
    (90, 48),
    (100, 53),
)  # (u, z)
LIP = tuple((u, 11.0 + 1.6 * (u / 58) ** 2) for u in np.linspace(-58, 58, 9))
WHISKERS = (((58, 12.6), (70, 13.4), (82, 14.6)), ((58, 12.6), (70, 11.4), (80, 10.6)))
EYE_U, EYE_Z = 50.0, 30.0  # the eyes sit forward of the sides, towards the face
EYE_POCKET, EYE_DEPTH, EYE_HOLE = (
    20.3,
    1.2,
    3.4,
)  # 20 mm eye with 0.15 mm play; 3.4 mm pin
RAY_STARTS = tuple((0.5, 57.5 + 0.875 * i) for i in range(5))
RAY_TARGETS = ((19, 85), (15.5, 86.5), (12, 88), (8, 86), (4, 84))  # towards the lobes

# Eyes: a flat 20 mm disc that fills a pocket and stands EYE_PROUD over the head at its
# center (more toward the rim, as the face is flat). Its back follows the pocket floor, so
# it sits flush. The pin is as thick as the body's hole.
EYE_SIZE, EYE_PROUD, EYE_STAMP = 20.0, 0.6, 0.7
# The pupil is one big round stamp, a little toward the front (-x in the eye's own frame,
# +y is up), with a round island left standing in it as the highlight. (x, y, radius at
# the face). The island also holds up the pupil's floor when the eye prints face down:
# no span is longer than the default bridge.
EYE_PUPIL, EYE_HIGHLIGHT = (-0.6, 0.0, 5.5), (-1.8, 1.8, 1.5)
PIN_LENGTH, PIN_CHAMFER = 3.0, 0.4  # of the pin below the pocket floor
MIN_EYE = 1.0  # material left between a stamp floor and the back
SHADE = (
    33.0,
    75.0,
    90.0,
    1.2,
    -15.0,
)  # bell: top radius, rim radius, height, wall, lift
MIN_CLEARANCE = 3.0  # of the shade from the body, the fins and the eyes
FILL_THICK = (
    0.1  # the colored fill of the preview is a film this thick on each stamp floor
)
PINK, WHITE, DARK = (240, 130, 160), (245, 245, 245), (50, 20, 40)
# The optional base plate: a water lily, printed in one color (GOLD suggested).
GOLD = (212, 175, 55)
CONNECTOR_GREY, SHADE_GREY = (150, 150, 150), (210, 210, 215)

DIRECTORY = Path(__file__).parent
COMBINED_OUTPUT = DIRECTORY / "combined.stl"
PREVIEW_OUTPUT = DIRECTORY / "preview-with-connector.stl"
PLATE_OUTPUT = DIRECTORY / "koi-lamp.stl"
PLATE_GAP = 6.0
BASE_OUTPUT = DIRECTORY / "base-plate.stl"
INSERT_OUTPUT = DIRECTORY / "ring-insert.stl"


def smoothstep(u: float) -> float:
    return u * u * (3 - 2 * u)


def radius(z: float) -> float:
    """Outside radius of the tube at height ``z``: the neck, the fuller head, the taper."""
    if z <= NECK_Z:
        return NECK_RADIUS
    if z <= BELLY_Z:
        u = (z - NECK_Z) / (BELLY_Z - NECK_Z)
        return NECK_RADIUS + (BELLY_RADIUS - NECK_RADIUS) * smoothstep(u)
    u = min((z - BELLY_Z) / (HEIGHT - BELLY_Z), 1.0)
    return BELLY_RADIUS + (TOP_RADIUS - BELLY_RADIUS) * u * u * (2 - u)


def revolved(points: list[tuple[float, float]]) -> Manifold:
    """A solid of revolution around the Z axis from (radius, z) points."""
    return Manifold.revolve(CrossSection([points]), SEGMENTS)


def zs(top: float, step: float = 2.5) -> list[float]:
    return [min(i * step, top) for i in range(math.ceil(top / step) + 1)]


def outer_tube() -> Manifold:
    return revolved([(0, 0), *[(radius(z), z) for z in zs(HEIGHT)], (0, HEIGHT)])


def roof_start() -> float:
    """Height where the inner wall turns into the roof cone, which ends at the plate."""
    top = HEIGHT - PLATE
    z = top
    for _ in range(5):
        z = top - (radius(z) - WALL) * math.tan(math.radians(ROOF_ANGLE))
    return z


def cavity() -> Manifold:
    """The hollow inside: the open mouth, the inner wall and the cone roof."""
    z_roof = roof_start()
    inner = [(radius(z) - WALL, z) for z in zs(z_roof)]
    return revolved([(0, -1), (inner[0][0], -1), *inner, (0, HEIGHT - PLATE)])


def lip_radius() -> float:
    """Outside radius of the bead."""
    return NECK_RADIUS + LIP_OUT


def lip() -> Manifold:
    """The bead around the mouth that stands on the table."""
    r = lip_radius() - LIP_RADIUS
    ring = CrossSection.circle(LIP_RADIUS, 48).translate((r, LIP_RADIUS + 0.2))
    foot = CrossSection.square((2 * LIP_FOOT, 0.01)).translate((r - LIP_FOOT, 0.0))
    return Manifold.revolve(CrossSection.batch_hull([ring, foot]), SEGMENTS)


def fin_outline() -> CrossSection:
    """The flat fan as (s, z): the narrow root hulled with each lobe, the notches rounded."""
    root = [CrossSection.circle(r, 32).translate((s, z)) for s, z, r in FIN_ROOT]
    lobes = [CrossSection.circle(r, 32).translate((s, z)) for s, z, r in FIN_LOBES]
    fan = CrossSection.batch_boolean(
        [CrossSection.batch_hull([*root, lobe]) for lobe in lobes], OpType.Add
    )
    return fan.offset(1.5, JoinType.Round).offset(-1.5, JoinType.Round)


def fin_half(s: float) -> float:
    """Half the thickness of the fin at distance ``s`` along the surface."""
    root, edge = FIN_HALF_THICKNESS
    return root + (edge - root) * min(max(s / (FIN_LENGTH + 1), 0.0), 1.0)


def fin_point(s: float, t: float, z: float) -> tuple[float, float, float]:
    """Where the flat fan's (s, t, z) ends up on the body; ``t`` is down into the wall."""
    r = radius(z)
    angle = math.radians(FIN_ANGLE) + s / r
    out = r - FIN_SINK - t + FIN_LIFT * max(s, 0.0)
    return out * math.cos(angle), out * math.sin(angle), z


def fin() -> Manifold:
    """The right pectoral fin: a flat fan, thinning towards its edge, bent around the body."""
    root, edge = FIN_HALF_THICKNESS
    length = FIN_LENGTH + 1
    taper = CrossSection(
        [
            [
                (-6, -root),
                (0, -root),
                (length, -edge),
                (length, edge),
                (0, root),
                (-6, root),
            ]
        ]
    )
    plate = Manifold.extrude(fin_outline(), 2 * root).translate((0, 0, -root))
    plate = plate.rotate((90, 0, 0))  # now (s, t, z)
    plate = plate ^ Manifold.extrude(taper, 60.0).translate((0, 0, 40.0))

    return plate.refine(10).warp_batch(
        lambda vs: np.array([fin_point(*v) for v in vs.tolist()])
    )


Surface = Callable[[float, float], tuple[float, float, float]]


def body_point(angle: float, z: float) -> tuple[float, float, float]:
    r = radius(z)
    return r * math.cos(math.radians(angle)), r * math.sin(math.radians(angle)), z


def fin_surface(s: float, z: float) -> tuple[float, float, float]:
    """The outer face of the right fin."""
    return fin_point(s, -fin_half(s), z)


def frame(
    surface: Surface, a: float, z: float
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Point on the surface, its outward normal and a tangent."""
    p = np.array(surface(a, z))
    da = np.array(surface(a + 1e-3, z)) - p
    dz = np.array(surface(a, z + 1e-3)) - p
    n = np.cross(da, dz)
    n = n / np.linalg.norm(n) * (1 if n @ [p[0], p[1], 0] > 0 else -1)
    t = np.cross([0, 0, 1], n)
    return p, n, t / np.linalg.norm(t)


def cone(floor: float, depth: float, segments: int) -> Manifold:
    """Pointing out of the surface: flat floor ``depth`` in, 45 degree walls, poking out."""
    return Manifold.cylinder(
        depth + 0.3, floor, floor + depth + 0.3, segments
    ).translate((0, 0, -depth))


def placed(tool: Manifold, surface: Surface, a: float, z: float) -> Manifold:
    p, n, t = frame(surface, a, z)
    matrix = np.column_stack([t, np.cross(n, t), n, p])
    return tool.transform(matrix.tolist())


def stamp(path, surface, floor=STAMP_FLOOR / 2, depth=STAMP_DEPTH, segments=8) -> list:
    """The cutting tool of one stroke: cones along ``path`` ((a, z) on ``surface``), hulled
    in pairs so that the stroke follows a curved path without filling it in."""
    tool = cone(floor, depth, segments)
    cones = [placed(tool, surface, a, z) for a, z in path]
    return [Manifold.batch_hull(pair) for pair in pairwise(cones)] or cones


def inside(outline: CrossSection, s: float, z: float) -> bool:
    """Point in polygon (even-odd) for the flat fin outline."""
    hit = False
    for poly in outline.to_polygons():
        for (x0, y0), (x1, y1) in zip(poly, np.roll(poly, -1, axis=0), strict=True):
            if (y0 > z) != (y1 > z) and s < x0 + (z - y0) / (y1 - y0) * (x1 - x0):
                hit = not hit
    return hit


def near_fin(angle: float, z: float, outline: CrossSection) -> bool:
    for a in (angle, 180 - angle):  # the right fin, then the left as its mirror
        s = ((a - FIN_ANGLE + 180) % 360 - 180) * math.pi / 180 * radius(z)
        if inside(outline, s, z):
            return True
    return False


def scale_strokes() -> list:
    """Rows of cups open upwards, every second row half a scale over; behind the gill line."""
    outline = fin_outline().offset(FIN_MARGIN, JoinType.Round)
    gill_z, gill_u = zip(*[(z, u) for u, z in GILL], strict=True)

    avoid = keepout()

    def free(angle: float, z: float) -> bool:
        u = abs((angle + 90 + 180) % 360 - 180)
        behind = u > np.interp(z, gill_z, gill_u) + 4.0  # about 2 mm clear of the line
        return (
            z <= SCALE_TOP
            and (z >= HEAD_TOP or behind)
            and not near_fin(angle, z, outline)
            and all(distance(r, angle, z) > MIN_MATERIAL + 1.6 for r in avoid)
        )

    strokes, row, z = [], 0, GILL[0][1] + 8.0
    while z < SCALE_TOP:
        a = (
            math.pi * radius(z) / SCALES_PER_ROW * SCALE_FILL
        )  # half the width of a scale
        paths = []
        for k in range(SCALES_PER_ROW):
            centre = 360 * (k + 0.5 * (row % 2)) / SCALES_PER_ROW
            path = []
            for phi in np.linspace(*SCALE_SPAN, 7):
                c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
                zz = z + a * s
                path.append((centre + math.degrees(a * c / radius(zz)), zz))
            mids = [
                ((a0 + a1) / 2, (z0 + z1) / 2) for (a0, z0), (a1, z1) in pairwise(path)
            ]
            paths.append(path if all(free(*pt) for pt in (*path, *mids)) else None)
        for k, path in enumerate(paths):  # a lone scale between stamps is left out
            if path and (paths[k - 1] or paths[(k + 1) % SCALES_PER_ROW]):
                strokes += stamp(path, body_point)
        z += 0.8 * a  # the tips of a row reach the bottoms of the next
        row += 1
    return strokes


# Stamped motifs: line drawings of five travel photos (a tour bus, a tower, a torii gate, a
# castle and a pagoda) and a few sakura blossoms. A motif is a list of strokes
# ``(floor radius, [(x, y), ...])`` in millimeters on the surface, around its middle (x to
# the right seen from outside, y up). A stroke is 2 * floor wide at the bottom and
# 2 * (floor + depth) at the surface. The keep-out zone of a motif follows its strokes:
# scales keep MIN_MATERIAL of material from them, and no stroke leaves a thin ridge.
MIN_MATERIAL = 1.2  # material left between two stamps
MOTIF_GAP = 2.0  # clear space between two motifs
MIN_SLIVER = (
    2.5  # mm2 of material thinner than MIN_MATERIAL that is tolerated (acute tips)
)
MOTIF_BOTTOM = 58.0  # motifs stay above the gill line and the eye pockets


class Motif(NamedTuple):
    """Strokes around the point (``angle``, ``z``) of the body, and the segments of their
    middle lines (``a`` to ``b``, ``w`` the half width at the surface) for the distances."""

    name: str
    angle: float
    z: float
    strokes: list
    a: np.ndarray
    b: np.ndarray
    w: np.ndarray
    bottom: float = MOTIF_BOTTOM


def motif(
    name: str, angle: float, z: float, strokes: list, bottom: float = MOTIF_BOTTOM
) -> Motif:
    a, b, w = [], [], []
    for floor, pts in strokes:
        pts = dense(pts, 1.5)
        for p, q in pairwise(pts) if len(pts) > 1 else [(pts[0], pts[0])]:
            a.append(p)
            b.append(q)
            w.append(floor + STAMP_DEPTH)
    return Motif(name, angle, z, strokes, np.array(a), np.array(b), np.array(w), bottom)


def distance(m: Motif, angle: float, z: float) -> float:
    """Distance from the edge of the strokes of ``m`` (negative inside) along the surface."""
    x = math.radians((angle - m.angle + 180) % 360 - 180) * radius(z)
    p = np.array([x, z - m.z])
    ab = m.b - m.a
    t = np.clip(((p - m.a) * ab).sum(1) / np.maximum((ab**2).sum(1), 1e-9), 0, 1)
    return float((np.hypot(*(p - m.a - t[:, None] * ab).T) - m.w).min())


def on_body(m: Motif, pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Points (x, y) around the middle of ``m`` as (angle, z) on the body."""
    return [
        (m.angle + math.degrees(x / radius(m.z + y)), m.z + y) for x, y in pts
    ]  # fmt: skip


def dense(pts: list[tuple[float, float]], step: float) -> list[tuple[float, float]]:
    """``pts`` with points added so that no two are further apart than ``step``."""
    out = [pts[0]]
    for (x0, y0), (x1, y1) in pairwise(pts):
        n = math.ceil(math.hypot(x1 - x0, y1 - y0) / step)
        out += [
            (x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(1, n + 1)
        ]
    return out


def arc(cx, cy, rx, ry, a0, a1, n=24) -> list[tuple[float, float]]:
    t = np.radians(np.linspace(a0, a1, n))
    return list(zip(cx + rx * np.cos(t), cy + ry * np.sin(t), strict=True))


def symmetric(half: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """The left half of a symmetric path (ending at the middle line or short of it) and
    its mirror image: one path from the left to the right."""
    return [*half, *((-x, y) for x, y in reversed(half))]


THIN, THICK = STAMP_FLOOR / 2, 0.8


def torii() -> list:
    kasagi = symmetric([(-12.2, 10.2), (-9.5, 8.4), (-4.5, 7.6)])  # the curved top beam
    return [
        (THICK, kasagi),
        (THIN, [(-8.6, 2.6), (8.6, 2.6)]),  # the straight lower beam
        (THICK, [(-7.6, 7.9), (-8.4, -10.5)]),  # the posts
        (THICK, [(7.6, 7.9), (8.4, -10.5)]),
        (THIN, [(0, 7.4), (0, 2.6)]),  # the centre strut
    ]


def tier(y: float, eave: float, wall: float, rise: float = 5.0) -> list:
    """A roof with upturned eaves at height ``y``, the slope up to the wall above it."""
    tip = [(-eave, y + 2.4), (-eave + 1.6, y + 0.4), (-eave + 4.0, y)]
    return [
        (THIN, symmetric(tip)),
        (THIN, [(-eave, y + 2.4), (-wall, y + rise)]),
        (THIN, [(eave, y + 2.4), (wall, y + rise)]),
    ]


def castle() -> list:
    """Osaka Castle: a stone base and four roofs, each with a gable and upturned eaves."""
    strokes = [
        (THIN, [(-18, -20), (18, -20), (15, -15.2), (-15, -15.2), (-18, -20)]),
        (THIN, [(-12, -15.2), (-12, -9.5)]),  # the lowest wall
        (THIN, [(12, -15.2), (12, -9.5)]),
    ]
    roofs = ((-9.5, 18.5, 9.5), (-1.5, 15.5, 7.0), (6.5, 12.5, 4.7))
    for (y, eave, wall), (y_up, _, _) in pairwise((*roofs, (15, 0, 0))):
        strokes += tier(y, eave, wall)
        strokes += [(THIN, [(-wall, y + 5), (-wall, y_up)])]
        strokes += [(THIN, [(wall, y + 5), (wall, y_up)])]
    for y, half, rise in (
        (-9.5, 8.0, 5.4),
        (-1.5, 6.4, 5.4),
        (6.5, 3.2, 3.4),
    ):  # a gable on each roof
        strokes.append((THIN, [(-half, y), (0, y + rise), (half, y)]))
    strokes += [
        (THIN, symmetric([(-9.0, 17.4), (-7.4, 15.4), (-4.0, 15.0)])),
        (THIN, [(-9.0, 17.4), (0, 21.6), (9.0, 17.4)]),  # the top roof is a big gable
        (THIN, [(0, 21.6), (0, 24.4)]),  # the golden ornament
    ]
    return strokes


def pagoda() -> list:
    """Kiyomizu-dera: three roofs of equal weight with upturned eaves and a ringed spire."""
    strokes = [(THIN, [(-10, -17), (10, -17)]), (THIN, [(-8.5, -17), (-8.5, -11.5)]),
               (THIN, [(8.5, -17), (8.5, -11.5)])]  # fmt: skip
    for y, eave, wall, y_up in ((-11.5, 12, 6.5, -3), (-3, 10, 5.5, 5.5)):
        strokes += tier(y, eave, wall, 4.4)
        strokes += [(THIN, [(-wall, y + 4.4), (-wall, y_up)])]
        strokes += [(THIN, [(wall, y + 4.4), (wall, y_up)])]
    strokes += [
        (THIN, symmetric([(-8.5, 7.9), (-7.0, 5.9), (-3.5, 5.5)])),
        (THIN, [(-8.5, 7.9), (0, 12.5), (8.5, 7.9)]),
        (THIN, [(0, 12.5), (0, 21.5)]),  # the spire with two rings
        (THIN, [(-2.4, 15.6), (2.4, 15.6)]),
        (THIN, [(-2.4, 19.6), (2.4, 19.6)]),
    ]
    return strokes


def lettering() -> list:
    """ "F", a heart and "R" in bold strokes, 7.1 mm high between the middle lines."""
    heart = [
        (0.21 * 16 * math.sin(t) ** 3,
         0.21 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) + 0.3)
        for t in np.linspace(0, 2 * math.pi, 49)
    ]  # fmt: skip
    top, bottom, f, r = 3.55, -3.55, -11.6, 7.6
    mid = top - 4.3  # the bars and the bowl keep MIN_MATERIAL between them
    return [
        (THIN, [(f, bottom), (f, top)]),  # F
        (THIN, [(f, top), (f + 4.1, top)]),
        (THIN, [(f, mid), (f + 3.2, mid)]),
        (THIN, heart),  # filled: a few strokes inside the outline
        *[
            (THIN, [(k * x, k * (y - 0.3) + 0.3) for x, y in heart])
            for k in (0.75, 0.5, 0.25)
        ],
        (THIN, [(r, bottom), (r, top)]),  # R
        (
            THIN,
            [
                (r, top),
                (r + 2.0, top),
                *arc(r + 2.0, top - 2.15, 2.2, 2.15, 90, -90, 12),
                (r, mid),
            ],
        ),
        (THIN, [(r + 1.8, mid), (r + 4.4, bottom)]),
    ]


MONOGRAM_Z = 13.0  # on the lower back, above the notch and the bead of the mouth
MONOGRAM_BOTTOM = LIP_RADIUS * 2 + 2.0  # clear of the bead of the lip and the notch


def sakura(turn: float, size: float) -> list:
    """Five round petals around a heart; ``turn`` in degrees, ``size`` 1 is 11.6 mm."""
    r = 4.0 * size
    petals = [
        (0.8, [(r * c, r * s), ((r + 0.6) * c, (r + 0.6) * s)])
        for c, s in (
            (
                math.cos(math.radians(turn + 72 * k)),
                math.sin(math.radians(turn + 72 * k)),
            )
            for k in range(5)
        )
    ]
    return [*petals, (THIN, [(0, 0)])]


def scaled(strokes: list, k: float) -> list:
    """The strokes of a drawing made smaller (or larger) by ``k``; the stroke widths stay."""
    return [(floor, [(k * x, k * y) for x, y in pts]) for floor, pts in strokes]


def tokyo_tower() -> list:
    """Tokyo Tower: legs that curve in like a bell, an arch at the foot, the two decks, a
    band and the long antenna."""

    def leg(y0: float, y1: float, sign: int) -> list[tuple[float, float]]:
        return [
            (sign * (2.6 + 7.4 * ((5.0 - y) / 27.0) ** 2), y)
            for y in np.linspace(y0, y1, 8)
        ]

    return [
        *[(THIN, leg(-22, -8.5, sg)) for sg in (-1, 1)],
        *[(THIN, leg(-3.9, 4.0, sg)) for sg in (-1, 1)],
        (1.6, [(-6.0, -6.2), (6.0, -6.2)]),  # the main deck
        (1.6, [(-3.6, 6.3), (3.6, 6.3)]),  # the top deck
        (THIN, arc(0, -22, 10.0, 5.4, 0, 180)),  # the arch at the foot
        (THIN, [(-8.0, -12.6), (8.0, -12.6)]),  # a band
        (THIN, [(-3.2, 0.1), (3.2, 0.1)]),
        (THIN, [(0, 8.6), (0, 23)]),  # the antenna
    ]


MOTIFS = (
    motif("castle", -90, 90, scaled(castle(), 0.84)),
    motif("pagoda", 40, 114, scaled(pagoda(), 0.84)),
    motif("tokyo tower", 105, 82, tokyo_tower()),
    motif("torii", 168, 118, scaled(torii(), 0.84)),
)
MONOGRAM = motif("F heart R", 90, MONOGRAM_Z, lettering(), MONOGRAM_BOTTOM)
# Hand-picked blossoms: (angle, z, size, turn), scattered without a pattern.
BLOSSOMS = tuple(
    motif("sakura", a, z, sakura(turn, size))
    for a, z, size, turn in (
        (-132, 126, 1.2, 12),
        (-50, 134, 1.0, 51),
        (108, 130, 1.1, 33),
        (-8, 108, 1.25, 41),
        (45, 74, 1.05, 27),
    )
)


def keepout() -> list[Motif]:
    """Everything the scales must keep away from."""
    return [*MOTIFS, MONOGRAM, *BLOSSOMS]


def stroke_shape(pts: list[tuple[float, float]], floor: float) -> CrossSection:
    discs = [
        CrossSection.circle(floor + STAMP_DEPTH, 16).translate(p)
        for p in dense(pts, 1.0)
    ]
    hulls = [CrossSection.batch_hull(pair) for pair in pairwise(discs)] or discs
    return CrossSection.batch_boolean(hulls, OpType.Add)


def check_motif(m: Motif) -> None:
    """A motif leaves no thin ridge of material between its strokes."""
    stamped = CrossSection.batch_boolean(
        [stroke_shape(p, f) for f, p in m.strokes], OpType.Add
    )
    x0, y0, x1, y1 = stamped.bounds()
    frame_ = CrossSection(
        [[(x0 - 4, y0 - 4), (x1 + 4, y0 - 4), (x1 + 4, y1 + 4), (x0 - 4, y1 + 4)]]
    )
    material = frame_ - stamped
    grown = material.offset(-MIN_MATERIAL / 2 + 0.01, JoinType.Round)
    thin = material - grown.offset(MIN_MATERIAL / 2 - 0.01, JoinType.Round)
    if any(piece.area() > MIN_SLIVER for piece in thin.decompose()):
        raise ValueError(f"the {m.name} motif leaves material thinner than 1.2 mm")


def check_layout() -> None:
    """No two motifs come closer than MOTIF_GAP, and none comes near a fin, the top, the
    gill line or an eye pocket."""
    outline = fin_outline().offset(FIN_MARGIN, JoinType.Round)
    items = keepout()
    for i, m in enumerate(items):
        edge = [
            (pt, floor + STAMP_DEPTH)
            for floor, pts in m.strokes
            for pt in on_body(m, dense(pts, 1.0))
        ]
        if any(
            z + w > SCALE_TOP or z - w < m.bottom or near_fin(a, z, outline)
            for (a, z), w in edge
        ):
            raise ValueError(
                f"the {m.name} at {m.angle:.0f} degrees, z {m.z:.0f} is misplaced"
            )
        for n in items[i + 1 :]:
            if any(distance(n, *pt) - w < MOTIF_GAP for pt, w in edge):
                raise ValueError(
                    f"{m.name} and {n.name} are closer than {MOTIF_GAP} mm"
                )


def motif_strokes() -> list:
    """The stamp tools of the motifs and the blossoms."""
    check_layout()
    tools = []
    for m in keepout():
        check_motif(m)
        for floor, pts in m.strokes:
            tools += stamp(on_body(m, dense(pts, 1.5)), body_point, floor)
    return tools


def eye_pocket(angle: float) -> tuple[list, Manifold]:
    """The round recess (rings of wide strokes) and the hole for the eye's pin."""
    floor = 2.0
    ring = EYE_POCKET / 2 - EYE_DEPTH - floor  # the path of the outer ring
    tools = []
    for r in (ring, ring / 2, 0.0):
        n = max(int(r * 4), 1)
        path = [
            (angle + math.degrees(r * math.cos(2 * math.pi * i / n) / radius(EYE_Z)),
             EYE_Z + r * math.sin(2 * math.pi * i / n))
            for i in range(n + 1)
        ]  # fmt: skip
        tools += stamp(path, body_point, floor, EYE_DEPTH, 24)
    p, n, t = frame(body_point, angle, EYE_Z)
    hole = Manifold.cylinder(WALL + 4.0, EYE_HOLE / 2, EYE_HOLE / 2, 24).translate(
        (0, 0, -WALL - 3)
    )
    return tools, hole.transform(np.column_stack([t, np.cross(n, t), n, p]).tolist())


def fin_ray_strokes() -> list:
    """Straight rays from the root of the right fin towards the lobes, short of the edge."""
    inner = fin_outline().offset(-1.8, JoinType.Round)
    strokes = []
    for (s0, z0), (s1, z1) in zip(RAY_STARTS, RAY_TARGETS, strict=True):
        for scale in np.arange(1.0, 0.3, -0.05):
            end = (s0 + (s1 - s0) * scale, z0 + (z1 - z0) * scale)
            if inside(inner, *end):
                break
        path = [
            (s0 + (end[0] - s0) * i / 5, z0 + (end[1] - z0) * i / 5) for i in range(6)
        ]
        if 2 * fin_half(end[0]) - RAY_DEPTH < MIN_FIN:
            raise ValueError("a fin ray leaves too little of the fin")
        strokes += stamp(path, fin_surface, STAMP_FLOOR / 2, RAY_DEPTH)
    return strokes


def markings() -> tuple[list, list, list, Manifold]:
    """The stamp tools on the body, the eye pockets, the tools on the fins and the eye holes."""
    lip = stamp([(-90 + u, z) for u, z in LIP], body_point)
    right = stamp([(-90 + u, z) for u, z in GILL], body_point)
    for whisker in WHISKERS:
        right += stamp([(-90 + u, z) for u, z in whisker], body_point)
    pocket, hole = eye_pocket(-90 + EYE_U)
    both = lambda tools: [*tools, *(m.mirror((1, 0, 0)) for m in tools)]  # noqa: E731
    return (
        [*lip, *scale_strokes(), *motif_strokes(), *both(right)],
        both(pocket),
        both(fin_ray_strokes()),
        hole + hole.mirror((1, 0, 0)),
    )


def lamp_connection() -> Manifold:
    """What is cut into the top: the peg holes, the cable hole and the notch in the lip."""
    hole = Manifold.extrude(channel_profile(), 60.0).translate((0, 0, HEIGHT - 59.0))
    width, height = CABLE_GROOVE
    notch = Manifold.cube((width, WALL + LIP_OUT + 8.0, height + 1.0)).translate(
        (-width / 2, NECK_RADIUS - WALL - 4.0, -1.0)
    )
    return hole + peg_holes(HEIGHT) + notch


def build_body() -> tuple[Manifold, ...]:
    """The body, the body without stamps, and the unions of the stamps, of the eye pockets
    and of the fin rays."""
    shell = outer_tube() - cavity()
    body = Manifold.batch_boolean([shell, lip(), fin(), fin().mirror((1, 0, 0))], 0)
    on_body, pockets, on_fins, holes = markings()
    stamps = Manifold.batch_boolean(on_body, OpType.Add)
    pockets = Manifold.batch_boolean(pockets, OpType.Add)
    cut = Manifold.batch_boolean([stamps, pockets, *on_fins, holes], OpType.Add)
    # The preview needs the unstamped body and the rays; they are built apart from the
    # body, which is cut exactly as before (sharing the blank would change its mesh).
    rays = Manifold.batch_boolean(on_fins, OpType.Add)
    return (
        body - lamp_connection() - cut,
        body - lamp_connection(),
        stamps,
        pockets,
        rays,
    )


def thinnest_wall(tool: Manifold) -> float:
    """Radial wall left under the deepest point of ``tool``."""
    v = tool.to_mesh().vert_properties[:, :3]
    r, z = np.hypot(v[:, 0], v[:, 1]), v[:, 2]
    outer = np.array([radius(h) for h in z])
    return (r - outer + WALL)[r < outer - 0.05].min()


def check_stamps(stamps: Manifold, pockets: Manifold) -> tuple[float, float]:
    """Every stamp on the tube leaves MIN_WALL of wall (the eye pockets, 1.2 mm deep on the
    slanted belly, MIN_POCKET_WALL); none reaches the top plate or the connector holes."""
    wall, pocket = thinnest_wall(stamps), thinnest_wall(pockets)
    if wall < MIN_WALL or pocket < MIN_POCKET_WALL:
        raise ValueError(
            f"a stamp leaves only {wall:.2f} mm, a pocket {pocket:.2f} mm of wall"
        )
    if stamps.bounding_box()[5] > HEIGHT - 1.0:
        raise ValueError("a stamp reaches the top face")
    if (stamps ^ lamp_connection()).volume() > 0.0:
        raise ValueError("a stamp cuts a connector hole")
    return wall, pocket


def check(
    body: Manifold, connector: Manifold, stamps: Manifold, pockets: Manifold
) -> tuple[float, float, float, float]:
    if len(body.decompose()) != 1:
        raise ValueError("the body must be one connected solid")
    poke = (fin() ^ cavity()).volume()
    if poke > MIN_PIECE_VOLUME:
        raise ValueError(f"a fin reaches {poke:.1f} mm3 into the hollow body")
    assert_printable(body)
    check_connector({"body": body}, connector, MIN_PIECE_VOLUME)
    return (*assert_supported(body), *check_stamps(stamps, pockets))


# Optional base plate: a water lily blossom that the mouth of the lamp presses onto, with
# the cable as its stem. A ring with crush ribs inside the mouth locates the lamp and holds
# it by a press fit; a little glue holds it for good. The shade, the connector and the LED kit (TOP_MASS, with their middle TOP_HEIGHT
# above the top of the stand) make the stand top-heavy; the blossom widens the footprint
# until it tips no sooner than the penguin lamp with its tail does (PENGUIN_TIP, degrees).
BASE_THICKNESS = 6.2  # around the pocket
# Two tiers of pointed petals, both solid from the table up, so nothing overhangs. The
# inner tier stands half a petal turned on the outer one. One inner petal is left out at
# the back (+y), where the cable leaves between two outer petals.
PETALS = 14
BASE_HEART = 33.0  # radius of the solid middle under the petals
TIP_ROUND, PETAL_CHAMFER = 1.5, 0.8


class Petal(NamedTuple):
    """One tier: (distance from the middle, half width) along a petal, its length, the
    height of its midrib line up to ``flat`` and at the tip, and where the midrib runs."""

    widths: tuple[tuple[float, float], ...]
    length: float
    flat: float
    height: float
    tip_height: float
    midrib: tuple[float, float]


OUTER = Petal(
    ((18, 4.0), (28, 7.2), (37, 8.6), (42, 7.6), (47, 5.6), (51, 3.8)),
    56.0, 38.0, 6.2, 3.0, (39.0, 51.0),
)  # fmt: skip
INNER = Petal(
    ((18, 3.5), (27, 6.0), (33, 6.6), (37, 5.9), (41, 4.3), (44, 2.9)),
    48.0, 31.0, 8.2, 5.8, (33.8, 43.0),
)  # fmt: skip
MIDRIB_DEPTH, MIDRIB_FLOOR = 0.4, 0.55  # floor: half the width of the floor
BASE_POCKET_DEPTH, BASE_POCKET_PLAY = 1.8, 0.3  # the mouth bead sits in a round pocket
BASE_HOLE = 20.0  # as wide as the cable channel: the plug of the LED kit passes
BASE_GROOVE = (
    4.6,
    3.2,
)  # width and depth of the cable groove in the bottom, from the hole to the back
# A key on the pocket floor at the back fills the cable notch of the mouth, so the koi
# cannot turn on the plate; the cable goes through the hole in the middle instead.
KEY_PLAY, KEY_GAP, KEY_CHAMFER = 0.2, 0.3, 0.4  # per side; below the notch's top
# A closed ring on the pocket floor stands inside the mouth. Thin crush ribs on its
# outside press into the smooth inner wall; they give way or shave off when the koi is
# pushed on, which takes up the differences between prints. Above RIB_FULL they run out
# into the ring, to lead the koi in. The key is joined to the ring.
RING_CLEARANCE, RING_WALL, RING_HEIGHT = 0.25, 2.2, 5.5  # over the pocket floor
RING_CHAMFER = 0.8  # of the outer top edge, at 45 degrees
RIBS, RIB_WIDTH, RIB_GRIP, RIB_FULL = 10, 1.2, 0.2, 3.0  # none at the back
# A ring like it as a part of its own, nearly line to line with the wall so the lamp cannot
# move on it, to glue into the pocket of a plate printed with the
# earlier spring fingers (at STUB_ANGLES) once they have broken off: notches in its
# underside clear what is left of them. Its key tab starts outside the ring, so the ring
# needs no gap. Spacers between the ring and the wall of the pocket center it while the
# glue sets; they go between the ribs.
INSERT_CLEARANCE = 0.1  # per side; the ribs reach as far into the wall as above
STUB_ANGLES = (45.0, 135.0, 225.0, 315.0)
NOTCH_WIDTH, NOTCH_HEIGHT = 9.6, 1.0  # the fingers were 8 mm wide
# A groove across the top marks the side that goes to the key: the notches fit four ways,
# but turned a quarter a rib would meet the key and the spacers.
MARK_WIDTH, MARK_DEPTH = 1.2, 0.6
SPACER_ANGLES = (54.0, 126.0, 234.0, 306.0)  # halfway between two ribs
SPACER_PLAY, SPACER_LENGTH = 0.05, 9.0  # per side; along its arc
SPACER_HEIGHT, SPACER_CHAMFER = 5.5, 0.4  # over the floor; of its bottom edges
TAB_LENGTH, TAB_THICKNESS, TAB_HEIGHT = 5.0, 2.0, 5.0  # to pull a spacer out
MOUTH_RADIUS = NECK_RADIUS - WALL  # inside of the mouth: a plain cylinder up to NECK_Z
TOP_MASS, TOP_HEIGHT = (
    (80.0, 150.0),
    40.0,
)  # g of shade, connector and LED; mm over the top
PENGUIN_TIP = 19.5


def build_key() -> Manifold:
    """The tab that fits the cable notch: from the locating ring to the wall of the
    pocket, with a chamfer on top."""
    width = CABLE_GROOVE[0] - 2 * KEY_PLAY
    height = CABLE_GROOVE[1] - KEY_GAP
    start = MOUTH_RADIUS - RING_CLEARANCE - 0.1
    end = lip_radius() + BASE_POCKET_PLAY + 0.1
    floor = BASE_THICKNESS - BASE_POCKET_DEPTH
    foot = Manifold.cube((width, end - start, height - KEY_CHAMFER + 0.1)).translate(
        (-width / 2, start, floor - 0.1)
    )
    top = Manifold.cube(
        (width - 2 * KEY_CHAMFER, end - start - 2 * KEY_CHAMFER, 0.01)
    ).translate((-width / 2 + KEY_CHAMFER, start + KEY_CHAMFER, floor + height - 0.01))
    upper = Manifold.cube((width, end - start, 0.01)).translate(
        (-width / 2, start, floor + height - KEY_CHAMFER - 0.01)
    )
    return foot + Manifold.batch_hull([upper, top])


def build_ring(clearance: float = RING_CLEARANCE) -> Manifold:
    """The locating ring, without its ribs, ``clearance`` inside the wall of the mouth."""
    floor = BASE_THICKNESS - BASE_POCKET_DEPTH
    outer = MOUTH_RADIUS - clearance
    profile = [
        (outer - RING_WALL, -0.1),
        (outer, -0.1),
        (outer, RING_HEIGHT - RING_CHAMFER),
        (outer - RING_CHAMFER, RING_HEIGHT),
        (outer - RING_WALL, RING_HEIGHT),
    ]
    return Manifold.revolve(CrossSection([[(r, floor + z) for r, z in profile]]), 360)


def build_ribs(clearance: float = RING_CLEARANCE) -> Manifold:
    """The crush ribs: triangular in cross section, running out at the top."""
    floor = BASE_THICKNESS - BASE_POCKET_DEPTH
    outer = MOUTH_RADIUS - clearance
    tip = MOUTH_RADIUS + RIB_GRIP
    half = RIB_WIDTH / 2
    points = [
        (r, y, floor + z)
        for z in (-0.1, RIB_FULL)
        for r, y in ((outer - 0.1, -half), (tip, 0.0), (outer - 0.1, half))
    ]
    points.append((outer - RING_CHAMFER, 0.0, floor + RING_HEIGHT))
    rib = Manifold.hull_points(points)
    return Manifold.batch_boolean(
        [rib.rotate((0, 0, 90 + 360 * (i + 0.5) / RIBS)) for i in range(RIBS)],
        OpType.Add,
    )


def reach(part: Manifold) -> float:
    """How far ``part`` extends from the axis."""
    v = part.to_mesh().vert_properties
    return float(np.hypot(v[:, 0], v[:, 1]).max())


def check_ring(body: Manifold, base: Manifold) -> None:
    """The ring stays clear of the mouth and inside its straight part; only the ribs press
    into the wall, by 0.1 to 0.3 mm."""
    seated = body.translate((0, 0, BASE_THICKNESS - BASE_POCKET_DEPTH))

    if RING_HEIGHT >= NECK_Z:
        raise ValueError("the ring is higher than the straight wall of the mouth")
    if not 0.15 <= MOUTH_RADIUS - reach(build_ring()) <= 0.4:
        raise ValueError("the ring does not have its clearance in the mouth")
    if not 0.1 <= reach(build_ribs()) - MOUTH_RADIUS <= 0.3:
        raise ValueError("the ribs do not press by 0.1 to 0.3 mm")
    if (build_ring() ^ seated).volume() > 0.001:
        raise ValueError("the ring touches the koi")
    if (base ^ seated ^ build_ribs()).volume() < 0.5:
        raise ValueError("the ribs do not press on the koi")


def build_insert() -> Manifold:
    """The ring with its ribs as a part to glue in, in place on z = 0. It prints upside
    down, so the notches need no bridges."""
    floor = BASE_THICKNESS - BASE_POCKET_DEPTH
    ring = build_ring(INSERT_CLEARANCE) + build_ribs(INSERT_CLEARANCE)
    ring = ring.translate((0, 0, -floor))
    notch = Manifold.cube((8.0, NOTCH_WIDTH, NOTCH_HEIGHT + 1)).translate(
        (MOUTH_RADIUS - RING_CLEARANCE - 5.0, -NOTCH_WIDTH / 2, -1)
    )
    notches = Manifold.batch_boolean(
        [notch.rotate((0, 0, a)) for a in STUB_ANGLES], OpType.Add
    )
    mark = Manifold.cube((MARK_WIDTH, 8.0, 1.0)).translate(
        (-MARK_WIDTH / 2, MOUTH_RADIUS - 5.0, RING_HEIGHT - MARK_DEPTH)
    )
    return ring.trim_by_plane((0, 0, 1), 0.0) - notches - mark


def build_spacer() -> Manifold:
    """One spacer in place at angle 0 on z = 0: an arc that fills the gap between ring and
    pocket wall, with a grip tab on top."""
    inner = MOUTH_RADIUS - INSERT_CLEARANCE + SPACER_PLAY
    outer = lip_radius() + BASE_POCKET_PLAY - SPACER_PLAY
    middle = (inner + outer) / 2
    c, h = SPACER_CHAMFER, SPACER_HEIGHT

    def arc(profile: list[tuple[float, float]], length: float) -> Manifold:
        span = math.degrees(length / middle)
        solid = Manifold.revolve(CrossSection([profile]), 360, span)
        return solid.rotate((0, 0, -span / 2))

    block = [
        (inner + c, 0),
        (outer - c, 0),
        (outer, c),
        (outer, h),
        (inner, h),
        (inner, c),
    ]
    half = TAB_THICKNESS / 2
    tab = [
        (middle - half, h - 0.1),
        (middle + half, h - 0.1),
        (middle + half, h + TAB_HEIGHT),
        (middle - half, h + TAB_HEIGHT),
    ]
    return arc(block, SPACER_LENGTH) + arc(tab, TAB_LENGTH)


def check_insert(body: Manifold, base: Manifold) -> None:
    """The insert sits in the mouth nearly line to line, only its ribs pressing into the
    wall. The spacers fit between it and the wall of the pocket, clear of its ribs and of
    the key."""
    floor = BASE_THICKNESS - BASE_POCKET_DEPTH
    insert = build_insert().translate((0, 0, floor))
    if not 0 < MOUTH_RADIUS - reach(build_ring(INSERT_CLEARANCE)) <= 0.15:
        raise ValueError("the insert is loose in the mouth")
    if not 0.1 <= reach(insert) - MOUTH_RADIUS <= 0.3:
        raise ValueError("the ribs of the insert do not press by 0.1 to 0.3 mm")
    seated = body.translate((0, 0, floor))
    if (insert ^ seated - build_ribs(INSERT_CLEARANCE)).volume() > 0.01:
        raise ValueError("the insert collides with the koi")
    for angle in SPACER_ANGLES:
        spacer = build_spacer().rotate((0, 0, angle)).translate((0, 0, floor))
        if (spacer ^ (base + insert)).volume() > 0.001:
            raise ValueError(f"the spacer at {angle} degrees does not fit")


def petal_angles(petal: Petal) -> list[float]:
    """Directions of the petals of a tier in degrees; 90 is the back."""
    if petal is OUTER:
        return [90 + 360 * (i + 0.5) / PETALS for i in range(PETALS)]
    return [90 + 360 * i / PETALS for i in range(1, PETALS)]


def petal_height(petal: Petal, u: float) -> float:
    """Height of the midrib line of a petal ``u`` from the middle of the blossom."""
    share = max(u - petal.flat, 0.0) / (petal.length - petal.flat)
    return petal.height - (petal.height - petal.tip_height) * share


def build_petal(petal: Petal) -> Manifold:
    """A lance-shaped petal along +x with chamfered edges and a rounded tip: convex, so it
    is the hull of its cross-sections."""
    end = petal.length - TIP_ROUND
    cap = [
        (end + TIP_ROUND * math.sin(a), TIP_ROUND * math.cos(a))
        for a in np.linspace(0, math.pi / 2, 6)
    ]
    points = []
    for u, half in (*petal.widths, (petal.flat, None), *cap):
        if half is None:  # the kink of the midrib line
            points.append((u, 0.0, petal_height(petal, u)))
            continue
        h = petal_height(petal, u)
        for side in (-1, 1):
            points += [
                (u, side * half, 0.0),
                (u, side * half, h - PETAL_CHAMFER),
                (u, side * max(half - PETAL_CHAMFER, 0.0), h),
            ]
    return Manifold.hull_points(points)


def midrib_tool(petal: Petal, thickness: float | None = None) -> Manifold:
    """The tool that debosses the midrib of a petal along +x, or with ``thickness`` a film
    of that height on its floor (the darker line of the preview)."""
    height = thickness or MIDRIB_DEPTH + 2.0
    cone = Manifold.cylinder(height, MIDRIB_FLOOR, MIDRIB_FLOOR + height, 12)
    start, end = petal.midrib
    stations = [start, *([petal.flat] if start < petal.flat < end else []), end]
    cones = [
        cone.translate((u, 0, petal_height(petal, u) - MIDRIB_DEPTH)) for u in stations
    ]
    return Manifold.batch_boolean(
        [Manifold.batch_hull(pair) for pair in pairwise(cones)], OpType.Add
    )


def around(part: Manifold, petal: Petal) -> Manifold:
    """``part``, drawn along +x, on every petal of a tier."""
    return Manifold.batch_boolean(
        [part.rotate((0, 0, a)) for a in petal_angles(petal)], OpType.Add
    )


def build_midribs(thickness: float | None = None) -> Manifold:
    """The midribs of both tiers; those of the outer petals end at the inner ones."""
    inner = around(build_petal(INNER), INNER)
    return (
        around(midrib_tool(OUTER, thickness), OUTER)
        - inner
        + around(midrib_tool(INNER, thickness), INNER)
    )


def pocket_cut() -> Manifold:
    return Manifold.cylinder(
        20, lip_radius() + BASE_POCKET_PLAY, circular_segments=128
    ).translate((0, 0, BASE_THICKNESS - BASE_POCKET_DEPTH))


def build_petals() -> Manifold:
    """The solid middle and the two tiers of petals, without any detail."""
    heart = Manifold.cylinder(BASE_THICKNESS, BASE_HEART, circular_segments=128)
    return Manifold.batch_boolean(
        [
            heart,
            around(build_petal(OUTER), OUTER),
            around(build_petal(INNER), INNER),
        ],
        OpType.Add,
    )


def build_base() -> Manifold:
    """The blossom: two tiers of petals with midribs, the pocket for
    the mouth, the hole in the middle, a groove in the bottom from the hole to the back for
    the cable, the key that fills the notch of the mouth and the ring with its ribs."""
    blossom = build_petals() - build_midribs()
    hole = Manifold.cylinder(20, BASE_HOLE / 2, circular_segments=64).translate(
        (0, 0, -1)
    )
    width, depth = BASE_GROOVE
    groove = Manifold.cube((width, OUTER.length, depth + 1)).translate(
        (-width / 2, 0, -1)
    )
    cut = blossom - pocket_cut() - hole - groove
    return cut + build_key() + build_ring() + build_ribs()


def base_colors(base: Manifold) -> list[tuple[Manifold, tuple[int, int, int]]]:
    """The base plate in the colors of the preview: gold, with the midribs in the pink of
    the koi, to be drawn with an acrylic pen."""
    return [(base, GOLD), (build_midribs(FILL_THICK) - base, PINK)]


def centroid(part: Manifold) -> np.ndarray:
    """Center of mass of ``part`` as if it were solid."""
    mesh = part.to_mesh()
    v = mesh.vert_properties[:, :3].astype(float)
    a, b, c = (v[mesh.tri_verts[:, i]] for i in range(3))
    volume = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
    return (volume[:, None] * (a + b + c) / 4).sum(0) / volume.sum()


def check_key(body: Manifold, base: Manifold) -> None:
    """The key is narrower and lower than the notch, sits in it without touching the koi,
    stops the koi from turning and leaves enough material over the groove."""
    x0, _, _, x1, _, z1 = build_key().bounding_box()
    floor = BASE_THICKNESS - BASE_POCKET_DEPTH
    if (
        x1 - x0 > CABLE_GROOVE[0] - 2 * KEY_PLAY + 1e-6
        or z1 - floor > CABLE_GROOVE[1] - KEY_GAP + 1e-6
    ):
        raise ValueError("the key does not fit into the cable notch")
    seated = body.translate((0, 0, floor))
    if (base ^ seated - build_ribs()).volume() > 0.01:
        raise ValueError("the koi collides with the base plate")
    for angle in (-3.0, 3.0):
        if (build_key() ^ seated.rotate((0, 0, angle))).volume() < 0.1:
            raise ValueError("the key does not stop the koi from turning")
    width, depth = BASE_GROOVE
    start, end = BASE_HOLE / 2 + 1.0, OUTER.flat  # past the notch of the outer petals
    roof = Manifold.cube((width, end - start, MIN_MATERIAL - 0.01)).translate(
        (-width / 2, start, depth)
    )
    if (roof - base).volume() > 0.01:
        raise ValueError("the groove leaves too little of the plate")


def edge_distance(foot: Manifold, point: np.ndarray) -> float:
    """Distance from ``point`` (x, y) to the nearest edge of the support polygon, the hull
    of everything that touches the table: the line the stand tips over."""
    a = max(foot.slice(0.05).hull().to_polygons(), key=len)  # counterclockwise
    d = np.roll(a, -1, axis=0) - a
    p = point - a
    return ((d[:, 0] * p[:, 1] - d[:, 1] * p[:, 0]) / np.hypot(*d.T)).min()


def tip_angles(
    parts: dict[str, Manifold], pegs: float, base: Manifold | None
) -> dict[float, float]:
    """Tip angle in degrees of the stand for each mass on top, without or with the base:
    atan(distance from the balance point to the edge of the support / its height)."""
    lift = 0.0 if base is None else BASE_THICKNESS - BASE_POCKET_DEPTH
    items = [(p, centroid(p) + np.array([0, 0, lift])) for p in parts.values()]
    items = [(material_grams([p]), c) for p, c in items]
    items.append((pegs, np.array([0.0, 0.0, HEIGHT + lift])))
    if base is not None:
        items.append((material_grams([base]), centroid(base)))
    result = {}
    foot = parts["body"] if base is None else base
    for top in TOP_MASS:
        everything = [*items, (top, np.array([0.0, 0.0, HEIGHT + TOP_HEIGHT + lift]))]
        mass = sum(m for m, _ in everything)
        com = sum(m * c for m, c in everything) / mass
        edge = edge_distance(foot, com[:2])
        result[top] = math.degrees(math.atan2(edge, com[2]))
    return result


def eye_frame() -> np.ndarray:
    """From the right eye's own frame (+z out of the head) onto the head."""
    p, n, t = frame(body_point, -90 + EYE_U, EYE_Z)
    return np.vstack([np.column_stack([t, np.cross(n, t), n, p]), [0, 0, 0, 1]])


def build_eye(blank: Manifold, pockets: Manifold) -> tuple[Manifold, Manifold]:
    """The right eye in its own frame, and the fill of its stamps (preview only). The back
    is the pocket floor: the disc is what the head leaves free in the round pocket, up to
    the flat front. Stamps: one round pupil with a highlight island, with 45 degree walls and flat floors."""
    head = (outer_tube() - pockets).transform(np.linalg.inv(eye_frame())[:3].tolist())
    disc = Manifold.cylinder(EYE_PROUD + 4.5, EYE_SIZE / 2, EYE_SIZE / 2, 96)
    disc = disc.translate((0, 0, -4.5)) - head
    r = EYE_HOLE / 2
    profile = CrossSection(
        [[(0, 0), (r - PIN_CHAMFER, 0), (r, PIN_CHAMFER), (r, 4.0), (0, 4.0)]]
    )
    pin = Manifold.revolve(profile, 24).translate((0, 0, -EYE_DEPTH - PIN_LENGTH))
    floor = EYE_PROUD - EYE_STAMP
    px, py, pr = EYE_PUPIL
    hx, hy, hr = EYE_HIGHLIGHT
    pupil = Manifold.cylinder(2.0, pr - EYE_STAMP, pr - EYE_STAMP + 2, 96)
    island = Manifold.cylinder(2.0, hr + EYE_STAMP, hr + EYE_STAMP - 2, 48)
    cut = pupil.translate((px, py, floor)) - island.translate((hx, hy, floor))
    recess = disc ^ cut
    return disc - cut + pin, recess ^ recess.translate((0, 0, FILL_THICK - EYE_STAMP))


def shade_preview() -> Manifold:
    """The lampshade as a thin-walled bell over the connector (preview only)."""
    r_top, r_rim, height, wall, lift = SHADE
    z, top = HEIGHT + lift, HEIGHT + lift + height
    profile = [(r_rim - wall, z), (r_rim, z), (r_top, top), (0, top), (0, top - wall)]
    return Manifold.revolve(CrossSection([[*profile, (r_top - wall, top - wall)]]), 96)


def body_fills(blank: Manifold, stamps: Manifold, rays: Manifold) -> Manifold:
    """A thin film on the floor of each stamp in the body and the fins, not on its walls."""
    shrunk = revolved(
        [(0, 0), *[(radius(z) - STAMP_DEPTH + FILL_THICK, z) for z in zs(HEIGHT)]]
    )
    on_body = (stamps ^ outer_tube()) ^ shrunk
    _, n, _ = frame(fin_surface, 12.0, 72.0)  # the rays' faces are nearly flat
    fin_right = rays ^ blank ^ Manifold.cube((50, 50, 150)).translate((0, -25, 0))
    fin_right = fin_right ^ fin_right.translate(tuple((FILL_THICK - RAY_DEPTH) * n))
    return on_body + fin_right + fin_right.mirror((1, 0, 0))


def check_assembly(parts: dict[str, Manifold], shade: Manifold) -> dict[str, float]:
    """No two parts overlap (and none the shade); returns the clearance to the shade."""
    names = list(parts)
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            overlap = (parts[a] ^ parts[b]).volume()
            if overlap > MIN_PIECE_VOLUME:
                raise ValueError(f"the {a} and the {b} overlap by {overlap:.1f} mm3")
    gaps = {name: part.min_gap(shade, 100.0) for name, part in parts.items()}
    fins = fin() + fin().mirror((1, 0, 0))
    gaps["fins"] = fins.min_gap(shade, 100.0)
    if min(gaps.values()) < MIN_CLEARANCE:
        raise ValueError(f"the shade is too close: {gaps}")
    return gaps


def main() -> None:
    started = time.time()
    body, blank, stamps, pockets, rays = build_body()
    built = time.time() - started
    connector = connector_preview(HEIGHT)
    z, area, wall, pocket = check(body, connector, stamps, pockets)
    eye, eye_fill = build_eye(blank, pockets)
    m = eye_frame()[:3].tolist()
    left = lambda part: part.mirror((1, 0, 0))  # noqa: E731
    eyes = {"eye-right": eye.transform(m), "eye-left": left(eye.transform(m))}
    parts = {"body": body, **eyes}
    shade = shade_preview()
    gaps = check_assembly(parts, shade)
    check_connector(parts, connector, MIN_PIECE_VOLUME)
    fills = body_fills(blank, stamps, rays)
    base = build_base()
    lift = BASE_THICKNESS - BASE_POCKET_DEPTH
    for name, part in parts.items():
        overlap = (base ^ part.translate((0, 0, lift))) - build_ribs()
        if overlap.volume() > MIN_PIECE_VOLUME:
            raise ValueError(f"the {name} overlaps the base plate")
    check_key(body, base)
    check_ring(body, base)
    check_insert(body, base)
    pegs = 2 * material_grams([build_peg()])  # two pegs, in the top of the stand
    tips = {False: tip_angles(parts, pegs, None), True: tip_angles(parts, pegs, base)}
    if tips[True][TOP_MASS[0]] < PENGUIN_TIP:
        raise ValueError(f"the base plate tips at {tips[True]} degrees")
    both = lambda part: part.transform(m) + left(part.transform(m))  # noqa: E731
    layers = [
        (body, PINK),
        *[(e, WHITE) for e in eyes.values()],
        (fills, WHITE),
        (both(eye_fill), DARK),
    ]
    # The preview shows the lamp on its optional water lily.
    raised = lambda items: [(p.translate((0, 0, lift)), c) for p, c in items]  # noqa: E731
    on_base = [*raised(layers), *base_colors(base)]
    write_colored_stl(on_base, COMBINED_OUTPUT, "combined")
    write_colored_stl(
        [
            *on_base,
            *raised([(connector, CONNECTOR_GREY), (shade, SHADE_GREY)]),
        ],
        PREVIEW_OUTPUT,
        "preview-with-connector",
    )
    on_bed = lambda part: part.translate((0, 0, -part.bounding_box()[2]))  # noqa: E731
    printed = [on_bed(eye.rotate((180, 0, 0))), on_bed(left(eye).rotate((180, 0, 0)))]
    peg = build_peg().rotate((90, 0, 0))
    peg = peg.translate((0, 0, -peg.bounding_box()[2]))
    worst = {}
    peg = on_bed(build_peg().rotate((90, 0, 0)))
    for name, part in zip(
        ("body", "eye-right", "eye-left", "peg"), [body, *printed, peg], strict=True
    ):
        assert_printable(part)
        worst[name] = assert_supported(part)
    plate = layout_on_plate([body, *printed, peg, peg], PLATE_GAP)
    assert_printable(plate)
    x0, y0, _, x1, y1, _ = plate.bounding_box()
    if x1 - x0 > 220 or y1 - y0 > 220:
        raise ValueError("the print plate is larger than 220 x 220 mm")
    write_stl(plate, PLATE_OUTPUT, "koi-lamp")
    assert_printable(base)
    worst["base plate"] = assert_supported(base)
    write_stl(base, BASE_OUTPUT, "koi-lamp base plate")
    insert = on_bed(build_insert().rotate((180, 0, 0)))
    spacer = build_spacer()
    spacer = spacer.translate((-spacer.bounding_box()[0], 0, 0))
    for name, part in (("ring insert", insert), ("spacer", spacer)):
        assert_printable(part)
        worst[name] = assert_supported(part)
    inserts = layout_on_plate([insert, *[spacer] * len(SPACER_ANGLES)], PLATE_GAP)
    assert_printable(inserts)
    write_stl(inserts, INSERT_OUTPUT, "koi-lamp ring insert")
    x0, y0, z0, x1, y1, z1 = body.bounding_box()
    print(f"body {x1 - x0:.1f} x {y1 - y0:.1f} x {z1 - z0:.1f} mm")
    print(f"footprint {2 * lip_radius():.1f} mm, top {2 * radius(HEIGHT):.1f} mm")
    for name, (z, area) in worst.items():
        print(f"{name}: worst unsupported layer {area:.2f} mm2 at z = {z:.1f}")
    a, b, c, d, e, f = printed[0].bounding_box()
    print(f"eye {d - a:.1f} x {e - b:.1f} x {f - c:.1f} mm")
    print(
        "shade clearance: " + ", ".join(f"{n} {g:.1f}" for n, g in gaps.items()) + " mm"
    )
    print(
        f"thinnest wall under a stamp {wall:.2f} mm, under an eye pocket {pocket:.2f} mm; body built in {built:.1f} s"
    )
    x0, y0, _, x1, y1, _ = plate.bounding_box()
    print(f"print plate {x1 - x0:.0f} x {y1 - y0:.0f} mm")
    edges = support_edges(parts, ["body"], balance_point(parts, tuple(parts)))
    text = ", ".join(f"{side} {d:.1f}" for side, d in edges.items())
    print(f"balance point to the edge of the support: {text} mm")
    print(f"material about {material_grams([body, *printed, peg, peg]):.0f} g")
    x0, y0, z0, x1, y1, z1 = base.bounding_box()
    print(
        f"base plate {x1 - x0:.0f} x {y1 - y0:.0f} x {z1 - z0:.1f} mm, about {material_grams([base]):.0f} g"
    )
    print(
        f"locating ring: {RING_CLEARANCE} mm clearance, {RIBS} ribs pressing {RIB_GRIP} mm"
    )
    x0, y0, _, x1, y1, _ = inserts.bounding_box()
    print(
        f"koi mouth inside {2 * MOUTH_RADIUS:.1f} mm, insert {2 * reach(build_ring(INSERT_CLEARANCE)):.1f} mm, over its ribs {2 * reach(insert):.1f} mm, pocket {2 * (lip_radius() + BASE_POCKET_PLAY):.1f} mm"
    )
    print(
        f"ring insert plate {x1 - x0:.0f} x {y1 - y0:.0f} mm: ring {material_grams([insert]):.1f} g, {len(SPACER_ANGLES)} spacers {len(SPACER_ANGLES) * material_grams([spacer]):.1f} g"
    )
    for top in TOP_MASS:
        print(
            f"tip angle with {top:.0f} g on top: {tips[False][top]:.1f} degrees without, {tips[True][top]:.1f} with the base plate"
        )


if __name__ == "__main__":
    main()
