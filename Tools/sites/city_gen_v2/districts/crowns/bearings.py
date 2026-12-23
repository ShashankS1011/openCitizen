"""Surveyed bearing strips outside the access doors and fan guards of retained towers."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely as s

from ...urban_blocks.fabrication import studio
from ...waterfront_mesh import rect


@dataclass(frozen=True)
class Roof:
    key: str
    tag: str
    level: float
    cx: float
    cy: float
    width: float
    depth: float
    top: float

    def shoe(self):
        return s.Polygon([p[:2] for p in rect(0, 0, 0, self.width, self.depth, .62, 4)])

    def bearings(self):
        for side in (-1, 1):
            yield s.transform(
                self.shoe(), lambda xy: xy + [side * self.cx, self.cy]
            )

    def survey(self, faces):
        """The entire shoe, including its setbacks, must land on one level.

        A replacement mesh with a different roof garden or retuned equipment
        cannot silently inherit the old survey. Test all overhangs separately.
        """
        z = faces[:, :, 2]
        up = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])[:, 2] > 1.e-7
        landing = up & (np.abs(z - self.level).max(1) < .002)
        surface = s.union_all(s.polygons(faces[landing, :, :2]), grid_size=.001)
        for foot in self.bearings():
            if not surface.covers(foot.buffer(.115)):
                raise ValueError("Missing crown bearing on " + self.key)
        return faces[z.max(1) > self.level + .004]

    def frame(self):
        m = studio()
        return m, m.moved(y=self.cy, z=self.level)


ROOFS = {
    r.key: r
    for r in (
        # Height of the lower coping, offset and clear breadth of each saddle.
        Roof("mc6_cornice_pilaster_tower_175m", "pier", 168.50, 25.6, 0., 5.35, 29., 38.),
        Roof("mc6_cornice_pilaster_slim_145m", "hall", 138.90, 19.1, 0., 3.12, 24., 30.),
        Roof("mc6_hooded_slate_slab_155m", "cape", 152., 21.22, 0., 3.38, 18., 34.),
        Roof("mc6_bevel_hood_monolith_130m", "ridge", 132.90, 24.39, 4., 1.94, 14.5, 26.),
    )
}

