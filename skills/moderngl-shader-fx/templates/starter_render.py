import os
#!/usr/bin/env python3
"""Sprint 3 canary benchmark: ModernGL headless GLSL 330 fragment shader renderer.

Showcases what GPU shaders excel at:
  - Animated volumetric plasma/aurora background, bokeh particles & film grain
  - Beat 1 (0.0-2.0s): Pulsing radial SDF energy ring & shockwave
  - Beat 2 (2.0-4.5s): Pure GLSL SDF glowing robot with smooth-min joints & waving pivot arm
  - Beat 3 (4.5-7.5s): Glowing SDF 3-node pipeline, laser draw-on edges, plasma packet & bars
  - Beat 4 (7.5-10.0s): Perspective-tilted layered glass card with specular shimmer & rim glow

Typography / UI labels are composited via a Pillow RGBA overlay texture uploaded to the GPU
(honestly reflecting the classic real-world shader-engine tradeoff: no native font shaper in GLSL).
"""

from __future__ import annotations

import math
import subprocess
import sys
import time
from pathlib import Path

import moderngl
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent.parent
AUDIO_PATH = Path(os.environ.get("VE_AUDIO_WAV", str(HERE.parent / "out" / "audio.wav")))
OUT_MP4 = Path(os.environ.get("VE_OUT_MP4", str(HERE.parent / "out" / "moderngl-shader.mp4")))

WIDTH = 1080
HEIGHT = 1920
FPS = 30
DURATION_S = 10
TOTAL_FRAMES = FPS * DURATION_S

VERT_SHADER = """
#version 330 core
in vec2 in_pos;
out vec2 v_uv;
void main() {
    v_uv = in_pos * 0.5 + 0.5;
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""

FRAG_SHADER = """
#version 330 core
in vec2 v_uv;
out vec4 fragColor;

uniform float u_time;
uniform vec2 u_res;
uniform sampler2D u_overlay;

// ---------- Helpers ----------
float clamp01(float x) { return clamp(x, 0.0, 1.0); }
float range01(float t, float a, float b) { return clamp01((t - a) / max(0.0001, b - a)); }
float easeOutCubic(float x) { float k = 1.0 - clamp01(x); return 1.0 - k*k*k; }
float easeInOutCubic(float x) {
    x = clamp01(x);
    return x < 0.5 ? 4.0*x*x*x : 1.0 - pow(-2.0*x + 2.0, 3.0)*0.5;
}
float easeOutBack(float x, float s) {
    float k = clamp01(x) - 1.0;
    return 1.0 + (s + 1.0)*k*k*k + s*k*k;
}

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}

