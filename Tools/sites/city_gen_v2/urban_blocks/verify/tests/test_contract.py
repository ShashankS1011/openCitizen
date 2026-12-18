"""Exercise real GLB decoding, transforms, route contracts and negative controls."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from ....quarters import survey
from ...plans import Axis, Let, PITCH, RISE, RUN, STAIR, TREAD
from .. import (
    Camera,
    Scene,
    Trace,
    camera_check,
    design,
    exposures,
    paths,
    rails,
    replay,
    validate,
    validate_many,
)
from ..assembly import Instances, Manifest
from ..context import active_city, previous_views
from ..layout import coverage, other_placements
from ..scene import Frame, Part
from ..sources import annotation, source_policy
from .test_geometry import floor, quad


def mesh(path, faces):
    """One indexed glTF binary mesh with the generator's metre and axis conventions."""
    vertices = np.array(faces, dtype="<f4").reshape(-1, 3)[:, [0, 2, 1]].copy()
    vertices[:, 2] *= -1
    index = np.arange(len(vertices), dtype="<u4")
    buf = vertices.tobytes() + index.tobytes()
    doc = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
        "buffers": [{"byteLength": len(buf)}],
        "bufferViews": [
            {"buffer": 0, "byteLength": vertices.nbytes},
            {"buffer": 0, "byteOffset": vertices.nbytes, "byteLength": index.nbytes},
        ],
        "accessors": [
            {
                "bufferView": 0,
                "componentType": 5126,
                "count": len(vertices),
                "type": "VEC3",
                "min": vertices.min(0).tolist(),
                "max": vertices.max(0).tolist(),
            },
            {"bufferView": 1, "componentType": 5125, "count": len(index), "type": "SCALAR"},
        ],
    }
    meta = json.dumps(doc).encode()
    meta += b" " * (-len(meta) % 4)
    size = 28 + len(meta) + len(buf)
    path.write_bytes(
        struct.pack("<4sIII4s", b"glTF", 2, size, len(meta), b"JSON")
        + meta
        + struct.pack("<I4s", len(buf), b"BIN\0")
        + buf
    )


def wall(x, low=0.0, high=1.2):
    return quad((x, -2, low), (x, 2, low), (x, 2, high), (x, -2, high))


def room():
    a = floor(-2, 2, -2, -2) + floor(-2, 2, 2, 2) + wall(-2, -2, 2) + wall(2, -2, 2)
    return a + np.asarray(a[4:])[:, :, [1, 0, 2]].tolist()


