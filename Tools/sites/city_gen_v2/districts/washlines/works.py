"""Pneumatic post between workshops and shade fins between offices."""

from __future__ import annotations

from math import cos, pi, radians, sin, tau
from random import Random

from ...nightlane.metal import cubic
from .hardware import along

TUBE = 0.156


def _collar(m, x, side, slot, r=0.5 * TUBE, wide=0.05, bolts=0):
    q = along(m, x, side)
    q.lathe(((0.0, r), (0.004, r + 0.017), (wide - 0.004, r + 0.017), (wide, r)), slot, 12, caps=False)
    for i in range(bolts):
        a = tau * (i + 0.5) / bolts
        q.beam((cos(a) * (r + 0.01), sin(a) * (r + 0.01), -0.012), (cos(a) * (r + 0.01), sin(a) * (r + 0.01), wide + 0.012), 0.014, m.steel, n=5)


def duct(m, length):
    """A capsule tube with a lit sight glass, a purge line and slack cables."""
    half = 0.5 * length
    r = Random(f"duct {length}")
    inner = half - 0.72
    # One wall of the tube is cut away at the sight glass.
    glass = 0.34 * (inner - 0.45) * (-1.0 if length % 4 else 1.0)
    for a, b in ((-half, glass - 0.3), (glass + 0.3, half)):
        q = along(m, a)
        q.lathe(((0.0, 0.5 * TUBE - 0.008), (0.008, 0.5 * TUBE), (b - a - 0.008, 0.5 * TUBE), (b - a, 0.5 * TUBE - 0.008)), m.weathered, 12)
    q = along(m, glass - 0.31)
    q.lathe(((0.0, 0.052), (0.62, 0.052)), m.arc, 10, caps=False)
    for i in range(4):
        t = pi * (i + 0.5) / 2
        y, z = 0.07 * cos(t), 0.07 * sin(t)
        m.beam((glass - 0.32, y, z), (glass + 0.32, y, z), 0.018, m.slate)
    for x in (-0.1, 0.1):
        _collar(m, glass + x - 0.012, 1.0, m.slate, 0.052, 0.024)
    for s in (-1.0, 1.0):
        _collar(m, glass + s * 0.29, s, m.orange, wide=0.075, bolts=6)
        _collar(m, s * half, -s, m.slate, wide=0.04)
    # Pipe joints at uneven lengths, as the tube was patched over the years.
    x = -inner + 0.14
    joints = []
    while x < inner - 0.1:
        if abs(x - glass) > 0.55:
            joints.append(x)
        x += r.uniform(0.95, 1.5)
    for i, x in enumerate(joints):
        _collar(m, x, 1.0, m.steel if i % 3 else m.orange, wide=0.06 if i % 3 else 0.11, bolts=0 if i % 2 else 6)
    # The purge line tees out of the tube, runs beside it and returns.
    y, z = 0.2, 0.09
    a, b = -inner + 0.1, inner - 0.1
    path = cubic((a - 0.2, 0.02, 0.02), (a - 0.06, 0.13, 0.05), (a - 0.05, y, z), (a + 0.12, y, z), 5)
    path += cubic((b - 0.12, y, z), (b + 0.05, y, z), (b + 0.06, 0.13, 0.05), (b + 0.2, 0.02, 0.02), 5)
    m.cable(path, 0.056, m.oxide, 8)
    # Saddles carry the purge line and the cable bundle together.
    knots = [a + 0.2 + (b - a - 0.4) * t for t in _uneven(r, max(3, round((b - a) / 1.15)))]
    for x in knots:
        if abs(x - glass) < 0.4:
            continue
        m.beam((x, -0.1, 0.09), (x, y + 0.045, 0.125), 0.035, m.slate, 0.014)
        m.beam((x, y, 0.045), (x, y, 0.13), 0.035, m.slate, 0.072)
        m.beam((x, -0.09, 0.09), (x, -0.115, -0.09), 0.035, m.slate, 0.012)
        m.beam((x, -0.12, -0.09), (x, 0.02, -0.125), 0.035, m.slate, 0.012)
    # Different gauges with their own sag. Two change place between saddles.
    for k, (gauge, y0, z0, sag, coat) in enumerate(((0.032, -0.135, -0.05, 0.05, m.tire), (0.02, -0.125, -0.1, 0.15, m.oxide),
                                                    (0.024, -0.07, -0.13, 0.23, m.tire), (0.013, -0.02, -0.135, 0.3, m.orange))):
        pts = []
        for i, (u, v) in enumerate(zip(knots, knots[1:])):
            d = sag * r.uniform(0.3, 1.25) * min(1.1, ((v - u) / 1.15) ** 2)
            swing = r.uniform(-0.05, 0.05)
            for j in range(5):
                t = j / 5
                f = 4.0 * t * (1.0 - t)
                pts.append((u + (v - u) * t, y0 + swing * f, z0 - d * f))
        tail = 0.16 + 0.05 * k
        pts = [(knots[0] - tail, 0.3 * y0, 0.35 * z0), *pts, (knots[-1], y0, z0), (knots[-1] + tail, 0.3 * y0, 0.35 * z0)]
        m.cable(pts, gauge, coat, 5)
    # Pressure relief: a stub, a small dome and its hand wheel.
    x = min(joints, key=lambda v: abs(v + glass)) + 0.32 if joints else 0.5
    q = m.moved(x, 0.0, 0.0)
    q.lathe(((0.05, 0.034), (0.13, 0.034), (0.135, 0.058), (0.16, 0.058), (0.2, 0.04), (0.215, 0.018)), m.steel, 10)
    q.ring(0.0, 0.0, 0.245, 0.062, 0.062, 0.013, 0.013, m.orange, 12)
    q.beam((-0.055, 0.0, 0.245), (0.055, 0.0, 0.245), 0.012, m.orange)
    q.beam((0.0, 0.0, 0.2), (0.0, 0.0, 0.25), 0.014, m.steel, n=5)
    m.solid(0.0, 0.0, 0.0, length, 0.2, 0.2)
    m.solid(0.0, 0.04, -0.05, 2.0 * inner, 0.42, 0.4)


