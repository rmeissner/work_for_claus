"""Holders that clip over a bed railing, for a toy hammer and shield.

Run from the repository root: ``python models/thor-holder/generate.py``.
All dimensions are in millimeters. The clip is a side profile: X points away from the bed
and Y up, with X = 0 on the railing's outer face and Y = 0 on its top edge. It is extruded
along the railing, so it prints lying on its side.

The weapon holder, for the hammer and the axe, comes with three gaps for the handle. It is
two mirrored halves glued together: one has pins on its joint face, the other the holes for
them. A half is built with its outer side face on Z = 0 and its joint face on top, as it
prints.

The shield holder is one part: a hook for the shield's handle with a stop below it, which
touches the shield's back so that it can't swing around the handle.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from manifold3d import CrossSection, JoinType, Manifold
from stlkit import (
    assert_printable,
    assert_rounded,
    assert_supported,
    extrude,
    layout_on_plate,
    round_corners,
    write_colored_stl,
    write_stl,
)
from stlkit.lamps import HOLE_DEPTH, HOLE_DIAMETER, PIN_LENGTH
from stlkit.shapes import CIRCLE_SEGMENTS

RAILING_THICKNESS = 20.0
RAILING_HEIGHT = 80.0

SLOT_WIDTH = 20.0  # exactly the railing's thickness, so the clip sits tight
TOP_THICKNESS = 6.0
FRONT_THICKNESS = 6.0
FRONT_LENGTH = 80.0  # below the railing's top edge
BACK_THICKNESS = 5.0
BACK_LENGTH = 40.0  # below the railing's top edge
TEST_WIDTH = 10.0  # of the test piece, along the railing
CORNER_RADIUS = 2.4  # convex corners of the side profile; just under half the back leg
EDGE_CHAMFER = 1.0  # 45 degrees on both side faces; prints without supports
MAX_OVERLAP = 0.01  # mm³; the clip's faces touch the railing

# The toy hammer. Its head lies on the prongs, its handle hangs down between them.
HEAD_LENGTH = 140.0  # along the railing
HEAD_DEPTH = 65.0
HEAD_HEIGHT = 65.0
HANDLE_DIAMETER = 25.0
HANDLE_LENGTH = 250.0

SEAT_Y = -40.0  # top of the prongs, where the head rests
SEAT_DEPTH = 69.0  # from the front plate to the lip: 2 play on each side of the head
LIP_THICKNESS = 6.0
LIP_HEIGHT = 10.0
PRONG_END_HEIGHT = 10.0  # of the prong's front end below the seat
BRACE_FOOT = 6.0  # where the brace starts, in front of the plate's bottom
PRONG_WIDTH = 14.0  # along the railing
PRONG_GAPS = (30.0, 40.0, 50.0)  # between the prongs, one version of the holder each

# Glue pins across the joint, at (x, y) of the profile where the clip is 6 thick, which
# leaves 1.3 around a hole. A pin is shorter than its hole, so the joint faces close.
PIN_POSITIONS = ((-14.0, 3.0), (3.0, -25.0), (3.0, -72.0))
PIN_DIAMETER = HOLE_DIAMETER  # of pins and holes alike: a tight fit, to be sanded
PIN_BEVEL = 0.4  # 45 degree lead-in on the pin's tip

# The toy shield. Its horizontal handle lies in the hook, behind it is the shield's plate.
SHIELD_HANDLE_DIAMETER = 25.0
SHIELD_HANDLE_LENGTH = 80.0  # free length between its mounts
SHIELD_GAP = 30.0  # between the handle and the back of the plate
SHIELD_THICKNESS = 20.0
SHIELD_DIAMETER = 300.0  # only an example for the preview; shape and size are unknown
MOUNT_LENGTH = 10.0  # of the stand-in's handle mounts, along the handle

HOOK_WIDTH = 50.0  # along the railing
BOWL_DIAMETER = 26.5  # round seat for the handle, open from above
BOWL_Y = -32.0  # its center
HOOK_LIP_THICKNESS = 8.0
HOOK_LIP_HEIGHT = 6.0  # above the bowl's center
STOP_HEIGHT = 8.0  # of the stop's face, up from the plate's bottom
STOP_CLEARANCE = 1.0  # to the shield's back, which the stop expects to be flat

BOWL_X = FRONT_THICKNESS + BOWL_DIAMETER / 2  # the bowl reaches back to the plate
# The handle rests on the bottom of the bowl.
SHIELD_HANDLE_Y = BOWL_Y - (BOWL_DIAMETER - SHIELD_HANDLE_DIAMETER) / 2
SHIELD_BACK_X = BOWL_X + SHIELD_HANDLE_DIAMETER / 2 + SHIELD_GAP
STOP_REACH = SHIELD_BACK_X - STOP_CLEARANCE

PLATE_GAP = 6.0
RAILING_PREVIEW_LENGTH = 200.0
HOLDER_RED = (200, 40, 40)
WOOD = (214, 172, 112)
HEAD_GREY = (150, 150, 158)
HANDLE_BROWN = (110, 70, 40)
SHIELD_BLUE = (40, 80, 170)

TEST_OUTPUT = Path(__file__).with_name("test-clip.stl")
HAMMER_PREVIEW_OUTPUT = Path(__file__).with_name("hammer-preview.stl")
SHIELD_OUTPUT = Path(__file__).with_name("shield-holder.stl")
SHIELD_PREVIEW_OUTPUT = Path(__file__).with_name("shield-preview.stl")


def _rectangle(x0: float, y0: float, x1: float, y1: float) -> CrossSection:
    return CrossSection.square((x1 - x0, y1 - y0)).translate((x0, y0))


def clip_profile() -> CrossSection:
    """Upside-down U over the railing: front plate, top and back leg.

    Convex corners are rounded; the slot's two inner corners stay sharp, so the square
    railing seats fully.
    """
    front = _rectangle(0, -FRONT_LENGTH, FRONT_THICKNESS, TOP_THICKNESS)
    top = _rectangle(-SLOT_WIDTH, 0, 0, TOP_THICKNESS)
    back = _rectangle(
        -SLOT_WIDTH - BACK_THICKNESS, -BACK_LENGTH, -SLOT_WIDTH, TOP_THICKNESS
    )
    rounded = round_corners(front + top + back, CORNER_RADIUS)
    # Rounding leaves slivers in the inner corners; cut the slot out again.
    return rounded - _rectangle(-SLOT_WIDTH, -FRONT_LENGTH, 0, 0)


def railing_profile() -> CrossSection:
    """Stand-in of the railing's cross section."""
    return _rectangle(-RAILING_THICKNESS, -RAILING_HEIGHT, 0, 0)


