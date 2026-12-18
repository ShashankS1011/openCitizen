"""Publish measured walks through a complete ordinary block."""
from __future__ import annotations

from math import dist

from ..quarters import renewal
from ..urban_blocks.plans import PITCH
from ..urban_blocks.interiors import rooms
from ..urban_blocks.sections import catalogue
from ..urban_blocks.routes import Ways
from .pavements import navigate
from .construction import poses
from . import gardens
from .formation import LIFT,landing


def entries(g):
    """Street toe, public landing, then the first measured path centre."""
    for k,p in g.d.site.entries_used.items():
        yield 'entrance '+str(k),(*p.course,(*p.seed,0.))
    for k,line in g.d.original:
        yield 'existing '+k,tuple((*p,0.)for p in line.coords)
    for lane in g.street.links:
        yield lane.kind+' '+lane.source+' '+lane.finish,lane.route()


def inside(block):
    """Dedicated paths through galleries, side doors and narrow shop aisles."""
    for e in block.town.homes:
        if e.role not in ('court','suite'):continue
        plan=catalogue()[e.key]
        for r in plan['routes']:
            route=[]
            for x,y,h in r['points']:
                route.append((*e.axis.xy(x,y),e.level*PITCH+h))
            if e.role=='suite':
                # The room starts just past its door plane, the public
                # route ends one stride before. Include the entire sill.
                x,y,_=r['points'][0]
                where=min(plan['exits'],key=lambda q:dist(q['point'][:2],(x,y)))
                u,v,_=where['facing']
                sx,sy,_=where['point']
                route.insert(0,(*e.axis.xy(sx+1.06*u,sy+1.06*v),e.level*PITCH))
                if r['role']=='corner':
                    x,y,_=r['points'][-1]
                    end=min(plan['exits'],key=lambda q:dist(q['point'][:2],(x,y)))
                    u,v,_=end['facing']
                    sx,sy,_=end['point']
                    route.append((*e.axis.xy(sx+1.06*u,sy+1.06*v),e.level*PITCH))
            yield e.plot+' '+e.key+' '+r['role'],route


def document(g,extra=None,additional=(),placements=None):
    b=g.block
    if b.outside:
        guards=gardens.reserve(b.outside)
        for level,volumes in (extra or {}).items():
            guards.setdefault(level,[]).extend(volumes)
        extra=guards
        additional=(*gardens.promenades(b.outside),*additional)
    nav=navigate(b,extra)
    if nav.issues or nav.orphans:
        raise ValueError(('unreachable destination',b.id,nav.issues[:4],nav.orphans[:3]))
    if len({p.node for p in nav.entrances})>1:
        raise ValueError(('disconnected streets',b.id))
    edges=Ways(nav)
    walks=[]
    labels=[]
    counters=[]
    removed=g.d.parcel.removed
    retired=renewal.load().retire({b.id:removed}).rows if removed else ()
    def add(group,label,seq):
        if label.startswith('entrance '):
            gate=g.d.site.entries_used[int(label.split()[-1])]
            seq=list(landing(gate))
            seq.extend(b.street.lift([(*gate.seed,0.)]))
        elif group==4:
            seq=[(x,y,z+LIFT)for x,y,z in seq]
        else:seq=b.street.lift(seq)
        flat=[round(float(v),5)for pt in seq for v in g.d.site.xyz(*pt)]
        if len(flat)<6:raise ValueError(('short walk',b.id,group,label))
        walks.append([b.id,group,*flat])
        labels.append(label)
    for name,route in edges.survey():add(14,name,route)
    for name,route in entries(g):add(15,name,route)
    for name,route in inside(b):add(16,name,route)
    for name,route in additional:add(17,name,route)
    for e,role,width,path in rooms(b.town,0):
        if role!='booth':continue
        counters.append([len(walks),e.key])
        add(4,e.key+' at counter', [(*p,0.) for p in path])
    return dict(bid=b.id,walks=walks,counters=counters,labels=labels,removed=list(retired),
            placements=list(placements if placements is not None else poses(b)))

