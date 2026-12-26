"""Wall plate, swivel booms and the slack lines strung between them.

Everything is authored in metres with the line along X. A foot faces +X.
"""

from __future__ import annotations

from math import cos, cosh, pi, sin

from ...nightlane.metal import cubic
from .frame import BOOMS, PIVOT


class Slack:
    """A real catenary between two points, blown sideways by its own weight."""

    def __init__(self, a, b, sag, drift=0.0):
        self.a, self.b, self.sag, self.drift = a, b, sag, drift
        ratio = max(sag / (0.5 * abs(b[0] - a[0])), 1.0e-4)
        k = 2.0 * ratio
        for _ in range(30):
            k *= ratio / ((cosh(k) - 1.0) / k)
        self.k = k

    def shape(self, x):
        t = (x - self.a[0]) / (self.b[0] - self.a[0])
        s = 2.0 * t - 1.0
        return t, (cosh(self.k) - cosh(self.k * s)) / (cosh(self.k) - 1.0)

    def at(self, x):
        t, d = self.shape(x)
        y, z = (self.a[i] + t * (self.b[i] - self.a[i]) for i in (1, 2))
        return x, y + self.drift * d, z - self.sag * d

    def points(self, n):
        x0, x1 = self.a[0], self.b[0]
        return [self.at(x0 + (x1 - x0) * i / n) for i in range(n + 1)]

    def draw(self, m, diameter, slot, step=0.75, n=5):
        count = max(4, round(abs(self.b[0] - self.a[0]) / step))
        m.cable(self.points(count), diameter, slot, n, caps=False)


def along(m, x, side=1.0, y=0.0, z=0.0):
    """Local +Z points along the line, away from the wall on that side."""
    return m.along((x, y, z), (x + side, y, z))


def lead(m, half, inset, slot, diameter=0.02):
    """The straight tail on each side that vanishes inside the boom."""
    for s in (-1.0, 1.0):
        m.beam((s * half, 0.0, 0.0), (s * (half - inset), 0.0, 0.0), diameter, slot, n=6)


