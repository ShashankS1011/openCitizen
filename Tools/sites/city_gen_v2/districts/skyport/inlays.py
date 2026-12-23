"""Flush tread inlays over the original two apron decks.

Only the edge trim is raised, by less than a centimetre. The host carries
the feet. Each bank of plates stops short of the sloped bearing tongues.
"""

from __future__ import annotations
from math import cos, sin, tau

from ...waterfront_mesh import rect


def _panel(m, x, y, z, w, d, k, cut=0.0):
    m.face(rect(x, y, z, w, d, cut, 2), k)


def plates(m, start, end, n, z, gate=False):
    length = (end - start) / n
    for j in range(n):
        center = start + (j + 0.5) * length
        _panel(m, center, 0.0, z + 0.003, length - 0.022, 4.198, m.graphite, 0.117)
        for side in (-1.0, 1.0):
            # The carriers are dark, the right of way is a much lighter
            # composite. Slotted drains sit out of the walking line.
            _panel(
                m,
                center,
                side * 0.886,
                z + 0.0048,
                length - 0.063,
                1.703,
                m.slate if gate else m.armour,
                0.083,
            )
            _panel(m, center, side * 1.819, z + 0.005, length - 0.093, 0.089, m.steel)
            _panel(m, center, side * 2.038, z + 0.0045, length - 0.14, 0.036, m.brass)
            _panel(m, center, side * 1.933, z + 0.005, length - 0.18, 0.071, m.tire)
            for i in range(8):
                x = center + (0.5 - (i + 0.5) / 8) * (length - 0.214)
                _panel(m, x, side * 1.935, z + 0.006, 0.054, 0.074, m.slate)
            for i in (-1.0, 1.0):
                _panel(
                    m,
                    center + i * (length / 2 - 0.229),
                    side * 1.816,
                    z + 0.0068,
                    0.218,
                    0.053,
                    m.arc if gate else m.warm,
                )
    if gate:
        for x in (start + 0.277, end - 0.277):
            for y in (-0.726, 0.0, 0.726):
                for i in range(5):
                    _panel(m, x, y + 0.107 * (i - 2), z + 0.0068, 0.233, 0.053, m.steel, 0.024)


def compass(m, slot):
    # Paired fillets continue the overhead colour into the walk itself.
    for rad, thick, h, k in (
        (1.547, 0.191, 0.007, m.graphite),
        (1.516, 0.013, 0.0083, m.brass),
        (1.411, 0.047, 0.0084, slot),
        (1.271, 0.026, 0.0067, m.steel),
    ):
        for j in range(56):
            if j % 14 in (0, 13):
                continue
            a = j * tau / 56
            b = (j + 0.968) * tau / 56
            m.face(
                [
                    (r * cos(v), r * sin(v), 0.08 + h)
                    for v, r in ((a, rad - thick), (a, rad), (b, rad), (b, rad - thick))
                ],
                k,
            )
    for side in (-1.0, 1.0):
        for j in range(3):
            _panel(m, side * (1.197 + 0.138 * j), 0.0, 0.087, 0.07, 0.31, m.brass if j == 1 else m.graphite)
