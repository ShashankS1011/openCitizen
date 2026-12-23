"""Final approach controls against real triangles, slots and graph edges."""

from __future__ import annotations

from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from Tools.sites.city_gen_v2.districts import aisles, aisle_clearance as clearance, pedestrian, walkways
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import floor, quad, scene


def slot(use, approach, point):
    return dict(
        use=use, approach=approach, point=point, facing=[0.0, -1.0 if use == "staff" else 1.0, 0.0]
    )


def run(
    kind,
    slots,
    group=14,
    start=(0.0, -1.72, -0.006),
    tip=(0.0, 0.0, -0.006),
    *,
    art=(),
    extra=(),
    shared=False,
):
    p = dict(id="5/test/0", walk=0, block=5, kind=kind, slots=slots)
    row = [5, group, *start, *tip] if group == 14 else [5, group, *tip, *start]
    job = dict(
        bid=5,
        placements=[],
        activity=[p],
        labels=["venue", "entrance 0"],
        walks=[row, [5, 15, 0.0, -4.0, 0.0, *start]],
    )
    if shared:
        job["walks"].append([5, 15, 1.0, 1.0, tip[2], *tip])
        job["labels"].append("cross aisle")
    tile = quad((-8.0, -8.0, 0.0), (8.0, -8.0, 0.0), (8.0, 8.0, 0.0), (-8.0, 8.0, 0.0))
    layout = dict(instances=[], block_part_ids=[], renewal=dict(rows=[]), concourse_floors=[], walks=[])
    assets = SimpleNamespace(changed=lambda: ())
    if art:
        key = "tn50_dive"
        job["placements"].append((key, [0.0, 0.0, 0.0, 0.0]))
        layout.update(instances=[[0, 0, 0.0, 0.0, 0.0, 0.0]], block_part_ids=[key])
        assets.files = {key: "visual"}
        assets.triangles = lambda _: np.asarray(art)
        assets.bounds = lambda _: np.array([np.min(art, axis=(0, 1)), np.max(art, axis=(0, 1))])
    district = SimpleNamespace(assets=assets, scene=lambda _: scene([*tile, *extra]))
    with patch.object(aisles, "District", return_value=district):
        report = aisles.connect(layout, [job])
    layout.update(walks=job["walks"], activity=dict(places=[p]))
    index = dict(
        version=1, paths=list(range(len(layout["walks"]))), gates=[1], doors=[], retained=[], splits=[]
    )
    layout["walkways"] = pedestrian.graph(layout, index)
    return layout, aisles.audit(layout, report)


def counter():
    return [
        slot("customer", [0.0, 0.0, 0.0], [0.0, 0.22, 0.0]),
        slot("queue", [0.32, -1.33, 0.0], [0.32, -0.88, 0.0]),
        slot("staff", [0.58, 1.53, 0.0], [0.0, 1.53, 0.0]),
    ]


