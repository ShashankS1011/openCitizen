"""Overhead lines: fit, air, support, headroom and the signed street batch."""

from __future__ import annotations

import copy
from math import hypot
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from Tools.sites.city_gen_v2.districts import washlines
from Tools.sites.city_gen_v2.districts.roadside import fittings
from Tools.sites.city_gen_v2.districts.washlines import bodies, frame, hardware, spacing, veto
from Tools.sites.city_gen_v2.quarters.publish import packed, read
from Tools.sites.city_gen_v2.urban_blocks import kit

DATA = dict(renewal=dict(rows=[]), concourse_floors=[], block_part_ids=["left", "right", "roof"], instances=[])


def span(gap=8.7, style="hem", z=14.0, turn=0.0, y=0.0, block=7):
    """Across an alley along Y, optionally oblique."""
    shift = gap * np.tan(np.radians(turn))
    return frame.Span(
        block,
        frame.Anchor(4, -gap / 2, y - shift / 2, 1.0, 0.0),
        frame.Anchor(5, gap / 2, y + shift / 2, -1.0, 0.0),
        z, (0.0, y, 8.0), style,
    )


def slab(folder, name, centre, size):
    m = kit.studio()
    m.box(*centre, *size, m.slate, True)
    kit.export(m, name, folder, study=True)


class Town:
    """The few parts of verify.Sources that the veto reads."""

    def __init__(self, folder):
        from Tools.sites.city_gen_v2.urban_blocks.verify.sources import Sources

        self.real = Sources([folder])
        self.files = self.real.files

    def bounds(self, path):
        return self.real.bounds(path)

    def watch(self, path):
        self.real.watch(path)


