"""Generate full-circle panorama cylinders and curved signage panels in Blender for Kisarazu MegaStage.

Builds 8 inward-facing cylindrical band objects in collection `Panorama` with 6 constant-color
opaque Principled BSDF materials (replaced with Unlit/Cutout or Unlit/Opaque materials in Resonite
manifest authoring):
  - PanoStandN / PanoStandS (R=114.5 m, z=0..44.96 m, 180 segments each)
  - PanoCityN  / PanoCityS  (R=600.0 m, z=0..471.24 m, 180 segments each)
  - SignN      / SignS      (R=113.8 m, z=22.4..30.4 m, 64 m arc width, 32 segments, SignMegastage)
  - SignE      / SignW      (R=113.8 m, z=22.4..30.4 m, 32 m arc width, 16 segments, SignNova)

Usage via ResoLoop CLI:
    resoloop blender run blender/panorama.py \\
        --arg=--output --arg=blender/local/panorama.blend \\
        --json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import TypedDict

import bmesh
import bpy


COLLECTION_NAME = "Panorama"

SIGN_RADIUS = 113.8
SIGN_Z_MIN = 22.4
SIGN_Z_MAX = 30.4
SIGN_WIDE_HALF_DEG = math.degrees((64.0 / SIGN_RADIUS) / 2.0)
SIGN_NARROW_HALF_DEG = math.degrees((32.0 / SIGN_RADIUS) / 2.0)


class BandSpec(TypedDict):
    name: str
    material: str
    radius: float
    z_min: float
    z_max: float
    az_start_deg: float
    az_end_deg: float
    segments: int


MATERIALS: dict[str, tuple[float, float, float, float]] = {
    "PanoStandN": (0.35, 0.40, 0.50, 1.0),
    "PanoStandS": (0.35, 0.40, 0.50, 1.0),
    "PanoCityN": (0.20, 0.25, 0.35, 1.0),
    "PanoCityS": (0.20, 0.25, 0.35, 1.0),
    "SignMegastage": (0.05, 0.05, 0.10, 1.0),
    "SignNova": (0.05, 0.05, 0.10, 1.0),
}

BANDS: tuple[BandSpec, ...] = (
    # Inner panorama cylinder (upper stand & roof)
    {
        "name": "PanoStandN",
        "material": "PanoStandN",
        "radius": 114.5,
        "z_min": 0.0,
        "z_max": 44.96,
        "az_start_deg": -90.0,
        "az_end_deg": 90.0,
        "segments": 180,
    },
    {
        "name": "PanoStandS",
        "material": "PanoStandS",
        "radius": 114.5,
        "z_min": 0.0,
        "z_max": 44.96,
        "az_start_deg": 90.0,
        "az_end_deg": 270.0,
        "segments": 180,
    },
    # Outer panorama cylinder (distant city & Kisarazu lake)
    {
        "name": "PanoCityN",
        "material": "PanoCityN",
        "radius": 600.0,
        "z_min": 0.0,
        "z_max": 471.24,
        "az_start_deg": -90.0,
        "az_end_deg": 90.0,
        "segments": 180,
    },
    {
        "name": "PanoCityS",
        "material": "PanoCityS",
        "radius": 600.0,
        "z_min": 0.0,
        "z_max": 471.24,
        "az_start_deg": 90.0,
        "az_end_deg": 270.0,
        "segments": 180,
    },
    # Curved signage panels (4 directions)
    {
        "name": "SignN",
        "material": "SignMegastage",
        "radius": SIGN_RADIUS,
        "z_min": SIGN_Z_MIN,
        "z_max": SIGN_Z_MAX,
        "az_start_deg": 0.0 - SIGN_WIDE_HALF_DEG,
        "az_end_deg": 0.0 + SIGN_WIDE_HALF_DEG,
        "segments": 32,
    },
    {
        "name": "SignS",
        "material": "SignMegastage",
        "radius": SIGN_RADIUS,
        "z_min": SIGN_Z_MIN,
        "z_max": SIGN_Z_MAX,
        "az_start_deg": 180.0 - SIGN_WIDE_HALF_DEG,
        "az_end_deg": 180.0 + SIGN_WIDE_HALF_DEG,
        "segments": 32,
    },
    {
        "name": "SignE",
        "material": "SignNova",
        "radius": SIGN_RADIUS,
        "z_min": SIGN_Z_MIN,
        "z_max": SIGN_Z_MAX,
        "az_start_deg": 90.0 - SIGN_NARROW_HALF_DEG,
        "az_end_deg": 90.0 + SIGN_NARROW_HALF_DEG,
        "segments": 16,
    },
    {
        "name": "SignW",
        "material": "SignNova",
        "radius": SIGN_RADIUS,
        "z_min": SIGN_Z_MIN,
        "z_max": SIGN_Z_MAX,
        "az_start_deg": 270.0 - SIGN_NARROW_HALF_DEG,
        "az_end_deg": 270.0 + SIGN_NARROW_HALF_DEG,
        "segments": 16,
    },
)

HEMISPHERE_SEAM_PAIRS: tuple[tuple[str, str], ...] = (
    ("PanoStandN", "PanoStandS"),
    ("PanoCityN", "PanoCityS"),
)


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        script_args = argv[argv.index("--") + 1 :]
    else:
        script_args = []

    parser = argparse.ArgumentParser(
        description="Generate full-circle panorama cylinders and signage panels (.blend)."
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


def build_band_mesh(spec: BandSpec) -> bpy.types.Mesh:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    radius = spec["radius"]
    z_min = spec["z_min"]
    z_max = spec["z_max"]
    az_start = spec["az_start_deg"]
    az_span = spec["az_end_deg"] - az_start
    segments = spec["segments"]

    bottom_verts: list[bmesh.types.BMVert] = []
    top_verts: list[bmesh.types.BMVert] = []
    u_values: list[float] = []

    for i in range(segments + 1):
        t = i / segments
        az_deg = az_start + az_span * t
        az_rad = math.radians(az_deg)
        # Azimuth: 0 deg = +Y (north), 90 deg = +X (east), 180 deg = -Y (south), 270 deg = -X (west)
        x = radius * math.sin(az_rad)
        y = radius * math.cos(az_rad)
        bottom_verts.append(bm.verts.new((x, y, z_min)))
        top_verts.append(bm.verts.new((x, y, z_max)))
        u_values.append(t)

    for i in range(segments):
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

    mesh = bpy.data.meshes.new(name=f"{spec['name']}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    mesh.uv_layers.active_index = 0
    if mesh.uv_layers:
        mesh.uv_layers[0].active = True
        mesh.uv_layers[0].active_render = True
    mesh.update()
    return mesh


def unwrap_azimuth_deg(x: float, y: float, ref_center_deg: float) -> float:
    raw = math.degrees(math.atan2(x, y))
    delta = (raw - ref_center_deg + 180.0) % 360.0 - 180.0
    return ref_center_deg + delta


def verify_band(obj: bpy.types.Object, spec: BandSpec) -> dict[str, object]:
    mesh = obj.data
    mat_w = obj.matrix_world
    ref_center_deg = 0.5 * (spec["az_start_deg"] + spec["az_end_deg"])

    radii: list[float] = []
    zs: list[float] = []
    azs: list[float] = []
    for vert in mesh.vertices:
        co = mat_w @ vert.co
        r = math.hypot(float(co.x), float(co.y))
        radii.append(r)
        zs.append(float(co.z))
        azs.append(unwrap_azimuth_deg(float(co.x), float(co.y), ref_center_deg))

    min_dot = float("inf")
    max_dot = float("-inf")
    failed_normals = 0
    for poly in mesh.polygons:
        center = mat_w @ poly.center
        r_xy = math.hypot(float(center.x), float(center.y))
        if r_xy <= 0.0:
            raise RuntimeError(f"Face center on Z axis in {obj.name}.")
        inward_x = -float(center.x) / r_xy
        inward_y = -float(center.y) / r_xy
        dot_val = float(poly.normal.x * inward_x + poly.normal.y * inward_y)
        if dot_val < min_dot:
            min_dot = dot_val
        if dot_val > max_dot:
            max_dot = dot_val
        if dot_val <= 0.99:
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

    expected_segments = spec["segments"]
    if len(mesh.polygons) != expected_segments:
        raise RuntimeError(
            f"Polygon count mismatch on {obj.name}: got {len(mesh.polygons)}, expected {expected_segments}"
        )
    if abs(min(radii) - spec["radius"]) > 0.01 or abs(max(radii) - spec["radius"]) > 0.01:
        raise RuntimeError(
            f"Radius check failed on {obj.name}: got [{min(radii):.5f}, {max(radii):.5f}], "
            f"expected {spec['radius']} +/- 0.01."
        )
    if failed_normals > 0:
        raise RuntimeError(
            f"Normal check failed on {obj.name}: {failed_normals} faces with dot <= 0.99 (min={min_dot:.6f})."
        )
    if uv_out_of_range > 0:
        raise RuntimeError(f"UV check failed on {obj.name}: {uv_out_of_range} loops out of [0, 1].")
    if abs(u_min - 0.0) > 1e-6 or abs(u_max - 1.0) > 1e-6 or abs(v_min - 0.0) > 1e-6 or abs(v_max - 1.0) > 1e-6:
        raise RuntimeError(
            f"UV span check failed on {obj.name}: u=[{u_min}, {u_max}], v=[{v_min}, {v_max}]."
        )

    return {
        "object": obj.name,
        "material": spec["material"],
        "segments": expected_segments,
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles_expected": len(mesh.polygons) * 2,
        "radius_range": [round(min(radii), 5), round(max(radii), 5)],
        "z_range": [round(min(zs), 5), round(max(zs), 5)],
        "azimuth_deg_range": [round(min(azs), 5), round(max(azs), 5)],
        "normal_dot_inward_min": round(min_dot, 6),
        "normal_dot_inward_max": round(max_dot, 6),
        "uv_u_range": [round(u_min, 6), round(u_max, 6)],
        "uv_v_range": [round(v_min, 6), round(v_max, 6)],
    }


def verify_hemisphere_seams(
    objects_by_name: dict[str, bpy.types.Object],
) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    for north_name, south_name in HEMISPHERE_SEAM_PAIRS:
        n_obj = objects_by_name[north_name]
        s_obj = objects_by_name[south_name]
        n_verts = [n_obj.matrix_world @ v.co for v in n_obj.data.vertices]
        s_verts = [s_obj.matrix_world @ v.co for v in s_obj.data.vertices]

        # Build order: bottom[0..seg], top[0..seg].
        # North: i=0 is West (-90 deg), i=seg is East (+90 deg).
        # South: i=0 is East (+90 deg), i=seg is West (+270 deg).
        n_seg = len(n_verts) // 2 - 1
        s_seg = len(s_verts) // 2 - 1

        seam_pairs = (
            ("east_bottom", n_verts[n_seg], s_verts[0]),
            ("east_top", n_verts[n_seg + 1 + n_seg], s_verts[s_seg + 1]),
            ("west_bottom", n_verts[0], s_verts[s_seg]),
            ("west_top", n_verts[n_seg + 1], s_verts[s_seg + 1 + s_seg]),
        )

        # Verify indexing via actual coordinates just in case bmesh reordered vertices.
        def closest_dist(a: bpy.types.Object, b: bpy.types.Object, target_x_sign: float, target_z: float) -> float:
            a_pts = [
                a.matrix_world @ v.co
                for v in a.data.vertices
                if abs(float((a.matrix_world @ v.co).y)) < 1e-3
                and float((a.matrix_world @ v.co).x) * target_x_sign > 0.0
                and abs(float((a.matrix_world @ v.co).z) - target_z) < 1e-3
            ]
            b_pts = [
                b.matrix_world @ v.co
                for v in b.data.vertices
                if abs(float((b.matrix_world @ v.co).y)) < 1e-3
                and float((b.matrix_world @ v.co).x) * target_x_sign > 0.0
                and abs(float((b.matrix_world @ v.co).z) - target_z) < 1e-3
            ]
            if len(a_pts) != 1 or len(b_pts) != 1:
                raise RuntimeError(
                    f"Expected 1 seam vertex on each side for {a.name}/{b.name} "
                    f"(x_sign={target_x_sign}, z={target_z}), got {len(a_pts)} and {len(b_pts)}."
                )
            return float((a_pts[0] - b_pts[0]).length)

        zs = sorted({round(float(p.z), 5) for p in n_verts})
        z_min, z_max = zs[0], zs[-1]
        diffs = {
            "east_bottom": closest_dist(n_obj, s_obj, +1.0, z_min),
            "east_top": closest_dist(n_obj, s_obj, +1.0, z_max),
            "west_bottom": closest_dist(n_obj, s_obj, -1.0, z_min),
            "west_top": closest_dist(n_obj, s_obj, -1.0, z_max),
        }
        del seam_pairs
        max_diff = max(diffs.values())
        if max_diff > 0.001:
            raise RuntimeError(
                f"Seam mismatch between {north_name} and {south_name}: max_diff={max_diff:.6f} m > 0.001 m"
            )
        results.append(
            {
                "pair": [north_name, south_name],
                "max_vertex_diff_m": round(max_diff, 8),
                "corners_m": {k: round(v, 8) for k, v in diffs.items()},
            }
        )
    return results


def main() -> None:
    args = parse_args(sys.argv)
    output_path = Path(args.output).resolve()

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    collection = bpy.data.collections.new(COLLECTION_NAME)
    scene.collection.children.link(collection)

    materials_by_name = {
        name: create_constant_material(name, color) for name, color in MATERIALS.items()
    }

    objects_by_name: dict[str, bpy.types.Object] = {}
    metrics: list[dict[str, object]] = []
    for spec in BANDS:
        mesh = build_band_mesh(spec)
        mesh.materials.append(materials_by_name[spec["material"]])

        obj = bpy.data.objects.new(spec["name"], mesh)
        collection.objects.link(obj)
        obj.location = (0.0, 0.0, 0.0)
        obj.rotation_euler = (0.0, 0.0, 0.0)
        obj.scale = (1.0, 1.0, 1.0)
        objects_by_name[spec["name"]] = obj

    bpy.context.view_layer.update()
    for spec in BANDS:
        metrics.append(verify_band(objects_by_name[spec["name"]], spec))
    seam_metrics = verify_hemisphere_seams(objects_by_name)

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
    for mat_name in MATERIALS:
        if bpy.data.materials.get(mat_name) is None:
            raise RuntimeError(f"Reopened .blend is missing material {mat_name}.")

    summary = {
        "output": str(output_path),
        "collection": COLLECTION_NAME,
        "materials": [m.name for m in bpy.data.materials],
        "metrics": metrics,
        "hemisphere_seams": seam_metrics,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
