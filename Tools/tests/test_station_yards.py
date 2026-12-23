"""Export the station balconies and probe their stairs and booked places."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import shapely as s
from Tools.sites.city_gen_v2.districts.station_yards import (
    bearings,
    decks,
    passages,
    places,
)
from Tools.sites.city_gen_v2.districts.station_yards.datum import (
    DOCK,
    LOGGIA,
    QUAY,
    SITES,
)

from Tools.qa.mesh_uv_report import measure
from Tools.sites.city_gen_v2.districts import assembly, station_links
from Tools.sites.city_gen_v2.districts import station_yards as yards
from Tools.sites.city_gen_v2.quarters import renewal, survey
from Tools.sites.city_gen_v2.quarters.publish import read
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.verify.design import sample_floor
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles, matrix
from Tools.sites.city_gen_v2.urban_blocks.verify.layout import Walk
from Tools.sites.city_gen_v2.walkin_survey import read_triangles


def job(site):
    name, group = {
        QUAY: ("street0 / street1", 14),
        DOCK: ("yard bank0-0-aisle2 bank0-0-aisle0", 15),
        LOGGIA: ("entrance 4", 15),
    }[site]
    x, y, z = site.join
    return dict(
        bid=site.block,
        labels=[name],
        walks=[[site.block, group, x, y, z, x, y + 1, z]],
        placements=[],
        activity=[dict(wealth=0.45, seediness=0.22, district="dock", trade="lading")],
    )


class Local(Triangles):
    def __init__(self, site, path):
        x, y, z, yaw = site.origin
        self.index_faces(read_triangles(path.read_bytes()) @ matrix(yaw) + [x, y, z])

    def scene(self, walks):
        return self

    def who(self, face):
        return "balcony"


class StationYards(unittest.TestCase):
    def test_no_partial_extension_beyond_a_cohort(self):
        jobs = [{"bid": 951}]
        self.assertEqual(yards.stage(None, jobs)["placements"], [])
        self.assertEqual(yards.connect({}, jobs), [])
        self.assertEqual(jobs, [{"bid": 951}])

    def test_near_miss_is_not_a_joint(self):
        for site in SITES:
            j = job(site)
            passages.joint(site, j)
            j["walks"][0][4] += 0.001
            with self.assertRaisesRegex(ValueError, "joint"):
                passages.joint(site, j)

    def test_transfer_and_portal_are_active(self):
        source = survey.load()
        doors = read(renewal.ENVELOPES)["envelopes"]
        original = dict(station_links.entrances(source, read(survey.GEOMETRY), doors, set(), set()))
        for site in SITES:
            path = original[site.label]
            self.assertTrue(any(t["arrival"] == path[0].tolist() for t in source["high_line"]["transfers"]))
            door = next(q for q in doors if q["building_id"] == site.station)
            np.testing.assert_array_equal(path[-3], door["door_world_xyz"])

    def test_envelope_includes_noncolliding_art_and_active_services(self):
        class Clear:
            routes = []

            def reserve(self, area):
                return s.GeometryCollection()

        m = kit.studio()
        decks.build(m, QUAY)
        t = Clear()
        bearings.envelope(t, QUAY, m)
        t.routes = [np.array([QUAY.world(-15.0, y, 0.0) for y in (1.0, 3.0, 5.0)])]
        with self.assertRaisesRegex(ValueError, "Moving service"):
            bearings.envelope(t, QUAY, m)
        m.box(-17.0, -5.92, 4.0, 0.4, 0.4, 0.12, m.hull)
        with self.assertRaisesRegex(ValueError, "Outside"):
            bearings.envelope(Clear(), QUAY, m)

    def test_replay_checks_furnished_paths_in_the_final_walk_order(self):
        data = dict(block_part_ids=["fixture"], instances=[[0, 0, 1, 2, 3, 0]])
        job = dict(
            bid=999,
            labels=["existing door5", "visit station spring waiting 0"],
            walks=[
                [999, 15, -2, 0, 0, 2, 0, 0],
                [999, 15, 2, 1, 0, 2, 0, 0],
            ],
        )
        data["walks"] = [None, *job["walks"]]

        def scene(blocked):
            model = kit.studio()
            model.box(0, 0, -0.2, 6, 4, 0.4, model.stone, True)
            if blocked:
                model.box(0, 0, 0.3, 1.3, 0.55, 0.6, model.graphite, True)
            surface = Local.__new__(Local)
            surface.index_faces(np.concatenate(list(model.mesh.triangles().values())))
            return [("existing door5", None)], surface

        with patch.object(yards, "_scene", return_value=scene(False)) as load:
            result = yards.recheck(data, [job], {999: 1})
            self.assertEqual(result, dict(exits=1, branches=1))
            self.assertEqual(load.call_args.args[1], [("fixture", data["instances"][0], "quarter[0]")])
            with self.assertRaisesRegex(ValueError, "Changed station"):
                yards.recheck(data, [job], {999: 0})
        with patch.object(yards, "_scene", return_value=scene(True)):
            with self.assertRaisesRegex(ValueError, "Furnished station access"):
                yards.recheck(data, [job], {999: 1})

    def test_staged_release_surfaces(self):
        jobs = [job(s) for s in SITES]
        with tempfile.TemporaryDirectory() as root:
            work = Path(root)
            library = work / "meridian_works"
            library.mkdir()
            stage = yards.stage(work, jobs)
            self.assertEqual(len(stage["placements"]), 3)
            with self.assertRaisesRegex(ValueError, "already"):
                yards.stage(work, jobs)
            for site, j, row in zip(SITES, jobs, stage["parts"], strict=True):
                self.assertEqual(j["placements"], [[site.part, list(site.origin)]])
                self.assertEqual(row["id"], site.part)
                self.assertGreater(row["triangles"], 7000)
                self.assertLess(row["triangles"], 40000)
                self.assertTrue(0 < row["collision_triangles"] < row["triangles"])
                for metrics in measure(library / (site.part + ".glb")).values():
                    for name in (
                        "missing_uv",
                        "flat_uv",
                        "flat_xyz",
                        "nanite_flat",
                        "half_flat",
                        "nanite_reversed",
                        "half_reversed",
                    ):
                        self.assertFalse(metrics.get(name, 0), (site.key, name))
                surface = Local(site, library / (site.part + "_c.glb"))
                # The last riser steps down onto a pre-existing street.
                # Only test the new treads here. Publication also tests
                # the landing and the whole journey on the assembled city.
                stair = [site.world(*xyz) for xyz in site.stair.down()]
                passages.checked(surface, [Walk(0, 15, np.array(stair[:-2]), None)])
                route = np.unique(
                    [site.world(*v.joint, site.stair.top + 0.006) for v in places.VENUES[site]], axis=0
                )
                seen = 0
                for walks, names, place in places.plan(site, j, route):
                    self.assertTrue(names[0].startswith("visit "))
                    self.assertEqual(place["walk"], walks[0].index)
                    passages.checked(surface, walks)
                    for w, slot in zip(walks, place["slots"], strict=True):
                        seen += 1
                        np.testing.assert_array_equal(w.points[0], slot["approach"])
                        self.assertIn(w.points[-1].tolist(), route.tolist())
                        if slot["use"] == "seat":
                            p = np.array(slot["point"]) + [0.0, 0.0, slot["seat_height"]]
                            heights, _, _ = sample_floor(surface, np.stack((p, p)))
                            self.assertAlmostEqual(heights[0], p[2], places=4)
                self.assertEqual(seen, 2 if site is DOCK else 4)
            # Each repeat publication starts with a clean kit.
            kit_doc = dict(assemblies=jobs, parts=stage["parts"], placements=stage["placements"])
            assembly.remove_crossings(kit_doc)
            self.assertEqual(kit_doc["placements"], [])
            self.assertEqual(kit_doc["parts"], [])
            self.assertTrue(all(not j["placements"] for j in jobs))


if __name__ == "__main__":
    unittest.main()
