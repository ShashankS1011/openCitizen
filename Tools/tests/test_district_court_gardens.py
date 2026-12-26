"""Physical proofs on the four actual paired civic and working basin GLBs."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from Tools.qa import mesh_uv_report
from Tools.sites.city_gen_v2.districts import aisle_clearance as ac
from Tools.sites.city_gen_v2.districts import court_gardens as gardens
from Tools.sites.city_gen_v2.districts.gardens import SOIL, WATER
from Tools.sites.city_gen_v2.districts.verge import cushions
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.nightlane.verify import faces
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.fabrication import MAT
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles, matrix
from Tools.sites.city_gen_v2.urban_blocks.verify.scene import Host, Part
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import quad, scene


def _export(folder, style):
    key = gardens.PREFIX + style
    m = kit.studio()
    gardens.build(m, style)
    return key, kit.export(m, key, folder)


def _mesh(t):
    m = Triangles()
    m.index_faces(t)
    return m


def _site(key, art, body, z, angle):
    """Mount at street grade with a thin deck under the routes and boots."""
    p = (6.824, -3.502, 0.0, angle)
    origin = np.array(p[:3])
    turn = matrix(angle)

    def at(x, y, h=z):
        return origin + np.array((x, y, h)) @ turn

    deck = quad(at(-6.2, -4.0), at(6.2, -4.0), at(6.2, 4.0), at(-6.2, 4.0))
    corridor = scene([*deck, *(body @ turn + origin)])
    corridor.host.append(Host(Part(key, "seat", p, "kit"), Path(".")))
    corridor.ix[len(deck) :] = 1
    assets = SimpleNamespace(
        files={key: key}, triangles=lambda _: art, bounds=lambda _: (art.min((0, 1)), art.max((0, 1)))
    )
    front = SimpleNamespace(uid=key, asset=key, pose=p)
    seats = []
    for (x, y, h), approach in zip(gardens.SEATS, gardens.APPROACHES):
        anchor = at(x, y)
        foot = at(*approach)
        slot = dict(
            use="seat",
            point=anchor,
            approach=foot,
            seat_height=h - z,
            facing=np.array(gardens.FACING) @ turn,
        )
        seats.append(
            cushions.Seat(slot, np.array([at(x, gardens.AISLE[0][1]), foot]), np.array([foot, anchor]))
        )
    jobs = [dict(placements=[(key, p)], activity=[dict(id=key, slots=[s.slot for s in seats])])]
    fixtures = ac.Furnishings(SimpleNamespace(assets=assets), jobs, extra=(key,))
    aisle = np.array([at(*pt) for pt in gardens.AISLE])
    return corridor, fixtures, ac.Occupants(jobs), front, aisle, seats


class CourtGardens(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        cls.assets = {}
        for style in gardens.STYLES:
            key, rec = _export(cls.folder, style)
            cls.assets[style] = (key, rec, faces(cls.folder, key), faces(cls.folder, key, True))

    def test_export_envelope_and_rooted_bodies(self):
        self.assertEqual(set(self.assets), {"wake", "delta", "mist", "dew"})
        self.assertEqual(len({r["signature"] for _, r, _, _ in self.assets.values()}), 4)
        for style, (key, record, visual, body) in self.assets.items():
            with self.subTest(style=style):
                self.assertFalse(record["lights"])
                self.assertEqual(record["triangles"], len(visual))
                self.assertEqual(record["collision_triangles"], len(body))
                self.assertLess(len(visual), 35000)
                self.assertLess(len(body), 2700)
                for t in (visual, body):
                    self.assertTrue(np.isfinite(t).all())
                    self.assertTrue((t >= [-5.80, -3.65, -0.035]).all())
                    self.assertTrue((t <= [5.80, 3.65, 6.4]).all())
                    self.assertLess(t[:, :, 2].min(), 0.0)
                    self.assertEqual(len(np.unique(groups(t))), 1)

    def test_closed_solids_and_water_level(self):
        for style, (key, _, visual, body) in self.assets.items():
            with self.subTest(style=style):
                # Every oriented collision edge has an opposing edge,
                # including the narrow fillets and both walls of a slit.
                _, index = np.unique(body.reshape(-1, 3).round(6), axis=0, return_inverse=True)
                f = index.reshape(-1, 3)
                a, b = f.ravel(), np.roll(f, 1, axis=1).ravel()
                n = 1 + int(a.max())
                np.testing.assert_array_equal(np.sort(a * n + b), np.sort(b * n + a))
                # The mirror and irrigation trough are shallow. Check
                # actual free water, away from the risers and growth.
                if style == "mist":
                    point = (-1.23, -0.58, 0.496)
                elif style == "dew":
                    point = (0.164, -0.876, 0.496)
                else:
                    point = (0.273, -0.471, 0.514)
                for t in (visual, body):
                    distance, face = _mesh(t).ray(np.add(point, [0.0, 0.0, 0.167]), cushions.DOWN, 0.27)
                    self.assertIsNotNone(face)
                    self.assertAlmostEqual(distance, 0.167, delta=0.003)

    def test_stock_materials_and_packed_uvs(self):
        paints = {k for k, _ in (*MAT, WATER, SOIL)}
        for style, (key, _, visual, _) in self.assets.items():
            with self.subTest(style=style):
                path = self.folder / (key + ".glb")
                report = mesh_uv_report.measure(path)
                self.assertIn(WATER[0], report)
                self.assertEqual(SOIL[0] in report, style in ("dew", "mist"))
                self.assertFalse(set(report) - paints)
                for slot, totals in report.items():
                    for issue in (
                        "missing_uv",
                        "flat_uv",
                        "flat_xyz",
                        "nanite_flat",
                        "half_flat",
                        "nanite_reversed",
                        "half_reversed",
                        "nanite_distorted",
                        "half_distorted",
                    ):
                        self.assertEqual(totals[issue], 0, (slot, issue))
                # Use the curved surface path for rounded metal and wet ceramic.
                vertices = sum(len(xyz) for _, _, xyz, _ in mesh_uv_report.sections(path))
                self.assertLess(vertices, 1.8 * len(visual))

    def test_cushion_contacts_and_visitor_clearance(self):
        for style, (key, _, art, body) in self.assets.items():
            for earth, angle in ((0.0, 0.0), (0.013, -73.0), (0.027, 131.0)):
                with self.subTest(style=style, paving=earth, yaw=angle):
                    corridor, fixtures, people, front, aisle, seats = _site(key, art, body, earth, angle)
                    self.assertEqual(len(fixtures.poses), 1)
                    self.assertEqual(ac.assess(corridor, fixtures, people, (None, None), aisle), "")
                    self.assertEqual(len(seats), 4)
                    for i, seat in enumerate(seats):
                        self.assertEqual(cushions.test(corridor, fixtures, people, front, seat, i), "")
                        forward = (seat.body[0] - seat.body[-1]) @ seat.slot["facing"]
                        self.assertTrue(0.58 * 1.22 < forward < 1.09 * 0.78)
            # Both the actual timber and the solid beneath must support
            # the whole hip patch, not just its centre.
            for mesh in (_mesh(art), _mesh(body)):
                for anchor in gardens.SEATS:
                    for point in cushions.PATCH + anchor:
                        d, face = mesh.ray(point + [0.0, 0.0, 0.13], cushions.DOWN, 0.18)
                        self.assertIsNotNone(face)
                        self.assertAlmostEqual(d, 0.13, places=5)

    def test_refuses_missing_design(self):
        with self.assertRaises(ValueError):
            gardens.build(kit.studio(), "other")


if __name__ == "__main__":
    unittest.main()
