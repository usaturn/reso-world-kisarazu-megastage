"""Generate the circular stanchion and velvet rope barrier in Blender for Kisarazu MegaStage.

Builds two mesh objects in collection `RopeBarrier`:
  - `RopeBarrierPosts`: 83 chrome stanchions around r = 27.0 m (phi = 187..173 deg clockwise,
    leaving a south gap for the stage ramp), material `StanchionChrome`.
  - `RopeBarrierRopes`: 82 catenary-like parabolic rope tubes connecting adjacent posts
    (no rope across the south gap), material `BarrierRope`.

Usage via ResoLoop CLI:
    resoloop blender run blender/rope_barrier.py \\
        --arg=--output --arg=blender/local/rope-barrier.blend \\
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


COLLECTION_NAME = "RopeBarrier"
POSTS_OBJECT_NAME = "RopeBarrierPosts"
ROPES_OBJECT_NAME = "RopeBarrierRopes"

POST_MATERIAL_NAME = "StanchionChrome"
POST_MATERIAL_BASE_COLOR = (0.8, 0.8, 0.82, 1.0)
POST_MATERIAL_METALLIC = 1.0
POST_MATERIAL_ROUGHNESS = 0.15

ROPE_MATERIAL_NAME = "BarrierRope"
ROPE_MATERIAL_BASE_COLOR = (0.45, 0.04, 0.06, 1.0)
ROPE_MATERIAL_METALLIC = 0.0
ROPE_MATERIAL_ROUGHNESS = 0.7

# Circular layout parameters (phi measured from +Y North toward +X East).
BARRIER_RADIUS = 27.0
POST_COUNT = 83
PHI_START_DEG = 187.0
PHI_ARC_SPAN_DEG = 346.0

# Stanchion dimensions (metres).
BASE_RADIUS = 0.165  # diameter 0.33 m
BASE_HEIGHT = 0.04
BASE_BEVEL = 0.01
BASE_SIDES = 24

POLE_RADIUS = 0.025  # diameter 0.05 m
POLE_Z_MIN = 0.04
POLE_Z_MAX = 0.95
POLE_SIDES = 12

FINIAL_RADIUS = 0.04  # diameter 0.08 m
FINIAL_CENTER_Z = 0.97  # top at z = 1.01 m
FINIAL_LON_SEGMENTS = 12
FINIAL_LAT_RINGS = 6

MAX_TRIS_PER_POST = 300

# Rope dimensions (metres).
ROPE_END_Z = 0.92
ROPE_SAG = 0.12
ROPE_RADIUS = 0.0175  # diameter 0.035 m
ROPE_SIDES = 6
ROPE_SEGMENTS = 10

# South ramp clearance exclusion zone (Blender coordinates).
EXCLUSION_X_MIN = -3.0
EXCLUSION_X_MAX = 3.0
EXCLUSION_Y_MIN = -36.25
EXCLUSION_Y_MAX = -24.95


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        script_args = argv[argv.index("--") + 1 :]
    else:
        script_args = []

    parser = argparse.ArgumentParser(
        description="Generate circular stanchions and ropes barrier (.blend)."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output .blend file.",
    )
    return parser.parse_args(script_args)


def create_principled_material(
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


def is_in_exclusion_zone(x: float, y: float) -> bool:
    return (
        EXCLUSION_X_MIN <= x <= EXCLUSION_X_MAX
        and EXCLUSION_Y_MIN <= y <= EXCLUSION_Y_MAX
    )


def post_angles_deg() -> list[float]:
    step_deg = PHI_ARC_SPAN_DEG / (POST_COUNT - 1)
    return [(PHI_START_DEG + j * step_deg) % 360.0 for j in range(POST_COUNT)]


def polar_xy(radius: float, phi_deg: float) -> tuple[float, float]:
    phi_rad = math.radians(phi_deg)
    return radius * math.sin(phi_rad), radius * math.cos(phi_rad)


def add_stanchion(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    cx: float,
    cy: float,
    normal_failures: list[str],
    base_vert_collector: list[bmesh.types.BMVert],
) -> None:
    """Add one stanchion (beveled disc base, vertical pole, UV sphere finial) at (cx, cy)."""
    # 1. Beveled circular base: z=0..0.03 (r=0.165), bevel z=0.03..0.04 (r=0.165->0.155).
    r_outer = BASE_RADIUS
    r_top = BASE_RADIUS - BASE_BEVEL
    z0 = 0.0
    z1 = BASE_HEIGHT - BASE_BEVEL
    z2 = BASE_HEIGHT

    ring_bot: list[bmesh.types.BMVert] = []
    ring_mid: list[bmesh.types.BMVert] = []
    ring_top: list[bmesh.types.BMVert] = []

    for i in range(BASE_SIDES):
        theta = 2.0 * math.pi * i / BASE_SIDES
        ct, st = math.cos(theta), math.sin(theta)
        vb = bm.verts.new((cx + r_outer * ct, cy + r_outer * st, z0))
        vm = bm.verts.new((cx + r_outer * ct, cy + r_outer * st, z1))
        vt = bm.verts.new((cx + r_top * ct, cy + r_top * st, z2))
        ring_bot.append(vb)
        ring_mid.append(vm)
        ring_top.append(vt)
        base_vert_collector.extend((vb, vm, vt))

    v_bot_center = bm.verts.new((cx, cy, z0))
    v_top_center = bm.verts.new((cx, cy, z2))
    base_vert_collector.extend((v_bot_center, v_top_center))

    for i in range(BASE_SIDES):
        i_next = (i + 1) % BASE_SIDES
        u0 = i / BASE_SIDES
        u1 = (i + 1) / BASE_SIDES

        # Outer vertical side (CCW from outside -> outward normal)
        f_side = bm.faces.new((ring_bot[i], ring_bot[i_next], ring_mid[i_next], ring_mid[i]))
        f_side.smooth = True
        f_side.normal_update()
        out_side = f_side.calc_center_median() - Vector((cx, cy, 0.5 * (z0 + z1)))
        if f_side.normal.dot(out_side) <= 0.0:
            normal_failures.append(f"base side inward at ({cx:.3f}, {cy:.3f})")
        for loop, uv in zip(f_side.loops, ((u0, 0.0), (u1, 0.0), (u1, 0.35), (u0, 0.35))):
            loop[uv_layer].uv = uv

        # Top chamfer (bevel)
        f_bev = bm.faces.new((ring_mid[i], ring_mid[i_next], ring_top[i_next], ring_top[i]))
        f_bev.smooth = True
        f_bev.normal_update()
        out_bev = f_bev.calc_center_median() - Vector((cx, cy, z1))
        if f_bev.normal.dot(out_bev) <= 0.0:
            normal_failures.append(f"base bevel inward at ({cx:.3f}, {cy:.3f})")
        for loop, uv in zip(f_bev.loops, ((u0, 0.35), (u1, 0.35), (u1, 0.5), (u0, 0.5))):
            loop[uv_layer].uv = uv

        # Flat top disc (fan from center, normal +Z)
        f_top = bm.faces.new((v_top_center, ring_top[i], ring_top[i_next]))
        f_top.smooth = False
        f_top.normal_update()
        if f_top.normal.z <= 0.9:
            normal_failures.append(f"base top inward at ({cx:.3f}, {cy:.3f})")
        t0 = 2.0 * math.pi * i / BASE_SIDES
        t1 = 2.0 * math.pi * (i + 1) / BASE_SIDES
        for loop, uv in zip(
            f_top.loops,
            (
                (0.5, 0.5),
                (0.5 + 0.45 * math.cos(t0), 0.5 + 0.45 * math.sin(t0)),
                (0.5 + 0.45 * math.cos(t1), 0.5 + 0.45 * math.sin(t1)),
            ),
        ):
            loop[uv_layer].uv = uv

        # Flat bottom disc (fan from center, normal -Z)
        f_bot = bm.faces.new((v_bot_center, ring_bot[i_next], ring_bot[i]))
        f_bot.smooth = False
        f_bot.normal_update()
        if f_bot.normal.z >= -0.9:
            normal_failures.append(f"base bottom inward at ({cx:.3f}, {cy:.3f})")
        for loop, uv in zip(
            f_bot.loops,
            (
                (0.5, 0.5),
                (0.5 + 0.45 * math.cos(t1), 0.5 + 0.45 * math.sin(t1)),
                (0.5 + 0.45 * math.cos(t0), 0.5 + 0.45 * math.sin(t0)),
            ),
        ):
            loop[uv_layer].uv = uv

    # 2. Vertical pole: diameter 0.05 m, z = 0.04..0.95, 12 sides, smooth.
    pole_bot: list[bmesh.types.BMVert] = []
    pole_top: list[bmesh.types.BMVert] = []
    for i in range(POLE_SIDES):
        theta = 2.0 * math.pi * i / POLE_SIDES
        ct, st = math.cos(theta), math.sin(theta)
        pole_bot.append(bm.verts.new((cx + POLE_RADIUS * ct, cy + POLE_RADIUS * st, POLE_Z_MIN)))
        pole_top.append(bm.verts.new((cx + POLE_RADIUS * ct, cy + POLE_RADIUS * st, POLE_Z_MAX)))

    for i in range(POLE_SIDES):
        i_next = (i + 1) % POLE_SIDES
        u0 = i / POLE_SIDES
        u1 = (i + 1) / POLE_SIDES
        f_pole = bm.faces.new((pole_bot[i], pole_bot[i_next], pole_top[i_next], pole_top[i]))
        f_pole.smooth = True
        f_pole.normal_update()
        out_pole = f_pole.calc_center_median() - Vector((cx, cy, 0.5 * (POLE_Z_MIN + POLE_Z_MAX)))
        if f_pole.normal.dot(out_pole) <= 0.0:
            normal_failures.append(f"pole face inward at ({cx:.3f}, {cy:.3f})")
        for loop, uv in zip(f_pole.loops, ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))):
            loop[uv_layer].uv = uv

    # 3. Top finial sphere: diameter 0.08 m, center z = 0.97, 12 x 6 UV sphere, smooth.
    sphere_center = Vector((cx, cy, FINIAL_CENTER_Z))
    v_south = bm.verts.new((cx, cy, FINIAL_CENTER_Z - FINIAL_RADIUS))
    v_north = bm.verts.new((cx, cy, FINIAL_CENTER_Z + FINIAL_RADIUS))

    lat_rings: list[list[bmesh.types.BMVert]] = []
    for r_idx in range(1, FINIAL_LAT_RINGS):
        # Elevation angle from -pi/2 (south pole) to +pi/2 (north pole)
        elev = -0.5 * math.pi + math.pi * (r_idx / FINIAL_LAT_RINGS)
        ring_r = FINIAL_RADIUS * math.cos(elev)
        ring_z = FINIAL_CENTER_Z + FINIAL_RADIUS * math.sin(elev)
        ring: list[bmesh.types.BMVert] = []
        for s_idx in range(FINIAL_LON_SEGMENTS):
            theta = 2.0 * math.pi * s_idx / FINIAL_LON_SEGMENTS
            ring.append(
                bm.verts.new((cx + ring_r * math.cos(theta), cy + ring_r * math.sin(theta), ring_z))
            )
        lat_rings.append(ring)

    # South cap triangles
    first_ring = lat_rings[0]
    v_cap_s = 1.0 / FINIAL_LAT_RINGS
    for s_idx in range(FINIAL_LON_SEGMENTS):
        s_next = (s_idx + 1) % FINIAL_LON_SEGMENTS
        u0 = s_idx / FINIAL_LON_SEGMENTS
        u1 = (s_idx + 1) / FINIAL_LON_SEGMENTS
        f = bm.faces.new((v_south, first_ring[s_next], first_ring[s_idx]))
        f.smooth = True
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - sphere_center) <= 0.0:
            normal_failures.append(f"finial south cap inward at ({cx:.3f}, {cy:.3f})")
        for loop, uv in zip(f.loops, ((0.5 * (u0 + u1), 0.0), (u1, v_cap_s), (u0, v_cap_s))):
            loop[uv_layer].uv = uv

    # Middle quad bands
    for band_idx in range(len(lat_rings) - 1):
        r_lo = lat_rings[band_idx]
        r_hi = lat_rings[band_idx + 1]
        v_lo = (band_idx + 1) / FINIAL_LAT_RINGS
        v_hi = (band_idx + 2) / FINIAL_LAT_RINGS
        for s_idx in range(FINIAL_LON_SEGMENTS):
            s_next = (s_idx + 1) % FINIAL_LON_SEGMENTS
            u0 = s_idx / FINIAL_LON_SEGMENTS
            u1 = (s_idx + 1) / FINIAL_LON_SEGMENTS
            f = bm.faces.new((r_lo[s_idx], r_lo[s_next], r_hi[s_next], r_hi[s_idx]))
            f.smooth = True
            f.normal_update()
            if f.normal.dot(f.calc_center_median() - sphere_center) <= 0.0:
                normal_failures.append(f"finial band inward at ({cx:.3f}, {cy:.3f})")
            for loop, uv in zip(f.loops, ((u0, v_lo), (u1, v_lo), (u1, v_hi), (u0, v_hi))):
                loop[uv_layer].uv = uv

    # North cap triangles
    last_ring = lat_rings[-1]
    v_cap_n = (FINIAL_LAT_RINGS - 1) / FINIAL_LAT_RINGS
    for s_idx in range(FINIAL_LON_SEGMENTS):
        s_next = (s_idx + 1) % FINIAL_LON_SEGMENTS
        u0 = s_idx / FINIAL_LON_SEGMENTS
        u1 = (s_idx + 1) / FINIAL_LON_SEGMENTS
        f = bm.faces.new((last_ring[s_idx], last_ring[s_next], v_north))
        f.smooth = True
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - sphere_center) <= 0.0:
            normal_failures.append(f"finial north cap inward at ({cx:.3f}, {cy:.3f})")
        for loop, uv in zip(f.loops, ((u0, v_cap_n), (u1, v_cap_n), (0.5 * (u0 + u1), 1.0))):
            loop[uv_layer].uv = uv


def add_rope_span(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    p0_xy: tuple[float, float],
    p1_xy: tuple[float, float],
    normal_failures: list[str],
) -> None:
    """Add one smooth 6-sided parabolic sagging rope tube between two post centrelines."""
    dx = p1_xy[0] - p0_xy[0]
    dy = p1_xy[1] - p0_xy[1]
    span_horiz = math.hypot(dx, dy)
    if span_horiz <= 1e-6:
        raise ValueError(f"Degenerate rope span between {p0_xy} and {p1_xy}.")

    # Horizontal unit vector perpendicular to the chord in the XY plane.
    side = Vector((-dy / span_horiz, dx / span_horiz, 0.0))

    centers: list[Vector] = []
    rings: list[list[bmesh.types.BMVert]] = []

    for seg in range(ROPE_SEGMENTS + 1):
        t = seg / ROPE_SEGMENTS
        # z(t) = ROPE_END_Z - ROPE_SAG * (1 - (2t - 1)^2)
        u = 2.0 * t - 1.0
        z = ROPE_END_Z - ROPE_SAG * (1.0 - u * u)
        dz_dt = 4.0 * ROPE_SAG * u

        center = Vector((p0_xy[0] + dx * t, p0_xy[1] + dy * t, z))
        tangent = Vector((dx, dy, dz_dt)).normalized()
        # Right-handed frame: (side, up_local, tangent) -> side x up_local == tangent.
        up_local = tangent.cross(side).normalized()
        if side.cross(up_local).dot(tangent) <= 0.999:
            raise RuntimeError("Rope cross-section frame is not right-handed.")

        centers.append(center)
        ring: list[bmesh.types.BMVert] = []
        for k in range(ROPE_SIDES):
            theta = 2.0 * math.pi * k / ROPE_SIDES
            offset = (math.cos(theta) * side + math.sin(theta) * up_local) * ROPE_RADIUS
            ring.append(bm.verts.new(center + offset))
        rings.append(ring)

    for seg in range(ROPE_SEGMENTS):
        ring0 = rings[seg]
        ring1 = rings[seg + 1]
        c0 = centers[seg]
        c1 = centers[seg + 1]
        seg_axis = (c1 - c0).normalized()
        v_lo = seg / ROPE_SEGMENTS
        v_hi = (seg + 1) / ROPE_SEGMENTS

        for k in range(ROPE_SIDES):
            k_next = (k + 1) % ROPE_SIDES
            v00 = ring0[k]
            v01 = ring0[k_next]
            v11 = ring1[k_next]
            v10 = ring1[k]

            f = bm.faces.new((v00, v01, v11, v10))
            f.smooth = True
            f.normal_update()
            fc = f.calc_center_median()
            proj = c0 + seg_axis * (fc - c0).dot(seg_axis)
            outward = fc - proj
            if f.normal.dot(outward) <= 0.0:
                normal_failures.append(f"rope face inward at {tuple(round(c, 4) for c in fc)}")

            u0 = k / ROPE_SIDES
            u1 = (k + 1) / ROPE_SIDES
            for loop, uv in zip(f.loops, ((u0, v_lo), (u1, v_lo), (u1, v_hi), (u0, v_hi))):
                loop[uv_layer].uv = uv


def build_meshes() -> tuple[
    bpy.types.Mesh,
    bpy.types.Mesh,
    list[float],
    list[int],
]:
    angles = post_angles_deg()
    post_xys = [polar_xy(BARRIER_RADIUS, phi) for phi in angles]

    normal_failures: list[str] = []

    # Build posts mesh.
    bm_posts = bmesh.new()
    uv_posts = bm_posts.loops.layers.uv.new("UVMap")
    base_bmverts: list[bmesh.types.BMVert] = []

    for cx, cy in post_xys:
        add_stanchion(bm_posts, uv_posts, cx, cy, normal_failures, base_bmverts)

    bm_posts.verts.index_update()
    base_vert_indices = [v.index for v in base_bmverts]

    posts_mesh = bpy.data.meshes.new(name=f"{POSTS_OBJECT_NAME}_Mesh")
    bm_posts.to_mesh(posts_mesh)
    bm_posts.free()
    posts_mesh.uv_layers.active_index = 0
    if posts_mesh.uv_layers:
        posts_mesh.uv_layers[0].active = True
        posts_mesh.uv_layers[0].active_render = True
    posts_mesh.update()

    # Build ropes mesh (82 spans between adjacent posts; no rope across the south gap).
    bm_ropes = bmesh.new()
    uv_ropes = bm_ropes.loops.layers.uv.new("UVMap")
    for j in range(POST_COUNT - 1):
        add_rope_span(bm_ropes, uv_ropes, post_xys[j], post_xys[j + 1], normal_failures)

    ropes_mesh = bpy.data.meshes.new(name=f"{ROPES_OBJECT_NAME}_Mesh")
    bm_ropes.to_mesh(ropes_mesh)
    bm_ropes.free()
    ropes_mesh.uv_layers.active_index = 0
    if ropes_mesh.uv_layers:
        ropes_mesh.uv_layers[0].active = True
        ropes_mesh.uv_layers[0].active_render = True
    ropes_mesh.update()

    if normal_failures:
        raise RuntimeError(
            f"Found {len(normal_failures)} inward-facing polygons; first: {normal_failures[0]}"
        )

    return posts_mesh, ropes_mesh, angles, base_vert_indices


def inspect_object(obj: bpy.types.Object) -> dict[str, object]:
    mesh = obj.data
    mat_w = obj.matrix_world
    mesh.calc_loop_triangles()

    zs: list[float] = []
    rs: list[float] = []
    exclusion_verts = 0

    for vert in mesh.vertices:
        co = mat_w @ vert.co
        x, y, z = float(co.x), float(co.y), float(co.z)
        zs.append(z)
        rs.append(math.hypot(x, y))
        if is_in_exclusion_zone(x, y):
            exclusion_verts += 1

    uv_layer = mesh.uv_layers.active
    if uv_layer is None:
        raise RuntimeError(f"{obj.name}: missing active UV layer.")

    uv_out = sum(
        1
        for d in uv_layer.data
        if d.uv.x < -1e-6 or d.uv.x > 1.0 + 1e-6 or d.uv.y < -1e-6 or d.uv.y > 1.0 + 1e-6
    )
    if uv_out > 0:
        raise RuntimeError(f"{obj.name}: {uv_out} UV coordinates outside [0, 1].")

    smooth_polys = sum(1 for p in mesh.polygons if p.use_smooth)
    flat_polys = len(mesh.polygons) - smooth_polys

    return {
        "object": obj.name,
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles": len(mesh.loop_triangles),
        "smooth_polygons": smooth_polys,
        "flat_polygons": flat_polys,
        "z_min": round(min(zs), 6),
        "z_max": round(max(zs), 6),
        "r_min": round(min(rs), 6),
        "r_max": round(max(rs), 6),
        "exclusion_zone_vertices": exclusion_verts,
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

    post_mat = create_principled_material(
        POST_MATERIAL_NAME,
        POST_MATERIAL_BASE_COLOR,
        POST_MATERIAL_METALLIC,
        POST_MATERIAL_ROUGHNESS,
    )
    rope_mat = create_principled_material(
        ROPE_MATERIAL_NAME,
        ROPE_MATERIAL_BASE_COLOR,
        ROPE_MATERIAL_METALLIC,
        ROPE_MATERIAL_ROUGHNESS,
    )

    posts_mesh, ropes_mesh, angles, base_vert_indices = build_meshes()
    posts_mesh.materials.append(post_mat)
    ropes_mesh.materials.append(rope_mat)

    posts_obj = bpy.data.objects.new(POSTS_OBJECT_NAME, posts_mesh)
    collection.objects.link(posts_obj)
    posts_obj.location = (0.0, 0.0, 0.0)
    posts_obj.rotation_euler = (0.0, 0.0, 0.0)
    posts_obj.scale = (1.0, 1.0, 1.0)

    ropes_obj = bpy.data.objects.new(ROPES_OBJECT_NAME, ropes_mesh)
    collection.objects.link(ropes_obj)
    ropes_obj.location = (0.0, 0.0, 0.0)
    ropes_obj.rotation_euler = (0.0, 0.0, 0.0)
    ropes_obj.scale = (1.0, 1.0, 1.0)

    bpy.context.view_layer.update()

    posts_metrics = inspect_object(posts_obj)
    ropes_metrics = inspect_object(ropes_obj)

    # Check post triangle budget per stanchion.
    tris_per_post = int(posts_metrics["triangles"]) / POST_COUNT
    if tris_per_post > MAX_TRIS_PER_POST:
        raise RuntimeError(
            f"Triangles per post {tris_per_post:.2f} exceeds {MAX_TRIS_PER_POST}."
        )

    # Measure base vertex horizontal radius range directly.
    mat_w_posts = posts_obj.matrix_world
    base_rs = [
        math.hypot(float((mat_w_posts @ posts_mesh.vertices[idx].co).x),
                   float((mat_w_posts @ posts_mesh.vertices[idx].co).y))
        for idx in base_vert_indices
    ]
    base_r_min = min(base_rs)
    base_r_max = max(base_rs)
    expected_base_r_min = BARRIER_RADIUS - BASE_RADIUS  # 26.835
    expected_base_r_max = BARRIER_RADIUS + BASE_RADIUS  # 27.165
    if abs(base_r_min - expected_base_r_min) > 1e-3 or abs(base_r_max - expected_base_r_max) > 1e-3:
        raise RuntimeError(
            f"Base vertex horizontal radius [{base_r_min:.6f}, {base_r_max:.6f}] "
            f"does not match expected [{expected_base_r_min:.3f}, {expected_base_r_max:.3f}]."
        )

    total_z_min = min(float(posts_metrics["z_min"]), float(ropes_metrics["z_min"]))
    total_z_max = max(float(posts_metrics["z_max"]), float(ropes_metrics["z_max"]))
    if abs(total_z_min - 0.0) > 1e-5 or abs(total_z_max - (FINIAL_CENTER_Z + FINIAL_RADIUS)) > 1e-4:
        raise RuntimeError(f"Unexpected z range [{total_z_min:.6f}, {total_z_max:.6f}].")

    total_exclusion_verts = int(posts_metrics["exclusion_zone_vertices"]) + int(
        ropes_metrics["exclusion_zone_vertices"]
    )
    if total_exclusion_verts > 0:
        raise RuntimeError(
            f"Found {total_exclusion_verts} vertices inside south ramp exclusion zone."
        )

    step_deg = PHI_ARC_SPAN_DEG / (POST_COUNT - 1)
    arc_spacing_m = BARRIER_RADIUS * math.radians(step_deg)
    first_x, first_y = polar_xy(BARRIER_RADIUS, angles[0])
    last_x, last_y = polar_xy(BARRIER_RADIUS, angles[-1])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path))

    # Reopen saved .blend to confirm datablocks persisted cleanly.
    bpy.ops.wm.open_mainfile(filepath=str(output_path))
    if bpy.data.collections.get(COLLECTION_NAME) is None:
        raise RuntimeError(f"Reopened .blend is missing collection {COLLECTION_NAME}.")
    for obj_name in (POSTS_OBJECT_NAME, ROPES_OBJECT_NAME):
        if bpy.data.objects.get(obj_name) is None:
            raise RuntimeError(f"Reopened .blend is missing object {obj_name}.")
    for mat_name in (POST_MATERIAL_NAME, ROPE_MATERIAL_NAME):
        if bpy.data.materials.get(mat_name) is None:
            raise RuntimeError(f"Reopened .blend is missing material {mat_name}.")

    summary = {
        "output": str(output_path),
        "collection": COLLECTION_NAME,
        "materials": [m.name for m in bpy.data.materials],
        "posts_count": POST_COUNT,
        "ropes_count": POST_COUNT - 1,
        "triangles_per_post": round(tris_per_post, 2),
        "totals": {
            "vertices": int(posts_metrics["vertices"]) + int(ropes_metrics["vertices"]),
            "polygons": int(posts_metrics["polygons"]) + int(ropes_metrics["polygons"]),
            "triangles": int(posts_metrics["triangles"]) + int(ropes_metrics["triangles"]),
            "z_min": round(total_z_min, 6),
            "z_max": round(total_z_max, 6),
            "exclusion_zone_vertices": total_exclusion_verts,
        },
        "base_horizontal_radius_m": {
            "min": round(base_r_min, 6),
            "max": round(base_r_max, 6),
        },
        "post_angles_deg": {
            "first": round(angles[0], 6),
            "last": round(angles[-1], 6),
            "step_deg": round(step_deg, 6),
            "adjacent_arc_length_m": round(arc_spacing_m, 6),
            "first_xy": [round(first_x, 6), round(first_y, 6)],
            "last_xy": [round(last_x, 6), round(last_y, 6)],
        },
        "objects": {
            POSTS_OBJECT_NAME: posts_metrics,
            ROPES_OBJECT_NAME: ropes_metrics,
        },
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
