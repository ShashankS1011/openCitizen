"""Build the occupied cross-section of a street.

Two back-to-back market halls share a spine of service rooms. Columns beside
a passage keep carrying the next floor if the hall is cut in half. Successive
levels can have a different depth, orientation and rhythm, or span a street.
"""
from __future__ import annotations

from collections import Counter
from functools import lru_cache
import itertools
import json
import random
from pathlib import Path

import shapely as s

from .plans import CLEAR, PITCH, Let, Face, Axis, middle, contour, union
from ..nightlane.catalogue import UNITS
from ..tenants50.catalogue import UNITS as TENANTS
from ..quarters.wards import unit

KIT=Path(__file__).resolve().parents[4]/'SourceAssets/generated/loc_kit'


@lru_cache(None)
def catalogue():
    book={}
    for directory,manifest in (('meridian_courtcity','court_city'),
                               ('meridian_beacons','meridian_beacons'),
                               ('meridian_frontage','meridian_frontage'),
                               ('meridian_corners','meridian_corners'),
                               ('meridian_exchange44','exchange44'),
                               ('meridian_night_lane','meridian_night_lane_manifest')):
        src=KIT/directory/(manifest+'.json')
        if src.is_file():
            for item in json.loads(src.read_bytes())['parts']:
                book[item['id']]=item
    return book


@lru_cache(None)
def cuts(n,slots):
    if n<=0:
        return ((),) if n==0 else ()
    return tuple((w,*tail) for w in slots for tail in cuts(n-w,slots) if w<=n)


def tenancies(town,name,face,z,width,span,side,max_depth,rng):
    """Variation in the activity of a street happens at the scale of one bay.

    The technical cabinets have real depth. They line the backs of working
    rooms or a shaft, never the far side of an unbuilt plot.
    """
    n=int(width)
    if width != n or n%2 or n<4 or n>32:
        raise ValueError(('market width',name,width))
    choices=tuple(w for w in (4,6,8) if (w/2+1)<=max_depth)
    lines=cuts(n,choices)
    if not lines:
        town.footings[z].append(face.box(-width*.5,0.,width*.5,span*.5))
        town.walls.append(Face(face,width,z,name,'plant'))
        return
    row=max(lines,key=lambda r:len(set(r))*.9+(sum(a!=b for a,b in zip(r,r[1:]))+.8)*.25+rng.random()*1.8)
    log=Counter()
    mechanical=town.style in ('works','kiln','tackle','hangar')
    food=town.style in ('after','kitchen','bazaar','spark','pier','quay')
    prior=''
    cursor=-n*.5
    for j,w in enumerate(row):
        x=cursor+w*.5
        cursor+=w
        active= rng.random() < (.80 if food else .65 if mechanical else .74) or not log and len(row)==1
        options=[]
        for k,(extent,d,entry,opening,usable) in UNITS.items():
            if k=='dispatch' or w!=extent or d>max_depth:
                continue
            # The full-depth dispatch would need an opening in the spine.
            score=rng.random()*2.45 + 2.6*(active==(entry is not None)) - 2.28*log[k] - 1.77*(prior==k)
            if mechanical and k in ('valve','lung','splice','overhaul'):score+=1.35
            if food and k in ('broth','tap','dye','ice'):score+=1.13
            if not (mechanical or food) and k in ('garden','optic','iris'): score+=1.34
            options.append((score,k))
        if not options:
            continue
        _,key=max(options)
        prior=key
        log[key]+=1
        _,d,entry,opening,_=UNITS[key]
        # Recess the threshold in a common structural frame.
        at=face.subframe(x,.252)
        asset='nl41_'+key
        if entry is not None and town.seed_at(name,z,j,face.x,face.y,'trade')<.51:
            options=[k for k,(extent,depth,*_) in TENANTS.items() if extent==w and depth==d]
            if options:
                index=int(town.seed_at(name,z,j,key,'inside')*len(options))
                trade=options[index]
                _,d,entry,opening,_=TENANTS[trade]
                asset='tn50_'+trade
        item=Let(asset, at,z,'booth',name)
        g=at.box(-w/2,-.18,w/2,d)
        town.occupy(item,g,CLEAR)
        town.fronts.append((item,w,d,entry))
        inner=span*.5-.252-d
        if inner>.005:
            # The plant core between an outside wall and its tenant. Its ends
            # only show where neighbouring rooms have a different depth.
            town.footings[z].append(at.box(-w*.5,d,w*.5,d+inner))
        if entry is not None:
            town.ports.append((z,at.xy(entry,-1.35),item.key,name))
    town.walls.append(Face(face,width,z,name,'arcade'))


