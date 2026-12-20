#!/usr/bin/env python3
"""Standalone MP4 verifier + 5-frame contact-sheet generator (stdlib + ffprobe/ffmpeg)."""

import json
import subprocess
import sys
from pathlib import Path


def probe(mp4: Path) -> dict:
    cmd = ["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(mp4)]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def make_sheet(mp4: Path, out_png: Path, timestamps=(0.5, 2.5, 5.0, 7.0, 9.2)) -> None:
    inputs = []
    for t in timestamps:
        inputs += ["-ss", str(t), "-i", str(mp4)]
    filt = "".join(f"[{i}:v]scale=360:640[v{i}];" for i in range(len(timestamps)))
    filt += "".join(f"[v{i}]" for i in range(len(timestamps))) + f"hstack=inputs={len(timestamps)}[out]"
    cmd = ["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", filt, "-map", "[out]", "-frames:v", "1", str(out_png)]
    subprocess.run(cmd, check=True)


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python verify.py <path-to-video.mp4> [contact-sheet.png]")
        return 1
    mp4 = Path(sys.argv[1])
    sheet = Path(sys.argv[2]) if len(sys.argv) > 2 else mp4.with_suffix(".contact.png")
    info = probe(mp4)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    if not v:
        print("FAIL: missing video stream")
        return 1
    num, den = map(int, v["avg_frame_rate"].split("/"))
    fps = num / max(1, den)
    dur = float(info["format"]["duration"])
    size_mb = mp4.stat().st_size / (1024 * 1024)
    print(f"VIDEO: {v['width']}x{v['height']} | {fps:.1f} fps | {dur:.2f}s | {v['codec_name']} | {v.get('pix_fmt')}")
    if a:
        print(f"AUDIO: {a['codec_name']} | {a['sample_rate']} Hz | {a['channels']} ch")
    else:
        print("AUDIO: NONE")
    print(f"SIZE : {size_mb:.2f} MB ({mp4})")
    make_sheet(mp4, sheet)
    print(f"SHEET: {sheet}")
    ok = (v["codec_name"] == "h264" and v.get("pix_fmt") == "yuv420p" and a is not None and int(a["sample_rate"]) == 48000)
    print("PASS" if ok else "WARN: check codec/pix_fmt/audio spec")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
