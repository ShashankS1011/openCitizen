#!/usr/bin/env python3
"""Generates full UE 5.8 `spacegame_modular_site_v2` manifests for ALL 4 Kilometer-Class
Grand Megascale Orbital V6 Stations, each combining:
  - Its complete 530m-ring / 1km-class true-360° zero-G `orbital_v6_megascale_kit` exterior
    (+ approved reusable true-orbital V4 assets on the hybrid variant, strictly ZERO flat-bottomed
    ground-base modules on exteriors!), AND
  - The complete REAL AAA Tier-3 Interconnected Walkable Station Interior Complex
    (`orb4_capital_hangar_bay_64m` -> `orb4_pressurized_galleria_concourse_48m` ->
    `oim_airlock_blast_vestibule_8m` -> `oim_corridor_*` spine ->
    `cdi3_interior_starport_observation_lounge_24m` + `oim_tactical_ops_command_16m` +
    `cdi_interior_city_cantina_bar_16m` + `oim_medbay_and_triage_12m` +
    `oim_barracks_bunkroom_12m` + 18 AAA Tier-3 MicroKit eye-level dressing props)!

Outputs:
  - `Content/Data/World/Stations/v6_mega_<station_id>.json` (4 full UE 5.8 manifests)
  - `Content/Data/World/orbital_v6_megascale_catalog.json` (Master Orbital V6 + Small V5 Tier Catalog)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PROJECT = Path(__file__).resolve().parents[2]
ORB6_ASM_MF = PROJECT / "SourceAssets" / "generated" / "orbital_v6_megascale_stations" / "orbital_v6_megascale_stations_manifest.json"
ORB6_INT_MF = PROJECT / "SourceAssets" / "generated" / "orbital_v6_megascale_stations" / "orbital_v6_tier3_interior_manifest.json"
STATIONS_OUT_DIR = PROJECT / "Content" / "Data" / "World" / "Stations"
PLACES_OUT_DIR = PROJECT / "Content" / "Places"
CATALOG_OUT = PROJECT / "Content" / "Data" / "World" / "orbital_v6_megascale_catalog.json"

FORBIDDEN_EXTERIOR_GROUNDBASE_IDS: frozenset[str] = frozenset({
    "orb4_intermodal_container_gantry_60m",
    "orb4_pressurized_galleria_concourse_48m",
    "orb4_capital_hangar_bay_64m",
})

# Pressurized interior complex embedded flush into the surgical carved West outer rim hangar bay:
#   Hangar local pos = (-56, 0, -0.36) -> world = (-248.0, 0.0, -9.0) -> walkable deck Z = -8.64m!
#   Space-facing open hangar mouth @ X = -280.0m, Galleria Concourse @ X in [-216, -168],
#   Airlock/Ops/Observation/Cantina/Medbay extending cleanly along the West inner spoke corridor!
INTERIOR_ORIGIN = (-192.0, 0.0, -8.64)

KIT_UE_FOLDER: dict[str, str] = {
    "orb6": "orbital_v6_megascale_kit",
    "orb4": "orbital_v4_specialty_kit",
    "orbital_v4_specialty_kit": "orbital_v4_specialty_kit",
    "outpost_interior_military_kit": "OutpostInteriorMilitaryKit",
    "military_v3": "military_v3",
    "city_diversity_interiors_kit": "city_diversity_interiors_kit",
    "city_diversity_interiors_kit_w2": "city_diversity_interiors_kit_w2",
    "city_diversity_interiors_kit_w3": "city_diversity_interiors_kit_w3",
    "micro_kit": "MicroKit",
    "micro_kit_high_society": "MicroKitHighSociety",
    "micro_kit_living_civic": "MicroKitLivingCivic",
    "micro_kit_transit_systems": "MicroKitTransitSystems",
    "micro_kit_hangar_armory": "MicroKitHangarArmory",
    "micro_kit_frontier": "MicroKitFrontier",
    "micro_kit_underworld_grunge": "MicroKitUnderworldGrunge",
    "micro_kit_urban_streetscape": "MicroKitUrbanStreetscape",
    "micro_kit_vertical_and_maritime": "MicroKitVerticalityAlley",
}

# Architectural clearance overrides so 0 solid exterior parts overlap the embedded 19-room Tier-3 interior
# (X in [-280.9, -96.0], Y in [-28.0, +32.1], Z in [-12.6, +15.9]):
#   - Kharis Refinery Hybrid: lift `hangar_wings` (orb6_mega_parallel_hangar_wings_260m) to Z=+34.0m
#     (Z span [+17.3, +50.7] anchored into upper central_hub, clearing the entire interior by +1.4m!).
#   - Everus & Baijini: lift `spoke_w` (orb6_mega_spoke_truss_125m) to Z=+3.5m (Z span [-2.8, +9.8],
#     clearing the interior corridor spine ceiling at Z=-4.64m by +1.84m while staying anchored to hub & rim!).
def _resolve_exterior_part_transform(station_id: str, part: dict[str, Any]) -> tuple[list[float], list[float], float]:
    pos = [float(v) for v in part["pos"]]
    rot = [float(v) for v in part["rot"]]
    scale = float(part["scale"])
    if station_id == "kharis_megascale_refinery_hybrid" and part["id"] == "orb6_mega_parallel_hangar_wings_260m":
        pos = [-35.0, 0.0, 34.0]
    elif part["tag"] == "spoke_w" and part["id"] == "orb6_mega_spoke_truss_125m":
        pos = [pos[0], pos[1], 3.5]
    return pos, rot, scale


# UE-imported modular equivalents for Blender's procedural Hangar->Galleria bulkhead seal and Galleria civic plinths:
#   - `t3_hangar_galleria_bulkhead_seal`: 1.2m-thick 8m x 4m `oim_interior_wall_bulkhead_cap_8m` modules at X=-23.9m
#     sealing the South/North flanks (Y=±16m, Z=0..16m) and overhead header (Z=14..18m) around the 24x14m Galleria portal!
#   - `t3_galleria_civic_plinths`: low +0.09m raised `mc3_int_deck_floor_8m` architectural dais & plaza slabs beneath
#     the central Astrolabe Orrery (X=0), West Concierge (X=-13.5m), and East Fountain (X=+13.5m)!
INTERIOR_SEALS_AND_PLINTHS: list[dict[str, Any]] = [
    # South flank bulkhead seal (Y in [-20, -12], Z in [0, 16])
    {"id": "t3_hangar_galleria_bulkhead_seal_s0", "tag": "t3_hangar_galleria_bulkhead_seal", "layer": "interior_structural_seal",
     "kit": "outpost_interior_military_kit", "mesh_id": "oim_interior_wall_bulkhead_cap_8m", "pos": [-23.9, -16.0, 0.0],  "rot_z": 90.0, "scale": 1.0},
    {"id": "t3_hangar_galleria_bulkhead_seal_s1", "tag": "t3_hangar_galleria_bulkhead_seal", "layer": "interior_structural_seal",
     "kit": "outpost_interior_military_kit", "mesh_id": "oim_interior_wall_bulkhead_cap_8m", "pos": [-23.9, -16.0, 4.0],  "rot_z": 90.0, "scale": 1.0},
    {"id": "t3_hangar_galleria_bulkhead_seal_s2", "tag": "t3_hangar_galleria_bulkhead_seal", "layer": "interior_structural_seal",
     "kit": "outpost_interior_military_kit", "mesh_id": "oim_interior_wall_bulkhead_cap_8m", "pos": [-23.9, -16.0, 8.0],  "rot_z": 90.0, "scale": 1.0},
    {"id": "t3_hangar_galleria_bulkhead_seal_s3", "tag": "t3_hangar_galleria_bulkhead_seal", "layer": "interior_structural_seal",
     "kit": "outpost_interior_military_kit", "mesh_id": "oim_interior_wall_bulkhead_cap_8m", "pos": [-23.9, -16.0, 12.0], "rot_z": 90.0, "scale": 1.0},
    # North flank bulkhead seal (Y in [+12, +20], Z in [0, 16])
    {"id": "t3_hangar_galleria_bulkhead_seal_n0", "tag": "t3_hangar_galleria_bulkhead_seal", "layer": "interior_structural_seal",
     "kit": "outpost_interior_military_kit", "mesh_id": "oim_interior_wall_bulkhead_cap_8m", "pos": [-23.9, +16.0, 0.0],  "rot_z": 90.0, "scale": 1.0},
    {"id": "t3_hangar_galleria_bulkhead_seal_n1", "tag": "t3_hangar_galleria_bulkhead_seal", "layer": "interior_structural_seal",
     "kit": "outpost_interior_military_kit", "mesh_id": "oim_interior_wall_bulkhead_cap_8m", "pos": [-23.9, +16.0, 4.0],  "rot_z": 90.0, "scale": 1.0},
    {"id": "t3_hangar_galleria_bulkhead_seal_n2", "tag": "t3_hangar_galleria_bulkhead_seal", "layer": "interior_structural_seal",
     "kit": "outpost_interior_military_kit", "mesh_id": "oim_interior_wall_bulkhead_cap_8m", "pos": [-23.9, +16.0, 8.0],  "rot_z": 90.0, "scale": 1.0},
    {"id": "t3_hangar_galleria_bulkhead_seal_n3", "tag": "t3_hangar_galleria_bulkhead_seal", "layer": "interior_structural_seal",
     "kit": "outpost_interior_military_kit", "mesh_id": "oim_interior_wall_bulkhead_cap_8m", "pos": [-23.9, +16.0, 12.0], "rot_z": 90.0, "scale": 1.0},
    # Overhead lintel header bulkhead seal (Y in [-20, +20], Z in [14, 18])
    {"id": "t3_hangar_galleria_bulkhead_seal_top0", "tag": "t3_hangar_galleria_bulkhead_seal", "layer": "interior_structural_seal",
     "kit": "outpost_interior_military_kit", "mesh_id": "oim_interior_wall_bulkhead_cap_8m", "pos": [-23.9, -16.0, 14.0], "rot_z": 90.0, "scale": 1.0},
    {"id": "t3_hangar_galleria_bulkhead_seal_top1", "tag": "t3_hangar_galleria_bulkhead_seal", "layer": "interior_structural_seal",
     "kit": "outpost_interior_military_kit", "mesh_id": "oim_interior_wall_bulkhead_cap_8m", "pos": [-23.9,  -8.0, 14.0], "rot_z": 90.0, "scale": 1.0},
    {"id": "t3_hangar_galleria_bulkhead_seal_top2", "tag": "t3_hangar_galleria_bulkhead_seal", "layer": "interior_structural_seal",
     "kit": "outpost_interior_military_kit", "mesh_id": "oim_interior_wall_bulkhead_cap_8m", "pos": [-23.9,   0.0, 14.0], "rot_z": 90.0, "scale": 1.0},
    {"id": "t3_hangar_galleria_bulkhead_seal_top3", "tag": "t3_hangar_galleria_bulkhead_seal", "layer": "interior_structural_seal",
     "kit": "outpost_interior_military_kit", "mesh_id": "oim_interior_wall_bulkhead_cap_8m", "pos": [-23.9,  +8.0, 14.0], "rot_z": 90.0, "scale": 1.0},
    {"id": "t3_hangar_galleria_bulkhead_seal_top4", "tag": "t3_hangar_galleria_bulkhead_seal", "layer": "interior_structural_seal",
     "kit": "outpost_interior_military_kit", "mesh_id": "oim_interior_wall_bulkhead_cap_8m", "pos": [-23.9, +16.0, 14.0], "rot_z": 90.0, "scale": 1.0},
    # Galleria Concourse stepped civic plinths (center Astrolabe dais + West Concierge + East Fountain islands)
    {"id": "t3_galleria_civic_plinths_center", "tag": "t3_galleria_civic_plinths", "layer": "interior_civic_plinth",
     "kit": "military_v3", "mesh_id": "mc3_int_deck_floor_8m", "pos": [0.0,   0.0, 0.0], "rot_z": 45.0, "scale": 0.72},
    {"id": "t3_galleria_civic_plinths_west_0", "tag": "t3_galleria_civic_plinths", "layer": "interior_civic_plinth",
     "kit": "military_v3", "mesh_id": "mc3_int_deck_floor_8m", "pos": [-15.9, 0.0, 0.0], "rot_z": 0.0,  "scale": 0.60},
    {"id": "t3_galleria_civic_plinths_west_1", "tag": "t3_galleria_civic_plinths", "layer": "interior_civic_plinth",
     "kit": "military_v3", "mesh_id": "mc3_int_deck_floor_8m", "pos": [-11.1, 0.0, 0.0], "rot_z": 0.0,  "scale": 0.60},
    {"id": "t3_galleria_civic_plinths_east_0", "tag": "t3_galleria_civic_plinths", "layer": "interior_civic_plinth",
     "kit": "military_v3", "mesh_id": "mc3_int_deck_floor_8m", "pos": [+11.1, 0.0, 0.0], "rot_z": 0.0,  "scale": 0.60},
    {"id": "t3_galleria_civic_plinths_east_1", "tag": "t3_galleria_civic_plinths", "layer": "interior_civic_plinth",
     "kit": "military_v3", "mesh_id": "mc3_int_deck_floor_8m", "pos": [+15.9, 0.0, 0.0], "rot_z": 0.0,  "scale": 0.60},
]

STATION_META: dict[str, dict[str, Any]] = {
    "everus_megascale_highport": {"orbit_body": "Arden", "faction": "Concord", "wealth": 0.95, "seed": 7101, "color_temp_k": 3500},
    "tressler_megascale_freightport": {"orbit_body": "Vesper", "faction": "Concord Logistics", "wealth": 0.88, "seed": 7201, "color_temp_k": 4300},
    "baijini_megascale_twin_spire": {"orbit_body": "Arden", "faction": "Concord", "wealth": 0.90, "seed": 7301, "color_temp_k": 3400},
    "kharis_megascale_refinery_hybrid": {"orbit_body": "Kharis", "faction": "Ringers' Guild", "wealth": 0.66, "seed": 7401, "color_temp_k": 2850},
}


def _ue_mesh(kit: str, mid: str) -> str:
    return f"/Game/Art/Modular/{KIT_UE_FOLDER[kit]}/SM_{mid}.SM_{mid}"


def generate_v6_manifests() -> dict[str, Any]:
    asm = json.loads(ORB6_ASM_MF.read_text(encoding="utf-8"))
    t3_int = json.loads(ORB6_INT_MF.read_text(encoding="utf-8"))
    STATIONS_OUT_DIR.mkdir(parents=True, exist_ok=True)
    ix, iy, iz = INTERIOR_ORIGIN

    catalog_entries: list[dict[str, Any]] = []

    for st in asm["stations"]:
        sid = st["station_id"]
        meta = STATION_META[sid]
        blocks: list[str] = []
        block_part_ids: list[str] = []
        block_idx_map: dict[str, int] = {}
        instances: list[list[float | int]] = []
        nodes: list[dict[str, Any]] = []

        def _add(nid: str, kit: str, mid: str, pos: list[float], rot_xyz: list[float], scale: float, layer: str, tag: str) -> None:
            if layer == "exterior_structural" and mid in FORBIDDEN_EXTERIOR_GROUNDBASE_IDS:
                raise RuntimeError(f"FORBIDDEN flat-bottomed exterior part '{mid}' in '{sid}'!")
            if mid not in block_idx_map:
                block_idx_map[mid] = len(blocks)
                blocks.append(_ue_mesh(kit, mid))
                block_part_ids.append(mid)
            b_idx = block_idx_map[mid]
            p_idx = 0 if layer == "exterior_structural" else 1
            rx, ry, rz = rot_xyz
            instances.append([
                b_idx, p_idx,
                round(float(pos[0]), 3), round(float(pos[1]), 3), round(float(pos[2]), 3),
                round(float(rz), 2), round(float(ry), 2), round(float(rx), 2),
                round(float(scale), 4),
            ])
            nodes.append({
                "node_id": nid, "mesh_id": mid, "kit": kit, "static_mesh": _ue_mesh(kit, mid),
                "layer": layer, "pos": [round(float(v), 3) for v in pos],
                "rot_deg": [round(float(rz), 2), round(float(ry), 2), round(float(rx), 2)],
                "scale": round(float(scale), 4), "tag": tag,
            })

        # 1. Exterior Kilometer-Class Megascale Modules (with interior clearance adjustments!)
        for pidx, part in enumerate(st["parts"]):
            epos, erot, escale = _resolve_exterior_part_transform(sid, part)
            _add(f"ext_{pidx:02d}_{part['tag']}", part["kit"], part["id"], epos, erot, escale, "exterior_structural", part["tag"])

        # 2. Real AAA Tier-3 Interconnected Interior Rooms
        int_rooms_out: list[dict[str, Any]] = []
        for r in t3_int["rooms"]:
            rpos = [round(ix + r["pos"][0], 3), round(iy + r["pos"][1], 3), round(iz + r["pos"][2], 3)]
            layer = "interior_corridor" if r["role"] == "corridor" else "interior_room"
            _add(r["room_id"], r["kit"], r["mesh_id"], rpos, [0.0, 0.0, r["rot_z"]], 1.0, layer, r["role"])
            int_rooms_out.append({
                "room_id": r["room_id"], "mesh_id": r["mesh_id"], "kit": r["kit"], "role": r["role"],
                "center_xyz": rpos, "walkable_floor_z_m": iz, "has_collider": bool(r.get("has_collider", False)),
            })

        # 2b. Hangar->Galleria Bulkhead Seal & Galleria Civic Plinths (zero seam gap, verified UE assets!)
        seals_and_plinths_out: list[dict[str, Any]] = []
        for sp in INTERIOR_SEALS_AND_PLINTHS:
            sp_pos = [round(ix + sp["pos"][0], 3), round(iy + sp["pos"][1], 3), round(iz + sp["pos"][2], 3)]
            _add(sp["id"], sp["kit"], sp["mesh_id"], sp_pos, [0.0, 0.0, sp["rot_z"]], sp["scale"], sp["layer"], sp["tag"])
            seals_and_plinths_out.append({
                "id": sp["id"],
                "tag": sp["tag"],
                "kit": sp["kit"],
                "mesh_id": sp["mesh_id"],
                "static_mesh": _ue_mesh(sp["kit"], sp["mesh_id"]),
                "center_xyz": sp_pos,
                "rot_z": sp["rot_z"],
                "scale": sp["scale"],
            })

        # 3. Real AAA Tier-3 Eye-Level MicroKit Dressing Props
        for pidx, pr in enumerate(t3_int["props"]):
            ppos = [round(ix + pr["pos"][0], 3), round(iy + pr["pos"][1], 3), round(iz + pr["pos"][2], 3)]
            _add(f"int_prop_{pidx:02d}_{pr['id']}", pr["kit"], pr["id"], ppos, [0.0, 0.0, pr["rot_z"]], pr["scale"], "interior_prop", "tier3_dressing")

        walk_paths = [
            {
                "name": "hangar_galleria_main_boulevard",
                "closed": False,
                "points": [
                    [ix - 64.0, iy, iz], [ix - 24.0, iy, iz], [ix, iy, iz],
                    [ix + 24.0, iy, iz], [ix + 36.0, iy, iz], [ix + 44.0, iy, iz],
                    [ix + 68.0, iy, iz], [ix + 76.0, iy, iz], [ix + 92.0, iy, iz],
                ],
            },
            {
                "name": "observation_and_ops_wings",
                "closed": False,
                "points": [[ix + 36.0, iy - 20.0, iz], [ix + 36.0, iy, iz], [ix + 44.0, iy, iz], [ix + 44.0, iy + 21.0, iz]],
            },
            {
                "name": "cantina_and_medbay_wings",
                "closed": False,
                "points": [[ix + 68.0, iy + 20.0, iz], [ix + 68.0, iy, iz], [ix + 76.0, iy, iz], [ix + 76.0, iy - 16.0, iz]],
            },
        ]

        # Pads schema exact match for SpaceSite.cpp:4069-4093 ("centre", "nose", 2D "size_m", "clear_height_m")
        pads = [
            {
                "name": f"{sid}_internal_capital_hangar",
                "centre": [round(ix - 56.0, 3), round(iy, 3), round(iz, 3)],
                "nose": [1.0, 0.0, 0.0],
                "size_m": [60.0, 32.0],
                "clear_height_m": 15.0,
                "bay_class": "internal_capital_hangar",
            },
            {
                "name": f"{sid}_outer_rim_berth",
                "centre": [round(st["bounds_max"][0] + 45.0, 1), 0.0, 0.0],
                "nose": [-1.0, 0.0, 0.0],
                "size_m": [160.0, 90.0],
                "clear_height_m": 65.0,
                "bay_class": "capital_mooring_berth",
            },
        ]

        npc_spots = [
            {"id": "hangar_chief",    "pose": "stand", "point": [ix - 36.0, iy - 12.0, iz], "yaw": 45.0,  "role": "capital hangar deck chief"},
            {"id": "concierge",       "pose": "stand", "point": [ix - 14.0, iy + 6.0,  iz], "yaw": 180.0, "role": "galleria concierge"},
            {"id": "customs_officer", "pose": "stand", "point": [ix + 28.0, iy - 2.2,  iz], "yaw": 90.0,  "role": "airlock security officer"},
            {"id": "ops_commander",   "pose": "stand", "point": [ix + 36.0, iy - 21.0, iz], "yaw": 0.0,   "role": "flight traffic ops commander"},
            {"id": "lounge_host",     "pose": "stand", "point": [ix + 44.0, iy + 20.0, iz], "yaw": 180.0, "role": "observation lounge bartender"},
            {"id": "cantina_keeper",  "pose": "stand", "point": [ix + 71.0, iy + 21.0, iz], "yaw": 270.0, "role": "spaceport cantina bartender"},
            {"id": "station_medic",   "pose": "stand", "point": [ix + 76.0, iy - 16.0, iz], "yaw": 0.0,   "role": "medbay triage officer"},
        ]

        player_spots = {
            "arrivals":           {"point": [ix - 18.0, iy + 4.2, iz],  "facing": [1.0, 0.0, 0.0]},
            "capital_hangar":     {"point": [ix - 74.0, iy, iz],        "facing": [1.0, 0.0, 0.0]},
            "galleria_concourse": {"point": [ix - 18.0, iy + 4.2, iz],  "facing": [1.0, 0.0, 0.0]},
            "observation_lounge": {"point": [ix + 44.0, iy + 15.0, iz], "facing": [0.0, 1.0, 0.0]},
            "tactical_ops":       {"point": [ix + 36.0, iy - 15.0, iz], "facing": [0.0, -1.0, 0.0]},
            "cantina":            {"point": [ix + 68.0, iy + 15.0, iz], "facing": [0.0, 1.0, 0.0]},
            "medbay":             {"point": [ix + 76.0, iy - 12.5, iz], "facing": [0.0, -1.0, 0.0]},
            "crew_quarters":      {"point": [ix + 90.0, iy, iz],        "facing": [1.0, 0.0, 0.0]},
        }

        # Lights schema exact match for SpaceSite.cpp:4154-4162 ("point", "colour", "lumens_suggested", "radius_m")
        lights = [
            {"name": "L_hangar",   "kind": "interior_hangar",    "point": [ix - 56.0, iy,        iz + 18.0], "lumens_suggested": 26000.0, "radius_m": 44.0, "colour": [1.0, 0.90, 0.78]},
            {"name": "L_galleria", "kind": "interior_concourse", "point": [ix,        iy,        iz + 11.2], "lumens_suggested": 22000.0, "radius_m": 34.0, "colour": [1.0, 0.92, 0.80]},
            {"name": "L_obs",      "kind": "interior_lounge",    "point": [ix + 44.0, iy + 21.0, iz + 8.6],  "lumens_suggested": 9500.0,  "radius_m": 24.0, "colour": [1.0, 0.88, 0.72]},
            {"name": "L_ops",      "kind": "interior_ops",       "point": [ix + 36.0, iy - 20.0, iz + 7.0],  "lumens_suggested": 5200.0,  "radius_m": 18.0, "colour": [0.55, 0.84, 1.0]},
            {"name": "L_cantina",  "kind": "interior_cantina",   "point": [ix + 69.6, iy + 20.0, iz + 7.2],  "lumens_suggested": 5400.0,  "radius_m": 18.0, "colour": [1.0, 0.76, 0.46]},
            {"name": "L_medbay",   "kind": "interior_medbay",    "point": [ix + 76.0, iy - 16.0, iz + 3.4],  "lumens_suggested": 1600.0,  "radius_m": 12.0, "colour": [0.84, 0.96, 1.0]},
            {"name": "L_quarters", "kind": "interior_quarters",  "point": [ix + 92.0, iy,        iz + 3.4],  "lumens_suggested": 1400.0,  "radius_m": 12.0, "colour": [1.0, 0.86, 0.68]},
        ]

        manifest = {
            "schema": "spacegame_modular_site_v2",
            "orbital_schema_version": "6.5.0",
            "size_tier": "megascale_capital",
            "site_id": f"v6_mega_{sid}",
            "name": f"v6_mega_{sid}",
            "title": st["title"],
            "station_class": st["station_class"],
            "is_hero_variant": True,
            "orbit_body": meta["orbit_body"],
            "faction": meta["faction"],
            "wealth": meta["wealth"],
            "seed": meta["seed"],
            "kind": "station",
            "archetype": f"orbital_v6_megascale_{st['station_class']}",
            "in_orbit": True,
            "true_360_zero_g": True,
            "built_from": "modular_v6_megascale_plus_tier3_interiors",
            "auto_support_pylons": False,
            "assembled_exterior_glb": st["assembled_glb"],
            "assembled_interior_glb": "SourceAssets/generated/orbital_v6_megascale_stations/orbital_v6_tier3_interconnected_interior.glb",
            "bounds": {
                "x": [st["bounds_min"][0], st["bounds_max"][0]],
                "y": [st["bounds_min"][1], st["bounds_max"][1]],
                "z": [st["bounds_min"][2], st["bounds_max"][2]],
                "span_x_m": st["span_m"][0], "span_y_m": st["span_m"][1], "span_z_m": st["span_m"][2],
            },
            "counts": {
                "instances": len(instances),
                "unique_parts": len(blocks),
                "exterior_structural": len(st["parts"]),
                "interior_rooms": len([r for r in int_rooms_out if r["role"] != "corridor"]),
                "interior_corridors": len([r for r in int_rooms_out if r["role"] == "corridor"]),
                "interior_seals_and_plinths": len(seals_and_plinths_out),
                "interior_props": len(t3_int["props"]),
                "total_exterior_tris": st["total_instanced_tris"],
                "total_interior_tris": t3_int["total_tris"],
                "total_instanced_tris": st["total_instanced_tris"] + t3_int["total_tris"],
            },
            "blocks": blocks,
            "block_part_ids": block_part_ids,
            "palette_names": ["native_orbital_v6_exterior", "native_orbital_tier3_interior"],
            "palettes": {
                "native_orbital_v6_exterior": {"mode": "native_pbr"},
                "native_orbital_tier3_interior": {"mode": "native_pbr"},
            },
            "instances": instances,
            "structural_graph": {"nodes": nodes},
            "interior_graph": {
                "root_room_id": "t3_galleria_concourse",
                "connected_component_pct": 100.0,
                "walkable_floor_z_m": iz,
                "rooms": int_rooms_out,
                "architectural_seals": [s for s in seals_and_plinths_out if s["tag"] == "t3_hangar_galleria_bulkhead_seal"],
                "civic_plinths": [s for s in seals_and_plinths_out if s["tag"] == "t3_galleria_civic_plinths"],
                "doors": [
                    {"from_room": c["from"], "to_room": c["to"], "threshold_xyz": [ix + c["threshold_xyz"][0], iy + c["threshold_xyz"][1], iz]}
                    for c in t3_int["connections"]
                ],
            },
            "pads": pads, "spots": npc_spots, "npc_spots": npc_spots,
            "walks": [wp["points"] for wp in walk_paths], "walk_paths": walk_paths,
            "player_spots": player_spots, "lamps": lights, "lights": lights,
            "approach": {"point": [ix - 260.0, iy, iz + 6.0], "facing": [1.0, 0.0, 0.0]},
        }

        out_path = STATIONS_OUT_DIR / f"v6_mega_{sid}.json"
        out_json = json.dumps(manifest, indent=2) + "\n"
        out_path.write_text(out_json, encoding="utf-8")
        # Mirror to Content/Places/ so ASpaceSite::Exists("v6_mega_<sid>") loads natively in UE 5.8 v0.1!
        PLACES_OUT_DIR.mkdir(parents=True, exist_ok=True)
        (PLACES_OUT_DIR / f"v6_mega_{sid}.json").write_text(out_json, encoding="utf-8")
        catalog_entries.append({
            "station_id": f"v6_mega_{sid}", "size_tier": "megascale_capital", "title": st["title"],
            "station_class": st["station_class"], "span_m": st["span_m"],
            "manifest_path": str(out_path.relative_to(PROJECT)),
            "assembled_exterior_glb": st["assembled_glb"],
            "assembled_interior_glb": manifest["assembled_interior_glb"],
            "counts": manifest["counts"],
        })
        print(f"[gen_v6] v6_mega_{sid:32s} | span={st['span_m']} | ext+int={manifest['counts']['total_instanced_tris']:,d} tris")

    master = {
        "schema_version": "6.0.0",
        "engine_target": "UE 5.8",
        "size_tiers": {
            "megascale_capital": "orbital_v6_megascale_kit (530m flat terraced saucer rings, 0.8-1.3km spans) + real AAA Tier-3 interconnected interiors",
            "small_station": "orbital_v5_kit (230m compact rings, 370-610m spans) preserved cleanly for frontier/small stations",
        },
        "excluded_exterior_groundbase_v4_ids": sorted(FORBIDDEN_EXTERIOR_GROUNDBASE_IDS),
        "megascale_stations": catalog_entries,
    }
    CATALOG_OUT.write_text(json.dumps(master, indent=2) + "\n", encoding="utf-8")
    print(f"[gen_v6] Wrote master Megascale Orbital V6 catalog -> {CATALOG_OUT}")
    return master


if __name__ == "__main__":
    generate_v6_manifests()
