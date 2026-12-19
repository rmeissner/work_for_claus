"""Lamp fittings shared by the table lamps (penguin, roxi).

The lamps stand on a "Loopy Lamp" MH001 connector that sits on the flat neck top
of the body. This module holds what the lamps have in common: the D-shaped peg
holes and the printed pegs, the cable channel, the 3 mm glue pins and holes, a
simple stand-in of the connector for previews, and the stability and material
estimates. All dimensions are in millimeters; a lamp faces -Y and stands on Z = 0.
"""

import math

import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, OpType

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

# Connector stand-in: an approximate stand-in for the third-party "Loopy Lamp" MH001
# connector, only to show proportions in the preview. It is not the real model and not
# for printing. Sizes were measured on the real part; the origin is the middle of its hub.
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

# Material estimate: shell and 15% infill inside.
SHELL = 1.6
INFILL = 0.15
PLA_DENSITY = 1.24  # g/cm3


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
    return (
        Manifold.extrude(pin_profile().translate((x, z)), PIN_LENGTH + 1)
        .rotate((90, 0, 0))
        .translate((0, y + 1, 0))
    )


def back_hole(x: float, z: float, y: float) -> Manifold:
    """Hole going from the plane ``y`` towards the front."""
    cylinder = Manifold.cylinder(HOLE_DEPTH + 1, hole_radius(), circular_segments=32)
    return cylinder.rotate((90, 0, 0)).translate((x, y + 1, z))


def d_shape(width: float, length: float, flat_y: float) -> CrossSection:
    """A D: the flat side to the front (-Y) at ``flat_y``, a round end at the back."""
    r = width / 2
    flat = CrossSection.square((width, 0.01)).translate((-r, flat_y))
    end = CrossSection.circle(r, 48).translate((0, flat_y + length - r))
    return CrossSection.batch_hull([flat, end])


def peg_hole_profile() -> CrossSection:
    """The hole for a peg in the neck: the same D as the holes in the connector."""
    return d_shape(PEG_WIDTH, PEG_LENGTH, PEG_FLAT_Y)


def peg_holes(top_z: float) -> Manifold:
    """The two D-shaped holes in the neck top, at height ``top_z`` that take the pegs of the connector."""
    d = Manifold.extrude(peg_hole_profile(), PEG_DEPTH + 1)
    d = d.translate((0, 0, top_z - PEG_DEPTH))
    return d.translate((PEG_X, 0, 0)) + d.translate((-PEG_X, 0, 0))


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


def connector_preview(top_z: float) -> Manifold:
    """The stand-in connector and its two pegs, standing on the neck top at height ``top_z`` (preview only)."""
    peg = build_peg().translate((0, PEG_FLAT_Y + PEG_INSET, -PEG_OUT))
    pegs = [peg.translate((x, 0, 0)) for x in (PEG_X, -PEG_X)]
    connector = connector_plate() + connector_cage()
    return Manifold.compose([connector, *pegs]).translate((0, 0, top_z))


def check_connector(
    parts: dict[str, Manifold], connector: Manifold, min_volume: float = 1.0
) -> None:
    """The connector must not overlap any part of the stand (the pegs sit in their holes)."""
    if connector.is_empty():
        raise ValueError("the connector is empty")
    for name, part in parts.items():
        overlap = (part ^ connector).volume()
        if overlap > min_volume:
            raise ValueError(f"the connector overlaps the {name} by {overlap:.1f} mm3")


def material_grams(parts: list[Manifold]) -> float:
    """Shell of SHELL mm all over, plus INFILL of the rest."""
    total = 0.0
    for part in parts:
        shell = min(part.surface_area() * SHELL, part.volume())
        total += shell + INFILL * (part.volume() - shell)
    return total / 1000 * PLA_DENSITY


def balance_point(
    parts: dict[str, Manifold], names: tuple[str, ...]
) -> tuple[float, float]:
    """XY of the center of mass of the named parts, as if it were solid."""
    total, cx, cy = 0.0, 0.0, 0.0
    for name in names:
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
