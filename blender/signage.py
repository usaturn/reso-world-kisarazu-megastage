"""Render LED stadium signage textures in Blender (Cycles CPU + Compositor Glare) for Kisarazu MegaStage.

Generates two opaque RGBA 8-bit PNG textures (alpha = 255 everywhere):
  - sign-megastage.png (2048 x 256, 8:1): 「木更津メガステージ」 / 「KISARAZU MEGA STAGE」
  - sign-nova.png      (1024 x 256, 4:1): 「N◎VA」 where ◎ is built as two concentric geometric rings
    (no font glyph is used for ◎).

System fonts are loaded directly by path and never copied into the repository.

Usage via ResoLoop CLI:
    resoloop blender run blender/signage.py \\
        --arg=--output-dir --arg=content/megastage/images/signage \\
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


DEFAULT_JP_FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
DEFAULT_LATIN_FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

# Board dimensions in metres (1 px = 3.125 cm)
MEGASTAGE_WIDTH_M = 64.0
MEGASTAGE_HEIGHT_M = 8.0
MEGASTAGE_RES = (2048, 256)

NOVA_WIDTH_M = 32.0
NOVA_HEIGHT_M = 8.0
NOVA_RES = (1024, 256)


def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        script_args = argv[argv.index("--") + 1 :]
    else:
        script_args = []

    parser = argparse.ArgumentParser(
        description="Render Kisarazu MegaStage signage PNG textures using Blender Cycles CPU."
    )
    parser.add_argument(
        "--output-dir",
        default="content/megastage/images/signage",
        help="Directory to write sign-megastage.png and sign-nova.png.",
    )
    parser.add_argument(
        "--jp-font",
        default=DEFAULT_JP_FONT,
        help="Path to Japanese TrueType/OpenType font.",
    )
    parser.add_argument(
        "--latin-font",
        default=DEFAULT_LATIN_FONT,
        help="Path to Latin bold TrueType/OpenType font.",
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=16,
        help="Cycles CPU samples per pixel (default: 16).",
    )
    return parser.parse_args(script_args)


def srgb_channel_to_linear(c: float) -> float:
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def srgb8_to_linear(r: int, g: int, b: int) -> tuple[float, float, float, float]:
    return (
        srgb_channel_to_linear(r / 255.0),
        srgb_channel_to_linear(g / 255.0),
        srgb_channel_to_linear(b / 255.0),
        1.0,
    )


def create_emission_material(
    name: str,
    color: tuple[float, float, float, float],
    strength: float,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (300.0, 0.0)
    em = nodes.new("ShaderNodeEmission")
    em.location = (0.0, 0.0)
    em.inputs["Color"].default_value = color
    em.inputs["Strength"].default_value = strength
    links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def create_board_material(name: str, width_m: float, height_m: float) -> bpy.types.Material:
    """Dark navy stadium LED panel with subtle radial depth gradient (stays near sRGB 6,10,24)."""
    mat = bpy.data.materials.new(name=name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (700.0, 0.0)
    em = nodes.new("ShaderNodeEmission")
    em.location = (480.0, 0.0)
    em.inputs["Strength"].default_value = 1.0

    # Use Generated coordinates [0..1] for subtle center-to-edge vignette
    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-500.0, 0.0)

    mapping = nodes.new("ShaderNodeMapping")
    mapping.location = (-300.0, 0.0)
    mapping.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
    mapping.inputs["Scale"].default_value = (2.0, 2.0, 1.0)

    grad = nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    grad.location = (-80.0, 0.0)

    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.location = (220.0, 0.0)
    # Edge color: sRGB (5, 8, 21), Center color: sRGB (9, 15, 34)
    mix.inputs["A"].default_value = srgb8_to_linear(5, 8, 21)
    mix.inputs["B"].default_value = srgb8_to_linear(9, 15, 34)

    links.new(tex_coord.outputs["Generated"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], grad.inputs["Vector"])
    links.new(grad.outputs["Fac"], mix.inputs["Factor"])
    links.new(mix.outputs["Result"], em.inputs["Color"])
    links.new(em.outputs["Emission"], out.inputs["Surface"])
    del width_m, height_m
    return mat


def add_quad(
    collection: bpy.types.Collection,
    name: str,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z: float,
    material: bpy.types.Material,
) -> bpy.types.Object:
    bm = bmesh.new()
    v0 = bm.verts.new((x0, y0, z))
    v1 = bm.verts.new((x1, y0, z))
    v2 = bm.verts.new((x1, y1, z))
    v3 = bm.verts.new((x0, y1, z))
    bm.faces.new((v0, v1, v2, v3))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj


def add_ring(
    collection: bpy.types.Collection,
    name: str,
    cx: float,
    cy: float,
    z: float,
    r_inner: float,
    r_outer: float,
    segments: int,
    material: bpy.types.Material,
) -> bpy.types.Object:
    """Create a flat geometric annular ring in the XY plane."""
    bm = bmesh.new()
    inner_verts: list[bmesh.types.BMVert] = []
    outer_verts: list[bmesh.types.BMVert] = []
    for i in range(segments):
        ang = (2.0 * math.pi * i) / segments
        ca = math.cos(ang)
        sa = math.sin(ang)
        inner_verts.append(bm.verts.new((cx + r_inner * ca, cy + r_inner * sa, z)))
        outer_verts.append(bm.verts.new((cx + r_outer * ca, cy + r_outer * sa, z)))

    for i in range(segments):
        nxt = (i + 1) % segments
        bm.faces.new((inner_verts[i], outer_verts[i], outer_verts[nxt], inner_verts[nxt]))

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj


def add_border_frame(
    collection: bpy.types.Collection,
    width_m: float,
    height_m: float,
    line_mat: bpy.types.Material,
    accent_mat: bpy.types.Material,
) -> None:
    """Add a thin glowing border frame and corner accent brackets inside the board edges."""
    hw = width_m / 2.0
    hh = height_m / 2.0
    inset_x = 0.24
    inset_y = 0.20
    t = 0.085  # ~2.7 px core line thickness
    z_frame = 0.04
    z_accent = 0.06

    # Top and bottom horizontal rails
    add_quad(collection, "FrameTop", -hw + inset_x, hw - inset_x, hh - inset_y - t, hh - inset_y, z_frame, line_mat)
    add_quad(collection, "FrameBottom", -hw + inset_x, hw - inset_x, -hh + inset_y, -hh + inset_y + t, z_frame, line_mat)
    # Left and right vertical rails
    add_quad(collection, "FrameLeft", -hw + inset_x, -hw + inset_x + t, -hh + inset_y, hh - inset_y, z_frame, line_mat)
    add_quad(collection, "FrameRight", hw - inset_x - t, hw - inset_x, -hh + inset_y, hh - inset_y, z_frame, line_mat)

    # Corner accent L-brackets (stadium scoreboard styling)
    arm_x = min(2.2, width_m * 0.055)
    arm_y = 1.15
    at = 0.13
    corners = (
        (-1.0, 1.0, "TL"),
        (1.0, 1.0, "TR"),
        (-1.0, -1.0, "BL"),
        (1.0, -1.0, "BR"),
    )
    for sx, sy, label in corners:
        bx = sx * (hw - inset_x)
        by = sy * (hh - inset_y)
        hx0, hx1 = sorted((bx, bx - sx * arm_x))
        hy0, hy1 = sorted((by, by - sy * at))
        vx0, vx1 = sorted((bx, bx - sx * at))
        vy0, vy1 = sorted((by, by - sy * arm_y))
        add_quad(collection, f"AccentH_{label}", hx0, hx1, hy0, hy1, z_accent, accent_mat)
        add_quad(collection, f"AccentV_{label}", vx0, vx1, vy0, vy1, z_accent, accent_mat)


def measure_world_bbox(obj: bpy.types.Object) -> tuple[float, float, float, float]:
    """Return exact (min_x, max_x, min_y, max_y) of evaluated geometry in world space."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    try:
        if not mesh.vertices:
            raise RuntimeError(f"Evaluated mesh for {obj.name} has no vertices.")
        mat = eval_obj.matrix_world
        xs: list[float] = []
        ys: list[float] = []
        for v in mesh.vertices:
            co: Vector = mat @ v.co
            xs.append(float(co.x))
            ys.append(float(co.y))
        return min(xs), max(xs), min(ys), max(ys)
    finally:
        eval_obj.to_mesh_clear()


