"""Rank infill on an existing, signed, connected set of streets.

This optional planning stage consumes ordinary observations and street candidates.
It does not credit a future crossing or tenant until the normal publisher has
replanned, furnished and physically checked the enlarged cohort.

    from .neighbourhoods import Programme
    plan = Programme.from_candidate(previous_candidate_directory)
    cohort = plan.select(154)    # 154 additional addresses, plus every original one
"""

from __future__ import annotations

import json
from collections import Counter, deque
from itertools import islice
from math import log1p, sqrt
from pathlib import Path

from . import growth


def _pair(i, j):
    return (i, j) if i < j else (j, i)


def _reach(links, starts, available):
    seen = set(starts)
    stack = list(seen)
    while stack:
        for j in links[stack.pop()]:
            if j in available and j not in seen:
                seen.add(j)
                stack.append(j)
    return seen


class _Loops:
    """Track which single street connections have another way around them.

    Every address stores its path up a spanning tree as a bit set. A second
    entry makes every edge between its two neighbours part of a cycle. A bit
    for an edge on a cycle is never counted again as a street bottleneck.
    This concerns block pairs, not coincident sections of the physical paths.
    """

    def __init__(self, streets):
        root = min(streets)
        self.paths = {root: 0}
        self.bridges = 0
        order = deque([root])
        while order:
            i = order.popleft()
            for j in sorted(streets[i]):
                if j not in self.paths:
                    self.connect(j, streets[j] & self.paths.keys())
                    order.append(j)
        if len(self.paths) != len(streets):
            raise ValueError("Expected a single connected starting neighbourhood")

    def closed(self, neighbours):
        mask = 0
        it = iter(neighbours)
        path = self.paths[next(it)]
        for j in it:
            mask |= path ^ self.paths[j]
        return self.bridges & mask

    def connect(self, i, neighbours):
        first = min(neighbours)
        path = self.paths[first]
        if len(neighbours) == 1:
            bit = 1 << len(self.paths)
            self.bridges |= bit
            path |= bit
        else:
            self.bridges &= ~self.closed(neighbours)
        self.paths[i] = path


def _pool(network, streets, held, anchors):
    """Reserve a side of each missing crossing before the first lease.

    Count addresses that would lose all street access when choosing which
    side to put on hold. A long quay with only one entrance must not disappear
    because its first building was cheaper to skip. Never release both sides.
    """
    base = network.base
    usable = {i: adj - network.unmatched[i] for i, adj in network.links.items()}
    for i in base:
        usable[i].update(streets[i])
    possible = set(usable) - held
    for i in base:
        possible.difference_update(network.unmatched[i] - base)
    reached = _reach(usable, base, possible)
    while True:
        # Fixed, already signed pairs need not have a separate survey mark.
        bad = {i: network.unmatched[i] & reached for i in reached - base}
        conflicts = {i: other for i, other in bad.items() if other}
        if not conflicts:
            return reached

        # Resolve the highest-rank conflict first, and if the price is the
        # same retain the side that gives the city more alternative routes.
        def cost(i):
            surviving = _reach(usable, base, reached - {i})
            lost = reached - surviving
            resolved = {_pair(a, b) for a in lost for b in conflicts.get(a, ())}
            interest = sum(anchors.get(j, 0) for j in lost)
            live = {j: usable[j] & surviving for j in surviving}
            single = _Loops(live).bridges.bit_count()
            streets_lost = sum(len(usable[j] & surviving) for j in lost)
            return (
                (len(lost) + interest) / len(resolved),
                len(lost),
                single,
                streets_lost,
                network.rows[i]["reach"],
                i,
            )

        worst = min(conflicts, key=lambda i: (-len(conflicts[i]), i))
        reject = min(conflicts[worst] | {worst}, key=cost)
        reached = _reach(usable, base, reached - {reject})


