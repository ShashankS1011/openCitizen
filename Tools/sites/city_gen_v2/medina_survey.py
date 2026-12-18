"""Refresh the small measured part catalogue for the Kharis Medina.

Run with python3 -m Tools.sites.city_gen_v2.medina_survey after changing
the shanty meshes. The ordinary city build uses the published measurements
and the modular registry, so it doesn't require Blender or the art archive.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .walkin_survey import read_triangles, ROOT

MEASUREMENTS = Path(__file__).with_suffix(".json")
SITE = ROOT / "Content/Places/mos_karran_v2.json"
GENERATED = ROOT / "SourceAssets/generated"


def bounds(tri):
    return [round(float(v), 4) for v in np.concatenate([tri.min((0, 1)), tri.max((0, 1))])]


def measure():
    data = json.loads(SITE.read_text())
    art = GENERATED / "loc_kit"
    paths = [art / "shanty_modular" / (pid+".glb") for pid in data["block_part_ids"] if pid.startswith("fs_")]
    for pid in data["block_part_ids"]:
        if pid.startswith("cdi") or pid == "mku_corrugated_alley_awning_4m":
            paths.append(next(art.glob("*/"+pid+".glb")))
    paths.append(art / "shanty_v2" / "sh2_starport_pad_24m.glb")
    paths += list((GENERATED / "arch_interior_furniture").glob("arch_*.glb"))
    paths += list(art.glob("*/statue_kharis_waterbearer_fountain_5m.glb"))
    if not any(p.stem == "arch_kharis_spice_rack" for p in paths):
        raise FileNotFoundError("Missing the ArchInteriorFurniture source kit")
    parts = {}
    for path in sorted(paths):
        key = path.stem
        if key.endswith("_c") or "door_" in key and key.startswith("arch_"):
            continue
        triangles = read_triangles(path.read_bytes())
        entry = {"bounds": bounds(triangles)}
        if key.startswith("cdi"):
            # Project the walker's height, including supporting posts.
            # The cantina canopies extend nearly two metres past the
            # facade. Marking them as solid blocks strands whole alleys.
            z = triangles[:,:,2]
            feet = triangles[(z.max(axis=1)>.13) & (z.min(axis=1)<2.58)]
            limit = bounds(feet)
            limit[2], limit[5] = 0., entry["bounds"][5]
            entry["collision"] = [limit]
        collision = path.with_name(key+"_c.glb")
        if key.startswith(("fs_", "sh2_starport_pad_")):
            # The shanty collision kit stores axis-aligned boxes in groups of
            # 12 triangles. Preserve the 2.04 m opening through each arch,
            # the courtyard passages and each individual awning post.
            solid = read_triangles(collision.read_bytes())
            bodies = solid.reshape((-1, 12, 3, 3))
            for body in bodies:
                if any(len(np.unique(v)) != 2 for v in body.reshape((-1,3)).T):
                    raise ValueError(f"{key} no longer uses box collision")
            entry["collision"] = [bounds(body) for body in bodies]
        parts[key] = entry
    MEASUREMENTS.write_text(json.dumps(parts, sort_keys=True, separators=(",", ":"))+"\n")
    print(f"Measured {len(parts)} pieces in {MEASUREMENTS}")


if __name__ == "__main__":
    measure()
