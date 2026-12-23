"""Recover short stair and kerb transitions on the exact old walk centreline."""

from __future__ import annotations

import numpy as np
import shapely as s

from ..urban_blocks.verify.design import simplify
from ..urban_blocks.verify.geometry import body_hits
from ..urban_blocks.verify.layout import Walk
from ..urban_blocks.verify.replay import HEIGHT, RADIUS, SHOE, contact, measure
from .crossings_grade import floor_gaps, footprint


def _envelope(level, run, closed):
    """Lowest continuous profile above level with at most 70% grade."""
    for _ in range(2 if closed else 1):
        if closed:
            level[0] = level[-1] = max(level[0], level[-1])
        for z, x in ((level, run), (level[::-1], -run[::-1])):
            bound = .70*x
            z[:] = np.maximum.accumulate(z + bound) - bound


def refit(scene, points, closed):
    """Fit Z only, after the ordinary terrace drape has failed.

    A one-sided grade envelope can hold the foot too high immediately
    below a riser. Bound the fit both ways. The high side must clear the
    player's sphere and the low side must keep the ground in probe range.
    Approval requires continuous floor coverage and full capsule sweeps
    after simplification, even between the gameplay probe stations.
    """
    runs = np.linalg.norm(np.diff(points[:, :2], axis=0), axis=1)
    if not len(runs) or runs.min() < .005:
        return None
    counts = np.ceil(runs/.012).astype(int)
    knots = np.r_[0, np.cumsum(counts)]
    line = np.vstack([*(np.linspace(a, b, n, endpoint=False)
                        for a, b, n in zip(points, points[1:], counts)), points[-1]])
    floor = np.empty(len(line))
    preferred = np.empty(len(line))
    # Scope each sphere query to less than 30 cm of the route. A long
    # flight can share a corridor with thousands of faces on other levels.
    for start in range(0, len(line), 24):
        strip = slice(start, start+24)
        feet = line[strip].copy()
        feet[:, 2] += contact(scene, feet)
        if not np.isfinite(feet).all():
            return None
        floor[strip] = feet[:, 2]
        preferred[strip] = np.maximum(feet[:, 2], footprint(scene, feet))+.014

    # Reserve 10 mm of the 140 mm support band for the 12 mm sample grid.
    ceiling = floor+.130
    preferred = np.minimum(preferred, ceiling)
    # Reuse existing addresses exactly where they still meet the floor.
    # At a resurfaced address use the measured deck, never a new XY point.
    rise = floor[knots]-points[:, 2]
    if rise.min() < -.04 or rise.max() > .34:
        return None
    anchors = np.where(abs(rise) <= .035, points[:, 2], floor[knots])
    ceiling[knots] = preferred[knots] = anchors
    run = np.r_[0., np.cumsum(np.linalg.norm(np.diff(line[:, :2], axis=0), axis=1))]
    _envelope(preferred, run, closed)
    down = -np.minimum(preferred, ceiling)
    _envelope(down, run, closed)
    if not np.allclose(-down[knots], anchors, atol=.00001, rtol=0.):
        return None

    # Each original leg has uniform stations. Never simplify across a turn.
    selected = [i+k for i, j in zip(knots, knots[1:])
                for k in simplify(down[i:j+1], .004)[:-1]]
    selected.append(knots[-1])
    path = line[selected].copy()
    path[:, 2] = -down[selected]
    path = path.round(5)
    path[np.searchsorted(selected, knots), :2] = points[:, :2]
    step = np.diff(path, axis=0)
    if (abs(step[:, 2]) > .74*np.linalg.norm(step[:, :2], axis=1)+.001).any():
        return None
    if next(floor_gaps(scene, path), None) is not None:
        return None
    if measure(scene, [Walk(0, 15, path, None)])['failures']:
        return None
    return path


def around_wall(district, scene, points):
    """Follow the exposed side of a wall on an existing level terrace.

    Some old arcade chords brush the original facade even before cladding.
    Retain every registered XY knot, including the closing one. Only bend a
    blocked leg between its knots and stay within one body width of the tape.
    """
    if np.ptp(points[:, 2]) > .001:
        return None
    rise = contact(scene, points)
    if (not np.isfinite(rise).all() or rise.min() < -.04 or rise.max() > .34
            or np.ptp(points[:, 2] + rise) > .001):
        return None
    anchors = points.copy()
    anchors[:, 2] = round(float((points[:, 2] + rise).max()), 5)
    feet = anchors + [0., 0., SHOE]
    hits = {}
    for i, face, _ in body_hits(scene, list(zip(feet, feet[1:])), RADIUS, HEIGHT, tolerance=0.):
        hits.setdefault(i, []).append(face)
    if not hits:
        return None
    result = [anchors[0]]
    for i, (a, b) in enumerate(zip(anchors, anchors[1:])):
        if i in hits:
            length = np.linalg.norm(b - a)
            if length < .005:
                return None
            axis = (b - a) / length
            flank = np.array([-axis[1], axis[0], 0.])
            wall = scene.tri[hits[i]].reshape(-1, 3) - a
            along, side = wall @ axis, wall @ flank
            # Leave room beyond the tangent for moving shoulders and for
            # the sloping turns in front of the two outside corners.
            edge = RADIUS + .16
            shift = min((side.min() - edge, side.max() + edge),
                        key=lambda d: (abs(d), *(d*flank)))
            if abs(shift) > 2*RADIUS:
                return None
            lead, tail = np.minimum(2*abs(shift), .80*np.array([along.min(), length-along.max()]))
            if min(lead, tail) < abs(shift):
                return None
            result.extend(((a + lead*axis + shift*flank).round(5),
                           (b - tail*axis + shift*flank).round(5)))
        result.append(b)

    # Reload the entire changed corridor. The original broad phase may
    # have excluded a second wall, planter or low canopy along the new line.
    path = np.array(result)
    walk = Walk(0, 15, path, None)
    wider = district.scene([walk])
    if measure(wider, [walk])['failures'] or next(floor_gaps(wider, path), None):
        return None
    feet = path + [0., 0., SHOE]
    if next(body_hits(wider, list(zip(feet, feet[1:])), RADIUS+.08, HEIGHT, tolerance=0.), None):
        return None
    # The entire footprint must be on the same flat deck. A chord over
    # the edge can have a supported centreline and still lose one foot.
    level = wider.tri[wider.level]
    slab = level[np.max(abs(level[:, :, 2] - path[0, 2]), axis=1) < .001]
    if not len(slab) or not s.union_all(s.polygons(slab[:, :, :2])).covers(
            s.LineString(path[:, :2]).buffer(RADIUS)):
        return None
    return path
