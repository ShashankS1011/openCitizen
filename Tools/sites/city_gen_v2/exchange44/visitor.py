"""Padded alcove and a plant press left by the water bench.

The radial frame looks into the court along +Y. All dimensions are
physical, including the seat height of 484 mm above the paving.
"""

from __future__ import annotations

from math import cos, sin

from .forms import BERRY, HONEY, JADE, TILE, WHITE, deck, oval, radial, tube


def herbarium(p):
    """A pocket press opened flat, with the actual dried sprig still in it."""
    for side in (-1, 1):
        q = p.moved(side=side)
        q.box(0.083, 0.0, 0.006, 0.161, 0.195, 0.017, p.timber, False, 0.015)
        q.box(0.083, 0.0, 0.014, 0.144, 0.183, 0.013, WHITE, False, 0.011)
        for s in (-1.0, 1.0):
            q.box(0.154, s * 0.082, 0.018, 0.024, 0.038, 0.011, p.brass, False, 0.006)
    p.beam((0.0, -0.101, 0.011), (0.0, 0.101, 0.011), 0.03, BERRY, n=8)
    q = p.moved(-0.083, -0.072, 0.021, yaw=4.0)
    stem = [(0.013 * sin(i * 0.736), i * 0.024, 0.0016 * i) for i in range(7)]
    tube(q, stem, 0.0049, p.timber, 6)
    for i in range(1, 6):
        for s in (-1.0, 1.0):
            g = q.moved(*stem[i], side=s)
            length = 0.034 + 0.017 * cos(i * 0.659 - 1.926)
            tip = (length, 0.022, 0.011)
            edge = ((-0.003, 0.0, 0.0), (0.52 * length, 0.0, 0.003), tip, (0.48 * length, 0.021, 0.004))
            for j in range(4):
                g.face((edge[j - 1], edge[j], (0.49 * length, 0.011, 0.014)), JADE)
                g.face((edge[j], edge[j - 1], (0.49 * length, 0.011, 0.002)), p.leaf)
    # A lens and a thin edge of the sliding insert at its right.
    q = p.moved(0.083, 0.017, 0.023)
    q.drum(0.0, 0.0, 0.003, 0.041, 0.041, 0.014, TILE, 13)
    q.ring(0.0, 0.0, 0.011, 0.043, 0.043, 0.009, 0.013, p.brass, 13)
    q.drum(0.0, 0.0, 0.011, 0.021, 0.021, 0.009, p.blue, 9)
    q.box(0.0, -0.066, 0.004, 0.018, 0.067, 0.014, p.steel, False, 0.005)


def upholstery(p, r):
    # Six places in four bays. The outside ones clear the cup lights,
    # the inside ones flank the brass dividers of the irrigation trunk.
    for i, angle in enumerate((57.15, 72.03, 85.05, 99.95, 112.98, 127.95)):
        q = radial(p, 0.0, 0.0, angle, r - 0.212)

        def ring(y, z, w, d):
            return oval(0.0, y, z, w * 0.5, d * 0.5, 20, power=0.46)

        q.loft(
            [
                ring(0.0, z, w, d)
                for z, w, d in (
                    (0.469, 0.489, 0.272),
                    (0.478, 0.533, 0.316),
                    (0.507, 0.528, 0.314),
                    (0.524, 0.476, 0.280),
                )
            ],
            JADE,
        )
        # Back cushions fit into the timber shell. The lower lumbar roll
        # stands proud, while the top edge tucks back into its mounting.
        profile = [
            (0.558, -0.137, 0.339, 0.117),
            (0.612, -0.128, 0.482, 0.149),
            (0.741, -0.134, 0.511, 0.156),
            (0.974, -0.167, 0.484, 0.107),
            (1.046, -0.176, 0.421, 0.103),
            (1.079, -0.175, 0.329, 0.079),
        ]
        q.loft([ring(y, z, w, d) for z, y, w, d in profile], JADE)
        # A narrow welt and a pair of recessed fasteners.
        for side in (-1.0, 1.0):
            tube(
                q,
                [
                    (side * 0.177, -0.072, 0.594),
                    (side * 0.211, -0.088, 0.726),
                    (side * 0.199, -0.136, 0.981),
                    (side * 0.14, -0.138, 1.06),
                ],
                0.009,
                p.timber,
                5,
            )
            q.beam((side * 0.101, -0.102, 0.81), (side * 0.101, -0.064, 0.81), 0.026, p.brass, n=8)
        if i == 3:
            herbarium(q.moved(y=0.023, z=0.521, yaw=-4.5))
    for t in (64.5, 92.5, 120.5):
        q = radial(p, 0.0, 0.0, t, r + 0.038)
        deck(q, 0.0, 0.188, 0.876, 0.139, 0.361, 0.053, p.timber, 0.044, 0.016, 2)
        q.box(0.0, 0.352, 0.81, 0.054, 0.096, 0.059, p.slate, False, 0.019)
        q.box(0.0, 0.387, 0.81, 0.043, 0.067, 0.024, HONEY, False, 0.011)
