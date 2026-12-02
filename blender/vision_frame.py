"""Generate the center hung 4-sided vision frame in Blender for Kisarazu MegaStage.

Builds a single flat-shaded object `VisionFrame` in collection `VisionFrame` with two
constant opaque Principled BSDF materials:
  - Slot 0 `VisionFrame`: outer bezel faces, 0.30 m recessed opening side walls, top/bottom caps,
    and 4 top rigging lugs (base color (0.06, 0.06, 0.07), metallic 0.5, roughness 0.45).
  - Slot 1 `VisionBack`: 4 recessed backing panels at +-5.70 m behind each 11.2 x 6.3 m opening
    (base color (0.01, 0.01, 0.012), metallic 0.0, roughness 0.9).

The screen plane at +-5.80 m inside each opening is kept clear for the later screens task.

Usage via ResoLoop CLI:
    resoloop blender run blender/vision_frame.py \\
        --arg=--output --arg=blender/local/vision_frame.blend \\
        --json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector


COLLECTION_NAME = "VisionFrame"
OBJECT_NAME = "VisionFrame"

MAT_FRAME_NAME = "VisionFrame"
MAT_BACK_NAME = "VisionBack"

MATERIALS: tuple[tuple[str, tuple[float, float, float, float], float, float], ...] = (
    (MAT_FRAME_NAME, (0.06, 0.06, 0.07, 1.0), 0.5, 0.45),
    (MAT_BACK_NAME, (0.01, 0.01, 0.012, 1.0), 0.0, 0.9),
)

CENTER_Z = 26.8
OUTER_HALF = 6.0
Z_MIN = 23.2
Z_MAX = 30.4

OPEN_HALF = 5.6  # 11.2 m wide (16:9 with 6.3 m height)
OPEN_Z_MIN = 23.65
OPEN_Z_MAX = 29.95
RECESS_DEPTH = 0.30
BACK_HALF = OUTER_HALF - RECESS_DEPTH  # 5.70 m; screen plane at +-5.80 m stays clear

LUG_OFFSET = 4.5
LUG_HALF = 0.15  # 0.3 m cube
LUG_Z_MIN = Z_MAX  # 30.4
LUG_Z_MAX = Z_MAX + 0.30  # 30.7

LUG_CENTERS: tuple[tuple[float, float], ...] = (
    (-LUG_OFFSET, -LUG_OFFSET),
    (+LUG_OFFSET, -LUG_OFFSET),
    (+LUG_OFFSET, +LUG_OFFSET),
    (-LUG_OFFSET, +LUG_OFFSET),
)

BOX_CENTER = Vector((0.0, 0.0, CENTER_Z))


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        script_args = argv[argv.index("--") + 1 :]
    else:
        script_args = []

    parser = argparse.ArgumentParser(
        description="Generate the center hung 4-sided vision frame (.blend)."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output .blend file.",
    )
    return parser.parse_args(script_args)


def create_material(
    name: str,
    base_color: tuple[float, float, float, float],
    metallic: float,
    roughness: float,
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
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness

    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    return mat


def add_quad(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    coords: tuple[Vector, Vector, Vector, Vector],
    expected_normal: Vector,
    material_index: int,
    label: str,
    normal_failures: list[str],
) -> None:
    verts = tuple(bm.verts.new(c) for c in coords)
    face = bm.faces.new(verts)
    face.material_index = material_index
    face.smooth = False
    face.normal_update()

    dot_val = face.normal.dot(expected_normal.normalized())
    if dot_val < 0.999:
        normal_failures.append(
            f"{label}: expected {tuple(round(x, 3) for x in expected_normal)}, "
            f"got {tuple(round(x, 3) for x in face.normal)} (dot={dot_val:.4f})"
        )

    for loop, uv in zip(face.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        loop[uv_layer].uv = uv


def build_vision_frame_mesh() -> tuple[bpy.types.Mesh, dict[str, object]]:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    normal_failures: list[str] = []

    up = Vector((0.0, 0.0, 1.0))
    sides = (
        ("north", Vector((0.0, +1.0, 0.0)), Vector((-1.0, 0.0, 0.0))),
        ("east", Vector((+1.0, 0.0, 0.0)), Vector((0.0, +1.0, 0.0))),
        ("south", Vector((0.0, -1.0, 0.0)), Vector((+1.0, 0.0, 0.0))),
        ("west", Vector((-1.0, 0.0, 0.0)), Vector((0.0, -1.0, 0.0))),
    )

    for side_name, out_vec, u_vec in sides:
        def pt(u: float, z: float, d: float) -> Vector:
            return u_vec * u + up * z + out_vec * d

        # Mitered outer bezel (4 quads, no T-junctions), outward normal = +out_vec
        add_quad(
            bm,
            uv_layer,
            (
                pt(-OUTER_HALF, Z_MIN, OUTER_HALF),
                pt(+OUTER_HALF, Z_MIN, OUTER_HALF),
                pt(+OPEN_HALF, OPEN_Z_MIN, OUTER_HALF),
                pt(-OPEN_HALF, OPEN_Z_MIN, OUTER_HALF),
            ),
            out_vec,
            0,
            f"{side_name}_bezel_bottom",
            normal_failures,
        )
        add_quad(
            bm,
            uv_layer,
            (
                pt(-OPEN_HALF, OPEN_Z_MAX, OUTER_HALF),
                pt(+OPEN_HALF, OPEN_Z_MAX, OUTER_HALF),
                pt(+OUTER_HALF, Z_MAX, OUTER_HALF),
                pt(-OUTER_HALF, Z_MAX, OUTER_HALF),
            ),
            out_vec,
            0,
            f"{side_name}_bezel_top",
            normal_failures,
        )
        add_quad(
            bm,
            uv_layer,
            (
                pt(-OUTER_HALF, Z_MIN, OUTER_HALF),
                pt(-OPEN_HALF, OPEN_Z_MIN, OUTER_HALF),
                pt(-OPEN_HALF, OPEN_Z_MAX, OUTER_HALF),
                pt(-OUTER_HALF, Z_MAX, OUTER_HALF),
            ),
            out_vec,
            0,
            f"{side_name}_bezel_left",
            normal_failures,
        )
        add_quad(
            bm,
            uv_layer,
            (
                pt(+OPEN_HALF, OPEN_Z_MIN, OUTER_HALF),
                pt(+OUTER_HALF, Z_MIN, OUTER_HALF),
                pt(+OUTER_HALF, Z_MAX, OUTER_HALF),
                pt(+OPEN_HALF, OPEN_Z_MAX, OUTER_HALF),
            ),
            out_vec,
            0,
            f"{side_name}_bezel_right",
            normal_failures,
        )

        # Recessed backing panel at +-5.70 m (VisionBack, slot 1), outward normal = +out_vec
        add_quad(
            bm,
            uv_layer,
            (
                pt(-OPEN_HALF, OPEN_Z_MIN, BACK_HALF),
                pt(+OPEN_HALF, OPEN_Z_MIN, BACK_HALF),
                pt(+OPEN_HALF, OPEN_Z_MAX, BACK_HALF),
                pt(-OPEN_HALF, OPEN_Z_MAX, BACK_HALF),
            ),
            out_vec,
            1,
            f"{side_name}_back_panel",
            normal_failures,
        )

        # 4 inner reveal walls of the 0.30 m recess (VisionFrame, slot 0), normals into the opening
        add_quad(
            bm,
            uv_layer,
            (
                pt(-OPEN_HALF, OPEN_Z_MIN, OUTER_HALF),
                pt(+OPEN_HALF, OPEN_Z_MIN, OUTER_HALF),
                pt(+OPEN_HALF, OPEN_Z_MIN, BACK_HALF),
                pt(-OPEN_HALF, OPEN_Z_MIN, BACK_HALF),
            ),
            +up,
            0,
            f"{side_name}_recess_bottom",
            normal_failures,
        )
        add_quad(
            bm,
            uv_layer,
            (
                pt(-OPEN_HALF, OPEN_Z_MAX, BACK_HALF),
                pt(+OPEN_HALF, OPEN_Z_MAX, BACK_HALF),
                pt(+OPEN_HALF, OPEN_Z_MAX, OUTER_HALF),
                pt(-OPEN_HALF, OPEN_Z_MAX, OUTER_HALF),
            ),
            -up,
            0,
            f"{side_name}_recess_top",
            normal_failures,
        )
        add_quad(
            bm,
            uv_layer,
            (
                pt(-OPEN_HALF, OPEN_Z_MIN, BACK_HALF),
                pt(-OPEN_HALF, OPEN_Z_MAX, BACK_HALF),
                pt(-OPEN_HALF, OPEN_Z_MAX, OUTER_HALF),
                pt(-OPEN_HALF, OPEN_Z_MIN, OUTER_HALF),
            ),
            +u_vec,
            0,
            f"{side_name}_recess_left",
            normal_failures,
        )
        add_quad(
            bm,
            uv_layer,
            (
                pt(+OPEN_HALF, OPEN_Z_MIN, OUTER_HALF),
                pt(+OPEN_HALF, OPEN_Z_MAX, OUTER_HALF),
                pt(+OPEN_HALF, OPEN_Z_MAX, BACK_HALF),
                pt(+OPEN_HALF, OPEN_Z_MIN, BACK_HALF),
            ),
            -u_vec,
            0,
            f"{side_name}_recess_right",
            normal_failures,
        )

    # Top cap (z = 30.4, normal +Z) and bottom cap (z = 23.2, normal -Z)
    add_quad(
        bm,
        uv_layer,
        (
            Vector((-OUTER_HALF, -OUTER_HALF, Z_MAX)),
            Vector((+OUTER_HALF, -OUTER_HALF, Z_MAX)),
            Vector((+OUTER_HALF, +OUTER_HALF, Z_MAX)),
            Vector((-OUTER_HALF, +OUTER_HALF, Z_MAX)),
        ),
        +up,
        0,
        "top_cap",
        normal_failures,
    )
    add_quad(
        bm,
        uv_layer,
        (
            Vector((-OUTER_HALF, -OUTER_HALF, Z_MIN)),
            Vector((-OUTER_HALF, +OUTER_HALF, Z_MIN)),
            Vector((+OUTER_HALF, +OUTER_HALF, Z_MIN)),
            Vector((+OUTER_HALF, -OUTER_HALF, Z_MIN)),
        ),
        -up,
        0,
        "bottom_cap",
        normal_failures,
    )

    # 4 top rigging lugs (0.3 x 0.3 x 0.3 m at (+-4.5, +-4.5), z = 30.4..30.7), 5 visible faces each
    for idx, (cx, cy) in enumerate(LUG_CENTERS):
        x0, x1 = cx - LUG_HALF, cx + LUG_HALF
        y0, y1 = cy - LUG_HALF, cy + LUG_HALF
        z0, z1 = LUG_Z_MIN, LUG_Z_MAX

        lug_faces = (
            ("top", (Vector((x0, y0, z1)), Vector((x1, y0, z1)), Vector((x1, y1, z1)), Vector((x0, y1, z1))), Vector((0.0, 0.0, +1.0))),
            ("south", (Vector((x0, y0, z0)), Vector((x1, y0, z0)), Vector((x1, y0, z1)), Vector((x0, y0, z1))), Vector((0.0, -1.0, 0.0))),
            ("east", (Vector((x1, y0, z0)), Vector((x1, y1, z0)), Vector((x1, y1, z1)), Vector((x1, y0, z1))), Vector((+1.0, 0.0, 0.0))),
            ("north", (Vector((x1, y1, z0)), Vector((x0, y1, z0)), Vector((x0, y1, z1)), Vector((x1, y1, z1))), Vector((0.0, +1.0, 0.0))),
            ("west", (Vector((x0, y1, z0)), Vector((x0, y0, z0)), Vector((x0, y0, z1)), Vector((x0, y1, z1))), Vector((-1.0, 0.0, 0.0))),
        )
        for face_name, coords, expected_n in lug_faces:
            add_quad(
                bm,
                uv_layer,
                coords,
                expected_n,
                0,
                f"lug_{idx}_{face_name}",
                normal_failures,
            )

    if normal_failures:
        raise RuntimeError(
            f"Found {len(normal_failures)} misoriented faces; first: {normal_failures[0]}"
        )

    # Merge coincident vertices on shared edges for clean topology (only exact duplicates)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)

    mesh = bpy.data.meshes.new(name=f"{OBJECT_NAME}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    mesh.uv_layers.active_index = 0
    if mesh.uv_layers:
        mesh.uv_layers[0].active = True
        mesh.uv_layers[0].active_render = True
    mesh.update()

    return mesh, {"construction_normal_failures": len(normal_failures)}


def verify_vision_frame(
    obj: bpy.types.Object, build_info: dict[str, object]
) -> dict[str, object]:
    mesh = obj.data
    mat_w = obj.matrix_world
    mesh.calc_loop_triangles()

    xs = [float((mat_w @ v.co).x) for v in mesh.vertices]
    ys = [float((mat_w @ v.co).y) for v in mesh.vertices]
    zs = [float((mat_w @ v.co).z) for v in mesh.vertices]

    if (
        abs(min(xs) - (-OUTER_HALF)) > 1e-4
        or abs(max(xs) - OUTER_HALF) > 1e-4
        or abs(min(ys) - (-OUTER_HALF)) > 1e-4
        or abs(max(ys) - OUTER_HALF) > 1e-4
        or abs(min(zs) - Z_MIN) > 1e-4
        or abs(max(zs) - LUG_Z_MAX) > 1e-4
    ):
        raise RuntimeError(
            f"Bounding box mismatch: x=[{min(xs)}, {max(xs)}], "
            f"y=[{min(ys)}, {max(ys)}], z=[{min(zs)}, {max(zs)}]."
        )

    polys_by_material: dict[str, int] = {MAT_FRAME_NAME: 0, MAT_BACK_NAME: 0}
    tris_by_material: dict[str, int] = {MAT_FRAME_NAME: 0, MAT_BACK_NAME: 0}
    for poly in mesh.polygons:
        mat_name = mesh.materials[poly.material_index].name
        polys_by_material[mat_name] += 1
    for tri in mesh.loop_triangles:
        mat_name = mesh.materials[tri.material_index].name
        tris_by_material[mat_name] += 1

    # Inspect the 4 VisionBack panels for exact opening bounds and +-5.70 placement
    openings: dict[str, dict[str, object]] = {}
    outer_shell_inward = 0
    recess_wall_inward = 0
    lug_inward = 0
    outer_shell_count = 0
    recess_wall_count = 0
    lug_face_count = 0

    for poly in mesh.polygons:
        center = mat_w @ poly.center
        normal = poly.normal
        mat_name = mesh.materials[poly.material_index].name

        if center.z > Z_MAX + 1e-4:
            # Belongs to one of the 4 rigging lugs
            lug_face_count += 1
            nearest_lug = min(
                LUG_CENTERS,
                key=lambda c: (center.x - c[0]) ** 2 + (center.y - c[1]) ** 2,
            )
            lug_center = Vector((nearest_lug[0], nearest_lug[1], 0.5 * (LUG_Z_MIN + LUG_Z_MAX)))
            if (lug_center - center).dot(normal) >= 0.0:
                lug_inward += 1
        elif (
            BACK_HALF + 0.01 < max(abs(center.x), abs(center.y)) < OUTER_HALF - 0.01
        ) and (OPEN_Z_MIN - 1e-3 <= center.z <= OPEN_Z_MAX + 1e-3):
            # Recess inner reveal wall (depth between 5.70 and 6.00)
            recess_wall_count += 1
            # Reveal wall must face into the opening cavity (toward opening centre on its side)
            if abs(center.y) > abs(center.x):
                cavity_center = Vector((0.0, center.y, CENTER_Z))
            else:
                cavity_center = Vector((center.x, 0.0, CENTER_Z))
            if (cavity_center - center).dot(normal) <= 0.0:
                recess_wall_inward += 1
        else:
            # Outer shell face (outer bezels, caps, or back panels)
            outer_shell_count += 1
            if (BOX_CENTER - center).dot(normal) >= 0.0:
                outer_shell_inward += 1

        if mat_name == MAT_BACK_NAME:
            v_coords = [mat_w @ mesh.vertices[vi].co for vi in poly.vertices]
            if abs(center.y) > abs(center.x):
                side = "north" if center.y > 0.0 else "south"
                along = [float(p.x) for p in v_coords]
                plane_pos = float(center.y)
            else:
                side = "east" if center.x > 0.0 else "west"
                along = [float(p.y) for p in v_coords]
                plane_pos = float(center.x)
            z_vals = [float(p.z) for p in v_coords]
            openings[side] = {
                "back_plane_coord": round(plane_pos, 5),
                "along_range": [round(min(along), 5), round(max(along), 5)],
                "z_range": [round(min(z_vals), 5), round(max(z_vals), 5)],
                "normal": [round(float(normal.x), 4), round(float(normal.y), 4), round(float(normal.z), 4)],
            }

    if set(openings.keys()) != {"north", "east", "south", "west"}:
        raise RuntimeError(f"Expected 4 VisionBack panels, found: {sorted(openings.keys())}")

    for side, info in openings.items():
        if abs(abs(float(info["back_plane_coord"])) - BACK_HALF) > 1e-4:
            raise RuntimeError(f"{side} back plane at {info['back_plane_coord']}, expected +-{BACK_HALF}.")
        if info["along_range"] != [-OPEN_HALF, OPEN_HALF]:
            raise RuntimeError(f"{side} opening span {info['along_range']}, expected [-{OPEN_HALF}, {OPEN_HALF}].")
        if info["z_range"] != [OPEN_Z_MIN, OPEN_Z_MAX]:
            raise RuntimeError(f"{side} opening z {info['z_range']}, expected [{OPEN_Z_MIN}, {OPEN_Z_MAX}].")

    # Verify screen plane (+-5.80) inside each opening has no vertices obstructing it
    screen_plane_obstructions = 0
    for vert in mesh.vertices:
        co = mat_w @ vert.co
        in_z = OPEN_Z_MIN + 1e-3 < co.z < OPEN_Z_MAX - 1e-3
        if in_z and (
            (BACK_HALF + 1e-3 < abs(co.y) < OUTER_HALF - 1e-3 and abs(co.x) < OPEN_HALF - 1e-3)
            or (BACK_HALF + 1e-3 < abs(co.x) < OUTER_HALF - 1e-3 and abs(co.y) < OPEN_HALF - 1e-3)
        ):
            screen_plane_obstructions += 1
    if screen_plane_obstructions > 0:
        raise RuntimeError(f"Found {screen_plane_obstructions} vertices obstructing the screen plane at +-5.80.")

    total_non_outward = outer_shell_inward + recess_wall_inward + lug_inward
    if total_non_outward > 0:
        raise RuntimeError(
            f"Found non-outward faces: outer={outer_shell_inward}, recess={recess_wall_inward}, lug={lug_inward}."
        )

    uv_layer = mesh.uv_layers.active
    if uv_layer is None:
        raise RuntimeError("VisionFrame mesh has no active UV layer.")
    uv_out = sum(
        1
        for d in uv_layer.data
        if d.uv.x < -1e-6 or d.uv.x > 1.0 + 1e-6 or d.uv.y < -1e-6 or d.uv.y > 1.0 + 1e-6
    )
    if uv_out > 0:
        raise RuntimeError(f"Found {uv_out} UV coordinates outside [0, 1].")

    return {
        "object": obj.name,
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles": len(mesh.loop_triangles),
        "bbox": {
            "x": [round(min(xs), 5), round(max(xs), 5)],
            "y": [round(min(ys), 5), round(max(ys), 5)],
            "z": [round(min(zs), 5), round(max(zs), 5)],
        },
        "polygons_by_material": polys_by_material,
        "triangles_by_material": tris_by_material,
        "openings": openings,
        "screen_plane_obstructions": screen_plane_obstructions,
        "normal_check": {
            "outer_shell_faces": outer_shell_count,
            "outer_shell_inward": outer_shell_inward,
            "recess_wall_faces": recess_wall_count,
            "recess_wall_inward": recess_wall_inward,
            "lug_faces": lug_face_count,
            "lug_inward": lug_inward,
            "total_non_outward": total_non_outward,
        },
        **build_info,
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

    mesh, build_info = build_vision_frame_mesh()
    for mat_name, base_color, metallic, roughness in MATERIALS:
        mat = create_material(mat_name, base_color, metallic, roughness)
        mesh.materials.append(mat)

    obj = bpy.data.objects.new(OBJECT_NAME, mesh)
    collection.objects.link(obj)
    obj.location = (0.0, 0.0, 0.0)
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = (1.0, 1.0, 1.0)

    bpy.context.view_layer.update()
    metrics = verify_vision_frame(obj, build_info)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path))

    # Reopen saved .blend to confirm datablocks persisted cleanly.
    bpy.ops.wm.open_mainfile(filepath=str(output_path))
    if bpy.data.collections.get(COLLECTION_NAME) is None:
        raise RuntimeError(f"Reopened .blend is missing collection {COLLECTION_NAME}.")
    if bpy.data.objects.get(OBJECT_NAME) is None:
        raise RuntimeError(f"Reopened .blend is missing object {OBJECT_NAME}.")
    for mat_name, _, _, _ in MATERIALS:
        if bpy.data.materials.get(mat_name) is None:
            raise RuntimeError(f"Reopened .blend is missing material {mat_name}.")

    summary = {
        "output": str(output_path),
        "collection": COLLECTION_NAME,
        "materials": [m.name for m in bpy.data.materials],
        "metrics": metrics,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
