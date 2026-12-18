"""Ground, sight and reach checks on the exact two parcels after installation."""
from __future__ import annotations

import math

import numpy as np

from ....world.orbital_decks.clearance import Profile,Rise,intersects
from ....world.orbital_decks.deck_survey import Section
from ..medina_routes import MedinaMap
from . import site_frame, plan as a, routes as r


class Street:
    terrain_z=MedinaMap.terrain_z
    def __init__(self,city):
        t=city["terrace_field"]
        self.step=t["grid_res_m"]
        self.origin=(t["origin_x_m"],t["origin_y_m"])
        self.terrain=np.asarray(t["heights_m"]).reshape(t["grid_h"],t["grid_w"])
        self.stamps=[(p["x"],p["y"],p["radius_m"]+1.5,p["blend_m"],
                      math.cos(math.radians(p["yaw_deg"])),math.sin(math.radians(p["yaw_deg"])),p["z_m"])
                     for p in t["pad_plateaus"]]

    def floor(self,x,y):
        return self.terrain_z(*a.world(x,y,0.)[:2])-a.ORIGIN[2]


class Slice:
    """Cache the neighbourhood once, then use the face bounds for each leg."""
    def __init__(self,source,scene,solid):
        self.scene=scene
        self.solid=solid
        self.frames=[]
        lo,hi=(-6.,-5.72,-4.1),(14.,23.33,6.39)
        for i,t in source.query(scene,lo,hi,solid):
            mn,mx=t.min(1),t.max(1)
            ok=np.all((mx>=lo)&(mn<=hi),axis=1)
            if np.any(ok):
                self.frames.append((i,t[ok],mn[ok],mx[ok],mn[ok].min(0),mx[ok].max(0)))

    def query(self,scene,lo,hi,collision=True,skip=()):
        assert self.solid==collision
        for i,t,mn,mx,low,high in self.frames:
            if i in skip or np.any(hi<low) or np.any(lo>high):
                continue
            ok=(mn[:,0]<=hi[0])&(mn[:,1]<=hi[1])&(mn[:,2]<=hi[2])&(
                mx[:,0]>=lo[0])&(mx[:,1]>=lo[1])&(mx[:,2]>=lo[2])
            if np.any(ok):
                yield i,t[ok]

    def name(self,i):
        return self.scene["block_part_ids"][self.scene["instances"][int(i)][0]] if i>=0 else "-"

    def grid(self,bounds,level,density=42):
        section=Section(bounds,level,density)
        lo=section.x0,section.y0,level-.26
        hi=section.x1,section.y1,level+2.22
        for i,t in self.query(self.scene,lo,hi,self.solid):
            section.add(t,i)
        return section.finish(.363)


def tracks(src,street,verbose=False,extra=None):
    count=0
    worst=.0
    minimum=3.
    failed=False
    for name,path in {**r.WALKS,**(extra or {})}.items():
        for j,(u,v) in enumerate(zip(path,path[1:])):
            key=f"{name}-{j}"
            rise=Rise(key,u,v,1.,0.,0.)
            scan=Profile(src,src.scene,rise,src.solid)
            for side in (-.35,.0,.35):
                samples=scan.sample(side,.041,street.floor if u[2]<-2.9 or v[2]<-2.9 else None)
                count+=len(samples)
                roof=samples[:,4]-samples[:,3]
                err=np.abs(samples[:,3]-samples[:,2])
                step=np.abs(np.diff(samples[:,3]))
                gap=np.r_[0.,step]
                severity=np.maximum.reduce([2.01-roof,err-.252,gap-.224])
                i=severity.argmax()
                if severity[i]>.0:
                    failed=True
                    label=(key,side,src.solid,src.name(samples[i,5]),samples[i].round(3),round(gap[i],3))
                    if not verbose:
                        raise ValueError(label)
                    print("blocked",*label)
                minimum=min(minimum,min(roof))
                worst=max(worst,max(step))
    return dict(samples=count,maximum_step_m=round(float(worst),4),
                clearance_m=round(float(min(2.4,minimum)),4),passable=not failed)


def survey(directory=a.KIT,verbose=False,extra=None):
    host=site_frame.base()
    street=Street(host[0])
    source,scene=site_frame.scene_for(directory,host)
    info={}
    for solid in (True,False):
        src=Slice(source,scene,solid)
        group=info["collision" if solid else "visual"]=tracks(src,street,verbose,extra)
        group['sightlines']=sights(src,verbose)
        group['aim_variants']=sum(sights(src,verbose,delta) for delta in
            ((-.059,.059,-.056),(.059,-.059,.087)))
        group['workplaces'],group['narrowest_post_m']=workplaces(src,verbose)
        if verbose:
            print(group,flush=True)
    return info


def sights(src,verbose=False,stance=(0.,0.,0.)):
    # Clip the line of sight against every triangle within its bounding
    # box. Stop a few cm in front of the item's own solid backing.
    checked=0
    for label,foot,target in r.eyes():
        eye=np.asarray(foot)+[.0,.0,1.611]+stance
        ray=np.asarray(target)-eye
        length=np.linalg.norm(ray)
        lo=np.minimum(eye,target)
        hi=np.maximum(eye,target)
        limit=1.-min(.18,.110/length)
        clear=True
        for i,t in src.query(src.scene,lo,hi,src.solid):
            ba=t[:,1]-t[:,0]
            ca=t[:,2]-t[:,0]
            normal=np.cross(ray,ca)
            den=(normal*ba).sum(1)
            ok=np.abs(den)>1.e-7
            inv=np.where(ok,1./np.where(ok,den,1.),0.)
            offset=eye-t[:,0]
            u=(normal*offset).sum(1)*inv
            q=np.cross(offset,ba)
            v=(q*ray).sum(1)*inv
            dist=(q*ca).sum(1)*inv
            obstruction=ok&(u>=0.)&(v>=0.)&(u+v<=1.)&(dist>.0002)&(dist<limit)
            if np.any(obstruction):
                clear=False
                warning=("sight",label,src.name(i),round(float(dist[obstruction].min()*length),3),round(length,3))
                if not verbose:
                    raise ValueError(warning)
                print(*warning)
        checked+=int(clear)
    return checked


def workplaces(src,verbose=False):
    from .layout import posts
    marks=[("customer",a.GUEST),("till",r.QUEUE),("wheel",r.THROW)]
    for title,_,pt,_,_,visits in posts():
        marks.append((title,pt))
        marks.extend((title,q[0]) for q in visits)
    passed=0
    tightest=3.
    for level in (.004,a.UPPER,a.STREET,a.SKY):
        grid=src.grid((-4.56,-5.,13.29,22.646),level,58)
        def point(pt):
            return grid.describe(src.scene,pt)
        if level==.004:
            assert point(a.HOST)[0]==point(r.QUEUE)[0]
        if level==a.SKY:
            assert point(a.SERVER)[0]==point(a.GUEST)[0]
        for title,pt in marks:
            if abs(pt[2]-level)>.061:
                continue
            region,space,surface,block=point(pt)
            if region<=0:
                warning=("workplace",src.solid,title,pt,space,surface,block)
                if not verbose:
                    raise ValueError(warning)
                print(*warning)
            else:
                passed+=1
                tightest=min(tightest,space)
    return passed,tightest

