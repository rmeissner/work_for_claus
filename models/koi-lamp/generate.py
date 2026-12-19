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

The body is a surface of revolution, ``radius(z)``, so that later phases can lay stamps
along it.
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from manifold3d import CrossSection, JoinType, Manifold, OpType
from stlkit import assert_printable, assert_supported, layout_on_plate, write_stl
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

DIRECTORY = Path(__file__).parent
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

    def bend(v: tuple[float, float, float]) -> tuple[float, float, float]:
        s, t, z = v
        r = radius(z)
        angle = math.radians(FIN_ANGLE) + s / r
        out = r - FIN_SINK - t + FIN_LIFT * max(s, 0.0)
        return out * math.cos(angle), out * math.sin(angle), z

    return plate.refine(10).warp(bend)


def lamp_connection() -> Manifold:
    """What is cut into the top: the peg holes, the cable hole and the notch in the lip."""
    hole = Manifold.extrude(channel_profile(), 60.0).translate((0, 0, HEIGHT - 59.0))
    width, height = CABLE_GROOVE
    notch = Manifold.cube((width, WALL + LIP_OUT + 8.0, height + 1.0)).translate(
        (-width / 2, NECK_RADIUS - WALL - 4.0, -1.0)
    )
    return hole + peg_holes(HEIGHT) + notch


def build_body() -> Manifold:
    shell = outer_tube() - cavity()
    body = Manifold.batch_boolean([shell, lip(), fin(), fin().mirror((1, 0, 0))], 0)
    return body - lamp_connection()


def check(body: Manifold, connector: Manifold) -> tuple[float, float]:
    if len(body.decompose()) != 1:
        raise ValueError("the body must be one connected solid")
    poke = (fin() ^ cavity()).volume()
    if poke > MIN_PIECE_VOLUME:
        raise ValueError(f"a fin reaches {poke:.1f} mm3 into the hollow body")
    assert_printable(body)
    check_connector({"body": body}, connector, MIN_PIECE_VOLUME)
    return assert_supported(body)


def main() -> None:
    body = build_body()
    connector = connector_preview(HEIGHT)
    z, area = check(body, connector)
    peg = build_peg().rotate((90, 0, 0))
    peg = peg.translate((0, 0, -peg.bounding_box()[2]))
    plate = layout_on_plate([body, peg, peg], PLATE_GAP)
    assert_printable(plate)
    write_stl(plate, PLATE_OUTPUT, "koi-lamp")
    write_stl(body, BODY_OUTPUT, "koi-lamp body")
    write_stl(peg, PEG_OUTPUT, "koi-lamp peg")
    x0, y0, z0, x1, y1, z1 = body.bounding_box()
    print(f"body {x1 - x0:.1f} x {y1 - y0:.1f} x {z1 - z0:.1f} mm")
    print(f"footprint {2 * lip_radius():.1f} mm, top {2 * radius(HEIGHT):.1f} mm")
    print(f"printable, worst unsupported layer {area:.2f} mm2 at z = {z:.1f}")
    x0, y0, _, x1, y1, _ = plate.bounding_box()
    print(f"print plate {x1 - x0:.0f} x {y1 - y0:.0f} mm")
    parts = {"body": body}
    edges = support_edges(parts, ["body"], balance_point(parts, ("body",)))
    text = ", ".join(f"{side} {d:.1f}" for side, d in edges.items())
    print(f"balance point to the edge of the support: {text} mm")
    print(f"material about {material_grams([body, peg, peg]):.0f} g")


if __name__ == "__main__":
    main()
