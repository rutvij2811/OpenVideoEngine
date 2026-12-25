---
name: godot-movie-renderer
description: Programmatic video skill powered by Godot 4.8 Movie Maker (Forward+ Vulkan 3D+2D). Best for: Rich 3D+2D hybrid reels, game-style explainers, rigged glTF characters, physics simulations, and unified MIT studio skills without needing a browser.
version: 1.0.0
license: MIT
---

# Godot 4.8 Movie Maker (Forward+ Vulkan 3D+2D) (`godot-movie-renderer`)

> **Category**: 3D / Game Engine (MIT Portable) · **Score**: **4.69/5** · **10s 1080×1920 Render**: **`26.11s`** · **MP4 Size**: **`2.39 MB`** · **License**: `MIT`

## When to Use This Skill
Rich 3D+2D hybrid reels, game-style explainers, rigged glTF characters, physics simulations, and unified MIT studio skills without needing a browser

## Prerequisites
- Portable Godot 4.x (~70 MB zip, auto-downloaded by setup.ps1), Vulkan GPU, Python 3, FFmpeg
- Optional low-disk-drive setting: set `$env:VE_TOOLS_ROOT = "<path-to-large-drive>"` before running `setup.ps1` to keep caches/binaries off your OS drive.

## Pinned Stack
`godot==4.8-stable`

## Quick Start (Isolated & Reproducible)
**Windows (PowerShell):**
```powershell
# 1. Install isolated dependencies
.\scripts\setup.ps1

# 2. Render the included 10s 1080x1920 canary clip (auto-generates 48 kHz beat audio)
.\scripts\render.ps1

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python .\scripts\verify.py .\out\godot-movie-renderer.mp4 .\out\contact-sheet.png
```

**macOS / Linux (Bash):**
```bash
# 1. Install isolated dependencies
./scripts/setup.sh

# 2. Render the included 10s 1080x1920 sample clip (auto-generates 48 kHz beat audio)
./scripts/render.sh

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python3 ./scripts/verify.py ./out/godot-movie-renderer.mp4 ./out/contact-sheet.png
```

## Determinism & Quality Rules
1. Every frame MUST be a pure deterministic function of `frame / fps` with fixed PRNG seeds.
2. Default output: **1080×1920 (9:16), 30 fps, H.264 `yuv420p`, `+faststart`, 48 kHz AAC stereo**.
3. Keep primary text & interactive UI inside Reels safe zones (`x: 72..1008`, `y: 96..1740`).
4. Always run `scripts/verify.py` and visually inspect `out/contact-sheet.png` after rendering.

## Strengths
- DARK HORSE 3D WINNER: 26.11s warm-cache total (11.5 fps!) — 1.4x faster than babylonjs-webgpu (36.63s) and 1.8x smaller MP4 (2.39 MB vs 4.21 MB)!
- Unified 2D + 3D + ACES Filmic Glow + shadows + fog + physics + GPUParticles3D + glTF + CanvasLayer TrueType HUD inside ONE portable 152 MB MIT executable
- Self-contained `_sc_` mode stores all caches strictly inside <VE_TOOLS_ROOT>\bin\godot\editor_data\ (zero %APPDATA% on C:, zero browser/Node/pip deps)
- Offscreen SubViewport (1080x1920) + `await RenderingServer.frame_post_draw` guarantees true full-res capture immune to OS laptop window-height clamping

## Tradeoffs / Watchouts
- Requires a display context (compact preview window) instead of pure `--headless` when capturing GPU Vulkan frames
- Vertical 9:16 Camera3D FOV math (`keep_height`) requires pulling camera far back (z=19) to avoid clipping wide 3D rigs/cards
- 152 MB portable binary + 41.0s first-run Vulkan shader compile before warm cache speeds up subsequent renders to 26.1s

## Included Files
- `scripts/setup.ps1` / `scripts/setup.sh` — isolated dependency / binary installer
- `scripts/render.ps1` / `scripts/render.sh` — zero-hardcoded-path render runner
- `scripts/verify.py` — standalone `ffprobe` + 5-frame contact sheet validator
- `scripts/gen_audio.py` — deterministic 48 kHz beat track generator
- `examples/` — working canary scene (`main.gd`, `main.tscn`, `project.godot`, `render.py`)
- `templates/` — starter 9:16 (and 16:9 opt-in) guidance
- `references/cheatsheet.md` — API gotchas, pinned versions, and tuning notes
