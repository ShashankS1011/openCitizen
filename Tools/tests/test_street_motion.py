"""Compile and drive the actual Q1 motion controller on the published lane."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
REPORT=ROOT/"Content/Places/meridian_next_winter_garden_v1.json"


class StreetMotion(unittest.TestCase):
    def test_native_timetable(self):
        compiler=os.environ.get("CXX") or shutil.which("clang++") or shutil.which("g++")
        if not compiler:
            self.skipTest("No C++ compiler available")
        route=json.loads(REPORT.read_text())["street"]["service"]
        track="\n".join(" ".join(map(str,p)) for p in route["track"])
        stations=" ".join(str(s["index"]) for s in route["stops"])
        starts=" ".join(map(str,route["starts"]))
        with tempfile.TemporaryDirectory() as td:
            source=Path(td)/"coach.cpp"
            source.write_text(SOURCE)
            exe=Path(td)/"coach"
            subprocess.run([compiler,"-std=c++17","-O2","-Wall","-Wextra","-Werror","-Wshadow",
                            "-I",str(ROOT/"Source/SpaceGame/Private"),str(source),"-o",str(exe)],check=True)
            subprocess.run([str(exe)],text=True,input=track+"\n"+stations+"\n"+starts+"\n",check=True)


SOURCE=r"""
#include "SpaceStreetMotion.h"
#include "SpaceStreetCrossing.h"
#include "SpaceStreetPassing.h"
#include "SpaceResidentRoster.h"
#include <cassert>
#include <iostream>
#include <limits>
#include <set>

using namespace SpaceStreetMotion;
using FStops = std::array<int,StopCount>;
using FStarts = std::array<int,FleetSize>;

static void Track(FRoad Road, const FStops& Stops)
{
    assert(Road.Finish(Stops));
    assert(std::abs(Road.Length()-357.854)<.06);
    assert((Road.Position(-.72)-Road.Position(Road.Length()-.72)).Length()<1.e-6);
    for(int i=0; i<=Segments; ++i)
    {
        const double D=Road.Distance[i];
        assert((Road.Position(D)-Road.Points[i]).Length()<.001);
        assert(std::abs(Road.Curvature(D))<.17);
        assert(Road.Limit(D)>3.2 && Road.Limit(D)<8.16);
    }
    assert(!Road.Finish({0,1,2,3}));
    assert(!Road.Finish({21,83,87,176}));
    assert(!Road.Finish({67,93,137,Segments+1}));
    assert(!Road.Finish({67,193,137,532}));
    assert(!Road.Finish({1,160,372,Segments-2}));
    const auto At=Road.Points[0];
    Road.Points[0]=Road.Points[1];
    assert(!Road.Finish(Stops));
    Road.Points[0]=At;
    Road.Points[240].X=std::numeric_limits<double>::quiet_NaN();
    assert(!Road.Finish(Stops));
}

static void Thresholds(const FRoad& Road)
{
    assert(FAccess::OnRoof({-1.,-.4,3.218}));
    assert(!FAccess::InCabin({-1.,-.4,3.218}));
    assert(!FAccess::OnRoof({-1.,-.4,.346}));
    assert(!FAccess::InCabin({.0,.0,-.41}));
    assert(FAccess::InCabin({-1.,-.4,.346}));
    assert(FAccess::InCabin({-2.,.0,1.419})); // jumping
    FAccess A;
    A.Observe({-1.,.0,Floor},false);
    assert(A.Held() && !A.Passengers);
    A={};
    A.Observe({.16,-2.58,.184},false);
    assert(A.Landing && !A.Held());
    A.Observe({-2.64,-.894,Floor},true);
    assert(A.Passengers && A.Held()); // passenger must have room to get off
    A={};
    A.Observe({-.2,-1.51,.26},true);
    assert(A.Held());
    for(int i=0; i<StopCount; ++i)
    {
        FCar C;
        C.Start(Road,i);
        for(int j=0;j<534;++j) { C.Advance(Road,.026,A,1000.); }
        assert(C.Waiting && C.Open() && C.Dwell>1.8 && C.Dwell<1.84);
        assert(C.Speed==0. && C.S==Road.Stations[i]);
        // Enter at five phases, including the first movement of the car.
        for (auto Phase : {EStop::Boarding,EStop::Closing,EStop::Retracting,EStop::Secured,EStop::Moving})
        {
            FCar Test=C;
            for(int j=0;j<300 && Test.Phase!=Phase;++j) { Test.Advance(Road,.024,{},1000.); }
            assert(Test.Phase==Phase);
            Test.Advance(Road,.024,{},1000.);
            for(int j=0;j<133;++j)
            {
                Test.Advance(Road,.024,A,1000.);
                assert(Test.Speed==.0);
                assert(Test.Step>=1. || Test.Door<=.0);
            }
            assert(Test.Waiting && Test.Open() && Test.S==Road.Stations[i]);
            for(int j=0;j<448;++j) { Test.Advance(Road,.024,{},1000.); }
            assert(Test.Total>8. && Test.Moving() && !Test.Waiting);
        }
    }
}

