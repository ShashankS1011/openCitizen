"""Fit a raised pair over a working, occupied balcony without moving any door."""

from __future__ import annotations

from dataclasses import dataclass
from math import dist
import numpy as np
import shapely as s
from scipy.ndimage import minimum_filter

from ...urban_blocks.plans import Axis, PITCH
from .. import gallery
from .structure import Span

# Full street first, compact overlooks only on terraces with no through fit.
PROFILES = (Span(8, 8), Span(6, 6), Span(4, 4), Span(6, 6, False), Span(4, 4, False))


def _axis(x, y, angle):
    return Axis(round(float(x), 5), round(float(y), 5), round((angle + 180.0) % 360.0 - 180.0, 6))


def _move(axes, shape):
    # The same bearing and stair corners are tested at many orientations.
    q = np.asarray([(a.x, a.y, *a.rotation) for a in axes])
    batch = np.repeat(shape, len(axes))
    xy, i = s.get_coordinates(batch, return_index=True)
    v = q[i, :2] + xy * q[i, 2:3] + xy[:, ::-1] * np.array([-1.0, 1.0]) * q[i, 3:4]
    return s.set_coordinates(batch, v)


def _origins(area, root, span, pitch=0.46):
    """Fast raster broad phase only. Fit back to the exact deck in world space."""
    x, y, u, v = span.footprint.bounds
    w, d = u - x, v - y
    for angle in (0, 90):
        axis = root.subframe(0.0, 0.0, angle)
        shape = axis.local_geometry(area)
        b, c, e, f = shape.bounds
        if e - b < w or f - c < d:
            continue
        xx, yy = np.meshgrid(np.arange(b, e, pitch), np.arange(c, f, pitch))
        cover = s.contains_xy(shape, xx, yy)
        size = (2 * int(0.5 * d / pitch) + 1, 2 * int(0.5 * w / pitch) + 1)
        mask = minimum_filter(cover, size=size, mode="constant", cval=0)
        for sign in (1, -1):
            for a, k in zip(xx[mask], yy[mask]):
                yield _axis(
                    *axis.xy(a - 0.5 * sign * (u + x), k - 0.5 * sign * (v + y)),
                    axis.angle + (180 if sign < 0 else 0),
                )


@dataclass(frozen=True)
class Candidate:
    pose: Axis
    span: Span
    rank: float
    joins: tuple


def _joins(pose, span, knots):
    xy = [pose.xy(*start) for start, end in span.outside]
    near = [sorted((dist(pt, q[:2]), q) for q in knots) for pt in xy]
    if len(near) == 1:
        a, x = near[0][0]
        return a, (x,)
    return min(
        (a + b + abs(a - b) * 0.18, (x, y)) for a, x in near[0] for b, y in near[1] if dist(x, y) >= 4.0
    )


def _moves(corridors, shape, z, lo, hi):
    _, _, g, r = corridors.cuts(np.asarray([shape]), np.array([z + lo]), np.array([z + hi]), True)
    tree = s.STRtree(g)

    def test(poses, volume):
        if not poses or not len(r):
            return poses
        boxes = _move(poses, volume)
        i, j = tree.query(boxes, predicate="dwithin", distance=float(r.max()) + 0.08)
        if not len(i):
            return poses
        blocked = s.dwithin(boxes[i], g[j], r[j] + 0.08)
        accept = np.ones(len(poses), bool)
        accept[i[blocked]] = False
        return [a for a, ok in zip(poses, accept) if ok]

    return test


def locations(plate, built, root, z, corridors, knots, profiles=PROFILES):
    """Reserve the loaded slab, lower flights, space for pedestrians over the
    promenade and each studio's actual height. Keep the rail envelope intact.
    """
    area = plate.buffer(-0.64, quad_segs=4).difference(built.buffer(0.47, quad_segs=4))
    if area.is_empty or max((p.area for p in s.get_parts(area)), default=0.0) < 139.0:
        return
    s.prepare(area)
    footing = _moves(corridors, plate, z, -0.37, 3.92)
    elevated = _moves(corridors, plate, z, 3.03, 7.72)
    allowed = {}
    for span in profiles:
        footprint = span.footprint
        if footprint.bounds not in allowed:
            poses = list(_origins(area, root, span))
            if not poses:
                continue
            good = s.covers(area, _move(poses, footprint))
            for step in span.stairs:
                good &= s.covers(area, _move(poses, step.box(-1.86, -1.22, 0.0, 1.22)))
            poses = [a for a, yes in zip(poses, good) if yes]
            poses = footing(poses, span.lower)
            poses = elevated(poses, s.box(*s.bounds(footprint.buffer(0.26))))
            allowed[footprint.bounds] = poses
        if not allowed[footprint.bounds]:
            continue
        tenancy = _moves(corridors, plate, z, 4.43, PITCH + span.height + 0.08)
        poses = tenancy(allowed[footprint.bounds], span.units)
        if not poses:
            continue
        gaps = s.distance(_move(poses, footprint), area.boundary)
        ranked = []
        for pose, gap in zip(poses, gaps):
            cost, joins = _joins(pose, span, knots)
            score = cost - 2.1 * min(gap, 2.0)
            ranked.append(Candidate(pose, span, round(score, 4), joins))
        yield from sorted(ranked, key=lambda t: t.rank)


def sites(district, jobs, plans, galleries):
    for r in sorted(galleries, key=lambda q: (q["bid"], q["pair"])):
        bid = r["bid"]
        if not r["occupied"] or plans[bid].get("levels", 3) < 3 or r["state"] == "blocked":
            continue
        job = jobs[bid]
        (pose,) = (p for k, p in job["placements"] if k == f"ub49_lot{bid}_walk")
        root = Axis(pose[0], pose[1], pose[3])
        z, sheet, walls = gallery._surface(district, job)
        a, b = r["top"]
        if not a[2] == z == b[2]:
            raise ValueError(("Height mismatch at stair", bid, z, a, b))
        (plate,) = (
            p for p in s.get_parts(sheet) if p.covers(s.Point(a[:2])) and p.covers(s.Point(b[:2]))
        )
        knots = tuple(tuple(p) for p in r["points"])
        if len(knots) > 1 and dist(knots[0], knots[-1]) >= 4.0:
            yield r, job, root, z, plate, walls, knots
