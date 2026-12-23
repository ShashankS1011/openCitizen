"""Replay the fitted MC6 transfer halls in the original two site poses."""
from __future__ import annotations

from hashlib import sha256
import math
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace

import numpy as np

from Tools.qa.mesh_uv_report import measure as measure_uv
from Tools.sites.city_gen_v2.districts import vendors, walkways
from Tools.sites.city_gen_v2.districts.podia import aspire
from Tools.sites.city_gen_v2.districts.thresholds import _continuous
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.quarters.survey import ASSETS
from Tools.sites.city_gen_v2.streets.curbs import FIT
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.fabrication import studio
from Tools.sites.city_gen_v2.urban_blocks.verify.layout import Walk
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import contact, measure
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import scene
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.sites.city_gen_v2.windward.panes import BASE_GLASS


ARCHIVE = ASSETS / "districts/meridian_survey" / (aspire.KEY+".glb")


def _placement(index):
    key, (_, _, z, yaw), (x, y, scale) = FIT[index]
    if key != aspire.KEY:
        raise ValueError("Changed fitted host")
    a = math.radians(yaw)
    turn = np.array(((math.cos(a), math.sin(a), 0.), (-math.sin(a), math.cos(a), 0.), (0., 0., 1.)))
    origin = np.array((x, y, z))
    return scale, lambda points: np.asarray(points) @ turn * scale + origin


def _fitted_scene(proxy, index):
    # Both surveyed slabs are exactly planar here, at 14 cm above the
    # original Z in *site* metres. One is a pier, one a city ground tile.
    scale, place = _placement(index)
    z = .14/scale
    floor = np.array([[(-90., -92., z), (90., -92., z), (90., 66., z)],
                      [(-90., -92., z), (90., 66., z), (-90., 66., z)]])
    return scene(place(np.concatenate((proxy, floor))))


