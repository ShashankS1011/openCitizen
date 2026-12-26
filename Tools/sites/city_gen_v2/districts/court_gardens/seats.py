"""The two low extensions overlap the lower casting of the basin or bed.

Z remains a cushion surface height. The metre coordinates of a pad do
not move with the district finish, the timber slat gaps or the armrests.
"""

from __future__ import annotations

from . import SEATS


def _arm(p, cap, ink):
    # Outboard hinges, inboard loop grip and a white lock pin.
    p.box(0.0, 0.022, 0.446, 0.168, 0.67, 0.19, ink, cut=0.057, segments=2)
    p.box(0.0, 0.013, 0.531, 0.112, 0.541, 0.059, cap, cut=0.036)
    p.cable(
        [
            (0.0, -0.203, 0.524),
            (0.0, -0.198, 0.598),
            (0.0, -0.156, 0.642),
            (0.0, -0.103, 0.653),
            (0.0, 0.159, 0.653),
            (0.0, 0.211, 0.612),
            (0.0, 0.221, 0.531),
        ],
        0.053,
        cap,
        8,
    )
    p.beam((0.0, -0.111, 0.653), (0.0, 0.124, 0.653), 0.067, p.tire, n=9)
    p.solid(0.0, 0.014, 0.517, 0.139, 0.584, 0.292, cut=0.043)
    p.box(0.0, -0.312, 0.444, 0.047, 0.019, 0.064, p.warm, cut=0.007)
    # Handrail trunnions, set into both sides of the casting.
    for side in (-1.0, 1.0):
        q = p.moved(side * 0.079, -0.131, 0.453, side * 90.0).elevation()
        q.drum(0.0, 0.0, 0.002, 0.046, 0.046, 0.021, cap, 10)
        q.drum(0.0, 0.0, 0.013, 0.024, 0.024, 0.012, p.tire, 6)


def pairs(m, style):
    warm = style in ("wake", "dew")
    civic = style in ("wake", "delta")
    paint = (m.enamel if warm else m.stone) if civic else (m.sand if warm else m.slate)
    metal = m.bronze if warm else m.steel
    dark = m.slip if civic else m.graphite
    for side in (-1, 1):
        x = 0.5 * (SEATS[2][0] + SEATS[3][0])
        p = m.moved(side * x, SEATS[2][1], side=side)
        # The heel of each casting runs under the tank. No walkable slot
        # can form between a bench and the housing behind it.
        p.taper(
            0.0,
            0.675,
            0.0,
            2.67,
            2.0,
            0.277,
            [(-0.016, 0.109), (0.094, 0.088), (0.143, 0.06), (0.322, 0.054)],
            dark,
            n=2,
        )
        p.taper(
            0.0,
            0.675,
            0.0,
            2.682,
            2.036,
            0.29,
            [(0.166, 0.06), (0.19, 0.03), (0.312, 0.0), (0.35, 0.014), (0.37, 0.032)],
            paint,
            n=2,
        )
        p.taper(
            0.0,
            0.675,
            0.0,
            2.665,
            2.027,
            0.253,
            [(-0.016, 0.092), (0.109, 0.078), (0.337, 0.0), (0.364, 0.006)],
            -1,
            True,
            1,
        )
        p.box(0.0, -0.305, 0.248, 2.082, 0.098, 0.073, dark, cut=0.046)
        p.box(0.176, -0.353, 0.252, 1.436, 0.014, 0.019, metal)
        p.box(-0.769, -0.354, 0.252, 0.329, 0.015, 0.013, p.amber if warm else p.cyan)
        p.box(0.0, 0.027, 0.39, 2.421, 0.687, 0.072, p.tire, True, cut=0.116)
        for sign in (-1, 1):
            a = p.moved(0.57 * sign)
            # The three centre seat rays all land on timber, one per slat.
            for j in range(-2, 3):
                b = a.moved(0.207 * j)
                b.taper(
                    0.0,
                    0.0,
                    0.0,
                    0.199,
                    0.597,
                    0.037,
                    [(0.419, 0.0), (0.474, 0.0), (0.49, 0.009)],
                    p.wood if warm else p.timber,
                    n=1,
                )
            a.solid(0.0, 0.0, 0.447, 1.025, 0.576, 0.086, cut=0.042)
            _arm(p.moved(1.18 * sign), metal, dark)
        # A recessed pocket below the slats carries a replaceable wear strip.
        for j in range(5):
            p.box((j - 2) * 0.347, -0.312, 0.388, 0.282, 0.023, 0.028, metal, cut=0.009)
        if not civic:
            p.box(0.0, -0.262, 0.119, 1.44, 0.103, 0.085, dark, cut=0.035)
            for j in range(-6, 7):
                p.box(j * 0.106, -0.316, 0.122, 0.056, 0.021, 0.056, metal)
