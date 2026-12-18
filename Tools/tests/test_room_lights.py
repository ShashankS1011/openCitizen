"""Check room visibility against the live fade rule and two streamed sets.

These count draw-distance candidates. The renderer can reject more on
the frustum or screen size, and actual shadow draws require a GPU test.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import numpy as np

ROOT=Path(__file__).resolve().parents[2]
PRIVATE=ROOT/"Source/SpaceGame/Private"
LIBRARY=ROOT/"Content/Places/CityInteriors"


def world(shell,xyz):
    a=math.radians(shell["yaw_deg"])
    c,s=math.cos(a),math.sin(a)
    x,y,z=xyz
    return np.add(shell["origin"],(x*c-y*s,x*s+y*c,z))


def centre(shell):
    if not shell.get("containment_box_local"):
        return np.array(shell["origin"])
    c=np.array(shell["containment_box_local"]).reshape(2,3).mean(axis=0)
    c[2]=0.
    return world(shell,c)


def fixtures(shell,viewer):
    def area(room):
        a=np.array(room["local_aabb"]).reshape(2,3)
        return np.prod((a[1]-a[0])[:2])
    # The two test addresses use regular ceiling fixtures. Exclude any
    # accidental changes to special cases from the counts below.
    assert shell["theme"]!="underworld_grunge" and shell["seediness"]<.62
    assert "shanty" not in shell.get("material_palette","")
    kharis=shell["planet_theme"]=="arid_frontier"
    rooms=sorted((r for r in shell["rooms"] if r["role"]!="elevator_shaft" and area(r)>=3.5),
                 key=lambda r:(r["floor_idx"],-area(r)))
    for i,room in enumerate(rooms[:18]):
        assert room.get("lighting",{}).get("task_lumens",0)<=100
        box=np.array(room["local_aabb"]).reshape(2,3)
        w,l,h=box[1]-box[0]
        location=box.mean(axis=0)
        location[2]=box[1,2]-(.85 if kharis else .18)
        corner=np.linalg.norm(.5*(box[1]-box[0])+np.abs(location-box.mean(axis=0)))
        radius=min(2000.,max(900.,145.*max(w,l)))
        yield 100.*corner,radius,int(i<6),100.*math.dist(world(shell,location),viewer)


class RoomLights(unittest.TestCase):
    def test_masonry_between_lift_landings(self):
        docs=LIBRARY/"mos_karran_medina_v1_interior_manifest_v2.json"
        towers=[b for b in json.loads(docs.read_text())["full_shells"]
                if b["parent_part_id"]=="kwg_wall_corner_bastion_16m"]
        self.assertEqual(sorted(t["unit_id"] for t in towers),["bldg_00031_u0","bldg_00032_u0","bldg_00047_u0"])
        for t in towers:
            rooms=[r for r in t["rooms"] if r["role"]!="elevator_shaft"]
            self.assertEqual(len(rooms),13)
            for level,n in enumerate([2,2,3,3,3],-1):
                floor=[r for r in rooms if r["floor_idx"]==level]
                self.assertEqual(len(floor),n)
                for room in floor:
                    lo,hi=room["local_aabb"][2::3]
                    self.assertAlmostEqual(lo,3.6*level)
                    self.assertAlmostEqual(hi,3.6*(level+1))

    def test_native_fade_and_streamed_addresses(self):
        compiler=shutil.which("clang++") or shutil.which("g++")
        if not compiler:
            self.skipTest("No C++ compiler available")
        # The same 9 by 9 placement grid as FindEnterableInteriorRoom.
        # Positions are local to bldg_00047_u0 and bldg_14989_u0.
        cases=[("mos_karran_medina_v1","bldg_00047_u0",(-4.87625,-7.2),3,49,18,22,10),
               ("meridian_v11","bldg_14989_u0",(-7.4641375,-2.1546),1,18,6,12,4)]
        with tempfile.TemporaryDirectory() as td:
            exe=Path(td)/"lights"
            src=Path(td)/"lights.cpp"
            src.write_text(NATIVE)
            subprocess.run([compiler,"-std=c++20","-Wall","-Wextra","-Wshadow","-Werror",
                            "-I",str(PRIVATE),str(src),"-o",str(exe)],check=True)
            for city,office,xy,n,all_lamps,shadowed,in_range,shadow_range in cases:
                path=LIBRARY/(city+"_interior_manifest_v2.json")
                shells=json.loads(path.read_text())["full_shells"]
                host,=[s for s in shells if s["unit_id"]==office]
                eye=world(host,(*xy,1.677))
                loaded=[s for s in shells if math.dist(centre(s)[:2],eye[:2])<=28.]
                self.assertEqual(len(loaded),n)
                rows=[r for s in loaded for r in fixtures(s,eye)]
                data="".join(" ".join(map(str,row))+"\n" for row in rows)
                result=subprocess.check_output([str(exe)],input=data,text=True)
                self.assertEqual(list(map(int,result.split())),[all_lamps,shadowed,in_range,shadow_range])


NATIVE=r"""
#include "SpaceRoomLights.h"
#include <cassert>
#include <iostream>
#include <limits>

int main()
{
    using namespace SpaceRoomLights;
    // The camera crosses the upper landing and returns to the street.
    // No gap may leave the landing or the next metre of travel in darkness.
    for(double base : {1.85,10.13,7.66})
    for(int k=-1;k<=3;k++)
    {
        const double lo=base+3.6*k,hi=lo+3.6;
        assert(!BehindSlab(false,lo-24.,lo,hi));
        assert(!BehindSlab(true,std::numeric_limits<double>::infinity(),lo,hi));
        assert(!BehindSlab(true,lo-24.,hi,lo));
        for(int z=-100;z<=460;z++)
        {
            assert(!BehindSlab(true,lo+z*.01,lo,hi));
        }
        for(int deck=-1;deck<=3;deck++)
        for(double eye : {1.236,1.677,1.84,2.128})
        {
            const double at=base+deck*3.6+eye;
            assert(BehindSlab(true,at,lo,hi)==(deck!=k));
        }
    }
    // Verify the actual and offset room corners and short-range court
    // lights as well as the renderer's reduced scalability setting.
    for (double quality : {.5,1.})
    for (FRange old : {FRange{2900.,700.},FRange{7500.,0.},FRange{9000.,0.}})
    for (int reach=150;reach<3100;reach+=27)
    for (int radius=450;radius<2050;radius+=115)
    for (bool shadow : {true,false})
    {
        const auto fit=ForRoom(reach,radius,shadow,old,quality);
        const double first=quality*(fit.End-fit.Fade);
        const double prior=quality*(old.End-old.Fade);
        assert(fit.End<=old.End && first>0.);
        assert(first+.01>=std::min(prior,reach+275.));
        if (!shadow) { assert(first+.01>=std::min(prior,double(radius))); }
        if (fit.End<old.End) { assert(fit.Fade*quality>=254.99); }
    }
    assert(ForRoom(std::numeric_limits<double>::infinity(),900.,true,{7500.,0.},1.).End==7500.);
    assert(ForRoom(937.,1220.,false,{9000.,0.},0.).End==9000.);
    double reach,radius,dist;
    int shadow,count=0,casts=0,nearby=0,casters=0;
    while (std::cin>>reach>>radius>>shadow>>dist)
    {
        const auto fit=ForRoom(reach,radius,shadow!=0,{9000.,0.},1.);
        ++count;
        casts+=shadow;
        if (dist<fit.End) { ++nearby; casters+=shadow; }
    }
    std::cout<<count<<" "<<casts<<" "<<nearby<<" "<<casters<<"\n";
}
"""

