"""A fitted exterior, real obstacles and an occupied queue before publication."""

from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from Tools.sites.city_gen_v2.districts import pedestrian, walkways
from Tools.sites.city_gen_v2.districts.legacy_links import arcades, arcade_checks, live
from Tools.sites.city_gen_v2.urban_blocks.verify.scene import Host, Part
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import quad, scene


def deck(x, y):
    return quad((x, -8.0, 0.0), (y, -8.0, 0.0), (y, 8.0, 0.0), (x, 8.0, 0.0))


def wall(x, y, width):
    return quad((x, y, 0.0), (x + width, y, 0.0), (x + width, y, 1.0), (x, y, 1.0))


def role(use, x, y, a, b):
    return dict(
        use=use,
        point=[x, y, 0.0],
        approach=[a, b, 0.0],
        seat_height=0.0,
        facing=[0.0, -1.0 if use == "staff" else 1.0, 0.0],
    )


def occupied(*, gap=False, detached=False, blocked=False, incorrect=False):
    p = [0.0, 0.0, 0.0, 0.0]
    k = "tn50_dive"
    host = SimpleNamespace(
        address=91,
        bid=12,
        key="tower",
        pose=p,
        portals=lambda: [(-4.0, -3.0, 0.00001 if detached else 0.0)],
        xyz=lambda *pt: pt,
    )
    slots = [
        role("customer", 0.0, 0.22, 0.0, 0.0),
        role("queue", 0.32, -0.88, 0.32, -1.33),
        role("staff", 0.0, 1.53, 0.58, 1.53),
    ]
    place = dict(
        id="12/arcade/91/0",
        block=12,
        walk=0,
        kind="counter",
        slots=slots,
        district="east",
        trade="exchange",
        wealth=0.2,
        seediness=0.1,
        day=0.7,
        night=0.7,
    )
    job = dict(
        bid=12,
        placements=[[k, p]],
        activity=[place],
        counters=[[1, k]],
        labels=["91.0 " + k + " booth", k + " at counter", "arcade 91"],
        walks=[
            [12, 14, 0.0, -3.0, 0.0, 0.0, -2.0, 0.0, 0.0, -1.8, 0.0, 0.0, 0.0, 0.0],
            [12, 4, 0.0, -2.18, 0.0, 0.0, 0.68, 0.0],
            [12, 15, -4.0, -3.0, 0.0, 0.0, -3.0, 0.0, 3.0, -3.0, 0.0],
        ],
    )
    index = dict(
        version=1,
        paths=[0],
        gates=[0],
        doors=[],
        retained=[],
        live_portals=[0],
        splits=[],
        stops=[],
        market=[],
    )
    data = dict(
        block_part_ids=[k],
        instances=[[0, 0, *p]],
        sections=[1],
        counters=[],
        activity=dict(version=1, places=[]),
        walks=[[12, 15, -5.0, -3.0, 0.0, -4.0, -3.0, 0.0]],
    )
    data["walkways"] = dict(pedestrian.graph(data, index), approaches=[])
    tile = deck(-8.0, 8.0) if not gap else [*deck(-8.0, -2.01), *deck(-2.0, 8.0)]
    art = wall(-0.92, 0.7, 1.84)
    if blocked:
        art.extend(wall(1.1, 0.65, 0.85))
    room = scene([*tile, *art])
    pose = [5.0, 0.0, 0.0, 0.0] if incorrect else p
    room.host = [Host(Part(k, "quarter[0]", tuple(pose), "structure"), Path("."))]
    assets = SimpleNamespace(
        files={k: Path(".")},
        triangles=lambda _: np.array(art),
        bounds=lambda _: np.array([np.min(art, axis=(0, 1)), np.max(art, axis=(0, 1))]),
    )
    district = SimpleNamespace(assets=assets, roles=["base[91]"], rows=[("tower", [0, 0, *p])])
    world = SimpleNamespace(
        district=district,
        scene=lambda _: room,
        check=lambda: None,
        occupants=SimpleNamespace(intersects=lambda _: False),
    )

    def apply():
        with (
            patch.object(arcades.geometry, "Geometry", return_value=world),
            patch.object(arcades.podia, "branches", return_value=deepcopy(job)),
        ):
            return arcades.install(data, index, [host])

    return data, index, apply


class OuterArcade(unittest.TestCase):
    def test_counter_approach_avoids_queue_and_terminates_at_real_worktop(self):
        data, index, apply = occupied()
        issued = deepcopy(data["walkways"])
        report = apply()
        self.assertFalse(report["held"])
        self.assertEqual(data["walkways"]["points"][:1], issued["points"])
        self.assertEqual(data["walkways"]["portals"], issued["portals"])
        self.assertEqual(
            arcades.verify.graph(data, index),
            {k: v for k, v in data["walkways"].items() if k != "approaches"},
        )
        (place,) = data["activity"]["places"]
        self.assertEqual([s["use"] for s in place["slots"]], ["customer", "queue", "staff"])
        for s in place["slots"]:
            self.assertIn(tuple(s["approach"]), live.quarter_nodes(data))
        ((probe, key),) = data["counters"]
        self.assertEqual(key, "tn50_dive")
        self.assertNotIn(probe, index["paths"])
        row = data["walks"][probe]
        self.assertIn(tuple(row[2:5]), walkways._points(data["walks"][place["walk"]]))
        self.assertEqual(row[-3:], [0.0, 0.68, 0.0])
        self.assertLess(row[-6], -0.3)
        before = deepcopy((data, index))
        with self.assertRaisesRegex(ValueError, "Duplicate tower activity"):
            apply()
        self.assertEqual(before, (data, index))

    def test_no_proximity_weld_or_unproved_bridge(self):
        for condition in ("gap", "detached"):
            data, index, apply = occupied(**{condition: True})
            before = deepcopy((data, index))
            self.assertTrue(apply()["held"])
            self.assertEqual(before, (data, index))

    def test_neighbouring_identical_worktop_cannot_stand_in(self):
        data, index, apply = occupied(incorrect=True)
        self.assertTrue(apply()["held"])
        self.assertEqual(data["activity"]["places"], [])
        self.assertEqual(index["doors"], [])
        self.assertEqual(data["counters"], [])

    def test_blocked_employee_passage_does_not_cancel_the_customer(self):
        data, index, apply = occupied(blocked=True)
        report = apply()
        self.assertTrue(report["held"])
        self.assertEqual(report["summary"]["slots"], dict(customer=1, queue=1))
        self.assertEqual(len(index["doors"]), 1)
        self.assertEqual(len(data["counters"]), 1)

    def test_posture_rests_on_own_cushion_clear_of_the_back(self):
        host = SimpleNamespace(address=91)
        back = wall(-0.65, -0.22, 1.3)
        top = quad((-0.48, -0.2, 0.5), (0.48, -0.2, 0.5), (0.48, 0.35, 0.5), (-0.48, 0.35, 0.5))
        for supports in ([], top):
            room = scene([*deck(-8.0, 8.0), *back, *supports])
            room.host = [Host(Part("tower", "base[91]", (0.0, 0.0, 0.0, 0.0), "structure"), Path("."))]
            seat = dict(role("seat", 0.0, 0.0, 0.0, 1.6), seat_height=0.5)
            shifted = arcade_checks._seat(room, host, seat)
            if supports:
                self.assertGreaterEqual(shifted, 120)
                self.assertLessEqual(shifted, 200)
                self.assertEqual(seat["approach"], [0.0, 1.6, 0.0])
            else:
                self.assertIsNone(shifted)
