#!/usr/bin/env python3
"""Bake scanned Arden grass cards from the 24 grouped FullField recipes."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import time

import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
from native import (AREA_X,AREA_Y,BOTTOM,COUNTS,FAMILIES,PITCH_X,PITCH_Z,TOP,WIDTH,
                    ASSETS,HEADERS,WORK,MESHES,MANIFEST,digest,project,read_species)
import slant

DX,DY=512,128
X0,Y0=(DX-AREA_X)//2,(DY-AREA_Y)//2
NX,NY=8,16
NAMES=("T_ArdenGrassCards_DA.png","T_ArdenGrassCards_L.png")
SIZE=(NX*DX,NY*DY)
COLOURS=((.62,.605,.72),(.84,.758,.68),(.73,.72,.72))
ANGLES=(("+X","-Y"),("+Y","+X"),("-X","+Y"),("-Y","-X"))
BANDS=(0.,.25,.5,.75,1.)
AXES=("bottom","top","leftBottom","rightBottom","leftTop","rightTop")


def block_sum(a):
    h,w,c=a.shape
    return a.reshape(max(1,h//2),min(2,h),max(1,w//2),min(2,w),c).sum((1,3))


def bleed(alpha,channels):
    """Pull premultiplied colour / mask mass, then push reconstructed values.
    Filled texels get local conditional means. Original alpha never changes.
    Rectangles are independent so no neighbouring kind or density can bleed in.
    """
    layers=[np.dstack((alpha,channels*alpha[...,None]))]
    while layers[-1].shape[:2]!=(1,1):
        layers.append(block_sum(layers[-1]))
    filled=None
    for layer in reversed(layers):
        w=layer[:,:,:1]
        if filled is None:
            if w[0,0,0]<=0:raise ValueError("Empty card")
            filled=layer[:,:,1:]/w
        else:
            filled=np.repeat(filled,int(layer.shape[0]>1)+1,axis=0)
            filled=np.repeat(filled,int(layer.shape[1]>1)+1,axis=1)
            np.divide(layer[:,:,1:],w,out=filled,where=w>0.)
    return filled


def encode(rgb):
    a=np.clip(rgb,0,1)
    return np.where(a<=.0031308,a*12.92,1.055*np.power(a,1./2.4)-.055)


def decode(rgb):
    return np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)


def unorm(a):
    return np.rint(np.clip(a,0,1)*255.).astype(np.uint8)


def cell(raw):
    alpha=np.zeros((DY,DX),np.float32)
    channels=np.zeros((DY,DX,7),np.float32)
    active=np.s_[Y0:Y0+AREA_Y,X0:X0+AREA_X]
    alpha[active]=raw[:,:,0]
    channels[active]=raw[:,:,[1,2,3,4,5,7,8]]
    merged=bleed(alpha,channels)
    da=unorm(np.dstack((encode(merged[:,:,:3]),alpha)))
    light=unorm(np.concatenate((merged[:,:,3:5],.5+.5*merged[:,:,5:7]),axis=2))
    return da,light


def extrema(ranges):
    values=np.array(ranges)
    return np.column_stack((values[:,:,0].min(0),values[:,:,1].max(0)))


def support(ranges,lower,upper,pad_x=.08,pad_h=.04):
    """A four-vertex enclosure from all actual GLB vertices. Find the line
    with the least mean lateral extent at the profile midpoint on each side.
    Both row endpoints and the padding are included in the inequalities.
    """
    bottom=max(BOTTOM,lower-pad_h)
    top=min(TOP,upper+pad_h)
    centre=(bottom+top)*.5
    alive=np.nonzero(ranges[:,0]<=ranges[:,1])[0]
    if len(alive)==0:raise ValueError("No projected vertices")
    zhi=np.minimum(top,TOP-alive*PITCH_Z+pad_h)
    zlo=np.maximum(bottom,TOP-(alive+1)*PITCH_Z-pad_h)
    z=np.concatenate((zlo,zhi))-centre
    def edge(side):
        x=side*ranges[alive,0 if side<0 else 1].astype(float)
        points=np.tile(x+pad_x,2)
        lo,hi=-4.,4.
        for _ in range(36):
            m=(lo+hi)*.5
            # Bisection on the subgradient of max(points - slope*z).
            if z[np.argmax(points-m*z)]>0.:lo=m
            else:hi=m
        def solve(slope):
            offset=np.max(points-slope*z)+.00005
            return offset+slope*(bottom-centre),offset+slope*(top-centre)
        q,r=solve((lo+hi)*.5)
        if max(q,r)>WIDTH*.5:q,r=solve(0.)
        if min(q,r)<-WIDTH*.5 or max(q,r)>WIDTH*.5:raise ValueError("Bad hull")
        return side*q,side*r
    l0,l1=edge(-1)
    r0,r1=edge(1)
    if l0>=r0 or l1>=r1:raise ValueError("Crossed hull")
    hull=dict(zip(AXES,(bottom,top,l0,r0,l1,r1)))
    hull["area_m2"]=(top-bottom)*.5*(r0+r1-l0-l1)
    hull["fraction"]=hull["area_m2"]/(WIDTH*(TOP-BOTTOM))
    return hull


def measure(raw):
    weights=raw[:,:,0].astype(np.float64)
    n=float(weights.sum())
    if n<=0:return dict(coverage=0.,area_m2=0.)
    avg=(weights[:,:,None]*raw[:,:,1:]).sum((0,1))/n
    return dict(coverage=float(weights.mean()),area_m2=n*PITCH_X*PITCH_Z,
        albedo_linear=avg[:3].tolist(),ao=avg[3],roughness=avg[4],transmission=avg[5],
        normal_right=avg[6],normal_up=avg[7],mean_front_m=avg[8])


def by_height(raw,low,high):
    h=np.clip((TOP-(np.arange(AREA_Y)+.5)*PITCH_Z-low)/(high-low),0.,1.)
    out=[]
    for i,(a,b) in enumerate(zip(BANDS,BANDS[1:])):
        sample=raw[(h>=a)&((h<b) if i<3 else (h<=b))]
        out.append(measure(sample))
    return out


def average(series):
    if not series:raise ValueError("No profile measurements")
    weight=np.array([r["area_m2"] for r in series])
    good=weight>0.
    rows=[item for item,use in zip(series,good) if use]
    output=dict(area_m2=float(weight.mean()),coverage=float(np.mean([r["coverage"] for r in series])))
    if not rows:return output
    for name in rows[0]:
        if name in output:continue
        values=np.array([r[name] for r in rows])
        output[name]=np.average(values,axis=0,weights=weight[good]).tolist()
    return output


def aggregate(items):
    return dict(mean=average([d["mean"] for d in items]),bands=[
        average([d["bands"][i] for d in items]) for i in range(4)])


def annotate(profile,spans):
    for group,dirs in zip(profile["groups"],spans.transpose(1,0,2,3)):
        group.update(aggregate(group["views"]))
        group["hull"]=support(extrema(dirs),group["bottom_m"],group["top_m"])
    lower=min(r["bottom_m"] for r in profile["groups"])
    upper=max(r["top_m"] for r in profile["groups"])
    profile.update(aggregate(profile["groups"]))
    profile.update(bottom_m=lower,top_m=upper,chlorophyll=COLOURS[profile["type"]],
                   hull=support(extrema(spans.reshape(-1,AREA_Y,2)),lower,upper))


def write_header(profiles,path):
    def values(entry):
        return "{"+", ".join(f"{entry['hull'][k]:.7f}f" for k in AXES)+"}"
    text=["// Generated by bake.py. All coordinates are unscaled metres in the",
          "// upright card plane. Positive horizontal is screen right.",
          "// UV before atlas mapping = (.5 + x / 5.50, (1.04 - z) / 1.16).",
          "#pragma once", "", "namespace planet::grass::cards {",
          "struct Bounds { float bottom, top, leftBottom, rightBottom, leftTop, rightTop; };", "",
          "inline constexpr Bounds bySpecies[3] = {"]
    text.extend("    "+values(p)+", // "+p["key"] for p in profiles)
    text+=["};", "", "inline constexpr Bounds byLevel[3][8] = {"]
    for p in profiles:
        text.append("    { // "+p["key"])
        text.extend("        "+values(g)+"," for g in p["groups"])
        text.append("    },")
    text+=["};","","inline constexpr Bounds byView[3][8][4] = {"]
    for p in profiles:
        text.append("    { // "+p["key"])
        for g in p["groups"]:
            text.append("        { // D"+str(g["level"]))
            text.extend("            "+values(v)+"," for v in g["views"])
            text.append("        },")
        text.append("    },")
    text+=["};","","} // namespace planet::grass::cards",""]
    path.write_text("\n".join(text))


def rounded(record):
    if isinstance(record,dict):return {k:rounded(v) for k,v in record.items()}
    if isinstance(record,(tuple,list)):return [rounded(v) for v in record]
    if isinstance(record,(float,np.floating)):return round(float(record),8)
    return record


def bake(output,mesh_root=MESHES,manifest=MANIFEST,ss=8):
    output=Path(output)
    output.mkdir(parents=True,exist_ok=True)
    da=np.zeros((SIZE[1],SIZE[0],4),np.uint8)
    light=np.zeros_like(da)
    profiles=[]
    fits=[]
    for family,key in enumerate(FAMILIES):
        start=time.perf_counter()
        params,profile=read_species(family,mesh_root,manifest)
        print(f"Read {key} in {time.perf_counter()-start:.2f}s",flush=True)
        span=[]
        for view,angle in enumerate(ANGLES):
            row=family*4+view
            series,ranges=project(*params,view,ss)
            span.append(ranges)
            for col,(src,group) in enumerate(zip(series,profile["groups"],strict=True)):
                dest=np.s_[row*DY:(row+1)*DY,col*DX:(col+1)*DX]
                da[dest],light[dest]=cell(src)
                lo,hi=group["bottom_m"],group["top_m"]
                hull=support(ranges[col],lo,hi)
                group.setdefault("views",[]).append(dict(view=view,row=row,col=col,
                    eye=angle[0],right=angle[1],mean=measure(src),bands=by_height(src,lo,hi),hull=hull))
            print(f"  row {row:2d} completed at {time.perf_counter()-start:.2f}s",flush=True)
            del series
        annotate(profile,np.array(span))
        profiles.append(profile)
        fits.append(slant.fit(params))
        del params
    # Rows 12..15 are reserved. Repeat only the last colour and shading edge
    # into the first blank guard row. All reserved cells remain fully transparent.
    da[12*DY:,:,:3]=da[12*DY-1,:, :3]
    light[12*DY:]=light[12*DY-1]
    outputs=[]
    for pixels,filename in zip((da,light),NAMES):
        path=output/filename
        temp=path.with_suffix(".partial")
        Image.fromarray(pixels).save(temp,format="PNG",compress_level=6)
        temp.replace(path)
        outputs.append(dict(name=filename,sha256=digest(path),bytes=path.stat().st_size))
    meta=dict(version=1,grid=[NX,NY],texture_size=SIZE,cell=[DX,DY],inner=[AREA_X,AREA_Y],
        uv_offset=[X0/DX,Y0/DY],uv_scale=[AREA_X/DX,AREA_Y/DY],bottom_m=BOTTOM,top_m=TOP,
        width_m=WIDTH,texel_m=[PITCH_X,PITCH_Z],samples_per_pixel=ss*ss,sorted_roots=COUNTS,
        view_basis_ue=ANGLES,outputs=outputs,
        DA="sRGB untinted straight albedo, A linear orthographic coverage.",
        L="Linear raw ORT.r/g and 0.5+0.5*normal(right,up), weighted by visible area.",
        geometry="z-tested opaque VarA, FullField roots including 2 cm local sink, no wind or external light.",
        normalized_height_bands=BANDS,profiles=profiles)
    (output/"manifest.json").write_text(json.dumps(rounded(meta),indent=2,allow_nan=False)+"\n")
    write_header(profiles,output/"GrassCardBounds.h")
    slant.emit(output/"GrassCardSlant.h",fits,profiles)
    return meta


def targets(output,headers):
    return {name:output/name for name in (*NAMES,"manifest.json")} | {
        name:headers/name for name in ("GrassCardBounds.h","GrassCardSlant.h")}


def verify(stage,files):
    stale=[str(path) for name,path in files.items() if not path.is_file() or digest(path)!=digest(stage/name)]
    if stale:
        raise ValueError("Missing or stale Arden grass outputs\n"+"\n".join(stale))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--mesh-root","--source-root",type=Path,default=MESHES,
                     help="Directory containing the three opaque VarA GLBs or native Arden subfolders")
    cli.add_argument("--manifest",type=Path,default=MANIFEST,help="Complete 24-mesh FullField import report")
    cli.add_argument("--output",type=Path,help="Redirect all five outputs to a separate directory")
    cli.add_argument("--header-dir",type=Path,help="Override the destination for the two C++ headers")
    cli.add_argument("--check",action="store_true",help="Rebuild in Intermediate and check all five files without replacing them")
    ns=cli.parse_args()
    files=targets(ns.output or ASSETS,ns.header_dir or ns.output or HEADERS)
    WORK.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=WORK) as folder:
        stage=Path(folder)
        bake(stage,ns.mesh_root,ns.manifest)
        if not ns.check:
            for name,path in files.items():
                path.parent.mkdir(parents=True,exist_ok=True)
                (stage/name).replace(path)
        else:
            verify(stage,files)
    print(("Validated" if ns.check else "Generated")+" both headers, both atlases and the Arden manifest")


if __name__=="__main__":
    main()