class Programme:
    """Plan additional addresses against the entire measured city.

    'streets' are the existing signed pairs, including any river crossings.
    'anchors' names external tower addresses with pre-existing public uses.
    'quiet' describes addresses in the base lacking outdoor activity places.
    Both are optional. All new pairs need a real entry-to-entry proposal.
    """

    def __init__(self, network, streets, *, anchors=None, quiet=()):
        self.network = network
        self.base = network.base
        self.anchors = Counter(anchors or {})
        self.quiet = frozenset(quiet)
        self.streets = {i: set() for i in self.base}
        for i, j in streets:
            if i == j or i not in self.base or j not in self.base:
                raise ValueError("Unknown signed street endpoint")
            self.streets[i].add(j)
            self.streets[j].add(i)
        for i, adjacent in self.streets.items():
            if not network.links[i].intersection(self.base) <= adjacent:
                raise ValueError(f"Missing signed frontage on {i}")
        if not self.quiet <= self.base:
            raise ValueError("Unregistered starting address")
        _Loops(self.streets)

    @classmethod
    def from_candidate(cls, folder):
        """Read the complete street survey and signed walk graph, without meshes."""
        from .neighbourhood_use import survey

        root = Path(folder)
        survey_rows = json.loads((root / "observations.json").read_bytes())
        rows = {r["bid"]: r for r in survey_rows}
        if len(survey_rows) != len(rows):
            raise ValueError("Repeated observation")
        subject = root / "architecture" / "meridian_next_quarters_v1.json"
        base, streets, anchors, quiet = survey(json.loads(subject.read_bytes()))
        return cls(growth.Growth(rows, base=base), streets, anchors=anchors, quiet=quiet)

    def eligible(self, *, held=()):
        """Return the full connected pool, including existing addresses."""
        blocked = set(held)
        if bad := (blocked - self.network.links.keys()) | (blocked & self.base):
            raise ValueError(f"Cannot defer protected, excluded or existing addresses {sorted(bad)}")
        return _pool(self.network, self.streets, blocked, self.anchors)

    def select(self, count, *, held=()):
        """Return a sorted ordinary cohort including the signed base."""
        if type(count) is not int or count < 0:
            raise ValueError("Expected a nonnegative number of additions")
        sites = tuple(islice(self.order(held=held), count))
        if len(sites) != count:
            raise ValueError(f"Requested {count} additions but only {len(sites)} have street routes")
        return tuple(sorted(self.base.union(sites)))

    def order(self, *, held=()):
        """Yield a stable sequence of new addresses, excluding the signed base.

        Use one base for all cumulative budgets. The conflict heuristic is
        conservative and does not guarantee a globally maximal selection.
        """
        return self._order(self.eligible(held=held))

    def _order(self, allowed):
        graph = self.network
        rows = graph.rows
        selected = set(self.base)
        remaining = allowed - selected
        zones = Counter(rows[i]["zone"] for i in remaining)
        kinds = Counter(graph.family[i] for i in remaining)
        added_zone, added_kind = Counter(), Counter()
        loops = _Loops(self.streets)
        links = {i: graph.links[i] & allowed for i in allowed}
        neighbours = {i: links[i] & selected for i in remaining}
        frontier = {i for i in remaining if neighbours[i]}
        completed = {i: graph.links[i] - selected for i in selected}
        opened = {i for i in allowed if graph.family[i] == "open"}
        served = set(opened)
        for i in selected & opened:
            served.update(self.streets[i])

        def rank(path, fraction):
            # Rank street benefits per new address. A loop counts only the
            # first time it supplies another route to an existing bridge.
            # Broad frontages, completed streets and an unserved public
            # space matter more than an exact district quota. Penalise
            # unusually large sites and retained transport infrastructure.
            touched = set().union(*(neighbours[i] for i in path))
            members = set(path)
            n = len(path)
            pairs = [(i, j) for i in path for j in sorted(neighbours[i])]
            pairs.extend(zip(path, path[1:]))
            loops_closed = loops.closed(touched).bit_count()
            edges = len(pairs)
            closures = sum(completed[j] <= members for j in touched)
            closures += sum(graph.links[i] <= (neighbours[i] | members) for i in path)
            exposure = 0.0
            plus = 0.0
            cost = 0.0
            for i in path:
                zone, kind = rows[i]["zone"], graph.family[i]
                zone_need = fraction * zones[zone] - added_zone[zone]
                kind_need = fraction * kinds[kind] - added_kind[kind]
                plus += 0.28 * max(-4.0, min(4.0, zone_need)) + 0.17 * max(-2.0, min(2.0, kind_need))
                plus += (4.0 + log1p(self.anchors[i]) * 0.65) if i in self.anchors else 0.0
                plus += 0.94 * sum(
                    j not in selected and j not in members and j in self.anchors for j in links[i]
                )
                if i in opened:
                    plus += sum(1.25 if j in self.quiet else 0.52 for j in neighbours[i] - served)
                row = rows[i]
                cost += (
                    row["area"] / 28000.0
                    + row["rail"] / row["area"]
                    + max(0.0, 1.0 - row["reach"] / 1600.0)
                )
            for i, j in pairs:
                mark = graph.marks[_pair(i, j)]
                cost += mark.metres / 290.0
                exposure += graph.width[_pair(i, j)] / 240.0
                if rows[i].get("trade") == rows[j].get("trade"):
                    plus += -0.20 if graph.family[i] == graph.family[j] else 0.24
                if (i in opened) != (j in opened):
                    plus += 0.35
            value = (1.5 * edges + 0.84 * closures + exposure + plus - cost) / n
            value += 2.1 * log1p(loops_closed) / sqrt(n)
            if edges < n + 1:
                value -= 1.15
            return round(value, 5), -n, tuple(-i for i in path)

        while frontier:
            fraction = (1 + len(selected) - len(self.base)) / (len(allowed) - len(self.base))
            singles = {i: rank((i,), fraction) for i in frontier}
            winner = max(singles, key=singles.get)
            best = singles[winner]
            path = (winner,)
            # Two sites can close a loop around a court even when neither
            # touches two existing streets on its own. Start at the busier end.
            for i in frontier:
                for j in links[i] & frontier:
                    if i >= j or not loops.closed(neighbours[i] | neighbours[j]):
                        continue
                    choice = (i, j) if singles[i] > singles[j] else (j, i)
                    value = rank(choice, fraction)
                    if value > best:
                        best, path = value, choice
            for i in path:
                via = neighbours.pop(i)
                loops.connect(i, via)
                selected.add(i)
                frontier.remove(i)
                completed[i] = graph.links[i] - selected
                for j in via:
                    completed[j].remove(i)
                for j in links[i] - selected:
                    neighbours[j].add(i)
                    frontier.add(j)
                if i in opened:
                    served.update(links[i])
                added_zone[rows[i]["zone"]] += 1
                added_kind[graph.family[i]] += 1
                yield i


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Existing signed candidate directory")
    parser.add_argument("--add", type=int, required=True, help="Number of additional ordinary sites")
    parser.add_argument(
        "--hold", type=int, action="append", default=[], help="Temporarily defer an address"
    )
    args = parser.parse_args()
    plan = Programme.from_candidate(args.folder)
    order = tuple(plan.order(held=args.hold))
    if not 0 <= args.add <= len(order):
        parser.error(f"Expected 0 to {len(order)} additions")
    requested = order[: args.add]
    print(
        json.dumps(
            dict(
                base=sorted(plan.base),
                additions=requested,
                addresses=sorted(plan.base.union(requested)),
                deferred=sorted(plan.network.links.keys() - plan.base - set(order)),
                note="Survey candidates require complete generation and physical verification.",
            )
        )
    )


if __name__ == "__main__":
    main()
