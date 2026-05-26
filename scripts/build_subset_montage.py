#!/usr/bin/env python3
"""Build a larger labeled montage for a numeric slice (e.g. avatars 60-77)."""
from __future__ import annotations

import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def build(src_dir: str, out_path: str, lo: int, hi: int, cols: int = 6, cell: int = 320, label_h: int = 28) -> None:
    files = sorted(Path(src_dir).glob("*.png"))
    selected = []
    for fp in files:
        m = re.search(r"(\d+)\.png$", fp.name)
        if m:
            n = int(m.group(1))
            if lo <= n <= hi:
                selected.append((n, fp))
    if not selected:
        raise SystemExit("no matches")

    rows = (len(selected) + cols - 1) // cols
    W = cols * cell
    H = rows * (cell + label_h)
    sheet = Image.new("RGB", (W, H), (245, 245, 247))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 20)
    except OSError:
        font = ImageFont.load_default()

    for i, (n, fp) in enumerate(selected):
        r, c = divmod(i, cols)
        x, y = c * cell, r * (cell + label_h)
        img = Image.open(fp).convert("RGBA")
        img.thumbnail((cell, cell), Image.LANCZOS)
        sheet.paste(img, (x + (cell - img.width) // 2, y + (cell - img.height) // 2), mask=img if img.mode == "RGBA" else None)
        label = fp.stem
        bbox = draw.textbbox((0, 0), label, font=font)
        tw = bbox[2] - bbox[0]
        draw.text((x + (cell - tw) // 2, y + cell + 4), label, fill=(0, 0, 0), font=font)

    sheet.save(out_path, optimize=True)
    print(f"Wrote {out_path} ({W}x{H}, {len(selected)} cells)")


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), cols=int(sys.argv[5]) if len(sys.argv) > 5 else 6)
