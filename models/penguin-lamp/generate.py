"""Cute chibi penguin: the stand of a table lamp, modelled with Blender.

Run from the repository root: ``python models/penguin-lamp/generate.py``.
All dimensions are in millimeters. The penguin faces -Y and stands on Z = 0.

The stand is six parts that are printed separately and glued together: the
black body, the white tummy, two yellow feet, the blue collar and the white
medic pack. The lampshade is the penguin's head: it screws onto a "Loopy Lamp"
connector that stands on the flat 40 mm neck at the top of the body. Two D-shaped
holes in the neck take the pegs of the connector, and a cable channel runs straight
down through the body to the underside, where a groove leads the cable of the USB LED
kit out at the back (the feet are cut away from the channel opening).
The bottom of the body is a rounded W: two flat pads where the feet attach and a
ridge in between. Small locating pins and holes line the parts up. Every pin sits on the part
that prints with that face up, or on a face whose pin needs no support.

Blender (``bpy``) builds the soft shapes (the lathed body, collar and feet,
ellipsoids, rounded boxes); they are converted to manifold3d solids, which
are combined and cut here.
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

import bpy
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, OpType
from stlkit import (
    assert_printable,
    assert_supported,
    layout_on_plate,
    write_colored_stl,
    write_stl,
)
from stlkit.blender import reset_scene, to_manifold

MIN_PIECE_VOLUME = 1.0  # mm3; smaller pieces are numerical specks
RING_SEGMENTS = 96  # corners of every lathed ring; a multiple of 4 keeps the axes exact
RING_PITCH = 1.0  # mm between the rings of a lathed solid

# Scale: the shape and layout dimensions below were drawn for a 35 mm neck and are
# multiplied by SCALE, so the neck is wide enough for the lamp connector. Dimensions
# that are about printing or fitting (pins, holes, clearances, gaps, wall and
# engraving depths, bevels) stay as they are.
NECK_WIDTH = 40.0  # the lampshade connects here; nowhere is the body thinner
SCALE = NECK_WIDTH / 35.0

# Heights: the feet are 5.7 mm, the body 89 mm on top of them.
FEET_HEIGHT = 5.0 * SCALE
SHORTENING = 7.0 * SCALE  # shorter shoulders: no black body shows under the collar
TOTAL_HEIGHT = 90.0 * SCALE - SHORTENING

# Body: widest low, narrowing to a flat round neck; it is thinnest at the neck.
BODY_RADIUS = 32.5 * SCALE  # of the lathed body at its widest; the flippers add a bit
WIDEST_Z = 38.0 * SCALE
BOTTOM_RADIUS = 27.0 * SCALE  # x radius of the flat bottom
SHOULDER_POWER = 2.2  # above 2: fuller, rounder shoulders
HIP_POWER = 3.0  # the hips bulge out quickly and round into the bottom
DEPTH_RATIO = 0.9  # y radius / x radius at the widest; 1 (round) at the neck

FLIPPER_BULGE = 9.0 * SCALE  # how far the flippers stand out of the body side
FLIPPER_RADII = (
    22.0 * SCALE,
    14.0 * SCALE,
    31.0 * SCALE,
)  # 71 mm long, round and thick; fat so its underside tapers
FLIPPER_CENTER_Y = 1.0 * SCALE
FLIPPER_CENTER_Z = (
    43.5 * SCALE
)  # the top is 1.2 mm below the lower edge of the collar band

# Collar: slides over the neck from above, after the tummy is glued in; its top is
# flush with the neck. A neck band with a plain top edge, and a flap below it that
# hangs down the body and ends at the front in two pointed tips (with a V gap
# between them) that cover the top of the tummy. The three chevrons on each flap
# are engraved, to be painted.
COLLAR_CLEARANCE = 0.2
FLAP_THICKNESS = 2.2
TOP_BEVEL = 0.4  # the outer top edge widens by this much over TOP_BEVEL_DEPTH
TOP_BEVEL_DEPTH = 1.2  # shallow, as the body taper already leans the wall outwards
BAND_BOTTOM_Z = (
    82.0 * SCALE - SHORTENING
)  # the band alone is all that hangs at the back and sides
TIP_BOTTOM_Z = 66.0 * SCALE - SHORTENING  # the tips cover the top 15 mm of the tummy
COLLAR_HEIGHT = TOTAL_HEIGHT - TIP_BOTTOM_Z  # at the tips
TIP_WIDTH = 1.2 * SCALE  # the flat at the bottom of a tip
TIP_X = 6.5 * SCALE  # x of the middle of a tip
NOTCH_X = 0.8 * SCALE  # half width of the V gap at the band
FLAP_SIDE_X = 25.5 * SCALE  # where the lower edge of a flap meets the band at the side
FLAP_SIDE_Z = 78.0 * SCALE - SHORTENING  # z of that corner
CHEVRON_HEIGHT, CHEVRON_DEPTH, CHEVRON_STROKE = (
    4.2 * SCALE,
    2.0 * SCALE,
    1.7 * SCALE,
)  # arm size, tip, width
CHEVRON_PITCH = 3.3 * SCALE
CHEVRON_X0 = 9.0 * SCALE  # x of the arm ends of the innermost chevron
CHEVRON_Z = 81.0 * SCALE - SHORTENING  # z of the chevron tips
CHEVRON_ENGRAVE = 0.8  # depth of the engraving
ENGRAVE_STEP = 0.2  # layer height of the 45 degree walls of the engraving

# Tummy: sits in a pocket with a flat back plane in the front of the body. It is a
# rounded trapezoid that reaches from just above the feet up to the top of the neck
# (hidden under the collar there) and is TUMMY_TAPER narrower at the top than at the bottom.
TUMMY_BOTTOM_Z = 15.0 * SCALE
TUMMY_WIDTH = (
    44.0 * SCALE
)  # at the flat back, at the bottom; the front shows a bit more
TUMMY_TAPER = 5.0 * SCALE  # narrower at z = TOTAL_HEIGHT: 2.9 mm per side
TUMMY_OVERSHOOT = (
    4.0 * SCALE
)  # the outline runs on above the neck top; the tummy ends flush with it
TUMMY_CORNER_BOTTOM = 13.0 * SCALE  # radius of the bottom corners
TUMMY_CORNER_TOP = 4.0 * SCALE  # and of the top corners
TUMMY_TOP_THICKNESS = 1.2  # of the tummy at the neck top, in the middle
TUMMY_FIT_Z = (
    65.0 * SCALE
)  # the pocket depth is fitted below this; above it the shoulder falls away
POCKET_FLARE = 12.0 * SCALE  # the walls lean outward at 45 degrees over this depth
POCKET_DEPTH = 1.5  # at the shallowest point of the outline
TUMMY_RAISE = 0.6  # the tummy stands this far proud of the black surface
WING_COLLAR_GAP = 0.6  # between the flippers and the lower edge of the collar flap
TUMMY_COLLAR_GAP = 0.2  # between the tummy and the collar flap over it
TUMMY_CLEARANCE = 0.15  # around the outline
# Heights of the pins: 24 and 66 mm scaled, nudged so that the point of the pin's 45 degree
# V lands just under a layer (z = 7.2 mm below its middle is a multiple of 0.2 mm), which
# keeps the first layer of the pin narrow.
TUMMY_PIN_Z = (27.3, 75.3)

# Bottom of the body: a rounded W seen from the front. The low points are flat pads that
# match the flat tops of the feet; between them a ridge rises W_HEIGHT; everywhere else the
# underside climbs at 45 degrees (the printable limit) up to the body wall.
W_HEIGHT = 2.5 * SCALE

# Feet: two pads under the body, each turned outward, with stubby toes at the front.
FOOT_RADII = (11.0 * SCALE, 17.0 * SCALE)  # x and y radius of a pad
FOOT_EDGE_ROUNDING = 1.2
FOOT_X = 13.5 * SCALE  # of the pad centers; the pads are 5.7 mm apart
FOOT_Y = -1.0 * SCALE
FOOT_ANGLE = 10.0  # each foot is turned outward by this much: 20 degrees between them
TOE_RADII = (3.6 * SCALE, 5.2 * SCALE, FEET_HEIGHT - 0.6)
TOE_CENTERS = (
    (-6.0 * SCALE, -17.0 * SCALE),
    (0.0, -19.0 * SCALE),
    (6.0 * SCALE, -17.0 * SCALE),
)  # in the foot's own frame
FOOT_PINS = (
    (0.0, -6.0 * SCALE),
    (0.0, 8.0 * SCALE),
)  # in the foot's own frame

# Medic pack: stands on the table against the body side.
PACK_X = (15.0 * SCALE, 41.0 * SCALE)  # before the cut that makes it hug the body
PACK_Y = (-11.5 * SCALE, 11.5 * SCALE)  # its long side runs front to back
PACK_HEIGHT = 26.0 * SCALE
PACK_ROUNDING = 2.0
PACK_CLEARANCE = 0.2  # between the pack and the body or the feet
CROSS_ARM, CROSS_THICK, CROSS_DEPTH = 15.0 * SCALE, 5.0 * SCALE, 0.8
PACK_PIN_Z = 14.0 * SCALE

# Locating pins and holes.
PIN_DIAMETER = 3.0
PIN_LENGTH = 3.0
HOLE_DIAMETER = 3.4
HOLE_DEPTH = 3.5

# Lamp connection: the "Loopy Lamp" MH001 connector stands on the neck top with the
# middle of its round hub on the neck axis. Two D-shaped pegs (5 x 8.5 mm, flat side
# to the front) stick out of its underside into the neck. Its 20 mm cable hole, 6.7 mm
# behind the hub middle, lets the cable of the USB LED kit through.
PEG_X = 14.0  # of the peg holes, either side of the neck axis (28 mm apart)
PEG_WIDTH, PEG_LENGTH = 5.2, 8.67  # D of the connector holes (x, y), as measured
PEG_FLAT_Y = -1.8  # y of the flat side of the D, from the middle of the hub
PEG_DEPTH = 5.0  # the pegs are 10 mm long and sit 7 mm deep in the connector

# The pegs we print: a D that fits the holes in the connector well, with chamfered
# ends. 3 mm of a peg sticks out of the connector's underside into a hole in the neck
# of the same size as the connector's holes, as in the Loopy Lamp bodies.
PEG_SIZE = (5.0, 8.4, 10.0)  # width, length, height
PEG_INSET = (PEG_LENGTH - PEG_SIZE[1]) / 2  # the peg sits centred in the connector hole
PEG_CHAMFER = 0.5
PEG_OUT = 3.0

# Cable channel: a rounded square runs straight down through the body, wide enough
# for the switch and USB plug of the LED kit. As in the Loopy Lamp bodies it reaches
# 7.3 mm in front of and 14.8 mm behind the line of the peg holes; it is 20 mm wide,
# but narrower where the wall next to the peg holes would be thinner than MIN_WALL.
MIN_WALL = 1.6  # of the body around the channel, as 4 perimeters of 0.4 mm
CHANNEL_WIDTH = 2 * (PEG_X - PEG_WIDTH / 2 - MIN_WALL)
PEG_MIDDLE_Y = PEG_FLAT_Y + PEG_LENGTH / 2
CHANNEL_Y = (PEG_MIDDLE_Y - 7.3, PEG_MIDDLE_Y + 14.8)
CHANNEL_CORNERS = (5.0, 1.0)  # radius at the back and at the front
CABLE_GROOVE = (3.0, 3.5)  # width and height of the groove from the channel to the back
FEET_CLEARANCE = 1.0  # the feet are cut this far away from the channel opening

# Tail: a separate part, glued to the lower back of the body, that extends the support
# to the back so the lamp does not tip over backwards. In side view it starts at the
# bottom of the body, covers the 45 degree rise of the underside at the back and sweeps
# out and down, along a curve, into a short, pointed tail that rests on the table with
# its tip. A rib on its root slides into the small groove of the body (the key, to be
# glued). The cable comes down the channel, out between the feet and runs in a cut along
# the underside of the tail to the tip.
TAIL_ROOT_RADIUS = 17.0  # of the half disc at the root, against the back
TAIL_TIP_RADIUS = 4.8  # of the half circle at the neck, around the cable opening
TAIL_TIP_Y = 45.7  # where the axis ends on the table, behind the body
TAIL_SEGMENTS = 64  # around the axis
TAIL_STEPS = 48  # along the axis
TAIL_BODY_GAP = 0.1  # between the tail and the body, for the glue
TAIL_FEET_GAP = 0.2  # and between the tail and the feet
TAIL_RIB_GAP = 0.2  # the rib stays this far below the roof of the groove
TAIL_CABLE_CUT = (3.5, 1.3)  # width and wall height of the cable channel (a gable roof)

PLATE_GAP = 6.0
PLATE_COLUMNS = 3

# Colors (RGB).
BLACK = (32, 32, 38)
WHITE = (246, 246, 242)
YELLOW = (250, 205, 35)
TURQUOISE = (64, 190, 210)
PACK_WHITE = (232, 236, 240)
CONNECTOR_GREY = (190, 192, 196)  # the connector in the preview

# Material estimate: shell and 15% infill inside.
SHELL = 1.6
INFILL = 0.15
PLA_DENSITY = 1.24  # g/cm3

DIRECTORY = Path(__file__).parent
COMBINED_OUTPUT = DIRECTORY / "combined.stl"
PREVIEW_OUTPUT = DIRECTORY / "preview-with-connector.stl"
PLATE_OUTPUT = DIRECTORY / "penguin-lamp.stl"
PART_FILES = {
    "body": "part-body.stl",
    "tummy": "part-tummy.stl",
    "foot-left": "part-foot-left.stl",
    "foot-right": "part-foot-right.stl",
    "collar": "part-collar.stl",
    "pack": "part-medic-pack.stl",
    "peg": "part-peg.stl",
    "tail": "part-tail.stl",
}

Vec = tuple[float, float, float]


def _finish(obj) -> Manifold:
    solid = to_manifold(obj)
    bpy.data.objects.remove(obj)
    return solid


def ellipsoid(
    radii: Vec, center: Vec, rotation: Vec = (0, 0, 0), segments: int = 64
) -> Manifold:
    """UV sphere scaled to ``radii``; ``rotation`` in degrees, then moved to ``center``."""
    bpy.ops.mesh.primitive_uv_sphere_add(
        radius=1, segments=segments, ring_count=segments // 2
    )
    obj = bpy.context.object
    obj.scale = radii
    obj.rotation_euler = [math.radians(a) for a in rotation]
    obj.location = center
    return _finish(obj)


def rounded_box(size: Vec, center: Vec, bevel: float) -> Manifold:
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.location = center
    modifier = obj.modifiers.new("bevel", "BEVEL")
    modifier.width = bevel
    modifier.segments = 4
    modifier.limit_method = "NONE"
    return _finish(obj)


Ring = tuple[float, float, float]  # x radius, y radius, z


def lathe(rings: list[Ring], closed: bool = False, bevel: float = 0.0) -> Manifold:
    """Blender mesh through elliptic rings, lowest first.

    Open stacks get flat caps. A closed stack is a loop (up on the outside, down
    on the inside) whose last ring joins the first, like a tube; ``bevel``
    rounds its sharp edges.
    """
    n = RING_SEGMENTS
    angles = [2 * math.pi * i / n for i in range(n)]
    verts = [
        (rx * math.cos(a), ry * math.sin(a), z) for rx, ry, z in rings for a in angles
    ]
    faces = []
    for k in range(len(rings) if closed else len(rings) - 1):
        lo, hi = k * n, ((k + 1) % len(rings)) * n
        for i in range(n):
            j = (i + 1) % n
            faces.append((lo + i, lo + j, hi + j, hi + i))
    if not closed:
        faces.append(tuple(range(n - 1, -1, -1)))
        faces.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
    mesh = bpy.data.meshes.new("lathe")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("lathe", mesh)
    bpy.context.collection.objects.link(obj)
    if bevel:
        modifier = obj.modifiers.new("bevel", "BEVEL")
        modifier.width = bevel
        modifier.segments = 3
        modifier.limit_method = "ANGLE"
        modifier.angle_limit = math.radians(45)
    return _finish(obj)


def prism_y(shape: CrossSection, length: float = 200.0) -> Manifold:
    """Extrude a shape drawn in the XZ plane towards the front (-Y) by ``length``."""
    return Manifold.extrude(shape, length).rotate((90, 0, 0))


def ellipse(rx: float, ry: float, center: tuple[float, float]) -> CrossSection:
    return CrossSection.circle(1, RING_SEGMENTS).scale((rx, ry)).translate(center)


def zs(z0: float, z1: float) -> list[float]:
    steps = math.ceil((z1 - z0) / RING_PITCH)
    return [z0 + (z1 - z0) * i / steps for i in range(steps + 1)]


# Body profile ----------------------------------------------------------------


def body_rx(z: float) -> float:
    """X radius of the body: flat bottom, widest at WIDEST_Z, then narrowing to the neck."""
    neck = NECK_WIDTH / 2
    if z >= WIDEST_Z:
        s = (z - WIDEST_Z) / (TOTAL_HEIGHT - WIDEST_Z)
        return neck + (BODY_RADIUS - neck) * (1 - s**SHOULDER_POWER)
    t = (WIDEST_Z - max(z, FEET_HEIGHT)) / (WIDEST_Z - FEET_HEIGHT)
    return BODY_RADIUS - (BODY_RADIUS - BOTTOM_RADIUS) * t**HIP_POWER


def body_ry(z: float) -> float:
    s = min(max((z - WIDEST_Z) / (TOTAL_HEIGHT - WIDEST_Z), 0.0), 1.0)
    return body_rx(z) * (DEPTH_RATIO + (1 - DEPTH_RATIO) * s * s)


def body_solid(grow: float = 0.0, z0: float = FEET_HEIGHT) -> Manifold:
    """The lathed body, ``grow`` mm larger all around; below the feet it stays straight."""
    rings = [(body_rx(z) + grow, body_ry(z) + grow, z) for z in zs(z0, TOTAL_HEIGHT)]
    return lathe(rings)


def front_y(x: float, z: float) -> float:
    """Y of the front of the lathed body at (x, z)."""
    return -body_ry(z) * math.sqrt(1 - (x / body_rx(z)) ** 2)


def side_x(y: float, z: float) -> float:
    """X of the right side of the lathed body at (y, z)."""
    return body_rx(z) * math.sqrt(1 - (y / body_ry(z)) ** 2)


def flippers(grow: float = 0.0) -> Manifold:
    """Thick, round swellings that hug the sides of the body, hanging from below the collar.

    ``grow`` makes them larger all around (the room the pack must leave free).
    """
    rx = FLIPPER_RADII[0]
    center = (
        body_rx(FLIPPER_CENTER_Z) + FLIPPER_BULGE - rx + 0.3,
        FLIPPER_CENTER_Y,
        FLIPPER_CENTER_Z,
    )
    radii = tuple(r + grow for r in FLIPPER_RADII)
    lens = ellipsoid(radii, center, segments=48) ^ body_solid(FLIPPER_BULGE + grow)
    return lens + lens.mirror((1, 0, 0))


# Pins and holes --------------------------------------------------------------


def pin_profile() -> CrossSection:
    """Cross-section of a pin lying sideways: round on top, a 45 degree V below.

    The V keeps a pin on a vertical face printable without supports; it fits
    inside the round hole.
    """
    r = PIN_DIAMETER / 2
    wedge = CrossSection(
        [[(0, -r), (2 * r, r), (2 * r, 2 * r), (-2 * r, 2 * r), (-2 * r, r)]]
    )
    return CrossSection.circle(r, 32) ^ wedge


def hole_radius() -> float:
    return HOLE_DIAMETER / 2


def up_pin(x: float, y: float, z: float) -> Manifold:
    """Round pin standing on z (sunk 1 mm into the part below)."""
    return Manifold.cylinder(
        PIN_LENGTH + 1, PIN_DIAMETER / 2, circular_segments=32
    ).translate((x, y, z - 1))


def up_hole(x: float, y: float, z: float) -> Manifold:
    """Hole going up from z, open below."""
    return Manifold.cylinder(
        HOLE_DEPTH + 1, hole_radius(), circular_segments=32
    ).translate((x, y, z - 1))


def side_hole(y: float, z: float, x: float, length: float) -> Manifold:
    """Hole along +X from the plane ``x``, with a 45 degree roof so it prints without supports."""
    r = hole_radius()
    k = r / math.sqrt(2)  # where the roof lines touch the round hole
    roof = CrossSection([[(-k, k), (k, k), (0, 2 * k)]])
    shape = CrossSection.circle(r, 32) + roof
    # Extruded along +X: the shape's (x, y) become (y, z).
    return Manifold.extrude(shape, length).rotate((90, 0, 90)).translate((x, y, z))


def front_pin(x: float, z: float, y: float) -> Manifold:
    """Pin sticking out of the plane ``y`` towards the front, sunk 1 mm into the part behind."""
    return prism_y(pin_profile().translate((x, z)), PIN_LENGTH + 1).translate(
        (0, y + 1, 0)
    )


def back_hole(x: float, z: float, y: float) -> Manifold:
    """Hole going from the plane ``y`` towards the front."""
    cylinder = Manifold.cylinder(HOLE_DEPTH + 1, hole_radius(), circular_segments=32)
    return cylinder.rotate((90, 0, 0)).translate((x, y + 1, z))


# Parts -----------------------------------------------------------------------


def tummy_outline(grow: float = 0.0) -> CrossSection:
    """Outline of the tummy at its flat back: a trapezoid with rounded corners.

    It is the hull of four circles, so the sides are straight and slope inward by
    TUMMY_TAPER over the height from its bottom to the neck top; ``grow`` makes it
    larger all around.
    """
    half = TUMMY_WIDTH / 2
    slope = (
        -TUMMY_TAPER / 2 / (TOTAL_HEIGHT - TUMMY_BOTTOM_Z)
    )  # x per z of the side line
    stretch = math.sqrt(1 + slope**2)
    top_z = TOTAL_HEIGHT + TUMMY_OVERSHOOT
    circles = []
    for r, z in (
        (TUMMY_CORNER_BOTTOM, TUMMY_BOTTOM_Z + TUMMY_CORNER_BOTTOM),
        (TUMMY_CORNER_TOP, top_z - TUMMY_CORNER_TOP),
    ):
        x = half + slope * (z - TUMMY_BOTTOM_Z) - r * stretch
        for sign in (-1, 1):
            circle = CrossSection.circle(r + grow, 64).translate((sign * x, z))
            circles.append(circle)
    return CrossSection.batch_hull(circles)


def tummy_prism(plane: float, grow: float) -> Manifold:
    """Region in front of ``plane`` bounded by the tummy outline, widening 45 degrees to the front.

    The widening makes the roof of the pocket, and so the tummy printed on its back,
    printable without supports.
    """
    near = prism_y(tummy_outline(grow), 0.01).translate((0, plane, 0))
    far = prism_y(tummy_outline(grow + POCKET_FLARE), 0.01)
    far = far.translate((0, plane - POCKET_FLARE, 0))
    beyond = far.translate((0, -POCKET_FLARE, 0))  # straight on to clear the body front
    return Manifold.batch_hull([near, far, beyond])


def wall_depth(
    plane: float, point: tuple[float, float], normal: tuple[float, float]
) -> float:
    """Depth at which a pocket wall starting at ``point`` meets the body surface.

    The wall leans outward 45 degrees as it goes forward from ``plane``.
    """
    (px, pz), (nx, nz) = point, normal

    def miss(depth: float) -> float:
        z = pz + depth * nz
        x = min(abs(px + depth * nx), body_rx(z) * 0.999)
        return depth - (plane - front_y(x, z))

    low, high = -10.0, 60.0
    for _ in range(40):
        middle = (low + high) / 2
        if miss(middle) < 0:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def pocket_depths(plane: float) -> list[float]:
    """Depth of the pocket where its wall meets the body surface, all around the outline."""
    points = tummy_outline(TUMMY_CLEARANCE).to_polygons()[0]
    count = len(points)
    depths = []
    for i, (px, pz) in enumerate(points):
        if pz > TUMMY_FIT_Z:
            continue
        qx, qz = points[(i + 1) % count] - points[i - 1]
        length = math.hypot(qx, qz)
        nx, nz = qz / length, -qx / length  # outward for a counter-clockwise outline
        depth = wall_depth(plane, (px, pz), (nx, nz))
        depths.append(depth)
    return depths


def pocket_plane() -> float:
    """Y of the flat pocket back.

    POCKET_DEPTH behind the body surface at its shallowest edge below TUMMY_FIT_Z, but
    never further forward than leaves the tummy TUMMY_TOP_THICKNESS at the neck top.
    """
    plane = front_y(0, TUMMY_BOTTOM_Z + 25.0 * SCALE)
    for _ in range(10):
        plane += POCKET_DEPTH - min(pocket_depths(plane))
    neck_front = -NECK_WIDTH / 2 - TUMMY_RAISE
    return max(plane, neck_front + TUMMY_TOP_THICKNESS)


def pack_pin_spot() -> tuple[float, float]:
    """Y of the pack and X of the body side at the pack pin."""
    y = (PACK_Y[0] + PACK_Y[1]) / 2
    return y, side_x(y, PACK_PIN_Z)


def foot_pin_spots() -> list[tuple[float, float]]:
    """World XY of the pins of the right foot; the left foot mirrors them."""
    a = math.radians(FOOT_ANGLE)
    return [
        (
            FOOT_X + x * math.cos(a) - y * math.sin(a),
            FOOT_Y + x * math.sin(a) + y * math.cos(a),
        )
        for x, y in FOOT_PINS
    ]


def foot_pads() -> CrossSection:
    """Where the feet touch the body: the flat tops of both feet, seen from below."""
    a, b = FOOT_RADII
    r = FOOT_EDGE_ROUNDING
    right = ellipse(a - r, b - r, (0, 0)).rotate(FOOT_ANGLE).translate((FOOT_X, FOOT_Y))
    return right + right.mirror((1, 0))


def underside_hull(grow: float = 0.0) -> Manifold:
    """The region above the rounded underside of the body, ``grow`` mm further out.

    The underside is flat at the foot pads (and between them) and climbs at 45 degrees
    from their outline, round the pads, until it meets the body wall.
    """
    reach = 100.0
    flat = Manifold.extrude(foot_pads().offset(grow, JoinType.Round, 64), 1.0)
    flat = flat.translate((0, 0, FEET_HEIGHT - 1.0))
    wide = Manifold.extrude(foot_pads().offset(grow + reach, JoinType.Round, 64), 1.0)
    return Manifold.batch_hull([flat, wide.translate((0, 0, FEET_HEIGHT + reach))])


def ridge_trench() -> Manifold:
    """The gap between the feet: a 45 degree ridge that rises W_HEIGHT in the middle."""
    half = W_HEIGHT + 1.0
    top = FEET_HEIGHT + W_HEIGHT
    triangle = CrossSection([[(-half, top - half), (half, top - half), (0, top)]])
    return prism_y(triangle, 200.0).translate((0, 100.0, 0))


def body_base() -> Manifold:
    """The lathed body and flippers with the rounded W underside."""
    return ((body_solid() + flippers()) ^ underside_hull()) - ridge_trench()


def channel_profile(grow: float = 0.0) -> CrossSection:
    """The cable channel seen from above: a rounded square, ``grow`` mm larger all around.

    The hub of the connector is at the origin and the back is +Y. The back corners are
    round, the front ones barely.
    """
    half = CHANNEL_WIDTH / 2
    y0, y1 = CHANNEL_Y
    circles = []
    for sign in (-1, 1):
        for r, x, y in (
            (CHANNEL_CORNERS[0], half - CHANNEL_CORNERS[0], y1 - CHANNEL_CORNERS[0]),
            (CHANNEL_CORNERS[1], half - CHANNEL_CORNERS[1], y0 + CHANNEL_CORNERS[1]),
        ):
            circles.append(CrossSection.circle(r + grow, 64).translate((sign * x, y)))
    return CrossSection.batch_hull(circles)


def d_shape(width: float, length: float, flat_y: float) -> CrossSection:
    """A D: the flat side to the front (-Y) at ``flat_y``, a round end at the back."""
    r = width / 2
    flat = CrossSection.square((width, 0.01)).translate((-r, flat_y))
    end = CrossSection.circle(r, 48).translate((0, flat_y + length - r))
    return CrossSection.batch_hull([flat, end])


def peg_hole_profile() -> CrossSection:
    """The hole for a peg in the neck: the same D as the holes in the connector."""
    return d_shape(PEG_WIDTH, PEG_LENGTH, PEG_FLAT_Y)


def peg_holes() -> Manifold:
    """The two D-shaped holes in the neck top that take the pegs of the connector."""
    d = Manifold.extrude(peg_hole_profile(), PEG_DEPTH + 1)
    d = d.translate((0, 0, TOTAL_HEIGHT - PEG_DEPTH))
    return d.translate((PEG_X, 0, 0)) + d.translate((-PEG_X, 0, 0))


def cable_channel() -> Manifold:
    """Straight through the body from the neck top to the underside."""
    return Manifold.extrude(channel_profile(), TOTAL_HEIGHT + 2).translate((0, 0, -1))


def cable_groove() -> Manifold:
    """A slot in the underside from the channel to the back edge, for the cable to lie in.

    Its roof is flat and only CABLE_GROOVE[0] wide, a bridge short enough to print.
    """
    width, height = CABLE_GROOVE
    roof = FEET_HEIGHT + W_HEIGHT + height  # measured from the top of the ridge
    slot = Manifold.cube((width, 100.0, roof), center=False)
    return slot.translate((-width / 2, 0, 0))


def build_body() -> Manifold:
    pocket = tummy_prism(pocket_plane(), TUMMY_CLEARANCE)
    body = body_base() - pocket - cable_channel() - cable_groove() - peg_holes()
    for z in TUMMY_PIN_Z:
        body += front_pin(0, z, pocket_plane())
    for x, y in foot_pin_spots():
        body -= up_hole(x, y, FEET_HEIGHT) + up_hole(-x, y, FEET_HEIGHT)
    y, x = pack_pin_spot()
    return body - side_hole(y, PACK_PIN_Z, x - HOLE_DEPTH, HOLE_DEPTH + 3)


def build_tummy() -> Manifold:
    """White patch with a flat back; its front follows the body, TUMMY_RAISE proud.

    It ends flush with the neck top and follows the rounded underside at the bottom.
    """
    plane = pocket_plane()
    skin = body_solid(TUMMY_RAISE) ^ underside_hull(TUMMY_RAISE)
    tummy = skin ^ tummy_prism(plane, -TUMMY_CLEARANCE)
    for z in TUMMY_PIN_Z:
        tummy -= back_hole(0, z, plane)
    return tummy


def build_foot() -> Manifold:
    """The right foot: a flat pad with a rounded edge, three stubby toes and two pins.

    It is built straight, then turned outward (towards +X) about its center. The pad
    is cut away from the opening of the cable channel.
    """
    a, b = FOOT_RADII
    r = FOOT_EDGE_ROUNDING
    rings = [(a, b, 0.0), (a, b, FEET_HEIGHT - r)]
    for step in range(1, 7):
        angle = math.pi / 2 * step / 6
        grow = r * (1 - math.cos(angle))
        rings.append((a - grow, b - grow, FEET_HEIGHT - r + r * math.sin(angle)))
    pieces = [lathe(rings)]
    for x, y in TOE_CENTERS:
        pieces.append(ellipsoid(TOE_RADII, (x, y, 0), segments=32))
    keep = Manifold.cube((300, 300, FEET_HEIGHT), center=False).translate(
        (-150, -150, 0)
    )
    foot = Manifold.batch_boolean(pieces, 0) ^ keep
    for x, y in FOOT_PINS:
        foot += up_pin(x, y, FEET_HEIGHT)
    foot = foot.rotate((0, 0, FOOT_ANGLE)).translate((FOOT_X, FOOT_Y, 0))
    return foot - channel_opening()


def channel_opening() -> Manifold:
    """The cable channel and FEET_CLEARANCE around it, through the height of the feet.

    It is only cut from the tops and the inner sides of the pads, behind their toes,
    so the feet look the same from the front.
    """
    profile = channel_profile().offset(FEET_CLEARANCE, JoinType.Round, 64)
    return Manifold.extrude(profile, FEET_HEIGHT + 2).translate((0, 0, -1))


def collar_thickness(z: float) -> float:
    """How far the collar's outer face stands off the body at height ``z``."""
    depth = TOTAL_HEIGHT - z
    if depth >= TOP_BEVEL_DEPTH:
        return FLAP_THICKNESS
    return FLAP_THICKNESS - TOP_BEVEL * (1 - depth / TOP_BEVEL_DEPTH)


