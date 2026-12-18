"""Independent checks on the exported triangles at their actual shop pivots."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import numpy as np

from Tools.qa.mesh_uv_report import measure
from ..nightlane import catalogue as nl
from . import catalogue as cat
from .contact import Surface, triangles


def audit(folder, hosts):
    totals = Counter()
    for name, host, role in cat.entries():
        path = folder / (cat.key(name) + ".glb")
        t = triangles(path).astype(float)
        if not np.isfinite(t).all():
            raise ValueError("Non-finite vertex on " + name)
        for stats in measure(path).values():
            totals.update(stats)
        if role == "steam":
            continue
        count, loose = Surface(triangles(hosts / (host + ".glb"))).mounted(t)
        totals["connected_groups"] += count
        if not count or loose:
            raise ValueError(f"{len(loose)} loose assemblies at {host} / {name}")
        part = host.removeprefix("nl41_")
        w, depth, x, opening, clear = nl.UNITS[part]
        lo, hi = t.min((0, 1)), t.max((0, 1))
        if role == "return":
            a, b = (w / 2 - 0.31, 0.20, 0.25), (w / 2 + 0.75, min(depth - 0.14, 4.18), 3.47)
        else:
            a, b = (-w / 2, -0.33, 0.0), (w / 2, depth, 3.47)
        if np.any(lo < a) or np.any(hi > b):
            raise ValueError(f"{part} / {name} outside {role} envelope")
        if x is not None:
            # The full original passage from sidewalk to counter lip,
            # including both exits of the wide dispatch tunnel.
            minimum = (x - opening * 0.5, -0.33, nl.CURB)
            maximum = (x + opening * 0.5, clear, nl.CURB + 2.41)
            if len(Surface(t).near(minimum, maximum)):
                raise ValueError("Doorway overlap at " + name)
            totals["clear_openings"] += 1 + int(part == "dispatch")
        ornaments = list(nl.shades(part))
        ornaments.extend(q["id"] for q in nl.words() if q["host"] == host)
        if role == "return":
            ornaments.extend(cat.key(other) for other in cat.FRONTS[part])
        for sibling in ornaments:
            source = folder if sibling.startswith(cat.PREFIX) else hosts
            if Surface(triangles(source / (sibling + ".glb"))).connected(t):
                raise ValueError(f"Conflict {host} / {name} with {sibling}")
            totals["clear_overlays"] += 1
    failures = [
        key
        for key in (
            "flat_xyz",
            "missing_uv",
            "flat_uv",
            "nanite_flat",
            "nanite_reversed",
            "nanite_distorted",
            "half_flat",
            "half_reversed",
            "half_distorted",
        )
        if totals[key]
    ]
    if failures:
        raise ValueError("Texture projection regression " + str(failures))
    return dict(totals)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    root = Path(__file__).resolve().parents[4] / "SourceAssets/generated/loc_kit"
    ap.add_argument("--source", type=Path, default=root / cat.KIT)
    ap.add_argument("--hosts", type=Path, default=root / nl.KIT)
    args = ap.parse_args()
    print(audit(args.source, args.hosts))
