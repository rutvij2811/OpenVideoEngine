#!/usr/bin/env python3
"""Sprint 13 canary benchmark: Taichi CUDA 12,000-particle GPU physics simulation (RTX 4060).

Showcases what Taichi excels at:
  - True NVIDIA CUDA compute kernels written in pure Python (@ti.kernel)
  - 12,000 physically simulated spring-damper + curl/vortex particles with glowing motion trails
  - Beat 1 (0.0-2.0s): Exploding vortex shockwave coalescing into a luminous energy halo
  - Beat 2 (2.0-4.5s): Living particle-swarm robot waving right arm (shoulder->elbow->hand pivot!)
  - Beat 3 (4.5-7.5s): 3-node particle pipeline (INPUT -> CUDA -> MP4) + streaming flow + bar columns
  - Beat 4 (7.5-10.0s): Glowing particle frame swarm with trailing shimmer around end card

Crisp typography is composited via Pillow RGBA overlay (highlighting the classic compute-engine
tradeoff: unmatched GPU simulation/trails, needs a separate UI/text layer).
"""

import math
import os
import subprocess
import sys
import time
from pathlib import Path

os.environ.setdefault("TI_OFFLINE_CACHE_FILE_PATH", os.environ.get("TI_OFFLINE_CACHE_FILE_PATH", ".taichi-cache"))

import numpy as np
import taichi as ti
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
AUDIO_PATH = Path(os.environ.get("VE_AUDIO_WAV", str(HERE.parent / "out" / "audio.wav")))
OUT_MP4 = Path(os.environ.get("VE_OUT_MP4", str(HERE.parent / "out" / "taichi-sim.mp4")))

WIDTH = 1080
HEIGHT = 1920
FPS = 30
TOTAL_FRAMES = 300
N = 12_000

ti.init(arch=ti.gpu, random_seed=20261219)

# GPU fields (VRAM on RTX 4060!)
pos = ti.Vector.field(2, dtype=ti.f32, shape=N)
vel = ti.Vector.field(2, dtype=ti.f32, shape=N)
col = ti.Vector.field(3, dtype=ti.f32, shape=N)
seed_f = ti.field(dtype=ti.f32, shape=N)
canvas = ti.Vector.field(3, dtype=ti.f32, shape=(HEIGHT, WIDTH))
out_u8 = ti.Vector.field(3, dtype=ti.u8, shape=(HEIGHT, WIDTH))


@ti.func
def hash11(p: ti.f32) -> ti.f32:
    x = ti.sin(p * 127.1 + 311.7) * 43758.5453123
    return x - ti.floor(x)


@ti.kernel
def init_particles():
    for i in range(N):
        fi = ti.cast(i, ti.f32)
        s = hash11(fi * 0.137 + 1.1)
        seed_f[i] = s
        ang = hash11(fi * 0.719 + 3.7) * 6.2831853
        rad = 310.0 + hash11(fi * 0.311 + 9.2) * 140.0
        pos[i] = ti.Vector([WIDTH * 0.5 + ti.cos(ang) * rad, HEIGHT * 0.49 + ti.sin(ang) * rad])
        vel[i] = ti.Vector([ti.cos(ang) * 320.0 * (0.4 + s), ti.sin(ang) * 320.0 * (0.4 + s)])
        m = i % 3
        if m == 0:
            col[i] = ti.Vector([0.22, 0.78, 1.00])  # Cyan
        elif m == 1:
            col[i] = ti.Vector([0.66, 0.55, 0.99])  # Violet
        else:
            col[i] = ti.Vector([0.20, 0.90, 0.65])  # Mint


@ti.kernel
def fade_canvas(decay: ti.f32):
    for y, x in canvas:
        # Gentle base gradient floor + persistent trail decay
        uvy = ti.cast(y, ti.f32) / HEIGHT
        bg_r = 0.032 + 0.018 * uvy
        bg_g = 0.048 + 0.014 * uvy
        bg_b = 0.095 + 0.038 * uvy
        cur = canvas[y, x] * decay
        canvas[y, x] = ti.Vector([
            ti.max(bg_r, cur[0]),
            ti.max(bg_g, cur[1]),
            ti.max(bg_b, cur[2]),
        ])


