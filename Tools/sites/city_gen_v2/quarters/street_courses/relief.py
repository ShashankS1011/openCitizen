"""Drainage, vault doors and threshold joints. All offsets are site metres."""

from __future__ import annotations

from ...streets import roads
from ..wards import unit
from .cast import Deck


def landing(m, alloy, light):
    # The stock cane strip and two visible joints own the first .228 of this
    # dipped kerb. The guides flare from that sill into the approaching walk.
    w = m.depth
    if not m.fits(0.07, m.length - 0.07, w * 0.26, w * 0.86):
        return
    for direction in (-1, 1):
        a = m.length * 0.5 + direction * 0.62 - 0.175
        m.band(a, a + 0.35, w * 0.26, w * 0.71, "tire", tail=direction * 0.31, head=-direction * 0.31)
        m.band(
            a + 0.071,
            a + 0.28,
            w * 0.26 + 0.07,
            w * 0.57,
            alloy,
            0.016,
            tail=direction * 0.19,
            head=-direction * 0.19,
        )
        b = a + 0.071 + direction * 0.258
        m.band(b, b + 0.21, w * 0.602, w * 0.684, light, 0.016)
    m.band(0.24, m.length - 0.24, 0.76 * w, 0.86 * w, "slate", tail=0.22, head=0.22)


def inlet(m, a, b, alloy, grate, fine):
    """Trapped gutter mouth with an asymmetric clean-out cover and contact ribs."""
    y = 0.115 * m.depth
    size = min(0.97, 0.312 * m.depth)
    # Cut a true aperture around the raised casting. Its four sloping
    # edges now meet the gasket on a seam, with no dark face underneath.
    m.band(a, b - 1.21, y, y + size, "tire", tail=0.31)
    m.band(b - 0.22, b, y, y + size, "tire", head=0.14)
    m.band(b - 1.21, b - 0.22, y, y + 0.061, "tire")
    m.band(b - 1.21, b - 0.22, y + size - 0.074, y + size, "tire")
    # Dark iron below the bevel reads as the compression gasket.
    if fine:
        m.boss(b - 1.21, y + 0.061, 0.99, size - 0.135, alloy)
    else:
        m.band(b - 1.21, b - 0.22, y + 0.061, y + size - 0.074, alloy, 0.016, tail=0.14)
    if fine:
        m.seal(b - 0.845, y + size * 0.5, min(0.175, size * 0.211), "black", 0.026)
    else:
        m.band(b - 0.97, b - 0.70, y + size * 0.40, y + size * 0.60, "black", 0.023)
    m.band(a + 0.36, b - 1.34, y + 0.09, y + size - 0.09, grate, 0.016)
    if fine:
        for i in range(3):
            start = a + 0.54 + (b - a - 2.28) * i * 0.5
            m.band(start, start + 0.115, y + 0.09, y + size - 0.09, "steel", 0.023, tail=0.16, head=-0.16)
        m.band(b - 0.57, b - 0.455, y + size * 0.28, y + size * 0.71, "black", 0.026)
    else:
        m.band(a + 0.49, b - 1.48, y + size * 0.435, y + size * 0.565, "steel", 0.023)


def rib(m, a, b, alloy, detailed, i):
    """Set a keyed rainwater runner beside the original slot."""
    y, depth = 0.115 * m.depth, min(0.59, 0.152 * m.depth)
    if not m.fits(a, b, y, y + depth):
        return
    # Scarf joints alternate with each cast section. One end carries the exposed
    # bronze clamp, rather than one uninterrupted band stretching along a block.
    if i % 2:
        m.band(a, b, y, y + depth, "slate", tail=0.13, head=0.44)
        m.band(b - 1.34, b - 0.20, y + 0.073, y + depth - 0.082, alloy, 0.016, tail=-0.21, head=0.37)
    else:
        m.band(a, b, y, y + depth, "slate", tail=0.44, head=0.13)
        m.band(a + 0.20, a + 1.34, y + 0.073, y + depth - 0.082, alloy, 0.016, tail=0.37, head=-0.21)
    if detailed and 3.10 < b - a <= 3.58:
        x = a + 0.23 if i % 2 else b - 1.43
        m.band(x, x + 1.20, y + 0.066, y + depth - 0.065, "tire", 0.016, tail=0.125, head=0.125)
    if detailed and b - a > 3.58:
        x = a + 0.23 if i % 2 else b - 1.85
        m.band(x, x + 1.62, y + 0.074, y + depth - 0.08, "tire", 0.016, tail=0.126, head=0.126)
        m.band(x + 0.22, x + 0.8, y + 0.121, y + depth - 0.134, "steel", 0.024)


