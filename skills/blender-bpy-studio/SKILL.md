---
name: blender-bpy-studio
description: Programmatic video skill powered by Blender 5.3 Python (bpy + EEVEE + AgX). Best for: Hero cinematic 3D product reveals, studio-lit Shorts, Geometry Nodes simulations, and stylized 2.5D Grease Pencil shots where render speed is secondary to studio lighting.
version: 1.0.0
license: GPL-2.0+
---

# Blender 5.3 Python (bpy + EEVEE + AgX) (`blender-bpy-studio`)

> **Category**: 3D / Studio PBR (Headless bpy) · **Score**: **4.38/5** · **10s 1080×1920 Render**: **`81.23s`** · **MP4 Size**: **`1.89 MB`** · **License**: `GPL-2.0+`

## When to Use This Skill
Hero cinematic 3D product reveals, studio-lit Shorts, Geometry Nodes simulations, and stylized 2.5D Grease Pencil shots where render speed is secondary to studio lighting

## Prerequisites
- Portable Blender 4.2+/5.x (~400 MB zip, ~955 MB extracted), Python 3, FFmpeg
- Optional low-disk-drive setting: set `$env:VE_TOOLS_ROOT = "<path-to-large-drive>"` before running `setup.ps1` to keep caches/binaries off your OS drive.

## Pinned Stack
`blender==5.3.1`, `bpy`

## Quick Start (Isolated & Reproducible)
**Windows (PowerShell):**
```powershell
# 1. Install isolated dependencies
.\scripts\setup.ps1

# 2. Render the included 10s 1080x1920 canary clip (auto-generates 48 kHz beat audio)
.\scripts\render.ps1

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python .\scripts\verify.py .\out\blender-bpy-studio.mp4 .\out\contact-sheet.png
```

**macOS / Linux (Bash):**
```bash
# 1. Install isolated dependencies
./scripts/setup.sh

# 2. Render the included 10s 1080x1920 sample clip (auto-generates 48 kHz beat audio)
./scripts/render.sh

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python3 ./scripts/verify.py ./out/blender-bpy-studio.mp4 ./out/contact-sheet.png
```

## Determinism & Quality Rules
1. Every frame MUST be a pure deterministic function of `frame / fps` with fixed PRNG seeds.
2. Default output: **1080×1920 (9:16), 30 fps, H.264 `yuv420p`, `+faststart`, 48 kHz AAC stereo**.
3. Keep primary text & interactive UI inside Reels safe zones (`x: 72..1008`, `y: 96..1740`).
4. Always run `scripts/verify.py` and visually inspect `out/contact-sheet.png` after rendering.

## Strengths
- Unmatched studio product-render aesthetics: real 3-point Area Lights, smooth beveled PBR metal/roughness, AgX cinematic tone curve, and specular sweeps across every card and node
- Smallest 3D MP4 in the entire bake-off (1.89 MB vs Godot 2.39 MB and Babylon.js 4.21 MB)
- Surprisingly fast for full Blender 5.3.1 EEVEE: 81.23s total (3.7 fps) — beats both hyperframes (105.47s) and manim-ce (139.84s) on the first try!
- Highest theoretical ceiling on Earth: Cycles path tracing, Geometry Nodes, Grease Pencil 2.5D, fluids/cloth/smoke, rigging/IK, and native 3D extruded vector FONT objects

## Tradeoffs / Watchouts
- Heaviest footprint (405.6 MB zip, 954.6 MB extracted portable install on F:)
- 3.1x slower than godot-movie-maker (26.11s) and 30x slower than vello-rust (2.71s)
- Blender 5.x API churn: legacy scene.use_nodes compositor replaced by compositing_node_group (skipped Fog Glow here), and AgX slightly desaturates bright emission colors into pastels
- More verbose bpy boilerplate than GDScript/HTML/Typst; small mono 3D text loses crispness vs 2D HarfBuzz/Skia

## Included Files
- `scripts/setup.ps1` / `scripts/setup.sh` — isolated dependency / binary installer
- `scripts/render.ps1` / `scripts/render.sh` — zero-hardcoded-path render runner
- `scripts/verify.py` — standalone `ffprobe` + 5-frame contact sheet validator
- `scripts/gen_audio.py` — deterministic 48 kHz beat track generator
- `examples/` — working canary scene (`render.py`, `scene.py`)
- `templates/` — starter 9:16 (and 16:9 opt-in) guidance
- `references/cheatsheet.md` — API gotchas, pinned versions, and tuning notes
