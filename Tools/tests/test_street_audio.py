"""Drive the production pass-by mixer and stress its audio handoff off-engine."""
from __future__ import annotations

import unittest
from .test_arcade_card import native,SOURCE


CODE=r"""
#include "SpaceStreetAudio.h"
#include <cassert>
#include <iostream>
#include <thread>
using namespace StreetAudio;

struct Level
{
    double Left=0.,Right=0.,Energy=0.;
    int Peak=0,Frames=0;
    void Add(const std::int16_t* Data,int Count)
    {
        for (int I=0;I<Count;++I)
        {
            const double L=Data[2*I]/32768., R=Data[2*I+1]/32768.;
            Left+=L*L;
            Right+=R*R;
            Energy+=(L*L+R*R)*.5;
            Peak=std::max({Peak,std::abs(int(Data[2*I])),std::abs(int(Data[2*I+1]))});
        }
        Frames+=Count;
    }
    double Rms() const { return std::sqrt(Energy/std::max(1,Frames)); }
};

Level At(double Pan,bool Wall=false,bool Speaking=false,int Count=1,double Range=3.6)
{
    FMix Feed;
    for (int K=0;K<Count;++K)
    {
        Feed.Cars[K]=Pass(10+K,Range,Pan,8.17,.46,true,Wall,Speaking);
    }
    FMixer Engine;
    std::array<std::int16_t,734> Sound;
    Level Result;
    for (int Frame=0;Frame<Rate*2;Frame+=367)
    {
        assert(Engine.Input.Publish(Feed));
        Engine.Render(Sound.data(),367);
        Result.Add(Sound.data(),367);
    }
    for (int I=0; I<44;++I) { Engine.Render(Sound.data(),367); }
    for (auto Word:Sound) { assert(Word==0); }
    return Result;
}

#include "SpaceStreetVisit.h"

void CrossingDesk()
{
    FNearest Vehicles;
    Vehicles.Offer(7,16.);
    Vehicles.Offer(12,8.);
    auto Kept=Vehicles.Slots(true);
    assert((Kept[0]==Tube && Kept[1]==12) || (Kept[0]==12 && Kept[1]==Tube));
    assert(Carrier(0.,2.,0.,false,0.).Id<0);
    assert(Carrier(2.01,14.,0.,false,0.).Id<0);
    assert(Carrier(5.241,2.,0.,false,0.).Id<0);
    assert(Carrier(.5,2.,-.33,false,0.).Whistle<Carrier(2.87,2.,-.33,false,0.).Whistle);

    std::array<double,3> Rms{};
    for (int Mode=0;Mode<3;++Mode)
    {
        FMixer Engine;
        Level Desk,Left,Right;
        std::array<std::int16_t,2*3000> Samples{};
        int Last=0,Step=0;
        for (int K=0,Frame=0;Frame<6*Rate;++K)
        {
            const int Amount=K%27==13 ? 2800 : 787;
            const double Now=Frame/double(Rate);
            auto Position=StreetVisit::CaseAt(Now);
            const double X=Position.Y-3.415;
            const double Distance=std::hypot(X,Position.Z-1.661);
            FMix Scene;
            Scene.Cars[0]=Carrier(Now,Distance,-X/Distance,Mode==1,Mode==2 ? 1. : 0.);
            assert(Engine.Input.Publish(Scene));
            Engine.Render(Samples.data(),Amount);
            if (Now<5.241) { Desk.Add(Samples.data(),Amount); }
            if (Now<1.211) { Left.Add(Samples.data(),Amount); }
            if (Now>3.687) { Right.Add(Samples.data(),Amount); }
            for (int J=0;J<Amount;++J)
            {
                Step=std::max(Step,std::abs(Samples[2*J]-Last));
                Last=Samples[2*J];
                if (Now>5.607) { assert(Last==0 && Samples[2*J+1]==0); }
            }
            Frame+=Amount;
        }
        Rms[Mode]=Desk.Rms();
        if (Mode==0)
        {
            std::cerr<<"Letter room RMS "<<Desk.Rms()<<" peak "<<Desk.Peak<<" largest sample step "<<Step<<"\n";
            assert(Desk.Rms()>.0017 && Desk.Rms()<.0065 && Desk.Peak<1730 && Step<1470);
            assert(Left.Left>Left.Right*2.7 && Right.Right>Right.Left*2.7);
        }
    }
    assert(Rms[1]<Rms[0]*.35 && Rms[2]<Rms[0]*.26);
}

int main()
{
    CrossingDesk();
    assert(Pass(1,22.,1.,7.,1.,false,false,0.).Id<0);
    assert(Pass(1,4.,1.,0.,1.,false,false,0.).Id<0);
    assert(Pass(1,2.,1.,8.,1.,false,false,0.).Doppler>1.019f);
    assert(Pass(1,2.,1.,8.,-1.,false,false,0.).Doppler<.981f);
    FNearest Crossing;
    Crossing.Offer(5,8.);
    Crossing.Offer(7,21.);
    Crossing.Offer(3,4.);
    Crossing.Offer(2,3.);
    Crossing.Offer(1,22.);
    const auto Initial=Crossing.Slots();
    assert(Initial[0]==2 && Initial[1]==3);
    FNearest Later;
    Later.Previous=Initial;
    Later.Offer(3,2.);
    Later.Offer(5,3.5);
    Later.Offer(2,4.6);
    const auto Kept=Later.Slots();
    assert(Kept==Initial);
    Later.Offer(1,1.);
    const auto Replaced=Later.Slots();
    assert(Replaced[0]==1 && Replaced[1]==3);

    const auto A=At(-1.);
    const auto B=At(1.);
    const auto Both=At(.5,false,false,2,2.);
    const auto Sheltered=At(1.,true);
    const auto Dialogue=At(1.,false,true);
    std::cerr<<"\nStreet audio RMS "<<A.Rms()<<" covered "<<Sheltered.Rms()<<" speech "<<Dialogue.Rms()
             <<" two vehicles "<<Both.Rms()<<" peak "<<Both.Peak<<"\n";
    assert(A.Left>B.Left*8. && B.Right>A.Right*8.);
    assert(std::abs(A.Left-B.Right)<1.e-7);
    assert(A.Rms()>.009 && A.Rms()<.029);
    assert(Both.Rms()>.014 && Both.Rms()<.041 && Both.Peak<9200);
    assert(Sheltered.Rms()<.33*A.Rms() && Dialogue.Rms()<.26*A.Rms());
    assert(At(1.,false,false,1,21.).Rms()<.00067);
    assert(At(1.,false,false,1,22.).Peak==0);
    std::cout<<"ok";
}
"""


