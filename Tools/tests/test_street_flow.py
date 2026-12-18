"""Drive the real 38-van simulator over all surveyed Meridian paths."""
from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from .test_arcade_card import native
from ..sites.city_gen_v2.streets import roads,plan,clearance


def pack(all_routes):
    out=[]
    for lane in all_routes:
        gates=[-1.,-1.]
        for k in lane["gates"]:
            gates[k["signal"]]=k["distance"]
        out.append(" ".join(map(str,[lane["axis"],*gates,lane["length_m"],lane["kph"],
                                     lane["stop"],lane["vehicles"],lane["offset"],len(lane["samples"])])))
        out.extend(" ".join(map(str,s)) for s in lane["samples"])
    return "\n".join(out)


def run(routes,program):
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"test.txt"
        path.write_text(pack(routes))
        return native(PRELUDE.replace("@PATH@",str(path))+program,paint=True)


PRELUDE=r"""
#include "SpaceStreetFlow.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <iostream>

using namespace SpaceStreetFlow;
FTraffic City()
{
    FTraffic Net;
    Net.Signals[0].Centre={400.,880.,11.39};
    Net.Signals[1].Centre={520.,880.,11.5};
    std::ifstream In("@PATH@");
    assert(In);
    for (int L=0; L<7; ++L)
    {
        auto& Lane=Net.Lanes.emplace_back();
        int Count,Stop,Fleet;
        double Expected,Kph,First;
        In>>Lane.Axis>>Lane.Gates[0]>>Lane.Gates[1]>>Expected>>Kph>>Stop>>Fleet>>First>>Count;
        assert(In && Count>0);
        for (int K=0; K<Count; ++K)
        {
            auto& P=Lane.Samples.emplace_back().Pose;
            In>>P.Point.X>>P.Point.Y>>P.Point.Z>>P.X>>P.Y;
            for (double& W:P.Tracks) { In>>W; }
        }
        assert(In && Lane.Ready(Expected,Kph,Stop,Fleet,First));
        for (const auto& Car:Lane.Cars)
        {
            if (Lane.Axis>=0)
            {
                for (double Gate:Lane.Gates) { assert(std::abs(Lane.Offset(Car.S,Gate))>27.); }
            }
        }
    }
    return Net;
}
"""

NORMAL=r"""
int main()
{
    auto Net=City();
    double Time=0.,Gap=100.,Last[7]={},Worst[7]={};
    int Loads[7]={},Stops=0;
    for (int I=0; Time<1100.; ++I)
    {
        if (I%317==1) { Net.Signals[0].Call(I%2); }
        if (I%811==11) { Net.Signals[1].Call(I%2); }
        const double Dt=I%23==3 ? .16 : (I%6+2)/183.;
        Net.Tick(Dt);
        Time+=Dt;
        int Tags[2]={-1,-1};
        for (int L=0; L<7; ++L)
        {
            auto& Lane=Net.Lanes[L];
            for (auto& Car:Lane.Cars)
            {
                assert(Car.S>=0. && Car.S<Lane.Length && Car.Speed>=0. && Car.Speed<=Lane.Cruise+.001);
                for (const auto& Neighbor:Lane.Cars)
                {
                    if (&Car!=&Neighbor)
                    {
                        Gap=std::min(Gap,Lane.Forward(Car.S,Neighbor.S));
                        assert(Gap>6.14);
                    }
                }
                if (Car.bYield) { assert(false); }
                if (Car.bBrake && Car.Speed==.0) { ++Stops; }
                if (Car.Dwell>0. || Car.Hatch>0.)
                {
                    assert(Car.Speed==0. && Car.S==Lane.Stop);
                    if (!Car.Open()) { assert(!Car.Load()); }
                }
                if (Car.Load())
                {
                    assert(!Car.Load());
                    Worst[L]=std::max(Worst[L],Time-Last[L]);
                    Last[L]=Time;
                    ++Loads[L];
                }
                if (Lane.Axis>=0)
                {
                    for (int K=0; K<2; ++K)
                    {
                        if (std::abs(Lane.Offset(Car.S,Lane.Gates[K]))<StopBar-.1)
                        {
                            assert(Tags[K]==-1 || Tags[K]==Lane.Axis);
                            Tags[K]=Lane.Axis;
                            assert(Lane.Axis==Net.Signals[K].Open);
                        }
                    }
                }
            }
        }
    }
    for (int L=0; L<7; ++L)
    {
        const auto& Lane=Net.Lanes[L];
        std::cerr << "lane " << L << " worst service " << Worst[L] << " s, " << Loads[L] << " calls, min ";
        double Least=120.;
        for (const auto& Car:Lane.Cars)
        {
            Least=std::min(Least,Car.Total/Lane.Length);
        }
        std::cerr << Least << " laps\n";
        assert(Least>2.1);
        if (Lane.Stop>=0.) { assert(Loads[L]>18 && Worst[L]<78.); }
    }
    assert(Stops>200 && Net.Signals[0].Changes>=30 && Net.Signals[1].Changes>=30);
    std::cout<<"ok";
}
"""

