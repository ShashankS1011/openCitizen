"""Prove river walks against both the new structure and existing quays."""

from __future__ import annotations

import math
import numpy as np

from ..crossings_grade import floor_gaps
from ...urban_blocks.verify.layout import Walk
from ...urban_blocks.verify.replay import contact, measure
from . import pockets, PREFIX


def routes(river, bank):
    """Two playable lanes plus a centre line. Return in the other lane."""
    sign = bank.sign
    turnout = pockets(river, sign)
    detour = river.theme == "siding" and sign > 0

    def track(x):
        # The high-line walk widens steadily from a narrow skew mitre.
        return -0.829 - 0.341 * min(1.0, (x - bank.x) / 77.0) if detour else -1.27

    def route(pairs, shift):
        return np.array([river.edge(sign, x, y + shift, 0.016) for x, y in pairs])

    a, b = bank.start + 0.28, bank.stop - 0.28
    if river.theme == "fan" and sign < 0:
        # Keep both lanes between the curb and the cistern at the south quay.
        pairs = [(a,-2.69),(17.14,-2.69),(21.8,-1.27)]
    else:
        pairs = [(a, track(a))]
    if detour:
        pairs += [
            (99.0, track(99.0)),
            (102.0, -0.876),
            (104.5, 0.687),
            (108.5, 2.916),
            (119.4, 2.916),
            (123.0, 0.575),
            (126.6, -1.13),
        ]
    pairs.append((b, track(b)))
    yield "walk", route(pairs, 0.0)
    yield "out", route(pairs, 0.274)
    yield "back", route(pairs, -0.274)[::-1].copy()
    if turnout and not detour:
        x0, x1 = turnout
        yield "window", route(
            [(x0, -1.27), (x0 + 4.84, 1.59), ((x0 + x1) * 0.5, 1.797), (x1 - 4.84, 1.59), (x1, -1.27)], 0.0
        )


def prove(district, river, bank):
    items = list(routes(river, bank))
    paths = [Walk(i, 15, pts, None) for i, (_, pts) in enumerate(items)]
    mesh = district.scene(paths)
    result = measure(mesh, paths)
    gaps = [
        (i, j, round(float(s), 6), round(float(t), 6))
        for i, (_, points) in enumerate(items)
        for j, s, t in floor_gaps(mesh, points)
    ]
    if gaps or result["failures"]:
        raise ValueError(("River path failed", river.theme, bank.sign, gaps[:4], result["failures"][:2]))
    return dict(
        theme=river.theme,
        side=bank.sign,
        from_m=bank.start,
        to_m=bank.stop,
        gaps=gaps,
        paths={name: points.round(5).tolist() for name, points in items},
        **result,
    )


def outlook(r):
    """Eye and target in the street frame except on-foot eyes, which are relative to a kerb."""
    a, b = r.common
    span = b - a
    mid = (a + b) * 0.5
    if r.theme == "fan":
        base = a + span * 0.373
        yield "Crossing the estuary", 0, (a - 19.0, -119.0, 66.0), (base + 11.0, 0.0, 13.0), 72
        yield "Stay cables", 1, (base - 53.0, -1.19), (base + 5.0, 6.0, 10.8), 78
        yield "Viewing platform", 1, (base - 20.74, -1.31), (base - 11.0, 16.55, 1.58), 78
        yield "Beneath the portal", -1, (base + 12.53, -1.56), (base - 17.0, -7.0, 3.06), 81
    elif r.theme == "arch":
        yield "The bowstring", 0, (b + 4.82, -100.0, 31.0), (mid, -2.0, 8.45), 71
        yield "Under the arch", -1, (b - 12.0, -1.17), (b - 42.0, -8.0, 6.14), 80
        yield "River level", 0, (a + 0.193 * span, 48.0, -3.6), (mid, 8.0, 7.0), 75
    elif r.theme == "siding":
        yield "Rail transfer", 0, (a + 17.0, 79.0, 32.0), (mid + 11.0, 4.0, 2.1), 77
        yield "High line approach", 1, (99.0, -1.11), (110.1, 16.0, 1.39), 80
        yield "Beyond the pier", 1, (110.0, 2.916), (122.0, 15.86, 1.74), 77
    elif r.theme == "truss":
        yield "Yard crossing", 0, (b, -75.0, 19.0), (mid + 4.0, 0.0, 0.1), 72
        yield "Lattice walk", -1, (a + 2.0, -1.19), (mid, -7.0, 2.81), 80
        yield "Telescope pier", -1, (mid - 19.0, -0.98), (mid - 11.86, -17.0, 1.6), 79


def frame(city, r, sign, station, target):
    aim = np.array(r.site(*target))
    if sign:
        pos = np.array(r.edge(sign, *station, 0.015))
        eye = pos + [0.0, 0.0, 1.61]
    else:
        eye = np.array(r.site(*station))
        pos = eye
    mesh = city.scene([Walk(0, 15, np.stack([pos, eye, aim]), None)])
    floor = -1.0
    if sign:
        dz = contact(mesh, pos[None])[0]
        if not abs(dz) < 0.079:
            raise ValueError(("No floor under river walk", r.theme, station))
        eye[2] += dz
        floor = round(float(pos[2] + dz), 5)
    distance = math.dist(eye, aim)
    hit, k = mesh.ray(eye, aim - eye, distance)
    if k is not None and (
        hit < 2.0 or (hit < 0.73 * distance and not mesh.owner(k).key.startswith(PREFIX))
    ):
        raise ValueError(("Riverside view obstructed", r.theme, station, mesh.who(k), hit, distance))
    return eye, aim, floor


def review(district, rivers, plans, chapter):
    views, notes, report = [], [], []
    for river in rivers:
        for side in (river.left, river.right):
            report.append(prove(district, river, side))
        for subject, sign, station, target, fov in outlook(river):
            eye, aim, floor = frame(district, river, sign, station, target)
            shot = 564 + len(views)
            if not (564 <= shot <= 576 and chapter >= 1):
                raise ValueError("Too many river stills")
            bid = min(plans, key=lambda p: math.dist(aim[:2], p["centre"][:2]))["bid"]
            views.append(
                [
                    shot + 1000 * (chapter - 1),
                    bid,
                    *(round(float(d), 5) for d in (*eye, *aim)),
                    *([0] * 6),
                    fov,
                    floor,
                ]
            )
            notes.append(
                dict(id=shot, bid=bid, subject=subject, route="river " + river.theme, district=chapter)
            )
    return views, notes, report
