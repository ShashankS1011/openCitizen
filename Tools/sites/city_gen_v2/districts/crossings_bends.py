"""Follow the curb side of a folded sidewalk at an acute uphill junction."""

from __future__ import annotations

import math

import numpy as np
import shapely as s

from ..street_surface import lerp
from . import crossings as c
from .crossings_graph import Graph, _lane


def _folds(plan,road):
    """Find a crossed miter and its uphill continuation on this exact walk.

    The sidewalk ends can cross in XY while their curb corners still have
    a short, continuous slope. A planar union loses the intervening grade.
    Match graph nodes in XYZ to avoid connecting two stacked roads.
    """
    joins = {}
    folds = []
    for arm,stations in plan.strips:
        nodes = [Graph.node(_lane(arm,t,.255)) for t in (0.,1.)]
        if not all(p in road for p in nodes):
            continue
        for t,node in enumerate(nodes):
            joins.setdefault(node,[]).append((arm,stations,t,nodes[1-t]))
        polygon = s.Polygon([p[:2] for p in (*arm.start,*arm.end[::-1])])
        if not stations and not polygon.is_valid:
            folds.append((arm,nodes))
    for arm,nodes in folds:
        low,high = sorted(nodes,key=lambda p:p[2])
        reverse = road.index(high)<road.index(low)
        route = road[::-1] if reverse else road
        i = route.index(low)
        if not i or route[i+1]!=high:
            continue
        entry = math.dist(route[i-1][:2],low[:2])
        if entry < 3.:
            continue
        # Start the turn on the approach. Rejoin the ordinary path at
        # the next miter, only for compact corners with no intervening gate.
        lead = lerp(low,route[i-1],2.4/entry)
        for nxt,stations,u,end in joins[high]:
            if nxt is arm or math.dist(high[:2],end[:2])>8.:
                continue
            stops = sorted(stations,reverse=bool(u))
            marks = [Graph.node(_lane(nxt,v,.255,.135)) for v in stops]
            if route[i+2:i+3+len(marks)]!=[*marks,end]:
                continue
            t = nodes.index(low)
            for offset in (.04,.02):
                # Keep the nominal pins inside the sidewalk. Include all
                # dropped kerbs on the way back to the regular pavement.
                pins = [lead,_lane(arm,t,offset),_lane(arm,1-t,offset)]
                pins.extend(_lane(nxt,v,offset,.135) for v in stops)
                pins.append(_lane(nxt,1-u,offset))
                yield (pins[::-1],end,lead) if reverse else (pins,lead,end)


def _pin(line,path,bend):
    pins,first,last = bend
    start = line.project(s.Point(first))
    finish = line.project(s.Point(last))
    distances = [line.project(s.Point(p)) for p in path]
    left = [p for p,d in zip(path,distances) if d<start-.2]
    right = [p for p,d in zip(path,distances) if d>finish+.2]
    if left and right:
        return [*left,*pins,*right]
    return None


def around(plan,graph,gates,tree,district,cache,decks,lanes,options):
    """Preserve the marked crossing and both original entrance paths."""
    for _,_,start,end,road in options:
        bends = list(_folds(plan,road))
        if not bends:
            continue
        centre, = graph.zebra.intersection(road)
        route = c._Route(start,end,road,gates,tree,district,cache,decks)
        natural = lanes[0.].available(route.near,s.Polygon()).buffer(.0004)
        guide = s.LineString(road)
        choices = sorted(route.alternatives(lanes,centre),key=lambda p:p[0])
        for _,path,_,_ in choices:
            for bend in bends:
                trial = _pin(guide,path,bend)
                if not trial:
                    continue
                line = s.LineString(np.vstack((route.a[0],trial,route.b[0]))[:,:2])
                if line.intersects(route.hard) or line.distance(s.Point(centre))>c.CENTRE_TOLERANCE:
                    continue
                result,why = c._validate(district,route.a,route.b,trial)
                if why:
                    continue
                outside = line.difference(natural)
                depth = 0. if outside.is_empty else float(np.max(s.distance(natural,s.points(
                    s.get_coordinates(outside.segmentize(.2))))))
                return c._record(start,end,centre,result,outside.length,depth)
    return None
