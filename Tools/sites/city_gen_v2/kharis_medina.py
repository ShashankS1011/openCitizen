"""Publish the optional, measured Mos Karran interiors and approach overlay.

Run from the project root with
    python3 -m Tools.sites.city_gen_v2.kharis_medina

The V4 city report and legacy sidecar are source assets. This command never
overwrites them. Refresh the committed shanty and CDI measurements after a
kit change with the medina_survey and walkin_survey modules respectively.
"""

from __future__ import annotations

import argparse
from collections import Counter
import json
import math
from pathlib import Path

from scipy.spatial import cKDTree

from . import medina_drydock
from .medina_balconies import BalconyStreet
from .medina_links import PORTALS, alternate_entry, grouped_rows, orient_unserved
from .neighbours import souk
from .medina_market import free_bazaar_aisle, gallery_detail, new_merchants, service_roofs, vary_roofline
from .medina_existing import cantina, link, shop
from .medina_land import town_grade
from .medina_rooms import FitOut
from .medina_routes import MedinaMap, parts_and_bounds, reorient_entrance
from .medina_streets import clear_stoops, market_life, public_walks, spread_walks
from .medina_survey import SITE
from .next_routes import SURVEY, transform, turn
from .public_places.medina_layout import dress
from .public_places.wellhouse import upgrade
from .walkin_survey import INTERACTIONS


SLUG = "mos_karran_medina_v1"
SIDECARS = SITE.parent/"CityInteriors"
LEGACY = SIDECARS/"mos_karran_v4_interior_manifest_v2.json"
MANIFEST = SLUG+"_interior_manifest_v2.json"
APPROACHES = SLUG+"_approaches.json"


def _anchors(site, shells):
    spots = site["player_spots"]
    bazaar = spots["bazaar_entry"]["point"]
    groups = ("spice_shop","tea_room","home","repair_workshop","clinic","noodle_bar","book_shop",
              "water_trade","hostel_lobby","domed_tea_house")
    for program in groups:
        units = [q for q in shells if q["archetype"]=="kharis_"+program and q.get("street_route")]
        if not units:
            continue
        def cost(q):
            return (math.dist(q["origin"],bazaar) + 12.*(3-len(q["rooms"])) +
                    .5*len(q["street_route"]) - 1.5*len(q["props"]))
        unit = min(units,key=cost)
        yaw = unit["yaw_deg"]
        door = unit["flush_street_doorway"]
        x,y,z = door["local_pos"]
        nx,ny,_ = door["world_normal"]
        if program=="domed_tea_house":
            # Step up on the customer side, short of the stools. The
            # actor is on the other side of the raised worktop.
            x,y,z = -1.778,.379,.0
            facing = (*turn(.133,.991,yaw),0.)
            spots["medina_upper_landing"] = {"point":transform(unit["origin"],yaw,(6.,2.91,3.6)),
                                              "facing":[*turn(-1.,-.22,yaw),0.],"note":unit["unit_id"]}
        else:
            y += .82
            z = unit["rooms"][0]["local_aabb"][2]
            facing = (-nx,-ny,0.)
        spots["medina_"+program] = {"point":transform(unit["origin"],yaw,(x,y,z)),
                                   "facing":[round(v,5) for v in facing],"note":unit["unit_id"]}
        spots["medina_"+program+"_entry"] = {"point":unit["street_sidewalk_spawn"],
                                             "facing":[-nx,-ny,0.],"note":unit["unit_id"]}