class OverheadLines(unittest.TestCase):
    def test_every_chord_reaches_both_walls_with_whole_parts(self):
        for chord in np.arange(4.0, 13.99, 0.13):
            for turn in (0.0, 17.0, -31.0):
                gap = chord * np.cos(np.radians(turn)) + 2 * frame.PIVOT
                # The tangent is taken between the swivels.
                q = span(gap, turn=0.0)
                a, b = q.a, q.b
                shift = chord * np.sin(np.radians(turn))
                q = frame.Span(7, a, frame.Anchor(5, b.x, b.y + shift, -1.0, 0.0), q.z, q.walk, "hem")
                self.assertAlmostEqual(chord, q.chord)
                spare = 0.5 * (q.chord - q.length)
                lap = frame.BOOMS[q.boom] - spare
                self.assertGreaterEqual(lap, frame.LAP - 1.0e-9)
                self.assertLess(lap, 0.66)
                poses = q.poses()
                self.assertEqual(5, len(poses))
                self.assertTrue(all(len(p) == 4 and -180 <= p[3] < 180 for _, p in poses))
                # The tip of each boom lies on the axis of the body.
                for name, (x, y, _, yaw) in (poses[1], poses[3]):
                    t = np.radians(yaw)
                    tip = np.array((x, y)) + frame.BOOMS[q.boom] * np.array((np.cos(t), np.sin(t)))
                    cx, cy, nx, ny, _ = q.axis()
                    self.assertAlmostEqual(0.0, (tip[0] - cx) * -ny + (tip[1] - cy) * nx, places=4)
        self.assertEqual("ub49_wash_port", span(style="duct").poses()[0][0])

    def test_kit_is_small_and_stays_in_its_proven_air(self):
        names = list(bodies.names())
        self.assertLessEqual(len(names), 30)
        self.assertTrue(all(n.startswith(frame.PREFIX) for n in names))
        with TemporaryDirectory() as directory:
            for r in bodies.export(Path(directory), names):
                with self.subTest(name=r["id"]):
                    self.assertLessEqual(r["triangles"], 5000)
                    self.assertLessEqual(len(r["materials"]), 7)
                    self.assertLessEqual(r["collision_triangles"], 24)
                    self.assertFalse(r["lights"])

    def test_the_line_is_a_catenary(self):
        line = hardware.Slack((-4.0, 0.0, 0.0), (4.0, 0.0, 0.0), 0.5)
        x, z = np.array([line.at(v)[::2] for v in np.linspace(-4, 4, 401)]).T
        self.assertAlmostEqual(-0.5, z.min(), places=6)
        slope, bend = np.gradient(z, x), np.gradient(np.gradient(z, x), x)
        ratio = (bend / np.sqrt(1.0 + slope**2))[5:-5]
        self.assertLess(np.ptp(ratio) / ratio.mean(), 0.001)

    def test_only_the_carrying_wall_may_touch_a_shoe(self):
        q = span()
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            for name, x in (("left", -5.35), ("right", 5.35)):
                slab(folder, name, (0.0, 0.0, 8.0), (2.0, 8.0, 16.0))
            slab(folder, "roof", (0.0, 0.0, 0.0), (9.0, 26.0, 0.2))
            left = ("left", [0, 0, -5.35, 0.0, 8.0, 0.0], "base[4]")
            right = ("right", [0, 0, 5.35, 0.0, 8.0, 0.0], "base[5]")

            def look(rows, method="collisions", item=q):
                with (
                    patch.object(veto.clearance, "installed", return_value=iter(rows)),
                    patch.object(veto.scene, "calibration", return_value={}),
                ):
                    stage = veto.Stage(Town(folder), DATA, (), [item])
                    return getattr(stage, method)([0])

            self.assertEqual({}, look([left, right]))
            self.assertEqual({}, look([left, right], "seated"))
            self.assertEqual({}, look([left, right], "hidden"))
            # The same wall under another address is an obstacle.
            self.assertEqual({0: "left"}, look([(*left[:2], "base[9]"), right]))
            self.assertEqual({0: "absent wall"}, look([right], "seated"))
            back = ("left", [0, 0, -5.40, 0.0, 8.0, 0.0], "base[4]")
            self.assertEqual({0: "absent wall"}, look([back, right], "seated"))
            proud = ("left", [0, 0, -5.30, 0.0, 8.0, 0.0], "base[4]")
            self.assertEqual({0: "left"}, look([proud, right]))
            for height, reason in ((11.0, "covered from the walk"), (17.0, "under a roof")):
                roof = ("roof", [0, 0, 0.0, 0.0, height, 0.0], "quarter[1]")
                self.assertEqual({0: reason}, look([left, right, roof], "hidden"))
                self.assertEqual({}, look([left, right, roof]))
            cut = ("roof", [0, 0, 0.0, 0.0, 13.2, 30.0], "quarter[1]")
            self.assertEqual({0: "roof"}, look([left, right, cut]))

    def test_headroom_over_every_walk_on_every_level(self):
        q = span(z=13.27)
        low = min(lo for _, lo, _ in q.volumes())
        across = lambda z: [np.array([(0.0, -9.0, z), (0.0, 9.0, z)])]
        self.assertEqual({}, veto.headroom([q], across(low - 3.501)))
        self.assertEqual({0: "headroom"}, veto.headroom([q], across(low - 3.499)))
        self.assertEqual({0: "headroom"}, veto.headroom([q], across(q.z)))
        self.assertEqual({}, veto.headroom([q], across(q.z + 3.0)))
        ramp = [np.array([(0.0, -9.0, low - 9.0), (0.0, 9.0, low + 2.0)])]
        self.assertEqual({0: "headroom"}, veto.headroom([q], ramp))
        self.assertEqual({}, veto.headroom([q], [np.array([(-9.0, 5.0, 12.0), (9.0, 5.0, 12.0)])]))

    def test_spacing_limits_and_repeatability(self):
        mood = SimpleNamespace(activity=0.9, wear=0.9, wealth=0.1)
        editions = {7: SimpleNamespace(block=7, mood=mood), 8: SimpleNamespace(block=8, mood=mood)}
        rows = [(9.0 - 0.1 * i, span(5.5 + 2 * (i % 5), y=1.5 * i, block=7 + (i > 20))) for i in range(40)]
        got = spacing.choose(rows, editions)
        self.assertEqual(got, spacing.choose(rows, editions))
        self.assertGreater(len(got), 2)
        for block in editions:
            self.assertLessEqual(sum(q.block == block for q in got), spacing.MOST)
        for i, a in enumerate(got):
            for b in got[i + 1 :]:
                self.assertGreaterEqual(hypot(*np.subtract(a.centre, b.centre)), spacing.GAP)
                self.assertNotEqual(a.model, b.model)

    def test_ceiling_is_relative_to_the_lot(self):
        q = span(z=13.27)
        rows = washlines.ceiling([q], 8.0)
        self.assertEqual(4, len(rows))
        self.assertAlmostEqual(13.27 - frame.SPACE["hem"][1] - 8.0, min(v for v, _ in rows))

    def test_signed_batch_can_be_added_and_removed(self):
        spans = [span(), span(10.9, "duct", y=9.0)]
        with TemporaryDirectory() as directory:
            work = Path(directory)
            folder = work / "meridian_works"
            folder.mkdir()
            poses = [["old", [0.0, 0.0, 0.0, 0.0]], ["ub49_span_70", [2.0, 0.0, 0.0, 0.0]]]
            doc = dict(assemblies=[dict(block=7, placements=poses[:1])], placements=poses, parts=[])
            source = packed(doc)
            layout = dict(
                works=fittings._digest(doc), block_part_ids=["old", "ub49_span_70"], blocks=["a", "b"],
                instances=[[i, 0, *p] for i, (_, p) in enumerate(poses)], package_count=2,
                required=["a", "b"], cuts=[1, 1, 2], luminaires=[],
            )
            manifest = folder / kit.MANIFEST

            class Kit:
                def stock(self, name, file):
                    parts = read(self.root / name / file)["parts"]
                    self.paths = {p["id"]: p["path"] for p in parts}
                    self.paired = {p["id"] for p in parts if p["collision_triangles"]}

                def lookup(self, key):
                    return self.paths[key]

                def panels(self, indices):
                    return ()

            def library(initial, roots, stairs):
                out = Kit()
                out.root = roots[0]
                return out

            seen = []
            for _ in range(2):
                manifest.write_bytes(source)
                (work / "roadside.json").unlink(missing_ok=True)
                district = SimpleNamespace(work=work, manifest=manifest, works=layout["works"], folders=(), rows={7})
                data = copy.deepcopy(layout)
                with (
                    patch.object(fittings, "Library", side_effect=library),
                    patch.object(fittings.survey, "load", return_value={}),
                ):
                    summary = washlines.install(district, data, spans)
                self.assertEqual((2, 10), (summary["spans"], summary["placements"]))
                self.assertEqual(12, len(data["instances"]))
                self.assertEqual(data["instances"][-1][2:], poses[1][1])
                current = read(manifest)
                sites = read(work / "roadside.json")["sites"]
                self.assertEqual([0, 5], [r["first"] for r in sites])
                for p in current["parts"]:
                    self.assertTrue((folder / (p["id"] + ".glb")).is_file())
                seen.append((manifest.read_bytes(), packed(data)))
                fittings.strip(current)
                self.assertEqual(source, packed(current))
            self.assertEqual(seen[0], seen[1])


if __name__ == "__main__":
    unittest.main()
