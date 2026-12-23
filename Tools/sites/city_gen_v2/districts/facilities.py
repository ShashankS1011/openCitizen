"""Show the working ground already on a lot in the full-city drawings.

These surfaces explain some gaps in a new plan. They never alter a building
reservation or add land to the measured coverage of a district.
"""
from __future__ import annotations

import shapely as s

from ..quarters import existing, public_space
from ..quarters._envelope_geometry import checked
from ..quarters.plan import Axis


def visible(plane, decks, parks, streets):
    """Separate overlapping surfaces. Ignore any part outside this block."""
    remaining = plane
    for name, surfaces in (("platforms", decks), ("greens", parks), ("lanes", streets)):
        surface = s.union_all(list(surfaces))
        if surface.is_empty:
            continue
        area = remaining.intersection(surface)
        if area.area > .25:
            yield name, area
            remaining = remaining.difference(area)


class Context:
    def __init__(self, site, catalog):
        self.base = public_space.TerracePlan(site, catalog, {}, {})
        self.site = site
        # An existing market can run through several plots. Only take
        # upward-facing triangles from the same revision as the survey.
        self.markets = {i: checked(catalog[k]) for i, (k, _) in enumerate(site.rows)
                        if k in ("sm01_street", "sm01_galleries", "sm01_corner", "sm01_rise")}

    def decks(self, level, plane):
        yield from self.base.at_grade.platforms(level, plane)
        for i in self.site.assets.query(plane):
            path = self.markets.get(i)
            if not path:
                continue
            key, row = self.site.rows[i]
            x, y, z, yaw = row[2:6]
            scale = row[8] if len(row) > 8 else 1.
            if any(row[6:8]) or scale <= 0:
                continue
            plate = existing.foot(path, self.base.at_grade.catalog[key]["sha256"],
                                  round(level-z, 4), scale)
            if not plate.is_empty:
                yield Axis(x, y, yaw).global_geometry(plate)

    def layers(self, bid, axis):
        idx = self.site.by_id[bid]
        level = self.site.blocks[idx]["z"]
        plane = self.site.poly[idx]
        parks = self.base.at_grade.planted(level, plane)
        # Exclude stairs and other storeys passing above or below this one.
        lanes = (self.base.lanes.shapes[i] for i in self.base.lanes.query(plane)
                 if self.at_grade(self.base.follow[i], level))
        return {key: axis.local_geometry(shape)
                for key, shape in visible(plane, self.decks(level, plane), parks, lanes)}

    @staticmethod
    def at_grade(lane, level):
        return not lane.get("is_stair") and all(
            -.049 <= lane[key][2] - level <= .24 for key in ("p0", "p1"))
