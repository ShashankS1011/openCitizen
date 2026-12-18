"""Project two-way continuous service lanes onto the street triangles.

A crosswalk in the earlier graph is an intention. Crossings and dropped
curbs on the published mesh lie past the miter of the two roads. Measure
both paths from the actual deck, including roads that change grade.
"""
from __future__ import annotations
import math
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from ..street_surface import StreetNetwork
from . import plan as p


@dataclass(frozen=True)
class Line:
    name:str
    corners:tuple
    vehicles:int
    kph:float
    directions:tuple=(1,-1)
    stop:tuple=()
    axis:int=-1


LINES=(
    Line("archives",((640,880),(280,880),(280,1120),(640,1120)),7,32.,stop=p.VAN,axis=0),
    Line("courts",((400,640),(400,1000),(520,1000),(520,640)),6,33.,axis=1),
    Line("dispatch",((-80,280),(-80,400),(-320,400),(-320,280)),6,29.,stop=p.DEPOT),
    Line("evening",((-320,760),(-320,880),(-200,880),(-200,760)),3,22.,directions=(1,)),
)
# Offset the service from the junction at open. Both crossing boxes
# must be empty even with the full margin for a cold-start red light.
PHASES={"archives_out":18.8,"archives_in":84.2,"courts_out":38.8,"courts_in":109.5,
        "dispatch_out":32.,"dispatch_in":57.,"evening_out":19.}
SPACING=.52
NAMES=("mn_stair_stone","mn_street_road","mn_sidewalk_curb","mn_retaining_wall","mn_drain_grate",
       "mn_road_marking","tactile_yellow")
ZEBRA=2.25


def unit(v):
    v=np.asarray(v,dtype=float)
    return v/np.linalg.norm(v,axis=-1,keepdims=True)


def right(v):
    return np.stack((v[...,1],-v[...,0]),axis=-1)


def side(d):
    return 4.731 if d>16. else 2.897


def ease(x):
    t=np.clip(x,.0,1.)
    return t*t*t*(10-t*(15-t*6))


class Pavement:
    def __init__(self):
        chunks=p.chunks()
        self.network=StreetNetwork(chunks)
        self.streets={}
        self.by_point={}
        for tile in chunks:
            for segment in tile["streets"]:
                a,b=tuple(segment["p0"]),tuple(segment["p1"])
                self.by_point[a[:2]]=a
                self.by_point[b[:2]]=b
                self.streets[a,b]=self.streets[b,a]=segment
        self.surfaces=[]
        self.bounds=None

    def segment(self,start,end):
        """Follow the existing streets along one cardinal edge."""
        a,b=self.by_point[start],self.by_point[end]
        v=unit(np.subtract(b[:2],a[:2]))
        coords=[]
        for x in self.by_point.values():
            u=np.subtract(x[:2],a[:2])
            if abs(u@right(v))<.011 and -.002<u@v<math.dist(start,end)+.002:
                coords.append(x)
        coords.sort(key=lambda q:math.dist(start,q[:2]))
        widths=set()
        for u,w in zip(coords,coords[1:]):
            if (u,w) not in self.streets:
                raise ValueError(f"Missing street {u} to {w}")
            road=self.streets[u,w]
            if road["is_stair"] or road["is_bridge"]:
                raise ValueError(f"Road unsuitable for street service {u}")
            widths.add(road["width_m"])
        if len(widths)!=1:
            raise ValueError(f"Varying width {widths} in {start,end}")
        return v,widths.pop()

    def face(self,points,material,collide=True):
        if material in (1,2) and collide:
            for j in range(1,len(points)-1):
                self.surfaces.append((points[0],points[j],points[j+1]))

    def sample(self,coord,curbs=False):
        pts=np.asarray(coord).reshape((-1,2))
        mn=pts.min(0)-32
        mx=pts.max(0)+32
        if self.bounds is None or np.any(self.bounds[0]>mn) or np.any(self.bounds[1]<mx):
            self.bounds=mn-2,mx+2
            self.surfaces.clear()
            seen=set()
            for (a,b),road in self.streets.items():
                if a>b:continue
                if (a[0]<self.bounds[0][0] or a[1]<self.bounds[0][1] or
                    a[0]>self.bounds[1][0] or a[1]>self.bounds[1][1]):continue
                self.network.emit(self,road,dict(zip(NAMES,range(len(NAMES)))))
            t=np.array(self.surfaces)
            u,v=t[:,1]-t[:,0],t[:,2]-t[:,0]
            det=np.cross(u,v)[:,2]
            keep=np.abs(det)>1.e-8
            self.packed=(t[keep,0],u[keep],v[keep],det[keep],t[keep,:,:2].min(1),t[keep,:,:2].max(1))
        floor=[]
        A,U,V,D,Low,High=self.packed
        for start in range(0,len(pts),64):
            group=pts[start:start+64]
            pick=np.all((Low<=group.max(0)+.0002)&(High>=group.min(0)-.0002),axis=1)
            a,u,v,d=A[pick],U[pick],V[pick],D[pick]
            x,y=(group[:,None]-a[None,:,:2]).transpose(2,0,1)
            b=(x*v[:,1]-y*v[:,0])/d
            c=(y*u[:,0]-x*u[:,1])/d
            h=a[:,2]+b*u[:,2]+c*v[:,2]
            hit=(b>-.00001)&(c>-.00001)&(b+c<1.00001)
            q=np.max(np.where(hit,h,-1.e3),axis=1,initial=-1.e3)
            if q.min()<-100.:
                raise ValueError(f"No street at {group[q.argmin()].round(4)}")
            floor.extend(q)
        return np.asarray(floor).reshape(np.shape(coord)[:-1])


