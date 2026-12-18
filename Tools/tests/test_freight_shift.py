"""Native dispatch transaction and save identity regression cases."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

PRIVATE = Path(__file__).resolve().parents[2]/"Source/SpaceGame/Private"


class FreightShift(unittest.TestCase):
    def test_freight_runtime(self):
        cxx=os.environ.get("CXX") or shutil.which("clang++") or shutil.which("g++")
        if not cxx:
            self.skipTest("No C++ compiler available")
        with tempfile.TemporaryDirectory() as td:
            test=Path(td)/"shift.cpp"
            test.write_text(SOURCE)
            exe=Path(td)/"shift"
            subprocess.run([cxx,"-std=c++20","-Wall","-Wextra","-Wshadow","-Werror","-I",str(PRIVATE),
                            str(test),"-o",str(exe)],check=True)
            subprocess.run([str(exe)],check=True)


SOURCE=r"""
#include "SpaceFreightShift.h"
#include "SpaceResidentRoster.h"
#include <cassert>
#include <set>

using namespace SpaceFreight;

static void Rotation(int Seed)
{
    FShift s;
    s.FirstOrder=Seed;
    std::set<int> orders;
    int funds=0;
    auto stamp=[&](int Panel)
    {
        const auto Result=s.Use(Panel);
        if (Result==EResult::Paid) { funds+=Fee; }
        return Result;
    };
    for (int load=0;load<12;++load)
    {
        assert(stamp(0)==EResult::Unavailable);
        assert(stamp(-4)==EResult::Unavailable);
        assert(stamp(Clock)==EResult::Started);
        assert(stamp(Clock)==EResult::Manifest);
        const int code=100*s.Cargo(0)+10*s.Cargo(1)+s.Cargo(2);
        assert(orders.insert(code).second==(load<6));
        for (int index=0;index<Ports;++index)
        {
            const int dock=s.Expected();
            assert(stamp((dock+1)%Ports)==EResult::WrongBay);
            assert(s.Sent==index && s.Expected()==dock && s.AlertLeft>0.);
            assert(s.SinceRelease[dock]==Flight);
            assert(stamp(dock)==(index==Ports-1 ? EResult::Paid:EResult::Released));
            assert(s.SinceRelease[dock]==0. && s.AlertLeft==0.);
            assert(stamp(dock)!=(EResult::Paid));
            s.Step(.5,true);
        }
        assert(s.Completed==load+1 && !s.bOnShift && funds==(load+1)*Fee);
        assert(stamp(Clock)==EResult::StandBy);
        assert(stamp(s.Cargo(2))==EResult::StandBy);
        s.Step(Rest-.51,true);
        assert(stamp(Clock)==EResult::StandBy);
        s.Step(.01,true);
        assert(s.Busy()<1.e-9);
        s.Step(.025,true);
    }
    assert(orders.size()==6 && s.Completed==12 && funds==420);
}

static void Interrupt()
{
    for (int done=0;done<=Ports;++done)
    {
        FShift s;
        assert(s.Use(Clock)==EResult::Started);
        for (int i=0;i<done;++i) { s.Use(s.Expected()); }
        const int receipts=done==Ports?1:0;
        assert(s.Completed==receipts);
        // The active pawn or the ship changed, or the pilot was downed.
        s.Step(.016,false);
        assert(!s.bOnShift && !s.Sent && !s.Mistakes && s.RestLeft==0. && s.AlertLeft==0.);
        assert(s.Completed==receipts);
        if (done>0)
        {
            assert(s.Use(Clock)==EResult::StandBy);
            s.Step(Flight,true);
        }
        assert(s.Use(Clock)==EResult::Started);
        assert(s.Sent==0 && s.Completed==receipts);
        assert(s.Use(s.Expected())==EResult::Released);
        assert(s.Completed==receipts);
    }
}

static void SaveIdentities()
{
    using SpaceResidentRoster::FIndices;
    for (int count : {14,32,120,141})
    {
        const int terrace=count==141?7:0;
        for (int added : {0,2,6,7,10})
        {
            FIndices old(count+terrace,terrace,-1);
            FIndices now(count+added+terrace,terrace,count);
            assert(old.Original==count && now.Original==count);
            std::set<int> ids;
            for (int i=0;i<count+added+terrace;++i)
            {
                const int stable=now.Persistent(i);
                assert(ids.insert(stable).second);
                if (i<count) { assert(stable==old.Persistent(i)); }
                else if (i>=count+added) { assert(stable==old.Persistent(i-added)); }
                else { assert(stable>=4000); }
            }
        }
    }
    assert(FIndices(32,0,99).Original==32);
}

int main()
{
    for (int seed=0;seed<6;++seed) { Rotation(seed); }
    Interrupt();
    SaveIdentities();
}
"""


if __name__=="__main__":
    unittest.main()