class Aisles(unittest.TestCase):
    def test_queue_and_worker_split_before_service(self):
        layout, r = run("counter", counter())
        self.assertEqual(r["indexed"], {"customer": 1, "queue": 1, "staff": 1})
        self.assertEqual((r["aligned"], r["bends"], r["branches"]), (1, 1, 2))
        self.assertFalse(r["withheld"])
        self.assertEqual(layout["walks"][0][-3:], [0.0, 0.0, 0.0])
        for row in layout["walks"][2:]:
            self.assertIn(tuple(row[-3:]), walkways._points(layout["walks"][0]))
            self.assertNotEqual(row[-3:], [0.0, 0.0, 0.0])

    def test_rendered_stock_and_real_proxy_both_veto_a_staff_link(self):
        wall = quad((0.8, 0.9, 0.0), (2.2, 0.9, 0.0), (2.2, 0.9, 2.0), (0.8, 0.9, 2.0))
        for obstruction in (dict(art=wall), dict(extra=wall)):
            _, r = run("counter", counter(), **obstruction)
            self.assertEqual(r["indexed"], {"customer": 1, "queue": 1})
            self.assertEqual(r["withheld"][0][:3], ["5/test/0", 2, "staff"])
            if "art" in obstruction:
                self.assertEqual(r["withheld"][0][3], ["art tn50_dive"])

    def test_paired_seats_keep_the_common_landing_and_stop_before_cushions(self):
        slots = [slot("seat", [x, 0.0, 0.0], [x, 1.1, 0.0]) for x in (-0.45, 0.45)]
        layout, r = run("bench", slots, group=15, tip=(0.0, 0.0, 0.034))
        self.assertEqual(r["indexed"], {"seat": 2})
        self.assertEqual(r["branches"], 2)
        for i, row in enumerate(layout["walks"][2:]):
            self.assertEqual(row[2:5], slots[i]["approach"])
            self.assertEqual(row[-3:], [0.0, 0.0, 0.034])
        slots[0]["approach"][2] = 0.00001
        with self.assertRaisesRegex(ValueError, "Unsigned activity"):
            aisles.audit(layout, r)

    def test_another_occupied_seat_stays_reserved(self):
        slots = [
            slot("seat", [-0.6, 0.0, 0.0], [-0.6, 1.1, 0.0]),
            slot("seat", [0.8, 0.0, 0.0], [-0.58, 0.12, 0.0]),
        ]
        _, r = run("bench", slots, group=15)
        self.assertEqual(r["withheld"][0], ["5/test/0", 0, "seat", ["occupied seat"]])

    def test_full_footprint_and_continuous_support(self):
        path = np.array([[-1.0, 0.0, 0.0], [1.0, 0.0, 0.0]])
        self.assertFalse(clearance.supported(scene(floor(-2, 2)), path))
        self.assertEqual(clearance.supported(scene(floor(-2, 0.42) + floor(0.43, 2)), path), "gap")
        self.assertEqual(clearance.supported(scene(floor(-2, 1.31)), path), "edge")
        path[1] = [-0.98, 0.0, 0.03]
        self.assertEqual(clearance.supported(scene(floor(-2, 2)), path), "grade")

    def test_no_mutating_a_shared_knot_or_signing_fake_lifts(self):
        layout, r = run("counter", counter()[:1], shared=True)
        self.assertEqual(r["aligned"], 0)
        self.assertEqual(layout["walks"][0][-3:], [0.0, 0.0, -0.006])
        self.assertEqual(r["indexed"], {})

    def test_short_last_steps_grade_at_the_actual_floor(self):
        p = dict(slots=counter()[:1])
        seq = np.array([[0.0, 0.0, 0.034], [0.0, -0.015, 0.034], [0.0, -1.2, 0.034]])
        refs = {tuple(pt): 1 for pt in seq}
        cut, path = next(aisles._tips(p, seq, refs))
        self.assertEqual(cut, 2)
        self.assertEqual(path[:, 2].tolist(), [0.0, 0.0, 0.034])
        self.assertFalse(clearance.supported(scene(floor(-2, 2)), path))

    def test_queue_rejoins_long_street_before_the_graded_kerb(self):
        place = dict(id="market", kind="tea", slots=[
            slot("customer", [0., 0., 0.], [0., .24, 0.]),
            slot("queue", [1.09, -.535, 0.], [.82, -.22, 0.]),
        ])
        # The nearest graph node is beyond the deck. Rejoin the incoming
        # straight without requiring the distant apron to be indoor flooring.
        r = np.array([[0., 0., .034], [.78264, -.56069, .034], [14.63342, .23636, .034]])
        refs = {tuple(pt): 1 for pt in r}
        occupants = clearance.Occupants([dict(activity=[place])])
        deck = scene(floor(-2., 4.))
        fits = [(cut, path) for cut, path in aisles._tips(place, r, refs)
                if not list(occupants.others(("market", 0), path)) and
                not clearance.supported(deck, path)]
        cut, path = fits[0]
        self.assertEqual(cut, 1)
        anchor = r[1] + (r[2]-r[1])*1.5/np.linalg.norm(r[2, :2]-r[1, :2])
        np.testing.assert_allclose(path[-1], anchor, atol=1.e-5)
        self.assertTrue(any(not clearance.supported(deck, branch) and
                            not list(occupants.others(("market", 1), branch))
                            for branch in aisles._branches(place, place["slots"][1], path)))
        refs[tuple(r[1])] += 1
        self.assertTrue(all(np.array_equal(path[-1], r[cut]) for cut, path in aisles._tips(place, r, refs)))

    def test_perpendicular_entry_divides_before_the_market_queue(self):
        place = dict(id="market",kind="tea",slots=[
            slot("customer", [0.,0.,0.], [0.,.24,0.]),
            slot("queue", [1.09,-.535,0.], [.82,-.22,0.]),
        ])
        arrival = np.array([[0.,0.,.034], [0.,-.733,.034], [4.,-1.1,.034]])
        occupants = clearance.Occupants([dict(activity=[place])])
        old = list(occupants.others(("market",0), arrival[1:]))
        self.assertEqual(old,[("market",1,"queue")])
        self.assertFalse(list(occupants.others(("market",0), arrival[:2])))
        refs = {tuple(pt):1 for pt in arrival}
        cut,path = next(aisles._tips(place,arrival,refs))
        self.assertEqual(cut,2)
        self.assertFalse(list(occupants.others(("market",0), path)))
        self.assertFalse(clearance.supported(scene(floor(-2,5)),path))
