"""Find real backing for the four corners of an existing canopy.

A pole or a piece of masonry already touching the original shoe always wins.
If it has neither, cast a fan into eligible structural surfaces and test the
whole new assembly against the actual clutter and routes. An unverified end
is left alone. Never hang a cable with no fixing at its other end.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import replace
from itertools import product
from math import atan2, degrees

import numpy as np

from .survey import C, FABRIC, LAMP, Mount
from .rigging import JAW, EYE, BARS

SHOES = tuple(product((-1.0, 1.0), repeat=2))
ENDS = np.asarray([(u, v, 1.0) for u, v in SHOES]) * JAW
EXTENT = np.array([0.118, 0.121, 0.777])
WALLS = {
    "fs_wall_adobe_4m",
    "fs_wall_corrugated_4m",
    "fs_corner_buttress_4m",
    "fs_curved_bay_4m",
    "fs_roof_terrace_4m",
    "fs_roof_corrugated_shed_4m",
    "fs_roof_dome_4m",
    "sh2_salvage_dome_roof_4m",
    "fs_courtyard_arch_8m",
    "sh2_cantilever_balcony_wall_4m",
    "kwg_wall_corner_bastion_16m",
    "kwg_wall_attached_slum_shanties_16m",
}
STOCK = ("pin", "link", "stay", "beam", "outrigger", "yard")
RANGE = 5.633


def _rays(wide=False):
    # Prefer shoulders that run straight in the original direction of tension.
    # Toward a side wall, the swivel can also aim at the outside 49 degree detent.
    azimuth = np.array([0.0, -17.0, 17.0, -32.0, 32.0, -49.0, 49.0])
    elevation = np.array([0.0, 12.0, -12.0, 25.0, -25.0, 35.0])
    if wide:
        azimuth = np.append(azimuth, [-62.0, 62.0, -72.0, 72.0])
    az, el = np.radians(np.meshgrid(azimuth, elevation)).reshape((2, -1))
    return np.stack((np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)), axis=1)


RAYS = _rays()
FAN = _rays(True)


def direct(s, i):
    """Existing solids touching each surveyed 233 x 240 mm attaching plate."""
    m = s.matrix(i)
    n = np.linalg.inv(m)
    v = (ENDS[:, None, :] + C.SIGNS[None, :, :] * EXTENT) @ m.T + s.origin(i)
    for h, lo, hi in zip(ENDS, v.min(1), v.max(1)):
        contacts = []
        for j in s.nearby(lo, hi):
            if j == i or j >= s.first:
                continue
            t, a, b = C._record(s.city.files[s.pose(j)[0]])
            d = (s.origin(j) - s.origin(i)) @ n.T
            p = h - d
            rot = n @ s.matrix(j)
            v = (p + C.SIGNS * EXTENT) @ np.linalg.inv(rot).T
            low, high = v.min(0), v.max(0)
            q = t[
                (
                    (b[:, 0] > low[0])
                    & (b[:, 1] > low[1])
                    & (b[:, 2] > low[2])
                    & (a[:, 0] < high[0])
                    & (a[:, 1] < high[1])
                    & (a[:, 2] < high[2])
                )
            ]
            if len(q) and C.intersects(q @ rot.T, p - EXTENT, p + EXTENT):
                contacts.append(j)
        yield contacts


def intersect(q, eye, rays):
    """Vectorized grid of candidate rays by face in metres.

    The first positive intersection must be reasonably normal to the
    bearing surface. A glancing touch of a thin moulding is not a seat.
    """
    p = q[:, 0]
    u, v = q[:, 1] - p, q[:, 2] - p
    w = eye - p
    b = np.cross(w, u)
    n = np.cross(u, v)
    det = rays @ (-n.T)
    nz = np.abs(det) > 1.0e-8
    inv = 1.0 / np.where(nz, det, 1.0)
    x = (rays @ np.cross(v, w).T) * inv
    y = (rays @ b.T) * inv
    d = np.sum(v * b, axis=1) * inv
    face = np.where(nz & (x >= -1.0e-9) & (y >= -1.0e-9) & (x + y <= 1.0 + 1.0e-9) & (d > 1.0e-6), d, np.inf)
    at = face.argmin(1)
    row = np.arange(len(rays))
    angle = np.abs(det[row, at]) / np.maximum(np.linalg.norm(n[at], axis=1), 1.0e-9)
    return face[row, at], angle


def seats(s, m, wide=False):
    fan, span = (FAN, 7.845) if wide else (RAYS, RANGE)
    f = m.axes()
    eye = np.array(m.centre) + f @ EYE * m.scale
    rays = fan @ f.T
    V = np.vstack((eye, eye + span * rays))
    lo, hi = V.min(0), V.max(0)
    order = np.full(len(V) - 1, -1)
    best = np.full(len(order), np.inf)
    face = np.zeros(len(order))
    for j in s.structural_hosts(s.nearby(lo, hi)):
        if s.key(j) not in WALLS:
            continue
        rot = s.matrix(j)
        f = np.linalg.inv(rot)
        local = (V - s.origin(j)) @ f.T
        low, high = local.min(0), local.max(0)
        t, a, b = C._record(s.city.files[s.pose(j)[0]])
        mask = (
            (a[:, 0] < high[0])
            & (b[:, 0] > low[0])
            & (a[:, 1] < high[1])
            & (b[:, 1] > low[1])
            & (a[:, 2] < high[2])
            & (b[:, 2] > low[2])
        )
        if not np.any(mask):
            continue
        hit, angle = intersect(t[mask] @ rot.T + s.origin(j), eye, rays)
        k = hit < best
        best[k] = hit[k]
        order[k] = j
        face[k] = angle[k]
    valid = np.where((best >= 0.462) & (best <= span) & (face >= 0.717))[0]
    score = (
        best[valid] * 0.417
        + 2.154 * (1.0 - fan[valid, 0])
        + 1.479 * (1.0 - face[valid])
        + abs(fan[valid, 2]) * 0.871
    )
    for k in valid[np.argsort(score, kind="stable")]:
        v = rays[k]
        d = best[k]
        if eye[2] + v[2] * d < s.origin(m.owner)[2] + 2.57:
            continue
        stock = np.argmin(abs(np.log(d / np.array(BARS))))
        pitch = degrees(-atan2(v[2], np.hypot(v[0], v[1])))
        yaw = degrees(atan2(v[1], v[0]))
        yield Mount(m.owner, STOCK[stock], tuple(eye), yaw, pitch, float(d / BARS[stock]), int(order[k]))


def _hang(s, socket, wide=False):
    """Reject the pair as a unit. The only intended overlap is at their shared pin."""
    for stay in seats(s, socket, wide):
        if s.check(stay, partner=stay.mate, add=False):
            continue
        reason = s.check(socket)
        if reason:
            raise ValueError(reason)
        reason = s.check(stay, partner=stay.mate, extra=(len(s.city.rows) - 1,))
        if reason:
            raise ValueError(reason)
        return True
    return False


def suspend(s):
    before = Counter()
    after = Counter()
    for i in s.valid_anchors(FABRIC):
        row = s.pose(i)
        contact = list(direct(s, i))
        count = sum(bool(p) for p in contact)
        before[count] += 1
        spare = []
        for (out, side), jaw, adj in zip(SHOES, ENDS, contact):
            pole = -1
            if adj:
                if len(adj) != 1 or adj[0] >= s.n or s.key(adj[0]) != LAMP:
                    continue
                pole = adj[0]
            centre = s.origin(i) + s.matrix(i) @ jaw
            m = Mount(
                i,
                "pulley",
                tuple(centre),
                row[5] + (180.0 if out < 0.0 else 0.0),
                scale=row[8] if len(row) == 9 else 1.0,
                mate=pole,
            ).packed()
            if s.check(m, partner=pole, add=False):
                if pole < 0:
                    spare.append(replace(m, name="journal"))
                continue
            if pole >= 0:
                s.support[pole] = i
                reason = s.check(m, partner=pole)
                if reason:
                    raise ValueError(reason)
                continue
            # Try admissible bearing faces, nearest and most perpendicular first.
            if _hang(s, m):
                count += 1
            else:
                spare.append(m)
        # Reserve long-span braces for the covers with fewer than two contacts.
        # An exposed roof can take one if there is no shutter in the way.
        for m in spare:
            if count >= 2:
                break
            if not s.check(m, add=False) and _hang(s, m, wide=True):
                count += 1
        after[count] += 1
    return {
        "original_contacts": dict(sorted(before.items())),
        "contacts": dict(sorted(after.items())),
        "post_clutches": len(s.support),
    }
