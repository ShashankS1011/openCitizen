"""Keep the original shell, UVs, iron bars and paired collision.

A luminous cuboid filled the entire window behind those bars. Drop that one
primitive, fit one interior shade inside the existing reveal, and combine
like finishes so the street still uses one instanced mesh per wall.
"""
from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
import json
import struct

import numpy as np

from ..chunk_mesh import _GLB
from ..medina_survey import ROOT
from ..publish_plating import _Files
from ..walkin_survey import read_triangles
from ....unreal.import_modular_kits import resolve_material_instance_path


HOST = "fs_wall_window_shutter_4m"
SOURCE = ROOT/"SourceAssets/generated/loc_kit/shanty_modular"
VISUAL = "6a00052876b53cd0413fec58f7d90369e08f6840e36dac6ed53d84db7991f457"
SOLID = "f14385bdebcb6b2bfd7d795965aaf7f9f365ab7eccbcb568f70e08dd74c36e66"
STREAMS = ("POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0")


def _read(raw, names=None):
    end = 20+struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20:end])
    if len(doc["nodes"]) != 1 or set(doc["nodes"][0])-{"name", "mesh"}:
        raise ValueError("A transformed shutter needs a new survey")

    def array(i):
        a = doc["accessors"][i]
        view = doc["bufferViews"][a["bufferView"]]
        offset = end+8+view.get("byteOffset", 0)+a.get("byteOffset", 0)
        cols = {"SCALAR":1, "VEC2":2, "VEC3":3, "VEC4":4}[a["type"]]
        typ = np.dtype({5126:"<f4", 5121:"u1", 5123:"<u2", 5125:"<u4"}[a["componentType"]])
        values = np.ndarray((a["count"], cols), dtype=typ, buffer=raw, offset=offset,
                            strides=(view.get("byteStride", cols*typ.itemsize), typ.itemsize))
        if a.get("normalized"):
            return values.astype("<f4")/float(np.iinfo(typ).max)
        return values

    groups = doc["meshes"][0]["primitives"]
    if names is not None and len(groups) != len(names):
        raise ValueError("Unrecognized shutter material order")
    for i, primitive in enumerate(groups):
        material = names[i] if names else doc["materials"][primitive["material"]]["name"]
        if set(primitive["attributes"]) != set(STREAMS):
            raise ValueError("Unexpected surface data")
        values = {k:array(primitive["attributes"][k]) for k in STREAMS}
        indices = array(primitive["indices"]).ravel().astype("<u4")
        yield material, values, indices


@lru_cache(None)
def base():
    src = (SOURCE/(HOST+".glb")).read_bytes()
    proxy = (SOURCE/(HOST+"_c.glb")).read_bytes()
    if sha256(src).hexdigest() != VISUAL or sha256(proxy).hexdigest() != SOLID:
        raise ValueError("Reinspect geometry before cutting a new window")
    info = json.loads((SOURCE/"shanty_components.json").read_text())["components"][HOST]
    names = [resolve_material_instance_path(k, "shanty_modular").rsplit("/", 1)[-1]
             for k in info["material_slots"]]
    layers = list(_read(src, names))
    pane, channels, indices = layers.pop()
    p = channels["POSITION"][indices]
    if (pane != "MI_PBR_Glass_Tinted" or len(indices) != 36
            or not np.allclose(np.abs(p-[0., 1.75, 0.]), [.77, .58, .015], atol=.0001)):
        raise ValueError("Expected just the 1.54 x 1.16 m, 30 mm backing")
    if sum(len(idx) for _, _, idx in layers) != 3*(info["triangles"]-12):
        raise ValueError("Part of the surrounding adobe wall is missing")
    return layers, proxy


def fit(folder, key, shade):
    host, proxy = base()
    files = _Files()
    detail = shade.export("infill", files)
    inner = files.data["infill.glb"]
    low, high = np.array(detail["bounds_min"]), np.array(detail["bounds_max"])
    if np.any(low < [-.805, -.207, 1.127]) or np.any(high > [.805, -.041, 2.36]):
        raise ValueError(f"{key} outside the inside reveal {low} / {high}")
    return assemble(folder, key, host, inner, proxy)


def assemble(folder, key, host, inner, proxy):
    """Join material sections without re-projecting or welding any seams."""
    out = _GLB(key)
    layers = defaultdict(list)
    for name, channels, indices in [*host, *_read(inner)]:
        layers[name].append((channels, indices))
    n = 0
    for slot, pairs in enumerate(layers.values()):
        first = np.cumsum([0]+[len(a["POSITION"]) for a, _ in pairs[:-1]], dtype=np.uint32)
        ids = np.concatenate([offset+b for offset, (_, b) in zip(first, pairs)]).astype("<u4")
        attributes = {}
        for k in STREAMS:
            values = np.concatenate([a[k] for a, _ in pairs]).astype("<f4")
            if k == "COLOR_0" and np.any((values < 0.) | (values > 1.)):
                raise ValueError("Unnormalised colours")
            attributes[k] = out.add(values, position=k=="POSITION")
        out.doc["meshes"][0]["primitives"].append(dict(
            attributes=attributes, indices=out.add(ids), material=slot))
        n += len(ids)//3
    out.doc["materials"] = [dict(name=k) for k in layers]
    visual = folder/(key+".glb")
    out.write(visual)
    (folder/(key+"_c.glb")).write_bytes(proxy)
    data = visual.read_bytes()
    positions = read_triangles(data).reshape(-1, 3)
    return dict(id=key, materials=list(layers), moving=False, glass=False,
                triangles=n, collision_triangles=len(read_triangles(proxy)),
                bounds_min=positions.min(0).astype(float).round(5).tolist(),
                bounds_max=positions.max(0).astype(float).round(5).tolist(),
                signature=sha256(data+proxy).hexdigest())
