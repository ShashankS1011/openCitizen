"""Survey retained MC6 towers by welded shell, not by material or bounding box.

The roof edges, service ribs and braces penetrate below the floor transfer on
some variants. Keep every connected shell touching the upper volume intact.
Retire the filled base, its street trim and the old flat sign quads.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import struct

import numpy as np

from ...mesh_contacts import _components
from ...walkin_survey import read_triangles
from ..crowns.bearings import ROOFS
from ..crowns.saddle import (
    ALLOY, BLUE, BRASS, HONEY, ICE, INK, IRON, PEARL, SLATE, SPAR, WHITE, _slot
)


@dataclass(frozen=True)
class Bearing:
    tag: str
    # Half dimensions at the bottom of the shaft, rounded corner radius
    # (or the length of the chamfer), transfer level and corner divisions.
    x: float
    y: float
    r: float
    z: float
    n: int
    cladding: int
    trim: int
    lamp: int

    @property
    def span(self):
        return 3.35 if self.tag == "hall" else 5.25 if self.tag == "ridge" else 4.6

    @property
    def clear(self):
        return {"hall": 5.72, "pier": 6.55, "cape": 7.34, "ridge": 6.27}[self.tag]


SECTIONS = {
    "pier":  Bearing("pier", 32., 25., 9.2, 14., 9, PEARL, BRASS, HONEY),
    "hall":  Bearing("hall", 20.5, 22.5, 7.5, 12., 8, BLUE, ALLOY, ICE),
    "cape":  Bearing("cape", 37., 26., 7.5, 16., 1, SLATE, BRASS, HONEY),
    "ridge": Bearing("ridge", 44., 31., 9., 14., 1, PEARL, BLUE, WHITE),
}
HOSTS = {k: SECTIONS[roof.tag] for k, roof in ROOFS.items()}

# Resolve to the PBR materials shared with the new facade and crown kits.
SLOTS = {
    "gunmetal_mech": SPAR, "slate_armor": SLATE, "pearl_trim": PEARL,
    "steel_blue": BLUE, "pearl_cladding": PEARL, "brushed_champagne": BRASS,
    "emi_gold": HONEY, "concrete_dark": IRON, "curtain_window_dark": INK,
    "pad_deck": _slot("MI_PBR_SCInt_FloorDeckMatte"),
    "emi_cyan": ICE,
}


def split(points, transfer):
    vertices, flat = np.unique(points.reshape(-1, 3).round(5), axis=0, return_inverse=True)
    indices = flat.reshape(-1, 3)
    count, label = _components(indices.ravel(), np.roll(indices, 1, axis=1).ravel(), len(vertices))
    low, high = np.full(count, np.inf), np.full(count, -np.inf)
    np.minimum.at(low, label, vertices[:, 2])
    np.maximum.at(high, label, vertices[:, 2])
    old = (low < -19.99) & (np.abs(high-transfer) < .01)
    if int(old.sum()) != 1 or (low[high > transfer + .01] < transfer-2.70).any():
        raise ValueError("The original shaft and plinth are no longer separate")
    return high[label[indices[:, 0]]] > transfer + .01


def shaft(m, path, section):
    raw = path.read_bytes()
    doc = json.loads(raw[20:20+struct.unpack_from("<I", raw, 12)[0]])
    if len(doc["meshes"]) != 1 or HOSTS.get(path.stem) != section:
        raise ValueError(f"Unrecognised tower source {path}")
    faces = read_triangles(raw)
    keep = split(faces, section.z)
    ROOFS[path.stem].survey(faces[keep])
    first = 0
    for group in doc["meshes"][0]["primitives"]:
        finish = doc["materials"][group["material"]]["name"].removeprefix("MC6_alpine_day_")
        last = first + doc["accessors"][group["indices"]]["count"]//3
        selected = faces[first:last][keep[first:last]]
        # Old advertising quads are not part of the shell. The long panel
        # on the bevel hood would otherwise hang in front of empty space.
        if finish == "ui_screen":
            keep[first:last] = False
        elif len(selected):
            m.mesh.faces[SLOTS[finish], True].extend(selected)
        first = last
    if first != len(faces) or not keep.any() or np.all(keep):
        raise ValueError(f"Invalid replacement count for {path}")
    return int(keep.sum())

