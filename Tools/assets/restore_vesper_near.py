#!/usr/bin/env python3
"""Restore the seven original grass_medium_01 close-up variants' split normals.

    python3 Tools/assets/restore_vesper_near.py --out SourceAssets/generated/grass_blades/near

Uses the local CC0 Poly Haven glTF and the seven existing prepared GLBs.
The Blender reduction preserves triangle order but splits a few vertices.
Recover the exact source correspondence via triangle corners. Check every
UV and pivot-relative position before changing only the NORMAL bytes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct

import numpy as np

if __package__:
    from .prepare_vesper_clumps import ASSET, BUFFER_SHA256, default_source
else:
    from prepare_vesper_clumps import ASSET, BUFFER_SHA256, default_source


NAMES = ("tall_a", "tall_b", "tall_c", "small_a", "small_b", "mid_b", "mid_c")


def mesh(doc, binary, node):
    if set(node) - {"name", "translation", "mesh"}:
        raise ValueError("Expected a translation-only source")
    part, = doc["meshes"][node["mesh"]]["primitives"]
    attrs = part["attributes"]
    if part.get("mode", 4) != 4 or set(attrs) - {"POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0"}:
        raise ValueError("Unexpected triangle mesh layout")

    def read(index, width):
        a = doc["accessors"][index]
        v = doc["bufferViews"][a["bufferView"]]
        kind, shape, dt = (5123, "SCALAR", "<u2") if width == 1 else (5126, f"VEC{width}", "<f4")
        if (a["componentType"] != kind or a["type"] != shape or "sparse" in a
                or v["buffer"] != 0 or "byteStride" in v or a.get("byteOffset", 0)
                or v["byteLength"] != a["count"] * width * np.dtype(dt).itemsize):
            raise ValueError("Unsupported accessor layout")
        return np.frombuffer(binary, dt, a["count"] * width, v.get("byteOffset", 0)).reshape(-1, width)

    return (read(attrs["POSITION"], 3), read(attrs["NORMAL"], 3),
            read(attrs["TEXCOORD_0"], 2), read(part["indices"], 1).ravel())


def decode(data, name):
    magic, version, total, n, kind = struct.unpack_from("<4sIII4s", data)
    if (magic, version, total, kind) != (b"glTF", 2, len(data), b"JSON"):
        raise ValueError("Bad prepared GLB")
    doc = json.loads(data[20:20+n])
    length, kind = struct.unpack_from("<I4s", data, 20+n)
    binary = memoryview(data)[28+n:]
    if length != len(binary) or kind != b"BIN\0" or len(doc["nodes"]) != 1:
        raise ValueError("Unexpected GLB chunks")
    node, = doc["nodes"]
    if node != {"mesh": 0, "name": name}:
        raise ValueError(f"{name}: wrong slot or transformed pivot")
    primitive, = doc["meshes"][0]["primitives"]
    attrs = primitive["attributes"]
    if (set(attrs) != {"POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0"}
            or not doc["accessors"][attrs["COLOR_0"]].get("normalized")
            or len({doc["accessors"][a]["bufferView"] for a in attrs.values()}) != 4):
        raise ValueError("Expected the original vertex color layout and separate attributes")
    return mesh(doc, binary, node)


def restore(data, name, scan):
    xyz, normals, uv, faces = scan
    result = bytearray(data)
    old_xyz, old_normals, old_uv, old_faces = decode(result, name)
    if len(faces) != len(old_faces) or len(old_xyz) != len(old_normals):
        raise ValueError(f"{name}: topology changed")
    mapping = np.full(len(old_xyz), -1, dtype=np.int32)
    mapping[old_faces] = faces
    if (np.any(mapping < 0) or not np.array_equal(mapping[old_faces], faces)
            or not np.array_equal(np.unique(mapping), np.arange(len(xyz)))):
        raise ValueError(f"{name}: triangle corners disagree")
    if not np.array_equal(old_uv, uv[mapping]):
        raise ValueError(f"{name}: source UV seam mismatch")
    source = xyz.astype(float) * 1.7
    center = (source.max(axis=0) + source.min(axis=0)) * .5
    center[1] = source[:, 1].min()
    error = np.linalg.norm(old_xyz - (source[mapping] - center), axis=1).max()
    if not np.isfinite(error) or error > 5.e-7:
        raise ValueError(f"{name}: unexpected pivot, scale or geometry")
    before = float(old_normals[:, 1].mean())
    old_normals[:] = normals[mapping]
    size = np.ptp(old_xyz.astype(float), axis=0)
    stats = dict(name=name, file=name + ".glb", mesh="SM_" + name, triangles=len(faces)//3,
                 size_m=size[[0, 2, 1]].round(6).tolist(), split_vertices=len(old_xyz) - len(xyz),
                 max_position_error_m=round(float(error), 10), old_mean_y=round(before, 6),
                 new_mean_y=round(float(old_normals[:, 1].mean()), 6))
    return bytes(result), stats


def build(source, prepared, out):
    if prepared.resolve() == out.resolve():
        raise ValueError("Use a separate output directory to preserve the original near meshes")
    doc = json.loads(source.read_text())
    raw = (source.parent / f"{ASSET}.bin").read_bytes()
    if hashlib.sha256(raw).hexdigest() != BUFFER_SHA256:
        raise ValueError("Unexpected grass_medium_01 revision")
    nodes = {node["name"]: node for node in doc["nodes"]}
    files, rows = {}, []
    for key in NAMES:
        name = "grass_near_" + key
        scan = mesh(doc, raw, nodes[f"{ASSET}_{key}_LOD0"])
        path = prepared / f"{name}.glb"
        files[path.name], stats = restore(path.read_bytes(), name, scan)
        rows.append(stats)
    report = dict(source=f"{ASSET}/{source.name}", buffer_sha256=BUFFER_SHA256,
                  change="Only the NORMAL buffer changed.", variants=rows)
    out.mkdir(parents=True, exist_ok=True)
    for filename, contents in files.items():
        (out / filename).write_bytes(contents)
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=default_source())
    parser.add_argument("--prepared", type=Path, help="Defaults to SourceAssets/prepared/grass")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    prepared = args.prepared or args.source.parents[2] / "prepared/grass"
    for row in build(args.source, prepared, args.out)["variants"]:
        print(row["name"], row["triangles"], "tris, mean up", row["old_mean_y"], "->", row["new_mean_y"])


if __name__ == "__main__":
    main()
