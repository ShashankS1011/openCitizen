"""CPU authoring checks, including replay of true GLB vertices and collision."""

from hashlib import sha256
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
import shapely as s

from ...urban_blocks import fabrication
from ...urban_blocks.verify.geometry import Triangles, body_hits
from ...walkin_survey import read_triangles
from .. import DETAILS, FAMILIES, build, plan
from ..examples import sample_runs, export
from .contacts import contacts


def polyline(turn, length=8.25):
    theta = math.radians(turn)
    return [
        (0.0, 0.0),
        (length, 0.0),
        (length + length * math.cos(theta), length * math.sin(theta)),
    ]


def assembly(p):
    model = fabrication.studio()
    build(model, p)
    groups = model.mesh.triangles()
    return (
        np.concatenate([tri for (k, _), tri in groups.items() if k >= 0]),
        np.concatenate([tri for (_, solid), tri in groups.items() if solid]),
    )


def shadow(triangles):
    """No culling. Independently project every measurable triangle on the ground."""
    xy = triangles[:, :, :2].astype(float)
    u, v = xy[:, 1] - xy[:, 0], xy[:, 2] - xy[:, 0]
    valid = u[:, 0] * v[:, 1] != u[:, 1] * v[:, 0]
    return s.union_all(s.polygons(xy[valid]))


def edges(p):
    # The public centreline and a separate standing approach to each seat.
    path = list(p.walk.coords)
    result = list(zip(path, path[1:]))
    for seat in p.seats:
        yaw = math.radians(seat.yaw)
        stand = (seat.x + 0.89 * math.cos(yaw), seat.y + 0.89 * math.sin(yaw))
        start = p.walk.interpolate(p.walk.project(s.Point(stand)))
        result.append((start.coords[0], stand))
    return [[(*a, 0.0), (*b, 0.0)] for a, b in result]


