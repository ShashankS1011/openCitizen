"""Fit new window leaves to occupied trades, retain privacy in upper lofts."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha1
import json
import math
from pathlib import Path

from ..kharis_craft import homes, survey
from ..kharis_medina import SIDECARS, MANIFEST
from ..kharis_windworks.layout import ticket
from ..medina_routes import adobe_houses
from ..medina_survey import ROOT
from . import shades, shell

KIT = ROOT/"SourceAssets/generated/loc_kit/kharis_windows"
FOLDER = "/Game/Art/Modular/KharisWindows"
SCHEMA = "mos_karran_windows_v1"
DOC = "kharis_windows_manifest.json"
OUT = SIDECARS/(SCHEMA+".json")
PROGRAM = {
    "studio": {"repair_workshop", "signal_shop", "salvage_shop", "dispatch"},
    "archive": {"courier_office", "book_shop", "dry_goods_market", "spice_shop"},
    "water": {"water_trade", "diner", "noodle_bar"},
    "inn": {"domed_tea_house", "tea_room", "clinic"},
    "hearth": {"home", "hostel_lobby"},
}


def module(key):
    return f"ksw_{key}_window_shutter"


def openings(scene):
    """Take occupancy from the interior record, not just the wall name.

    Confirm both ends of the glass are on the surveyed room's perimeter.
    Using only a property's origin mislabels the unoccupied second storeys.
    """
    base, units, _ = homes.catalog()
    by_door = {int(k.rsplit("_", 1)[-1]):v for k, v in units.items() if k.startswith("medina_")}
    seen = {}
    for house in adobe_houses(base):
        room = by_door.get(house.index)
        if not room:
            continue
        width, depth, _ = room["footprint_m"]
        x, y, z = room["origin"]
        rot = math.radians(room["yaw_deg"])
        c, s = math.cos(rot), math.sin(rot)
        for i in house.walls:
            row = scene["instances"][i]
            if scene["block_part_ids"][row[0]] != shell.HOST:
                continue
            u, v, h, bearing = row[2:6]
            a = math.radians(bearing)
            if i in seen or abs(z-h)>.04 or (-math.sin(a)*(x-u)+math.cos(a)*(y-v))>-.5:
                raise ValueError(f"Window facing away from its host or shared between owners {i}")
            for edge in (-.77, .77):
                dx, dy = u-x+edge*math.cos(a), v-y+edge*math.sin(a)
                ex = width*.5-abs(c*dx+s*dy)
                ey = depth*.5-abs(-s*dx+c*dy)
                if abs(min(ex,ey))>.04:
                    raise ValueError(f"Stale wall {i} at {room['unit_id']}")
            seen[i] = room
    return seen


def assign(i, room):
    if room is None:
        key = ticket(i, "screen")
        return shades.PRIVACY[int(key*len(shades.PRIVACY))]
    style, = [style for style, jobs in PROGRAM.items() if room["archetype"].removeprefix("kharis_") in jobs]
    # The trade sets the inner fitting. Small variations between similar
    # tenancies avoid a run of identical blinds down a shop street.
    if ticket(i, "window") < .22:
        return dict(studio="archive", archive="studio", water="inn", inn="water", hearth="inn")[style]
    return style


def layer():
    scene = survey.street()
    rooms = openings(scene)
    ids = [module(k) for k in shades.KEYS]
    required = [FOLDER+"/SM_"+k for k in ids]
    anchors, instances = [], []
    for i, row in enumerate(scene["instances"]):
        if scene["block_part_ids"][row[0]] != shell.HOST:
            continue
        if len(row)!=6 or row[1] not in range(6):
            raise ValueError("Resurvey scaled or recoloured host "+str(i))
        key = assign(i, rooms.get(i))
        anchors.append([i, shell.HOST, *row[2:]])
        instances.append([shades.KEYS.index(key), *row[1:]])
    counts = Counter(shades.KEYS[r[0]] for r in instances)
    if set(counts) != set(shades.KEYS) or sum(counts[k] for k in shades.OPEN)!=len(rooms):
        raise ValueError("Unseated shutter type or unidentified unit")
    return dict(schema=SCHEMA, site="mos_karran_v2", base_seed=202612,
                interiors_sha1=sha1((SIDECARS/MANIFEST).read_bytes()).hexdigest(),
                required=required, blocks=[p+".SM_"+k for p, k in zip(required, ids)],
                block_part_ids=ids, anchors=anchors, instances=instances, finishes=counts,
                occupied=len(rooms), addresses=len({p["unit_id"] for p in rooms.values()}))


def build(folder, sidecar):
    plan = layer()
    folder.mkdir(exist_ok=True, parents=True)
    records = [shell.fit(folder, module(k), shades.make(k)) for k in shades.KEYS]
    doc = dict(schema=SCHEMA, folder=FOLDER, parts=records)
    (folder/DOC).write_text(json.dumps(doc, indent=2, allow_nan=False)+"\n")
    from ....unreal.import_kharis_windows import validate
    validate(folder)
    sidecar.write_text(json.dumps(plan, separators=(",", ":"), allow_nan=False)+"\n")
    print("Windows",len(plan["instances"]),"occupied",plan["occupied"],"addresses",plan["addresses"])
    print(plan["finishes"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=KIT)
    parser.add_argument("--sidecar", type=Path, default=OUT)
    args = parser.parse_args()
    build(args.folder, args.sidecar)