HAZARD=r"""
int main()
{
    auto Net=City();
    auto& Lane=Net.Lanes[0];
    auto& Lead=Lane.Cars[1];
    const double Target=Lead.S+11.;
    Net.Walkers.emplace_back(Lane.At(Target).Point);
    const auto Blocking=Net.Walkers.front();
    double Here=0.;
    for (int K=0; K<1250; ++K)
    {
        Net.Tick(K%15==0 ? .2 : .040);
        for (const auto& Van:Lane.Cars)
        {
            assert(!FTraffic::Inside(Lane.At(Van.S),Blocking));
        }
        if (K==130) { Here=Lead.S; }
        if (K>=130) { assert(Lead.S==Here && Lead.bYield && Lead.Speed==0.); }
    }
    assert(Target-Here>2.8 && Target-Here<5.);
    Net.Walkers.clear();
    Net.Tick(4.4);
    assert(Lead.S==Lane.Stop && Lead.Open() && Lead.Load() && !Lead.Load());
    // A hand reaching the van from the public sidewalk must NOT block
    // departure. Traffic stays well inside the painted loading bay.
    Net.Walkers.push_back({443.5,890.37,11.51});
    Net.Tick(12.);
    assert(Lead.S>Lane.Stop+.3 && !Lead.Open());
    Net.Walkers.clear();
    Net.Tick(180.);
    assert(Lead.Total>Lane.Length*.69);

    FCrossing Cross;
    assert(Cross.Walk(0) && !Cross.Walk(1));
    Cross.Call(1);
    Cross.Next(22.2,false);
    assert(!Cross.Walk(0) && Cross.Light(0)==ESignal::Amber);
    Cross.Next(55.,true);
    assert(Cross.Light(0)==ESignal::Red && Cross.Light(1)==ESignal::Red);
    Cross.Next(.1,false);
    assert(Cross.Walk(1) && Cross.Light(1)==ESignal::Green);
    std::cout<<"ok";
}
"""


CROSSING=r"""
int main()
{
    auto Net=City();
    assert(Net.Nearby({430.,915.,17.}) && Net.Nearby({-350.,812.,24.}) && Net.Nearby({-56.,346.,4.}));
    assert(!Net.Nearby({.0,.0,7.}) && !Net.Nearby({340.,900.,486.}));
    for (const auto& Lane:Net.Lanes)
    {
        for (const auto& Sample:Lane.Samples) { assert(Net.Nearby(Sample.Pose.Point,.0)); }
    }
    for (int Axis:{0,1})
    {
        for (int J:{0,1})
        {
            auto& Signal=Net.Signals[J];
            for (double Sign:{-1.,1.})
            {
                for (double Offset:{-.51,.245,1.})
                {
                    Signal.Open=1-Axis;
                    Signal.Time=0.;
                    Signal.Close=27.;
                    Signal.Called[Axis]=false;
                    const double Edge=Axis==0 && J==1 ? 6. : 10.;
                    const double Across=(Axis==1 && J==1 ? 8.25 : 12.25)+Offset;
                    auto P=[&](double S)
                    {
                        return FAt{Signal.Centre.X+(Axis==0 ? S : Across),
                                   Signal.Centre.Y+(Axis==1 ? S : Across),Signal.Centre.Z};
                    };
                    const auto Queued=P(Sign*(Edge+1.));
                    const auto Far=P(-Sign*(Edge+2.));
                    assert(Net.Pedestrian(Queued,Far)==EFootway::Wait);
                    assert(Signal.Called[Axis] && Signal.Close==22.);
                    assert(Net.Pedestrian(Far,Queued)==EFootway::Free);
                    assert(Net.Pedestrian(Queued,P(Sign*(Edge+3.)))==EFootway::Free);
                    Signal.Next(22.744,false);
                    assert(Signal.Light(1-Axis)==ESignal::Amber);
                    Signal.Call(Axis);
                    assert(Signal.Close==22.);
                    Signal.Next(3.1,false);
                    assert(Signal.Light(1-Axis)==ESignal::Red && Signal.Light(Axis)==ESignal::Red);
                    Signal.Next(11.,true);
                    assert(Net.Pedestrian(Queued,Far)==EFootway::Wait);
                    Signal.Next(.01,false);
                    assert(Net.Pedestrian(Queued,Far)==EFootway::Walk);
                    Signal.Next(7.1,false);
                    assert(Net.Pedestrian(P(.0),Far)==EFootway::Free);
                    // This person started during blue and still occupies
                    // a protected part of the zebra when the next phase is due.
                    Net.Walkers={P(.0)};
                    Signal.Time=38.;
                    Net.Step(.005);
                    assert(Signal.Open==Axis);
                    Net.Walkers={Far};
                    Net.Step(.005);
                    assert(Signal.Open!=Axis);
                    Net.Walkers.clear();
                }
            }
        }
    }
    std::cout<<"ok";
}
"""

