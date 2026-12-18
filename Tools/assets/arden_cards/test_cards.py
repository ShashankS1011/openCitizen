"""Regression tests for depth, axes, true dimensions, masks and the delivered cards."""
from __future__ import annotations
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import (FAMILIES,AREA_X,AREA_Y,TOP,WIDTH,PITCH_X,PITCH_Z,WORK,ASSETS,
                    IDENTITY,COUNTS,read_source,build,project,dilate,digest)
from bake import bleed,decode,unorm,DX,DY,X0,Y0,NAMES,SIZE,targets,verify

OUT=ASSETS


def inside(hull):
    x=PITCH_X*(np.arange(AREA_X)+.5)-WIDTH*.5
    z=TOP-PITCH_Z*(np.arange(AREA_Y)+.5)
    t=((z-hull["bottom"])/(hull["top"]-hull["bottom"]))[:,None]
    lo=hull["leftBottom"]*(1.-t)+hull["leftTop"]*t
    hi=hull["rightBottom"]*(1.-t)+hull["rightTop"]*t
    return (t>=0.) & (t<=1.) & (lo<=x) & (x<=hi)


def source_rect(side=0.,u=.25,normal=(1.,0.,0.)):
    # GLB horizontal coordinates are X and Z. Cover z=[.05,.55] in UE height.
    return [[side,h,z,*normal,u,.25] for h,z in [(.05,.10),(.55,.10),(.55,.45),(.05,.45)]]


def run(verts,indices,view=0,roots=(IDENTITY,),counts=(1,),ss=4):
    tex=np.array([[[64,134,8,0],[64,32,8,255]],[[0,255,0,255],[255,0,0,255]]],np.uint8)
    ort=np.array([[[128,64,26],[192,77,1]],[[0,255,0],[255,0,0]]],np.uint8)
    return project(verts,indices,roots,tex,ort,view,ss,counts)[0]


def average_position(source):
    w=source[:,:,0]
    x=(np.arange(AREA_X)+.5)*PITCH_X-WIDTH*.5
    z=TOP-(np.arange(AREA_Y)+.5)*PITCH_Z
    return np.sum(w*x)/np.sum(w),np.sum(w*z[:,None])/np.sum(w)


RECT=[0,1,2,2,3,0]


