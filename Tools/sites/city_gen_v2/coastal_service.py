"""Harbour ferry timetable and physical berth geometry shared with the street kit.

All values use site tangent coordinates in metres. The ocean follows the
planet's curvature, while the city is laid out on a single planar datum.
"""
from __future__ import annotations

import math

if __package__:
    from . import world_size
    from .skyline import object_path
else:
    import world_size
    from skyline import object_path


RADIUS_M = world_size.radius("Arden")
# The streets were surveyed round piers laid out for the first, smaller planet.
# Their plan and number of steps stay. Only the height of the steps follows the sea.
PLAN_RADIUS_M = 640000.
SLACK = .05
SEA_LEVEL = -.36
FREEBOARD = 2.12
FERRY = "meridian_next_coastal_launch"
LIGHTER = "meridian_next_container_lighter"
TAXI = "meridian_next_air_taxi"
FLEET = (FERRY,LIGHTER,TAXI)
LANDING_DEPTH = 11.
DECK_TO_LAUNCH = 6.86


def tide(x,y,radius=None):
    r = RADIUS_M if radius is None else radius
    return SEA_LEVEL+math.sqrt(r*r-x*x-y*y)-r


def stair_profile(drop,plan=None):
    """A resting place every sixteen risers or less, including the outer ports."""
    count = math.ceil((drop if plan is None else plan)/.165)
    flights = math.ceil(count/16)
    stride = max(.392,10.2/count)
    start = 0.
    for j in range(count):
        end = start+stride
        if (j+1)*flights//count > j*flights//count and j<count-1:
            end += 1.54
        yield start,end,-drop*(j+1)/count
        start = end


def plan_slips(docks):
    from .next_routes import transform
    # On the outer coast the quay may be twelve metres above the water.
    # Solve at the hull itself to avoid a floating bow on those long stairs.
    by_coast = sorted(docks,key=lambda d:d["centre"][0])
    for i,dock in enumerate(by_coast):
        x,y,z = dock["centre"]
        edge = dock["size"]*.5+10.
        for _ in range(4):
            drop = round(z-tide(x,y,PLAN_RADIUS_M)-FREEBOARD,3)
            run = round(list(stair_profile(drop))[-1][1],3)
            end = round(edge+run+LANDING_DEPTH,3)
            launch = round(end+DECK_TO_LAUNCH,3)
            x,y,_ = transform(dock["centre"],dock["yaw_deg"],(0.,-launch,0.))
        rise = tide(x,y)-tide(x,y,PLAN_RADIUS_M)
        plan,drop = drop,round(drop-(rise if rise>SLACK else 0.),3)
        if not .5*plan <= drop <= plan*1.005:
            raise ValueError("The pier stairs need a new plan for this sea level")
        slips = []
        adjacent = [by_coast[i-1],by_coast[(i+1)%len(by_coast)]]
        # Local departures in each direction plus one direct return to
        # Crown Quay from every pier without a local link to the ship.
        for j,target in enumerate(adjacent+([docks[0]] if dock["number"]!=1 and docks[0] not in adjacent else [])):
            key = target["number"]
            slips.append({"number":key, "name":target["label"], "x":(-9.72,9.72,-5.72)[j],
                          "service":"COAST" if j<2 else "DIRECT"})
        express = by_coast[-1] if dock["number"]==1 else docks[0]
        dock["ferry"] = {"express":{"name":express["label"],"number":express["number"]},"edge":edge, "stair_x":edge-11.82, "run":run, "drop":drop, "plan_drop":plan,
                         "end":end, "launch":launch, "gates":slips}


def at(dock,x,y,z=0.):
    from .next_routes import transform
    return transform(dock["centre"],dock["yaw_deg"],(x,y,z-dock["ferry"]["drop"]))


def public_piers(docks,appoint,lamp,hero_walks,spots):
    from .next_public_realm import _return_walk, forward, anchor, look
    for dock in docks:
        f = dock["ferry"]
        main = dock["number"]==1
        yaw,end = dock["yaw_deg"],f["end"]
        for sign in (-1.,1.):
            x = sign*f["stair_x"]
            lamp(at(dock,sign*9.49,-end+4.,3.62),"ferry_terminal",sign<0)
            if main or sign<0:
                route = [at(dock,x,-f["edge"]+3.,f["drop"])]
                for a,b,z in stair_profile(f["drop"],f["plan_drop"]):
                    route.append(at(dock,x,-f["edge"]-.5*(a+b),z+f["drop"]))
                route.extend([at(dock,x,-end+5.9), at(dock,sign*13.,-end+5.9),
                              at(dock,sign*9.72,-end+3.38)])
                hero_walks.append(_return_walk(f'ferry_{dock["number"]}',route))
        appoint("pilot",at(dock,5.77,-end+2.27),yaw+102.,dock["label"]+" ferry")
        appoint("worker",at(dock,6.37,-f["launch"]+.46,.018),yaw+188.,dock["label"]+" waterbus")
        lamp(at(dock,0.,-f["launch"],2.42),"waterbus_cabin")
        if not main:
            continue
        appoint("worker",at(dock,-12.83,-end+3.24),yaw-36.,"Pier office")
        appoint("traveller",at(dock,-7.68,-end+3.2),yaw-126.,"Waiting for Spice Pier")
        appoint("officer",at(dock,7.7,-end+3.2),yaw-42.,"Coast patrol")
        spots["next_launch"] = anchor(at(dock,0.,-end+5.24),forward(yaw-90.),"Crescent Bay waterbus")
        spots["next_ferry"] = anchor(at(dock,-9.72,-end+3.88),forward(yaw-90.),"Crown Quay ferry reader")
        a,b,level = next((a,b,h) for a,b,h in stair_profile(f["drop"],f["plan_drop"]) if b-a>1.)
        step = at(dock,-f["stair_x"],-f["edge"]-(a+b)*.5,f["drop"]+level)
        eye = [*step[:2],step[2]+1.66]
        spots["next_pier"] = anchor(step,look(eye,at(dock,-4.7,-f["launch"],1.62)),
                                    "Ferries passing the pilot lights")
        upper = at(dock,-f["stair_x"],-f["edge"]+3.4,f["drop"])
        eye = [*upper[:2],upper[2]+1.66]
        spots["next_jetty"] = anchor(upper,look(eye,at(dock,-f["stair_x"]+2.73,-end+5.31,1.68)),
                                      "Ferry stairs")
        appoint("traveller",at(dock,-4.32,-f["launch"]-1.03,.018),yaw+142.,"Waterbus passenger")
        spots["next_express"] = anchor(at(dock,-6.7,-f["launch"],.013),forward(yaw+180.),
                                        "Waterbus express reader")
        spots["next_salon"] = anchor(at(dock,3.2,-f["launch"]),forward(yaw+180.),"Passenger salon")


