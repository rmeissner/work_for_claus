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
CONNECTOR_GREY, SHADE_GREY = (150, 150, 150), (210, 210, 215)

DIRECTORY = Path(__file__).parent
EYE_OUTPUTS = (DIRECTORY / "part-eye-left.stl", DIRECTORY / "part-eye-right.stl")
COMBINED_OUTPUT = DIRECTORY / "combined.stl"
PREVIEW_OUTPUT = DIRECTORY / "preview-with-connector.stl"
BODY_OUTPUT = DIRECTORY / "part-body.stl"
PEG_OUTPUT = DIRECTORY / "part-peg.stl"
PLATE_OUTPUT = DIRECTORY / "koi-lamp.stl"
PLATE_GAP = 6.0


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

    def free(angle: float, z: float) -> bool:
        u = abs((angle + 90 + 180) % 360 - 180)
        behind = u > np.interp(z, gill_z, gill_u) + 4.0  # about 2 mm clear of the line
        return (
            z <= SCALE_TOP
            and (z >= HEAD_TOP or behind)
            and not near_fin(angle, z, outline)
        )

    strokes, row, z = [], 0, GILL[0][1] + 8.0
    while z < SCALE_TOP:
        a = (
            math.pi * radius(z) / SCALES_PER_ROW * SCALE_FILL
        )  # half the width of a scale
        for k in range(SCALES_PER_ROW):
            centre = 360 * (k + 0.5 * (row % 2)) / SCALES_PER_ROW
            path = []
            for phi in np.linspace(*SCALE_SPAN, 7):
                c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
                zz = z + a * s
                path.append((centre + math.degrees(a * c / radius(zz)), zz))
            if all(free(*pt) for pt in path):
                strokes += stamp(path, body_point)
        z += 0.8 * a  # the tips of a row reach the bottoms of the next
        row += 1
    return strokes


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
        [*lip, *scale_strokes(), *both(right)],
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
    both = lambda part: part.transform(m) + left(part.transform(m))  # noqa: E731
    layers = [
        (body, PINK),
        *[(e, WHITE) for e in eyes.values()],
        (fills, WHITE),
        (both(eye_fill), DARK),
    ]
    write_colored_stl(layers, COMBINED_OUTPUT, "combined")
    write_colored_stl(
        [*layers, (connector, CONNECTOR_GREY), (shade, SHADE_GREY)],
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
    write_stl(body, BODY_OUTPUT, "koi-lamp body")
    write_stl(printed[1], EYE_OUTPUTS[0], "koi-lamp eye left")
    write_stl(printed[0], EYE_OUTPUTS[1], "koi-lamp eye right")
    write_stl(peg, PEG_OUTPUT, "koi-lamp peg")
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


if __name__ == "__main__":
    main()
