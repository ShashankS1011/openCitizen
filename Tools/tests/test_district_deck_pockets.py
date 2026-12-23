"""Independent tests of per-deck social spaces and measured approach branches."""

from copy import deepcopy
from math import dist
from unittest import TestCase
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import deck_pockets, podia
from Tools.sites.city_gen_v2.urban_blocks.plans import Axis
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles


class Terrace(Triangles):
    """Plate on level two, with an optional physical seam not in the nominal deck."""

    def __init__(self, shift=0.0):
        panel = np.asarray([[0.0, 0.0, 0.0], [32.0, 0.0, 0.0], [32.0, 24.0, 0.0], [0.0, 24.0, 0.0]])
        deck = panel[[[0, 1, 2], [2, 3, 0]]]
        self.files = {"ub49_lot9_walk": deck}
        self.assets = self
        self.tree = s.STRtree([s.box(0.0, 0.0, 32.0, 24.0)])
        self.bottom = np.array([6.0])
        self.top = np.array([7.0])
        self.index_faces(deck + [0.0, 0.0, 7.0 - shift])
        self.job = dict(
            bid=9,
            placements=[["ub49_lot9_walk", [0.0, 0.0, 7.0, 0.0]]],
            walks=[[9, 14, 2.0, 10.0, 7.0, 30.0, 10.0, 7.0]],
            labels=["gallery return 0"],
        )
        self.heads = [[2.0, 10.0, 7.0], [30.0, 10.0, 7.0]]
        self.record = dict(bid=9, pair=0, top=self.heads, occupied=0.0, points=self.heads)

    def proxy(self, path):
        return path

    def changed(self):
        return ()

    def scene(self, walks):
        return self

    def who(self, index):
        return "deck"


def fit(d, *, uses=(), **options):
    with (
        patch.object(podia, "scene", return_value=d),
        patch.object(deck_pockets, "_uses", return_value=uses),
    ):
        return deck_pockets.fit({}, [d.job], [d.record], **options)


class DeckPockets(TestCase):
    def test_fittings_are_parallel_visible_and_clear_of_the_signed_return(self):
        deck = Terrace()
        old = deepcopy(deck.job)
        pads = fit(deck)
        self.assertEqual(len(pads), 2)
        self.assertEqual(deck.job, old)
        self.assertEqual(pads, fit(deck, sizes=tuple(reversed(deck_pockets.SIZES))))
        footprints = []
        for item in pads:
            x, y, z, angle = item["pose"]
            axis = Axis(x, y, angle)
            w, d = item["width"] / 2, item["depth"] / 2
            placement = axis.box(-w, -d, w, d)
            footprints.append(placement)
            self.assertGreater(placement.distance(s.LineString(deck.heads)), 1.2)
            self.assertEqual(len(item["bearings"]), 7)
            for foot in item["bearings"]:
                self.assertEqual(foot[2], z)
                self.assertTrue(placement.covers(s.Point(foot[:2])))
            self.assertEqual(item["focus"], "outlook")
            walk, k = item["knot"]
            self.assertEqual(item["approach"][0], deck.job["walks"][walk][2 + 3 * k : 5 + 3 * k])
            self.assertLess(dist(item["approach"][-1][:2], axis.xy(0.0, -d - 1.21)), 0.00001)
        self.assertGreater(footprints[0].distance(footprints[1]), 1.6)
        self.assertAlmostEqual((pads[1]["pose"][3] - pads[0]["pose"][3]) % 180.0, 0.0)
        for item in pads:
            lane = s.LineString(item["approach"]).buffer(0.57)
            self.assertTrue(all(lane.disjoint(footprint) for footprint in footprints))

    def test_the_same_route_one_level_lower_may_pass_beneath(self):
        d = Terrace()

        def group(z):
            return [("transit", [[16.0, 12.0, z]], 25.0, 1.0, 2.25, 25.0)]

        self.assertEqual(fit(d, uses=group(7.0)), [])
        self.assertEqual(len(fit(d, uses=group(1.0), limit=1, sizes=[(5.4, 2.4)])), 1)

    def test_declared_support_is_not_evidence_of_a_real_floor_at_that_height(self):
        d = Terrace(shift=0.024)
        self.assertEqual(fit(d, limit=1, sizes=[(14.0, 4.0)]), [])

    def test_does_not_plan_over_existing_tenancies(self):
        d = Terrace()
        d.record["occupied"] = 58.0
        self.assertEqual(fit(d), [])
        with self.assertRaisesRegex(ValueError, "Invalid gallery"):
            fit(d, height=float("nan"))
