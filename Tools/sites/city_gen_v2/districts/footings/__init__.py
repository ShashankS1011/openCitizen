"""Fit bonded, shallow relief to retained concrete tower and portal bases."""
from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from Tools.sites.city_gen_v2.urban_blocks import kit
from . import clearance, lower, relief


PREFIX = 'ub49_foot_'


def grouping(slots):
    """Instance each bay only on the subset of hosts where it is clear.

    Equal subsets share a mesh. A stair or tree masking one end of one
    building should neither duplicate nor remove all of its neighbors.
    """
    receivers = defaultdict(list)
    hosts, bays = {}, {}
    for q in slots:
        hosts[q.building.row] = q
        k = q.building.key, q.ordinal
        bays[k] = q.bay
        receivers[k].append(q.building.row)
    groups = defaultdict(list)
    for (key,order), house in sorted(receivers.items()):
        # Keep shared original meshes intact if the same set of hosts can
        # also carry a shallow screen. Each ordinal belongs to one class.
        groups[key,tuple(sorted(house)),bays[key,order].style in lower.STYLES].append(order)
    for (key,house,_), order in sorted(groups.items()):
        tag = sha256(f'{key}/{order}'.encode()).hexdigest()[:13]
        yield PREFIX+tag, [hosts[i] for i in house], [bays[key,i] for i in order]


def export(work, jobs, slots, plans=()):
    folder = Path(work)/'meridian_works'
    folder.mkdir(parents=True,exist_ok=True)
    proposals, parts = defaultdict(list), []
    if plans:
        from . import roadface
        skirts = [s for s in slots if s.bay.style=='return']
        for bid,part,placement in roadface.export(folder,plans,skirts):
            parts.append(part)
            proposals[bid].append(placement)
    for name, houses, bays in grouping(s for s in slots if s.bay.style!='return'):
        key = houses[0].building.key
        style = 2 if 'pilaster_tower' in key else 1 if 'slim' in key or 'airfoil' in key else 0
        m = kit.studio()
        for bay in bays:
            relief.build(m,bay,key.startswith('mc6_'),style)
        part = kit.export(m,name,folder)
        if not part['collision_triangles']:
            raise ValueError('Unbacked facade kit '+name)
        parts.append(part)
        for host in houses:
            proposals[host.bid].append([name,list(host.building.pose)])
    updated = [dict(job,placements=[*job['placements'],*proposals[job['bid']]]) for job in jobs]
    return dict(jobs=updated,parts=parts)


def stage(work, plan, jobs, *, folders=(), supports=(), refits=(), plans=()):
    """Run after bridge fitting, before publishing the final Works manifest."""
    if any(key.startswith(PREFIX) for job in jobs for key,_ in job['placements']):
        raise ValueError('Rebuild the survey from the original block assembly')
    slots, stats = clearance.fit(plan,jobs,folders=tuple(folders),supports=supports,
                                  refits=refits,plans=plans)
    stats.update(bays=len(slots), buildings=len({s.building.row for s in slots if s.bay.style!='return'}),
                 road_panels=sum(s.bay.style=='return' for s in slots),
                 blocks=len({s.bid for s in slots}))
    return dict(export(work,jobs,slots,plans),summary=stats)