def chamfered_prism(profile: CrossSection, width: float) -> Manifold:
    """Extrude ``profile`` to ``width`` with EDGE_CHAMFER around both side faces.

    The profile shrunk by the chamfer is grown again by a double cone, which restores
    the outline at mid width and keeps inner corners sharp.
    """
    core = profile.offset(
        -EDGE_CHAMFER, JoinType.Round, circular_segments=CIRCLE_SEGMENTS
    )
    cone = Manifold.extrude(
        CrossSection.circle(EDGE_CHAMFER, CIRCLE_SEGMENTS),
        EDGE_CHAMFER,
        scale_top=(0, 0),
    )
    double_cone = cone + cone.mirror((0, 0, 1))
    core_solid = extrude(core, width - 2 * EDGE_CHAMFER)
    return core_solid.translate((0, 0, EDGE_CHAMFER)).minkowski_sum(double_cone)


def assert_clears_railing(holder: Manifold) -> None:
    """Raise ``ValueError`` if the holder, still in profile coordinates, cuts the railing."""
    _, _, z0, _, _, z1 = holder.bounding_box()
    railing = extrude(railing_profile(), z1 - z0).translate((0, 0, z0))
    overlap = (holder ^ railing).volume()
    if overlap > MAX_OVERLAP:
        raise ValueError(f"holder overlaps the railing by {overlap:.2f} mm³")


