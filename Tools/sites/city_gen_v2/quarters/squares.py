"""Public rooms in gaps between buildings and the elevated railway.

The full-height solver must reserve rail swept volumes to infinity. Here we
check the measured beams, collars and column legs at EACH canopy height.
The deck still belongs to pedestrians. All four approaches stay open.
"""
import random

import numpy as np
import shapely as s

from .network import acceptable
from .plan import Parcel
from .ribbons import strips


def low_space(b, ceiling, foundation=.76):
    # Do not use the compressed rail *spline* as a column map. In addition to
    # it, Overhead includes every housing, fork and brace in the actual art.
    site = b.site
    rails = site.overhead
    obstacles = rails.shapes(site, b.i, ceiling+.44, min_z=-foundation)
    blocked = [s.buffer(obstacles, .82, join_style='mitre', mitre_limit=1.5)]
    blocked.extend(site.protected[k].overlap(b.plot) for k in ('walks','civic','alleys'))
    excluded = s.union_all(np.concatenate(blocked))
    return b.plot.buffer(-1.55, join_style='mitre').difference(excluded).difference(site.terrain[b.i].body)


def fronts(p):
    a, x, y = p.axis, p.width*.5, p.depth*.5
    return s.union_all([
        a.box(-x-2.35, -1.16, x+2.35, 1.16),
        a.box(-1.16, -y-2.35, 1.16, y+2.35),
    ]).difference(p.shape)


def candidates(b, land, group, roll):
    # Hold the original building frontages fixed, including all future doors.
    keep, frames = b.free, b.frames
    widths = sorted({q['width_m'] for q in group})
    depths = sorted({q['depth_m']+.08 for q in group})
    b.free = land
    options = []
    try:
        for line in strips(b, depths, widths[0]+.09, .77, 4):
            for size in sorted(widths, reverse=True):
                assets = [item for item in group if item['width_m'] == size]
                w, d = size, assets[0]['depth_m']
                if w > line.width or d > line.depth:
                    continue
                drift = min(.83, .42 + roll.random()*.46)
                seats = (0, -drift, drift) if line.width-w > 6 else (0,)
                for edge in seats:
                    q = line.seat(w, d, edge, bool(roll.randrange(2)))
                    centre = s.Point(q.x, q.y)
                    distance = b.plot.boundary.distance(centre) - min(w, d)*.5
                    score = (min(distance, 16) + w*2.8 + roll.uniform(0, 5))
                    if b.avenue.intersects(centre):
                        score += 2.5
                    f = 'regatta' if b.zone == 'maritime_harbor' else 'aurora'
                    item = max(assets, key=lambda r: roll.random() + .44*(r['family'] == f))
                    p = Parcel(b.id, item['id'], q, b.z, w, d, item['height_m'],
                               kind='garden', zone=b.zone, through=True)
                    options.append((score, p))
                break
    finally:
        b.free, b.frames = keep, frames
    return sorted(options, key=lambda row: -row[0])


def clear(b, access, p):
    # In addition to the regular front/back check, flood from both side
    # openings. The assembly itself is solid during the independent check,
    # so it cannot be used to prove its own exterior entrances.
    test = b.parcels+[p]
    if not all(acceptable(r, q) for q, r in zip(test, access.test(test))):
        return False
    for side in (-1, 1):
        door = s.Point(*p.axis.xy((p.width*.5+1.02)*side, 0.))
        if not any(access.components[j].covers(door) for j in access.active):
            return False
    return True


def furnish(b, access, stock, extra=()):
    if not stock or not access.entries or b.plot.area < 1100:
        return []
    roll = random.Random(b.id*3251 + 4662)
    civic = b.zone == 'capitol_civic'
    hub = b.id in (729, 35, 113)
    chance = dict(capitol_civic=.93, maritime_harbor=.53, midtown_residential=.72,
                  hillside_oldtown=.51, east_foundry=.23, neon_underworld=.25, grand_starport=.38)
    if not hub and b.plot.area < 10000 and roll.random() > chance[b.zone]:
        return []
    base = [q for p in b.parcels for q in
            (p.path, p.shape.buffer(1.47, join_style='mitre'))]
    base.extend(g.buffer(.55) for g in extra)
    # Leave the centreline open for a view up the central axis.
    if b.id == 729:
        base.append(s.box(31., 411., 49., 627.))
        base.append(s.box(17.35,551.88,60.65,619.13))
    cut = s.union_all(base)
    count = 1 + int(b.plot.area>9650) + (2 if b.plot.area>22000 else 0)
    if b.id == 729:
        count = 7
    accepted = []
    apron = access.open
    for h in (9.7, 7.38, 5.12):
        group = [r for r in stock if r['height_m'] <= h]
        if not group:
            continue
        left = low_space(b, h).difference(cut)
        if left.area < 70 or left.buffer(-3.95).is_empty:
            # Only a rail crossing could free up another plot at a lower height.
            if not b.site.protected['rail'].query(b.plot).size:
                break
            continue
        s.prepare(left)
        for _, p in candidates(b, left, group, roll):
            if not left.covers(p.shape) or cut.intersects(p.shape):
                continue
            rect = fronts(p)
            if not apron.covers(rect) or rect.intersects(cut):
                continue
            if not clear(b, access, p):
                continue
            accepted.append(p)
            b.add([p], gap=1.48)
            cut = cut.union(p.shape.buffer(9.5 if civic else 15.5, join_style='mitre'))
            if len(accepted) >= count:
                return accepted
        if not b.site.protected['rail'].query(b.plot).size:
            break
    return accepted
