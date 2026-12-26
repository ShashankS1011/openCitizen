"""Closed retaining-wall elevations for the lower streets of Port Meridian."""

from __future__ import annotations

import math
import random

from . import services, lanterns, inlays
from .frame import frame
from .frontage import styles, sequence

__all__ = ("draw", "styles", "sequence")

_DRAW = {
    fn.__name__: fn
    for fn in (
        services.intake,
        services.outrigger,
        services.manifold,
        services.flue,
        lanterns.clerestory,
        lanterns.kiln,
        lanterns.arcade,
        inlays.eclipse,
        inlays.resonator,
    )
}


def draw(p, *, width, left, right, zone, seed, high=True, style=None, suite=None):
    """Fit one bay in a studio frame centred on the top wall edge, -Y streetward.

    Width is horizontal. Left and right are positive drops to grade at the two
    ends. Give bays separate seeds and a common suite for a continuous run.
    Reserve 20 cm for the whole bay and 46 cm above 2.8 m if high.
    """
    if (
        not all(map(math.isfinite, (width, left, right)))
        or width < 2.6999
        or min(left, right) < 3.2999
    ):
        raise ValueError("Need a closed wall at least 2.7 m wide and 3.3 m high")
    if style is None:
        style = random.Random(seed).choice(styles(zone))
    if style not in _DRAW:
        raise ValueError(f"Unknown retaining wall style {style!r}")
    bay = frame(p, width, left, right, zone, random.Random(f"{zone}/{seed}"), high, suite)
    _DRAW[style](bay)
    return style
