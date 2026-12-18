"""Fit each street landing to the existing Medina landscape and paving."""
from __future__ import annotations

import json
import math

import numpy as np

from ..geom2d import OBB2D, OBBIndex
from ..kharis_medina import APPROACHES, MANIFEST, SIDECARS
from ..medina_routes import GROUND, MedinaMap, _footprints, parts_and_bounds
from ..medina_survey import SITE
from ..next_routes import transform, turn
from ..sidewalk_walks import _footprint
from . import masonry, plans


SLUG="mos_karran_medina_wall_walk_v1"
FILE=SIDECARS/(SLUG+".json")
RING=25
STREET=12.615
# Each movable object is tied to its original ID and transform at runtime.
# The seven pipes and hanging shades move back to the uninterrupted face
# of their own wall, never into the aperture of a neighbouring home.
PIPES={53624,54524,53887,53842,54146}
CANOPIES={54526,53017}
STALLS={51857,54534,55934,52569,54525,52067,52633,52316,51895,52025}


def merged():
    scene=json.loads(SITE.read_text())
    delta=json.loads((SIDECARS/APPROACHES).read_text())
    units=json.loads((SIDECARS/MANIFEST).read_text())["full_shells"]
    houses=sorted((unit for unit in units if unit["parent_part_id"]==masonry.OLD and unit.get("elevators")),
                  key=lambda unit:unit["unit_id"])
    if len(houses)!=RING:
        raise ValueError("Unexpected number of Wall Walk lift addresses")
    scene["block_part_ids"].extend(delta["additional_parts"])
    for group in ("instance_edits","stair_substitutions","roof_substitutions","foundry_arch_substitutions"):
        for index,x,y,z,row in delta.get(group, ()):
            if math.dist(scene["instances"][index][2:5],(x,y,z))>.004:
                raise ValueError("Unmatched Medina sparse edit")
            scene["instances"][index]=row
    scene["instances"].extend(delta["additional_instances"])
    for key in ("terrace_field","player_spots","npc_spots","walk_paths"):
        scene[key]=delta[key]
    return scene,houses


def assignment(places):
    # Intersperse the trades, even across district boundaries. Place the
    # guest house and its storefront by the two most accessible gates.
    styles=(1,2,4,3,0,2,5,4,3,0,5,3,0,5,1,2,4,0,3,5,1,2,0,1,4)
    return {q["unit_id"]:style for q,style in zip(places,styles)}


