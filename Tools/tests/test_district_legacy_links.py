"""Retained paths must meet the same physical checks as the signed street graph."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import pedestrian
from Tools.sites.city_gen_v2.quarters.plan import Axis
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.sites.city_gen_v2.districts.legacy_links import geometry, lanes, live, openings, pages, streets, verify


class Scene(Triangles):
    def who(self, face):
        return 'obstacle'


def floor(lo, hi):
    a,b,c,d = (lo,-1.,0.),(hi,-1.,0.),(hi,1.,0.),(lo,1.,0.)
    return [[a,b,c], [c,d,a]]


def pending(kind, a, b, z=.04):
    return openings.Route(kind, 0, np.array([[a,0.,z],[b,0.,z]], float))


def tested(surfaces, rows, spots=()):
    j = Scene()
    j.index_faces(surfaces)
    occupants = object.__new__(geometry.Occupancy)
    occupants.feet = np.asarray(spots).reshape(-1,3)
    occupants.tree = s.STRtree(s.points(occupants.feet[:,:2]))
    fake = SimpleNamespace(occupants=occupants, scene=lambda _:j)
    return verify.approved(fake, rows, Counter(), Counter())


class Walks(unittest.TestCase):
    def test_no_interpolation_over_a_gap_between_foot_samples(self):
        rows = [pending('lane', 0., 2.)]
        self.assertEqual(tested(floor(-1.,3.), rows), rows)
        self.assertFalse(tested(floor(-1.,.36) + floor(.39,3.), rows))
        self.assertFalse(tested(floor(-1.,3.), rows, [(1., .66, .04)]))
        self.assertTrue(tested(floor(-1.,3.), rows, [(1., .66, 4.)]))
        wall = [[(1.,.32,0.),(1.,.32,1.6),(1.,.48,.8)]]
        self.assertFalse(tested(floor(-1.,3.) + wall, rows))

    def test_probes_are_not_stopping_places(self):
        row = [42, 4, 0.,0.,.04, 2.,0.,.04]
        reach = geometry.service('stall', row)
        safe = geometry.public(np.asarray(row[2:]).reshape(-1,3), reach)
        self.assertEqual(tuple(safe[-1]), (1.64, 0., .04))
        self.assertEqual(reach.limit, (2.,0.,.04))
        self.assertFalse(geometry.course_ok(np.array([[0.,0.,0.],[1.,0.,.744]])))
        self.assertFalse(geometry.course_ok(np.array([[0.,0.,0.],[.001,0.,0.]])))

    def test_stacked_knots_and_orphan_stairs_are_not_connected(self):
        stairs = pending('gate',0.,2.)
        room = pending('room',2.,5.)
        orphan = pending('gate',10.,12.)
        held = Counter()
        rows = [stairs, room, orphan, pending('room',12.,15.,.041), pending('lane',12.00001,14.)]
        self.assertEqual(lanes.reachable(rows, held), [stairs, room])
        self.assertEqual(sum(held.values()),3)

    def test_late_landmark_visits_are_not_quarter_gate_anchors(self):
        layout = dict(architecture=[dict(block=701, entries=6), dict(block=88, entries=1)],
                      walks=[[701,15,0,2,4, 0,3,4], [88,15,1,3,2, 1,4,2]],
                      walkways=dict(points=[[0,0,1],[1,0,1]],portals=[2]))
        self.assertEqual(list(dict(streets.registered(layout))),[(-1,1)])
        layout['walkways']['portals'] = [1]
        with self.assertRaisesRegex(ValueError, "graph portal"):
            list(streets.registered(layout))

    def test_connect_around_a_court_but_not_over_a_void(self):
        court = s.box(0,0,10,10).difference(s.box(4,0,6,7))
        island = s.box(12,0,14,3)
        site = dict(reach=s.union_all([court,island]), axis=Axis(0,0,0), z=0.)
        pts = [(2.,1.,.04),(8.,1.,.04),(13.,1.,.04)]
        edges = list(lanes._edges(site,pts))
        self.assertEqual(len(edges),1)
        _, i, j, row = edges[0]
        self.assertEqual((i,j),(0,1))
        self.assertTrue(court.covers(s.LineString(row[:,:2])))
        self.assertGreater(len(row),2)

    @patch.object(live, "old_nodes", lambda _: set())
    def test_install_preserves_indices_and_resident_repairs(self):
        data = dict(sections=[9],walks=[[9,15,-1.,0.,0., 0.,0.,0.]], counters=[],
                    street_links=[], renewal={}, architecture=[dict(block=9,entries=1)])
        idx = dict(version=1, paths=[0], gates=[0], retained=[], doors=[], market=[], splits=[])
        data['walkways'] = dict(pedestrian.graph(data, idx), approaches=[dict(name='apron')])
        self.assertEqual(list(dict(streets.registered(data))), [(-1,0)])
        old = deepcopy(data)
        rows = [[10,15,0.,0.,0., 5.,0.,0.],[10,14,5.,0.,0.,8.,0.,0.]]
        extra = dict(paths=[0,1], gates=[0], retained=[], doors=[1], market=[])
        batch = dict(version=1, rows=rows, index=extra, proof=verify.digest([rows,extra]),
                     input=verify._installation(data))
        stale = dict(data, instances=[[0,0,0,0,0,90]])
        with self.assertRaisesRegex(ValueError,'changed'):
            verify.install(stale, idx, batch)
        bad = deepcopy(batch)
        bad['rows'][1][-1] = 9.
        with self.assertRaisesRegex(ValueError,'changed'):
            verify.install(data,idx,bad)
        self.assertEqual(data,old)
        network = verify.install(data, idx, batch)
        self.assertEqual(network['approaches'],old['walkways']['approaches'])
        self.assertEqual(network['points'][0],old['walkways']['points'][0])
        self.assertEqual(idx['gates'], [0,1])
        self.assertEqual(idx['live_portals'], [0])
        self.assertEqual(network['portals'], old['walkways']['portals'])
        self.assertEqual(idx['doors'], [2])
        self.assertEqual(data['walks'][:1],old['walks'])

    def test_measured_contact_requires_an_existing_xyz_knot(self):
        data = dict(walks=[[9,15,-1.,0.,0., 0.,0.,0.]],walkways=dict(points=[[0,0,1]]))
        rows = [[10,15,0.,0.,.04, 4.,0.,.04],[10,14,4.,0.,.04, 8.,0.,.04]]
        index = dict(gates=[0], retained=[])
        self.assertEqual(live.attached(data, rows, index, set()),[False,False])
        self.assertEqual(live.attached(data, rows, index, {(0.,0.,.04)}),[True,True])
        rows.append([10,14,0.,0.,0., 4.,0.,.04])
        self.assertEqual(live.attached(data, rows, index, set()),[True,True,True])

    def test_no_reliance_on_conditional_wrap_long_or_passage_links(self):
        paths = [dict(name='passage',points=[[0.,0.,0.],[2.,0.,0.]]),
                 dict(name='loop',points=[[10.,0.,0.],[33.,0.,0.],[34.,0.,0.],[10.,1.,0.]]),
                 dict(name='graded',points=[[80.,0.,0.],[83.,0.,0.]])]
        grade = dict(name='graded',closed=True,original=paths[-1]['points'],
                     points=[[80.,0.,.1],[81.,0.,.1],[83.,0.,.1]])
        with patch.object(live.survey,'LAYERS',()), patch.object(live.survey,'load',return_value=dict(walk_paths=paths)):
            predicted = live.old_nodes(dict(walkways=dict(approaches=[grade])))
        self.assertEqual(predicted,{(33.,0.,0.),(34.,0.,0.),(80.,0.,.1),(83.,0.,.1)})

    def test_subset_cannot_keep_an_island_reached_only_through_omitted_block(self):
        data = dict(sections=[9],walks=[[9,15,-1.,0.,0., 0.,0.,0.]], counters=[],
                    street_links=[], renewal={}, architecture=[dict(block=9,entries=1)])
        idx = dict(version=1, paths=[0], gates=[0], retained=[], doors=[], market=[], splits=[])
        data['walkways'] = dict(pedestrian.graph(data, idx), approaches=[])
        rows = [[10,15,2.,0.,0., 4.,0.,0.], [10,14,4.,0.,0., 6.,0.,0.],
                [11,15,8.,0.,0.,10.,0.,0.], [11,14,10.,0.,0.,12.,0.,0.],
                [10,14,2.,0.,0., 8.,0.,0.]]
        tags = dict(paths=list(range(5)), gates=[0,2], retained=[], doors=[1,3], market=[])
        served = [[i,row[0],tag,0] for i,(row,tag) in enumerate(zip(rows,['gate','room','gate','room','street']))]
        batch = dict(version=1, input=verify._installation(data), rows=rows, index=tags,
                     proof=verify.digest([rows,tags]), served=served, opportunities={},
                     streets=[dict(a=[10,0], b=[11,0], route=4)])
        with patch.object(live, "old_nodes", lambda _: {(2.,0.,0.)}):
            kept = verify.select(data, batch, [10])
            self.assertEqual(len(kept['rows']),2)
            self.assertFalse(verify.select(data, batch, [11])['rows'])
            self.assertFalse(kept['streets'])
            network = verify.install(data, idx, batch)
            self.assertEqual(len(network['portals']), 2)
            self.assertEqual(len(idx['gates']), 3)
            self.assertEqual(len(network['doors']), 2)

    def test_crossing_origin_can_be_first_emitted_on_an_earlier_path(self):
        # The first occurrence wins in the point table. A road already
        # authored by its neighbour can therefore own a gate's first point.
        data = dict(architecture=[dict(block=8, entries=1)], walks=[
            [7,18,0.,0.,0.,4.,0.,0.], [8,15,4.,0.,0.,6.,0.,0.]],
            walkways=dict(points=[[0,0,1],[1,1]],portals=[1]))
        self.assertEqual(list(dict(streets.registered(data))),[(-1,1)])

    def test_mapped_collision_is_a_true_subset_of_the_original(self):
        vertices = np.asarray([p for i in range(74) for p in ((i,0,0),(i+1,0,0),(i,.7,1))],'<f4')
        ids = np.arange(len(vertices),dtype='<u2')
        info = dict(accessors=[dict(componentType=5126,count=len(ids),bufferView=0),
                               dict(componentType=5123,count=len(ids),bufferView=1)],
                    bufferViews=[dict(byteOffset=0),dict(byteOffset=vertices.nbytes)],
                    nodes=[dict(mesh=0)],meshes=[dict(primitives=[
                        dict(attributes=dict(POSITION=0),indices=1)])])
        header = json.dumps(info).encode()
        header += b' ' * (-len(header)%4)
        payload = vertices.tobytes()+ids.tobytes()
        raw = (struct.pack('<4sIII4s',b'glTF',2,28+len(header)+len(payload),len(header),b'JSON')
               +header+struct.pack('<I4s',len(payload),b'BIN\x00')+payload)
        with TemporaryDirectory() as root:
            file = Path(root)/'lobby.glb'
            file.write_bytes(raw)
            original = read_triangles(raw)
            reader = pages.Pages(file, original)
            sub = reader.crop([(30.,-.1,-1.,34.,.1,1.)])
            self.assertTrue(np.array_equal(sub, original[29:35]))
            with self.assertRaisesRegex(ValueError, 'diverges'):
                pages.Pages(file, original+1.)


if __name__ == '__main__':
    unittest.main()