def collar_zs(z0: float) -> list[float]:
    """Ring heights of the collar: even steps plus the start of the top bevel."""
    return sorted(set(zs(z0, TOTAL_HEIGHT)) | {TOTAL_HEIGHT - TOP_BEVEL_DEPTH})


def collar_outer(grow: float, z0: float = TIP_BOTTOM_Z - 0.5) -> list[Ring]:
    return [
        (
            body_rx(z) + COLLAR_CLEARANCE + collar_thickness(z) + grow,
            body_ry(z) + COLLAR_CLEARANCE + collar_thickness(z) + grow,
            z,
        )
        for z in collar_zs(z0)
    ]


def flap_outline() -> CrossSection:
    """The flaps seen from the front: a triangle with a flat tip on each side."""
    half = TIP_WIDTH / 2
    top = BAND_BOTTOM_Z + 0.5  # overlaps the band
    right = CrossSection(
        [
            [
                (NOTCH_X, top),
                (TIP_X - half, TIP_BOTTOM_Z),
                (TIP_X + half, TIP_BOTTOM_Z),
                (FLAP_SIDE_X, FLAP_SIDE_Z),
                (FLAP_SIDE_X, top),
            ]
        ]
    )
    return right + right.mirror((1, 0))


def chevron_shape(index: int) -> CrossSection:
    """One chevron on the right front flap (the left one mirrors it); its tip points outward."""
    h, d, s = CHEVRON_HEIGHT / 2, CHEVRON_DEPTH, CHEVRON_STROKE
    x0 = CHEVRON_X0 + index * CHEVRON_PITCH
    z = CHEVRON_Z
    points = [
        (x0, z + h),
        (x0 + d, z),
        (x0, z - h),
        (x0 + s, z - h),
        (x0 + d + s, z),
        (x0 + s, z + h),
    ]
    return CrossSection([points])


