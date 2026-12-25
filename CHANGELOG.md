# Changelog

All notable changes to **OpenVideoEngine** are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] — 2026-12-25

### Added
- **18 benchmarked programmatic video & animation Agent Skills** under `skills/`, each packaged with `SKILL.md`, cross-platform `scripts/` (`setup.ps1`, `render.ps1`, `setup.sh`, `render.sh`, `verify.py`, `gen_audio.py`), starter `templates/`, deterministic `examples/`, and `references/cheatsheet.md`:
  - `vello-dsl-video` (Rust + Vello + Taffy Flexbox + JSON DSL, `2.73s`, `4.93/5`)
  - `shader-takumi-hybrid` (ModernGL GLSL + Takumi Flexbox + Skia, `11.62s`, `4.76/5`)
  - `vello-vector-engine` (Rust + `wgpu 30` + Vello compute vector, `2.71s`, `4.73/5`)
  - `godot-movie-renderer` (Godot 4.8 Forward+ Vulkan 3D + 2D HUD, `26.11s`, `4.69/5`)
  - `pixijs-motion` (PixiJS v8 headless WebGPU 2D + GSAP, `35.65s`, `4.65/5`)
  - `typst-diagram-video` (Typst 0.15.1 single-process batch, `23.32s`, `4.61/5`)
  - `manimgx-animator` (ManimGX Python + Rust/`wgpu`, `27.62s`, `4.61/5`)
  - `vector-rig-composer` (ThorVG C++ Vector + native Lottie, `32.90s`, `4.58/5`)
  - `web3d-motion-studio` (Babylon.js 9 3D PBR + 2D HUD, `36.63s`, `4.56/5`)
  - `skia-webcodecs-video` (`@napi-rs/canvas` Skia + Mediabunny, `26.17s`, `4.49/5`)
  - `taichi-physics-reel` (Python + Taichi CUDA GPU Physics, `28.96s`, `4.49/5`)
  - `blender-bpy-studio` (Blender 5.3 headless `bpy` EEVEE + AgX, `81.23s`, `4.38/5`)
  - `motion-canvas-explainer` (Motion Canvas TS + custom Stage bridge, `29.89s`, `4.36/5`)
  - `hyperframes-video` (HyperFrames HTML/CSS/SVG + GSAP, `105.47s`, `4.30/5`)
  - `moderngl-shader-fx` (ModernGL OpenGL 3.3 GLSL Shaders, `30.48s`, `4.29/5`)
  - `revideo-studio` (Revideo MIT Motion Canvas fork, `62.51s`, `4.25/5`)
  - `takumi-kinetic-type` (Takumi Rust Flexbox/Grid HTML layout, `42.01s`, `4.22/5`)
  - `manim-ce-explainer` (Manim Community Edition PyCairo, `139.84s`, `3.91/5`)
- **Modern GitHub Pages Showcase (`docs/`)**:
  - Zero-build dark cinema-studio UI with light/dark theme toggle.
  - All 18 full-resolution `1080×1920` `30 fps` H.264/AAC sample clips with lazy-loaded posters and 5-frame contact sheets.
  - Filterable video gallery (search, category pills, license filter, sort by score/speed/size).
  - Side-by-side synced comparison player (2–3 engines, unified play/pause/restart/scrub, beat markers, audio solo selector, speed control).
  - Interactive skill installation command builder (`npx skills add`, Windows PowerShell, macOS/Linux Bash, global vs project target, version pinning, optional `VE_TOOLS_ROOT`).
  - Benchmark explorer with visual bar charts, sortable leaderboard, and methodology summary.
- **Automation & Tooling**:
  - `scripts/stage_media.py` — non-destructive media staging, `ffprobe` validation, `+faststart` check, poster & contact-sheet generation.
  - `scripts/build_catalog.py` — builds `docs/data/skills.json` directly from `README.md` + `skills/*/SKILL.md` + staged media.
  - Upgraded `validate_skills.py` & `.github/workflows/validate.yml` CI enforcing bundle structure, frontmatter, LF endings (root + skills), no leaked local paths, no stale internal references, `README.md ↔ SKILL.md ↔ cheatsheet.md ↔ skills.json` score sync, and valid relative Markdown links.
  - Local offline installers (`install.ps1` and `install.sh`), deterministic 48 kHz audio generator (`assets/gen_audio.py`), issue/PR templates, and Open Graph social preview banner (`docs/media/og-banner.png`).

### Fixed
- Synchronized benchmark scores across all 18 `SKILL.md` and `references/cheatsheet.md` files to match `README.md` as the single source of truth.
- Cleaned internal sprint references and stale repository paths from skill docs and cheatsheets.
- Added macOS/Linux Bash quick-start blocks alongside PowerShell in every `SKILL.md`.
- Updated `CONTRIBUTING.md` to accurately document `skills/<skill-name>/`, `.sh` scripts, `gen_audio.py`, catalog regeneration, and validation checks.
