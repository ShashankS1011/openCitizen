"""Trace pedestrian circuits on the built pavement rather than road axes."""

from __future__ import annotations

import math
import numpy as np
from scipy.spatial import cKDTree

from .geom2d import OBB2D
from .street_surface import lerp
from .surface_validation import surface_delta, tiles


def _footprint(a, b, half):
    angle = math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))
    return OBB2D.create((a[0]+b[0])*.5, (a[1]+b[1])*.5,
                        math.dist(a[:2], b[:2])*.5+half, half, angle)


def _occlusion(a, b, box, radius):
    """Clip a segment to an oriented obstacle inflated by shoulder radius."""
    x, y = a[0]-box.cx, a[1]-box.cy
    dx, dy = b[0]-a[0], b[1]-a[1]
    first, last = 0., 1.
    for u, v, reach in ((box.ux, box.uy, box.hx+radius), (box.vx, box.vy, box.hy+radius)):
        start, speed = x*u+y*v, dx*u+dy*v
        if abs(speed) < 1.e-7:
            if abs(start) > reach:
                return None
            continue
        p, q = (-reach-start)/speed, (reach-start)/speed
        first = max(first, min(p, q))
        last = min(last, max(p, q))
        if first >= last:
            return None
    return first, last


def clear_intervals(scene, a, b, radius=.59, ignore=None):
    """Yield the open parts of a sidewalk, omitting benches and kiosks."""
    blocked = []
    for box in scene.intersecting_items(_footprint(a, b, radius*1.45)):
        floor, roof, row = box.meta
        if row == ignore or roof < min(a[2], b[2]) + .20 or floor > max(a[2], b[2]) + 2.:
            continue
        interval = _occlusion(a, b, box, radius)
        if interval is not None:
            blocked.append(interval)
    cursor = 0.
    for start, end in sorted(blocked):
        if start > cursor:
            yield cursor, start
        cursor = max(cursor, end)
    if cursor < 1.:
        yield cursor, 1.


def add_street_obstacles(geometry, scene):
    for chunk in geometry["chunks"]:
        for m in chunk.get("markers", []):
            x, y, z = m["base"]
            scene.add(OBB2D.create(x, y, .84, .21, m["yaw_deg"], tag="sign", meta=(z, z+2., -1)))
        for rail in chunk["rail_splines"]:
            for q in rail["points"][:-1]:
                if len(q) >= 8 and q[7]:
                    angle = math.degrees(math.atan2(q[6], q[5]))
                    scene.add(OBB2D.create(*q[:2], 1.1, 1.32, angle, tag="pier", meta=(q[3]-3.5, q[2], -1)))


def _blocks(roads):
    source = {arm.start[1]: arm for arm in roads.edges.values()}
    while source:
        origin = next(iter(source))
        next_corner = origin
        path = []
        while next_corner in source:
            arm = source.pop(next_corner)
            path.append(arm)
            next_corner = arm.end[1]
        if len(path) >= 3 and next_corner == origin:
            yield path


def _corridors(edges, scene, band):
    pieces = []
    for arm in edges:
        a = lerp(arm.curb(0), arm.outside(0), band)
        b = lerp(arm.curb(1), arm.outside(1), band)
        if math.dist(a, b) < .5:
            continue
        for start, end in clear_intervals(scene, a, b):
            p = tuple(round(x, 3) for x in lerp(a, b, start))
            q = tuple(round(x, 3) for x in lerp(a, b, end))
            if math.dist(p, q) <= .5:
                continue
            if pieces and math.dist(pieces[-1][-1], p) < .05:
                pieces[-1].append(q)
            else:
                pieces.append([p, q])
    if len(pieces) > 1 and math.dist(pieces[-1][-1], pieces[0][0]) < .05:
        pieces[0] = pieces.pop()[:-1] + pieces[0]
    return pieces


def rank(paths):
    def score(path):
        length = sum(math.dist(a,b) for a, b in zip(path, path[1:]))
        return min(length, 115.) + min(6, len(path))*2.
    return sorted(paths, key=score, reverse=True)


def sidewalk_walks(site, geometry, roads, scene):
    """At most one circuit per block, favouring busy interchanges.

    At a blocked corner a pedestrian turns around on the same pavement.
    Probe the length of the chosen line against the exported tile faces,
    so a station cut or raised ramp can also interrupt a walk.
    """
    add_street_obstacles(geometry, scene)
    stations = cKDTree([hub["xy"] for hub in site["hubs"]])
    routes = []
    probes = []
    for block, edges in enumerate(_blocks(roads)):
        distance = stations.query(edges[0].a[:2])[0]
        if distance > 350. and block % 3:
            continue
        options = [p for band in (.54, .78, .27) for p in _corridors(edges, scene, band)]
        for line in rank(options)[:2]:
            length = sum(math.dist(a,b) for a,b in zip(line, line[1:]))
            if length < 12.:
                continue
            start = len(probes)
            for a, b in zip(line, line[1:]):
                probes.extend(lerp(a,b,t) for t in np.linspace(0., 1., math.ceil(math.dist(a,b)/.46)+1))
            routes.append((block, line, start, len(probes), distance))
    if not probes:
        return
    samples = np.array(probes)
    delta = surface_delta(samples, tiles(geometry, roads))
    options = {}
    for block, path, start, end, distance in routes:
        # Keep whole spans, including their corner. Paths are usually at
        # most a handful of points, so check them without adding nodes.
        active = []
        cursor = start
        for a, b in zip(path, path[1:]):
            n = math.ceil(math.dist(a,b)/.46)+1
            h = delta[cursor:cursor+n]
            cursor += n
            if max(abs(h)) > .25 or max(abs(np.diff(h))) > .30:
                if len(active) > 1:
                    options.setdefault(block, []).append((active, distance))
                active = []
            else:
                if not active:
                    active.append(a)
                active.append(b)
        if active:
            options.setdefault(block, []).append((active, distance))
        if cursor != end:
            raise ValueError("Unmatched pedestrian probe count")

    chosen = []
    for block, valid in options.items():
        best = rank([line for line, _ in valid])[0]
        length = sum(math.dist(a,b) for a,b in zip(best,best[1:]))
        if length >= 14.:
            chosen.append((block, best, valid[0][1]))
    for block, line, _ in sorted(chosen, key=lambda item: item[2])[:435]:
        if line[0] == line[-1]:
            path = line[:-1]
        else:
            # Return on validated segments. ASpaceSite closes a path by
            # connecting the final point directly to the first.
            if len(line) == 2:
                line = [line[0], tuple(round(x, 3) for x in lerp(*line, .5)), line[1]]
            path = line + line[-2:0:-1]
        if len(path) >= 3:
            yield {"name": f"block_{block}", "closed": True, "points": path}
