"""Both riverfront crossings, their real supporting roads and the signed fixture edits."""
from __future__ import annotations

import copy
import json
from types import SimpleNamespace
import unittest

import numpy as np

from Tools.sites.city_gen_v2 import build_meridian_next_chunks as ground
from Tools.sites.city_gen_v2.districts import (
    _walk_scene, crossings_graph, crossings_kerbs, fixture_refits, river_walk,
)
from Tools.sites.city_gen_v2.quarters import survey
from Tools.sites.city_gen_v2.urban_blocks.verify.context import active_city
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import contact


def road(start, end, bridge=False):
    return dict(p0=start, p1=end, width_m=22., sidewalk_m=3.5, is_stair=False,
                is_bridge=bridge, has_center_channel=False, kind="bridge" if bridge else "road")


class BridgeTests(unittest.TestCase):
    def test_adjacent_quay_tile_clear_only_inside_bridge(self):
        a, b = (0., 0., 8.), (80., 0., 8.)
        deck = dict(origin=[0., 0., 0.], streets=[road(a, b, True), road((-55., 0., 8.), a),
                                                road(b, (135., 0., 8.))])
        wall = dict(origin=[23., 9., 4.], streets=[], quay_walls=[
            dict(p0=(40., -25., 8.), p1=(40., 25., 8.), inward_n=(1., 0.)),
            dict(p0=(15., -25., 29.), p1=(15., 25., 29.), inward_n=(1., 0.))])
        network = ground.StreetNetwork([deck, wall], district_bridges=True)
        terrain = Triangles()
        triangles = [t + chunk["origin"] for chunk in [wall, deck]
                     for (_, solid), t in ground.build_chunk(chunk, network).triangles().items() if solid]
        terrain.index_faces(np.concatenate(triangles))
        # The wall must remain on either side, and on a different deck above.
        # A single centreline slit would still obstruct the pedestrian strips.
        points = np.array([[40., y, 8.+h] for y, h in (
            (-18., .73), (-13., .16), (-4.731, 0.), (4.731, 0.), (13., .16), (18., .73)
        )] + [[15., 0., 29.73]])
        np.testing.assert_allclose(contact(terrain, points), 0., atol=.0001)
        # A parapet above the short floor probe would otherwise go unnoticed.
        for y in (-13., -4.731, 4.731, 13.):
            self.assertFalse(len(terrain.box(np.array([39.95, y-.1, 8.25]), np.array([40.2, y+.1, 9.5]))))

    def test_bent_span_seam_does_not_leave_a_sliver_of_wall(self):
        # A heading change of just over a degree leaves a 10 cm wedge
        # of stone across the traffic lane when clipping spans separately.
        a, b, c = (-40., .8, 8.), (0., 0., 8.), (40., 0., 8.)
        spans = [road(a, b, True), road(b, c, True),
                 road((-80., 1.6, 8.), a), road(c, (80., 0., 8.))]
        wall = dict(origin=[0., 0., 0.], streets=[], quay_walls=[
            dict(p0=(-.05, -25., 8.), p1=(-.05, 25., 8.), inward_n=(1., 0.))])
        network = ground.StreetNetwork([dict(streets=spans), wall], district_bridges=True)
        triangles = [t for (_, solid), t in ground.build_chunk(wall, network).triangles().items()
                     if solid]
        terrain = Triangles()
        terrain.index_faces(np.concatenate(triangles))
        probes = np.array([[-.05, y, 8.73] for y in (-17., -5., -3., 4., 17.)])
        gaps = contact(terrain, probes)
        self.assertTrue(np.isneginf(gaps[1:-1]).all())
        np.testing.assert_allclose(gaps[[0, -1]], 0., atol=.0001)

    def test_short_bridge_necks_join_the_adjoining_streets(self):
        chunks = json.loads(survey.GEOMETRY.read_bytes())["chunks"]
        network = ground.StreetNetwork(chunks, district_bridges=True)
        joined = 0
        for bridge in network.bridges:
            for arm in network.halves(bridge):
                self.assertGreaterEqual(arm.chainage(arm.end[0]), arm.chainage(arm.start[0]))
                if arm.start != arm.end:
                    continue
                joined += 1
                # Before the repair, the shortened segment folded over itself
                # and two approaching road triangles disagreed by up to 60 cm.
                others = [a for a in network.edges.values() if a is not arm]
                self.assertEqual(sum(a.end == arm.start for a in others), 1)
                self.assertEqual(sum(a.start == arm.end for a in others), 1)
        self.assertGreaterEqual(joined, 3)

    def test_both_banks_have_dropped_zebras_and_one_joint_each(self):
        world = json.loads(survey.GEOMETRY.read_bytes())
        gates = {k: np.array([[x, 730., 10.], [x, 731., 10.]])
                 for k, x in ((river_walk.WEST, 962.76), (river_walk.EAST, 1163.09))}
        plan = crossings_graph.Pavements(world, gates)
        graph = plan.network(.255)
        centres, deck, _ = river_walk._faces(plan, graph)
        self.assertEqual(len(centres), 2)
        self.assertGreater(centres[1][0] - centres[0][0], 190.)
        self.assertTrue(set(centres) <= graph.zebra)
        self.assertTrue(all(11. < 730.-y < 14.5 for _, y, _ in deck))
        points = np.array([centres[0], *deck, centres[1]])
        entry = dict(a=87, walk=0, centre=centres[0], centres=centres)
        parsed = {87: ([], [SimpleNamespace(points=points)], [])}
        pieces = list(crossings_kerbs._joints(plan, [entry], parsed))
        self.assertEqual(len(pieces), 2)
        graph.zebra.remove(centres[1])
        with self.assertRaisesRegex(ValueError, "paired"):
            river_walk._faces(plan, graph)