def piers(town,name,basis,width,depth,level,shaft=None,dress=True):
    """Remove a public crossing from a continuous building footing."""
    if depth<7.1:
        raise ValueError((name,depth))
    x=-width*.5
    lengths=[width] if not shaft else (shaft[0],shaft[1])
    for part,w in enumerate(lengths):
        dx=x+w*.5
        x+=w+(width-sum(lengths))
        bays=basis.subframe(dx,0.)
        rng=random.Random(int(town.seed_at(name,level,part,'rent')*(2**32)))
        town.wings.append((bays,w,depth,level,name))
        for side in (-1,1):
            frame=bays.subframe(0,side*depth*.5,0 if side<0 else 180)
            if not dress or rng.random()<(.14 if level==0 else .25):
                town.footings[level].append(frame.box(-w*.5,0,w*.5,depth*.5))
                town.walls.append(Face(frame,w,level,name,'plant'))
            else:
                tenancies(town,name,frame,level,w,depth,side,depth*.5-.32,rng)
    if shaft:
        gap=width-sum(lengths)
        if gap<2.8:
            raise ValueError(('narrow',name))
        pos=basis.subframe((lengths[0]-lengths[1])*.5,0)
        town.entries.append((level,pos,depth,gap,name))


def crown(town,name,key,basis,level,*,role='court'):
    item=catalogue()[key]
    w,d=item['width_m'],item['depth_m']
    axis=basis
    place=Let(key,axis,level,role,name)
    shape=axis.box(-w*.5,-d*.5,w*.5,d*.5)
    town.occupy(place,shape,item['height_m'])
    for exit in item['exits']:
        # A side gate can open directly onto the adjacent shop's arcade.
        # Preserve *all* of these openings in the walk and furnishing plans.
        x,y,_=exit['point']
        a,b,_=exit['facing']
        town.ports.append((level,axis.xy(x+1.06*a,y+1.06*b),key,name))
    return shape


def tower_row(town,name,frame,deck,width,depth,masses,offset=0.):
    items=[]
    for a in masses.split():
        reverse=a.startswith('~')
        slug=a.lstrip('~')
        key=slug if slug in catalogue() else 'cc41_'+slug
        items.append((key,reverse))
    along=sum(catalogue()[key]['width_m'] for key,_ in items)
    # Pin the arcade centreline of each contiguous row. A building's
    # sidewalk may be almost 5m from the axis of its footprint. Aligning the
    # front wall of adjacent towers is insufficient when their depths differ.
    centres=[]
    for side,indices in itertools.groupby(items,key=lambda row:row[1]):
        row=list(indices)
        spans=[]
        sign=1 if side else -1
        for key,_ in row:
            info=catalogue()[key]
            available=(depth-info['depth_m'])*.5
            clearance=-info['exits'][0]['point'][1]
            spans.append((clearance,available))
        lo=max(c-d for c,d in spans)
        hi=min(c+d for c,d in spans)
        if lo>hi+.0001:
            raise ValueError(('arcade alignment',name,row,lo,hi))
        nominal=max(c for c,_ in spans)+.8+1.34*town.seed_at(name,row[0][0])
        sidewalk=min(hi,max(lo,nominal))
        centres.extend(sign*(sidewalk-c) for c,_ in spans)
    cursor=-along*.5+offset
    for (key,reverse),y in zip(items,centres):
        item=catalogue()[key]
        w,d=item['width_m'],item['depth_m']
        if d>depth+.01 or abs(cursor+w*.5)+w*.5>width*.5+.001:
            raise ValueError((key,name,w,d,along,depth))
        pose=frame.subframe(cursor+w*.5,y,180 if reverse else 0)
        crown(town,name,key,pose,deck)
        cursor+=w


def works(town,name,x,y,w,d,masses,*,angle=0,shaft=None,step=None,apron=2.77,top_margin=2.84,offset=0):
    if name in town.names:
        raise ValueError(name)
    town.names.add(name)
    frame=middle(x,y,w,d,angle)
    piers(town,name,frame,w,d,0,shaft)
    town.overlook(1,frame.box(-w*.5,-d*.5,w*.5,d*.5),apron)
    level=1
    if step is not None:
        # A second, recessed inhabited storey. The lower roof is a gallery,
        # not a second terrain. Offset it with respect to its bearing line.
        width,depth,dx,dy,crossing=step
        frame=frame.subframe(dx,dy)
        w,d=width,depth
        piers(town,name,frame,w,d,1,crossing)
        town.overlook(2,frame.box(-w*.5,-d*.5,w*.5,d*.5),top_margin)
        level=2
    if masses:
        tower_row(town,name,frame,level,w,d,masses,offset)


def finish(town):
    for deck,cores in town.footings.items():
        mass=union(cores)
        town.footings[deck]=mass
        for k,solid in enumerate(s.get_parts(mass)):
            town.build('core%d'%k,solid,deck,CLEAR)
    return town
