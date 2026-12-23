"""The south footway of the road bridge between Crown Quay and East Foundry.

The two abutments meet *different* marked crossings. On the east bank the
riverfront street is lower than the arterial. A short inclined landing fits
between two planters where the pedestrian margins overlap.
"""
from __future__ import annotations

import math
import numpy as np
import shapely as s

from ..urban_blocks.verify.layout import Walk
from ..urban_blocks.verify.replay import contact
from . import crossings as c
from .crossings_repairs import _Trial, _profile

WEST = (87, 0)
EAST = (112, 2)


def _faces(plan, graph):
    """Locate the bridge and the two dropped zebras in the actual street mesh."""
    bridge, = (a for a, _ in plan.strips if a.a[:2] == (1163.09, 730.) and a.b[:2] == (962.76, 730.))
    stations = []
    for shore in (bridge.b, bridge.a):
        arm, stops = next((a, t) for a, t in plan.strips if a.a == shore and a.b[1] < shore[1] and t)
        at = min(stops)
        station = c.lerp(arm.a, arm.b, arm.chainage(arm.curb(at)) / arm.length)
        centre = graph.node(station)
        if centre not in graph.zebra:
            raise ValueError("Missing paired dropped kerbs on the riverfront")
        stations.append(centre)
    # Walk between the two edges of the deck, away from both coping and traffic.
    deck = [c.lerp(bridge.curb(u), bridge.outside(u), .5) for u in (.94, .06)]
    return stations, deck, arm


def _incline(plan, district, lower):
    """Anchor all four corners on the installed pavement, in site metres."""
    upper, = (a for a, _ in plan.strips if a.a[:2] == (1189.35, 686.47) and a.b[:2] == (1184.36, 709.95))
    # Clear of the adjacent planter benches. The top overlaps the high
    # edge by 14 cm. The bottom sits on the wider riverfront footway.
    a, b = (np.array(upper.outside(t)) for t in (0., 1.))
    sill = a + (b-a) * ((706.03-a[1])/(b[1]-a[1]))
    across = .91 * np.array([upper.dx, upper.dy, 0.])
    up = np.array([upper.dy, -upper.dx, 0.])
    low, high = sill - 3.55*up, sill + .14*up
    low[2] = lower.outside((low[1]-lower.outside(0.)[1])/(lower.outside(1.)[1]-lower.outside(0.)[1]))[2]
    quad = np.array([low-across, high-across, high+across, low+across])
    scene = district.scene([Walk(0, c.GROUP, quad, None)])
    gaps = contact(scene, quad)
    if not np.isfinite(gaps).all() or abs(gaps).max() > .035:
        raise ValueError("Unexpected riverfront bearing level")
    quad[:, 2] += gaps + [.009, .034, .034, .009]
    low, high = (quad[0]+quad[3])*.5, (quad[1]+quad[2])*.5
    if not .50 < high[2]-low[2] < .72:
        raise ValueError("Unexpected riverfront street grade")
    ring = [v[:2] for v in (upper.curb(0.), upper.curb(1.), upper.outside(1.), upper.outside(0.))]
    return quad, ring, low, high, low-.62*up, high+.62*up


def link(plan, graph, gates, tree, district, cache, decks, lanes):
    """Return a normal group 18 job with both original entrances unchanged."""
    centres, deck, lower = _faces(plan, graph)
    quad, ring, low, high, toe, head = _incline(plan, district, lower)
    line = [centres[0], *deck, centres[1], toe, low, high, head]
    route = c._Route(WEST, EAST, line, gates, tree, district, cache, decks)
    # Approach the inclined landing end-on. Its sides and the intervening
    # 67 cm street edge are not a pedestrian shortcut.
    ramp = s.Polygon(quad)
    hard = route.hard.union(ramp.buffer(.43))
    available = lanes[c.EDGES[0]].available(route.near, hard)
    controls = [route.first, centres[0][:2], *(p[:2] for p in deck), centres[1][:2],
                toe[:2], head[:2], route.last]
    room = c.containing(available, route.first)
    network = c.Pathways(room, dict(enumerate(controls)))
    path = [p for i in range(5) for p in network.route(i, i+1)[:-1]]
    path.extend([toe[:2], low[:2], high[:2], *network.route(6, 7)])
    pavement = lanes[0.].available(route.near, s.Polygon()).union(s.Polygon(ring)).union(ramp)
    middle = _profile(route, path, s.Polygon(), 0., quad, low, high)
    street = s.LineString(np.vstack([route.a[0], middle, route.b[0]]))
    if not pavement.buffer(.0004).covers(street):
        raise ValueError("Bridge walk outside pavement or marked crossings")
    placed, why = c._validate(_Trial(district, quad), route.a, route.b, middle)
    if why:
        raise ValueError(why)
    return c._record(WEST, EAST, centres[0], placed, 0., 0., centres=centres,
                     apron=dict(ring=ring, ramp=quad.tolist()))
