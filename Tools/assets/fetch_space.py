#!/usr/bin/env python3
"""Downloads the star map and sun textures listed below into SourceAssets/space.

    python3 Tools/assets/fetch_space.py            # fetch anything missing
    python3 Tools/assets/fetch_space.py --dry-run  # list files and sizes only

The star maps are NASA SVS "Deep Star Maps 2020" (public domain, credit requested) and the sun maps
are from Solar System Scope (CC BY 4.0); see SourceAssets/space/SOURCES.md for attribution. Files are
verified against the sha256 recorded here and are skipped when already present, so the script is safe
to rerun. Standard library only.

starmap_8k.png and starmap_4k.png in the same folder are derived from the EXR files with Blender and
are not downloaded; SOURCES.md describes how they were made.
"""

import argparse
import hashlib
import sys
import urllib.request
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
OUT = PROJECT / "SourceAssets" / "space"
HEADERS = {"User-Agent": "space-game-tools"}

SVS = "https://svs.gsfc.nasa.gov/vis/a000000/a004800/a004851"
SCOPE = "https://www.solarsystemscope.com/textures/download"

# name, url, size in bytes, sha256
FILES = [
    ("starmap_2020_8k.exr", f"{SVS}/starmap_2020_8k.exr", 130530278,
     "dc6c4f413e85707a29a25a9451148154554ecca2c996f84fa8f47b65ef9ff7c4"),
    ("starmap_2020_4k.exr", f"{SVS}/starmap_2020_4k.exr", 35997085,
     "69b841cd048c2ef35543eb1c5819b322530e78aa4b0cab97ec1de3ef56a4ddcd"),
    ("milkyway_2020_8k.exr", f"{SVS}/milkyway_2020_8k.exr", 137307727,
     "361d1961647af073b3b3e4aea4fca85f15b3c9d915e0c8c4befb02520dadd10a"),
    ("hiptyc_2020_8k.exr", f"{SVS}/hiptyc_2020_8k.exr", 50588860,
     "b8ba8adb3ebe8a7d5331bc2aa2fbb930666c993d71da7d831a869c2b2074cd7f"),
    ("8k_sun.jpg", f"{SCOPE}/8k_sun.jpg", 3696361,
     "f22b1cfb306ddce72a7e3b628668a0175b745038ce6268557cb2f7f1bdf98b9d"),
    ("2k_sun.jpg", f"{SCOPE}/2k_sun.jpg", 822427,
     "ff0f076ba65e03b5ab518451bc96699325be38e3ccbdd5869ee1c00f3a0c8816"),
    # The other bodies of the system (Solar System Scope, CC BY 4.0).
    ("8k_jupiter.jpg", f"{SCOPE}/8k_jupiter.jpg", 3080980,
     "0bd844bf20822c4e3e80882b077859833c0dac44c7e4e1e0cd63d1b1b6d43085"),
    ("8k_saturn_ring_alpha.png", f"{SCOPE}/8k_saturn_ring_alpha.png", 64790,
     "f1f826933c9ff87d64ecf0518d6256b8ed990b003722794f67e96e3d2b876ae4"),
    ("4k_ceres_fictional.jpg", f"{SCOPE}/4k_ceres_fictional.jpg", 5345847,
     "e4452a4f84830a30d7a9b8be1b59c5a568e0aae8ed6ba5ebb7be0c3f672e7553"),
    ("4k_makemake_fictional.jpg", f"{SCOPE}/4k_makemake_fictional.jpg", 3631372,
     "d94c950da2614aa643f88db24437d706c1e3975aa38f7943620141f14301625c"),
]


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def download(name, url, checksum):
    target = OUT / name
    if target.exists() and sha256_of(target) == checksum:
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix + ".part")
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=120) as response, open(partial, "wb") as handle:
        for block in iter(lambda: response.read(1 << 20), b""):
            handle.write(block)
    if sha256_of(partial) != checksum:
        partial.unlink()
        raise SystemExit(f"checksum mismatch for {name}: the file at {url} has changed or is not an image")
    partial.replace(target)
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    total = sum(size for _, _, size, _ in FILES)
    print(f"{len(FILES)} files, {total / 1e6:.0f} MB in total")
    if args.dry_run:
        for name, url, size, _ in FILES:
            print(f"  {size / 1e6:8.1f} MB  {name}  <- {url}")
        return

    fetched = 0
    for name, url, size, checksum in FILES:
        if download(name, url, checksum):
            fetched += 1
            print(f"  fetched {name} ({size / 1e6:.1f} MB)", flush=True)
    print(f"done: {fetched} downloaded, {len(FILES) - fetched} already present, in {OUT}")


if __name__ == "__main__":
    sys.exit(main())
