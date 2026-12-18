"""Crescent Bay routes measured against actual visual and collision sources."""
from __future__ import annotations

import json
import math
from pathlib import Path
import unittest

import numpy as np
from scipy.spatial import cKDTree

from Tools.qa.auto_qa_runner import evaluate_view, missing_arrival_probes
from Tools.sites.city_gen_v2.coastal_service import FERRY,LIGHTER,FREEBOARD
from Tools.sites.city_gen_v2.geom2d import OBB2D,obb_intersects
from Tools.sites.city_gen_v2.next_routes import turn
from Tools.sites.city_gen_v2.public_places import loop
from Tools.tests.test_meridian_next_harbour import relative
from Tools.unreal import import_public_places
from Tools.world.orbital_decks.clearance import Profile, Rise
from Tools.world.orbital_decks.deck_survey import MeshDirectory, Section

ROOT=loop.ROOT
KIT=loop.KIT
SITE=ROOT/"Content/Places/meridian_next_v2.json"


def quay_scene(doc,dock,stop,opened=True):
    ids=[]
    rows=[]
    def part(pid,x,y,z,angle=0.,scale=1.):
        rows.append([len(ids),0,x,y,z,angle,0.,0.,scale])
        ids.append(pid)
    x,y=loop.SLIPS[stop]
    f=loop.heights(dock)[stop]
    for row in doc["instances"]:
        key=doc["block_part_ids"][row[0]]
        a,b=turn(row[2]-dock["centre"][0],row[3]-dock["centre"][1],-dock["yaw_deg"])
        if key=="meridian_next_chunk_17" or (x-57<a<x+22 and y-15<b<y+72 and row[4]<13.):
            part(key,a-x,b-y,row[4]-f,row[5]-dock["yaw_deg"],row[8] if len(row)>8 else 1.)
    for name in ((loop.GANGWAY,loop.JETTY)[stop],FERRY,loop.CABIN):
        part(name,0.,0.,-FREEBOARD)
    if stop:
        for dx,dy,yaw in loop.SEATING:
            part(loop.SEATS,dx,loop.MALL_Y-y+dy,loop.height_over_market(dock),yaw)
    for u in (-1.,1.):
        for v in (loop.CAB_Y,loop.GATE_Y):
            part(loop.DOOR,u*(loop.OPEN if opened else loop.SHUT),v,0.,180. if u>0. else 0.)
    return {"instances":rows,"block_part_ids":ids}


