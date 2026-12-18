"""Derive a compact lighting table for the existing Court City GLBs.

The plan uses one lamp per shop. The last source faces either the open
pavement or the inner cross lane. No additional renderable is introduced.
Every aperture is checked against the actual installed source triangles.
"""

from __future__ import annotations

from pathlib import Path
import argparse
import math
import json
from collections import Counter

import numpy as np

from Tools.sites.city_gen_v2.courtcity import catalog, kit
from Tools.qa.mesh_uv_report import sections
from Tools.sites.city_gen_v2.streets.survey import rays

WARM = (1.0, 0.669, 0.356)
FROST = (0.776, 0.921, 1.0)
PEARL = (1.0, 0.803, 0.63)


def source(key, p, w, h, power, range_m, hue, tilt=0.0):
    return dict(
        id=key,
        kind="rect",
        priority=4 if key in ("task", "counter") else 3,
        point=[round(v, 6) for v in p],
        axis=[1.0, 0.0, 0.0],
        aim=[0.0, round(math.sin(tilt), 6), round(-math.cos(tilt), 6)],
        width_m=round(w, 4),
        height_m=round(h, 4),
        lumens=power,
        reach_m=round(range_m, 4),
        colour=list(hue),
    )


def tenant(b, side, i):
    """Use the active diffuser or central pendant from atelier.light."""
    w = b.retail_width - 0.473
    d = b.retail_depth
    x = side * b.centre
    y = b.wall_y + 0.5 * d
    s = b.stations[int(side > 0)]
    span = min(2.866, w * 0.632)
    if s in ("tea", "gallery", "lounge"):
        n = 2 if w < 4.91 else 3
        j = 1 if n == 3 or side < 0 else 0
        x += (j + 0.5 - 0.5 * n) * span / n
        z = 3.489 + 0.109 * ((j + b.ordinal + side) % 3) - 0.2
        width, height = (0.359, 0.277)
        colour = WARM if s != "gallery" else PEARL
    else:
        z = 3.364
        width, height = (span - 0.371, 0.379)
        colour = FROST if s in ("workshop", "optician") else PEARL
    # Keep the lamp over the actual customer approach. Greater reach
    # follows the growing forecourt, never the building height.
    reach = min(5.881, 3.04 + d * 0.412)
    return source(
        "task" if i == 0 else "counter",
        (x, y, z - 0.037),
        width,
        height,
        round(1235 + 132 * d + 45 * min(w, 8)),
        reach,
        colour,
        0.162,
    )


def inside(b):
    n = max(2, round((b.depth - b.porch) / 3.5))
    i = (n - 1) // 2
    x = 0.0
    y = b.wall_y + (0.5 + i) * (b.depth - b.porch) / n
    return source(
        "cross",
        (x, y, catalog.SOFFIT - 0.321),
        min(b.cross * 0.419, b.cross - 2.101),
        0.088,
        2057,
        min(5.953, 4.567 + b.depth * 0.062),
        FROST if b.design == "forge" else PEARL,
    )


def street(b):
    n = round(b.width / 3.98)
    i = round(0.5 * (n - 1))
    if len(b.rooms) == 1:
        i = 0 if b.rooms[0] > 0 else n - 1
    x = (i - 0.5 * (n - 1)) * (b.width - 0.992) / n
    y = b.sidewalk
    if b.design == "crest":
        # The centre of the pendant is occupied by a round bronze stop.
        # Locate the source under the active annulus.
        y -= 0.224
        width, height = 0.19, 0.066
    else:
        width, height = 1.314, 0.142
    return source("lamp", (x, y, catalog.SOFFIT - 0.584), width, height, 1938, 5.274, WARM, -0.087)


def verify(b, lamps, directory):
    faces = []
    emissive = []
    for name, idx, xyz, _ in sections(Path(directory) / (b.id + ".glb")):
        coords = xyz[:, [0, 2, 1]].copy()
        coords[:, 1] *= -1
        t = coords[idx]
        t = t[t[:, :, 2].min(1) < 5.1]
        if name.startswith("MI_Emissive_"):
            emissive.append(t)
        faces.append(t)
    t = np.concatenate(faces)
    e = np.concatenate(emissive)
    low = t.min(1)
    high = t.max(1)
    for lamp in lamps:
        pt, aim, axis = map(np.asarray, (lamp["point"], lamp["aim"], lamp["axis"]))
        if not len(rays(e, pt, pt - 0.155 * aim)):
            raise ValueError((b.id, lamp["id"], "missing emitting face", pt))
        for fraction in (-0.5, -0.37, 0.0, 0.37, 0.5):
            p = pt + axis * lamp["width_m"] * fraction
            q = p + aim * 0.591
            subset = t[((low <= np.maximum(p, q) + 1.0e-4) & (high >= np.minimum(p, q) - 1.0e-4)).all(1)]
            if len(rays(subset, p, q)):
                raise ValueError((b.id, lamp["id"], "occluded at fixture", p))


def table(directory=kit.DEST):
    lights = {}
    for b in catalog.lots():
        lamps = [tenant(b, s, i) for i, s in enumerate(b.rooms)]
        lamps.append(inside(b) if b.through else street(b))
        if directory is not None:
            verify(b, lamps, directory)
        lights[b.id] = lamps
    return lights


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=kit.DEST)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    lights = table(args.source)
    args.out.write_text(json.dumps(lights, indent=2) + "\n")
    print(
        len(lights),
        "parts",
        sum(map(len, lights.values())),
        "panels",
        Counter(k["id"] for v in lights.values() for k in v),
    )
