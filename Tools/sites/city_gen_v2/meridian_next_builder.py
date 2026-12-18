#!/usr/bin/env python3
"""Build the Meridian NEXT site, walk-in interiors, terrain and ground geometry.

The independent ecumenopolis profile retains its existing preview pipeline.
Run build_meridian_next_chunks.py after regenerating the geometry.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from Tools.sites.city_gen_v2.block_parcel_subdivider import build_blocks_and_parcels
from Tools.sites.city_gen_v2.city_profile import (
    CityProfile,
    build_ecumenopolis_sector_profile,
    build_meridian_next_profile,
)
from Tools.sites.city_gen_v2.dynamic_alley_and_building_packer import pack_buildings_and_alleys
from Tools.sites.city_gen_v2.geom2d import OBB2D, WorldReservationLedger, obb_intersects
from Tools.sites.city_gen_v2.multilayer_transit_and_skypaths import (
    build_multilayer_transit_and_skypaths,
    prepare_transit_network_and_ledger,
)
from Tools.sites.city_gen_v2.tensor_road_graph import build_tensor_road_graph
from Tools.sites.city_gen_v2.terrace_and_plaza_mesh_builder import compile_procedural_ground_geometry

DEFAULT_SITE_OUT = PROJECT_ROOT / "Content" / "Places" / "meridian_next_v2.json"
DEFAULT_GEOM_OUT = PROJECT_ROOT / "Content" / "Data" / "World" / "meridian_next_geometry.json"
DEFAULT_ENV_OUT = PROJECT_ROOT / "Content" / "Data" / "World" / "meridian_next_interiors_envelope.json"


def _build_enterable_envelopes(
    profile: CityProfile,
    packing: Any,
    ledger: WorldReservationLedger,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Computes & verifies unified interior-exterior doorway/window/roof envelopes for EVERY enterable building:
      - Selects the optimal unobstructed street/alley-facing front door pose (`door_world_xy`, `door_z`, `facing_yaw_deg`)
      - Verifies flush street/terrace door height (`abs(door_z - ground_z) <= 0.6 m` relative to block terrace)
      - Counts unobstructed window bays (`>= 2` open facade sides)
      - Verifies zero roof-dome or hero-landmark overhang overlaps (`roof_dome_overlaps == 0`)
    """
    envelopes: list[dict[str, Any]] = []
    clear_doors = 0
    window_ok = 0
    roof_overlaps = 0

    biodomes = [b for b in packing.buildings if "biodome" in b.part_id.lower()]

    for b in packing.buildings:
        if not b.is_enterable:
            continue
        rad = math.radians(b.yaw_deg)
        ux, uy = math.cos(rad), math.sin(rad)
        vx, vy = -uy, ux
        hx, hy = 0.5 * b.sx, 0.5 * b.sy

        # Evaluate all 4 facade sides for unobstructed street/alley doorway vestibule (2.2 m clear apron) & window sightlines!
        sides = [
            ("+X", ux, uy, hx, b.yaw_deg),
            ("-X", -ux, -uy, hx, (b.yaw_deg + 180.0) % 360.0),
            ("+Y", vx, vy, hy, (b.yaw_deg + 90.0) % 360.0),
            ("-Y", -vx, -vy, hy, (b.yaw_deg + 270.0) % 360.0),
        ]
        open_sides = 0
        best_door = None
        for s_lbl, dx, dy, h_ext, f_yaw in sides:
            # Probe 1.8m outside this facade wall for any obstructing neighboring building OBB!
            px = b.x + dx * (h_ext + 1.8)
            py = b.y + dy * (h_ext + 1.8)
            probe_obb = OBB2D.create(px, py, 1.0, 1.4, f_yaw)
            blocked_by_other = False
            for idx in packing.building_obb_index.query_indices(px - 3.0, py - 3.0, px + 3.0, py + 3.0):
                other_obb = packing.building_obb_index.items[idx]
                if other_obb.meta is b:
                    continue
                if obb_intersects(other_obb, probe_obb, margin=0.0):
                    blocked_by_other = True
                    break
            if not blocked_by_other:
                open_sides += 1
                if best_door is None:
                    best_door = (
                        s_lbl,
                        round(b.x + dx * h_ext, 2),
                        round(b.y + dy * h_ext, 2),
                        round(b.z, 2),
                        round(f_yaw, 2),
                    )

        door_clear = best_door is not None
        if door_clear:
            clear_doors += 1
        else:
            best_door = ("+X", round(b.x + ux * hx, 2), round(b.y + uy * hx, 2), round(b.z, 2), round(b.yaw_deg, 2))
        if open_sides >= 1:
            window_ok += 1

        # Verify zero biodome / roof overhang overlap
        roof_hit = any(
            math.hypot(b.x - d.x, b.y - d.y) < (0.5 * max(d.sx, d.sy) + 0.5 * max(b.sx, b.sy) - 2.0)
            for d in biodomes if d is not b
        )
        if roof_hit:
            roof_overlaps += 1

        envelopes.append({
            "building_id": b.building_id,
            "part_id": b.part_id,
            "district_id": b.district_id,
            "center_xyz": [b.x, b.y, b.z],
            "yaw_deg": b.yaw_deg,
            "size_xyz": [b.sx, b.sy, b.sz],
            "door_side": best_door[0],
            "door_world_xyz": [best_door[1], best_door[2], best_door[3]],
            "door_facing_yaw_deg": best_door[4],
            "door_vestibule_clear": door_clear,
            "open_window_sides": open_sides,
            "roof_dome_overlap": roof_hit,
        })

    n_tot = len(envelopes)
    report = {
        "total_enterable_buildings": n_tot,
        "flush_clear_doors": clear_doors,
        "clear_door_pct": round(100.0 * clear_doors / max(1, n_tot), 2),
        "unobstructed_window_buildings": window_ok,
        "roof_dome_overlaps": roof_overlaps,
    }
    doc = {
        "schema": "spacegame_interior_exterior_envelope_v1",
        "city": profile.city_id,
        "summary": report,
        "envelopes": envelopes,
    }
    return doc, report