def assert_clears_toy(holder: Manifold, toy: Manifold, name: str) -> None:
    """Raise ``ValueError`` if the holder cuts the toy's stand-in."""
    overlap = (holder ^ toy).volume()
    if overlap > MAX_OVERLAP:
        raise ValueError(f"holder overlaps the {name} by {overlap:.2f} mm³")


def test_clip() -> Manifold:
    """A narrow slice of the bare clip, to try the slot on the railing."""
    return chamfered_prism(clip_profile(), TEST_WIDTH)


def weapon_holder_profile() -> CrossSection:
    """The clip with a prong: a flat seat with a lip, braced to the plate's bottom."""
    seat_end = FRONT_THICKNESS + SEAT_DEPTH
    tip = seat_end + LIP_THICKNESS
    prong = CrossSection(
        [
            [
                (0, -FRONT_LENGTH),
                (FRONT_THICKNESS + BRACE_FOOT, -FRONT_LENGTH),
                (tip, SEAT_Y - PRONG_END_HEIGHT),
                (tip, SEAT_Y + LIP_HEIGHT),
                (seat_end, SEAT_Y + LIP_HEIGHT),
                (seat_end, SEAT_Y),
                (0, SEAT_Y),
            ]
        ]
    )
    rounded = round_corners(clip_profile() + prong, CORNER_RADIUS)
    # As in clip_profile: keep the slot and the head's seat free of slivers.
    slot = _rectangle(-SLOT_WIDTH, -FRONT_LENGTH, 0, 0)
    seat = _rectangle(FRONT_THICKNESS, SEAT_Y, seat_end, TOP_THICKNESS)
    return rounded - slot - seat


def half_width(gap: float) -> float:
    """Width of one half along the railing; its joint face is at this height."""
    return gap / 2 + PRONG_WIDTH


def half_bodies() -> list[Manifold]:
    """The clip with the prong on its outer side, without pins or holes, for every gap."""
    prong = chamfered_prism(weapon_holder_profile(), PRONG_WIDTH)
    # Extruded past the joint faces and trimmed, so they are flat and full size.
    clip = chamfered_prism(clip_profile(), half_width(max(PRONG_GAPS)) + EDGE_CHAMFER)
    return [
        prong + clip.trim_by_plane((0, 0, -1), -half_width(gap)) for gap in PRONG_GAPS
    ]


def pin_circle() -> CrossSection:
    """Cross section of the pins and of their holes."""
    return CrossSection.circle(PIN_DIAMETER / 2, CIRCLE_SEGMENTS)


def pin_half(half: Manifold, joint: float) -> Manifold:
    """The half with the pins standing on its joint face, at height ``joint``."""
    tip = 1 - PIN_BEVEL / (PIN_DIAMETER / 2)
    shaft = extrude(pin_circle(), PIN_LENGTH - PIN_BEVEL + 1)  # sunk 1 mm
    bevel = Manifold.extrude(pin_circle(), PIN_BEVEL, scale_top=(tip, tip))
    pin = shaft + bevel.translate((0, 0, PIN_LENGTH - PIN_BEVEL + 1))
    for x, y in PIN_POSITIONS:
        half += pin.translate((x, y, joint - 1))
    return half


def hole_half(half: Manifold, joint: float) -> Manifold:
    """The half with the holes, before mirroring: it goes on the other side."""
    hole = extrude(pin_circle(), HOLE_DEPTH + 1)
    for x, y in PIN_POSITIONS:
        half -= hole.translate((x, y, joint - HOLE_DEPTH))
    return half


