"""Finish public places against actual street triangles and prop footprints.

The road graph supplies approximate curb positions. Its height alone cannot
support a bench at the transition between a sloping road, raised garden and
flat terrace. Fit each piece before routing people around it. Decorative
facade, overhead and trench fittings intentionally remain at authored Z.
"""

from __future__ import annotations

from collections import Counter
import json
import math
from random import Random

import numpy as np
from scipy.spatial import cKDTree

from .baked_furniture import stand_points
from .city_profile import REGISTRY_PATH
from .geom2d import OBB2D, OBBIndex, obb_inside_poly
from .next_routes import SURVEY, blocked, footprint_index, transform
from .sidewalk_walks import _footprint
from .street_surface import StreetNetwork
from .surface_validation import surface_delta, tiles
from .walkin_survey import INTERACTIONS


TREE = "mkhs_sculpted_olive_tree_planter_3m"
GRATE = "mkst_tree_grate_planter_bed_4m"
BENCH = "mkf_civic_planter_bench_4m"
DIRECTORY = "mkst_neighborhood_holo_map_kiosk_3m"
SHELTER = "mktr_platform_bench_and_shelter_6m"
LAMP = "mkst_tall_civic_streetlamp_7m"
OTHER_GROUND = {
    "mkst_solar_shade_pergola_6m", "mkst_cafe_bistro_patio_set_3m",
    "mkst_low_path_bollard_cluster_4m", "mkhs_tiered_marble_fountain_6m",
    "mktr_ticket_holo_kiosk_2m", "mkf_awning_membrane_civic_4m",
    "mku_battered_concrete_bollard_row_4m", "mku_blackmarket_stall_canopy_4m",
    "mku_alley_steam_chimney_4m", "mku_dripping_condenser_unit_2m",
    "mkst_street_food_synth_cart_3m",
}
# Retain the larger canopy along boulevards. Mix ornamental species on side
# streets and give lay-bys actual services as well as sheltered seats.
COMMON = {
    TREE: ("mkf_sculpted_planter_tree", "mkl_potted_palm_planter"),
    GRATE: ("mkhs_botanical_glass_terrarium_3m", "mkf_sculpted_planter_tree", "mkl_potted_palm_planter"),
    BENCH: ("mkl_atrium_planter_bench_4m", "mkst_civic_water_fountain_dispenser_2m"),
    SHELTER: ("mkst_terraced_flowerbed_divider_6m", "mkst_parcel_drop_locker_bank_4m",
              "mkst_terraced_amphitheater_bench_6m"),
    DIRECTORY: ("mkl_holo_directory_kiosk", "mktr_emergency_comm_pillar_2m", "mkl_recycling_compactor_bin"),
}
LOCAL = {
    "maritime_harbor": {
        GRATE: ("mkf_sculpted_planter_tree", "mkf_aeroponic_foliage_cluster"),
        DIRECTORY: ("mkvm_dock_shore_power_pedestal_2m", "mktr_charging_dock_bollard_2m"),
        SHELTER: ("mkst_smart_recycling_compactor_2m", "mkst_public_comm_booth_pod_3m"),
    },
    "east_foundry": {
        GRATE: ("mkf_water_cistern_pod", "mkst_fire_suppression_hydrant_pylon_2m"),
        DIRECTORY: ("mku_worn_holo_menu_board_2m", "mku_grimy_vending_kiosk_2m"),
        SHELTER: ("mku_alley_dumpster_compactor_3m", "mku_industrial_air_scrubber_3m"),
    },
    "neon_underworld": {
        DIRECTORY: ("mku_grimy_vending_kiosk_2m", "mku_worn_holo_menu_board_2m"),
        SHELTER: ("mku_noodle_bar_counter_4m", "mku_alley_dumpster_compactor_3m"),
        BENCH: ("mkvm_alley_folding_noodle_table_2m", "mku_metal_milk_crate_stack_1m"),
    },
    "capitol_civic": {
        GRATE: ("mkhs_holo_art_pedestal_2m", "mkhs_botanical_glass_terrarium_3m"),
        DIRECTORY: ("mkhs_brass_wayfinding_monolith_3m", "mkl_holo_directory_kiosk"),
        SHELTER: ("mkhs_curved_velvet_lounge_sofa_4m", "mkst_terraced_amphitheater_bench_6m"),
    },
    "grand_starport": {
        DIRECTORY: ("mktr_charging_dock_bollard_2m", "mktr_emergency_comm_pillar_2m"),
        BENCH: ("mkl_atrium_planter_bench_4m", "mkl_vending_dispenser_unit"),
        SHELTER: ("mktr_transit_route_map_wall_4m", "mkst_public_comm_booth_pod_3m"),
    },
}


