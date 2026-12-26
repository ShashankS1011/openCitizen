"""Retain the actual eight bay skyline shells above the new shop roof.

Separate connected pieces in 3D so projecting fins survive the cut. Use
the original collision from the first inhabited floor up. The old room
strips are replaced with the Windward atlas at the original tinted panes.
"""

from __future__ import annotations

from hashlib import sha256
import json
import struct
import numpy as np

from ....mesh_contacts import _components
from ....walkin_survey import read_triangles
from ...crowns.saddle import (
    ALLOY,
    BRASS,
    DARK,
    HONEY,
    ICE,
    INK,
    PEARL,
    SLATE,
    SPAR,
    _slot,
)

PREFIX = "meridian_next_tower_"
KIT = "meridian_next_chunks_kit"
TEAL = _slot("MI_PBR_AccentTeal")
SIGNS = _slot("MI_Emissive_RedAlert")
COATS = {
    "accent_teal": TEAL,
    "door_titanium_frame": SLATE,
    "emi_beacon_red": SIGNS,
    "mer_gold_trim": BRASS,
    "mer_plaza_travertine": PEARL,
    "mer_seam_dark": DARK,
    "mn_drain_grate": SPAR,
    "mn_rail_deck": ALLOY,
    "mn_retaining_wall": SLATE,
    "mn_sidewalk_curb": PEARL,
    "office_window_lit_warm": HONEY,
    "sky_solar_cell": INK,
    "sub_emi_cyan": ICE,
    "sub_emi_warm": HONEY,
}
GLASS = {"sky_solar_cell", "door_titanium_frame", "mer_seam_dark"}
TRANSFER = 8.15


def upper(points):
    xyz, index = np.unique(points.reshape(-1, 3).round(4), axis=0, return_inverse=True)
    rows = index.reshape(-1, 3)
    count, labels = _components(
        rows.ravel(), np.roll(rows, 1, axis=1).ravel(), len(xyz)
    )
    top = np.full(count, -np.inf)
    np.maximum.at(top, labels, xyz[:, 2])
    mask = top[labels[rows[:, 0]]] > TRANSFER + 0.051
    if not mask.any() or points[mask, :, 2].min() < TRANSFER - 0.34:
        raise ValueError("Bay tower separation no longer matches the transfer floor")
    return mask


def _bays(mesh, group, name):
    height = np.ptp(group[:, :, 2], axis=1)
    aperture = (height > 2.14) & (height < 2.76)
    cells = group[aperture].reshape(-1, 6, 3)
    if not np.array_equal(cells[:, [0, 2]], cells[:, [3, 4]]):
        raise ValueError("Unexpected bay seam on " + name)
    # Elliptical and braided towers drift between storeys. Project the
    # fourth corner onto the same plane within the depth of its reveal.
    panes = cells[:, [0, 1, 2, 5]].astype("f8")
    h = np.linalg.norm(panes[:, 1] - panes[:, 0], axis=1)
    axis = np.cross(panes[:, 1] - panes[:, 0], panes[:, 3] - panes[:, 0])
    axis /= np.linalg.norm(axis, axis=1, keepdims=True)
    skew = (axis * (panes[:, 2] - panes[:, 0])).sum(axis=1)
    valid = (h >= 0.58) & (h < 8.0) & (abs(skew) < 0.015)
    panes[:, 2] -= axis * skew[:, None]
    # A single tenant can occupy several adjoining rooms. Draw a closed
    # shutter in some bays to break up long runs of lit glass after dark.
    for j, pts in enumerate(panes):
        if not valid[j]:
            continue
        x, y, z = pts.mean(0)
        seed = int(np.rint(17 * z + 5 * x - 3 * y)) ^ (j * 9059)
        mesh.bays.append((pts.tolist(), (seed // 19) % 16, (seed // 5) % 4))
    return np.concatenate((group[~aperture], cells[~valid].reshape(-1, 3, 3)))


def retain(m, path):
    raw = path.read_bytes()
    solid = path.with_name(path.stem + "_c.glb").read_bytes()
    if (sha256(raw).hexdigest(), sha256(solid).hexdigest()) != SURVEY[path.stem]:
        raise ValueError("Wrong bay tower source " + path.stem)
    doc = json.loads(raw[20 : 20 + struct.unpack_from("<I", raw, 12)[0]])
    faces = read_triangles(raw)
    keep = upper(faces)
    first = 0
    for piece in doc["meshes"][0]["primitives"]:
        name = doc["materials"][piece["material"]]["name"]
        last = first + doc["accessors"][piece["indices"]]["count"] // 3
        group = faces[first:last][keep[first:last]]
        first = last
        if not len(group) or name == "office_window_lit_warm":
            continue
        if name in GLASS:
            group = _bays(m.mesh, group, name)
        if name == "sub_emi_warm":
            # Narrow illuminated strips at the old waist rail are superseded.
            group = group[np.ptp(group[:, :, 2], axis=1) > 0.15]
        if len(group):
            m.mesh.faces[COATS[name], False].extend(group)
    if first != len(faces) or not m.mesh.bays:
        raise ValueError("Incomplete bay stack " + path.stem)
    proxy = read_triangles(solid)
    m.mesh.faces[-1, True].extend(proxy[upper(proxy)])


# Both files are part of the street-level replacement contract.
SURVEY = {
    "meridian_next_tower_aerostat": (
        "74176ea9ddf1fe02247c3752b1c6be1e169755667fc41a3f1ba597429042bb46",
        "454285a03365619b1afb89f1da64e493f1fdac817d9755c4f05603f87e203773",
    ),
    "meridian_next_tower_confluence": (
        "7b85bb09e0c2eea83912fd584d5a35c6ff0e8d4c67f34631442a72c7d7b449a3",
        "d0cdecb1d10b42f698b1b3b00e8a59110a18a266d6e74f4bcff373ceb922e7bf",
    ),
    "meridian_next_tower_consulate": (
        "52af581de727bb8aee24c889c11dead8a8eb79862153b510925a71d49ae39718",
        "dba6bbf883615b2495aa2db30873db2cbe8c1ceef5f7511ff66e4393ff0b0e55",
    ),
    "meridian_next_tower_gatehouse": (
        "80b95f06130d962a4065bf0359c78f044e9c1dc310e95e7d29f9fb5628c0fe3b",
        "150f27fd733b965632aee1bf50d143b968156f81dda5d5a4eaa661024d487454",
    ),
    "meridian_next_tower_laguna": (
        "1974e62beab458a5077c85ec7da340cca8184713c5aa5cbfe6e1dbd0ae578a99",
        "fee2a568cd99f118109ee040a42c899b29b88cdbefa5eff3a96a8cef989d59a5",
    ),
    "meridian_next_tower_mistral": (
        "14eb257ed7e9f640061dfeb9daef0aeb371e767071564d7554325f8f9f01054d",
        "f1b638e7978cabd60dc5c5f5f5621e24d3011bc2e4619ee40741654cdfee59c5",
    ),
    "meridian_next_tower_observatory": (
        "88dd1658ba6bf96a93344d9ac4c291c02415c784e25df690cff38c9e16776392",
        "c749b95c06c7a19ae1f042180e8db3a679e4ac6b05c4ac00a5ff70483986e988",
    ),
    "meridian_next_tower_solarium": (
        "91d360b7c49640aadbd9fa874eb02313cfc4e67f22a88ea91325256406516b8a",
        "08de69027d4be8ebfadd36cdbd31fb0d69ce2cc7086df175e8e3adbeffd3e3de",
    ),
}