def hammer_stand_in() -> tuple[Manifold, Manifold]:
    """Head and handle of the hammer where they hang, in profile coordinates."""
    x = FRONT_THICKNESS + SEAT_DEPTH / 2
    head = Manifold.cube((HEAD_DEPTH, HEAD_HEIGHT, HEAD_LENGTH)).translate(
        (x - HEAD_DEPTH / 2, SEAT_Y, -HEAD_LENGTH / 2)
    )
    handle = Manifold.cylinder(
        HANDLE_LENGTH, HANDLE_DIAMETER / 2, circular_segments=CIRCLE_SEGMENTS
    )
    return head, handle.rotate((90, 0, 0)).translate((x, SEAT_Y, 0))


def shield_profile() -> CrossSection:
    """The clip with a hook: a round bowl behind a lip, braced out to the stop."""
    bowl_front = FRONT_THICKNESS + BOWL_DIAMETER
    lip_front = bowl_front + HOOK_LIP_THICKNESS
    lip_top = BOWL_Y + HOOK_LIP_HEIGHT
    hook = CrossSection(
        [
            [
                (0, -FRONT_LENGTH),
                (STOP_REACH, -FRONT_LENGTH),
                (STOP_REACH, STOP_HEIGHT - FRONT_LENGTH),
                (lip_front, BOWL_Y),
                (lip_front, lip_top),
                (0, lip_top),
            ]
        ]
    )
    bowl = CrossSection.circle(BOWL_DIAMETER / 2, CIRCLE_SEGMENTS)
    mouth = _rectangle(FRONT_THICKNESS, BOWL_Y, bowl_front, TOP_THICKNESS)
    opening = bowl.translate((BOWL_X, BOWL_Y)) + mouth
    # Opened before rounding, so the lip's inner corner gets rounded as well.
    rounded = round_corners(clip_profile() + hook - opening, CORNER_RADIUS)
    # As in clip_profile: keep the slot and the handle's seat free of slivers.
    slot = _rectangle(-SLOT_WIDTH, -FRONT_LENGTH, 0, 0)
    return rounded - slot - opening


def shield_stand_in() -> tuple[Manifold, Manifold, Manifold]:
    """Plate, handle and mounts of the shield where they hang, in profile coordinates."""
    plate = Manifold.cylinder(
        SHIELD_THICKNESS, SHIELD_DIAMETER / 2, circular_segments=CIRCLE_SEGMENTS
    )
    plate = plate.rotate((0, 90, 0)).translate((SHIELD_BACK_X, SHIELD_HANDLE_Y, 0))
    r = SHIELD_HANDLE_DIAMETER / 2
    handle = Manifold.cylinder(
        SHIELD_HANDLE_LENGTH, r, circular_segments=CIRCLE_SEGMENTS, center=True
    ).translate((BOWL_X, SHIELD_HANDLE_Y, 0))
    mount = Manifold.cube(
        (SHIELD_BACK_X - BOWL_X + r, SHIELD_HANDLE_DIAMETER, MOUNT_LENGTH)
    ).translate((BOWL_X - r, SHIELD_HANDLE_Y - r, SHIELD_HANDLE_LENGTH / 2))
    return plate, handle, mount + mount.mirror((0, 0, 1))


def upright(part: Manifold, lowest_y: float) -> Manifold:
    """From profile coordinates to standing as on the bed, ``lowest_y`` on Z = 0."""
    return part.rotate((90, 0, 0)).translate((0, 0, -lowest_y))


def railing_piece() -> Manifold:
    """The piece of railing in the previews, in profile coordinates."""
    piece = extrude(railing_profile(), RAILING_PREVIEW_LENGTH)
    return piece.translate((0, 0, -RAILING_PREVIEW_LENGTH / 2))


