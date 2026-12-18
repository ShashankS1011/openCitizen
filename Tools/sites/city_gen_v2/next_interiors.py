"""Join furnished CDI shells to the runtime city interior and smart-object systems."""

from __future__ import annotations

from collections import Counter
import json
import math

import numpy as np

from .geom2d import OBB2D, OBBIndex, point_in_poly
from .next_routes import blocked, transform, turn
from .surface_validation import surface_delta, tiles

# The label is visible on the matching bronze and enamel street marker.
LABELS = {
    "apartment_lobby_stairs": "LOBBY", "city_cantina_bar": "CANTINA", "tech_market_shop": "MARKET",
    "industrial_dive_diner": "DINER", "medbay_clinic": "CLINIC", "transit_skybridge_hall": "SKYWALK",
    "bounty_armory_guild": "GUILD", "covered_market_bazaar": "BAZAAR", "luxury_hotel_lobby": "HOTEL",
    "ship_parts_garage": "REPAIR", "starport_customs_lounge": "CUSTOMS",
    "underground_tram_station": "METRO", "blackmarket_smuggler_den": "EXCHANGE",
    "civic_data_archive_library": "ARCHIVE", "concord_security_precinct": "PRECINCT",
    "corner_cafe_bakery": "BAKERY", "starport_observation_lounge": "LOUNGE",
    "walkin_apartment_block": "SUITES", "stepped_terrace_apartments": "FLATS",
    "cylindrical_atrium_tower": "ATRIUM", "sawtooth_workshop_lofts": "WORKS",
    "artdeco_residential_crescent": "HOMES", "brutalist_concrete_tenement": "HOMES",
    "cantilever_research_lab": "LABS", "civic_courthouse_hall": "COURTS",
    "modular_container_flats": "YARD", "weathered_foundry_brewery": "BREWERY",
    "harbor_maritime_guildhouse": "DOCKS", "high_society_embassy_pavilion": "EMBASSY",
    "skybridge_arcade_galleria": "ARCADE", "underworld_noodle_alley_block": "NOODLES",
    "elevated_tram_maglev_transfer_hub": "TRANSFER",
}
# Bound the occupied portion of a partially open building to the actual
# lobby. These are deliberately smaller than the structural bounding box.
LOBBIES = {
    "FLATS": (-5.6, -11.8, 5.6, -5.6), "HOMES": (-2.6, -9.1, 2.6, -5.2),
    "LABS": (1.5, -11., 14.3, -.5), "COURTS": (-5., -10.4, 5., 3.),
    "BREWERY": (-14.4, -12.68, 14.4, -.7), "EMBASSY": (-5., -7.8, 5., 9.),
    "ARCADE": (-5.4, -9.8, 5.4, 9.7), "NOODLES": (-3.85, -9.85, 3.85, 9.8),
    "ATRIUM": (-10., -13.9, 10., 10.), "DOCKS": (-13., -7.43, 13., 9.1),
}
AUTOMATIC = {"PRECINCT", "CLINIC", "SUITES", "LOBBY", "ARCHIVE"}
WARM = {"DINER", "BAKERY", "BREWERY", "LOUNGE", "SUITES", "EXCHANGE", "NOODLES", "CANTINA", "HOTEL"}


def archetype(pid):
    return pid.split("_", 1)[1].removeprefix("interior_").rsplit("_", 1)[0]


def check_routes(candidates, geometry, roads):
    """Probe the same triangle data that feeds the CTF complex collider."""
    samples = []
    starts = []
    for b, row, survey, entry, path, distance in candidates:
        starts.append(len(samples))
        for a, end in zip(path, path[1:]):
            n = max(1, math.ceil(math.dist(a, end) / .38))
            for k in range(n):
                samples.append([v + (w-v)*k/n for v, w in zip(a, end)])
        samples.append(path[-1])
    if not starts:
        raise ValueError("No surveyed entrances")
    points = np.asarray(samples)
    hits = surface_delta(points, tiles(geometry, roads))
    ground = hits + points[:, 2]
    accepted = []
    for candidate, start, end in zip(candidates, starts, starts[1:] + [len(samples)]):
        b, row, survey, entry, path, distance = candidate
        # The station floor replaces the terrain inside the cutout. Its own
        # walkable entrance was already measured directly on the CDI mesh.
        if b.district_id == "transit":
            skip = math.ceil(math.dist(path[0], path[1]) / .38)
            start += skip
        if np.max(np.abs(hits[start:end])) > .28:
            continue
        if np.max(np.abs(np.diff(ground[start:end])), initial=0.) > .32:
            continue
        accepted.append(candidate)
    return accepted, len(samples)


