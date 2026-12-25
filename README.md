# OpenVideoEngine

![OpenVideoEngine Showcase Banner](docs/media/og-banner.png)

**18 benchmarked, drop-in Agent Skills for programmatic video & animation** — from a **2.73-second single-binary Rust GPU compute engine** (`vello-dsl`) and **zero-disk GLSL + Flexbox + Skia hybrids** to **Godot 4.8**, **Blender 5.3**, **Typst**, **ThorVG Lottie**, **Taichi CUDA**, **ManimGX**, and **PixiJS WebGPU**.

[![Live Showcase](https://img.shields.io/badge/live%20demo-watch%20all%2018%20clips-38bdf8?style=flat-square&logo=githubpages)](https://rutvij2811.github.io/OpenVideoEngine/)
[![Release](https://img.shields.io/badge/release-v1.0.0-a78bfa?style=flat-square)](https://github.com/rutvij2811/OpenVideoEngine/releases)
[![Skills](https://img.shields.io/badge/skills-18-38bdf8?style=flat-square)](#complete-skill-catalog)
[![License: MIT](https://img.shields.io/badge/license-MIT-34d399?style=flat-square)](LICENSE)
[![Format](https://img.shields.io/badge/benchmark-1080x1920%2030fps%20H.264-a78bfa?style=flat-square)](#benchmark-methodology)
[![Cross-Platform](https://img.shields.io/badge/scripts-.ps1%20%2B%20.sh-64748b?style=flat-square)](#quick-start)

> **[Watch & compare all 18 full-res sample clips live →](https://rutvij2811.github.io/OpenVideoEngine/)** · Includes synced 2–3 engine comparison player, interactive install command builder, and benchmark charts.

---

## Install with `npx skills add`

OpenVideoEngine follows the standard [`skills/`](skills/) discovery format, so AI coding agents (Antigravity, Claude Code, Cursor, GitHub Copilot, Codex, etc.) can install any single skill or the entire catalog in one command:

```bash
# Interactive picker — choose from all 18 skills
npx skills add rutvij2811/OpenVideoEngine

# Install one specific skill
npx skills add rutvij2811/OpenVideoEngine --skill vello-dsl-video

# Install a skill directly by GitHub folder URL
npx skills add https://github.com/rutvij2811/OpenVideoEngine/tree/main/skills/shader-takumi-hybrid

# Install all 18 skills at once
npx skills add rutvij2811/OpenVideoEngine --all

# Pin to a specific release tag
npx skills add rutvij2811/OpenVideoEngine@v1.0.0 --skill typst-diagram-video
```

### Offline / Local Clone Installer

**Windows (PowerShell):**
```powershell
git clone https://github.com/rutvij2811/OpenVideoEngine.git
cd OpenVideoEngine
.\install.ps1 -Skill vello-dsl-video            # installs to ~\.agents\skills
.\install.ps1 -All -Target ".\.agents\skills"   # or into a specific project
```

**macOS / Linux (Bash):**
```bash
git clone https://github.com/rutvij2811/OpenVideoEngine.git
cd OpenVideoEngine
./install.sh --skill vello-dsl-video
./install.sh --all --target ~/.agents/skills
```

---

## Which Skill Should I Pick?

| Need | Recommended Skill | Why |
| :--- | :--- | :--- |
| **Fastest Reels/Shorts (JSON → MP4)** | [`vello-dsl-video`](skills/vello-dsl-video/SKILL.md) | **2.73s** (`109.9 fps`), single ~9 MB binary, Taffy Flexbox, built-in `--lint` |
| **Cinematic GLSL Shaders + Flexbox UI** | [`shader-takumi-hybrid`](skills/shader-takumi-hybrid/SKILL.md) | **5.0/5 Visual Polish**, `11.62s`, zero browser, zero temp files |
| **Balanced 3D PBR + 2D HUD** | [`godot-movie-renderer`](skills/godot-movie-renderer/SKILL.md) | **26.11s**, portable MIT Godot 4.8 Forward+ Vulkan, `2.39 MB` MP4 |
| **Docs, Code, Math & Razor-Sharp Type** | [`typst-diagram-video`](skills/typst-diagram-video/SKILL.md) | **5.0/5 Text & Portability**, single 21 MB Rust binary (`typst`) |
| **Python Math & Science Explainers** | [`manimgx-animator`](skills/manimgx-animator/SKILL.md) | **5.1× faster** than Manim CE (`27.62s`), built-in AI layout linter |
| **Lottie Stickers & Vector Rigs** | [`vector-rig-composer`](skills/vector-rig-composer/SKILL.md) | Browserless C++ ThorVG, native Lottie + DropShadow + MotionBlur |
| **GPU Particle / Physics Simulations** | [`taichi-physics-reel`](skills/taichi-physics-reel/SKILL.md) | 12,000 live CUDA particles + trails in **7.31s** (pure Python) |
| **Studio Softbox 3D Product Reveals** | [`blender-bpy-studio`](skills/blender-bpy-studio/SKILL.md) | Headless Blender 5.3 EEVEE + AgX Area Lights + beveled PBR |
| **HTML/CSS/GSAP Maximum Authoring DX** | [`hyperframes-video`](skills/hyperframes-video/SKILL.md) | Plain HTML/CSS/SVG + GSAP + built-in lint, beats, and audio CLI |

---

## Complete Skill Catalog

Every skill was benchmarked identically on **1080×1920 (9:16 Reels/Shorts) · 30 fps · 10.0s (300 frames) · H.264 `yuv420p` · 48 kHz AAC stereo** on the same 4-beat canary specification:

| Rank | Skill | Engine / Stack | 10s Render | MP4 Size | Score | Upstream License |
| :---: | :--- | :--- | :---: | :---: | :---: | :--- |
| **1** | [`vello-dsl-video`](skills/vello-dsl-video/SKILL.md) | Rust + Vello + Taffy Flexbox + JSON DSL | **2.73s** | 2.00 MB | **4.93**/5 | `MIT / Apache-2.0` |
| **2** | [`shader-takumi-hybrid`](skills/shader-takumi-hybrid/SKILL.md) | ModernGL GLSL + Takumi Flexbox + Skia | 11.62s | 4.11 MB | **4.76**/5 | `MIT` |
| **3** | [`vello-vector-engine`](skills/vello-vector-engine/SKILL.md) | Rust + `wgpu 30` + Vello compute vector | **2.71s** | 1.95 MB | **4.73**/5 | `Apache-2.0 / MIT` |
| **4** | [`godot-movie-renderer`](skills/godot-movie-renderer/SKILL.md) | Godot 4.8 Forward+ Vulkan 3D + 2D HUD | 26.11s | 2.39 MB | **4.69**/5 | `MIT` |
| **5** | [`pixijs-motion`](skills/pixijs-motion/SKILL.md) | PixiJS v8 headless WebGPU 2D + GSAP | 35.65s | 1.60 MB | **4.65**/5 | `MIT` |
| **6** | [`typst-diagram-video`](skills/typst-diagram-video/SKILL.md) | Typst 0.15.1 single-process batch | 23.32s | 1.04 MB | **4.61**/5 | `Apache-2.0` |
| **7** | [`manimgx-animator`](skills/manimgx-animator/SKILL.md) | ManimGX (Python + Rust/`wgpu` GPU) | 27.62s | 1.15 MB | **4.61**/5 | `MIT / Apache-2.0` |
| **8** | [`vector-rig-composer`](skills/vector-rig-composer/SKILL.md) | ThorVG C++ Vector + native Lottie | 32.90s | 1.26 MB | **4.58**/5 | `MIT` |
| **9** | [`web3d-motion-studio`](skills/web3d-motion-studio/SKILL.md) | Babylon.js 9 3D PBR + 2D HUD | 36.63s | 4.21 MB | **4.56**/5 | `Apache-2.0` |
| **10** | [`skia-webcodecs-video`](skills/skia-webcodecs-video/SKILL.md) | `@napi-rs/canvas` Skia + Mediabunny | 26.17s | 1.23 MB | **4.49**/5 | `MIT / MPL-2.0` |
| **11** | [`taichi-physics-reel`](skills/taichi-physics-reel/SKILL.md) | Python + Taichi CUDA GPU Physics | 28.96s | 6.86 MB | **4.49**/5 | `Apache-2.0` |
| **12** | [`blender-bpy-studio`](skills/blender-bpy-studio/SKILL.md) | Blender 5.3 headless `bpy` EEVEE + AgX | 81.23s | 1.89 MB | **4.38**/5 | `GPL-2.0+` |
| **13** | [`motion-canvas-explainer`](skills/motion-canvas-explainer/SKILL.md) | Motion Canvas TS + custom Stage bridge | 29.89s | 0.97 MB | **4.36**/5 | `MIT` |
| **14** | [`hyperframes-video`](skills/hyperframes-video/SKILL.md) | HyperFrames HTML/CSS/SVG + GSAP | 105.47s | 2.46 MB | **4.30**/5 | `Apache-2.0` |
| **15** | [`moderngl-shader-fx`](skills/moderngl-shader-fx/SKILL.md) | ModernGL OpenGL 3.3 GLSL Shaders | 30.48s | 3.60 MB | **4.29**/5 | `MIT` |
| **16** | [`revideo-studio`](skills/revideo-studio/SKILL.md) | Revideo (MIT Motion Canvas fork) | 62.51s | **0.73 MB** | **4.25**/5 | `MIT` |
| **17** | [`takumi-kinetic-type`](skills/takumi-kinetic-type/SKILL.md) | Takumi Rust Flexbox/Grid HTML layout | 42.01s | 1.17 MB | **4.22**/5 | `MIT` |
| **18** | [`manim-ce-explainer`](skills/manim-ce-explainer/SKILL.md) | Manim Community Edition (PyCairo) | 139.84s | 1.36 MB | **3.91**/5 | `MIT` |

---

## Quick Start

Inside any installed skill folder (for example `skills/vello-dsl-video`):

**Windows (PowerShell):**
```powershell
# Optional: relocate caches, Rust targets, and portable binaries off your OS drive
$env:VE_TOOLS_ROOT = "D:\video-tools"

.\scripts\setup.ps1     # isolated install (no global package pollution)
.\scripts\render.ps1    # renders out/<skill-name>.mp4 with 48 kHz beat audio
python .\scripts\verify.py .\out\vello-dsl-video.mp4 .\out\contact-sheet.png
```

**macOS / Linux (Bash):**
```bash
export VE_TOOLS_ROOT="$HOME/video-tools"   # optional

./scripts/setup.sh
./scripts/render.sh
python3 ./scripts/verify.py ./out/vello-dsl-video.mp4 ./out/contact-sheet.png
```

### Bonus: `vello-dsl-video` Safe-Zone Linter
```powershell
.\scripts\render.ps1 -LintOnly
```
Validates 9:16 Reels safe zones (`x: 72..1008`, `y: 96..1740`) and text measurements before rendering.

---

## Benchmark Methodology

Every engine implemented the exact same deterministic 4-beat vertical clip:
- **Beat 1 (`0.0–2.0s`)**: Kinetic title reveal + animated rings/glow + badge
- **Beat 2 (`2.0–4.5s`)**: Articulated waving robot mascot + blinking eyes + caption pill
- **Beat 3 (`4.5–7.5s`)**: 3-node streaming pipeline + ease-out counter (`0 → 1,280`) + 3 staggered rising bars
- **Beat 4 (`7.5–10.0s`)**: Layered glass end card + specular sweep + clean fade-out

**Output spec**: `1080×1920`, `30 fps` CFR, `10.00s`, H.264 `yuv420p`, `+faststart`, `48 kHz` AAC stereo.

**Scoring weights**: Visual Polish (`20%`), Motion Smoothness (`15%`), Text Crispness (`15%`), AI Authoring Speed (`15%`), Render Speed (`15%`), Determinism (`10%`), Richness & Extensibility (`5%`), Skill Portability (`5%`).

*Reference hardware used for benchmark timings: Windows 11, Intel i7-13620H, 16 GB RAM, NVIDIA GeForce RTX 4060 Laptop GPU, FFmpeg 8.0, Node 24, Rust 1.100.*

---

## Repository Structure

```text
OpenVideoEngine/
├── README.md
├── CHANGELOG.md
├── LICENSE                       # MIT (with upstream license notice)
├── CONTRIBUTING.md
├── package.json
├── install.ps1 / install.sh      # Local offline installers
├── validate_skills.py            # Structure, sync, catalog, LF & path linter
├── .github/
│   ├── workflows/validate.yml    # Automated CI validation on push/PR
│   ├── ISSUE_TEMPLATE/           # Bug report & new skill submission forms
│   └── PULL_REQUEST_TEMPLATE.md
├── scripts/
│   ├── stage_media.py            # ffprobe + faststart + poster/sheet staging
│   ├── build_catalog.py          # Generates docs/data/skills.json
│   └── make_og_banner.py         # Builds 1280×640 social preview banner
├── docs/                         # GitHub Pages showcase (zero-build static site)
│   ├── index.html · styles.css · app.js
│   ├── data/skills.json          # Auto-generated catalog feed
│   └── media/                    # Full-res MP4s, posters, sheets & OG banner
├── assets/gen_audio.py           # Deterministic 48 kHz stereo beat generator
└── skills/                       # Standard npx skills discovery directory
    └── <skill-name>/
        ├── SKILL.md              # YAML frontmatter + agent prompt contract
        ├── scripts/              # setup.(ps1|sh), render.(ps1|sh), verify.py, gen_audio.py
        ├── templates/            # Starter 9:16 (and 16:9 opt-in) configs
        ├── examples/             # Working canary benchmark source
        └── references/
            └── cheatsheet.md     # API gotchas, pinned versions, and tuning notes
```

## Contributing & Validation

Regenerate the showcase catalog (if metadata or media changed) and run the full validator before opening a PR:

```bash
python scripts/build_catalog.py
python validate_skills.py
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for the skill bundle contract and portability rules.

---

## License

All skill definitions, wrapper scripts, templates, and documentation in **OpenVideoEngine** are licensed under the **[MIT License](LICENSE)**. Individual skills install third-party open-source engines under their own upstream licenses (listed in the catalog table above — notably `GPL-2.0+` for `blender-bpy-studio`).
