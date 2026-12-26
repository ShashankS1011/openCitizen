"""Exchange neighbouring construction briefs before surveying individual lots.

Only future forms can change. Paired changes preserve district and local trade
totals. Public spaces, protected landmarks, existing signed parcels and
hand-directed briefs are fixed. Each address retains its own site survey.

Example, after recording a Programme.order from a signed candidate and
before source.plan is called on the new enlarged selection:

    source.briefs, changes = frontage_mix.rebalance(
        source.rows, available=complete_order, preserve=prior_signed_addresses,
    )

Use a fixed starting cohort, complete city and release order for every batch.
The returned list is a record of the two addresses of each exchange. All site
plans, crossings, walks and collision checks still have to be built normally.
"""

from __future__ import annotations

from collections import defaultdict
from itertools import combinations
from math import dist

from ..quarters import beacons
from . import fabric, habitat, precincts


def _ready(r):
    return (
        r["area"] >= 2500
        and r["reach"] >= 1100
        and r["low"] >= 890
        and r["diameter"] >= 18
        and r["fixed"] < 0.47 * r["area"]
        and r["rail"] < 0.16 * r["area"]
        and sum(bool(e[-1]) for e in r["entries"]) >= 2
    )


def _fits(row, brief, role):
    if role == "yard":
        return (
            row["fixed"] < 0.41 * row["area"]
            and row["diameter"] >= 23
            and row["reach"] >= 1800
            and brief["intensity"] < 0.58
        )
    if role == "stack":
        return (
            row["area"] > 2900
            and row["low"] > 1200
            and sum(bool(e[-1]) for e in row["entries"]) >= 3
            and brief["intensity"] > 0.68
        )
    if role == "arcade":
        return brief["intensity"] > 0.49
    return role in ("row", "court")


def _group(role):
    if role in fabric.LARGE:
        return "arcades"
    return "courts" if role in ("row", "court") else role


def _choose(rows, briefs, links, reserved):
    use = {i: briefs[i]["form"] for i in links}
    by_trade = defaultdict(list)
    for i in sorted(links.keys() - reserved):
        r = rows[i]
        if not briefs[i]["directed"] and use[i] not in fabric.PUBLIC and _ready(r):
            by_trade[r["zone"], r["trade"]].append(i)

    def stretches(a, b, key, allowance):
        # Measure the whole affected components before and after. A pair
        # of similar neighbours belongs together. Splitting a long row
        # should not simply reconnect the next one or form a checkerboard.
        touched = {a, b} | links[a] | links[b]
        penalty = 0
        isolated = 0
        while touched:
            i = touched.pop()
            value = key(use[i])
            found = {i}
            trail = [i]
            while trail:
                for j in links[trail.pop()]:
                    if j not in found and key(use[j]) == value:
                        trail.append(j)
                        found.add(j)
            touched.difference_update(found)
            penalty += max(0, len(found) - allowance) ** 2
            isolated += int(len(found) == 1)
        return penalty, isolated

    def pattern(a, b):
        # Compare individual outdoor room types and the broader scale
        # of the street. A covered arcade and a stack both have narrow
        # public passages, so exchanging them alone cannot break that run.
        penalty, isolated = stretches(a, b, str, 4)
        large, _ = stretches(a, b, _group, 11)
        same = [(k, j) for k in (a, b) for j in links[k] if use[k] == use[j]]
        facing = sum(any(op == j for _, op, _ in briefs[k]["opposite"]) for k, j in same)
        return penalty, isolated, large, len(same), facing

    def benefit(a, b):
        before = pattern(a, b)
        use[a], use[b] = use[b], use[a]
        after = pattern(a, b)
        use[a], use[b] = use[b], use[a]
        relief, groups, large, changed, faces = (x - y for x, y in zip(before, after, strict=True))
        if relief < 3 or changed < 0 or large < 0 or groups < -3:
            return 0.0
        return relief + 1.5 * groups + changed + 0.55 * faces + large**0.5

    choices = []
    for here in by_trade.values():
        for a, b in combinations(here, 2):
            if use[a] == use[b] or a in links[b]:
                continue
            x, y = rows[a], rows[b]
            gap = dist(x["centre"], y["centre"])
            size = max(x["area"], y["area"]) / min(x["area"], y["area"])
            scale = abs(briefs[a]["intensity"] - briefs[b]["intensity"])
            if gap > 660 or size > 1.23 or scale > 0.186:
                continue
            if not (_fits(x, briefs[a], use[b]) and _fits(y, briefs[b], use[a])):
                continue
            score = benefit(a, b)
            if score > 0:
                price = gap / 900 + scale * 3 + size - 1.0
                choices.append((round(price - score, 5), a, b))

    used = set()
    for _, a, b in sorted(choices):
        if a in used or b in used or benefit(a, b) <= 0:
            continue
        used.update((a, b))
        use[a], use[b] = use[b], use[a]
        yield a, b


def rebalance(rows, *, available, preserve):
    """Return full briefs and exchange pairs. Do not modify the caller's rows."""
    keep = set(preserve)
    ids = keep | set(available)
    original, _ = fabric.compose(rows.values())
    if not keep or not ids <= original.keys() or any(r["bid"] != i for i, r in rows.items()):
        raise ValueError("The full city and existing address list are required")
    protected = set(habitat.FIXED) | set(beacons.TARGETS)
    use = {i: rows[i] for i in sorted(ids - protected) if original[i]["form"] != "edge"}
    links = precincts.neighbors(use)
    swaps = tuple(_choose(rows, original, links, keep))
    pins = dict(fabric.HERO)
    for a, b in swaps:
        pins[a], pins[b] = original[b]["form"], original[a]["form"]
    revised, _ = fabric.compose(rows.values(), pins=pins)
    changed = {i for i, r in revised.items() if r != original[i]}
    if changed != {i for pair in swaps for i in pair}:
        raise ValueError("Exchanging frontage briefs altered another address")
    return revised, swaps
