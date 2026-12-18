"""The skyline of one ordinary street, carried on the rooms below it.

A row is a unit of construction. Matching the lateral ports of the constituent
buildings gives each row a single arcade. Public stairs, their arrivals and a
circulation strip are set aside before the upper row is placed. Shopfronts
with a single front door can have a back wall against an edge or a neighbour.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
import shapely as s
from scipy.ndimage import maximum_filter

from ..quarters.plan import Axis
from ..urban_blocks.plans import PITCH,clean,union
from ..urban_blocks.sections import catalogue,crown
from .commons import inside,lattice,distance


@dataclass(frozen=True)
class Row:
    family:str
    widths:tuple
    depth:float
    headroom:float

    @property
    def w(self):
        return sum(self.widths)

    @property
    def size(self):
        return self.w*self.depth

    @property
    def margins(self):
        # left right front back
        if self.family=='corner':return 2.,2.41,2.41,2.
        if self.family=='small':return 2.,2.,2.46,2.
        return 2.18,2.18,2.39,2.24

    def shape(self,axis,border=0.):
        w=self.w*.5+border
        h=self.depth*.5+border
        return axis.box(-w,-h,w,h)

    def apron(self,axis):
        w=self.w*.5
        h=self.depth*.5
        l,r,f,b=self.margins
        return axis.box(-w-l,-h-f,w+r,h+b)


def collection():
    for group in ((8,14,8),(14,14),(8,8,8),(14,8),(8,8),(14,),(8,)):
        yield Row('arcade',group,6.,35.)
    for group in ((10,10),(10,)):
        yield Row('arcade',group,8.,35.)
    for group in ((8,6,8),(6,8),(6,6),(8,),(6,)):
        yield Row('small',group,3.2,17.)
    yield Row('small',(12,),4.4,35.)
    yield Row('corner',(10,),10.,35.)
    yield Row('corner',(6,),6.,35.)


TYPES=tuple(collection())


@lru_cache(None)
def options(family,width,depth,limit):
    stem={'arcade':'cc41_','small':'fr46_','corner':'cr48_'}[family]
    return sorted(key for key,info in catalogue().items()
                  if key.startswith(stem) and abs(info['width_m']-width)<.01
                  and abs(info['depth_m']-depth)<.01 and info['height_m']<=limit+.001)


def buildings(d,town,row,pose,label,uses,z=1):
    widths=row.widths
    if town.seed_at(label,'end')<.5:widths=widths[::-1]
    x=-row.w*.5
    mood=d.site.climate
    busy=d.key in ('stack','arcade')
    # A pier or a workshop neighbourhood has a lower, articulated skyline
    # than a dense residential street. Each lot has its own dominant trade.
    for n,w in enumerate(widths):
        candidates=options(row.family,w,row.depth,row.headroom-PITCH*z)
        def style(key):
            height=catalogue()[key]['height_m']
            score=town.seed_at(label,key,n)*2.4-uses[key]*1.56
            high=min(1.,max(0.,(height-14.)/14.))
            score+=high*(1.2 if busy else -1.17)
            if any(word in key for word in ('forge','works','ropeyard','yard')):
                score+=mood.industry*1.68
            if any(word in key for word in ('crest','tideglaze','leaftea','hall')):
                score+=mood.wealth*1.48
            return score
        key=max(candidates,key=style)
        uses[key]+=1
        # The narrow tenant routes in the frontage and corner kits are
        # private aisles verified against their own collision with the player
        # capsule. They do not count as links in a public street.
        crown(town,label,key,pose.subframe(x+w*.5,0.),z,
              role='court' if row.family=='arcade' else 'suite')
        x+=w


class Survey:
    """Find supported rows quickly. Only the last test accepts a placement."""
    def __init__(self,d,b,z):
        self.d=d
        self.depth=z
        self.site=b.walk
        self.root=b.wing.shape
        self.stop=b.held
        self.step=.61
        self.x,self.y=lattice(self.site.bounds,self.step)
        self.limit={h:d.site.space(h) for h in (17.,35.)}
        for field in [self.site,self.root,*self.limit.values()]:s.prepare(field)
        self.sky={h:inside(g,self.x,self.y)for h,g in self.limit.items()}
        to_foot=distance(inside(d.frontage,self.x,self.y))*self.step
        to_heart=distance(inside(d.hub,self.x,self.y))*self.step
        q=self.x*.75+self.y*.68
        self.draw=(np.exp(-to_foot/9.)+.53*np.exp(-to_heart/8.)+
                   .039*np.cos(q+d.site.bid*3.13))
        self.floor=inside(self.site,self.x,self.y)
        self.roads=self.floor.copy()
        self.booked=s.Polygon()
        self.available=clean(self.site.difference(self.stop))
        self.take=[]

    def fit(self,surface,w,h):
        a=max(int((w*.5-.042)/self.step),0)
        b=max(int((h*.5-.042)/self.step),0)
        if 2*b>=surface.shape[0] or 2*a>=surface.shape[1]:
            return np.zeros_like(surface)
        return ~maximum_filter(~surface,size=(2*b+1,2*a+1),mode='constant',cval=True)

    def order(self,limit):
        y,x=self.x.shape
        remain=inside(self.available,self.x,self.y)
        if not np.any(remain):return []
        can={k:remain&v for k,v in self.sky.items()}
        scores=[]
        best=self.d.key in ('arcade','stack')
        for j,row in enumerate(TYPES):
            if row.size>limit:continue
            if not all(options(row.family,w,row.depth,row.headroom-PITCH*self.depth)for w in row.widths):continue
            l,r,f,b=row.margins
            w,h=row.w,row.depth
            gain=1.1 if row.family=='arcade' else .85 if best else .97
            for cross in (0,1):
                a,k=(h,w) if cross else (w,h)
                cond=self.fit(can[row.headroom],a,k)
                if not cond.any():continue
                entire=self.fit(self.roads,a+2*min(f,b),k+2*min(l,r)) if cross else (
                       self.fit(self.roads,a+2*min(l,r),k+2*min(f,b)))
                cond&=entire
                if not cond.any():continue
                y0,x0=np.nonzero(cond)
                base=self.draw[y0,x0]
                for sign in (-1,1):
                    offset=round((h/2.+1.49)/self.step)
                    xx=x0+sign*offset*cross
                    yy=y0+sign*offset*(1-cross)
                    reach=self.draw[np.clip(yy,0,y-1),np.clip(xx,0,x-1)]
                    access=self.roads[np.clip(yy,0,y-1),np.clip(xx,0,x-1)]
                    yes=(xx>=0)&(xx<x)&(yy>=0)&(yy<y)&access
                    if not yes.any():continue
                    value=(.64+base*.41+reach*.74)*gain*row.size**.39
                    value[~yes]=-1.
                    size=min(10,int(yes.sum()))
                    good=np.argpartition(-value,size-1)[:size]
                    angle=90*cross+180*int((sign>0)!=bool(cross))
                    for p in good:scores.append((-float(value[p]),j,angle,int(y0[p]),int(x0[p])))
        return sorted(scores)


    def select(self,remaining):
        s.prepare(self.available)
        for _,j,angle,y,x in self.order(remaining):
            row=TYPES[j]
            pose=Axis(round(float(self.x[y,x]),3),round(float(self.y[y,x]),3),angle)
            shape=row.shape(pose)
            if not self.available.covers(shape):continue
            if not self.limit[row.headroom].covers(shape):continue
            if not self.root.covers(row.shape(pose,-1.42)):continue
            open_space=row.apron(pose)
            if not self.site.covers(open_space):continue
            # Keep the path between the stair heads and the first landings
            # behind the galleries. Neither the access side nor the rear of
            # the next row can close that path.
            if not self.booked.is_empty and self.booked.intersects(open_space):continue
            if open_space.intersection(self.stop).area>.012:continue
            self.take.append((row,pose))
            self.booked=union((self.booked,shape))
            self.available=clean(self.available.difference(open_space))
            self.roads=self.floor&~inside(self.booked,self.x,self.y)
            return row.size
        return 0.


def skyline(d,town,bs):
    used=Counter()
    for b in bs:
        if not b.flights:continue
        block=Survey(d,b,1)
        profile={'stack':.51,'arcade':.45,'row':.38,'court':.31}.get(d.key,.21)
        desired=b.walk.area*(profile+.083*town.seed_at('height',b.label))
        for j in range(9):
            if desired<16:break
            built=block.select(max(38.,desired*1.23))
            if not built:break
            desired-=built
        for i,(row,pose) in enumerate(block.take):
            buildings(d,town,row,pose,b.label+'-'+str(i),used)
    return town

