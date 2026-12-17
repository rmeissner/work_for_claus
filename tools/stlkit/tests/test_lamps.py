import math

import pytest
from manifold3d import Manifold
from stlkit.lamps import (
    PEG_FLAT_Y,
    PEG_LENGTH,
    PEG_SIZE,
    PEG_WIDTH,
    PEG_X,
    balance_point,
    build_peg,
    channel_profile,
    check_connector,
    connector_preview,
    material_grams,
    peg_hole_profile,
    peg_holes,
    support_edges,
)


def size(shape):
    x0, y0, x1, y1 = shape.bounds()
    return x1 - x0, y1 - y0


def test_peg_hole_is_the_measured_d_of_the_connector():
    width, length = size(peg_hole_profile())
    assert width == pytest.approx(5.2, abs=0.01)
    assert length == pytest.approx(8.67, abs=0.01)
    assert peg_hole_profile().bounds()[1] == pytest.approx(PEG_FLAT_Y)
    assert (PEG_WIDTH, PEG_LENGTH) == (5.2, 8.67)


def test_peg_holes_are_two_28_mm_apart_and_5_mm_deep_in_the_neck_top():
    holes = peg_holes(100.0)
    x0, _, z0, x1, _, _ = holes.bounding_box()
    assert x1 - x0 == pytest.approx(2 * PEG_X + PEG_WIDTH)
    assert z0 == pytest.approx(95.0)
    assert len(holes.decompose()) == 2


def test_printed_peg_is_5_by_8_4_by_10_and_fits_the_hole():
    peg = build_peg()
    x0, y0, z0, x1, y1, z1 = peg.bounding_box()
    assert (x1 - x0, y1 - y0, z1 - z0) == pytest.approx(PEG_SIZE, abs=0.01)
    assert peg.genus() == 0
    hole = size(peg_hole_profile())
    assert size(peg.slice(5.0)) < hole


def test_channel_profile_is_a_rounded_square_and_grows_with_the_clearance():
    area = channel_profile().area()
    assert 19.6 * 22 * 0.9 < area < 19.6 * 22
    assert size(channel_profile())[0] == pytest.approx(19.6, abs=0.01)
    assert size(channel_profile())[1] == pytest.approx(22.1, abs=0.01)
    assert channel_profile(0.5).area() > area


def test_stand_in_connector_is_a_valid_solid_that_clears_the_neck():
    connector = connector_preview(100.0)
    assert not connector.is_empty()
    assert connector.num_vert() > 0
    assert connector.volume() > 0
    assert connector.bounding_box()[2] == pytest.approx(100.0 - 3.0)
    neck = Manifold.cube((60, 60, 100), center=False).translate((-30, -30, 0))
    neck -= peg_holes(100.0)
    check_connector({"neck": neck}, connector)
    with pytest.raises(ValueError, match="overlaps"):
        check_connector(
            {"block": Manifold.cube((100, 100, 120)).translate((-50, -50, 0))},
            connector,
        )
    with pytest.raises(ValueError, match="empty"):
        check_connector({}, Manifold())


def test_balance_point_and_support_edges_of_a_symmetric_stand():
    parts = {"a": Manifold.cube((20, 10, 5), center=True).translate((0, 0, 2.5))}
    assert balance_point(parts, ("a",)) == pytest.approx((0.0, 0.0), abs=1e-9)
    edges = support_edges(parts, ["a"], (0.0, 0.0))
    assert edges == pytest.approx(
        {"front": 5.0, "back": 5.0, "left": 10.0, "right": 10.0}
    )


def test_material_grams_counts_shell_and_infill():
    cube = Manifold.cube((10, 10, 10))
    shell = 600 * 1.6  # surface area times the shell, capped by the volume of 1000
    shell = min(shell, 1000)
    grams = (shell + 0.15 * (1000 - shell)) / 1000 * 1.24
    assert material_grams([cube]) == pytest.approx(grams)
    assert math.isclose(material_grams([]), 0.0)
