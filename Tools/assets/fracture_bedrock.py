"""Bake a second set of eight Nanite cliff sources without touching bedrock v1.

From the project root, run python3 -m Tools.assets.fracture_bedrock. An
ordinary C++17 compiler and NumPy are sufficient. This is an offline asset
builder. The engine has no runtime dependency on this code or its compiler.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

from Tools.sites.city_gen_v2.chunk_mesh import _GLB

BASE = Path(__file__).resolve().parents[2] / "SourceAssets/generated"
SOURCE = BASE / "cliffs"
PRIOR = BASE / "bedrock"
OUTPUT = BASE / "bedrock_fractures"
FIELD = Path(__file__).with_name("fracture_field.cpp")
RECIPE = "fracture_v2"
STEP = 0.4
SHARP = 33.0
PARTS = tuple(
    f"{kind}_{letter}"
    for kind, letters in (("megacliff_wall", "abc"), ("shorecliff_ledge", "ab"), ("ridgecrest_spine", "abc"))
    for letter in letters
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def prior_index(directory):
    raw = (directory / "manifest.json").read_bytes()
    obj = json.loads(raw)
    rows = {e["name"]: e for e in obj["meshes"]}
    if (
        obj["schema"] != "bedrock_v1"
        or obj["units"] != "m"
        or obj["step"] != 0.435
        or obj.get("recipe")
        or len(obj["meshes"]) != len(PARTS)
        or set(rows) != set(PARTS)
    ):
        raise ValueError("Expected the original v1 bedrock manifest")
    return digest(raw), rows


def decode(data):
    """Read the single primitive as views into its original glTF stream."""
    magic, version, size, length, kind = struct.unpack_from("<4sIII4s", data)
    if (magic, version, size, kind) != (b"glTF", 2, len(data), b"JSON"):
        raise ValueError("Invalid GLB")
    meta = json.loads(data[20 : 20 + length])
    offset = 28 + length
    if (
        data[offset - 4 : offset] != b"BIN\0"
        or len(meta["nodes"]) != 1
        or set(meta["nodes"][0]) - {"mesh", "name", "extras"}
        or len(meta["meshes"]) != 1
        or len(meta["meshes"][0]["primitives"]) != 1
    ):
        raise ValueError("Expected one baked, indexed primitive")
    primitive = meta["meshes"][0]["primitives"][0]
    if primitive.get("mode", 4) != 4:
        raise ValueError("Expected triangle mode")

    def stream(index):
        acc = meta["accessors"][index]
        view = meta["bufferViews"][acc["bufferView"]]
        dtype = np.dtype({5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[acc["componentType"]])
        n = {"VEC2": 2, "VEC3": 3, "VEC4": 4, "SCALAR": 1}[acc["type"]]
        return np.ndarray(
            (acc["count"], n),
            buffer=data,
            dtype=dtype,
            offset=offset + view.get("byteOffset", 0) + acc.get("byteOffset", 0),
            strides=(view.get("byteStride", n * dtype.itemsize), dtype.itemsize),
        )

    streams = {key: stream(index) for key, index in primitive["attributes"].items()}
    indices = stream(primitive["indices"]).reshape(-1, 3)
    return streams, indices


def local(array):
    """glTF Y up to local Z up. Preserve winding."""
    points = array[:, (0, 2, 1)].copy()
    points[:, 1] *= -1
    return points


def gltf(array):
    data = array[:, (0, 2, 1)].copy()
    data[:, 2] *= -1
    return data


def helper(path):
    if sys.byteorder != "little":
        raise RuntimeError("The binary sculpt helper needs a little-endian host")
    compiler = shlex.split(os.environ.get("CXX", "c++"))
    subprocess.run(
        [*compiler, "-std=c++17", "-O2", "-ffp-contract=off", str(FIELD), "-o", str(path)], check=True
    )
    return path


def sculpt(binary, name, source, *, step=STEP):
    """Stream one closed source in and read one indexed render mesh out."""
    attrs, indices = decode(source)
    points = local(attrs["POSITION"])
    if indices.max() >= len(points) or indices.size > 120000 or points.shape[1] != 3:
        raise ValueError("Unexpected source layout")
    scale = 1.0 if name.startswith("megacliff_") else 0.36
    cmd = [binary, str(PARTS.index(name)), str(step), str(scale), str(SHARP)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
        child.stdin.write(struct.pack("<I", len(indices)))
        child.stdin.write(np.ascontiguousarray(points[indices], dtype="<f4"))
        child.stdin.close()
        header = child.stdout.read(12)
        if len(header) != 12:
            raise RuntimeError(f"Cannot sculpt {name} (status {child.wait()})")
        count, faces, welded = struct.unpack("<III", header)
        if not (3 < welded <= count <= 4000000 and 3 < faces <= 3000000 and faces % 2 == 0):
            child.kill()
            raise ValueError("Invalid render counts")
        attrs = np.empty((count, 8), dtype="<f4")
        tri = np.empty((faces, 3), dtype="<u4")
        if (
            child.stdout.readinto(attrs) != attrs.nbytes
            or child.stdout.readinto(tri) != tri.nbytes
            or child.stdout.read(1)
            or child.wait() != 0
        ):
            raise RuntimeError("Unexpected sculpt payload")
    return attrs, tri, welded, points[indices]


def inspect(attrs, faces, welded, original):
    """Check the post-split render data and physical envelope in bounded tiles."""
    xyz = attrs[:, :3]
    normals = attrs[:, 3:6]
    if (
        np.any(~np.isfinite(attrs))
        or np.max(faces) >= len(xyz)
        or not np.allclose(np.linalg.norm(normals, axis=1), 1.0, atol=2.0e-5)
    ):
        raise ValueError("Invalid positions, indices or normals")
    volume = 0.0
    residual = 0
    for offset in range(0, len(faces), 16384):
        f = faces[offset : offset + 16384]
        t = xyz[f].astype("d")
        cross = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        area = np.linalg.norm(cross, axis=1)
        projected = np.einsum("ijk,ik->ij", normals[f], cross)
        if np.min(area) < 1.0e-10 or np.min(projected) <= 0.0:
            raise ValueError("Collapsed face or inward corner normal")
        uv = attrs[f, 6:8].astype("d")
        u, v = (uv[:, 1:] - uv[:, :1]).transpose(1, 0, 2)
        span = np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]) * 16.0
        if np.min(span / area) < 0.57:
            raise ValueError("UV projection is not the dominant plane at four metres per repeat")
        volume += np.sum(t[:, 0] * np.cross(t[:, 1], t[:, 2])) / 6.0
        z = np.round(t[:, :, 2], 3)
        residual += int(np.sum((np.ptp(z, axis=1) == 0.0) & (z[:, 0] < 0.0)))
    lo, hi = xyz.min(0), xyz.max(0)
    toe = xyz[xyz[:, 2] < lo[2] * 0.87]
    anchor = original.reshape(-1, 3).astype("d")
    dims = np.ptp(anchor, axis=0)
    src = anchor.reshape(-1, 3, 3)
    original_volume = np.sum(src[:, 0] * np.cross(src[:, 1], src[:, 2])) / 6.0
    if (
        lo[2] >= anchor[:, 2].min() * 1.8
        or abs(hi[2] - anchor[:, 2].max()) >= dims[2] * 0.061
        or (np.ptp(toe[:, :2], axis=0) >= dims[:2] * 0.54).any()
        or residual >= 12
        or len(faces) <= 20 * len(original)
        or not 0.68 < volume / original_volume < 1.17
    ):
        raise ValueError(f"Outside surveyed cliff envelope. Root {lo}, crown {hi}, cut {residual}")
    return dict(
        vertices=welded,
        triangles=len(faces),
        euler=welded - len(faces) // 2,
        bounds_min=lo.tolist(),
        bounds_max=hi.tolist(),
        volume_m3=float(volume),
    )


def write(path, name, attrs, faces):
    """Retain one cliff_rock slot, crease splits, UV density and vertex colour."""
    obj = _GLB(name)
    color = (0.33, 0.294, 0.238)
    obj.doc["asset"]["generator"] = "SpaceGame Bedrock Fractures"
    colors = np.empty((len(attrs), 4), dtype=np.uint8)
    colors[:] = np.rint(np.array([*color, 1.0]) * 255.0)
    streams = {
        "POSITION": gltf(attrs[:, :3]),
        "NORMAL": gltf(attrs[:, 3:6]),
        "TEXCOORD_0": attrs[:, 6:8],
        "COLOR_0": colors,
    }
    keys = {k: obj.add(v, position=k == "POSITION") for k, v in streams.items()}
    mesh = obj.doc["meshes"][0]
    mesh["primitives"].append(dict(attributes=keys, indices=obj.add(faces.ravel()), material=0))
    obj.doc["materials"] = [
        dict(
            name="cliff_rock",
            pbrMetallicRoughness=dict(baseColorFactor=[*color, 1.0], metallicFactor=0.0, roughnessFactor=0.84),
        )
    ]
    obj.write(path)
    raw = path.read_bytes()
    restored, indices = decode(raw)
    if (
        not np.array_equal(indices, faces)
        or set(restored) != set(streams)
        or any(not np.array_equal(v, restored[k]) for k, v in streams.items())
    ):
        raise ValueError("Lost geometry, normals or UV data on GLB round trip")
    return digest(raw)


def make_part(binary, name, source, previous, folder):
    filename = name + ".glb"
    raw = (source / filename).read_bytes()
    if previous["original"] != digest(raw) or previous["file"] != filename:
        raise ValueError(f"Source does not match bedrock v1 for {name}")
    print(name, flush=True)
    attrs, faces, welded, old = sculpt(binary, name, raw)
    stats = inspect(attrs, faces, welded, old)
    sha = write(folder / filename, name, attrs, faces)
    return dict(
        name=name,
        file=filename,
        sha256=sha,
        original=digest(raw),
        previous=previous["sha256"],
        render_vertices=len(attrs),
        **stats,
    )


def build(source, prior, output, *, part=None, check=False):
    if output.resolve() in (source.resolve(), prior.resolve()):
        raise ValueError("Keep the original cliffs and v1 sources separate from this bake")
    prior_digest, previous = prior_index(prior)
    if not check:
        output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="bedrock_", dir=None if check else output) as work:
        folder = Path(work)
        binary = helper(folder / "fracture_field")
        records = [
            make_part(binary, name, source, previous[name], folder) for name in ([part] if part else PARTS)
        ]
        files = [q["file"] for q in records]
        if not part:
            doc = dict(
                schema="bedrock_v1",
                units="m",
                recipe=RECIPE,
                step=STEP,
                crease_degrees=SHARP,
                prior_manifest_sha256=prior_digest,
                meshes=records,
            )
            (folder / "manifest.json").write_text(json.dumps(doc, indent=2, allow_nan=False) + "\n")
            files.append("manifest.json")
        for f in files:
            if check:
                if digest((folder / f).read_bytes()) != digest((output / f).read_bytes()):
                    raise ValueError(f"Stale bake at {f}")
            else:
                (folder / f).replace(output / f)
    print(f"Verified {len(records)} shells, {sum(q['triangles'] for q in records):,} triangles")
    return records


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, default=SOURCE)
    p.add_argument("--prior", type=Path, default=PRIOR)
    p.add_argument("--output", type=Path, default=OUTPUT)
    p.add_argument("--part", choices=PARTS, help="Rebuild just one GLB without publishing a new manifest")
    p.add_argument("--check", action="store_true", help="Replay the bake and compare all bytes")
    args = p.parse_args()
    build(args.source, args.prior, args.output, part=args.part, check=args.check)


if __name__ == "__main__":
    main()
