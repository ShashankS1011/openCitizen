"""Exercise the complete departure hall on its real site with a two-level test deck."""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np
import shapely as s

from Tools.qa.mesh_uv_report import measure
from Tools.sites.city_gen_v2.districts import pedestrian, skyport, vendors, walkways
from Tools.sites.city_gen_v2.districts.skyport import passengers, routes, terminal
from Tools.sites.city_gen_v2.districts.skyport.access import BLOCK, CROSS_AISLE, TAIL
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles, matrix
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.tests.test_district_skyport import parcel


class Platform(Triangles):
    """A fully open host. Any obstruction comes from the assembled terminal."""

    def __init__(self, frame, folder, placements):
        triangles = []
        self.owners = []
        for key, pose in placements:
            raw = read_triangles((folder / (key + "_c.glb")).read_bytes())
            triangles.append(raw @ matrix(pose[3]) + pose[:3])
            self.owners.extend([key] * len(raw))
        for lo, hi, z in (
            (-42.0, -8.0, 0.18),
            (-8.0, 10.0, 0.16),
            (10.0, 28.0, 0.08),
            (28.0, 36.76, -0.05),
            (36.76, 41.0, -0.198),
        ):
            pts = np.array(
                [frame.world(x, y, z) for x, y in ((-91.0, lo), (91.0, lo), (91.0, hi), (-91.0, hi))]
            )
            triangles.append(pts[[[0, 1, 2], [0, 2, 3]]])
            self.owners.extend(["deck"] * 2)
        self.index_faces(np.concatenate(triangles))

    def owner(self, k):
        return SimpleNamespace(key=self.owners[k])

    def who(self, k):
        return self.owners[k]

    def scene(self, walks):
        return self


