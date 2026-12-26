"""Envelope, connection, shading budget and kit export of closed retaining bays."""

import tempfile
import unittest
from pathlib import Path

import numpy as np

from Tools.sites.city_gen_v2.districts.lower_city import facades
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import matrix
from Tools.sites.city_gen_v2.walkin_survey import read_triangles


ZONES = (
    "grand_starport",
    "midtown_residential",
    "hillside_oldtown",
    "neon_underworld",
    "capitol_civic",
    "east_foundry",
    "maritime_harbor",
)


def surfaces(p):
    by_kind = p.mesh.triangles()
    return (
        np.concatenate([v for (slot, _), v in by_kind.items() if slot >= 0]),
        np.concatenate([v for (_, solid), v in by_kind.items() if solid]),
    )


class WallBays(unittest.TestCase):
    def check_fit(self, triangles, width, left, right, high):
        self.assertTrue(np.isfinite(triangles).all())
        self.assertEqual(len(np.unique(groups(triangles))), 1)
        a, b, c = triangles.transpose(1, 0, 2)
        self.assertGreater(np.linalg.norm(np.cross(b - a, c - a), axis=1).min(), 1.0e-7)
        x, y, z = triangles.transpose(2, 0, 1)
        self.assertLess(abs(x).max(), 0.5 * width - 0.010)
        self.assertLess(z.max(), -0.01)
        self.assertLess(y.max(), 0.006)
        self.assertGreater(y.max(), 0.003)
        above = z + 0.5 * (left + right) + (right - left) * x / width
        self.assertGreater(above.min(), 0.006)
        # Reject any projected triangle spanning the clearance plane, even if
        # each individual vertex clears either the grade or projection test.
        self.assertLess((-y).max(), 0.46 if high else 0.20)
        if high:
            hood = above[(-y).max(axis=1) >= 0.20]
            self.assertGreater(len(hood), 0)
            self.assertGreater(hood.min(), 2.8)

    def test_family_extremes(self):
        tested = set()
        for zone in ZONES:
            for style in facades.styles(zone):
                if style in tested:
                    continue
                tested.add(style)
                for width, left, right, high in ((2.7, 3.57, 3.30, False), (6.0, 9.33, 9.93, True)):
                    with self.subTest(zone=zone, style=style, width=width):
                        p = kit.studio()
                        self.assertEqual(
                            style,
                            facades.draw(
                                p,
                                width=width,
                                left=left,
                                right=right,
                                zone=zone,
                                style=style,
                                seed=157,
                                high=high,
                                suite="street",
                            ),
                        )
                        visible, solid = surfaces(p)
                        self.assertLess(len(visible), 2250)
                        self.assertTrue(60 <= len(solid) <= 140)
                        self.assertFalse(p.lights)
                        self.check_fit(visible, width, left, right, high)
                        self.check_fit(solid, width, left, right, high)
        self.assertGreaterEqual(len(tested), 9)

    def test_signed_frame_round_trip(self):
        # A sloping Grand Starport edge. Preserve its orientation and leave the
        # attachment rear behind Y=0, even after a nested move and GLB export.
        point = np.array((15.457, -22.819, 33.14))
        width, left, right = 4.51, 5.83, 6.14
        turn = 162.853
        with tempfile.TemporaryDirectory() as folder:
            p = kit.studio()
            facades.draw(
                p.moved(*point, yaw=turn),
                width=width,
                left=left,
                right=right,
                zone=ZONES[0],
                seed=946,
                style="outrigger",
            )
            tag = "ub49_lower_facade_test"
            part = kit.export(p, tag, Path(folder), study=False)
            for suffix, count in (("", part["triangles"]), ("_c", part["collision_triangles"])):
                path = Path(folder) / (tag + suffix + ".glb")
                tris = read_triangles(path.read_bytes())
                self.assertEqual(len(tris), count)
                self.check_fit((tris - point) @ matrix(-turn), width, left, right, True)

    def test_frontage_sequences(self):
        for zone in ZONES:
            self.assertGreaterEqual(len(facades.styles(zone)), 3)
            for count in (0, 1, 2, 3, 4, 5, 17):
                seq = facades.sequence(zone, 43, count)
                self.assertEqual(len(seq), count)
                self.assertEqual(seq, facades.sequence(zone, 43, count))
                self.assertTrue(set(seq) <= set(facades.styles(zone)))
                if count > 1:
                    self.assertGreater(len(set(seq)), 1)

    def test_repeatable_seed_and_mounting(self):
        def build(seed):
            p = kit.studio()
            style = facades.draw(p, width=4.21, left=3.46, right=3.87, zone=ZONES[1], seed=seed)
            self.assertIn(style, facades.styles(ZONES[1]))
            return surfaces(p)

        a = build(288)
        for new, old in zip(build(288), a):
            np.testing.assert_array_equal(new, old)
        self.assertFalse(np.array_equal(a[0], build(501)[0]))
        for kw in ({"width": 2.6}, {"left": 3.18}, {"right": float("nan")}, {"style": "unknown"}):
            with self.assertRaises(ValueError):
                args = dict(width=3.6, left=3.74, right=3.6, zone=ZONES[1], seed=42)
                facades.draw(kit.studio(), **(args | kw))
