"""Pressed sheet, slotted bars and sunshades on a mounting plane.

Draw in a right handed XY panel frame. Positive depth is out of the
wall. All mounts remain part of the same mesh as their host fitting.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Spec:
    type: str
    skin: int
    cheek: int
    lip: int
    signal: int
    lamp: int


def finishes(m, key):
    if key == "prism":
        return Spec(key, m.hull, m.armour, m.bronze, m.jade, m.warm)
    if key == "quench":
        return Spec(key, m.slate, m.bronze, m.orange, m.honey, m.white)
    if key == "tidal":
        return Spec(key, m.cobalt, m.hull, m.brass, m.arc, m.warm)
    raise ValueError(key)


def extrusion(m, p, lo, hi, coat):
    """Closed convex polygon. Reverse a clockwise profile before capping it."""
    if sum(x * v - u * y for (x, y), (u, v) in zip(p, p[1:] + p[:1])) < 0:
        p = p[::-1]
    m.loft([[(x, y, d) for x, y in p] for d in (lo, hi)], coat)


def panel(m, x, y, w, h, z, t, coat, c=0.11, edge=0.0, notch=0):
    """Pressed panel, with either two diagonal breaks or four equal corners."""
    if not c:
        m.box(x, y, z + t * 0.5, w, h, t, coat)
        return
    c = min(w * 0.437, h * 0.437, c)

    def ring(d, b):
        u, v = w * 0.5 - b, h * 0.5 - b
        r = c - 0.5858 * b
        k = []
        for i, (a, b) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            if notch and (i % 2) == (notch > 0):
                k.append((x + a * u, y + b * v, d))
            else:
                ends = ((x + a * u, y + b * (v - r), d), (x + a * (u - r), y + b * v, d))
                k.extend(ends if i % 2 == 0 else ends[::-1])
        return k

    ribs = [ring(z, 0.0)]
    if edge:
        e = min(edge, t * 0.65, c * 0.6)
        ribs.extend((ring(z + t - e, 0.0), ring(z + t, e)))
    else:
        ribs.append(ring(z + t, 0.0))
    m.loft(ribs, coat)


def flat(m, x, y, w, h, z, coat):
    """Surface finish for a small inset on an existing opaque back."""
    m.face(
        [(x + w * a, y + h * b, z) for a, b in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))], coat
    )


def spar(m, a, b, w, d, t, coat):
    m.beam((*a, d + t * 0.5), (*b, d + t * 0.5), w, coat, depth=t)


def slot(m, x, y, w, h, z, coat, vertical=False):
    """Recessed lamp diffuser. The galvanized end caps are part of the tray."""
    a = m.moved(x, y, z, 90.0 if vertical else 0.0)
    a.box(0, 0, 0.006, w + 0.155, h + 0.075, 0.039, a.black)
    a.box(0, 0, 0.027, w, h, 0.026, coat)
    for i in (-1, 1):
        a.box(i * (w * 0.5 + 0.038), 0, 0.026, 0.048, h + 0.06, 0.044, a.steel)


def grille(m, x, y, w, h, d, mat, n=5, vertical=False):
    """Tilted blades with recessed gaps. Front clearance is 95 mm."""
    q = m.moved(x, y, d, 90.0 if vertical else 0.0)
    if vertical:
        w, h = h, w
    q.box(0, 0, 0.002, w, h, 0.027, q.black)
    for i in range(n):
        a = q.moved(0, h * ((i + 0.5) / n - 0.5), 0.04).pitched(32.0)
        a.box(0, 0, 0, w - 0.083, min(h * 0.74 / n, 0.16), 0.026, mat)


def hose(m, points, d, diameter, mat, n=8):
    """A bent round conduit mounted in one plane."""
    m.cable([(x, y, d) for x, y in points], diameter, mat, n=n)


def tab(m, x, y, z, w, mat):
    """A raised stainless latch with a central recessed cam."""
    m.box(x, y, z, w, 0.119, 0.042, mat)
    flat(m, x, y, w * 0.57, 0.038, z + 0.024, m.graphite)
