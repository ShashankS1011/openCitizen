"""Meridian rollout tests using small surveys and the real pavement emitter."""

from __future__ import annotations

from itertools import islice
import unittest
from unittest.mock import patch

from Tools.sites.city_gen_v2.districts import growth


def street(*, stairs=False):
    edges = [((x, 0), (x + 52, 0)) for x in (-52, 0, 52)]
    edges += [((x, y), (x, y + 52)) for x in (0, 52) for y in (-52, 0)]
    roads = [
        dict(
            p0=[*a, 0],
            p1=[*b, 0],
            width_m=10.0,
            sidewalk_m=3.0,
            is_bridge=False,
            is_stair=stairs,
            has_center_channel=False,
        )
        for a, b in edges
    ]
    return dict(chunks=[dict(streets=roads)])


class Marks(unittest.TestCase):
    def test_only_live_gates_at_matched_kerbs_on_the_correct_level(self):
        rows = {
            9: dict(entries=[[7, 17.0, 7.0, 0.16, 0.0, 1.0, 0.0, True]]),
            14: dict(entries=[[4, 20.0, -7.0, 0.16, 0.0, -1.0, 0.0, True]]),
        }
        links = {9: {14}, 14: {9}}
        mark = growth._crossings(street(), rows, links)[9, 14]
        self.assertEqual((mark.start, mark.end), (7, 4))
        self.assertGreater(mark.metres, 14.0)
        self.assertAlmostEqual(mark.centre[1], 0.0)
        self.assertEqual(growth._crossings(street(stairs=True), rows, links), {})
        for index, value in ((3, 6.0), (5, 1.0), (7, False)):
            with self.subTest(index=index):
                original = rows[14]["entries"][0][index]
                rows[14]["entries"][0][index] = value
                self.assertEqual(growth._crossings(street(), rows, links), {})
                rows[14]["entries"][0][index] = original


def fixture(base=(1, 2), *, reverse=False, blocked=()):
    # The older survey only lists the 1→6 frontage on one side. The
    # original connection 1→2 has its own signed route, no new mark.
    edges = [(1, 2), (1, 3), (2, 3), (1, 4), (2, 4), (4, 5), (1, 6), (1, 7), (1, 113), (1, 729)]
    rows = {
        i: dict(bid=i, zone="port", area=4000.0, rail=0.0, reach=2000.0, adjacent=[])
        for i in (1, 2, 3, 4, 5, 6, 7, 8, 113, 729)
    }
    briefs = {i: dict(form="edge" if i == 7 else "court") for i in rows}
    paths = {}
    for i, j in edges:
        rows[i]["adjacent"].append((j, 10.0, 17.0))
        if (i, j) != (1, 2) and (i, j) not in blocked:
            paths[i, j] = growth.Mark(70.0, 0, 0, (0.0, 0.0, 0.0))
    if reverse:
        rows = dict(reversed(list(rows.items())))
        for r in rows.values():
            r["adjacent"].reverse()
    with patch.object(growth.fabric, "compose", return_value=(briefs, [])), patch.object(
        growth, "_crossings", return_value=paths
    ):
        return growth.Growth(rows, base=base, world={})


class Expansion(unittest.TestCase):
    def test_fill_enclosed_then_two_sided_and_preserve_the_entire_core(self):
        plan = fixture()
        order = list(plan.order())
        self.assertEqual(order[:2], [3, 4])
        self.assertEqual(order, list(fixture(reverse=True).order()))
        self.assertEqual(set(order), {3, 4, 5, 6})
        selected = {1, 2}
        self.assertEqual(plan.select(0), (1, 2))
        for n, i in enumerate(order, start=1):
            self.assertTrue(plan.links[i] & selected)
            selected.add(i)
            self.assertEqual(plan.select(n), tuple(sorted(selected)))

    def test_defer_if_even_one_neighbour_has_no_street(self):
        plan = fixture(blocked={(2, 3)})
        self.assertEqual(plan.unmatched[3], {2})
        self.assertEqual(list(islice(plan.order(), 1)), [4])
        self.assertEqual(plan.select(3), (1, 2, 4, 5, 6))
        with self.assertRaisesRegex(ValueError, "only 3"):
            plan.select(4)

    def test_a_hold_is_not_a_bridge_or_a_street_closure(self):
        plan = fixture()
        self.assertEqual(plan.select(2, held=(4,)), (1, 2, 3, 6))
        self.assertEqual(plan.select(2, held=(5,)), (1, 2, 3, 4))
        self.assertEqual(list(plan.order(held=(3, 4, 6))), [])
        self.assertEqual(plan.select(4), (1, 2, 3, 4, 5, 6))

    def test_exact_integer_budget_and_no_reserved_or_unknown_addresses(self):
        plan = fixture()
        for count in (-1, 1.2, True, 5):
            with self.assertRaises(ValueError):
                plan.select(count)
        for site in (7, 113, 729, 9999):
            with self.assertRaises(ValueError):
                fixture((site,))
            with self.assertRaises(ValueError):
                plan.select(0, held=(site,))
        with self.assertRaises(ValueError):
            plan.select(0, held=(1,))


if __name__ == "__main__":
    unittest.main()