class Aspire(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m = studio()
        m.mesh.bays = []
        if ARCHIVE.is_file():
            aspire.build(m, ARCHIVE)
        else:
            # The optional high-detail source is not in the source-only
            # checkout. Always exercise the public halls and all their gates.
            aspire._public(m)
        cls.m = m
        cls.faces = m.mesh.triangles()
        cls.body = np.concatenate([q for (_, solid), q in cls.faces.items() if solid])
        if ARCHIVE.is_file():
            temp = tempfile.TemporaryDirectory()
            cls.addClassCleanup(temp.cleanup)
            root = Path(temp.name)
            name = aspire.KEY
            cls.receipt = kit.export(m, name, root, window_bays=m.mesh.bays)
            cls.mesh = root / (name+".glb")
            cls.proxy = root / (name+"_c.glb")
            cls.body = read_triangles(cls.proxy.read_bytes())

    def test_reject_unregistered_low_resolution_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            fake = Path(folder)/ARCHIVE.name
            fake.write_bytes(b"glTF")
            with self.assertRaisesRegex(ValueError, "surveyed full-resolution"):
                aspire.build(studio(), fake)

    def test_both_galleries_and_all_open_thresholds_have_clear_floor_and_headroom(self):
        self.assertEqual(len(aspire.portals()), 8)
        self.assertEqual(len(aspire.routes()), 6)
        knots = {xy for line in aspire.routes() for xy in line}
        self.assertTrue(set(aspire.mouths()) <= knots)
        self.assertTrue({gate[:2] for gate in aspire.portals()} <= knots)
        for host in (36, 37):
            scale, place = _placement(host)
            corridor = _fitted_scene(self.body, host)
            lines = []
            for line in aspire.routes():
                p = np.array(line)
                u, v = p[-1]-p[0]
                normal = np.array((-v, u))/math.hypot(u, v)
                lines.extend(p+normal*offset/scale for offset in (-1.05, 0., 1.05))
            for x, y, yaw in aspire.portals():
                a = math.radians(yaw)
                delta = np.array((math.sin(a), -math.cos(a)))*2.3
                lines.append(np.array([(x, y)-delta, (x, y)+delta]))
            walks = [Walk(i, 15, place(np.c_[p, np.full(len(p), .14/scale)]), None)
                     for i, p in enumerate(lines)]
            self.assertEqual(measure(corridor, walks)["failures"], [])
            for walk in walks:
                self.assertTrue(_continuous(corridor, walk.points), (host, walk.index))
                np.testing.assert_allclose(contact(corridor, walk.points), 0., atol=.00001)

    def test_lobby_branches_meet_the_street_and_actual_cushions(self):
        for host, bid, district in ((36, 762, "capitol_civic"), (37, 712, "neon_underworld")):
            key, (_, _, z, yaw), (x, y, scale) = FIT[host]
            pose = (x, y, z, yaw, 0., 0., scale)
            lobby = aspire.Lobby(host, bid, district, pose)
            self.assertEqual(lobby.key, key)
            self.assertEqual(lobby.placements(), ())
            self.assertEqual(lobby.xyz(0., 0.), (x, y, z+.14))
            self.assertEqual(lobby.portals(), aspire.mouths())
            result = aspire.branches(host, bid, district, pose)
            self.assertFalse(result["counters"] or result["placements"])
            self.assertEqual(len(result["activity"]), 14)
            self.assertEqual(len(result["labels"]), len(result["walks"]))
            paths = {i: walkways._points(row) for i, row in enumerate(result["walks"])}
            self.assertEqual(walkways._junctions(paths, set(paths), paths[0][0]), [])
            nodes = {point for path in paths.values() for point in path}
            for portal in lobby.portals():
                self.assertIn(lobby.xyz(*portal), nodes)
            corridor = _fitted_scene(self.body, host)
            collision = SimpleNamespace(scene=lambda _: corridor)
            self.assertEqual(vendors.validate(collision, result["activity"]), [])
            for place in result["activity"]:
                slots = place["slots"]
                self.assertEqual(len(slots), 2)
                self.assertEqual(place["kind"], "waiting")
                self.assertEqual(paths[place["walk"]][0], tuple(slots[0]["approach"]))
                for slot in slots:
                    self.assertIn(tuple(slot["approach"]), nodes)
                    h = slot["seat_height"]
                    self.assertTrue(.34 < h < .58)
                    cushion = np.array(slot["point"])+[0., 0., h]
                    self.assertAlmostEqual(contact(corridor, cushion[None, :])[0], 0., places=4)
                    delta = np.subtract(slot["approach"], slot["point"])
                    np.testing.assert_allclose(delta/np.linalg.norm(delta), slot["facing"], atol=.00002)
            if ARCHIVE.is_file():
                self.assertEqual(len(result["ascents"]), 2)
                for line in result["ascents"]:
                    self.assertTrue(nodes.isdisjoint(line))
                    paths[len(paths)] = line
            for step in (1, -1):
                walks = [Walk(i, 15, np.asarray(points[::step]), None) for i, points in paths.items()]
                self.assertEqual(measure(corridor, walks)["failures"], [])
                self.assertTrue(all(_continuous(corridor, walk.points) for walk in walks))

    def test_incorrect_tilt_or_unfitted_scale_cannot_sign_a_route(self):
        for pose in ((0., 0., 0., 0.), (0., 0., 0., 0., 0., 0., 1.),
                     (0., 0., 0., 0., .2, .0, .87)):
            with self.assertRaisesRegex(ValueError, "upright"):
                aspire.Lobby(0, 0, "", pose)

    @unittest.skipUnless(ARCHIVE.is_file(), "requires the full signed MC6 survey")
    def test_elevated_stairs_meet_the_retained_concourse_and_observation_ledge(self):
        for host in (36, 37):
            scale, place = _placement(host)
            corridor = _fitted_scene(self.body, host)
            walks = []
            for sign in (-1., 1.):
                for delta in (-.61, .0, .61):
                    x = sign*10.78 + delta/scale
                    # Half a riser at each end of the graded portion. Include
                    # both original slabs, not only the run between them.
                    line = ((x, -46., 48.8), (x, -44.88, 48.8), (x, -44.04, 48.88),
                            (x, -27.72, 55.68), (x, -26.99, 55.60),
                            (x, -25.53, 55.60), (x, -23.4, 55.60))
                    p = place(line)
                    np.testing.assert_allclose(contact(corridor, p[[0, -1]]), 0., atol=.00001)
                    self.assertTrue(_continuous(corridor, p))
                    walks.append(Walk(len(walks), 15, p, None))
            self.assertEqual(measure(corridor, walks)["failures"], [])

    @unittest.skipUnless(ARCHIVE.is_file(), "requires the full signed MC6 survey")
    def test_complete_upper_arch_and_grounded_service_aprons(self):
        visible = np.concatenate([q for (k, _), q in self.faces.items() if k >= 0])
        original = read_triangles(ARCHIVE.read_bytes())
        for solid in (visible, self.body):
            self.assertTrue((solid.min((0, 1)) >= original.min((0, 1))-.0001).all())
            self.assertTrue((solid.max((0, 1)) <= original.max((0, 1))+.0001).all())
            self.assertAlmostEqual(solid[:, :, 2].max(), original[:, :, 2].max(), places=4)
        # Count real triangle contact, independent of material and UV islands.
        # Every separate piece must be embedded at both surveyed floor levels.
        label = groups(visible, gap=.0005)
        lows = np.full(label.max()+1, np.inf)
        highs = np.full(label.max()+1, -np.inf)
        np.minimum.at(lows, label, visible[:, :, 2].min(1))
        np.maximum.at(highs, label, visible[:, :, 2].max(1))
        self.assertTrue((lows < .14/.87).all())
        self.assertTrue((highs > .14/.606).all())
        self.assertEqual(sum(highs > .3), 1)

    @unittest.skipUnless(ARCHIVE.is_file(), "requires the full signed MC6 survey")
    def test_exported_pair_and_room_charts(self):
        row = self.receipt
        self.assertFalse(row["lights"] or row["glass"] or row["moving"])
        self.assertEqual(row["collision_triangles"], len(self.body))
        self.assertEqual(row["signature"], sha256(self.mesh.read_bytes()+self.proxy.read_bytes()).hexdigest())
        self.assertGreater(len(self.m.mesh.bays), 2300)
        metrics = measure_uv(self.mesh)
        self.assertEqual(metrics[BASE_GLASS]["triangles"], 2*len(self.m.mesh.bays))
        for name, values in metrics.items():
            for key, count in values.items():
                if key not in ("area_m2", "triangles"):
                    self.assertFalse(count, (name, key, count))


if __name__ == "__main__":
    unittest.main()
