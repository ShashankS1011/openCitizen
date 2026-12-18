"""Assemble the actual deck rings, including station transitions and tile seams."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import json
import math

import numpy as np

from ..walkin_survey import ROOT

SOURCE = ROOT / "Content/Data/World/meridian_next_geometry.json"
BASE = ROOT / "Content/Places/meridian_next_v2.json"
# Maximum geometric deviation of the two outer rails and centre of a fitted
# chord. Limit chord length separately to bound the local texture coordinate.
FIT = 0.016
TILES = (7, 11, 12, 14, 15, 17, 18, 21, 22, 25, 26)


@dataclass
class Line:
    name: str
    samples: np.ndarray  # xyz, grade height, station, unit tangent xy, pier
    tiles: np.ndarray  # tile that actually carries each outgoing segment
    closed: bool
    run: np.ndarray  # cumulative 3D length

    def normal(self):
        q = self.samples
        return np.column_stack((-q[:, 6], q[:, 5], np.zeros(len(q))))

    def pitch(self, i):
        """Slope of one perpendicular, rotation about its transverse pivot."""
        a, b = self.samples[i - 1], self.samples[i + 1]
        # Positive site pitch rotates X towards -Z. The shaft is vertical
        # and never receives this angle, even on the 7.6% ramps.
        return math.degrees(math.atan2(a[2] - b[2], math.dist(a[:2], b[:2])))

    def knots(self):
        p = self.samples[:, :3]
        side = 5.70 * self.normal()
        check = np.stack((p - side, p, p + side), axis=1)
        keep = [0]
        for end in range(2, len(check)):
            start = keep[-1]
            seam = self.tiles[end - 2] != self.tiles[end - 1]
            if seam or end - start > 5:
                keep.append(end - 1)
                continue
            delta = check[end] - check[start]
            rel = check[start + 1 : end] - check[start]
            alpha = (delta * rel).sum(2) / (delta * delta).sum(1)
            error = np.linalg.norm(rel - alpha[:, :, None] * delta, axis=2)
            if error.max() > FIT:
                keep.append(end - 1)
        keep.append(len(p) - 1)
        return keep


@lru_cache(maxsize=1)
def collect():
    chunks = json.loads(SOURCE.read_text())["chunks"]
    tracks = json.loads(BASE.read_text())["high_line"]["lines"]
    origins, edges = {}, {}
    for tile in chunks:
        key = int(tile["chunk_id"].split("_")[-1])
        for spline in tile.get("rail_splines", ()):
            if spline["is_closed"] or spline["deck_width_m"] != 10.6:
                raise ValueError("The beam profile or cuts changed")
            origins[key] = tuple(tile["origin"])
            points = spline["points"]
            for a, b in zip(points, points[1:]):
                start = spline["route_id"], tuple(a[:3])
                if start in edges:
                    raise ValueError(f"Repeat {start}")
                edges[start] = a, b, key
    lines = []
    for track in tracks:
        path, name = track["track"], track["id"]
        samples, tiles = [], []
        end = None
        for u, v in zip(path, path[1:]):
            start, following, tile = edges.pop((name, tuple(u)))
            if v != following[:3] or (end is not None and start != end):
                raise ValueError(f"Broken tile joint {name} {u}")
            samples.append(start)
            tiles.append(tile)
            end = following
        samples.append(end)
        p = np.asarray(samples, dtype=np.float64)
        if p.shape[1] != 8 or np.abs(np.linalg.norm(p[:, 5:7], axis=1) - 1).max() > 1.0e-6:
            raise ValueError(f"Bad frame in {name}")
        if track["closed"] and not np.allclose(p[0, :7], p[-1, :7]):
            raise ValueError("Open ring")
        lengths = np.linalg.norm(np.diff(p[:, :3], axis=0), axis=1)
        if lengths.min() < 3.47 or lengths.max() > 3.54:
            raise ValueError("Beam sampling interval changed")
        lines.append(Line(name, p, np.asarray(tiles), track["closed"], np.r_[0.0, np.cumsum(lengths)]))
    if edges or tuple(sorted(origins)) != TILES or len(lines) != 6:
        raise ValueError("Partial high-line geometry")
    return tuple(lines), origins
