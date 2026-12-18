"""One horizontal plan, derived from the frame and the street address.

Every flat has an independent daylight corner. In the deeper podiums the
opposite row is community space. A crescent opens onto a roofed garden walk.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from itertools import product
from pathlib import Path
import random

from .carve import FRONTS, WINDOWS
from Tools.sites.city_gen_v2.walkin_survey import ROOT

KIT=ROOT/"SourceAssets/generated/meridian_homes"
PLACES=ROOT/"Content/Places/meridian_next_homes_v1.json"
SITE="meridian_next_v2"
BASE=PLACES.with_name(SITE+".json")
UNITS=PLACES.parent/"CityInteriors"/(SITE+"_interior_manifest_v2.json")
FOLDER="/Game/Art/Modular/MeridianHomes"
MANIFEST="meridian_homes_manifest.json"
SCHEMA="meridian_homes_v1"
SKIP={
    # Street slabs pass through the intended room up to 190 mm above grade.
    "mn_03094","mn_10531","mn_00128",
    # Concord's spire foundation crosses the proposed rooms.
    "mn_00032",
}
COUNT={"step":116,"block":72,"deco":296}
CHAIR="mkhs_designer_accent_armchair_1m"
FLOOR=.079
SOFFIT=3.284
BAY=7.6
DEPTH=6.4
ENTRY=1.60
HEIGHT=2.40
TYPES=("sail","loom","kestrel","rail")
CORNERS=("desk","table","seed","radio")
SALONS=("oven","observatory","press","arboretum","workshop")
TERRACES=("spill","reed","sun","post")


@dataclass(frozen=True)
class Plan:
    kind: int
    hand: int
    corner: int

    @property
    def name(self):
        return TYPES[self.kind]+("_r" if self.hand>0 else "_l")

    @property
    def side(self):
        return "east" if self.hand>0 else "west"

    @property
    def front(self):
        # The leaf travels towards the left, into the deep service wall.
        return (.39,.62,.09,.75)[self.kind]

    @property
    def wet(self):
        # Right edge and depth of the wet service compartment.
        return ((-1.075,2.85),(-.93,2.61),(-1.27,2.93),(-.72,2.485))[self.kind]

    @property
    def apron(self):
        return (1.746,2.566,1.229,2.183)[self.kind]

    @property
    def chair(self):
        # A real, independently streamed seat in front of the window.
        return ((2.26,4.275,-109.),(1.981,4.104,-126.),
                (2.427,4.002,-125.),(2.122,4.377,-98.))[self.corner]

    def mirror(self,x):
        return x*self.hand


@dataclass(frozen=True)
class Floor:
    style: str
    flats: tuple[Plan,...]
    public: tuple[str,...]

    @property
    def front(self):
        return FRONTS[self.style]

    @property
    def bays(self):
        return WINDOWS[1:3] if self.style=="deco" else WINDOWS

    @property
    def bay_y(self):
        return round(self.front.rear-.25-DEPTH,3)

    @property
    def common(self):
        if self.style=="deco":
            return (WINDOWS[0],WINDOWS[3])
        return tuple(x for x in WINDOWS if abs(x-self.front.gate)>3.)

    @property
    def common_y(self):
        if self.style=="deco":
            return self.bay_y
        return round(self.front.front+.29+DEPTH,3)

    @property
    def spine(self):
        if self.style=="deco":
            return 3.652
        return (self.common_y+self.bay_y)*.5


def addresses(units):
    """Reroll accidental repeats. A complete street plan is never stamped twice."""
    styles={f.pid:s for s,f in FRONTS.items()}
    used=set()
    counts={s:0 for s in FRONTS}
    for unit in sorted(units,key=lambda u:u["unit_id"]):
        key=unit["unit_id"]
        style=styles.get(unit["parent_part_id"])
        if not style or key in SKIP:
            continue
        count=2 if style=="deco" else 4
        rng=random.Random(int.from_bytes(sha256(("Arden/"+key).encode()).digest()[:8],"little"))
        for attempt in range(64):
            kinds=rng.sample(range(4),count)
            corners=rng.sample(range(4),count)
            flats=tuple(Plan(k,rng.choice((-1,1)),v) for k,v in zip(kinds,corners))
            options=tuple(rng.sample(TERRACES,2) if style=="deco" else rng.sample(SALONS,3))
            trial=Floor(style,flats,options)
            if trial not in used:
                break
        else:
            raise ValueError(f"Unable to assign distinct rooms at {key}")
        used.add(trial)
        counts[style]+=1
        yield unit,trial
    if counts!=COUNT:
        raise ValueError(f"Address inventory changed {counts}")


def core_types():
    return (Plan(k,h,0) for k,h in product(range(4),(-1,1)))


def components(floor):
    """Part, local position and local yaw. All kit models use host floor datum."""
    yield floor.style,0.,0.,0.
    yield floor.style+"_glass",0.,0.,0.
    for index,(x,plan) in enumerate(zip(floor.bays,floor.flats)):
        yield plan.name,x,floor.bay_y,0.
        yield CORNERS[plan.corner]+"_"+plan.side,x,floor.bay_y,0.
        yield f"number_{index+1}",x+plan.mirror(plan.front),floor.bay_y,0.
    for x,label in zip(floor.common,floor.public):
        yield label,x,floor.common_y,0. if floor.style=="deco" else 180.
