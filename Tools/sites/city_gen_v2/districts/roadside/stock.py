"""Compact index of the signed level-three poses near candidate sidewalks."""

from __future__ import annotations

import hashlib
import json

import numpy as np
import shapely as s

from ...quarters import survey
from ...urban_blocks.verify.sources import Sources
from .. import _walk_scene
from ..bridges.bridge_surfaces import SECTIONS


def _poses(assets, layout):
    removed = {r[0] for r in layout["renewal"]["rows"]}
    yield from _walk_scene.retained(
        assets,
        removed,
        layout["concourse_floors"],
        layout.get("span_refits", ()),
        layout.get("fixture_refits", ()),
    )
    keys = layout["block_part_ids"]
    for i, row in enumerate(layout["instances"]):
        yield keys[row[0]], row, f"quarter[{i}]"


def _courses(layout, assets):
    """Only the signed rain channels and street markings can meet a mounting shoe."""
    if not layout.get("paving"):
        return frozenset()
    roots = {file.parent for key, file in assets.files.items()
             if key.startswith("mp45_") and key in layout["block_part_ids"]}
    for folder in sorted(roots):
        source = folder / "meridian_paving.json"
        if not source.is_file():
            continue
        raw = source.read_bytes()
        if hashlib.sha256(raw).hexdigest() != layout["paving"]:
            continue
        assets.watch(source)
        return frozenset(
            p["id"] for p in json.loads(raw)["parts"]
            if p.get("streets") and not p.get("collision_triangles")
            and assets.files.get(p["id"]) == folder / (p["id"]+".glb")
        )
    return frozenset()


class Stock:
    def __init__(self, layout, folders, panels):
        assets = self.assets = Sources(folders)
        self.factors = _walk_scene.calibration(assets)
        self.courses = _courses(layout, assets)
        self.ground = []
        self.rows = []
        self.active = list(assets.active())
        self.extents = {}
        tree = s.STRtree([p.outline for p in panels])
        batch = []

        def keep():
            boxes, _, _ = survey.obbs(batch, self.extents)
            hits = tree.query(boxes, predicate="dwithin", distance=2.0)
            self.rows.extend(batch[i] for i in np.unique(hits[0]))
            batch.clear()

        for key, row, role in _poses(assets, layout):
            if role.startswith("base["):
                self.active[int(role[5:-1])] = (key, row)
            if role.startswith("ground["):
                if row[5] or len(row) != 6:
                    raise ValueError(("Rotated ground tile", key))
                self.ground.append((key, np.asarray(row[2:5])))
                continue
            if key not in self.extents:
                boxes = [assets.bounds(path) for path in self.paths(key)]
                if not boxes:
                    raise ValueError(("Missing roadside neighbour", key))
                bound = np.r_[np.min(boxes, axis=0)[0], np.max(boxes, axis=0)[1]]
                if key in self.factors:
                    bound *= np.tile(self.factors[key], 2)
                self.extents[key] = bound
            # Match District's calibration and its contact-height correction.
            if key in self.factors or "bollard" in key or "_curb_" in key:
                row = list(row)
                scale = row[8] if len(row) == 9 else 1.0
                if scale > 1.05:
                    row[8] = scale = 1.0
                if key in self.factors:
                    z = assets.bounds(assets.files[key])[0, 2]
                    if abs(z) > 0.005:
                        row[4] += float(z * scale * (1 - self.factors[key][2]))
            batch.append((key, row))
            if len(batch) == 12000:
                keep()
        if batch:
            keep()
        if self.rows:
            boxes, self.low, self.high = survey.obbs(self.rows, self.extents)
        else:
            boxes, self.low, self.high = [], np.empty(0), np.empty(0)
        self.index = s.STRtree(boxes)
        self.bridges = [
            boxes[i]
            for i, (key, _) in enumerate(self.rows)
            if key in SECTIONS or "bridge" in key or key.startswith("ub49_span_")
        ]

    def paths(self, key):
        proxy = _walk_scene.CANOPY.get(key, key) + "_c"
        return [self.assets.files[k] for k in (key, proxy) if k in self.assets.files]

    def empty(self, panels):
        """A utility or street prop centred at this grade claims the panel."""
        centres = s.centroid(self.index.geometries)
        tree = s.STRtree(centres)
        blocked = set()
        for i, p in enumerate(panels):
            start = p.mid(0)
            d = p.mid(1) - start
            for j in tree.query(p.outline, predicate="intersects"):
                t = float(np.dot(np.asarray(centres[j].coords[0]) - start[:2], d[:2])) / p.length**2
                z = start[2] + np.clip(t, 0.0, 1.0) * d[2]
                if not z - 0.5 < self.low[j] < z + 0.45 or not z + 0.3 < self.high[j] < z + 18.0:
                    continue
                key, row = self.rows[j]
                bounds = self.extents[key]
                width = (bounds[3:5] - bounds[:2]).max() * (row[8] if len(row) == 9 else 1.0)
                if 0.08 < width < 15.0:
                    blocked.add(i)
                    break
        return [p for i, p in enumerate(panels) if i not in blocked]
