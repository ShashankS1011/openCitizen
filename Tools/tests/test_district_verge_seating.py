"""Use exported furniture on a test deck with real floors, proxy, art and routes."""

from __future__ import annotations

import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import shapely as s
from Tools.sites.city_gen_v2.districts import aisles, pedestrian, vendors, walkways
from Tools.sites.city_gen_v2.districts.verge import cushions, seat, seating, tea
from Tools.sites.city_gen_v2.districts.verge.seat_links import SEAT, TEA, fronts
from Tools.sites.city_gen_v2.nightlane.verify import faces
from Tools.sites.city_gen_v2.urban_blocks import fabrication, kit
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles, matrix
from Tools.sites.city_gen_v2.urban_blocks.verify.layout import Walk
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import measure
from Tools.sites.city_gen_v2.urban_blocks.verify.scene import Host, Part
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import quad, scene


def paving(x0=-18.0, y0=-24.0, x1=18.0, y1=4.0, z=0.0):
    return quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))


def block(key=SEAT, y=-4.0, z=0.0, group=14):
    return dict(
        bid=7,
        placements=[[key, [0.0, 0.0, 0.0, 0.0]]],
        activity=[],
        labels=["entrance 0", "street0 / street1", f"seat {key}/3"],
        walks=[
            [7, 15, -8.0, y - 1.0, z, -8.0, y, z],
            [7, group, -8.0, y, z, 8.0, y, z],
            [7, 17, -2.5, -1.12, 0.0, 2.5, -1.12, 0.0],
        ],
    )


def solve(art, body):
    def mesh(t):
        q = Triangles()
        q.index_faces(t)
        return q

    return list(cushions.solve(SEAT, mesh(art), mesh(body)))