class StreetKit:
    def __init__(self, site):
        self.site = site
        self.index = {pid: i for i, pid in enumerate(site["block_part_ids"])}
        self.palette = site["palette_names"].index("arden_urban_street")
        master = json.loads(REGISTRY_PATH.read_text())
        self.parts = {p["id"]: (k["ue_content_folder"], p["bounds_min"], p["bounds_max"])
                      for k in master["modular_kits"] for p in k["parts"] if p.get("bounds_min")}
        self.defs = {p["part_id"]: p for p in json.loads(INTERACTIONS.read_text())["props"]}

    def key(self, pid):
        if pid not in self.index:
            folder = self.parts[pid][0]
            self.index[pid] = len(self.index)
            self.site["blocks"].append(f"{folder}/SM_{pid}.SM_{pid}")
            self.site["block_part_ids"].append(pid)
        return self.index[pid]

    def footprint(self, pid, pos, yaw, index, pad=0.):
        _, lo, hi = self.parts[pid]
        x, y, _ = transform(pos, yaw, ((lo[0]+hi[0])*.5, (lo[1]+hi[1])*.5, 0.))
        return OBB2D.create(x, y, (hi[0]-lo[0])*.5+pad, (hi[1]-lo[1])*.5+pad,
                            yaw, tag=pid, meta=(pos[2]+lo[2], pos[2]+hi[2], index))

    def count(self):
        self.site["counts"].update(total_instances=len(self.site["instances"]), unique_blocks=len(self.index))


def _feet(pid, lo, hi):
    # Do not build a plinth wider than a lamp's shaft or the planter
    # supporting a tree with a broad canopy.
    if pid == LAMP:
        return -.31, -.31, .31, .31
    if pid in (TREE, "mkf_sculpted_planter_tree", "mkl_potted_palm_planter"):
        return -.84, -.84, .84, .84
    return lo[0], lo[1], hi[0], hi[1]


