"""Pockets of seating and rain shelters on previously skipped tower frontages."""

from types import SimpleNamespace as NS
import math
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts.roadside import (
    boulevard as court,
    measure,
    network,
    spacing,
)
from Tools.tests.test_district_roadside import panel, ground, plane


class TowerStreets(unittest.TestCase):
    def test_large_mesh_uses_exact_three_dimensional_contacts(self):
        volume = [
            (
                (i, "mast"),
                NS(lo=np.array([i, 2.0, 3.0]), hi=np.array([i + 1.0, 3.0, 4.0])),
            )
            for i in range(163)
        ]
        keys = np.arange(16500)
        pts = np.column_stack(
            (keys % 188, np.ones(len(keys)) * 3.0, np.where(keys % 2, 3.0, 4.0001))
        )
        lo, hi = pts.T, (pts + np.array([0.2, 0.3, 0.6])).T
        seen = set()
        for tag, box, mask in measure._broad_phase(lo, hi, volume):
            seen.update((tag[0], int(idx)) for idx in mask)
        # Equality on both X and Y boundaries is a contact. A high box
        # with the same projection is not.
        expected = {
            (i, j)
            for j in range(1, len(keys), 2)
            for i in (j % 188 - 1, j % 188)
            if 0 <= i < 163
        }
        self.assertEqual(seen, expected)

    def test_end_posts_and_both_members_of_guards_stay_together(self):
        bays = list(network.samples([panel(i, grade=-1.0) for i in range(10)]))
        for b in bays:
            b.high = b.center[2] + 0.043
            b.low = b.center[2] - 0.017
            b.seat = True
            b.wall = b.station > 32.0
        original = spacing.anchors(bays)
        trial = list(court._cluster(bays, original, {101}))
        self.assertEqual(
            original, [(q, r) for q, r, _ in court._cluster(bays, original, set())]
        )
        self.assertLess(len(original), len(trial))
        self.assertTrue(any(flag for _, _, flag in trial))
        self.assertEqual(
            [b.station for b, key in original if key == "guard"],
            [b.station for b, key, _ in trial if key == "guard"],
        )
        self.assertFalse(any(key == "guard" and flag for b, key, flag in trial))
        for j, (b, key, _) in enumerate(trial):
            self.assertGreaterEqual(spacing.record(b, key)["clear_walk_m"], 1.72)
            for other, role, _inert in trial[:j]:
                d = math.dist(b.center[:2], other.center[:2])
                if d < 2.25:
                    self.assertEqual((key, role), ("guard", "guard"))
                if d < 4.35:
                    self.assertEqual((b.run, b.edge), (other.run, other.edge))

    def test_overhang_checks_deck_and_rail_without_losing_the_walk(self):
        b = next(
            p
            for p in network.samples([panel()])
            if 8 < p.station < 14 and p.edge == "curb"
        )
        z = b.center[2]
        road = NS(reserve=lambda panel: s.box(-10, -6, 80, -0.5))
        b.surface = (0.0, 0.0, z)

        def fits(delta=None, physical=False, route=None, keep=()):
            top = plane(z + delta - 1.0, 0.0) if delta else plane()
            stock = ground(top if physical else plane(), plane() if physical else top)
            stock.index = s.STRtree([])
            bands = []
            if route is not None:
                bands.append(
                    ("leg", [(b.center[0], 2.0, z + route)], 0.31, 0.19, 2.25, 0.45)
                )
            with (
                patch.object(court.survey, "load", return_value={"lanes": []}),
                patch.object(court.uses, "_bands", return_value=bands),
                patch.object(court, "Traffic", return_value=road),
            ):
                return bool(court._allowed(None, stock, {}, [b], keep))

        self.assertTrue(fits(route=0.0))
        self.assertFalse(fits(route=0.5))
        self.assertFalse(fits(keep=[s.Point(b.center[0], 2.0)]))
        for physical in (False, True):
            self.assertFalse(fits(3.42, physical))
            self.assertTrue(fits(4.81, physical))
