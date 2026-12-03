"""Generate stage floor and base surface meshes with UVs in Blender for Kisarazu MegaStage.

Builds three visual mesh objects (`StageFloorTop`, `StageFloorRim`, `StageBaseSide`)
in collection `StageSurfaces` using constant-color opaque Principled BSDF placeholder
materials (`StageFloor`, `StageBase`) swapped by name downstream via bundle_fragment.py.

Collision stays on the native CylinderMesh/CylinderCollider slots in the manifest;
these meshes replace only the visible surfaces so the horizontal top and cylindrical
side/rim receive distinct, properly scaled UVs (1 UV unit = 1 m).

Usage via ResoLoop CLI:
    resoloop blender run blender/stage_surfaces.py \
        --arg=--output --arg=blender/local/stage_surfaces.blend \
        --json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy


STAGE_RADIUS = 25.0
STAGE_SEGMENTS = 128
STAGE_FLOOR_TOP_Z = 1.8
STAGE_FLOOR_BOTTOM_Z = 1.5
STAGE_BASE_BOTTOM_Z = 0.0
STAGE_BASE_TILE_T = 2.0

COLLECTION_NAME = "StageSurfaces"
UV_LAYER_NAME = "UVMap"

MATERIAL_STAGE_FLOOR = "StageFloor"
MATERIAL_STAGE_BASE = "StageBase"
MATERIAL_STAGE_FLOOR_COLOR = (0.04, 0.04, 0.05, 1.0)
MATERIAL_STAGE_BASE_COLOR = (0.07, 0.07, 0.08, 1.0)


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        script_args = argv[argv.index("--") + 1 :]
    else:
        script_args = []

    parser = argparse.ArgumentParser(
        description="Generate stage floor and base surface meshes (.blend)."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output .blend file.",
    )
    return parser.parse_args(script_args)


def create_constant_material(
    name: str,
    base_color: tuple[float, float, float, float],
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    if mat.node_tree is None:
        mat.use_nodes = True

    tree = mat.node_tree
    nodes = tree.nodes
    links = tree.links
    nodes.clear()

    output = nodes.new("ShaderNodeOutputMaterial")
    output.location = (300.0, 0.0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0.0, 0.0)
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.9

    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    return mat


def polar_xy(radius: float, az_deg: float) -> tuple[float, float]:
    """Return Blender (x, y) for azimuth az_deg (0=+Y north, +90=+X east)."""
    rad = math.radians(az_deg)
    return radius * math.sin(rad), radius * math.cos(rad)


def cylinder_tile_count(radius: float, tile_t: float) -> int:
    """Integer tile repetitions around one full circumference at radius."""
    return round((2.0 * math.pi * radius) / tile_t)


def cylinder_u(az_deg: float, radius: float, tile_t: float) -> float:
    """Cylindrical UV u-coordinate in metres, scaled so 360 deg = N(r) * T."""
    n_tiles = cylinder_tile_count(radius, tile_t)
    return (az_deg / 360.0) * n_tiles * tile_t


def add_flat_face_with_uv(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    coords: tuple[tuple[float, float, float], ...],
    uvs: tuple[tuple[float, float], ...],
) -> None:
    """Add an unshared flat polygon face with explicit per-loop UVs."""
    verts = [bm.verts.new(p) for p in coords]
    face = bm.faces.new(verts)
    face.smooth = False
    for loop, uv in zip(face.loops, uvs):
        loop[uv_layer].uv = uv


def finalize_mesh(name: str, bm: bmesh.types.BMesh) -> bpy.types.Mesh:
    mesh = bpy.data.meshes.new(name=name)
    bm.to_mesh(mesh)
    bm.free()
    if mesh.uv_layers:
        mesh.uv_layers.active_index = 0
        mesh.uv_layers[0].active = True
        mesh.uv_layers[0].active_render = True
    mesh.update()
    return mesh


def build_stage_floor_top_mesh() -> bpy.types.Mesh:
    """Build StageFloorTop: disk of radius 25 m at z = 1.8, +Z normal, horizontal UV."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new(UV_LAYER_NAME)
    step_deg = 360.0 / STAGE_SEGMENTS

    center = (0.0, 0.0, STAGE_FLOOR_TOP_Z)
    for k in range(STAGE_SEGMENTS):
        az0 = (k % STAGE_SEGMENTS) * step_deg
        az1 = ((k + 1) % STAGE_SEGMENTS) * step_deg
        x0, y0 = polar_xy(STAGE_RADIUS, az0)
        x1, y1 = polar_xy(STAGE_RADIUS, az1)

        # Winding (center, p1, p0) produces +Z normal because az increases clockwise from +Y toward +X.
        p0 = (x0, y0, STAGE_FLOOR_TOP_Z)
        p1 = (x1, y1, STAGE_FLOOR_TOP_Z)
        add_flat_face_with_uv(
            bm,
            uv_layer,
            (center, p1, p0),
            ((0.0, 0.0), (x1, y1), (x0, y0)),
        )

    return finalize_mesh("StageFloorTop_Mesh", bm)


