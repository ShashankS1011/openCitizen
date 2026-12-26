"""Measure short walking lanes on the published floor, collision and venue meshes."""

from __future__ import annotations

import numpy as np
import shapely as s

from ..urban_blocks.verify.design import sample_floor
from ..urban_blocks.verify.geometry import Triangles, body_hits, matrix
from ..urban_blocks.verify.layout import Walk
from ..urban_blocks.verify.replay import HEIGHT, RADIUS, SHOE, measure
from . import vendors


def supported(scene, points):
    """Require supported shoes and floor under the entire swept horizontal disk.

    These are short indoor or market approaches on the same deck. A steep
    ramp, bridge above or floor one level down must never supply the area.
    """
    band = np.array([RADIUS, RADIUS, 0.081])
    for a, b in zip(points, points[1:]):
        run = np.linalg.norm(b[:2] - a[:2])
        if run < 0.001 or abs(b[2] - a[2]) > 0.74 * run + 0.001:
            return "grade"
        h, _, spans = sample_floor(scene, np.array([a, b]))
        if not np.isfinite(h).all() or max(abs(h - [a[2], b[2]])) > 0.041:
            return "height"
        lo, hi = spans[spans[:, 0].argsort(), :2].T
        if (lo[1:] > np.maximum.accumulate(hi)[:-1] + 1.0e-6).any():
            return "gap"
        indices = scene.box(np.minimum(a, b) - band, np.maximum(a, b) + band, floor=True)
        faces = scene.tri[indices]
        # Restrict the entire footprint to faces in the common height band.
        z = faces[:, :, 2]
        keep = (z.min(1) >= max(a[2], b[2]) - 0.081) & (z.max(1) <= min(a[2], b[2]) + 0.081)
        # Circumscribe the true radius, including the chords on the caps.
        footprint = s.LineString([a[:2], b[:2]]).buffer(RADIUS / np.cos(np.pi / 64), quad_segs=16)
        if not s.union_all(s.polygons(faces[keep, :, :2])).covers(footprint):
            return "edge"
    return ""


class Furnishings:
    """Venue art can protrude past a proxy, particularly stock behind a counter."""

    def __init__(self, district, jobs, *, extra=()):
        self.assets = district.assets
        self.meshes, self.poses = {}, []
        boxes = []
        for job in jobs:
            for key, pose in job["placements"]:
                if not (
                    key in vendors.WORKTOPS
                    or key in vendors.BOOTHS
                    or key.startswith(extra)
                    or key.startswith(("ub49_streetlife_", "ub49_streetgoods_", "ub49_apron_hall_"))
                ):
                    continue
                if len(pose) != 4:
                    raise ValueError(f"Expected upright unit scale for venue {key}")
                lo, hi = self.assets.bounds(self.assets.files[key])
                pos = np.array(pose[:3])
                turn = matrix(pose[3])
                centre = pos + (0.5 * (lo + hi)) @ turn
                half = (0.5 * (hi - lo)) @ abs(turn)
                boxes.append(s.box(*(centre - half)[:2], *(centre + half)[:2]))
                self.poses.append((key, pos, turn.T))
        self.tree = s.STRtree(boxes)

    def obstruction(self, points, *, shoe=SHOE, height=HEIGHT):
        for i in sorted(self.tree.query(s.LineString(points), predicate="dwithin", distance=RADIUS)):
            key, pos, turn = self.poses[i]
            if key not in self.meshes:
                mesh = self.meshes[key] = Triangles()
                mesh.index_faces(self.assets.triangles(self.assets.files[key]))
            feet = (points - pos) @ turn + [0.0, 0.0, shoe]
            if next(
                body_hits(self.meshes[key], list(zip(feet, feet[1:])), RADIUS, height, tolerance=0.0),
                None,
            ):
                return key
        return ""


class Occupants:
    """Test against all other places, including paired and neighbouring seats."""

    def __init__(self, jobs):
        self.poses = [
            (p["id"], i, u["use"], u["point"])
            for j in jobs
            for p in j.get("activity", ())
            for i, u in enumerate(p["slots"])
        ]
        self.tree = s.STRtree([s.Point(pt) for *_, pt in self.poses])

    def others(self, identity, points):
        for i in sorted(self.tree.query(s.LineString(points), predicate="dwithin", distance=2 * RADIUS)):
            name, num, use, pt = self.poses[i]
            if (name, num) != identity and (
                points[:, 2].min() < pt[2] + HEIGHT and points[:, 2].max() + HEIGHT > pt[2]
            ):
                yield name, num, use


def assess(scene, furnishings, occupants, identity, points):
    """Require a clear walk while all other standing and seated positions are taken."""
    for _, _, use in occupants.others(identity, points):
        return f"occupied {use}"
    reason = supported(scene, points)
    if reason:
        return reason
    failures = measure(scene, [Walk(0, 15, points, None)])["failures"]
    if failures:
        error = failures[0]
        return error.get("owner", error["kind"])
    key = furnishings.obstruction(points)
    return "art " + key if key else ""
