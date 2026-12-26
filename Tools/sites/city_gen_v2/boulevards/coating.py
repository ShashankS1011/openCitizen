"""Wear on newly cast travel surfaces, keyed to the local street section.

The source writer puts a palette swatch in COLOR_0. Tiered PBR instead needs
edge exposure and cavity in R and G. Restrict edits to matching emitted
positions in the approved finishes, after clipping and the normal/UV weld.
"""

from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
import json
from struct import unpack_from
from types import SimpleNamespace

import numpy as np

from ..build_meridian_next_chunks import SLOT_IDX
from ..exchange44.wear import _stream
from ..guesthouse.quay import resolve_material_instance_path


# Peak edge abrasion, retained water and grime. Bright stone ages more slowly
# than the grate. Signals, curb walls and every other channel remain authored.
PEAK = {
    "mer_plaza_travertine": (0.16, 0.28),
    "mer_plaza_granite": (0.25, 0.38),
    "mer_industrial_deck": (0.28, 0.47),
    "mn_drain_grate": (0.38, 0.61),
    "mer_grate_steel": (0.37, 0.57),
    "sub_titanium_frame": (0.25, 0.48),
    "door_titanium_frame": (0.31, 0.47),
    "mer_gold_trim": (0.39, 0.44),
}
SLOTS = {SLOT_IDX[key]: key for key in PEAK}


def masks(name, samples):
    """Edge scuff follows the right-hand traffic path. Water collects at both drains."""
    lateral, width, wear, rain = samples.T
    path = np.where(width > 8.0, 4.731, 2.897)
    wheel = np.maximum(0.0, 1.0 - abs(abs(lateral - path) - 0.86) / 1.25)
    gutter = np.minimum(abs(lateral - 0.54), abs(lateral - width + 0.52))
    water = np.maximum(0.0, 1.0 - gutter / 1.45) * rain
    exposure = (0.16 + 0.45 * wheel + 0.12 * water) * (0.50 + 0.65 * wear)
    cavity = 0.09 + 0.44 * wear + 0.33 * water
    return np.rint(np.column_stack((exposure, cavity)) * np.asarray(PEAK[name]) * 255.0).astype(np.uint8)


def keys(xyz):
    """Match on exactly the welded float positions. Only +/- zero are aliases."""
    q = np.array(xyz, dtype="<f4", order="C", copy=True)
    q[q == 0.0] = 0.0
    return q.view("V12").ravel()


class _Writer:
    def __init__(self, mesh, arm, style, points):
        self.mesh = mesh
        self.arm = arm
        self.style = style
        self.points = points

    def face(self, pts, slot, collide=False):
        if collide:
            raise ValueError("Decorative road cells cannot replace physical faces")
        self.mesh.face(pts, slot, collide=False)
        if slot in SLOTS:
            a, style = self.arm, self.style
            rows = self.points[SLOTS[slot]]
            for x, y, z in pts:
                lateral = (y - a.a[1]) * a.dx - (x - a.a[0]) * a.dy
                rows.append((x, y, z, lateral, a.road, style.wear, style.rain))


class Finish:
    def __init__(self, origin):
        self.origin = origin
        self.points = defaultdict(list)

    def writer(self, mesh, arm, style):
        return _Writer(mesh, arm, style, self.points)

    def _swatches(self, name):
        q = np.asarray(self.points[name])
        local = (q[:, :3] - self.origin)[:, [0, 2, 1]]
        local[:, 2] *= -1.0
        ids, refs = np.unique(keys(local), return_inverse=True)
        paint = np.zeros((len(ids), 2), dtype=np.uint8)
        # At a welded joint use the wetter, more worn edge from either plate.
        np.maximum.at(paint, refs.ravel(), masks(name, q[:, 3:]))
        return ids, paint

    def apply(self, files, row, *, pier=False):
        """Paint a just-exported tile or its quay copy, never the physical file."""
        key = row["id"]
        blob = bytearray(files.data[key + ".glb"])
        (length,) = unpack_from("<I", blob, 12)
        mesh = SimpleNamespace(doc=json.loads(blob[20 : 20 + length]), blob=memoryview(blob)[28 + length :])
        sources = {}
        for name in self.points:
            slot = name
            if pier:
                slot = resolve_material_instance_path(name, "meridian_next_chunks_kit").rsplit("/", 1)[-1]
                if not slot.startswith("MI_PBR_") or slot in sources:
                    raise ValueError("Unexpected shared pier finish: " + slot)
            sources[slot] = name
        for primitive in mesh.doc["meshes"][0]["primitives"]:
            mat = mesh.doc["materials"][primitive["material"]]
            name = sources.get(mat["name"])
            if name is None:
                continue
            attr = primitive["attributes"]
            colours = mesh.doc["accessors"][attr["COLOR_0"]]
            if colours["componentType"] != 5121 or not colours.get("normalized"):
                raise ValueError("Unexpected colour stream on " + name)
            rgba = _stream(mesh, attr["COLOR_0"], "u1", 4)
            xyz = _stream(mesh, attr["POSITION"], "<f4", 3)
            preview = np.rint(np.asarray(mat["pbrMetallicRoughness"]["baseColorFactor"]) * 255.0)
            if len(rgba) != len(xyz) or np.any(rgba != preview):
                raise ValueError("Would replace authored colour data on " + name)
            ids, paint = self._swatches(name)
            vertices = keys(xyz)
            at = np.minimum(np.searchsorted(ids, vertices), len(ids) - 1)
            match = ids[at] == vertices
            rgba[match, :2] = paint[at[match]]
            rgba[match, 2] = 0
        files.data[key + ".glb"] = bytes(blob)
        if pier:
            stamp = sha256(blob)
            stamp.update(files.data[key + "_c.glb"])
            row["signature"] = stamp.hexdigest()
