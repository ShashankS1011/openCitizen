"""Use the ground-floor lease map and the final outdoor reservations.

An arcade beam is centred on a wall. The tenant's frame sits 252 mm
behind it. All loads below are referenced to the beam, not to an
assumed footprint or to an open street centreline.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from math import dist, hypot

import shapely as s

from ...urban_blocks.plans import Face, Let
from ...urban_blocks.sections import catalogue
from .. import courtyard, planting, street_trade
from ..formation import LIFT

# The top of a shade cape is at 3.814 m. Stay below the soffit at
# 4.32 m and start each drop in front of the cape's furthest edge.
HEAD = 4.05
RESERVE = 0.32
HEIGHT = 4.24


@dataclass(frozen=True)
class Shop:
    tenant: Let
    beam: Face
    x: float
    width: float
    door: float | None
    reach: float

    @property
    def key(self):
        return self.tenant.key[5:]

    @property
    def axis(self):
        return self.beam.axis.subframe(self.x, 0.0)


@dataclass(frozen=True)
class Hook:
    shop: Shop
    offset: float
    reach: float

    @cached_property
    def axis(self):
        return self.shop.axis.subframe(self.offset, 0.0)

    @cached_property
    def eye(self):
        return self.axis.xy(0.0, -self.reach)

    @cached_property
    def arm(self):
        return self.axis.box(-0.17, -self.reach - 0.12, 0.17, -0.264)

    def faces(self, other):
        c, u = self.axis.rotation
        x, y = self.eye
        X, Y = other.eye
        return (X - x) * u - (Y - y) * c > 0.72 * hypot(X - x, Y - y)


@dataclass(frozen=True)
class Span:
    a: Hook
    b: Hook
    mood: street_trade.Character
    seed: int

    @property
    def local(self):
        return self.a.shop == self.b.shop

    @property
    def length(self):
        return dist(self.a.eye, self.b.eye)

    @cached_property
    def line(self):
        return s.LineString((self.a.eye, self.b.eye))

    @cached_property
    def drop(self):
        return self.line.buffer(RESERVE, quad_segs=6)

    @cached_property
    def envelope(self):
        return s.union_all((self.drop, self.a.arm, self.b.arm))


def shops(town):
    """Confirm the back of each wall bracket actually lands on spines.arcade."""
    walls = [q for q in town.walls if not q.level and q.purpose == "arcade"]
    capes = {}
    for q in town.attachments:
        if q.level or q.role != "awning":
            continue
        item = catalogue()[q.key]
        capes[q.axis] = (0.252 + item["bounds_min"][1]) if item["bounds_max"][2] < 3.87 else -100.0
    for q, w, depth, x in town.fronts:
        if q.level or q.role != "booth" or not q.key.startswith(("tn50_", "nl41_")):
            continue
        if capes.get(q.axis, 0.0) < -5.0:
            continue
        for face in walls:
            a = face.axis
            if q.plot != face.plot or abs((a.angle - q.axis.angle + 180.0) % 360.0 - 180.0) > 0.01:
                continue
            c, u = a.rotation
            dx, dy = q.axis.x - a.x, q.axis.y - a.y
            if abs(-u * dx + c * dy - 0.252) > 0.002:
                continue
            offset = c * dx + u * dy
            if abs(offset) + 0.5 * w > face.length * 0.5 + 0.001:
                continue
            yield Shop(q, face, offset, w, x, max(0.92, -capes.get(q.axis, 0.0) + 0.413))
            break


def obstacles(out):
    """Other occupants of the strip between eye level and the first floor."""
    g = out.ground
    yield g.street_wall
    for wing in g.block.wings:
        for stair in wing.flights:
            yield stair.recess
        for bay in wing.passages:
            yield bay.core.buffer(0.32)
    for q in out.town.attachments:
        if q.level:
            continue
        if q.role == "ceiling":
            yield q.axis.box(-1.862, -1.21, 1.862, 1.21)
        if q.role == "machine":
            yield q.axis.box(-1.12, -0.63, 1.12, 0.15)
    for roof in out.shelters:
        yield roof.reserve
    for k, a, _ in planting.plant(out):
        if k == planting.LINDEN:
            yield s.Point(a.x, a.y).buffer(3.11)
    for item in (*out.stands, *out.cafes):
        yield item.canopy
    for item in (*out.machines, *out.details):
        yield item.base
    for _, _, foot in out.seats:
        yield foot
    for key, axis, level in out.equipment:
        _, x, y, h = courtyard.MODELS[key]
        if level + h > 2.75:
            yield axis.box(-x, -y, x, y)
    if out.perch:
        yield out.perch.base
    for other in out.spans:
        yield other.line.buffer(0.78)


class Air:
    def __init__(self, out):
        self.outer = out.t.space(HEIGHT + LIFT)
        self.walk = out.network
        self.hard = s.STRtree(list(obstacles(out)))
        self.shade = s.STRtree(
            [
                q.axis.box(*b["bounds_min"][:2], *b["bounds_max"][:2])
                for q in out.town.attachments
                if not q.level and q.role == "awning"
                for b in [catalogue()[q.key]]
            ]
        )
        self.wall = s.STRtree([out.ground.street_wall, out.parcel.keep])
        s.prepare(self.outer)
        s.prepare(self.walk)

    def clear(self, shape):
        return (
            self.outer.covers(shape) and not self.hard.query(shape, predicate="dwithin", distance=0.073).size
        )

    def room(self, run):
        return (
            self.walk.intersects(run.line.interpolate(0.5, normalized=True))
            and self.clear(run.drop)
            and not self.shade.query(run.drop, predicate="dwithin", distance=0.042).size
        )

    def close(self, shop):
        # A lone active shop may face a retained building. Give it its own
        # wall return, never a guessed socket on another artist's facade.
        h = shop.width * 0.28
        return any(
            self.wall.query(shop.axis.line(x, -1.1, x, -7.96), predicate="intersects").size
            for x in (0.0, -h, h)
        )


def sockets(shop, seed):
    for side in (-1, 1):
        station = shop.width * 0.5 - 0.45 - 0.39 * seed("shoulder", side)
        if shop.door is not None and abs(shop.door - side * station) < 0.86:
            station = shop.width * 0.5 - 0.36
            if abs(shop.door - side * station) < 0.86:
                continue
        yield Hook(shop, side * station, shop.reach + 0.038 + 0.178 * seed("nose", side))


def plan(out):
    """Opposing stalls get first refusal. Do not turn a street into a canopy."""
    if not out or not out.town.fronts:
        return []
    leases = list(shops(out.town))
    if not leases:
        return []
    air = Air(out)
    points = []
    candidates = []

    def propose(a, b):
        p, q = a.shop, b.shop
        x, y = ((u + v) * 0.5 for u, v in zip(a.eye, b.eye))
        key = ("service lead", p.key, q.key, round(x, 3), round(y, 3))
        mood = street_trade.sample(out.t, x, y)
        pick = out.town.seed_at(*key)
        run = Span(a, b, mood, round(4294967295 * pick))
        if run.local:
            chance = 0.22 + 0.43 * mood.seediness + 0.31 * mood.activity - 0.19 * mood.wealth
            if pick > chance:
                return
            score = 0.8 + 0.5 * pick
        else:
            if run.length < 1.53 or run.length > 10.77:
                return
            score = 3.0 + mood.activity + 0.67 * pick - 0.18 * abs(run.length - 4.4)
            if score < 1.51:
                return
        if air.room(run):
            candidates.append((-score, run))

    for shop in leases:

        def seed(*salt):
            return out.town.seed_at("bearing", shop.key, *shop.tenant.pose(), *salt)

        pair = [h for h in sockets(shop, seed) if air.clear(h.arm)]
        points.extend(pair)
        if len(pair) == 2 and air.close(shop):
            propose(*pair)
    tree = s.STRtree([s.Point(*q.eye) for q in points])
    for i, a in enumerate(points):
        for j in sorted(tree.query(s.Point(*a.eye), predicate="dwithin", distance=10.77)):
            if j <= i:
                continue
            b = points[j]
            c, u = a.axis.rotation
            f, v = b.axis.rotation
            if c * f + u * v > -0.68 or not a.faces(b) or not b.faces(a):
                continue
            propose(a, b)

    result = []
    used = set()
    limit = min(11, max(2, round(len(leases) * 0.32)))
    for _, run in sorted(candidates, key=lambda p: p[0]):
        tenants = (run.a.shop, run.b.shop)
        if any(q in used for q in tenants):
            continue
        spacing = 1.98 if run.local else 2.38
        if any(run.envelope.distance(old.envelope) < spacing for old in result):
            continue
        result.append(run)
        used.update(tenants)
        if len(result) >= limit:
            break
    return result