class DepartureHall(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        work = Path(cls.temp.name)
        cls.folder = work / "meridian_works"
        cls.folder.mkdir()
        cls.original = parcel()
        cls.original["activity"] = [
            dict(district="east_foundry", trade="works", wealth=0.35, seediness=0.46)
        ]
        cls.frame = skyport.access([cls.original])
        cls.stage = skyport.stage(work, [cls.original])
        (cls.job,) = cls.stage["jobs"]
        cls.scene = Platform(cls.frame, cls.folder, cls.stage["placements"])

    def _program(self):
        j = deepcopy(self.job)
        f = self.frame
        first = len(j["walks"])
        for e in f.exits:
            j["walks"].append([BLOCK, 15, *e.ramp_foot, *f.world(e.x, 24.0, 0.086), *e.tie])
            j["labels"].append("apron " + e.name)
        p = [f.exits[0].x - TAIL, *[v.x for v in f.exits], f.exits[-1].x + TAIL]
        j["walks"].append([BLOCK, 15, *[n for x in p for n in f.world(x, CROSS_AISLE, 0.086)]])
        j["labels"].append("apron concourse")
        fixtures = [(k, [i, 0, *p], str(i)) for i, (k, p) in enumerate(j["placements"])]
        passengers.connect(f, j, self.scene, first, fixtures, routes._check)
        return j

    def test_instancing_real_uv_and_collision_budget(self):
        self.assertFalse(self.original["placements"])
        counts = Counter(k for k, v in self.job["placements"])
        self.assertEqual(counts[terminal.PREFIX + "bay"], 10)
        self.assertEqual(counts[terminal.PREFIX + "reach"], 3)
        self.assertEqual(counts[terminal.PREFIX + "porch"], 3)
        self.assertEqual(len(counts), len(self.stage["parts"]))
        unique = placed = physical = 0
        for p in self.stage["parts"]:
            self.assertFalse(p["glass"])
            unique += p["triangles"]
            placed += p["triangles"] * counts[p["id"]]
            physical += p["collision_triangles"] * counts[p["id"]]
            self.assertGreater(p["collision_triangles"], 0)
            for slot, r in measure(self.folder / (p["id"] + ".glb")).items():
                for name in (
                    "missing_uv",
                    "flat_uv",
                    "flat_xyz",
                    "half_flat",
                    "nanite_flat",
                    "nanite_reversed",
                    "half_reversed",
                ):
                    self.assertEqual(r[name], 0, (p["id"], slot, name))
        self.assertLess(unique, 125000)
        self.assertLess(placed, 620000)
        self.assertLess(physical, 25000)
        with self.assertRaisesRegex(ValueError, "already present"):
            skyport.stage(self.folder.parent, [self.job])

    def test_preserve_original_pad_approaches_and_separate_service_spaces(self):
        frame = self.frame
        seats = []
        for item in terminal.layout(frame):
            path = self.folder / (item.key + ".glb")
            tri = read_triangles(path.read_bytes()) @ matrix(item.yaw) + [item.x, item.y, item.z]
            box = s.box(*tri.min((0, 1))[:2], *tri.max((0, 1))[:2])
            self.assertFalse(frame.pads.intersects(box))
            if item.role in terminal.VENUES | {"cases", "freight"}:
                self.assertFalse(any(box.intersects(previous) for previous in seats))
                seats.append(box)
                self.assertFalse(frame.clear.intersects(box))
        # Deliberately shift a fixture into the protected gate lane. It must
        # fail even though the semantic counter roles and source IDs are good.
        sample = terminal.Item("seats", frame.exits[1].x, 16.0)
        tri = read_triangles((self.folder / (sample.key + ".glb")).read_bytes())
        model = (tri.min((0, 1)), tri.max((0, 1)), tri)
        with self.assertRaisesRegex(ValueError, "Intrusion"):
            terminal._check(frame, [sample], {"seats": model})

    def test_correct_owner_reached_from_both_sides_and_all_seats_exist(self):
        j = self._program()
        venues = j["activity"][1:]
        self.assertEqual(len(venues), 18)
        tally = Counter(slot["use"] for v in venues for slot in v["slots"])
        self.assertEqual(tally, dict(customer=4, staff=4, queue=4, seat=36, stand=4))
        people = []
        for v in venues:
            self.assertTrue(j["labels"][v["walk"]].startswith("visit apron "))
            for i, slot in enumerate(v["slots"]):
                self.assertEqual(j["walks"][v["walk"] + i][2:5], slot["approach"])
                people.append(slot["point"])
                if slot["use"] != "seat":
                    continue
                eye = np.array(slot["point"]) + [0.0, 0.0, 0.725]
                hit, face = self.scene.ray(eye, np.array([0.0, 0.0, -1.0]), 0.61)
                self.assertIn(self.scene.who(face), [terminal.PREFIX + "seats", terminal.PREFIX + "quiet"])
                self.assertAlmostEqual(0.725 - hit, slot["seat_height"], places=4)
        people = np.array(people)
        distances = np.linalg.norm(people[:, None] - people, axis=2)
        np.fill_diagonal(distances, np.inf)
        self.assertGreater(distances.min(), 0.68)
        wrong = deepcopy(venues[0])
        wrong["kind"] = "tea"
        failures = vendors.validate(self.scene, [wrong])
        self.assertEqual([f["kind"] for f in failures], ["reach", "reach"])

    def test_public_graph_ties_to_all_slots_and_preserves_original_street(self):
        j = self._program()
        paths = {k: walkways._points(row) for k, row in enumerate(j["walks"])}
        splits = walkways._junctions(paths, set(paths), paths[0][0])
        index = dict(
            version=1,
            paths=list(paths),
            gates=[0],
            retained=[],
            doors=[],
            splits=splits,
            stops=[p["walk"] for p in j["activity"][1:]],
        )
        graph = pedestrian.graph(dict(walks=j["walks"]), index)
        self.assertEqual(len(graph["market"]), 18)
        self.assertEqual(len(graph["portals"]), 1)
        terminals = {n for t in graph["trips"] for n in (t[0], t[-1])}
        self.assertTrue(terminals.issuperset(graph["market"]))
        self.assertEqual(j["walks"][0], self.original["walks"][0])

    def test_still_cameras_follow_signed_walks(self):
        j = self._program()
        shots, notes = skyport.frames(self.scene, [j], 3)
        self.assertEqual(len(shots), len(notes))
        self.assertGreaterEqual(len(shots), 8)
        for shot, note in zip(shots, notes, strict=True):
            self.assertEqual(len(shot), 16)
            self.assertEqual(shot[0], 2000 + note["id"])
            if shot[-1] > 0.0:
                self.assertAlmostEqual(shot[4] - shot[-1], 1.59, places=5)
                self.assertIn(note["route"], j["labels"])
        self.assertEqual(skyport.frames(self.scene, [{"bid": 11}], 1), ([], []))


if __name__ == "__main__":
    unittest.main()
