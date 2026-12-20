# `takumi-kinetic-type` — Technical Cheatsheet

- **Upstream Engine**: `takumi-raster` (Takumi (Rust Layout Engine))
- **License**: `MIT`
- **Pinned Libraries**: `@takumi-rs/core@2.23.2`
- **Prerequisites**: Node.js 20+, FFmpeg
- **Benchmark (1080×1920, 30 fps, 10.0s)**: **`42.01s`** (`7.1 fps`) · **`1.17 MB`** · Score **`4.17/5`**

## Standard Easing Presets
- `easeOutCubic(x) = 1 - (1 - x)^3` (smooth entrances / settles)
- `easeInOutCubic(x)` (connector draws / camera glides)
- `easeOutBack(x, s=1.4)` (snappy card / mascot overshoot)

## 9:16 Reels / Shorts Safe Zone
- Canvas: `1080 × 1920` @ `30 fps`
- Keep key titles, logos, and CTA badges inside: `x ∈ [72, 1008]`, `y ∈ [96, 1740]`

## Verification
```powershell
python scripts/verify.py out/takumi-kinetic-type.mp4 out/contact-sheet.png
```

## Engine Notes & Gotchas

# `takumi-raster` — Sprint 01 Benchmark

Browserless Rust-native HTML/CSS/SVG layout & rasterization engine (`@takumi-rs/core@2.23.2`) piping raw RGBA buffers directly into FFmpeg with `outputs/canary_beats.wav` muxed at 48 kHz AAC stereo.

## Run
```powershell
. .\scripts\env.ps1
cd engines/takumi-raster
npm install
node render.mjs
cd ../..
python scripts/verify_render.py takumi-raster
python scripts/sync_tracker.py --validate --probe
```

## Findings
- **Install**: 3 npm packages in ~4s, prebuilt native Windows binary, zero Chromium.
- **Performance**: `42.01s` total (`40.33s` Takumi render, `~1.7s` FFmpeg encode/mux, `7.1 fps` avg) at 1080×1920, producing a `1.17 MB` H.264 MP4.
- **Visual strengths**: Crisp Flexbox/Grid UI cards, gradients, borders, custom TTF fonts (`Inter`, `Cascadia Mono`), and inline SVG character rigs.
- **Quirks observed**: Inline SVG `<text text-anchor="middle">` showed a slight left offset; heavy `box-shadow` blur in Beat 4 noticeably increased per-frame render time.
- **Hybrid potential**: Huge candidate as the **UI / caption / kinetic typography overlay layer** composited over a GPU shader engine (`moderngl-shader` in S15!).
