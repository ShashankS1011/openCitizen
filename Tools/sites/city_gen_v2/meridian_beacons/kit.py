"""Export three walk-through civic towers and their physical shells."""

from __future__ import annotations

import argparse
import json
from hashlib import sha256
from pathlib import Path

from . import catalog

DEST = Path(__file__).resolve().parents[4] / "SourceAssets/generated/loc_kit/meridian_beacons"


def model(g, *, collision=False):
    from . import crucible, foyer, orchard, sound
    from .atelier import Hall

    p = Hall(collision)
    house = {"sound": sound, "crucible": crucible, "orchard": orchard}[g.family]
    foyer.build(p, g)
    house.build(p, g)
    return p


def write(p, name, folder):
    import numpy as np

    from ..chunk_mesh import _GLB
    from ..meridian_conservatory.casting import FINISH, METAL
    from ..meridian_conservatory.kit import validate
    from ..windward.panes import glazing

    document = _GLB(name)
    mats = []
    low, high = np.full(3, np.inf), np.full(3, -np.inf)
    count = 0
    for key, data, index in p.buffers():
        validate(key, data, index)
        low = np.minimum(low, data[:, :3].min(0))
        high = np.maximum(high, data[:, :3].max(0))
        count += len(index)
        # Proper rotation between right-handed site axes and glTF.
        pos = data[:, [0, 2, 1]].copy()
        pos[:, 2] *= -1.0
        attribute = dict(POSITION=document.add(pos, position=True))
        primitive = dict(indices=document.add(index.ravel()), attributes=attribute)
        if not p.collision:
            material, color = FINISH[key]
            normals = data[:, [3, 5, 4]].copy()
            normals[:, 2] *= -1.0
            tint = np.tile(np.uint8(np.rint(np.array([*color, 1.0]) * 255)), (len(data), 1))
            attribute.update(
                NORMAL=document.add(normals), TEXCOORD_0=document.add(data[:, 6:]), COLOR_0=document.add(tint)
            )
            primitive.update(material=len(mats))
            mats.append(
                dict(
                    name=material,
                    doubleSided=key == "leaf",
                    pbrMetallicRoughness=dict(
                        baseColorFactor=[*color, 1.0],
                        metallicFactor=0.72 if key in METAL else 0.0,
                        roughnessFactor=0.44 if key in METAL else 0.71,
                    ),
                )
            )
        document.doc["meshes"][0]["primitives"].append(primitive)
    if mats:
        document.doc["materials"] = mats
        if not p.bays:
            raise ValueError(f"No sealed rooms for {name}")
        # Static PBR surfaces read linear edge and recess masks. Apply them
        # before appending the sealed room cards with their own vertex data.
        from ..urban_blocks.finish import finish
        finish(document)
        glazing(document, p.bays)
        count += 2 * len(p.bays)
        if len({m["name"] for m in mats}) != len(mats):
            raise ValueError(f"Duplicate section on {name}")
    file = Path(folder) / (name + ".glb")
    document.write(file)
    return count, [m["name"] for m in mats], np.array([low, high]), file


def export(tower, directory):
    import numpy as np

    from .fitting import seats

    record = tower.entry()
    record["seats"] = list(seats())
    stamp = sha256()
    for collision in (False, True):
        name = tower.key + ("_c" if collision else "")
        out = model(tower, collision=collision)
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
