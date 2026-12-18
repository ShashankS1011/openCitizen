"""Independent narrow-phase and false-positive controls for the aisle survey."""

from __future__ import annotations

from pathlib import Path
import unittest

import numpy as np
from scipy.optimize import minimize

from .. import Scene, Trace, design
from ..geometry import separation
from ..scene import Host, Part


def quad(a, b, c, d):
    return [[a, b, c], [a, c, d]]


def floor(x0, x1, z0=0.0, z1=0.0):
    return quad((x0, -2.0, z0), (x1, -2.0, z1), (x1, 2.0, z1), (x0, 2.0, z0))


def scene(features):
    """One locally transformed host. Deliberately bypass GLB and project lookups."""
    target = Scene.__new__(Scene)
    target.index_faces(features)
    target.ix = np.zeros(len(features), int)
    target.host = [Host(Part("proxy", "room", (0.0, 0.0, 0.0, 0.0), "structure"), Path("."))]
    target.visual_only = []
    return target


def survey(geometry, route=((-1.0, 0.0, 0.0), (1.0, 0.0, 0.0)), r=0.49):
    return design(scene(geometry), [Trace("control", "check", route)], radius=r, spacing=0.09)[
        "failures"
    ]


class Clear(unittest.TestCase):
    def test_grouped_boxes_conserve_faces_and_order(self):
        rng = np.random.default_rng(116)
        xyz = rng.uniform(-300.0, 300.0, (16529, 1, 3))
        mesh = xyz + rng.standard_normal((len(xyz), 3, 3))
        # Some walls span dozens of cells, and the final group is partial.
        mesh[::41, 0] += 200.0
        target = scene(mesh)
        for size in (0.01, 0.8, 15.0, 300.0, 900.0):
            for centre in mesh[::937, 2]:
                lo, hi = centre - size, centre + size
                exact = np.all((mesh.max(1) >= lo) & (mesh.min(1) <= hi), axis=1)
                for floor_only in (False, True):
                    expected = exact & target.level if floor_only else exact
                    np.testing.assert_array_equal(
                        target.box(lo, hi, floor_only), np.flatnonzero(expected)
                    )

    def test_between_samples(self):
        # The narrow post lies between the stations at the centre of a long segment.
        slab = floor(-2, 2)

        def post(y):
            return slab + quad(
                (0.012, y, 0.62), (0.013, y, 0.62), (0.013, y, 0.92), (0.012, y, 0.92)
            )

        self.assertFalse(survey(post(0.495)))
        failures = survey(post(0.482))
        self.assertEqual(len(failures), 1)
        self.assertAlmostEqual(failures[0]["penetration"], 0.008, places=5)

    def test_floor_gap(self):
        self.assertFalse(survey(floor(-2, 2)))
        gap = survey(floor(-2, 0.011) + floor(0.018, 2))
        self.assertEqual(len(gap), 1)
        self.assertEqual(gap[0]["kind"], "gap")
        self.assertAlmostEqual(gap[0]["ungrounded"], 0.007, places=5)

    def test_slope_and_step(self):
        surface = floor(-3, -0.5) + floor(-0.5, 1.5, 0.0, 1.0) + floor(1.48, 4.0, 1.034, 1.034)
        check = ((-2.0, 0.0, 0.0), (-0.5, 0.0, 0.0), (1.5, 0.0, 1.0), (3.0, 0.0, 1.0))
        self.assertFalse(survey(surface, check))
        self.assertFalse(survey(surface, check[::-1]))
        wrong_grade = ((-2.0, 0.0, 0.0), (1.5, 0.0, 0.76), (3.0, 0.0, 1.0))
        self.assertIn("floor", [r["kind"] for r in survey(surface, wrong_grade)])

    def test_overhead(self):
        slab = floor(-3.0, 3.0)
        self.assertFalse(survey(slab + floor(-1.0, 1.0, 2.03, 2.03)))
        result = survey(slab + floor(-1.0, 1.0, 1.89, 1.89))
        self.assertEqual(result[0]["kind"], "body")
        self.assertAlmostEqual(result[0]["penetration"], 0.116, places=5)

    def test_stationary_point(self):
        base = floor(-2.0, 2.0)
        point = ((0.0, 0.0, 0.0),)
        self.assertFalse(survey(base, point))
        self.assertTrue(survey(base + floor(-1, 1, 1.83, 1.83), point))
        self.assertTrue(survey(base, ((0.0, 0.0, 1.0),)))

    def test_abrupt_grade_change(self):
        jumps = survey(floor(-2.0, 0.0, -0.064, -0.064) + floor(0.0, 2.0, 0.064, 0.064))
        self.assertIn("lip", [r["kind"] for r in jumps])

    def test_constrained_minimum(self):
        # Cross-check at skewed and near-parallel edges against a box-constrained
        # convex minimisation over barycentric and sweep coordinates.
        rng = np.random.default_rng(4077)
        n = 240
        p = rng.standard_normal((n, 3))
        q = rng.standard_normal((n, 3))
        q[:24] = p[:24]
        q[24:48, :2] = p[24:48, :2]
        tri = rng.standard_normal((n, 3, 3))
        out = separation(tri, p, q, 1.062)
        differences = []
        for a, b, t, distance in zip(p, q, tri, out):
            matrix = np.array([t[1] - t[0], t[2] - t[0], a - b, [0, 0, -1.062]]).T
            origin = t[0] - a

            def objective(x):
                w = origin + matrix @ x
                return w @ w

            result = minimize(
                objective,
                np.array([0.3, 0.3, 0.5, 0.5]),
                method="SLSQP",
                bounds=[(0.0, 1.0)] * 4,
                constraints=({"type": "ineq", "fun": lambda x: 1.0 - x[0] - x[1]},),
                options={"ftol": 1.0e-13},
            )
            self.assertTrue(result.success)
            differences.append(abs(distance - result.fun**0.5))
        self.assertLess(max(differences), 0.000002)


if __name__ == "__main__":
    unittest.main()
