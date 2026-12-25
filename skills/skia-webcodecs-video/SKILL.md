---
name: skia-webcodecs-video
description: Programmatic video skill powered by Browserless Skia + WebCodecs + Mediabunny. Best for: Ultra-fast headless Reels/Shorts rendering & flagship core for a custom browserless engine.
version: 1.0.0
license: MIT / MPL-2.0
---

# Browserless Skia + WebCodecs + Mediabunny (`skia-webcodecs-video`)

> **Category**: Node.js Browserless Native · **Score**: **4.49/5** · **10s 1080×1920 Render**: **`26.17s`** · **MP4 Size**: **`1.23 MB`** · **License**: `MIT / MPL-2.0`

## When to Use This Skill
Ultra-fast headless Reels/Shorts rendering & flagship core for a custom browserless engine

## Prerequisites
- Node.js 20+ (zero browser, zero FFmpeg CLI required for encode)
- Optional low-disk-drive setting: set `$env:VE_TOOLS_ROOT = "<path-to-large-drive>"` before running `setup.ps1` to keep caches/binaries off your OS drive.

## Pinned Stack
`@napi-rs/canvas@1.2.1`, `mediabunny@1.66.8`, `@mediabunny/server@1.66.8`

## Quick Start (Isolated & Reproducible)
**Windows (PowerShell):**
```powershell
# 1. Install isolated dependencies
.\scripts\setup.ps1

# 2. Render the included 10s 1080x1920 canary clip (auto-generates 48 kHz beat audio)
.\scripts\render.ps1

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python .\scripts\verify.py .\out\skia-webcodecs-video.mp4 .\out\contact-sheet.png
```

**macOS / Linux (Bash):**
```bash
# 1. Install isolated dependencies
./scripts/setup.sh

# 2. Render the included 10s 1080x1920 sample clip (auto-generates 48 kHz beat audio)
./scripts/render.sh

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python3 ./scripts/verify.py ./out/skia-webcodecs-video.mp4 ./out/contact-sheet.png
```

## Determinism & Quality Rules
1. Every frame MUST be a pure deterministic function of `frame / fps` with fixed PRNG seeds.
2. Default output: **1080×1920 (9:16), 30 fps, H.264 `yuv420p`, `+faststart`, 48 kHz AAC stereo**.
3. Keep primary text & interactive UI inside Reels safe zones (`x: 72..1008`, `y: 96..1740`).
4. Always run `scripts/verify.py` and visually inspect `out/contact-sheet.png` after rendering.

## Strengths
- INSANE draw speed: 0.84s for all 300 1080x1920 frames (357 fps) on Skia — ~48x faster draw than Takumi
- Zero Chromium and zero FFmpeg CLI spawn — direct MP4 + AAC 48kHz muxing inside Node
- Dead-center typography and crisp shadows/clips/gradients via standard HTML5 Canvas 2D API
- 8s npm install with prebuilt Windows native binaries

## Tradeoffs / Watchouts
- No built-in CSS Flexbox/Grid auto-layout (manual coordinate math required for UI cards)
- Auto h264_nvenc failed on NVIDIA driver reporting NVENC 13.0 (node-av required 13.1 / driver 610+); fell back to software AVC (24.5s encode)
- No native 3D, GLSL shaders, or physics simulation

## Included Files
- `scripts/setup.ps1` / `scripts/setup.sh` — isolated dependency / binary installer
- `scripts/render.ps1` / `scripts/render.sh` — zero-hardcoded-path render runner
- `scripts/verify.py` — standalone `ffprobe` + 5-frame contact sheet validator
- `scripts/gen_audio.py` — deterministic 48 kHz beat track generator
- `examples/` — working canary scene (`package-lock.json`, `package.json`, `render.mjs`)
- `templates/` — starter 9:16 (and 16:9 opt-in) guidance
- `references/cheatsheet.md` — API gotchas, pinned versions, and tuning notes