class FixtureTests(unittest.TestCase):
    def test_signed_edits_keep_original_addresses_and_crown_transform(self):
        bench, tree = fixture_refits.BENCH, fixture_refits.TREE
        tape = [("ground", [0, 0, 0., 0., 0., 0.]), ("old", [1, 1]),
                (bench, [2, 1, 0., 1., 0., 0.]), (tree, [3, 0, 1., 2., 1., 33.]),
                ("cy01_olive", [4, 9, 1., 2., .9, 45., 0., 0., 1.1]),
                ("next", [5, 0, 6., 3., 1., 30.])]
        before = copy.deepcopy(tape)
        town = dict(instances=[p for _, p in tape], counts=dict(procedural_ground_chunks=1))
        assets = SimpleNamespace(active=lambda: tape, city=lambda: town)
        changes = [[2, bench, tape[2][1][2:], []],
                   [3, tree, tape[3][1][2:], [4., 5., 2., 90.]],
                   [4, fixture_refits.CROWN, tape[4][1][2:], [4., 5., 1.9]]]
        got = list(_walk_scene.retained(assets, set(), (), fixtures=changes))
        self.assertEqual([t for _, _, t in got], ['ground[0]', 'base[3]', 'base[4]', 'base[5]'])
        self.assertEqual(got[1][1], [3, 0, 4., 5., 2., 90.])
        self.assertEqual(got[2][1], [4, 9, 4., 5., 1.9, 45., 0., 0., 1.1])
        self.assertEqual(active_city(dict(fixture_refits=changes), assets),
                         [(k, p) for k, p, _ in got[1:]])
        self.assertEqual(before, tape)
        for bad in (changes[::-1], [changes[0]]*2, [[2, bench, tape[2][1][2:], [99., 0., 0.]]],
                    [[2, tree, tape[2][1][2:], []]], [[2, bench, [0., 1., 0., 9.], []]]):
            with self.assertRaises(ValueError):
                fixture_refits.corrections(tape, bad)
        with self.assertRaises(ValueError):
            list(_walk_scene.retained(assets, {2}, (), fixtures=changes))

    def test_retire_only_detached_lift_scenery_in_active_roads(self):
        import shapely as s
        active = survey.instances(survey.load())[0]
        changes = fixture_refits.records({87, 112})
        moved = fixture_refits.corrections(active, changes)
        streets = list(survey.chunks(json.loads(survey.GEOMETRY.read_bytes()), "streets"))
        lanes = s.STRtree([s.LineString([r["p0"], r["p1"]]) for r in streets])
        left = 0
        for j, (key, pose) in enumerate(active):
            if key != fixture_refits.CORE:
                continue
            if j not in moved:
                left += 1
                continue
            self.assertEqual(moved[j], (key, []))
            p = s.Point(pose[2:5])
            # A 12.2 m wide plate crosses the lane axis. Elevated viaducts
            # and underground crossings cannot justify deleting a shaft.
            near = lanes.query(p, predicate="dwithin", distance=6.1)
            self.assertTrue(any(abs(line.interpolate(line.project(p)).z-p.z)<.5
                                for line in lanes.geometries[near]))
        self.assertEqual(left, 12)
        i, key, old, _ = fixture_refits.ROAD_CORES[0]
        with self.assertRaises(ValueError):
            fixture_refits.corrections(active, [(i, key, old, [*old[:2], old[2]+.1])])

    def test_original_bridge_inventory_and_surveyed_bearings(self):
        active = survey.instances(survey.load())[0]
        changes = fixture_refits.records({87, 112})
        moved = fixture_refits.corrections(active, changes)
        for i, _, _, _ in fixture_refits.BRIDGES:
            self.assertTrue(moved[i][1], f"Lost bridge fixture {i}")
        tree, crown = moved[13783][1], moved[51263][1]
        np.testing.assert_allclose(np.subtract(tree[2:5], crown[2:5]), [0., 0., .106])
        chunks = json.loads(survey.GEOMETRY.read_bytes())["chunks"]
        folded = fixture_refits.unseat(chunks, {17, 19, 21, 22, 23, 27})
        self.assertIs(folded[14], chunks[14])
        for i, count in ((19, 2), (21, 3), (22, 1), (23, 1), (27, 1)):
            self.assertEqual(len(chunks[i]["plinths"]) - len(folded[i]["plinths"]), count)
        for index in (21734, 30470, 36403, 36408):
            part, row = moved[index]
            self.assertEqual(part, fixture_refits.TREE)
            self.assertEqual(row[5:], active[index][1][5:])
        with self.assertRaises(ValueError):
            fixture_refits.unseat(folded, {21})


if __name__ == "__main__":
    unittest.main()
