#!/usr/bin/env python3
"""Render Typst canary scene (300 pages in ONE single typst.exe invocation!) -> FFmpeg H.264 + AAC 48 kHz."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
AUDIO_PATH = Path(os.environ.get("VE_AUDIO_WAV", str(HERE.parent / "out" / "audio.wav")))
OUT_MP4 = Path(os.environ.get("VE_OUT_MP4", str(HERE.parent / "out" / "typst-diagram-video.mp4")))
TOOLS_ROOT = Path(os.environ.get("VE_TOOLS_ROOT", str(HERE.parent / ".tools")))
TYPST_DIR = TOOLS_ROOT / "bin" / "typst"
CACHE_DIR = Path(os.environ.get("TYPST_PACKAGE_CACHE_PATH", str(TOOLS_ROOT / "cache" / "typst")))

FPS = 30


def find_typst() -> Path:
    env_bin = os.environ.get("TYPST_BIN")
    if env_bin and Path(env_bin).exists():
        return Path(env_bin)
    on_path = shutil.which("typst")
    if on_path:
        return Path(on_path)
    hits = list(TYPST_DIR.rglob("typst.exe")) if TYPST_DIR.exists() else []
    if hits:
        return hits[0]
    raise FileNotFoundError(f"typst binary not found (set TYPST_BIN or run scripts/setup.ps1)")


def main() -> int:
    t0 = time.perf_counter()
    typst_exe = find_typst()
    env = dict(os.environ)
    env["TYPST_PACKAGE_CACHE_PATH"] = str(CACHE_DIR)
    print(f"TYPST: {typst_exe} (single-process 300-page batch mode)")

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=str(CACHE_DIR)) as tmp:
        tmp_dir = Path(tmp)
        cmd = [
            str(typst_exe),
            "compile",
            "--ppi", "72",
            "--input", "mode=batch",
            str(HERE / "canary.typ"),
            str(tmp_dir / "f-{0p}.png"),
        ]
        res = subprocess.run(cmd, env=env, capture_output=True, text=True, check=False)
        if res.returncode != 0:
            print(res.stderr, file=sys.stderr)
            return res.returncode

        render_s = time.perf_counter() - t0
        count = len(list(tmp_dir.glob("f-*.png")))
        print(f"Rendered {count} frames in {render_s:.2f}s (single process!)")

        ff_cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-framerate", str(FPS),
            "-start_number", "1",
            "-i", str(tmp_dir / "f-%03d.png"),
            "-i", str(AUDIO_PATH),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-shortest", "-movflags", "+faststart",
            str(OUT_MP4),
        ]
        res = subprocess.run(ff_cmd, check=False)
        if res.returncode != 0:
            return res.returncode

    total_s = time.perf_counter() - t0
    print(f"DONE: {OUT_MP4}")
    print(f"TIME: total={total_s:.2f}s | typst_batch={render_s:.2f}s | avg_fps={300 / total_s:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
