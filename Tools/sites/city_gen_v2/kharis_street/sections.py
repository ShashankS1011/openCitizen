"""Split castings and hollow elbow stock, in local site metres."""

from __future__ import annotations
from math import pi
import numpy as np
from ..kharis_windworks.clay import frame, point

SIDES = (-1.0, 1.0)


def arc(r, z, start=0.0, end=360.0, n=24):
    a = np.radians(np.linspace(start, end, n + 1))
    return point(r * np.cos(a), r * np.sin(a), z)


def rim(p, r, w, z, h, coat, n=24, start=0.0, end=360.0):
    """Turn an open annular web. Cap the section only for partial sectors."""
    q = np.stack(
        [
            arc(u, v, start, end, n)
            for u, v in ((r - w, z - h * 0.5), (r - w, z + h * 0.5), (r, z + h * 0.5), (r, z - h * 0.5))
        ],
        axis=1,
    )
    cut = end - start < 359.999
    p.loft(q, coat, bottom=cut, top=cut, smooth=False)


def box(p, at, dims, coat="iron"):
    p.tile(at, dims, coat, 0.0, 0.0)


def lip(p, at, dims, coat, edge="bronze", b=0.009):
    p.tile(at, dims, coat, b * 2.1, b, 1, rim=edge)


def boss(p, at, r, coat, spokes=5, *, tip="brass", shell="bronze", n=14):
    """Flanged cap with a recess and a small raised nut."""
    q = p.place(at)
    q.pot(
        (0.0, 0.0, 0.0),
        [
            (-0.132 * r, r),
            (0.103 * r, r),
            (0.156 * r, 0.862 * r),
            (0.187 * r, 0.623 * r),
            (0.24 * r, 0.574 * r),
        ],
        [shell, coat, coat, shell],
        n=n,
    )
    q.disc((0.0, 0.0, 0.24 * r), 0.493 * r, 0.062 * r, "iron", n=n, b=0.0)
    q.disc((0.0, 0.0, 0.302 * r), 0.284 * r, 0.135 * r, tip, n=6, b=0.013 * r)
    for a in np.arange(spokes) * (2 * pi / max(spokes, 1)):
        q.disc((r * 0.769 * np.cos(a), r * 0.769 * np.sin(a), 0.159 * r), 0.074 * r, 0.073 * r, tip, n=6, b=0.0)


def ferrule(p, a, b, r, coat, band="brass", n=10):
    d = np.array(b) - a
    h = np.linalg.norm(d)
    p.place(a, axes=frame(d)).pot(
        (0.0, 0.0, 0.0),
        [
            (0.0, r * 0.805),
            (0.112 * h, r),
            (0.347 * h, r),
            (0.371 * h, r * 0.856),
            (0.827 * h, r * 0.822),
            (h, r * 0.593),
        ],
        [coat, band, coat, coat, band],
        n=n,
    )


def cable(p, a, b, r, coat, *, band="brass", taps=(), n=9):
    a, b = np.asarray(a), np.asarray(b)
    p.rod(a, b, r, coat, n=n)
    q = p.place(a, axes=frame(b - a))
    for t in taps:
        q.disc((0.0, 0.0, t * np.linalg.norm(b - a)), r * 1.239, r * 0.816, band, n=n, b=0.124 * r)
