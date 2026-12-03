"""Generate production arena & lower-tier crowd cards and penlights in Blender.

Builds 16 crowd mesh objects (`crowd-<s>-<g>`) and 16 child penlight mesh
objects (`penlight-<s>-<g>`) inside collection `ArenaCrowd` for Kisarazu
MegaStage. Materials are constant-color opaque Principled BSDF placeholders
(`CrowdCards`, `Penlight0`..`Penlight3`) that are swapped by name downstream.

Usage via ResoLoop CLI:
    resoloop blender run blender/crowd_cards.py \
        --arg=--output --arg=blender/local/arena-crowd.blend \
        --json
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import random
import sys
from pathlib import Path
from types import ModuleType

import bmesh
import bpy
import mathutils


COLLECTION_NAME = "ArenaCrowd"
CROWD_MATERIAL_NAME = "CrowdCards"
CROWD_MATERIAL_COLOR = (0.5, 0.5, 0.5, 1.0)
PENLIGHT_MATERIAL_COLOR = (1.0, 1.0, 1.0, 1.0)

RANDOM_SEED = 20261203
ARENA_RANDOM_SEED = 20261204
GOLDEN_ANGLE_RAD = math.pi * (3.0 - math.sqrt(5.0))

SECTORS: tuple[str, ...] = ("n", "e", "s", "w")
SECTOR_START_AZ: dict[str, float] = {
    "n": -45.0,
    "e": 45.0,
    "s": 135.0,
    "w": -135.0,
}
GROUP_COUNT = 4
GROUP_SPAN_DEG = 22.5

# Card dimensions and placement parameters.
BASE_CARD_WIDTH = 2.0
BASE_CARD_HEIGHT = 2.0
SCALE_MIN = 0.92
SCALE_MAX = 1.08
CARD_BOTTOM_SINK = 0.08
CARD_YAW_MAX_DEG = 6.0

# Copies of the v1 arena layout, read only by advance_rng_past_v1_arena so that the lower-tier
# cards stay identical to v1 while the v2 ARENA_* values below are tuned. Do not tune these.
# V1_ARENA_CARD_COUNT is the arena card count of the removed arena-crowd-v1 bundle, not a v2 value.
V1_ARENA_SQUARE_HALF = 42.0
V1_ARENA_FIRST_OFFSET = 1.3
V1_ARENA_ROW_STEP = 1.0
V1_ARENA_COL_STEP = 1.6
V1_ARENA_JITTER_ALONG = 0.3
V1_ARENA_JITTER_ACROSS = 0.25
V1_ARENA_MIN_SQUARE_CHEB = 43.0
V1_ARENA_MAX_RADIUS = 69.0
V1_ARENA_CARD_COUNT = 4771

# Arena circular layout around the 25 m radius round stage (outside the r = 27 m rope barrier).
ARENA_FIRST_RADIUS = 28.5
ARENA_MIN_VERTEX_RADIUS = 28.0
ARENA_ROW_STEP = 1.0
ARENA_COL_STEP = 1.6
ARENA_JITTER_ALONG = 0.3
ARENA_JITTER_ACROSS = 0.25
ARENA_MAX_RADIUS = 69.0

# South ramp clearance exclusion zone (Blender coordinates). Keep these values and
# is_in_exclusion_zone equal to the ones in rope_barrier.py (docs/production.md, the rebuild
# notes of round-arena).
EXCLUSION_X_MIN = -3.0
EXCLUSION_X_MAX = 3.0
EXCLUSION_Y_MIN = -36.25
EXCLUSION_Y_MAX = -24.95

# Lower tier crowd layout.
TIER_ROW_RADIAL_OFFSET = 0.35
TIER_COL_STEP = 1.6
TIER_JITTER_ARC = 0.3
TIER_JITTER_RADIAL = 0.1
TIER_AISLE_CLEARANCE = 1.8

# Atlas geometry (verified against crowd-atlas.json).
ATLAS_WIDTH = 4096.0
ATLAS_HEIGHT = 2048.0
ATLAS_COLS = 8
ATLAS_ROWS = 4
ATLAS_CELL_PX = 512.0
ATLAS_PAD_PX = 2.0

# Penlight quad parameters.
PENLIGHT_PROBABILITY = 0.75
PENLIGHT_FRONT_OFFSET = 0.04
PENLIGHT_BASE_WIDTH = 0.12
PENLIGHT_BASE_HEIGHT = 0.48

DEFAULT_ATLAS_JSON_REL = Path("content/megastage/images/crowd/crowd-atlas.json")


def load_tiers_module() -> ModuleType:
    tiers_path = Path(__file__).resolve().with_name("tiers.py")
    if not tiers_path.is_file():
        raise FileNotFoundError(f"Missing sibling tiers.py at {tiers_path}")
    spec = importlib.util.spec_from_file_location("kisarazu_tiers", tiers_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not create module spec for {tiers_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_atlas_metadata(atlas_json_path: Path) -> dict[int, list[dict[str, float]]]:
    if not atlas_json_path.is_file():
        raise FileNotFoundError(
            f"Required crowd atlas metadata is missing: {atlas_json_path}"
        )
    data = json.loads(atlas_json_path.read_text(encoding="utf-8"))

    if (
        int(data.get("width", -1)) != int(ATLAS_WIDTH)
        or int(data.get("height", -1)) != int(ATLAS_HEIGHT)
        or int(data.get("columns", -1)) != ATLAS_COLS
        or int(data.get("rows", -1)) != ATLAS_ROWS
        or int(data.get("cellPx", -1)) != int(ATLAS_CELL_PX)
    ):
        raise ValueError(
            f"Unexpected atlas metadata dimensions in {atlas_json_path}: "
            f"width={data.get('width')}, height={data.get('height')}, "
            f"columns={data.get('columns')}, rows={data.get('rows')}, "
            f"cellPx={data.get('cellPx')}"
        )

    cells = data.get("cells")
    expected_cells = ATLAS_COLS * ATLAS_ROWS
    if not isinstance(cells, list) or len(cells) != expected_cells:
        raise ValueError(
            f"Expected {expected_cells} cells in {atlas_json_path}, "
            f"got {len(cells) if isinstance(cells, list) else type(cells).__name__}"
        )

    penlights_by_cell: dict[int, list[dict[str, float]]] = {}
    for entry in cells:
        idx = int(entry["index"])
        anchors: list[dict[str, float]] = []
        for anchor in entry.get("penlights", []):
            anchors.append(
                {
                    "x": float(anchor["x"]),
                    "y": float(anchor["y"]),
                    "angleDeg": float(anchor["angleDeg"]),
                }
            )
        penlights_by_cell[idx] = anchors

    if set(penlights_by_cell.keys()) != set(range(expected_cells)):
        raise ValueError(f"Cell indices in {atlas_json_path} are not 0..{expected_cells - 1}")
    return penlights_by_cell


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        script_args = argv[argv.index("--") + 1 :]
    else:
        script_args = []

    repo_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(
        description="Generate production arena & lower-tier crowd and penlight meshes (.blend)."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output .blend file.",
    )
    parser.add_argument(
        "--atlas-json",
        default=str(repo_root / DEFAULT_ATLAS_JSON_REL),
        help="Path to crowd-atlas.json.",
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


def azimuth_deg(x: float, y: float) -> float:
    """Azimuth in degrees: north (+Y) = 0, east (+X) = +90, west = -90, south = +-180."""
    return math.degrees(math.atan2(x, y))


def classify_slice(x: float, y: float) -> tuple[str, int, float]:
    """Return (sector, group, az_deg) for point (x, y)."""
    az = azimuth_deg(x, y)
    if -45.0 <= az < 45.0:
        sector = "n"
        offset = az - (-45.0)
    elif 45.0 <= az < 135.0:
        sector = "e"
        offset = az - 45.0
    elif az >= 135.0 or az < -135.0:
        sector = "s"
        offset = (az - 135.0) if az >= 135.0 else (az + 225.0)
    else:
        sector = "w"
        offset = az - (-135.0)

    group = int(math.floor(offset / GROUP_SPAN_DEG))
    if group < 0:
        group = 0
    elif group >= GROUP_COUNT:
        group = GROUP_COUNT - 1
    return sector, group, az


def is_in_slice(az_deg: float, sector: str, group: int) -> bool:
    """Verify azimuth az_deg belongs to the specified (sector, group)."""
    start = SECTOR_START_AZ[sector]
    rel = (az_deg - start) % 360.0
    low = group * GROUP_SPAN_DEG
    high = (group + 1) * GROUP_SPAN_DEG
    return (low - 1e-9) <= rel < (high + 1e-9)


def aisle_arc_distance(x: float, y: float, aisle_step_deg: float) -> float:
    """Arc distance along the circle of radius hypot(x, y) to nearest aisle line."""
    az = azimuth_deg(x, y)
    rem = az % aisle_step_deg
    delta_deg = min(rem, aisle_step_deg - rem)
    return math.hypot(x, y) * math.radians(delta_deg)


def sample_rounded_square(
    half_size: float,
    corner_radius: float,
    arc_s: float,
) -> tuple[tuple[float, float], tuple[float, float], tuple[float, float]]:
    """Sample point, clockwise unit tangent, and outward unit normal along the offset square.

    Starts at north midpoint (0, half_size + corner_radius) moving clockwise.
    """
    a = half_size
    t = corner_radius
    q = 0.5 * math.pi * t
    total_len = 8.0 * a + 4.0 * q
    s = arc_s % total_len

    # 1. North edge right half: (0, a+t) -> (a, a+t)
    if s < a:
        return (s, a + t), (1.0, 0.0), (0.0, 1.0)
    s -= a

    # 2. NE quarter circle around (a, a), phi in [0, pi/2)
    if s < q:
        phi = s / t
        sp, cp = math.sin(phi), math.cos(phi)
        return (a + t * sp, a + t * cp), (cp, -sp), (sp, cp)
    s -= q

    # 3. East edge: (a+t, a) -> (a+t, -a)
    if s < 2.0 * a:
        return (a + t, a - s), (0.0, -1.0), (1.0, 0.0)
    s -= 2.0 * a

    # 4. SE quarter circle around (a, -a), phi in [pi/2, pi)
    if s < q:
        phi = 0.5 * math.pi + s / t
        sp, cp = math.sin(phi), math.cos(phi)
        return (a + t * sp, -a + t * cp), (cp, -sp), (sp, cp)
    s -= q

    # 5. South edge: (a, -(a+t)) -> (-a, -(a+t))
    if s < 2.0 * a:
        return (a - s, -(a + t)), (-1.0, 0.0), (0.0, -1.0)
    s -= 2.0 * a

    # 6. SW quarter circle around (-a, -a), phi in [pi, 3pi/2)
    if s < q:
        phi = math.pi + s / t
        sp, cp = math.sin(phi), math.cos(phi)
        return (-a + t * sp, -a + t * cp), (cp, -sp), (sp, cp)
    s -= q

    # 7. West edge: (-(a+t), -a) -> (-(a+t), a)
    if s < 2.0 * a:
        return (-(a + t), -a + s), (0.0, 1.0), (-1.0, 0.0)
    s -= 2.0 * a

    # 8. NW quarter circle around (-a, a), phi in [3pi/2, 2pi)
    if s < q:
        phi = 1.5 * math.pi + s / t
        sp, cp = math.sin(phi), math.cos(phi)
        return (-a + t * sp, a + t * cp), (cp, -sp), (sp, cp)
    s -= q

    # 9. North edge left half: (-a, a+t) -> (0, a+t)
    return (-a + s, a + t), (1.0, 0.0), (0.0, 1.0)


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


def is_in_exclusion_zone(x: float, y: float) -> bool:
    """Return True if (x, y) lies inside the south ramp clearance rectangle."""
    return (
        EXCLUSION_X_MIN <= x <= EXCLUSION_X_MAX
        and EXCLUSION_Y_MIN <= y <= EXCLUSION_Y_MAX
    )


def footprint_hits_exclusion_zone(points: list[tuple[float, float]]) -> bool:
    """Return True if the top-view footprint of a convex polygon touches the exclusion zone.

    Unlike is_in_exclusion_zone on each vertex, this also catches an edge that cuts a corner
    of the zone while every vertex stays outside. Separating axis test on the zone axes and
    the polygon edge normals; a vertical card collapses to a segment, which the test handles.
    """
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    if max(xs) < EXCLUSION_X_MIN or min(xs) > EXCLUSION_X_MAX:
        return False
    if max(ys) < EXCLUSION_Y_MIN or min(ys) > EXCLUSION_Y_MAX:
        return False

    zone = (
        (EXCLUSION_X_MIN, EXCLUSION_Y_MIN),
        (EXCLUSION_X_MAX, EXCLUSION_Y_MIN),
        (EXCLUSION_X_MAX, EXCLUSION_Y_MAX),
        (EXCLUSION_X_MIN, EXCLUSION_Y_MAX),
    )
    count = len(points)
    for i in range(count):
        ax, ay = points[i]
        bx, by = points[(i + 1) % count]
        axis_x, axis_y = ay - by, bx - ax
        if axis_x == 0.0 and axis_y == 0.0:
            continue
        poly_proj = [axis_x * px + axis_y * py for px, py in points]
        zone_proj = [axis_x * zx + axis_y * zy for zx, zy in zone]
        if max(poly_proj) < min(zone_proj) or max(zone_proj) < min(poly_proj):
            return False
    return True


def advance_rng_past_v1_arena(
    rng: random.Random,
    penlights_by_cell: dict[int, list[dict[str, float]]],
) -> int:
    """Advance rng by the exact v1 arena draws so lower-tier placement stays identical to v1.

    Reads only the V1_ARENA_* copies, so tuning the v2 ARENA_* values does not move the
    lower-tier cards. Changing the draws here, or the draws in add_card_and_penlights (shared
    by the arena and the lower tier), moves them without an error as long as the returned
    card count stays V1_ARENA_CARD_COUNT. After such a change, compare the lower tier with v1
    again (docs/production.md, the rebuild notes of round-arena).
    """
    v1_cards = 0
    k = 0
    while True:
        t_k = V1_ARENA_FIRST_OFFSET + V1_ARENA_ROW_STEP * k
        if V1_ARENA_SQUARE_HALF + t_k > V1_ARENA_MAX_RADIUS + 1e-9:
            break

        curve_len = 8.0 * V1_ARENA_SQUARE_HALF + 2.0 * math.pi * t_k
        n_pts = round(curve_len / V1_ARENA_COL_STEP)
        step = curve_len / n_pts
        shift = 0.5 * step if (k % 2 == 1) else 0.0

        for j in range(n_pts):
            arc_s = j * step + shift
            (bx, by), (tx, ty), (ox, oy) = sample_rounded_square(
                V1_ARENA_SQUARE_HALF, t_k, arc_s
            )
            d_along = rng.uniform(-V1_ARENA_JITTER_ALONG, V1_ARENA_JITTER_ALONG)
            d_across = rng.uniform(-V1_ARENA_JITTER_ACROSS, V1_ARENA_JITTER_ACROSS)
            cx = bx + tx * d_along + ox * d_across
            cy = by + ty * d_along + oy * d_across

            if math.hypot(cx, cy) > V1_ARENA_MAX_RADIUS:
                continue
            if max(abs(cx), abs(cy)) < V1_ARENA_MIN_SQUARE_CHEB:
                continue

            rng.uniform(SCALE_MIN, SCALE_MAX)
            rng.uniform(-CARD_YAW_MAX_DEG, CARD_YAW_MAX_DEG)
            cell_idx = rng.randrange(ATLAS_COLS * ATLAS_ROWS)
            rng.random()
            for _anchor in penlights_by_cell[cell_idx]:
                rng.random()
            v1_cards += 1

        k += 1

    return v1_cards


def build_crowd_and_penlights(
    tiers_mod: ModuleType,
    penlights_by_cell: dict[int, list[dict[str, float]]],
) -> tuple[
    dict[tuple[str, int], bpy.types.Mesh],
    dict[tuple[str, int], bpy.types.Mesh],
    dict[str, object],
]:
    arena_rng = random.Random(ARENA_RANDOM_SEED)
    tier_rng = random.Random(RANDOM_SEED)
    v1_arena_dry_run_cards = advance_rng_past_v1_arena(tier_rng, penlights_by_cell)
    if v1_arena_dry_run_cards != V1_ARENA_CARD_COUNT:
        raise RuntimeError(
            f"v1 arena dry run counted {v1_arena_dry_run_cards} cards, expected "
            f"{V1_ARENA_CARD_COUNT}; the lower-tier cards would no longer match v1."
        )

    tier_front_r = float(tiers_mod.TIER_FRONT_R)
    tier_front_z = float(tiers_mod.TIER_FRONT_Z)
    row_depth = float(tiers_mod.ROW_DEPTH)
    row_rise = float(tiers_mod.ROW_RISE)
    row_count = int(tiers_mod.ROW_COUNT)
    aisle_az_step = float(tiers_mod.AISLE_AZ_STEP)

    keys = [(sector, group) for sector in SECTORS for group in range(GROUP_COUNT)]
    crowd_bms: dict[tuple[str, int], bmesh.types.BMesh] = {}
    crowd_uvs: dict[tuple[str, int], bmesh.types.BMLayerItem] = {}
    pen_bms: dict[tuple[str, int], bmesh.types.BMesh] = {}
    pen_uvs: dict[tuple[str, int], bmesh.types.BMLayerItem] = {}

    for key in keys:
        c_bm = bmesh.new()
        crowd_bms[key] = c_bm
        crowd_uvs[key] = c_bm.loops.layers.uv.new("UVMap")

        p_bm = bmesh.new()
        pen_bms[key] = p_bm
        pen_uvs[key] = p_bm.loops.layers.uv.new("UVMap")

    # Tracking stats for thorough verification.
    slice_stats: dict[tuple[str, int], dict[str, int]] = {
        key: {
            "arena_cards": 0,
            "tier_cards": 0,
            "total_cards": 0,
            "arena_penlights": 0,
            "tier_penlights": 0,
            "total_penlights": 0,
        }
        for key in keys
    }
    cell_counts: dict[int, int] = {i: 0 for i in range(ATLAS_COLS * ATLAS_ROWS)}
    flipped_count = 0

    arena_min_center_r = float("inf")
    arena_min_vert_r = float("inf")
    arena_penlight_min_vert_r = float("inf")
    arena_max_center_r = 0.0
    arena_max_vert_r = 0.0
    tier_max_vert_r = 0.0
    arena_exclusion_skipped = 0
    arena_exclusion_late_skipped = 0
    arena_exclusion_late_edge_hits = 0
    arena_exclusion_late_penlight_hits = 0
    arena_bottom_z_errors = 0
    tier_bottom_z_errors = 0
    tier_aisle_violations = 0
    tier_aisle_min_dist = float("inf")
    tier_aisle_skipped = 0
    slice_az_violations = 0

    def add_card_and_penlights(
        cx: float,
        cy: float,
        z_base: float,
        expected_z_base: float,
        source: str,
        rng: random.Random,
        check_exclusion: bool = False,
    ) -> None:
        nonlocal flipped_count
        nonlocal arena_min_center_r, arena_min_vert_r, arena_penlight_min_vert_r
        nonlocal arena_max_center_r, arena_max_vert_r, tier_max_vert_r
        nonlocal arena_exclusion_skipped, arena_exclusion_late_skipped
        nonlocal arena_exclusion_late_edge_hits, arena_exclusion_late_penlight_hits
        nonlocal arena_bottom_z_errors, tier_bottom_z_errors, slice_az_violations

        dist = math.hypot(cx, cy)
        if dist <= 1e-9:
            raise ValueError(f"Card center too close to origin: ({cx}, {cy})")

        sector, group, az_deg = classify_slice(cx, cy)
        key = (sector, group)

        scale = rng.uniform(SCALE_MIN, SCALE_MAX)
        width = BASE_CARD_WIDTH * scale
        height = BASE_CARD_HEIGHT * scale

        yaw_rad = math.radians(rng.uniform(-CARD_YAW_MAX_DEG, CARD_YAW_MAX_DEG))
        cyaw = math.cos(yaw_rad)
        syaw = math.sin(yaw_rad)

        dx = cx / dist
        dy = cy / dist
        # Before yaw: normal toward origin (-dx, -dy, 0), right from origin (dy, -dx, 0).
        n0x, n0y = -dx, -dy
        r0x, r0y = dy, -dx

        nx = n0x * cyaw - n0y * syaw
        ny = n0x * syaw + n0y * cyaw
        rx = r0x * cyaw - r0y * syaw
        ry = r0x * syaw + r0y * cyaw

        half_w = 0.5 * width
        p_bl = (cx - rx * half_w, cy - ry * half_w, z_base)
        p_br = (cx + rx * half_w, cy + ry * half_w, z_base)
        p_tr = (cx + rx * half_w, cy + ry * half_w, z_base + height)
        p_tl = (cx - rx * half_w, cy - ry * half_w, z_base + height)

        # Corner check before the cell draw. The full top-view check runs after the penlight
        # draws (below); moving it here would change how many draws an excluded card consumes
        # and therefore every later arena card of the committed arena-crowd-v2.
        if check_exclusion and any(
            is_in_exclusion_zone(pt[0], pt[1]) for pt in (p_bl, p_br, p_tr, p_tl)
        ):
            arena_exclusion_skipped += 1
            return

        cell_idx = rng.randrange(ATLAS_COLS * ATLAS_ROWS)
        flip_x = rng.random() < 0.5

        penlight_quads: list[
            tuple[
                tuple[float, float, float],
                tuple[float, float, float],
                tuple[float, float, float],
                tuple[float, float, float],
            ]
        ] = []
        for anchor in penlights_by_cell[cell_idx]:
            if rng.random() >= PENLIGHT_PROBABILITY:
                continue

            a_x = (anchor["x"] / ATLAS_CELL_PX - 0.5) * width
            a_z = (1.0 - anchor["y"] / ATLAS_CELL_PX) * height
            theta_deg = anchor["angleDeg"]
            if flip_x:
                a_x = -a_x
                theta_deg = -theta_deg

            px = cx + rx * a_x + nx * PENLIGHT_FRONT_OFFSET
            py = cy + ry * a_x + ny * PENLIGHT_FRONT_OFFSET
            pz = z_base + a_z

            theta = math.radians(theta_deg)
            ct = math.cos(theta)
            st = math.sin(theta)

            # u' = (0,0,1)*cos(theta) + r*sin(theta)
            ux, uy, uz = rx * st, ry * st, ct
            # r' = r*cos(theta) - (0,0,1)*sin(theta)
            prx, pry, prz = rx * ct, ry * ct, -st

            pw = PENLIGHT_BASE_WIDTH * scale
            ph = PENLIGHT_BASE_HEIGHT * scale
            half_pw = 0.5 * pw

            q_bl = (px - prx * half_pw, py - pry * half_pw, pz - prz * half_pw)
            q_br = (px + prx * half_pw, py + pry * half_pw, pz + prz * half_pw)
            q_tr = (q_br[0] + ux * ph, q_br[1] + uy * ph, q_br[2] + uz * ph)
            q_tl = (q_bl[0] + ux * ph, q_bl[1] + uy * ph, q_bl[2] + uz * ph)
            penlight_quads.append((q_bl, q_br, q_tr, q_tl))

        if check_exclusion:
            # Full top-view check: the card seen from above collapses to its bottom edge, which
            # can cut a corner of the zone while all 4 corners stay outside.
            edge_hit = footprint_hits_exclusion_zone(
                [(pt[0], pt[1]) for pt in (p_bl, p_br, p_tr, p_tl)]
            )
            penlight_hit = any(
                footprint_hits_exclusion_zone([(pt[0], pt[1]) for pt in quad])
                for quad in penlight_quads
            )
            if edge_hit or penlight_hit:
                arena_exclusion_late_skipped += 1
                arena_exclusion_late_edge_hits += int(edge_hit)
                arena_exclusion_late_penlight_hits += int(penlight_hit)
                return

        if not is_in_slice(az_deg, sector, group):
            slice_az_violations += 1

        c_bm = crowd_bms[key]
        c_uv = crowd_uvs[key]
        v_bl = c_bm.verts.new(p_bl)
        v_br = c_bm.verts.new(p_br)
        v_tr = c_bm.verts.new(p_tr)
        v_tl = c_bm.verts.new(p_tl)
        face = c_bm.faces.new((v_bl, v_br, v_tr, v_tl))
        face.smooth = False

        cell_counts[cell_idx] += 1
        if flip_x:
            flipped_count += 1

        u0, u1, v0, v1 = atlas_cell_uv(cell_idx, flip_x)
        for loop, uv in zip(face.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
            loop[c_uv].uv = uv

        r_bl = math.hypot(p_bl[0], p_bl[1])
        r_br = math.hypot(p_br[0], p_br[1])
        min_card_vert_r = min(r_bl, r_br)
        max_card_vert_r = max(r_bl, r_br)
        stats = slice_stats[key]
        stats["total_cards"] += 1
        if source == "arena":
            stats["arena_cards"] += 1
            if dist < arena_min_center_r:
                arena_min_center_r = dist
            if min_card_vert_r < arena_min_vert_r:
                arena_min_vert_r = min_card_vert_r
            if dist > arena_max_center_r:
                arena_max_center_r = dist
            if max_card_vert_r > arena_max_vert_r:
                arena_max_vert_r = max_card_vert_r
            if abs(z_base - expected_z_base) > 1e-9:
                arena_bottom_z_errors += 1
        else:
            stats["tier_cards"] += 1
            if max_card_vert_r > tier_max_vert_r:
                tier_max_vert_r = max_card_vert_r
            if abs(z_base - expected_z_base) > 1e-9:
                tier_bottom_z_errors += 1

        # Penlight quads anchored at raised fists from crowd-atlas.json.
        p_bm = pen_bms[key]
        p_uv = pen_uvs[key]
        for q_bl, q_br, q_tr, q_tl in penlight_quads:
            pv_bl = p_bm.verts.new(q_bl)
            pv_br = p_bm.verts.new(q_br)
            pv_tr = p_bm.verts.new(q_tr)
            pv_tl = p_bm.verts.new(q_tl)
            p_face = p_bm.faces.new((pv_bl, pv_br, pv_tr, pv_tl))
            p_face.smooth = False

            for loop, uv in zip(
                p_face.loops,
                ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)),
            ):
                loop[p_uv].uv = uv

            stats["total_penlights"] += 1
            if source == "arena":
                stats["arena_penlights"] += 1
                min_pen_r = min(
                    math.hypot(pt[0], pt[1]) for pt in (q_bl, q_br, q_tr, q_tl)
                )
                if min_pen_r < arena_penlight_min_vert_r:
                    arena_penlight_min_vert_r = min_pen_r
            else:
                stats["tier_penlights"] += 1

    # 1. Arena cards (concentric circles around the round stage).
    arena_rows_generated = 0
    k = 0
    while True:
        r_k = ARENA_FIRST_RADIUS + ARENA_ROW_STEP * k
        if r_k > ARENA_MAX_RADIUS + 1e-9:
            break

        arena_rows_generated += 1
        circumference = 2.0 * math.pi * r_k
        n_pts = round(circumference / ARENA_COL_STEP)
        step_rad = (2.0 * math.pi) / n_pts
        start_az_rad = (k * GOLDEN_ANGLE_RAD) % (2.0 * math.pi)

        for j in range(n_pts):
            az_rad = start_az_rad + j * step_rad
            d_along = arena_rng.uniform(-ARENA_JITTER_ALONG, ARENA_JITTER_ALONG)
            d_across = arena_rng.uniform(-ARENA_JITTER_ACROSS, ARENA_JITTER_ACROSS)

            r_card = r_k + d_across
            az_final = az_rad + d_along / r_k
            cx = r_card * math.sin(az_final)
            cy = r_card * math.cos(az_final)

            if math.hypot(cx, cy) > ARENA_MAX_RADIUS:
                continue

            add_card_and_penlights(
                cx=cx,
                cy=cy,
                z_base=-CARD_BOTTOM_SINK,
                expected_z_base=-CARD_BOTTOM_SINK,
                source="arena",
                rng=arena_rng,
                check_exclusion=True,
            )

        k += 1

    # 2. Lower tier cards (unchanged from v1 via dry-run RNG advance).
    for row in range(row_count):
        rho_i = tier_front_r + row_depth * row + TIER_ROW_RADIAL_OFFSET
        z_i = tier_front_z + row_rise * row
        z_base = z_i - CARD_BOTTOM_SINK

        circumference = 2.0 * math.pi * rho_i
        n_pts = round(circumference / TIER_COL_STEP)
        step_rad = (2.0 * math.pi) / n_pts
        shift_rad = 0.5 * step_rad if (row % 2 == 1) else 0.0

        for j in range(n_pts):
            az_rad = j * step_rad + shift_rad
            d_arc = tier_rng.uniform(-TIER_JITTER_ARC, TIER_JITTER_ARC)
            d_rad = tier_rng.uniform(-TIER_JITTER_RADIAL, TIER_JITTER_RADIAL)

            r_card = rho_i + d_rad
            az_final = az_rad + d_arc / rho_i
            cx = r_card * math.sin(az_final)
            cy = r_card * math.cos(az_final)

            dist_to_aisle = aisle_arc_distance(cx, cy, aisle_az_step)
            if dist_to_aisle < TIER_AISLE_CLEARANCE:
                tier_aisle_skipped += 1
                continue

            if dist_to_aisle < tier_aisle_min_dist:
                tier_aisle_min_dist = dist_to_aisle
            if dist_to_aisle < TIER_AISLE_CLEARANCE:
                tier_aisle_violations += 1

            add_card_and_penlights(
                cx=cx,
                cy=cy,
                z_base=z_base,
                expected_z_base=z_base,
                source="tier",
                rng=tier_rng,
                check_exclusion=False,
            )

    crowd_meshes: dict[tuple[str, int], bpy.types.Mesh] = {}
    pen_meshes: dict[tuple[str, int], bpy.types.Mesh] = {}
    for key in keys:
        sector, group = key
        c_mesh = bpy.data.meshes.new(name=f"crowd-{sector}-{group}_Mesh")
        crowd_bms[key].to_mesh(c_mesh)
        crowd_bms[key].free()
        c_mesh.uv_layers.active_index = 0
        if c_mesh.uv_layers:
            c_mesh.uv_layers[0].active = True
            c_mesh.uv_layers[0].active_render = True
        c_mesh.update()
        crowd_meshes[key] = c_mesh

        p_mesh = bpy.data.meshes.new(name=f"penlight-{sector}-{group}_Mesh")
        pen_bms[key].to_mesh(p_mesh)
        pen_bms[key].free()
        p_mesh.uv_layers.active_index = 0
        if p_mesh.uv_layers:
            p_mesh.uv_layers[0].active = True
            p_mesh.uv_layers[0].active_render = True
        p_mesh.update()
        pen_meshes[key] = p_mesh

    placement_checks = {
        "v1_arena_dry_run_cards": v1_arena_dry_run_cards,
        "arena_rows_generated": arena_rows_generated,
        "arena_min_center_radius": round(arena_min_center_r, 6),
        "arena_min_vertex_radius": round(arena_min_vert_r, 6),
        "arena_penlight_min_vertex_radius": round(arena_penlight_min_vert_r, 6),
        "arena_max_center_radius": round(arena_max_center_r, 6),
        "arena_max_vertex_radius": round(arena_max_vert_r, 6),
        "tier_max_vertex_radius": round(tier_max_vert_r, 6),
        "all_cards_max_vertex_radius": round(max(arena_max_vert_r, tier_max_vert_r), 6),
        "arena_exclusion_skipped_cards": arena_exclusion_skipped,
        "arena_exclusion_late_skipped_cards": arena_exclusion_late_skipped,
        "arena_exclusion_late_edge_hits": arena_exclusion_late_edge_hits,
        "arena_exclusion_late_penlight_hits": arena_exclusion_late_penlight_hits,
        "arena_bottom_z_errors": arena_bottom_z_errors,
        "tier_bottom_z_errors": tier_bottom_z_errors,
        "tier_aisle_skipped_cards": tier_aisle_skipped,
        "tier_aisle_violations": tier_aisle_violations,
        "tier_aisle_min_arc_distance": round(tier_aisle_min_dist, 6),
        "slice_az_violations": slice_az_violations,
        "flipped_count": flipped_count,
        "cell_counts": cell_counts,
        "slice_stats": {f"{s}-{g}": stats for (s, g), stats in slice_stats.items()},
    }
    return crowd_meshes, pen_meshes, placement_checks


def verify_mesh_object(
    obj: bpy.types.Object,
    expected_quads: int,
    sector: str,
    group: int,
    check_slice_az: bool,
    tiers_mod: ModuleType | None = None,
) -> dict[str, object]:
    mesh = obj.data
    mat_w = obj.matrix_world

    if len(mesh.polygons) != expected_quads:
        raise RuntimeError(
            f"{obj.name}: polygon count mismatch (got {len(mesh.polygons)}, expected {expected_quads})"
        )

    min_dot = float("inf")
    failed_normals = 0
    slice_az_failed = 0
    z_base_failed = 0
    tier_aisle_failed = 0
    exclusion_zone_verts = 0
    min_vert_r = float("inf")
    max_vert_r = 0.0
    world_xy: list[tuple[float, float]] = []

    for vert in mesh.vertices:
        co = mat_w @ vert.co
        world_xy.append((float(co.x), float(co.y)))
        r = math.hypot(co.x, co.y)
        if r < min_vert_r:
            min_vert_r = r
        if r > max_vert_r:
            max_vert_r = r
        if is_in_exclusion_zone(float(co.x), float(co.y)):
            exclusion_zone_verts += 1

    mesh.calc_loop_triangles()
    exclusion_zone_tris = sum(
        1
        for tri in mesh.loop_triangles
        if footprint_hits_exclusion_zone([world_xy[vi] for vi in tri.vertices])
    )

    allowed_tier_z_bases: list[float] = []
    aisle_step = 22.5
    if tiers_mod is not None:
        tier_front_z = float(tiers_mod.TIER_FRONT_Z)
        row_rise = float(tiers_mod.ROW_RISE)
        row_count = int(tiers_mod.ROW_COUNT)
        aisle_step = float(tiers_mod.AISLE_AZ_STEP)
        allowed_tier_z_bases = [
            tier_front_z + row_rise * i - CARD_BOTTOM_SINK for i in range(row_count)
        ]

    for poly in mesh.polygons:
        center = mat_w @ poly.center
        dot_val = float(poly.normal.x * (-center.x) + poly.normal.y * (-center.y))
        if dot_val < min_dot:
            min_dot = dot_val
        if dot_val <= 0.0:
            failed_normals += 1

        if check_slice_az:
            az = azimuth_deg(float(center.x), float(center.y))
            if not is_in_slice(az, sector, group):
                slice_az_failed += 1

            # Verify bottom edge z of this quad.
            poly_zs = [float((mat_w @ mesh.vertices[vi].co).z) for vi in poly.vertices]
            min_z = min(poly_zs)
            if abs(min_z - (-CARD_BOTTOM_SINK)) <= 1e-4:
                pass
            elif allowed_tier_z_bases:
                if min(abs(min_z - z_exp) for z_exp in allowed_tier_z_bases) > 1e-4:
                    z_base_failed += 1
                if aisle_arc_distance(float(center.x), float(center.y), aisle_step) < (
                    TIER_AISLE_CLEARANCE - 1e-6
                ):
                    tier_aisle_failed += 1
            else:
                z_base_failed += 1

    uv_layer = mesh.uv_layers.active
    if uv_layer is None:
        raise RuntimeError(f"{obj.name}: missing active UV layer.")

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

    if failed_normals > 0:
        raise RuntimeError(
            f"{obj.name}: normal check failed on {failed_normals} faces (min dot={min_dot:.6f})."
        )
    if uv_out_of_range > 0:
        raise RuntimeError(f"{obj.name}: UV out of [0, 1] on {uv_out_of_range} loops.")
    if slice_az_failed > 0:
        raise RuntimeError(f"{obj.name}: {slice_az_failed} cards outside sector/group azimuth range.")
    if z_base_failed > 0:
        raise RuntimeError(f"{obj.name}: {z_base_failed} cards have unexpected bottom z.")
    if tier_aisle_failed > 0:
        raise RuntimeError(f"{obj.name}: {tier_aisle_failed} tier cards inside aisle clearance.")
    if exclusion_zone_verts > 0:
        raise RuntimeError(
            f"{obj.name}: {exclusion_zone_verts} vertices inside south ramp exclusion zone."
        )
    if exclusion_zone_tris > 0:
        raise RuntimeError(
            f"{obj.name}: {exclusion_zone_tris} triangles touch the south ramp exclusion zone "
            "in top view."
        )

    return {
        "object": obj.name,
        "parent": obj.parent.name if obj.parent is not None else None,
        "quads": len(mesh.polygons),
        "triangles_expected": len(mesh.polygons) * 2,
        "vertices": len(mesh.vertices),
        "min_vertex_radius": round(min_vert_r, 6),
        "max_vertex_radius": round(max_vert_r, 6),
        "exclusion_zone_vertices": exclusion_zone_verts,
        "exclusion_zone_triangles": exclusion_zone_tris,
        "normal_dot_neg_p_xy_min": round(min_dot, 6),
        "uv_u_range": [round(u_min, 6), round(u_max, 6)],
        "uv_v_range": [round(v_min, 6), round(v_max, 6)],
    }


def main() -> None:
    args = parse_args(sys.argv)
    output_path = Path(args.output).resolve()
    atlas_json_path = Path(args.atlas_json).resolve()

    tiers_mod = load_tiers_module()
    penlights_by_cell = load_atlas_metadata(atlas_json_path)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    collection = bpy.data.collections.new(COLLECTION_NAME)
    scene.collection.children.link(collection)

    crowd_material = create_constant_material(CROWD_MATERIAL_NAME, CROWD_MATERIAL_COLOR)
    penlight_materials = [
        create_constant_material(f"Penlight{g}", PENLIGHT_MATERIAL_COLOR)
        for g in range(GROUP_COUNT)
    ]

    crowd_meshes, pen_meshes, placement_checks = build_crowd_and_penlights(
        tiers_mod=tiers_mod,
        penlights_by_cell=penlights_by_cell,
    )

    slice_stats = placement_checks["slice_stats"]
    assert isinstance(slice_stats, dict)

    identity = mathutils.Matrix.Identity(4)
    crowd_objects: dict[tuple[str, int], bpy.types.Object] = {}
    pen_objects: dict[tuple[str, int], bpy.types.Object] = {}

    for sector in SECTORS:
        for group in range(GROUP_COUNT):
            key = (sector, group)
            c_mesh = crowd_meshes[key]
            c_mesh.materials.append(crowd_material)

            c_obj = bpy.data.objects.new(f"crowd-{sector}-{group}", c_mesh)
            collection.objects.link(c_obj)
            c_obj.location = (0.0, 0.0, 0.0)
            c_obj.rotation_euler = (0.0, 0.0, 0.0)
            c_obj.scale = (1.0, 1.0, 1.0)
            crowd_objects[key] = c_obj

            p_mesh = pen_meshes[key]
            p_mesh.materials.append(penlight_materials[group])

            p_obj = bpy.data.objects.new(f"penlight-{sector}-{group}", p_mesh)
            collection.objects.link(p_obj)
            p_obj.parent = c_obj
            p_obj.matrix_parent_inverse = identity.copy()
            p_obj.location = (0.0, 0.0, 0.0)
            p_obj.rotation_euler = (0.0, 0.0, 0.0)
            p_obj.scale = (1.0, 1.0, 1.0)
            pen_objects[key] = p_obj

    bpy.context.view_layer.update()

    # Validate placement invariants before saving.
    if float(placement_checks["arena_min_vertex_radius"]) < ARENA_MIN_VERTEX_RADIUS:
        raise RuntimeError(
            f"Arena min vertex radius {placement_checks['arena_min_vertex_radius']} < {ARENA_MIN_VERTEX_RADIUS}"
        )
    if float(placement_checks["arena_penlight_min_vertex_radius"]) < ARENA_MIN_VERTEX_RADIUS:
        raise RuntimeError(
            "Arena penlight min vertex radius "
            f"{placement_checks['arena_penlight_min_vertex_radius']} < {ARENA_MIN_VERTEX_RADIUS}"
        )
    if float(placement_checks["arena_max_vertex_radius"]) >= float(tiers_mod.TIER_FRONT_R):
        raise RuntimeError(
            f"Arena max vertex radius {placement_checks['arena_max_vertex_radius']} >= {tiers_mod.TIER_FRONT_R}"
        )
    if int(placement_checks["arena_bottom_z_errors"]) > 0:
        raise RuntimeError("Arena card bottom z error detected.")
    if int(placement_checks["tier_bottom_z_errors"]) > 0:
        raise RuntimeError("Tier card bottom z error detected.")
    if int(placement_checks["tier_aisle_violations"]) > 0:
        raise RuntimeError("Tier card aisle clearance violation detected.")
    if int(placement_checks["slice_az_violations"]) > 0:
        raise RuntimeError("Card slice azimuth violation detected.")

    per_slice_report: list[dict[str, object]] = []
    totals = {
        "arena_cards": 0,
        "tier_cards": 0,
        "total_cards": 0,
        "crowd_triangles": 0,
        "arena_penlights": 0,
        "tier_penlights": 0,
        "total_penlights": 0,
        "penlight_triangles": 0,
        "total_triangles": 0,
    }

    total_exclusion_zone_verts = 0
    total_exclusion_zone_tris = 0
    for sector in SECTORS:
        for group in range(GROUP_COUNT):
            key = (sector, group)
            st = slice_stats[f"{sector}-{group}"]
            c_obj = crowd_objects[key]
            p_obj = pen_objects[key]

            c_metrics = verify_mesh_object(
                obj=c_obj,
                expected_quads=int(st["total_cards"]),
                sector=sector,
                group=group,
                check_slice_az=True,
                tiers_mod=tiers_mod,
            )
            p_metrics = verify_mesh_object(
                obj=p_obj,
                expected_quads=int(st["total_penlights"]),
                sector=sector,
                group=group,
                check_slice_az=False,
            )
            total_exclusion_zone_verts += int(c_metrics["exclusion_zone_vertices"]) + int(
                p_metrics["exclusion_zone_vertices"]
            )
            total_exclusion_zone_tris += int(c_metrics["exclusion_zone_triangles"]) + int(
                p_metrics["exclusion_zone_triangles"]
            )
            if p_obj.parent is not c_obj:
                raise RuntimeError(f"{p_obj.name} parent is not {c_obj.name}")

            totals["arena_cards"] += int(st["arena_cards"])
            totals["tier_cards"] += int(st["tier_cards"])
            totals["total_cards"] += int(st["total_cards"])
            totals["crowd_triangles"] += int(c_metrics["triangles_expected"])
            totals["arena_penlights"] += int(st["arena_penlights"])
            totals["tier_penlights"] += int(st["tier_penlights"])
            totals["total_penlights"] += int(st["total_penlights"])
            totals["penlight_triangles"] += int(p_metrics["triangles_expected"])
            totals["total_triangles"] += (
                int(c_metrics["triangles_expected"]) + int(p_metrics["triangles_expected"])
            )

            per_slice_report.append(
                {
                    "slice": f"{sector}-{group}",
                    "arena_cards": st["arena_cards"],
                    "tier_cards": st["tier_cards"],
                    "total_cards": st["total_cards"],
                    "crowd_triangles": c_metrics["triangles_expected"],
                    "arena_penlights": st["arena_penlights"],
                    "tier_penlights": st["tier_penlights"],
                    "total_penlights": st["total_penlights"],
                    "penlight_triangles": p_metrics["triangles_expected"],
                    "crowd_normal_dot_min": c_metrics["normal_dot_neg_p_xy_min"],
                    "penlight_normal_dot_min": p_metrics["normal_dot_neg_p_xy_min"],
                    "crowd_uv_u": c_metrics["uv_u_range"],
                    "crowd_uv_v": c_metrics["uv_v_range"],
                    "penlight_uv_u": p_metrics["uv_u_range"],
                    "penlight_uv_v": p_metrics["uv_v_range"],
                }
            )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path))

    # Reopen saved .blend to confirm datablocks and hierarchy persisted cleanly.
    bpy.ops.wm.open_mainfile(filepath=str(output_path))
    reopened_col = bpy.data.collections.get(COLLECTION_NAME)
    expected_mats = [CROWD_MATERIAL_NAME] + [f"Penlight{g}" for g in range(GROUP_COUNT)]
    missing_mats = [m for m in expected_mats if bpy.data.materials.get(m) is None]
    missing_objs: list[str] = []
    bad_parents: list[str] = []
    for sector in SECTORS:
        for group in range(GROUP_COUNT):
            c_name = f"crowd-{sector}-{group}"
            p_name = f"penlight-{sector}-{group}"
            rc = bpy.data.objects.get(c_name)
            rp = bpy.data.objects.get(p_name)
            if rc is None:
                missing_objs.append(c_name)
            if rp is None:
                missing_objs.append(p_name)
            elif rc is not None and rp.parent is not rc:
                bad_parents.append(p_name)

    if reopened_col is None or missing_mats or missing_objs or bad_parents:
        raise RuntimeError(
            "Reopened .blend verification failed: "
            f"col={reopened_col is not None}, missing_mats={missing_mats}, "
            f"missing_objs={missing_objs}, bad_parents={bad_parents}"
        )

    summary = {
        "output": str(output_path),
        "atlas_json": str(atlas_json_path),
        "collection": COLLECTION_NAME,
        "materials": [m.name for m in bpy.data.materials],
        "seed": RANDOM_SEED,
        "arena_seed": ARENA_RANDOM_SEED,
        "totals": totals,
        "checks": {
            "v1_arena_dry_run_cards": placement_checks["v1_arena_dry_run_cards"],
            "arena_rows_generated": placement_checks["arena_rows_generated"],
            "arena_min_center_radius": placement_checks["arena_min_center_radius"],
            "arena_min_vertex_radius": placement_checks["arena_min_vertex_radius"],
            "arena_penlight_min_vertex_radius": placement_checks["arena_penlight_min_vertex_radius"],
            "arena_max_center_radius": placement_checks["arena_max_center_radius"],
            "arena_max_vertex_radius": placement_checks["arena_max_vertex_radius"],
            "tier_max_vertex_radius": placement_checks["tier_max_vertex_radius"],
            "all_cards_max_vertex_radius": placement_checks["all_cards_max_vertex_radius"],
            "arena_exclusion_skipped_cards": placement_checks["arena_exclusion_skipped_cards"],
            "arena_exclusion_late_skipped_cards": placement_checks[
                "arena_exclusion_late_skipped_cards"
            ],
            "arena_exclusion_late_edge_hits": placement_checks["arena_exclusion_late_edge_hits"],
            "arena_exclusion_late_penlight_hits": placement_checks[
                "arena_exclusion_late_penlight_hits"
            ],
            "exclusion_zone_vertices": total_exclusion_zone_verts,
            "exclusion_zone_triangles": total_exclusion_zone_tris,
            "arena_bottom_z_errors": placement_checks["arena_bottom_z_errors"],
            "tier_bottom_z_errors": placement_checks["tier_bottom_z_errors"],
            "tier_aisle_skipped_cards": placement_checks["tier_aisle_skipped_cards"],
            "tier_aisle_violations": placement_checks["tier_aisle_violations"],
            "tier_aisle_min_arc_distance": placement_checks["tier_aisle_min_arc_distance"],
            "slice_az_violations": placement_checks["slice_az_violations"],
            "flipped_count": placement_checks["flipped_count"],
        },
        "slices": per_slice_report,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
