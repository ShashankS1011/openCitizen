"""Measure UV quality on source geometry and estimate Nanite storage errors.

Reports cover UV0 on visible source triangles. The storage simulations hold
geometry fixed. They do not model mesh simplification or the fallback LOD.
Run on one or more visible GLBs or directories. Collision files are excluded.
"""
from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path
import struct

import numpy as np


def sections(path):
    raw=path.read_bytes()
    end=20+struct.unpack_from("<I",raw,12)[0]
    doc=json.loads(raw[20:end])
    def array(index):
        a=doc["accessors"][index]
        v=doc["bufferViews"][a["bufferView"]]
        kind=np.dtype({5126:"<f4",5125:"<u4",5123:"<u2",5121:"u1"}[a["componentType"]])
        size={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}[a["type"]]
        if v.get("buffer",0) or a.get("sparse") or a.get("normalized"):
            raise ValueError(f"Unsupported input stream on {path}")
        return np.ndarray((a["count"],size),kind,raw,end+8+v.get("byteOffset",0)+a.get("byteOffset",0),
                          (v.get("byteStride",kind.itemsize*size),kind.itemsize))
    for model in doc["meshes"]:
        for q in model["primitives"]:
            if q.get("mode",4)!=4 or "indices" not in q:
                raise ValueError(f"Expected indexed triangles in {path}")
            name=doc["materials"][q["material"]]["name"] if "material" in q else "(unnamed)"
            keys=q["attributes"]
            yield name,array(q["indices"]).reshape(-1,3),array(keys["POSITION"]),(
                  array(keys["TEXCOORD_0"]) if "TEXCOORD_0" in keys else None)


def nanite_uv(tex, bits=14):
    """Round-to-nearest on the 5.8 uniform [0,1] interval, exponent above."""
    coords=np.asarray(tex,dtype=np.float64)
    mag=np.abs(coords)
    step=np.exp2(np.floor(np.log2(np.maximum(mag,1.)))-bits)
    return np.copysign(np.floor(mag/step+.5)*step,coords)


def det(q):
    a,b=q[:,1]-q[:,0],q[:,2]-q[:,0]
    return a[:,0]*b[:,1]-a[:,1]*b[:,0]


def measure(path):
    groups=collections.defaultdict(collections.Counter)
    for name,idx,xyz,uv in sections(path):
        g=groups[name]
        g["triangles"]+=len(idx)
        if uv is None:
            g["missing_uv"]+=len(idx)
            continue
        if not np.isfinite(xyz).all() or not np.isfinite(uv).all():
            raise ValueError(f"Nonfinite input {path} / {name}")
        for start in range(0,len(idx),65536):
            i=idx[start:start+65536]
            p=xyz[i].astype(float)
            u=uv[i].astype(float)
            area=.5*np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
            d=det(u)
            valid=(area>1.e-12)&(np.abs(d)>1.e-16)
            g["area_m2"]+=float(area.sum())
            g["flat_xyz"]+=int((area<=1.e-12).sum())
            g["flat_uv"]+=int((np.abs(d)<=1.e-16).sum())
            g["flat_m2"]+=float(area[~valid].sum())
            for kind,v in (("nanite",nanite_uv(u)),("half",u.astype("f2").astype(float))):
                after=det(v)
                flat=valid & (after==0.)
                flipped=valid & (d*after<0.)
                distorted=valid & (np.abs(d-after)>.20*np.abs(d))
                g[kind+"_flat"]+=int(flat.sum())
                g[kind+"_reversed"]+=int(flipped.sum())
                g[kind+"_flat_m2"]+=float(area[flat].sum())
                g[kind+"_distorted"]+=int(distorted.sum())
                g[kind+"_distorted_m2"]+=float(area[distorted].sum())
    return groups


def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("sources",nargs="+",type=Path)
    arg.add_argument("--report",type=Path)
    args=arg.parse_args()
    totals=collections.Counter()
    results={}
    for src in args.sources:
        for path in sorted(src.glob("*.glb")) if src.is_dir() else [src]:
            if path.stem.endswith("_c"):
                continue
            sections_=measure(path)
            results[str(path)]=sections_
            m=collections.Counter()
            for row in sections_.values():
                m.update(row)
            print(path.stem,m["triangles"],"src",m["flat_uv"],"missing",m["missing_uv"],
                  "nanite",m["nanite_flat"],"half",m["half_flat"],"sq.m",
                  round(m["nanite_flat_m2"],3),"/",round(m["area_m2"],1),flush=True)
            totals.update(m)
    if not results:
        raise ValueError("No meshes")
    print("Total",dict(totals))
    if args.report:
        args.report.write_text(json.dumps(dict(total=totals,files=results),indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    main()
