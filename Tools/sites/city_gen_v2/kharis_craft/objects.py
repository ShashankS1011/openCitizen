"""Which pieces fit at the measured display cleats and side tables.

Do not move any furniture or change the original room transform. A mount
replacement must identify the original decorative mesh as well as its slot.
The seeded variation is per home, independent of report order.
"""
from __future__ import annotations

import math
from random import Random
from zlib import crc32

SCENES={
    "hostel_lobby": ("gorge","notes","night","loom"),
    "bedroom": ("night","loom","indigo","gorge"),
    "home": ("gorge","night","loom","indigo"),
    "repair_workshop": ("receiver","shifts","survey"),
    "store": ("shifts","notes","survey","indigo"),
    "bunk_room": ("loom","indigo","notes","night","gorge"),
    "clinic": ("night","gorge","shifts"),
    "study": ("notes","gorge","survey","night"),
    "signal_shop": ("receiver","survey","night"),
    "book_shop": ("night","notes","gorge"),
    "tea_room": ("loom","gorge","indigo","night"),
    "salvage_shop": ("shifts","survey","receiver"),
    "noodle_bar": ("pans","gorge","loom","notes"),
    "kitchen": ("pans","indigo","shifts"),
    "dispatch": ("shifts","survey","receiver","notes"),
    "diner": ("gorge","pans","night","notes"),
    "water_trade": ("survey","indigo","shifts"),
    "spice_shop": ("loom","notes","pans","indigo"),
    "dry_goods_market": ("notes","shifts","loom"),
    "courier_office": ("survey","notes","receiver"),
}
DISPLAY={
    "repair_workshop":("pp01_water","radio",1.),
    "salvage_shop":("pp01_water","radio",.83),
    "signal_shop":("pp01_atlas","radio",.77),
    "book_shop":("pp01_atlas","library",1.),
    "dispatch":("pp01_atlas","library",.39),
    "courier_office":("pp01_atlas","library",.34),
    "home":("pp01_tea","larder",.52),
    "kitchen":("pp01_spice","larder",.64),
    "diner":("pp01_tea","larder",.89),
    "noodle_bar":("pp01_spice","larder",.63),
    "dry_goods_market":("pp01_spice","larder",.34),
}
SURFACE={
    "bedroom":("linens","souvenirs"),
    "hostel_lobby":("souvenirs","carafe"),
    "home":("linens","carafe","fruit","souvenirs"),
    "kitchen":("fruit","carafe"),
    "tea_room":("carafe","fruit"),
}


def rng(group,suffix):
    return Random(crc32((group+"/"+suffix).encode()))


def panels(h):
    seen=set()
    roles={r["room_id"]:r["role"] for r in h["rooms"]}
    for i,item in enumerate(h["structural_details"]):
        if item["kind"]!="medina_mount":
            continue
        if item["size_m"]!=[1.9,.255,1.24]:
            raise ValueError("Missing cleat at "+h["unit_id"])
        room=item["room_id"]
        rnd=rng(room,"display")
        role=roles[room]
        prev=item["material"]
        if prev in ("pp01_indigo","pp01_ochre"):
            # Leave some of the original weavings in place. Storage rooms
            # have fewer pictures, special displays take precedence.
            keep=.31 if role in ("store","bunk_room") else .18 if role in ("home","bedroom") else .08
            if rnd.random()<keep and prev not in seen:
                seen.add(prev)
                continue
            options=[p for p in SCENES[role] if p not in seen]
            if not options:
                continue
            match=rnd.choice(options)
        elif role in DISPLAY:
            original,match,chance=DISPLAY[role]
            if original!=prev or match in seen or rnd.random()>=chance:
                continue
        else:
            continue
        seen.add(match)
        yield i,prev,match


def clear_area(h,p):
    a,b,z,c,d,top=p["local_aabb"]
    if abs(top-z-.82)>.004:
        return False
    m=min(c-a,d-b)
    # The cabinet crown reaches .033 m above the mesh. The highest leaf
    # rises by another .31. Allow the existing carpet lift under the feet.
    if m<.52 or max(c-a,d-b)<2.097:
        return False
    for item in h["props"]:
        if item is p:
            continue
        x,y,k,u,v,w=item["local_aabb"]
        if c>x and u>a and d>y and v>b and k<z+1.206 and w>z+.798:
            return False
    return True


def on_surface(h):
    seen=set()
    roles={r["room_id"]:r["role"] for r in h["rooms"]}
    for i,item in enumerate(h["props"]):
        if item["part_id"]!="arch_credenza_low" or item["scale"]!=1.:
            continue
        if not clear_area(h,item):
            continue
        rnd=rng(item["prop_id"],"table")
        role=roles[item["room_id"]]
        if rnd.random()<(.045 if role in ("hostel_lobby","tea_room") else .237):
            continue
        options=[p for p in SURFACE[role]if p not in seen]
        if not options:
            continue
        match=rnd.choice(options)
        seen.add(match)
        yield i,item["part_id"],match