def tread(m, a, b, ward, alloy, fine, i):
    # Return the cast joint across the inner walking surface. Leave the full
    # 19 cm limestone coping at the property line free, including at an angle.
    w = m.depth
    y = w - 0.80
    if i % 3 and m.fits(a, b, y, w - 0.27):
        m.band(
            a,
            b,
            y,
            w - 0.27,
            "concrete" if ward.wear > 0.48 else "stone",
            tail=0.37 if i % 2 else 0.14,
            head=0.14 if i % 2 else 0.37,
        )
    x = b - 0.16
    start = min(w * 0.47, 1.566)
    end = y - 0.045
    if end - start < 0.35 or not m.fits(x - 0.64, b, start, end):
        return
    m.band(x, b, start, end, "slate", tail=-0.31, head=0.31)
    if fine and end - start <= 0.75 and b - a > 3.0 and m.fits(a, b - 0.86, start - 0.01, end):
        m.band(a + 0.10, b - 0.86, start, end, "concrete", tail=0.305, head=0.27)
        m.band(a + 0.27, a + 0.73, start + 0.078, end - 0.078, alloy, 0.016, tail=0.18, head=0.18)
    if fine and end - start > 0.75:
        m.band(x - 0.365, x - 0.21, start + 0.27, end, alloy, tail=-0.25, head=0.25)
        if b - a > 3.0 and i % 2 and m.fits(a + 0.12, b - 0.89, start, end):
            m.band(
                a + 0.12,
                b - 0.89,
                start,
                end,
                "stone" if ward.wealth > 0.5 else "deck",
                tail=0.22,
                head=0.31,
            )
            m.band(a + 0.21, a + 0.54, start + 0.18, end - 0.146, "slate", 0.016, tail=0.19, head=-0.19)
            m.band(a + 0.34, a + 0.59, start + 0.24, start + 0.41, alloy, 0.023)


def walk(m, ward, seed, alloy, grille, detailed):
    x, w = m.length, m.depth
    # Align every cut with the existing transverse joint and leave the dark
    # rain slot already present between .068 and .091 of the width exposed.
    count = min(22, max(1, round(x / 4.67)))
    step = x / count
    gate = int(seed * count)
    for i in range(count):
        a, b = step * i + 0.084, step * (i + 1) - 0.084
        fine = detailed or (i == gate and seed < 0.34)
        if (i - gate) % (3 if detailed else 5) == 0 and b - a > 3.06 and m.fits(a, b, w * 0.114, w * 0.43):
            inlet(m, a, b, alloy, grille, fine)
        else:
            rib(m, a, b, alloy, detailed, i + gate)
        if detailed or i % 3 != gate % 3:
            tread(m, a, b, ward, alloy, detailed, i + gate)