CURB_QUEUE=r"""
int main()
{
    const auto CityPlan=City();
    double Margin=100.;
    int Cases=0;
    for (int J=0;J<2;++J)
    {
        for (int Axis=0;Axis<2;++Axis)
        {
            auto Phase=CityPlan.Signals[J];
            Phase.Open=Axis;
            const double Edge=J==1 && Axis==0 ? 6. : 10.;
            const double Side=J==1 && Axis==1 ? 6. : 10.;
            auto Point=[&](double Along,double Across)
            {
                return FAt{Phase.Centre.X+(Axis==0 ? Along : Across),
                           Phase.Centre.Y+(Axis==1 ? Along : Across),Phase.Centre.Z};
            };
            // Resolve the protected width from the live policy, then
            // compare it to every actual opposing lane sample. A release
            // must still leave room for a person and the braking sweep.
            double Protected=.0;
            while (Protected<Edge && Phase.CrossingOnFoot(J,Point(Protected,Side+2.25)))
            {
                Protected+=.001;
            }
            assert(Protected<Edge && Protected>Edge-1.);
            for (const auto& Road : CityPlan.Lanes)
            {
                if (Road.Axis!=1-Axis) { continue; }
                for (const auto& Knot : Road.Samples)
                {
                    if (std::abs(Road.Offset(Knot.S,Road.Gates[J]))>StopBar+BodyHalf) { continue; }
                    const auto& P=Knot.Pose;
                    const double Lateral=std::abs(Axis ? P.Point.Y-Phase.Centre.Y : P.Point.X-Phase.Centre.X);
                    const double SideComponent=std::abs(Axis ? P.X : P.Y);
                    const double LongComponent=std::abs(Axis ? P.Y : P.X);
                    const double Swept=SideComponent*(Shoulder+.46+.095)+LongComponent*(BodyHalf+.49+.095);
                    Margin=std::min(Margin,Protected-.001-Lateral-Swept);
                }
            }

            for (int Direction : {-1,1})
            {
                for (int Stripe : {-1,1})
                {
                    const auto Post=Point(Direction*(Edge+1.182),Stripe*(Side+2.495));
                    const auto Waiting=Point(Direction*(Edge-.333),Stripe*(Side+2.255));
                    assert(Post.Distance(Waiting)<1.60);
                    assert(!Phase.CrossingOnFoot(J,Post));
                    assert(!Phase.CrossingOnFoot(J,Waiting));
                    auto Net=CityPlan;
                    auto& Signal=Net.Signals[J];
                    Signal.Open=Axis;
                    Signal.Call(1-Axis);
                    // Still one metre short of the edge. Even after a long
                    // hold both traffic directions must remain at red.
                    Net.Walkers={Post,Point(Direction*(Edge-1.),Stripe*(Side+2.25))};
                    Net.Tick(41.023);
                    assert(Signal.Open==Axis && !Signal.Walk(Axis));
                    assert(Signal.Light(Axis)==ESignal::Red && Signal.Light(1-Axis)==ESignal::Red);
                    Net.Walkers[1]=Waiting;
                    double At=.0;
                    for (int I=0;At<125.;++I)
                    {
                        const double Dt=I%103==7 ? .196 : .0351;
                        Net.Tick(Dt);
                        At+=Dt;
                        if (I==0) { assert(Signal.Changes==1 && Signal.Walk(1-Axis)); }
                        for (const auto& Road:Net.Lanes)
                        {
                            if (Road.Axis<0) { continue; }
                            for (const auto& Car:Road.Cars)
                            {
                                const auto Pose=Road.At(Car.S);
                                for (const auto& Walker:Net.Walkers)
                                {
                                    assert(!FTraffic::Inside(Pose,Walker,.095+.55));
                                }
                            }
                        }
                    }
                    assert(Signal.Changes>=3);
                    ++Cases;
                }
            }
        }
    }
    assert(Cases==16 && Margin>.55 && Margin<1.);
    std::cerr<<"Curb holds "<<Cases<<", minimum extra clearance "<<Margin<<"m, released on first tick\n";
    std::cout<<"ok";
}
"""

