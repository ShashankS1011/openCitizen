"""Mirror SpaceQuarterSurvey::Paths on CPU using the generated triangle meshes.

The character probe uses the game's 34 cm radius and 1.76 m full height.
The separate design pass uses a wider capsule and continuous floor intervals.
"""

from __future__ import annotations

from collections import Counter
import math
import numpy as np

from .geometry import body_hits, rounded
from . import layout

RADIUS = 0.34
HEIGHT = 1.76
SHOE = 0.06
SETBACK = 0.36
REACH = 0.76


class Reaches:
    """Report the closest actual contact at every explicitly served counter."""

    def __init__(self):
        self.by_key = Counter()
        self.distances = []
        self.failures = []

    def test(self, scene, service, label):
        a, b = service.start, service.limit
        span = math.dist(a, b)
        if span < 0.96 or a[2] != b[2]:
            raise ValueError(f"Invalid last service leg for {label}")
        self.by_key[service.key] += 1
        approach = np.subtract(b, a) / span
        stop = np.asarray(b) - SETBACK * approach
        distance, face = scene.ray(stop + [0.0, 0.0, 0.70], approach, REACH)
        if face is not None:
            self.distances.append(distance)
        if face is None or scene.owner(face).key != service.key or distance < RADIUS:
            self.failures.append(
                dict(
                    kind="reach",
                    label=label,
                    expected=service.key,
                    owner=scene.who(face) if face is not None else None,
                    distance_m=distance,
                    standing=rounded(stop),
                )
            )
        return stop

    def summary(self):
        return dict(
            tested=sum(self.by_key.values()),
            by_key=dict(self.by_key),
            missed=len(self.failures),
            nearest_m=min(self.distances, default=None),
            farthest_m=max(self.distances, default=None),
        )


def contact(scene, points):
    """First vertical intersection over the full UE probe range, including roofs."""
    ix = scene.box(points.min(0) - [0.0001, 0.0001, 0.61], points.max(0) + [0.0001, 0.0001, 0.42])
    tri = scene.tri[ix]
    v = tri[:, 1] - tri[:, 0]
    u = tri[:, 2] - tri[:, 0]
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    select = abs(det) > 1.0e-10
    if not select.any():
        return np.full(len(points), -np.inf)
    tri, u, v, det = tri[select], u[select], v[select], det[select]
    px = points[:, None, 0] - tri[None, :, 0, 0]
    py = points[:, None, 1] - tri[None, :, 0, 1]
    a = (px * v[:, 1] - py * v[:, 0]) / det
    b = (py * u[:, 0] - px * u[:, 1]) / det
    dz = tri[None, :, 0, 2] + a * u[:, 2] + b * v[:, 2] - points[:, None, 2]
    valid = (a >= -1.0e-9) & (b >= -1.0e-9) & (a + b <= 1.000000001) & (dz >= -0.61) & (dz <= 0.42)
    return np.where(valid, dz, -np.inf).max(1)


def replay(scene, source, *, group=None):
    data, _ = layout.read(source)
    return measure(scene, layout.walks(scene, data, group))


def measure(scene, walks):
    occupied = {}
    checks = []
    references = []
    issues = []
    reaches = Reaches()
    floors = {}
    samples = 0
    routes = Counter()
    for ordinal, walk in enumerate(walks, 1):
        routes[walk.group] += 1
        pts = walk.points
        delta = np.diff(pts, axis=0)
        grade = np.minimum(
            1.0, abs(delta[:, 2]) / np.maximum(0.01, np.linalg.norm(delta[:, :2], axis=1))
        )
        lift = RADIUS * (np.sqrt(1.0 + grade**2) - 1.0)
        offsets = SHOE + np.maximum(np.r_[0.0, lift], np.r_[lift, 0.0])
        for j, (a, b) in enumerate(zip(pts, pts[1:])):
            # Keep both original row indices and engine-style numeric sections.
            where = dict(index=walk.index, ordinal=ordinal, group=walk.group, section=5 + 3 * j)
            span = math.dist(a, b)
            if span < 0.001:
                issues.append(dict(kind="zero_step", **where))
                continue
            floor_key = (tuple(a), tuple(b))
            if floor_key not in floors:
                steps = max(1, math.ceil(span / 0.9))
                floors[floor_key] = contact(scene, np.linspace(a, b, steps + 1))
            gaps = floors[floor_key]
            first = int(j > 0)
            samples += len(gaps) - first
            lost = np.flatnonzero((gaps[first:] < -0.14) | (gaps[first:] > 0.16))
            if len(lost):
                k = int(lost[0] + first)
                issues.append(
                    dict(
                        kind="unsupported",
                        count=len(lost),
                        point=rounded(a + (b - a) * k / (len(gaps) - 1)),
                        gap_m=float(gaps[k]) if np.isfinite(gaps[k]) else None,
                        **where,
                    )
                )
            start = a + [0.0, 0.0, offsets[j]]
            if walk.service and j == len(pts) - 2:
                b = reaches.test(scene, walk.service, walk.index)
            end = b + [0.0, 0.0, offsets[j + 1]]
            key = tuple(start), tuple(end)
            # Shared streets can occur on hundreds of named journeys. Test the
            # exact segment once and retain every affected route in the report.
            if key not in occupied:
                occupied[key] = len(checks)
                checks.append((start, end))
                references.append([])
            references[occupied[key]].append(where)
    contacts = {}
    for i, face, distance in body_hits(scene, checks, RADIUS, HEIGHT, tolerance=0.0):
        k = (i, scene.who(face))
        contacts[k] = min(contacts.get(k, math.inf), distance)
    stopped = set()
    for (i, owner), distance in contacts.items():
        stopped.add(i)
        issues.append(
            dict(
                kind="blocked",
                owner=owner,
                penetration_m=RADIUS - distance,
                start=rounded(checks[i][0]),
                end=rounded(checks[i][1]),
                routes=references[i],
            )
        )
    issues.extend(reaches.failures)
    return dict(
        groups=dict(routes),
        route_count=sum(routes.values()),
        sweeps=sum(map(len, references)),
        distinct_sweeps=len(checks),
        sweeps_blocked=sum(len(references[i]) for i in stopped),
        floor_samples=samples,
        steps_lost=sum(q.get("count", 0) for q in issues),
        zero_steps=sum(q["kind"] == "zero_step" for q in issues),
        counters=reaches.summary(),
        failures=issues,
    )
