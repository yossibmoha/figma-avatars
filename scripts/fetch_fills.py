#!/usr/bin/env python3
"""Fetch image fills for every avatar via /v1/files/:key/nodes.

Builds avatars_with_fills.json — same as avatars.json but with imageRef + cdn_url.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

FILE_KEY = "bEerzIwtc21W9KDmZmQWSK"
BATCH = 50
HEADERS = {"X-Figma-Token": os.environ["FIGMA_TOKEN"]}


def get(url: str) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())


def first_image_ref(node: dict) -> str | None:
    for f in node.get("fills") or []:
        if f.get("type") == "IMAGE":
            return f.get("imageRef")
    for c in node.get("children") or []:
        ref = first_image_ref(c)
        if ref:
            return ref
    return None


def main(manifest_in: str, manifest_out: str) -> None:
    avatars = json.loads(Path(manifest_in).read_text())

    # Resume from prior partial output if present.
    out_path = Path(manifest_out)
    if out_path.exists():
        prior = {a["id"]: a for a in json.loads(out_path.read_text())}
    else:
        prior = {}

    enriched = {a["id"]: prior.get(a["id"]) or dict(a) for a in avatars}

    # 1. Image hash -> S3 URL map (one call)
    print("Fetching image fills map…")
    for attempt in range(5):
        try:
            fills_map = get(f"https://api.figma.com/v1/files/{FILE_KEY}/images")["meta"]["images"]
            break
        except Exception as e:
            wait = 10 * (attempt + 1)
            print(f"  retry fills map in {wait}s ({e!r})")
            time.sleep(wait)
    else:
        raise SystemExit("could not fetch fills map")
    print(f"  got {len(fills_map)} image refs")

    # 2. Batch /nodes for any avatar missing image_ref
    missing_ids = [nid for nid, a in enriched.items() if "image_ref" not in a]
    print(f"Need fills for {len(missing_ids)} / {len(enriched)} avatars")

    def save():
        out_path.write_text(json.dumps(list(enriched.values()), indent=2))

    for i in range(0, len(missing_ids), BATCH):
        chunk = missing_ids[i:i + BATCH]
        url = (
            f"https://api.figma.com/v1/files/{FILE_KEY}/nodes?"
            + urllib.parse.urlencode({"ids": ",".join(chunk), "depth": 4})
        )
        for attempt in range(10):
            try:
                data = get(url)
                break
            except Exception as e:
                # 429 → exponential back-off starting at 15s; cap at 90s
                wait = min(15 * (2 ** attempt), 90)
                print(f"  batch {i // BATCH + 1} retry in {wait}s ({e!r})")
                time.sleep(wait)
        else:
            print(f"  giving up on batch {i // BATCH + 1}; saving progress and exiting non-zero")
            save()
            raise SystemExit(1)

        for nid, payload in (data.get("nodes") or {}).items():
            doc = payload.get("document") or {}
            ref = first_image_ref(doc)
            enriched[nid]["image_ref"] = ref
            enriched[nid]["cdn_url"] = fills_map.get(ref) if ref else None
        save()
        done = sum(1 for a in enriched.values() if "image_ref" in a)
        print(f"  batch {i // BATCH + 1} done ({done}/{len(enriched)} total)")
        time.sleep(4.0)  # generous pacing

    save()
    out = list(enriched.values())
    refs = [a.get("image_ref") for a in out if a.get("image_ref")]
    print(f"\nTotal: {len(out)} avatars, {len([a for a in out if a.get('cdn_url')])} with CDN URL")
    print(f"Unique image hashes: {len(set(refs))}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
