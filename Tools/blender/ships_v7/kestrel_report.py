"""Bring the Kestrel's report up to the rebuilt ship: her shorter nose, her size, the lamps at the pedals.

Run after build_kestrel_refit.py. Seats, guns, turret, gear, airlock and engines stay as build_kestrel_v7.py wrote them.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
FILES = (ROOT/"Content/Ships/V7/kestrel_v7_report.json", ROOT/"SourceAssets/generated/ships_v7/kestrel_v7/kestrel_v7_report.json")
# Two for each well, over the boots and under the edge of the dash.
FEET = ((11.05, -3.95, .70), (11.05, -3.65, .70), (8.15, -3.95, .94), (8.15, -3.65, .94))


def bring_up(doc, low, high):
    """low, high: corners of the hull, forward, starboard, up."""
    low, high = np.asarray(low, float), np.asarray(high, float)
    low = np.array((*low[:2], -doc["gear_m"]))
    doc["bounds"] = {k: [round(float(a), 3), round(float(b), 3)] for k, a, b in zip("fru", low, high)}
    doc["hull_box"] = {"middle": [round(float(x), 3) for x in (low+high)/2.], "half": [round(float(x), 3) for x in (high-low)/2.]}
    doc["length"], doc["width"], doc["height"] = (round(float(x), 2) for x in high-low)
    doc["lights"] = [q for q in doc["lights"] if q["kind"] != "footwell"]+[{"kind": "footwell", "point": list(p)} for p in FEET]
    return doc


def hull_corners():
    import struct
    raw = (ROOT/"SourceAssets/generated/ships_v7/kestrel_refit/kestrel_refit.glb").read_bytes()
    n = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20:20+n])
    node = next(k for k in doc["nodes"] if k.get("name") == "kestrel_refit_skin")
    boxes = [doc["accessors"][p["attributes"]["POSITION"]] for p in doc["meshes"][node["mesh"]]["primitives"]]
    low, high = np.min([b["min"] for b in boxes], 0), np.max([b["max"] for b in boxes], 0)
    # (glTF: forward, up, starboard)
    return low[[0, 2, 1]], high[[0, 2, 1]]


if __name__ == "__main__":
    low, high = hull_corners()
    for path in FILES:
        text = path.read_text(encoding="utf-8")
        indent = 2 if text.startswith("{\n  \"") else 1 if text.startswith("{\n \"") else None
        path.write_text(json.dumps(bring_up(json.loads(text), low, high), indent=indent)+("\n" if text.endswith("\n") else ""), encoding="utf-8")
        print(path, low.round(3), high.round(3))
