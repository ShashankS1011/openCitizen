"""The Street Life overlay, player memory and independent physical errands."""
from __future__ import annotations

import json
import re
import unittest

import numpy as np

from .test_arcade_card import native,SOURCE
from ..sites.city_gen_v2.streets import plan as p,layout,clearance,survey,walksheet,curbs
from ..sites.city_gen_v2.streets.__main__ import encode
from ..sites.city_gen_v2.arcades.plan import BASE,OUT
from ..sites.city_gen_v2.arcades import access
from ..sites.city_gen_v2.winter_garden.survey import Volume
from ..world.orbital_decks import clearance as cc
from ..unreal.import_meridian_streets import validate


HARNESS=r"""
#include "SpaceResidentRoster.h"
#include "SpaceStreetBook.h"
#include "SpaceStreetVisit.h"
#include <cassert>
#include <limits>
#include <map>
#include <string>

using Mark=FSpaceStreetBook::EMemory;
using namespace StreetVisit;
struct Json
{
    std::map<std::string,double> Values;
    void RemoveField(const char* Name) { Values.erase(Name); }
    void SetNumberField(const char* Name,double Value) { Values[Name]=Value; }
    bool TryGetNumberField(const char* Name,double& Out) const
    {
        if (!Values.contains(Name)) { return false; }
        Out=Values.at(Name);
        return true;
    }
};

int main()
{
    Json Record;
    const char* Key="meridian_keepsakes_v1";
    Record.SetNumberField("other",163.);
    FSpaceStreetBook Book;
    assert(!Book.Save());
    Book.ReadJson(&Record,Key);
    assert(!Book.Save());
    Book.Remember(Mark::Receipt);
    Book.Remember(Mark::Receipt);
    assert(Book.Save()==4 && Book.Has(Mark::Receipt) && !Book.Has(Mark::Letter));
    for (int N=0;N<16;++N)
    {
        const FSpaceStreetBook Reset;
        assert(Reset.Save()==0);
        Book.Restore(N);
        Book.WriteJson(Record,Key);
        assert(Record.Values.contains(Key)==(N!=0));
        FSpaceStreetBook Reload;
        Reload.ReadJson(&Record,Key);
        assert(Reload.Save()==N && Book.Save()==N);
        Reset.WriteJson(Record,Key);
        Reload.ReadJson(&Record,Key);
        assert(!Reload.Save() && !Record.Values.contains(Key));
        Reload.Remember(Mark::Letter);
        Reload.ReadJson(static_cast<Json*>(nullptr),Key);
        assert(!Reload.Save() && Record.Values.at("other")==163.);
    }
    for (double X : {-1.,.5,15.02,16.,65.,1.e23,std::numeric_limits<double>::infinity(),std::nan("")})
    {
        Record.SetNumberField(Key,X);
        Book.ReadJson(&Record,Key);
        assert(!Book.Save());
    }

    FSession Visit;
    assert(!Visit.Print() && !Visit.Dispatch() && !Visit.Read());
    Visit.Ask(EDesk::Library);
    Visit.Ask(EDesk::Library);
    assert(Visit.Serial==1 && Visit.Page==EIssue::Asked);
    assert(Visit.Pickup() && !Visit.Pickup() && Visit.Print() && !Visit.Print());
    Visit.Tick(.85);
    assert(std::abs(Visit.Depth()-.27)<1.e-7 && Visit.Show==0.);
    Visit.Tick(1.26);
    assert(Visit.Depth()==0. && Visit.Page==EIssue::Bound && Visit.Show>0.);
    assert(Visit.Print() && Visit.Show==0. && Visit.Print() && Visit.Show>0.);
    assert(!Visit.Pickup());
    Book.Remember(Mark::Edition);
    Visit.Ask(EDesk::Tea);
    assert(!Visit.Taste(-1) && !Visit.Taste(3) && !Visit.Present());
    assert(Visit.Taste(0) && !Visit.Present() && Visit.Tasting==ETea::Asked);
    Visit.Tick(1.);
    assert(Visit.Tins[0]==1.);
    assert(Visit.Taste(1));
    Visit.Tick(.512);
    assert(Visit.Tins[0]==0. && Visit.Tins[1]==1.);
    assert(Visit.Present() && !Visit.Present() && Visit.Tasting==ETea::Tasted);
    Book.Remember(Mark::Blend);
    assert(Visit.Taste(2) && Visit.Tasting==ETea::Tasted);
    Visit.Tick(7.01);
    assert(Visit.Held==0. && Visit.Tins[2]==0.);

    Visit.Ask(EDesk::Dispatch);
    assert(!Visit.Launch() && !Visit.Launch() && Visit.Miss==1 && Visit.Letter==ELetter::Cradle);
    assert(Visit.Turn() && !Visit.Turn() && !Visit.Launch());
    Visit.Tick(.52);
    assert(Visit.WheelAngle()==120. && !Visit.Launch() && Visit.Miss==2);
    assert(Visit.Turn());
    Visit.Tick(.52);
    assert(Visit.WheelAngle()==240. && Visit.Launch());
    assert(!Visit.Launch() && !Visit.Read() && !Visit.Dispatch());
    auto Prev=CaseAt(0.);
    double Travel=0.;
    for (int I=0;I<525;++I)
    {
        Visit.Tick(.01);
        const auto Now=CaseAt(Visit.Slide);
        const auto Step=std::hypot(Prev.Y-Now.Y,Prev.Z-Now.Z);
        assert(Now.Tilt>=Prev.Tilt && Now.Tilt-Prev.Tilt<3. && Step<.043);
        assert(Now.Z<=4.107001 && Now.Z>=1.615999);
        assert(!Visit.Turn() && !Visit.Launch());
        if (I<524) { assert(!Visit.Read() && !Visit.Dispatch()); }
        Travel+=Step;
        Prev=Now;
    }
    assert(Travel>13.20 && Travel<13.22 && Prev.Tilt==180.);
    assert(Visit.Read() && !Visit.Read() && Visit.Dispatch() && !Visit.Dispatch());
    Book.Remember(Mark::Receipt);
    Book.Remember(Mark::Letter);
    Book.WriteJson(Record,Key);
    const auto Before=Visit.Serial;
    Visit.Clear();
    assert(Visit.Serial==Before+1 && Visit.Letter==ELetter::Cradle && !Visit.bOrder && !Visit.bSent);
    assert(Visit.Page==EIssue::None && Visit.Tasting==ETea::None && !Visit.Print() && !Visit.Dispatch());
    assert(Book.Save()==15 && Visit.Pickup());
    FSpaceStreetBook Elsewhere;
    Elsewhere.ReadJson(&Record,Key);
    assert(Elsewhere.Save()==Book.Save());

    using SpaceResidentRoster::FIndices;
    for (int Arches:{0,23})
    {
        for (int Shuttle:{0,2})
        {
            const int Old=160+Arches+Shuttle;
            const FIndices A(Old+8,8,123,6,8,9,Shuttle,Arches);
            const FIndices B(Old+8+27,8,123,6,8,9,Shuttle,Arches,27);
            for (int I=0;I<Old+8;++I)
                assert(A.Persistent(I)==B.Persistent(I+(I>=160 ? 27 : 0)));
            for (int I=0;I<27;++I) assert(B.Persistent(160+I)==11000+I);
        }
    }
}
"""


