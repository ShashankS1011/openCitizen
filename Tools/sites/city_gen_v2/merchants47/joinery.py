"""Street fittings in metres. The XY face of an elevation looks along +Z."""

from __future__ import annotations

from Tools.world.orbital_decks.parts import SLOTS
from ..nightlane.metal import Fit


class Bench(Fit):
    # Stock artwork only. No dependence on the parent shop emitter overrides.
    white = SLOTS["white"]
    warm = SLOTS["warm"]

    def local(self, q):
        return Bench(q.mesh, q.pt, q.flip, self.lights)

    def along(self, a, b):
        return self.local(super().along(a, b))

    def pitched(self, angle):
        return self.local(super().pitched(angle))


def screw(p, r, slot):
    p.drum(0.0, 0.0, 0.134 * r, r, r, 0.491 * r, slot, 7)
    p.box(0.0, 0.0, 0.382 * r, 1.237 * r, 0.367 * r, 0.126 * r, p.tire)


def hoop(p, r, profile, mat, n):
    rows = list(profile)
    p.lathe([(z, r + offset) for z, offset in (*rows, rows[0])], mat, n, caps=False)


def tie(q, diameter, height, skin):
    q.box(0.0, 0.0, 0.0, diameter, height, diameter, skin, cut=diameter * 0.242, segments=2)
    q.box(0.0, 0.0, 0.5 * diameter, 0.688 * diameter, 0.397 * height, 0.11 * diameter, q.tire)


def rail(p, x, z0, z1, width, slot):
    q = p.moved(x, 0.5 * (z0 + z1), -0.027)
    q.box(0.0, 0.0, 0.0, width, z1 - z0, 0.156, slot, cut=min(0.022, 0.3 * width))
    q.box(0.0, 0.0, 0.074, width * 0.473, z1 - z0 - 0.034, 0.014, q.steel)
    for z in (-1.0, 1.0):
        a = q.moved(y=z * ((z1 - z0) * 0.5 - 0.11))
        a.box(0.0, 0.0, 0.0, width * 1.346, 0.177, 0.167, slot, cut=0.018)
        screw(a.moved(z=0.081), 0.023, q.bronze)
