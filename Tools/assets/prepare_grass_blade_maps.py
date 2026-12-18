#!/usr/bin/env python3
"""Pack Poly Haven's CC0 grass_medium_01 atlas for the original blade UVs.

    python3 Tools/assets/prepare_grass_blade_maps.py --fetch
    python3 Tools/assets/prepare_grass_blade_maps.py --cache path/to/4k/pngs

The independent opacity texture matches the original grass cut-out. The
embedded opacity of the diffuse PNGs is different and is used only to
identify their unreliable transparent margins. Keep the wet and dry
pigment scans in register. Store the separate linear mask in D.a.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from urllib.request import Request, urlopen

import numpy as np
from PIL import Image, PngImagePlugin
from scipy.ndimage import distance_transform_edt


ROOT = Path(__file__).resolve().parents[2]
ASSET = "grass_medium_01"
API = f"https://api.polyhaven.com/files/{ASSET}"
OUTPUT = ROOT / "SourceAssets/generated/grass_blades/maps"
BASE = f"https://dl.polyhaven.org/file/ph-assets/Models/png/4k/{ASSET}/"
MESH_MD5 = "e0527a0561c2dae5b7b5c1b478d8c6bf"
# Source order, filename suffix, bytes, hash from the CC0 publisher, depth.
FILES = {
    "Diffuse": ("diff", 20022916, "d0e9da962049049fd531092a93b57988", 16),
    "dry_diff": ("dry_diff", 19119649, "72d14f72a8586248bb1848b642c6b008", 16),
    "Alpha": ("alpha", 3285653, "a83fcb099bafefd89c552d4f0e84dbdc", 16),
    "nor_dx": ("nor_dx", 36533976, "3fa08408cbd28bfce9c90b523a30a976", 16),
    "arm": ("arm", 7179995, "ff7f899bac689b7dd3a246e7f6594c8b", 8),
}


def original(key):
    suffix, count, md5, depth = FILES[key]
    return dict(url=f"{BASE}{ASSET}_{suffix}_4k.png", size=count, md5=md5, depth=depth)


def check_listing(data):
    for key in FILES:
        row = data[key]["4k"]["png"]
        if any(row[k] != original(key)[k] for k in ("url", "size", "md5")):
            raise ValueError("Check the new atlas revision for " + key)
    for resolution in ("1k", "4k"):
        if data["gltf"][resolution]["gltf"]["include"][ASSET+".bin"]["md5"] != MESH_MD5:
            raise ValueError("Source geometry or UVs changed")


def request(url):
    return urlopen(Request(url, headers={"User-Agent": "SpaceGame-GrassAssetQA/1.0"}), timeout=120)


def verify(path, info):
    if path.stat().st_size != info["size"]:
        raise ValueError("Incomplete texture " + path.name)
    data = path.read_bytes()
    if hashlib.md5(data).hexdigest() != info["md5"] or data[24] != info["depth"]:
        raise ValueError("Invalid texture " + path.name)
    return hashlib.sha256(data).hexdigest()


def sources(cache, fetch):
    if fetch:
        with request(API) as stream:
            check_listing(json.load(stream))
    pins, paths = {}, {}
    for key in FILES:
        info = original(key)
        path = cache / info["url"].rsplit("/", 1)[1]
        if not path.is_file() and fetch:
            cache.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=cache, delete=False) as tmp:
                scratch = Path(tmp.name)
            try:
                with request(info["url"]) as src, scratch.open("wb") as dst:
                    for part in iter(lambda: src.read(1 << 20), b""):
                        dst.write(part)
                verify(scratch, info)
                scratch.replace(path)
            finally:
                scratch.unlink(missing_ok=True)
        info["sha256"] = verify(path, info)
        pins[key], paths[key] = info, path
    return pins, paths


def mask_codes(src):
    if not src.mode.startswith("I"):
        raise ValueError("Expected integer grayscale opacity")
    return ((np.asarray(src, dtype=np.uint32) + 128) // 257).astype(np.uint8)


def color_margin(alpha):
    """Use closest credible pigment for color dilation. Never wrap across UV seams."""
    # Halo pixels in the PNG's transparent margin can be pure white.
    # Copy from the blade at its visible side before generating mips.
    fringe = alpha < 90
    if fringe.all():
        raise ValueError("No visible blades")
    return distance_transform_edt(fringe, return_distances=False, return_indices=True)


def extend_color(src, guide, nearest):
    if src.shape != (*guide.shape, 4) or not np.array_equal(src[..., 3], guide):
        raise ValueError("Green and dry scans not registered")
    color = src[..., :3].copy()
    # Only texels outside the diffuse's own cutout may change.
    for y in range(0, len(color), 128):
        band = slice(y, y+128)
        holes = guide[band] < 90
        color[band][holes] = src[nearest[0, band][holes], nearest[1, band][holes], :3]
    return color


def compare_mask(alpha, reference):
    if alpha.shape != (reference.height * 4, reference.width * 4):
        raise ValueError("Grass UV size changed")
    reduced = alpha.reshape(reference.height, 4, reference.width, 4).mean(axis=(1, 3))
    active = reduced >= 89.25
    old = np.asarray(reference.convert("L")) >= 90
    intersection = np.count_nonzero(active & old)
    overlap = intersection / max(1, np.count_nonzero(active | old))
    if overlap < .99:
        raise ValueError(f"Cutout misregistered at 1K ({overlap:.6f})")
    return overlap


def save(out, suffix, img, channels, gamma):
    img.info.clear()
    tags = PngImagePlugin.PngInfo()
    if gamma:
        tags.add(b"sRGB", b"\x00")
    path = out / f"T_GrassBlades_{suffix}.png"
    img.save(path, pnginfo=tags, compress_level=4)
    return dict(file=path.name, channels=channels, size=list(img.size), srgb=gamma,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def build(cache, out, fetch=False):
    inputs, paths = sources(cache, fetch)
    source = ROOT / "SourceAssets/polyhaven" / ASSET
    if hashlib.md5((source / (ASSET+".bin")).read_bytes()).hexdigest() != MESH_MD5:
        raise ValueError("The installed blade mesh does not match the 4K UVs")
    out.mkdir(exist_ok=True, parents=True)
    with Image.open(paths["Alpha"]) as image:
        alpha = mask_codes(image)
    with Image.open(source / "textures" / f"{ASSET}_alpha_1k.jpg") as image:
        overlap = compare_mask(alpha, image)
    if alpha.shape != (4096, 4096):
        raise ValueError("Unexpected mask size")
    maps = {}
    with Image.open(paths["Diffuse"]) as image:
        guide = np.asarray(image.getchannel("A")).copy()
    nearest = color_margin(guide)
    for key, tag in (("Diffuse", "D"), ("dry_diff", "Dry")):
        with Image.open(paths[key]) as image:
            rgb = extend_color(np.asarray(image), guide, nearest)
        image = Image.fromarray(rgb)
        channels = ["red", "green", "blue"]
        if tag == "D":
            image.putalpha(Image.fromarray(alpha))
            channels.append("linear_opacity")
        maps[tag] = save(out, tag, image, channels, True)
    del nearest, guide, alpha, image, rgb
    for key, tag, channels in (("nor_dx", "N", ["x", "y", "z"]),
                               ("arm", "ARM", ["occlusion", "roughness", "metalness"])):
        with Image.open(paths[key]) as image:
            if image.mode != "RGB" or image.size != (4096, 4096):
                raise ValueError("Unexpected atlas dimensions for " + key)
            maps[tag] = save(out, tag, image, channels, False)
    result = dict(asset=ASSET, url=f"https://polyhaven.com/a/{ASSET}", license="CC0",
                  license_url="https://polyhaven.com/license",
                  authors={"Rob Tuytel": "Photography", "Rico Cilliers": "Modeling"},
                  files_hash="3566804217f7a9f53740e97bea507f573795af61", mesh_md5=MESH_MD5,
                  source=inputs, normal="DirectX", cutout=.35, coverage_iou_1k=round(overlap, 7),
                  output_bit_depth=8, maps=maps)
    (out / "manifest.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--out", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if not args.cache and not args.fetch:
        parser.error("Choose --cache or --fetch")
    with TemporaryDirectory() as scratch:
        report = build(args.cache or Path(scratch), args.out, args.fetch)
    print("4K maps verified", list(report["maps"]), "coverage IoU", report["coverage_iou_1k"])


if __name__ == "__main__":
    main()
