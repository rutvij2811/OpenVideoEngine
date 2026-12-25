---
name: typst-diagram-video
description: Programmatic video skill powered by Typst (Single-Process Rust Batch). Best for: Educational/technical Reels, code walkthroughs, math/equation explainers, crisp diagrams, and SVG/caption asset generation.
version: 1.0.0
license: Apache-2.0
---

# Typst (Single-Process Rust Batch) (`typst-diagram-video`)

> **Category**: Browserless Typography & Diagrams · **Score**: **4.61/5** · **10s 1080×1920 Render**: **`23.32s`** · **MP4 Size**: **`1.04 MB`** · **License**: `Apache-2.0`

## When to Use This Skill
Educational/technical Reels, code walkthroughs, math/equation explainers, crisp diagrams, and SVG/caption asset generation

## Prerequisites
- Typst standalone binary (~21 MB, auto-installed by setup.ps1), Python 3 stdlib, FFmpeg
- Optional low-disk-drive setting: set `$env:VE_TOOLS_ROOT = "<path-to-large-drive>"` before running `setup.ps1` to keep caches/binaries off your OS drive.

## Pinned Stack
`typst@0.15.1`

## Quick Start (Isolated & Reproducible)
**Windows (PowerShell):**
```powershell
# 1. Install isolated dependencies
.\scripts\setup.ps1

# 2. Render the included 10s 1080x1920 canary clip (auto-generates 48 kHz beat audio)
.\scripts\render.ps1

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python .\scripts\verify.py .\out\typst-diagram-video.mp4 .\out\contact-sheet.png
```

**macOS / Linux (Bash):**
```bash
# 1. Install isolated dependencies
./scripts/setup.sh

# 2. Render the included 10s 1080x1920 sample clip (auto-generates 48 kHz beat audio)
./scripts/render.sh

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python3 ./scripts/verify.py ./out/typst-diagram-video.mp4 ./out/contact-sheet.png
```

## Determinism & Quality Rules
1. Every frame MUST be a pure deterministic function of `frame / fps` with fixed PRNG seeds.
2. Default output: **1080×1920 (9:16), 30 fps, H.264 `yuv420p`, `+faststart`, 48 kHz AAC stereo**.
3. Keep primary text & interactive UI inside Reels safe zones (`x: 72..1008`, `y: 96..1740`).
4. Always run `scripts/verify.py` and visually inspect `out/contact-sheet.png` after rendering.

## Strengths
- DARK HORSE WINNER: 23.32s total (16.22s for all 300 1080x1920 frames = 12.9 fps) — fastest browserless typography & diagram engine in the catalog!
- #1 Text Crispness (5.0/5): publication-grade typesetting + native zero-LaTeX math equations
- #1 Portability (5.0/5): ONE 21.4 MB standalone Rust binary, Apache-2.0, zero browser/Node/Python/LaTeX deps
- 1.04 MB crisp MP4 with radial/linear gradients and exact deterministic pure-functional rendering

## Tradeoffs / Watchouts
- Cold-spawning typst.exe per frame is 7.2x slower (167.24s) — single-process multi-page batch mode (f-{0p}.png) is essential
- No native 3D, GLSL shaders, glow/bloom, video decoding, or audio mixing
- Minor Typst syntax learning curve between code mode and content mode (# prefix)

## Included Files
- `scripts/setup.ps1` / `scripts/setup.sh` — isolated dependency / binary installer
- `scripts/render.ps1` / `scripts/render.sh` — zero-hardcoded-path render runner
- `scripts/verify.py` — standalone `ffprobe` + 5-frame contact sheet validator
- `scripts/gen_audio.py` — deterministic 48 kHz beat track generator
- `examples/` — working canary scene (`canary.typ`, `render.py`)
- `templates/` — starter 9:16 (and 16:9 opt-in) guidance
- `references/cheatsheet.md` — API gotchas, pinned versions, and tuning notes
