"""Market clutter, inhabitants and pedestrian circuits on finished walkable grades."""

from __future__ import annotations

import math

from .geom2d import OBB2D, OBBIndex
from .medina_routes import MedinaMap
from .next_routes import blocked, transform, turn
from .sidewalk_walks import _footprint


# Free standing objects only. Moving a solid wall, an existing house, a
# bridge, a stall joined to its own canopy or a light is not permitted.
MOVABLE = {"mku_corrugated_alley_awning_4m", "mku_oil_drum_spill_cluster_2m",
           "mku_worn_holo_menu_board_2m", "fs_crate_cluster_a", "mkf_water_cistern_pod",
           "fs_market_stall_4m"}


def clear_stoops(site, pieces, houses, survey):
    grid = MedinaMap(site, pieces, houses)
    rows = site["instances"]
    ids = site["block_part_ids"]
    protected = OBBIndex(12.)
    for path in site["walk_paths"]:
        if path["name"].startswith("walk_rooftop"):
            continue
        radius = max(1.16, min(2.6, .38*path["width_m"]))
        for p,q in zip(path["points"], path["points"][1:]):
            protected.add(_footprint(p, q, radius))
    for p in site["npc_spots"]:
        protected.add(OBB2D.create(*p["point"][:2],.83,.83,0))
    for p in site["pads"]:
        protected.add(OBB2D.create(*p["centre"][:2],14.35,14.35,p["yaw_deg"]))
    for h in houses:
        protected.add(OBB2D.create(*h.center[:2],h.width*.5+.16,h.depth*.5+.16,h.yaw))

    entrances = []
    for i,r in enumerate(rows):
        part = ids[r[0]]
        if part in survey:
            entry = survey[part]["entries"][0]
            scale = r[8] if len(r)>8 else 1.
            p = transform(r[2:5],r[5],[v*scale for v in entry["pos"]])
            entrances.append((p,r[5]))
    for h in houses:
        p = transform(h.center,h.yaw,(h.dx,-.5*h.depth,.035))
        entrances.append((p,h.yaw))
    obstacles = {}
    for p,yaw in entrances:
        lane = _footprint(transform(p,yaw,(0.,-.2,0.)), transform(p,yaw,(0.,-3.,0.)),.61)
        protected.add(lane)
        for q in grid.scene.intersecting_items(lane):
            lo,hi,index = q.meta
            if q.tag in MOVABLE and lo < p[2]+2.12 and p[2]+.18 < hi:
                obstacles.setdefault(index, (p,yaw))

    moved = set()
    for i,(p,face) in obstacles.items():
        row = rows[i]
        pid = ids[row[0]]
        old = row[2:5]
        width = pieces[pid]["bounds"]
        scale = row[8] if len(row)>8 else 1.
        a,b,z0,c,d,z1 = [v*scale for v in width]
        # Keep the stall facing out of its street, parallel to the facade.
        # Work from the closest point out so a basket is carried just far
        # enough to clear a doorway. Reject steep corners and stair edges.
        yaw = face if math.cos(math.radians(row[5]-face)) >= 0. else (face+180.)%360.
        candidates = []
        for side in (-1.,1.):
            for j in range(10):
                for k in range(6):
                    u = side*(.93+.5*(c-a)+.66*j)
                    v = -.73-.5*(d-b)-.68*k
                    loc = transform(p,face,(u,v,0.))
                    dist = math.dist(old[:2],loc[:2])
                    if dist < 7.75:
                        candidates.append((dist-.35*v,loc))
        for _,loc in sorted(candidates):
            center = transform(loc,yaw,((a+c)*.5,(b+d)*.5,0.))
            box = OBB2D.create(*center[:2],.5*(c-a)+.13,.5*(d-b)+.13,yaw)
            if any(protected.intersecting_items(box)):
                continue
            grade = [grid.floor_z(x,y) for x,y in (*box.corners(),tuple(center[:2]))]
            if max(grade)-min(grade)>.162 or abs(old[2]-max(grade))>1.0:
                continue
            z = round(min(grade)+.43*(max(grade)-min(grade))-z0,3)
            if blocked(grid.scene, box, z+.05, z+z1+.13, i):
                continue
            row[2:6] = [*loc[:2],z,round(yaw,3)]
            moved.add(i)
            protected.add(box)
            break
    return moved


