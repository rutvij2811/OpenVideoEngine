#!/usr/bin/env python3
"""Stage the 18 benchmark MP4 clips into docs/media/ with ffprobe checks, posters, and contact sheets.

Never modifies or deletes files in the source directory (read-only copy).

Usage:
    python scripts/stage_media.py "<path-to-outputs-dir>"
    python scripts/stage_media.py --verify-only
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS_MEDIA = ROOT / "docs" / "media"
VIDEOS_DIR = DOCS_MEDIA / "videos"
POSTERS_DIR = DOCS_MEDIA / "posters"
SHEETS_DIR = DOCS_MEDIA / "sheets"

# Mapping from upstream output basename (without .mp4) -> OpenVideoEngine skill slug
SOURCE_TO_SKILL: dict[str, str] = {
    "custom-engine-poc": "vello-dsl-video",
    "hybrid-shader-takumi": "shader-takumi-hybrid",
    "vello-rust": "vello-vector-engine",
    "godot-movie-maker": "godot-movie-renderer",
    "pixijs-webgpu": "pixijs-motion",
    "typst-cetz-kino": "typst-diagram-video",
    "manimgx": "manimgx-animator",
    "thorvg-rive-rig": "vector-rig-composer",
    "babylonjs-webgpu": "web3d-motion-studio",
    "napi-skia-webcodecs": "skia-webcodecs-video",
    "taichi-sim": "taichi-physics-reel",
    "blender-bpy": "blender-bpy-studio",
    "motion-canvas": "motion-canvas-explainer",
    "hyperframes": "hyperframes-video",
    "moderngl-shader": "moderngl-shader-fx",
    "revideo": "revideo-studio",
    "takumi-raster": "takumi-kinetic-type",
    "manim-ce": "manim-ce-explainer",
}

SHEET_TIMESTAMPS = (0.5, 2.5, 5.0, 7.0, 9.2)
POSTER_TIME = 5.4  # Beat 3 showcases pipeline + counter + bars (visually dense & crisp)


def probe(mp4: Path) -> dict:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_streams",
        "-show_format",
        str(mp4),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def has_faststart(mp4: Path) -> bool:
    """Fast heuristic: check if the 'moov' atom appears before 'mdat'."""
    data = mp4.read_bytes()
    moov_idx = data.find(b"moov")
    mdat_idx = data.find(b"mdat")
    return moov_idx != -1 and (mdat_idx == -1 or moov_idx < mdat_idx)


def copy_with_faststart(src: Path, dst: Path) -> None:
    if has_faststart(src):
        shutil.copy2(src, dst)
        return
    # Stream-copy (zero re-encoding) to move moov atom to front
    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-i",
        str(src),
        "-c",
        "copy",
        "-movflags",
        "+faststart",
        str(dst),
    ]
    subprocess.run(cmd, check=True)


def make_poster(mp4: Path, dst_jpg: Path, timestamp: float = POSTER_TIME) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-ss",
        str(timestamp),
        "-i",
        str(mp4),
        "-vf",
        "scale=540:960:flags=lanczos",
        "-frames:v",
        "1",
        "-q:v",
        "3",
        str(dst_jpg),
    ]
    subprocess.run(cmd, check=True)


def make_sheet(mp4: Path, dst_png: Path) -> None:
    inputs: list[str] = []
    for t in SHEET_TIMESTAMPS:
        inputs += ["-ss", str(t), "-i", str(mp4)]
    filt = "".join(f"[{i}:v]scale=270:480:flags=lanczos[v{i}];" for i in range(len(SHEET_TIMESTAMPS)))
    filt += "".join(f"[v{i}]" for i in range(len(SHEET_TIMESTAMPS)))
    filt += f"hstack=inputs={len(SHEET_TIMESTAMPS)}[out]"
    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        *inputs,
        "-filter_complex",
        filt,
        "-map",
        "[out]",
        "-frames:v",
        "1",
        str(dst_png),
    ]
    subprocess.run(cmd, check=True)


def verify_staged() -> int:
    errors = 0
    total_video_bytes = 0
    total_poster_bytes = 0
    total_sheet_bytes = 0
    for slug in sorted(SOURCE_TO_SKILL.values()):
        vp = VIDEOS_DIR / f"{slug}.mp4"
        pp = POSTERS_DIR / f"{slug}.jpg"
        sp = SHEETS_DIR / f"{slug}.png"
        if not vp.exists() or not pp.exists() or not sp.exists():
            print(f"[MISSING] {slug}: video={vp.exists()} poster={pp.exists()} sheet={sp.exists()}")
            errors += 1
            continue
        info = probe(vp)
        v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
        a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
        if not v:
            print(f"[FAIL] {slug}: no video stream")
            errors += 1
            continue
        w, h = int(v["width"]), int(v["height"])
        num, den = map(int, v["avg_frame_rate"].split("/"))
        fps = num / max(1, den)
        dur = float(info["format"]["duration"])
        codec = v["codec_name"]
        pix = v.get("pix_fmt")
        ar = int(a["sample_rate"]) if a else 0
        ok = codec == "h264" and pix == "yuv420p" and w == 1080 and h == 1920 and ar == 48000
        status = "PASS" if ok else "WARN"
        if not ok:
            errors += 1
        total_video_bytes += vp.stat().st_size
        total_poster_bytes += pp.stat().st_size
        total_sheet_bytes += sp.stat().st_size
        print(
            f"  [{status}] {slug:24s} | {w}x{h} {fps:.0f}fps {dur:.2f}s | {codec}/{pix} | "
            f"aac={ar}Hz | faststart={has_faststart(vp)} | "
            f"mp4={vp.stat().st_size/1048576:.2f}MB jpg={pp.stat().st_size/1024:.0f}KB sheet={sp.stat().st_size/1024:.0f}KB"
        )
    print(
        f"\nTotals: videos={total_video_bytes/1048576:.2f} MB | "
        f"posters={total_poster_bytes/1048576:.2f} MB | "
        f"sheets={total_sheet_bytes/1048576:.2f} MB | errors={errors}"
    )
    return 1 if errors else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage OpenVideoEngine sample media for GitHub Pages.")
    parser.add_argument("source_dir", nargs="?", help="Directory containing rendered benchmark MP4 files.")
    parser.add_argument("--verify-only", action="store_true", help="Only verify already staged media.")
    parser.add_argument("--poster-time", type=float, default=POSTER_TIME, help="Timestamp (seconds) for poster frame.")
    args = parser.parse_args()

    if args.verify_only:
        return verify_staged()

    if not args.source_dir:
        parser.error("source_dir is required unless --verify-only is passed.")

    src_dir = Path(args.source_dir)
    if not src_dir.is_dir():
        print(f"ERROR: source directory not found: {src_dir}", file=sys.stderr)
        return 1

    VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
    POSTERS_DIR.mkdir(parents=True, exist_ok=True)
    SHEETS_DIR.mkdir(parents=True, exist_ok=True)

    for src_stem, slug in SOURCE_TO_SKILL.items():
        # Accept either upstream filename or already-renamed skill slug
        candidates = [src_dir / f"{src_stem}.mp4", src_dir / f"{slug}.mp4"]
        src_mp4 = next((c for c in candidates if c.is_file()), None)
        if src_mp4 is None:
            print(f"ERROR: missing clip for {slug} (checked {[c.name for c in candidates]})", file=sys.stderr)
            return 1
        dst_mp4 = VIDEOS_DIR / f"{slug}.mp4"
        dst_jpg = POSTERS_DIR / f"{slug}.jpg"
        dst_png = SHEETS_DIR / f"{slug}.png"
        print(f"Staging {src_mp4.name} -> {slug}...")
        copy_with_faststart(src_mp4, dst_mp4)
        make_poster(dst_mp4, dst_jpg, timestamp=args.poster_time)
        make_sheet(dst_mp4, dst_png)

    print("\nVerifying staged media...")
    return verify_staged()


if __name__ == "__main__":
    raise SystemExit(main())
