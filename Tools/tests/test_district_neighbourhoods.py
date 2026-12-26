"""Small exact walk and growth fixtures for the optional infill planner."""

from __future__ import annotations

import unittest
from itertools import combinations
from types import SimpleNamespace

from Tools.sites.city_gen_v2.districts import growth, neighbourhood_use, neighbourhoods


def network(base, edges, unmarked=(), reverse=False):
    pairs = [tuple(sorted(p)) for p in edges]
    unknown = {tuple(sorted(p)) for p in unmarked}
    ids = sorted({i for p in pairs for i in p} | set(base), reverse=reverse)
    links = {i: set() for i in ids}
    unmatched = {i: set() for i in ids}
    marks = {}
    for i, j in pairs:
        links[i].add(j)
        links[j].add(i)
        if (i, j) in unknown:
            unmatched[i].add(j)
            unmatched[j].add(i)
        else:
            marks[i, j] = growth.Mark(32.0, 0, 0, (0.0, 0.0, 0.0))
    return SimpleNamespace(
        base=frozenset(base),
        links=links,
        unmatched=unmatched,
        marks=marks,
        width={p: 60.0 for p in pairs},
        family={i: "courts" for i in ids},
        rows={
            i: dict(area=5000.0, rail=0.0, reach=2750.0, trade="pottery", zone="hillside_oldtown")
            for i in ids
        },
    )


def layout():
    return {
        "sections": [1, 2, 113, 701],
        "street_links": [[1, 0, 2, 1, 0]],
        "walks": [
            [1, 18, 1.0, 0.0, 1.0, 2.0, 0.0, 1.0],
            [1, 15, 1.0, 0.0, 1.0, 1.0, 1.0, 1.0],
            [3, 14, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0000001],
            [2, 14, 1.0, 1.0, 1.0, 2.0, 0.0, 1.0],
        ],
        "activity": {
            "places": [
                dict(block=1, walk=1, kind="tea"),
                dict(block=3, walk=2, kind="counter"),
                dict(block=2, walk=3, kind="haul"),
            ]
        },
        "walkways": {"points": [[0, 0, 1], [2, 1]], "edges": [0, 1]},
    }


class Visitors(unittest.TestCase):
    def test_exact_components_and_public_activity(self):
        base, streets, anchors, quiet = neighbourhood_use.survey(layout())
        self.assertEqual(base, {1, 2})
        self.assertEqual(streets, ((1, 2),))
        self.assertEqual(anchors, {3: 1})
        self.assertEqual(quiet, {2})
        joined = layout()
        joined["walkways"]["edges"].extend((1, 2))
        self.assertFalse(neighbourhood_use.survey(joined)[2])

    def test_invalid_or_detached_signed_input_is_an_error(self):
        cases = [
            lambda data: data["sections"].append(5),
            lambda data: data["walkways"].update(edges=[]),
            lambda data: data["walkways"].update(edges=[0, 3]),
            lambda data: data["walkways"]["points"].append([0, 0]),
            lambda data: data["street_links"].append([2, 1, 1, 0, 0]),
            lambda data: data["activity"]["places"][0].update(walk=-1),
            lambda data: data["walks"][1].__setitem__(2, 1.0000001),
            lambda data: data["walks"][1].__setitem__(0, 4),
        ]
        for change in cases:
            data = layout()
            change(data)
            with self.subTest(change=change), self.assertRaises(ValueError):
                neighbourhood_use.survey(data)


class Circuits(unittest.TestCase):
    def test_small_graphs_against_explicit_edge_removal(self):
        # Every connected increasing graph through five addresses.
        pairs = list(combinations(range(5), 2))
        for mask in range(1 << len(pairs)):
            edges = [p for k, p in enumerate(pairs) if mask >> k & 1]
            g = network(range(5), edges).links
            if len(neighbourhoods._reach(g, {0}, set(g))) < 5:
                continue
            single = 0
            for i, j in edges:
                g[i].remove(j)
                g[j].remove(i)
                single += len(neighbourhoods._reach(g, {0}, set(g))) < 5
                g[i].add(j)
                g[j].add(i)
            self.assertEqual(neighbourhoods._Loops(g).bridges.bit_count(), single)

    def test_a_two_block_loop_can_beat_an_arbitrary_branch(self):
        streets = [(1, 2), (2, 3), (3, 4), (4, 5)]
        edges = streets + [(1, 6), (6, 7), (7, 5), (3, 8)]
        proposal = neighbourhoods.Programme(network(range(1, 6), edges, streets), streets)
        self.assertEqual(proposal.select(2), tuple(range(1, 8)))
        self.assertEqual(proposal.select(0), tuple(range(1, 6)))
        self.assertEqual(tuple(proposal.order())[-1], 8)

    def test_the_only_entrance_to_a_long_quay_must_survive(self):
        edges = [(1, 2), (1, 3), (3, 4), (4, 5), (2, 6), (3, 6), (1, 7), (2, 7)]
        missing = [(1, 2), (3, 6), (2, 7)]

        def plan(reverse=False):
            graph = network((1, 2), list(reversed(edges)) if reverse else edges, missing, reverse)
            return neighbourhoods.Programme(graph, [(1, 2)])

        p = plan()
        self.assertEqual(tuple(p.order()), (3, 4, 5))
        self.assertEqual(tuple(plan(True).order()), tuple(p.order()))
        self.assertEqual(tuple(p.order(held=(3,))), (6,))
        self.assertEqual(tuple(p.order(held=(4,))), (6,))
        for count in (-1, 1.5, True, 4):
            with self.assertRaises(ValueError):
                p.select(count)
        for site in (1, 22):
            with self.assertRaises(ValueError):
                p.select(0, held=(site,))

    def test_anchor_and_public_space_choices_do_not_override_missing_marks(self):
        edges = [(1, 2), (1, 3), (2, 3), (1, 4), (2, 4), (1, 5), (2, 5)]
        g = network((1, 2), edges, [(1, 5)])
        g.family[4] = "open"
        p = neighbourhoods.Programme(g, [(1, 2)], anchors={5: 30}, quiet=[1, 2])
        self.assertEqual(tuple(p.order()), (4, 3))
        p = neighbourhoods.Programme(g, [(1, 2)], anchors={3: 30})
        self.assertEqual(tuple(p.order()), (3, 4))
        self.assertEqual(p.select(2), (1, 2, 3, 4))

    def test_signed_bridge_outside_ordinary_adjacency(self):
        p = neighbourhoods.Programme(network((1, 2, 3), [(1, 2), (3, 4)]), [(1, 2), (2, 3)])
        self.assertEqual(tuple(p.order()), (4,))
        for streets in ([(1, 2)], [(1, 3), (2, 3)], [(1, 2), (2, 5)]):
            with self.assertRaises(ValueError):
                neighbourhoods.Programme(p.network, streets)


if __name__ == "__main__":
    unittest.main()
