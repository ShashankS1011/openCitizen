"""Validate candidate skins against the active city in their own local frames."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

import numpy as np
import shapely as s

from ...mesh_contacts import _touch
from ...quarters import renewal
from ...urban_blocks.verify.geometry import Triangles, body_hits
from .. import _walk_scene as old
from ..footings import clearance as base
from .profiles import HIGH_PROBES, RECIPES, Profile, survey_receipts


GAP = 0.035


@dataclass
class Fit:
    row: int
    bid: int
    key: str
    pose: tuple
    part: Profile
    turn: np.ndarray
    lo: np.ndarray
    hi: np.ndarray
    blocked: str = ""
    reserved: str = ""

    @classmethod
    def mount(cls, row, bid, key, pose, part):
        turn = old.rotation([0, 0, *pose])
        a, b = part.t.min((0, 1)), part.t.max((0, 1))
        centre = (a + b) * 0.5 @ turn + pose[:3]
        margin = (b - a) * 0.5 @ np.abs(turn) + GAP
        return cls(row, bid, key, tuple(pose), part, turn, centre - margin, centre + margin)

    def local(self, points):
        return (points - self.pose[:3]) @ self.turn.T

    def report(self):
        return dict(
            row=self.row,
            bid=self.bid,
            host=self.key,
            part=self.part.name,
            pose=list(self.pose),
            reason=self.blocked,
            **(dict(reserved=self.reserved) if self.reserved else {}),
        )


def context(assets, plan, jobs, supports, refits):
    """The bridge preview precedes the street footholds. Include all later parts."""
    names = plan["block_part_ids"]
    prior = {(names[p[0]], tuple(p[2:])) for p in plan["instances"]}
    for job in jobs:
        for key, pose in job["placements"]:
            entry = key, tuple(pose)
            if entry not in prior:
                yield key, [0, 0, *pose], "fitted"
                prior.add(entry)
    del prior
    yield from base.placements(assets, plan, jobs, supports, refits)


def candidates(assets, rows, *, high=None):
    """Follow the retained address after all removals, tower aliases and refits."""
    registry = renewal.load()
    receipts = survey_receipts()
    shared = {}
    start = assets.city()["counts"]["procedural_ground_chunks"]
    stop = start + assets.city()["stage3_buildings_alleys_report"]["total_buildings"]
    for key, row, label in rows:
        if key not in RECIPES or not label.startswith("base["):
            continue
        address = int(label[5:-1])
        if not start <= address < stop:
            continue
        if high is not None and address not in high:
            continue
        bid = registry.block(address)
        if len(row) not in (6, 9) or any(row[6:8]) or not np.isfinite(row[2:]).all():
            raise ValueError("Invalid or tilted upper host " + label)
        if assets.signed(assets.files[key], None) not in receipts[key]:
            raise ValueError("Unsurveyed upper wall on " + label + " " + key)
        scale = row[8] if len(row) == 9 else 1.0
        for glazing in (True, False):
            if not glazing and (high is not None or RECIPES[key][2] is None):
                continue
            identity = key, scale, glazing
            if identity not in shared:
                shared[identity] = Profile.model(key, scale, glazing=glazing, high=high is not None)
            yield Fit.mount(address, bid, key, row[2:6], shared[identity])


def overlaps(a, b, gap=GAP):
    """Conservative broad boxes, exact triangle separating axes incl. coplanar edges."""
    low, high = a.min((0, 1)), a.max((0, 1))
    left, right = b.min(1), b.max(1)
    pick = ((left <= high + gap) & (right >= low - gap)).all(1)
    if not pick.any():
        return False
    b, left, right = b[pick], left[pick], right[pick]
    a0, a1 = a.min(1) - gap, a.max(1) + gap
    own = ((a0 <= right.max(0)) & (a1 >= left.min(0))).all(1)
    if not own.any():
        return False
    a, a0, a1 = a[own], a0[own], a1[own]
    # Prefer a long elevation over a narrow plan when indexing wall panels.
    z, u, v = np.argsort((np.ptp(left + right, axis=0) + 0.5) / (np.mean(right - left, axis=0) + 0.1))
    tree = s.STRtree(s.box(a0[:, u], a0[:, v], a1[:, u], a1[:, v]))
    for start in range(0, len(b), 64):
        batch = slice(start, start + 64)
        j, i = tree.query(s.box(left[batch, u], left[batch, v], right[batch, u], right[batch, v]))
        j += start
        near = (left[j, z] <= a1[i, z]) & (right[j, z] >= a0[i, z])
        i, j = i[near], j[near]
        for k in range(0, len(i), 2048):
            if _touch(a[i[k : k + 2048]].astype(float), b[j[k : k + 2048]].astype(float), gap).any():
                return True
    return False


def walks(fits, paths):
    """Reserve 52 cm each side of an approach, from -24 cm to +2.18 m."""
    edges = [np.stack([p[:-1], p[1:]], axis=1) for p in paths if len(p) > 1]
    if not edges:
        return
    edges = np.concatenate(edges)
    low = edges.min(1) - [0.52, 0.52, 0.24]
    high = edges.max(1) + [0.52, 0.52, 2.18]
    for slot in fits:
        use = ((low <= slot.hi) & (high >= slot.lo)).all(1)
        if not use.any():
            continue
        index = Triangles()
        index.index_faces(slot.part.t)
        sweep = slot.local(edges[use]) - [0.0, 0.0, 0.24]
        if next(body_hits(index, sweep, 0.52, 2.42, tolerance=0.0), None) is not None:
            slot.blocked = "walk"


def _near(assets, rows, fits):
    """Collect relevant render and collision instances, including decorative overlays."""
    scales = old.calibration(assets)
    groups = defaultdict(list)
    for key, p, label in rows:
        groups[key].append((p, label))
    origins = np.asarray([f.pose[:3] for f in fits])
    lo = np.asarray([f.lo for f in fits])
    hi = np.asarray([f.hi for f in fits])
    for key, group in sorted(groups.items()):
        meshes = [assets.files[k] for k in (key, key + "_c") if k in assets.files]
        if not meshes:
            if old.display_only(key):
                continue
            raise FileNotFoundError(key)
        centre = np.asarray([p[2:5] for p, _ in group], dtype=float)
        size = np.asarray([p[8] if len(p) == 9 else 1.0 for p, _ in group], dtype=float)
        factor = scales.get(key, np.ones(3))
        if key in scales or "bollard" in key or "_curb_" in key:
            size[size > 1.05] = 1.0
            if key in scales:
                z = assets.bounds(meshes[0])[0, 2]
                if abs(z) > 0.005:
                    centre[:, 2] += z * size * (1.0 - factor[2])
        for path in meshes:
            bounds = assets.bounds(path) * factor
            radius = np.linalg.norm(np.abs(bounds).max(0)) * size[:, None, None]
            # Avoid a city-sized instance x facade matrix when a common
            # small prop has thousands of copies on surrounding blocks.
            pairs = []
            batch = max(1, 65536 // len(fits))
            for first in range(0, len(group), batch):
                window = slice(first, first + batch)
                a = centre[window, None, :] - radius[window]
                b = centre[window, None, :] + radius[window]
                near = ((a <= hi) & (b >= lo)).all(2)
                for local in np.flatnonzero(near.any(1)):
                    i = first + local
                    p, label = group[i]
                    turn = old.rotation(p) * size[i]
                    half = (bounds[1] - bounds[0]) * 0.5 @ np.abs(turn)
                    pivot = bounds.mean(0) @ turn + centre[i]
                    hit = near[local] & ((pivot + half >= lo) & (pivot - half <= hi)).all(1)
                    for j in np.flatnonzero(hit):
                        slot = fits[j]
                        if slot.blocked or label == f"base[{slot.row}]":
                            continue
                        transform = (factor[:, None] * turn) @ slot.turn.T
                        translation = (centre[i] - origins[j]) @ slot.turn.T
                        pairs.append((slot, label, transform, translation))
            if pairs:
                yield path, pairs


GROUP = 128
BATCH = 16384


def _groups(faces):
    """Bound runs once when the same city mesh has many nearby placements."""
    flat = faces.reshape(-1, 3)
    first = np.arange(0, len(flat), 3 * GROUP)
    low = np.minimum.reduceat(flat, first, axis=0).astype(float)
    high = np.maximum.reduceat(flat, first, axis=0).astype(float)
    return (low + high) * 0.5, (high - low) * 0.5


def _portions(faces, groups, turn, offset, low, high):
    """Reject only a fully disjoint group, then use the existing face checks."""
    if groups is not None:
        middle, extent = groups
        center = middle @ turn + offset
        # Conservatively transform all 8 box corners and include a small
        # extra allowance for numerical error far from the local origin.
        radius = extent @ np.abs(turn) + 0.0001
        keep = np.flatnonzero(((center + radius >= low) & (center - radius <= high)).all(axis=1))
        if len(keep) * 4 < len(middle) * 3:
            for i in range(0, len(keep), BATCH // GROUP):
                runs = keep[i : i + BATCH // GROUP]
                ix = (GROUP * runs[:, None] + np.arange(GROUP)).ravel()
                yield faces[ix[ix < len(faces)]]
            return
    for first in range(0, len(faces), BATCH):
        yield faces[first : first + BATCH]


def neighbors(assets, rows, fits):
    count = 0
    bounds = {}
    for path, pairs in _near(assets, rows, fits):
        faces = assets.triangles(path)
        groups = _groups(faces) if len(faces) >= 4096 and len(pairs) > 1 else None
        for slot, label, turn, offset in pairs:
            if slot.blocked:
                continue
            count += 1
            t = slot.part.t
            if id(t) not in bounds:
                bounds[id(t)] = t.min((0, 1)) - GAP, t.max((0, 1)) + GAP
            low, high = bounds[id(t)]
            for portion in _portions(faces, groups, turn, offset, low, high):
                tri = portion @ turn + offset
                use = ((tri.min(1) <= high) & (tri.max(1) >= low)).all(1)
                if use.any() and overlaps(t, tri[use]):
                    slot.blocked = label + " " + path.stem
                    break
        del faces
    return count


def paired(fits, *, existing=()):
    """Check actual new skins against one another, including the metallic returns."""
    tested = set()
    order = [*existing, *fits]
    for i, first in enumerate(order):
        if first.blocked:
            continue
        for second in order[max(len(existing), i + 1) :]:
            if second.blocked or (first.lo > second.hi).any() or (first.hi < second.lo).any():
                continue
            if first.row == second.row:
                key = first.part.name, second.part.name
                if key in tested:
                    continue
                tested.add(key)
                other = second.part.t
            else:
                other = first.local(second.part.t @ second.turn + second.pose[:3])
            if overlaps(first.part.t, other):
                second.blocked = first.part.name


def fit(assets, rows, paths, fits):
    """A narrow upper tier can leave an occupied transfer elevation intact.

    Generate a fresh surveyed assembly and repeat all three checks. Earlier
    reservations always win, even when a replacement would fit the host.
    """
    paths = list(paths)
    walks(fits, paths)
    checks = neighbors(assets, rows, fits)
    paired(fits)
    held = {f.row: i for i, f in enumerate(fits) if f.blocked and f.key in HIGH_PROBES}
    if not held:
        return checks
    high = list(candidates(assets, rows, high=held))
    walks(high, paths)
    checks += neighbors(assets, rows, high)
    paired(high, existing=[f for f in fits if not f.blocked])
    for replacement in high:
        index = held[replacement.row]
        replacement.reserved = fits[index].blocked
        fits[index] = replacement
    return checks
