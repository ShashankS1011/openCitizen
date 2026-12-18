"""Shared flower boxes in the reveal of upper shutters.

The stem axis is referenced to the top of the fill, the same datum that
locates the drip tube and the upper lip. Positive Z faces the water in the
elevation. Each box has a sheet soffit whose back edge meets the wall.
"""

from __future__ import annotations

from dataclasses import dataclass
from random import Random

from ..harbour import metal
from .shapes import roundel


@dataclass(frozen=True)
class Box:
    x: float
    top: float
    forward: float
    width: float
    seed: int

    def build(self, q):
        a = q.moved(self.x, self.top)
        d, w = self.forward, self.width
        finish = q.steel if self.seed % 2 else q.brass
        # Bushes sit in a metal liner inside the ceramic planter. It projects
        # a little beyond the cantilever, allowing water to clear the wall.
        a.box(0.0, -0.299, 0.5 * d, w - 0.116, 0.112, d + 0.018, q.graphite)
        a.box(0.0, -0.185, d - 0.24, w, 0.371, 0.566, q.hull, cut=0.121, segments=3)
        a.box(0.0, -0.073, d + 0.058, w - 0.37, 0.103, 0.057, finish)
        a.box(0.0, -0.001, d - 0.246, w - 0.104, 0.066, 0.493, metal.PILE)
        # The two lips are 5cm above the soil. The outboard vine curls over.
        for u in (-0.47, 0.009):
            a.box(0.0, 0.008, d + u, w, 0.146, 0.067, q.bronze)
        for s in (-1.0, 1.0):
            a.box((0.5 * w - 0.033) * s, 0.011, d - 0.238, 0.065, 0.143, 0.519, q.bronze)
            x = (0.5 * w - 0.339) * s
            a.beam((x, -0.666, 0.011), (x, -0.332, d - 0.124), 0.129, q.bronze)
            a.box(x, -0.495, 0.107, 0.15, 0.556, 0.214, q.steel, cut=0.038)
            roundel(a, x, -0.243, d + 0.046, 0.067)

    def plants(self):
        r = Random(self.seed)
        count = int(self.width / 0.643)
        step = (self.width - 0.53) / count
        for j in range(count):
            x = self.x + (j - 0.5 * (count - 1)) * step + r.uniform(-0.073, 0.073)
            k = r.uniform(0.69, 0.802) if self.seed in (176, 153) else r.uniform(0.72, 0.995)
            cascade = j % 4 == (self.seed // 2) % 4
            p = "strand" if cascade else ("mallow", "mat", "maiden", "mat")[(self.seed + j) % 4]
            y = self.forward - (0.091 if cascade else 0.247)
            turn = r.uniform(-11.0, 11.0) if cascade else r.uniform(-74.0, 74.0)
            yield p, x, self.top + 0.031, y, turn, k


PLANTERS = {
    "folio": (
        Box(-2.671, 4.779, 1.162, 4.984, 176),
        Box(2.816, 4.784, 1.073, 5.197, 153),
    ),
    "oriel": (
        Box(-4.341, 4.124, 1.473, 4.852, 136),
        Box(4.196, 4.591, 1.389, 4.513, 891),
    ),
}
