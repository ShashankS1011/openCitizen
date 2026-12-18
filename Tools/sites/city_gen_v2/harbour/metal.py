"""Rolled sections and fabricated details in right-handed site metres.

The cross-sectional profiles describe the actual flanges and housings.
A low-poly solid can occupy a section without reusing that trim for walking.
"""

from __future__ import annotations

import numpy as np

from ....world.orbital_decks.parts import PALETTE, Part
from ..waterfront_mesh import rect, oval

FACES = tuple(PALETTE.values()) + (
    ("MI_PBR_StainedConcrete", (0.177, 0.186, 0.175)),
    ("MI_PBR_RustyGrate", (0.116, 0.079, 0.041)),
    ("MI_PBR_CharredTimber", (0.086, 0.044, 0.029)),
    ("MI_PBR_LimestoneClad", (0.683, 0.627, 0.502)),
    ("MI_PBR_CliffRock", (0.099, 0.095, 0.089)),
)
CONCRETE, GRATE, PILE, STONE, GRIT = range(len(PALETTE), len(FACES))


def start():
    m = Part()
    m.mesh.materials = FACES
    return m


def bend(m, points, width, depth, slot, *, along=(1.0, 0.0, 0.0), cut=0.0, sides=0, solid=False):
    """Haunch a curved bar, keeping a chosen side facing along its span."""
    pts = np.array(points, dtype=float)
    tangent = np.gradient(pts, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    v = np.cross(tangent, np.array(along))
    lengths = np.linalg.norm(v, axis=1, keepdims=True)
    if lengths.min() < 0.005 or not np.isfinite(lengths).all():
        raise ValueError("Degenerate edge on a rolled section")
    v /= lengths
    u = np.cross(v, tangent)
    widths = np.broadcast_to(width, len(pts))
    depths = np.broadcast_to(depth, len(pts))
    sections = []
    for p, a, b, w, h in zip(pts, u, v, widths, depths, strict=True):
        profile = oval(0, 0, 0, w * 0.5, h * 0.5, sides) if sides else rect(0, 0, 0, w, h, cut)
        sections.append([p + x * a + y * b for x, y, _ in profile])
    m.loft(sections, slot, solid)


def skin(m, grid, dz, material, solid=False):
    """A solid curved plate. Grid vertices run counterclockwise viewed from above."""
    top = np.array(grid)
    bottom = top - [0.0, 0.0, dz]
    for i in range(len(top) - 1):
        for j in range(len(top[0]) - 1):
            poly = ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))
            m.face([top[row, col] for row, col in poly], material, solid)
            m.face([bottom[row, col] for row, col in reversed(poly)], material, solid)

    def perimeter(a):
        return np.vstack((a[0, :-1], a[:-1, -1], a[-1, :0:-1], a[:0:-1, 0]))

    m.band(perimeter(bottom), perimeter(top), material, solid)


def plate(m, profile, low, high, material, solid=False):
    points = np.asarray(profile, dtype=float)
    v = np.roll(points, -1, axis=0) - points
    cross = v[:, 0] * np.roll(v[:, 1], -1) - v[:, 1] * np.roll(v[:, 0], -1)
    if np.all(cross < 0):
        points = points[::-1]
    elif np.any(cross < 1.0e-7):
        raise ValueError(f"Nonconvex plate {profile}")
    m.loft([[(x, y, d) for x, y in points] for d in (low, high)], material, solid)


def pin(m, x, y, z, r, metal=None):
    """Raised two-tone bearing with the cap locked from the accessible side."""
    slot = m.brass if metal is None else metal
    m.drum(x, y, z, r, r, r * 0.45, m.graphite, n=12)
    m.drum(x, y, z + 0.266 * r, 0.79 * r, 0.79 * r, 0.235 * r, slot, n=12)
    m.drum(x, y, z + 0.433 * r, 0.44 * r, 0.44 * r, 0.211 * r, m.steel, n=6)


def shell(m, rows, slot, solid=False):
    """Rectangular rings with cut corner dressings in ascending order."""
    m.loft([rect(*row) for row in rows], slot, solid)


def flank(m):
    """A pair of outboard frames, X always to the water side of the member."""
    return m, m.moved(side=-1.0)
