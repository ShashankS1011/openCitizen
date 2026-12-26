"""Furnish the sides of a public square while keeping its pedestrian axes.

The room at a junction is a widening of the route, with visitors arriving
from several directions. First reserve each approach, the existing public
stairs and a central meeting space. Then find serviceable runs facing the
walks. A stall needs both a place to stand and a clear length of counter.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import ceil

import shapely as s

from ..urban_blocks.plans import Axis, union
from . import gardens, pavements, public_art


@dataclass(frozen=True)
class Stand:
    key: str
    axis: Axis
    base: object
    canopy: object
    queue: object

    def stop(self, nav, i):
        # Stop in front of the actual ledge. Taking a route to the centre
        # of the canopy would send the customer through the worktop.
        depth = SIZES[self.key].depth
        point = self.axis.xy(0., -.5*depth - .71)
        return nav.identify(0, point, f"square {i} {self.key}")


@dataclass(frozen=True)
class Size:
    width: float
    depth: float
    roof: float
    overhang: float
    height: float

    def place(self, name, pose):
        w, d = self.width/2, self.depth/2
        return Stand(name, pose, pose.box(-w,-d,w,d),
                     pose.box(-self.roof/2,-d-self.overhang,self.roof/2,d+.45),
                     pose.box(-w,-d-1.62,w,-d))


SIZES = {
    'ub49_square_tea': Size(3.55, 2.13, 5.06, 1.82, 5.35),
    'ub49_square_produce': Size(3.55, 2.13, 5.06, 1.82, 5.35),
    'ub49_square_hoist': Size(3.26, 2.65, 3.86, 1.43, 6.01),
    **dict.fromkeys(sorted(public_art.EXHIBITS), Size(3.85, 3.85, 4.52, .45, 6.24)),
    'ub49_square_kettle': Size(3.55, 2.13, 3.59, .13, 2.77),
}


def order(out):
    profile = out.profile
    climate = out.t.climate
    tea, produce = 'ub49_square_tea', 'ub49_square_produce'
    hoist, orrery = 'ub49_square_hoist', 'ub49_square_orrery'
    if out.town.seed_at('harvest') > .5:
        tea, produce = produce, tea
    if profile == 'yard' or (climate.industry > .72 and profile == 'row'):
        return hoist, produce, hoist, tea
    if profile in ('park', 'plaza', 'water') or climate.wealth > .68:
        return orrery, tea, produce, tea
    return tea, produce, tea, hoist if climate.industry > .5 else orrery


def axes(room, span, key):
    """A sequence of bays on each side of the surveyed gathering space."""
    w, d = span
    # Use the long sides first. Unequal depths stop facing stalls from
    # lining up like a reflection. A change of side opens a second row.
    for i, (yaw, length, reach) in enumerate(((0,w,d),(180,w,d),(90,d,w),(-90,d,w))):
        frame = room.subframe(0., 0., yaw)
        if length < 3. or reach < 3.6:
            continue
        n = max(1, int(length*2/5.65))
        pitch = min(7.4, length*2/n)
        setback = 1.8 + .79*key('square', i)
        for j in range(n):
            offset = (j-.5*(n-1))*pitch
            for u,v in ((0.,0.),(-.95,0.),(.95,0.),(0.,-1.56)):
                yield (i, j), frame.subframe(offset+u, reach-setback+v)


def recessed(floor, walls, distance):
    """Round inside corners in floating point if snapping traps a sliver."""
    try:
        inset = walls.buffer(distance)
        if inset.is_valid:
            return floor.difference(inset)
    except s.errors.GEOSException:
        # A millimetre-wide hole can collapse while the two outlines are
        # being intersected (e.g. the angled arcades on parcel 84).
        pass
    precise = s.set_precision(walls, 0.).buffer(distance)
    cut = s.set_precision(floor, 0.).difference(precise)
    return s.set_precision(cut, s.get_precision(floor))


def allowances(g):
    """Return independent space for ground supports, queuing and high work."""
    out, site = g.block.outside, g.d.site
    # Preserve a generous turning circle in the centre, and wider lanes
    # through a yard. Do not count the entire paved box as a traffic lane.
    protected = [g.d.heart.buffer(min(3.25, .28*min(g.d.span))), site.keep_clear]
    protected.extend(q.space for q in getattr(out,'details',()))
    protected.extend(p.line.buffer(max(1.2, .45*p.width),quad_segs=4) for p in g.street.links)
    protected.extend(p.buffer(1.18) for _,p in g.d.original)
    # These are authored walks beside a fixture, not graph edges that
    # navigate() can detour. Keep the whole seat approach and its endcaps
    # free even if the bench itself would just clear a kiosk.
    protected.extend(s.LineString([p[:2] for p in path]).buffer(1.)
                     for _, path in gardens.promenades(out))
    walls = union([g.high, g.street_wall, g.clear, out.planters, out.spaces, out.shade,
                   *pavements.vestibules(out.town)])
    pavement = recessed(g.estate.intersection(g.block.street.plane), walls, .23)
    sky = recessed(site.space(7.), walls, .49)
    ground = pavement.intersection(g.d.hub).difference(union(protected))
    return ground, pavement, sky


def arrange(g):
    out = g.block.outside
    if g.d.hub.area < 76.:
        return []
    ground, pavement, sky = allowances(g)
    if ground.area < 9. or sky.is_empty:
        return []
    for layer in (ground, pavement, sky):
        s.prepare(layer)
    menu = order(out)
    limit = min(8, ceil(g.d.hub.area/(110. if out.profile in ('plaza','yard') else 146.)))
    accepted, bays = [], set()
    # Do the wide civic or loading equipment first, while all sides are
    # still available. A small bar in the first free bay must not pre-empt
    # the only possible location of a larger piece on the opposite side.
    choices = list(axes(g.d.address, g.d.span, out.town.seed_at))
    for i in range(limit):
        key = menu[i%len(menu)]
        if key.endswith('_orrery') and any(p.key == key for p in accepted):
            key = 'ub49_square_produce'
        picked = False
        for name in dict.fromkeys((key, 'ub49_square_tea')):
            if picked:
                break
            for bay, origin in choices:
                if bay in bays:
                    continue
                item = SIZES[name].place(name,origin)
                if not ground.covers(item.base) or not pavement.covers(item.queue):
                    continue
                if not sky.covers(item.canopy):
                    continue
                if any(item.canopy.distance(p.canopy)<.31 or item.queue.intersects(p.base)
                       or p.queue.intersects(item.base) for p in accepted):
                    continue
                accepted.append(item)
                bays.add(bay)
                picked = True
                break
        if not picked:
            break
    if not accepted:
        return []

    # The gates still agree with one another, but a free-standing stall
    # might isolate a service door. Replan on exactly the same physical
    # obstacles as journeys.document. Keep the largest connected prefix.
    guards = gardens.reserve(out)[0]
    while accepted:
        nav = pavements.navigate(g.block, {0:[*guards, *(q.base for q in accepted)]})
        if not nav.issues and not nav.orphans and len({p.node for p in nav.entrances}) == 1:
            invalid = [i for i, q in enumerate(accepted)
                       if q.stop(nav, i).node != nav.entrances[0].node]
            if not invalid:
                return accepted
            accepted.pop(invalid[-1])
            continue
        accepted.pop()
    return []
