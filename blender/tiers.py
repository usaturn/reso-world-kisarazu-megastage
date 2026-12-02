"""Generate circular lower tier seating meshes in Blender for Kisarazu MegaStage.

Builds four sector mesh objects (`tiers-n`, `tiers-e`, `tiers-s`, `tiers-w`) in
collection `LowerTiers` sharing the constant-color opaque Principled BSDF
material `TierSeat`.

Usage via ResoLoop CLI:
    resoloop blender run blender/tiers.py \
        --arg=--output --arg=blender/local/lower-tiers.blend \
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


# Shared tier geometry constants (also imported by blender/crowd_cards.py).
TIER_FRONT_R = 70.0
TIER_FRONT_Z = 2.4
ROW_DEPTH = 0.9
ROW_RISE = 0.4
ROW_COUNT = 48
PARAPET_HEIGHT = 1.2
PARAPET_CAP = 0.2
SEGMENTS_PER_SECTOR = 48
AISLE_AZ_STEP = 22.5
AISLE_WIDTH = 1.4

COLLECTION_NAME = "LowerTiers"
MATERIAL_NAME = "TierSeat"
MATERIAL_COLOR = (0.05, 0.06, 0.09, 1.0)

SECTORS: tuple[tuple[str, float], ...] = (
    ("n", -45.0),
    ("e", 45.0),
    ("s", 135.0),
    ("w", -135.0),
)
SECTOR_SPAN_DEG = 90.0


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        script_args = argv[argv.index("--") + 1 :]
    else:
        script_args = []

    parser = argparse.ArgumentParser(
        description="Generate circular lower tier seating meshes (.blend)."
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


def add_flat_quad(
    bm: bmesh.types.BMesh,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    p2: tuple[float, float, float],
    p3: tuple[float, float, float],
) -> None:
    """Add an unshared flat quad face so adjacent faces keep distinct normals."""
    v0 = bm.verts.new(p0)
    v1 = bm.verts.new(p1)
    v2 = bm.verts.new(p2)
    v3 = bm.verts.new(p3)
    face = bm.faces.new((v0, v1, v2, v3))
    face.smooth = False


def build_sector_mesh(sector: str, start_az_deg: float) -> bpy.types.Mesh:
    bm = bmesh.new()
    step_deg = SECTOR_SPAN_DEG / SEGMENTS_PER_SECTOR

    back_r = TIER_FRONT_R + ROW_DEPTH * ROW_COUNT
    last_tread_z = TIER_FRONT_Z + ROW_RISE * (ROW_COUNT - 1)
    parapet_top_z = last_tread_z + PARAPET_HEIGHT
    cap_outer_r = back_r + PARAPET_CAP

    for seg in range(SEGMENTS_PER_SECTOR):
        az0 = start_az_deg + step_deg * seg
        az1 = start_az_deg + step_deg * (seg + 1)

        # Front wall (r = TIER_FRONT_R, z = 0 -> TIER_FRONT_Z, normal toward centre).
        x0, y0 = polar_xy(TIER_FRONT_R, az0)
        x1, y1 = polar_xy(TIER_FRONT_R, az1)
        add_flat_quad(
            bm,
            (x0, y0, 0.0),
            (x1, y1, 0.0),
            (x1, y1, TIER_FRONT_Z),
            (x0, y0, TIER_FRONT_Z),
        )

        # 48 treads (horizontal, +Z normal) and 47 risers (vertical, normal toward centre).
        for row in range(ROW_COUNT):
            r_in = TIER_FRONT_R + ROW_DEPTH * row
            r_out = TIER_FRONT_R + ROW_DEPTH * (row + 1)
            z_tread = TIER_FRONT_Z + ROW_RISE * row

            xi0, yi0 = polar_xy(r_in, az0)
            xi1, yi1 = polar_xy(r_in, az1)
            xo0, yo0 = polar_xy(r_out, az0)
            xo1, yo1 = polar_xy(r_out, az1)

            add_flat_quad(
                bm,
                (xi0, yi0, z_tread),
                (xi1, yi1, z_tread),
                (xo1, yo1, z_tread),
                (xo0, yo0, z_tread),
            )

            if row < ROW_COUNT - 1:
                z_next = z_tread + ROW_RISE
                add_flat_quad(
                    bm,
                    (xo0, yo0, z_tread),
                    (xo1, yo1, z_tread),
                    (xo1, yo1, z_next),
                    (xo0, yo0, z_next),
                )

        # Back parapet wall (r = back_r, z = last_tread_z -> parapet_top_z, normal toward centre).
        xb0, yb0 = polar_xy(back_r, az0)
        xb1, yb1 = polar_xy(back_r, az1)
        add_flat_quad(
            bm,
            (xb0, yb0, last_tread_z),
            (xb1, yb1, last_tread_z),
            (xb1, yb1, parapet_top_z),
            (xb0, yb0, parapet_top_z),
        )

        # Back parapet top cap (r = back_r -> cap_outer_r, z = parapet_top_z, +Z normal).
        xc0, yc0 = polar_xy(cap_outer_r, az0)
        xc1, yc1 = polar_xy(cap_outer_r, az1)
        add_flat_quad(
            bm,
            (xb0, yb0, parapet_top_z),
            (xb1, yb1, parapet_top_z),
            (xc1, yc1, parapet_top_z),
            (xc0, yc0, parapet_top_z),
        )

    mesh = bpy.data.meshes.new(name=f"tiers-{sector}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def verify_sector_object(obj: bpy.types.Object) -> dict[str, object]:
    mesh = obj.data
    mat_w = obj.matrix_world

    vertical_count = 0
    horizontal_count = 0
    min_vertical_dot = float("inf")
    min_horizontal_nz = float("inf")
    failed_vertical = 0
    failed_horizontal = 0

    for poly in mesh.polygons:
        normal = poly.normal
        center = mat_w @ poly.center
        if abs(normal.z) < 1e-4:
            vertical_count += 1
            dot_val = float(normal.x * (-center.x) + normal.y * (-center.y))
            if dot_val < min_vertical_dot:
                min_vertical_dot = dot_val
            if dot_val <= 0.0:
                failed_vertical += 1
        else:
            horizontal_count += 1
            nz = float(normal.z)
            if nz < min_horizontal_nz:
                min_horizontal_nz = nz
            if nz <= 0.9999:
                failed_horizontal += 1

    if failed_vertical > 0:
        raise RuntimeError(
            f"{obj.name}: {failed_vertical} vertical faces not facing centre "
            f"(min dot={min_vertical_dot:.6f})."
        )
    if failed_horizontal > 0:
        raise RuntimeError(
            f"{obj.name}: {failed_horizontal} horizontal faces not +Z "
            f"(min nz={min_horizontal_nz:.6f})."
        )

    radii = [math.hypot(v.co.x, v.co.y) for v in mesh.vertices]
    zs = [float(v.co.z) for v in mesh.vertices]

    return {
        "object": obj.name,
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles_expected": len(mesh.polygons) * 2,
        "vertical_faces": vertical_count,
        "horizontal_faces": horizontal_count,
        "vertical_dot_neg_p_xy_min": round(min_vertical_dot, 6),
        "horizontal_normal_z_min": round(min_horizontal_nz, 6),
        "radius_range": [round(min(radii), 5), round(max(radii), 5)],
        "z_range": [round(min(zs), 5), round(max(zs), 5)],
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

    material = create_constant_material(MATERIAL_NAME, MATERIAL_COLOR)

    object_metrics: list[dict[str, object]] = []
    total_vertices = 0
    total_polygons = 0

    for sector, start_az_deg in SECTORS:
        mesh = build_sector_mesh(sector, start_az_deg)
        mesh.materials.append(material)

        obj = bpy.data.objects.new(f"tiers-{sector}", mesh)
        collection.objects.link(obj)
        obj.location = (0.0, 0.0, 0.0)
        obj.rotation_euler = (0.0, 0.0, 0.0)
        obj.scale = (1.0, 1.0, 1.0)

        bpy.context.view_layer.update()
        metrics = verify_sector_object(obj)
        object_metrics.append(metrics)
        total_vertices += int(metrics["vertices"])
        total_polygons += int(metrics["polygons"])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path))

    # Reopen saved .blend to confirm datablocks persisted cleanly.
    bpy.ops.wm.open_mainfile(filepath=str(output_path))
    reopened_col = bpy.data.collections.get(COLLECTION_NAME)
    reopened_mat = bpy.data.materials.get(MATERIAL_NAME)
    expected_names = [f"tiers-{sector}" for sector, _ in SECTORS]
    missing_objs = [name for name in expected_names if bpy.data.objects.get(name) is None]
    if reopened_col is None or reopened_mat is None or missing_objs:
        raise RuntimeError(
            f"Reopened .blend is missing expected datablocks (missing objects: {missing_objs})."
        )

    summary = {
        "output": str(output_path),
        "collection": COLLECTION_NAME,
        "materials": [m.name for m in bpy.data.materials],
        "total_vertices": total_vertices,
        "total_polygons": total_polygons,
        "total_triangles_expected": total_polygons * 2,
        "objects": object_metrics,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
