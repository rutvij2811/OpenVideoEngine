import os
#!/usr/bin/env python3
"""Sprint 17 runner: Blender 5.3.1 headless `bpy` EEVEE 3D benchmark -> H.264 + AAC."""

import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BLENDER_ROOT = Path(os.environ.get("BLENDER_ROOT", os.path.join(os.environ.get("VE_TOOLS_ROOT", ".tools"), "bin", "blender")))
FRAMES_DIR = HERE / "frames_tmp"
AUDIO_PATH = Path(os.environ.get("VE_AUDIO_WAV", str(HERE.parent / "out" / "audio.wav")))
OUT_MP4 = Path(os.environ.get("VE_OUT_MP4", str(HERE.parent / "out" / "blender-bpy.mp4")))


def find_blender() -> Path:
    hits = sorted(BLENDER_ROOT.glob("blender-*/blender.exe"))
    if not hits:
        raise FileNotFoundError(f"No blender.exe found under {BLENDER_ROOT}")
    return hits[-1]


def main() -> int:
    blender = find_blender()
    if FRAMES_DIR.exists():
        shutil.rmtree(FRAMES_DIR)
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    print(f"Running headless Blender: {blender}")
    cmd = [
        str(blender),
        "-b",
        "--factory-startup",
        "--python-exit-code", "1",
        "--python", str(HERE / "scene.py"),
    ]
    # Redirect stdout so 300 "Saved: f-0001.png" lines don't spam terminal
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    bl_s = time.perf_counter() - t0
    for line in res.stdout.splitlines():
        if any(k in line for k in ("BLENDER_ENGINE=", "Error", "Traceback", "Exception")):
            print(line)
    if res.returncode != 0:
        print(res.stdout[-2500:], file=sys.stderr)
        return res.returncode

    pngs = sorted(FRAMES_DIR.glob("f-*.png"))
    print(f"Blender rendered {len(pngs)} PNG frames in {bl_s:.2f}s")
    if len(pngs) != 300:
        print(f"ERROR: expected 300 frames, got {len(pngs)}", file=sys.stderr)
        return 1

    e0 = time.perf_counter()
    ff_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-framerate", "30",
        "-start_number", "1",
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
    print(f"TIME: total={total_s:.2f}s | blender_render={bl_s:.2f}s | ffmpeg_encode={enc_s:.2f}s | avg_fps={300 / total_s:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
