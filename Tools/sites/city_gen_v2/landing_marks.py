"""Flush two-tone ceramic registration inlays in the Meridian quay decks.

Use the pier's own vector face. Keep its counters and islands intact. There
is only one welded surface, including the metal between and inside the digits.
The unit is the pad radius, so the same tool makes all nine sizes/marks.
"""
from __future__ import annotations

from functools import lru_cache
from itertools import pairwise

import numpy as np
from scipy.spatial import Delaunay

from Tools.site_letters import outline


@lru_cache(None)
def registration(berth):
    # An angular shoulder and a shallow lower taper continue the facets of
    # the bearing plates around the compressor ring. First edge faces the sea.
    rim = ((-.241, -.862), (.241, -.862), (.314, -.792), (.314, -.489),
           (.272, -.435), (-.272, -.435), (-.314, -.489), (-.314, -.792))
    points, triangles = outline(f"{berth:02d}", .63, .32)
    vertices = [(x, y - .64) for x, y in points]
    boundary = set()
    for tri in triangles:
        for a, b in pairwise((*tri, tri[0])):
            boundary.symmetric_difference_update({(min(a, b), max(a, b))})

    # Constrain the triangulation along the outline. Re-triangulate both
    # colours together if a long, nearly straight section needs a midpoint.
    vertices.extend(rim)
    for _ in range(12):
        p = np.asarray(vertices)
        # Symmetric and tabular numerals have co-circular corners. Break
        # exact ties identically across Qhull versions. The construction
        # points never leave the solver. All output uses the exact outline.
        index = np.arange(p.size, dtype=np.int64).reshape(p.shape)
        bias = ((index**3 * 257 + index * 13 + 17) % 65521 - 32760) * 1.e-13
        faces = Delaunay(p + bias).simplices
        edges = {tuple(sorted((i, j))) for t in faces for i, j in pairwise((*t, t[0]))}
        missing = sorted(boundary - edges)
        if not missing:
            break
        for i, j in missing:
            k = len(vertices)
            vertices.append(tuple((p[i] + p[j]) * .5))
            boundary.remove((i, j))
            boundary.update(((i, k), (j, k)))
    else:
        raise ValueError("Failed to resolve a landing mark")

    x, y = p[faces].mean(axis=1).T
    chalk = np.zeros(len(x), dtype=bool)
    for i, j in boundary:
        (ax, ay), (bx, by) = p[[i, j]]
        if ay != by:
            chalk ^= ((ay > y) != (by > y)) & (x < (bx-ax)*(y-ay)/(by-ay)+ax)

    def area(t):
        a, b, c = t.transpose(1, 0, 2)
        return .5 * ((b[:, 0]-a[:, 0])*(c[:, 1]-a[:, 1]) -
                     (c[:, 0]-a[:, 0])*(b[:, 1]-a[:, 1]))

    areas = area(p[faces])
    expected = area(p[np.asarray(triangles)]).sum()
    if areas.min() <= 0. or abs(areas[chalk].sum() - expected) > 1.e-12:
        raise ValueError("Registration inlay extends outside its face")
    # Canonical face order also fixes tangent/weld order for reproducible bakes.
    def canonical(t):
        i = int(np.argmin(t))
        return tuple(vertices[j] for j in (*t[i:], *t[:i]))

    return rim, tuple(sorted((canonical(t), bool(v)) for t, v in zip(faces, chalk)))