def chevrons_outline() -> CrossSection:
    right = CrossSection([])
    for index in range(3):
        right += chevron_shape(index)
    return right + right.mirror((1, 0))


def build_collar() -> Manifold:
    """Neck band with a plain top edge, and a flap that ends in two tips, with engraved chevrons.

    It follows the body taper at COLLAR_CLEARANCE. Inside, a recess clears the
    raised tummy that the tips cover. The engraved chevrons have 45 degree walls
    (stepped), so the collar prints upside down on its top without supports.
    """
    z0 = TIP_BOTTOM_Z - 0.5
    inner = [
        (body_rx(z) + COLLAR_CLEARANCE, body_ry(z) + COLLAR_CLEARANCE, z)
        for z in collar_zs(z0)
    ]
    tube = lathe(collar_outer(0.0) + inner[::-1], closed=True)
    band = Manifold.cube((300, 300, 50), center=False).translate(
        (-150, -150, BAND_BOTTOM_Z)
    )
    collar = tube ^ (band + prism_y(flap_outline(), 100))
    tummy_room = body_solid(TUMMY_RAISE + TUMMY_COLLAR_GAP) ^ tummy_prism(
        pocket_plane(), TUMMY_CLEARANCE + TUMMY_COLLAR_GAP
    )
    collar -= tummy_room + flippers(WING_COLLAR_GAP)
    plain = lathe(collar_outer(0.0))
    steps = round(CHEVRON_ENGRAVE / ENGRAVE_STEP)
    cuts = []
    for k in range(steps):
        shell = plain - lathe(collar_outer(-ENGRAVE_STEP * (k + 1)))
        shape = chevrons_outline().offset(-ENGRAVE_STEP * k, JoinType.Miter)
        cuts.append(prism_y(shape, 100) ^ shell)
    return collar - Manifold.batch_boolean(cuts, 0)


