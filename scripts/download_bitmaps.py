#!/usr/bin/env python3
"""Download the underlying bitmap for every avatar from Figma's S3 CDN.

Reads avatars_with_fills.json (must have cdn_url per avatar).
Writes <category>/<group_slug>/png/<slug>.png. Idempotent.
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import sys
import urllib.request
from pathlib import Path


def download_one(url: str, dest: Path) -> tuple[Path, int]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return dest, 0
    with urllib.request.urlopen(url, timeout=120) as r:
        body = r.read()
    dest.write_bytes(body)
    return dest, len(body)


def main(manifest: str, out_root: str) -> None:
    avatars = json.loads(Path(manifest).read_text())
    root = Path(out_root)
    jobs: list[tuple[str, Path, str]] = []
    skipped = 0
    for a in avatars:
        if not a.get("cdn_url"):
            skipped += 1
            continue
        dest = root / a["category"] / a["group_slug"] / "png" / f"{a['slug']}.png"
        jobs.append((a["cdn_url"], dest, a["slug"]))

    print(f"{len(jobs)} files to consider ({skipped} avatars missing cdn_url)")
    total_new = 0
    total_bytes = 0
    with cf.ThreadPoolExecutor(max_workers=16) as pool:
        futs = {pool.submit(download_one, url, dest): slug for url, dest, slug in jobs}
        for n, f in enumerate(cf.as_completed(futs), 1):
            slug = futs[f]
            try:
                dest, written = f.result()
                if written:
                    total_new += 1
                    total_bytes += written
            except Exception as e:
                print(f"  fail {slug}: {e!r}")
            if n % 50 == 0 or n == len(futs):
                print(f"  {n}/{len(futs)} processed, {total_new} downloaded ({total_bytes / 1024 / 1024:.1f} MB)")
    print(f"Done. {total_new} new files, {total_bytes / 1024 / 1024:.1f} MB.")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
