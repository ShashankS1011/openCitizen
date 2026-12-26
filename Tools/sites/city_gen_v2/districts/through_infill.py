"""Find missed short walks across ordinary corners, beyond plot adjacency.

Walks are optional, fully at grade, and limited to a block and a bend.
Existing links are immutable. Every new leg uses a different combination of
marked crossings. Re-evaluate the walking detour after *each* successful fit.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import math
import shapely as s

from ..quarters import survey
from . import through_streets as through, through_graph
from .through_corners import Corners, Path, alternatives, obstacles

# A long block plus one corner. Keep a margin on the 100 m trip saving
# sought here as the later tower and gallery walks can trim a few metres.
MAX_APPROACH = 218.0
MIN_GAIN = 110.0
# Budget one additional crossing per dozen plots, with at most one
# physical replay per ordinary plot on average. A failed survey never
# creates an obligation to build something elsewhere.
PLOTS_PER_LINK = 12


@dataclass
class Choice(Path):
    previous: float = math.inf

    @property
    def pair(self):
        return self.first[0], self.last[0]


def _options(streets, network, gates, crossings):
    ends = defaultdict(list)
    for key, pt in sorted(network.gates.items()):
        ends[pt].append(key)
    pairs = {tuple(sorted((r["a"], r["b"]))) for r in crossings}
    used = {frozenset(tuple(m) for m in r.get("centres", [r["centre"]])) for r in crossings}
    for first in sorted(network.gates):
        offers = []
        for step in alternatives(network, gates, first, ends, limit=MAX_APPROACH, maximum=2):
            a, b = first[0], step.last[0]
            if a < b and (a, b) not in pairs and frozenset(step.marks) not in used:
                offers.append(Choice(step.first, step.last, step.line, step.marks, step.length))
        if not offers:
            continue
        near = streets.measure(first, [q.last for q in offers])
        for q in offers:
            cost = near.get(streets.nodes[q.last])
            if cost is not None and cost > q.length + MIN_GAIN:
                q.previous = cost
                yield q


def _after(streets, options, chosen, length):
    """An added path can improve either direction of every remaining trip."""
    a, b = chosen.first, chosen.last
    streets.connect(a, b, length)
    left, right = streets.measure(a), streets.measure(b)
    for q in options:
        if (
            q.pair == chosen.pair
            or {a, b}.intersection((q.first, q.last))
            or set(q.marks).intersection(chosen.marks)
        ):
            continue
        u, v = streets.nodes[q.first], streets.nodes[q.last]
        if u in left and v in left:
            q.previous = min(q.previous, min(left[u] + right[v], right[u] + left[v]) + length)
        if q.previous > q.length + MIN_GAIN:
            yield q


def _rank(options, origins, trials):
    def score(q):
        benefit = origins.rank(q.first, q.last, q.previous, q.length)
        return (-round(benefit, 7), q.length, q.first, q.last, q.marks)

    ranked = sorted(options, key=score)
    # Different gate pairs often use precisely the same obstructed kerbs.
    # Try the best route for each turn before spending time on variants.
    taken = set(trials)
    preferred, spare = [], []
    for q in ranked:
        token = frozenset(q.marks)
        (spare if token in taken else preferred).append(q)
        taken.add(token)
    return preferred + spare


def _select(streets, options, checker, limit, attempts):
    selected = []
    trials = set()
    while options and attempts and len(selected) < limit:
        ordered = _rank(options, through_graph.Origins(streets), trials)
        for i, q in enumerate(ordered):
            trials.add(frozenset(q.marks))
            attempts -= 1
            fitted = checker.fit(q)
            if fitted is None or fitted[1] > MAX_APPROACH or q.previous - fitted[1] <= MIN_GAIN:
                if not attempts:
                    return selected
                continue
            record, length = fitted
            record["detour"] = dict(previous_m=round(q.previous, 3), gate_m=round(length, 3))
            selected.append(record)
            options = list(_after(streets, ordered[i + 1 :], q, length))
            break
        else:
            break
    return selected


def connect(data, jobs, plans, crossings, *, folders=(), limit=None):
    """Run after the committed corridors, before assigning final city walk indices."""
    if limit is None:
        limit = math.ceil(len(jobs) / PLOTS_PER_LINK)
    if not jobs or limit <= 0 or any("detour" in r for r in crossings):
        return []
    gates = through._gates(jobs)
    if not gates:
        return []
    streets = through_graph.Streets(jobs, plans, gates)
    layout = through.read(survey.GEOMETRY)
    plan = through.street.Pavements(layout, gates)
    network = plan.network(0.255)
    options = list(_options(streets, network, gates, crossings))
    if not options:
        return []
    district = through.podia.scene(data, folders)
    people = obstacles(district, data, jobs)
    checker = Corners(layout, plan, gates, district, people, survey.load("streets")["lanes"])
    options = [q for q in options if not any(checker.decks.blocked(s.Point(m[:2])) for m in q.marks)]
    rows = _select(streets, options, checker, limit, limit * PLOTS_PER_LINK)
    if list(checker.district.assets.changed()):
        raise ValueError("Collision changed during the pedestrian survey")
    by_id = {j["bid"]: j for j in jobs}
    for row in rows:
        a, b = row["a"], row["b"]
        job = by_id[a]
        row["walk"] = len(job["walks"])
        job["walks"].append([a, through.street.GROUP, *row.pop("points")])
        job["labels"].append(f"crossing {a}/{row['start']} to {b}/{row['end']}")
    crossings.extend(rows)
    return rows
