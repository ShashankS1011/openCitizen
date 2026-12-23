"""Test the exact meshes used by ordinary street clusters and their residents."""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
import tempfile
import unittest

import numpy as np

from Tools.qa.mesh_uv_report import measure
from Tools.sites.city_gen_v2.districts import streetlife
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.nightlane import verify
from Tools.sites.city_gen_v2.urban_blocks import kit


# Maximum envelope, followed by the number of independently grounded pieces
# (e.g. two stools, the supper table and a davit), then the number of seats.
_LIMITS = {
    'supper': ((2.65, 2.15, 2.85), 4, 2),
    'coffee': ((2.45, 1.81, 1.43), 3, 2),
    'bench': ((2.17, .85, 1.30), 1, 2),
    'perch': ((1.63, .77, 1.12), 1, 1),
    'sculpture': ((1.68, 1.68, 3.96), 1, 0),
    'shrine': ((1.19, .89, 2.34), 1, 0),
}


def _in_seat_frame(triangles, seat):
    # The local forward direction is -Y. Leave Z relative to the paving.
    x, y, _, yaw = seat
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return (triangles - [x, y, 0.]) @ np.array([[c, -s, 0.], [s, c, 0.], [0., 0., 1.]])


class StreetLife(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        cls.records = {}
        cls.faces = {}
        for role, builder in streetlife.BUILDERS.items():
            m = kit.studio()
            builder(m)
            name = 'ub49_streetlife_' + role
            cls.records[role] = kit.export(m, name, cls.folder)
            cls.faces[role] = (verify.faces(cls.folder, name), verify.faces(cls.folder, name, True))

    def test_catalogue_and_production_export(self):
        for mapping in (streetlife.BUILDERS, streetlife.SIZES, streetlife.SEATS):
            self.assertEqual(set(mapping), set(_LIMITS))
        for role, row in self.records.items():
            with self.subTest(role=role):
                maximum, _, n = _LIMITS[role]
                np.testing.assert_array_less(np.asarray(streetlife.SIZES[role]), np.asarray(maximum)+1e-6)
                self.assertEqual(len(streetlife.SEATS[role]), n)
                self.assertLessEqual(row['triangles'], 9000)
                self.assertLessEqual(row['collision_triangles'], 360)
                self.assertLessEqual(len(row['materials']), 12)
                self.assertFalse(row['lights'] or row['glass'] or row['moving'])
                mesh = self.folder / (row['id']+'.glb')
                proxy = self.folder / (row['id']+'_c.glb')
                digest = hashlib.sha256(mesh.read_bytes() + proxy.read_bytes())
                self.assertEqual(row['signature'], digest.hexdigest())
                for material, metrics in measure(mesh).items():
                    for k, n in metrics.items():
                        if k not in ('area_m2', 'triangles'):
                            self.assertFalse(n, (role, material, k))

    def test_envelopes_and_all_roots(self):
        for role, (art, body) in self.faces.items():
            width, depth, height = streetlife.SIZES[role]
            envelope = dict(bounds_min=[-width*.5+.01, .01, -.08],
                            bounds_max=[width*.5-.01, depth-.01, height])
            for mesh, field in ((art, 'triangles'), (body, 'collision_triangles')):
                with self.subTest(role=role, field=field):
                    verify.geometry(mesh, envelope, role, solid=mesh is body)
                    self.assertEqual(len(mesh), self.records[role][field])
                    labels = groups(mesh)
                    self.assertEqual(len(set(labels)), _LIMITS[role][1])
                    for label in set(labels):
                        z = mesh[labels == label, :, 2]
                        self.assertLess(z.min(), 0.)
                        self.assertTrue(np.any((z.min(1)<0.) & (z.max(1)>.01)))

    def test_seat_surface_and_occupied_space(self):
        for role, seats in streetlife.SEATS.items():
            for seat in seats:
                h = seat[2]
                self.assertTrue(.4 < h < .54)
                for kind, mesh in zip(('art', 'body'), self.faces[role]):
                    with self.subTest(role=role, seat=seat, kind=kind):
                        t = _in_seat_frame(mesh, seat)
                        for x in (-.118, 0., .118):
                            for y in (-.066, .066):
                                self.assertTrue(verify.ray_hit(t, np.array([x, y, h+.012]),
                                                               np.array([0., 0., -.024])))
                        for part, lower, upper in (
                            ('torso', [-.292, -.169, h+.034], [.292, .116, h+1.186]),
                            ('thighs', [-.217, -.469, h+.024], [.217, -.167, h+.14]),
                            ('shins', [-.211, -.48, .065], [.211, -.303, h+.081]),
                            ('feet', [-.22, -.612, .018], [.22, -.309, .11]),
                        ):
                            lo, hi = np.asarray(lower), np.asarray(upper)
                            self.assertFalse(verify.intersects(verify.near(t, lo, hi), lo, hi), part)

    def test_table_facing_and_shared_foot_space(self):
        for role in ('coffee', 'supper'):
            a, b = streetlife.SEATS[role]
            self.assertGreater(math.dist(a[:2], b[:2]), 1.224)
            for seat, target in ((a,b), (b,a)):
                ahead = _in_seat_frame(np.array(target[:3]), seat)
                self.assertAlmostEqual(ahead[0], 0., places=4)
                self.assertLess(ahead[1], 0.)
        for role in ('bench', 'perch'):
            self.assertTrue(all(seat[3] == 0. for seat in streetlife.SEATS[role]))


if __name__ == '__main__':
    unittest.main()
