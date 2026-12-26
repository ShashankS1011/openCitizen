"""Recreate both surveyed street planes and actual datums around the Solarium."""
from __future__ import annotations

from math import atan2, degrees, dist, sqrt
from types import SimpleNamespace
import unittest

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import return_walls, solarium_walk as walk
from Tools.sites.city_gen_v2.districts.podia import joint, portico
from Tools.sites.city_gen_v2.urban_blocks import spines
from Tools.sites.city_gen_v2.urban_blocks.fabrication import plate, studio
from Tools.sites.city_gen_v2.urban_blocks.plans import Axis, clean
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import contact


def machine(x, y):
    return SimpleNamespace(level=0, axis=Axis(x - 40., y - 760., -90.),
                           key="ub49_extractor", role="machine")


def sample():
    # The long wall looks west. The short eastward opening faces down
    # the diagonal beside a surviving lobby and a three-metre shop return.
    basis = Axis(40., 760., 0.)
    shape = s.Polygon(((-13.5, 817.5), (17.5, 817.5), (17.5, 839.5),
                       (18.5, 840.5), (31.5, 841.5), (32.5, 843.5), (33., 843.5),
                       (33., 847.5), (22.5, 847.5), (-13.5, 855.5)))
    walls = [(Axis(-53.5, 76.5, -90.), 38.),
             (Axis(-8., 82.5, degrees(atan2(2., 1.))), sqrt(5.))]
    return SimpleNamespace(bid=730, basis=basis, exposed={0: walls}, style="civic",
                           footings={0: clean(basis.local_geometry(shape))}, walls=[], entries=[],
                           seed_at=lambda *_: .3, attachments=[machine(-13.667, n)
                                                              for n in (823.2, 834.6, 842.2, 853.6)])


class SolariumTest(unittest.TestCase):
    def test_only_unleased_volume_and_no_detached_machines(self):
        source = sample()
        source.bid = 731
        self.assertEqual(walk.open_room(source), (source, None))
        source.bid = 730
        old = source.footings[0]
        shell, gallery = walk.open_room(source)
        self.assertIsNotNone(gallery)
        self.assertEqual(source.footings[0], old)
        self.assertEqual(len(source.exposed[0]), 2)
        self.assertAlmostEqual(old.area - shell.footings[0].area, 215.418, delta=.003)
        street = return_walls.Street(shell, "capitol_civic")
        mounted = [p for a, n in shell.exposed[0] for p in street.mounted(a, n)]
        self.assertEqual(len(mounted), len(source.attachments))
        source.attachments.append(machine(-13.667, 837.24))
        with self.assertRaisesRegex(ValueError, "service"):
            walk.open_room(source)
        source.attachments.pop()
        source.footings[0] = old.difference(s.box(-45., 77., -42., 80.))
        with self.assertRaisesRegex(ValueError, "lease"):
            walk.open_room(source)

    def test_same_sill_connects_both_real_knot_and_counter_street(self):
        host = portico.Lobby(walk.ADDRESS, walk.BLOCK, "meridian_next_tower_solarium",
                             "capitol_civic", (-35.42, 836.17, 11., 270.))
        line = walk.path()
        self.assertEqual(line[0], host.xyz(*host.portals()[walk.PORTAL]))
        self.assertEqual(line[-1], (34.22098, 841.41998, 11.33252))
        self.assertLess(sum(dist(p, q) for p, q in zip(line, line[1:])), 53.)
        m = studio()
        source = sample()
        shell, gallery = walk.open_room(source)
        # Existing Solarium pavement and body deck end 97 cm apart.
        pavement = s.box(-18., 834., -15.06, 841.)
        deck = s.box(-14.09, 818., 38., 855.)
        for floor, high in ((pavement, -.175), (deck, 0.)):
            plate(m, source.basis.local_geometry(floor), -.264, high, m.slate, solid=True)
        spines.core(m, shell, 0, wall=return_walls.Street(shell, "capitol_civic"))
        walk.dress(m, shell, gallery)
        self.assertEqual(m.lights, [])
        groups = m.mesh.triangles()
        path = np.asarray(line) - [40., 760., 11.332]
        for collision in (True, False):
            scene = Triangles()
            scene.index_faces(np.concatenate([f for (k, b), f in groups.items()
                                              if (b if collision else k >= 0)]))
            self.assertTrue(joint._both(scene, path))
            for p, q in zip(path, path[1:]):
                samples = np.linspace(p, q, 2 + int(dist(p, q) / .08))
                self.assertLess(abs(contact(scene, samples)).max(), .04)


if __name__ == "__main__":
    unittest.main()
