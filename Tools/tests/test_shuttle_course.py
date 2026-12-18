"""Exercise the same vehicle and two-desk receipt code as the running game."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

PRIVATE=Path(__file__).resolve().parents[2]/"Source/SpaceGame/Private"


class SkylarkCourse(unittest.TestCase):
    def test_native_flight_and_first_cover(self):
        cxx=os.environ.get("CXX") or shutil.which("clang++") or shutil.which("g++")
        if not cxx:
            self.skipTest("No C++ compiler available")
        with tempfile.TemporaryDirectory() as td:
            test=Path(td)/"post.cpp"
            test.write_text(SOURCE)
            exe=Path(td)/"post"
            subprocess.run([cxx,"-std=c++20","-Wall","-Wextra","-Wshadow","-Werror","-O2",
                            "-I",str(PRIVATE),str(test),"-o",str(exe)],check=True)
            subprocess.run([str(exe)],check=True)


SOURCE=r"""
#include "SpaceShuttleChart.h"
#include "SpaceResidentRoster.h"
#include <array>
#include <cassert>
#include <limits>
#include <set>
using namespace Starling;
static constexpr double Radius=640000.;
static constexpr V Q{0.,0.,1.};
static constexpr V East{1.,0.,0.};
static constexpr V North{0.,1.,0.};

