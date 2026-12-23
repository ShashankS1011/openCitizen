"""Recover the signed, full-resolution crown, arch and high-level links."""
from __future__ import annotations

from hashlib import sha256
import json
import struct

import numpy as np

from ....mesh_contacts import _components
from ....walkin_survey import read_triangles
from .material import (ALLOY, BLUE, BRASS, DARK, DECK, HONEY, INK, IRON,
                       PEARL, SLATE, SPAR, STONE)

KEY = "mc6_aspire_loop_arch_420m"
DIGEST = "79127410c7b3e5685a2f2f42d2141407ba33d4bb293d567f0d9ad9ca66414a65"

# The original continuous cyan, including the entire inner face of each
# leg, becomes a recessed titanium backing for individually lit rooms.
COATS = {
    "pearl_cladding": PEARL, "pearl_trim": ALLOY, "gunmetal_mech": SPAR,
    "slate_armor": SLATE, "brushed_champagne": BRASS, "curtain_window_dark": INK,
    "emi_atrium_cyan": DARK, "emi_gold": HONEY, "emi_violet": BLUE,
    "concrete_light": STONE, "concrete_dark": IRON, "pad_deck": DECK,
    "signage_plate": DARK,  # Fastener heads and terminal coping only.
}


def _shells(triangles):
    # Several independent objects have a cap above the transfer level.
    # Classify welded seals, never clip individual triangles at the datum.
    xyz, ids = np.unique(triangles.reshape(-1, 3).round(5), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    count, group = _components(ids.ravel(), np.roll(ids, 1, axis=1).ravel(), len(xyz))
    lower, upper = np.full((count, 3), np.inf), np.full((count, 3), -np.inf)
    np.minimum.at(lower, group, xyz)
    np.maximum.at(upper, group, xyz)
    # Preserve the original elevated forecourt, trusses, couplings and
    # terrace parapets. Its old false portal is part of the retired wall.
    portal = ((lower[:, 0] > -10.) & (upper[:, 0] < 10.) & (lower[:, 1] < -26.)
              & (upper[:, 2] < 56.))
    keep = (lower[:, 2] > 45.) & ~portal
    return keep[group[ids[:, 0]]]


def retain(m, path):
    """Return measured X and Y profiles, including the actual taper between floors."""
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Aspire requires the surveyed full-resolution MC6 archive")
    doc = json.loads(raw[20:20 + struct.unpack_from("<I", raw, 12)[0]])
    triangles = read_triangles(raw)
    keep = _shells(triangles)
    layers = {}
    first = 0
    for group in doc["meshes"][0]["primitives"]:
        name = doc["materials"][group["material"]]["name"].removeprefix("MC6_alpine_day_")
        last = first + doc["accessors"][group["indices"]]["count"] // 3
        part = triangles[first:last][keep[first:last]]
        first = last
        if not len(part):
            continue
        m.mesh.faces[COATS[name], True].extend(part)
        if name in ("pearl_cladding", "emi_atrium_cyan"):
            # Use only faces spanning the first and last loft intervals,
            # not the separate girdles or the wider roof haunch.
            rise = np.ptp(part[:, :, 2], axis=1)
            shaft = (np.abs(rise - 274./17) < .002) & (part[:, :, 0].min(1) > 0.)
            vertices = part[shaft].reshape(-1, 3).astype(float)
            cuts = sorted(set(vertices[:, 2]))
            if len(cuts) != 18:
                raise ValueError("Changed Aspire shaft section")
            layers[name] = np.array([
                [z, *vertices[vertices[:, 2] == z, :2].min(0),
                 *vertices[vertices[:, 2] == z, :2].max(0)] for z in cuts])
    if first != len(triangles) or keep.sum() != 71448:
        raise ValueError(f"Unexpected number of retained faces {int(keep.sum())}")
    white, inner = layers["pearl_cladding"], layers["emi_atrium_cyan"]
    return np.column_stack((white[:, 0], (white[:, 1]+white[:, 3])/2,
                            white[:, 3], white[:, 4], inner[:, 1], inner[:, 4]))
