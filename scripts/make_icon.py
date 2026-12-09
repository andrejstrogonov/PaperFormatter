# -*- coding: utf-8 -*-
"""Generate packaging/phdblender.ico (multi-size) with Pillow."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw


def build_icon(path, size=256):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    margin = size * 0.05
    box = (margin, margin, size - margin, size - margin)
    # background circle (dark blue)
    draw.ellipse(box, fill=(26, 51, 92, 255))
    c = size / 2
    # three arcs = three gauges: relevance (blue), novelty (green),
    # borrowing (red)
    inner = size * 0.20
    gap = size * 0.045
    bands = [((inner, inner), size * 0.30, (41, 128, 185, 255), 140),
             ((inner + (size * 0.08), inner + (size * 0.08)),
              size * 0.24, (46, 125, 50, 255), 210),
             ((inner + (size * 0.16), inner + (size * 0.16)),
              size * 0.18, (198, 40, 40, 255), 90)]
    for (x0, y0), w, color, span in bands:
        r0 = (x0, y0, size - y0 * 2 + x0 * 2, size - y0 * 2 + x0 * 2)
        yy = size - y0 * 2 + x0 * 2
        draw.arc((x0, y0, yy, yy), start=0, end=span, fill=color, width=max(4, int(w)))
    # center
    r = size * 0.12
    draw.ellipse((c - r, c - r, c + r, c + r), fill=(255, 255, 255, 255))
    return img


def main():
    out = Path("packaging") / "phdblender.ico"
    out.parent.mkdir(exist_ok=True)
    img = build_icon(out)
    img.save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48),
                         (64, 64), (128, 128), (256, 256)])
    print(f"icon: {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    sys.exit(main())