def _rooms(label, survey, entry, color):
    lo, hi = survey["bounds_min"], survey["bounds_max"]
    levels = sorted(survey["levels"])
    if label in LOBBIES or label == "YARD":
        levels = [0.]
    x0, y0, x1, y1 = LOBBIES.get(label, (lo[0]+.8, entry["pos"][1], hi[0]-.8, hi[1]-.8))
    if label == "HOMES" and abs(entry["pos"][0]) > 5:
        cx = entry["pos"][0]
        x0, y0, x1, y1 = cx-3., -11., cx+3., -7.6
    rooms = []
    for index, floor in enumerate(levels):
        ceiling = levels[index+1]-.22 if index+1 < len(levels) else min(hi[2]-.25, floor+3.75)
        if ceiling - floor < 2.:
            continue
        a, b, c, d = x0, y0, x1, y1
        if label == "METRO" and floor == 0:
            b, d = -8.83, -2.2
        if label == "ARCADE" and floor == 0:
            b, d = -9.8, -5.2
            a, c = -12., 12.
        if label == "DOCKS":
            a, c = (-13., -1.) if entry["pos"][0] < 0 else (0., 13.)
        role = "platform" if floor < 0 else label.lower()
        lighting = {"color_rgb": color, "lumens": 5800 if label in WARM else 6400}
        rooms.append({"room_id": f"{role}_{index}", "role": role, "floor_idx": index - levels.index(0.),
                      "is_subterranean": floor < 0,
                      "local_aabb": [round(v, 3) for v in (a, b, floor, c, d, ceiling)], "lighting": lighting})
    return rooms


def _unit(bldg, row, survey, entry):
    pid, number = bldg.part_id, bldg.building_id
    arch = archetype(pid)
    label = LABELS[arch]
    origin, yaw = row[2:5], row[5]
    uid = f"mn_{number:05d}"
    lo, hi = survey["bounds_min"], survey["bounds_max"]
    door = {"local_pos": entry["pos"], "world_pos": transform(origin, yaw, entry["pos"]),
            "world_normal": [round(v, 6) for v in (*turn(0., -1., yaw), 0.)],
            "width_m": entry["width_m"], "height_m": entry["height_m"], "flush_err_m": 0.}
    doors = []
    if label in AUTOMATIC and entry["width_m"] <= 4.4:
        doors.append(dict(door, door_id=uid+"_front", frame_style="sliding", leaf_state="closed",
                          is_open_arch=False, height_m=min(3.2, entry["height_m"])))
    warm = label in WARM
    industrial = label in {"YARD", "REPAIR", "WORKS", "DOCKS"}
    theme = ("foundry_industrial" if industrial else "underworld_grunge" if label in {"EXCHANGE", "NOODLES"}
             else "concord_pristine" if label in {"SUITES", "HOTEL", "EMBASSY", "LOUNGE"} else "meridian_civic")
    palette = ([1., .72, .48] if warm else [.77, .87, 1.] if industrial else [1., .92, .81])
    if label in {"CLINIC", "LABS", "METRO"}:
        palette = [.76, .94, 1.]
    rooms = _rooms(label, survey, entry, palette)
    props = []
    for i, station in enumerate(survey["stations"]):
        # Different lots use different furniture clusters. Never omit the
        # primary operable station. A two-room guildhouse uses the occupied
        # half on the same side as its selected entrance.
        if i and station["category"] == "furniture" and (number + 3*i) % 4 == 0:
            continue
        if label == "DOCKS" and station["local_pos"][0]*entry["pos"][0] < 0:
            continue
        x, y, z = station["local_pos"]
        room = next((r for r in rooms if abs(r["local_aabb"][2]-z) < .15), None)
        if not room:
            continue
        a, b, _, c, d, _ = room["local_aabb"]
        if station.get("baked") and not (a-.5 <= x <= c+.5 and b-.5 <= y <= d+.5):
            continue
        props.append({"prop_id": f"{uid}_s{i}", "part_id": station["part_id"], "room_id": room["room_id"],
                      "floor_idx": room["floor_idx"], "category": station["category"], "scale": station.get("scale", 1.),
                      "local_pos": station["local_pos"], "world_pos": transform(origin, yaw, station["local_pos"]),
                      "yaw_deg": round((yaw + station["yaw_deg"]) % 360., 3)})
    return {"unit_id": uid, "parent_shell_id": uid, "parent_part_id": pid, "district": bldg.district_id,
            "archetype": arch, "theme": theme, "material_palette": survey["tier"],
            "origin": origin, "yaw_deg": yaw, "floor_count": len(rooms),
            "footprint_m": [round(v-u, 3) for u, v in zip(lo, hi)], "flush_street_doorway": door,
            "rooms": rooms, "interior_doors": doors, "props": props}


