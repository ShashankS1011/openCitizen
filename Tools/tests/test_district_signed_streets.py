"""A city street connection survives the signed district graph independently of old live nodes."""

import unittest
from unittest.mock import patch

import numpy as np

from Tools.sites.city_gen_v2.districts.legacy_links import frontage, live


class DistrictStreets(unittest.TestCase):
    def setUp(self):
        self.a = (20.0, 12.0, 0.0)
        self.b = (22.0, 12.0, 0.0)
        self.c = (22.0, 16.0, 0.0)
        self.d = (4.0, 18.0, 2.0)
        self.gates = {
            (9, 0): np.asarray([self.a, self.b]),
            (10, 0): np.asarray([self.d, self.c]),
        }
        self.blocks = [
            dict(bid=9, routes=[["gate", 0, [self.a, self.b]]]),
            dict(
                bid=10,
                routes=[["gate", 0, [self.d, self.c]], ["lane", 1, [self.c, self.b]]],
            ),
        ]
        self.core = (35.0, 12.0, 1.0)

    def test_live_portal_does_not_close_a_district_gap(self):
        public = live.seed(self.blocks, [], {self.a}, {self.core})
        self.assertTrue(public.rooted(self.a))
        signed = live.seed(self.blocks, [], set(), {self.core})
        self.assertEqual(set(frontage._unconnected(self.gates, signed)), {9, 10})
        half = live.seed(
            self.blocks, [dict(points=[self.a, (35.0, 12.0, 0.99)])], set(), {self.core}
        )
        self.assertFalse(half.rooted(self.a))
        reached = live.seed(
            self.blocks, [dict(points=[self.a, self.core])], set(), {self.core}
        )
        self.assertFalse(frontage._unconnected(self.gates, reached))

    def test_street_proposal_does_not_destroy_existing_anchors(self):
        old = dict(a=[9, 0], b=[10, 0], points=[self.a, self.d])
        extra = dict(a=[9, 0], b=[-1, 0], points=[self.a, self.core])
        plan = dict(version=1, input="ok", blocks=self.blocks, streets=[old])
        with (
            patch.object(frontage.verify, "addresses", return_value="ok"),
            patch.object(frontage.streets, "registered", return_value={}),
            patch.object(frontage.live, "quarter_nodes", return_value={self.core}),
            patch.object(frontage, "Geometry") as world,
            patch.object(frontage, "_phase", return_value=[(9, extra)]) as phase,
        ):
            fit = frontage.unite({}, plan, folders=())
            self.assertEqual(fit["streets"], [old, extra])
            self.assertEqual(plan["streets"], [old])
            self.assertFalse(fit["connections"]["off_network"])
            self.assertEqual(phase.call_args.args[5], ())
            self.assertEqual(phase.call_args.kwargs["max_attempts"], 16)
            world.return_value.check.assert_called_once_with()
            again = frontage.unite({}, fit, folders=())
            self.assertEqual(again["streets"], fit["streets"])
            phase.assert_called_once()
            with self.assertRaises(ValueError):
                frontage.unite({}, dict(plan, input="changed"), folders=())
