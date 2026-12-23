"""Local controls for surveyed cross-block walks and the contact at a kerb."""

from __future__ import annotations

import json
import math
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.qa.meridian_districts import street_work
from Tools.sites.city_gen_v2.districts import crossings, crossings_kerbs
from Tools.sites.city_gen_v2.districts.crossings_bends import _folds, _pin
from Tools.sites.city_gen_v2.districts.crossings_graph import Graph, _lane
from Tools.sites.city_gen_v2.districts.crossings_grade import fitted, footprint, smooth_grade, floor_gaps, seat
from Tools.sites.city_gen_v2.districts.crossings_paving import Shares
from Tools.sites.city_gen_v2.districts.crossings_repairs import _ramp, landing_faces
from Tools.sites.city_gen_v2.districts.crossings_traffic import Traffic
from Tools.sites.city_gen_v2.street_surface import HalfRoad, StreetNetwork
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import RADIUS
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import floor, quad, scene


class Support(unittest.TestCase):
    def test_continuous_foot_height_either_side_of_kerb(self):
        road = scene(floor(-2,0)+floor(0,2,.16,.16))
        # Both chord endpoints pass, but the shoe floats 16 cm above
        # the road immediately before stepping onto the higher paving.
        path = np.array([(-1.,0.,0.),(-.5,0.,0.),(-.04,0.,.135),
                         (.04,0.,.183),(.5,0.,.16),(1.,0.,.16)])
        for p in (path,path[::-1]):
            before = p.copy()
            first,last = p[1::-1],p[-2:]
            self.assertTrue(list(floor_gaps(road,p)))
            fixed = seat(road,p,first,last)
            self.assertFalse(list(floor_gaps(road,fixed)))
            np.testing.assert_equal(p,before)
            np.testing.assert_equal(fixed[:,:2],p[:,:2])
            np.testing.assert_equal(fixed[[0,1,-2,-1]],p[[0,1,-2,-1]])
            np.testing.assert_equal(seat(road,fixed,first,last),fixed)
        gap = scene(floor(-2,.153)+floor(.159,2))
        flat = path.copy()
        flat[:,2] = 0.
        with self.assertRaisesRegex(ValueError,"Missing pedestrian surface"):
            seat(gap,flat,flat[1::-1],flat[-2:])

    def test_transverse_rise_keeps_contact_at_both_sides_of_the_step(self):
        from Tools.sites.city_gen_v2.urban_blocks.verify.layout import Walk
        from Tools.sites.city_gen_v2.urban_blocks.verify.replay import measure
        road = scene(floor(-2,0)+floor(0,2,.16,.16))
        path = np.array([(-1.,0.,0.),(-.65,0.,0.),(-.226,0.,.092),
                         (.11,0.,.261),(.45,0.,.16),(1.,0.,.16)])
        for p in (path,path[::-1]):
            self.assertTrue(list(floor_gaps(road,p)))
            fixed = seat(road,p,p[1::-1],p[-2:])
            self.assertEqual(len(fixed),len(p)+1)
            np.testing.assert_equal(fixed[[0,1,-2,-1]],p[[0,1,-2,-1]])
            self.assertLess(fixed[3,0],0.)
            self.assertGreater(fixed[3,0],-.001)
            self.assertFalse(list(floor_gaps(road,fixed)))
            self.assertFalse(measure(road,[Walk(0,18,fixed,None)])["failures"])
            np.testing.assert_equal(fixed,seat(road,fixed,p[1::-1],p[-2:]))

    def test_kerb_next_to_registered_toe(self):
        road = scene(floor(-2,0)+floor(0,2,.16,.16))
        path = np.array([(-1.,0.,0.),(-.5,0.,0.),(-.056,0.,.119),
                         (.018,0.,.15),(.5,0.,.16)])
        for p in (path,path[::-1]):
            first,last = p[1::-1],p[-2:]
            fixed = seat(road,p,first,last)
            self.assertFalse(list(floor_gaps(road,fixed)))
            np.testing.assert_equal(fixed[[0,1,-2,-1]],p[[0,1,-2,-1]])
            self.assertLess(fixed[2,2],p[2,2]-.01)
            with self.assertRaisesRegex(ValueError,"entrance"):
                seat(road,p,first+[0.,0.,.005],last)

    def test_only_the_short_rise_onto_a_real_stair_gets_a_sill(self):
        from Tools.sites.city_gen_v2.districts.approaches import sill
        stair = {"width_m": 2.25}
        gate = np.array([[0., 0., .178], [1., 0., .65]])
        old = floor(-2, -.018) + floor(-.018, 1., .1695, .65)
        approach = np.array([[-1., 0., .005], [-.3, 0., .041], [-.075, 0., .129], *gate])
        self.assertTrue(list(floor_gaps(scene(old),approach)))
        plate = sill(scene(old),stair,gate)
        self.assertIsNotNone(plate)
        new = scene(old + list(landing_faces(plate)))
        self.assertFalse(list(floor_gaps(new,approach)))
        for left in ([], floor(-2, -.018, -.3, -.3), floor(-2, -.6), floor(-2, -.018, .157, .157)):
            self.assertIsNone(sill(scene(left+old[-2:]),stair,gate))
        self.assertIsNone(sill(scene(old),stair,gate[::-1]))
        two_steps = floor(-2.,-.56,-.16,-.16)+floor(-.56,-.018)+old[-2:]
        short = sill(scene(two_steps),stair,gate)
        self.assertGreater(short[0,0], -.53)
        self.assertLess(short[0,0], -.40)

    def test_profile_follows_both_sides_of_a_short_rise(self):
        path = np.array([[0.,0.,0.], [1.,0.,0.], [1.1,0.,.11], [1.2,0.,0.], [2.,0.,0.]])
        old = path.copy()
        smooth_grade(path)
        np.testing.assert_equal(path[[0,2,4]], old[[0,2,4]])
        np.testing.assert_allclose(path[[1,3],2], [.044,.044])

    def test_roll_beside_a_raised_kerb(self):
        # The line stays on the low road. The sphere touches the step on its side.
        road = scene(floor(-2,0) + floor(0,2,.16,.16))
        path = np.array([(-.08,-1.,0.),(-.08,1.,0.)])
        lift = .16 + math.sqrt(RADIUS**2-.08**2)-RADIUS
        np.testing.assert_allclose(footprint(road,path),lift)
        draped = fitted(road,*path)
        self.assertTrue(np.all(draped[:,2]>.10))
        self.assertTrue(np.all(draped[:,2]<.14))
        np.testing.assert_allclose(footprint(road,[[-.8,0.,0.]]),0.)

    def test_plane_tangent_and_unseen_slot(self):
        ramp = scene(floor(-2,2,-.32,.32))
        np.testing.assert_allclose(footprint(ramp,[[.2,1.,.032]]),
                                   .032 + RADIUS*(math.hypot(1.,.16)-1.))
        # Shorter than a step, between both the renderer and the CPU samples.
        gap = scene(floor(-2,.153) + floor(.159,2))
        self.assertIsNone(fitted(gap,[-1,0,0],[1,0,0]))


