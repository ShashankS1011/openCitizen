"""Fit the low-elevation card depth shear to the native triangle silhouettes."""
from __future__ import annotations
import ctypes as ct
import math

import numpy as np

from native import abi, COUNTS


def fit(params):
    """Regress projected area and vertical centroid for each density tier."""
    lib=abi()
    p,i,d=ct.c_void_p,ct.c_int,ct.c_double
    lib.measure_angle.argtypes=[p,i,p,i,p,p,d,d,d,i,ct.c_float,p]
    lib.measure_angle.restype=i
    vertices,indices,roots=params[:3]
    vertices=np.require(vertices,dtype=np.float32,requirements="C")
    indices=np.require(indices,dtype=np.uint32,requirements="C")
    counts=np.require(COUNTS,dtype=np.int32,requirements="C")
    roots=np.require(roots,dtype=np.float64,requirements="C")
    if vertices.shape!=(len(vertices),8) or roots.shape!=(97,7):
        raise ValueError("Unexpected source shape for slant calibration")
    results=np.empty((8,4),np.float64)
    angles=[]
    samples=[]
    for angle in (1.,2.,3.,5.,7.,10.):
        for view in range(4):
            r=lib.measure_angle(vertices.ctypes.data,len(vertices),indices.ctypes.data,indices.size,
                roots.ctypes.data,counts.ctypes.data,math.radians(view*90.),0.,
                math.radians(angle),256,.01,results.ctypes.data)
            if r:raise ValueError(f"Bad calibration geometry ({r})")
            angles.append(angle)
            samples.append(np.round(np.column_stack((results[:,0]/results[:,1],results[:,2:4])),7))
    t=np.radians(angles)
    fits=[]
    for target,centre,base in np.array(samples).transpose(1,2,0):
        x=np.tan(t)/target
        y=1.-1./target
        k=np.dot(x,y)/np.dot(x,x)
        delta=base*(1.+k*np.tan(t))-centre
        slope=k*np.sin(t)
        pivot=np.dot(delta,slope)/np.dot(slope,slope)
        if not (0.<k<8. and 0.<pivot<1.):raise ValueError("Invalid depth shear")
        fits.append((round(k,3),round(pivot,3)))
    return fits


def emit(path,fits,profiles):
    out=["// Optional upright-height, depth-sheared card model from slant.py.",
         "// Offset along the local tangent towards eye by (pivot-z)*k*group.width.",
         "// z, pivot and offsets are in unscaled card metres. Valid up to ~10 deg.",
         "#pragma once","","namespace planet::grass::cards {",
         "struct Slant { float k, pivot; };",
         "inline constexpr Slant byElevation[3][8] = {"]
    for profile,rows in zip(profiles,fits):
        out.append("    { // "+profile["key"])
        for k,p in rows:out.append(f"        {{{k:.3f}f,{p:.3f}f}},")
        out.append("    },")
    out+=["};","} // namespace planet::grass::cards",""]
    path.write_text("\n".join(out))