def public_walks(site, grid, survey):
    """Retain the original street network where the finished town allows it.

    Split the centre lines at obstacles. An out-and-back route has no
    invisible diagonal closing link through the intervening houses. Never
    sample the ground as the floor of a high rooftop trail.
    """
    # Keep the upper ends of the stair flights out of through routes.
    # At this stage the map is used only to survey the main walkways.
    for i,row in enumerate(site["instances"]):
        pid = site["block_part_ids"][row[0]]
        if pid not in survey:
            continue
        scale = row[8] if len(row)>8 else 1.
        p = transform(row[2:5],row[5],[v*scale for v in survey[pid]["entries"][0]["pos"]])
        q = transform(p,row[5],(0.,-.87,0.))
        if p[2]-grid.floor_z(*q[:2])>.21:
            grid.scene.add(OBB2D.create(*q[:2],.91,.94,row[5],tag="stairhead",
                                       meta=(p[2]-.8,p[2]+.18,i)))
    paths, roofs = [], []
    def trace(source, samples):
        leg = []
        def emit():
            if len(leg)<2 or sum(math.dist(a,b) for a,b in zip(leg,leg[1:]))<6.:
                return
            if len(leg)==2:
                leg.insert(1,[(p+q)*.5 for p,q in zip(*leg)])
            paths.append({"name":source["name"]+f"_span_{len(paths):03d}",
                          "width_m":source["width_m"], "points":leg+leg[-2:0:-1]})
        start = 0
        while start<len(samples)-1:
            end = min(start+9,len(samples)-1)
            while end>start:
                route = grid.check_path([samples[start],samples[end]],.41)
                if route:
                    if not leg:
                        leg.append(samples[start])
                    leg.extend(route[1:])
                    start = end
                    break
                end -= 1
            else:
                emit()
                leg = []
                start += 1
        emit()

    for source in site["walk_paths"]:
        if source["name"].startswith("walk_rooftop"):
            roofs.append(source)
            continue
        points = source["points"]
        samples = []
        prev = None
        for a,b in zip(points,points[1:]):
            count = max(1,math.ceil(math.dist(a,b)/.68))
            for k in range(count+1):
                x,y = (round(u+(v-u)*k/count,3) for u,v in zip(a[:2],b[:2]))
                if prev==[x,y]:
                    continue
                prev = [x,y]
                i,j = grid.cell(x,y)
                if grid.distances[j,i]==254:
                    trace(source, samples)
                    samples = []
                else:
                    samples.append([x,y,round(grid.floor_z(x,y),3)])
        trace(source,samples)
    return paths, roofs


