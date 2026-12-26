"""Treat the height left between the roads and the retained tower terraces."""
from __future__ import annotations

from collections import defaultdict
import json

from ...quarters import survey as cadastral
from ...urban_blocks import kit
from . import bands, finish, flights, regrade
from .survey import Map


def _landings(hosts, walls, dest, output):
    """Solve both sides of a raised parcel without an existing road stair."""
    result = defaultdict(list)
    for h in hosts:
        for portal, point in enumerate(h.portals()):
            for wall in walls:
                arrival = next(flights.fit(wall, h, portal, point), None)
                if not arrival:
                    continue
                a,b = arrival.margin
                if any(a < r.margin[1] and b > r.margin[0] for r in result[wall.edge]):
                    continue
                result[wall.edge].append(arrival)
                m = kit.studio()
                flights.cast(m, arrival, h.district)
                key = f'ub49_stoop_{h.address}_{portal}'
                output['parts'].append(kit.export(m, key, dest))
                output['placements'].append([key, [*wall.xyz(arrival.x, 0.), wall.axis.angle]])
                output['stairs'].extend(arrival.walks(wall))
                break
    if len(result) < 2:
        raise ValueError(f'No through route across raised tower parcel {hosts[0].bid}')
    return result


def stage(work, data, jobs, towers, *, folders, supports, refits):
    """Choose the entrance first, then the deepest wall the street will take."""
    lots = defaultdict(list)
    for h in towers:
        lots[h.bid].append(h)
    atlas = Map(folders)
    existing = {r['block_id'] for r in cadastral.chunks(
        json.loads(cadastral.GEOMETRY.read_bytes()), "terrace_access")}
    repairs = regrade.REFACE
    if 797 in lots:
        # The observatory stair ends inside the coping on Pier 17.
        # Its last exposed riser was 219 mm above the previous tread.
        repairs = (*repairs, (797, 0))
    updates = regrade.stage(work, folders=folders, atlas=atlas, refits=repairs)
    dest = work/'meridian_works'
    proposals = []
    for bid, hosts in sorted(lots.items()):
        walls = list(atlas.walls(bid))
        mouths = {} if bid in existing else _landings(hosts, walls, dest, updates)
        for wall in walls:
            proposals.extend(bands.seats(wall, hosts[0].district, mouths.get(wall.edge, ())))
    # Keep both landing arms free. Screen against the actual stair skins as
    # well as the existing fitted arcades, shops, overhead bridges and roads.
    seats, stats = bands.screen(proposals, data, jobs, folders=folders,
                                 supports=[*supports, *updates['placements']], refits=refits,
                                 reserved=[s['points'] for s in updates["stairs"]])
    parts, poses = finish.courses(seats, dest)
    updates['parts'].extend(parts)
    updates['placements'].extend(poses)
    updates['summary'] = dict(stats, lots=len(poses), arms=len(updates['stairs']))
    return updates
