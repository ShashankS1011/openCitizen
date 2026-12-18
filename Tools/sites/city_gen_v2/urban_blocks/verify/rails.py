"""Physical hand-rail continuity and encroachment on the two climbing lanes."""

from __future__ import annotations

import numpy as np

from ..plans import PITCH, TREAD, RISE, RUN
from .geometry import matrix


def rails(scene, step=0.114):
    """Project a lattice of transverse lines onto actual collision triangles."""
    failures = []
    measurements = []
    ray_count = 0
    nround = int(np.ceil(RUN / step))
    x = (np.arange(nround) + 0.5) * RUN / nround
    length = TREAD * RISE * 0.5
    grade = np.interp(x, [0.0, length, RUN - length, RUN], [0.0, PITCH * 0.5, PITCH * 0.5, PITCH])
    x = np.tile(x, 3)
    z = np.tile(grade, 3) + np.repeat([0.217, 0.658, 1.052], nround)
    for k, stair in enumerate(getattr(scene.town, "stairs", ())):
        a = stair.axis
        origin = np.array([a.x, a.y, stair.lower * PITCH])
        x0, y0, x1, y1 = stair.site.bounds
        idx = scene.box([x0, y0, origin[2]], [x1, y1, origin[2] + PITCH + 1.2])
        t = (scene.tri[idx] - origin) @ matrix(-a.angle)
        d = t[:, 1] - t[:, 0]
        e = t[:, 2] - t[:, 0]
        det = d[:, 0] * e[:, 2] - d[:, 2] * e[:, 0]
        ok = abs(det) > 1.0e-9
        d, e, t, idx, det = d[ok], e[ok], t[ok], idx[ok], det[ok]
        xi = x[:, None] - t[:, 0, 0]
        zi = z[:, None] - t[:, 0, 2]
        f = (xi * e[:, 2] - zi * e[:, 0]) / det
        g = (d[:, 0] * zi - d[:, 2] * xi) / det
        y = t[None, :, 0, 1] + f * d[None, :, 1] + g * e[None, :, 1]
        within = (f >= -1.0e-6) & (g >= -1.0e-6) & (f + g <= 1.000001)
        own = np.array([scene.owns_stair(host, k) for host in scene.ix[idx]], dtype=bool)
        for side in (-1, 1):
            ray_count += len(x)
            hit = np.where(within & (side * y > 0), side * y, np.inf)
            gap = np.min(np.where(own, hit, np.inf), axis=1, initial=np.inf)
            if np.any(gap > stair.width * 0.5 + 0.004):
                p = int(np.argmax(gap))
                failures.append(
                    dict(
                        kind="guard",
                        route="stair",
                        stair=k,
                        side=side,
                        position=[round(float(t), 4) for t in a.xy(x[p], 0.0)],
                        z=round(float(z[p] + origin[2]), 4),
                    )
                )
            if not hit.size:
                continue
            nearest = np.min(hit, axis=1)
            p = int(np.argmin(nearest))
            j = idx[np.argmin(hit[p])]
            measurements.append((k, side, float(nearest[p]), scene.who(j)))
            # Only count collision physically in front of a handrail.
            conflict = (nearest + 0.003 < gap) & np.isfinite(gap)
            if conflict.any():
                p = int(np.argmax(np.where(conflict, gap - nearest, 0.0)))
                face = idx[np.argmin(hit[p])]
                failures.append(
                    dict(
                        kind="rail intruder",
                        route="stair",
                        stair=k,
                        side=side,
                        position=[round(float(v), 4) for v in a.xy(x[p], y[p, np.argmin(hit[p])])],
                        z=round(float(z[p] + origin[2]), 4),
                        intrusion=round(float(gap[p] - nearest[p]), 4),
                        owner=scene.who(face),
                    )
                )
    finite = [row[2] for row in measurements if np.isfinite(row[2])]
    return dict(
        rays=ray_count,
        min_half_width=round(min(finite), 5) if finite else None,
        failures=failures,
    )