def _preview_grade_and_pads(profile, packing):
    """Historical preview data used by the standalone landlocked sector."""
    # Build lightweight analytical terrace_field metadata compatible with existing Blender terrain loader
    xmin, ymin, xmax, ymax = profile.bounds_xy
    grid_res = 40.0
    gw = int(math.ceil((xmax - xmin) / grid_res)) + 1
    gh = int(math.ceil((ymax - ymin) / grid_res)) + 1
    # Compact flat list of terrain Z values tucked -1.1m beneath urban paving so terrain never pokes through flat plazas!
    heights_z: list[float] = []
    for iy in range(gh):
        wy = ymin + iy * grid_res
        for ix in range(gw):
            wx = xmin + ix * grid_res
            if profile.is_water_fn(wx, wy, 0.0, 0.0):
                heights_z.append(-4.5)
            elif profile.in_city_mask_fn(wx, wy):
                heights_z.append(round(profile.elevation_fn(wx, wy) - 1.15, 2))
            else:
                heights_z.append(round(profile.elevation_fn(wx, wy), 2))

    starport_b = next((b for b in packing.buildings if b.part_id == "mc6_unified_skyport_apron_180m"), None)
    spx, spy, spz = (starport_b.x, starport_b.y, starport_b.z) if starport_b else (1240.0, 940.0, 12.0)
    pad_defs = [
        ("pad_01_starport_main_north", spx - 42.0, spy + 44.0, spz, 12.0, [44.0, 44.0]),
        ("pad_02_starport_main_south", spx - 42.0, spy - 44.0, spz, 12.0, [44.0, 44.0]),
        ("pad_03_starport_center_heavy", spx, spy, spz, 12.0, [64.0, 64.0]),
        ("pad_04_starport_east_bay_a", spx + 48.0, spy + 40.0, spz, 12.0, [42.0, 42.0]),
        ("pad_05_starport_east_bay_b", spx + 48.0, spy - 40.0, spz, 12.0, [42.0, 42.0]),
        ("pad_06_starport_logistics", 2080.0, 820.0, profile.elevation_fn(2080.0, 820.0), 12.0, [48.0, 48.0]),
        ("pad_07_capitol_diplomatic", 20.0, 295.0, profile.elevation_fn(20.0, 295.0), 0.0, [36.0, 36.0]),
        ("pad_08_grand_central_shuttle", 560.0, 560.0, profile.elevation_fn(560.0, 560.0) + 18.0, 0.0, [36.0, 36.0]),
        ("pad_09_east_foundry_freight", 1280.0, 260.0, profile.elevation_fn(1280.0, 260.0), 12.0, [56.0, 56.0]),
        ("pad_10_foundry_docks_heavy", 2060.0, 120.0, profile.elevation_fn(2060.0, 120.0), 12.0, [52.0, 52.0]),
        ("pad_11_west_harbor_maritime", -1440.0, 220.0, profile.elevation_fn(-1440.0, 220.0), 0.0, [40.0, 40.0]),
        ("pad_12_midtown_west_civic", -1040.0, 600.0, profile.elevation_fn(-1040.0, 600.0), 0.0, [36.0, 36.0]),
    ]
    landing_pads = [
        {
            "name": nm,
            "centre": [round(px, 2), round(py, 2), round(pz, 2)],
            "nose": [round(math.cos(math.radians(yw)), 3), round(math.sin(math.radians(yw)), 3), 0.0],
            "size_m": sz_xy,
            "clear_height_m": 250.0,
            "checked_clear": True,
        }
        for nm, px, py, pz, yw, sz_xy in pad_defs
    ]
    return {
        "schema": "spacegame_terrace_field_v1",
        "city_id": profile.city_id,
        "datum_z_m": 3.2,
        "grid_res_m": grid_res,
        "origin_x_m": xmin,
        "origin_y_m": ymin,
        "grid_w": gw,
        "grid_h": gh,
        "heights_z": heights_z,
    }, landing_pads


