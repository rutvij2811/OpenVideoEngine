---
name: taichi-physics-reel
description: Programmatic video skill powered by Taichi (Python CUDA GPU Physics Simulation). Best for: Physics-driven VFX reels, data/swarm simulations, glowing particle transitions, and GPU background layers paired with a fast 2D UI compositor.
version: 1.0.0
license: Apache-2.0
---

# Taichi (Python CUDA GPU Physics Simulation) (`taichi-physics-reel`)

> **Category**: Python Native / GPU Compute · **Score**: **4.49/5** · **10s 1080×1920 Render**: **`28.96s`** · **MP4 Size**: **`6.86 MB`** · **License**: `Apache-2.0`

## When to Use This Skill
Physics-driven VFX reels, data/swarm simulations, glowing particle transitions, and GPU background layers paired with a fast 2D UI compositor

## Prerequisites
- Python 3.12+ (or `uv`), FFmpeg, NVIDIA CUDA or Vulkan GPU
- Optional low-disk-drive setting: set `$env:VE_TOOLS_ROOT = "<path-to-large-drive>"` before running `setup.ps1` to keep caches/binaries off your OS drive.

## Pinned Stack
`taichi==1.7.4`, `numpy==1.26.4`, `pillow==13.0.0`

## Quick Start (Isolated & Reproducible)
**Windows (PowerShell):**
```powershell
# 1. Install isolated dependencies
.\scripts\setup.ps1

# 2. Render the included 10s 1080x1920 canary clip (auto-generates 48 kHz beat audio)
.\scripts\render.ps1

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python .\scripts\verify.py .\out\taichi-physics-reel.mp4 .\out\contact-sheet.png
```

**macOS / Linux (Bash):**
```bash
# 1. Install isolated dependencies
./scripts/setup.sh

# 2. Render the included 10s 1080x1920 sample clip (auto-generates 48 kHz beat audio)
./scripts/render.sh

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python3 ./scripts/verify.py ./out/taichi-physics-reel.mp4 ./out/contact-sheet.png
```

## Determinism & Quality Rules
1. Every frame MUST be a pure deterministic function of `frame / fps` with fixed PRNG seeds.
2. Default output: **1080×1920 (9:16), 30 fps, H.264 `yuv420p`, `+faststart`, 48 kHz AAC stereo**.
3. Keep primary text & interactive UI inside Reels safe zones (`x: 72..1008`, `y: 96..1740`).
4. Always run `scripts/verify.py` and visually inspect `out/contact-sheet.png` after rendering.

## Strengths
- First engine running directly on the NVIDIA RTX 4060 via CUDA (arch=cuda) using pure Python @ti.kernel — zero GLSL/C++/Rust/browser
- 12,000 live spring-damper + vortex particles with persistent additive trails and filmic Reinhard tonemap in 7.31s (41.0 fps including GPU->CPU readback)
- Unmatched simulation ceiling for physics reels: fluids, cloth, MPM sand/snow, soft bodies, plasma streams, 100k+ particle swarms
- 28.96s warm-cache total (10.4 fps) — beats most browser and CPU engines

## Tradeoffs / Watchouts
- No native typography or UI layout: Pillow RGBA overlay consumed 16.97s (59% of total render time!) — screams for @napi-rs/canvas hybrid in S15
- High-frequency particle shimmer inflates H.264 bitrate (6.86 MB at CRF 21 vs 1.04-1.60 MB for vector engines; 12.86 MB at CRF 18)
- Heavier runtime requirement: Python 3.12 + numpy<2 pin + CUDA/Vulkan GPU + offline kernel cache
- Taichi syntax quirks (incompatible with `from __future__ import annotations`, explicit return vector types, no branch-local variable creation)

## Included Files
- `scripts/setup.ps1` / `scripts/setup.sh` — isolated dependency / binary installer
- `scripts/render.ps1` / `scripts/render.sh` — zero-hardcoded-path render runner
- `scripts/verify.py` — standalone `ffprobe` + 5-frame contact sheet validator
- `scripts/gen_audio.py` — deterministic 48 kHz beat track generator
- `examples/` — working canary scene (`render.py`)
- `templates/` — starter 9:16 (and 16:9 opt-in) guidance
- `references/cheatsheet.md` — API gotchas, pinned versions, and tuning notes
