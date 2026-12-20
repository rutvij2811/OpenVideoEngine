#!/usr/bin/env python3
"""Stage 1 of hybrid-shader-takumi: ModernGL standalone GLSL 330 VFX background streamer.

Renders smooth half-res (540x960) atmospheric GPU shader VFX (volumetric aurora,
beat-reactive radial glow halo, subtle bokeh sparks, micro-dither) and streams raw
top-down RGBA frames directly to stdout (zero temp files on disk!).
"""

import sys
import moderngl
import numpy as np

WIDTH = 540
HEIGHT = 960
FPS = 30
TOTAL_FRAMES = 300

VERT = """
#version 330 core
in vec2 in_pos;
out vec2 v_uv;
void main() {
    // Flip Y directly on GPU so glReadPixels outputs top-down rows matching Skia Canvas 2D
    v_uv = vec2(in_pos.x * 0.5 + 0.5, 0.5 - in_pos.y * 0.5);
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""

FRAG = """
#version 330 core
in vec2 v_uv;
out vec4 fragColor;

uniform float u_time;
uniform vec2 u_res;

float hash21(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

float noise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float a = hash21(i);
    float b = hash21(i + vec2(1.0, 0.0));
    float c = hash21(i + vec2(0.0, 1.0));
    float d = hash21(i + vec2(1.0, 1.0));
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
    float v = 0.0;
    float a = 0.5;
    mat2 m = mat2(0.80, -0.60, 0.60, 0.80);
    for (int i = 0; i < 4; i++) {
        v += a * noise(p);
        p = m * p * 2.03 + vec2(1.7, 9.2);
        a *= 0.5;
    }
    return v;
}

float beatWeight(float t, float a, float b) {
    float fi = smoothstep(a - 0.18, a + 0.25, t);
    float fo = 1.0 - smoothstep(b - 0.25, b + 0.22, t);
    return clamp(fi * fo, 0.0, 1.0);
}

