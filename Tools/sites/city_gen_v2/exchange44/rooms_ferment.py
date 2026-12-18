"""Four accessible chambers around a common condenser. Each frame runs outwards on both axes."""

from __future__ import annotations

from .brewery import mash
from .fishery import brine
from .forms import (
    quarter,
)
from .market import orchard
from .taproom import tasting


def build(p, hall):
    for r, builder in zip(hall.rooms, (orchard, tasting, mash, brine)):
        builder(quarter(p, r), r)
