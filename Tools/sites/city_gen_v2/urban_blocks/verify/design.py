"""Check continuous support, grade transitions and clear space for full-size walkers."""

from __future__ import annotations

from collections import Counter
import math
import numpy as np

from ..plans import PITCH, RISE, TREAD
from .geometry import body_hits, rounded
from .replay import Reaches
from .visual import artwork


def sample_floor(scene, points):
    """Clip each segment to all upward supports within 81 mm of nominal grade.

    Barycentric coordinates and vertical deviation are linear in the route
    parameter. Retain exact support intervals, even for a 2 cm step lip.
    """
    lo = points.min(axis=0) - [0.001, 0.001, 0.081]
    hi = points.max(axis=0) + [0.001, 0.001, 0.081]
    ix = scene.box(lo, hi, floor=True)
    n = len(points)
    blank = (np.full(n, -np.inf), np.full(n, -1, dtype=int), np.zeros((0, 4)))
    if not len(ix):
        return blank
    tri = scene.tri[ix]
    u = tri[:, 1] - tri[:, 0]
    v = tri[:, 2] - tri[:, 0]
    px = points[[0, -1], 0, None] - tri[None, :, 0, 0]
    py = points[[0, -1], 1, None] - tri[None, :, 0, 1]
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    a = (px * v[:, 1] - py * v[:, 0]) / det
    b = (u[:, 0] * py - u[:, 1] * px) / det
    h = tri[:, 0, 2] + u[:, 2] * a + v[:, 2] * b
    dz = h - points[[0, -1], 2, None]
    cuts = np.stack((a + 1.0e-8, b + 1.0e-8, 1.00000001 - a - b, 0.081 + dz, 0.081 - dz), axis=0)
    slope = cuts[:, 1] - cuts[:, 0]
    hit = np.divide(-cuts[:, 0], slope, where=abs(slope) > 1e-14, out=np.zeros_like(slope))
    low = np.max(np.where(slope > 1.0e-14, hit, 0.0), axis=0)
    high = np.min(np.where(slope < -1.0e-14, hit, 1.0), axis=0)
    keep = (high >= low) & np.all((abs(slope) > 1.0e-14) | (cuts[:, 0] >= 0), axis=0)
    if not keep.any():
        return blank
    low = low[keep]
    high = high[keep]
    h0 = h[0, keep]
    dh = h[1, keep] - h0
    intervals = np.column_stack((low, high, h0 + low * dh, h0 + high * dh))
    t = np.linspace(0.0, 1.0, n)[:, None]
    z = np.where((t >= low - 1.0e-8) & (t <= high + 1.0e-8), h0 + dh * t, -np.inf)
    col = np.argmax(z, axis=1)
    z = z[np.arange(n), col]
    return z, np.where(np.isfinite(z), ix[keep][col], -1), intervals


def largest_lip(profiles):
    """Compare the highest supporting surfaces on either side of each seam."""
    selected = [profile for profile in profiles if len(profile)]
    if not selected:
        return 0.0
    a, b, za, zb = np.concatenate(selected).T
    t = np.unique(np.r_[a, b])
    slope = np.divide(zb - za, b - a, out=np.zeros_like(za), where=b - a > 1.0e-8)
    peak = 0.0
    for i in range(0, len(t), 128):
        x = t[i : i + 128, None]
        z = za + slope * (x - a)
        left = np.max(np.where((a <= x - 0.0001) & (b >= x - 0.0001), z, -np.inf), axis=1)
        right = np.max(np.where((a <= x + 0.0001) & (b >= x + 0.0001), z, -np.inf), axis=1)
        both = np.isfinite(left) & np.isfinite(right)
        if both.any():
            peak = max(peak, float(np.max(abs(right[both] - left[both]))))
    return peak


def ride(points, heights, radius, profiles):
    """Roll the foot sphere along the exact clipped grade and over the nosings.

    For any support z = g*x + b the tangent lies at x0+r*g/sqrt(1+g*g).
    Constrain it to the true extent of that facet. This also handles lips
    above the ends of a ramp without ignoring any faces of the stair mesh.
    """
    heights = np.where(np.isfinite(heights), heights, points[:, 2])
    if not any(len(v) for v in profiles):
        return heights + 0.006
    along = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(points[:, :2], axis=0), axis=1))]
    a, b, za, zb = np.concatenate(profiles).T
    grade = np.divide(zb - za, b - a, out=np.zeros_like(za), where=(b - a) > 1.0e-8)
    station = along[:, None]
    hit = np.minimum(b, np.maximum(a, station + radius * grade / np.hypot(1.0, grade)))
    h = za + (hit - a) * grade
    d2 = radius * radius - (hit - station) ** 2
    support = np.max(
        np.where(d2 >= 0.0, h + np.sqrt(np.maximum(0.0, d2)) - radius, -np.inf), axis=1
    )
    return np.maximum(heights, support) + 0.006


def simplify(z, tol=0.0008):
    """Preserve vertical deviations, merging collinear patches of the same flight."""
    chosen = {0, len(z) - 1}
    stack = [(0, len(z) - 1)]
    while stack:
        lo, hi = stack.pop()
        if hi <= lo + 1:
            continue
        d = np.abs(z[lo : hi + 1] - np.linspace(z[lo], z[hi], hi - lo + 1))
        k = int(np.argmax(d))
        if d[k] > tol:
            chosen.add(lo + k)
            stack.extend(((lo, lo + k), (lo + k, hi)))
    return sorted(chosen)