@ti.func
def clamp01(x: ti.f32) -> ti.f32:
    return ti.max(0.0, ti.min(1.0, x))


@ti.func
def ease_out_cubic(x: ti.f32) -> ti.f32:
    k = 1.0 - clamp01(x)
    return 1.0 - k * k * k


@ti.func
def ease_out_back(x: ti.f32) -> ti.f32:
    k = clamp01(x) - 1.0
    s = 1.25
    return 1.0 + (s + 1.0) * k * k * k + s * k * k


@ti.func
def rect_border_pt(cx: ti.f32, cy: ti.f32, hw: ti.f32, hh: ti.f32, u: ti.f32) -> ti.types.vector(2, ti.f32):
    # u in [0, 1) walks around rectangle perimeter
    p = u * 4.0
    res = ti.Vector([cx, cy])
    if p < 1.0:
        res = ti.Vector([cx - hw + 2.0 * hw * p, cy - hh])
    elif p < 2.0:
        res = ti.Vector([cx + hw, cy - hh + 2.0 * hh * (p - 1.0)])
    elif p < 3.0:
        res = ti.Vector([cx + hw - 2.0 * hw * (p - 2.0), cy + hh])
    else:
        res = ti.Vector([cx - hw, cy + hh - 2.0 * hh * (p - 3.0)])
    return res


