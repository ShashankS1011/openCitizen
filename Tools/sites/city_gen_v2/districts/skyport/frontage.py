"""Reserve the public arrivals street before dividing the apron block into leases."""
from __future__ import annotations

from math import dist
import shapely as s

from ...quarters import survey
from ...quarters.plan import Axis
from ..promenade import Pathways, Lane, Street
from .access import BLOCK, HOST, EDGE, FRONT


def arrange(site, street, *, source=None):
    if site.bid != BLOCK:
        return street
    city = survey.load() if source is None else source
    rows = [row for row in city['instances'] if city['block_part_ids'][row[0]] == HOST]
    if len(rows)!=1 or len(rows[0])!=6:
        raise ValueError('Missing Skyport ground reference')
    _,_,x,y,_,angle = rows[0]
    apron = Axis(x,y,angle)

    def position(at):
        point = s.Point(apron.xy(at,EDGE+1.0))
        return tuple(site.axis.local_geometry(point).coords[0])

    goals = dict(street.goals)
    # Public junctions on the existing avenue, independent of shop turnover.
    trunks = [k for k in goals if k.startswith('street') or k in street.gates]
    west, east = position(-78.), position(82.)
    if not street.region.covers(s.LineString([west,east])):
        raise ValueError('Passenger promenade outside surveyed public ground')
    _,end,start = FRONT.split()
    goals[end],goals[start] = east,west
    route = Lane(end,start,(east,position(-46.),west),4.38,'lane')
    links = [*street.links,route]
    # Give arriving passengers two real streets out to the district.
    # Keep a run of targets on the pavement so shops open onto this walk.
    for i in range(1,20):
        goals['arrival'+str(i)] = position(-78.+8.*i)
    graph = Pathways(street.region,goals)
    used = []
    for at in (start,'arrival4'):
        available = [k for k in trunks if all(dist(goals[k],p)>9. for p in used)]
        if not available:
            raise ValueError('Missing independent exits to the apron avenue')
        target = min(available,key=lambda k:(graph.distance(at,k),k))
        used.append(goals[target])
        # End on the primary avenue so its grading pass inserts the
        # measured shared knot at precisely this point.
        direct = (goals[at],goals[target])
        path = direct if street.region.covers(s.LineString(direct)) else graph.route(at,target)
        links.append(Lane(at,target,path,3.28,'lane'))
    return Street(street.region,goals,links,street.gates,street.doors)
