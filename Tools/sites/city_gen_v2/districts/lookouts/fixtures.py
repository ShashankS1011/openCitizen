"""Furnish an occupied edge around a signed central passage.

A pocket is centred on its floor. Arrivals come from -Y. Keep a straight
approach through the central opening, with a level turn off to each chair.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sin, cos, radians

import numpy as np

from ...urban_blocks import kit
from ...urban_blocks.plans import Axis
from .. import aisle_clearance as ac, streetlife
from ..roadside.fittings.hardware import finish
from ..terrace_life import seats, shade
from . import instruments, inlays


@dataclass(frozen=True)
class Stop:
    use: str
    point: tuple
    stand: tuple
    yaw: float
    height: float = 0.0

    def at(self, origin, z):
        def xyz(p):
            return [round(v, 5) for v in (*origin.xy(*p), z)]

        a = radians(self.yaw + origin.angle)
        return dict(
            use=self.use,
            point=xyz(self.point),
            approach=xyz(self.stand),
            facing=[round(sin(a), 6), round(-cos(a), 6), 0.0],
            seat_height=self.height,
        )


@dataclass(frozen=True)
class Setting:
    width: float
    depth: float
    use: str
    finish: str
    mirror: int

    @property
    def key(self):
        return f"ub49_streetlife_deck_{self.use}_{int(self.width * 10)}_{self.finish}_{'w' if self.mirror == -1 else 'e'}"

    @property
    def place(self):
        # Turn the sheltered seat towards the view. On three enclosed decks
        # the chairs face the public walk under the face of the building.
        if self.width < 6.0:
            return Axis(0.0, -0.308 if self.width < 4.0 else -0.096, 0.0)
        if self.role == "coffee":
            return Axis(-self.mirror * self.width * 0.263, -0.979, 0.0)
        return Axis(-self.mirror * (self.width * 0.25 + 0.083), -0.338, 180.0)

    @property
    def role(self):
        return "coffee" if self.use == "tea" else "bench"

    @property
    def device_x(self):
        return self.mirror * self.width * 0.245

    def stops(self):
        a = self.place
        for point, stand, height, yaw in seats.seats(self.role):
            if self.role == "coffee":
                stand = (stand[0], -0.202)
            yield Stop("seat", a.xy(*point), a.xy(*stand), a.angle + yaw, height)
        if self.use in ("navigation", "lens"):
            yield Stop("stand", (self.device_x, -0.327), (self.device_x, -1.21), 180.0)

    def approach(self, stop):
        x, y = stop.stand
        return (
            [(0.0, -self.depth * 0.5 - 1.21), (0.0, y), (x, y)]
            if abs(x) > 0.01
            else [(0.0, -self.depth * 0.5 - 1.21), (x, y)]
        )

    def model(self):
        m = kit.studio()
        f = finish(m, self.finish)
        s = self.place
        seating = m.moved(x=s.x, y=s.y, yaw=s.angle)
        if self.role == "coffee":
            streetlife.dining.coffee(seating, chairs=shade.COFFEE)
        else:
            streetlife.seating.bench(seating)
        shade._dress(m, f)
        inlays.keyline(m, f, self)
        inlays.screen(m, f, self)
        if self.width < 6.0:
            # A low shelter leaves the view over the parapet behind the
            # viewer. Its posts bear on the wide end plates beside the seat.
            shade.shade(
                seating, f, self.depth * 0.5 - s.y - 0.065, self.width - 0.32, 2.67
            )
            if self.width > 4.0:
                for side in (-1.0, 1.0):
                    shade.planter(m.moved(1.878 * side, -0.27), f, 0.788, 0.722, 0.489)
            return m
        if self.use == "tea":
            shade.shade(m.moved(x=s.x, y=-0.927), f, 2.412, 3.085, 2.668)
        else:
            shade.shade(seating, f, self.depth * 0.5 - 0.501, 2.967, 2.68)
        # Asymmetric edge. A protected focal point plus an open area of
        # paving, so passengers can see past another seated group.
        device = m.moved(x=self.device_x, y=0.678)
        if self.use == "navigation":
            instruments.instrument(device, f)
        elif self.use == "lens":
            instruments.optics(device, f)
        else:
            shade.planter(device, f, self.width * 0.382, 0.975, 0.621)
        if self.width > 7.0 and self.role != "coffee":
            other = m.moved(x=-self.mirror * 3.469, y=0.409, yaw=90)
            shade.planter(other, f, 1.838, 0.699, 0.477)
        return m


def planes(m, visible):
    triangles = [
        v
        for (key, solid), v in m.mesh.triangles().items()
        if (key >= 0 if visible else solid)
    ]
    mesh = ac.Triangles()
    mesh.index_faces(np.vstack(triangles))
    return mesh


def proof(m, setting):
    """Require body clearance to each stop and support on the actual cushion."""
    for visual in (True, False):
        mesh = planes(m, visual)
        for stop in setting.stops():
            a = np.array([*stop.point, 0.0])
            travel = np.array([[*p, 0.0] for p in setting.approach(stop)])

            def check(line, h=1.84):
                hit = next(
                    ac.body_hits(
                        mesh, list(zip(line, line[1:])), ac.RADIUS, h, tolerance=0.0
                    ),
                    None,
                )
                if hit is not None:
                    raise ValueError(
                        (
                            "Occupied deck path",
                            setting.key,
                            visual,
                            stop,
                            line.tolist(),
                            str(hit)[:155],
                        )
                    )

            check(travel + [0.0, 0.0, 0.024])
            leg = np.array([travel[-1], a])
            if stop.use == "stand":
                check(leg + [0.0, 0.0, 0.024])
                continue
            check(leg + [0.0, 0.0, stop.height + 0.03], 1.24)
            yaw = radians(stop.yaw)
            fore = np.array([sin(yaw), -cos(yaw), 0.0])
            side = np.array([fore[1], -fore[0], 0.0])
            for offset in (
                0.0 * fore,
                0.05 * fore,
                -0.05 * fore,
                0.12 * side,
                -0.12 * side,
            ):
                dist, face = mesh.ray(
                    a + offset + [0.0, 0.0, stop.height + 0.15], [0.0, 0.0, -1.0], 0.18
                )
                if face is None or abs(dist - 0.15) > 0.004:
                    raise ValueError(("Deck seat height", setting.key, visual, stop))


def export(folder, parts):
    for name, setting in sorted(parts.items()):
        model = setting.model()
        proof(model, setting)
        rec = kit.export(model, name, folder)
        half = np.array([setting.width * 0.5, setting.depth * 0.5])
        for prefix in ("", "collision_"):
            low, high = rec[prefix + "bounds_min"], rec[prefix + "bounds_max"]
            if (
                np.any(low[:2] < -half)
                or np.any(high[:2] > half)
                or not -0.147 <= low[2] <= 0.015
                or high[2] > 2.75
            ):
                raise ValueError(
                    ("Lookout outside protected envelope", name, low, high)
                )
        if not rec.get("collision_triangles") or model.lights:
            raise ValueError(("Invalid lookout", name))
        yield rec
