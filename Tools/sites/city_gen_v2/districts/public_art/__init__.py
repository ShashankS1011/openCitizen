"""Choose civic work from the whole street survey, before generating a batch.

A reserved 3.85 m bay has room for one exhibit. The trade and the shape
of a block suggest a shortlist. Give the best locations first choice,
then avoid repeating a silhouette within walking distance. This assignment
does not depend on which of the lots the caller will be rendering today.
"""

from __future__ import annotations

from collections import Counter
from math import dist

from scipy.spatial import cKDTree

from ...quarters.wards import unit

PREFIX = "ub49_square_"
ORIGINAL = PREFIX + "orrery"
FAMILIES = (
    "orrery",
    "gliders",
    "chimes",
    "tideclock",
    "flywheel",
    "lanterns",
    "hanginggarden",
    "fountain",
)
EXHIBITS = frozenset(PREFIX + key for key in FAMILIES)

PATRONS = {
    "maritime_harbor": ("tideclock", "gliders", "flywheel"),
    "grand_starport": ("gliders", "orrery", "chimes"),
    "midtown_residential": ("hanginggarden", "fountain", "chimes"),
    "hillside_oldtown": ("lanterns", "chimes", "fountain"),
    "capitol_civic": ("chimes", "orrery", "gliders"),
    "neon_underworld": ("lanterns", "flywheel", "tideclock"),
    "east_foundry": ("flywheel", "lanterns", "gliders"),
}
TRADES = {
    "hangar": "gliders",
    "tackle": "tideclock",
    "pier": "tideclock",
    "quay": "tideclock",
    "lantern": "lanterns",
    "after": "lanterns",
    "kiln": "fountain",
    "pottery": "fountain",
    "council": "chimes",
    "bourse": "orrery",
    "terrace": "hanginggarden",
    "works": "flywheel",
}


def programme(rows, briefs):
    """Return a ranked set per address. Harbour yards can contain two bays."""
    priority = {"plaza": 0, "park": 0, "water": 0, "yard": 1}
    ids = sorted(
        (i for i in rows if briefs[i]["form"] != "edge"),
        key=lambda i: (priority.get(briefs[i]["form"], 2), unit("civic", i), i),
    )
    if not ids:
        return {}
    centres = [rows[i]["centre"][:2] for i in ids]
    tree = cKDTree(centres)
    near = tree.query_ball_tree(tree, 530.0)
    chosen = {}
    counts = Counter()
    for n, bid in enumerate(ids):
        row = rows[bid]
        zone = row["zone"]
        preferred = PATRONS.get(zone, ())
        trade = TRADES.get(row["trade"])
        penalty = Counter()
        for m in sorted(near[n]):
            if m >= n:
                continue
            distance = dist(centres[n], centres[m])
            penalty[chosen[ids[m]][0]] += 3.2 * (1.0 - distance / 530.0) ** 2

        def rating(key):
            local = (0.46 - 0.13 * preferred.index(key)) if key in preferred else 0.0
            if key == trade:
                local += 0.24
            use = (
                0.19
                if key == "hanginggarden" and briefs[bid]["form"] == "park"
                else 0.0
            )
            novelty = unit("merchant guild", bid, key)
            return local + use + novelty - penalty[key] - 0.034 * counts[key]

        ranked = sorted(FAMILIES, key=rating, reverse=True)
        chosen[bid] = tuple(ranked)
        counts[ranked[0]] += 1
    return chosen


def assign(stands, ranked):
    """Keep the exact centre, yaw, clear apron and canopy used by the route proof."""
    from dataclasses import replace

    result = []
    n = 0
    for stand in stands:
        if stand.key == ORIGINAL:
            key = PREFIX + ranked[n % len(ranked)]
            if key not in EXHIBITS:
                raise ValueError("Missing civic sculpture")
            stand = replace(stand, key=key)
            n += 1
        result.append(stand)
    return result
