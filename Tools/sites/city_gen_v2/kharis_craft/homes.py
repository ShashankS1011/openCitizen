"""Static source measurements from the authored Kharis report and street edits."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math

from ..rain_house import site_frame,plan as rain
from ..arcades.layout import relative
from ..medina_routes import adobe_houses,ARCH
from . import joinery,ceilings

RETAIN=(rain.HOUSE,rain.MARKET)


@dataclass
class Home:
    data: dict
    key: int
    walls: list
    entry: tuple

    @property
    def name(self):return self.data["unit_id"]

    @property
    def trade(self):return self.data["archetype"].removeprefix("kharis_")

    @property
    def district(self):return self.data["district"]

    def fixed(self):
        if self.data["floor_count"]==1:
            ceiling=ceilings.ceiling(self.data)
            if not ceiling:
                raise ValueError("Unknown primary room in "+self.name)
            if ceilings.clear_above(self.data):
                kind,pose=ceiling
                yield kind,(*pose,1.)
            yield from joinery.wainscot(self.data,self.walls)
            yield from joinery.treads(self.data)


@lru_cache(None)
def catalog():
    scene,units=site_frame.base()
    anchors={h.index:h for h in adobe_houses(scene)}
    houses=[]
    for h in units.values():
        if h["parent_part_id"]!=ARCH or h["unit_id"]in RETAIN:
            continue
        index=int(h["unit_id"].split("_")[-1])
        survey=anchors[index]
        f=(*h["origin"],h["yaw_deg"])
        walls=[]
        doorway=h["flush_street_doorway"]
        key=None
        for j in survey.walls:
            r=scene["instances"][j]
            pid=scene["block_part_ids"][r[0]]
            x,y,z=relative(f,r[2:5])
            walls.append((x,y,pid))
            if pid==ARCH and math.dist(doorway["world_pos"][:2],r[2:4])<.009:
                if key is not None or abs(r[4]-f[2])>.002:
                    raise ValueError("Ambiguous street height for "+h["unit_id"])
                heading=round((180.+r[5])%360.,4)
                bearing=math.radians(heading)
                if math.dist((math.sin(bearing),-math.cos(bearing),.0),doorway["world_normal"])>.0001:
                    raise ValueError("Door faces the wrong way at "+h["unit_id"])
                key=j
                entry=(*r[2:5],heading)
        if key is None:
            raise ValueError("No street opening for "+h["unit_id"])
        houses.append(Home(h,key,walls,entry))
    return scene,units,houses
