"""Independent clearance checks on the exported, matched collision binaries.

These checks model a capsule as a conservative 0.42 m radius around a
walkable floor. A 34 cm player has 8 cm registration tolerance. This is
an offline guard, not a substitute for a cooked CharacterMovement walk.
"""
from __future__ import annotations

import json
import math

import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage

from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from . import assembly,layout

PILOTS=("mn_00047","mn_00118","mn_00121","mn_00060")
LANES={
    "step":((.0,-11.965),(.0,-8.113),(2.587,-7.448),(3.48,-6.606),(3.48,2.975)),
    "block":((9.6,-10.55),(9.6,-8.373),(9.6,-6.676),(9.6,1.21)),
    "deco":((1.3,-8.75),(1.344,-6.826),(2.699,-5.352),(2.862,-4.179),(2.862,1.946),(2.862,3.646)),
}


def _clip(polygon,z,sign):
    points=[]
    old=polygon[-1]
    d=(old[2]-z)*sign
    for v in polygon:
        q=(v[2]-z)*sign
        if q*d<0:
            points.append(old+(v-old)*(d/(d-q)))
        if q>=0:
            points.append(v)
        old,d=v,q
    return np.asarray(points)


class Deck:
    """Orthographic ground and headroom projection of a narrow vertical strip."""

    def __init__(self,triangles,z=.0,pitch=.025):
        low,high=z+.18,z+2.00
        t=triangles
        minima=t[:,:,2].min(1)
        maxima=t[:,:,2].max(1)
        down=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        up=down[:,2]>.9*np.linalg.norm(down,axis=1)
        deck=up&(minima>z-.12)&(maxima<z+.191)
        wall=(minima<high)&(maxima>low)
        whole=wall&(minima>=low)&(maxima<=high)
        self.factor=np.array([1./pitch,-1./pitch])
        self.centre=np.ceil((np.max(np.abs(t[:,:,:2]),axis=(0,1))+1.)/pitch).astype(int)
        shape=tuple(self.centre*2+1)

        def raster(mask,edges=()):
            image=Image.new("1",shape,0)
            pen=ImageDraw.Draw(image)
            xy=t[mask,:,:2]*self.factor+self.centre
            for row in np.rint(xy).astype(int).reshape(-1,6).tolist():
                pen.polygon(row,fill=1)
            for face in edges:
                if face[:,2].min()<low:
                    face=_clip(face,low,1)
                if len(face)>2 and face[:,2].max()>high:
                    face=_clip(face,high,-1)
                if len(face)>2:
                    points=face[:,:2]*self.factor+self.centre
                    pen.polygon(np.rint(points).astype(int).ravel().tolist(),fill=1)
            return np.asarray(image)

        self.pitch=pitch
        self.clearance=ndimage.distance_transform_edt(~raster(whole,t[wall&~whole]))*pitch
        self.labels,_=ndimage.label((self.clearance>=.42)&raster(deck))

    def pixel(self,x,y):
        return tuple(np.rint(np.array((x,y))*self.factor+self.centre).astype(int)[::-1])

    def island(self,x,y):
        return int(self.labels[self.pixel(x,y)])

    def check(self,island,x,y):
        index=self.pixel(x,y)
        c=float(self.clearance[index])
        if not island or self.labels[index]!=island:
            raise ValueError(f"Blocked or isolated at {x:.3f},{y:.3f} clearance={c:.3f}")
        return c

    def area(self,island):
        return float((self.labels==island).sum()*self.pitch**2)