float hash21(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

float sdRoundBox(vec2 p, vec2 b, float r) {
    vec2 q = abs(p) - b + r;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

float sdCapsule(vec2 p, vec2 a, vec2 b, float r) {
    vec2 pa = p - a, ba = b - a;
    float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
    return length(pa - ba * h) - r;
}

float sdSegment(vec2 p, vec2 a, vec2 b) {
    vec2 pa = p - a, ba = b - a;
    float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
    return length(pa - ba * h);
}

float smin(float a, float b, float k) {
    float h = clamp(0.5 + 0.5*(b - a)/k, 0.0, 1.0);
    return mix(b, a, h) - k*h*(1.0 - h);
}

// ---------- Volumetric background ----------
vec3 background(vec2 px, float t) {
    vec2 uv = px / u_res;
    vec3 base = mix(vec3(0.032, 0.048, 0.095), vec3(0.055, 0.068, 0.145), uv.y);

    // Drifting aurora energy blobs
    vec2 p1 = vec2(0.22 + 0.12*sin(t*0.55), 0.72 + 0.06*cos(t*0.4));
    vec2 p2 = vec2(0.80 + 0.10*cos(t*0.48), 0.28 + 0.08*sin(t*0.52));
    vec2 p3 = vec2(0.50 + 0.18*sin(t*0.35 + 1.4), 0.50 + 0.12*cos(t*0.32));

    float d1 = length((uv - p1) * vec2(1.0, 1.78));
    float d2 = length((uv - p2) * vec2(1.0, 1.78));
    float d3 = length((uv - p3) * vec2(1.0, 1.78));

    base += vec3(0.10, 0.52, 0.90) * exp(-d1 * 3.1) * 0.42;
    base += vec3(0.52, 0.28, 0.92) * exp(-d2 * 3.0) * 0.40;
    base += vec3(0.08, 0.70, 0.55) * exp(-d3 * 3.6) * 0.20;

    // Subtle crisp perspective grid
    vec2 g = abs(fract(px / 90.0 - 0.5) - 0.5) / (1.5 / 90.0);
    float grid = 1.0 - min(min(g.x, g.y), 1.0);
    base += vec3(0.45, 0.58, 0.78) * grid * 0.045;

    // Drifting deterministic bokeh particles
    for (int i = 0; i < 18; i++) {
        float fi = float(i);
        float px_i = fract(hash21(vec2(fi, 1.7)) + 0.03*sin(t*0.6 + fi)) * u_res.x;
        float py_i = mod(hash21(vec2(fi, 9.3))*u_res.y + t*(28.0 + fi*3.2), u_res.y);
        float rad = 4.0 + 10.0 * hash21(vec2(fi, 4.1));
        float d = length(px - vec2(px_i, py_i));
        vec3 col = mod(fi, 3.0) < 1.0 ? vec3(0.22, 0.74, 0.97)
                 : mod(fi, 3.0) < 2.0 ? vec3(0.65, 0.55, 0.98)
                 : vec3(0.20, 0.83, 0.60);
        float pulse = 0.5 + 0.5 * sin(t * 2.1 + fi * 1.3);
        base += col * smoothstep(rad, 0.0, d) * (0.20 + 0.16 * pulse);
        base += col * exp(-d / (rad * 2.6)) * 0.06;
    }

    // Gentle radial vignette
    float vig = 1.0 - 0.35 * smoothstep(0.35, 1.05, length(uv - 0.5) * 1.45);
    base *= vig;

    // Beat flash ring pulse on every scene cut
    float bt0 = exp(-max(0.0, t - 0.0) * 5.0) * step(0.0, t);
    float bt1 = exp(-max(0.0, t - 2.0) * 5.5) * step(2.0, t);
    float bt2 = exp(-max(0.0, t - 4.5) * 5.5) * step(4.5, t);
    float bt3 = exp(-max(0.0, t - 7.5) * 5.5) * step(7.5, t);
    float flash = max(max(bt0, bt1), max(bt2, bt3));
    base += vec3(0.16, 0.32, 0.52) * flash * 0.18;

    return base;
}

// ---------- Beat 1: Pulsing volumetric SDF ring & shockwave ----------
vec3 drawBeat1(vec3 col, vec2 px, float t) {
    float fadeOut = 1.0 - easeInOutCubic(range01(t, 1.80, 2.12));
    if (fadeOut <= 0.002) return col;

    vec2 c = vec2(u_res.x * 0.5, u_res.y * 0.51);
    vec2 p = px - c;
    float d = length(p);

    // Expanding shockwave ring
    float shockR = 140.0 + easeOutCubic(range01(t, 0.0, 1.35)) * 420.0;
    float shockFade = 1.0 - range01(t, 0.25, 1.35);
    float shock = abs(d - shockR);
    col += vec3(0.22, 0.74, 0.97) * exp(-shock * 0.055) * shockFade * fadeOut * 0.85;

    // Rotating dual energy halo
    float ang = atan(p.y, p.x);
    float rMain = 395.0 + 10.0 * sin(ang * 4.0 + t * 3.8);
    float ringD = abs(d - rMain);
    float ringIn = easeOutBack(range01(t, 0.05, 0.75), 1.5);
    vec3 ringCol = mix(vec3(0.22, 0.74, 0.97), vec3(0.65, 0.55, 0.98), 0.5 + 0.5*sin(ang + t*2.0));
    col += ringCol * (smoothstep(6.0, 0.0, ringD) * 0.85 + exp(-ringD * 0.045) * 0.35) * clamp01(ringIn) * fadeOut;

    // Accent underline glow bar drawn left->right
    float ul = easeOutCubic(range01(t, 0.30, 0.95));
    float barW = 290.0 * ul;
    vec2 bp = p - vec2(-290.0 + barW, -122.0);
    float bd = sdRoundBox(bp, vec2(max(1.0, barW), 7.0), 7.0);
    vec3 barCol = mix(vec3(0.22, 0.74, 0.97), vec3(0.20, 0.83, 0.60), clamp01((p.x + 290.0) / 580.0));
    col = mix(col, barCol, smoothstep(2.0, -1.0, bd) * fadeOut * step(0.01, ul));
    col += barCol * exp(-max(bd, 0.0) * 0.06) * 0.55 * fadeOut * step(0.01, ul);

    return col;
}

// ---------- Beat 2: Pure GLSL SDF Glowing Robot ----------
vec3 drawBeat2(vec3 col, vec2 px, float t) {
    float op = min(easeOutCubic(range01(t, 2.0, 2.45)), 1.0 - easeInOutCubic(range01(t, 4.22, 4.55)));
    if (op <= 0.002) return col;

    float lt = t - 2.0;
    float enterX = mix(-320.0, 0.0, easeOutBack(range01(t, 2.0, 2.55), 1.25));
    float breath = sin(lt * 3.4) * 6.0;
    vec2 baseCenter = vec2(u_res.x * 0.5 + enterX, u_res.y * 0.455 + breath);
    vec2 p = px - baseCenter; // Y-up!

    // Soft ground shadow glow
    float sh = length((px - vec2(u_res.x * 0.5 + enterX, u_res.y * 0.305)) * vec2(0.85, 4.8));
    col *= mix(1.0, 0.45, smoothstep(130.0, 10.0, sh) * op);

    // Legs & torso
    float dTorso = sdRoundBox(p - vec2(0.0, -25.0), vec2(82.0, 94.0), 34.0);
    float dLegL = sdCapsule(p, vec2(-34.0, -110.0), vec2(-34.0, -238.0), 21.0);
    float dLegR = sdCapsule(p, vec2(34.0, -110.0), vec2(34.0, -238.0), 21.0);
    float dShoeL = sdRoundBox(p - vec2(-42.0, -252.0), vec2(34.0, 16.0), 12.0);
    float dShoeR = sdRoundBox(p - vec2(42.0, -252.0), vec2(34.0, 16.0), 12.0);

    // Left resting arm
    vec2 shL = vec2(-86.0, 32.0);
    vec2 lp = rot2(0.18 + 0.08 * sin(lt * 3.4)) * (p - shL);
    float dArmL = sdCapsule(lp, vec2(0.0, 0.0), vec2(-22.0, -118.0), 18.0);
    float dHandL = length(lp - vec2(-22.0, -126.0)) - 20.0;

    // Right waving arm: shoulder -> forearm -> hand pivot hierarchy
    // mat2(c,-s,s,c) is column-major in GLSL, so negative angles swing local (0,+y) RIGHT (+x)!
    vec2 shR = vec2(100.0, 22.0);
    float waveA = -(0.72 + 0.24 * sin(lt * 8.5));
    vec2 rp1 = rot2(waveA) * (p - shR);
    float dUpperR = sdCapsule(rp1, vec2(0.0, 0.0), vec2(0.0, 108.0), 17.0);
    float foreA = -(0.18 + 0.24 * sin(lt * 8.5 - 0.55));
    vec2 rp2 = rot2(foreA) * (rp1 - vec2(0.0, 106.0));
    float dForeR = sdCapsule(rp2, vec2(0.0, 0.0), vec2(0.0, 92.0), 15.0);
    float dHandR = length(rp2 - vec2(0.0, 102.0)) - 23.0;

    // Head + antenna (tilts gently)
    vec2 hp = rot2(0.06 * sin(lt * 2.2)) * (p - vec2(0.0, 152.0));
    float dHead = sdRoundBox(hp, vec2(82.0, 72.0), 38.0);
    float dNeck = sdCapsule(p, vec2(0.0, 62.0), vec2(0.0, 88.0), 22.0);
    float dAnt = sdCapsule(hp, vec2(0.0, 70.0), vec2(0.0, 112.0), 5.0);
    float dAntTip = length(hp - vec2(0.0, 122.0)) - 13.0;

    // Smooth-min fused body silhouette (keep waving arm visually separated for crisp read)
    float dBody = smin(dTorso, dNeck, 14.0);
    dBody = smin(dBody, dHead, 12.0);
    dBody = smin(dBody, dLegL, 12.0);
    dBody = smin(dBody, dLegR, 12.0);
    dBody = min(dBody, min(dShoeL, dShoeR));
    dBody = min(dBody, min(dArmL, dHandL));
    dBody = min(dBody, min(dUpperR, min(dForeR, dHandR)));
    dBody = min(dBody, min(dAnt, dAntTip));

    // Rim neon halo
    col += vec3(0.22, 0.74, 0.97) * exp(-max(dBody, 0.0) * 0.042) * 0.50 * op;

    // Shaded dark metallic body fill + directional fake lighting
    float bodyMask = smoothstep(2.0, -1.5, dBody);
    vec3 metal = mix(vec3(0.06, 0.09, 0.16), vec3(0.16, 0.24, 0.38), clamp01((p.y + 220.0) / 480.0));
    metal += vec3(0.12, 0.22, 0.36) * clamp01(-p.x / 180.0);
    col = mix(col, metal, bodyMask * op);

    // Crisp rim outline
    float rim = smoothstep(5.5, 0.0, abs(dBody));
    col += vec3(0.25, 0.78, 1.0) * rim * 0.85 * op;

    // Glowing antenna tip + chest core
    float corePulse = 0.75 + 0.25 * sin(lt * 6.0);
    float dCore = length(p - vec2(0.0, -18.0)) - 22.0;
    col = mix(col, vec3(0.20, 0.88, 0.65), smoothstep(2.0, -1.0, dCore) * op);
    col += vec3(0.20, 0.88, 0.65) * exp(-max(dCore, 0.0) * 0.06) * 0.75 * corePulse * op;
    col = mix(col, vec3(0.20, 0.92, 0.68), smoothstep(2.0, -1.0, dAntTip) * op);
    col += vec3(0.20, 0.92, 0.68) * exp(-max(dAntTip, 0.0) * 0.08) * 0.9 * op;

    // Visor + blinking eyes
    float dVisor = sdRoundBox(hp - vec2(0.0, 6.0), vec2(58.0, 30.0), 18.0);
    col = mix(col, vec3(0.015, 0.025, 0.06), smoothstep(1.5, -1.0, dVisor) * op);
    float blink = ((lt > 0.72 && lt < 0.86) || (lt > 1.88 && lt < 2.02)) ? 2.2 : 11.0;
    float eyeL = length((hp - vec2(-26.0, 6.0)) * vec2(1.0, 11.0 / blink)) - 10.5;
    float eyeR = length((hp - vec2( 26.0, 6.0)) * vec2(1.0, 11.0 / blink)) - 10.5;
    float dEyes = min(eyeL, eyeR);
    col = mix(col, vec3(0.32, 0.88, 1.0), smoothstep(1.5, -1.0, dEyes) * op);
    col += vec3(0.22, 0.78, 1.0) * exp(-max(dEyes, 0.0) * 0.14) * 0.65 * op;

    // Lower-third glowing caption pill backing
    float capOp = easeOutCubic(range01(t, 2.30, 2.75)) * (1.0 - easeInOutCubic(range01(t, 4.22, 4.55)));
    float dPill = sdRoundBox(px - vec2(u_res.x * 0.5, u_res.y * 0.255), vec2(410.0, 42.0), 22.0);
    col = mix(col, vec3(0.05, 0.08, 0.15), smoothstep(2.0, -1.0, dPill) * 0.9 * capOp);
    col += vec3(0.20, 0.83, 0.60) * smoothstep(4.0, 0.0, abs(dPill)) * 0.75 * capOp;

    return col;
}

// ---------- Beat 3: Glowing SDF 3-node pipeline + laser edges + bars ----------
vec3 drawBeat3(vec3 col, vec2 px, float t) {
    float op = min(easeOutCubic(range01(t, 4.5, 4.82)), 1.0 - easeInOutCubic(range01(t, 7.22, 7.55)));
    if (op <= 0.002) return col;

    float py = u_res.y * 0.568;
    float cx1 = 197.0, cx2 = 540.0, cx3 = 883.0;

    // Laser edges
    float e1 = easeInOutCubic(range01(t, 5.10, 5.65));
    float e2 = easeInOutCubic(range01(t, 5.45, 6.00));
    float g1 = sdSegment(px, vec2(304.0, py), vec2(432.0, py));
    float g2 = sdSegment(px, vec2(648.0, py), vec2(776.0, py));
    col += vec3(0.45, 0.55, 0.70) * smoothstep(3.5, 0.0, g1) * 0.25 * op;
    col += vec3(0.45, 0.55, 0.70) * smoothstep(3.5, 0.0, g2) * 0.25 * op;

    if (e1 > 0.01) {
        float l1 = sdSegment(px, vec2(304.0, py), vec2(mix(304.0, 432.0, e1), py));
        col += vec3(0.22, 0.74, 0.97) * (smoothstep(5.0, 0.0, l1) + exp(-l1 * 0.08) * 0.7) * op;
    }
    if (e2 > 0.01) {
        float l2 = sdSegment(px, vec2(648.0, py), vec2(mix(648.0, 776.0, e2), py));
        col += vec3(0.65, 0.55, 0.98) * (smoothstep(5.0, 0.0, l2) + exp(-l2 * 0.08) * 0.7) * op;
    }

    // Traveling glowing plasma packet
    if (t >= 5.35) {
        float cyc = mod((t - 5.35) * 1.15, 2.0);
        float dx = cyc < 1.0 ? mix(304.0, 432.0, easeInOutCubic(cyc)) : mix(648.0, 776.0, easeInOutCubic(cyc - 1.0));
        float dp = length(px - vec2(dx, py));
        col += vec3(0.95, 0.98, 1.0) * smoothstep(14.0, 2.0, dp) * op;
        col += vec3(0.22, 0.85, 1.0) * exp(-dp * 0.06) * 0.9 * op;
    }

    // 3 glowing rounded node cards
    float scs[3];
    scs[0] = max(0.01, easeOutBack(range01(t, 4.50, 4.92), 1.6));
    scs[1] = max(0.01, easeOutBack(range01(t, 4.68, 5.10), 1.6));
    scs[2] = max(0.01, easeOutBack(range01(t, 4.86, 5.28), 1.6));
    float cxs[3] = float[3](cx1, cx2, cx3);
    vec3 nCols[3] = vec3[3](
        vec3(0.22, 0.74, 0.97),
        vec3(0.65, 0.55, 0.98),
        vec3(0.20, 0.83, 0.60)
    );
    for (int i = 0; i < 3; i++) {
        float d = sdRoundBox((px - vec2(cxs[i], py)) / scs[i], vec2(107.0, 78.0), 28.0) * scs[i];
        col = mix(col, vec3(0.055, 0.08, 0.145), smoothstep(2.0, -1.0, d) * 0.94 * op);
        col += nCols[i] * (smoothstep(4.5, 0.0, abs(d)) * 0.95 + exp(-max(d, 0.0) * 0.06) * 0.45) * op;
    }

    // Metric panel backing
    float dCard = sdRoundBox(px - vec2(540.0, 795.0), vec2(450.0, 134.0), 28.0);
    col = mix(col, vec3(0.055, 0.082, 0.155), smoothstep(2.0, -1.0, dCard) * 0.90 * op);
    col += vec3(0.22, 0.74, 0.97) * smoothstep(3.0, 0.0, abs(dCard)) * 0.45 * op;

    // 3 staggered glowing bars
    float heights[3];
    heights[0] = max(4.0, 114.0 * easeOutBack(range01(t, 5.15, 5.85), 1.15));
    heights[1] = max(4.0, 152.0 * easeOutBack(range01(t, 5.30, 6.00), 1.15));
    heights[2] = max(4.0, 186.0 * easeOutBack(range01(t, 5.45, 6.15), 1.15));
    float bxs[3] = float[3](745.0, 821.0, 897.0);
    float baseY = 708.0;
    for (int i = 0; i < 3; i++) {
        float bh = heights[i] * 0.5;
        float db = sdRoundBox(px - vec2(bxs[i], baseY + bh), vec2(27.0, bh), 10.0);
        float grad = clamp01((px.y - baseY) / max(1.0, heights[i]));
        vec3 bc = mix(nCols[i] * 0.55, nCols[i] * 1.15, grad);
        col = mix(col, bc, smoothstep(1.5, -1.0, db) * op);
        col += nCols[i] * exp(-max(db, 0.0) * 0.07) * 0.35 * op;
    }

    return col;
}

// ---------- Beat 4: Tilted glowing layered glass slab ----------
vec3 drawBeat4(vec3 col, vec2 px, float t) {
    if (t < 7.48) return col;
    float fade = t < 9.55 ? 1.0 : 1.0 - easeInOutCubic(range01(t, 9.55, 9.98));
    float op = clamp01(range01(t, 7.50, 7.82)) * fade;
    float lift = mix(-140.0, 0.0, easeOutCubic(range01(t, 7.50, 8.20)));
    vec2 center = vec2(540.0, 995.0 + lift);
    vec2 p = px - center;

    // Back layered depth cards
    for (int i = 2; i >= 1; i--) {
        float fi = float(i);
        vec2 off = vec2(fi * 22.0, -fi * 24.0);
        vec2 rp = rot2(-fi * 0.028) * (p - off);
        float db = sdRoundBox(rp, vec2(410.0, 282.0), 40.0);
        vec3 lc = i == 2 ? vec3(0.11, 0.09, 0.28) : vec3(0.06, 0.10, 0.19);
        vec3 rc = i == 2 ? vec3(0.65, 0.55, 0.98) : vec3(0.22, 0.74, 0.97);
        col = mix(col, lc, smoothstep(2.0, -1.0, db) * (0.65 + 0.15 * (2.0 - fi)) * op);
        col += rc * smoothstep(3.0, 0.0, abs(db)) * 0.45 * op;
    }

    // Front glass card with glowing rim & swept specular light
    float sc = mix(0.86, 1.0, easeOutBack(range01(t, 7.50, 8.18), 1.25));
    float dHero = sdRoundBox(p / sc, vec2(410.0, 282.0), 40.0) * sc;
    float heroMask = smoothstep(2.0, -1.5, dHero);
    vec3 glass = mix(vec3(0.045, 0.070, 0.135), vec3(0.08, 0.13, 0.24), clamp01((p.y + 280.0) / 560.0));

    // Specular shimmer sweep
    float sx = mix(-520.0, 560.0, range01(t, 7.95, 9.45));
    float band = exp(-abs((p.x - p.y * 0.32) - sx) * 0.015);
    glass += vec3(0.26, 0.78, 1.0) * band * 0.22;

    col += vec3(0.22, 0.74, 0.97) * exp(-max(dHero, 0.0) * 0.028) * 0.45 * op;
    col = mix(col, glass, heroMask * 0.96 * op);
    col += vec3(0.26, 0.80, 1.0) * smoothstep(5.0, 0.0, abs(dHero)) * 0.95 * op;

    // Pill badge inside hero card
    float dBadge = sdRoundBox(p - vec2(0.0, -110.0), vec2(260.0, 32.0), 32.0);
    col = mix(col, vec3(0.08, 0.24, 0.36), smoothstep(2.0, -1.0, dBadge) * op);
    col += vec3(0.22, 0.74, 0.97) * smoothstep(3.0, 0.0, abs(dBadge)) * 0.9 * op;

    return col;
}

void main() {
    vec2 px = v_uv * u_res;
    float t = u_time;

    vec3 col = background(px, t);
    if (t < 2.15) col = drawBeat1(col, px, t);
    if (t >= 1.98 && t < 4.58) col = drawBeat2(col, px, t);
    if (t >= 4.48 && t < 7.58) col = drawBeat3(col, px, t);
    if (t >= 7.48) col = drawBeat4(col, px, t);

    // Subtle animated film grain (low amplitude to avoid H.264 bitrate bloat)
    float grain = (hash21(px + fract(t * 17.3) * 100.0) - 0.5) * 0.008;
    col += grain;

    // Composite Pillow typography overlay texture (flipped Y to match top-down image)
    vec4 ov = texture(u_overlay, vec2(v_uv.x, 1.0 - v_uv.y));
    col = mix(col, ov.rgb, ov.a);

    fragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
"""


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def range01(t: float, a: float, b: float) -> float:
    return clamp01((t - a) / max(1e-6, b - a))


def ease_out_cubic(x: float) -> float:
    k = 1.0 - clamp01(x)
    return 1.0 - k * k * k


def ease_in_out_cubic(x: float) -> float:
    x = clamp01(x)
    return 4 * x * x * x if x < 0.5 else 1 - math.pow(-2 * x + 2, 3) / 2


def draw_centered(draw: ImageDraw.ImageDraw, xy: tuple[float, float], text: str, font, fill):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((xy[0] - tw / 2 - bbox[0], xy[1] - th / 2 - bbox[1]), text, font=font, fill=fill)


def make_overlay(frame: int, fonts: dict) -> bytes:
    t = frame / FPS
    img = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Masthead & bottom frame counter
    beat_idx = 1 if t < 2.0 else 2 if t < 4.5 else 3 if t < 7.5 else 4
    d.ellipse((91, 131, 105, 145), fill=(52, 211, 153, 255))
    d.text((118, 124), "CANARY v1 · 9:16", font=fonts["mono24"], fill=(148, 163, 184, 255))
    chip = f"BEAT {beat_idx}/4 · {t:.2f}s"
    cb = d.textbbox((0, 0), chip, font=fonts["mono24"])
    cw = cb[2] - cb[0] + 36
    d.rounded_rectangle((WIDTH - 90 - cw, 114, WIDTH - 90, 162), radius=24, fill=(15, 23, 42, 210), outline=(56, 189, 248, 140), width=2)
    draw_centered(d, (WIDTH - 90 - cw / 2, 138), chip, fonts["mono24"], (56, 189, 248, 255))

    # Bottom progress bar
    by = HEIGHT - 220
    bw = WIDTH - 180
    d.rounded_rectangle((90, by, 90 + bw, by + 8), radius=4, fill=(148, 163, 184, 52))
    pw = max(8, int(bw * (frame / (TOTAL_FRAMES - 1))))
    d.rounded_rectangle((90, by, 90 + pw, by + 8), radius=4, fill=(56, 189, 248, 255))
    d.text((90, by + 20), "moderngl-shader", font=fonts["mono22"], fill=(100, 116, 139, 255))
    ftxt = f"FRAME {frame + 1:03d} / {TOTAL_FRAMES}"
    fb = d.textbbox((0, 0), ftxt, font=fonts["mono22"])
    d.text((WIDTH - 90 - (fb[2] - fb[0]), by + 20), ftxt, font=fonts["mono22"], fill=(100, 116, 139, 255))

    # Beat 1 text
    if t < 2.15:
        op = int(255 * (1.0 - ease_in_out_cubic(range01(t, 1.80, 2.12))))
        badge_a = int(op * ease_out_cubic(range01(t, 0.22, 0.72)))
        w1 = ease_out_cubic(range01(t, 0.0, 0.45))
        w2 = ease_out_cubic(range01(t, 0.16, 0.62))
        if op > 2:
            draw_centered(d, (540, 690 + (1 - badge_a / 255) * 18), "SPRINT 03 · HEADLESS GLSL 330", fonts["mono26"], (56, 189, 248, badge_a))
            draw_centered(d, (540, 818 + (1 - w1) * 56), "VIDEO", fonts["bold132"], (248, 250, 252, int(op * w1)))
            draw_centered(d, (540, 954 + (1 - w2) * 56), "ENGINE", fonts["bold132"], (56, 189, 248, int(op * w2)))
            draw_centered(d, (540, 1152), "moderngl-shader · RTX/OpenGL SDF", fonts["mono26"], (226, 232, 240, badge_a))

    # Beat 2 text
    if 1.98 <= t < 4.58:
        op = min(ease_out_cubic(range01(t, 2.0, 2.45)), 1.0 - ease_in_out_cubic(range01(t, 4.22, 4.55)))
        cap_op = ease_out_cubic(range01(t, 2.30, 2.75)) * (1.0 - ease_in_out_cubic(range01(t, 4.22, 4.55)))
        draw_centered(d, (540, 528), "PURE GLSL SDF RIG", fonts["mono26"], (167, 139, 250, int(255 * op)))
        draw_centered(d, (540, 608), "Smooth-Min Glow Wave", fonts["bold66"], (248, 250, 252, int(255 * op)))
        draw_centered(d, (540, HEIGHT - int(HEIGHT * 0.255)), "GLSL SDF · Soft Bloom · Blink & Breath", fonts["bold32"], (248, 250, 252, int(255 * cap_op)))

    # Beat 3 text
    if 4.48 <= t < 7.58:
        op = min(ease_out_cubic(range01(t, 4.5, 4.82)), 1.0 - ease_in_out_cubic(range01(t, 7.22, 7.55)))
        lbl_a = int(255 * op * ease_out_cubic(range01(t, 5.55, 6.05)))
        a = int(255 * op)
        draw_centered(d, (540, 550), "GPU SDF PIPELINE", fonts["mono26"], (52, 211, 153, a))
        draw_centered(d, (540, 632), "Nodes → Lasers → Plasma", fonts["bold64"], (248, 250, 252, a))

        node_y = HEIGHT - int(HEIGHT * 0.568)
        for cx, label, sub in [(197, "INPUT", "Uniforms"), (540, "GLSL", "SDF + Glow"), (883, "MP4", "H.264 30fps")]:
            draw_centered(d, (cx, node_y - 14), label, fonts["bold32"], (248, 250, 252, a))
            draw_centered(d, (cx, node_y + 26), sub, fonts["mono18"], (148, 163, 184, lbl_a))

        card_top = HEIGHT - int(795 + 134)
        d.text((136, card_top + 42), "TARGET BENCHMARK", font=fonts["mono24"], fill=(148, 163, 184, a))
        cnt = f"{round(1280 * ease_out_cubic(range01(t, 4.85, 6.65))):,}"
        d.text((136, card_top + 78), cnt, font=fonts["bold96"], fill=(56, 189, 248, a))
        d.text((136, card_top + 190), "frames · ops / sec", font=fonts["reg28"], fill=(203, 213, 225, a))

    # Beat 4 text
    if t >= 7.48:
        fade = 1.0 if t < 9.55 else 1.0 - ease_in_out_cubic(range01(t, 9.55, 9.98))
        op = int(255 * clamp01(range01(t, 7.50, 7.82)) * fade)
        lift_px = (1.0 - ease_out_cubic(range01(t, 7.50, 8.20))) * 140.0
        cy = HEIGHT - 995.0 + lift_px
        draw_centered(d, (540, cy - 150), "BENCHMARK READY", fonts["mono26"], (52, 211, 153, op))
        draw_centered(d, (540, cy - 60), "ModernGL", fonts["bold84"], (248, 250, 252, op))
        draw_centered(d, (540, cy + 28), "Headless GLSL 330 SDF Shader Pipeline", fonts["reg32"], (148, 163, 184, op))
        draw_centered(d, (540, cy + 110), "moderngl==5.13.0 · OpenGL 3.3", fonts["mono24"], (56, 189, 248, op))
        draw_centered(d, (540, cy + 192), "True GPU Glow · Grain · Pillow Text Layer", fonts["mono22"], (100, 116, 139, op))

    return img.tobytes()


def main() -> int:
    t_start = time.perf_counter()

    ctx = moderngl.create_standalone_context()
    print(f"GL  : {ctx.info['GL_RENDERER']} ({ctx.info['GL_VERSION']})")

    prog = ctx.program(vertex_shader=VERT_SHADER, fragment_shader=FRAG_SHADER)
    quad = np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype="f4")
    vbo = ctx.buffer(quad.tobytes())
    vao = ctx.simple_vertex_array(prog, vbo, "in_pos")

    fbo_tex = ctx.texture((WIDTH, HEIGHT), 4)
    fbo = ctx.framebuffer(color_attachments=[fbo_tex])

    ov_tex = ctx.texture((WIDTH, HEIGHT), 4)
    ov_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
    ov_tex.use(0)
    prog["u_overlay"] = 0
    prog["u_res"] = (float(WIDTH), float(HEIGHT))

    inter_reg = "C:\\Windows\\Fonts\\Inter-Regular-slnt=0.ttf"
    inter_bold = "C:\\Windows\\Fonts\\Inter-Bold-slnt=0.ttf"
    mono = "C:\\Windows\\Fonts\\CascadiaMono.ttf"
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
        "-f", "rawvideo", "-pix_fmt", "rgba",
        "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS),
        "-i", "pipe:0",
        "-i", str(AUDIO_PATH),
        "-map", "0:v:0", "-map", "1:a:0",
        "-vf", "vflip",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart",
        str(OUT_MP4),
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    overlay_s = 0.0
    gpu_s = 0.0
    for frame in range(TOTAL_FRAMES):
        t = frame / FPS
        o0 = time.perf_counter()
        ov_bytes = make_overlay(frame, fonts)
        overlay_s += time.perf_counter() - o0

        g0 = time.perf_counter()
        ov_tex.write(ov_bytes)
        fbo.use()
        prog["u_time"] = t
        vao.render(moderngl.TRIANGLE_STRIP)
        raw = fbo.read(components=4)
        gpu_s += time.perf_counter() - g0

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
    print(f"TIME: total={total:.2f}s | gpu_shader_read={gpu_s:.2f}s | pillow_overlay={overlay_s:.2f}s | avg_fps={TOTAL_FRAMES / total:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
