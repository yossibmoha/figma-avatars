#!/usr/bin/env python3
"""Walk a full /v1/files/:key dump locally to extract each avatar's imageRef.

Avoids per-node API requests (rate-limited). Combine with the cheap
/v1/files/:key/images call to map hashes to CDN URLs.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def first_image_ref(node: dict) -> str | None:
    for f in node.get("fills") or []:
        if f.get("type") == "IMAGE":
            return f.get("imageRef")
    for c in node.get("children") or []:
        ref = first_image_ref(c)
        if ref:
            return ref
    return None


def index_nodes(node: dict, index: dict[str, dict]) -> None:
    if "id" in node:
        index[node["id"]] = node
    for c in node.get("children") or []:
        index_nodes(c, index)


def main(file_dump: str, fills_map_dump: str, manifest_in: str, manifest_out: str) -> None:
    full = json.loads(Path(file_dump).read_text())
    fills_meta = json.loads(Path(fills_map_dump).read_text())
    fills_map = (fills_meta.get("meta") or {}).get("images") or {}

    nodes: dict[str, dict] = {}
    index_nodes(full["document"], nodes)
    print(f"Indexed {len(nodes)} nodes from full file dump")
    print(f"Image hash -> URL map has {len(fills_map)} entries")

    avatars = json.loads(Path(manifest_in).read_text())
    hit, miss = 0, 0
    for a in avatars:
        node = nodes.get(a["id"])
        if not node:
            a["image_ref"] = None
            a["cdn_url"] = None
            miss += 1
            continue
        ref = first_image_ref(node)
        a["image_ref"] = ref
        a["cdn_url"] = fills_map.get(ref) if ref else None
        if a["cdn_url"]:
            hit += 1
        else:
            miss += 1

    Path(manifest_out).write_text(json.dumps(avatars, indent=2))
    print(f"\nResolved cdn_url: {hit}/{len(avatars)}  (missing: {miss})")
    uniq_refs = {a["image_ref"] for a in avatars if a.get("image_ref")}
    print(f"Unique image hashes referenced: {len(uniq_refs)}")


if __name__ == "__main__":
    main(*sys.argv[1:5])
