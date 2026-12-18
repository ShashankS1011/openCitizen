"""Real and synthetic regressions for the Meridian terrace collision checks."""

from __future__ import annotations

import unittest
from types import SimpleNamespace

import numpy as np
import shapely as s

from ..sites.city_gen_v2.quarters import network, terrain
from ..sites.city_gen_v2.quarters import terrain_audit as audit
from ..sites.city_gen_v2.quarters.plan import Axis, Parcel


def plate(x0, x1, y0, y1, z):
    return np.asarray(
        [[(x0, y0, z), (x1, y0, z), (x1, y1, z)], [(x0, y0, z), (x1, y1, z), (x0, y1, z)]], dtype=float
    )


def wall(x, y0, y1, base, top):
    return np.asarray(
        [[(x, y0, base), (x, y1, base), (x, y1, top)], [(x, y0, base), (x, y1, top), (x, y0, top)]],
        dtype=float,
    )


class QuarterTerrain(unittest.TestCase):
    def test_clipped_slopes_walls_and_flat_coping(self):
        ramp = np.array([[[0.0, 0.0, 0.0], [10.0, 0.0, 10.0], [10.0, 2.0, 10.0]]])
        cut = s.union_all(terrain.section(ramp, 2.0, 4.0))
        np.testing.assert_allclose(cut.bounds, (2.0, 0.0, 4.0, 0.8))
        self.assertFalse(cut.intersects(s.Point(9.0, 1.0)))
        side = s.union_all(terrain.section(wall(8.0, -1.0, 1.0, 0.0, 10.0), 2.0, 4.0))
        self.assertAlmostEqual(side.length, 2.0)
        self.assertEqual(len(terrain.section(wall(8.0, -1.0, 1.0, -1.0, 0.0), 0.098, 2.0)), 0)
        level = s.union_all(terrain.section(plate(0.0, 1.0, 2.0, 5.0, 0.1), 0.098, 0.21))
        self.assertAlmostEqual(level.area, 3.0)

    def test_oblique_retaining_wall(self):
        # Block 293, sloping arterial above a terrace. The top is high
        # overhead. Its long vertical skirt must survive the projection.
        a = [2172.11546, 2479.95230, 63.32642]
        b = [2085.27644, 2504.20261, 57.77761]
        t = np.array([[a, b, [*b[:2], b[2] - 3.5]], [a, [*b[:2], b[2] - 3.5], [*a[:2], a[2] - 3.5]]])
        grade = terrain.Grade(t, 57.64, s.box(2091.0, 2485.0, 2132.0, 2505.0))
        path = s.LineString([(2124.2183, 2494.6057), (2123.7053, 2492.7659)])
        self.assertGreater(grade.high.intersection(path).length, 1.0)

    def test_exterior_end_and_side_walk(self):
        lot = s.box(-20.0, -20.0, 20.0, 20.0)
        a = Parcel(
            1,
            "close",
            Axis(0.0, 0.0, 0.0),
            0.0,
            16.0,
            10.0,
            8.0,
            kind="passage",
            through=True,
            route=((-8.0, 0.0), (8.0, 0.0)),
        )
        (path,) = terrain.leads(a)
        self.assertEqual(path[0], 1)
        np.testing.assert_allclose(path[1], [[-9.015, 0.0], [9.015, 0.0]], atol=1.0e-8)
        # Tangent to the fixed sweep at the end of a lane. A low, ordinary
        # kerb remains crossable elsewhere in the public path search.
        entrance = terrain.Grade(plate(8.796, 9.15, -0.39, 0.39, 0.1), 0.0, lot)
        self.assertFalse(entrance.body.intersects(a.shape))
        self.assertFalse(entrance.permits(a))
        self.assertTrue(entrance.high.is_empty)
        side = terrain.Grade(plate(-0.41, 0.38, 5.932, 6.22, 0.23), 0.0, lot)
        self.assertTrue(side.permits(a))
        a.key = "bazaar"
        self.assertFalse(side.permits(a))
        front, bazaar = terrain.leads(a)
        self.assertEqual(bazaar[0], 7)
        np.testing.assert_allclose(bazaar[1], [[0.0, -6.04], [0.0, 6.04]])

    def test_missing_approach_rejected(self):
        invalid = Parcel(5, "turn", Axis(0.0, 0.0, 0.0), 0.0, 20.0, 11.0, 9.0, kind="passage")
        with self.assertRaisesRegex(ValueError, "Missing public route"):
            list(terrain.leads(invalid))

    def test_raised_alley(self):
        # The old blanket 27.5 cm setback let the row of court doors
        # approach within 29.7 cm of the wall of a stepped lane.
        face = wall(2.297, -3.0, 3.0, -0.43, 0.858)
        grade = terrain.Grade(face, 0.0, s.box(-40.0, -40.0, 40.0, 40.0))

        def court(offset):
            return Parcel(1, "room", Axis(offset, 0.0, 0.0), 0.0, 4.0, 4.0, 12.0, kind="court")

        self.assertFalse(grade.permits(court(0.0)))
        self.assertTrue(grade.permits(court(-0.48)))
        self.assertFalse(grade.high.is_empty)
        report = {"walks": [[1, 2, 2.0, -1.0, 0.04, 2.0, 1.0, 0.04]]}
        (hit,) = audit.check(report, [("side", face)])
        self.assertEqual(hit.kind, "blocked")
        self.assertAlmostEqual(hit.distance, 0.297, places=6)
        with self.assertRaisesRegex(ValueError, "terrain conflicts"):
            audit.preflight(report, [("side", face)])
        audit.preflight(report, [("side", face + [0.18, 0.0, 0.0])])

    def test_terrace_stair_seed(self):
        # A higher tread behind the start of the landing at #689 lies
        # in the wide planning envelope. It does not cut the public floor.
        class Overhead:
            def shapes(self, *args, **kwargs):
                return np.array([], object)

        deck = s.box(-0.91, -4.0, 14.0, 4.0)
        block = dict(z=0.0, poly=list(deck.exterior.coords)[:4], tris=[(0, 1, 2), (2, 3, 0)])

        def floor(obstruction):
            landing = terrain.Ground([deck], [block], [("step", obstruction)])
            site = SimpleNamespace(poly=[deck], blocks=[block], overhead=Overhead(), terrain=landing)
            probe = network.Access(site, 0, [(0.0, 0.0, 1.0, 0.0)])
            probe.test([])
            return probe

        tread = floor(plate(-0.838, -0.386, -1.125, 1.125, 0.304))
        self.assertTrue(tread.seeds)
        self.assertFalse(tread.open.covers(s.Point(0.0, 0.0)))
        blocked = floor(plate(-0.838, 1.42, -1.125, 1.125, 0.304))
        self.assertFalse(blocked.seeds)

    def test_counter_floor_samples_and_grade_break(self):
        route = [[7, 4, 0.0, 0.0, 0.04, 1.8, 0.0, 0.04]]
        tray = plate(1.76, 1.91, -0.1, 0.1, 0.25)
        (caught,) = audit.check({"walks": route, "counters": [[0, "nl41_garden"]]}, [("platform", tray)])
        self.assertEqual(caught.kind, "high")
        self.assertEqual(caught.sample, 2)
        self.assertAlmostEqual(caught.distance, 0.21)
        _, base, casts = audit.paths(
            [[1, 6, 0.0, 0.0, 0.04, 1.0, 0.0, 0.04, 2.0, 0.0, 0.62, 3.0, 0.0, 0.62]], []
        )
        np.testing.assert_allclose(casts[:-1, 1], casts[1:, 0])
        self.assertGreater(casts[1, 0, 2], base[1, 0, 2])
        with self.assertRaises(ValueError):
            audit.paths([[1, 6, 0.0, 0.0, 0.04, 0.0, 0.0, 0.04]], [])

    def test_actual_38d_stops(self):
        # Reproduce examples from the failed survey, independent of the
        # current city layout. Includes the replacement Tern House host.
        rows = [
            [88, 1, 943.7498, 811.9173, 12.18, 969.7798, 811.9173, 12.18],
            [114, 2, 1529.5339, 962.2598, 26.18, 1530.4224, 958.0797, 26.18],
            [293, 2, 2091.29, 2506.2566, 57.68, 2090.1423, 2502.1401, 57.68],
            [782, 7, 518.2085, 548.4336, 7.18, 505.9285, 548.4336, 7.18],
            [955, 1, 1905.8563, 587.8622, 20.18, 1902.1076, 605.4982, 20.18],
            [
                1073,
                1,
                2793.949,
                410.9626,
                9.18,
                2790.8272,
                425.6495,
                9.18,
                2786.5233,
                424.7347,
                9.18,
                2783.4015,
                439.4216,
                9.18,
            ],
        ]
        hits = audit.inspect({"walks": rows})
        self.assertEqual({h.block for h in hits if h.kind == "tangent"}, {88, 782})
        self.assertEqual({h.block for h in hits if h.kind == "blocked"}, {114, 293, 955, 1073})
        self.assertEqual({h.host for h in hits if h.block == 782}, {"th01_pier"})
        gaps = {h.block: round(h.distance, 3) for h in hits if h.kind == "high"}
        self.assertEqual(gaps, {293: 0.272, 955: 0.220, 1073: 0.302})


if __name__ == "__main__":
    unittest.main()