def foot(m):
    """Cast wall plate with two cheeks around the swivel and a status lamp."""
    q = m.along((0.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    q.taper(0.0, 0.0, 0.0, 0.226, 0.184, 0.036, [(-0.012, 0.0), (0.008, 0.0)], m.tire, n=1)
    q.taper(0.0, 0.0, 0.0, 0.208, 0.166, 0.032, [(0.008, 0.0), (0.026, 0.0), (0.034, 0.008)], m.slate, n=2)
    q.taper(0.0, 0.0, 0.0, 0.096, 0.118, 0.02, [(0.032, 0.0), (0.058, 0.008), (0.075, 0.018)], m.slate, n=1)
    for i in (-1.0, 1.0):
        for j in (-1.0, 1.0):
            q.drum(i * 0.081, j * 0.06, 0.04, 0.012, 0.012, 0.014, m.steel, 6)
        # A cheek on either side of the knuckle, waisted behind the pin.
        z = i * 0.047
        outline = [
            (0.05, -0.043), (0.15, -0.03), (0.225, -0.047), (0.262, -0.045), (0.283, -0.022),
            (0.283, 0.022), (0.262, 0.045), (0.225, 0.047), (0.15, 0.03), (0.05, 0.043),
        ]
        m.loft([[(x, y, z + h) for x, y in outline] for h in (-0.007, 0.007)], m.steel)
        m.drum(PIVOT, 0.0, i * 0.06, 0.024, 0.024, 0.012, m.slate, 6)
    m.drum(PIVOT, 0.0, 0.0, 0.014, 0.014, 0.12, m.steel, 8)
    q.box(0.0, 0.07, 0.036, 0.05, 0.012, 0.01, m.amber, cut=0.003)
    m.solid(0.14, 0.0, 0.0, 0.28, 0.16, 0.13)


def port(m):
    """Bolted wall flange and the socket of a ball coupling for the tubes."""
    q = m.along((0.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    q.lathe(((-0.012, 0.112), (0.008, 0.112)), m.tire, 14)
    q.lathe(((0.008, 0.106), (0.03, 0.106), (0.036, 0.1), (0.04, 0.074), (0.13, 0.062), (0.155, 0.066),
             (0.175, 0.086), (0.196, 0.092), (0.2, 0.08)), m.slate, 14)
    for i in range(6):
        t = pi * (i + 0.5) / 3.0
        q.drum(0.089 * cos(t), 0.089 * sin(t), 0.04, 0.011, 0.011, 0.014, m.steel, 6)
    q.box(0.0, 0.066, 0.1, 0.034, 0.012, 0.05, m.amber, cut=0.003)
    ball = [(-0.084 * cos(pi * u), 0.084 * sin(pi * u)) for u in (0.14, 0.27, 0.4, 0.5, 0.6, 0.73, 0.86)]
    m.along((PIVOT, 0.0, 0.0), (PIVOT + 1.0, 0.0, 0.0)).lathe(ball, m.steel, 14)
    m.solid(0.15, 0.0, 0.0, 0.3, 0.18, 0.18)


def socket(m, name):
    """Outer half of a telescopic tube joint with a ribbed weather boot."""
    tip = BOOMS[name]
    q = m.along((0.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    row = [(0.05, 0.05), (0.075, 0.07)]
    for i in range(5):
        z = 0.085 + 0.036 * i
        row += [(z, 0.072), (z + 0.018, 0.093)]
    row.append((0.27, 0.072))
    q.lathe(row, m.tire, 12, caps=False)
    q.lathe(((0.262, 0.074), (0.268, 0.094), (0.3, 0.094), (0.306, 0.088), (tip - 0.07, 0.088), (tip - 0.064, 0.1),
             (tip - 0.012, 0.1), (tip, 0.092), (tip, 0.074)), m.slate, 14, caps=False)
    for i in range(4):
        t = pi * (i + 0.5) / 2.0
        q.box(0.098 * cos(t), 0.098 * sin(t), tip - 0.04, 0.02, 0.02, 0.03, m.steel, cut=0.004)
    if tip > 1.0:
        q.lathe(((0.62, 0.088), (0.624, 0.097), (0.676, 0.097), (0.68, 0.088)), m.steel, 14, caps=False)
    m.solid(tip * 0.5, 0.0, 0.0, tip, 0.17, 0.17)


def boom(m, name):
    """Telescopic tensioner. The first joint turns, the tip only guides."""
    tip = BOOMS[name]
    q = m.along((0.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    m.drum(0.0, 0.0, 0.0, 0.04, 0.04, 0.074, m.steel, 10)
    body = tip - 0.27
    q.lathe(
        (
            (0.026, 0.028), (0.06, 0.03), (0.075, 0.047), (0.11, 0.05),
            (body - 0.03, 0.05), (body, 0.042),
        ),
        m.slate, 10,
    )
    for z in (0.12, body - 0.055):
        q.lathe(((z, 0.05), (z + 0.003, 0.056), (z + 0.022, 0.056), (z + 0.025, 0.05)), m.steel, 10, caps=False)
    q.lathe(((body - 0.004, 0.034), (tip - 0.09, 0.034), (tip - 0.084, 0.04), (tip - 0.055, 0.04),
             (tip - 0.05, 0.03), (tip, 0.017)), m.steel, 8)
    q.lathe(((tip - 0.045, 0.034), (tip - 0.012, 0.027), (tip + 0.002, 0.02)), m.tire, 8)
    # Oil line on the outside of the casing, back to the swivel.
    m.cable(
        cubic((0.05, 0.0, -0.036), (0.1, 0.02, -0.085), (body - 0.12, 0.03, -0.085), (body - 0.03, 0.01, -0.045), 6),
        0.012, m.tire, 4,
    )
    if tip > 1.0:
        # The long one carries a flat rib below the casing.
        rib = [(0.16, -0.045), (0.3, -0.083), (body - 0.2, -0.083), (body - 0.09, -0.045)]
        m.loft([[(x, y, z) for x, z in rib] for y in (0.006, -0.006)], m.slate)
    m.solid(tip * 0.5, 0.0, 0.0, tip, 0.1, 0.1)


def wave(x, phase, length):
    return sin(2.0 * pi * x / length + phase)
