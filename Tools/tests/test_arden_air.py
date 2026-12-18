"""CPU tests for optional Air27. GPU comparisons also require the real shots."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
saved = sys.path[:]
try:
    sys.path[:0] = [str(ROOT / "Tools/unreal"), str(ROOT / "Tools/tests")]
    import install_air_ground as air
    from test_arden_noise import living_ground
finally:
    sys.path[:] = saved


class AirTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = living_ground()
        cls.treatments = {name: air.transform(cls.source, name) for name in air.MODES}

    def test_boundaries(self):
        fold = lambda s: air.fold(s, 22000., 48900.)
        self.assertEqual(fold("smoothstep(.0,22000.,Dist)"), "1.")
        self.assertEqual(fold("smoothstep(48900.,1.e6,Dist)"), "0.")
        for text in ("smoothstep(22000.,23000.,Dist)", "smoothstep(8500.,32000.,Dist*.01)",
                     "smoothstep(200.,100.,Dist)", "smoothstep(1.,2.,UV2.y)",
                     "Dist>=22000.", "Dist>22000.", "Dist<48900.", "Dist<100.*limit", "aDist<2"):
            self.assertEqual(fold(text), text)
        self.assertEqual(fold("if (Dist < 22000.)"), "if ((1.<0.))")
        self.assertEqual(fold("if (Dist<2.e5)"), "if ((1.>0.))")
        with self.assertRaises(ValueError):
            air.fold("", 10., 5.)

    def test_preserves_live_layers(self):
        for name, source in self.treatments.items():
            self.assertTrue(source.startswith(air.flight.TAG + name[1:] + " from "))
            self.assertEqual(source.count("{"), source.count("}"))
            self.assertIn("float pixelMetres = min", source)
            self.assertIn("CanopyStrength==0.", source)
            self.assertIn("float3(100000.,0.,100000.)", source)
            self.assertIn("float3 pDx = ddx(patchM);", source)
            self.assertIn("fieldSpecular", source)
            self.assertIn("ROCK_PAIR(173.,667.", source)
            self.assertIn("grains=Texture2DSampleGrad(TRockA", source)
            self.assertIn("float puddle=smoothstep", source)
            self.assertNotIn("CanopyStrength * grassOnly", source)
        blend, field, near = (self.treatments[k] for k in air.MODES)
        self.assertIn(air.flight.BLEND, blend)
        self.assertIn(air.flight.FLIGHT_RETURN, blend)
        self.assertIn("float rockShare = smoothstep", blend)
        for source in (blend, field):
            self.assertIn("Dist>=22000.", source)
            self.assertIn(air.flight.START, source)
        for source in (near, field):
            self.assertIn("fieldFade>=1.", source)
            self.assertNotIn(air.flight.FULL, source)
        self.assertIn("Dist<=48900.", near)
        self.assertIn("survey = 0.;", near)
        self.assertIn("Texture2DSampleGrad(TLooseN", near)
        self.assertIn("Texture2DSampleGrad(TBiomeSurfN", near)

    def test_invalid_node_or_suffix(self):
        for marker in ("float resolveField = CanopyStrength *", "float nearTrace = 1.-smoothstep"):
            self.assertIn(marker, self.source)
            with self.assertRaises(ValueError):
                air.transform(self.source.replace(marker, "unknown"), air.BLEND)
        with self.assertRaises(ValueError):
            air.transform(self.source, "_FieldLow24")

    def test_stale_assets_rejected(self):
        f = air.flight
        index = {f.sg.ARDEN: self.source}
        for k in (f.FOOTHILLS, f.INTERIOR):
            index[f.sg.ARDEN + k] = f.transform(self.source, k)
        with patch.object(f.sg, "graph", side_effect=lambda _, path: (None, None, index[path])), \
                patch.object(f, "install") as writer:
            air.install(None)
            writer.assert_called_once_with(None, air.MODES, air.transform)
            for k in (f.FOOTHILLS, f.INTERIOR):
                writer.reset_mock()
                with patch.dict(index, {f.sg.ARDEN + k: "stale"}):
                    with self.assertRaises(RuntimeError):
                        air.install(None)
                writer.assert_not_called()

    def test_classifier(self):
        cxx = shutil.which("clang++") or shutil.which("c++")
        if not cxx:
            self.skipTest("No host C++ compiler")
        with tempfile.TemporaryDirectory() as folder:
            cpp = Path(folder) / "air.cpp"
            exe = cpp.with_suffix("")
            cpp.write_text(CPP)
            subprocess.run([cxx, "-std=c++20", "-I" + str(ROOT / "Tools/qa/ground_reference"),
                            str(cpp), "-o", str(exe)], check=True)
            subprocess.run([str(exe)], check=True)


CPP = r"""
#include <cassert>
#include <vector>
#include "GroundAir.h"

