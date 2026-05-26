#!/usr/bin/env python3
"""Download every avatar in PNG + SVG from Figma's REST API.

Reads avatars.json, batches IDs to /v1/images, then curls the returned
S3 URLs into ./<category>/<group_slug>/<png|svg>/<slug>.<ext>.

Idempotent: skips files already on disk.
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

FILE_KEY = "bEerzIwtc21W9KDmZmQWSK"
API = "https://api.figma.com/v1/images/" + FILE_KEY
BATCH = 100         # Figma documented max; fewer requests = fewer 429s
PNG_SCALE = 2       # 2x for crisp display
HEADERS = {"X-Figma-Token": os.environ["FIGMA_TOKEN"]}


def request_urls(ids: list[str], fmt: str) -> dict[str, str]:
    """Hit /v1/images, return {node_id: cdn_url}."""
    params = {"ids": ",".join(ids), "format": fmt}
    if fmt == "png":
        params["scale"] = str(PNG_SCALE)
    url = f"{API}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        # Surface Figma's error body so we know what's wrong
        body = e.read().decode(errors="replace")[:300]
        raise RuntimeError(f"HTTP {e.code} ({fmt}): {body}") from e
    if data.get("err"):
        raise RuntimeError(f"Figma API error ({fmt}): {data['err']}")
    return {k: v for k, v in (data.get("images") or {}).items() if v}


def download(url: str, dest: Path) -> int:
    """Download url → dest. Returns bytes written."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=120) as r:
        body = r.read()
    dest.write_bytes(body)
    return len(body)


def main(manifest_path: str, out_root: str) -> None:
    avatars = json.loads(Path(manifest_path).read_text())
    root = Path(out_root)

    # Pre-compute target paths and skip already-downloaded files.
    by_format: dict[str, list[dict]] = {"png": [], "svg": []}
    for a in avatars:
        for fmt, ext in (("png", "png"), ("svg", "svg")):
            target = root / a["category"] / a["group_slug"] / fmt / f"{a['slug']}.{ext}"
            if target.exists() and target.stat().st_size > 0:
                continue
            by_format[fmt].append({"id": a["id"], "target": target, "slug": a["slug"]})

    for fmt, items in by_format.items():
        if not items:
            print(f"[{fmt}] nothing to do, all files present")
            continue
        print(f"[{fmt}] fetching {len(items)} URLs in batches of {BATCH}…")
        id_to_target = {it["id"]: it["target"] for it in items}
        ids = list(id_to_target.keys())
        all_urls: dict[str, str] = {}
        for i in range(0, len(ids), BATCH):
            chunk = ids[i:i + BATCH]
            for attempt in range(8):
                try:
                    all_urls.update(request_urls(chunk, fmt))
                    print(f"  batch {i // BATCH + 1}/{(len(ids) + BATCH - 1) // BATCH} -> {len(chunk)} URLs")
                    break
                except Exception as e:
                    # 429 means back off hard; other errors retry softer
                    is_429 = "429" in repr(e)
                    wait = (5 + 5 * attempt) if is_429 else (2 ** attempt)
                    print(f"  batch {i // BATCH + 1} failed ({e!r}); retry in {wait}s")
                    time.sleep(wait)
            else:
                raise SystemExit(f"giving up on {fmt} batch starting {i}")
            time.sleep(1.0)  # polite pacing between batches

        missing = set(ids) - set(all_urls)
        if missing:
            print(f"  WARN: {len(missing)} ids returned no URL: {sorted(missing)[:5]}…")

        print(f"[{fmt}] downloading {len(all_urls)} files in parallel…")
        total = 0
        with cf.ThreadPoolExecutor(max_workers=8) as pool:
            futs = {
                pool.submit(download, url, id_to_target[nid]): nid
                for nid, url in all_urls.items()
            }
            for n, f in enumerate(cf.as_completed(futs), 1):
                nid = futs[f]
                try:
                    total += f.result()
                except Exception as e:
                    print(f"  download fail {nid}: {e!r}")
                if n % 50 == 0 or n == len(futs):
                    print(f"  {n}/{len(futs)} done ({total / 1024 / 1024:.1f} MB)")
        print(f"[{fmt}] complete: {total / 1024 / 1024:.1f} MB written")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
