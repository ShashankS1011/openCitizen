"""Set the outer ferry piers of the finished city to the sea of the current planet size.

    python3 -B -m Tools.sites.city_gen_v2.retide OUTPUT_FOLDER

Reads the installed survey, changes heights only, and writes three files to a new
folder: meridian_next_geometry.json, meridian_next_v2.json and
meridian_next_capital_quay_v1.json. Everything on a pier rises with the step or
deck beneath it. A pier that would move less than SLACK stays as it is.
"""
from __future__ import annotations

import copy
import json
import math
from pathlib import Path
import sys

from . import coastal_service as sea
from .walkin_survey import ROOT

GEOMETRY = "Content/Data/World/meridian_next_geometry.json"
PLACE = "Content/Places/meridian_next_v2.json"
QUAY = "Content/Places/meridian_next_capital_quay_v1.json"


def berths(geometry):
    return sorted((d for c in geometry["chunks"] for d in c.get("berths",[])),key=lambda d:d["number"])


def local(dock,x,y):
    a = math.radians(dock["yaw_deg"])
    u,v = x-dock["centre"][0],y-dock["centre"][1]
    return u*math.cos(a)+v*math.sin(a),-u*math.sin(a)+v*math.cos(a)


class Lift:
    """How far a point on the piers moves up from the old survey to the new one."""

    def __init__(self,old,new):
        self.piers = []
        for a,b in zip(old,new):
            f,g = a["ferry"],b["ferry"]
            if any(f[k]!=g[k] for k in ("edge","stair_x","run","end","launch")):
                raise ValueError("A pier moved sideways")
            rise = f["drop"]-g["drop"]
            if rise:
                self.piers.append((a,rise,list(sea.stair_profile(f["drop"],g.get("plan_drop")))))
        self.moved = 0

    def at(self,p):
        for dock,rise,steps in self.piers:
            f = dock["ferry"]
            if math.dist(p[:2],dock["centre"][:2]) > f["launch"]+30.:
                continue
            u,v = local(dock,*p[:2])
            if not -f["launch"]-14. < v < -f["edge"]+.001 or abs(u) > f["stair_x"]+3.:
                continue
            # The quay itself stays: only what lies below its edge moves.
            down = dock["centre"][2]-p[2]
            y = -v-f["edge"]
            if y >= f["run"]-.003:
                return rise
            part = next((-z/f["drop"] for _,b,z in steps if y<b+.0005),1.)
            if down < -2.5:
                raise ValueError(f"Unexpected point above the stairs {p}")
            return rise*part
        return 0.

    def __call__(self,p,k=2):
        d = self.at(p[k-2:k+1])
        if d:
            p[k] = round(p[k]+d,3)
            self.moved += 1


def since_plan():
    """The survey keeps the piers as they were planned. This lifts a point to where they stand in today's sea."""
    planned = berths(json.loads((ROOT/GEOMETRY).read_bytes()))
    today = copy.deepcopy(planned)
    sea.plan_slips(today)
    return Lift(planned,today)


def place(site,lift,docks):
    for row in site["instances"]:
        lift(row,4)
    for key in ("lights","npc_spots"):
        for row in site[key]:
            lift(row["point"])
    for row in site["walk_paths"]:
        for p in row["points"]:
            lift(p)
    spots = site["player_spots"]
    for row in spots.values() if isinstance(spots,dict) else spots:
        lift(row["point"])
    line = site["high_line"]
    for row in line["ferry_transfers"]:
        lift(row["reader"])
        lift(row["arrival"])
    old = line["harbour_traffic"]
    new = sea.sailing_routes(docks[0])
    for a,b in zip(old,new,strict=True):
        if any(a[k]!=b[k] for k in a if k!="track") or any(p[:2]!=q[:2] for p,q in zip(a["track"],b["track"],strict=True)):
            raise ValueError("A boat route moved sideways")
    line["harbour_traffic"] = new


def quay(doc,lift):
    lift(doc["arrival"])
    lift(doc["detour"]["replacement"])
    for p in doc["detour"]["turn"]:
        lift(p)
    for row in doc["walk_paths"]:
        for p in row["points"]:
            lift(p)
    for row in doc["player_spots"].values():
        lift(row["point"])
    for row in doc["transfers"]:
        for key in ("reader","arrival"):
            if key in row:
                lift(row[key])


def build(root=ROOT):
    docs = {k: json.loads((root/k).read_bytes()) for k in (GEOMETRY,PLACE,QUAY)}
    docks = berths(docs[GEOMETRY])
    old = copy.deepcopy(docks)
    sea.plan_slips(docks)
    if docs[PLACE]["high_line"]["harbour_traffic"]==sea.sailing_routes(docks[0]):
        raise ValueError("The city already stands in the sea of this planet size")
    lift = Lift(old,docks)
    place(docs[PLACE],lift,docks)
    count = lift.moved
    quay(docs[QUAY],lift)
    return docs,docks,{"moved":count,"quay_moved":lift.moved-count,
                       "rise_m":{d["label"]:round(r,3) for d,r,_ in lift.piers}}


def style(path):
    """Keep the file's own spacing, so that only the changed heights differ."""
    text = path.read_text()
    for kw in (dict(separators=(",",":")),dict(),dict(indent=2),dict(indent=1)):
        for ascii_ in (True,False):
            for tail in ("","\n"):
                if json.dumps(json.loads(text),ensure_ascii=ascii_,**kw)+tail==text:
                    return lambda doc: json.dumps(doc,ensure_ascii=ascii_,**kw)+tail
    raise ValueError("Unknown spacing in "+path.name)


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True)
    docs,_,report = build()
    for key,doc in docs.items():
        (out/Path(key).name).write_text(style(ROOT/key)(doc))
    print(json.dumps(report))


if __name__ == "__main__":
    main()
