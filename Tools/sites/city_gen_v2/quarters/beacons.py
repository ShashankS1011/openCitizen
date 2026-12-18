"""One exhibition building per chosen district, each on an approved through lot.

The artwork and host share a 22 x 14 m foundation. Pick from the valid lots at
the district's focal site, respecting sight lines as well as the rail gauge.
The repeated housing types can surround it, never duplicate the landmark.
"""
from dataclasses import replace
import math

import shapely as s

TARGETS = {
    223:('sound',-3510.,595.),      # quay, marine survey
    113:('crucible',1212.,783.),    # foundry, district plant
    729:('orchard',-48.,553.),      # Capitol, public conservatory
}


def install(b,lib):
    if b.id not in TARGETS:
        return
    family,x,y=TARGETS[b.id]
    key='mb43_'+family
    item=lib.arts[key]
    h=item['height_m']
    walls=b.site.overhead.shapes(b.site,b.i,h+.38,min_z=-.76)
    ranked=[]
    for i,p in enumerate(b.parcels):
        if p.kind!='court' or not p.through or p.key!='cc41_cove_22':
            continue
        if (item['width_m'],item['depth_m'],item['through'])!=(p.width,p.depth,True):
            raise ValueError('Beacon ground plan changed')
        if p.dx!=0. or p.dy!=0. or s.intersects(walls,p.shape).any():
            continue
        ranked.append((math.hypot(p.axis.x-x,p.axis.y-y),i))
    if not ranked:
        raise ValueError(f'No clear ground or skyline for {key} on {b.id}')
    _,i=min(ranked)
    b.parcels[i]=replace(b.parcels[i],key=key,height=h)

