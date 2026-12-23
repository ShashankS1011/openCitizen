"""A frontage joins existing public navigation at real, distinct elevations."""
from types import SimpleNamespace
import unittest

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts.crossings_graph import Graph
from Tools.sites.city_gen_v2.districts.legacy_links import frontage, tower_steps
from Tools.sites.city_gen_v2.quarters.plan import Axis


class StreetLinks(unittest.TestCase):
    def test_register_only_a_numbered_street_vertex(self):
        data=dict(walks=[[1,18,1.,1.,1.,2.,2.,2.,3.,3.,3.],[1,14,4.,4.,4.,5.,5.,5.]],
                  walkways=dict(points=[[0,0,2],[1,1]]))
        self.assertEqual(frontage._signed(data),[(1.,1.,1.),(3.,3.,3.)])

    def test_choose_the_wall_normal_and_still_walk_out_the_toe(self):
        points=np.array([[1.,0.,0.],[1.5,0.,0.],[2.5,0.,.35],[3.,0.,.35],
                         [3.,.25,.35],[3.,.75,.35],[3.,1.25,.35]])
        gates={(72,2000000):points,(72,4):points}
        index=frontage._axes(gates)
        self.assertTrue(np.array_equal(index[72,2000000],[[1.,0.,0.],[1.,.5,0.]]))
        self.assertIs(index[72,4],points)
        self.assertIs(gates[72,2000000],points)
        self.assertEqual(tuple(points[1]),(1.5,0.,0.))

    def test_no_bridges_or_car_lanes_selected_as_sidewalk_starts(self):
        arm=SimpleNamespace(start=((0.,0.,5.),(0.,3.,5.)),end=((15.,0.,5.),(15.,3.,5.)),
                            outside=lambda t:(15.*t,3.,5.),curb=lambda t:(15.*t,0.,5.))
        pts=[(4.,1.,5.),(4.,1.,8.),(4.,-.1,5.),(4.,5.,5.),(14.,1.,5.)]
        candidates=frontage._sidewalk_nodes(pts,-2,[(arm,[])],np.array([[2.,2.]]),8.)
        self.assertEqual(list(candidates),[(-2,0)])
        self.assertEqual(tuple(candidates[-2,0][0]),pts[0])

    def test_old_node_on_same_side_or_marked_crossing_only(self):
        net=Graph()
        a,b,c,d=[(x,0.,0.)for x in range(4)]
        net.join(a,b)
        net.join(b,c)
        net.join(c,d)
        net.zebra.add(c)
        net.gates={(1,1):a,(2,1):b,(-2,34):b,(3,1):d,(4,1):(3.,0.,2.)}
        choices=list(frontage._choices(net,[(1,1)],list(net.gates),8.))
        self.assertEqual({other:centres for cost,key,other,centres,path in choices},
                         {(-2,34):[],(3,1):[c]})

    def test_duplicate_flight_or_bad_profile_cannot_replace_original_gate(self):
        flight=dict(index=4,bid=762,points=[(0.,0.,0.),(1.,0.,.1)])
        with self.assertRaises(ValueError):
            tower_steps.supplied([flight,dict(flight)])
        with self.assertRaises(ValueError):
            tower_steps.supplied([dict(flight,points=[(0.,0.,0.),(1.,0.,.9)])])

    def test_portal_shared_by_the_two_wings_does_not_gain_a_third_fake_branch(self):
        top=(3.,4.,1.)
        plan=dict(z=1.,axis=Axis(0.,0.,0.),reach=s.box(-9.,-9.,9.,9.),
                  flights={1:np.array([(1.,4.,0.),top]),2:np.array([(5.,4.,0.),top])},
                  outlets=[(3100001,top,np.array([0.,1.])),(3100002,(3.,-4.,1.),np.array([0.,-1.]))])
        paths=tower_steps.fixed(plan)
        self.assertEqual([(item.kind,item.source)for item in paths],
                         [('gate',1),('gate',2),('lobby',3100002)])
        self.assertEqual(tuple(paths[-1].points[0]),(3.,-4.,1.))
