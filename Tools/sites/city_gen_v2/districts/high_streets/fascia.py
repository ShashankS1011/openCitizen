"""Dress one gallery plate with a continuous folded cornice.

The survey uses precisely the ordinary plate, sill opening and barrier
profile. All visible guard metal stays on that datum, even at a short end.
"""

from __future__ import annotations

from math import ceil
from ...urban_blocks import deck
from ...urban_blocks.fabrication import at, runs
from ...urban_blocks.plans import edges
from ...nightlane.metal import cubic


def _cove(m, w, f):
    if w < 0.126:
        return
    open_width = w - 0.018
    # Fold the apron around the slab, with a setback for drainage over
    # the arcade and a ribbon of light in the sheltered return.
    p = m.section()
    profile = [
        (-0.071, -0.916),
        (0.014, -0.916),
        (0.014, -0.023),
        (-0.113, -0.023),
        (-0.171, -0.091),
        (-0.171, -0.197),
        (-0.133, -0.245),
        (-0.086, -0.735),
    ]
    p.loft([[(x, y, z) for x, y in profile] for z in (-open_width * 0.5, open_width * 0.5)], f.body)
    for y, z, d, h, material in (
        (-0.167, -0.128, 0.055, 0.037, f.edge),
        (-0.147, -0.281, 0.087, 0.076, f.seam),
        (-0.057, -0.666, 0.143, 0.048, f.edge),
        (-0.055, -0.815, 0.219, 0.156, f.seam),
    ):
        m.box(0.0, y, z, open_width, d, h, material)
    if w < 0.73:
        return
    n = ceil(w / 3.74)
    pitch = w / n
    for j in range(n):
        q = m.moved((j - (n - 1) * 0.5) * pitch)
        q.box(0.0, -0.116, -0.469, pitch - 0.109, 0.068, 0.212, f.seam, cut=0.023)
        q.box(0.0, -0.154, -0.478, (pitch - 0.186) * 0.99, 0.036, 0.089, f.edge)
        q.box(0.039 * pitch, -0.164, -0.478, pitch * 0.693, 0.038, 0.043, f.light)
        for s in (-1.0, 1.0):
            a = q.moved(s * (0.5 * pitch - 0.06))
            a.box(0.0, -0.067, -0.482, 0.093, 0.252, 0.574, f.fold, cut=0.022)
            a.box(0.0, -0.164, -0.1, 0.083, 0.075, 0.139, f.fold, cut=0.022)
        q.box(0.0, 0.099, -0.92, pitch - 0.18, 0.126, 0.088, m.graphite, cut=0.034)
        q.box(0.0, 0.095, -0.976, pitch * 0.633, 0.068, 0.034, m.warm, cut=0.025)


def _rail(m, w, f, heavy):
    if w <= 0.014:
        return
    m.solid(0.0, 0.106, 0.55, w, 0.149, 1.108)
    m.box(0.0, 0.108, 0.093, w, 0.205, 0.198, f.seam)
    if w < 0.34:
        m.box(0.0, 0.111, 0.587, w, 0.156, 1.037, f.body)
        return
    m.box(0.0, 0.110, 0.203, w, 0.164, 0.037, f.edge)
    m.box(0.0, 0.106, 1.074, w, 0.12, 0.095, f.body, cut=0.024)
    m.box(0.0, 0.106, 1.118, w, 0.106, 0.027, m.timber if not heavy else m.steel, cut=0.025)
    m.box(0.0, 0.106, 0.964, w, 0.051, 0.04, f.edge)
    n = ceil(w / (1.994 if heavy else 2.38))
    pitch = (w - 0.12) / n
    for i in range(n + 1):
        q = m.moved((i - n * 0.5) * pitch)
        q.box(0.0, 0.11, 0.63, 0.086, 0.135, 0.915, f.seam, cut=0.021)
        q.box(0.0, 0.108, 0.319, 0.112, 0.179, 0.272, f.body, cut=0.023)
        q.box(0.0, 0.102, 0.957, 0.107, 0.159, 0.162, f.body, cut=0.029)
        q.box(0.0, 0.103, 0.883, 0.115, 0.167, 0.046, f.edge, cut=0.023)
        q.box(0.0, 0.029, 0.612, 0.034, 0.018, 0.353, f.edge)
        if i == n or pitch < 0.367:
            continue
        a = q.moved(0.5 * pitch)
        width = pitch - 0.074
        a.box(0.0, 0.103, 0.428, width, 0.048, 0.033, f.body)
        a.box(0.0, 0.103, 0.67, width, 0.048, 0.033, f.body)
        if heavy or width < 0.668:
            a.box(0.0, 0.106, 0.357, width, 0.078, 0.276, f.body)
            a.box(0.0, 0.063, 0.42, width * 0.833, 0.026, 0.052, f.seam)
            if width > 1.12:
                for j in range(5):
                    a.box((j - 2) * 0.153, 0.054, 0.421, 0.089, 0.023, 0.042, f.fold)
        else:
            # Water-cut end ribs return into the main spar above the
            # open lane. Leave the lower rail open to seated eye lines.
            for d in (-1.0, 1.0):
                x = d * width * 0.5
                bend = cubic(
                    (x, 0.073, 0.384),
                    (0.83 * x, 0.073, 0.742),
                    (0.98 * x, 0.073, 0.94),
                    (0.051 * x, 0.073, 0.949),
                    7,
                )
                a.cable(bend, 0.041, f.edge, 6)
            a.box(0.0, 0.106, 0.337, width * 0.89, 0.054, 0.018, f.edge)


def build(m, town, style, f):
    if town.bridges:
        raise ValueError("A high street cannot obscure a bridge threshold")
    level = town.floor(1)
    deck.skin(m, town, level)
    for pose, w in edges(level.plate):
        face = pose.line(-0.5 * w, 0.0, 0.5 * w, 0.0)
        for frame, width in runs(face.difference(level.openings)):
            q = at(m, frame)
            _cove(q, width, f)
            _rail(q, width, f, style in ("forge", "ceramic"))
