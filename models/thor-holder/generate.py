"""Holders that clip over a bed railing, for a toy hammer and shield: so far the clip.

Run from the repository root: ``python models/thor-holder/generate.py``.
All dimensions are in millimeters. The clip is a side profile: X points away from the bed
and Y up, with X = 0 on the railing's outer face and Y = 0 on its top edge. It is extruded
along the railing, so it prints lying on its side.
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
    round_corners,
    write_stl,
)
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

TEST_OUTPUT = Path(__file__).with_name("test-clip.stl")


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


def test_clip() -> Manifold:
    """A narrow slice of the bare clip, to try the slot on the railing."""
    return chamfered_prism(clip_profile(), TEST_WIDTH)


def main() -> None:
    assert_rounded(clip_profile(), CORNER_RADIUS)
    clip = test_clip()
    assert_printable(clip)
    assert_supported(clip)
    assert_clears_railing(clip)
    write_stl(clip, TEST_OUTPUT, "test-clip")
    print(f"wrote {TEST_OUTPUT}")


if __name__ == "__main__":
    main()
