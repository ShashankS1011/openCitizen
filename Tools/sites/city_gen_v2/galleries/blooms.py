"""Salt-tolerant ground cover, wall creepers and woodland ferns for the quay.

Each lamina occupies one chart of the existing two-sided Meridian leaf
material. Creases, twists and shaded undersides belong to the plant, not
a silhouette baked into a card. The flowers are modelled on narrow stems.
"""

from math import cos, sin, pi, tau
from random import Random
import numpy as np

from ..canopy import unit, Z
from ..civic.horticulture import Plant
from .shapes import new, CEDAR

SPECIES = ("strand", "maiden", "mallow", "mat", "clover", "quince", "broom")


def xy(a):
    return np.array((cos(a), sin(a), 0.0))


class Garden(Plant):
    """The same GLB and smooth leaf framing as the Capitol flowers."""

    def __init__(self, kind):
        self.rng = Random(6103 + 7037 * SPECIES.index(kind))
        self.support = new()
        self.leaves = []
        self.faces = []
        self.tile = []
        self.blades = []
        getattr(self, kind)()
        self.index = np.array(self.faces, dtype="<u4")
        self.pos = np.array(self.leaves, dtype="<f4")
        self.uv = np.array(self.tile, dtype="<f4")
        # At a tight bend the inner margin of a broad leaf can fold back
        # past its own normal. Narrow that whole blade about its midrib.
        # This preserves the root, tip, arc and vein spacing of the atlas.
        blades = np.array(self.blades)
        sections = self.pos.reshape(-1, 3, 3)
        for _ in range(9):
            tris = self.pos[self.index]
            n = np.zeros_like(self.pos)
            g = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
            areas = np.linalg.norm(g, axis=1)
            if np.min(areas) < 1.0e-6:
                raise ValueError("Pinched lamina")
            for j in range(3):
                np.add.at(n, self.index[:, j], g)
            self.normals = n / np.linalg.norm(n, axis=1, keepdims=True)
            if not np.isfinite(self.normals).all():
                raise ValueError("Open leaf section")
            alignment = (self.normals[self.index] * g[:, None, :]).sum(2)
            folds = (alignment < 0.18 * areas[:, None]).any(1)
            if not folds.any():
                break
            mask = np.isin(blades, blades[self.index[folds, 0] // 3])
            vein = sections[mask, 1:2]
            sections[mask] = vein + (sections[mask] - vein) * 0.825
        else:
            raise ValueError("Folded leaf section")

    def blade(
        self,
        seat,
        a,
        reach,
        lift,
        bow,
        width,
        *,
        turn=0.67,
        wave=0.36,
        crease=0.2,
        steps=5,
        late=0.0,
        shade=False,
    ):
        """The petiole and twist share a vein from the stem to the tip."""
        u = self.rng.uniform
        direction = xy(a)
        side = xy(a + pi / 2.0)
        start = len(self.leaves)
        self.blades.extend([start] * (steps + 1))
        age = self.rng.randint(0, 3) if shade else self.rng.randint(1, 7)
        tx = age + (8 if width > 0.029 else 0)
        ty = self.rng.randint(0, 3)
        tilt, twist = u(-wave, wave), u(-turn, turn)
        carry = u(-0.24, 0.24) * reach
        for j in range(steps + 1):
            t = j / steps
            arch = t * 4.0 * (1.0 - t)
            # Mouth of a leaf is not a degenerate point. This also preserves
            # the vein under minification and during half-precision import.
            radius = width * (0.076 + 0.924 * sin(pi * t) ** (0.54 + late))
            if j == 0:
                radius = max(0.0018, radius)
            origin = seat + direction * (reach * t) + Z * (lift * t + bow * arch) + side * (carry * t * t)
            tangent = unit(
                direction * reach + Z * (lift + 4.0 * bow * (1.0 - 2.0 * t)) + side * (2.0 * carry * t)
            )
            binormal = unit(np.cross(tangent, side))
            flank = np.cross(binormal, tangent)
            q = tilt + twist * t
            chord = flank * cos(q) + binormal * sin(q)
            ridge = binormal * cos(q) - flank * sin(q)
            for k in (-1.0, 0.0, 1.0):
                self.leaves.append(origin + radius * (k * chord - abs(k) * crease * ridge))
                self.tile.append((tx + 0.114 + 0.764 * t, ty + 0.5 + 0.421 * k))
            if j > 0:
                a0 = start + (j - 1) * 3
                for k in (a0, a0 + 1):
                    self.faces.extend(((k, k + 3, k + 4), (k, k + 4, k + 1)))

    def stem(self, a, b, width):
        self.support.beam(a, b, width, CEDAR)

    def strand(self):
        """A trailing plant roots behind the lip and falls over it towards +X."""
        u = self.rng.uniform
        for j in range(7):
            y = (j - 3) * 0.092
            length = u(0.391, 0.9)
            path = [
                np.array(p)
                for p in (
                    (-0.156, y * 0.33, -0.019),
                    (0.018, y, 0.136),
                    (0.153, y, 0.131),
                    (0.282, y, 0.076),
                    (0.315, y * 1.1, -length * 0.214),
                    (0.307, y * 1.324, -length * 0.573),
                    (0.357, y * 1.35, -length),
                )
            ]
            for k, (a, b) in enumerate(zip(path, path[1:])):
                self.stem(a, b, 0.014 - 0.00125 * k)
                for i in range(2 if k < 3 else 4):
                    s = (-1) ** (i + j)
                    seat = a + (b - a) * ((i + 0.54) / (2 if k < 3 else 4))
                    self.blade(
                        seat,
                        s * u(0.69, 1.404),
                        u(0.074, 0.168),
                        u(0.05, 0.129) if k < 3 else u(-0.137, -0.03),
                        u(0.027, 0.071),
                        u(0.034, 0.065),
                        turn=0.914,
                        steps=4,
                        shade=(j + k) % 3 == 0,
                    )
        for k in range(23):
            self.blade(
                np.array((-0.09, u(-0.225, 0.225), -0.014)),
                u(-pi, pi),
                u(0.12, 0.247),
                u(0.063, 0.206),
                u(0.091, 0.156),
                u(0.027, 0.052),
                wave=0.46,
                steps=4,
            )

    def maiden(self):
        """A radiating fern. Attach leaflets directly to the arching rachis."""
        u = self.rng.uniform
        for k in range(11):
            a = k * 2.39996 + u(-0.2, 0.2)
            step = xy(a)
            low = 1.0 - k * 0.071
            r = u(0.433, 0.652) * low
            lift = u(0.063, 0.27) + 0.036 * k
            curve = u(0.06, 0.197)
            path = [
                r * step * t * t + Z * (lift * t + curve * 4.0 * t * (1.0 - t) - 0.018)
                for t in np.linspace(0.0, 1.0, 8)
            ]
            for j, (lo, hi) in enumerate(zip(path, path[1:])):
                self.stem(lo, hi, 0.0115 - 0.0008 * j)
                if j == 0:
                    continue
                for s in (-1.0, 1.0):
                    t = (j + 0.5) / 7.0
                    size = (0.137 + 0.067 * sin(t * pi)) * (1.11 - 0.51 * t)
                    self.blade(
                        lo + (hi - lo) * (0.49 + 0.27 * s),
                        a + s * (1.392 - 0.44 * t),
                        size * u(0.68, 1.0),
                        u(-0.022, 0.064),
                        u(0.013, 0.041),
                        size * 0.147,
                        steps=3,
                        shade=j < 3,
                    )
            self.blade(path[-1], a, 0.1, 0.06 - 0.006 * k, 0.03, 0.018, steps=3)

    def bloom(self, seat, radius, lean, wine=False, *, petals=None):
        """Five folded cups around an ochre seed, each with a thickened rim."""
        q = self.support
        for j in range(5):
            a = lean + j * tau / 5
            u = xy(a)
            v = xy(a + pi * 0.5)
            radius1 = radius * self.rng.uniform(0.864, 1.067)

            def cross_section(t, w, h):
                c = seat + radius1 * (u * t + Z * h) + Z * radius1 * 0.26 * t * sin(a)
                return [
                    c + radius1 * (v * (-w) + Z * 0.072),
                    c - radius1 * Z * 0.046,
                    c + radius1 * (v * w + Z * 0.072),
                    c + radius1 * (v * w + Z * 0.117),
                    c + radius1 * Z * 0.013,
                    c + radius1 * (v * (-w) + Z * 0.117),
                ]

            q.loft(
                [
                    cross_section(0.013, 0.082, 0.0),
                    cross_section(0.583, 0.397, 0.459),
                    cross_section(0.947, 0.224, 0.961),
                ],
                petals if petals is not None else (q.wine if wine else q.linen),
            )
        q.drum(*seat, 0.258 * radius, 0.258 * radius, radius, q.hide, n=7)

    def mallow(self):
        """Flowers appear in clumps above a loose low rosette."""
        u = self.rng.uniform
        for j in range(43):
            a = (2.39996 * j) % tau
            r = xy(a)
            self.blade(
                r * u(0.03, 0.11) - Z * 0.02,
                a,
                u(0.154, 0.335),
                u(0.055, 0.266),
                u(0.043, 0.147),
                u(0.033, 0.081),
                wave=0.67,
                steps=5,
                shade=j % 3 == 0,
            )
        for j in range(9):
            a = j * 2.39996
            r = xy(a) * u(0.156, 0.277)
            seat = r * 0.217 - Z * 0.01
            knee = r * 0.497 + Z * u(0.113, 0.268)
            tip = r + Z * u(0.342, 0.583)
            self.stem(seat, knee, 0.017)
            self.stem(knee, tip, 0.011)
            self.blade(knee, a - 0.833, 0.133, 0.074, 0.038, 0.042, steps=4)
            self.blade((knee + tip) * 0.5, a + 0.931, 0.099, 0.053, 0.043, 0.027, steps=4)
            self.bloom(tip, u(0.052, 0.072), a, wine=(j % 4 != 0))

    def mat(self):
        """A shallow patch of bent, curling reed among the stone chippings."""
        u = self.rng.uniform
        for j in range(6):
            center = xy(j * 2.39996) * u(0.06, 0.202) - Z * 0.018
            for i in range(26):
                t = i / 26.0
                a = u(-pi, pi)
                self.blade(
                    center + xy(a) * 0.04,
                    a,
                    0.033 + (0.183 * t) * u(0.87, 1.241),
                    u(0.217, 0.354) - t * 0.225,
                    u(0.014, 0.084),
                    u(0.009, 0.023),
                    wave=0.86,
                    turn=1.27,
                    steps=5,
                    late=0.38,
                    shade=t > 0.664,
                )

    def clover(self):
        """Patches of smaller volunteer leaves work in both soil and gravel."""
        u = self.rng.uniform
        for j in range(13):
            d = xy(j * 2.39996) * u(0.04, 0.252)
            for k in range(7):
                a = j * 1.014 + tau * k / 7.0
                root = d - Z * 0.011 + xy(a) * u(0.017, 0.031)
                self.blade(
                    root,
                    a,
                    u(0.074, 0.136),
                    u(0.043, 0.14),
                    u(0.027, 0.062),
                    u(0.029, 0.051),
                    wave=0.516,
                    steps=4,
                    late=-0.171,
                    shade=j % 2 == 0,
                )

    def quince(self):
        """A small multi-stemmed tree. Fruits hang from the shaded side of a spur.

        Each of the main rods divides above a low stool. The tips are bent
        under the load, and the last leaves hang below the lateral bough.
        """
        q = self.support
        u = self.rng.uniform

        def limb(base, end, w, n=5):
            q.beam(base, end, w, CEDAR, n=n)

        def fruit(start, turn):
            tip = start + xy(turn) * u(0.016, 0.041) - Z * u(0.043, 0.116)
            limb(start, tip, 0.008)
            size = u(0.027, 0.044)
            p = q.moved(*tip, yaw=turn * 180.0 / pi)
            sections = []
            # Sweep upwards; the tip of the pedicel meets the upper lobe.
            for h, s in ((-1.8, 0.38), (-1.19, 0.941), (-0.63, 1.0), (-0.14, 0.671), (0.032, 0.281)):
                sections.append(
                    [
                        (size * s * cos(k * tau / 7.0), size * (s * sin(k * tau / 7.0) + 0.09 * h), size * h)
                        for k in range(7)
                    ]
                )
            p.loft(sections, q.wine)
            p.drum(0.0, -0.15 * size, -1.79 * size, 0.22 * size, 0.22 * size, size * 0.27, CEDAR, n=5)

        for i in range(6):
            angle = i * 2.39996 + u(-0.263, 0.237)
            r = xy(angle)
            flank = xy(angle + pi * 0.5)
            lean = 0.028 + 0.057 * i
            reach = u(1.064, 1.27) - 0.064 * i
            foot = r * u(0.028, 0.096) - Z * 0.09
            base = r * (lean * 0.43) + Z * u(0.18, 0.281)
            fork = r * lean + Z * reach + flank * u(-0.17, 0.136)
            bend = (base + fork) * 0.5 + flank * u(-0.062, 0.054) - r * u(-0.028, 0.058)
            limb(foot, base, 0.089, 7)
            limb(base, bend, 0.062, 6)
            limb(bend, fork, 0.049, 6)
            for j in range(3):
                azimuth = angle + (j - 1) * u(0.893, 1.37) + u(-0.16, 0.173)
                forward = xy(azimuth)
                at = fork if j != 0 else (bend + fork) * 0.5
                ridge = at + forward * u(0.147, 0.393) + Z * u(0.248, 0.442)
                tip = ridge + forward * 0.176 + Z * u(0.037, 0.312)
                limb(at, ridge, 0.029)
                limb(ridge, tip, 0.023)
                for k in range(4):
                    az = azimuth + (k * 2.39996) % tau - 1.082
                    root = (
                        at * 0.34 + ridge * 0.66 if k == 0 else ridge * 0.51 + tip * 0.49 if k == 1 else tip
                    )
                    drape = self.rng.random() * 0.226
                    sprig = root + xy(az) * u(0.129, 0.268) + Z * (0.129 - drape)
                    limb(root, sprig, 0.009)
                    if (i * 7 + 3 * j + k) % 7 == 1 or (i * 3 + 7 * j + 11 * k) % 17 == 7:
                        fruit(root * 0.3 + sprig * 0.7, az + 0.51)
                        if k % 3 == 2:
                            fruit(sprig, az - 1.13)
                    for leaf in range(10):
                        t = (leaf + 0.611) / 10.0
                        side = (-1.0) ** leaf
                        seat = root + t * (sprig - root)
                        self.blade(
                            seat,
                            az + side * u(0.781, 1.37) * (1.08 - 0.69 * t),
                            u(0.102, 0.223),
                            u(-0.081, 0.079) + t * (0.069 - drape),
                            u(0.032, 0.093),
                            u(0.028, 0.054),
                            steps=3,
                            shade=(i >= 4 or k == 0),
                            wave=0.69,
                        )

    def broom(self):
        """Small, paler flowering shrub with long narrow leaves and open sprays."""
        q = self.support
        u = self.rng.uniform
        for i in range(14):
            t = i * 2.39996
            a = xy(t)
            root = a * u(0.08, 0.11) - Z * 0.066
            h = u(0.89, 1.38) - 0.023 * i
            lean = u(0.091, 0.217) + 0.028 * i
            knee = root * 0.83 + a * lean * 0.278 + Z * (0.456 * h)
            stem = a * lean * 0.737 + Z * h * 0.821
            end = a * lean + Z * h
            q.beam(root, knee, 0.036, CEDAR, n=5)
            for k in range(3):
                turn = t + (k - 1) * 1.178 + u(-0.17, 0.17)
                start = knee if k else (knee * 0.217 + root * 0.783)
                tip = stem + (xy(turn) * (0.107 + 0.053 * k))
                cap = tip + (end - stem) + xy(turn) * u(0.064, 0.287) - Z * u(0.014, 0.114)
                q.beam(start, tip, 0.018, CEDAR)
                q.beam(tip, cap, 0.011, CEDAR)
                for j in range(8):
                    u0 = (j + 0.49) / 8
                    p = start * (1.0 - u0) + tip * u0
                    for sign in (-1.0, 1.0):
                        self.blade(
                            p,
                            turn + sign * (1.1 - 0.26 * u0),
                            u(0.094, 0.214),
                            u(0.072, 0.19),
                            u(0.036, 0.081),
                            u(0.009, 0.025),
                            steps=3,
                            shade=k == 0,
                        )
                for j in range(3):
                    p = tip + (cap - tip) * (0.737 - 0.214 * j)
                    self.blade(p, t + j * 2.403, u(0.075, 0.131), u(0.066, 0.158), 0.071, 0.021, steps=4)
                if (i + k) % 3 != 1:
                    self.bloom(cap, u(0.055, 0.077), t, petals=q.linen)
