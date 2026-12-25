---
name: manim-ce-explainer
description: Programmatic video skill powered by Manim Community Edition. Best for: Precision math visualizers, geometric morphs, LaTeX explainers, and technical diagrams.
version: 1.0.0
license: MIT
---

# Manim Community Edition (`manim-ce-explainer`)

> **Category**: Python Native / GPU Compute · **Score**: **3.91/5** · **10s 1080×1920 Render**: **`139.84s`** · **MP4 Size**: **`1.36 MB`** · **License**: `MIT`

## When to Use This Skill
Precision math visualizers, geometric morphs, LaTeX explainers, and technical diagrams

## Prerequisites
- Python 3.12+ (or `uv`), FFmpeg
- Optional low-disk-drive setting: set `$env:VE_TOOLS_ROOT = "<path-to-large-drive>"` before running `setup.ps1` to keep caches/binaries off your OS drive.

## Pinned Stack
`manim==0.22.1`, `pycairo==1.29.2`, `manimpango==0.7.1`, `moderngl==5.13.0`, `skia-pathops==0.9.2`, `av==19.1.0`

## Quick Start (Isolated & Reproducible)
**Windows (PowerShell):**
```powershell
# 1. Install isolated dependencies
.\scripts\setup.ps1

# 2. Render the included 10s 1080x1920 canary clip (auto-generates 48 kHz beat audio)
.\scripts\render.ps1

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python .\scripts\verify.py .\out\manim-ce-explainer.mp4 .\out\contact-sheet.png
```

**macOS / Linux (Bash):**
```bash
# 1. Install isolated dependencies
./scripts/setup.sh

# 2. Render the included 10s 1080x1920 sample clip (auto-generates 48 kHz beat audio)
./scripts/render.sh

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python3 ./scripts/verify.py ./out/manim-ce-explainer.mp4 ./out/contact-sheet.png
```

## Determinism & Quality Rules
1. Every frame MUST be a pure deterministic function of `frame / fps` with fixed PRNG seeds.
2. Default output: **1080×1920 (9:16), 30 fps, H.264 `yuv420p`, `+faststart`, 48 kHz AAC stereo**.
3. Keep primary text & interactive UI inside Reels safe zones (`x: 72..1008`, `y: 96..1740`).
4. Always run `scripts/verify.py` and visually inspect `out/contact-sheet.png` after rendering.

## Strengths
- Gold-standard crisp vector geometry, Create() stroke draw-on, and huge math/diagram ecosystem
- Clean Python 3.12 isolated install via uv routed strictly to <VE_TOOLS_ROOT>\
- Compact 1.36 MB output with sharp ManimPango typography and zero Chromium
- Huge LLM training representation for equations, plots, and morph animations

## Tradeoffs / Watchouts
- Slowest engine in the bake-off so far: 139.84s total (131.46s CPU/PyCairo render = 2.1 fps)
- Requires isolated Python 3.12 venv and 33 wheels (scipy, av, pycairo, manimpango) — 1m05s install
- Sequential self.play() clock management + always_redraw() per-frame VGroup rebuilds add overhead
- No built-in CSS-style blur/bloom/shadow or modern UI auto-layout primitives

## Included Files
- `scripts/setup.ps1` / `scripts/setup.sh` — isolated dependency / binary installer
- `scripts/render.ps1` / `scripts/render.sh` — zero-hardcoded-path render runner
- `scripts/verify.py` — standalone `ffprobe` + 5-frame contact sheet validator
- `scripts/gen_audio.py` — deterministic 48 kHz beat track generator
- `examples/` — working canary scene (`canary.py`, `render.py`)
- `templates/` — starter 9:16 (and 16:9 opt-in) guidance
- `references/cheatsheet.md` — API gotchas, pinned versions, and tuning notes
