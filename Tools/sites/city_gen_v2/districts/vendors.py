"""Ground-floor trade opportunities and collision checks for activity places.

The public route ends on the customer side of a real worktop. The separate
group 4 hand probe identifies its tenant. Both routes use site metres here,
while the booth, stand and neighbourhood sample use the block's own axes.
"""
from __future__ import annotations

from collections import defaultdict
from math import cos, dist, isfinite, radians, sin

import numpy as np
import shapely as s

from ..nightlane import catalogue as lane
from ..tenants50 import catalogue as tenants
from ..trades import catalogue as trades
from ..urban_blocks.verify.design import sample_floor
from ..urban_blocks.verify.geometry import body_hits
from ..urban_blocks.verify.layout import Walk
from ..urban_blocks.verify.replay import HEIGHT, RADIUS, REACH, SHOE
from . import squares, street_kitchens, street_trade
from .lower_city import merchants as vault_stalls
from .formation import LIFT
from .streetscape import HOURS


BOOTHS = {
    prefix + name: (x, width, reach, floor)
    for prefix, units, floor in (("nl41_", lane.UNITS, lane.CURB),
                                 ("tn50_", tenants.UNITS, tenants.FLOOR),
                                 (trades.PREFIX, trades.UNITS, trades.FLOOR))
    for name, (_, _, x, width, reach) in units.items()
    if x is not None and name != "dispatch"
}
MARKETS = {"ub49_square_tea": "tea", "ub49_square_produce": "produce", "ub49_square_kettle": "tea"}
# The terminal is laid out on the host apron. Only plaza stalls belong to
# MARKETS, whose members all require a square footprint and queue policy.
WORKTOPS = {
    **MARKETS,
    **{vault_stalls.PREFIX + name: name for name in vault_stalls.KINDS},
    "ub49_apron_hall_ticket": "ticket",
    "ub49_apron_hall_tea": "tea",
    "ub49_highwalk_tea": "tea",
    "ub49_foot_foundry_kettle": "tea",
    **street_kitchens.WORKTOPS,
}


def _slot(t, a, floor, use, point, approach, *, reverse=False):
    def site(p):
        return [round(float(c), 5) for c in t.xyz(*a.xy(*p), LIFT + floor)]

    angle = radians(t.axis.angle + a.angle + (180. if reverse else 0.))
    return dict(use=use, point=site(point), approach=site(approach), seat_height=0.,
                facing=[round(-sin(angle), 6), round(cos(angle), 6), 0.])


def _place(t, identifier, kind, key, xy, walk, slots):
    mood = street_trade.sample(t, *xy)
    day, night = HOURS[mood.family]
    # Late kitchens still draw customers after the day market packs up.
    if key in ("nl41_broth", "tn50_dive", "tn50_oven", "tn50_steam", "tn50_pulse",
               "tn50_camera", "ub49_square_tea", "ub49_square_kettle"):
        night = .5 + .5 * night
    elif kind == "produce":
        day, night = .5 + .5 * day, .42 * night
    use = .48 + .52 * mood.activity
    return dict(id=f"{t.bid}/{identifier}", block=t.bid, kind=kind, district=t.district,
                trade=t.climate.trade, wealth=round(mood.wealth, 4), seediness=mood.seediness,
                day=round(use * day, 4), night=round(use * night, 4), walk=walk, slots=slots)


def opportunities(g, walks, labels, counters):
    """Return reservations with zero-based job-local public walk indices."""
    t = g.d.site
    public = defaultdict(list)
    for i, (row, label) in enumerate(zip(walks, labels, strict=True)):
        if len(row) >= 8 and row[0] == t.bid and row[1] == 14:
            public[label].append(i)

    def visit(label, xy):
        # Labels can repeat along one wing and on stacked shop floors.
        end = t.xyz(*xy, LIFT + .034)
        found = [i for i in public[label] if dist(walks[i][-3:], end) < .0001]
        return found[0] if len(found) == 1 else None

    booths = defaultdict(list)
    for item in g.block.town.homes:
        if item.level == 0 and item.role == "booth" and item.key in BOOTHS:
            booths[item.key].append(item)
    places, served = [], set()
    for i, (probe, key) in enumerate(counters):
        if key not in booths or not 0 <= probe < len(walks):
            continue
        row = walks[probe]
        if (len(row) != 8 or row[0] != t.bid or row[1] != 4 or
                labels[probe] != key + " at counter"):
            continue
        x, width, reach, floor = BOOTHS[key]
        found = [item for item in booths[key]
                 if dist(row[2:5], t.xyz(*item.axis.xy(x, -.18), LIFT)) < .0001
                 and dist(row[-3:], t.xyz(*item.axis.xy(x, reach), LIFT)) < .0001]
        if len(found) != 1:
            continue
        item, = found
        a = item.axis
        arrival = (x, reach - .68)
        walk = visit(f"{item.plot} {key} booth", a.xy(*arrival))
        if walk is None or walk in served:
            continue
        served.add(walk)
        customer = (x, reach - .46)
        slots = [_slot(t, a, floor, "customer", customer, arrival)]
        # Step towards the interior side of the aisle, clear of the sill.
        side = 1. if x < 0. else -1.
        if width >= 1.48 and reach >= 2.7:
            q = x + .32 * side
            slots.append(_slot(t, a, floor, "queue", (q, reach - 1.56), (q, reach - 2.01)))
        # The final approach runs across the well, behind the worktop.
        # Four-metre trades have a measured side aisle around a slim till.
        if key in trades.OPEN:
            approach, point = trades.staff(key.removeprefix(trades.PREFIX))[-2:]
            slots.append(_slot(t, a, floor, "staff", point[:2], approach[:2], reverse=True))
        elif key in ("tn50_dive", "tn50_chandler"):
            y = reach + .85
            slots.append(_slot(t, a, floor, "staff", (x, y), (x + .58 * side, y), reverse=True))
        places.append(_place(t, f"counter/{i}", "counter", key, a.xy(*customer), walk, slots))

    for i, stand in enumerate(getattr(g.block.outside, "stands", ())):
        key, a = stand.key, stand.axis
        if key not in MARKETS:
            continue
        front = -.5 * squares.SIZES[key].depth
        arrival = (0., front - .71)
        walk = visit(f"square {i} {key}", a.xy(*arrival))
        if walk is None:
            continue
        customer = (0., front - .47)
        slots = []
        # Keep customers fully within the reserved apron, off the main walk.
        # The rear shelves under the canopy leave no standing staff space.
        for use, point, approach in (("customer", customer, arrival),
                                     ("queue", (.82, front - .93), (1.09, front - 1.245))):
            path = s.LineString([a.xy(*point), a.xy(*approach)])
            if stand.queue.covers(path.buffer(RADIUS)):
                slots.append(_slot(t, a, 0., use, point, approach))
        if slots and slots[0]["use"] == "customer":
            places.append(_place(t, f"stall/{i}", MARKETS[key], key, a.xy(*customer), walk, slots))
    return places