static void Pedestrians(const FRoad& Road)
{
    // Approach the stationary crossing in AutoQA and repeat the stop
    // for a pedestrian appearing at the side on both ends of the line.
    for(int I=0; I<StopCount; ++I)
    {
        FCar C;
        C.Start(Road,I);
        for(double Offset : {0.,-.99,1.1})
        {
            C.Start(Road,I);
            const double D=Road.Wrap(Road.Stations[C.Next()]-C.S);
            const auto Stop=Road.At(C.S+(I==0 ? 15.6 : .53*D));
            const FPoint Person=Stop.Origin+FPoint{-Offset*std::sin(Stop.Heading),Offset*std::cos(Stop.Heading),0.};
            bool Stopped=false;
            for(int j=0;j<1420;++j)
            {
                C.Advance(Road,.025,{},FreeRoad(Road,C.S,&Person,1));
                const auto P=Road.At(C.S).ToLocal(Person);
                assert(std::abs(P.X)>4.27 || std::abs(P.Y)>1.80);
                if(C.Brake && C.Speed<.055)
                {
                    Stopped=true;
                    if(!I) { assert(P.X>4.27 && P.X<5.66); }
                    break;
                }
            }
            assert(Stopped);
            for(int j=0;j<82;++j)
            {
                C.Advance(Road,.025,{},FreeRoad(Road,C.S,&Person,1));
                assert(C.Brake && C.Speed<.055);
            }
            for(int j=0;j<333;++j) { C.Advance(Road,.025,{},1000.); }
            assert(!C.Brake && C.Total>D*.53+6.);
        }
    }
}

static void HeadOn()
{
    using SpaceStreetPassing::Step;
    for (double Dt : {.016,.033,.05,.1})
    for (double Bias : {-52.,0.,30.})
    {
        // Stopping to say hello, brushing past, or crossing on a
        // different floor must not move a walker.
        assert(!Step(72.,Bias,0.,.0,Dt));
        assert(!Step(-75.,Bias,0.,1.,Dt));
        assert(!Step(76.,Bias,85.,1.,Dt));
        assert(!Step(95.,Bias,0.,.4,Dt));
        assert(!Step(81.,110.,0.,1.,Dt));
        double Side=Bias;
        for (double T=0.; T<1.; T+=Dt) { Side+=Dt*Step(76.,Side,0.,.49,Dt); }
        assert(std::abs(Side)>=94. && std::abs(Side)<=99.);
        assert((Side<0.)==(Bias<=0.));
        assert(!Step(76.,Side,0.,1.,Dt));
    }
}

