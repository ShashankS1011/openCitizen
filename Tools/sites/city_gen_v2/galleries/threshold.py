"""Sloped utility aprons on the old crossing footings.

One tree bed and three shelters used to occupy the old concrete toes.
An inset grate sits over each toe. The sides taper to the street grade.
"""

from __future__ import annotations
from dataclasses import dataclass

from ..harbour import metal
from ..waterfront_mesh import rect
from .shapes import roundel


@dataclass(frozen=True)
class Apron:
    width: float
    depth: float
    pose: tuple
    drop: float

    @property
    def run(self):
        return self.drop * 3.92

    def course(self, delta, z):
        profile = rect(
            0.0, 0.0, z, self.width + 0.023 + 2.0 * delta, self.depth + 0.023 + 2.0 * delta, 0.022 + delta, 6
        )
        if self.width > 5.0:
            # The back of the long model faces a dropped kerb. At the
            # northern turning only 2.45 m of pavement remain to the west.
            # Keep the skirt over 10 cm inside it with the full deck width.
            ridge = self.depth * 0.5 + 0.0115
            return [(x, min(y, ridge + (y - ridge) * 0.75), h) for x, y, h in profile]
        return profile

    def sill(self, q):
        # Meet the support at its full width, without a straight vertical riser.
        # The first surface is the stone wearing course. Two dark joints and a
        # fine change in metal announce the slope from either direction.
        edge = self.course(0.0, 0.006)
        toe = self.course(self.run, -self.drop)
        q.loft([toe, edge], metal.CONCRETE)
        q.loft([self.course(self.run, -self.drop + 0.001), self.course(0.0, 0.0091)], -1, True)
        for z, lo, hi, m in (
            (0.007, -0.28, -0.255, q.bronze),
            (0.008, -0.393, -0.289, q.deck),
            (0.005, -0.46, -0.435, q.brass),
            (0.006, -0.561, -0.529, q.bronze),
        ):

            def border(t, h):
                return self.course(-t * self.run, (1.0 + t) * 0.006 + t * self.drop + h)

            q.loft(
                [border(lo, -0.009), border(lo, z), border(hi, z), border(hi, -0.009), border(lo, -0.009)],
                m,
                caps=False,
            )
        # The outer reveal, tactile grate bars and hinge bolts follow the
        # plaza tramline and service plate language used on the old quay.
        q.rim(0.0, 0.0, -0.021, self.width - 0.023, self.depth - 0.025, 0.068, 0.088, 0.033, q.brass, 4)
        q.rim(0.0, 0.0, -0.017, self.width - 0.218, self.depth - 0.218, 0.031, 0.071, 0.028, q.deck, 4)

    def grate(self, q):
        side = self.depth - 0.419
        q.box(0.0, 0.0, -0.002, self.width - 0.381, side, 0.021, q.graphite, cut=0.116)
        centre = self.depth * 0.176
        for sign in (-1.0, 1.0):
            p = q.moved(y=sign * side * 0.281)
            width = self.width - 0.526
            d = side * 0.372
            p.box(0.0, 0.0, 0.003, width, d, 0.017, metal.GRATE, cut=0.031)
            k = round(width / 0.281)
            for j in range(k - 1):
                x = (j + 1.0 - k * 0.5) * width / k
                p.box(x, 0.0, 0.004, 0.038, d + 0.041, 0.021, q.bronze)
            for j in range(6):
                p.box(0.0, (j - 2.5) * d / 6.0, 0.004, width + 0.024, 0.025, 0.026, q.deck)
            q.box(0.0, sign * (side * 0.081), 0.006, width - 0.068, 0.034, 0.013, q.brass)
        # Two separate access lids flank the relief marking the run of drains.
        span = self.width * 0.5 - 0.566
        for side in (-1.0, 1.0):
            p = q.moved(x=side * (0.29 + span * 0.5))
            p.box(0.0, 0.0, 0.004, span, centre * 0.709, 0.015, q.deck, cut=0.072)
            n = 4 if self.width > 5.0 else 3
            for k in range(n):
                x = (k + 0.5 - 0.5 * n) * span / n
                p.box(x, 0.0, 0.005, span / n - 0.028, centre * 0.602, 0.019, q.bronze, cut=0.056)
                for sy in (-1.0, 1.0):
                    for sx in (-1.0, 1.0):
                        roundel(p, x + sx * (span * 0.5 / n - 0.082), sy * centre * 0.21, 0.012, 0.018)
        q.drum(0.0, 0.0, 0.003, 0.242, 0.242, 0.017, q.brass, 24)
        q.drum(0.0, 0.0, 0.005, 0.199, 0.199, 0.018, q.deck, 24)
        q.ring(0.0, 0.0, 0.012, 0.122, 0.122, 0.029, 0.011, q.brass, 24)

    def build(self, q):
        self.sill(q)
        self.grate(q)


# The kerb returns intrude 8 mm and 46 mm through the old pad tops.
# Place the plate above their highest trim, as well as the concrete.
APRONS = (
    ("south", Apron(6.10, 3.30, (-70.47, 272.60, 3.886, 17.54), 0.227)),
    ("north", Apron(4.04, 4.02, (-68.65, 285.76, 3.893, 270.0), 0.224)),
)


def positions():
    for name, surface in APRONS:
        yield name, surface.pose, 1.0
    # Two identical utility pads on the north turning. Their surrounding
    # dropped kerb levels differ, but both fit inside the south runout.
    yield "south", (-91.35, 412.0, 4.121, 90.0), 1.0
    yield "south", (-68.0, 388.65, 4.018, 180.0), 1.0