def street_mesh():
    faces = []

    def face(points, slot, collide=True):
        if collide:
            for i in range(2,len(points)):
                faces.append([points[0], points[i-1], points[i]])

    slots = ('mn_stair_stone','mn_street_road','mn_sidewalk_curb','mn_drain_grate',
             'mn_retaining_wall','mn_road_marking','tactile_yellow')
    return faces,SimpleNamespace(face=face),{name:name for name in slots}


def street(crossing=True):
    """An actual street mesh, with only two junctions eligible for a zebra."""
    edges = [((x,0),(x+52,0)) for x in (-52,0,52)]
    edges.extend(((x,y),(x,y+52)) for x in (0,52) for y in (-52,0))
    roads = [dict(p0=[*a,0],p1=[*b,0],width_m=10.,sidewalk_m=3.,
                  is_bridge=False,is_stair=not crossing,has_center_channel=False)
             for a,b in edges]
    world = dict(chunks=[dict(streets=roads)])
    faces,mesh,slots = street_mesh()
    network = StreetNetwork(world['chunks'])
    network.emit(mesh,roads[1],slots)
    # Continue from both pavement edges to the inner nodes of the two blocks.
    for side in (-1,1):
        y = side*9.
        faces.extend(quad((10.,y-1,.16),(38.,y-1,.16),(38.,y+1,.16),(10.,y+1,.16)))
    return world,faces