def finish_curbs(site, geometry, profile, kit, curb_rows):
    """Measure five bearing points and level the base on local inclines."""
    rows, parts = site["instances"], site["block_part_ids"]
    rng = Random(site["seed"] + 740)
    districts = site["districts"]
    district_ids = cKDTree([d["center"] for d in districts]).query([r[2:4] for r in rows])[1]
    props, points = {}, []
    for i, row in enumerate(rows):
        pid = old = parts[row[0]]
        if pid not in COMMON and pid != LAMP and pid not in OTHER_GROUND:
            continue
        if pid in COMMON and rng.random() < (.43 if pid in (DIRECTORY, SHELTER) else .28):
            zone = LOCAL.get(districts[district_ids[i]]["id"], {})
            pid = rng.choice(zone[old] if old in zone and rng.random() < .68 else COMMON[old])
        _, lo, hi = kit.parts[pid]
        a, b, c, d = _feet(pid, lo, hi)
        props[i] = (pid, (a, b, c, d))
        points.extend(transform(row[2:5], row[5], (x, y, 0.)) for x, y in
                      ((0., 0.), (a, b), (a, d), (c, b), (c, d)))

    # Keep a lamp off a building or elevated train entrance even when
    # the graph's nominal 4.4 m by 1.9 m placement mask would fit.
    static = footprint_index(site, profile, json.loads(SURVEY.read_text()))
    scene = OBBIndex(32)
    for obj in static.items:
        if obj.meta[2] not in props:
            scene.add(obj)
    chunks = geometry["chunks"]
    surfaces = {"chunks": [dict(chunk, rail_splines=[], rail_decks=[]) for chunk in chunks]}
    probes = surface_delta(points, tiles(surfaces, StreetNetwork(chunks)), below=1.85, above=1.85)
    rejected = set()
    measures = Counter()
    for (i, (pid, feet)), delta in zip(props.items(), probes.reshape(-1, 5)):
        row = rows[i]
        z_min, z_max = float(np.min(delta)), float(np.max(delta))
        if not math.isfinite(z_min) or z_max-z_min > .31:
            rejected.add(i)
            measures["unsupported"] += 1
            continue
        relief = z_max-z_min
        shim = relief > .068
        old_z = row[4]
        z = old_z + (z_max + .018 if shim else (z_max+z_min)*.5)
        row[4] = round(z - kit.parts[pid][1][2], 3)
        footprint = kit.footprint(pid, row[2:5], row[5], i, .062)
        if blocked(scene, footprint, footprint.meta[0]+.06, footprint.meta[1]):
            rejected.add(i)
            measures["overlaps"] += 1
            continue
        scene.add(footprint)
        if shim:
            a, b, c, d = feet
            p = transform(row[2:5], row[5], (a-.04, (b+d)*.5, 0.))
            q = transform(row[2:5], row[5], (c+.04, (b+d)*.5, 0.))
            tile = min(chunks, key=lambda ch: math.dist(ch["origin"][:2], p[:2]))
            tile.setdefault("plinths", []).append([p, q, round((d-b)*.5+.04, 3), round(relief+.10, 3)])
            measures["plinths"] += 1
        if parts[row[0]] != pid:
            row[0], row[1] = kit.key(pid), kit.palette
            measures["district_variants"] += 1
        if abs(old_z-row[4]) > .08:
            measures["levelled"] += 1
        measures["placed"] += 1
    live = Counter(parts[rows[i][0]] for i in curb_rows if i not in rejected)
    data = site["stage5_curb_alignment_report"]
    data.update(proposed_curb_furniture=data["total_curb_furniture"],
                total_curb_furniture=sum(live.values()), bus_stop_shelters=live[SHELTER],
                streetlamps=live[LAMP], civic_benches=live[BENCH]+live["mkl_atrium_planter_bench_4m"],
                holo_kiosks=live[DIRECTORY]+live["mkl_holo_directory_kiosk"]+live["mktr_ticket_holo_kiosk_2m"])
    rows[:] = [r for i, r in enumerate(rows) if i not in rejected]
    kit.count()
    return dict(measures)


# A public frontage has a principal activity, with a smaller accent to its
# side. The double-sided vendor counters require a usable space behind them.
FOOD = (
    "mkf_padded_booth_table_4m", "mkf_street_kiosk_counter_4m", "mkst_cafe_bistro_patio_set_3m",
    "mkhs_upscale_cocktail_bar_4m", "mkf_catenary_awning_4m",
)
WORK = (
    "mkf_tool_workbench_4m", "mkvm_alley_crate_barrel_alcove_3m", "mkf_strapped_cargo_cluster",
    "mku_industrial_air_scrubber_3m", "mkst_parcel_drop_locker_bank_4m",
)
CIVIC = (
    "mkst_kinetic_plaza_wind_sculpture_5m", "mkhs_gilded_astrolabe_sculpture_4m",
    "mkhs_reflecting_pool_jet_basin_4m", "mkhs_luxury_terrace_pergola_6m",
    "mkhs_botanical_glass_terrarium_3m", "mkst_terraced_amphitheater_bench_6m",
)
SERVICES = (
    "mkst_public_comm_booth_pod_3m", "mkl_holo_directory_kiosk", "mkst_smart_recycling_compactor_2m",
    "mkst_parcel_drop_locker_bank_4m", "mkl_vending_dispenser_unit", "mkst_civic_water_fountain_dispenser_2m",
)
LATE = (
    "mku_noodle_bar_counter_4m", "mku_grimy_vending_kiosk_2m", "mkvm_alley_folding_noodle_table_2m",
    "mkvm_alley_crate_barrel_alcove_3m", "mku_corrugated_alley_awning_4m",
)
CARGO = ("mkf_cable_reel_and_hoses", "mkst_fire_suppression_hydrant_pylon_2m",
         "mku_metal_milk_crate_stack_1m", "mkl_recycling_compactor_bin")
DETAILS = ("mkf_aeroponic_foliage_cluster", "mkhs_holo_art_pedestal_2m", "mkhs_brass_wayfinding_monolith_3m",
           "mkl_recycling_compactor_bin", "mkf_street_lamp_arch_4m")