void main() {
    float t = u_time;
    // Aspect-corrected centered coordinates (Y-down matching screen)
    vec2 aspect = vec2(u_res.x / u_res.y, 1.0);
    vec2 p = (v_uv - 0.5) * aspect;

    // Deep atmospheric indigo base
    vec3 col = mix(vec3(0.028, 0.044, 0.092), vec3(0.042, 0.068, 0.145), 1.0 - v_uv.y);

    // Volumetric drifting aurora ribbons (4-octave FBM)
    float w1 = fbm(p * 3.1 + vec2(t * 0.18, -t * 0.11));
    float w2 = fbm(p * 2.6 + vec2(-t * 0.14, t * 0.16) + w1 * 0.9);
    vec3 cyan   = vec3(0.14, 0.72, 0.98);
    vec3 violet = vec3(0.62, 0.42, 0.98);
    vec3 mint   = vec3(0.16, 0.84, 0.62);

    float aurora = smoothstep(0.28, 0.88, w2);
    vec3 aurCol = mix(cyan, violet, smoothstep(0.2, 0.85, v_uv.y + 0.22 * sin(t * 0.6 + p.x * 3.0)));
    aurCol = mix(aurCol, mint, smoothstep(0.55, 0.95, w1) * 0.42);
    col += aurCol * aurora * 0.28;

    // Beat 1 (0-2s): Expanding radial energy shockwave + soft halo glow
    float b1 = beatWeight(t, 0.0, 2.05);
    if (b1 > 0.001) {
        float d = length(p - vec2(0.0, -0.01));
        float halo = exp(-abs(d - 0.205) * 28.0) * 0.58;
        float coreGlow = exp(-d * 4.2) * 0.22;
        float shockR = fract(t * 0.55) * 0.42;
        float shock = exp(-abs(d - shockR) * 45.0) * (1.0 - shockR / 0.42) * 0.35;
        col += (mix(cyan, violet, sin(atan(p.y, p.x) * 2.0 + t * 2.2) * 0.5 + 0.5) * (halo + shock) + cyan * coreGlow) * b1;
    }

    // Beat 2 (2-4.5s): Soft spotlight aura behind articulated robot mascot
    float b2 = beatWeight(t, 2.0, 4.55);
    if (b2 > 0.001) {
        float lt = t - 2.0;
        vec2 rc = vec2(0.0, 0.015 + sin(lt * 3.2) * 0.004);
        float d = length((p - rc) * vec2(1.0, 0.72));
        float aura = exp(-d * 5.2) * 0.34;
        float pulse = exp(-abs(d - (0.14 + 0.03 * sin(lt * 4.5))) * 32.0) * 0.26;
        col += (violet * aura + mint * pulse) * b2;
    }

    // Beat 3 (4.5-7.5s): Perspective cyber horizon glow + energy wave behind pipeline
    float b3 = beatWeight(t, 4.5, 7.55);
    if (b3 > 0.001) {
        float band = exp(-abs(v_uv.y - 0.427) * 14.0) * 0.24;
        float sweep = exp(-abs(v_uv.x - fract((t - 4.5) * 0.45)) * 11.0) * band * 1.4;
        // Subtle lower perspective grid horizon
        float py = max(0.001, v_uv.y - 0.55);
        float horiz = smoothstep(0.55, 0.62, v_uv.y) * smoothstep(1.0, 0.75, v_uv.y);
        float gx = abs(fract((v_uv.x - 0.5) / py * 0.45) - 0.5);
        float gy = abs(fract(0.32 / py - t * 0.65) - 0.5);
        float grid = (smoothstep(0.035, 0.0, gx) + smoothstep(0.045, 0.0, gy)) * horiz * 0.09;
        col += (cyan * band + mint * sweep + cyan * grid) * b3;
    }

    // Beat 4 (7.5-10s): Angled volumetric nebula rim glow behind Takumi end card
    float b4 = beatWeight(t, 7.5, 10.2);
    if (b4 > 0.001) {
        float lt = t - 7.5;
        vec2 c1 = vec2(-0.18 + sin(lt * 0.9) * 0.04, -0.10);
        vec2 c2 = vec2(0.18 + cos(lt * 0.8) * 0.04, 0.09);
        float g1 = exp(-length(p - c1) * 4.5) * 0.30;
        float g2 = exp(-length(p - c2) * 4.5) * 0.28;
        col += (cyan * g1 + violet * g2) * b4;
    }

    // Soft layered bokeh orbs (drifting upward deterministically)
    for (int i = 0; i < 16; i++) {
        float fi = float(i);
        vec2 bp = vec2(
            fract(hash21(vec2(fi, 1.7)) + sin(t * 0.32 + fi) * 0.03),
            fract(hash21(vec2(fi, 4.3)) - t * (0.018 + mod(fi, 4.0) * 0.009))
        );
        float d = length((v_uv - bp) * aspect);
        float rad = 0.012 + mod(fi, 3.0) * 0.010;
        float orb = smoothstep(rad, rad * 0.25, d) * 0.14;
        vec3 oc = mod(fi, 3.0) < 1.0 ? cyan : (mod(fi, 3.0) < 2.0 ? violet : mint);
        col += oc * orb;
    }

    // Gentle vignette & faint micro-dither (prevents gradient banding without bloating MP4!)
    float vig = 1.0 - dot(v_uv - 0.5, v_uv - 0.5) * 0.95;
    col *= clamp(vig, 0.52, 1.0);
    float dither = (hash21(v_uv * u_res + fract(t) * 100.0) - 0.5) * 0.006;
    col = clamp(col + dither, 0.0, 1.0);

    // Subtle global fade-out tail (9.55-10.0s)
    col *= 1.0 - smoothstep(9.55, 9.98, t);

    fragColor = vec4(col, 1.0);
}
"""


def main() -> int:
    ctx = moderngl.create_standalone_context(require=330)
    prog = ctx.program(vertex_shader=VERT, fragment_shader=FRAG)
    quad = np.array([-1.0, -1.0, 1.0, -1.0, -1.0, 1.0, 1.0, 1.0], dtype="f4")
    vbo = ctx.buffer(quad.tobytes())
    vao = ctx.simple_vertex_array(prog, vbo, "in_pos")

    tex = ctx.texture((WIDTH, HEIGHT), 4)
    fbo = ctx.framebuffer(color_attachments=[tex])
    fbo.use()
    ctx.viewport = (0, 0, WIDTH, HEIGHT)

    out = sys.stdout.buffer
    print(f"GL_RENDERER={ctx.info.get('GL_RENDERER', 'unknown')}", file=sys.stderr, flush=True)

    for frame in range(TOTAL_FRAMES):
        prog["u_time"].value = frame / FPS
        prog["u_res"].value = (float(WIDTH), float(HEIGHT))
        vao.render(moderngl.TRIANGLE_STRIP)
        raw = fbo.read(components=4, alignment=1)
        out.write(raw)

    out.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