def pack_cut() -> Manifold:
    """What the pack must leave free: the body, flippers and feet, grown by the clearance.

    The radius never shrinks going up, so the pack has no overhang at the feet.
    """
    rings = []
    rx = ry = 0.0
    for z in zs(0.0, TOTAL_HEIGHT):
        rx = max(rx, body_rx(max(z, FEET_HEIGHT)))
        ry = max(ry, body_ry(max(z, FEET_HEIGHT)))
        rings.append((rx + PACK_CLEARANCE, ry + PACK_CLEARANCE, z))
    return lathe(rings) + flippers(PACK_CLEARANCE)


def pack_blank() -> Manifold:
    """The case before the cross: it hugs the body side without a gap."""
    x0, x1 = PACK_X
    y0, y1 = PACK_Y
    r = PACK_ROUNDING
    box = rounded_box(
        (x1 - x0, y1 - y0, PACK_HEIGHT + r),
        ((x0 + x1) / 2, (y0 + y1) / 2, (PACK_HEIGHT - r) / 2),
        r,
    )
    box = box ^ Manifold.cube((300, 300, 100), center=False).translate((-150, -150, 0))
    return box - pack_cut()


def cross_groove() -> Manifold:
    """The engraving on the outer (+X) side of the pack: a plain cross."""
    arm_h, arm_v = (
        CrossSection.square((CROSS_ARM, CROSS_THICK), center=True),
        CrossSection.square((CROSS_THICK, CROSS_ARM), center=True),
    )
    cross = arm_h + arm_v
    steps = round(CROSS_DEPTH / 0.1)
    pitch = CROSS_DEPTH / steps
    face = PACK_X[1]
    grooves = []
    for step in range(
        steps
    ):  # a stepped 45 degree wall keeps the top of the groove printable
        slab = cross.offset(CROSS_DEPTH - (step + 1) * pitch, JoinType.Miter)
        slab = slab.translate(((PACK_Y[0] + PACK_Y[1]) / 2, PACK_HEIGHT / 2))
        # Extrude along +X: the shape's (x, y) become (y, z).
        prism = Manifold.extrude(slab, (step + 1) * pitch + 5).rotate((90, 0, 90))
        grooves.append(prism.translate((face - (step + 1) * pitch, 0, 0)))
    return Manifold.batch_boolean(grooves, 0)


