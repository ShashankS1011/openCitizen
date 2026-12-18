"""Listen to a real route in both directions with the normal drive synth."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]/"Source/SpaceGame"


class SkylarkAcoustics(unittest.TestCase):
    def test_cabin_pressure_and_headroom(self):
        cxx=os.environ.get("CXX") or shutil.which("clang++") or shutil.which("g++")
        if not cxx:
            self.skipTest("No C++ compiler available")
        with tempfile.TemporaryDirectory() as td:
            test=Path(td)/"ear.cpp"
            test.write_text(SOURCE)
            exe=Path(td)/"ear"
            subprocess.run([cxx,"-std=c++20","-Wall","-Wextra","-Wshadow","-Werror","-O2",
                            "-I",str(ROOT/"Private"),"-I",str(ROOT/"Public"),str(test),
                            str(ROOT/"Private"/"SpaceFlightSound.cpp"),"-o",str(exe)],check=True)
            subprocess.run([str(exe)],check=True)


SOURCE=r"""
#include "SpaceShuttleAcoustics.h"
#include "SpaceShuttleWorkshop.h"
#include <array>
#include <cassert>
#include <cstdio>

namespace
{
    using namespace Starling;
    using namespace spaceflight::sound;
    struct Monitor
    {
        int Peak=0;
        int Count=0;
        double Squares=0.;
        double Sum=0.;
        void Add(int Value)
        {
            Peak=std::max(Peak,std::abs(Value));
            Sum+=Value;
            Squares+=Value*Value;
            ++Count;
        }
        double Rms() const { return std::sqrt(Squares/Count)/32768.; }
    };

    void workshop(ESound Mode)
    {
        Workshop Full,Ducked;
        std::array<int16_t,2048> A{},B{};
        Monitor Heard,Speech,Left,Right,Quiet;
        Mix Scene;
        Scene.Gain=.9f;
        Scene.Pan=-.97f;
        for(int Block=0;Block<360;++Block)
        {
            Scene.Voice=0.f;
            Full.Render(Mode,Scene,A.data(),1024);
            Scene.Voice=1.f;
            Ducked.Render(Mode,Scene,B.data(),1024);
            for(unsigned int I=0;I<A.size();++I)
            {
                Heard.Add(A[I]);
                Speech.Add(B[I]);
                if(I%2) { Right.Add(A[I]); } else { Left.Add(A[I]); }
            }
        }
        Scene.Gain=0.f;
        for(int Block=0;Block<32;++Block) Full.Render(Mode,Scene,A.data(),1024);
        for(int Value:A) Quiet.Add(Value);
        std::printf("Shop %s RMS %.4f peak %d dialogue %.4f\n",Mode==ESound::Press ? "press" : "loft",
                    Heard.Rms(),Heard.Peak,Speech.Rms());
        std::fflush(stdout);
        assert(Heard.Peak<22000 && Heard.Rms()>.005 && Heard.Rms()<.065);
        assert(Left.Rms()>2.47*Right.Rms() && Right.Rms()>.001);
        assert(Speech.Rms()<Heard.Rms()*.25);
        assert(Quiet.Peak==0);
    }

    void capture(bool ToStation)
    {
        constexpr double Radius=640000.;
        const V Q{0.,0.,1.}, East{1.,0.,0.}, North{0.,1.,0.};
        const V N=(Q+East*.20+North*.12).Unit();
        const Frame Station{N*(Radius+299991.36), N.Cross(East).Unit(),N};
        const Frame Bay{Q*(Radius+18.672),North,Q};
        constexpr int Rate=40;
        constexpr double Dt=1./Rate;
        Service Ride;
        Ride.Rest(ToStation ? 1 : 0);
        assert(CabinMix(Ride,{}).Gain==0.f);
        assert(Ride.Enter(Ride.Port));
        auto Last=ToStation ? Bay.Origin : Station.Origin;
        Monitor Gate,Above,Glass,Vents,All;
        Synth Voice;
        std::array<int16_t,2*(SampleRate/Rate)> Samples{};
        float MaxFlow=0.f,MaxGear=0.f;
        for (int i=0; i<Rate*92 && !Ride.Waiting(); ++i)
        {
            Ride.Advance(Dt,true,true);
            if (Ride.Waiting()) { break; }
            const double Seconds=Ride.Travelling() ? Ride.Time : Ride.Stage==ERun::Open ? Duration : 0.;
            const auto P=Course(Station,Bay,Seconds,ToStation);
            const auto Speed=(P.Cabin.Origin-Last).Length()/Dt;
            const auto H=P.Cabin.Origin.Length()-Radius;
            Last=P.Cabin.Origin;
            const auto Mix=CabinMix(Ride,{Speed,H,P.Shield,P.Lift,.21,0.});
            assert(Mix.Cabin==1.f && Mix.Room==1.f && Mix.Warning==Caution::Clear);
            assert(Mix.AlarmVolume==0.f && Mix.Warp==0.f && Mix.Door.Pan>0.f);
            if(H>65000.) { assert(Mix.Pressure==0.f && Mix.Sheath==0.f); }
            MaxFlow=std::max(MaxFlow,Mix.Pressure);
            MaxGear=std::max(MaxGear,Mix.Shutters);
            Voice.Render(Mix,Samples.data(),SampleRate/Rate);
            for(int s : Samples)
            {
                All.Add(s);
                if(Mix.Door.Gain>.3f) { Gate.Add(s); }
                if(H>196000. && Speed>3000.) { Above.Add(s); }
                if(Mix.Pressure>.72f && Mix.Sheath>.36f) { Glass.Add(s); }
                if(Ride.Stage==ERun::Seating) { Vents.Add(s); }
            }
        }
        std::printf("To %s, RMS %.3f peak %d, door %.3f orbit %.3f shield %.3f quiet %.3f\n",
            ToStation ? "Highport" : "Meridian",All.Rms(),All.Peak,Gate.Rms(),Above.Rms(),Glass.Rms(),Vents.Rms());
        std::fflush(stdout);
        assert(Ride.Trips==1 && Ride.Waiting() && CabinMix(Ride,{}).Gain==0.f);
        assert(MaxFlow>.9f && MaxGear>.25f);
        assert(Gate.Count>10000 && Above.Count>10000 && Glass.Count>10000 && Vents.Count>10000);
        assert(All.Peak<26500 && All.Rms()<.19 && std::abs(All.Sum/All.Count)<13.);
        assert(Above.Rms()>.004 && Gate.Rms()>.001);
        assert(Glass.Rms()>Above.Rms()*1.07);
        assert(Vents.Rms()<Above.Rms()*.52);
    }
}
int main() { capture(false); capture(true); workshop(ESound::Press); workshop(ESound::Loft); }
"""