class Streets:
    # Use exactly the same terrain and plateau smoothing as the Medina.
    terrain_z=MedinaMap.terrain_z
    floor_z=MedinaMap.floor_z

    def __init__(self,site,houses,pieces):
        self.site=site
        self.houses=houses
        self.parts=site["block_part_ids"]
        self.rows=site["instances"]
        self.items=pieces
        self.indices={tuple(r[2:5]):i for i,r in enumerate(self.rows) if self.parts[r[0]]==masonry.OLD}
        t=site["terrace_field"]
        self.step=t["grid_res_m"]
        self.origin=(t["origin_x_m"],t["origin_y_m"])
        self.terrain=np.asarray(t["heights_m"]).reshape(t["grid_h"],t["grid_w"])
        self.stamps=[(p["x"],p["y"],p["radius_m"]+1.5,p["blend_m"],
                      math.cos(math.radians(p["yaw_deg"])),math.sin(math.radians(p["yaw_deg"])),p["z_m"])
                     for p in t["pad_plateaus"]]
        self.used=OBBIndex(9.)
        self.tiles=OBBIndex(9.)
        self.fixed=OBBIndex(9.)
        for box in _footprints(site,pieces):
            a,b,i=box.meta
            if i in STALLS|PIPES|CANOPIES:
                continue
            if box.tag in GROUND:
                if box.tag!="fs_int_floor_4m" or b<self.terrain_z(box.cx,box.cy)+1.72:
                    self.tiles.add(box)
            else:
                self.used.add(box)
        for path in site["walk_paths"]:
            for a,b in zip(path["points"],path["points"][1:]):
                self.fixed.add(_footprint(a,b,.577))
        for marker in site["npc_spots"]:
            self.fixed.add(OBB2D.create(*marker["point"][:2],.61,.61,0.))
        for q in houses:
            pos=transform(q["origin"],q["yaw_deg"],(0.,11.57,0.))
            self.fixed.add(OBB2D.create(*pos[:2],1.117,2.53,q["yaw_deg"]))

    def addresses(self):
        for q in self.houses:
            origin=q["origin"]
            yaw=q["yaw_deg"]
            i=self.indices[tuple(origin)]
            if self.rows[i][5]!=yaw:
                raise ValueError(f"Wall {i} rotated")
            def world(x,y):
                return transform(origin,yaw,(x,y,.0))[:2]
            # The porch edge has .08 m of trim above the given V4 pivot.
            # Stand well above the highest loose terrain under the floor,
            # but stay within two 16.4 cm steps of the old street.
            hill=max(self.terrain_z(*world(x,y)) for x in np.arange(-7.55,7.71,.371)
                     for y in np.arange(1.471,9.45,.373))
            sill=max(self.floor_z(*world(x,9.321)) for x in np.arange(-7.751,7.801,.257))
            street=max(self.floor_z(*world(x,y)) for x in (-.76,.0,.76) for y in (9.477,10.07,10.291))
            height=round(max(origin[2]+.186,hill+.108,sill+.104,street+.242),3)
            mark=world(0.,STREET)
            walk=mark+[round(self.floor_z(*mark),3)]
            yield i,q,origin[:2]+[height],walk

    def resite(self,index):
        row=self.rows[index]
        pid=self.parts[row[0]]
        def local(q):
            a,b=turn(row[2]-q["origin"][0],row[3]-q["origin"][1],-q["yaw_deg"])
            return math.hypot(a,b-10.)
        host=min(self.houses,key=local)
        origin=host["origin"]
        yaw=host["yaw_deg"]
        def relative(x,y,z,theta):
            r=list(row)
            r[2:6]=[*transform(origin,yaw,(x,y,z)),round((yaw+theta)%360.,3)]
            return r
        if index in PIPES:
            if not pid.startswith("mku_tangled_pipe_"):
                raise ValueError(pid)
            return relative(-3.352,-1.863,1.672,.0)
        if index in CANOPIES:
            if not pid.startswith("sh2_multilayer_"):
                raise ValueError(pid)
            return relative(-.428,11.274,.28,180.)
        if pid not in ("sh2_bazaar_salvage_stall_4m","sh2_scrap_cargo_stack","fs_water_cistern_tank",
                       "mkst_low_path_bollard_cluster_4m","mkst_street_food_synth_cart_3m"):
            raise ValueError(pid)
        scale=row[8] if len(row)>8 else 1.
        a,b,c,d,e,f=[v*scale for v in self.items[pid]["bounds"]]
        x,y=turn(row[2]-origin[0],row[3]-origin[1],-yaw)
        # Parallel or perpendicular to the market street. Minimise the
        # carry and protect every authored pavement and occupied post.
        candidates=[]
        for sign in (-1,1):
            for theta in (180.,sign*90.,.0):
                for h in range(19):
                    u=sign*(1.62+.62*h)
                    for k in range(13):
                        v=10.162+.603*k
                        cost=math.dist((x,y),(u,v))+.11*k+.102*(theta!=180.)
                        candidates.append((cost,u,v,theta))
        for cost,u,v,theta in sorted(candidates):
            r=relative(u,v,.0,theta)
            center=transform(r[2:5],r[5],((a+d)*.5,(b+e)*.5,.0))
            box=OBB2D.create(*center[:2],(d-a)*.5+.081,(e-b)*.5+.081,r[5])
            if any(self.fixed.intersecting_items(box)):
                continue
            z=[self.floor_z(x,y) for x,y in (*box.corners(),tuple(center[:2]))]
            if max(z)-min(z)>.248 or abs(z[-1]-row[4])>.526:
                continue
            r[4]=round(z[-1]-c,3)
            if any(q.meta[0]<r[4]+f+.104 and q.meta[1]>r[4]+.09 for q in self.used.intersecting_items(box)):
                continue
            self.fixed.add(box)
            return r
        raise ValueError(f"No open pavement for {pid} at {index}")


def compile_layout():
    scene,houses=merged()
    pieces=parts_and_bounds()
    streets=Streets(scene,houses,pieces)
    styles=assignment(houses)
    fits=[]
    for index,q,foot,spawn in streets.addresses():
        unit=plans.furnished(q,foot,styles[q["unit_id"]],pieces,spawn)
        fits.append(dict(instance=index,base=streets.rows[index],unit=unit))
    edits=[dict(instance=i,base=streets.rows[i],after=streets.resite(i),part=streets.parts[streets.rows[i][0]])
           for i in sorted(STALLS|PIPES|CANOPIES)]
    return dict(schema=SLUG,base_seed=scene["seed"],expected_instances=len(streets.rows),houses=fits,
                street_edits=edits),streets
