"""Tapered rails, folded sections and the common bearing datum."""

from __future__ import annotations

from math import cos, pi, sin, tau

from .layout import HEAD


def count(p, lite, normal, hero):
    return lite if p.detail == "lite" else hero if p.detail == "hero" else normal


def swing(p, i):
    return sin((p.seed % 1009) * 0.347 + i * 2.172)


def crown(p, i):
    return 0.15 * swing(p, i), -0.158, HEAD


def loop(x, y, z, a, b, n, r=1.0):
    def rounded(t):
        return t * abs(t) ** (r - 1.0) if abs(t) > 1e-8 else 0.0

    return [
        (x + a * rounded(cos(t)), y + b * rounded(sin(t)), z)
        for t in (tau * i / n for i in range(n))
    ]


def keel(m, rows, slot, n, power=0.76, solid=False):
    """Ascending profiles of rounded superellipses, Z, X radius, Y radius, Y centre."""
    m.loft([loop(0.0, y, z, w, d, n, power) for z, w, d, y in rows], slot, solid)


def ribbon(m, profiles, slot, solid=False):
    """Closed strip with variable depth and width swept along the public edge."""
    m.loft(
        [[(x, y0, lo), (x, y1, lo), (x, y1, hi), (x, y0, hi)] for x, y0, y1, lo, hi in profiles],
        slot,
        solid,
    )


def points(start, stop, n):
    return [start + (stop - start) * i / n for i in range(n + 1)]


def body(m, p):
    return m.hull if p.family != "prism" else m.slate


def anodized(m, p):
    return m.bronze if p.family == "sail" else m.blue if p.family == "reed" else m.steel


def signal(m, p):
    return m.warm if p.family == "sail" else m.jade if p.family == "reed" else m.arc


def camber(p, x):
    """A slow sweep of changing incidence across the whole edge."""
    u = (p.seed % 379) * 0.53
    return sin(x * 0.442 + u) * 0.126 + cos(x * 0.235 - u) * 0.176


def datum(p, x, t):
    """Resting envelope of the curved ribs. t measures from aft rail to public tip."""
    angle = (p.seed % 379) * 0.53
    d = 0.25 * sin(x * 0.315 + angle) * (0.5 - t)
    lift = 0.24 if p.family != "sail" else 0.31
    return 3.47 + camber(p, x) + 0.22 * t + d + lift * sin(pi * t)


def lateral(p, t):
    return -0.554 + (p.front + 0.375) * t


def level(p, x, t):
    return (x, lateral(p, t), datum(p, x, t))
