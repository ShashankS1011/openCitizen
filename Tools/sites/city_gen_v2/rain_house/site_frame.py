"""Validated sparse cuts in the existing Medina overlay.

Both houses are retained at their existing shell IDs and both external
doors stay on their original hinges. Static furniture and moving work
parts share the same handed coordinate frame for the reach audit.
"""
from __future__ import annotations

import json
import math

from ..wall_walk import sites
from ..wall_walk.survey import source,scene,add
from . import plan as a,kit


def attachments():
    taken={pid for _,pid in a.REPLACE.values()}
    for name in kit.STATIC:
        if name not in taken:
            pose=a.SHERBET if name=="rh01_sherbet" else (.0,.0,.0,.0)
            yield name,pose


def seating():
    yield "arch_checkout_pos_counter",a.TILL
    yield "arch_kharis_low_table_cushions",a.SETTEE
    yield "arch_kharis_low_table_cushions",a.PARLOUR


def neighbours(city):
    for i,r in enumerate(city["instances"]):
        # Actual source triangles of the alley, original door slabs,
        # adjoining domes, roof clutter, railings and walls.
        if math.dist(a.ORIGIN[:2],r[2:4])>53.:
            continue
        x,y,z=a.local(r[2:5])
        if -24.<x<32. and -22.<y<43.:
            yield i,(x,y,z,r[5]-a.BEARING)


def base():
    city,_=sites.merged()
    units={b["unit_id"]:b for b in json.loads((sites.SIDECARS/sites.MANIFEST).read_text())["full_shells"]}
    if math.dist(units[a.MARKET]["origin"],a.ORIGIN)>.002 or units[a.MARKET]["yaw_deg"]!=a.BEARING:
        raise ValueError("Water office has moved")
    if units[a.HOUSE]["origin"]!=[55.537,223.995,14.19] or units[a.HOUSE]["yaw_deg"]!=194.:
        raise ValueError("Wash house has moved")
    if any(units[u]["archetype"]!="kharis_water_trade" for u in (a.HOUSE,a.MARKET)):
        raise ValueError("Occupation changed")
    for i,(expected,*_) in (a.REPLACE|a.RESEAT).items():
        if city["block_part_ids"][city["instances"][i][0]]!=expected:
            raise ValueError(f"Surveyed panel {i} has moved")
    return city,units


def scene_for(directory=a.KIT,host=None):
    city,_=host or base()
    s=scene()
    depot=source(directory)
    for i,pt in neighbours(city):
        if i in a.REPLACE:
            _,name=a.REPLACE[i]
            add(s,name,.0,.0,.0)
            if name+"_glass" in depot.sources:
                add(s,name+"_glass",.0,.0,.0)
        elif i in a.RESEAT:
            name,q,t,scale=a.RESEAT[i]
            add(s,name,*q,t,scale)
        else:
            r=city["instances"][i]
            add(s,city["block_part_ids"][r[0]],*pt,
                r[8] if len(r)>8 else 1.,r[6] if len(r)>6 else .0,r[7] if len(r)>7 else .0)
    for name,pt in [*attachments(),*seating()]:
        add(s,name,*pt)
        if name+"_glass" in depot.sources:
            add(s,name+"_glass",*pt)
        if name=="arch_checkout_pos_counter":
            add(s,"pp01_till",*pt)
    for name,xyz,angle,height in a.motion():
        if name in depot.sources:
            add(s,name,*xyz,angle)
    return depot,s

