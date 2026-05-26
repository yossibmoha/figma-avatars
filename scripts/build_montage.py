#!/usr/bin/env python3
"""Build a labeled contact-sheet montage of a group's PNGs for visual analysis."""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def build(src_dir: str, out_path: str, cols: int = 10, cell: int = 200, label_h: int = 22) -> None:
    files = sorted(Path(src_dir).glob("*.png"))
    if not files:
        raise SystemExit(f"no PNGs in {src_dir}")

    rows = (len(files) + cols - 1) // cols
    W = cols * cell
    H = rows * (cell + label_h)
    sheet = Image.new("RGB", (W, H), (245, 245, 247))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 14)
    except OSError:
        font = ImageFont.load_default()

    for i, fp in enumerate(files):
        r, c = divmod(i, cols)
        x, y = c * cell, r * (cell + label_h)
        img = Image.open(fp).convert("RGBA")
        img.thumbnail((cell, cell), Image.LANCZOS)
        # Center-paste
        sheet.paste(
            img,
            (x + (cell - img.width) // 2, y + (cell - img.height) // 2),
            mask=img if img.mode == "RGBA" else None,
        )
        # Label
        label = fp.stem
        bbox = draw.textbbox((0, 0), label, font=font)
        tw = bbox[2] - bbox[0]
        draw.text((x + (cell - tw) // 2, y + cell + 4), label, fill=(60, 60, 70), font=font)

    sheet.save(out_path, optimize=True)
    print(f"Wrote {out_path}  ({W}x{H}, {len(files)} cells)")


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2], cols=int(sys.argv[3]) if len(sys.argv) > 3 else 10)
