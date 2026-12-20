# `skia-webcodecs-video` — Technical Cheatsheet

- **Upstream Engine**: `napi-skia-webcodecs` (Browserless Skia + WebCodecs + Mediabunny)
- **License**: `MIT / MPL-2.0`
- **Pinned Libraries**: `@napi-rs/canvas@1.2.1`, `mediabunny@1.66.8`, `@mediabunny/server@1.66.8`
- **Prerequisites**: Node.js 20+ (zero browser, zero FFmpeg CLI required for encode)
- **Benchmark (1080×1920, 30 fps, 10.0s)**: **`26.17s`** (`11.5 fps`) · **`1.23 MB`** · Score **`4.46/5`**

## Standard Easing Presets
- `easeOutCubic(x) = 1 - (1 - x)^3` (smooth entrances / settles)
- `easeInOutCubic(x)` (connector draws / camera glides)
- `easeOutBack(x, s=1.4)` (snappy card / mascot overshoot)

## 9:16 Reels / Shorts Safe Zone
- Canvas: `1080 × 1920` @ `30 fps`
- Keep key titles, logos, and CTA badges inside: `x ∈ [72, 1008]`, `y ∈ [96, 1740]`

## Verification
```powershell
python scripts/verify.py out/skia-webcodecs-video.mp4 out/contact-sheet.png
```

## Engine Notes & Gotchas

# `napi-skia-webcodecs` — Sprint 02 Benchmark

100% browserless, zero-FFmpeg-CLI Node.js video engine combining **Skia (`@napi-rs/canvas@1.2.1`)** for frame drawing with **Mediabunny (`mediabunny@1.66.8` + `@mediabunny/server@1.66.8`)** for direct H.264 + AAC 48 kHz MP4 encoding and muxing.

## Run
```powershell
. .\scripts\env.ps1
cd engines/napi-skia-webcodecs
npm install
node render.mjs
cd ../..
python scripts/verify_render.py napi-skia-webcodecs
python scripts/sync_tracker.py --validate --probe
```

## Findings
- **Install**: 26 packages in **8s**, prebuilt Windows x64 binaries, zero Chromium.
- **Performance**: `26.17s` total (`11.5 fps` avg) — **Skia drawing took only `0.84s` (357 fps!)** while Mediabunny software AVC encoding took `24.50s`.
- **NVENC note**: Auto-detected `h264_nvenc` required NVENC API 13.1 (driver `610.00+`), while the current system driver exposes API 13.0 — so `render.mjs` explicitly passes `hardwareContext: null` + `hardwareAcceleration: "prefer-software"`.
- **Visual strengths**: Razor-sharp dead-center text metrics, silky smooth shadows, clipped diagonal shimmer sweep, crisp gradients, and native audio muxing directly from `outputs/canary_beats.wav`.
- **Tradeoff vs S1 (`takumi-raster`)**: Skia is **~48× faster at drawing** and has cleaner text alignment, while Takumi gives you Flexbox/Grid auto-layout out of the box. Pairing both (or using Skia as our custom engine core) is super promising.