def jobs():
    return [dict(bid=i, placements=[], labels=['entrance 0'], counters=[],
                 walks=[[i,15,x,7.*side,.16,x,9.5*side,.16]])
            for i,x,side in ((9,17.,1),(14,20.,-1))]


class Crossing(unittest.TestCase):
    def test_long_hillside_walk_keeps_separate_curb_elevations(self):
        shape = s.union_all([s.box(x-3.,-1.,x+3.,1.) for x in (0.,100.)])
        exposure = s.MultiLineString([[(-2.,0.),(2.,0.)],[(98.,0.),(102.,0.)]])
        for rise,count in ((5.,2),(1.,1)):
            line = s.LineString([(-5.,0.,0.),(105.,0.,rise)])
            bays = crossings_kerbs._bays(shape,exposure,s.Polygon(),line)
            self.assertEqual(len(bays),count)
            self.assertTrue(s.union_all([b[1] for b in bays]).equals(exposure))
            for _,run,_,height in bays:
                for x,y in s.get_coordinates(run):
                    self.assertLess(abs(height-line.interpolate(line.project(s.Point(x,y))).z),1.)

    def test_folded_corner_uses_real_uphill_curb_in_both_directions(self):
        # Local survey of the short return between two 20 m arterials.
        # The high and low sidewalk ends cross in plan at different heights.
        j0 = ((6.722,-24.411,.13),(10.439,-23.621,.13))
        j1 = ((1.503,.142,.318),(5.134,1.34,.317))
        j2 = ((.7191,1.182,.795),(4.112,-.528,.875))
        j3 = ((7.189,2.269,1.7),(7.979,-1.448,1.7))
        a,b = (-3.06,-26.49,.13),(-8.05,-3.01,.32)
        c,d = (-13.15,8.17,.47),(5.11,12.05,1.7)
        t = .65673767491
        arms = [HalfRoad(b,a,10.,3.8,j1,j0),HalfRoad(c,b,10.,3.8,j2,j1),
                HalfRoad(d,c,10.,3.8,j3,j2),
                HalfRoad((28.58,17.04,3.02),d,10.,3.8,np.array(j3)+[23.47,4.99,1.32],j3)]
        plan = SimpleNamespace(strips=list(zip(arms,[[],[],[t],[]])))
        faces,mesh,slots = street_mesh()
        info = dict(is_stair=False,is_bridge=False,has_center_channel=True)
        for arm,stops in plan.strips:
            marks = [arm.chainage(arm.curb(u)) for u in stops]
            StreetNetwork._surface(mesh,arm,marks,slots,info)
        collider = scene(faces)
        district = SimpleNamespace(scene=lambda walks:collider)
        guide = [Graph.node(_lane(arms[i],u,.255,.135 if u==t else 0.))
                 for i,u in [(0,1.),(1,1.),(1,0.),(2,t),(2,0.)]]
        guide.append((8.846,1.63,1.942))
        path = [(5.639,-4.043,.44),(5.115,-1.32,.46),(5.309,.031,1.469),
                (6.567,.558,1.701),(9.039,.719,2.012)]
        for sign in (1,-1):
            road,old = guide[::sign],path[::sign]
            start,end = np.array(old[:1]),np.array(old[-1:])
            self.assertIsNone(crossings._validate(district,start,end,old[1:-1])[0])
            pins = next(_folds(plan,road))
            turn = _pin(s.LineString(road),old,pins)
            fit,why = crossings._validate(district,start,end,turn[1:-1])
            self.assertIsNone(why)
            self.assertEqual(fit[[0,-1]].tolist(),[list(old[0]),list(old[-1])])
            steps = np.diff(fit,axis=0)
            self.assertTrue((abs(steps[:,2])<=.74*np.linalg.norm(steps[:,:2],axis=1)+.001).all())

    def test_separate_links_share_one_deck_and_outer_fascia(self):
        first = s.box(0.,0.,8.,2.)
        second = s.box(6.,0.,12.,2.)
        spans = Shares([(first,8.),(second,8.1),(first,15.)])
        a,outline,_,_ = spans.claim(0)
        spans.built[0] = "a",a
        b,lid,common,owners = spans.claim(1)
        self.assertEqual(common.area,4.)
        self.assertEqual(owners,["a"])
        self.assertEqual(a.intersection(b).area,0.)
        self.assertTrue(a.union(b).equals(outline))
        self.assertTrue(outline.equals(lid))
        self.assertGreater(lid.boundary.distance(s.Point(8.,1.)),.9)
        high,_,shared,_ = spans.claim(2)
        self.assertTrue(high.equals(first))
        self.assertTrue(shared.is_empty)

    def test_turn_at_one_end_only_shortens_the_extension(self):
        walk = s.LineString([(0.,0.),(16.,0.)])
        traffic = s.box(-1.,-2.,3.,2.)
        band,radius = crossings_kerbs._safe_runs(walk,traffic)
        self.assertGreater(band.length,12.)
        self.assertGreater(band.distance(traffic)-radius,.11)
        self.assertGreater(radius,RADIUS)
        lost,_ = crossings_kerbs._safe_runs(walk,s.box(-1.,-2.,18.,2.))
        self.assertTrue(lost.is_empty)

    def test_ramp_bears_on_both_station_and_pavement(self):
        arm = HalfRoad((0.,0.,0.),(20.,0.,0.),5.,3.,
                       start=((0.,5.,0.),(0.,8.,0.)),end=((20.,5.,0.),(20.,8.,0.)))
        plaza = s.Polygon([(-1.,4.),(6.,4.),(6.8,9.),(-1.,9.)])
        top,low,quad = next(_ramp(arm,plaza,1.1))
        self.assertTrue(plaza.covers(s.Point(top)))
        self.assertFalse(plaza.covers(s.Point(low)))
        self.assertAlmostEqual(low[2],.16)
        self.assertLess(abs(top[2]-low[2]),.3*math.dist(top[:2],low[:2]))
        wedge = np.array(list(landing_faces(quad)))
        normal = np.cross(wedge[:,1]-wedge[:,0],wedge[:,2]-wedge[:,0])
        self.assertTrue(np.all(normal[:2,2]>0.))
        self.assertTrue(np.allclose(normal[2:,2],0.))

    def test_new_marking_only_after_the_old_zebras_are_excavated(self):
        world,faces = street()
        blocks = jobs()
        gates = crossings._gates(crossings.verify_walks._read(blocks)[0])
        graph = crossings.Pavements(world,gates).network(.255)
        excavated = [dict(ring=list(s.Point(p[:2]).buffer(1.55).exterior.coords)) for p in graph.zebra]
        world['chunks'][0]['station_cuts'] = excavated
        batch = SimpleNamespace(tree=s.STRtree([]),scene=lambda paths:scene(faces),
                                assets=SimpleNamespace(changed=lambda:()))
        rows = [dict(bid=9,adjacent=[[14,20.,52.]])]
        geometry = SimpleNamespace(read_bytes=lambda:json.dumps(world).encode())
        with patch.object(crossings,'District',return_value=batch), \
             patch.object(crossings.survey,'GEOMETRY',geometry), \
             patch.object(crossings.survey,'load',return_value=dict(lanes=[])), \
             tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(crossings.connect(blocks,[],rows=rows)['ok'])
            result = crossings.connect(blocks,[],rows=rows,propose_markings=True)
            self.assertTrue(result['ok'],result)
            proposal, = result['crossings']
            ends = proposal['marking']['edges']
            self.assertLess(s.LineString(ends).distance(s.Point(proposal['centre'])),.005)
            for cut in excavated:
                self.assertFalse(s.Polygon(cut['ring']).intersects(s.LineString(ends).buffer(1.35)))
            final = crossings_kerbs.stage(Path(tmp),blocks,result)
            marker, = [r for r in final['report'] if 'marking' in r]
            self.assertEqual(marker['marking'],ends)
            self.assertTrue(final['parts'][0]['collision_triangles'])
            # The offline map must find both tactile plates in the
            # signed proxy and reject a stale renderer export.
            work = Path(tmp)
            folder = work/'meridian_works'
            (work/'curbs.json').write_text(json.dumps(final['report']))
            (folder/'meridian_works.json').write_text(json.dumps(dict(parts=final['parts'])))
            kit = dict(block_part_ids=[r[0] for r in final['placements']],
                       instances=[[i,0,*p[1]]for i,p in enumerate(final['placements'])])
            report = json.loads(json.dumps(result))
            page = street_work(work,kit,report)
            self.assertIn(tuple(proposal['centre']),page['markers'])
            proxy = folder/(marker['part']+'_c.glb')
            proxy.write_bytes(proxy.read_bytes()+b'bad')
            with self.assertRaisesRegex(ValueError,'Changed curb geometry'):
                street_work(work,kit,report)

    def test_noncontiguous_districts(self):
        world,faces = street()
        blocks = jobs()
        shift = np.array([900.,0.,13.])
        roads = []
        for road in world['chunks'][0]['streets']:
            roads.append(dict(road,p0=(road['p0']+shift).tolist(),p1=(road['p1']+shift).tolist()))
        world['chunks'].append(dict(streets=roads))
        collider = scene(np.vstack([faces,np.asarray(faces)+shift]))
        for b in jobs():
            b['bid'] += 100
            walk = b['walks'][0]
            walk[0] = b['bid']
            walk[2:] = (np.reshape(walk[2:],(-1,3))+shift).ravel().tolist()
            blocks.append(b)
        batch = SimpleNamespace(tree=s.STRtree([]),scene=lambda paths:collider,
                                assets=SimpleNamespace(changed=lambda:()))
        rows = [dict(bid=i,adjacent=[[i+5,20.,52.]])for i in (9,109)]
        geometry = SimpleNamespace(read_bytes=lambda:json.dumps(world).encode())
        with patch.object(crossings,'District',return_value=batch), \
             patch.object(crossings.survey,'GEOMETRY',geometry):
            report = crossings.connect(blocks,[],rows=rows)
        self.assertTrue(report['ok'],report)
        self.assertEqual([(e['a'],e['b']) for e in report['crossings']],[(9,14),(109,114)])
        a,b = [np.reshape(x['walks'][1][2:],(-1,3)) for x in blocks[::2]]
        np.testing.assert_allclose(a+shift,b,atol=.0001)

    def test_curb_is_additive_and_preserves_the_original_walk(self):
        world,faces = street()
        blocks = jobs()
        collider = scene(faces)
        batch = SimpleNamespace(tree=s.STRtree([]),scene=lambda paths:collider,
                                assets=SimpleNamespace(changed=lambda:()))
        a,b = [np.reshape(x['walks'][0][2:],(-1,3)) for x in blocks]
        detour = [[15.5,5.25,.16],[14.5,4.85,.10],[11.,4.85,.10],[10.,5.25,.16],
                  [9.,5.3,.11],[8.,5.2,.05],[7.25,5.1,.025],[7.25,4.65,0.]]
        points,reason = crossings._validate(batch,a,b,[*detour,*[[x,-y,z] for x,y,z in detour[::-1]]])
        self.assertIsNone(reason)
        blocks[0]['walks'].append([9,18,*points.ravel().tolist()])
        blocks[0]['labels'].append('crossing 9/0 to 14/0')
        report = dict(ok=True,crossings=[dict(a=9,b=14,start=0,end=0,walk=1)])
        saved = json.dumps(blocks)
        geometry = SimpleNamespace(read_bytes=lambda:json.dumps(world).encode())
        with patch.object(crossings,'District',return_value=batch), \
             patch.object(crossings.survey,'GEOMETRY',geometry), \
             patch.object(crossings.survey,'load',return_value=dict(lanes=[])), \
             tempfile.TemporaryDirectory() as tmp:
            staged = crossings_kerbs.stage(Path(tmp),blocks,report)
            piece, = staged['parts']
            self.assertTrue(piece['collision_triangles'])
            for suffix in ('.glb','_c.glb'):
                self.assertTrue((Path(tmp)/'meridian_works'/(piece['id']+suffix)).is_file())
        self.assertEqual(saved,json.dumps(blocks))
        self.assertGreater(staged['report'][0]['traffic_clearance_m'],.10)
        path = np.reshape(staged['jobs'][0]['walks'][1][2:],(-1,3))
        np.testing.assert_equal(path[[0,-1]],points[[0,-1]])
        self.assertGreater(len(path[path[:,2]>.154]),4)
        for x,y in zip(path,path[1:]):
            self.assertLessEqual(abs(x[2]-y[2]),.74*math.dist(x[:2],y[:2])+.001)

    def test_traffic_keeps_the_swept_turn_and_the_actual_service(self):
        world,_ = street()
        service = dict(samples=[[8.,6.,0.,1.,0.],[25.,6.,0.,1.,0.]])
        near = s.LineString([[5.,5.],[20.,5.]])
        plain = Traffic(world,[]).reserve(near)
        swept = Traffic(world,[service]).reserve(near)
        # The service turns in the corner outside the straight lane.
        self.assertTrue(plain.covers(s.Point(4.4,4.4)))
        self.assertFalse(plain.covers(s.Point(20.,6.)))
        self.assertTrue(swept.covers(s.Point(20.,6.)))

    def connect(self, blocks, *, barrier=False, crossing=True, deck=None):
        world,faces = street(crossing)
        if barrier:
            faces.extend(quad((0,0,0),(52,0,0),(52,0,2.),(0,0,2.)))
        if deck is not None:
            world['chunks'][0]['alleys'] = [dict(p0=[12.8,4.6,deck], p1=[12.8,12.,deck],width_m=4.)]
            faces.extend(quad((10.8,4.6,deck),(14.8,4.6,deck),(14.8,12.,deck),(10.8,12.,deck)))
        collider = scene(faces)
        batch = SimpleNamespace(tree=s.STRtree([]), scene=lambda paths:collider,
                                assets=SimpleNamespace(changed=lambda:()))
        # A sightline need not have been picked by the earlier greedy matching.
        rows = [dict(bid=9,adjacent=[[14,20.,52.]]),dict(bid=14,adjacent=[])]
        geometry = SimpleNamespace(read_bytes=lambda:json.dumps(world).encode())
        with patch.object(crossings,'District',return_value=batch), \
             patch.object(crossings.survey,'GEOMETRY',geometry):
            return crossings.connect(blocks,[],rows=rows)

    def test_connect_inside_to_inside_via_the_marked_crossing(self):
        blocks = jobs()
        report = self.connect(blocks)
        self.assertTrue(report['ok'],report)
        first, second = blocks
        link, = report['crossings']
        self.assertEqual((link['a'],link['b'],link['walk']),(9,14,1))
        self.assertEqual((link['road_edge_m'],link['road_length_m']),(0.,0.))
        walk = first['walks'][1]
        self.assertEqual(walk[:2],[9,18])
        self.assertEqual(walk[2:5],first['walks'][0][-3:])
        self.assertEqual(walk[-3:],second['walks'][0][-3:])
        self.assertEqual(len(second['walks']),1)
        line = s.LineString(np.asarray(walk[2:]).reshape(-1,3))
        self.assertLessEqual(line.distance(s.Point(link['centre'])),1.4)
        for a,b in zip(line.coords,line.coords[1:]):
            self.assertLessEqual(abs(a[2]-b[2]),.74*math.dist(a[:2],b[:2])+.001)
        self.assertLess(link['centre'][0],10.)
        with self.assertRaisesRegex(ValueError,'already contains crossings'):
            self.connect(blocks)

    def test_other_end_of_the_street_beats_a_long_detour_in_traffic(self):
        # A low deck blocks the near pavement. A high bridge leaves it clear.
        for level, centre in ((1.2,44.75),(4.,7.25)):
            with self.subTest(level=level):
                first = jobs()
                report = self.connect(first, deck=level)
                self.assertTrue(report['ok'],report)
                link, = report['crossings']
                self.assertEqual(link['centre'][0],centre)
                self.assertEqual(link['road_length_m'],0.)
                self.assertEqual(report,self.connect(list(reversed(jobs())),deck=level))

    def test_no_unmarked_road_or_wall_shortcuts(self):
        for options in (dict(crossing=False),dict(barrier=True)):
            with self.subTest(options):
                blocks = jobs()
                report = self.connect(blocks,**options)
                self.assertFalse(report['ok'])
                self.assertEqual(report['crossings'],[])
                self.assertEqual(len(report['failures']),1)
                self.assertEqual(blocks,jobs())


if __name__=='__main__':
    unittest.main()
