"""Placement and contact tests in the final Medina, including the optional overlays."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
import json

import numpy as np

from ..kharis_windworks import clearance as C
from ..kharis_windworks.clay import turn
from ..kharis_skyline import layout as skyline, build as roof
from ..kharis_craft import survey as craft

FABRIC = "sh2_multilayer_catenary_canopy_8m"
LAMP = "fs_street_lantern_post"
WINDOW = "fs_wall_window_shutter_4m"
DECK = "fs_int_floor_4m"


@dataclass(frozen=True)
class Mount:
    owner: int
    name: str
    centre: tuple
    yaw: float
    pitch: float = 0.0
    scale: float = 1.0
    mate: int = -1

    def row(self, idx):
        return [idx, 0, *self.centre, self.yaw, self.pitch, 0.0, self.scale]

    def axes(self):
        return turn(self.yaw) @ turn(self.pitch, 1)

    def packed(self):
        # Publish and test the identical numbers, including any change in
        # contact at the far end of a pitched stay caused by quantization.
        return Mount(
            self.owner,
            self.name,
            tuple(round(float(v), 6) for v in self.centre),
            round(float(self.yaw % 360.0), 6),
            round(float(self.pitch), 6),
            round(float(self.scale), 7),
            self.mate,
        )


@lru_cache(maxsize=96)
def _envelopes(path):
    """Partition the real triangles. Extend each cell over complete faces crossing its boundary."""
    tri = C.mesh(path)
    # The two front posts of contiguous market pitches approach to within 15 cm.
    size = (0.08, 0.08, 0.08) if path.stem == "kt01_spill" else (0.238, 0.238, 0.237)
    mid = tri.mean(1)
    key = np.floor(mid / size).astype(np.int32)
    key = (key[:, 0] * 1024 + key[:, 1]) * 1024 + key[:, 2]
    ids = np.argsort(key, kind="stable")
    t = tri[ids]
    first = np.r_[0, np.flatnonzero(np.diff(key[ids])) + 1]
    return np.stack(
        (np.minimum.reduceat(t.min(1), first, axis=0), np.maximum.reduceat(t.max(1), first, axis=0)), axis=1
    ).astype(float)


class Medina:
    def __init__(self, folder, names):
        # The same final poses as the roof fitter, with all three possible
        # food cart sign sizes reserved independently of the chosen lettering.
        self.city, self.dressed = skyline._prepare(folder, [])
        c = self.city
        skyline._add_layer(c, json.loads(roof.OUT.read_text()), roof.KIT)
        self.first = len(c.rows)
        self.source = craft.street()
        self.n = len(self.source["instances"])
        self.used = []
        self.bad = Counter()
        self.locked = set()
        souk = json.loads(skyline.SOUK.read_text())
        self.locked.update(r["index"] for r in souk["cuts"])
        for q in souk.get("player_spots", {}).values():
            if "point" in q:
                p = np.array(q["point"])
                c.paths.add(len(c.routes), p - [C.BODY, C.BODY, 0.077], p + [C.BODY, C.BODY, C.HEAD])
                c.routes.append((p, p, C.BODY, C.HEAD))
        self.queries = len(c.routes)
        self.volumes = np.array(c.reserved)
        self.support = {}
        for name in names:
            file = folder / ("kt01_" + name + ".glb")
            c.parts[name] = file
            c.index[name] = len(c.files)
            c.ids.append(file.stem)
            c.files.append(file)
            c.boxes[name] = _envelopes(file)
        self.labels = [c.ids[r[0]] for r in c.rows]

    def nearby(self, lo, hi):
        return self.city.solid.find(lo, hi)

    def key(self, i):
        return self.labels[i] if i < self.first else self.used[i - self.first].name

    def pose(self, i):
        return self.city.rows[i]

    def matrix(self, i):
        return C.rotation(self.city.rows[i])

    def origin(self, i):
        return np.asarray(self.city.rows[i][2:5])

    def original(self, i, name, mate=-1):
        row = self.pose(i)
        if len(row) == 9 and (row[6] or row[7] or not np.isscalar(row[8])):
            raise ValueError(f"Uncalibrated host {name} on {i}")
        return Mount(i, name, tuple(row[2:5]), row[5], scale=row[8] if len(row) == 9 else 1.0, mate=mate)

    def structural_hosts(self, items):
        for i in items:
            if i < self.n and i not in self.locked:
                yield i

    def valid_anchors(self, key):
        for i, k in enumerate(self.labels[: self.n]):
            if k == key and i not in self.locked:
                yield i

    def check(self, m, *, floorplate=False, partner=-1, extra=(), add=True):
        """A route is continuous. Check all of its intersecting spans, not just the waypoints."""
        c = self.city
        m = m.packed()
        centre = np.array(m.centre)
        axes = m.axes()
        scale = m.scale
        inverse = axes / scale
        boxes = c.boxes[m.name]
        bounds = np.array([boxes[:, 0].min(0), boxes[:, 1].max(0)])
        vertices = (bounds.mean(0) + C.SIGNS * (bounds[1] - bounds[0]) * 0.5) @ axes.T * scale
        lo, hi = vertices.min(0) + centre, vertices.max(0) + centre
        if np.any(((self.volumes[:, 0] < hi) & (self.volumes[:, 1] > lo)).all(1)):
            return "reserved"
        for j in c.paths.find(lo, hi):
            a, b, r, h = c.routes[j]
            if floorplate and hi[2] <= min(a[2], b[2]) + 0.034:
                continue
            # Work in a world-aligned conservative box for pitched ties.
            # A person beneath one stays upright independently of the tie.
            if m.pitch:
                low = np.minimum(a, b) - [r, r, 0.077]
                high = np.maximum(a, b) + [r, r, h]
                if C.intersects(C.mesh(c.parts[m.name]) @ axes.T * scale + centre, low, high):
                    return "path"
                continue
            start, end = (a - centre) @ inverse, (b - centre) @ inverse
            down = np.array([r, r, h]) / scale
            up = np.array([r, r, 0.077]) / scale
            if C._slab(start, end, boxes[:, 0] - down, boxes[:, 1] + up):
                low = np.minimum(start, end) - down
                high = np.maximum(start, end) + up
                if C.intersects(C.mesh(c.parts[m.name]), low, high):
                    return "path"
        for j in c.solid.find(lo - 0.086, hi + 0.086):
            if j in (m.owner, partner) or j in extra:
                continue
            if self.key(j) == WINDOW:
                # Keep an opening for the new window insert inside its original shutter.
                tilt = np.linalg.inv(self.matrix(j))
                v = (vertices + centre - self.origin(j)) @ tilt.T
                if np.all(v.min(0) < [1.18, 0.955, 3.27]) and np.all(v.max(0) > [-1.18, -0.41, 1.07]):
                    return "shutter"
            if c._blocked(j, centre, inverse, scale, boxes, vertices):
                return str(j) + " " + self.key(j)
        if add:
            c.solid.add(len(c.rows), lo, hi)
            self.used.append(m)
            c.rows.append(m.row(c.index[m.name]))
        return ""
