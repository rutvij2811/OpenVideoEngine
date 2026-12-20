import os
#!/usr/bin/env python3
"""Render ManimGX canary scene (1080x1920 @ 30fps, 10s) and mux outputs/canary_beats.wav."""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
MANIMGX_EXE = HERE / ".venv" / "Scripts" / "manimgx.exe"
AUDIO_PATH = Path(os.environ.get("VE_AUDIO_WAV", str(HERE.parent / "out" / "audio.wav")))
TMP_MP4 = HERE / "canary_raw.mp4"
OUT_MP4 = Path(os.environ.get("VE_OUT_MP4", str(HERE.parent / "out" / "manimgx.mp4")))


def main() -> int:
    t0 = time.perf_counter()
    if TMP_MP4.exists():
        TMP_MP4.unlink()

    cmd = [
        str(MANIMGX_EXE),
        "render",
        str(HERE / "canary.py"),
        "CanaryScene",
        "-o", str(TMP_MP4),
        "-r", "1080x1920",
        "--fps", "30",
        "--preset", "fast",
        "--crf", "18",
    ]
    res = subprocess.run(cmd, cwd=str(HERE), check=False)
    if res.returncode != 0:
        return res.returncode

    render_s = time.perf_counter() - t0
    if not TMP_MP4.exists():
        print("ERROR: manimgx did not produce canary_raw.mp4", file=sys.stderr)
        return 1

    # Mux shared canary beat-sync audio losslessly
    mux_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-i", str(TMP_MP4),
        "-i", str(AUDIO_PATH),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart",
        str(OUT_MP4),
    ]
    mux_res = subprocess.run(mux_cmd, check=False)
    TMP_MP4.unlink(missing_ok=True)
    # Remove any auto-generated storyboard sidecar beside canary.py
    for sb in HERE.glob("*storyboard*.png"):
        sb.unlink(missing_ok=True)

    if mux_res.returncode != 0:
        return mux_res.returncode

    total_s = time.perf_counter() - t0
    print(f"DONE: {OUT_MP4}")
    print(f"TIME: total={total_s:.2f}s | manimgx_render={render_s:.2f}s | avg_fps={300 / total_s:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
