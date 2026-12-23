"""Measure the first physical bearing surfaces for both the dressed and bare towers."""

from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass

import numpy as np

from Tools.sites.city_gen_v2.districts._walk_scene import rotation
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import intersects
from .bridge_surfaces import variants


def local_mesh(raw, low, high, pose, end):
    """Reject in object coordinates before clipping in the actual terminal frame."""
    scale = pose[8] if len(pose) == 9 else 1.0
    if scale <= 0.0:
        raise ValueError("Invalid host scale")
    turn = rotation(pose) @ end.turn.T
    offset = (pose[2:5] - end.origin) @ end.turn.T
    lo = np.array([-0.49 * end.length, -4.65, -8.8])
    hi = np.array([max(18.0, offset[0] + 0.4), 4.65, max(4.0, end.section.roof + 0.75)])
    middle = ((lo + hi) * 0.5 - offset) @ turn.T / scale
    extent = ((hi - lo) * 0.5) @ abs(turn.T) / scale
    candidates = intersects(low, high, middle - extent, middle + extent)
    near = raw[candidates] @ (scale * turn) + offset
    return near[intersects(near.min(1), near.max(1), lo, hi)]


# The middle bands correspond to the upper/lower skins of a real edge beam.
SIDE = np.array([-1.0, -0.89, -0.74, -0.59, -0.41, -0.21, 0.0, 0.21, 0.41, 0.59, 0.74, 0.89, 1.0])
RISE = np.array(
    [
        -1.25,
        -0.86,
        -0.64,
        -0.51,
        -0.39,
        -0.30,
        -0.21,
        -0.12,
        -0.04,
        0.09,
        0.28,
        0.52,
        0.76,
        1.06,
        1.38,
        1.71,
        1.94,
        2.21,
        2.58,
        2.85,
        3.13,
        3.44,
    ]
)
AXIS = np.arange(0.16, 18.01, 0.22)
TOPS = np.array([-0.78, -0.61, -0.42, 0.42, 0.61, 0.78])


@dataclass
class Trace:
    """Wall ranges are +X from the cap. Roof ranges are down from the deck."""

    key: str
    wall: np.ndarray
    top: np.ndarray
    flank: np.ndarray
    back: np.ndarray
    overhead: np.ndarray
    landing: np.ndarray
    edge: str = ""


DEEP = np.arange(-8.66, -0.92, 0.16)


