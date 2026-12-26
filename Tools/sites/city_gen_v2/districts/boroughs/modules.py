"""Repeat the actual shared construction kits on a block's occupied frontages."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from math import atan2, cos, degrees, hypot, radians, sin

import numpy as np
import shapely as s
from shapely.geometry import shape

from ...quarters import wards
from ...quarters.plan import Axis
from .. import public_art, streetgoods, streetlife, street_kitchens, verge, courtyard, everyday
from ..terrace_life import tables, shade
from types import SimpleNamespace


@dataclass(frozen=True)
class Size:
    width: float
    front: float
    back: float
    height: int
    aisle: float

    def outline(self, axis, pad=0.0):
        w = self.width * 0.5 + pad
        return axis.box(-w, self.front - pad, w, self.back + pad)


# The rooms below have matching public entrances at local -Y. Finish kits,
# including the handrail projections, define the minimum receiving clearance.
SIZES = {
    "home": Size(7.5, -0.82, 5.45, 0, -1.43),
    "basin": Size(11.8, -3.76, 3.76, 0, -4.18),
    "trade": Size(5.12, -2.91, 1.6, 1, -2.22),
    "yard": Size(3.97, -2.80, 1.8, 0, -2.58),
}
for role, (width, depth, height) in {
    **streetgoods.SIZES,
    **streetlife.SIZES,
    **everyday.SIZES,
}.items():
    SIZES[role] = Size(
        width + 0.05, -0.055, depth + 0.047, 2 if height < 2.4 else 1, -1.05
    )


for role, (width, depth, height) in verge.SIZES.items():
    SIZES[role.removeprefix("ub49_")] = Size(
        width + 0.06, -0.04, depth + 0.05, 2 if height < 2.38 else 1, -1.04
    )
for name, (_, w, d, h) in courtyard.MODELS.items():
    SIZES[name.removeprefix("ub49_")] = Size(
        2 * w + 0.06, -d - 0.04, d + 0.04, 2 if h < 2.38 else 1, -d - 0.96
    )
for role, (width, depth, height) in tables.BAYS.items():
    SIZES["bay_" + role] = Size(
        width + 0.06, -0.17, depth + 0.04, 2 if height < 2.38 else 1, -1.09
    )
# A walk-up kitchen: customers, a queue and one diner on its own frontage.
SIZES["kitchen"] = Size(
    street_kitchens.UPPER[0] - street_kitchens.LOWER[0] + 0.06, -0.05, street_kitchens.UPPER[1] + 0.05, 1,
    street_kitchens.LANDING[1],
)
# What is cooked where. Every style belongs to a kind of street.
COOKS = {
    "night": ("night", "noodle", "night", "noodle"),
    "market": ("noodle", "pastry", "garden", "noodle"),
    "promenade": ("quay", "pastry", "quay", "garden"),
    "residential": ("pastry", "garden", "noodle"),
    "business": ("garden", "pastry"),
    "foundry": ("salvage", "noodle", "salvage"),
    "freight": ("salvage", "quay", "noodle"),
}
SIZES["statue"] = Size(4.63, -2.46, 2.46, 0, -3.28)


def family(key):
    if key in verge.SIZES or key in courtyard.MODELS:
        return key.removeprefix("ub49_")
    if key in public_art.EXHIBITS:
        return "statue"
    if key in street_kitchens.WORKTOPS:
        return "kitchen"
    if key.startswith(everyday.PREFIX):
        return everyday.split(key)[0]
    if key.startswith("ub49_streetgoods_"):
        last = key.split("_")[-1]
        if last in streetgoods.SIZES:
            return last
    if key.startswith("ub49_streetlife_"):
        last = key.removeprefix("ub49_streetlife_")
        if last in streetlife.SIZES:
            return last
    if key in ("ub49_square_produce", "ub49_square_tea"):
        return "trade"
    if key == "ub49_square_hoist":
        return "yard"
    return None


def inventory(edition, original):
    """Projected source poses are the first choice. Never stretch the meshes."""
    by = {}
    for key, (x, y, z, angle) in original["placements"]:
        role = family(key)
        if role:
            by.setdefault(role, []).append((key, edition.frame(x, y, angle)))
    return by


def entrances(edition, plan):
    """Extract street elevations from this particular block, including corners."""
    lines = []
    for q in plan["routes"]:
        if len(q) < 2:
            continue
        path = edition.project(s.LineString([p[:2] for p in q]))
        if path.length > 3.0:
            lines.append(path)
    return lines


def occupation(edition, role, index, stock, palette):
    sources = stock.get(role, [])
    if sources:
        # Do not repeat the donor's most conspicuous flags on every contact.
        key = sources[index % len(sources)][0]
        if key in palette:
            return key
    mode = edition.family
    draw = wards.unit("goods", edition.source, role, index, edition.profile.trade)

    def choose(options):
        return options[int(draw * len(options))]

    if role == "home":
        if mode in ("foundry", "freight"):
            style = choose(("repair", "port", "repair"))
        elif mode == "promenade":
            style = choose(("port", "hillside", "port"))
        elif edition.profile.wealth > 0.64:
            style = choose(("garden", "garden", "hillside"))
        else:
            style = choose(("hillside", "repair", "hillside"))
        return "ub49_maison_" + style
    if role == "basin":
        civic = edition.profile.wealth > 0.57 and edition.profile.industry < 0.66
        return "ub49_courtgarden_" + choose(
            ("delta", "wake") if civic else ("mist", "dew")
        )
    if role.startswith("bay_"):
        choice = SimpleNamespace(zone="", role=role[4:], mood=edition.mood)
        first = shade.part(choice)
        if first in palette:
            return first
        return choose(
            sorted(
                k
                for k in palette
                if k.startswith("ub49_streetlife_roadside_terrace_" + role[4:] + "_")
            )
        )
    if role.startswith(("quay_", "verge_")):
        return "ub49_" + role
    if role == "statue":
        raw = {
            "business": ("chimes", "orrery", "gliders"),
            "residential": ("hanginggarden", "fountain", "lanterns"),
            "promenade": ("gliders", "tideclock", "hanginggarden"),
            "foundry": ("flywheel", "tideclock"),
            "freight": ("tideclock", "flywheel"),
        }.get(mode, ("lanterns", "hanginggarden", "fountain"))
        return "ub49_square_" + choose(raw)
    if role == "kitchen":
        return street_kitchens.name(choose(COOKS[mode]))
    if role == "trade":
        return "ub49_square_" + choose(("tea", "produce"))
    if role == "yard":
        return "ub49_square_hoist"
    if role in everyday.SIZES:
        return choose(everyday.choices(role, everyday.name(role)))
    if role in streetgoods.SIZES:
        variants = sorted(k for k in palette if family(k) == role)
        if variants:
            return choose(variants)
        return "ub49_streetgoods_" + role
    return "ub49_streetlife_" + role


def programme(edition, plan, open_area, stock):
    """One address, a choice of secondary businesses and a seasonal garden."""
    kind = edition.family
    form = edition.form
    options = []
    civic = kind == "business"
    industry = kind in ("foundry", "freight")
    if civic or form in ("park", "plaza", "water"):
        options.append("basin")
    if kind in ("residential", "market", "promenade"):
        options.append("home")
    if form == "yard" or industry:
        options.append("yard")
    if form == "arcade" or kind in ("night", "market") or stock.get("trade"):
        options.append("trade")
    options.extend(
        {
            "foundry": ["home", "yard", "trade"],
            "freight": ["yard", "trade", "home"],
            "night": ["trade", "home", "trade"],
            "residential": ["home", "trade", "basin"],
            "promenade": ["trade", "basin", "yard"],
            "business": ["trade", "home", "basin"],
            "market": ["trade", "home", "trade"],
        }[kind]
    )
    # The proportions of repeated architecture derive from its source. Small
    # neighbourhoods settle for a single room if they have only one open end.
    n = max(
        1,
        min(
            6,
            int(
                (
                    plan["wings"] * 0.31
                    + plan["cafes"] * 0.21
                    + plan["shops"] * 0.026
                    + 1.5
                )
                * (0.45 + 0.55 * edition.profile.density)
            ),
            int(open_area / 660.0 + 1),
        ),
    )
    if open_area > 2800.0:
        n = max(n, min(6, int(open_area / 880.0) + 1))
    options = (options + options[1:])[:n]
    # Every other stall cooks. Night streets and markets start with a kitchen.
    stalls = [i for i, k in enumerate(options) if k == "trade"]
    first = 0 if kind in ("night", "market") or wards.unit("cook", edition.source, open_area) < 0.5 else 1
    for i in stalls[first::2]:
        options[i] = "kitchen"
    return options


def centreline(lines):
    for line in lines:
        for a, b in zip(line.coords, list(line.coords)[1:]):
            x, y = a[:2]
            u, v = b[0] - x, b[1] - y
            length = hypot(u, v)
            if length > 1.6:
                yield Axis(x, y, degrees(atan2(v, u))), length
