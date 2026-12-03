"""Generate drum riser, music stand, and cable coil meshes in Blender for Kisarazu MegaStage.

Supports three `--part` targets, each building a single `.blend` with its dedicated
collection, constant-color opaque Principled BSDF placeholder materials (swapped by name
downstream via `scripts/bundle_fragment.py`), active `UVMap` layer, and post-save
reopen/geometry verification:

1. `band-riser` (collection `BandRiser`):
   Circular drum riser (radius 3.0 m, height 0.5 m) with top disk (`RiserTop`),
   cylindrical side (`RiserSide`, z 0..0.47), top glow band (`RiserGlow`, z 0.47..0.50),
   south step (`RiserStep`, x -0.6..+0.6, y -3.5..-2.9, z 0..0.25), and step front glow
   band (`RiserStepGlow`, y -3.5, z 0.22..0.25). UVs use 1 unit = 1 m.
2. `music-stand` (collection `MusicStand`):
   Single-object metal music stand (`MusicStand`) facing +Y (reader side), bottom center
   at origin (z = 0), tripod legs, vertical pole, tilted desk plate (20 deg back), bottom
   ledge, and rear clamp box.
3. `cable-coil` (collection `CableCoil`):
   Single-object coiled stage cable (`CableCoil`) resting at z = 0, three offset loops
   (major radius 0.18 m, minor radius 0.008 m) plus a 0.6 m straight lead toward +X.

Rebuild commands (from studio worktree root):
    # 1. Drum riser (band-riser-v1)
    resoloop blender run blender/band_props.py \
        --arg=--part --arg=band-riser \
        --arg=--output --arg=blender/local/band-riser-v1.blend \
        --json
    resoloop blender export blender/local/band-riser-v1.blend \
        --output content/megastage/bundles/band-riser-v1 \
        --name BandRiser --parent KisarazuMegaStage --collection BandRiser --json
    resoloop validate content/megastage/bundles/band-riser-v1/model.apply.json --json
    uv run --no-project python scripts/bundle_fragment.py \
        content/megastage/bundles/band-riser-v1 --prefix band-riser --prototype \
        --material RiserTop=stage-floor-mat \
        --material RiserSide=stage-base-mat \
        --material RiserGlow=tier-glow-mat \
        --relative-report

    # 2. Music stand (music-stand-v1)
    resoloop blender run blender/band_props.py \
        --arg=--part --arg=music-stand \
        --arg=--output --arg=blender/local/music-stand-v1.blend \
        --json
    resoloop blender export blender/local/music-stand-v1.blend \
        --output content/megastage/bundles/music-stand-v1 \
        --name MusicStand --parent KisarazuMegaStage --collection MusicStand --json
    resoloop validate content/megastage/bundles/music-stand-v1/model.apply.json --json
    uv run --no-project python scripts/bundle_fragment.py \
        content/megastage/bundles/music-stand-v1 --prefix music-stand --prototype \
        --material BandMetal=band-metal-mat \
        --relative-report

    # 3. Cable coil (cable-coil-v1)
    resoloop blender run blender/band_props.py \
        --arg=--part --arg=cable-coil \
        --arg=--output --arg=blender/local/cable-coil-v1.blend \
        --json
    resoloop blender export blender/local/cable-coil-v1.blend \
        --output content/megastage/bundles/cable-coil-v1 \
        --name CableCoil --parent KisarazuMegaStage --collection CableCoil --json
    resoloop validate content/megastage/bundles/cable-coil-v1/model.apply.json --json
    uv run --no-project python scripts/bundle_fragment.py \
        content/megastage/bundles/cable-coil-v1 --prefix cable-coil --prototype \
        --material BandCable=band-cable-mat \
        --relative-report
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


UV_LAYER_NAME = "UVMap"

# ---------------------------------------------------------------------------
# Part 1: Drum riser constants (`band-riser`)
# ---------------------------------------------------------------------------
RISER_COLLECTION = "BandRiser"
RISER_RADIUS = 3.0
RISER_HEIGHT = 0.5
RISER_SIDE_TOP_Z = 0.47
RISER_SEGMENTS = 64
RISER_TILE_T = 2.0
RISER_TILE_N = round((2.0 * math.pi * RISER_RADIUS) / RISER_TILE_T)  # 9 -> u span 18.0

RISER_STEP_HALF_WIDTH = 0.6  # x in [-0.6, +0.6], width 1.2 m
RISER_STEP_Y_FRONT = -3.5
RISER_STEP_Y_BACK = -2.9
RISER_STEP_HEIGHT = 0.25
RISER_STEP_SIDE_TOP_Z = 0.22

MAT_RISER_TOP = "RiserTop"
MAT_RISER_SIDE = "RiserSide"
MAT_RISER_GLOW = "RiserGlow"
MAT_RISER_TOP_COLOR = (0.06, 0.06, 0.08, 1.0)
MAT_RISER_SIDE_COLOR = (0.16, 0.17, 0.20, 1.0)
MAT_RISER_GLOW_COLOR = (0.45, 0.82, 1.0, 1.0)

# ---------------------------------------------------------------------------
# Part 2: Music stand constants (`music-stand`)
# ---------------------------------------------------------------------------
STAND_COLLECTION = "MusicStand"
STAND_OBJECT = "MusicStand"
MAT_BAND_METAL = "BandMetal"
MAT_BAND_METAL_COLOR = (0.04, 0.04, 0.045, 1.0)

STAND_LEG_HUB_Z = 0.35
STAND_LEG_FOOT_RADIUS = 0.25
STAND_LEG_AZIMUTHS_DEG = (0.0, 120.0, 240.0)
STAND_LEG_THICKNESS = 0.012  # diameter 0.012 m -> radius 0.006 m
STAND_LEG_RADIUS = 0.5 * STAND_LEG_THICKNESS
STAND_LEG_SIDES = 6

STAND_POLE_RADIUS = 0.01
STAND_POLE_Z_MIN = 0.35
STAND_POLE_Z_MAX = 1.0
STAND_POLE_SIDES = 8

STAND_PLATE_WIDTH = 0.50
STAND_PLATE_HEIGHT = 0.35
STAND_PLATE_THICKNESS = 0.006
STAND_PLATE_TILT_DEG = 20.0  # tilted back toward -Y from vertical; front faces +Y/+Z
STAND_PLATE_PIVOT_Y = 0.025  # bottom edge center slightly forward so rear clamp aligns over pole
STAND_PLATE_PIVOT_Z = 1.0

STAND_LEDGE_WIDTH = 0.50
STAND_LEDGE_DEPTH = 0.04
STAND_LEDGE_HEIGHT = 0.03
STAND_LEDGE_WALL = 0.006

STAND_JOINT_WIDTH = 0.04
STAND_JOINT_DEPTH = 0.04
STAND_JOINT_HEIGHT = 0.06

STAND_MAX_TRIANGLES = 2000
STAND_MAX_Z_RANGE = (1.30, 1.40)
STAND_MAX_FOOTPRINT_RADIUS = 0.30

# ---------------------------------------------------------------------------
# Part 3: Cable coil constants (`cable-coil`)
# ---------------------------------------------------------------------------
CABLE_COLLECTION = "CableCoil"
CABLE_OBJECT = "CableCoil"
MAT_BAND_CABLE = "BandCable"
MAT_BAND_CABLE_COLOR = (0.025, 0.025, 0.03, 1.0)

CABLE_LOOP_RADIUS = 0.18
CABLE_TUBE_RADIUS = 0.008
CABLE_LOOP_CENTERS: tuple[tuple[float, float, float], ...] = (
    (0.0, 0.0, 0.008),
    (0.02, 0.015, 0.022),
    (-0.015, 0.02, 0.036),
)
CABLE_TAIL_START = (0.0, -CABLE_LOOP_RADIUS, 0.008)
CABLE_TAIL_LENGTH = 0.6
CABLE_LOOP_SEGMENTS = 48
CABLE_CROSS_SEGMENTS = 8
CABLE_TAIL_SEGMENTS = 4

CABLE_MAX_TRIANGLES = 4000
CABLE_MAX_Z = 0.06


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        script_args = argv[argv.index("--") + 1 :]
    else:
        script_args = []

    parser = argparse.ArgumentParser(
        description="Generate Kisarazu MegaStage backband prop meshes (.blend)."
    )
    parser.add_argument(
        "--part",
        required=True,
        choices=("band-riser", "music-stand", "cable-coil"),
        help="Which prop to generate.",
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
    metallic: float = 0.0,
    roughness: float = 0.85,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    if mat.node_tree is None:
        mat.use_nodes = True
    mat.diffuse_color = base_color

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


def polar_xy(radius: float, az_deg: float) -> tuple[float, float]:
    """Return Blender (x, y) for azimuth az_deg (0=+Y north, +90=+X east)."""
    rad = math.radians(az_deg)
    return radius * math.sin(rad), radius * math.cos(rad)


def cylinder_u(az_deg: float, n_tiles: int = RISER_TILE_N, tile_t: float = RISER_TILE_T) -> float:
    """Cylindrical UV u-coordinate in metres, scaled so 360 deg = N * T."""
    return (az_deg / 360.0) * n_tiles * tile_t


def add_flat_face_with_uv(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    coords: tuple[tuple[float, float, float], ...],
    uvs: tuple[tuple[float, float], ...],
    material_index: int = 0,
) -> None:
    """Add an unshared flat polygon face with explicit per-loop UVs."""
    verts = [bm.verts.new(p) for p in coords]
    face = bm.faces.new(verts)
    face.smooth = False
    face.material_index = material_index
    for loop, uv in zip(face.loops, uvs):
        loop[uv_layer].uv = uv


def add_oriented_box(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    origin: Vector,
    axis_x: Vector,
    axis_y: Vector,
    axis_z: Vector,
    x_bounds: tuple[float, float],
    y_bounds: tuple[float, float],
    z_bounds: tuple[float, float],
    material_index: int = 0,
) -> None:
    """Add a closed oriented box with outward normals and metric planar UVs.

    `(axis_x, axis_y, axis_z)` must be a right-handed orthonormal basis.
    """
    x0, x1 = x_bounds
    y0, y1 = y_bounds
    z0, z1 = z_bounds

    def pt(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        v = origin + axis_x * lx + axis_y * ly + axis_z * lz
        return (float(v.x), float(v.y), float(v.z))

    # 6 faces with outward-facing CCW winding in local right-handed frame.
    faces: tuple[tuple[tuple[float, float, float], ...], ...] = (
        # +Z top
        (pt(x0, y0, z1), pt(x1, y0, z1), pt(x1, y1, z1), pt(x0, y1, z1)),
        # -Z bottom
        (pt(x0, y1, z0), pt(x1, y1, z0), pt(x1, y0, z0), pt(x0, y0, z0)),
        # +Y front
        (pt(x1, y1, z0), pt(x0, y1, z0), pt(x0, y1, z1), pt(x1, y1, z1)),
        # -Y back
        (pt(x0, y0, z0), pt(x1, y0, z0), pt(x1, y0, z1), pt(x0, y0, z1)),
        # +X right
        (pt(x1, y0, z0), pt(x1, y1, z0), pt(x1, y1, z1), pt(x1, y0, z1)),
        # -X left
        (pt(x0, y1, z0), pt(x0, y0, z0), pt(x0, y0, z1), pt(x0, y1, z1)),
    )
    uv_sets: tuple[tuple[tuple[float, float], ...], ...] = (
        ((x0, y0), (x1, y0), (x1, y1), (x0, y1)),
        ((x0, y1), (x1, y1), (x1, y0), (x0, y0)),
        ((x1, z0), (x0, z0), (x0, z1), (x1, z1)),
        ((x0, z0), (x1, z0), (x1, z1), (x0, z1)),
        ((y0, z0), (y1, z0), (y1, z1), (y0, z1)),
        ((y1, z0), (y0, z0), (y0, z1), (y1, z1)),
    )
    for coords, uvs in zip(faces, uv_sets):
        add_flat_face_with_uv(bm, uv_layer, coords, uvs, material_index=material_index)


def add_tube_between_rings(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    rings: list[list[Vector]],
    u_coords: list[float],
    circumference: float,
    closed_u: bool = False,
    cap_start: bool = False,
    cap_end: bool = False,
    smooth_sides: bool = True,
    material_index: int = 0,
) -> None:
    """Build a tubular mesh from ordered cross-section rings with outward normals.

    Each ring has `m` points ordered CCW when viewed from the direction of increasing
    ring index (so `(ring[i][j], ring[i][j+1], ring[i+1][j+1], ring[i+1][j])` points
    outward).
    """
    n_rings = len(rings)
    m = len(rings[0])
    vert_rings = [[bm.verts.new((p.x, p.y, p.z)) for p in ring] for ring in rings]

    pair_count = n_rings if closed_u else n_rings - 1
    for i in range(pair_count):
        i_next = (i + 1) % n_rings
        u0 = u_coords[i]
        u1 = u_coords[i + 1]
        r0 = vert_rings[i]
        r1 = vert_rings[i_next]
        for j in range(m):
            j_next = (j + 1) % m
            v0 = (j / m) * circumference
            v1 = ((j + 1) / m) * circumference
            face = bm.faces.new((r0[j], r0[j_next], r1[j_next], r1[j]))
            face.smooth = smooth_sides
            face.material_index = material_index
            uvs = ((u0, v0), (u0, v1), (u1, v1), (u1, v0))
            for loop, uv in zip(face.loops, uvs):
                loop[uv_layer].uv = uv

    if cap_start:
        # Unshared flat cap facing backward (-u direction).
        cap_pts = list(reversed(rings[0]))
        center = sum(cap_pts, Vector((0.0, 0.0, 0.0))) / len(cap_pts)
        # Project cap onto local 2D plane for clean non-degenerate UV.
        ref_e1 = (cap_pts[0] - center).normalized()
        n_est = (cap_pts[1] - center).cross(cap_pts[0] - center).normalized()
        ref_e2 = n_est.cross(ref_e1).normalized()
        coords = tuple((p.x, p.y, p.z) for p in cap_pts)
        uvs = tuple((float((p - center).dot(ref_e1)), float((p - center).dot(ref_e2))) for p in cap_pts)
        add_flat_face_with_uv(bm, uv_layer, coords, uvs, material_index=material_index)

    if cap_end:
        # Unshared flat cap facing forward (+u direction).
        cap_pts = list(rings[-1])
        center = sum(cap_pts, Vector((0.0, 0.0, 0.0))) / len(cap_pts)
        ref_e1 = (cap_pts[0] - center).normalized()
        n_est = (cap_pts[0] - center).cross(cap_pts[1] - center).normalized()
        ref_e2 = n_est.cross(ref_e1).normalized()
        coords = tuple((p.x, p.y, p.z) for p in cap_pts)
        uvs = tuple((float((p - center).dot(ref_e1)), float((p - center).dot(ref_e2))) for p in cap_pts)
        add_flat_face_with_uv(bm, uv_layer, coords, uvs, material_index=material_index)


def finalize_mesh(name: str, bm: bmesh.types.BMesh) -> bpy.types.Mesh:
    mesh = bpy.data.meshes.new(name=name)
    bm.to_mesh(mesh)
    bm.free()
    if mesh.uv_layers:
        mesh.uv_layers.active_index = 0
        mesh.uv_layers[0].active = True
        mesh.uv_layers[0].active_render = True
    mesh.update()
    return mesh


def link_object(
    collection: bpy.types.Collection,
    name: str,
    mesh: bpy.types.Mesh,
    materials: tuple[bpy.types.Material, ...],
) -> bpy.types.Object:
    for mat in materials:
        mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.location = (0.0, 0.0, 0.0)
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = (1.0, 1.0, 1.0)
    return obj


def mesh_material_face_counts(mesh: bpy.types.Mesh) -> dict[str, int]:
    mat_names = [m.name for m in mesh.materials]
    counts: dict[str, int] = {name: 0 for name in mat_names}
    for poly in mesh.polygons:
        counts[mat_names[poly.material_index]] += 1
    return counts


def mesh_triangle_count(mesh: bpy.types.Mesh) -> int:
    return sum(len(poly.vertices) - 2 for poly in mesh.polygons)


# ===========================================================================
# Part 1: Band Riser (`band-riser`)
# ===========================================================================
def build_riser_top_mesh() -> bpy.types.Mesh:
    """Radius 3.0 m disk at z = 0.5, +Z normal, horizontal UV (u=x, v=y)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new(UV_LAYER_NAME)
    step_deg = 360.0 / RISER_SEGMENTS
    center = (0.0, 0.0, RISER_HEIGHT)

    for k in range(RISER_SEGMENTS):
        az0 = (k % RISER_SEGMENTS) * step_deg
        az1 = ((k + 1) % RISER_SEGMENTS) * step_deg
        x0, y0 = polar_xy(RISER_RADIUS, az0)
        x1, y1 = polar_xy(RISER_RADIUS, az1)
        p0 = (x0, y0, RISER_HEIGHT)
        p1 = (x1, y1, RISER_HEIGHT)
        # az runs CW from +Y to +X, so (center, p1, p0) has +Z normal.
        add_flat_face_with_uv(
            bm,
            uv_layer,
            (center, p1, p0),
            ((0.0, 0.0), (x1, y1), (x0, y0)),
        )

    return finalize_mesh("RiserTop_Mesh", bm)


