"""The ordinary Meridian block survey is opt-in and follows the signed walks."""

from __future__ import annotations

from collections import Counter
import json
import math
from pathlib import Path
import re
import unittest

from Tools.qa import auto_qa_runner as runner
from Tools.sites.city_gen_v2.districts.views import Segment


ROOT = Path(__file__).resolve().parents[2]
SUITE = "district_blocks"
IDS = tuple(range(564, 580))
WALKS = (577, 578, 579)


class DistrictSurvey(unittest.TestCase):
    def test_frontage_walk_arrives_at_the_shop_without_cutting_corners(self):
        route = Segment(1,0,'shop shop1 square',15,((0.,0.,1.),(0.,4.,1.),(7.,4.,1.)),11.,'row')
        self.assertEqual(route.approach(8.5), [[4.5,4.,1.],[0.,4.,1.],[0.,0.,1.]])
        self.assertEqual(route.bend(3.5), 0.)
        self.assertGreater(route.bend(8.5), 2.)

    def test_a_stair_head_is_not_a_view_of_the_gallery(self):
        steps = ((0.,0.,2.),(6.,0.,4.6),(12.,0.,7.2),(12.9,0.,7.2))
        self.assertIsNone(Segment(1,0,'stair0 up',14,steps,14.,'stack').upper(2.))
        route = steps+((12.9,5.,7.2),(12.9,7.,7.2))
        gallery = Segment(1,1,'wing1-1 shop',14,route,21.,'stack').upper(2.)
        self.assertEqual(gallery.points,route[2:])
        self.assertAlmostEqual(gallery.length,7.9)

    def test_runner_and_game_agree_on_opt_in_stages(self):
        self.assertEqual(runner.stage_plan("564-579"), IDS)
        self.assertEqual(tuple(runner.ARRIVAL_PROBES[SUITE]), IDS)
        self.assertEqual([s[-1] for s in runner.SUITE_SHEETS if s[0] == SUITE], [(4, 4)])
        self.assertEqual(runner.missing_arrival_probes([], "all", 0), [])
        partial = [dict(id=k) for k in IDS if k not in WALKS]
        self.assertEqual(runner.missing_arrival_probes(partial, SUITE, 0), list(WALKS))
        source = (ROOT / "Source/SpaceGame/Private/SpaceAutoQA.cpp").read_text()
        rows = re.findall(
            r'\{(\d+), TEXT\("district_blocks"\), TEXT\("([^"]+)"\), TEXT\("([^"]+)"\), [\d.]+, ([\d.]+),',
            source,
        )
        self.assertEqual(tuple(int(r[0]) for r in rows), IDS)
        for shot, name, png, seconds in rows:
            with self.subTest(shot=shot):
                self.assertEqual(source.count(f"case {shot}:"), 1)
                self.assertTrue(name.startswith(shot + "_"))
                self.assertEqual(png, name + ".png")
                if int(shot) in WALKS:
                    self.assertGreater(float(seconds), 8.)
                result = dict(id=int(shot), fps=60., p99_frame_ms=25.,
                              interaction=dict(probed=True, passed=True))
                self.assertEqual(runner.evaluate_view(result)[0], "FAIL")
                result["note"] = "quarter_ok=1"
                self.assertEqual(runner.evaluate_view(result)[0], "PASS")
                result["interaction"]["passed"] = False
                self.assertEqual(runner.evaluate_view(result)[0], "FAIL")

    def test_camera_paths_are_the_swept_floor_paths(self):
        plan = json.loads((ROOT / "Content/Places/meridian_next_quarters_v1.json").read_bytes())
        views = {v[0]: v for v in plan["survey"]}
        self.assertEqual(len(views), len(plan["survey"]))
        # Older signed layouts have only the Foundry and Calyx film paths.
        expected = {i for i in (549, 550, 551, 561, 562, 563) if i in views}
        # Chapter 89 holds pictures of the city's outskirts, from the air: stills only, never a walk.
        edge = [views[key] for key in views if key // 1000 == 89]
        self.assertEqual([v[0] % 1000 for v in edge], list(IDS[:len(edge)]))
        for view in edge:
            self.assertEqual(len(view), 16)
            self.assertTrue(all(map(math.isfinite, view)))
            self.assertEqual(view[15], -1.)
        districts = {key // 1000 for key in views if key % 1000 in IDS and key // 1000 != 89}
        self.assertEqual(districts, set(range(len(districts))))
        # Each route chapter has a complete walking trilogy. Append
        # still-only chapters for the physical layers present on this tape.
        chapters = ["streets", "towers", "skyways"] if "span_refits" in plan else []
        if not chapters and "activity" in plan and districts:
            chapters.append("streets")
        parts = plan["block_part_ids"]
        if any(k.startswith("ub49_apron_hall_") for k in parts):
            chapters.append("hall")
        if any(k.startswith("ub49_causeway_") for k in parts):
            chapters.append("river")
        walked = len(districts)-len(chapters)
        if districts:
            self.assertGreater(walked,0)
        for group in sorted(districts):
            ids = tuple(sorted(i % 1000 for i in views if i//1000==group and i%1000 in IDS))
            if group < walked:
                self.assertEqual(ids,IDS)
                expected.update(group*1000+i for i in WALKS)
                continue
            self.assertGreater(len(ids),0)
            self.assertEqual(ids,IDS[:len(ids)])
            self.assertLessEqual(ids[-1],576)
            kind = chapters[group-walked]
            if kind in ("hall", "river"):
                self.assertEqual(len(ids), 11 if kind=="hall" else 13)
            for i in ids:
                view = views[group*1000+i]
                self.assertEqual(len(view),16)
                self.assertTrue(all(map(math.isfinite,view)))
                on_foot = (kind=="streets" or (kind=="hall" and i<574)
                           or (kind=="river" and i not in (564,568,570,571,574)))
                if on_foot:
                    self.assertAlmostEqual(view[4]-view[15],1.61 if kind=="river" else 1.59,places=4)
                else:
                    self.assertEqual(view[15],-1.)
        self.assertEqual(Counter(w[0] for w in plan["survey_walks"]), Counter(expected))
        routes = {tuple(w) for w in plan["walks"] if w[1] == 12}
        for shot, seconds, *xyz in plan["survey_walks"]:
            with self.subTest(shot=shot):
                self.assertEqual(seconds, 8. if shot % 1000 in WALKS else 20.)
                self.assertIn((views[shot][1], 12, *xyz), routes)
                self.assertGreaterEqual(len(xyz), 6)
                self.assertEqual(len(xyz) % 3, 0)
                self.assertTrue(all(map(math.isfinite, xyz)))
                for i in range(3, len(xyz), 3):
                    self.assertGreaterEqual(math.dist(xyz[i-3:i-1], xyz[i:i+2]), .001)
