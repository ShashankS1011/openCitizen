"""Authoring positions on existing wall chords, in metres and site-local degrees."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import json
import math
import numpy as np

from ..walkin_survey import ROOT
from ..coastal_service import PLAN_RADIUS_M, tide

SOURCE = ROOT / "Content/Data/World/meridian_next_geometry.json"
BASE = ROOT / "Content/Places/meridian_next_v2.json"


@lru_cache(maxsize=1)
def geometry():
    return json.loads(SOURCE.read_bytes())["chunks"]


@dataclass
class Bank:
    tile: int
    number: int
    q: dict
    mid: np.ndarray
    along: np.ndarray
    inland: np.ndarray
    length: float
    rise: float

    @property
    def yaw(self):
        return math.degrees(math.atan2(self.along[1], self.along[0]))

    def survey(self, x=0.0, y=0.0, z=0.0):
        return self.mid + x * self.along + y * self.inland + [0.0, 0.0, z + x * self.rise]

    def pose(self, x=0.0, y=0.0, z=0.0, turn=0.0):
        return (*[round(float(v), 5) for v in self.survey(x, y, z)], round(self.yaw + turn, 5))

    @property
    def wet(self):
        return tide(*self.mid[:2]) - self.mid[2]


@lru_cache(maxsize=None)
def bank(tile, number):
    q = geometry()[tile]["quay_walls"][number]
    a, b = np.float64(q["p0"]), np.float64(q["p1"])
    length = math.dist(a[:2], b[:2])
    direction = (b - a) / length
    rise = direction[2].item()
    direction[2] = 0.0
    inland = np.array([-direction[1], direction[0], 0.0])
    if np.linalg.norm(inland[:2] - q["inward_n"]) > 0.0005:
        raise ValueError("Quay face has changed orientation")
    return Bank(tile, number, q, (a + b) * 0.5, direction, inland, length, rise)


def jetty():
    """The small public landing west of the main garden, excluding the ship aprons."""
    quay = bank(14, 31)
    if not quay.q.get("has_dock_landing") or quay.q.get("widened") or quay.q.get("apron_mouth_m"):
        raise ValueError("Expected the existing west pilot stair")
    if math.dist(quay.mid, (-2.14, 259.095, 3.71)) > 0.001 or abs(tide(*quay.mid[:2], PLAN_RADIUS_M) - quay.mid[2] + 4.12246) > 0.01:
        raise ValueError("Changed slope or shoreline")
    return quay


def pier_pose():
    q = jetty()
    n = np.float64(q.q["inward_n"])
    # Use the same axis as the existing landing. Millimetres count at the first riser.
    return (*q.mid[:2], 1.0, round(math.degrees(math.atan2(-n[0], n[1])), 5))
