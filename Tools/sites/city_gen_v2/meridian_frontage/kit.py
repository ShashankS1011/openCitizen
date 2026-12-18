"""Build the visual and physical GLBs for ten compact trades."""

from __future__ import annotations

import argparse
import json
from hashlib import sha256
from pathlib import Path

from ..meridian_beacons.kit import write
from . import catalog

DEST = Path(__file__).resolve().parents[4] / "SourceAssets/generated/loc_kit/meridian_frontage"


def model(g, *, collision=False):
    from ..meridian_beacons.atelier import Hall
    from . import (
        afterdeck,
        bower,
        clockwork,
        cordage,
        instruments,
        kiln,
        pottery,
        produce,
        propagation,
        quay,
        rigging,
        workshop,
    )

    p = Hall(collision)
    quay.build(p, g)
    trades = dict(clockwork=clockwork, ropeyard=cordage, seedbank=propagation, soundings=instruments)
    if g.family in trades:
        shop = trades[g.family]
        afterdeck.build(p, g, back=shop.back)
        shop.build(p, g)
    else:
        upper, trade = {6: (kiln, pottery), 8: (bower, produce), 12: (rigging, workshop)}[g.width]
        afterdeck.build(p, g)
        upper.build(p, g)
        trade.build(p, g)
    return p


def export(shop, directory):
    import numpy as np

    from .benches import seats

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
