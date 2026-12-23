"""Build the ground courses for a surveyed layout and sign both together.

    python3 -B -m Tools.sites.city_gen_v2.quarters.finish Intermediate/Quarters --publish

The intermediate layout is immutable. A failed bake, review of an old plan, or
single-district experiment cannot publish a decorative skin on the wrong city.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np

from . import audit, canopies, paving, public_space
from .plan import Parcel
from .publish import MASTER, LAYOUT, STAMP, KIT, City, read, packed, header, source

MANIFEST='meridian_paving.json'
SCHEMA='meridian_paving_v1'


def tiles(plans, n):
    """Partition by occupied land rather than cutting the floor on a grid.

    A platform, all its accents and the approaches to its doors stay in one
    Nanite mesh, including on the acute corners of the old city.
    """
    if n==1 or len(plans)<2:
        yield plans
        return
    centre=np.array([p.plane.centroid.coords[0] for p in plans])
    order=np.argsort(centre[:,np.ptp(centre,axis=0).argmax()],kind='stable')
    sizes=np.cumsum([plans[i].land.area+128 for i in order])
    half=n//2
    cut=min(len(plans)-1,int(np.searchsorted(sizes,sizes[-1]*half/n))+1)
    yield from tiles([plans[i] for i in order[:cut]],half)
    yield from tiles([plans[i] for i in order[cut:]],n-half)


def weather_tiles(plans,book,count):
    # Nanite meshes get one set of custom-data scalars per instance. Keep
    # covered neon alleys out of the same instance as the clean civic floors.
    from collections import defaultdict
    bins=defaultdict(list)
    for p in plans:
        q=book[p.block]
        bins[(p.zone,q.trade)].append(p)
    # Spend the remaining model budget on the large, fragmented clusters.
    weights={k:sum(p.land.area+126 for p in group) for k,group in bins.items()}
    n={k:1 for k in bins}
    for _ in range(max(count-len(bins),0)):
        k=max((a for a in bins if len(bins[a])>n[a]),key=lambda a:weights[a]/n[a])
        n[k]+=1
    for k in sorted(bins):
        yield from tiles(bins[k],n[k])


def grouped(floors,book,sectors):
    """Keep unaffected paving meshes stable across construction projects.

    Recreate the exact same sectors and local pivots outside the project.
    Only membership is cached. Every GLB is built from the current terrain.
    A re-zoned block or new terrace triggers a fresh spatial partition.
    """
    grid=read(Path(__file__).with_name('paving_grid_v40.json'))
    at={p.block:p for p in floors}
    groups=[[at[k] for k in row if k in at] for row in grid]
    if (len(grid)==sectors and len({k for row in grid for k in row})==sum(map(len,grid))
            and sum(map(len,groups))==len(floors)
            and all(len({(p.zone,book[p.block].trade) for p in group})==1 for group in groups)):
        yield from groups
    else:
        yield from weather_tiles(floors,book,sectors)


def fit(city, catalog, work, directory, sectors, reserved=()):
    lots=audit.groups(city.plots)
    extra=audit.groups(city.extra)
    layout=public_space.TerracePlan(city.site,catalog,lots,extra)
    floors=[layout.concrete(j) for k,j in city.site.by_id.items() if k not in reserved]
    area=[g.measures() for g in floors]
    report=dict(summary=public_space.overview(area),blocks=area)
    print('Land use',report['summary'],flush=True)
    (work/'spaces.json').write_bytes(packed(report))
    directory.mkdir(exist_ok=True,parents=True)
    parts=[]
    for i,group in enumerate(grouped(floors,city.wards,sectors)):
        centres=[(*p.plane.centroid.coords[0],p.level) for p in group]
        position=[round(float(q)) for q in np.average(centres,axis=0)]
        # All deck surfaces are at local z <= 0.30 m. The installed
        # master treats floor triangles above 2.6 m as weatherproof roofs.
        position[2]=int(np.ceil(max(p.level for p in group)))
        key=f'mp45_{i:03d}'
        item=paving.sector(key,group,directory,position)
        item['blocks']=[p.block for p in group]
        item['reference']=max(group,key=lambda p:p.land.area).block
        parts.append(item)
        print(key,len(group),item['triangles'],flush=True)
    from . import street_courses
    parts.extend(street_courses.build(city.site, city.wards, directory,
                                      first=max(100, len(parts)), active=reserved))
    return report['summary'],parts


def attach(layout, doc):
    keys=layout['block_part_ids']
    decks=[]
    for p in doc['parts']:
        key=p['id']
        path=p['path']
        if key in keys or path!=f'{paving.FOLDER}/SM_{key}.SM_{key}':
            raise ValueError('Paving identity conflict '+key)
        decks.append([len(keys),0,*p['position'],0.])
        keys.append(key)
        layout['blocks'].append(path)
        layout['required'].append(path.split('.')[0])
    end=layout['cuts'][0]
    layout['instances'][end:end]=decks
    layout['cuts']=[k+len(decks) for k in layout['cuts']]
    layout['required'].sort()
    layout['package_count']=len(layout['required'])
    layout['paving_profiles']=[[p['path'],p['reference']] for p in doc['parts']]
    layout['paving']=hashlib.sha256(packed(doc)).hexdigest()


def finish(work, publish=False, libraries=(), sectors=32):
    if publish and libraries:
        raise ValueError('Publish only the installed art library')
    base=(work/LAYOUT.name).read_bytes()
    layer=json.loads(base)
    cat=read(MASTER)
    city=City(cat,[*libraries,KIT],stairs=True)
    city.plots=list(audit.rows(work,'plots',Parcel))
    city.extra=list(audit.rows(work,'fixtures',canopies.Fixture))
    if 'survey' not in layer or 'paving' in layer or layer['plots']!=len(city.plots):
        raise ValueError('A complete, unpaved city is needed')
    parent=source().read_bytes()
    if (work/STAMP.name).read_text()!=header(parent,base):
        raise ValueError('Stale survey')
    if publish:
        checked=read(work/'audit.json')
        if checked['count'] or checked['after']['All']['blocks']!=len(city.site.by_id):
            raise ValueError('Clearance check failed')
    directory=work/'meridian_paving'
    if publish and layer.get('sections'):
        raise ValueError('Finish reserved sites with urban_blocks.publish')
    summary,parts=fit(city,cat,work,directory,sectors,layer.get('sections',()))
    doc=dict(schema=SCHEMA,folder=paving.FOLDER,layout=hashlib.sha256(base).hexdigest(),
             sections=summary,parts=parts)
    (directory/MANIFEST).write_bytes(packed(doc))
    attach(layer,doc)
    complete=packed(layer)
    certificate=header(parent,complete)
    signed=work/'finished'
    signed.mkdir(exist_ok=True,parents=True)
    (signed/LAYOUT.name).write_bytes(complete)
    (signed/STAMP.name).write_text(certificate)
    from ....unreal.import_meridian_paving import validate
    validate(directory, signed/LAYOUT.name)
    if publish:
        if LAYOUT.read_bytes()!=base or STAMP.read_text()!=header(parent,base) or source().read_bytes()!=parent:
            raise ValueError('Regenerate against the current lot plan')
        paving.DEST.mkdir(parents=True,exist_ok=True)
        for f in [*(p['id']+'.glb' for p in parts),MANIFEST]:
            shutil.copyfile(directory/f,paving.DEST/f)
        LAYOUT.write_bytes(complete)
        STAMP.write_text(certificate)
    print(len(parts),'sectors,',sum(p['triangles'] for p in parts),'triangles,',layer['paving'])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('work',type=Path)
    ap.add_argument('--publish',action='store_true')
    ap.add_argument('--library',type=Path,action='append',default=[])
    args=ap.parse_args()
    finish(args.work,args.publish,args.library)