BANNERS = ("mkhs_ceremonial_banner_pylon_6m", "mkhs_brass_wayfinding_monolith_3m", "mkhs_holo_art_pedestal_2m")
NEON = ("mku_worn_holo_menu_board_2m", "mku_metal_milk_crate_stack_1m", "mkf_holo_bounty_jukebox")
NEIGHBOURHOOD = {
    "capitol_civic": (CIVIC, CIVIC, FOOD, SERVICES), "maritime_harbor": (WORK, FOOD, SERVICES),
    "neon_underworld": (LATE, LATE, WORK, FOOD), "east_foundry": (WORK, WORK, LATE, SERVICES),
    "hillside_oldtown": (FOOD, LATE, SERVICES), "grand_starport": (WORK, SERVICES, FOOD),
}
PREFERRED = {
    "CANTINA": FOOD, "BAKERY": FOOD, "DINER": FOOD, "BREWERY": FOOD, "REPAIR": WORK,
    "YARD": WORK, "WORKS": WORK, "DOCKS": WORK, "EXCHANGE": LATE, "NOODLES": LATE,
    "COURTS": CIVIC, "GUILD": CIVIC, "ARCHIVE": CIVIC, "EMBASSY": CIVIC, "HOTEL": CIVIC,
}


def _busy_places(site, geometry, venues):
    lanes = OBBIndex(20)
    for b, row, survey, entry, path, distance in venues:
        for p, q in zip(path, path[1:]):
            lanes.add(_footprint(p, q, .89))
    for route in site["walk_paths"]:
        points = route["points"]
        for p, q in zip(points, points[1:]+points[:1]):
            lanes.add(_footprint(p, q, .91))
    for spot in site["npc_spots"] + list(site["player_spots"].values()):
        lanes.add(OBB2D.create(*spot["point"][:2], 1., 1., 0.))
    for chunk in geometry["chunks"]:
        for link in chunk["terrace_access"]:
            lanes.add(_footprint(link["terrace"], link["pavement"], .5*link["width_m"]+.4))
        for link in chunk["interchange_links"]:
            lanes.add(_footprint(link["p0"], link["p1"], .5*link.get("width_m", 3.8)+.7))
        for apron in chunk.get("station_aprons", []):
            if "link" in apron:
                lanes.add(_footprint(apron["link"]["p0"], apron["link"]["p1"], 1.73))
        for sign in chunk.get("departure_signs", []):
            width = 4.8 if sign["mount"] == "map" else 1.25
            lanes.add(OBB2D.create(*sign["base"][:2], width, 1.3, sign["yaw_deg"]))
    return lanes