def add_text_object(
    collection: bpy.types.Collection,
    name: str,
    body: str,
    font_data: bpy.types.VectorFont,
    size: float,
    space_character: float,
    offset: float,
    material: bpy.types.Material,
    z: float = 0.10,
) -> bpy.types.Object:
    curve = bpy.data.curves.new(name=f"{name}_Curve", type="FONT")
    curve.body = body
    curve.font = font_data
    curve.size = size
    curve.space_character = space_character
    curve.offset = offset
    curve.align_x = "CENTER"
    curve.align_y = "BOTTOM"
    curve.resolution_u = 16
    curve.materials.append(material)

    obj = bpy.data.objects.new(name, curve)
    obj.location = (0.0, 0.0, z)
    collection.objects.link(obj)
    return obj


def setup_scene_and_compositor(
    width_m: float,
    height_m: float,
    res_x: int,
    res_y: int,
    samples: int,
    glare_strength: float,
    glare_size: float,
) -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    # Render engine: Cycles CPU (deterministic, works headless without display/GPU)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 0
    scene.cycles.diffuse_bounces = 0
    scene.cycles.glossy_bounces = 0
    scene.cycles.transmission_bounces = 0
    scene.cycles.transparent_max_bounces = 0
    scene.cycles.seed = 20261202

    # Resolution & opaque RGBA 8-bit PNG output
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = 1.0
    scene.render.pixel_aspect_y = 1.0
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 15

    # Standard view transform keeps vibrant neon sRGB hues & exact dark navy board values
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0

    # Black world (board quad covers the entire frame)
    world = bpy.data.worlds.new("SignageWorld")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
        bg.inputs["Strength"].default_value = 0.0

    # Orthographic camera looking straight down -Z (+X right, +Y up -> unflipped text)
    cam_data = bpy.data.cameras.new("SignCamera")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = width_m
    cam_data.clip_start = 0.1
    cam_data.clip_end = 100.0
    cam_obj = bpy.data.objects.new("SignCamera", cam_data)
    cam_obj.location = (0.0, 0.0, 10.0)
    cam_obj.rotation_euler = (0.0, 0.0, 0.0)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    # Blender 5.0 Compositor node group: soft neon bloom + subtle fog glow around bright text
    scene.render.use_compositing = True
    ng = bpy.data.node_groups.new("SignageCompositor", "CompositorNodeTree")
    ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = ng

    rl = ng.nodes.new("CompositorNodeRLayers")
    rl.location = (-400.0, 0.0)

    glare_bloom = ng.nodes.new("CompositorNodeGlare")
    glare_bloom.location = (-100.0, 0.0)
    glare_bloom.inputs["Type"].default_value = "Bloom"
    glare_bloom.inputs["Quality"].default_value = "High"
    glare_bloom.inputs["Threshold"].default_value = 0.85
    glare_bloom.inputs["Smoothness"].default_value = 0.25
    glare_bloom.inputs["Strength"].default_value = glare_strength
    glare_bloom.inputs["Saturation"].default_value = 1.0
    glare_bloom.inputs["Size"].default_value = glare_size

    out_node = ng.nodes.new("NodeGroupOutput")
    out_node.location = (220.0, 0.0)

    ng.links.new(rl.outputs["Image"], glare_bloom.inputs["Image"])
    ng.links.new(glare_bloom.outputs["Image"], out_node.inputs["Image"])

    del height_m
    return scene


