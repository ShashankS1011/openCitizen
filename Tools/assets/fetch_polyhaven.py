#!/usr/bin/env python3
"""Downloads the Poly Haven assets listed in polyhaven.json into SourceAssets/polyhaven.

    python3 Tools/assets/fetch_polyhaven.py            # fetch anything missing
    python3 Tools/assets/fetch_polyhaven.py --dry-run  # list files and sizes only

Poly Haven assets are CC0. Files are verified against the md5 the API publishes and are skipped
when already present, so the script is safe to rerun. Standard library only.
"""

import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
MANIFEST = Path(__file__).with_name("polyhaven.json")
OUT = PROJECT / "SourceAssets" / "polyhaven"
API = "https://api.polyhaven.com"
HEADERS = {"User-Agent": "space-game-tools"}


def get_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60) as response:
        return json.load(response)


def md5_of(path):
    digest = hashlib.md5()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def texture_files(asset_id, resolution, maps):
    listing = get_json(f"{API}/files/{asset_id}")
    for map_name in maps:
        if map_name not in listing:
            raise SystemExit(f"{asset_id} has no '{map_name}' map")
        entry = listing[map_name][resolution]["jpg"]
        yield Path(asset_id) / Path(entry["url"]).name, entry


def model_files(asset_id, resolution, extra_maps):
    listing = get_json(f"{API}/files/{asset_id}")
    entry = listing["gltf"][resolution]["gltf"]
    yield Path(asset_id) / Path(entry["url"]).name, entry
    for relative, included in entry.get("include", {}).items():
        yield Path(asset_id) / relative, included
    for map_name in extra_maps:
        if map_name not in listing:
            raise SystemExit(f"{asset_id} has no '{map_name}' map")
        extra = listing[map_name][resolution]["jpg"]
        yield Path(asset_id) / "textures" / Path(extra["url"]).name, extra


def download(relative, entry):
    target = OUT / relative
    if target.exists() and md5_of(target) == entry["md5"]:
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix + ".part")
    request = urllib.request.Request(entry["url"], headers=HEADERS)
    with urllib.request.urlopen(request, timeout=120) as response, open(partial, "wb") as handle:
        for block in iter(lambda: response.read(1 << 20), b""):
            handle.write(block)
    if md5_of(partial) != entry["md5"]:
        partial.unlink()
        raise SystemExit(f"checksum mismatch for {relative}")
    partial.replace(target)
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    manifest = json.loads(MANIFEST.read_text())
    wanted = []
    for asset_id, resolution in manifest["textures"].items():
        wanted += list(texture_files(asset_id, resolution, manifest["texture_maps"]))
    for asset_id, resolution in manifest["models"].items():
        wanted += list(model_files(asset_id, resolution, manifest.get("model_maps", {}).get(asset_id, [])))

    total = sum(entry["size"] for _, entry in wanted)
    print(f"{len(wanted)} files, {total / 1e6:.0f} MB in total")
    if args.dry_run:
        for relative, entry in wanted:
            print(f"  {entry['size'] / 1e6:8.1f} MB  {relative}")
        return

    fetched = 0
    for relative, entry in wanted:
        if download(relative, entry):
            fetched += 1
            print(f"  fetched {relative} ({entry['size'] / 1e6:.1f} MB)", flush=True)
    (OUT / "LICENSE.txt").write_text(
        "Assets in this folder are from Poly Haven (https://polyhaven.com) and are licensed CC0.\n"
        "They are downloaded by Tools/assets/fetch_polyhaven.py; see Tools/assets/polyhaven.json.\n"
    )
    print(f"done: {fetched} downloaded, {len(wanted) - fetched} already present, in {OUT}")


if __name__ == "__main__":
    sys.exit(main())
