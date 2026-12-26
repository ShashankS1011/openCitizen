"""The approved corner recesses retain an accessible public mouth and a real floor."""

from __future__ import annotations

from types import SimpleNamespace
import unittest

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.baked_furniture import stand_points
from Tools.sites.city_gen_v2.districts import pavement_refits, winter_gardens as gardens
from Tools.sites.city_gen_v2.next_streetscape import StreetKit
from Tools.sites.city_gen_v2.quarters import survey
from Tools.sites.city_gen_v2.urban_blocks.fabrication import plate, studio
from Tools.sites.city_gen_v2.urban_blocks.plans import Axis, CLEAR, union
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles, body_hits
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import contact
from Tools.tests.source_models import needs_models


def sample():
    """Only the two measured street planes, enlarged inside a simple pressure volume."""
    west, east = gardens.GARDENS[738]
    frame = Axis(*east.mouth, 2.465483322290549)
    walls = [(Axis(*west.mouth, 180.), west.width), (frame, east.width)]
    spine = s.box(-160., 1612., -137., 1633.).difference(s.box(-142.57, 1626.14, -138.57, 1634.))
    return SimpleNamespace(bid=738, basis=Axis(0., 0., 0.), exposed={0: walls},
                           footings={0: union([spine, frame.box(-12., 0., 12., 14.)])})


class WinterGardenTest(unittest.TestCase):
    def test_does_not_change_unrelated_facades_or_cut_leased_material(self):
        town = sample()
        town.bid = 420
        self.assertEqual(gardens.open_rooms(town), (town, ()))
        town.bid = 738
        exposed = list(town.exposed[0])
        initial = town.footings[0]
        draft, rooms = gardens.open_rooms(town)
        self.assertEqual(town.exposed[0], exposed)
        self.assertEqual(town.footings[0], initial)
        self.assertEqual(len(rooms), 2)
        self.assertEqual(len(draft.exposed[0]), len(exposed))
        self.assertAlmostEqual(initial.area - draft.footings[0].area, 219.103, delta=.01)
        town.footings[0] = initial.difference(s.box(-147., 1617., -145., 1619.))
        with self.assertRaisesRegex(ValueError, "lease"):
            gardens.open_rooms(town)
        town.exposed[0].pop(0)
        with self.assertRaisesRegex(ValueError, "entrance"):
            gardens.open_rooms(town)

    @needs_models("modular_master_registry.json")
    def test_both_mouths_and_every_bench_approach_clear_visible_and_solid_mesh(self):
        draft, rooms = gardens.open_rooms(sample())
        m = studio()
        plate(m, s.box(-160., 1612., -100., 1740.), -.3, 0., m.steel, solid=True)
        plate(m, draft.footings[0], -.271, CLEAR, m.slate, solid=True)
        gardens.dress(m, draft, rooms)
        self.assertFalse(m.lights)
        moved = {i: (k, target) for i, k, _, target in pavement_refits.records()}
        trees = {tuple(moved[i][1][:2]) for i in (20849, 20859, 20863)}
        self.assertEqual(trees, {xy for g, *_ in rooms for xy in g.plants})
        for xy in trees:
            self.assertGreater(draft.footings[0].distance(s.Point(xy)), 2.20)
        name, seat = moved[20855]
        stands = list(stand_points(StreetKit(survey.load()).defs[name], seat[:3], seat[3], 1.))
        self.assertEqual(len(stands), 6)
        front = [(-140.57, 1627.47), (-140.57, 1621.44), (-141.27, 1622.31), (-145., 1622.31)]
        rear = front + [(-147.2, 1622.35), (-149.2, 1623.28)]
        walks = [rear + [(-152.14, 1623.58)],
                 [(-119.438, 1722.897), (-119.59, 1724.562), (-119.702, 1727.48)]]
        for x, y, _ in stands:
            path = rear if y > seat[1] else front + [(-148.9, 1622.12), (-149.48, 1620.20),
                                                     (-149.48, 1617.90), (x, 1617.90)]
            walks.append(path + [(x, y)])
        segments = [((*p, .06), (*q, .06)) for path in walks for p, q in zip(path, path[1:])]
        groups = m.mesh.triangles()
        for collision in (True, False):
            faces = [v for (slot, solid), v in groups.items() if (solid if collision else slot >= 0)]
            scene = Triangles()
            scene.index_faces(np.concatenate(faces))
            self.assertFalse(list(body_hits(scene, segments, .34, 1.76, tolerance=0.)))
            for a, b in segments:
                line = np.linspace(a, b, 15) - [0., 0., .06]
                self.assertLess(np.abs(contact(scene, line)).max(), .04)


if __name__ == "__main__":
    unittest.main()
