#!/usr/bin/env python3
"""Prepare the extra reflectance, transmission and fine bump signals.

Run after prepare_surface_scans.py. The native dimensions of each auxiliary
map set are preserved, including non-square textures. Pass --scans and --out
to use a separate scan manifest and output folder for a staged build.
Source specular (sRGB F0) is stored in units of UE Specular. Transmission is
the separate _T map supplied by the snow and ice scans. Additional bump data
is only used where the displacement file drives parallax. Unavailable
measurements carry the neutral terrain values, independent of the other maps.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

if __package__:
    from . import prepare_surface_scans as scans
else:
    import prepare_surface_scans as scans


OUT = scans.ROOT / "SourceAssets/generated/surface_optics"


def linearize(v):
    u = np.clip(v, 0., 1.)
    return np.where(u <= .04045, u/12.92, ((u + .055)/1.055)**2.4)


def select(maps):
    extra = maps.get("other")
    return {"specular": maps.get("specular"),
            "transmission": extra if isinstance(extra, str) and Path(extra).stem.endswith("_T") else None,
            "bump": maps.get("bump") if maps.get("displacement") else None}


def optics(maps, size=None):
    layers = select(maps)
    if not any(layers.values()):
        return None
    if size is None:
        size = scans.native_size(scans.ROOT / path for path in layers.values() if path)
    width, height = scans.pixels(size)

    def raw(name, dim):
        return scans.channel(scans.ROOT / layers[name], dim)

    packed = np.empty((height, width, 3), dtype=np.uint8)
    packed[:] = (77, 0, 128)
    if layers["specular"]:
        packed[:, :, 0] = scans.quantize(linearize(raw("specular", size)) / .08)
    if layers["transmission"]:
        packed[:, :, 1] = scans.quantize(linearize(raw("transmission", size)))
    if layers["bump"]:
        # Suppress wavelengths already covered by the geometric relief.
        bump = raw("bump", size)
        low = Image.fromarray(bump).resize((max(1, width//12), max(1, height//12)), Image.Resampling.BOX)
        broad = np.asarray(low.resize((width, height), Image.Resampling.BICUBIC))
        packed[:, :, 2] = scans.quantize(.5 + 1.24*(bump - broad))
    return packed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, choices=scans.SIZES, help="Force a square pack instead of native dimensions")
    parser.add_argument("--scans", type=Path, default=scans.OUT, help="Directory containing the scan manifest")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    records = json.loads((args.scans / "manifest.json").read_text())["assets"]
    output = {}
    args.out.mkdir(parents=True, exist_ok=True)
    for item in json.loads(scans.INVENTORY.read_text())["assets"]:
        if item["category"] != "surfaces":
            continue
        maps = item["texture_maps"]
        data = optics(maps, args.size)
        if data is None:
            continue
        record = records[item["asset_id"]]
        name = record["texture"] + "_Optics"
        target = args.out / (name + ".png")
        Image.fromarray(data).save(target, compress_level=3)
        height, width = data.shape[:2]
        output[item["asset_id"]] = dict(file=target.name, name=name, folder=record["folder"],
            size_px=[width, height], resolution=max(width, height),
            channels=[n for n, source in select(maps).items() if source],
            mean=[float(round(v/255., 6)) for v in data.mean(axis=(0,1))])
        print(name, (width, height), output[item["asset_id"]]["mean"], flush=True)
    (args.out / "manifest.json").write_text(json.dumps(output, indent=2, sort_keys=True)+"\n")


if __name__ == "__main__":
    main()
