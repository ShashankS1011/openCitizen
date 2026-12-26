"""Triangle clearance at skew faces of the original viaducts."""

import unittest

import numpy as np

from Tools.sites.city_gen_v2.districts.bridges.bridge_stock import crosses


class BridgeStocks(unittest.TestCase):
    def test_separations(self):
        t = np.array(
            [
                # One projected wall overhangs both sides of the northeast corner.
                [[3.0, 0.0, -0.4], [0.0, 3.0, -0.1], [0.0, 3.0, 0.8]],
                [[3.0, 0.0, -0.4], [0.0, 3.0, -0.1], [0.0, 2.01, 0.8]],
                # Wall intersects at the corner only. Preserve closed clearance.
                [[2.0, 0.0, -0.5], [0.0, 2.0, -0.5], [0.0, 2.0, 0.5]],
                # A big floor with all vertices outside.
                [[-7.0, -3.0, 0.4], [6.0, -3.0, 0.4], [2.0, 7.0, 0.4]],
                # All three independent AABBs overlap but the inclined roof misses.
                [[4.0, 0.1, 0.1], [0.1, 4.0, 0.1], [0.1, 0.1, 4.0]],
                [[-9.0, 0.0, 0.0], [-3.0, 0.0, 0.0], [-6.0, 8.0, 2.0]],
                [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]],
            ]
        )
        for order in (t, t[:, ::-1], t[:, [1, 2, 0]]):
            self.assertEqual(
                crosses(order, [-1] * 3, [1] * 3).tolist(),
                [False, False, True, True, False, False, True],
            )

    def test_no_candidates(self):
        self.assertEqual(crosses(np.ones((0, 3, 3)), [1] * 3, [4] * 3).size, 0)
        self.assertFalse(crosses(np.zeros((5, 3, 3)), [1] * 3, [4] * 3).any())
