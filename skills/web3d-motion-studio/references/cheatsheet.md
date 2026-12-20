# `web3d-motion-studio` — Technical Cheatsheet

- **Upstream Engine**: `babylonjs-webgpu` (Babylon.js 9 (3D PBR + HUD))
- **License**: `Apache-2.0`
- **Pinned Libraries**: `babylonjs@9.40.0`, `playwright-core@1.66.1`
- **Prerequisites**: Node.js 20+, Google Chrome (system), FFmpeg
- **Benchmark (1080×1920, 30 fps, 10.0s)**: **`36.63s`** (`8.2 fps`) · **`4.21 MB`** · Score **`4.54/5`**

## Standard Easing Presets
- `easeOutCubic(x) = 1 - (1 - x)^3` (smooth entrances / settles)
- `easeInOutCubic(x)` (connector draws / camera glides)
- `easeOutBack(x, s=1.4)` (snappy card / mascot overshoot)

## 9:16 Reels / Shorts Safe Zone
- Canvas: `1080 × 1920` @ `30 fps`
- Keep key titles, logos, and CTA badges inside: `x ∈ [72, 1008]`, `y ∈ [96, 1740]`

## Verification
```powershell
python scripts/verify.py out/web3d-motion-studio.mp4 out/contact-sheet.png
```

## Engine Notes & Gotchas

# `babylonjs-webgpu` — Sprint 10 Benchmark

Zero-bundler **Babylon.js 9 (`babylonjs@9.40.0`, Apache-2.0)** true **3D PBR + real shadow maps + `GlowLayer`** engine composited cleanly with a crisp 2D Canvas HUD overlay, rendered deterministically via system Chrome (`playwright-core`) → PNG loopback → FFmpeg with `outputs/canary_beats.wav` muxed at 48 kHz AAC stereo.

## Run
```powershell
. .\scripts\env.ps1
cd engines/babylonjs-webgpu
npm install
node render.mjs
cd ../..
python scripts/verify_render.py babylonjs-webgpu
python scripts/sync_tracker.py --validate --probe
```

## Findings
- **Install**: Just **2 npm packages in 4s** (`F:\` npm cache), zero bundler, zero Chromium download.
- **WebGPU vs WebGL2 discovery**: `WebGPUEngine` initialized cleanly in headless Chrome, **but** its swapchain returned transparent/blank on synchronous `ctx.drawImage(glCanvas, 0, 0)`. Switching to **WebGL2 `preserveDrawingBuffer: true`** delivered flawless synchronous compositing at **`36.63s` (`8.2 fps`)**.
- **Visual winner**: True metallic torus knot, orbiting cubes, articulated **3D robot waving with real cast floor shadow**, 3D isometric blocks/laser pipes/rising bars, and floating rim-lit obsidian glass slab (**`4.9/5` Visual**, **`5.0/5` Richness**, **`4.56/5` avg**!).
- **9:16 vertical tip**: Narrow vertical viewports need wider camera radius (`15.8–20.5`) than 16:9 defaults so full 3D rigs breathe inside safe zones.
