"""Resolve named furniture entries against each assembled deck.

A chair, console or counter registers in the smart-object system by part
identifier. The registry provides entry and seating offsets in the asset
frame. Test each real instance against its room's wall, other props, void,
stairs and service aisle before registering that slot.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import json
import math

from scipy import ndimage

from ...sites.city_gen_v2.walkin_survey import INTERACTIONS
from .deck_survey import FLOOR, Section, runtime_row
from .parts import BAR


def local(row,p):
    t = math.radians(row[5])
    s,c = math.sin(t),math.cos(t)
    x,y,z = (u*v for u,v in zip(scales(row),p))
    return (round(row[2]+c*x-s*y,4),round(row[3]+s*x+c*y,4),round(row[4]+z,4))


def scales(row):
    return row[8] if isinstance(row[8],tuple) else (row[8],)*3


def bands(station,z,x,y):
    if z>FLOOR+3.:
        if x>90.:
            return "drydock",((113.,38.,134.,70.),FLOOR+4.26,22)
        if x>40.:
            return "loft",((59.,28.,86.,70.),FLOOR+4.71,20)
        return "sky_club",((-216.,-12.,-168.,12.),FLOOR+5.07,20)
    if x<-165.:
        return "west",((-280.,-24.,-164.,24.),FLOOR,21)
    if -89.<x<-53. and y>67.:
        return "platform",((-91.,63.,-43.,76.),FLOOR,21)
    if x<-70.:
        return "services",((-165.,-30.,-69.,49.),FLOOR,16)
    if x<-36.:
        return "sun",((-65.,46.,-39.,72.),FLOOR,22)
    if 50.<x<133.:
        return "mid",((45.,26.,138.,78.),FLOOR,17)
    if x>station.end_x-29.:
        return "east",((station.end_x-32.,55.,station.end_x+29.,110.),FLOOR,21)
    return "passage",((-34.,66.,station.end_x,76.),FLOOR,20)


def stand_point(row,prop,slot):
    # Match FSpaceSmartObjectRegistry::RegisterSlotsForPropDef's horizontal
    # standoff for downsized props, including the calibrated loose kit.
    point = list(slot["entry_stand_local_m"])
    scale = scales(row)
    if min(scale[:2])<.995:
        b = prop["mesh_bounds_local_m"]
        edge = [min(b["max"][i],max(b["min"][i],point[i])) for i in (0,1)]
        delta = [point[i]-edge[i] for i in (0,1)]
        distance = math.hypot(*delta)
        if distance>.05:
            stand = distance if slot.get("seat_hip_local_m") else max(.56,distance)
            for i in (0,1):
                point[i]=edge[i]+delta[i]*stand/(scale[i]*distance)
    return local(row,point)


def placements(site):
    props = {q["part_id"]:q for q in json.loads(INTERACTIONS.read_text())["props"]}
    for i,row in enumerate(site["instances"]):
        pid = site["block_part_ids"][row[0]]
        row = runtime_row(pid,row)
        for slot in props.get(pid,{}).get("slots",()):
            p = stand_point(row,props[pid],slot)
            yield i,pid,slot,p


def entries(station):
    # Public entrances or stair landings. The two Sky Club decks are
    # separate balconies, each reached by its own flight.
    return {
        "west":[(-213.,1.)],
        "sky_club":[(-197.72,9.974),(-186.05,-9.974)],
        "services":[(-148.,0.)],
        "platform":[(-84.,71.25)],
        "sun":[(-48.,64.)],
        "passage":[(1.,71.)],
        "mid":[(120.,71.)],
        "loft":[(65.756,34.6)],
        "drydock":[(117.13,41.99)],
        "east":[(station.end_x,71.25)],
    }


def survey(src,station,verbose=False):
    site = station.site
    by_floor = defaultdict(list)
    sections = {}
    counts = Counter()
    rows = list(placements(site))
    for i,pid,slot,p in rows:
        key,section = bands(station,p[2],p[0],p[1])
        sections[key] = section
        by_floor[key].append((i,pid,slot,p))
    disabled = defaultdict(list)
    for key,items in by_floor.items():
        plan = src.project(site,Section(*sections[key]))
        regions,_=ndimage.label(plan.clear>=.368)
        public = {regions[plan.grid(*xy)] for xy in entries(station)[key]}
        if 0 in public:
            raise ValueError(f"Unreachable deck entrance {key}")
        for i,pid,slot,p in items:
            desc = plan.describe(site,p)
            allowed = False
            if isinstance(desc,tuple):
                _,clear,floor,wall = desc
                allowed = clear>=.36 and floor!="-" and regions[plan.grid(*p[:2])] in public
                # Whoever takes the bar's own place stands still behind the counter.
                if slot["slot_name"]=="bartender_station":
                    allowed = clear>=.25 and floor!="-"
            if verbose and (not allowed or pid==BAR):
                print("+" if allowed else "x",key,i,pid,slot["slot_name"],p,desc)
            if not allowed:
                disabled[i].append(slot["slot_name"])
                continue
            counts["active"]+=1
            counts["seats"]+=int(bool(slot.get("seat_hip_local_m")))
            counts["player"]+=int(bool(slot.get("allow_player")))
            counts["npc"]+=int(bool(slot.get("allow_npc")))
    counts["authored"]=len(rows)
    counts["disabled"]=counts["authored"]-counts["active"]
    if disabled:
        raise ValueError(f"Blocked furniture entries {dict(disabled)}")
    return dict(counts)