def _number(x):
    return type(x) in (int, float) and isfinite(x)


def _check(place, slot):
    use = slot.get("use")
    if use not in ("seat", "stand", "customer", "queue", "staff"):
        raise ValueError(f"Unknown activity use at {place['id']}")
    for name in ("point", "approach", "facing"):
        v = slot.get(name)
        if not isinstance(v, (list, tuple)) or len(v) != 3 or not all(map(_number, v)):
            raise ValueError(f"Invalid {name} at {place['id']}")
    x, y, z = slot["facing"]
    if z != 0. or abs(x*x + y*y - 1.) > .00001:
        raise ValueError(f"Non-unit horizontal facing at {place['id']}")
    h = slot.get("seat_height")
    if not (_number(h) and (h > 0. if use == "seat" else h == 0.)):
        raise ValueError(f"Invalid seat height at {place['id']}")


def validate(district, places):
    """Replay activity on exported collision triangles. Return one row per defect.

    Seat approaches are standing poses. The actual cushion is inside the seat
    proxy and its surface is verified separately on the furniture kit.
    """
    failures, ids, groups = [], set(), defaultdict(list)
    for p in places:
        if not all(isinstance(p.get(k), str) and p[k] for k in ("id", "kind", "district", "trade")):
            raise ValueError("Missing activity identity")
        if type(p.get("block")) is not int or type(p.get("walk")) is not int or p["walk"] < 0:
            raise ValueError(f"Invalid block or walk at {p['id']}")
        if not all(_number(p.get(k)) and 0. <= p[k] <= 1. for k in ("wealth", "seediness", "day", "night")):
            raise ValueError(f"Invalid neighbourhood or demand at {p['id']}")
        if p["id"] in ids or not p.get("slots"):
            raise ValueError(f"Duplicate or empty activity at {p['id']}")
        ids.add(p["id"])
        for n, slot in enumerate(p["slots"]):
            _check(p, slot)
            for j, other in enumerate(p["slots"][:n]):
                if dist(slot["point"], other["point"]) < 2 * RADIUS:
                    failures.append(dict(id=p["id"], slot=n, use=slot["use"], kind="overlap", other_slot=j))
            groups[p["block"]].append((p, n, slot))

    for group in groups.values():
        paths, queries, hands = [], [], {}
        for i, (p, n, slot) in enumerate(group):
            start = slot["approach"]
            end = start if slot["use"] == "seat" else slot["point"]
            path = np.array([start, end], dtype=float)
            paths.append(path)
            if slot["use"] in ("customer", "staff"):
                # Include the whole reach in the District broad phase, even
                # when a free-standing stall lies outside the body corridor.
                hands[i] = np.asarray(slot["facing"])
                path = np.vstack((path, path[-1] + REACH * hands[i]))
            queries.append(Walk(i, 15, path, None))
        scene = district.scene(queries)
        details = [dict(id=p["id"], slot=n, use=slot["use"]) for p, n, slot in group]
        for i, path in enumerate(paths):
            heights, _, intervals = sample_floor(scene, path)
            # Continuous support matters even on a short approach. Checking
            # its two ends alone misses a gap cut across a pavement joint.
            low, high = intervals[intervals[:, 0].argsort(), :2].T
            gaps = low[1:] > np.maximum.accumulate(high)[:-1] + 1.e-6
            if not np.isfinite(heights).all() or gaps.any():
                failures.append(dict(**details[i], kind="floor"))
            else:
                error = float(abs(heights - path[:, 2]).max())
                if error > .02:
                    failures.append(dict(**details[i], kind="floor", offset_m=round(error, 5)))
                path[:, 2] = heights
            if i in hands:
                d, face = scene.ray(path[-1] + [0., 0., .70], hands[i], REACH)
                kind = group[i][0]["kind"]
                owner = scene.owner(face).key if face is not None else None
                matches = owner in BOOTHS if kind == "counter" else WORKTOPS.get(owner) == kind
                if not matches or d < RADIUS:
                    failures.append(dict(**details[i], kind="reach", owner=owner, distance_m=d))
        hits = {}
        edges = np.asarray(paths) + [0., 0., SHOE]
        for i, face, d in body_hits(scene, edges, RADIUS, HEIGHT, tolerance=0.):
            if i not in hits or d < hits[i][0]:
                hits[i] = d, face
        for i, (d, face) in hits.items():
            failures.append(dict(**details[i], kind="collision", owner=scene.who(face),
                                 penetration_m=round(RADIUS - d, 5)))
    return failures
