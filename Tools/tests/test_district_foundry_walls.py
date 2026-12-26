"""Measured industrial returns, working service edges and signed handoffs."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from math import sqrt
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import aisle_clearance as ac
from Tools.sites.city_gen_v2.districts import foundry_walls as walls
from Tools.sites.city_gen_v2.districts import vendors, walkways
from Tools.sites.city_gen_v2.districts.lookouts import layout
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles
from Tools.sites.city_gen_v2.urban_blocks.verify.sources import Sources
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import quad
from Tools.sites.city_gen_v2.walkin_survey import read_triangles

survey = walls.survey
tea = walls.tea
stops = walls.stops


def plane():
    lean = 1.0e-6 * tea.LEAN
    return survey.faces.Plane((0.0, -sqrt(1.0 - lean**2), lean), 26.0)


def bay(style, holes=()):
    lower = style in ("toe", "riser", "kiosk")
    sill = 0.78 if lower else 3.112
    rise = 2.308 if style in ("toe", "kiosk") else 7.44 - sill
    return survey.Course(plane(), 0.0, sill, 6.12, rise, style, 1, holes)


def origin(style, mid=0.0):
    b = replace(bay(style), mid=mid)
    shell = survey.casings.Shell(
        106, survey.HOST, tuple([-v for v in b.plane.host([0.0, b.sill, 0.0])] + [0.0])
    )
    return survey.Slot.at(shell, 42, 8, b)


class Protection(unittest.TestCase):
    def test_exposed_mask_and_door_depth(self):
        # One bevelled service wall. The middle bay contains a tall old door.
        face = s.box(-9.7, 0.45, 9.7, 7.9)
        door = np.array([[-0.41, 0.5, 0.62, 3.4]])
        with patch.object(survey.faces, "planes", return_value=[(plane(), face, door)]):
            rows = list(survey.panels(Path(survey.HOST + ".glb")))
        self.assertEqual({j for _, j, _ in rows}, {0, 2})
        self.assertEqual(len(rows), 6)
        # A delivery mouth on the side behind the bevel is not a bearing.
        gap = face - s.box(-9.1, 1.0, -6.15, 6.0)
        with patch.object(survey.faces, "planes", return_value=[(plane(), gap, door)]):
            self.assertEqual({j for _, j, _ in survey.panels(Path(survey.HOST + ".glb"))}, {2})

    def test_pocket_and_mirrored_valve_stay_open(self):
        left = ((-1.4, 2.08, -0.31, 2.58), (1.627, 0.812, 2.186, 1.407))
        right = tuple((-u, y, -x, v) for x, y, u, v in left)
        for kind, holes, mid in ((4, left, 3.12), (5, right, -3.12)):
            self.assertTrue(survey.compatible(holes, mid))
            self.assertFalse(survey.compatible(holes, -mid))
            spec = ("high", kind, tea.LEAN)
            tri = walls.profile(walls.draw(spec), spec)
            walls.check(bay("high", holes), tri)
            with self.assertRaisesRegex(ValueError, "valve"):
                walls.check(bay("high", ((-2.88, 0.08, 2.88, 2.58),)), tri)

    def test_both_subjects_on_all_mounted_profiles(self):
        specs = [("high", 3, 125274), ("toe", 2, 125274)]
        for style, n in (("toe", 5), ("high", 6), ("riser", 2), ("cover", 1), ("kiosk", 1)):
            specs.extend((style, k, tea.LEAN) for k in range(n))
        self.assertEqual(len(specs), 17)
        for spec in specs:
            with self.subTest(spec=spec):
                model = walls.draw(spec)
                tri = walls.profile(model, spec)
                walls.check(bay(spec[0]), tri)
                self.assertLess(len(tri), 16000)
                with self.assertRaisesRegex(ValueError, "escaped"):
                    walls.check(bay(spec[0]), tri + [0.0, 0.0, 0.066])

    def test_upper_clearance_and_pairwise_returns(self):
        slot = origin("toe")
        other = origin("toe", survey.PITCH)
        # Each inclined footprint is clear of the next mechanical bay, but
        # an overlapping alternative cannot also be mounted on this shell.
        survey.independent([slot, other])
        with self.assertRaisesRegex(ValueError, "Intersecting"):
            survey.independent([slot, origin("kiosk")])
        panel = np.array([[[-2.0, 0.5, 0.41], [2.0, 0.5, 0.41], [0.0, 0.8, 0.69]]])
        self.assertTrue(slot.intersects(panel @ slot.axes + slot.origin))
        self.assertFalse(slot.intersects((panel + [0.0, 0.0, 0.41]) @ slot.axes + slot.origin))

    def test_resident_turn_reserves_only_the_affected_drink_point(self):
        item = origin("kiosk")
        pts = item.corners
        footprints = [s.convex_hull(s.multipoints(pts[:, :2]))]
        # This crosses the waiting user, clear of the actual kiosk and
        # beyond the last cup. Neither end of the segment is on the user.
        walk = np.array([[2.23, -2.38, -0.443], [4.82, -2.38, -0.443]])
        self.assertFalse(
            survey.reservations([item], footprints, [pts[:, 2].min()], [pts[:, 2].max()], [walk])
        )
        self.assertEqual(item.counters, tea.POINTS[1:])

    def test_inactive_and_occupied_service_bays_do_not_trade(self):
        first, second = origin("kiosk"), origin("cover")
        job = dict(bid=42, placements=[["tn50_steam", [0.1, -5.0, -0.443, 0.0]]])
        self.assertEqual(len(list(stops._fronts([first, second], {}, {42: job}))), 1)
        for blocked in ({0: "walk"}, {1: "existing bridge"}):
            self.assertFalse(list(stops._fronts([first, second], blocked, {42: job})))
        self.assertFalse(stops.select({}, [job], [first, second], {}, (), []))
        self.assertFalse(list(stops._fronts([first, second], {}, {42: dict(placements=[])})))


class Kitchen(Triangles):
    """The exported collision, visible art and true standing pavement."""

    def __init__(self, folder, span=4.0):
        self.assets = Sources((folder,))
        self.key = tea.KEY
        proxy = read_triangles((folder / (self.key + "_c.glb")).read_bytes())
        z = tea.TABLE - 1.0
        floor = quad((-span, -6.0, z), (span, -6.0, z), (span, 1.0, z), (-span, 1.0, z))
        self.index_faces(np.concatenate((proxy, floor)))

    def scene(self, walks):
        return self

    def owner(self, face):
        return self

    def who(self, face):
        return self.key


class MeasuredService(unittest.TestCase):
    def setUp(self):
        self.slot = origin("kiosk")
        x = tea.POINTS[0]
        z = tea.TABLE - 1.0
        self.job = dict(
            bid=42,
            labels=["entrance 0", "upper", "separate"],
            walks=[
                [42, 15, x, -5.0, z, x, -3.0, z],
                [42, 14, x, -5.0, z + 4.0, x, -2.0, z + 4.0],
                [42, 14, x + 0.001, -5.0, z, x + 0.001, -2.52, z],
            ],
            placements=[],
            activity=[],
        )
        self.plan = dict(bid=42, zone="east_foundry", z=z)
        self.points = stops._starts(self.job, z)
        self.path = next(stops._lanes(self.slot, self.points, x))
        self.record = stops._proposal(self.slot, self.path, self.plan, x)

    def test_public_attachment_and_append_only_indices(self):
        self.assertEqual(len(self.points), 2)
        job = deepcopy(self.job)
        stops.append(job, self.record, self.plan)
        place = job["activity"][0]
        self.assertEqual(job["walks"][:-1], self.job["walks"])
        self.assertEqual(job["labels"][:-1], self.job["labels"])
        self.assertEqual(place["walk"], 3)
        walk = walkways._points(job["walks"][3])
        self.assertIn(walk[0], self.points)
        self.assertEqual(walk[-1], tuple(place["slots"][0]["approach"]))
        with self.assertRaisesRegex(ValueError, "disconnected"):
            stops.append(job, self.record, self.plan)
        drift = deepcopy(self.record)
        drift["walk"][2] += 0.00002
        with self.assertRaisesRegex(ValueError, "disconnected"):
            stops.append(self.job, drift, self.plan)

    def test_exported_customer_reach_at_every_tap(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            item = kit.export(walls.draw(("kiosk", 0, tea.LEAN)), tea.KEY, folder)
            self.assertGreater(item["collision_triangles"], 0)
            self.assertEqual(vendors.WORKTOPS[tea.KEY], "tea")
            poses = [[tea.KEY, [0.0, 0.0, 0.0, 0.0]]]
            city = Kitchen(folder)
            with patch.object(stops.podia, "scene", return_value=city):
                for counter in tea.POINTS:
                    path = next(stops._lanes(self.slot, self.points, counter))
                    entry = stops._proposal(self.slot, path, self.plan, counter)
                    stops.prove({}, [self.job], [entry], poses, (folder,))
                    self.assertAlmostEqual(entry["reach_m"], 0.552, places=4)
                    self.assertLess(abs(entry["visible_m"] - 0.552), 0.05)
                # The same customer cannot be signed through an occupied seat.
                seat = dict(id="old", slots=[dict(use="seat", point=self.path[1])])
                with self.assertRaisesRegex(ValueError, "occupied seat"):
                    stops.prove({}, [dict(self.job, activity=[seat])], [self.record], poses, (folder,))
            # Both feet need a platform, including the outside of the turn.
            narrow = Kitchen(folder, span=tea.POINTS[0] + 0.12)
            self.assertEqual(ac.supported(narrow, self.path), "edge")

    def test_remove_together_with_older_gallery_models(self):
        one = ["ub49_highwalk_stair", [0.0, 0.0, 0.0, 0.0]]
        existing = ["ub49_span_active", [8.0, 3.0, 0.0, 0.0]]
        poses = [one, [tea.KEY, [8.0, 1.0, 3.0, 0.0]]]
        records = [dict(id=k, collision_triangles=4) for k, p in poses]
        doc = dict(assemblies=[], parts=[], placements=[existing])
        before = deepcopy(doc)
        layout._place(doc, records, poses)
        self.assertEqual(doc["placements"][-1], existing)
        layout.strip(doc)
        self.assertEqual(before, doc)
