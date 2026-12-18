"""Only four indexed replacements. All other host rows stay in place.

The two gallery cassettes are the opening into the greenhouse and the
centre of the middle landing. The existing moving car receives one extra
in-cabin button cluster. A failed survey rejects the placement layer.
"""
from __future__ import annotations

import hashlib
import json
import math
from . import plan as a
from ...sites.city_gen_v2.guesthouse.layout import spot,heading

CHAIR="mkhs_designer_accent_armchair_1m"
SOFA="mkhs_curved_velvet_lounge_sofa_4m"
FRAME=(a.X,a.Y,a.Z,.0)


def replacements():
    yield "od01_window","hg01_vestibule",.0
    yield "od01_window_glass","hg01_vestibule_glass",.0
    yield "od01_shutter","od01_stop",a.GATE
    yield "od01_shutter_glass","hg01_platform",a.GATE


def placements():
    for pid in ("drum","shell","root","tree"):
        yield "hg01_"+pid,*a.SPINE,.0
    for name in ("stair","balcony"):
        for x in (-a.STAIR,a.STAIR) if name=="stair" else (0.,):
            yield "hg01_"+name,x,.0,.0,.0
    for x in a.ENDPOINTS:
        yield "hg01_platform",x-a.X,a.GATE,.0,.0
    yield "hg01_baffle",.0,.0,.0,.0
    yield "hg01_lamps",.0,.0,.0,.0
    yield "hg01_dial",.0,-34.723,a.LAND,180.
    yield "hg01_counter",.0,a.COUNTER,a.LAND,180.
    yield "hg01_daylight",.0,-34.412,a.LAND,180.
    yield "hg01_night",4.827,-29.796,a.LAND,-90.
    yield "hg01_dawn",-4.827,-29.796,a.LAND,90.
    yield "hg01_herbs",.0,-28.926,.0,180.
    yield "hg01_herbs",.0,-31.943,.0,.0
    # Alternating fruit, ferns, and window seats around the pressure ring.
    for i,kind in enumerate(("","fern","orchid","", "orchid","fern","", "orchid",
                             "fern","","fern","orchid","","fern","orchid","")):
        t=i*math.tau/a.N
        r=13.997
        x,y=-r*math.sin(t),a.AXIS+r*math.cos(t)
        yaw=360.*i/a.N
        if kind:
            yield "hg01_"+kind,x,y,.0,yaw
        elif i:
            yield SOFA,x,y,.0,yaw
        if i and i%3!=1:
            yield "hg01_vine",x*.983,a.AXIS+(y-a.AXIS)*.983,4.326,yaw
    yield "hg01_palm",-11.696,-21.137,.0,39.
    yield "hg01_palm",10.486,-17.298,.0,-43.
    # Fixed soil planters for the two full-height palms.
    yield "hg01_fern",-11.658,-21.122,.0,90.
    yield "hg01_fern",10.48,-17.296,.0,-103.
    for x,y,yaw in [
        (2.78,-33.802,171.),(4.562,-33.673,193.),(-4.58,-33.72,-186.),(-2.777,-33.629,-169.)
    ]:
        yield CHAIR,x,y,a.LAND,yaw
    for x,y,yaw in [
        (-9.736,-25.749,36.),(-9.941,-27.292,50.),
        (-5.092,-33.743,115.)
    ]:
        yield CHAIR,x,y,.0,yaw


def movable(car=True,angle=.0,bloom=False):
    yield "hg01_carousel",*a.SPINE,angle
    yield "hg01_sun",*a.SHADE,angle
    yield "hg01_postmark",*a.POSTMARK,.0
    yield "hg01_needle",.0,-34.577,a.LAND+1.818,180.
    if bloom:
        yield "hg01_note",.667,a.COUNTER+.193,a.LAND+1.131,2.
        for i in range(3):
            t=math.radians(angle+i*120.)
            yield "hg01_bud",-2.331*math.sin(t),a.AXIS+2.331*math.cos(t),1.024,angle+i*120.
    if car:
        yield "od01_car",.0,a.CAB,.0,.0
        yield "hg01_selector",.0,a.CAB,.0,.0
        for side in (-1.,1.):
            for y in (a.GATE,a.CAB-2.163):
                yield "od01_leaf",side*1.997,y,.0,180. if side>0 else .0


def placements_in_report(directory,base=None):
    src=a.source() if base is None else base
    data=json.loads((directory/a.MANIFEST).read_text())
    assets={part["id"] for part in data["parts"]}
    paths=[]
    for part in data["parts"]:
        paths.append(a.package(part["id"]).split(".")[0])
        if "collision_triangles" in part:
            paths.append(a.package(part["id"]+"_c").split(".")[0])
    doc=dict(schema=a.SCHEMA,host="orbit_highport",sha1=hashlib.sha1(a.HOST.read_bytes()).hexdigest(),
             required=paths,stop=a.X,blocks=[],block_part_ids=[],instances=[],bays=[])
    def put(pid,x,y,z,yaw):
        if pid not in doc["block_part_ids"]:
            path=a.package(pid) if pid in assets else src["blocks"][src["block_part_ids"].index(pid)]
            doc["blocks"].append(path)
            doc["block_part_ids"].append(pid)
        doc["instances"].append([doc["block_part_ids"].index(pid),1,*a.add((x,y,z)),round(yaw,6)])
    for old,new,y in replacements():
        kind=src["block_part_ids"].index(old)
        at=a.add((.0,y,.0))
        target=[i for i,row in enumerate(src["instances"]) if row==[kind,1,*at,.0,.0,.0,1.]]
        if len(target)!=1:
            raise ValueError("Pressure cassette on another frame: "+old)
        put(new,.0,y,.0,.0)
        doc["bays"].append(dict(host=target[0],part=old,asset=new))
    for pid,*site in placements():
        put(pid,*site)
        if pid+"_glass" in assets:
            put(pid+"_glass",*site)
    return doc


def scene(directory,car=True,bloom=False,angle=.0,near=True):
    src=a.source()
    plan=placements_in_report(directory,src)
    ids=src["block_part_ids"]
    rows=src["instances"]
    def row(pid,x,y,z,yaw):
        if pid not in ids:
            ids.append(pid)
        return [ids.index(pid),1,x,y,z,yaw,.0,.0,1.]
    for i,placed in enumerate(plan["instances"]):
        rec=row(plan["block_part_ids"][placed[0]],*placed[2:])
        if i<len(plan["bays"]):
            rows[plan["bays"][i]["host"]]=rec
        else:
            rows.append(rec)
    rows.extend(row(pid,*a.add((x,y,z)),yaw) for pid,x,y,z,yaw in movable(car,angle,bloom))
    for rec in rows:
        rec[2:5]=[round(c-d,6) for c,d in zip(rec[2:5],FRAME)]
    if near:
        rows=[rec for rec in rows if math.hypot(*rec[2:4])<87. or ids[rec[0]].startswith("orb6_")]
    return dict(block_part_ids=ids,instances=rows)