class StreetLife(unittest.TestCase):
    def test_visits_and_reception(self):
        native(HARNESS,paint=True)
        cpp=(SOURCE/"Private/SpaceGuestRoom.cpp").read_text()
        self.assertIn('StreetBook.ReadJson(Root.Get(),TEXT("meridian_keepsakes_v1"))',cpp)
        self.assertIn('StreetBook.WriteJson(*Root,TEXT("meridian_keepsakes_v1"))',cpp)
        self.assertIn('City->StreetLife()->Leave()',cpp)
        svc=(SOURCE/"Private/SpaceServices.cpp").read_text()
        self.assertIn("LoadReception(Root)",svc)
        self.assertGreaterEqual(svc.count("SaveReception(Root)"),2)

    def test_archive_page_is_legible(self):
        from .test_arcade_prints import CANVAS
        # Compile the real press-face artwork against a CPU recording
        # canvas. Measure the article, labels and handwritten inscription.
        drawing=(SOURCE/"Private/SpaceStreetPage.cpp").read_text().split("namespace FolioPage",1)[1]
        drawing="namespace FolioPage"+drawing.split("void FSpaceStreetLife::Draw(",1)[0]
        paint=CANVAS.split('#include "SpaceArcadePrints.cpp"')[0]
        paint=paint.replace('float R,G,B;','float R,G,B,A=1.f;')
        paint=paint.replace('EAlign Align,EStyle Face)', 'EAlign Align=Left,EStyle Face=Regular)')
        paint=paint.replace("struct FSpacePaint {","struct FVector2D { double X,Y; };\nstruct FSpacePaint {")
        paint=paint.replace("    void Rect(", """
    void Line(FVector2D A,FVector2D B,C Ink,float Wt) const {Line(A.X,A.Y,B.X,B.Y,Ink,Wt);}
    void Rect(""")
        paint=paint.replace("X>=11.99f && Y>=17.99f && U<=12.01f+W && V<=18.01f+H",
                            "X>=55.99f && Y>=257.99f && U<=56.01f+W && V<=258.01f+H")
        native(paint+drawing+r"""
int main()
{
    FSpacePaint Canvas{475.f,540.f,0,{}};
    FolioPage::Morning(Canvas);
    assert(Canvas.Marks>300 && Canvas.Marks<420 && Canvas.Words.size()==10);
    // Last title and the three lines of body copy remain clear of the
    // handwritten note even in a wide fallback font.
    for (const auto& B:Canvas.Words)
    {
        assert(B.U<=56+292 || B.Y>=258+366 || B.V<=258+319);
    }
}
""",paint=True)

    def test_dispatches_and_labels(self):
        source=(SOURCE/"Private/SpaceAutoQA.cpp").read_text()
        shots=(SOURCE/"Private/SpaceAvenueTake.cpp").read_text()
        for place in ("Begin","Walk","Finish","Finished"):
            self.assertIn("GAutoQA.Avenue."+place+"(",source)
        for use in ("Neighbours.","FSpaceStreetTake::IsScenario","FSpaceAvenueTake::IsScenario"):
            self.assertIn(use,source)
        self.assertIn("Game.SaveReception(Record)",shots)
        runner=(p.ROOT/"Tools/qa/auto_qa_runner.py").read_text()
        labels=re.findall(r'TEXT\("(\w+)"\)',shots.split("Checks[]={",1)[1].split("};",1)[0])
        self.assertEqual(len(labels),16)
        for i,name in enumerate(labels):
            stage=292+i
            group=("archive_way","reading_room","tea_gate","civic_mail")[i//4]
            self.assertEqual(source.count(f'{{{stage}, TEXT("{group}")'),1)
            self.assertIn(f"case {stage}:",source)
            self.assertIn(f'"sheet_{66+i//4}_{group}.jpg"',runner)
            self.assertIn(f'{stage}: "{name}=1"',runner)
        self.assertEqual(walksheet.OUT.read_text(),walksheet.header())


SUPPORT=r"""
#include "SpaceStairTreads.h"
#include <iostream>
#include <iomanip>
int main()
{
    using namespace SpaceStairTreads;
    std::cout<<std::setprecision(10);
    for (const auto& Flight:{ArcadeLower,ArcadeUpper,Folio})
    {
        for (double T=-.371; T<Flight.Count*Flight.Run+.061; T+=.018)
        {
            std::cout<<T<<" "<<Flight.Support(Flight.FirstEdge+T,.34)<<"\n";
        }
        std::cout<<"---\n";
    }
}
"""


def verify_treads(city,host,solid,columns):
    """Against the GLBs, independently find a 34 cm capsule's lowest clear height."""
    gallery=city.local(host,18.)
    folio=city.local(p.LIBRARY,20.)
    worst=.0
    for section,site,axis,base,run,rise,steps in (
        (0,gallery,1,(1.35,-4.2095,.0),6./22.,.2,22),
        (0,gallery,1,(-1.35,-4.2095,.0),6./22.,.2,22),
        (1,gallery,0,(-3.3795,6.636,4.4),6.74/22.,4.1/22.,22),
        (2,folio,1,(11.2,.1965,1.2005),.29,.2,20)):
        length=steps*run
        x=np.arange(-.55,length+.34,.004)
        line=np.tile(base,(len(x),1))
        line[:,axis]+=x
        line[:,2]+=np.clip(x/length,.0,1.)*rise*steps
        volume=Volume(city.src,site,line.min(0)-1.,line.max(0)+1.,solid)
        height=[]
        for i in range(0,len(line),40):
            class Group:
                def line(self,shift,pitch):
                    return line[i:i+40]
            height.extend(cc.Profile(volume,site,Group(),solid).sample()[:,3])
        feet,expected=columns[section].T
        d=abs(x-feet[:,None])
        actual=np.max(np.where(d<.34,np.asarray(height)-.34+np.sqrt(np.maximum(0.,.34**2-d**2)),-1.e4),axis=1)
        if section==2:actual+=p.LIBRARY[2]
        worst=max(worst,float(np.max(abs(expected-actual))))
    return worst


class StreetSurvey(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.layer=json.loads(p.OUT.read_text())
        cls.city=p.load(layer=cls.layer)
        cls.uptown=next(t for t in json.loads(OUT.read_text())["arcades"]if t["plot"]==6422)["origin"]

    def test_measured_treads(self):
        raw=native(SUPPORT,paint=True)
        columns=[np.array([list(map(float,pair.split()))for pair in flight.strip().splitlines()])
                 for flight in raw.split("---") if flight.strip()]
        for solid in (True,False):
            with self.subTest(solid=solid):
                self.assertLess(verify_treads(self.city,self.uptown,solid,columns),.042)

    def test_other_table_approaches_when_chair_taken(self):
        site=self.city.local(self.uptown,18.)
        for solid in (True,False):
            region=Volume(self.city.src,site,(-17.,1.,3.999),(17.,8.,6.581),solid)
            total=0
            for first in (11.566,9.689,-9.689,-11.566):
                for x in (11.566,9.689,-9.689,-11.566):
                    if first==x: continue
                    path=[(first,6.374,4.4),(first,3.362,4.4),(x,3.362,4.4),(x,6.374,4.4)]
                    ok,stats=access.station(region,site,path,solid,pitch=.049,offset=.371)
                    self.assertTrue(ok,(first,x,stats))
                    total+=stats[0]
            self.assertGreater(total,14400)

    def test_composition(self):
        parts=validate(p.KIT)
        self.assertEqual(len(parts),35)
        layer=layout.generate(json.loads(BASE.read_text()),p.KIT)
        self.assertEqual(encode(layer),p.OUT.read_text())
        for key,expected in dict(required=53,streets=63,npc_spots=27,signals=8,instances=83,
                                 lights=36,walk_paths=89,lanes=7).items():
            self.assertEqual(len(layer[key]),expected,key)
        self.assertEqual(sum(l["vehicles"]for l in layer["lanes"]),38)
        self.assertEqual(len(set(layer["required"])),53)
        self.assertEqual(len(set(s["host"] for s in layer["streets"])),63)
        sites={row["host"]:row for row in layer["streets"] if row["after"]}
        self.assertEqual(set(sites),{35,36,37,38,39,40,41,54,74,468,469})
        self.assertEqual(sites[74]["after"],[344.46,465.93,5.5,360.,0.,0.,.94])
        self.assertEqual(sites[38]["after"][-1],.482)
        for change in sites.values():
            self.assertEqual(change["before"][2:]+[0.,0.],change["after"][2:6])
        header=p.ROOT/"Source/SpaceGame/Private/SpaceStreetFits.h"
        self.assertEqual(header.read_text(),curbs.header())

    def test_stale_landmark(self):
        base=json.loads(BASE.read_text())
        base["instances"][35][3]+=.3
        with self.assertRaisesRegex(ValueError,"landmark 35"):
            curbs.changes(base)

    def test_eyes_and_hands(self):
        self.assertGreaterEqual(survey.clear(self.city,self.layer),390)
        for solid in (True,False):
            with self.subTest(solid=solid):
                self.assertGreaterEqual(survey.seats(self.city,self.layer,solid),17)

    def test_clear_walks(self):
        for solid in (True,False):
            with self.subTest(solid=solid):
                n,worst=survey.circulation(self.city,solid)
                self.assertGreater(n,25500)
                self.assertLess(worst,.3)
                n,visits=survey.residents(self.city,self.layer,solid)
                self.assertGreater(n,16000)
                self.assertGreaterEqual(visits,35)

    def test_all_vehicle_clearances(self):
        routes=self.layer["lanes"]
        clearance.overlaps(routes)
        for solid in (True,False):
            contacts=0
            for lane in routes:
                with self.subTest(solid=solid,lane=lane["id"]):
                    metrics=clearance.probe(self.city,lane,solid)
                    self.assertFalse(metrics["faults"])
                    if solid:
                        self.assertEqual(metrics["contacts"],4*metrics["positions"])
                        self.assertLessEqual(metrics["worst"],.027)
                    contacts+=metrics["contacts"]
            if solid:self.assertGreater(contacts,46000)


if __name__=="__main__":
    unittest.main()