def inspect_rendered_png(path: Path) -> dict[str, object]:
    """Verify rendered PNG dimensions, RGBA channels, alpha == 255, and luminance stats."""
    img = bpy.data.images.load(str(path))
    try:
        width, height = img.size[0], img.size[1]
        channels = img.channels
        pixels = list(img.pixels)
        total = width * height
        if channels != 4 or len(pixels) != total * 4:
            raise RuntimeError(f"Expected 4-channel RGBA image for {path}, got channels={channels}.")

        r_vals = pixels[0::4]
        g_vals = pixels[1::4]
        b_vals = pixels[2::4]
        a_vals = pixels[3::4]

        alpha_min = int(round(min(a_vals) * 255.0))
        alpha_max = int(round(max(a_vals) * 255.0))
        max_rgb = (
            int(round(max(r_vals) * 255.0)),
            int(round(max(g_vals) * 255.0)),
            int(round(max(b_vals) * 255.0)),
        )
        # Sample dark background around board interior corners (away from border and text)
        # Use pixel at (x=5%, y=50%) — dark navy interior left margin
        sample_x = int(width * 0.05)
        sample_y = int(height * 0.50)
        idx = (sample_y * width + sample_x) * 4
        bg_sample_srgb = (
            int(round(pixels[idx] * 255.0)),
            int(round(pixels[idx + 1] * 255.0)),
            int(round(pixels[idx + 2] * 255.0)),
        )

        if alpha_min != 255 or alpha_max != 255:
            raise RuntimeError(
                f"Alpha check failed for {path}: min={alpha_min}, max={alpha_max} (expected 255)."
            )

        return {
            "path": str(path),
            "width": width,
            "height": height,
            "channels": channels,
            "alpha_min": alpha_min,
            "alpha_max": alpha_max,
            "max_rgb_srgb": list(max_rgb),
            "background_sample_srgb": list(bg_sample_srgb),
        }
    finally:
        bpy.data.images.remove(img)