def design(scene, checks, *, radius=0.49, height=2.0, spacing=0.073, visual=True):
    if (
        not 0 < radius < 0.9
        or not 2 * radius < height < 3.0
        or not math.isfinite(spacing)
        or spacing <= 0
    ):
        raise ValueError("capsule dimensions")
    checks = list(checks)
    segments = []
    key = []
    failures = []
    samples = 0
    support = Counter()
    reaches = Reaches()
    tol = 0.0
    steps_by_kind = Counter()
    for i, path in enumerate(checks):
        points = path.array()
        if path.service:
            reaches.test(scene, path.service, path.name)
        if len(points) == 1:
            points = np.repeat(points, 2, axis=0)
        steps = []
        profiles = []
        travelled = 0.0
        for j, (a, b) in enumerate(zip(points, points[1:])):
            n = (
                math.ceil(
                    math.dist(a, b) / (min(0.022, spacing) if path.stair is not None else spacing)
                )
                + 1
            )
            pts = np.linspace(a, b, n)
            samples += n
            z, who, profile = sample_floor(scene, pts)
            span = math.dist(a[:2], b[:2])
            profile[:, :2] = profile[:, :2] * span + travelled
            profile = profile[np.argsort(profile[:, 0])]
            if len(profile):
                gaps = np.r_[
                    profile[0, 0] - travelled,
                    profile[1:, 0] - np.maximum.accumulate(profile[:, 1])[:-1],
                    travelled + span - profile[:, 1].max(),
                ]
                if np.any(gaps > 0.001) and np.isfinite(z).all():
                    failures.append(
                        dict(
                            kind="gap",
                            label=path.name,
                            route=path.kind,
                            index=i,
                            segment=j,
                            ungrounded=float(gaps.max()),
                        )
                    )
            profiles.append(profile)
            travelled += span
            steps.append((pts, z))
            mask = np.isfinite(z)
            if not mask.all():
                missing = np.flatnonzero(~mask)
                failures.append(
                    dict(
                        kind="floor",
                        label=path.name,
                        route=path.kind,
                        index=i,
                        segment=j,
                        start=rounded(pts[missing[0]]),
                        end=rounded(pts[missing[-1]]),
                        count=len(missing),
                    )
                )
            if np.any(mask):
                tol = max(tol, float(np.max(np.abs(z[mask] - pts[mask, 2]))))
                hosts, counts = np.unique(scene.ix[who[mask]], return_counts=True)
                for h, c in zip(hosts, counts):
                    support[scene.host[h].key] += int(c)
            if path.stair is not None and j in (1, 3):
                # Test continuity, sign and actual ramp ownership away from the noses.
                sample = mask & (np.arange(n) > 2) & (np.arange(n) < n - 3)
                if not sample.any():
                    continue
                ds = np.linalg.norm((b - a)[:2])
                along = np.linspace(0.0, ds, n)
                slope = np.polyfit(along[sample], z[sample], 1)[0]
                wrong = any(
                    not scene.owns_stair(h, path.stair) for h in np.unique(scene.ix[who[sample]])
                )
                if (
                    abs(slope - PITCH / (RISE * TREAD)) > 0.012
                    or np.any(np.diff(z[sample]) < -0.004)
                    or wrong
                ):
                    failures.append(
                        dict(
                            kind="slope",
                            label=path.name,
                            route=path.kind,
                            index=i,
                            segment=j,
                            slope=round(float(slope), 5),
                            other_floor=wrong,
                        )
                    )
        lip = largest_lip(profiles)
        steps_by_kind[path.kind] = max(steps_by_kind[path.kind], round(lip, 5))
        if lip > 0.082:
            failures.append(
                dict(kind="lip", label=path.name, route=path.kind, index=i, step_m=round(lip, 5))
            )
        full = np.concatenate([steps[0][0]] + [pts[1:] for pts, z in steps[1:]])
        tops = np.concatenate([steps[0][1]] + [z[1:] for pts, z in steps[1:]])
        lifted = ride(full, tops, radius, profiles)
        cursor = 0
        for j, (pts, z) in enumerate(steps):
            pts[:, 2] = lifted[cursor : cursor + len(pts)]
            cursor += len(pts) - 1
            ids = simplify(pts[:, 2])
            if len(ids) == 1:
                ids = ids * 2
            for left, right in zip(ids, ids[1:]):
                key.append((i, j))
                segments.append((pts[left], pts[right]))
    hits = body_hits(scene, segments, radius, height)
    by = {}
    for seg, face, d in hits:
        i, j = key[seg]
        culprit = scene.who(face)
        address = i, j, culprit
        if address in by and by[address][0] <= d:
            continue
        by[address] = (d, face, seg)
    for (i, j, who), (d, face, seg) in by.items():
        tri = scene.tri[face]
        a, b = segments[seg]
        failures.append(
            dict(
                kind="body",
                label=checks[i].name,
                route=checks[i].kind,
                index=i,
                segment=j,
                start=rounded(a),
                end=rounded(b),
                owner=who,
                triangle=face,
                low=rounded(tri.min(0)),
                high=rounded(tri.max(0)),
                penetration=round(radius - d, 5),
            )
        )
    failures.extend(reaches.failures)
    advisory = artwork(scene, segments, key, checks, radius, height) if visual else None
    return dict(
        counters=reaches.summary(),
        visual_only=advisory,
        capsule=[radius, height],
        spacing=spacing,
        counts=dict(Counter(p.kind for p in checks)),
        stairs=len({p.stair for p in checks if p.stair is not None}),
        segments=len(segments),
        floor_samples=samples,
        max_sampled_grade_delta=round(tol, 6),
        max_lip_m=dict(steps_by_kind),
        support=dict(support),
        failures=failures,
    )
