"""Street-to-street routes and outdoor rooms precede the building layout.

A small public square is shaped by where the existing paths come together.
An industrial yard is deeper, on the loading side of a secondary street.
The two main public entrances always have a continuous way across the block.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from itertools import combinations
from math import dist,hypot

import numpy as np
from scipy.ndimage import distance_transform_edt
import shapely as s

from ..quarters.plan import Axis
from ..quarters.wards import unit
from .promenade import Pathways,Lane,Street,join,near,thresholds,door_paths


@dataclass(frozen=True)
class Pattern:
    scale:float             # radius of the main outdoor activity
    width:float             # main passage
    verge:float             # side walk
    street:float            # proportion of visible site sought in frontage
    storeys:int             # additional public levels
    reach:float             # range of uses pulled toward the busiest crossing


TYPES={
    'edge':  Pattern(3.,2.6,2.5,.08,0,.56),
    'water': Pattern(11.,4.6,3.3,.18,0,.85),
    'park':  Pattern(16.,4.2,3.6,.18,0,.71),
    'plaza': Pattern(14.,5.3,4.4,.27,0,.94),
    'yard':  Pattern(12.,6.4,3.9,.37,0,.51),
    'court': Pattern(9.,4.6,3.02,.435,1,.88),
    'row':   Pattern(7.2,3.82,2.91,.511,1,.85),
    'arcade':Pattern(6.,3.34,2.81,.572,1,1.),
    'stack': Pattern(5.4,3.14,2.74,.616,2,1.),
}


@dataclass
class District:
    parcel:object
    brief:dict
    lanes:Street
    address:Axis
    hub:object
    span:tuple
    spine:tuple
    original:tuple

    @property
    def site(self):
        return self.parcel.site

    @property
    def key(self):
        return self.brief['form']

    @property
    def form(self):
        return TYPES[self.key]

    @cached_property
    def heart(self):
        return s.Point(self.address.x,self.address.y)

    @cached_property
    def frontage(self):
        return join((self.lanes.walk,self.hub,*(
            line.buffer(1.55)for key,line in self.original)))

    @cached_property
    def keep(self):
        return join((self.lanes.reserve,self.hub,*(
            line.buffer(.81)for key,line in self.original)))

    @cached_property
    def route(self):
        p=[]
        for line in self.lanes.links:
            if line.kind=='avenue':
                p.extend(line.path[int(bool(p)):])
        return s.LineString(p)if len(p)>1 else s.LineString()


def lattice(bounds,g):
    x,y,u,v=bounds
    X=np.arange(np.floor(x/g)-1,np.ceil(u/g)+2)*g
    Y=np.arange(np.floor(y/g)-1,np.ceil(v/g)+2)*g
    return np.meshgrid(X,Y)


def inside(shape,x,y):
    s.prepare(shape)
    return s.contains_xy(shape,x,y)


def distance(field):
    if not field.any():return np.full_like(field,1.e5,dtype=float)
    return distance_transform_edt(~field)


def busiest(t,brief):
    """Cross-town roads and public stairs face each other where possible."""
    available=list(t.entries_used.values())
    links={k for k,_,_ in brief['opposite']}
    if len(available)<2:
        return [v.index for v in available]
    def score(a,b):
        d=dist(a.seed,b.seed)
        against=1.-a.u*b.u-a.v*b.v
        pull=sum(i.index in links for i in (a,b))
        return d*(.79+.157*against+.086*pull)+2.*(a.width+b.width),-a.index,-b.index
    a,b=max(combinations(available,2),key=lambda q:score(*q))
    return a.index,b.index


def heart(t,form,pair):
    """Place an outdoor room near a street meeting point on connected ground."""
    g=.74
    x,y=lattice(t.plot.bounds,g)
    active=inside(t.main,x,y)
    if not active.any():return None
    wall=distance_transform_edt(active)*g
    alley=t.masks.get('alley',s.Polygon())
    access=t.masks.get('door_route',s.Polygon())
    source=join([alley,access])
    to_road=distance(inside(source,x,y))*g if not source.is_empty else np.zeros_like(x)
    gates=[t.entries_used[k].seed for k in pair]
    if len(gates)==2:
        to_axis=distance(inside(s.LineString(gates).buffer(g),x,y))*g
    else:to_axis=np.zeros_like(x)
    x0,y0=t.plot.centroid.coords[0]
    reach=max(8.,min(79.,t.plot.area**.5*.49))
    center=1.-np.minimum(1.4,np.hypot(x-x0,y-y0)/reach)
    light=distance_transform_edt(inside(t.space(11.4),x,y))*g
    weight=unit(t.bid,'bank')
    # A plaza widens a passage close to existing doors. Working yards need
    # an uninterrupted working floor on the far side of that passage.
    strength=np.minimum(1.1,wall/form.scale)
    score=(strength*.83+np.minimum(1.,light/form.scale)*(.17+weight*.095)+
           np.minimum(1.,wall/(form.scale*2.))*.095+center*.23-
           np.minimum(1.,to_axis/reach)*.33-
           np.minimum(1.8,to_road/(form.scale+4.))*.29*form.reach)
    j,i=np.unravel_index(np.where(active,score,-99.).argmax(),active.shape)
    cx,cy=map(float,(x[j,i],y[j,i]))
    a=0
    if len(gates)==2:
        dx,dy=np.abs(np.subtract(*gates))
        a=0 if dx>dy else 90
    ax=Axis(round(cx,4),round(cy,4),a)
    r=max(1.7,min(form.scale,wall[j,i]*.91))
    w,d=r*(1.04+.28*weight),r*(.71+.21*(1.-weight))
    cut=min(w,d)*(.16+.15*unit(t.bid,'cut'))
    frame=ax.box(-w+cut,-d+cut,w-cut,d-cut).buffer(cut,quad_segs=2)
    core=frame.intersection(t.main)
    origin=s.Point(cx,cy)
    g=next(p for p in s.get_parts(core) if p.covers(origin))
    return ax,g,(w,d)


def arrange(parcel,brief):
    t=parcel.site
    profile=TYPES[brief['form']]
    pair=busiest(t,brief)
    if not pair:return None
    location=heart(t,profile,pair)
    if location is None:return None
    address,hub,span=location
    focus=(address.x,address.y)
    gates={'gate'+str(i):p.seed for i,p in t.entries_used.items()}
    thresholds_=dict(thresholds(t))
    goals={**gates,**thresholds_,'square':focus}
    g=Pathways(t.main,goals)
    links=[]
    def add(a,b,w,role):
        path=g.route(a,b)
        if len(path)>1:links.append(Lane(a,b,path,w,role))
    main=['gate'+str(i) for i in pair]
    main.insert(1,'square')
    for a,b in zip(main,main[1:]):add(a,b,profile.width,'avenue')
    # Grow a web with the primary walk as its backbone. Avoid a secondary
    # route that must backtrack through another landing to reach the centre.
    split={}
    for index,line in enumerate(links):
        if line.line.length<8.:continue
        n=int(line.line.length/8.)
        for j in range(1,n+1):
            name=f'street{index}.{j}'
            split[name]=line.line.interpolate(j/(n+1),normalized=True).coords[0]
    goals.update(split)
    g=Pathways(t.main,goals)
    mainland=['square',*split]
    for key in sorted(set(gates)-set(main)):
        # Several landings can feed a shared side street.
        nearest=min(['square',*split],key=lambda q:g.distance(key,q))
        add(key,nearest,profile.verge,'lane')
        line=links[-1].line if links else None
        if line and line.length>8.:
            downstream=tuple(line.interpolate(.42,normalized=True).coords[0])
            label=key+'.side'
            goals[label]=downstream
            mainland.append(label)
    if len(mainland)>1+len(split):g=Pathways(t.main,goals)
    for key in sorted(thresholds_):
        nearest=min(mainland+list(gates),key=lambda q:g.distance(key,q))
        add(key,nearest,2.52,'sill')
    street=Street(t.main,goals,links,gates,thresholds_)
    from .skyport import frontage
    street=frontage.arrange(t,street)
    street.verify([])
    return District(parcel,brief,street,address,hub,span,tuple(pair),
                    tuple((k,s.LineString(v)) for k,v in door_paths(t)))

