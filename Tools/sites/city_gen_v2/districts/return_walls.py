"""Give the solid returns between real street doors a district-specific section.

In local coordinates the street looks into +Y. The lip of the existing wall
collision is at Y=-.2185. The new fields, heads, sill courses and piers fit
behind it. Only guards bolted to surviving machines use their deeper envelopes.
"""

from __future__ import annotations

from typing import NamedTuple

from ..urban_blocks.fabrication import at, CONCRETE
from .return_panels import field
from .return_shutters import HALF, housing


class Section(NamedTuple):
    profile: str
    skin: str
    rail: str
    lamp: str
    span: float
    screen: float
    turn: float


SECTIONS = {
    "capitol_civic": Section("fins", "armour", "bronze", "warm", 4.2, 0.94, 90.0),
    "midtown_residential": Section("lights", "weathered", "bronze", "warm", 3.4, 0.79, 0.0),
    "hillside_oldtown": Section("scallop", "bronze", "weathered", "honey", 3.6, 0.71, 30.0),
    "maritime_harbor": Section("rain", "weathered", "steel", "honey", 4.6, 0.26, 0.0),
    "east_foundry": Section("truss", "oxide", "steel", "honey", 4.9, 0.11, 0.0),
    "grand_starport": Section("scoop", "slate", "armour", "arc", 5.1, 0.36, 55.0),
    "neon_underworld": Section("fold", "graphite", "bronze", "rose", 3.6, 0.56, 72.0),
}


class Street:
    """Fit a continuous return to each as-built run between tenancy openings."""

    def __init__(self, town, district):
        self.spec = SECTIONS[district]
        self.seed = town.seed_at
        self.pitch = self.spec.span * (0.8 + 0.4 * self.seed("returns", town.style))
        self.vents = [
            (item.axis, item.key)
            for item in town.attachments
            if item.role == "machine"
            and not item.level
            and item.key in ("ub49_extractor", "ub49_interchanger")
        ]

    def mounted(self, pose, width):
        # The final fit may remove equipment beside a stair or a public path.
        # Read its actual placement instead of recreating the service grid.
        c, s = pose.rotation
        for axis, key in self.vents:
            if axis.angle != pose.angle:
                continue
            dx, dy = axis.x - pose.x, axis.y - pose.y
            x = dx * c + dy * s
            if abs(x) + HALF <= width * 0.5 and abs(dy * c - dx * s + 0.167) < 0.0001:
                yield x, key

    def __call__(self, m, pose, width, run, _level):
        if width < 0.167:
            return
        p = at(m, pose)
        length = width - 0.026
        p.box(0.0, -0.034, 2.14, length, 0.094, 4.27, p.black)
        foot = CONCRETE if self.spec.profile in ("lights", "fins", "scallop") else p.slate
        p.box(0.0, -0.086, 0.337, length, 0.174, 0.292, foot)
        p.box(0.0, -0.092, 0.101, length, 0.196, 0.202, p.graphite)
        p.box(0.0, -0.085, 4.043, length, 0.202, 0.518, p.graphite)
        if width < 0.86:
            return
        spec = self.spec
        rail = getattr(p, spec.rail)
        p.box(0.0, -0.115, 0.508, length, 0.194, 0.097, p.slate)
        p.box(0.0, -0.094, 0.608, length, 0.129, 0.106, p.graphite)
        p.box(0.0, -0.17, 3.971, length, 0.069, 0.041, rail)
        p.box(0.0, -0.115, 3.808, length, 0.202, 0.138, p.slate)
        sense = self.seed("course", run)
        cursor = -width * 0.5
        for index, (x, key) in enumerate(sorted(self.mounted(pose, width))):
            self.interval(p, cursor, x - HALF, run, index, sense)
            cover = self.seed("wicket", run, index) < spec.screen
            housing(
                p.moved(x),
                key,
                cover,
                rail,
                getattr(p, spec.lamp) if sense < 0.32 else None,
                spec.turn * (1.0 if sense < 0.5 else -1.0),
            )
            cursor = x + HALF
        self.interval(p, cursor, width * 0.5, run, -1, sense)

    def interval(self, p, left, right, run, index, sense):
        span = right - left
        if span < 0.174:
            return
        count = max(1, round(span / self.pitch))
        pitch = span / count
        phase = self.seed("stroke", run, index)
        for j in range(count):
            q = p.moved(left + (j + 0.5) * pitch)
            hand = -1.0 if (j + int(sense * 2)) % 2 else 1.0
            field(
                q,
                pitch,
                self.spec,
                (phase + 0.285 * j) % 1.0,
                hand,
                pitch > 1.6 and (j + index) % 3 == 0,
            )
