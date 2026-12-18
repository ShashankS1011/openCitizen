"""Public entrances, service roles and foot traffic in the same metre frame as the kit."""
from __future__ import annotations

import math

import numpy as np

from .clearance import steps
from .deck_survey import FLOOR, Section
from .dispatch import layout
from .station import WALK_Y


def heading(x,y):
    scale = math.hypot(x,y)
    return [round(x/scale,6),round(y/scale,6),0.]


def anchors(m):
    s=m.site
    ex=m.end_x
    def entry(name,x,y,dx,dy,h=.0):
        s["player_spots"][name]={"point":[x,y,round(FLOOR+h,4)],"facing":heading(dx,dy)}
    entry("arrivals",-210.,4.2,1.,-.08)
    entry("capital_hangar",-267.337,.0,1.,.0)
    entry("galleria_concourse",-210.,4.2,1.,-.08)
    entry("galleria_drinks",-178.,6.55,.0,1.)
    entry("sky_club",-198.164,8.845,2.,-4.,5.07)
    entry("observation_lounge",-124.,15.,.0,1.)
    entry("tactical_ops",-132.,-14.7,.0,-1.)
    entry("medbay",-108.,-12.65,.0,-1.)
    entry("cantina",-100.,14.6,.0,1.)
    entry("crew_quarters",-79.,.0,1.,.0)
    entry("assay_lab" if m.industrial else "crew_mess",-79.,24.,1.,.0)
    entry("workshop" if m.industrial else "operations",-79.,40.,1.,.0)
    entry("skyway_west",-79.,71.,1.,.16)
    entry("west_platform",-72.,72.18,.0,1.)
    entry("sundial",-48.,63.,-.8,-1.)
    entry("panorama_drinks",-46.8,57.4,1.,.0)
    entry("boarding_lounge",72.,64.,-.1,-1.)
    entry("vip_gallery",65.62,43.3,-.28,1.,4.71)
    entry("drydock",120.,63.,.08,-1.,.16)
    entry("drydock_office",117.01,45.,.12,1.,4.26)
    entry("east_platform",m.end_stop,72.18,.0,1.)
    entry("transfer",ex+4.,WALK_Y,1.,.0)
    entry("outer_berth",ex+18.,WALK_Y,1.,.0)

    def stand(name,role,x,y,dx,dy,h=.0):
        s["npc_spots"].append({"id":name,"role":role,"pose":"stand",
            "point":[x,y,round(FLOOR+h,4)],"facing":heading(dx,dy)})
    # Keep the first seven residents in V6 order. The service job keys
    # are also used by the dialogue and persistence systems.
    stand("hangar_chief","dock_master",-217.56,-3.221,-.56,1.)
    stand("concierge","trader",-204.41,.05,-1.,.0)
    stand("customs_officer","guard",-159.25,-1.97,-1.,.74)
    stand("ops_commander","officer",-130.172,-16.632,.0,1.)
    stand("lounge_host","bartender",-133.19,19.38,1.,0.)
    stand("cantina_keeper","bartender",-99.72,20.86,.0,-1.)
    stand("station_medic","medbay_medic",-109.14,-15.78,.56,1.)
    stand("galleria_bartender","bartender",-178.,8.79,.0,-1.)
    stand("panorama_bartender","bartender",-44.56,57.4,-1.,.0)
    stand("ramen_cook","barkeep",-207.01,9.91,.0,-1.)
    stand("food_vendor","merchant",-202.57,9.695,.0,-1.)
    stand("eva_outfitter","mechanic",-205.28,-6.82,-.5,1.)
    stand("checkin_officer","guard",-172.63,-6.02,-.75,1.)
    stand("dock_dispatch","engineer",-217.58,3.291,-1.,-.4)
    stand("club_host","merchant",-203.422,8.994,.616,-.788,5.07)
    stand("club_patron","pilot",-184.976,-8.49,.28,1.,5.07)
    stand("travel_broker","trader",-128.51,24.951,1.,-.47)
    stand("cantina_guest","smuggler",-96.46,22.975,-1.,.1)
    stand("radio_crew","engineer",-78.287,3.13,.0,1.)
    stand("crew_steward","scientist" if m.industrial else "worker",-77.82,25.206,.37,-1.)
    stand("crew_radio","mechanic" if m.industrial else "officer",-76.652,39.31,-1.,.31)
    stand("platform_supervisor","officer",-75.66,73.31,.63,-1.)
    stand("sundial_customer","pilot",-56.266,61.016,-.46,-1.)
    stand("sundial_guest","merchant",-57.48,60.84,1.,-.12)
    stand("lounge_concierge","trader",71.25,55.168,.0,1.)
    stand("meeting_delegate","officer",64.61,44.032,.0,1.,4.71)
    stand("inspection_chief","mechanic",121.458,58.645,1.,-.518,.16)
    stand("bay_rigger","engineer",124.561,46.21,-1.,.0,.16)
    stand("customs_dispatch","dock_master",ex+9.493,79.104,.0,-1.)
    stand("cargo_clerk","trader",ex+6.113,66.73,.2,1.)
    stand("jetty_security","guard",ex+13.971,73.65,-1.,-.81)
    stand("deck_surveyor","engineer",ex+18.001,67.24,.5,1.)

    # A standing customer in front of a counter needs a different position
    # from both the worker's entry and a seated customer's interaction anchor.
    # Table order remains stable even if absent residents have died in a save.
    fronts = {
        "concierge":[(-208.074,1.217),(-208.143,-1.272)],
        "lounge_host":[(-128.02,20.579),(-127.864,18.592)],
        "cantina_keeper":[(-100.286,16.487),(-98.459,16.558)],
        "galleria_bartender":[(-178.943,5.182),(-177.067,5.122)],
        "panorama_bartender":[(-47.784,58.677),(-47.672,56.298)],
        "ramen_cook":[(-205.554,6.406),(-210.465,6.608)],
        "food_vendor":[(-199.934,6.561),(-204.574,6.437)],
        "club_host":[(-201.553,7.886),(-202.804,7.149)],
        "travel_broker":[(-125.574,22.607),(-127.851,22.795)],
        "lounge_concierge":[(70.216,59.072),(72.537,59.224)],
        "cargo_clerk":[(ex+6.492,68.742),(ex+8.4,68.388)],
    }
    s["seeded_staff_count"]=len(s["npc_spots"])
    for post in s["npc_spots"]:
        if post["id"] in ("sundial_customer","sundial_guest"):
            post["social"]=True
    layout.contacts(m,entry,stand,fronts)
    for i,q in enumerate(s["npc_spots"]):
        for side,(x,y) in enumerate(fronts.get(q["id"],())):
            entry(f"orbit_queue_{i:02}_{side}",x,y,q["point"][0]-x,q["point"][1]-y,q["point"][2]-FLOOR)


