#!/usr/bin/env python3
"""Calibrate scans for the terrain shader from the project's staged data.

Each linear packed texture stores occlusion, roughness, metalness, and raw
height in RGBA. Height has its own BC3 alpha block. Default builds keep each
source's native pixel grid, including rectangular scans. An explicit --size
requests the original square override. Per-record size_px is [width, height]
and resolution is the longest edge for texture import and shader mip selection.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "SourceAssets/generated/surface_scans"
INVENTORY = ROOT / "Content/Data/Planets/megascans_staged_inventory.json"
CALIBRATION = ROOT / "Content/Data/Planets/surface_scales.json"
SIZES = (512, 1024, 2048, 4096)


def pixels(size):
    return (size, size) if isinstance(size, int) else tuple(size)


def native_size(paths):
    """Use the finest common pixel grid without enlarging any packed map."""
    sizes = []
    for path in paths:
        with Image.open(path) as image:
            sizes.append(image.size)
    width, height = min(sizes)
    if any(w * height != h * width for w, h in sizes):
        raise ValueError(f"Mismatched scan aspect ratios {sizes}")
    return width, height


def probe_size(native, edge):
    scale = min(1., edge / max(native))
    return tuple(max(1, round(n * scale)) for n in native)


def channel(path, size, band=0):
    with Image.open(path) as image:
        src = image.getchannel(band) if len(image.getbands()) > 1 else image
        scale = 65535. if src.mode.startswith('I') else 255.
        if src.size != pixels(size):
            src = src.convert('F').resize(pixels(size), Image.Resampling.LANCZOS)
        return np.asarray(src, np.float32) / scale


def slope_correlation(normal_path, height_path, size=512):
    # Rows increase with the projected V coordinate. A DirectX normal pointing
    # down the gradient of a height field must correlate in both coordinates.
    with Image.open(normal_path) as image:
        n = np.asarray(image.convert('RGB').resize(pixels(size), Image.Resampling.LANCZOS), np.float32)
    n = n / 127.5 - 1.
    actual = -n[:, :, :2] / np.maximum(.35, n[:, :, 2:3])
    dv, du = np.gradient(channel(height_path, size))
    return [float(np.corrcoef(actual[:, :, k].ravel(), v.ravel())[0, 1]) for k, v in enumerate((du, dv))]


def cross_slope(normal_path, size=1024):
    # For a gradient field the two mixed derivatives are equal. Use this
    # independent convention test only for maps that have no matching height.
    with Image.open(normal_path) as image:
        n = np.asarray(image.convert("RGB").resize(pixels(size), Image.Resampling.BICUBIC), np.float32)
    n = n / 127.5 - 1.
    xy = n[:, :, :2] / np.maximum(.32, n[:, :, 2:3])
    return float(np.corrcoef(np.gradient(xy[:, :, 0], axis=0).ravel(),
                            np.gradient(xy[:, :, 1], axis=1).ravel())[0, 1])


def quantize(x):
    return np.round(np.clip(x, 0., 1.) * 255.).astype(np.uint8)


def combine(ao, rough, metal, cavity, height):
    # Cavity is a shorter-range signal than the sky-visibility term in AO.
    shade = np.clip(ao, 0., 1.) * (.74 + .26 * np.clip(cavity, 0., 1.))
    return np.dstack([quantize(v) for v in (shade, rough, metal, height)])


def dimensions(folder):
    """Return physical U, V and vertical displacement scale in metres."""
    files = [f for f in folder.glob('*.json') if not f.name.startswith('.')]
    if len(files) != 1:
        raise ValueError(f"Expected one scan description in {folder}")
    meta = json.loads(files[0].read_text())
    dims = meta.get("physicalSize") or next((x.get("physicalSize") for x in meta.get("maps", [])
                                              if x.get("physicalSize")), None)
    width, height = (map(float, dims.split("x")) if dims else (0., 0.))
    return width, height, float(meta.get('displacementScale', 0.)) * .01


def write_calibration(rows, file):
    # Unreal reads this small table even when the art sources are not installed.
    entries = {}
    for r in rows.values():
        if r["kind"] != "surfaces":
            continue
        row = {"width": r["width_m"], "range": r["scale_m"], "datum": r["datum"],
               "path": r["folder"]+"/"+r["texture"], "resolution": r["resolution"],
               "size_px": r["size_px"]}
        if r["height_m"] != r["width_m"]:
            row["height"] = r["height_m"]
        entries[r["texture"]+"_BC"] = row
    file.write_text(json.dumps(entries, indent=2, sort_keys=True, allow_nan=False)+"\n")


def generate(asset, size, out, check):
    maps = {key: ROOT / file for key, file in asset["texture_maps"].items()
            if isinstance(file, str) and file}
    key = asset["asset_id"]
    stem = "T_" + "".join(v.capitalize() for v in key.split("_"))
    pack = stem + "_ORM.png"
    info = {"id": key, "kind": asset["category"], "texture": stem}
    target = asset["planned_ue_path"].split('.')[0].rsplit('/', 1)[0] + '/Textures'
    info["folder"] = target
    source = maps.get("displacement") or maps.get("bump")
    inputs = [maps["orm"]] if "orm" in maps else [maps[k] for k in ("ao", "roughness", "cavity")]
    native = native_size(inputs + ([source] if source else []))
    size = pixels(size) if size is not None else native
    info.update(size_px=size, resolution=max(size))
    # The flip decision needs a sign, not a 4K normal field. Only repeat
    # at native resolution when a coarse probe cannot resolve that sign.
    probe = probe_size(native, 512 if source else 1024)
    if source:
        signs = slope_correlation(maps['normal'], source, probe)
        if probe != native and not (signs[0] > .18 and abs(signs[1]) > .18):
            probe = native
            signs = slope_correlation(maps['normal'], source, probe)
        info["slope"] = [round(x, 4) for x in signs]
        info["flip_green"] = bool(signs[0] > .18 and signs[1] < -.18)
    else:
        sign = cross_slope(maps["normal"], probe)
        if probe != native and not abs(sign) > .25:
            probe = native
            sign = cross_slope(maps["normal"], probe)
        info["cross_slope"] = round(sign, 4)
        info["flip_green"] = info["cross_slope"] < -.25
    info["slope_size_px"] = probe
    width, height, scale = dimensions(ROOT / asset['staged_dir'])
    info.update(width_m=width, height_m=height)
    if not source:
        scale = 0.
    if "displacement" not in maps and source:
        scale = min(scale, .026 * width)
    info["scale_m"] = round(scale, 7)
    info["source"] = "displacement" if "displacement" in maps else "bump" if source else "none"
    if check:
        return info
    if "orm" in maps:
        with Image.open(maps["orm"]) as rgb:
            values = np.asarray(rgb.convert("RGB").resize(size, Image.Resampling.LANCZOS),
                                np.float32) / 255.
        ao, rough, metal = [values[:, :, i] for i in range(3)]
        cavity = 1.
    else:
        ao = channel(maps["ao"], size)
        rough = channel(maps["roughness"], size)
        cavity = channel(maps["cavity"], size)
        metal = np.zeros_like(ao)
    signed_height = channel(source, size) if source else np.full_like(ao, .5)
    info["datum"] = round(float(np.median(signed_height)), 6)
    values = combine(ao, rough, metal, cavity, signed_height)
    if scale:
        info["height_span_98pct_mm"] = round(float(np.diff(np.percentile(
            values[:, :, 3], [1, 99]))[0] * scale * 1000 / 255), 3)
    info["clamped"] = round(float(np.mean((signed_height < 0) | (signed_height > 1))), 5)
    info["packed"] = pack
    Image.fromarray(values).save(out / pack, compress_level=2)
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, choices=SIZES, help="Force a square pack instead of native dimensions")
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--check", action="store_true", help="Measure signs without writing assets")
    args = parser.parse_args()
    if not args.check:
        args.out.mkdir(parents=True, exist_ok=True)
    rows = {}
    for a in json.loads(INVENTORY.read_text())["assets"]:
        if a["category"] in ("surfaces", "cloth"):
            info = generate(a, args.size, args.out, args.check)
            rows[info["id"]] = info
            print(info["id"], info["size_px"], info.get("slope"), info.get("height_span_98pct_mm"),
                  info.get("clamped"), flush=True)
    if not args.check:
        write_calibration(rows, CALIBRATION if args.out == OUT else args.out / "surface_scales.json")
        largest = max(info["resolution"] for info in rows.values())
        (args.out / "manifest.json").write_text(
            json.dumps(dict(resolution=largest, assets=rows),
                       indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
