"""Exercise the routes, physical controls and additive Kharis overlay on CPU."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from Tools.sites.city_gen_v2.rain_house import plan as a, routes as r, survey

PRIVATE=a.ROOT/"Source"/"SpaceGame"/"Private"
def native(body):
    cxx=os.environ.get("CXX") or shutil.which("clang++") or shutil.which("g++")
    if not cxx:
        raise unittest.SkipTest("Needs a C++20 compiler")
    with tempfile.TemporaryDirectory() as tmp:
        test=Path(tmp)/"check.cpp"
        test.write_text(body)
        path=Path(tmp)/"check"
        subprocess.run([cxx,"-std=c++20","-Wall","-Wextra","-Werror","-Wshadow","-O2",
                        "-I",str(PRIVATE),str(test),"-o",str(path)],check=True)
        return subprocess.check_output([str(path)],text=True)

ROUTES=r"""
#include "SpaceRainWalk.h"
#include "SpaceBastionWalk.h"
#include <cstdio>
int main()
{
    for (int N=222;N<230;++N)
        for (int Crew=0;Crew<2;++Crew)
            for (int Order=0;Order<3;++Order)
                RainWalk::Route(N,Crew!=0,Order,[&](const auto& M)
                {
                    std::printf("%d %d %d %.5f %.5f %.5f %d %d %d %.2f %s\n",N,Crew,Order,
                        M.Foot.X,M.Foot.Y,M.Foot.Z,int(M.Task),int(M.Item),int(M.Staff),M.Wait,M.Name);
                });
    using namespace SpaceBastionWalk;
    for (const auto& P:Hall) std::printf("230 1 0 %.5f %.5f 0 0 0 0 0\n",P.X,P.Y);
    for (const auto& P:Loft) std::printf("231 1 0 %.5f %.5f 10.8 0 0 0 0\n",P.X,P.Y);
    std::printf("230 1 0 %.5f %.5f 0 0 0 0 0\n",Car.X,Car.Y);
    std::printf("231 1 0 %.5f %.5f 10.8 0 0 0 0 0\n",Car.X,Car.Y);
}
"""

def walks():
    rows={}
    for line in native(ROUTES).splitlines():
        n,c,q,x,y,z,act,item,host,t,*tag=line.split()
        rows.setdefault((int(n),int(c),int(q)),[]).append(
            ((float(x),float(y),float(z)),int(act),int(item),int(host),float(t),"".join(tag)))
    return rows


def legs(rows):
    seen=set()
    def key(u,v):
        return tuple(sorted(tuple(round(j,5) for j in p) for p in (u,v)))
    for path in r.WALKS.values():
        for u,v in zip(path,path[1:]):
            seen.add(key(u,v))
    for (num,c,q),path in rows.items():
        if num>=230:
            continue
        feet=[s[0] for s in path]
        for j,(u,v) in enumerate(zip(feet,feet[1:])):
            k=key(u,v)
            if k not in seen and math.dist(u,v)>.02:
                yield f"take_{num}_{c}_{q}_{j}",[u,v]
                seen.add(k)


class RainHouse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=walks()

    def test_all_routes_against_collision_and_visible_triangles(self):
        self.assertEqual(len(self.rows),50)
        passages=dict(legs(self.rows))
        audit=survey.survey(extra=passages)
        for layer in ("visual","collision"):
            result=audit[layer]
            self.assertTrue(result["passable"])
            self.assertGreater(result["samples"],10800)
            self.assertLess(result["maximum_step_m"],.19)
            self.assertGreater(result["clearance_m"],2.14)
            self.assertGreaterEqual(result["sightlines"],21)
            self.assertEqual(result["aim_variants"],42)
            self.assertGreaterEqual(result["narrowest_post_m"],.39)


    def test_locked_panels_and_imports(self):
        import hashlib
        from Tools.sites.city_gen_v2.rain_house import layout, site_frame
        city,units=site_frame.base()
        data=json.loads(a.DATA.read_text())
        self.assertEqual(data,json.loads(json.dumps(layout.generate(a.KIT),allow_nan=False)))
        self.assertEqual(data["interiors_sha1"],hashlib.sha1(
            (site_frame.sites.SIDECARS/site_frame.sites.MANIFEST).read_bytes()).hexdigest())
        self.assertEqual([len(data[k]) for k in ("required","cuts","reseat","instances","npc_spots","fixtures","walk_paths")],
                         [46,6,4,18,7,22,62])
        self.assertEqual([data["base_seed"],data["seeded_staff"],data["expected_staff"]],[202612,120,130])
        self.assertEqual([p["index"] for p in data["cuts"]+data["reseat"]],list(a.REPLACE|a.RESEAT))
        for row in data["cuts"]+data["reseat"]:
            old=city["instances"][row["index"]]
            self.assertEqual(row["original"],old)
            self.assertEqual(row["old_id"],city["block_part_ids"][old[0]])
            if "entry" in row:
                instance=data["instances"][row["entry"]]
                self.assertEqual(data["block_part_ids"][instance[0]],a.REPLACE[row["index"]][1])
                self.assertEqual(instance[2:],[54.447,208.934,17.69,14.])
            else:
                new=row["changed"]
                self.assertEqual(new[:2],old[:2])
                self.assertGreaterEqual(new[8],.792)
                self.assertTrue(all(abs(new[k]-old[k])<(4. if k==4 else 7.) for k in (2,3,4)))
        for b in data["full_shells"]:
            old=units[b["unit_id"]]
            self.assertIn(b["unit_id"],(a.MARKET,a.HOUSE))
            self.assertEqual(old["origin"],b["origin"])
            self.assertEqual(old["flush_street_doorway"],b["flush_street_doorway"])
            self.assertEqual(b["parent_part_id"],"fs_wall_arch_door_4m")
            self.assertEqual(len(b["rooms"]),6 if b["unit_id"]==a.MARKET else 10)
        self.assertTrue(all(len(p["points"])==2 for p in data["walk_paths"]))
        self.assertTrue(all(k.startswith("rain_") for k in data["player_spots"]))
        for p,mark in zip(data["npc_spots"],(a.HOST,a.ARTISAN,a.KILNER,a.SERVER)):
            self.assertLess(math.dist(a.world(*mark),p["point"]),.002)
        parts=json.loads((a.KIT/a.MANIFEST).read_text())["parts"]
        self.assertEqual([len(parts),sum(p["glass"] for p in parts),sum(p["moving"] for p in parts)],[28,3,10])
        expected=set()
        for p in parts:
            pid=p["id"]
            sig=hashlib.sha256()
            for token in ("","_c") if p.get("collision_triangles") else ("",):
                name=pid+token
                expected.add(name)
                raw=(a.KIT/(name+".glb")).read_bytes()
                self.assertEqual(raw[:4],b"glTF")
                sig.update(raw)
                self.assertIn(f"{a.FOLDER}/SM_{name}",data["required"])
            self.assertEqual(sig.hexdigest(),p["signature"])
        self.assertEqual(len(expected),43)

    def test_every_job_has_service_and_an_unstaffed_alternative(self):
        for (stage,staff,shift),path in self.rows.items():
            if stage>=230:
                continue
            named={p[-1]:p for p in path if p[-1]}
            self.assertTrue(path[0][-1] and path[-1][-1])
            self.assertFalse(any(p[2] and p[3]!=4 for p in path))
            if not staff:
                self.assertTrue(all(p[3]==4 for p in path))
            if stage==229:
                self.assertIn("taste",named)
                self.assertIn("tea",named)
                self.assertEqual(named["measure"][2],3+shift)
                actor=named[("cloth","kiln","mint")[shift]]
                self.assertEqual(actor[3],shift+1 if staff else 4)
                if not staff:
                    self.assertIn(actor[2],(7,9,10))
                self.assertEqual(sum(p[3]!=4 for p in path),3 if staff else 0)
            if stage==226:
                self.assertNotEqual(named["wrong"][2],named["measure"][2])
                self.assertEqual(named["measure"][2],3+shift)
                self.assertIn("overflow",named)
                self.assertIn("early",named)
                self.assertIn("ledger",named)
            if stage in (225,228,229):
                feet=[p[0] for p in path]
                self.assertGreater(max(p[2] for p in feet)-min(p[2] for p in feet),6.9)
        cpp=(PRIVATE/"SpaceAutoQA.cpp").read_text()
        runner=(a.ROOT/"Tools/qa/auto_qa_runner.py").read_text()
        for i in range(222,232):
            for text in (f"case {i}:",f'{{{i}, TEXT("'):
                self.assertIn(text,cpp)
            self.assertRegex(runner,rf'{i}: "[a-z_]+=1"')

    def test_bastion_approaches(self):
        base=json.loads((a.DATA.parent/"mos_karran_medina_v1_interior_manifest_v2.json").read_text())
        room=next(u for u in base["full_shells"] if u["unit_id"]=="bldg_00047_u0")
        shaft=room["envelope"]["elevator_shaft_xy"]
        self.assertEqual(room["parent_part_id"],"kwg_wall_corner_bastion_16m")
        self.assertEqual(len(room["elevators"][0]["stops"]),4)
        for floor,stage in ((0,230),(3,231)):
            feet=[row[0] for row in self.rows[stage,1,0]]
            self.assertEqual(feet[-1],(shaft["x"],shaft["y"],floor*3.6))
            for u,v in zip(feet,feet[1:]):
                for j in range(81):
                    x,y,z=(p+(q-p)*j/80 for p,q in zip(u,v))
                    for item in room["props"]:
                        if item["floor_idx"]!=floor:
                            continue
                        x0,y0,z0,x1,y1,z1=item["local_aabb"]
                        if z1>z+.2 and z0<z+1.9:
                            distance=math.hypot(max(x0-x,0.,x-x1),max(y0-y,0.,y-y1))
                            self.assertGreater(distance,.418,(stage,x,y,item["prop_id"]))

    def test_tax_and_travel_independent_well(self):
        native(METER)

    def test_stair_and_no_hanging_around(self):
        native(STAIRS)

    def test_room_ambience(self):
        native(SOUND)

METER=r"""
#include "SpaceRainMeter.h"
#include <cassert>
#include <limits>
#include <set>
using namespace Rain;
int main()
{
    constexpr double Inf=std::numeric_limits<double>::infinity();
    constexpr double NaN=std::numeric_limits<double>::quiet_NaN();
    Meter Test;
    assert(!Test.Ready(Inf));
    assert(Test.Issue(Inf,{0,4})==EEvent::None);
    assert(Test.Turn(NaN)==EEvent::None);
    for (Order Bad: {Order{-1,2},Order{3,2},Order{1,5},Order{1,1}})
        assert(Test.Issue(4.,Bad)==EEvent::None);
    std::set<int> All;
    for (int I=-2;I<72;++I)
    {
        for (int H=0;H<24;++H)
        {
            auto Quote=Shift(I,H);
            assert(Quote.Valid());
            assert(Quote==Shift(I+9,H+.99));
            if (H%8!=0) assert(Quote==Shift(I,H-1));
            All.insert(Quote.Outlet*10+Quote.Measures);
        }
    }
    assert(All.size()==9);
    for (int I=0;I<3;++I)
    for (int N=2;N<=4;++N)
    for (double Fps: {9.,15.,24.,30.,36.,60.,90.,144.,288.})
    {
        Meter M;
        const Order O{I,N};
        double T=10.;
        assert(M.Issue(T,O)==EEvent::Issue);
        assert(M.Issue(T,O)==EEvent::None && M.Quote(-10,22.3)==O);
        assert(M.Tap(T-1.,I)==EEvent::None);
        assert(M.Tap(T,-1)==EEvent::None && M.Tap(T,3)==EEvent::None);
        assert(M.Advance(Inf)==EEvent::None && M.Press(T)==EEvent::None);
        assert(M.Collect(T,true,1)==EEvent::None);
        assert(M.Deliver(T,O.Recipient())==EEvent::None);
        if (!M.Selected()) assert(M.Tap(T,I)==EEvent::Mismatch);
        for (int C=0;C<3;++C)
        {
            assert(M.Turn(T)==EEvent::Click);
            assert(M.Turn(T+.391)==EEvent::None);
            assert(M.Tap(T+.398,I)==EEvent::None);
            const double A=M.Pointer(T),B=M.Pointer(T+.195),D=M.Pointer(T+TurnDuration);
            assert(A<B && B<D && std::abs(A+120.-D)<.00001);
            T+=.551;
        }
        while (!M.Selected()) { assert(M.Turn(T)==EEvent::Click); T+=.514; }
        assert(M.Tap(T,(I+1)%3)==EEvent::Mismatch);
        T+=6000.; // Leaving the tap shut indefinitely never consumes the slip.
        assert(M.Tap(T,I)==EEvent::Start);
        assert(M.Turn(T+.04)==EEvent::None && M.Tap(T+.09,(I+1)%3)==EEvent::Mismatch);
        assert(M.Tap(T+.193,I)==EEvent::Short && M.Errors==1);
        assert(M.Tap(T+.453,I)==EEvent::None);
        assert(M.Gauge(I,T+.243)>M.Gauge(I,T+.866));
        assert(M.Valve(I,T+.417)==0. && M.Gauge((I+1)%3,T+.232)==0.);
        T+=1.;
        assert(M.Tap(T,I)==EEvent::Start);
        assert(M.Advance(T+16.)==EEvent::Spill);
        assert(M.Level==0. && M.WetLevel==Capacity);
        assert(M.Tap(T+16.273,I)==EEvent::None);
        T+=17.;
        assert(M.Tap(T,I)==EEvent::Start);
        T+=(N+Window+.001)/Flow(I);
        assert(M.Tap(T,I)==EEvent::Spill && M.Errors==3);
        T+=10.;
        assert(M.Tap(T,I)==EEvent::Start);
        int Frames=0;
        while (M.Level<N-.074)
        {
            const double Old=M.Level;
            T+=1./Fps;
            assert(M.Advance(T)==EEvent::None && M.Level>Old && M.Gauge(I,T)==M.Level);
            assert(M.Advance(T)==EEvent::None && M.Level==M.Gauge(I,T));
            assert(++Frames<Fps*9.);
        }
        assert(M.CanClose() && M.Tap(T+1./Fps,I)==EEvent::Level);
        T+=.4;
        assert(M.HasWater() && M.Tap(T,I)==EEvent::None && M.Turn(T)==EEvent::None);
        assert(M.Press(T-1.)==EEvent::None && M.Press(T)==EEvent::Seal);
        assert(M.Press(T+.002)==EEvent::None);
        assert(M.Stamp(T)==0. && M.Stamp(T+.33)==1. && M.Stamp(T+.881)==0.);
        T+=8.;
        assert(M.Deliver(T,EPost::Clerk)==EEvent::None);
        assert(M.Deliver(T,EPost::Other)==EEvent::None);
        assert(M.Deliver(T,O.Recipient())==EEvent::Hand);
        assert(M.Deliver(T,O.Recipient())==EEvent::None);
        assert(M.Collect(T,false,7)==EEvent::None && M.Active() && M.Served==0);
        assert(M.Collect(T,true,7)==EEvent::Tea && M.Served==1);
        assert(M.Collect(T,true,7)==EEvent::None);
        assert(!M.Active() && !M.Ready(T) && M.Cooldown(T)==Rest);
        assert(M.Issue(T+Rest-.01,O)==EEvent::None);
        assert(M.Quote(7,12.2).Outlet==(I+1)%3 && M.Quote(8,12.2)==Shift(8,12.2));
        assert(M.Cancel()==EEvent::None && M.Cooldown(T)==Rest);
        assert(M.Issue(T+Rest,O)==EEvent::Issue && M.Served==1);
        assert(M.Cancel()==EEvent::Return && !M.Active() && M.Cancel()==EEvent::None);
        assert(!M.Opening() && M.Gauge(I,T)==0. && M.Valve(I,T)==0.);
    }
}
"""


STAIRS=r"""
#include "SpaceRainStair.h"
#include <cassert>
using namespace RainStair;
int main()
{
    assert(!Passage(8.,16.,Roof));
    assert(!Passage(8.,12.,Ground));
    assert(!Passage(5.83,17.1,Middle));
    assert(!Passage(12.8,12.,Middle));
    for (double Y:{LowerY,UpperY})
    for (double Sign:{-1.,1.})
    {
        const bool Lower=Y==LowerY;
        const double Center=Y+Lane*Sign;
        const Flight Runway(Center);
        const bool ToHalf=(Sign>0.)==Lower;
        const double Lo=Lower ? Ground : Middle;
        const double Hi=Lower ? Middle : Roof;
        const double Half=.5*(Lo+Hi);
        assert(Runway.Outbound==ToHalf && Runway.Center==Center && Runway.Begin()==(ToHalf ? Lo : Hi));
        for (double Radius:{.08,.24,.34,.362})
        {
            double Previous=Runway.Foot(ToHalf ? First-.5 : Last+.5,Radius);
            for (int I=-45;I<386;++I)
            {
                const double X=ToHalf ? First+I*.01 : Last-I*.01;
                const double Z=Runway.Foot(X,Radius);
                assert(Z>=(ToHalf ? Lo : Half)-.001 && Z<=(ToHalf ? Half : Hi)+.001);
                assert(Z>=Previous-.00001 && Z-Previous<.16375);
                if (Runway.Tread(X,Center))
                {
                    assert(Passage(X,Center,Z));
                    const auto Way=Exit(X,Center,Z);
                    assert(Way.Size>0 && Way.Size<=4);
                    assert(!Passage(Way.Via[Way.Size-1].X,Way.Via[Way.Size-1].Y,Way.Via[Way.Size-1].Z));
                    assert(Way.Via[Way.Size-1].Z==Runway.Begin());
                }
                Previous=Z;
            }
            assert(std::abs(Previous-(ToHalf ? Half : Hi))<1.e-4);
        }
        auto End=Exit(Turn,Center,Half);
        assert(End.Size==4 && End.Via[0].Z==Half && End.Via[1].Z==Runway.Begin());
        const double Across=ToHalf ? Hi : Lo;
        auto Back=Exit(First-.37,Center,Across);
        assert(Back.Size==1 && Back.Via[0].Z==Across);
    }
}
"""

SOUND=r"""
#include "SpaceRainSound.h"
#include <array>
#include <cassert>
#include <limits>
using namespace RainAudio;
int main()
{
    const Ear Dry={6.,12.31,-1.68,1.,0.,0.};
    const Ear Reverse={6.,12.31,-1.68,-1.,0.,0.};
    const Ear Speaking={6.,12.31,-1.68,-1.,0.,1.};
    const Ear Distant={98.,9.,.1,1.,0.,0.};
    const Ear Above={6.,12.31,1.81,1.,0.,0.};
    const auto Basin=[](const Ear& E) { return E.Source(7.,11.32,-2.07,4.585); };
    const auto L=Basin(Dry),R=Basin(Reverse);
    assert(L.L==R.R && L.R==R.L && L.R>L.L);
    assert(Basin(Distant).R==0.);
    assert(Basin(Speaking).R<R.R*.3f);
    assert(Basin(Above).R<L.R*.22f);
    for (int I=0;I<5;++I)
    {
        House Synth;
        std::array<std::int16_t,1440> B{};
        Mix C;
        Synth.Render(C,B.data(),720);
        for (const auto V:B) assert(!V);
        switch (I)
        {
        case 0: C.Basin=L; break;
        case 1: C.Basin=L; C.Running=1.f; break;
        case 2: C.Loom=L; C.Weaving=1.f; break;
        case 3: C.Clay=L; C.Spinning=1.f; break;
        case 4: C.Tea=L; break;
        }
        double EL=0.,ER=0.;
        int Peak=0;
        for (int J=0;J<600;++J)
        {
            C.Full=static_cast<float>(J)/600.f;
            if (I==1 && J>530) { C.Running=0.f; C.Drain=1.f; }
            Synth.Render(C,B.data(),720);
            for (int K=0;K<1440;K+=2)
            {
                EL+=B[K]*B[K];
                ER+=B[K+1]*B[K+1];
                Peak=std::max(Peak,std::abs(B[K+1]));
            }
        }
        assert(ER>EL*1.7 && Peak>483 && Peak<30000);
        assert(std::sqrt(ER/(720.*600))>65.);
        for (int J=0;J<40;++J) Synth.Render({},B.data(),720);
        for (const auto V:B) assert(std::abs(V)<=1);
    }
}
"""