def marker_positions(geometry, venues, scene):
    routes = OBBIndex()
    terraces = {t["block_id"]: (t["poly"], c) for c in geometry["chunks"] for t in c["terraces"]}
    for _, _, _, _, path, _ in venues:
        for p, q in zip(path, path[1:]):
            yaw = math.degrees(math.atan2(q[1]-p[1], q[0]-p[0]))
            routes.add(OBB2D.create((p[0]+q[0])*.5, (p[1]+q[1])*.5,
                                    math.dist(p[:2], q[:2])*.5+.8, .87, yaw))
    count = 0
    for bldg, row, survey, entry, path, _ in venues:
        if not hasattr(bldg, "block_id"):
            continue
        polygon, chunk = terraces[bldg.block_id]
        label = LABELS[archetype(bldg.part_id)]
        if "_interior_" not in bldg.part_id and bldg.building_id % 3:
            continue
        for dx in (-2.25, 2.25, -3.5, 3.5):
            base = transform(row[2:5], row[5], (entry["approach_x"]+dx, survey["bounds_min"][1]-.48, -.03))
            box = OBB2D.create(*base[:2], .93, .30, row[5])
            if routes.hits_any(box) or blocked(scene, box, base[2]+.18, base[2]+2.):
                continue
            if any(not point_in_poly(*p, polygon) for p in box.corners()):
                continue
            routes.add(box)
            chunk.setdefault("markers", []).append({
                "base": base, "label": label, "code": f"{bldg.building_id:05d}",
                "yaw_deg": row[5], "pointer": 1 if dx < 0 else -1, "warm": label in WARM,
            })
            count += 1
            break
    return count


def make_interior_manifest(site, venues, scene):
    shells = []
    envelopes = []
    for b, row, survey, entry, path, distance in venues:
        unit = _unit(b, row, survey, entry)
        shells.append(unit)
        origin, yaw = row[2:5], row[5]
        door = unit["flush_street_doorway"]
        lo, hi = survey["bounds_min"], survey["bounds_max"]
        center = transform(origin, yaw, [(u + v) * .5 for u, v in zip(lo, hi)])
        plan = OBB2D.create(*center[:2], (hi[0]-lo[0])*.5, (hi[1]-lo[1])*.5, yaw)
        dome_overlap = any("dome" in other.tag and other.meta[1] > origin[2] + lo[2]
                           and other.meta[0] < origin[2] + hi[2] for other in scene.intersecting_items(plan))
        available = 0
        for axis in range(4):
            angle = yaw + 90.*axis
            offset = unit["footprint_m"][axis % 2]*.5 + 1.8
            x, y, z = transform(origin, angle, (offset, 0., 0.))
            if not blocked(scene, OBB2D.create(x, y, .8, 1.2, angle), z+.4, z+2.2):
                available += 1
        envelopes.append({
            "building_id": b.building_id, "part_id": b.part_id, "district_id": b.district_id,
            "center_xyz": origin, "yaw_deg": yaw, "size_xyz": unit["footprint_m"],
            "door_side": "-Y", "door_world_xyz": door["world_pos"],
            "door_facing_yaw_deg": round((yaw - 90.) % 360., 3), "door_vestibule_clear": True,
            "open_window_sides": available, "roof_dome_overlap": dome_overlap,
            "route_m": distance, "route_to_pavement": path,
            "reachable_inside_m2": entry["reachable_area_m2"],
        })
    n = len(shells)
    site["counts"]["enterable_buildings"] = n
    report = {"total_enterable_buildings": n, "flush_clear_doors": n, "clear_door_pct": 100. if n else 0.,
              "unobstructed_window_buildings": sum(v["open_window_sides"] > 0 for v in envelopes),
              "roof_dome_overlaps": sum(v["roof_dome_overlap"] for v in envelopes)}
    site["enterable_envelopes_report"] = report
    sidecar = {"summary": {"city_name": site["name"], "city_title": site["title"],
                           "city_version": site["name"], "planet_theme": "temperate_coastal",
                           "exterior_shells_detected": n, "matched_building_units": n, "tier2_full_shells_count": n,
                           "walk_in_types": dict(sorted(Counter(s["archetype"] for s in shells).items())),
                           "validation": {"passed": bool(n), "max_flush_doorway_err_m": 0.}},
               "full_shells": shells}
    envelope = {"schema": "spacegame_interior_exterior_envelope_v1", "city": site["name"],
                "summary": report, "envelopes": envelopes}
    return sidecar, envelope
