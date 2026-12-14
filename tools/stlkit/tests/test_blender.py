import bpy
import pytest
from stlkit.blender import reset_scene, to_manifold


def test_cube_converts_to_manifold() -> None:
    reset_scene()
    bpy.ops.mesh.primitive_cube_add(size=2, location=(1, 2, 3))
    solid = to_manifold(bpy.context.object)
    assert solid.status().name == "NoError"
    assert solid.volume() == pytest.approx(8)
    assert solid.bounding_box() == pytest.approx((0, 1, 2, 2, 3, 4))


def test_scaled_and_mirrored_object_keeps_positive_volume() -> None:
    reset_scene()
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.scale = (-2, 3, 4)
    assert to_manifold(obj).volume() == pytest.approx(24)


def test_subdivided_sphere_converts_with_modifier_applied() -> None:
    reset_scene()
    bpy.ops.mesh.primitive_uv_sphere_add(radius=10, segments=16, ring_count=8)
    obj = bpy.context.object
    obj.modifiers.new("subsurf", "SUBSURF").levels = 2
    solid = to_manifold(obj)
    x0, y0, z0, x1, y1, z1 = solid.bounding_box()
    assert solid.volume() == pytest.approx(4 / 3 * 3.14159265 * 10**3, rel=0.2)
    assert (x1 - x0, y1 - y0, z1 - z0) == pytest.approx((20, 20, 20), abs=1.5)


def test_open_mesh_raises() -> None:
    reset_scene()
    bpy.ops.mesh.primitive_plane_add()
    with pytest.raises(ValueError, match="not a closed mesh"):
        to_manifold(bpy.context.object)


def test_reset_scene_removes_objects() -> None:
    bpy.ops.mesh.primitive_cube_add()
    reset_scene()
    assert len(bpy.data.objects) == 0
