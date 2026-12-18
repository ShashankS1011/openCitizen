"""Match trade, budget and district to surveyed arch and eave surfaces."""
from __future__ import annotations

from functools import lru_cache
import math

from . import homes,objects,platework
from .survey import survey

FURNISHINGS={
    "clinic": ("cistern","hearth"),
    "home": ("hearth","spice"),
    "book_shop":("saffron","claret"),
    "diner":("spice","hearth"),
    "noodle_bar":("saffron","claret"),
    "domed_tea_house":("claret","cistern"),
    "tea_room":("claret","cistern"),
    "spice_shop":("saffron","claret"),
    "repair_workshop":("foundry","saffron"),
    "courier_office":("saffron","hearth"),
    "water_trade":("cistern","spice"),
    "salvage_shop":("foundry","spice"),
    "dry_goods_market":("spice","saffron"),
    "dispatch":("spice","saffron"),
    "hostel_lobby":("hearth","spice"),
    "signal_shop":("foundry","hearth"),
}

# Recurring materials differ by physical neighbourhood, independently of
# the tenant's professional sign. Emphasise pragmatic shade in the market,
# timber and woven reeds in the old town, metal in the yards.
DISTRICTS={
    "d1":("claret","saffron","cloth","reeds",.72),
    "d2":("saffron","foundry","alloy","sail",.47),
    "d3":("hearth","spice","reeds","cloth",.31),
    "d4":("spice","hearth","sail","reeds",.45),
    "d5":("foundry","spice","alloy","sail",.39),
    "d6":("cistern","hearth","reeds","cloth",.53),
    "d7":("spice","foundry","sail","alloy",.27),
}

# Surveyed extents, with a seat for the arch liner in the plaster and
# an additional 12–25 mm reveal around the plaque. Low paving and the
# original upper floor can meet the door frame below or above its trim.
CHECKS={
    "portal":[
        ((-1.344,-.451,.451),(-1.012,.353,2.219)),
        ((1.012,-.451,.451),(1.344,.353,2.219)),
        ((-1.537,-.358,2.091),(1.537,.339,3.03)),
    ],
    "shield":[((1.346,-.463,1.183),(1.896,-.156,2.113))],
    "shade":[((-1.82,-1.925,2.396),(1.82,-.1,3.535))],
}


def design(h,landmarks):
    r=objects.rng(h.name,"portal")
    role=h.trade
    near=min(math.dist(h.entry[:3],p) for p in landmarks)
    priority=near<2.43
    dealer=role not in ("home","signal_shop","courier_office")
    rate=max(.15,min(.69,(.28 if dealer else .129)+.41*h.data["wealth"]-.09*h.data["seediness"]))
    if r.random()>=rate and not priority:
        return
    first,second,a,b,proportion=DISTRICTS[h.district.split("_")[1]]
    style=FURNISHINGS[role][0 if priority or r.random()>.33 else 1]
    sign=platework.TRADES.get(role)
    if priority and role=="tea_room" and h.name.startswith("medina_gallery"):
        style="cistern"
    elif not priority and r.random()<.34:
        style=first if r.random()<.67 else second
    if not priority and r.random()<.26:
        sign=None
    eave=None
    if r.random()<proportion*(.54 if role=="home" else 1.):
        eave=a if r.random()<.67 else b
    if priority:
        eave={"hostel_lobby":"reeds","spice_shop":"sail","tea_room":"cloth",
              "repair_workshop":"alloy","book_shop":"reeds","clinic":"reeds"}.get(role)
    if style=="foundry" and eave=="cloth":
        eave="alloy"
    return style,sign,eave,priority


def preferences():
    scene,_,houses=homes.catalog()
    landmarks=[p["point"] for name,p in scene["player_spots"].items()if name.endswith("_entry") or name=="medina_high_shop"]
    for h in houses:
        plan=design(h,landmarks)
        if plan:
            yield h,plan


@lru_cache(None)
def selection():
    measured=survey()
    rows=[]
    taken=[]
    # Take the prominent corners first. Prevent repeating a cluster of
    # banners or adjacent identical painted arch mouldings.
    for h,(style,tag,eave,priority) in sorted(preferences(),key=lambda p:not p[1][-1]):
        q=measured.obstructions(h.entry,{h.key},CHECKS)
        near=[item for item in taken if math.dist(item[0],h.entry[:3])<13.]
        if "shade" in q or any(k and math.dist(s,h.entry[:3])<6.3 for s,j,k in near):
            eave=None
        if "shield" in q:
            tag=None
        for alt in FURNISHINGS[h.trade]+DISTRICTS[h.district.split("_")[1]][:2]:
            if not any(t==style for _,t,k in near):
                break
            if not any(t==alt for _,t,k in near):
                style=alt
        if "portal" in q:
            style=None
        names=tuple(v for v in (style,"plate_"+tag if tag else None,eave) if v)
        if names:
            rows.append((h,names,q,priority))
            taken.append((h.entry[:3],style,eave))
    return rows
