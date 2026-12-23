"""Checks for the two handed slopes under Meridian's measured street edges."""
from collections import Counter
from pathlib import Path
import tempfile
import unittest

import numpy as np

from Tools.qa.mesh_uv_report import measure
from Tools.sites.city_gen_v2.districts.street_edges import revetment
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.quarters.wards import NEIGHBOURS
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.fabrication import studio
from Tools.sites.city_gen_v2.walkin_survey import read_triangles


def _tile(zone, width, a, b, ordinal):
    m = studio()
    revetment.bay(m, width, a, b, zone, 77, ordinal)
    return m


def _surfaces(m, solid=False):
    return np.concatenate([t for (_, collides), t in m.mesh.triangles().items()
                           if collides or not solid])


class Revetment(unittest.TestCase):
    def test_backing_follows_the_true_grade_and_relief_fits_under_the_lip(self):
        for zone in (*NEIGHBOURS, "promenade"):
            for width in (2.7, 4.3, 6.6):
                step = .1*width
                for i, (a, b) in enumerate(((.4, .4+step), (.4+step, .4), (.85, .85),
                                            (4.-step, 4.), (4., 4.-step), (4., 4.))):
                    with self.subTest(zone=zone, w=width, left=a, right=b):
                        m = _tile(zone, width, a, b, i)
                        self.assertEqual(m.lights, [])
                        visual, back = _surfaces(m), _surfaces(m, True)
                        self.assertTrue(100 <= len(visual) <= 450)
                        self.assertEqual(len(visual), sum(map(len, m.mesh.faces.values())))
                        self.assertEqual(len(back), 12)
                        x, y, z = visual.reshape(-1, 3).T
                        self.assertLess(np.abs(x).max(), width*.5)
                        self.assertLessEqual(y.max(), .00301)
                        self.assertGreaterEqual(y.min(), -.175)
                        self.assertLessEqual(z.max(), -.045)
                        ground = -(a+b)*.5 + x*(a-b)/width
                        self.assertGreaterEqual((z-ground).min(), -.14)
                        # There must be real substrate at both ends of the
                        # slope, even when the cladding ends in a light slot.
                        for s in (-1., 1.):
                            bx, by, bz = back.reshape(-1, 3).T
                            side = bx*s > width*.5-.01
                            self.assertTrue(side.any())
                            self.assertAlmostEqual(by[side].min(), -.075, places=6)
                            self.assertGreater(by[side].max(), 0.)
                            foot = bz[side]+(a+b)*.5-bx[side]*(a-b)/width
                            self.assertTrue(-.14 <= foot.min() <= .07)
                            self.assertAlmostEqual(bz[side].max(), -.051, places=6)

    def test_ornament_is_closed_and_in_contact_with_the_backing(self):
        for zone in NEIGHBOURS:
            for a, b in ((.43, 1.), (3.47, 2.9)):
                with self.subTest(zone=zone, drop=a):
                    faces = _surfaces(_tile(zone, 5.7, a, b, 2))
                    self.assertEqual(len(set(groups(faces))), 1)
                    vertices = np.unique(faces.reshape(-1, 3), axis=0, return_inverse=True)[1]
                    start = vertices.reshape(-1, 3)
                    # Closed shells may intersect, but have no open edges.
                    sides = Counter(zip(start.ravel(), np.roll(start, 1, axis=1).ravel()))
                    self.assertTrue(all(n == sides[b, a] for (a, b), n in sides.items()))

    def test_run_cadence_is_stable_and_varies_with_district(self):
        signatures = set()
        for zone in NEIGHBOURS:
            masks = []
            for i in range(10):
                m = _tile(zone, 4.7, 2., 2.27, i)
                masks.append((m.warm, False) in m.mesh.faces)
            self.assertTrue(2 <= sum(masks) <= 5)
            again = _tile(zone, 4.7, 2., 2.27, 9)
            self.assertEqual(m.mesh.faces, again.mesh.faces)
            signatures.add(tuple(sorted(m.mesh.faces)))
        self.assertEqual(len(signatures), len(NEIGHBOURS))

    def test_real_export_preserves_the_rotated_wall_and_projected_uvs(self):
        m = studio()
        for i, zone in enumerate(NEIGHBOURS):
            revetment.bay(m.moved(i*5.-15., 2., 1., 31.), 4.1, 2.7, 2.29, zone, 54)
        name = 'ub49_lot123_body'
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            doc = kit.export(m, name, folder)
            self.assertEqual(doc["lights"], [])
            proxy = read_triangles((folder/(name+'_c.glb')).read_bytes())
            self.assertEqual(len(proxy), 12*len(NEIGHBOURS))
            np.testing.assert_allclose(proxy, _surfaces(m, True), atol=4.e-6)
            totals = sum(measure(folder/(name+'.glb')).values(), Counter())
            self.assertEqual(totals.pop("triangles"), len(_surfaces(m)))
            self.assertGreater(totals.pop("area_m2"), 0.)
            self.assertEqual(totals, {})

    def test_out_of_envelope_is_rejected_before_emitting_geometry(self):
        for width, a, b in ((2., .5, .5), (7., .5, .5), (4., .3, .5), (6., 4.2, 4.2),
                            (5., 3., 3.51), (4., 2., float('nan'))):
            m = studio()
            with self.assertRaises(ValueError):
                revetment.bay(m, width, a, b, 'capitol_civic', 4)
            self.assertFalse(m.mesh.faces)
