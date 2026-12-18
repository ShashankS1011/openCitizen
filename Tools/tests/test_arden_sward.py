"""Offline contract for the Arden flight and foot grass materials."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
saved=sys.path[:]
try:
    sys.path[:0]=[str(ROOT/"Tools/unreal"),str(ROOT/"Tools/tests")]
    import install_sward as s
    import install_sward_close as close
    from test_arden_noise import living_ground
finally:
    sys.path[:]=saved


class SwardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source=living_ground()
        cls.materials={name:s.transform(cls.source,name) for name in s.FAMILY}

    def test_live_material_blends_the_full_scan_directly_into_the_survey(self):
        code=s.transform(self.source)
        self.assertIn("Sward41 from ",code)
        self.assertIn(s.flight.START,code)
        self.assertIn("smoothstep(.115,.28,pixelMetres)",code)
        self.assertIn("look.Trace(ARH",code)
        self.assertIn("lerp(color, terrainFar, survey)",code)
        self.assertEqual(code.count(s.TRANSFER),1)
        self.assertEqual(code.count("Normal=normalize(lerp(Normal,bladeNormal,canopyBlend))"),2)
        for obsolete in ("fieldFade","fieldColor","fieldNormal","fieldAO"):
            self.assertNotIn(obsolete,code)

    def test_historical_ground_family_keeps_every_scan_and_the_same_fade(self):
        for target,text in self.materials.items():
            with self.subTest(material=target):
                self.assertEqual(text.count("{"),text.count("}"))
                self.assertEqual(text.count("float swardFall"),1)
                self.assertEqual(text.count("Normal=normalize(lerp(Normal,bladeNormal,canopyBlend))"),3)
                self.assertIn(s.flight.FIELD_WEIGHT,text)
                self.assertIn("look.Trace(ARH",text)
                self.assertIn("float3 auxiliary=Texture2DSampleGrad(AUX",text)
                self.assertIn("TCanopyMeadow",text)
                self.assertIn("TCanopyPasture",text)
                self.assertIn("leafOptics.x",text)
                self.assertIn("swardAmount>.00001 && UV0.x>.00001",text)
                self.assertIn("MeadowView.x>2.5 ? 1. : swardFall",text)
                self.assertIn("swardFall = smoothstep(76.+50.*overhead,158.+66.*overhead,swardRange)",text)
                self.assertNotIn("SWARD_METRES",text)

    def test_close_shader_uses_parent_scan_and_legal_fades(self):
        parent=self.materials[close.SOURCE]
        for suffix in close.BOUNDS:
            text=close.transform(self.source,suffix)
            with self.subTest(suffix=suffix):
                self.assertIn(sha256(parent.encode()).hexdigest(),text)
                self.assertEqual(text.count("{"),text.count("}"))
                self.assertNotIn("SWARD_TRANSFER",text)
                self.assertEqual(s.TRANSFER in text,suffix==close.RISE)
                self.assertEqual("float tipFootprint=" in text,suffix==close.RISE)
                self.assertIn("Texture2DSampleGrad(TGrassD",text)
        # The lower bound of the transfer is 38 m even at half focal scale.
        self.assertLess(max(close.BOUNDS[s][1] for s in (close.STEP,close.FOOT)),3800.)
        with self.assertRaises(ValueError):
            close.transform(self.source,close.SOURCE)

    def test_filter_has_fixed_world_axes_and_wraps(self):
        import math
        for material in self.materials.values():
            self.assertIn("float2 weightsTips=normalize(float2(1.-wSector,wSector))",material)
            self.assertIn("float((adjacent+choice)&63)",material)
            self.assertIn("upright.Set(UV0d.xy,planeD,braid)",material)
            self.assertIn("mul(braid,g0xd)",material)
            self.assertIn("mul(braid,g0yd)",material)
            self.assertNotIn("Parameters.SvPosition",s.TRANSFER)
        # Both adjacent sectors should give the same footprint at the
        # shared axis. Test the wrap behind and in front of the viewer.
        def projection(index):
            angle=math.atan2(math.sin(index*math.pi/32),math.cos(index*math.pi/32))
            k=angle*32/math.pi
            v=k-math.floor(k)
            return {i%64:w/math.hypot(1-v,v) for i,w in
                    ((math.floor(k),1-v),(math.floor(k)+1,v)) if w>.00001}
        for i in range(-64,65):
            self.assertAlmostEqual(projection(i-.000001)[i%64],projection(i+.000001)[i%64])
            self.assertAlmostEqual(sum(w*w for w in projection(i+.3).values()),1.)

    def test_group_response_is_repeatable_and_leaves_individual_plants_alone(self):
        from types import SimpleNamespace
        class Node:
            def __init__(self,source):
                self.code=source
                self.output_type=3
            def get_editor_property(self,k):
                return getattr(self,k)
            def set_editor_property(self,k,v):
                setattr(self,k,v)
        class Interpolator: pass
        ue=SimpleNamespace(MaterialExpressionCustom=Node,MaterialExpressionVertexInterpolator=Interpolator,
                           CustomMaterialOutputType=SimpleNamespace(CMOT_FLOAT4=4))
        leaf=Node(s.growth.LEAF_CODE)
        stem=Node(s.growth.STEM_CODE)
        carry=Interpolator()
        graph={leaf:[Node("sample"),carry],carry:[stem]}
        maps=SimpleNamespace(property_input=lambda *_:leaf,linked=lambda u,m,n:graph[n])
        self.assertTrue(s.group_response(ue,maps,None))
        self.assertEqual(stem.output_type,4)
        self.assertIn("GetInstanceToWorldDF",stem.code)
        self.assertIn("saturate(Life.w)",leaf.code)
        self.assertFalse(s.group_response(ue,maps,None))
        self.assertNotIn("Life.w",s.growth.LEAF_CODE+s.CARD_LEAF)
        leaf.code="unrecognized shader"
        with self.assertRaises(ValueError):
            s.group_response(ue,maps,None)
        self.assertEqual(leaf.code,"unrecognized shader")
        graph[leaf].append(carry)
        with self.assertRaises(ValueError):
            s.group_response(ue,maps,None)

    def test_synchronised_projection_and_shape(self):
        prefix="float swardFall = smoothstep(76.+50.*overhead,158.+66.*overhead,swardRange);"
        for part in (s.VISIBILITY,s.GROUP_WPO,s.TRANSFER):
            self.assertIn(prefix,part)
            self.assertLess(part.index("float mu"),part.index("float overhead = smoothstep(.30,.64,mu)"))
            self.assertLess(part.index("float overhead"),part.index(prefix))
            self.assertIn("ViewSizeAndInvSize.x",part)
            self.assertIn("ViewToClip[0][0]",part)
        for part in (s.VISIBILITY,s.TRANSFER):
            self.assertIn("smoothstep(.042,.16,mu)",part)
            self.assertIn("smoothstep(159.,248.,swardRange)",part)
        self.assertIn(s.CARD_PLANE,s.FACE)
        self.assertIn(s.CARD_PLANE,s.COORDINATES)
        self.assertIn("Pivot-z",s.FACE)
        self.assertIn("coverage>noise",s.MASK)
        self.assertEqual(s.MASK.count("Texture2DSampleLevel"),1)
        self.assertIn("PlantsSampler",s.MASK)
        self.assertIn("PlantsSampler",s.CARD_LEAF)
        self.assertNotIn("$",s.CARD_LEAF)
        self.assertIn(s.growth.LEAF_CODE,s.CARD_LEAF)
        self.assertNotIn("AtmosphereLightDirection",s.CARD_LEAF)
        self.assertIn("return normalize(GetInstanceToWorldDF",s.ORIENTATION)

    def test_card_energy_follows_the_planted_group(self):
        self.assertIn("Calibration.y",s.MASK)
        self.assertIn("Chlorophyll*=Calibration.x;",s.CARD_LEAF)
        self.assertIn("slopes.xy*seed*Calibration.z",s.CARD_LEAF)
        self.assertIn("uint(Visibility.z*16777216.)",s.CARD_LEAF)
        self.assertIn("floor(Atlas.xy*",s.CARD_LEAF)
        self.assertIn("swardFall*horizonCards,Traits.y",s.VISIBILITY)
        self.assertNotIn("StateFrameIndex",s.CARD_LEAF)
        self.assertNotIn("SvPosition",s.CARD_LEAF)
        self.assertEqual(s.CARD_LEAF.count("Texture2DSampleLevel"),2)
        self.assertIn("if (mu>=.161) return -before",s.FACE)
        stream=ROOT/"Source/SpaceGame/Private"
        self.assertIn("CardCutoff=.166",(stream/"PlanetFieldCardVisibility.h").read_text())
        self.assertIn('TEXT("CardOptics")',(stream/"PlanetFieldStream.cpp").read_text())

    def test_refuse_edited_key_and_base(self):
        with self.assertRaises(ValueError):
            s.transform(self.source,"_Other")
        with self.assertRaises(ValueError):
            s.transform(self.source.replace("float diagram = 0.;",""),"_Sward27")

    def test_unboxed_colour_and_linear_channels(self):
        source=ROOT/"SourceAssets/generated/arden_cards27"
        m=json.loads((source/"manifest.json").read_text())
        self.assertEqual(m["grid"],[8,16])
        self.assertEqual(m["width_m"],5.5)
        self.assertEqual(m["uv_scale"],[.875,.75])
        self.assertEqual(m["uv_offset"],[.0625,.125])
        self.assertEqual(m["samples_per_pixel"],64)
        self.assertEqual({v["name"] for v in m["outputs"]},
                         {"T_ArdenGrassCards_DA.png","T_ArdenGrassCards_L.png"})
        for v in m["outputs"]:
            data=(source/v["name"]).read_bytes()
            self.assertEqual(sha256(data).hexdigest(),v["sha256"])
            self.assertEqual(struct.unpack_from(">IIBB",data,16),(4096,2048,8,6))

    def test_card_footprint_matches_render_component(self):
        cpp=ROOT/"Source/SpaceGame/Private"
        stream=(cpp/"PlanetFieldStream.cpp").read_text()
        self.assertIn("Cards ? 16 : 4",stream)
        self.assertIn("5.5,5.5,1.",stream)
        self.assertIn("Group.height",stream)
        slopes=(cpp/"GrassCardSlant.h").read_text()
        bounds=(cpp/"GrassCardBounds.h").read_text().split("byView[3][8][4]")[1]
        def parsed(text,n):
            return [v for v in ([float(f) for f in re.findall(r"(-?\d+\.\d+)f",line)]
                              for line in text.splitlines()) if len(v)==n]
        k=parsed(slopes,2)
        shapes=parsed(bounds,6)
        self.assertEqual(len(k),24)
        self.assertEqual(len(shapes),96)
        for i,(z0,z1,left0,right0,left1,right1) in enumerate(shapes):
            slope,mid=k[i//4]
            self.assertLess(z0,z1)
            for z,a,b in ((z0,left0,right0),(z1,left1,right1)):
                self.assertLess(a,b)
                self.assertGreaterEqual(z,-.12)
                self.assertLessEqual(z,1.04)
                for x in (a,b):
                    self.assertLess(abs(x),2.75)
                    self.assertLess((x*x+((mid-z)*slope)**2+z*z)**.5,5.5*2**.5/2)


if __name__=="__main__":
    unittest.main()
