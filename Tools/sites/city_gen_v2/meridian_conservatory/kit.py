"""Build an isolated Nanite and walkable-collision kit for Meridian."""

from __future__ import annotations
from hashlib import sha256
import argparse
import json
from pathlib import Path

from . import catalog

DEST = Path(__file__).resolve().parents[4] / "SourceAssets/generated/loc_kit/meridian_conservatory"


def model(garden, *, collision=False):
    from . import landing, sails
    from .casting import Studio

    p = Studio(collision)
    landing.build(p, garden)
    sails.build(p, garden)
    return p


def validate(key, vertices, index):
    import numpy as np

    if not np.isfinite(vertices).all():
        raise ValueError(f"{key} has non-finite data")
    t = vertices[index, :3]
    area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    if area.min() < 1.0e-9:
        raise ValueError(f"{key} has collapsed triangles {t[area.argmin()]}")
    if vertices.shape[1] > 3 and np.min(np.linalg.norm(vertices[:, 3:6], axis=1)) < 0.999:
        raise ValueError(f"{key} has invalid normals")


def write(p, name, folder):
    import numpy as np
    from .casting import FINISH, METAL
    from ..chunk_mesh import _GLB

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
    file = Path(folder) / (name + ".glb")
    document.write(file)
    return count, [m["name"] for m in mats], np.array([low, high]), file


def export(garden, directory):
    import numpy as np

    record = garden.entry()
    stamp = sha256()
    for collision in (False, True):
        name = garden.id + ("_c" if collision else "")
        out = model(garden, collision=collision)
        count, mats, bounds, path = write(out, name, directory)
        del out
        if not np.allclose(bounds, garden.bounds, rtol=0.0, atol=0.00001):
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
    for g in catalog.gardens():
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
