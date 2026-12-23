"""Export nine life-size municipal plant species for the Meridian district."""

from __future__ import annotations

from hashlib import sha256
import argparse
import json
from pathlib import Path

import numpy as np

from . import branches, charts, marsh


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def verify_surface(geo, faces):
    p = np.asarray(geo["POSITION"], dtype=np.float32)
    n = np.asarray(geo["NORMAL"], dtype=np.float32)
    uv = np.asarray(geo["TEXCOORD_0"], dtype=np.float32)
    if (
        not np.isfinite(p).all()
        or not np.isfinite(n).all()
        or not np.allclose(np.linalg.norm(n, axis=1), 1.0, atol=0.001)
        or not ((0.0 < uv) & (uv < 1.0)).all()
    ):
        raise ValueError("Invalid plant vertex")
    for scale in (3200, 6400):
        q = np.rint(p * scale).astype(np.int64)[faces]
        a = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
        if not np.any(a, axis=1).all():
            raise ValueError("Triangle collapses on Nanite grid")
    for chart in (uv, uv.astype("f2")):
        v = chart[faces].astype(float)
        if np.any(np.abs(np.linalg.det(v[:, 1:] - v[:, 0, None])) < 1.0e-12):
            raise ValueError("Collapsed UV")


def export(output, sources):
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    for species in marsh.BOUNDS:
        plant = marsh.Plant(species)
        verify_surface(*plant.arrays())
        rows.append(plant.build(output))
    for species, (r, low, high) in branches.ENVELOPES.items():
        name = ("cp36_plant_" if species == "bay" else "mg39_v_") + species
        plant = branches.Shrub(species, sources)
        geo, ix = plant.arrays()
        verify_surface(geo, ix)
        file = output / f"{name}.glb"
        marsh.emit(file, geo, ix, slot=branches.SLOT)
        p = geo["POSITION"]
        rows.append(
            dict(
                id=name,
                vertices=len(p),
                triangles=len(ix),
                materials=[branches.SLOT],
                collision_triangles=0,
                radius_m=r,
                bottom_m=low,
                top_m=high,
                parts=plant.count,
                extents_m=np.ptp(p, axis=0)[[0, 2, 1]].round(5).tolist(),
                sha256=digest(file),
            )
        )
    charts.atlas(sources, output)
    textures = {k: digest(output / f"T_Nursery_{k}.png") for k in charts.MAPS}
    origins = {
        f"{name}/{tag}": digest(charts.tissue(sources, i, tag))
        for i, name in enumerate(charts.SOURCES)
        for tag in ("mask", *charts.MAPS.values())
    }
    manifest = dict(schema="meridian_nursery_v1", parts=rows, textures=textures, sources=origins)
    (output / "meridian_nursery.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return rows


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("--sources", type=Path, default=Path("SourceAssets/polyhaven"))
    args = cli.parse_args()
    for row in export(args.output, args.sources):
        print(row["id"], row["triangles"], row["sha256"][:12])


if __name__ == "__main__":
    main()
