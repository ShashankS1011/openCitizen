"""Meridian street casts, surveyed phase and live importer contract. No editor."""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.qa.mesh_uv_report import measure
from Tools.sites.city_gen_v2.quarters import finish, paving, street_courses, survey, wards
from Tools.sites.city_gen_v2.quarters.street_courses.__main__ import stage
from Tools.sites.city_gen_v2.quarters.street_courses.beds import hosts, traffic
from Tools.sites.city_gen_v2.quarters.street_courses.cast import Course, Deck
from Tools.sites.city_gen_v2.quarters.street_courses.relief import draw
from Tools.unreal.import_meridian_paving import validate


def street(x, y, z, base=(0, 0, 0)):
    return dict(
        p0=list(base),
        p1=[x, y, z],
        is_bridge=False,
        is_stair=False,
        kind="arterial",
        width_m=20.0,
        sidewalk_m=3.8,
        has_center_channel=True,
    )


def scene():
    # Two crossings with a graded mid-block run between them and a plinth
    # for a retained fixture across the inside of the sidewalk.
    roads = [street(74, 0, 1), street(-74, 0, 0), street(0, 75, 0), street(0, -73, 0)]
    roads.extend(street(x, y, 1, (74, 0, 1)) for x, y in ((150, 0), (74, 75), (74, -75)))
    block = dict(
        block_id=5,
        district="midtown_residential",
        z=0.75,
        poly=[[10, 14], [72, 14], [72, 60], [10, 60]],
        tris=[[0, 1, 2], [0, 2, 3]],
    )
    chunk = dict(
        streets=roads,
        origin=[0.0, 0.0, 0.0],
        terraces=[block],
        plinths=[[[30, 12.1, 0.44], [33, 12.1, 0.44], 1.7, 0.43]],
    )
    return SimpleNamespace(world=dict(chunks=[chunk]), blocks=[block], poly=[s.Polygon(block["poly"])])


def rows(site, lanes=()):
    return [r for r, _ in hosts(site.world, lanes, site.blocks, site.poly)]


def flat_work(work, site):
    plan = dict(
        blocks=[],
        block_part_ids=[],
        required=[],
        cuts=[0, 0, 0],
        instances=[],
        wards=wards.document(site, wards.describe(site)),
    )
    terrain = finish.source().read_bytes()
    base = finish.packed(plan)
    (work / finish.LAYOUT.name).write_bytes(base)
    (work / finish.STAMP.name).write_text(finish.header(terrain, base))
    directory = work / "meridian_paving"
    directory.mkdir()
    mesh = Course()
    mesh["stone"].append(((10, 14, 0.75), (72, 14, 0.75), (72, 60, 0.75)))
    terrace = mesh.export("mp45_000", directory, 5)
    terrace.update(blocks=[5])
    doc = dict(
        schema=finish.SCHEMA,
        folder=paving.FOLDER,
        layout=sha256(base).hexdigest(),
        sections=dict(blocks=1),
        parts=[terrace],
    )
    (directory / finish.MANIFEST).write_bytes(finish.packed(doc))
    finish.attach(plan, doc)
    signed = work / "finished"
    signed.mkdir()
    raw = finish.packed(plan)
    (signed / finish.LAYOUT.name).write_bytes(raw)
    (signed / finish.STAMP.name).write_text(finish.header(terrain, raw))


