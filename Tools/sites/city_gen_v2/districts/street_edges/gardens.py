"""Garden bays between stair cuts in a downhill retaining wall.

Draw each bay in a horizontal wall frame. X runs from left to right facing
the wall. The wall face is Y=0 and Z=0 is terrace height. Positive drop
distances run down to the road. The mineral beds stay level even when
the masonry follows a steep crossfall. The path fitter owns both ends.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from random import Random

from ...waterfront_mesh import rect
from ..crowns.saddle import (
    ALLOY,
    BLUE,
    BRASS,
    COPPER,
    DARK,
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
from .garden_plants import CARMINE, CREAM, row
from .garden_reliefs import fins, intake, panel, slats, sun

ROCK = _slot("MI_PBR_CliffRock")
LIME = _slot("MI_PBR_LimestoneClad")
WOOD = _slot("MI_PBR_TeakMarine")
TEAL = _slot("MI_PBR_AccentTeal")
AMBER = _slot("MI_Emissive_Amber")
PINK = _slot("MI_NL41_Rose")


@dataclass(frozen=True)
class District:
    shell: int
    trim: int
    field: int
    light: int
    panels: tuple
    form: float
    flower: int


DISTRICTS = {
    "capitol_civic": District(PEARL, BRASS, SLATE, HONEY, (sun, sun, slats), 0.832, CREAM),
    "grand_starport": District(BLUE, ALLOY, DARK, ICE, (fins, fins, intake), 0.79, CREAM),
    "maritime_harbor": District(TEAL, WOOD, SLATE, HONEY, (intake, slats), 0.853, CARMINE),
    "east_foundry": District(SLATE, COPPER, IRON, AMBER, (intake, intake, fins), 0.907, CREAM),
    "midtown_residential": District(WOOD, PEARL, SPAR, WHITE, (slats, slats, sun), 1.0, CARMINE),
    "hillside_oldtown": District(LIME, WOOD, BRASS, HONEY, (sun, slats), 1.038, CARMINE),
    "neon_underworld": District(SPAR, COPPER, INK, PINK, (fins, slats), 0.814, CARMINE),
}


@dataclass(frozen=True)
class Bank:
    width: float
    left: float
    right: float

    def road(self, x):
        return -0.5 * (self.left + self.right) + (self.left - self.right) * x / self.width

    def course(self, x, y, w, d, cut, lift):
        return [(u, v, self.road(u) + lift) for u, v, _ in rect(x, y, 0.0, w, d, cut)]


def backbone(m, b, c):
    w = b.width - 0.032
    # Grade the entire shoe, including the front two corners.
    m.loft(
        [b.course(0.0, -0.068, w, 0.136, 0.0, -0.134), rect(0.0, -0.068, -0.102, w, 0.136)],
        c.field,
        True,
    )
    m.loft(
        [b.course(0.0, -0.147, w, 0.256, 0.0, -0.123), b.course(0.0, -0.147, w, 0.256, 0.0, 0.204)],
        IRON,
        True,
    )
    m.box(0.0, -0.107, -0.111, w, 0.206, 0.079, c.shell, True)
    for side in (-1.0, 1.0):
        x = side * (w * 0.5 - 0.215)
        z = b.road(x)
        m.loft(
            [
                b.course(x, -0.293, 0.417, 0.543, 0.083, -0.131),
                rect(x, -0.293, z + 0.218, 0.417, 0.543, 0.083),
                rect(x, -0.187, -0.253, 0.289, 0.341, 0.041),
                rect(x, -0.172, -0.086, 0.4, 0.319, 0.081),
            ],
            c.shell,
            True,
        )
        # Each lamp lies on the raked face of its own forward pier.
        m.beam((x, -0.518, z + 0.317), (x, -0.349, -0.221), 0.151, c.trim, depth=0.158)
        m.beam((x, -0.578, z + 0.358), (x, -0.405, -0.291), 0.068, c.light, depth=0.054)


def basin(m, b, c, x, w):
    y = -0.761
    # Separate level gravel shelves let runoff collect at the uphill end
    # without forcing an oversized exposed foundation at the lower end.
    top = max(b.road(x - w * 0.5), b.road(x + w * 0.5)) + 0.461
    shoulder = rect(x, y, top - 0.089, w, 0.895, 0.168)
    m.loft(
        [
            b.course(x, y, w - 0.116, 0.811, 0.141, -0.128),
            b.course(x, y, w - 0.116, 0.811, 0.141, 0.14),
            shoulder,
        ],
        c.shell,
        True,
    )
    rim = [
        rect(x, y, top + dz, w + dw, d, cut)
        for dz, dw, d, cut in (
            (-0.105, 0.043, 0.936, 0.176),
            (-0.011, 0.074, 0.977, 0.198),
            (0.019, -0.15, 0.751, 0.141),
            (-0.072, -0.23, 0.672, 0.129),
        )
    ]
    m.loft([shoulder, *rim], c.trim, True, caps=False)
    m.face(rim[-1], ROCK, True)
    m.box(x, -1.223, top - 0.062, w - 0.386, 0.044, 0.039, c.field)
    for sign in (-1.0, 1.0):
        m.box(x + sign * (w * 0.5 - 0.307), -1.248, top - 0.067, 0.193, 0.065, 0.064, c.light)
    # An anti-scuff rail interrupted by two sealed watering ports.
    m.box(x, -1.183, top - 0.217, w - 0.521, 0.077, 0.119, c.field, True)
    m.box(x, -1.226, top - 0.219, w - 0.732, 0.028, 0.051, c.trim)
    for side in (-1.0, 1.0):
        p = m.moved(x + side * (w * 0.5 - 0.329), -1.167, top - 0.213)
        p.box(0.0, 0.0, 0.0, 0.188, 0.168, 0.201, c.shell, True)
        p.box(0.0, -0.093, 0.0, 0.083, 0.051, 0.079, c.trim)
    return top - 0.072


def bay(m, width, drop_left, drop_right, zone, seed):
    """Build one closed, sloped bay in metres, with all planting inside the frontage."""
    if (
        not all(isfinite(a) for a in (width, drop_left, drop_right))
        or not 3.6 <= width <= 7.0
        or min(drop_left, drop_right) < 0.8
        or max(drop_left, drop_right) > 4.3
        or abs(drop_left - drop_right) > 0.1 * width + 1.0e-7
    ):
        raise ValueError("Invalid retaining garden width or grade")
    bank = Bank(width, drop_left, drop_right)
    c = DISTRICTS[zone]
    rng = Random(int(seed))
    backbone(m, bank, c)
    count = (
        2 if width >= 4.416 and (abs(drop_right - drop_left) > 0.172 or rng.random() < 0.637) else 1
    )
    span = width - rng.uniform(1.016, 1.25)
    pitch = span / count
    beds = []
    for i in range(count):
        x = (i + 0.5 - 0.5 * count) * pitch
        w = pitch - 0.151
        soil = basin(m, bank, c, x, w)
        beds.append((x, w, soil))
    space = -0.294 - max(h for x, w, h in beds)
    panel(m, c, width - 1.052, space, rng)
    clusters = max(4, min(8, round(span / 0.612)))
    for i, (x, w, z) in enumerate(beds):
        n = clusters // count + int(i < clusters % count)
        inset = min(0.277, 0.174 * w)
        row(m, x - w * 0.5 + inset, x + w * 0.5 - inset, z, n, rng, c.form, c.flower)
