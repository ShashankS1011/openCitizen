"""The paving is scenery on surveyed walkable ground, never a second collider."""

from __future__ import annotations
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import copy
import itertools
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import parvis
from Tools.sites.city_gen_v2.districts.legacy_links import landmarks
from Tools.sites.city_gen_v2.districts.parvis import plan, survey
from Tools.sites.city_gen_v2.districts.roadside import fittings
from Tools.sites.city_gen_v2.nightlane import verify
from Tools.sites.city_gen_v2.quarters.publish import packed, read
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.tests.test_district_roadside_fittings import library


def site():
    host = SimpleNamespace(
        pose=[31.0, -12.0, 18.0, 37.0],
        portals=lambda: [(29.0, -10.0)],
        xyz=lambda x, y: (x, y, 18.0),
    )
    shell = s.box(10, -24, 52, 1)
    island = s.box(48, -10, 50, -8)
    # Leave an isolated, unreachable service roof outside the station.
    free = s.union_all([shell.difference(island), s.box(94, -6, 100, -1)])
    return survey.Forecourt(
        71, "grand_starport", (host,), s.box(10, -24, 100, 1), 18.0, shell, free
    )


def approach():
    lane = [
        71,
        15,
        13.0,
        -17.0,
        18.0,
        21.0,
        -17.0,
        18.0,
        24.0,
        -13.0,
        18.0,
        29.0,
        -10.0,
        18.0,
    ]
    # Repeated routes and a hand-target sample cannot multiply paving lights.
    return dict(
        rows=[lane, lane, [71, 15, 0.0, 0.0, -17.0, 56.0, 0.0, -17.0]],
        served=[(0, 71, "gate", 0), (1, 71, "gate", 1), (2, 71, "counter", 2)],
    )


