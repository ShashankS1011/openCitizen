"""Screen whole proposed volumes against visible *and* colliding old geometry."""

from __future__ import annotations

from collections import defaultdict
import numpy as np
import shapely as s

from ...quarters import survey
from .. import _walk_scene
from ..bridges.bridge_clearance import subset
from ..bridges.bridge_surfaces import variants
from .structure import PITCH


def _existing(district, data):
    assets = district.assets
    active = assets.active()
    city = assets.city()
    retired = {r[0] for r in data["renewal"]["rows"]}
    for key, row, tag in _walk_scene.retained(
        assets,
        retired,
        data["concourse_floors"],
        data.get("span_refits", ()),
        data.get("fixture_refits", ()),
    ):
        yield key, row, tag
        if tag.startswith("base["):
            i = int(tag[5:-1])
            if i < len(city["instances"]) and key == active[i][0]:
                for k, p in list(variants(city, active, i))[1:]:
                    yield k, p, f"fallback[{i}]"
    keys = data["block_part_ids"]
    for i, row in enumerate(data["instances"]):
        yield keys[row[0]], row, f"quarter[{i}]"


def surrounding(district, data, targets):
    """Bound readback by observed deck envelopes. Include the lower stair shoes,
    which are seated in their own platform but must avoid other structures.
    """
    files = district.assets.files
    factors = _walk_scene.calibration(district.assets)
    ranges = {}
    tree = s.STRtree([t[0] for t in targets])
    low = np.array([t[1] for t in targets])
    high = np.array([t[2] for t in targets])
    pairs = defaultdict(list)

    def collect(batch):
        area, b, t = survey.obbs([(k, p) for k, p, _ in batch], ranges)
        i, j = tree.query(area, predicate="intersects")
        ok = (b[i] <= high[j]) & (t[i] >= low[j])
        for a, c in zip(i[ok], j[ok]):
            pairs[c].append(batch[a])

    stage = []
    for key, row, tag in _existing(district, data):
        if key not in ranges:
            bounds = [district.assets.bounds(files[n]) for n in (key, key + "_c") if n in files]
            if not bounds:
                raise ValueError(f"No GLB in vertical survey: {key}")
            ranges[key] = np.r_[np.min(bounds, axis=0)[0], np.max(bounds, axis=0)[1]]
            if key in factors:
                ranges[key] *= np.tile(factors[key], 2)
        if key in factors or "bollard" in key or "_curb_" in key:
            row = list(row)
            if len(row) == 9 and row[8] > 1.05:
                row[8] = 1.0
            if key in factors:
                z = district.assets.bounds(files[key])[0, 2]
                if abs(z) > 0.005:
                    row[4] += z * (row[8] if len(row) == 9 else 1.0) * (1.0 - factors[key][2])
        stage.append((key, row, tag))
        if len(stage) == 12000:
            collect(stage)
            stage = []
    if stage:
        collect(stage)
    return pairs


class Neighbours:
    """Check the full stepped building profile, conservatively projecting
    existing faces at the occupied elevations. Never infer a free volume
    from an absence of nearby route collisions.
    """

    def __init__(self, district, bid, pairs, volume, z):
        blocks = []
        tag = f"ub49_lot{bid}_walk"
        for _, key, role, faces in subset(district.assets, {0: pairs}, {0: volume}):
            # This is the one intended bearing. Continue to account for
            # its barriers and the complete projecting fascia elsewhere.
            if key in (tag, tag + "_c"):
                faces = faces[faces[:, :, 2].max(1) > z + 0.025]
            if len(faces):
                blocks.append((key, faces))
        self.source = [key for key, _ in blocks]
        if not blocks:
            self.tree = None
            return
        t = np.concatenate([t for _, t in blocks])
        self.owner = np.repeat(np.arange(len(blocks)), [len(t) for _, t in blocks])
        lo, hi = t.min(1), t.max(1)
        self.lo, self.hi = lo[:, 2] - z, hi[:, 2] - z
        self.tree = s.STRtree(s.box(lo[:, 0], lo[:, 1], hi[:, 0], hi[:, 1]))
        self.xy = t[:, :, :2].copy()

    def hit(self, shape, bottom, top):
        if self.tree is None:
            return None
        i = self.tree.query(shape)
        i = i[(self.lo[i] <= top) & (self.hi[i] >= bottom)]
        if not len(i):
            return None
        # Degenerate XY projections of walls and columns are lines or
        # points, and must participate just like horizontal faces.
        projection = s.convex_hull(s.multipoints(self.xy[i]))
        block = i[s.intersects(projection, shape)]
        return self.source[self.owner[block[0]]] if len(block) else None

    def obstruction(self, candidate):
        pose, span = candidate.pose, candidate.span
        outside = pose.global_geometry(s.box(*span.footprint.buffer(0.27).bounds))
        return self.hit(outside, -0.37, PITCH + 2.48) or self.hit(
            pose.global_geometry(span.units), PITCH - 0.81, PITCH + span.height + 0.08
        )
