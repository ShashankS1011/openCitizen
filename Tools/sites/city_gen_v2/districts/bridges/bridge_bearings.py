"""Select two independent bearings, without penetrating a different alias shell."""

from __future__ import annotations
from dataclasses import dataclass
import numpy as np

from .bridge_scan import AXIS, TOPS, SIDE, RISE, DEEP


@dataclass
class Seat:
    mode: str
    points: np.ndarray
    fit: np.ndarray
    limit: float
    score: float = 0.0


def consensus(a):
    """A common shoe reaches every surveyed exterior within its shallow bearing plate."""
    far, near = np.max(a, axis=0), np.min(a, axis=0)
    ok = np.isfinite(far) & (far <= near + 0.18)
    return (np.where(ok, far, 1.0e5) + np.where(ok, near, 1.0e5)) * 0.5, ok


def broad(x):
    """Look for a physical surface either side of the sample, not a dangling wire."""
    count = np.zeros_like(x, dtype=int)
    for axis in (-2, -1):
        a = [slice(None)] * x.ndim
        b = a.copy()
        a[axis], b[axis] = slice(1, None), slice(None, -1)
        a, b = tuple(a), tuple(b)
        close = abs(x[a] - x[b]) < 0.41
        count[a] += close
        count[b] += close
    return count


def candidates(end, traces, *, high_ties=False):
    half = end.section.half
    walls = np.array([q.wall for q in traces])
    tops = np.array([q.top for q in traces])
    flanks = np.array([q.flank for q in traces])
    # Keep the rectangular deck cassette clear of returns, fins and window reveals.
    zmask = (RISE >= -0.30) & (RISE <= max(end.section.roof, 1.21))
    limit = float(np.minimum(walls[:, zmask].min(), 35.0))
    solutions = []

    def pair(mode, points, fit, score, penalty):
        if not len(points):
            return
        # Opposed supports on either side of the moment axis. A shared receptor
        # is a witness for every host mesh, including the non-alias fallback.
        a, b = (np.flatnonzero(points[:, 1] * s >= 0.29 * half) for s in (-1, 1))
        if not len(a) or not len(b):
            return
        p, q = points[a, None, :], points[b][None, :, :]
        dx, _, dz = abs(p - q).transpose(2, 0, 1)
        cost = (
            score[a, None]
            + score[b][None, :]
            + 0.50 * dx
            + 0.55 * dz
            + penalty
            + np.maximum(0.0, dx - 2.8) * 1.3
        )
        lo, hi = np.unravel_index(cost.argmin(), cost.shape)
        indices = [a[lo], b[hi]]
        solutions.append(Seat(mode, points[indices], fit[indices], limit, float(cost[lo, hi])))

    x, valid = consensus(walls)
    side, step = np.meshgrid(SIDE * half, RISE)
    zrange = (step >= -0.86) & (step <= -0.04)
    stencil = broad(x)
    # Retain an already embedded assembled deck if it crosses a real surface
    # on both sides of the section and on all mesh variants.
    seated = np.max(walls, axis=0)
    sel = (seated < -0.14) & (abs(side) <= 0.74 * half) & (step == -0.04)
    if sel.any():
        pts = np.stack((seated[sel], side[sel], step[sel]), axis=1)
        pair(
            "nested",
            pts,
            walls[:, sel].T,
            abs(pts[:, 2] + 0.28) + abs(abs(pts[:, 1]) - 0.7 * half),
            -20.0,
        )
    sel = valid & zrange & (stencil >= 2)
    if sel.any():
        pts = np.stack((x[sel], side[sel], step[sel]), axis=1)
        cost = np.maximum(0.0, pts[:, 0]) + 0.52 * (4 - stencil[sel])
        cost += 0.84 * abs(pts[:, 2] + 0.31) + 1.42 * abs(abs(pts[:, 1]) - 0.72 * half)
        pair("shoe", pts, walls[:, sel].T, cost, 0.0)

    sel = valid & (step >= 0.28) & (step <= 2.58) & (abs(side) >= 0.78) & (stencil >= 2)
    if sel.any():
        pts = np.stack((x[sel], side[sel], step[sel]), axis=1)
        cost = abs(pts[:, 0]) + 0.58 * (4 - stencil[sel])
        cost += 1.18 * pts[:, 2] + 1.51 * abs(abs(pts[:, 1]) - 0.84 * half)
        fit = walls[:, sel].T
        if high_ties:
            # A facade cassette can screen the cheapest pair. Keep one pair
            # per exposed tier above the rail, surveyed on both sides of the
            # span and on every host variant. Never translate a low bearing.
            for height in np.unique(pts[pts[:, 2] > 1.21, 2]):
                band = pts[:, 2] == height
                pair("tie", pts[band], fit[band], cost[band], 2.60)
        else:
            pair("tie", pts, fit, cost, 2.60)
    if high_ties:
        return [q for q in solutions if q.mode == "tie"]

    z, valid = consensus(tops)
    x, y = np.meshgrid(AXIS, TOPS * half)
    stencil = broad(z)
    sel = valid & (stencil >= 2) & (z > 0.19)
    if sel.any():
        pts = np.stack((x[sel], y[sel], -z[sel]), axis=1)
        cost = pts[:, 0] + 0.98 * z[sel] + 0.42 * (4 - stencil[sel])
        cost += 1.34 * abs(abs(pts[:, 1]) - 0.68 * half)
        pair("plinth", pts, tops[:, sel].T, cost, 0.99)

    overhead = np.array([q.overhead for q in traces])
    z, valid = consensus(overhead)
    stencil = broad(z)
    sel = valid & (stencil >= 2) & (z >= 2.03) & (abs(y) >= 0.77)
    if sel.any():
        pts = np.stack((x[sel], y[sel], z[sel]), axis=1)
        cost = pts[:, 0] + 0.82 * z[sel] + 0.39 * (4 - stencil[sel])
        cost += abs(abs(pts[:, 1]) - 0.86 * half)
        pair("sling", pts, overhead[:, sel].T, cost, 1.65)

    deep = np.array([q.back for q in traces])
    x, valid = consensus(deep)
    y, z = np.meshgrid(SIDE * half, DEEP)
    stencil = broad(x)
    sel = valid & (stencil >= 2) & (x >= -0.26)
    if sel.any():
        pts = np.stack((x[sel], y[sel], z[sel]), axis=1)
        cost = abs(pts[:, 0]) + 1.14 * abs(pts[:, 2]) + 0.45 * (4 - stencil[sel])
        cost += 1.24 * abs(abs(pts[:, 1]) - 0.72 * half)
        pair("haunch", pts, deep[:, sel].T, cost, 2.15)

    y, valid = consensus(flanks)
    x = np.broadcast_to(AXIS[:42], y.shape)
    z = np.broadcast_to(RISE[2:20, None], y.shape)
    stencil = broad(y)
    sel = valid & (stencil >= 2) & (z < -0.03)
    if sel.any():
        oriented = y * np.array([-1, 1])[:, None, None]
        pts = np.stack((x[sel], oriented[sel], z[sel]), axis=1)
        cost = (
            pts[:, 0]
            + 1.21 * abs(y[sel] - 0.8 * half)
            + abs(pts[:, 2] + 0.35)
            + 0.42 * (4 - stencil[sel])
        )
        pair("flank", pts, flanks[:, sel].T, cost, 0.98)

    return sorted(solutions, key=lambda q: q.score)