def spread_walks(site, paths, roofs):
    """Allocate all fourteen active stroller pairs to real walkable spans."""
    def distance(p,target):
        return min(math.dist(q[:2],target[:2]) for q in p["points"])
    candidates = [(p,sum(math.dist(x,y) for x,y in zip(p["points"],p["points"][1:]))*.5)
                  for p in paths]
    targets = [site["player_spots"]["bazaar_entry"]["point"],(19.,-2.),(-238.,15.),(52.,-27.)]
    targets += [p["centre"] for p in site["districts"]]+[(-200.,-14.),(198.,-74.),(3.,185.)]
    selected = []
    for anchor in targets:
        def cost(pair):
            p,span = pair
            mid = p["points"][len(p["points"])//4]
            nearby = min((distance(q,mid) for q in selected), default=100.)
            return distance(p,anchor) + .55*max(0.,45.-span) + 1.5*max(0.,23.-nearby)
        pick = min(candidates,key=cost)
        selected.append(pick[0])
        candidates.remove(pick)
    remaining = [p for p,_ in candidates]+roofs
    total = len(paths)+len(roofs)
    stride = max(1,total//14)
    for i,p in enumerate(selected):
        remaining.insert(i*stride,p)
    return remaining


def _reserved(shells):
    reserved = OBBIndex(12.)
    for unit in shells:
        if not unit["unit_id"].startswith("medina_"):
            continue
        door = unit["flush_street_doorway"]
        p = door["world_pos"]
        outward = door["world_normal"]
        end = [u+1.85*v for u,v in zip(p,outward)]
        reserved.add(_footprint(p,end,1.09))
        for item in unit.get("structural_details",()):
            if item["kind"]!="medina_step":
                continue
            center = transform(unit["origin"],unit["yaw_deg"],item["local_center"])
            extent = item["size_m"]
            reserved.add(OBB2D.create(*center[:2],extent[0]*.5+.06,extent[1]*.5+.06,unit["yaw_deg"]))
    return reserved


def market_life(site, grid, shells):
    # Keep the original ordering so a named merchant retains their identity
    # across upgrades. A body behind the bar no longer blocks the archway.
    taverns = [s for s in shells if s["unit_id"].startswith("medina_cantina_")]
    reserved = _reserved(shells)
    def empty(pos,r=.42):
        x,y,z = pos
        box = OBB2D.create(x,y,r,r,0.)
        return not (any(reserved.intersecting_items(box)) or blocked(grid.scene,box,z+.17,z+2.07))

    def staff(spot,pos,angle):
        spot.update(point=[round(v,3) for v in pos],yaw_deg=round(angle%360.,3),
                    facing=[round(x,5) for x in (*turn(1.,0.,angle),0.)])
        reserved.add(OBB2D.create(*pos[:2],.57,.57,angle))

    bar_count = shifted = 0
    for spot in site["npc_spots"]:
        pos = spot["point"]
        if spot["note"].endswith("arched portal"):
            def distance(q):
                a = transform(q["origin"],q["yaw_deg"],(-2.,-5.2,0.))
                return math.dist(a[:2],pos[:2])
            tavern = min(taverns,key=distance)
            assert distance(tavern)<.07
            yaw = tavern["yaw_deg"]
            # Align with the registered service position on the native bar.
            # Start ten centimetres behind the rail, clear of its collision
            # even at diagonal rotations. The shift brings a server forward
            # to the precise bartender_station entry as they take the till.
            # Two adjoining houses project into the middle of the aisle.
            # Their side stations stay fixed, clear of the blocked register.
            for x in (-1.4,-1.92,-.88,-2.36,-.37):
                at = transform(tavern["origin"],yaw,(x,3.14 if x==-1.4 else 3.083,.003))
                if any(blocked(grid.scene, OBB2D.create(*at[:2],r,r,t), at[2]+.16,at[2]+2.05)
                       for r,t in ((.345,yaw),(.327,0.))):
                    continue
                staff(spot,at,yaw-90.)
                spot["pose"] = "serve" if x==-1.4 else "serve_side"
                bar_count += 1
                break
            if spot["pose"] in ("serve","serve_side"):
                continue
        base = grid.floor_z(*pos[:2])
        if pos[2]-base > 1.15 and spot["role"]=="smuggler_lookout":
            # Existing upper lookout, mounted on its own balcony.
            reserved.add(OBB2D.create(*pos[:2],.52,.52,0.))
            continue
        yaw = spot["yaw_deg"]
        dx,dy = spot["facing"][:2]
        found = False
        for r in (0.,1.68,2.12,2.73,3.3,4.16,5.28,6.36,7.6,9.1,10.7):
            for k in (0,6,1,5,11,7,2,4,10,8,3,9):
                if r==0. and k:
                    continue
                angle = yaw+90.+30.*k
                x,y = turn(r,0.,angle)
                p = [pos[0]+x,pos[1]+y]
                i,j = grid.cell(*p)
                if grid.distances[j,i]>=160:
                    continue
                p.append(grid.floor_z(*p))
                if not empty(p) or abs(p[2]-base)>1.3:
                    continue
                if r:
                    angle = math.degrees(math.atan2(-y+dy*r*.8,-x+dx*r*.8))
                    shifted += 1
                staff(spot,p,yaw if not r else angle)
                found = True
                break
            if found:
                break
        if not found:
            # A few court attendants begin on isolated planters. Fall
            # back to a free point along the nearest reachable lane.
            options = sorted((math.dist(p[:2],pos[:2]),p) for path in site["walk_paths"]
                             if not path["name"].startswith("walk_rooftop") for p in path["points"])
            for _,p in options:
                if empty(p) and abs(p[2]-base)<1.85:
                    staff(spot,p,yaw)
                    shifted += 1
                    break
            else:
                raise ValueError(f"No safe post near {pos}")
    return {"native_hosts_behind_bar":bar_count, "resited_street_staff":shifted}
