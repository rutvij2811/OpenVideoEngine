import os
#!/usr/bin/env python3
"""Sprint 12 canary benchmark: ThorVG native C++ vector + Lottie JSON rig (100% browserless).

Exercises ThorVG's real superpowers:
  - Engine.init(threads=8) multi-threaded C++ vector rasterizer
  - Native LottieAnimation loading a programmatically generated Lottie JSON pulse/wave rig
  - Native Text + font_load + LinearGradient typography
  - Native Shape.set_trimpath stroke draw-on & RadialGradient orbs
  - Native Scene.add_effect_drop_shadow / add_effect_gaussian_blur
  - Direct RGBA frame piping into FFmpeg with outputs/canary_beats.wav muxed at 48 kHz AAC
"""

from __future__ import annotations

import json
import math
import random
import subprocess
import sys
import time
from pathlib import Path

import thorvg_python as tvg

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
AUDIO_PATH = Path(os.environ.get("VE_AUDIO_WAV", str(HERE.parent / "out" / "audio.wav")))
OUT_MP4 = Path(os.environ.get("VE_OUT_MP4", str(HERE.parent / "out" / "thorvg-rive-rig.mp4")))

WIDTH = 1080
HEIGHT = 1920
FPS = 30
DURATION_S = 10
TOTAL_FRAMES = FPS * DURATION_S

CYAN = (56, 189, 248)
VIOLET = (167, 139, 250)
GREEN = (52, 211, 153)
WHITE = (248, 250, 252)
MUTED = (148, 163, 184)
DIM = (100, 116, 139)
SLATE_BG = (15, 23, 42)
CARD_BG = (17, 24, 39)

FONT_REG_PATH = r"C:\Windows\Fonts\Inter-Regular-slnt=0.ttf"
FONT_BOLD_PATH = r"C:\Windows\Fonts\Inter-Bold-slnt=0.ttf"
FONT_MONO_PATH = r"C:\Windows\Fonts\CascadiaMono.ttf"


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def lerp(a: float, b: float, k: float) -> float:
    return a + (b - a) * k


def rng01(t: float, a: float, b: float) -> float:
    return clamp01((t - a) / max(1e-6, b - a))


def ease_out_cubic(x: float) -> float:
    k = 1.0 - clamp01(x)
    return 1.0 - k * k * k


def ease_in_out_cubic(x: float) -> float:
    x = clamp01(x)
    return 4 * x * x * x if x < 0.5 else 1 - math.pow(-2 * x + 2, 3) / 2


def ease_out_back(x: float, s: float = 1.55) -> float:
    k = clamp01(x) - 1.0
    return 1.0 + (s + 1.0) * k * k * k + s * k * k


def ease_out_spring(x: float) -> float:
    k = clamp01(x)
    if k in (0.0, 1.0):
        return k
    return 1.0 - math.exp(-7.5 * k) * math.cos(11.0 * k)


def make_grad_lin(engine: tvg.Engine, x1: float, y1: float, x2: float, y2: float, stops: list[tuple]) -> tvg.LinearGradient:
    g = tvg.LinearGradient(engine)
    g.set(x1, y1, x2, y2)
    cs = [tvg.ColorStop(offset=o, r=r, g=gr, b=b, a=a) for (o, r, gr, b, a) in stops]
    g.set_color_stops(cs)
    return g


def make_grad_rad(engine: tvg.Engine, cx: float, cy: float, r: float, stops: list[tuple]) -> tvg.RadialGradient:
    g = tvg.RadialGradient(engine)
    g.set(cx, cy, r, cx, cy, 0.0)
    cs = [tvg.ColorStop(offset=o, r=gr, g=gg, b=gb, a=ga) for (o, gr, gg, gb, ga) in stops]
    g.set_color_stops(cs)
    return g