def arc(start,v,end,w,control):
    count=max(2,round(math.dist(start,end)*2.1/SPACING))
    g=np.linspace(.0,1.,count)[:,None]
    j=1.-g
    return j**3*start+3*j*j*g*(start+control*v)+3*j*g*g*(end-control*w)+g**3*end


def schedule(streets,line,sense=1):
    corners=line.corners[::sense]
    spans=[streets.segment(a,b)for a,b in zip(corners,(*corners[1:],corners[0]))]
    bows=[]
    for j,node in enumerate(corners):
        v,h=spans[j-1]; w,k=spans[j]
        r=5.066 if min(h,k)<16. else 7.816
        if right(v)@w<.0:
            r+=side(h)+side(k)
        corner=node+right(v)*side(h)+right(w)*side(k)
        if sense==-1 and line.name=="courts" and node[1]==1000:
            corner[1]-=.62
        bows.append(arc(corner-v*r,v,corner+w*r,w,r*.55228475))
    portions=[]
    for j,(v,width) in enumerate(spans):
        bend=bows[j]
        a,b=bend[-1],bows[(j+1)%len(bows)][0]
        span=math.dist(a,b)
        pts=np.linspace(a,b,math.ceil(span*1.9/SPACING)+1)
        # The loading hatch opens only on the curb side. A straight
        # docking face leaves the van parallel to the pavement.
        if j==0 and line.stop and sense==1:
            stop=np.array(line.stop)
            drop=np.abs((pts-stop)@v)
            shift=(stop-a)@right(v)
            pts+=ease((25.-drop)/18.1)[:,None]*right(v)*shift
        # Fixed ballast at the edge of the old wayfinding stand and
        # the Capitol fork flare remain in the published curb mesh.
        # Use the clear half of each lane through the whole pinch.
        portions.extend((bend[:-1],pts[:-1]))
    rough=np.concatenate((*portions,bows[0][:1]))
    if line.name=="dispatch":
        x=rough[:,0]
        normal=ease((x+193.)/37.)*ease((-87.-x)/32.)*(rough[:,1]>389)
        rough[:,1]+=(1.71 if sense==1 else 6.04)*normal
        if sense==-1:
            y=rough[:,1]
            rough[:,0]+=2.39*ease((y-298.)/27.)*ease((387.-y)/21.)*(x>-90.)
    dist=np.r_[.0,np.linalg.norm(np.diff(rough,axis=0),axis=1).cumsum()]
    n=math.ceil(dist[-1]/SPACING)
    lengths=np.linspace(.0,dist[-1],n+1)[:-1]
    points=np.stack([np.interp(lengths,dist,axis)for axis in rough.T],axis=1)
    stop_index=-1
    if line.stop and sense==1:
        i=np.linalg.norm(points-line.stop,axis=1).argmin()
        points[i]=line.stop
        stop_index=int(i)
    start=np.roll(points,1,axis=0)
    edge=points-start
    tangents=unit(np.roll(points,-1,axis=0)-start)
    normal=right(tangents)
    wheels=np.stack([points+j*p.AXLE*tangents+k*p.GAUGE*normal for j in (-1,1)for k in (-1,1)],axis=1)
    track=np.concatenate((points[:,None],wheels),axis=1)
    z=streets.sample(track)
    # Body height at the mean axle datum. Preserve individual contact
    # heights for independent tyre travel over the crowned intersection.
    points=np.c_[points,z[:,1:].mean(axis=1)]
    lengths=np.r_[.0,np.linalg.norm(np.diff(points,axis=0),axis=1).cumsum()]
    total=lengths[-1]+math.dist(points[0],points[-1])
    gates=[]
    if line.axis!=-1:
        for f,k in enumerate(p.SIGNALS):
            i=int(np.linalg.norm(points[:,:2]-k[:2],axis=1).argmin())
            if np.linalg.norm(points[i,:2]-k[:2])>5.:
                raise ValueError(f"Signal not on lane {k}")
            gate=lengths[i]+(k[:2]-points[i,:2])@tangents[i]
            gates.append(dict(signal=f,distance=round(gate,4)))
    def fmt(v):return round(float(v),5)
    packed=np.column_stack((points,tangents,z[:,1:])).round(5).tolist()
    path=dict(id=line.name+("_out" if sense>0 else "_in"),samples=packed,
              length_m=fmt(total),stop=stop_index,axis=line.axis,gates=gates,
              vehicles=line.vehicles if sense>0 else line.vehicles-1,kph=line.kph)
    path["offset"]=PHASES[path["id"]]
    return path


def routes(streets=None):
    streets=streets or Pavement()
    return [schedule(streets,line,sense)for line in LINES for sense in line.directions]

