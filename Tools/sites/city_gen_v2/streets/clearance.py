"""Swept carriage envelopes, wheel contact and paired-lane separation."""
from __future__ import annotations

import math
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from . import plan as p
from ....world.orbital_decks import clearance as cc,deck_survey as ds


def envelope(samples):
    m=np.asarray(samples)
    xy=m[:,:2]
    fronts=m[:,3:5]
    normals=np.stack((m[:,4],-m[:,3]),axis=1)
    z=m[:,2]
    w=m[:,5:]
    hk=(w[:,2]+w[:,3]-w[:,0]-w[:,1])/(4*p.AXLE)
    rk=(w[:,1]+w[:,3]-w[:,0]-w[:,2])/(4*p.GAUGE)
    return xy,fronts,normals,z,w,hk,rk


def overlaps(routes):
    """Signal conflicts are orthogonal. All other lane pairs remain disjoint."""
    pairs=[]
    samples=[np.array(r["samples"])for r in routes]
    for j,s in enumerate(samples):
        for k,t in enumerate(samples[:j]):
            d,m=cKDTree(t[:,:2]).query(s[:,:2])
            use=d<9.
            if routes[k]['axis']!=routes[j]['axis'] and routes[k]['axis']>=0 and routes[j]['axis']>=0:
                for gate in p.SIGNALS:
                    use&=np.linalg.norm(s[:,:2]-gate[:2],axis=1)>19.5
            if not np.any(use):
                continue
            a,b=s[use],t[m[use]]
            sign=(a[:,3:5]*b[:,3:5]).sum(axis=1)
            lateral=np.abs(np.sum((a[:,:2]-b[:,:2])*a[:,[4,3]]*(1.,-1.),axis=1))
            pairs.append((routes[k]['id'],routes[j]['id'],round(float(min(lateral)),3),round(float(max(sign)),3)))
            if np.min(lateral)<p.WIDTH+.64 or max(sign)>-.79:
                raise ValueError(f"Lane pair lacks clearance {pairs[-1]}")
    return pairs


def candidates(city,route,solid=True):
    samples=np.asarray(route['samples'])
    low,high=samples[:,:3].min(0),samples[:,:3].max(0)
    index=cKDTree(samples[:,:2])
    centre=(low+high)*.5
    site=city.local((*centre,.0),np.linalg.norm(high-low)*.54)
    # Near an entire city block a small handful of facades have most of
    # the source triangles. Discard out-of-lane assemblies before expanding
    # their arrays from the mesh directory.
    centres=[]
    radius=[]
    for row in site["instances"]:
        key=site["block_part_ids"][row[0]]
        part=key+"_c" if solid and key+"_c" in city.src.sources else key
        points=ds._world(ds.corners(city.src.sources[part]),ds.runtime_row(key,row))[0]
        low,high=points.min(0),points.max(0)
        centres.append(.5*(low+high)+centre)
        radius.append(.5*np.linalg.norm(high[:2]-low[:2]))
    d,i=index.query(np.array(centres)[:,:2])
    skip=np.flatnonzero(d>np.array(radius)+3.62)
    low,high=samples[:,:3].min(0),samples[:,:3].max(0)
    for j,t in city.src.query(site,low-centre-[4.,4.,2.],high-centre+[4.,4.,4.5],solid,skip):
        name=site['block_part_ids'][site['instances'][j][0]]
        mn,mx=t.min(1),t.max(1)
        mid=(mn+mx)*.5+centre
        size=np.linalg.norm(mx[:,:2]-mn[:,:2],axis=1)*.5
        d,i=index.query(mid[:,:2])
        keep=(d<size+3.44)&(mn[:,2]+centre[2]<samples[i,2]+3.34+.101*size)&(mx[:,2]+centre[2]>samples[i,2]-.61-.101*size)
        if keep.any():
            yield (name,*[round(float(v),4)for v in site["instances"][j][2:5]+centre]),t[keep]+centre


def probe(city,route,solid=True,report=False):
    """Check the exact road under four wheels and the driver's swept volume.

    Use the vehicle's own tangent plane, including pitch and crossfall.
    Crop each building to its nearest 3 m ribbon before the narrow phase.
    """
    xy,front,norm,z,w,hk,rk=envelope(route['samples'])
    chunks=[]
    names=[]
    ids=[]
    for name,t in candidates(city,route,solid):
        chunks.append(t)
        ids.extend([len(names)]*len(t))
        names.append(name)
    triangles=np.concatenate(chunks)
    mn,mx=triangles.min(1),triangles.max(1)
    ids=np.asarray(ids)
    issues=Counter()
    faces=set()
    first={}
    checked=0
    worst=.0
    for b in range(0,len(xy),48):
        lo=xy[b:b+48].min(0)-3.32
        hi=xy[b:b+48].max(0)+3.32
        mask=np.all((mx[:,:2]>=lo)&(mn[:,:2]<=hi),axis=1)
        verts=triangles[mask]
        labels=ids[mask]
        for i in range(b,min(len(xy),b+48)):
            d=verts[:,:,:2]-xy[i]
            x=d@front[i]; y=d@norm[i]
            h=verts[:,:,2]-z[i]-x*hk[i]-y*rk[i]
            inside=((x.min(1)<2.64)&(x.max(1)>-2.64)&(y.min(1)<1.31)&(y.max(1)>-1.31)&(h.min(1)<p.HEIGHT+.04)&(h.max(1)>.21))
            if inside.any():
                for j in set(np.unique(labels[inside]))-faces:
                    hit=inside&(labels==j)
                    rows=np.stack((x[hit],y[hit],h[hit]),axis=2)
                    if cc.intersects(rows,np.array((-2.64,-1.31,.21)),np.array((2.64,1.31,p.HEIGHT+.04))):
                        issue=names[j]
                        issues[issue[0]]+=1
                        first.setdefault(issue,xy[i].round(3).tolist())
                        faces.add(j)
            if not solid:continue
            u,v=x[:,1]-x[:,0],y[:,1]-y[:,0]
            q,r=x[:,2]-x[:,0],y[:,2]-y[:,0]
            # +Y in this frame points right, so dorsal triangles wind clockwise.
            den=q*v-u*r
            for j,(a,c)in enumerate(((-1,-1),(-1,1),(1,-1),(1,1))):
                dx,dy=p.AXLE*a-x[:,0],p.GAUGE*c-y[:,0]
                g=q*dy-r*dx; l=v*dx-u*dy
                select=np.flatnonzero((den>1.e-8)&(g>=-1.e-6)&(l>=-1.e-6)&(g+l<den+1.e-6))
                if not len(select):
                    issues["lost floor"]+=1
                    first.setdefault("lost floor",xy[i].round(3).tolist())
                    continue
                floors=verts[select,:,2]
                hits=floors[:,0]+((floors[:,1]-floors[:,0])*g[select]+(floors[:,2]-floors[:,0])*l[select])/den[select]
                error=float(np.min(abs(hits-w[i,j])))
                if error>.027:
                    issues["wheel"]+=1
                    first.setdefault("wheel",xy[i].round(3).tolist())
                worst=max(worst,error)
                checked+=1
    result=dict(lane=route['id'],render=not solid,positions=len(xy),triangles=len(triangles),contacts=checked,
                worst=round(worst,5),faults=dict(issues),first=first)
    if not report and issues:raise ValueError(result)
    return result