def w3(data):
    """Three exact stair-height profiles plus the west flat on the upper landing."""
    tris=read_triangles(data)
    loft=Deck(tris,4.2,.032)
    landing=loft.island(2.91,6.20)
    if not landing or loft.area(landing)<130:
        raise ValueError("The western apartment is still separated from the top of the stairs")
    a=tris[:,0,:]
    x,y=tris[:,1,:]-a,tris[:,2,:]-a
    d=np.cross(x,y)[:,2]
    maximum=.0
    for side in (-.354,.0,.354):
        offset=6.2+side
        use=(tris[:,:,1].min(1)<=offset)&(tris[:,:,1].max(1)>=offset)&(np.abs(d)>1.e-9)
        p,q,r,den=(m[use] for m in (a,x,y,d))
        dy=offset-p[:,1]
        levels=[]
        for sample in np.linspace(-4.501,2.99,234):
            dx=sample-p[:,0]
            u=(dx*r[:,1]-dy*r[:,0])/den
            v=(dy*q[:,0]-dx*q[:,1])/den
            hit=(u>=-1.e-6)&(v>=-1.e-6)&(u+v<=1.000001)
            floor=p[:,2]+u*q[:,2]+v*r[:,2]
            nominal=max(.0,min(4.2,(sample+3.6)*4.2/5.4))
            feet=hit&(den>0)&(floor<=nominal+.34)&(floor>=nominal-.265)
            if not np.any(feet):
                raise ValueError(f"Lost stair contact at {sample:.3f},{offset:.3f}")
            top=np.max(floor[feet])
            if np.any(hit&(floor>top+.21)&(floor<top+1.94)):
                raise ValueError(f"Low headroom at {sample:.3f},{offset:.3f}")
            levels.append(top)
        maximum=max(maximum,float(np.max(np.abs(np.diff(levels)))))
    if maximum>.217:
        raise ValueError(f"Unsafe stair discontinuity of {maximum:.3f} m")
    return dict(top_floor_m2=round(loft.area(landing),2),max_rise_m=round(maximum,3))


def assembled(proxy,pieces,floor,alpha=1.):
    geometry=[proxy]
    for name,x,y,z,yaw in assembly.poses(floor,alpha):
        if name not in pieces:
            if name.startswith("number_") or name==layout.CHAIR:
                continue
            raise ValueError(f"Missing collision part {name}")
        t=pieces[name].copy()
        if yaw:
            c,s=math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
            t[:,:,:2]=t[:,:,:2]@np.asarray(((c,s),(-s,c)))
        geometry.append(t+[x,y,z])
    return Deck(np.concatenate(geometry))


def check_rooms(grid,floor):
    lane=LANES[floor.style]
    group=grid.island(*lane[0])
    aisle=min(grid.check(group,*v) for p,q in zip(lane,lane[1:]) for v in np.linspace(p,q,121))
    entry,bath,bed,exit_space=[],[],[],[]
    for i,x,y,_ in assembly.doors(floor):
        plan=floor.flats[i-1]
        bay=floor.bays[i-1]
        entry.append(grid.check(group,x,y))
        bath.append(grid.check(group,bay-2.24*plan.hand,y+1.423))
        # The long side of the berth has 0.79-1.24 m width. Check the
        # open end of the same alcove, independently of wardrobe style.
        bed.append(grid.check(group,bay-2.02*plan.hand,y+5.844))
    for _,x,y,yaw in assembly.chairs(floor):
        r=math.radians(yaw)
        exit_space.append(grid.check(group,x+1.48*math.sin(r),y-1.48*math.cos(r)))
    for x in floor.common:
        grid.check(group,x,floor.common_y+(1.912 if floor.style=="deco" else -1.167))
    values=(aisle,min(entry),min(bath),min(bed),min(exit_space))
    return dict(connected_m2=round(grid.area(group),2),
                **dict(zip(("aisle","gate","bath","bed","chair"),[round(v,3) for v in values])))


def verify(output,places,manifest):
    room_map={u["unit_id"]:f for u,f in layout.addresses(json.loads(layout.UNITS.read_bytes())["full_shells"])}
    owner=json.loads(places.read_bytes())
    if len(owner["homes"])!=591 or sum(len(u["interior_doors"]) for u in owner["full_shells"])!=1344:
        raise ValueError("Incorrect placement count")
    pieces={p["id"][5:]:read_triangles((output/(p["id"]+"_c.glb")).read_bytes())
            for p in manifest["parts"] if p.get("collision_triangles")}
    for host in manifest["hosts"]:
        data=(output/"hosts"/(host["id"]+"_c.glb")).read_bytes()
        if host["style"]=="walkin":
            print("walkin",w3(data))
            continue
        proxy=read_triangles(data)
        for tag in PILOTS:
            f=room_map[tag]
            if f.style==host["style"]:
                trial=assembled(proxy,pieces,f)
                print(tag,check_rooms(trial,f))
    print("Verified real prepared collision meshes. Seat geometry checked separately with the micro kit.")
