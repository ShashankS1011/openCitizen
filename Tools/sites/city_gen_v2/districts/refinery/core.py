"""Retain the detailed refinery base and both catalyst columns up to their joint.

The surveyed 423,750 face asset includes the handrails, access chutes and
service apron used to check the nearby streets. The kit with the same name
in the generic model library is a different mesh. Do not mix the two.
"""

from __future__ import annotations

from hashlib import sha256
import json
import struct
import numpy as np

from ...walkin_survey import read_triangles
from ..crowns import joints
from ..crowns.saddle import (
    _slot,
    SPAR,
    DARK,
    INK,
    SLATE,
    IRON,
    ALLOY,
    BRASS,
    BLUE,
    PAINT,
    HONEY,
    ICE,
    RED,
)
from . import SOURCE, CUT

RUST = _slot("MI_PBR_CorrugatedRust")
FERRIC = _slot("MI_PBR_AccentRed")
STEEL = _slot("MI_PBR_PaintedSteel")
DECK = _slot("MI_PBR_RustyGrate")
STONE = _slot("MI_PBR_StainedConcrete")
HOT = _slot("MI_Emissive_Amber")

COATS = {
    "mk_armor": SLATE,
    "mk_gunmetal": IRON,
    "mk_frame": SPAR,
    "mk_dark": INK,
    "chrome": ALLOY,
    "accent_paint": PAINT,
    "accent_red": FERRIC,
    "accent_blue": BLUE,
    "mk_hazyel": PAINT,
    "mk_upholstery": DARK,
    "mk_grate": DECK,
    "emi_cyan": ICE,
    "emi_amber": HONEY,
    "emi_red": RED,
    "ui": BLUE,
    "sign": BRASS,
    "ind_cast": IRON,
    "ind_pipe_org": PAINT,
    "concrete_mono": STONE,
    "gunmetal_plate": DARK,
    "steel_weath": STEEL,
    "iron_oxide": RUST,
    "crane_orange": FERRIC,
    "hazard_yel": PAINT,
    "cont_slate": SLATE,
    "molten": HOT,
    "flare": HONEY,
}


def retain(m, path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != SOURCE:
        raise ValueError("Missing high-detail Meridian refinery survey")
    doc = json.loads(raw[20 : 20 + struct.unpack_from("<I", raw, 12)[0]])
    faces = read_triangles(raw)
    count = 0
    widest = 0.0
    for p in doc["meshes"][0]["primitives"]:
        slot = doc["materials"][p["material"]]["name"]
        name = slot.removeprefix("RF3_megarefinery_").removeprefix(
            "MK_refinery_industrial_volcanic_44_"
        )
        end = count + doc["accessors"][p["indices"]]["count"] // 3
        pieces = joints.clip(faces[count:end], CUT)
        count = end
        if not len(pieces):
            continue
        section = pieces.reshape(-1, 3)
        over = section[section[:, 2] == CUT, :2]
        if len(over):
            widest = max(widest, float(np.linalg.norm(over, axis=1).max()))
        # Preserve the original complex collision. The emitter writes one paired
        # collision surface, while the visible part gets metre-scaled PBR charts.
        m.mesh.faces[COATS[name], True].extend(pieces)
    if count != len(faces) or not 17.27 < widest < 17.4:
        raise ValueError("Surveyed catalyst lines changed")
    # Every cut edge is inset in the stepped bearing. The rail below is uncovered.
    m.drum(0.0, 0.0, 77.92, 17.68, 17.68, 0.54, IRON, n=48, solid=True)
    m.ring(0.0, 0.0, 77.97, 17.76, 17.76, 0.23, 0.127, STEEL, 48)
    m.drum(0.0, 0.0, 78.29, 17.26, 17.26, 0.26, SPAR, n=48, solid=True)