class CrescentBay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=json.loads(SITE.read_text())
        cls.service=cls.doc["high_line"]["scenic"]
        g=json.loads(loop.GEOM.read_text())
        cls.dock=next(d for c in g["chunks"] for d in c.get("berths",()) if d["number"]==1)
        cls.src=MeshDirectory(KIT)

    def test_runner_requires_both_crossings_and_hoist_directions(self):
        cases = {129:"trip=0-1 landed=1",132:"trip=1-0 landed=1",133:"lift=0-3 landed=1",
                 134:"reception=1",135:"lift=3-0 landed=1"}
        views=[]
        for stage,receipt in cases.items():
            view=dict(id=stage,note=f"survey, {receipt} status",fps=62.,interaction=dict(probed=True,passed=True))
            self.assertEqual(evaluate_view(view)[0],"PASS")
            views.append(view)
            for invalid in (dict(interaction={}),dict(interaction=dict(probed=True,passed=False)),
                            dict(note=""),dict(note=receipt[:-1]+"0")):
                self.assertEqual(evaluate_view(dict(view,**invalid))[0],"FAIL")
            self.assertEqual(missing_arrival_probes([],"all",stage),[stage])
        for i,j in ((0,1),(2,4)):
            self.assertEqual(evaluate_view(dict(views[i],note=views[j]["note"]))[0],"FAIL")
        self.assertEqual(missing_arrival_probes([],"all",-1),[])
        self.assertEqual(missing_arrival_probes(views[:1],"tide_line",-1),[132])
        self.assertEqual(missing_arrival_probes(views[1:],"medina_service",-1),[])
        self.assertEqual(missing_arrival_probes(views[1:3]," tide_line , Medina_service",-1),[129,134,135])

    def test_exact_timetable_and_smooth_camera(self):
        self.assertEqual(self.service,loop.compile_service(self.doc,self.dock))
        for i,path in enumerate(self.service["departures"]):
            dt=self.service["interval_s"]
            q=np.asarray(path)
            self.assertLessEqual(np.max(np.linalg.norm(np.diff(q[:,:3],axis=0),axis=1))/dt,14.)
            self.assertLessEqual(np.max(np.abs(np.diff(q[:,3])))/dt,10.8)
            self.assertLessEqual(np.max(np.linalg.norm(np.diff(q[:,:3],n=2,axis=0),axis=1))/(dt*dt),1.62)
            self.assertEqual(path[0][:3],self.service["departures"][1-i][-1][:3])
            # A full clockwise return is interpolated through -180 degrees.
            self.assertAlmostEqual(q[-1,3]-q[0,3],-360.*i)
            for p in (q[1]-q[0],q[-1]-q[-2]):
                self.assertLess(np.linalg.norm(p[:3]),.063)

    def test_sweep_against_freight_taxis_and_outer_traffic(self):
        fleet=[]
        for r in self.doc["high_line"]["harbour_traffic"]:
            if r["fly"]:
                self.assertGreater(min(p[2] for p in r["track"]),18.)
                continue
            pts=np.asarray([relative(p,self.dock["centre"],self.dock["yaw_deg"]) for p in r["track"]])
            for i,p in enumerate(pts[:-1]):
                u,v=(pts[i+1]-pts[i-1 if i else -2])[:2]
                size=(16.25,5.23) if r["mesh"].endswith(LIGHTER) else (13.24,4.)
                fleet.append((p[:2], OBB2D.create(*p[:2],*size,math.degrees(math.atan2(v,u)))))
        tree=cKDTree([p for p,_ in fleet])
        fixed=[OBB2D.create(*values,0.) for values in ((0.,0.,42.,42.),(0.,-53.8,35.7,12.37),
               (-95.,23.,54.,32.51),(95.,23.,54.,32.51),(0.,-72.77,13.24,3.97))]
        for i in range(2):
            for x,y,yaw in loop.evaluate(i,.04):
                body=OBB2D.create(x,y,13.28,4.04,yaw)
                for idx in tree.query_ball_point((x,y),43.):
                    self.assertFalse(obb_intersects(body,fleet[idx][1],margin=3.),(i,x,y,yaw,fleet[idx][0]))
                self.assertFalse(any(obb_intersects(body,p,margin=1.02) for p in fixed),(i,x,y))
        # Keep air traffic clear of both the clock tower and the pad column.
        for r in self.doc["high_line"]["harbour_traffic"]:
            if r["fly"]:
                for p in r["track"]:
                    x,y,_=relative(p,self.dock["centre"],self.dock["yaw_deg"])
                    self.assertGreater(math.hypot(x-loop.EAST[0],y-loop.MALL_Y),16.)

    def mesh_required(self):
        if not (KIT/"public_places.json").is_file():
            self.skipTest("Generate the public_places kit for source geometry checks")

    def test_asset_signatures(self):
        self.mesh_required()
        parts=import_public_places.validate(KIT)
        self.assertTrue(all(p["triangles"]>0 for p in parts))
        for pid in (loop.CABIN,loop.DOOR):
            self.assertTrue(next(p for p in parts if p["id"]==pid)["collision_triangles"])
            self.assertTrue(next(p for p in parts if p["id"]==pid+"_glass")["glass"])

    def test_grounded_steps_and_passage(self):
        self.mesh_required()
        rise=loop.height_over_market(self.dock)
        stairs=[
            [Rise("boarding",(.0,15.22,.01),(.0,12.672,1.285),3.86,1.65,.63),
             Rise("launch",(.0,8.44,.0),(.0,10.988,1.285),3.86,7.1,.63)],
            [Rise("market",(-41.016,58.6,rise-1.21),(-38.24,58.6,rise),4.4,4.,16.)]]
        for j in range(3):
            y=14.39+j*7.386
            stairs[1].append(Rise("east"+str(j),(.0,y,j*rise/3),(.0,y+4.572,(j+1)*rise/3),5.42,
                                   1.68 if j else 12.4, 1.68 if j!=2 else 19.16))
        for i in range(2):
            site=quay_scene(self.doc,self.dock,i)
            for collision in (True,False):
                for trace in stairs[i]:
                    profile=Profile(self.src,site,trace,collision)
                    for side in (-.49,0.,.49):
                        sample=profile.sample(side,pitch=.075)
                        deck,obstruction=sample[:,3],sample[:,4]
                        error=(deck<-9.)|((obstruction-deck)<2.047)|np.r_[False,np.abs(np.diff(deck))>.234]
                        self.assertFalse(np.any(error),(trace.name,collision,side,sample[error][:4]))

    def test_actual_cabin_barriers(self):
        self.mesh_required()
        for stop in (0,1):
            for opened in (False,True):
                s=quay_scene(self.doc,self.dock,stop,opened)
                sec=self.src.project(s,Section((-10.,-5.,9.,8.),z=0.,res=28))
                a=sec.regions[sec.grid(0.,.0)]
                b=sec.regions[sec.grid(0.,6.4)]
                self.assertTrue(a>0 and b>0)
                self.assertEqual(a==b,opened)
                for x in (-6.,-.53,0.,.53,5.):
                    self.assertGreater(sec.clear[sec.grid(x,0.)],1.04)
                if opened:
                    for y in np.arange(.0,6.59,.11):
                        self.assertGreater(sec.clear[sec.grid(.0,y)],1.37,(stop,y))
        # The jump arc reaches the canopy before it could clear an open-air
        # window. Check the separate glass colliders and the sliding panels.
        s=quay_scene(self.doc,self.dock,0,False)
        sec=self.src.project(s,Section((-8.95,-3.64,7.2,3.63),z=1.18,res=34))
        for x in np.arange(-8.72,6.84,.132):
            for y in (-3.14, loop.CAB_Y if abs(x)<2.18 else 3.14):
                i,j=sec.grid(x,y)
                self.assertTrue(np.any(sec.solid[i-4:i+5,j]),(x,y))

if __name__=="__main__":
    unittest.main()
