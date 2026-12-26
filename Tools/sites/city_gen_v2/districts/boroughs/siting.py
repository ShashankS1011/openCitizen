"""Keep groups on the same frontage, including their service side and address."""

from __future__ import annotations

from dataclasses import dataclass
from math import hypot
import numpy as np
import shapely as s

from ...quarters import wards
from ...quarters.plan import Axis
from .. import street_trade
from .lot import parts, pad, union
from . import modules


@dataclass(frozen=True)
class Setting:
    role: str
    key: str
    axis: Axis
    z: float
    source: str
    group: int
    destination: tuple | None

    @property
    def pose(self):
        return [self.axis.x, self.axis.y, self.z, self.axis.angle]

    @property
    def outline(self):
        return modules.SIZES[self.role].outline(self.axis)


def frame(x, y, angle):
    return Axis(
        round(float(x), 5),
        round(float(y), 5),
        round((float(angle) + 180.0) % 360.0 - 180.0, 5),
    )


def offer(lot, axis, role, source, group, *, visit=False):
    size = modules.SIZES[role]
    a = frame(axis.x, axis.y, axis.angle)
    floor = lot.plots[size.height]
    if not s.contains_xy(floor, *a.xy(0.0, (size.front + size.back) * 0.5)):
        return
    cover = size.outline(a)
    if not floor.covers(cover) or lot.blocked(cover):
        return
    apron = None
    target = line = None
    if visit or role in ("home", "basin", "yard", "trade", "kitchen", "statue"):
        r = {"basin": 4.35, "kitchen": 2.0, "home": 1.12, "trade": 1.21, "yard": 1.05}.get(
            role, size.width * 0.5
        )
        apron = a.box(
            -r, size.aisle - 0.58, r, max(size.front + 0.03, size.aisle + 0.58)
        )
        if not lot.travel.covers(apron) or lot.blocked(apron):
            return
        pair = lot.connect(a, size, apron)
        if pair is None:
            return
        target, line = pair
    key = modules.occupation(lot.edition, role, group, lot.stock, lot.palette)
    if key not in lot.palette:
        raise ValueError(("No model", role, key))
    item = Setting(role, key, a, lot.z, source, group, target)
    lot.restrict(cover, apron, line, item)
    return item


def _midpoints(lot, size):
    # Erode by the inscribed circle before considering rotations. A last
    # centre at the maximum width keeps a thin court from missing a whole lot.
    height = size.back - size.front
    radius = min(size.width, height) * 0.495
    region = lot.plots[size.height]
    centres = pad(region, -radius)
    if centres.is_empty:
        return
    stride = min(1.0, radius * 0.28)
    for section in parts(centres):
        area = section.area
        if area > 1.0:
            g = lot.base.local_geometry(section)
            x0, y0, x1, y1 = g.bounds
            x = np.arange(x0, x1, stride)
            y = np.arange(y0, y1, stride)
            gx, gy = np.meshgrid(x, y)
            gx = gx.ravel()
            gy = gy.ravel()
            keep = s.contains_xy(g, gx, gy)
            if keep.any():
                e, n = lot.base.xy(gx[keep], gy[keep])
                yield np.stack((e, n), axis=1)
        pole = s.maximum_inscribed_circle(section, tolerance=0.22)
        if not pole.is_empty:
            yield np.array(pole.coords[:1])


