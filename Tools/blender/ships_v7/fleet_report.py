"""Bring the report of a rebuilt big ship up to her new hull: size, guns, engines, lamps.

    python3 Tools/blender/ships_v7/fleet_report.py halcyon

Run after her builder. Seats, ramp, legs, turrets, doors and rooms stay as the first builder wrote them.
"""
from __future__ import annotations

import json
from pathlib import Path
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
# Points: forward, starboard, up; the numbers of the hull files. engines: point and radius of the flame.
CHANGES = {
    "halcyon": {"engines": {"main_port_inner": ((-26.25, -3.85, 4.55), 1.36), "main_stbd_inner": ((-26.25, 3.85, 4.55), 1.36), "main_port_outer": ((-24.85, -8.35, 4.12), 1.44), "main_stbd_outer": ((-24.85, 8.35, 4.12), 1.44)},
                "lights": {"landing": ((25.12, .52, 1.95), (25.12, -.52, 1.95)), "footwell": ((21.10, 0., 3.88), )}},
    # The bow turret stands further aft; the hull beside and behind it is higher than its old limits knew. The arms fold out of the bay in the bow.
    "sovereign": {"engines": {}, "lights": {}, "turrets": {"port_bow_defensive_turret": {"mount": (12.40, -5.10, 6.86), "yaw_limits_deg": (-135., 30.), "pitch_limits_deg": (-6., 80.)}},
                  "salvage_arms": {"port_grappler_claw": (21.20, -3.31, 2.44), "stbd_plasma_cutter": (21.20, -1.09, 2.44)}},
}


def files(ship):
    return ROOT/f"Content/Ships/V7/{ship}_v7_report.json", ROOT/f"SourceAssets/generated/ships_v7/{ship}_v7/{ship}_v7_report.json"


def hull_corners(ship):
    raw = (ROOT/f"SourceAssets/generated/ships_v7/{ship}_refit/{ship}_refit.glb").read_bytes()
    n = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20:20+n])
    node = next(k for k in doc["nodes"] if k.get("name") == f"{ship}_refit_skin")
    boxes = [doc["accessors"][p["attributes"]["POSITION"]] for p in doc["meshes"][node["mesh"]]["primitives"]]
    low, high = np.min([b["min"] for b in boxes], 0), np.max([b["max"] for b in boxes], 0)
    # (glTF: forward, up, starboard)
    return low[[0, 2, 1]], high[[0, 2, 1]]


def turned(doc):
    """The first Halcyon's builder wrote port as starboard: her stairs, cabinets and locks stood on the wrong side of the engine room."""
    for q in (*doc["components"], *doc["systems"]):
        q["point"][1] *= -1.
        q["stand"]["r"] *= -1.
    for q in doc["conduits"]:
        q["junction"]["point"][1] *= -1.
        q["junction"]["stand"]["r"] *= -1.
    for q in doc["stairs"]:
        q["foot"][1], q["head"][1] = -q["foot"][1], -q["head"][1]
    for q in (*doc["doors"], *doc["hatches"], *doc["walk_graph"]["nodes"]):
        q["at"][1] = -q["at"][1] or 0.
    return doc


def bring_up(doc, ship, low, high):
    """low, high: corners of the hull, forward, starboard, up."""
    new = CHANGES[ship]
    if ship == "halcyon" and doc["stairs"][0]["foot"][1] > 0.:
        turned(doc)
    low, high = np.array((*low[:2], -doc["gear_m"]), float), np.asarray(high, float)
    doc["bounds"] = {k: [round(float(a), 3), round(float(b), 3)] for k, a, b in zip("fru", low, high)}
    doc["hull_box"] = {"middle": [round(float(x), 3) for x in (low+high)/2.], "half": [round(float(x), 3) for x in (high-low)/2.]}
    doc["length"], doc["width"], doc["height"] = (round(float(x), 2) for x in high-low)
    for q in (*doc.get("engine_nozzles", ()), *doc.get("engines", ())):
        if q["name"] in new["engines"]:
            point, q["radius"] = new["engines"][q["name"]]
            q["point"] = list(point)
    for q in doc.get("guns", ()):
        if q["name"] in new.get("guns", {}):
            q["point"] = list(new["guns"][q["name"]])
    for q in doc.get("turrets", ()):
        q.update({k: list(v) for k, v in new.get("turrets", {}).get(q["name"], {}).items()})
    for q in doc.get("salvage_arms", ()):
        if q["name"] in new.get("salvage_arms", {}):
            q["tip"] = list(new["salvage_arms"][q["name"]])
    doc["lights"] = [q for q in doc["lights"] if q["kind"] not in new["lights"]]+[{"kind": k, "point": list(p)} for k, points in new["lights"].items() for p in points]
    return doc


if __name__ == "__main__":
    for ship in sys.argv[1:]:
        low, high = hull_corners(ship)
        for path in files(ship):
            text = path.read_text(encoding="utf-8")
            indent = 2 if text.startswith("{\n  \"") else 1 if text.startswith("{\n \"") else None
            path.write_text(json.dumps(bring_up(json.loads(text), ship, low, high), indent=indent)+("\n" if text.endswith("\n") else ""), encoding="utf-8")
        print(ship, low.round(3), high.round(3))
