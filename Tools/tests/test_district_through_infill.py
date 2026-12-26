"""Ordinary gates across a city corner. Exercise the generated route, not an address list."""

from copy import deepcopy
from types import SimpleNamespace
import unittest
from unittest.mock import patch


from Tools.sites.city_gen_v2.districts import through_graph as walk
from Tools.sites.city_gen_v2.districts import through_infill as fill
from Tools.tests.test_district_through_corners import crossroads


def linked_gates(xyz):
    """A sequence of already connected streets with one registered gate per block."""
    jobs = []
    plans = []
    old = []
    for bid, gate, point in xyz:
        inner = list(point)
        inner[1] -= 4.0
        jobs.append(dict(bid=bid, walks=[[bid, 15, *point, *inner]], labels=[f"entrance {gate}"]))
        plans.append(dict(bid=bid, z=point[2]))
    for left, right in zip(jobs, jobs[1:]):
        a, b = left["bid"], right["bid"]
        x, y = left["walks"][0], right["walks"][0]
        i, j = int(left["labels"][0].split()[1]), int(right["labels"][0].split()[1])
        old.append(dict(a=a, b=b, start=i, end=j, walk=1, centre=[100.0 + a, 12.0, 0.0]))
        left["walks"].append([a, 18, *x[5:], *x[2:5], *y[2:]])
        left["labels"].append(f"crossing {a}/{i} to {b}/{j}")
    return jobs, plans, old


def square():
    # Two approaches on each side of a boulevard, linked only via the south block.
    settings, network = crossroads()
    jobs, plans, links = linked_gates(
        [(11, 0, (-6.0, 18.0, 0.006)), (12, 8, (0.0, -71.0, 0.006)), (13, 1, (6.0, 18.0, 0.006))]
    )
    for (bid, gate), path in settings.gates.items():
        jobs[bid - 11]["walks"][0][2:] = path.ravel().tolist()
    jobs[0]["walks"][1] = [
        11,
        18,
        *settings.gates[11, 0][::-1].ravel().tolist(),
        -6.0,
        -71.0,
        0.006,
        *jobs[1]["walks"][0][2:],
    ]
    jobs[1]["walks"][1] = [
        12,
        18,
        0.0,
        -75.0,
        0.006,
        0.0,
        -71.0,
        0.006,
        6.0,
        -71.0,
        0.006,
        *settings.gates[13, 1].ravel().tolist(),
    ]
    return jobs, plans, links


def connect(batch, *, changed=(), blocks=False, limit=None):
    # The world, occupancy and physical floor are small fixtures. All search,
    # projections, constraints, grading and capsule checks use the production code.
    settings, network = crossroads(open_north=not blocks, open_south=not blocks)
    district = settings.district
    district.assets = SimpleNamespace(changed=lambda: iter(changed))
    plan = SimpleNamespace(strips=settings.strips, network=lambda _: network)
    with (
        patch.object(fill.through, "read", return_value=dict(chunks=[{}])),
        patch.object(fill.survey, "load", return_value={"lanes": []}),
        patch.object(fill.through.street, "Pavements", return_value=plan),
        patch.object(fill.through.podia, "scene", return_value=district),
        patch.object(fill, "obstacles", return_value=settings.world.occupants),
    ):
        return fill.connect({}, *batch, limit=limit)


class DetourReduction(unittest.TestCase):
    def test_chooses_short_entry_across_the_real_marks_without_moving_an_existing_walk(self):
        batch = square()
        jobs, _, links = batch
        before, _, old = deepcopy(batch)
        (link,) = connect(batch)
        self.assertEqual((link["a"], link["start"], link["b"], link["end"]), (11, 0, 13, 1))
        self.assertEqual(links, [*old, link])
        self.assertEqual(jobs[1:], before[1:])
        self.assertEqual(jobs[0]["walks"][:-1], before[0]["walks"])
        self.assertEqual(link["detour"]["previous_m"], 190.0)
        self.assertEqual(link["centres"], [(0.0, 11.0, 0.0)])
        self.assertLess(link["detour"]["gate_m"], 36.0)
        row = jobs[0]["walks"][link["walk"]]
        self.assertEqual(row[:2], [11, 18])
        self.assertEqual(row[2:8], [-8.2, 18.0, 0.006, -6.0, 18.0, 0.006])
        self.assertEqual(row[-6:], jobs[2]["walks"][0][2:])
        self.assertEqual(connect(batch), [])

    def test_no_forced_route_or_partial_edit(self):
        batch = square()
        initial = deepcopy(batch)
        self.assertEqual(connect(batch, limit=0), [])
        self.assertEqual(connect(batch, blocks=True), [])
        with self.assertRaisesRegex(ValueError, "Collision changed"):
            connect(batch, changed=["rebuilt"])
        self.assertEqual(batch, initial)

    def test_an_old_zebra_or_an_unreachable_gate_is_not_a_travel_saving(self):
        batch = square()
        batch[-1][0]["centre"] = [0.0, 11.0, 0.0]
        self.assertEqual(connect(batch), [])
        jobs, plans, links = square()
        jobs[1]["walks"].pop()
        jobs[1]["labels"].pop()
        links.pop()
        self.assertEqual(connect((jobs, plans, links)), [])

    def test_distances_include_grade_and_the_exact_sill_split(self):
        jobs = [
            dict(
                bid=1,
                walks=[
                    [1, 15, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0],
                    [1, 15, 10.0, 3.0, 4.0, 10.0, 0.0, 0.0],
                    [1, 15, 1.0, 0.0, 0.0, 20.0, 0.0, 0.0],
                    [1, 15, 10.0, 3.0, 4.0, 10.0, 0.0, 0.0],
                ],
                labels=["entrance 0", "entrance 1", "walk 1", "walk 2"],
            )
        ]
        graph = walk.Streets(jobs, [dict(bid=1, z=0.0)], fill.through._gates(jobs))
        self.assertEqual(graph.measure((1, 0))[graph.nodes[1, 1]], 15.0)
        self.assertEqual(len(graph.graph), 2)

    def test_one_new_street_can_remove_the_reason_for_a_nearby_second_street(self):
        jobs, plans, _ = linked_gates(
            [(bid, 0, (x, 0.0, 0.0)) for bid, x in enumerate([0.0, 10.0, 300.0, 310.0, 600.0])]
        )
        graph = walk.Streets(jobs, plans, fill.through._gates(jobs))

        def candidate(a, b):
            length = graph.measure((a, 0))[graph.nodes[b, 0]]
            return fill.Choice((a, 0), (b, 0), [], ((a, b, 0.0),), 35.0, length)

        single = candidate(1, 2)
        long = candidate(0, 4)
        remaining = list(fill._after(graph, [candidate(0, 3), candidate(3, 0), long], single, 35.0))
        self.assertEqual(remaining, [long])
        self.assertEqual(long.previous, 345.0)
        self.assertEqual(graph.measure((0, 0))[graph.nodes[4, 0]], 345.0)
