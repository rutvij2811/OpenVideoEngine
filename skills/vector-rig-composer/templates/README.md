# Starter Template Guide — `vector-rig-composer`

- **Default format**: **1080×1920 (9:16 Reels/Shorts)**, **30 fps**, **H.264 `yuv420p`**, `+faststart`, **48 kHz AAC stereo**.
- **9:16 safe zones**: Top `>= 96 px` · Bottom `>= 180 px` · Left/Right `>= 72 px`.
- **16:9 landscape opt-in**: Swap `WIDTH=1920, HEIGHT=1080` (and rebalance margins to `>= 80 px`).
- **How to start**: Edit `examples/render.py` (and `examples/canary.py` if present) for deterministic Python-driven motion graphics.