THREAD=r"""
#include "SpaceStreetAudio.h"
#include <cassert>
#include <iostream>
#include <thread>
using namespace StreetAudio;

int main()
{
    constexpr int Samples=250000;
    FControl Ring;
    FMix Value;
    for (int N=0;N<15;++N)
    {
        Value.Cars[0].Id=N;
        assert(Ring.Publish(Value));
    }
    assert(!Ring.Publish(Value) && Ring.Read(Value) && Value.Cars[0].Id==14 && !Ring.Read(Value));
    std::thread Game([&]()
    {
        for (int I=0;I<=Samples;++I)
        {
            const auto X=static_cast<float>(I);
            FMix Next;
            for (int K=0;K<Voices;++K)
            {
                Next.Cars[K]={I,X+K,-X-K,X+K*.5f,X-K*.5f,-X,X};
            }
            while (!Ring.Publish(Next)) { std::this_thread::yield(); }
        }
    });
    int Last=-1;
    while (Last<Samples)
    {
        FMix Block;
        if (!Ring.Read(Block)) { std::this_thread::yield(); continue; }
        const int Counter=Block.Cars[0].Id;
        assert(Counter>Last && Counter<=Samples);
        const auto X=static_cast<float>(Counter);
        for (int K=0;K<Voices;++K)
        {
            const auto& Current=Block.Cars[K];
            assert(Current.Id==Counter && Current.Left==X+K && Current.Right==-X-K);
            assert(Current.Speed==X+K*.5f && Current.Doppler==X-K*.5f);
            assert(Current.Brake==-X && Current.Wall==X);
        }
        Last=Counter;
    }
    Game.join();
    std::cout<<"ok";
}
"""


class StreetAudio(unittest.TestCase):
    def test_silent_distant_and_covered(self):
        self.assertEqual(native(CODE,paint=True),"ok")

    def test_game_producer_and_audio_consumer(self):
        self.assertEqual(native(THREAD,paint=True),"ok")

    def test_shutdown_and_device_guards(self):
        body=(SOURCE/"Private/SpaceStreetAudio.cpp").read_text()
        self.assertIn('TEXT("NoSound")',body)
        self.assertIn('TEXT("NoStreetAudio")',body)
        self.assertIn('!World->AllowAudioPlayback()',body)
        self.assertIn('!FApp::CanEverRenderAudio()',body)
        self.assertIn('BindLambda([Buffer=Bus]',body)
        self.assertIn("Audio->Speaker->Stop()",body)
        site=(SOURCE/"Private/SpaceSite.cpp").read_text()
        self.assertIn("if (!bShown && WorkingStreets) { WorkingStreets->Leave(); }",site)
        life=(SOURCE/"Private/SpaceStreetLife.cpp").read_text()
        self.assertIn("FSpaceStreetLife::Leave()\n{\n\tStopAudio();",life)
