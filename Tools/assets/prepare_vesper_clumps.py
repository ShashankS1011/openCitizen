#!/usr/bin/env python3
"""Restore the ten grass_medium_01 fallback billboards as real rooted crowns.

    python3 Tools/assets/prepare_vesper_clumps.py --out SourceAssets/generated/grass_blades/crowns

Requires NumPy and the local Poly Haven CC0 grass_medium_01 1K glTF + buffer.
No image paths or texture resolution are baked into the GLBs. The original
UVs address the same atlas as the seven near meshes. Each output is one
Y-up mesh in metres, with one 'grass' slot and one pivot at soil level.
Use the terrain normal at the pivot. Retain the original slot name, layer
weight, density, random draw, pitch, scale logic and terrain contact offset.

The old cards used wider world X/Y multipliers at each band. We encode
narrower unstretched crowns in object space so proportions after scaling
are similar to the scans. The nominal sizes in the report use the live
runtime transforms at EffScale=1, grassSpread=.78 and grassHeight=.66
including alpine biome factors. They are illustrative, not fixed sizes.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from random import Random
import struct

import numpy as np


ASSET = "grass_medium_01"
BUFFER_SHA256 = "f4587cabdb96a2e96d8be644923dc954a248edfaaa717a0ff224cacb898bee1f"
# No raised seed-head cards. Every island in these three tufts is an
# individual blade with a root within 6.6 mm of or below the soil plane.
TUFTS = {"A": ("large_a", 6422, 311), "C": ("large_c", 5945, 247), "M": ("mid_c", 1466, 61)}
# Existing slots, stable seeds, real scans, transverse and vertical scale.
SLOTS = {
    "grass_mid_a": (4377, "A",   1.47, 4.16),
    "grass_mid_b": (4378, "AC",  1.48, 4.22),
    "grass_mid_c": (4379, "CA",  1.23, 3.92),
    "grass_mid_d": (4380, "ACA", 1.60, 4.33),
    "grass_mid_e": (4381, "CAM", 1.46, 4.14),
    "grass_far_a": (4382, "AC",    1.13, 5.60),
    "grass_far_b": (4383, "ACA",   1.34, 5.65),
    "grass_far_c": (4384, "CAM",   1.33, 5.79),
    "grass_far_d": (4385, "ACACA", 1.47, 5.89),
    "grass_far_e": (4386, "ACAM",  1.46, 5.86),
}
# The flat radial sheets used to cross at the origin. Keep that same
# centre and break the outline into offset tufts within the shared mesh.
OFFSETS = {
    1: ((0., 0.),),
    2: ((-.52, -.08), (.52, .08)),
    3: ((-.95, -.16), (-.03, .34), (.98, -.18)),
    4: ((-.97, -.21), (-.33, .51), (.41, -.41), (.89, .11)),
    5: ((-1.12, -.15), (-.45, .60), (-.10, -.34), (.52, .08), (1.15, -.24)),
}


@dataclass
class Tuft:
    xyz: np.ndarray
    normal: np.ndarray
    uv: np.ndarray
    triangles: np.ndarray
    labels: np.ndarray
    roots: np.ndarray


def blade_roots(xyz, triangles):
    """Find exact connected pieces across UV seams without welding the mesh."""
    points, index = np.unique(xyz, axis=0, return_inverse=True)
    index = index.reshape(-1)
    edges = index[triangles]
    ids = np.arange(len(points))
    while True:
        previous = ids.copy()
        lowest = ids[edges].min(axis=1)
        for vertices in edges.T:
            np.minimum.at(ids, vertices, lowest)
        ids = ids[ids]
        if np.array_equal(previous, ids):
            break
    labels = np.unique(ids[index], return_inverse=True)[1].reshape(-1)
    roots = np.full(int(labels.max()) + 1, np.inf)
    np.minimum.at(roots, labels, xyz[:, 1])
    return labels, roots


def read_scans(source):
    data = (source.parent / f"{ASSET}.bin").read_bytes()
    if hashlib.sha256(data).hexdigest() != BUFFER_SHA256:
        raise ValueError("Unexpected grass_medium_01 geometry revision")
    doc = json.loads(source.read_text())
    nodes = {node["name"]: node for node in doc["nodes"]}

    def read(index, width):
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        dtype, kind, shape = ("<u2", 5123, "SCALAR") if width == 1 else ("<f4", 5126, f"VEC{width}")
        if (a["type"] != shape or a["componentType"] != kind or "sparse" in a
                or view["buffer"] != 0 or "byteStride" in view):
            raise ValueError("Unsupported scan layout")
        return np.frombuffer(data, dtype=dtype, count=a["count"] * width,
                             offset=view.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, width)

    scans = {}
    for code, (key, expected_triangles, expected_roots) in TUFTS.items():
        node = nodes[f"{ASSET}_{key}_LOD0"]
        if set(node) - {"name", "translation", "mesh"}:
            raise ValueError(f"Unexpected {key} transform")
        primitive, = doc["meshes"][node["mesh"]]["primitives"]
        attr = primitive["attributes"]
        if (set(attr) != {"POSITION", "NORMAL", "TEXCOORD_0"} or primitive.get("mode", 4) != 4
                or doc["materials"][primitive["material"]]["name"] != ASSET):
            raise ValueError(f"Unexpected {key} primitive")
        xyz = read(attr["POSITION"], 3).astype(np.float64)
        normals = read(attr["NORMAL"], 3)
        uv = read(attr["TEXCOORD_0"], 2)
        tri = read(primitive["indices"], 1).reshape(-1, 3).astype(np.int32)
        labels, roots = blade_roots(xyz, tri)
        if (len(tri) != expected_triangles or len(roots) != expected_roots or roots.max() > .0066
                or not np.array_equal(np.unique(tri), np.arange(len(xyz)))):
            raise ValueError(f"{key}: expected individual rooted blades")
        # Only shift the raised basal ends, rigidly moving each complete
        # blade. Keep authored roots below ground and all UV/normal seams.
        xyz[:, 1] -= np.maximum(roots[labels], 0.)
        scans[code] = Tuft(xyz, normals, uv, tri, labels, roots)
    return scans


def crown(slot, scans):
    seed, pattern, across, height = SLOTS[slot]
    rand = Random(seed).uniform
    positions, normals, coords, colors, triangles, parts = [], [], [], [], [], []
    vertex = 0
    for code, (x, z) in zip(pattern, OFFSETS[len(pattern)]):
        tuft = scans[code]
        scale = np.array([across * rand(.92, 1.10), height * rand(.89, 1.08), across * rand(.93, 1.08)])
        phi = rand(0., math.tau)
        c, s = math.cos(phi), math.sin(phi)
        rotation = np.array([[c, 0., -s], [0., 1., 0.], [s, 0., c]])
        offset = np.array([x * .245 * across, -.003, z * .245 * across])
        xyz = (tuft.xyz * scale) @ rotation + offset
        # Preserve the authored normal field with the inverse transpose.
        normal = (tuft.normal / scale) @ rotation
        normal /= np.linalg.norm(normal, axis=1, keepdims=True)
        # Match the near meshes' normalized U16 vertex color ABI.
        rgba = np.empty((len(xyz), 4), dtype="<u2")
        rgba[:, 0] = np.rint(np.clip(xyz[:, 1] / xyz[:, 1].max(), 0., 1.) * 65535)
        rgba[:, 1:] = (32768, 0, 65535)
        positions.append(xyz)
        normals.append(normal)
        coords.append(tuft.uv)
        colors.append(rgba)
        triangles.append(tuft.triangles + vertex)
        vertex += len(xyz)
        parts.append(dict(scan=TUFTS[code][0], scale_xyz=scale.round(6).tolist(),
                          yaw_rad=round(phi, 6), offset_xyz_m=offset.round(6).tolist()))
    arrays = {"POSITION": np.vstack(positions).astype("<f4"), "NORMAL": np.vstack(normals).astype("<f4"),
              "TEXCOORD_0": np.vstack(coords), "COLOR_0": np.vstack(colors)}
    return arrays, np.vstack(triangles), parts


def encode(name, arrays, faces):
    if faces.max() >= 65535:
        raise ValueError("Index does not fit in a glTF U16 accessor")
    payload = bytearray()
    accessors, views = [], []

    def append(key, values):
        shape, component = {"POSITION": ("VEC3", 5126), "NORMAL": ("VEC3", 5126),
                            "TEXCOORD_0": ("VEC2", 5126), "COLOR_0": ("VEC4", 5123),
                            "indices": ("SCALAR", 5123)}[key]
        raw = np.ascontiguousarray(values, dtype="<f4" if component == 5126 else "<u2").tobytes()
        index = len(views)
        views.append(dict(buffer=0, byteOffset=len(payload), byteLength=len(raw),
                          target=34963 if key == "indices" else 34962))
        a = dict(bufferView=index, componentType=component, count=len(values), type=shape)
        if key == "COLOR_0":
            a["normalized"] = True
        if key == "POSITION":
            a.update(min=values.min(axis=0).tolist(), max=values.max(axis=0).tolist())
        accessors.append(a)
        payload.extend(raw)
        payload.extend(b"\0" * (-len(payload) % 4))
        return index

    attrs = {key: append(key, values) for key, values in arrays.items()}
    primitive = dict(attributes=attrs, indices=append("indices", faces.ravel()), material=0)
    doc = dict(asset=dict(version="2.0", generator="Vesper grass_medium_01 restoration"),
               scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=name, mesh=0)],
               meshes=[dict(name=name, primitives=[primitive])],
               materials=[dict(name="grass", doubleSided=True, pbrMetallicRoughness=dict(metallicFactor=0.))],
               accessors=accessors, bufferViews=views, buffers=[dict(byteLength=len(payload))])
    header = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode()
    header += b" " * (-len(header) % 4)
    return (struct.pack("<4sIII4s", b"glTF", 2, 28 + len(header) + len(payload), len(header), b"JSON")
            + header + struct.pack("<I4s", len(payload), b"BIN\0") + payload)


def nominal_scale(slot, height, spread=.78, growth=.66):
    """PlanetActor::BuildCoverCell at representative alpine growth and EffScale=1."""
    target, boost = (.42, 1.68) if slot.startswith("grass_mid_") else (.46, 2.35)
    vertical = np.clip(target / max(height, .35), .75, 1.08) * growth
    return np.array([boost * spread, vertical, boost * spread])


def build(source, out):
    scans = read_scans(source)
    files, variants = {}, []
    for name, (_, pattern, _, _) in SLOTS.items():
        attrs, triangles, parts = crown(name, scans)
        xyz = attrs["POSITION"]
        _, roots = blade_roots(xyz, triangles)
        expected = sum(TUFTS[c][2] for c in pattern)
        if len(roots) != expected or roots.max() > -.00299:
            raise ValueError(f"Unexpected contact in {name}")
        size = np.ptp(xyz.astype(float), axis=0)
        nominal = size * nominal_scale(name, size[1])
        filename = name + ".glb"
        files[filename] = encode(name, attrs, triangles)
        variants.append(dict(name=name, file=filename, mesh="SM_" + name,
                             triangles=len(triangles), root_count=expected,
                             size_m=size[[0, 2, 1]].round(6).tolist(),
                             nominal_size_m=nominal[[0, 2, 1]].round(6).tolist(),
                             root_y_m=np.array([roots.min(), roots.max()]).round(6).tolist(),
                             parts=parts))
    report = dict(source=f"{ASSET}/{source.name}", buffer_sha256=BUFFER_SHA256,
                  license="CC0", url=f"https://polyhaven.com/a/{ASSET}",
                  pivot="Y-up metres, zero at soil contact. Preserve negative Y.",
                  size_order="width, depth, height", part_order="X, Y (up), Z",
                  nominal=dict(spread=.78, growth=.66, instance_scale=1.,
                               mid_xy=1.68, far_xy=2.35, mid_target_m=.42, far_target_m=.46),
                  variants=variants)
    out.mkdir(parents=True, exist_ok=True)
    for filename, payload in files.items():
        (out / filename).write_bytes(payload)
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def default_source():
    for parent in Path(__file__).resolve().parents:
        path = parent / "SourceAssets" / "polyhaven" / ASSET / f"{ASSET}_1k.gltf"
        if path.is_file():
            return path
    return Path("SourceAssets") / "polyhaven" / ASSET / f"{ASSET}_1k.gltf"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", type=Path, default=default_source())
    parser.add_argument("--out", type=Path, required=True, help="New output folder for the ten clumps")
    args = parser.parse_args()
    for row in build(args.source, args.out)["variants"]:
        print(row["name"], row["triangles"], "tris", row["root_count"], "blades", row["nominal_size_m"], "m")


if __name__ == "__main__":
    main()
