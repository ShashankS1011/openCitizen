"""Place the public-places kit after the Medina geometry and routes settle.

Use real wall segments instead of attaching clutter to room rectangles.
This excludes open arches, bay windows and shutters, including archways
traded with a different panel to get a qualifying route from the street.
"""
from __future__ import annotations

from collections import Counter
from random import Random

from scipy.spatial import cKDTree

from ..baked_furniture import stand_points
from ..medina_routes import detail
from ..next_routes import turn

# Length along wall, extension into room, half height.
HALF, DEPTH, HEAD = .95, .255, .62
TASKS = {
    "tea_room":"tea", "spice_shop":"spice", "hostel_lobby":"keys", "clinic":"clinic",
    "book_shop":"atlas", "dispatch":"atlas", "repair_workshop":"water",
    "water_trade":"water", "courier_office":"atlas", "signal_shop":"atlas",
    "kitchen":"spice", "dry_goods_market":"spice", "diner":"tea",
    "noodle_bar":"spice", "salvage_shop":"water",
}
DYE = ("indigo","ochre")
RUGS = ("emerald_gold_rug","woven_wool_rug","terracotta_kilim_rug")
HINGE = .284


def panel_index(site):
    names = site["block_part_ids"]
    walls = [(i,r) for i,r in enumerate(site["instances"])
             if names[r[0]] in ("fs_wall_adobe_4m","fs_wall_corrugated_4m")]
    return walls,cKDTree([r[2:5] for _,r in walls])


def wall_runs(unit, panels):
    walls,tree = panels
    x,y,h = unit["origin"]
    u,w,_ = unit["footprint_m"]
    for i in sorted(tree.query_ball_point((x,y,h),max(u,w)+1.)):
        idx,row = walls[i]
        if abs(row[4]-h)>.055:
            continue
        a,b = turn(row[2]-x,row[3]-y,-unit["yaw_deg"])
        yaw = round(row[5]-unit["yaw_deg"])%360
        if yaw not in (0,90,180,270):
            continue
        along,fixed = (a,b) if yaw%180==0 else (b,a)
        if abs(abs(fixed)-(w if yaw%180==0 else u)*.5)>.052:
            continue
        # The outward normal of exterior panels is +Y. Our fittings
        # look toward -Y into the room. Reject unrelated walls close by.
        if fixed*(1 if yaw in (0,270) else -1)<0:
            continue
        if abs(along)>(u if yaw%180==0 else w)*.5-1.94:
            continue
        sign = 1. if fixed>=0 else -1.
        yield yaw,fixed-sign*.258,along-1.92,along+1.92,f"skin_{idx}"
    for wall in unit["interior_walls"]:
        lateral = wall["axis"]=="X"
        spans = [(wall["span_min"],wall["span_max"])]
        for aperture in wall["doorways"]:
            size = aperture["width_m"]*.5+HINGE
            left,right = aperture["center"]-size,aperture["center"]+size
            spans = [(a,b) for lo,hi in spans for a,b in ((lo,min(hi,left)),(max(lo,right),hi)) if b>a]
        for side in (-1,1):
            fixed = wall["fixed_coord"]+side*wall["thickness_m"]*.5
            yaw = (0 if side<0 else 180) if lateral else (270 if side<0 else 90)
            for a,b in spans:
                yield yaw,fixed,a,b,wall["wall_id"]


def bounds(x,y,yaw,depth=DEPTH,pad=0.):
    dx,dy=turn(.0,-depth*.5,yaw)
    w,h=(HALF,depth*.5) if yaw%180==0 else (depth*.5,HALF)
    return x+dx-w-pad,y+dy-h-pad,x+dx+w+pad,y+dy+h+pad


def overlaps(a,b):
    return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]


def contacts(unit, definitions):
    for p in unit["props"]:
        if (spec:=definitions.get(p["part_id"])):
            yield from stand_points(spec,p["local_pos"],p["yaw_deg"]-unit["yaw_deg"],p["scale"])


def openings(unit):
    for wall in unit["interior_walls"]:
        for door in wall["doorways"]:
            half = door["width_m"]*.5+.23
            a,b = door["center"]-half,door["center"]+half
            lo,hi = wall["fixed_coord"]-.48,wall["fixed_coord"]+.48
            yield (a,lo,b,hi) if wall["axis"]=="X" else (lo,a,hi,b)


