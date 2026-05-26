#!/usr/bin/env python3
"""Generate one .svg wrapper per avatar PNG.

The Figma artwork is rasterized, so any "SVG export" would just embed the
bitmap. We generate thin SVG wrappers that reference the sibling .png via a
relative href, plus a clipPath for the Circle group so it renders round when
opened directly.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

CIRCLE_TEMPLATE = """\
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" \
viewBox="0 0 {w} {h}" width="{w}" height="{h}">
  <defs><clipPath id="c"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath></defs>
  <image xlink:href="{href}" width="{w}" height="{h}" clip-path="url(#c)" preserveAspectRatio="xMidYMid slice"/>
</svg>
"""

PLAIN_TEMPLATE = """\
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" \
viewBox="0 0 {w} {h}" width="{w}" height="{h}">
  <image xlink:href="{href}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice"/>
</svg>
"""


def main(manifest_path: str, out_root: str) -> None:
    manifest = json.loads(Path(manifest_path).read_text())
    root = Path(out_root)
    written = 0
    for a in manifest["avatars"]:
        if not a.get("path_png"):
            continue
        png_path = root / a["path_png"]
        if not png_path.exists():
            continue
        svg_path = root / f"{a['category']}/{a['group_slug']}/svg/{a['slug']}.svg"
        svg_path.parent.mkdir(parents=True, exist_ok=True)
        w, h = a["width"], a["height"]
        href = f"../png/{a['slug']}.png"
        if a["group_slug"] == "circle":
            content = CIRCLE_TEMPLATE.format(
                w=w, h=h, cx=w / 2, cy=h / 2, r=min(w, h) / 2, href=href,
            )
        else:
            content = PLAIN_TEMPLATE.format(w=w, h=h, href=href)
        svg_path.write_text(content)
        written += 1
    print(f"Wrote {written} SVG wrappers")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
