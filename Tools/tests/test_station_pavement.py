"""An upper road beside a terrace does not open onto the terrace floor."""

import json
import unittest
from types import SimpleNamespace

import numpy as np

from Tools.sites.city_gen_v2.districts import station_pavement as sp
from Tools.sites.city_gen_v2.quarters import renewal, survey


class StationPavement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.city = survey.load()
        cls.world = json.loads(survey.GEOMETRY.read_bytes())
        cls.doors = json.loads(renewal.ENVELOPES.read_bytes())["envelopes"]

    def test_existing_same_side_path_from_midtown_aisle(self):
        entrance = sp._station(self.city, self.world, self.doors, set())
        gate = np.asarray([[-1026.56, 517.05, 25.133], [-1024.0, 517.05, 24.0]])
        points = sp._guides(self.world, entrance, gate)
        np.testing.assert_array_equal(gate[0], points[-1])
        np.testing.assert_allclose(points[1], [-1035.748, 557.111, 27.33], atol=0.001)
        # This section runs along the outside of the civic bench.
        np.testing.assert_allclose(points[-4:-1, 0], -1026.96, atol=0.001)
        self.assertGreater(points[0, 2] - points[-1, 2], 2.0)

    def test_no_replacement_for_a_retired_station(self):
        with self.assertRaisesRegex(ValueError, "aisle"):
            sp._station(self.city, self.world, self.doors, set(range(len(self.city["instances"]))))

    def test_footway_cannot_use_a_shorter_zebra(self):
        a, b, c, d = (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (2.0, 0.0, 0.0), (0.0, 4.0, 0.0)
        road = SimpleNamespace(links={a: {b: 1.0, d: 4.0}, b: {c: 1.0}, d: {c: 4.5}}, zebra={b})
        np.testing.assert_array_equal(sp._same_side(road, a, c), [a, d, c])
        road.links[d] = {}
        with self.assertRaisesRegex(ValueError, "same-side"):
            sp._same_side(road, a, c)

    def test_a_batch_without_the_receiver_does_not_touch_the_graph(self):
        job = dict(bid=7)
        sp.connect({}, [job])
        self.assertEqual(job, dict(bid=7))
