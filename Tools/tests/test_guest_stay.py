"""Native guest receipt checks against the real save and transaction code."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

PRIVATE=Path(__file__).resolve().parents[2]/"Source/SpaceGame/Private"


class HotelTests(unittest.TestCase):
    def test_native_guest_stay(self):
        cxx=os.environ.get("CXX") or shutil.which("clang++") or shutil.which("g++")
        if not cxx:
            self.skipTest("No C++ compiler available")
        with tempfile.TemporaryDirectory() as td:
            test=Path(td)/"key.cpp"
            test.write_text(SOURCE)
            exe=Path(td)/"key"
            subprocess.run([cxx,"-std=c++20","-Wall","-Wextra","-Wshadow","-Werror",
                            "-I",str(PRIVATE),"-I",str(PRIVATE.parent/"Public"),str(test),"-o",str(exe)],check=True)
            subprocess.run([str(exe)],check=True)


SOURCE=r"""
#include "SpaceGuestStay.h"
#include "SpaceGuestPause.h"
#include "SpaceGuestRoute.h"
#include "SpaceResidentRoster.h"
#include <array>
#include <cassert>
#include <limits>
#include <map>
#include <set>
#include <string>

using Stay = FSpaceGuestStay;
using Booking = Stay::EBooking;
using Plate = Stay::EPlate;
using Json = std::map<std::string,int>;

struct TestBooks
{
    int Cash=0;
    int Charges=0;
    int Credits() const { return Cash; }
    bool Spend(int Cost) { if(Cash<Cost) return false; Cash-=Cost; ++Charges; return true; }
    void Pay(int Value) { Cash+=Value; }
};