def build_pack() -> Manifold:
    """Case that hugs the body side, with an engraved plain cross on its outer side and one pin."""
    pack = pack_blank() - cross_groove()
    y, x = pack_pin_spot()
    pin = (
        prism_y(pin_profile(), PIN_LENGTH + 1)
        .rotate((0, 0, -90))
        .translate((x + PACK_CLEARANCE + 1, y, PACK_PIN_Z))
    )
    return pack + pin


def build_peg() -> Manifold:
    """A peg standing upright on z = 0, its flat side at y = 0; the ends are chamfered."""
    width, length, height = PEG_SIZE
    shape = d_shape(width, length, 0.0)
    small = shape.offset(-PEG_CHAMFER, JoinType.Miter)

    def slab(profile: CrossSection, z: float) -> Manifold:
        return Manifold.extrude(profile, 0.01).translate((0, 0, z))

    top = height - PEG_CHAMFER
    pieces = [
        Manifold.batch_hull([slab(small, 0.0), slab(shape, PEG_CHAMFER)]),
        Manifold.batch_hull([slab(shape, PEG_CHAMFER), slab(shape, top)]),
        Manifold.batch_hull([slab(shape, top), slab(small, height - 0.01)]),
    ]
    return Manifold.batch_boolean(pieces, 0)