BRAKE=r"""
int main()
{
    // The exact courtesy-stop scene. Start at a range of traffic phases
    // and walking speeds. Include long render frames and the full return.
    auto World=City();
    double Worst=.0,Furthest=.0,Closest=100.;
    int N=0;
    for (int Trial=0;Trial<28;++Trial)
    {
        World.Tick(24.073);
        auto Net=World;
        auto& Road=Net.Lanes[0];
        Net.Walkers={{366.408,889.472,11.485}};
        auto& Ped=Net.Walkers.front();
        auto Gap=[&]()
        {
            for (const auto& Car:Road.Cars)
            {
                auto P=Road.At(Car.S);
                if (P.Point.X>362. && P.Point.X<398. && std::abs(P.Point.Y-884.731)<4.8) { return false; }
            }
            return true;
        };
        auto Frame=[&]()
        {
            const auto Dt=(++N)%127==2 ? .16 : .0325;
            Net.Tick(Dt);
            for (const auto& Car:Road.Cars) { assert(!FTraffic::Inside(Road.At(Car.S),Ped)); }
            return Dt;
        };
        double Waited=.0;
        while (!Gap())
        {
            Waited+=Frame();
            assert(Waited<90.);
        }
        const double Pace=1.368+.287*(Trial%5);
        while (Ped.Y>884.731) { Ped.Y=std::max(884.731,Ped.Y-Frame()*Pace); }
        FVan* Held=nullptr;
        double Dist=.0;
        while (Held==nullptr)
        {
            Waited+=Frame();
            assert(Waited<90.);
            for (auto& Car:Road.Cars)
            {
                auto P=Road.At(Car.S);
                if (Car.bYield && Car.bBrake && Car.Speed==0. && std::abs(P.Right(Ped))<.6 && P.Ahead(Ped)>0.)
                {
                    Dist=P.Ahead(Ped);
                    assert(Dist>2.77 && Dist<5.02);
                    Held=&Car;
                    break;
                }
            }
        }
        Closest=std::min(Closest,Dist);
        Furthest=std::max(Furthest,Dist);
        Worst=std::max(Worst,Waited);
        const double Before=Held->Total;
        for (int K=0;K<136;++K)
        {
            Frame();
            assert(Held->Total==Before && Held->bBrake && Held->bYield);
        }
        while (Ped.Y<891.45) { Ped.Y+=Frame()*Pace; }
        Net.Tick(7.4);
        assert(Held->Total>Before+7. && !Held->bYield);
    }
    std::cerr<<"Yield at "<<Closest<<"-"<<Furthest<<" m, witness in "<<Worst<<" s\n";
    std::cout<<"ok";
}
"""


class StreetFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lanes=roads.routes()

    def test_services_and_red_lights(self):
        self.assertEqual(run(self.lanes,NORMAL),"ok")

    def test_person_in_the_road_and_open_hatch(self):
        self.assertEqual(run(self.lanes,HAZARD),"ok")

    def test_call_clearance_and_no_red_entry(self):
        self.assertEqual(run(self.lanes,CROSSING),"ok")

    def test_waiting_at_pole_releases_the_final_step(self):
        self.assertEqual(run(self.lanes,CURB_QUEUE),"ok")

    def test_complete_courtesy_stop_across_phases(self):
        self.assertEqual(run(self.lanes,BRAKE),"ok")

    def test_intersection_zones_and_opposing_clearance(self):
        matched=clearance.overlaps(self.lanes)
        self.assertEqual(len(matched),3)
        self.assertGreater(min(row[2] for row in matched),2.*plan.WIDTH)
        self.assertEqual(sum(lane["vehicles"]for lane in self.lanes),38)