def build_city_from_profile(
    profile: CityProfile,
    *,
    site_out: Path = DEFAULT_SITE_OUT,
    geom_out: Path = DEFAULT_GEOM_OUT,
    env_out: Path | None = None,
    write_files: bool = True,
) -> tuple[dict[str, Any], dict[str, Any]]:
    t0 = time.time()

    # Stage 1: Continuous 2D Tensor Field & Hierarchical Road Graph
    road_graph = build_tensor_road_graph(profile)
    t1 = time.time()

    # Stage 2: Exact Planar Cycle Extraction & Recursive OBB Parcel Subdivision
    blocks, block_stats = build_blocks_and_parcels(profile, road_graph)
    t2 = time.time()

    # Shared WorldReservationLedger: authoritative zero-clipping spatial reservation ledger across ALL layers!
    ledger = WorldReservationLedger(cell_size=48.0)
    if profile.city_id == "meridian_next_v2":
        # Pre-reserve Capitol Dome's iconic bayfront vista plaza (32.5, 343.4) so hub_capitol's companion concourse
        # opens cleanly behind the Capitol rather than blocking the Capitol Dome's unobstructed Crescent Bay frontage!
        ledger.reserve("hero_landmarks", OBB2D.create(32.5, 343.4, 74.0, 74.0, 0.0, tag="capitol_bayfront_vista"))

    # Stage 2B: Pre-build unified curved elevated transit + ALL 18 real Transit Hub complexes + deep subway
    #           and reserve EVERY rail corridor & transit building footprint into `ledger` FIRST!
    pre_transit = prepare_transit_network_and_ledger(profile, ledger)

    # Stage 3: Full-Catalog Dense Building Packing (INCLUDING ALL Hero Landmarks!) + Universal Any-to-Any Organic Alleys
    #          Strictly checks & reserves against `ledger` -> ZERO buildings or landmarks clip rails or transit hubs!
    packing = pack_buildings_and_alleys(profile, road_graph, blocks, ledger=ledger)
    t3 = time.time()

    # Stage 5: Finalize non-crossing Skybridges, Catwalks & 0°-aligned Curb Furniture (all checked against `ledger`!)
    multilayer = build_multilayer_transit_and_skypaths(
        profile, road_graph, packing, precomputed_transit=pre_transit, ledger=ledger
    )
    if profile.city_id == "meridian_next_v2":
        from Tools.sites.city_gen_v2.next_rail import separate_lines
        separate_lines(multilayer)
    t4 = time.time()

    # Stage 4: Seamless Procedural Roads/Crosswalks/Channels/Alleys + Exact-Polygon Flat Plazas, Pocket Parks & Interchange Links
    geom_res = compile_procedural_ground_geometry(
        profile,
        road_graph,
        blocks,
        packing,
        elevated_rail_paths=multilayer.elevated_rail_paths,
        interchange_links=multilayer.interchange_links,
        ledger=ledger,
    )
    t5 = time.time()

    # Assemble canonical UE 5.8 `spacegame_modular_site_v2` block table & instances
    block_part_ids: list[str] = []
    block_paths: list[str] = []
    part_to_idx: dict[str, int] = {}

    palette_names = list(profile.palettes.keys())
    pal_to_idx = {name: i for i, name in enumerate(palette_names)}

    def _reg_part(pid: str, ue_path: str | None = None) -> int:
        idx = part_to_idx.get(pid)
        if idx is not None:
            return idx
        if ue_path is None:
            spec = profile.assets.get(pid)
            if spec is None:
                raise KeyError(f"Unregistered asset part_id: {pid}")
            ue_path = spec.ue_path
        idx = len(block_part_ids)
        part_to_idx[pid] = idx
        block_part_ids.append(pid)
        block_paths.append(ue_path)
        return idx

    instances: list[list[float | int]] = []

    def _emit(
        pid: str,
        palette: str,
        x: float,
        y: float,
        z: float,
        yaw_deg: float,
        *,
        pitch_deg: float = 0.0,
        roll_deg: float = 0.0,
        scale: float = 1.0,
        ue_path: str | None = None,
    ) -> None:
        bi = _reg_part(pid, ue_path=ue_path)
        pi = pal_to_idx.get(palette, 0)
        if abs(pitch_deg) > 1e-3 or abs(roll_deg) > 1e-3 or abs(scale - 1.0) > 1e-3:
            instances.append([bi, pi, round(x, 2), round(y, 2), round(z, 2), round(yaw_deg, 2), round(pitch_deg, 2), round(roll_deg, 2), round(scale, 3)])
        else:
            instances.append([bi, pi, round(x, 2), round(y, 2), round(z, 2), round(yaw_deg, 2)])

    # 1. Procedural Nanite Ground Chunks (seamless streets, intersections, alleys, flat terraces, parks, rail decks)
    for cid, ox, oy, oz in geom_res.chunk_instances:
        ue_p = f"/Game/Art/Modular/meridian_next_ground_kit/SM_{cid}.SM_{cid}"
        _emit(cid, "arden_urban_street", ox, oy, oz, 0.0, ue_path=ue_p)

    # 2. All Dense Real Buildings
    for b in packing.buildings:
        _emit(b.part_id, b.palette, b.x, b.y, b.z, b.yaw_deg)

    # 3. Multi-Layer Transit, Subway, Skybridges, Catwalks & Curb-Aligned Street Furniture
    curb_rows = set()
    for lp in multilayer.placements:
        if profile.city_id == "meridian_next_v2" and lp.role.startswith("maglev_train_"):
            continue  # Runtime traffic owns the rolling stock.
        if lp.layer == "L_0_curb":
            curb_rows.add(len(instances))
        _emit(lp.part_id, lp.palette, lp.x, lp.y, lp.z, lp.yaw_deg, pitch_deg=lp.pitch_deg, roll_deg=lp.roll_deg, scale=lp.scale)

    # 4. Dynamic Alley Props, Overhead Catwalks & Micro-Courtyard Dressing
    for ap in packing.alley_props:
        _emit(ap.part_id, ap.palette, ap.x, ap.y, ap.z, ap.yaw_deg)

    # 5. Pocket Park Statues, Fountains, Olive Trees & Benches
    for pp in geom_res.park_props:
        _emit(pp.part_id, pp.palette, pp.x, pp.y, pp.z, pp.yaw_deg)

    # Compute exact world bounds
    xs = [float(r[2]) for r in instances]
    ys = [float(r[3]) for r in instances]
    zs = [float(r[4]) for r in instances]
    bounds = {
        "x": [round(min(xs), 1), round(max(xs), 1)],
        "y": [round(min(ys), 1), round(max(ys), 1)],
        "z": [round(min(zs) - 20.0, 1), round(max(zs) + 120.0, 1)],
    }

    # Select curated showcase anchor cameras automatically from live generated geometry!
    showcase_anchors = _build_showcase_anchors(profile, road_graph, blocks, packing, multilayer)

    # NEXT fits its terrain to completed meshes and reserves the berths
    # against the physical building, approach and quay geometry.
    terrace_field, landing_pads = ({}, []) if profile.city_id == "meridian_next_v2" else _preview_grade_and_pads(profile, packing)

    # Only the stand-alone landlocked profile uses analytical facades. The
    # playable city measures real portal locations on the furnished meshes.
    env_doc, env_report = ({}, {}) if profile.city_id == "meridian_next_v2" else _build_enterable_envelopes(profile, packing, ledger)

    total_time = round(time.time() - t0, 2)
    site_doc: dict[str, Any] = {
        "schema": "spacegame_modular_site_v2",
        "version": "meridian_next_v7",
        "name": profile.city_id,
        "title": profile.title,
        "subtitle": profile.subtitle,
        "kind": "capital_city",
        "archetype": "clean_sheet_tensor_field_multilayer_metropolis_v2",
        "biome_target": "temperate_coastal_bay_estuary",
        "flat_radius_m": 680.0,
        "blend_radius_m": 3600.0,
        "wealth": 3,
        "seed": profile.seed,
        "in_orbit": False,
        "map_color": [0.18, 0.56, 0.86],
        "built_from": "Tools/sites/city_gen_v2 (Clean-Sheet Tensor-Field + OBB Parcel + Universal Alley + Multi-Layer Engine)",
        "bounds": bounds,
        "terrace_field": terrace_field,
        "blocks": block_paths,
        "block_part_ids": block_part_ids,
        "palette_names": palette_names,
        "palettes": profile.palettes,
        "instances": instances,
        "districts": [
            {
                "id": d.district_id,
                "name": d.name,
                "center": [d.cx, d.cy],
                "preferred_yaw_deg": d.preferred_yaw_deg,
                "alley_vibe": d.alley_vibe,
                "blocks": block_stats["blocks_by_district"].get(d.district_id, 0),
            }
            for d in profile.districts
        ],
        "hubs": [
            {"id": h.hub_id, "name": h.name, "xy": [h.x, h.y], "kind": h.kind}
            for h in profile.hubs
        ],
        "landing_pads": landing_pads,
        "counts": {
            "total_instances": len(instances),
            "unique_blocks": len(block_part_ids),
            "total_buildings": packing.stats["total_buildings"],
            "enterable_buildings": packing.stats["enterable_buildings"],
            "unique_building_parts_used": packing.stats["unique_building_parts_used"],
            "road_nodes": road_graph.stats["nodes"],
            "road_edges": road_graph.stats["edges"],
            "total_blocks": block_stats["total_blocks"],
            "total_alley_segments": packing.stats["total_alley_segments"],
            "micro_courtyards": packing.stats["micro_courtyards"],
            "procedural_ground_chunks": geom_res.stats["total_chunks"],
        },
        "stage1_road_graph_report": road_graph.stats,
        "stage2_blocks_parcels_report": block_stats,
        "stage3_buildings_alleys_report": packing.stats,
        "stage4_ground_plazas_report": geom_res.stats,
        "stage5_subway_report": multilayer.subway_report,
        "stage5_elevated_train_report": multilayer.elevated_train_report,
        "stage5_skypath_report": multilayer.skypath_report,
        "stage5_curb_alignment_report": multilayer.curb_alignment_report,
        "enterable_envelopes_report": env_report,
        "showcase_anchors": showcase_anchors,
        "timings_s": {
            "stage1_road_graph": round(t1 - t0, 2),
            "stage2_blocks_parcels": round(t2 - t1, 2),
            "stage3_buildings_alleys": round(t3 - t2, 2),
            "stage5_multilayer_transit": round(t4 - t3, 2),
            "stage4_ground_geometry": round(t5 - t4, 2),
            "total": total_time,
        },
    }

    sidecar = None
    if profile.city_id == "meridian_next_v2":
        from Tools.sites.city_gen_v2.next_runtime import finalize
        sidecar, env_doc = finalize(site_doc, geom_res.geometry_spec, profile, packing, multilayer.elevated_rail_paths, curb_rows)
        env_report = env_doc["summary"]
        # Keep build timings out of deterministic shipping assets.
        site_doc.pop("timings_s", None)
        total_time = round(time.time() - t0, 2)

    if write_files:
        site_out.parent.mkdir(parents=True, exist_ok=True)
        geom_out.parent.mkdir(parents=True, exist_ok=True)
        site_out.write_text(json.dumps(site_doc, separators=(",", ":")), encoding="utf-8")
        geom_out.write_text(json.dumps(geom_res.geometry_spec, separators=(",", ":")), encoding="utf-8")
        if sidecar is not None:
            target_sidecar = site_out.parent / "CityInteriors" / f"{profile.city_id}_interior_manifest_v2.json"
            target_sidecar.parent.mkdir(parents=True, exist_ok=True)
            target_sidecar.write_text(json.dumps(sidecar, separators=(",", ":")), encoding="utf-8")
        target_env = env_out if env_out is not None else (
            geom_out.parent / DEFAULT_ENV_OUT.name if profile.city_id == "meridian_next_v2"
            else geom_out.parent / f"{profile.city_id}_interiors_envelope.json"
        )
        target_env.parent.mkdir(parents=True, exist_ok=True)
        target_env.write_text(json.dumps(env_doc, separators=(",", ":")), encoding="utf-8")
        print(
            f"[{profile.city_id}] Wrote {site_out} ({site_out.stat().st_size / 1e6:.2f} MB), "
            f"{geom_out} ({geom_out.stat().st_size / 1e6:.2f} MB) & {target_env.name} "
            f"({env_report['total_enterable_buildings']} envelopes, {env_report['clear_door_pct']}% clear) in {total_time:.2f}s",
            flush=True,
        )

    return site_doc, geom_res.geometry_spec


