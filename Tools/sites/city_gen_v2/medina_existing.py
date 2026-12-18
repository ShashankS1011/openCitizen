"""Connect the pre-furnished buildings without replacing the original shells."""

from __future__ import annotations

from types import SimpleNamespace

from .baked_furniture import stand_points
from .geom2d import OBB2D
from .medina_rooms import JARS, LAMP, TABLE, TEA, TERMINAL, direction
from .medina_routes import ARCH, detail
from .next_interiors import _unit
from .next_routes import blocked, transform


def link(shell, access):
    if access:
        route, steps = access
        shell["street_sidewalk_spawn"] = route[0]
        shell["street_route"] = route
        shell["structural_details"].extend(steps)
    return shell


def shop(row, part, index, venue, cell, survey, grid, definitions):
    """Apply the original building scale to surveyed *embedded* furniture."""
    building = SimpleNamespace(part_id=part, building_id=index, district_id=venue["district"])
    entry = survey["entries"][0]
    shell = _unit(building,row,survey,entry)
    pos, yaw = shell["origin"], shell["yaw_deg"]
    scale = row[8] if len(row)>8 else 1.
    def scaled(v):
        return [round(x*scale,3) for x in v]

    uid = f"medina_shop_{index:05d}"
    shell.update(unit_id=uid, parent_shell_id=uid, planet_theme="arid_frontier",
                 neighborhood_name=cell["name"], wealth=cell["wealth"], seediness=cell["seediness"],
                 street_name=venue["display_name"], structural_details=[], interior_walls=[],
                 footprint_m=scaled(shell["footprint_m"]), theme="desert_bazaar")
    door = shell["flush_street_doorway"]
    for frame in [door,*shell["interior_doors"]]:
        frame["local_pos"] = scaled(frame["local_pos"])
        frame["world_pos"] = transform(pos,yaw,frame["local_pos"])
        for key in ("width_m","height_m"):
            frame[key] = round(frame[key]*scale,3)
        if "door_id" in frame:
            frame["door_id"] = uid+"_door"
    for room in shell["rooms"]:
        room["local_aabb"] = scaled(room["local_aabb"])
    props = []
    for prop in shell["props"]:
        if prop["category"]!="embedded":
            continue
        prop["local_pos"] = scaled(prop["local_pos"])
        prop["world_pos"] = transform(pos,yaw,prop["local_pos"])
        prop["scale"] = round(prop["scale"]*scale,4)
        prop["prop_id"] = uid+f"_s{len(props)}"
        # The Mos variant layers independent market stalls and equipment
        # over the stock kit. Do not register a seat behind a new cabinet.
        desc = definitions[prop["part_id"]]
        stands = stand_points(desc,prop["world_pos"],prop["yaw_deg"],prop["scale"])
        if any(blocked(grid.scene, OBB2D.create(x,y,.33,.33,0), z+.16,z+2.,index) for x,y,z in stands):
            continue
        props.append(prop)
    shell["props"] = props
    dx,dy,z = door["local_pos"]
    return link(shell,grid.approach(pos,yaw,dx,dy,pos[2]+z,index))


def cantina(h, venue, cell, grid):
    """An L-shaped upper landing for the actual 16-tread adobe stair."""
    uid = f"medina_cantina_{h.index:05d}"
    pos,yaw = h.center,h.yaw
    # When the main arch is blocked by an existing stall, the west arch
    # leads to the same bar. Its +X coordinate in this frame faces -Y.
    dx,dy = h.dx, -.5*h.depth
    door_yaw = yaw
    access = grid.approach(pos,yaw,dx,dy,pos[2]+.035)
    if not access:
        west = grid.approach(pos,yaw-90.,-2.,-8.,pos[2]+.035)
        if west:
            access = west
            dx,dy,door_yaw = -8.,2.,yaw-90.
            for step in west[1]:
                a,b,c = step["local_center"]
                u,v,w = step["size_m"]
                step.update(local_center=[b,-a,c],size_m=[v,u,w])
    door = [dx,dy,.035]
    # The detached V4 stair, rooftop aerial and bar stay in place. Give
    # the upper doorway a floor without covering the lower stair flight.
    details = [
        detail("medina_floor","sandstone",(2.5,1.956,3.51),(4.94,3.93,.18)),
        detail("medina_floor","sandstone",(6.433,2.961,3.51),(2.93,1.92,.18)),
        detail("medina_floor","sandstone",(2.015,-1.96,3.51),(3.97,3.94,.18)),
        detail("medina_parapet","adobe",(.155,-1.96,4.115),(.21,3.93,1.03)),
        detail("medina_parapet","adobe",(2.03,-3.813,4.115),(3.94,.24,1.03)),
        detail("medina_parapet","adobe",(4.835,.98,4.115),(.21,2.04,1.03)),
        detail("medina_parapet","adobe",(4.414,.055,4.115),(.92,.22,1.03)),
        detail("floor_rug","terracotta_kilim_rug",(-5.3,-1.57,.02),(3.46,2.55,.027),"tea"),
        detail("floor_rug","woven_wool_rug",(2.5,2.,3.62),(2.74,2.85,.027),"loft"),
    ]
    rooms = []
    for name,role,z,rect in (("tea","cantina",0.,[-7.72,-3.72,7.72,3.72]),
                            ("loft","dispatch",3.6,[.18,.2,4.74,3.76]),
                            ("landing","landing",3.6,[4.91,2.,7.86,3.79])):
        a,b,c,d = rect
        rooms.append({"room_id":name, "role":role, "floor_idx":int(z>0.),
                      "local_aabb":[a,b,z,c,d,round(z+3.34,3)],
                      "lighting":{"color_rgb":[1.,.71,.43],"lumens":4350 if z==0 else 1500}})
    props = []
    # Registered bar, booth and workbench already exist as site instances.
    # The serving aisle stays clear between the new tables and the counter.
    for part,x,y,z,angle in ((TEA,-5.36,-1.57,0.,0.),(TABLE,2.17,-1.71,0.,0.),
                              (JARS,-7.01,-2.61,0.,10.),(TERMINAL,.44,2.36,3.6,90.),
                              (LAMP,.68,3.28,3.6,180.),(JARS,4.,.86,3.6,0.)):
        p = [x,y,z]
        world = transform(pos,yaw,p)
        if z==0. and blocked(grid.scene, OBB2D.create(*world[:2],.92,.81,yaw),
                             pos[2]+.14,pos[2]+1.42):
            continue
        props.append({"prop_id":uid+f"_p{len(props)}","part_id":part,"category":"furniture",
                      "room_id":"loft" if z else "tea","floor_idx":int(z>0.),
                      "scale":1.,"local_pos":p,"world_pos":world,"yaw_deg":round((yaw+angle)%360.,3)})
    # Ground-level service already has an exterior bartender post.
    shell = {"unit_id":uid, "parent_shell_id":uid, "parent_part_id":ARCH,
             "archetype":"kharis_domed_tea_house", "street_name":venue["display_name"],
             "planet_theme":"arid_frontier", "district":venue["district"], "theme":"desert_bazaar",
             "neighborhood_name":cell["name"],"wealth":cell["wealth"],"seediness":cell["seediness"],
             "origin":pos, "yaw_deg":yaw, "floor_count":2, "footprint_m":[16.,8.,7.2],
             "flush_street_doorway":{"local_pos":door, "world_pos":transform(pos,yaw,door),
                                      "width_m":1.9, "height_m":2.5, "world_normal":direction(door_yaw)},
             "rooms":rooms,"props":props, "interior_walls":[], "interior_doors":[],
             "structural_details":details}
    return link(shell,access)
