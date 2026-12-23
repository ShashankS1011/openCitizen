"""Reserve the view over a tower's street, with measured seats off the through routes.

Drawn after the public lobby routes. Nothing in this pass is allowed to replace
a door, portal, or stop assigned by a previous pass.
"""
from __future__ import annotations

from collections import Counter, defaultdict

import numpy as np

from ...quarters.publish import packed
from .. import aisle_clearance as ac
from ..legacy_links import geometry, live, verify
from ..podia import joint
from ..roadside import fittings
from . import choose, seats, shade, tables


def _matches(data,first,parts):
    keys = data["block_part_ids"]
    for n,(key,pose) in enumerate(parts):
        row = data["instances"][first+n]
        if row[1] or keys[row[0]]!=key or pose!=row[2:]:
            raise ValueError(("Changed terrace fitting",first+n,key))


def compose(rows):
    parts,poses,settings = {},[],[]
    for i,item in enumerate(rows):
        q = item.bay
        name = shade.part(q)
        kind = shade.style(q)
        parts[name] = (q.role,kind)
        poses.append([name,item.pose])
        settings.append(dict(bid=q.bid,zone=q.zone,role=q.role,finish=kind,first=i,
                             pose=item.pose,terrace=[q.edge,q.position]))
    return parts,poses,settings


def stage(data, rows):
    walks, places = [],[]
    labels = defaultdict(list)
    first = len(data["walks"])
    for item in rows:
        q = item.bay
        p = seats.venue(q,first+len(walks))
        if p["slots"]:
            places.append(p)
        for i,(slot,path) in enumerate(zip(p["slots"],item.walks,strict=True)):
            if list(path[0])!=slot["approach"]:
                raise ValueError(("Wrong side of a seat",p["id"],i))
            walks.append([q.bid,15,*path.ravel().tolist()])
            labels[q.bid].append((p,i,path))
    return walks,places,labels


def prove(data, poses, places, labels, folders):
    """Cast the final routes around the new fixtures with all chairs occupied."""
    if not places:
        return 0
    jobs = [dict(placements=poses,activity=places)]
    world = geometry.Geometry(data,folders)
    physical = ac.Furnishings(world.district,jobs)
    busy = ac.Occupants(jobs)
    legs = 0
    for lot in labels.values():
        scene = world.scene([path for _,_,path in lot])
        for place,i,path in lot:
            ident = place["id"],i
            point = place["slots"][i]["point"]
            sit = np.array([path[0],point])
            for line in (path,sit):
                if (world.occupants.intersects(line) or
                        next(busy.others(ident,line),None) is not None):
                    raise ValueError(("Occupied terrace",ident))
            if not joint._both(scene,path):
                raise ValueError(("Obstructed terrace",ident))
            if fixture:=physical.obstruction(path):
                raise ValueError(("Visible shape across terrace path",ident,fixture))
            legs += len(path)-1
    world.check()
    return legs


def commit(data,traffic,walks,places):
    if not walks:
        if places:
            raise ValueError("Terrace seating without walks")
        return
    start = len(data["walks"])
    numbers = list(range(start,start+len(walks)))
    anchors = live.quarter_nodes(data)
    if any(tuple(r[-3:]) not in anchors for r in walks):
        raise ValueError("Unconfirmed terrace address")
    routes = dict(traffic,paths=traffic["paths"]+numbers,stops=traffic["stops"]+numbers)
    all_places = [*data["activity"]["places"],*places]
    if len({r["id"] for r in all_places})!=len(all_places):
        raise ValueError("Repeated terrace address")
    result = dict(data,walks=data["walks"]+walks,activity=dict(data["activity"],places=all_places))
    graph = verify.graph(result,routes)
    previous = data["walkways"]
    if (graph["points"][:len(previous["points"])]!=previous["points"] or
            any(graph[k]!=previous[k] for k in ("portals","doors","upper"))):
        raise ValueError("A public entrance moved after furnishing")
    graph["approaches"] = previous["approaches"]
    result["walkways"] = graph
    nodes = live.quarter_nodes(result)
    if any(tuple(u["approach"]) not in nodes for p in places for u in p["slots"]):
        raise ValueError("Unnumbered terrace approach")
    data.update(result)
    traffic.update(routes)


def attach(district,data,traffic,rows):
    if not rows:
        return dict(summary=dict(settings=0),sites=[])
    parts,poses,settings = compose(rows)
    first = fittings.extend(district,data,parts,poses,settings,shade.export)
    _matches(data,first,poses)
    walks,places,labels = stage(data,rows)
    legs = prove(data,poses,places,labels,district.folders)
    commit(data,traffic,walks,places)
    summary = dict(settings=len(rows),sites=len({q.bay.bid for q in rows}),styles=len(parts),
                   groups=len(places),seats=len(walks),tested_legs=2*legs,
                   uses=dict(Counter(q.bay.role for q in rows)))
    return dict(summary=summary,first=first,sites=settings)


def install(district,data,traffic,hosts,points):
    bays,survey = tables.candidates(data,hosts,folders=district.folders)
    rows,fit = choose.plan(data,bays,points,district.folders)
    report = attach(district,data,traffic,rows)
    report.update(survey=survey,layout=fit)
    (district.work/"tower_terraces.json").write_bytes(packed(report))
    print("Tower terraces",report["summary"],flush=True)
    return report
