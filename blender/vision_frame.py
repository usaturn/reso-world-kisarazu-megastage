"""Generate the circular curved 4-screen vision ring and frame in Blender for Kisarazu MegaStage.

Builds two objects in collection `VisionFrame`, both with origin at world (0, 0, 0),
zero rotation, unit scale, and vertices authored directly in world coordinates
(Blender +Y = North, +X = East, +Z = Up; azimuth phi measured from +Y toward +X):

  - `VisionFrame` (material `VisionFrame`: base color (0.06, 0.06, 0.07), metallic 0.5,
    roughness 0.45): 360-degree continuous ring spanning r = 28.70..29.50 m and
    z = 27.00..53.20 m, with inner (r = 28.70 m) and outer (r = 29.50 m) cylindrical
    bezels, 4 vertical seam bands centered at phi = 45/135/225/315 deg, 0.10 m deep
    recess reveal walls around all 8 openings, and flat top/bottom annular caps.
    Smooth shading on cylindrical surfaces with sharp crease edges into flat caps/reveals.
  - `VisionScreen` (material `VisionScreen`: constant placeholder Principled BSDF
    (0.5, 0.5, 0.5), metallic 0.0, roughness 0.5, replaced with `vision-material` when
    building the fragment): 8 smooth-shaded curved cylindrical bands (4 inner at r = 28.80 m,
    4 outer at r = 29.40 m), centered at phi = 0/90/180/270 deg, arc width 44.80 m each,
    height z = 27.50..52.70 m (25.20 m), 90 azimuthal segments per band, with UVs oriented
    so images read left-to-right from both inside and outside.

Usage via ResoLoop CLI:
    resoloop blender run blender/vision_frame.py \\
        --arg=--output --arg=blender/local/vision_frame.blend \\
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


COLLECTION_NAME = "VisionFrame"
FRAME_OBJECT_NAME = "VisionFrame"
SCREEN_OBJECT_NAME = "VisionScreen"

MAT_FRAME_NAME = "VisionFrame"
MAT_SCREEN_NAME = "VisionScreen"

MAT_FRAME_SPEC: tuple[str, tuple[float, float, float, float], float, float] = (
    MAT_FRAME_NAME,
    (0.06, 0.06, 0.07, 1.0),
    0.5,
    0.45,
)
MAT_SCREEN_SPEC: tuple[str, tuple[float, float, float, float], float, float] = (
    MAT_SCREEN_NAME,
    (0.5, 0.5, 0.5, 1.0),
    0.0,
    0.5,
)

# Dimensions (meters)
R_FRAME_IN = 28.70
R_SCREEN_IN = 28.80
R_SCREEN_OUT = 29.40
R_FRAME_OUT = 29.50

Z_FRAME_MIN = 27.00
Z_SCREEN_MIN = 27.50
Z_SCREEN_MAX = 52.70
Z_FRAME_MAX = 53.20

SCREEN_ARC_M = 44.80
SCREEN_HEIGHT_M = Z_SCREEN_MAX - Z_SCREEN_MIN  # 25.20 m

THETA_IN = SCREEN_ARC_M / R_SCREEN_IN  # rad (~89.1268 deg)
THETA_OUT = SCREEN_ARC_M / R_SCREEN_OUT  # rad (~87.3079 deg)

SCREEN_SEGMENTS = 90
SEAM_SEGMENTS = 4  # 4 segments per seam on both inner and outer rings (<= 0.68 deg each)

CARDINALS: tuple[tuple[str, float], ...] = (
    ("north", 0.0),
    ("east", 90.0),
    ("south", 180.0),
    ("west", 270.0),
)


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        script_args = argv[argv.index("--") + 1 :]
    else:
        script_args = []

    parser = argparse.ArgumentParser(
        description="Generate the circular curved 4-screen vision ring and frame (.blend)."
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


def cyl_point(radius: float, phi_rad: float, z: float) -> Vector:
    """Point at cylindrical (radius, azimuth phi from +Y toward +X, z)."""
    return Vector((radius * math.sin(phi_rad), radius * math.cos(phi_rad), z))


def radial_out(phi_rad: float) -> Vector:
    return Vector((math.sin(phi_rad), math.cos(phi_rad), 0.0))


def tangent_pos_phi(phi_rad: float) -> Vector:
    """Unit tangent in increasing-phi direction."""
    return Vector((math.cos(phi_rad), -math.sin(phi_rad), 0.0))


def unwrap_azimuth_deg(x: float, y: float, ref_center_deg: float) -> float:
    raw = math.degrees(math.atan2(x, y))
    delta = (raw - ref_center_deg + 180.0) % 360.0 - 180.0
    return ref_center_deg + delta


def add_checked_quad(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    verts: tuple[bmesh.types.BMVert, bmesh.types.BMVert, bmesh.types.BMVert, bmesh.types.BMVert],
    uvs: tuple[tuple[float, float], tuple[float, float], tuple[float, float], tuple[float, float]],
    expected_normal: Vector,
    smooth: bool,
    label: str,
    normal_failures: list[str],
) -> bmesh.types.BMFace:
    face = bm.faces.new(verts)
    face.material_index = 0
    face.smooth = smooth
    face.normal_update()

    dot_val = float(face.normal.dot(expected_normal.normalized()))
    if dot_val < 0.995:
        normal_failures.append(
            f"{label}: expected {tuple(round(x, 4) for x in expected_normal.normalized())}, "
            f"got {tuple(round(x, 4) for x in face.normal)} (dot={dot_val:.5f})"
        )

    for loop, uv in zip(face.loops, uvs):
        loop[uv_layer].uv = uv
    return face


def build_ring_schedule(theta_open: float) -> tuple[list[float], list[str]]:
    """Build 360-degree monotonic azimuth schedule starting at phi = 0 (North).

    Layout around [0, 2*pi):
      For each cardinal quadrant q in 0..3 (center = q * pi/2):
        - Right half of opening q: [q*pi/2, q*pi/2 + theta_open/2] in SCREEN_SEGMENTS // 2 steps
        - Full seam q: [q*pi/2 + theta_open/2, (q+1)*pi/2 - theta_open/2] in SEAM_SEGMENTS steps
        - Left half of opening (q+1)%4: [(q+1)*pi/2 - theta_open/2, (q+1)*pi/2] in SCREEN_SEGMENTS // 2 steps

    Returns:
      phis: N unique azimuths in [0, 2*pi) (N = 4 * (SCREEN_SEGMENTS + SEAM_SEGMENTS))
      kinds: N segment kinds ("open" or "seam") for segment i between phis[i] and phis[(i+1)%N]
    """
    half_seg = SCREEN_SEGMENTS // 2
    assert SCREEN_SEGMENTS % 2 == 0

    phis: list[float] = []
    kinds: list[str] = []

    for q in range(4):
        phi_c = q * (math.pi / 2.0)
        phi_next_c = (q + 1) * (math.pi / 2.0)
        phi_open_end = phi_c + 0.5 * theta_open
        phi_next_open_start = phi_next_c - 0.5 * theta_open

        # Right half of quadrant q opening
        for i in range(half_seg):
            t = i / half_seg
            phis.append(phi_c + (phi_open_end - phi_c) * t)
            kinds.append("open")

        # Seam between quadrant q and q+1
        for i in range(SEAM_SEGMENTS):
            t = i / SEAM_SEGMENTS
            phis.append(phi_open_end + (phi_next_open_start - phi_open_end) * t)
            kinds.append("seam")

        # Left half of quadrant (q+1) opening
        for i in range(half_seg):
            t = i / half_seg
            phis.append(phi_next_open_start + (phi_next_c - phi_next_open_start) * t)
            kinds.append("open")

    return phis, kinds


def build_vision_screen_mesh() -> tuple[bpy.types.Mesh, dict[str, object]]:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    normal_failures: list[str] = []

    side_configs = (
        ("inner", R_SCREEN_IN, THETA_IN, True),
        ("outer", R_SCREEN_OUT, THETA_OUT, False),
    )

    for side_name, radius, theta, is_inner in side_configs:
        for dir_name, phi_c_deg in CARDINALS:
            phi_c = math.radians(phi_c_deg)
            phi_start = phi_c - 0.5 * theta
            phi_end = phi_c + 0.5 * theta

            bottom_verts: list[bmesh.types.BMVert] = []
            top_verts: list[bmesh.types.BMVert] = []
            u_vals: list[float] = []
            phis: list[float] = []

            for i in range(SCREEN_SEGMENTS + 1):
                t = i / SCREEN_SEGMENTS
                phi = phi_start + theta * t
                phis.append(phi)
                bottom_verts.append(bm.verts.new(cyl_point(radius, phi, Z_SCREEN_MIN)))
                top_verts.append(bm.verts.new(cyl_point(radius, phi, Z_SCREEN_MAX)))
                # Inner: u increases with phi (0 at phi_start, 1 at phi_end)
                # Outer: u decreases with phi (1 at phi_start, 0 at phi_end)
                u_vals.append(t if is_inner else (1.0 - t))

            for i in range(SCREEN_SEGMENTS):
                b0 = bottom_verts[i]
                b1 = bottom_verts[i + 1]
                t1 = top_verts[i + 1]
                t0 = top_verts[i]
                u0 = u_vals[i]
                u1 = u_vals[i + 1]
                phi_mid = 0.5 * (phis[i] + phis[i + 1])

                if is_inner:
                    # (b0, b1, t1, t0) yields inward normal (-sin phi, -cos phi, 0)
                    verts = (b0, b1, t1, t0)
                    uvs = ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))
                    expected_n = -radial_out(phi_mid)
                else:
                    # (b1, b0, t0, t1) yields outward normal (+sin phi, +cos phi, 0)
                    verts = (b1, b0, t0, t1)
                    uvs = ((u1, 0.0), (u0, 0.0), (u0, 1.0), (u1, 1.0))
                    expected_n = radial_out(phi_mid)

                add_checked_quad(
                    bm,
                    uv_layer,
                    verts,
                    uvs,
                    expected_n,
                    smooth=True,
                    label=f"screen_{side_name}_{dir_name}_{i}",
                    normal_failures=normal_failures,
                )

    if normal_failures:
        raise RuntimeError(
            f"VisionScreen construction found {len(normal_failures)} misoriented faces; "
            f"first: {normal_failures[0]}"
        )

    mesh = bpy.data.meshes.new(name=f"{SCREEN_OBJECT_NAME}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    mesh.uv_layers.active_index = 0
    if mesh.uv_layers:
        mesh.uv_layers[0].active = True
        mesh.uv_layers[0].active_render = True
    mesh.update()
    return mesh, {"construction_normal_failures": len(normal_failures)}


def build_vision_frame_mesh() -> tuple[bpy.types.Mesh, dict[str, object]]:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    normal_failures: list[str] = []

    in_phis, in_kinds = build_ring_schedule(THETA_IN)
    out_phis, out_kinds = build_ring_schedule(THETA_OUT)
    n_seg = len(in_phis)
    assert n_seg == len(out_phis)

    z_span = Z_FRAME_MAX - Z_FRAME_MIN
    v_z_bot_open = (Z_SCREEN_MIN - Z_FRAME_MIN) / z_span
    v_z_top_open = (Z_SCREEN_MAX - Z_FRAME_MIN) / z_span

    # Create ring vertex loops for inner bezel (r = 28.70) and outer bezel (r = 29.50)
    # Four Z levels: z_min (27.00), z_smin (27.50), z_smax (52.70), z_max (53.20)
    in_z0 = [bm.verts.new(cyl_point(R_FRAME_IN, p, Z_FRAME_MIN)) for p in in_phis]
    in_z1 = [bm.verts.new(cyl_point(R_FRAME_IN, p, Z_SCREEN_MIN)) for p in in_phis]
    in_z2 = [bm.verts.new(cyl_point(R_FRAME_IN, p, Z_SCREEN_MAX)) for p in in_phis]
    in_z3 = [bm.verts.new(cyl_point(R_FRAME_IN, p, Z_FRAME_MAX)) for p in in_phis]

    out_z0 = [bm.verts.new(cyl_point(R_FRAME_OUT, p, Z_FRAME_MIN)) for p in out_phis]
    out_z1 = [bm.verts.new(cyl_point(R_FRAME_OUT, p, Z_SCREEN_MIN)) for p in out_phis]
    out_z2 = [bm.verts.new(cyl_point(R_FRAME_OUT, p, Z_SCREEN_MAX)) for p in out_phis]
    out_z3 = [bm.verts.new(cyl_point(R_FRAME_OUT, p, Z_FRAME_MAX)) for p in out_phis]

    # Create screen-plane opening perimeter vertices (r = 28.80 inner, r = 29.40 outer)
    # Only where needed along openings (at z_smin and z_smax)
    in_rec_z1: dict[int, bmesh.types.BMVert] = {}
    in_rec_z2: dict[int, bmesh.types.BMVert] = {}
    out_rec_z1: dict[int, bmesh.types.BMVert] = {}
    out_rec_z2: dict[int, bmesh.types.BMVert] = {}

    for i in range(n_seg):
        i_prev = (i - 1) % n_seg
        if in_kinds[i] == "open" or in_kinds[i_prev] == "open":
            in_rec_z1[i] = bm.verts.new(cyl_point(R_SCREEN_IN, in_phis[i], Z_SCREEN_MIN))
            in_rec_z2[i] = bm.verts.new(cyl_point(R_SCREEN_IN, in_phis[i], Z_SCREEN_MAX))
        if out_kinds[i] == "open" or out_kinds[i_prev] == "open":
            out_rec_z1[i] = bm.verts.new(cyl_point(R_SCREEN_OUT, out_phis[i], Z_SCREEN_MIN))
            out_rec_z2[i] = bm.verts.new(cyl_point(R_SCREEN_OUT, out_phis[i], Z_SCREEN_MAX))

    up = Vector((0.0, 0.0, 1.0))
    down = Vector((0.0, 0.0, -1.0))

    def seg_mid_phi(phis: list[float], i: int) -> tuple[float, float, float]:
        p0 = phis[i]
        p1 = phis[(i + 1) % n_seg]
        if p1 < p0:
            p1 += 2.0 * math.pi
        return p0, p1, 0.5 * (p0 + p1)

    # 1. Inner bezel cylinder (r = 28.70, inward normal, smooth)
    for i in range(n_seg):
        j = (i + 1) % n_seg
        p0, p1, p_mid = seg_mid_phi(in_phis, i)
        u0 = p0 / (2.0 * math.pi)
        u1 = p1 / (2.0 * math.pi)
        n_in = -radial_out(p_mid)

        # Bottom band (27.00..27.50)
        add_checked_quad(
            bm,
            uv_layer,
            (in_z0[i], in_z0[j], in_z1[j], in_z1[i]),
            ((u0, 0.0), (u1, 0.0), (u1, v_z_bot_open), (u0, v_z_bot_open)),
            n_in,
            smooth=True,
            label=f"inner_bot_{i}",
            normal_failures=normal_failures,
        )
        # Top band (52.70..53.20)
        add_checked_quad(
            bm,
            uv_layer,
            (in_z2[i], in_z2[j], in_z3[j], in_z3[i]),
            ((u0, v_z_top_open), (u1, v_z_top_open), (u1, 1.0), (u0, 1.0)),
            n_in,
            smooth=True,
            label=f"inner_top_{i}",
            normal_failures=normal_failures,
        )
        # Vertical seam band (27.50..52.70) only in seam segments
        if in_kinds[i] == "seam":
            add_checked_quad(
                bm,
                uv_layer,
                (in_z1[i], in_z1[j], in_z2[j], in_z2[i]),
                ((u0, v_z_bot_open), (u1, v_z_bot_open), (u1, v_z_top_open), (u0, v_z_top_open)),
                n_in,
                smooth=True,
                label=f"inner_seam_{i}",
                normal_failures=normal_failures,
            )

    # 2. Outer bezel cylinder (r = 29.50, outward normal, smooth)
    for i in range(n_seg):
        j = (i + 1) % n_seg
        p0, p1, p_mid = seg_mid_phi(out_phis, i)
        u0 = p0 / (2.0 * math.pi)
        u1 = p1 / (2.0 * math.pi)
        n_out = radial_out(p_mid)

        # Bottom band (27.00..27.50)
        add_checked_quad(
            bm,
            uv_layer,
            (out_z0[j], out_z0[i], out_z1[i], out_z1[j]),
            ((u1, 0.0), (u0, 0.0), (u0, v_z_bot_open), (u1, v_z_bot_open)),
            n_out,
            smooth=True,
            label=f"outer_bot_{i}",
            normal_failures=normal_failures,
        )
        # Top band (52.70..53.20)
        add_checked_quad(
            bm,
            uv_layer,
            (out_z2[j], out_z2[i], out_z3[i], out_z3[j]),
            ((u1, v_z_top_open), (u0, v_z_top_open), (u0, 1.0), (u1, 1.0)),
            n_out,
            smooth=True,
            label=f"outer_top_{i}",
            normal_failures=normal_failures,
        )
        # Vertical seam band (27.50..52.70) only in seam segments
        if out_kinds[i] == "seam":
            add_checked_quad(
                bm,
                uv_layer,
                (out_z1[j], out_z1[i], out_z2[i], out_z2[j]),
                ((u1, v_z_bot_open), (u0, v_z_bot_open), (u0, v_z_top_open), (u1, v_z_top_open)),
                n_out,
                smooth=True,
                label=f"outer_seam_{i}",
                normal_failures=normal_failures,
            )

    # 3. Top cap (z = 53.20, normal +Z, flat) and Bottom cap (z = 27.00, normal -Z, flat)
    for i in range(n_seg):
        j = (i + 1) % n_seg
        p0_in, p1_in, _ = seg_mid_phi(in_phis, i)
        p0_out, p1_out, _ = seg_mid_phi(out_phis, i)
        u0_in, u1_in = p0_in / (2.0 * math.pi), p1_in / (2.0 * math.pi)
        u0_out, u1_out = p0_out / (2.0 * math.pi), p1_out / (2.0 * math.pi)

        # Top cap: (in_i, in_j, out_j, out_i) -> normal +Z
        add_checked_quad(
            bm,
            uv_layer,
            (in_z3[i], in_z3[j], out_z3[j], out_z3[i]),
            ((u0_in, 0.0), (u1_in, 0.0), (u1_out, 1.0), (u0_out, 1.0)),
            up,
            smooth=False,
            label=f"top_cap_{i}",
            normal_failures=normal_failures,
        )
        # Bottom cap: (in_i, out_i, out_j, in_j) -> normal -Z
        add_checked_quad(
            bm,
            uv_layer,
            (in_z0[i], out_z0[i], out_z0[j], in_z0[j]),
            ((u0_in, 0.0), (u0_out, 1.0), (u1_out, 1.0), (u1_in, 0.0)),
            down,
            smooth=False,
            label=f"bottom_cap_{i}",
            normal_failures=normal_failures,
        )

    # 4. Inner opening reveal walls (r = 28.70..28.80, flat, normals into opening)
    for i in range(n_seg):
        j = (i + 1) % n_seg
        i_prev = (i - 1) % n_seg
        p0, p1, _ = seg_mid_phi(in_phis, i)
        u0, u1 = p0 / (2.0 * math.pi), p1 / (2.0 * math.pi)

        if in_kinds[i] == "open":
            # Bottom reveal (z = 27.50, normal +Z): (in_i, in_j, rec_j, rec_i)
            add_checked_quad(
                bm,
                uv_layer,
                (in_z1[i], in_z1[j], in_rec_z1[j], in_rec_z1[i]),
                ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)),
                up,
                smooth=False,
                label=f"inner_reveal_bot_{i}",
                normal_failures=normal_failures,
            )
            # Top reveal (z = 52.70, normal -Z): (in_i, rec_i, rec_j, in_j)
            add_checked_quad(
                bm,
                uv_layer,
                (in_z2[i], in_rec_z2[i], in_rec_z2[j], in_z2[j]),
                ((u0, 0.0), (u0, 1.0), (u1, 1.0), (u1, 0.0)),
                down,
                smooth=False,
                label=f"inner_reveal_top_{i}",
                normal_failures=normal_failures,
            )

        # Left edge of an inner opening: seam -> open transition at index i (normal +phi)
        if in_kinds[i_prev] == "seam" and in_kinds[i] == "open":
            n_pos = tangent_pos_phi(in_phis[i])
            add_checked_quad(
                bm,
                uv_layer,
                (in_z1[i], in_rec_z1[i], in_rec_z2[i], in_z2[i]),
                ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)),
                n_pos,
                smooth=False,
                label=f"inner_reveal_left_{i}",
                normal_failures=normal_failures,
            )
        # Right edge of an inner opening: open -> seam transition at index i (normal -phi)
        if in_kinds[i_prev] == "open" and in_kinds[i] == "seam":
            n_neg = -tangent_pos_phi(in_phis[i])
            add_checked_quad(
                bm,
                uv_layer,
                (in_z1[i], in_z2[i], in_rec_z2[i], in_rec_z1[i]),
                ((0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)),
                n_neg,
                smooth=False,
                label=f"inner_reveal_right_{i}",
                normal_failures=normal_failures,
            )

    # 5. Outer opening reveal walls (r = 29.40..29.50, flat, normals into opening)
    for i in range(n_seg):
        j = (i + 1) % n_seg
        i_prev = (i - 1) % n_seg
        p0, p1, _ = seg_mid_phi(out_phis, i)
        u0, u1 = p0 / (2.0 * math.pi), p1 / (2.0 * math.pi)

        if out_kinds[i] == "open":
            # Bottom reveal (z = 27.50, normal +Z): (rec_i, rec_j, out_j, out_i)
            add_checked_quad(
                bm,
                uv_layer,
                (out_rec_z1[i], out_rec_z1[j], out_z1[j], out_z1[i]),
                ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)),
                up,
                smooth=False,
                label=f"outer_reveal_bot_{i}",
                normal_failures=normal_failures,
            )
            # Top reveal (z = 52.70, normal -Z): (rec_i, out_i, out_j, rec_j)
            add_checked_quad(
                bm,
                uv_layer,
                (out_rec_z2[i], out_z2[i], out_z2[j], out_rec_z2[j]),
                ((u0, 0.0), (u0, 1.0), (u1, 1.0), (u1, 0.0)),
                down,
                smooth=False,
                label=f"outer_reveal_top_{i}",
                normal_failures=normal_failures,
            )

        # Left edge of an outer opening (in increasing-phi sense): seam -> open at index i (normal +phi)
        if out_kinds[i_prev] == "seam" and out_kinds[i] == "open":
            n_pos = tangent_pos_phi(out_phis[i])
            add_checked_quad(
                bm,
                uv_layer,
                (out_rec_z1[i], out_z1[i], out_z2[i], out_rec_z2[i]),
                ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)),
                n_pos,
                smooth=False,
                label=f"outer_reveal_left_{i}",
                normal_failures=normal_failures,
            )
        # Right edge of an outer opening (in increasing-phi sense): open -> seam at index i (normal -phi)
        if out_kinds[i_prev] == "open" and out_kinds[i] == "seam":
            n_neg = -tangent_pos_phi(out_phis[i])
            add_checked_quad(
                bm,
                uv_layer,
                (out_rec_z1[i], out_rec_z2[i], out_z2[i], out_z1[i]),
                ((0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)),
                n_neg,
                smooth=False,
                label=f"outer_reveal_right_{i}",
                normal_failures=normal_failures,
            )

    if normal_failures:
        raise RuntimeError(
            f"VisionFrame construction found {len(normal_failures)} misoriented faces; "
            f"first: {normal_failures[0]}"
        )

    # Mark edges separating smooth cylindrical faces from flat caps/reveals as sharp
    # so corner normals on the cylindrical bezels stay strictly horizontal without gradient bleeding.
    sharp_edge_count = 0
    for edge in bm.edges:
        if len(edge.link_faces) == 2:
            f0, f1 = edge.link_faces
            if f0.smooth != f1.smooth or (not f0.smooth and not f1.smooth):
                edge.smooth = False
                sharp_edge_count += 1
            else:
                edge.smooth = True

    mesh = bpy.data.meshes.new(name=f"{FRAME_OBJECT_NAME}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    mesh.uv_layers.active_index = 0
    if mesh.uv_layers:
        mesh.uv_layers[0].active = True
        mesh.uv_layers[0].active_render = True
    mesh.update()
    return mesh, {
        "construction_normal_failures": len(normal_failures),
        "ring_segments": n_seg,
        "sharp_edges": sharp_edge_count,
    }


def verify_vision_screen(
    obj: bpy.types.Object, build_info: dict[str, object]
) -> dict[str, object]:
    mesh = obj.data
    mat_w = obj.matrix_world
    mesh.calc_loop_triangles()

    uv_layer = mesh.uv_layers.active
    if uv_layer is None:
        raise RuntimeError("VisionScreen mesh has no active UV layer.")

    inner_radii: list[float] = []
    outer_radii: list[float] = []
    all_zs: list[float] = []

    for v in mesh.vertices:
        co = mat_w @ v.co
        r = math.hypot(float(co.x), float(co.y))
        all_zs.append(float(co.z))
        if r < 0.5 * (R_SCREEN_IN + R_SCREEN_OUT):
            inner_radii.append(r)
        else:
            outer_radii.append(r)

    if not inner_radii or not outer_radii:
        raise RuntimeError("VisionScreen is missing inner or outer vertices.")

    if abs(min(inner_radii) - R_SCREEN_IN) > 1e-4 or abs(max(inner_radii) - R_SCREEN_IN) > 1e-4:
        raise RuntimeError(
            f"VisionScreen inner radius out of tolerance: "
            f"[{min(inner_radii):.6f}, {max(inner_radii):.6f}], expected {R_SCREEN_IN}"
        )
    if abs(min(outer_radii) - R_SCREEN_OUT) > 1e-4 or abs(max(outer_radii) - R_SCREEN_OUT) > 1e-4:
        raise RuntimeError(
            f"VisionScreen outer radius out of tolerance: "
            f"[{min(outer_radii):.6f}, {max(outer_radii):.6f}], expected {R_SCREEN_OUT}"
        )
    if abs(min(all_zs) - Z_SCREEN_MIN) > 1e-4 or abs(max(all_zs) - Z_SCREEN_MAX) > 1e-4:
        raise RuntimeError(
            f"VisionScreen z range mismatch: [{min(all_zs):.6f}, {max(all_zs):.6f}], "
            f"expected [{Z_SCREEN_MIN}, {Z_SCREEN_MAX}]"
        )

    # Group polygons into the 8 faces: (side, direction)
    panels: dict[tuple[str, str], list[bpy.types.MeshPolygon]] = {}
    for poly in mesh.polygons:
        c = mat_w @ poly.center
        r_c = math.hypot(float(c.x), float(c.y))
        side = "inner" if r_c < 0.5 * (R_SCREEN_IN + R_SCREEN_OUT) else "outer"
        best_dir = min(
            CARDINALS,
            key=lambda item: abs(unwrap_azimuth_deg(float(c.x), float(c.y), item[1]) - item[1]),
        )[0]
        panels.setdefault((side, best_dir), []).append(poly)

    if len(panels) != 8:
        raise RuntimeError(f"Expected 8 VisionScreen panels, found {len(panels)}.")

    cardinal_deg_map = dict(CARDINALS)
    panel_reports: list[dict[str, object]] = []
    uv_out_of_range = 0

    for side in ("inner", "outer"):
        is_inner = side == "inner"
        expected_theta_deg = math.degrees(THETA_IN if is_inner else THETA_OUT)
        for dir_name, phi_c_deg in CARDINALS:
            polys = panels.get((side, dir_name), [])
            if len(polys) != SCREEN_SEGMENTS:
                raise RuntimeError(
                    f"VisionScreen {side}/{dir_name} has {len(polys)} polygons, "
                    f"expected {SCREEN_SEGMENTS}."
                )

            az_min = float("inf")
            az_max = float("-inf")
            u_min = float("inf")
            u_max = float("-inf")
            v_min = float("inf")
            v_max = float("-inf")
            normal_dot_min = float("inf")
            chord_sum = 0.0

            # Collect bottom edge endpoints per quad to sum chord lengths accurately,
            # and track (azimuth, u) at every loop to verify left/right u orientation.
            az_u_pairs: list[tuple[float, float]] = []

            for poly in polys:
                c = mat_w @ poly.center
                r_xy = math.hypot(float(c.x), float(c.y))
                target_n = (
                    Vector((-float(c.x) / r_xy, -float(c.y) / r_xy, 0.0))
                    if is_inner
                    else Vector((float(c.x) / r_xy, float(c.y) / r_xy, 0.0))
                )
                dot_val = float(poly.normal.dot(target_n))
                normal_dot_min = min(normal_dot_min, dot_val)
                if dot_val < 0.999:
                    raise RuntimeError(
                        f"VisionScreen {side}/{dir_name} bad polygon normal dot={dot_val:.6f}"
                    )
                if not poly.use_smooth:
                    raise RuntimeError(f"VisionScreen {side}/{dir_name} has non-smooth polygon.")

                bottom_pts: list[Vector] = []
                for li in poly.loop_indices:
                    v_co = mat_w @ mesh.vertices[mesh.loops[li].vertex_index].co
                    az = unwrap_azimuth_deg(float(v_co.x), float(v_co.y), phi_c_deg)
                    uv = uv_layer.data[li].uv
                    u = float(uv.x)
                    v = float(uv.y)
                    az_min = min(az_min, az)
                    az_max = max(az_max, az)
                    u_min = min(u_min, u)
                    u_max = max(u_max, u)
                    v_min = min(v_min, v)
                    v_max = max(v_max, v)
                    if u < -1e-6 or u > 1.0 + 1e-6 or v < -1e-6 or v > 1.0 + 1e-6:
                        uv_out_of_range += 1
                    az_u_pairs.append((az, u))
                    if abs(float(v_co.z) - Z_SCREEN_MIN) < 1e-3:
                        bottom_pts.append(v_co)

                if len(bottom_pts) != 2:
                    raise RuntimeError(
                        f"VisionScreen {side}/{dir_name} quad does not have 2 bottom verts."
                    )
                chord_sum += float((bottom_pts[1] - bottom_pts[0]).length)

            if abs(chord_sum - SCREEN_ARC_M) > 0.01:
                raise RuntimeError(
                    f"VisionScreen {side}/{dir_name} chord sum {chord_sum:.5f} m differs "
                    f"from {SCREEN_ARC_M} m by > 0.01 m."
                )

            expected_az_min = phi_c_deg - 0.5 * expected_theta_deg
            expected_az_max = phi_c_deg + 0.5 * expected_theta_deg
            if abs(az_min - expected_az_min) > 1e-3 or abs(az_max - expected_az_max) > 1e-3:
                raise RuntimeError(
                    f"VisionScreen {side}/{dir_name} azimuth [{az_min:.4f}, {az_max:.4f}] "
                    f"differs from expected [{expected_az_min:.4f}, {expected_az_max:.4f}]."
                )

            if (
                abs(u_min - 0.0) > 1e-6
                or abs(u_max - 1.0) > 1e-6
                or abs(v_min - 0.0) > 1e-6
                or abs(v_max - 1.0) > 1e-6
            ):
                raise RuntimeError(
                    f"VisionScreen {side}/{dir_name} UV span mismatch: "
                    f"u=[{u_min}, {u_max}], v=[{v_min}, {v_max}]"
                )

            u_at_min_az_vals = [u for az, u in az_u_pairs if abs(az - az_min) < 1e-4]
            u_at_max_az_vals = [u for az, u in az_u_pairs if abs(az - az_max) < 1e-4]
            u_at_min_az = sum(u_at_min_az_vals) / len(u_at_min_az_vals)
            u_at_max_az = sum(u_at_max_az_vals) / len(u_at_max_az_vals)

            expected_u_min_az = 0.0 if is_inner else 1.0
            expected_u_max_az = 1.0 if is_inner else 0.0
            if (
                abs(u_at_min_az - expected_u_min_az) > 1e-6
                or abs(u_at_max_az - expected_u_max_az) > 1e-6
            ):
                raise RuntimeError(
                    f"VisionScreen {side}/{dir_name} UV orientation mismatch: "
                    f"u(min_phi)={u_at_min_az:.6f}, u(max_phi)={u_at_max_az:.6f}"
                )

            panel_reports.append(
                {
                    "panel": f"{side}_{dir_name}",
                    "azimuth_deg_range": [round(az_min, 4), round(az_max, 4)],
                    "chord_length_sum_m": round(chord_sum, 5),
                    "u_range": [round(u_min, 6), round(u_max, 6)],
                    "v_range": [round(v_min, 6), round(v_max, 6)],
                    "u_at_min_phi": round(u_at_min_az, 6),
                    "u_at_max_phi": round(u_at_max_az, 6),
                    "normal_dot_min": round(normal_dot_min, 6),
                }
            )

    if uv_out_of_range > 0:
        raise RuntimeError(f"VisionScreen has {uv_out_of_range} UVs outside [0, 1].")

    del cardinal_deg_map
    return {
        "object": obj.name,
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles": len(mesh.loop_triangles),
        "inner_radius_range": [round(min(inner_radii), 6), round(max(inner_radii), 6)],
        "outer_radius_range": [round(min(outer_radii), 6), round(max(outer_radii), 6)],
        "z_range": [round(min(all_zs), 5), round(max(all_zs), 5)],
        "uv_out_of_range": uv_out_of_range,
        "panels": panel_reports,
        **build_info,
    }


def verify_vision_frame(
    obj: bpy.types.Object, build_info: dict[str, object]
) -> dict[str, object]:
    mesh = obj.data
    mat_w = obj.matrix_world
    mesh.calc_loop_triangles()

    radii: list[float] = []
    zs: list[float] = []
    opening_obstruction_verts = 0

    half_in_deg = math.degrees(0.5 * THETA_IN)
    half_out_deg = math.degrees(0.5 * THETA_OUT)

    def in_any_opening(x: float, y: float, half_deg: float) -> bool:
        for _, phi_c_deg in CARDINALS:
            az = unwrap_azimuth_deg(x, y, phi_c_deg)
            if abs(az - phi_c_deg) < half_deg - 1e-4:
                return True
        return False

    for v in mesh.vertices:
        co = mat_w @ v.co
        r = math.hypot(float(co.x), float(co.y))
        z = float(co.z)
        radii.append(r)
        zs.append(z)

        in_z = (Z_SCREEN_MIN + 1e-4) < z < (Z_SCREEN_MAX - 1e-4)
        if in_z:
            if r < R_SCREEN_IN - 1e-4 and in_any_opening(float(co.x), float(co.y), half_in_deg):
                opening_obstruction_verts += 1
            if r > R_SCREEN_OUT + 1e-4 and in_any_opening(float(co.x), float(co.y), half_out_deg):
                opening_obstruction_verts += 1

    if abs(min(radii) - R_FRAME_IN) > 1e-4 or abs(max(radii) - R_FRAME_OUT) > 1e-4:
        raise RuntimeError(
            f"VisionFrame radius range mismatch: [{min(radii):.6f}, {max(radii):.6f}], "
            f"expected [{R_FRAME_IN}, {R_FRAME_OUT}]"
        )
    if abs(min(zs) - Z_FRAME_MIN) > 1e-4 or abs(max(zs) - Z_FRAME_MAX) > 1e-4:
        raise RuntimeError(
            f"VisionFrame z range mismatch: [{min(zs):.6f}, {max(zs):.6f}], "
            f"expected [{Z_FRAME_MIN}, {Z_FRAME_MAX}]"
        )
    if opening_obstruction_verts > 0:
        raise RuntimeError(
            f"Found {opening_obstruction_verts} VisionFrame vertices obstructing openings."
        )

    # Also verify no face center sits inside the opening volume in front of screens
    opening_obstruction_faces = 0
    for poly in mesh.polygons:
        c = mat_w @ poly.center
        r_c = math.hypot(float(c.x), float(c.y))
        z_c = float(c.z)
        if (Z_SCREEN_MIN + 1e-3) < z_c < (Z_SCREEN_MAX - 1e-3):
            if r_c < R_SCREEN_IN - 1e-3 and in_any_opening(float(c.x), float(c.y), half_in_deg):
                opening_obstruction_faces += 1
            if r_c > R_SCREEN_OUT + 1e-3 and in_any_opening(float(c.x), float(c.y), half_out_deg):
                opening_obstruction_faces += 1
    if opening_obstruction_faces > 0:
        raise RuntimeError(
            f"Found {opening_obstruction_faces} VisionFrame faces obstructing openings."
        )

    # Verify corner normals on smooth cylindrical surfaces have zero Z tilt (sharp creases work)
    corner_normals = mesh.corner_normals
    max_cyl_corner_nz = 0.0
    for poly in mesh.polygons:
        if poly.use_smooth:
            for li in poly.loop_indices:
                nz = abs(float(corner_normals[li].vector.z))
                if nz > max_cyl_corner_nz:
                    max_cyl_corner_nz = nz
    if max_cyl_corner_nz > 1e-4:
        raise RuntimeError(
            f"Smooth cylindrical corner normal bled vertically: max |nz|={max_cyl_corner_nz:.6f}"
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
        raise RuntimeError(f"VisionFrame has {uv_out} UVs outside [0, 1].")

    return {
        "object": obj.name,
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles": len(mesh.loop_triangles),
        "radius_range": [round(min(radii), 6), round(max(radii), 6)],
        "z_range": [round(min(zs), 5), round(max(zs), 5)],
        "opening_obstruction_verts": opening_obstruction_verts,
        "opening_obstruction_faces": opening_obstruction_faces,
        "max_cyl_corner_normal_z": round(max_cyl_corner_nz, 6),
        "uv_out_of_range": uv_out,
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

    frame_mat = create_material(*MAT_FRAME_SPEC)
    screen_mat = create_material(*MAT_SCREEN_SPEC)

    frame_mesh, frame_build_info = build_vision_frame_mesh()
    frame_mesh.materials.append(frame_mat)
    frame_obj = bpy.data.objects.new(FRAME_OBJECT_NAME, frame_mesh)
    collection.objects.link(frame_obj)
    frame_obj.location = (0.0, 0.0, 0.0)
    frame_obj.rotation_euler = (0.0, 0.0, 0.0)
    frame_obj.scale = (1.0, 1.0, 1.0)

    screen_mesh, screen_build_info = build_vision_screen_mesh()
    screen_mesh.materials.append(screen_mat)
    screen_obj = bpy.data.objects.new(SCREEN_OBJECT_NAME, screen_mesh)
    collection.objects.link(screen_obj)
    screen_obj.location = (0.0, 0.0, 0.0)
    screen_obj.rotation_euler = (0.0, 0.0, 0.0)
    screen_obj.scale = (1.0, 1.0, 1.0)

    bpy.context.view_layer.update()
    frame_metrics = verify_vision_frame(frame_obj, frame_build_info)
    screen_metrics = verify_vision_screen(screen_obj, screen_build_info)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path))

    # Reopen saved .blend to confirm datablocks persisted cleanly.
    bpy.ops.wm.open_mainfile(filepath=str(output_path))
    if bpy.data.collections.get(COLLECTION_NAME) is None:
        raise RuntimeError(f"Reopened .blend is missing collection {COLLECTION_NAME}.")
    for obj_name in (FRAME_OBJECT_NAME, SCREEN_OBJECT_NAME):
        if bpy.data.objects.get(obj_name) is None:
            raise RuntimeError(f"Reopened .blend is missing object {obj_name}.")
    for mat_name in (MAT_FRAME_NAME, MAT_SCREEN_NAME):
        if bpy.data.materials.get(mat_name) is None:
            raise RuntimeError(f"Reopened .blend is missing material {mat_name}.")

    summary = {
        "output": str(output_path),
        "collection": COLLECTION_NAME,
        "materials": [m.name for m in bpy.data.materials],
        "totals": {
            "vertices": int(frame_metrics["vertices"]) + int(screen_metrics["vertices"]),
            "polygons": int(frame_metrics["polygons"]) + int(screen_metrics["polygons"]),
            "triangles": int(frame_metrics["triangles"]) + int(screen_metrics["triangles"]),
        },
        "objects": {
            FRAME_OBJECT_NAME: frame_metrics,
            SCREEN_OBJECT_NAME: screen_metrics,
        },
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
