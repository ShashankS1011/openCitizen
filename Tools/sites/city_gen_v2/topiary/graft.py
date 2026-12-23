"""Retain the exact Blender streams of each pot, grate and seat."""

from __future__ import annotations

from hashlib import sha256
import json
import struct

import numpy as np

from ....unreal import meridian_topiary_receipt as receipt

from .stems import Crown
from .orchard import orchard


# Align the selected specimens inside the old crown radii as well as
# their bounding boxes. The pot, walkable grate and seat never rotate.
BEARINGS = {"olive": (38, 40, 47), "grate": (16, -5, 41), "bonsai": (-18, 73, 180), "palm": (48, -152, 121)}


def bounds(source, views, slots):
    def vertices(i):
        p = source["meshes"][0]["primitives"][i]
        raw = receipt.block(source, views, p["attributes"]["POSITION"])
        xyz = np.frombuffer(raw, dtype="<f4").reshape(-1, 3)
        return xyz[:, [0, 2, 1]] * [1.0, -1.0, 1.0]

    cloud = np.vstack([vertices(i) for i in slots])
    return np.stack([cloud.min(0), cloud.max(0)])


def stock(kind, host, variant, sources, original, data):
    growing = [*host.crowns]
    if host.wood is not None:
        growing.append(host.wood)
    limits = bounds(original, data, growing)
    seed = 7111 + tuple(receipt.KINDS).index(kind)
    plant = Crown(host, sources, variant, seed)
    lowest = bed = None
    if kind in ("olive", "grate", "bonsai"):
        orchard(plant, kind)
        lowest = float(bounds(original, data, host.crowns)[0, 2])
    elif kind == "palm":
        from .palms import palms

        palms(plant)
    else:
        from .beds import garden

        garden(plant, kind)
        bed = kind
    if not bed:
        angle = np.deg2rad(BEARINGS[kind][variant])
        c, s = np.cos(angle), np.sin(angle)
        orientation = np.array([[c, s], [-s, c]])
        for _, points, normals, _, _ in plant.pieces:
            for vectors in (points, normals):
                vectors[:, :2] = vectors[:, :2] @ orientation
    root = (0.0, 0.55 if kind == "civic" else 0.0)
    shapes = dict(plant.crown_parts(limits, root, lowest, bed))
    if set(shapes) != set(growing):
        raise ValueError(("Missing or unassigned botanical section", kind, shapes.keys()))
    return shapes, plant.count


def emit(path, host, source, views, names, replacements):
    raw = bytearray()
    doc = dict(
        asset=dict(version="2.0", generator="Meridian street gardens"),
        scene=0,
        scenes=[dict(nodes=[0])],
        nodes=[dict(name=path.stem, mesh=0)],
        bufferViews=[],
        accessors=[],
        meshes=[],
    )
    if "extensionsUsed" in source:
        doc["extensionsUsed"] = source["extensionsUsed"]
    doc["materials"] = [dict(m) for m in source.get("materials", ())] or [dict(name=name) for name in names]

    def append(meta, bytes_, index=False):
        doc["bufferViews"].append(
            dict(buffer=0, byteOffset=len(raw), byteLength=len(bytes_), target=34963 if index else 34962)
        )
        raw.extend(bytes_)
        raw.extend(b"\0" * (-len(raw) % 4))
        doc["accessors"].append(dict(meta, bufferView=len(doc["bufferViews"]) - 1))
        return len(doc["accessors"]) - 1

    def stream(name, arr):
        xyz = name == "POSITION"
        index = name == "indices"
        large = index and arr.max() >= 65535
        values = np.ascontiguousarray(arr, dtype=("<u4" if large else "<u2") if index else "<f4")
        meta = dict(
            componentType=(5125 if large else 5123) if index else 5126,
            count=int(values.size if index else len(values)),
            type="SCALAR" if index else "VEC2" if name == "TEXCOORD_0" else "VEC3",
        )
        if xyz:
            meta.update(min=values.min(0).tolist(), max=values.max(0).tolist())
        return append(meta, values.tobytes(), index)

    primitives = []
    for i in range(len(names)):
        if i in replacements:
            arrays, faces = replacements[i]
            attributes = {name: stream(name, arr) for name, arr in arrays.items()}
            indices = stream("indices", faces)
            if i in host.crowns:
                doc["materials"][i].update(doubleSided=True, alphaMode="OPAQUE")
        else:
            # No re-projection or re-indexing of pre-existing hard surfaces.
            attributes = {}
            for key, meta, values in receipt.streams(source, views, i):
                if key == "indices":
                    indices = append(meta, values, True)
                else:
                    attributes[key] = append(meta, values)
        primitives.append(dict(attributes=attributes, indices=indices, material=i))
    doc["meshes"] = [dict(name=path.stem, primitives=primitives)]
    doc["buffers"] = [dict(byteLength=len(raw))]
    header = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode()
    header += b" " * (-len(header) % 4)
    path.write_bytes(
        struct.pack("<4sIII4s", b"glTF", 2, len(header) + len(raw) + 28, len(header), b"JSON")
        + header
        + struct.pack("<I4s", len(raw), b"BIN\0")
        + raw
    )
    return sum(doc["accessors"][p["indices"]]["count"] // 3 for p in primitives)


def export(directory, kind, variant, kits, sources):
    host = receipt.KINDS[kind]
    path = host.file(kits)
    source, views = receipt.read(path)
    names = receipt.material_names(source, host, path)
    changes, counts = stock(kind, host, variant, sources, source, views)
    name = host.name(variant)
    final = directory / (name + ".glb")
    triangles = emit(final, host, source, views, names, changes)
    return dict(
        id=name,
        kind=kind,
        variant=variant,
        host=host.package,
        materials=names,
        source_sha256=sha256(path.read_bytes()).hexdigest(),
        signature=sha256(final.read_bytes()).hexdigest(),
        triangles=triangles,
        details=counts,
    )
