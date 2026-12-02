"""Generate prototype northern semi-cylinder panorama bands in Blender for Kisarazu MegaStage.

Builds two inward-facing 180-degree cylindrical bands (`PanoStandProto` and `PanoCityProto`)
in collection `PanoramaProto` with constant-color opaque Principled BSDF materials.

Usage via ResoLoop CLI:
    resoloop blender run blender/panorama.py \\
        --arg=--output --arg=blender/local/panorama-proto.blend \\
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


COLLECTION_NAME = "PanoramaProto"

AZIMUTH_START_DEG = -90.0
AZIMUTH_END_DEG = 90.0
SEGMENTS = 180

BANDS = (
    {
        "name": "PanoStandProto",
        "material": "PanoStandProto",
        "radius": 114.5,
        "height": 44.96,
        "color": (0.35, 0.40, 0.50, 1.0),
    },
    {
        "name": "PanoCityProto",
        "material": "PanoCityProto",
        "radius": 600.0,
        "height": 471.24,
        "color": (0.20, 0.25, 0.35, 1.0),
    },
)


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        script_args = argv[argv.index("--") + 1 :]
    else:
        script_args = []

    parser = argparse.ArgumentParser(
        description="Generate prototype panorama semi-cylinder bands (.blend)."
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
    bsdf.inputs["Roughness"].default_value = 0.85

    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    return mat


def build_band_mesh(name: str, radius: float, height: float) -> bpy.types.Mesh:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    bottom_verts: list[bmesh.types.BMVert] = []
    top_verts: list[bmesh.types.BMVert] = []
    u_values: list[float] = []

    for i in range(SEGMENTS + 1):
        az_deg = AZIMUTH_START_DEG + (AZIMUTH_END_DEG - AZIMUTH_START_DEG) * (i / SEGMENTS)
        az_rad = math.radians(az_deg)
        # Azimuth: 0 deg = +Y (north), +90 deg = +X (east), -90 deg = -X (west)
        x = radius * math.sin(az_rad)
        y = radius * math.cos(az_rad)
        bottom_verts.append(bm.verts.new((x, y, 0.0)))
        top_verts.append(bm.verts.new((x, y, height)))
        u_values.append((az_deg + 90.0) / 180.0)

    for i in range(SEGMENTS):
        b0 = bottom_verts[i]
        b1 = bottom_verts[i + 1]
        t1 = top_verts[i + 1]
        t0 = top_verts[i]

        # Winding (b0, b1, t1, t0) yields inward normal (-sin az, -cos az, 0) toward z-axis.
        face = bm.faces.new((b0, b1, t1, t0))
        face.smooth = True

        u0 = u_values[i]
        u1 = u_values[i + 1]
        loop_uvs = ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))
        for loop, uv in zip(face.loops, loop_uvs):
            loop[uv_layer].uv = uv

    mesh = bpy.data.meshes.new(name=name)
    bm.to_mesh(mesh)
    bm.free()

    mesh.uv_layers.active_index = 0
    if mesh.uv_layers:
        mesh.uv_layers[0].active = True
        mesh.uv_layers[0].active_render = True
    mesh.update()
    return mesh


def verify_band(obj: bpy.types.Object, expected_segments: int) -> dict[str, object]:
    mesh = obj.data
    mat_w = obj.matrix_world

    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []
    for vert in mesh.vertices:
        co = mat_w @ vert.co
        xs.append(float(co.x))
        ys.append(float(co.y))
        zs.append(float(co.z))

    min_dot = float("inf")
    max_dot = float("-inf")
    failed_normals = 0
    for poly in mesh.polygons:
        center = mat_w @ poly.center
        dot_val = float(poly.normal.x * (-center.x) + poly.normal.y * (-center.y))
        if dot_val < min_dot:
            min_dot = dot_val
        if dot_val > max_dot:
            max_dot = dot_val
        if dot_val <= 0.0:
            failed_normals += 1

    uv_layer = mesh.uv_layers.active
    if uv_layer is None:
        raise RuntimeError(f"Mesh {obj.name} has no active UV layer.")

    u_min = float("inf")
    u_max = float("-inf")
    v_min = float("inf")
    v_max = float("-inf")
    uv_out_of_range = 0
    for uv_data in uv_layer.data:
        u = float(uv_data.uv.x)
        v = float(uv_data.uv.y)
        if u < u_min:
            u_min = u
        if u > u_max:
            u_max = u
        if v < v_min:
            v_min = v
        if v > v_max:
            v_max = v
        if u < 0.0 or u > 1.0 or v < 0.0 or v > 1.0:
            uv_out_of_range += 1

    if len(mesh.polygons) != expected_segments:
        raise RuntimeError(
            f"Polygon count mismatch on {obj.name}: got {len(mesh.polygons)}, expected {expected_segments}"
        )
    if failed_normals > 0:
        raise RuntimeError(
            f"Normal check failed on {obj.name}: {failed_normals} faces (min dot={min_dot:.6f})."
        )
    if uv_out_of_range > 0:
        raise RuntimeError(f"UV check failed on {obj.name}: {uv_out_of_range} loops out of [0, 1].")

    return {
        "object": obj.name,
        "segments": expected_segments,
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles_expected": len(mesh.polygons) * 2,
        "bounds_x": [round(min(xs), 5), round(max(xs), 5)],
        "bounds_y": [round(min(ys), 5), round(max(ys), 5)],
        "bounds_z": [round(min(zs), 5), round(max(zs), 5)],
        "normal_dot_neg_p_xy_min": round(min_dot, 6),
        "normal_dot_neg_p_xy_max": round(max_dot, 6),
        "normal_facing_center_all": failed_normals == 0,
        "uv_u_range": [round(u_min, 6), round(u_max, 6)],
        "uv_v_range": [round(v_min, 6), round(v_max, 6)],
        "uv_in_unit_range_all": uv_out_of_range == 0,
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

    created_objects: list[bpy.types.Object] = []
    for spec in BANDS:
        mesh = build_band_mesh(f"{spec['name']}_Mesh", spec["radius"], spec["height"])
        material = create_constant_material(spec["material"], spec["color"])
        mesh.materials.append(material)

        obj = bpy.data.objects.new(spec["name"], mesh)
        collection.objects.link(obj)
        obj.location = (0.0, 0.0, 0.0)
        obj.rotation_euler = (0.0, 0.0, 0.0)
        obj.scale = (1.0, 1.0, 1.0)
        created_objects.append(obj)

    bpy.context.view_layer.update()
    metrics = [verify_band(obj, SEGMENTS) for obj in created_objects]

    output_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path))

    # Reopen saved .blend to confirm datablocks persisted cleanly.
    bpy.ops.wm.open_mainfile(filepath=str(output_path))
    reopened_col = bpy.data.collections.get(COLLECTION_NAME)
    if reopened_col is None:
        raise RuntimeError(f"Reopened .blend is missing collection {COLLECTION_NAME}.")
    for spec in BANDS:
        if bpy.data.objects.get(spec["name"]) is None:
            raise RuntimeError(f"Reopened .blend is missing object {spec['name']}.")
        if bpy.data.materials.get(spec["material"]) is None:
            raise RuntimeError(f"Reopened .blend is missing material {spec['material']}.")

    summary = {
        "output": str(output_path),
        "collection": COLLECTION_NAME,
        "materials": [m.name for m in bpy.data.materials],
        "metrics": metrics,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
