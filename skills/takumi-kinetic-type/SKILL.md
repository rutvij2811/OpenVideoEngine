---
name: takumi-kinetic-type
description: Programmatic video skill powered by Takumi (Rust Layout Engine). Best for: Kinetic typography, dynamic captions, data cards, UI reels, and overlay layer in hybrid engines.
version: 1.0.0
license: MIT
---

# Takumi (Rust Layout Engine) (`takumi-kinetic-type`)

> **Category**: Node.js Browserless Native · **Score**: **4.22/5** · **10s 1080×1920 Render**: **`42.01s`** · **MP4 Size**: **`1.17 MB`** · **License**: `MIT`

## When to Use This Skill
Kinetic typography, dynamic captions, data cards, UI reels, and overlay layer in hybrid engines

## Prerequisites
- Node.js 20+, FFmpeg
- Optional low-disk-drive setting: set `$env:VE_TOOLS_ROOT = "<path-to-large-drive>"` before running `setup.ps1` to keep caches/binaries off your OS drive.

## Pinned Stack
`@takumi-rs/core@2.23.2`

## Quick Start (Isolated & Reproducible)
**Windows (PowerShell):**
```powershell
# 1. Install isolated dependencies
.\scripts\setup.ps1

# 2. Render the included 10s 1080x1920 canary clip (auto-generates 48 kHz beat audio)
.\scripts\render.ps1

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python .\scripts\verify.py .\out\takumi-kinetic-type.mp4 .\out\contact-sheet.png
```

**macOS / Linux (Bash):**
```bash
# 1. Install isolated dependencies
./scripts/setup.sh

# 2. Render the included 10s 1080x1920 sample clip (auto-generates 48 kHz beat audio)
./scripts/render.sh

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python3 ./scripts/verify.py ./out/takumi-kinetic-type.mp4 ./out/contact-sheet.png
```

## Determinism & Quality Rules
1. Every frame MUST be a pure deterministic function of `frame / fps` with fixed PRNG seeds.
2. Default output: **1080×1920 (9:16), 30 fps, H.264 `yuv420p`, `+faststart`, 48 kHz AAC stereo**.
3. Keep primary text & interactive UI inside Reels safe zones (`x: 72..1008`, `y: 96..1740`).
4. Always run `scripts/verify.py` and visually inspect `out/contact-sheet.png` after rendering.

## Strengths
- 4s npm install with prebuilt Windows x64 native binary — zero Chromium/browser
- Accepts plain HTML + CSS + inline SVG directly with no JSX/bundler required
- Razor-sharp Inter & Cascadia Mono font rendering via registerFont
- Direct format:'raw' RGBA pixel buffer pipes cleanly into FFmpeg

## Tradeoffs / Watchouts
- 42.01s for 10s 1080x1920 (~7.1 fps) on CPU; Beat 4 box-shadow blur noticeably slower (~11s / 60 frames)
- Minor text-centering quirks inside inline SVG <text text-anchor='middle'> and some nested scaled flex cards
- No built-in 3D, WebGL shaders, physics, or motion blur (best as UI/typography layer in hybrids)

## Included Files
- `scripts/setup.ps1` / `scripts/setup.sh` — isolated dependency / binary installer
- `scripts/render.ps1` / `scripts/render.sh` — zero-hardcoded-path render runner
- `scripts/verify.py` — standalone `ffprobe` + 5-frame contact sheet validator
- `scripts/gen_audio.py` — deterministic 48 kHz beat track generator
- `examples/` — working canary scene (`package-lock.json`, `package.json`, `render.mjs`)
- `templates/` — starter 9:16 (and 16:9 opt-in) guidance
- `references/cheatsheet.md` — API gotchas, pinned versions, and tuning notes
