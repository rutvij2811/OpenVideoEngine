---
name: revideo-studio
description: Programmatic video skill powered by Revideo. Best for: Parameterized server-side generator videos & multi-worker cloud renders with MIT licensing.
version: 1.0.0
license: MIT
---

# Revideo (`revideo-studio`)

> **Category**: Node.js + Headless Chrome (Web/WebGPU) · **Score**: **4.25/5** · **10s 1080×1920 Render**: **`62.51s`** · **MP4 Size**: **`0.73 MB`** · **License**: `MIT`

## When to Use This Skill
Parameterized server-side generator videos & multi-worker cloud renders with MIT licensing

## Prerequisites
- Node.js 20+, Google Chrome (system), FFmpeg
- Optional low-disk-drive setting: set `$env:VE_TOOLS_ROOT = "<path-to-large-drive>"` before running `setup.ps1` to keep caches/binaries off your OS drive.

## Pinned Stack
`@revideo/core@0.11.0`, `@revideo/2d@0.11.0`, `@revideo/renderer@0.11.0`, `@revideo/ui@0.11.0`, `vite@5.4.19`

## Quick Start (Isolated & Reproducible)
**Windows (PowerShell):**
```powershell
# 1. Install isolated dependencies
.\scripts\setup.ps1

# 2. Render the included 10s 1080x1920 canary clip (auto-generates 48 kHz beat audio)
.\scripts\render.ps1

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python .\scripts\verify.py .\out\revideo-studio.mp4 .\out\contact-sheet.png
```

**macOS / Linux (Bash):**
```bash
# 1. Install isolated dependencies
./scripts/setup.sh

# 2. Render the included 10s 1080x1920 sample clip (auto-generates 48 kHz beat audio)
./scripts/render.sh

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python3 ./scripts/verify.py ./out/revideo-studio.mp4 ./out/contact-sheet.png
```

## Determinism & Quality Rules
1. Every frame MUST be a pure deterministic function of `frame / fps` with fixed PRNG seeds.
2. Default output: **1080×1920 (9:16), 30 fps, H.264 `yuv420p`, `+faststart`, 48 kHz AAC stereo**.
3. Keep primary text & interactive UI inside Reels safe zones (`x: 72..1008`, `y: 96..1740`).
4. Always run `scripts/verify.py` and visually inspect `out/contact-sheet.png` after rendering.

## Strengths
- Official headless renderVideo() API (much cleaner than Motion Canvas's custom Stage bridge)
- Smallest MP4 in the entire bake-off so far (0.73 MB) with crisp radial/linear Gradients
- Built-in parallel worker support, parameterized variables, and MIT license
- Skipped Puppeteer Chromium download cleanly by pointing to system Chrome

## Tradeoffs / Watchouts
- 2.1x slower than Motion Canvas custom PNG bridge (62.51s vs 29.89s at workers:1)
- Windows bug in @revideo/renderer@0.11.0: unescaped backslashes in virtual module import require POSIX forward slashes
- Unlisted peer dep (@revideo/ui) required at runtime even for headless renders
- Silent bug: dynamic <Txt text={() => ...}> rendered blank in 0.11.0 (required explicit ref.text() inside tween); <Audio> resolved against parent public/

## Included Files
- `scripts/setup.ps1` / `scripts/setup.sh` — isolated dependency / binary installer
- `scripts/render.ps1` / `scripts/render.sh` — zero-hardcoded-path render runner
- `scripts/verify.py` — standalone `ffprobe` + 5-frame contact sheet validator
- `scripts/gen_audio.py` — deterministic 48 kHz beat track generator
- `examples/` — working canary scene (`package-lock.json`, `package.json`, `render.ts`, `src`, `tsconfig.json`)
- `templates/` — starter 9:16 (and 16:9 opt-in) guidance
- `references/cheatsheet.md` — API gotchas, pinned versions, and tuning notes
