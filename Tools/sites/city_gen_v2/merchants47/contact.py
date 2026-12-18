"""Fitting audit against the installed opaque geometry, in local metres."""

from __future__ import annotations
import numpy as np
from Tools.qa.mesh_uv_report import sections
from ..mesh_contacts import _touch, groups

GAP = 0.00025


def surface(file):
    for material, ix, points, uv in sections(file):
        v = points[:, [0, 2, 1]]
        v[:, 1] *= -1.0
        yield material, v[ix]


def triangles(file):
    return np.concatenate([part for _, part in surface(file)])


class Surface:
    def __init__(self, tri):
        self.t = tri
        self.lo = tri.min(1)
        self.hi = tri.max(1)

    def near(self, a, b):
        u, v, w = a
        x, y, z = b
        return self.t[
            (self.lo[:, 0] <= x)
            & (self.hi[:, 0] >= u)
            & (self.lo[:, 1] <= y)
            & (self.hi[:, 1] >= v)
            & (self.lo[:, 2] <= z)
            & (self.hi[:, 2] >= w)
        ]

    def connected(self, t, gap=GAP):
        u = t.min((0, 1)) - gap
        v = t.max((0, 1)) + gap
        b = self.near(u, v)
        if not len(b):
            return False
        a = t
        if len(b) > len(a):
            a, b = b, a
        lo, hi = b.min(1), b.max(1)
        step = max(1, 32768 // len(b))
        for n in range(0, len(a), step):
            q = a[n : n + step]
            overlap = np.all((q.min(1)[:, None] <= hi + gap) & (q.max(1)[:, None] >= lo - gap), axis=2)
            left, right = np.nonzero(overlap)
            for i in range(0, len(left), 512):
                j = slice(i, i + 512)
                if _touch(q[left[j]].astype(float), b[right[j]].astype(float), gap).any():
                    return True
        return False

    def mounted(self, t, gap=GAP):
        labels = groups(t, gap=gap)
        merged = np.split(np.argsort(labels), np.cumsum(np.bincount(labels))[:-1])
        return len(merged), [t[idx] for idx in merged if not self.connected(t[idx], gap)]
