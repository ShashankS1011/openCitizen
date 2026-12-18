#!/usr/bin/env python3
"""Pack Poly Haven's CC0 Cheiridopsis atlas at 4096 square for Kharis.

    python3 Tools/assets/prepare_desert_succulent_maps.py --fetch
    python3 Tools/assets/prepare_desert_succulent_maps.py --cache DIR --fetch
    python3 Tools/assets/prepare_desert_succulent_maps.py --cache DIR

The first form discards downloads after use. The last rebuilds offline.
The 1K and 4K glTF files reference byte-identical geometry. Preserve UVs.
Bind D, N and ARM to both imported slots, Alpha to the flower slot only.
Only D is sRGB. N is the original DirectX normal, with no green inversion.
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


ASSET = "cheiridopsis_succulent"
OUTPUT = Path(__file__).resolve().parents[2] / "SourceAssets/generated/desert_succulents/maps"
API = f"https://api.polyhaven.com/files/{ASSET}"
BASE = f"https://dl.polyhaven.org/file/ph-assets/Models/png/4k/{ASSET}/"
MESH_MD5 = "2cebafe46a5d6a949c11e75471d56328"
# Poly Haven file listing, files_hash 982ded4019c28843e7468de66ac90f0406286184.
# API key, filename suffix, bytes, MD5, output channels.
MAPS = {
    "D": ("Diffuse", "diff", 60171181, "224824390d6680501193aa8362d1e59e", ["red", "green", "blue"]),
    "N": ("nor_dx", "nor_dx", 57007499, "3da8bbf6edb0565656af32485c424c14", ["x", "y", "z"]),
    "Alpha": ("Alpha", "alpha", 131092, "fb747c28e58948f3adaebf17499bb62c", ["opacity"]),
    "ARM": ("arm", "arm", 21941224, "5583a337b5d0691af6ba3231a5197f10", ["occlusion", "roughness", "metalness"]),
}


def source_info(tag):
    _, suffix, size, md5, _ = MAPS[tag]
    return dict(url=f"{BASE}{ASSET}_{suffix}_4k.png", size=size, md5=md5)


def check_listing(listing):
    for tag, (key, *_) in MAPS.items():
        live = listing[key]["4k"]["png"]
        if any(live[k] != v for k, v in source_info(tag).items()):
            raise ValueError(f"Poly Haven {key} revision changed. Check the new atlas before updating pins.")
    for size in ("1k", "4k"):
        mesh = listing["gltf"][size]["gltf"]["include"][f"{ASSET}.bin"]
        if mesh["md5"] != MESH_MD5:
            raise ValueError("The atlas was published with different geometry")


def request(url):
    return urlopen(Request(url, headers={"User-Agent": "SpaceGame-DesertAssetQA/1.0"}), timeout=120)


def digest(path, algorithm):
    h = hashlib.new(algorithm)
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def verify(path, info):
    if path.stat().st_size != info["size"] or digest(path, "md5") != info["md5"]:
        raise ValueError(f"Incorrect size or MD5 for {path.name}")
    with path.open("rb") as f:
        header = f.read(26)
    if header[:8] != b"\x89PNG\r\n\x1a\n" or header[24] != 16:
        raise ValueError(f"Expected original 16-bit PNG at {path.name}")


def original(tag, cache, fetch):
    info = source_info(tag)
    path = cache / info["url"].rsplit("/", 1)[-1]
    if path.is_file():
        verify(path, info)
        return path
    if not fetch:
        raise FileNotFoundError(f"{path.name} missing. Use --fetch to download it.")
    cache.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=cache, delete=False) as f:
        temp = Path(f.name)
    try:
        with request(info["url"]) as src, temp.open("wb") as dst:
            for block in iter(lambda: src.read(1 << 20), b""):
                dst.write(block)
        verify(temp, info)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return path


def alpha_codes(source):
    if not source.mode.startswith("I"):
        raise ValueError("Expected integer grayscale opacity")
    values = np.asarray(source, dtype=np.uint32)
    return ((values + 128) // 257).astype(np.uint8)


def extend_petals(rgb, alpha):
    """Fill fully transparent black texels with nearby petal colors for mipmaps.

    Preserve every nonzero opacity pixel. Only trust color from the visible
    side of the 0.35 mask threshold when growing into the transparent margin.
    Work on the small cutout region only. Never wrap to a neighboring edge.
    """
    if rgb.shape != alpha.shape + (3,):
        raise ValueError("Mismatched color and opacity")
    ys, xs = np.nonzero(alpha == 0)
    if len(ys) == 0:
        return 0
    roi = (slice(max(0, ys.min() - 2), ys.max() + 3), slice(max(0, xs.min() - 2), xs.max() + 3))
    tile = rgb[roi].copy()
    holes = alpha[roi] == 0
    valid = alpha[roi] >= 90
    h, w = valid.shape
    while (holes & ~valid).any():
        seed = np.pad(tile * valid[:, :, None], ((1, 1), (1, 1), (0, 0)))
        mask = np.pad(valid, 1)
        total = np.zeros_like(tile, dtype=np.uint16)
        weight = np.zeros_like(valid, dtype=np.uint16)
        for y, x in ((0, 1), (1, 0), (1, 2), (2, 1), (0, 0), (0, 2), (2, 0), (2, 2)):
            total += seed[y:y+h, x:x+w]
            weight += mask[y:y+h, x:x+w]
        edge = (~valid) & (weight > 0)
        if not edge.any():
            raise ValueError("No visible color beside the cutout")
        count = weight[edge, None]
        tile[edge] = (total[edge] + count // 2) // count
        valid[edge] = True
    rgb[roi][holes] = tile[holes]
    return len(ys)


def prepare(inputs, out, size=4096):
    manifest = dict(asset=ASSET, url=f"https://polyhaven.com/a/{ASSET}", api=API,
                    license="CC0", license_url="https://polyhaven.com/license",
                    authors={"James Ray Cock": "modeling", "Jenelle van Heerden": "Photography"},
                    files_hash="982ded4019c28843e7468de66ac90f0406286184", gltf_buffer_md5=MESH_MD5,
                    size=[size, size], source_bit_depth=16, output_bit_depth=8,
                    conversion="RGB high bytes, separate opacity rounded to UNORM8. No resize.",
                    normal="DirectX", mask_clip=.35, maps={})
    with Image.open(inputs["Alpha"]) as source:
        alpha = alpha_codes(source)
    if alpha.shape != (size, size):
        raise ValueError("Incorrect opacity resolution")
    out.mkdir(parents=True, exist_ok=True)
    for tag, (_, _, _, _, channels) in MAPS.items():
        meta = dict(file=f"T_Cheiridopsis_{tag}.png", source=source_info(tag),
                    srgb=tag == "D", channels=channels)
        meta["source"]["sha256"] = digest(inputs[tag], "sha256")
        if tag == "Alpha":
            image = Image.fromarray(alpha)
        else:
            with Image.open(inputs[tag]) as source:
                if source.size != (size, size) or source.mode != ("RGBA" if tag == "D" else "RGB"):
                    raise ValueError(f"Unexpected atlas dimensions or color type in {tag}")
                if tag == "D":
                    # The native diffuse has its own transparency. Check its
                    # registration before discarding it and binding Alpha.
                    mask = np.asarray(source.getchannel("A")).astype(np.int16)
                    if np.max(np.abs(mask - alpha)) > 1:
                        raise ValueError("Diffuse and opacity are not registered")
                    rgb = np.array(source.convert("RGB"))
                    meta["transparent_texels_filled"] = extend_petals(rgb, alpha)
                    image = Image.fromarray(rgb)
                else:
                    image = source.copy()
        # Even linear normals and ARM have sRGB/gamma tags in the source.
        image.info.clear()
        tags = PngImagePlugin.PngInfo()
        if meta["srgb"]:
            tags.add(b"sRGB", b"\x00")
        ranges = image.getextrema()
        meta["ranges_unorm8"] = dict(zip(channels, [ranges] if tag == "Alpha" else ranges))
        dest = out / meta["file"]
        image.save(dest, pnginfo=tags, compress_level=4)
        meta["sha256"] = digest(dest, "sha256")
        manifest["maps"][tag] = meta
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def build(cache, out, fetch):
    if fetch:
        with request(API) as stream:
            check_listing(json.load(stream))
    inputs = {tag: original(tag, cache, fetch) for tag in MAPS}
    return prepare(inputs, out)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fetch", action="store_true", help="Check the official listing and fetch missing PNGs")
    parser.add_argument("--cache", type=Path, help="Optional directory for original PNGs")
    parser.add_argument("--out", type=Path, default=OUTPUT, help="Output directory for maps and manifest")
    args = parser.parse_args()
    if args.cache is None and not args.fetch:
        parser.error("Provide --cache DIR for an offline rebuild or --fetch to download")
    if args.cache is None:
        with TemporaryDirectory() as folder:
            report = build(Path(folder), args.out, True)
    else:
        report = build(args.cache, args.out, args.fetch)
    for entry in report["maps"].values():
        print(entry["file"], entry["ranges_unorm8"])


if __name__ == "__main__":
    main()