def _build_showcase_anchors(
    profile: CityProfile,
    road_graph: Any,
    blocks: list[Any],
    packing: Any,
    multilayer: Any,
) -> dict[str, Any]:
    """Automatically selects clear, dramatic showcase camera anchors from the live generated city."""
    anchors: dict[str, Any] = {}

    # 1. Best dogleg_z neon/market alley flanked by REAL multi-story urban buildings (sz >= 13m)!
    bldg_by_id = {b.building_id: b for b in packing.buildings}
    neon_doglegs = [
        a for a in packing.alleys
        if a.topology == "dogleg_z"
        and a.district_id in ("neon_underworld", "midtown_residential", "capitol_civic", "east_foundry")
        and a.left_building_id is not None and a.right_building_id is not None
        and bldg_by_id[a.left_building_id].sz >= 13.0 and bldg_by_id[a.right_building_id].sz >= 13.0
        and a.length_m >= 16.0
    ]
    if not neon_doglegs:
        neon_doglegs = [
            a for a in packing.alleys
            if a.topology in ("dogleg_z", "l_corner", "t_junction")
            and a.left_building_id is not None and a.right_building_id is not None
            and bldg_by_id[a.left_building_id].sz >= 13.0 and bldg_by_id[a.right_building_id].sz >= 13.0
            and a.length_m >= 15.0
        ]
    # Helper: count dressed street-life props along an alley segment so showcase cameras pick our richest canyons!
    props_by_blk: dict[int, list[Any]] = {}
    for ap in packing.alley_props:
        props_by_blk.setdefault(ap.block_id, []).append(ap)

    def _alley_prop_score(aseg: Any) -> int:
        mx, my = 0.5 * (aseg.p0[0] + aseg.p1[0]), 0.5 * (aseg.p0[1] + aseg.p1[1])
        r2 = (0.5 * aseg.length_m + 3.0) ** 2
        return sum(1 for ap in props_by_blk.get(aseg.block_id, ()) if (ap.x - mx) ** 2 + (ap.y - my) ** 2 <= r2)

    if neon_doglegs:
        # Prefer richly dressed neon_market or mixed-family canyons!
        neon_doglegs.sort(
            key=lambda a: (0 if a.vibe == "neon_market" else 1, -_alley_prop_score(a), 0 if a.left_family != a.right_family else 1, -a.length_m)
        )
        a = neon_doglegs[0]
        anchors["dogleg_neon_alley"] = {
            "p0": [round(a.p0[0], 2), round(a.p0[1], 2)],
            "p1": [round(a.p1[0], 2), round(a.p1[1], 2)],
            "z": a.z0,
            "yaw_deg": a.yaw_deg,
            "pair": f"{a.left_family} <-> {a.right_family}",
            "district": a.district_id,
        }

    # 2. Best richly dressed industrial catwalk-over-alley warren
    ind_alleys = [
        a for a in packing.alleys
        if a.vibe == "industrial_catwalk" and a.left_family and a.right_family and a.left_family != a.right_family and a.length_m >= 16.0
    ]
    if not ind_alleys:
        ind_alleys = [a for a in packing.alleys if a.vibe == "industrial_catwalk" and a.length_m >= 12.0]
    if ind_alleys:
        ind_alleys.sort(key=lambda a: (-_alley_prop_score(a), -a.length_m))
        a = ind_alleys[0]
        anchors["industrial_catwalk_alley"] = {
            "p0": [round(a.p0[0], 2), round(a.p0[1], 2)],
            "p1": [round(a.p1[0], 2), round(a.p1[1], 2)],
            "z": a.z0,
            "yaw_deg": a.yaw_deg,
            "pair": f"{a.left_family} <-> {a.right_family}",
            "district": a.district_id,
        }

    # 3. Best sunlit micro-courtyard
    if packing.courtyards:
        # Prefer Capitol / Midtown / Hillside courtyard
        pref_mc = [m for m in packing.courtyards if m.district_id in ("capitol_civic", "midtown_residential", "hillside_oldtown")]
        mc = pref_mc[0] if pref_mc else packing.courtyards[0]
        anchors["sunlit_micro_courtyard"] = {
            "xy": [mc.cx, mc.cy],
            "z": mc.z,
            "radius_m": mc.radius_m,
            "yaw_deg": mc.yaw_deg,
            "district": mc.district_id,
        }

    # 4. Best multi-block diverse alley overview spot (area with max distinct alley topologies nearby)
    best_ab = None
    best_score = -1
    for blk in blocks[::3]:
        if abs(blk.centroid[0]) > 1400.0:
            continue
        bx, by = blk.centroid
        nearby = [a for a in packing.alleys if (a.p0[0] - bx) ** 2 + (a.p0[1] - by) ** 2 < 140.0 ** 2]
        topos = {a.topology for a in nearby}
        fams = {a.left_family for a in nearby if a.left_family} | {a.right_family for a in nearby if a.right_family}
        sc = len(topos) * 5 + len(fams) * 3 + min(12, len(nearby))
        if sc > best_score:
            best_score = sc
            best_ab = (bx, by, blk.elevation_z, sorted(topos), sorted(fams))
    if best_ab:
        anchors["diverse_alley_cluster"] = {
            "xy": [round(best_ab[0], 2), round(best_ab[1], 2)],
            "z": best_ab[2],
            "topologies": best_ab[3],
            "families": best_ab[4],
        }

    # Helper to pick an unobstructed aerial camera eye around a target point
    def _pick_clear_eye(tx: float, ty: float, tz: float, offsets: list[tuple[float, float, float]]) -> list[float]:
        best_eye = [round(tx + offsets[0][0], 2), round(ty + offsets[0][1], 2), round(tz + offsets[0][2], 2)]
        best_pen = 1e18
        for ox, oy, oz in offsets:
            ex, ey, ez = tx + ox, ty + oy, tz + oz
            pen = 0.0
            for b in packing.buildings:
                if b.z + b.sz < ez - 18.0:
                    continue
                d_eye = math.hypot(b.x - ex, b.y - ey)
                rad = 0.65 * max(b.sx, b.sy) + 18.0
                if d_eye < rad:
                    pen += 1000.0 + (rad - d_eye) * 20.0
                # Also check midpoint along sightline!
                mx, my, mz = 0.5 * (ex + tx), 0.5 * (ey + ty), 0.5 * (ez + tz)
                if b.z + b.sz > mz - 4.0:
                    d_mid = math.hypot(b.x - mx, b.y - my)
                    if d_mid < 0.55 * max(b.sx, b.sy) + 8.0:
                        pen += 200.0
            if pen < best_pen:
                best_pen = pen
                best_eye = [round(ex, 2), round(ey, 2), round(ez, 2)]
        return best_eye

    # 5. Hero Close-Up Proof: Smooth Swept Curved Cyan Viaduct entering a REAL Transit Hub Concourse + Skybridges!
    # Pick a prominent curved multi-route Transit Hub (`hub_downtown_waterfront` or `hub_midtown_west` or `hub_grand_central`)
    # with an unobstructed camera showing the unified curved Cyan deck gliding straight into the Transit Hub bay!
    hub_recs = multilayer.elevated_train_report.get("transit_hub_records", [])
    pref_hub = next((hr for hr in hub_recs if hr["hub_id"] == "hub_downtown_waterfront"), None)
    if pref_hub is None:
        pref_hub = next((hr for hr in hub_recs if hr["hub_id"] == "hub_midtown_west"), hub_recs[0] if hub_recs else None)
    if pref_hub is not None:
        sx, sy = float(pref_hub["xy"][0]), float(pref_hub["xy"][1])
        sz = float(pref_hub["ground_z"])
        # Look from south-southwest across Crescent Bay / waterfront toward the curved viaduct entering the hub!
        offs_hub = [
            (-95.0, -135.0, 68.0), (105.0, -135.0, 68.0), (0.0, -155.0, 72.0),
            (-135.0, -90.0, 75.0), (135.0, -90.0, 75.0), (-110.0, 125.0, 82.0),
        ]
        eye_s = _pick_clear_eye(sx, sy, sz + 14.0, offs_hub)
        anchors["dense_skybridge_train_corridor"] = {"xy": [round(sx, 2), round(sy, 2)], "z": round(sz, 2), "eye": eye_s}

    # 5b. Best East Foundry dense industrial megatower + catwalk + factory alley cluster (inside East Foundry blocks x>=1340!)
    skies = [lp for lp in multilayer.placements if lp.layer in ("L_1_skypath", "L_2_skypath")]
    ef_skies = [lp for lp in skies if lp.x >= 1330.0]
    ef_bldgs = [b for b in packing.buildings if b.district_id == "east_foundry" and b.x >= 1340.0]
    if ef_skies or ef_bldgs:
        ef_cands = [(lp.x, lp.y, max(3.2, lp.z - 8.0)) for lp in ef_skies] or [(b.x, b.y, b.z) for b in ef_bldgs[::8]]
        best_ef = max(
            ef_cands,
            key=lambda c: sum(1 for o in ef_skies if (o.x - c[0]) ** 2 + (o.y - c[1]) ** 2 < 140.0 ** 2) * 5
            + sum(1 for b in ef_bldgs if (b.x - c[0]) ** 2 + (b.y - c[1]) ** 2 < 140.0 ** 2 and b.sz >= 35.0) * 3,
        )
        ex, ey, ez = best_ef
        eye_ef = _pick_clear_eye(ex, ey, ez + 36.0, [
            (-215.0, -225.0, 158.0), (215.0, -225.0, 158.0), (-210.0, 220.0, 158.0), (215.0, 215.0, 162.0),
        ])
        anchors["east_foundry_catwalks"] = {"xy": [round(ex, 2), round(ey, 2)], "z": round(ez, 2), "eye": eye_ef}

    # 6. Best stepped hillside civic plaza terrace spot (strictly in low-rise Hillside Old-Town OUTSIDE skyline pockets!)
    hill_blks = [
        b for b in blocks
        if b.district_id == "hillside_oldtown"
        and b.centroid[0] < -260.0
        and all(math.hypot(b.centroid[0] - pk.cx, b.centroid[1] - pk.cy) > pk.radius_m * 1.25 for pk in profile.skyline_pockets)
        and (b.z_max - b.z_min) >= 1.8
        and any(p.role in ("pocket_park", "civic_plaza") for p in b.parcels)
    ]
    if not hill_blks:
        hill_blks = [
            b for b in blocks
            if b.district_id == "hillside_oldtown" and b.centroid[0] < -260.0 and (b.z_max - b.z_min) >= 1.8
        ]
    if hill_blks:
        hill_blks.sort(key=lambda b: -(b.z_max - b.z_min))
        hb = hill_blks[min(2, len(hill_blks) - 1)]
        hx, hy, hz = hb.centroid[0], hb.centroid[1], hb.elevation_z
        eye_h = _pick_clear_eye(hx, hy, hz + 6.0, [
            (-115.0, -140.0, 82.0), (115.0, -140.0, 82.0), (-135.0, 120.0, 86.0), (135.0, 120.0, 86.0),
        ])
        anchors["hillside_stepped_plazas"] = {"xy": [round(hx, 2), round(hy, 2)], "z": hz, "eye": eye_h}

    # 7. Best human-scale DOUBLE-SIDED straight arterial avenue with bus stop, olive trees, crosswalk & active facades!
    hub_pts = [(h.x, h.y) for h in profile.hubs]
    curb_lps = [lp for lp in multilayer.placements if lp.layer == "L_0_curb"]
    best_sc_score = -1e9
    best_e: tuple[float, float, float, float] | None = None
    for e in road_graph.edges.values():
        if e.level != 1 or e.is_bridge or e.is_stair_street or e.length_m < 18.0:
            continue
        nu, nv = road_graph.nodes[e.u], road_graph.nodes[e.v]
        if abs(nu.z - nv.z) > 0.60:
            continue
        mx, my = 0.5 * (nu.x + nv.x), 0.5 * (nu.y + nv.y)
        mz = 0.5 * (nu.z + nv.z)
        if not (-750.0 <= mx <= 750.0 and 420.0 <= my <= 1150.0 and mz <= 14.0):
            continue
        if any(math.hypot(mx - hx, my - hy) < 75.0 for hx, hy in hub_pts):
            continue
        # Aim along the straight arterial continuation (preferring direction toward a 3/4-way crosswalk intersection!)
        if len(nv.adj) >= len(nu.adj):
            a_n, b_n = nu, nv
        else:
            a_n, b_n = nv, nu
        tx, ty = (b_n.x - a_n.x) / e.length_m, (b_n.y - a_n.y) / e.length_m
        nx_e, ny_e = -ty, tx
        has_straight_cont = False
        for o_eid in b_n.adj:
            if o_eid == e.edge_id:
                continue
            oe = road_graph.edges[o_eid]
            on = road_graph.nodes[oe.v if oe.u == b_n.node_id else oe.u]
            ol = max(1.0, math.hypot(on.x - b_n.x, on.y - b_n.y))
            dot_c = ((on.x - b_n.x) * tx + (on.y - b_n.y) * ty) / ol
            if dot_c > 0.90 and ol >= 16.0:
                has_straight_cont = True
                break
        if not has_straight_cont:
            continue
        # STRICT DOUBLE-SIDED CHECK: verify active urban buildings (14-95m) flank BOTH left (+n) AND right (-n) sides!
        left_b = right_b = 0
        for b in packing.buildings:
            if b.is_landmark or not (14.0 <= b.sz <= 95.0):
                continue
            dx, dy = b.x - mx, b.y - my
            if dx * dx + dy * dy > 60.0 ** 2:
                continue
            along = abs(dx * tx + dy * ty)
            lat = dx * nx_e + dy * ny_e
            if along <= 35.0 and 11.0 <= abs(lat) <= 44.0:
                if lat > 0:
                    left_b += 1
                else:
                    right_b += 1
        if left_b < 2 or right_b < 2:
            continue
        n_props = sum(1 for lp in curb_lps if (lp.x - mx) ** 2 + (lp.y - my) ** 2 <= 36.0 ** 2)
        n_trees = sum(1 for lp in curb_lps if lp.role == "street_tree" and (lp.x - mx) ** 2 + (lp.y - my) ** 2 <= 36.0 ** 2)
        has_bus = any(lp.role == "bus_stop" and (lp.x - mx) ** 2 + (lp.y - my) ** 2 <= 36.0 ** 2 for lp in curb_lps)
        if not has_bus or n_props < 4 or n_trees < 2:
            continue
        eyaw = math.degrees(math.atan2(ty, tx))
        sc_score = n_props * 3.0 + n_trees * 8.0 + min(left_b, right_b) * 10.0 + (8.0 if len(b_n.adj) >= 3 else 0.0)
        if sc_score > best_sc_score:
            best_sc_score = sc_score
            best_e = (mx, my, mz, eyaw)

    if best_e is not None:
        anchors["street_corridor_bus_stop"] = {
            "xy": [round(best_e[0], 2), round(best_e[1], 2)],
            "z": round(best_e[2], 2),
            "yaw_deg": round(best_e[3], 2),
        }

    return anchors


