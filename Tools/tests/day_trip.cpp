// Exercise the production clocks together without spawning a world.
#include "SpaceDayTrip.h"
#include "SpaceNavigatorChair.h"
#include <cassert>
#include <cstdio>
#include <cmath>

using namespace SpaceDayTrip;
using wyvern::navigator::Chair;
using wyvern::navigator::Phase;
constexpr int Guest = 0;

void voyage(int rate, bool approve, bool stopover)
{
    FTrip t;
    FWindow v;
    Chair seat;
    const double dt = 1./rate;
    v.HomePad = v.Ramp = true;
    assert(seat.Reserve(Guest,true));
    assert(!seat.Reserve(22,true));
    assert(!seat.Approach(22));
    v.Distance = 4457.;
    v.Last = true;
    int hellos=0, accepted=0, ready=0, thanks=0, stops=0, lift=0;
    for (int i=0; i<90*rate && !accepted; ++i) {
        const auto beat=t.Tick(v,dt);
        if (beat==EBeat::Hello) {
            ++hellos;
            assert(v.Distance<4 && t.Leg==ELeg::Waiting);
            assert(t.WaveTime>2.);
        }
        if (t.Leg==ELeg::Waiting) {
            if (t.Seconds>.5) {
                t.Agreed=approve;
                v.PilotInside=!approve;
                v.Speaking=t.Seconds<3.;
            }
        }
        if (beat==EBeat::ComeIn) {
            assert(!v.Speaking);
            ++accepted;
        }
        v.Distance -= std::min(v.Distance,t.Speed*dt);
        assert(v.Distance>=0. && t.Speed<=147.);
    }
    assert(hellos==1 && accepted==1 && t.Leg==ELeg::Boarding);
    assert(seat.Approach(Guest));
    v.InAisle=true;
    for (int i=0; i<10*rate && !seat.Ready(Guest);++i) {
        seat.Tick(dt);
        v.Blocked=true;
        assert(t.Tick(v,dt)!=EBeat::TurnBack);
        assert(t.Speed==0.);
    }
    assert(seat.Ready(Guest) && !seat.Seated(Guest));
    assert(!seat.Board(23) && seat.Board(Guest));
    t.Enter(ELeg::Sitting);
    v.Blocked=false;
    for (int i=0;i<9*rate;++i) {
        seat.Tick(dt);
        v.Seated=seat.Seated(Guest);
        assert(seat.Read().Rider && !seat.Release(Guest));
        if (t.Tick(v,dt)==EBeat::Ready) ++ready;
        if (!v.Seated) assert(t.Leg==ELeg::Sitting);
    }
    assert(ready==1 && t.Leg==ELeg::InSeat);
    v.Ramp=v.Landed=v.HomePad=false;
    v.PilotInside=true;
    v.InAisle=false;
    bool high=false, stars=false;
    for (int i=0;i<19*rate;++i) {
        v.AltitudeM= i<rate*6 ? 140. : i<rate*13 ? 7500. : 53000.;
        auto b=t.Tick(v,dt);
        if (b==EBeat::Airborne) ++lift;
        if (b==EBeat::HighUp) { assert(!high); high=true; }
        if (b==EBeat::Stars) { assert(!stars); stars=true; }
        assert(b!=EBeat::Goodbye);
    }
    assert(t.RoundTrip() && t.HighestM==53000. && lift==1 && high && stars);
    if (stopover) {
        t.Leave=true;
        v.Ramp=v.Landed=true;
        for (int i=0;i<30*rate;++i) {
            auto b=t.Tick(v,dt);
            if (b==EBeat::OtherPort) ++stops;
            assert(b!=EBeat::Goodbye && b!=EBeat::Return);
        }
        assert(stops==1);
        v.Landed=v.Ramp=false;
        t.Tick(v,dt);
    }
    v.HomePad=v.Landed=true;
    for(int i=0;i<4*rate;++i) assert(t.Tick(v,dt)==EBeat::None);
    v.Ramp=true;
    for(int i=0;i<6*rate;++i) {
        v.Speaking=i>0 && i<3*rate;
        auto b=t.Tick(v,dt);
        if (b==EBeat::Return) ++thanks;
        if (b==EBeat::Goodbye) {
            assert(!v.Speaking);
            assert(seat.StandUp(Guest));
            t.Enter(ELeg::Rising);
            break;
        }
    }
    assert(thanks==1 && t.Leg==ELeg::Rising);
    for (int i=0;i<8*rate;++i) {
        seat.Tick(dt);
        v.Standing=seat.Ready(Guest) && !seat.Read().Rider;
        t.Tick(v,dt);
        if (v.Standing) { assert(t.Leg==ELeg::Alighting); break; }
        assert(!seat.Release(Guest));
    }
    assert(v.Standing && seat.Reserved(Guest));
    assert(seat.Release(Guest));
    t.Enter(ELeg::Home);
    for(int i=0;i<3*rate;++i) seat.Tick(dt);
    assert(seat.State()==Phase::Empty && !t.OnDeck() && !t.CanRecall());
}

int main()
{
    for(int rate : {12,15,24,30,37,45,60,90,120,144}) {
        for(bool manual : {false,true}) for(bool stopover : {false,true}) {
            voyage(rate,manual,stopover);
        }
        FTrip t;
        FWindow v;
        v.Last=true; v.Distance=2.;
        assert(t.Tick(v,.01)==EBeat::Hello);
        v.Ramp=false;
        t.Agreed=true;
        bool timeout=false;
        for(int i=0;i<120*rate;++i) {
            auto b=t.Tick(v,1./rate);
            assert(b!=EBeat::ComeIn);
            if(b==EBeat::TurnBack) timeout=true;
        }
        assert(timeout);
        for(auto leg : {ELeg::ToPad, ELeg::Waiting, ELeg::Boarding}) {
            FTrip recall;
            recall.Enter(leg);
            recall.Leave=true;
            v.Last=false;
            assert(recall.Tick(v,.02)==EBeat::TurnBack);
        }
        FTrip aisle;
        aisle.Enter(ELeg::Boarding);
        v.Blocked=true;
        int calls=0;
        bool turned=false;
        for(int i=0;i<25*rate;++i) {
            auto b=aisle.Tick(v,1./rate);
            if(b==EBeat::GiveWay) ++calls;
            if(b==EBeat::TurnBack) turned=true;
            assert(aisle.Speed==0.);
        }
        assert(calls==1 && turned);
    }
    double sweep=0.,old=0.;
    for (int i=0;i<=2150;++i) {
        auto p=FWave::At(i*.001);
        assert(p.Blend>=0. && p.Blend<=1.);
        assert(p.Extension>=0. && p.Extension<=1.);
        assert(std::abs(p.Wrist)<=.44);
        if (i==0||i==2150) assert(p.Blend<1.e-8);
        if (i>0) { assert(std::abs(p.Arc-old)<.019); sweep+=std::abs(p.Arc-old); }
        old=p.Arc;
    }
    assert(sweep>5. && sweep<9.);
    std::puts("40 complete round trips, timeouts and cancellations, 2151 gesture samples");
}