def shoulder(m, ward, seed, alloy, detailed):
    # Keep both the powered spine and the cast stone return. The road-facing
    # edge of each cover is well outboard of the ordinary two-way service lane.
    x, w = m.length, m.depth
    inner = max(roads.side(w * 2.0) + 1.91, w - 2.85)
    outer = w - 0.61
    if outer - inner < 0.53 or x < 5.67:
        return
    n = min(14, max(2, round(x / 6.12)))
    for j in range(n):
        a, b = (j + 0.047) * x / n, (j + 0.953) * x / n
        deep = outer - inner > 1.0 and (j + int(3 * seed)) % 3 == 0
        y = inner if deep else outer - 0.55
        if not m.fits(a, b, y, outer):
            continue
        if deep:
            m.band(a + 0.97, b - 0.58, y, outer, "slate", tail=-0.97, head=-0.58)
            m.band(
                a + 1.08,
                b - 0.71,
                y + 0.13,
                outer - 0.155,
                "deck" if ward.industry > 0.42 else "stone",
                0.016,
                tail=-0.78,
                head=-0.45,
            )
            m.band(a + 1.18, a + 1.47, y + 0.31, outer - 0.31, alloy, 0.023, tail=-0.66, head=0.66)
            if detailed and b - a > 4.55:
                m.band(b - 1.81, b - 0.81, y + 0.23, outer - 0.23, "tire", 0.023, tail=0.32, head=-0.32)
                m.band(b - 1.61, b - 0.95, y + 0.32, y + 0.61, alloy, 0.028, tail=0.04, head=-0.04)
                for offset in (0.35, 0.56, 0.77):
                    m.band(
                        a + 1.81,
                        b - 2.05,
                        y + offset,
                        y + offset + 0.104,
                        "slate",
                        0.023,
                        tail=-0.045,
                        head=0.045,
                    )
        elif detailed or j % 2:
            m.band(a + 0.37, b - 0.59, y, outer, "slate", tail=-0.37, head=-0.59)
            if detailed:
                m.band(a + 0.82, b - 0.77, y + 0.089, outer - 0.083, "deck", 0.016, tail=-0.29, head=-0.38)


def threshold(m, alloy, detailed):
    """Return the channel through the stone sill without painting stripes.

    Pair the centre covers over the existing trench. Keep both running lanes clear.
    Older civic crossings have bespoke covers of their own.
    """
    w, x = m.depth, m.length
    outer = max(roads.side(w * 2.0) + 1.97, w - 2.12)
    if outer < w - 0.78 and m.fits(x * 0.16, x * 0.84, outer, w - 0.13):
        a, b = x * 0.162, x * 0.838
        m.band(a + 0.17, b - 0.17, outer, w - 0.135, "tire", tail=-0.17, head=-0.17)
        m.band(a + 0.25, b - 0.25, outer + 0.096, w - 0.26, "stone", 0.016, tail=-0.132, head=-0.132)
        m.band(a + 0.33, a + 0.57, outer + 0.192, w - 0.35, alloy, 0.023, tail=-0.118, head=0.118)
        if detailed and w - outer > 1.6:
            m.band(a + 0.79, b - 0.41, outer + 0.27, outer + 0.51, "slate", 0.023, tail=-0.116, head=0.116)
            m.band(a + 0.73, b - 0.45, w - 0.82, w - 0.58, "slate", 0.023, tail=-0.116, head=0.116)
    # The late kerb pass can fit a 22 cm physical crest plate up to
    # 14 cm off the centreline. Leave the joint and its returns exposed.
    if detailed and m.fits(x * 0.16, x * 0.84, 0.22, 0.97):
        m.plate(x * 0.5, 0.60, x * 0.673, 0.72, 0.127, "slate", 0.008)
        m.band(x * 0.264, x * 0.745, 0.33, 0.83, "deck", 0.016, tail=0.096, head=0.096)
        m.band(x * 0.343, x * 0.441, 0.44, 0.72, alloy, 0.023)


def draw(out, row, ward, detailed):
    kerb = Deck(out, row.walk, row.depth, row.blocked)
    seed = unit("storm", row.walk[0], row.walk[1])
    alloy = "bronze" if ward.wealth > 0.48 else "steel"
    if ward.industry > 0.70 and seed < ward.wear * 0.52:
        alloy = "oxide"
    if kerb.clear:
        if row.landing:
            landing(kerb, alloy, "cyan" if ward.colour > 0.49 else "warm")
        else:
            walk(kerb, ward, seed, alloy, "grate" if ward.wear > 0.52 else "deck", detailed)
    if not row.service:
        road = Deck(out, row.road, row.shoulder, row.blocked)
        if road.clear:
            if row.landing:
                threshold(road, alloy, detailed)
            else:
                shoulder(road, ward, seed, alloy, detailed)
