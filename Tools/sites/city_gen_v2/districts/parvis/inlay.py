"""Meter-scale exterior flooring, laid against actual edges and real entrances."""

from __future__ import annotations

from math import ceil, cos, sin, pi

import numpy as np
import shapely as s

from ...quarters import wards
from ...quarters.paving import triangulate
from ...urban_blocks.fabrication import ASHLAR, CONCRETE, GRATE, SHALE
from ...urban_blocks.plans import Axis
from .survey import polygons


def materials(m, p):
    # field, second course, lane, metal return, inset, status light
    return {
        "capitol_civic": (ASHLAR, m.stone, m.slate, m.brass, m.timber, m.warm),
        "neon_underworld": (m.slip, m.slate, m.steel, m.bronze, m.cobalt, m.rose),
        "grand_starport": (m.slate, m.deck, m.steel, m.bronze, m.timber, m.white),
        "east_foundry": (CONCRETE, m.weathered, m.graphite, m.orange, m.oxide, m.amber),
        "hillside_oldtown": (m.sand, ASHLAR, m.stone, m.bronze, m.wood, m.warm),
        "midtown_residential": (m.stone, m.slate, m.deck, m.brass, m.wood, m.jade),
        "maritime_harbor": (m.stone, m.steel, SHALE, m.bronze, m.woodgrain, m.warm),
    }[p.zone]


def lay(m, g, z, mat):
    """A minimum altitude on clipped stone avoids UV and vertex collapse."""
    if g.is_empty:
        return
    faces = triangulate(s.set_precision(g, 0.005))
    if not len(faces):
        return
    edge = np.roll(faces, -1, axis=1) - faces
    a, b = edge[:, 0], edge[:, 1]
    high = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
    fit = high > 0.0055 * np.linalg.norm(edge, axis=2).max(1)
    for v in faces[fit]:
        m.face([(x, y, z) for x, y in v], mat)


def band(g, left, right):
    return g.buffer(-left, quad_segs=2).difference(g.buffer(-right, quad_segs=2))


def _stone(x, y, w, d, a):
    """Cut corners, with a clipped inspection edge on one side."""
    return s.Polygon(
        [
            (x + a, y),
            (x + w - a, y),
            (x + w, y + a),
            (x + w, y + d - a),
            (x + w - a, y + d),
            (x + a, y + d),
            (x, y + d - a),
            (x, y + a),
        ]
    )


