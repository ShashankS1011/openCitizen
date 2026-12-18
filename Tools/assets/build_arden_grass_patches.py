#!/usr/bin/env python3
"""Bake Arden's existing opaque GLB tufts into full-density Nanite patches.

Run with system Python and NumPy, then run Tools/unreal/import_arden_grass_patches.py
in the editor. Each pack retains its own atlas, vertex colours and material slot.
Coordinates remain glTF metres, Y up, with the native soil plane at Y = 0.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import struct

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path("/mnt/ue58/nanite_foliage_batch_out/arden")
OUTPUT = ROOT / "Intermediate/ArdenGrassPatches"
TARGET = "/Game/Planet/GrassPatches"
# Pack, expected LOD0 count, tall pasture. Match the native SM_MS names from
# megascans_catalog.json, including the lower-cased Quixel suffix.
PACKS = {
    "wild_grass_vlkhcbxia": (8, False),
    "rough_meadow_grass_skfjj": (5, True),
    "wild_grass_vczndjqja": (8, True),
    "swamp_grass_tefocd1r": (8, False),
}
PITCH_M = 1.8
ROOT_RADIUS_M = PITCH_M / math.sqrt(math.pi)
# The 50 positions approximate the 0.30 / 0.48 / 0.85 m near, mid and far
# mixture by inverse area. Scale and bounds normalization follow PlanetActor.
BANDS = (
    dict(name="near", count=33, scale=(.78, 1.18), meadow=(.38, 1.38), pasture=(.78, 1.12)),
    dict(name="mid", count=13, scale=(.72, 1.12), meadow=(.42, 1.68), pasture=(.84, 1.24)),
    dict(name="far", count=4, scale=(.75, 1.15), meadow=(.46, 2.35), pasture=(.90, 1.38)),
)
COUNT = sum(b["count"] for b in BANDS)
NORMALIZATION = {"meadow": (.30, .75, 1.08), "pasture": (.35, .65, 1.12)}
MIN_ROOT_DEPTH_M = .003
# These are the original Blender opaque pack encodings. A future format
# change must be handled explicitly before discarding or quantizing any data.
LAYOUT = {
    "POSITION": ("VEC3", 5126, False),
    "NORMAL": ("VEC3", 5126, False),
    "TEXCOORD_0": ("VEC2", 5126, False),
    "COLOR_0": ("VEC4", 5123, True),
}
DTYPES = {5126: "<f4", 5123: "<u2", 5125: "<u4"}


def package_names(pack):
    suffix = "".join(part.capitalize() for part in pack.split("_"))
    return (f"/Game/Art/Megascans/Plants/Arden/{suffix}/SM_MS_{suffix}",
            f"{TARGET}/SM_Patch_MS_{suffix}")


def read_glb(path):
    """Read one untransformed opaque LOD0. Preserve normalized U16 colour bits."""
    data = path.read_bytes()
    magic, version, size, n, tag = struct.unpack_from("<4sIII4s", data)
    if (magic, version, size, tag) != (b"glTF", 2, len(data), b"JSON"):
        raise ValueError(f"{path}: expected glTF 2.0 binary")
    doc = json.loads(data[20:20+n])
    length, chunk = struct.unpack_from("<I4s", data, 20+n)
    binary = memoryview(data)[28+n:]
    if chunk != b"BIN\0" or length != len(binary):
        raise ValueError(f"{path}: bad binary chunk")
    if (len(doc["nodes"]) != 1 or doc["nodes"][0].get("mesh") != 0
            or set(doc["nodes"][0]) - {"name", "mesh"}
            or len(doc["meshes"]) != 1 or len(doc["meshes"][0]["primitives"]) != 1):
        raise ValueError(f"{path}: expected a single mesh with transforms applied")
    prim = doc["meshes"][0]["primitives"][0]
    if prim.get("mode", 4) != 4 or prim["attributes"].keys() != LAYOUT.keys() or "targets" in prim:
        raise ValueError(f"{path}: unsupported primitive or vertex attributes")
    material = doc["materials"][prim["material"]]
    if material.get("alphaMode", "OPAQUE") != "OPAQUE" or doc.get("textures"):
        raise ValueError(f"{path}: expected an untextured opaque slot for the source material")

    def unpack(index, name):
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        kind = a["componentType"]
        schema = (a["type"], kind, a.get("normalized", False))
        if name == "indices":
            if schema not in (("SCALAR", 5123, False), ("SCALAR", 5125, False)):
                raise ValueError(f"{path}: unsupported index array")
        elif schema != LAYOUT[name]:
            raise ValueError(f"{path}: unsupported {name} layout {schema}")
        dtype = np.dtype(DTYPES[kind])
        width = 1 if name == "indices" else int(a["type"][-1])
        stride = view.get("byteStride", dtype.itemsize * width)
        offset = a.get("byteOffset", 0)
        last = offset + (a["count"] - 1) * stride + dtype.itemsize * width
        if ("sparse" in a or view["buffer"] != 0 or a["count"] <= 0 or last > view["byteLength"]
                or stride < dtype.itemsize * width):
            raise ValueError(f"{path}: invalid {name} accessor")
        return np.ndarray((a["count"], width), dtype, binary, view.get("byteOffset", 0) + offset,
                          strides=(stride, dtype.itemsize))

    arrays = {k: unpack(i, k) for k, i in prim["attributes"].items()}
    indices = unpack(prim["indices"], "indices").ravel()
    count = len(arrays["POSITION"])
    if (len(indices) % 3 or indices.max() >= count or
            any(len(v) != count or not np.isfinite(v).all() for v in arrays.values())):
        raise ValueError(f"{path}: invalid triangles or attributes")
    return arrays, indices


def encode_glb(name, arrays, indices):
    """One indexed triangle primitive, one opaque material, 32-bit offsets."""
    payload = bytearray()
    accessors, views = [], []

    def append(array, layout, target):
        shape, kind, normalized = layout
        raw = np.ascontiguousarray(array, dtype=DTYPES[kind]).tobytes()
        index = len(views)
        views.append(dict(buffer=0, byteOffset=len(payload), byteLength=len(raw), target=target))
        item = dict(bufferView=index, componentType=kind, count=len(array), type=shape)
        if normalized:
            item["normalized"] = True
        if index == 0:
            item.update(min=array.min(axis=0).tolist(), max=array.max(axis=0).tolist())
        accessors.append(item)
        payload.extend(raw)
        payload.extend(b"\0" * (-len(payload) % 4))
        return index

    attrs = {k: append(arrays[k], layout, 34962) for k, layout in LAYOUT.items()}
    prim = dict(attributes=attrs, indices=append(indices, ("SCALAR", 5125, False), 34963), material=0)
    doc = dict(asset=dict(version="2.0", generator="Arden grass patches"),
               scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=name, mesh=0)],
               meshes=[dict(name=name, primitives=[prim])],
               materials=[dict(name="M_OpaqueNanite_Foliage", doubleSided=True, alphaMode="OPAQUE")],
               accessors=accessors, bufferViews=views, buffers=[dict(byteLength=len(payload))])
    header = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode()
    header += b" " * (-len(header) % 4)
    return (struct.pack("<4sIII4s", b"glTF", 2, 28 + len(header) + len(payload), len(header), b"JSON")
            + header + struct.pack("<I4s", len(payload), b"BIN\0") + payload)


def root_positions(rng):
    """Best-of-eight disk samples break up rows under arbitrary patch yaw."""
    roots = []
    for _ in range(COUNT):
        candidates = []
        for _ in range(8):
            radius = ROOT_RADIUS_M * math.sqrt(rng.random())
            angle = math.tau * rng.random()
            x, z = radius * math.cos(angle), radius * math.sin(angle)
            gap = min(((a-x)**2 + (b-z)**2 for a, b in roots), default=1.)
            candidates.append((gap, x, z))
        roots.append(max(candidates, key=lambda c: c[0])[1:])
    return roots


def bake(pack, paths, out):
    """Use VarA as the dominant silhouette and interleave all sibling scans."""
    _, tall = PACKS[pack]
    group = "pasture" if tall else "meadow"
    source, target = package_names(pack)
    primary = next((p for p in paths if p.name.endswith("_VarA_OpaqueNanite.glb")), None)
    if primary is None:
        raise ValueError(f"{pack}: primary variant VarA missing")
    loaded = {p: read_glb(p) for p in sorted(paths)}
    variants = [p for p in loaded if p != primary] * 2
    variants += [primary] * (COUNT - len(variants))
    seed = int.from_bytes(hashlib.sha256(pack.encode()).digest()[:8], "little")
    rng = random.Random(seed)
    rng.shuffle(variants)
    bands = [band for band in BANDS for _ in range(band["count"])]
    rng.shuffle(bands)
    arrays = {key: [] for key in LAYOUT}
    faces, placements = [], []
    base = 0
    for (x, z), band, path in zip(root_positions(rng), bands, variants):
        attr, idx = loaded[path]
        pos = attr["POSITION"]
        bottom = float(pos[:, 1].min())
        height = float(pos[:, 1].max()) - bottom
        target_h, width = band[group]
        low_h, lo, hi = NORMALIZATION[group]
        size = rng.uniform(*band["scale"])
        sy = size * min(hi, max(lo, target_h / max(height, low_h)))
        sx = size * width
        yaw = math.tau * rng.random()
        c, s = math.cos(yaw), math.sin(yaw)
        rotation = np.array([[c, 0., s], [0., 1., 0.], [-s, 0., c]])
        stretch = np.array([sx, sy, sx])
        # Keep the native soil line. Some variants have buried roots already,
        # others need a few millimetres of downward correction to touch soil.
        dy = min(0., -MIN_ROOT_DEPTH_M - bottom * sy)
        points = (pos * stretch) @ rotation.T + (x, dy, z)
        normals = (attr["NORMAL"] / stretch) @ rotation.T
        lengths = np.linalg.norm(normals, axis=1, keepdims=True)
        if np.any(lengths < 1.e-6):
            raise ValueError(f"{path}: degenerate normals")
        arrays["POSITION"].append(points.astype("<f4"))
        arrays["NORMAL"].append((normals / lengths).astype("<f4"))
        arrays["TEXCOORD_0"].append(attr["TEXCOORD_0"])
        arrays["COLOR_0"].append(attr["COLOR_0"])
        faces.append(idx.astype("<u4") + base)
        base += len(pos)
        placements.append(dict(variant=path.name, band=band["name"], anchor_m=[x, dy, z],
                               yaw_rad=yaw, lateral_scale=sx, height_scale=sy))
    mesh = {k: np.concatenate(v) for k, v in arrays.items()}
    indices = np.concatenate(faces)
    label = target.rsplit("/", 1)[-1]
    glb = encode_glb(label, mesh, indices)
    file = out / f"{label}.glb"
    file.write_bytes(glb)
    low, high = mesh["POSITION"].min(axis=0), mesh["POSITION"].max(axis=0)
    sources = [dict(file=p.name, count=variants.count(p), triangles=len(loaded[p][1]) // 3,
                    size_m=np.ptp(loaded[p][0]["POSITION"], axis=0).tolist()) for p in loaded]
    return dict(pack=pack, source=source, target=target, group=group, file=file.name,
                sha256=hashlib.sha256(glb).hexdigest(), seed=seed, vertices=base, triangles=len(indices) // 3,
                size_m=(high-low).tolist(), bottom_m=float(low[1]), sources=sources, placements=placements)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source-root", type=Path, default=SOURCE)
    cli.add_argument("--out-dir", type=Path, default=OUTPUT)
    cli.add_argument("--pack", choices=PACKS, action="append", help="Only build the selected pack(s)")
    args = cli.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    plan = dict(pitch_m=PITCH_M, root_radius_m=ROOT_RADIUS_M, tufts=COUNT, tufts_per_m2=COUNT / PITCH_M**2,
                min_root_depth_m=MIN_ROOT_DEPTH_M, bands=BANDS, normalization=NORMALIZATION)
    print(json.dumps(plan))
    records = []
    for pack in dict.fromkeys(args.pack or PACKS):
        paths = sorted((args.source_root / pack / "variants").glob("SM_*_OpaqueNanite.glb"))
        if len(paths) != PACKS[pack][0]:
            raise RuntimeError(f"{pack}: found {len(paths)} GLBs, expected {PACKS[pack][0]}")
        result = bake(pack, paths, args.out_dir)
        records.append(result)
        print(json.dumps({k: v for k, v in result.items() if k != "placements"}), flush=True)
    target = args.out_dir / "manifest.json"
    target.write_text(json.dumps(dict(version=1, plan=plan, patches=records), indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(records)} patches and {target}")


if __name__ == "__main__":
    main()
