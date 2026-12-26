"""Attach existing furniture promenades to surveyed ground paths.

The public approach is a group-15 spur ending at an actual point on a ground
walk. For a group-14 interior segment keep the precise chosen parent and
revalidate it during graph assembly. Group-15 street junctions already have
an exact split test. No original path, stair, counter or gateway is rewritten.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import dist

import numpy as np
import shapely as s

from ...urban_blocks.verify.geometry import matrix
from ...urban_blocks.verify.replay import RADIUS
from .. import walkways

SEAT = "ub49_verge_seat"
TEA = "ub49_verge_tea"
# Contact centres on the curved timber slats and on the two upholstered settees.
PADS = {SEAT: ((0.0, 0.322), (-1.12, 0.288), (1.12, 0.288)), TEA: ((-1.375, 0.706), (1.375, 0.706))}


@dataclass
class Front:
    bid: int
    uid: str
    asset: str
    pose: tuple
    walk: int
    line: np.ndarray
    meeting: float = 0.0

    @property
    def centre(self):
        return self.at(self.meeting)

    def at(self, x):
        """Interpolate the real graded promenade instead of the kit datum."""
        path = self.line
        lengths = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(path[:, :2], axis=0), axis=1))]
        return np.round([np.interp(lengths[-1] * 0.5 + x, lengths, col) for col in path.T], 5)

    def place(self, x, y):
        return np.round(np.array([x, y, 0.0]) @ matrix(self.pose[3]) + self.pose[:3], 5)


def fronts(job):
    """Require a one-to-one match with the commissioned furniture of this block."""
    issued = {p["id"] for p in job.get("activity", ())}
    poses = {i: (key, tuple(pose)) for i, (key, pose) in enumerate(job["placements"]) if key in PADS}
    if any(len(p) != 4 for _, p in poses.values()):
        raise ValueError("Scaled street seating requires a new fit")
    for i, (row, label) in enumerate(zip(job["walks"], job["labels"], strict=True)):
        if row[1] != 17 or not label.startswith("seat "):
            continue
        name, _, number = label[5:].partition("/")
        if name not in PADS:
            continue
        line = np.array(walkways._points(row))
        found = []
        for j, (key, p) in poses.items():
            if key != name:
                continue
            limits = np.array([[-2.5, -1.12, 0.0], [2.5, -1.12, 0.0]]) @ matrix(p[3]) + p[:3]
            error = np.abs(limits - line[[0, -1]])
            if error[:, :2].max() < 0.001 and error[:, 2].max() < 0.12:
                found.append(j)
        if len(found) != 1 or not number.isdigit() or row[0] != job["bid"]:
            raise ValueError(("Unregistered furniture walk", job["bid"], i, label))
        key, pose = poses.pop(found[0])
        identity = f"{job['bid']}/verge/{number}"
        if identity in issued:
            raise ValueError(("Duplicate street seat", identity))
        issued.add(identity)
        yield Front(job["bid"], identity, key, pose, i, line)
    if poses:
        raise ValueError(("Missing visible furniture approaches", job["bid"], len(poses)))


@dataclass
class Link:
    route: int
    segment: int
    split: bool
    path: np.ndarray


class Pavement:
    """Nearest feasible circulation connection on this block only."""

    def __init__(self, job, plan):
        z = plan["z"]
        self.plot = s.geometry.shape(plan["layers"]["plot"]).buffer(-RADIUS - 0.001)
        s.prepare(self.plot)
        self.parts = []
        for i, (row, label) in enumerate(zip(job["walks"], job["labels"], strict=True)):
            if row[1] == 14:
                if not all(abs(h - z) < 0.5 for h in row[4::3]):
                    continue
            elif row[1] != 15 or label.startswith(("entrance ", "existing ", "visit ", "aisle ")):
                continue
            coords = walkways._points(row)
            for j, (p, q) in enumerate(zip(coords, coords[1:])):
                if dist(p[:2], q[:2]) >= 0.02 and abs(p[2] - q[2]) < 0.12:
                    self.parts.append((i, j, row[1], p, q))
        self.a = np.array([v[3] for v in self.parts]).reshape(-1, 3)
        self.d = np.array([v[4] for v in self.parts]).reshape(-1, 3) - self.a
        self.norm = np.sum(self.d[:, :2] ** 2, axis=1)

    def inside(self, path):
        return self.plot.covers(s.LineString(path[:, :2]))

    def project(self, start, reach):
        """Project on actual ground legs, including the middle of long avenues."""
        t = np.clip(np.sum((start - self.a)[:, :2] * self.d[:, :2], axis=1) / self.norm, 0.0, 1.0)
        ends = self.a + t[:, None] * self.d
        ds = np.linalg.norm(ends - start, axis=1)
        seen = set()
        for k in np.flatnonzero((ds <= reach) & (abs(ends[:, 2] - start[2]) < 0.055)):
            target, j, kind, a, b = self.parts[k]
            end = tuple(map(float, np.round(ends[k], 5)))
            split = kind == 14
            # An endpoint uses the original full precision, no second node.
            for p in (a, b):
                if dist(p, end) < 0.03:
                    end = p
                    split = False
                    break
            if dist(start, end) < 0.07 or end in seen:
                continue
            seen.add(end)
            yield Link(target, j, split, np.array([start, end]))

    def options(self, f):
        """Try a direct join and approaches from each end of the existing walk."""
        first = f.centre
        ranked = []
        for x in (f.meeting, -1.75, 1.75):
            start = f.at(x)
            along = dist(first, start)
            for link in self.project(start, 12.0 - along):
                length = along + dist(*link.path)
                if along:
                    link.path = np.vstack([first, link.path])
                price = length + (0.3 if link.split else 0) + (0.28 if along else 0)
                ranked.append((round(price, 5), link))
        ranked.sort(key=lambda p: p[0])
        return [link for _, link in ranked[:18] if self.inside(link.path)]


def joins(paths, branches, attachments):
    """Explicit mid-segment knuckles require the exported path to still touch."""
    seen = set()
    sites = set()
    for parent, j, visit in attachments:
        if (
            parent not in paths
            or parent in branches
            or visit not in branches
            or not 0 <= j < len(paths[parent]) - 1
            or visit in seen
        ):
            raise ValueError("Invalid ground furniture junction")
        seen.add(visit)
        a, b = np.asarray(paths[parent][j : j + 2])
        foot = np.asarray(paths[visit][-1])
        arm = b - a
        run = arm[:2] @ arm[:2]
        t = float((foot - a)[:2] @ arm[:2] / run) if run > 1.0e-8 else -1.0
        if (
            not 0.0 < t < 1.0
            or dist(a + t * arm, foot) > 0.00002
            or min(dist(a, foot), dist(b, foot)) < 0.001
        ):
            raise ValueError("Street seating misses its signed ground walk")
        site = parent, j, tuple(foot)
        if site not in sites:
            sites.add(site)
            yield (parent, j, t), [parent, j, visit]
