# `manimgx-animator` — Technical Cheatsheet

- **Upstream Engine**: `manimgx` (ManimGX (Rust + wgpu))
- **License**: `MIT / Apache-2.0`
- **Pinned Libraries**: `manimgx==0.1.1`, `manimgx-fonts==2026.9.26.post1`, `skia-pathops==0.9.2`
- **Prerequisites**: Python 3.14+ (or `uv`), FFmpeg
- **Benchmark (1080×1920, 30 fps, 10.0s)**: **`27.62s`** (`10.9 fps`) · **`1.15 MB`** · Score **`4.61/5`**

## Standard Easing Presets
- `easeOutCubic(x) = 1 - (1 - x)^3` (smooth entrances / settles)
- `easeInOutCubic(x)` (connector draws / camera glides)
- `easeOutBack(x, s=1.4)` (snappy card / mascot overshoot)

## 9:16 Reels / Shorts Safe Zone
- Canvas: `1080 × 1920` @ `30 fps`
- Keep key titles, logos, and CTA badges inside: `x ∈ [72, 1008]`, `y ∈ [96, 1740]`

## Verification
```powershell
python scripts/verify.py out/manimgx-animator.mp4 out/contact-sheet.png
```

## Engine Notes & Gotchas

### `manimgx-animator` — Engine Notes

Next-generation **ManimGX (`manimgx==0.1.1`)** — drop-in Manim Python API running on a **Rust + `wgpu` GPU core** with prebuilt Windows x64 `abi3` wheels (Python 3.14, `uv` cache on `<VE_TOOLS_ROOT>\`).

## Run
```powershell
. .\scripts\env.ps1
# Run ./scripts/setup.ps1 (Windows) or ./scripts/setup.sh (macOS/Linux)
# Dependencies are installed automatically by setup.ps1 / setup.sh
./scripts/render.ps1  # or ./scripts/render.sh
python scripts/verify.py out/manimgx-animator.mp4 out/contact-sheet.png
python scripts/sync_tracker.py --validate --probe
```

## Head-to-Head vs S7 (`manim-ce`)
| Metric | S7 `manim-ce` (PyCairo CPU) | S8 `manimgx` (Rust + wgpu GPU) | Delta |
| :--- | :---: | :---: | :---: |
| Install | `1m05s` (Py 3.12, 33 wheels) | **`19s`** (Py 3.14, prebuilt wheel) | **3.4× faster** |
| Render | `139.84s` (`2.1 fps`) | **`27.62s`** (`10.9 fps`) | **5.1× faster** |
| File size | `1.36 MB` | **`1.15 MB`** | -15% smaller |
| Built-in linter | None | **Storyboard PNGs + layout problem report** | Huge agent UX win |
| Provisional score | `3.91 / 5` | **`4.61 / 5` (#1 Tier 1!)** | +0.70 |