def print_peg() -> Manifold:
    """The peg lying on its flat side, so it needs no support."""
    return on_bed(build_peg().rotate((90, 0, 0)))


# Connector preview -------------------------------------------------------------
# An approximate stand-in for the third-party "Loopy Lamp" MH001 connector, only to
# show proportions in the preview. It is not the real model and not for printing.
# Sizes were measured on the real part; the origin is the middle of its hub.
CONNECTOR_PLATE = 7.0  # thickness of the bottom plate
CONNECTOR_HUB_RADIUS = 19.8
CONNECTOR_ARM = (
    30.5,
    37.5,
    3.2,
    5.0,
)  # arm reach at the bottom and top, half width there
CONNECTOR_LEG_RADII = (30.0, 37.5)  # inner and outer end of the triangular legs
CONNECTOR_LEG_WIDTH = 8.4
CONNECTOR_RING_Z = (
    27.5,
    34.5,
    45.0,
)  # bottom of the wide ring, of the narrow ring, top
CONNECTOR_RING_RADII = (
    37.5,
    33.0,
    25.0,
)  # outside of the wide and the narrow ring, inside
CONNECTOR_CABLE_HOLE = (
    10.0,
    6.7,
    2.5,
)  # radius, y of the middle, half width of the slot


def connector_plate() -> Manifold:
    """Round hub with six arms that flare up, the cable hole with its slot and the peg holes."""
    reach0, reach1, half0, half1 = CONNECTOR_ARM
    hub = Manifold.cylinder(CONNECTOR_PLATE, CONNECTOR_HUB_RADIUS, circular_segments=96)
    arms = []
    for k in range(6):
        low = CrossSection(
            [[(0, -half0), (reach0, -half0), (reach0, half0), (0, half0)]]
        )
        top = CrossSection(
            [[(0, -half1), (reach1, -half1), (reach1, half1), (0, half1)]]
        )
        pair = [
            Manifold.extrude(low, 0.01),
            Manifold.extrude(top, 0.01).translate((0, 0, CONNECTOR_PLATE - 0.01)),
        ]
        arms.append(Manifold.batch_hull(pair).rotate((0, 0, 60.0 * k)))
    plate = Manifold.batch_boolean([hub, *arms], 0)
    radius, y, half = CONNECTOR_CABLE_HOLE
    hole = CrossSection.circle(radius, 64).translate((0, y))
    slot = CrossSection.square((2 * half, 40.0)).translate((-half, y))
    plate -= Manifold.extrude(hole + slot, 3 * CONNECTOR_PLATE).translate(
        (0, 0, -CONNECTOR_PLATE)
    )
    d = d_shape(PEG_WIDTH, PEG_LENGTH, PEG_FLAT_Y)
    for x in (PEG_X, -PEG_X):
        plate -= Manifold.extrude(d, 3 * CONNECTOR_PLATE).translate(
            (x, 0, -CONNECTOR_PLATE)
        )
    return plate


