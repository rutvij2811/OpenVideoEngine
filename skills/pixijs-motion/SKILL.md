---
name: pixijs-motion
description: Programmatic video skill powered by PixiJS v8 (WebGPU 2D). Best for: Best all-around GPU 2D motion graphics engine: particles, glow/filters, custom shaders, sprites, and rich vector reels.
version: 1.0.0
license: MIT
---

# PixiJS v8 (WebGPU 2D) (`pixijs-motion`)

> **Category**: Node.js + Headless Chrome (Web/WebGPU) · **Score**: **4.65/5** · **10s 1080×1920 Render**: **`35.65s`** · **MP4 Size**: **`1.60 MB`** · **License**: `MIT`

## When to Use This Skill
Best all-around GPU 2D motion graphics engine: particles, glow/filters, custom shaders, sprites, and rich vector reels

## Prerequisites
- Node.js 20+, Google Chrome (system), FFmpeg
- Optional low-disk-drive setting: set `$env:VE_TOOLS_ROOT = "<path-to-large-drive>"` before running `setup.ps1` to keep caches/binaries off your OS drive.

## Pinned Stack
`pixi.js@8.24.0`, `gsap@3.15.1`, `playwright-core@1.66.1`

## Quick Start (Isolated & Reproducible)
**Windows (PowerShell):**
```powershell
# 1. Install isolated dependencies
.\scripts\setup.ps1

# 2. Render the included 10s 1080x1920 canary clip (auto-generates 48 kHz beat audio)
.\scripts\render.ps1

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python .\scripts\verify.py .\out\pixijs-motion.mp4 .\out\contact-sheet.png
```

**macOS / Linux (Bash):**
```bash
# 1. Install isolated dependencies
./scripts/setup.sh

# 2. Render the included 10s 1080x1920 sample clip (auto-generates 48 kHz beat audio)
./scripts/render.sh

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python3 ./scripts/verify.py ./out/pixijs-motion.mp4 ./out/contact-sheet.png
```

## Determinism & Quality Rules
1. Every frame MUST be a pure deterministic function of `frame / fps` with fixed PRNG seeds.
2. Default output: **1080×1920 (9:16), 30 fps, H.264 `yuv420p`, `+faststart`, 48 kHz AAC stereo**.
3. Keep primary text & interactive UI inside Reels safe zones (`x: 72..1008`, `y: 96..1740`).
4. Always run `scripts/verify.py` and visually inspect `out/contact-sheet.png` after rendering.

## Strengths
- True headless WebGPU activated on first try in system Chrome (zero Chromium download, zero bundler)
- 14 npm packages in 15s; single self-contained index.html worked cleanly on the very first run
- Real GPU BlurFilter glow orbs, glowing rim, glowing traveling packet, FillGradient typography, 80 particles, masked shimmer
- 3x faster than HyperFrames (35.65s vs 105.47s) with crisp 1.60 MB MP4 output

## Tradeoffs / Watchouts
- Manual coordinate positioning (no CSS Flexbox/Grid auto-layout out of the box)
- Requires headless browser (Chrome) for pixel capture/export
- 2D-first (true 3D cameras/PBR lighting require Three.js/Babylon.js — tested next in S10)

## Included Files
- `scripts/setup.ps1` / `scripts/setup.sh` — isolated dependency / binary installer
- `scripts/render.ps1` / `scripts/render.sh` — zero-hardcoded-path render runner
- `scripts/verify.py` — standalone `ffprobe` + 5-frame contact sheet validator
- `scripts/gen_audio.py` — deterministic 48 kHz beat track generator
- `examples/` — working canary scene (`index.html`, `package-lock.json`, `package.json`, `render.mjs`)
- `templates/` — starter 9:16 (and 16:9 opt-in) guidance
- `references/cheatsheet.md` — API gotchas, pinned versions, and tuning notes
