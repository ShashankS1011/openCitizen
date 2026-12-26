"""Check an active lift core before installing its upper botanical galleries.

The visual core and any separate physical proxy must both retain all three
solid mounting faces.  Changes to the neighbouring kit, the earlier ground
dressings, or an occupied high walk can still veto individual sites.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math

import numpy as np
import shapely as s

from ...quarters import renewal, survey, wards
from ...urban_blocks.verify.sources import Sources
from ..footings.clearance import legs
from ..uppers import clearance
from . import galleries, model, PREFIX

HOST = "cdi2_botanical_greenhouse_tower_32m"


@dataclass(frozen=True)
class Part:
    name: str
    body: object
    t: np.ndarray

    @classmethod
    def make(cls, style):
        m = model(style)
        groups = m.mesh.triangles()
        if not any(solid for _, solid in groups) or any(slot < 0 for slot, _ in groups):
            raise ValueError("A garden must bear on its visible structure")
        return cls(PREFIX + style, m, np.concatenate(list(groups.values())))


@dataclass(frozen=True)
class Seat:
    axis: int
    sign: int
    plane: float
    start: float
    end: float

    def surface(self, t):
        level = t[:, :, self.axis] * self.sign
        pick = np.max(np.abs(level - self.plane), 1) < 0.0005
        tri = t[pick]
        outward = (
            self.sign * np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])[:, self.axis]
            > 0.00001
        )
        face = tri[outward][:, :, [1 - self.axis, 2]]
        region = s.union_all(s.polygons(face), grid_size=0.0001)
        if not region.covers(s.box(self.start, 15.37, self.end, 47.61)):
            raise ValueError(f"Missing solid greenhouse bearing {self}")
        return pick

    def check(self, tri):
        """Measure actual load-bearing members extending into the wall."""
        depth = self.sign * tri[:, :, self.axis] - self.plane
        along = tri[:, :, 1 - self.axis]
        pick = (along.min(1) >= self.start) & (along.max(1) <= self.end)
        pins = pick & (depth.min(1) < -0.006) & (depth.max(1) > 0.03)
        sample = tri[pins]
        if not len(sample) or sample[:, :, 2].min() > 16.4 or sample[:, :, 2].max() < 46.3:
            raise ValueError(f"Unsupported garden riser {self}")


SEATS = (Seat(1, 1, 13.4, -8.96, 8.96), Seat(0, -1, 9.8, 9.15, 12.68), Seat(0, 1, 9.8, 9.15, 12.68))


def certify(faces, parts):
    """Only the measured opaque surfaces are valid points of contact."""
    high = faces[(faces[:, :, 2].max(1) > 15.2) & (faces[:, :, 1].max(1) > 9.0)]
    seats = np.zeros(len(high), bool)
    for wall in SEATS:
        seats |= wall.surface(high)
    for part in parts:
        t = part.t
        if not np.isfinite(t).all():
            raise ValueError("Nonfinite facade")
        x, y, z = t.reshape(-1, 3).T
        if (
            min(z) < 15.42
            or max(z) > 47.55
            or max(y) > 15.66
            or min(y) < 9.18
            or max(abs(x)) > 10.92
            or np.any((abs(x) < 9.76) & (y < 13.36))
        ):
            raise ValueError("Garden outside the measured core " + part.name)
        physical = np.concatenate(
            [a for (_, solid), a in part.body.mesh.triangles().items() if solid]
        )
        for wall in SEATS:
            wall.check(physical)
        if clearance.overlaps(t, high[~seats]):
            raise ValueError("Conservatory clashes with its solar screen or masonry " + part.name)


def choose(address, at, quarter, earlier):
    """Give neighbouring buildings a different silhouette where one is available."""
    preferences = dict(
        terrace=0.68 + 0.37 * quarter.wealth,
        fans=0.56 + 0.49 * (1.0 - quarter.rain * 0.51),
        rill=0.49 + 0.57 * quarter.rain,
        lattice=0.65 + 0.4 * quarter.industry,
    )

    def score(k):
        value = preferences[k] + 0.80 * wards.unit("conservatory", address, k)
        nearest = 155.0
        for style, point in earlier:
            if k == style:
                metres = math.dist(at[:2], point[:2])
                nearest = min(nearest, metres)
                value -= 1.47 * max(0.0, 1.0 - metres / 427.0)
        return nearest, value

    return max(galleries.DESIGNS, key=score)


def candidates(assets, rows):
    positions = {}
    for key, row, label in rows:
        if key != HOST or not label.startswith("base["):
            continue
        if len(row) != 6 or not np.isfinite(row[2:]).all():
            raise ValueError("Unsurveyed greenhouse transform " + label)
        address = int(label[5:-1])
        if address in positions:
            raise ValueError("Duplicate core " + label)
        positions[address] = tuple(row[2:])
    if not positions:
        return []
    geometry = json.loads(survey.GEOMETRY.read_bytes())
    zones = {r["block_id"]: r["district"] for r in survey.chunks(geometry, "terraces")}
    blocks = renewal.load()
    earlier = []
    parts = {}
    fits = []
    for address, pose in sorted(positions.items()):
        bid = blocks.block(address)
        local = wards.local(zones[bid], bid, *pose[:2])
        style = choose(address, pose, local, earlier)
        earlier.append((style, pose))
        if style not in parts:
            parts[style] = Part.make(style)
        fits.append(clearance.Fit.mount(address, bid, HOST, pose, parts[style]))
    if HOST not in assets.files:
        raise FileNotFoundError(HOST)
    for key in (HOST, HOST + "_c"):
        if key in assets.files:
            certify(assets.triangles(assets.files[key]), parts.values())
    return fits


def paths(plan, jobs):
    yield from legs(plan, jobs)
    for job in jobs:
        for path in job["walks"]:
            yield np.asarray(path[2:], float).reshape(-1, 3)
    for cam in plan.get("survey", ()):
        sole = np.asarray(cam[2:5]) - [0, 0, 1.48]
        yield np.stack((sole, sole))


def select(plan, jobs, proposed, folders):
    if any(k.startswith(PREFIX) for k in plan["block_part_ids"]) or any(
        k.startswith(PREFIX) for k, _ in proposed
    ):
        raise ValueError("Gardens already present")
    assets = Sources(folders)
    # Proposed late placements include shared equipment and high walks not
    # yet in the main pose list. Context uses only retained original rows.
    rows = list(clearance.context(assets, plan, jobs, proposed, ()))
    fits = candidates(assets, rows)
    if not fits:
        return fits, 0
    clearance.walks(fits, paths(plan, jobs))
    count = clearance.neighbors(assets, rows, fits)
    clearance.paired(fits)
    if list(assets.changed()):
        raise ValueError("City changed during the garden survey")
    return fits, count
