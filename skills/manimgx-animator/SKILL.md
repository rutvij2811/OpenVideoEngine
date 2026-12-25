---
name: manimgx-animator
description: Programmatic video skill powered by ManimGX (Rust + wgpu). Best for: Best all-around Tier 1 engine for math, diagrams, technical explainers, and agent-authored Python videos.
version: 1.0.0
license: MIT / Apache-2.0
---

# ManimGX (Rust + wgpu) (`manimgx-animator`)

> **Category**: Python Native / GPU Compute · **Score**: **4.61/5** · **10s 1080×1920 Render**: **`27.62s`** · **MP4 Size**: **`1.15 MB`** · **License**: `MIT / Apache-2.0`

## When to Use This Skill
Best all-around Tier 1 engine for math, diagrams, technical explainers, and agent-authored Python videos

## Prerequisites
- Python 3.14+ (or `uv`), FFmpeg
- Optional low-disk-drive setting: set `$env:VE_TOOLS_ROOT = "<path-to-large-drive>"` before running `setup.ps1` to keep caches/binaries off your OS drive.

## Pinned Stack
`manimgx==0.1.1`, `manimgx-fonts==2026.9.26.post1`, `skia-pathops==0.9.2`

## Quick Start (Isolated & Reproducible)
**Windows (PowerShell):**
```powershell
# 1. Install isolated dependencies
.\scripts\setup.ps1

# 2. Render the included 10s 1080x1920 canary clip (auto-generates 48 kHz beat audio)
.\scripts\render.ps1

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python .\scripts\verify.py .\out\manimgx-animator.mp4 .\out\contact-sheet.png
```

**macOS / Linux (Bash):**
```bash
# 1. Install isolated dependencies
./scripts/setup.sh

# 2. Render the included 10s 1080x1920 sample clip (auto-generates 48 kHz beat audio)
./scripts/render.sh

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python3 ./scripts/verify.py ./out/manimgx-animator.mp4 ./out/contact-sheet.png
```

## Determinism & Quality Rules
1. Every frame MUST be a pure deterministic function of `frame / fps` with fixed PRNG seeds.
2. Default output: **1080×1920 (9:16), 30 fps, H.264 `yuv420p`, `+faststart`, 48 kHz AAC stereo**.
3. Keep primary text & interactive UI inside Reels safe zones (`x: 72..1008`, `y: 96..1740`).
4. Always run `scripts/verify.py` and visually inspect `out/contact-sheet.png` after rendering.

## Strengths
- 5.1x faster than Manim CE on the EXACT same scene (27.62s vs 139.84s; 25.7s GPU render)
- Prebuilt win_amd64 Python 3.14 abi3 wheel installed in 19s — zero Rust compile, zero LaTeX, zero Chromium
- Built-in AI agent feedback loop: auto storyboard PNGs + layout linter catching pixel text height & line/text overlaps
- Heavier, punchier true-bold Inter typography than Manim CE + built-in encoder & Typst/mitex math

## Tradeoffs / Watchouts
- Very young v0.1.1 release — minor API diffs vs Manim CE (top-level easing imports, read-only derived frame_width)
- Layout linter had some noisy false-positives on intentional faint background grid lines & orbs
- Sequential self.play() clock pattern inherited from Manim CE; flat CSS-less UI primitives compared to HTML/GSAP

## Included Files
- `scripts/setup.ps1` / `scripts/setup.sh` — isolated dependency / binary installer
- `scripts/render.ps1` / `scripts/render.sh` — zero-hardcoded-path render runner
- `scripts/verify.py` — standalone `ffprobe` + 5-frame contact sheet validator
- `scripts/gen_audio.py` — deterministic 48 kHz beat track generator
- `examples/` — working canary scene (`canary.py`, `render.py`)
- `templates/` — starter 9:16 (and 16:9 opt-in) guidance
- `references/cheatsheet.md` — API gotchas, pinned versions, and tuning notes
