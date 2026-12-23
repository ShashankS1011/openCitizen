"""QA views from the skyport's signed stops, with a single flyover for context."""

from __future__ import annotations

import numpy as np

from ...urban_blocks.verify.layout import Walk
from ...urban_blocks.verify.replay import contact
from .access import BLOCK, CROSS_AISLE, access
from .terminal import PREFIX, layout


def _shots(frame):
    left, mid, _ = frame.exits
    aisle = "apron concourse"
    yield "Western approach", "apron " + left.name, 0.0, (left.x + 0.86, 19.01, 2.27), 74
    yield "The departures hall", aisle, -7.8, (-23.0, 21.0, 1.52), 76
    yield "Central instrument", aisle, -5.1, (mid.x, CROSS_AISLE, 3.181), 73
    yield "At the gate", "apron " + left.name, 9.1, (left.x - 0.526, 22.0, 1.95), 78
    models = list(layout(frame))
    # Pick counters on opposite sides of the central departure gate.
    for role, centre, shift, label, z in (
        ("tea", -14.0, -3.181, "Tea before boarding", 1.465),
        ("ticket", 14.0, -3.351, "Ticket office", 1.485),
        ("quiet", -28.0, 4.09, "Charging lounge", 1.026),
        ("carousel", -28.0, 2.18, "Baggage collection", 1.12),
    ):
        seat = min((p for p in models if p.role == role), key=lambda p: abs(p.x - centre))
        target = seat.axis.xy(0.0, 0.362 if role != "carousel" else 0.765)
        yield label, aisle, seat.x + shift, (*target, z), 74
    yield "City entrance", "apron " + mid.name, 37.19, (mid.x, 22.0, 2.504), 79
    yield "Open service aisle", "apron " + mid.name, 10.94, (-14.66, 20.14, 2.84), 82
    yield "Apron from above", None, (-53.0, -37.0, 15.6), (-11.0, 17.0, 2.7), 81


def _station(frame, job, route, t):
    row = job["walks"][job["labels"].index(route)]
    p = np.asarray(row[2:]).reshape(-1, 3)
    if route != "apron concourse" and t == 0.0:
        return p[0]
    k = 0 if route == "apron concourse" else 1
    v = np.array([frame.local(q)[k] for q in p])
    if not (np.diff(v) > 0.0).all() or not v[0] <= t <= v[-1]:
        raise ValueError(("Invalid skyport photo station", route, t))
    i = max(0, np.searchsorted(v, t) - 1)
    return p[i] + (p[i + 1] - p[i]) * (t - v[i]) / (v[i + 1] - v[i])


def frames(district, jobs, chapter, first=564):
    """Use inside District.integrate's photograph callback, beside bridge_views.frames."""
    frame = access(jobs)
    if frame is None:
        return [], []
    (job,) = (j for j in jobs if j["bid"] == BLOCK)
    views, notes = [], []
    for shot, (subject, route, t, target, angle) in enumerate(_shots(frame), first):
        if not 564 <= shot <= 576 or chapter < 1:
            raise ValueError("Skyport stills exceed the requested QA chapter")
        if route:
            foot = _station(frame, job, route, t)
            eye = foot + [0.0, 0.0, 1.59]
            floor = round(float(foot[2]), 5)
        else:
            eye = np.array(frame.world(*t))
            floor = -1.0
        aim = np.array(frame.world(*target))
        delta = aim - eye
        length = np.linalg.norm(delta)
        scene = district.scene([Walk(shot, 15, np.stack((foot, eye, aim) if route else (eye, aim)), None)])
        if route and abs(contact(scene, foot[None])[0]) > 0.065:
            raise ValueError(("Off walkway at skyport camera", subject))
        d, k = scene.ray(eye, delta, length)
        if k is not None and (d < 1.2 or d < length - 1.6 and not scene.owner(k).key.startswith(PREFIX)):
            raise ValueError(("Skyport camera occluded", subject, scene.who(k)))
        views.append(
            [
                shot + 1000 * (chapter - 1),
                BLOCK,
                *(round(float(n), 5) for n in (*eye, *aim)),
                *([0] * 6),
                angle,
                floor,
            ]
        )
        notes.append(dict(id=shot, bid=BLOCK, subject=subject, route=route or "skyport", district=chapter))
    return views, notes
