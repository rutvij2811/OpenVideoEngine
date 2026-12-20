import os
#!/usr/bin/env python3
"""Render Manim CE canary scene (1080x1920 @ 30fps, 10s) and mux outputs/canary_beats.wav."""

from __future__ import annotations

import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
MANIM_EXE = HERE / ".venv" / "Scripts" / "manim.exe"
AUDIO_PATH = Path(os.environ.get("VE_AUDIO_WAV", str(HERE.parent / "out" / "audio.wav")))
OUT_MP4 = Path(os.environ.get("VE_OUT_MP4", str(HERE.parent / "out" / "manim-ce.mp4")))
MEDIA_DIR = HERE / "media"


def main() -> int:
    t0 = time.perf_counter()
    if MEDIA_DIR.exists():
        shutil.rmtree(MEDIA_DIR)

    cmd = [
        str(MANIM_EXE),
        "render",
        "-r", "1080,1920",
        "--fps", "30",
        "--format", "mp4",
        "--media_dir", str(MEDIA_DIR),
        str(HERE / "canary.py"),
        "CanaryScene",
    ]
    res = subprocess.run(cmd, cwd=str(HERE), check=False)
    if res.returncode != 0:
        return res.returncode

    render_s = time.perf_counter() - t0
    candidates = list(MEDIA_DIR.rglob("CanaryScene.mp4"))
    if not candidates:
        print("ERROR: Could not locate rendered CanaryScene.mp4", file=sys.stderr)
        return 1
    raw_mp4 = candidates[0]

    # Re-encode cleanly to H.264 yuv420p + 48 kHz AAC beat-sync audio
    mux_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-i", str(raw_mp4),
        "-i", str(AUDIO_PATH),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart",
        str(OUT_MP4),
    ]
    mux_res = subprocess.run(mux_cmd, check=False)
    if mux_res.returncode != 0:
        return mux_res.returncode

    # Clean up temporary Manim media cache
    shutil.rmtree(MEDIA_DIR, ignore_errors=True)

    total_s = time.perf_counter() - t0
    print(f"DONE: {OUT_MP4}")
    print(f"TIME: total={total_s:.2f}s | manim_render={render_s:.2f}s | avg_fps={300 / total_s:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
