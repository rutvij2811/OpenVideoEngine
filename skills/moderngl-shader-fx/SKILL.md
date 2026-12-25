---
name: moderngl-shader-fx
description: Programmatic video skill powered by ModernGL (Headless GLSL Shaders). Best for: Procedural VFX, glowing backgrounds, SDF transitions, lighting/bloom passes, and VFX layer inside hybrid engines.
version: 1.0.0
license: MIT
---

# ModernGL (Headless GLSL Shaders) (`moderngl-shader-fx`)

> **Category**: Python Native / GPU Compute · **Score**: **4.29/5** · **10s 1080×1920 Render**: **`30.48s`** · **MP4 Size**: **`3.60 MB`** · **License**: `MIT`

## When to Use This Skill
Procedural VFX, glowing backgrounds, SDF transitions, lighting/bloom passes, and VFX layer inside hybrid engines

## Prerequisites
- Python 3.14+ (or `uv`), FFmpeg
- Optional low-disk-drive setting: set `$env:VE_TOOLS_ROOT = "<path-to-large-drive>"` before running `setup.ps1` to keep caches/binaries off your OS drive.

## Pinned Stack
`moderngl==5.13.0`, `glcontext==3.3.0`, `numpy==2.5.5`, `pillow==13.0.0`

## Quick Start (Isolated & Reproducible)
**Windows (PowerShell):**
```powershell
# 1. Install isolated dependencies
.\scripts\setup.ps1

# 2. Render the included 10s 1080x1920 canary clip (auto-generates 48 kHz beat audio)
.\scripts\render.ps1

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python .\scripts\verify.py .\out\moderngl-shader-fx.mp4 .\out\contact-sheet.png
```

**macOS / Linux (Bash):**
```bash
# 1. Install isolated dependencies
./scripts/setup.sh

# 2. Render the included 10s 1080x1920 sample clip (auto-generates 48 kHz beat audio)
./scripts/render.sh

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python3 ./scripts/verify.py ./out/moderngl-shader-fx.mp4 ./out/contact-sheet.png
```

## Determinism & Quality Rules
1. Every frame MUST be a pure deterministic function of `frame / fps` with fixed PRNG seeds.
2. Default output: **1080×1920 (9:16), 30 fps, H.264 `yuv420p`, `+faststart`, 48 kHz AAC stereo**.
3. Keep primary text & interactive UI inside Reels safe zones (`x: 72..1008`, `y: 96..1740`).
4. Always run `scripts/verify.py` and visually inspect `out/contact-sheet.png` after rendering.

## Strengths
- Highest visual polish so far (4.9/5): true bloom, neon glow, SDF smooth-min, volumetric aurora, bokeh, laser edges, specular glass sweep
- True headless OpenGL 3.3 context with zero display/browser (standalone=True)
- Prebuilt Python 3.14 wheels installed in 17s via uv (cache on F:)
- GPU shader + readback took only 12.20s even on integrated Intel UHD

## Tradeoffs / Watchouts
- No native text/UI layout in GLSL — Pillow CPU overlay took 15.59s (>50% of total render time)
- Raw GLSL SDF authoring has higher friction (column-major mat2 sign bugs, Y-up vs Y-down overlay coordinate sync)
- Windows WGL headless context defaulted to Intel UHD instead of RTX 4060
- High-amplitude animated grain bloats H.264 size (12.32 MB -> 3.60 MB after dialing grain down)

## Included Files
- `scripts/setup.ps1` / `scripts/setup.sh` — isolated dependency / binary installer
- `scripts/render.ps1` / `scripts/render.sh` — zero-hardcoded-path render runner
- `scripts/verify.py` — standalone `ffprobe` + 5-frame contact sheet validator
- `scripts/gen_audio.py` — deterministic 48 kHz beat track generator
- `examples/` — working canary scene (`render.py`)
- `templates/` — starter 9:16 (and 16:9 opt-in) guidance
- `references/cheatsheet.md` — API gotchas, pinned versions, and tuning notes
