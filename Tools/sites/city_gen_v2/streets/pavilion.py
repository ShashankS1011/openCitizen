"""An open reading gallery using the original pavilion.

Guard returns stop at the stair instead of continuing across the upper
landing. Fit a nosing over the two old stair joints. Move the easterly
palm out of the flight. Keep the steps, posts, credenza, lighting and
every other connected assembly exactly where the original builder put it.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import numpy as np

from ..arcades.flights import components
from ..walkin_survey import read_triangles
from . import plan as p


DONOR=p.ROOT/"SourceAssets/generated/loc_kit/city_diversity_interiors_kit"
KEY="cdi_civic_library_pavilion_32m"
STAMP="bdb7924d5daf0b472493c250d34813232ba74b770fed2324b8c69ad59d9a81ab"
PALETTE=("slate","graphite","tire","steel","stone","stone","cyan","warm",
         "darkport","darkport","hull","wood","brass","leaf","leaf","wood",
         "woodgrain","hull","brass","darkport","glass","blue","stone",
         "hull","bronze","wood","stone","black","leaf","glass","darkport","warm")


def keep():
    b=(DONOR/(KEY+".glb")).read_bytes()
    if hashlib.sha256(b).hexdigest()!=STAMP:
        raise ValueError("Measure the new library gallery first")
    doc=json.loads(b[20:20+int.from_bytes(b[12:16],"little")])
    primitives=doc["meshes"][0]["primitives"]
    pages=read_triangles(b)
    start=spans=0
    assert len(primitives)==len(PALETTE)
    plaque=cladding=0
    for j,(slot,prim) in enumerate(zip(PALETTE,primitives)):
        count=doc["accessors"][prim["indices"]]["count"]//3
        faces=pages[start:start+count]
        start+=count
        for group in components(faces):
            lo,hi=group.min((0,1)),group.max((0,1))
            if np.all(lo>[-12.,6.,5.11]) and np.all(hi<[12.,6.55,6.44]):
                spans+=len(group)
                continue
            if j<17 and lo[0]>9.8 and lo[1]>3.7 and hi[2]<4.5:
                group=group.copy()
                group[:,:,0]-=3.7
                group[:,:,1]+=2.8
            # The old decal plane is now a recessed brass fascia with
            # real lettering instead of a generic placard.
            # The removed decal had a second, blank bronze backing
            # above the stone ribs. Exclude exactly that island from the
            # verified donor. Keep the roof, windows and collision intact.
            if (slot=="bronze" and len(group)==108
                    and np.allclose(lo,[-3.2,-13.78,17.],atol=.0001,rtol=0.)
                    and np.allclose(hi,[3.2,-13.54,18.1],atol=.0001,rtol=0.)):
                plaque+=len(group)
                continue
            # In the bare clerestory the four 160 mm insets were flush with
            # the limestone on exactly the same planes. Leave 96 mm in the
            # stone. Their outer faces still sit well behind the fins.
            if (slot=="darkport" and len(group)==12 and
                    np.allclose([lo[2],hi[2]],[11.6,16.4],rtol=0.,atol=.0001)):
                x_pad=(hi[0]-lo[0])<(hi[1]-lo[1])
                axis=0 if x_pad else 1
                if abs(hi[axis]-lo[axis]-.16)>.0001:
                    raise ValueError("Check clerestory depth against the original")
                group=group.copy()
                group[:,:,axis]+=.064 if lo[axis]>0. else -.064
                cladding+=len(group)
            if j==9:
                continue
            yield slot,group
    assert start==136872 and spans==120 and plaque==108 and cladding==48


def donor(m):
    for slot,group in keep():
        m.mesh.faces[getattr(m,slot),False].extend(group)
    # Simple companion collision on the working surfaces. The sloped
    # underside and rail returns share the same geometry as the stair.
    m.box(.0,.0,-2.04,31.93,27.91,3.93,-1,True)
    m.box(.0,2.4,.54,32.,23.2,1.32,-1,True)
    m.box(.0,2.4,1.21,31.6,22.8,.04,-1,True)
    m.box(.0,2.,14.,28.82,21.8,9.6,-1,True)
    m.box(.0,-11.,13.61,31.94,5.22,8.96,-1,True)
    m.box(.0,12.6,5.2,28.8,.55,8.,-1,True)
    for s in (-1.,1.):
        m.box(14.2*s,2.,5.2,.48,21.4,8.,-1,True)
        m.box(8.4*s,-8.6,5.2,11.6,.27,8.,-1,True)
        for x in (3.2,6.,9.6,13.2):
            m.box(x*s,-9.25,5.2,.44,.92,8.,-1,True)
        m.box(s*13.6,-11.4,.60,4.6,4.8,1.20,-1,True)
        m.box(s*13.6,-11.4,1.7,3.57,3.57,.97,-1,True)
        m.moved(9.4*s,-3.6,yaw=-22.*s).box(.0,.0,1.589,4.14,1.822,.778,-1,True,cut=.261)
        m.drum(s*4.6,-2.,1.763,1.06,1.06,1.134,-1,n=16,solid=True)
    for x,y in ((-11.6,5.2),(7.9,8.)):
        m.drum(x,y,1.638,.628,.628,.881,-1,n=12,solid=True)
    m.box(.0,-8.6,7.3,5.34,.32,3.8,-1,True)
    for j in range(6):
        m.box(.0,-13.6+j*.72,.1+j*.2,22.4,.92,.2,-1,True)
    # 49 cm missing span between the two top bevels.
    m.box(.0,-9.36,1.158,22.376,.83,.138,m.stone,True)
    m.box(.0,-9.58,1.229,22.008,.062,.004,m.brass)
    # Exact working curve of the old delivery counter.
    m.box(.0,5.344,1.791,1.62,1.052,1.113,-1,True)
    for s in (-1.,1.):
        m.moved(s*1.57,5.69,yaw=23.*s).box(.0,.0,1.769,1.81,1.065,1.108,-1,True,cut=.088)
    m.box(.0,9.4,5.04,27.6,6.2,.34,-1,True)
    for i in range(20):
        m.box(11.2,.2+(i+.5)*.29,1.3+i*.2,2.4,.297,.201,-1,True)
    m.beam((11.2,.2,1.017),(11.2,6.,5.017),2.457,-1,.368,True)
    for x in (10.04,12.36):
        m.beam((x,.2,1.709),(x,6.,5.709),.142,-1,1.3,True)
        m.box(x,6.153,5.653,.11,.41,1.206,m.bronze,True)
    m.box(11.2,6.157,5.124,2.443,.49,.161,m.stone,True)
    m.box(11.2,6.214,5.212,2.274,.03,.007,m.brass)
    # Match the original warm metal rail on the two gallery rims.
    for left,right in ((-13.96,10.04),(12.36,13.96)):
        mid=(left+right)*.5
        m.box(mid,6.316,5.714,right-left,.093,1.121,-1,True)
        m.box(mid,6.317,6.26,right-left+.041,.123,.077,m.bronze,cut=.029,segments=2)
        m.box(mid,6.317,6.198,right-left,.068,.044,m.warm)
        m.box(mid,6.317,5.34,right-left,.069,.118,m.slate)
        count=round((right-left)/.169)
        for j,x in enumerate(np.linspace(left,right,count+1)):
            m.box(x,6.317,5.704,.073 if j%6==0 else .022,.064,.995,m.bronze if j%6==0 else m.graphite)
    # The soffit's openings form a triangular fan on the base mesh. One
    # continuous strip below each glass broadside makes the pane legible.
    for s in (-1.,1.):
        m.box(8.59*s,-8.819,1.961,9.703,.038,.099,m.bronze)
        m.box(8.59*s,-8.819,2.054,9.703,.027,.017,m.warm)
