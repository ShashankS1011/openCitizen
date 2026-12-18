"""Conversation positions surveyed on both sides of the public footways.

The capsule pair shares a narrow opening towards the street. Keep the
traversal centreline, thresholds, player starts and landing areas clear.
Use the *end* of each authored roster for newly arrived neighbours. This
keeps every regular, walker and Concord extension on its original save ID.
"""
from __future__ import annotations

import math

# Pairs are in published site space, in metres. The sign opens the gap
# between their shoulders towards one side of the line joining them.
QUAY = (
    ("Pastry arcade", "meridian_citizen_a", "worker", -1,
     (158.787,236.431,6.44), (160.407,236.605,6.44)),
    ("Salt overlook", "traveller", "pilot", -1,
     (96.731,196.058,6.44), (98.411,196.24,6.44)),
    ("East fish market", "worker", "meridian_citizen_a", 1,
     (286.678,244.792,6.44), (288.279,244.964,6.44)),
    ("Crown pier", "pilot", "traveller", -1,
     (213.992,153.194,1.706), (215.702,153.378,1.706)),
)
SOUK = (
    ("Teahouse lamps", "traveller", "colonist", -1,
     (-228.617,10.774,8.33), (-226.983,10.426,8.33)),
    ("Booksellers", "trader", "worker", -1,
     (-173.417,2.574,8.38), (-171.783,2.226,8.38)),
    ("Oasis cistern", "colonist", "worker", -1,
     (-192.639,88.103,11.06), (-190.961,87.897,11.06)),
    ("Salvage row", "scrapper", "colonist", -1,
     (-333.259,84.464,9.46), (-331.541,84.736,9.46)),
    ("Sensor shop", "worker", "traveller", -1,
     (99.782,-3.45,9.64), (101.418,-2.95,9.64)),
)


def face(a,b,side):
    for actor,partner,turn in ((a,b,side),(b,a,-side)):
        x,y,_=actor["point"]
        u,v,_=partner["point"]
        yaw=math.atan2(v-y,u-x)+turn*math.radians(18.)
        actor.update(facing=[round(math.cos(yaw),5),round(math.sin(yaw),5),.0],social=True)


def append(site,count,posts):
    spots=site["npc_spots"]
    if len(spots)!=count:
        raise ValueError("Recheck social positions and save IDs against the new roster")
    site["seeded_staff_count"]=count
    for label,role_a,role_b,side,start,end in posts:
        a=dict(point=list(start),note=label,role=role_a,pose="stand")
        b=dict(point=list(end),note=label,role=role_b,pose="stand")
        face(a,b,side)
        spots.extend((a,b))


def quay(site):
    # These addresses apply to the published arrangement of the harbour.
    if site["seed"]!=202612:
        return
    spots=site["npc_spots"]
    if any(q["note"]!="Capitol walk" for q in spots[99:101]):
        raise ValueError("Capitol walk residents have changed")
    face(spots[99],spots[100],-1)
    append(site,141,QUAY)


def souk(site):
    append(site,120,SOUK)

