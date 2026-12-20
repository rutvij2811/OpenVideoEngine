# `vector-rig-composer` — Technical Cheatsheet

- **Upstream Engine**: `thorvg-rive-rig` (ThorVG (C++ Vector + Lottie Runtime))
- **License**: `MIT`
- **Pinned Libraries**: `thorvg-python==1.1.4`, `pillow==13.0.0`, `numpy==2.5.5`
- **Prerequisites**: Python 3.14+ (or `uv`), FFmpeg
- **Benchmark (1080×1920, 30 fps, 10.0s)**: **`32.90s`** (`9.1 fps`) · **`1.26 MB`** · Score **`4.53/5`**

## Standard Easing Presets
- `easeOutCubic(x) = 1 - (1 - x)^3` (smooth entrances / settles)
- `easeInOutCubic(x)` (connector draws / camera glides)
- `easeOutBack(x, s=1.4)` (snappy card / mascot overshoot)

## 9:16 Reels / Shorts Safe Zone
- Canvas: `1080 × 1920` @ `30 fps`
- Keep key titles, logos, and CTA badges inside: `x ∈ [72, 1008]`, `y ∈ [96, 1740]`

## Verification
```powershell
python scripts/verify.py out/vector-rig-composer.mp4 out/contact-sheet.png
```

## Engine Notes & Gotchas

# `thorvg-rive-rig` — Sprint 12 Benchmark

100% browserless **native C++ ThorVG (`thorvg-python==1.1.4`, MIT)** running **8 threads** with a programmatically generated **Lottie 5.7 JSON orbit rig (`orbit_rig.json`)**, native `LinearGradient` typography, `Shape.set_trimpath` stroke draw-on, and `Scene.add_effect_drop_shadow`, piped raw `ABGR8888` (little-endian RGBA) straight to FFmpeg.

## Run
```powershell
. .\scripts\env.ps1
uv venv --python 3.14 engines/thorvg-rive-rig/.venv
uv pip install --python engines/thorvg-rive-rig/.venv/Scripts/python.exe thorvg-python pillow numpy
engines/thorvg-rive-rig/.venv/Scripts/python.exe engines/thorvg-rive-rig/render.py
python scripts/verify_render.py thorvg-rive-rig
python scripts/sync_tracker.py --validate --probe
```

## Findings
- **Install**: Just **3 wheels in `4.23s`** on Python 3.14 (`F:\` cache) — zero browser, zero Rust compile.
- **Performance**: **`32.90s` total** (`31.69s` 8-thread C++ render, **`9.1 fps` avg**), crisp **`1.26 MB`** MP4.
- **API quirks discovered**: `font_load` registers TTFs by **filename stem** (`Inter-Bold-slnt=0`, `CascadiaMono`) rather than CSS family name; `get_total_frame()` returns `(Result, float)`; reusing a `LottieAnimation` picture across scenes requires `ref()`.
- **Standout surprise**: Native `GaussianBlur`, `DropShadow`, `MotionBlur`, `TrimPath`, `MaskMethod`, gradient text, AND Lottie JSON playback in one tiny MIT Python package (**`4.58/5` — #4 overall!**).
