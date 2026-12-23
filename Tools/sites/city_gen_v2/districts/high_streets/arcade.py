"""Extend the real elevated walk into the open floor below it."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise
from functools import cache
from math import dist
from hashlib import blake2s
import numpy as np
import shapely as s

from ...quarters.wards import unit
from ...urban_blocks.plans import Axis, PITCH
from ...trades import catalogue as trades
from .. import gallery, deck_pockets, aisle_clearance as ac
from . import routes, service, structure


@dataclass(frozen=True)
class Bay:
    x: float
    side: int
    width: float
    use: str

    @property
    def axis(self):
        return Axis(self.x, 1.36 * self.side, 0.0 if self.side > 0 else 180.0)

    @property
    def body(self):
        return self.axis.box(-0.5 * self.width - 0.049, -0.018, 0.5 * self.width + 0.049, 1.536)


@dataclass(frozen=True)
class Scheme:
    trim: str
    wing: int
    bays: tuple
    crown: bool
    hood: tuple = ()

    def name(self, span):
        code = blake2s(repr(self).encode(), digest_size=5).hexdigest()
        return span.name + "_" + code


def theme(zone):
    if zone in ("midtown_residential", "capitol_civic", "tourist", "embassy"):
        return "jade"
    if zone in ("grand_starport", "transfer", "orbital_port"):
        return "ceramic"
    if zone in ("east_foundry", "machine_works", "crucible"):
        return "forge"
    return "brass"


def kiosk(root, span, side):
    width = span.east if side > 0 else span.west
    # The small landing gets a 62 cm bay window under its own projecting
    # coping. On wide piers keep the door behind the outer support frame.
    x = (6.16 if width == 8 else 5.92) + 3.0
    return root.subframe(side * x, -side * 3.81, 90.0 * side)


def _sites(span, wing):
    west, east = span.edges
    for y in (-1, 1):
        for sign, end in ((-1, -west), (1, east)):
            # Each bay is set between the structural bearings, with an
            # open lateral court beside the stair and a full through lane.
            a = 2.29
            b = min(end - 1.21, 5.80 if wing == -y == sign else 5.70)
            if b - a >= 2.90:
                yield sign * 0.5 * (a + b), y, b - a


def _point(p, z):
    return [round(float(v), 5) for v in (*p, z)]


def _old(entry, z):
    for row in entry["walks"][: entry["stairs"]]:
        for a, b in pairwise(gallery.walkways._points(row)):
            if min(a[2], b[2]) < z + 4.60 and max(a[2], b[2]) > z - 0.49:
                yield s.LineString([a[:2], b[:2]])


def _trade(style, job, side, zone):
    district = dict(
        jade=["luthier", "brocade", "relic", "orrery"],
        ceramic=["courier", "pulse", "relay", "camera"],
        forge=["pressure", "steam", "armature", "relay"],
        brass=["kelp", "camera", "courier", "steam"],
    )[style]
    if zone == "midtown_residential":
        district = ["luthier", "brocade", "pulse"]
    keys = [trades.PREFIX + n for n in district]
    existing = [k for k, _ in job["placements"]]
    return sorted(keys, key=lambda k: (existing.count(k), unit(job["bid"], k, side, "arcade")))


def _add(record, g, label, path):
    track = [record["bid"], g, *np.ravel(path).tolist()]
    if g == 4:
        record["counters"].append([len(record["walks"]), label.split()[0]])
    else:
        record["length"] = round(record["length"] + sum(dist(a, b) for a, b in pairwise(path)), 3)
    record["walks"].append(track)
    record["labels"].append("arcade " + label if g != 4 else label)


def _occupied(corridors, old, shape, lo, hi):
    if next(corridors.contacts([shape], [lo], [hi]), None):
        return True
    if corridors.masks(shape, lo, hi):
        return True
    return lo < hi and any(line.distance(shape) < 0.70 for line in old)


def _inside(record, zone, pose, z, access, room):
    key = room["id"]
    record["placements"].append([key, [pose.x, pose.y, z, pose.angle]])
    record["shops"] += 1
    points = room["routes"][0]["points"]
    a, b = (_point(pose.xy(x, y), z + h) for x, y, h in points)
    x, y, h = points[-1]
    stop = _point(pose.xy(x, y - 0.68), z + h)
    first = len(record["walks"])
    _add(record, 14, key + " entrance", access)
    _add(record, 16, key + " " + room["routes"][0]["role"], [access[-1], a, stop])
    _add(record, 4, key + " at counter", [a, b])
    service.counter(record, zone, pose, z, room, first, first + 1, _add)


@cache
def stock():
    return {r["id"]: r for r in trades.pieces() if r["id"] in trades.OPEN}


def _align(pose):
    return Axis(*_point((pose.x, pose.y), (pose.angle + 180.0) % 360.0 - 180.0))


def _hood(corridors, space, root, span, plate, walls, z):
    """Return over an adjacent level street, up to a measured façade.
    The roof is cantilevered from the new pier, never supported by the old
    frontage or by extra feet dropped onto the busy approach.
    """
    hosts = root.local_geometry(walls)
    candidates = []
    for sign, x in zip((-1, 1), span.edges):
        for y in (0.0, -1.27, 1.27):
            block = s.box(min(x, x + sign * 4.25), y - 1.20, max(x, x + sign * 4.25), y + 1.20)
            if not hosts.intersects(block):
                continue
            run = s.LineString([(x, y - 1.20), (x, y + 1.20)]).distance(hosts.intersection(block))
            if run < 1.15:
                continue
            length = round(min(run - 0.18, 3.91), 2)
            cap = root.subframe(x, y, 0.0 if sign > 0 else 180.0).box(
                -0.42, -1.255, length + 0.092, 1.255
            )
            if not plate.covers(cap):
                continue
            if corridors.masks(cap, z + 3.16, z + 4.48) or space.hit(cap, 3.16, 4.48):
                continue
            candidates.append((abs(y), run, (sign, y, length)))
    return min(candidates)[-1] if candidates else ()


def _leg(district, art, people, plate, walls, sequence):
    points = np.array(sequence)
    if not gallery._clear(plate, walls, points):
        return
    scene = district.scene([ac.Walk(0, 14, points, None)])
    if not ac.assess(scene, art, people, None, points):
        return points


def _returns(district, art, people, job, root, plate, walls, knots, record, lane, entries):
    """Complete one more street to a neighbouring arrival or lobby. Only
    attach to exact points of already reachable, signed old gallery walks.
    """
    old = [w[2:5] for w in record["walks"][: record["stairs"]]]
    proposals = []
    starts = [(lane[-1], 1), (lane[0], -1)]
    starts.extend((e[0], 1 if e[-1] == lane[-1] else -1) for e in entries)
    for n, (end, sign) in enumerate(starts):
        options = sorted((dist(end, q), q) for q in knots if min(dist(v, q) for v in old) > 2.05)
        for d, goal in options[:7]:
            if d > 24.0:
                break
            if d < 1.15 or sign * root.local_geometry(s.Point(goal[:2])).x < 0.4:
                continue
            path = routes._path(district, art, people, plate, walls, end, goal)
            if path is None or len(path) > 4 or s.LineString(path).length > min(1.47 * d, 24.0):
                continue
            proposals.append(
                (
                    s.LineString(path).length + 0.98 * len(path) + (6.0 if n >= 2 else 0.0),
                    path.tolist(),
                    goal,
                )
            )
            break
    if not proposals:
        return
    _, path, k = min(proposals)
    _add(record, 14, "street return", path)
    return deck_pockets._knot(job, k)


def _upper(record, zone):
    # A narrow upstairs passage can serve multiple worktops. Split at the
    # exact exterior knots so each visit refers to its own public meeting.
    start = 1 + record["stairs"]
    public = next(i for i, t in enumerate(record["labels"]) if t.endswith(" upper"))
    route = gallery.walkways._points(record["walks"][public])
    shops = {}
    for key, pose in record["placements"][start : start + 2]:
        if not key.startswith("tn50_"):
            continue
        (one,) = (i for i, w in enumerate(record["walks"]) if w[1] == 16 and key in record["labels"][i])
        shops[tuple(record["walks"][one][2:5])] = (key, pose, one)
    if not shops:
        return
    a = 0
    for i, q in enumerate(route):
        if q not in shops and i + 1 < len(route):
            continue
        line = [record["bid"], 14, *np.ravel(route[a : i + 1]).tolist()]
        if a == 0:
            record["walks"][public] = line
            index = public
        else:
            index = len(record["walks"])
            record["walks"].append(line)
            record["labels"].append(f"high street {record['pair']} upper {a}")
        a = i
        if q in shops:
            key, (x, y, z, angle), one = shops.pop(q)
            service.counter(
                record, zone, Axis(x, y, angle), z, structure.units()[key], index, one, _add
            )
    if shops:
        raise ValueError(("Missing upper arcade door", record["bid"]))


def _access(district, art, people, plate, blocked, pts, q, slot, z):
    # A square bend avoids triangulation pulling a short corner out into
    # the court. The compact elbow gives more room to a neighbouring rail.
    for off in (1.22, 1.63, 2.06, 0.91, 0.782):
        bend = _point(q.xy(3.81, -off), z)
        test = _leg(district, art, people, plate, blocked, [pts[0], bend, slot])
        if test is not None:
            return test
    for start in sorted(pts, key=lambda p: dist(p, slot)):
        access = routes._path(district, art, people, plate, blocked, start, slot)
        if access is not None and s.LineString(access).length < 24.0:
            return access


def _bearings(district, root, bays, q, feet, z):
    points = [(*root.xy(x, y), z) for x, y in feet.values()]
    if q:
        points.extend((*q.xy(x, y), z) for x in (-1.81, 1.81) for y in (0.11, 2.89))
    for b in bays:
        a = root.subframe(b.axis.x, b.axis.y, b.axis.angle)
        points.extend(
            (*a.xy(x, y), z)
            for x in (-b.width * 0.5 + 0.135, b.width * 0.5 - 0.135)
            for y in (0.16, 1.27)
        )
    if not points:
        return []
    scene = district.scene([ac.Walk(0, 14, np.array(points), None)])
    bearings = []
    for x, y, h in points:
        depth, f = scene.ray(np.array((x, y, h + 0.41)), [0.0, 0.0, -1.0], 0.60)
        if f is None or abs(depth - 0.41) > 0.004 or not scene.level[f]:
            return
        bearings.append(_point((x, y), h + 0.41 - depth))
    return bearings


def fit(district, corridors, space, art, people, job, pick, z, plate, walls, record, zone, knots=()):
    root, span = pick.pose, pick.span
    style = theme(zone)
    area = plate.buffer(-0.46)
    old = list(_old(record, z))
    offers = []
    for side in [1] + ([-1] if span.twin else []):
        q = _align(kiosk(root, span, side))
        body = q.box(-2.16, -0.33, 2.16, 3.08)
        if not area.covers(q.box(-2.0, -0.18, 2.0, 3.0)) or walls.intersects(body):
            continue
        if _occupied(corridors, old, body.buffer(0.07), z - 0.49, z + 4.60):
            continue
        if space.hit(body, -0.49, 4.62) or space.hit(q.box(-2.40, -0.49, 2.40, 1.02), 4.30, 4.65):
            continue
        for key in _trade(style, job, side, zone):
            if key not in district.assets.files:
                continue
            room = stock()[key]
            x = room["exits"][0]["point"][0]
            for d in (1.19, 0.97):
                slot = _point(q.xy(x, -d), z)
                if not area.covers(s.Point(slot[:2])):
                    continue
                offers.append((side, q, slot, room))
    for side, q, slot, room in [*offers, (0, None, None, None)]:
        hold = [walls, root.global_geometry(span.lower)]
        if side and span.east != 8:
            hold.append(
                root.subframe(0.0, 0.0, 0.0 if side == 1 else 180.0).box(7.57, -6.30, 8.23, -1.33)
            )
        if side:
            hold.append(q.box(-2.16, -0.33, 2.16, 3.08))
        bays = []
        choices = ["seat", "stall", "service", "screen"]
        candidates = sorted(
            _sites(span, side), key=lambda v: (-v[2], unit(job["bid"], v[:2], "interior"))
        )
        for x, y, w in candidates:
            b = Bay(round(x, 5), y, round(w, 5), choices[len(bays)])
            shape = root.global_geometry(b.body)
            if not _occupied(corridors, old, shape, z - 0.03, z + 4.34):
                bays.append(b)
                hold.append(shape)
        blocked = s.union_all(hold)
        end = 6.58
        xs = sorted([-end, 0.0, end] + [p.x for p in bays if p.use in ("seat", "stall")])
        lane = [_point(root.xy(x, 0.0), z) for x in dict.fromkeys(xs)]
        if _leg(district, art, people, plate, blocked, lane) is None:
            continue
        toes = [r[-3:] for r in record["walks"][: record["stairs"]]]
        entries = []
        for source, goal in zip(toes, (lane[0], lane[-1])):
            path = routes._path(district, art, people, plate, blocked, source, goal)
            if path is not None:
                entries.append(path.tolist())
        if not entries:
            continue
        if side:
            pts = [
                lane[-1 if side > 0 else 0],
                *toes,
                *[r[2:5] for r in record["walks"][: record["stairs"]]],
            ]
            access = _access(district, art, people, plate, blocked, pts, q, slot, z)
            if access is None:
                continue
        # A shop on a small landing bears through the two new jambs
        # instead of sending the original columns through the room.
        feet = {
            i: (side * 7.90, -side * (1.564 if abs(y) < 3.0 else 6.061))
            for i, (x, y) in enumerate(span.pillars)
            if side and span.east != 8 and x * side > 5.0 and y * side < 0
        }
        supports = _bearings(district, root, bays, q, feet, z)
        if supports is None:
            continue
        for i in feet:
            record["bearings"][i] = supports.pop(0)
        if side:
            _inside(record, zone, q, z, access.tolist(), room)
        _add(record, 14, "through", lane)
        for b in bays:
            if b.use in ("seat", "stall"):
                service.at_bay(record, zone, root, z, b, _point(root.xy(b.x, 0.0), z), _add)
        for i, p in enumerate(entries):
            _add(record, 14, "junction " + str(i), p)
        back = _returns(district, art, people, job, root, plate, blocked, knots, record, lane, entries)
        hood = _hood(corridors, space, root, span, plate, walls, z)
        _upper(record, zone)
        cap = root.box(-span.west - 0.63, -2.76, span.east + 0.63, 2.05)
        if span.west == 4:
            cap = root.box(-5.92, -2.76, 5.92, 2.05)
        crown = not corridors.masks(cap, z + PITCH - 0.18, z + PITCH + 4.32) and not space.hit(
            cap, PITCH - 0.18, PITCH + 4.32
        )
        result = Scheme(style, side, tuple(bays), crown, hood)
        record.update(
            arcade=dict(
                wing=side,
                bays=[vars(b) for b in bays],
                trim=style,
                crown=crown,
                access=len(entries),
                hood=hood,
                return_node=back,
                bearings=supports,
            )
        )
        record["placements"][0][0] = record["module"] = result.name(span)
        return result