static Json save(const Stay& S)
{
    Json Object;
    S.Save([&](const char* Key, int Value){ Object.emplace(Key, Value); });
    return Object;
}
static bool restore(Stay& S,const Json& Object)
{
    return S.Restore([&](const char* Key, int& Out)
    {
        const auto It=Object.find(Key);
        if(It==Object.end()) return false;
        Out=It->second;
        return true;
    });
}
static void persistent()
{
    constexpr int Hotel=50646,Other=9840;
    TestBooks Books{119};
    Stay S;
    assert(!restore(S,{})); // pre-upgrade save with no optional guest entry
    assert(!S.Host() && !S.Held() && !S.Owns(0,0));
    auto rev=S.Revision();
    assert(S.Book(Books,rev,Hotel,201)==Booking::Insufficient);
    Books.Cash=1000;
    for(int Suite:{101,202,203,301,303,-1})
        assert(S.Book(Books,rev,Hotel,Suite)==Booking::Unavailable);
    assert(S.Book(Books,rev,Hotel+1,201)==Booking::Unavailable);
    assert(Books.Charges==0 && S.Revision()==rev && Books.Cash==1000);
    assert(S.Book(Books,rev,Hotel,201)==Booking::Accepted);
    assert(S.Book(Books,rev,Hotel,201)==Booking::Expired);
    assert(S.Book(Books,S.Revision(),Other,302)==Booking::Busy);
    assert(S.Owns(Hotel,201) && !S.Owns(Other,201) && !S.Owns(Hotel,302));
    assert(Books.Cash==880 && S.Held()==120 && Books.Charges==1);
    const Json Booked=save(S);
    assert(restore(S,Booked));
    assert(Books.Cash==880 && S.Held()==120 && Books.Charges==1);
    assert(!S.ReturnPrint(S.Revision(),Hotel));
    assert(!S.Collect(S.Revision(),Hotel,201));
    assert(!S.Develop(S.Revision(),Hotel));
    assert(!S.Ask(rev,Hotel));
    assert(S.Ask(S.Revision(),Hotel));
    assert(!S.Ask(S.Revision(),Hotel));
    assert(!S.Collect(S.Revision(),Other,201));
    assert(!S.Collect(S.Revision(),Hotel,302));
    assert(restore(S,save(S)) && S.Plate()==Plate::Looking);
    assert(S.Collect(S.Revision(),Hotel,201));
    assert(restore(S,save(S)) && S.Plate()==Plate::Found);
    assert(!S.Collect(S.Revision(),Hotel,201));
    assert(!S.Develop(S.Revision(),Other));
    assert(!S.ReturnPrint(S.Revision(),Hotel));
    assert(S.Develop(S.Revision(),Hotel));
    assert(restore(S,save(S)) && S.Plate()==Plate::Developed);
    assert(!S.Develop(S.Revision(),Hotel));
    assert(S.ReturnPrint(S.Revision(),Hotel));
    assert(!S.ReturnPrint(S.Revision(),Hotel));
    assert(!S.Ask(S.Revision(),Hotel));
    assert(restore(S,save(S)) && S.Returned());
    rev=S.Revision();
    assert(!S.CheckOut(Books,rev,-7));
    assert(S.CheckOut(Books,rev,Other));
    assert(!S.CheckOut(Books,rev,Other));
    assert(!S.CheckOut(Books,S.Revision(),Hotel));
    assert(Books.Cash==1000 && S.Held()==0 && Books.Charges==1);
    assert(restore(S,save(S)) && S.Returned() && !S.Host());
    assert(S.Book(Books,S.Revision(),Other,302)==Booking::Accepted);
    assert(!S.CheckOut(Books,rev,Hotel)); // stale menu cannot release a new key
    assert(S.CheckOut(Books,S.Revision(),Other));
    for(const auto& [key,value] : Booked)
    {
        Json Bad=Booked; Bad[key]=value+100;
        assert(!restore(S,Bad) && !S.Held() && !S.Host());
        Bad.erase(key);
        assert(!restore(S,Bad) && !S.CheckOut(Books,S.Revision(),Other));
    }
    assert(Books.Cash==1000);
    assert(restore(S,Booked));
    assert(!restore(S,{}));
    assert(!S.Owns(Hotel,201) && !S.Held()); // pre-stay save loaded after a guest
}
static void access()
{
    // Both booked and occupied suites have free egress from inside. The
    // corridor, neighbouring room and vertically stacked room do not.
    for(int n:{201,202,301,302})
    {
        const double x=(n%2!=0 ? -4.479 : 4.479),z=(n/100-1)*4.08;
        assert(Stay::InsideSuite(n,x,1.01,z));
        assert(!Stay::InsideSuite(n,-x,1.01,z));
        assert(!Stay::InsideSuite(n,x,1.371,z));
        assert(!Stay::InsideSuite(n,x,2.482,z));
        assert(!Stay::InsideSuite(n,x,1.01,z+4.08));
        assert(!Stay::InsideSuite(n,x,1.01,z-4.08));
    }
    int buildings=0;
    for(int addr=0;addr<51000;++addr)
    {
        if(!Stay::ValidHost(addr)) continue;
        ++buildings;
        for(int step=0;step<4;++step)
        {
            TestBooks money{120};
            Stay s;
            assert(s.Book(money,s.Revision(),addr,302)==Booking::Accepted);
            if(step>=1) assert(s.Ask(s.Revision(),addr));
            if(step>=2) assert(s.Collect(s.Revision(),addr,302));
            if(step>=3) assert(s.Develop(s.Revision(),addr));
            assert(restore(s,save(s)));
            assert(s.CheckOut(money,s.Revision(),50646));
            assert(money.Cash==120 && !s.Host() && s.Plate()==Plate::None && !s.Returned());
        }
    }
    assert(buildings==17);
}
static void roster()
{
    constexpr int Base=134,Staff=100,Market=13,Garden=17,Guests=78,Concord=7;
    const SpaceResidentRoster::FIndices old(Base+Market+Garden+Concord,Concord,Staff,Market,Garden);
    const SpaceResidentRoster::FIndices now(Base+Market+Garden+Concord+Guests,Concord,Staff,Market,Garden,Guests);
    std::set<int> used;
    for(int i=0;i<Base+Market+Garden+Concord;++i)
    {
        auto p=old.Persistent(i);
        assert(now.Persistent(i<old.Base?i:i+Guests)==p);
        assert(used.insert(p).second);
    }
    for(int i=0;i<Guests;++i)
    {
        assert(used.insert(now.Persistent(old.Base+i)).second);
        assert(now.Persistent(old.Base+i)==8000+i);
    }
}
static void amenities()
{
    using Use=FSpaceGuestPause;
    using Result=Use::EResult;
    using Task=Use::EAction;
    constexpr int desk=50646;
    Stay s;
    Use a;
    TestBooks money{300};
    assert(!a.Begin(Task::Rest,s,desk,1200.,true));
    assert(s.Book(money,s.Revision(),desk,302)==Booking::Accepted);
    assert(!a.Begin(Task::Rest,s,9840,1200.,true)); // other branch
    assert(!a.Begin(Task::Rest,s,desk,1200.,false)); // damage or conversation
    assert(a.Begin(Task::Rest,s,desk,1200.,true));
    assert(a.Remaining()==12.5);
    assert(a.Advance(.0,s,true,true)==Result::None);
    assert(a.Remaining()==12.5);
    assert(a.Advance(1.,s,true,false)==Result::Cancelled); // moved
    assert(!a.Rested() && !a.Active());
    assert(a.Begin(Task::Rest,s,desk,1200.,true));
    assert(a.Advance(12.49,s,true,true)==Result::None);
    assert(a.Advance(1.,s,false,true)==Result::Cancelled); // incoming call
    assert(!a.Rested() && !a.Active());
    assert(a.Begin(Task::Rest,s,desk,1200.,true));
    assert(!a.Begin(Task::Wash,s,desk,1200.,true));
    for(int i=0;i<749;++i) assert(a.Advance(1./60.,s,true,true)==Result::None);
    assert(a.Advance(1./60.,s,true,true)==Result::Rested);
    assert(a.Advance(1.,s,true,true)==Result::None && a.Rested()==1);
    assert(a.Begin(Task::Wash,s,desk,1200.,true));
    assert(a.TapAt(desk,302) && !a.TapAt(9840,302) && !a.TapAt(desk,201));
    assert(a.Advance(4.19,s,true,true)==Result::None);
    assert(a.Advance(.016,s,true,true)==Result::Washed);
    assert(a.Washed()==1 && !a.TapAt(desk,302));
    assert(a.Begin(Task::Rest,s,desk,1200.,true));
    assert(s.CheckOut(money,s.Revision(),desk));
    assert(s.Book(money,s.Revision(),desk,302)==Booking::Accepted);
    assert(a.Advance(14.,s,true,true)==Result::Cancelled); // same room, different key
    assert(a.Rested()==1 && !a.Active());
}
static void album()
{
    using Study=Stay::EStudy;
    using Result=Stay::EGuess;
    constexpr int Home=50646, First=9840, Second=10628;
    constexpr int host[]={Home,Second,First,Home};
    constexpr int suite[]={201,302,302,302};
    constexpr int right[]={1,2,0,2};
    static_assert(Stay::Salon(Home,201)==Study::Book);
    static_assert(Stay::Salon(Home,302)==Study::Harbour);
    static_assert(Stay::Salon(Home,202)==Study::Missing);
    static_assert(Stay::Salon(77,201)==Study::Missing);
    Stay S;
    TestBooks B{170};
    for (int i=0; i<4; ++i)
    {
        const Study Page=static_cast<Study>(i);
        const int hotel=host[i],number=suite[i];
        assert(!S.Stamped(Page));
        assert(S.Identify(S.Revision(),hotel,Page,right[i])==Result::Expired);
        assert(S.Book(B,S.Revision(),hotel,number)==Booking::Accepted);
        assert(S.CurrentStudy()==Page);
        const auto Key=S.Revision();
        assert(S.Identify(Key,hotel+1,Page,right[i])==Result::Expired);
        assert(S.Identify(Key,hotel,Study::Missing,right[i])==Result::Expired);
        assert(S.Identify(Key,hotel,static_cast<Study>((i+1)%4),right[i])==Result::Expired);
        for(int j=-1;j<=3;++j) if (j!=right[i])
        {
            assert(S.Identify(Key,hotel,Page,j)==Result::TryAgain);
            assert(S.StampCount()==i && Key==S.Revision());
        }
        assert(S.Identify(Key,hotel,Page,right[i])==Result::Earned);
        assert(S.Stamped(Page) && S.StampCount()==i+1 && B.Cash==50);
        assert(S.Identify(Key,hotel,Page,right[i])==Result::Expired);
        assert(S.Identify(S.Revision(),hotel,Page,right[i])==Result::Already);
        assert(S.StampCount()==i+1 && S.Owns(hotel,number) && !S.Returned());
        assert(restore(S,save(S)) && S.Stamped(Page) && S.Owns(hotel,number));
        assert(S.CheckOut(B,S.Revision(),hotel) && B.Cash==170);
        assert(restore(S,save(S)) && S.Stamped(Page) && S.StampCount()==i+1 && !S.Host());
    }
    assert(S.Book(B,S.Revision(),Home,201)==Booking::Accepted && S.StampCount()==4);
    assert(S.Ask(S.Revision(),Home) && S.Plate()==Plate::Looking);
    auto Modern=save(S);
    assert(Modern["stamps"]==15);
    for(int Bad:{-1,16,10007})
    {
        auto Broken=Modern; Broken["stamps"]=Bad;
        assert(restore(S,Broken) && S.Owns(Home,201) && S.Plate()==Plate::Looking && S.StampCount()==0);
    }
    assert(restore(S,Modern) && S.StampCount()==4);
    Modern.erase("stamps");
    assert(restore(S,Modern) && S.StampCount()==0 && S.Held()==120);
    assert(S.CheckOut(B,S.Revision(),Home) && B.Cash==170 && B.Charges==5);
}

static void route()
{
    using Route=FSpaceGuestRoute;
    for(unsigned Pending=0;Pending<32;++Pending)
    {
        assert(Route::Offered(Pending&1,Pending&2,Pending&4,Pending&8,Pending&16)==!Pending);
    }
    Route Pin;
    assert(!Pin.Active() && !Pin.Owns(true,0.));
    assert(!Pin.Begin(301,1559.) && !Pin.Begin(201,0.) && !Pin.Begin(302,2550.));
    assert(Pin.Begin(201,1559.));
    double Clock=1739.;
    for(int I=0;I<20000;++I)
    {
        assert(Pin.Owns(true,Clock));
        assert(!Pin.Owns(false,Clock) && !Pin.Owns(true,130.) && !Pin.Owns(true,180.));
        const float Delta=1.f/static_cast<float>(I%50+30);
        Pin.Tick(Delta);
        Clock-=Delta;
    }
    assert(Pin.Begin(302,147.251));
    assert(Pin.Owns(true,147.251+180.) && !Pin.Owns(true,Clock));
    Pin.Tick(1000.f);
    assert(Pin.Seconds==0.);
}

int main()
{
    route();
    amenities();
    persistent();
    album();
    access();
    roster();
}
"""

