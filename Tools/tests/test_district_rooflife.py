"""Roof clusters: contact, budgets, and packing that keeps off what is there."""

from pathlib import Path
import tempfile
import unittest

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import rooflife
from Tools.sites.city_gen_v2.districts.rooflife import edge, layout
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.nightlane import verify
from Tools.sites.city_gen_v2.urban_blocks import kit


class RoofLife(unittest.TestCase):
    def test_clusters_stand_on_the_roof_within_their_place(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for role, build in rooflife.BUILDERS.items():
                with self.subTest(role=role):
                    m = kit.studio()
                    build(m)
                    name = rooflife.name(role)
                    row = kit.export(m, name, folder)
                    w, d, h = rooflife.SIZES[role]
                    self.assertFalse(row["lights"])
                    self.assertLessEqual(row["triangles"], 8500)
                    self.assertLessEqual(row["collision_triangles"], 256)
                    self.assertLessEqual(len(row["materials"]), 10)
                    t = verify.faces(folder, name)
                    verify.geometry(t, dict(bounds_min=[-w / 2, -d / 2, -0.07], bounds_max=[w / 2, d / 2, h]), role)
                    roots = groups(t)
                    for root in np.unique(roots):
                        self.assertLess(t[roots == root, :, 2].min(), 0.001)

    def test_coping_follows_the_slab(self):
        slab = s.box(-8, -7, 8, 7)
        with tempfile.TemporaryDirectory() as temp:
            m = kit.studio()
            edge.coping(m, slab, slab.difference(s.box(0, 0, 2, 2)), 1)
            row = kit.export(m, rooflife.PREFIX + "edge_test_a", Path(temp))
            t = verify.faces(Path(temp), row["id"])
            self.assertLessEqual(row["triangles"], 4000)
            self.assertTrue((np.abs(t[:, :, 0]).max() < 8.1) and (np.abs(t[:, :, 1]).max() < 7.1))
            low = t[t[:, :, 2].max(1) < 0.02]
            self.assertFalse(any(s.box(0.1, 0.1, 1.9, 1.9).contains(s.Point(p[:2])) for p in low.mean(1)))

    def test_packing_leaves_gaps_and_a_margin(self):
        slab = s.box(-8, -7, 8, 7)
        clear = slab.difference(s.box(-1, -1, 3, 3))
        roof = layout.Roof("x", 7, (0, 0, 0, 0), 5.0, slab, clear)
        for roles in sum(layout.PALETTES.values(), ()):
            shapes = []
            for role, x, y, turn in layout.pack(roof, roles, 7):
                w, d, _ = rooflife.SIZES[role]
                w, d = (w, d) if turn % 180 == 0 else (d, w)
                shapes.append(s.box(x - w / 2, y - d / 2, x + w / 2, y + d / 2))
            self.assertGreaterEqual(len(shapes), 2)
            for i, a in enumerate(shapes):
                self.assertTrue(clear.buffer(-0.6, join_style="mitre").covers(a))
                for b in shapes[i + 1 :]:
                    self.assertGreater(a.distance(b), 0.8)


if __name__ == "__main__":
    unittest.main()
