"""Street-level retaining survey. All distances are real metres."""

from __future__ import annotations

from unittest import TestCase
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts.lower_city import survey as lower
from Tools.sites.city_gen_v2.districts.street_edges.survey import Wall


def quad(a, b, c, d):
    return np.array([[a, b, c], [a, c, d]], dtype=float)


def wall(lo=-9.0, hi=9.0, y=0.0, base=-10.0, top=0.0):
    return quad((lo, y, base), (hi, y, base), (hi, y, top), (lo, y, top))


def deck(a, b, lo, hi, *, pitched=False):
    def point(x, y):
        return (x, y, -5.0 + 0.04 * x + 0.025 * (y - lower.TOE) if pitched else 0.0)

    return quad(point(a, lo), point(b, lo), point(b, hi), point(a, hi))


def section(*, pavement=2.0, street=None, roof=None, collision=None, visual=None):
    if street is None:
        street = deck(-9.0, 9.0, -pavement, 0.0, pitched=True)
    if roof is None:
        roof = deck(-9.0, 9.0, 0.0, 7.0)
    if collision is None:
        collision = wall()
    if visual is None:
        visual = wall()
    w = Wall(
        15,
        2,
        21.0,
        lower.Axis(485.0, -7.0, 37.0),
        18.0,
        np.vstack((street, roof, collision)),
        s.box(-9.0, -7.0, 9.0, -pavement),
    )
    x, z = lower._grades(w)
    q = lower._Section(w, "workshop", lower._profile(x, z), s.box(-9.0, -pavement, 9.0, 0.0))
    q.ground(s.box(-9.0, 0.0, 9.0, 7.0), w.backing())
    q.meshes("ground", np.vstack((street, roof, collision)), ground="collision")
    q.meshes("ground", np.vstack((street, roof, visual)), ground="visual")
    q.receivers_complete()
    return q


def spans(q, depth=0.0):
    return [v for v in q.finish(3.2)[0] if v.depth == depth]