def options(room, runs, occupied, clearances, stock, card, entry, rng):
    a,b,_,c,d,_=room["local_aabb"]
    for yaw,fixed,lo,hi,source in runs:
        if abs(fixed-{0:d,90:a,180:b,270:c}[yaw])>.082:
            continue
        # Keep the full frame in this room, clear of the neighbouring
        # pier or cross wall, even when a wall extends into another room.
        left,right=(a,c) if yaw%180==0 else (b,d)
        l=max(left+.274,lo)+HALF
        r=min(right-.274,hi)-HALF
        if r<l:
            continue
        for t in (.5,.095,.905,.292,.708):
            center = l+(r-l)*t
            x,y = (center,fixed) if yaw%180==0 else (fixed,center)
            thin = card in DYE
            body = bounds(x,y,yaw,.123 if thin else DEPTH,.038)
            if any(overlaps(body,other) for other in occupied+clearances):
                continue
            # Prefer walls that catch the eye on crossing the threshold,
            # and the inside of the merchant's working area for wares.
            score = rng.uniform(0.,.65) - abs(t-.5)*.42
            if yaw==0:
                score+=1.28-max(.0,abs(x-entry)-2.)*.15
            if yaw==180:
                score-=.65
            if not thin:
                for sx,sy,direction in stock:
                    u,v=turn(sx-x,sy-y,-yaw)
                    if direction==yaw and v<0. and abs(v)<2.15:
                        score+=2.74-min(2.4,abs(u))
            yield score,x,y,yaw,source,body


def dress(site, units, definitions):
    panels=panel_index(site)
    count=Counter()
    for unit in units:
        if not unit["unit_id"].startswith(("medina_house_","medina_gallery_")):
            continue
        rng=Random("Kharis:"+unit["unit_id"])
        runs=list(wall_runs(unit,panels))
        occupied=list(openings(unit))
        clearances=[(x-.355,y-.355,x+.355,y+.355) for x,y,_ in contacts(unit,definitions)]
        entry=unit["flush_street_doorway"]["local_pos"][0]
        main=unit["rooms"][0]
        n=0
        for room in unit["rooms"]:
            role=room["role"]
            z=room["local_aabb"][2]+1.995
            task=TASKS.get(role)
            stock=[]
            for p in unit["props"]:
                a,b,_,c,d,top=p["local_aabb"]
                # Leave a gap above short objects as well as completely
                # rejecting overlap with full-height cabinets.
                if top>z-HEAD-.09:
                    occupied.append((a-.18,b-.18,c+.18,d+.18))
                if p["room_id"]==room["room_id"] and p["part_id"] in (
                    "arch_checkout_pos_counter","arch_cluttered_desk_gritty","mkf_tool_workbench_4m"):
                    stock.append((*p["local_pos"][:2],round(p["yaw_deg"]-unit["yaw_deg"])%360))
            dye=rng.choice(DYE)
            cards=[task or dye]
            if room is main:
                cards.append(dye if task else ("tea" if role=="home" else "atlas"))
            elif task and rng.random()<.49:
                cards=[dye]
            previous=[]
            for card in cards:
                if card in previous:
                    continue
                choices=options(room,runs,occupied,clearances,stock,card,entry,rng)
                best=max(choices,default=None)
                if not best:
                    continue
                _,x,y,yaw,host,body=best
                obj=detail("medina_mount","pp01_"+card,(x,y,z),(HALF*2,DEPTH,HEAD*2),room["room_id"])
                obj.update(local_yaw_deg=yaw,host=host)
                unit["structural_details"].append(obj)
                occupied.append((body[0]-.72,body[1]-.72,body[2]+.72,body[3]+.72))
                previous.append(card)
                n+=1
            for mat in unit["structural_details"]:
                if mat["kind"]=="floor_rug" and mat["room_id"]==room["room_id"]:
                    mat["material"]=rng.choice(RUGS)
                    sx,sy,t=mat["size_m"]
                    mat["size_m"]=[round(sx*rng.uniform(.675,1.),3),round(sy*rng.uniform(.728,1.),3),t]
            if role in ("home","tea_room","hostel_lobby","noodle_bar","diner","kitchen"):
                room["lighting"]["color_rgb"]=rng.choice(([1.,.815,.597],[1.,.762,.526],[1.,.88,.691]))
            if role in ("clinic","water_trade"):
                room["lighting"]["color_rgb"]=[.917,.975,1.]
        count["wall_fittings"]+=n
        count["fitted_adobe_buildings"]+=bool(n)
    return dict(count)