class TestPergola(unittest.TestCase):
    def test_limits_and_safe_cuts(self):
        straight = [(0.0, 0.0), (9.0, 0.0)]
        for path, options in [
            (straight, dict(width=3.29)),
            (straight, dict(width=5.81)),
            (straight, dict(side=0)),
            (straight, dict(max_bays=13)),
            (straight, dict(family="unknown")),
            (straight, dict(detail="unknown")),
            ([(0.0, 0.0), (4.0, 0.0)], {}),
            ([(0.0, 0.0), (84.01, 0.0)], {}),
            ([(0.0, 0.0), (11.0, 0.0)], dict(max_bays=1)),
            ([(0.0, 0.0), (0.0, 0.0), (9.0, 0.1)], {}),
            ([(0.0, 0.0), (math.nan, 0.0)], {}),
            (polyline(47.0), {}),
            ([(0.0, 0.0), (0.78, 0.0), (7.0, 4.8)], {}),
            ([(0.0, 0.0), (9.0, 2.0), (0.0, 4.0), (4.0, -4.0)], {}),
        ]:
            with self.subTest(path=path, options=options):
                with self.assertRaises(ValueError):
                    plan(path, **options)
        self.assertEqual(plan([(0.0, 0.0), (84.0, 0.0)]).bays, 8)
        self.assertEqual(plan([(0.0, 0.0), (126.0, 0.0)], max_bays=12).bays, 12)
        # A collinear point just before a real turn cannot shorten the leg.
        a, b, c = polyline(40.0)
        drawing = s.LineString((a, (b[0] - 0.001, 0.0), b, c))
        self.assertTrue(plan(drawing).line.equals_exact(drawing, 0.0))

    def test_mapping_faces_the_public_side(self):
        for side in (-1, 1):
            p = plan([(21.0, 32.0), (30.0, 32.0)], side=side, width=4.4)
            self.assertEqual(len(p.seats), 4)
            self.assertAlmostEqual(p.walk.coords[0][0], 21.0)
            self.assertAlmostEqual(p.walk.coords[-1][0], 30.0)
            self.assertAlmostEqual(p.walk.coords[0][1], 32.0 + side * 2.26)
            for seat in p.seats:
                self.assertAlmostEqual(seat.yaw, 90.0 * side)
                self.assertAlmostEqual(seat.y, 32.0 + side * 0.446)
            self.assertGreater(p.walk.distance(p.solids), 1.48)

    def test_real_bands_and_contacts(self):
        for family, angle in zip(FAMILIES, (-40.0, 40.0, -26.0)):
            p = plan(polyline(angle), seed=37, width=5.5, planted=True, family=family)
            with self.subTest(family=family):
                visible, proxy = assembly(p)
                self.assertEqual(len(visible), p.triangles)
                self.assertEqual(len(proxy), p.collision_triangles)
                self.assertEqual(len(p.bands), 2)
                self.assertEqual(p.bounds, (p.bands[0][0], p.bands[1][1]))
                self.assertAlmostEqual(p.bands[0][1], 2.35, places=6)
                self.assertAlmostEqual(p.bands[1][0], 2.35, places=6)
                for layer, (low, high, area) in zip((p._base, p._canopy), p.bands, strict=True):
                    self.assertTrue(area.is_valid)
                    self.assertLess(area.difference(p.reserve).area, 1.0e-6)
                    # The caps share a plane. Test the physical surfaces of
                    # each assembly separately rather than double-counting
                    # horizontal end caps as part of its neighbour.
                    model = fabrication.studio()
                    layer.emit(model)
                    vertices = np.concatenate(list(model.mesh.triangles().values()))
                    self.assertAlmostEqual(vertices[:, :, 2].min(), low)
                    self.assertAlmostEqual(vertices[:, :, 2].max(), high)
                    actual = shadow(vertices)
                    self.assertLess(area.symmetric_difference(actual).area, 0.00006)
                for t in (visible, proxy):
                    self.assertEqual(contacts(t.astype(float))[0], 1)

    def test_detail_and_budgets(self):
        for family in FAMILIES:
            low, standard, hero = (
                plan([(0.0, 0.0), (8.5, 0.0)], family=family, planted=True, detail=detail, seed=33)
                for detail in DETAILS
            )
            self.assertLess(low.triangles, standard.triangles * 0.66)
            self.assertLess(standard.triangles, 10000)
            self.assertLess(standard.triangles, hero.triangles)
            for p in (low, hero):
                self.assertEqual(p.posts, standard.posts)
                self.assertEqual(p.seats, standard.seats)
                for tri in assembly(p):
                    self.assertEqual(contacts(tri.astype(float))[0], 1)
            long = plan([(0.0, 0.0), (44.0, 0.0)], family=family, planted=True, seed=-19)
            self.assertLess(long.triangles / long.bays, 8500)
            self.assertLess(long.collision_triangles / long.bays, 2400)

    def test_stable_reuse_and_mirrored_pivot(self):
        p = plan([(-4.5, 0.0), (4.5, 0.0)], seed=21, planted=True)
        original = assembly(p)
        self.assertEqual(len(p.seats), len(p.posts) * 2)
        for a, b in zip(original, assembly(p)):
            np.testing.assert_array_equal(a, b)
        model = fabrication.studio()
        build(model.moved(x=6.0, y=3.0, z=5.24, yaw=90.0, side=-1.0), p)
        groups = model.mesh.triangles()
        visual = np.concatenate([tri for (k, _), tri in groups.items() if k >= 0])
        expected = original[0][:, ::-1].astype(float)
        expected = expected[:, :, [1, 0, 2]] * [-1.0, -1.0, 1.0] + [6.0, 3.0, 5.24]
        np.testing.assert_allclose(visual, expected, atol=2e-6, rtol=0.0)
        self.assertEqual(len(model.lights), len(p.posts))
        for lamp in model.lights:
            self.assertAlmostEqual(np.dot(lamp["axis"], lamp["aim"]), 0.0)
            self.assertAlmostEqual(np.linalg.norm(lamp["axis"]), 1.0, places=5)
            self.assertEqual(lamp["aim"], [0.0, 0.0, -1.0])
            self.assertGreater(lamp["point"][2], 5.24 + 2.35)

    def test_published_examples(self):
        with TemporaryDirectory() as d:
            report = export(d)
            for p, part in zip(sample_runs(), report["parts"], strict=True):
                with self.subTest(family=p.family):
                    self.assertEqual(part["triangles"], p.triangles)
                    self.assertEqual(part["collision_triangles"], p.collision_triangles)
                    pair = [
                        (Path(d) / (part["id"] + suffix)).read_bytes()
                        for suffix in (".glb", "_c.glb")
                    ]
                    self.assertEqual(part["signature"], sha256(b"".join(pair)).hexdigest())
                    for data in pair:
                        t = read_triangles(data).astype(float)
                        self.assertEqual(contacts(t)[0], 1)
                        index = Triangles()
                        index.index_faces(t)
                        self.assertEqual(list(body_hits(index, edges(p), 0.49, 2.06)), [])
                        for seat in p.seats:
                            depth, _ = index.ray(
                                np.array([seat.x, seat.y, 0.96]), (0.0, 0.0, -1.0), 0.66
                            )
                            self.assertIsNotNone(depth)
                            self.assertAlmostEqual(0.96 - depth, seat.z, delta=0.015)


if __name__ == "__main__":
    unittest.main()