def build_cylinder_side_mesh(
    mesh_name: str,
    z_bottom: float,
    z_top: float,
) -> bpy.types.Mesh:
    """Build outward-facing cylindrical band of radius 25 m from z_bottom to z_top."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new(UV_LAYER_NAME)
    step_deg = 360.0 / STAGE_SEGMENTS

    for k in range(STAGE_SEGMENTS):
        az0_pos = (k % STAGE_SEGMENTS) * step_deg
        az1_pos = ((k + 1) % STAGE_SEGMENTS) * step_deg
        az0_uv = k * step_deg
        az1_uv = (k + 1) * step_deg

        x0, y0 = polar_xy(STAGE_RADIUS, az0_pos)
        x1, y1 = polar_xy(STAGE_RADIUS, az1_pos)

        u0 = cylinder_u(az0_uv, STAGE_RADIUS, STAGE_BASE_TILE_T)
        u1 = cylinder_u(az1_uv, STAGE_RADIUS, STAGE_BASE_TILE_T)

        # Outward normal: (p0_bot -> p0_top) x (p0_bot -> p1_bot) = (+Z) x (+CW tangent) = outward radial.
        p0_bot = (x0, y0, z_bottom)
        p0_top = (x0, y0, z_top)
        p1_top = (x1, y1, z_top)
        p1_bot = (x1, y1, z_bottom)

        add_flat_face_with_uv(
            bm,
            uv_layer,
            (p0_bot, p0_top, p1_top, p1_bot),
            ((u0, z_bottom), (u0, z_top), (u1, z_top), (u1, z_bottom)),
        )

    return finalize_mesh(mesh_name, bm)


def verify_floor_top(obj: bpy.types.Object) -> dict[str, object]:
    mesh = obj.data
    if len(mesh.uv_layers) != 1 or mesh.uv_layers[0].name != UV_LAYER_NAME:
        raise RuntimeError(f"{obj.name}: expected single UV layer '{UV_LAYER_NAME}'.")
    uv_data = mesh.uv_layers[0].data

    zs = [float(v.co.z) for v in mesh.vertices]
    radii = [math.hypot(v.co.x, v.co.y) for v in mesh.vertices]
    max_z_err = max(abs(z - STAGE_FLOOR_TOP_Z) for z in zs)
    max_r = max(radii)
    if max_z_err > 1e-4:
        raise RuntimeError(f"{obj.name}: vertex z deviates from {STAGE_FLOOR_TOP_Z} by {max_z_err}.")
    if abs(max_r - STAGE_RADIUS) > 1e-4:
        raise RuntimeError(f"{obj.name}: max radius {max_r} != {STAGE_RADIUS}.")

    min_nz = float("inf")
    failed_normals = 0
    us: list[float] = []
    vs: list[float] = []
    max_uv_err = 0.0
    triangles = 0

    for poly in mesh.polygons:
        triangles += len(poly.vertices) - 2
        nz = float(poly.normal.z)
        if nz < min_nz:
            min_nz = nz
        if nz <= 0.9999:
            failed_normals += 1
        for loop_idx in poly.loop_indices:
            vco = mesh.vertices[mesh.loops[loop_idx].vertex_index].co
            u, v = uv_data[loop_idx].uv
            us.append(float(u))
            vs.append(float(v))
            err = max(abs(float(u) - float(vco.x)), abs(float(v) - float(vco.y)))
            if err > max_uv_err:
                max_uv_err = err

    if failed_normals > 0:
        raise RuntimeError(f"{obj.name}: {failed_normals} faces not +Z (min nz={min_nz:.6f}).")
    if max_uv_err > 1e-4:
        raise RuntimeError(f"{obj.name}: horizontal UV deviates from (x, y) by {max_uv_err}.")
    if abs(min(us) - (-STAGE_RADIUS)) > 1e-3 or abs(max(us) - STAGE_RADIUS) > 1e-3:
        raise RuntimeError(f"{obj.name}: u range [{min(us)}, {max(us)}] does not match [-25, 25].")
    if abs(min(vs) - (-STAGE_RADIUS)) > 1e-3 or abs(max(vs) - STAGE_RADIUS) > 1e-3:
        raise RuntimeError(f"{obj.name}: v range [{min(vs)}, {max(vs)}] does not match [-25, 25].")

    return {
        "object": obj.name,
        "material": mesh.materials[0].name if mesh.materials else None,
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles": triangles,
        "radius_range": [round(min(radii), 6), round(max_r, 6)],
        "z_range": [round(min(zs), 6), round(max(zs), 6)],
        "normal_z_min": round(min_nz, 6),
        "uv_u_range": [round(min(us), 6), round(max(us), 6)],
        "uv_v_range": [round(min(vs), 6), round(max(vs), 6)],
        "uv_xy_max_err": round(max_uv_err, 8),
    }


def verify_cylinder_side(
    obj: bpy.types.Object,
    expected_z_min: float,
    expected_z_max: float,
) -> dict[str, object]:
    mesh = obj.data
    if len(mesh.uv_layers) != 1 or mesh.uv_layers[0].name != UV_LAYER_NAME:
        raise RuntimeError(f"{obj.name}: expected single UV layer '{UV_LAYER_NAME}'.")
    uv_data = mesh.uv_layers[0].data

    radii = [math.hypot(v.co.x, v.co.y) for v in mesh.vertices]
    zs = [float(v.co.z) for v in mesh.vertices]
    max_r_err = max(abs(r - STAGE_RADIUS) for r in radii)
    if max_r_err > 1e-4:
        raise RuntimeError(f"{obj.name}: vertex radius deviates from {STAGE_RADIUS} by {max_r_err}.")
    if abs(min(zs) - expected_z_min) > 1e-4 or abs(max(zs) - expected_z_max) > 1e-4:
        raise RuntimeError(
            f"{obj.name}: z range [{min(zs)}, {max(zs)}] != [{expected_z_min}, {expected_z_max}]."
        )

    min_outward_dot = float("inf")
    max_abs_nz = 0.0
    failed_normals = 0
    us: list[float] = []
    vs: list[float] = []
    max_v_err = 0.0
    triangles = 0

    for poly in mesh.polygons:
        triangles += len(poly.vertices) - 2
        n = poly.normal
        c = poly.center
        max_abs_nz = max(max_abs_nz, abs(float(n.z)))
        radial_len = math.hypot(c.x, c.y)
        dot_val = float(n.x * c.x + n.y * c.y) / radial_len if radial_len > 0 else 0.0
        if dot_val < min_outward_dot:
            min_outward_dot = dot_val
        if abs(float(n.z)) > 1e-4 or dot_val <= 0.99:
            failed_normals += 1
        for loop_idx in poly.loop_indices:
            vco = mesh.vertices[mesh.loops[loop_idx].vertex_index].co
            u, v = uv_data[loop_idx].uv
            us.append(float(u))
            vs.append(float(v))
            err = abs(float(v) - float(vco.z))
            if err > max_v_err:
                max_v_err = err

    if failed_normals > 0:
        raise RuntimeError(
            f"{obj.name}: {failed_normals} faces not outward vertical "
            f"(min dot={min_outward_dot:.6f}, max |nz|={max_abs_nz:.6f})."
        )
    if max_v_err > 1e-4:
        raise RuntimeError(f"{obj.name}: cylindrical UV v deviates from z by {max_v_err}.")

    expected_n = cylinder_tile_count(STAGE_RADIUS, STAGE_BASE_TILE_T)
    expected_u_span = expected_n * STAGE_BASE_TILE_T
    actual_u_span = max(us) - min(us)
    if abs(actual_u_span - expected_u_span) > 1e-3:
        raise RuntimeError(
            f"{obj.name}: u span {actual_u_span} != expected {expected_u_span} "
            f"(N={expected_n}, T={STAGE_BASE_TILE_T})."
        )

    return {
        "object": obj.name,
        "material": mesh.materials[0].name if mesh.materials else None,
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles": triangles,
        "radius_range": [round(min(radii), 6), round(max(radii), 6)],
        "radius_max_err": round(max_r_err, 8),
        "z_range": [round(min(zs), 6), round(max(zs), 6)],
        "outward_dot_min": round(min_outward_dot, 6),
        "normal_abs_z_max": round(max_abs_nz, 8),
        "tile_n": expected_n,
        "tile_t": STAGE_BASE_TILE_T,
        "uv_u_range": [round(min(us), 6), round(max(us), 6)],
        "uv_u_span": round(actual_u_span, 6),
        "uv_v_range": [round(min(vs), 6), round(max(vs), 6)],
        "uv_v_z_max_err": round(max_v_err, 8),
    }


def main() -> None:
    args = parse_args(sys.argv)
    output_path = Path(args.output).resolve()

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    collection = bpy.data.collections.new(COLLECTION_NAME)
    scene.collection.children.link(collection)

    mat_floor = create_constant_material(MATERIAL_STAGE_FLOOR, MATERIAL_STAGE_FLOOR_COLOR)
    mat_base = create_constant_material(MATERIAL_STAGE_BASE, MATERIAL_STAGE_BASE_COLOR)

    specs: list[tuple[str, bpy.types.Mesh, bpy.types.Material]] = [
        ("StageFloorTop", build_stage_floor_top_mesh(), mat_floor),
        (
            "StageFloorRim",
            build_cylinder_side_mesh("StageFloorRim_Mesh", STAGE_FLOOR_BOTTOM_Z, STAGE_FLOOR_TOP_Z),
            mat_base,
        ),
        (
            "StageBaseSide",
            build_cylinder_side_mesh("StageBaseSide_Mesh", STAGE_BASE_BOTTOM_Z, STAGE_FLOOR_BOTTOM_Z),
            mat_base,
        ),
    ]

    objects: dict[str, bpy.types.Object] = {}
    for name, mesh, mat in specs:
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        obj.location = (0.0, 0.0, 0.0)
        obj.rotation_euler = (0.0, 0.0, 0.0)
        obj.scale = (1.0, 1.0, 1.0)
        objects[name] = obj

    bpy.context.view_layer.update()

    object_metrics = [
        verify_floor_top(objects["StageFloorTop"]),
        verify_cylinder_side(objects["StageFloorRim"], STAGE_FLOOR_BOTTOM_Z, STAGE_FLOOR_TOP_Z),
        verify_cylinder_side(objects["StageBaseSide"], STAGE_BASE_BOTTOM_Z, STAGE_FLOOR_BOTTOM_Z),
    ]
    total_vertices = sum(int(m["vertices"]) for m in object_metrics)
    total_polygons = sum(int(m["polygons"]) for m in object_metrics)
    total_triangles = sum(int(m["triangles"]) for m in object_metrics)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path))

    # Reopen saved .blend to confirm datablocks persisted cleanly.
    bpy.ops.wm.open_mainfile(filepath=str(output_path))
    reopened_col = bpy.data.collections.get(COLLECTION_NAME)
    missing_mats = [
        name
        for name in (MATERIAL_STAGE_FLOOR, MATERIAL_STAGE_BASE)
        if bpy.data.materials.get(name) is None
    ]
    expected_objs = ("StageFloorTop", "StageFloorRim", "StageBaseSide")
    missing_objs = [name for name in expected_objs if bpy.data.objects.get(name) is None]
    missing_uvs = [
        name
        for name in expected_objs
        if bpy.data.objects.get(name) is not None
        and len(bpy.data.objects[name].data.uv_layers) != 1
    ]
    if reopened_col is None or missing_mats or missing_objs or missing_uvs:
        raise RuntimeError(
            f"Reopened .blend is missing expected datablocks "
            f"(missing_mats={missing_mats}, missing_objs={missing_objs}, missing_uvs={missing_uvs})."
        )

    summary = {
        "output": str(output_path),
        "collection": COLLECTION_NAME,
        "materials": [m.name for m in bpy.data.materials],
        "total_vertices": total_vertices,
        "total_polygons": total_polygons,
        "total_triangles": total_triangles,
        "objects": object_metrics,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