def connector_cage() -> Manifold:
    """Six legs from the arm tips up to the ring that holds the shade, and the ring."""
    z0, z1, z2 = CONNECTOR_RING_Z
    outer, narrow, inner = CONNECTOR_RING_RADII
    ring = Manifold.revolve(
        CrossSection(
            [
                [
                    (inner + 4.5, z0),
                    (outer, z0),
                    (outer, z1),
                    (narrow, z1),
                    (narrow, z2),
                    (inner, z2),
                    (inner, z1 - 1.5),
                ]
            ]
        ),
        96,
    )
    r0, r1 = CONNECTOR_LEG_RADII
    half = CONNECTOR_LEG_WIDTH / 2
    leg = CrossSection([[(r1, 0), (r0, half), (r0, -half)]])
    leg = Manifold.extrude(leg, z0 - CONNECTOR_PLATE + 0.5).translate(
        (0, 0, CONNECTOR_PLATE - 0.5)
    )
    legs = [leg.rotate((0, 0, 60.0 * k)) for k in range(6)]
    return Manifold.batch_boolean([ring, *legs], 0)


def connector_preview() -> Manifold:
    """The stand-in connector and its two pegs, standing on the neck top (preview only)."""
    peg = build_peg().translate((0, PEG_FLAT_Y + PEG_INSET, -PEG_OUT))
    pegs = [peg.translate((x, 0, 0)) for x in (PEG_X, -PEG_X)]
    connector = connector_plate() + connector_cage()
    return Manifold.compose([connector, *pegs]).translate((0, 0, TOTAL_HEIGHT))


def check_connector(parts: dict[str, Manifold], connector: Manifold) -> None:
    """The connector must not overlap any part of the stand (the pegs sit in their holes)."""
    if connector.is_empty():
        raise ValueError("the connector is empty")
    for name, part in parts.items():
        overlap = (part ^ connector).volume()
        if overlap > MIN_PIECE_VOLUME:
            raise ValueError(f"the connector overlaps the {name} by {overlap:.1f} mm3")


def groove_exit_y(body: Manifold) -> float:
    """Y where the small groove in the underside leaves the body at the back."""
    roof = FEET_HEIGHT + W_HEIGHT + CABLE_GROOVE[1]
    beside = CrossSection.square((0.1, 100.0)).translate((2.0, CHANNEL_Y[1]))
    return (body.slice(roof - 0.05) ^ beside).bounds()[3]


def tail_funnel(start_y: float, parts: dict[str, Manifold]) -> Manifold:
    """Half of the lower cone of a spinning top, with the channel for the cable.

    A solid of revolution whose profile is a tractrix (concave, a big flare at the
    root and a long thin neck), cut in half along its axis. The axis starts at the
    bottom of the body (where the underside rises) and runs back and down to touch the
    table at TAIL_TIP_Y. The flat face of the half, with the channel in it, is the
    underside. In front of the root disc it continues as a half cylinder.
    """
    start = np.array([start_y, FEET_HEIGHT])
    end = np.array([TAIL_TIP_Y, 0.0])
    axis_length = float(np.linalg.norm(end - start))
    angle = tail_axis(parts["body"])[1]
    a = TAIL_ROOT_RADIUS
    s_end = math.acosh(a / TAIL_TIP_RADIUS)
    s = np.linspace(0.0, s_end, TAIL_STEPS)
    radius = a / np.cosh(s)
    along = a * (s - np.tanh(s))
    along *= axis_length / along[-1]
    front = 30.0
    outline = [(0.0, -front), (a, -front)]
    outline += [(float(r), float(y)) for r, y in zip(radius, along, strict=True)]
    outline.append((0.0, float(along[-1])))
    cone = Manifold.revolve(CrossSection([outline]), TAIL_SEGMENTS)
    cone = cone ^ Manifold.cube((100.0, 100.0, 300.0), center=False).translate(
        (-50.0, -100.0, -100.0)
    )
    # The channel for the cable in the flat face: an arch of two 45 degree slopes.
    width, wall = TAIL_CABLE_CUT
    half = width / 2
    arch = CrossSection(
        [
            [
                (-half, 5.0),
                (-half, -wall),
                (0.0, -wall - 1.4 * half),
                (half, -wall),
                (half, 5.0),
            ]
        ]
    )
    cone -= Manifold.extrude(arch, axis_length + 40.0).translate((0, 0, -front - 10.0))
    cone = cone.rotate((-(90.0 + angle), 0, 0))
    cone = cone.translate((0.0, float(start[0]), float(start[1])))
    return cone ^ Manifold.cube((100.0, 200.0, 50.0), center=False).translate(
        (-50.0, start_y, 0.0)
    )


def build_tail(parts: dict[str, Manifold]) -> Manifold:
    """The tail in its assembled position, from the body and the feet.

    A funnel (see tail_funnel) that sits against the lower back of the body and touches
    the table with its tip. The rib is the part of the funnel that fills the small
    groove of the body.
    """
    body = parts["body"]
    roof = FEET_HEIGHT + W_HEIGHT + CABLE_GROOVE[1]
    exit_y = groove_exit_y(body)
    tail = tail_funnel(tail_axis(body)[0], parts)
    feet = [parts["foot-left"].project(), parts["foot-right"].project()]
    for foot in feet:
        tail -= Manifold.extrude(foot.offset(TAIL_FEET_GAP, JoinType.Round, 64), 30.0)
    # The rib: what fills the small groove of the body, a little narrower and lower.
    rib_top = roof - TAIL_RIB_GAP
    tail -= Manifold.cube((10.0, exit_y, 10.0), center=False).translate(
        (-5.0, 0.0, rib_top)
    )
    gap = TAIL_BODY_GAP
    for shift in ((gap, 0, 0), (-gap, 0, 0), (0, gap, 0), (0, 0, -gap)):
        tail -= body.translate(shift)
    return tail


def tail_axis(body: Manifold) -> tuple[float, float]:
    """Where the axis of the tail starts (Y, at the height of the bottom of the body)
    and its angle down to the table, in degrees."""
    roof = FEET_HEIGHT + W_HEIGHT + CABLE_GROOVE[1]
    start_y = groove_exit_y(body) - (roof - FEET_HEIGHT)
    return start_y, math.degrees(math.atan2(FEET_HEIGHT, TAIL_TIP_Y - start_y))


def tail_print_orientation(parts: dict[str, Manifold]) -> Manifold:
    """The tail on its flat underside, which is tilted in the assembly."""
    angle = tail_axis(parts["body"])[1]
    return on_bed(parts["tail"].rotate((angle, 0, 0)))


def drop_slivers(solid: Manifold) -> Manifold:
    """Remove the zero-volume specks that coincident surfaces leave behind in booleans."""
    pieces = [piece for piece in solid.decompose() if piece.volume() > MIN_PIECE_VOLUME]
    return Manifold.compose(pieces)


