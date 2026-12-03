"""Generate circular lower tier seating and aisle stair meshes in Blender for Kisarazu MegaStage.

Builds four sector mesh objects (`tiers-n`, `tiers-e`, `tiers-s`, `tiers-w`) in
collection `LowerTiers` with UVs (1 UV unit = 1 m) and three constant-color opaque
Principled BSDF placeholder materials (`TierConcrete`, `TierNosing`, `TierGlow`)
that are swapped by name downstream via bundle_fragment.py.

Seating bays retain the exact v1 tier profile and constants imported by
`blender/crowd_cards.py`. Each of the 16 radial aisles (22.5 deg step, straight
1.4 m strip) is stepped at half-row pitch (0.45 m depth, 0.2 m rise) for rows
0..46 with coplanar nosing strips (`TierNosing`, front 0.05 m of each aisle tread),
glow strips (`TierGlow`, top 0.02 m of each aisle riser), and closed side walls
along the raised rear half-steps. Row 47 keeps a single full-depth aisle tread.

Usage via ResoLoop CLI:
    resoloop blender run blender/tiers.py \
        --arg=--output --arg=blender/local/lower-tiers-v2.blend \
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
# Do not rename or change these values.
TIER_FRONT_R = 70.0
TIER_FRONT_Z = 2.4
ROW_DEPTH = 0.9
ROW_RISE = 0.4
ROW_COUNT = 48
PARAPET_HEIGHT = 1.2
PARAPET_CAP = 0.2
AISLE_AZ_STEP = 22.5
AISLE_WIDTH = 1.4

SECTORS: tuple[tuple[str, float], ...] = (
    ("n", -45.0),
    ("e", 45.0),
    ("s", 135.0),
    ("w", -135.0),
)
SECTOR_SPAN_DEG = 90.0

# v2 aisle stair, seating subdivision, and UV tiling constants.
CONCRETE_TILE_T = 2.0
SEAT_BAY_SEGMENTS = 12
AISLE_NOSING_DEPTH = 0.05
AISLE_GLOW_HEIGHT = 0.02
AISLES_PER_SECTOR_GAPS = 4  # 4 seating bays bounded by 5 aisle lines j = 0..4
MAX_TRIANGLES_BUDGET = 37632 * 3  # 112,896 (3x v1)

COLLECTION_NAME = "LowerTiers"
UV_LAYER_NAME = "UVMap"

MATERIAL_CONCRETE = "TierConcrete"
MATERIAL_NOSING = "TierNosing"
MATERIAL_GLOW = "TierGlow"
MATERIAL_DEFS: tuple[tuple[str, tuple[float, float, float, float]], ...] = (
    (MATERIAL_CONCRETE, (0.12, 0.13, 0.15, 1.0)),
    (MATERIAL_NOSING, (0.45, 0.35, 0.06, 1.0)),
    (MATERIAL_GLOW, (0.55, 0.78, 1.0, 1.0)),
)
MAT_IDX_CONCRETE = 0
MAT_IDX_NOSING = 1
MAT_IDX_GLOW = 2


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        script_args = argv[argv.index("--") + 1 :]
    else:
        script_args = []

    parser = argparse.ArgumentParser(
        description="Generate circular lower tier seating and aisle stair meshes (.blend)."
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


def aisle_half_angle_deg(radius: float) -> float:
    """Half-angle in degrees of the straight AISLE_WIDTH strip at radius."""
    return math.degrees(math.asin((0.5 * AISLE_WIDTH) / radius))


def cylinder_tile_count(radius: float, tile_t: float = CONCRETE_TILE_T) -> int:
    """Integer tile repetitions around one full circumference at radius."""
    return round((2.0 * math.pi * radius) / tile_t)


def cylinder_u(az_deg: float, radius: float, tile_t: float = CONCRETE_TILE_T) -> float:
    """Cylindrical UV u-coordinate in metres, scaled so 360 deg = N(r) * T."""
    n_tiles = cylinder_tile_count(radius, tile_t)
    return (az_deg / 360.0) * n_tiles * tile_t


def add_flat_quad_uv(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    p2: tuple[float, float, float],
    p3: tuple[float, float, float],
    uvs: tuple[tuple[float, float], tuple[float, float], tuple[float, float], tuple[float, float]],
    material_index: int = MAT_IDX_CONCRETE,
) -> None:
    """Add an unshared flat quad with explicit UVs and material index."""
    v0 = bm.verts.new(p0)
    v1 = bm.verts.new(p1)
    v2 = bm.verts.new(p2)
    v3 = bm.verts.new(p3)
    face = bm.faces.new((v0, v1, v2, v3))
    face.smooth = False
    face.material_index = material_index
    for loop, uv in zip(face.loops, uvs):
        loop[uv_layer].uv = uv


def add_horizontal_quad(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    r_in: float,
    az_in_0: float,
    az_in_1: float,
    r_out: float,
    az_out_0: float,
    az_out_1: float,
    z: float,
    material_index: int = MAT_IDX_CONCRETE,
) -> None:
    """Add a +Z horizontal quad with world-XY UVs (u=x, v=y)."""
    xi0, yi0 = polar_xy(r_in, az_in_0)
    xi1, yi1 = polar_xy(r_in, az_in_1)
    xo0, yo0 = polar_xy(r_out, az_out_0)
    xo1, yo1 = polar_xy(r_out, az_out_1)
    add_flat_quad_uv(
        bm,
        uv_layer,
        (xi0, yi0, z),
        (xi1, yi1, z),
        (xo1, yo1, z),
        (xo0, yo0, z),
        ((xi0, yi0), (xi1, yi1), (xo1, yo1), (xo0, yo0)),
        material_index=material_index,
    )


def add_inward_vertical_quad(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    radius: float,
    az0: float,
    az1: float,
    z_bot: float,
    z_top: float,
    material_index: int = MAT_IDX_CONCRETE,
) -> None:
    """Add an inward-facing cylindrical/chord vertical quad with cylindrical UV."""
    x0, y0 = polar_xy(radius, az0)
    x1, y1 = polar_xy(radius, az1)
    u0 = cylinder_u(az0, radius)
    u1 = cylinder_u(az1, radius)
    add_flat_quad_uv(
        bm,
        uv_layer,
        (x0, y0, z_bot),
        (x1, y1, z_bot),
        (x1, y1, z_top),
        (x0, y0, z_top),
        ((u0, z_bot), (u1, z_bot), (u1, z_top), (u0, z_top)),
        material_index=material_index,
    )


def add_aisle_side_wall(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    aisle_az: float,
    side_sign: int,
    r_start: float,
    r_end: float,
    z_bot: float,
    z_top: float,
    material_index: int = MAT_IDX_CONCRETE,
) -> None:
    """Add an aisle stair side wall facing out of the aisle into the adjacent seating bay.

    side_sign = -1 for the left edge (az_c - delta(r), normal toward -az),
    side_sign = +1 for the right edge (az_c + delta(r), normal toward +az).
    UV uses u = horizontal radius r, v = z.
    """
    az_start = aisle_az + side_sign * aisle_half_angle_deg(r_start)
    az_end = aisle_az + side_sign * aisle_half_angle_deg(r_end)
    xs, ys = polar_xy(r_start, az_start)
    xe, ye = polar_xy(r_end, az_end)

    p_sb = (xs, ys, z_bot)
    p_eb = (xe, ye, z_bot)
    p_et = (xe, ye, z_top)
    p_st = (xs, ys, z_top)

    if side_sign > 0:
        # Right edge: (start_bot -> end_bot) x (start_bot -> start_top) = (+radial) x (+Z) = +az (out of aisle).
        add_flat_quad_uv(
            bm,
            uv_layer,
            p_sb,
            p_eb,
            p_et,
            p_st,
            ((r_start, z_bot), (r_end, z_bot), (r_end, z_top), (r_start, z_top)),
            material_index=material_index,
        )
    else:
        # Left edge: (end_bot -> start_bot) x (end_bot -> end_top) = (-radial) x (+Z) = -az (out of aisle).
        add_flat_quad_uv(
            bm,
            uv_layer,
            p_eb,
            p_sb,
            p_st,
            p_et,
            ((r_end, z_bot), (r_start, z_bot), (r_start, z_top), (r_end, z_top)),
            material_index=material_index,
        )


def aisle_slice_bounds(start_az_deg: float, j: int, radius: float) -> tuple[float, float]:
    """Return (az0, az1) within the sector for aisle index j in 0..4 at radius."""
    aisle_az = start_az_deg + AISLE_AZ_STEP * j
    delta = aisle_half_angle_deg(radius)
    if j == 0:
        return aisle_az, aisle_az + delta
    if j == AISLES_PER_SECTOR_GAPS:
        return aisle_az - delta, aisle_az
    return aisle_az - delta, aisle_az + delta


def seating_bay_bounds(start_az_deg: float, bay: int, radius: float) -> tuple[float, float]:
    """Return (az_left, az_right) for seating bay index 0..3 at radius."""
    az_l = start_az_deg + AISLE_AZ_STEP * bay + aisle_half_angle_deg(radius)
    az_r = start_az_deg + AISLE_AZ_STEP * (bay + 1) - aisle_half_angle_deg(radius)
    return az_l, az_r


def build_sector_mesh(sector: str, start_az_deg: float) -> bpy.types.Mesh:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new(UV_LAYER_NAME)

    back_r = TIER_FRONT_R + ROW_DEPTH * ROW_COUNT
    last_tread_z = TIER_FRONT_Z + ROW_RISE * (ROW_COUNT - 1)
    parapet_top_z = last_tread_z + PARAPET_HEIGHT
    cap_outer_r = back_r + PARAPET_CAP

    # 1. Seating bays (4 bays per sector, 12 arc segments per bay).
    for bay in range(AISLES_PER_SECTOR_GAPS):
        # Front wall at TIER_FRONT_R.
        fw_l, fw_r = seating_bay_bounds(start_az_deg, bay, TIER_FRONT_R)
        for seg in range(SEAT_BAY_SEGMENTS):
            t0 = seg / SEAT_BAY_SEGMENTS
            t1 = (seg + 1) / SEAT_BAY_SEGMENTS
            az0 = fw_l + (fw_r - fw_l) * t0
            az1 = fw_l + (fw_r - fw_l) * t1
            add_inward_vertical_quad(bm, uv_layer, TIER_FRONT_R, az0, az1, 0.0, TIER_FRONT_Z)

        # 48 treads and 47 risers.
        for row in range(ROW_COUNT):
            r_in = TIER_FRONT_R + ROW_DEPTH * row
            r_out = TIER_FRONT_R + ROW_DEPTH * (row + 1)
            z_row = TIER_FRONT_Z + ROW_RISE * row

            in_l, in_r = seating_bay_bounds(start_az_deg, bay, r_in)
            out_l, out_r = seating_bay_bounds(start_az_deg, bay, r_out)

            for seg in range(SEAT_BAY_SEGMENTS):
                t0 = seg / SEAT_BAY_SEGMENTS
                t1 = (seg + 1) / SEAT_BAY_SEGMENTS
                az_in_0 = in_l + (in_r - in_l) * t0
                az_in_1 = in_l + (in_r - in_l) * t1
                az_out_0 = out_l + (out_r - out_l) * t0
                az_out_1 = out_l + (out_r - out_l) * t1

                add_horizontal_quad(
                    bm,
                    uv_layer,
                    r_in,
                    az_in_0,
                    az_in_1,
                    r_out,
                    az_out_0,
                    az_out_1,
                    z_row,
                    material_index=MAT_IDX_CONCRETE,
                )

                if row < ROW_COUNT - 1:
                    add_inward_vertical_quad(
                        bm,
                        uv_layer,
                        r_out,
                        az_out_0,
                        az_out_1,
                        z_row,
                        z_row + ROW_RISE,
                        material_index=MAT_IDX_CONCRETE,
                    )

        # Back parapet wall and top cap.
        bw_l, bw_r = seating_bay_bounds(start_az_deg, bay, back_r)
        cap_l, cap_r = seating_bay_bounds(start_az_deg, bay, cap_outer_r)
        for seg in range(SEAT_BAY_SEGMENTS):
            t0 = seg / SEAT_BAY_SEGMENTS
            t1 = (seg + 1) / SEAT_BAY_SEGMENTS
            az_b0 = bw_l + (bw_r - bw_l) * t0
            az_b1 = bw_l + (bw_r - bw_l) * t1
            az_c0 = cap_l + (cap_r - cap_l) * t0
            az_c1 = cap_l + (cap_r - cap_l) * t1

            add_inward_vertical_quad(bm, uv_layer, back_r, az_b0, az_b1, last_tread_z, parapet_top_z)
            add_horizontal_quad(bm, uv_layer, back_r, az_b0, az_b1, cap_outer_r, az_c0, az_c1, parapet_top_z)

    # 2. Aisle slices (j = 0 and 4 are half-aisles at sector boundaries; j = 1, 2, 3 are full aisles).
    for j in range(AISLES_PER_SECTOR_GAPS + 1):
        aisle_az = start_az_deg + AISLE_AZ_STEP * j

        # Continuous front wall across the aisle.
        fw0, fw1 = aisle_slice_bounds(start_az_deg, j, TIER_FRONT_R)
        add_inward_vertical_quad(bm, uv_layer, TIER_FRONT_R, fw0, fw1, 0.0, TIER_FRONT_Z)

        # Aisle stairs per row.
        for row in range(ROW_COUNT):
            r_in = TIER_FRONT_R + ROW_DEPTH * row
            r_out = TIER_FRONT_R + ROW_DEPTH * (row + 1)
            z_row = TIER_FRONT_Z + ROW_RISE * row

            if row < ROW_COUNT - 1:
                r_mid = r_in + 0.5 * ROW_DEPTH
                z_mid = z_row + 0.5 * ROW_RISE
                z_next = z_row + ROW_RISE

                # Front sub-step tread (r_in .. r_mid at z_row): nosing + concrete.
                r_n1 = r_in + AISLE_NOSING_DEPTH
                az_in_0, az_in_1 = aisle_slice_bounds(start_az_deg, j, r_in)
                az_n1_0, az_n1_1 = aisle_slice_bounds(start_az_deg, j, r_n1)
                az_mid_0, az_mid_1 = aisle_slice_bounds(start_az_deg, j, r_mid)

                add_horizontal_quad(
                    bm, uv_layer, r_in, az_in_0, az_in_1, r_n1, az_n1_0, az_n1_1, z_row, MAT_IDX_NOSING
                )
                add_horizontal_quad(
                    bm, uv_layer, r_n1, az_n1_0, az_n1_1, r_mid, az_mid_0, az_mid_1, z_row, MAT_IDX_CONCRETE
                )

                # Middle riser (r_mid, z_row .. z_mid): concrete + top glow strip.
                z_g1 = z_mid - AISLE_GLOW_HEIGHT
                add_inward_vertical_quad(
                    bm, uv_layer, r_mid, az_mid_0, az_mid_1, z_row, z_g1, MAT_IDX_CONCRETE
                )
                add_inward_vertical_quad(
                    bm, uv_layer, r_mid, az_mid_0, az_mid_1, z_g1, z_mid, MAT_IDX_GLOW
                )

                # Back sub-step tread (r_mid .. r_out at z_mid): nosing + concrete.
                r_n2 = r_mid + AISLE_NOSING_DEPTH
                az_n2_0, az_n2_1 = aisle_slice_bounds(start_az_deg, j, r_n2)
                az_out_0, az_out_1 = aisle_slice_bounds(start_az_deg, j, r_out)

                add_horizontal_quad(
                    bm, uv_layer, r_mid, az_mid_0, az_mid_1, r_n2, az_n2_0, az_n2_1, z_mid, MAT_IDX_NOSING
                )
                add_horizontal_quad(
                    bm, uv_layer, r_n2, az_n2_0, az_n2_1, r_out, az_out_0, az_out_1, z_mid, MAT_IDX_CONCRETE
                )

                # Next-row riser (r_out, z_mid .. z_next): concrete + top glow strip.
                z_g2 = z_next - AISLE_GLOW_HEIGHT
                add_inward_vertical_quad(
                    bm, uv_layer, r_out, az_out_0, az_out_1, z_mid, z_g2, MAT_IDX_CONCRETE
                )
                add_inward_vertical_quad(
                    bm, uv_layer, r_out, az_out_0, az_out_1, z_g2, z_next, MAT_IDX_GLOW
                )

                # Side walls closing the 0.2 m step-up between back sub-step and seating tread.
                if j > 0:
                    add_aisle_side_wall(
                        bm, uv_layer, aisle_az, -1, r_mid, r_out, z_row, z_mid, MAT_IDX_CONCRETE
                    )
                if j < AISLES_PER_SECTOR_GAPS:
                    add_aisle_side_wall(
                        bm, uv_layer, aisle_az, +1, r_mid, r_out, z_row, z_mid, MAT_IDX_CONCRETE
                    )
            else:
                # Last row (row 47): full depth at z_row, no mid-riser or side walls.
                r_n1 = r_in + AISLE_NOSING_DEPTH
                az_in_0, az_in_1 = aisle_slice_bounds(start_az_deg, j, r_in)
                az_n1_0, az_n1_1 = aisle_slice_bounds(start_az_deg, j, r_n1)
                az_out_0, az_out_1 = aisle_slice_bounds(start_az_deg, j, r_out)

                add_horizontal_quad(
                    bm, uv_layer, r_in, az_in_0, az_in_1, r_n1, az_n1_0, az_n1_1, z_row, MAT_IDX_NOSING
                )
                add_horizontal_quad(
                    bm, uv_layer, r_n1, az_n1_0, az_n1_1, r_out, az_out_0, az_out_1, z_row, MAT_IDX_CONCRETE
                )

        # Continuous back parapet wall and top cap across the aisle.
        bw0, bw1 = aisle_slice_bounds(start_az_deg, j, back_r)
        cap0, cap1 = aisle_slice_bounds(start_az_deg, j, cap_outer_r)
        add_inward_vertical_quad(bm, uv_layer, back_r, bw0, bw1, last_tread_z, parapet_top_z)
        add_horizontal_quad(bm, uv_layer, back_r, bw0, bw1, cap_outer_r, cap0, cap1, parapet_top_z)

    mesh = bpy.data.meshes.new(name=f"tiers-{sector}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if mesh.uv_layers:
        mesh.uv_layers.active_index = 0
        mesh.uv_layers[0].active = True
        mesh.uv_layers[0].active_render = True
    mesh.update()
    return mesh


def nearest_aisle_info(x: float, y: float) -> tuple[int, float, float]:
    """Return (aisle_id 0..15, aisle_az_deg, signed_perp_dist_m) for point (x, y)."""
    az = math.degrees(math.atan2(x, y))
    aisle_idx = round(az / AISLE_AZ_STEP)
    aisle_az = aisle_idx * AISLE_AZ_STEP
    rad = math.radians(aisle_az)
    # Signed perpendicular distance from aisle centerline ray (positive toward +az / CW right).
    signed_perp = x * math.cos(rad) - y * math.sin(rad)
    return aisle_idx % 16, aisle_az, signed_perp


def continuous_sector_az(x: float, y: float, start_az_deg: float) -> float:
    """Return azimuth of (x, y) unwrapped into [start_az_deg, start_az_deg + SECTOR_SPAN_DEG]."""
    az = math.degrees(math.atan2(x, y))
    mid = start_az_deg + 0.5 * SECTOR_SPAN_DEG
    while az < mid - 180.0:
        az += 360.0
    while az > mid + 180.0:
        az -= 360.0
    return az


def verify_sector_object(
    obj: bpy.types.Object,
    start_az_deg: float,
    global_aisle_perp: dict[tuple[int, int], list[float]],
) -> dict[str, object]:
    mesh = obj.data
    if len(mesh.uv_layers) != 1 or mesh.uv_layers[0].name != UV_LAYER_NAME:
        raise RuntimeError(f"{obj.name}: expected single UV layer '{UV_LAYER_NAME}'.")
    uv_data = mesh.uv_layers[0].data

    half_aisle = 0.5 * AISLE_WIDTH
    back_r = TIER_FRONT_R + ROW_DEPTH * ROW_COUNT
    last_tread_z = TIER_FRONT_Z + ROW_RISE * (ROW_COUNT - 1)
    parapet_top_z = last_tread_z + PARAPET_HEIGHT
    expected_seating_zs = [TIER_FRONT_Z + ROW_RISE * row for row in range(ROW_COUNT)]
    expected_seating_rs = [TIER_FRONT_R + ROW_DEPTH * k for k in range(ROW_COUNT + 1)]

    mat_names = [m.name for m in mesh.materials]
    material_face_counts: dict[str, int] = {name: 0 for name in mat_names}

    horizontal_faces = 0
    cylindrical_faces = 0
    side_wall_faces = 0
    min_horizontal_nz = float("inf")
    min_inward_dot = float("inf")
    min_side_outward_dot = float("inf")

    max_horiz_uv_err = 0.0
    max_cyl_u_err = 0.0
    max_cyl_v_err = 0.0
    max_side_uv_err = 0.0

    seating_tread_zs: set[float] = set()
    seating_tread_r_max_err = 0.0
    seating_vertices_in_aisle = 0
    aisle_tread_zs_by_row: dict[int, set[float]] = {row: set() for row in range(ROW_COUNT)}
    cyl_u_spans_by_r: dict[float, float] = {}

    triangles = 0

    for poly in mesh.polygons:
        triangles += len(poly.vertices) - 2
        mat_name = mat_names[poly.material_index]
        material_face_counts[mat_name] += 1

        n = poly.normal
        c = poly.center
        c_r = math.hypot(c.x, c.y)
        aisle_id, aisle_az, c_signed_perp = nearest_aisle_info(c.x, c.y)
        c_perp = abs(c_signed_perp)

        if abs(n.z) > 0.5:
            # Horizontal face (treads or parapet cap).
            horizontal_faces += 1
            nz = float(n.z)
            if nz < min_horizontal_nz:
                min_horizontal_nz = nz
            if nz <= 0.9999:
                raise RuntimeError(f"{obj.name}: horizontal face normal z={nz:.6f} <= 0.9999.")

            for loop_idx in poly.loop_indices:
                vco = mesh.vertices[mesh.loops[loop_idx].vertex_index].co
                u, v = uv_data[loop_idx].uv
                err = max(abs(float(u) - float(vco.x)), abs(float(v) - float(vco.y)))
                if err > max_horiz_uv_err:
                    max_horiz_uv_err = err

            if abs(float(c.z) - parapet_top_z) < 1e-3:
                # Parapet top cap.
                if mat_name != MATERIAL_CONCRETE:
                    raise RuntimeError(f"{obj.name}: parapet cap has unexpected material {mat_name}.")
            elif c_perp > half_aisle:
                # Seating tread (outside aisle strip).
                if mat_name != MATERIAL_CONCRETE:
                    raise RuntimeError(f"{obj.name}: seating tread has unexpected material {mat_name}.")
                for v_idx in poly.vertices:
                    vco = mesh.vertices[v_idx].co
                    vr = math.hypot(vco.x, vco.y)
                    vz = float(vco.z)
                    seating_tread_zs.add(round(vz, 4))

                    min_r_err = min(abs(vr - er) for er in expected_seating_rs)
                    if min_r_err > seating_tread_r_max_err:
                        seating_tread_r_max_err = min_r_err

                    _, _, v_signed_perp = nearest_aisle_info(vco.x, vco.y)
                    if abs(v_signed_perp) < half_aisle - 1e-4:
                        seating_vertices_in_aisle += 1
            else:
                # Aisle tread (inside aisle strip).
                if mat_name not in (MATERIAL_CONCRETE, MATERIAL_NOSING):
                    raise RuntimeError(f"{obj.name}: aisle tread has unexpected material {mat_name}.")
                row = int(math.floor((c_r - TIER_FRONT_R) / ROW_DEPTH))
                if not (0 <= row < ROW_COUNT):
                    raise RuntimeError(f"{obj.name}: aisle tread radius {c_r} out of row range.")
                for v_idx in poly.vertices:
                    vco = mesh.vertices[v_idx].co
                    aisle_tread_zs_by_row[row].add(round(float(vco.z), 4))
                    rad_c = math.radians(aisle_az)
                    v_sp = float(vco.x) * math.cos(rad_c) - float(vco.y) * math.sin(rad_c)
                    global_aisle_perp.setdefault((aisle_id, row), []).append(v_sp)
        else:
            # Vertical face: either inward-facing cylindrical/chord wall/riser, or aisle side wall.
            if abs(float(n.z)) > 1e-4:
                raise RuntimeError(f"{obj.name}: vertical face has non-zero nz={float(n.z):.6f}.")

            inward_dot = float(n.x * (-c.x) + n.y * (-c.y)) / c_r if c_r > 0 else 0.0
            if inward_dot > 0.5:
                # Front wall, riser, or back parapet wall.
                cylindrical_faces += 1
                if inward_dot < min_inward_dot:
                    min_inward_dot = inward_dot
                if inward_dot <= 0.99:
                    raise RuntimeError(f"{obj.name}: cylindrical face inward dot={inward_dot:.6f}.")

                loop_us: list[float] = []
                loop_rs: list[float] = []
                for loop_idx in poly.loop_indices:
                    vco = mesh.vertices[mesh.loops[loop_idx].vertex_index].co
                    vr = math.hypot(vco.x, vco.y)
                    az = continuous_sector_az(vco.x, vco.y, start_az_deg)
                    u_exp = cylinder_u(az, vr)
                    v_exp = float(vco.z)
                    u, v = uv_data[loop_idx].uv
                    max_cyl_u_err = max(max_cyl_u_err, abs(float(u) - u_exp))
                    max_cyl_v_err = max(max_cyl_v_err, abs(float(v) - v_exp))
                    loop_us.append(float(u))
                    loop_rs.append(vr)

                r_key = round(sum(loop_rs) / len(loop_rs), 4)
                cyl_u_spans_by_r[r_key] = cyl_u_spans_by_r.get(r_key, 0.0) + (max(loop_us) - min(loop_us))
            else:
                # Aisle side wall.
                side_wall_faces += 1
                if mat_name != MATERIAL_CONCRETE:
                    raise RuntimeError(f"{obj.name}: aisle side wall has unexpected material {mat_name}.")
                if c_r > TIER_FRONT_R + ROW_DEPTH * (ROW_COUNT - 1) + 1e-4:
                    raise RuntimeError(f"{obj.name}: unexpected side wall on last row at r={c_r}.")

                rad_c = math.radians(aisle_az)
                side_sign = 1.0 if c_signed_perp >= 0.0 else -1.0
                out_nx = side_sign * math.cos(rad_c)
                out_ny = -side_sign * math.sin(rad_c)
                side_dot = float(n.x) * out_nx + float(n.y) * out_ny
                if side_dot < min_side_outward_dot:
                    min_side_outward_dot = side_dot
                if side_dot <= 0.9999:
                    raise RuntimeError(
                        f"{obj.name}: aisle side wall not facing out of aisle (dot={side_dot:.6f})."
                    )

                for loop_idx in poly.loop_indices:
                    vco = mesh.vertices[mesh.loops[loop_idx].vertex_index].co
                    vr = math.hypot(vco.x, vco.y)
                    u, v = uv_data[loop_idx].uv
                    err = max(abs(float(u) - vr), abs(float(v) - float(vco.z)))
                    if err > max_side_uv_err:
                        max_side_uv_err = err

    # Validate seating tread z-set and r-set.
    if len(seating_tread_zs) != ROW_COUNT:
        raise RuntimeError(
            f"{obj.name}: seating tread z count={len(seating_tread_zs)}, expected {ROW_COUNT}."
        )
    sorted_seating_zs = sorted(seating_tread_zs)
    max_seating_z_err = max(abs(a - b) for a, b in zip(sorted_seating_zs, expected_seating_zs))
    if max_seating_z_err > 1e-4:
        raise RuntimeError(f"{obj.name}: seating tread z max err={max_seating_z_err}.")
    if seating_tread_r_max_err > 1e-4:
        raise RuntimeError(f"{obj.name}: seating tread r max err={seating_tread_r_max_err}.")
    if seating_vertices_in_aisle > 0:
        raise RuntimeError(
            f"{obj.name}: {seating_vertices_in_aisle} seating tread vertices lie inside an aisle band."
        )

    # Validate aisle tread z-sets per row.
    for row in range(ROW_COUNT):
        z_row = round(TIER_FRONT_Z + ROW_RISE * row, 4)
        expected_set = {z_row} if row == ROW_COUNT - 1 else {z_row, round(z_row + 0.5 * ROW_RISE, 4)}
        actual_set = aisle_tread_zs_by_row[row]
        if actual_set != expected_set:
            raise RuntimeError(
                f"{obj.name}: row {row} aisle tread z set {sorted(actual_set)} != {sorted(expected_set)}."
            )

    # Validate UV errors.
    if max_horiz_uv_err > 1e-4:
        raise RuntimeError(f"{obj.name}: horizontal UV max err={max_horiz_uv_err}.")
    if max_cyl_u_err > 1e-4 or max_cyl_v_err > 1e-4:
        raise RuntimeError(f"{obj.name}: cylindrical UV err u={max_cyl_u_err}, v={max_cyl_v_err}.")
    if max_side_uv_err > 1e-4:
        raise RuntimeError(f"{obj.name}: side wall UV max err={max_side_uv_err}.")

    # Validate front wall and back wall sector u-span == (90/360) * N(r) * T.
    for check_r in (TIER_FRONT_R, back_r):
        expected_sector_u = (SECTOR_SPAN_DEG / 360.0) * cylinder_tile_count(check_r) * CONCRETE_TILE_T
        actual_sector_u = cyl_u_spans_by_r.get(round(check_r, 4), 0.0)
        if abs(actual_sector_u - expected_sector_u) > 1e-3:
            raise RuntimeError(
                f"{obj.name}: cylindrical u span at r={check_r} is {actual_sector_u}, "
                f"expected {expected_sector_u}."
            )

    radii = [math.hypot(v.co.x, v.co.y) for v in mesh.vertices]
    zs = [float(v.co.z) for v in mesh.vertices]

    return {
        "object": obj.name,
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles": triangles,
        "faces_by_material": material_face_counts,
        "horizontal_faces": horizontal_faces,
        "cylindrical_faces": cylindrical_faces,
        "side_wall_faces": side_wall_faces,
        "horizontal_normal_z_min": round(min_horizontal_nz, 6),
        "cylindrical_inward_dot_min": round(min_inward_dot, 6),
        "side_wall_outward_dot_min": round(min_side_outward_dot, 6),
        "seating_tread_z_count": len(seating_tread_zs),
        "seating_tread_z_max_err": round(max_seating_z_err, 8),
        "seating_tread_r_max_err": round(seating_tread_r_max_err, 8),
        "seating_vertices_in_aisle": seating_vertices_in_aisle,
        "uv_horiz_max_err": round(max_horiz_uv_err, 8),
        "uv_cyl_u_max_err": round(max_cyl_u_err, 8),
        "uv_cyl_v_max_err": round(max_cyl_v_err, 8),
        "uv_side_max_err": round(max_side_uv_err, 8),
        "front_wall_u_span": round(cyl_u_spans_by_r[round(TIER_FRONT_R, 4)], 6),
        "back_wall_u_span": round(cyl_u_spans_by_r[round(back_r, 4)], 6),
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

    materials = [create_constant_material(name, color) for name, color in MATERIAL_DEFS]

    object_metrics: list[dict[str, object]] = []
    global_aisle_perp: dict[tuple[int, int], list[float]] = {}
    total_vertices = 0
    total_polygons = 0
    total_triangles = 0
    total_faces_by_material: dict[str, int] = {name: 0 for name, _ in MATERIAL_DEFS}

    for sector, start_az_deg in SECTORS:
        mesh = build_sector_mesh(sector, start_az_deg)
        for mat in materials:
            mesh.materials.append(mat)

        obj = bpy.data.objects.new(f"tiers-{sector}", mesh)
        collection.objects.link(obj)
        obj.location = (0.0, 0.0, 0.0)
        obj.rotation_euler = (0.0, 0.0, 0.0)
        obj.scale = (1.0, 1.0, 1.0)

        bpy.context.view_layer.update()
        metrics = verify_sector_object(obj, start_az_deg, global_aisle_perp)
        object_metrics.append(metrics)
        total_vertices += int(metrics["vertices"])
        total_polygons += int(metrics["polygons"])
        total_triangles += int(metrics["triangles"])
        for mat_name, count in metrics["faces_by_material"].items():
            total_faces_by_material[mat_name] += int(count)

    # Verify global aisle strip width == AISLE_WIDTH (1.4 m) for all 16 aisles x 48 rows.
    aisle_width_errors = 0
    min_aisle_width = float("inf")
    max_aisle_width = 0.0
    for aisle_id in range(16):
        for row in range(ROW_COUNT):
            vals = global_aisle_perp.get((aisle_id, row), [])
            if not vals:
                raise RuntimeError(f"Missing aisle tread vertices for aisle {aisle_id}, row {row}.")
            width = max(vals) - min(vals)
            min_aisle_width = min(min_aisle_width, width)
            max_aisle_width = max(max_aisle_width, width)
            if abs(width - AISLE_WIDTH) > 1e-4:
                aisle_width_errors += 1

    if aisle_width_errors > 0:
        raise RuntimeError(
            f"{aisle_width_errors} aisle-row entries deviated from width {AISLE_WIDTH} "
            f"(range [{min_aisle_width:.6f}, {max_aisle_width:.6f}])."
        )
    if total_triangles > MAX_TRIANGLES_BUDGET:
        raise RuntimeError(
            f"Total triangles {total_triangles} exceeds budget {MAX_TRIANGLES_BUDGET}."
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path))

    # Reopen saved .blend to confirm datablocks persisted cleanly.
    bpy.ops.wm.open_mainfile(filepath=str(output_path))
    reopened_col = bpy.data.collections.get(COLLECTION_NAME)
    expected_mats = [name for name, _ in MATERIAL_DEFS]
    missing_mats = [name for name in expected_mats if bpy.data.materials.get(name) is None]
    expected_objs = [f"tiers-{sector}" for sector, _ in SECTORS]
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
        "tile_t": CONCRETE_TILE_T,
        "total_vertices": total_vertices,
        "total_polygons": total_polygons,
        "total_triangles": total_triangles,
        "triangle_budget": MAX_TRIANGLES_BUDGET,
        "total_faces_by_material": total_faces_by_material,
        "aisle_count": 16,
        "aisle_width_range": [round(min_aisle_width, 6), round(max_aisle_width, 6)],
        "objects": object_metrics,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
