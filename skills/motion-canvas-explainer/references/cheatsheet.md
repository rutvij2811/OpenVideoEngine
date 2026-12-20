# `motion-canvas-explainer` — Technical Cheatsheet

- **Upstream Engine**: `motion-canvas` (Motion Canvas)
- **License**: `MIT`
- **Pinned Libraries**: `@motion-canvas/core@3.17.2`, `@motion-canvas/2d@3.17.2`, `@motion-canvas/vite-plugin@3.17.2`, `vite@5.4.19`, `playwright-core@1.66.1`
- **Prerequisites**: Node.js 20+, Google Chrome (system), FFmpeg
- **Benchmark (1080×1920, 30 fps, 10.0s)**: **`29.89s`** (`10.0 fps`) · **`0.97 MB`** · Score **`4.39/5`**

## Standard Easing Presets
- `easeOutCubic(x) = 1 - (1 - x)^3` (smooth entrances / settles)
- `easeInOutCubic(x)` (connector draws / camera glides)
- `easeOutBack(x, s=1.4)` (snappy card / mascot overshoot)

## 9:16 Reels / Shorts Safe Zone
- Canvas: `1080 × 1920` @ `30 fps`
- Keep key titles, logos, and CTA badges inside: `x ∈ [72, 1008]`, `y ∈ [96, 1740]`

## Verification
```powershell
python scripts/verify.py out/motion-canvas-explainer.mp4 out/contact-sheet.png
```

## Engine Notes & Gotchas

# `motion-canvas` — Sprint 05 Benchmark

TypeScript **generator-timeline (`yield*`) & reactive-signal** 2D animation engine (`@motion-canvas/2d@3.17.2`, MIT) rendered deterministically via a custom headless `Stage` + `PlaybackManager` + `PlaybackStatus` bridge on **system Chrome** (`playwright-core`) → lossless PNG loopback → FFmpeg with `outputs/canary_beats.wav` muxed at 48 kHz AAC stereo.

## Run
```powershell
. .\scripts\env.ps1
cd engines/motion-canvas
npm install
npm run dev      # interactive live studio editor
node render.mjs  # headless 10s canary render -> outputs/motion-canvas.mp4
cd ../..
python scripts/verify_render.py motion-canvas
python scripts/sync_tracker.py --validate --probe
```

## Findings
- **Install**: 71 npm packages in **31s** (`F:\` npm cache, `vite@5.4.19` pinned); reused system Google Chrome (zero downloads onto `C:\`).
- **Performance**: **`29.89s` total** (`setup 3.36s`, `capture 24.71s`, **`10.0 fps` avg**) — **3.5× faster than HyperFrames**, producing the **smallest MP4 yet (`0.97 MB`)**!
- **Optimization lesson**: Initial uncompressed `8.3 MB/frame` raw RGBA HTTP POST took `64s` for 60 frames; switching to lossless `canvas.toBlob('image/png')` dropped 60 frames to **`7.55s`** (**8.5× speedup!**).
- **Headless gap**: Stock Motion Canvas lacks a built-in headless CLI (`PlaybackStatus` + `NoopTimeEvents` bridge required) — directly motivating our **Sprint 6 (`revideo`)** comparison next!
