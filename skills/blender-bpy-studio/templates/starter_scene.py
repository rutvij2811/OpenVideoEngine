#!/usr/bin/env python3
"""Sprint 17 canary benchmark: Blender 5.3.1 headless `bpy` + EEVEE cinematic 3D.

Builds the entire 4-beat 1080x1920 30fps (300 frames) canary clip purely in Python `bpy`:
  - Beveled smooth-shaded 3D geometry + Principled BSDF PBR + emission + 3-point Area Lights
  - AgX cinematic color management + optional Fog Glow compositor bloom
  - Native 3D vector FONT objects (Inter Bold/Regular + Cascadia Mono) — zero external UI layer!
  - Beat 1 (0.0-2.0s): Triple bevelled glowing torus rings + orbiting diamonds + hero title
  - Beat 2 (2.0-4.5s): Articulated beveled 3D robot mascot waving outward-right + blink + chest core
  - Beat 3 (4.5-7.5s): 3-node beveled 3D pipeline + gap-only traveling orb + live counter + rising bars
  - Beat 4 (7.5-10.0s): Layered tilted glass monolith card with glowing rim + end title
"""

import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

HERE = Path(__file__).resolve().parent
FRAMES_DIR = HERE / "frames_tmp"
FRAMES_DIR.mkdir(parents=True, exist_ok=True)

WIDTH = 1080
HEIGHT = 1920
FPS = 30
TOTAL_FRAMES = 300

FONT_BOLD = r"C:\Windows\Fonts\Inter-Bold-slnt=0.ttf"
FONT_REG = r"C:\Windows\Fonts\Inter-Regular-slnt=0.ttf"
FONT_MONO = r"C:\Windows\Fonts\CascadiaMono.ttf"


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.resolution_x = WIDTH
    sc.render.resolution_y = HEIGHT
    sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    sc.frame_start = 1
    sc.frame_end = TOTAL_FRAMES

    # Pick newest EEVEE identifier available (Blender 5.x uses BLENDER_EEVEE)
    engine_ids = [i.identifier for i in sc.render.bl_rna.properties["engine"].enum_items]
    if "BLENDER_EEVEE" in engine_ids:
        sc.render.engine = "BLENDER_EEVEE"
    elif "BLENDER_EEVEE_NEXT" in engine_ids:
        sc.render.engine = "BLENDER_EEVEE_NEXT"
    else:
        sc.render.engine = engine_ids[0]
    print(f"BLENDER_ENGINE={sc.render.engine} | VER={bpy.app.version_string}", flush=True)

    # Fast crisp EEVEE settings
    ee = sc.eevee
    if hasattr(ee, "taa_render_samples"):
        ee.taa_render_samples = 16
    if hasattr(ee, "use_gtao"):
        ee.use_gtao = True

    # AgX cinematic view transform
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        sc.view_settings.view_transform = "Standard"
    sc.view_settings.exposure = 0.0

    # Deep slate world background
    world = bpy.data.worlds.new("StudioWorld")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.008, 0.014, 0.036, 1.0)
        bg.inputs[1].default_value = 1.0

    # Optional soft compositor bloom (safe across Blender 4.x / 5.x)
    try:
        if hasattr(sc, "use_nodes") and not hasattr(sc, "compositing_node_group"):
            sc.use_nodes = True
            c_nt = sc.node_tree
            c_nt.nodes.clear()
            rl = c_nt.nodes.new("CompositorNodeRLayers")
            gl = c_nt.nodes.new("CompositorNodeGlare")
            gl.glare_type = "FOG_GLOW"
            gl.quality = "MEDIUM"
            gl.threshold = 1.2
            gl.mix = -0.35
            co = c_nt.nodes.new("CompositorNodeComposite")
            c_nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
            c_nt.links.new(gl.outputs["Image"], co.inputs["Image"])
    except Exception as exc:
        print(f"Compositor skipped: {exc}", flush=True)

    # Output settings
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.compression = 15
    sc.render.filepath = str(FRAMES_DIR / "f-")
    return sc