def add_rect(engine, parent, x, y, w, h, r=0.0, fill=None, stroke=None, sw=0.0, grad=None, opacity=255):
    s = tvg.Shape(engine)
    s.append_rect(x, y, w, h, r, r, True)
    if grad is not None:
        s.set_gradient(grad)
    elif fill is not None:
        s.set_fill_color(*fill)
    if stroke is not None and sw > 0:
        s.set_stroke_color(*stroke)
        s.set_stroke_width(sw)
    s.set_opacity(int(max(0, min(255, opacity))))
    parent.add(s)
    return s


def add_circle(engine, parent, cx, cy, rx, ry=None, fill=None, stroke=None, sw=0.0, grad=None, opacity=255):
    if ry is None:
        ry = rx
    s = tvg.Shape(engine)
    s.append_circle(cx, cy, rx, ry, True)
    if grad is not None:
        s.set_gradient(grad)
    elif fill is not None:
        s.set_fill_color(*fill)
    if stroke is not None and sw > 0:
        s.set_stroke_color(*stroke)
        s.set_stroke_width(sw)
    s.set_opacity(int(max(0, min(255, opacity))))
    parent.add(s)
    return s


def add_text(engine, parent, text, font_name, size, x, y, w=900, h=140, color=WHITE, grad=None, align_x=0.5, align_y=0.5, opacity=255):
    tx = tvg.Text(engine)
    tx.set_font(font_name)
    tx.set_size(size)
    tx.set_text(text)
    if grad is not None:
        tx.set_gradient(grad)
    else:
        tx.set_color(color[0], color[1], color[2])
    tx.align(align_x, align_y)
    tx.layout(w, h)
    tx.translate(x, y)
    tx.set_opacity(int(max(0, min(255, opacity))))
    parent.add(tx)
    return tx


def build_lottie_robot_badge_json() -> bytes:
    """Programmatically generate a genuine Lottie 5.7 JSON pulsing radar/orbit ring rig."""
    # Rotates two crisp glowing rings + oscillating beacon dot behind the robot in Beat 2
    lottie = {
        "v": "5.7.4",
        "fr": 30,
        "ip": 0,
        "op": 90,
        "w": 520,
        "h": 520,
        "nm": "thorvg-orbit-rig",
        "ddd": 0,
        "assets": [],
        "layers": [
            {
                "ddd": 0, "ind": 1, "ty": 4, "nm": "OuterRing", "sr": 1,
                "ks": {
                    "o": {"a": 0, "k": 55},
                    "r": {"a": 1, "k": [{"t": 0, "s": [0]}, {"t": 90, "s": [360]}]},
                    "p": {"a": 0, "k": [260, 260, 0]},
                    "a": {"a": 0, "k": [0, 0, 0]},
                    "s": {"a": 1, "k": [{"t": 0, "s": [94, 94, 100]}, {"t": 45, "s": [104, 104, 100]}, {"t": 90, "s": [94, 94, 100]}]},
                },
                "shapes": [{
                    "ty": "gr", "nm": "Ring",
                    "it": [
                        {"ty": "el", "d": 1, "s": {"a": 0, "k": [460, 460]}, "p": {"a": 0, "k": [0, 0]}},
                        {"ty": "st", "c": {"a": 0, "k": [0.22, 0.74, 0.97, 1]}, "o": {"a": 0, "k": 100}, "w": {"a": 0, "k": 4},
                         "d": [{"n": "d", "nm": "dash", "v": {"a": 0, "k": 28}}, {"n": "g", "nm": "gap", "v": {"a": 0, "k": 22}}]},
                        {"ty": "tr", "p": {"a": 0, "k": [0, 0]}, "a": {"a": 0, "k": [0, 0]}, "s": {"a": 0, "k": [100, 100]}, "r": {"a": 0, "k": 0}, "o": {"a": 0, "k": 100}},
                    ],
                }],
                "ip": 0, "op": 90, "st": 0, "bm": 0,
            },
            {
                "ddd": 0, "ind": 2, "ty": 4, "nm": "InnerRing", "sr": 1,
                "ks": {
                    "o": {"a": 0, "k": 48},
                    "r": {"a": 1, "k": [{"t": 0, "s": [360]}, {"t": 90, "s": [0]}]},
                    "p": {"a": 0, "k": [260, 260, 0]},
                    "a": {"a": 0, "k": [0, 0, 0]},
                    "s": {"a": 0, "k": [100, 100, 100]},
                },
                "shapes": [{
                    "ty": "gr", "nm": "Ring2",
                    "it": [
                        {"ty": "el", "d": 1, "s": {"a": 0, "k": [360, 360]}, "p": {"a": 0, "k": [0, 0]}},
                        {"ty": "st", "c": {"a": 0, "k": [0.65, 0.55, 0.98, 1]}, "o": {"a": 0, "k": 100}, "w": {"a": 0, "k": 3},
                         "d": [{"n": "d", "nm": "dash", "v": {"a": 0, "k": 18}}, {"n": "g", "nm": "gap", "v": {"a": 0, "k": 18}}]},
                        {"ty": "tr", "p": {"a": 0, "k": [0, 0]}, "a": {"a": 0, "k": [0, 0]}, "s": {"a": 0, "k": [100, 100]}, "r": {"a": 0, "k": 0}, "o": {"a": 0, "k": 100}},
                    ],
                }],
                "ip": 0, "op": 90, "st": 0, "bm": 0,
            },
        ],
    }
    return json.dumps(lottie).encode("utf-8")


