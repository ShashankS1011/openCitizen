#!/usr/bin/env python3
"""Pack the seven existing generic planet layers from 4K Poly Haven PNGs.

    python3 Tools/assets/prepare_ground_foundation.py --fetch --out /path/to/ground_foundation

Downloads are temporary per layer unless --source DIR is provided as a
persistent cache. Offline builds omit --fetch and use DIR/<asset>/<file>.
Use --layers Rock Forest to build a subset in a separate output folder.

D is sRGB albedo. N is linear DirectX RGB. A is linear occlusion, roughness,
metalness and displacement in RGBA. Keep the alpha channel on import.
Pillow keeps the high byte for 16-bit RGB. Height is rounded from original
16-bit samples to UNORM8. Nothing is resized, sharpened or tone-mapped.
The tile width comes from Poly Haven. Vertical scale is a fitted slope
estimate per metre of tiling, since physical depth isn't supplied by the API.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep
from urllib.request import Request, urlopen
import zlib

import numpy as np
from PIL import Image, PngImagePlugin


EDGE = 4096
CDN = "https://dl.polyhaven.org/file/ph-assets/Textures/png/4k"
# Reproducible snapshots of https://api.polyhaven.com/{info,files}/<asset>
# Physical spans converted from mm. File pins are byte count and API MD5.
LAYERS = {
    "Grass": dict(asset="leafy_grass", width_m=2.0,
        authors="Charlotte Baglioni",
        files_hash="90fd49a21ddface404d32d9956c3a9f3ca8e0679", pins={
            "diff": (94179091, "c9c71ee1d31dae486579b52586d6f4a7"),
            "nor_dx": (96793906, "1f981463ca502d043495df5d5ee6195c"),
            "arm": (69528793, "77b521cca2370aa35c7fc10e135212b9"),
            "disp": (26063196, "d022cc706990988638bee6b415dfdd29"),
        }),
    "Forest": dict(asset="forrest_ground_01", width_m=2.0,
        authors="Rob Tuytel",
        files_hash="ea3ef3539e362d9a9ffa409ecd467d08028569d5", pins={
            "diff": (102458993, "461ee9fc5d12681a9988799a7eb2be31"),
            "nor_dx": (105712589, "99c17054c893b0aca0f1f42d3355e86b"),
            "arm": (70592350, "a03aa4bdca64bf5802a70788910bd149"),
            "disp": (30662979, "7afe6147ca3d58ca1549f93c88f8272b"),
        }),
    "Rock": dict(asset="rock_face_03", width_m=2.7,
        authors="Dario Barresi (Photography), Rico Cilliers (Processing)",
        files_hash="d48f9ea2b7ecd038fa76a01c54309b8aa1e80d1e", pins={
            "diff": (90915846, "155b364af2360cefcdc37a1063d135c5"),
            "nor_dx": (90743081, "15189bff3636de58c5a244adf4750a4d"),
            "arm": (69118319, "86d2d30e2edafe17e6f56dcb5d4bd7ea"),
            "disp": (21772279, "95aee779596494f8cf578575530314ed"),
        }),
    "Sand": dict(asset="sand_01", width_m=1.5,
        authors="Rob Tuytel",
        files_hash="0b3004ecd3c542250173e2c28add16fb37539352", pins={
            "diff": (99094006, "5c167bb4f9e36bed9c1eea61a78acc7f"),
            "nor_dx": (84000409, "8cf9f96cc50748aa8d51f30d19cee935"),
            "arm": (57638304, "ca28821e17717b61f0c5807e4e74adec"),
            "disp": (25915371, "bf7a9af34cfa7f373127aa09d35efef8"),
        }),
    "Snow": dict(asset="snow_02", width_m=2.0,
        authors="Rob Tuytel",
        files_hash="a4bb49360f8e164e74ee396b76ac33c96d6282b7", pins={
            "diff": (19466528, "632de7b81f5e2ac74e71387581218b88"),
            "nor_dx": (34241953, "7db2855e0120720315b2c30e40983d7c"),
            "arm": (19216608, "ef3d987786ede027705423a60fdabed1"),
            "disp": (27710127, "7bd72e70e2f4a6f8acc49cbfaf3021e8"),
        }),
    "Dry": dict(asset="withered_grass", width_m=2.0,
        authors="Charlotte Baglioni",
        files_hash="eb88811d5af353e86750f73f412bf5aea3f7c8ab", pins={
            "diff": (94988424, "af8839b15bc34fd4327d5ca06cbcaf44"),
            "nor_dx": (97377784, "378511545c846e060559235091d24550"),
            "arm": (73679910, "0466ed3e345b9a9d86b1f62c679806b1"),
            "disp": (27779703, "60e11db37a039fa7f6f425fff6aa3181"),
        }),
    "Bare": dict(asset="mud_cracked_dry_03", width_m=1.5,
        authors="Dario Barresi (Processing), Dimitrios Savva (Photography)",
        files_hash="3dcebae7dd9269b3dc5b8b32261f319e8881c161", pins={
            "diff": (91713732, "8dd1d098a16afa7e4ed0ef5fa73165a5"),
            "nor_dx": (38789796, "042d0bcf66da76fc0cd589e79645c38e"),
            "arm": (67983591, "07f7319991a9650b36852087bfb3a70f"),
            "disp": (24381158, "b6bc3cf070aa3c6e50a79c007e70e205"),
        }),
}


def verify(path, pin):
    size, md5 = pin
    check = hashlib.md5(usedforsecurity=False)
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            check.update(block)
            digest.update(block)
    if path.stat().st_size != size or check.hexdigest() != md5:
        raise ValueError(f"Source does not match the pinned Poly Haven file {path}")
    return digest.hexdigest()


def original(root, asset, kind, pin, fetch):
    filename = f"{asset}_{kind}_4k.png"
    path = root / asset / filename
    if path.exists():
        return path, verify(path, pin)
    if not fetch:
        raise FileNotFoundError(f"Missing {path}. Supply the original or use --fetch.")
    path.parent.mkdir(parents=True, exist_ok=True)
    req = Request(f"{CDN}/{asset}/{filename}", headers={"User-Agent": "ArdenGame-GroundFoundation/1.0"})
    with TemporaryDirectory(dir=path.parent) as scratch:
        tmp = Path(scratch) / filename
        for attempt in range(3):
            try:
                with urlopen(req, timeout=120) as response, tmp.open("wb") as stream:
                    for block in iter(lambda: response.read(1 << 20), b""):
                        stream.write(block)
                break
            except OSError:
                if attempt == 2:
                    raise
                sleep(2 ** attempt)
        sha = verify(tmp, pin)
        tmp.replace(path)
    return path, sha


def displacement(path):
    """Decode the 16-bit luminance, including the LA16 originals.

    Pillow normally drops the low byte of LA16. Both LA16 and RGBA8 use
    four bytes per pixel and identical PNG scanline filters. Interpret the
    bytes as four channels in memory so Pillow decodes both height bytes.
    The source file, compressed pixels and any alpha bytes stay unchanged.
    """
    with path.open("rb") as stream:
        header = stream.read(33)
    if header[:8] != b"\x89PNG\r\n\x1a\n" or header[24:26] not in (b"\x10\x00", b"\x10\x04"):
        raise ValueError(f"Expected a 16-bit grayscale PNG at {path}")
    if header[25] == 0:
        with Image.open(path) as source:
            return np.asarray(source, dtype=np.uint16)
    raw = bytearray(path.read_bytes())
    raw[24:26] = b"\x08\x06"
    raw[29:33] = zlib.crc32(raw[12:29]).to_bytes(4, "big")
    with Image.open(io.BytesIO(raw)) as source:
        codes = np.asarray(source)
        return (codes[:, :, 0].astype(np.uint16) << 8) | codes[:, :, 1]


def linear_mean(rgb):
    """Measure the actual sRGB derivative in linear space, channel by channel."""
    bins = np.asarray(rgb.histogram()).reshape(3, 256)
    x = np.arange(256) / 255.
    lut = np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
    return np.round(bins @ lut / (rgb.width * rgb.height), 7).tolist()


def profile(normal, height):
    """Check DirectX signs and fit the normals to the measured height gradients."""
    dim = min(512, normal.width, normal.height)
    resize = Image.Resampling.LANCZOS
    n = np.asarray(normal.resize((dim, dim), resize), np.float32) / 127.5 - 1.
    h = Image.fromarray(height.astype(np.float32) / 65535.).resize((dim, dim), resize)
    dy, dx = np.gradient(np.asarray(h) * dim)
    nx, ny = (-n[:, :, :2] / np.maximum(n[:, :, 2:3], .35)).transpose(2, 0, 1)
    agreement = []
    for a, b in ((dx, nx), (dy, ny)):
        if a.std() < 1.e-7 or b.std() < 1.e-7:
            raise ValueError("Missing displacement or normal gradients")
        agreement.append(round(float(np.corrcoef(a.ravel(), b.ravel())[0, 1]), 5))
    if min(agreement) <= .18:
        raise ValueError(f"Mismatch between height and DirectX normal {agreement}")
    scale = float(np.mean(dx * nx + dy * ny) / np.mean(dx * dx + dy * dy))
    if not 0. < scale < 1.:
        raise ValueError(f"Unexpected displacement scale {scale}")
    p01, median, p99 = np.percentile(height, [1, 50, 99]) / 65535.
    return dict(datum=round(float(median), 6), scale_per_m=round(scale, 7),
                normal_agreement=agreement, height_p01=round(float(p01), 6),
                height_p99=round(float(p99), 6))


def prepare(layer, paths, output, edge=EDGE):
    height = displacement(paths["disp"])
    if height.shape != (edge, edge):
        raise ValueError(f"Wrong displacement size for {layer}")
    row = dict(size_px=[edge, edge], resolution=edge, files={})
    for kind, tag in (("diff", "D"), ("nor_dx", "N"), ("arm", "A")):
        with Image.open(paths[kind]) as src:
            if src.format != "PNG" or src.size != (edge, edge) or src.mode not in ("RGB", "RGBA"):
                raise ValueError(f"Wrong source format or size for {paths[kind]}")
            rgb = src.convert("RGB")
        rgb.info.clear()
        tags = PngImagePlugin.PngInfo()
        if tag == "D":
            tags.add(b"sRGB", b"\x00")
            row["mean_linear"] = linear_mean(rgb)
        elif tag == "N":
            row.update(profile(rgb, height))
        else:
            alpha = ((height.astype(np.uint32) + 128) // 257).astype(np.uint8)
            rgb.putalpha(Image.fromarray(alpha))
        name = f"T_{layer}_{tag}.png"
        rgb.save(output / name, pnginfo=tags, compress_level=3)
        row["files"][tag] = name
    return row


def build(layers, output, source=None, fetch=False):
    output.mkdir(parents=True, exist_ok=True)
    manifest = dict(license="CC0-1.0", license_url="https://polyhaven.com/license", layers={})
    # Publish only after every requested layer has passed validation.
    with TemporaryDirectory(dir=output) as stage:
        stage = Path(stage)
        for layer in layers:
            spec = LAYERS[layer]
            asset = spec["asset"]
            with TemporaryDirectory(dir=stage) as tmp:
                paths, hashes = {}, {}
                for kind, pin in spec["pins"].items():
                    paths[kind], hashes[kind] = original(source or Path(tmp), asset, kind, pin, fetch)
                row = prepare(layer, paths, stage)
                row.update(asset=asset, width_m=spec["width_m"], authors=spec["authors"],
                           files_hash=spec["files_hash"], source_sha256=hashes,
                           source_url=f"https://polyhaven.com/a/{asset}")
            manifest["layers"][layer] = row
            print(layer, row["mean_linear"], row["datum"], row["scale_per_m"], flush=True)
        index = stage / "manifest.json"
        index.write_text(json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n")
        for path in stage.glob("*.png"):
            path.replace(output / path.name)
        index.replace(output / index.name)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Derivative folder")
    parser.add_argument("--source", type=Path, help="Optional cache of verified 4K PNG originals")
    parser.add_argument("--fetch", action="store_true", help="Download missing originals")
    parser.add_argument("--layers", nargs="+", choices=LAYERS, default=list(LAYERS))
    args = parser.parse_args()
    if not args.fetch and args.source is None:
        parser.error("Use --source for an offline build or --fetch to download originals")
    build(args.layers, args.out, args.source, args.fetch)


if __name__ == "__main__":
    main()
