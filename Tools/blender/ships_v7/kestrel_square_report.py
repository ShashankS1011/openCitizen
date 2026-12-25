"""The report of the square Kestrel: her size, her nozzles and the lamps at the pedals, on top of the first builder's.

    python3 Tools/blender/ships_v7/kestrel_square_report.py            writes it beside her files
    python3 Tools/blender/ships_v7/kestrel_square_report.py --fly      also puts it where the game reads it

Seats, guns, turret, gear, airlock and rooms stay as build_kestrel_v7.py wrote them. The game may only read this report once
the square hull is imported: until then --fly would give the first hull the wrong size.
"""
from __future__ import annotations

import json
from pathlib import Path
import struct
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kestrel_report as rounded      # noqa: E402
import kestrel_square_hull as hull      # noqa: E402

LAPS = ((10.77, -3.80, .94), (7.87, -3.80, 1.18))
SILLS = [[x, -3.80+y, z] for x, z in ((10.54, 1.26), (7.64, 1.50)) for y in (-.62, .62)]
FOLDER = rounded.ROOT/"SourceAssets/generated/ships_v7/kestrel_square"


def hull_corners():
    raw = (FOLDER/"kestrel_square.glb").read_bytes()
    n = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20:20+n])
    node = next(k for k in doc["nodes"] if k.get("name") == "kestrel_square_skin")
    boxes = [doc["accessors"][p["attributes"]["POSITION"]] for p in doc["meshes"][node["mesh"]]["primitives"]]
    low, high = np.min([b["min"] for b in boxes], 0), np.max([b["max"] for b in boxes], 0)
    # (glTF: forward, up, starboard)
    return low[[0, 2, 1]], high[[0, 2, 1]]


def bring_up(doc):
    doc = rounded.bring_up(doc, *hull_corners())
    for nozzle, (_, _, r) in zip(doc["engine_nozzles"], hull.NOZZLES.values()):
        nozzle["radius"] = r
    # A second weak lamp for each seat, at the strip under its displays: over the lap, the consoles and the pedals.
    doc["lights"] += [{"kind": "footwell", "point": list(p)} for p in LAPS]
    # Under the sills, over the consoles: at night the labels, the stick and the throttle can still be found.
    doc["lights"] += [{"kind": "footwell", "point": p} for p in SILLS]
    return doc


if __name__ == "__main__":
    for path in rounded.FILES:
        text = path.read_text(encoding="utf-8")
        new = json.dumps(bring_up(json.loads(text)), indent=2 if text.startswith("{\n  \"") else 1 if text.startswith("{\n \"") else None)+("\n" if text.endswith("\n") else "")
        (FOLDER/"report.json").write_text(new, encoding="utf-8")
        if "--fly" in sys.argv:
            path.write_text(new, encoding="utf-8")
