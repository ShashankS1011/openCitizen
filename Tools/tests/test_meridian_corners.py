"""Corner geometry in clearance units, on the actual authored paving line."""

from __future__ import annotations

import unittest

import numpy as np

from ..sites.city_gen_v2.meridian_corners import catalog, court, kit
from ..sites.city_gen_v2.streets.survey import rays
from ..sites.city_gen_v2.walkin_survey import read_triangles
from ..unreal import import_meridian_corners as importer
from .test_meridian_frontage import ShopAudit


class MeridianCorners(ShopAudit, unittest.TestCase):
    catalog = catalog
    builder = kit
    loader = importer
    visual_budget = 165000
    physical_budget = 12000

    def test_inlay(self):
        # Human shortcut through each building, independent of the wider
        # square elbow already checked by test_foot_and_hand. Include
        # both threshold strips from one property line to the next.
        for g, p in zip(catalog.lots(), self.parts, strict=True):
            theta = np.linspace(np.pi * 0.5, 0.0, 17 if g.small else 25)
            a = g.a
            r = court.turn(g, theta)
            walk = np.column_stack((a - r * np.sin(theta), -a + r * np.cos(theta), np.full_like(r, 0.04)))
            for solid in (False, True):
                t = read_triangles(self.source(p, solid).read_bytes())
                with self.subTest(shop=g.family, collision=solid):
                    # Both end strips overlap the door test below. A diagonal
                    # footstep centred directly on a lot line would sample the
                    # as-yet-unplaced public pavement outside the parcel.
                    self.assert_walk(t, walk[1:-1], 0.931 if g.small else 1.148, 2.04)
                    np.testing.assert_allclose(walk[[0, -1]], [j["point"] for j in p["exits"]], atol=1.0e-6)
                    for j in p["exits"]:
                        at = np.array(j["point"])
                        self.assert_walk(t, [at, at - 0.442 * np.array(j["facing"])], j["width_m"], 2.12)

    def test_party_returns(self):
        # Each non-street face is an uninterrupted wall at the pedestrian
        # level. Meet a neighbour at a party line without a blind door.
        for g, p in zip(catalog.lots(), self.parts, strict=True):
            for solid in (False, True):
                t = read_triangles(self.source(p, solid).read_bytes())
                with self.subTest(shop=g.family, collision=solid):
                    wall = t[(t[:, :, 2].min(1) < 2.15) & (t[:, :, 2].max(1) > 0.26)]
                    for off in np.linspace(0.71 - g.a, g.a - 0.73, 9):
                        for z in (0.364, 1.556, 2.111):
                            for pos, step in (
                                ((-g.a - 0.076, off, z), (0.411, 0.0, 0.0)),
                                ((off, g.a + 0.076, z), (0.0, -0.411, 0.0)),
                            ):
                                hits = rays(wall, np.array(pos), np.add(pos, step))
                                self.assertTrue(len(hits) > 0)
                                self.assertLess(hits.min(), 0.312)


if __name__ == "__main__":
    unittest.main()
