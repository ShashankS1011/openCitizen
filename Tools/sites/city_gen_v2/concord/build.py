"""Generate a small append-only layer over a measured meridian_next_v2 site."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from ....world.orbital_decks.parts import package as orbital_package
from ..walkin_survey import ROOT
from . import kit, promenade
from .datum import CAPITOL, LOBBY, MURAL, STAIR, STATION, STREET_FRAME


SITE=ROOT/"Content/Places/meridian_next_v2.json"
OUTPUT=SITE.with_name("meridian_next_concord_v1.json")
HOSTS={
    33: ("mer_concord_capitol_140m", CAPITOL),
    12209: ("cdi2_interior_underground_tram_station_24m", STATION),
    50685: ("cdi3_interior_walkin_apartment_block_18m", LOBBY),
}


class Promenade:
    def __init__(self,base,modules):
        self.base=base
        anchors=[]
        for i,(pid,frame) in HOSTS.items():
            r=base["instances"][i]
            if (base["block_part_ids"][r[0]]!=pid or math.dist(frame[:3],r[2:5])>.001
                    or abs(math.remainder(r[5]-frame[3],360.))>.001):
                raise ValueError(f"Survey failed for {pid} at {i}")
            anchors.append(dict(index=i,part=pid,row=r))
        source=dict(version=base["version"],seed=base["seed"],anchors=anchors,
                    **{key:len(base[key]) for key in ("blocks","instances","npc_spots","walk_paths","lights")})
        self.delta=dict(schema="concord_v1",source=source,blocks=[],block_part_ids=[],instances=[],
                        collision_packages=[],npc_spots=[],walk_paths=[],lights=[],player_spots={})
        for m in modules:
            self.register(m["id"],kit.package(m["id"]),"collision_triangles" in m)
        self.register(promenade.ORBITAL_BAR,orbital_package(promenade.ORBITAL_BAR),True)

    def register(self,pid,package,paired):
        self.delta["blocks"].append(package)
        self.delta["block_part_ids"].append(pid)
        if paired:
            self.delta["collision_packages"].append(package.split(".")[0]+"_c")

    def instance(self,pid,frame):
        if pid in self.delta["block_part_ids"]:
            idx=len(self.base["blocks"])+self.delta["block_part_ids"].index(pid)
        else:
            idx=self.base["block_part_ids"].index(pid)
        self.delta["instances"].append([idx, 0, *frame[:3], round(frame[3],4)])

    def layout(self):
        self.instance("cc01_forum",STREET_FRAME)
        self.instance("cc01_span",STAIR)
        self.instance("cc01_span_glass",STAIR)
        self.instance("cc01_atlas",MURAL)
        self.instance("cc01_suites",LOBBY)
        promenade.furnish(self)
        promenade.people(self)
        promenade.walking(self)
        promenade.lights(self)
        return self.delta


def generate(base,directory):
    modules=json.loads((directory/kit.MANIFEST).read_text())["parts"]
    return Promenade(base,modules).layout()


def build(output=OUTPUT,directory=kit.KIT,site=SITE):
    base=json.loads(site.read_text())
    delta=generate(base,directory)
    from . import survey
    audit=survey.verify(base,delta,directory)
    output.parent.mkdir(exist_ok=True,parents=True)
    output.write_text(json.dumps(delta,indent=2,allow_nan=False)+"\n")
    for k in ("instances","npc_spots","walk_paths","lights"):
        print(k,len(delta[k]))
    print(audit)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=OUTPUT)
    parser.add_argument("--kit",type=Path,default=kit.KIT)
    parser.add_argument("--site",type=Path,default=SITE)
    args=parser.parse_args()
    build(args.output,args.kit,args.site)

