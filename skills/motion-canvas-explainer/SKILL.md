---
name: motion-canvas-explainer
description: Programmatic video skill powered by Motion Canvas. Best for: Polished technical explainers, animated diagrams, code/math walkthroughs where live preview studio shines.
version: 1.0.0
license: MIT
---

# Motion Canvas (`motion-canvas-explainer`)

> **Category**: Node.js + Headless Chrome (Web/WebGPU) · **Score**: **4.36/5** · **10s 1080×1920 Render**: **`29.89s`** · **MP4 Size**: **`0.97 MB`** · **License**: `MIT`

## When to Use This Skill
Polished technical explainers, animated diagrams, code/math walkthroughs where live preview studio shines

## Prerequisites
- Node.js 20+, Google Chrome (system), FFmpeg
- Optional low-disk-drive setting: set `$env:VE_TOOLS_ROOT = "<path-to-large-drive>"` before running `setup.ps1` to keep caches/binaries off your OS drive.

## Pinned Stack
`@motion-canvas/core@3.17.2`, `@motion-canvas/2d@3.17.2`, `@motion-canvas/vite-plugin@3.17.2`, `vite@5.4.19`, `playwright-core@1.66.1`

## Quick Start (Isolated & Reproducible)
**Windows (PowerShell):**
```powershell
# 1. Install isolated dependencies
.\scripts\setup.ps1

# 2. Render the included 10s 1080x1920 canary clip (auto-generates 48 kHz beat audio)
.\scripts\render.ps1

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python .\scripts\verify.py .\out\motion-canvas-explainer.mp4 .\out\contact-sheet.png
```

**macOS / Linux (Bash):**
```bash
# 1. Install isolated dependencies
./scripts/setup.sh

# 2. Render the included 10s 1080x1920 sample clip (auto-generates 48 kHz beat audio)
./scripts/render.sh

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python3 ./scripts/verify.py ./out/motion-canvas-explainer.mp4 ./out/contact-sheet.png
```

## Determinism & Quality Rules
1. Every frame MUST be a pure deterministic function of `frame / fps` with fixed PRNG seeds.
2. Default output: **1080×1920 (9:16), 30 fps, H.264 `yuv420p`, `+faststart`, 48 kHz AAC stereo**.
3. Keep primary text & interactive UI inside Reels safe zones (`x: 72..1008`, `y: 96..1740`).
4. Always run `scripts/verify.py` and visually inspect `out/contact-sheet.png` after rendering.

## Strengths
- Silky reactive signals + generator timelines (yield* all/delay/tween) — best motion ergonomics so far (4.8/5)
- 3.5x faster than HyperFrames (29.89s vs 105.47s) using system Chrome + lossless PNG blob loopback
- Smallest MP4 yet (0.97 MB) with razor-sharp vector/text output and native Line end={0->1} draw-on
- Includes full interactive live studio editor via npm run dev

## Tradeoffs / Watchouts
- No built-in headless CLI renderer — required custom Stage + PlaybackManager + PlaybackStatus + NoopTimeEvents bridge
- Needs Vite 5 pinned (peer conflict with Vite 8); raw RGBA loopback was 1s/frame (switched to PNG blob for 8.5x speedup)
- Center-origin coordinate system and verbose Gradient API take more boilerplate than CSS/HTML for web-style cards
- No built-in audio muxing inside our minimal headless Stage bridge (muxed cleanly via FFmpeg)

## Included Files
- `scripts/setup.ps1` / `scripts/setup.sh` — isolated dependency / binary installer
- `scripts/render.ps1` / `scripts/render.sh` — zero-hardcoded-path render runner
- `scripts/verify.py` — standalone `ffprobe` + 5-frame contact sheet validator
- `scripts/gen_audio.py` — deterministic 48 kHz beat track generator
- `examples/` — working canary scene (`export.html`, `package-lock.json`, `package.json`, `render.mjs`, `src`, `tsconfig.json`, `vite.config.ts`)
- `templates/` — starter 9:16 (and 16:9 opt-in) guidance
- `references/cheatsheet.md` — API gotchas, pinned versions, and tuning notes
