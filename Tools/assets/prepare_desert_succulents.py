#!/usr/bin/env python3
"""Prepare clean Kharis rosettes from Poly Haven's CC0 Cheiridopsis LOD0.

    python3 Tools/assets/prepare_desert_succulents.py --out Intermediate/DesertRosettes

NumPy only. The nine GLBs keep the source material slots for external binding.
Use the existing diffuse and normal atlas on both slots and its alpha map only
on flowers. The source layout translations disappear as in prepare_model.py.
The pivot is the original XZ footprint centre, Y=0 is the soil contact plane
in metres. Preserve this pivot on import, including the roots below Y=0.
Align local up with the terrain normal, then seat about 1-2 cm into the soil.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import struct

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ASSET = "cheiridopsis_succulent"
SOURCE = ROOT / "SourceAssets" / "polyhaven" / ASSET / f"{ASSET}_1k.gltf"
SCALE = 1.6  # Existing cover.json footprint
SLOTS = (ASSET, ASSET + "_flower")


@dataclass
class Part:
    xyz: np.ndarray
    normal: np.ndarray
    uv: np.ndarray
    triangles: np.ndarray


def read_part(doc, data, primitive, slot):
    """Accept the original uncompressed LOD0 layout. Reject unhandled attributes."""
    attrs = primitive["attributes"]
    if (set(attrs) != {"POSITION", "NORMAL", "TEXCOORD_0"} or primitive.get("mode", 4) != 4
            or primitive["material"] != slot or doc["materials"][slot]["name"] != SLOTS[slot]):
        raise ValueError("Unexpected plant geometry or material")

    def read(index, width):
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        dtype, kind, shape = (("<u2", 5123, "SCALAR") if width == 1 else ("<f4", 5126, f"VEC{width}"))
        offset = a.get("byteOffset", 0)
        size = a["count"] * width * np.dtype(dtype).itemsize
        if (view["buffer"] != 0 or "byteStride" in view or "sparse" in a
                or (a["componentType"], a["type"]) != (kind, shape)
                or offset < 0 or size < 1 or offset + size > view["byteLength"]):
            raise ValueError("Unexpected scan accessor")
        values = np.frombuffer(data, dtype, count=a["count"] * width, offset=view.get("byteOffset", 0) + offset)
        return values.reshape(-1, width)

    part = Part(read(attrs["POSITION"], 3), read(attrs["NORMAL"], 3), read(attrs["TEXCOORD_0"], 2),
                read(primitive["indices"], 1).reshape(-1, 3))
    if (len(part.xyz) != len(part.normal) or len(part.xyz) != len(part.uv)
            or not np.array_equal(np.unique(part.triangles), np.arange(len(part.xyz)))
            or not all(np.isfinite(a).all() for a in (part.xyz, part.normal, part.uv))):
        raise ValueError("Unexpected vertex data")
    return part


def islands(part):
    """Label connected pieces at exact shared positions without welding UVs or normals."""
    points, index = np.unique(part.xyz, axis=0, return_inverse=True)
    index = index.reshape(-1)
    edges = index[part.triangles]
    labels = np.arange(len(points))
    while True:
        old = labels.copy()
        # Propagate the smallest component label to all faces and compress chains.
        minima = labels[edges].min(axis=1)
        for edge in edges.T:
            np.minimum.at(labels, edge, minima)
        labels = labels[labels]
        if np.array_equal(labels, old):
            return np.unique(labels[index], return_inverse=True)[1].reshape(-1)


def strip_pad(body):
    """All nine sizes share one detached 209-vertex dirt island in the atlas.

    Several live leaves overlap its UV bounding box. Require an entire
    connected component inside the *circular* chart and validate its shape.
    """
    labels = islands(body)
    inside = np.linalg.norm(body.uv - [.232525, .856581], axis=1) < .145
    selected = np.unique(labels[inside])
    if len(selected) != 1 or not np.array_equal(inside, labels == selected[0]):
        raise ValueError("Soil chart must be one detached island")
    faces = inside[body.triangles].all(axis=1)
    pad = body.xyz[inside]
    x, y, z = np.ptp(pad, axis=0)
    if (len(pad) != 209 or faces.sum() != 384 or min(x, z) < .115
            or y > .25 * max(x, z) or np.max(np.abs(pad[:, 1])) > .05):
        raise ValueError("Unexpected soil topology or dimensions")
    keep = ~inside
    remap = np.cumsum(keep) - 1
    return Part(body.xyz[keep], body.normal[keep], body.uv[keep],
                remap[body.triangles[~faces]].astype("<u2"))


def bloom_stem(body, labels, bloom_xyz):
    """Pair each petal cluster to the nearest distinct stalk in the original pose."""
    closest = np.full(len(body.xyz), np.inf)
    # Bound temporary storage for the largest plant.
    for start in range(0, len(bloom_xyz), 8):
        gap = bloom_xyz[start:start+8, None, :] - body.xyz
        closest = np.minimum(closest, np.sum(gap * gap, axis=2).min(axis=0))
    distance = np.full(int(labels.max()) + 1, np.inf)
    np.minimum.at(distance, labels, np.sqrt(closest))
    stem = int(distance.argmin())
    # In these scans every bloom is within 3.1 mm of its support. The next
    # closest piece is at least 2.8 times farther away on every plant.
    if distance[stem] > .0035 or np.partition(distance, 1)[1] < 2 * distance[stem]:
        raise ValueError("Missing or ambiguous flower stem")
    return stem


def seat(parts):
    """Rigidly lower raised leaves to the former soil plane. Keep buried tips."""
    original = np.vstack([part.xyz for part in parts]).astype(np.float64)
    centre = (original.max(axis=0) + original.min(axis=0)) * .5
    centre[1] = 0.
    body = strip_pad(parts[0])
    labels = islands(body)
    roots = np.full(int(labels.max()) + 1, np.inf)
    np.minimum.at(roots, labels, body.xyz[:, 1])
    drop = np.maximum(roots, 0.)

    def shift(part, offsets):
        xyz = part.xyz - centre
        xyz[:, 1] -= offsets
        return Part((xyz * SCALE).astype("<f4"), part.normal, part.uv, part.triangles)

    clean = [shift(body, drop[labels])]
    stems = []
    if len(parts) == 2:
        flowers = parts[1]
        petals = islands(flowers)
        for cluster in range(int(petals.max()) + 1):
            stems.append(bloom_stem(body, labels, flowers.xyz[petals == cluster]))
        if len(set(stems)) != len(stems):
            raise ValueError("Multiple blooms assigned to the same support")
        clean.append(shift(flowers, drop[np.array(stems)[petals]]))
    old_height = (roots - original[:, 1].min()) * SCALE
    stats = dict(root_count=len(roots), bloom_count=len(stems), soil_triangles_removed=384,
                 unseated_after_old_2cm_sink=int((old_height > .02).sum()),
                 max_root_drop_m=round(float(drop.max() * SCALE), 6),
                 below_plane_m=round(float(-clean[0].xyz[:, 1].min()), 6))
    return clean, stats


def encode_glb(name, parts):
    """One transform-free Y-up mesh with separately assignable slots."""
    payload = bytearray()
    views, accessors, materials, primitives = [], [], [], []

    def append(values, width, position=False):
        index = len(views)
        raw = np.ascontiguousarray(values, dtype="<u2" if width == 1 else "<f4").tobytes()
        views.append(dict(buffer=0, byteOffset=len(payload), byteLength=len(raw),
                          target=34963 if width == 1 else 34962))
        a = dict(bufferView=index, componentType=5123 if width == 1 else 5126,
                 count=values.size // width, type="SCALAR" if width == 1 else f"VEC{width}")
        if position:
            a.update(min=values.min(axis=0).tolist(), max=values.max(axis=0).tolist())
        accessors.append(a)
        payload.extend(raw)
        payload.extend(b"\0" * (-len(payload) % 4))
        return index

    for slot, part in enumerate(parts):
        material = dict(name=SLOTS[slot], doubleSided=True, alphaMode="OPAQUE",
                        pbrMetallicRoughness=dict(metallicFactor=0.))
        if slot:
            material.update(alphaMode="MASK", alphaCutoff=.35)
        materials.append(material)
        attrs = dict(POSITION=append(part.xyz, 3, True), NORMAL=append(part.normal, 3),
                     TEXCOORD_0=append(part.uv, 2))
        primitives.append(dict(attributes=attrs, indices=append(part.triangles, 1), material=slot))
    doc = dict(asset=dict(version="2.0", generator="Kharis desert succulents"),
               scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=name, mesh=0)],
               meshes=[dict(name=name, primitives=primitives)], materials=materials,
               accessors=accessors, bufferViews=views, buffers=[dict(byteLength=len(payload))])
    header = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode()
    header += b" " * (-len(header) % 4)
    return (struct.pack("<4sIII4s", b"glTF", 2, 28 + len(header) + len(payload), len(header), b"JSON")
            + header + struct.pack("<I4s", len(payload), b"BIN\0") + payload)


def build(source, out):
    raw = source.read_bytes()
    doc = json.loads(raw)
    data = (source.parent / f"{ASSET}.bin").read_bytes()
    if doc["buffers"] != [dict(uri=f"{ASSET}.bin", byteLength=len(data))]:
        raise ValueError("Expected the original external LOD0 buffer")
    nodes = {node["name"]: node for node in doc["nodes"]}
    names = [f"{ASSET}_{letter}" for letter in "abcdefghi"]
    if len(doc["nodes"]) != len(names) or set(nodes) != {name + "_LOD0" for name in names}:
        raise ValueError("Expected the nine Cheiridopsis source variants")
    variants, files = [], {}
    for name in names:
        node = nodes[name + "_LOD0"]
        primitives = doc["meshes"][node["mesh"]]["primitives"]
        if set(node) - {"mesh", "name", "translation"} or len(primitives) != (2 if name[-1] in "deghi" else 1):
            raise ValueError(f"{name}: unexpected transform or slot count")
        parts = [read_part(doc, data, primitive, s) for s, primitive in enumerate(primitives)]
        clean, stats = seat(parts)
        size = np.ptp(np.vstack([p.xyz for p in clean]), axis=0)
        filename = name + ".glb"
        files[filename] = encode_glb(name, clean)
        variants.append(dict(name=name, file=filename, mesh="SM_aridplant_" + name,
                             source_triangles=sum(len(p.triangles) for p in parts),
                             triangles=sum(len(p.triangles) for p in clean),
                             size_m=[round(float(size[i]), 6) for i in (0, 2, 1)],
                             slots=list(SLOTS[:len(clean)]), **stats))
    report = dict(source=f"{ASSET}/{source.name}", source_sha256=hashlib.sha256(raw).hexdigest(),
                  buffer_sha256=hashlib.sha256(data).hexdigest(), scale=SCALE,
                  pivot="Y-up metres, XZ footprint centre, Y=0 at root contact. Preserve negative Y.",
                  size_order="width, depth, height", variants=variants)
    # Validate the entire set before writing anything. Leave other output files alone.
    out.mkdir(parents=True, exist_ok=True)
    for filename, payload in files.items():
        (out / filename).write_bytes(payload)
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", type=Path, default=SOURCE, help="Original Poly Haven .gltf")
    parser.add_argument("--out", type=Path, required=True, help="Destination for the GLBs and report.json")
    args = parser.parse_args()
    report = build(args.source, args.out)
    for row in report["variants"]:
        print(f"{row['file']}  {row['triangles']} tris  {row['root_count']} roots  {row['bloom_count']} blooms")
    print(args.out / "report.json")


if __name__ == "__main__":
    main()
