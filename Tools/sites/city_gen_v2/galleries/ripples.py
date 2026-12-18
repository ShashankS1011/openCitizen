"""Ground cover of the two overlook beds, in metres above their finished slab.

Silt accumulates on the two sides of a shallower winding gravel channel.
The fill keys behind the chamfered coping. All material below that lip
uses the existing Capitol and harbour surfaces, including MI_PBR_DesertDirt.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sin, cos, pi, hypot, ceil, sqrt
from random import Random

from ..harbour import metal
from .shapes import SOIL, CEDAR, SCREE


def cell(m, x, y, z, a, b, depth, slot, rng, n=7, *, yaw=0.0):
    """An irregular tumbled fragment, pressed below the fill instead of floating."""
    p = m.moved(x, y, z, yaw)
    tilt_x, tilt_y = rng.uniform(-0.177, 0.177), rng.uniform(-0.108, 0.108)
    shift = rng.uniform(-0.211, 0.153)

    def ring(d, radius, shift_x, shift_y):
        angle = rng.uniform(-0.16, 0.16)
        return [
            (a * (u * radius + shift_x), b * (v * radius + shift_y), depth * (d + tilt_x * u + tilt_y * v))
            for u, v in ((cos(angle + 2 * pi * i / n), sin(angle + 2 * pi * i / n)) for i in range(n))
        ]

    levels = [ring(-0.43, 0.82, -0.023, 0.09), ring(0.318, 1.0, 0.0, 0.0)]
    if n > 6:
        levels.append(ring(0.747, 0.809, 0.069, 0.034))
    levels.append(ring(1.0, 0.512, shift, -0.057))
    # A shoe can rest on an outcrop. Leave the small chips embedded and
    # avoid thousands of tiny ledges on the collision surface.
    p.loft(levels, slot, solid=depth >= 0.079)


def lamp(q, x, y, z, radius, yaw):
    """A flush tree well with a louvred top. Unlit slats shield its cutout from the aisle."""
    p = q.moved(x, y, z, yaw)
    p.drum(0.0, 0.0, 0.002, radius, radius, 0.179, p.tire, n=24)
    p.drum(0.0, 0.0, 0.065, radius * 0.963, radius * 0.963, 0.164, -1, n=12, solid=True)
    p.ring(0.0, 0.0, 0.096, radius * 0.97, radius * 0.97, 0.045, 0.067, p.bronze, 24)
    p.ring(0.0, 0.0, 0.122, radius * 0.849, radius * 0.849, 0.023, 0.023, p.brass, 24)
    p.drum(0.0, 0.0, 0.099, radius * 0.773, radius * 0.773, 0.025, p.lit, n=20)
    for i in range(-3, 4):
        t = i * 0.224
        w = 2.0 * radius * 0.871 * sqrt(1.0 - t * t)
        p.box(0.0, radius * 0.774 * t, 0.126, w, 0.021, 0.063, p.graphite)


def edge(x, y, hx, hy, r):
    """Clearance to a rounded-rectangle bed, positive inside."""
    dx = abs(x) - hx + r
    dy = abs(y) - hy + r
    return r - min(max(dx, dy), 0.0) - hypot(max(dx, 0.0), max(dy, 0.0))


@dataclass(frozen=True)
class Bed:
    # Both seats are mirrored by the host court. The east and west keep
    # the same mineral profile. Root zones and underplanting differ per side.
    x: float
    y: float
    width: float
    lamps: tuple
    seed: int

    @property
    def a(self):
        return (self.width - 0.443 - 0.452) * 0.5

    @property
    def b(self):
        return 2.3125

    @property
    def r(self):
        return 1.707

    @property
    def copse(self):
        return self.width > 10.0

    def wash(self, x):
        phase = 0.7 if self.copse else 0.03
        return (
            0.929
            + 0.392 * sin(1.603 * x - 0.28 + phase)
            + 0.269 * sin(0.73 * x + phase)
            + 0.147 * cos(2.74 * x + 0.548)
        )

    def surface(self, x, y):
        d = abs(y - self.wash(x))
        v = 0.032 + 0.008 * sin(4.323 * x + 1.578 * y) + 0.009 * cos(3.417 * y - 1.427 * x)
        return v + 0.036 * min(1.0, d) ** 0.5

    def inside(self, x, y, margin):
        return edge(x, y, self.a, self.b, self.r) > margin

    def root(self, x, y):
        if self.copse:
            return hypot(abs(x) - 5.912, y) <= 1.238
        return hypot(x, y - 0.206) <= 1.16

    def protected(self, x, y, margin):
        return any(hypot(a - x, b - y) < margin + 0.254 for a, b in self.lamps)

    def _fill(self, q):
        # Keep the grid polar near the two rounded ends to cover the cast
        # corner exactly. A few centimetres of excess sit behind the lip.
        m = ceil((self.a - self.r) * 4.3)

        def sample(a, b):
            return [a * (t / float(b)) for t in range(-b, b + 1)]

        xcoords = sample(self.a - self.r, m)
        for i in range(1, 11):
            x = self.a - self.r + (self.r + 0.045) * sin(pi * i * 0.05)
            xcoords = [-x, *xcoords, x]
        top = []
        for v in sample(1.0, 10):
            row = []
            for x in xcoords:
                side = max(0.0, abs(x) - self.a + self.r)
                y = v * (self.b - self.r + sqrt(max(0.0, (self.r + 0.045) ** 2 - side**2)))
                row.append((x, y, self.surface(x, y)))
            top.append(row)
        metal.skin(q, top, 0.107, SOIL)
        # Meet the existing coping slightly below its upper bead. Sample
        # the same relief at twice the geometric pitch for foot contacts.
        collar = [row[:10] + row[10:-10:2] + row[-10:] for row in top[::2]]
        metal.skin(q, collar, 0.105, -1, True)

    def _stones(self, m):
        rng = Random(self.seed)
        u = rng.uniform
        taken = []

        def pebble(x, y, r, w, depth, key, n):
            if not self.inside(x, y, r + 0.047) or self.protected(x, y, r):
                return False
            if self.root(x, y) and r > 0.045:
                return False
            for px, py, space in taken:
                if abs(x - px) < r + space and hypot(x - px, y - py) < 0.86 * (r + space):
                    return False
            taken.append((x, y, r))
            cell(m, x, y, self.surface(x, y) - 0.005, r, w * r, depth, key, rng, n, yaw=u(-42.0, 39.0))
            return True

        # A small number of much larger outcrops and pockets of chips;
        # leave open ground for the existing roots and for fallen leaves.
        n = 7 if self.copse else 3
        step = 1.78 * self.a / n
        for k in range(n):
            x = step * (k + 0.5 - 0.5 * n) + u(-0.15, 0.15)
            y = self.wash(x) + u(-0.261, 0.221)
            if self.root(x, y):
                x += 1.46
            r = u(0.174, 0.326)
            pebble(x, y, r, u(0.618, 0.886), r * u(0.588, 1.08), metal.GRIT, 9)
            for j in range(6):
                r = u(0.068, 0.175)
                pebble(
                    x + u(-0.44, 0.49),
                    y + u(-0.363, 0.327),
                    r,
                    u(0.47, 0.9),
                    r * u(0.456, 0.87),
                    metal.GRIT if j % 4 else SCREE,
                    7,
                )
        for _ in range(round(94.0 * self.a)):
            x = u(-self.a, self.a)
            y = self.wash(x) + u(-0.487, 0.486)
            k = u(0.0, 1.0)
            r = 0.033 + 0.113 * (1.0 - k * k)
            mat = metal.GRIT if _ % 6 else SCREE
            pebble(x, y, r, u(0.58, 0.92), r * u(0.472, 0.94), mat, 6)
        for _ in range(round(58.0 * self.a)):
            x = u(-self.a, self.a)
            y = u(-self.b, self.b)
            if not self.inside(x, y, 0.127) or self.protected(x, y, 0.08):
                continue
            r = u(0.024, 0.055)
            # Bark and charcoal settle very close to the earth.
            cell(
                m,
                x,
                y,
                self.surface(x, y) - 0.007,
                r,
                r * u(0.29, 0.73),
                r * u(0.47, 0.92),
                CEDAR if _ % 5 else metal.PILE,
                rng,
                5,
                yaw=u(-85.0, 95.0),
            )

        if not self.copse:
            # Two shoulders collect the heavier chips in the short bowl.
            for xx, yy in ((-2.063, 1.383), (1.896, 0.858), (-1.638, -1.527)):
                for j in range(82):
                    x = xx + u(-0.667, 0.742)
                    y = yy + u(-0.438, 0.478)
                    r = u(0.039, 0.091) if j > 5 else u(0.103, 0.208)
                    pebble(x, y, r, u(0.524, 0.893), r * u(0.572, 0.969), metal.GRIT if j % 4 else SCREE, 6)

    def build(self, m):
        self._fill(m)
        self._stones(m)
        for x, y in self.lamps:
            lamp(m, x, y, self.surface(x, y) - 0.066, 0.211, 28.7 if x > 0 else -18.2)

    def plants(self, side):
        rng = Random(self.seed + int(281 * side))
        u = rng.uniform
        # The sunward edge is flowered. Leave the crown of the dry stream open.
        taken = []
        total = 66 if self.copse else 37
        if not self.copse:
            for j, (x, y) in enumerate(
                (
                    (-2.23, 1.261),
                    (-1.604, 1.468),
                    (-1.928, 1.825),
                    (-2.491, 0.938),
                    (-2.46, 0.401),
                    (2.086, 1.437),
                    (2.337, 1.084),
                    (1.651, -1.398),
                )
            ):
                if self.inside(x, y, 0.262) and not self.protected(x, y, 0.207):
                    taken.append((x, y))
                    yield (
                        ("mat", "maiden", "clover", "clover")[j % 4],
                        x,
                        y,
                        self.surface(x, y) - 0.023,
                        u(-172.0, 172.0),
                        u(0.703, 1.083),
                    )
        for j in range(16 * total):
            x = u(-self.a, self.a)
            y = u(-self.b, self.b)
            if not self.inside(x, y, 0.326) or self.protected(x, y, 0.348):
                continue
            d = abs(y - self.wash(x))
            if d < 0.291:
                continue
            if self.copse:
                if min(hypot(x - side * k, y - 0.026) for k in (-5.959, 5.847)) < 0.841:
                    continue
            elif hypot(x + side * 0.254, y - 0.206) < 0.805:
                continue
            if any(hypot(a - x, b - y) < 0.43 for a, b in taken):
                continue
            t = 0.5 + 0.5 * cos(x * 1.774 - y)
            wet = d < 0.89 and y > 0.0
            p = (
                ("maiden", "mat", "clover", "maiden")[j % 4]
                if wet
                else (("mallow", "mat", "mallow") if t > 0.62 else ("mat", "clover", "maiden"))[j % 3]
            )
            k = u(0.726, 1.251) if p != "maiden" else u(0.782, 1.124)
            if self.copse and y < -0.66:
                k *= 0.81
            a = u(-178.0, 178.0)
            taken.append((x, y))
            yield p, x, y, self.surface(x, y) - 0.016, a, k
            if len(taken) >= total:
                return


SHORT = Bed(52.98, 27.194, 6.994, ((-1.942, 0.861), (1.246, -1.657)), 7912)
LONG = Bed(37.815, 39.489, 23.14, ((-5.231, 1.367), (0.941, -1.796), (5.176, 1.346)), 66041)


def positions():
    for kind, bed in (("rill", SHORT), ("run", LONG)):
        for side in (-1.0, 1.0):
            cx = 32.32 + side * bed.x
            cy = 343.28 + bed.y
            top = 3.5 + 6.098 + 0.611 + 0.273
            yield kind, (cx, cy, top, 0.0), 1.0
            for species, x, y, h, yaw, k in bed.plants(side):
                yield species, (cx + x, cy + y, top + h, yaw), k
