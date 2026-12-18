"""Add point-of-sale furniture after the independent shop lots are final.

No freestanding support or floor insert. The envelope beyond the shop front
is checked against nearby buildings, attachments and prior fittings. Side
returns are opt-in because only the street planner knows the through paths.
"""

from __future__ import annotations

from math import hypot

import shapely as s

from ..quarters.canopies import Fixture
from ..quarters.plan import Axis
from ..quarters.wards import STYLES, unit
from . import catalogue as cat


# Nearby properties share an industry and a maintenance regime. At street
# level keep the supply side of a port distinct from its dressed front.
PREFER = {
    "council": ("optics", "palms", "harvest", "shade_garden"),
    "bourse": ("optics", "folds", "brothware", "quilt", "mail"),
    "terrace": ("optics", "palms", "herbs", "shade_garden", "quilt"),
    "quay": ("brothware", "optics", "palms", "shade_garden", "seafood"),
    "lantern": ("herbs", "brothware", "washing", "courier", "taps"),
    "kitchen": ("herbs", "broth", "pantry", "seafood", "taps"),
    "pottery": ("folds", "palms", "taps", "quilt", "harvest"),
    "bazaar": ("herbs", "washing", "broth", "pantry", "draper", "splice"),
    "pier": ("washing", "seafood", "herbs", "slip", "courier", "belts"),
    "tackle": ("rims", "turn", "seafood", "bypass", "slip", "washing", "belts"),
    "freight": ("mail", "courier", "check", "sluice", "turn"),
    "hangar": ("dynamos", "mail", "splice", "turn", "repairman", "bypass"),
    "works": ("rims", "belts", "turn", "repairman", "check", "sluice"),
    "kiln": ("dynamos", "splice", "bypass", "turn", "patches", "slip"),
    "after": ("broth", "pantry", "folds", "washing", "patches", "bypass"),
    "spark": ("brothware", "patches", "dynamos", "splice", "check", "sluice"),
}
ZONES = {
    "neon_underworld": "after",
    "maritime_harbor": "pier",
    "east_foundry": "works",
    "capitol_civic": "council",
    "midtown_residential": "lantern",
    "grand_starport": "freight",
    "hillside_oldtown": "pottery",
}


def fits(b, city, host, item, booked):
    """The host and in-bay fittings have been checked on their actual GLBs.

    Clip the occupied floor envelope to the exposed part of the ornament.
    A full bounding box would forbid a return above a counter or let a
    small sign above a shelf take up the depth of the whole restaurant.
    """
    art = city.lib.arts
    box = item.footprint(art)
    if hasattr(b, "plot") and not b.plot.covers(box):
        return False
    outside = box.difference(host.shape.buffer(0.002))
    if outside.is_empty:
        return True
    if any(other is not host and outside.intersects(other.shape) for other in b.parcels):
        return False
    if hasattr(b, "hard_tree") and b.hard_tree.query(outside, predicate="intersects").size:
        return False
    if hasattr(city, "site") and hasattr(b, "i"):
        ceiling = art[item.key]["bounds_max"][2]
        walls = city.site.overhead.shapes(city.site, b.i, ceiling + 0.01, min_z=-0.76)
        if s.intersects(walls, outside).any():
            return False
    for prior in booked:
        if prior.key not in art:
            continue
        if prior.key.startswith(("nl41_cape", "nl41_word_")) and prior.origin() == item.origin():
            # Verified against every compatible awning and letter stroke.
            continue
        data = art[prior.key]
        if (
            prior.z + data["bounds_min"][2] > item.z + art[item.key]["bounds_max"][2] + 0.006
            or prior.z + data["bounds_max"][2] < item.z + art[item.key]["bounds_min"][2] - 0.006
        ):
            continue
        if outside.intersects(prior.footprint(art)):
            return False
    return True


def eligible(city, b, extra, return_clear=None, *, steam=True):
    """Use the host pivot. The callback receives the parcel, not its centre.

    A missing callback disables side returns. Within a block, repeated
    versions need a full shop run of space between them. Selection depends
    on location, never ordering in the placement tape or address numbering.
    """
    quarter = getattr(city, "wards", {}).get(b.id) or STYLES[ZONES[b.zone]]
    preferred = PREFER[quarter.trade]
    hosts = [
        p for p in b.parcels if p.kind == "booth" and p.key.startswith("nl41_") and p.key[5:] in cat.FRONTS
    ]
    emitted = []
    occupied = {p.origin() for p in extra if p.key.startswith(cat.PREFIX)}
    for q in sorted(hosts, key=lambda p: (p.origin(), p.key)):
        if q.origin() in occupied:
            continue
        x, y, h, angle = q.origin()
        frame = Axis(x, y, angle)
        location = (b.id, q.key, round(x, 2), round(y, 2), round(h, 2))
        host = q.key[5:]

        def fitting(style):
            part = cat.key(style)
            meta = city.lib.arts[part]
            if meta["host"] != q.key:
                raise ValueError("Unexpected merchant binding " + part)
            return Fixture(b.id, part, frame, h, q.address, "merchant")

        for role, table in (("front", cat.FRONTS), ("return", cat.RETURNS)):
            if host not in table:
                continue
            if role == "return" and (not return_clear or not return_clear(q)):
                continue
            options = table[host]
            order = sorted(options, key=lambda k: unit(location, k) + 0.38 * (k in preferred), reverse=True)
            for style in order:
                business = style in preferred
                chance = 0.36 + quarter.density * 0.45 + 0.18 * business
                if role == "return":
                    chance += 0.13
                if unit(location, "open", role) > chance:
                    continue
                item = fitting(style)
                if any(
                    prior.key == item.key and hypot(x - prior.axis.x, y - prior.axis.y) < 35.0
                    for prior in [*extra, *emitted]
                ):
                    continue
                if not fits(b, city, q, item, [*extra, *emitted]):
                    continue
                emitted.append(item)
                if steam and style in cat.HOT:
                    emitted.append(fitting(cat.VAPOR))
                break
        occupied.add(q.origin())
    return emitted