def _uneven(r, n):
    marks = [0.0]
    for _ in range(n):
        marks.append(marks[-1] + r.uniform(0.6, 1.6))
    return [v / marks[-1] for v in marks]


def _fin(m, x, z, tilt, reach, chord, coat):
    """A blade with a rolled nose and a thin tail, let into both edge tubes."""
    a = radians(tilt)
    shape = ((-0.5, 0.004), (-0.5, -0.016), (-0.2, -0.019), (0.5, -0.003), (0.5, 0.003), (-0.2, 0.016))
    ring = [(x + u * chord * cos(a) - w * sin(a), z + u * chord * sin(a) + w * cos(a)) for u, w in shape]
    m.loft([[(px, y, pz) for px, pz in ring] for y in (reach, -reach)], coat)


def brise(m, length):
    """A leaf-shaped screen of fins. Their pitch turns like a slow wave."""
    half = 0.5 * length
    clear = half - 0.8
    # Oval spine with a flat lit channel below.
    q = along(m, -half)
    ring = [(0.062 * cos(tau * i / 12), 0.072 * sin(tau * i / 12)) for i in range(12)]
    q.loft([[(x, y, z) for x, y in ring] for z in (0.0, length)], m.hull)
    for s in (-1.0, 1.0):
        q = along(m, s * half, -s)
        q.lathe(((0.0, 0.066), (0.005, 0.084), (0.05, 0.084), (0.056, 0.066)), m.brass, 12, caps=False)
        q = along(m, s * (clear + 0.04), -s)
        q.lathe(((0.0, 0.066), (0.005, 0.088), (0.11, 0.088), (0.116, 0.066)), m.slate, 12, caps=False)
    m.box(0.0, 0.0, -0.07, 2.0 * clear - 0.24, 0.056, 0.022, m.slate, cut=0.01)
    m.box(0.0, 0.0, -0.083, 2.0 * clear - 0.3, 0.032, 0.012, m.white, cut=0.004)

    def edge(s):
        """Half width and height of the edge tube, closing on the spine."""
        k = max(0.0, 1.0 - abs(s) ** 3.4)
        return 0.05 + 0.96 * k**0.62, 0.02 + 0.19 * k**0.8

    steps = 6 + length
    marks = [sin(0.5 * pi * (2.0 * i / steps - 1.0)) for i in range(steps + 1)]
    for side in (-1.0, 1.0):
        m.cable([(s * clear, side * edge(s)[0], edge(s)[1]) for s in marks], 0.042, m.brass, 8)
    n = round((2.0 * clear - 0.4) / 0.29) + 1
    for i in range(n):
        x = -clear + 0.2 + i * (2.0 * clear - 0.4) / (n - 1)
        s = x / clear
        y, z = edge(s)
        tilt = 34.0 + 22.0 * sin(2.5 * s + 0.5 * (length % 4))
        _fin(m, x, z, tilt, y, 0.27, m.slate if i % 5 == 2 else m.hull)
    # Forked struts carry the tubes off the spine.
    count = max(2, length // 3)
    for i in range(count):
        s = -0.72 + 1.44 * i / (count - 1)
        y, z = edge(s)
        for side in (-1.0, 1.0):
            m.beam((s * clear, 0.0, 0.03), (s * clear, side * y, z - 0.012), 0.032, m.slate, 0.018)
        m.box(s * clear, 0.0, 0.03, 0.09, 0.15, 0.11, m.slate, cut=0.03)
    m.solid(0.0, 0.0, 0.0, length, 0.14, 0.15)
    m.solid(0.0, 0.0, 0.18, 2.0 * clear - 0.4, 1.7, 0.16)
