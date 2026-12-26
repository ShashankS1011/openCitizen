"""Street-side terraces and working rooflines built with Mos Karran's stock kit."""
from __future__ import annotations

import math
from random import Random

from .baked_furniture import stand_points
from .geom2d import OBB2D, OBBIndex
from .medina_balconies import BEACON, LANDING
from .medina_routes import _footprints
from .medina_streets import _reserved
from .sidewalk_walks import _footprint
from .next_routes import blocked, transform, turn


SHADE = "fs_awning_canopy_4m"
FABRIC = "sh2_multilayer_catenary_canopy_8m"
KIOSK = "mku_grimy_vending_kiosk_2m"
MENU = "mku_worn_holo_menu_board_2m"
BOLLARD = "mkst_low_path_bollard_cluster_4m"
RAIL = "mk_safety_rail_4m"
BENCH = "mkf_civic_planter_bench_4m"
CART = "mkst_street_food_synth_cart_3m"
WORK = "mkf_tool_workbench_4m"
POWER = "mkh_field_comms_uplink_case"


def gallery_detail(street,grid):
    # Dress the edges, keeping both 132 m centerlines and every landing
    # clear. Pole spacing follows the tension points of the overhead fabric.
    if RAIL not in street.parts:
        street.parts.append(RAIL)
    occupied = street.reserved
    add, wp, deck, box = street.add, street.wp, street.deck, street.box
    yaw = street.yaw
    def tag(x,y,u,v):
        occupied.add(box(x,y,u,v))
    stats = dict(shaded_spans=0, gallery_terraces=0)
    cuts = [[(x-1.64,x+1.64) for x in street.bridges] for _ in (0,1)]
    for trail in street.flights:
        x,y = street.local(trail["points"][3])
        cuts[int(y<street.south*.5)].append((x-1.575,x+1.575))
    for i,r in enumerate(street.rows):
        pid = street.parts[r[0]]
        if pid not in (BEACON,SHADE,"fs_crate_cluster_a"):
            continue
        x,y = street.local(r[2:5])
        if x<0. or x>street.length:
            continue
        for side,d in enumerate(street.decks):
            if abs(y-d)>2. or abs(r[4]-deck(side,x))>.3:
                continue
            if pid==SHADE:
                tag(x,y,2.6,2.25)
            elif pid==BEACON:
                tag(x,y,.58,.62)
            else:
                tag(x,y,.98,.77)

    for x in range(0,street.length+1,12):
        # A suspended canopy spans between facing lamp standards, with
        # the shade kept well above heads. Leave some broad sky gaps.
        if (x//12)%4==0 or occupied.hits_any(box(x,street.south*.5,2.13,4.48)):
            continue
        z = .5*(deck(0,x)+deck(1,x))-.44
        add(FABRIC,wp(x,street.south*.5,z),yaw+90.,1.,3)
        for side,d in enumerate(street.decks):
            sign = 1-2*side
            for dx in (-1.64,1.64):
                level = deck(side,x+dx)
                lamp_scale = (z+4.66-level)/4.3576
                add(BEACON,wp(x+dx,d-1.41*sign,level),yaw+180.*side,lamp_scale,1)
            tag(x,d-1.44*sign,1.94,.59)
        stats["shaded_spans"] += 1

    for side,d in enumerate(street.decks):
        sign = 1-2*side
        # Narrow balconies cantilever over the lower market. Each one
        # overlaps a structural deck by nearly half the original 4 m bay.
        # Facing the seats and worktops back into the promenade keeps
        # every service position on solid pavement.
        programs = (BENCH,WORK,CART,KIOSK,BENCH,CART,WORK)
        order = list(range(4+4*side,street.length,8))+list(range(8-4*side,street.length,8))
        for j,x in enumerate(order):
            level = deck(side,x)
            area = box(x,d-2.04*sign,2.024,2.02)
            if occupied.hits_any(area) or blocked(grid.scene,area,level+.15,level+3.46):
                continue
            outer = box(x,d-3.48*sign,2.0,.5)
            if blocked(grid.scene,outer,level-.27,level+.48):
                continue
            base = level+.037
            add(LANDING,wp(x,d-2.06*sign,base),yaw,1.,2)
            program = programs[(j+side*3)%len(programs)]
            facing = yaw+180.*(1-side)
            if program==BENCH:
                add(BENCH,wp(x,d-2.63*sign,base),facing,1.,4)
            elif program==WORK:
                add(WORK,wp(x,d-2.63*sign,base+.004),facing,1.,1)
                add(RAIL,wp(x,d-3.76*sign,base),yaw,.963,1)
            elif program==CART:
                add(CART,wp(x,d-2.73*sign,base),facing,1.,3)
            else:
                add(KIOSK,wp(x-.88,d-2.81*sign,base),facing,1.,1)   # its glass is on -Y too: to the promenade
                add(POWER,wp(x+.87,d-2.83*sign,base),facing,1.,1)
                add(RAIL,wp(x,d-3.68*sign,base),yaw,.93,1)
            cuts[side].append((x-1.988,x+1.988))
            occupied.add(area)
            stats["gallery_terraces"] += 1

        for x in range(0,street.length+1,12):
            side_space = box(x,d,2.39,2.17)
            if occupied.hits_any(side_space) or (x//12+2*side)%3==1:
                continue
            add(SHADE,wp(x,d,deck(side,x)),yaw,.977,3)
            occupied.add(side_space)

        for x in range(-4,street.length+5,4):
            if x%12:
                # Small cabinet or a menu board at the side of a doorway.
                # The board sits forward of the existing window shutter.
                area = box(x,d+1.25*sign,1.05,.49)
                level = deck(side,x)
                if (x//4+side)%4==0 and not occupied.hits_any(area) and not blocked(
                        grid.scene,area,level+.13,level+2.26):
                    add(MENU,wp(x,d+1.25*sign,level),yaw+180.*side,.87,1)
                    occupied.add(area)
        # Fit a continuous open railing along the exposed edge. Stair
        # heads, bridges and serving balconies all need full-width gaps.
        start = -5.89
        for stop,end in sorted(cuts[side])+[(street.length+5.89,street.length+6.)]:
            run = stop-start
            if run>2.784:
                count = max(1,round(run/4.))
                if run/count>4.44:
                    count += 1
                for i in range(count):
                    a,b = start+i*run/count,start+(i+1)*run/count
                    x = .5*(a+b)
                    level = min(deck(side,t) for t in (a+.03,x,b-.03))
                    add(RAIL,wp(x,d-1.862*sign,level),yaw,(b-a)/4.057,1)
            start = max(start,end)
        for end in (-5.863,street.length+5.863):
            add(RAIL,wp(end,d,deck(side,end)),yaw+90.,.914,1)

    for trail in street.flights:
        p = trail["points"]
        x,y = street.local(p[3])
        sign = -1. if y<street.south*.5 else 1.
        edge = 1.476 if street.local(p[2])[0]<x else -1.476
        add(RAIL,wp(x,y-sign*1.509,p[3][2]),yaw,.728,1)
        add(RAIL,wp(x+edge,y,p[3][2]),yaw+90.,.728,1)

    # Edge guards on each side of the two over-street spans.
    for x,cross in zip(street.bridges,street.crossings):
        for part in (-1.,1.):
            for side,offset in enumerate((1.757,-1.757)):
                h = cross["points"][1][2]+(.004 if side==0 else .0)
                add(RAIL,wp(x+1.58*part,street.south*.5+offset,h),yaw+90.,.872,1)
    return stats


def service_roofs(street,grid,pieces):
    """Use exposed roof terraces for cooling fins, water and communications.
    The two parapet walls run along +Y and -X of the 4 m roof kit.
    """
    rng = Random(137)
    busy = OBBIndex(18.)
    groups = [
        ("fs_moisture_vaporator",.84,5.6),("fs_water_cistern_tank",.91,3.36),
        ("mkf_atmo_condenser_fin_unit",.94,2.47),("mkh_rooftop_sensor_mast_8m",.91,9.95),
        ("sh2_moisture_cistern_cluster",.83,3.36),("fs_comms_dish_scrap",.96,4.92),
    ]
    terraces = []
    for i,row in enumerate(street.rows):
        if street.parts[row[0]]!="fs_roof_terrace_4m":
            continue
        if len(row)>8 and abs(row[8]-1.)>.02:
            continue
        x,y,z = row[2:5]
        if z-grid.terrain_z(x,y)<3.01:
            continue
        terraces.append(i)
    rng.shuffle(terraces)
    placed = 0
    for i in terraces:
        r = street.rows[i]
        x,y,z,yaw = r[2:6]
        if rng.random()<.33:
            continue
        # Taller masts are infrequent and never line up on adjacent roofs.
        slot = rng.choices(range(6),weights=(15,22,25,5,17,11))[0]
        pid,sc,space = groups[slot]
        gap = OBB2D.create(x,y,space,space,yaw)
        if busy.hits_any(gap):
            continue
        a,b,c,u,v,w = [k*sc for k in pieces[pid]["bounds"]]
        p = transform((x,y,z),yaw,(.135,-.14,-c))
        q = transform(p,yaw,((a+u)*.5,(b+v)*.5,.0))
        area = OBB2D.create(*q[:2],.5*(u-a)+.04,.5*(v-b)+.04,yaw)
        if blocked(grid.scene,area,z+.048,p[2]+w+.12):
            continue
        busy.add(gap)
        street.add(pid,p,yaw,sc,1)
        placed += 1
    return {"working_roofs":placed}



DOME = "fs_roof_dome_4m"
TERRACE = "fs_roof_terrace_4m"
SALVAGE_ROOF = "sh2_salvage_dome_roof_4m"
WIND = "sh3_windcatcher_adobe_tower_16m"


def vary_roofline(street, houses, pieces):
    """Break long runs of identical crowns with functional roof bays.

    Only exchange a 4 m dome in the same construction run as its own
    adobe perimeter. Landmark cantinas, site towers and the roof additions
    above the dedicated CDI venues retain their authored silhouettes.
    """
    rng = Random(9329)
    rows,parts = street.rows,street.parts
    occupied = OBBIndex(14.)
    reserved = OBBIndex(18.)
    scene = OBBIndex(18.)
    for body in _footprints(street.site,pieces):
        scene.add(body)
    for i,r in enumerate(rows):
        if parts[r[0]] in ("fs_water_cistern_tank","fs_comms_dish_scrap","fs_moisture_vaporator",
                           "sh2_moisture_cistern_cluster","fs_pipe_gantry_4m"):
            reserved.add(OBB2D.create(*r[2:4],1.35,1.35,r[5],meta=r[4]))

    changes = []
    for h in houses:
        if h.cantina:
            continue
        qx,qy = street.local(h.center)
        balcony = -3.<qx<street.length+3. and (abs(qy-4.)<.07 or abs(qy-street.south+4.)<.07)
        if not balcony and rng.random()>.176:
            continue
        options = []
        first = max(h.walls)+1
        for i in range(first,min(first+22,street.initial)):
            r = rows[i]
            if parts[r[0]]!=DOME or abs(r[4]-h.center[2]-3.6)>.031 or len(r)!=9 or not .98<=r[8]<=1.25:
                continue
            x,y = turn(r[2]-h.center[0],r[3]-h.center[1],-h.yaw)
            if abs(x)>h.width*.5-1.96 or abs(y)>h.depth*.5-1.96:
                continue
            panel = OBB2D.create(*r[2:4],2.,2.,r[5])
            if any(abs(other.meta-r[4])<3.1 for other in reserved.intersecting_items(panel)):
                continue
            options.append(i)
        if not options:
            continue
        i = rng.choice(options)
        row = rows[i]
        terrace = rng.random() < (.77 if balcony else .59)
        row[0] = parts.index(TERRACE if terrace else SALVAGE_ROOF)
        row[8] = 1.
        changes.append(i)
        if not terrace:
            continue
        # A windcatcher stands over a small roof outlet. Its lower footing
        # is recessed a few centimeters into the terrace plate. Keep air
        # rights clear of adjacent roof equipment and nearby chimneys.
        radius = 7.9 if balcony else 17.6
        box = OBB2D.create(*row[2:4],radius,radius,row[5])
        if occupied.hits_any(box) or (not balcony and rng.random()>.41):
            continue
        scale = rng.choice((.294,.318,.337))
        loc = transform(row[2:5],row[5],(.12,-.12,2.2*scale-.086))
        a,b,c,u,v,w = [k*scale for k in pieces[WIND]["bounds"]]
        center = transform(loc,row[5],((a+u)*.5,(b+v)*.5,.0))
        volume = OBB2D.create(*center[:2],.5*(u-a)+.034,.5*(v-b)+.034,row[5])
        if blocked(scene,volume,row[4]+.007,loc[2]+w+.09,i):
            continue
        street.add(WIND,loc,row[5],scale)
        occupied.add(box)
    return sorted(changes)



def free_bazaar_aisle(street,grid):
    """Move counters overlapping the central grate to the edges of the walk.
    Use the stall name and the stock market axis, not a saved row number.
    """
    anchor = street.site["player_spots"]["bazaar_entry"]
    origin,yaw = anchor["point"],anchor["yaw_deg"]
    layout = (
        ("jv_burlap_sack_cargo_pile_4m",8.44,0.,-2.67),
        ("mkf_street_kiosk_counter_4m",27.45,28.5,-2.72),
        ("jv_salvage_sorting_bench_4m",46.44,46.5,3.47),
        (CART,65.45,62.,-2.74),
    )
    for pid,at,x,y in layout:
        before = transform(origin,yaw,(at,-1.24,0.))
        fit = [(j,row) for j,row in enumerate(street.rows)
               if street.parts[row[0]]==pid and math.dist(row[2:4],before[:2])<.23]
        if len(fit)!=1:
            raise ValueError(f"Missing arcade counter near {at}")
        index,row = fit[0]
        dest = transform(origin,yaw,(x,y,0.))
        dest[2] = round(grid.floor_z(*dest[:2]),3)
        row[2:5] = dest
        row[5] = (yaw+(180. if y<0. else 0.))%360.
        street.edits.add(index)


def new_merchants(street,grid,shells,definitions):
    """Reachable counter attendants on the lower market and upper gallery.

    No official can block a walk, a seat, a prop interaction or another
    merchant. Keep the first 112 actor identifiers in the stock V4 order.
    """
    site = street.site
    reserve = _reserved(shells)
    aisles, stands = OBBIndex(12.), OBBIndex(9.)
    for path in site["walk_paths"]:
        pts = path["points"]
        for a,b in zip(pts,pts[1:]+pts[:1]):
            if math.dist(a,b)<.001:
                continue
            lane = _footprint(a,b,.5)
            lane.meta = (min(a[2],b[2]),max(a[2],b[2]))
            aisles.add(lane)
    def mark(pid,p,yaw,scale):
        if pid in definitions:
            for x,y,z in stand_points(definitions[pid],p,yaw,scale):
                stands.add(OBB2D.create(x,y,.48,.48,0.,meta=z))
    for row in street.rows:
        mark(street.parts[row[0]],row[2:5],row[5],row[8] if len(row)>8 else 1.)
    for unit in shells:
        for p in unit["props"]:
            mark(p["part_id"],p["world_pos"],p["yaw_deg"],p["scale"])
    for actor in site["npc_spots"]:
        reserve.add(OBB2D.create(*actor["point"][:2],.58,.58,0.))

    def post(p,angle,role,note,upper=False):
        x,y,z = p
        if not upper:
            i,j = grid.cell(x,y)
            if grid.distances[j,i]>=160:
                raise ValueError(f"Unreachable post at {note}")
            p[2] = z = round(grid.floor_z(x,y),3)
        box = OBB2D.create(x,y,.41,.41,0.)
        contact = transform(p,angle,(1.26,0.,0.))
        if (blocked(grid.scene,box,z+.16,z+2.12) or
                blocked(grid.scene,_footprint(p,contact,.366),z+.16,z+2.12) or
                any(abs(s.meta-z)<1.45 for s in stands.intersecting_items(box)) or
                any(s.meta[0]-1.<z<s.meta[1]+1. for s in aisles.intersecting_items(box)) or
                reserve.hits_any(box)):
            if upper:
                return False
            raise ValueError(f"Occupied market position at {note}")
        site["npc_spots"].append({
            "point":p,"role":role,"yaw_deg":round(angle%360.,3),"note":note,
            "pose":"stand","activity":"stand",
            "facing":[round(u,5) for u in (*turn(1.,0.,angle),0.)]})
        reserve.add(OBB2D.create(x,y,.57,.57,0.))
        return True

    anchor = site["player_spots"]["bazaar_entry"]
    yaw = anchor["yaw_deg"]
    for x,y,angle,role,name in (
        (8.97,-2.27,114.,"water_merchant","Water exchange"),
        (22.93,2.24,-114.,"trader","Glazed pots"),
        (26.79,-1.23,104.,"trader","Market till"),
        (38.17,-2.48,73.,"bartender","Charcoal grill"),
        (47.05,1.46,-95.,"scrapper","Salvage sorting"),
        (53.06,2.21,-68.,"water_merchant","Filter screen stall"),
    ):
        post(transform(anchor["point"],yaw,(x,y,0.)),yaw+angle,role,"Grand Bazaar / "+name)
    for pid,x,y,angle,role,name in (
        (CART,-.51,1.65,111.,"trader","Noodle cart"),
        (KIOSK,-.98,-1.55,-94.,"mechanic","Power cell exchange")
    ):
        counters = [r for r in street.rows[street.initial:] if street.parts[r[0]]==pid]
        for counter in counters:
            a,b = street.local(counter[2:5])
            sign = 1. if b>street.south*.5 else -1.
            orientation = sign if pid==CART else -sign
            candidates = [(x,y),(-x,y),(.94,-1.25),(1.47,-1.31),(-1.13,-1.35)]
            for dx,dy in candidates:
                p = transform(counter[2:5],street.yaw,(orientation*dx,orientation*dy,0.))
                if abs(street.local(p)[1]-(0. if sign>0 else street.south))>1.66:
                    continue
                face = street.yaw+angle+(180. if orientation<0 else 0.)
                if post(p,face,role,"Old Medina / "+name,True):
                    break
            else:
                continue
            break
        else:
            raise ValueError(f"No attendant position at {name}")
    return {"bazaar_traders":6,"gallery_traders":2}