class StreetSurveyTests(TestCase):
    def test_pitch_width_and_absolute_heights(self):
        q = section()
        (a,) = spans(q)
        self.assertAlmostEqual(a.width, 17.44)
        self.assertAlmostEqual(a.pavement, 2.0)
        self.assertAlmostEqual(a.left, 16.0 + 0.04 * a.x0)
        self.assertAlmostEqual(a.right, 16.0 + 0.04 * a.x1)
        self.assertAlmostEqual(a.floor(0.0), 16.0)
        self.assertAlmostEqual(a.drop_left, 5.0 - 0.04 * a.x0)
        self.assertAlmostEqual(a.sill_right - a.right, 0.025 * (lower.SILL_LINE - lower.TOE))
        self.assertAlmostEqual(a.area, a.width * 5.0)
        self.assertEqual(a.hosts, ("ground",))
        self.assertEqual(a.midframe, a.axis)
        (room,) = spans(q, 6.0)
        self.assertTrue(room.plan().covers(room.axis.box(-8.7, 0.0, 8.7, 6.0)))

    def test_slope_break_is_kept_at_actual_mesh_seam(self):
        street = deck(-9.0, 0.17, -2.0, 0.0, pitched=True)
        other = deck(0.17, 9.0, -2.0, 0.0, pitched=True)
        other[:, :, 2] -= (other[:, :, 0] - 0.17) * 0.089
        (a,) = spans(section(street=np.vstack((street, other))))
        self.assertGreaterEqual(len(a.profile), 3)
        self.assertAlmostEqual(a.floor(0.17), 16.0 + 0.04 * 0.17)
        self.assertAlmostEqual(a.floor(6.0), 16.0 + 0.04 * 6.0 - 0.089 * (6.0 - 0.17))

    def test_clipped_not_aabb_contact(self):
        # A diagonal crossing of this depth interval cuts just 2 m of a
        # 10 m wide wall. The change of pitch removes another metre.
        t = np.array([[(0.0, 0.0, 0.0), (10.0, 10.0, 0.0), (10.0, 10.0, 1.0)]])
        self.assertEqual(lower._intervals(t, 0.0, 10.0, 2.0, 4.0, (-1.0, 0.0), (2.0, 0.0)), [(2.0, 4.0)])
        t[0, 2] = [10.0, 10.0, 0.0]
        np.testing.assert_allclose(
            lower._intervals(t, 0.0, 10.0, 2.0, 4.0, (3.0, -1.0), (2.0, 0.0)), [(3.0, 4.0)]
        )

    def test_hidden_return_and_deeper_chamber(self):
        q = section()
        q.meshes("other-tile", wall(-1.0, 2.0, 5.0), ground="collision")
        self.assertEqual([len(spans(q, d)) for d in (0.0, 4.0, 6.0)], [1, 1, 2])
        a, b = spans(q, 6.0)
        self.assertAlmostEqual(a.x1, -1.0 - lower.MARGIN)
        self.assertAlmostEqual(b.x0, 2.0 + lower.MARGIN)
        (conflict,) = q.finish(3.2)[1]
        self.assertEqual((conflict.reason, conflict.source), ("inner face", "other-tile"))

    def test_existing_equipment_and_fascia(self):
        q = section()
        q.meshes("work-bench", wall(-2.0, 0.0, -0.9))
        q.meshes("moulding", wall(0.0, 0.8, -0.08))
        for d in (0.0, 4.0, 6.0):
            a, b = spans(q, d)
            self.assertLess(a.x1, -2.0)
            self.assertGreater(b.x0, 0.8)
        self.assertEqual({k.source for k in q.finish(3.2)[1]}, {"work-bench", "moulding"})

    def test_cannot_open_an_existing_facade_or_cut_away_a_stair(self):
        q = section()
        q.meshes("quayside", wall(-8.0, 8.0, -0.08))
        self.assertFalse(q.finish(3.2)[0])
        roof = np.vstack((deck(-9.0, -1.0, 0.0, 7.0), deck(-1.0, 9.0, 0.0, 5.0)))
        q = section(roof=roof)
        self.assertEqual(len(spans(q, 4.0)), 1)
        (room,) = spans(q, 6.0)
        self.assertLess(room.x1, -1.0)

    def test_visual_and_collision_backing_must_both_be_continuous(self):
        partial = np.vstack((wall(-9.0, -0.45), wall(0.35, 9.0)))
        for q in (section(visual=partial), section(collision=partial)):
            a, b = spans(q)
            self.assertLess(a.x1, -0.45)
            self.assertGreater(b.x0, 0.35)

    def test_seam_too_narrow_for_stations_detected_by_surface_union(self):
        # A 3 cm gap hidden between the regular quarter-metre samples.
        street = np.vstack(
            (deck(-9.0, 1.14, -2.0, 0.0, pitched=True), deck(1.17, 9.0, -2.0, 0.0, pitched=True))
        )
        q = section(street=street)
        self.assertEqual(len(spans(q)), 2)
        self.assertIn("step or missing pavement", {r.reason for r in q.finish(3.2)[1]})

    def test_preserve_street_lane_and_signed_approaches(self):
        self.assertFalse(spans(section(pavement=1.78)))
        q = section()
        t = np.array([q.wall.xyz(0.0, y, -4.99) for y in (-1.0, 0.1)])
        with patch.object(lower, "legs", return_value=[t]):
            lower._pedestrians([q], {})
        a, b = spans(q)
        self.assertLessEqual(a.x1, -0.62)
        self.assertGreaterEqual(b.x0, 0.62)
        self.assertEqual({r.reason for r in q.finish(3.2)[1]}, {"pedestrian"})

    def test_clear_under_a_supported_upper_walk(self):
        q = section()
        t = np.array([q.wall.xyz(0.0, y, 0.05) for y in (1.0, 6.0)])
        with patch.object(lower, "legs", return_value=[t]):
            lower._pedestrians([q], {})
        self.assertEqual(len(spans(q, 6.0)), 1)

    def test_order_independent_conflicts(self):
        rows = [
            ("fixture", wall(-1.0, 0.5, -0.6)),
            ("shaft", wall(-2.0, -0.8, 3.0)),
            ("face", wall(-0.8, 2.0, -0.14)),
        ]
        a, b = section(), section()
        for key, t in rows:
            a.meshes(key, t)
        for key, t in reversed(rows):
            b.meshes(key, t)
        qa, ca = a.finish(3.2)
        qb, cb = b.finish(3.2)
        self.assertEqual(qa, qb)
        self.assertEqual(sorted(ca), sorted(cb))
