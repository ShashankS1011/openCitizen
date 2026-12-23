"""Three station balconies fitted to existing street level changes."""

import shapely as s

from ...urban_blocks.fabrication import plate
from . import linings
from .datum import DOCK, LOGGIA, QUAY
from .places import furnish
from .shelter import shelter
from .steps import descent, guard, pier


def trace(m, points, *, z=-0.01, thin=False):
    for i, (a, b) in enumerate(zip(points, points[1:])):
        guard(m, (*a, z), (*b, z), thin=thin, first=not i)


def pavilion(m, site):
    # The original cut extends to +/-12.96. The guard sits on the solid
    # 88 cm shoulder and turns back before the 2.85 m stair opening. The
    # offset Waterfront flight is three metres west of the centreline.
    quay = site is QUAY
    sign = -1 if quay else 1
    end = -4.48 if quay else -7.85
    lip = -4.64 if quay else 1.64
    trace(m, [(lip, -12.55), (sign * 12.926, -12.55), (sign * 12.926, end)], z=-0.026, thin=True)
    for x, y, h in site.bearings[:4]:
        pier(m, x, y, h, -0.187)


def tidal(m):
    deck = s.Polygon(
        [
            (-12.944, -4.48),
            (-18.49, -4.48),
            (-19.08, -3.89),
            (-19.08, 1.91),
            (-18.51, 2.48),
            (-12.944, 2.48),
        ]
    )
    plate(m, deck, -0.234, -0.01, m.deck, m.slate, m.graphite, solid=True)
    trace(m, [*list(deck.exterior.coords)[:5], (-15.334, 2.48)])
    # Enclose the narrow reveal on the apron side of the landing.
    m.box(-13.025, 6.21, -1.593, 0.178, 7.46, 3.157, m.graphite, True)
    guard(m, (-12.999, 2.48, -0.01), (-12.999, 9.91, -0.01), thin=True)


def transfer(m):
    deck = s.Polygon(
        [
            (12.944, -7.85),
            (16.11, -7.85),
            (16.53, -7.43),
            (16.53, -1.11),
            (15.92, -0.56),
            (15.136, -0.56),
            (15.136, 4.53),
            (14.75, 4.96),
            (14.75, 7.98),
            (12.944, 7.98),
        ]
    )
    plate(m, deck, -0.229, -0.01, m.deck, m.slate, m.graphite, solid=True)
    trace(m, [*list(deck.exterior.coords)[:8], (14.75, 5.451)])
    trace(m, [(14.75, 7.849), (14.75, 7.98), (12.944, 7.98)])
    # Deep structural sill over the yard's low return.
    m.box(14.001, 1.986, -0.441, 1.92, 4.432, 0.47, m.graphite, True)
    m.box(13.856, 6.006, -0.441, 1.647, 3.62, 0.47, m.graphite, True)


def orrery(m):
    deck = s.Polygon(
        [
            (56.42, 385.845),
            (82.48, 385.845),
            (82.48, 381.48),
            (83.26, 380.68),
            (88.39, 380.68),
            (89.38, 381.67),
            (89.38, 385.69),
            (91.42, 385.69),
            (91.42, 388.029),
            (56.42, 388.029),
        ]
    )
    plate(m, deck, 9.464, 9.704, m.stone, m.slate, m.graphite, solid=True)
    trace(m, [(56.47, 387.96), (91.42, 387.96), (91.42, 387.539)], z=9.704)
    trace(m, [(89.30, 381.7), (89.30, 385.741), (91.42, 385.741)], z=9.704)


def build(m, site):
    if site is LOGGIA:
        x, y, z, _ = site.origin
        m = m.moved(-x, -y, -z)
        orrery(m)
    else:
        pavilion(m, site)
        (tidal if site is QUAY else transfer)(m)
    descent(m, site)
    furnish(m, site)
    linings.cheeks(m, site)
    if site is QUAY:
        linings.quay(m)
    elif site is DOCK:
        linings.dock(m)
    shelter(m, site)