def build():
    site = json.loads(SITE.read_text())
    legacy = json.loads(LEGACY.read_text())
    if site["version"]!="mos_karran_v4" or site["name"]!="mos_karran":
        raise ValueError("Refresh the survey against this version of Kharis first")
    rows = site["instances"]
    old = [r[2:5] for r in rows]
    pieces = parts_and_bounds()
    survey = json.loads(SURVEY.read_text())
    definitions = {p["part_id"]:p for p in json.loads(INTERACTIONS.read_text())["props"]}
    houses, moved, stats = town_grade(site,pieces)
    cleared = clear_stoops(site,pieces,houses,survey)
    moved.update(cleared)
    stats["resited_market_props"] = len(cleared)

    # Finish all structural and paving changes before measuring public
    # routes or assigning a street address to any of the new shops.
    street = BalconyStreet(site,houses)
    street.connect()
    street.lower_trim(pieces)
    free_bazaar_aisle(street,MedinaMap(site,pieces,houses))
    roof_ids = vary_roofline(street,houses,pieces)
    stats["roof_substitutions"] = len(roof_ids)
    grid = MedinaMap(site,pieces,houses)
    lanes = json.loads(PORTALS.read_text())
    venues = {(u["archetype"], *u["centre"][:2]):u for u in site["enterable"].values()}
    # A dish can be the last row of a roof assembly, outside its main
    # façade. Lift it with its base before turning the assembled building.
    for i,r in enumerate(rows):
        pid = site["block_part_ids"][r[0]]
        if pid not in survey:
            continue
        k = grouped_rows(rows,site["block_part_ids"],i,venues[pid,*r[2:4]])[-1]
        if i in moved and site["block_part_ids"][rows[k][0]]=="fs_comms_dish_scrap":
            rows[k][4] = round(rows[k][4]+r[4]-old[i][2],3)
            moved.add(k)
    turned,count = orient_unserved(site,grid,pieces,survey,venues,lanes)
    moved.update(turned)
    stats["turned_public_frontages"] = count
    street.clear_shop_floors(grid)
    street.fit_stairs(grid)
    stats.update(gallery_detail(street,grid))
    stats.update(service_roofs(street,grid,pieces))
    moved.update(street.edits)
    paths,_ = public_walks(site,MedinaMap(site,pieces,houses),survey)
    roofs = street.public_paths()
    site["walk_paths"] = spread_walks(site,paths,roofs)
    # Strollers are assigned to 14 walks at a fixed stride. Give one
    # pair the complete circuit on both sides of the upper street.
    ring = site["walk_paths"].index(roofs[0])
    swap = 8*(len(site["walk_paths"])//14)
    site["walk_paths"][ring],site["walk_paths"][swap] = site["walk_paths"][swap],site["walk_paths"][ring]
    stats.update(landed_street_spans=len(paths), retained_rooftop_trails=len(roofs))
    grid = MedinaMap(site,pieces,houses)

    # Preserve every working vertical transit building, along with its
    # original validation data, doors, lift stops, cabs and smart stations.
    towers = {e["shaft_id"].split("_elev")[0] for e in legacy["elevators"]}
    shells = [q for q in legacy["full_shells"] if q["unit_id"] in towers]
    seeds = [q for q in legacy["interior_seed_manifest"] if q["unit_id"] in towers]
    if len(shells)!=len(towers):
        raise ValueError("Missing a legacy elevator building")
    taverns = [u for u in venues.values() if u["archetype"]=="fs_native_domed_cantina_16m"]
    cells = site["micro_neighborhood_field"]["cells"]
    centers = cKDTree([q["centre"][:2] for q in cells])
    districts = cKDTree([q["centre"][:2] for q in site["districts"]])
    def cell(p):
        return cells[centers.query(p[:2])[1]]
    for i,row in enumerate(rows):
        pid = site["block_part_ids"][row[0]]
        if pid not in survey:
            continue
        venue = venues[pid,*row[2:4]]
        unit = shop(row,pid,i,venue,cell(row[2:4]),survey[pid],grid,definitions)
        shells.append(alternate_entry(unit,grid,lanes[pid],i,row[8] if len(row)>8 else 1.))
    changed_fronts = 0
    for h in houses:
        c = cell(h.center)
        if h.cantina:
            venue = min(taverns,key=lambda q:math.dist(h.center,q["centre"]))
            assert math.dist(h.center,venue["centre"])<.06
            shells.append(cantina(h,venue,c,grid))
        elif grid.floor(h):
            connection = grid.approach(h.center,h.yaw,h.dx,-h.depth*.5,h.center[2]+h.floor)
            panel_id = None
            if not connection:
                frontage = reorient_entrance(site,grid,h)
                if not frontage:
                    continue
                h,connection,panel_id = frontage
            district = site["districts"][districts.query(h.center[:2])[1]]["id"]
            unit = FitOut(pieces,definitions,h,c).finish(district,c,grid.scene,[])
            if unit:
                if panel_id is not None:
                    panel,door = rows[panel_id],rows[h.index]
                    panel[2:6],door[2:6] = door[2:6],panel[2:6]
                    moved.update((h.index,panel_id))
                    changed_fronts += 1
                shells.append(link(unit,connection))

    stats["reoriented_frontages"] = changed_fronts
    stats.update(market_life(site,grid,shells))
    _anchors(site,shells)
    upper = street.rooms_on_deck(pieces,definitions,cell,grid)
    shells.extend(upper)
    street.markers()
    stats.update(new_merchants(street,grid,shells,definitions))
    souk(site)
    stats.update(dress(site,shells,definitions))
    stats.update(gallery_shops=len(upper), gallery_flights=len(street.flights),
                 gallery_bridges=len(street.crossings), additional_instances=len(rows)-len(old))
    route_count = sum(bool(q.get("street_route")) for q in shells)
    new = [q for q in shells if q["unit_id"].startswith("medina_")]
    stats.update(authored_venues=len(venues), matched_adobe_perimeters=len(houses),
                 new_furnished_homes_and_shops=len(new)-len(venues), checked_street_routes=route_count,
                 smart_positions=sum(len(definitions.get(p["part_id"],{}).get("slots",()))
                                     for q in new for p in q["props"]),
                 loft_landings=len(taverns),
                 operable_doors=sum(not d["is_open_arch"] for q in new for d in q["interior_doors"]))
    if (route_count<1200 or len(new)<1200 or stats["native_hosts_behind_bar"]<40
            or len(upper)!=24 or len(street.flights)!=6 or len(street.crossings)!=2):
        raise ValueError(f"Unexpected Medina coverage {stats}")
    summary = {"city_name":site["name"], "city_title":site["title"], "city_version":SLUG,
               "planet_theme":"arid_frontier", "reported_total_buildings":site["counts"]["total_buildings"],
               "exterior_shells_detected":len(houses)+len(venues)-len(taverns)+len(towers),
               "exterior_shells_matched":len(shells), "matched_building_units":len(shells),
               "tier1_seed_manifest_count":len(seeds),"tier2_full_shells_count":len(shells),
               "canonical_elevators_emitted":len(legacy["elevators"]),
               "archetype_breakdown":dict(Counter(q["archetype"] for q in shells)),
               "validation":{"passed":True,**stats}}
    for key in ("rooms","interior_walls","interior_doors","structural_details","props"):
        summary["total_"+key] = sum(len(q[key]) for q in shells)
    output = {"schema":legacy["schema"],"engine":"city_gen_v2.kharis_medina",
              "summary":summary,"elevators":legacy["elevators"],"interior_seed_manifest":seeds,
              "full_shells":shells}
    # Overlay changes must be unambiguous. A row can have one transform
    # edit or one validated substitution. New rows follow all V4 indices.
    if len(moved | set(street.stair_ids) | set(roof_ids))!=len(moved)+len(street.stair_ids)+len(roof_ids):
        raise ValueError("Conflicting V4 substitutions")
    delta = {"base_version":site["version"],"base_seed":site["seed"],"expected_instances":len(old),
             "stair_substitutions":[[i,*old[i],rows[i]] for i in sorted(street.stair_ids)],
             "roof_substitutions":[[i,*old[i],rows[i]] for i in roof_ids],
             "additional_parts":street.parts[len(site["blocks"]):],
             "additional_instances":rows[len(old):],
             "instance_edits":[[i,*old[i],rows[i]] for i in sorted(moved)],
             "terrace_field":site["terrace_field"],"player_spots":site["player_spots"],
             "seeded_staff_count":site["seeded_staff_count"],
             "npc_spots":site["npc_spots"],"walk_paths":site["walk_paths"]}
    delta["wellhouse_v1"]=upgrade(rows,site["block_part_ids"],shells,pieces)
    medina_drydock.connect(site,grid,delta)
    return output,delta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir",type=Path,default=SIDECARS)
    out = parser.parse_args().out_dir
    out.mkdir(parents=True,exist_ok=True)
    manifest,delta = build()
    for path,payload in ((out/APPROACHES,delta),(out/MANIFEST,manifest)):
        path.write_text(json.dumps(payload,separators=(",",":"),allow_nan=False)+"\n")
        print(f"{path}  {path.stat().st_size:,} bytes")
    print(json.dumps(manifest["summary"]["validation"],indent=2))


if __name__=="__main__":
    main()