def render_megastage_sign(
    output_path: Path,
    jp_font_path: Path,
    latin_font_path: Path,
    samples: int,
) -> dict[str, object]:
    w, h = MEGASTAGE_WIDTH_M, MEGASTAGE_HEIGHT_M
    scene = setup_scene_and_compositor(
        width_m=w,
        height_m=h,
        res_x=MEGASTAGE_RES[0],
        res_y=MEGASTAGE_RES[1],
        samples=samples,
        glare_strength=0.72,
        glare_size=0.48,
    )
    col = scene.collection

    board_mat = create_board_material("BoardMat", w, h)
    # Slightly over-sized quad to guarantee 100% opaque coverage at all edge pixels
    add_quad(col, "Board", -w * 0.55, w * 0.55, -h * 0.55, h * 0.55, 0.0, board_mat)

    # Border frame: cyan rail + magenta corner brackets
    frame_line_mat = create_emission_material("FrameLineCyan", (0.06, 0.75, 1.0, 1.0), strength=1.55)
    frame_accent_mat = create_emission_material("FrameAccentMagenta", (1.0, 0.14, 0.62, 1.0), strength=2.05)
    add_border_frame(col, w, h, frame_line_mat, frame_accent_mat)

    # Load fonts
    jp_font = bpy.data.fonts.load(str(jp_font_path))
    latin_font = bpy.data.fonts.load(str(latin_font_path))

    # Top line: 「木更津メガステージ」 (magenta-pink glow, ~49% of board height)
    jp_mat = create_emission_material("TextMagentaPink", (1.0, 0.18, 0.64, 1.0), strength=2.65)
    jp_obj = add_text_object(
        col,
        name="TitleJP",
        body="木更津メガステージ",
        font_data=jp_font,
        size=5.15,
        space_character=1.10,
        offset=0.036,
        material=jp_mat,
        z=0.10,
    )

    # Bottom line: 「KISARAZU MEGA STAGE」 (cyan glow, ~21.7% of board height)
    en_mat = create_emission_material("TextCyan", (0.10, 0.88, 1.0, 1.0), strength=2.35)
    en_obj = add_text_object(
        col,
        name="SubtitleEN",
        body="KISARAZU MEGA STAGE",
        font_data=latin_font,
        size=3.45,
        space_character=1.18,
        offset=0.0,
        material=en_mat,
        z=0.10,
    )

    bpy.context.view_layer.update()

    # Precisely position both lines using their exact evaluated bounding boxes
    jp_x0, jp_x1, jp_y0, jp_y1 = measure_world_bbox(jp_obj)
    jp_h = jp_y1 - jp_y0
    jp_cx = 0.5 * (jp_x0 + jp_x1)

    en_x0, en_x1, en_y0, en_y1 = measure_world_bbox(en_obj)
    en_h = en_y1 - en_y0
    en_cx = 0.5 * (en_x0 + en_x1)

    # Target vertical layout within y in [-4.0, +4.0]:
    # Leave ~10% top margin, ~9% bottom margin, and clear gap between lines.
    gap_m = 0.68
    total_text_h = jp_h + gap_m + en_h
    top_y = (total_text_h / 2.0) + 0.04  # slight optical upward lift
    jp_target_y0 = top_y - jp_h
    en_target_y0 = jp_target_y0 - gap_m - en_h

    jp_obj.location.x -= jp_cx
    jp_obj.location.y += jp_target_y0 - jp_y0
    en_obj.location.x -= en_cx
    en_obj.location.y += en_target_y0 - en_y0
    bpy.context.view_layer.update()

    # Re-measure final bounding boxes and margins
    f_jp = measure_world_bbox(jp_obj)
    f_en = measure_world_bbox(en_obj)
    min_x = min(f_jp[0], f_en[0])
    max_x = max(f_jp[1], f_en[1])
    min_y = min(f_jp[2], f_en[2])
    max_y = max(f_jp[3], f_en[3])

    margin_left_pct = ((min_x - (-w / 2.0)) / w) * 100.0
    margin_right_pct = (((w / 2.0) - max_x) / w) * 100.0
    margin_bottom_pct = ((min_y - (-h / 2.0)) / h) * 100.0
    margin_top_pct = (((h / 2.0) - max_y) / h) * 100.0

    for label, pct in (
        ("left", margin_left_pct),
        ("right", margin_right_pct),
        ("bottom", margin_bottom_pct),
        ("top", margin_top_pct),
    ):
        if pct < 5.0:
            raise RuntimeError(f"Megastage sign {label} margin {pct:.2f}% is below 5% minimum.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(output_path)
    bpy.ops.render.render(write_still=True)

    img_stats = inspect_rendered_png(output_path)
    img_stats["layout"] = {
        "jp_height_pct": round(((f_jp[3] - f_jp[2]) / h) * 100.0, 2),
        "en_height_pct": round(((f_en[3] - f_en[2]) / h) * 100.0, 2),
        "margin_pct": {
            "left": round(margin_left_pct, 2),
            "right": round(margin_right_pct, 2),
            "bottom": round(margin_bottom_pct, 2),
            "top": round(margin_top_pct, 2),
        },
    }
    return img_stats


def render_nova_sign(
    output_path: Path,
    latin_font_path: Path,
    samples: int,
) -> dict[str, object]:
    w, h = NOVA_WIDTH_M, NOVA_HEIGHT_M
    scene = setup_scene_and_compositor(
        width_m=w,
        height_m=h,
        res_x=NOVA_RES[0],
        res_y=NOVA_RES[1],
        samples=samples,
        glare_strength=0.68,
        glare_size=0.46,
    )
    col = scene.collection

    board_mat = create_board_material("BoardMat", w, h)
    add_quad(col, "Board", -w * 0.55, w * 0.55, -h * 0.55, h * 0.55, 0.0, board_mat)

    # Border frame: magenta rail + cyan corner brackets (complements N◎VA palette)
    frame_line_mat = create_emission_material("FrameLineMagenta", (0.95, 0.14, 0.62, 1.0), strength=1.50)
    frame_accent_mat = create_emission_material("FrameAccentCyan", (0.10, 0.86, 1.0, 1.0), strength=2.05)
    add_border_frame(col, w, h, frame_line_mat, frame_accent_mat)

    latin_font = bpy.data.fonts.load(str(latin_font_path))

    # Letters N, V, A in bright white-cyan; ◎ in magenta-pink geometric concentric rings
    letter_mat = create_emission_material("NovaWhiteCyan", (0.64, 0.94, 1.0, 1.0), strength=2.45)
    ring_mat = create_emission_material("NovaMagentaRings", (1.0, 0.14, 0.60, 1.0), strength=2.70)

    # Target cap height = ~60% of 8.0 m = 4.80 m.
    # LiberationSans-Bold cap height in Blender is ~0.488 * font size -> font size 9.80.
    font_size = 9.80
    obj_n = add_text_object(col, "Char_N", "N", latin_font, font_size, 1.0, 0.0, letter_mat, z=0.10)
    obj_v = add_text_object(col, "Char_V", "V", latin_font, font_size, 1.0, 0.0, letter_mat, z=0.10)
    obj_a = add_text_object(col, "Char_A", "A", latin_font, font_size, 1.0, 0.0, letter_mat, z=0.10)

    bpy.context.view_layer.update()

    bb_n = measure_world_bbox(obj_n)
    bb_v = measure_world_bbox(obj_v)
    bb_a = measure_world_bbox(obj_a)

    cap_y0 = min(bb_n[2], bb_v[2], bb_a[2])
    cap_y1 = max(bb_n[3], bb_v[3], bb_a[3])
    cap_h = cap_y1 - cap_y0
    cap_cy = 0.5 * (cap_y0 + cap_y1)

    w_n = bb_n[1] - bb_n[0]
    w_v = bb_v[1] - bb_v[0]
    w_a = bb_a[1] - bb_a[0]
    w_ring = cap_h  # circular ◎ diameter equals cap height of N, V, A

    # Optical inter-character gaps (tighter between V and A due to complementary diagonal slopes)
    gap_n_o = 0.18 * cap_h
    gap_o_v = 0.16 * cap_h
    gap_v_a = 0.04 * cap_h

    total_w = w_n + gap_n_o + w_ring + gap_o_v + w_v + gap_v_a + w_a
    cursor_x = -total_w / 2.0

    # Place N
    n_target_x0 = cursor_x
    obj_n.location.x += n_target_x0 - bb_n[0]
    obj_n.location.y -= cap_cy
    cursor_x += w_n + gap_n_o

    # Place geometric ◎ (two concentric rings, no font glyph)
    ring_cx = cursor_x + w_ring / 2.0
    ring_cy = 0.0
    r_outer_hi = 0.500 * cap_h
    r_outer_lo = 0.375 * cap_h  # stroke width = 0.125 * cap_h (matches LiberationSans-Bold stem)
    # Clear dark gap = 0.125 * cap_h between outer and inner ring
    r_inner_hi = 0.250 * cap_h
    r_inner_lo = 0.130 * cap_h  # stroke width = 0.120 * cap_h; dark center hole diameter = 0.260 * cap_h

    add_ring(col, "DoubleCircle_Outer", ring_cx, ring_cy, 0.10, r_outer_lo, r_outer_hi, 96, ring_mat)
    add_ring(col, "DoubleCircle_Inner", ring_cx, ring_cy, 0.10, r_inner_lo, r_inner_hi, 96, ring_mat)
    cursor_x += w_ring + gap_o_v

    # Place V
    v_target_x0 = cursor_x
    obj_v.location.x += v_target_x0 - bb_v[0]
    obj_v.location.y -= cap_cy
    cursor_x += w_v + gap_v_a

    # Place A
    a_target_x0 = cursor_x
    obj_a.location.x += a_target_x0 - bb_a[0]
    obj_a.location.y -= cap_cy

    bpy.context.view_layer.update()

    all_bbs = [
        measure_world_bbox(obj_n),
        (ring_cx - r_outer_hi, ring_cx + r_outer_hi, ring_cy - r_outer_hi, ring_cy + r_outer_hi),
        measure_world_bbox(obj_v),
        measure_world_bbox(obj_a),
    ]
    min_x = min(b[0] for b in all_bbs)
    max_x = max(b[1] for b in all_bbs)
    min_y = min(b[2] for b in all_bbs)
    max_y = max(b[3] for b in all_bbs)

    margin_left_pct = ((min_x - (-w / 2.0)) / w) * 100.0
    margin_right_pct = (((w / 2.0) - max_x) / w) * 100.0
    margin_bottom_pct = ((min_y - (-h / 2.0)) / h) * 100.0
    margin_top_pct = (((h / 2.0) - max_y) / h) * 100.0

    for label, pct in (
        ("left", margin_left_pct),
        ("right", margin_right_pct),
        ("bottom", margin_bottom_pct),
        ("top", margin_top_pct),
    ):
        if pct < 5.0:
            raise RuntimeError(f"NOVA sign {label} margin {pct:.2f}% is below 5% minimum.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(output_path)
    bpy.ops.render.render(write_still=True)

    img_stats = inspect_rendered_png(output_path)
    img_stats["layout"] = {
        "cap_height_m": round(cap_h, 4),
        "cap_height_pct": round((cap_h / h) * 100.0, 2),
        "double_circle_outer_radii_m": [round(r_outer_lo, 4), round(r_outer_hi, 4)],
        "double_circle_inner_radii_m": [round(r_inner_lo, 4), round(r_inner_hi, 4)],
        "margin_pct": {
            "left": round(margin_left_pct, 2),
            "right": round(margin_right_pct, 2),
            "bottom": round(margin_bottom_pct, 2),
            "top": round(margin_top_pct, 2),
        },
    }
    return img_stats


def main() -> None:
    args = parse_args(sys.argv)
    output_dir = Path(args.output_dir).resolve()
    jp_font_path = Path(args.jp_font).resolve()
    latin_font_path = Path(args.latin_font).resolve()

    if not jp_font_path.is_file():
        raise FileNotFoundError(f"Japanese font not found: {jp_font_path}")
    if not latin_font_path.is_file():
        raise FileNotFoundError(f"Latin font not found: {latin_font_path}")

    megastage_stats = render_megastage_sign(
        output_path=output_dir / "sign-megastage.png",
        jp_font_path=jp_font_path,
        latin_font_path=latin_font_path,
        samples=args.samples,
    )
    nova_stats = render_nova_sign(
        output_path=output_dir / "sign-nova.png",
        latin_font_path=latin_font_path,
        samples=args.samples,
    )

    summary = {
        "output_dir": str(output_dir),
        "fonts": {
            "japanese": str(jp_font_path),
            "latin": str(latin_font_path),
        },
        "samples": args.samples,
        "images": {
            "sign-megastage.png": megastage_stats,
            "sign-nova.png": nova_stats,
        },
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
