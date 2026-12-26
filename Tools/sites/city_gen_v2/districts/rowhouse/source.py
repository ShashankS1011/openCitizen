"""A measured split in the actual 48 m terrace. The upper datum is above
the lamppost heads, pilaster toes, sign boxes and fitted ground-level returns.
The rear and east ledges of the old body are untouched in the retained top.
"""

from __future__ import annotations

import json
import struct
from hashlib import sha256

from ...urban_blocks import kit
from ...urban_blocks.fabrication import ASHLAR, CONCRETE, GRATE
from ...walkin_survey import read_triangles
from ..crowns import joints
from ..crowns.saddle import (
    BLUE,
    BRASS,
    HONEY,
    ICE,
    INK,
    IRON,
    PEARL,
    SLATE,
    SPAR,
    WHITE,
    _slot,
)

HOST = "urb_dense_midrise_row_48m"
SOURCE = "f42e7f0d12376f8cc44c1a578d778d6beda356d4ce76cbee0ed392446b241b1b"
JOIN = 6.56
PREFIX = "ub49_crown_row_"
TOPS = ("quay", "lantern", "strand", "weir", "kept")

# The source GLB is a palette-indexed street mesh. Use the same worn metal
# and architectural materials as the adjacent tenancies. No old sign atlas.
SLOTS = {
    "SidewalkGranite": _slot("MI_PBR_TerrazzoTile"),
    "CurbStone": ASHLAR,
    "RetainingConcrete": CONCRETE,
    "TerrazzoDark": _slot("MI_PBR_CeramicSlateTile"),
    "LimestoneFacade": ASHLAR,
    "LimestoneTrim": PEARL,
    "SlateTitanium": SLATE,
    "GunmetalMech": SPAR,
    "ChampagneGold": BRASS,
    "LaneAmber": HONEY,
    "GrateSteel": GRATE,
    "ShopInteriorGlow": HONEY,
    "EmiWarmLamp": HONEY,
    "EmiCyan": ICE,
    "EmiAmber": HONEY,
    "SignagePlate": -1,
    "UIScreen": -1,
    "AwningFabric": BLUE,
    "PlanterFoliage": _slot("MI_PBR_FoliageGreen"),
    "RubberFender": IRON,
    "AwningTerracotta": _slot("MI_PBR_CorrugatedRust"),
    "AwningIvory": PEARL,
    "EmiEmerald": WHITE,
    "ObsidianGlaze": _slot("MI_PBR_SCHull_GunshipDark"),
    "ObsidianCavity": INK,
}


def shell(path, *, above=False):
    """Return the lower podium or its original, exact, fitted upper half."""
    raw = path.read_bytes()
    if path.stem != HOST or sha256(raw).hexdigest() != SOURCE:
        raise ValueError("Unknown urban midrise stock. Remeasure the transfer section.")
    doc = json.loads(raw[20 : 20 + struct.unpack_from("<I", raw, 12)[0]])
    t = read_triangles(raw)
    z = t[:, :, 2]
    crossing = (z.min(1) <= JOIN) & (z.max(1) > JOIN)
    if crossing.sum() != 288:
        raise ValueError("The three original shafts no longer match the shoe")
    p = kit.studio()
    p.mesh.bays = []
    index = 0
    for group in doc["meshes"][0]["primitives"]:
        end = index + doc["accessors"][group["indices"]]["count"] // 3
        material = doc["materials"][group["material"]]["name"]
        slot = SLOTS[material.removeprefix("URB_").removesuffix("_Day")]
        clipped = joints.clip(t[index:end], JOIN, above=above)
        # Keep even the old sign-plane collision in the base, preserving all
        # the original triangle contacts over the pavement and the archway.
        if len(clipped):
            p.mesh.faces[slot, True].extend(clipped)
        index = end
    if index != len(t):
        raise ValueError("Incomplete midrise split")
    return p
