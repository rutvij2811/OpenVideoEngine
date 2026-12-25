#!/usr/bin/env python3
"""Generate the 1280x640 Open Graph / GitHub Social Preview banner (docs/media/og-banner.png)."""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
POSTERS = ROOT / "docs" / "media" / "posters"
OUT = ROOT / "docs" / "media" / "og-banner.png"
W, H = 1280, 640


def load_font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    candidates = []
    if mono:
        candidates = [
            "C:/Windows/Fonts/consolab.ttf" if bold else "C:/Windows/Fonts/consola.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        ]
    elif bold:
        candidates = [
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    else:
        candidates = [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def rounded_card(img: Image.Image, size: tuple[int, int], radius: int = 18) -> Image.Image:
    card = img.resize(size, Image.Resampling.LANCZOS).convert("RGBA")
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.paste(card, (0, 0), mask)
    border = ImageDraw.Draw(out)
    border.rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, outline=(56, 189, 248, 120), width=2)
    return out


def add_glow(base: Image.Image, center: tuple[int, int], radius: int, color: tuple[int, int, int, int]) -> None:
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy = center
    d.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=color)
    layer = layer.filter(ImageFilter.GaussianBlur(radius // 2))
    base.alpha_composite(layer)


def main() -> int:
    canvas = Image.new("RGBA", (W, H), (7, 9, 14, 255))
    add_glow(canvas, (220, 120), 340, (56, 189, 248, 52))
    add_glow(canvas, (980, 320), 360, (167, 139, 250, 48))
    add_glow(canvas, (620, 610), 280, (52, 211, 153, 36))

    # Subtle grid (very faint so typography stays ultra crisp)
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for x in range(0, W, 64):
        gd.line([(x, 0), (x, H)], fill=(148, 163, 184, 18), width=1)
    for y in range(0, H, 64):
        gd.line([(0, y), (W, y)], fill=(148, 163, 184, 18), width=1)
    canvas.alpha_composite(grid)
    draw = ImageDraw.Draw(canvas)

    # Right side: 3 real engine posters fanned cleanly left-to-right (front-to-back cascade)
    picks = [
        ("godot-movie-renderer.jpg", (1026, 136), (192, 342), "#4 Godot 4.8"),
        ("shader-takumi-hybrid.jpg", (852, 114), (206, 366), "#2 Shader Hybrid"),
        ("vello-dsl-video.jpg", (664, 86), (224, 398), "#1 vello-dsl"),
    ]
    for fname, (px, py), (cw, ch), label in picks:
        p = POSTERS / fname
        if not p.exists():
            continue
        card = rounded_card(Image.open(p), (cw, ch), radius=18)
        # Soft drop shadow
        shadow = Image.new("RGBA", (cw + 40, ch + 40), (0, 0, 0, 0))
        ImageDraw.Draw(shadow).rounded_rectangle([20, 24, cw + 20, ch + 24], radius=18, fill=(0, 0, 0, 150))
        shadow = shadow.filter(ImageFilter.GaussianBlur(14))
        canvas.alpha_composite(shadow, (px - 20, py - 14))
        canvas.alpha_composite(card, (px, py))

    # Left side typography
    f_badge = load_font(17, bold=True, mono=True)
    f_title = load_font(56, bold=True)
    f_sub = load_font(23, bold=False)
    f_kpi_v = load_font(26, bold=True, mono=True)
    f_kpi_l = load_font(14, bold=False)
    f_cmd = load_font(18, bold=True, mono=True)

    # Pill
    draw.rounded_rectangle([58, 92, 396, 128], radius=18, fill=(16, 24, 39, 230), outline=(56, 189, 248, 130), width=1)
    draw.ellipse([74, 106, 84, 116], fill=(52, 211, 153, 255))
    draw.text((94, 100), "v1.0.0 · 18 VIDEO SKILLS · MIT", font=f_badge, fill=(226, 232, 240, 255))

    # Title
    draw.text((58, 158), "OpenVideoEngine", font=f_title, fill=(248, 250, 252, 255))
    draw.text((58, 236), "Benchmarked programmatic video", font=f_sub, fill=(148, 163, 184, 255))
    draw.text((58, 268), "and animation Agent Skills — tested", font=f_sub, fill=(148, 163, 184, 255))
    draw.text((58, 300), "side-by-side on the same 4-beat clip.", font=f_sub, fill=(148, 163, 184, 255))

    # KPI boxes
    kpis = [("2.71s", "Fastest 10s"), ("0.73 MB", "Smallest MP4"), ("1080×1920", "30fps H.264")]
    kx = 58
    for val, lbl in kpis:
        bw = 172 if len(val) > 6 else 148
        draw.rounded_rectangle([kx, 372, kx + bw, 444], radius=12, fill=(16, 22, 34, 220), outline=(148, 163, 184, 55), width=1)
        draw.text((kx + 14, 384), val, font=f_kpi_v, fill=(56, 189, 248, 255))
        draw.text((kx + 14, 416), lbl, font=f_kpi_l, fill=(148, 163, 184, 255))
        kx += bw + 12

    # Install bar
    draw.rounded_rectangle([58, 488, 566, 540], radius=12, fill=(5, 7, 11, 240), outline=(52, 211, 153, 120), width=1)
    draw.text((78, 504), "$", font=f_cmd, fill=(52, 211, 153, 255))
    draw.text((100, 504), "npx skills add rutvij2811/OpenVideoEngine", font=f_cmd, fill=(226, 232, 240, 255))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(OUT, format="PNG", optimize=True)
    print(f"Generated {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
