---
name: hyperframes-video
description: Programmatic video skill powered by HyperFrames (HTML/CSS/GSAP). Best for: Highest-DX agent-authored explainers, kinetic web typography, transparent overlays, and rapid HTML/GSAP prototypes.
version: 1.0.0
license: Apache-2.0
---

# HyperFrames (HTML/CSS/GSAP) (`hyperframes-video`)

> **Category**: Node.js + Headless Chrome (Web/WebGPU) · **Score**: **4.30/5** · **10s 1080×1920 Render**: **`105.47s`** · **MP4 Size**: **`2.46 MB`** · **License**: `Apache-2.0`

## When to Use This Skill
Highest-DX agent-authored explainers, kinetic web typography, transparent overlays, and rapid HTML/GSAP prototypes

## Prerequisites
- Node.js 20+, Google Chrome (system), FFmpeg
- Optional low-disk-drive setting: set `$env:VE_TOOLS_ROOT = "<path-to-large-drive>"` before running `setup.ps1` to keep caches/binaries off your OS drive.

## Pinned Stack
`hyperframes@0.10.52`, `gsap@3.15.1`

## Quick Start (Isolated & Reproducible)
**Windows (PowerShell):**
```powershell
# 1. Install isolated dependencies
.\scripts\setup.ps1

# 2. Render the included 10s 1080x1920 canary clip (auto-generates 48 kHz beat audio)
.\scripts\render.ps1

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python .\scripts\verify.py .\out\hyperframes-video.mp4 .\out\contact-sheet.png
```

**macOS / Linux (Bash):**
```bash
# 1. Install isolated dependencies
./scripts/setup.sh

# 2. Render the included 10s 1080x1920 sample clip (auto-generates 48 kHz beat audio)
./scripts/render.sh

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python3 ./scripts/verify.py ./out/hyperframes-video.mp4 ./out/contact-sheet.png
```

## Determinism & Quality Rules
1. Every frame MUST be a pure deterministic function of `frame / fps` with fixed PRNG seeds.
2. Default output: **1080×1920 (9:16), 30 fps, H.264 `yuv420p`, `+faststart`, 48 kHz AAC stereo**.
3. Keep primary text & interactive UI inside Reels safe zones (`x: 72..1008`, `y: 96..1740`).
4. Always run `scripts/verify.py` and visually inspect `out/contact-sheet.png` after rendering.

## Strengths
- Best AI authoring DX so far (5.0/5): plain HTML/CSS/SVG + GSAP + built-in lint, check, docs, snapshot, beats, audio CLI
- Full browser CSS power: background-clip:text gradients, backdrop-filter blur, CSS 3D perspective, SVG stroke-dashoffset
- Pixel-perfect HarfBuzz/Blink font rendering and dead-center Flexbox alignment
- Supports transparent WebM/ProRes, parameterized --variables, --batch, local Kokoro TTS & Whisper

## Tradeoffs / Watchouts
- Slowest render so far: 105.47s total (97.7s CLI = 2.8 fps); 15.8s browser setup + 78.0s 5-worker screenshot capture
- Multiple Chrome workers timed out gracefully at shutdown (extra cleanup overhead)
- Requires Chrome + relocating --frames-cache-dir off small C: drives; blocks file:/// font URLs unless --include-outside-files is passed
- Defaults to downloading chrome-headless-shell unless PUPPETEER_EXECUTABLE_PATH points at system Chrome

## Included Files
- `scripts/setup.ps1` / `scripts/setup.sh` — isolated dependency / binary installer
- `scripts/render.ps1` / `scripts/render.sh` — zero-hardcoded-path render runner
- `scripts/verify.py` — standalone `ffprobe` + 5-frame contact sheet validator
- `scripts/gen_audio.py` — deterministic 48 kHz beat track generator
- `examples/` — working canary scene (`index.html`, `package-lock.json`, `package.json`, `render.mjs`)
- `templates/` — starter 9:16 (and 16:9 opt-in) guidance
- `references/cheatsheet.md` — API gotchas, pinned versions, and tuning notes
