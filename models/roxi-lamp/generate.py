"""Roxi, the red one-eyed plush monster, as the stand of a table lamp.

Run from the repository root: ``python models/roxi-lamp/generate.py``.
All dimensions are in millimeters. Roxi faces -Y and sits on Z = 0.

Roxi is one soft block for head and body, rounded at the bottom like an olive, with two
stubby legs pointing forward. The lampshade sits on top of its head: a "Loopy Lamp"
connector stands on the flat head top, with the middle of its hub on the Y axis origin.
Two D-shaped holes in the head top take its pegs and a cable channel runs straight down
through the body to the underside, where a groove leads the cable of the USB LED kit out
at the back.

The mouth and the crossed eye are engraved to be colored with a pen. The round pocket
on Roxi's right (the left in a front view) and the slot below the mouth take the eye and
the tongue; the 3 mm holes in the sides take the pins of the ears and arms.
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

import numpy as np
from manifold3d import CrossSection, JoinType, Manifold
from stlkit import (
    assert_printable,
    assert_supported,
    layout_on_plate,
    write_colored_stl,
    write_stl,
)
from stlkit.lamps import (
    CABLE_GROOVE,
    HOLE_DEPTH,
    balance_point,
    build_peg,
    channel_profile,
    check_connector,
    connector_preview,
    hole_radius,
    material_grams,
    peg_holes,
    side_hole,
    support_edges,
)

MIN_PIECE_VOLUME = 1.0  # mm3; smaller pieces are numerical specks
ENGRAVE_STEP = 0.2  # layer height of the 45 degree walls of engravings and pockets

# Body: a pillow-like block, a little narrower at the top, with bulging sides. The
# sections are superellipses (big rounded corners, domed faces); the body is the hull
# of them. The front is then planed flat where the face is, so engravings are clean.
HEIGHT = 110.0  # table to head top
WIDTH_TOP, WIDTH_BELLY = 42.0, 44.0  # half widths at the top and the widest
DEPTH_TOP, DEPTH_BELLY = 28.5, 31.0  # half depths
BELLY_SHAPE = 0.8  # below 1 moves the widest part down, to about 46 mm
SQUARENESS = 4.5  # exponent of the superellipse: 2 is an ellipse, higher is boxier
TOP_ROUND = (
    13.0,
    8.0,
    9.0,
)  # head top edge: inset in x, in y and height; flat 58 x 46 mm
# The underside rounds off like an olive (more to the sides than front to back): an
# arc that turns into a 45 degree chamfer at the bottom, so it prints without supports.
BOTTOM_ROUND = (24.0, 10.0)  # x and y radius of the arc
SECTION_PITCH = 5.0
FACE_Y = 29.8  # the face is a flat plane this far in front of the middle at FACE_Z
FACE_Z = 80.0
FACE_LEAN = 2.5  # degrees the face leans back going up, as the front of the head curves

# Legs: two plush stubs (half ellipsoids) at the bottom front, forward of the body.
LEG_X = 21.0  # of the middle of a leg
LEG_CENTER_Y = -30.0
LEG_RADII = (12.5, 17.0, 17.0)  # x, y and height

# Face (x to the right in a front view, z up).
MOUTH_Z = 71.0  # 40% down from the head top
MOUTH_HALF = 29.0
MOUTH_LIFT = 1.4  # the ends of the mouth are this much higher than the middle
STROKE = 2.4  # width of an engraved line at the surface; 0.8 mm at the bottom
ENGRAVE_DEPTH = 0.8
CROSS_EYE = (16.0, 90.0, 8.5)  # x, z of the middle and half size of the X
OPEN_EYE = (-17.0, 90.0)  # x, z of the middle of the eye pocket
EYE_POCKET_RADIUS = 14.0
EYE_POCKET_DEPTH = 1.4
TONGUE_SLOT = (4.4, 60.0, 67.5)  # width, bottom z and top z of the slot
TONGUE_SLOT_DEPTH = 4.0

# Pin holes in the sides, 3 mm like the penguin's: (y, z) of each.
EAR_PINS = ((0.0, 76.0), (0.0, 66.0))
ARM_PINS = ((0.0, 46.0), (0.0, 34.0))

PLATE_GAP = 6.0
RED = (200, 40, 40)
CONNECTOR_GREY = (150, 150, 150)

DIRECTORY = Path(__file__).parent
COMBINED_OUTPUT = DIRECTORY / "combined.stl"
PLATE_OUTPUT = DIRECTORY / "roxi-lamp.stl"
PART_FILES = {"body": "part-body.stl", "peg": "part-peg.stl"}


def half_width(z: float) -> float:
    return WIDTH_TOP + (WIDTH_BELLY - WIDTH_TOP) * belly(z)


def half_depth(z: float) -> float:
    return DEPTH_TOP + (DEPTH_BELLY - DEPTH_TOP) * belly(z)


def belly(z: float) -> float:
    return math.sin(math.pi * (z / HEIGHT) ** BELLY_SHAPE)


def bottom_inset(z: float, r: float) -> float:
    """How far the underside is pulled in at height ``z``: a quarter circle of radius
    ``r`` that goes into a 45 degree chamfer where it gets steeper than that."""
    if z >= r:
        return 0.0
    steep = r * (1 - math.sqrt(0.5))  # where the arc is at 45 degrees
    if z < steep:
        return 2 * steep - z
    return r - math.sqrt(r * r - (r - z) ** 2)


def section_inset(z: float) -> tuple[float, float]:
    """How far the section at height ``z`` is pulled in (x, y) by the rounded edges."""
    ix = bottom_inset(z, BOTTOM_ROUND[0])
    iy = bottom_inset(z, BOTTOM_ROUND[1])
    rx, ry, rz = TOP_ROUND
    t = (z - (HEIGHT - rz)) / rz
    if t > 0:
        k = 1 - math.sqrt(max(1 - t * t, 0.0))
        ix, iy = ix + rx * k, iy + ry * k
    return ix, iy


def superellipse(half_x: float, half_y: float) -> CrossSection:
    t = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    e = 2 / SQUARENESS
    points = np.stack(
        [half_x * np.sign(c) * abs(c) ** e, half_y * np.sign(s) * abs(s) ** e], axis=1
    )
    return CrossSection([points])


def slab(shape: CrossSection, z: float) -> Manifold:
    return Manifold.extrude(shape, 0.01).translate((0, 0, z))


def body_shape() -> Manifold:
    """Head and body: the hull of superellipses that bulge in the middle."""
    rz = TOP_ROUND[2]
    heights = np.unique(
        np.concatenate(
            [
                np.arange(0.0, HEIGHT, SECTION_PITCH),
                np.linspace(0.0, BOTTOM_ROUND[0], 16),
                HEIGHT - rz + rz * np.sin(np.linspace(0, np.pi / 2, 9)),
            ]
        )
    )
    slabs = []
    for z in heights:
        z = min(float(z), HEIGHT - 0.01)
        ix, iy = section_inset(z)
        shape = superellipse(half_width(z) - ix, half_depth(z) - iy)
        slabs.append(slab(shape, z))
    return Manifold.batch_hull(slabs)


def leg(sign: int) -> Manifold:
    rx, ry, rz = LEG_RADII
    dome = Manifold.sphere(1.0, 96).scale((rx, ry, rz))
    return dome.translate((sign * LEG_X, LEG_CENTER_Y, 0))


def prism_y(shape: CrossSection) -> Manifold:
    """A 2D shape in (x, z) extruded through everything along Y."""
    return Manifold.extrude(shape, 200.0).rotate((90, 0, 0)).translate((0, 100, 0))


def stroke(points: list[tuple[float, float]]) -> CrossSection:
    """A line of width STROKE with round ends through the points."""
    dots = [CrossSection.circle(STROKE / 2, 24).translate(p) for p in points]
    return CrossSection.batch_boolean(
        [CrossSection.batch_hull(dots[i : i + 2]) for i in range(len(dots) - 1)], 0
    )


def mouth_outline() -> CrossSection:
    xs = np.linspace(-MOUTH_HALF, MOUTH_HALF, 24)
    return stroke([(x, MOUTH_Z + MOUTH_LIFT * (x / MOUTH_HALF) ** 2) for x in xs])


def cross_outline() -> CrossSection:
    x, z, r = CROSS_EYE
    return stroke([(x - r, z + r), (x + r, z - r)]) + stroke(
        [(x - r, z - r), (x + r, z + r)]
    )


def on_face(shape: Manifold) -> Manifold:
    """Move a cutter drawn on the vertical plane y = -FACE_Y onto the leaning face."""
    shape = shape.translate((0, 0, -FACE_Z)).rotate((-FACE_LEAN, 0, 0))
    return shape.translate((0, 0, FACE_Z))


def carve(outline: CrossSection, depth: float) -> Manifold:
    """What a recess of ``depth`` into the flat face removes, with 45 degree walls.

    Each ENGRAVE_STEP deeper, the outline shrinks by ENGRAVE_STEP, so the walls need
    no support when printing upright. The floor is flat.
    """
    cuts = []
    for k in range(round(depth / ENGRAVE_STEP)):
        shape = outline.offset(-ENGRAVE_STEP * k, JoinType.Miter)
        floor = -FACE_Y + ENGRAVE_STEP * (k + 1)
        room = Manifold.cube((300, 100 + floor, 300), center=False)
        cuts.append(prism_y(shape) ^ room.translate((-150, -100, -100)))
    return on_face(Manifold.batch_boolean(cuts, 0))


def eye_clip_hole() -> Manifold:
    """Hole going into the body from the floor of the eye pocket."""
    x, z = OPEN_EYE
    y = -FACE_Y + EYE_POCKET_DEPTH - 1
    cylinder = Manifold.cylinder(HOLE_DEPTH + 1, hole_radius(), circular_segments=32)
    return on_face(cylinder.rotate((-90, 0, 0)).translate((x, y, z)))


def tongue_slot() -> Manifold:
    width, z0, z1 = TONGUE_SLOT
    y = -FACE_Y - 1
    slot = Manifold.cube((width, TONGUE_SLOT_DEPTH + 1, z1 - z0), center=False)
    return on_face(slot.translate((-width / 2, y, z0)))


def pin_holes() -> Manifold:
    """3 mm holes in the sides for the pins of the ears and arms."""
    holes = []
    for sign in (-1, 1):
        spots = [*EAR_PINS, *ARM_PINS]
        for y, z in spots:
            hole = side_hole(y, z, -half_width(z) - 1, HOLE_DEPTH + 1)
            holes.append(hole.mirror((1, 0, 0)) if sign > 0 else hole)
    return Manifold.batch_boolean(holes, 0)


def cable_channel() -> Manifold:
    """Straight through the body from the head top to the underside."""
    return Manifold.extrude(channel_profile(), HEIGHT + 2).translate((0, 0, -1))


def cable_groove() -> Manifold:
    """A slot in the underside from the channel to the back, for the cable to lie in.

    Its flat roof is only CABLE_GROOVE[0] wide, a bridge short enough to print.
    """
    width, height = CABLE_GROOVE
    slot = Manifold.cube((width, 100.0, height), center=False)
    return slot.translate((-width / 2, 0, 0))


def build_body() -> Manifold:
    plane = Manifold.cube((300, 100, 300), center=False)
    smooth = body_shape() - on_face(plane.translate((-150, -FACE_Y - 100, -100)))
    body = smooth + leg(-1) + leg(1)
    body = body ^ Manifold.cube((300, 300, HEIGHT), center=False).translate(
        (-150, -150, 0)
    )
    eye = CrossSection.circle(EYE_POCKET_RADIUS, 96).translate(OPEN_EYE)
    engravings = carve(mouth_outline() + cross_outline(), ENGRAVE_DEPTH)
    pocket = carve(eye, EYE_POCKET_DEPTH)
    return (
        body
        - engravings
        - pocket
        - eye_clip_hole()
        - tongue_slot()
        - pin_holes()
        - cable_channel()
        - cable_groove()
        - peg_holes(HEIGHT)
    )


def without_specks(part: Manifold) -> Manifold:
    """Drop the zero-volume slivers that the engraving cuts leave on the surface."""
    pieces = [p for p in part.decompose() if p.volume() > MIN_PIECE_VOLUME]
    return Manifold.compose(pieces)


def build() -> dict[str, Manifold]:
    return {"body": without_specks(build_body())}


def on_bed(part: Manifold) -> Manifold:
    return part.translate((0, 0, -part.bounding_box()[2]))


def print_orientation(parts: dict[str, Manifold]) -> dict[str, Manifold]:
    """Each part as it prints: the body upright, the peg on its flat side."""
    return {
        "body": parts["body"],
        "peg": on_bed(build_peg().rotate((90, 0, 0))),
    }


def check(parts: dict[str, Manifold]) -> None:
    for name, part in parts.items():
        if len(part.decompose()) != 1:
            raise ValueError(f"the {name} must be one connected solid")
    for name, part in print_orientation(parts).items():
        assert_printable(part)
        z, area = assert_supported(part)
        print(
            f"{name}: printable, worst unsupported layer {area:.2f} mm2 at z = {z:.1f}"
        )


def main() -> None:
    parts = build()
    check(parts)
    write_colored_stl([(parts["body"], RED)], COMBINED_OUTPUT, "combined")
    check_connector(parts, connector_preview(HEIGHT), MIN_PIECE_VOLUME)
    printed = print_orientation(parts)
    plate = layout_on_plate([*printed.values(), printed["peg"]], PLATE_GAP)
    assert_printable(plate)
    write_stl(plate, PLATE_OUTPUT, "roxi-lamp")
    for name, part in printed.items():
        write_stl(part, DIRECTORY / PART_FILES[name], f"roxi-lamp {name}")
    x0, y0, z0, x1, y1, z1 = parts["body"].bounding_box()
    print(f"body size {x1 - x0:.1f} x {y1 - y0:.1f} x {z1 - z0:.1f} mm")
    point = balance_point(parts, ("body",))
    edges = support_edges(parts, ["body"], point)
    text = ", ".join(f"{side} {d:.1f}" for side, d in edges.items())
    print(f"balance point to the edge of the support: {text} mm")
    pegs = [build_peg()] * 2
    print(f"material about {material_grams([*parts.values(), *pegs]):.0f} g")


if __name__ == "__main__":
    main()
