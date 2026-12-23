"""Set out work, public uses and traffic on a previously blank outdoor deck."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field, replace
from math import atan2, ceil, degrees, dist

import shapely as s

from ...quarters.wards import unit
from ...urban_blocks.plans import Axis, union
from .. import drydock, grounds, squares, street_trade, streetscape
from ..promenade import Lane, offset, parts
from .access import Passage
from . import cafe


@dataclass(frozen=True)
class Machine:
    role: str
    axis: Axis
    base: object
    apron: object
    height: float

    @property
    def key(self):
        return "ub49_drydock_" + self.role

    @property
    def builder(self):
        return drydock.BUILDERS[self.role]


@dataclass
class Yard:
    bank: grounds.Bank
    passage: Passage
    mood: street_trade.Character
    items: list[Machine] = field(default_factory=list)
    cafes: list[cafe.Cafe] = field(default_factory=list)
    islands: list[grounds.Bank] = field(default_factory=list)
    details: list[streetscape.Detail] = field(default_factory=list)
    stands: list[squares.Stand] = field(default_factory=list)

    @property
    def industrial(self):
        return self.mood.family in ("freight", "foundry")

    @property
    def lanes(self):
        return self.passage.lanes


@dataclass(frozen=True)
class Bay:
    seed: tuple
    road: Lane
    axis: Axis


def _frames(yard):
    """Survey both sides of each straight stretch in the service street."""
    for j, road in enumerate(yard.passage.lanes):
        for k, (a, b) in enumerate(zip(road.path, road.path[1:])):
            length = dist(a, b)
            if length < 3.9:
                continue
            for side, (p, q) in enumerate(((a, b), (b, a))):
                direction = degrees(atan2(q[1] - p[1], q[0] - p[0]))
                frame = Axis(*p, direction)
                count = ceil((length - 1.4) / 1.67)
                for n in range(count):
                    key = (yard.bank.seed, j, k, side, n)
                    x = 0.7 + (length - 1.4) * (n + 0.29 + 0.42 * unit(key, "parcel")) / count
                    yield Bay(key, road, frame.subframe(x, 0.0))


def _machine(yard, bays, clear, air, occupied, name):
    """Fit the complete hoist and its work apron before the tool benches."""
    width, depth, height = drydock.SIZES[name]
    level = 0.148 if name == "rotor" else 0.105
    airspace = air[8.8 if height > 5.0 else 4.5]
    w = width * 0.5 + 0.39
    d = depth * 0.5 + 0.4
    fits = []
    for bay in bays:
        start = max(bay.road.width * 0.48 + 0.23, 1.94)
        a = bay.axis.subframe(0.0, start + d)
        if not s.contains_xy(clear, a.x, a.y):
            continue
        pad = a.box(-w, -d, w, d)
        if not clear.covers(pad) or not airspace.covers(pad):
            continue
        apron = a.box(-w - 0.18, -d - 1.14, w + 0.18, d + 0.16)
        if any(p.dwithin(apron, 0.33) for p in occupied):
            continue
        # The first turbine wants to be visible on approach. Put the
        # loose blades and coolant unit within carrying distance of it.
        focus = [p.axis.xy(0.0, -2.0) for p in yard.items] or yard.passage.gates
        score = min(dist((a.x, a.y), p) for p in focus)
        score += unit(bay.seed, "alignment") * 4.8
        if name == "vanebench" and yard.items:
            score += 0.073 * abs((yard.items[0].axis.angle - a.angle + 180.0) % 360.0 - 180.0)
        fits.append((score, Machine(name, a, pad, apron, level)))
    if fits:
        item = min(fits, key=lambda f: f[0])[1]
        yard.items.append(item)
        occupied.append(item.apron)


def _stall(yard, bays, clear, air, occupied, role):
    key = "ub49_square_" + role
    size = squares.SIZES[key]
    for bay in bays:
        start = max(bay.road.width * 0.5 + 0.53, 2.59) + 0.58 * unit(bay.seed, "reach")
        a = bay.axis.subframe(0.0, start + size.depth * 0.5)
        if not s.contains_xy(clear, a.x, a.y):
            continue
        stand = size.place(key, a)
        if not clear.covers(stand.base):
            continue
        envelope = stand.canopy.union(stand.queue)
        if not air[6.8].covers(envelope) or not yard.bank.base.covers(envelope):
            continue
        if any(p.dwithin(envelope, 0.39) for p in occupied):
            continue
        if any(p.base.dwithin(stand.base, 13.7) for p in yard.stands):
            continue
        yard.stands.append(stand)
        occupied.append(envelope)
        return


def _parts(bank, area, seed, role):
    """Retain full bearing underneath a new bed and round off any shards."""
    if area.is_empty or area.area < 6.0:
        return
    formed = grounds.shape(area, 0.94)
    for i, poly in enumerate(sorted(parts(formed), key=lambda p: (-p.area, p.bounds))):
        if poly.area < 6.8:
            continue
        center, radius = grounds.inscribed(poly)
        water = role == "pool" and radius >= 2.06 and 35.0 < poly.area < 235.0
        yield replace(
            bank,
            base=poly,
            role="pool" if water else "green",
            anchor=center,
            depth=radius,
            label=f"{bank.label}-bed{i}",
            seed=seed + 41 * i,
        )


def _furniture(yard, bays, floor, clear, occupied):
    mood = yard.mood
    limit = min(48, ceil(yard.bank.base.area / (43.0 + 16.0 * (1.0 - mood.activity))))
    counts = Counter()
    for bay in bays:
        if len(yard.details) >= limit:
            break
        a = bay.axis
        if not s.contains_xy(clear, *a.xy(0.0, 2.72)):
            continue
        if any(p.dwithin(s.Point(a.x, a.y), 2.19) for p in occupied):
            continue
        service = yard.industrial and unit(bay.seed, "trade") < 0.78
        cafe = mood.family in ("night", "market", "promenade") or any(
            st.base.dwithin(s.Point(a.x, a.y), 9.0) for st in yard.stands if st.key.endswith("_tea")
        )
        options = street_trade.menu(mood, bay.seed, back=service, cafe=cafe, square=True)
        for role in options[:6]:
            if role in ("shrine", "sculpture") and counts[role]:
                continue
            if role in ("recycler", "bollard", "service", "pails") and counts[role] >= max(2, limit // 8):
                continue
            piece = streetscape._place(a, bay.road, role, bay.seed, mood, floor, clear, occupied)
            if piece:
                occupied.append(piece.space)
                counts[piece.role] += 1
                yard.details.append(piece)
                break


def fit(bank, passage, air, mood):
    yard = Yard(bank, passage, mood)
    busy = union(lane.line.buffer(max(1.32, lane.width * 0.43), quad_segs=6) for lane in passage.lanes)
    floor_area = s.set_precision(bank.base, 0.0).intersection(s.set_precision(air[4.5], 0.0))
    floor_area = offset(floor_area, -0.13, 4)
    clear = floor_area.difference(s.set_precision(busy, 0.0))
    s.prepare(floor_area)
    s.prepare(clear)
    bays = sorted(_frames(yard), key=lambda q: unit(q.seed, "facing"))
    occupied = []
    if yard.industrial:
        for role in ("rotor", "vanebench", "compressor"):
            _machine(yard, bays, clear, air, occupied, role)
        if bank.base.area > 1600.0:
            _machine(yard, bays, clear, air, occupied, "vanebench")
        stalls = ("hoist", "tea", "hoist")
    elif mood.family in ("market", "night"):
        stalls = ("tea", "produce", "produce", "tea", "produce", "tea")
    elif mood.family == "residential":
        stalls = ("tea", "produce", "tea")
    else:
        stalls = ("orrery", "tea", "produce", "tea")
    if not yard.industrial and bank.base.area > 460.0:
        cafe.settle(yard, bays, clear, air, occupied)
    for role in stalls[: max(1, ceil(bank.base.area / 777.0)) - len(yard.cafes)]:
        _stall(yard, bays, clear, air, occupied, role)
    _furniture(yard, bays, floor_area, clear, occupied)
    # Leave access to demountable equipment and all sides of the customer
    # queue. Drained garden strips are planted by the common nursery.
    reserve = union([*(lane.pavement for lane in passage.lanes), *occupied])
    remaining = bank.base.difference(offset(reserve, 0.52 if yard.industrial else 0.32))
    role = "pool" if mood.family in ("business", "promenade") and mood.wealth > 0.45 else "green"
    yard.islands.extend(_parts(bank, remaining, bank.seed + 179, role))
    return yard