def grid_hits(mesh, y, z, near, far):
    """First two-sided +X hits, testing only samples in a triangle's YZ bounds."""
    out = np.full(len(y) * len(z), np.inf)
    lo = mesh.min(1)
    hi = mesh.max(1)
    p, q = np.searchsorted(y, lo[:, 1] - 1.0e-8), np.searchsorted(y, hi[:, 1] + 1.0e-8)
    r, s = np.searchsorted(z, lo[:, 2] - 1.0e-8), np.searchsorted(z, hi[:, 2] + 1.0e-8)
    select = np.flatnonzero((hi[:, 0] >= near) & (lo[:, 0] <= far) & (p < q) & (r < s))
    count = max(64, 200000 // len(out))
    for off in range(0, len(select), count):
        batch = select[off : off + count]
        size = (q[batch] - p[batch]) * (s[batch] - r[batch])
        total = np.cumsum(size)
        idx = np.repeat(batch, size)
        cell = np.arange(total[-1]) - np.repeat(total - size, size)
        j, i = np.divmod(cell, q[idx] - p[idx])
        i += p[idx]
        j += r[idx]
        a, b, c = mesh[idx].transpose(1, 0, 2)
        u, v = b - a, c - a
        det = u[:, 1] * v[:, 2] - u[:, 2] * v[:, 1]
        valid = abs(det) > 1.0e-10
        divisor = np.where(valid, det, 1.0)
        dy, dz = y[i] - a[:, 1], z[j] - a[:, 2]
        a1 = (dy * v[:, 2] - dz * v[:, 1]) / divisor
        a2 = (dz * u[:, 1] - dy * u[:, 2]) / divisor
        x = a[:, 0] + u[:, 0] * a1 + v[:, 0] * a2
        ok = (
            valid
            & (a1 >= -1.0e-9)
            & (a2 >= -1.0e-9)
            & (a1 + a2 <= 1.000000001)
            & (x >= near)
            & (x <= far)
        )
        np.minimum.at(out, j[ok] * len(y) + i[ok], x[ok])
    return out.reshape((len(z), len(y)))


# Cover a short landing at any selected housing depth, including the longest gallery.
RUN = np.arange(0.055, 36.8, 0.11)
AXES = np.array([-0.30, 0.0, 0.30])


def landing(tri, forward=RUN, lateral=AXES):
    """Wide and narrow upper-level floors. Ignore pipes or vertical face trim."""
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    up = n[:, 2] > 0.72 * np.linalg.norm(n, axis=1)
    bands = up & (tri[:, :, 2].min(1) < 0.31) & (tri[:, :, 2].max(1) > -0.31)
    turns = tri[bands][:, :, [2, 0, 1]]
    turns[:, :, 0] *= -1
    return np.isfinite(grid_hits(turns, forward, lateral, -0.30, 0.30))


def blind_edge(end, tri):
    """An oblique wall can cover the centreline while leaving the outer side over open air."""
    from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles, body_hits
    from Tools.sites.city_gen_v2.urban_blocks.verify.replay import SHOE, RADIUS, HEIGHT

    half = end.section.half
    width = max(0.4, half - RADIUS - 0.1)
    positions = np.unique(np.r_[np.linspace(-width, width, 13), -0.4, 0.4])
    # Check the full run from the middle of the original bridge. Do not treat
    # a nominal end buried behind a solid wall as an exposed drop.
    a = -0.45 * end.length
    lo, hi = np.array([a - RADIUS, -half, -0.32]), np.array([1.17, half, 2.08])
    near = tri[intersects(tri.min(1), tri.max(1), lo, hi)]
    if not len(near):
        return "short"
    # Each line lies inside the swept capsule. A hit proves that axis is
    # closed. Only potential openings need a full swept-volume check.
    rays, mapping = np.unique(positions[:, None] + [-0.28, 0.0, 0.28], return_inverse=True)
    bands = np.array([0.46, 0.90, 1.36])
    tested = grid_hits(near, rays, bands, a, 0.76)
    solid = np.isfinite(tested).any(0)[mapping.reshape((-1, 3))].any(1)
    positions = positions[~solid]
    if not len(positions):
        return ""
    scene = Triangles()
    scene.index_faces(near)
    lines = [[[x, y, SHOE] for x in (a, 0.76)] for y in positions]
    blocked = {i for i, _, _ in body_hits(scene, lines, RADIUS, HEIGHT, tolerance=0.0)}
    free = [y for i, y in enumerate(positions) if i not in blocked]
    if not free:
        return ""
    # Preserve a level return through an off-centre doorway as well. Verify
    # three load-bearing lanes across the width of an upright character.
    for y in free:
        if landing(near, RUN[RUN < 1.12], AXES + y).all():
            return "opening"
    return "short"


def project(tri, end, name):
    half = end.section.half
    near = -0.46 * end.length
    wall = grid_hits(tri, SIDE * half, RISE, near, 36.0)
    back = grid_hits(tri, SIDE * half, DEEP, near, 18.0)
    t = tri[:, :, [2, 0, 1]]
    overhead = grid_hits(t, AXIS, TOPS * half, 1.82, 4.0)
    t[:, :, 0] *= -1.0
    top = grid_hits(t, AXIS, TOPS * half, 0.04, 8.7)
    # On an open crane, the nearest useful load path can be a side truss.
    flanks = []
    for sign in (-1.0, 1.0):
        t = tri[:, :, [1, 0, 2]]
        t[:, :, 0] *= sign
        flanks.append(grid_hits(t, AXIS[:42], RISE[2:20], 0.43 * half, 4.6))
    return Trace(name, wall, top, np.asarray(flanks), back, overhead, landing(tri))


def survey_all(assets, city, active, bridges):
    lookup = defaultdict(list)
    for span in bridges:
        for end in span.ends:
            for k, row in variants(city, active, end.host):
                lookup[k].append((row, end))
    by_end = defaultdict(list)
    for key in sorted(lookup):
        raw = assets.proxy(assets.files[key])
        low, high = raw.min(1), raw.max(1)
        body = assets.files.get(key + "_c")
        if body:
            hull = assets.proxy(body)
            a, b = hull.min(1), hull.max(1)
        for row, end in lookup[key]:
            tri = local_mesh(raw, low, high, row, end)
            trace = project(tri, end, key)
            if (
                end.section.family != "service"
                and trace.wall[(RISE >= 0.28) & (RISE <= 1.71), 5:8].min() < 0.40
            ):
                shell = local_mesh(hull, a, b, row, end) if body else tri
                trace.edge = blind_edge(end, shell)
            by_end[end.number, end.side].append(trace)
        if body:
            del hull, a, b
        del raw, low, high
    return by_end
