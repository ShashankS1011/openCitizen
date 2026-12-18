"""Independent checks on a finished block release, outside Unreal.

Rebuilds the reachable parts of each terrace with all columns present.
The rail tests use the actual high-line elevation at the site of each piece.
This is intentionally independent of the order in which proposals were seated.
"""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
import math

import numpy as np
import shapely as s

from . import canopies, network, street_rooms
from .plan import Axis, Parcel
from .publish import City, MASTER, read, packed
from .survey import occupancy, report, skyline


def rows(work, name, item):
    for row in read(work / (name+'.json')):
        yield item(**dict(row, axis=Axis(**row['axis'])))


def groups(collection):
    result = defaultdict(list)
    for p in collection:
        result[p.block].append(p)
    return result


def height(piece, lib, catalog):
    if piece.key in lib.arts:
        return lib.arts[piece.key]['bounds_max'][2]
    if hasattr(piece,'height'):
        return piece.height
    if piece.key in catalog:
        return catalog[piece.key]['extent'][5]
    if piece.key == 'urb_back_alley_16m':
        return 5.5
    raise KeyError(piece.key)


def clearances(city, index, occupants, fittings):
    """One check for the full height plots and one per low occupied height.

    The safety volume of the rail is defined independently of the detailed
    mesh. Do not conclude that a cabin between the two tracks is safe merely
    from checking the thin track art.
    """
    site = city.site
    lib = city.lib
    ground = site.blocks[index]['z']
    arms = defaultdict(list)
    footprints = []
    for q in fittings:
        if q.address>=200000 and q.kind not in ('prop', 'bench', 'frontage'):
            arms[q.address].append(q)
        if q.key in lib.arts:
            meta = lib.arts[q.key]
            footprints.append((q, q.axis.box(*meta['bounds_min'][:2], *meta['bounds_max'][:2]),
                               q.z-ground+meta['bounds_max'][2]))
        elif q.key=='meridian_next_linden':
            footprints.append((q,s.Point(q.axis.x,q.axis.y).buffer(3.71),q.z-ground+6.813))
    for p in occupants:
        footprints.append((p,p.shape,p.height))

    if not footprints:
        return
    # All original building components except the grouped overhead sections.
    where = site.assets.query(site.poly[index].buffer(4))
    valid = where[(~site.overhead.grouped[where]) & (site.hi[where]>ground-.76)]
    objs = site.assets.shapes[valid]
    above = site.overhead.near.query(site.poly[index].buffer(4.))
    obstructions = np.concatenate((objs, site.overhead.parts[above]))
    low = np.concatenate((site.lo[valid],site.overhead.low[above])) - ground
    tree = s.STRtree(obstructions)
    def label(j):
        return site.rows[valid[j]][0] if j < len(valid) else 'viaduct'
    for piece, poly, roof in footprints:
        blockers = tree.query(poly,predicate='intersects')
        for j in blockers[low[blockers] < roof + .002]:
            yield 'old object', piece.key, label(j), round(low[j],2)
    # The ground floor is owned exclusively. Touching party walls are fine.
    # Some raised pocket gardens occupy a block with no building at all.
    envelopes = np.asarray([p.shape for p in occupants],dtype=object)
    left, right = s.STRtree(envelopes).query(envelopes,predicate='intersects')
    for i,j in zip(left,right):
        if j>i and envelopes[i].intersection(envelopes[j]).area>.001:
            yield 'overlap',occupants[i].key,occupants[j].key
    for p in occupants:
        if p.kind=='passage':
            if not arms[p.address]:
                yield 'missing passage',p.address
            if p.key!='stair':
                seq=set(q.kind for q in arms[p.address])
                if not seq.intersection({'service','wing','workshop'}):
                    yield 'unfaced',p.address
        # Original paths and landings take precedence over every later pass.
        for kind in ('civic','walks','alleys'):
            if site.protected[kind].query(p.shape).size:
                yield 'protected',kind,p.key


def access_checks(city, index, occupants, fittings):
    site = city.site
    bid = site.blocks[index]['block_id']
    access = network.Access(site,index,city.gates[bid])
    solids = [g for q in fittings for g in street_rooms.ground(q,city.lib)]
    claimed = [q for q in fittings if q.kind in ('pavilion','seat')]
    walls = [p.shape for p in occupants]
    for q in claimed:
        footprint=street_rooms.clearance(q,city.lib)
        if any(footprint.intersection(w).area>.001 for w in walls if footprint.intersects(w)):
            yield 'furniture overlap',q.key
        walls.append(footprint)
        for tag in ('civic','walks','alleys'):
            if site.protected[tag].query(footprint).size:
                yield 'reserved space',q.key,tag
    if solids:
        for poly in solids:
            if not access.surface.covers(poly):
                yield 'unsupported prop'
        access.open = access.open.difference(s.union_all(solids).buffer(access.radius))
    checks = access.test(occupants)
    for row, v in zip(occupants,checks,strict=True):
        if not network.acceptable(v,row):
            yield 'no access',row.key,str(v)
        if row.kind in ('garden','hall') or row.key=='bazaar':
            for sign in (-1,1):
                position = (0.,sign*(row.depth*.5+1.02)) if row.key=='bazaar' else (sign*(row.width*.5+1.02),0.)
                pt = s.Point(*row.axis.xy(*position))
                if not any(access.components[k].covers(pt) for k in access.active):
                    yield 'side entry',row.key, sign


def run(city, lots, fittings, ids):
    flags = Counter()
    notes = []
    groups_lots = groups(lots)
    groups_extra = groups(fittings)
    for block in ids:
        parcels = groups_lots[block]
        extra = groups_extra[block]
        if not parcels and not extra:
            continue
        for probe in (clearances, access_checks):
            for error in probe(city, city.site.by_id[block], parcels, extra):
                flags[error[0]] += 1
                notes.append([block,*error])
    return flags,notes


def audit(work, block=None, libraries=()):
    catalog = read(MASTER)
    from .publish import KIT
    city = City(catalog,roots=[*libraries,KIT],stairs=True)
    lots = list(rows(work,'plots',Parcel))
    fittings = list(rows(work,'fixtures',canopies.Fixture))
    chosen = block or city.site.by_id
    flags, notes = run(city,lots,fittings,chosen)
    recap = dict(issues=flags, count=len(notes))
    print('issues', flags, flush=True)
    if notes:
        print(*notes[:6],sep='\n')
    site = city.site
    if not block:
        primary = skyline(site.shells,catalog)
        old = occupancy(site.poly,primary)
        revised = occupancy(site.poly,np.concatenate((primary,[p.shape for p in lots])))
        recap.update(before=report(site.blocks,site.poly,old),
                     after=report(site.blocks,site.poly,revised))
        print('building envelope area by block',recap['before']['All'],recap['after']['All'])
    (work/'audit.json').write_bytes(packed(dict(**recap,report=notes)))
    return len(notes)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('work', type=Path)
    cli.add_argument('--block',type=int,action='append',default=[])
    cli.add_argument('--library',type=Path,action='append',default=[])
    args = cli.parse_args()
    raise SystemExit(1 if audit(args.work,args.block,args.library) else 0)
