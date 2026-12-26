"""Street section in metres. +X along the frontage, +Y up, +Z out to the street."""

from __future__ import annotations

from dataclasses import dataclass
from math import cos, radians, sin
from random import Random

from ....urban_blocks.fabrication import ASHLAR, MAT
from ...crowns.saddle import (
    ALLOY,
    BLUE,
    BRASS,
    COPPER,
    DARK,
    HONEY,
    ICE,
    INK,
    IRON,
    PAINT,
    PEARL,
    SLATE,
    SPAR,
    WHITE,
)


def _coat(name):
    return next(i for i, coat in enumerate(MAT) if coat[0] == name)


TILE = _coat("MI_PBR_CeramicSlateTile")
CELADON = _coat("MI_PBR_CeramicBathTile")
TEAK = _coat("MI_PBR_TeakMarine")
WOOD = _coat("MI_PBR_WalnutPolished")
SAND = _coat("MI_PBR_WarmSandstone")
TEAL = _coat("MI_PBR_AccentTeal")
ROSE = _coat("MI_NL41_Rose")
JADE = _coat("MI_NL41_Jade")
EMBER = _coat("MI_NL41_Ember")
RED = _coat("MI_PBR_AccentRed")
WARM = _coat("MI_Emissive_WarmWindow")

# Wear plate, visible casing, edge metal, local highlight and diffuser.
FINISHES = {
    "grand_starport": (
        (DARK, PEARL, ALLOY, BLUE, ICE),
        (SPAR, SLATE, ALLOY, PAINT, WHITE),
        (DARK, BLUE, ALLOY, PEARL, HONEY),
        (SLATE, PEARL, BRASS, TEAL, WHITE),
    ),
    "east_foundry": (
        (IRON, SLATE, COPPER, PAINT, HONEY),
        (SPAR, IRON, ALLOY, RED, WHITE),
        (IRON, SLATE, BRASS, RED, HONEY),
    ),
    "capitol_civic": (
        (SLATE, ASHLAR, BRASS, PEARL, WHITE),
        (DARK, PEARL, COPPER, BLUE, WHITE),
    ),
    "hillside_oldtown": (
        (TILE, SAND, COPPER, TEAK, HONEY),
        (TILE, ASHLAR, BRASS, WOOD, WARM),
    ),
    "midtown_residential": (
        (SLATE, CELADON, BRASS, TEAL, WARM),
        (TILE, PEARL, COPPER, TEAK, HONEY),
    ),
    "neon_underworld": (
        (DARK, TILE, BRASS, RED, ROSE),
        (IRON, DARK, ALLOY, TEAL, JADE),
        (TILE, BLUE, COPPER, PEARL, EMBER),
    ),
    "maritime_harbor": (
        (DARK, TEAK, BRASS, TEAL, JADE),
        (SPAR, BLUE, ALLOY, TEAK, HONEY),
    ),
}


@dataclass(frozen=True)
class Bay:
    q: object
    w: float
    h: float
    rng: Random
    zone: str
    liner: int
    coat: int
    trim: int
    accent: int
    light: int


def panel(q, x, y, width, height, mat, front=0.056, cut=0.07, rear=0.011, solid=False, n=1):
    """Raised filleted plate, embedded in the liner unless a bearing is given."""
    q.box(x, y, 0.5 * (front + rear), width, height, front - rear, mat, solid, cut=cut, segments=n)


def shell(q, rim, rear, front, mat, solid=False):
    """A convex, counter-clockwise profile seen from the street."""
    q.loft([[(x, y, z) for x, y in rim] for z in (rear, front)], mat, solid)


def ribbon(q, stations, rear, front, mat, solid=False):
    """Moulded vertical fin. Each horizontal station has (height, left, right)."""
    q.loft(
        [[(a, y, rear), (a, y, front), (b, y, front), (b, y, rear)] for y, a, b in stations],
        mat,
        solid,
    )


def lines(q, xy, thick, mat, depth, *, z):
    for a, b in zip(xy, xy[1:]):
        q.beam((*a, z), (*b, z), thick, mat, depth)


