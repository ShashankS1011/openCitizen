"""The old ground floor of the diagrid office, cut off under the new deck: lobby, doors, plinth and what stands in them."""
from __future__ import annotations

import json
import struct
from pathlib import Path

import numpy as np

HOST = "cdi_diagrid_corporate_midrise_32m"
CUT = 7.5


def surfaces(path):
    b = Path(path).read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20+n]); raw = memoryview(b)[28+n:]
    def read(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; t = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[a["componentType"]]
        k = {"SCALAR": 1, "VEC3": 3}[a["type"]]; o = v.get("byteOffset", 0)+a.get("byteOffset", 0); s = v.get("byteStride", 0) or np.dtype(t).itemsize*k
        return np.ndarray((a["count"], k), t, raw, o, (s, np.dtype(t).itemsize)).copy()
    for q in j["meshes"][0]["primitives"]:
        p = read(q["attributes"]["POSITION"]).astype(float); t = p[read(q["indices"]).ravel().astype(int).reshape(-1, 3)]
        yield (j["materials"][q["material"]]["name"] if "materials" in j else ""), np.stack([t[..., 0], -t[..., 2], t[..., 1]], -1)


def clip(t, z):
    """A triangle cut at a level: what is under it, as one polygon."""
    out = []
    for i in range(3):
        a, b = t[i], t[(i+1) % 3]
        if a[2] <= z: out.append(a)
        if (a[2] <= z) != (b[2] <= z): out.append(a+(b-a)*(z-a[2])/(b[2]-a[2]))
    return out


def add(m, path, finish):
    """finish: the old slot -> an index in the new part's own list of materials."""
    for name, tris in surfaces(path):
        mat = finish(name); tris = tris[tris[:, :, 2].min(1) < CUT-.01]
        size = np.linalg.norm(np.cross(tris[:, 1]-tris[:, 0], tris[:, 2]-tris[:, 0]), axis=1)*.5
        for t, a in zip(tris, size):
            if a < 1e-7: continue
            f = [tuple(p) for p in (t if t[:, 2].max() <= CUT else clip(t, CUT))]
            if len(f) > 2: m.mesh.face(f, mat, collide=bool(a > .12))


def shell(path):
    """The kept ground floor as one part, under the old name and with the materials that the old building has in the game."""
    from .....unreal.import_modular_kits import resolve_material_instance_path
    from ...urban_blocks import kit
    m = kit.studio(); m.mesh.bays = []; m.mesh.materials = list(m.mesh.materials); names = [q[0] for q in m.mesh.materials]
    def finish(slot):
        mi = "MI_PBR_TerrazzoTile" if "TerrazzoLight" in slot else resolve_material_instance_path(slot, "city_diversity_interiors_kit").split("/")[-1]
        if any(t in mi for t in ("UIScreen", "Decal", "Signage")): mi = "MI_PBR_DarkRecess"
        if mi not in names: names.append(mi); m.mesh.materials.append((mi, (.4, .4, .4)))
        return names.index(mi)
    add(m, path, finish); return m