class StreetSeating(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.parts = {}
        for key, build in ((SEAT, seat.build), (TEA, tea.build)):
            m = fabrication.studio()
            build(m)
            kit.export(m, key, Path(folder.name))
            cls.parts[key] = (faces(Path(folder.name), key), faces(Path(folder.name), key, True))

    def install(self, job, *, floor=None, extra=(), stock=(), owner=None):
        key, pose = job["placements"][0]
        art, proxy = self.parts[key]
        structural = [*(paving() if floor is None else floor), *extra]
        corridor = scene([*structural, *proxy])
        corridor.host.append(
            Host(Part(key, "seat", tuple(pose if owner is None else owner), "kit"), Path("."))
        )
        corridor.ix[len(structural) :] = 1
        display = np.array([*art, *stock])
        assets = SimpleNamespace(
            files={key: "art"},
            triangles=lambda path: display if path == "art" else proxy,
            bounds=lambda _: (display.min((0, 1)), display.max((0, 1))),
            changed=lambda: (),
        )
        district = SimpleNamespace(scene=lambda _: corridor, assets=assets, files={key: "body"})
        row = dict(bid=7, centre=[1.0, 2.0], zone="midtown_residential")
        plan = dict(
            bid=7,
            z=0.0,
            gates=[1],
            layers=dict(plot=s.geometry.mapping(s.box(-18.0, -24.0, 18.0, 4.0))),
        )
        before = deepcopy(job)
        with patch.object(seating.podia, "scene", return_value=district):
            result = seating.connect({}, [job], [plan], {7: row})
        self.assertEqual(job["placements"], before["placements"])
        for field in ("walks", "labels", "activity"):
            self.assertEqual(job[field][: len(before[field])], before[field])
        legs = [
            Walk(k, 15, np.asarray(w[2:]).reshape(-1, 3), None)
            for k, w in enumerate(job["walks"][len(before["walks"]) :])
        ]
        if legs:
            self.assertFalse(measure(corridor, legs)["failures"])
            self.assertFalse(vendors.validate(district, job["activity"][len(before["activity"]) :]))
        return result["rows"][0], plan

    @staticmethod
    def network(job, plan):
        data = dict(
            walks=[[12, 10, 1.0, 1.0, 0.0, 2.0, 2.0, 0.0], *job["walks"]],
            street_links=[],
            activity=dict(places=[dict(p, walk=p["walk"] + 1) for p in job["activity"]]),
        )
        check = dict(
            bid=7, ok=True, doors=[], labels=job["labels"], usable_walks=list(range(len(job["walks"])))
        )
        index = walkways.build(data, [job], [plan], dict(ok=True, base=True, blocks=[check]))
        data["walkways"] = pedestrian.graph(data, index)
        return data, index

    def test_real_kit_contacts_and_signed_approaches(self):
        for key, kind, capacity in ((SEAT, "bench", 3), (TEA, "tea", 2)):
            with self.subTest(key=key):
                job = block(key)
                row, plan = self.install(job)
                (place,) = job["activity"]
                self.assertEqual((place["kind"], row["slots"]), (kind, capacity))
                self.assertEqual(job["seat_links"], [(1, 0, 3)])
                data, index = self.network(job, plan)
                self.assertIn([2, 0, 4], index["splits"])
                self.assertEqual(index["stops"], [4])
                self.assertNotIn(3, index["paths"])
                self.assertEqual(len(data["walkways"]["market"]), 1)
                audit = aisles.audit(data, dict(withheld=[]))
                self.assertEqual(audit["indexed"], dict(seat=capacity))
                for slot in place["slots"]:
                    # SpaceBenchWorld hip and SpaceBenchFeet rise constraints.
                    self.assertLess(0.34, slot["seat_height"] + 0.025)
                    self.assertLess(slot["seat_height"] + 0.025, 0.58)
                    v = np.subtract(slot["approach"], slot["point"])
                    forward = np.asarray(slot["facing"])
                    self.assertTrue(0.58 < v @ forward < 1.09)
                    self.assertLess(np.linalg.norm(v - (v @ forward) * forward), 0.00002)
                with self.assertRaisesRegex(ValueError, "Duplicate street seat"):
                    list(fronts(job))

    def test_midstreet_join_cannot_hide_an_unconnected_walk(self):
        job = block()
        _, plan = self.install(job)
        loose = deepcopy(job)
        del loose["seat_links"]
        with self.assertRaisesRegex(ValueError, "Unconnected pedestrian"):
            self.network(loose, plan)
        changed = deepcopy(job)
        changed["walks"][3][-1] += 0.003
        with self.assertRaisesRegex(ValueError, "misses its signed ground"):
            self.network(changed, plan)
        job["seat_links"] = [(5, 0, 3)]
        with self.assertRaisesRegex(ValueError, "Invalid promenade contact"):
            self.network(job, plan)

    def test_group15_reuses_street_split(self):
        job = block(group=15)
        row, plan = self.install(job)
        self.assertFalse(row["attachment"])
        self.assertNotIn("seat_links", job)
        self.assertIn([2, 0, 4], self.network(job, plan)[1]["splits"])

    def test_real_cushion_requires_correct_proxy_and_owner(self):
        art, body = self.parts[SEAT]
        self.assertEqual(len(solve(art, body)), 3)
        with self.assertRaisesRegex(ValueError, "Unbacked"):
            solve(art, body - [0.0, 0.0, 0.083])
        job = block()
        row, _ = self.install(job, owner=[1.0, 0.0, 0.0, 0.0])
        self.assertEqual(row["withheld"], "furniture")
        self.assertEqual({why for _, why in row["declined"]}, {"wrong support"})
        self.assertFalse(job["activity"])

    def test_busy_seat_and_visual_obstruction(self):
        job = block()
        job["activity"] = [dict(id="old", slots=[dict(use="seat", point=[0.0, 0.322, 0.0])])]
        row, _ = self.install(job)
        self.assertEqual(row["slots"], 2)
        self.assertEqual(row["declined"], [[0, "occupied seating"]])
        # Overhanging art with no accompanying proxy still vetoes the torso.
        job = block()
        row, _ = self.install(job, stock=paving(-2.0, 0.12, 2.0, 0.45, 0.96))
        self.assertEqual(row["withheld"], "furniture")
        self.assertFalse(job["activity"])

    def test_soles_must_land_at_the_correct_height(self):
        job = block(TEA)
        # Local raised plate below a resting boot but outside the entry.
        row, _ = self.install(job, extra=paving(-1.445, 0.135, -1.40, 0.16, 0.104))
        self.assertEqual(row["slots"], 1)
        self.assertEqual(row["declined"], [[0, "unsupported boot"]])

    def test_edge_meeting_moves_along_the_real_promenade(self):
        job = block()
        floor = [
            *paving(-18.0, -24.0, -0.18),
            *paving(0.18),
            *paving(-0.18, -24.0, 0.18, -1.38),
            *paving(-0.18, -1.34, 0.18),
        ]
        row, plan = self.install(job, floor=floor)
        self.assertEqual(row["slots"], 3)
        self.assertGreater(abs(row["offset"]), 0.34)
        self.assertEqual(job["walks"][3][2:5], [row["offset"], -1.12, 0.0])
        self.network(job, plan)

    def test_turns_use_measured_canopy_and_refuse_an_island(self):
        wall = quad((-3.0, -6.0, 0.0), (3.0, -6.0, 0.0), (3.0, -6.0, 3.0), (-3.0, -6.0, 3.0))
        job = block(y=-17.0)
        job["walks"].append([7, 17, 4.0, -3.0, 0.0, 4.0, -13.0, 0.0])
        job["labels"].append("canopy 2")
        blocked = deepcopy(job)
        row, plan = self.install(job, extra=wall)
        self.assertTrue(row["promenade"])
        self.assertGreater(len(job["walks"][row["walk"]]), 8)
        self.network(job, plan)
        row, _ = self.install(
            blocked,
            extra=quad((-18.0, -6.0, 0.0), (18.0, -6.0, 0.0), (18.0, -6.0, 3.0), (-18.0, -6.0, 3.0)),
        )
        self.assertEqual(row["withheld"], "street")
        self.assertFalse(blocked["activity"])
        self.assertEqual(self.install(block(z=4.0))[0]["withheld"], "street")

    def test_graded_rotated_registration(self):
        job = block()
        pose = (2.0, 1.0, 0.02, 57.0)
        job["placements"][0][1] = pose
        local = np.array([[-2.5, -1.12, 0.0], [0.0, -1.12, 0.012], [2.5, -1.12, 0.0]])
        path = np.round(local @ matrix(pose[3]) + pose[:3], 5)
        job["walks"][2][2:] = path.ravel().tolist()
        (f,) = fronts(job)
        np.testing.assert_allclose(f.centre, path[1], atol=0.00002)
        job["walks"][2][2] += 0.02
        with self.assertRaisesRegex(ValueError, "Unregistered furniture"):
            list(fronts(job))


if __name__ == "__main__":
    unittest.main()
