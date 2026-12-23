"""Splayed bearing alternatives for a bridge meeting the open side of a large works."""

from __future__ import annotations
import numpy as np
from Tools.sites.city_gen_v2.districts._walk_scene import rotation
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import intersects
from .bridge_surfaces import variants
from .bridge_scan import grid_hits, TOPS, AXIS
from .bridge_bearings import Seat, consensus, broad


def alternatives(assets, city, active, end, limit):
    """Use transverse receivers or deep roof shoes when the central building bay is void."""
    y = np.arange(-14.75, 14.76, 0.25)
    z = np.arange(-0.82, -0.19, 0.12)
    h = end.section.half
    backs, flanks, roofs = [], [], []
    for key, row in variants(city, active, end.host):
        raw = assets.proxy(assets.files[key])
        scale = row[8] if len(row) == 9 else 1.0
        t = rotation(row) @ end.turn.T * scale
        offset = (row[2:5] - end.origin) @ end.turn.T
        keep = []
        for j in range(0, len(raw), 24000):
            f = raw[j : j + 24000] @ t + offset
            ix = intersects(f.min(1), f.max(1), [-0.12, -14.9, -15.8], [18.2, 14.9, 0.2])
            if ix.any():
                keep.append(f[ix])
        if not keep:
            return []
        tri = np.vstack(keep)
        backs.append(grid_hits(tri, y, z, -0.1, 18.0))
        sides = []
        for sign in (-1.0, 1.0):
            t = tri[:, :, [1, 0, 2]]
            t[:, :, 0] *= sign
            sides.append(grid_hits(t, AXIS, z, 1.2, 14.8))
        flanks.append(sides)
        t = tri[:, :, [2, 0, 1]]
        t[:, :, 0] *= -1.0
        roofs.append(grid_hits(t, AXIS, TOPS * h, 0.15, 15.75))
        del raw
    choices = []

    def offer(kind, x, y, z, spread, good):
        ok = good & (broad(spread) >= 2)
        pts = np.stack((x[ok], y[ok], z[ok]), axis=1)
        if not len(pts):
            return
        quality = (
            np.maximum(pts[:, 0], 0.0) + abs(abs(pts[:, 1]) - 0.8 * h) + abs(pts[:, 2] + 0.36) * 1.2
        )
        sets = []
        for side in (-1, 1):
            idx = np.flatnonzero(pts[:, 1] * side > 0.47)
            sets.append(idx[np.argsort(quality[idx], kind="stable")[:128]])

        def pair(i, j):
            if not len(i) or not len(j):
                return
            delta = abs(pts[i, None, :] - pts[j][None, :, :])
            dx, dy, dz = delta.transpose((2, 0, 1))
            cost = quality[i, None] + quality[j][None, :] + 0.53 * dx + 0.43 * dz
            cost += np.where(np.hypot(dx, dy) > 1.30, 0.0, np.inf)
            if not np.isfinite(cost).any():
                return
            u, v = np.unravel_index(np.argmin(cost), cost.shape)
            selected = pts[[i[u], j[v]]]
            axis = {"outrigger": 0, "traverse": 1, "plinth": 2}[kind]
            # The selected plate spans the measured range on every variant.
            choices.append(Seat(kind, selected, abs(selected[:, axis, None]), limit, float(cost[u, v])))

        pair(*sets)
        if kind != "plinth":
            for ids in sets:
                pair(ids, ids)

    x, ok = consensus(backs)
    yy, zz = np.meshgrid(y, z)
    offer("outrigger", x, yy, zz, x, ok)
    a, ok = consensus(flanks)
    x = np.broadcast_to(AXIS, a.shape)
    yy = np.array([-1.0, 1.0])[:, None, None] * a
    zz = np.broadcast_to(z[:, None], a.shape)
    offer("traverse", x, yy, zz, a, ok)
    down, ok = consensus(roofs)
    x, yy = np.meshgrid(AXIS, TOPS * h)
    offer("plinth", x, yy, -down, down, ok)
    return sorted(choices, key=lambda q: q.score)