def build() -> dict[str, Manifold]:
    """The parts in their assembled positions."""
    reset_scene()
    right = build_foot()
    builders = {
        "body": build_body,
        "tummy": build_tummy,
        "foot-left": lambda: right.mirror((1, 0, 0)),
        "foot-right": lambda: right,
        "collar": build_collar,
        "pack": build_pack,
    }
    parts = {name: drop_slivers(builder()) for name, builder in builders.items()}
    parts["tail"] = drop_slivers(build_tail(parts))
    return parts


def on_bed(part: Manifold) -> Manifold:
    """Move the part down or up until it sits on Z = 0 (Blender's meshes are 32 bit floats)."""
    return part.translate((0, 0, -part.bounding_box()[2]))


def print_orientation(parts: dict[str, Manifold]) -> dict[str, Manifold]:
    """Each part as it prints.

    The body and pack upright, the tummy on its flat back, the feet flat and the
    collar upside down on its top.
    """
    plane = pocket_plane()
    return {
        "body": parts["body"].translate((0, 0, -FEET_HEIGHT)),
        "tummy": parts["tummy"].rotate((-90, 0, 0)).translate((0, 0, plane)),
        "foot-left": parts["foot-left"],
        "foot-right": parts["foot-right"],
        "collar": on_bed(parts["collar"].rotate((180, 0, 0))),
        "pack": parts["pack"],
        "peg": print_peg(),
        "tail": tail_print_orientation(parts),
    }


def plate_parts(printed: dict[str, Manifold]) -> list[Manifold]:
    """Everything on the print plate: the parts and two pegs."""
    return [*printed.values(), printed["peg"]]


def narrowest_width(body: Manifold) -> float:
    """Smallest x or y extent of any layer above the rounded W of the underside."""
    narrowest = math.inf
    z0, z1 = FEET_HEIGHT + W_HEIGHT, body.bounding_box()[5]
    for z in zs(z0 + 0.01, z1 - 0.01):
        x0, y0, x1, y1 = body.slice(z).bounds()
        narrowest = min(narrowest, x1 - x0, y1 - y0)
    return narrowest


def material_grams(parts: list[Manifold]) -> float:
    """Shell of SHELL mm all over, plus INFILL of the rest."""
    total = 0.0
    for part in parts:
        shell = min(part.surface_area() * SHELL, part.volume())
        total += shell + INFILL * (part.volume() - shell)
    return total / 1000 * PLA_DENSITY


STAND_PARTS = ("body", "tummy", "foot-left", "foot-right", "collar", "pack")


def balance_point(parts: dict[str, Manifold]) -> tuple[float, float]:
    """XY of the center of mass of the stand (without the tail), as if it were solid."""
    total, cx, cy = 0.0, 0.0, 0.0
    for name in STAND_PARTS:
        mesh = parts[name].to_mesh()
        v = mesh.vert_properties[:, :3].astype(float)
        a, b, c = (v[mesh.tri_verts[:, i]] for i in range(3))
        volume = (
            np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
        )  # tetrahedra to the origin
        center = (a + b + c) / 4
        total += volume.sum()
        cx += (volume * center[:, 0]).sum()
        cy += (volume * center[:, 1]).sum()
    return cx / total, cy / total


def support_edges(
    parts: dict[str, Manifold], names: list[str], point: tuple[float, float]
) -> dict[str, float]:
    """Distance from ``point`` to the edge of the support polygon in each direction.

    The support polygon is the hull of everything that touches the table.
    """
    touching = [parts[name].slice(0.05) for name in names]
    hull = CrossSection.batch_boolean(touching, OpType.Add).hull()
    x, y = point
    far = 500.0
    lines = {
        "front": CrossSection.square((0.02, far)).translate((x - 0.01, -far)),
        "back": CrossSection.square((0.02, far)).translate((x - 0.01, 0.0)),
        "left": CrossSection.square((far, 0.02)).translate((-far, y - 0.01)),
        "right": CrossSection.square((far, 0.02)).translate((0.0, y - 0.01)),
    }
    edges = {}
    for side, line in lines.items():
        x0, y0, x1, y1 = (hull ^ line).bounds()
        edges[side] = {
            "front": y - y0,
            "back": y1 - y,
            "left": x - x0,
            "right": x1 - x,
        }[side]
    return edges


def check(parts: dict[str, Manifold]) -> None:
    for name, part in parts.items():
        if len(part.decompose()) != 1:
            raise ValueError(f"the {name} must be one connected solid")
    names = list(parts)
    for i, first in enumerate(names):
        for second in names[i + 1 :]:
            overlap = (parts[first] ^ parts[second]).volume()
            if overlap > MIN_PIECE_VOLUME:
                raise ValueError(
                    f"the {first} and the {second} overlap by {overlap:.1f} mm3"
                )
    narrowest = narrowest_width(parts["body"] + parts["tummy"])
    if narrowest < NECK_WIDTH - 0.05:
        raise ValueError(
            f"the body with its tummy is only {narrowest:.2f} mm wide somewhere"
        )
    for name, part in print_orientation(parts).items():
        assert_printable(part)
        z, area = assert_supported(part)
        print(
            f"{name}: printable, worst unsupported layer {area:.2f} mm2 at z = {z:.1f}"
        )


def main() -> None:
    parts = build()
    check(parts)
    layers = [(parts["body"], BLACK), (parts["tummy"], WHITE)]
    layers += [(parts["foot-left"], YELLOW), (parts["foot-right"], YELLOW)]
    layers += [(parts["collar"], TURQUOISE), (parts["pack"], PACK_WHITE)]
    layers += [(parts["tail"], BLACK)]
    write_colored_stl(layers, COMBINED_OUTPUT, "combined")
    connector = connector_preview()
    check_connector(parts, connector)
    write_colored_stl(
        [*layers, (connector, CONNECTOR_GREY)], PREVIEW_OUTPUT, "preview-with-connector"
    )
    printed = print_orientation(parts)
    plate = layout_on_plate(plate_parts(printed), PLATE_GAP, columns=PLATE_COLUMNS)
    assert_printable(plate)
    write_stl(plate, PLATE_OUTPUT, "penguin-lamp")
    for name, part in printed.items():
        write_stl(part, DIRECTORY / PART_FILES[name], f"penguin-lamp {name}")
    x0, y0, z0, x1, y1, z1 = Manifold.compose(list(parts.values())).bounding_box()
    print(f"assembled size {x1 - x0:.1f} x {y1 - y0:.1f} x {z1 - z0:.1f} mm")
    for name, part in printed.items():
        a, b, c, d, e, f = part.bounding_box()
        print(
            f"{name}: {d - a:.1f} x {e - b:.1f} x {f - c:.1f} mm, {part.volume() / 1000:.1f} cm3, area {part.surface_area() / 100:.0f} cm2"
        )
    point = balance_point(parts)
    print(f"balance point x = {point[0]:.1f}, y = {point[1]:.1f} mm")
    for label, names in (
        ("without the tail", ["foot-left", "foot-right", "pack"]),
        ("with the tail", ["foot-left", "foot-right", "pack", "tail"]),
    ):
        edges = support_edges(parts, names, point)
        text = ", ".join(f"{side} {d:.1f}" for side, d in edges.items())
        print(f"balance point to the edge of the support, {label}: {text} mm")
    pegs = [build_peg()] * 2
    print(f"material about {material_grams([*parts.values(), *pegs]):.0f} g")


if __name__ == "__main__":
    main()
