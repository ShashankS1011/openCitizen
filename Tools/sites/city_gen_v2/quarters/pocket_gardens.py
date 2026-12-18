"""Small gardens above the main pavement.

Each of these raised platforms exists in the original ground chunks. Survey
the actual top triangles and the objects already on them. Follow the centre
of the narrow wedge, widen into a clearing at a fountain or monument, and
reserve the margins for planting. Never move the original object or its floor.
"""
from dataclasses import dataclass
from math import atan2, degrees, dist
import random

import numpy as np
import shapely as s

from .plan import Axis
from .canopies import Fixture
from .public_space import polygons
from .inlays import disc, ring

LEAVES=('clover','maiden','mallow','mat','broom','quince')
CLOVER='mg39_v_clover'


@dataclass
class Park:
    block: int
    number: int
    level: float
    base: object
    angle: float
    boardwalk: object
    line: object
    crossing: object
    bowl: object
    accent: object
    key: str


def path_of(area):
    """Walk along the central portion of a tapered, occasionally concave bed."""
    v=area.minimum_rotated_rectangle.exterior.coords
    a,b=max(zip(v,list(v)[1:]),key=lambda pair:dist(*pair))
    frame=Axis(*a,degrees(atan2(b[1]-a[1],b[0]-a[0])))
    local=frame.local_geometry(area)
    x0,y0,x1,y1=local.bounds
    points=[]
    n=min(25,max(6,int((x1-x0)/4.8)))
    for x in np.linspace(x0+.006,x1-.006,n):
        cuts=local.intersection(s.LineString(((x,y0-1),(x,y1+1))))
        if cuts.is_empty:
            continue
        widest=max(s.get_parts(cuts),key=lambda g:g.length)
        points.append(frame.xy(x,widest.centroid.y))
    if len(points)<2:
        raise ValueError('No continuous axis in park')
    return frame.angle, s.LineString(points).simplify(.146)


def landmark(name):
    if name.startswith('mkhs_tiered_marble_fountain'):
        return 4.65
    if name.startswith('statue_'):
        return 3.55
    if name.startswith(('mktr_platform_bench_and_shelter','mkst_solar_shade_pergola')):
        return 3.11
    if name.startswith(('mkf_civic_planter_bench','mkl_atrium_planter_bench')):
        return 2.28
    if name.startswith(('mkhs_sculpted_olive','mkf_sculpted_planter')):
        return 2.05
    return 0.


def designs(site,index,beds,surface):
    bid=site.blocks[index]['block_id']
    z=site.blocks[index]['z']
    for j in sorted(map(int,beds.beds.query(surface))):
        grade=beds.bed_levels[j]
        if abs(grade-z-.22)>.001:
            continue
        top=polygons(beds.beds.shapes[j].intersection(surface),.04)
        # Inset before quantisation. A 5.2 cm offset on a centimetre GEOS
        # grid can otherwise collapse a whole island under a mitred corner.
        skin=polygons(s.set_precision(top,0.).buffer(-.052,join_style='mitre',mitre_limit=1.4))
        if skin.area<11:
            continue
        candidates=[]
        for obj in site.assets.query(skin):
            name,row=site.rows[obj]
            if not grade-.64<site.lo[obj]<grade+.36 or site.hi[obj]<grade+.16:
                continue
            r=landmark(name)
            if r>0. and skin.covers(s.Point(*row[2:4])):
                candidates.append((r,name,*row[2:4]))
        angle,path=path_of(skin)
        # On the tiniest lots the boardwalk is an approach to one existing
        # seat. On a longer wedge it links both ends and forks at a monument.
        radius=min(1.275,.70+skin.area*.0023)
        add=[]
        bowl=accent=s.Polygon()
        key=''
        if candidates:
            r,key,x,y=max(candidates)
            r=min(r,max(1.48,skin.area**.5*.255))
            c=s.Point(x,y)
            at=path.interpolate(path.project(c))
            add.extend([disc(x,y,r+.12),s.LineString((at,c)).buffer(radius)])
            bowl=polygons(disc(x,y,r).intersection(skin))
            accent=polygons(ring(x,y,r-.19,.091).intersection(bowl))
            if r>3.15:
                transect=Axis(x,y,angle+90.)
                add.append(transect.box(-9.,-1.22,9.,1.22))
                marks=[]
                for k in range(40):
                    f=Axis(x,y,angle+9.*k)
                    marks.append(f.box(r-(.89 if not k%5 else .58),-.039,r-.352,.039))
                accent=polygons(accent.union(s.union_all(marks).intersection(bowl)))
        entrance=path.buffer(radius,cap_style='square',quad_segs=4)
        walk=polygons(s.union_all([entrance,*add]).intersection(skin),.15)
        inside=walk.buffer(-.242,quad_segs=3)
        line=polygons(walk.buffer(-.139,quad_segs=3).difference(inside).difference(bowl))
        crossing=polygons(inside.difference(bowl))
        yield Park(bid,j,grade,skin,angle,walk,line,crossing,bowl,accent,key)