class Plaza(unittest.TestCase):
    def test_both_receivers_and_real_height(self):
        def deck(x, z):
            return np.array(
                [
                    [(0.0, 0.0, z), (x, 0.0, z), (x, 10.0, z)],
                    [(x, 10.0, z), (0.0, 10.0, z), (0.0, 0.0, z)],
                ]
            )

        art = deck(12.0, 16.0)
        curb = deck(2.0, 16.013) + [6.0, 0.0, 0.0]
        paths = {"g": np.vstack([art, curb]), "g_c": deck(10.0, 16.0)}
        stock = SimpleNamespace(
            ground=[("g", np.zeros(3))],
            assets=SimpleNamespace(
                files=paths,
                bounds=lambda a: np.stack([a.min((0, 1)), a.max((0, 1))]),
                triangles=lambda a: a,
            ),
        )
        mask = s.box(0.0, 0.0, 12.0, 10.0)
        result = survey.supported(stock, mask, 16.0)
        self.assertTrue(result.contains(s.Point(3.0, 4.0)))
        for x in (7.0, 11.0):
            self.assertFalse(result.contains(s.Point(x, 4.0)))
        # A downward underside and a deck a step below are never receivers.
        for bad in (deck(10.0, 16.0)[:, ::-1], deck(10.0, 15.8)):
            paths["g_c"] = bad
            self.assertTrue(survey.supported(stock, mask, 16.0).is_empty)

    def test_follows_entrances_and_keeps_holes(self):
        settings = [dict(bid=71, role="coffee", pose=[45.0, -5.0, 18.0, 0.0])]
        batch = approach()
        p = plan.draw(site(), plan.lines(batch)[71], settings)
        self.assertLess(p.surface.bounds[2], 54.0)
        self.assertFalse(p.surface.covers(s.Point(49.0, -9.0)))
        self.assertTrue(p.path.contains(s.Point(19.0, -17.0)))
        self.assertTrue(p.garden.contains(s.Point(45.0, -5.0)))
        self.assertTrue(p.porches.contains(s.Point(29.0, -10.0)))
        for a, b in itertools.combinations((p.garden, p.porches, p.path, p.drains), 2):
            self.assertAlmostEqual(a.intersection(b).area, 0.0, places=4)
        self.assertTrue(p.anchors and p.circles)
        for a, b in itertools.combinations(p.anchors, 2):
            self.assertGreaterEqual(np.hypot(a.x - b.x, a.y - b.y), 2.62)
        for x, y, r in p.circles:
            self.assertTrue(p.porches.contains(s.Point(x, y).buffer(r)))

    def test_surveyed_floor_repeats_and_keeps_bounds(self):
        with TemporaryDirectory() as root:
            folder = Path(root)
            parts, poses, _ = parvis.compose([site()], approach(), [])
            name = "ub49_parvis_71_grade"
            self.assertEqual([[name, [31.0, -12.0, 18.0, 0.0]]], poses)
            (a,) = parvis.export(folder, parts)
            (b,) = parvis.export(folder, parts)
            self.assertEqual(a, b)
            self.assertEqual(a["collision_triangles"], 0)
            self.assertFalse((folder / (name + "_c.glb")).exists())
            tri = verify.faces(folder, name)
            self.assertLessEqual(tri[:, :, 2].max(), 0.031)
            self.assertGreater(tri[:, :, 2].min(), 0.005)
            # Body contacts, UV and shelf alignment survive the importer's quantization.
            quantized = np.floor(tri * 1600 + 0.5)

            def normals(f):
                return np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0])

            self.assertTrue(np.all((normals(tri) * normals(quantized)).sum(axis=1) > 0))
            surface = survey.cover(tri + np.array(poses[0][1][:3]))
            self.assertLess(surface.difference(site().free.buffer(0.03)).area, 0.01)
            self.assertGreater(surface.area, 1000.0)

    def test_one_visual_package_and_strip(self):
        with TemporaryDirectory() as root:
            work = Path(root)
            stage = work / "meridian_works"
            stage.mkdir()
            fn = stage / kit.MANIFEST
            doc = dict(
                assemblies=[dict(placements=[])],
                placements=[["ub49_span_70", [0.0, 0.0, 0.0, 0.0]]],
                parts=[],
            )
            fn.write_bytes(packed(doc))
            d = SimpleNamespace(
                work=work, manifest=fn, works=fittings._digest(doc), folders=()
            )
            data = dict(
                works=d.works,
                block_part_ids=["ub49_span_70"],
                blocks=["z"],
                instances=[[0, 0, 0.0, 0.0, 0.0, 0.0]],
                package_count=1,
                required=["z"],
                cuts=[0, 0, 1],
                luminaires=[],
                walks=[[71, 15, 0, 0, 18, 10, 0, 18]],
            )
            saved = copy.deepcopy(data)
            with (
                patch.object(fittings, "Library", side_effect=library),
                patch.object(fittings.survey, "load", return_value={}),
                patch.object(survey, "surface", return_value=[site()]),
            ):
                parvis.install(d, data, [], approach(), [])
            self.assertEqual(2, data["package_count"])
            self.assertEqual([0, 0, 2], data["cuts"])
            self.assertEqual(saved["walks"], data["walks"])
            self.assertEqual(saved["instances"], data["instances"][-1:])
            got = read(fn)
            fittings.strip(got)
            self.assertEqual(doc, got)
            for name in (
                "ub49_parvis_0_grade",
                "ub49_parvis_-1_grade",
                "ub49_parvis_11_grade_c",
                "ub49_streetlife_roadside_71_grade",
            ):
                self.assertFalse(fittings._surfacing(name))

    def test_retain_both_stair_toes(self):
        stairs = [{"bid": 71, "streets": [{"stair": 41}, {"stair": 42}]}]
        landmarks._check({71: [41, 42]}, stairs)
        stairs[0]["streets"].pop()
        with self.assertRaisesRegex(ValueError, "blocked a landmark stair"):
            landmarks._check({71: [41, 42]}, stairs)
