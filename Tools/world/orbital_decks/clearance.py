"""Physical checks of independent deck levels, door sills and vessel envelopes."""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np

from . import carriage, galleria
from .deck_survey import FLOOR


@dataclass
class Rise:
    name: str
    foot: tuple
    top: tuple
    width: float
    approach: float = 1.14
    runout: float = 1.18

    def line(self,side,pitch):
        foot,top = np.array(self.foot),np.array(self.top)
        axis = top-foot
        length = np.linalg.norm(axis[:2])
        axis[:2] /= length
        normal = np.array((-axis[1],axis[0],.0))
        axis[2] = 0.
        lateral = side*normal
        u = foot-axis*self.approach+lateral
        v = top+axis*self.runout+lateral
        count = math.ceil(np.linalg.norm(v[:2]-u[:2])/pitch)+1
        pts = np.linspace(u,v,count)
        along = ((pts-foot)@axis)/length
        pts[:,2] = foot[2]+np.clip(along,0.,1.)*(top[2]-foot[2])
        return pts


F = FLOOR
def steps():
    for side,name in ((1.,"sky_north"),(-1.,"sky_south")):
        x = side*galleria.FOOT_X
        y = side*galleria.STAIR_Y
        yield Rise(name,(-192.+x,y,F),(-192.-x,y,F+5.07),1.75,1.68,1.40)
    yield Rise("lounge",(74.636,34.60,F),(66.802,34.60,F+4.71),2.45)
    yield Rise("drydock",(123.978,41.999,F+.16),(118.305,41.999,F+4.26),1.55)


class Profile:
    def __init__(self,src,site,rise,collision):
        self.rise = rise
        pts = np.concatenate([rise.line(d,.34) for d in (-.53,.53)])
        lo,hi = pts.min(axis=0)-[.1,.1,.52],pts.max(axis=0)+[.1,.1,2.4]
        blocks = []
        indices = []
        for i,t in src.query(site,lo,hi,collision):
            ok = np.all((t.max(axis=1)>=lo)&(t.min(axis=1)<=hi),axis=1)
            if np.any(ok):
                blocks.append(t[ok])
                indices.extend([i]*int(np.sum(ok)))
        t = np.concatenate(blocks).astype(np.float64)
        u,v = t[:,1]-t[:,0],t[:,2]-t[:,0]
        n = np.cross(u,v)
        valid = np.abs(n[:,2])>1.e-8
        self.indices = np.array(indices)[valid]
        self.t = t[valid,0]
        self.u,self.v = u[valid],v[valid]
        self.d = n[valid,2]

    def sample(self,side=.0,pitch=.0625,terrain=None):
        points = self.rise.line(side,pitch)
        rows = []
        for x,y,z in points:
            dx,dy = x-self.t[:,0],y-self.t[:,1]
            b = (dx*self.v[:,1]-dy*self.v[:,0])/self.d
            c = (dy*self.u[:,0]-dx*self.u[:,1])/self.d
            hit = (b>=-1.e-6)&(c>=-1.e-6)&(b+c<=1.000001)
            h = self.t[:,2]+b*self.u[:,2]+c*self.v[:,2]
            floor = hit&(self.d>0)&(h>z-.38)&(h<=z+.28)
            deck = np.max(h[floor],initial=-1000.)
            if terrain is not None:
                deck = max(deck,terrain(x,y))
            block = hit&(h>deck+.048)
            roof = np.min(h[block],initial=1000.)
            solid = int(self.indices[np.argmax(block&(h==roof))]) if np.any(block) else -1
            rows.append((x,y,z,deck,roof,solid))
        return np.asarray(rows)


def stair_checks(src,site,verbose=False):
    audit = {}
    for rise in steps():
        samples = []
        for collision in (True,False):
            test = Profile(src,site,rise,collision)
            for side in (-.386,.0,.386):
                q = test.sample(side)
                deck = q[:,3]
                clearance = q[:,4]-deck
                diffs = np.diff(deck)
                err = (deck<-50.)|(clearance<2.026)|np.r_[False,np.abs(diffs)>.289]
                if np.any(err):
                    message = f"{rise.name} collision={collision} offset={side} bad stations {q[err][:4]}"
                    if not verbose:
                        raise ValueError(message)
                    print(message)
                samples.append((np.max(np.abs(diffs)),np.min(clearance)))
        audit[rise.name] = {"width_m":rise.width,"max_step_m":round(max(s[0] for s in samples),4),
                            "confirmed_head_m":round(min(2.4,min(s[1] for s in samples)),4)}
    return audit



def intersects(t,lo,hi):
    """Triangle vs box. Broad phase then clip only the surviving faces."""
    from .reclaim import _part
    ok = np.all((t.max(axis=1)>lo)&(t.min(axis=1)<hi),axis=1)
    for tri in t[ok]:
        p = tri.astype(np.float64)
        for axis in range(3):
            # Keep vertices and clipped intersections between box planes.
            _,p = _part(p,axis,lo[axis],-1.)
            if len(p)<3:
                break
            _,p = _part(p,axis,hi[axis],1.)
            if len(p)<3:
                break
        if len(p)>=3:
            return True
    return False


def envelopes(source,site):
    """Prove clearance through the approach, pads and moving shuttle path."""
    guide = site["rim_shuttle"]
    spans = []
    for p in site["pads"]:
        x,y,z = p["centre"]
        w,d = p["size_m"]
        spans.append((p["name"],(x-w/2,y-d/2,z+.015),(x+w/2,y+d/2,z+p["clear_height_m"])))
    # V6's projecting pressure collar has a 13 cm lip outside the pad.
    spans.append(("approach",(-452.,-16.,FLOOR+.14),(-278.,16.,FLOOR+15.)))
    a,b = guide["stops_x_m"]
    # The moving doors are just proud of the shell. Their hand-pad
    # extends another 5 cm above the sill, included as a second sweep.
    spans.append(("car",(a-4.72,74.883,FLOOR+.115),(b+4.72,79.34,FLOOR+3.65)))
    spans.append(("doors",(a-2.68,74.837,FLOOR+.204),(b+2.68,74.96,FLOOR+3.015)))
    return empty_spans(source,site,spans)


def empty_spans(source,site,spans,collision=True):
    for key,lo,hi in spans:
        for i,t in source.query(site,lo,hi,collision):
            if intersects(t,lo,hi):
                pid = site["block_part_ids"][site["instances"][i][0]]
                raise ValueError(f"Volume {key} blocked by {i} {pid}")
    return {key:{"min_xyz":list(lo),"max_xyz":list(hi)} for key,lo,hi in spans}


def freight_envelopes(source,site):
    """AABB containing both curved return legs and all straight segments.
    Each release port covers the full hull while docked, including the seal,
    and the extra nose clearance required when climbing off the cradle.
    """
    dispatch=site["dispatch"]
    x,y=dispatch["origin_m"]
    dock=dispatch["standby_y_m"]
    spans=[("orbital_loop",(-78.,89.,-30.),(375.,101.,-3.5))]
    for index,offset in enumerate(dispatch["bays_x_m"]):
        mid=x+offset
        spans.append((f"release_{index+1:02}",
                      (mid-3.52,y+dock-4.98,FLOOR+.575),
                      (mid+3.52,y+dock+110.,FLOOR+23.)))
    empty_spans(source,site,spans)
    return empty_spans(source,site,spans,False)
