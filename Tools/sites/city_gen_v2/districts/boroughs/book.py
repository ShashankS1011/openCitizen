"""Reusable Meridian blocks, with street orientation and local trades.

The numbered architecture is the source library. Rotate whole plans about
the land centroid. Only the search coordinates are normalized. Buildings,
stairs, furniture, doorways and hand contacts retain their dimensions.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from math import atan2, cos, degrees, hypot, pi, radians, sin, sqrt
from types import SimpleNamespace

import numpy as np
import shapely as s

from ...quarters import wards
from ...quarters.plan import Axis
from .. import fabric, street_trade


@dataclass(frozen=True)
class Edition:
    block: int
    source: int
    angle: float
    family: str
    form: str
    profile: object
    mood: object
    distance: float
    rise: float
    deviation: float
    address: tuple
    focus: tuple

    def frame(self, x, y, bearing=0.0):
        """Place a room from the original blueprint at its new street angle."""
        dx, dy = self.address
        return Axis(*self.focus, self.angle).subframe(x - dx, y - dy, bearing)

    def project(self, footprint):
        # Translate a guide only. Final placement uses the undistorted frame.
        dx, dy = self.address
        return Axis(*self.focus, self.angle).global_geometry(
            Axis(dx, dy, 0.0).local_geometry(footprint)
        )


def _directions(row, outline):
    local = Axis(*row["centre"], row["axis"]).local_geometry(outline)
    theta = np.arange(16) * pi / 8.0
    ray = np.stack((np.cos(theta), np.sin(theta)))
    support = (s.get_coordinates(local) @ ray).max(axis=0) / sqrt(row["area"])
    entry = np.zeros(16)
    for _, x, y, *_ in row["entries"]:
        x -= row["centre"][0]
        y -= row["centre"][1]
        q = (atan2(y, x) - radians(row["axis"])) * 8 / pi
        entry += np.clip(1.5 - np.abs((np.arange(16) - q + 8) % 16 - 8), 0.0, 1.0)
    return support, entry / max(0.86, np.linalg.norm(entry))


def _tower_field(rows, centres):
    """Extra storeys follow the surviving skyline, grading into lower quarters."""
    centres = np.asarray(centres, float).reshape(-1, 2)
    values = {}
    for bid, r in rows.items():
        x, y = r["centre"]
        distances = np.hypot(centres[:, 0] - x, centres[:, 1] - y)
        near = float(np.exp(-((distances / 419.0) ** 2)).sum())
        height = 0.65 * min(1.0, near / 11.0) + 0.35 * max(
            0.0, 1.0 - hypot(x, y) / 1700.0
        )
        values[bid] = round(height, 5)
    return values


def _features(rows, outlines):
    bearings, doors = {}, {}
    for i in sorted(rows):
        bearings[i], doors[i] = _directions(rows[i], outlines[i])
    return bearings, doors


def _profile(row):
    x, y = row["centre"]
    c = wards.local(row["zone"], row["bid"], x, y)
    site = SimpleNamespace(axis=Axis(x, y, row["axis"]), climate=c)
    return c, street_trade.sample(site)


def _types(row, mood, rise, brief):
    f = mood.family
    if f in ("foundry", "freight"):
        preferred = ("yard", "row", "arcade", "plaza")
    elif f == "residential":
        preferred = ("court", "row", "park", "plaza")
    elif f == "business":
        preferred = ("plaza", "arcade", "court", "stack")
    elif f == "night":
        preferred = ("arcade", "stack", "row", "court")
    elif f == "promenade" and row["shore"] < 140.0:
        preferred = ("water", "park", "arcade", "plaza")
    else:
        preferred = ("row", "court", "arcade", "plaza")
    form = brief["form"]
    if form == "stack" and rise < 0.23:
        form = "yard" if mood.industry > 0.66 else "row"
    if form == "water" and row["shore"] > 250.0:
        form = "park"
    allow = {}
    for key in ("arcade", "row", "court", "park", "plaza", "yard", "water", "stack"):
        cost = (
            0.0
            if key == form
            else (0.47 + 0.13 * preferred.index(key) if key in preferred else 1.54)
        )
        if key == "water" and row["shore"] > 250.0:
            cost += 4.0
        if key == "stack" and rise < 0.14:
            cost += 3.6
        if key == "yard" and mood.wealth > 0.77:
            cost += 1.2
        allow[key] = cost
    return allow


def assign(rows, plans, outlines, eligible, *, towers=()):
    """Choose neighbours together. Repetition is welcome across distant streets."""
    if set(plans) - rows.keys() or set(eligible) - rows.keys():
        raise ValueError("Unknown address in the block library")
    if not plans or set(plans).intersection(eligible):
        raise ValueError("Expected a separate, non-empty source district")
    rises = _tower_field(rows, towers)
    tastes = {k: _profile(v) for k, v in rows.items()}
    briefs, _ = fabric.compose(rows.values())
    bearings, doors = _features(rows, outlines)
    originals = sorted(plans)
    tracts = np.array([rows[i]["area"] for i in originals])
    wealth = np.array([tastes[i][0].wealth for i in originals])
    service = np.array([tastes[i][0].industry for i in originals])
    heights = np.array([rises[i] for i in originals])
    base = np.array([rows[i]["base"] / rows[i]["area"] for i in originals])
    coords = np.array([rows[i]["centre"] for i in originals])
    blocks = np.array([bearings[i] for i in originals])
    arrivals = np.array([doors[i] for i in originals])
    shapes = np.stack([np.roll(blocks, j * 4, axis=1) for j in range(4)])
    gates = np.stack([np.roll(arrivals, j * 4, axis=1) for j in range(4)])
    # Keep a repeated block out of the same sightline, even across an
    # administrative boundary. Solve scarce shapes before ordinary squares.
    assigned = {}
    uses = Counter()
    order = {}
    for i in eligible:
        ratio = abs(np.log(tracts / rows[i]["area"]))
        order[i] = (int((ratio < 0.033).sum()), wards.unit("parcel", i), i)
    for i in sorted(eligible, key=order.get):
        r = rows[i]
        x, y = r["centre"]
        profile, mood = tastes[i]
        radius = hypot(x, y)
        cost = _types(r, mood, rises[i], briefs[i])
        geometry = np.abs(shapes - bearings[i]).mean(axis=2)
        entry = np.linalg.norm(gates - doors[i], axis=2)
        match = 12.7 * geometry + 0.52 * entry
        yaw = match.argmin(axis=0)
        q = match.min(axis=0)
        q += 2.9 * abs(np.log(tracts / r["area"]))
        q += 0.58 * abs(heights - rises[i])
        q += 1.17 * abs(base - r["base"] / r["area"])
        q += 0.42 * abs(wealth - profile.wealth) + 0.57 * abs(
            service - profile.industry
        )
        q += (
            np.maximum(0.0, 1.0 - np.linalg.norm(coords - (x, y), axis=1) / 468.0) * 8.0
        )
        q += [
            cost[plans[j]["form"]] + 0.129 * uses[j] + 0.017 * uses[j] ** 2
            for j in originals
        ]
        # A face opposite the previous block must never repeat it.
        for a, bid in enumerate(originals):
            if bid not in assigned:
                continue
            distance = min(hypot(e - x, n - y) for e, n in assigned[bid])
            if distance < 510.0:
                q[a] += 11.0 * (1.0 - distance / 510.0)
        k = int(np.argmin(q))
        donor = originals[k]
        uses[donor] += 1
        assigned.setdefault(donor, []).append((x, y))
        angle = (
            r["axis"] - rows[donor]["axis"] + int(yaw[k]) * 90.0 + 180.0
        ) % 360.0 - 180.0
        item = Edition(
            i,
            donor,
            round(angle, 5),
            mood.family,
            plans[donor]["form"],
            profile,
            mood,
            round(radius, 2),
            rises[i],
            0.0,
            tuple(rows[donor]["centre"]),
            (x, y),
        )
        err = s.hausdorff_distance(outlines[i], item.project(outlines[donor]))
        yield Edition(**{**vars(item), "deviation": round(float(err), 4)})
