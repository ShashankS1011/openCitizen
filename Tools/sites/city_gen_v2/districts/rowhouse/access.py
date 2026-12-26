"""Fit a walk across the lip where the retained shop paving meets the city.

The low curb and the edge of a raised street can be less than one shoe apart.
Take heights from the collision faces. Keep the exact two ends and all XY
corners. A proposal still needs a full replay, including every tread interval.
"""

from __future__ import annotations

import math

import numpy as np

from ...urban_blocks.verify.design import simplify
from ...urban_blocks.verify.replay import contact
from ..crossings_grade import floor_gaps, seat


def drape(scene, corners):
    """Apply upper and lower grade envelopes about the measured curb."""
    line = [corners[0]]
    lengths, knots = [0.0], [0]
    for a, b in zip(corners, corners[1:]):
        w = math.dist(a[:2], b[:2])
        if w < 0.18:
            return None
        n = math.ceil(w / 0.021)
        line.extend(np.linspace(a, b, n + 1)[1:])
        lengths.extend(lengths[-1] + np.linspace(0, w, n + 1)[1:])
        knots.append(len(line) - 1)
    p = np.array(line, float)
    gaps = np.concatenate([contact(scene, p[j : j + 48]) for j in range(0, len(p), 48)])
    if not np.isfinite(gaps).all():
        return None
    # A rolling 34 cm shoe must clear the next riser before its centre reaches it.
    ground, d = p[:, 2] + gaps, np.array(lengths)
    z = np.minimum(ground + 0.018, np.minimum(p[0, 2] + 0.55 * d, p[-1, 2] + 0.55 * (d[-1] - d)))
    cap = np.minimum.accumulate(ground + 0.125 - 0.57 * d) + 0.57 * d
    cap = np.minimum.accumulate((cap + 0.57 * d)[::-1])[::-1] - 0.57 * d
    z = np.minimum(z, cap)
    for i in range(1, 19):
        u = np.minimum(0.34, d[i:] - d[:-i])
        loss = 0.079 + 0.34 - np.sqrt(np.maximum(0.0, 0.34**2 - u * u))
        z[i:] = np.maximum(z[i:], ground[:-i] - loss)
        z[:-i] = np.maximum(z[:-i], ground[i:] - loss)
    z[[0, -1]] = p[[0, -1], 2]
    z = np.maximum.accumulate(z + 0.57 * d) - 0.57 * d
    z = np.maximum.accumulate((z - 0.57 * d)[::-1])[::-1] + 0.57 * d
    if min(ground - z) < -0.139 or max(abs(z[[0, -1]] - p[[0, -1], 2])) > 0.0001:
        return None
    p[1:-1, 2] = z[1:-1]
    keep = [0]
    for i, j in zip(knots, knots[1:]):
        keep.extend(i + n for n in simplify(p[i : j + 1, 2], 0.002)[1:])
    result = p[keep]
    result[1:-1] = result[1:-1].round(5)
    if next(floor_gaps(scene, result), None) is not None:
        try:
            result = seat(scene, result, result[:1], result[-1:])
        except ValueError:
            return None
    return result
