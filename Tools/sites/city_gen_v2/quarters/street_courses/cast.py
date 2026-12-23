"""Small-scale profiled castings fitted to a pair of original street triangles."""

from __future__ import annotations

from collections import defaultdict
import math

import numpy as np
import shapely as s

from ...chunk_mesh import _GLB
from ...street_plating import _Sheet
from ...viaduct.kit import write_visual
from ..paving import FACES, FOLDER, PALETTE


_ROUND = [(math.cos(math.pi * i / 5.0), math.sin(math.pi * i / 5.0)) for i in range(10)]


class Deck(_Sheet):
    """Cut relief to the host diagonal. Coordinates are along and across in metres."""

    def __init__(self, out, corners, width, reserve=()):
        super().__init__(self, corners, width)
        self.out = out
        self.reserve = reserve
        # Do not split a plate on a practically rectangular span. A millimetre
        # of new diagonal on a long, near-level street makes a poor UV chart.
        drift = [abs(a + c - b - d) for a, b, c, d in zip(*corners)]
        self.planar = max(drift[:2]) < 0.002 and drift[2] < 0.00012
        other = math.dist(self.d[:2], self.c[:2])
        self.clear = self.upright and self.length > 2.42 and 0.69 * self.length < other < 1.31 * self.length

    def fits(self, a, b, low, high):
        if not self.reserve:
            return True
        u, v = a / self.length, b / self.length
        r, t = low / self.depth, high / self.depth
        corners = [(u, r), (v, r), (v, t), (u, t)]
        if u < t and r < v:
            corners.extend([(max(u, r),) * 2, (min(v, t),) * 2])
        shell = s.LineString([self.point(x, y, 0.0)[:2] for x, y in corners]).convex_hull
        return not s.dwithin(shell, self.reserve, 0.025).any()

    def face(self, pts, slot, collide):
        assert not collide
        a = pts[0]
        for b, c in zip(pts[1:], pts[2:]):
            # A cut within a couple of millimetres of a corner produces a sliver
            # smaller than the engine's position / texture quantisation.
            area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if area > 0.0028 * max(math.dist(a, b), math.dist(b, c), math.dist(c, a)):
                self.out[slot].append((a, b, c))

    def band(self, start, end, low, high, mat, h=0.008, *, tail=0.0, head=0.0):
        """Trapezoid. Signed setbacks on the outer edge give cast scarf joints."""
        self.cut(
            (
                (start / self.length, low / self.depth),
                (end / self.length, low / self.depth),
                ((end - head) / self.length, high / self.depth),
                ((start + tail) / self.length, high / self.depth),
            ),
            mat,
            h,
        )

    def seal(self, x, y, radius, mat, h):
        self.cut(
            [((x + u * radius) / self.length, (y + v * radius) / self.depth) for u, v in _ROUND], mat, h
        )

    def boss(self, x, y, dx, dy, mat):
        """A raised metal rim over the bed, bevelled on all four sides."""
        a, b, c, d = x / self.length, (x + dx) / self.length, y / self.depth, (y + dy) / self.depth
        foot = ((a, c), (b, c), (b, d), (a, d))
        u, v = 0.066 / self.length, 0.066 / self.depth
        cap = ((a + u, c + v), (b - u, c + v), (b - u, d - v), (a + u, d - v))
        # The rim occupies a single graded face; never span a change of pitch.
        if not self.planar and a < d and b > c:
            self.cut(foot, mat, 0.017)
            return
        one = [self.point(*p, 0.008) for p in foot]
        two = [self.point(*p, 0.020) for p in cap]
        for i in range(4):
            self.face((one[i - 1], one[i], two[i], two[i - 1]), mat, False)
        self.face(two, mat, False)


class Course(defaultdict):
    def __init__(self):
        super().__init__(list)

    def export(self, name, directory, reference):
        chart = _GLB(name)
        ends = np.concatenate(
            [np.stack((np.min(t, axis=(0, 1)), np.max(t, axis=(0, 1)))) for t in self.values()]
        )
        centre = np.rint((ends.min(0) + ends.max(0)) * 0.5).astype(int)
        centre[2] = math.ceil(ends[:, 2].max())  # local roof suppression stays off
        for key, triangles in sorted(self.items()):
            swatch = FACES[PALETTE[key]]
            chart.primitive(np.asarray(triangles) - centre, swatch, local_tiles=True)
            if swatch[0].startswith("MI_PBR_"):
                # Same neutral abrasion mask as quarters.paving.store_piece.
                attrs = chart.doc["meshes"][0]["primitives"][-1]["attributes"]
                index = chart.doc["accessors"][attrs["COLOR_0"]]["bufferView"]
                view = chart.doc["bufferViews"][index]
                lo, size = view["byteOffset"], view["byteLength"]
                chart.blob[lo : lo + size] = b"\xff" * size
        row = write_visual(chart, directory)
        row.update(
            path=f"{FOLDER}/SM_{name}.SM_{name}", position=centre.tolist(), blocks=[], reference=reference
        )
        return row
