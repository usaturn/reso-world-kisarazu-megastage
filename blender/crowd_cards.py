"""Generate prototype arena crowd cards mesh in Blender for Kisarazu MegaStage.

Builds a single mesh object (`CrowdProtoN`) in collection `CrowdProto` with
constant-color opaque Principled BSDF material `CrowdCardsProto`.

Usage via ResoLoop CLI:
    resoloop blender run blender/crowd_cards.py \\
        --arg=--output --arg=blender/local/crowd-proto.blend \\
        --json
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy


COLLECTION_NAME = "CrowdProto"
OBJECT_NAME = "CrowdProtoN"
MATERIAL_NAME = "CrowdCardsProto"

RANDOM_SEED = 20261202

X_MIN = -69.0
X_MAX = 69.0
Y_MIN = 42.5
Y_MAX = 69.5

ROW_STEP = 1.0
COL_STEP = 1.6
ODD_ROW_OFFSET = 0.8

JITTER_X = 0.3
JITTER_Y = 0.25
SCALE_MIN = 0.92
SCALE_MAX = 1.08

BASE_CARD_WIDTH = 2.0
BASE_CARD_HEIGHT = 2.0

ATLAS_WIDTH = 2048.0
ATLAS_HEIGHT = 1024.0
ATLAS_COLS = 4
ATLAS_ROWS = 2
ATLAS_PAD_PX = 2.0


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        script_args = argv[argv.index("--") + 1 :]
    else:
        script_args = []

    parser = argparse.ArgumentParser(
        description="Generate prototype arena crowd card mesh (.blend)."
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


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def atlas_cell_uv(cell_index: int, flip_x: bool) -> tuple[float, float, float, float]:
    col = cell_index % ATLAS_COLS
    row = cell_index // ATLAS_COLS

    pad_u = ATLAS_PAD_PX / ATLAS_WIDTH
    pad_v = ATLAS_PAD_PX / ATLAS_HEIGHT

    u0 = col / ATLAS_COLS + pad_u
    u1 = (col + 1) / ATLAS_COLS - pad_u
    v1 = 1.0 - row / ATLAS_ROWS - pad_v
    v0 = 1.0 - (row + 1) / ATLAS_ROWS + pad_v

    if flip_x:
        u0, u1 = u1, u0
    return u0, u1, v0, v1


def build_crowd_mesh(name: str) -> tuple[bpy.types.Mesh, int, dict[int, int], int]:
    rng = random.Random(RANDOM_SEED)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    card_count = 0
    cell_counts: dict[int, int] = {i: 0 for i in range(ATLAS_COLS * ATLAS_ROWS)}
    flipped_count = 0

    row_count = int(round((Y_MAX - Y_MIN) / ROW_STEP)) + 1
    for k in range(row_count):
        base_y = Y_MIN + ROW_STEP * k
        if base_y > Y_MAX + 1e-9:
            break

        x_start = X_MIN + (ODD_ROW_OFFSET if (k % 2 == 1) else 0.0)
        j = 0
        while True:
            base_x = x_start + COL_STEP * j
            if base_x > X_MAX + 1e-9:
                break
            j += 1

            cx = clamp(base_x + rng.uniform(-JITTER_X, JITTER_X), X_MIN, X_MAX)
            cy = clamp(base_y + rng.uniform(-JITTER_Y, JITTER_Y), Y_MIN, Y_MAX)
            scale = rng.uniform(SCALE_MIN, SCALE_MAX)

            width = BASE_CARD_WIDTH * scale
            height = BASE_CARD_HEIGHT * scale

            dist = math.hypot(cx, cy)
            if dist <= 1e-9:
                raise ValueError(f"Card center too close to origin: ({cx}, {cy})")
            dx = cx / dist
            dy = cy / dist

            # Right vector when looking from origin toward the card center: (dy, -dx, 0)
            rx = dy
            ry = -dx
            half_w = 0.5 * width

            v_bl = bm.verts.new((cx - rx * half_w, cy - ry * half_w, 0.0))
            v_br = bm.verts.new((cx + rx * half_w, cy + ry * half_w, 0.0))
            v_tr = bm.verts.new((cx + rx * half_w, cy + ry * half_w, height))
            v_tl = bm.verts.new((cx - rx * half_w, cy - ry * half_w, height))

            face = bm.faces.new((v_bl, v_br, v_tr, v_tl))
            face.smooth = False

            cell = rng.randrange(ATLAS_COLS * ATLAS_ROWS)
            flip_x = rng.random() < 0.5
            cell_counts[cell] += 1
            if flip_x:
                flipped_count += 1

            u0, u1, v0, v1 = atlas_cell_uv(cell, flip_x)
            loop_uvs = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
            for loop, uv in zip(face.loops, loop_uvs):
                loop[uv_layer].uv = uv

            card_count += 1

    mesh = bpy.data.meshes.new(name=name)
    bm.to_mesh(mesh)
    bm.free()

    mesh.uv_layers.active_index = 0
    if mesh.uv_layers:
        mesh.uv_layers[0].active = True
        mesh.uv_layers[0].active_render = True
    mesh.update()
    return mesh, card_count, cell_counts, flipped_count


def verify_mesh(obj: bpy.types.Object, expected_cards: int) -> dict[str, object]:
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
        # Normal should point horizontally toward the origin (center of arena).
        dot_val = float(poly.normal.x * (-center.x) + poly.normal.y * (-center.y))
        if dot_val < min_dot:
            min_dot = dot_val
        if dot_val > max_dot:
            max_dot = dot_val
        if dot_val <= 0.0:
            failed_normals += 1

    uv_layer = mesh.uv_layers.active
    if uv_layer is None:
        raise RuntimeError("Mesh has no active UV layer.")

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

    if len(mesh.polygons) != expected_cards:
        raise RuntimeError(
            f"Polygon count mismatch: got {len(mesh.polygons)}, expected {expected_cards}"
        )
    if failed_normals > 0:
        raise RuntimeError(
            f"Normal check failed on {failed_normals} faces (min dot={min_dot:.6f})."
        )
    if uv_out_of_range > 0:
        raise RuntimeError(f"UV check failed on {uv_out_of_range} loops.")

    return {
        "object": obj.name,
        "card_count": expected_cards,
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

    mesh, card_count, cell_counts, flipped_count = build_crowd_mesh(f"{OBJECT_NAME}_Mesh")
    material = create_constant_material(MATERIAL_NAME, (0.5, 0.5, 0.5, 1.0))
    mesh.materials.append(material)

    obj = bpy.data.objects.new(OBJECT_NAME, mesh)
    collection.objects.link(obj)
    obj.location = (0.0, 0.0, 0.0)
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = (1.0, 1.0, 1.0)

    bpy.context.view_layer.update()
    metrics = verify_mesh(obj, card_count)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path))

    # Reopen saved .blend to confirm datablocks persisted cleanly.
    bpy.ops.wm.open_mainfile(filepath=str(output_path))
    reopened_col = bpy.data.collections.get(COLLECTION_NAME)
    reopened_obj = bpy.data.objects.get(OBJECT_NAME)
    reopened_mat = bpy.data.materials.get(MATERIAL_NAME)
    if reopened_col is None or reopened_obj is None or reopened_mat is None:
        raise RuntimeError("Reopened .blend is missing expected collection, object, or material.")

    summary = {
        "output": str(output_path),
        "collection": COLLECTION_NAME,
        "materials": [m.name for m in bpy.data.materials],
        "seed": RANDOM_SEED,
        "cell_counts": cell_counts,
        "flipped_count": flipped_count,
        "metrics": metrics,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