def arc(q, x, y, radius, start, end, width, mat, rear, front, n):
    """Open cast annulus. Angles in degrees."""
    sections = []
    for k in range(n + 1):
        t = radians(start + (end - start) * k / n)
        sections.append(
            [
                (x + r * cos(t), y + r * sin(t), z)
                for r, z in (
                    (radius, rear),
                    (radius, front),
                    (radius + width, front),
                    (radius + width, rear),
                )
            ]
        )
    q.loft(sections, mat)


def frame(p, width, left, right, zone, rng, high, suite):
    """Follow the measured pavement grade, retain level sills and cap the old wall."""
    side = rng.choice((-1, 1))
    w = width - 0.40
    sill = 0.38
    h = min(left, right) - sill - 0.34
    q = p.elevation().moved(y=-min(left, right) + sill, side=side)
    palette = rng if suite is None else Random(f"{zone}/{suite}/trim")
    b = Bay(q, w, h, rng, zone, *palette.choice(FINISHES.get(zone, FINISHES["grand_starport"])))
    gradient = side * (right - left) / width

    def toe(x):
        return -0.5 * abs(right - left) - sill - gradient * x

    half = 0.5 * width - 0.011
    # Inset dark gasket behind the perimeter moulding, positive overlap into the host.
    rim = [
        (-half, toe(-half) + 0.008),
        (half, toe(half) + 0.008),
        (half, h + 0.318),
        (-half, h + 0.318),
    ]
    shell(q, rim, -0.005, 0.018, INK, True)
    d = half - 0.015
    shell(
        q,
        [(-d, toe(-d) + 0.013), (d, toe(d) + 0.013), (d, -0.068), (-d, -0.068)],
        0.012,
        0.118,
        b.liner,
        True,
    )
    edge = half - 0.054
    skirt = [
        (-edge, toe(-edge) + 0.049),
        (edge, toe(edge) + 0.049),
        (edge, toe(edge) + 0.099),
        (-edge, toe(-edge) + 0.099),
    ]
    shell(q, skirt, 0.106, 0.135, b.trim)
    panel(q, 0, -0.039, width - 0.083, 0.116, b.coat, 0.162, 0, solid=True)

    # Each jamb is a continuous structural spine. Keep fine returns out of physics.
    for s in (-1, 1):
        x = s * (w * 0.5 + 0.095)
        panel(q, x, h * 0.50, 0.155, h + 0.054, b.coat, 0.151, 0, solid=True)
        panel(q, x + 0.038 * s, h * 0.50, 0.034, h - 0.049, b.trim, 0.171, 0.009, 0.138)
        panel(q, x - 0.024 * s, h * 0.50, 0.046, h - 0.18, b.liner, 0.159, 0.016, 0.144)
        for y in (0.098, h - 0.10):
            panel(q, x, y, 0.18, 0.118, b.liner, 0.179, 0.024, 0.122)

    # The undersurface of the deep cornice always clears the street by 2.9 m.
    out = palette.uniform(0.337, 0.434) if high and min(left, right) >= 3.32 else 0.188
    cut = 0.157 if suite is None else 0.022
    q.loft(
        [
            [(a, y, d) for a, y in ((-x, lo), (x, lo), (x, hi), (-x, hi))]
            for d, x, lo, hi in (
                (0.010, half - 0.011, h - 0.022, h + 0.29),
                (out - 0.055, half - 0.70 * cut, h + 0.090, h + 0.25),
                (out, half - cut, h + 0.162, h + 0.222),
            )
        ],
        b.coat,
        True,
    )
    panel(q, 0, h + 0.190, width - 2 * cut - 0.038, 0.025, b.trim, out + 0.008, 0.010, out - 0.011)
    # The strip is fastened *under* the rake to light the panel, at full reveal.
    q.box(0, h + 0.013, 0.010 + 0.32 * (out - 0.065), w * 0.81, 0.039, 0.042, b.light)
    return b
