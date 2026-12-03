"""Generate the circular ring box truss and 4 radial support pillars in Blender for Kisarazu MegaStage.

Builds a single object `Truss` in collection `Truss` with constant opaque Principled BSDF
material `TrussAluminium`:
  - Horizontal circular ring box truss: centreline radius 23.5 m, centre height z = 21.8 m,
    0.76 m square outer section (chord centres at +-0.355 m radially and vertically,
    chord diameter 0.05 m with 8 sides -> inner face r = 23.12 m, outer face r = 23.88 m,
    bottom chord underside at z = 21.42 m, top chord upper face at z = 22.18 m).
    Divided into 148 equal panels (straight chord tubes between joints -> 148-gon),
    with 4 cross members per joint and alternating zig-zag diagonals on all 4 faces
    (diameter 0.025 m, 6 sides).
  - Four vertical support pillars centred at phi = 30, 120, 210, 300 deg on r = 23.5 m
    (phi measured from +Y North toward +X East), cross-section 0.76 m square aligned to
    radial and tangential axes, running from z = 1.80 m (stage floor top) to z = 22.18 m
    (20 vertical panels over z = 1.84..21.42 m).
  - Four radial-aligned base plates (1.0 x 1.0 x 0.04 m, z = 1.80..1.84 m, r = 23.0..24.0 m).
  - Four radial-aligned head junction blocks (0.84 x 0.84 m, z = 21.42..22.18 m) enclosing
    the pillar-to-ring junctions.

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

RING_RADIUS = 23.5
RING_Z = 21.8
RING_PANEL_COUNT = 148
# Align joint 0 with the first pillar (30 deg). Since 148 / 4 = 37,
# joints 0, 37, 74, 111 sit symmetrically at the centres of all 4 head blocks.
RING_START_ANGLE_DEG = 30.0

STAGE_Z = 1.8

CHORD_OFFSET = 0.355
CHORD_RADIUS = 0.025
CHORD_SIDES = 8

BRACE_RADIUS = 0.0125
BRACE_SIDES = 6

BASE_PLATE_HALF = 0.50
BASE_PLATE_THICKNESS = 0.04

HEAD_BLOCK_HALF = 0.42
HEAD_BLOCK_Z_MIN = RING_Z - CHORD_OFFSET - CHORD_RADIUS  # 21.42
HEAD_BLOCK_Z_MAX = RING_Z + CHORD_OFFSET + CHORD_RADIUS  # 22.18

PANEL_TARGET_LENGTH = 1.0
MAX_TRIANGLES = 60_000
MAX_HORIZONTAL_RADIUS = 24.01

# Cross-section offsets: (u, v) = (radial, z) for the ring; (radial, tangential) for pillars.
SECTION_OFFSETS: tuple[tuple[float, float], ...] = (
    (-CHORD_OFFSET, -CHORD_OFFSET),
    (+CHORD_OFFSET, -CHORD_OFFSET),
    (+CHORD_OFFSET, +CHORD_OFFSET),
    (-CHORD_OFFSET, +CHORD_OFFSET),
)

PILLAR_ANGLES_DEG: tuple[float, ...] = (30.0, 120.0, 210.0, 300.0)


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        script_args = argv[argv.index("--") + 1 :]
    else:
        script_args = []

    parser = argparse.ArgumentParser(
        description="Generate the circular ring box truss and 4 support pillars (.blend)."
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


def radial_tangent_axes(phi_rad: float) -> tuple[Vector, Vector]:
    """Return horizontal unit vectors (e_r, e_t) at azimuth phi_rad from +Y North toward +X East.

    Note that (e_t, e_r, e_z) is right-handed (e_t x e_r == +e_z) and
    (e_r, e_z, e_t) is right-handed (e_r x e_z == +e_t).
    """
    sin_p = math.sin(phi_rad)
    cos_p = math.cos(phi_rad)
    e_r = Vector((sin_p, cos_p, 0.0))
    e_t = Vector((cos_p, -sin_p, 0.0))
    return e_r, e_t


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


def add_ring_chord_tube(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    chord_radius_from_origin: float,
    chord_z: float,
    joint_angles_rad: list[float],
    tube_radius: float,
    sides: int,
    normal_failures: list[str],
) -> list[bmesh.types.BMVert]:
    """Add a closed polygonal smooth-shaded chord tube around the horizontal ring.

    Each cross-section ring lies in the radial-vertical plane (e_r, e_z) at each panel joint,
    connecting consecutive joints with straight segments and watertight mitered joints.
    """
    e_z = Vector((0.0, 0.0, 1.0))
    panel_count = len(joint_angles_rad)
    joint_centers: list[Vector] = []
    rings: list[list[bmesh.types.BMVert]] = []
    all_verts: list[bmesh.types.BMVert] = []

    for phi in joint_angles_rad:
        e_r, _ = radial_tangent_axes(phi)
        center_p = e_r * chord_radius_from_origin + e_z * chord_z
        joint_centers.append(center_p)

        ring: list[bmesh.types.BMVert] = []
        for k in range(sides):
            theta = 2.0 * math.pi * k / sides
            offset = (math.cos(theta) * e_r + math.sin(theta) * e_z) * tube_radius
            vert = bm.verts.new(center_p + offset)
            ring.append(vert)
            all_verts.append(vert)
        rings.append(ring)

    for i in range(panel_count):
        i_next = (i + 1) % panel_count
        ring0 = rings[i]
        ring1 = rings[i_next]
        p0 = joint_centers[i]
        p1 = joint_centers[i_next]
        seg_axis = (p1 - p0).normalized()
        v_lo = i / panel_count
        v_hi = (i + 1) / panel_count

        for k in range(sides):
            k_next = (k + 1) % sides
            v00 = ring0[k]
            v01 = ring0[k_next]
            v11 = ring1[k_next]
            v10 = ring1[k]

            face = bm.faces.new((v00, v01, v11, v10))
            face.smooth = True

            face.normal_update()
            center = face.calc_center_median()
            proj = p0 + seg_axis * (center - p0).dot(seg_axis)
            outward = center - proj
            if face.normal.dot(outward) <= 0.0:
                normal_failures.append(
                    f"ring chord face inward at {tuple(round(c, 4) for c in center)}"
                )

            u0 = k / sides
            u1 = (k + 1) / sides
            for loop, uv in zip(face.loops, ((u0, v_lo), (u1, v_lo), (u1, v_hi), (u0, v_hi))):
                loop[uv_layer].uv = uv

    return all_verts


def add_oriented_box(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    center: Vector,
    x_axis: Vector,
    y_axis: Vector,
    z_axis: Vector,
    hx: float,
    hy: float,
    hz: float,
    normal_failures: list[str],
) -> None:
    """Add a closed flat-shaded oriented box with right-handed basis (x_axis, y_axis, z_axis)."""
    if x_axis.cross(y_axis).dot(z_axis) <= 0.999:
        raise ValueError("Oriented box basis (x_axis, y_axis, z_axis) must be right-handed.")

    dx = x_axis * hx
    dy = y_axis * hy
    dz = z_axis * hz

    v000 = bm.verts.new(center - dx - dy - dz)
    v100 = bm.verts.new(center + dx - dy - dz)
    v110 = bm.verts.new(center + dx + dy - dz)
    v010 = bm.verts.new(center - dx + dy - dz)
    v001 = bm.verts.new(center - dx - dy + dz)
    v101 = bm.verts.new(center + dx - dy + dz)
    v111 = bm.verts.new(center + dx + dy + dz)
    v011 = bm.verts.new(center - dx + dy + dz)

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


def add_ring_truss(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    normal_failures: list[str],
) -> dict[str, list[bmesh.types.BMVert]]:
    """Build the 148-panel horizontal circular ring truss and return bottom chord BMVerts."""
    if RING_PANEL_COUNT % 2 != 0:
        raise ValueError("RING_PANEL_COUNT must be even so zig-zag diagonals close cleanly.")

    joint_angles_rad = [
        math.radians(RING_START_ANGLE_DEG) + 2.0 * math.pi * i / RING_PANEL_COUNT
        for i in range(RING_PANEL_COUNT)
    ]
    e_z = Vector((0.0, 0.0, 1.0))

    def ring_pt(joint_idx: int, corner_idx: int) -> Vector:
        dr, dz = SECTION_OFFSETS[corner_idx]
        e_r, _ = radial_tangent_axes(joint_angles_rad[joint_idx])
        return e_r * (RING_RADIUS + dr) + e_z * (RING_Z + dz)

    # 4 closed 148-gon chords
    bottom_chord_verts: dict[str, list[bmesh.types.BMVert]] = {}
    chord_labels = ("inner_bottom", "outer_bottom", "outer_top", "inner_top")
    for label, (dr, dz) in zip(chord_labels, SECTION_OFFSETS):
        verts = add_ring_chord_tube(
            bm,
            uv_layer,
            chord_radius_from_origin=RING_RADIUS + dr,
            chord_z=RING_Z + dz,
            joint_angles_rad=joint_angles_rad,
            tube_radius=CHORD_RADIUS,
            sides=CHORD_SIDES,
            normal_failures=normal_failures,
        )
        if label in ("inner_bottom", "outer_bottom"):
            bottom_chord_verts[label] = verts

    # 4 cross members at every joint around the ring
    for i in range(RING_PANEL_COUNT):
        for face_idx in range(4):
            p0 = ring_pt(i, face_idx)
            p1 = ring_pt(i, (face_idx + 1) % 4)
            add_tube(
                bm,
                uv_layer,
                p0,
                p1,
                BRACE_RADIUS,
                BRACE_SIDES,
                normal_failures,
            )

    # Alternating zig-zag diagonals on all 4 faces across all 148 panels
    for i in range(RING_PANEL_COUNT):
        i_next = (i + 1) % RING_PANEL_COUNT
        for face_idx in range(4):
            c_a = face_idx
            c_b = (face_idx + 1) % 4
            if i % 2 == 0:
                p0 = ring_pt(i, c_a)
                p1 = ring_pt(i_next, c_b)
            else:
                p0 = ring_pt(i, c_b)
                p1 = ring_pt(i_next, c_a)
            add_tube(
                bm,
                uv_layer,
                p0,
                p1,
                BRACE_RADIUS,
                BRACE_SIDES,
                normal_failures,
            )

    return bottom_chord_verts


def build_truss_mesh() -> tuple[bpy.types.Mesh, dict[str, object], dict[str, list[int]]]:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    normal_failures: list[str] = []

    bottom_chord_bmverts = add_ring_truss(bm, uv_layer, normal_failures)

    pillar_panel_start = STAGE_Z + BASE_PLATE_THICKNESS  # 1.84 m
    pillar_panel_end = HEAD_BLOCK_Z_MIN  # 21.42 m
    pillar_chord_start = STAGE_Z + 0.02  # embedded inside base plate (1.80..1.84)
    pillar_chord_end = HEAD_BLOCK_Z_MAX - 0.02  # embedded inside head block (21.42..22.18)

    e_z = Vector((0.0, 0.0, 1.0))
    pillar_panels: list[int] = []
    pillar_centers: list[dict[str, object]] = []

    for phi_deg in PILLAR_ANGLES_DEG:
        phi_rad = math.radians(phi_deg)
        e_r, e_t = radial_tangent_axes(phi_rad)
        cx = RING_RADIUS * e_r.x
        cy = RING_RADIUS * e_r.y
        pillar_centers.append(
            {
                "phi_deg": phi_deg,
                "x": round(cx, 6),
                "y": round(cy, 6),
            }
        )

        count = add_truss_run(
            bm,
            uv_layer,
            origin=Vector((cx, cy, 0.0)),
            axis=e_z,
            u_vec=e_r,
            v_vec=e_t,
            chord_start=pillar_chord_start,
            chord_end=pillar_chord_end,
            panel_start=pillar_panel_start,
            panel_end=pillar_panel_end,
            normal_failures=normal_failures,
            chord_length_segments=2,
        )
        pillar_panels.append(count)

        # Base plate: 1.0 x 1.0 x 0.04 m, z = 1.80..1.84, aligned to (e_t, e_r, e_z)
        add_oriented_box(
            bm,
            uv_layer,
            center=Vector((cx, cy, STAGE_Z + BASE_PLATE_THICKNESS * 0.5)),
            x_axis=e_t,
            y_axis=e_r,
            z_axis=e_z,
            hx=BASE_PLATE_HALF,
            hy=BASE_PLATE_HALF,
            hz=BASE_PLATE_THICKNESS * 0.5,
            normal_failures=normal_failures,
        )

        # Head junction block: 0.84 x 0.84 m, z = 21.42..22.18, aligned to (e_t, e_r, e_z)
        add_oriented_box(
            bm,
            uv_layer,
            center=Vector((cx, cy, (HEAD_BLOCK_Z_MIN + HEAD_BLOCK_Z_MAX) * 0.5)),
            x_axis=e_t,
            y_axis=e_r,
            z_axis=e_z,
            hx=HEAD_BLOCK_HALF,
            hy=HEAD_BLOCK_HALF,
            hz=(HEAD_BLOCK_Z_MAX - HEAD_BLOCK_Z_MIN) * 0.5,
            normal_failures=normal_failures,
        )

    if normal_failures:
        raise RuntimeError(
            f"Found {len(normal_failures)} inward-facing polygons; first: {normal_failures[0]}"
        )

    bm.verts.index_update()
    bottom_chord_indices = {
        label: [v.index for v in verts] for label, verts in bottom_chord_bmverts.items()
    }

    mesh = bpy.data.meshes.new(name=f"{OBJECT_NAME}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    mesh.uv_layers.active_index = 0
    if mesh.uv_layers:
        mesh.uv_layers[0].active = True
        mesh.uv_layers[0].active_render = True
    mesh.update()

    panel_arc_length = 2.0 * math.pi * RING_RADIUS / RING_PANEL_COUNT
    panel_chord_length = 2.0 * RING_RADIUS * math.sin(math.pi / RING_PANEL_COUNT)

    build_info: dict[str, object] = {
        "ring_panel_count": RING_PANEL_COUNT,
        "ring_start_angle_deg": RING_START_ANGLE_DEG,
        "ring_centerline_radius_m": RING_RADIUS,
        "ring_center_z_m": RING_Z,
        "ring_panel_arc_length_m": round(panel_arc_length, 6),
        "ring_panel_chord_length_m": round(panel_chord_length, 6),
        "pillar_panels_per_pillar": pillar_panels,
        "pillar_panel_span_m": round(pillar_panel_end - pillar_panel_start, 4),
        "pillar_centers": pillar_centers,
        "inward_face_count": len(normal_failures),
    }
    return mesh, build_info, bottom_chord_indices


def verify_truss(
    obj: bpy.types.Object,
    build_info: dict[str, object],
    bottom_chord_indices: dict[str, list[int]],
) -> dict[str, object]:
    mesh = obj.data
    mat_w = obj.matrix_world
    mesh.calc_loop_triangles()

    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []
    horiz_radii: list[float] = []

    for vert in mesh.vertices:
        co = mat_w @ vert.co
        x, y, z = float(co.x), float(co.y), float(co.z)
        xs.append(x)
        ys.append(y)
        zs.append(z)
        horiz_radii.append(math.hypot(x, y))

    max_horiz_r = max(horiz_radii)
    min_horiz_r = min(horiz_radii)
    if max_horiz_r > MAX_HORIZONTAL_RADIUS:
        raise RuntimeError(
            f"Max horizontal vertex radius {max_horiz_r:.6f} exceeds {MAX_HORIZONTAL_RADIUS}."
        )

    # Verify both ring bottom chords directly from their world-space vertices
    bottom_chord_stats: dict[str, dict[str, float]] = {}
    all_bottom_r: list[float] = []
    all_bottom_z_min: list[float] = []
    for label, indices in bottom_chord_indices.items():
        if not indices:
            raise RuntimeError(f"No vertices recorded for {label}.")
        chord_zs: list[float] = []
        chord_rs: list[float] = []
        for idx in indices:
            co = mat_w @ mesh.vertices[idx].co
            chord_zs.append(float(co.z))
            chord_rs.append(math.hypot(float(co.x), float(co.y)))

        z_min = min(chord_zs)
        if abs(z_min - 21.42) > 0.002:
            raise RuntimeError(
                f"Bottom chord underside on {label} is {z_min:.6f}, expected 21.42 +/- 0.002."
            )
        all_bottom_r.extend(chord_rs)
        all_bottom_z_min.append(z_min)
        bottom_chord_stats[label] = {
            "z_min": round(z_min, 6),
            "z_max": round(max(chord_zs), 6),
            "r_min": round(min(chord_rs), 6),
            "r_max": round(max(chord_rs), 6),
        }

    # Independent cross-check: ring bottom vertices away from the 4 pillars
    pillar_angles_rad = [math.radians(a) for a in PILLAR_ANGLES_DEG]
    away_from_pillars_zs: list[float] = []
    for vert in mesh.vertices:
        co = mat_w @ vert.co
        x, y, z = float(co.x), float(co.y), float(co.z)
        if z < 20.0:
            continue
        phi = math.atan2(x, y) % (2.0 * math.pi)
        min_ang_diff = min(
            abs((phi - pa + math.pi) % (2.0 * math.pi) - math.pi)
            for pa in pillar_angles_rad
        )
        if min_ang_diff > math.radians(3.0):
            away_from_pillars_zs.append(z)
    if not away_from_pillars_zs:
        raise RuntimeError("No ring vertices found away from the 4 pillars.")
    ring_away_z_min = min(away_from_pillars_zs)
    if abs(ring_away_z_min - 21.42) > 0.002:
        raise RuntimeError(
            f"Ring underside away from pillars is {ring_away_z_min:.6f}, expected 21.42 +/- 0.002."
        )

    tri_count = len(mesh.loop_triangles)
    if tri_count > MAX_TRIANGLES:
        raise RuntimeError(f"Triangle count {tri_count} exceeds target {MAX_TRIANGLES}.")

    if abs(min(zs) - STAGE_Z) > 1e-4 or abs(max(zs) - HEAD_BLOCK_Z_MAX) > 1e-4:
        raise RuntimeError(
            f"Z bounding box [{min(zs):.5f}, {max(zs):.5f}] does not match [{STAGE_Z}, {HEAD_BLOCK_Z_MAX}]."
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
        "horizontal_radius_all_vertices_m": {
            "min": round(min_horiz_r, 6),
            "max": round(max_horiz_r, 6),
        },
        "bottom_chord_underside_z": {
            "inner_bottom": bottom_chord_stats["inner_bottom"]["z_min"],
            "outer_bottom": bottom_chord_stats["outer_bottom"]["z_min"],
            "ring_away_from_pillars": round(ring_away_z_min, 6),
        },
        "bottom_chord_horizontal_radius_m": {
            "inner_bottom": [
                bottom_chord_stats["inner_bottom"]["r_min"],
                bottom_chord_stats["inner_bottom"]["r_max"],
            ],
            "outer_bottom": [
                bottom_chord_stats["outer_bottom"]["r_min"],
                bottom_chord_stats["outer_bottom"]["r_max"],
            ],
            "combined": [round(min(all_bottom_r), 6), round(max(all_bottom_r), 6)],
            "inferred_centerline_radius": round((min(all_bottom_r) + max(all_bottom_r)) * 0.5, 6),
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

    mat = create_material()
    mesh, build_info, bottom_chord_indices = build_truss_mesh()
    mesh.materials.append(mat)

    obj = bpy.data.objects.new(OBJECT_NAME, mesh)
    collection.objects.link(obj)
    obj.location = (0.0, 0.0, 0.0)
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = (1.0, 1.0, 1.0)

    bpy.context.view_layer.update()
    metrics = verify_truss(obj, build_info, bottom_chord_indices)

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
