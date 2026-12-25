---
name: vector-rig-composer
description: Programmatic video skill powered by ThorVG (C++ Vector + Lottie Runtime). Best for: Browserless Lottie/SVG vector motion graphics, drop-in animated stickers/mascots, and lightweight Python video skills.
version: 1.0.0
license: MIT
---

# ThorVG (C++ Vector + Lottie Runtime) (`vector-rig-composer`)

> **Category**: Python Native / GPU Compute · **Score**: **4.58/5** · **10s 1080×1920 Render**: **`32.90s`** · **MP4 Size**: **`1.26 MB`** · **License**: `MIT`

## When to Use This Skill
Browserless Lottie/SVG vector motion graphics, drop-in animated stickers/mascots, and lightweight Python video skills

## Prerequisites
- Python 3.14+ (or `uv`), FFmpeg
- Optional low-disk-drive setting: set `$env:VE_TOOLS_ROOT = "<path-to-large-drive>"` before running `setup.ps1` to keep caches/binaries off your OS drive.

## Pinned Stack
`thorvg-python==1.1.4`, `pillow==13.0.0`, `numpy==2.5.5`

## Quick Start (Isolated & Reproducible)
**Windows (PowerShell):**
```powershell
# 1. Install isolated dependencies
.\scripts\setup.ps1

# 2. Render the included 10s 1080x1920 canary clip (auto-generates 48 kHz beat audio)
.\scripts\render.ps1

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python .\scripts\verify.py .\out\vector-rig-composer.mp4 .\out\contact-sheet.png
```

**macOS / Linux (Bash):**
```bash
# 1. Install isolated dependencies
./scripts/setup.sh

# 2. Render the included 10s 1080x1920 sample clip (auto-generates 48 kHz beat audio)
./scripts/render.sh

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python3 ./scripts/verify.py ./out/vector-rig-composer.mp4 ./out/contact-sheet.png
```

## Determinism & Quality Rules
1. Every frame MUST be a pure deterministic function of `frame / fps` with fixed PRNG seeds.
2. Default output: **1080×1920 (9:16), 30 fps, H.264 `yuv420p`, `+faststart`, 48 kHz AAC stereo**.
3. Keep primary text & interactive UI inside Reels safe zones (`x: 72..1008`, `y: 96..1740`).
4. Always run `scripts/verify.py` and visually inspect `out/contact-sheet.png` after rendering.

## Strengths
- 4.23s uv install (3 wheels on Python 3.14) — prebuilt Windows x64 C++ DLL, zero browser, zero Rust compile
- Native LottieAnimation playback + TrimPath stroke draw-on + Linear/RadialGradient text + C++ DropShadow/GaussianBlur/MotionBlur
- 32.90s total (9.1 fps) multi-threaded 8-thread CPU vector rasterizer, compact 1.26 MB MP4
- Near-perfect Portability (4.9/5) and Visual Polish (4.7/5)

## Tradeoffs / Watchouts
- ctypes-style API quirks: (Result, value) tuple returns, TTF fonts registered by filename stem (not CSS family name), manual ref() ownership when reusing Lottie Picture across frames
- No 3D/WebGL shaders or CSS Flexbox/Grid auto-layout
- Hand-authoring complex Lottie JSON rigs purely in code is verbose (best consuming designer/template .json assets)

## Included Files
- `scripts/setup.ps1` / `scripts/setup.sh` — isolated dependency / binary installer
- `scripts/render.ps1` / `scripts/render.sh` — zero-hardcoded-path render runner
- `scripts/verify.py` — standalone `ffprobe` + 5-frame contact sheet validator
- `scripts/gen_audio.py` — deterministic 48 kHz beat track generator
- `examples/` — working canary scene (`orbit_rig.json`, `render.py`)
- `templates/` — starter 9:16 (and 16:9 opt-in) guidance
- `references/cheatsheet.md` — API gotchas, pinned versions, and tuning notes
