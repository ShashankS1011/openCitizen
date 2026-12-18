"""Archive Crossing. Drive the real action plan and survey its entire route."""
from __future__ import annotations

from collections import defaultdict
import json
import math
import unittest

import numpy as np

from .test_arcade_card import native
from ..sites.city_gen_v2.streets import plan,walksheet,survey
from ..sites.city_gen_v2.arcades import access
from ..sites.city_gen_v2.arcades.layout import relative
from ..sites.city_gen_v2.winter_garden.survey import Volume


DISPLAY=r"""
#include "SpaceStreetWalk.h"
#include <iostream>
#include <iomanip>
#include <cassert>

int main()
{
    std::cout << std::fixed << std::setprecision(6);
    for (int Stage=292; Stage<=307; ++Stage)
    {
        for (int Style=0;Style<4;++Style)
        {
            StreetVisit::FSession State;
            if (Style==1)
            {
                State.bOrder=true;
                State.Letter=Stage==304 ? StreetVisit::ELetter::Landed :
                    Stage==305 ? StreetVisit::ELetter::Read : StreetVisit::ELetter::Cradle;
            }
            StreetWalk::Each(Stage,Style<2,Style%2,State,[&](auto A, auto D, const char* File, double Hold, auto Act, int Code)
            {
                std::cout<<Stage<<" "<<Style<<" "<<int(Act)<<" "<<A.X<<" "<<A.Y<<" "<<A.Z<<" "
                         <<D.X<<" "<<D.Y<<" "<<D.Z<<" "<<Hold<<" "<<Code<<" "<<File<<"\n";
                if (Act>=StreetWalk::EAct::Volunteer) { assert(Style<2); }
                assert(A.Distance(D)<64.);
            });
        }
    }
}
"""


def paths():
    result=defaultdict(list)
    for line in native(DISPLAY,paint=True).splitlines():
        line=line.split()
        result[tuple(map(int,line[:2]))].append((int(line[2]),tuple(map(float,line[3:6])),
                     tuple(map(float,line[6:9])),float(line[9]),int(line[10]),line[11] if len(line)>11 else ""))
    return result


def check(sequences,city,solid):
    # Test each distinct segment once in both directions, even on the
    # standalone and no-resident branches and the alternate chair.
    unique=set()
    for key,points in sequences.items():
        for p,q in zip(points,points[1:]):
            a,b=p[1],q[1]
            if math.dist(a,b)>.001: unique.add(tuple(sorted((a,b))))
    owner=lambda a:min(survey.LEVELS,key=lambda frame:math.dist(frame[:3],a))
    groups=defaultdict(list)
    for a,b in sorted(unique):
        groups[owner(a)].append((a,b))
    count=0
    bad=[]
    for frame,legs in groups.items():
        site=city.local(frame,103.)
        lines=[np.asarray((relative(frame,a),relative(frame,b)))for a,b in legs]
        region=np.concatenate(lines)
        v=Volume(city.src,site,region.min(0)-[1.2,1.2,1.6],region.max(0)+[1.2,1.2,2.81],solid)
        for (a,b),line in zip(legs,lines):
            ok,stats=access.station(v,site,line,solid,pitch=.081,offset=.362)
            if not ok:
                bad.append((a,b,stats))
                continue
            count+=stats[0]
    return len(unique),count,bad


class StreetWalk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.routes=paths()
        cls.data=json.loads(plan.OUT.read_text())
        cls.city=plan.load(layer=cls.data)

    def test_actions_have_route_and_framing(self):
        self.assertEqual(len(self.routes),16*4)
        self.assertEqual(walksheet.header(),walksheet.OUT.read_text())
        for key,poses in self.routes.items():
            self.assertTrue(poses[0][3]>0. and poses[-1][3]>0.,key)
            self.assertTrue(sum(math.dist(a[1],b[1]) for a,b in zip(poses,poses[1:]))>2.,key)
            for act,here,look,hold,code,tag in poses:
                if act or hold:
                    self.assertTrue(tag and hold>0. and math.dist(here[:2],look[:2])>.166,(key,tag))
        self.assertIn("archived",[p[-1] for p in self.routes[307,1]])
        self.assertNotIn("crank",[p[-1] for p in self.routes[307,1]])
        self.assertIn("crank",[p[-1] for p in self.routes[307,0]])

    def test_queue_positions_and_views(self):
        # Even if every visitor paused on their next public mark, a
        # player should pass between the opposing walking lanes, find
        # a clear call button and walk past the news cart and its buyer.
        waits=np.array([position["point"] for entry in self.data["npc_spots"]
                        for position in [entry,*entry.get("windows",())]])
        for key,path in self.routes.items():
            if key[1] not in (0,1):continue
            for first,second in zip(path,path[1:]):
                act,foot,look,_,_,name=first
                def nearest(points,start,end):
                    offset=points-np.asarray(start)
                    segment=np.subtract(end,start)
                    s=np.clip(offset@segment/max(1.e-8,segment@segment),.0,1.)
                    return float(np.linalg.norm(offset-s[:,None]*segment,axis=1).min())
                self.assertGreater(nearest(waits,foot,second[1]),.705,(key,name,foot))
                if act==1:
                    self.assertGreater(nearest(waits[:,:2],foot[:2],look[:2]),.441,(key,name,look))

    def test_unbroken_floor_and_clearance(self):
        for solid in (True,False):
            n,probes,bad=check(self.routes,self.city,solid)
            self.assertFalse(bad)
            self.assertGreater(n,65)
            self.assertGreater(probes,14000)

