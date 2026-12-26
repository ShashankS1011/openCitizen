"""Bring the Shrike's report up to the rebuilt ship: muzzles, bounds, the lid of the service bay and its struts, the lamp at the pedals.

Run after build_shrike_refit.py. The rest of the report (gear, ladder, canopy, bays, engines) stays as build_shrike_v7.py wrote it.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shrike_hull as hull      # noqa: E402
import shrike3_gear      # noqa: E402

ROOT = HERE.parents[2]
FILES = (ROOT/"Content/Ships/V7/shrike_v7_report.json", ROOT/"SourceAssets/generated/ships_v7/shrike_v7/shrike_v7_report.json")
FRU = np.array((1., -1., 1.))       # builder: port is +Y; report: starboard is +r
BOUNDS = {"f": [-8.8, 6.032], "r": [-7.723, 7.723], "u": [-1.181, 2.001]}


def _r(v, n=4):
    return [round(float(x), n)+0. for x in v]


def bring_up(doc):
    x, y, z = hull.GUN
    for gun in doc["guns"]:
        if gun["name"].startswith("chin_"):
            gun["point"] = _r((x, -y if gun["name"].endswith("port") else y, z))
    low, high = (np.array([BOUNDS[k][i] for k in "fru"]) for i in (0, 1))
    doc["bounds"] = BOUNDS
    doc["hull_box"] = {"middle": _r((low+high)/2., 3), "half": _r((high-low)/2., 3)}
    doc["length"], doc["width"], doc["height"] = _r(high-low, 2)
    parts = {p["name"]: p for p in doc["parts"]}
    parts["service_hatch_port"]["turns"] = [{"pivot": _r(np.array(hull.HINGE)*FRU), "axis": [1., 0., 0.], "deg": hull.OPEN}]
    for name, (foot, head) in hull.pistons().items():
        foot, head = foot*FRU, head*FRU
        way = (head-foot)/np.linalg.norm(head-foot)
        part = parts["service_hatch_piston_"+name]
        part["aim"] = {"from": _r(foot), "to": _r(head)}
        part["frame"] = {"x": _r(way, 6), "y": _r(np.cross((1., 0., 0.), way)*1., 6), "z": [1., 0., 0.]}
    # (The ship in fitted plates has a gear of her own, which moves in another way; the game takes these moves only with her.)
    for name, moves in shrike3_gear.fitted().items():
        parts[name]["fitted"] = moves
    doc["lights"] = [q for q in doc["lights"] if q["kind"] != "footwell"]+[{"kind": "footwell", "point": p} for p in ([2.02, -.15, .5], [2.02, .15, .5], [1.74, 0., .74])]\
        +[{"kind": "footwell", "point": [1.51, y, 1.06]} for y in (-.62, .62)]      # (under the sills: at night the labels can be read)
    return doc


if __name__ == "__main__":
    for path in FILES:
        text = path.read_text(encoding="utf-8")
        indent = 2 if text.startswith("{\n  \"") else 1 if text.startswith("{\n \"") else None
        path.write_text(json.dumps(bring_up(json.loads(text)), indent=indent)+("\n" if text.endswith("\n") else ""), encoding="utf-8")
        print(path)
