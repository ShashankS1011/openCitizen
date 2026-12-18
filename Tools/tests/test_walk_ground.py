"""CPU contracts for the optional continuous-open-field material."""
from pathlib import Path
import os
import shutil
from unittest.mock import patch
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
saved = sys.path[:]
try:
    sys.path[:0] = [str(ROOT / "Tools/unreal"), str(ROOT / "Tools/tests")]
    import install_walk_ground as walk
    from test_arden_noise import living_ground
finally:
    sys.path[:] = saved

class WalkTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = living_ground()
        cls.prior = walk.flight.transform(cls.source, walk.flight.FOOTHILLS)
        cls.control = walk.transform(cls.source, walk.CONTROL)
        cls.open = walk.transform(cls.source, walk.OPEN)

    def test_camera_and_optical_contract(self):
        self.assertNotIn("void Underlay", self.control)
        self.assertIn("void Underlay", self.open)
        for expr in (self.control, self.open):
            self.assertEqual(expr.count("{"), expr.count("}"))
            self.assertEqual(self.prior.count("SURVEY_LAYER("), expr.count("SURVEY_LAYER("))
            self.assertIn("look.Trace(ARH", expr)
            self.assertIn("float3 auxiliary=Texture2DSampleGrad(AUX", expr)
            self.assertIn("tap+=4", expr)
            self.assertIn("float secBlend = 0.;", expr)
            self.assertIn("float blendAxis = w0s / (w0d+w0s);", expr)
            self.assertIn(walk.flight.FIELD_WEIGHT, expr)
            self.assertIn(walk.flight.FLIGHT_RETURN, expr)
            self.assertIn(walk.flight.BLEND, expr)
            self.assertIn(self.prior[self.prior.index("float underTrees = "):], expr)
            self.assertIn(self.prior[self.prior.index("    float desertTalusGate = "):
                                     self.prior.index("[branch] if (ScanProfile.x>.01 && Dist<16800.)")], expr)
            self.assertEqual(self.prior.count("dryRunoff"), expr.count("dryRunoff"))
        self.assertEqual(self.open.count("float sun = dot(faceN,light);"), 2)
        self.assertEqual(self.open.count("horizon=1.-.58*occluded"), 2)
        self.assertIn("dot(span,span)>", self.open)

    def test_refuses_changed_source(self):
        for old in ("float2 Extra = float2(UV1.y, UV2.x);",
                    "float macroNoise = Tone.At(P, 26000.0, 50.0);",
                    "float sun = dot(faceN,light);", "float level=lerp(below,above"):
            self.assertIn(old, self.source)
            with self.assertRaises(ValueError):
                walk.transform(self.source.replace(old, "changed node"))
        with self.assertRaises(ValueError):
            walk.transform(self.source, "_Unexpected")

    def test_installer_checks_live_field_before_touching_destinations(self):
        sg = walk.flight.sg
        def loaded(_, path):
            return None, None, self.source if path == sg.ARDEN else self.prior
        with patch.object(sg, "graph", side_effect=loaded), patch.object(walk.flight, "install") as writer:
            with patch.dict(os.environ, WALK_CONTROL="0"):
                walk.install(None)
                writer.assert_called_once_with(None, (walk.OPEN,), walk.transform)
            with patch.dict(os.environ, WALK_CONTROL="1"):
                walk.install(None)
                writer.assert_called_with(None, (walk.OPEN, walk.CONTROL), walk.transform)
            with patch.object(sg, "graph", return_value=(None, None, self.source)):
                writer.reset_mock()
                with self.assertRaises(RuntimeError):
                    walk.install(None)
                writer.assert_not_called()

    def test_worker_gate(self):
        cxx = shutil.which("clang++") or shutil.which("c++")
        if not cxx:
            self.skipTest("No host C++ compiler")
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder)/"eligibility.cpp"
            out = Path(folder)/"check"
            src.write_text(GATE)
            subprocess.run([cxx, "-std=c++20", "-I"+str(ROOT/"Tools/qa/ground_reference"),
                            str(src), "-o", str(out)], check=True)
            subprocess.run([str(out)], check=True)


GATE = r"""
#include "GroundWalk.h"
#include <cassert>
#include <cmath>
#include <vector>
template<class T> struct Array:std::vector<T>{
    using std::vector<T>::vector;
    int Num() const { return int(this->size()); }
};
struct Vector {
    double X=0,Y=0,Z=0;
    double Dot(Vector b) const { return X*b.X+Y*b.Y+Z*b.Z; }
    double SizeSquared() const { return Dot(*this); }
};
struct Color { float R=0,G=0,B=0,A=1; };
struct Patch {
    Array<Vector> Vertices{Vector(),Vector(),Vector()};
    Array<Vector> UV1=Vertices,UV2=Vertices;
    Array<Color> Weights{Color(),Color(),Color()};
    int DeferredTexels=0,DetailSize=2;
    bool bMapsOnly=false;
    Vector OriginCm{0,0,64000000.},DetailUp{0,0,1},DetailEast{1,0,0},DetailNorth{0,1,0};
    Array<Array<unsigned char>> DetailMips{
        {0,128,128,0,0,128,128,0,0,128,128,0,0,128,128,0},{0,128,128,0}};
};
int main() {
    Patch p;
    auto test=[&](){ return ground_walk::eligible(p,ground_inland::classify(p)); };
    assert(test());
    p.UV1[2].Y=.3779; assert(test());
    p.UV1[2].Y=.378; assert(!test()); p.UV1[2].Y=0.;
    p.UV2[2].X=.001; assert(!test()); p.UV2[2].X=0.;
    p.Weights[1].R=.001f; assert(!test()); p.Weights[1].R=0;
    p.Weights[1].A=.96f; assert(!test()); p.Weights[1].A=1;
    p.UV1.pop_back(); assert(!test()); p.UV1.emplace_back();
    p.bMapsOnly=true; assert(!test()); p.bMapsOnly=false;
    p.DeferredTexels=1; assert(!test()); p.DeferredTexels=0;
    for (auto& mip:p.DetailMips) {
        mip[0]=1; assert(!test()); mip[0]=0;
        mip[3]=1; assert(!test()); mip[3]=0;
        mip[1]=150; assert(!test()); mip[1]=128;
    }
    p.DetailUp={.5,0,std::sqrt(.75)};
    p.OriginCm={32000000.,0,64000000.*p.DetailUp.Z};
    p.DetailEast={p.DetailUp.Z,0,-.5};
    assert(test());
    p.DetailMips.back()[2]=149;
    assert(ground_inland::classify(p)==ground_inland::Kind::Lowland);
    assert(!test());
    p.DetailMips.back()[2]=107; assert(test());
    p.DetailUp={-1.,0,0};p.OriginCm={-64000000.,0,0};p.DetailEast={0,0,1};
    assert(test());
    p.DetailMips.pop_back(); assert(!test());
    return 0;
}
"""
if __name__ == "__main__":
    unittest.main()