def make_mat(name, base=(0.12, 0.17, 0.28, 1.0), metallic=0.6, rough=0.25, emission=None, strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    if emission is not None and strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emission[:3], 1.0)
            bsdf.inputs["Emission Strength"].default_value = strength
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(m, "blend_method"):
            m.blend_method = "BLEND"
    return m


def make_emit(name, rgb, strength=1.8):
    return make_mat(name, base=(*rgb, 1.0), metallic=0.1, rough=0.2, emission=rgb, strength=strength)


def add_bevel(obj, width=0.04, segments=3):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.shade_smooth()
    obj.select_set(False)


def link_to(obj, parent):
    if parent is not None:
        obj.parent = parent
    return obj


def add_box(name, size, loc, mat, parent=None, bevel=0.05):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    if bevel > 0:
        add_bevel(o, bevel, 3)
    return link_to(o, parent)


def add_sphere(name, radius, loc, mat, parent=None, segs=28):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=segs // 2, radius=radius, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    o.select_set(True)
    bpy.ops.object.shade_smooth()
    o.select_set(False)
    return link_to(o, parent)


def add_torus(name, major, minor, loc, mat, parent=None):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=72, minor_segments=20,
        major_radius=major, minor_radius=minor, location=loc,
    )
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    o.select_set(True)
    bpy.ops.object.shade_smooth()
    o.select_set(False)
    return link_to(o, parent)


def load_font(path):
    return bpy.data.fonts.load(path, check_existing=True)


def add_text(name, body, font, size, loc, mat, parent=None, extrude=0.0, align="CENTER"):
    curve = bpy.data.curves.new(name=f"{name}_curve", type="FONT")
    curve.body = body
    curve.font = font
    curve.size = size
    curve.align_x = align
    curve.align_y = "CENTER"
    curve.extrude = extrude
    if extrude > 0:
        curve.bevel_depth = extrude * 0.14
        curve.bevel_resolution = 2
    o = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.data.materials.append(mat)
    return link_to(o, parent)


def add_empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    e.location = loc
    return link_to(e, parent)


def setup_camera_and_lights(sc):
    # Camera facing -Y in Blender Z-up? Actually keep standard facing +Y by rotating X=90°!
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 50.0
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 36.0
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = (0.0, -16.0, 0.0)
    cam.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    sc.camera = cam

    # 3-Point Studio Area Lights (so beveled PBR reads with gorgeous highlights!)
    def area(name, loc, rot_deg, energy, color, size):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.color = color
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        return lo

    area("KeyLight", (-5.5, -9.0, 6.2), (62, 0, -30), 650, (0.90, 0.96, 1.0), 4.8)
    area("RimCyan", (6.2, -4.5, 4.0), (74, 0, 48), 520, (0.22, 0.74, 0.97), 4.2)
    area("FillViolet", (-5.8, -5.2, -4.2), (108, 0, -45), 420, (0.65, 0.54, 0.98), 4.8)
    return cam


def show_hide_group(root, frame, start_f, end_f):
    def set_vis(obj, vis, f):
        obj.hide_render = not vis
        obj.hide_viewport = not vis
        obj.keyframe_insert(data_path="hide_render", frame=f)

    def apply_rec(obj):
        set_vis(obj, False, 1)
        if start_f > 1:
            set_vis(obj, False, start_f - 1)
        set_vis(obj, True, start_f)
        if end_f < TOTAL_FRAMES:
            set_vis(obj, True, end_f)
            set_vis(obj, False, end_f + 1)
        for ch in obj.children:
            apply_rec(ch)

    apply_rec(root)


def ease_out_cubic(x):
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def ease_out_back(x, s=1.35):
    k = max(0.0, min(1.0, x)) - 1.0
    return 1.0 + (s + 1.0) * k * k * k + s * k * k


