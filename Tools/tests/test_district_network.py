"""The measured network joins exact knots only and can be decoded without geometry."""
from __future__ import annotations

from collections import defaultdict
from math import isfinite
import unittest

from Tools.sites.city_gen_v2.districts import pedestrian, walkways
from Tools.tests.test_district_walkways import fixture


def unpack(walks, network):
    nodes = []
    for route, *knots in network["points"]:
        row = walks[route]
        for k in knots:
            v = tuple(row[2+3*k:5+3*k])
            if len(v) != 3 or not all(map(isfinite, v)):
                raise ValueError("Unknown knot")
            nodes.append(v)
    edges = network["edges"]
    return nodes, {(nodes[i], nodes[j]) for i, j in zip(edges[::2], edges[1::2], strict=True)}


class PedestrianIndex(unittest.TestCase):
    def test_plant_room_sampler_is_a_destination(self):
        data, jobs, plans, report = fixture()
        stop = [7, 14, -10, 0, 0, -11, 1, .02]
        data['walks'].append(stop)
        jobs[1]['walks'].append(stop)
        jobs[1]['labels'].append('sampler 7/sampler/417')
        report['blocks'][1]['usable_walks'].append(1)
        index = walkways.build(data, jobs, plans, report)
        self.assertEqual(index['market'], [len(data['walks'])-1])
        graph = pedestrian.graph(data, index)
        nodes, _ = unpack(data['walks'], graph)
        self.assertEqual([nodes[k] for k in graph['market']], [tuple(stop[-3:])])

    def test_splits_compiled_in_order_without_synthetic_edges(self):
        args = fixture()
        data = args[0]
        index = walkways.build(*args)
        graph = pedestrian.graph(data, index)
        nodes, edges = unpack(data["walks"], graph)
        self.assertEqual(len(set(nodes)),len(nodes))
        self.assertEqual(len(edges)*2,len(graph["edges"]))
        self.assertEqual(len(graph["portals"]),4)
        self.assertEqual([nodes[i] for i in graph["doors"]],[(2,2,0)])
        self.assertNotIn((2,2.36,0),nodes)  # worktop trace
        self.assertIn((1,1,4.1),nodes)       # surveyed stair landing
        self.assertNotIn((6,1,4.1),nodes)    # exclude the private room beyond the sill
        self.assertEqual([nodes[i] for i in graph["upper"]],[(1,1,4.1)])
        links=defaultdict(set)
        for a,b in edges:
            links[a].add(b)
            links[b].add(a)
        self.assertEqual(links[8,4,0], {(8,5,0), (3,4,0), (11,4,0)})
        self.assertEqual(links[1,4,0], {(1,0,0), (3,4,0)})
        self.assertEqual(links[-9,-2,-.2], {(-9,0,-.2),(0,-2,-.2)})
        self.assertEqual(links[2,2,0], {(2,0,0)})
        self.assertEqual(links[1,1,4.1], {(1,0,0)})
        self.assertEqual(graph, pedestrian.graph(data,index))

    def test_overpasses_do_not_form_a_junction(self):
        args = fixture()
        data = args[0]
        index = walkways.build(*args)
        index["paths"].append(len(data["walks"]))
        data["walks"].append([3,15,1,4,7, 8,4,7])
        with self.assertRaisesRegex(ValueError,"disconnected"):
            pedestrian.graph(data,index)

    def test_reject_out_of_range_split_and_foreign_walk(self):
        args = fixture()
        graph = walkways.build(*args)
        graph['splits'][0][1]=257
        with self.assertRaisesRegex(ValueError,"junction"):
            pedestrian.graph(args[0], graph)
        graph = walkways.build(*args)
        graph['paths'].append(0)
        with self.assertRaisesRegex(ValueError,"Invalid street"):
            pedestrian.graph(args[0], graph)

    def test_only_proven_contacts_open_back_into_the_city(self):
        d = dict(walks=[[4, 15, -1, 0, 0, 0, 0, 0], [7, 15, 1, 0, 0, 0, 0, 0],
                        [7, 14, 0, 0, 0, 0, 2, 0]])
        i = dict(version=1, paths=[0, 1, 2], gates=[0, 1], retained=[], doors=[2],
                 splits=[], live_portals=[0])
        graph = pedestrian.graph(d, i)
        self.assertEqual(graph['portals'], [0])
        self.assertEqual(graph['doors'], [3])
        with self.assertRaisesRegex(ValueError, 'entrance'):
            pedestrian.graph(d, dict(i, live_portals=[2]))
        with self.assertRaisesRegex(ValueError, 'disconnected'):
            pedestrian.graph(d, dict(i, live_portals=[]))
        d['walks'][1][-1] = 4
        with self.assertRaisesRegex(ValueError, 'disconnected'):
            pedestrian.graph(d, i)
