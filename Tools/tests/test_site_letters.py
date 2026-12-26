"""Ground signage geometry and contract tests. CPU only, no DCC imports."""
from __future__ import annotations

import ast
from collections import Counter
from contextlib import nullcontext
import math
from pathlib import Path
import string
import sys
import unittest
from unittest.mock import Mock

import numpy as np
from PIL import Image,ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

from Tools.site_letters import face_letters, outline, relief
from Tools.site_letters.panels import alley_signs
from Tools.site_letters.paint import coverage


def functions(path, *names, **env):
    """Exercise generation functions with a mesh collector in place of the DCC."""
    p = ROOT/"Tools"/path
    tree = ast.parse(p.read_text())
    tree.body = [n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    for n in tree.body:
        n.decorator_list.clear()
    env.update(__file__=str(p), __package__="Tools."+path.split("/")[0])
    exec(compile(tree,str(p),"exec"),env)
    return env


def twice_area(pts,faces):
    q = np.asarray(pts)[np.asarray(faces)]
    u,v = q[:,1]-q[:,0],q[:,2]-q[:,0]
    return u[:,0]*v[:,1]-v[:,0]*u[:,1]


def check_cast(test,points,faces):
    """The front, backs and counters must form a closed surface, even for 8."""
    edges = Counter((i,j) for t in faces for i,j in zip(t,(*t[1:],t[0])))
    test.assertTrue(edges)
    test.assertTrue(all(i!=j and n==1 and edges[j,i]==1 for (i,j),n in edges.items()))
    test.assertEqual(set(range(len(points))),{i for (i,_) in edges})


class Geometry(unittest.TestCase):
    def test_every_glyph_at_every_scale(self):
        for style in ("civic","transit","copper"):
            for h in (.04,.14,.45):
                for c in string.ascii_uppercase + string.digits + "-./:<>^+'!":
                    pts,faces = outline(c,h*1.5,h,style)
                    self.assertTrue(np.isfinite(pts).all())
                    self.assertTrue((twice_area(pts,faces)>0).all())
                    self.assertLessEqual(max(abs(x) for x,y in pts),h*.75)
                    self.assertLessEqual(max(abs(y) for x,y in pts),h*.5)
                    check_cast(self,*relief(pts,faces,-.001,.003))

    def test_counter_and_high_contrast_figure(self):
        for char,islands in (("8",2),("A",1),("B",2),("O",1),("Q",1),("S",0)):
            pts,faces = outline(char,2.,1.)
            unique = {tuple(sorted(e)) for a,b,c in faces for e in ((a,b),(b,c),(c,a))}
            self.assertEqual(len(pts)-len(unique)+len(faces),1-islands)
        self.assertEqual(outline("    ",.1,.1),((),()))
        self.assertNotEqual(outline("4K",4.,1.),outline("4K",4.,1.,"transit"))
        self.assertNotEqual(outline("SPICE",5.,1.),outline("SPICE",5.,1.,"copper"))
        self.assertEqual(outline("SIDE",4.,1.),outline("side",4.,1.))

    def test_cropped_20_metre_projections(self):
        # Nominal horizontal FOV 90 degrees. Test the empty vertical columns
        # between words, not OCR or a subjective claim about the live renderer.
        scale=1920/(2*math.tan(math.radians(45))*20)
        for name,w,h in (("TERN HOUSE",2.14,.21),("NEON MARKET",6.32,.39),
                         ("LETTER ROOM",5.46,.57),("TEA RUN",1.69,.39)):
            pts,faces = outline(name,w,h)
            start,_ = outline(name.split()[0],w,h)
            xy = np.asarray(pts)
            intervals=[]
            for angle in (0.,35.):
                a=math.radians(angle)
                x=scale*xy[:,0]*math.cos(a)*20/(20+xy[:,0]*math.sin(a))
                intervals.append(x[len(start):].min()-x[:len(start)].max())
            self.assertGreater(min(intervals),5.,name)
            self.assertGreater(np.ptp(xy[:,1])*scale,9.,name)
            self.assertGreater(twice_area(pts,faces).min(),0.)

    def test_material_and_faces(self):
        collector=Mock()
        face_letters(collector,lambda x,h:(3.+x,-.675,.44+h),"MARKET   07",3.,.4,91)
        self.assertGreater(collector.face.call_count,30)
        for call in collector.face.call_args_list:
            self.assertEqual(call.kwargs,{"collide":False})
            (a,b,c),mat=call.args
            self.assertEqual(mat,91)
            self.assertTrue(a[1]==b[1]==c[1]==-.675)
            self.assertLess(np.cross(np.subtract(b,a),np.subtract(c,a))[1],0.)

    def test_across_city_pipelines(self):
        from Tools.sites.city_gen_v2.wayfinding import lettering
        # Fitted public rooms enter via Part, the street tiles call directly.
        class Board:
            def __init__(self,style):
                self.lettering_style=style
                self.ink=[]
            def face(self,f,slot,*,collide=True):
                self.ink.append((f,slot,collide))
        civic,mos=Board("civic"),Board("copper")
        for b in (civic,mos):
            lettering(b,lambda x,y:(x,.82,y),"BASINS",1.66,.19,15)
            self.assertTrue(all(s==15 and not c for f,s,c in b.ink))
        self.assertNotEqual(civic.ink,mos.ink)

    def test_legacy_casts_and_outpost_addresses(self):
        class Vector(tuple):
            def normalized(self): return self

        for script in ("meridian_kit","outpost_kit"):
            emit=Mock()
            kit=functions("blender/"+script+".py","text_width","text","sign","floor_text",
                          Vector=Vector,placed=lambda *a,**kw:nullcontext(),emit=emit,
                          _sign_outline=outline,_sign_relief=relief)
            for fn in ("sign","floor_text"):
                kit[fn]("LOBBY 02",(0,0,0),(0,1),.07,"lit")
                kind,pts,faces,material=emit.call_args.args
                check_cast(self,pts,faces)
                self.assertEqual((material,kind),("lit","raw"))
                self.assertLessEqual(max(abs(x) for x,y,z in pts),.5*(8*6-1)*.07)
                self.assertLessEqual(max(z for x,y,z in pts),.49)
            kit["text"]("LAND",(0,0,0),(1,0,0),(0,0,1),.03,"steel",centred=False)
            self.assertGreaterEqual(min(x for x,y,z in emit.call_args.args[1]),0.)

        words=Mock()
        names=("hab_wall_front","plaza_wall_front","sign_pylon","sign_blade")
        symbols="hab_skirt hab_body hab_head portal hexa box strip note_light cbox plaza_base plaza_body plaza_head loft_solid profile".split()
        parts=functions("blender/blocks_parts.py",*names,"clipped",HALF=2.,HD=2.95,IN=-.1,
                        text=words,**{n:Mock() for n in symbols})
        for name in names:
            words.reset_mock()
            parts[name]()
            self.assertTrue(words.called,name)
            for item in words.call_args_list:
                word,origin,right,up,pitch,slot=item.args
                self.assertTrue(slot in ("k_panel","k_sign"))
                pts,faces=outline(word,(len(word)*6-1)*pitch,7*pitch)
                self.assertGreater(twice_area(pts,faces).min(),0.)
                if name=="sign_blade":
                    self.assertGreater(np.cross(up,right)[0]*origin[0],0.)
        self.assertEqual(len(words.call_args_list),4)

    def test_quiet_alley_signs(self):
        # The two Meridian alley signs carry a quiet inlay instead of capitals.
        for name,box in (("mku_vertical_neon_blade_sign_3m",((-.1161,-.424,.86),(.1161,.024,2.62))),
                         ("mku_flicker_noodle_sign_2m",((.08,-.1831,.75),(.8,-.17,1.14)))):
            for material,pts,faces in alley_signs(name):
                self.assertTrue(material.startswith("mku_neon_"))
                self.assertTrue((np.array(pts)>=np.array(box[0])).all() and (np.array(pts)<=np.array(box[1])).all())
                self.assertEqual(len(pts),3*len(faces))

    def test_painted_pad_and_shop_signs(self):
        emit=Mock()
        station=functions("blender/loc_kit/shanty_components.py","_emit_deck_numeral_pad01")
        station["_emit_deck_numeral_pad01"](emit,0.,5.25,.004,scale=.22)
        call=emit._emit_poly.call_args
        self.assertEqual(call.kwargs,{"mat":"fs_painted_metal","bucket":"raw"})
        check_cast(self,*call.args)
        low,high=np.min(call.args[0],axis=0),np.max(call.args[0],axis=0)
        self.assertTrue(np.all(low>=[-1.85,4.8,.004]))
        self.assertTrue(np.all(high<=[1.85,5.7,.016]))
        for name,n in (("mkf_neon_blade_sign_unit",4),):
            panels=list(alley_signs(name))
            self.assertEqual(len(panels),n)
            for material,pts,faces in panels:
                self.assertNotIn("signage_plate",material)
                check_cast(self,pts,faces)
                self.assertAlmostEqual(float(min(np.ptp(np.array(pts),axis=0))),.007)

    def test_stencils_keep_existing_alpha_and_paint_margin(self):
        fn=functions("assets/fetch_pbr_library.py","_draw_stencil_text")["_draw_stencil_text"]
        layer=Image.new("RGBA",(500,100),(0,0,0,0))
        fn(ImageDraw.Draw(layer),"PAD 01",250.,50.,60.,(222,214,78,235))
        a=np.asarray(layer)[:,:,3]
        self.assertEqual(a.max(),235)
        self.assertTrue(((a>0)&(a<235)).any())
        self.assertEqual(a[:15].max(),0)
        self.assertEqual(a[:,0].max(),0)
        stencil=functions("assets/generate_location_textures.py","stencil_mask",np=np)["stencil_mask"]
        for label in ("01","02","PAD A","CAUTION","CONCORD",">>>"):
            m=stencil(256,2048,label,72,57,7,11)
            self.assertEqual(m.shape,(256,2048))
            self.assertEqual(m.max(),1.)
            self.assertEqual(m[:57].sum(),0)
            self.assertEqual(m[:,:72].sum(),0)
            self.assertTrue(((m>0)&(m<1)).any())


if __name__=="__main__":
    unittest.main()
