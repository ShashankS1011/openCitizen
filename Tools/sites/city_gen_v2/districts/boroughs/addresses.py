"""Actual appointments, measured in the same frame as each shop and workbench."""

from __future__ import annotations
from dataclasses import dataclass
from math import cos, sin, radians, dist
from types import SimpleNamespace
import numpy as np

from ...quarters import wards
from .. import street_trade, streetscape, maisonettes, court_gardens, vendors, everyday
from ..terrace_life import seats
from . import modules


@dataclass
class Visit:
    item: object
    place: dict
    paths: list


def _ground(point, offset):
    return (*point, offset)


def _slots(item, offset):
    """Each branch leads from its own approach to the common door or aisle."""
    role = item.role
    if role == "home":
        stem, *paths = maisonettes.PATHS
        # Continue out through the door, past both cheeks of the frame.
        meet = stem.index(maisonettes.TURN)
        for slot, path in zip(maisonettes.SLOTS, paths, strict=True):
            yield (
                slot,
                [
                    *reversed(path),
                    *reversed(stem[:meet]),
                    (0.0, modules.SIZES[role].aisle, offset),
                ],
            )
    elif role == "basin":
        for p, a in zip(court_gardens.SEATS, court_gardens.APPROACHES, strict=True):
            path = [
                (*a, offset),
                (a[0], court_gardens.AISLE[0][1], offset),
                (0.0, court_gardens.AISLE[0][1], offset),
                (0.0, modules.SIZES[role].aisle, offset),
            ]
            slot = dict(
                use="seat",
                point=(*p[:2], offset),
                seat_height=round(p[2] - offset, 5),
                approach=path[0],
                facing=court_gardens.FACING,
            )
            yield slot, path
    elif role == "trade":
        for use, point, approach in [
            ("customer", (0.0, -1.535), (0.0, -1.775)),
            ("queue", (0.82, -1.995), (1.09, -2.425)),
        ]:
            path = [(*approach, offset), (0.0, modules.SIZES[role].aisle, offset)]
            yield (
                dict(
                    use=use,
                    point=(*point, offset),
                    approach=path[0],
                    facing=(0.0, 1.0, 0.0),
                    seat_height=0.0,
                ),
                path,
            )
    elif role == "kitchen":
        from .. import street_kitchens

        for slot, path in zip(
            street_kitchens.SLOTS, street_kitchens.PATHS, strict=True
        ):
            # Outside the counter people stand on the pavement, as at any shop.
            def feet(p):
                return (*p[:2], p[2] or offset)

            yield (
                dict(slot, point=feet(slot["point"]), approach=feet(slot["approach"])),
                [feet(p) for p in reversed(path)],
            )
    elif role in everyday.SLOTS:
        aisle = modules.SIZES[role].aisle
        for use, point, height, approach, yaw, _ in everyday.SLOTS[role]:
            angle = radians(yaw)
            path = [(*approach, offset), (approach[0], aisle, offset)]
            if abs(approach[0]) > 0.01:
                path.append((0.0, aisle, offset))
            slot = dict(
                use=use,
                point=(*point, offset),
                seat_height=round(height - offset, 5) if use == "seat" else 0.0,
                approach=path[0],
                facing=(-sin(angle), cos(angle), 0.0),
            )
            yield slot, path
    elif (use := role.removeprefix("bay_")) in ("bench", "supper", "perch", "coffee"):
        if role == "coffee":
            return  # Only the shaded version has two straight approaches.
        for pt, approach, h, yaw in seats.seats(use):
            angle = radians(yaw)
            # The aisle extends across the full width of this setting.
            path = [
                (*approach, offset),
                (approach[0], modules.SIZES[role].aisle - 0.22, offset),
            ]
            if abs(approach[0]) > 0.01:
                path.append((0.0, path[-1][1], offset))
            slot = dict(
                use="seat",
                point=(*pt, offset),
                seat_height=round(h - offset, 5),
                approach=path[0],
                facing=(sin(angle), -cos(angle), 0.0),
            )
            yield slot, path
    else:
        stand = (0.0, modules.SIZES[role].aisle, offset)
        yield (
            dict(
                use="stand",
                point=stand,
                approach=stand,
                seat_height=0.0,
                facing=(0.0, 1.0, 0.0),
            ),
            [stand],
        )


def _kind(item):
    if item.role == "home":
        return dict(garden="florist", repair="repair", hillside="tailor", port="pilot")[
            item.key.split("_")[-1]
        ]
    if item.role == "trade":
        return vendors.MARKETS[item.key]
    if item.role == "kitchen":
        # The game knows these counters by what they serve.
        style = item.key.removeprefix("ub49_kitchen_")
        return dict(garden="tea", quay="noodle", salvage="noodle").get(style, style)
    if item.role in everyday.SLOTS:
        return everyday.SLOTS[item.role][0][-1]
    return dict(
        basin="garden",
        yard="maintenance",
        quay_reel="maintenance",
        quay_pumps="maintenance",
        statue="sculpture",
    ).get(item.role, item.role.removeprefix("bay_"))


def demand(mood, kind):
    """Two neighbouring businesses needn't share opening hours."""
    day, night = streetscape.HOURS[mood.family]
    if kind in ("coffee", "garden", "florist", "tailor", "pastry", "produce", "browsing"):
        day = max(day, 0.92)
        night *= 0.38 if kind in ("florist", "produce", "pastry") else 0.66
    elif kind in ("tea", "noodle", "night", "supper", "trolley", "perch", "chatting"):
        night = max(night, 0.80 + 0.20 * mood.seediness)
        if kind == "night":
            day *= 0.28
    elif kind in ("maintenance", "salvage", "repair", "haul"):
        day = max(day, 0.76)
        night = min(0.66, 0.28 + 0.56 * mood.industry)
    scale = 0.53 + 0.47 * mood.activity
    return round(day * scale, 4), round(night * scale, 4)


def appointments(zone, bid, items):
    visits = []
    for index, item in enumerate(items):
        if not item.destination:
            continue
        a = item.axis

        def point(p):
            return [round(float(k), 5) for k in (*a.xy(p[0], p[1]), item.z + p[2])]

        def vector(p):
            c, u = a.rotation
            return [
                round(float(v), 6)
                for v in (p[0] * c - p[1] * u, p[0] * u + p[1] * c, 0.0)
            ]

        slots = []
        paths = []
        # The carrier extends 20 mm through the finish into the deck. The
        # authored capsule feet belong to that deck, not the cast inlay.
        for slot, line in _slots(item, -0.020):
            path = np.asarray([*(point(v) for v in line), item.destination], float)
            q = dict(
                slot,
                point=point(slot["point"]),
                approach=point(slot["approach"]),
                facing=vector(slot["facing"]),
            )
            if q["approach"] != list(path[0]) or dist(q["point"], q["approach"]) > 2.5:
                raise ValueError(("Wrong approach", item.key))
            slots.append(q)
            paths.append(path)
        if not slots:
            continue
        climate = wards.local(zone, bid, a.x, a.y)
        mood = street_trade.sample(SimpleNamespace(axis=a, climate=climate))
        kind = _kind(item)
        day, night = demand(mood, kind)
        ident = f"{bid}/neighborhood/{index}/{kind}"
        place = dict(
            id=ident,
            block=bid,
            kind=kind,
            district=zone,
            trade=climate.trade,
            wealth=round(mood.wealth, 4),
            seediness=mood.seediness,
            day=day,
            night=night,
            walk=0,
            slots=slots,
        )
        visits.append(Visit(item, place, paths))
    return visits
