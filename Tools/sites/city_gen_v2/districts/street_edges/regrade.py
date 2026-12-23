"""Reface short original flights buried by the continuous terrace coping.

Keep the street line, upper landings and full stair width. Find the upper
break *on the installed collision mesh*, then fit one uniform flight that
encloses the original tread profiles. Never move an approach around a block.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from math import atan2, ceil, degrees, hypot
import json

import numpy as np

from ...quarters import survey
from ...urban_blocks import kit
from .flights import _prism
from .survey import Map, Wall, Axis

REFACE = ((736, 0), (762, 0), (762, 3))


@dataclass(frozen=True)
class Section:
    axis: Axis
    z: float
    width: float
    length: float
    terrace: float
    start: float
    finish: float
    bottom: float
    top: float
    count: int

    @property
    def pitch(self):
        return (self.finish-self.start)/self.count

    @property
    def rise(self):
        return (self.top-self.bottom)/self.count

    def walk(self):
        def point(x, z):
            return tuple(round(float(v),5) for v in (*self.axis.xy(x,0.), self.z+z))
        return [
            point(0., min(.12,self.bottom)), point(self.start,self.bottom+.011),
            point(self.finish,self.top+.011), point(self.length,self.terrace),
            point(self.length+.64,self.terrace),
        ]


def _plan(axis,z,width,length,terrace,x,profile):
    """Uniform walking line and discrete tread tops must both cover old work."""
    if not np.isfinite(profile).all() or np.ptp(profile,axis=0).max() > .004:
        raise ValueError("Missing or irregular retained treads")
    floor=profile.max(0)
    upper=np.flatnonzero(floor>=terrace-.006)
    if (not len(upper) or x[upper[0]]>length-.25 or np.max(floor)>terrace+.035
            or np.min(floor[:upper[0]])<.045):
        raise ValueError("Expected a shortened ascending flight with level coping")
    start_z=round(floor[0]+.024,5)
    end_z=round(floor.max()+.018,5)
    count=ceil((end_z-start_z)/.175)
    if not 2<=count<=24 or start_z>.143:
        raise ValueError("Unexpected stair rise")
    end0=round(float(x[upper[0]]),3)
    for delta in np.arange(.018, .31, .006):
        end=round(end0-delta,4)
        for first in (.132,.124,.116,.108,.10,.092,.084,.076):
            c=Section(axis,z,width,length,terrace,first,end,start_z,end_z,count)
            if c.pitch<.27 or first+.5*c.pitch<.247 or c.rise/c.pitch>.59:
                continue
            t=np.clip((x-first)/c.pitch,0,count)
            visual=c.bottom+np.floor(t+.5)*c.rise
            if np.min(visual-floor)<.006:
                continue
            smooth=c.bottom+t*c.rise
            if np.min(smooth-floor)<.003:
                continue
            return c
    raise ValueError("Original noses cannot be covered by one safe stair")


def measure(atlas, source):
    a,b=source["pavement"],source["terrace"]
    width=source["width_m"]
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=round(hypot(dx,dy),5)
    axis=Axis(a[0],a[1],degrees(atan2(dy,dx)))
    strip=axis.box(-.27,-width/2-.01,length+.71,width/2+.01)
    if not atlas.carriages(strip).intersection(strip).is_empty:
        raise ValueError("Stair in a traffic lane")
    c,u=axis.rotation
    local=(atlas.tiles.faces(strip)-a) @ np.array(((c,-u,0.),(u,c,0.),(0.,0.,1.)))
    wall=Wall(source["block_id"],0,a[2],axis,width,local,None)
    y=np.linspace(-width*.5+.004,width*.5-.004,9)[:,None]
    x=np.linspace(.002,length-.002,ceil(length/.002))[None,:]
    profile=wall.floor(x,y)
    fit=_plan(axis,a[2],width,length,round(b[2]-a[2],5),x[0],profile)
    first=fit.bottom-wall.floor(-.01,y)
    if not (.042<=first.min() and first.max()<.179):
        raise ValueError("Toe does not meet the pavement across the flight")
    return fit


def cast(m,c):
    """Stepped ashlar over a closed, continuous, outward-facing walk collider."""
    half=c.width*.5+.004
    for a,b,za,zb in ((-.004,c.start,c.bottom,c.bottom),
                      (c.start,c.finish,c.bottom,c.top),
                      (c.finish,c.length+.04,c.top,c.top)):
        _prism(m,a,b,-half,half,za-.43,zb-.43,za,zb,-1,True)
        _prism(m,a,b,-half,half,za-.432,zb-.432,za-.094,zb-.094,m.graphite)
    for k in range(c.count+1):
        left=c.start+(k-.5)*c.pitch if k else -.004
        right=c.start+(k+.5)*c.pitch if k<c.count else c.length+.04
        z=c.bottom+c.rise*k
        m.box((left+right)/2,0.,z-.1,right-left,half*2+.008,.20,m.slip)
        m.box(left-.002,0.,z-.043,.024,half*2-.034,.066,m.armour)
        for x in (.036,.072):
            m.box(left+x,0.,z+.002,.014,half*2-.164,.004,m.tire)
        for sign in (-1.,1.):
            m.box(left-.015,sign*(half-.151),z-.042,.006,.166,.029,m.honey)


def stage(work, *, folders, refits=REFACE, atlas=None):
    """Works parts and poses plus exact replacement stairs for legacy_links."""
    records=defaultdict(list)
    for r in survey.chunks(json.loads(survey.GEOMETRY.read_bytes()),"terrace_access"):
        records[r["block_id"]].append(r)
    atlas=atlas or Map(folders)
    dest=work/"meridian_works"
    dest.mkdir(exist_ok=True,parents=True)
    parts,placements,stairs=[],[],[]
    for bid,index in sorted(refits):
        c=measure(atlas,records[bid][index])
        m=kit.studio()
        cast(m,c)
        key=f"ub49_stoop_regrade_{bid}_{index}"
        parts.append(kit.export(m,key,dest))
        placements.append([key,[c.axis.x,c.axis.y,c.z,c.axis.angle]])
        stairs.append(dict(bid=bid,index=index,points=c.walk()))
    return dict(parts=parts,placements=placements,stairs=stairs)


def _route(original, transitions):
    """Substitute only surveyed stair legs, preserving the old itinerary."""
    result=[]
    for i,p in enumerate(original):
        leg=transitions.get((p,original[i+1])) if i+1<len(original) else None
        if leg is None:
            if i==0 or (original[i-1],p) not in transitions:
                result.append(p)
        else:
            if i>0 and (original[i-1],p) in transitions:
                if result[-1]!=leg[0]:
                    raise ValueError("Two fitted flights disagree at shared landing")
                result.extend(leg[1:])
            else:
                result.extend(leg)
    return result


def residents(district, stairs):
    """Replay both directions of any old itinerary that used a refaced flight."""
    from ..podia.joint import _both
    from ..walkways import _corridor
    from ..legacy_links.geometry import course_ok

    records=defaultdict(list)
    for r in survey.chunks(json.loads(survey.GEOMETRY.read_bytes()),"terrace_access"):
        records[r["block_id"]].append(r)
    transitions={}
    for flight in stairs:
        record=records[flight["bid"]][flight["index"]]
        a,b=tuple(record["pavement"]),tuple(record["terrace"])
        pts=list(map(tuple,flight["points"][:-1]))
        if pts[0][:2]!=a[:2] or pts[-1]!=b:
            raise ValueError("Refaced stair moved original landing")
        transitions[a,b],transitions[b,a]=pts,pts[::-1]
    repairs=[]
    for layer in (None,*survey.LAYERS):
        for r in survey.load(layer).get("walk_paths",()):
            raw,closed=r["points"],r.get("closed",True)
            points=list(map(tuple,raw+(raw[:1] if closed else [])))
            if not any(leg in transitions for leg in zip(points,points[1:])):
                continue
            path=np.array(_route(points,transitions))
            _,scene=_corridor(district,path)
            if (not course_ok(path) or not _both(scene,path)
                    or (closed and not np.array_equal(path[0],path[-1]))):
                raise ValueError(("Refaced stair fails existing walk",r["name"]))
            repairs.append(dict(source=survey.source(layer).stem,name=r["name"],closed=closed,
                                original=raw,points=(path[:-1] if closed else path).tolist()))
    return repairs
