"""Turn preview swatches into edge and cavity masks on older Meridian meshes.

The parent material treats neutral white as an absent mask. The ordinary
instance dirt, oil, dust, water and seed inputs still operate in that case.
Lighting, foliage and authored glass keep their own vertex channels.
"""
from __future__ import annotations

import json
from pathlib import Path
from struct import unpack_from
from types import SimpleNamespace

import numpy as np

from ..urban_blocks.finish import finish


def host(key):
    from ..nightlane.catalogue import PREFIX, UNITS
    return key.startswith(PREFIX) and key[len(PREFIX):] in UNITS


def _paint(data, *, paving, restore):
    """Limit writes to the colour buffers of the shared tightly-packed GLB writer."""
    magic, version, size, length, title = unpack_from("<4sIII4s", data)
    if (magic, version, size, title) != (b"glTF", 2, len(data), b"JSON"):
        raise ValueError("Expected a Meridian visual GLB")
    offset = 28 + length
    doc = json.loads(data[20:offset-8])
    if unpack_from("<I4s", data, offset-8) != (len(data)-offset, b"BIN\0") or len(doc["meshes"]) != 1:
        raise ValueError("Expected a single-mesh visual with one binary chunk")
    blob = bytearray(data[offset:])
    if not paving:
        finish(SimpleNamespace(doc=doc, blob=blob))
    edits = []
    for primitive in doc["meshes"][0]["primitives"]:
        mat = doc["materials"][primitive["material"]]
        name = mat["name"]
        if not name.startswith("MI_PBR_") or any(tag in name for tag in ("Foliage", "Glass", "Window", "Bark", "Leaf")):
            continue
        attr = primitive["attributes"]
        c = doc["accessors"][attr["COLOR_0"]]
        v = doc["bufferViews"][c["bufferView"]]
        n = c["count"]
        if (c["type"] != "VEC4" or c["componentType"] != 5121 or not c.get("normalized")
                or c.get("byteOffset") or v.get("byteStride") or v["byteLength"] != 4*n
                or n != doc["accessors"][attr["POSITION"]]["count"]):
            raise ValueError("Unexpected colour stream on " + name)
        lo = v["byteOffset"]
        hi = lo + 4*n
        if lo < 0 or hi > len(blob):
            raise ValueError("Truncated colour stream on " + name)
        rgb = mat["pbrMetallicRoughness"]["baseColorFactor"]
        preview = np.rint(np.array(rgb)*255.).astype(np.uint8).tobytes()*n
        mask = b"\xff"*(4*n) if paving else bytes(blob[lo:hi])
        original = data[offset+lo:offset+hi]
        if original != preview and original != mask:
            raise ValueError("Would overwrite an authored vertex layer on " + name)
        wanted = preview if restore else mask
        if wanted != original:
            edits.append((offset + lo, wanted))
    return edits


def coat(path: Path, *, paving=False, restore=False):
    """Apply to a newly exported or privately staged visual, never its collision mesh."""
    if path.is_symlink() or path.stem.endswith("_c"):
        raise ValueError("A distinct visual file is required")
    patches = _paint(path.read_bytes(), paving=paving, restore=restore)
    if patches:
        with path.open("r+b") as target:
            for start, stream in patches:
                target.seek(start)
                target.write(stream)
    return len(patches)