def build_riser_cylinder_mesh(
    mesh_name: str,
    z_bottom: float,
    z_top: float,
) -> bpy.types.Mesh:
    """Outward cylindrical wall of radius 3.0 m from z_bottom to z_top."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new(UV_LAYER_NAME)
    step_deg = 360.0 / RISER_SEGMENTS

    for k in range(RISER_SEGMENTS):
        az0_pos = (k % RISER_SEGMENTS) * step_deg
        az1_pos = ((k + 1) % RISER_SEGMENTS) * step_deg
        az0_uv = k * step_deg
        az1_uv = (k + 1) * step_deg

        x0, y0 = polar_xy(RISER_RADIUS, az0_pos)
        x1, y1 = polar_xy(RISER_RADIUS, az1_pos)
        u0 = cylinder_u(az0_uv)
        u1 = cylinder_u(az1_uv)

        add_flat_face_with_uv(
            bm,
            uv_layer,
            (
                (x0, y0, z_bottom),
                (x0, y0, z_top),
                (x1, y1, z_top),
                (x1, y1, z_bottom),
            ),
            ((u0, z_bottom), (u0, z_top), (u1, z_top), (u1, z_bottom)),
        )

    return finalize_mesh(mesh_name, bm)


def build_riser_step_mesh() -> bpy.types.Mesh:
    """South step: top (+Z, RiserTop), lower front (-Y, z 0..0.22, RiserSide), sides (±X, RiserSide)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new(UV_LAYER_NAME)

    x0, x1 = -RISER_STEP_HALF_WIDTH, RISER_STEP_HALF_WIDTH
    y0, y1 = RISER_STEP_Y_FRONT, RISER_STEP_Y_BACK
    z0, z_glow, z_top = 0.0, RISER_STEP_SIDE_TOP_Z, RISER_STEP_HEIGHT

    # Top face (+Z) -> material 0 (RiserTop), UV = (x, y)
    add_flat_face_with_uv(
        bm,
        uv_layer,
        ((x0, y0, z_top), (x1, y0, z_top), (x1, y1, z_top), (x0, y1, z_top)),
        ((x0, y0), (x1, y0), (x1, y1), (x0, y1)),
        material_index=0,
    )
    # Front face (-Y, z 0..0.22) -> material 1 (RiserSide), UV = (x, z)
    add_flat_face_with_uv(
        bm,
        uv_layer,
        ((x0, y0, z0), (x1, y0, z0), (x1, y0, z_glow), (x0, y0, z_glow)),
        ((x0, z0), (x1, z0), (x1, z_glow), (x0, z_glow)),
        material_index=1,
    )
    # East side (+X, z 0..0.25) -> material 1 (RiserSide), UV = (y, z)
    add_flat_face_with_uv(
        bm,
        uv_layer,
        ((x1, y0, z0), (x1, y1, z0), (x1, y1, z_top), (x1, y0, z_top)),
        ((y0, z0), (y1, z0), (y1, z_top), (y0, z_top)),
        material_index=1,
    )
    # West side (-X, z 0..0.25) -> material 1 (RiserSide), UV = (y, z)
    add_flat_face_with_uv(
        bm,
        uv_layer,
        ((x0, y1, z0), (x0, y0, z0), (x0, y0, z_top), (x0, y1, z_top)),
        ((y1, z0), (y0, z0), (y0, z_top), (y1, z_top)),
        material_index=1,
    )

    return finalize_mesh("RiserStep_Mesh", bm)


