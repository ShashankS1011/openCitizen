"""Select district kerb furniture and individual vendors after the streets are laid out.

The visit, yaw, pose and ordinal stay fixed. Vendors use interchangeable
worktops on the same frame. Lamp choice belongs to the frontage rather
than to each bolt hole, so the posts along a kerb read as one installation.
"""

from __future__ import annotations

from collections import defaultdict
from math import floor, hypot

from ...quarters.wards import unit
from ..street_trade import TRADES
from . import BUILDERS, freight, lunch, signals


PREFIX = "ub49_streetgoods_"
STOCK = (freight, lunch, signals)
DEFAULTS = frozenset(PREFIX + mod.ROLE for mod in STOCK)
DISTRICTS = {trade: name for name, trades in TRADES.items() for trade in trades}
LANTERNS = {
    "promenade": ("reed", "reed", "", "vanes"),
    "business": ("vanes", "vanes", "reed", ""),
    "residential": ("", "", "vanes", "reed"),
    "market": ("reed", "", "vanes"),
    "night": ("vanes", "", "lock"),
    "foundry": ("lock", "lock", "vanes"),
    "freight": ("lock", "lock", "lock", "vanes"),
}
CUSTOMERS = {
    "cable": ("foundry", "freight"),
    "oxygen": ("freight", "promenade"),
    "courier": ("market", "business", "residential"),
    "soda": ("promenade", "market", "night"),
    "steam": ("foundry", "night", "market"),
    "roaster": ("business", "residential", "freight"),
}


def catalogue():
    for mod in STOCK:
        yield PREFIX + mod.ROLE, BUILDERS[mod.ROLE]
        for slug in mod.CATALOGUE:
            yield PREFIX + slug + "_" + mod.ROLE, getattr(mod, slug)


def _kerb(row, pose):
    trade = DISTRICTS[row["trade"]]
    # Keep one commission per terrace, except long blocks with a return
    # perpendicular to the main street. The rear can use a service post.
    choices = LANTERNS[trade]
    turn = int((pose[3] - row["axis"] + 45.0) % 180.0 >= 90.0)
    return choices[int(unit("lamp", row["bid"], turn) * len(choices))]


def _vendor(prior, role, row, pose):
    x, y, z = pose[:3]
    family = DISTRICTS[row["trade"]]
    cx, cy = floor(x / 90.0), floor(y / 90.0)
    neighbours = [
        v
        for i in range(cx - 1, cx + 2)
        for j in range(cy - 1, cy + 2)
        for v in prior.get((role, i, j), ())
    ]
    mod = freight if role == freight.ROLE else lunch

    def rank(slug):
        weight = 1.0 if family not in CUSTOMERS.get(slug, ()) else 1.54
        penalty = sum(
            max(0.0, 1.0 - hypot(x - a, y - b) / 90.0) ** 2
            for a, b, c, other in neighbours
            if other == slug and abs(c - z) < 9.0
        )
        return weight * unit(
            "vendor", row["bid"], x, y, role, slug
        ) - 4.5 * penalty, slug

    value = max(("", *mod.CATALOGUE), key=rank)
    prior[role, cx, cy].append((x, y, z, value))
    return value


def supply(jobs, rows):
    """Return only required builders. Preserve the original street address order."""
    prior = defaultdict(list)
    needed = set()
    library = dict(catalogue())
    for job in sorted(jobs, key=lambda item: item["bid"]):
        row = rows[job["bid"]]
        for i, (key, pose) in enumerate(job["placements"]):
            if key not in library:
                continue
            role = key.rsplit("_", 1)[-1]
            slug = (
                _kerb(row, pose)
                if role == signals.ROLE
                else _vendor(prior, role, row, pose)
            )
            selected = PREFIX + (slug + "_" if slug else "") + role
            if key != selected:
                job["placements"][i] = [selected, pose]
            needed.add(selected)
    return {key: library[key] for key in sorted(needed)}
