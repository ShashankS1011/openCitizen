"""Regression for residents taking their break at a Tern House riser."""
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import numpy as np

from Tools.sites.city_gen_v2.guesthouse import plan, routes
from Tools.sites.city_gen_v2.walkin_survey import read_triangles

PRIVATE=Path(__file__).resolve().parents[2]/"Source/SpaceGame/Private"


class GuestStair(unittest.TestCase):
    def test_npc_footprint_on_real_steps(self):
        file=plan.KIT/"th01_stair_c.glb"
        if not file.is_file():
            self.skipTest("Tern collision sources not present")
        t=read_triangles(file.read_bytes()).astype(float)
        area=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        # The broad, horizontal upper faces of the treads. Include all
        # three repetitions on the way up to the roof.
        tread=t[(area[:,2]>.618)&(np.ptp(t[:,:,2],axis=1)<.0002)
                &(np.ptp(t[:,:,1],axis=1)<.31)]
        self.assertEqual(len(tread),48)
        self.assertAlmostEqual(float(np.ptp(tread[:,:,1],axis=1).mean()),plan.TREAD,5)
        z=np.unique(np.round(tread[:,0,2],5))
        np.testing.assert_allclose(z,np.arange(1,25)*.17,rtol=1.e-5)
        old_misses=0
        for x,side in [(plan.UP_X,1.),(plan.DOWN_X,-1.)]:
            steps=tread[np.abs(tread[:,:,0].mean(1)-x)<.76]
            self.assertEqual(len(steps),24)
            lo=steps[:,:,1].min(1)
            hi=steps[:,:,1].max(1)
            z=steps[:,0,2]
            # At least three of four rotated probes must stay within
            # the rise tolerance even near a tread edge or handrail.
            def floor(y):
                return np.max(np.where((y[...,None]>=lo)&(y[...,None]<hi),z,-1.),axis=-1)
            y=np.arange(plan.STAIR+.163,plan.HALF-.16,.00317)
            h=floor(y)
            self.assertTrue(np.all(h>0.))
            self.assertTrue(np.all(side*np.diff(h)>=-.0001))
            angles=np.radians(np.arange(0,90,1.)[:,None]+np.arange(4)[None,:]*90.)
            dy=np.cos(angles)*.16
            dh=np.abs(floor(y[:,None,None]+dy)-h[:,None,None])
            old_misses+=np.sum((dh<.16).sum(axis=2)<3)
            self.assertTrue(np.all((dh<.185).sum(axis=2)>=3))
            # The new torso sweep clears any tread within its stride.
            # Its unchanged 24cm radius stays clear of either baluster.
            self.assertLess(.709+.24+.01,1.028-.041)
            lookahead=.01+.24+.113
            for s in [1.,-1.]:
                points=y+s*lookahead
                mask=(points>plan.STAIR)&(points<plan.HALF)
                self.assertLess(np.max(floor(points[mask])-h[mask]),.38)
        self.assertGreater(old_misses,1000)

    def test_gallery_contacts_are_not_scheduled_on_the_stair(self):
        for index in range(17):
            for label,_,base,_,_,points in routes.posts(index):
                for x,y,_ in [base]+[q[0] for q in points]:
                    self.assertFalse(4.926<=x<=9.695 and 1.553<=y<=8.734,label)
        # The old 30.6 cm maximum was the rounded capsule, still on the
        # second tread while within the 11.8 cm waypoint gate.
        expected=math.sqrt(.34**2-(plan.TREAD-.118)**2)+.0215
        self.assertLess(abs(expected-.306),.002)
        self.assertLess(expected,.34)

    def test_native_circulation(self):
        cxx=os.environ.get("CXX") or shutil.which("clang++") or shutil.which("g++")
        if not cxx:
            self.skipTest("No C++ compiler available")
        with tempfile.TemporaryDirectory() as td:
            test=Path(td)/"stairs.cpp"
            test.write_text(SOURCE)
            exe=Path(td)/"stairs"
            subprocess.run([cxx,"-std=c++20","-Wall","-Wextra","-Wshadow","-Werror",
                            "-I",str(PRIVATE),str(test),"-o",str(exe)],check=True)
            subprocess.run([str(exe)],check=True)


SOURCE=r"""
#include "SpaceGuestStair.h"
#include <cassert>
using namespace TernStair;
int main()
{
    assert(!Passage(4.479,2.482,8.16));
    assert(!Passage(4.579,5.12,4.08));
    assert(Passage(6.403,3.616,0.));
    assert(Passage(8.564,2.482,4.08));
    assert(!Exit(3.22,3.87,4.08).Used);
    for (double X : {First,Return})
    for (double O : {0.,Level,2.*Level})
    {
        const double U=X==First ? 1. : -1.;
        const double Low=O+(X==First ? 0. : .5*Level);
        for (int S=0;S<=1212;++S)
        {
            const double Along=S*.003;
            const double Y=(X==First ? Foot : Head)+U*Along;
            const double Ramp=Low+Along*Rise/Run;
            const double H=Support(X,Y,Ramp,.34);
            assert(H>=Ramp-.001 && H-Ramp<.235);
            const auto Path=Exit(X,Y,H);
            assert(Path.Used>=2 && Path.Used<=4);
            const auto Goal=Path.Via[Path.Used-1];
            assert(!Passage(Goal.X,Goal.Y,Goal.Z));
            assert(std::abs(Goal.Z-O-(X==First ? 0. : Level))<.005);
        }
        for (double Dt : {.014,.033,.052,.087})
        for (double Offset : {-.44,-.18,.0,.238,.471})
        {
            double P=X+Offset;
            for(int I=0;I<120;++I)
                P+=Sidestep(P,5.3,.59,.34,1.,Dt)*Dt;
            assert(std::abs(P-X)>=.699 && std::abs(P-X)<.71);
            assert(Sidestep(P,5.3,.59,.34,1.,Dt)==0.);
        }
    }
    assert(Sidestep(First,5.3,.59,4.,1.,.04)==0.);
    assert(Sidestep(Return,5.3,.59,.34,.0,.04)==0.);
    assert(std::abs(Support(First,Foot+.118,4.08,.34)+.0215-4.386)<.002);
}
"""

