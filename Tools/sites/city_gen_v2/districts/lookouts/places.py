"""Place shaded seating, public instruments and coffee tables on open galleries."""

from __future__ import annotations

from collections import Counter
from types import SimpleNamespace

import numpy as np

from ...quarters import wards
from ...urban_blocks.plans import Axis
from .. import aisle_clearance as ac, aisles, podia, street_trade, streetscape, walkways
from ..podia import joint
from ..terrace_life import shade
from .fixtures import Setting


def choose(zone, row, previous=()):
    """Vary the activity by neighbourhood, sightline and space at each rail."""
    bid = row["bid"]
    x, y, _, angle = row["pose"]
    w = row["width"]
    t = wards.local(zone, bid, x, y)
    site = SimpleNamespace(zone=zone, climate=t, axis=Axis(x, y, angle))
    site.mood = street_trade.sample(site)
    style = shade.style(site)
    toss = wards.unit("gallery view", bid, row["pair"], row["slot"])
    if w < 6:
        kind = "loge"
    elif row["focus"] == "court":
        # Eating and planted breaks on the inside of a mill or yard.
        kind = "grove" if toss < 0.38 else "tea"
    elif zone == "maritime_harbor":
        kind = "navigation" if toss < 0.55 else "lens"
    elif zone == "grand_starport":
        kind = "lens"
    elif row["slot"] or site.mood.family in ("market", "night"):
        kind = "tea" if toss < 0.73 else "navigation"
    else:
        kind = "lens" if toss < 0.43 else "grove" if toss < 0.68 else "tea"
    if kind in previous and w >= 6.0:
        # One long roof may have two stops. Reserve a different view and use.
        choices = (
            ("tea", "grove")
            if row["focus"] == "court"
            else ("navigation", "lens", "grove", "tea")
        )
        kind = next((choice for choice in choices if choice not in previous), kind)
    face = 1 if wards.unit(bid, row["pair"], row["slot"], "view east") < 0.5 else -1
    return Setting(w, row["depth"], kind, style, face), site


def add(job, row, style, site):
    """Keep one central approach with a short signed spur for each occupied slot."""
    bid = job["bid"]
    ident = f"{bid}/gallery/{row['pair']}-{row['slot']}"
    source, k = row["knot"]
    path = row["approach"]
    base = job["walks"][source]
    if (
        bid != row["bid"]
        or base[1] != 14
        or tuple(path[0]) != walkways._points(base)[k]
        or any(p["id"] == ident for p in job.get("activity", ()))
    ):
        raise ValueError(("Repeated or unconnected lookout", ident))
    axis = site.axis
    z = row["pose"][2]
    stops = list(style.stops())
    slots = [s.at(axis, z) for s in stops]
    # Opposite ends of a seat differ by sin(pi) in the projected frame.
    # A shared turn must occur just once in the signed route.
    turns = {
        round(s.stand[1], 8): [round(v, 5) for v in (*axis.xy(0.0, s.stand[1]), z)]
        for s in stops
    }
    trunk = [*path, *(turns[y] for y in sorted(turns))]
    links = [
        [turns[round(s.stand[1], 8)], end["approach"]]
        for s, end in zip(stops, slots, strict=True)
    ]
    start = len(job["walks"])
    for i, line in enumerate([trunk, *links]):
        job["walks"].append([bid, 14, *np.ravel(line).tolist()])
        job["labels"].append(f"gallery rest {row['pair']}-{row['slot']} branch {i}")
    mood = site.mood
    day, night = streetscape.HOURS[mood.family]
    weight = 0.51 + 0.49 * mood.activity
    place = dict(
        id=ident,
        block=bid,
        kind=style.use,
        district=site.zone,
        trade=site.climate.trade,
        wealth=round(mood.wealth, 4),
        seediness=mood.seediness,
        day=round(day * weight, 4),
        night=round(night * weight, 4),
        walk=start,
        slots=slots,
    )
    job.setdefault("activity", []).append(place)
    pose = [style.key, row["pose"]]
    job["placements"].append(pose)
    return place, pose


def arrange(jobs, plans, rows):
    labels = {j["bid"]: j for j in jobs}
    zones = {p["bid"]: p["zone"] for p in plans}
    parts, poses, report = {}, [], []
    for row in rows:
        bid = row["bid"]
        prior = {p["use"] for p in report if p["bid"] == bid}
        style, site = choose(zones[bid], row, prior)
        if style != parts.setdefault(style.key, style):
            raise ValueError(("Deck variant collision", style.key))
        place, pose = add(labels[bid], row, style, site)
        report.append(
            dict(
                row, part=style.key, stop=place["id"], walk=place["walk"], use=style.use
            )
        )
        poses.append(pose)
    return parts, poses, report


def prove(data, jobs, report, folders):
    """Recheck the complete exported walks against both poses and visible detail."""
    if not report:
        return {}
    district = podia.scene(data, folders)
    busy = ac.Occupants(jobs)
    art = ac.Furnishings(district, jobs)
    blocks = {j["bid"]: j for j in jobs}
    counts = Counter()
    for row in report:
        job = blocks[row["bid"]]
        place = next(p for p in job["activity"] if p["id"] == row["stop"])
        first = place["walk"]
        slots = place["slots"]
        points = [
            np.asarray(walkways._points(line))
            for line in job["walks"][first : first + 1 + len(slots)]
        ]
        sweep = [(None, points[0])]
        for i, (slot, branch) in enumerate(zip(slots, points[1:], strict=True)):
            if not np.array_equal(branch[-1], slot["approach"]):
                raise ValueError(("Approach offset", place["id"], i))
            sweep.append(((place["id"], i), aisles._sweep(slot, branch[::-1])))
            counts[slot["use"]] += 1
        scene = district.scene([ac.Walk(0, 14, p, None) for _, p in sweep])
        for ident, p in sweep:
            reason = ac.assess(scene, art, busy, ident, p)
            if reason or not joint._both(scene, p):
                raise ValueError(
                    ("Obstructed furnished gallery", row["stop"], ident, reason)
                )
            counts["legs"] += 2 * (len(p) - 1)
        counts["walks"] += len(sweep)
    if list(district.assets.changed()):
        raise ValueError("Changed sources while checking lookout paths")
    return dict(counts)