def main() -> int:
    t_start = time.perf_counter()

    engine = tvg.Engine()
    engine.init(8)

    # Load crisp local TTF fonts directly into ThorVG C++ font engine
    tmp_tx = tvg.Text(engine)
    tmp_tx.font_load(FONT_REG_PATH)
    tmp_tx.font_load(FONT_BOLD_PATH)
    tmp_tx.font_load(FONT_MONO_PATH)
    # ThorVG registers loaded TTFs by filename stem (not CSS family name)
    F_SANS = "Inter-Bold-slnt=0"
    F_MONO = "CascadiaMono"

    canvas = tvg.SwCanvas(engine)
    canvas.set_target(WIDTH, HEIGHT, WIDTH, tvg.Colorspace.ABGR8888)

    # Load programmatic Lottie JSON rig natively into ThorVG!
    lottie_bytes = build_lottie_robot_badge_json()
    lottie_path = HERE / "orbit_rig.json"
    lottie_path.write_bytes(lottie_bytes)
    lottie_anim = tvg.LottieAnimation(engine)
    lottie_pic = lottie_anim.get_picture()
    lottie_pic.load_data(lottie_bytes, "lottie+json", None, True)
    lottie_pic.set_size(580, 580)
    lottie_pic.translate(WIDTH / 2 - 290, 920 - 290)
    _, raw_total = lottie_anim.get_total_frame()
    lottie_total = max(1.0, float(raw_total))

    # Fixed-seed particles
    rng = random.Random(20261219)
    particles = [
        (rng.uniform(0, WIDTH), rng.uniform(0, HEIGHT), 2.5 + rng.uniform(0, 4.5), 18 + rng.uniform(0, 44), rng.uniform(0, math.tau), [CYAN, VIOLET, GREEN][i % 3])
        for i in range(24)
    ]

    ffmpeg_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgba",
        "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS),
        "-i", "pipe:0",
        "-i", str(AUDIO_PATH),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart",
        str(OUT_MP4),
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    render_s = 0.0
    for frame in range(TOTAL_FRAMES):
        t = frame / FPS
        f0 = time.perf_counter()

        root = tvg.Scene(engine)

        # Background gradient + ambient orbs + grid
        bg_grad = make_grad_lin(engine, 0, 0, WIDTH * 0.45, HEIGHT, [
            (0.0, 11, 17, 32, 255),
            (0.5, 13, 17, 23, 255),
            (1.0, 17, 22, 42, 255),
        ])
        add_rect(engine, root, 0, 0, WIDTH, HEIGHT, grad=bg_grad)

        orb1_g = make_grad_rad(engine, 170, 470, 360, [(0.0, 56, 189, 248, 56), (1.0, 56, 189, 248, 0)])
        add_circle(engine, root, 170, 470, 360, grad=orb1_g)
        orb2_g = make_grad_rad(engine, 910, 1380, 380, [(0.0, 167, 139, 250, 62), (1.0, 167, 139, 250, 0)])
        add_circle(engine, root, 910, 1380, 380, grad=orb2_g)

        grid = tvg.Shape(engine)
        for gx in range(0, WIDTH + 1, 90):
            grid.move_to(gx, 0)
            grid.line_to(gx, HEIGHT)
        for gy in range(0, HEIGHT + 1, 90):
            grid.move_to(0, gy)
            grid.line_to(WIDTH, gy)
        grid.set_stroke_color(148, 163, 184, 16)
        grid.set_stroke_width(1.0)
        root.add(grid)

        for (px, py, pr, spd, ph, col) in particles:
            yy = (py - t * spd + HEIGHT * 4) % HEIGHT
            xx = px + math.sin(t * 0.9 + ph) * 24.0
            aa = int(255 * (0.14 + 0.14 * math.sin(t * 2.2 + ph)))
            add_circle(engine, root, xx, yy, pr, fill=(*col, aa))

        # Masthead & footer
        beat_idx = 1 if t < 2.0 else 2 if t < 4.5 else 3 if t < 7.5 else 4
        add_circle(engine, root, 98, 138, 7, fill=(*GREEN, 255))
        add_text(engine, root, "CANARY v1 · 9:16", F_MONO, 19, 118, 108, w=400, h=60, color=MUTED, align_x=0.0, align_y=0.5)
        add_rect(engine, root, WIDTH - 90 - 270, 114, 270, 48, r=24, fill=(*SLATE_BG, 215), stroke=(*CYAN, 130), sw=2)
        add_text(engine, root, f"BEAT {beat_idx}/4 · {t:.2f}s", F_MONO, 17, WIDTH - 90 - 270, 114, w=270, h=48, color=CYAN)

        bw, by = WIDTH - 180, HEIGHT - 220
        add_rect(engine, root, 90, by, bw, 8, r=4, fill=(*MUTED, 48))
        prog = frame / (TOTAL_FRAMES - 1)
        if prog > 0:
            pg = make_grad_lin(engine, 90, by, 90 + bw, by, [(0.0, *CYAN, 255), (0.55, *VIOLET, 255), (1.0, *GREEN, 255)])
            add_rect(engine, root, 90, by, max(8.0, bw * prog), 8, r=4, grad=pg)
        add_text(engine, root, "thorvg-rive-rig", F_MONO, 17, 90, by + 16, w=400, h=36, color=DIM, align_x=0.0)
        add_text(engine, root, f"FRAME {frame + 1:03d} / 300", F_MONO, 17, WIDTH - 90 - 300, by + 16, w=300, h=36, color=DIM, align_x=1.0)

        # ===== BEAT 1: Title Hook =====
        if t < 2.15:
            out = 1.0 - ease_in_out_cubic(rng01(t, 1.82, 2.08))
            w1 = ease_out_spring(rng01(t, 0.0, 0.65))
            w2 = ease_out_spring(rng01(t, 0.18, 0.85))
            ul = ease_out_cubic(rng01(t, 0.35, 0.95))
            badge = ease_out_cubic(rng01(t, 0.22, 0.72))

            sc1 = tvg.Scene(engine)
            add_text(engine, sc1, "SPRINT 12 · THORVG C++ + LOTTIE", F_MONO, 20, 90, 660 + lerp(22, 0, badge), w=900, h=60, color=CYAN, opacity=int(255 * badge))
            add_text(engine, sc1, "VIDEO", F_SANS, 108, 90, 742 + lerp(60, 0, w1), w=900, h=170, color=WHITE, opacity=int(255 * clamp01(w1 * 1.4)))
            eng_g = make_grad_lin(engine, 260, 0, 820, 0, [(0.0, *CYAN, 255), (1.0, *VIOLET, 255)])
            add_text(engine, sc1, "ENGINE", F_SANS, 108, 90, 882 + lerp(60, 0, w2), w=900, h=170, grad=eng_g, opacity=int(255 * clamp01(w2 * 1.4)))

            add_rect(engine, sc1, 250, 1072, 580, 12, r=6, fill=(*MUTED, 52))
            if ul > 0.01:
                ug = make_grad_lin(engine, 250, 1072, 830, 1072, [(0.0, *CYAN, 255), (0.6, *VIOLET, 255), (1.0, *GREEN, 255)])
                add_rect(engine, sc1, 250, 1072, 580 * ul, 12, r=6, grad=ug)

            add_rect(engine, sc1, 210, 1126, 660, 76, r=18, fill=(*SLATE_BG, 224), stroke=(*VIOLET, 130), sw=2, opacity=int(255 * badge))
            add_text(engine, sc1, "thorvg-python@1.1.4 · Lottie JSON", F_MONO, 20, 210, 1126, w=660, h=76, color=(226, 232, 240), opacity=int(255 * badge))
            sc1.set_opacity(int(255 * out))
            root.add(sc1)

        # ===== BEAT 2: Lottie Orbit Rig + Waving Vector Robot =====
        if 1.98 <= t < 4.58:
            lt = t - 2.0
            op = min(ease_out_cubic(rng01(t, 2.0, 2.45)), 1.0 - ease_in_out_cubic(rng01(t, 4.25, 4.55)))
            sc2 = tvg.Scene(engine)

            add_text(engine, sc2, "LOTTIE JSON + C++ VECTOR RIG", F_MONO, 20, 90, 460, w=900, h=50, color=VIOLET)
            add_text(engine, sc2, "Pivot-Driven Wave", F_SANS, 52, 90, 520, w=900, h=90, color=WHITE)

            # Advance native ThorVG LottieAnimation frame deterministically!
            l_frame = (lt * 30.0) % lottie_total
            lottie_anim.set_frame(l_frame)
            lottie_pic.set_opacity(int(255 * op))
            lottie_pic.ref()
            sc2.add(lottie_pic)

            # Robot scene entering from left
            enter_x = lerp(-260, 0, ease_out_back(rng01(t, 2.0, 2.55), 1.25))
            breath = math.sin(lt * 3.4) * 5.0
            robot = tvg.Scene(engine)
            robot.translate(WIDTH / 2 - 260 + enter_x, 650)

            add_circle(engine, robot, 260, 536, 118 + breath * 1.4, 20, fill=(0, 0, 0, 115))
            body = tvg.Scene(engine)
            body.translate(0, breath)

            # Legs & shoes
            add_rect(engine, body, 210, 395, 38, 128, 19, fill=(30, 41, 59, 255), stroke=(*CYAN, 255), sw=4)
            add_rect(engine, body, 272, 395, 38, 128, 19, fill=(30, 41, 59, 255), stroke=(*CYAN, 255), sw=4)
            add_rect(engine, body, 194, 505, 60, 28, 14, fill=(*CYAN, 255))
            add_rect(engine, body, 266, 505, 60, 28, 14, fill=(*CYAN, 255))

            # Left arm
            l_arm = tvg.Scene(engine)
            add_rect(engine, l_arm, -40, -10, 36, 126, 18, fill=(51, 65, 85, 255), stroke=(100, 116, 139, 255), sw=3)
            add_circle(engine, l_arm, -22, 123, 20, fill=(*WHITE, 255))
            l_arm.translate(188, 265)
            l_arm.rotate(10.0 + math.sin(lt * 3.4) * 4.0)
            body.add(l_arm)

            # Torso
            add_rect(engine, body, 182, 238, 156, 176, 44, fill=(*SLATE_BG, 255), stroke=(*VIOLET, 255), sw=5)
            add_rect(engine, body, 220, 286, 80, 44, 14, fill=(*CYAN, 48), stroke=(*CYAN, 255), sw=3)
            add_circle(engine, body, 260, 308, 9, fill=(*GREEN, 255))

            # Right waving arm hierarchy (shoulder -> forearm -> hand)
            arm_up = tvg.Scene(engine)
            add_rect(engine, arm_up, -18, -110, 36, 124, 18, fill=(51, 65, 85, 255), stroke=(*CYAN, 255), sw=4)
            add_circle(engine, arm_up, 0, 0, 14, fill=(*CYAN, 255))
            arm_fore = tvg.Scene(engine)
            add_rect(engine, arm_fore, -16, -96, 32, 106, 16, fill=(51, 65, 85, 255), stroke=(*VIOLET, 255), sw=4)
            add_circle(engine, arm_fore, 0, -102, 24, fill=(*WHITE, 255), stroke=(*CYAN, 255), sw=3)
            for fx, fy in [(-12, -120), (0, -126), (12, -120)]:
                add_circle(engine, arm_fore, fx, fy, 6, fill=(*WHITE, 255))
            arm_fore.translate(0, -104)
            arm_fore.rotate(-14.0 + math.sin(lt * 8.5 - 0.55) * 26.0)
            arm_up.add(arm_fore)
            arm_up.translate(334, 266)
            arm_up.rotate(52.0 + math.sin(lt * 8.5) * 24.0)
            body.add(arm_up)

            # Head
            head = tvg.Scene(engine)
            ant = tvg.Shape(engine)
            ant.move_to(0, -72)
            ant.line_to(0, -106)
            ant.set_stroke_color(*CYAN, 255)
            ant.set_stroke_width(6)
            ant.set_stroke_cap(tvg.StrokeCap.ROUND)
            head.add(ant)
            add_circle(engine, head, 0, -114, 11, fill=(*GREEN, 255))
            add_rect(engine, head, -78, -74, 156, 138, 46, fill=(*SLATE_BG, 255), stroke=(*CYAN, 255), sw=6)
            add_rect(engine, head, -56, -34, 112, 58, 22, fill=(2, 6, 23, 255), stroke=(51, 65, 85, 255), sw=3)
            blink = (0.7 < lt < 0.84) or (1.85 < lt < 1.98)
            ery = 2.0 if blink else 9.5
            add_circle(engine, head, -26, -5, 9, ery, fill=(*CYAN, 255))
            add_circle(engine, head, 26, -5, 9, ery, fill=(*CYAN, 255))
            smile = tvg.Shape(engine)
            smile.move_to(-20, 34)
            smile.cubic_to(-8, 48, 8, 48, 20, 34)
            smile.set_stroke_color(*GREEN, 255)
            smile.set_stroke_width(5)
            smile.set_stroke_cap(tvg.StrokeCap.ROUND)
            head.add(smile)
            head.translate(260, 152)
            head.rotate(math.sin(lt * 2.2) * 3.5)
            body.add(head)

            robot.add(body)
            sc2.add(robot)

            cap_op = int(255 * ease_out_cubic(rng01(t, 2.30, 2.75)) * op)
            add_rect(engine, sc2, 130, 1245, WIDTH - 260, 76, r=20, fill=(*SLATE_BG, 232), stroke=(*GREEN, 130), sw=2, opacity=cap_op)
            add_text(engine, sc2, "Lottie Orbit + Vector Pivot Wave", F_SANS, 25, 130, 1245, w=WIDTH - 260, h=76, color=WHITE, opacity=cap_op)
            sc2.set_opacity(int(255 * op))
            root.add(sc2)

        # ===== BEAT 3: Pipeline (native TrimPath!) & Data =====
        if 4.48 <= t < 7.58:
            op = min(ease_out_cubic(rng01(t, 4.5, 4.82)), 1.0 - ease_in_out_cubic(rng01(t, 7.22, 7.55)))
            sc3 = tvg.Scene(engine)

            add_text(engine, sc3, "TRIMPATH VECTOR PIPELINE", F_MONO, 20, 90, 500, w=900, h=50, color=GREEN)
            add_text(engine, sc3, "Nodes → Edges → Flow", F_SANS, 52, 90, 560, w=900, h=90, color=WHITE)

            py = 820
            # Dashed guides + native TrimPath drawn edges!
            for x0, x1 in [(304, 432), (648, 776)]:
                gs = tvg.Shape(engine)
                gs.move_to(x0, py)
                gs.line_to(x1, py)
                gs.set_stroke_color(*MUTED, 60)
                gs.set_stroke_width(6)
                gs.set_stroke_dash([10.0, 10.0], 0.0)
                sc3.add(gs)

            e1 = ease_in_out_cubic(rng01(t, 5.10, 5.65))
            e2 = ease_in_out_cubic(rng01(t, 5.45, 6.00))
            for x0, x1, ep, col in [(304, 432, e1, CYAN), (648, 776, e2, VIOLET)]:
                if ep > 0.01:
                    ln = tvg.Shape(engine)
                    ln.move_to(x0, py)
                    ln.line_to(x1, py)
                    ln.set_stroke_color(*col, 255)
                    ln.set_stroke_width(7)
                    ln.set_stroke_cap(tvg.StrokeCap.ROUND)
                    ln.set_trimpath(0.0, ep, True)
                    sc3.add(ln)

            if t >= 5.35:
                cyc = ((t - 5.35) * 1.1) % 2.0
                dx = lerp(304, 432, ease_in_out_cubic(cyc)) if cyc < 1.0 else lerp(648, 776, ease_in_out_cubic(cyc - 1.0))
                add_circle(engine, sc3, dx, py, 12, fill=(*WHITE, 255), stroke=(*CYAN, 255), sw=4)

            lbl_a = int(255 * ease_out_cubic(rng01(t, 5.55, 6.05)))
            for cx, lbl, sub, col, t0 in [
                (197, "INPUT", "Lottie JSON", CYAN, 4.50),
                (540, "THORVG", "C++ Engine", VIOLET, 4.68),
                (883, "MP4", "H.264 30fps", GREEN, 4.86),
            ]:
                sc = max(0.02, ease_out_back(rng01(t, t0, t0 + 0.42)))
                ns = tvg.Scene(engine)
                add_rect(engine, ns, -107, -78, 214, 156, 28, fill=(*CARD_BG, 255), stroke=(*col, 255), sw=5)
                add_text(engine, ns, lbl, F_SANS, 26, -107, -62, w=214, h=80, color=WHITE)
                add_text(engine, ns, sub, F_MONO, 15, -107, -4, w=214, h=60, color=MUTED, opacity=lbl_a)
                ns.translate(cx, py)
                ns.scale(sc)
                sc3.add(ns)

            # Metric card + 3 staggered gradient bars
            add_rect(engine, sc3, 90, 980, WIDTH - 180, 268, 28, fill=(*SLATE_BG, 228), stroke=(*CYAN, 100), sw=2)
            add_text(engine, sc3, "TARGET BENCHMARK", F_MONO, 19, 136, 1018, w=450, h=40, color=MUTED, align_x=0.0)
            cnt = f"{round(1280 * ease_out_cubic(rng01(t, 4.85, 6.65))):,}"
            add_text(engine, sc3, cnt, F_SANS, 76, 136, 1068, w=480, h=110, color=CYAN, align_x=0.0)
            add_text(engine, sc3, "frames · ops / sec", F_SANS, 22, 136, 1184, w=450, h=44, color=(203, 213, 225), align_x=0.0)

            base_y = 1212
            for bx, max_h, t0, ct, cb in [
                (718, 112, 5.15, CYAN, (2, 132, 199)),
                (794, 150, 5.30, VIOLET, (124, 58, 237)),
                (870, 184, 5.45, GREEN, (5, 150, 105)),
            ]:
                bh = max(6.0, max_h * ease_out_back(rng01(t, t0, t0 + 0.70), 1.15))
                bg_b = make_grad_lin(engine, bx, base_y - bh, bx, base_y, [(0.0, *ct, 255), (1.0, *cb, 255)])
                add_rect(engine, sc3, bx, base_y - bh, 54, bh, 10, grad=bg_b)

            sc3.set_opacity(int(255 * op))
            root.add(sc3)

        # ===== BEAT 4: Drop-Shadow Depth Stack & End Card =====
        if t >= 7.48:
            b4_in = ease_out_spring(rng01(t, 7.5, 8.35))
            fade = 1.0 if t < 9.55 else 1.0 - ease_in_out_cubic(rng01(t, 9.55, 9.98))
            op = clamp01(rng01(t, 7.5, 7.82)) * fade
            lift = lerp(120, 0, b4_in)
            sc = lerp(0.86, 1.0, b4_in)

            stack = tvg.Scene(engine)
            stack.add_effect_drop_shadow(0, 0, 0, 170, 270.0, 26.0, 24.0, 50)
            cw, ch = 820, 560

            b2 = tvg.Scene(engine)
            add_rect(engine, b2, -cw / 2, -ch / 2, cw, ch, 40, fill=(30, 27, 75, 170), stroke=(*VIOLET, 105), sw=2)
            b2.translate(36, 42)
            b2.rotate(3.0)
            stack.add(b2)

            b1 = tvg.Scene(engine)
            add_rect(engine, b1, -cw / 2, -ch / 2, cw, ch, 40, fill=(*SLATE_BG, 220), stroke=(*CYAN, 118), sw=2)
            b1.translate(18, 21)
            b1.rotate(1.5)
            stack.add(b1)

            fg_grad = make_grad_lin(engine, -cw / 2, -ch / 2, cw / 2, ch / 2, [(0.0, 17, 28, 51, 250), (1.0, 11, 18, 32, 252)])
            add_rect(engine, stack, -cw / 2, -ch / 2, cw, ch, 40, grad=fg_grad, stroke=(*CYAN, 255), sw=3)
            add_text(engine, stack, "BENCHMARK READY", F_MONO, 20, -cw / 2, -196, w=cw, h=52, color=GREEN)
            add_text(engine, stack, "ThorVG + Lottie", F_SANS, 64, -cw / 2, -124, w=cw, h=110, color=WHITE)
            add_text(engine, stack, "Browserless C++ Vector & Lottie Runtime", F_SANS, 25, -cw / 2, -8, w=cw, h=54, color=MUTED)
            add_rect(engine, stack, -290, 72, 580, 62, 31, fill=(*CYAN, 42), stroke=(*CYAN, 255), sw=2)
            add_text(engine, stack, "thorvg-python@1.1.4 · MIT", F_MONO, 19, -290, 72, w=580, h=62, color=CYAN)
            add_text(engine, stack, "8-Thread C++ · TrimPath · DropShadow", F_MONO, 18, -cw / 2, 168, w=cw, h=50, color=DIM)

            stack.translate(WIDTH / 2, 920 + lift)
            stack.scale(sc)
            stack.set_opacity(int(255 * op))
            root.add(stack)

        canvas.add(root)
        canvas.draw(True)
        canvas.sync()
        raw = canvas.get_pillow().tobytes()
        canvas.remove(root)
        render_s += time.perf_counter() - f0

        proc.stdin.write(raw)

        if (frame + 1) % 60 == 0 or frame == TOTAL_FRAMES - 1:
            print(f"Rendered {frame + 1}/{TOTAL_FRAMES} frames ({time.perf_counter() - t_start:.2f}s elapsed)")

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        print(f"ERROR: ffmpeg exited {rc}", file=sys.stderr)
        return rc

    total = time.perf_counter() - t_start
    print(f"DONE: {OUT_MP4}")
    print(f"TIME: total={total:.2f}s | thorvg_render={render_s:.2f}s | avg_fps={TOTAL_FRAMES / total:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