static Frame gate(V Up,V Facing,double Height,double Offset)
{
    Up=Up.Unit();
    const auto F=(Facing-Up*Facing.Dot(Up)).Unit();
    return {Up*(Radius+Height)+Up.Cross(F)*Offset,F,Up};
}
static void same(Frame A,Frame B)
{
    assert((A.Origin-B.Origin).Length()<1.e-5);
    assert((A.Ahead-B.Ahead).Length()<1.e-6);
    assert((A.Up-B.Up).Length()<1.e-6);
}
static double angle(V A,V B) { return std::acos(std::clamp(A.Dot(B),-1.,1.)); }
static void fly(Frame Above,Frame Below,bool ToOrbit,double Rate)
{
    const auto From=ToOrbit ? Below : Above;
    const auto To=ToOrbit ? Above : Below;
    const auto Begin=Course(Above,Below,-1.,ToOrbit);
    same(Begin.Cabin,From);
    auto Last=Begin.Cabin;
    double Distance=0.,Peak=0.,Turn=0.;
    const double Dt=1./Rate;
    bool Shield=false,Gear=false;
    for(int i=1;i<=int(Rate*Duration);++i)
    {
        const double T=i*Dt;
        const auto P=Course(Above,Below,T,ToOrbit);
        const auto& Cabin=P.Cabin;
        const auto Z=Cabin.Origin.Length()-Radius;
        assert(Z>16. && Z<300041.);
        assert(std::abs(Cabin.Ahead.Dot(Cabin.Up))<1.e-9);
        assert(std::abs(Cabin.Up.Length()-1.)<1.e-9);
        assert(std::abs(Cabin.Ahead.Length()-1.)<1.e-9);
        assert(P.Shield>=-1.e-13 && P.Shield<=1.+1.e-13 && P.Lift>=-1.e-13 && P.Lift<=1.+1.e-13);
        Shield|=P.Shield>.999;
        Gear|=P.Lift>.999;
        if(T<1.99 || T>Duration-1.99) { assert(P.Lift==0. && P.Shield==0.); }
        const auto Step=(Cabin.Origin-Last.Origin).Length();
        Distance+=Step;
        Peak=std::max(Peak,Step/Dt);
        Turn=std::max({Turn,angle(Last.Ahead,Cabin.Ahead)/Dt,angle(Last.Up,Cabin.Up)/Dt});
        const double Down=ToOrbit ? Duration-T : T;
        if(Down<8. || Down>=59.)
        {
            const auto Anchor=Down<8. ? Above : Below;
            const auto Relative=Cabin.Origin-Anchor.Origin;
            assert(std::abs(Relative.Dot(Anchor.Ahead.Cross(Anchor.Up)))<.00001);
            const double Forward=Relative.Dot(Anchor.Ahead);
            assert(Forward>=-1.e-6 && Forward<350.);
            const double Lift=Relative.Dot(Anchor.Up);
            assert(Down<8. ? Lift<=1.e-6 : Lift>=-1.e-6);
            if(Forward<28.)
            {
                assert(std::abs(Lift)<5.1);
                assert(angle(Cabin.Ahead,Anchor.Ahead)<.012);
            }
        }
        Last=Cabin;
    }
    assert(Shield && Gear);
    same(Last,To);
    same(Course(Above,Below,Duration+.001,ToOrbit).Cabin,To);
    const double Direct=(From.Origin-To.Origin).Length();
    assert(Distance>Direct && Distance<Direct*1.17);
    assert(Peak<16600.);
    assert(Turn<.51);
}
static void roundTrips()
{
    const V Orbital=(Q+East*.20+North*.12).Unit();
    const auto Station=gate(Orbital,East,299991.36,425.);
    // Meridian is 44 km from the start. The flight must work irrespective
    // of the orientation of that coastline or bearing of the launch.
    for(double Bearing : {-2.89,-1.47,-.74,.25,.83,1.71,2.81})
    for(double Dock : {-2.9,-1.7,-.02,.98,1.38,2.39})
    {
        const V City=(Q+North.Turn(Q,Bearing)*.069).Unit();
        const auto Surface=gate(City,North.Turn(Q,Dock),19.032,764.);
        for(bool ToOrbit : {false,true})
        for(double Rate : {12.,20.,30.,60.}) fly(Station,Surface,ToOrbit,Rate);
    }
    // A planet-generation change that puts the docks on the same radial
    // axis must not produce a zero vector or arbitrary last-frame flip.
    const auto EastEnd=gate(Orbital,North,19.032,764.);
    fly(Station,EastEnd,false,20.);
    fly(Station,EastEnd,true,20.);
}
static void depart()
{
    for(int Port : {0,1})
    {
        Service Ride;
        Ride.Rest(Port);
        assert(Ride.Waiting() && !Ride.Locked() && Ride.OpenAt(Port)==1. && Ride.OpenAt(1-Port)==0.);
        assert(!Ride.Enter(1-Port));
        assert(Ride.Enter(Port) && !Ride.Enter(Port));
        assert(!Ride.Locked() && Ride.Seconds()>88.);
        Ride.Advance(.47,true,true);
        Ride.Advance(.09,false,true);
        assert(!Ride.Trips && Ride.Waiting() && Ride.Port==Port);
        Ride.Enter(Port);
        Ride.Advance(1.71,true,false);
        assert(!Ride.Locked() && Ride.OpenAt(Port)==1.);
        Ride.Advance(.034,true,true);
        Ride.Advance(.354,true,true);
        assert(Ride.Locked() && Ride.OpenAt(Port)<1. && Ride.OpenAt(Port)>.5);
        Ride.Advance(.016,true,false);
        const double Interrupted=Ride.Gate;
        assert(Ride.Locked() && Ride.Reopening && Ride.Seconds()>87.);
        Ride.Advance(.165,true,true);
        assert(Ride.Reopening && Ride.Gate>Interrupted);
        Ride.Advance(.2,true,true);
        assert(!Ride.Locked() && !Ride.Reopening && Ride.Gate==1.);
        Ride.Advance(std::numeric_limits<double>::quiet_NaN(),true,true);
        Ride.Advance(.0,true,true);
        assert(!Ride.Locked());
        Ride.Advance(1.,true,true);
        Ride.Advance(1.45,true,true);
        assert(Ride.Travelling() && Ride.Locked());
        Ride.Advance(32.,true,true);
        Ride.Advance(.031,false,true);
        assert(Ride.Waiting() && !Ride.Trips && Ride.Port==Port);
        for(int Trip=1;Trip<=6;++Trip)
        {
            int Steps=0;
            const int End=1-Ride.Port;
            double Seconds=0.;
            assert(Ride.Enter(1-End));
            while(!Ride.Waiting())
            {
                assert(Ride.Destination()==End);
                assert(Ride.Seconds()>=.0);
                assert(Ride.OpenAt(0)*Ride.OpenAt(1)==0.);
                if(Ride.Travelling())
                {
                    assert(Ride.Locked() && !Ride.OpenAt(0) && !Ride.OpenAt(1));
                }
                const double Dt=(++Steps%149==0) ? .101 : .012+(Steps%17)*.001102;
                Ride.Advance(Dt,true,true);
                Seconds+=Dt;
                assert(Steps<7000);
            }
            assert(Ride.Trips==unsigned(Trip) && Ride.Port==End);
            assert(Seconds>88.3 && Seconds<88.76);
            assert(!Ride.Locked() && Ride.Seconds()==0.);
        }
    }
}
static void receipt()
{
    using A=EAction;
    for(int Start : {0,1})
    {
        const int End=1-Start;
        Cover C;
        C.Land(Start);
        assert(!C.Revision && !C.Code());
        assert(!C.Exchange(-1,A::Accept,0) && !C.Exchange(2,A::Accept,0));
        assert(C.Exchange(Start,A::Accept,0));
        assert(!C.Exchange(Start,A::Accept,0));
        assert(C.Pending() && C.Code()==1+Start);
        assert(C.Marked(Start,Start) && !C.Marked(Start,End));
        assert(C.At(End)==A::Carry && !C.Exchange(End,A::Deliver,1));
        C.Land(Start);
        assert(!C.Brought);
        C.Land(End);
        C.Land(End);
        assert(C.Code()==3+Start && C.Revision==2 && C.At(End)==A::Deliver);
        assert(!C.Exchange(End,A::Deliver,1));
        assert(!C.Exchange(Start,A::Deliver,2));
        assert(C.Exchange(End,A::Deliver,2));
        assert(C.Code()==5+Start && C.Marked(End,Start) && C.Marked(End,End));
        assert(!C.Marked(Start,End) && C.At(Start)==A::Reply);
        C.Land(End);
        assert(!C.Exchange(Start,A::Present,3));
        C.Land(Start);
        assert(C.Code()==7+Start);
        assert(C.Exchange(Start,A::Present,4));
        assert(C.Code()==9+Start && C.Done() && !C.Exchange(Start,A::Present,5));
        C.Lost();
        C.Land(End);
        assert(C.Done() && C.Revision==5);
        for(int Desk : {0,1}) for(int Ink : {0,1}) assert(C.Marked(Desk,Ink));
        for(int Code=1;Code<=10;++Code)
        {
            // Load while the feature is disabled, re-save it untouched,
            // then enable it again and check both counters.
            C.Restore(Code);
            Cover Restored;
            Restored.Restore(C.Code());
            assert(Restored.Code()==Code);
            for(int Side : {0,1})
            {
                assert(C.At(Side)==Restored.At(Side));
                assert(Restored.Marked(Side,0)==C.Marked(Side,0));
                assert(Restored.Marked(Side,1)==C.Marked(Side,1));
            }
            Restored.Lost();
            assert(Restored.Code()==(Code>8 ? Code : 0));
        }
        // Missing pre-upgrade field, malformed records, damaged future saves.
        for(double Bad : {.0,-1.,.01,1.49,8.1,11.,1.e12,std::numeric_limits<double>::infinity(),
                           std::numeric_limits<double>::quiet_NaN()})
        {
            C.Restore(Bad);
            assert(!C.Code() && !C.Pending() && !C.Brought && !C.Done() && C.At(Start)==A::Accept);
        }
    }
}
static void identity()
{
    using Roster=SpaceResidentRoster::FIndices;
    for(int Terrace : {0,5,9})
    for(int Market : {0,23})
    for(int Garden : {0,18})
    for(int Hotels : {0,68})
    {
        const int Extra=Market+Garden+Hotels;
        const int Base=149+Extra;
        const Roster Old(Base+Terrace,Terrace,141,Market,Garden,Hotels);
        const Roster New(Base+Terrace+5,Terrace,141,Market,Garden,Hotels,5);
        std::set<int> All;
        for(int I=0;I<Base+Terrace;++I)
        {
            const int Id=New.Persistent(I+(I>=Base?5:0));
            assert(Id==Old.Persistent(I));
            assert(All.insert(Id).second);
        }
        for(int I=0;I<5;++I)
        {
            assert(New.Persistent(Base+I)==9000+I && All.insert(9000+I).second);
            assert(Roster(44,0,32,0,0,0,5).Persistent(39+I)==9000+I);
        }
    }
}
static void dial()
{
    Service Run;
    assert(Stick(.16)==0. && Stick(-.11)==0. && Stick(.333)>0. && Stick(-.63)<0.);
    assert(Stick(1.)==1. && Stick(-1.4)==-1.);
    assert(Stick(std::numeric_limits<double>::quiet_NaN())==0.);
    assert(ArrivalMinutes(Run,0.,1200.)==8*60);
    assert(ArrivalMinutes(Run,1200.,1200.)==8*60);
    assert(ArrivalMinutes(Run,800.,1200.)==0);
    for(int Side:{1,-1})
    for(double Height:{1.152,1.204,1.298,1.362,1.481})
    for(double EyeOffset:{.114,.145,.196})
    {
        const V Eye{0.,9.321+EyeOffset,Height};
        const V Target=(Dial(Side)-Eye).Unit();
        for(auto Stage:{ERun::Berth,ERun::Seating,ERun::Seal,ERun::Crossing,ERun::Open})
        {
            Run.Stage=Stage;
            const bool InFlight=Stage==ERun::Crossing;
            assert(Reading(Run,Eye,Target)==InFlight);
            assert(Reading(Run,Eye,Target.Turn(Q,.22))==InFlight);
            assert(!Reading(Run,Eye,North));
            assert(!Reading(Run,Eye,East));
            assert(!Reading(Run,Eye+North*3.,Target));
            assert(!Reading(Run,Eye,Q));
        }
    }
    for(int Start:{0,1})
    for(int Rate:{18,24,30,60})
    {
        double Seconds=778.;
        Run.Rest(Start);
        assert(Run.RecoveryGate(true,true)==Start);
        assert(Run.RecoveryGate(true,false)==0);
        assert(Run.RecoveryGate(false,true)==1);
        assert(Run.RecoveryGate(false,false)==-1);
        Run.Enter(Start);
        const int Aim=ArrivalMinutes(Run,Seconds,1200.);
        assert(Aim>0 && Aim<85);
        while(!Run.Waiting())
        {
            Seconds+=1./Rate;
            Run.Advance(1./Rate,true,true);
            assert(std::abs(ArrivalMinutes(Run,Seconds,1200.)-Aim)<=1);
        }
        assert(Run.Port!=Start && !Run.Locked());
    }
}
int main()
{
    dial();
    roundTrips();
    depart();
    receipt();
    identity();
}
"""