def walks(m):
    """Keep routes on the public side of the guideway and out of both pads."""
    def route(name,*points,loop=False,h=.0):
        paths=m.site["walk_paths"]
        pts=[[x,y,round(FLOOR+h,4)] for x,y in points]
        # ASpaceSite joins all end points back to the origin. Return down
        # the same aisle rather than shortcutting a corner through a wall.
        if not loop:
            pts+=pts[-2:0:-1]
        if len(pts)<3:
            raise ValueError(name)
        paths.append({"name":name,"points":pts,"closed":True})
    # The first fourteen routes also seed out-of-shift crew at opposite ends.
    route("hangar_to_customs",(-217.312,2.25),(-214.,1.912),(-211.091,3.063),
          (-207.612,3.622),(-202.352,3.681),(-197.929,3.083),(-195.566,4.233),
          (-192.,4.59),(-188.1,4.012),(-184.71,3.563),(-180.705,3.515),
          (-173.322,3.451),(-170.315,2.916),(-168.904,.138),(-166.,.0),(-163.07,.0))
    route("baggage_to_outfitters",(-171.36,-4.521),(-177.9,-3.751),(-184.7,-3.539),
          (-189.1,-3.687),(-192.,-4.453),(-194.85,-4.18),(-201.38,-3.721),
          (-207.398,-3.771),(-211.09,-3.034),(-214.612,-1.652),(-217.212,-2.273))
    route("checkin",(-213.017,6.343),(-211.974,2.553),(-212.052,-2.74),
          (-212.63,-5.19),(-211.671,-7.278))
    route("operations",(-154.4,-.69),(-145.37,-.425),(-136.74,-.702),(-132.,-.894),
          (-132.,-6.),(-132.,-12.),(-132.26,-15.27))
    route("lounge",(-130.547,.55),(-124.,.589),(-124.,8.),(-124.,15.5),(-123.113,18.72),
          (-125.387,20.75),(-127.899,21.45),(-127.694,18.13),(-124.,15.5),
          (-124.,8.),(-124.,.589),loop=True)
    route("disembark",(-120.,-.578),(-114.515,-.328),(-108.,-.061),(-100.,-.32),
          (-92.585,-.402),(-86.535,-.539),(-83.905,-.243),(-79.541,.0))
    route("cantina",(-100.211,1.533),(-100.,8.),(-100.,13.706),(-101.148,15.71),
          (-102.121,19.651),(-101.477,22.842))
    route("service_hall",(-84.464,1.24),(-84.41,10.751),(-84.46,20.57),
          (-84.473,27.82),(-84.125,34.061),(-84.18,41.583))
    route("exchange",(-83.42,45.861),(-83.507,49.331),(-84.,56.57),(-84.,63.618),
          (-84.,69.272),(-82.311,70.538),(-77.318,70.741))
    route("west_platform",(-70.34,72.191),(-68.916,71.324),(-64.9,71.319),
          (-60.994,71.793),(-53.621,72.441),
          (-46.124,72.332),(-35.047,72.307),(-23.307,72.192))
    route("panorama",(-48.,71.118),(-48.,66.512),(-47.603,62.79),(-48.361,59.21),
          (-48.782,55.56),(-50.373,55.93))
    route("boarding", (62.011,71.5),(72.,71.211),(72.,65.43),(71.891,60.515),
          (74.381,58.498),(74.625,55.713),(72.029,52.967))
    route("inspection", (120.,60.691),(120.,65.322),(120.,71.183),(127.162,71.43),
          (143.181,71.372),(164.528,71.261))
    ex = m.end_x
    route("east_transfer",(ex-25.33,71.868),(ex-17.11,71.367),(ex-11.529,71.315),(ex-2.433,71.552),
          (ex+3.298,71.341),(ex+9.306,71.355),(ex+11.382,73.173),(ex+11.66,74.946))
    route("clinic",(-108.,-.061),(-108.,-8.),(-108.,-13.929))
    route("supply",(-84.,24.),(-80.,24.),(-77.537,24.))
    route("service",(-84.,40.),(-80.,40.),(-76.181,40.))
    route("outer_airlock",(ex+9.306,71.355),(ex+14.193,WALK_Y),(ex+20.458,WALK_Y))
    route("skyway",*((x,WALK_Y) for x in (*range(-34,int(ex)-8,24),ex-6.)))
    route("inner_lounge",(72.029,52.967),(71.857,41.063),(71.709,36.736),
          (76.041,36.731),(76.071,34.6))
    route("inner_dock",(120.,60.691),(121.227,57.114),(121.116,50.328),
          (121.259,45.285),(125.48,44.963),(125.444,41.999),h=.16)
    route("club_entrance",(-185.829,4.025),(-186.726,8.721),(-186.601,9.974))
    route("club_exit",(-198.813,-3.69),(-197.612,-5.612),(-197.621,-7.38),
          (-197.657,-9.974))
    layout.aisles(m,route)
    # Last four paths are measured against the actual stair profiles.
    for rise in steps():
        pts = rise.line(.0,1.26).round(4).tolist()
        m.site["walk_paths"].append({"name":rise.name+"_stair","points":pts+pts[-2:0:-1],"closed":True})