def build_weapon_holder(body: Manifold, gap: float) -> Manifold:
    """Check the weapon holder with this gap, write its print plate and return it assembled."""
    joint = half_width(gap)
    pins, holes = pin_half(body, joint), hole_half(body, joint)
    mirrored = holes.mirror((0, 1, 0))  # the mirrored half, also on its outer face
    for part in (pins, mirrored):
        assert_supported(part)
    # Turned by 90 degrees, both halves fit in one row.
    halves = [part.rotate((0, 0, 90)) for part in (pins, mirrored)]
    plate = layout_on_plate(halves, PLATE_GAP)
    assert_printable(plate)

    left = pins.translate((0, 0, -joint))
    right = holes.translate((0, 0, -joint)).mirror((0, 0, 1))
    overlap = (left ^ right).volume()
    if overlap > MAX_OVERLAP:
        raise ValueError(f"the halves overlap by {overlap:.2f} mm³")
    holder = left + right
    head, handle = hammer_stand_in()
    assert_clears_railing(holder)
    assert_clears_toy(holder, head + handle, "hammer")

    name = f"weapon-holder-{gap:.0f}mm"
    output = Path(__file__).with_name(f"{name}.stl")
    write_stl(plate, output, name)
    print(f"wrote {output}")
    return holder


def write_hammer_preview(holder: Manifold) -> None:
    """Write the preview of the holder on the railing with the hammer in it."""
    head, handle = hammer_stand_in()
    lowest_y = SEAT_Y - HANDLE_LENGTH  # the end of the hammer's handle
    write_colored_stl(
        [
            (upright(holder, lowest_y), HOLDER_RED),
            (upright(railing_piece(), lowest_y), WOOD),
            (upright(head, lowest_y), HEAD_GREY),
            (upright(handle, lowest_y), HANDLE_BROWN),
        ],
        HAMMER_PREVIEW_OUTPUT,
        "hammer-preview",
    )
    print(f"wrote {HAMMER_PREVIEW_OUTPUT}")


def build_shield_holder() -> None:
    """Check the shield holder and write it, lying on its side, and its preview."""
    part = chamfered_prism(shield_profile(), HOOK_WIDTH)
    assert_printable(part)
    assert_supported(part)

    holder = part.translate((0, 0, -HOOK_WIDTH / 2))
    plate, handle, mounts = shield_stand_in()
    assert_clears_railing(holder)
    assert_clears_toy(holder, plate + handle + mounts, "shield")

    write_stl(part, SHIELD_OUTPUT, "shield-holder")
    print(f"wrote {SHIELD_OUTPUT}")
    lowest_y = SHIELD_HANDLE_Y - SHIELD_DIAMETER / 2  # the shield's lower edge
    write_colored_stl(
        [
            (upright(holder, lowest_y), HOLDER_RED),
            (upright(railing_piece(), lowest_y), WOOD),
            (upright(plate, lowest_y), SHIELD_BLUE),
            (upright(handle, lowest_y), HANDLE_BROWN),
            (upright(mounts, lowest_y), HEAD_GREY),
        ],
        SHIELD_PREVIEW_OUTPUT,
        "shield-preview",
    )
    print(f"wrote {SHIELD_PREVIEW_OUTPUT}")


def main() -> None:
    assert_rounded(clip_profile(), CORNER_RADIUS)
    assert_rounded(weapon_holder_profile(), CORNER_RADIUS)
    assert_rounded(shield_profile(), CORNER_RADIUS)
    clip = test_clip()
    assert_printable(clip)
    assert_supported(clip)
    assert_clears_railing(clip)
    write_stl(clip, TEST_OUTPUT, "test-clip")
    print(f"wrote {TEST_OUTPUT}")
    holders = [
        build_weapon_holder(body, gap)
        for body, gap in zip(half_bodies(), PRONG_GAPS, strict=True)
    ]
    write_hammer_preview(holders[0])  # the smallest gap fits the hammer best
    build_shield_holder()


if __name__ == "__main__":
    main()