@ti.kernel
def step_and_splat(t: ti.f32, dt: ti.f32):
    for i in range(N):
        fi = ti.cast(i, ti.f32)
        s = seed_f[i]
        u = fi / ti.cast(N, ti.f32)
        target = ti.Vector([WIDTH * 0.5, HEIGHT * 0.5])
        stiffness = 18.0
        damping = 0.84
        swirl = 0.0
        gain = 0.48

        if t < 2.0:
            # BEAT 1: Dual glowing orbital halo rings + subtle bokeh
            ang = u * 6.2831853 * 3.0 + t * (1.25 if (i % 2 == 0) else -1.05)
            r_base = 398.0 if (i % 3 != 0) else 452.0
            r_wave = r_base + 14.0 * ti.sin(ang * 4.0 + t * 5.0)
            target = ti.Vector([
                WIDTH * 0.5 + ti.cos(ang) * r_wave,
                HEIGHT * 0.49 + ti.sin(ang) * r_wave,
            ])
            stiffness = 62.0
            damping = 0.72
            swirl = 14.0
            gain = 0.58
            if i % 8 == 0:
                ax = hash11(fi * 1.13) * WIDTH + ti.sin(t * 0.9 + s * 6.28) * 30.0
                ay = (hash11(fi * 2.71) * HEIGHT - t * (35.0 + s * 60.0) + HEIGHT * 4.0) % HEIGHT
                target = ti.Vector([ax, ay])
                stiffness = 12.0
                gain = 0.18

        elif t < 4.5:
            # BEAT 2: Crisp living particle-swarm waving robot (shoulder -> elbow -> hand!)
            lt = t - 2.0
            enter_x = -210.0 * (1.0 - ease_out_back(lt / 0.42))
            breath = ti.sin(lt * 3.4) * 5.0
            cx = WIDTH * 0.5 + enter_x
            cy = 960.0 + breath
            wave_a = 0.96 + 0.34 * ti.sin(lt * 8.5)
            fore_a = wave_a + (-0.22 + 0.42 * ti.sin(lt * 8.5 - 0.55))

            part = i % 20
            local_u = (ti.cast(i // 20, ti.f32) / 600.0)
            stiffness = 78.0
            damping = 0.68
            gain = 0.72
            if part < 4:
                # Torso perimeter + inner fill lattice
                target = rect_border_pt(cx, cy + 40.0, 82.0, 92.0, local_u)
                if part == 3:
                    target = ti.Vector([cx + (hash11(fi * 1.3) - 0.5) * 140.0, cy + 40.0 + (hash11(fi * 2.1) - 0.5) * 160.0])
                    gain = 0.28
            elif part < 7:
                # Head visor perimeter
                target = rect_border_pt(cx, cy - 135.0, 82.0, 68.0, local_u)
            elif part == 7:
                # Bright blinking eyes
                blink = 1.0
                if (0.70 < lt < 0.84) or (1.85 < lt < 1.98):
                    blink = 0.15
                ex = cx + (-28.0 if (i % 2 == 0) else 28.0)
                ang = local_u * 6.2831853
                target = ti.Vector([ex + ti.cos(ang) * 12.0, cy - 140.0 + ti.sin(ang) * 12.0 * blink])
                gain = 1.25
            elif part == 8:
                # Antenna + glowing tip
                if local_u < 0.72:
                    target = ti.Vector([cx, cy - 205.0 - (local_u / 0.72) * 52.0])
                else:
                    ang = s * 6.2831853
                    target = ti.Vector([cx + ti.cos(ang) * 11.0, cy - 262.0 + ti.sin(ang) * 11.0])
                    gain = 1.15
            elif part < 11:
                # Legs & feet
                lx = cx + (-36.0 if (part == 9) else 36.0)
                target = ti.Vector([lx + (s - 0.5) * 28.0, cy + 135.0 + local_u * 135.0])
            elif part == 11:
                # Left resting arm
                la = 0.18 + 0.06 * ti.sin(lt * 3.4)
                d = local_u * 128.0
                target = ti.Vector([cx - 102.0 - ti.sin(la) * d + (s - 0.5) * 16.0, cy - 10.0 + ti.cos(la) * d])
            elif part < 15:
                # Right waving upper arm + forearm + bright glowing hand!
                sh = ti.Vector([cx + 96.0, cy - 12.0])
                if part < 13:
                    d = local_u * 108.0
                    target = sh + ti.Vector([ti.sin(wave_a) * d + (s - 0.5) * 16.0, -ti.cos(wave_a) * d])
                    gain = 0.92
                else:
                    elb = sh + ti.Vector([ti.sin(wave_a) * 108.0, -ti.cos(wave_a) * 108.0])
                    if local_u < 0.74:
                        d = (local_u / 0.74) * 98.0
                        target = elb + ti.Vector([ti.sin(fore_a) * d + (s - 0.5) * 14.0, -ti.cos(fore_a) * d])
                        gain = 0.95
                    else:
                        hand = elb + ti.Vector([ti.sin(fore_a) * 108.0, -ti.cos(fore_a) * 108.0])
                        ang = s * 6.2831853
                        target = hand + ti.Vector([ti.cos(ang) * 24.0 * hash11(fi * 3.1), ti.sin(ang) * 24.0 * hash11(fi * 3.1)])
                        gain = 1.25
            elif part == 15:
                # Pulsing chest core
                ang = local_u * 6.2831853
                r = 22.0 * (0.72 + 0.28 * ti.sin(lt * 6.0)) * (0.3 + 0.7 * s)
                target = ti.Vector([cx + ti.cos(ang) * r, cy + 32.0 + ti.sin(ang) * r])
                gain = 1.15
            else:
                # Gentle ambient hologram ring aura
                ang = local_u * 6.2831853 + lt * 0.9 + s * 2.0
                rx = 335.0 + 40.0 * ti.sin(lt * 1.4 + s * 5.0)
                ry = 395.0 + 35.0 * ti.cos(lt * 1.1 + s * 4.0)
                target = ti.Vector([cx + ti.cos(ang) * rx, cy + ti.sin(ang) * ry])
                gain = 0.14
                stiffness = 20.0
                damping = 0.78

        elif t < 7.5:
            # BEAT 3: 3-node orbital pipeline + gap-only streaming flow + rising particle bar columns!
            lt = t - 4.5
            group = i % 12
            lu = ti.cast(i // 12, ti.f32) / 1000.0
            py = 820.0
            stiffness = 78.0
            damping = 0.68
            if group < 2:
                target = rect_border_pt(197.0, py, 108.0, 76.0, lu)
                gain = 0.56
            elif group < 4:
                target = rect_border_pt(540.0, py, 108.0, 76.0, lu)
                gain = 0.56
            elif group < 6:
                target = rect_border_pt(883.0, py, 108.0, 76.0, lu)
                gain = 0.56
            elif group < 8:
                # Streaming energy particles ONLY inside the two connector gaps (zero text overlap!)
                flow = (lu * 3.0 + lt * 1.15) % 1.0
                fx = 310.0 + flow * 116.0 if group == 6 else 653.0 + flow * 116.0
                fy = py + ti.sin(flow * 6.2831853 + s * 6.28) * 10.0
                target = ti.Vector([fx, fy])
                stiffness = 120.0
                damping = 0.62
                gain = 0.78
            elif group < 11:
                # 3 staggered rising particle bars inside metric card
                bi = group - 8
                bx = 745.0 + ti.cast(bi, ti.f32) * 76.0
                max_h = 112.0 + ti.cast(bi, ti.f32) * 36.0
                k = ease_out_back((lt - (0.65 + ti.cast(bi, ti.f32) * 0.15)) / 0.65)
                bh = ti.max(8.0, max_h * k)
                target = ti.Vector([bx + (s - 0.5) * 48.0, 1212.0 - lu * bh])
                stiffness = 62.0
                damping = 0.70
                gain = 0.72
            else:
                # Metric panel subtle outline
                target = rect_border_pt(540.0, 1114.0, 448.0, 132.0, lu)
                gain = 0.34

        else:
            # BEAT 4: Glowing layered particle card frame + shimmering outer sparks (clean text interior!)
            lt = t - 7.5
            k = ease_out_cubic(lt / 0.62)
            lift = (1.0 - k) * 120.0
            stiffness = 64.0
            damping = 0.70
            if i % 6 < 4:
                layer = i % 3
                offx = ti.cast(layer, ti.f32) * 18.0
                offy = ti.cast(layer, ti.f32) * 20.0
                target = rect_border_pt(540.0 + offx, 940.0 + lift + offy, 412.0, 278.0, u)
                gain = 0.68 if layer == 0 else 0.28
            else:
                # Orbiting sparks halo around outer perimeter only
                ang = u * 6.2831853 * 2.0 + lt * 0.8
                target = ti.Vector([
                    540.0 + ti.cos(ang) * (495.0 + s * 45.0),
                    940.0 + lift + ti.sin(ang) * (360.0 + s * 40.0),
                ])
                gain = 0.22
                stiffness = 28.0

        # Spring-damper physics integration
        diff = target - pos[i]
        acc = diff * stiffness
        if swirl != 0.0:
            acc += ti.Vector([-diff[1], diff[0]]) * (swirl * 0.008)
        v = (vel[i] + acc * dt) * damping
        vel[i] = v
        pos[i] = pos[i] + v * dt

        # Additive 2x2 glowing splat directly into GPU framebuffer
        px = int(pos[i][0])
        py = int(pos[i][1])
        if 2 <= px < WIDTH - 2 and 2 <= py < HEIGHT - 2:
            c = col[i] * gain
            canvas[py, px] += c
            canvas[py, px + 1] += c * 0.55
            canvas[py, px - 1] += c * 0.55
            canvas[py + 1, px] += c * 0.55
            canvas[py - 1, px] += c * 0.55


@ti.kernel
def tonemap_to_u8():
    for y, x in canvas:
        c = canvas[y, x]
        # Soft filmic Reinhard glow compression
        r = c[0] / (1.0 + c[0] * 0.55)
        g = c[1] / (1.0 + c[1] * 0.55)
        b = c[2] / (1.0 + c[2] * 0.55)
        out_u8[y, x] = ti.Vector([
            ti.cast(ti.min(255.0, r * 255.0), ti.u8),
            ti.cast(ti.min(255.0, g * 255.0), ti.u8),
            ti.cast(ti.min(255.0, b * 255.0), ti.u8),
        ])


def draw_centered(d: ImageDraw.ImageDraw, xy, text: str, font, fill):
    bb = d.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text((xy[0] - tw / 2 - bb[0], xy[1] - th / 2 - bb[1]), text, font=font, fill=fill)


def make_overlay(frame: int, fonts: dict) -> Image.Image:
    t = frame / FPS
    img = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    beat_idx = 1 if t < 2.0 else 2 if t < 4.5 else 3 if t < 7.5 else 4
    d.ellipse((91, 131, 105, 145), fill=(52, 211, 153, 255))
    d.text((118, 124), "CANARY v1 · 9:16", font=fonts["mono24"], fill=(148, 163, 184, 255))
    chip = f"BEAT {beat_idx}/4 · {t:.2f}s"
    cb = d.textbbox((0, 0), chip, font=fonts["mono24"])
    cw = cb[2] - cb[0] + 36
    d.rounded_rectangle((WIDTH - 90 - cw, 114, WIDTH - 90, 162), radius=24, fill=(15, 23, 42, 210), outline=(56, 189, 248, 145), width=2)
    draw_centered(d, (WIDTH - 90 - cw / 2, 138), chip, fonts["mono24"], (56, 189, 248, 255))

    by, bw = HEIGHT - 220, WIDTH - 180
    d.rounded_rectangle((90, by, 90 + bw, by + 8), radius=4, fill=(148, 163, 184, 52))
    pw = max(8, int(bw * (frame / (TOTAL_FRAMES - 1))))
    d.rounded_rectangle((90, by, 90 + pw, by + 8), radius=4, fill=(56, 189, 248, 255))
    d.text((90, by + 20), "taichi-sim (CUDA 12k)", font=fonts["mono22"], fill=(100, 116, 139, 255))
    ftxt = f"FRAME {frame + 1:03d} / {TOTAL_FRAMES}"
    fb = d.textbbox((0, 0), ftxt, font=fonts["mono22"])
    d.text((WIDTH - 90 - (fb[2] - fb[0]), by + 20), ftxt, font=fonts["mono22"], fill=(100, 116, 139, 255))

    if t < 2.15:
        op = 1.0 - max(0.0, min(1.0, (t - 1.82) / 0.28))
        a = int(255 * op)
        draw_centered(d, (540, 720), "SPRINT 13 · RTX 4060 CUDA", fonts["mono26"], (56, 189, 248, a))
        draw_centered(d, (540, 845), "VIDEO", fonts["bold132"], (248, 250, 252, a))
        draw_centered(d, (540, 985), "ENGINE", fonts["bold132"], (56, 189, 248, a))
        draw_centered(d, (540, 1140), "12,000 Physics Particles · taichi==1.7.4", fonts["mono24"], (226, 232, 240, a))
    elif t < 4.58:
        op = min(1.0, (t - 2.0) / 0.35) * (1.0 - max(0.0, min(1.0, (t - 4.25) / 0.3)))
        a = int(255 * op)
        draw_centered(d, (540, 480), "CUDA PARTICLE-SWARM RIG", fonts["mono26"], (167, 139, 250, a))
        draw_centered(d, (540, 560), "Living Swarm Wave", fonts["bold66"], (248, 250, 252, a))
        d.rounded_rectangle((150, 1295, WIDTH - 150, 1368), radius=20, fill=(15, 23, 42, int(215 * op)), outline=(52, 211, 153, int(140 * op)), width=2)
        draw_centered(d, (540, 1331), "12,000 Springs · Vortex Trails · Blink", fonts["bold32"], (248, 250, 252, a))
    elif t < 7.58:
        op = min(1.0, (t - 4.5) / 0.32) * (1.0 - max(0.0, min(1.0, (t - 7.22) / 0.32)))
        a = int(255 * op)
        draw_centered(d, (540, 520), "GPU PARTICLE PIPELINE", fonts["mono26"], (52, 211, 153, a))
        draw_centered(d, (540, 600), "Swarm → Stream → Bars", fonts["bold64"], (248, 250, 252, a))
        for cx, lbl, sub in [(197, "INPUT", "12k Field"), (540, "CUDA", "RTX 4060"), (883, "MP4", "H.264 30fps")]:
            draw_centered(d, (cx, 804), lbl, fonts["bold32"], (248, 250, 252, a))
            draw_centered(d, (cx, 848), sub, fonts["mono18"], (148, 163, 184, a))
        d.text((136, 1020), "TARGET BENCHMARK", font=fonts["mono24"], fill=(148, 163, 184, a))
        ck = max(0.0, min(1.0, (t - 4.85) / 1.8))
        cnt = f"{round(1280 * (1 - (1 - ck) ** 3)):,}"
        d.text((136, 1060), cnt, font=fonts["bold96"], fill=(56, 189, 248, a))
        d.text((136, 1172), "frames · 12,000 CUDA particles", font=fonts["reg28"], fill=(203, 213, 225, a))
    else:
        fade = 1.0 if t < 9.55 else 1.0 - max(0.0, min(1.0, (t - 9.55) / 0.43))
        op = min(1.0, (t - 7.5) / 0.35) * fade
        a = int(255 * op)
        draw_centered(d, (540, 800), "BENCHMARK READY", fonts["mono26"], (52, 211, 153, a))
        draw_centered(d, (540, 892), "Taichi CUDA", fonts["bold84"], (248, 250, 252, a))
        draw_centered(d, (540, 980), "12,000-Particle RTX 4060 Physics Engine", fonts["reg32"], (148, 163, 184, a))
        draw_centered(d, (540, 1064), "taichi==1.7.4 · arch=cuda · Apache-2.0", fonts["mono24"], (56, 189, 248, a))
        draw_centered(d, (540, 1138), "Pure Python @ti.kernel · Motion Trails", fonts["mono22"], (100, 116, 139, a))

    return img


def main() -> int:
    t_start = time.perf_counter()
    init_particles()

    inter_reg = r"C:\Windows\Fonts\Inter-Regular-slnt=0.ttf"
    inter_bold = r"C:\Windows\Fonts\Inter-Bold-slnt=0.ttf"
    mono = r"C:\Windows\Fonts\CascadiaMono.ttf"
    fonts = {
        "mono18": ImageFont.truetype(mono, 18),
        "mono22": ImageFont.truetype(mono, 22),
        "mono24": ImageFont.truetype(mono, 24),
        "mono26": ImageFont.truetype(mono, 26),
        "reg28": ImageFont.truetype(inter_reg, 28),
        "reg32": ImageFont.truetype(inter_reg, 32),
        "bold32": ImageFont.truetype(inter_bold, 32),
        "bold64": ImageFont.truetype(inter_bold, 64),
        "bold66": ImageFont.truetype(inter_bold, 66),
        "bold84": ImageFont.truetype(inter_bold, 84),
        "bold96": ImageFont.truetype(inter_bold, 96),
        "bold132": ImageFont.truetype(inter_bold, 132),
    }

    ffmpeg_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS),
        "-i", "pipe:0",
        "-i", str(AUDIO_PATH),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "fast", "-crf", "21",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart",
        str(OUT_MP4),
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    sim_s = 0.0
    ov_s = 0.0
    for frame in range(TOTAL_FRAMES):
        t = frame / FPS
        g0 = time.perf_counter()
        fade_canvas(0.70)
        step_and_splat(t, 1.0 / FPS)
        tonemap_to_u8()
        arr = out_u8.to_numpy()
        sim_s += time.perf_counter() - g0

        o0 = time.perf_counter()
        ov = make_overlay(frame, fonts)
        base = Image.fromarray(arr, mode="RGB").convert("RGBA")
        comp = Image.alpha_composite(base, ov).convert("RGB")
        ov_s += time.perf_counter() - o0

        proc.stdin.write(comp.tobytes())

        if (frame + 1) % 60 == 0 or frame == TOTAL_FRAMES - 1:
            print(f"Rendered {frame + 1}/{TOTAL_FRAMES} frames ({time.perf_counter() - t_start:.2f}s elapsed)")

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        print(f"ERROR: ffmpeg exited {rc}", file=sys.stderr)
        return rc

    total = time.perf_counter() - t_start
    print(f"DONE: {OUT_MP4}")
    print(f"TIME: total={total:.2f}s | cuda_sim_read={sim_s:.2f}s | pillow_comp={ov_s:.2f}s | avg_fps={TOTAL_FRAMES / total:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
