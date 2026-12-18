#!/usr/bin/env python3
"""Prepare Arden's Ganges River Pebbles material from the original 4K PNGs.

    python3 Tools/assets/prepare_river_pebbles.py --fetch

Omit --fetch for an entirely local rebuild. Amal Kumar's scan is CC0.
https://polyhaven.com/a/ganges_river_pebbles
https://polyhaven.com/license
https://api.polyhaven.com/files/ganges_river_pebbles
https://api.polyhaven.com/info/ganges_river_pebbles

The API files_hash is 304428504a6db1d8ccb1e164f7bce3686086375f. The per-file
SHA-256 pins below were calculated after verifying the API sizes and MD5s.
The originals cover 2.16 m square. Linear height has median .461601 and
1st/99th percentiles .233173/.873426. The DX normal slopes at 4–8 mm
spacing suggest ~.070 m per full height unit at that width, or ~.049 m
at 1.50 m. This is a shading calibration, not a vertical survey.

Derivatives retain the original pixels, UV phase and orientation. For RGB
channels Pillow keeps the high byte of each 16-bit sample. Only D is sRGB.
N is linear DirectX RGB with no green flip. ARMH is linear AO, roughness,
metalness, height. Its alpha is the original 16-bit displacement rounded
to UNORM8, without gamma conversion, range stretching or inversion.
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen

import numpy as np
from PIL import Image, PngImagePlugin


ASSETS = Path(__file__).resolve().parents[2] / "SourceAssets"
SCAN = "ganges_river_pebbles"
SOURCE = ASSETS / "polyhaven" / SCAN
OUTPUT = ASSETS / "generated" / "river_pebbles"
URL = f"https://dl.polyhaven.org/file/ph-assets/Textures/png/4k/{SCAN}/"
SHA256 = {
    "diff": "e4752db8582ea57492ac8e76374ad099916f301b870e3a5e014e7223a6656c38",
    "nor_dx": "472a5a1724c07129ff8857f3fc56c8ca020c278f7a27f8fa779c5f3d6081e138",
    "arm": "d19309bdcb1bcebe592bb58bf3a9924fc1e46dcef35c1368ed25ea5f258bf8a7",
    "disp": "c9e459d4d403841322638d797caa6d9030811dc30859b0366654f940be93d6a7",
}


def verify(path, expected):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    if digest.hexdigest() != expected:
        raise ValueError(f"Unexpected SHA-256 for {path}, expected {expected}")


def original(kind, fetch=False):
    path = SOURCE / f"{SCAN}_{kind}_4k.png"
    if path.exists():
        verify(path, SHA256[kind])
        return path
    if not fetch:
        raise FileNotFoundError(f"Missing {path}. Run with --fetch to download it.")
    SOURCE.mkdir(parents=True, exist_ok=True)
    request = Request(URL + path.name, headers={"User-Agent": "ArdenGame-RiverPebbles/1.0"})
    with NamedTemporaryFile(dir=SOURCE, delete=False) as temp:
        part = Path(temp.name)
    try:
        with urlopen(request, timeout=90) as response, part.open("wb") as stream:
            for block in iter(lambda: response.read(1 << 20), b""):
                stream.write(block)
        verify(part, SHA256[kind])
        part.replace(path)
    finally:
        part.unlink(missing_ok=True)
    return path


def pack_height(arm, displacement):
    if arm.mode != "RGB" or not displacement.mode.startswith("I") or arm.size != displacement.size:
        raise ValueError("Expected aligned RGB masks and an integer grayscale height map")
    # Add in 32 bits so white rounds to 255, including samples above 65407.
    values = np.asarray(displacement, dtype=np.uint32)
    height = Image.fromarray(((values + 128) // 257).astype(np.uint8))
    return Image.merge("RGBA", (*arm.split(), height))


def prepare(inputs, output):
    output.mkdir(parents=True, exist_ok=True)
    for kind, suffix in (("diff", "D"), ("nor_dx", "N"), ("arm", "ARMH")):
        with Image.open(inputs[kind]) as source:
            image = source.convert("RGB")
        if kind == "arm":
            with Image.open(inputs["disp"]) as height:
                image = pack_height(image, height)
        # Source data PNGs can carry color tags even on linear channels.
        image.info.clear()
        tags = PngImagePlugin.PngInfo()
        if kind == "diff":
            tags.add(b"sRGB", b"\x00")
        image.save(output / f"T_Ganges_{suffix}.png", pnginfo=tags, compress_level=3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Download missing pinned CC0 originals")
    args = parser.parse_args()
    inputs = {kind: original(kind, args.fetch) for kind in SHA256}
    prepare(inputs, OUTPUT)
    print(f"Wrote 4096² Ganges D, N and ARMH to {OUTPUT}")


if __name__ == "__main__":
    main()