def field(m, bay, g, mat):
    """Stagger wide sill stones. Lay each row in the first tower's frame."""
    if g.is_empty:
        return
    p = bay.profile
    x0, y0, x1, y1 = g.bounds
    w = 3.24 + 1.477 * p.wealth + 0.641 * p.industry
    d = 1.814 + 1.146 * p.wealth + 0.346 * p.wear
    dist = 0.028 + 0.019 * p.wear
    cut = 0.057 + 0.117 * p.industry
    phase = wards.unit("masonry", bay.bid) * w
    layout = wards.unit("shift", bay.bid)
    groups = [[], []]
    # Leave a darker continuous undercourse in the joints, never bare sky.
    lay(m, g, 0.007, m.graphite)
    for j in range(int(y0 // d), ceil(y1 / d)):
        base = phase - (j % 2) * w * (0.5 if layout < 0.6 else 0)
        for i in range(int((x0 - base) // w), ceil((x1 - base) / w)):
            stone = _stone(base + i * w, j * d, w - dist, d - dist, cut)
            if not g.intersects(stone):
                continue
            colored = wards.unit("second coat", bay.bid, i, j) < 0.09 + 0.17 * p.wear
            groups[int(colored)].append(
                stone if g.contains(stone) else stone.intersection(g)
            )
    # The open joints keep adjacent polygons disjoint.
    for mat, stones in zip(mat[:2], groups, strict=True):
        if stones:
            parts = s.get_parts(stones)
            faces = parts[(s.get_type_id(parts) == 3) & (s.area(parts) > 0.06)]
            lay(m, s.multipolygons(faces), 0.013, mat)


def threshold(m, pose, r, mat):
    """One continuous turned profile, including the inset compass and wear ring."""
    g = m.moved(pose[0], pose[1])
    # Give the polished and enamel arcs a common edge at every step. Thin
    # stacked discs shimmer on approach, especially from a moving ship.
    n = 64
    profile = (
        (0.104, 0.026, mat[5]),
        (0.19, 0.025, m.darkport),
        (0.235, 0.027, mat[3]),
        (0.279, 0.024, mat[3]),
        (0.511, 0.023, m.graphite),
        (0.553, 0.022, m.black),
        (0.646, 0.022, mat[4]),
        (0.817, 0.024, mat[2]),
        (0.848, 0.021, m.tire),
        (0.886, 0.021, m.graphite),
        (0.92, 0.023, mat[3]),
        (0.964, 0.023, mat[3]),
        (1.0, 0.012, m.tire),
    )
    angles = [(i - 0.5) * 2 * pi / n for i in range(n)]
    previous = []
    for step, (size, z, coat) in enumerate(profile):
        ring = [(r * size * cos(a), r * size * sin(a), z) for a in angles]
        for i in range(n):
            k = (i + 1) % n
            metal = coat
            if step in (4, 5, 6, 7) and i % 16 == 0:
                metal = mat[3]
            elif step == 7 and i % 4 == 0:
                metal = m.bronze
            elif step == 9 and i % 16 in (0, 1, 15):
                metal = mat[5]
            elif step == 11 and i % 8 == 4:
                metal = m.tire
            if previous:
                g.face((previous[i], ring[i], ring[k], previous[k]), metal)
            else:
                g.face(((0.0, 0.0, z), ring[i], ring[k]), metal)
        previous = ring


def stripe(m, g, step, w, coat, datum, axis=0.0):
    if g.is_empty:
        return
    frame = Axis(0, 0, axis)
    a = frame.local_geometry(g)
    x0, y0, x1, y1 = a.bounds
    at = np.arange(int(x0 // step) * step, x1 + w, step)
    strips = s.multipolygons(s.box(at, y0 - 0.1, at + w, y1 + 0.1))
    lay(m, frame.global_geometry(a.intersection(strips)), datum, coat)


def approach(m, p, route, mat):
    if route.is_empty:
        return
    lay(m, route, 0.009, m.graphite)
    body = route.buffer(-0.226, quad_segs=2)
    lay(m, body, 0.014, mat[2])
    lay(m, band(route, 0.064, 0.141), 0.017, mat[3])
    channel = body.buffer(-0.245, quad_segs=2)
    lay(m, body.difference(channel.buffer(0.17, quad_segs=2)), 0.019, m.tire)
    stripe(m, channel, 2.48, 0.042, m.graphite, 0.019)
    stripe(m, channel, 3.68, 0.038, m.graphite, 0.021, 90.0)
    for mark in p.anchors:
        v = m.moved(
            *p.axis.local_geometry(s.Point(mark.x, mark.y)).coords[0],
            0.0,
            mark.angle - p.axis.angle,
        )
        for i in (-1, 1):
            q = v.moved(0.0, i * 0.918)
            q.box(0, 0, 0.018, 0.812, 0.162, 0.008, m.darkport, cut=0.058)
            q.box(-0.026, 0, 0.022, 0.535, 0.066, 0.007, mat[3], cut=0.026)
            for t in (-1, 1):
                q.box(0.321 * t, 0, 0.022, 0.057, 0.078, 0.007, mat[5], cut=0.018)


def decorate(root, p):
    mat = materials(root, p)
    m = root.moved(yaw=p.axis.angle)
    path, porch, gardens, grates = [
        p.axis.local_geometry(q) for q in (p.path, p.porches, p.garden, p.drains)
    ]
    rest = polygons(
        p.axis.local_geometry(p.surface).difference(
            s.union_all([path, porch, gardens, grates])
        ),
        0.032,
    )
    s.prepare(rest)
    field(m, p, rest, mat)
    approach(m, p, path, mat)
    lay(m, porch, 0.009, mat[0])
    lay(m, band(porch, 0.045, 0.228), 0.016, m.graphite)
    lay(m, band(porch, 0.102, 0.16), 0.022, mat[3])
    for x, y, r in p.circles:
        v = p.axis.local_geometry(s.Point(x, y))
        threshold(m, v.coords[0], r, mat)
    lay(m, gardens, 0.009, mat[4])
    lay(m, band(gardens, 0.044, 0.157), 0.016, mat[3])
    stripe(m, gardens.buffer(-0.202), 0.258, 0.022, m.graphite, 0.016, 90.0)
    lay(m, grates, 0.009, GRATE)
    lay(m, band(grates, 0.045, 0.198), 0.016, mat[3])
    stripe(m, grates.buffer(-0.236), 1.66, 0.08, m.darkport, 0.015)
