"""Prove the reading lenses on the real access floor, assets and street frames."""
from __future__ import annotations

from collections import Counter
from itertools import product
import math
import re
import unittest

import numpy as np

from Tools.qa import auto_qa_runner as runner
from Tools.sites.city_gen_v2.streets import plan, survey, terraces
from Tools.sites.city_gen_v2.studyhall import publish as kit
from Tools.tests.test_meridian_reading import reading_kit
from Tools.world.orbital_decks import clearance as cc

PRIVATE = plan.ROOT/"Source/SpaceGame/Private"


def views():
    text = (PRIVATE/"SpaceReadingSurvey.h").read_text()
    hits = re.findall(r"\{\{([.0-9, -]+)\}, \{([.0-9, -]+)\}, ([.0-9]+)f\}", text)
    return [(np.fromstring(a, sep=","), np.fromstring(b, sep=","), float(c)) for a, b, c in hits]


def sample(geometry, eye, aim, fov, nx=13, ny=7):
    """Sparse 16:9 first-visible-layer survey through the existing clear panes."""
    forward = aim-eye
    focus = np.linalg.norm(forward)
    forward /= focus
    right = np.cross(forward, (0., 0., 1.))
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    half = math.tan(math.radians(.5*fov))
    rays = [forward+half*((2*(i+.5)/nx-1.)*right+(2*(j+.5)/ny-1.)*(9./16.)*up)
            for i, j in product(range(nx), range(ny))]
    ends = eye+1.45*focus*np.array(rays)
    low, high = np.minimum(eye, ends.min(0)), np.maximum(eye, ends.max(0))
    scene = []
    for name, triangles in geometry(low, high, False):
        if name.endswith("_glass"):
            continue
        lo, hi = triangles.min(1), triangles.max(1)
        keep = ((lo <= high) & (hi >= low)).all(axis=1)
        if keep.any():
            scene.append((name, triangles[keep].astype(float), lo[keep], hi[keep]))
    hits = []
    for end in ends:
        a, b = np.minimum(eye, end)-.0001, np.maximum(eye, end)+.0001
        nearest = [(1.01, "none")]
        for name, tris, lo, hi in scene:
            subset = tris[((lo <= b) & (hi >= a)).all(axis=1)]
            distances = survey.rays(subset, eye, end)
            if len(distances):
                nearest.append((float(min(distances)), name))
        hits.append(min(nearest)[1])
    return hits[len(hits)//2], Counter(hits)


class ReadingSurvey(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root, cls.layer, cls.parts = reading_kit(cls)

    def geometry(self, low, high, solid):
        for i, triangles in self.city.src.query(self.site, low, high, solid):
            yield self.site["block_part_ids"][self.site["instances"][i][0]], triangles

    def test_floor_contact_and_framing(self):
        self.city = kit.compose(self.root, self.layer)
        self.site = self.city.local(plan.LIBRARY, 40.)
        lenses = views()
        self.assertEqual(len(lenses), 4)
        centre = ["mr38_crossing", terraces.CHAIR, "ma01_folio", "ma01_packet"]
        targets = [("mr38_crossing", 7), ("mr38_chairs", 20), ("mr38_returns", 17), ("mr38_launch", 8)]
        for i, (eye, aim, fov) in enumerate(lenses):
            with self.subTest(stage=464+i):
                self.assertTrue(30 <= fov <= 80)
                bottom = eye-[0., 0., 2.01]
                lo, hi = eye-[.35, .35, 1.626-.235], eye+[.35, .35, .37]
                hits = []
                for key, t in self.geometry(lo, hi, False):
                    self.assertFalse(cc.intersects(t, lo, hi), key)
                for key, t in self.geometry(bottom-.001, eye+.001, True):
                    # Test the actual collision mesh, excluding both the
                    # visual-only rug and the brushed metal stair nosings.
                    if key == "sl01_pavilion":
                        hits.extend(2.01*survey.rays(t.astype(float), eye, bottom))
                self.assertTrue(hits)
                self.assertAlmostEqual(min(hits), 1.626, places=3)
                focus, seen = sample(self.geometry, eye, aim, fov)
                self.assertEqual(focus, centre[i])
                subject, minimum = targets[i]
                self.assertGreaterEqual(seen[subject], minimum)

    def test_stage_plan_and_proof(self):
        expected = tuple(range(464, 468))
        self.assertEqual(runner.stage_plan("464-467"), expected)
        self.assertEqual(tuple(runner.ARRIVAL_PROBES["reading_survey"]), expected)
        cpp = (PRIVATE/"SpaceAutoQA.cpp").read_text()
        matches = re.findall(r'\{(\d+), TEXT\("reading_survey"\), TEXT\("([^"]+)"\), TEXT\("([^"]+)"\)', cpp)
        self.assertEqual(tuple(int(m[0]) for m in matches), expected)
        for stage, name, png in matches:
            self.assertTrue(name.startswith(stage+"_"))
            self.assertEqual(png, name+".png")
            item = dict(id=int(stage), fps=70., p99_frame_ms=17.,
                        interaction={"probed": True, "passed": True}, note="Arden Library")
            self.assertEqual(runner.evaluate_view(item)[0], "FAIL")
            item["note"] += " reading_survey=1"
            self.assertEqual(runner.evaluate_view(item)[0], "PASS")
            item["interaction"]["passed"] = False
            self.assertEqual(runner.evaluate_view(item)[0], "FAIL")
        self.assertEqual(runner.missing_arrival_probes([{"id": 466}], "reading_survey", 0), [464, 465, 467])
        self.assertEqual(runner.missing_arrival_probes([], "all", 0), [])
        self.assertEqual([x[1] for x in runner.SUITE_SHEETS if x[0] == "reading_survey" and x[-1] == (2, 2)],
                         ["sheet_98_reading_survey.jpg"])
        self.assertIn("Overlay->bShowHUD = false", cpp.split("case 464:", 1)[1].split("case 292:", 1)[0])

    def test_live_asset_and_fixture_identity(self):
        source = (PRIVATE/"SpaceMeridianReading.cpp").read_text()
        header = (PRIVATE/"SpaceMeridianReading.h").read_text()
        self.assertIn(kit.FOLDER+"/SM_%s.SM_%s", source)
        self.assertEqual(tuple(re.findall(r'TEXT\("(mr38_[a-z_]+)"\)', header)), kit.IDS)
        survey_text = (PRIVATE/"SpaceReadingSurvey.h").read_text()
        counts = re.search(r'SlotCounts\[\] = \{([0-9, ]+)\}', survey_text)
        self.assertTrue(counts)
        self.assertEqual([int(x) for x in counts[1].split(",")], [len(row["materials"]) for row in self.parts])
        weaves = re.findall(r'\{TEXT\("(MI_MR38_\w+)"\), ([.0-9]+)f\}', survey_text)
        from Tools.unreal import import_meridian_reading as importer
        self.assertEqual({name: float(size) for name, size in weaves},
                         {name: data[1] for name, data in importer.WEAVES.items()})
        masks = re.search(r'ClothMasks\[\] = \{([0-9, ]+)\}', survey_text)
        self.assertTrue(masks)
        self.assertEqual([int(x) for x in masks[1].split(",")],
                         [sum(1 << i for i, (name, _) in enumerate(weaves) if name in p["materials"])
                          for p in self.parts])
        poses = re.findall(r"\{\{([.0-9, -]+)\}, \{([.0-9, -]+)\}, \{([.0-9, -]+)\}, ([.0-9, -]+), (true|false)\}", source)
        self.assertEqual(len(poses), 5)
        for (point, aim, axis, numbers, cool), fixture in zip(poses, self.layer["lights"]):
            panel, = fixture["panels"]
            for text, name in ((point, "point"), (aim, "aim"), (axis, "axis")):
                np.testing.assert_allclose(np.fromstring(text, sep=","), panel[name], rtol=.0, atol=1.e-6)
            np.testing.assert_allclose(np.fromstring(numbers, sep=","),
                                       [panel[k] for k in ("width_m", "height_m", "lumens", "reach_m")])
            self.assertEqual(cool == "true", fixture["colour"][2] == 1.)
        seats = np.array([np.fromstring(m, sep=",") for m in
                          re.findall(r"\{([.0-9]+, [.0-9]+, [.0-9]+, [.0-9]+)\}", source)])
        np.testing.assert_allclose(seats, np.array(kit.chairs.PODS)+plan.LIBRARY, rtol=.0, atol=.0001)
        entry = (PRIVATE/"SpaceMeridianArchive.cpp").read_text()
        self.assertIn('FParse::Param(FCommandLine::Get(), TEXT("MeridianReading"))', entry)
        self.assertGreater(entry.index("SpaceMeridianReading::Apply"), entry.index('Append(Report, TEXT("lights")'))


if __name__ == "__main__":
    unittest.main()