class ProjectionTests(unittest.TestCase):
    def test_camera_axes_orientation_and_scale(self):
        verts=source_rect(.25)
        a=run(verts,RECT)[0]
        self.assertAlmostEqual(np.sum(a[:,:,0])*PITCH_X*PITCH_Z,.35*.50,delta=.002)
        for view,zsign in ((0,-1.),(2,1.)):
            field=run(verts,RECT,view)[0]
            x,h=average_position(field)
            self.assertAlmostEqual(x,zsign*.275,delta=.003)
            self.assertAlmostEqual(h,.30,delta=.003)
        v2=[[v[2],v[1],v[0],0.,0.,1.,.25,.25] for v in verts]
        for view,xsign in ((1,1.),(3,-1.)):
            x,h=average_position(run(v2,RECT,view)[0])
            self.assertAlmostEqual(x,xsign*.275,delta=.003)
            self.assertAlmostEqual(h,.30,delta=.003)

    def test_depth_order_normal_rotation_and_linear_channels(self):
        # A zero opacity source pixel must not punch holes in a contoured mesh.
        normal=(math.sqrt(.50),.5,.5)
        vertices=source_rect(.25,.25,normal)+source_rect(-.25,.75,normal)
        both=RECT+[4+i for i in RECT]
        for view,expected in ((0,[64,134,8]),(2,[64,32,8])):
            front=run(vertices,both,view)[0]
            back=run(vertices,both[::-1],view)[0]
            np.testing.assert_allclose(front,back,atol=1.e-5)
            row=front[front[:,:,0]>.99].mean(0)
            np.testing.assert_allclose(row[1:4],decode(np.array(expected)/255.),atol=1.e-5)
            np.testing.assert_allclose(row[4:7],(np.array([128,64,26]) if view==0 else np.array([192,77,1]))/255.,atol=2.e-5)
            np.testing.assert_allclose(row[7:10],[-.5,.5 if view==0 else -.5,.25],atol=1.e-5)

    def test_nested_real_plant_transform_and_nonuniform_scale(self):
        roots=[IDENTITY,(.75,.10,-.60,1.,0.,.8,1.2)]
        rows=run(source_rect(),RECT,roots=roots,counts=(1,2))
        self.assertTrue(np.all(rows[1,:,:,0]>=rows[0,:,:,0]))
        x,h=average_position(rows[1]-rows[0])
        self.assertAlmostEqual(x,.60-.8*.275,delta=.003)
        self.assertAlmostEqual(h,.10+1.2*.30,delta=.003)
        # Turn so the original GLB X-constant plate faces positive UE Y.
        roots=[(.20,0.,0.,0.,-1.,1.,1.)]
        x,h=average_position(run(source_rect(.3),RECT,view=1,roots=roots)[0])
        self.assertAlmostEqual(x,.20-.275,delta=.003)
        self.assertAlmostEqual(h,.30,delta=.003)

    def test_dilation_and_independent_conditional_colour(self):
        original=np.zeros((16,16,4),np.uint8)
        original[4,3]=[117,134,75,255]
        dilate(original)
        self.assertTrue(np.all(original[:,:,:3]==np.array([117,134,75])))
        self.assertEqual(int(original[:,:,3].sum()),255)
        a=np.zeros((8,16),np.float32)
        a[1,1],a[1,0]=.75,.25
        rgb=np.zeros((8,16,2),np.float32)
        rgb[1,1,0],rgb[1,0,1]=1.,1.
        filled=bleed(a,rgb)
        np.testing.assert_allclose(filled[1,1],[1.,0.])
        np.testing.assert_allclose(filled[1,0],[0.,1.])
        np.testing.assert_allclose(filled[-1,-1],[.75,.25])
        self.assertEqual(int(unorm(np.array([1.1]))[0]),255)

    def test_bad_sources_fail_early(self):
        with self.assertRaises(ValueError):
            run(source_rect(),[0,1,99])
        with self.assertRaises(ValueError):
            run(source_rect(),RECT,view=5)
        with self.assertRaises(ValueError):
            run(source_rect(),RECT,ss=0)
        with self.assertRaises(ValueError):
            run(source_rect(),RECT,roots=[(0.,3.,0.,1.,0.,1.,1.)])
        with self.assertRaises(ValueError):
            dilate(np.zeros((16,16,4),np.uint8))
        with self.assertRaises(ValueError):
            run(source_rect(),RECT,roots=[IDENTITY],counts=(1,2))
        with self.assertRaises(ValueError):
            run(source_rect(),RECT,roots=[IDENTITY,IDENTITY],counts=(2,1,2))

    def test_check_detects_each_stale_output_without_replacing_it(self):
        WORK.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(dir=WORK) as path:
            root=Path(path)
            files=targets(root/"textures",root/"headers")
            self.assertEqual(set(files),{*NAMES,"GrassCardBounds.h","GrassCardSlant.h","manifest.json"})
            for name,target in files.items():
                target.parent.mkdir(exist_ok=True)
                (root/name).write_text(name)
                target.write_text(name)
            verify(root,files)
            for name,target in files.items():
                target.write_text("stale")
                with self.assertRaisesRegex(ValueError,name):verify(root,files)
                self.assertEqual(target.read_text(),"stale")
                target.write_text(name)


class AssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta=json.loads((OUT/"manifest.json").read_text())
        cls.da,cls.light=(np.asarray(Image.open(OUT/name)) for name in NAMES)

    def test_hash_and_padding(self):
        for img,rec in zip((self.da,self.light),self.meta["outputs"]):
            self.assertEqual(img.shape,(SIZE[1],SIZE[0],4))
            self.assertEqual(digest(OUT/rec["name"]),rec["sha256"])
        self.assertEqual(self.meta["samples_per_pixel"],64)
        self.assertEqual(int(self.da[12*DY:,:,3].max()),0)
        self.assertGreater(self.da[:,:,:3].min(),0)
        for row in range(12):
            for col in range(8):
                cell0=self.da[row*DY:(row+1)*DY,col*DX:(col+1)*DX,3]
                self.assertEqual(int(cell0[:Y0].max()),0)
                self.assertEqual(int(cell0[-Y0:].max()),0)
                self.assertEqual(int(cell0[:,:X0].max()),0)
                self.assertEqual(int(cell0[:,-X0:].max()),0)

    def test_unmodified_fullfield_level_prefixes_and_opposite_silhouettes(self):
        a=self.da[:12*DY,:,3].reshape(3,4,DY,8,DX).transpose(0,1,3,2,4).astype(np.int16)
        self.assertGreaterEqual(int(np.diff(a,axis=2).min()),0)
        for i in range(2):
            error=np.abs(a[:,i]-a[:,i+2,:,:,::-1])
            # Opposite views should match up to raster sample boundary rounding.
            self.assertLess(float(error.mean()),.002)
            self.assertLessEqual(int(error.max()),8)
        for p in self.meta["profiles"]:
            for g in p["groups"]:
                self.assertEqual(g["roots"],COUNTS[g["level"]-1])
                self.assertEqual(sum(g["layers"]),g["roots"])
                for v in g["views"]:
                    field=np.s_[v["row"]*DY+Y0:(v["row"]+1)*DY-Y0,v["col"]*DX+X0:(v["col"]+1)*DX-X0]
                    alpha=self.da[field][:,:,3].astype(float)/255.
                    self.assertAlmostEqual(float(alpha.mean()),v["mean"]["coverage"],delta=.0004)
                    for item in (p,g,v):
                        self.assertTrue(np.all((alpha==0.)|inside(item["hull"])))
                    da=decode(self.da[field][:,:,:3]/255.)
                    l=self.light[field]/255.
                    y=alpha.sum()
                    m=v["mean"]
                    np.testing.assert_allclose(np.sum(da*alpha[:,:,None],axis=(0,1))/y,m["albedo_linear"],atol=.0005)
                    np.testing.assert_allclose(np.sum(l*alpha[:,:,None],axis=(0,1))/y,
                        [m["ao"],m["roughness"],.5+.5*m["normal_right"],.5+.5*m["normal_up"]],atol=.0005)

    def test_true_vertex_hull_and_existing_ue_dimensions(self):
        # Independent grouped build via the existing asset code. All 13,623,692
        # native vertices must remain inside the appropriate 4-vertex supports.
        checked=0
        for p in self.meta["profiles"]:
            key=p["key"]
            self.assertEqual(key,FAMILIES[p["type"]])
            source=read_source(key)
            for g in p["groups"]:
                rec=build.make_records(key,g["level"],source)
                low=np.full(3,np.inf)
                high=-low
                parts=[]
                for placement in rec["placements"]:
                    native,_=build.combine(source,dict(roots=1,placements=[placement]))
                    pos=native["POSITION"]
                    parts.append(pos)
                    checked+=len(pos)
                    low=np.minimum(low,pos.min(0))
                    high=np.maximum(high,pos.max(0))
                np.testing.assert_allclose((high-low)[[0,2,1]],g["ue_xyz_m"],atol=.000001)
                self.assertAlmostEqual(low[1],g["bottom_m"],delta=.000001)
                self.assertAlmostEqual(high[1],g["top_m"],delta=.000001)
                for chunk in parts:
                    h=chunk[:,1]
                    for v in g["views"]:
                        x=(-chunk[:,2],chunk[:,0],chunk[:,2],-chunk[:,0])[v["view"]]
                        for entry in (p,g,v):
                            q=entry["hull"]
                            t=(h-q["bottom"])/(q["top"]-q["bottom"])
                            lo=(1.-t)*q["leftBottom"]+t*q["leftTop"]
                            hi=(1.-t)*q["rightBottom"]+t*q["rightTop"]
                            self.assertTrue(np.all((t>=0.)&(t<=1.)&(x>=lo)&(x<=hi)))
        self.assertEqual(checked,13623692)

    def test_five_mips_keep_half_a_texel_between_sample_region_and_neighbours(self):
        for level in range(6):
            step=1<<level
            self.assertGreaterEqual(min(X0,Y0)/step,.5)
            self.assertEqual(DX%step,0)
            self.assertEqual(DY%step,0)


if __name__=="__main__":
    unittest.main(verbosity=2)
