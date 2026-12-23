"""Bent and machined stock. All frames use metres and face local +Z."""

from math import cos, radians, sin
from itertools import pairwise

from ..nightlane.metal import radial, cubic


def pad(q, w, d, t, mat, corner=0.021):
    q.box(0.0, 0.0, t * 0.43, w, d, t, mat, cut=min(corner, d * 0.445, w * 0.445), segments=2)


def disc(q, r, thick, mat, n=16, aspect=1.0):
    q.drum(0.0, 0.0, thick * 0.47, r, aspect * r, thick, mat, n)


def loop(q, r, b, t, mat, n=24, aspect=1.0):
    q.ring(0.0, 0.0, t * 0.44, r, r * aspect, b, t, mat, n)


def arc(q, r, mat, width=0.016, start=0.0, stop=360.0, n=21, aspect=1.0, z=0.0):
    q.cable(radial(start, stop, r, n, ry=r * aspect, z=z), width, mat, 7)


def tube(q, points, width, mat, depth=0.0, n=7):
    q.cable([(x, y, depth) for x, y in points], width, mat, n)


def sweep(q, points, width, mat, z=0.0, steps=12):
    q.cable(cubic(*[(x, y, z) for x, y in points], steps), width, mat, 7)


def fans(r, n, start=0.0, arc=360.0):
    for i in range(n):
        a = start + i * arc / n
        yield r * cos(radians(a)), r * sin(radians(a)), a


def bolts(q, r, n, size=0.011, start=0.0, slot=None):
    for x, y, angle in fans(r, n, start):
        q.drum(x, y, 0.18 * size, size, size, 0.87 * size, q.steel if slot is None else slot, 6)


def crown(q, edge, high, back, front, mat):
    """Close an arch over its actual opening. No internal coplanar faces."""
    if high <= max(y for x, y in edge) or any(x1 >= x2 for (x1, _), (x2, _) in pairwise(edge)):
        raise ValueError("Transom edge")
    for (a, b), (x, y) in pairwise(edge):
        for z in (front, back):
            face = ((a, b, z), (x, y, z), (x, high, z), (a, high, z))
            q.face(face if z == front else face[::-1], mat)
    q.band(
        [(x, y, back) for x, y in edge] + [(edge[-1][0], high, back), (edge[0][0], high, back)],
        [(x, y, front) for x, y in edge] + [(edge[-1][0], high, front), (edge[0][0], high, front)],
        mat,
    )


def ribbon(q, edge, breadth, back, front, mat):
    """Fold a sheet to a monotone series of points in the front elevation."""
    for z in (front, back):
        for (x, y), (a, b) in pairwise(edge):
            quad = [(x, y, z), (a, b, z), (a, b + breadth, z), (x, y + breadth, z)]
            q.face(quad if z == front else quad[::-1], mat)
    outline = edge + [(x, y + breadth) for x, y in reversed(edge)]
    q.band([(x, y, back) for x, y in outline], [(x, y, front) for x, y in outline], mat)


def flask(q, h, r, skin, trim, size=10, lid=True):
    """Stepped bottle with heat collar and fitted lip."""
    q.lathe(
        [(-0.003, 0.86 * r), (0.09 * h, r), (0.69 * h, r), (0.82 * h, 0.57 * r), (0.96 * h, 0.55 * r)],
        skin,
        size,
    )
    q.drum(0.0, 0.0, h * 0.28, 1.02 * r, 1.02 * r, h * 0.108, trim, size)
    q.drum(0.0, 0.0, h * 0.922, 0.67 * r, 0.67 * r, h * 0.144, trim if lid else q.tire, size)


def toggle(q, r, trim, hue, n=10):
    disc(q, r, 0.022, q.tire, n)
    loop(q.moved(z=0.019), r * 0.91, r * 0.22, 0.018, trim, n)
    disc(q.moved(z=0.017), r * 0.577, 0.016, hue, n)


def vent(q, w, h, ribs, frame, metal, tube=None):
    q.plate(w, h, 0.026, q.tire, 0.036, n=1)
    q.moved(z=0.021).banding(w - 0.007, h - 0.007, 0.017, 0.015, frame, 0.031, n=1)
    for i in range(ribs):
        y = ((i + 0.5) / ribs - 0.5) * (h - 0.056)
        q.moved(y=y, z=0.031).pitched(-19.0).box(
            0.0, 0.0, 0.005, w - 0.037, (h - 0.056) * 0.61 / ribs, 0.02, metal if i or tube is None else tube
        )