def build_riser_step_glow_mesh() -> bpy.types.Mesh:
    """South step front top glow strip (y = -3.5, z 0.22..0.25, -Y normal, UV = (x, z))."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new(UV_LAYER_NAME)

    x0, x1 = -RISER_STEP_HALF_WIDTH, RISER_STEP_HALF_WIDTH
    y0 = RISER_STEP_Y_FRONT
    z_bot, z_top = RISER_STEP_SIDE_TOP_Z, RISER_STEP_HEIGHT

    add_flat_face_with_uv(
        bm,
        uv_layer,
        ((x0, y0, z_bot), (x1, y0, z_bot), (x1, y0, z_top), (x0, y0, z_top)),
        ((x0, z_bot), (x1, z_bot), (x1, z_top), (x0, z_top)),
    )

    return finalize_mesh("RiserStepGlow_Mesh", bm)


def verify_riser_top(obj: bpy.types.Object) -> dict[str, object]:
    mesh = obj.data
    if len(mesh.uv_layers) != 1 or mesh.uv_layers[0].name != UV_LAYER_NAME:
        raise RuntimeError(f"{obj.name}: expected single UV layer '{UV_LAYER_NAME}'.")
    uv_data = mesh.uv_layers[0].data

    zs = [float(v.co.z) for v in mesh.vertices]
    radii = [math.hypot(v.co.x, v.co.y) for v in mesh.vertices]
    max_z_err = max(abs(z - RISER_HEIGHT) for z in zs)
    max_r = max(radii)
    if max_z_err > 1e-4:
        raise RuntimeError(f"{obj.name}: z deviates from {RISER_HEIGHT} by {max_z_err}.")
    if abs(max_r - RISER_RADIUS) > 1e-4:
        raise RuntimeError(f"{obj.name}: max radius {max_r} != {RISER_RADIUS}.")

    min_nz = float("inf")
    us: list[float] = []
    vs: list[float] = []
    max_uv_err = 0.0
    for poly in mesh.polygons:
        nz = float(poly.normal.z)
        min_nz = min(min_nz, nz)
        if nz <= 0.9999:
            raise RuntimeError(f"{obj.name}: face normal z={nz:.6f} not +Z.")
        for loop_idx in poly.loop_indices:
            vco = mesh.vertices[mesh.loops[loop_idx].vertex_index].co
            u, v = uv_data[loop_idx].uv
            us.append(float(u))
            vs.append(float(v))
            max_uv_err = max(max_uv_err, abs(float(u) - float(vco.x)), abs(float(v) - float(vco.y)))

    if max_uv_err > 1e-4:
        raise RuntimeError(f"{obj.name}: UV deviates from (x, y) by {max_uv_err}.")
    if abs(min(us) + RISER_RADIUS) > 1e-3 or abs(max(us) - RISER_RADIUS) > 1e-3:
        raise RuntimeError(f"{obj.name}: u range [{min(us)}, {max(us)}] != [-3, 3].")
    if abs(min(vs) + RISER_RADIUS) > 1e-3 or abs(max(vs) - RISER_RADIUS) > 1e-3:
        raise RuntimeError(f"{obj.name}: v range [{min(vs)}, {max(vs)}] != [-3, 3].")

    return {
        "object": obj.name,
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles": mesh_triangle_count(mesh),
        "faces_by_material": mesh_material_face_counts(mesh),
        "radius_range": [round(min(radii), 6), round(max_r, 6)],
        "z_range": [round(min(zs), 6), round(max(zs), 6)],
        "normal_z_min": round(min_nz, 6),
        "uv_u_range": [round(min(us), 6), round(max(us), 6)],
        "uv_v_range": [round(min(vs), 6), round(max(vs), 6)],
        "uv_xy_max_err": round(max_uv_err, 8),
    }


def verify_riser_cylinder(
    obj: bpy.types.Object,
    expected_z_min: float,
    expected_z_max: float,
) -> dict[str, object]:
    mesh = obj.data
    if len(mesh.uv_layers) != 1 or mesh.uv_layers[0].name != UV_LAYER_NAME:
        raise RuntimeError(f"{obj.name}: expected single UV layer '{UV_LAYER_NAME}'.")
    uv_data = mesh.uv_layers[0].data

    radii = [math.hypot(v.co.x, v.co.y) for v in mesh.vertices]
    zs = [float(v.co.z) for v in mesh.vertices]
    max_r_err = max(abs(r - RISER_RADIUS) for r in radii)
    if max_r_err > 1e-4:
        raise RuntimeError(f"{obj.name}: vertex radius deviates from {RISER_RADIUS} by {max_r_err}.")
    if abs(min(zs) - expected_z_min) > 1e-4 or abs(max(zs) - expected_z_max) > 1e-4:
        raise RuntimeError(
            f"{obj.name}: z range [{min(zs)}, {max(zs)}] != [{expected_z_min}, {expected_z_max}]."
        )

    min_outward_dot = float("inf")
    max_abs_nz = 0.0
    us: list[float] = []
    vs: list[float] = []
    max_v_err = 0.0

    for poly in mesh.polygons:
        n = poly.normal
        c = poly.center
        max_abs_nz = max(max_abs_nz, abs(float(n.z)))
        r_len = math.hypot(c.x, c.y)
        dot_val = float(n.x * c.x + n.y * c.y) / r_len if r_len > 0 else 0.0
        min_outward_dot = min(min_outward_dot, dot_val)
        if abs(float(n.z)) > 1e-4 or dot_val <= 0.99:
            raise RuntimeError(f"{obj.name}: face not outward vertical (dot={dot_val:.6f}, nz={n.z:.6f}).")
        for loop_idx in poly.loop_indices:
            vco = mesh.vertices[mesh.loops[loop_idx].vertex_index].co
            u, v = uv_data[loop_idx].uv
            us.append(float(u))
            vs.append(float(v))
            max_v_err = max(max_v_err, abs(float(v) - float(vco.z)))

    expected_u_span = RISER_TILE_N * RISER_TILE_T
    actual_u_span = max(us) - min(us)
    if abs(actual_u_span - expected_u_span) > 1e-3:
        raise RuntimeError(f"{obj.name}: u span {actual_u_span} != {expected_u_span}.")
    if max_v_err > 1e-4:
        raise RuntimeError(f"{obj.name}: v deviates from z by {max_v_err}.")

    return {
        "object": obj.name,
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles": mesh_triangle_count(mesh),
        "faces_by_material": mesh_material_face_counts(mesh),
        "radius_range": [round(min(radii), 6), round(max(radii), 6)],
        "radius_max_err": round(max_r_err, 8),
        "z_range": [round(min(zs), 6), round(max(zs), 6)],
        "outward_dot_min": round(min_outward_dot, 6),
        "normal_abs_z_max": round(max_abs_nz, 8),
        "tile_n": RISER_TILE_N,
        "tile_t": RISER_TILE_T,
        "uv_u_range": [round(min(us), 6), round(max(us), 6)],
        "uv_u_span": round(actual_u_span, 6),
        "uv_v_range": [round(min(vs), 6), round(max(vs), 6)],
        "uv_v_z_max_err": round(max_v_err, 8),
    }


def verify_riser_step(
    obj: bpy.types.Object,
    expected_y_range: tuple[float, float],
    expected_z_range: tuple[float, float],
    expect_only_front: bool = False,
) -> dict[str, object]:
    mesh = obj.data
    if len(mesh.uv_layers) != 1 or mesh.uv_layers[0].name != UV_LAYER_NAME:
        raise RuntimeError(f"{obj.name}: expected single UV layer '{UV_LAYER_NAME}'.")
    uv_data = mesh.uv_layers[0].data

    xs = [float(v.co.x) for v in mesh.vertices]
    ys = [float(v.co.y) for v in mesh.vertices]
    zs = [float(v.co.z) for v in mesh.vertices]

    if abs(min(xs) + RISER_STEP_HALF_WIDTH) > 1e-4 or abs(max(xs) - RISER_STEP_HALF_WIDTH) > 1e-4:
        raise RuntimeError(f"{obj.name}: x range [{min(xs)}, {max(xs)}] != [-0.6, 0.6].")
    if abs(min(ys) - expected_y_range[0]) > 1e-4 or abs(max(ys) - expected_y_range[1]) > 1e-4:
        raise RuntimeError(f"{obj.name}: y range [{min(ys)}, {max(ys)}] != {expected_y_range}.")
    if abs(min(zs) - expected_z_range[0]) > 1e-4 or abs(max(zs) - expected_z_range[1]) > 1e-4:
        raise RuntimeError(f"{obj.name}: z range [{min(zs)}, {max(zs)}] != {expected_z_range}.")

    max_uv_err = 0.0
    checked_normals: list[list[float]] = []
    for poly in mesh.polygons:
        n = poly.normal
        c = poly.center
        checked_normals.append([round(float(n.x), 4), round(float(n.y), 4), round(float(n.z), 4)])
        if expect_only_front:
            if float(n.y) > -0.9999:
                raise RuntimeError(f"{obj.name}: expected -Y normal, got {tuple(n)}.")
            for loop_idx in poly.loop_indices:
                vco = mesh.vertices[mesh.loops[loop_idx].vertex_index].co
                u, v = uv_data[loop_idx].uv
                max_uv_err = max(max_uv_err, abs(float(u) - float(vco.x)), abs(float(v) - float(vco.z)))
        else:
            if abs(float(c.z) - RISER_STEP_HEIGHT) < 1e-4:
                if float(n.z) <= 0.9999:
                    raise RuntimeError(f"{obj.name}: top face normal not +Z: {tuple(n)}.")
                for loop_idx in poly.loop_indices:
                    vco = mesh.vertices[mesh.loops[loop_idx].vertex_index].co
                    u, v = uv_data[loop_idx].uv
                    max_uv_err = max(max_uv_err, abs(float(u) - float(vco.x)), abs(float(v) - float(vco.y)))
            elif abs(float(c.y) - RISER_STEP_Y_FRONT) < 1e-4:
                if float(n.y) > -0.9999:
                    raise RuntimeError(f"{obj.name}: front face normal not -Y: {tuple(n)}.")
                for loop_idx in poly.loop_indices:
                    vco = mesh.vertices[mesh.loops[loop_idx].vertex_index].co
                    u, v = uv_data[loop_idx].uv
                    max_uv_err = max(max_uv_err, abs(float(u) - float(vco.x)), abs(float(v) - float(vco.z)))
            elif abs(float(c.x) - RISER_STEP_HALF_WIDTH) < 1e-4:
                if float(n.x) <= 0.9999:
                    raise RuntimeError(f"{obj.name}: +X side normal not +X: {tuple(n)}.")
                for loop_idx in poly.loop_indices:
                    vco = mesh.vertices[mesh.loops[loop_idx].vertex_index].co
                    u, v = uv_data[loop_idx].uv
                    max_uv_err = max(max_uv_err, abs(float(u) - float(vco.y)), abs(float(v) - float(vco.z)))
            elif abs(float(c.x) + RISER_STEP_HALF_WIDTH) < 1e-4:
                if float(n.x) > -0.9999:
                    raise RuntimeError(f"{obj.name}: -X side normal not -X: {tuple(n)}.")
                for loop_idx in poly.loop_indices:
                    vco = mesh.vertices[mesh.loops[loop_idx].vertex_index].co
                    u, v = uv_data[loop_idx].uv
                    max_uv_err = max(max_uv_err, abs(float(u) - float(vco.y)), abs(float(v) - float(vco.z)))
            else:
                raise RuntimeError(f"{obj.name}: unexpected face center {tuple(c)}.")

    if max_uv_err > 1e-4:
        raise RuntimeError(f"{obj.name}: step UV max error {max_uv_err}.")

    return {
        "object": obj.name,
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles": mesh_triangle_count(mesh),
        "faces_by_material": mesh_material_face_counts(mesh),
        "x_range": [round(min(xs), 6), round(max(xs), 6)],
        "y_range": [round(min(ys), 6), round(max(ys), 6)],
        "z_range": [round(min(zs), 6), round(max(zs), 6)],
        "face_normals": checked_normals,
        "uv_max_err": round(max_uv_err, 8),
    }


def build_band_riser(scene: bpy.types.Scene) -> dict[str, object]:
    collection = bpy.data.collections.new(RISER_COLLECTION)
    scene.collection.children.link(collection)

    mat_top = create_constant_material(MAT_RISER_TOP, MAT_RISER_TOP_COLOR, metallic=0.0, roughness=0.85)
    mat_side = create_constant_material(MAT_RISER_SIDE, MAT_RISER_SIDE_COLOR, metallic=0.1, roughness=0.75)
    mat_glow = create_constant_material(MAT_RISER_GLOW, MAT_RISER_GLOW_COLOR, metallic=0.0, roughness=0.3)

    objs = {
        "RiserTop": link_object(collection, "RiserTop", build_riser_top_mesh(), (mat_top,)),
        "RiserSide": link_object(
            collection,
            "RiserSide",
            build_riser_cylinder_mesh("RiserSide_Mesh", 0.0, RISER_SIDE_TOP_Z),
            (mat_side,),
        ),
        "RiserGlow": link_object(
            collection,
            "RiserGlow",
            build_riser_cylinder_mesh("RiserGlow_Mesh", RISER_SIDE_TOP_Z, RISER_HEIGHT),
            (mat_glow,),
        ),
        "RiserStep": link_object(collection, "RiserStep", build_riser_step_mesh(), (mat_top, mat_side)),
        "RiserStepGlow": link_object(collection, "RiserStepGlow", build_riser_step_glow_mesh(), (mat_glow,)),
    }

    bpy.context.view_layer.update()

    metrics = [
        verify_riser_top(objs["RiserTop"]),
        verify_riser_cylinder(objs["RiserSide"], 0.0, RISER_SIDE_TOP_Z),
        verify_riser_cylinder(objs["RiserGlow"], RISER_SIDE_TOP_Z, RISER_HEIGHT),
        verify_riser_step(
            objs["RiserStep"],
            (RISER_STEP_Y_FRONT, RISER_STEP_Y_BACK),
            (0.0, RISER_STEP_HEIGHT),
            expect_only_front=False,
        ),
        verify_riser_step(
            objs["RiserStepGlow"],
            (RISER_STEP_Y_FRONT, RISER_STEP_Y_FRONT),
            (RISER_STEP_SIDE_TOP_Z, RISER_STEP_HEIGHT),
            expect_only_front=True,
        ),
    ]

    all_min_z = min(float(v.co.z) for obj in objs.values() for v in obj.data.vertices)
    all_max_z = max(float(v.co.z) for obj in objs.values() for v in obj.data.vertices)
    if abs(all_min_z) > 1e-4:
        raise RuntimeError(f"BandRiser lowest z={all_min_z} != 0.")

    faces_by_material: dict[str, int] = {MAT_RISER_TOP: 0, MAT_RISER_SIDE: 0, MAT_RISER_GLOW: 0}
    for m in metrics:
        for k, v in m["faces_by_material"].items():
            faces_by_material[k] += int(v)

    return {
        "part": "band-riser",
        "collection": RISER_COLLECTION,
        "expected_materials": [MAT_RISER_TOP, MAT_RISER_SIDE, MAT_RISER_GLOW],
        "expected_objects": list(objs.keys()),
        "total_vertices": sum(int(m["vertices"]) for m in metrics),
        "total_polygons": sum(int(m["polygons"]) for m in metrics),
        "total_triangles": sum(int(m["triangles"]) for m in metrics),
        "faces_by_material": faces_by_material,
        "z_bounds": [round(all_min_z, 6), round(all_max_z, 6)],
        "objects": metrics,
    }


# ===========================================================================
# Part 2: Music Stand (`music-stand`)
# ===========================================================================
def stand_plate_frame() -> tuple[Vector, Vector, Vector, Vector]:
    """Return (axis_x, axis_front, axis_up, origin) of the tilted desk plate frame.

    axis_front is the +Y local (reader side normal, tilted up), axis_up runs along the plate.
    """
    tilt_rad = math.radians(STAND_PLATE_TILT_DEG)
    axis_x = Vector((1.0, 0.0, 0.0))
    axis_front = Vector((0.0, math.cos(tilt_rad), math.sin(tilt_rad)))
    axis_up = Vector((0.0, -math.sin(tilt_rad), math.cos(tilt_rad)))
    origin = Vector((0.0, STAND_PLATE_PIVOT_Y, STAND_PLATE_PIVOT_Z))
    return axis_x, axis_front, axis_up, origin


def stand_box_bounds() -> list[tuple[tuple[float, float], tuple[float, float], tuple[float, float]]]:
    """Local (x, y, z) bounds of the boxes in the plate frame: plate, ledge shelf, ledge lip, joint."""
    half_w = 0.5 * STAND_PLATE_WIDTH
    half_t = 0.5 * STAND_PLATE_THICKNESS
    ledge_half_w = 0.5 * STAND_LEDGE_WIDTH
    return [
        ((-half_w, half_w), (-half_t, half_t), (0.0, STAND_PLATE_HEIGHT)),
        ((-ledge_half_w, ledge_half_w), (half_t, half_t + STAND_LEDGE_DEPTH), (0.0, STAND_LEDGE_WALL)),
        (
            (-ledge_half_w, ledge_half_w),
            (half_t + STAND_LEDGE_DEPTH - STAND_LEDGE_WALL, half_t + STAND_LEDGE_DEPTH),
            (STAND_LEDGE_WALL, STAND_LEDGE_HEIGHT),
        ),
        (
            (-0.5 * STAND_JOINT_WIDTH, 0.5 * STAND_JOINT_WIDTH),
            (-half_t - STAND_JOINT_DEPTH, -half_t),
            (0.0, STAND_JOINT_HEIGHT),
        ),
    ]


def build_music_stand_mesh() -> bpy.types.Mesh:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new(UV_LAYER_NAME)

    # 1. Three tripod legs: from center hub z = 0.35 to floor (z = 0) at r = 0.25, az = 0/120/240 deg.
    # Each hexagonal tube is intersected horizontally with z = 0 and z = 0.35 so feet sit flat on z = 0
    # and leg tops tuck cleanly inside the vertical pole radius (0.01 m).
    p_hub = Vector((0.0, 0.0, STAND_LEG_HUB_Z))
    leg_circ = 2.0 * math.pi * STAND_LEG_RADIUS
    for az_deg in STAND_LEG_AZIMUTHS_DEG:
        fx, fy = polar_xy(STAND_LEG_FOOT_RADIUS, az_deg)
        p_foot = Vector((fx, fy, 0.0))
        axis = p_hub - p_foot
        length = axis.length
        u_dir = axis / length  # points from foot up toward hub (+Z component > 0)

        # Horizontal vector perpendicular to leg radial direction.
        rad_dir = Vector((fx, fy, 0.0)).normalized()
        e1 = Vector((rad_dir.y, -rad_dir.x, 0.0)).normalized()
        e2 = u_dir.cross(e1).normalized()  # (e1, e2, u_dir) is right-handed -> CCW looking from +u_dir

        ring_bot: list[Vector] = []
        ring_top: list[Vector] = []
        for j in range(STAND_LEG_SIDES):
            theta = (2.0 * math.pi * j) / STAND_LEG_SIDES
            off = STAND_LEG_RADIUS * (math.cos(theta) * e1 + math.sin(theta) * e2)
            # Project along u_dir onto exact horizontal planes z = 0 and z = STAND_LEG_HUB_Z.
            t_bot = -off.z / u_dir.z
            t_top = -off.z / u_dir.z
            ring_bot.append(p_foot + off + t_bot * u_dir)
            ring_top.append(p_hub + off + t_top * u_dir)

        add_tube_between_rings(
            bm,
            uv_layer,
            [ring_bot, ring_top],
            [0.0, length],
            circumference=leg_circ,
            closed_u=False,
            cap_start=True,
            cap_end=True,
            smooth_sides=True,
            material_index=0,
        )

    # 2. Vertical pole: radius 0.01 m, z = 0.35..1.0, 8-sided cylinder.
    pole_circ = 2.0 * math.pi * STAND_POLE_RADIUS
    pole_bot: list[Vector] = []
    pole_top: list[Vector] = []
    for j in range(STAND_POLE_SIDES):
        theta = (2.0 * math.pi * j) / STAND_POLE_SIDES
        px = STAND_POLE_RADIUS * math.cos(theta)
        py = STAND_POLE_RADIUS * math.sin(theta)
        pole_bot.append(Vector((px, py, STAND_POLE_Z_MIN)))
        pole_top.append(Vector((px, py, STAND_POLE_Z_MAX)))

    add_tube_between_rings(
        bm,
        uv_layer,
        [pole_bot, pole_top],
        [0.0, STAND_POLE_Z_MAX - STAND_POLE_Z_MIN],
        circumference=pole_circ,
        closed_u=False,
        cap_start=True,
        cap_end=True,
        smooth_sides=True,
        material_index=0,
    )

    # 3-5. Tilted desk plate, bottom ledge (shelf + front lip) and rear joint box.
    axis_x, axis_front, axis_up, plate_origin = stand_plate_frame()
    for x_bounds, y_bounds, z_bounds in stand_box_bounds():
        add_oriented_box(
            bm,
            uv_layer,
            plate_origin,
            axis_x,
            axis_front,
            axis_up,
            x_bounds,
            y_bounds,
            z_bounds,
            material_index=0,
        )

    return finalize_mesh("MusicStand_Mesh", bm)


def verify_music_stand_normals_outward(mesh: bpy.types.Mesh) -> float:
    """Confirm every music stand polygon normal points outward; return the minimum dot.

    Face order follows the builder: 3 legs, the pole, then the 4 boxes. Tube sides are
    checked against the outward direction from the tube axis, tube end caps against the
    axis direction, box faces against the outward direction from the box center (and the
    box's own local axis, so the desk plate front is +Y tilted up).
    """
    polys = mesh.polygons
    cursor = 0
    min_dot = float("inf")

    def take(count: int) -> list[bpy.types.MeshPolygon]:
        nonlocal cursor
        chunk = [polys[i] for i in range(cursor, cursor + count)]
        cursor += count
        return chunk

    def check(label: str, idx: int, dot_val: float, limit: float) -> None:
        nonlocal min_dot
        min_dot = min(min_dot, dot_val)
        if dot_val <= limit:
            raise RuntimeError(f"MusicStand {label} face #{idx} has inward/skewed normal (dot={dot_val:.4f}).")

    def check_tube(label: str, p_start: Vector, p_end: Vector, sides: int) -> None:
        axis = (p_end - p_start).normalized()
        side_faces = take(sides)
        cap_start, cap_end = take(1)[0], take(1)[0]
        for poly in side_faces:
            rel = poly.center - p_start
            radial = rel - axis * float(rel.dot(axis))
            check(label, poly.index, float(poly.normal.dot(radial.normalized())), 0.9)
        # Caps are horizontal cuts of a tilted tube, so only require facing along the axis.
        check(label + " start cap", cap_start.index, float(cap_start.normal.dot(-axis)), 0.5)
        check(label + " end cap", cap_end.index, float(cap_end.normal.dot(axis)), 0.5)

    for az_deg in STAND_LEG_AZIMUTHS_DEG:
        fx, fy = polar_xy(STAND_LEG_FOOT_RADIUS, az_deg)
        check_tube(
            f"leg az={az_deg:g}",
            Vector((fx, fy, 0.0)),
            Vector((0.0, 0.0, STAND_LEG_HUB_Z)),
            STAND_LEG_SIDES,
        )
    check_tube(
        "pole",
        Vector((0.0, 0.0, STAND_POLE_Z_MIN)),
        Vector((0.0, 0.0, STAND_POLE_Z_MAX)),
        STAND_POLE_SIDES,
    )

    axis_x, axis_front, axis_up, origin = stand_plate_frame()
    # add_oriented_box face order: +Z, -Z, +Y, -Y, +X, -X (local).
    local_dirs = (axis_up, -axis_up, axis_front, -axis_front, axis_x, -axis_x)
    for box_idx, (xb, yb, zb) in enumerate(stand_box_bounds()):
        label = ("plate", "ledge shelf", "ledge lip", "joint box")[box_idx]
        center = (
            origin
            + axis_x * (0.5 * (xb[0] + xb[1]))
            + axis_front * (0.5 * (yb[0] + yb[1]))
            + axis_up * (0.5 * (zb[0] + zb[1]))
        )
        for poly, expected in zip(take(6), local_dirs):
            outward = (poly.center - center).normalized()
            check(label + " (from center)", poly.index, float(poly.normal.dot(outward)), 0.0)
            check(label, poly.index, float(poly.normal.dot(expected)), 0.99)

    if cursor != len(polys):
        raise RuntimeError(f"MusicStand: expected {cursor} polygons, found {len(polys)}.")
    return min_dot


def build_music_stand(scene: bpy.types.Scene) -> dict[str, object]:
    collection = bpy.data.collections.new(STAND_COLLECTION)
    scene.collection.children.link(collection)

    mat_metal = create_constant_material(
        MAT_BAND_METAL, MAT_BAND_METAL_COLOR, metallic=0.75, roughness=0.35
    )
    obj = link_object(collection, STAND_OBJECT, build_music_stand_mesh(), (mat_metal,))
    bpy.context.view_layer.update()

    mesh = obj.data
    if len(mesh.uv_layers) != 1 or mesh.uv_layers[0].name != UV_LAYER_NAME:
        raise RuntimeError(f"{obj.name}: expected single UV layer '{UV_LAYER_NAME}'.")

    xs = [float(v.co.x) for v in mesh.vertices]
    ys = [float(v.co.y) for v in mesh.vertices]
    zs = [float(v.co.z) for v in mesh.vertices]
    radii = [math.hypot(v.co.x, v.co.y) for v in mesh.vertices]
    min_z, max_z = min(zs), max(zs)
    max_r = max(radii)
    tris = mesh_triangle_count(mesh)

    if abs(min_z) > 1e-4:
        raise RuntimeError(f"{obj.name}: lowest z={min_z} != 0.")
    if not (STAND_MAX_Z_RANGE[0] <= max_z <= STAND_MAX_Z_RANGE[1]):
        raise RuntimeError(f"{obj.name}: max z={max_z} outside {STAND_MAX_Z_RANGE}.")
    if max_r > STAND_MAX_FOOTPRINT_RADIUS:
        raise RuntimeError(f"{obj.name}: footprint max radius {max_r} > {STAND_MAX_FOOTPRINT_RADIUS}.")
    if tris > STAND_MAX_TRIANGLES:
        raise RuntimeError(f"{obj.name}: triangles {tris} > {STAND_MAX_TRIANGLES}.")

    # Confirm the large front plate face points toward +Y and +Z (reader side).
    front_faces = [
        p for p in mesh.polygons if p.area > 0.1 and float(p.normal.y) > 0.9 and float(p.normal.z) > 0.3
    ]
    if not front_faces:
        raise RuntimeError(f"{obj.name}: expected main front desk face pointing toward +Y/+Z.")

    normal_dot_min = verify_music_stand_normals_outward(mesh)

    faces_by_mat = mesh_material_face_counts(mesh)
    obj_metric = {
        "object": obj.name,
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles": tris,
        "faces_by_material": faces_by_mat,
        "outward_normal_dot_min": round(normal_dot_min, 6),
        "x_range": [round(min(xs), 6), round(max(xs), 6)],
        "y_range": [round(min(ys), 6), round(max(ys), 6)],
        "z_range": [round(min_z, 6), round(max_z, 6)],
        "footprint_radius_max": round(max_r, 6),
        "plate_front_normal": [round(float(c), 4) for c in front_faces[0].normal],
    }

    return {
        "part": "music-stand",
        "collection": STAND_COLLECTION,
        "expected_materials": [MAT_BAND_METAL],
        "expected_objects": [STAND_OBJECT],
        "total_vertices": len(mesh.vertices),
        "total_polygons": len(mesh.polygons),
        "total_triangles": tris,
        "faces_by_material": faces_by_mat,
        "objects": [obj_metric],
    }


# ===========================================================================
# Part 3: Cable Coil (`cable-coil`)
# ===========================================================================
def build_cable_coil_mesh() -> bpy.types.Mesh:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new(UV_LAYER_NAME)

    tube_circ = 2.0 * math.pi * CABLE_TUBE_RADIUS
    loop_circ = 2.0 * math.pi * CABLE_LOOP_RADIUS

    # 1. Three offset torus loops.
    # Cross-section angles start at 0 deg (0, 45, 90, ..., 270, 315) so the bottom vertex
    # at 270 deg reaches exact z = center.z - CABLE_TUBE_RADIUS (= 0.0 for loop 1).
    for cx, cy, cz in CABLE_LOOP_CENTERS:
        rings: list[list[Vector]] = []
        u_coords: list[float] = []
        for i in range(CABLE_LOOP_SEGMENTS):
            phi = (2.0 * math.pi * i) / CABLE_LOOP_SEGMENTS
            cos_p = math.cos(phi)
            sin_p = math.sin(phi)
            ring_center = Vector((cx + CABLE_LOOP_RADIUS * cos_p, cy + CABLE_LOOP_RADIUS * sin_p, cz))
            rad = Vector((cos_p, sin_p, 0.0))
            up = Vector((0.0, 0.0, 1.0))

            # Order cross-section so (r0[j], r0[j+1], r1[j+1], r1[j]) points outward:
            # Decreasing theta around (rad, up) makes (d/d(-theta)) x (d/dphi) = outward.
            ring: list[Vector] = []
            for j in range(CABLE_CROSS_SEGMENTS):
                theta = -(2.0 * math.pi * j) / CABLE_CROSS_SEGMENTS
                pt = ring_center + CABLE_TUBE_RADIUS * (math.cos(theta) * rad + math.sin(theta) * up)
                ring.append(pt)
            rings.append(ring)
            u_coords.append((i / CABLE_LOOP_SEGMENTS) * loop_circ)
        u_coords.append(loop_circ)

        add_tube_between_rings(
            bm,
            uv_layer,
            rings,
            u_coords,
            circumference=tube_circ,
            closed_u=True,
            cap_start=False,
            cap_end=False,
            smooth_sides=True,
            material_index=0,
        )

    # 2. Straight lead extending 0.6 m toward +X from the tangent point (0, -0.18, 0.008) of loop 1.
    tx0, ty0, tz0 = CABLE_TAIL_START
    tail_rings: list[list[Vector]] = []
    tail_us: list[float] = []
    for i in range(CABLE_TAIL_SEGMENTS + 1):
        u_dist = (i / CABLE_TAIL_SEGMENTS) * CABLE_TAIL_LENGTH
        x = tx0 + u_dist
        ring = []
        # Cross-section in YZ plane; moving along +X, CCW looking from +X is (+Y -> +Z).
        for j in range(CABLE_CROSS_SEGMENTS):
            theta = (2.0 * math.pi * j) / CABLE_CROSS_SEGMENTS
            py = ty0 + CABLE_TUBE_RADIUS * math.cos(theta)
            pz = tz0 + CABLE_TUBE_RADIUS * math.sin(theta)
            ring.append(Vector((x, py, pz)))
        tail_rings.append(ring)
        tail_us.append(u_dist)

    add_tube_between_rings(
        bm,
        uv_layer,
        tail_rings,
        tail_us,
        circumference=tube_circ,
        closed_u=False,
        cap_start=True,
        cap_end=True,
        smooth_sides=True,
        material_index=0,
    )

    return finalize_mesh("CableCoil_Mesh", bm)


def verify_cable_normals_outward(mesh: bpy.types.Mesh) -> float:
    """Confirm each torus loop and straight tail polygon normal points outward."""
    min_dot = float("inf")
    faces_per_loop = CABLE_LOOP_SEGMENTS * CABLE_CROSS_SEGMENTS
    loop_total_faces = faces_per_loop * len(CABLE_LOOP_CENTERS)
    tail_x0, tail_y0, tail_z0 = CABLE_TAIL_START
    tail_x1 = tail_x0 + CABLE_TAIL_LENGTH

    for idx, poly in enumerate(mesh.polygons):
        c = poly.center
        n = poly.normal
        if idx < loop_total_faces:
            loop_idx = idx // faces_per_loop
            cx, cy, cz = CABLE_LOOP_CENTERS[loop_idx]
            dx = float(c.x) - cx
            dy = float(c.y) - cy
            d_xy = math.hypot(dx, dy)
            qx = cx + CABLE_LOOP_RADIUS * (dx / d_xy)
            qy = cy + CABLE_LOOP_RADIUS * (dy / d_xy)
            center_pt = Vector((qx, qy, cz))
            outward = (c - center_pt).normalized()
            dot_val = float(n.dot(outward))
        else:
            # Tail side faces vs flat end caps at x = tail_x0 (-X) and x = tail_x1 (+X).
            if abs(float(c.x) - tail_x0) < 1e-4:
                dot_val = float(-n.x)
            elif abs(float(c.x) - tail_x1) < 1e-4:
                dot_val = float(n.x)
            else:
                center_pt = Vector((float(c.x), tail_y0, tail_z0))
                outward = (c - center_pt).normalized()
                dot_val = float(n.dot(outward))

        min_dot = min(min_dot, dot_val)
        if dot_val <= 0.9:
            raise RuntimeError(
                f"CableCoil face #{idx} at {tuple(c)} has inward/skewed normal {tuple(n)} (dot={dot_val:.4f})."
            )

    return min_dot


def build_cable_coil(scene: bpy.types.Scene) -> dict[str, object]:
    collection = bpy.data.collections.new(CABLE_COLLECTION)
    scene.collection.children.link(collection)

    mat_cable = create_constant_material(
        MAT_BAND_CABLE, MAT_BAND_CABLE_COLOR, metallic=0.0, roughness=0.75
    )
    obj = link_object(collection, CABLE_OBJECT, build_cable_coil_mesh(), (mat_cable,))
    bpy.context.view_layer.update()

    mesh = obj.data
    if len(mesh.uv_layers) != 1 or mesh.uv_layers[0].name != UV_LAYER_NAME:
        raise RuntimeError(f"{obj.name}: expected single UV layer '{UV_LAYER_NAME}'.")

    xs = [float(v.co.x) for v in mesh.vertices]
    ys = [float(v.co.y) for v in mesh.vertices]
    zs = [float(v.co.z) for v in mesh.vertices]
    min_z, max_z = min(zs), max(zs)
    tris = mesh_triangle_count(mesh)

    if abs(min_z) > 1e-4:
        raise RuntimeError(f"{obj.name}: lowest z={min_z} != 0.")
    if max_z > CABLE_MAX_Z:
        raise RuntimeError(f"{obj.name}: highest z={max_z} > {CABLE_MAX_Z}.")
    if tris > CABLE_MAX_TRIANGLES:
        raise RuntimeError(f"{obj.name}: triangles {tris} > {CABLE_MAX_TRIANGLES}.")

    min_outward_dot = verify_cable_normals_outward(mesh)
    faces_by_mat = mesh_material_face_counts(mesh)
    obj_metric = {
        "object": obj.name,
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles": tris,
        "faces_by_material": faces_by_mat,
        "x_range": [round(min(xs), 6), round(max(xs), 6)],
        "y_range": [round(min(ys), 6), round(max(ys), 6)],
        "z_range": [round(min_z, 6), round(max_z, 6)],
        "outward_normal_dot_min": round(min_outward_dot, 6),
    }

    return {
        "part": "cable-coil",
        "collection": CABLE_COLLECTION,
        "expected_materials": [MAT_BAND_CABLE],
        "expected_objects": [CABLE_OBJECT],
        "total_vertices": len(mesh.vertices),
        "total_polygons": len(mesh.polygons),
        "total_triangles": tris,
        "faces_by_material": faces_by_mat,
        "objects": [obj_metric],
    }


def main() -> None:
    args = parse_args(sys.argv)
    output_path = Path(args.output).resolve()

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    if args.part == "band-riser":
        result = build_band_riser(scene)
    elif args.part == "music-stand":
        result = build_music_stand(scene)
    elif args.part == "cable-coil":
        result = build_cable_coil(scene)
    else:
        raise RuntimeError(f"Unsupported part: {args.part}")

    collection_name = str(result["collection"])
    expected_mats = list(result["expected_materials"])
    expected_objs = list(result["expected_objects"])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path))

    # Reopen saved .blend to confirm datablocks persisted cleanly.
    bpy.ops.wm.open_mainfile(filepath=str(output_path))
    reopened_col = bpy.data.collections.get(collection_name)
    missing_mats = [name for name in expected_mats if bpy.data.materials.get(name) is None]
    missing_objs = [name for name in expected_objs if bpy.data.objects.get(name) is None]
    missing_uvs = [
        name
        for name in expected_objs
        if bpy.data.objects.get(name) is not None
        and (
            len(bpy.data.objects[name].data.uv_layers) != 1
            or bpy.data.objects[name].data.uv_layers[0].name != UV_LAYER_NAME
        )
    ]
    if reopened_col is None or missing_mats or missing_objs or missing_uvs:
        raise RuntimeError(
            f"Reopened .blend is missing expected datablocks "
            f"(collection={reopened_col is not None}, missing_mats={missing_mats}, "
            f"missing_objs={missing_objs}, missing_uvs={missing_uvs})."
        )

    summary = {
        "output": str(output_path),
        "part": result["part"],
        "collection": collection_name,
        "materials": [m.name for m in bpy.data.materials],
        "total_vertices": result["total_vertices"],
        "total_polygons": result["total_polygons"],
        "total_triangles": result["total_triangles"],
        "faces_by_material": result["faces_by_material"],
        "objects": result["objects"],
    }
    if "z_bounds" in result:
        summary["z_bounds"] = result["z_bounds"]
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
