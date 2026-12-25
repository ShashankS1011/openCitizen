"""What lies under the armoured Wyvern's dash, in the kit of her rooms: deck plates with joints, a ribbed rubber mat for the pilot's heels, a
kick plate behind the pedals, and on both sides a cheek that closes the hole between the padded wall and the lower dash.

The pedals and their carriage are live parts of the first ship and keep their place (wyvern_transfer); so does the stand of the chair.
Metres, +X forward, +Y port, +Z up. Nothing here stands higher than a boot's sole is thick where one walks: collision is the hull's.
"""
from __future__ import annotations

import numpy as np

from armour_kit import Plating, Ring, X, Y, Z, bar, flush, plane, prism, rect, relief, shaped, sunk, unit

LOW = [Ring(0., -.010), Ring(0., .0035, rub=.5, dirt=.3), Ring(.003, .0062, rub=.9), Ring(.02, .0062)]
MAT = [Ring(0., -.010), Ring(0., .0060, rub=.3, dirt=.4), Ring(.004, .0085, rub=.5), Ring(.02, .0085)]


def _deck(skin):
    floor = plane((0., 0., 0.), X, Y)
    # Three plates a side, cut round the ring the pilot's chair turns on.
    for s in (-1., 1.):
        q = lambda *k: np.array([(x, s*y) for x, y in k])
        relief(floor, skin, q((5.08, .06), (5.86, .06), (5.86, .98), (5.08, .98)), LOW, "Dim")
        relief(floor, skin, q((5.875, .42), (6.90, .42), (6.90, .98), (6.44, 1.08), (5.875, 1.08)), LOW, "Dim")
        relief(floor, skin, q((6.915, .40), (7.60, .40), (7.60, 1.08), (6.915, 1.08)), LOW, "Dim")
        for x0, x1, y0, y1 in ((5.18, 5.76, .16, .88), (6.00, 6.36, .54, .98), (7.02, 7.30, .52, .98)):
            for x in np.arange(x0, x1, .058):
                bar(floor, skin, [(x, s*y0), (x, s*y1)], shaped(.0060, .002, .0092, .002), "Carbon", rub=.8, fine=.12)
        flush(floor, skin, [(x, s*y) for x, y in ((5.11, .09), (5.83, .09), (5.11, .95), (5.83, .95), (5.905, .45), (6.87, .45), (5.905, 1.05), (6.945, .43), (7.57, .43), (6.945, 1.05), (7.57, 1.05))], .0062, .0060)
    # The heels: rubber, ribbed across, with a bare edge.
    relief(floor, skin, rect(6.86, 7.19, -.300, .300, .020), MAT, "Seal")
    for x in np.arange(6.895, 7.165, .0215):
        bar(floor, skin, [(x, -.272), (x, .272)], shaped(.0055, .004, .0130, .0022), "Carbon", rub=.6, fine=.08)


def _kick(skin):
    """A worn plate, leaning forward behind the pedals: the toes stop here."""
    foot, head = np.array((7.600, 0., .012)), np.array((7.790, 0., .245))
    up = unit(head-foot)
    lean = plane((foot+head)/2., -Y, up)
    half = np.linalg.norm(head-foot)/2.
    relief(lean, skin, rect(-.390, .390, -half, half, .022), [Ring(0., -.016), Ring(0., .002, rub=.5, dirt=.4), Ring(.003, .005, rub=1.), Ring(.02, .005)], "Slate",
           [(rect(a-.150, a+.150, -half+.030, half-.030, .014), sunk(.005, .0015, .0015), "Gun") for a in (-.180, .180)])
    for a in (-.180, .180):
        for b in np.arange(-half+.055, half-.040, .030):
            bar(lean, skin, [(a-.128, b), (a+.128, b)], shaped(.0050, .000, .0062, .002), "Worn", rub=.9, fine=.1)
    flush(lean, skin, [(a, b) for a in (-.365, 0., .365) for b in (-half+.018, half-.018)], .005, .0050)


def _cheeks(skin):
    """From the end of the padded wall forward, up to the line of the lower dash."""
    for s in (-1., 1.):
        at = plane((7.55, s*1.085, .40), X*s, Z)            # (seen from the seat)
        q = lambda *k: np.array([((x-7.55)*s, z-.40) for x, z in k])
        relief(at, skin, q((7.335, .004), (8.045, .004), (7.905, .330), (7.770, .610), (7.480, .780), (7.335, .780)),
               [Ring(0., -.030), Ring(0., -.004, rub=.4, dirt=.3), Ring(.006, .002, rub=.9), Ring(.03, .002)], "Dim",
               [(q((7.400, .090), (7.760, .090), (7.760, .420), (7.640, .560), (7.400, .560)), sunk(.002, -.0060, .004), None)])
        relief(at, skin, q((7.412, .102), (7.748, .102), (7.748, .415), (7.634, .548), (7.412, .548)), [Ring(0., -.012), Ring(0., -.003), Ring(.006, .006), Ring(.018, .010), Ring(.05, .010)], "Slate")
        flush(at, skin, [((x-7.55)*s, z-.40) for x, z in ((7.365, .040), (7.365, .740), (7.965, .040), (7.850, .300), (7.725, .600), (7.500, .745))], .002, .0052)
        # Where wall and floor meet, a rail for the toes.
        prism(skin, np.array((7.665, s*1.066, .045)), X, Z, rect(-.320, .300, -.034, .034, .010), .012, "Graphite", .004)


def build():
    skin = Plating()
    _deck(skin)
    _kick(skin)
    _cheeks(skin)
    return skin


if __name__ == "__main__":
    print(f"{build().count():,} triangles")
