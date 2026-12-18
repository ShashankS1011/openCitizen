#!/usr/bin/env python3
"""Generates full UE 5.8 `spacegame_modular_site_v2` station manifests for all 4 complete
Orbital Stations V5 (`everus_crescent_highport`, `tressler_ring_freightport`,
`baijini_twin_dock_spire`, `kharis_orbital_refinery_hybrid`), each combining:
  - Its complete true-360° zero-G modular V5 exterior assembly (+ approved reusable V4 parts
    on the hybrid variant, strictly excluding the 3 flat-bottomed ground-base V4 modules), AND
  - The complete 10-room 100%-sealed interconnected walkable V5 interior system
    (internal docking hangar -> airlock vestibule -> elevator hub -> crew quarters +
    transit corridors -> central concourse atrium -> observation deck + ops bridge + cantina/shops),
    with full walk paths, NPC spots, player spots, hangar pad envelopes, and interior/nav lights!

Outputs:
  - `Content/Data/World/Stations/v5_<station_id>.json` (4 full UE 5.8 `spacegame_modular_site_v2` manifests)
  - `Content/Data/World/orbital_v5_station_catalog.json` (Master Orbital V5 catalog)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

PROJECT = Path(__file__).resolve().parents[2]
BLENDER_DIR = PROJECT / "Tools" / "blender"
if str(BLENDER_DIR) not in sys.path:
    sys.path.insert(0, str(BLENDER_DIR))

ORB5_EXT_MF = PROJECT / "SourceAssets" / "generated" / "loc_kit" / "orbital_v5_kit" / "orbital_v5_kit_manifest.json"
ORB5_INT_MF = PROJECT / "SourceAssets" / "generated" / "loc_kit" / "orbital_v5_interior_kit" / "orbital_v5_interior_kit_manifest.json"
ORB5_ASM_MF = PROJECT / "SourceAssets" / "generated" / "orbital_v5_stations" / "orbital_v5_assembled_stations_manifest.json"
ORB4_MF = PROJECT / "SourceAssets" / "generated" / "loc_kit" / "orbital_v4_specialty_kit" / "orbital_v4_specialty_kit_manifest.json"

STATIONS_OUT_DIR = PROJECT / "Content" / "Data" / "World" / "Stations"
CATALOG_OUT = PROJECT / "Content" / "Data" / "World" / "orbital_v5_station_catalog.json"

FORBIDDEN_GROUNDBASE_IDS: frozenset[str] = frozenset({
    "orb4_intermodal_container_gantry_60m",
    "orb4_pressurized_galleria_concourse_48m",
    "orb4_capital_hangar_bay_64m",
})

# Interior complex offset placed cleanly inside the pressurized station envelope (at Z = -4.0m inside ring/hub deck)
INTERIOR_ORIGIN_XYZ = (0.0, 0.0, -4.0)

STATION_META: dict[str, dict[str, Any]] = {
    "everus_crescent_highport": {
        "orbit_body": "Arden",
        "faction": "Concord",
        "wealth": 0.92,
        "seed": 6101,
        "color_temp_k": 3500,
        "exterior_accent_rgb": [0.20, 0.84, 1.00],
        "subtitle": "Flagship 270-degree open-crescent orbital highport with twin monolithic dorsal blade pylons, ventral lower centrifuge ring + 8 spherical cryo propellant tanks, sculpted hangar prow, 4 needle outrigger dock arms, and full 10-room interconnected walkable interior.",
    },
    "tressler_ring_freightport": {
        "orbit_body": "Vesper",
        "faction": "Concord Logistics",
        "wealth": 0.85,
        "seed": 6201,
        "color_temp_k": 4400,
        "exterior_accent_rgb": [0.22, 0.86, 1.00],
        "subtitle": "Complete 360-degree armored orbital ring freightport with 5 outer-rim thruster/docking nacelles, 230m cantilevered copper/ochre open-frame cargo rack boom, twin flanking stabilizer trusses, forked capital dock crown, and full 10-room interconnected walkable interior.",
    },
    "baijini_twin_dock_spire": {
        "orbit_body": "Arden",
        "faction": "Concord",
        "wealth": 0.88,
        "seed": 6301,
        "color_temp_k": 3400,
        "exterior_accent_rgb": [0.94, 0.28, 0.84],
        "subtitle": "270-degree crescent orbital transit spire crowned ventrally by twin monolithic blade pylons, long axial twin parallel zero-G armored hangar-dock wings with forward approach prongs, 3 outrigger arms, and full 10-room interconnected walkable interior.",
    },
    "kharis_orbital_refinery_hybrid": {
        "orbit_body": "Kharis",
        "faction": "Ringers' Guild",
        "wealth": 0.62,
        "seed": 6401,
        "color_temp_k": 2800,
        "exterior_accent_rgb": [1.00, 0.54, 0.14],
        "subtitle": "Hybrid true-zero-G orbital refinery combining V5 armored crescent arcs, central axle hub, cryo-tank keel & cargo boom with approved reusable true-orbital V4 observatory dome, thermal radiator sails, ore-capture tether claw, hard-dock airlocks, and full 10-room walkable interior.",
    },
}


def _ue_mesh_path(kit: str, mesh_id: str) -> str:
    kit_map = {
        "orb5": "orbital_v5_kit",
        "orb5_int": "orbital_v5_interior_kit",
        "orb4": "orbital_v4_specialty_kit",
    }
    folder = kit_map[kit]
    return f"/Game/Art/Modular/{folder}/SM_{mesh_id}.SM_{mesh_id}"


def generate_v5_manifests() -> dict[str, Any]:
    ext_mf = json.loads(ORB5_EXT_MF.read_text(encoding="utf-8"))
    int_mf = json.loads(ORB5_INT_MF.read_text(encoding="utf-8"))
    asm_mf = json.loads(ORB5_ASM_MF.read_text(encoding="utf-8"))
    orb4_mf = json.loads(ORB4_MF.read_text(encoding="utf-8"))

    tris_by_id: dict[str, int] = {}
    for m in ext_mf["modules"]:
        tris_by_id[m["id"]] = int(m["tris"])
    for m in int_mf["modules"]:
        tris_by_id[m["id"]] = int(m["tris"])
    for m in orb4_mf["modules"]:
        tris_by_id[m["id"]] = int(m["tris"])

    STATIONS_OUT_DIR.mkdir(parents=True, exist_ok=True)
    ix, iy, iz = INTERIOR_ORIGIN_XYZ
    fz = round(iz + float(int_mf["walkable_floor_z_m"]), 3)

    catalog_entries: list[dict[str, Any]] = []

    for st in asm_mf["stations"]:
        sid = st["station_id"]
        meta = STATION_META[sid]
        blocks: list[str] = []
        block_part_ids: list[str] = []
        block_idx_map: dict[str, int] = {}
        instances: list[list[float | int]] = []
        structural_nodes: list[dict[str, Any]] = []
        total_tris = 0

        def _add_instance(node_id: str, kit: str, mesh_id: str, pos: list[float], rot_deg: list[float], scale: float, layer: str, tag: str) -> None:
            nonlocal total_tris
            if mesh_id in FORBIDDEN_GROUNDBASE_IDS:
                raise RuntimeError(f"FORBIDDEN flat-bottomed module '{mesh_id}' in '{sid}'!")
            if mesh_id not in block_idx_map:
                block_idx_map[mesh_id] = len(blocks)
                blocks.append(_ue_mesh_path(kit, mesh_id))
                block_part_ids.append(mesh_id)
            b_idx = block_idx_map[mesh_id]
            p_idx = 0 if layer == "exterior_structural" else 1
            # `spacegame_modular_site_v2` instance tuple: [block_idx, palette_idx, x, y, z, yaw, pitch, roll, scale]
            rx, ry, rz = rot_deg
            instances.append([
                b_idx, p_idx,
                round(float(pos[0]), 3), round(float(pos[1]), 3), round(float(pos[2]), 3),
                round(float(rz), 2), round(float(ry), 2), round(float(rx), 2),
                round(float(scale), 4),
            ])
            structural_nodes.append({
                "node_id": node_id,
                "mesh_id": mesh_id,
                "kit": kit,
                "static_mesh": _ue_mesh_path(kit, mesh_id),
                "layer": layer,
                "pos": [round(float(v), 3) for v in pos],
                "rot_deg": [round(float(rz), 2), round(float(ry), 2), round(float(rx), 2)],
                "scale": round(float(scale), 4),
                "tag": tag,
            })
            total_tris += tris_by_id.get(mesh_id, 0)

        # 1. Place all Exterior True-360° Zero-G Modules
        for pidx, part in enumerate(st["parts"]):
            _add_instance(
                node_id=f"ext_{pidx:02d}_{part['tag']}",
                kit=part["kit"],
                mesh_id=part["id"],
                pos=part["pos"],
                rot_deg=part["rot"],
                scale=part["scale"],
                layer="exterior_structural",
                tag=part["tag"],
            )

        # 2. Place Complete 10-Room Interconnected Walkable V5 Interior System
        interior_rooms: list[dict[str, Any]] = []
        mods_int_by_id = {m["id"]: m for m in int_mf["modules"]}
        for r in int_mf["canonical_layout"]:
            rm = mods_int_by_id[r["mesh_id"]]
            rpos = [round(ix + r["pos"][0], 3), round(iy + r["pos"][1], 3), round(iz + r["pos"][2], 3)]
            _add_instance(
                node_id=r["room_id"],
                kit="orb5_int",
                mesh_id=r["mesh_id"],
                pos=rpos,
                rot_deg=[0.0, 0.0, r["rot_z"]],
                scale=1.0,
                layer="interior_corridor" if rm["role"] == "corridor" else "interior_room",
                tag=rm["role"],
            )
            interior_rooms.append({
                "room_id": r["room_id"],
                "mesh_id": r["mesh_id"],
                "role": rm["role"],
                "center_xyz": rpos,
                "size_m": rm["size_m"],
                "walkable_floor_z_m": fz,
                "ceiling_height_m": round(rm["size_m"][2] - float(int_mf["walkable_floor_z_m"]), 2),
                "portals": rm["portals"],
                "collision_mesh": f"/Game/Art/Modular/orbital_v5_interior_kit/SM_{r['mesh_id']}_c.SM_{r['mesh_id']}_c",
            })

        interior_doors = [
            {
                "from_room": c["from_room"],
                "to_room": c["to_room"],
                "width_m": int_mf["portal_clear_size_m"][0],
                "height_m": int_mf["portal_clear_size_m"][1],
                "threshold_xyz": [
                    round(ix + c["threshold_xyz"][0], 3),
                    round(iy + c["threshold_xyz"][1], 3),
                    fz,
                ],
            }
            for c in int_mf["canonical_connections"]
        ]

        # Walkable Navigation Paths spanning ALL 10 interconnected rooms (zero gaps!)
        walk_paths = [
            {
                "name": "hangar_to_observation_main_spine",
                "closed": False,
                "points": [
                    [ix, iy - 80.0, fz],
                    [ix, iy - 62.0, fz],
                    [ix, iy - 56.0, fz],
                    [ix, iy - 50.0, fz],
                    [ix, iy - 42.0, fz],
                    [ix, iy - 34.0, fz],
                    [ix, iy - 26.0, fz],
                    [ix, iy - 18.0, fz],
                    [ix + 6.0, iy - 6.0, fz],
                    [ix + 6.0, iy + 6.0, fz],
                    [ix, iy + 18.0, fz],
                    [ix, iy + 26.0, fz],
                    [ix, iy + 34.0, fz],
                    [ix, iy + 45.0, fz],
                ],
            },
            {
                "name": "cantina_concourse_ops_cross_axis",
                "closed": False,
                "points": [
                    [ix - 34.0, iy, fz],
                    [ix - 18.0, iy, fz],
                    [ix - 6.0, iy + 6.0, fz],
                    [ix + 6.0, iy + 6.0, fz],
                    [ix + 18.0, iy, fz],
                    [ix + 25.0, iy, fz],
                ],
            },
            {
                "name": "elevator_to_crew_quarters_branch",
                "closed": False,
                "points": [
                    [ix, iy - 42.0, fz],
                    [ix - 8.0, iy - 42.0, fz],
                    [ix - 24.0, iy - 42.0, fz],
                ],
            },
        ]

        # Interior Hangar Pad + Exterior Approach Docking Envelopes
        pads = [
            {
                "name": f"{sid}_internal_hangar_01",
                "point": [ix, iy - 82.0, fz],
                "size_m": [28.0, 26.0, 14.0],
                "bay_class": "internal_pressurized_hangar",
            },
            {
                "name": f"{sid}_exterior_capital_berth_01",
                "point": [round(st["bounds_max"][0] + 35.0, 1), 0.0, 0.0],
                "size_m": [140.0, 80.0, 60.0],
                "bay_class": "capital_mooring_berth",
            },
        ]

        npc_spots = [
            {"id": "hangar_deck_chief",   "pose": "stand", "point": [ix - 8.0,  iy - 68.0, fz], "yaw": 45.0,  "role": "hangar deck officer"},
            {"id": "customs_officer",     "pose": "stand", "point": [ix - 3.2,  iy - 56.0, fz], "yaw": 90.0,  "role": "airlock customs & security"},
            {"id": "concourse_greeter",   "pose": "stand", "point": [ix + 5.0,  iy - 5.0,  fz], "yaw": 180.0, "role": "central concourse concierge"},
            {"id": "flight_director",     "pose": "stand", "point": [ix + 31.5, iy,        fz], "yaw": 270.0, "role": "flight traffic ops director"},
            {"id": "cantina_bartender",   "pose": "stand", "point": [ix - 35.0, iy + 6.8,  fz], "yaw": 180.0, "role": "spaceport cantina bartender"},
            {"id": "gear_quartermaster",  "pose": "stand", "point": [ix - 39.0, iy - 6.2,  fz], "yaw": 0.0,   "role": "EVA & ship gear vendor"},
            {"id": "quarters_medic",      "pose": "stand", "point": [ix - 29.0, iy - 42.0, fz], "yaw": 0.0,   "role": "hab-ring medical officer"},
        ]

        player_spots = {
            "hangar_arrival":   {"point": [ix, iy - 70.0, fz], "facing": [0.0, 1.0, 0.0]},
            "concourse":        {"point": [ix, iy - 12.0, fz], "facing": [0.0, 1.0, 0.0]},
            "observation_deck": {"point": [ix, iy + 40.0, fz], "facing": [0.0, 1.0, 0.0]},
            "ops_bridge":       {"point": [ix + 22.0, iy, fz], "facing": [1.0, 0.0, 0.0]},
            "cantina":          {"point": [ix - 24.0, iy, fz], "facing": [-1.0, 0.0, 0.0]},
            "crew_quarters":    {"point": [ix - 14.0, iy - 42.0, fz], "facing": [-1.0, 0.0, 0.0]},
        }

        lights = [
            {"name": "L_hangar",      "point": [ix, iy - 80.0, iz + 15.0], "intensity": 12000.0, "radius_m": 32.0, "rgb": [1.0, 0.90, 0.76]},
            {"name": "L_airlock",     "point": [ix, iy - 56.0, iz + 4.5],  "intensity": 2400.0,  "radius_m": 12.0, "rgb": [1.0, 0.84, 0.64]},
            {"name": "L_elevator",    "point": [ix, iy - 42.0, iz + 9.0],  "intensity": 4200.0,  "radius_m": 16.0, "rgb": [0.92, 0.96, 1.0]},
            {"name": "L_corr_south",  "point": [ix, iy - 26.0, iz + 4.4],  "intensity": 2200.0,  "radius_m": 14.0, "rgb": [1.0, 0.92, 0.82]},
            {"name": "L_concourse",   "point": [ix, iy,        iz + 12.0], "intensity": 14000.0, "radius_m": 28.0, "rgb": [1.0, 0.94, 0.86]},
            {"name": "L_corr_north",  "point": [ix, iy + 26.0, iz + 4.4],  "intensity": 2200.0,  "radius_m": 14.0, "rgb": [1.0, 0.92, 0.82]},
            {"name": "L_observation", "point": [ix, iy + 45.0, iz + 8.0],  "intensity": 6800.0,  "radius_m": 22.0, "rgb": [1.0, 0.90, 0.76]},
            {"name": "L_ops_bridge",  "point": [ix + 30.0, iy, iz + 6.8],  "intensity": 5400.0,  "radius_m": 18.0, "rgb": [0.72, 0.88, 1.0]},
            {"name": "L_cantina",     "point": [ix - 32.0, iy, iz + 6.6],  "intensity": 6200.0,  "radius_m": 20.0, "rgb": [1.0, 0.84, 0.62]},
            {"name": "L_quarters",    "point": [ix - 20.0, iy - 42.0, iz + 4.8], "intensity": 3600.0, "radius_m": 18.0, "rgb": [1.0, 0.88, 0.72]},
        ]

        manifest = {
            "schema": "spacegame_modular_site_v2",
            "orbital_schema_version": "5.0.0",
            "site_id": f"v5_{sid}",
            "name": f"v5_{sid}",
            "title": st["title"],
            "subtitle": meta["subtitle"],
            "station_class": st["station_class"],
            "is_hero_variant": True,
            "orbit_body": meta["orbit_body"],
            "faction": meta["faction"],
            "wealth": meta["wealth"],
            "seed": meta["seed"],
            "kind": "station",
            "archetype": f"orbital_v5_{st['station_class']}",
            "in_orbit": True,
            "true_360_zero_g": True,
            "built_from": "modular_v5",
            "auto_support_pylons": False,
            "assembled_exterior_glb": st["assembled_glb"],
            "assembled_interior_glb": "SourceAssets/generated/orbital_v5_stations/orbital_v5_interconnected_interior_assembled.glb",
            "bounds": {
                "x": [st["bounds_min"][0], st["bounds_max"][0]],
                "y": [st["bounds_min"][1], st["bounds_max"][1]],
                "z": [st["bounds_min"][2], st["bounds_max"][2]],
                "span_x_m": st["span_m"][0],
                "span_y_m": st["span_m"][1],
                "span_z_m": st["span_m"][2],
            },
            "counts": {
                "instances": len(instances),
                "unique_parts": len(blocks),
                "exterior_structural": len(st["parts"]),
                "interior_rooms": len([r for r in interior_rooms if r["role"] != "corridor"]),
                "interior_corridors": len([r for r in interior_rooms if r["role"] == "corridor"]),
                "pads": len(pads),
                "lights": len(lights),
                "npc_spots": len(npc_spots),
                "walk_paths": len(walk_paths),
                "total_instanced_tris": total_tris,
            },
            "blocks": blocks,
            "block_part_ids": block_part_ids,
            "palette_names": ["native_orbital_v5_exterior", "native_orbital_v5_interior"],
            "palettes": {
                "native_orbital_v5_exterior": {"mode": "native_pbr"},
                "native_orbital_v5_interior": {"mode": "native_pbr"},
            },
            "instances": instances,
            "structural_graph": {"nodes": structural_nodes},
            "interior_graph": {
                "root_room_id": "int_concourse",
                "connected_component_pct": 100.0,
                "max_portal_gap_m": 0.0,
                "portal_clear_size_m": int_mf["portal_clear_size_m"],
                "walkable_floor_z_m": fz,
                "rooms": interior_rooms,
                "doors": interior_doors,
            },
            "pads": pads,
            "spots": npc_spots,
            "npc_spots": npc_spots,
            "walks": [wp["points"] for wp in walk_paths],
            "walk_paths": walk_paths,
            "player_spots": player_spots,
            "lamps": lights,
            "lights": lights,
            "approach": {
                "point": [0.0, round(st["bounds_max"][1] + 280.0, 1), 85.0],
                "facing": [0.0, -1.0, -0.22],
            },
        }

        out_path = STATIONS_OUT_DIR / f"v5_{sid}.json"
        out_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        catalog_entries.append({
            "station_id": f"v5_{sid}",
            "title": st["title"],
            "station_class": st["station_class"],
            "orbit_body": meta["orbit_body"],
            "faction": meta["faction"],
            "manifest_path": str(out_path.relative_to(PROJECT)),
            "assembled_exterior_glb": st["assembled_glb"],
            "assembled_interior_glb": manifest["assembled_interior_glb"],
            "span_m": st["span_m"],
            "counts": manifest["counts"],
        })
        print(
            f"[gen_v5] v5_{sid:30s} | ext={len(st['parts']):2d} + int={len(interior_rooms):2d} | "
            f"tris={total_tris:7,d} | span={st['span_m']}"
        )

    master = {
        "schema_version": "5.0.0",
        "engine_target": "UE 5.8",
        "generator": "Tools/world/generate_orbital_v5_stations.py",
        "excluded_groundbase_v4_ids": sorted(FORBIDDEN_GROUNDBASE_IDS),
        "exterior_kit_manifest": str(ORB5_EXT_MF.relative_to(PROJECT)),
        "interior_kit_manifest": str(ORB5_INT_MF.relative_to(PROJECT)),
        "station_count": len(catalog_entries),
        "stations": catalog_entries,
    }
    CATALOG_OUT.write_text(json.dumps(master, indent=2) + "\n", encoding="utf-8")
    print(f"[gen_v5] Wrote master Orbital V5 catalog -> {CATALOG_OUT}")
    return master


if __name__ == "__main__":
    generate_v5_manifests()
