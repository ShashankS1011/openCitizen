"""Join real ramp exits to the lot's public through street in both directions."""

from __future__ import annotations

from dataclasses import replace
from math import ceil

import numpy as np

from ...urban_blocks.verify.layout import Walk
from ...urban_blocks.verify.replay import measure
from .._walk_scene import District
from ..crossings import _validate
from ..crossings_grade import floor_gaps
from .access import BLOCK, CROSS_AISLE, TAIL, access
from .thresholds import KEYS, PROFILES, RUN, placements

PREFIX = "apron "


def _check(scene, walks):
    both = []
    for w in walks:
        if next(floor_gaps(scene, w.points), None) is not None:
            raise ValueError(("Unsupported skyport step", w.index))
        slope = np.diff(w.points, axis=0)
        spans = np.linalg.norm(slope[:, :2], axis=1)
        if (spans < 0.001).any() or (abs(slope[:, 2]) > 0.58 * spans + 0.00002).any():
            raise ValueError(("Steep or duplicate skyport step", w.index))
        # Subdivide into the same level physical probes as the traveller
        # takes across the pad lip. Check the original segments as shipped.
        dense = []
        for p, q, length in zip(w.points, w.points[1:], spans):
            dense.extend(np.linspace(p, q, max(1, ceil(length / 0.08)) + 1)[:-1])
        dense.append(w.points[-1])
        for path in (w.points, np.array(dense)):
            both.extend((replace(w, points=path), replace(w, points=path[::-1])))
    result = measure(scene, both)
    if result["failures"]:
        raise ValueError(("Blocked skyport passage", result["failures"][0]))


def _point(frame, x, y, h):
    return np.round(frame.world(x, y, h), 5)


def _fit(district, points):
    path = np.array(points, float).round(5)
    result, issue = _validate(district, path[:1], path[-1:], path[1:-1])
    if result is None:
        raise ValueError(("Cannot fit passenger lane", issue, points[0], points[-1]))
    return result


def fitted(frame, district):
    paths = []
    stations = []
    for e in frame.exits:
        x = e.x
        stop = _point(frame, x, CROSS_AISLE, 0.086)
        stations.append(stop)
        # These are survey seeds at changes in material and slope on the
        # original apron. The final profile is sampled on the loaded GLBs.
        early = [
            _point(frame, x, y, h) for y, h in ((-8.45, 0.18), (-6.65, 0.20), (8.8, 0.20), (10.8, 0.08))
        ]
        late = []
        for _, y, top, low in reversed(PROFILES):
            late.extend(
                _point(frame, x, y + t, h)
                for t, h in ((-0.2, top - 0.006), (0.0, top), (RUN, low), (RUN + 0.115, low - 0.005))
            )
        start = _fit(district, [e.ramp_foot, *early, stop])
        end = _fit(district, [stop, *late, e.tie])
        path = np.vstack([start, end[1:]])
        if not np.array_equal(path[[0, -1]], [e.ramp_foot, e.tie]):
            raise ValueError(f"Moved endpoints at {e.name}")
        paths.append(path)
    paths.append(
        np.array(
            [
                _point(frame, frame.exits[0].x - TAIL, CROSS_AISLE, 0.086),
                *stations,
                _point(frame, frame.exits[-1].x + TAIL, CROSS_AISLE, 0.086),
            ]
        )
    )
    checks = [Walk(i, 15, p, None) for i, p in enumerate(paths)]
    _check(district.scene(checks), checks)
    return paths


def connect(data, jobs, *, folders=()):
    """Append signed group 15 street branches without creating pad spawn points.

    The terminal splittings are performed by walkways._junctions on the actual
    street. The passenger aisle uses the very same spatial knots as the lanes.
    """
    frame = access(jobs)
    if frame is None:
        return []
    (job,) = (b for b in jobs if b["bid"] == BLOCK)
    if any(v.startswith(PREFIX) for v in job["labels"]):
        raise ValueError("Skyport lanes already present")
    expected = placements(frame)
    if [p for p in job["placements"] if p[0] in KEYS] != expected:
        raise ValueError("Missing or shifted skyport thresholds")
    keys = data["block_part_ids"]
    fixtures = [(keys[r[0]], r, f"quarter[{i}]") for i, r in enumerate(data["instances"])]
    if sorted([key, r[2:]] for key, r, _ in fixtures if key in KEYS) != sorted(expected):
        raise ValueError("Skyport bearings do not match the assembled mesh instances")
    removed = {r[0] for r in data["renewal"]["rows"]}
    district = District(
        folders,
        fixtures,
        removed,
        data["concourse_floors"],
        True,
        refits=data.get("span_refits", ()),
        fixtures=data.get("fixture_refits", ()),
    )
    paths = fitted(frame, district)
    labels = [e.name for e in frame.exits] + ["concourse"]
    first = len(job["walks"])
    for name, p in zip(labels, paths, strict=True):
        job["walks"].append([BLOCK, 15, *p.flatten().tolist()])
        job["labels"].append(PREFIX + name)
    from . import passengers

    passengers.connect(frame, job, district, first, fixtures, _check)
    # Walk and street are lot-local journey indices until the manifest has
    # assigned final row offsets. Keep site coordinates for independent checks.
    return [
        dict(
            block=BLOCK,
            pad=e.index,
            name=e.name,
            ramp_foot=e.ramp_foot,
            tie=e.tie,
            walk=first + k,
            street=e.street,
            step=e.step,
        )
        for k, e in enumerate(frame.exits)
    ]
