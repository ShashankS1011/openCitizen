"""Run the actual gameplay state in isolation from rendering and UE reflection."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SOURCE=Path(__file__).resolve().parents[2]/"Source/SpaceGame"


def native(body,*,paint=False):
    cxx=os.environ.get("CXX") or shutil.which("clang++") or shutil.which("g++")
    if not cxx:
        raise unittest.SkipTest("Needs a C++20 compiler")
    with tempfile.TemporaryDirectory() as tmp:
        test=Path(tmp)/"order.cpp"
        if paint:
            for header in ("CoreMinimal.h","SpacePaint.h"):
                (Path(tmp)/header).write_text("#pragma once\n")
        test.write_text(body if paint else IMPORTS+body)
        path=Path(tmp)/"order"
        subprocess.run([cxx,"-std=c++20","-Wall","-Wextra","-Werror","-Wshadow","-O2",
                        "-I",tmp,"-I",str(SOURCE/"Public"),"-I",str(SOURCE/"Private"),str(test),"-o",str(path)],check=True)
        return subprocess.check_output([str(path)],text=True)


IMPORTS=r"""
#include "SpaceArcadeOrder.h"
#include "SpaceResidentRoster.h"
#include <cassert>
#include <map>
#include <string>

using Card=FSpaceArcadeCard;
using Step=Card::EStep;
using namespace Arcade;
using enum Arcade::EResult;
struct Bag
{
    int Used=0;
    bool Blocked=false,Unexpected=false;
    int Fits(int) const { return Blocked ? 0 : 1; }
    int Add(int)
    {
        if (Unexpected || Blocked) { return 0; }
        ++Used;
        return 1;
    }
};
struct Wallet
{
    int Balance=0;
    int Credits() const { return Balance; }
    bool Spend(int Price)
    {
        if (Balance<Price) { return false; }
        Balance-=Price;
        return true;
    }
    void Pay(int Income) { Balance+=Income; }
};
using Save=std::map<std::string,int>;
Save Write(const Card& Visitor)
{
    Save Fields;
    Visitor.Save([&](const char* K,int V){Fields[K]=V;});
    return Fields;
}
void Read(Card& Visitor,const Save& Fields)
{
    Visitor.Restore([&](const char* K,int& V)
    {
        auto It=Fields.find(K);
        if (It==Fields.end()) { return false; }
        V=It->second;
        return true;
    });
}
inline constexpr int U=Card::Uptown,H=Card::Hotel;
inline constexpr FOffer Item{U,-1,0,43,880};
"""

SALE=r"""
int main()
{
    Card C;
    Wallet Money{3000};
    Bag B;
    FOrder Desk;
    FOffer Broken=Item;
    Broken.Price=-1;
    assert(Desk.Reserve(0,Broken,C,Money,B)==Stale && !Desk.Pending());
    B.Blocked=true;
    assert(Desk.Reserve(0,Item,C,Money,B)==Full && !Desk.Pending());
    B.Blocked=false;
    Money.Balance=Item.Price-1;
    assert(Desk.Reserve(0,Item,C,Money,B)==Short && !Desk.Pending());
    Money.Balance=3000;
    assert(Desk.Reserve(0,Item,C,Money,B)==Ok && Desk.Current(C));
    assert(Desk.Reserve(0,Item,C,Money,B)==Stale);
    assert(Desk.Reserve(1,Item,C,Money,B)==Busy);
    assert(B.Used==0 && Money.Balance==3000 && !C.Bought(0));
    assert(Desk.Take(1,U,1,C,Money,B)==Stale && Desk.Pending());
    assert(Desk.Take(1,U+1,-1,C,Money,B)==Stale && Desk.Pending());
    auto Version=Desk.Revision();
    B.Blocked=true;
    assert(Desk.Take(Version,U,-1,C,Money,B)==Full && Desk.Pending());
    B.Blocked=false;
    Money.Balance=1;
    assert(Desk.Take(Version,U,-1,C,Money,B)==Short && Desk.Pending());
    Money.Balance=3000;
    B.Unexpected=true;
    assert(Desk.Take(Version,U,-1,C,Money,B)==Full && Desk.Pending());
    assert(B.Used==0 && Money.Balance==3000 && !C.Bought(0));
    B.Unexpected=false;
    assert(Desk.Take(Version,U,-1,C,Money,B)==Ok && !Desk.Pending());
    assert(B.Used==1 && Money.Balance==2120 && C.Bought(0));
    assert(Desk.Take(Version,U,-1,C,Money,B)==Stale);
    assert(B.Used==1 && Money.Balance==2120 && C.Bought(0));
    assert(Desk.Reserve(Desk.Revision(),Item,C,Money,B)==Ok);
    Desk.Cancel();
    Desk.Cancel();
    assert(!Desk.Pending());
    assert(Desk.Reserve(Desk.Revision(),Item,C,Money,B)==Ok);
    Desk.Validate(C,true,12.99);
    assert(Desk.Pending());
    Desk.Validate(C,true,13.01);
    assert(!Desk.Pending());
    assert(Desk.Reserve(Desk.Revision(),Item,C,Money,B)==Ok);
    Desk.Validate(C,false,1.);
    assert(!Desk.Pending());
    assert(Desk.Reserve(Desk.Revision(),Item,C,Money,B)==Ok);
    Read(C,Write(C));
    assert(!Desk.Current(C));
    assert(Desk.Take(Desk.Revision(),U,-1,C,Money,B)==Stale);
    Desk.Validate(C,true,.15);
    assert(!Desk.Pending() && B.Used==1 && Money.Balance==2120 && C.Bought(0));
}
"""

CLOCK=r"""
int main()
{
    for (int Hz:{15,24,30,48,60,75,90,144})
    {
        Card C;
        FMechanism M;
        assert(!C.Accept(467,C.Revision()));
        assert(C.Accept(U,C.Revision()));
        const unsigned First=C.Revision();
        assert(!C.Deliver(H,First));
        assert(!C.Collect(U,First));
        M.Start(467,C,10.);
        assert(M.Stop(U,C,11.8)==Stale);
        assert(M.Stop(467,C,11.8)==Ok && C.Step()==Step::Issued);
        M.Start(U,C,100.);
        assert(!M.InBand(100.) && !M.InBand(100.57));
        assert(M.Stop(U,C,100.57)==Miss && M.Running());
        int Frames=0;
        for (int I=1;I<Hz*4;++I)
        {
            const double Time=100.+double(I)/Hz;
            if (M.InBand(Time)) { ++Frames; }
        }
        assert(Frames>=Hz*.4);
        assert(M.InBand(101.8) && M.Stop(U,C,101.8)==Ok && !M.Running());
        assert(C.Step()==Step::Calibrated);
        assert(!C.Cancel(U,First));
        assert(M.Stop(U,C,101.8)==Stale);
        M.Dispatch(U,C,300.);
        assert(M.Retrieve(U,C,305.62)==Wait && !M.Returning);
        double X=1.e10;
        for (int I=0;I<=Hz*6;++I)
        {
            const double At=300.+double(I)/Hz;
            assert(M.Car(At)<=X && std::abs(M.Car(At))<=M.Span);
            X=M.Car(At);
        }
        assert(X==-M.Span && M.Arrived(306.));
        assert(M.Retrieve(467,C,306.)==Stale);
        assert(M.Retrieve(U,C,306.)==Ok && M.Returning && C.Step()==Step::Signed);
        assert(M.Retrieve(U,C,306.)==Stale);
        for (int I=0;I<=Hz*6;++I)
        {
            const double At=306.+double(I)/Hz;
            assert(M.Car(At)>=X);
            X=M.Car(At);
        }
        assert(X==M.Span && M.Arrived(312.));
        M.Reset();
        assert(!M.Active() && !M.At(C,U));
        assert(!C.Deliver(50646,C.Revision()) && C.Active());
        assert(C.Deliver(H,C.Revision()) && C.IsMember());
        assert(!C.Deliver(H,C.Revision()));
        assert(!C.Accept(U,C.Revision()));
        assert(!C.Cancel(U,C.Revision()));
        assert(C.Discount(false)==15 && C.Discount(true)==15);
        assert(C.Price(880,true)==748 && C.Price(880,false)==748);
        assert(C.Price(0,false)==0 && C.Price(100001,true)==0);
    }
}
"""

SAVES=r"""
int main()
{
    Card C;
    assert(C.Discount(true)==10 && C.Price(141,true)==127 && C.Price(141,false)==141);
    assert(Write(C).empty());
    const auto Empty=C.Revision();
    Read(C,{});
    assert(!C.Any() && !C.Accept(U,Empty));
    C.Record(-1); C.Record(6); assert(!C.Any());
    for (int I=0;I<6;++I)
    {
        assert(!C.Bought(I));
        C.Record(I);
        C.Record(I);
        assert(C.Bought(I));
    }
    assert(C.Purchases()==63);
    assert(C.Accept(U,C.Revision()));
    assert(C.Cancel(U,C.Revision()));
    assert(C.Accept(U,C.Revision()));
    FMechanism M;
    M.Start(U,C,.0);
    Read(C,Write(C));
    assert(M.Stop(U,C,1.8)==Stale && C.Step()==Step::Issued);
    assert(C.Set(U,C.Revision()));
    Read(C,Write(C));
    assert(C.Step()==Step::Calibrated && C.Collect(U,C.Revision()));
    Read(C,Write(C));
    assert(C.Step()==Step::Signed && C.Deliver(H,C.Revision()));
    const auto Saved=Write(C);
    assert(Saved.size()==3 && Saved.at("house_time")==4);
    Card Fresh;
    Read(Fresh,Saved);
    assert(Fresh.IsMember() && Fresh.Purchases()==C.Purchases());
    for (const auto* K:{"schema","house_time","shops"})
    {
        Save Broken=Saved;
        Broken.erase(K);
        Read(Fresh,Broken);
        assert(!Fresh.Any());
        for (int V:{-1,126})
        {
            Broken[K]=V;
            Read(Fresh,Broken);
            assert(!Fresh.Any());
        }
    }
    Read(C,{});
    assert(!C.Any() && !C.IsMember() && !C.Bought(0));
    // New foreground actors never reseed an existing staff member.
    using SpaceResidentRoster::FIndices;
    constexpr FIndices Original(233,12,149,8,16,24,10);
    constexpr FIndices Full(245,12,149,8,16,24,10,12);
    for (int I=0;I<233;++I)
    {
        int After=I<Original.ShuttleStart ? I : I+12;
        assert(Original.Persistent(I)==Full.Persistent(After));
    }
    for (int I=0;I<12;++I) { assert(Full.Persistent(Full.ArcadeStart+I)==10000+I); }
}
"""


FREIGHT=r"""
int main()
{
    using enum Card::EBag;
    Card C;
    assert(C.Luggage(H,0,false)==Locked);
    assert(C.Luggage(H,0,true)==Collect);
    for (int K: {H-1,H+1,0,50646,U}) { assert(C.Luggage(K,0,true)==Locked); }
    assert(C.Accept(U,C.Revision()) && C.Set(U,C.Revision()) && C.Collect(U,C.Revision()));
    const auto Before=C.Revision();
    assert(C.Luggage(H,Before,false)==Locked && C.Luggage(H,Before,true)==Collect);
    assert(C.Deliver(H,Before));
    assert(C.Luggage(H,Before,true)==Locked);
    assert(C.Luggage(H,C.Revision(),false)==Exchange);
    assert(C.Luggage(H,C.Revision(),true)==Exchange);
    assert(C.Luggage(50646,C.Revision(),true)==Locked);
    const auto Offer=C.Revision();
    const auto Data=Write(C);
    Read(C,Data);
    assert(C.Luggage(H,Offer,true)==Locked);
    assert(C.Luggage(H,C.Revision(),false)==Exchange);
    Read(C,{});
    assert(C.Luggage(H,C.Revision(),true)==Collect);
    assert(C.Luggage(H,C.Revision(),false)==Locked);
}
"""


ALBUM=r"""
int main()
{
    using enum Card::EProof;
    Card C;
    const int Die[]={1,2,0,2,0,1};
    assert(C.Print(-1,0,C.Revision())==Stale && C.Print(6,1,C.Revision())==Stale);
    assert(C.Print(0,-1,C.Revision())==Stale && C.Print(1,3,C.Revision())==Stale);
    for (int I=0;I<6;++I)
    {
        const auto Serial=C.Revision();
        const int Start=C.Album();
        assert(!C.Printed(I));
        for (int J=1;J<3;++J)
        {
            assert(C.Print(I,(Die[I]+J)%3,Serial)==Wrong);
            assert(C.Album()==Start && !C.Printed(I) && C.Plates()==I);
        }
        assert(C.Print(I,Die[I],Serial)==Fresh);
        assert(C.Print(I,Die[I],Serial)==Stale);
        assert(C.Print(I,Die[I],C.Revision())==Filed);
        assert(C.Printed(I) && C.Plates()==I+1 && C.Any());
        assert(!C.Bought(I) && !C.Active() && !C.IsMember() && C.Discount(false)==0);
        auto Open=C.Revision();
        auto Data=Write(C);
        Read(C,Data);
        assert(C.Plates()==I+1 && C.Printed(I) && C.Print(I,Die[I],Open)==Stale);
    }
    assert(C.Album()==63 && C.Plates()==6);
    C.Record(3);
    assert(C.Accept(U,C.Revision()));
    auto Data=Write(C);
    assert(Data.at("makers_book")==63);
    for (int Broken : {-99,64,76})
    {
        Data["makers_book"]=Broken;
        Read(C,Data);
        assert(!C.Printed(1) && C.Album()==0 && C.Active() && C.Bought(3));
    }
    Data.erase("makers_book");
    Read(C,Data);
    assert(C.Album()==0 && C.Active() && C.Bought(3));
    Read(C,{});
    assert(!C.Any() && C.Album()==0 && C.Plates()==0);
}
"""


class ArcadeSales(unittest.TestCase):
    def test_artists_prints_retries_and_save_migration(self):
        native(ALBUM)

    def test_guest_locker_saves_and_authority(self):
        native(FREIGHT)

    def test_reserve_collect_stale_and_unexpected_full(self):
        native(SALE)

    def test_regulator_two_stations_wrong_shop_and_receipt(self):
        native(CLOCK)

    def test_guest_rates_save_legacy_save_and_staff(self):
        native(SAVES)


if __name__=="__main__":
    unittest.main()
