"""Build only the CourtCity infill kit and the placement inventory.

The generator never edits a city or another asset kit. --inventory is useful
to the parcel solver on a machine with no art pipeline.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from . import catalog

DEST = Path(__file__).resolve().parents[4] / "SourceAssets/generated/loc_kit/meridian_courtcity"


def model(lot):
    from . import arcade, cove, crest, fabric, forge

    p = fabric.start(lot)
    arcade.build(p, lot)
    {"cove": cove, "forge": forge, "crest": crest}[lot.design].build(p, lot)
    return p


def batches(p):
    """Share the material sections of a whole building, including its trim."""
    from collections import defaultdict
    import numpy as np
    from .fabric import finish

    groups = defaultdict(list)
    hull = []
    for (slot, solid), faces in p.mesh.triangles().items():
        if slot >= 0:
            groups[finish(p, slot)].append(faces)
        if solid:
            hull.append(faces)
    return {k: np.concatenate(v) for k, v in sorted(groups.items())}, np.concatenate(hull)


def export(p, directory):
    import numpy as np
    from ..chunk_mesh import _GLB
    from ..civic.finish import dressed
    from ..windward.panes import glazing
    from ..urban_blocks.finish import finish

    item = p.mesh.lot.entry()
    name = item["id"]
    groups, collision = batches(p)
    bays = p.mesh.bays
    if not bays or not len(collision):
        raise ValueError(f"Missing windows or collision on {name}")
    doc = _GLB(name)
    for i, t in groups.items():
        dressed(doc, t, p.mesh.materials[i])
    glazing(doc, bays)
    finish(doc)
    count = 2 * len(bays) + sum(len(t) for t in groups.values())
    mat = [m["name"] for m in doc.doc["materials"]]
    if len(mat) != len(set(mat)):
        raise ValueError(f"Duplicate sections on {name}")
    proxy = _GLB(name + "_c")
    proxy.primitive(collision, None)
    for faces in (np.concatenate(list(groups.values())), collision):
        bounds = [faces.min(axis=(0, 1)), faces.max(axis=(0, 1))]
        if not np.allclose(bounds, p.mesh.lot.bounds, rtol=0.0, atol=0.00001):
            raise ValueError(f"Out of bounds on {name}: {bounds}")
    stamp = sha256()
    for export, key in ((doc, name), (proxy, name + "_c")):
        file = Path(directory) / (key + ".glb")
        export.write(file)
        stamp.update(file.read_bytes())
    item.update(
        materials=mat,
        bays=len(bays),
        glass=False,
        moving=False,
        triangles=count,
        collision_triangles=len(collision),
        signature=stamp.hexdigest(),
    )
    return item


def compile_kit(directory=DEST):
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    doc = dict(schema=catalog.SCHEMA, folder=catalog.FOLDER, parts=[])
    for lot in catalog.lots():
        doc["parts"].append(export(model(lot), folder))
    (folder / catalog.MANIFEST).write_text(json.dumps(doc, indent=2) + "\n")
    return doc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    dest = parser.add_mutually_exclusive_group()
    dest.add_argument("--out", type=Path, default=DEST)
    dest.add_argument("--inventory", type=Path)
    args = parser.parse_args()
    if args.inventory:
        catalog.draft(args.inventory)
        return
    parts = compile_kit(args.out)["parts"]
    print(
        f"Built {len(parts)} paired buildings with {sum(p['triangles'] for p in parts):,} triangles, "
        f"{sum(len(p['doors']) for p in parts)} open rooms and {sum(p['bays'] for p in parts)} sealed bays"
    )


if __name__ == "__main__":
    main()