def build():
    sc = reset_scene()
    setup_camera_and_lights(sc)

    f_bold = load_font(FONT_BOLD)
    f_reg = load_font(FONT_REG)
    f_mono = load_font(FONT_MONO)

    # Palette (linear-friendly values for AgX)
    m_hull = make_mat("Hull", base=(0.08, 0.12, 0.22, 1.0), metallic=0.82, rough=0.22)
    m_panel = make_mat("Panel", base=(0.035, 0.055, 0.115, 1.0), metallic=0.65, rough=0.26)
    m_visor = make_mat("Visor", base=(0.01, 0.018, 0.035, 1.0), metallic=0.92, rough=0.06)
    m_cyan = make_emit("Cyan", (0.14, 0.62, 0.96), 2.4)
    m_violet = make_emit("Violet", (0.50, 0.36, 0.96), 2.2)
    m_mint = make_emit("Mint", (0.12, 0.78, 0.48), 2.2)
    m_white = make_emit("White", (0.92, 0.95, 1.0), 1.55)
    m_muted = make_emit("Muted", (0.34, 0.42, 0.56), 1.05)

    # Ambient bokeh stardust spheres (subtle, deterministic)
    rng = random.Random(20261219)
    dust_cols = [m_cyan, m_violet, m_mint]
    for i in range(22):
        bx = rng.uniform(-3.8, 3.8)
        bz = rng.uniform(-6.2, 6.2)
        by = rng.uniform(2.8, 6.5)
        r = rng.uniform(0.035, 0.085)
        sp = add_sphere(f"Dust_{i}", r, (bx, by, bz), dust_cols[i % 3], segs=14)
        spd = rng.uniform(0.5, 1.2)
        for f in range(1, TOTAL_FRAMES + 1, 5):
            t = (f - 1) / FPS
            sp.location = (bx + math.sin(t * spd + i) * 0.22, by, bz + math.cos(t * spd * 0.7 + i) * 0.35)
            sp.keyframe_insert("location", frame=f)

    # Persistent Top & Bottom Safe-Zone HUD (X=90° faces camera -Y!)
    hud_root = add_empty("HUD")
    hud_dot = add_sphere("HudDot", 0.045, (-2.62, -0.5, 4.92), m_mint, hud_root, segs=16)
    _ = hud_dot
    t_can = add_text("HudCanary", "CANARY v1 · 9:16", f_mono, 0.16, (-2.50, -0.5, 4.92), m_muted, hud_root, align="LEFT")
    t_can.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    t_bot = add_text("HudEngine", "blender-bpy (5.3.1 EEVEE)", f_mono, 0.145, (-2.65, -0.5, -4.60), m_muted, hud_root, align="LEFT")
    t_bot.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    bar_track = add_box("BarTrack", (5.30, 0.03, 0.055), (0.0, -0.45, -4.32), m_panel, hud_root, bevel=0.01)
    _ = bar_track
    bar_fill = add_box("BarFill", (1.0, 0.04, 0.065), (-2.65, -0.48, -4.32), m_cyan, hud_root, bevel=0.01)

    for f in range(1, TOTAL_FRAMES + 1, 3):
        frac = max(0.01, (f - 1) / (TOTAL_FRAMES - 1))
        w = 5.30 * frac
        bar_fill.scale = (w, 1.0, 1.0)
        bar_fill.location = (-2.65 + w * 0.5, -0.48, -4.32)
        bar_fill.keyframe_insert("scale", frame=f)
        bar_fill.keyframe_insert("location", frame=f)

    # =========================================================================
    # BEAT 1 (frames 1 - 63 | 0.0 - 2.07s): Triple Torus + Extruded 3D Title
    # =========================================================================
    b1 = add_empty("Beat1")
    r_a = add_torus("RingA", 2.05, 0.065, (0, 0.35, 0), m_cyan, b1)
    r_b = add_torus("RingB", 2.42, 0.048, (0, 0.45, 0), m_violet, b1)
    r_c = add_torus("RingC", 2.75, 0.035, (0, 0.55, 0), m_mint, b1)
    shards = [add_box(f"Shard_{i}", (0.20, 0.20, 0.20), (0, 0, 0), m_cyan if i % 2 == 0 else m_violet, b1, bevel=0.03) for i in range(6)]

    b1_k = add_text("B1Kicker", "SPRINT 17 · BLENDER 5.3 EEVEE", f_mono, 0.165, (0, -0.4, 0.92), m_cyan, b1)
    b1_v = add_text("B1Video", "VIDEO", f_bold, 0.88, (0, -0.45, 0.30), m_white, b1, extrude=0.04)
    b1_e = add_text("B1Engine", "ENGINE", f_bold, 0.88, (0, -0.45, -0.52), m_cyan, b1, extrude=0.04)
    b1_s = add_text("B1Sub", "bpy · AgX · 3-Point Studio", f_mono, 0.16, (0, -0.4, -1.16), m_muted, b1)
    for tx in (b1_k, b1_v, b1_e, b1_s):
        tx.rotation_euler = (math.pi / 2.0, 0.0, 0.0)

    for f in range(1, 66, 2):
        t = (f - 1) / FPS
        pop = max(0.01, ease_out_back(t / 0.55))
        b1.scale = (pop, pop, pop)
        b1.keyframe_insert("scale", frame=f)
        r_a.rotation_euler = (math.radians(68 + math.sin(t * 1.1) * 14), math.radians(t * 44), math.radians(t * 16))
        r_b.rotation_euler = (math.radians(-50 + math.cos(t * 0.9) * 14), math.radians(-t * 36), math.radians(32))
        r_c.rotation_euler = (math.radians(28), math.radians(t * 28), math.radians(-t * 20))
        for rr in (r_a, r_b, r_c):
            rr.keyframe_insert("rotation_euler", frame=f)
        for i, sh in enumerate(shards):
            a = i * (math.tau / 6.0) + t * 0.9
            sh.location = (math.cos(a) * 2.72, 0.25 + math.sin(a * 2.0) * 0.7, math.sin(a) * 2.35)
            sh.rotation_euler = (t * 1.5, t * 2.1 + i, 0.0)
            sh.keyframe_insert("location", frame=f)
            sh.keyframe_insert("rotation_euler", frame=f)
    show_hide_group(b1, 1, 1, 63)

    # =========================================================================
    # BEAT 2 (frames 61 - 137 | 2.0 - 4.53s): Articulated Beveled 3D Robot Mascot
    # =========================================================================
    b2 = add_empty("Beat2")
    bot = add_empty("Robot", (0, 0, -0.25), b2)
    add_box("Torso", (1.35, 0.78, 1.48), (0, 0, -0.05), m_hull, bot, bevel=0.14)
    add_box("Collar", (1.42, 0.84, 0.08), (0, 0, 0.68), m_cyan, bot, bevel=0.02)
    core = add_sphere("ChestCore", 0.22, (0, -0.44, 0.02), m_cyan, bot)
    add_box("Head", (1.28, 0.74, 0.94), (0, 0, 1.32), m_hull, bot, bevel=0.15)
    add_box("Visor", (1.02, 0.12, 0.50), (0, -0.37, 1.32), m_visor, bot, bevel=0.05)
    eye_l = add_sphere("EyeL", 0.105, (-0.24, -0.43, 1.34), m_mint, bot, segs=20)
    eye_r = add_sphere("EyeR", 0.105, (0.24, -0.43, 1.34), m_mint, bot, segs=20)
    add_box("AntStem", (0.07, 0.07, 0.42), (0, 0, 1.98), m_hull, bot, bevel=0.02)
    add_sphere("AntOrb", 0.125, (0, 0, 2.24), m_violet, bot, segs=20)
    for lx in (-0.36, 0.36):
        add_box(f"Leg_{lx}", (0.30, 0.36, 0.82), (lx, 0, -1.16), m_hull, bot, bevel=0.06)
        add_box(f"Foot_{lx}", (0.42, 0.54, 0.22), (lx, -0.08, -1.62), m_cyan, bot, bevel=0.05)

    l_sh = add_empty("LShoulder", (-0.86, 0, 0.42), bot)
    add_box("LArm", (0.28, 0.30, 0.96), (0, 0, -0.46), m_hull, l_sh, bevel=0.07)
    add_sphere("LHand", 0.16, (0, 0, -0.96), m_cyan, l_sh, segs=18)

    r_sh = add_empty("RShoulder", (0.86, 0, 0.42), bot)
    add_box("RUpper", (0.28, 0.30, 0.78), (0, 0, 0.34), m_violet, r_sh, bevel=0.07)
    r_el = add_empty("RElbow", (0, 0, 0.74), r_sh)
    add_box("RFore", (0.24, 0.26, 0.72), (0, 0, 0.34), m_mint, r_el, bevel=0.06)
    add_sphere("RHand", 0.19, (0, 0, 0.76), m_mint, r_el, segs=18)

    b2_k = add_text("B2Kick", "HEADLESS BPY 3D RIG", f_mono, 0.16, (0, -0.5, 3.18), m_violet, b2)
    b2_t = add_text("B2Title", "Beveled PBR Mascot", f_bold, 0.42, (0, -0.5, 2.74), m_white, b2, extrude=0.015)
    b2_p = add_text("B2Pill", "Area Lights · Smooth Bevels · AgX", f_bold, 0.19, (0, -0.5, -2.52), m_white, b2)
    pill_box = add_box("B2PillBox", (4.35, 0.14, 0.56), (0, -0.36, -2.52), m_panel, b2, bevel=0.14)
    _ = pill_box
    for tx in (b2_k, b2_t, b2_p):
        tx.rotation_euler = (math.pi / 2.0, 0.0, 0.0)

    for f in range(61, 139, 2):
        lt = (f - 61) / FPS
        ex = -1.6 * (1.0 - ease_out_back(lt / 0.52))
        bot.location = (ex, 0.0, -0.25 + math.sin(lt * 3.2) * 0.08)
        bot.rotation_euler = (0.0, 0.0, math.radians(math.sin(lt * 0.9) * 14.0 - 8.0))
        bot.keyframe_insert("location", frame=f)
        bot.keyframe_insert("rotation_euler", frame=f)
        # Facing -Y: around Y axis, +angle tilts +Z UP-right (+X, +Z)!
        r_sh.rotation_euler = (0.0, math.radians(58.0 + math.sin(lt * 8.2) * 18.0), 0.0)
        r_el.rotation_euler = (0.0, math.radians(-18.0 + math.sin(lt * 8.2 - 0.55) * 26.0), 0.0)
        l_sh.rotation_euler = (0.0, math.radians(-14.0 + math.sin(lt * 3.2) * 5.0), 0.0)
        r_sh.keyframe_insert("rotation_euler", frame=f)
        r_el.keyframe_insert("rotation_euler", frame=f)
        l_sh.keyframe_insert("rotation_euler", frame=f)
        blink = 0.14 if ((0.72 < lt < 0.86) or (1.82 < lt < 1.96)) else 1.0
        eye_l.scale = (1.0, 1.0, blink)
        eye_r.scale = (1.0, 1.0, blink)
        eye_l.keyframe_insert("scale", frame=f)
        eye_r.keyframe_insert("scale", frame=f)
        cs = 1.0 + 0.15 * math.sin(lt * 6.0)
        core.scale = (cs, cs, cs)
        core.keyframe_insert("scale", frame=f)
    show_hide_group(b2, 61, 61, 137)

    # =========================================================================
    # BEAT 3 (frames 136 - 227 | 4.5 - 7.53s): 3-Node 3D Pipeline + Bars + Counter
    # =========================================================================
    b3 = add_empty("Beat3")
    b3_k = add_text("B3Kick", "HEADLESS BLENDER PIPELINE", f_mono, 0.16, (0, -0.5, 2.85), m_mint, b3)
    b3_t = add_text("B3Title", "bpy → EEVEE → MP4", f_bold, 0.42, (0, -0.5, 2.38), m_white, b3, extrude=0.015)
    for tx in (b3_k, b3_t):
        tx.rotation_euler = (math.pi / 2.0, 0.0, 0.0)

    node_defs = [(-1.88, "INPUT", m_cyan), (0.0, "BPY", m_violet), (1.88, "MP4", m_mint)]
    p_nodes = []
    for nx, lbl, nm in node_defs:
        bx = add_box(f"Node_{lbl}", (1.18, 0.42, 0.82), (nx, 0.0, 0.85), m_panel, b3, bevel=0.08)
        rim = add_box(f"NodeRim_{lbl}", (1.22, 0.36, 0.06), (nx, -0.04, 1.27), nm, b3, bevel=0.01)
        _ = rim
        tx = add_text(f"NodeLbl_{lbl}", lbl, f_bold, 0.24, (nx, -0.28, 0.85), m_white, b3)
        tx.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
        p_nodes.append(bx)

    p_edges = [
        add_box("Edge0", (0.70, 0.06, 0.06), (-0.94, 0.0, 0.85), m_cyan, b3, bevel=0.01),
        add_box("Edge1", (0.70, 0.06, 0.06), (0.94, 0.0, 0.85), m_cyan, b3, bevel=0.01),
    ]
    p_orb = add_sphere("PipeOrb", 0.095, (-1.20, -0.18, 0.85), m_white, b3, segs=18)

    # Metric panel + 3 rising beveled 3D bars
    add_box("MetricPanel", (5.10, 0.20, 1.95), (0.0, 0.35, -1.25), m_panel, b3, bevel=0.10)
    b3_lbl = add_text("B3BenchLbl", "TARGET BENCHMARK", f_mono, 0.14, (-2.22, -0.18, -0.68), m_muted, b3, align="LEFT")
    b3_sub = add_text("B3BenchSub", "frames · Blender 5.3 EEVEE", f_reg, 0.155, (-2.22, -0.18, -1.80), m_muted, b3, align="LEFT")
    b3_num = add_text("B3Num", "1,280", f_bold, 0.62, (-2.22, -0.22, -1.25), m_cyan, b3, extrude=0.015, align="LEFT")
    for tx in (b3_lbl, b3_sub, b3_num):
        tx.rotation_euler = (math.pi / 2.0, 0.0, 0.0)

    bars = [
        (add_box("Bar0", (0.42, 0.42, 1.0), (0.85, -0.05, -1.95), m_cyan, b3, bevel=0.05), 0.72),
        (add_box("Bar1", (0.42, 0.42, 1.0), (1.45, -0.05, -1.95), m_violet, b3, bevel=0.05), 1.05),
        (add_box("Bar2", (0.42, 0.42, 1.0), (2.05, -0.05, -1.95), m_mint, b3, bevel=0.05), 1.38),
    ]

    for f in range(136, 229, 2):
        lt = (f - 136) / FPS
        for i, n in enumerate(p_nodes):
            nk = max(0.01, ease_out_back((lt - (0.06 + i * 0.14)) / 0.48))
            n.scale = (nk, nk, nk)
            n.keyframe_insert("scale", frame=f)
        for i, e in enumerate(p_edges):
            ck = max(0.01, ease_out_cubic((lt - (0.25 + i * 0.24)) / 0.55))
            e.scale = (ck, 1.0, 1.0)
            e.keyframe_insert("scale", frame=f)
        flow = (lt * 1.1) % 2.0
        ox = (-1.24 + flow * 0.60) if flow < 1.0 else (0.64 + (flow - 1.0) * 0.60)
        p_orb.location = (ox, -0.18, 0.85)
        p_orb.keyframe_insert("location", frame=f)
        for i, (bo, mh) in enumerate(bars):
            bk = max(0.04, ease_out_back((lt - (0.60 + i * 0.14)) / 0.65))
            bh = mh * bk
            bo.scale = (1.0, 1.0, bh)
            bo.location = (0.85 + i * 0.60, -0.05, -1.98 + bh * 0.5)
            bo.keyframe_insert("scale", frame=f)
            bo.keyframe_insert("location", frame=f)
    show_hide_group(b3, 136, 136, 227)

    # =========================================================================
    # BEAT 4 (frames 226 - 300 | 7.5 - 10.0s): Tilted Layered Glass Monolith Card
    # =========================================================================
    b4 = add_empty("Beat4")
    card_grp = add_empty("Monolith", (0, 0, 0), b4)
    add_box("CardBack", (4.55, 0.10, 3.10), (0.28, 0.52, -0.26), m_hull, card_grp, bevel=0.14)
    add_box("CardMid", (4.55, 0.12, 3.10), (0.14, 0.26, -0.13), m_panel, card_grp, bevel=0.14)
    add_box("CardFront", (4.55, 0.16, 3.10), (0, 0, 0), m_panel, card_grp, bevel=0.14)
    add_box("RimTop", (4.62, 0.20, 0.065), (0, 0, 1.56), m_cyan, card_grp, bevel=0.015)
    add_box("RimBot", (4.62, 0.20, 0.065), (0, 0, -1.56), m_violet, card_grp, bevel=0.015)
    add_box("RimL", (0.065, 0.20, 3.18), (-2.29, 0, 0), m_cyan, card_grp, bevel=0.015)
    add_box("RimR", (0.065, 0.20, 3.18), (2.29, 0, 0), m_violet, card_grp, bevel=0.015)

    b4_k = add_text("B4Kick", "BENCHMARK READY", f_mono, 0.165, (0, -0.20, 0.72), m_mint, card_grp)
    b4_t = add_text("B4Title", "Blender 5.3", f_bold, 0.60, (0, -0.22, 0.16), m_white, card_grp, extrude=0.025)
    b4_s = add_text("B4Sub", "Headless bpy · EEVEE · AgX Studio", f_reg, 0.21, (0, -0.20, -0.34), m_muted, card_grp)
    b4_m = add_text("B4Meta", "GPL-2.0+ · Portable on F:\\", f_mono, 0.155, (0, -0.20, -0.82), m_cyan, card_grp)
    for tx in (b4_k, b4_t, b4_s, b4_m):
        tx.rotation_euler = (math.pi / 2.0, 0.0, 0.0)

    for f in range(226, TOTAL_FRAMES + 1, 2):
        lt = (f - 226) / FPS
        lift = (1.0 - ease_out_cubic(lt / 0.65)) * -1.25
        card_grp.location = (0.0, 0.0, lift)
        card_grp.rotation_euler = (math.radians(math.sin(lt * 0.8) * 5.0), 0.0, math.radians(math.sin(lt * 0.65) * 10.0))
        card_grp.keyframe_insert("location", frame=f)
        card_grp.keyframe_insert("rotation_euler", frame=f)
    show_hide_group(b4, 226, 226, TOTAL_FRAMES)

    # Frame-change handler for live Beat 3 counter text (pure bpy!)
    def on_frame(scene, _depsgraph=None):
        f = scene.frame_current
        if 136 <= f <= 227:
            lt = (f - 136) / FPS
            num = int(round(1280.0 * ease_out_cubic((lt - 0.35) / 1.80)))
            b3_num.data.body = f"{num:,}"

    bpy.app.handlers.frame_change_pre.clear()
    bpy.app.handlers.frame_change_pre.append(on_frame)

    # Render animation!
    bpy.ops.render.render(animation=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(build())