def points(path):
    p=np.array(path["points"])
    for u,v in zip(p,np.roll(p,-1,axis=0)):
        yield from np.linspace(u,v,math.ceil(np.linalg.norm(u[:2]-v[:2])/.071)+1)


def audit(src,m,verbose=False,collision=True):
    """Sample doors, corners and straight runs between path nodes at 71 mm or finer."""
    s=m.site
    flights={rise.name+"_stair" for rise in steps()}
    anchors={
        **{k:q["point"] for k,q in s["player_spots"].items()},
        **{q["id"]:q["point"] for q in s["npc_spots"]}}
    # A marked platform and its path can legitimately share a name.
    # Keep separate coverage keys so one cannot mask the other.
    traces={"route_"+p["name"]:list(points(p)) for p in s["walk_paths"] if p["name"] not in flights}
    missing=set(anchors)|set(traces)
    summary={}
    def check(name,samples,radius,plan):
        if name not in missing:
            return
        inside=[]
        for x,y,z in samples:
            if abs(z-plan.z)>.205 or not (plan.x0+1. <= x <= plan.x1-1. and plan.y0+1. <= y <= plan.y1-1.):
                return
            inside.append(plan.grid(x,y))
        i,j=np.asarray(inside).T
        dist=plan.clear[i,j]
        k=np.argmin(dist)
        low=float(dist[k])
        if low<radius:
            q=samples[k]
            msg=f"{name}: {tuple(round(float(x),3) for x in q)} {plan.describe(s,q)}"
            if not verbose:
                raise ValueError(msg)
            print(msg)
        summary[name]=round(low,3)
        missing.discard(name)
    for box,z,r in (
            ((-279.,-31.,-66.,49.),FLOOR,15),((-106.,-4.,-20.,78.),FLOOR,16),
            ((-44.,24.,175.,78.),FLOOR,14),((m.end_x-32.,54.,m.end_x+24.,110.),FLOOR,16),
            ((-44.,67.,m.end_x,76.),FLOOR,12),
            ((-216.,-12.,-168.,12.),FLOOR+5.07,24),
            ((60.,30.,84.,68.),FLOOR+4.71,24),((114.,39.,131.,68.),FLOOR+4.26,24)):
        plan=src.project(s,Section(box,z,r),collision)
        for name,pt in anchors.items():
            # The two drink entries sit immediately behind fixed stools.
            check(name,[pt],.369 if name.endswith("_drinks") else .39 if name.endswith("_bartender") else .478,plan)
        for name,samples in traces.items():
            check(name,samples,.483,plan)
    if missing:
        raise ValueError(f"Unsurveyed spots {missing}")
    return {"min_stand_m":min(summary[k] for k in anchors),
            "min_path_m":min(summary[k] for k in traces),
            "walks":len(traces)+len(flights),"samples":sum(len(v) for v in traces.values())}

