"""Bake the interior atlas without an editor session or GPU.

python3 -B -m Tools.sites.city_gen_v2.windward.atlas --publish
A single size-512 cell includes 16 texels of dilation at each edge.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from shutil import which
import struct
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter

from . import rooms

SOURCE = Path(__file__).resolve().parent
DEST = SOURCE.parents[3]/"SourceAssets/generated/meridian_glazing"
CELL, PAD = 512,16
IMAGES=("T_MeridianBays", "T_MeridianFurniture")


def compile_renderer(dest):
    compiler=which(os.environ.get("CXX","c++"))
    if not compiler:
        raise RuntimeError("A desktop C++17 compiler is needed for the offline interior light bake")
    exe=Path(dest)/"lightbox"
    subprocess.run([compiler,"-std=c++17","-O3","-ffp-contract=off","-fno-fast-math",
                    str(SOURCE/"lightbox.cpp"),"-o",str(exe)],check=True)
    return exe


def surfaces(part):
    stream=[]
    for (k,_),group in sorted(part.mesh.triangles().items()):
        if k<0:
            continue
        name,tint=part.mesh.materials[k]
        colours=np.power(np.asarray(tint),1.53)
        multiplier=3.1 if name.startswith("MI_Emissive_") else 0.
        surface=np.broadcast_to(np.r_[colours,multiplier],(len(group),4))
        stream.append(np.column_stack((group.reshape(-1,9),surface)))
    return np.concatenate(stream).astype("<f4")


def render(exe, index, resolution, samples):
    back,front,lamps,ambient,power=rooms.build(index)
    solid,near=surfaces(back),surfaces(front)
    header=struct.pack("<6i6f",index,resolution,samples,len(solid),len(near),len(lamps),
                       rooms.WIDTH,rooms.DEPTH,rooms.HEIGHT,*ambient)
    raw=subprocess.run([exe], input=header+np.asarray(lamps,dtype="<f4").tobytes()+
                       solid.tobytes()+near.tobytes(),stdout=subprocess.PIPE,check=True)
    data=np.frombuffer(raw.stdout,dtype="<f4").reshape(2,resolution,resolution,4)
    if not np.isfinite(data).all() or data.min()<0.:
        raise ValueError("Invalid bay radiance")
    if data[0,:,:,3].min()<1. or not .02<data[1,:,:,3].mean()<.85:
        raise ValueError(f"Open wall or invalid foreground in bay {index}")
    return data,power,len(solid),len(near)


def colour(surface,power,layer,pad):
    rgb=surface[:,:,:3]
    opacity=surface[:,:,3]
    if layer:
        # All mips must see the object's true edge colour, including the
        # transparent pixels around fine leaves, handles and suspension rods.
        points=distance_transform_edt(opacity==0.,return_distances=False,return_indices=True)
        rgb=rgb[points[0],points[1]]
    light=rgb*power
    linear=light/(1.+light)
    # Suppress subpixel area-shadow noise while retaining etched highlights.
    soft=gaussian_filter(linear,(.81,.81,0.))
    same=np.max(abs(soft-linear),axis=2,keepdims=True)
    linear+=(soft-linear)*(.91*np.clip(1.-same/.113,0.,1.))
    srgb=np.where(linear<=.0031308,12.92*linear,1.055*linear**(1./2.4)-.055)
    rgba=np.dstack((srgb,opacity))
    image=np.uint8(np.rint(255.*np.clip(rgba,0,1)))
    return np.pad(image,((pad,pad),(pad,pad),(0,0)),mode="edge")


def bake(dest,cell=CELL,samples=3):
    pad=cell//32
    if cell not in (64,128,256,CELL) or not 1<=samples<=10:
        raise ValueError("Unsupported bake settings")
    dest.mkdir(exist_ok=True,parents=True)
    pixels=np.empty((2,4*cell,4*cell,4),np.uint8)
    inventory=[]
    with TemporaryDirectory() as scratch:
        exe=compile_renderer(scratch)
        for i,title in enumerate(rooms.NAMES):
            image,power,a,b=render(exe,i,cell-2*pad,samples)
            x,y=cell*(i%4),cell*(i//4)
            for j in range(2):
                pixels[j,y:y+cell,x:x+cell]=colour(image[j],power,j,pad)
            coverage=float(image[1,:,:,3].mean())
            inventory.append(dict(id=i,title=title,back=a,front=b,coverage=round(coverage,6)))
            print(f"{i:02d} {title}: {a+b} faces, {coverage:.2%} foreground",flush=True)
    files={}
    for i,name in enumerate(IMAGES):
        path=dest/(name+".png")
        im=Image.fromarray(pixels[i])
        if not i: im=im.convert("RGB")
        im.save(path,compress_level=6)
        files[name]=sha256(path.read_bytes()).hexdigest()
    receipt=dict(schema="meridian_bays_v1",cell=cell,pad=pad,grid=[4,4],
                 shape=[rooms.WIDTH,rooms.DEPTH,rooms.HEIGHT],separation=rooms.NEAR,
                 samples=samples**2,rooms=inventory,files=files)
    (dest/"glazing.json").write_text(json.dumps(receipt,indent=2)+"\n")
    return receipt


def main():
    args=argparse.ArgumentParser(description=__doc__)
    choice=args.add_mutually_exclusive_group(required=True)
    choice.add_argument("--output",type=Path)
    choice.add_argument("--publish",action="store_true")
    args.add_argument("--cell",type=int,default=CELL)
    args.add_argument("--samples",type=int,default=3)
    opt=args.parse_args()
    if opt.publish and (opt.cell!=CELL or opt.samples<3):
        args.error("Use --output for test sizes")
    bake(DEST if opt.publish else opt.output,opt.cell,opt.samples)


if __name__=="__main__":
    main()

