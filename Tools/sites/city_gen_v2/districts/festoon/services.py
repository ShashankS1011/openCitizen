"""Small details secured at a spare cable clamp. No unattached ornaments."""

from __future__ import annotations

from math import sin, cos, tau


def reserve(m, coat, g):
    """A repair coil. Both ends enter a common saddle with a retaining strap."""
    width = g.uniform(0.105, 0.175)
    height = g.uniform(0.105, 0.163)
    loops = 2
    wire = []
    for i in range(loops * 14 + 1):
        t = i / 14.0
        a = t * tau
        wire.append((width * sin(a), 0.033 * (t - 1.0), height * (cos(a) - 1.0) - 0.118))
    m.cable(wire, 0.026, m.tire, 6)
    m.drum(0.0, 0.0, -0.061, 0.023, 0.023, 0.122, m.graphite, 7)
    m.box(0.0, 0.0, -0.119, 0.112, 0.104, 0.044, coat, cut=0.014)
    m.box(0.0, 0.0, -0.119 - height * 2.0, 0.062, 0.081, 0.034, m.orange, cut=0.01)
    m.box(width, 0.0, -0.118 - height, 0.038, 0.082, 0.049, m.steel, cut=0.012)


def streamers(m, coat, g):
    """A pair of frayed lengths of sailcloth. Wind catches the free tips differently."""
    m.drum(0.0, 0.0, -0.066, 0.016, 0.016, 0.116, m.bronze, 7)
    m.beam((-0.101, 0.0, -0.117), (0.101, 0.0, -0.117), 0.029, coat, n=7)
    drift = g.uniform(-0.108, 0.108)
    for sign in (-1.0, 1.0):
        height = g.uniform(0.31, 0.521)
        ink = g.choice((m.wine, m.red, m.indigo))
        rings = []
        twist = g.uniform(-0.99, 0.99)
        for i in range(8):
            t = i / 7.0
            x = sign * (0.051 + 0.056 * t * t)
            y = drift * t + sign * 0.032 * sin(t * 6.7)
            z = -0.117 - height * t
            a = t * twist + 0.38 * sin(t * 7.0)
            w = 0.036 if i < 6 else 0.034 if i == 6 else 0.012
            rings.append(
                [
                    (x + w * u * cos(a) - v * sin(a), y + w * u * sin(a) + v * cos(a), z)
                    for u, v in ((-1, -0.006), (-1, 0.006), (1, 0.006), (1, -0.006))
                ]
            )
        m.loft(rings[:6], ink)
        m.loft(rings[5:7], m.brass, caps=False)
        m.loft(rings[6:], ink)


def choose(run, lamps, worn, g):
    """Find clear space between two loads with room for the loose end."""
    mood = run.mood
    trade = {run.a.shop.key, run.b.shop.key}
    fabric = mood.family in ("market", "night", "residential") or "dye" in trade
    if not fabric and not worn:
        return
    if g.random() > 0.135 + 0.64 * mood.seediness + 0.21 * mood.activity:
        return
    ties = sorted([0.0, 1.0, *(q.point for q in lamps)])
    possible = []
    for left, right in zip(ties, ties[1:]):
        if (right - left) * run.length < 1.269:
            continue
        station = left + (right - left) * g.uniform(0.407, 0.59)
        if run.local and run.a.shop.door is not None:
            x = run.a.offset + (run.b.offset - run.a.offset) * station
            if abs(x - run.a.shop.door) < 0.92:
                continue
        possible.append(station)
    if possible:
        return g.choice(possible), streamers if fabric else reserve
