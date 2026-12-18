"""Arcade-fronted urban infill. Generate whole rows and their side passages together."""
from collections import defaultdict
from functools import lru_cache
import math

import shapely as s

from .plan import Parcel
from .ribbons import strips


# Per district, favour a few related trades. These weights affect materials, silhouette
# and the actual rooms. No family labels or tenant names are drawn on a lot in the game.
PREFERRED = {
    'capitol_civic': ('crest', 'cove', 'loom'),
    'east_foundry': ('forge', 'delta', 'keel'),
    'grand_starport': ('delta', 'forge', 'crest'),
    'maritime_harbor': ('keel', 'cove', 'forge'),
    'hillside_oldtown': ('loom', 'keel', 'cove'),
    'midtown_residential': ('loom', 'crest', 'delta'),
    'neon_underworld': ('delta', 'loom', 'forge'),
}
# Keep enough daylight in dry docks and civic plazas. These are caps on the fraction
# of the available area for midrises. Narrower frontage details get a separate pass.
SHARE = dict(capitol_civic=.42, east_foundry=.54, grand_starport=.48, maritime_harbor=.5,
             hillside_oldtown=.53, midtown_residential=.58, neon_underworld=.63)


def organize(inventory):
    by_width = defaultdict(list)
    for asset in inventory['parts']:
        by_width[asset['width_m']].append(asset)
    for w, items in by_width.items():
        assert len({q['depth_m'] for q in items}) == 1
        assert len({q['id'] for q in items}) == len(items)
        assert any(not q['through'] for q in items), (w, items)
    return by_width


@lru_cache(maxsize=None)
def lengths(span, options, count=4):
    """Compositions of this street width. No row exceeds four bays without a cut."""
    if count == 0 or span < min(options):
        return [()]
    return [(w, *rest) for w in options if w <= span
            for rest in lengths(span-w, options, count-1)]


def frontage(block, ribbon, stock):
    # A narrow lot is the normal case. The small upper-storey and shop modules can
    # run along the same setback, creating a shared, continuous covered sidewalk.
    depth = ribbon.depth
    options = tuple(sorted(w for w in stock if stock[w][0]['depth_m'] <= depth))
    if not options or ribbon.width < min(options):
        return None
    span = min(54, math.floor(ribbon.width))
    roll = block.sequence
    best = -1.
    chosen = None
    for widths in lengths(span, options):
        if not widths:
            continue
        dates = [stock[w][0]['depth_m'] for w in widths]
        if max(dates) < depth - 1.1:
            continue
        area = sum(w*d for w, d in zip(widths, dates))
        variety = (len(set(widths))-1)*.025
        repeated = sum(a==b for a,b in zip(widths, widths[1:]))
        score = area * (1 + variety + roll.uniform(0., .065) - .02*repeated)
        if score > best:
            best = score
            chosen = widths
    if chosen:
        return best, chosen


def choose_unit(block, available, axis, w, d, last, frontage_width, profile):
    # Prefer real cross-block passages where there is somewhere to come out to.
    # Preserve the back exit in future passes. Closed rooms can back onto a wall.
    order = []
    # Back-to-back courts carry taller stacks. Set individual thin corners lower
    # so they step down to industrial yards, orbital aprons and the wet docks.
    works = block.zone in ('east_foundry', 'grand_starport')
    urban = block.zone in ('midtown_residential', 'neon_underworld', 'capitol_civic')
    slender = w <= 14 and d <= 6.1
    low = dict(east_foundry=.82, grand_starport=.68, maritime_harbor=.55,
               hillside_oldtown=.52, capitol_civic=.34, midtown_residential=.32,
               neon_underworld=.25)[block.zone]
    isolated = frontage_width < 15.
    if isolated:
        low += .22 if w < 9 else .12
    if block.id == 729 and axis.y < 505:
        low = .94
    if block.id == 35:
        low = .81
    for q in available:
        key = q['id']
        score = block.sequence.uniform(.6, 1.4)
        if q['family'] in PREFERRED[block.zone]:
            score += .32
        if last == q['family']:
            score -= .8
        score -= .32 * min(4, block.addresses[key])
        if q['through']:
            score += .18
        short = q['height_m'] < 20.1
        if slender and short == (profile < low):
            score += 1.28
        if short and q['family'] == ('works' if works else 'hall' if urban else 'yard'):
            score += .26
        if slender and w < 9 and isolated and q['height_m'] > 26.:
            score -= .85
        order.append((score, key, q))
    for _, key, q in sorted(order, reverse=True):
        candidate = Parcel(block.id, key, axis, block.z, w, d, q['height_m'],
                           kind='court', through=q['through'])
        if block.admits(candidate):
            return candidate, q['family']
    return None


def candidate_row(block, ribbon, sizes, stock, frontage):
    """Try both sides, keeping the arcades on one unbroken line."""
    w = sum(sizes)
    sides = [-1, 1] if ribbon.width > w+2 else [0]
    if block.sequence.random() < .5:
        sides.reverse()
    proposals = []
    for edge in sides:
        for reverse in (False, True):
            basis = ribbon.seat(w, .0, edge=edge, reverse=reverse)
            x = -w/2
            front = basis.line(-w*.45, 0, w*.45, 0)
            # A long frontage should face a street, court or lane, even if its rear
            # is the first edge the raster happened to find.
            reach = min(frontage.distance(front), 10)
            proposals.append((reach, basis))
    for _, line in sorted(proposals, key=lambda pair: pair[0]):
        x = -w/2
        bays = []
        last = ''
        profile = block.sequence.random()
        for nth, width in enumerate(sizes):
            d = stock[width][0]['depth_m']
            frame = line.subframe(x+width/2, d/2)
            pitch = (profile + nth*.41) % 1.
            picked = choose_unit(block, stock[width], frame, width, d, last, w, pitch)
            if not picked:
                break
            unit, last = picked
            bays.append(unit)
            x += width
        if len(bays) == len(sizes):
            return bays
    return []


def arrange(block, stock):
    if block.free.area < 49:
        return []
    limit = block.free.area * SHARE[block.zone]
    first = len(block.parcels)
    directions = [block.plot.boundary]
    for key in ('alleys', 'walks'):
        directions.extend(block.site.protected[key].overlap(block.plot))
    if not block.avenue.is_empty:
        directions.append(block.avenue)
    destinations = s.GeometryCollection(directions)
    depths = sorted({q[0]['depth_m'] + .045 for q in stock.values()})
    output = []
    # Prefer stretches with enough depth for a mix of homes and shops. Fill
    # leftover fingers only after the entrances for those stretches are fixed.
    for r in strips(block, depths, min(stock), step=.56, limit=3):
        result = frontage(block, r, stock)
        if result:
            score, sizes = result
            output.append((score, r, sizes))
    consumed = 0
    for score, r, sizes in sorted(output, key=lambda e: -e[0]):
        if consumed >= limit:
            break
        # Fast rejection once another frontage has won this section.
        if not block.free.intersects(r.frame.line(-r.width*.49, 0, r.width*.49, 0)):
            continue
        picked = candidate_row(block, r, sizes, stock, destinations)
        if picked:
            block.add(picked, gap=1.55)
            consumed += sum(p.width*p.depth for p in picked)
    return block.parcels[first:]

