"""Generate the stage perimeter box truss and corner towers in Blender for Kisarazu MegaStage.

Builds a single object `Truss` in collection `Truss` with constant opaque Principled BSDF
material `TrussAluminium`:
  - Four horizontal box-truss spans along x = +-35.0 and y = +-35.0 (70 m centrelines),
    centre height z = 21.8 m, 0.76 m square outer section (chord centres at +-0.355 m,
    chord diameter 0.05 m with 8 sides -> bottom chord underside at z = 21.42 m).
  - Four vertical corner towers centred at (+-35.0, +-35.0) from z = 1.8 m to z = 22.18 m,
    each with a 1.0 x 1.0 x 0.04 m base plate (z = 1.80..1.84 m).
  - Four corner blocks (0.84 x 0.84 m in XY, z = 21.42..22.18 m) enclosing chord junctions.
  - Approximately 1.0 m equal panels with 4 cross members per joint and alternating zig-zag
    diagonals on all 4 faces (diameter 0.025 m, 6 sides).

Usage via ResoLoop CLI:
    resoloop blender run blender/truss.py \\
        --arg=--output --arg=blender/local/truss.blend \\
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
from mathutils import Vector


COLLECTION_NAME = "Truss"
OBJECT_NAME = "Truss"
MATERIAL_NAME = "TrussAluminium"
MATERIAL_BASE_COLOR = (0.72, 0.73, 0.75, 1.0)
MATERIAL_METALLIC = 1.0
MATERIAL_ROUGHNESS = 0.4

RING_HALF = 35.0
RING_Z = 21.8
STAGE_Z = 1.8

CHORD_OFFSET = 0.355
CHORD_RADIUS = 0.025
CHORD_SIDES = 8

BRACE_RADIUS = 0.0125
BRACE_SIDES = 6

BASE_PLATE_HALF = 0.50
BASE_PLATE_THICKNESS = 0.04

CORNER_BLOCK_HALF = 0.42
CORNER_BLOCK_Z_MIN = RING_Z - CHORD_OFFSET - CHORD_RADIUS  # 21.42
CORNER_BLOCK_Z_MAX = RING_Z + CHORD_OFFSET + CHORD_RADIUS  # 22.18

PANEL_TARGET_LENGTH = 1.0
MAX_TRIANGLES = 60_000

SECTION_OFFSETS: tuple[tuple[float, float], ...] = (
    (-CHORD_OFFSET, -CHORD_OFFSET),
    (+CHORD_OFFSET, -CHORD_OFFSET),
    (+CHORD_OFFSET, +CHORD_OFFSET),
    (-CHORD_OFFSET, +CHORD_OFFSET),
)

TOWER_CENTERS: tuple[tuple[float, float], ...] = (
    (-RING_HALF, -RING_HALF),
    (+RING_HALF, -RING_HALF),
    (+RING_HALF, +RING_HALF),
    (-RING_HALF, +RING_HALF),
)


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        script_args = argv[argv.index("--") + 1 :]
    else:
        script_args = []

    parser = argparse.ArgumentParser(
        description="Generate the perimeter box truss and corner towers (.blend)."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output .blend file.",
    )
    return parser.parse_args(script_args)


def create_material() -> bpy.types.Material:
    mat = bpy.data.materials.new(name=MATERIAL_NAME)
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
    bsdf.inputs["Base Color"].default_value = MATERIAL_BASE_COLOR
    bsdf.inputs["Metallic"].default_value = MATERIAL_METALLIC
    bsdf.inputs["Roughness"].default_value = MATERIAL_ROUGHNESS

    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    return mat


def ortho_basis(axis: Vector) -> tuple[Vector, Vector]:
    """Return right-handed (e1, e2) perpendicular to unit vector `axis` with e1 x e2 == axis."""
    if abs(axis.z) < 0.9:
        ref = Vector((0.0, 0.0, 1.0))
    else:
        ref = Vector((1.0, 0.0, 0.0))
    e1 = ref.cross(axis).normalized()
    e2 = axis.cross(e1).normalized()
    return e1, e2


def add_tube(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    p0: Vector,
    p1: Vector,
    radius: float,
    sides: int,
    normal_failures: list[str],
    length_segments: int = 1,
) -> None:
    """Add an open smooth-shaded cylindrical tube from p0 to p1 with outward normals."""
    vec = p1 - p0
    length = vec.length
    if length <= 1e-6:
        raise ValueError(f"Degenerate tube between {p0} and {p1}.")

    axis = vec / length
    e1, e2 = ortho_basis(axis)

    rings: list[list[bmesh.types.BMVert]] = []
    for seg in range(length_segments + 1):
        t = seg / length_segments
        center_p = p0 + vec * t
        ring: list[bmesh.types.BMVert] = []
        for k in range(sides):
            theta = 2.0 * math.pi * k / sides
            offset = (math.cos(theta) * e1 + math.sin(theta) * e2) * radius
            ring.append(bm.verts.new(center_p + offset))
        rings.append(ring)

    for seg in range(length_segments):
        ring0 = rings[seg]
        ring1 = rings[seg + 1]
        v_lo = seg / length_segments
        v_hi = (seg + 1) / length_segments
        for k in range(sides):
            k_next = (k + 1) % sides
            v00 = ring0[k]
            v01 = ring0[k_next]
            v11 = ring1[k_next]
            v10 = ring1[k]

            face = bm.faces.new((v00, v01, v11, v10))
            face.smooth = True

            # Verify outward normal relative to the tube centreline.
            face.normal_update()
            center = face.calc_center_median()
            proj = p0 + axis * (center - p0).dot(axis)
            outward = center - proj
            if face.normal.dot(outward) <= 0.0:
                normal_failures.append(f"tube face inward at {tuple(round(c, 4) for c in center)}")

            u0 = k / sides
            u1 = (k + 1) / sides
            for loop, uv in zip(face.loops, ((u0, v_lo), (u1, v_lo), (u1, v_hi), (u0, v_hi))):
                loop[uv_layer].uv = uv


def add_box(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
    z_min: float,
    z_max: float,
    normal_failures: list[str],
) -> None:
    """Add a closed flat-shaded axis-aligned box with outward normals."""
    v000 = bm.verts.new((x_min, y_min, z_min))
    v100 = bm.verts.new((x_max, y_min, z_min))
    v110 = bm.verts.new((x_max, y_max, z_min))
    v010 = bm.verts.new((x_min, y_max, z_min))
    v001 = bm.verts.new((x_min, y_min, z_max))
    v101 = bm.verts.new((x_max, y_min, z_max))
    v111 = bm.verts.new((x_max, y_max, z_max))
    v011 = bm.verts.new((x_min, y_max, z_max))

    center = Vector(((x_min + x_max) * 0.5, (y_min + y_max) * 0.5, (z_min + z_max) * 0.5))
    quads = (
        (v000, v010, v110, v100),  # -Z
        (v001, v101, v111, v011),  # +Z
        (v000, v100, v101, v001),  # -Y
        (v100, v110, v111, v101),  # +X
        (v110, v010, v011, v111),  # +Y
        (v010, v000, v001, v011),  # -X
    )
    quad_uvs = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))

    for verts in quads:
        face = bm.faces.new(verts)
        face.smooth = False
        face.normal_update()
        outward = face.calc_center_median() - center
        if face.normal.dot(outward) <= 0.0:
            normal_failures.append(
                f"box face inward at {tuple(round(c, 4) for c in face.calc_center_median())}"
            )
        for loop, uv in zip(face.loops, quad_uvs):
            loop[uv_layer].uv = uv


def add_truss_run(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    origin: Vector,
    axis: Vector,
    u_vec: Vector,
    v_vec: Vector,
    chord_start: float,
    chord_end: float,
    panel_start: float,
    panel_end: float,
    normal_failures: list[str],
    chord_length_segments: int = 1,
) -> int:
    """Build 4 chords, cross members at every panel joint, and zig-zag diagonals on all 4 faces."""
    def pt(s: float, u: float, v: float) -> Vector:
        return origin + axis * s + u_vec * u + v_vec * v

    # 4 longitudinal chords
    for u, v in SECTION_OFFSETS:
        add_tube(
            bm,
            uv_layer,
            pt(chord_start, u, v),
            pt(chord_end, u, v),
            CHORD_RADIUS,
            CHORD_SIDES,
            normal_failures,
            length_segments=chord_length_segments,
        )

    span_len = panel_end - panel_start
    panel_count = max(1, round(span_len / PANEL_TARGET_LENGTH))
    step = span_len / panel_count

    # Cross members at every joint (0..panel_count)
    for i in range(panel_count + 1):
        s = panel_start + i * step
        for face_idx in range(4):
            ua, va = SECTION_OFFSETS[face_idx]
            ub, vb = SECTION_OFFSETS[(face_idx + 1) % 4]
            add_tube(
                bm,
                uv_layer,
                pt(s, ua, va),
                pt(s, ub, vb),
                BRACE_RADIUS,
                BRACE_SIDES,
                normal_failures,
            )

    # Alternating zig-zag diagonals on each of the 4 truss faces
    for i in range(panel_count):
        s0 = panel_start + i * step
        s1 = panel_start + (i + 1) * step
        for face_idx in range(4):
            ua, va = SECTION_OFFSETS[face_idx]
            ub, vb = SECTION_OFFSETS[(face_idx + 1) % 4]
            if i % 2 == 0:
                p0 = pt(s0, ua, va)
                p1 = pt(s1, ub, vb)
            else:
                p0 = pt(s0, ub, vb)
                p1 = pt(s1, ua, va)
            add_tube(
                bm,
                uv_layer,
                p0,
                p1,
                BRACE_RADIUS,
                BRACE_SIDES,
                normal_failures,
            )

    return panel_count


def build_truss_mesh() -> tuple[bpy.types.Mesh, dict[str, object]]:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    normal_failures: list[str] = []

    horiz_panel_limit = RING_HALF - CORNER_BLOCK_HALF  # 34.58 m
    horiz_chord_limit = RING_HALF - 0.20  # 34.80 m (embedded inside the 0.84 m corner block)

    horiz_runs = (
        ("north", Vector((0.0, +RING_HALF, RING_Z)), Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0)), Vector((0.0, 0.0, 1.0))),
        ("south", Vector((0.0, -RING_HALF, RING_Z)), Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0)), Vector((0.0, 0.0, 1.0))),
        ("east", Vector((+RING_HALF, 0.0, RING_Z)), Vector((0.0, 1.0, 0.0)), Vector((1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0))),
        ("west", Vector((-RING_HALF, 0.0, RING_Z)), Vector((0.0, 1.0, 0.0)), Vector((1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0))),
    )
    horiz_panels: dict[str, int] = {}
    for name, origin, axis, u_vec, v_vec in horiz_runs:
        horiz_panels[name] = add_truss_run(
            bm,
            uv_layer,
            origin=origin,
            axis=axis,
            u_vec=u_vec,
            v_vec=v_vec,
            chord_start=-horiz_chord_limit,
            chord_end=+horiz_chord_limit,
            panel_start=-horiz_panel_limit,
            panel_end=+horiz_panel_limit,
            normal_failures=normal_failures,
            chord_length_segments=7,
        )

    tower_panel_start = STAGE_Z + BASE_PLATE_THICKNESS  # 1.84 m
    tower_panel_end = CORNER_BLOCK_Z_MIN  # 21.42 m
    tower_chord_start = STAGE_Z + 0.02  # embedded inside base plate (1.80..1.84)
    tower_chord_end = CORNER_BLOCK_Z_MAX - 0.02  # embedded inside corner block (21.42..22.18)

    tower_panels: list[int] = []
    for cx, cy in TOWER_CENTERS:
        count = add_truss_run(
            bm,
            uv_layer,
            origin=Vector((cx, cy, 0.0)),
            axis=Vector((0.0, 0.0, 1.0)),
            u_vec=Vector((1.0, 0.0, 0.0)),
            v_vec=Vector((0.0, 1.0, 0.0)),
            chord_start=tower_chord_start,
            chord_end=tower_chord_end,
            panel_start=tower_panel_start,
            panel_end=tower_panel_end,
            normal_failures=normal_failures,
            chord_length_segments=2,
        )
        tower_panels.append(count)

        # Base plate: 1.0 x 1.0 m, z = 1.80..1.84
        add_box(
            bm,
            uv_layer,
            cx - BASE_PLATE_HALF,
            cx + BASE_PLATE_HALF,
            cy - BASE_PLATE_HALF,
            cy + BASE_PLATE_HALF,
            STAGE_Z,
            STAGE_Z + BASE_PLATE_THICKNESS,
            normal_failures,
        )

        # Corner block: 0.84 x 0.84 m in XY, z = 21.42..22.18
        add_box(
            bm,
            uv_layer,
            cx - CORNER_BLOCK_HALF,
            cx + CORNER_BLOCK_HALF,
            cy - CORNER_BLOCK_HALF,
            cy + CORNER_BLOCK_HALF,
            CORNER_BLOCK_Z_MIN,
            CORNER_BLOCK_Z_MAX,
            normal_failures,
        )

    if normal_failures:
        raise RuntimeError(
            f"Found {len(normal_failures)} inward-facing polygons; first: {normal_failures[0]}"
        )

    mesh = bpy.data.meshes.new(name=f"{OBJECT_NAME}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    mesh.uv_layers.active_index = 0
    if mesh.uv_layers:
        mesh.uv_layers[0].active = True
        mesh.uv_layers[0].active_render = True
    mesh.update()

    build_info: dict[str, object] = {
        "horizontal_panels_per_side": horiz_panels,
        "horizontal_panel_span_m": round(2.0 * horiz_panel_limit, 4),
        "tower_panels_per_tower": tower_panels,
        "tower_panel_span_m": round(tower_panel_end - tower_panel_start, 4),
        "tower_centers_xy": [[cx, cy] for cx, cy in TOWER_CENTERS],
        "inward_face_count": len(normal_failures),
    }
    return mesh, build_info


def verify_truss(obj: bpy.types.Object, build_info: dict[str, object]) -> dict[str, object]:
    mesh = obj.data
    mat_w = obj.matrix_world
    mesh.calc_loop_triangles()

    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []
    mid_ring_xs: list[float] = []
    mid_ring_ys: list[float] = []

    for vert in mesh.vertices:
        co = mat_w @ vert.co
        x, y, z = float(co.x), float(co.y), float(co.z)
        xs.append(x)
        ys.append(y)
        zs.append(z)
        # Vertices along the horizontal spans away from corners (|x|<30 or |y|<30)
        if z > 20.0 and (abs(x) < 30.0 or abs(y) < 30.0):
            mid_ring_xs.append(x)
            mid_ring_ys.append(y)

    # Check bottom chord underside z on each of the 4 horizontal spans away from corners
    bottom_chord_undersides: dict[str, float] = {}
    span_filters = {
        "north": lambda x, y, z: abs(x) < 30.0 and y > 30.0 and z > 20.0,
        "south": lambda x, y, z: abs(x) < 30.0 and y < -30.0 and z > 20.0,
        "east": lambda x, y, z: abs(y) < 30.0 and x > 30.0 and z > 20.0,
        "west": lambda x, y, z: abs(y) < 30.0 and x < -30.0 and z > 20.0,
    }
    for side_name, pred in span_filters.items():
        side_zs = [
            float((mat_w @ v.co).z)
            for v in mesh.vertices
            if pred(float((mat_w @ v.co).x), float((mat_w @ v.co).y), float((mat_w @ v.co).z))
        ]
        if not side_zs:
            raise RuntimeError(f"No horizontal chord vertices found on {side_name} span.")
        z_min = min(side_zs)
        if abs(z_min - 21.42) > 0.002:
            raise RuntimeError(
                f"Bottom chord underside on {side_name} is {z_min:.6f}, expected 21.42 +/- 0.002."
            )
        bottom_chord_undersides[side_name] = round(z_min, 6)

    tri_count = len(mesh.loop_triangles)
    if tri_count > MAX_TRIANGLES:
        raise RuntimeError(f"Triangle count {tri_count} exceeds target {MAX_TRIANGLES}.")

    if abs(min(zs) - STAGE_Z) > 1e-4 or abs(max(zs) - CORNER_BLOCK_Z_MAX) > 1e-4:
        raise RuntimeError(
            f"Z bounding box [{min(zs):.5f}, {max(zs):.5f}] does not match [{STAGE_Z}, {CORNER_BLOCK_Z_MAX}]."
        )

    uv_layer = mesh.uv_layers.active
    if uv_layer is None:
        raise RuntimeError("Truss mesh has no active UV layer.")

    uv_out_of_range = sum(
        1
        for d in uv_layer.data
        if d.uv.x < -1e-6 or d.uv.x > 1.0 + 1e-6 or d.uv.y < -1e-6 or d.uv.y > 1.0 + 1e-6
    )
    if uv_out_of_range > 0:
        raise RuntimeError(f"Found {uv_out_of_range} UV coordinates outside [0, 1].")

    smooth_polys = sum(1 for p in mesh.polygons if p.use_smooth)
    flat_polys = len(mesh.polygons) - smooth_polys

    return {
        "object": obj.name,
        "material": MATERIAL_NAME,
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles": tri_count,
        "smooth_polygons": smooth_polys,
        "flat_polygons": flat_polys,
        "bbox_total": {
            "x": [round(min(xs), 5), round(max(xs), 5)],
            "y": [round(min(ys), 5), round(max(ys), 5)],
            "z": [round(min(zs), 5), round(max(zs), 5)],
        },
        "bbox_horizontal_truss_xy": {
            "x": [round(min(mid_ring_xs), 5), round(max(mid_ring_xs), 5)],
            "y": [round(min(mid_ring_ys), 5), round(max(mid_ring_ys), 5)],
        },
        "bottom_chord_underside_z": bottom_chord_undersides,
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

    mat = create_material()
    mesh, build_info = build_truss_mesh()
    mesh.materials.append(mat)

    obj = bpy.data.objects.new(OBJECT_NAME, mesh)
    collection.objects.link(obj)
    obj.location = (0.0, 0.0, 0.0)
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = (1.0, 1.0, 1.0)

    bpy.context.view_layer.update()
    metrics = verify_truss(obj, build_info)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path))

    # Reopen saved .blend to confirm datablocks persisted cleanly.
    bpy.ops.wm.open_mainfile(filepath=str(output_path))
    if bpy.data.collections.get(COLLECTION_NAME) is None:
        raise RuntimeError(f"Reopened .blend is missing collection {COLLECTION_NAME}.")
    if bpy.data.objects.get(OBJECT_NAME) is None:
        raise RuntimeError(f"Reopened .blend is missing object {OBJECT_NAME}.")
    if bpy.data.materials.get(MATERIAL_NAME) is None:
        raise RuntimeError(f"Reopened .blend is missing material {MATERIAL_NAME}.")

    summary = {
        "output": str(output_path),
        "collection": COLLECTION_NAME,
        "materials": [m.name for m in bpy.data.materials],
        "metrics": metrics,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
