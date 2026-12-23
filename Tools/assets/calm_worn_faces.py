#!/usr/bin/env python3
"""Takes the paint chips off large flat faces of the building blocks.

The wear bake (Wear, red) looks at how sharply the surface folds at each corner. A plain box face has only corners, so all
of it came out as fully worn and the chip noise covered it like marble. Here every flat face wider than a bevel gets corners
of its own with little wear; the bevels round it keep theirs, so that edges still catch the light.

  python3 Tools/assets/calm_worn_faces.py [--check] [--out FOLDER] [block ...]
"""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
BLOCKS = ROOT/"SourceAssets/generated/blocks"
KIND = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
PARTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
WIDE, WORN, CALM = .035, .55, .30      # metres; mean wear that counts as covered; what it becomes


def load(path):
    raw = path.read_bytes()
    size = struct.unpack("<I", raw[12:16])[0]
    doc, data = json.loads(raw[20:20+size]), raw[28+size:]
    arrays = []
    for a in doc["accessors"]:
        view, kind, n = doc["bufferViews"][a["bufferView"]], np.dtype(KIND[a["componentType"]]), PARTS[a["type"]]
        start = view.get("byteOffset", 0)+a.get("byteOffset", 0)
        arrays.append(np.ndarray((a["count"], n), kind, data, start, (view.get("byteStride", kind.itemsize*n), kind.itemsize)).copy())
    return doc, data, arrays


def save(path, doc, data, arrays):
    """Accessors are written one after the other; pictures and the like are copied over."""
    out, views = bytearray(), []

    def put(chunk, target=None):
        out.extend(b"\0"*(-len(out) % 4))
        views.append({"buffer": 0, "byteOffset": len(out), "byteLength": len(chunk), **({"target": target} if target else {})})
        out.extend(chunk)
        return len(views)-1
    for image in doc.get("images", []):
        if "bufferView" in image:
            v = doc["bufferViews"][image["bufferView"]]
            image["bufferView"] = put(data[v.get("byteOffset", 0):v.get("byteOffset", 0)+v["byteLength"]])
    for a, values in zip(doc["accessors"], arrays):
        target = doc["bufferViews"][a["bufferView"]].get("target")
        a.pop("byteOffset", None)
        a["count"] = len(values)
        a["bufferView"] = put(values.tobytes(), target)
    doc["bufferViews"], doc["buffers"] = views, [{"byteLength": len(out)}]
    out.extend(b"\0"*(-len(out) % 4))
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" "*(-len(text) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28+len(text)+len(out))+struct.pack("<I4s", len(text), b"JSON")+text
                     + struct.pack("<I4s", len(out), b"BIN\0")+bytes(out))


def flats(place, tri):
    """Which flat face each triangle belongs to: joined along edges by position, with the same direction."""
    _, spot = np.unique(np.round(place, 4), axis=0, return_inverse=True)
    spot = spot.reshape(-1)[tri]
    a, b, c = (place[tri[:, k]].astype(float) for k in range(3))
    way = np.cross(b-a, c-a)
    area = .5*np.linalg.norm(way, axis=1)
    way /= np.maximum(2.*area, 1e-12)[:, None]
    head = np.arange(len(tri))

    def top(i):
        while head[i] != i:
            head[i] = head[head[i]]
            i = head[i]
        return i
    seen, rim = {}, []
    for t in range(len(tri)):
        if area[t] < 1e-10:
            continue
        for k in range(3):
            i, j = spot[t, k], spot[t, (k+1) % 3]
            long = np.linalg.norm(place[tri[t, k]].astype(float)-place[tri[t, (k+1) % 3]])
            other = seen.pop((min(i, j), max(i, j)), None)
            if other is None:
                seen[(min(i, j), max(i, j))] = (t, long)
            elif way[other[0]] @ way[t] > .9995:
                head[top(t)] = top(other[0])
            else:
                rim += [(t, long), other]
    rim += list(seen.values())
    group = np.array([top(i) for i in range(len(tri))])
    round_it = np.zeros(len(tri))
    for t, long in rim:
        round_it[group[t]] += long
    return group, area, round_it


def calm(path, out=None):
    """Returns the square metres that were covered in chips; writes the block without them if `out` is given."""
    doc, data, arrays = load(path)
    total, users = 0., {}
    for mesh in doc.get("meshes", []):
        for prim in mesh["primitives"]:
            for index in prim["attributes"].values():
                users[index] = users.get(index, 0)+1
    owned = set()
    for prim in (prim for mesh in doc.get("meshes", []) for prim in mesh["primitives"]):
        if prim["indices"] in owned:            # two parts with the same list of triangles
            doc["accessors"].append(dict(doc["accessors"][prim["indices"]]))
            arrays.append(arrays[prim["indices"]].copy())
            prim["indices"] = len(arrays)-1
        owned.add(prim["indices"])
    for mesh in doc.get("meshes", []):
        for prim in mesh["primitives"]:
            slots = prim["attributes"]
            if "COLOR_0" not in slots:
                continue
            if any(users[i] > 1 for i in slots.values()) or prim.get("targets"):
                raise ValueError(f"{path.name}: shared corners")
            place, paint, tri = arrays[slots["POSITION"]], arrays[slots["COLOR_0"]], arrays[prim["indices"]].astype(np.int64).reshape(-1, 3)
            full = float(np.iinfo(paint.dtype).max) if paint.dtype.kind in "iu" else 1.
            red = paint[:, 0]/full
            group, area, rim = flats(place, tri)
            spread = np.bincount(group, area, len(tri))
            worn = np.bincount(group, area*red[tri].mean(1), len(tri))/np.maximum(spread, 1e-12)
            hit = ((worn > WORN) & (2.*spread > WIDE*np.maximum(rim, 1e-9)))[group] & (area > 1e-10)
            if not hit.any():
                continue
            total += area[hit].sum()
            old, back = np.unique(tri[hit], return_inverse=True)
            tri[hit] = back.reshape(-1, 3)+len(place)
            for index in set(slots.values()):
                extra = arrays[index][old].copy()
                if index == slots["COLOR_0"]:
                    extra[:, 0] = np.minimum(extra[:, 0], np.array(CALM*full).astype(paint.dtype))
                arrays[index] = np.concatenate((arrays[index], extra))
            kept, tri = np.unique(tri, return_inverse=True)
            for index in set(slots.values()):
                arrays[index] = arrays[index][kept]
            wide = len(kept) > 65535
            doc["accessors"][prim["indices"]]["componentType"] = 5125 if wide else 5123
            arrays[prim["indices"]] = tri.reshape(-1, 1).astype("<u4" if wide else "<u2")
    if out is not None and total > 0.:
        save(out, doc, data, arrays)
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("blocks", nargs="*")
    parser.add_argument("--check", action="store_true", help="only say how much is covered")
    parser.add_argument("--out", type=Path, help="write into this folder instead of over the blocks")
    args = parser.parse_args()
    found = [BLOCKS/f"{b}.glb" for b in args.blocks] or sorted(p for p in BLOCKS.glob("*.glb") if not p.stem.endswith("_c"))
    changed = []
    for path in found:
        target = None if args.check else (args.out or path.parent)/path.name
        size = calm(path, target)
        if size > .01:
            changed.append(path.stem)
            print(f"{size:8.2f} m2  {path.stem}")
    print(f"{len(changed)} of {len(found)} blocks: {','.join(changed)}")


if __name__ == "__main__":
    main()
