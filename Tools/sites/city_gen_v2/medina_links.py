"""Approach survey for constrained street corners in the original V4 kit."""
from __future__ import annotations

import json
import math
from pathlib import Path

from .geom2d import OBB2D, clip_poly_halfplane, poly_signed_area
from .medina_existing import link
from .medina_survey import SITE
from .next_routes import transform, turn
from .walkin_survey import ROOT, Survey, catalogue, read_triangles


PORTALS = Path(__file__).with_suffix(".json")


def measure():
    # Project each possible lane back through its actual wall opening.
    # The second door of some older shops is only a stockroom entrance.
    # Keep it only when physically connected to the exterior.
    parts = set(json.loads(SITE.read_text())["block_part_ids"])
    openings = {}
    for part in catalogue():
        pid = part["id"]
        if pid not in parts:
            continue
        source = read_triangles((ROOT/part["visual_glb"]).read_bytes())
        m = Survey(part,source)
        accepted = []
        for gate in part["portals"]:
            x,y,z = gate["pos"]
            nx,ny,nz = gate["normal"]
            if z!=0. or abs(ny)!=1.:
                continue
            limit = (part["bounds_min"][1]-.24 if ny<0 else part["bounds_max"][1]+.24)
            for shift in (0.,-.48,.48,-.85,.85,-1.23,1.23,-1.8,1.8):
                clear = gate["width_m"]-2*abs(shift)
                if clear<1.52:
                    continue
                i,j = m.grid(x+shift,y-ny*1.08)
                u,_ = m.grid(x+shift,limit)
                if m.active[i,j] and m.clearance[min(i,u):max(i,u)+1,j].min()>=.5:
                    accepted.append([round(x+shift,3),y,ny,round(clear,3)])
        openings[pid] = accepted
    PORTALS.write_text(json.dumps(openings,sort_keys=True,indent=2)+"\n")


def alternate_entry(shell,grid,lanes,index,scale):
    if shell.get("street_route"):
        return shell
    door = shell["flush_street_doorway"]
    pos,yaw = shell["origin"],shell["yaw_deg"]
    for x,y,normal,width in lanes:
        a,b = round(x*scale,3),round(y*scale,3)
        rear = normal>0.
        flip = -1. if rear else 1.
        access = grid.approach(pos,yaw+(180. if rear else 0.),a*flip,b*flip,pos[2],index,compact=True)
        if not access:
            continue
        if rear:
            for step in access[1]:
                cx,cy,h = step["local_center"]
                step["local_center"] = [-cx,-cy,h]
        # A flush crossing can be off-center inside a wide frame. Retain
        # any automatic sliding leaf at the original center and size.
        local = [a,b,0.]
        door.update(local_pos=local,world_pos=transform(pos,yaw,local),
                    world_normal=[round(v,6) for v in (*turn(0.,normal,yaw),0.)],
                    width_m=round(width*scale,3))
        return link(shell,access)
    return shell


def grouped_rows(rows,parts,i,venue):
    # Contiguous assembly emitted by the V4 kit. Preserve the accompanying
    # rooftop dish on the same footing as the panel it rests on.
    end = i+1+venue["interior_overlays_count"]
    while end<len(rows) and parts[rows[end][0]].startswith("fs_roof_"):
        end += 1
    if end<len(rows) and parts[rows[end][0]]=="fs_comms_dish_scrap" and math.dist(rows[i][2:4],rows[end][2:4])<8.:
        end += 1
    return range(i,end)


def _intersection(fixed,other):
    poly = other.corners()
    for ax,ay,d in ((fixed.ux,fixed.uy,fixed.hx),(fixed.vx,fixed.vy,fixed.hy)):
        for s in (-1.,1.):
            poly = clip_poly_halfplane(poly,(fixed.cx-s*d*ax,fixed.cy-s*d*ay),(ax*s,ay*s))
    return abs(poly_signed_area(poly)) if len(poly)>2 else 0.


def orient_unserved(site,grid,pieces,survey,venues,lanes):
    """Allow a blocked storefront to face another public side of its own lot.

    Preserve the original pivot and floor and rotate the entire assembly.
    Reject a candidate if the new projection consumes a neighboring parcel
    or the pavement crosses the floor.
    """
    rows = site["instances"]
    parts = site["block_part_ids"]
    changed = set()
    count = 0
    for i,row in enumerate(rows):
        pid = parts[row[0]]
        if pid not in survey:
            continue
        venue = venues[pid,*row[2:4]]
        scale = row[8] if len(row)>8 else 1.
        origin,yaw = row[2:5],row[5]
        ox,oy,_ = survey[pid]["entries"][0]["pos"]
        if grid.approach(origin,yaw,ox*scale,oy*scale,origin[2],i):
            continue
        if any(grid.approach(origin,yaw if ny<0 else yaw+180.,-x*ny*scale,-y*ny*scale,origin[2],i,compact=True)
               for x,y,ny,width in lanes[pid]):
            continue
        group = grouped_rows(rows,parts,i,venue)
        a,b,z0,c,d,z1 = [k*scale for k in pieces[pid]["collision"][0]]
        def body(angle):
            p = transform(origin,angle,(.5*(a+c),.5*(b+d),0.))
            return OBB2D.create(*p[:2],.5*(c-a),.5*(d-b),angle)
        old = body(yaw)
        for da in (180.,90.,-90.):
            facing = (yaw+da)%360.
            new = body(facing)
            if any(t.meta[1]>origin[2]-.014 for t in grid.tiles.intersecting_items(new)):
                continue
            if any(grid.terrain_z(x,y)>origin[2]-.022 for x,y in new.corners()):
                continue
            if any(o.meta[2] not in group and o.meta[0]<origin[2]+z1 and o.meta[1]>origin[2]+.13
                   and _intersection(new,o)>_intersection(old,o)+.08 for o in grid.scene.intersecting_items(new)):
                continue
            route = grid.approach(origin,facing,ox*scale,oy*scale,origin[2],i)
            if not route:
                continue
            for k in group:
                item = rows[k]
                x,y = turn(item[2]-origin[0],item[3]-origin[1],da)
                item[2:4] = [round(origin[0]+x,3),round(origin[1]+y,3)]
                item[5] = round((item[5]+da)%360.,3)
                changed.add(k)
            count += 1
            break
    return changed,count


if __name__=="__main__":
    measure()

