"""Guard the three surveyed Skyport thresholds and their exact street attachments."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import skyport, walkways
from Tools.sites.city_gen_v2.districts.skyport import routes, thresholds, frontage
from Tools.sites.city_gen_v2.districts.skyport.access import BLOCK, CROSS_AISLE, HOST
from Tools.sites.city_gen_v2.quarters import survey
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles
from Tools.sites.city_gen_v2.urban_blocks.verify.layout import Walk
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import contact
from Tools.sites.city_gen_v2.walkin_survey import read_triangles


def parcel():
    # Real apron street segment from the lot, including the knot that meets
    # the western exit within six centimetres. The other two need splits.
    street = [BLOCK, 15, 1622.43280, 812.15943, 23.366, 1491.52780, 784.38763, 23.366]
    return dict(bid=BLOCK, placements=[], removed=[], walks=[street], labels=["shop shop4 street0.2"])


class SkyportExits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = survey.load()

    def test_empty_batch_needs_no_city_or_meshes(self):
        jobs = [{"bid": 678}]
        with patch.object(survey, "load", side_effect=AssertionError):
            self.assertIsNone(skyport.access(jobs))
            self.assertEqual(skyport.stage(None, jobs), dict(jobs=jobs, parts=[], placements=[]))
            self.assertEqual(skyport.connect({}, jobs), [])

    def test_protected_passenger_clearance_in_both_frames(self):
        frame = skyport.access([parcel()], source=self.source)
        self.assertEqual([e.name for e in frame.exits], ["Skyport West", "Skyport Central", "Skyport East"])
        exclusion = frame.site_clear
        for e in frame.exits:
            record = self.source["pads"][e.index]
            self.assertEqual(e.ramp_foot, tuple(record["ramp_foot"]))
            self.assertTrue(exclusion.contains(s.Point(e.centre[:2])))
            self.assertTrue(exclusion.contains(s.Point(e.tie[:2])))
            self.assertTrue(frame.pads.contains(s.Point(e.x, 1.99)))
            self.assertTrue(frame.passengers.contains(s.Point(e.x + 2.24, 12.0)))
            self.assertFalse(frame.clear.covers(s.Point(e.x + 3.0, 12.0)))
            self.assertAlmostEqual(frame.local(e.tie)[2], -0.164, places=5)
        self.assertTrue(frame.passengers.contains(s.Point(29.0, CROSS_AISLE + 2.2)))
        self.assertTrue(frame.streets.contains(s.Point(72.0, 37.0)))
        self.assertFalse(frame.clear.contains(s.Point(27.0, 15.0)))

    def test_refuse_a_shifted_ramp_a_retired_apron_or_an_ambiguous_street(self):
        pads = deepcopy(self.source["pads"])
        pads[-1]["ramp_foot"][2] += 0.05
        with self.assertRaisesRegex(ValueError, "departure geometry"):
            skyport.access([parcel()], source=dict(self.source, pads=pads, landing_pads=pads))
        (host,) = [
            i for i, r in enumerate(self.source["instances"]) if self.source["block_part_ids"][r[0]] == HOST
        ]
        with self.assertRaisesRegex(ValueError, "retired"):
            skyport.access([dict(parcel(), removed=[host])], source=self.source)
        j = parcel()
        for row in ("labels", "walks"):
            j[row] *= 2
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            skyport.access([j], source=self.source)
        j = parcel()
        j["walks"][0][-1] += 4.0
        with self.assertRaisesRegex(ValueError, "through street"):
            skyport.access([j], source=self.source)

    def test_public_frontage_survives_lease_changes_and_junction_splits(self):
        # A historical shop approach still happens to skirt the apron.
        # Only the reserved street can receive the new passenger routes.
        j = parcel()
        f = skyport.access([j], source=self.source)
        path = [(*f.world(x, 37.62, -.164),) for x in (82., 70., 37., -23., -74., -78.)]
        j["labels"].append(frontage.FRONT)
        for direction in (path, path[::-1]):
            j["walks"][1:] = [[BLOCK, 15, *np.ravel(direction).tolist()]]
            ready = skyport.access([j], source=self.source)
            self.assertEqual({e.street for e in ready.exits}, {1})
            self.assertEqual(len({e.step for e in ready.exits}), 3)
            for e in ready.exits:
                u, v, h = ready.local(e.tie)
                np.testing.assert_allclose([u,v,h], [e.x,37.62,-.164], atol=1.e-5)
        j['walks'][1][10] += 2.
        with self.assertRaisesRegex(ValueError, 'through street'):
            skyport.access([j], source=self.source)

    def test_street_exists_before_any_shop_is_placed(self):
        from Tools.sites.city_gen_v2.districts.promenade import Street
        f = skyport.access([parcel()], source=self.source)
        site = SimpleNamespace(bid=BLOCK, axis=f.axis)
        goals = {'gate0':(-48.,45.), 'street0.1':(-77.,44.)}
        street = Street(s.box(-91.,37.,90.,47.),goals,[],{'gate0':goals['gate0']},{})
        frontage_plan = frontage.arrange(site,street,source=self.source)
        self.assertTrue(frontage_plan.verify([]))
        self.assertEqual(len(frontage_plan.links),3)
        self.assertEqual(len(street.links),0)
        self.assertEqual({q.finish for q in frontage_plan.links[1:]},set(goals))
        primary = frontage_plan.links[0]
        for exit_ in f.exits:
            self.assertLess(primary.line.distance(s.Point(exit_.x,37.62)),1.e-4)
        for branch in frontage_plan.links[1:]:
            self.assertIn(branch.path[0], primary.path)
        street.region = street.region.difference(s.box(-2.,36.,2.,40.))
        with self.assertRaisesRegex(ValueError,'outside surveyed'):
            frontage.arrange(site,street,source=self.source)

    def test_actual_street_knots_and_cross_aisle(self):
        j = parcel()
        frame = skyport.access([j], source=self.source)
        pts = j["walks"][0]
        paths = {0: [tuple(pts[2:5]), tuple(pts[5:8])]}
        aisle = []
        for i, e in enumerate(frame.exits, 1):
            aisle.append(tuple(routes._point(frame, e.x, CROSS_AISLE, 0.086)))
            paths[i] = [e.ramp_foot, aisle[-1], e.tie]
        paths[4] = aisle
        self.assertEqual(paths[1][-1], paths[0][-1])
        self.assertEqual(walkways._junctions(paths, set(paths), paths[0][0]), [[0, 0, 3], [0, 0, 2]])

    def test_real_export_solid_treads_and_single_protected_stage(self):
        jobs = [parcel(), dict(bid=693, placements=[])]
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            folder = work / "meridian_works"
            folder.mkdir()
            staged = thresholds.stage(work, jobs)
            self.assertFalse(jobs[0]["placements"])
            self.assertIs(jobs[1], staged["jobs"][1])
            self.assertEqual(len(staged["placements"]), 6)
            self.assertEqual(len(staged["parts"]), 2)
            frame = skyport.access(jobs, source=self.source)
            for _, pose in staged["placements"]:
                point = s.Point(frame.local(pose)[:2])
                self.assertFalse(frame.pads.intersects(point))
                self.assertTrue(frame.passengers.contains(point))
            for key, _, top, low in thresholds.PROFILES:
                visible = read_triangles((folder / (key + ".glb")).read_bytes())
                solid = read_triangles((folder / (key + "_c.glb")).read_bytes())
                self.assertGreater(len(visible), len(solid))
                self.assertEqual(len(solid), 28)
                collision = Triangles()
                collision.index_faces(solid)
                self.assertLess((top - low) / thresholds.RUN, 0.25)
                for x in (-1.89, 0.0, 1.89):
                    tread = np.array(
                        [[x, -0.14, top], [x, 0.0, top], [x, thresholds.RUN, low], [x, 0.7, low]]
                    )
                    self.assertTrue(np.allclose(contact(collision, tread), 0.0, atol=1e-6))
                    self.assertFalse(list(routes.floor_gaps(collision, tread)))
                    if x == 0.0:
                        routes._check(collision, [Walk(0, 15, tread, None)])
            with self.assertRaisesRegex(ValueError, "already staged"):
                thresholds.stage(work, staged["jobs"])
            with self.assertRaisesRegex(ValueError, "assembled"):
                skyport.connect(dict(instances=[], block_part_ids=[]), staged["jobs"])
            staged["jobs"][0]["placements"][0][1][0] += 0.01
            with self.assertRaisesRegex(ValueError, "shifted"):
                skyport.connect({}, staged["jobs"])

    def test_millimetre_floor_loss_and_body_obstruction_are_independent(self):
        def slab(a, b):
            return [[[-1, a, 0], [1, a, 0], [1, b, 0]], [[-1, a, 0], [1, b, 0], [-1, b, 0]]]

        scene = Triangles()
        scene.who = lambda face: "luggage"
        scene.index_faces(slab(0.0, 0.472) + slab(0.476, 1.0))
        line = [Walk(0, 15, np.array([[0.0, 0.0, 0.0], [0.0, 1.0, 0.0]]), None)]
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            routes._check(scene, line)
        scene.index_faces(slab(0.0, 1.0) + [[[-1, 0.5, 0.8], [1, 0.5, 0.8], [0, 0.5, 1.4]]])
        with self.assertRaisesRegex(ValueError, "Blocked"):
            routes._check(scene, line)


if __name__ == "__main__":
    unittest.main()
