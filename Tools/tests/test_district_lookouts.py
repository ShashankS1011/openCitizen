"""Installed upper street pockets, shared commerce and walking space."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from Tools.sites.city_gen_v2.districts import deck_pockets, walkways
from Tools.sites.city_gen_v2.districts.lookouts import fixtures, layout, places


class GalleryFurniture(unittest.TestCase):
    def test_all_protected_envelopes_and_seat_approaches(self):
        # The wide mirrored coffee booth once exceeded the smaller bay by
        # 18 mm. Exercise both sides, including visual and collision shells.
        keys = set()
        with TemporaryDirectory() as tmp:
            for w, d in deck_pockets.SIZES:
                uses = ("tea", "navigation", "lens", "grove") if w >= 6 else ("loge",)
                for use in uses:
                    for style in ("wharf", "garden", "dusk", "pearl"):
                        for face in (-1, 1):
                            with self.subTest(width=w, use=use, style=style, face=face):
                                item = fixtures.Setting(w, d, use, style, face)
                                self.assertNotIn(item.key, keys)
                                keys.add(item.key)
                                (rec,) = fixtures.export(Path(tmp), {item.key: item})
                                self.assertGreater(rec["collision_triangles"], 0)
                                stops = list(item.stops())
                                self.assertEqual(sum(s.use == "seat" for s in stops), 2)
                                self.assertEqual(
                                    sum(s.use == "stand" for s in stops),
                                    int(use in ("lens", "navigation")),
                                )

    def test_walk_from_gallery_and_opposite_end_of_seat(self):
        row = dict(
            bid=640,
            pair=1,
            slot=1,
            focus="court",
            width=6.4,
            depth=3.2,
            pose=[5.0, 10.0, 13.0, 90.0],
            knot=[0, 1],
            approach=[[9.0, 10.0, 13.0], [7.1, 10.0, 13.0]],
        )
        first, site = places.choose("east_foundry", row)
        second, _ = places.choose("east_foundry", row, {first.use})
        self.assertNotEqual(first.use, second.use)
        self.assertEqual(first, places.choose("east_foundry", dict(row))[0])
        job = dict(
            bid=640,
            walks=[[640, 14, 9.0, 5.0, 13.0, 9.0, 10.0, 13.0]],
            labels=["gallery"],
            placements=[],
        )
        a, pose = places.add(job, row, first, site)
        self.assertEqual(a["walk"], 1)
        self.assertEqual(pose, [first.key, row["pose"]])
        mains = walkways._points(job["walks"][a["walk"]])
        self.assertEqual(mains[0], tuple(row["approach"][0]))
        self.assertEqual(len(mains), len(set(mains)))
        self.assertEqual(len(job["walks"]), 2 + len(a["slots"]))
        for slot, branch in zip(a["slots"], job["walks"][2:], strict=True):
            lead, end = walkways._points(branch)
            self.assertIn(lead, mains)
            self.assertEqual(tuple(slot["approach"]), end)
            self.assertAlmostEqual(np.linalg.norm(slot["facing"]), 1.0, places=5)
        with self.assertRaises(ValueError):
            places.add(job, row, second, site)
        row["slot"] = 2
        row["approach"][0][0] += 0.01
        with self.assertRaises(ValueError):
            places.add(job, row, second, site)


class UpperBatch(unittest.TestCase):
    key = "ub49_highwalk_test"

    def setUp(self):
        one = ["building", [2.0, 3.0, 5.0, 90.0]]
        self.stock = dict(
            assemblies=[dict(placements=[one])],
            placements=[one, ["ub49_span_9", [4, 5, 7, 90]]],
            parts=[],
        )
        self.batch = [[self.key, [10, 8, 7, 0]], ["trade_tenant", [11, 9, 7, 90]]]
        self.rec = dict(id=self.key, collision_triangles=3)

    def test_detach_shared_tenants_and_leave_spans(self):
        doc = deepcopy(self.stock)
        self.assertEqual(layout._place(doc, [self.rec], self.batch), 1)
        self.assertEqual(doc["placements"][-1], self.stock["placements"][-1])
        with self.assertRaises(ValueError):
            layout._place(doc, [self.rec], self.batch)
        changed = deepcopy(doc)
        changed["placements"][2][1][1] += 1
        with self.assertRaises(ValueError):
            layout.strip(changed)
        layout.strip(doc)
        self.assertEqual(self.stock, doc)

    def test_reject_unknown_part_and_missing_collision(self):
        for records in (
            [self.rec, self.rec],
            [dict(self.rec, collision_triangles=0)],
            [dict(self.rec, id=self.key + "2")],
        ):
            with self.assertRaises(ValueError):
                layout._place(deepcopy(self.stock), records, self.batch)
