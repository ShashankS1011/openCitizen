"""Build the walkable shell, anchored tenancies and architectural fittings."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
from time import monotonic

import numpy as np

from ..chunk_mesh import _GLB
from .. import boarding, mounted, soundhall
from . import night_market, concourse
from ..civic.finish import dressed
from ..quarters.fittings import limits
from ..viaduct.kit import write_visual
from .plans import Axis, Let, PITCH
from .sections import KIT
from .fabrication import studio
from . import deck, spines, steps, east_foundry, bearing, stalls, streets, kiln
from .finish import finish, soil
from .precision import mapped


FOLDER='/Game/Art/Modular/MeridianWorks'
DEST=KIT/'meridian_works'
SCHEMA='meridian_works_v1'
MANIFEST='meridian_works.json'
CENTER=Axis(136,70.,0.)


def validate_fixture(name,point,aim,axis):
    """Match FSpaceQuarterLights::Read both on export and when combining saved kits."""
    x,y,z = point
    a,b,c = aim
    u,v,w = axis
    if (not all(map(math.isfinite, (*point,*aim,*axis))) or
            (b*w-c*v)**2+(c*u-a*w)**2+(a*v-b*u)**2 < .2 or x*x+y*y+z*z > 20000):
        raise ValueError(f'Local fixture outside the engine envelope {name} at {(x,y,z)}')


def export(m,name,folder,study=False, *, window_bays=()):
    for light in m.lights:
        validate_fixture(name,light['point'],light['aim'],light['axis'])
    groups=m.mesh.triangles()
    document=_GLB(name)
    visible=[]
    # Single material slot per asset class. Stable, metre-scaled wall, lid
    # and end grain projections, including real side and underside triangles.
    for slot in sorted({k for k,_ in groups if k>=0}):
        faces=np.concatenate([t for (k,_),t in groups.items() if k==slot])
        if (name in ('ub49_stair','ub49_extractor','ub49_interchanger','ub49_support') or
                name.startswith(('ub49_wallfront_', 'ub49_loft_', 'ub49_sorting_', 'ub49_verge_', 'ub49_quay_',
                                 'ub49_streetgoods_', 'ub49_streetlife_', 'ub49_drydock_',
                                 'ub49_apron_hall_', 'ub49_courtgarden_', 'ub49_station_',
                                 'ub49_wash_', 'ub49_guildhall_', 'ub49_hood_', 'ub49_plaza_')) or
                name == soundhall.KEY or name in boarding.KEYS or name.removeprefix('ub49_') in mounted.SPACE):
            from ..tenants50.publish import center
            document.primitive(faces,m.mesh.materials[slot],smooth_cos=.745)
            center(document.doc['meshes'][0]['primitives'][-1],document)
        else:
            dressed(document,faces,m.mesh.materials[slot],project=mapped)
        visible.append(faces)
    if not study:
        finish(document)
        if getattr(m,'grime',None): soil(document,m.grime)
    if window_bays:
        # The dedicated room charts must not receive metre projections or wear masks.
        from ..windward import panes
        panes.glazing(document,window_bays)
        frames=np.asarray([v for v,_,_ in window_bays], dtype="<f4")
        visible.append(frames[:, [0,1,2,0,2,3]].reshape(-1,3,3))
    record=write_visual(document,folder)
    lower,upper=limits(np.concatenate(visible))
    record.update(path=f'{FOLDER}/SM_{name}.SM_{name}',bounds_min=lower,bounds_max=upper,
                  lights=m.lights,collision_triangles=0)
    stamp=hashlib.sha256((folder/(name+'.glb')).read_bytes())
    solids=[t for (_,collides),t in groups.items() if collides]
    if solids:
        data=np.concatenate(solids)
        proxy=_GLB(name+'_c')
        proxy.primitive(data,None)
        path=folder/(name+'_c.glb')
        proxy.write(path)
        stamp.update(path.read_bytes())
        a,b=limits(data)
        record.update(collision_bounds_min=a,collision_bounds_max=b,collision_triangles=len(data))
    record['signature']=stamp.hexdigest()
    return record


def projects():
    return (east_foundry.draft(), night_market.draft())


def pivot(town):
    return ('',CENTER) if town.bid==113 else (f'{town.bid}_',Axis(48.,48.,0.))


def shared():
    yield 'stair',steps.flight
    yield from mounted.fittings()
    yield 'support',bearing.upright
    yield 'extractor',stalls.extractor
    yield 'interchanger',stalls.interchanger
    yield 'intake',lambda m: stalls.cooling(m,False)
    yield 'diffuser',lambda m: stalls.cooling(m,True)
    yield 'soundhall',soundhall.build
    for bid,hall in concourse.HALLS.items():
        if hall.steps:
            yield f'entry{bid}',lambda m,q=hall: concourse.section(m,q)


def fittings(town):
    prefix,centre=pivot(town)
    def local(m):
        return m.moved(-centre.x,-centre.y)
    if town.bid==113:
        yield 'manifold',lambda m: kiln.plant(local(m),town)
    yield prefix+'grade',lambda m: streets.grade(local(m),town)
    for j in range(1,max(town.plates)+1):
        yield f'{prefix}landing{j}',lambda m,k=j: deck.deck(local(m),town,k)
    for k in sorted(town.footings):
        yield f'{prefix}structure{k+1}',lambda m,j=k: spines.core(local(m),town,j)


def placed(town):
    prefix,centre=pivot(town)
    if town.bid==113:
        yield Let('ub49_manifold',centre,3,'structure','returns')
    yield Let(f'ub49_{prefix}grade',centre,0,'structure','street')
    yield from town.homes
    for i,f in enumerate(town.stairs):
        yield Let('ub49_stair',f.axis,f.lower,'stairs','flight'+str(i))
    for j in range(1,max(town.plates)+1):
        yield Let(f'ub49_{prefix}landing{j}',centre,j,'structure','deck')
    for level in sorted(town.footings):
        yield Let(f'ub49_{prefix}structure{level+1}',centre,level,'structure','support')
    for key,a in town.landmarks:
        yield Let(key,a,0,'structure','atrium')
    yield from town.attachments


def layers(town):
    for q in placed(town):
        x,y,z,angle=q.pose()
        xy=town.basis.xy(x,y)
        yield q.key,[round(float(d),5) for d in (*xy,town.ground+z,(town.basis.angle+angle+180)%360-180)]


def compile_kit(folder=DEST,study=False,only=None):
    towns=projects()
    for town in towns:
        if issues:=town.validate():
            raise ValueError((town.bid,issues[:5]))
    folder.mkdir(exist_ok=True,parents=True)
    parts=[]
    for short,builder in (*shared(),*(pair for town in towns for pair in fittings(town))):
        if only and short not in only:continue
        t=monotonic()
        m=studio()
        builder(m)
        doc=export(m,'ub49_'+short,folder,study=study)
        parts.append(doc)
        print(doc['id'],doc['triangles'],doc['collision_triangles'],round(monotonic()-t,2),flush=True)
        del m
    if only:
        return
    from ..quarters.publish import MASTER, read, Site
    cat=read(MASTER)
    _,entries,_=concourse.set_out(Site(cat),cat)
    assemblies=[dict(block=t.bid,placements=list(layers(t))) for t in towns]
    doc=dict(schema=SCHEMA,folder=FOLDER,parts=parts,study=study,assemblies=assemblies,
             placements=[*(q for a in assemblies for q in a['placements']),*entries])
    (folder/MANIFEST).write_text(json.dumps(doc,indent=1)+'\n')
    return doc


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--dest',type=Path,default=DEST)
    cli.add_argument('--only',nargs='+')
    cli.add_argument('--study',action='store_true')
    args=cli.parse_args()
    if (args.only or args.study) and args.dest.resolve()==DEST:
        cli.error("Use a study directory for a partial build")
    compile_kit(args.dest,args.study,args.only)
