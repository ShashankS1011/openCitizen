"""Grow ordinary Meridian neighbourhoods from a fixed, already connected rollout.

This is a planning screen. Use the complete survey for *every* budget, including
held lots, so the fabric and available streets never depend on batch boundaries.
Actual gates, traffic, supported ground and collision still need the publisher's
full crossing pass. A missing proposal is a reason to defer, not to waive a link.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from itertools import islice
import json
from typing import NamedTuple

import numpy as np

from . import fabric, habitat, precincts
from .crossings_graph import Pavements
from ..quarters import beacons, survey


class Mark(NamedTuple):
    """Shortest pavement candidate, keyed from the lower to the higher lot ID."""

    metres: float
    start: int
    end: int
    centre: tuple[float, float, float]


def _pair(a, b):
    return (a, b) if a < b else (b, a)


def _crossings(world, rows, links):
    # Use the same lanes and search radius as crossings.connect. Run the
    # graph once per gate against all eligible neighbours at once.
    gates = {
        (i, gate): np.array(((x, y, z), (x + u, y + v, z)))
        for i in sorted(links)
        for gate, x, y, z, u, v, _, live in rows[i]["entries"]
        if live
    }
    graph = Pavements(world, gates).network(0.255)
    by_lot = defaultdict(list)
    for key in sorted(graph.gates):
        by_lot[key[0]].append(key)
    paths = {}
    for i, starts in sorted(by_lot.items()):
        ends = [key for j in sorted(links[i]) if j > i for key in by_lot.get(j, ())]
        if not ends:
            continue
        for start in starts:
            for cost, end, road in graph.routes(start, ends, limit=250.0):
                (centre,) = graph.zebra.intersection(road)
                link = i, end[0]
                mark = Mark(round(cost, 3), start[1], end[1], centre)
                if link not in paths or mark < paths[link]:
                    paths[link] = mark
    return paths


def _family(form):
    # Street types, not assertions about residential occupancy.
    if form in fabric.PUBLIC:
        return "open"
    if form in fabric.LARGE:
        return "arcades"
    return "yards" if form == "yard" else "courts"


class Growth:
    """Reuse the same base and ask for cumulative additions to get stable prefixes."""

    def __init__(self, rows, *, base=None, world=None):
        self.rows = dict(sorted(rows.items()))
        self.base = frozenset(precincts.select(self.rows) if base is None else base)
        briefs, _ = fabric.compose(self.rows.values())
        protected = set(habitat.FIXED) | set(beacons.TARGETS)
        allowed = {i for i, b in briefs.items() if b["form"] != "edge"} - protected
        if not self.base or not self.base <= allowed:
            raise ValueError(f"Missing or invalid ordinary base {sorted(self.base - allowed)}")

        self.links = precincts.neighbors({i: self.rows[i] for i in sorted(allowed)})
        self.family = {i: _family(briefs[i]["form"]) for i in allowed}
        self.forms = Counter(self.family.values())
        self.zones = Counter(self.rows[i]["zone"] for i in allowed)
        self.width = {}
        for i in self.links:
            for j, _, width in self.rows[i]["adjacent"]:
                if j in self.links:
                    key = _pair(i, j)
                    # Take the shorter side. Cap unusually long quay edges
                    # at one typical block so they cannot dominate a street.
                    self.width[key] = min(width, self.width.get(key, 100.0))

        if world is None:
            world = json.loads(survey.GEOMETRY.read_bytes())
        self.marks = _crossings(world, self.rows, self.links)
        self.unmatched = {
            i: {j for j in adjacent if _pair(i, j) not in self.marks}
            for i, adjacent in self.links.items()
        }

    def _priority(self, i, selected, zones, forms):
        adjacent = self.links[i]
        touched = adjacent & selected
        degrees = [len(self.links[j] & selected) for j in touched]
        closed = sum(self.links[j] - selected == {i} for j in touched)
        lengths = [self.marks[_pair(i, j)].metres for j in sorted(touched)]

        def width(neighbours):
            return sum(self.width[_pair(i, j)] for j in sorted(neighbours))

        # Reward finished streets, closing dead ends, and adding a third
        # side to a thin run of two-sided addresses.
        street = (
            2 * len(touched)
            + closed
            + degrees.count(1)
            + 0.5 * degrees.count(2)
            + width(touched) / width(adjacent)
        )
        row = self.rows[i]
        n = 1 + len(selected) - len(self.base)
        fraction = n / len(self.links)
        zone, form = row["zone"], self.family[i]
        # Bounded pressure towards the surveyed city mix, within each
        # connectivity tier. Never force a distant address to meet a quota.
        mix = min(3, max(-3, fraction * self.zones[zone] - zones[zone]))
        mix += 0.5 * min(2, max(-2, fraction * self.forms[form] - forms[form]))

        # One point for two typical ~75m crossings, a large site, or a
        # difficult future frontage. Prefer room away from rail reservations.
        price = (
            (sum(lengths) / len(lengths) + max(lengths)) / 150.0
            + row["area"] / 14_000.0
            + row["rail"] / row["area"]
            + 1.0
            - min(1.0, row["reach"] / 1_600.0)
            + len(self.unmatched[i])
        )
        infill = len(touched) >= 2
        return infill and adjacent <= selected, infill, round(street + mix - price, 5), -i

    def order(self, *, held=()):
        """Yield additions only. Holds preserve the gap, never create false closures."""
        held = set(held)
        if bad := (held - self.links.keys()) | (held & self.base):
            raise ValueError(f"Cannot hold unknown, protected or base lots {sorted(bad)}")
        return self._order(held)

    def _order(self, held):
        selected = set(self.base)
        frontier = {j for i in selected for j in self.links[i]} - selected - held
        zones, forms = Counter(), Counter()
        while frontier:
            # Every new neighbouring pair must have a street candidate.
            # Existing signed pairs need not be rediscovered from survey toes.
            choices = (i for i in frontier if self.unmatched[i].isdisjoint(selected))
            pick = max(
                choices, default=None, key=lambda i: self._priority(i, selected, zones, forms)
            )
            if pick is None:
                break
            selected.add(pick)
            frontier.remove(pick)
            frontier.update(self.links[pick] - selected - held)
            zones[self.rows[pick]["zone"]] += 1
            forms[self.family[pick]] += 1
            yield pick

    def select(self, count, *, held=()):
        """Return sorted base + exactly count additions in the normal Source order."""
        if type(count) is not int or count < 0:
            raise ValueError("Growth budget must be a nonnegative integer")
        sites = self.order(held=held)
        extra = tuple(islice(sites, count))
        if len(extra) != count:
            raise ValueError(
                f"Requested {count} more lots but only {len(extra)} have street routes"
            )
        return tuple(sorted(self.base.union(extra)))
