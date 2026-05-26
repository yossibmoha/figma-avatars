#!/usr/bin/env python3
"""Build manifest.json — the public catalog file shipped at the repo root.

Trims internal Figma fields (image_ref, cdn_url) and adds final file paths so
consumers can fetch each avatar without needing the Figma metadata.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from collections import Counter
from pathlib import Path


def main(fills_path: str, out_path: str) -> None:
    src = json.loads(Path(fills_path).read_text())
    repo_root = Path(out_path).parent

    # Optional manual kind/subject tags for the shape avatars.
    shape_kinds_path = Path(__file__).parent / "shape_kinds.json"
    shape_kinds = {}
    if shape_kinds_path.exists():
        shape_kinds = json.loads(shape_kinds_path.read_text()).get("kinds", {})

    # Per-slug display names (a friendly label like "Aisha" / "Marmalade").
    names_path = Path(__file__).parent / "display_names.json"
    display_names = {}
    if names_path.exists():
        display_names = json.loads(names_path.read_text()).get("names", {})

    # Collapse size-variants: many Figma symbols (e.g. Male Option=1 at 1024/512/256)
    # share an imageRef and slug, so they map to one file on disk. Merge them
    # into one manifest entry that lists every available render_size.
    merged: dict[str, dict] = {}
    figma_ids: dict[str, list[str]] = {}
    render_sizes: dict[str, list[int]] = {}
    for a in src:
        key = f"{a['category']}/{a['group_slug']}/{a['slug']}"
        figma_ids.setdefault(key, []).append(a["id"])
        if a.get("render_size"):
            render_sizes.setdefault(key, []).append(a["render_size"])
        if key in merged:
            # Keep the entry with the largest declared width (most authoritative).
            if a["width"] > merged[key]["width"]:
                merged[key].update({"width": a["width"], "height": a["height"], "name": a["name"]})
            continue
        path_png = f"{a['category']}/{a['group_slug']}/png/{a['slug']}.png"
        path_svg = f"{a['category']}/{a['group_slug']}/svg/{a['slug']}.svg"
        merged[key] = {
            "id": a["id"],
            "category": a["category"],
            "group": a["group"],
            "group_slug": a["group_slug"],
            "name": a["name"],
            "slug": a["slug"],
            "width": a["width"],
            "height": a["height"],
            "path_png": path_png if (repo_root / path_png).exists() else None,
            "path_svg": path_svg if (repo_root / path_svg).exists() else None,
        }

    avatars = []
    for key, entry in merged.items():
        sizes = sorted(set(render_sizes.get(key, [])), reverse=True)
        ids = figma_ids[key]
        entry["figma_ids"] = ids
        if sizes:
            entry["render_sizes"] = sizes

        # Annotate shape avatars with their content type (person/animal/etc.).
        if entry["category"] == "shapes":
            num_match = re.search(r"-(\d+)$", entry["slug"])
            if num_match:
                tag = shape_kinds.get(str(int(num_match.group(1))))
                if tag:
                    entry["kind"] = tag.get("kind")
                    if tag.get("subject"):
                        entry["subject"] = tag["subject"]
                    if tag.get("notes"):
                        entry["notes"] = tag["notes"]
        else:
            # Category gives us enough: people/profession groups -> person,
            # themed/characters -> themed character.
            cat = entry["category"]
            if cat == "people":
                entry["kind"] = "person"
            elif cat == "profession":
                entry["kind"] = "person"
                entry["subject"] = entry["group_slug"]
            elif cat == "themed":
                # Map themed groups to a meaningful subject.
                themed_subjects = {
                    "cosmic": "astronaut",
                    "royal": "royal",
                    "kitty-red": "cat",
                    "kitty-cute": "cat",
                    "gold": "royal",
                    "cat": "cat",
                }
                subj = themed_subjects.get(entry["group_slug"])
                entry["kind"] = "animal" if subj == "cat" else "character"
                if subj:
                    entry["subject"] = subj
            elif cat == "characters":
                entry["kind"] = "character"
                entry["subject"] = entry["group_slug"]

        # Per-slug friendly display name (fallback: title-cased slug).
        entry["display_name"] = display_names.get(
            entry["slug"], entry["slug"].replace("-", " ").title()
        )

        # Drop nulls so consumers can `if (a.path_png)` safely
        entry = {k: v for k, v in entry.items() if v is not None}
        avatars.append(entry)

    groups = Counter(a["group_slug"] for a in avatars)
    kinds = Counter(a.get("kind", "unspecified") for a in avatars)
    subjects = Counter(a.get("subject") for a in avatars if a.get("subject"))
    manifest = {
        "file_key": "bEerzIwtc21W9KDmZmQWSK",
        "figma_url": "https://www.figma.com/design/bEerzIwtc21W9KDmZmQWSK/Avatars",
        "exported_at": dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "count": len(avatars),
        "with_png": sum(1 for a in avatars if a.get("path_png")),
        "with_svg": sum(1 for a in avatars if a.get("path_svg")),
        "groups": dict(sorted(groups.items())),
        "kinds": dict(sorted(kinds.items())),
        "subjects": dict(sorted(subjects.items())),
        "avatars": avatars,
    }
    Path(out_path).write_text(json.dumps(manifest, indent=2))
    print(f"Wrote {len(avatars)} avatars to {out_path}")
    print(f"  png: {manifest['with_png']} | svg: {manifest['with_svg']}")
    print(f"  groups: {dict(groups)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