class PublicStreets(unittest.TestCase):
    def test_exact_crease_with_twist(self):
        # A planar projection through this crease misses grade by centimetres.
        mesh = Course()
        deck = Deck(mesh, ((0, 0, 0), (12, 0, 0.4), (12, 3, 0.82), (0, 3, 0.02)), 3.0)
        deck.band(0.15, 11.05, 0.23, 2.8, "slate", tail=0.22, head=0.16)
        xyz = np.asarray(mesh["slate"])
        self.assertGreater(len(xyz), 2)
        x, y, z = xyz.transpose(2, 0, 1)
        u, v = x / 12.0, y / 3.0
        height = np.where(u >= v, (u - v) * 0.4 + v * 0.82, (v - u) * 0.02 + u * 0.82)
        np.testing.assert_allclose(z - height, 0.008, atol=1e-9)
        self.assertFalse(np.any(((u - v).min(1) < -1e-7) & ((u - v).max(1) > 1e-7)))

    def test_plinths_and_dropped_curbs(self):
        site = scene()
        active = rows(site)
        self.assertTrue(any(r.landing for r in active))
        panel = next(r for r in active if r.walk[0][:2] == (14.45, 10.0))
        self.assertTrue(panel.blocked)
        mesh = Course()
        draw(mesh, panel, wards.describe(site)[5], True)
        triangles = np.concatenate(list(mesh.values()))
        self.assertGreater(len(triangles), 70)
        bases = s.polygons(triangles[:, :, :2])
        self.assertFalse(s.intersects(bases, s.box(30, 10.4, 33, 13.8)).any())
        self.assertTrue(s.intersects(bases, s.box(36, 10.35, 48, 13.8)).any())
        site.world["chunks"][0]["station_cuts"] = [
            dict(origin=[32, 11, 0.2], ring=[[31, 9], [33, 9], [33, 12], [31, 12]])
        ]
        self.assertFalse(any(r.walk == panel.walk for r in rows(site)))

    def test_dropped_crossing_leaves_the_grade_joint_clear(self):
        # The later district crossing pass installs a structural cap at the
        # centre. Both directions must leave room for its asymmetric overlap.
        site = scene()
        mesh = Course()
        measured = next(r for r in rows(site) if r.landing and r.walk[0][:2] == (10.85, 10.0))
        draw(mesh, measured, wards.describe(site)[5], True)
        points = np.concatenate(list(mesh.values())).reshape(-1, 3)
        self.assertGreater(points[:, 1].min(), 0.20)
        self.assertLess(points[:, 1].min(), 0.65)

    def test_swept_body_including_turn_and_rear(self):
        # A corner outside both centreline samples is occupied during a turn.
        lane = dict(samples=[[27.0, 11.0, 0.35, 1.0, 0.0], [31.0, 14.0, 0.39, 0.0, 1.0]])
        sweep = traffic([lane])
        self.assertTrue(len(sweep.query(s.Point(24.1, 10.0), predicate="intersects")))
        self.assertTrue(len(sweep.query(s.Point(30.0, 15.9), predicate="intersects")))
        self.assertTrue(len(sweep.query(s.Point(28.8, 13.0), predicate="intersects")))
        site = scene()
        self.assertFalse(any(r.walk[0][:2] == (14.45, 10.0) for r in rows(site, [lane])))

    def test_materials_masks_and_deterministic_export(self):
        from Tools.sites.city_gen_v2.quarters.surface_masks import _paint

        site = scene()
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)

            def run():
                return street_courses.build(site, wards.describe(site), folder, active={5}, lanes=[])

            a = run()
            self.assertEqual(a, run())
            self.assertTrue(a)
            for part in a:
                self.assertFalse(part["blocks"])
                self.assertEqual(part["reference"], 5)
                path = folder / (part["id"] + ".glb")
                self.assertFalse((folder / (part["id"] + "_c.glb")).exists())
                self.assertFalse(_paint(path.read_bytes(), paving=True, restore=False))
                self.assertFalse(
                    any(
                        g[k]
                        for g in measure(path).values()
                        for k in (
                            "flat_xyz",
                            "flat_uv",
                            "nanite_flat",
                            "nanite_reversed",
                            "nanite_distorted",
                        )
                    )
                )

    def test_complete_signed_stage_and_stale_input(self):
        site = scene()
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            flat_work(work, site)
            world = work / "geometry.json"
            world.write_bytes(finish.packed(site.world))
            with (
                patch.object(survey, "GEOMETRY", world),
                patch.object(survey, "load", return_value={"lanes": []}),
            ):
                out = work / "first"
                sectors = stage(work, out)
                self.assertTrue(sectors)
                signed = out / "finished" / finish.LAYOUT.name
                pages = out / "meridian_paving"
                actual = validate(pages, signed)
                self.assertEqual(actual[1:], sectors)
                self.assertEqual(json.loads(signed.read_bytes())["cuts"], [len(actual)] * 3)
                self.assertEqual(
                    (pages / "mp45_000.glb").read_bytes(), (work / pages.name / "mp45_000.glb").read_bytes()
                )
                with self.assertRaises(ValueError):
                    stage(work, out)
                (work / finish.STAMP.name).write_text("stale")
                with self.assertRaisesRegex(ValueError, "Stale"):
                    stage(work, work / "second")
                self.assertFalse((work / "second").exists())


if __name__ == "__main__":
    unittest.main()
