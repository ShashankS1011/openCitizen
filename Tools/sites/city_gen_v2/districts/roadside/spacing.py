"""Compose alternating pockets over a continuous street, not a per-panel grid."""

from __future__ import annotations

from collections import defaultdict
from itertools import groupby
import math

import numpy as np

from ...quarters.wards import unit


_MIX = {
    "midtown_residential": ("planter", "perch", "planter", "utility"),
    "maritime_harbor": ("utility", "planter", "perch", "beacon"),
    "east_foundry": ("utility", "beacon", "utility", "perch"),
    "grand_starport": ("beacon", "utility", "planter", "beacon"),
    "neon_underworld": ("utility", "beacon", "perch", "beacon"),
    "capitol_civic": ("planter", "beacon", "perch", "planter"),
    "hillside_oldtown": ("perch", "planter", "utility", "planter"),
}


def condition(b):
    if b.edge == "outer":
        if b.wall or b.panel.grade > b.center[2] + 0.8:
            return "wall"
        if b.low - b.panel.grade > 1.05:
            return "drop"
    if b.corner < 14.0:
        return "turn"
    return "lane" if b.edge == "curb" else "frontage"


def role(b, previous, seed):
    use = condition(b)
    if use == "drop":
        return "guard"
    menu = _MIX.get(b.panel.zone, ("planter", "utility", "perch", "beacon"))
    if use == "turn":
        menu = (*menu, "beacon")
    elif use == "wall":
        menu = (*menu, "perch", "perch", "utility")
    if not b.seat:
        menu = tuple(k for k in menu if k != "perch")
    options = [k for k in menu if k != previous] or list(menu)
    return options[int(unit(*seed, "trade") * len(options))]


def record(b, key):
    p = b.panel
    yaw = math.degrees(math.atan2(b.tangent[1], b.tangent[0])) % 360.0
    pose = [round(float(v), 5) for v in (*b.center, yaw)]
    return dict(
        bid=p.bid,
        road=p.road,
        half=p.half,
        zone=p.zone,
        edge=b.edge,
        condition=condition(b),
        role=key,
        pose=pose,
        drop_m=round(b.high - p.grade, 4),
        swing_m=round(b.high - b.low, 4),
        margin_m=round(b.footprint.distance(p.outline.boundary), 4),
        clear_walk_m=round(b.walk - (0.66 if key == "perch" else 0.0), 4),
    )


def compose(bays):
    return [record(b, key) for b, key in anchors(bays)]


def anchors(bays):
    placed = defaultdict(list)
    rows = []

    def bin_for(b):
        return tuple(np.floor(b.center[:2] / 6.0).astype(int))

    def clear(b, companion=None):
        i, j = bin_for(b)
        for x in range(i - 1, i + 2):
            for y in range(j - 1, j + 2):
                for other in placed.get((x, y), ()):
                    if other is not companion and math.dist(b.center[:2], other.center[:2]) < 4.35:
                        return False
        return True

    def add(b, key):
        placed[bin_for(b)].append(b)
        rows.append((b, key))

    for _, group in groupby(bays, key=lambda b: b.run):
        street = sorted(group, key=lambda b: b.station)
        p = street[0].panel
        identity = (p.bid, p.road, p.half)
        target = 2.0 + unit(*identity, "start") * 5.0
        previous = None
        for pocket in range(len(street)):
            if not street:
                break
            seed = (*identity, pocket)

            def pair(first):
                if condition(first) != "drop":
                    return None
                for b in street:
                    if (
                        b.panel is first.panel
                        and b.station > first.station
                        and condition(b) == "drop"
                        and 1.45 < math.dist(first.center[:2], b.center[:2]) < 1.59
                        and abs(b.center[2] - first.center[2]) < 0.115
                        and clear(b)
                    ):
                        return b
                return None

            def score(b):
                importance = {"drop": 3.8, "turn": 1.6, "wall": 1.0}.get(condition(b), 0.0)
                if previous == "guard":
                    importance += 10.0 if condition(b) != "drop" else -2.8
                if pair(b) is not None:
                    importance += 4.5
                return (
                    abs(b.station - target)
                    - importance
                    + 1.8 * unit(*seed, b.panel.road, round(b.station, 2), b.edge)
                )

            choices = [b for b in street if clear(b)]
            if not choices:
                break
            first = min(choices, key=score)
            key = role(first, previous, seed)
            companion = pair(first)
            add(first, key)
            end = first
            # A matching pair follows the same longitudinal grade and
            # keeps a small expansion gap between the two end posts.
            if companion is not None:
                add(companion, key)
                end = companion
            previous = key
            target = end.station + 7.8 + 9.6 * unit(*seed, "interval")
            street = [b for b in street if b.station > end.station + 6.25]
    return rows
