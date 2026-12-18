"""Local registration of aperture optics. One panel per corresponding lens."""

from __future__ import annotations
from dataclasses import dataclass
import math
import numpy as np

from Tools.sites.frontier_works.stock import frame, turn
from Tools.sites.frontier_works.pelagos import _canvas

SNOW = (0.795, 0.916, 1.0)
WARM = (1.0, 0.702, 0.392)
AIR = (1.0, 0.891, 0.732)


@dataclass(frozen=True)
class Lamp:
    point: tuple
    aim: tuple
    along: tuple
    span: tuple
    power: float
    reach: float
    colour: tuple

    def basis(self):
        return frame(self.aim, self.along)

    def at(self, x, y, z):
        return np.asarray(self.point) + self.basis() @ (x, y, z)

    def mount(self, tag, pose):
        m = turn(pose[3])
        axes = m @ self.basis()
        pos = m @ np.array(self.point) + pose[:3]

        def vec(x):
            return [round(float(a), 7) or 0.0 for a in x]

        return dict(
            module=tag,
            point=vec(pos),
            aim=vec(axes[:, 2]),
            axis=vec(axes[:, 0]),
            width_m=self.span[0],
            height_m=self.span[1],
            colour=list(self.colour),
            lumens=self.power,
            reach_m=self.reach,
        )


def pipe_rail(y):
    """Centre and gradient of the actual fw01_siphon saddle."""
    t = y / 18.37 + 0.5
    a = math.pi * t
    z = 5.36 + 3.2 * math.sin(a) + 0.42 * math.sin(a * 2.0)
    slope = math.pi / 18.37 * (3.2 * math.cos(a) + 0.84 * math.cos(a * 2.0))
    return z, slope


def arch_lamps():
    for j in (1, 3.5, 6, 8.5, 11):
        y = (0.035 + j * (0.93 / 12.0) - 0.5) * 18.37
        z, tangent = pipe_rail(y)
        a = 1.0 if y < 0 else -1.0
        yield Lamp(
            (1.94, y * 0.948, z - 0.958),
            (-1.37, a * 0.269 if j != 6 else 0.0, 0.85),
            (0.0, 1.0, tangent),
            (1.477, 0.142),
            # The two outboard fittings have shorter throws, protecting
            # the inhabited roof behind each end of the lower arc.
            108000.0,
            3.86 if j in (1, 11) else 5.29,
            AIR if j in (1, 11) else SNOW,
        )


def porter_lamp():
    yield Lamp(
        (1.396, 0.317, 1.79), (-1.385, -0.379, -0.977), (-0.23, 1.0, 0.0), (0.537, 0.149), 45400.0, 3.27, AIR
    )


def lock_lamps():
    for s in (-1, 1):
        yield Lamp(
            (s * 2.316, 2.161, 0.91),
            (-s * 0.172, -1.0, 0.728),
            (1.0, 0.0, 0.0),
            (0.593, 0.155),
            # Keep grazing light on the outside of the compression frame.
            # Its upper cupboards are shielded by the low door head.
            58200.0,
            3.34,
            SNOW,
        )
    yield Lamp((0.0, 2.376, 3.867), (0.0, -2.0, -2.0), (1.0, 0.0, 0.0), (3.488, 0.17), 104000.0, 4.05, WARM)


def inspection_lamps():
    for side in (-1.0, 1.0):
        yield Lamp(
            (side * 0.938, -3.20, 2.481),
            (-side * 0.241, 0.0, -1.0),
            (0.0, 1.0, 0.0),
            (2.716, 0.174),
            9100.0,
            3.53,
            AIR,
        )


def drain_rib(sign, t, high):
    return _canvas(sign * (0.5 if high else 0.75), t / 16.0, high)


def rain_lamps(high):
    for s in (-1.0, 1.0):
        q = drain_rib(s, 11.0, high)
        yield Lamp(
            tuple(q - (0.0, 0.0, 1.914)),
            (-0.09 * s, -0.076, 1.0),
            (1.0, 0.0, 0.0),
            (1.322, 0.169),
            99000.0,
            6.77,
            WARM,
        )
    q = _canvas(0.0, 9.0 / 16.0, high)
    yield Lamp(
        tuple(q - (0.0, 0.0, 2.49)), (0.0, 0.191, 1.0), (1.0, 0.0, 0.0), (3.473, 0.312), 108000.0, 8.94, AIR
    )


def central_pin(side, high):
    u = 0.25 * side
    knee = _canvas(u, 9.0 / 16.0, high) - (0.0, 0.0, 0.081)
    return knee, _canvas(u, 10.0 / 16.0, high) - _canvas(u, 8.0 / 16.0, high)
