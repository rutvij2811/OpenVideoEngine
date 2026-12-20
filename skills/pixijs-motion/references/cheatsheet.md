# `pixijs-motion` — Technical Cheatsheet

- **Upstream Engine**: `pixijs-webgpu` (PixiJS v8 (WebGPU 2D))
- **License**: `MIT`
- **Pinned Libraries**: `pixi.js@8.24.0`, `gsap@3.15.1`, `playwright-core@1.66.1`
- **Prerequisites**: Node.js 20+, Google Chrome (system), FFmpeg
- **Benchmark (1080×1920, 30 fps, 10.0s)**: **`35.65s`** (`8.4 fps`) · **`1.60 MB`** · Score **`4.64/5`**

## Standard Easing Presets
- `easeOutCubic(x) = 1 - (1 - x)^3` (smooth entrances / settles)
- `easeInOutCubic(x)` (connector draws / camera glides)
- `easeOutBack(x, s=1.4)` (snappy card / mascot overshoot)

## 9:16 Reels / Shorts Safe Zone
- Canvas: `1080 × 1920` @ `30 fps`
- Keep key titles, logos, and CTA badges inside: `x ∈ [72, 1008]`, `y ∈ [96, 1740]`

## Verification
```powershell
python scripts/verify.py out/pixijs-motion.mp4 out/contact-sheet.png
```

## Engine Notes & Gotchas

# `pixijs-webgpu` — Sprint 09 Benchmark

Zero-bundler **PixiJS v8 (`pixi.js@8.24.0`, MIT)** running on **true headless WebGPU** in system Chrome (`playwright-core`), exporting lossless PNG blobs over loopback → FFmpeg with `outputs/canary_beats.wav` muxed at 48 kHz AAC stereo.

## Run
```powershell
. .\scripts\env.ps1
cd engines/pixijs-webgpu
npm install
node render.mjs
cd ../..
python scripts/verify_render.py pixijs-webgpu
python scripts/sync_tracker.py --validate --probe
```

## Findings
- **Active GPU Backend**: **`webgpu`** verified natively on first try (`--enable-unsafe-webgpu --ignore-gpu-blocklist`)!
- **Install**: 14 npm packages in **15s** (`F:\` npm cache), zero bundler, zero Chromium download.
- **Performance**: **`35.65s` total** (`setup 2.17s`, `capture 31.81s`, **`8.4 fps` avg**) with **80 GPU particles + 4 real `BlurFilter` glow passes**, producing a crisp **`1.60 MB`** MP4.
- **Score**: **`4.65 / 5` — NEW #1 OVERALL**, combining near-ModernGL glow (`4.8/5`), HarfBuzz text crispness (`4.9/5`), massive extensibility (`4.9/5`), and zero-bundler simplicity!
