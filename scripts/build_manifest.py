#!/usr/bin/env python3
"""Parse the dumped Figma metadata XML into a flat manifest of avatars.

Input: the raw Figma metadata XML (one <canvas> with nested <frame> + <symbol>).
Output: avatars.json — list of {group_id, group, category, slug, id, name, w, h}.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

# Top-level groups we want to export (categorized for repo folders).
CATEGORIES = {
    # shapes
    "Pop-out":          ("shapes", "popout"),
    "Square":           ("shapes", "square"),
    "Circle":           ("shapes", "circle"),
    # people
    "Male":             ("people", "male"),
    "Female":           ("people", "female"),
    "Kids":             ("people", "kids"),
    # professions
    "Police":           ("profession", "police"),
    "Doctor":           ("profession", "doctor"),
    "Firefighter":      ("profession", "firefighter"),
    # themed
    "Cosmic":           ("themed", "cosmic"),
    "Royal":            ("themed", "royal"),
    "Kitty Red":        ("themed", "kitty-red"),
    "Kitty cute":       ("themed", "kitty-cute"),
    "Gold":             ("themed", "gold"),
    "Cat":              ("themed", "cat"),
    # characters
    "Will Smith":       ("characters", "will-smith"),
    "Tom Cruse":        ("characters", "tom-cruise"),
    "Batman":           ("characters", "batman"),
    "Mask":             ("characters", "mask"),
    "James Mcavoy":     ("characters", "james-mcavoy"),
    "Spiderman":        ("characters", "spiderman"),
    "Deadpool":         ("characters", "deadpool"),
    "Agent 47":         ("characters", "agent-47"),
    "Tyrion Lannister": ("characters", "tyrion-lannister"),
    "Lama":             ("characters", "lama"),
    "SubZero":          ("characters", "subzero"),
}

FRAME_RE = re.compile(r'<frame\s+id="([^"]+)"\s+name="([^"]+)"')
SYMBOL_RE = re.compile(
    r'<symbol\s+id="([^"]+)"\s+name="([^"]+)"\s+x="[^"]+"\s+y="[^"]+"\s+'
    r'width="([^"]+)"\s+height="([^"]+)"'
)


def slugify_avatar(group_slug: str, name: str, seq: int) -> tuple[str, int | None]:
    """Convert a Figma symbol name into (filename-safe slug, render_size).

    render_size is the px width of the Figma size variant (e.g. 1024, 512, 256)
    when the symbol is part of a multi-size set, else None. The slug intentionally
    omits the size suffix — Figma exports identical bitmaps for every size
    variant of the same character, so we collapse them to one file on disk
    and let consumers resize in CSS.
    """
    n = name.strip()
    # Pop-out/Square/Circle: 'Avatar=12', 'Avatar=Avatar12' (Figma artist quirk), or just '12'
    m = re.match(r'^(?:Avatar=)?(?:Avatar)?(\d+)$', n)
    if m:
        return f"{group_slug}-{int(m.group(1)):02d}", None
    # Multi-size people/themed/character: 'Options=1, Size=1024x1024' (also accepts 'Option=')
    m = re.match(r'^Options?=(\d+),\s*Size=(\d+)x(\d+)', n)
    if m:
        opt, w, _ = m.groups()
        return f"{group_slug}-{int(opt):02d}", int(w)
    # Fallback: sanitize
    cleaned = re.sub(r'[^a-z0-9]+', '-', n.lower()).strip('-')
    base = f"{group_slug}-{cleaned}" if cleaned else f"{group_slug}-{seq:02d}"
    return base, None


def main(xml_path: str, out_path: str) -> None:
    xml = Path(xml_path).read_text()
    avatars = []
    counts: dict[str, int] = {}

    # Split into per-group blocks: each top-level <frame>...</frame>.
    # Use a simple state machine because the XML is one big stream.
    pos = 0
    while True:
        m = FRAME_RE.search(xml, pos)
        if not m:
            break
        group_id, group_name = m.group(1), m.group(2)
        # Find matching close for this frame (assumes well-nested <frame>...</frame>).
        depth = 1
        scan = m.end()
        # Walk forward token by token tracking <frame ...> and </frame>.
        while depth > 0:
            open_m = re.search(r'<frame\b', xml[scan:])
            close_m = re.search(r'</frame>', xml[scan:])
            if not close_m:
                break
            if open_m and open_m.start() < close_m.start():
                depth += 1
                scan += open_m.end()
            else:
                depth -= 1
                scan += close_m.end()
        block = xml[m.start():scan]
        pos = scan

        if group_name not in CATEGORIES:
            continue
        category, group_slug = CATEGORIES[group_name]
        seq = 0
        for sm in SYMBOL_RE.finditer(block):
            seq += 1
            sid, sname, w, h = sm.groups()
            slug, render_size = slugify_avatar(group_slug, sname, seq)
            avatars.append({
                "id": sid,
                "category": category,
                "group": group_name,
                "group_slug": group_slug,
                "name": sname,
                "slug": slug,
                "render_size": render_size,    # the Figma display size; null if not a size variant
                "width": int(w),
                "height": int(h),
            })
        counts[group_name] = seq

    Path(out_path).write_text(json.dumps(avatars, indent=2))
    print(f"Wrote {len(avatars)} avatars across {len(counts)} groups to {out_path}")
    for g, c in counts.items():
        print(f"  {g}: {c}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
