"""Split an imported Meshy moving head into Base, Yoke and Head with pivots at their origins.

Input is the .blend written by blender/meshy_import.py (one mesh object, one material and the
four packed PNG maps). The mesh is cut with planes perpendicular to the rotation axes:

- pan cut: the horizontal plane z = --pan-cut through the neck between the base and the yoke;
- tilt cuts: the planes x = +/- --tilt-cut through the hubs between the yoke arms and the head.
  Only faces whose vertices all lie above z = --tilt-above are cut, so the yoke crossbar under
  the head stays whole.

Coordinates are Blender metres (Resonite (x, y, z) = Blender (x, z, y)). At each cut the
section is fitted with a circle (the rotation axis passes through its centre), the cut vertices
within --snap-tolerance of the circle are moved onto it so that the two sides still meet after
rotating, and each open section is closed with a flat cap. Caps take one UV: that of the darkest
base-colour texel among the cut loops. The faces are then grouped by connectivity (welded by
position, not across the cuts): below the pan cut is Base, the pieces lying between the tilt
planes are Head, the rest is Yoke.

The model is moved so that the pan axis passes through the origin. The result is a hierarchy of
mesh objects with identity rotation (the generated pose is rotation 0):

    Base  origin on the pan axis at the floor (z = 0)
      Yoke  origin on the pan axis at the pan cut; pans around its local Z (Resonite Y)
        Head  origin at the midpoint of the two hub centres; tilts around its local X (Resonite X)

With --texture-size N every image is scaled to N x N and packed again. The script also searches
the tilt range in 1 degree steps for which the head does not intersect the yoke or the base
(faces within 3 mm of a cut are left out of the test). A JSON summary goes to stdout. Besides
the cuts, pivots and lens direction it gives the lens centre in Head's local coordinates (the
middle of the front rim's extent in the rim plane), the head's lowest point over the free tilt
range, and for each part the largest horizontal distance from the pan axis (for Head, over the
free tilt range).

The script stops with an exception, before it writes the .blend, when the input or the result
does not fit these assumptions:

- the input has one mesh object with an identity transform, one material and one packed image
  for each of base_color, metallic, roughness and normal;
- each section is close to a circle (at least a third of its points within --snap-tolerance)
  and the two hub centres are within 5 mm of each other;
- no group put into Yoke reaches below the pan cut; every face at a cut lies on one side of it
  and belongs to the part expected there (Base below the pan cut, Yoke above it, Head inside
  the tilt cuts, Yoke outside them); each part is one body touching all its cuts (Base: pan;
  Yoke: pan and both tilt cuts; Head: both tilt cuts), plus loose pieces that touch no cut; the
  largest group is Head;
- each cap closes its cut (no open edge left on the cut plane);
- the head does not intersect the yoke or the base at rotation 0 and tilts at least 45 degrees
  each way before it does, and at every angle of that free tilt range the head stays above the
  pan cut (the pan needs no test: Base lies below the pan cut, Yoke above it, Head above it at
  every free tilt, and panning keeps heights);
- the head's long axis is within 45 degrees of the front (-y).

After saving, the script opens the file again and stops if the hierarchy, the packing or the
image sizes differ; the written .blend is then left in place.

Usage via ResoLoop CLI:
    resoloop blender run blender/meshy_parts.py --blend blender/local/movinghead-v2-import.blend \\
        --arg=--output --arg=blender/local/movinghead-v2.blend \\
        --arg=--pan-cut --arg=0.230 \\
        --arg=--tilt-cut --arg=0.212 --arg=--tilt-above --arg=0.47 \\
        --arg=--texture-size --arg=1024 \\
        --json
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import mathutils
import numpy as np
from mathutils.bvhtree import BVHTree

PART_NAMES = ("Base", "Yoke", "Head")
# Plane ids: 1 = pan cut, 2 = tilt cut at +x, 3 = tilt cut at -x.
# Part expected on each side of a cut (index from cut_side: 0 = below / inside, 1 = above / outside).
CUT_SIDE_PARTS = {1: (0, 1), 2: (2, 1), 3: (2, 1)}
PART_CUTS = {0: {1}, 1: {1, 2, 3}, 2: {2, 3}}
REQUIRED_MAPS = ("base_color", "metallic", "roughness", "normal")
WELD_DISTANCE = 1e-5
EPS = 1e-5
CUT_CLEARANCE = 0.003
TILT_STEP_DEG = 1
MIN_TILT_DEG = 45
MAX_LENS_ANGLE_DEG = 45
NORMAL_ATTR = "_meshy_parts_normal"


def parse_args(argv: list[str]) -> argparse.Namespace:
    script_args = argv[argv.index("--") + 1 :] if "--" in argv else []
    parser = argparse.ArgumentParser(description="Split a Meshy moving head into Base, Yoke and Head.")
    parser.add_argument("--output", required=True, help="Path to the output .blend file.")
    parser.add_argument("--pan-cut", type=float, required=True, help="Height (Blender z, m) of the cut between base and yoke.")
    parser.add_argument("--tilt-cut", type=float, required=True, help="Distance |x| (m) of the two cuts between the arms and the head.")
    parser.add_argument("--tilt-above", type=float, required=True, help="Only faces above this height (m) get the tilt cuts.")
    parser.add_argument("--snap-tolerance", type=float, default=0.004, help="Cut vertices this close (m) to the fitted circle are moved onto it.")
    parser.add_argument("--texture-size", type=int, default=None, help="Scale every image to N x N (default: keep).")
    args = parser.parse_args(script_args)
    if min(args.pan_cut, args.tilt_cut, args.tilt_above, args.snap_tolerance) <= 0.0:
        parser.error("--pan-cut, --tilt-cut, --tilt-above and --snap-tolerance must be positive")
    if args.tilt_above <= args.pan_cut:
        parser.error("--tilt-above must be above --pan-cut")
    if args.texture_size is not None and args.texture_size <= 0:
        parser.error("--texture-size must be positive")
    return args


def fit_circle(points: np.ndarray, tolerance: float) -> dict[str, object]:
    """Fit a circle to 2D points, dropping the worst tenth of the points until all kept ones lie within tolerance."""
    keep = np.ones(len(points), dtype=bool)
    while True:
        p = points[keep]
        if len(p) < max(8, len(points) // 3):
            raise ValueError(f"the section is not close to a circle ({len(p)} of {len(points)} points left)")
        a = np.c_[2.0 * p[:, 0], 2.0 * p[:, 1], np.ones(len(p))]
        b = (p**2).sum(1)
        (cx, cy, c), *_ = np.linalg.lstsq(a, b, rcond=None)
        r = math.sqrt(c + cx * cx + cy * cy)
        resid = np.abs(np.hypot(points[:, 0] - cx, points[:, 1] - cy) - r)
        if resid[keep].max() <= tolerance:
            break
        keep &= resid <= max(tolerance, float(np.percentile(resid[keep], 90)))
    signed = np.hypot(points[:, 0] - cx, points[:, 1] - cy) - r
    return {
        "center": (float(cx), float(cy)),
        "radius": float(r),
        "points": int(len(points)),
        "on_circle": int(keep.sum()),
        "residual_rms_m": float(np.sqrt(np.mean(signed[keep] ** 2))),
        "residual_max_m": float(np.max(np.abs(signed[keep]))),
        "off_circle_max_m": float(np.max(signed)),
    }


def bisect(bm: bmesh.types.BMesh, faces: list[bmesh.types.BMFace], co: tuple[float, ...], no: tuple[float, ...]) -> list[bmesh.types.BMVert]:
    edges = list({e for f in faces for e in f.edges})
    verts = list({v for f in faces for v in f.verts})
    result = bmesh.ops.bisect_plane(bm, geom=[*faces, *edges, *verts], dist=1e-7, plane_co=co, plane_no=no)
    return [g for g in result["geom_cut"] if isinstance(g, bmesh.types.BMVert)]


def snap_to_circle(verts: list[bmesh.types.BMVert], axes: tuple[int, int], center: tuple[float, float], radius: float, tolerance: float) -> float:
    moved = 0.0
    for v in verts:
        du, dv = v.co[axes[0]] - center[0], v.co[axes[1]] - center[1]
        d = math.hypot(du, dv)
        if d > 0.0 and abs(d - radius) < tolerance:
            moved = max(moved, abs(d - radius))
            v.co[axes[0]] = center[0] + du / d * radius
            v.co[axes[1]] = center[1] + dv / d * radius
    return moved


class UnionFind:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))

    def find(self, a: int) -> int:
        while self.parent[a] != a:
            self.parent[a] = self.parent[self.parent[a]]
            a = self.parent[a]
        return a

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[ra] = rb


def cut_side(plane_id: int, co: mathutils.Vector, pan_z: float, tilt_x: float) -> int:
    """0 below the pan cut or inside a tilt cut (towards x = 0), 1 above or outside."""
    if plane_id == 1:
        return int(co.z > pan_z)
    if plane_id == 2:
        return int(co.x > tilt_x)
    return int(co.x < -tilt_x)


def classify(
    bm: bmesh.types.BMesh, plane_layer: bmesh.types.BMLayerItem, pan_z: float, tilt_x: float
) -> tuple[dict[int, int], list[dict[str, object]]]:
    """Group faces by connectivity that does not pass through cut vertices; map each face index to a part index.

    Raises RuntimeError when the groups do not fit the parts (see check_classification).
    """
    bm.verts.index_update()
    bm.faces.index_update()
    on_plane = {v.index for v in bm.verts if v[plane_layer]}
    uf = UnionFind(len(bm.verts))
    by_position: dict[tuple[int, int, int], int] = {}
    for v in bm.verts:
        if v.index in on_plane:
            continue
        key = (round(v.co.x / WELD_DISTANCE), round(v.co.y / WELD_DISTANCE), round(v.co.z / WELD_DISTANCE))
        if key in by_position:
            uf.union(v.index, by_position[key])
        else:
            by_position[key] = v.index
    face_root: dict[int, int] = {}
    loose: list[bmesh.types.BMFace] = []
    for f in bm.faces:
        off = [v.index for v in f.verts if v.index not in on_plane]
        if not off:
            loose.append(f)
            continue
        for a, b in itertools.pairwise(off):
            uf.union(a, b)
    for f in bm.faces:
        off = [v.index for v in f.verts if v.index not in on_plane]
        if off:
            face_root[f.index] = uf.find(off[0])
    groups: dict[int, list[bmesh.types.BMFace]] = {}
    for f in bm.faces:
        if f.index in face_root:
            groups.setdefault(face_root[f.index], []).append(f)
    face_part: dict[int, int] = {}
    components = []
    yoke_low = []
    for faces in sorted(groups.values(), key=len, reverse=True):
        co = np.array([v.co[:] for f in faces for v in f.verts])
        lo, hi = co.min(0), co.max(0)
        if hi[2] <= pan_z + EPS:
            part = 0
        elif lo[2] >= pan_z - EPS and np.abs(co[:, 0]).max() <= tilt_x + EPS:
            part = 2
        else:
            part = 1
        for f in faces:
            face_part[f.index] = part
        cuts = sorted({v[plane_layer] for f in faces for v in f.verts if v[plane_layer]})
        components.append(
            {
                "part": PART_NAMES[part],
                "faces": len(faces),
                "cuts": cuts,
                "min": [round(float(x), 4) for x in lo],
                "max": [round(float(x), 4) for x in hi],
            }
        )
        if part == 1 and lo[2] < pan_z - EPS:
            yoke_low.append(components[-1])
    for f in loose:
        neighbours = [face_part[g.index] for e in f.edges for g in e.link_faces if g.index in face_part]
        if not neighbours:
            raise RuntimeError(f"face {f.index} lies on a cut and touches no other face")
        face_part[f.index] = max(set(neighbours), key=neighbours.count)
    check_classification(bm, plane_layer, face_part, components, yoke_low, pan_z, tilt_x)
    return face_part, components


def check_classification(
    bm: bmesh.types.BMesh,
    plane_layer: bmesh.types.BMLayerItem,
    face_part: dict[int, int],
    components: list[dict[str, object]],
    yoke_low: list[dict[str, object]],
    pan_z: float,
    tilt_x: float,
) -> None:
    """Stop unless the cuts separate the parts the way classify assumes.

    - no Yoke group reaches below the pan cut (classify puts every group it cannot place into Yoke);
    - every face at a cut lies on one side of it and belongs to the part expected on that side;
    - each part has exactly one group that touches cuts (its body), and that body touches all the
      part's cuts, so no part is empty or split into several bodies;
    - the largest group belongs to Head (the head body).
    """
    if yoke_low:
        raise RuntimeError(f"groups put into Yoke reach below the pan cut (the cut does not separate them): {yoke_low[:3]}")
    spanning: dict[int, int] = {}
    wrong: dict[tuple[int, int, str], int] = {}
    for f in bm.faces:
        off = [v for v in f.verts if not v[plane_layer]]
        if not off:
            continue
        for plane_id in {v[plane_layer] for v in f.verts if v[plane_layer]}:
            sides = {cut_side(plane_id, v.co, pan_z, tilt_x) for v in off}
            if len(sides) > 1:
                spanning[plane_id] = spanning.get(plane_id, 0) + 1
                continue
            side = sides.pop()
            if face_part[f.index] != CUT_SIDE_PARTS[plane_id][side]:
                key = (plane_id, side, PART_NAMES[face_part[f.index]])
                wrong[key] = wrong.get(key, 0) + 1
    if spanning:
        raise RuntimeError(f"faces at a cut lie on both sides of it (cut: count): {spanning}")
    if wrong:
        detail = {f"cut {p} side {s} ({PART_NAMES[CUT_SIDE_PARTS[p][s]]} expected)": f"{n} {got} faces" for (p, s, got), n in wrong.items()}
        raise RuntimeError(f"faces at a cut belong to the wrong part: {detail}")
    for part, name in enumerate(PART_NAMES):
        bodies = [c for c in components if c["part"] == name and c["cuts"]]
        if len(bodies) != 1 or set(bodies[0]["cuts"]) != PART_CUTS[part]:
            raise RuntimeError(f"{name} must be one body touching cuts {sorted(PART_CUTS[part])}; groups touching cuts: {bodies[:3]}")
    if components[0]["part"] != "Head":
        raise RuntimeError(f"the largest group is not Head: {components[0]}")


def darkest_uv(bm: bmesh.types.BMesh, verts: list[bmesh.types.BMVert], pixels: np.ndarray) -> tuple[float, float]:
    uv_layer = bm.loops.layers.uv.active
    h, w = pixels.shape[:2]
    best = None
    for v in verts:
        for loop in v.link_loops:
            u, t = loop[uv_layer].uv
            px = pixels[min(h - 1, max(0, int((t % 1.0) * h))), min(w - 1, max(0, int((u % 1.0) * w)))]
            lum = 0.2126 * px[0] + 0.7152 * px[1] + 0.0722 * px[2]
            if best is None or lum < best[0]:
                best = (lum, (float(u), float(t)))
    if best is None:
        raise RuntimeError("no loops at a cut to take a cap UV from")
    return best[1]


def build_part(
    source: bpy.types.Mesh,
    part: int,
    planes: list[tuple[int, mathutils.Vector, mathutils.Vector]],
    pixels: np.ndarray,
) -> tuple[bpy.types.Mesh, dict[str, object]]:
    """Copy one part's faces into a new mesh and close its cuts with flat caps.

    planes holds (plane id, point, outward normal of this part's cap) for the cuts this part touches.
    """
    bm = bmesh.new()
    bm.from_mesh(source)
    part_layer = bm.faces.layers.int["_part"]
    plane_layer = bm.verts.layers.int["_plane"]
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[part_layer] != part], context="FACES")
    uv_layer = bm.loops.layers.uv.active
    cap_faces: set[bmesh.types.BMFace] = set()
    caps = []
    for plane_id, _co, outward in planes:
        ring = [v for v in bm.verts if v[plane_layer] == plane_id]
        if not ring:
            raise RuntimeError(f"{PART_NAMES[part]} has no vertices on cut {plane_id}")
        uv = darkest_uv(bm, ring, pixels)
        bmesh.ops.remove_doubles(bm, verts=ring, dist=WELD_DISTANCE)
        ring = [v for v in bm.verts if v.is_valid and v[plane_layer] == plane_id]
        edges = [e for e in bm.edges if e.is_boundary and all(v[plane_layer] == plane_id for v in e.verts)]
        filled = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges, normal=outward)
        new_faces = [g for g in filled["geom"] if isinstance(g, bmesh.types.BMFace)]
        flip = [f for f in new_faces if f.normal.dot(outward) < 0.0]
        if flip:
            bmesh.ops.reverse_faces(bm, faces=flip)
        for f in new_faces:
            f.smooth = False
            f.material_index = 0
            for loop in f.loops:
                loop[uv_layer].uv = uv
        cap_faces.update(new_faces)
        left = [e for e in bm.edges if e.is_boundary and all(v[plane_layer] == plane_id for v in e.verts)]
        if not new_faces or left:
            raise RuntimeError(
                f"{PART_NAMES[part]}: the cap does not close cut {plane_id} ({len(new_faces)} cap triangles, {len(left)} open edges left)"
            )
        caps.append(
            {
                "cut": plane_id,
                "ring_vertices": len(ring),
                "cap_triangles": len(new_faces),
                "open_edges_left": len(left),
                "uv": [round(uv[0], 5), round(uv[1], 5)],
            }
        )
    bm.faces.index_update()
    cap_index = {f.index for f in cap_faces}
    mesh = bpy.data.meshes.new(f"MovingHead_{PART_NAMES[part]}")
    bm.to_mesh(mesh)
    bm.free()

    normal_attr = mesh.attributes[NORMAL_ATTR]
    normals = np.empty(len(mesh.loops) * 3)
    normal_attr.data.foreach_get("vector", normals)
    normals = normals.reshape(-1, 3)
    for poly in mesh.polygons:
        if poly.index in cap_index:
            normals[poly.loop_start : poly.loop_start + poly.loop_total] = poly.normal[:]
    length = np.linalg.norm(normals, axis=1, keepdims=True)
    normals = normals / np.where(length > 0.0, length, 1.0)
    mesh.normals_split_custom_set([tuple(n) for n in normals])
    for name in (NORMAL_ATTR, "_part", "_plane"):
        mesh.attributes.remove(mesh.attributes[name])
    return mesh, {"triangles": len(mesh.polygons), "vertices": len(mesh.vertices), "caps": caps}


def scale_images(size: int) -> list[dict[str, object]]:
    out = []
    for img in bpy.data.images:
        if img.size[0] != size or img.size[1] != size:
            colorspace = img.colorspace_settings.name
            img.scale(size, size)
            img.pack()
            img.colorspace_settings.name = colorspace
        out.append({"name": img.name, "size": [img.size[0], img.size[1]]})
    return out


def triangles_world(obj: bpy.types.Object, skip) -> tuple[list[mathutils.Vector], list[tuple[int, ...]]]:
    me = obj.data
    mw = obj.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons if not skip([verts[i] for i in p.vertices])]
    return verts, polys


def rotated_tree(verts: list[mathutils.Vector], polys: list[tuple[int, ...]], matrix: mathutils.Matrix) -> BVHTree:
    return BVHTree.FromPolygons([matrix @ v for v in verts], polys)


def collision_checks(
    base: bpy.types.Object, yoke: bpy.types.Object, head: bpy.types.Object, pan_z: float, tilt_x: float, shift_x: float, tilt_axis: mathutils.Vector
) -> dict[str, object]:
    def near_pan(vs):
        return any(abs(v.z - pan_z) < CUT_CLEARANCE for v in vs)

    def near_tilt(vs):
        return any(abs(abs(v.x - shift_x) - tilt_x) < CUT_CLEARANCE for v in vs)

    bv, bp = triangles_world(base, near_pan)
    yv, yp = triangles_world(yoke, lambda vs: near_pan(vs) or near_tilt(vs))
    hv, hp = triangles_world(head, near_tilt)
    base_tree = BVHTree.FromPolygons(bv, bp)
    yoke_tree = BVHTree.FromPolygons(yv, yp)

    def head_hits(deg: float) -> int:
        m = mathutils.Matrix.Translation(tilt_axis) @ mathutils.Matrix.Rotation(math.radians(deg), 4, "X") @ mathutils.Matrix.Translation(-tilt_axis)
        tree = rotated_tree(hv, hp, m)
        return len(tree.overlap(yoke_tree)) + len(tree.overlap(base_tree))

    head_co = np.array([v[:] for v in hv])
    pivot = np.array(tilt_axis[:])

    def head_at(deg: float) -> np.ndarray:
        """All head vertices tilted by deg about the tilt axis (the rotation head_hits uses)."""
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        d = head_co - pivot
        out = head_co.copy()
        out[:, 1] = pivot[1] + d[:, 1] * c - d[:, 2] * s
        out[:, 2] = pivot[2] + d[:, 1] * s + d[:, 2] * c
        return out

    def reach(co: np.ndarray) -> float:
        """Largest horizontal distance from the pan axis (it passes through the origin)."""
        return float(np.hypot(co[:, 0], co[:, 1]).max())

    rest = head_hits(0.0)
    if rest:
        raise RuntimeError(f"the head intersects the yoke or the base at rotation 0 ({rest} triangle pairs)")
    lowest = (float(head_co[:, 2].min()), 0)
    head_reach = (reach(head_co), 0)
    limits = {}
    for sign, label in ((1, "positive_blender_deg"), (-1, "negative_blender_deg")):
        deg = 0
        while deg < 180 and head_hits(sign * (deg + TILT_STEP_DEG)) == 0:
            deg += TILT_STEP_DEG
            tilted = head_at(sign * deg)
            low = float(tilted[:, 2].min())
            if low <= pan_z:
                raise RuntimeError(
                    f"the head reaches below the pan cut ({low:.4f} m <= {pan_z} m) when tilted {sign * deg} degrees (Blender) "
                    "without hitting anything, so panning could make it hit the base"
                )
            lowest = min(lowest, (low, sign * deg))
            head_reach = max(head_reach, (reach(tilted), sign * deg))
        limits[label] = sign * deg
    # Blender +deg about X is Resonite -deg about X (the axis mapping is a mirror).
    limits["resonite_head_x_deg"] = [-limits["positive_blender_deg"], -limits["negative_blender_deg"]]
    if min(limits["positive_blender_deg"], -limits["negative_blender_deg"]) < MIN_TILT_DEG:
        raise RuntimeError(f"the head tilts less than {MIN_TILT_DEG} degrees before it hits the yoke or the base: {limits}")
    return {
        "head_hits_at_rest": rest,
        "tilt_free_range": limits,
        "head_lowest_in_free_range": {"z_m": round(lowest[0], 5), "blender_deg": lowest[1], "resonite_deg": -lowest[1]},
        "pan_reach_radius_m": {
            "Base": round(reach(np.array([v[:] for v in bv])), 5),
            "Yoke": round(reach(np.array([v[:] for v in yv])), 5),
            "Head": round(head_reach[0], 5),
            "Head_at_resonite_deg": -head_reach[1],
        },
    }


def main() -> None:
    args = parse_args(sys.argv)
    output_path = Path(args.output).resolve()
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if len(meshes) != 1:
        raise ValueError(f"expected exactly one mesh object, found {len(meshes)}")
    obj = meshes[0]
    if obj.parent is not None or obj.matrix_world != mathutils.Matrix.Identity(4):
        raise ValueError("the mesh object must have an identity transform (run meshy_import.py first)")
    source = obj.data
    if len(source.materials) != 1:
        raise ValueError(f"expected one material, found {len(source.materials)}")
    maps = {name: [img for img in bpy.data.images if img.name.startswith(name)] for name in REQUIRED_MAPS}
    bad_maps = {name: [img.name for img in found] for name, found in maps.items() if len(found) != 1 or found[0].packed_file is None}
    if bad_maps:
        raise ValueError(f"expected one packed image for each of {list(REQUIRED_MAPS)}; problems: {bad_maps}")

    corner = np.empty(len(source.loops) * 3)
    source.corner_normals.foreach_get("vector", corner)
    attr = source.attributes.new(NORMAL_ATTR, "FLOAT_VECTOR", "CORNER")
    attr.data.foreach_set("vector", corner)

    bm = bmesh.new()
    bm.from_mesh(source)
    # Adding a layer invalidates Python references to BMesh elements, so add both before cutting.
    plane_layer = bm.verts.layers.int.new("_plane")
    part_layer = bm.faces.layers.int.new("_part")
    z_p, x_t = args.pan_cut, args.tilt_cut

    # Pan cut (plane id 1): the neck between base and yoke.
    pan_faces = [f for f in bm.faces if min(v.co.z for v in f.verts) < z_p < max(v.co.z for v in f.verts)]
    pan_ring = bisect(bm, pan_faces, (0.0, 0.0, z_p), (0.0, 0.0, 1.0))
    pan_fit = fit_circle(np.array([(v.co.x, v.co.y) for v in pan_ring]), args.snap_tolerance)
    pan_center = pan_fit["center"]
    pan_fit["snapped_max_m"] = snap_to_circle(pan_ring, (0, 1), pan_center, pan_fit["radius"], args.snap_tolerance)

    # Tilt cuts (plane ids 2 at +x and 3 at -x): the hubs between the arms and the head.
    tilt_rings = {}
    tilt_fits = {}
    for plane_id, x in ((2, x_t), (3, -x_t)):
        faces = [
            f
            for f in bm.faces
            if min(v.co.z for v in f.verts) > args.tilt_above and min(v.co.x for v in f.verts) < x < max(v.co.x for v in f.verts)
        ]
        tilt_rings[plane_id] = bisect(bm, faces, (x, 0.0, 0.0), (1.0, 0.0, 0.0))
        tilt_fits[plane_id] = fit_circle(np.array([(v.co.y, v.co.z) for v in tilt_rings[plane_id]]), args.snap_tolerance)
    c_pos, c_neg = tilt_fits[2]["center"], tilt_fits[3]["center"]
    if math.hypot(c_pos[0] - c_neg[0], c_pos[1] - c_neg[1]) > 0.005:
        raise ValueError(f"the two hub centres differ by more than 5 mm: {c_pos} and {c_neg}")
    tilt_center = (0.5 * (c_pos[0] + c_neg[0]), 0.5 * (c_pos[1] + c_neg[1]))
    for plane_id in (2, 3):
        tilt_fits[plane_id]["snapped_max_m"] = snap_to_circle(tilt_rings[plane_id], (1, 2), tilt_center, tilt_fits[plane_id]["radius"], args.snap_tolerance)

    for plane_id, ring in ((1, pan_ring), (2, tilt_rings[2]), (3, tilt_rings[3])):
        for v in ring:
            v[plane_layer] = plane_id
    face_part, components = classify(bm, plane_layer, z_p, x_t)
    for f in bm.faces:
        f[part_layer] = face_part[f.index]
    bm.to_mesh(source)
    bm.free()

    material = source.materials[0]
    base_image = maps["base_color"][0]
    w, h = base_image.size
    pixels = np.empty(w * h * base_image.channels, dtype=np.float32)
    base_image.pixels.foreach_get(pixels)
    pixels = pixels.reshape(h, w, base_image.channels)

    up, down = mathutils.Vector((0, 0, 1)), mathutils.Vector((0, 0, -1))
    plus_x, minus_x = mathutils.Vector((1, 0, 0)), mathutils.Vector((-1, 0, 0))
    pan_co = mathutils.Vector((0, 0, z_p))
    part_planes = {
        0: [(1, pan_co, up)],
        1: [(1, pan_co, down), (2, mathutils.Vector((x_t, 0, 0)), minus_x), (3, mathutils.Vector((-x_t, 0, 0)), plus_x)],
        2: [(2, mathutils.Vector((x_t, 0, 0)), plus_x), (3, mathutils.Vector((-x_t, 0, 0)), minus_x)],
    }
    shift = mathutils.Vector((-pan_center[0], -pan_center[1], 0.0))
    pivots_world = {
        0: mathutils.Vector((0.0, 0.0, 0.0)),
        1: mathutils.Vector((0.0, 0.0, z_p)),
        2: mathutils.Vector((0.0, tilt_center[0], tilt_center[1])) + mathutils.Vector((shift.x, shift.y, 0.0)),
    }
    parts: dict[int, bpy.types.Object] = {}
    part_info = {}
    for part in (0, 1, 2):
        mesh, info = build_part(source, part, part_planes[part], pixels)
        mesh.transform(mathutils.Matrix.Translation(shift - pivots_world[part]))
        mesh.update()
        mesh.materials.clear()
        mesh.materials.append(material)
        part_obj = bpy.data.objects.new(PART_NAMES[part], mesh)
        bpy.context.scene.collection.objects.link(part_obj)
        parts[part] = part_obj
        part_info[PART_NAMES[part]] = info
    for collection in list(obj.users_collection):
        collection.objects.unlink(obj)
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(source)
    parts[0].location = pivots_world[0]
    parts[1].parent = parts[0]
    parts[1].location = pivots_world[1] - pivots_world[0]
    parts[2].parent = parts[1]
    parts[2].location = pivots_world[2] - pivots_world[1]
    for part_obj in parts.values():
        part_obj.matrix_parent_inverse = mathutils.Matrix.Identity(4)
    bpy.context.view_layer.update()

    head_obj = parts[2]
    head_co = np.array([(head_obj.matrix_world @ v.co)[:] for v in head_obj.data.vertices])
    centred = head_co - head_co.mean(0)
    axis = np.linalg.svd(centred, full_matrices=False)[2][0]
    if axis[1] > 0.0:  # the lens is at the front (-y in Blender)
        axis = -axis
    lens_angle = math.degrees(math.acos(min(1.0, -float(axis[1]))))
    if lens_angle > MAX_LENS_ANGLE_DEG:
        raise RuntimeError(f"the head's long axis is {lens_angle:.1f} degrees from the front (-y); expected the lens to face -y")
    proj = centred @ axis
    front = centred[proj > proj.max() - 0.015]
    if len(front) < 3:
        raise RuntimeError(f"only {len(front)} head vertices lie at the front rim")
    rim_axes = np.linalg.svd(front - front.mean(0), full_matrices=False)[2]
    lens_normal = rim_axes[2]
    if lens_normal @ axis < 0.0:
        lens_normal = -lens_normal
    # Lens centre: the middle of the front rim's extent in the rim plane, then relative to Head's origin.
    in_plane = (front - front.mean(0)) @ rim_axes[:2].T
    lens_centre = head_co.mean(0) + front.mean(0) + rim_axes[:2].T @ ((in_plane.min(0) + in_plane.max(0)) / 2.0)
    lens_centre_local = lens_centre - np.array(pivots_world[2][:])

    collisions = collision_checks(parts[0], parts[1], parts[2], z_p, x_t, shift.x, pivots_world[2])
    pan_reach = collisions.pop("pan_reach_radius_m")

    textures = scale_images(args.texture_size) if args.texture_size else [{"name": i.name, "size": list(i.size)} for i in bpy.data.images]
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path))

    bpy.ops.wm.open_mainfile(filepath=str(output_path))
    reopened = {o.name: (o.parent.name if o.parent else None) for o in bpy.data.objects}
    expected = {"Base": None, "Yoke": "Base", "Head": "Yoke"}
    if reopened != expected:
        raise RuntimeError(f"reopened hierarchy {reopened} differs from {expected}")
    for img in bpy.data.images:
        if img.packed_file is None:
            raise RuntimeError(f"reopened image is not packed: {img.name}")
        if args.texture_size and tuple(img.size) != (args.texture_size, args.texture_size):
            raise RuntimeError(f"reopened image {img.name} is {tuple(img.size)}")

    def to_resonite(v) -> list[float]:
        return [round(float(v[0]), 5), round(float(v[2]), 5), round(float(v[1]), 5)]

    def rounded(v) -> list[float]:
        return [round(float(x), 5) for x in v]

    summary = {
        "output": str(output_path),
        "pan_cut": {"z_m": z_p, "fit": pan_fit},
        "tilt_cuts": {"x_m": x_t, "above_z_m": args.tilt_above, "fit_plus_x": tilt_fits[2], "fit_minus_x": tilt_fits[3]},
        "model_shift_blender_m": rounded(shift),
        "pivots_world_blender_m": {PART_NAMES[k]: rounded(v) for k, v in pivots_world.items()},
        "pivots_world_resonite_m": {PART_NAMES[k]: to_resonite(v) for k, v in pivots_world.items()},
        "local_positions_resonite_m": {o.name: to_resonite(o.location) for o in bpy.data.objects},
        "lens_direction_blender": {"head_long_axis": rounded(axis), "front_rim_normal": rounded(lens_normal)},
        "lens_direction_resonite": {"head_long_axis": to_resonite(axis), "front_rim_normal": to_resonite(lens_normal)},
        "lens_centre_in_head_blender_m": rounded(lens_centre_local),
        "lens_centre_in_head_resonite_m": to_resonite(lens_centre_local),
        "pan_reach_radius_m": pan_reach,
        "components": components,
        "parts": part_info,
        "collisions": collisions,
        "textures": textures,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
