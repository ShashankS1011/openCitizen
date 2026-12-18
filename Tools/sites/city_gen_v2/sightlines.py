"""Eye-level segment checks against closed and open triangle meshes."""
from __future__ import annotations

import math

import numpy as np


def hit_fraction(triangles,a,b):
    """First double-sided hit strictly inside [a,b], ignoring coplanar faces."""
    low,high=np.minimum(a,b),np.maximum(a,b)
    mask=np.all((triangles.min(axis=1)<=high)&(triangles.max(axis=1)>=low),axis=1)
    if not mask.any():
        return math.inf
    t=np.asarray(triangles[mask],dtype=np.float64)
    d=np.subtract(b,a)
    v=t[:,1]-t[:,0]
    w=t[:,2]-t[:,0]
    n=np.cross(d,w)
    det=np.einsum("ij,ij->i",v,n)
    active=np.abs(det)>1.e-10
    inv=np.divide(1.,det,where=active,out=np.zeros_like(det))
    p=a-t[:,0]
    u=inv*np.einsum("ij,ij->i",p,n)
    q=np.cross(p,v)
    z=inv*np.einsum("ij,ij->i",w,q)
    h=inv*(q@d)
    active&=(u>=-1.e-7)&(h>=-1.e-7)&(u+h<=1.0000001)&(z>1.e-6)&(z<.999999)
    return float(np.min(z[active],initial=math.inf))


def obstruction(src,site,a,b,collision=False):
    first=math.inf
    key=None
    for i,t in src.query(site,np.minimum(a,b),np.maximum(a,b),collision):
        pid=site["block_part_ids"][site["instances"][i][0]] if i>=0 else "docked_car"
        if not collision and pid.endswith("_glass"):
            continue
        f=hit_fraction(t,a,b)
        if f<first:
            first=f
            key=(i,pid,tuple(round(x,4) for x in np.add(a,np.subtract(b,a)*f)))
    return key
