"""Tenant equipment with a reserved footprint at the real shop sill."""
from __future__ import annotations
from collections import Counter, defaultdict
from math import hypot

import shapely as s

from .. import mounted
from ..merchants47 import catalogue as cat
from ..tenants50.catalogue import SHADES
from .interiors import trim
from .plans import Let, RUN, union, contour, clean
from .sections import catalogue


def exposed(town,level):
    """Area free for additions while maintaining approaches and headroom."""
    floor=town.floor(level)
    plane=town.site if not level else floor.plate
    exclude=[*trim(town,level)]
    for j,p,_,_ in town.ports:
        if j==level:exclude.append(s.Point(p).buffer(.687))
    for x,y,r,j in town.pillars:
        if j==level:exclude.append(s.Point(x,y).buffer(1.171))
    for f in town.stairs:
        if level in (f.lower,f.lower+1):
            exclude.append(f.axis.box(-2.47,-1.871,RUN+2.479,1.871))
    for j,a,span,gap,_ in town.entries:
        if j==level:exclude.append(a.box(-gap*.5-.22,-span*.5-1.33,gap*.5+.22,span*.5+1.33))
    for k,a in town.landmarks:
        if k.endswith('_corona'):
            exclude.append(s.Point(a.x,a.y).buffer(9.77))
    base=contour(plane,-.26)
    hard=clean(base.difference(union(exclude)))
    # Upper shades clear doors but cannot project into a stair or a tree
    # column. An outside seat needs a further walking margin on every side.
    air=clean(base.difference(union([g for g in exclude if g.area>3.5])))
    s.prepare(hard)
    s.prepare(air)
    return hard,air


def mounts(town):
    done=defaultdict(list)
    awnings=defaultdict(list)
    street_room=defaultdict(list)
    aisle={j:exposed(town,j) for j in sorted(set(item.level for item,*_ in town.fronts))}
    free={j:town.floor(j).solids for j in aisle}
    for g in free.values():s.prepare(g)
    def recent(key,q,r):
        return any((h==q.level or r>28.) and hypot(q.axis.x-x,q.axis.y-y)<r for x,y,h in done[key])
    def add(q,key,axis,role):
        town.attachments.append(Let(key,axis,q.level,role,q.plot))
        done[key].append((axis.x,axis.y,q.level))
    # Alter the activity, stock and shade independently. Physical geometry,
    # addresses and walkability come from the same seed at every distance.
    for q,w,d,entry in town.fronts:
        at=q.axis
        j=q.level
        hard,air=aisle[j]
        def pick(*salt):
            return town.seed_at(q.plot,q.key,at.x,at.y,j,*salt)
        if q.key=='nl41_optic':
            add(q,'nl41_optic_glass',at,'pane')
        choices=sorted(mounted.choices(q.key),key=lambda v:len(done[v.key])*.14+pick('trade',v.key))
        placed=False
        if choices and pick('task')<.64:
            for fit in choices:
                if recent(fit.key,q,25.3):continue
                x,y,u,v=fit.box
                g=at.box(x,y,u,v)
                # Some of the service sockets touch the host's own post.
                outside=at.box(x,y,u,min(v,-.184))
                if free[j].intersects(outside) or not hard.covers(g):continue
                if any(g.distance(k)<1.656 for k in street_room[j]):continue
                street_room[j].append(g)
                town.ties.append((j,g))
                add(q,fit.key,at.subframe(fit.x,0.),'merchant')
                placed=True
                break
        # A wall fitting is one specific tenant's equipment. These have
        # bounded mouths and have been checked against their host's doorway.
        if not placed and q.key.startswith('nl41_') and pick('hanging')<.82:
            candidates=cat.FRONTS.get(q.key[5:],())
            for design in sorted(candidates,key=lambda k:pick('rack',k)):
                key=cat.key(design)
                if recent(key,q,27.3):continue
                add(q,key,at,'shelf')
                if design in cat.HOT:add(q,cat.key(cat.VAPOR),at,'steam')
                break
        if pick('shade')>(.49 if j<2 else .34):continue
        options=SHADES[w]
        choice=min(options,key=lambda k:pick('cape',k))
        key='nl41_cape'+choice
        if recent(key,q,14.):continue
        b=catalogue()[key]
        start=b['bounds_min']
        end=b['bounds_max']
        sheet=at.box(start[0],start[1],end[0],-.188)
        if not air.covers(sheet) or free[j].intersects(sheet):continue
        if any(sheet.distance(other)<.027 for other in awnings[j]):continue
        awnings[j].append(sheet)
        add(q,key,at,'awning')

