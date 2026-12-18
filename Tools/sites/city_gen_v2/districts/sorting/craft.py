"""Shared castings. Local X and Y lie on a wall or roof, Z points outside."""

from __future__ import annotations
from dataclasses import dataclass
from math import cos, sin, tau, hypot, degrees, atan2
from ...nightlane.metal import COOL, BULB, MINT


@dataclass(frozen=True)
class Finish:
    wall: int
    casing: int
    rib: int
    trim: int
    stripe: int
    light: int
    glow: tuple
    variant: str


def paints(m, variant):
    if variant == "vault":
        return Finish(m.cobalt, m.bronze, m.hull, m.brass, m.blue, m.jade, MINT, variant)
    if variant == "gantry":
        return Finish(m.graphite, m.slate, m.orange, m.steel, m.red, m.warm, BULB, variant)
    return Finish(m.hull, m.cobalt, m.slate, m.bronze, m.blue, m.arc, COOL, variant)


def span(q, a, b, width, z0, z1, slot, cut=0.0):
    dx, dy = b[0] - a[0], b[1] - a[1]
    f = q.moved((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, yaw=degrees(atan2(dy, dx)))
    f.box(0.0, 0.0, (z0 + z1) * 0.5, hypot(dx, dy), width, z1 - z0, slot, cut=cut)


def face(q, points, back, front, slot):
    area = sum(x * v - u * y for (x, y), (u, v) in zip(points, points[1:] + points[:1]))
    if area < 0.0:
        points = points[::-1]
    q.loft([[(x, y, z) for x, y in points] for z in (back, front)], slot)


def plate(q, x, y, w, h, cut, a, b, slot, bevel=0.028, n=1):
    bevel = min(bevel, 0.58 * (b - a), 0.44 * cut)
    q.taper(x, y, 0.0, w, h, cut, [(a, 0.0), (b - bevel, 0.0), (b, bevel)], slot, n=n)


def radial(radius, angle, z):
    return radius * cos(angle), radius * sin(angle), z


def sector(q, r, z, start, stop, d, h, slot, steps=12):
    """Partial annular flange. Leave deliberate breaks for supports."""
    rings = []
    for i in range(steps + 1):
        a = start + (stop - start) * i / steps
        rings.append(
            [
                radial(k, a, v)
                for k, v in ((r - d, z + h * 0.5), (r, z + h * 0.5), (r, z - h * 0.5), (r - d, z - h * 0.5))
            ]
        )
    q.loft(rings, slot)


def fan(q, r, p, *, thin=False, phase=0.0):
    """Swept compressor blades sit behind a segmented thrust ring."""
    n = 18 if thin else 28
    scale = 0.45 if thin else 1.0
    q.drum(0.0, 0.0, -0.035, r * 0.949, r * 0.949, 0.116, q.tire, n)
    for radius, w, z, h, slot in (
        (1.0, 0.157, 0.038, 0.163, q.graphite),
        (0.937, 0.046, 0.093, 0.061, p.trim),
        (0.805, 0.042, 0.079, 0.082, q.steel),
    ):
        q.ring(0.0, 0.0, z * scale, r * radius, r * radius, w * r, h * scale, slot, n)
    count = 9 if thin else 13
    for i in range(count):
        a = phase + i * tau / count
        rings = []
        for j in range(4):
            v = j / 3.0
            d = 0.163 + 0.62 * v
            b = a + 0.458 * v * v
            w = (0.137 - 0.032 * v) * 13.0 / count
            rings.append(
                [
                    radial(d * r, b + u, z * scale)
                    for u, z in ((-w, 0.028), (w, 0.074), (w, 0.102), (-w, 0.056))
                ]
            )
        q.loft(rings, q.slate if i % 4 else p.casing)
    q.lathe([(0.0, r * 0.261), (0.094 * scale, r * 0.242), (0.131 * scale, r * 0.177)], p.rib, 12)
    q.drum(0.0, 0.0, 0.129 * scale, r * 0.131, r * 0.131, 0.057 * scale, q.graphite, 12)
    q.drum(0.0, 0.0, 0.158 * scale, r * 0.06, r * 0.06, 0.034 * scale, p.light, 9)
    if thin:
        return
    for i in range(6):
        a = i * tau / 6.0 + phase
        sector(q, r * 0.944, 0.132, a + 0.084, a + 0.867, r * 0.039, 0.041, p.light, 5)
        f = q.moved(yaw=degrees(a))
        f.box(0.91 * r, 0.0, 0.139, 0.282 * r, 0.116 * r, 0.124, q.graphite, cut=0.039)
        f.drum(0.919 * r, 0.0, 0.203, 0.035 * r, 0.035 * r, 0.053, p.trim, 6)


def vent(q, width, height, p, *, n=7):
    """A louvred pressure vent. Each inclined blade returns into both cheeks."""
    plate(q, 0.0, 0.0, width, height, 0.114, -0.051, 0.047, q.tire)
    for side in (-1.0, 1.0):
        q.box((width * 0.5 - 0.059) * side, 0.0, 0.051, 0.103, height, 0.162, p.trim, cut=0.027)
    pitch = (height - 0.157) / n
    for j in range(n):
        y = (j - 0.5 * (n - 1)) * pitch
        f = q.moved(0.0, y, 0.091).pitched(24.0)
        f.box(0.0, 0.0, 0.0, width - 0.129, pitch * 0.56, 0.092, q.slate)
        if j % 3 == 0:
            f.box(0.0, -pitch * 0.16, 0.052, width - 0.15, 0.031, 0.042, p.trim)


def flood(q, p, *, real=False, source="lamp", level=8409):
    """A sealed three-cell yard light on a cast bracket."""
    plate(q, 0.0, 0.0, 1.487, 0.559, 0.129, -0.058, 0.121, q.graphite)
    q.box(0.0, 0.084, 0.134, 1.389, 0.123, 0.159, p.trim, cut=0.039)
    for i in (-1.0, 0.0, 1.0):
        f = q.moved(i * 0.419, -0.068, 0.14).pitched(26.0)
        f.box(0.0, 0.0, 0.0, 0.399, 0.267, 0.148, q.tire, cut=0.037)
        f.box(0.0, 0.0, 0.074, 0.326, 0.207, 0.057, p.light, cut=0.024)
    if real:
        q.fixture(source, (0.0, -0.094, 0.292), (0.0, -0.778, 0.628), (0.947, 0.198), level, 12.7, p.glow)
