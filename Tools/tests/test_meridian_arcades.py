"""One physical route from the Lantern Express to a local shop.

Check representative QA steps against the actual geometry as well as the
full set of selected addresses, preserving the published lobby contract.
"""
from __future__ import annotations
from collections import Counter,defaultdict
import hashlib
import json
import math
import unittest
import numpy as np

from Tools.sites.city_gen_v2.arcades import access,checkpoints,kit,layout,plan as a,routes,survey,post,keepsakes
from Tools.sites.city_gen_v2.winter_garden.survey import Volume
from Tools.world.orbital_decks.clearance import Profile
from Tools.tests.test_arcade_card import native
from Tools.unreal import import_meridian_arcades as importer


WALK=r"""
#include "SpaceArcadeWalk.h"
#include <cstdio>

int main()
{
    using namespace ArcadeWalk;
    static_assert(Discontinuity(EAct::Lift) && Discontinuity(EAct::Transfer) && !Discontinuity(EAct::Walk));
    static_assert(Boulevard(1125.,.042,411.,.999,.52));
    static_assert(!Boulevard(1773.,-.117,920.,1.,2.));
    static_assert(!Boulevard(1125.,.042,329.,.999,1.));
    static_assert(!Boulevard(1125.,.042,411.,.73,.52));
    static_assert(!Boulevard(1125.,.042,411.,.999,.31));
    static_assert(!Boulevard(833.,.042,411.,.999,.52));
    for (int I=256;I<=271;++I)
    {
        int Plot=Branches[I-256];
        Frame Hall{};
        switch (Plot) { FRAMES }
        Frame House=I==258 || I==259 ? CROWN_DESK : UPTOWN_DESK;
        for (int Staff=0;Staff<=1;++Staff)
        {
            int Leg=0;
            Plan(I,Staff!=0,I==267,Hall,House,[&](Point A,Point B,double Hold,const char* Tag,EAct Op,int Side)
            {
                assert(std::isfinite(A.X+A.Y+A.Z+B.X+B.Y+B.Z));
                assert(Hold>0. || Op==EAct::Walk);
                assert(Op<EAct::Reserve || Staff || Op==EAct::Deliver);
                std::printf("%d %d %d %d %.6f %.6f %.6f %.6f %.6f %.6f %d %d %d %s\n",I,Plot,Staff,Leg++,
                    A.X,A.Y,A.Z,B.X,B.Y,B.Z,int(Op),Side,int(Discontinuity(Op)),*Tag ? Tag : "-");
            });
        }
    }
}
"""


def itineraries(layer,hotels):
    def frame(f):
        return "Frame{{%f,%f,%f},%f}"%tuple(f)
    cards="\n".join(f"case {x['plot']}: Hall={frame(x['origin'])}; break;" for x in layer["arcades"] if x["plot"] in a.PILOTS)
    desks={r["plot"]:frame(r["origin"]) for r in hotels}
    body=WALK.replace("FRAMES",cards+" default: assert(false);")
    body=body.replace("CROWN_DESK",desks[50646]).replace("UPTOWN_DESK",desks[a.HOTEL])
    stages=defaultdict(list)
    for row in native(body).splitlines():
        num,plot,staff,index,*values=row.split()
        act,side,ride,key=values[6:]
        stages[int(num),int(staff)].append(dict(plot=int(plot),point=tuple(map(float,values[:3])),
            aim=tuple(map(float,values[3:6])),index=int(index),op=int(act),side=int(side),ride=bool(int(ride)),key=key))
    return stages


