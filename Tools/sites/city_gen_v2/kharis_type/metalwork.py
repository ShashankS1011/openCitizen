"""Read the installed source geometry and write individual reversible visuals.

Donor primitives stay in their original local frame. The only operation on
a surviving face is to renumber its three vertex indices. The editor resolves
the original materials from the installed package before assigning new coats.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from functools import lru_cache
import json
import numpy as np

from ..chunk_mesh import _GLB
from ..kharis_windworks.clay import MATERIALS

ROOT = Path(__file__).resolve().parents[4]
FOLDER = "/Game/Art/Modular/KharisType"
SCHEMA = "mos_karran_type_v1"
SOURCE = "SourceAssets/generated/loc_kit"
DOC = "kharis_type_manifest.json"
COATS = {key: ("MI_PBR_" + name, color) for key, (name, color) in MATERIALS.items()}
# Reserve linen for the amber lamp filaments. Glazes deliberately stay opaque.
COATS["linen"] = ("MI_Emissive_WarmWindow", (0.971, 0.764, 0.37))


@lru_cache(None)
def signatures():
    files = Path(__file__).with_name("hosts.sha256").read_text().splitlines()
    return {Path(name).stem: (name, stamp) for stamp, name in (r.split("  ") for r in files if r)}


def pinned(base, key):
    path, signature = signatures()[key]
    data = (base / path).read_bytes()
    if sha256(data).hexdigest() != signature:
        raise ValueError(f"Expected unchanged source geometry for {key}")
    return data


def unpack(raw):
    if raw[:4] != b"glTF" or len(raw) != int.from_bytes(raw[8:12], "little"):
        raise ValueError("Expected one complete glTF 2.0 binary")
    end = 20 + int.from_bytes(raw[12:16], "little")
    doc = json.loads(raw[20:end])
    if len(doc["nodes"]) != 1 or len(doc["meshes"]) != 1:
        raise ValueError("A host split across several nodes")

    def fetch(idx):
        a = doc["accessors"][idx]
        view = doc["bufferViews"][a["bufferView"]]
        dim = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        dt = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        pos = end + 8 + view.get("byteOffset", 0) + a.get("byteOffset", 0)
        width = np.dtype(dt).itemsize
        return np.ndarray(
            (a["count"], dim),
            dtype=dt,
            buffer=raw,
            offset=pos,
            strides=(view.get("byteStride", dim * width), width),
        )

    primitives = doc["meshes"][0]["primitives"]
    names = [doc["materials"][p["material"]]["name"] if "material" in p else None for p in primitives]
    arrays = [
        ({key: fetch(v) for key, v in p["attributes"].items()}, fetch(p["indices"]).reshape(-1, 3))
        for p in primitives
    ]
    return names, arrays


def site_xyz(attrs):
    v = attrs["POSITION"][:, [0, 2, 1]].copy()
    v[:, 1] *= -1.0
    return v


def retired(v, box):
    lo, hi = np.asarray(box).reshape(2, 3)
    return np.all((v >= lo) & (v <= hi), axis=(1, 2))


@dataclass
class Host:
    key: str
    package: str
    names: list
    arrays: list
    cuts: list
    collision: str

    def without(self):
        for i, ((attrs, tri), mask) in enumerate(zip(self.arrays, self.cuts)):
            if np.all(mask):
                continue
            retained = tri[~mask]
            keep, rev = np.unique(retained, return_inverse=True)
            yield i, {k: a[keep] for k, a in attrs.items()}, rev.reshape(-1, 3)

    @property
    def counts(self):
        return [int(m.sum()) for m in self.cuts]


def load(base, key):
    path, _ = signatures()[key]
    names, arrays = unpack(pinned(base, key))
    village = Path(path).parent.name
    if names[0] is None:
        src = {"shanty_modular": "shanty_components.json", "shanty_v2": "shanty_v2_components.json"}[village]
        doc = json.loads((base / path).with_name(src).read_text())
        names = doc["components"][key]["material_slots"]
    slug = {
        "micro_kit_urban_streetscape": "MicroKitUrbanStreetscape",
        "micro_kit_underworld_grunge": "MicroKitUnderworldGrunge",
        "micro_kit_frontier": "MicroKitFrontier",
        "shanty_modular": "FrontierShanty",
        "shanty_v2": "shanty_v2",
        "kharis_craft": "KharisCraft",
        "rain_house": "RainHouse",
    }[village]
    if len(names) != len(arrays) or len(set(names)) != len(names):
        raise ValueError(f"Ambiguous primitive inventory on {key}")
    mask = [np.zeros(len(t), dtype=bool) for _, t in arrays]
    policy = "decor" if village == "kharis_craft" else "native"
    if key + "_c" in signatures():
        pinned(base, key + "_c")
        policy = "paired"
    return Host(key, f"/Game/Art/Modular/{slug}/SM_{key}", names, arrays, mask, policy)


def _additional(p):
    for coat, work in sorted(p.groups.items()):
        rows = []
        indices = []
        at = 0
        for v, t in work:
            rows.append(v)
            indices.append(t + at)
            at += len(v)
        data, rev = np.unique(np.concatenate(rows), axis=0, return_inverse=True)
        faces = rev.reshape(-1)[np.concatenate(indices)]
        a, b, c = data[faces, :3].transpose(1, 0, 2)
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
        if (
            not np.isfinite(data).all()
            or area.min() < 1.0e-9
            or np.min(np.linalg.norm(data[:, 3:6], axis=1)) < 0.999
        ):
            raise ValueError(f"Collapsed art on {coat}")
        v = data[:, [0, 2, 1, 3, 5, 4]].copy()
        v[:, [2, 5]] *= -1.0
        name, color = COATS[coat]
        rgb = np.rint(np.array([*color, 1.0]) * 255).astype("u1")
        attrs = dict(
            POSITION=v[:, :3], NORMAL=v[:, 3:], TEXCOORD_0=data[:, 6:8], COLOR_0=np.tile(rgb, (len(v), 1))
        )
        yield name, attrs, faces, color


def publish(directory, key, p=None, host=None):
    name = "ky01_" + key
    w = _GLB(name)
    w.doc["asset"]["generator"] = "SpaceGame Mos Karris lettering workshop"
    materials = w.doc["materials"] = []
    slots = []
    lower, upper = np.full(3, np.inf), np.full(3, -np.inf)

    def attribute(k, a):
        if a.dtype.char == "H":
            if k != "COLOR_0" or a.shape[1] != 4:
                raise ValueError("Unknown 16-bit vertex stream")
            # The original shanty kit uses normalized 16-bit tint.
            i = w.add(np.ascontiguousarray(a).view("u1"))
            w.doc["accessors"][i].update(type="VEC4", componentType=5123, normalized=True)
            return i
        return w.add(a, position=k == "POSITION")

    def add(label, attrs, tri, color, role):
        pos = site_xyz(attrs)
        np.minimum(lower, pos.min(0), out=lower)
        np.maximum(upper, pos.max(0), out=upper)
        group = dict(
            attributes={k: attribute(k, v) for k, v in attrs.items()},
            indices=w.add(tri.astype("<u4").ravel()),
            material=len(slots),
        )
        w.doc["meshes"][0]["primitives"].append(group)
        materials.append(dict(name=label, pbrMetallicRoughness=dict(baseColorFactor=[*color, 1.0])))
        slots.append(dict(label=label, triangles=len(tri), **role))

    if host:
        for i, attrs, tri in host.without():
            # Prefix retained slots so a new plate and its host can use the
            # same finish without being merged or assigned by index.
            label = f"Host_{i:02}_" + host.names[i]
            add(label, attrs, tri, (0.54, 0.40, 0.28), dict(donor=i))
    art_start = len(slots)
    if p:
        for material, attrs, tri, color in _additional(p):
            add(material, attrs, tri, color, dict(paint=material))
    path = directory / (name + ".glb")
    path.parent.mkdir(parents=True, exist_ok=True)
    w.write(path)
    result = dict(
        id=name,
        slots=slots,
        triangles=sum(s["triangles"] for s in slots),
        art=sum(s["triangles"] for s in slots[art_start:]),
        bounds_min=lower.tolist(),
        bounds_max=upper.tolist(),
        collision=host.collision if host else "decor",
        signature=sha256(path.read_bytes()).hexdigest(),
    )
    if host:
        result.update(package=host.package, host=host.key, expected=host.names, removed=host.counts)
    return result
