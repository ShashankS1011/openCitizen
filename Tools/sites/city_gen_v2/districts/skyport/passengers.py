"""Measured customer, crew and seat paths through the departures hall.

As with pavement cafés, a visit starts at its stopping place and runs to
the public street. Its other slots have their own signed connections. The
service desk may only be reached from behind by walking around the end.
"""

from __future__ import annotations

from statistics import mean

import numpy as np

from ...urban_blocks.verify.layout import Walk
from .. import vendors, walkways
from .access import BLOCK, CROSS_AISLE
from .canopy import PLATFORM
from .seating import CUSHION, PITCH
from .terminal import PREFIX, VENUES, layout

DEMAND = {
    "tea": (0.914, 0.733),
    "ticket": (0.887, 0.677),
    "waiting": (0.812, 0.649),
    "claim": (0.69, 0.579),
}


def _stops(role):
    """Use, contact, approach, facing, seat height and walk around the counter."""
    if role in ("tea", "ticket"):
        yield "customer", (0.0, -0.492), (0.0, -0.864), 1, 0.0, ()
        yield "queue", (0.996, -1.029), (1.301, -1.296), 1, 0.0, ()
        yield "staff", (-0.16, 1.424), (-0.911, 1.424), -1, 0.0, ((-3.064, 1.424), (-3.064, -0.526))
    elif role == "carousel":
        for x in (-0.826, 0.826):
            yield "stand", (x, -0.597), (x, -0.782), 1, 0.0, ()
    else:
        for x in (0.0, -PITCH, PITCH):
            yield "seat", (x, 0.29), (x, -0.711), -1, CUSHION, ()


def _branches(frame, item):
    def site(xy):
        return np.round(frame.world(*item.axis.xy(*xy), PLATFORM), 5).tolist()

    c, t = frame.axis.rotation
    facing = 1.0 if item.yaw == 0.0 else -1.0
    for use, contact, approach, sign, height, bends in _stops(item.role):
        start = site(approach)
        path = [start, *(site(q) for q in bends)]
        x, _ = item.axis.xy(*(bends[-1] if bends else approach))
        path.append(np.round(frame.world(x, CROSS_AISLE, 0.086), 5).tolist())
        slot = dict(
            use=use,
            point=site(contact),
            approach=start,
            seat_height=height,
            facing=[round(-t * sign * facing, 6), round(c * sign * facing, 6), 0.0],
        )
        yield slot, np.array(path)


def plan(frame, job, first):
    """Derive neighbourhood attributes from the lot's actual measured activity."""
    context = job.get("activity", ())
    if not context:
        raise ValueError("Skyport block has no neighbourhood activity")
    district, trade = context[0]["district"], context[0]["trade"]
    wealth = round(mean(p["wealth"] for p in context), 4)
    seediness = round(mean(p["seediness"] for p in context), 4)
    places = []
    walks = []
    labels = []
    for i, v in enumerate(q for q in layout(frame) if q.role in VENUES):
        key = {"seats": "waiting", "quiet": "waiting", "carousel": "claim"}.get(v.role, v.role)
        slots = []
        walk = first + len(walks)
        for k, (slot, path) in enumerate(_branches(frame, v)):
            slots.append(slot)
            label = "visit apron" if not k else "apron"
            labels.append(f"{label} {key} {i} {slot['use']} {k}")
            walks.append(Walk(first + len(walks), 15, path, None))
        day, night = DEMAND[key]
        places.append(
            dict(
                id=f"{BLOCK}/terminal/{i}",
                block=BLOCK,
                kind=key,
                district=district,
                trade=trade,
                wealth=wealth,
                seediness=seediness,
                day=day,
                night=night,
                walk=walk,
                slots=slots,
            )
        )
    return walks, labels, places


def connect(frame, job, district, first, fixtures, check):
    expected = [p.stamp(frame) for p in layout(frame)]
    if [p for p in job["placements"] if p[0].startswith(PREFIX)] != expected or sorted(
        [k, r[2:]] for k, r, _ in fixtures if k.startswith(PREFIX)
    ) != sorted(expected):
        raise ValueError("Skyport hall and passenger services disagree")
    walks, names, places = plan(frame, job, len(job["walks"]))
    check(district.scene(walks), walks)
    if issues := vendors.validate(district, places):
        raise ValueError(("Inaccessible skyport activity", issues[0]))
    # Test the junctions using only the proposed stop branches and the
    # signed transverse spine. Other streets cannot mask a missed spur.
    route = first + 3
    paths = {route: walkways._points(job["walks"][route])}
    for w in walks:
        paths[w.index] = [tuple(p) for p in w.points]
    walkways._junctions(paths, set(paths), paths[route][0])
    job["labels"].extend(names)
    job["walks"].extend([BLOCK, 15, *w.points.flatten().tolist()] for w in walks)
    job["activity"] = [*job["activity"], *places]