class Forecourts:
    def __init__(self, kit, geometry, profile, venues):
        from .sidewalk_walks import add_street_obstacles
        self.kit, self.geometry = kit, geometry
        self.site = kit.site
        self.rng = Random(self.site["seed"]+409)
        # Includes the late additions to Crown Quay, all active destinations,
        # and the integrated smart objects already in the imported buildings.
        self.scene = footprint_index(self.site, profile, json.loads(SURVEY.read_text()))
        add_street_obstacles(geometry, self.scene)
        self.lanes = _busy_places(self.site, geometry, venues)
        self.points, self.proposals = [], []
        self.terraces = {t["block_id"]: t for c in geometry["chunks"] for t in c["terraces"]}

    def place(self, pid, position, yaw, lot, purpose):
        if len(self.site["instances"])+len(self.proposals) >= 61900:
            return False
        if pid in ("mku_grimy_vending_kiosk_2m", "mkl_vending_dispenser_unit"):
            yaw += 180.  # their screens face +Y
        yaw = round(yaw % 360., 3)
        _, lo, hi = self.kit.parts[pid]
        floor = position[2]
        feet = [*position[:2], round(floor-lo[2], 3)]
        body = self.kit.footprint(pid, feet, yaw, -3, .22)
        if lot and not obb_inside_poly(body, lot["poly"]):
            return False
        if self.lanes.hits_any(body) or blocked(self.scene, body, floor+.06, floor+hi[2]+.18):
            return False

        desc = self.kit.defs.get(pid)
        access = list(stand_points(desc, feet, yaw, 1.)) if desc else []
        for at in access:
            stand = OBB2D.create(*at[:2], .50, .50, yaw)
            if (lot and not obb_inside_poly(stand, lot["poly"])) or blocked(self.scene, stand, floor+.17, floor+2.15):
                return False
        for at in access:
            self.lanes.add(OBB2D.create(*at[:2], .52, .52, yaw))
        self.scene.add(body)
        start = len(self.points)
        self.points.extend([position, *access])
        self.points.extend([x, y, floor] for x, y in body.corners())
        self.proposals.append((pid, feet, yaw, purpose, start, len(self.points)))
        return True

    def frontage(self, lot, origin, yaw, program, xs, depth, purpose):
        if program == WORK:
            accents = CARGO
        elif program == LATE:
            accents = NEON
        elif program == CIVIC:
            accents = BANNERS
        else:
            accents = DETAILS
        principal, accent = self.rng.choice(program), self.rng.choice(accents)
        lo, hi = self.kit.parts[principal][1:]
        stand_back = 2.22 if principal in self.kit.defs else .52
        y = depth * (stand_back + .5*(hi[1]-lo[1]))
        for x in xs:
            p = transform(origin, yaw, (x, y, 0.))
            if not self.place(principal, p, yaw, lot, purpose):
                continue
            sign = -1. if x < 0. else 1.
            a, b = self.kit.parts[accent][1:]
            dx = .5*(hi[0]-lo[0] + b[0]-a[0]) + .77
            self.place(accent, transform(p, yaw, (sign*dx, -.11, 0.)), yaw, lot, purpose)
            break
        else:
            self.place(accent, transform(origin, yaw, (xs[0], 1.64*depth, 0.)), yaw, lot, purpose)

    def shopfronts(self, venues):
        from .next_interiors import LABELS, archetype
        for b, row, survey, entry, path, distance in venues:
            if not hasattr(b, "block_id"):
                continue
            lot = self.terraces[b.block_id]
            label = LABELS[archetype(b.part_id)]
            pid = PREFERRED.get(label, SERVICES)
            side = -1. if self.rng.random() < .5 else 1.
            xs = [4.36*side, -4.36*side, 6.4*side, -6.4*side]
            p = transform(row[2:5], row[5], (entry["approach_x"], survey["bounds_min"][1]-.28, -.03))
            self.frontage(lot, p, row[5], pid, xs, -1., "shopfront")

    def squares(self):
        # Short flights are the natural pause on a visitor's route. Reserve
        # both landings and rotate the fronts toward the approaching walker.
        for chunk in self.geometry["chunks"]:
            for link in chunk["terrace_access"]:
                lot = self.terraces[link["block_id"]]
                origin, exit = link["terrace"], link["pavement"]
                yaw = math.degrees(math.atan2(exit[1]-origin[1], exit[0]-origin[0]))+90.
                program = self.rng.choice(NEIGHBOURHOOD.get(lot["district"], (SERVICES, FOOD, CIVIC)))
                side = -1. if self.rng.random() < .5 else 1.
                self.frontage(lot, origin, yaw, program, [4.25*side, -4.25*side], 1., "terrace")

    def piers(self, docks):
        for dock in docks:
            size, origin, yaw = dock["size"], dock["centre"], dock["yaw_deg"]
            edge = size*.5+10.
            def fixture(x, y, label, rotation=0.):
                self.place(label, transform(origin, yaw, (x, y, 0.)), yaw+rotation, None, "pier")
            for sign in (-1., 1.):
                # Separate the ship's clear landing envelope from the
                # shore-power, maintenance, cargo and mooring strips.
                fixture(sign*5.5, -edge+2.3, "mkvm_quay_mooring_bollard_ropes_2m", 180.)
                fixture(sign*10.5, -edge+2.2, "mkvm_dockside_davit_cargo_hoist_4m", 180.)
                fixture(sign*14.4, -edge+2.55, "mkvm_dock_shore_power_pedestal_2m", 180.)
                fixture(sign*17.2, -edge+3.25, "mkf_cable_reel_and_hoses", 180.)
                fixture(sign*(edge-2.1), -16.6, "mkf_strapped_cargo_cluster", -sign*90.)
                fixture(sign*(edge-2.7), -13.8, "mkvm_alley_crate_barrel_alcove_3m", -sign*90.)
                fixture(sign*(edge-2.45), -9.1, "mkf_tool_workbench_4m", -sign*90.)
                fixture(sign*(edge-2.6), -4.8, "mktr_charging_dock_bollard_2m", -sign*90.)
                fixture(sign*(edge-2.6), 4.8, "mkst_fire_suppression_hydrant_pylon_2m", -sign*90.)
                fixture(sign*(edge-2.6), 8.2, "mktr_emergency_comm_pillar_2m", -sign*90.)
                fixture(sign*6.8, edge-2.5, "mkhs_ceremonial_banner_pylon_6m")
                if dock["number"] == 1:
                    fixture(sign*28.65, edge-2.9, "mkst_public_comm_booth_pod_3m")
                    fixture(sign*33., edge-4.1, "mkhs_brass_wayfinding_monolith_3m")
                else:
                    fixture(sign*11.4, edge-2.4, "mkst_public_comm_booth_pod_3m")
                    fixture(sign*16., edge-2.3, "mktr_transit_route_map_wall_4m")
                    fixture(sign*(edge-2.4), 15.8, "mkl_atrium_planter_bench_4m", -sign*90.)

    def _concierges(self):
        """One host on each public station forecourt, away from the gate queue."""
        from .next_tickets import NAMES
        hubs = self.site["stage5_elevated_train_report"]["transit_hub_records"]
        offers = []
        for chunk in self.geometry["chunks"]:
            for apron in chunk.get("station_aprons", []):
                if "link" not in apron:
                    continue
                origin, yaw = apron["origin"], apron["yaw_deg"]
                hub = min(hubs, key=lambda v: math.dist(origin[:2], v["xy"]))
                name = hub["hub_id"][4:]
                if name not in NAMES:
                    continue
                end = apron["link"]["p1"]
                for x in (2.95, -2.95, 3.8, -3.8, 4.8, -4.8):
                    for y in (-.85, -2.1, -3.7):
                        at = transform(end, yaw, (x, y, 0.))
                        stand = OBB2D.create(*at[:2], .66, .66, yaw)
                        if self.lanes.hits_any(stand) or blocked(self.scene, stand, at[2]-.18, at[2]+2.3):
                            continue
                        offers.append((name, at, yaw + (-161. if x>0. else -19.), len(self.points)))
                        self.points.append(at)
                        self.points.extend([u, v, at[2]] for u, v in stand.corners())
        return offers

    def publish(self, roads):
        # Probe the *final* collision mesh, with all station excavations, rail
        # supports, quay cuts and ramps. Never leave a fixture above a void.
        from .next_public_realm import anchor, forward
        from .next_tickets import NAMES
        offers = self._concierges()
        dz = surface_delta(self.points, tiles(self.geometry, roads), below=.76, above=2.05)
        counts = Counter()
        first = len(self.site["instances"])
        for pid, feet, yaw, purpose, begin, end in self.proposals:
            if np.max(np.abs(dz[begin:end])) > .085:
                counts["discarded_at_seams"] += 1
                continue
            self.site["instances"].append([self.kit.key(pid), self.kit.palette, *feet, yaw])
            counts[purpose] += 1
            counts["active_stands"] += end-begin-5
        hosted = set()
        roles = ("officer", "guard", "traveller", "merchant", "pilot", "mechanic")
        for name, at, yaw, start in offers:
            floor = dz[start:start+5]
            if name in hosted or np.max(np.abs(floor)) > .29 or np.ptp(floor) > .11:
                continue
            at[2] = round(at[2]+float(floor[0]), 3)
            spot = anchor(at, forward(yaw), NAMES[name]+" station")
            self.site["npc_spots"].append(dict(spot, role=roles[len(hosted) % len(roles)], pose="stand"))
            hosted.add(name)
        counts["station_staff"] = len(hosted)
        self.kit.count()
        self.site["streetscape"].update(forecourts=dict(counts), first_forecourt=first)


def furnish(kit, geometry, profile, roads, venues, docks):
    planner = Forecourts(kit, geometry, profile, venues)
    planner.piers(docks)
    planner.shopfronts(venues)
    planner.squares()
    planner.publish(roads)