class MarketHall(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory=a.KIT
        cls.layer=json.loads(a.OUT.read_text())
        cls.city,cls.extras=layout.inputs()
        cls.archive=access.City(cls.city,cls.extras,cls.layer,cls.directory)
        cls.by_plot={x["plot"]:x for x in cls.layer["arcades"]}
        cls.walks=itineraries(cls.layer,cls.extras["tern_house"]["hotels"])

    def test_immutable_addresses_and_reproducibility(self):
        self.assertEqual(checkpoints.OUTPUT.read_text(),checkpoints.contents())
        expected=layout.generate(self.city,self.extras,self.directory)
        self.assertEqual(json.loads(json.dumps(expected)),self.layer)
        old=json.loads(a.INTERIORS.read_text())["full_shells"]
        self.assertEqual(hashlib.sha1(a.INTERIORS.read_bytes()).hexdigest(),self.layer["interiors_sha1"])
        self.assertEqual(len(self.by_plot),96)
        self.assertEqual(len({x["host"] for x in self.by_plot.values()}),96)
        self.assertTrue(set(a.PILOTS).issubset(self.by_plot))
        self.assertEqual(len({x["precinct"] for x in self.by_plot.values()}),12)
        self.assertEqual(len({x["design"] for x in self.by_plot.values()}),5)
        self.assertEqual(len({tuple(x["shops"]) for x in self.by_plot.values()}),9)
        sources={v["unit_id"]:v for v in old if v["parent_part_id"]==a.PART}
        self.assertEqual(len(sources),320)
        fixtures=Counter(x for b in self.by_plot.values() for x in b["shops"])
        self.assertEqual(len(fixtures),6)
        self.assertGreater(min(fixtures.values()),12)
        for branch,unit in zip(self.layer["arcades"],self.layer["full_shells"],strict=True):
            old=sources[branch["id"]]
            old_row=self.city["instances"][branch["host"]]
            new_row=self.layer["instances"][branch["entry"]]
            self.assertEqual(self.city["block_part_ids"][old_row[0]],a.PART)
            self.assertEqual(self.layer["block_part_ids"][new_row[0]],"ap01_markethall")
            self.assertEqual(old_row[2:6],new_row[2:6])
            self.assertEqual(unit["unit_id"],old["unit_id"])
            self.assertEqual(old["flush_street_doorway"],unit["flush_street_doorway"])
            self.assertEqual(len(unit["rooms"]),14)
            self.assertEqual(len(unit["props"]),6)
            self.assertEqual([p["part_id"]for p in unit["props"]],[a.CHECKOUT]*2+[a.SEAT]*4)
            for side,shop in zip((-1,1),branch["shops"]):
                self.assertEqual(kit.SIDE[shop],side)
            self.assertGreater(min(math.dist(other["origin"][:3],branch["origin"][:3])
                                   for other in self.by_plot.values() if other!=branch),113.99)
        replaced={v["host"] for v in self.layer["arcades"]}
        for name,entries in (("winter_garden","facades"),("tern_house","hotels")):
            self.assertTrue({v["host"] for v in self.extras[name][entries]}.isdisjoint(replaced))

    def test_import_collision_and_pilot_poses(self):
        parts=importer.validate(self.directory)
        self.assertEqual(len(parts),44)
        self.assertEqual(sum("collision_triangles" in v for v in parts),20)
        self.assertEqual(len(self.layer["required"]),64)
        self.assertEqual(len(set(self.layer["required"])),64)
        self.assertEqual(len(self.layer["npc_spots"]),12)
        self.assertEqual(len(self.layer["fixtures"]),20)
        self.assertEqual(sum("social" in s for s in self.layer["npc_spots"]),6)
        for item in parts:
            contents=(self.directory/(item["id"]+".glb")).read_bytes()
            if "collision_triangles" in item:
                contents+=(self.directory/(item["id"]+"_c.glb")).read_bytes()
            self.assertEqual(hashlib.sha256(contents).hexdigest(),item["signature"])

    def test_every_address_and_entrance(self):
        r=survey.audit(self.archive,self.layer,self.directory)
        self.assertEqual(r["poses"],106)
        self.assertEqual(r["wayposts"],19)
        self.assertEqual(r["readable"],38)
        self.assertGreater(r["indoor_samples"],140000)
        self.assertLess(r["indoor_step_m"],.219)
        self.assertLess(r["outdoor_step_m"],.28)
        gates=survey.gates(self.archive,self.layer,layout.connections())
        self.assertEqual(gates["stairs"],95)
        self.assertLess(gates["gate_step_m"],.29)
        self.assertGreater(gates["gate_samples"],220000)

    def test_ferry_return_express_and_guide(self):
        self.assertEqual(len(self.walks),32)
        stops=self.city["high_line"]
        gates=self.layer["transfers"]+stops["transfers"]+stops["ferry_transfers"]
        self.assertEqual(self.layer["transfers"],[routes.ticket(self.city)])
        for staffed in (0,1):
            for n in (256,257,258):
                self.assertEqual(self.walks[n,staffed][-1]["point"],self.walks[n+1,staffed][0]["point"])
            for n in (257,259,267):
                path=self.walks[n,staffed]
                uses=[i for i,m in enumerate(path) if m["op"]==3]
                self.assertEqual(len(uses),1)
                j=uses[0]
                user,eye,landing=path[j]["point"],path[j]["aim"],path[j+1]["point"]
                ticket=min(gates,key=lambda k:math.dist(eye,k["reader"]))
                self.assertLess(math.dist(user,eye),2.524)
                self.assertLess(math.dist(eye,ticket["reader"]),.005)
                self.assertLess(math.dist(landing,ticket["arrival"]),.02)
            self.assertEqual(self.walks[266,staffed][-1]["point"],self.walks[267,staffed][0]["point"])
            self.assertEqual(self.walks[267,staffed][-1]["point"],self.walks[258,staffed][-1]["point"])
            self.assertEqual(sum(m["key"]=="pickup" for n in range(256,272) for m in self.walks[n,staffed]),6)
            self.assertIn("regulator",[m["key"]for m in self.walks[266,staffed]])
            self.assertIn("desk",[m["key"]for m in self.walks[266,staffed]])

    def test_complete_walk_heights_and_lift_stops(self):
        # The native tour drives the real gameplay capsule, with a separate
        # ride metric while travelling. Test the static surface below every
        # other leg, including the last step aboard and first step out.
        origins={n:tuple(self.by_plot[n]["origin"][:3]) for n in a.PILOTS}
        origins.update({1:(-740.,-106.,12.),2:(153.,206.,6.)})
        groups=defaultdict(dict)
        for (n,staff),path in self.walks.items():
            for start,end in zip(path,path[1:]):
                p,q=start["point"],end["point"]
                if start["ride"]:
                    if start["op"]==2:
                        self.assertAlmostEqual(p[2]-q[2],15.84)
                        self.assertEqual(p[:2],q[:2])
                    continue
                if p==q:
                    continue
                self.assertGreater(math.dist(p[:2],q[:2]),.02)
                key=min(origins,key=lambda k:math.dist(origins[k],p))
                groups[key][p,q]=(n,staff,start["index"])
        checks=0
        for key,legs in groups.items():
            frame=(*origins[key],.0)
            site=self.archive.local(frame,120.)
            if key==1:
                # The cab is a dynamic actor. Use its actual deck at each
                # dock height. The two stops cannot see each other's floor.
                lift=self.extras["capital_quay"]["elevators"][0]
                site["block_part_ids"]=site["block_part_ids"]+["cq01_cab"]
                site["instances"]=list(site["instances"])
                for stop in (lift["stops"][0],lift["stops"][2]):
                    deck=layout.relative(frame,(*lift["cab_pos"][:2],stop["z_m"]))
                    site["instances"].append([len(site["block_part_ids"])-1,0,*deck,lift["cab_yaw_deg"]])
            volume=Volume(self.archive.src,site,(-108.,-108.,-19.),(110.,110.,19.),True)
            for (p,q),identity in legs.items():
                u,v=(np.asarray(layout.relative(frame,t)) for t in (p,q))
                d=v-u
                width=np.array([-d[1],d[0],.0])
                span=np.linalg.norm(width)
                subdivisions=max(2,math.ceil(np.linalg.norm(d)*20.))
                for offset in (-.32,.0,.32):
                    lane=np.linspace(u,v,subdivisions+1)+width*(offset/span)
                    for chunk in range(0,len(lane),48):
                        class Slice:
                            def line(self,shift,pitch):
                                return lane[chunk:chunk+48]+np.array([shift,.0,.0])
                        slab=Profile(volume,site,Slice(),True).sample()
                        if chunk==0:
                            pieces=[]
                        pieces.append(slab)
                    points=np.concatenate(pieces)
                    floors=points[:,3]
                    details=(identity,offset,p,q)
                    self.assertGreater(floors.min(),-999.,details)
                    self.assertGreater((points[:,4]-floors).min(),1.972,details)
                    self.assertLess(np.max(abs(np.diff(floors))),.297,details)
                    # Roll a hemispherical foot over each riser in both directions.
                    radius=.34
                    pitch=span/subdivisions
                    contact=floors.copy()
                    for j in range(1,min(len(floors),math.ceil(radius/pitch))):
                        loss=radius-math.sqrt(max(.0,radius**2-(j*pitch)**2))
                        contact[j:]=np.maximum(contact[j:],floors[:-j]-loss)
                        contact[:-j]=np.maximum(contact[:-j],floors[j:]-loss)
                    self.assertLess(np.max(abs(contact-points[:,2])),.33,details)
                    checks+=len(points)
            del volume
        self.assertGreater(checks,48000)

    def test_sorting_office_control_and_guest_handoff(self):
        clerk=self.layer["npc_spots"][-1]
        self.assertEqual(tuple(clerk["point"]),post.CLERK)
        self.assertEqual(clerk["pose"],"serve_side")
        for index,_,_ in post.FRONTAGE:
            row=self.city["instances"][index]
            self.assertNotIn(index,{r["host"] for r in self.by_plot.values()})
            changed={"instances":list(self.city["instances"]),"block_part_ids":self.city["block_part_ids"]}
            changed["instances"][index]=list(row)
            changed["instances"][index][3]+=.015
            with self.assertRaises(ValueError):
                post.check(changed)
        for staff in (0,1):
            ordered=self.walks[267,staff]
            stops={m["key"]:m for m in ordered}
            self.assertEqual(stops["baggage"]["point"],routes.TERN[-1])
            self.assertEqual(stops["post_office"]["point"],routes.FREIGHT[0])
            self.assertEqual(stops["dispatch"]["point"],routes.FREIGHT[1])
            self.assertEqual(stops["locker"]["point"],routes.FREIGHT[2])
            self.assertLess(math.dist(stops["locker"]["aim"],post.READER),.001)
            self.assertLess(math.dist(stops["dispatch"]["aim"][:2],post.CLERK[:2]),.001)
            indices=[stops[k]["index"] for k in ("dispatch","locker","baggage","clock","pickup")]
            self.assertEqual(indices,sorted(indices))
            seq=[m["point"] for m in ordered[indices[1]+2:indices[2]+1]]
            self.assertEqual(seq,list(routes.TERN[6:]))
            self.assertEqual(stops["dispatch"]["op"]>0,bool(staff))

    def test_six_press_rooms_and_matching_plaques(self):
        header=(a.ROOT/"Source/SpaceGame/Private/SpaceArcadePrints.h").read_text().upper()
        for label in keepsakes.TITLES:
            self.assertIn('"'+label+'"',header)
        for crew in (0,1):
            known=set()
            for n in (263,265,268,269,270,271):
                path=self.walks[n,crew]
                branch=self.by_plot[path[0]["plot"]]
                stamps=[m for m in path if m["key"]in ("keepsake","second_case")]
                self.assertEqual(len(stamps),2 if n in (268,269) else 1)
                for m in stamps:
                    sign=m["side"]
                    local=layout.relative(branch["origin"],m["point"])
                    target=layout.relative(branch["origin"],m["aim"])
                    for point,expected in ((local,keepsakes.EYE),(target,keepsakes.LETTER)):
                        self.assertLess(math.dist(point,(expected[0]*sign,*expected[1:])),.001)
                    key=branch["shops"][int(sign>0)]
                    self.assertIn(key,keepsakes.OBJECTS)
                    known.add(key)
            self.assertEqual(known,set(a.SHOPS))

    def test_runtime_arcs_avoid_display_cabinets_and_contact_clutter(self):
        paths=defaultdict(set)
        for (n,staffed),path in self.walks.items():
            if n<259:
                continue
            plot=path[0]["plot"]
            ref=self.by_plot[plot]["origin"]
            for lhs,rhs in zip(path,path[1:]):
                p=tuple(layout.relative(ref,lhs["point"]))
                q=tuple(layout.relative(ref,rhs["point"]))
                if math.dist(p,q)<.004 or max(abs(t[0])for t in (p,q))>13.9 or max(abs(t[1])for t in (p,q))>9.94:
                    continue
                paths[plot].add((p,q))
        for j,plot in enumerate(a.PILOTS):
            self.assertGreater(len(paths[plot]),7)
            src,site=survey.interior(self.directory,j)
            for solid in (True,False):
                vol=Volume(src,site,(-15.,-11.,-.8),(15.,10.,13.),solid)
                for p,q in paths[plot]:
                    ok,report=access.station(vol,site,(p,q),solid,.067,.356)
                    self.assertTrue(ok,(plot,p,q,solid,report))


if __name__=="__main__":
    unittest.main()