static void Clearances(const FRoad& Road)
{
    int Checked=0;
    for (int K=0; K<Segments; ++K)
    {
        const double S=Road.Distance[K];
        const auto Ahead=Road.At(S);
        const FPoint F{std::cos(Ahead.Heading),std::sin(Ahead.Heading),0.};
        const FPoint L{-F.Y,F.X,0.};
        for (const double Lateral : {-1.62,-.3,.0,1.74})
        for (const double Longitudinal : {-3.6,0.,4.69,4.99})
        {
            const FPoint Feet=Ahead.Origin+F*Longitudinal+L*Lateral;
            FPoint Target;
            const bool Halted=FreeRoad(Road,S,&Feet,1)<=.19;
            assert(Shoulder(Road,S,Feet,L,false,0,Target)==Halted);
            if (!Halted) { continue; }
            ++Checked;
            assert(FreeRoad(Road,S,&Feet,1)<=.19); // the car is still stopped
            assert(FreeRoad(Road,S,&Target,1)>12.);
            assert((Target-Feet).Length()<6.95);
            if (std::abs(Road.Curvature(S))<.001 && std::abs(Longitudinal)<1.)
            {
                assert(Ahead.ToLocal(Target).Y>2.3);
                assert(Shoulder(Road,S,Feet,L*-1.,false,0,Target));
                assert(Ahead.ToLocal(Target).Y< -2.3);
                assert(Shoulder(Road,S,Feet,L,false,1,Target));
                assert(Ahead.ToLocal(Target).Y< -2.3);
            }
        }
        FPoint Target;
        assert(!Shoulder(Road,S,Ahead.Origin+L*3.21,FPoint{},false,0,Target));
        assert(!Shoulder(Road,S,Ahead.Origin+FPoint{0.,0.,4.},FPoint{},false,0,Target));
    }
    assert(Checked>8800);
    for (double S : Road.Stations)
    {
        const auto At=Road.At(S);
        const FPoint Left{-std::sin(At.Heading),std::cos(At.Heading),0.};
        for (const double Lateral : {-2.58,-1.48,.62})
        {
            const FPoint Feet=At.Origin+Left*Lateral+FPoint{0.,0.,Floor};
            FPoint Clear;
            assert(Shoulder(Road,S,Feet,FPoint{},true,0,Clear));
            FAccess Waiting;
            Waiting.Passengers=true;
            Waiting.Observe(At.ToLocal(Feet),false);
            assert(Waiting.Held());
            FAccess Landing;
            Landing.Passengers=true;
            Landing.Observe(At.ToLocal(Clear),false);
            assert(!Landing.Held());
            assert(At.ToLocal(Clear).Y< -2.2);
        }
    }
}

static void WaitAtCurb(const FRoad& Road)
{
    int checked=0;
    for (int i=0;i<Segments;++i)
    {
        auto P=Road.At(Road.Distance[i]);
        for(double Sign:{-1.,1.})
        {
            const auto L=FPoint{-std::sin(P.Heading),std::cos(P.Heading),0.}*Sign;
            auto Here=FFootway::Locate(Road,P.Origin+L*2.45);
            assert(Here.Crossing(P.Origin-L*4.,0));
            assert(Here.CanPause());
            assert(!Here.Crossing(P.Origin+L*1.98,5));
            assert(!Here.Crossing(P.Origin+L*3.33,0));
            for(double Side:{-1.99,-.1,1.05,2.04})
            {
                auto Inside=FFootway::Locate(Road,P.Origin+L*Side);
                assert(!Inside.Crossing(P.Origin+L*3.55,8));
                assert(!Inside.CanPause());
                ++checked;
            }
            auto Bridge=FFootway::Locate(Road,P.Origin+L*2.5+FPoint{0.,0.,4.33});
            assert(Bridge.CanPause() && !Bridge.Crossing(P.Origin-L*3.,9));
            FCar Car;
            Car.S=Road.Wrap(Here.S+3.); // still beside the crossing
            assert(Here.Wait(Road,Car));
            Car.S=Road.Wrap(Here.S+6.);
            assert(!Here.Wait(Road,Car));
        }
    }
    assert(checked==5376);
    // Four pedestrians on the actual median crossing outside Winter
    // Garden, both directions. Sweep arrival phase relative to departure
    // and keep the full vehicle sensor running even during a wait.
    const FPoint A{208.2171,299.5338,3.45},B{205.9775,320.2843,3.45};
    for(double Dt:{.021,.058,.13})
    for(int Start=0; Start<33; ++Start)
    {
        FCar Car;
        Car.Start(Road,2);
        FPoint Walkers[4]={A,B,A,B};
        double StopTime=0.,Longest=0.;
        int Done=0;
        for(double Time=0.;Time<65.;Time+=Dt)
        {
            Done=0;
            for(int j=0;j<4;++j)
            {
                if(Time<.73*Start+1.19*j) { continue; }
                const FPoint Goal=(j%2==0)?B:A;
                const auto Delta=Goal-Walkers[j];
                if(Delta.Length()<.015) { ++Done; continue; }
                const auto Here=FFootway::Locate(Road,Walkers[j]);
                if(Here.Crossing(Goal,7*j+3) && Here.Wait(Road,Car)) { continue; }
                Walkers[j]=Walkers[j]+Delta*std::min(1.,(1.04+.14*j)*Dt/Delta.Length());
            }
            FAccess Access;
            for (const auto& Feet:Walkers) { Access.Observe(Road.At(Car.S).ToLocal(Feet),false); }
            Car.Advance(Road,Dt,Access,FreeRoad(Road,Car.S,Walkers,4));
            StopTime=Car.Brake && Car.Speed<.01 ? StopTime+Dt : 0.;
            Longest=std::max(Longest,StopTime);
            for (const auto& Feet:Walkers)
            {
                auto Local=Road.At(Car.S).ToLocal(Feet);
                if (std::abs(Local.X)<3.9) { assert(std::abs(Local.Y)>1.62); }
            }
        }
        assert(Longest<5. && Done==4 && Car.Calls>=1);
    }
}