def _frames(lot, role):
    size = modules.SIZES[role]
    w = size.width
    h = size.back - size.front
    mid = 0.5 * (size.front + size.back)
    centres = list(_midpoints(lot, size))
    if not centres:
        return
    seeds = np.concatenate(centres)
    if len(seeds) == 0:
        return
    axis = lot.base
    # The copied project still faces its new street after a quarter turn.
    for k in range(4):
        angle = axis.angle + 90.0 * k
        a = Axis(0.0, 0.0, angle)
        delta = np.asarray(
            [
                a.xy(x, y)
                for x, y in [
                    (-w * 0.5, -h * 0.5),
                    (w * 0.5, -h * 0.5),
                    (w * 0.5, h * 0.5),
                    (-w * 0.5, h * 0.5),
                ]
            ]
        )
        shape = seeds[:, None, :] + delta[None, :, :]
        floor = lot.plots[size.height]
        ix = s.contains_xy(floor, shape[:, :, 0], shape[:, :, 1]).all(axis=1)
        if not ix.any():
            continue
        rows = seeds[ix][s.covers(floor, s.polygons(shape[ix]))]
        if len(rows) == 0:
            continue
        # Determine if a real frontage is reachable. Test the facing side
        # *before* favouring the nearest point across a building.
        reach = rows + np.array(a.xy(0.0, size.aisle - mid))
        r = s.contains_xy(lot.walkable, reach[:, 0], reach[:, 1])
        rows = rows[r]
        reach = reach[r]
        if not len(rows):
            continue
        d, j = lot.index.query(reach, k=6)
        ids = np.minimum(j, len(lot.points) - 1)
        direction = lot.points[ids, :2] - reach[:, None, :]
        facing = direction @ np.array(a.xy(0.0, -1.0))
        costs = d + np.where(
            (facing < 0.02) | (d <= 0.76),
            60.0,
            1.7 * (1.0 - facing / np.maximum(d, 0.2)),
        )
        closeness = costs.min(axis=1)
        guide = lot.ideas.get(role, lot.guide_index)
        g, _ = guide.query(rows)
        score = 0.54 * closeness + 0.18 * np.minimum(32.0, g)
        if role == "home":
            score -= s.contains_xy(lot.received, *rows.T) * 4.0
        if role in ("basin", "trade", "kitchen", "yard"):
            score -= s.contains_xy(lot.squares, *rows.T) * 3.9
        # Prefer edges for houses. Leave clear light wells at the centres.
        if role in ("home", "trade", "kitchen"):
            foot = rows + np.array(a.xy(0.0, h * 0.5 + 0.84))
            score += s.contains_xy(floor, *foot.T) * 1.22
        x, y = a.xy(0.0, -mid)
        for n, (e, v) in enumerate(rows):
            if closeness[n] < 27.0:
                yield round(float(score[n]), 3), Axis(e + x, v + y, angle), "infill"


def rank(lot, role):
    size = modules.SIZES[role]
    options = []
    for key, a in lot.stock.get(role, ()):
        options.append((-4.0, a, "original"))
    if len(lot.points):
        options.extend(_frames(lot, role))
    options.sort(key=lambda q: q[0])
    # Repeated nearly identical poses should not consume the whole budget.
    visited = set()
    for cost, a, name in options:
        item = round(a.x * 0.74), round(a.y * 0.74), round(a.angle / 20.0)
        if item in visited:
            continue
        visited.add(item)
        yield a, name
        if len(visited) >= 96:
            break


def settle(lot):
    """First the larger groups that change the character of a street."""
    axes = {}
    primary = []
    for n, role in enumerate(lot.target):
        if role not in axes:
            axes[role] = list(rank(lot, role))
        row = []
        # Start a new rank at an inherited frontage. Adjoining units should
        # share that wall, not form an unrelated object at a second centroid.
        for old in primary:
            if role in ("home", "yard", "trade", "kitchen") and old.role == role:
                w = modules.SIZES[role].width
                for side in (1.0, -1.0):
                    row.append((old.axis.subframe(side * (w + 0.22), 0.0), "row"))
        for a, src in [*row, *axes[role]]:
            if item := offer(lot, a, role, src, n):
                primary.append(item)
                break
    # Civic uses have a 4.6 m sculptural version for narrow pedestrian
    # islands. A service or market frontage fits the shallower backlots.
    if len(primary) < len(lot.target):
        prefer = lot.family in ("foundry", "freight")
        if "basin" in lot.target and not any(x.role == "basin" for x in primary):
            alt = ["yard" if prefer else "statue"]
        else:
            alt = []
        if not primary or len(lot.target) > 2 or "kitchen" in lot.target:
            alt.append("yard" if prefer and not primary else "trade")
        for j, role in enumerate(alt):
            if len(primary) >= len(lot.target):
                break
            if role not in axes:
                axes[role] = list(rank(lot, role))
            for a, src in axes[role]:
                if item := offer(lot, a, role, src, 10 + j):
                    primary.append(item)
                    break
    return primary
