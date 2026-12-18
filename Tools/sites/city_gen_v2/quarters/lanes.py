"""Markets along the city's existing physical alley decks.

An alley has two opportunities a loose lot does not: opposing entrances and a
clear overhead span. Place whole groups with a continuous front line. Keep actual
piers, overhangs and merchandise separate from the pedestrian reserve.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from math import atan2, degrees, hypot
import random

import numpy as np
import shapely as s

from .plan import Axis, Parcel
from .survey import chunks


def corridors(site):
    # Each short station forecourt and alley is assigned to one physical terrace.
    rows = list(chunks(site.world, 'alleys'))
    mids = s.points([[(r['p0'][k]+r['p1'][k])/2 for k in (0, 1)] for r in rows])
    j, i = s.STRtree(site.poly).query(mids, predicate='within')
    out = defaultdict(list)
    for n, plot in zip(j, i):
        b = site.blocks[plot]
        a = rows[n]
        x, y, z = a['p0']
        u, v, h = a['p1']
        length = hypot(u-x, v-y)
        if max(abs(z-b['z']), abs(h-b['z'])) > .12 or length < 14.:
            continue
        basis = Axis(x, y, round(degrees(atan2(v-y, u-x)), 5))
        out[b['block_id']].append(Spine(int(n), basis, length, a['width_m'], a['vibe']))
    return out


@dataclass(frozen=True)
class Spine:
    index: int
    axis: Axis
    length: float
    width: float
    style: str


# Dyes, looms and broth bars change out for compact workshops and cable houses
# along the industrial galleries. Weights favour visits, not storage cabinets.
MIX = {
    'neon_market': ('broth', 'optic', 'splice', 'dye', 'dispatch', 'tap'),
    'industrial_catwalk': ('overhaul', 'dispatch', 'splice', 'lung', 'broth', 'ice'),
    'hillside_stone': ('garden', 'dye', 'optic', 'tap', 'broth'),
    'civic_lantern': ('garden', 'broth', 'dye', 'optic', 'dispatch'),
}
PREFERENCE = dict(neon_market=.76, industrial_catwalk=.46, hillside_stone=.28, civic_lantern=.32)


def seating(block, key, stock, spine, side, t, y):
    q = stock[key]
    axis = spine.axis.subframe(t, side*y, 180 if side < 0 else 0)
    length = q['width_m']
    rear = q['bounds_max'][1]
    nose = q['bounds_min'][1]
    centre = (rear+nose)/2
    return Parcel(block.id, key, axis.subframe(0, centre), block.z, length, rear-nose,
                  q['height_m'], dy=-centre, kind='booth', zone=block.zone,
                  address=spine.index, through=q['through'])


def line_segments(free, spine, side, y, depth):
    """Runs with enough depth at *all* five sections, then exact-test the lot later."""
    limit = min(51, spine.length-2.0)
    if limit < 5:
        return
    # Keep a long, continuous run beside the street without having the same market
    # texture repeat over the entire district. Choose start, middle or far end.
    at = 2. + max(0., spine.length-limit-2)*((spine.index * 7) % 9)/8
    count = int((min(spine.length-1.6, at+limit)-at)/.32)
    if count <= 0:
        return
    xs = np.arange(count)*.32 + at
    c, u = spine.axis.rotation
    t = np.linspace(-.2, depth+.04, 5)[:, None]*side + y*side
    valid = s.contains_xy(free, spine.axis.x + c*xs-u*t, spine.axis.y + u*xs + c*t).all(0)
    edges = np.flatnonzero(np.diff(valid, prepend=False, append=False))
    for left, right in zip(edges[::2], edges[1::2]):
        a, b = float(xs[left]), float(xs[right-1])
        if b-a >= 4.06:
            yield a, b


def row(block, stock, lane, side, offset, rng):
    """Vary shop depths while protecting a continuous public frontage."""
    options = [q for q in stock.values() if q['family'] in ('workshop', 'service')]
    line = []
    log = Counter()
    for start, end in line_segments(block.free, lane, side, offset, 1.2):
        while end-start >= 4.:
            types = []
            for q in options:
                if q['width_m'] > end-start:
                    continue
                # Prefer a room that can actually be entered. Leave no unusable
                # interval below one module where other combinations would fit.
                score = rng.uniform(.1, .92)
                if q['family'] == 'workshop':
                    score += 1.33
                if q['id'][5:] in MIX[lane.style]:
                    score += .58
                if 0. <= end-start-q['width_m'] < 1.99:
                    score += .32
                if line and line[-1].key == q['id']:
                    score -= .92
                score -= min(log[q['id']], 3)*.28
                types.append((score, q['id']))
            for _, key in sorted(types, reverse=True):
                w = stock[key]['width_m']
                p = seating(block, key, stock, lane, side, start+w/2, offset)
                if block.admits(p):
                    line.append(p)
                    log[key] += 1
                    start += w+.045
                    break
            else:
                start += .75
    return line


def thresholds(block, lane, offset, rng):
    """Leave room for a gantry on busy alleys before the first shop is accepted.

    A threshold occupies a real break in the building line. Ground posts are
    outside the alley and the beam passes above it. Shop runs stay independent
    on both sides, and the last pass separately verifies every final position.
    """
    if lane.length < 22 or rng.random() > (.86 if lane.style == 'neon_market' else .57):
        return None
    # Start from paired runs rather than sampling an empty cross-country cut.
    sides = []
    for side in (-1, 1):
        for a, b in line_segments(block.free, lane, side, offset, 1.2):
            if b-a >= 14:
                sides.append((a, b, side))
    if not sides:
        return None
    starts = []
    for a, b, side in sides:
        for shift in (6.1, 8.1, 4.1, 12.2, 16.2):
            centre = a + shift + 1.63
            if centre+5.8 > b:
                continue
            bonus = 8*any(lo < centre < hi and s1 != side for lo, hi, s1 in sides)
            starts.append((bonus + .06*(b-a) + rng.random(), centre))
    for _, x in sorted(starts, reverse=True):
        basis = lane.axis.subframe(x, 0)
        for half in (3., 4., 5., 6.):
            if half*2 - .84 < lane.width + .575:
                continue
            front = basis.box(-1.425, -half, 1.425, half)
            if not block.plot.covers(front):
                break
            if (block.hard_tree.query(front, predicate='dwithin', distance=.23).size or
                    block.outlines.query(front, predicate='intersects').size or
                    block.site.protected['civic'].query(front).size):
                break
            a = basis.box(-1.435, -half, 1.435, .43-half)
            b = basis.box(-1.435, half-.43, 1.435, half)
            if not block.free.covers(a) or not block.free.covers(b):
                continue
            return x, basis.box(-1.55, -half-.6, 1.55, half+.6)
    return None


def arrange(block, lanes, stock, dense=False):
    out = []
    for spine in sorted(lanes, key=lambda q: (q.style != 'neon_market', -q.length)):
        rng = random.Random(1741 + spine.index*337)
        market = block.zone == 'neon_underworld'
        if not dense and not market and rng.random() > PREFERENCE[spine.style]:
            continue
        offset = spine.width/2 + .83
        gate = thresholds(block, spine, offset, rng)
        prior = block.free
        if gate:
            block.free = prior.difference(gate[1])
            block.prepare()
        front = row(block, stock, spine, -1, offset, rng)
        back = row(block, stock, spine, 1, offset, rng)
        batch = front + back
        if gate and len(batch) < 3:
            block.free = prior
            block.prepare()
            gate = None
            front = row(block, stock, spine, -1, offset, rng)
            back = row(block, stock, spine, 1, offset, rng)
            batch = front + back
        if not batch:
            continue
        trade = sum(stock[p.key]['family'] == 'workshop' for p in batch)
        if not trade or (len(batch) < 2 and not market):
            block.free = prior
            block.prepare()
            continue
        if gate:
            block.gates[spine.index] = gate[0]
        # Prefer a single busy row over a procession of individual counters.
        block.add(batch, gap=.95)
        block.sections.append(spine)
        out += batch
        if len(out) >= 12:
            break
    return out


def stock(inventory):
    return {a['id']: a for a in inventory['parts']}

