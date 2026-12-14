"""Helpers to use Blender (the `bpy` module) as a mesh builder for stlkit.

Blender only builds the shapes; they are converted to `Manifold` solids so
they go through the same checks and export as every other model. `bpy` is
imported here only, so the rest of the toolkit does not need it. Import this
module as `stlkit.blender` where it is needed.
"""

import bpy
import numpy as np
from manifold3d import Manifold, Mesh


def reset_scene() -> None:
    """Empty the Blender scene, so a script gives the same result on every run."""
    bpy.ops.wm.read_factory_settings(use_empty=True)


def to_manifold(obj: "bpy.types.Object") -> Manifold:
    """Convert a Blender mesh object to a `Manifold`.

    The object's modifiers are evaluated, its world transform is applied and
    the faces are triangulated. Raises `ValueError` if the result is not a
    closed (manifold) mesh.
    """
    if obj.type != "MESH":
        raise ValueError(f"{obj.name!r} is not a mesh object")
    depsgraph = bpy.context.evaluated_depsgraph_get()
    obj_eval = obj.evaluated_get(depsgraph)
    mesh = obj_eval.to_mesh()
    try:
        mesh.calc_loop_triangles()
        vertices = np.empty(len(mesh.vertices) * 3, dtype=np.float64)
        mesh.vertices.foreach_get("co", vertices)
        triangles = np.empty(len(mesh.loop_triangles) * 3, dtype=np.uint32)
        mesh.loop_triangles.foreach_get("vertices", triangles)
        matrix = np.array(obj_eval.matrix_world, dtype=np.float64)
    finally:
        obj_eval.to_mesh_clear()

    vertices = vertices.reshape(-1, 3)
    vertices = vertices @ matrix[:3, :3].T + matrix[:3, 3]
    triangles = triangles.reshape(-1, 3)
    if np.linalg.det(matrix[:3, :3]) < 0:  # a mirroring transform flips the winding
        triangles = triangles[:, ::-1]

    manifold_mesh = Mesh(
        vert_properties=np.ascontiguousarray(vertices, dtype=np.float32),
        tri_verts=np.ascontiguousarray(triangles, dtype=np.uint32),
    )
    manifold_mesh.merge()  # join vertices that coincide but have different indices
    solid = Manifold(manifold_mesh)
    if solid.status().name != "NoError":
        raise ValueError(f"{obj.name!r} is not a closed mesh: {solid.status().name}")
    return solid
