"""Upper-floor load paths, working clearances and exact signed joins."""

from copy import deepcopy
from unittest import TestCase

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import high_streets as high
from Tools.sites.city_gen_v2.districts.high_streets import routes, structure, survey
from Tools.sites.city_gen_v2.quarters.renewal_space import Corridors
from Tools.sites.city_gen_v2.urban_blocks.plans import Axis
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles
from Tools.sites.city_gen_v2.districts import aisle_clearance


class Fitting(TestCase):
    def test_load_and_swept_arrivals(self):
        for span in survey.PROFILES:
            with self.subTest(name=span.name):
                keys = routes.studios(span, dict(bid=1, placements=[]), "east_foundry")
                town = span.day(keys)
                self.assertFalse(town.validate())
                plate = town.floor(1).plate
                for post in span.pillars:
                    self.assertTrue(plate.covers(s.Point(post).buffer(0.40)))
                for stair in town.stairs:
                    self.assertTrue(plate.covers(stair.landing(True)))
                    self.assertLess(plate.intersection(stair.site).area, 1.0e-8)
                walk = next(path for g, label, path in structure.track(span, keys) if label == "upper")
                self.assertTrue(plate.covers(s.LineString(np.array(walk)[:, :2]).buffer(0.34)))
                self.assertEqual(len(set(keys)), 2)

    def test_oblique_coordinates_preserve_corners_and_holes(self):
        poses = [Axis(1526.37, -888.31, a) for a in (-180.0, 102.0, 12.0, 0.0)]
        feet = survey.PROFILES[0].lower
        for actual, pose in zip(survey._move(poses, feet), poses):
            self.assertLess(s.hausdorff_distance(actual, pose.global_geometry(feet)), 1.0e-10)

    def fit(self, use):
        deck = s.box(-10, -7.4, 10, 7.4)
        visible = tuple(q for q in survey.PROFILES if q.twin and q.west <= 6)
        knots = ((-8.2, -4.65, 12.0), (8.2, 4.65, 12.0))
        return list(
            survey.locations(
                deck, s.Polygon(), Axis(0.0, 0.0, 0.0), 12.0, Corridors(use), knots, visible
            )
        )

    def test_rail_allows_low_studios_but_blocks_taller_roofs(self):
        def rail(z):
            return [("rail", [[-15.0, 0.0, z], [15.0, 0.0, z]], 7.90, 3.20, 6.2, 7.90)]

        self.assertEqual({p.span.west for p in self.fit([])}, {4, 6})
        self.assertEqual({p.span.west for p in self.fit(rail(25.75))}, {4})
        self.assertEqual(self.fit(rail(21.0)), [])

    def test_public_path_can_continue_below_but_never_through_a_flight(self):
        def path(y):
            return [("public", [[-12.0, y, 12.0], [12.0, y, 12.0]], 0.57, 0.20, 2.25, 0.68)]

        self.assertTrue(self.fit(path(0.0)))
        self.assertFalse(self.fit(path(4.65)))

    def test_steel_kit_supports_the_open_walk(self):
        for span in (survey.PROFILES[0], survey.PROFILES[-1]):
            keys = routes.studios(span, dict(bid=16, placements=[]), "east_foundry")
            module = structure.module(span, keys)
            terrain = Triangles()
            terrain.index_faces(
                np.concatenate([tri for (_, solid), tri in module.mesh.triangles().items() if solid])
            )
            points = next(path for _, label, path in structure.track(span, keys) if label == "upper")
            self.assertEqual(aisle_clearance.supported(terrain, np.asarray(points)), "")


def plan():
    module = structure.Span(4, 4)
    a, b = (-8.0, -4.65, 3.0), (8.0, 4.65, 3.0)
    base = dict(
        bid=5,
        walks=[[5, 14, *a, *b], [5, 4, -2.0, 0.0, 3.0, -2.0, 1.0, 3.0]],
        placements=[],
        labels=["old", "tn50_oven at counter"],
        counters=[[1, "tn50_oven"]],
        activity=[dict(id="5/test", walk=0)],
    )
    candidate = survey.Candidate(Axis(0.0, 0.0, 0.0), module, 0.0, (a, b))
    points = [np.round([anchor, (*toe, 3.0)], 5) for anchor, (toe, _) in zip((a, b), module.outside)]
    record = routes._receipt(
        5, base, dict(pair=0), candidate, 3.0, ("tn50_apothecary", "tn50_chart"), [], points
    )
    return base, dict(bid=5, floors=2, stairs=2, shops=3), record


class Registration(TestCase):
    def test_addition_preserves_existing_references(self):
        job, stats, row = plan()
        # Exercise a separate append before integration, shifting the first
        # walk but leaving stair contacts and the original counter intact.
        job["walks"].append([5, 14, 8.0, 4.65, 3.0, 9.0, 4.65, 3.0])
        job["labels"].append("bench")
        old = deepcopy(job)
        result = high.append([job], [stats], dict(records=[row]))
        self.assertEqual(result, row["placements"])
        self.assertEqual((stats["floors"], stats["stairs"], stats["shops"]), (3, 4, 5))
        for key in ("walks", "labels", "counters", "activity"):
            self.assertEqual(job[key][: len(old[key])], old[key])
        self.assertEqual(len(job["counters"]), 3)
        for i, key in job["counters"][1:]:
            self.assertEqual(job["walks"][i][1], 4)
            self.assertEqual(job["labels"][i], key + " at counter")
        with self.assertRaisesRegex(ValueError, "Repeated"):
            high.append([job], [stats], dict(records=[row]))

    def test_moved_entrance_is_rejected_before_registration(self):
        job, stats, row = plan()
        job["walks"][0][2] += 0.001
        with self.assertRaisesRegex(ValueError, "join"):
            high.append([job], [stats], dict(records=[row]))
        self.assertEqual(len(job["walks"]), 2)

    def test_broken_public_private_join_is_rejected(self):
        job, stats, row = plan()
        next(p for p in row["walks"] if p[1] == 16)[2] += 0.001
        with self.assertRaisesRegex(ValueError, "Orphaned"):
            high.append([job], [stats], dict(records=[row]))

    def test_bad_riser_is_rejected(self):
        job, stats, row = plan()
        row["walks"][2][7] += 1.0
        with self.assertRaisesRegex(ValueError, "grade"):
            high.append([job], [stats], dict(records=[row]))
