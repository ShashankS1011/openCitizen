"""Check both installed scales of the civic arcade using the actual exported meshes."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from Tools.sites.city_gen_v2.districts.podia import ziggurat
from Tools.sites.city_gen_v2.districts.podia.ziggurat import shaft

from Tools.qa.mesh_uv_report import measure as uv_report
from Tools.sites.city_gen_v2.districts import vendors, walkways
from Tools.sites.city_gen_v2.quarters import survey
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles, matrix
from Tools.sites.city_gen_v2.urban_blocks.verify.layout import Walk
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import contact, measure
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.sites.city_gen_v2.windward import panes


class LobbyScene(Triangles):
    def __init__(self, triangles):
        self.index_faces(triangles)

    def scene(self, walks):
        return self

    def who(self, index):
        return "civic"


def packed(triangles):
    # Compare the full outward winding and coordinates, normalising signed zero.
    faces = np.ascontiguousarray(np.asarray(triangles, dtype="<f4") + 0.0)
    return faces.reshape(-1, 9).view("V36").ravel()


def floor(scene):
    xyz = np.asarray([(*pt, scene["z"]) for pt in scene["poly"]])
    return xyz[scene["tris"]]


class Civic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        root = Path(temp.name)
        cls.path = survey.ASSETS / "districts" / "meridian_survey" / (shaft.HOST + ".glb")
        m = kit.studio()
        m.mesh.bays = []
        ziggurat.build(m, cls.path)
        cls.windows = np.asarray([v for v, _, _ in m.mesh.bays])
        cls.part = kit.export(m, shaft.HOST, root, window_bays=m.mesh.bays)
        cls.visual = root / cls.path.name
        cls.render = read_triangles(cls.visual.read_bytes())
        cls.physical = read_triangles((root / (shaft.HOST + "_c.glb")).read_bytes())

    def test_refuse_another_copy(self):
        with TemporaryDirectory() as tmp:
            other = Path(tmp) / self.path.name
            other.write_bytes(b"Reduced survey")
            with self.assertRaisesRegex(ValueError, "high-detail"):
                list(shaft.survey(other))
        for pose in ((0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.439)):
            with self.assertRaises(ValueError):
                ziggurat.portals(pose)

    def test_roof_and_load_bearing_feet_survive_in_both_meshes(self):
        retained = packed(np.concatenate([q for _, q in shaft.survey(self.path)]))
        self.assertEqual(len(retained), 108892)
        for field, mesh in (("triangles", self.render), ("collision_triangles", self.physical)):
            self.assertEqual(len(mesh), self.part[field])
            self.assertTrue(np.isin(retained, packed(mesh)).all())
        self.assertEqual(self.part["lights"], [])
        self.assertIn(panes.BASE_GLASS, self.part["materials"])
        for material, counts in uv_report(self.visual).items():
            self.assertFalse(
                {k: v for k, v in counts.items() if k not in ("area_m2", "triangles") and v},
                material,
            )

    def test_offices_fit_between_piers_on_solid_walls(self):
        self.assertGreater(len(self.windows), 1000)
        scene = LobbyScene(self.physical)
        for a, b, c, d in self.windows:
            n = np.cross(b - a, d - a)
            n /= np.linalg.norm(n)
            centre = (a + c) / 2
            self.assertIsNone(scene.ray(centre + n * 0.003, n, 3.0)[0], centre)
            # The clerestory meets the chamfered edge of the original supports.
            # A centre-only check there once missed an unsupported outer corner.
            origins = [centre]
            if centre[2] < 24.0:
                origins.extend(centre * 0.23 + p * 0.77 for p in (a, b, c, d))
            for p in origins:
                self.assertIsNotNone(scene.ray(p + n * 0.002, -n, 0.55)[0], p)

    def test_walk_every_room_and_reach_every_seat_and_desk(self):
        active, _ = survey.instances(survey.load())
        ground = json.loads(survey.GEOMETRY.read_bytes())
        for index, lot in ((38, 748), (39, 810)):
            key, row = active[index]
            self.assertEqual(key, shaft.HOST)
            pose = tuple(row[2:])
            site = next(g for g in survey.chunks(ground, "terraces") if g["block_id"] == lot)
            job = ziggurat.branches(index, lot, site["district"], pose)
            self.assertEqual(len(job["walks"]), len(job["labels"]))
            self.assertEqual({(q[0], q[1]) for q in job["walks"]}, {(lot, 15)})
            self.assertFalse(job["counters"])
            portals = ziggurat.portals(pose)
            paths = {i: walkways._points(q) for i, q in enumerate(job["walks"])}
            seen = walkways._flood(paths, portals[0])
            self.assertEqual(seen, {p for points in paths.values() for p in points})
            self.assertTrue(set(portals) <= seen)
            walks = [
                Walk(i, 15, np.asarray(p), None) for i, q in paths.items() for p in (q, q[::-1])
            ]
            signed = job["activity"]
            for place in signed:
                self.assertEqual(paths[place["walk"]][0], tuple(place["slots"][0]["approach"]))
                for slot in place["slots"]:
                    self.assertIn(tuple(slot["approach"]), seen)
            seats = np.asarray(
                [
                    np.asarray(s["point"]) + [0.0, 0.0, s["seat_height"]]
                    for p in signed
                    for s in p["slots"]
                    if s["use"] == "seat"
                ]
            )
            hands = list(ziggurat.desk_rays(job))
            self.assertEqual(len(seats), 36)
            self.assertEqual(len(hands), 4)
            for label, mesh in (("display", self.render), ("proxy", self.physical)):
                with self.subTest(scale=pose[6], mesh=label):
                    street = mesh[(mesh[:, :, 2].min(1) < 6.0) & (mesh[:, :, 2].max(1) > -0.1)]
                    transformed = street @ matrix(pose[3]) * pose[6] + pose[:3]
                    scene = LobbyScene(np.vstack((transformed, floor(site))))
                    self.assertFalse(measure(scene, walks)["failures"])
                    self.assertFalse(vendors.validate(scene, signed))
                    np.testing.assert_allclose(contact(scene, seats), 0.0, atol=0.0001)
                    for name, p, n in hands:
                        distance, _ = scene.ray(np.asarray(p), np.asarray(n), 0.7)
                        self.assertIsNotNone(distance, name)
                        self.assertGreater(distance, 0.42, name)


if __name__ == "__main__":
    unittest.main()
