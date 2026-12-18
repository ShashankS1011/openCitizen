"""Native time trial, interruptions, the earned serving and optional save overlays."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

PRIVATE=Path(__file__).resolve().parents[2]/"Source/SpaceGame/Private"


class SaffronClock(unittest.TestCase):
    def test_native_service_clock(self):
        cxx=os.environ.get("CXX") or shutil.which("clang++") or shutil.which("g++")
        if not cxx:
            self.skipTest("No C++ compiler available")
        with tempfile.TemporaryDirectory() as td:
            test=Path(td)/"saffron.cpp"
            test.write_text(SOURCE)
            exe=Path(td)/"saffron"
            subprocess.run([cxx,"-std=c++20","-Wall","-Wextra","-Wshadow","-Werror",
                            "-I",str(PRIVATE),"-I",str(PRIVATE.parent/"Public"),str(test),"-o",str(exe)],check=True)
            subprocess.run([str(exe)],check=True)


SOURCE=r"""
#include "SpaceSaffronClock.h"
#include "SpaceResidentRoster.h"
#include "SpaceRefreshment.h"
#include <cassert>
#include <set>

using namespace SpaceSaffron;
constexpr FFoot Station{-381.9522,729.7303,19.266};
constexpr FFoot Steps{Landing,732.412,19.71};
constexpr FFoot Track{Landing,758.38,26.44};
constexpr FFoot Mat{-351.305,782.622,23.67};

static void AtSpeed(double Elapsed)
{
    FClock Clock;
    const double Start=4000.;
    Clock.Start(Start,Station);
    assert(Clock.State==EStep::Lower);
    for (int i=0;i<480;++i) { Clock.Step(Start,Station,true); }
    assert(Clock.Elapsed==0. && Clock.Active()); // unpaused world clock unchanged
    Clock.Step(Start+6.,Steps,true);
    assert(Clock.State==EStep::Upper);
    Clock.Step(Start+13.,Track,true);
    assert(Clock.State==EStep::Sprint);
    Clock.Step(Start+Elapsed,Mat,true);
    assert(!Clock.Active());
    if (Elapsed>Limit)
    {
        assert(Clock.State==EStep::Late && !Clock.Collect());
        return;
    }
    assert(Clock.State==EStep::Finished);
    const auto Done=Clock.Elapsed;
    Clock.Step(Start+82.,Mat,true); // plenty of time to face the reader
    assert(Clock.State==EStep::Finished && Clock.Elapsed==Done);
    SpaceRefreshment::FPortion Cup;
    assert(Cup.Receive(SpaceRefreshment::EDrink::Spice));
    assert(Clock.Collect());
    assert(!Clock.Collect() && Clock.State==EStep::Collected);
    for(int i=2;i>=0;--i)
    {
        assert(!Cup.CanReceive() && Cup.Sip());
        assert(Cup.Tick(1.25f) && Cup.Remaining==i);
        assert(!Cup.Tick(1.19f));
    }
    assert(Cup.CanReceive() && !Clock.Collect());
}

static void Interrupt()
{
    FClock Clock;
    Clock.Start(10.,Station);
    Clock.Step(13.,Track,true);
    Clock.Step(20.,Mat,true);
    assert(Clock.State==EStep::Lower && !Clock.Collect());
    Clock.Step(25.,Steps,true);
    Clock.Step(27.,{Landing,758.7,19.96},true); // underneath
    Clock.Step(32.,Mat,true);
    assert(Clock.State==EStep::Upper);
    Clock.Step(35.,Track,true);
    Clock.Step(39.,{-351.,782.8,26.44},true);
    assert(Clock.State==EStep::Sprint);
    Clock.Step(39.02,Station,true); // instant relocation within district
    assert(Clock.State==EStep::Ready);
    for(int step=1;step<5;++step)
    {
        Clock.Start(10.,Station);
        if(step>=2) { Clock.Step(15.,Steps,true); }
        if(step>=3) { Clock.Step(20.,Track,true); }
        if(step>=4) { Clock.Step(26.,Mat,true); }
        for(int k=0;k<5;++k)
        {
            FClock Other=Clock;
            switch(k)
            {
                case 0: Other.Step(27.,Other.Previous,false); break; // death, changed ship or rider
                case 1: Other.Step(27.,{-400.,721.,20.},true); break; // district boundary
                case 2: Other.Step(9.,Other.Previous,true); break; // world clock replaced
                case 3: Other.Step(Other.PreviousTime+.01,{-334.,760.,22.},true); break;
                case 4: Other.Reset(); break;
            }
            assert(Other.State==EStep::Ready && !Other.Collect());
        }
    }
}

static void Residents()
{
    using SpaceResidentRoster::FIndices;
    for(int terrace : {0,7})
    for(int ships : {0,21})
    for(int guests : {0,23,36})
    {
        const int Start=149+ships;
        const int Total=Start+guests+terrace;
        FIndices Prior(Start+terrace,terrace,141);
        FIndices Current(Total,terrace,141,guests);
        assert(Current.Original==Prior.Original && Current.Original==141);
        std::set<int> Seen;
        for(int i=0;i<Total;++i)
        {
            int Key=Current.Persistent(i);
            assert(Seen.insert(Key).second);
            if(i<Start) { assert(Key==Prior.Persistent(i)); }
            else if(i>=Start+guests) { assert(Key==Prior.Persistent(i-guests)); }
            else { assert(Key==6000+i-Start); }
        }
    }
}

int main()
{
    AtSpeed(21.75);
    AtSpeed(Limit);
    AtSpeed(Limit+.05);
    Interrupt();
    Residents();
}
"""


if __name__=="__main__":
    unittest.main()
