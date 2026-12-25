---
name: web3d-motion-studio
description: Programmatic video skill powered by Babylon.js 9 (3D PBR + HUD). Best for: 3D product reveals, isometric tech stacks, orbiting hero shots, glTF character animation, and cinematic Shorts.
version: 1.0.0
license: Apache-2.0
---

# Babylon.js 9 (3D PBR + HUD) (`web3d-motion-studio`)

> **Category**: Node.js + Headless Chrome (Web/WebGPU) · **Score**: **4.56/5** · **10s 1080×1920 Render**: **`36.63s`** · **MP4 Size**: **`4.21 MB`** · **License**: `Apache-2.0`

## When to Use This Skill
3D product reveals, isometric tech stacks, orbiting hero shots, glTF character animation, and cinematic Shorts

## Prerequisites
- Node.js 20+, Google Chrome (system), FFmpeg
- Optional low-disk-drive setting: set `$env:VE_TOOLS_ROOT = "<path-to-large-drive>"` before running `setup.ps1` to keep caches/binaries off your OS drive.

## Pinned Stack
`babylonjs@9.40.0`, `playwright-core@1.66.1`

## Quick Start (Isolated & Reproducible)
**Windows (PowerShell):**
```powershell
# 1. Install isolated dependencies
.\scripts\setup.ps1

# 2. Render the included 10s 1080x1920 canary clip (auto-generates 48 kHz beat audio)
.\scripts\render.ps1

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python .\scripts\verify.py .\out\web3d-motion-studio.mp4 .\out\contact-sheet.png
```

**macOS / Linux (Bash):**
```bash
# 1. Install isolated dependencies
./scripts/setup.sh

# 2. Render the included 10s 1080x1920 sample clip (auto-generates 48 kHz beat audio)
./scripts/render.sh

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python3 ./scripts/verify.py ./out/web3d-motion-studio.mp4 ./out/contact-sheet.png
```

## Determinism & Quality Rules
1. Every frame MUST be a pure deterministic function of `frame / fps` with fixed PRNG seeds.
2. Default output: **1080×1920 (9:16), 30 fps, H.264 `yuv420p`, `+faststart`, 48 kHz AAC stereo**.
3. Keep primary text & interactive UI inside Reels safe zones (`x: 72..1008`, `y: 96..1740`).
4. Always run `scripts/verify.py` and visually inspect `out/contact-sheet.png` after rendering.

## Strengths
- Tied #1 Visual Polish (4.9/5) and sole #1 Richness (5.0/5): real PBR reflections, shadow maps, GlowLayer, fog, orbiting 3D cameras
- 2 npm packages installed in 4s — zero bundler, zero Chromium download onto C:
- 36.63s (8.2 fps) for FULL 3D PBR + real cast shadows + 34 floating 3D spheres + 2D HUD overlay
- Composited 2D Canvas HUD keeps text razor-sharp over complex 3D scenes

## Tradeoffs / Watchouts
- Headless Chromium WebGPUEngine swapchain returned blank on synchronous ctx.drawImage() — used WebGL2 preserveDrawingBuffer:true instead
- 9:16 vertical camera framing, FOV, and GlowLayer exposure needed an extra tuning pass
- 4.21 MB output (higher detail/fog/moving 3D lighting compresses heavier than flat 2D)

## Included Files
- `scripts/setup.ps1` / `scripts/setup.sh` — isolated dependency / binary installer
- `scripts/render.ps1` / `scripts/render.sh` — zero-hardcoded-path render runner
- `scripts/verify.py` — standalone `ffprobe` + 5-frame contact sheet validator
- `scripts/gen_audio.py` — deterministic 48 kHz beat track generator
- `examples/` — working canary scene (`index.html`, `package-lock.json`, `package.json`, `render.mjs`)
- `templates/` — starter 9:16 (and 16:9 opt-in) guidance
- `references/cheatsheet.md` — API gotchas, pinned versions, and tuning notes