static void Fleet(const FRoad& Road,const FStarts& Starts,bool Block,double Dt)
{
    std::array<FCar,FleetSize> Cars;
    std::array<double,FleetSize> FirstLap{};
    for(int i=0;i<FleetSize;++i) { Cars[i].Start(Road,Starts[i]); }
    int Braking=0;
    // Delay a busy station for 90s. Verify that the following cars
    // queue safely through a bend, then complete a full circuit each.
    for(double Time=0.;Time<236.;Time+=Dt)
    {
        for(int i=0;i<FleetSize;++i)
        {
            auto& C=Cars[i];
            const FCar& Ahead=Cars[(i+1)%FleetSize];
            FAccess Access;
            Access.Observe({-2.093,.894,Floor},true);
            if(Block && Time<90. && i==0) { Access.Observe({.3,-2.41,.184},false); }
            const int Old=C.Calls;
            const double Prev=C.Total;
            const double Gap=FollowingGap(Road,C,Ahead);
            C.Advance(Road,Dt,Access,Gap);
            if (C.Brake) { ++Braking; }
            assert(C.Total>=Prev && C.Total-Prev<8.16*Dt);
            assert(C.Speed<=8.15 && C.Speed>=.0);
            assert(!C.Moving() || (C.Door==.0 && C.Step==.0));
            assert(C.Step>=1. || C.Door==.0);
            assert(C.Calls==Old || C.Calls==Old+1);
            if(C.Calls>Old)
            {
                assert(C.Speed==.0 && C.Station==(Starts[i]+C.Calls)%StopCount);
                if(C.Calls==4)
                {
                    assert(std::abs(C.Total-Road.Length())<.001);
                    FirstLap[i]=Time;
                }
            }
            if(C.Open()) { assert(C.S==Road.Stations[C.Station]); }
            assert(Road.Wrap(Ahead.S-C.S)>=10.83699);
            const auto Hull=Road.At(C.S);
            const auto Other=Road.At(Ahead.S);
            auto Delta=Hull.ToLocal(Other.Origin);
            assert(Delta.Length()>8.84);
        }
    }
    for(double Duration : FirstLap) { assert(Duration>80. && Duration<(Block ? 228. : 125.)); }
    if (Block) { assert(Braking>800); }
}

static void Drivers()
{
    using SpaceResidentRoster::FIndices;
    for(int terrace : {0,7})
    for(int quay : {0,21})
    for(int market : {0,23,36})
    for(int garden : {0,27,38})
    {
        const int base=149+quay+market;
        const auto prior=FIndices(base+terrace,terrace,141,market);
        const auto keys=FIndices(base+garden+terrace,terrace,141,market,garden);
        std::set<int> seen;
        for(int i=0;i<base+garden+terrace;++i)
        {
            const int key=keys.Persistent(i);
            assert(seen.insert(key).second);
            if(i<base) { assert(key==prior.Persistent(i)); }
            else if(i>=base+garden) { assert(key==prior.Persistent(i-garden)); }
            else { assert(key==7000+i-base); }
        }
    }
}

int main()
{
    FRoad Road;
    FStops Stops;
    FStarts Starts;
    for(auto& P : Road.Points) { std::cin>>P.X>>P.Y>>P.Z; }
    for(auto& I : Stops) { std::cin>>I; }
    for(auto& I : Starts) { std::cin>>I; }
    assert(std::cin && Road.Finish(Stops));
    Track(Road,Stops);
    Thresholds(Road);
    Pedestrians(Road);
    Clearances(Road);
    WaitAtCurb(Road);
    HeadOn();
    Fleet(Road,Starts,false,.025);
    Fleet(Road,Starts,true,.021);
    Drivers();
}
"""


if __name__=="__main__":
    unittest.main()
