"""Swept condensers. All members use the same raked throat coordinates.

The broad ends capture wind. Canted, folded blades shed their condensate
into the side channels and out of the heel. Blade openings are clear right
through to the back. Collision follows each guard and cartridge as a whole.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sin, pi
from . import hydraulics


@dataclass(frozen=True)
class Throat:
    height: float
    spread: float
    rake: float
    cant: float
    blades: int

    def at(self, t, u, d):
        # Start rolling the shoulder early. Too fast a return can fold a
        # raked corner back over itself on the shorter, canted cartridges.
        w = self.spread * (
            0.505 + 0.41 * sin(t * 1.92) + 0.127 * t**3 - 0.163 * max(0.0, (t - 0.774) / 0.226) ** 2
        )
        rise = self.height * t
        turn = self.rake * (t * t - 0.194 * sin(pi * t))
        return (
            turn + w * u,
            -0.394
            + 0.717 * t * t
            - 0.15 * sin(4.0 * t)
            + 0.103 * (1.0 - u * u)
            + (0.957 + 0.11 * sin(pi * t)) * d,
            rise + self.cant * t * t * u,
        )

    def column(self, m, profile, steps, paint, *, physical=False, mirror=False):
        rings = [[self.at(t, u, d) for u, d in profile] for t in steps]
        if mirror:
            rings = [r[::-1] for r in rings]
        m.loft(rings, -1 if physical else paint, physical)

    def rail(self, m, hand, hull, accent, line):
        wall = (
            (0.748, 0.032),
            (0.795, -0.041),
            (0.914, -0.047),
            (0.983, 0.004),
            (1.0, 0.324),
            (0.933, 0.539),
            (0.866, 0.567),
            (0.769, 0.52),
            (0.746, 0.446),
        )
        steps = (
            -0.008,
            0.046,
            0.113,
            0.227,
            0.36,
            0.54,
            0.71,
            0.817,
            0.864,
            0.899,
            0.932,
            0.964,
            0.988,
            1.0,
        )

        def side(profile, paint, ts=steps):
            self.column(m, [(hand * u, d) for u, d in profile], ts, paint, mirror=hand < 0)

        side(wall, hull)
        side(
            ((0.898, -0.063), (0.936, -0.069), (0.971, -0.027), (0.926, -0.014), (0.895, -0.015)),
            accent,
            (0.019, *steps[1:-1], 0.995),
        )
        # The return pipe sits along the leeward side behind the baffles.
        pipe = [self.at(t, 0.797 * hand, 0.561) for t in steps]
        m.cable(pipe, 0.126, m.bronze, 8)
        for j in (1, 4, 7, 11):
            p = m.along(pipe[j], pipe[j + 1])
            p.drum(0.0, 0.0, 0.021, 0.092, 0.092, 0.088, m.graphite, 8)
        # Upper status lamp and shorter, inset pilot at the throat.
        for ts in (steps[-6:-1], steps[1:4]):
            self.column(
                m,
                [
                    (hand * u, d)
                    for u, d in ((0.812, -0.054), (0.848, -0.056), (0.851, -0.037), (0.815, -0.037))
                ],
                ts,
                line,
                mirror=hand < 0,
            )

    def vanes(self, m, coat):
        pitch = 0.794 / self.blades
        for k in range(self.blades):
            t = 0.152 + pitch * (k + 0.5)
            # Rolled entry, thin tray and lifted rear lip. Five sections
            # retain the visible camber and changing angle above the throat.
            shape = (
                (0.052, -0.22),
                (0.104, -0.313),
                (0.489, 0.144),
                (0.496, 0.307),
                (0.443, 0.332),
                (0.081, -0.023),
                (0.054, -0.061),
            )
            rings = []
            for u in (-0.812, -0.412, 0.0, 0.412, 0.812):
                bow = (1.0 - u * u) * 0.29
                rings.append([self.at(t + pitch * (offset + bow), u, d) for d, offset in shape])
            m.loft(rings, m.steel if k % 5 == 1 else coat)
        # Vertical web recessed behind the vanes. Its forward edge meets
        # their turned-up trailing edges along the entire height.
        self.column(
            m,
            [
                (-0.071, 0.416),
                (0.071, 0.416),
                (0.089, 0.567),
                (0.061, 0.608),
                (-0.061, 0.608),
                (-0.089, 0.567),
            ],
            (0.078, 0.212, 0.42, 0.64, 0.823, 0.991),
            m.graphite,
        )

    def shell(self, m, paint):
        self.column(
            m,
            [
                (-0.823, 0.0),
                (0.823, 0.0),
                (0.854, 0.469),
                (0.733, 0.589),
                (-0.733, 0.589),
                (-0.854, 0.469),
            ],
            (-0.023, 0.059, 0.144),
            m.graphite,
        )
        self.column(
            m,
            [
                (-0.941, -0.02),
                (0.941, -0.02),
                (0.93, 0.413),
                (0.811, 0.562),
                (-0.811, 0.562),
                (-0.93, 0.413),
            ],
            (0.934, 0.963, 0.989, 1.001),
            paint,
        )
        # Flush, swept strike across the forehead rather than a separate cap.
        m.loft(
            [
                [
                    self.at(t, u, d)
                    for d, t in ((-0.045, 0.961), (0.048, 0.958), (0.048, 0.978), (-0.045, 0.981))
                ]
                for u in (-0.823, -0.39, 0.0, 0.39, 0.823)
            ],
            m.graphite,
        )
        # Two long bearing pads socket the frame into its pump platform.
        x, y, _ = self.at(0.0, 0.0, 0.21)
        m.taper(
            x,
            y,
            0.0,
            self.spread * 1.11 + 0.188,
            0.912,
            0.206,
            ((-0.076, 0.015), (0.061, 0.0), (0.108, 0.047), (0.169, 0.058)),
            m.slate,
            n=2,
        )
        m.rim(x, y, 0.067, self.spread * 1.11 + 0.204, 0.939, 0.069, 0.221, 0.055, m.bronze, 2)
        # Players see through the slatted stack but cannot pass between
        # its fine fins. The proxy follows the changing inclination.
        self.column(
            m,
            [
                (-0.938, -0.036),
                (0.938, -0.036),
                (1.0, 0.217),
                (0.905, 0.563),
                (-0.905, 0.563),
                (-1.0, 0.217),
            ],
            (-0.012, 0.103, 0.274, 0.514, 0.733, 0.859, 0.927, 0.969, 1.0),
            -1,
            physical=True,
        )
        m.solid(x, y, 0.043, self.spread * 1.11 + 0.168, 0.898, 0.23, cut=0.153)

    def cast(self, m, service):
        paint = m.hull if service else m.sand
        rail = m.cobalt if service else m.bronze
        line = m.cyan if service else m.warm
        self.shell(m, paint)
        hydraulics.socket(m, self.height, self.spread, line)
        self.vanes(m, m.bronze if service else m.slate)
        for hand in (-1, 1):
            self.rail(m, hand, paint, rail, line)
