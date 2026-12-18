"""Guard the inland shader generator and the worker's conservative eligibility rules."""
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ROOT / "Tools/qa/ground_reference"
saved_path = sys.path[:]
try:
    sys.path[:0] = [str(ROOT / "Tools/unreal"), str(ROOT / "Tools/tests")]
    import install_arden_inland as inland
    import install_arden_noise as page
    from test_arden_noise import living_ground
finally:
    sys.path[:] = saved_path


class ArdenInterior(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = living_ground()

    def test_compose_in_all_three_families(self):
        for parent in (self.base, *page.compile_pair(self.base).values()):
            for mode in (inland.INLAND, inland.LOWLAND):
                code = inland.transform(parent, mode)
                self.assertEqual(code, inland.transform(parent, mode))
                self.assertEqual(code.count("TGroundNoise"), parent.count("TGroundNoise"))
                self.assertEqual(code.count("Texture2DSample"), parent.count("Texture2DSample"))
                self.assertIn("float riverBankMask = 0.;", code)
                self.assertIn("bool needSand = false;", code)
                self.assertIn("float wetMineral = 0.;", code)
                self.assertEqual("float wRock = 0.;" in code, mode == inland.LOWLAND)
                self.assertIn("float rawForestFrac = min(W.r / under, 1.0);", code)
                self.assertIn("float3 eScreeTex = cRock;", code)
                self.assertIn("float3 eScreeNorm = nRock;", code)
                self.assertIn("if (eFlowW > 0.004 && eFlow <= .14)", code)
                self.assertIn("if (wearNearFade > 0. && upDot > .42)", code)
                self.assertIn("float secBlend = (Dist < 5000.0", code)
                self.assertEqual(code.count("{"), code.count("}"))
                with self.assertRaises(ValueError):
                    inland.transform(code, mode)

    def test_fail_closed_on_source_drift(self):
        for key in ("2.23,bankHeightM", "0.018, 0.13, slopeVal", "rawSandFrac = min", "0.14, 0.62, eFlow",
                    "float wSnow", "float strataBand", "float lichenMask", "float wetMineral"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                inland.transform(self.base.replace(key, "changed"), inland.LOWLAND)

    def test_boundary_margins(self):
        # Include a full byte per channel of filtering error and the
        # maximum allowed angular error between patch origin and basis.
        delta = math.asin((21 + math.sqrt(2)) / 127) + math.asin(.01) + .0001
        self.assertLess(1. - math.cos(delta), .0176)
        self.assertGreater((math.floor(.966 * 255) - 1 - 128) * .02, 2.23)

    def test_classifier(self):
        compiler = shutil.which("clang++") or shutil.which("c++")
        if not compiler:
            self.skipTest("C++ compiler unavailable")
        with tempfile.TemporaryDirectory() as temp:
            src, target = Path(temp) / "classify.cpp", Path(temp) / "classify"
            src.write_text(FIXTURE)
            subprocess.run([compiler, "-std=c++20", "-Wall", "-Wextra", "-Werror",
                            "-I", str(PRIVATE), str(src), "-o", str(target)], check=True)
            subprocess.run([str(target)], check=True)


FIXTURE = r"""
#include <vector>
#include <cassert>
#include <utility>
#include "GroundInland.h"
#include <chrono>
#include <cassert>
struct V3 {
    double x=0,y=0,z=0;
    double SizeSquared()const{return x*x+y*y+z*z;}
    double Dot(V3 b)const{return x*b.x+y*b.y+z*b.z;}
};
struct UV {double X=0;};
struct Color {float R=0,B=0,A=1;};
template<class T> struct TArray: std::vector<T>{
    int Num()const{return int(this->size());}
    void Add(T&& v){this->push_back(std::move(v));}
    T& AddDefaulted_GetRef(){return this->emplace_back();}
    void SetNumUninitialized(int n){this->resize(n);}
    T& Last(){return this->back();}
};
struct FPlanetPatch {
    TArray<Color> Weights;
    TArray<V3> Vertices;
    TArray<UV> UV2;
    V3 OriginCm{0,0,64000000.0};
    V3 DetailEast{},DetailNorth{},DetailUp{0,0,1};
    int DeferredTexels=0,DetailSize=0;
    bool bMapsOnly=false;
    TArray<TArray<unsigned char>> DetailMips;
};
static void testGates(){
    FPlanetPatch a;
    using namespace ground_inland;
    assert(classify(a)==Kind::General);
    a.Weights.resize(4);a.Vertices.resize(4);a.UV2.resize(4);a.DetailSize=2;
    a.DetailMips.resize(2);
    for(int mip=0;mip<2;++mip){
        for(int i=0;i<(mip?1:4);++i)for(unsigned char b:{0,128,149,0})a.DetailMips[mip].push_back(b);
    }
    auto is=[&](Kind expected){assert(classify(a)==expected);};
    is(Kind::Lowland);
    a.DeferredTexels=128;is(Kind::General);a.DeferredTexels=0;
    a.bMapsOnly=true;is(Kind::General);a.bMapsOnly=false;
    a.Weights.back().B=.00001f;is(Kind::General);a.Weights.back().B=0;
    a.Weights.back().A=.9659f;is(Kind::General);a.Weights.back().A=.966f;is(Kind::Lowland);
    a.Weights.back().R=.991f;is(Kind::Lowland);
    a.UV2.back().X=.982;is(Kind::Lowland);
    a.Vertices.back().x=640001.;is(Kind::Inland);a.Vertices.back().x=0.;
    for(auto& mip:a.DetailMips)for(int i=0;i<4;i++){
        const auto prev=mip[i];mip[i]++;is(Kind::Inland);mip[i]=prev;
    }
    is(Kind::Lowland);a.DetailMips.pop_back();is(Kind::Inland);
}
int main() { testGates(); }
"""


if __name__ == "__main__":
    unittest.main()