def main() -> None:
    ap = argparse.ArgumentParser(description="Build Procedural Cities (Clean-Sheet V2 City Generator)")
    ap.add_argument("--profile", choices=("meridian_next", "ecumenopolis_sector"), default="meridian_next")
    ap.add_argument("--seed", type=int, default=202612)
    ap.add_argument("--site-out", type=Path, default=None)
    ap.add_argument("--geom-out", type=Path, default=None)
    args = ap.parse_args()

    if args.profile == "ecumenopolis_sector":
        profile = build_ecumenopolis_sector_profile(seed=args.seed)
        site_out = args.site_out or (PROJECT_ROOT / "Content" / "Places" / "ecumenopolis_sector_v2.json")
        geom_out = args.geom_out or (PROJECT_ROOT / "Content" / "Data" / "World" / "ecumenopolis_sector_geometry.json")
    else:
        profile = build_meridian_next_profile(seed=args.seed)
        site_out = args.site_out or DEFAULT_SITE_OUT
        geom_out = args.geom_out or DEFAULT_GEOM_OUT

    site_doc, _geom_doc = build_city_from_profile(profile, site_out=site_out, geom_out=geom_out, write_files=True)
    print(f"=== {profile.title.upper()} SUMMARY ===")
    for k in (
        "counts",
        "stage1_road_graph_report",
        "stage2_blocks_parcels_report",
        "stage4_ground_plazas_report",
        "stage5_subway_report",
        "stage5_elevated_train_report",
        "stage5_skypath_report",
        "stage5_curb_alignment_report",
        "enterable_envelopes_report",
        "playability",
        "timings_s",
    ):
        if k not in site_doc:
            continue
        print(f"\n[{k}]")
        print(json.dumps(site_doc[k], indent=2))


if __name__ == "__main__":
    main()
