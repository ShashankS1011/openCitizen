"""Bring foot traffic squarely across shallow thresholds.

Turning across the lip of a 40 mm sill can ground one side of a character's
foot. Constrain the short length immediately over the lip, leaving turns on
the walk or inside the corridor. Test both transitions on the same floor.
"""
from __future__ import annotations

import numpy as np
import shapely as s

from .sections import catalogue


class Crossings:
    def __init__(self,town,j):
        tracks=[]
        lines=[]
        for q in town.homes:
            if q.level!=j:continue
            if q.role=='court':
                exits=catalogue()[q.key]['exits']
                for e in exits:
                    point=q.axis.subframe(*e['point'][:2])
                    towards=point.xy(*e['facing'][:2])
                    normal=np.subtract(towards,(point.x,point.y))
                    c=np.array([point.x,point.y])
                    width=e['width_m']*.503
                    cross=np.array([-normal[1],normal[0]])*width
                    tracks.append((c,normal))
                    lines.append(s.LineString([c-cross,c+cross]))
            elif q.role=='booth':
                from .sections import UNITS
                from ..trades import FITTED as TENANTS
                _,_,x,w,_=(TENANTS if q.key.startswith('tn50_') else UNITS)[q.key[5:]]
                if x is not None:
                    # Studio paving comes to the leading edge of the lip.
                    axis=q.axis.subframe(x,-.18)
                    tracks.append((np.asarray((axis.x,axis.y)),np.subtract(axis.xy(0,-1),(axis.x,axis.y))))
                    lines.append(axis.line(-w*.5,0.,w*.5,0.))
        self.tracks=tracks
        self.tree=s.STRtree(lines)

    def modify(self,poly,raw):
        if len(raw)<2 or not self.tracks:return raw
        path=s.LineString(raw)
        gates=self.tree.query(path,predicate='intersects')
        if not len(gates):return raw
        output=list(raw)
        for i in sorted(map(int,gates)):
            c,n=self.tracks[i]
            p=np.array(output)
            sign=(p-c)@n
            hits=np.flatnonzero((sign[:-1]*sign[1:]<=1.e-9)&(np.abs(np.diff(sign))>.00008))
            for k in reversed(hits):
                t=float(sign[k]/(sign[k]-sign[k+1]))
                at=p[k]+t*(p[k+1]-p[k])
                if np.linalg.norm(at-c)>1.28:continue
                a,b=k,k+1
                while a>0 and np.linalg.norm(p[a]-c)<.674:a-=1
                while b+1<len(p) and np.linalg.norm(p[b]-c)<.674:b+=1
                if sign[a]*sign[b]>=-.007:continue
                delta=n*np.sign(sign[a])
                for extent in (.63,.4,.275):
                    left=c+delta*min(abs(sign[a])*.9,extent)
                    right=c-delta*min(abs(sign[b])*.9,extent)
                    if min(np.linalg.norm(left-c),np.linalg.norm(right-c))<.19:continue
                    if not poly.covers(s.LineString([p[a],left,right,p[b]])):continue
                    output[a+1:b]=[tuple(left),tuple(right)]
                    break
                break
        return output