class Contracts(unittest.TestCase):
    def setUp(self):
        data = tempfile.TemporaryDirectory()
        self.addCleanup(data.cleanup)
        self.root = Path(data.name)
        self.town = SimpleNamespace(bid=712, ground=2.3, basis=Axis(12.0, -5.0, 16.0))
        self.key = "tn50_test_counter"
        self.booth = self.put(self.key, floor(-4, 4) + wall(1.2))
        self.points = ((-1.0, 0.0, 0.0), (1.0, 0.0, 0.0))
        self.approach = Trace.counter("books", self.points, self.key)
        self.foot = Trace("route", "lane", self.points)
        pts = Frame(self.town).site(self.points).flatten().tolist()
        self.tape = {"walks": [[7, 4, *pts], [712, 4, *pts]], "counters": [[1, self.key]]}

    def put(self, name, faces, solid=True):
        mesh(self.root / f"{name}.glb", faces)
        if solid:
            mesh(self.root / f"{name}_c.glb", faces)
        return Let(name, Axis(0.0, 0.0, 0.0), 0, "structure", "bay")

    def scene(self, *parts, ground=False):
        return Scene(self.town, iter(parts or [self.booth]), folders=[self.root], ground=ground)

    def test_read_tape_and_rotated_frame(self):
        frame = Frame(self.town)
        np.testing.assert_allclose(frame.local(frame.site(self.points)), self.points, atol=1e-10)
        report = validate(
            self.town,
            iter([self.booth]),
            folders=[self.root],
            ground=False,
            extra=[self.approach],
            layout=self.tape,
        )
        self.assertEqual(report["status"], "ok")
        for phase in ("design", "replay"):
            ranges = report[phase]["counters"]
            self.assertEqual(ranges["tested"], 1)
            self.assertAlmostEqual(ranges["nearest_m"], 0.56, places=5)
        self.assertEqual(report["replay"]["route_count"], 1)
        self.assertEqual(report["replay"]["floor_samples"], 4)
        self.assertEqual(report["scene"]["triangles"], 4)
        self.assertEqual(report["scene"]["colliders"], 1)
        json.dumps(report, allow_nan=False)

    def test_wrong_mesh_in_front_of_service(self):
        other = self.put("test_shelf", wall(1.04))
        scene = self.scene(self.booth, other)
        (issue,) = replay(scene, self.tape)["failures"]
        self.assertEqual(issue["kind"], "reach")
        self.assertEqual(issue["label"], 1)
        self.assertIn("test_shelf", issue["owner"])
        self.assertAlmostEqual(issue["distance_m"], 0.4, places=5)
        self.assertEqual(design(scene, [self.approach])["counters"]["missed"], 1)

    def test_collision_reuse_and_original_locations(self):
        other = self.put("test_gate", wall(0.3))
        data = {
            "walks": self.tape["walks"] + [[712, 4, *self.tape["walks"][1][2:]]],
            "counters": [[1, self.key], [2, self.key]],
        }
        answer = replay(self.scene(self.booth, other), data, group=4)
        self.assertEqual(answer["sweeps_blocked"], 2)
        self.assertEqual(answer["distinct_sweeps"], 1)
        (blocked,) = [r for r in answer["failures"] if r["kind"] == "blocked"]
        self.assertEqual([x["index"] for x in blocked["routes"]], [1, 2])
        self.assertEqual([x["section"] for x in blocked["routes"]], [5, 5])
        json.dumps(answer, allow_nan=False)

    def test_tape_integrity(self):
        scene = self.scene()
        for counters in ([[1, "untagged"]], [[2, self.key]], [[1, self.key], [1, self.key]]):
            with self.assertRaises(ValueError):
                replay(scene, dict(self.tape, counters=counters))
        with self.assertRaises(ValueError):
            replay(scene, self.tape, group=99)
        with self.assertRaises(ValueError):
            replay(scene, {"walks": [[712, 4, 0.0, 0.0, 1.0, 0.0]]})
        pts = scene.frame.site([[0.0, 0.0, 0.28], [0.35, 0.0, 0.28]])
        answer = replay(scene, {"walks": [[712, 4, *pts.flatten().tolist()]]})
        self.assertEqual(answer["steps_lost"], 2)
        self.assertEqual(answer["failures"][0]["kind"], "unsupported")

    def test_matching_instances_by_full_pose(self):
        scene = self.scene()
        _, xyz = scene.site_rows[0]
        rows = [[1, 4, *xyz], [0, 4, *xyz]]
        data = {"instances": rows, "block_part_ids": [self.key, "adjacent"]}
        self.assertEqual(other_placements(scene, data), [("adjacent", rows[0])])
        with self.assertRaises(ValueError):
            other_placements(scene, dict(data, instances=rows + [rows[1]]))
        rows[1][2] += 0.01
        with self.assertRaises(ValueError):
            other_placements(scene, data)

    def test_missing_proxy_and_export_drift(self):
        path = self.root / f"{self.key}_c.glb"
        stale = self.root / "inventory.json"
        stale.write_text(json.dumps({"parts": [{"id": self.key, "collision_triangles": 90}]}))
        scene = self.scene()
        self.assertIn("count differs", str(scene.summary()["notes"]))
        path.unlink()
        self.assertIn("Source changed", str(scene.summary()["notes"]))
        report = validate(
            self.town, [self.booth], folders=[self.root], ground=False, extra=[self.foot]
        )
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual(report["scene"]["missing"], {self.key: 1})
        self.assertIn("floor", [f["kind"] for f in report["failures"]])
        json.dumps(report, allow_nan=False)

    def test_inactive_visual_continuous_eye_sweep(self):
        post = self.put("tester_grade", wall(0.011, 1.0, 2.0), solid=False)
        canopy = self.put("nl41_cape_test", wall(0.37, 3.0, 5.0), solid=False)
        scene = self.scene(self.booth, post, canopy)
        self.assertEqual(scene.summary()["categories"], {"visual_only": 2, "collision": 1})
        cam = Camera("plan", ((-1.0, 0.0, 1.64), (1.0, 0.0, 1.64)), seconds=1.0)
        (issue,) = camera_check(scene, [cam])["failures"]
        self.assertEqual(issue["kind"], "camera")
        self.assertAlmostEqual(issue["distance_m"], 0.0)
        self.assertIn(post.key, issue["owner"])
        result = design(scene, [self.approach])
        self.assertFalse(result["failures"])
        self.assertTrue(result["visual_only"]["unexpected"])

    def test_ground_support_and_rotated_placement(self):
        deck = self.put("test_floor", floor(-5, 5))
        barrier = self.put("test_pin", wall(0.0, 0.0, 3.0))
        turned = Let(barrier.key, Axis(0.0, 1.2, 90.0), 0, "structure", "corner")
        target = Trace("walk", "sill", ((-1.0, -0.5, 0.0), (0.8, -0.5, 0.0)))
        ground = [(deck.key, (0.0, 0.0, 0.0, 0.0), 1.0)]
        self.assertFalse(design(self.scene(turned, ground=ground), [target])["failures"])
        crossed = design(self.scene(barrier, ground=ground), [target])
        self.assertEqual(crossed["failures"][0]["kind"], "body")
        self.assertEqual(design(self.scene(turned), [target])["failures"][0]["kind"], "floor")

    def test_survey_matches_group_twelve(self):
        scene = self.scene()
        x, y, z, u, v, w = self.tape["walks"][1][2:]
        shot = [425, 712, x, y, z + 1.64, u, v, w + 1.64, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 75.0, z]
        tape = {
            "survey": [shot],
            "walks": [[712, 12, x, y, z, u, v, w]],
            "survey_walks": [[425, 20.0, x, y, z, u, v, w]],
        }
        (cam,) = exposures(scene, tape)
        self.assertEqual(cam.name, "425")
        np.testing.assert_allclose(cam.array()[0], (-1, 0, 1.64), atol=1e-10)
        tape["survey_walks"][0][-1] += 0.01
        with self.assertRaises(ValueError):
            list(exposures(scene, tape))

    def test_inherited_enclosure(self):
        # A distant camera may sit *inside* another building. Its centre
        # clears all of our project meshes but the view is unusable.
        self.put("test_tower", room(), solid=False)
        scene = self.scene()
        x, y, z = scene.frame.origin
        rows = [("test_tower", [0, 0, x, y, z, scene.frame.angle])]
        tree = s.STRtree([s.box(x - 3, y - 3, x + 3, y + 3)])
        cams = [
            Camera("buried", ((0.0, 0.0, 0.0),), (30.0, 0.0, 0.0)),
            Camera("outside", ((5.0, 0.0, 0.0),), (-30.0, 0.0, 0.0)),
        ]
        result, issues = previous_views(
            scene, cams, rows, tree, np.array([z - 2]), np.array([z + 2])
        )
        self.assertEqual(result["buried"]["early_hits"], 15)
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0]["kind"], "camera_enclosed")
        self.assertEqual(issues[0]["label"], "buried")
        self.assertAlmostEqual(issues[0]["first_m"], 2.0)

    def test_source_annotations(self):
        visual, proxy = Path("part.glb"), Path("part_c.glb")
        self.assertEqual(source_policy({"collision_triangles": 0}, visual, None), "visual_only")
        self.assertEqual(source_policy({"glass": True}, visual, None), "visual_only")
        self.assertEqual(source_policy({"collision_triangles": 381}, visual, None), "missing")
        self.assertEqual(source_policy({}, visual, None), "missing")
        self.assertEqual(source_policy({"collision_triangles": 0}, None, None), "missing")
        self.assertEqual(source_policy({}, visual, proxy), "collision")
        self.assertEqual(source_policy({}, None, proxy), "collision_only")
        self.assertEqual(annotation({"routes": []}, "court"), "sealed")
        self.assertEqual(annotation({"routes": [{"role": "arcade"}]}, "court"), "traversable")
        self.assertEqual(annotation({"glass": True}, "overlay"), "glass")
        self.assertEqual(annotation({}, "machine"), "non_interior")
        for spec in (
            {"collision_triangles": -1},
            {"collision_triangles": 80, "glass": True},
            {"id": "nl41_cape32"},
            {"id": "mk47_a"},
            {"id": "new_grade"},
        ):
            with self.assertRaises(ValueError):
                source_policy(spec, visual, proxy)

    def test_ports_do_not_generate_aisles_in_sealed_rooms(self):
        from ....tenants50.catalogue import UNITS

        p = Axis(3.0, 9.0, 90.0)
        shop = Let("tn50_chart", p, 0, "booth", "corner")
        sealed = Let("nl41_ice", p, 0, "booth", "plant")
        trim = Let("test_trim", p, 0, "structure", "plenum")
        _, _, x, _, depth = UNITS["chart"]
        self.town.ports = [(0, p.xy(x, -1.35), "tn50_chart", "corner")]
        source = SimpleNamespace(
            town=self.town,
            block=712,
            notes=[],
            parts=[],
            spec={
                "tn50_chart": dict(
                    routes=[dict(points=[[x, 0, 0.04], [x, depth, 0.04]])], exits=[]
                ),
                "nl41_ice": dict(routes=[], exits=[]),
                "test_trim": dict(routes=[], exits=[]),
            },
        )
        source.parts = list(map(Part.read, [shop, sealed, trim]))
        passed = list(paths(source))
        self.assertEqual([route.kind for route in passed], ["counter", "gate"])
        self.assertFalse(source.notes)
        np.testing.assert_allclose(passed[0].points[-1], (*p.xy(x, depth - 0.68), 0.0))
        np.testing.assert_allclose(passed[0].points[0], passed[1].points[-1])

    def test_stale_signature_with_same_proxy_count(self):
        visual = self.root / f"{self.key}.glb"
        proxy = self.root / f"{self.key}_c.glb"
        signed = hashlib.sha256(visual.read_bytes() + proxy.read_bytes()).hexdigest()
        item = {"id": self.key, "signature": signed, "collision_triangles": 4}
        (self.root / "inventory.json").write_text(json.dumps({"parts": [item]}))
        self.assertFalse(self.scene().summary()["notes"])
        mesh(proxy, floor(-4, 4) + wall(1.21))
        self.assertIn("signature differs", str(self.scene().summary()["notes"]))

    def test_dropped_or_stale_counters(self):
        scene = self.scene()
        tape = dict(self.tape, architecture=[{"block": 712, "instances": 1, "destinations": 1}])
        self.assertEqual(coverage(scene, tape, [self.approach])["services"], 1)
        with self.assertRaises(ValueError):
            coverage(scene, dict(tape, counters=[]), [self.approach])
        tape["walks"][1][-2] += 0.05
        with self.assertRaises(ValueError):
            coverage(scene, tape, [self.approach])

    def test_concourse_and_hidden_legacy_rows(self):
        active = [
            ("hidden", [9, 7]),
            ("retired", []),
            ("urb_transit_hub_plaza_48m", [1, 1, 7.0, 4.0, 3.0, 0.0]),
        ]
        with (
            patch.object(survey, "load", return_value={}),
            patch.object(survey, "instances", return_value=(active, [])),
        ):
            data = {"concourse_floors": [[2, 7.0, 4.0, 3.0, 0.0, 2.0]]}
            (updated,) = active_city(data)
            self.assertEqual(updated[1][4], 2.0)
            with self.assertRaises(ValueError):
                active_city(data)

    def test_ground_covers_long_approach(self):
        deck = self.put("test_west_quay", floor(-5, 5))
        trace = Trace("arrival", "west", ((-71.0, 0.0, 0.0), (-69.0, 0.0, 0.0)))
        ground = [(deck.key, (-70.0, 0.0, 0.0, 0.0), 1.0)]
        report = validate(
            self.town, [self.booth], ground=ground, folders=[self.root], extra=[trace]
        )
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["scene"]["ground"], [deck.key])

    def test_whole_route_clearance_does_not_change_engine_probe(self):
        pin = self.put(
            "test_post",
            quad(
                (0.001, 0.433, 0.7), (0.002, 0.433, 0.7), (0.002, 0.433, 1.1), (0.001, 0.433, 1.1)
            ),
        )
        line = Frame(self.town).site(((-1.0, 0.0, 0.0), (0.6, 0.0, 0.0)))
        tape = {"walks": [[712, 12, *line.flatten().tolist()]]}
        report = validate(
            self.town,
            [self.booth, pin],
            folders=[self.root],
            ground=False,
            layout=tape,
            group=12,
            journeys=True,
        )
        self.assertEqual(report["replay"]["sweeps_blocked"], 0)
        self.assertEqual(report["status"], "issues")
        collisions = report["failures"]
        self.assertEqual(len(collisions), 1)
        self.assertEqual(collisions[0]["phase"], "journeys")
        self.assertIn(pin.key, collisions[0]["owner"])
        self.assertAlmostEqual(collisions[0]["penetration"], 0.057, places=5)

    def test_flight_slopes_guard_ownership_and_intrusion(self):
        half = RISE * TREAD / 2
        knots = (
            (-1.2, 0.0),
            (0.0, 0.0),
            (half, PITCH / 2),
            (RUN - half, PITCH / 2),
            (RUN, PITCH),
            (RUN + 1.2, PITCH),
        )
        decks = []
        for (x, z), (u, w) in zip(knots, knots[1:]):
            decks.extend(floor(x, u, z, w))

        def guard(y):
            panels = []
            for (x, z), (u, w) in zip(knots, knots[1:]):
                panels.extend(quad((x, y, z), (u, y, w), (u, y, w + 1.1), (x, y, z + 1.1)))
            return panels

        axis = Axis(0.0, 0.0, 0.0)
        self.town.stairs = [
            SimpleNamespace(axis=axis, lower=0, width=STAIR, site=s.box(0, -2, RUN, 2))
        ]
        y = STAIR * 0.5 - 0.03
        complete = self.put("test_flight_stair", decks + guard(y) + guard(-y))
        scene = self.scene(complete)
        self.assertFalse(design(scene, paths(scene))["failures"])
        self.assertFalse(rails(scene)["failures"])

        incomplete = self.put("test_broken_stair", decks + guard(y))
        missing = rails(self.scene(incomplete))["failures"]
        self.assertEqual([(r["kind"], r["side"]) for r in missing], [("guard", -1)])
        external = self.put("test_ledge", guard(y - 0.06))
        foreign = rails(self.scene(complete, external))["failures"]
        self.assertEqual([r["kind"] for r in foreign], ["rail intruder"])
        wrong = self.scene(self.put("test_wrong", decks))
        self.assertTrue(
            any(
                r["kind"] == "slope" and r["other_floor"]
                for r in design(wrong, paths(wrong))["failures"]
            )
        )

    def test_batch_measures_a_neighbor_only_where_it_is_placed(self):
        # The two block origins differ by a quarter turn and 1 m.
        first = SimpleNamespace(bid=11, ground=0.0, basis=Axis(0.0, 0.0, 0.0))
        second = SimpleNamespace(bid=12, ground=0.0, basis=Axis(1.0, 0.0, 90.0))
        paving = self.put("test_paving", floor(-3.0, 3.0))
        edge = self.put("test_neighbor", floor(-3.0, 3.0) + wall(0.0, 0.0, 2.0))
        trace_a = Trace("entry", "first", ((1.0, -0.8, 0.0), (1.0, 0.8, 0.0)))
        trace_b = Trace("entry", "second", ((1.0, -0.8, 0.0), (1.0, 0.8, 0.0)))
        marks = {11: [paving], 12: [edge]}
        result = validate_many(
            [first, second],
            lambda t: iter(marks[t.bid]),
            folders=[self.root],
            ground=False,
            extra={11: [trace_a], 12: [trace_b]},
        )
        self.assertEqual(result["status"], "issues")
        self.assertEqual(result["blocks"][12]["status"], "ok")
        (problem,) = result["blocks"][11]["failures"]
        self.assertIn(edge.key, problem["owner"])
        self.assertIn("neighbor/", problem["owner"])
        self.assertEqual(result["blocks"][11]["scene"]["neighbors"], {edge.key: 1})
        self.assertEqual(result["shared"]["assembly_rows"], 2)

    def test_multi_project_manifest_and_additions(self):
        a, b, c = (
            ["a", [0.0, 0.0, 0.0, 0.0]],
            ["b", [2.0, 3.0, 5.0, 90.0]],
            ["c", [10.0, 2.0, 0.0, 0.0]],
        )
        doc = {
            "assemblies": [{"block": 10, "placements": [a]}, {"block": 11, "placements": [b]}],
            "placements": [a, b, c],
        }
        manifest = Manifest.read(doc)
        self.assertEqual(manifest.additions, [c])
        table = Instances.drafts({10: [a]}, [manifest], [])
        self.assertEqual(table.claim([a]), {0})
        self.assertEqual(table.claim([b, c]), {1, 2})
        with self.assertRaises(ValueError):
            Manifest.read(dict(doc, placements=[a, c]))
        with self.assertRaises(ValueError):
            Manifest.read(dict(doc, placements=[a, b, c, c]))

    def test_assembly_probe_and_standalone_structure(self):
        bld = self.put("test_extra_barrier", wall(0.0))
        pose = Frame(self.town).site([0.1, 0.0, 0.0]).tolist() + [self.town.basis.angle]
        report = validate(
            self.town,
            [self.booth],
            ground=False,
            folders=[self.root],
            assembly=[(bld.key, pose)],
            extra=[self.approach],
        )
        self.assertIn(bld.key, report["scene"]["neighbors"])
        self.assertIn("body", [row["kind"] for row in report["failures"]])

    def test_venue_doors_and_connected_public_paths(self):
        venue = self.put("test_venue", floor(-4.0, 4.0))
        venue = Let(venue.key, venue.axis, 0, "venue", "bay")
        self.town.ports = [(0, (-1.17, 0.0), venue.key, "bay")]
        self.town.rooms = [("dining", self.points)]
        self.town.through = [("corridor", self.points)]
        local = {
            "id": venue.key,
            "routes": [{"role": "lobby", "points": [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0)]}],
            "exits": [{"role": "main", "point": [0.0, 0.0, 0.0], "facing": [-1.0, 0.0]}],
        }
        (self.root / "inventory.json").write_text(json.dumps({"parts": [local]}))
        sc = self.scene(venue)
        self.assertEqual([p.kind for p in paths(sc)], ["venue", "through", "room", "gate"])
        self.assertFalse(sc.notes)
        self.assertFalse(design(sc, paths(sc))["failures"])