def flowers(site,index,park,lib):
    """Build drifts of different heights. Leave sight lines and ledges clear."""
    rng=random.Random(8411591+park.number*337)
    z=park.level
    land=park.base
    curb=park.boardwalk.buffer(.126,quad_segs=2)
    reserve=[*site.protected['walks'].overlap(land),*site.protected['alleys'].overlap(land)]
    space=s.set_precision(land,0.).difference(s.union_all([curb,*reserve]))
    if space.area<1.8:
        return
    hard=site.overhead.shapes(site,index,2.67,min_z=-.78)
    # Keep crown tips away from the exact host edges. Construct the
    # union in full precision so narrow gaps cannot truncate either side.
    space=space.difference(s.union_all(s.buffer(hard,.042,quad_segs=3)))
    if space.area<1.8:
        return
    large=space.buffer(-.95,quad_segs=3)
    small=space.buffer(-.36,quad_segs=3)
    if small.is_empty:
        return
    s.prepare(space)
    s.prepare(large)
    s.prepare(small)
    x0,y0,x1,y1=space.bounds
    prompt=Axis((x0+x1)*.5,(y0+y1)*.5,park.angle)
    lx,ly,hx,hy=prompt.local_geometry(small).bounds
    # Interlaced rows along the old edge. Group colour and height locally.
    selection=[
        ('cp36_plant_bay','mg39_v_mallow','mg39_v_mat'),
        ('mg39_v_quince','cp36_plant_iris','mg39_v_maiden'),
        ('mg39_v_broom','mg39_v_maiden','mg39_v_clover'),
        ('cp36_plant_rush','mg39_v_mallow','mg39_v_maiden'),
    ]
    seen=[]
    pitch=1.38
    def add(axis,preferred):
        x,y=axis.x,axis.y
        if not s.contains_xy(small,x,y):
            return
        for k in preferred:
            if k not in lib.arts:
                raise ValueError(k)
            if any((x-u)**2+(y-v)**2<(.64 if k==CLOVER else 1.) for u,v in seen):
                continue
            f=Fixture(park.block,k,axis,z+.006,43500000+park.number,'herb')
            if space.covers(f.footprint(lib.arts)):
                seen.append((x,y))
                return f
    variant=rng.randrange(4)
    for j,u in enumerate(np.arange(lx+.14,hx+.26,pitch)):
        for i,v in enumerate(np.arange(ly+.16,hy+.29,pitch*.84)):
            a=prompt.subframe(u+(.43 if i%2 else -.21)+rng.uniform(-.26,.26),v+rng.uniform(-.29,.29),rng.uniform(-180.,180.))
            k,m,t=selection[(variant+(j//4)+i//3)%4]
            tall=s.contains_xy(large,a.x,a.y) and rng.random()<.6
            f=add(a,([k] if tall else [])+[m,t,CLOVER])
            if f:
                yield f
                if rng.random()<.65:
                    for offset in ((.74,.399,-71.),(-.814,.162,82.)):
                        g=add(a.subframe(*offset),[t,CLOVER])
                        if g:
                            yield g


def surfaces(park,ground,zone):
    from .paving import transoms
    lift=park.level-ground
    warm=zone in ('hillside_oldtown','capitol_civic','maritime_harbor','midtown_residential')
    panel='timber' if warm else 'grate'
    edge='bronze' if warm else 'steel'
    facing='limestone' if warm else 'concrete'
    side=park.base
    channel=side.difference(side.buffer(-.21,join_style='mitre',mitre_limit=1.51))
    fillet=side.buffer(-.086,join_style='mitre').difference(side.buffer(-.145,join_style='mitre'))
    yield channel,'slate',lift+.008,park.angle
    yield fillet.difference(park.boardwalk),edge,lift+.016,park.angle
    yield park.boardwalk,panel,lift+.015,park.angle
    yield park.line,edge,lift+.023,park.angle
    yield transoms(park.base,park.crossing,park.angle,1.36,.042),'slate',lift+.023,park.angle
    if not park.bowl.is_empty:
        yield park.bowl,facing,lift+.024,park.angle
        yield park.accent,'brass',lift+.032,park.angle


def treated(pockets,fixtures):
    if not pockets:
        return s.Polygon()
    parts=[]
    for park in pockets:
        # Do not claim the whole planted platform just because it has a lamp.
        # Include the paved works and the beds reached by a planting drift.
        rim=park.base.difference(park.base.buffer(-.21,join_style='mitre',mitre_limit=1.51))
        stems=[(f.axis.x,f.axis.y) for f in fixtures
               if f.kind=='herb' and f.address==43500000+park.number]
        planted=(s.union_all(s.buffer(s.points(stems),1.46,quad_segs=5),grid_size=.01)
                 if stems else s.Polygon())
        parts.append(s.union_all([rim,park.boardwalk,planted.intersection(park.base)],grid_size=.01))
    return s.union_all(parts,grid_size=.01)

