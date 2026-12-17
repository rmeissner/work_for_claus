"""Roxi, the red one-eyed plush monster, as the stand of a table lamp.

Run from the repository root: ``python models/roxi-lamp/generate.py``.
All dimensions are in millimeters. Roxi faces -Y and sits on Z = 0.

Roxi is one soft block for head and body, rounded at the bottom like an olive, with two
stubby legs pointing forward. The lampshade sits on top of his head: a "Loopy Lamp"
connector stands on the flat head top, with the middle of its hub on the Y axis origin.
Two D-shaped holes in the head top take its pegs and a cable channel runs straight down
through the body to the underside, where a groove leads the cable of the USB LED kit out
at the back.

The mouth and the crossed eye are engraved to be colored with a pen. The round pocket
on Roxi's right (the left in a front view) and the slot below the mouth take the eye and
the tongue; the 3 mm holes in the sides take the pins of the ears and arms.

The eye (with its pin), the tongue, the two ears and the two arms are separate parts
that are glued on. The lampshade hangs over the head like a bell and hides everything
above its rim, 15 mm below the connector: the ears are soft clubs cut off at the head
top and glued to the side of the head with their bulky end only; the arms are one soft
tube each, thicker at the hand, and both hang down. Ears and arms print without
supports: the ears standing on their bulky end, the arms lying on their flat inner side.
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
    PIN_LENGTH,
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

LAYER = 0.2  # layer height of the prints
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

# Attached parts. The eye is a flat disc that fills its pocket with a clearance and stands
# proud; the pupil and the outline are engraved for the pen. It has its pin on the back
# and prints face down on the bed, so the engravings open towards the bed.
FIT = 0.15  # clearance of the eye in its pocket, glue gap of ears and arms
EYE_RIM_RADIUS = EYE_POCKET_RADIUS - FIT
EYE_PROUD = 2.0  # of the flat front over the face
EYE_PUPIL = (
    3.0,
    -0.5,
    2.3,
)  # x, y offset to the middle of the face, radius at the floor
EYE_RING = (12.2, 0.4)  # radius of the engraved outline, half width at the floor
EYE_ENGRAVE = 0.7
# Pins: the holes in the body are 3.4 mm (shared with the penguin). The pins are as thick
# as those holes, so that the printed holes (a little undersize) grip them; the holes in
# the arms are 3.3 mm, an interference of 0.1 mm. The pin of the eye is part of the eye.
PIN_DIAMETER = 3.4
ARM_HOLE_DIAMETER = 3.3
LOOSE_PIN_LENGTH = 5.0  # 3 mm into the body hole and 2 mm into the arm
PIN_CHAMFER = 0.4
BLACK_SINK = 0.15  # the black fill of the preview ends this far below the surface

TONGUE_SIZE = (11.0, 58.0, 69.8)  # width, bottom z and top z, just below the mouth line
TONGUE_THICKNESS = 1.8
TONGUE_KEY = (TONGUE_SLOT[0] - 0.3, 60.15, 67.35, TONGUE_SLOT_DEPTH - 0.2)

# Ears and arms are soft tubes drawn as chains of ellipsoids in one plane, on the left
# side (x < 0); the right ones are mirrored. A point is (x, z, x radius, y radius,
# z radius, shift to the front). The ear is a club: it starts thin under the shade, at
# the head top (cut off there), arches out and comes back in, and its bulky end is
# glued to the side of the head. The arm is one tube that gets thicker towards the hand.
EAR = (
    (54.0, 110.0, 6.5, 5.5, 6.5, 0),
    (58.0, 103.0, 7.5, 6.4, 7.5, 0),
    (60.0, 93.0, 9.0, 7.7, 9.0, 0),
    (58.0, 82.0, 11.0, 9.4, 11.0, 0),
    (52.5, 71.0, 13.0, 11.0, 13.0, 0),
)
ARM_HOLE_DEPTH = 2.5  # of the holes for the pins in the flat inner face of the arms
# The shade: radius at the top and at the rim, height, wall, and the rim's height over
# the head top (it hangs 15 mm below the connector's base).
SHADE = (33.0, 75.0, 90.0, 1.2, -15.0)
MIN_CLEARANCE = 3.0  # of the ears from the connector, the shade and the arms

PLATE_GAP = 6.0
RED = (200, 40, 40)
WHITE = (245, 245, 240)
PINK = (255, 170, 180)
BLACK = (32, 32, 38)
CONNECTOR_GREY = (150, 150, 150)
SHADE_GREY = (210, 210, 215)

DIRECTORY = Path(__file__).parent
COMBINED_OUTPUT = DIRECTORY / "combined.stl"
PREVIEW_OUTPUT = DIRECTORY / "preview-with-connector.stl"
PLATE_OUTPUT = DIRECTORY / "roxi-lamp.stl"
PART_FILES = {
    "body": "part-body.stl",
    "eye": "part-eye.stl",
    "pin": "part-pin.stl",
    "tongue": "part-tongue.stl",
    "ear-left": "part-ear-left.stl",
    "ear-right": "part-ear-right.stl",
    "arm-left": "part-arm-left.stl",
    "arm-right": "part-arm-right.stl",
    "peg": "part-peg.stl",
}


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


def side_x(z: float) -> float:
    """Where the side of the body is at height ``z``, in the middle of the side."""
    return half_width(z) - section_inset(z)[0]


def body_shape(grow: float = 0.0) -> Manifold:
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
        shape = superellipse(half_width(z) - ix + grow, half_depth(z) - iy + grow)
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
    body = build_body_unengraved()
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


def build_body_unengraved() -> Manifold:
    """The body before the engravings, pockets and holes are cut."""
    plane = Manifold.cube((300, 100, 300), center=False)
    smooth = body_shape() - on_face(plane.translate((-150, -FACE_Y - 100, -100)))
    body = smooth + leg(-1) + leg(1)
    return body ^ Manifold.cube((300, 300, HEIGHT), center=False).translate(
        (-150, -150, 0)
    )


def smooth(points: tuple, step: float = 2.5) -> list[tuple]:
    """Points along the Catmull-Rom curve through ``points``, about ``step`` apart."""
    p = np.array(points, dtype=float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1 : i + 3]
        n = max(2, round(float(np.linalg.norm(c[:2] - b[:2])) / step))
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(
                0.5
                * (
                    2 * b
                    + (c - a) * t
                    + (2 * a - 5 * b + 4 * c - d) * t**2
                    + (3 * b - a - 3 * c + d) * t**3
                )
            )
    return [*out, p[-2]]


def tube(*chains: tuple) -> Manifold:
    """The hull of each pair of neighbouring ellipsoids along the chains, joined."""
    unit = Manifold.sphere(1.0, 48)
    hulls = []
    for chain in chains:
        blobs = [
            unit.scale((rx, ry, rz)).translate((-x, y, z))
            for x, z, rx, ry, rz, y in smooth(chain)
        ]
        hulls += [Manifold.batch_hull(blobs[i : i + 2]) for i in range(len(blobs) - 1)]
    return Manifold.batch_boolean(hulls, 0)


def ear_part(grown: Manifold) -> Manifold:
    """An ear on the left. It is cut by the body (inner face follows it) and flat at the
    head top, where the shade hides it. It prints standing on its bulky end, flat cut,
    with the pins pointing sideways, their 45 degree V down. The cut is at a height where
    the pin tips fall just above a layer boundary: the printed pin then starts with a
    sliver that the part itself holds."""
    pin_zs = [z for _, z in EAR_PINS]
    z, rz = min((b[1], b[4]) for b in EAR)
    flat = z - rz * math.cos(math.radians(45))
    tip = min(pin_zs) - PIN_DIAMETER / 2 - 0.08
    bottom = tip - LAYER * math.ceil((tip - flat) / LAYER)
    cutter = Manifold.cube((300, 300, HEIGHT - bottom), center=False)
    shape = (tube(EAR) - grown) ^ cutter.translate((-150, -150, bottom))
    pins = []
    for pin_z in pin_zs:
        profile = pin_profile().translate((0.0, pin_z))
        pin = Manifold.extrude(profile, PIN_LENGTH + 1).rotate((90, 0, 90))
        pins.append(pin.translate((-(side_x(pin_z) + FIT) - 1, 0, 0)))
    return shape + Manifold.batch_boolean(pins, 0)


def pin_profile() -> CrossSection:
    """Cross-section of an ear pin lying sideways: round on top, a 45 degree V below
    (like the shared one of the penguin, but with this lamp's thicker pin)."""
    r = PIN_DIAMETER / 2
    wedge = CrossSection(
        [[(0, -r), (2 * r, r), (2 * r, 2 * r), (-2 * r, 2 * r), (-2 * r, r)]]
    )
    return CrossSection.circle(r, 32) ^ wedge


def arm_part() -> Manifold:
    """The left arm: one tube that is slim at the shoulder and thick at the hand, hanging
    down. The side facing the body is flat, a glue gap away from the body, with two holes
    for pins; the arm prints lying on that face. The right arm is its mirror image."""
    pin_zs = [z for _, z in ARM_PINS]
    shape = (
        (50, 2.0, 5.8, 0),
        (40, 2.5, 6.8, 0),
        (30, 3.0, 8.0, -1.5),
        (20, 3.5, 9.5, -3),
    )
    zs = np.linspace(
        min(z - r for z, _, r, _ in shape), max(z + r for z, _, r, _ in shape), 40
    )
    plane = max(side_x(float(z)) for z in zs) + FIT
    chain = tuple((plane + out, z, r, r, r, y) for z, out, r, y in shape)
    keep = Manifold.cube((300, 300, 300), center=False).translate(
        (-plane - 300, -150, -100)
    )
    holes = []
    for pin_z in pin_zs:
        hole = Manifold.cylinder(
            ARM_HOLE_DEPTH + 1, ARM_HOLE_DIAMETER / 2, circular_segments=32
        )
        holes.append(hole.rotate((0, -90, 0)).translate((-plane + 1, 0, pin_z)))
    return (tube(chain) ^ keep) - Manifold.batch_boolean(holes, 0)


def mirrored(part: Manifold) -> Manifold:
    return part.mirror((1, 0, 0))


def eye_profile() -> CrossSection:
    """The eye seen from the side, in (radius, height): back on 0, the flat front up."""
    floor = EYE_RIM_RADIUS - EYE_POCKET_DEPTH
    top = EYE_POCKET_DEPTH + EYE_PROUD
    return CrossSection(
        [
            [
                (0, 0),
                (floor, 0),
                (EYE_RIM_RADIUS, EYE_POCKET_DEPTH),
                (EYE_RIM_RADIUS, top),
                (0, top),
            ]
        ]
    )


def eye_engraving() -> Manifold:
    """What the pupil and the outline remove from the eye's front: 45 degree walls, flat
    floor. The floors are EYE_ENGRAVE below the front, far from the back."""
    top = EYE_POCKET_DEPTH + EYE_PROUD
    floor = top - EYE_ENGRAVE
    px, pz, radius = EYE_PUPIL
    pupil = Manifold.cylinder(2.0, radius, radius + 2.0, 48).translate((px, pz, floor))
    middle, half = EYE_RING
    ring = Manifold.revolve(
        CrossSection(
            [
                [
                    (middle - half, floor),
                    (middle + half, floor),
                    (middle + half + 2, floor + 2),
                    (middle - half - 2, floor + 2),
                ]
            ]
        ),
        96,
    )
    return pupil + ring


def eye_placed(part: Manifold, z: float = 0.0) -> Manifold:
    """From the eye's own frame (back on z = 0, front +z) onto the leaning face."""
    x, eye_z = OPEN_EYE
    part = part.translate((0, 0, z)).rotate((90, 0, 0))
    return on_face(part.translate((x, -FACE_Y + EYE_POCKET_DEPTH, eye_z)))


def tongue_shape() -> CrossSection:
    width, z0, z1 = TONGUE_SIZE
    round_end = CrossSection.circle(width / 2, 64).translate((0, z0 + width / 2))
    return CrossSection.batch_hull(
        [round_end, CrossSection.square((width, 1.0)).translate((-width / 2, z1 - 1))]
    )


def build_tongue() -> Manifold:
    """A tab on the face (back on y = -FACE_Y, front towards -Y) with a key into the slot."""
    shape, t = tongue_shape(), TONGUE_THICKNESS
    slab = Manifold.extrude(shape, 1.3)
    front = Manifold.extrude(shape.offset(-0.5, JoinType.Miter), 0.01).translate(
        (0, 0, t - 0.01)
    )
    width, z0, z1, depth = TONGUE_KEY
    key = Manifold.cube((width, z1 - z0, depth + 1), center=False)
    key = key.translate((-width / 2, z0, -depth))
    return Manifold.batch_boolean([Manifold.batch_hull([slab, front]), key], 0)


def tongue_placed(tongue: Manifold) -> Manifold:
    return on_face(tongue.rotate((90, 0, 0)).translate((0, -FACE_Y, 0)))


def build_pin(length: float, start: float = 0.0) -> Manifold:
    """A round pin along z from ``start`` to ``start + length`` with a chamfered tip."""
    r, h = PIN_DIAMETER / 2, length
    profile = CrossSection(
        [
            [
                (0, 0),
                (r - PIN_CHAMFER, 0),
                (r, PIN_CHAMFER),
                (r, h),
                (0, h),
            ]
        ]
    )
    return Manifold.revolve(profile, 32).translate((0, 0, start))


def build_eye() -> tuple[Manifold, Manifold]:
    """The white eye with its engraved pupil and outline, and the black fill of those.
    The pin on the back (pointing to -z) is part of the eye."""
    eye = Manifold.revolve(eye_profile(), 96)
    cut = eye_engraving()
    recess = eye ^ cut
    black = recess ^ recess.translate((0, 0, -BLACK_SINK))
    pin = build_pin(PIN_LENGTH + 1, -PIN_LENGTH).rotate((0, 0, 0))
    return eye - cut + pin, black


def build_attachments() -> dict[str, Manifold]:
    ear = ear_part(body_shape(FIT))
    eye, _ = build_eye()
    return {
        "eye": eye_placed(eye),
        "tongue": tongue_placed(build_tongue()),
        "ear-left": ear,
        "ear-right": mirrored(ear),
        "arm-left": arm_part(),
        "arm-right": mirrored(arm_part()),
    }


def body_black() -> Manifold:
    """The engraved lines of the body filled with black, to a little below the surface."""
    engravings = carve(mouth_outline() + cross_outline(), ENGRAVE_DEPTH)
    recess = build_body_unengraved() ^ engravings
    lean = math.radians(FACE_LEAN)
    inward = (0, BLACK_SINK * math.cos(lean), -BLACK_SINK * math.sin(lean))
    return recess ^ recess.translate(inward)


def without_specks(part: Manifold) -> Manifold:
    """Drop the zero-volume slivers that the engraving cuts leave on the surface."""
    pieces = [p for p in part.decompose() if p.volume() > MIN_PIECE_VOLUME]
    return Manifold.compose(pieces)


def build() -> dict[str, Manifold]:
    return {"body": without_specks(build_body()), **build_attachments()}


def on_bed(part: Manifold) -> Manifold:
    return part.translate((0, 0, -part.bounding_box()[2]))


def print_orientation(parts: dict[str, Manifold]) -> dict[str, Manifold]:
    """Each part as it prints: the body and the ears upright (an ear stands on its bulky
    end), the arms lying on the flat face that goes against the body, the eye face down
    with its pin up, the tongue face down with its key up, the pegs lying on their flat
    side. The pin is for the arms (print 4)."""
    printed = {name: on_bed(part) for name, part in parts.items()}
    printed["arm-left"] = on_bed(parts["arm-left"].rotate((0, 90, 0)))
    printed["arm-right"] = on_bed(parts["arm-right"].rotate((0, -90, 0)))
    printed["tongue"] = on_bed(build_tongue().rotate((180, 0, 0)))
    printed["eye"] = on_bed(build_eye()[0].rotate((180, 0, 0)))
    printed["pin"] = build_pin(LOOSE_PIN_LENGTH)
    printed["peg"] = on_bed(build_peg().rotate((90, 0, 0)))
    return printed


def shade_preview() -> Manifold:
    """The lampshade as a thin-walled bell over the connector: closed and narrow at the
    top, the wide rim just above the head top (preview only)."""
    r_top, r_rim, height, wall, lift = SHADE
    z, top = HEIGHT + lift, HEIGHT + lift + height
    profile = CrossSection(
        [
            [
                (r_rim - wall, z),
                (r_rim, z),
                (r_top, top),
                (0, top),
                (0, top - wall),
                (r_top - wall, top - wall),
            ]
        ]
    )
    return Manifold.revolve(profile, 96)


def check(parts: dict[str, Manifold], connector: Manifold, shade: Manifold) -> None:
    for name, part in parts.items():
        if len(part.decompose()) != 1:
            raise ValueError(f"the {name} must be one connected solid")
    names = list(parts)
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            overlap = (parts[a] ^ parts[b]).volume()
            if overlap > MIN_PIECE_VOLUME:
                raise ValueError(f"the {a} and the {b} overlap by {overlap:.1f} mm3")
    for name, part in parts.items():
        overlap = (part ^ shade).volume()
        if overlap > MIN_PIECE_VOLUME:
            raise ValueError(f"the {name} overlaps the shade by {overlap:.1f} mm3")
    for name, part in print_orientation(parts).items():
        assert_printable(part)
        z, area = assert_supported(part)
        print(
            f"{name}: printable, worst unsupported layer {area:.2f} mm2 at z = {z:.1f}"
        )
    for side in ("left", "right"):
        gap = parts[f"ear-{side}"].min_gap(parts[f"arm-{side}"], 100.0)
        print(f"ear-{side} to the arm: {gap:.1f} mm")
        if gap < MIN_CLEARANCE:
            raise ValueError(f"the {side} ear is only {gap:.1f} mm from the arm")
    for name in ("ear-left", "ear-right"):
        for other, thing in (("connector", connector), ("shade", shade)):
            gap = parts[name].min_gap(thing, 100.0)
            print(f"{name} to the {other}: {gap:.1f} mm")
            if gap < MIN_CLEARANCE:
                raise ValueError(f"the {name} is only {gap:.1f} mm from the {other}")


def main() -> None:
    parts = build()
    connector = connector_preview(HEIGHT)
    shade = shade_preview()
    check(parts, connector, shade)
    eye_black = eye_placed(build_eye()[1])
    layers = [
        (parts["body"], RED),
        *[(parts[n], RED) for n in parts if n.startswith(("ear", "arm"))],
        (parts["eye"], WHITE),
        (parts["tongue"], PINK),
        (body_black(), BLACK),
        (eye_black, BLACK),
    ]
    write_colored_stl(layers, COMBINED_OUTPUT, "combined")
    check_connector(parts, connector, MIN_PIECE_VOLUME)
    write_colored_stl(
        [*layers, (connector, CONNECTOR_GREY), (shade, SHADE_GREY)],
        PREVIEW_OUTPUT,
        "preview-with-connector",
    )
    printed = print_orientation(parts)
    pegs = [printed["peg"]] * 2
    extras = [printed["peg"]] + [printed["pin"]] * 4
    plate = layout_on_plate([*printed.values(), *extras], PLATE_GAP, columns=4)
    assert_printable(plate)
    write_stl(plate, PLATE_OUTPUT, "roxi-lamp")
    for name, part in printed.items():
        write_stl(part, DIRECTORY / PART_FILES[name], f"roxi-lamp {name}")
    x0, y0, z0, x1, y1, z1 = Manifold.compose(list(parts.values())).bounding_box()
    print(f"assembled size {x1 - x0:.1f} x {y1 - y0:.1f} x {z1 - z0:.1f} mm")
    for name, part in printed.items():
        a, b, c, d, e, f = part.bounding_box()
        print(f"{name}: {d - a:.1f} x {e - b:.1f} x {f - c:.1f} mm")
    x0, y0, _, x1, y1, _ = plate.bounding_box()
    print(f"print plate {x1 - x0:.0f} x {y1 - y0:.0f} mm")
    point = balance_point(parts, tuple(parts))
    edges = support_edges(parts, ["body"], point)
    text = ", ".join(f"{side} {d:.1f}" for side, d in edges.items())
    print(f"balance point to the edge of the support: {text} mm")
    print(f"material about {material_grams([*parts.values(), *pegs]):.0f} g")


if __name__ == "__main__":
    main()
