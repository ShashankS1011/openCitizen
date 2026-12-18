#!/usr/bin/env python3
"""Build the 24 stable Arden square-patch GLBs. Pure CPU, Python 3 and NumPy."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import arden_fullfield as contract

sys.path.insert(0,str(contract.ROOT/"Tools/assets"))
from build_arden_grass_patches import LAYOUT, read_glb, encode_glb


def read_native(key,base,flat=False):
    relative=contract.routes(key,1)[0]
    source=base/(relative.name if flat else relative)
    if hashlib.sha256(source.read_bytes()).hexdigest()!=contract.SCANS[key][5]:
        raise ValueError(f"Expected the original, ungrouped VarA opaque scan at {source}")
    attr,idx=read_glb(source)
    if (len(attr["POSITION"]),len(idx)//3)!=contract.SCANS[key][3:5]:
        raise ValueError(f"{source} geometry has changed")
    return attr,idx


def make_records(key,d,source):
    attrs,indices=source
    pos=attrs["POSITION"]
    raw_height=float(np.ptp(pos[:,1]))
    roots=contract.placements(key,d,raw_height)
    scan,material_source,target,file=contract.routes(key,d)
    label=target.rsplit("/",1)[1]
    n,v=len(roots),len(pos)
    rec=dict(key=key,level=d,roots=n,layers=list(contract.counts(d)),
             source=material_source,target=target,file=file,
             vertices=n*v,triangles=n*len(indices)//3,placements=roots,
             sources=[dict(file=scan.name,count=n,sha256=contract.SCANS[key][5],
                           triangles=len(indices)//3,vertices=v,height_m=raw_height)])
    return rec


def combine(source,rec):
    attrs,idx=source
    pos=attrs["POSITION"]
    n,v=rec["roots"],len(pos)
    # Preserve every UV, vertex colour including normalised U16 alpha, and triangle.
    out={k:np.empty((n*v,a.shape[1]),dtype=a.dtype) for k,a in attrs.items()}
    faces=np.empty(n*len(idx),dtype="<u4")
    for i,p in enumerate(rec["placements"]):
        c,s=math.cos(p["yaw_rad"]),math.sin(p["yaw_rad"])
        rot=np.array(((c,0.,s),(0.,1.,0.),(-s,0.,c)))
        scale=np.array((p["lateral"],p["upright"],p["lateral"]))
        rows=slice(i*v,(i+1)*v)
        out["POSITION"][rows]=(pos*scale)@rot.T+p["anchor_m"]
        normal=(attrs["NORMAL"]/scale)@rot.T
        lengths=np.linalg.norm(normal,axis=1,keepdims=True)
        if np.any(lengths<1.e-6):
            raise ValueError("Original tuft has a degenerate normal")
        out["NORMAL"][rows]=normal/lengths
        for k in ("TEXCOORD_0","COLOR_0"):out[k][rows]=attrs[k]
        faces[i*len(idx):(i+1)*len(idx)]=idx.astype("<u4")+np.uint32(i*v)
    return out,faces


def atomic(path,data):
    temp=path.with_suffix(path.suffix+".partial")
    try:
        temp.write_bytes(data)
        os.replace(temp,path)
    finally:
        if temp.exists():temp.unlink()


def write(root,source,record):
    out,faces=combine(source,record)
    size=np.ptp(out["POSITION"],axis=0)
    blob=encode_glb(record["file"][:-4],out,faces)
    record.update(size_m=size.tolist(),bottom_m=float(out["POSITION"][:,1].min()),
                  sha256=hashlib.sha256(blob).hexdigest(),bytes=len(blob))
    atomic(root/record["file"],blob)


def build(base,root,flat=False,estimate=False,levels=None):
    start=time.perf_counter()
    scans={key:read_native(key,base,flat) for key in contract.SCANS}
    levels=sorted(set(levels or range(1,9)))
    if not estimate:root.mkdir(parents=True,exist_ok=True)
    records=[make_records(key,d,scans[key]) for d in levels for key in contract.SCANS]
    triangles=sum(m["triangles"] for m in records)
    vertices=sum(m["vertices"] for m in records)
    print(f"{len(records)} meshes, {vertices:,} vertices, {triangles:,} triangles, "
          f"{(vertices*40+triangles*12)/(1<<20):.1f} MiB GLB payload",flush=True)
    if estimate:return records
    for record in records:
        write(root,scans[record["key"]],record)
        print(f"{record['file']}  {record['roots']} plants  {record['triangles']:,} triangles",flush=True)
    result=dict(version=contract.VERSION,plan=contract.plan(),levels=levels,patches=records)
    atomic(root/"manifest.json",(json.dumps(result,indent=1,allow_nan=False)+"\n").encode())
    print(f"Finished in {time.perf_counter()-start:.1f}s. Manifest at {root/'manifest.json'}")
    return records


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source-root",type=Path,default=contract.INPUT)
    cli.add_argument("--flat-sources",action="store_true",help="Read 3 VarA files from one directory")
    cli.add_argument("--output",type=Path,default=contract.OUTPUT)
    cli.add_argument("--estimate",action="store_true",help="Only read inputs and report costs")
    cli.add_argument("--levels",nargs="+",type=int,choices=range(1,9))
    a=cli.parse_args()
    build(a.source_root,a.output,a.flat_sources,a.estimate,a.levels)


if __name__=="__main__":main()