def publish_ferries(site,geometry,docks):
    from .next_public_realm import forward
    labels = site["block_part_ids"]
    idx = len(labels)
    labels.append(FERRY)
    site["blocks"].append(object_path(FERRY))
    geometry["waterfront_modules"].extend(FLEET)
    rows = site["instances"]
    ticket = labels.index("mktr_ticket_holo_kiosk_2m")
    tint = next(row[1] for row in rows if row[0]==ticket)
    local = []
    service = site["high_line"]
    gates = []
    for dock in docks:
        f = dock["ferry"]
        yaw = dock["yaw_deg"]
        local.append([idx,tint,*at(dock,0.,-f["launch"],-FREEBOARD),yaw])
        express = next(d for d in docks if d["number"]==f["express"]["number"])
        gates.append({"from":dock["number"],"to":express["number"],"aboard":True,
                      "label":f'Waterbus express to {express["label"]}  /  fast travel',
                      "reader":at(dock,-8.73,-f["launch"],1.49),
                      "arrival":at(express,-2.22,-express["ferry"]["launch"],.018),
                      "heading":forward(express["yaw_deg"]+53.)})
        for target in f["gates"]:
            dest = next(d for d in docks if d["number"]==target["number"])
            x,y = target["x"],-f["end"]+1.29
            local.append([ticket,tint,*at(dock,x,y),round(yaw+180.,3)])
            gates.append({"from":dock["number"],"to":dest["number"],
                          "label":f'Ferry to {dest["label"]}  /  fast travel',
                          "reader":at(dock,x,y+.32,1.38),
                          "arrival":at(dest,0.,-dest["ferry"]["end"]+5.94,.014),
                          "heading":forward(dest["yaw_deg"]+69.)})
    report = site["streetscape"]
    first = report["first_forecourt"]
    rows[first:first] = local
    report["first_forecourt"] += len(local)
    site["counts"].update(total_instances=len(rows),unique_blocks=len(labels))
    service["ferry_transfers"] = gates
    service["ferry_stops"] = [{"number":d["number"],"name":d["label"]} for d in docks]
    from .public_places.loop import compile_service
    service["harbour_traffic"] = sailing_routes(docks[0])
    service["scenic"] = compile_service(site,docks[0])


def sailing_routes(dock):
    from .next_routes import transform
    result = []
    def loop(ship,center,span,count,speed,phase,level=0.,sense=1.,drift=0.):
        points = []
        x,y = center
        a,b = span
        for i in range(160):
            angle = math.tau*i/160*sense
            p = transform(dock["centre"],dock["yaw_deg"],
                          (x+a*math.cos(angle),y+b*math.sin(angle),0.))
            p[2] = round(tide(*p[:2])+level+drift*math.sin(angle+.7),3)
            points.append(p)
        result.append({"mesh":object_path(ship),"track":points+[points[0]],
                       "speed":speed,"phase":phase,"count":count,"fly":bool(level)})
    # Separate the freight and passenger basins with the landing causeway.
    # The air lanes lie entirely outside the pad's upward clearance column.
    loop(FERRY,(-125.,-57.),(70.,34.),3,6.12,.16)
    # Allow the live passenger launch an uninterrupted fairway between
    # the inshore freight basin and the faster outer commuter circuit.
    loop(LIGHTER,(109.,-48.),(39.,26.),2,4.29,.53,sense=-1.)
    loop(FERRY,(24.,-341.),(392.,69.),4,9.52,.15)
    loop(TAXI,(-129.,-56.),(72.,39.),2,13.71,.71,level=25.,sense=-1.,drift=3.)
    loop(TAXI,(139.,-86.),(80.,58.),2,16.24,.31,level=26.,drift=5.4)
    loop(TAXI,(-135.,-232.),(663.,129.),6,28.2,.34,level=64.,sense=-1.,drift=12.)
    return result
