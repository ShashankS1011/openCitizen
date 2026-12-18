"""Build all four true corner properties and their walkable companions."""

from __future__ import annotations

import argparse
import json
from hashlib import sha256
from pathlib import Path

from ..meridian_beacons.kit import write
from . import catalog

DEST = Path(__file__).resolve().parents[4] / "SourceAssets/generated/loc_kit/meridian_corners"


def model(g, *, collision=False):
    from ..meridian_beacons.atelier import Hall
    from . import (
        arcades,
        court,
        optics,
        orrery,
        premises,
        sailmaker,
        tea,
        upper,
        windows,
    )
    from .corner import FINISH

    p = Hall(collision)
    c = FINISH[g.family]
    court.build(p, g, c)
    arcades.build(p, g, c)
    upper.build(p, g, c)
    work = premises.worktop(p, g, c)
    back = premises.joinery(p, g, c)
    trade = {"optician": optics, "tea": tea, "observatory": orrery, "sailhouse": sailmaker}[g.family]
    trade.build(p, g, c, work, back)
    windows.build(p, g, c)
    return p


def export(shop, directory):
    import numpy as np

    from .court import seats

    record = shop.entry()
    record["seats"] = list(seats(shop))
    stamp = sha256()
    for collision in (False, True):
        name = shop.key + ("_c" if collision else "")
        out = model(shop, collision=collision)
        count, mats, bounds, path = write(out, name, directory)
        if not collision:
            record.update(bays=len(out.bays))
        del out
        if not np.allclose(bounds, [record["bounds_min"], record["bounds_max"]], rtol=0.0, atol=0.00001):
            raise ValueError(f"Out of bounds on {name}: {bounds}")
        stamp.update(path.read_bytes())
        if collision:
            record.update(collision_triangles=count)
        else:
            record.update(materials=mats, glass=False, moving=False, triangles=count)
    record.update(signature=stamp.hexdigest())
    return record


def compile_kit(directory=DEST):
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    result = dict(schema=catalog.SCHEMA, folder=catalog.FOLDER, parts=[])
    for g in catalog.lots():
        record = export(g, folder)
        print(record["id"], record["triangles"], record["collision_triangles"], len(record["materials"]))
        result["parts"].append(record)
    (folder / catalog.MANIFEST).write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, help="Write placement metadata only")
    parser.add_argument("--out", type=Path, default=DEST)
    args = parser.parse_args()
    if args.inventory:
        catalog.draft(args.inventory)
    else:
        compile_kit(args.out)


if __name__ == "__main__":
    main()
