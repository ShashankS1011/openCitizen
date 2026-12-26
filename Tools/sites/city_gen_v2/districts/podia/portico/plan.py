"""Addresses, room divisions and use of the two-storey bay arcades.

Each room is one full survey unit. A pair of four-metre fronts can trade
places with the eight-metre hall. The height and width of the rear service
wall change with the depth of both fitted rooms. The outer gatehouses have
a second ring of workrooms beyond the stairwell.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

from ....quarters.wards import unit
from ...crowns.saddle import (
    ALLOY,
    BLUE,
    BRASS,
    COPPER,
    DARK,
    HONEY,
    ICE,
    PAINT,
    PEARL,
    SLATE,
    WHITE,
    _slot,
)
from .. import banks
from ..piers import WALK
from .source import PREFIX, SURVEY, TEAL

ROSE = _slot("MI_PBR_WalnutPolished")
DECK = WALK + 4.55
HEAD = 7.89
TREADS = 26
STEP = (DECK - WALK) / TREADS
GOING = 0.316
FIRST = 2.36
LAND = FIRST + TREADS * GOING
RISE_X = 16.0
RING = 8.04
BAR = 11.76
DECK_IN = 4.0
DECK_OUT = 13.98
STAIR_TOP = 12.51
CORNERS = ((-1, -1), (1, -1), (1, 1), (-1, 1))


@dataclass(frozen=True)
class Section:
    name: str
    cladding: int
    rim: int
    trim: int
    lamp: int
    bays: tuple[str, ...]
    turn: int
    mouth: float
    bay: float

    @property
    def wide(self):
        return len(self.bays) == 8

    @property
    def ox(self):
        return 6.0 if self.wide else 0.0

    @property
    def width(self):
        return 35.35 if self.wide else 19.72

    @property
    def depth(self):
        return 19.12 if self.wide else 20.36


# The first digit faces the central street. The other faces the weather.
def describe(name, shell, rim, trim, lamp, rooms, turn, mouth, bay):
    return Section(name, shell, rim, trim, lamp, tuple(rooms.split()), turn, mouth, bay)


FAMILIES = {
    PREFIX + s.name: s
    for s in (
        describe(
            "aerostat",
            SLATE,
            PEARL,
            TEAL,
            ICE,
            "84 66 68 84 46 88 84 66",
            1,
            4.76,
            5.04,
        ),
        describe(
            "confluence", PEARL, SLATE, TEAL, WHITE, "44 68 88 64", -1, 4.52, 4.97
        ),
        describe("consulate", PEARL, BLUE, BRASS, HONEY, "66 88 88 66", 1, 4.39, 5.15),
        describe(
            "gatehouse",
            BLUE,
            SLATE,
            PAINT,
            HONEY,
            "68 48 66 48 84 68 46 84",
            -1,
            4.52,
            4.62,
        ),
        describe("laguna", TEAL, PEARL, COPPER, HONEY, "46 66 48 84", -1, 5.32, 4.57),
        describe("mistral", SLATE, DARK, ALLOY, ICE, "84 64 86 68", 1, 4.71, 4.72),
        describe("observatory", BLUE, PEARL, BRASS, ICE, "66 84 46 68", 1, 5.09, 4.88),
        describe("solarium", PEARL, ROSE, BRASS, HONEY, "64 46 68 84", -1, 5.06, 4.77),
    )
}
assert FAMILIES.keys() == SURVEY.keys()


@dataclass(frozen=True)
class Island:
    index: int
    side: int
    end: int
    x: float
    start: float
    stop: float
    sizes: tuple[int, int]

    @property
    def gap(self):
        return self.stop - self.start - sum(u * 0.5 + 1.0 for u in self.sizes)

    @property
    def spine(self):
        return self.end * (self.start + self.sizes[0] * 0.5 + 1.0 + self.gap * 0.5)

    def fronts(self):
        for face, width in enumerate(self.sizes):
            sign = self.end if face else -self.end
            y = self.end * (self.stop if face else self.start)
            yield face, y, sign, width


def islands(s):
    for i, pair in enumerate(s.bays):
        side, end = CORNERS[i % 4]
        x = (s.bay + 4.0) if i < 4 else (25.91 + (0.46 if i % 2 else -0.46))
        sizes = tuple(int(v) for v in pair)
        start = s.mouth + (0.29 if (i + int(s.turn > 0)) % 2 else 0.0)
        stop = 15.62 if sum(sizes) == 16 else 14.89 if sum(sizes) >= 12 else 14.04
        r = Island(i, side, end, s.ox + side * x, start, stop, sizes)
        if r.gap < 0.32 or stop + 2.48 > s.depth:
            raise ValueError("Inadequate maintenance space for " + s.name)
        yield r


def tenants(s, address, district):
    """Prefer appropriate local work while spreading identical fronts apart."""
    port = district in ("east_foundry", "grand_starport", "maritime_harbor")
    night = district in ("neon_underworld", "hillside_oldtown")
    preferred = (
        ("nl41_splice", "tn50_chandler", "nl41_overhaul", "tn50_cast")
        if port
        else ("nl41_broth", "nl41_dye", "tn50_dive", "nl41_overhaul")
        if night
        else ("tn50_chart", "nl41_garden", "tn50_oven", "nl41_optic")
    )
    seen = {}
    for r in islands(s):
        for face, y, facing, width in r.fronts():
            choices = [k for k, size in banks.USES.items() if size[0] == width]
            for offset in (-2.0, 2.0) if width == 4 else (0.0,):
                x = r.x + offset

                def score(name):
                    other = seen.get(name, ())
                    penalty = sum(
                        1.75 * max(0.0, 1.0 - math.dist(p, (x, y)) / 24.0) + 0.11
                        for p in other
                    )
                    return (
                        unit("quayside-bank", address, r.index, face, offset, name)
                        + 0.34 * (name in preferred)
                        - penalty
                    )

                name = max(choices, key=score)
                seen.setdefault(name, []).append((x, y))
                yield banks.Lease(name, x, y, facing, r.index, bool(face))