struct Vector {
    double X=0,Y=0,Z=0;
    double Dot(Vector b) const { return X*b.X+Y*b.Y+Z*b.Z; }
    double SizeSquared() const { return Dot(*this); }
    Vector operator-(Vector b) const { return {X-b.X,Y-b.Y,Z-b.Z}; }
    Vector operator*(double k) const { return {X*k,Y*k,Z*k}; }
    Vector operator/(double k) const { return {X/k,Y/k,Z/k}; }
};
template<class T> struct Table:std::vector<T>{ int Num()const{return this->size();} };
struct Weight { double A=1.; };
struct Patch {
    Vector OriginCm;
    Table<Vector> Vertices,UV1;
    Table<Weight> Weights;
    bool bMapsOnly=false;
    int DeferredTexels=0;
};
int main(){
    using namespace ground_air;
    using K=ground_inland::Kind;
    for(auto bad:{"","3","38","38x","385+","382++385","382+386","381","384+383","385+385","385+344"})
        assert(ceiling(bad)==0.);
    assert(ceiling("382+383+384+385")==345.);
    assert(ceiling(L"383+384")==101.);
    assert(ceiling("382")==1.72);
    assert(ceiling("385")==345.);
    const Vector eye{0.,0.,64000000.};
    Patch p;
    p.Vertices.resize(4);p.Weights.resize(4);p.UV1.resize(4);
    p.OriginCm=eye;
    auto test=[&](K kind=K::Lowland,double rise=0.,bool field=true){return choose(p,kind,eye,rise,field);};
    assert(test()==Choice::Parent);
    p.OriginCm.X=7200.;assert(test()==Choice::NearField);
    p.Vertices[3].Z=-.25;assert(test()==Choice::Parent);
    p.OriginCm.X=9200.;assert(test()==Choice::NearField);
    assert(test(K::Lowland,0.,false)==Choice::Parent);
    assert(test(K::General)==Choice::Parent);
    p.OriginCm.X=22500.;assert(test()==Choice::NearField);
    p.OriginCm.X=22501.;assert(test()==Choice::Field);
    assert(test(K::Inland)==Choice::Blend);
    p.Weights[1].A=.979; assert(test()==Choice::Blend); p.Weights[1].A=1.;
    p.UV1[3].Y=.491; assert(test()==Choice::Blend); p.UV1[3].Y=0.;
    p.bMapsOnly=true; assert(test()==Choice::Parent); p.bMapsOnly=false;
    p.DeferredTexels=1; assert(test()==Choice::Parent); p.DeferredTexels=0;
    p.OriginCm={0.,0.,eye.Z+24000.};
    assert(test()==Choice::Field);
    assert(test(K::Lowland,25000.)==Choice::Parent);
    p.OriginCm={0.,0.,eye.Z-19300.};
    assert(test()==Choice::NearField);
    assert(test(K::Lowland,34400.)==Choice::Parent);
    p.UV1.pop_back(); assert(test()==Choice::Parent);
}
"""
if __name__ == "__main__":
    unittest.main()
