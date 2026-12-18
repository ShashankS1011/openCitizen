"""Final, opt-in Meridian stage. The landlocked profile retains its own data."""

from __future__ import annotations

from .capitol_walk import schedule
from .neighbours import quay
from .coastal_service import plan_slips, publish_ferries
from .next_environment import fit_terrain
from .next_harbour import build_harbour, crown_quay, ground_port
from .skyline import fit_skyline
from .quay_planting import plant
from .next_interiors import check_routes, make_interior_manifest, marker_positions
from .next_public_realm import activate
from .next_rail import high_line
from .next_routes import route_walkins
from .next_stations import dry_platforms, ground_stations
from .next_streetscape import StreetKit, finish_curbs, furnish
from .next_tickets import ticket_gates


def _resolve_cooked_parts(site):
    # The latest cooked megacity kit lacks the 24 m transit dome. A smaller
    # occupied botanical pavilion fits its reserved parcel. Reuse its index
    # so we never emit duplicate part IDs or ask UE to load the missing kit.
    parts = site["block_part_ids"]
    if "mc3_plaza_transit_dome_24m" in parts:
        old = parts.index("mc3_plaza_transit_dome_24m")
        new = parts.index("ard_botanical_conservatory_dome_18m")
        for row in site["instances"]:
            if row[0] == old:
                row[0] = new
            row[0] -= int(row[0] > old)
        parts.pop(old)
        site["blocks"].pop(old)
        site["counts"]["unique_blocks"] = len(parts)
        site["counts"]["unique_building_parts_used"] -= 1
    for i, path in enumerate(site["blocks"]):
        site["blocks"][i] = path.replace("/Game/Art/Cities/ArdenMeridian/", "/Game/Art/Modular/arden_meridian/")


def finalize(site, geometry, profile, packing, lines, curb_rows):
    site["version"] = geometry["version"] = "meridian_next_v9"
    kit = StreetKit(site)
    site["streetscape"] = finish_curbs(site, geometry, profile, kit, curb_rows)
    port = ground_port(site)
    low_stops = dry_platforms(site, geometry)
    venues, scene, roads = route_walkins(site, geometry, profile, packing.buildings)
    docks = build_harbour(site, geometry, scene, port)
    stations = ground_stations(site, geometry, scene, roads, low_stops)
    market = crown_quay(site, geometry, profile, scene, docks[0], kit)
    schedule(geometry)
    plan_slips(docks)
    pits = fit_terrain(site, geometry, profile)
    candidates = market + venues + stations
    verified, samples = check_routes(candidates, geometry, roads)
    markers = marker_positions(geometry, verified, scene)
    high_line(site, profile, lines, scene, roads, verified)
    sidecar, envelope = make_interior_manifest(site, verified, scene)
    activate(site, geometry, verified, scene, roads, docks)
    shells = sidecar["full_shells"]
    ticket_gates(site, geometry, profile, shells, docks[0])
    furnish(kit, geometry, profile, roads, verified, docks)
    _resolve_cooked_parts(site)
    fit_skyline(site)
    geometry["waterfront_modules"] = site["skyline"]["designs"][:]
    plant(site,geometry,docks[0])
    publish_ferries(site,geometry,docks)
    quay(site)
    site["playability"] = {
        "routed_candidates": len(candidates), "collision_floor_samples": samples,
        "accepted_routes": len(verified), "rejected_routes": len(candidates)-len(verified),
        "full_interior_venues": sum("_interior_" in b.part_id for b, *_ in verified),
        "venue_types": len({b.part_id for b, *_ in verified}),
        "market_venues": sum(b.district_id == "crown_quay" for b, *_ in verified),
        "underground_station_excavations": pits,
        "raised_coastal_stations": len(low_stops),
        "animated_doors": sum(len(unit["interior_doors"]) for unit in shells),
        "interactive_prop_placements": sum(len(unit["props"]) for unit in shells),
        "street_markers": markers + len(market),
        "terrace_links": sum(len(c["terrace_access"]) for c in geometry["chunks"]),
        "fare_readers": len(site["high_line"]["transfers"]),
        "commuter_stops": len(site["high_line"]["commuter_stops"]),
        "staff": len(site["npc_spots"]), "walks": len(site["walk_paths"]),
        "ferry_readers": len(site["high_line"]["ferry_transfers"]),
        "moving_vessels": sum(r["count"] for r in site["high_line"]["harbour_traffic"]),
        "waterfront_berths": len(docks), "skyport_bays": len(site["pads"])-len(docks),
    }
    return sidecar, envelope
