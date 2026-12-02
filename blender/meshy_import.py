"""Import a Meshy GLB and separate PBR PNG maps into a clean Resonite-ready .blend.

The model is scaled uniformly to match the target height (y); if the x or z footprint
misses the target by more than 10%, a warning is added to the summary and printed to stderr.

Usage via ResoLoop CLI:
    resoloop blender run blender/meshy_import.py \\
        --arg=--glb --arg=assets/local/meshy/movinghead/a1/model.glb \\
        --arg=--textures --arg=assets/local/meshy/movinghead/a1 \\
        --arg=--size --arg=0.6,0.9,0.6 \\
        --arg=--output --arg=blender/local/movinghead.blend \\
        --arg=--name --arg=MovingHead \\
        --json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import bmesh
import bpy
import mathutils
import numpy as np


SIZE_TOLERANCE = 0.10

REQUIRED_TEXTURES = (
    ("base_color", "base_color.png", "sRGB"),
    ("metallic", "metallic.png", "Non-Color"),
    ("roughness", "roughness.png", "Non-Color"),
    ("normal", "normal.png", "Non-Color"),
)


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        script_args = argv[argv.index("--") + 1 :]
    else:
        script_args = []

    parser = argparse.ArgumentParser(
        description="Import a Meshy GLB with separate PNG textures into a .blend file."
    )
    parser.add_argument("--glb", required=True, help="Path to the input .glb file.")
    parser.add_argument(
        "--textures",
        required=True,
        help="Directory containing base_color.png, metallic.png, roughness.png, normal.png.",
    )
    parser.add_argument(
        "--size",
        required=True,
        help="Target Resonite dimensions x,y,z in metres (width,height,depth). Height (y) is preserved with uniform aspect ratio.",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output .blend file.",
    )
    parser.add_argument(
        "--name",
        default=None,
        help="Base name for the imported mesh object and material (default: output stem).",
    )
    return parser.parse_args(script_args)


def parse_size(raw: str) -> tuple[float, float, float]:
    parts = [p.strip() for p in raw.split(",")]
    if len(parts) != 3:
        raise ValueError(f"--size must be 'x,y,z' (got {raw!r})")
    values = tuple(float(p) for p in parts)
    if any(v <= 0.0 for v in values):
        raise ValueError(f"--size values must be positive (got {values})")
    return (values[0], values[1], values[2])


def load_image(path: Path, colorspace: str, require_grayscale: bool = False) -> bpy.types.Image:
    if not path.is_file():
        raise FileNotFoundError(f"Required texture not found: {path}")

    img = bpy.data.images.load(str(path.resolve()), check_existing=False)
    img.colorspace_settings.name = colorspace

    w, h = img.size[0], img.size[1]
    ch = img.channels
    if w <= 0 or h <= 0:
        raise ValueError(f"Image has invalid dimensions ({w}x{h}): {path}")

    if require_grayscale and ch >= 3:
        buf = np.empty(w * h * ch, dtype=np.float32)
        img.pixels.foreach_get(buf)
        arr = buf.reshape((h, w, ch))
        rg_diff = float(np.max(np.abs(arr[:, :, 0] - arr[:, :, 1])))
        rb_diff = float(np.max(np.abs(arr[:, :, 0] - arr[:, :, 2])))
        if max(rg_diff, rb_diff) > 1e-4:
            raise ValueError(
                f"Expected grayscale PNG for {path.name}, "
                f"but found RGB channel differences (rg={rg_diff:.5f}, rb={rb_diff:.5f})."
            )

    img.pack()
    img.colorspace_settings.name = colorspace
    return img


def configure_image_node(
    nodes: bpy.types.Nodes,
    image: bpy.types.Image,
    label: str,
    location: tuple[float, float],
) -> bpy.types.Node:
    node = nodes.new("ShaderNodeTexImage")
    node.label = label
    node.image = image
    node.interpolation = "Linear"
    node.projection = "FLAT"
    node.extension = "REPEAT"
    node.location = location
    return node


def build_pbr_material(name: str, textures_dir: Path) -> tuple[bpy.types.Material, dict[str, dict[str, object]]]:
    mat = bpy.data.materials.new(name=name)
    if mat.node_tree is None:
        mat.use_nodes = True

    tree = mat.node_tree
    nodes = tree.nodes
    links = tree.links
    nodes.clear()

    output = nodes.new("ShaderNodeOutputMaterial")
    output.location = (400.0, 0.0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100.0, 0.0)
    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

    loaded_info: dict[str, dict[str, object]] = {}
    images: dict[str, bpy.types.Image] = {}
    for key, filename, colorspace in REQUIRED_TEXTURES:
        img = load_image(
            textures_dir / filename,
            colorspace=colorspace,
            require_grayscale=key in ("metallic", "roughness"),
        )
        images[key] = img
        loaded_info[key] = {
            "name": img.name,
            "size": [img.size[0], img.size[1]],
            "colorspace": img.colorspace_settings.name,
            "packed": img.packed_file is not None,
        }

    # Base Color (sRGB -> Principled BSDF Base Color)
    base_node = configure_image_node(nodes, images["base_color"], "Base Color", (-320.0, 300.0))
    links.new(base_node.outputs["Color"], bsdf.inputs["Base Color"])

    # Metallic (Non-Color grayscale -> Principled BSDF Metallic directly)
    metallic_node = configure_image_node(nodes, images["metallic"], "Metallic", (-320.0, 40.0))
    links.new(metallic_node.outputs["Color"], bsdf.inputs["Metallic"])

    # Roughness (Non-Color grayscale -> Principled BSDF Roughness directly)
    roughness_node = configure_image_node(nodes, images["roughness"], "Roughness", (-320.0, -220.0))
    links.new(roughness_node.outputs["Color"], bsdf.inputs["Roughness"])

    # Normal (Non-Color -> Normal Map node -> Principled BSDF Normal)
    normal_tex_node = configure_image_node(nodes, images["normal"], "Normal", (-520.0, -480.0))
    normal_map_node = nodes.new("ShaderNodeNormalMap")
    normal_map_node.space = "TANGENT"
    normal_map_node.inputs["Strength"].default_value = 1.0
    normal_map_node.location = (-180.0, -480.0)
    links.new(normal_tex_node.outputs["Color"], normal_map_node.inputs["Color"])
    links.new(normal_map_node.outputs["Normal"], bsdf.inputs["Normal"])

    return mat, loaded_info


def compute_world_bounds(
    mesh_objects: list[bpy.types.Object],
) -> tuple[mathutils.Vector, mathutils.Vector]:
    mins = mathutils.Vector((float("inf"), float("inf"), float("inf")))
    maxs = mathutils.Vector((float("-inf"), float("-inf"), float("-inf")))
    found = False
    for obj in mesh_objects:
        me = obj.data
        mat_w = obj.matrix_world
        for v in me.vertices:
            co = mat_w @ v.co
            found = True
            for i in range(3):
                if co[i] < mins[i]:
                    mins[i] = co[i]
                if co[i] > maxs[i]:
                    maxs[i] = co[i]
    if not found:
        raise ValueError("Imported GLB contains no mesh vertices.")
    return mins, maxs


def collect_mesh_diagnostics(mesh_objects: list[bpy.types.Object]) -> dict[str, object]:
    total_verts = 0
    total_polys = 0
    boundary_edges = 0
    uv_seam_edges = 0
    for obj in mesh_objects:
        me = obj.data
        total_verts += len(me.vertices)
        total_polys += len(me.polygons)
        bm = bmesh.new()
        bm.from_mesh(me)
        uv_lay = bm.loops.layers.uv.active
        for e in bm.edges:
            if len(e.link_faces) == 1:
                boundary_edges += 1
            elif len(e.link_faces) == 2 and uv_lay is not None:
                f0, f1 = e.link_faces
                uvs0 = {
                    loop.vert.index: (round(loop[uv_lay].uv.x, 5), round(loop[uv_lay].uv.y, 5))
                    for loop in f0.loops
                    if loop.vert in e.verts
                }
                uvs1 = {
                    loop.vert.index: (round(loop[uv_lay].uv.x, 5), round(loop[uv_lay].uv.y, 5))
                    for loop in f1.loops
                    if loop.vert in e.verts
                }
                if uvs0 != uvs1:
                    uv_seam_edges += 1
        bm.free()
    return {
        "mesh_objects": len(mesh_objects),
        "vertices": total_verts,
        "polygons": total_polys,
        "boundary_edges": boundary_edges,
        "uv_seam_edges": uv_seam_edges,
    }


def main() -> None:
    args = parse_args(sys.argv)
    glb_path = Path(args.glb).resolve()
    textures_dir = Path(args.textures).resolve()
    output_path = Path(args.output).resolve()
    target_w, target_h, target_d = parse_size(args.size)
    base_name = args.name or output_path.stem

    if not glb_path.is_file():
        raise FileNotFoundError(f"Input GLB not found: {glb_path}")
    if not textures_dir.is_dir():
        raise NotADirectoryError(f"Textures directory not found: {textures_dir}")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    bpy.ops.import_scene.gltf(filepath=str(glb_path))

    mesh_objects = [obj for obj in bpy.data.objects if obj.type == "MESH"]
    if not mesh_objects:
        raise ValueError(f"No mesh objects found in {glb_path}")

    # Bake each object's world transform into its own mesh datablock, then remove non-mesh helpers.
    seen_meshes: set[int] = set()
    for obj in mesh_objects:
        orig_world = obj.matrix_world.copy()
        if obj.data.as_pointer() in seen_meshes:
            obj.data = obj.data.copy()
        seen_meshes.add(obj.data.as_pointer())
        obj.parent = None
        obj.matrix_world = mathutils.Matrix.Identity(4)
        obj.data.transform(orig_world)
        obj.data.update()

    for obj in list(bpy.data.objects):
        if obj.type != "MESH":
            bpy.data.objects.remove(obj, do_unlink=True)

    raw_min, raw_max = compute_world_bounds(mesh_objects)
    raw_dims = raw_max - raw_min
    if raw_dims.z <= 0.0:
        raise ValueError(f"Mesh has non-positive height: {raw_dims}")

    # Preserve aspect ratio, prioritizing target height (Resonite Y = Blender Z).
    # Place origin at the center of the bottom face (x_center, y_center, z_min -> 0, 0, 0).
    scale_factor = target_h / raw_dims.z
    center_x = 0.5 * (raw_min.x + raw_max.x)
    center_y = 0.5 * (raw_min.y + raw_max.y)
    normalize_matrix = mathutils.Matrix.Scale(scale_factor, 4) @ mathutils.Matrix.Translation(
        (-center_x, -center_y, -raw_min.z)
    )

    for idx, obj in enumerate(mesh_objects):
        obj.data.transform(normalize_matrix)
        obj.data.update()
        obj.location = (0.0, 0.0, 0.0)
        obj.rotation_euler = (0.0, 0.0, 0.0)
        obj.scale = (1.0, 1.0, 1.0)
        if len(mesh_objects) == 1:
            obj.name = base_name
            obj.data.name = f"{base_name}_Mesh"
        else:
            obj.name = f"{base_name}_{idx}"
            obj.data.name = f"{base_name}_{idx}_Mesh"

    # Rebuild PBR material from separate PNGs (avoid glTF packed ORM + Separate Color).
    material, texture_info = build_pbr_material(f"{base_name}_Material", textures_dir)
    for obj in mesh_objects:
        me = obj.data
        me.materials.clear()
        me.materials.append(material)
        for poly in me.polygons:
            poly.material_index = 0

    # Remove unused glTF materials, embedded images, and orphan datablocks.
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)

    final_min, final_max = compute_world_bounds(mesh_objects)
    final_dims_blender = final_max - final_min
    # Blender (x, y, z) -> Resonite (x, z, y)
    final_dims_resonite = [
        round(float(final_dims_blender.x), 5),
        round(float(final_dims_blender.z), 5),
        round(float(final_dims_blender.y), 5),
    ]
    diagnostics = collect_mesh_diagnostics(mesh_objects)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path))

    # Reopen saved .blend to verify packed images, color spaces, and geometry persisted cleanly.
    bpy.ops.wm.open_mainfile(filepath=str(output_path))
    reopened_meshes = [obj for obj in bpy.data.objects if obj.type == "MESH"]
    reopened_images = [
        {
            "name": img.name,
            "size": [img.size[0], img.size[1]],
            "colorspace": img.colorspace_settings.name,
            "packed": img.packed_file is not None,
            "has_data": bool(img.has_data),
        }
        for img in bpy.data.images
    ]
    for info in reopened_images:
        if not info["packed"]:
            raise RuntimeError(f"Reopened image is not packed: {info}")

    expected_colorspaces = {filename: cs for _, filename, cs in REQUIRED_TEXTURES}
    for img in bpy.data.images:
        for fname, expected_cs in expected_colorspaces.items():
            if img.name.startswith(fname) and img.colorspace_settings.name != expected_cs:
                raise RuntimeError(
                    f"Reopened image {img.name} colorspace mismatch: "
                    f"got {img.colorspace_settings.name}, expected {expected_cs}"
                )

    warnings = []
    for axis, target, actual in (
        ("x", target_w, final_dims_resonite[0]),
        ("z", target_d, final_dims_resonite[2]),
    ):
        if abs(actual - target) > SIZE_TOLERANCE * target:
            warnings.append({"axis": axis, "target_m": target, "actual_m": actual})
            print(
                f"WARNING: {axis} size {actual} m differs from target {target} m "
                f"by more than {SIZE_TOLERANCE:.0%} (scaled by height)",
                file=sys.stderr,
            )

    summary = {
        "output": str(output_path),
        "glb": str(glb_path),
        "textures_dir": str(textures_dir),
        "target_size_resonite_m": [target_w, target_h, target_d],
        "actual_size_resonite_m": final_dims_resonite,
        "actual_size_blender_m": [round(float(v), 5) for v in final_dims_blender],
        "size_warnings": warnings,
        "scale_factor": round(float(scale_factor), 6),
        "bounds_blender_min": [round(float(v), 5) for v in final_min],
        "bounds_blender_max": [round(float(v), 5) for v in final_max],
        "diagnostics": diagnostics,
        "materials": [m.name for m in bpy.data.materials],
        "textures": texture_info,
        "reopened_mesh_count": len(reopened_meshes),
        "reopened_images": reopened_images,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
