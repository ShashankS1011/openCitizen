"""The planet radius for everything that is baked, read from the game's own header.

PlanetSizes.h holds both sizes of every world and the switch between them. A trial
build can set SPACE_FULL_SIZE_WORLDS=0 or 1 in the environment; nothing else may
choose a radius.
"""
from __future__ import annotations

import os
from pathlib import Path
import re

HEADER = Path(__file__).resolve().parents[3]/"Source/PlanetCore/Public/PlanetSizes.h"
SWITCH = "SPACE_FULL_SIZE_WORLDS"


def full_size(text=None):
    chosen = os.environ.get(SWITCH)
    if chosen is None:
        found = re.findall(rf"^#define {SWITCH} ([01])\s*$",HEADER.read_text() if text is None else text,re.M)
        if len(found) != 1:
            raise ValueError("No single switch for the size of the worlds")
        chosen = found[0]
    if chosen not in ("0","1"):
        raise ValueError(SWITCH+" is 0 or 1")
    return chosen == "1"


def radius(world="Arden",*,full=None):
    """Metres. The first list in the header is the full size, the second the old one."""
    text = HEADER.read_text()
    found = re.findall(rf"\bk{world}RadiusM = (\d+)\.",text)
    if len(found) != 2:
        raise ValueError("Expected two sizes for "+world)
    return float(found[0 if (full_size(text) if full is None else full) else 1])
