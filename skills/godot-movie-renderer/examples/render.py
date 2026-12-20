import os
#!/usr/bin/env python3
"""Sprint 16 runner: Godot 4.8 Movie Maker (Forward+ Vulkan 3D PBR + SubViewport 1080x1920).

Launches portable Godot 4.8 from <VE_TOOLS_ROOT>\\bin\\godot\\ with a compact preview
window while capturing true native 1080x1920 RGBA frames from an offscreen SubViewport
(immune to OS window-height clamping), then encodes H.264 yuv420p + muxes canary_beats.wav.
"""

import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
GODOT = Path(os.environ.get("GODOT_BIN", "godot"))
FRAMES_DIR = HERE / "frames_tmp"
AUDIO_PATH = Path(os.environ.get("VE_AUDIO_WAV", str(HERE.parent / "out" / "audio.wav")))
OUT_MP4 = Path(os.environ.get("VE_OUT_MP4", str(HERE.parent / "out" / "godot-movie-maker.mp4")))


def main() -> int:
    if not GODOT.exists():
        print(f"ERROR: Godot binary not found at {GODOT}", file=sys.stderr)
        return 1

    if FRAMES_DIR.exists():
        shutil.rmtree(FRAMES_DIR)
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    cmd = [
        str(GODOT),
        "--path", str(HERE),
        "--resolution", "540x960",
        "--position", "40,40",
        "--rendering-driver", "vulkan",
        "--fixed-fps", "30",
        "--quiet",
    ]
    print("Launching Godot 4.8 Forward+ Vulkan...")
    rc = subprocess.call(cmd)
    godot_s = time.perf_counter() - t0
    if rc != 0:
        print(f"ERROR: Godot exited {rc}", file=sys.stderr)
        return rc

    count = len(list(FRAMES_DIR.glob("f-*.png")))
    print(f"Godot captured {count} PNG frames in {godot_s:.2f}s")
    if count != 300:
        print(f"ERROR: expected 300 frames, got {count}", file=sys.stderr)
        return 1

    e0 = time.perf_counter()
    ff_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-framerate", "30",
        "-i", str(FRAMES_DIR / "f-%04d.png"),
        "-i", str(AUDIO_PATH),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart",
        str(OUT_MP4),
    ]
    rc = subprocess.call(ff_cmd)
    enc_s = time.perf_counter() - e0
    if rc != 0:
        return rc

    shutil.rmtree(FRAMES_DIR, ignore_errors=True)
    total_s = time.perf_counter() - t0
    print(f"DONE: {OUT_MP4}")
    print(f"TIME: total={total_s:.2f}s | godot_render={godot_s:.2f}s | ffmpeg_encode={enc_s:.2f}s | avg_fps={300 / total_s:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
