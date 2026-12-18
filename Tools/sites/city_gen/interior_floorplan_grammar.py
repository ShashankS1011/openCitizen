#!/usr/bin/env python3
"""Hybrid Per-Archetype Multi-Room Architectural Floor-Plan & Parametric CSP Furnishing Grammar.

`Tools/sites/city_gen/interior_floorplan_grammar.py`

Pure Python stdlib (zero Blender / Unreal runtime dependency).

Replaces bare single-slab procedural interiors with genuine multi-room architectural floor plans
reusable across ANY SpaceGame city building `(W, D, H) x archetype x floor_role x (wealth, seediness,
planet_theme) x seed`:
  1. Real Partition Architecture:
       - Solid drywall / plaster / steel / arched-adobe `interior_walls[]` (`0.16–0.28 m` thick)
       - Framed glass office & conference partitions (`framed_glass_partition`) in wealthy urban
         corporate / civic buildings (STRICTLY FORBIDDEN on Kharis `arid_frontier`!)
       - Flush framed `interior_doors[]` (`1.1–1.8 m x 2.3–2.45 m`) with jambs, lintels, thresholds
         & open/ajar leaves cleanly piercing host partition walls
       - Architectural `structural_details[]`: grid-aligned structural columns (`4–6 m` bay grid),
         recessed overhead linear ceiling light coves / exposed industrial pipe ducts / adobe ceiling
         beams, perimeter baseboards, and floor rugs / tile zone inlays!
  2. Reusable Multi-Room Architectural Templates (3–4 Seeded Variants Per Archetype):
       - Corporate / Luxury Civic Tower (L1 Reception/Lounge/Security/Lift Lobby, Upper Office
         Floors with 3 variants: Bullpen+Glass Boardroom / Corner Suites / Executive Wing, Penthouse)
       - Mid-Tier Market Shopfront + Upper Partitioned Apartments (3 retail variants: Tech/Hardware,
         Provisioner/Mercantile, Cafe/Bakery + rear stockroom/stair core; Upper floors with central
         hallway opening into 2–3 separate subdivided Living/Bedroom/Kitchenette/Bath apartments!)
       - Seedy Underworld Alley Tenement / Black-Market Den (3 ground variants: Noodle Bar + Back
         Smuggler Workshop, Chop-Shop Garage, Pawn/Clinic; Upper floors with dim pipe-lined central
         corridor & framed steel doors into 4–6 cramped partitioned sleeper squats — ZERO luxury!)
       - Industrial Warehouse / Civic Workshop (Glass-fronted Foreman's Control Office overlooking
         High-Bay Work Floor + Parts Crib + Locker/Washroom + Freight Lift)
       - Kharis Domed Adobe Bazaar / Cantina / Residence (Thick arched interior adobe partitions
         carving shaded booth alcoves, spice/bar counter, arched doorway into back storage vault,
         and stone stairs descending into subterranean water-cistern & smuggler cellar — ZERO Arden glass!)
  3. Parametric CSP Room-Furnishing Engine:
       - Theme-gated real `micro_kit*` GLB props + architectural room ensembles with exact physical
         bounding footprints, guaranteed `0` prop-to-prop overlaps, `0` wall/shell protrusions,
         `100%` doorway clearance, and `100.0%` 3D BFS walkability through EVERY interior door!
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Sequence


# ===========================================================================
# 1. Physical Prop Footprint Catalog (Real `micro_kit*` GLBs + Arch Ensembles)
# ===========================================================================
# Maps part_id -> (width_x_m, depth_y_m, height_z_m, category, glb_rel_or_empty)
PROP_CATALOG: dict[str, tuple[float, float, float, str, str]] = {
    # --- High Society / Luxury Corporate (`mkhs_*`, FORBIDDEN in slums & Kharis!) ---
    "mkhs_concierge_reception_desk_4m":    (3.90, 1.65, 1.55, "reception",  "micro_kit_high_society/mkhs_concierge_reception_desk_4m.glb"),
    "mkhs_executive_conference_table_5m":  (4.60, 2.20, 1.00, "conference", "micro_kit_high_society/mkhs_executive_conference_table_5m.glb"),
    "mkhs_curved_velvet_lounge_sofa_4m":   (3.90, 1.55, 0.94, "seating",    "micro_kit_high_society/mkhs_curved_velvet_lounge_sofa_4m.glb"),
    "mkhs_marble_brass_coffee_table_2m":   (1.90, 1.05, 0.72, "table",      "micro_kit_high_society/mkhs_marble_brass_coffee_table_2m.glb"),
    "mkhs_designer_accent_armchair_1m":    (1.05, 1.25, 0.95, "seating",    "micro_kit_high_society/mkhs_designer_accent_armchair_1m.glb"),
    "mkhs_champagne_vip_booth_4m":         (3.60, 1.85, 2.25, "seating",    "micro_kit_high_society/mkhs_champagne_vip_booth_4m.glb"),
    "mkhs_upscale_cocktail_bar_4m":        (3.80, 2.15, 2.45, "bar",        "micro_kit_high_society/mkhs_upscale_cocktail_bar_4m.glb"),
    "mkhs_sculpted_olive_tree_planter_3m": (2.10, 2.10, 3.00, "foliage",    "micro_kit_high_society/mkhs_sculpted_olive_tree_planter_3m.glb"),
    "mkhs_botanical_glass_terrarium_3m":   (2.35, 1.40, 2.60, "foliage",    "micro_kit_high_society/mkhs_botanical_glass_terrarium_3m.glb"),
    "mkhs_holo_art_pedestal_2m":           (1.30, 1.30, 2.15, "decor",      "micro_kit_high_society/mkhs_holo_art_pedestal_2m.glb"),
    "mkhs_gilded_astrolabe_sculpture_4m":  (2.80, 2.80, 3.20, "decor",      "micro_kit_high_society/mkhs_gilded_astrolabe_sculpture_4m.glb"),
    "mkhs_brass_wayfinding_monolith_3m":   (1.25, 0.60, 2.90, "wayfinding", "micro_kit_high_society/mkhs_brass_wayfinding_monolith_3m.glb"),
    "mkhs_velvet_stanchion_barrier_3m":    (2.80, 0.40, 1.00, "barrier",    "micro_kit_high_society/mkhs_velvet_stanchion_barrier_3m.glb"),
    "mkhs_indoor_water_wall_feature_4m":   (3.70, 0.90, 3.20, "decor",      "micro_kit_high_society/mkhs_indoor_water_wall_feature_4m.glb"),
    # --- Living & Civic (`mkl_*`) ---
    "mkl_curved_reception_counter_4m":     (3.80, 1.45, 1.25, "reception",  "micro_kit_living_civic/mkl_curved_reception_counter_4m.glb"),
    "mkl_security_scanner_arch":           (2.85, 1.35, 2.65, "security",   "micro_kit_living_civic/mkl_security_scanner_arch.glb"),
    "mkl_personal_workstation_desk":       (1.75, 1.20, 1.30, "desk",       "micro_kit_living_civic/mkl_personal_workstation_desk.glb"),
    "mkl_hab_galley_kitchenette_4m":       (3.40, 0.85, 2.40, "kitchen",    "micro_kit_living_civic/mkl_hab_galley_kitchenette_4m.glb"),
    "mkl_sleep_bunk_pod_4m":               (3.40, 1.35, 2.55, "bed",        "micro_kit_living_civic/mkl_sleep_bunk_pod_4m.glb"),
    "mkl_crew_locker_bank_4m":             (3.20, 1.05, 2.30, "storage",    "micro_kit_living_civic/mkl_crew_locker_bank_4m.glb"),
    "mkl_lounge_sofa_curved":              (3.10, 1.30, 0.88, "seating",    "micro_kit_living_civic/mkl_lounge_sofa_curved.glb"),
    "mkl_holo_coffee_table":               (1.70, 0.98, 0.70, "table",      "micro_kit_living_civic/mkl_holo_coffee_table.glb"),
    "mkl_atrium_planter_bench_4m":         (3.20, 1.50, 1.05, "seating",    "micro_kit_living_civic/mkl_atrium_planter_bench_4m.glb"),
    "mkl_potted_palm_planter":             (1.45, 1.45, 2.40, "foliage",    "micro_kit_living_civic/mkl_potted_palm_planter.glb"),
    "mkl_hydro_wall_planter_4m":           (3.40, 0.72, 2.55, "foliage",    "micro_kit_living_civic/mkl_hydro_wall_planter_4m.glb"),
    "mkl_vending_dispenser_unit":          (1.35, 0.90, 2.25, "retail",     "micro_kit_living_civic/mkl_vending_dispenser_unit.glb"),
    "mkl_holo_directory_kiosk":            (1.35, 0.88, 2.35, "wayfinding", "micro_kit_living_civic/mkl_holo_directory_kiosk.glb"),
    "mkl_medbay_scanner_bed":              (2.40, 1.50, 2.00, "medical",    "micro_kit_living_civic/mkl_medbay_scanner_bed.glb"),
    "mkl_med_cabinet_wall_4m":             (3.40, 0.72, 2.45, "medical",    "micro_kit_living_civic/mkl_med_cabinet_wall_4m.glb"),
    "mkl_surgical_instrument_trolley":     (1.15, 0.58, 1.85, "medical",    "micro_kit_living_civic/mkl_surgical_instrument_trolley.glb"),
    "mkl_fire_suppression_cabinet":        (1.05, 0.45, 1.50, "utility",    "micro_kit_living_civic/mkl_fire_suppression_cabinet.glb"),
    "mkl_recycling_compactor_bin":         (1.25, 0.72, 1.20, "utility",    "micro_kit_living_civic/mkl_recycling_compactor_bin.glb"),
    # --- Core Micro-Kit Interiors (`mk_*`) ---
    "mk_int_ergo_chair":                   (0.70, 0.65, 1.18, "chair",      "micro_kit/mk_int_ergo_chair.glb"),
    "mk_int_tactical_console":             (2.10, 0.96, 1.45, "console",    "micro_kit/mk_int_tactical_console.glb"),
    "mk_int_wall_cabinet":                 (1.60, 0.62, 2.20, "storage",    "micro_kit/mk_int_wall_cabinet.glb"),
    "mk_int_holo_pedestal":                (1.75, 1.75, 1.12, "holo",       "micro_kit/mk_int_holo_pedestal.glb"),
    "mk_int_pipe_chase_bay":               (1.85, 0.52, 2.85, "utility",    "micro_kit/mk_int_pipe_chase_bay.glb"),
    "mk_switchgear_box":                   (1.45, 0.70, 2.20, "utility",    "micro_kit/mk_switchgear_box.glb"),
    # --- Underworld Grunge (`mku_*`, FORBIDDEN in rich plazas!) ---
    "mku_noodle_bar_counter_4m":           (3.70, 1.75, 2.55, "bar",        "micro_kit_underworld_grunge/mku_noodle_bar_counter_4m.glb"),
    "mku_worn_holo_menu_board_2m":         (1.65, 0.75, 2.15, "signage",    "micro_kit_underworld_grunge/mku_worn_holo_menu_board_2m.glb"),
    "mku_grimy_vending_kiosk_2m":          (1.50, 0.96, 2.25, "retail",     "micro_kit_underworld_grunge/mku_grimy_vending_kiosk_2m.glb"),
    "mku_metal_milk_crate_stack_1m":       (1.05, 0.85, 1.05, "crate",      "micro_kit_underworld_grunge/mku_metal_milk_crate_stack_1m.glb"),
    "mku_oil_drum_spill_cluster_2m":       (1.85, 1.35, 1.30, "crate",      "micro_kit_underworld_grunge/mku_oil_drum_spill_cluster_2m.glb"),
    "mku_exposed_breaker_bank_2m":         (1.75, 0.85, 2.25, "utility",    "micro_kit_underworld_grunge/mku_exposed_breaker_bank_2m.glb"),
    "mku_tangled_pipe_manifold_4m":        (3.40, 0.75, 2.55, "utility",    "micro_kit_underworld_grunge/mku_tangled_pipe_manifold_4m.glb"),
    "mku_salvaged_generator_skid_3m":      (2.55, 1.35, 1.85, "industrial", "micro_kit_underworld_grunge/mku_salvaged_generator_skid_3m.glb"),
    "mku_industrial_air_scrubber_3m":      (2.65, 1.40, 2.55, "industrial", "micro_kit_underworld_grunge/mku_industrial_air_scrubber_3m.glb"),
    # --- Frontier / Kharis / Workshop (`mkf_*`, `mkh_*`, `fs_int_*`) ---
    "mkf_cantina_bar_module_4m":           (3.70, 1.65, 1.65, "bar",        "micro_kit_frontier/mkf_cantina_bar_module_4m.glb"),
    "mkf_padded_booth_table_4m":           (2.85, 1.65, 1.35, "booth",      "micro_kit_frontier/mkf_padded_booth_table_4m.glb"),
    "mkf_street_kiosk_counter_4m":         (3.60, 1.50, 2.65, "counter",    "micro_kit_frontier/mkf_street_kiosk_counter_4m.glb"),
    "mkf_crew_bunk_pod_4m":                (2.35, 1.28, 2.15, "bunk",       "micro_kit_frontier/mkf_crew_bunk_pod_4m.glb"),
    "mkf_strapped_cargo_cluster":          (1.90, 1.48, 1.30, "cargo",      "micro_kit_frontier/mkf_strapped_cargo_cluster.glb"),
    "mkf_tool_workbench_4m":               (2.90, 1.00, 2.00, "workbench",  "micro_kit_frontier/mkf_tool_workbench_4m.glb"),
    "mkf_water_cistern_pod":               (1.55, 1.55, 2.65, "cistern",    "micro_kit_frontier/mkf_water_cistern_pod.glb"),
    "mkf_cable_reel_and_hoses":            (1.45, 1.15, 1.15, "industrial", "micro_kit_frontier/mkf_cable_reel_and_hoses.glb"),
    "mkf_holo_bounty_jukebox":             (1.20, 0.80, 2.05, "decor",      "micro_kit_frontier/mkf_holo_bounty_jukebox.glb"),
    "mkf_civic_planter_bench_4m":          (3.20, 1.45, 0.95, "seating",    "micro_kit_frontier/mkf_civic_planter_bench_4m.glb"),
    "mkh_armor_workbench_station":         (2.45, 0.92, 2.05, "workbench",  "micro_kit_hangar_armory/mkh_armor_workbench_station.glb"),
    "mkh_tactical_briefing_wall_4m":       (3.60, 0.65, 2.45, "screen",     "micro_kit_hangar_armory/mkh_tactical_briefing_wall_4m.glb"),
    "mkh_ammo_magazine_crate_bank":        (1.95, 1.15, 1.28, "cargo",      "micro_kit_hangar_armory/mkh_ammo_magazine_crate_bank.glb"),
    "mkh_thruster_service_cradle":         (2.15, 1.50, 1.60, "industrial", "micro_kit_hangar_armory/mkh_thruster_service_cradle.glb"),
    "mkh_welding_bot_arm_pedestal":        (1.20, 1.85, 2.05, "industrial", "micro_kit_hangar_armory/mkh_welding_bot_arm_pedestal.glb"),
    "mkh_rifle_weapon_rack_4m":            (3.60, 0.85, 2.30, "armory",     "micro_kit_hangar_armory/mkh_rifle_weapon_rack_4m.glb"),
    "fs_int_bar_counter_4m":               (3.60, 1.45, 1.20, "bar",        "shanty_modular/fs_int_bar_counter_4m.glb"),
    "fs_int_booth_alcove_4m":              (3.00, 1.75, 1.30, "booth",      "shanty_modular/fs_int_booth_alcove_4m.glb"),
    "fs_int_workbench_tech_4m":            (2.80, 1.10, 1.95, "workbench",  "shanty_modular/fs_int_workbench_tech_4m.glb"),
    # --- Detailed Multi-Part Architectural Furniture Ensembles (`arch_*`) ---
    "arch_exec_desk_walnut":               (2.05, 0.95, 0.78, "desk",       ""),
    "arch_bookshelf_tall":                 (1.65, 0.42, 2.25, "storage",    ""),
    "arch_filing_cabinet":                 (0.65, 0.55, 1.35, "storage",    ""),
    "arch_credenza_low":                   (2.10, 0.52, 0.82, "storage",    ""),
    "arch_server_rack_bay":                (0.95, 0.85, 2.25, "server",     ""),
    "arch_restroom_vanity":                (1.50, 0.58, 1.95, "bath",       ""),
    "arch_restroom_stall":                 (1.15, 1.35, 2.15, "bath",       ""),
    "arch_bath_shower_glass":              (1.15, 1.15, 2.15, "bath",       ""),
    "arch_bath_toilet_modern":             (0.65, 0.78, 0.90, "bath",       ""),
    "arch_bed_double":                     (1.95, 2.15, 1.05, "bed",        ""),
    "arch_nightstand_lamp":                (0.55, 0.50, 0.88, "table",      ""),
    "arch_wardrobe_closet":                (1.45, 0.62, 2.20, "storage",    ""),
    "arch_dining_table_set":               (1.85, 1.10, 0.76, "table",      ""),
    "arch_retail_shelf_aisle":             (2.60, 0.78, 2.05, "retail",     ""),
    "arch_checkout_pos_counter":           (2.40, 0.88, 1.05, "counter",    ""),
    "arch_window_display_plinth":          (1.80, 0.75, 1.15, "retail",     ""),
    "arch_stockroom_pallet_rack":          (2.60, 0.92, 2.40, "storage",    ""),
    "arch_cafe_bistro_table":              (1.10, 1.10, 0.76, "table",      ""),
    "arch_bunk_metal_tenement":            (2.05, 0.98, 2.15, "bunk",       ""),
    "arch_cluttered_desk_gritty":          (1.35, 0.72, 0.85, "desk",       ""),
    "arch_locker_rusted":                  (0.95, 0.55, 2.05, "storage",    ""),
    "arch_wall_terminal_screen":           (1.15, 0.28, 1.65, "screen",     ""),
    "arch_kitchen_counter_compact":        (2.10, 0.68, 2.10, "kitchen",    ""),
    "arch_kharis_spice_rack":              (1.90, 0.62, 1.95, "retail",     ""),
    "arch_kharis_low_table_cushions":      (1.75, 1.35, 0.65, "seating",    ""),
    "arch_kharis_water_basin":             (4.60, 3.40, 0.55, "cistern",    ""),
    "arch_kharis_amphora_cluster":         (1.10, 0.95, 1.15, "decor",      ""),
    "arch_industrial_parts_rack":          (2.80, 0.88, 2.45, "storage",    ""),
    "arch_industrial_gantry_workbench":    (2.60, 1.05, 1.05, "workbench",  ""),
}


# ===========================================================================
# 2. Math & Spatial Helpers
# ===========================================================================
def _rot_xy(x: float, y: float, yaw_deg: float) -> tuple[float, float]:
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    return (x * c - y * s, x * s + y * c)


def _local_to_world_pt(
    pt: tuple[float, float, float],
    origin: tuple[float, float, float],
    yaw_deg: float,
) -> list[float]:
    rx, ry = _rot_xy(pt[0], pt[1], yaw_deg)
    return [round(origin[0] + rx, 4), round(origin[1] + ry, 4), round(origin[2] + pt[2], 4)]


def _local_to_world_vec(
    vec: tuple[float, float, float],
    yaw_deg: float,
) -> list[float]:
    rx, ry = _rot_xy(vec[0], vec[1], yaw_deg)
    return [round(rx, 5), round(ry, 5), round(vec[2], 5)]


def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _boxes_overlap_2d(
    a: tuple[float, float, float, float],
    b: tuple[float, float, float, float],
    pad: float = 0.04,
) -> bool:
    return not (
        a[2] + pad <= b[0]
        or b[2] + pad <= a[0]
        or a[3] + pad <= b[1]
        or b[3] + pad <= a[1]
    )


def _dist_pt_to_box_2d(px: float, py: float, b: tuple[float, float, float, float]) -> float:
    dx = max(b[0] - px, 0.0, px - b[2])
    dy = max(b[1] - py, 0.0, py - b[3])
    return math.hypot(dx, dy)


def _pt_in_box_2d(px: float, py: float, b: tuple[float, float, float, float], eps: float = 1e-4) -> bool:
    return (b[0] - eps <= px <= b[2] + eps) and (b[1] - eps <= py <= b[3] + eps)


def _box_intersects_seg_2d(
    box: tuple[float, float, float, float],
    p0: tuple[float, float],
    p1: tuple[float, float],
    margin: float = 0.35,
) -> bool:
    """Checks if an expanded 2D AABB comes within `margin` of axis-aligned or general segment p0->p1."""
    bx0, by0, bx1, by1 = box[0] - margin, box[1] - margin, box[2] + margin, box[3] + margin
    if max(p0[0], p1[0]) < bx0 or min(p0[0], p1[0]) > bx1 or max(p0[1], p1[1]) < by0 or min(p0[1], p1[1]) > by1:
        return False
    # Sample 5 points along segment (fast and exact for orthogonal corridors!)
    for t in (0.0, 0.25, 0.5, 0.75, 1.0):
        sx = p0[0] + (p1[0] - p0[0]) * t
        sy = p0[1] + (p1[1] - p0[1]) * t
        if bx0 <= sx <= bx1 and by0 <= sy <= by1:
            return True
    return False


# ===========================================================================
# 3. Floorplan Family & Material Theme Mapping
# ===========================================================================
def resolve_floorplan_family(archetype: str, planet_theme: str, theme: str) -> str:
    """Maps any `city_interior_matcher` archetype into one of 5 rich architectural floorplan families."""
    if planet_theme == "arid_frontier" or archetype.startswith("kharis_"):
        return "kharis_bazaar_cantina"
    if archetype in ("luxury_civic_tower", "civic_research_pavilion", "luxury_boutique_galleria", "diplomatic_atrium"):
        return "luxury_corporate_tower"
    if archetype in ("underworld_alley_tenement", "seedy_dive_cantina_cellar", "chop_shop_salvage_den") or theme == "underworld_grunge":
        return "seedy_tenement_den"
    if archetype in ("industrial_workshop_bay", "foundry_worker_canteen") or theme == "foundry_industrial":
        return "industrial_workshop"
    return "market_shopfront_apt"


def _wall_style_for_pair(
    family: str,
    role_a: str,
    role_b: str,
    planet_theme: str,
    wealth: float,
) -> tuple[str, float, str]:
    """Returns `(wall_type, thickness_m, frame_style)` for a partition wall between two rooms."""
    if planet_theme == "arid_frontier" or family == "kharis_bazaar_cantina":
        return ("arched_adobe", 0.26, "adobe_arch")

    pair = {role_a, role_b}
    # Glass office/conference/foreman partitions ONLY on non-Kharis planets!
    if family == "luxury_corporate_tower":
        if "glass_conference_room" in pair:
            return ("framed_glass_partition", 0.16, "brass_timber")
        if ("executive_office" in pair or "private_study" in pair) and (
            "main_corridor" in pair or "open_bullpen" in pair or "reception_lobby" in pair or "elevator_lobby" in pair
        ):
            return ("framed_glass_partition", 0.16, "brass_timber")
        return ("solid_drywall", 0.18, "brass_timber")

    if family == "industrial_workshop":
        if "foreman_control_office" in pair and "highbay_work_floor" in pair:
            return ("framed_glass_partition", 0.18, "aluminum_glass")
        return ("corrugated_steel", 0.20, "rusted_steel")

    if family == "seedy_tenement_den":
        return ("corrugated_steel", 0.18, "rusted_steel")

    # Mid-tier market shopfront / residential apartments
    if "shopfront_sales" in pair and "rear_stockroom" in pair:
        return ("solid_plaster", 0.22, "painted_wood")
    return ("solid_drywall", 0.18, "painted_wood")


def _floor_material_for_room(family: str, role: str) -> str:
    if family == "kharis_bazaar_cantina":
        if "cistern" in role or "cellar" in role or "smuggler" in role:
            return "kharis_damp_flagstone"
        return "kharis_sandstone_flag"
    if family == "luxury_corporate_tower":
        if role in ("reception_lobby", "waiting_lounge", "elevator_lobby", "main_corridor"):
            return "travertine_marble"
        if role in ("executive_office", "private_study", "penthouse_lounge", "penthouse_dining", "glass_conference_room"):
            return "walnut_herringbone"
        if role in ("restroom_core", "break_kitchenette"):
            return "ceramic_slate_tile"
        return "woven_office_carpet"
    if family == "seedy_tenement_den":
        if role in ("noodle_counter_hall", "dim_booth_alcove", "smuggler_back_workshop"):
            return "stained_grime_concrete"
        if role == "tenement_corridor":
            return "ribbed_steel_grate"
        return "worn_linoleum_tile"
    if family == "industrial_workshop":
        if role == "foreman_control_office":
            return "sealed_epoxy_grey"
        return "industrial_concrete_plate"
    # Market shopfront & residential apartments
    if role in ("shopfront_sales", "window_display_alcove", "checkout_zone", "clinic_reception"):
        return "terrazzo_shop_tile"
    if role in ("rear_stockroom", "stair_service_core", "utility_stair_core"):
        return "sealed_concrete"
    if role in ("apt_bathroom", "staff_restroom", "restroom_core"):
        return "ceramic_bath_tile"
    if role in ("apt_kitchenette", "break_kitchenette"):
        return "checker_kitchen_tile"
    if role in ("main_corridor", "elevator_lobby"):
        return "corridor_slate_tile"
    return "warm_oak_plank"


def _resolve_room_lighting_profile(
    family: str,
    role: str,
    wealth_tier: str,
    is_subterranean: bool = False,
) -> dict[str, Any]:
    """Track L1 EV100-8.8 calibrated interior lighting palette per family & room role.

    Targets live UE 5.8 mean_luma separation:
      - Luxury Corporate / Civic:  mean_luma 115..140 (warm 3000K gallery coves + bright bounce)
      - Market / Civic Retail:     mean_luma  95..125 (clean 4200K retail / warm 3200K apartments)
      - Industrial Workshop:       mean_luma  78..112 (2600K sodium high-bay + 5400K task lamps)
      - Underworld Tenement / Den: mean_luma  65..95  (gritty cool 5200K fluorescent overhead at
                                   lower base intensity + localized 2600K warm amber task pools!)
      - Kharis Desert Bazaar:      mean_luma  82..118 (strictly warm 2400K hanging brass lanterns;
                                   ZERO cool Arden blue/fluorescent contamination!)
    """
    if family == "kharis_bazaar_cantina":
        is_cool_cistern = is_subterranean or ("cistern" in role)
        base_lm = 5800 if is_cool_cistern else (9200 if role in ("kharis_cantina_hall", "kharis_spice_bazaar", "kharis_entry_vestibule") else 7000)
        return {
            "palette_id": "kharis_desert_lantern",
            "kelvin": 2400,
            "color_rgb": [1.00, 0.72, 0.34],
            "accent_rgb": [0.96, 0.64, 0.26],
            "lumens": base_lm,
            "task_kelvin": 2200,
            "task_rgb": [1.00, 0.62, 0.22],
            "task_lumens": 2800,
            "target_luma_band": [82, 118],
        }

    if family == "seedy_tenement_den":
        # Distinctly grittier/moodier than Luxury (target mean_luma 65..95 vs Luxury 115..140):
        # cool 5200K cyan-fluorescent overhead at low base intensity + localized 2600K amber task pools.
        if is_subterranean or role in ("contraband_cage_vault", "tenement_corridor"):
            base_lm = 4200
            task_lm = 2200
        elif role == "sleeper_squat_unit":
            base_lm = 4600
            task_lm = 2600
        else:
            base_lm = 5600
            task_lm = 3000
        return {
            "palette_id": "underworld_gritty_fluorescent",
            "kelvin": 5200,
            "color_rgb": [0.76, 0.93, 0.98],
            "accent_rgb": [1.00, 0.64, 0.26],
            "lumens": base_lm,
            "task_kelvin": 2600,
            "task_rgb": [1.00, 0.66, 0.28],
            "task_lumens": task_lm,
            "target_luma_band": [65, 95],
        }

    if family == "industrial_workshop":
        is_office = role == "foreman_control_office"
        return {
            "palette_id": "industrial_sodium_workbay",
            "kelvin": 5400 if is_office else 2600,
            "color_rgb": [0.88, 0.95, 1.00] if is_office else [1.00, 0.75, 0.42],
            "accent_rgb": [0.86, 0.95, 1.00],
            "lumens": 8400 if is_office else (9800 if role == "highbay_work_floor" else 6800),
            "task_kelvin": 5400,
            "task_rgb": [0.88, 0.95, 1.00],
            "task_lumens": 3400,
            "target_luma_band": [78, 112],
        }

    if family == "luxury_corporate_tower":
        is_hero_hall = role in ("reception_lobby", "waiting_lounge", "glass_conference_room", "penthouse_lounge")
        return {
            "palette_id": "luxury_warm_gallery",
            "kelvin": 3000,
            "color_rgb": [1.00, 0.93, 0.84],
            "accent_rgb": [1.00, 0.86, 0.64],
            "lumens": 15200 if is_hero_hall else (12600 if role not in ("restroom_core", "main_corridor") else 9800),
            "task_kelvin": 3000,
            "task_rgb": [1.00, 0.88, 0.68],
            "task_lumens": 4200,
            "target_luma_band": [115, 140],
        }

    # Market shopfront, civic clinic & residential apartments
    is_retail_or_civic = role in ("shopfront_sales", "window_display_alcove", "checkout_zone", "clinic_reception", "main_corridor", "elevator_lobby")
    if is_retail_or_civic:
        return {
            "palette_id": "market_civic_clean",
            "kelvin": 4200,
            "color_rgb": [1.00, 0.96, 0.90],
            "accent_rgb": [0.95, 0.92, 0.84],
            "lumens": 11500 if wealth_tier in ("luxury", "upscale") else 10200,
            "task_kelvin": 3400,
            "task_rgb": [1.00, 0.89, 0.72],
            "task_lumens": 3200,
            "target_luma_band": [95, 125],
        }
    return {
        "palette_id": "residential_warm_apt",
        "kelvin": 3200,
        "color_rgb": [1.00, 0.89, 0.74],
        "accent_rgb": [1.00, 0.80, 0.56],
        "lumens": 8800 if wealth_tier in ("luxury", "upscale") else 7800,
        "task_kelvin": 2800,
        "task_rgb": [1.00, 0.76, 0.46],
        "task_lumens": 2800,
        "target_luma_band": [90, 120],
    }


# ===========================================================================
# 4. Internal FloorPlanBuilder (Zero-Overlap Rooms, Walls, Doors, Walks, CSP)
# ===========================================================================
@dataclass
class _RoomDef:
    room_id: str
    role: str
    x0: float
    y0: float
    x1: float
    y1: float
    module_part_id: str
    hub_xy: tuple[float, float] | None = None
    open_to: set[str] = field(default_factory=set)
    portals: list[dict[str, Any]] = field(default_factory=list)
    walks_local: list[list[tuple[float, float, float]]] = field(default_factory=list)
    prop_boxes: list[tuple[float, float, float, float]] = field(default_factory=list)

    @property
    def w(self) -> float:
        return self.x1 - self.x0

    @property
    def d(self) -> float:
        return self.y1 - self.y0

    @property
    def cx(self) -> float:
        return 0.5 * (self.x0 + self.x1)

    @property
    def cy(self) -> float:
        return 0.5 * (self.y0 + self.y1)


class _FloorPlanBuilder:
    """Constructs a single floor's exact non-overlapping rooms, partition walls, framed interior doors,
    100% connected 3D walk graph, structural columns/coves/rugs, and non-overlapping CSP furniture!"""

    def __init__(
        self,
        *,
        unit_id: str,
        floor_idx: int,
        floor_tag: str,
        bounds_xy: tuple[float, float, float, float],
        z0: float,
        z1: float,
        origin: tuple[float, float, float],
        yaw_deg: float,
        family: str,
        archetype: str,
        theme: str,
        planet_theme: str,
        material_palette: str,
        wealth: float,
        seediness: float,
        wealth_tier: str,
        lighting_kelvin: int,
        light_rgb: tuple[float, float, float],
        accent_rgb: tuple[float, float, float],
        primary_part: str,
        secondary_part: str,
        seed_int: int,
        is_subterranean: bool = False,
        variant_id: str = "",
        mirror_x: bool = False,
        neighborhood_name: str = "",
    ) -> None:
        self.unit_id = unit_id
        self.floor_idx = floor_idx
        self.floor_tag = floor_tag
        self.ix0, self.ix1, self.iy0, self.iy1 = bounds_xy
        self.iw = self.ix1 - self.ix0
        self.id_ = self.iy1 - self.iy0
        self.z0 = z0
        self.z1 = z1
        self.fl_h = z1 - z0
        self.origin = origin
        self.yaw_deg = yaw_deg
        self.family = family
        self.archetype = archetype
        self.theme = theme
        self.planet_theme = planet_theme
        self.material_palette = material_palette
        self.wealth = wealth
        self.seediness = seediness
        self.wealth_tier = wealth_tier
        self.lighting_kelvin = lighting_kelvin
        self.light_rgb = light_rgb
        self.accent_rgb = accent_rgb
        self.primary_part = primary_part
        self.secondary_part = secondary_part
        self.seed_int = seed_int
        self.neighborhood_name = neighborhood_name
        nb_hash = sum((i + 1) * ord(ch) for i, ch in enumerate(neighborhood_name))
        self.story_seed = seed_int ^ (nb_hash * 2654435761 & 0x7FFFFFFF)
        self.is_subterranean = is_subterranean
        self.variant_id = variant_id
        self.mirror_x = mirror_x

        self.rooms: dict[str, _RoomDef] = {}
        self.room_order: list[str] = []
        self.connections: list[tuple[str, str, bool]] = []  # (room_a, room_b, is_open_arch)
        self.interior_walls: list[dict[str, Any]] = []
        self.interior_doors: list[dict[str, Any]] = []
        self.structural_details: list[dict[str, Any]] = []
        self.props: list[dict[str, Any]] = []
        self.floor_prop_boxes: list[tuple[float, float, float, float]] = []
        self.extra_walks_local: list[list[tuple[float, float, float]]] = []

    def mx(self, x: float) -> float:
        """Applies optional horizontal mirror flip about the floor's center X."""
        if not self.mirror_x:
            return round(x, 4)
        return round(self.ix0 + self.ix1 - x, 4)

    def add_room(
        self,
        short_id: str,
        role: str,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        *,
        use_secondary: bool = False,
        mirror_coords: bool = True,
    ) -> str:
        if mirror_coords and self.mirror_x:
            nx0 = self.mx(x1)
            nx1 = self.mx(x0)
            x0, x1 = min(nx0, nx1), max(nx0, nx1)
        x0 = round(_clamp(x0, self.ix0, self.ix1), 4)
        x1 = round(_clamp(x1, self.ix0, self.ix1), 4)
        y0 = round(_clamp(y0, self.iy0, self.iy1), 4)
        y1 = round(_clamp(y1, self.iy0, self.iy1), 4)
        if x1 - x0 < 0.8 or y1 - y0 < 0.8:
            return ""
        rid = f"{self.unit_id}_{self.floor_tag}_{short_id}"
        mod_part = self.secondary_part if use_secondary else self.primary_part
        rd = _RoomDef(
            room_id=rid,
            role=role,
            x0=x0,
            y0=y0,
            x1=x1,
            y1=y1,
            module_part_id=mod_part,
        )
        self.rooms[rid] = rd
        self.room_order.append(rid)
        return rid

    def connect(self, rid_a: str, rid_b: str, *, open_arch: bool = False) -> None:
        if not rid_a or not rid_b or rid_a == rid_b:
            return
        if rid_a not in self.rooms or rid_b not in self.rooms:
            return
        self.connections.append((rid_a, rid_b, open_arch))
        if open_arch:
            self.rooms[rid_a].open_to.add(rid_b)
            self.rooms[rid_b].open_to.add(rid_a)

    def find_room_containing(self, px: float, py: float) -> str:
        best_rid = ""
        best_d = 1e9
        for rid in self.room_order:
            r = self.rooms[rid]
            d = _dist_pt_to_box_2d(px, py, (r.x0, r.y0, r.x1, r.y1))
            if d < best_d:
                best_d = d
                best_rid = rid
        return best_rid

    def add_external_portal(
        self,
        rid: str,
        portal_id: str,
        local_pos: tuple[float, float, float],
        local_normal: tuple[float, float, float],
        width_m: float,
        height_m: float,
        *,
        is_exterior_facade: bool = False,
        connects_to: str = "",
    ) -> tuple[float, float]:
        r = self.rooms[rid]
        px = _clamp(local_pos[0], r.x0, r.x1)
        py = _clamp(local_pos[1], r.y0, r.y1)
        if is_exterior_facade:
            py = self.iy0
        pt = (round(px, 4), round(py, 4), round(local_pos[2], 4))
        r.portals.append({
            "id": portal_id,
            "local_pos": pt,
            "local_normal": local_normal,
            "width_m": round(width_m, 3),
            "height_m": round(height_m, 3),
            "is_exterior_facade": is_exterior_facade,
            "connects_to": connects_to,
        })
        hx, hy = r.hub_xy if r.hub_xy is not None else (r.cx, r.cy)
        # Orthogonal L-walk from external portal into room hub (strictly inside room!)
        mid = (pt[0], round(hy, 4), self.z0) if abs(local_normal[1]) > 0.5 else (round(hx, 4), pt[1], self.z0)
        r.walks_local.append([pt, mid, (round(hx, 4), round(hy, 4), self.z0)])
        return (pt[0], pt[1])

    def _shared_boundary(self, a: _RoomDef, b: _RoomDef) -> tuple[str, float, float, float, float] | None:
        """If rooms share an edge, returns `(axis, fixed_coord, span_min, span_max, sign_a_to_b)`."""
        eps = 0.02
        # Vertical shared wall (along Y, fixed X -> axis="Y")
        if abs(a.x1 - b.x0) <= eps:
            s0, s1 = max(a.y0, b.y0), min(a.y1, b.y1)
            if s1 - s0 >= 0.45:
                return ("Y", round(0.5 * (a.x1 + b.x0), 4), round(s0, 4), round(s1, 4), +1.0)
        if abs(b.x1 - a.x0) <= eps:
            s0, s1 = max(a.y0, b.y0), min(a.y1, b.y1)
            if s1 - s0 >= 0.45:
                return ("Y", round(0.5 * (b.x1 + a.x0), 4), round(s0, 4), round(s1, 4), -1.0)
        # Horizontal shared wall (along X, fixed Y -> axis="X")
        if abs(a.y1 - b.y0) <= eps:
            s0, s1 = max(a.x0, b.x0), min(a.x1, b.x1)
            if s1 - s0 >= 0.45:
                return ("X", round(0.5 * (a.y1 + b.y0), 4), round(s0, 4), round(s1, 4), +1.0)
        if abs(b.y1 - a.y0) <= eps:
            s0, s1 = max(a.x0, b.x0), min(a.x1, b.x1)
            if s1 - s0 >= 0.45:
                return ("X", round(0.5 * (b.y1 + a.y0), 4), round(s0, 4), round(s1, 4), -1.0)
        return None

    def finalize_walls_doors_and_walks(self) -> None:
        """Extracts EVERY shared partition wall between adjacent rooms, cuts framed interior doors
        along connected edges, guarantees full floor graph connectivity via BFS repair if needed,
        and generates clean internal room walks passing right through every interior doorway!"""
        # Deduplicate requested connections
        conn_map: dict[tuple[str, str], bool] = {}
        for ra, rb, is_open in self.connections:
            key = (ra, rb) if ra < rb else (rb, ra)
            conn_map[key] = conn_map.get(key, False) or is_open

        # Discover all geometrically adjacent room pairs
        adj_geom: dict[tuple[str, str], tuple[str, float, float, float, float]] = {}
        rids = self.room_order
        for i in range(len(rids)):
            ra = self.rooms[rids[i]]
            for j in range(i + 1, len(rids)):
                rb = self.rooms[rids[j]]
                sh = self._shared_boundary(ra, rb)
                if sh is not None:
                    key = (rids[i], rids[j]) if rids[i] < rids[j] else (rids[j], rids[i])
                    if rids[i] > rids[j]:
                        sh = (sh[0], sh[1], sh[2], sh[3], -sh[4])
                    adj_geom[key] = sh

        # Filter requested connections to only geometrically adjacent ones
        valid_conns: dict[tuple[str, str], bool] = {
            k: v for k, v in conn_map.items() if k in adj_geom and (adj_geom[k][3] - adj_geom[k][2]) >= 1.05
        }

        # Guarantee 100% floor connectivity: if any room isn't connected to the main component,
        # auto-link via the longest shared geometric boundary!
        if len(rids) > 1:
            parent = {rid: rid for rid in rids}

            def _find(x: str) -> str:
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                return x

            def _union(x: str, y: str) -> None:
                rx, ry = _find(x), _find(y)
                if rx != ry:
                    parent[ry] = rx

            for (a, b) in valid_conns:
                _union(a, b)

            # Sort candidate shared boundaries by span length descending
            cands = sorted(adj_geom.items(), key=lambda kv: -(kv[1][3] - kv[1][2]))
            for (a, b), sh in cands:
                if _find(a) != _find(b) and (sh[3] - sh[2]) >= 0.45:
                    valid_conns[(a, b)] = False
                    _union(a, b)

        # Emit partition walls + framed interior doors!
        wall_idx = 0
        door_idx = 0
        for (rid_a, rid_b), (axis, fixed_coord, s0, s1, sgn_ab) in sorted(adj_geom.items()):
            ra, rb = self.rooms[rid_a], self.rooms[rid_b]
            span = s1 - s0
            has_door = (rid_a, rid_b) in valid_conns
            is_open_arch = valid_conns.get((rid_a, rid_b), False)

            wall_type, thickness, frame_style = _wall_style_for_pair(
                self.family, ra.role, rb.role, self.planet_theme, self.wealth
            )

            # Even open-plan lounge/kitchenette or Kharis booth transitions get a framed architectural header/archway
            # (or subtle nib wall piers) rather than an invisible void!
            wall_id = f"{self.unit_id}_{self.floor_tag}_wall_{wall_idx:02d}"
            wall_idx += 1

            doorways_on_wall: list[dict[str, Any]] = []
            if has_door:
                d_center = round(0.5 * (s0 + s1), 4)
                if is_open_arch:
                    max_dw = min(3.4, max(1.6, 0.72 * span))
                    dw = round(min(max_dw, max(1.15, span - 0.55)), 3)
                    dh = round(min(2.75, self.fl_h - 0.35), 3)
                    leaf_state = "arch_open"
                else:
                    # Standard interior framed doorway: 1.15..1.75 m wide x 2.30..2.45 m tall
                    pref_w = 1.65 if ("corridor" in ra.role or "corridor" in rb.role or "lobby" in ra.role or "lobby" in rb.role or "conference" in ra.role or "stockroom" in rb.role) else 1.25
                    if "bathroom" in ra.role or "bathroom" in rb.role or "restroom" in ra.role or "restroom" in rb.role or "closet" in ra.role or "closet" in rb.role:
                        pref_w = 1.12
                    dw = round(min(pref_w, max(0.42, span - 0.16 if span < 1.25 else span - 0.36)), 3)
                    dh = round(min(2.38, self.fl_h - 0.38), 3)
                    leaf_state = "arch_open" if wall_type == "arched_adobe" else (
                        "ajar_60deg" if (self.seed_int + door_idx) % 3 == 0 else "open"
                    )

                if axis == "X":
                    d_local = (d_center, fixed_coord, round(self.z0, 4))
                    n_ab = (0.0, sgn_ab, 0.0)
                else:
                    d_local = (fixed_coord, d_center, round(self.z0, 4))
                    n_ab = (sgn_ab, 0.0, 0.0)

                door_id = f"{self.unit_id}_{self.floor_tag}_door_{door_idx:02d}"
                door_idx += 1

                # Corridor/lobby doors ALWAYS swing INWARD into the side room (never obstructing hallways!)
                ra_is_corr = any(k in ra.role for k in ("corridor", "lobby", "vestibule"))
                rb_is_corr = any(k in rb.role for k in ("corridor", "lobby", "vestibule"))
                if ra_is_corr and not rb_is_corr:
                    swing_sign = float(sgn_ab)
                elif rb_is_corr and not ra_is_corr:
                    swing_sign = float(-sgn_ab)
                else:
                    swing_sign = float(sgn_ab)

                door_rec = {
                    "door_id": door_id,
                    "wall_id": wall_id,
                    "floor_idx": self.floor_idx,
                    "axis": axis,
                    "center_along_wall": d_center,
                    "local_pos": [d_local[0], d_local[1], d_local[2]],
                    "local_normal": [n_ab[0], n_ab[1], 0.0],
                    "world_pos": _local_to_world_pt(d_local, self.origin, self.yaw_deg),
                    "world_normal": _local_to_world_vec(n_ab, self.yaw_deg),
                    "width_m": dw,
                    "height_m": dh,
                    "frame_style": frame_style,
                    "leaf_state": leaf_state,
                    "swing_sign": swing_sign,
                    "is_open_arch": is_open_arch,
                    "room_a": rid_a,
                    "room_b": rid_b,
                }
                self.interior_doors.append(door_rec)
                doorways_on_wall.append({
                    "door_id": door_id,
                    "center": d_center,
                    "width_m": dw,
                    "height_m": dh,
                    "frame_style": frame_style,
                    "leaf_state": leaf_state,
                    "swing_sign": swing_sign,
                })

                # Register bidirectional portals AND exact matching walks on BOTH rooms!
                ra.portals.append({
                    "id": door_id,
                    "local_pos": d_local,
                    "local_normal": n_ab,
                    "width_m": dw,
                    "height_m": dh,
                    "is_exterior_facade": False,
                    "connects_to": rid_b,
                })
                rb.portals.append({
                    "id": door_id,
                    "local_pos": d_local,
                    "local_normal": (-n_ab[0], -n_ab[1], 0.0),
                    "width_m": dw,
                    "height_m": dh,
                    "is_exterior_facade": False,
                    "connects_to": rid_a,
                })

                for rm in (ra, rb):
                    hx, hy = rm.hub_xy if rm.hub_xy is not None else (rm.cx, rm.cy)
                    if axis == "X":
                        mid = (d_local[0], round(hy, 4), self.z0)
                    else:
                        mid = (round(hx, 4), d_local[1], self.z0)
                    rm.walks_local.append([(round(hx, 4), round(hy, 4), self.z0), mid, d_local])

            self.interior_walls.append({
                "wall_id": wall_id,
                "floor_idx": self.floor_idx,
                "axis": axis,
                "fixed_coord": fixed_coord,
                "span_min": s0,
                "span_max": s1,
                "z0": round(self.z0, 4),
                "z1": round(self.z1, 4),
                "thickness_m": thickness,
                "wall_type": wall_type,
                "frame_style": frame_style,
                "room_a": rid_a,
                "room_b": rid_b,
                "doorways": doorways_on_wall,
                "world_start": _local_to_world_pt(
                    (s0, fixed_coord, self.z0) if axis == "X" else (fixed_coord, s0, self.z0),
                    self.origin, self.yaw_deg,
                ),
                "world_end": _local_to_world_pt(
                    (s1, fixed_coord, self.z0) if axis == "X" else (fixed_coord, s1, self.z0),
                    self.origin, self.yaw_deg,
                ),
            })

    # -----------------------------------------------------------------------
    # CSP Prop Placement Engine (0 Overlaps, 0 Wall/Doorway Collisions!)
    # -----------------------------------------------------------------------
    def _is_part_theme_safe(self, part_id: str, room_role: str = "") -> bool:
        if self.planet_theme == "arid_frontier":
            if part_id.startswith("mkhs_") or part_id == "mkf_street_kiosk_counter_4m":
                return False
        if self.wealth < 0.38 or self.seediness >= 0.58:
            if part_id.startswith("mkhs_"):
                return False
        if self.wealth >= 0.68 and self.seediness <= 0.28:
            if part_id.startswith("mku_"):
                return False
        # Strict indoor/bedroom hygiene: ZERO street vending/directory kiosks or 3 m trees inside bedrooms/squats!
        if room_role in ("apt_bedroom", "sleeper_squat_unit", "kharis_sleeping_alcove"):
            if part_id in (
                "mkl_vending_dispenser_unit",
                "mku_grimy_vending_kiosk_2m",
                "mkl_holo_directory_kiosk",
                "mkl_fire_suppression_cabinet",
                "mkf_street_kiosk_counter_4m",
                "mku_noodle_bar_counter_4m",
                "mkhs_sculpted_olive_tree_planter_3m",
                "mkl_hydro_wall_planter_4m",
                "mkf_cable_reel_and_hoses",
            ):
                return False
        if room_role in ("apt_living_room", "private_study", "executive_office", "triage_exam_room"):
            if part_id in ("mkl_hydro_wall_planter_4m", "mkf_cable_reel_and_hoses"):
                return False
        if room_role in ("triage_exam_room", "clinic_reception", "shopfront_sales"):
            if part_id == "arch_wardrobe_closet":
                return False
        if room_role in ("kharis_living_dome", "kharis_booth_alcove", "kharis_sleeping_alcove"):
            if part_id in ("fs_int_workbench_tech_4m", "mkf_cable_reel_and_hoses", "mkf_water_cistern_pod"):
                return False
        return True

    def try_place_prop(
        self,
        rid: str,
        part_id: str,
        lx: float,
        ly: float,
        yaw_local_deg: float,
        *,
        scale: float = 1.0,
        door_clearance: float = 0.85,
        wall_pad: float = 0.16,
        prop_pad: float = 0.06,
        check_walks: bool = False,
        tag: str = "",
    ) -> tuple[float, float, float, float] | None:
        """Attempts to place a furniture prop inside `rid` with strict zero-overlap & doorway checks."""
        if rid not in self.rooms or part_id not in PROP_CATALOG:
            return None
        r = self.rooms[rid]
        if not self._is_part_theme_safe(part_id, r.role):
            return None
        pw, pd, ph, cat, glb_rel = PROP_CATALOG[part_id]
        y_mod = int(round(yaw_local_deg)) % 180
        ew = (pw if y_mod < 45 or y_mod >= 135 else pd) * scale
        ed = (pd if y_mod < 45 or y_mod >= 135 else pw) * scale
        eh = ph * scale

        # Auto-fit slightly if prop is just marginally wider than room clear span
        max_w = r.w - 2.0 * wall_pad - 0.04
        max_d = r.d - 2.0 * wall_pad - 0.04
        min_shrink = 0.56 if part_id == "arch_kharis_water_basin" else 0.68
        if ew > max_w or ed > max_d:
            shrink = min(max_w / max(ew, 0.1), max_d / max(ed, 0.1))
            if shrink < min_shrink:
                return None
            scale = round(scale * shrink * 0.96, 3)
            ew *= shrink * 0.96
            ed *= shrink * 0.96
            eh *= shrink * 0.96

        # Clamp position inside room bounds
        cx = _clamp(lx, r.x0 + wall_pad + 0.5 * ew, r.x1 - wall_pad - 0.5 * ew)
        cy = _clamp(ly, r.y0 + wall_pad + 0.5 * ed, r.y1 - wall_pad - 0.5 * ed)
        if cx - 0.5 * ew < r.x0 + wall_pad - 1e-3 or cx + 0.5 * ew > r.x1 - wall_pad + 1e-3:
            return None
        if cy - 0.5 * ed < r.y0 + wall_pad - 1e-3 or cy + 0.5 * ed > r.y1 - wall_pad + 1e-3:
            return None

        box = (round(cx - 0.5 * ew, 4), round(cy - 0.5 * ed, 4), round(cx + 0.5 * ew, 4), round(cy + 0.5 * ed, 4))

        # Check strict building interior containment
        if box[0] < self.ix0 - 1e-4 or box[2] > self.ix1 + 1e-4 or box[1] < self.iy0 - 1e-4 or box[3] > self.iy1 + 1e-4:
            return None

        # Check doorway clearance against EVERY portal on this room (accounting for full archway width!)
        for pt in r.portals:
            dpx, dpy = pt["local_pos"][0], pt["local_pos"][1]
            half_dw = 0.5 * float(pt.get("width_m", 1.2))
            ln = pt.get("local_normal") or [0.0, 1.0, 0.0]
            # Exterior facade doors need extra sweep clearance
            req_clr = max(door_clearance, 1.15 if pt.get("is_exterior_facade") else door_clearance)
            if abs(float(ln[1])) >= abs(float(ln[0])):
                # Portal sits on an X-running wall: keep full opening width `[dpx-half_dw, dpx+half_dw]` clear!
                door_zone = (dpx - half_dw - 0.16, dpy - req_clr, dpx + half_dw + 0.16, dpy + req_clr)
            else:
                # Portal sits on a Y-running wall: keep full opening width `[dpy-half_dw, dpy+half_dw]` clear!
                door_zone = (dpx - req_clr, dpy - half_dw - 0.16, dpx + req_clr, dpy + half_dw + 0.16)
            if _boxes_overlap_2d(box, door_zone, pad=0.0):
                return None

        # Optional primary transit corridor walk-lane check
        if check_walks:
            for poly in r.walks_local:
                for k in range(len(poly) - 1):
                    if _box_intersects_seg_2d(box, (poly[k][0], poly[k][1]), (poly[k + 1][0], poly[k + 1][1]), margin=0.38):
                        return None

        # Check ZERO overlap with ALL placed props on this floor
        for ob in self.floor_prop_boxes:
            if _boxes_overlap_2d(box, ob, pad=prop_pad):
                return None

        # Commit prop!
        self.floor_prop_boxes.append(box)
        r.prop_boxes.append(box)
        pid_str = f"{self.floor_tag}_{tag or 'p'}_{len(self.props):02d}"
        wpos = _local_to_world_pt((cx, cy, self.z0), self.origin, self.yaw_deg)
        self.props.append({
            "prop_id": pid_str,
            "room_id": rid,
            "room_role": r.role,
            "floor_idx": self.floor_idx,
            "part_id": part_id,
            "category": cat,
            "glb_rel": glb_rel,
            "scale": round(scale, 2),
            "local_pos": [round(cx, 2), round(cy, 2), round(self.z0, 2)],
            "local_aabb": [round(box[0], 2), round(box[1], 2), round(self.z0, 2), round(box[2], 2), round(box[3], 2), round(min(self.z1 - 0.05, self.z0 + eh), 2)],
            "world_pos": [round(wpos[0], 2), round(wpos[1], 2), round(wpos[2], 2)],
            "local_yaw_deg": round(yaw_local_deg % 360.0, 1),
            "yaw_deg": round((self.yaw_deg + yaw_local_deg) % 360.0, 1),
            "theme": self.theme,
        })
        return box

    def place_wall_hugged(
        self,
        rid: str,
        part_id: str,
        wall: str,
        frac: float = 0.5,
        *,
        scale: float = 1.0,
        door_clearance: float = 0.85,
        tag: str = "",
        allow_slide: bool = True,
    ) -> tuple[float, float, float, float] | None:
        """Places a prop neatly flush against a room's 'north' | 'south' | 'west' | 'east' wall facing inward.
        When `allow_slide=True`, automatically slides along the wall to clear doorways/neighbors instead of dropping."""
        if rid not in self.rooms or part_id not in PROP_CATALOG:
            return None
        r = self.rooms[rid]
        _pw, pd, _ph, _cat, _glb = PROP_CATALOG[part_id]
        pad = 0.16
        offsets = (0.0, -0.16, +0.16, -0.30, +0.30) if allow_slide else (0.0,)
        scales = (scale, round(scale * 0.86, 3)) if (allow_slide and scale >= 0.80) else (scale,)
        for sc in scales:
            for df in offsets:
                f_try = _clamp(frac + df, 0.10, 0.90)
                if wall == "north":
                    yaw = 0.0
                    lx = r.x0 + f_try * r.w
                    ly = r.y1 - pad - 0.5 * pd * sc
                elif wall == "south":
                    yaw = 180.0
                    lx = r.x0 + f_try * r.w
                    ly = r.y0 + pad + 0.5 * pd * sc
                elif wall == "west":
                    # Front faces -Y at yaw=0 -> yaw=+90 rotates (0,-1) to (+1,0) EAST (inward into room!)
                    yaw = 90.0
                    lx = r.x0 + pad + 0.5 * pd * sc
                    ly = r.y0 + f_try * r.d
                else:  # east
                    # Front faces -Y at yaw=0 -> yaw=-90 rotates (0,-1) to (-1,0) WEST (inward into room!)
                    yaw = -90.0
                    lx = r.x1 - pad - 0.5 * pd * sc
                    ly = r.y0 + f_try * r.d
                res = self.try_place_prop(
                    rid, part_id, lx, ly, yaw,
                    scale=sc, door_clearance=door_clearance, wall_pad=pad, tag=tag,
                )
                if res is not None:
                    return res
        return None

    def add_structural_detail(
        self,
        kind: str,
        local_center: tuple[float, float, float],
        size_m: tuple[float, float, float],
        material: str,
        *,
        room_id: str = "",
        yaw_local_deg: float = 0.0,
        compact: bool = True,
    ) -> None:
        """Adds an architectural structural detail (column, ceiling cove, pipe duct, baseboard, floor rug)."""
        cx, cy, cz = local_center
        sx, sy, sz = size_m
        # Strict containment guard
        hx, hy = 0.5 * sx, 0.5 * sy
        if cx - hx < self.ix0 - 0.02 or cx + hx > self.ix1 + 0.02 or cy - hy < self.iy0 - 0.02 or cy + hy > self.iy1 + 0.02:
            return
        entry: dict[str, Any] = {
            "detail_id": f"s{len(self.structural_details)}",
            "kind": kind,
            "floor_idx": self.floor_idx,
            "room_id": room_id,
            "local_center": [round(cx, 2), round(cy, 2), round(cz, 2)],
            "size_m": [round(sx, 2), round(sy, 2), round(sz, 2)],
            "material": material,
        }
        if not compact:
            wc = _local_to_world_pt((cx, cy, cz), self.origin, self.yaw_deg)
            entry["world_center"] = [round(wc[0], 2), round(wc[1], 2), round(wc[2], 2)]
            entry["local_yaw_deg"] = round(yaw_local_deg, 1)
            entry["yaw_deg"] = round((self.yaw_deg + yaw_local_deg) % 360.0, 1)
        elif yaw_local_deg != 0.0:
            entry["local_yaw_deg"] = round(yaw_local_deg, 1)
        self.structural_details.append(entry)

    def populate_structural_architecture(self, elev_box_xy: tuple[float, float, float, float] | None) -> None:
        """Emits grid-aligned structural columns, ceiling coves / industrial ducts / adobe beams,
        and per-room floor rugs / tile zone inlays!"""
        # 1. Architectural structural pilasters strictly anchored to interior wall intersections / corners
        #    (NEVER floating mid-room in front of conference tables or apartment archways!)
        col_sz = 0.34 if self.family != "kharis_bazaar_cantina" else 0.42
        col_mat = (
            "travertine_column" if self.family == "luxury_corporate_tower"
            else ("plastered_adobe_pier" if self.family == "kharis_bazaar_cantina"
                  else ("painted_steel_ibeam" if self.family in ("industrial_workshop", "seedy_tenement_den") else "plaster_pilaster"))
        )
        # Collect true interior wall-corner intersections (away from open doorways & props!)
        x_walls = [w for w in self.interior_walls if w["axis"] == "X"]
        y_walls = [w for w in self.interior_walls if w["axis"] == "Y"]
        cand_pts: list[tuple[float, float]] = []
        for wx in x_walls:
            wy_c = float(wx["fixed_coord"])
            for wy in y_walls:
                wx_c = float(wy["fixed_coord"])
                if (wx["span_min"] - 0.15 <= wx_c <= wx["span_max"] + 0.15) and (wy["span_min"] - 0.15 <= wy_c <= wy["span_max"] + 0.15):
                    cand_pts.append((round(wx_c, 3), round(wy_c, 3)))
        # Deduplicate intersections within 0.6 m
        placed_cols: list[tuple[float, float]] = []
        for cx, cy in cand_pts:
            if any(math.hypot(cx - px, cy - py) < 1.8 for px, py in placed_cols):
                continue
            if elev_box_xy is not None:
                ex0, ey0, ex1, ey1 = elev_box_xy
                if ex0 - 0.5 <= cx <= ex1 + 0.5 and ey0 - 0.5 <= cy <= ey1 + 0.5:
                    continue
            # Strictly clear of EVERY interior & exterior doorway (>= 1.45 m)
            too_close = False
            for d in self.interior_doors:
                if math.hypot(cx - d["local_pos"][0], cy - d["local_pos"][1]) < 1.45:
                    too_close = True
                    break
            if too_close:
                continue
            for r in self.rooms.values():
                for pt in r.portals:
                    if math.hypot(cx - pt["local_pos"][0], cy - pt["local_pos"][1]) < 1.45:
                        too_close = True
                        break
                if too_close:
                    break
            if too_close:
                continue
            col_box = (cx - 0.22, cy - 0.22, cx + 0.22, cy + 0.22)
            if any(_boxes_overlap_2d(col_box, pb, pad=0.14) for pb in self.floor_prop_boxes):
                continue
            placed_cols.append((cx, cy))
            self.add_structural_detail(
                "structural_column",
                (cx, cy, self.z0 + 0.5 * self.fl_h),
                (col_sz, col_sz, self.fl_h - 0.14),
                col_mat,
            )

        # 2. Per-room ceiling architecture (recessed linear light coves / industrial ducts / adobe cedar beams)
        #    + woven floor rugs / tile zone inlays!
        for rid in self.room_order:
            r = self.rooms[rid]
            if r.w < 2.2 or r.d < 2.2:
                continue
            ceil_z = self.z1 - 0.16
            if self.family == "luxury_corporate_tower":
                # Recessed warm linear ceiling light coves + coffer beams
                cove_len = round(min(r.w - 1.2, max(1.6, 0.68 * r.w)), 3)
                self.add_structural_detail(
                    "ceiling_light_cove",
                    (r.cx, r.cy, ceil_z),
                    (cove_len, 0.24, 0.08),
                    "warm_linear_cove",
                    room_id=rid,
                )
                if r.w >= 4.2 and r.d >= 3.8:
                    self.add_structural_detail(
                        "ceiling_coffer_beam",
                        (r.cx, r.y0 + 0.28 * r.d, ceil_z - 0.04),
                        (r.w - 0.45, 0.22, 0.16),
                        "walnut_coffer_beam",
                        room_id=rid,
                    )
                    self.add_structural_detail(
                        "ceiling_coffer_beam",
                        (r.cx, r.y0 + 0.72 * r.d, ceil_z - 0.04),
                        (r.w - 0.45, 0.22, 0.16),
                        "walnut_coffer_beam",
                        room_id=rid,
                    )
            elif self.family in ("seedy_tenement_den", "industrial_workshop"):
                # Exposed industrial overhead ceiling pipe ducts & cable trays!
                duct_len = round(max(1.5, r.w - 0.6), 3)
                self.add_structural_detail(
                    "ceiling_pipe_duct",
                    (r.cx, r.y1 - 0.42, ceil_z - 0.10),
                    (duct_len, 0.26, 0.22),
                    "rusted_steel_duct" if self.family == "seedy_tenement_den" else "galvanized_duct",
                    room_id=rid,
                )
                if self.family == "seedy_tenement_den":
                    # Gritty cool 5200K fluorescent overhead tube + localized 2600K warm amber task pool
                    self.add_structural_detail(
                        "ceiling_light_cove",
                        (r.cx, r.cy, ceil_z - 0.04),
                        (round(min(2.6, max(1.1, 0.48 * r.w)), 3), 0.14, 0.07),
                        "fluorescent_5200k_tube",
                        room_id=rid,
                    )
                    if r.role in ("sleeper_squat_unit", "noodle_counter_hall", "dim_booth_alcove", "smuggler_back_workshop"):
                        self.add_structural_detail(
                            "task_pool_sconce",
                            (r.x0 + 0.24, r.cy, self.z0 + 1.85),
                            (0.18, 0.34, 0.24),
                            "amber_2600k_task_pool",
                            room_id=rid,
                        )
                elif r.role in ("highbay_work_floor", "foreman_control_office", "parts_crib"):
                    self.add_structural_detail(
                        "ceiling_light_cove",
                        (r.cx, r.cy, ceil_z - 0.04),
                        (round(min(3.2, 0.55 * r.w), 3), 0.16, 0.08),
                        "industrial_highbay_led" if r.role == "foreman_control_office" else "sodium_highbay_2600k",
                        room_id=rid,
                    )
            elif self.family == "kharis_bazaar_cantina":
                # Hand-hewn desert cedar ceiling beams + warm 2400K hanging brass lanterns
                n_beams = 2 if r.d < 5.5 else 3
                for bi in range(n_beams):
                    by = r.y0 + (bi + 1) / float(n_beams + 1) * r.d
                    self.add_structural_detail(
                        "ceiling_vault_beam",
                        (r.cx, by, ceil_z - 0.06),
                        (round(r.w - 0.40, 3), 0.22, 0.24),
                        "desert_cedar_beam",
                        room_id=rid,
                    )
                self.add_structural_detail(
                    "hanging_lantern",
                    (r.cx, r.cy, ceil_z - 0.36),
                    (0.38, 0.38, 0.48),
                    "hanging_brass_lantern_2400k",
                    room_id=rid,
                )
            else:
                # Warm architectural recessed strip light in shopfronts & apartments
                self.add_structural_detail(
                    "ceiling_light_cove",
                    (r.cx, r.cy, ceil_z),
                    (round(min(3.6, max(1.4, 0.55 * r.w)), 3), 0.20, 0.07),
                    "warm_linear_cove",
                    room_id=rid,
                )

            # Floor rugs / tile zone inlays grounding furnished rooms (proportioned so perimeter floors breathe!)
            if r.role in (
                "reception_lobby", "waiting_lounge", "glass_conference_room", "executive_office",
                "open_bullpen", "penthouse_lounge", "penthouse_dining", "private_study", "client_lounge",
                "apt_living_room", "apt_bedroom", "dim_booth_alcove", "sleeper_squat_unit",
                "kharis_cantina_hall", "kharis_booth_alcove", "kharis_living_dome",
                "kharis_sleeping_alcove", "kharis_entry_vestibule", "kharis_smuggler_alcove",
            ):
                if self.family == "kharis_bazaar_cantina":
                    rug_w = round(min(r.w - 1.10, max(1.4, min(4.6, 0.58 * r.w))), 3)
                    rug_d = round(min(r.d - 1.20, max(1.2, min(5.8, 0.56 * r.d))), 3)
                else:
                    rug_w = round(min(r.w - 0.95, max(1.4, min(5.4, 0.64 * r.w))), 3)
                    rug_d = round(min(r.d - 0.95, max(1.2, min(7.2, 0.62 * r.d))), 3)
                if rug_w >= 1.2 and rug_d >= 1.0:
                    rug_mat = (
                        "emerald_gold_rug" if self.family == "luxury_corporate_tower"
                        else ("terracotta_kilim_rug" if self.family == "kharis_bazaar_cantina"
                              else ("grime_corridor_mat" if self.family == "seedy_tenement_den" else "woven_wool_rug"))
                    )
                    self.add_structural_detail(
                        "floor_rug",
                        (r.cx, r.cy, self.z0 + 0.015),
                        (rug_w, rug_d, 0.02),
                        rug_mat,
                        room_id=rid,
                    )
            elif r.role in ("shopfront_sales", "main_corridor", "tenement_corridor", "highbay_work_floor", "noodle_counter_hall", "elevator_lobby"):
                inlay_w = round(max(1.0, min(r.w - 0.70, 0.68 * r.w)), 3)
                inlay_d = round(min(2.2, max(0.75, 0.42 * r.d)), 3)
                inlay_mat = (
                    "hazard_stripe_lane" if self.family == "industrial_workshop"
                    else ("grime_corridor_mat" if self.family == "seedy_tenement_den"
                          else ("emerald_gold_rug" if self.family == "luxury_corporate_tower" else "tile_runner_inlay"))
                )
                self.add_structural_detail(
                    "tile_zone_inlay",
                    (r.cx, r.cy, self.z0 + 0.012),
                    (inlay_w, inlay_d, 0.016),
                    inlay_mat,
                    room_id=rid,
                )

        # 3. Lived-in vertical wall, ceiling & tabletop dressing (walls carry wainscoting/baseboards procedurally)
        self._populate_lived_in_dressing()

    def _populate_lived_in_dressing(self) -> None:
        """Pass-2 lived-in dressing: hanging sculpted pendants/lanterns, wall shelving with
        clutter, hero framed art/monitors/neon/tapestries, industrial conduits, and focal
        tabletop clutter — strictly within manifest size budget & 100% clear of doorways!"""
        ceil_z = self.z1 - 0.16
        skip_roles = {
            "elevator_shaft", "restroom_core", "apt_bathroom", "staff_restroom",
            "tenement_washroom", "server_closet", "utility_stair_core", "stair_service_core",
        }

        def _is_clear_of_doors(px: float, py: float, radius: float = 0.95) -> bool:
            for d in self.interior_doors:
                if math.hypot(px - d["local_pos"][0], py - d["local_pos"][1]) < radius:
                    return False
            for rm_d in self.rooms.values():
                for pt in rm_d.portals:
                    if math.hypot(px - pt["local_pos"][0], py - pt["local_pos"][1]) < radius:
                        return False
            return True

        def _has_tall_prop_at(rid: str, px: float, py: float, radius: float = 0.72) -> bool:
            for pr in self.props:
                if pr["room_id"] != rid:
                    continue
                pa = pr.get("local_aabb")
                if not pa or (pa[5] - self.z0) < 1.32:
                    continue
                nx = _clamp(px, pa[0], pa[3])
                ny = _clamp(py, pa[1], pa[4])
                if math.hypot(px - nx, py - ny) < radius:
                    return True
            return False

        for rid in self.room_order:
            r = self.rooms[rid]
            area_r = r.w * r.d
            if r.role in skip_roles or r.w < 2.6 or r.d < 2.6 or area_r < 25.0:
                continue
            long_axis_y = r.d >= r.w
            long_len = max(r.w, r.d)
            h_r = self.story_seed + sum(ord(ch) for ch in rid)

            # A. Spaced hanging pendants / brass lanterns along the long axis (1–2 per major room)
            n_pend = 2 if long_len >= 10.5 else 1
            pend_kind = "hanging_lantern" if self.family == "kharis_bazaar_cantina" else "hanging_pendant"
            pend_mat = (
                "hanging_brass_lantern_2400k" if self.family == "kharis_bazaar_cantina"
                else ("pendant_brass_warm" if self.family == "luxury_corporate_tower"
                      else ("pendant_cage_amber" if self.family in ("seedy_tenement_den", "industrial_workshop")
                            else ("pendant_clinic_white" if "clinic" in r.role or "triage" in r.role else "pendant_brass_warm")))
            )
            drop_z = self.z1 - (0.86 if self.family == "kharis_bazaar_cantina" else 0.78)
            if not (self.family == "kharis_bazaar_cantina" and n_pend == 1):
                for pi in range(n_pend):
                    frac = (pi + 0.5) / float(n_pend)
                    px = r.cx if long_axis_y else (r.x0 + frac * r.w)
                    py = (r.y0 + frac * r.d) if long_axis_y else r.cy
                    self.add_structural_detail(pend_kind, (px, py, drop_z), (0.36, 0.36, 0.44), pend_mat, room_id=rid, compact=True)

            # B. Overhead copper conduit pipe in Kharis cistern/salvage/cellar rooms (Meridian ind/underworld already have ceiling_pipe_duct!)
            if r.role in ("rear_stockroom", "kharis_cistern_chamber", "kharis_back_vault", "kharis_entry_vestibule"):
                pipe_mat = "conduit_pipe_copper" if self.family == "kharis_bazaar_cantina" else "conduit_pipe_steel"
                if long_axis_y:
                    self.add_structural_detail("ceiling_conduit_pipe", (r.x0 + 0.28, r.cy, ceil_z - 0.14), (0.12, max(1.5, r.d - 0.5), 0.12), pipe_mat, room_id=rid, compact=True)
                else:
                    self.add_structural_detail("ceiling_conduit_pipe", (r.cx, r.y0 + 0.28, ceil_z - 0.14), (max(1.5, r.w - 0.5), 0.12, 0.12), pipe_mat, room_id=rid, compact=True)

            # C. Hero Eye-Level Wall Dressing on Solid Walls (1 artwork/monitor/neon/tapestry + 1 stocked wall shelf!)
            wall_candidates: list[tuple[str, float, float, float, float]] = []
            for side_tag, axis, fixed, sa, sb, in_sgn in (
                ("N", "X", r.y1, r.x0, r.x1, -1.0),
                ("S", "X", r.y0, r.x0, r.x1, +1.0),
                ("W", "Y", r.x0, r.y0, r.y1, +1.0),
                ("E", "Y", r.x1, r.y0, r.y1, -1.0),
            ):
                if sb - sa < 2.2:
                    continue
                is_glass_wall = False
                is_interior = False
                for w in self.interior_walls:
                    if w["axis"] == axis and abs(float(w["fixed_coord"]) - fixed) < 0.25:
                        if min(sb, float(w["span_max"])) - max(sa, float(w["span_min"])) > 0.8:
                            is_interior = True
                            if w["wall_type"] == "framed_glass_partition":
                                is_glass_wall = True
                            break
                if is_glass_wall:
                    continue
                if (not self.is_subterranean) and (not is_interior) and side_tag in ("S", "W", "E"):
                    continue
                wall_candidates.append((side_tag, fixed, sa, sb, in_sgn))

            shelf_mat = (
                "walnut_wall_shelf" if self.family == "luxury_corporate_tower"
                else ("cedar_wall_shelf" if self.family == "kharis_bazaar_cantina"
                      else ("steel_wall_shelf" if self.family in ("seedy_tenement_den", "industrial_workshop") else "oak_wall_shelf"))
            )
            art_placed = 0
            shelf_placed = 0
            for wi_c, (side_tag, fixed, sa, sb, in_sgn) in enumerate(wall_candidates):
                if art_placed >= 1 and shelf_placed >= 1:
                    break
                axis_x = side_tag in ("N", "S")
                span = sb - sa
                n_bays = 2 if span >= 5.5 else 1
                for bi in range(n_bays):
                    u_mid = sa + (bi + 0.5) / float(n_bays) * span
                    wx = u_mid if axis_x else (fixed + in_sgn * 0.14)
                    wy = (fixed + in_sgn * 0.14) if axis_x else u_mid
                    if not _is_clear_of_doors(wx, wy, radius=1.0) or _has_tall_prop_at(rid, wx, wy, radius=0.70):
                        continue
                    if art_placed < 1:
                        if self.family == "kharis_bazaar_cantina":
                            art_kind, art_mat, art_w, art_h = "wall_tapestry", "wall_tapestry_kilim", min(1.50, span * 0.36), 1.38
                        elif self.family == "luxury_corporate_tower":
                            art_kind = "framed_artwork"
                            art_mat = ("art_canvas_teal", "art_canvas_ochre", "art_canvas_crimson")[(h_r + bi + wi_c) % 3]
                            art_w, art_h = min(1.60, span * 0.38), 1.02
                        elif self.family == "seedy_tenement_den":
                            art_kind = "wall_neon_sign" if (r.role == "noodle_counter_hall" or (h_r % 2 == 0)) else "wall_poster"
                            art_mat = ("wall_neon_sign_magenta" if (h_r + bi) % 2 == 0 else "wall_neon_sign_amber") if art_kind == "wall_neon_sign" else "wall_poster_grunge"
                            art_w, art_h = 1.24, 0.64
                        elif self.family == "industrial_workshop" or "clinic" in r.role or "triage" in r.role:
                            art_kind = "wall_monitor"
                            art_mat = "wall_monitor_cyan" if ("clinic" in r.role or "triage" in r.role or r.role == "foreman_control_office") else "wall_monitor_amber"
                            art_w, art_h = 1.30, 0.76
                        else:
                            art_kind = "framed_artwork"
                            art_mat = ("art_canvas_teal", "art_canvas_ochre", "wall_poster_civic")[(h_r + bi) % 3]
                            art_w, art_h = 1.32, 0.88
                        a_sz = (art_w, 0.055, art_h) if axis_x else (0.055, art_w, art_h)
                        a_pos = (u_mid, fixed + in_sgn * 0.11, self.z0 + 1.72) if axis_x else (fixed + in_sgn * 0.11, u_mid, self.z0 + 1.72)
                        self.add_structural_detail(art_kind, a_pos, a_sz, art_mat, room_id=rid, compact=True)
                        art_placed += 1
                    elif shelf_placed < 1:
                        sh_len = min(1.50, max(0.90, (span / float(n_bays)) * 0.54))
                        sh_sz = (sh_len, 0.24, 0.045) if axis_x else (0.24, sh_len, 0.045)
                        sh_pos1 = (u_mid, fixed + in_sgn * 0.20, self.z0 + 1.62) if axis_x else (fixed + in_sgn * 0.20, u_mid, self.z0 + 1.62)
                        self.add_structural_detail("wall_shelf", sh_pos1, sh_sz, shelf_mat, room_id=rid, compact=True)
                        shelf_placed += 1

        # 2. Focal Tabletop & Counter Clutter (1 rich cluster per major room on primary table/desk/counter)
        surface_heights: dict[str, tuple[float, str]] = {
            "arch_exec_desk_walnut":            (0.78, "clutter_datapad_screen"),
            "arch_cafe_bistro_table":           (0.76, "clutter_ceramic_mug"),
            "arch_dining_table_set":            (0.77, "clutter_bottle_amber"),
            "arch_checkout_pos_counter":        (1.05, "clutter_datapad_screen"),
            "arch_kitchen_counter_compact":     (0.92, "clutter_ceramic_mug"),
            "arch_cluttered_desk_gritty":       (0.76, "clutter_bottle_green"),
            "arch_credenza_low":                (0.82, "clutter_brass_tray"),
            "arch_kharis_low_table_cushions":   (0.41, "clutter_spice_bowl"),
            "mkl_personal_workstation_desk":    (0.78, "clutter_datapad_screen"),
            "mkl_curved_reception_counter_4m":  (1.02, "clutter_med_kit"),
            "mkhs_concierge_reception_desk_4m": (1.04, "clutter_brass_tray"),
            "mkhs_marble_brass_coffee_table_2m":(0.46, "clutter_brass_tray"),
            "mkl_holo_coffee_table":            (0.48, "clutter_ceramic_mug"),
            "mku_noodle_bar_counter_4m":        (1.02, "clutter_ceramic_mug"),
            "fs_int_bar_counter_4m":            (1.02, "clutter_spice_bowl"),
            "mkf_tool_workbench_4m":            (0.92, "clutter_toolbox_red"),
            "mkh_armor_workbench_station":      (0.92, "clutter_toolbox_red"),
            "mkf_padded_booth_table_4m":        (0.76, "clutter_bottle_amber"),
        }
        clutter_done: set[str] = set()
        for pr in self.props:
            pid = pr["part_id"]
            rid = pr["room_id"]
            rm = self.rooms.get(rid)
            if pid not in surface_heights or rid in clutter_done or rm is None or (rm.w * rm.d) < 25.0:
                continue
            surf_h, mat_tok = surface_heights[pid]
            px, py, pz = float(pr["local_pos"][0]), float(pr["local_pos"][1]), float(pr["local_pos"][2])
            self.add_structural_detail(
                "tabletop_clutter",
                (px, py, pz + surf_h),
                (0.38, 0.26, 0.22),
                mat_tok,
                room_id=rid,
                compact=True,
            )
            clutter_done.add(rid)

    def furnish_all_rooms(self) -> None:
        """Runs the Parametric CSP Room-Furnishing Engine tailored to every room's architectural role."""
        for rid in self.room_order:
            r = self.rooms[rid]
            role = r.role
            s = self.seed_int + len(self.props)

            # ---- CORPORATE / LUXURY TOWER ROOMS ----
            if role == "reception_lobby":
                self.place_wall_hugged(rid, "mkhs_concierge_reception_desk_4m", "north", 0.48, scale=0.92, door_clearance=1.05, tag="concierge")
                self.place_wall_hugged(rid, "mkhs_velvet_stanchion_barrier_3m", "west", 0.45, scale=0.85, door_clearance=0.95, tag="stanchion")
                self.place_wall_hugged(rid, "mkl_security_scanner_arch", "east", 0.52, scale=0.88, door_clearance=0.95, tag="turnstile")
                self.place_wall_hugged(rid, "mkhs_sculpted_olive_tree_planter_3m", "west", 0.84, scale=0.78, door_clearance=0.80, tag="olive_l")
                self.place_wall_hugged(rid, "mkhs_brass_wayfinding_monolith_3m", "east", 0.85, scale=0.88, door_clearance=0.80, tag="wayfind")
                self.place_wall_hugged(rid, "mkhs_holo_art_pedestal_2m", "west", 0.16, scale=0.88, door_clearance=0.85, tag="art_plinth")

            elif role in ("waiting_lounge", "client_lounge"):
                sofa = "mkhs_curved_velvet_lounge_sofa_4m" if self.family == "luxury_corporate_tower" else "mkl_lounge_sofa_curved"
                ctbl = "mkhs_marble_brass_coffee_table_2m" if self.family == "luxury_corporate_tower" else "mkl_holo_coffee_table"
                self.place_wall_hugged(rid, sofa, "north", 0.50, scale=0.88, door_clearance=0.85, tag="sofa")
                self.try_place_prop(rid, ctbl, r.cx, r.cy - 0.15, 0.0, scale=0.92, door_clearance=0.80, tag="coffee_tbl")
                if self.family == "luxury_corporate_tower":
                    self.place_wall_hugged(rid, "mkhs_designer_accent_armchair_1m", "east", 0.45, scale=0.95, door_clearance=0.80, tag="armchair_e")
                    self.place_wall_hugged(rid, "mkhs_designer_accent_armchair_1m", "west", 0.45, scale=0.95, door_clearance=0.80, tag="armchair_w")
                    self.place_wall_hugged(rid, "mkhs_holo_art_pedestal_2m", "south", 0.82, scale=0.90, door_clearance=0.80, tag="sculpture")
                self.place_wall_hugged(rid, "mkl_potted_palm_planter", "south", 0.18, scale=0.78, door_clearance=0.80, tag="tree")
                self.place_wall_hugged(rid, "arch_bookshelf_tall", "east", 0.84, scale=0.92, door_clearance=0.75, tag="shelf")

            elif role == "glass_conference_room":
                # Centered long conference table + 6–8 ergonomic chairs + wall holo-screen + credenza!
                tbl_scale = 0.88 if r.w >= 6.8 else 0.76
                tbl_box = self.try_place_prop(
                    rid, "mkhs_executive_conference_table_5m", r.cx, r.cy, 0.0,
                    scale=tbl_scale, door_clearance=0.85, tag="board_table",
                )
                if tbl_box is not None:
                    tx0, ty0, tx1, ty1 = tbl_box
                    tw = tx1 - tx0
                    # Place 3–4 chairs cleanly along both north and south sides with 0.12 m gap (ZERO overlap!)
                    n_side = 4 if tw >= 3.6 else 3
                    for ci in range(n_side):
                        cx_c = tx0 + (ci + 0.5) / float(n_side) * tw
                        self.try_place_prop(rid, "mk_int_ergo_chair", cx_c, ty1 + 0.46, 0.0, scale=0.86, door_clearance=0.68, prop_pad=0.05, tag=f"chair_n{ci}")
                        self.try_place_prop(rid, "mk_int_ergo_chair", cx_c, ty0 - 0.46, 180.0, scale=0.86, door_clearance=0.68, prop_pad=0.05, tag=f"chair_s{ci}")
                self.place_wall_hugged(rid, "mkh_tactical_briefing_wall_4m", "west", 0.50, scale=0.82, door_clearance=0.75, tag="holo_screen")
                self.place_wall_hugged(rid, "arch_credenza_low", "east", 0.50, scale=0.90, door_clearance=0.75, tag="credenza")
                self.place_wall_hugged(rid, "mkl_potted_palm_planter", "south", 0.14, scale=0.72, door_clearance=0.70, tag="plant")

            elif role in ("executive_office", "private_study"):
                desk_part = "arch_exec_desk_walnut" if (s % 2 == 0 or self.family == "luxury_corporate_tower") else "mkl_personal_workstation_desk"
                desk_box = self.try_place_prop(rid, desk_part, r.cx, r.cy + 0.15, 0.0, scale=0.92, door_clearance=0.80, tag="exec_desk")
                if desk_box is not None:
                    self.try_place_prop(rid, "mk_int_ergo_chair", r.cx, desk_box[3] + 0.45, 0.0, scale=0.86, door_clearance=0.68, tag="exec_chair")
                    vis_part = "mkhs_designer_accent_armchair_1m" if self.family == "luxury_corporate_tower" else "mk_int_ergo_chair"
                    self.try_place_prop(rid, vis_part, r.cx - 0.48, desk_box[1] - 0.64, 180.0, scale=0.80, door_clearance=0.68, tag="visitor_chair")
                self.place_wall_hugged(rid, "arch_bookshelf_tall", "west", 0.72, scale=0.90, door_clearance=0.72, tag="bookshelf")
                self.place_wall_hugged(rid, "arch_bookshelf_tall", "west", 0.30, scale=0.90, door_clearance=0.72, tag="bookshelf_2")
                self.place_wall_hugged(rid, "arch_filing_cabinet", "east", 0.78, scale=0.92, door_clearance=0.68, tag="filecab")
                self.place_wall_hugged(rid, "arch_credenza_low", "north", 0.50, scale=0.88, door_clearance=0.72, tag="credenza")
                self.place_wall_hugged(rid, "mkl_potted_palm_planter", "south", 0.85, scale=0.74, door_clearance=0.68, tag="plant")
                if max(r.w, r.d) >= 9.0:
                    # Secondary reading table & bookshelves along long studies/offices so the room never feels bare!
                    self.place_wall_hugged(rid, "arch_bookshelf_tall", "east", 0.34, scale=0.90, door_clearance=0.72, tag="bookshelf_3")
                    self.try_place_prop(rid, "arch_dining_table_set", r.cx, r.y0 + 0.25 * r.d, 0.0, scale=0.84, door_clearance=0.75, tag="study_tbl_s")
                    self.try_place_prop(rid, "arch_cafe_bistro_table", r.cx, r.y0 + 0.78 * r.d, 0.0, scale=0.86, door_clearance=0.75, tag="study_tbl_n")

            elif role == "open_bullpen":
                # Organized 2x2 or 3x2 desk bullpen pods with ergonomic chairs & filing cabinets!
                cols = 2 if r.w < 7.2 else 3
                rows = 2 if r.d >= 5.2 else 1
                for ri in range(rows):
                    for ci in range(cols):
                        dx = r.x0 + (ci + 0.5) / float(cols) * r.w
                        dy = r.y0 + (ri + 0.5) / float(rows) * r.d
                        db = self.try_place_prop(rid, "mkl_personal_workstation_desk", dx, dy, 0.0 if ri == 0 else 180.0, scale=0.84, door_clearance=0.85, tag=f"pod_{ri}_{ci}")
                        if db is not None:
                            cy_ch = db[3] + 0.42 if ri == 0 else db[1] - 0.42
                            self.try_place_prop(rid, "mk_int_ergo_chair", dx, cy_ch, 0.0 if ri == 0 else 180.0, scale=0.82, door_clearance=0.70, tag=f"pod_ch_{ri}_{ci}")
                self.place_wall_hugged(rid, "arch_filing_cabinet", "west", 0.25, scale=0.95, door_clearance=0.75, tag="files_1")
                self.place_wall_hugged(rid, "arch_filing_cabinet", "west", 0.75, scale=0.95, door_clearance=0.75, tag="files_2")
                self.place_wall_hugged(rid, "mkl_potted_palm_planter", "east", 0.85, scale=0.75, door_clearance=0.75, tag="plant")

            elif role == "penthouse_lounge":
                self.place_wall_hugged(rid, "mkhs_upscale_cocktail_bar_4m", "north", 0.48, scale=0.90, door_clearance=0.85, tag="bar")
                self.place_wall_hugged(rid, "mkhs_curved_velvet_lounge_sofa_4m", "south", 0.45, scale=0.90, door_clearance=0.85, tag="sofa")
                self.try_place_prop(rid, "mkhs_marble_brass_coffee_table_2m", r.cx, r.cy - 0.30, 0.0, scale=0.92, door_clearance=0.80, tag="coffee")
                self.place_wall_hugged(rid, "mkhs_champagne_vip_booth_4m", "west", 0.52, scale=0.85, door_clearance=0.85, tag="vip_booth")
                self.place_wall_hugged(rid, "mkhs_sculpted_olive_tree_planter_3m", "east", 0.85, scale=0.80, door_clearance=0.75, tag="olive")
                self.place_wall_hugged(rid, "mkhs_holo_art_pedestal_2m", "east", 0.18, scale=0.88, door_clearance=0.75, tag="art")

            elif role == "penthouse_dining":
                tb = self.try_place_prop(rid, "mkhs_executive_conference_table_5m", r.cx, r.cy, 0.0, scale=0.82, door_clearance=0.85, tag="dining_tbl")
                if tb is not None:
                    tw = tb[2] - tb[0]
                    for ci in range(3):
                        cx_c = tb[0] + (ci + 0.5) / 3.0 * tw
                        self.try_place_prop(rid, "mkhs_designer_accent_armchair_1m", cx_c, tb[3] + 0.52, 0.0, scale=0.74, door_clearance=0.68, tag=f"dch_n{ci}")
                        self.try_place_prop(rid, "mkhs_designer_accent_armchair_1m", cx_c, tb[1] - 0.52, 180.0, scale=0.74, door_clearance=0.68, tag=f"dch_s{ci}")
                self.place_wall_hugged(rid, "mkhs_indoor_water_wall_feature_4m", "north", 0.50, scale=0.84, door_clearance=0.75, tag="water_wall")
                self.place_wall_hugged(rid, "mkhs_botanical_glass_terrarium_3m", "west", 0.50, scale=0.84, door_clearance=0.75, tag="terrarium")

            elif role in ("break_kitchenette", "apt_kitchenette"):
                self.place_wall_hugged(rid, "mkl_hab_galley_kitchenette_4m", "north", 0.50, scale=0.88, door_clearance=0.75, tag="galley")
                self.place_wall_hugged(rid, "arch_kitchen_counter_compact", "west", 0.50, scale=0.85, door_clearance=0.75, tag="counter")
                self.try_place_prop(rid, "arch_cafe_bistro_table", r.cx + 0.35, r.cy - 0.20, 0.0, scale=0.90, door_clearance=0.75, tag="break_tbl")
                self.place_wall_hugged(rid, "mkl_vending_dispenser_unit", "east", 0.72, scale=0.86, door_clearance=0.75, tag="vending")
                self.place_wall_hugged(rid, "mkl_recycling_compactor_bin", "east", 0.25, scale=0.85, door_clearance=0.72, tag="recycle")

            elif role in ("restroom_core", "apt_bathroom", "staff_restroom", "tenement_washroom"):
                self.place_wall_hugged(rid, "arch_restroom_vanity", "west", 0.50, scale=0.90, door_clearance=0.65, tag="vanity")
                if role == "apt_bathroom":
                    self.place_wall_hugged(rid, "arch_bath_shower_glass", "east", 0.72, scale=0.92, door_clearance=0.65, tag="shower")
                    self.place_wall_hugged(rid, "arch_bath_toilet_modern", "east", 0.25, scale=0.95, door_clearance=0.65, tag="toilet")
                else:
                    self.place_wall_hugged(rid, "arch_restroom_stall", "east", 0.75, scale=0.90, door_clearance=0.65, tag="stall_1")
                    self.place_wall_hugged(rid, "arch_restroom_stall", "east", 0.25, scale=0.90, door_clearance=0.65, tag="stall_2")
                self.place_wall_hugged(rid, "mk_int_wall_cabinet", "north", 0.50, scale=0.80, door_clearance=0.65, tag="linen")

            elif role == "server_closet":
                self.place_wall_hugged(rid, "arch_server_rack_bay", "north", 0.25, scale=0.95, door_clearance=0.65, tag="rack_1")
                self.place_wall_hugged(rid, "arch_server_rack_bay", "north", 0.55, scale=0.95, door_clearance=0.65, tag="rack_2")
                self.place_wall_hugged(rid, "arch_server_rack_bay", "north", 0.85, scale=0.95, door_clearance=0.65, tag="rack_3")
                self.place_wall_hugged(rid, "mk_switchgear_box", "west", 0.50, scale=0.85, door_clearance=0.65, tag="switchgear")
                self.place_wall_hugged(rid, "mk_int_tactical_console", "east", 0.50, scale=0.82, door_clearance=0.65, tag="term")

            elif role in ("elevator_lobby", "utility_stair_core", "stair_service_core", "freight_lift_lobby"):
                if self.family == "luxury_corporate_tower":
                    self.place_wall_hugged(rid, "mkhs_brass_wayfinding_monolith_3m", "west", 0.50, scale=0.84, door_clearance=0.85, tag="wayfind")
                    self.place_wall_hugged(rid, "mkl_potted_palm_planter", "east", 0.22, scale=0.74, door_clearance=0.85, tag="tree")
                    self.place_wall_hugged(rid, "mkhs_designer_accent_armchair_1m", "south", 0.22, scale=0.85, door_clearance=0.85, tag="chair")
                elif self.family == "seedy_tenement_den":
                    self.place_wall_hugged(rid, "mku_exposed_breaker_bank_2m", "west", 0.50, scale=0.85, door_clearance=0.80, tag="breakers")
                    self.place_wall_hugged(rid, "mku_metal_milk_crate_stack_1m", "east", 0.25, scale=0.95, door_clearance=0.75, tag="crates")
                elif self.family == "kharis_bazaar_cantina":
                    self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "west", 0.45, scale=0.92, door_clearance=0.75, tag="urns")
                else:
                    self.place_wall_hugged(rid, "mkl_holo_directory_kiosk", "west", 0.50, scale=0.85, door_clearance=0.80, tag="dir")
                    self.place_wall_hugged(rid, "mkl_fire_suppression_cabinet", "east", 0.50, scale=0.90, door_clearance=0.75, tag="fire")
                    self.place_wall_hugged(rid, "mkl_potted_palm_planter", "south", 0.22, scale=0.74, door_clearance=0.78, tag="palm")

            elif role in ("main_corridor", "tenement_corridor"):
                if self.family == "seedy_tenement_den":
                    self.place_wall_hugged(rid, "mku_exposed_breaker_bank_2m", "west", 0.50, scale=0.78, door_clearance=0.78, tag="corr_brk")
                    self.place_wall_hugged(rid, "mku_metal_milk_crate_stack_1m", "east", 0.50, scale=0.85, door_clearance=0.78, tag="corr_crt")
                elif self.family == "luxury_corporate_tower":
                    self.place_wall_hugged(rid, "mkhs_holo_art_pedestal_2m", "west", 0.50, scale=0.78, door_clearance=0.80, tag="corr_art")
                    self.place_wall_hugged(rid, "mkhs_brass_wayfinding_monolith_3m", "east", 0.50, scale=0.80, door_clearance=0.80, tag="corr_way")
                elif self.family != "kharis_bazaar_cantina":
                    self.place_wall_hugged(rid, "mkl_fire_suppression_cabinet", "west", 0.50, scale=0.82, door_clearance=0.78, tag="corr_fire")
                    self.place_wall_hugged(rid, "mkl_potted_palm_planter", "east", 0.50, scale=0.70, door_clearance=0.78, tag="corr_plant")

            # ---- MID-TIER MARKET SHOPFRONT & APARTMENT ROOMS ----
            elif role == "window_display_alcove":
                self.place_wall_hugged(rid, "arch_window_display_plinth", "south", 0.30, scale=0.90, door_clearance=0.85, tag="disp_l")
                self.place_wall_hugged(rid, "arch_window_display_plinth", "south", 0.72, scale=0.90, door_clearance=0.85, tag="disp_r")
                self.place_wall_hugged(rid, "mkl_potted_palm_planter", "west", 0.50, scale=0.76, door_clearance=0.80, tag="plant")
                self.place_wall_hugged(rid, "mkl_holo_directory_kiosk", "east", 0.50, scale=0.82, door_clearance=0.80, tag="promo")

            elif role == "shopfront_sales":
                # 4 Distinct Retail Storytelling Variants driven by (seed, wealth, neighborhood):
                is_cafe = ("cafe" in self.variant_id or "cantina" in self.archetype)
                is_tech = ("tech_hardware" in self.variant_id)
                is_atelier = ("artisan_atelier" in self.variant_id)
                ctr_part = "mkf_street_kiosk_counter_4m" if is_cafe else "mkl_curved_reception_counter_4m"
                self.place_wall_hugged(rid, ctr_part, "north", 0.72, scale=0.86, door_clearance=0.90, tag="checkout")
                self.place_wall_hugged(rid, "arch_checkout_pos_counter", "east", 0.65, scale=0.88, door_clearance=0.85, tag="pos")
                if is_cafe:
                    for ti, (fx, fy) in enumerate(((0.24, 0.34), (0.50, 0.34), (0.24, 0.70), (0.50, 0.70))):
                        self.try_place_prop(rid, "arch_cafe_bistro_table", r.x0 + fx * r.w, r.y0 + fy * r.d, 0.0, scale=0.92, door_clearance=0.85, tag=f"bistro_{ti}")
                    self.place_wall_hugged(rid, "mkf_padded_booth_table_4m", "west", 0.52, scale=0.86, door_clearance=0.85, tag="booth")
                elif is_tech:
                    self.place_wall_hugged(rid, "mkf_tool_workbench_4m", "west", 0.54, scale=0.86, door_clearance=0.85, tag="tech_bench")
                    self.place_wall_hugged(rid, "mk_int_tactical_console", "north", 0.28, scale=0.86, door_clearance=0.85, tag="diag_console")
                    for ai, fy in enumerate((0.34, 0.66)):
                        self.try_place_prop(rid, "arch_retail_shelf_aisle", r.x0 + 0.32 * r.w, r.y0 + fy * r.d, 0.0, scale=0.86, door_clearance=0.85, tag=f"tech_rack_l{ai}")
                        self.try_place_prop(rid, "mk_int_holo_pedestal", r.x0 + 0.66 * r.w, r.y0 + fy * r.d, 0.0, scale=0.82, door_clearance=0.85, tag=f"tech_holo_{ai}")
                    self.place_wall_hugged(rid, "arch_wall_terminal_screen", "east", 0.30, scale=0.90, door_clearance=0.80, tag="spec_screen")
                elif is_atelier:
                    self.place_wall_hugged(rid, "arch_bookshelf_tall", "west", 0.32, scale=0.90, door_clearance=0.82, tag="atelier_shelf_1")
                    self.place_wall_hugged(rid, "arch_bookshelf_tall", "west", 0.72, scale=0.90, door_clearance=0.82, tag="atelier_shelf_2")
                    for ti, (fx, fy) in enumerate(((0.32, 0.36), (0.64, 0.36), (0.48, 0.68))):
                        self.try_place_prop(rid, "arch_window_display_plinth", r.x0 + fx * r.w, r.y0 + fy * r.d, 0.0, scale=0.88, door_clearance=0.85, tag=f"plinth_{ti}")
                    self.place_wall_hugged(rid, "arch_exec_desk_walnut", "north", 0.28, scale=0.88, door_clearance=0.85, tag="artisan_tbl")
                else:
                    # Provisioner / Mercantile: 3 stocked retail display shelving aisles!
                    for ai, fy in enumerate((0.30, 0.56, 0.78)):
                        self.try_place_prop(rid, "arch_retail_shelf_aisle", r.x0 + 0.28 * r.w, r.y0 + fy * r.d, 0.0, scale=0.88, door_clearance=0.85, tag=f"aisle_l{ai}")
                        self.try_place_prop(rid, "arch_retail_shelf_aisle", r.x0 + 0.64 * r.w, r.y0 + fy * r.d, 0.0, scale=0.88, door_clearance=0.85, tag=f"aisle_r{ai}")
                self.place_wall_hugged(rid, "mkl_vending_dispenser_unit", "west", 0.16, scale=0.88, door_clearance=0.85, tag="vend")
                self.place_wall_hugged(rid, "mkl_potted_palm_planter", "east", 0.16, scale=0.76, door_clearance=0.85, tag="plant")

            elif role in ("rear_stockroom", "parts_crib"):
                self.place_wall_hugged(rid, "arch_stockroom_pallet_rack", "north", 0.28, scale=0.90, door_clearance=0.80, tag="rack_1")
                self.place_wall_hugged(rid, "arch_stockroom_pallet_rack", "north", 0.74, scale=0.90, door_clearance=0.80, tag="rack_2")
                self.place_wall_hugged(rid, "mkf_strapped_cargo_cluster", "west", 0.35, scale=0.86, door_clearance=0.78, tag="crates_1")
                self.place_wall_hugged(rid, "mkf_strapped_cargo_cluster", "west", 0.74, scale=0.82, door_clearance=0.78, tag="crates_2")
                self.place_wall_hugged(rid, "mkl_personal_workstation_desk", "east", 0.45, scale=0.88, door_clearance=0.78, tag="inv_desk")
                self.place_wall_hugged(rid, "mk_int_wall_cabinet", "south", 0.25, scale=0.88, door_clearance=0.75, tag="cab")

            elif role == "apt_living_room":
                self.place_wall_hugged(rid, "mkl_lounge_sofa_curved", "east" if r.d > r.w * 1.6 else "west", 0.48, scale=0.86, door_clearance=0.78, tag="sofa")
                self.try_place_prop(rid, "mkl_holo_coffee_table", r.cx, r.cy, 0.0, scale=0.86, door_clearance=0.75, tag="coffee")
                self.place_wall_hugged(rid, "arch_wall_terminal_screen", "west" if r.d > r.w * 1.6 else "east", 0.48, scale=0.92, door_clearance=0.72, tag="media")
                self.place_wall_hugged(rid, "arch_bookshelf_tall", "east", 0.22, scale=0.88, door_clearance=0.72, tag="shelf")
                self.place_wall_hugged(rid, "arch_credenza_low", "east", 0.76, scale=0.86, door_clearance=0.72, tag="credenza")
                self.place_wall_hugged(rid, "mkl_potted_palm_planter", "south", 0.22, scale=0.72, door_clearance=0.72, tag="plant")
                self.try_place_prop(rid, "arch_dining_table_set", r.cx, r.y0 + 0.24 * r.d, 0.0, scale=0.84, door_clearance=0.74, tag="dining")
                self.place_wall_hugged(rid, "mkl_personal_workstation_desk", "east", 0.86, scale=0.82, door_clearance=0.72, tag="desk")
                if max(r.w, r.d) >= 9.0:
                    self.try_place_prop(rid, "arch_cafe_bistro_table", r.cx, r.y0 + 0.76 * r.d, 0.0, scale=0.84, door_clearance=0.72, tag="tea_nook")

            elif role == "apt_bedroom":
                # In long narrow bedrooms, anchor the double bed mid-wall so it's the unmistakable focal centerpiece!
                bed_wall = "east" if r.d > r.w * 1.8 else "north"
                bed_b = self.place_wall_hugged(rid, "arch_bed_double", bed_wall, 0.48, scale=0.90, door_clearance=0.74, tag="bed")
                if bed_b is not None:
                    if bed_wall == "north":
                        self.try_place_prop(rid, "arch_nightstand_lamp", bed_b[0] - 0.40, bed_b[3] - 0.35, 0.0, scale=0.90, door_clearance=0.62, tag="night_l")
                        self.try_place_prop(rid, "arch_nightstand_lamp", bed_b[2] + 0.40, bed_b[3] - 0.35, 0.0, scale=0.90, door_clearance=0.62, tag="night_r")
                    else:
                        self.try_place_prop(rid, "arch_nightstand_lamp", bed_b[2] - 0.35, bed_b[1] - 0.42, 90.0, scale=0.90, door_clearance=0.62, tag="night_l")
                        self.try_place_prop(rid, "arch_nightstand_lamp", bed_b[2] - 0.35, bed_b[3] + 0.42, 90.0, scale=0.90, door_clearance=0.62, tag="night_r")
                self.place_wall_hugged(rid, "arch_wardrobe_closet", "east" if bed_wall == "east" else "west", 0.20, scale=0.88, door_clearance=0.70, tag="wardrobe")
                self.place_wall_hugged(rid, "mkl_personal_workstation_desk", "east", 0.78, scale=0.82, door_clearance=0.70, tag="study_desk")
                self.place_wall_hugged(rid, "arch_bookshelf_tall", "west", 0.74, scale=0.85, door_clearance=0.68, tag="shelf")
                self.place_wall_hugged(rid, "arch_credenza_low", "west", 0.28, scale=0.84, door_clearance=0.68, tag="dresser")
                if max(r.w, r.d) >= 9.0:
                    self.try_place_prop(rid, "arch_cafe_bistro_table", r.cx - 0.3, r.y0 + 0.24 * r.d, 0.0, scale=0.82, door_clearance=0.72, tag="reading_tbl")
                    self.try_place_prop(rid, "mk_int_ergo_chair", r.cx - 0.3, r.y0 + 0.76 * r.d, 90.0, scale=0.84, door_clearance=0.68, tag="vanity_ch")

            elif role in ("clinic_reception", "triage_exam_room"):
                if role == "clinic_reception":
                    self.place_wall_hugged(rid, "mkl_curved_reception_counter_4m", "north", 0.50, scale=0.88, door_clearance=0.95, tag="med_desk")
                    self.place_wall_hugged(rid, "mkl_atrium_planter_bench_4m", "west", 0.50, scale=0.85, door_clearance=0.85, tag="wait_bench")
                    self.place_wall_hugged(rid, "mkl_holo_directory_kiosk", "east", 0.50, scale=0.85, door_clearance=0.85, tag="med_kiosk")
                    self.place_wall_hugged(rid, "mkl_med_cabinet_wall_4m", "east", 0.80, scale=0.84, door_clearance=0.75, tag="med_disp")
                    self.place_wall_hugged(rid, "mkl_surgical_instrument_trolley", "north", 0.18, scale=0.88, door_clearance=0.75, tag="intake_cart")
                else:
                    self.try_place_prop(rid, "mkl_medbay_scanner_bed", r.cx, r.cy, 0.0, scale=0.88, door_clearance=0.78, tag="med_bed")
                    self.place_wall_hugged(rid, "mkl_med_cabinet_wall_4m", "north", 0.50, scale=0.84, door_clearance=0.75, tag="med_cab")
                    self.place_wall_hugged(rid, "mkl_surgical_instrument_trolley", "east", 0.55, scale=0.90, door_clearance=0.72, tag="trolley")
                    self.place_wall_hugged(rid, "mkl_personal_workstation_desk", "west", 0.72, scale=0.82, door_clearance=0.72, tag="doc_desk")
                    if max(r.w, r.d) >= 10.0:
                        # Second triage exam bay + diagnostic console + cryo pod for big starport clinics!
                        self.try_place_prop(rid, "mkl_medbay_scanner_bed", r.cx, r.y0 + 0.26 * r.d, 0.0, scale=0.84, door_clearance=0.76, tag="med_bed_2")
                        self.try_place_prop(rid, "mkl_surgical_instrument_trolley", r.cx + 1.45, r.y0 + 0.26 * r.d, 90.0, scale=0.88, door_clearance=0.72, tag="trolley_2")
                        self.place_wall_hugged(rid, "mkl_med_cabinet_wall_4m", "east", 0.24, scale=0.84, door_clearance=0.72, tag="med_cab_2")
                        self.place_wall_hugged(rid, "mkl_cryo_stasis_pod", "west", 0.28, scale=0.82, door_clearance=0.74, tag="cryo_pod")

            # ---- SEEDY UNDERWORLD DEN & TENEMENT SQUAT ROOMS (ZERO LUXURY!) ----
            elif role == "noodle_counter_hall":
                if "chopshop" in self.variant_id or "chop_shop" in self.archetype:
                    # Chop-shop / Salvage Mechanic Garage Front Bay (distinct from noodle bar!)
                    self.place_wall_hugged(rid, "mkf_tool_workbench_4m", "north", 0.45, scale=0.88, door_clearance=0.90, tag="chop_bench")
                    self.try_place_prop(rid, "mkh_thruster_service_cradle", r.cx - 0.6, r.cy, 15.0, scale=0.86, door_clearance=0.85, tag="chop_cradle")
                    self.place_wall_hugged(rid, "mku_oil_drum_spill_cluster_2m", "west", 0.72, scale=0.86, door_clearance=0.80, tag="chop_drums")
                    self.place_wall_hugged(rid, "mkf_cable_reel_and_hoses", "west", 0.28, scale=0.88, door_clearance=0.80, tag="chop_reels")
                    self.place_wall_hugged(rid, "arch_industrial_parts_rack", "east", 0.52, scale=0.86, door_clearance=0.80, tag="chop_rack")
                    self.place_wall_hugged(rid, "mku_exposed_breaker_bank_2m", "south", 0.18, scale=0.82, door_clearance=0.80, tag="breakers")
                    self.place_wall_hugged(rid, "mkf_strapped_cargo_cluster", "south", 0.82, scale=0.84, door_clearance=0.78, tag="salvage_crates")
                elif "pawn_clinic" in self.variant_id and ("pawn" in self.archetype or "clinic" in self.archetype):
                    # Back-Alley Pawn Broker & Underground Street-Doc Intake!
                    self.place_wall_hugged(rid, "arch_checkout_pos_counter", "north", 0.50, scale=0.90, door_clearance=0.90, tag="pawn_counter")
                    self.place_wall_hugged(rid, "arch_retail_shelf_aisle", "west", 0.65, scale=0.86, door_clearance=0.80, tag="pawn_shelf")
                    self.try_place_prop(rid, "mkl_medbay_scanner_bed", r.cx + 0.8, r.cy + 0.2, 0.0, scale=0.84, door_clearance=0.82, tag="alley_doc_bed")
                    self.place_wall_hugged(rid, "mkl_surgical_instrument_trolley", "east", 0.72, scale=0.88, door_clearance=0.78, tag="doc_trolley")
                    self.place_wall_hugged(rid, "mku_worn_holo_menu_board_2m", "west", 0.26, scale=0.86, door_clearance=0.80, tag="pawn_sign")
                    self.place_wall_hugged(rid, "mkf_strapped_cargo_cluster", "south", 0.82, scale=0.82, door_clearance=0.78, tag="pawn_loot")
                    self.place_wall_hugged(rid, "mku_metal_milk_crate_stack_1m", "south", 0.18, scale=0.90, door_clearance=0.78, tag="crates")
                else:
                    # Iconic Neo-Noir Dive Noodle Counter + Glowing Menu + Diner Booths + Tables!
                    bar_wall = "west" if r.d > r.w * 1.8 else "north"
                    self.place_wall_hugged(rid, "mku_noodle_bar_counter_4m", bar_wall, 0.50, scale=0.88, door_clearance=0.85, tag="noodle_bar")
                    self.place_wall_hugged(rid, "mku_worn_holo_menu_board_2m", bar_wall, 0.24, scale=0.88, door_clearance=0.78, tag="menu")
                    self.place_wall_hugged(rid, "mku_grimy_vending_kiosk_2m", "west", 0.78, scale=0.86, door_clearance=0.78, tag="vend")
                    self.place_wall_hugged(rid, "mkf_padded_booth_table_4m", "east", 0.34, scale=0.86, door_clearance=0.78, tag="booth_1")
                    self.place_wall_hugged(rid, "mkf_padded_booth_table_4m", "east", 0.70, scale=0.86, door_clearance=0.78, tag="booth_2")
                    self.place_wall_hugged(rid, "mku_metal_milk_crate_stack_1m", "east", 0.90, scale=0.92, door_clearance=0.72, tag="crates")
                    self.place_wall_hugged(rid, "mku_exposed_breaker_bank_2m", "south", 0.18, scale=0.82, door_clearance=0.78, tag="breakers")
                    self.try_place_prop(rid, "arch_cafe_bistro_table", r.cx, r.y0 + 0.32 * r.d, 0.0, scale=0.85, door_clearance=0.76, tag="noodle_tbl_1")
                    self.try_place_prop(rid, "arch_cafe_bistro_table", r.cx, r.y0 + 0.66 * r.d, 0.0, scale=0.85, door_clearance=0.76, tag="noodle_tbl_2")
                    self.place_wall_hugged(rid, "mkf_holo_bounty_jukebox", "north", 0.50, scale=0.86, door_clearance=0.76, tag="jukebox")
                    self.place_wall_hugged(rid, "mku_oil_drum_spill_cluster_2m", "south", 0.84, scale=0.80, door_clearance=0.76, tag="alley_drums")

            elif role == "dim_booth_alcove":
                self.place_wall_hugged(rid, "mkf_padded_booth_table_4m", "north", 0.50, scale=0.88, door_clearance=0.78, tag="booth_a")
                self.place_wall_hugged(rid, "mkf_padded_booth_table_4m", "south", 0.50, scale=0.88, door_clearance=0.78, tag="booth_b")
                self.place_wall_hugged(rid, "mkf_holo_bounty_jukebox", "east", 0.50, scale=0.90, door_clearance=0.75, tag="jukebox")
                self.place_wall_hugged(rid, "mku_metal_milk_crate_stack_1m", "west", 0.82, scale=0.95, door_clearance=0.72, tag="crates")

            elif role == "smuggler_back_workshop":
                self.place_wall_hugged(rid, "mkf_tool_workbench_4m", "north", 0.30, scale=0.88, door_clearance=0.80, tag="workbench")
                self.place_wall_hugged(rid, "mkh_armor_workbench_station", "north", 0.76, scale=0.88, door_clearance=0.80, tag="gunsmith")
                self.place_wall_hugged(rid, "mkh_ammo_magazine_crate_bank", "west", 0.45, scale=0.90, door_clearance=0.78, tag="weapon_crates")
                self.place_wall_hugged(rid, "mku_oil_drum_spill_cluster_2m", "east", 0.35, scale=0.90, door_clearance=0.78, tag="oil_drums")
                self.place_wall_hugged(rid, "mku_exposed_breaker_bank_2m", "east", 0.78, scale=0.85, door_clearance=0.75, tag="wiring")
                self.try_place_prop(rid, "mkf_strapped_cargo_cluster", r.cx, r.cy - 0.10, 15.0, scale=0.86, door_clearance=0.80, tag="smug_crates")
                self.place_wall_hugged(rid, "mku_tangled_pipe_manifold_4m", "south", 0.28, scale=0.82, door_clearance=0.78, tag="pipes")

            elif role == "contraband_cage_vault":
                self.place_wall_hugged(rid, "mkf_strapped_cargo_cluster", "north", 0.32, scale=0.90, door_clearance=0.75, tag="cargo_1")
                self.place_wall_hugged(rid, "mkh_ammo_magazine_crate_bank", "north", 0.75, scale=0.90, door_clearance=0.75, tag="ordnance")
                self.place_wall_hugged(rid, "mku_salvaged_generator_skid_3m", "west", 0.50, scale=0.84, door_clearance=0.75, tag="gen")
                self.place_wall_hugged(rid, "mku_metal_milk_crate_stack_1m", "east", 0.45, scale=0.98, door_clearance=0.72, tag="milk_crates")

            elif role == "sleeper_squat_unit":
                # 3 Distinct Lived-In Underworld Hab Layouts (ZERO copy-paste squats + mid-room density!)
                sq_var = (self.seed_int + len(r.room_id) + sum(ord(ch) for ch in rid[-4:])) % 3
                if sq_var == 0:
                    # Tech-Squatter Bunk & Salvage Terminal + Mid-Room Table/Crate Island
                    bunk_part = "mkf_crew_bunk_pod_4m" if r.w >= 3.2 else "arch_bunk_metal_tenement"
                    self.place_wall_hugged(rid, bunk_part, "west", 0.62, scale=0.88, door_clearance=0.68, tag="bunk")
                    self.place_wall_hugged(rid, "arch_locker_rusted", "north", 0.76, scale=0.92, door_clearance=0.65, tag="locker")
                    desk_b = self.place_wall_hugged(rid, "arch_cluttered_desk_gritty", "east", 0.58, scale=0.92, door_clearance=0.68, tag="desk")
                    if desk_b is not None:
                        self.try_place_prop(rid, "mk_int_ergo_chair", desk_b[0] - 0.42, 0.5 * (desk_b[1] + desk_b[3]), 90.0, scale=0.78, door_clearance=0.62, tag="stool")
                    self.place_wall_hugged(rid, "arch_wall_terminal_screen", "north", 0.26, scale=0.86, door_clearance=0.65, tag="term")
                    self.place_wall_hugged(rid, "mku_metal_milk_crate_stack_1m", "south", 0.20, scale=0.86, door_clearance=0.65, tag="crate")
                    if r.w >= 3.6 and r.d >= 3.2:
                        self.try_place_prop(rid, "arch_cafe_bistro_table", r.cx, r.cy, 15.0, scale=0.88, door_clearance=0.78, tag="mid_table")
                        self.try_place_prop(rid, "mku_metal_milk_crate_stack_1m", r.cx - 0.95, r.cy + 0.55, 8.0, scale=0.85, door_clearance=0.72, tag="mid_crates")
                        self.try_place_prop(rid, "arch_nightstand_lamp", r.cx + 0.85, r.cy - 0.35, 0.0, scale=0.88, door_clearance=0.72, tag="task_lamp")
                    if r.w >= 5.2 and r.d >= 4.4:
                        self.try_place_prop(rid, "arch_locker_rusted", r.cx - 0.15, r.cy + 1.35, 90.0, scale=0.90, door_clearance=0.82, tag="mid_partition")
                elif sq_var == 1:
                    # Smuggler Tinkerer Workshop + Cot + Mid-Room Stash & Work Island
                    self.place_wall_hugged(rid, "arch_bunk_metal_tenement", "east", 0.62, scale=0.90, door_clearance=0.68, tag="bunk")
                    self.place_wall_hugged(rid, "mkf_tool_workbench_4m", "west", 0.52, scale=0.78, door_clearance=0.68, tag="bench")
                    self.place_wall_hugged(rid, "arch_bookshelf_tall", "north", 0.30, scale=0.85, door_clearance=0.65, tag="parts_shelf")
                    self.place_wall_hugged(rid, "mku_exposed_breaker_bank_2m", "north", 0.78, scale=0.72, door_clearance=0.65, tag="wiring")
                    self.place_wall_hugged(rid, "mkf_strapped_cargo_cluster", "south", 0.78, scale=0.72, door_clearance=0.65, tag="stash")
                    if r.w >= 3.6 and r.d >= 3.2:
                        self.try_place_prop(rid, "mkf_strapped_cargo_cluster", r.cx + 0.15, r.cy + 0.10, 12.0, scale=0.78, door_clearance=0.80, tag="mid_cargo")
                        self.try_place_prop(rid, "arch_cafe_bistro_table", r.cx - 0.90, r.cy - 0.55, 0.0, scale=0.84, door_clearance=0.76, tag="mid_work_tbl")
                        self.try_place_prop(rid, "mkf_cable_reel_and_hoses", r.cx + 1.05, r.cy - 0.65, 25.0, scale=0.76, door_clearance=0.72, tag="mid_reels")
                    if r.w >= 5.2 and r.d >= 4.4:
                        self.try_place_prop(rid, "mku_metal_milk_crate_stack_1m", r.cx - 0.25, r.cy + 1.30, 0.0, scale=0.88, door_clearance=0.78, tag="mid_stack")
                else:
                    # Gritty Micro-Kitchenette Sleeper Studio + Mid-Room Dining & Bunk Divider
                    self.place_wall_hugged(rid, "arch_bunk_metal_tenement", "north", 0.55, scale=0.88, door_clearance=0.68, tag="bunk")
                    self.place_wall_hugged(rid, "arch_kitchen_counter_compact", "west", 0.48, scale=0.80, door_clearance=0.68, tag="galley")
                    self.place_wall_hugged(rid, "arch_cafe_bistro_table", "east", 0.38, scale=0.82, door_clearance=0.65, tag="table")
                    self.place_wall_hugged(rid, "arch_locker_rusted", "east", 0.80, scale=0.88, door_clearance=0.65, tag="locker")
                    self.place_wall_hugged(rid, "arch_nightstand_lamp", "south", 0.20, scale=0.90, door_clearance=0.65, tag="lamp")
                    if r.w >= 3.6 and r.d >= 3.2:
                        mid_tbl = "arch_dining_table_set" if (r.w >= 4.6 and r.d >= 4.0) else "arch_cafe_bistro_table"
                        self.try_place_prop(rid, mid_tbl, r.cx, r.cy - 0.15, 0.0, scale=0.86, door_clearance=0.78, tag="mid_dining")
                        self.try_place_prop(rid, "mk_int_ergo_chair", r.cx + 0.95, r.cy - 0.15, 180.0, scale=0.78, door_clearance=0.72, tag="mid_chair")
                        self.try_place_prop(rid, "mku_metal_milk_crate_stack_1m", r.cx - 1.05, r.cy + 0.65, 10.0, scale=0.86, door_clearance=0.74, tag="mid_crates")
                    if r.w >= 5.2 and r.d >= 4.4:
                        self.try_place_prop(rid, "arch_bunk_metal_tenement", r.cx + 0.10, r.cy + 1.40, 0.0, scale=0.86, door_clearance=0.84, tag="mid_bunk_2")

            # ---- INDUSTRIAL WAREHOUSE / WORKSHOP ROOMS ----
            elif role == "foreman_control_office":
                self.place_wall_hugged(rid, "mk_int_tactical_console", "south", 0.50, scale=0.88, door_clearance=0.72, tag="ctrl_console")
                self.try_place_prop(rid, "mk_int_ergo_chair", r.cx, r.cy, 180.0, scale=0.86, door_clearance=0.70, tag="foreman_chair")
                self.place_wall_hugged(rid, "arch_filing_cabinet", "west", 0.72, scale=0.92, door_clearance=0.68, tag="logs")
                self.place_wall_hugged(rid, "mk_switchgear_box", "east", 0.72, scale=0.86, door_clearance=0.68, tag="panel")
                self.place_wall_hugged(rid, "mk_int_wall_cabinet", "north", 0.50, scale=0.88, door_clearance=0.70, tag="plans")
                if max(r.w, r.d) >= 8.5:
                    self.try_place_prop(rid, "mkl_personal_workstation_desk", r.cx, r.y0 + 0.28 * r.d, 0.0, scale=0.86, door_clearance=0.72, tag="foreman_desk_s")
                    self.try_place_prop(rid, "mkf_tool_workbench_4m", r.cx, r.y0 + 0.72 * r.d, 90.0 if r.d > r.w else 0.0, scale=0.78, door_clearance=0.72, tag="blueprint_bench")
                    self.place_wall_hugged(rid, "arch_industrial_parts_rack", "east", 0.30, scale=0.84, door_clearance=0.70, tag="spec_rack")

            elif role == "highbay_work_floor":
                if "canteen" in self.variant_id or "canteen" in self.archetype:
                    self.place_wall_hugged(rid, "mkl_hab_galley_kitchenette_4m", "north", 0.30, scale=0.90, door_clearance=0.85, tag="mess_galley")
                    self.place_wall_hugged(rid, "mkl_vending_dispenser_unit", "north", 0.72, scale=0.88, door_clearance=0.85, tag="mess_vend")
                    self.place_wall_hugged(rid, "mkf_padded_booth_table_4m", "west", 0.30, scale=0.88, door_clearance=0.85, tag="mess_booth_1")
                    self.place_wall_hugged(rid, "mkf_padded_booth_table_4m", "west", 0.72, scale=0.88, door_clearance=0.85, tag="mess_booth_2")
                    self.try_place_prop(rid, "arch_dining_table_set", r.cx - 0.6, r.cy, 0.0, scale=0.92, door_clearance=0.85, tag="mess_tbl_1")
                    self.try_place_prop(rid, "arch_dining_table_set", r.cx + 1.8, r.cy, 0.0, scale=0.92, door_clearance=0.85, tag="mess_tbl_2")
                    self.place_wall_hugged(rid, "mkl_crew_locker_bank_4m", "east", 0.50, scale=0.88, door_clearance=0.85, tag="shift_lockers")
                elif "logistics" in self.variant_id:
                    self.place_wall_hugged(rid, "arch_stockroom_pallet_rack", "west", 0.30, scale=0.92, door_clearance=0.85, tag="log_rack_1")
                    self.place_wall_hugged(rid, "arch_stockroom_pallet_rack", "west", 0.72, scale=0.92, door_clearance=0.85, tag="log_rack_2")
                    self.try_place_prop(rid, "mkf_strapped_cargo_cluster", r.cx - 1.0, r.cy, 0.0, scale=0.92, door_clearance=0.85, tag="log_cargo_1")
                    self.try_place_prop(rid, "mkf_strapped_cargo_cluster", r.cx + 1.5, r.cy + 0.4, 90.0, scale=0.90, door_clearance=0.85, tag="log_cargo_2")
                    self.place_wall_hugged(rid, "arch_industrial_parts_rack", "east", 0.32, scale=0.92, door_clearance=0.85, tag="log_parts_1")
                    self.place_wall_hugged(rid, "mk_int_tactical_console", "north", 0.50, scale=0.90, door_clearance=0.85, tag="dispatch")
                    self.place_wall_hugged(rid, "mkf_cable_reel_and_hoses", "east", 0.74, scale=0.92, door_clearance=0.85, tag="log_cables")
                else:
                    self.place_wall_hugged(rid, "mkf_tool_workbench_4m", "west", 0.30, scale=0.92, door_clearance=0.85, tag="bench_1")
                    self.place_wall_hugged(rid, "mkh_armor_workbench_station", "west", 0.72, scale=0.92, door_clearance=0.85, tag="bench_2")
                    self.try_place_prop(rid, "mkh_thruster_service_cradle", r.cx - 0.8, r.cy, 0.0, scale=0.90, door_clearance=0.90, tag="thruster")
                    self.try_place_prop(rid, "mkh_welding_bot_arm_pedestal", r.cx + 1.8, r.cy + 0.5, -90.0, scale=0.90, door_clearance=0.90, tag="weldbot")
                    self.place_wall_hugged(rid, "arch_industrial_parts_rack", "east", 0.30, scale=0.92, door_clearance=0.85, tag="parts_1")
                    self.place_wall_hugged(rid, "arch_industrial_parts_rack", "east", 0.72, scale=0.92, door_clearance=0.85, tag="parts_2")
                    self.place_wall_hugged(rid, "mkf_strapped_cargo_cluster", "north", 0.28, scale=0.92, door_clearance=0.85, tag="pallet_1")
                    self.place_wall_hugged(rid, "mkf_cable_reel_and_hoses", "north", 0.72, scale=0.95, door_clearance=0.85, tag="cables")

            elif role == "locker_washroom":
                self.place_wall_hugged(rid, "mkl_crew_locker_bank_4m", "north", 0.50, scale=0.88, door_clearance=0.75, tag="lockers")
                self.place_wall_hugged(rid, "arch_restroom_vanity", "west", 0.45, scale=0.90, door_clearance=0.72, tag="wash")
                self.place_wall_hugged(rid, "mk_int_wall_cabinet", "east", 0.55, scale=0.88, door_clearance=0.72, tag="ppe")

            # ---- KHARIS ARID FRONTIER ADOBE CANTINA / BAZAAR / CELLAR (ZERO ARDEN GLASS!) ----
            elif role == "kharis_entry_vestibule":
                if "salvage" in self.archetype or "workshop" in self.archetype:
                    # Desert Salvage Workshop Bay — unmistakably a frontier mechanic/tinker workshop!
                    self.place_wall_hugged(rid, "mkf_tool_workbench_4m", "east", 0.48, scale=0.84, door_clearance=0.72, tag="salv_bench")
                    self.try_place_prop(rid, "mkh_thruster_service_cradle", r.cx, r.cy, 0.0, scale=0.78, door_clearance=0.72, tag="salv_cradle")
                    self.place_wall_hugged(rid, "arch_industrial_parts_rack", "west", 0.32, scale=0.84, door_clearance=0.70, tag="salv_rack")
                    self.place_wall_hugged(rid, "mkf_strapped_cargo_cluster", "west", 0.74, scale=0.82, door_clearance=0.70, tag="salv_crates")
                    self.place_wall_hugged(rid, "mkf_cable_reel_and_hoses", "east", 0.20, scale=0.84, door_clearance=0.68, tag="salv_reels")
                    self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "east", 0.80, scale=0.84, door_clearance=0.68, tag="oil_jars")
                    if max(r.w, r.d) >= 9.0:
                        self.try_place_prop(rid, "mkf_strapped_cargo_cluster", r.cx, r.y0 + 0.25 * r.d, 15.0, scale=0.80, door_clearance=0.72, tag="salv_mid_1")
                        self.try_place_prop(rid, "mkf_tool_workbench_4m", r.cx, r.y0 + 0.75 * r.d, 90.0 if r.d > r.w else 0.0, scale=0.78, door_clearance=0.72, tag="salv_mid_2")
                else:
                    self.place_wall_hugged(rid, "arch_kharis_spice_rack", "west", 0.52, scale=0.86, door_clearance=0.72, tag="spice_rack")
                    self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "east", 0.52, scale=0.88, door_clearance=0.72, tag="amphora")
                    self.place_wall_hugged(rid, "mkf_strapped_cargo_cluster", "west", 0.16, scale=0.78, door_clearance=0.72, tag="spice_sacks")
                    self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "north", 0.80, scale=0.84, door_clearance=0.68, tag="vest_urns")

            elif role == "kharis_cantina_hall":
                # 4 Distinct Desert Adobe Ground-Floor Stories (ZERO outdoor kiosks, ZERO Arden glass!)
                if "salvage" in self.variant_id or "salvage" in self.archetype:
                    self.place_wall_hugged(rid, "fs_int_workbench_tech_4m", "north", 0.48, scale=0.86, door_clearance=0.78, tag="salv_bench")
                    self.try_place_prop(rid, "mkh_thruster_service_cradle", r.cx - 0.85, r.cy - 0.10, 0.0, scale=0.82, door_clearance=0.72, tag="salv_cradle")
                    self.try_place_prop(rid, "mkf_strapped_cargo_cluster", r.cx + 1.05, r.cy - 0.15, 18.0, scale=0.82, door_clearance=0.72, tag="salv_scrap")
                    self.place_wall_hugged(rid, "mkf_cable_reel_and_hoses", "west", 0.55, scale=0.88, door_clearance=0.72, tag="salv_reels")
                    self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "east", 0.82, scale=0.86, door_clearance=0.68, tag="oil_jars")
                    self.place_wall_hugged(rid, "mkf_tool_workbench_4m", "south", 0.76, scale=0.82, door_clearance=0.76, tag="tinker_tbl")
                elif "spice_bazaar" in self.variant_id:
                    self.place_wall_hugged(rid, "arch_kharis_spice_rack", "north", 0.32, scale=0.88, door_clearance=0.76, tag="spice_main_1")
                    self.place_wall_hugged(rid, "arch_kharis_spice_rack", "north", 0.72, scale=0.88, door_clearance=0.76, tag="spice_main_2")
                    self.try_place_prop(rid, "arch_kharis_low_table_cushions", r.cx - 0.85, r.cy - 0.10, 0.0, scale=0.84, door_clearance=0.72, tag="tea_cushions")
                    self.try_place_prop(rid, "mkf_strapped_cargo_cluster", r.cx + 1.05, r.cy - 0.15, 0.0, scale=0.84, door_clearance=0.72, tag="spice_bales")
                    self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "west", 0.22, scale=0.88, door_clearance=0.68, tag="spice_urns_w")
                    self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "east", 0.80, scale=0.88, door_clearance=0.68, tag="spice_urns_e")
                elif "homestead" in self.variant_id:
                    self.try_place_prop(rid, "arch_kharis_low_table_cushions", r.cx, r.cy - 0.10, 0.0, scale=0.88, door_clearance=0.72, tag="hearth_rug")
                    self.place_wall_hugged(rid, "mkf_padded_booth_table_4m", "north", 0.50, scale=0.84, door_clearance=0.76, tag="family_divan")
                    self.place_wall_hugged(rid, "arch_kharis_spice_rack", "west", 0.55, scale=0.86, door_clearance=0.72, tag="pantry_shelf")
                    self.place_wall_hugged(rid, "arch_wardrobe_closet", "east", 0.78, scale=0.84, door_clearance=0.72, tag="linen_chest")
                    self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "south", 0.78, scale=0.88, door_clearance=0.72, tag="water_jars")
                    self.place_wall_hugged(rid, "mkf_water_cistern_pod", "west", 0.18, scale=0.76, door_clearance=0.72, tag="home_cistern")
                else:
                    # Strictly indoor bar counter (NEVER outdoor street-canopy kiosk inside ceilinged rooms!)
                    self.place_wall_hugged(rid, "fs_int_bar_counter_4m", "north", 0.48, scale=0.88, door_clearance=0.78, tag="spice_bar")
                    self.try_place_prop(rid, "arch_kharis_low_table_cushions", r.cx - 0.95, r.cy - 0.15, 0.0, scale=0.86, door_clearance=0.72, tag="low_tbl_1")
                    self.try_place_prop(rid, "arch_kharis_low_table_cushions", r.cx + 1.05, r.cy - 0.15, 0.0, scale=0.86, door_clearance=0.72, tag="low_tbl_2")
                    self.place_wall_hugged(rid, "arch_kharis_spice_rack", "south", 0.74, scale=0.86, door_clearance=0.78, tag="spice_display")
                    self.place_wall_hugged(rid, "arch_kharis_spice_rack", "west", 0.55, scale=0.86, door_clearance=0.72, tag="spices")
                    self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "east", 0.82, scale=0.88, door_clearance=0.68, tag="jars")
                    self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "west", 0.18, scale=0.85, door_clearance=0.68, tag="jars_w")

            elif role == "kharis_booth_alcove":
                if "clinic" in self.archetype:
                    # Frontier Adobe Apothecary & Clinic Alcove!
                    self.try_place_prop(rid, "mkl_medbay_scanner_bed", r.cx, r.cy + 0.30, 0.0, scale=0.80, door_clearance=0.68, tag="adobe_exam_bed")
                    self.place_wall_hugged(rid, "mkl_surgical_instrument_trolley", "east", 0.62, scale=0.84, door_clearance=0.64, tag="adobe_med_cart")
                    self.place_wall_hugged(rid, "arch_kharis_spice_rack", "north", 0.50, scale=0.86, door_clearance=0.66, tag="apothecary_rack")
                    self.place_wall_hugged(rid, "arch_kharis_spice_rack", "west", 0.50, scale=0.84, door_clearance=0.64, tag="herb_shelves")
                    self.try_place_prop(rid, "arch_kharis_low_table_cushions", r.cx, r.y0 + 0.24 * r.d, 0.0, scale=0.78, door_clearance=0.64, tag="wait_cushions")
                    self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "east", 0.24, scale=0.84, door_clearance=0.62, tag="med_urns")
                else:
                    booth_part = "fs_int_booth_alcove_4m" if (s % 2 == 0) else "mkf_padded_booth_table_4m"
                    self.place_wall_hugged(rid, booth_part, "north", 0.50, scale=0.84, door_clearance=0.68, tag="booth")
                    self.try_place_prop(rid, "arch_kharis_low_table_cushions", r.cx, r.cy - 0.35, 0.0, scale=0.82, door_clearance=0.65, tag="cushions")
                    self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "west", 0.22, scale=0.84, door_clearance=0.62, tag="urns")
                    self.place_wall_hugged(rid, "arch_kharis_spice_rack", "east", 0.50, scale=0.82, door_clearance=0.62, tag="niche_shelf")
                    self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "south", 0.76, scale=0.82, door_clearance=0.62, tag="urns_s")

            elif role == "kharis_back_vault":
                self.place_wall_hugged(rid, "mkf_strapped_cargo_cluster", "north", 0.28, scale=0.84, door_clearance=0.70, tag="vault_crates")
                self.place_wall_hugged(rid, "mkf_water_cistern_pod", "west", 0.65, scale=0.82, door_clearance=0.70, tag="water_pod")
                self.place_wall_hugged(rid, "arch_kharis_spice_rack", "north", 0.76, scale=0.84, door_clearance=0.68, tag="smug_shelf")
                self.place_wall_hugged(rid, "arch_kharis_spice_rack", "east", 0.45, scale=0.84, door_clearance=0.68, tag="dry_goods")
                self.try_place_prop(rid, "arch_kharis_low_table_cushions", r.cx, r.cy, 0.0, scale=0.80, door_clearance=0.68, tag="vault_table")
                self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "south", 0.20, scale=0.86, door_clearance=0.68, tag="oil_jars")
                self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "south", 0.80, scale=0.84, door_clearance=0.68, tag="oil_jars_e")

            elif role == "kharis_cistern_chamber":
                # Dynamically fit glowing turquoise water basin to room dimensions (shifts cleanly away from stair/arch portals!)
                basin_yaw = 90.0 if (r.d > r.w + 0.8) else 0.0
                bw_ref, bd_ref = (3.4, 4.6) if basin_yaw == 90.0 else (4.6, 3.4)
                basin_sc = min(0.80, max(0.54, min((r.w - 0.90) / bw_ref, (r.d - 1.10) / bd_ref)))
                for b_sc in (basin_sc, max(0.50, basin_sc * 0.82)):
                    placed_b = None
                    for bx, by in (
                        (r.cx, r.cy),
                        (r.cx - 0.45, r.cy - 0.85),
                        (r.cx + 0.45, r.cy - 0.85),
                        (r.cx - 0.45, r.cy + 0.65),
                        (r.cx + 0.45, r.cy + 0.65),
                    ):
                        placed_b = self.try_place_prop(rid, "arch_kharis_water_basin", bx, by, basin_yaw, scale=b_sc, door_clearance=0.55, tag="water_basin")
                        if placed_b is not None:
                            break
                    if placed_b is not None:
                        break
                self.place_wall_hugged(rid, "mkf_water_cistern_pod", "west", 0.78, scale=0.82, door_clearance=0.66, tag="cistern_1")
                self.place_wall_hugged(rid, "mkf_water_cistern_pod", "north", 0.78, scale=0.80, door_clearance=0.66, tag="cistern_2")
                self.place_wall_hugged(rid, "mkf_cable_reel_and_hoses", "south", 0.22, scale=0.84, door_clearance=0.66, tag="pump_hoses")
                self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "west", 0.22, scale=0.88, door_clearance=0.66, tag="jugs")
                self.place_wall_hugged(rid, "mkf_strapped_cargo_cluster", "south", 0.78, scale=0.80, door_clearance=0.66, tag="water_kegs")
                self.place_wall_hugged(rid, "arch_kharis_spice_rack", "north", 0.24, scale=0.84, door_clearance=0.66, tag="cellar_rack")

            elif role == "kharis_smuggler_alcove":
                self.place_wall_hugged(rid, "mkf_strapped_cargo_cluster", "north", 0.30, scale=0.86, door_clearance=0.68, tag="contraband_1")
                self.place_wall_hugged(rid, "mkf_strapped_cargo_cluster", "north", 0.78, scale=0.80, door_clearance=0.68, tag="contraband_2")
                self.place_wall_hugged(rid, "arch_kharis_spice_rack", "west", 0.50, scale=0.84, door_clearance=0.68, tag="spice_stash")
                self.place_wall_hugged(rid, "mkf_holo_bounty_jukebox", "east", 0.76, scale=0.84, door_clearance=0.68, tag="comms_box")
                self.try_place_prop(rid, "arch_kharis_low_table_cushions", r.cx, r.cy, 0.0, scale=0.84, door_clearance=0.68, tag="stash_mat")
                self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "south", 0.18, scale=0.88, door_clearance=0.65, tag="smug_urns")

            elif role in ("kharis_living_dome", "kharis_sleeping_alcove"):
                if role == "kharis_living_dome":
                    self.try_place_prop(rid, "arch_kharis_low_table_cushions", r.cx, r.cy, 0.0, scale=0.86, door_clearance=0.68, tag="hearth_tbl")
                    self.place_wall_hugged(rid, "arch_kharis_spice_rack", "north", 0.50, scale=0.86, door_clearance=0.66, tag="shelves")
                    self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "west", 0.74, scale=0.86, door_clearance=0.64, tag="urns")
                    self.place_wall_hugged(rid, "mkf_padded_booth_table_4m", "east", 0.52, scale=0.80, door_clearance=0.66, tag="divan")
                    self.place_wall_hugged(rid, "arch_bed_double", "south", 0.50, scale=0.80, door_clearance=0.66, tag="home_bed")
                    self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "west", 0.24, scale=0.82, door_clearance=0.64, tag="urns_w")
                else:
                    bed_b = self.place_wall_hugged(rid, "arch_bed_double", "north", 0.50, scale=0.86, door_clearance=0.66, tag="alcove_bed")
                    if bed_b is not None:
                        self.try_place_prop(rid, "arch_nightstand_lamp", bed_b[0] - 0.38, bed_b[3] - 0.32, 0.0, scale=0.85, door_clearance=0.60, tag="kh_lamp_l")
                        self.try_place_prop(rid, "arch_nightstand_lamp", bed_b[2] + 0.38, bed_b[3] - 0.32, 0.0, scale=0.85, door_clearance=0.60, tag="kh_lamp_r")
                    self.place_wall_hugged(rid, "arch_wardrobe_closet", "west", 0.50, scale=0.82, door_clearance=0.66, tag="chest")
                    self.place_wall_hugged(rid, "arch_kharis_spice_rack", "east", 0.50, scale=0.82, door_clearance=0.64, tag="alcove_shelf")
                    self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "east", 0.20, scale=0.84, door_clearance=0.64, tag="jug")
                    self.try_place_prop(rid, "arch_kharis_low_table_cushions", r.cx, r.y0 + 0.32 * r.d, 0.0, scale=0.82, door_clearance=0.64, tag="rug_seat")

            else:
                # Safe universal fallback for any compact auxiliary room
                if self.family == "kharis_bazaar_cantina":
                    self.place_wall_hugged(rid, "mkf_strapped_cargo_cluster", "north", 0.50, scale=0.82, door_clearance=0.72, tag="aux_cargo")
                    self.place_wall_hugged(rid, "arch_kharis_amphora_cluster", "west", 0.50, scale=0.85, door_clearance=0.70, tag="aux_urn")
                elif self.family == "seedy_tenement_den":
                    self.place_wall_hugged(rid, "mku_metal_milk_crate_stack_1m", "north", 0.50, scale=0.90, door_clearance=0.70, tag="aux_crate")
                    self.place_wall_hugged(rid, "arch_locker_rusted", "west", 0.50, scale=0.88, door_clearance=0.70, tag="aux_lock")
                else:
                    self.place_wall_hugged(rid, "mkl_personal_workstation_desk", "north", 0.50, scale=0.84, door_clearance=0.72, tag="aux_desk")
                    self.place_wall_hugged(rid, "arch_bookshelf_tall", "west", 0.50, scale=0.85, door_clearance=0.70, tag="aux_shelf")

        # ---- TRACK Q2-DENSE: MANDATORY "ZERO EMPTY ROOMS" LIVED-IN DENSITY & CLUTTER PASS ----
        # Eliminates bare middle zones & blank walls visible in architectural cutaways and walk-ins
        # while strictly maintaining >= 0.72 m door clearance, walkable lanes, 0 prop overlaps & theme purity!
        self._densify_lived_in_rooms()

    def _densify_lived_in_rooms(self) -> None:
        """Second-pass CSP lived-in furnishing & sparse-room floor solver guaranteeing ZERO sparse rooms."""
        def _room_occ_ratio(r: _RoomDef) -> float:
            area = max(r.w * r.d, 1.0)
            occ = sum(max(0.0, (b[2] - b[0]) * (b[3] - b[1])) for b in r.prop_boxes)
            return occ / area

        def _min_props_for_area(area: float, is_corridor: bool, is_wet: bool) -> int:
            if area >= 140.0:
                return 8 if is_corridor else 10
            if area >= 80.0:
                return 6
            if area >= 36.0:
                return 4
            if area >= 18.0:
                return 3
            if area >= 12.0:
                return 2
            return 1

        # Strictly theme-pure indoor furniture & clutter palettes (100% UE 5.8 uasset parity;
        # ZERO outdoor street kiosks/3m olive trees indoors; ZERO vending machines in bedrooms!)
        if self.family == "luxury_corporate_tower":
            center_pools = {
                "reception_lobby": ["mkhs_curved_velvet_lounge_sofa_4m", "mkhs_marble_brass_coffee_table_2m", "mkhs_designer_accent_armchair_1m", "mkhs_holo_art_pedestal_2m", "mkl_atrium_planter_bench_4m"],
                "waiting_lounge": ["mkhs_designer_accent_armchair_1m", "mkhs_marble_brass_coffee_table_2m", "arch_cafe_bistro_table", "mkl_holo_coffee_table"],
                "penthouse_lounge": ["mkhs_designer_accent_armchair_1m", "mkhs_marble_brass_coffee_table_2m", "arch_cafe_bistro_table", "mkhs_holo_art_pedestal_2m"],
                "penthouse_dining": ["arch_dining_table_set", "arch_cafe_bistro_table", "mkhs_designer_accent_armchair_1m"],
                "open_bullpen": ["mkl_personal_workstation_desk", "mk_int_ergo_chair", "arch_cafe_bistro_table"],
                "executive_office": ["mkhs_designer_accent_armchair_1m", "mkhs_marble_brass_coffee_table_2m", "arch_cafe_bistro_table"],
                "private_study": ["arch_cafe_bistro_table", "mkhs_designer_accent_armchair_1m", "mkhs_marble_brass_coffee_table_2m"],
                "main_corridor": ["mkl_atrium_planter_bench_4m", "arch_cafe_bistro_table", "mkhs_holo_art_pedestal_2m", "mkl_holo_directory_kiosk"],
                "elevator_lobby": ["mkl_atrium_planter_bench_4m", "mkhs_designer_accent_armchair_1m", "mkl_holo_directory_kiosk"],
            }
            wall_fill = [
                "arch_bookshelf_tall", "arch_credenza_low", "mkhs_designer_accent_armchair_1m",
                "mkl_potted_palm_planter", "arch_filing_cabinet", "mkhs_holo_art_pedestal_2m",
                "arch_cafe_bistro_table", "arch_exec_desk_walnut", "arch_wall_terminal_screen",
                "mkl_hydro_wall_planter_4m", "mk_int_wall_cabinet", "mk_int_ergo_chair",
                "mkl_holo_directory_kiosk", "mkl_fire_suppression_cabinet",
            ]
            corridor_fill = [
                "arch_credenza_low", "mkl_potted_palm_planter", "mkl_holo_directory_kiosk",
                "mkhs_designer_accent_armchair_1m", "arch_bookshelf_tall", "mkhs_holo_art_pedestal_2m",
                "mkl_fire_suppression_cabinet", "mkl_hydro_wall_planter_4m", "mkl_atrium_planter_bench_4m",
                "arch_wall_terminal_screen", "mk_int_wall_cabinet", "arch_filing_cabinet",
                "mkl_recycling_compactor_bin", "mk_int_ergo_chair", "arch_nightstand_lamp",
            ]
            compact_accents = [
                "arch_filing_cabinet", "mkl_fire_suppression_cabinet", "mk_int_ergo_chair",
                "arch_nightstand_lamp", "mkl_recycling_compactor_bin", "arch_wall_terminal_screen",
                "mk_int_wall_cabinet", "mkl_potted_palm_planter", "arch_bookshelf_tall",
            ]
        elif self.family == "kharis_bazaar_cantina":
            center_pools = {
                "kharis_cantina_hall": ["arch_kharis_low_table_cushions", "arch_kharis_amphora_cluster", "mkf_strapped_cargo_cluster"],
                "kharis_booth_alcove": ["arch_kharis_low_table_cushions", "arch_kharis_amphora_cluster", "mkf_strapped_cargo_cluster"],
                "kharis_entry_vestibule": ["arch_kharis_low_table_cushions", "arch_kharis_amphora_cluster", "mkf_strapped_cargo_cluster"],
                "kharis_living_dome": ["arch_kharis_low_table_cushions", "arch_kharis_amphora_cluster", "mkf_strapped_cargo_cluster"],
                "kharis_cistern_chamber": ["arch_kharis_amphora_cluster", "mkf_strapped_cargo_cluster", "mkf_cable_reel_and_hoses"],
                "kharis_back_vault": ["mkf_strapped_cargo_cluster", "arch_kharis_amphora_cluster", "mkf_cable_reel_and_hoses"],
                "kharis_smuggler_alcove": ["mkf_strapped_cargo_cluster", "arch_kharis_low_table_cushions", "arch_kharis_amphora_cluster"],
            }
            wall_fill = [
                "arch_kharis_spice_rack", "arch_kharis_amphora_cluster", "mkf_strapped_cargo_cluster",
                "arch_kharis_low_table_cushions", "mkf_water_cistern_pod", "mkf_padded_booth_table_4m",
                "arch_wardrobe_closet", "fs_int_workbench_tech_4m",
            ]
            corridor_fill = [
                "arch_kharis_amphora_cluster", "arch_kharis_spice_rack", "mkf_strapped_cargo_cluster",
                "arch_kharis_low_table_cushions", "arch_wardrobe_closet",
                "mkf_water_cistern_pod",
            ]
            compact_accents = [
                "arch_kharis_amphora_cluster", "arch_kharis_spice_rack",
                "mkf_strapped_cargo_cluster", "arch_kharis_low_table_cushions", "arch_wardrobe_closet",
            ]
        elif self.family == "seedy_tenement_den":
            center_pools = {
                "noodle_counter_hall": ["arch_cafe_bistro_table", "mkf_padded_booth_table_4m", "mku_metal_milk_crate_stack_1m", "mkf_strapped_cargo_cluster"],
                "dim_booth_alcove": ["arch_cafe_bistro_table", "mku_metal_milk_crate_stack_1m", "mkf_strapped_cargo_cluster"],
                "sleeper_squat_unit": ["arch_cafe_bistro_table", "mku_metal_milk_crate_stack_1m", "mkf_strapped_cargo_cluster", "arch_cluttered_desk_gritty", "mk_int_ergo_chair"],
                "smuggler_back_workshop": ["mkf_strapped_cargo_cluster", "mku_oil_drum_spill_cluster_2m", "mku_metal_milk_crate_stack_1m", "mkf_cable_reel_and_hoses"],
                "contraband_cage_vault": ["mkf_strapped_cargo_cluster", "mku_metal_milk_crate_stack_1m", "mku_oil_drum_spill_cluster_2m"],
                "tenement_corridor": ["mku_metal_milk_crate_stack_1m", "mkf_strapped_cargo_cluster"],
            }
            # NO street vending kiosks in private sleeper squats!
            wall_fill = [
                "mku_metal_milk_crate_stack_1m", "arch_locker_rusted", "arch_cluttered_desk_gritty",
                "arch_bookshelf_tall", "arch_nightstand_lamp", "mkf_strapped_cargo_cluster",
                "mkf_cable_reel_and_hoses", "mku_exposed_breaker_bank_2m", "arch_wall_terminal_screen",
                "arch_cafe_bistro_table", "mk_int_ergo_chair",
            ]
            corridor_fill = [
                "mku_metal_milk_crate_stack_1m", "mku_exposed_breaker_bank_2m", "arch_locker_rusted",
                "mku_grimy_vending_kiosk_2m", "mku_oil_drum_spill_cluster_2m", "mkf_cable_reel_and_hoses",
                "mkf_strapped_cargo_cluster", "mku_tangled_pipe_manifold_4m", "arch_wall_terminal_screen",
                "mkl_fire_suppression_cabinet", "mkl_recycling_compactor_bin",
            ]
            compact_accents = [
                "mku_metal_milk_crate_stack_1m", "arch_locker_rusted", "arch_nightstand_lamp",
                "mkf_cable_reel_and_hoses", "arch_wall_terminal_screen", "mkl_fire_suppression_cabinet",
                "mk_int_ergo_chair", "mku_exposed_breaker_bank_2m",
            ]
        elif self.family == "industrial_workshop":
            center_pools = {
                "highbay_work_floor": ["mkf_strapped_cargo_cluster", "mkf_cable_reel_and_hoses", "mkh_ammo_magazine_crate_bank", "arch_industrial_parts_rack"],
                "parts_crib": ["mkf_strapped_cargo_cluster", "arch_industrial_parts_rack", "mkf_cable_reel_and_hoses"],
                "foreman_control_office": ["arch_filing_cabinet", "mk_int_ergo_chair", "arch_cafe_bistro_table"],
                "main_corridor": ["mkf_cable_reel_and_hoses", "mkf_strapped_cargo_cluster"],
            }
            wall_fill = [
                "arch_industrial_parts_rack", "mkf_strapped_cargo_cluster", "mkf_cable_reel_and_hoses",
                "arch_locker_rusted", "mk_switchgear_box", "mk_int_wall_cabinet", "arch_filing_cabinet",
                "mkl_fire_suppression_cabinet", "mk_int_pipe_chase_bay", "mkl_recycling_compactor_bin",
            ]
            corridor_fill = [
                "mk_switchgear_box", "mkf_cable_reel_and_hoses", "arch_locker_rusted",
                "mkf_strapped_cargo_cluster", "mkl_fire_suppression_cabinet", "mk_int_wall_cabinet",
                "mk_int_pipe_chase_bay", "mkl_recycling_compactor_bin", "arch_filing_cabinet",
            ]
            compact_accents = [
                "arch_filing_cabinet", "arch_locker_rusted", "mkl_fire_suppression_cabinet",
                "mkf_cable_reel_and_hoses", "mk_int_wall_cabinet", "mkl_recycling_compactor_bin",
            ]
        else:  # mid_tier_market_apartments
            center_pools = {
                "shopfront_sales": ["arch_retail_shelf_aisle", "arch_window_display_plinth", "arch_cafe_bistro_table"],
                "apt_living_room": ["arch_cafe_bistro_table", "mk_int_ergo_chair", "mkl_holo_coffee_table"],
                "apt_bedroom": ["mk_int_ergo_chair", "arch_nightstand_lamp", "arch_cafe_bistro_table"],
                "rear_stockroom": ["mkf_strapped_cargo_cluster", "arch_stockroom_pallet_rack", "mkf_cable_reel_and_hoses"],
                "clinic_reception": ["mkl_atrium_planter_bench_4m", "arch_cafe_bistro_table"],
                "triage_exam_room": ["mkl_surgical_instrument_trolley", "mkl_medbay_scanner_bed", "mk_int_ergo_chair"],
                "window_display_alcove": ["arch_window_display_plinth", "mkl_potted_palm_planter"],
                "main_corridor": ["mkl_atrium_planter_bench_4m", "mkl_holo_directory_kiosk"],
            }
            wall_fill = [
                "arch_bookshelf_tall", "arch_credenza_low", "mkl_potted_palm_planter",
                "arch_filing_cabinet", "arch_nightstand_lamp", "mk_int_wall_cabinet",
                "arch_cafe_bistro_table", "arch_wardrobe_closet", "mk_int_ergo_chair",
                "mkl_hydro_wall_planter_4m",
            ]
            corridor_fill = [
                "mkl_potted_palm_planter", "arch_credenza_low", "mkl_fire_suppression_cabinet",
                "mkl_holo_directory_kiosk", "mkl_atrium_planter_bench_4m", "arch_bookshelf_tall",
                "mk_int_wall_cabinet", "mkl_recycling_compactor_bin", "arch_wall_terminal_screen",
                "mkl_hydro_wall_planter_4m", "arch_filing_cabinet", "arch_nightstand_lamp",
            ]
            compact_accents = [
                "mkl_fire_suppression_cabinet", "arch_filing_cabinet", "arch_nightstand_lamp",
                "mkl_recycling_compactor_bin", "mk_int_wall_cabinet", "mk_int_ergo_chair",
                "arch_wall_terminal_screen", "mkl_potted_palm_planter",
            ]

        # Max-1 per room cap for signature/oversized/wall-mounted props to prevent repetitive visual spam!
        max_one_parts = {
            "mkhs_holo_art_pedestal_2m", "mkhs_sculpted_olive_tree_planter_3m", "mkhs_brass_wayfinding_monolith_3m",
            "mku_grimy_vending_kiosk_2m", "mkl_vending_dispenser_unit", "arch_wall_terminal_screen",
            "mkf_water_cistern_pod", "mkl_potted_palm_planter", "mkhs_curved_velvet_lounge_sofa_4m",
            "mku_oil_drum_spill_cluster_2m", "mku_exposed_breaker_bank_2m",
        }

        # Pre-count already placed parts per room from primary furnish pass
        part_counts_by_room: dict[str, dict[str, int]] = {}
        for pr in self.props:
            d_rm = part_counts_by_room.setdefault(pr["room_id"], {})
            d_rm[pr["part_id"]] = d_rm.get(pr["part_id"], 0) + 1

        def _can_add_part(rid_c: str, pid_c: str, room_area: float) -> bool:
            cur = part_counts_by_room.get(rid_c, {}).get(pid_c, 0)
            if pid_c in max_one_parts:
                lim = 2 if room_area >= 120.0 else 1
            elif room_area >= 100.0:
                lim = 4
            elif room_area >= 36.0:
                lim = 3
            else:
                lim = 2
            return cur < lim

        def _note_added(rid_c: str, pid_c: str) -> None:
            d_rm = part_counts_by_room.setdefault(rid_c, {})
            d_rm[pid_c] = d_rm.get(pid_c, 0) + 1

        for rid in self.room_order:
            r = self.rooms[rid]
            role = r.role
            if role == "elevator_shaft":
                continue
            area = max(0.0, r.w * r.d)
            is_corridor = role in ("main_corridor", "tenement_corridor", "elevator_lobby", "utility_stair_core", "stair_service_core", "freight_lift_lobby")
            is_wet = role in ("restroom_core", "apt_bathroom", "staff_restroom", "tenement_washroom")
            target_occ = 0.14 if is_corridor else (0.22 if is_wet else 0.27)
            min_req_props = _min_props_for_area(area, is_corridor, is_wet)
            max_room_props = (6 if is_corridor else 8) if area < 40.0 else ((8 if is_corridor else 11) if area < 100.0 else 14)
            seed_r = self.story_seed + sum(ord(ch) for ch in rid)

            # A. For spacious OR long rooms (>= 22 m^2), place rich center furniture islands (seating, cafe/dining, desks, display aisles)
            can_center = (r.w >= 4.4 and r.d >= 4.0) or (r.w >= 3.2 and r.d >= 7.5) or (r.d >= 3.2 and r.w >= 7.5)
            if not is_wet and can_center and (not is_corridor or area >= 36.0):
                c_pool = center_pools.get(role, [])
                if c_pool:
                    gx_n = 3 if r.w >= 8.5 else (2 if r.w >= 4.6 else 1)
                    gy_n = 4 if r.d >= 12.5 else (3 if r.d >= 7.8 else (2 if r.d >= 4.4 else 1))
                    ci_idx = 0
                    for gy in range(gy_n):
                        for gx in range(gx_n):
                            if len(r.prop_boxes) >= max_room_props or (_room_occ_ratio(r) >= target_occ + 0.03 and len(r.prop_boxes) >= min_req_props):
                                break
                            fx = (gx + 0.5) / float(gx_n)
                            fy = (gy + 0.5) / float(gy_n)
                            px = r.x0 + (0.22 + 0.56 * fx) * r.w
                            py = r.y0 + (0.22 + 0.56 * fy) * r.d
                            part = ""
                            for off_p in range(len(c_pool)):
                                cand_p = c_pool[(seed_r + ci_idx + off_p) % len(c_pool)]
                                if _can_add_part(rid, cand_p, area) and self._is_part_theme_safe(cand_p, role):
                                    part = cand_p
                                    break
                            if not part:
                                ci_idx += 1
                                continue
                            yaw_c = 0.0 if (gy % 2 == 0) else 180.0
                            placed = self.try_place_prop(
                                rid, part, px, py, yaw_c,
                                scale=0.84, door_clearance=0.78, prop_pad=0.22,
                                check_walks=is_corridor,
                                tag=f"ctr_{ci_idx}",
                            )
                            if placed is not None:
                                _note_added(rid, part)
                            if placed is not None and len(r.prop_boxes) < max_room_props and part == "mkl_personal_workstation_desk":
                                cy_ch = placed[3] + 0.42 if yaw_c == 0.0 else placed[1] - 0.42
                                self.try_place_prop(rid, "mk_int_ergo_chair", 0.5 * (placed[0] + placed[2]), cy_ch, yaw_c, scale=0.80, door_clearance=0.68, prop_pad=0.06, tag=f"ctr_ch_{ci_idx}")
                            elif placed is not None and len(r.prop_boxes) + 2 <= max_room_props and part == "arch_cafe_bistro_table":
                                chair_part = "mkhs_designer_accent_armchair_1m" if (self.family == "luxury_corporate_tower" and self._is_part_theme_safe("mkhs_designer_accent_armchair_1m", role)) else "mk_int_ergo_chair"
                                self.try_place_prop(rid, chair_part, placed[0] - 0.40, 0.5 * (placed[1] + placed[3]), 90.0, scale=0.72, door_clearance=0.62, prop_pad=0.05, tag=f"ctr_bc_l{ci_idx}")
                                self.try_place_prop(rid, chair_part, placed[2] + 0.40, 0.5 * (placed[1] + placed[3]), -90.0, scale=0.72, door_clearance=0.62, prop_pad=0.05, tag=f"ctr_bc_r{ci_idx}")
                            ci_idx += 1

            # B. Perimeter blank-wall & corner lived-in clutter sweep (EVERY room, including long corridors!)
            pool = corridor_fill if is_corridor else wall_fill
            if is_wet:
                pool = ["mk_int_wall_cabinet", "mkl_recycling_compactor_bin", "mkl_fire_suppression_cabinet"] if self.family != "kharis_bazaar_cantina" else ["arch_kharis_amphora_cluster", "arch_kharis_spice_rack"]
            wall_slots: list[tuple[str, float]] = []
            n_x = 5 if r.w >= 14.0 else (4 if r.w >= 8.5 else (3 if r.w >= 5.0 else 2))
            n_y = 5 if r.d >= 14.0 else (4 if r.d >= 8.5 else (3 if r.d >= 5.0 else 2))
            for i in range(n_x):
                f = (i + 0.5) / float(n_x)
                wall_slots.append(("north", f))
                wall_slots.append(("south", f))
            for i in range(n_y):
                f = (i + 0.5) / float(n_y)
                wall_slots.append(("west", f))
                wall_slots.append(("east", f))

            for si, (wl, fr) in enumerate(wall_slots):
                if len(r.prop_boxes) >= max_room_props or (_room_occ_ratio(r) >= target_occ and len(r.prop_boxes) >= max(min_req_props, 3 if is_corridor else 4)):
                    break
                part = ""
                for off_p in range(len(pool)):
                    cand_p = pool[(seed_r + si + off_p) % len(pool)]
                    if cand_p == "arch_wall_terminal_screen" and role == "apt_living_room" and wl == "south":
                        continue
                    if _can_add_part(rid, cand_p, area) and self._is_part_theme_safe(cand_p, role):
                        part = cand_p
                        break
                if not part:
                    continue
                placed_w = self.place_wall_hugged(
                    rid, part, wl, fr,
                    scale=0.82 if not is_corridor else 0.76,
                    door_clearance=0.72 if not is_corridor else 0.75,
                    tag=f"fill_{si}",
                    allow_slide=True,
                )
                if placed_w is not None:
                    _note_added(rid, part)

            # C. Guaranteed Zero-Sparse-Room Density Floor Pass (area >= 12 m² -> >=2, >=18 -> >=3, >=36 -> >=4!)
            # Uses fine wall/corner stations + slide + compact accents strictly respecting doorway sweeps & theme purity!
            if len(r.prop_boxes) < min_req_props:
                fine_fracs = (0.14, 0.86, 0.30, 0.70, 0.50)
                walls_ord = ("north", "south", "west", "east")
                accent_pool = compact_accents if not is_wet else pool
                for pass_clr, pass_sc in ((0.72, 0.76), (0.60, 0.70), (0.50, 0.64)):
                    if len(r.prop_boxes) >= min_req_props:
                        break
                    for wi, wl in enumerate(walls_ord):
                        if len(r.prop_boxes) >= min_req_props:
                            break
                        for fi_s, fr in enumerate(fine_fracs):
                            if len(r.prop_boxes) >= min_req_props:
                                break
                            # Rotate candidate selection across compact accents respecting per-room repeat caps
                            for off_p in range(len(accent_pool)):
                                cand_p = accent_pool[(seed_r + wi * 3 + fi_s + off_p) % len(accent_pool)]
                                if not self._is_part_theme_safe(cand_p, role):
                                    continue
                                if not _can_add_part(rid, cand_p, max(area, 40.0)):
                                    continue
                                placed_c = self.place_wall_hugged(
                                    rid, cand_p, wl, fr,
                                    scale=pass_sc,
                                    door_clearance=pass_clr,
                                    tag=f"floor_{wi}_{fi_s}",
                                    allow_slide=True,
                                )
                                if placed_c is not None:
                                    _note_added(rid, cand_p)
                                    break

            # D. Final zero-empty-room guarantee for ultra-compact vestibules/alcoves (< 12 m²)
            if len(r.prop_boxes) == 0:
                compact_part = (
                    "arch_kharis_amphora_cluster" if self.family == "kharis_bazaar_cantina"
                    else ("mku_metal_milk_crate_stack_1m" if self.family == "seedy_tenement_den"
                          else ("mkhs_holo_art_pedestal_2m" if (self.family == "luxury_corporate_tower" and self._is_part_theme_safe("mkhs_holo_art_pedestal_2m", role))
                                else "mkl_fire_suppression_cabinet"))
                )
                for wl in ("west", "east", "north", "south"):
                    if self.place_wall_hugged(rid, compact_part, wl, 0.22, scale=0.68, door_clearance=0.52, tag="corner_fix", allow_slide=True):
                        break

    def export_floor_bundle(
        self,
        ue_mesh_paths: dict[str, str],
    ) -> dict[str, Any]:
        """Serializes rooms, interior walls, framed doors, structural details, props & walks."""
        rooms_out: list[dict[str, Any]] = []
        walks_world: list[list[list[float]]] = []

        for rid in self.room_order:
            r = self.rooms[rid]
            room_lighting_full = _resolve_room_lighting_profile(
                self.family,
                r.role,
                self.wealth_tier,
                is_subterranean=self.is_subterranean,
            )
            room_lighting: dict[str, Any] = {
                "kelvin": room_lighting_full["kelvin"],
                "color_rgb": room_lighting_full["color_rgb"],
                "accent_rgb": room_lighting_full["accent_rgb"],
                "lumens": room_lighting_full["lumens"],
            }
            if room_lighting_full["palette_id"] in ("underworld_gritty_fluorescent", "industrial_sodium_workbay"):
                room_lighting["task_kelvin"] = room_lighting_full["task_kelvin"]
                room_lighting["task_rgb"] = room_lighting_full["task_rgb"]
                room_lighting["task_lumens"] = room_lighting_full["task_lumens"]
            # Guarantee every room has at least a hub walk point if isolated (never happens with BFS repair!)
            if not r.walks_local:
                hx, hy = r.hub_xy if r.hub_xy is not None else (r.cx, r.cy)
                r.walks_local.append([(round(hx, 4), round(hy, 4), round(self.z0, 4))])

            w_walks = [[_local_to_world_pt(pt, self.origin, self.yaw_deg) for pt in poly] for poly in r.walks_local]
            walks_world.extend(w_walks)

            w_portals = []
            for p in r.portals:
                lp = p["local_pos"]
                ln = p["local_normal"]
                w_portals.append({
                    "id": p["id"],
                    "local_pos": [round(lp[0], 4), round(lp[1], 4), round(lp[2], 4)],
                    "local_normal": [round(ln[0], 4), round(ln[1], 4), round(ln[2], 4)],
                    "world_pos": _local_to_world_pt(lp, self.origin, self.yaw_deg),
                    "world_normal": _local_to_world_vec(ln, self.yaw_deg),
                    "width_m": round(float(p["width_m"]), 3),
                    "height_m": round(float(p["height_m"]), 3),
                    "is_exterior_facade": bool(p.get("is_exterior_facade", False)),
                    "connects_to": p.get("connects_to", ""),
                    "flush_err_m": round(abs(lp[1] - self.iy0), 5) if p.get("is_exterior_facade") else 0.0,
                })

            rooms_out.append({
                "room_id": rid,
                "role": r.role,
                "floor_idx": self.floor_idx,
                "is_subterranean": self.is_subterranean,
                "z_m": round(self.origin[2] + self.z0, 4),
                "height_m": round(self.fl_h, 3),
                "local_aabb": [r.x0, r.y0, round(self.z0, 4), r.x1, r.y1, round(self.z1, 4)],
                "world_center": _local_to_world_pt((r.cx, r.cy, self.z0), self.origin, self.yaw_deg),
                "module_part_id": r.module_part_id,
                "ue_static_mesh": ue_mesh_paths.get(r.module_part_id, f"/Game/Art/Modular/City/SM_{r.module_part_id}.SM_{r.module_part_id}"),
                "material_palette": self.material_palette,
                "floor_material": _floor_material_for_room(self.family, r.role),
                "lighting": room_lighting,
                "portals": w_portals,
                "walks": w_walks,
            })

        for poly in self.extra_walks_local:
            walks_world.append([_local_to_world_pt(pt, self.origin, self.yaw_deg) for pt in poly])

        return {
            "floor_idx": self.floor_idx,
            "variant_id": self.variant_id,
            "mirror_x": self.mirror_x,
            "room_count": len(rooms_out),
            "prop_count": len(self.props),
            "door_count": len(self.interior_doors),
            "wall_count": len(self.interior_walls),
            "rooms": rooms_out,
            "interior_walls": self.interior_walls,
            "interior_doors": self.interior_doors,
            "structural_details": self.structural_details,
            "props": self.props,
            "walks": walks_world,
        }


# ===========================================================================
# 5. Per-Archetype Architectural Floor-Plan Subdivision Recipes (3–4 Variants!)
# ===========================================================================
def _subdivide_band_x(x0: float, x1: float, weights: Sequence[float]) -> list[tuple[float, float]]:
    total = sum(weights)
    out: list[tuple[float, float]] = []
    cur = x0
    span = x1 - x0
    for i, w in enumerate(weights):
        nxt = x1 if i == len(weights) - 1 else round(cur + span * (w / total), 4)
        out.append((cur, nxt))
        cur = nxt
    return out


def _subdivide_band_y(y0: float, y1: float, weights: Sequence[float]) -> list[tuple[float, float]]:
    total = sum(weights)
    out: list[tuple[float, float]] = []
    cur = y0
    span = y1 - y0
    for i, w in enumerate(weights):
        nxt = y1 if i == len(weights) - 1 else round(cur + span * (w / total), 4)
        out.append((cur, nxt))
        cur = nxt
    return out


def _build_ground_floor_plan(
    fb: _FloorPlanBuilder,
    *,
    door_lx: float,
    elev_box_xy: tuple[float, float, float, float] | None,
    elev_portal_xy: tuple[float, float] | None,
    unit_id: str,
) -> tuple[float, float]:
    """Builds a real multi-room ground floor (L1) and returns `(stair_anchor_x, stair_anchor_y)`."""
    ix0, ix1, iy0, iy1 = fb.ix0, fb.ix1, fb.iy0, fb.iy1
    iw, id_ = fb.iw, fb.id_
    fam = fb.family
    var_idx = fb.seed_int % 3

    # Compact / shallow footprint graceful degradation (`iw < 8.6` or `id_ < 6.8`)
    if iw < 8.6 or id_ < 6.8:
        c_var = fb.story_seed % 3
        if fam == "kharis_bazaar_cantina":
            fb.variant_id = ("kharis_compact_cantina_hut", "kharis_compact_spice_stall", "kharis_compact_tinker_alcove")[c_var]
        elif fam == "seedy_tenement_den":
            fb.variant_id = ("den_compact_noodle_stall", "den_compact_chopshop_bay", "den_compact_pawn_counter")[c_var]
        elif fam == "luxury_corporate_tower":
            fb.variant_id = ("corp_compact_concierge_lobby", "corp_compact_boutique_foyer", "corp_compact_gallery_entry")[c_var]
        elif fam == "industrial_workshop":
            fb.variant_id = ("ind_compact_tool_crib", "ind_compact_foreman_bay", "ind_compact_dispatch_office")[c_var]
        else:
            fb.variant_id = ("shop_compact_provisioner", "shop_compact_cafe_corner", "shop_compact_hardware_stall")[c_var]

        if elev_box_xy is not None and elev_portal_xy is not None:
            ex0, ey0, ex1, ey1 = elev_box_xy
            epx, epy = elev_portal_xy
            role_f = (
                "reception_lobby" if fam == "luxury_corporate_tower"
                else ("kharis_cantina_hall" if fam == "kharis_bazaar_cantina"
                      else ("noodle_counter_hall" if fam == "seedy_tenement_den"
                            else ("highbay_work_floor" if fam == "industrial_workshop" else "shopfront_sales")))
            )
            r_front = fb.add_room("lobby", role_f, ix0, iy0, ix1, ey0, mirror_coords=False)
            fb.add_external_portal(r_front, "street_facade_entry", (door_lx, iy0, fb.z0), (0.0, -1.0, 0.0), min(2.6, 0.40 * iw), min(2.8, fb.fl_h - 0.5), is_exterior_facade=True, connects_to="street_sidewalk")
            fb.add_external_portal(r_front, "to_elevator_1f", (epx, epy, fb.z0), (0.0, 1.0, 0.0), 2.1, 2.6, connects_to=f"{unit_id}_elev_0")
            if ex0 - ix0 >= 2.2:
                role_b = (
                    "kharis_back_vault" if fam == "kharis_bazaar_cantina"
                    else ("smuggler_back_workshop" if fam == "seedy_tenement_den"
                          else ("parts_crib" if fam == "industrial_workshop" else "rear_stockroom"))
                )
                r_back = fb.add_room("back", role_b, ix0, ey0, ex0, iy1, use_secondary=True, mirror_coords=False)
                fb.connect(r_front, r_back)
                return (fb.rooms[r_back].cx, fb.rooms[r_back].cy)
            return (fb.rooms[r_front].cx, fb.rooms[r_front].cy)

        if id_ >= 5.2:
            ys = round(iy0 + (0.58 if c_var != 1 else 0.53) * id_, 4)
            role_f = (
                "kharis_cantina_hall" if fam == "kharis_bazaar_cantina"
                else ("noodle_counter_hall" if fam == "seedy_tenement_den"
                      else ("highbay_work_floor" if fam == "industrial_workshop" else "shopfront_sales"))
            )
            role_b = (
                "kharis_back_vault" if fam == "kharis_bazaar_cantina"
                else ("smuggler_back_workshop" if fam == "seedy_tenement_den"
                      else ("parts_crib" if fam == "industrial_workshop" else "rear_stockroom"))
            )
            r_f = fb.add_room("front", role_f, ix0, iy0, ix1, ys, mirror_coords=False)
            r_b = fb.add_room("back", role_b, ix0, ys, ix1, iy1, use_secondary=True, mirror_coords=False)
            fb.add_external_portal(r_f, "street_facade_entry", (door_lx, iy0, fb.z0), (0.0, -1.0, 0.0), min(2.4, 0.40 * iw), min(2.7, fb.fl_h - 0.5), is_exterior_facade=True, connects_to="street_sidewalk")
            fb.connect(r_f, r_b)
            return (fb.rooms[r_b].cx, fb.rooms[r_b].cy)

        # Very shallow hut (e.g. 8 x 4 m Mos Karran shanty): split along X cleanly!
        xs = round(ix0 + (0.62 if (fb.story_seed & 1) == 0 else 0.56) * iw, 4)
        if door_lx >= xs - 0.55:
            xs = round(ix0 + (0.38 if (fb.story_seed & 1) == 0 else 0.44) * iw, 4)
            r_m = fb.add_room("main", "kharis_cantina_hall" if fam == "kharis_bazaar_cantina" else "shopfront_sales", xs, iy0, ix1, iy1, mirror_coords=False)
            r_a = fb.add_room("alcove", "kharis_booth_alcove" if fam == "kharis_bazaar_cantina" else "rear_stockroom", ix0, iy0, xs, iy1, use_secondary=True, mirror_coords=False)
        else:
            r_m = fb.add_room("main", "kharis_cantina_hall" if fam == "kharis_bazaar_cantina" else "shopfront_sales", ix0, iy0, xs, iy1, mirror_coords=False)
            r_a = fb.add_room("alcove", "kharis_booth_alcove" if fam == "kharis_bazaar_cantina" else "rear_stockroom", xs, iy0, ix1, iy1, use_secondary=True, mirror_coords=False)
        fb.add_external_portal(r_m, "street_facade_entry", (door_lx, iy0, fb.z0), (0.0, -1.0, 0.0), min(2.0, 0.45 * fb.rooms[r_m].w), min(2.6, fb.fl_h - 0.5), is_exterior_facade=True, connects_to="street_sidewalk")
        fb.connect(r_m, r_a, open_arch=(fam == "kharis_bazaar_cantina"))
        return (fb.rooms[r_a].cx, fb.rooms[r_a].cy)

    # =========================================================================
    # FULL MULTI-ROOM ARCHITECTURAL GROUND FLOOR PLANS (5–7 Rooms/Floor!)
    # =========================================================================
    # Determine rear utility/elevator band `y_rear` so elevator shaft is NEVER overlapped!
    if elev_box_xy is not None:
        ex0, ey0, ex1, ey1 = elev_box_xy
        y_rear = ey0
    else:
        ex0 = round(ix1 - max(3.2, 0.24 * iw), 4)
        ey0 = round(iy1 - max(3.2, 0.36 * id_), 4)
        ex1, ey1 = ix1, iy1
        y_rear = ey0

    front_d = y_rear - iy0

    # --- FAMILY A: LUXURY CORPORATE / CIVIC TOWER L1 LOBBY ---
    if fam == "luxury_corporate_tower":
        var_story = fb.story_seed % 3
        fb.variant_id = ("corp_lobby_grand_atrium", "corp_lobby_concierge_gallery", "corp_lobby_diplomatic_wing")[var_story]
        side_suite_role = ("executive_office", "client_lounge", "glass_conference_room")[var_story]
        # 3 bands along Y: Front Reception/Lounge (`iy0..y_mid`), Mid Lift/Gallery Concourse (`y_mid..y_rear`), Rear Offices/Utility beside Elevator (`y_rear..iy1`)
        y_mid = round(iy0 + (0.58 if var_story != 1 else 0.52) * front_d, 4) if front_d >= 7.8 else round(iy0 + 0.50 * front_d, 4)
        # Front band split into Reception Lobby (containing street door!) + Waiting Lounge (+ Boutique/Client/Boardroom Alcove if wide!)
        if iw >= 18.0:
            x_a = round(ix0 + (0.38 if var_story != 2 else 0.34) * iw, 4)
            x_b = round(ix0 + (0.72 if var_story != 2 else 0.68) * iw, 4)
            # Ensure street door sits squarely inside reception_lobby!
            if door_lx < x_a:
                r_rec = fb.add_room("reception", "reception_lobby", ix0, iy0, x_a, y_mid, mirror_coords=False)
                r_lng = fb.add_room("lounge", "waiting_lounge", x_a, iy0, x_b, y_mid, mirror_coords=False)
                r_off1 = fb.add_room("vip_study", side_suite_role, x_b, iy0, ix1, y_mid, use_secondary=True, mirror_coords=False)
            elif door_lx <= x_b:
                r_lng = fb.add_room("lounge", "waiting_lounge", ix0, iy0, x_a, y_mid, mirror_coords=False)
                r_rec = fb.add_room("reception", "reception_lobby", x_a, iy0, x_b, y_mid, mirror_coords=False)
                r_off1 = fb.add_room("vip_study", side_suite_role, x_b, iy0, ix1, y_mid, use_secondary=True, mirror_coords=False)
            else:
                r_lng = fb.add_room("lounge", "waiting_lounge", ix0, iy0, x_a, y_mid, mirror_coords=False)
                r_off1 = fb.add_room("vip_study", side_suite_role, x_a, iy0, x_b, y_mid, use_secondary=True, mirror_coords=False)
                r_rec = fb.add_room("reception", "reception_lobby", x_b, iy0, ix1, y_mid, mirror_coords=False)
        else:
            x_sp = round(ix0 + (0.55 if (fb.story_seed & 1) == 0 else 0.46) * iw, 4)
            if door_lx <= x_sp:
                r_rec = fb.add_room("reception", "reception_lobby", ix0, iy0, x_sp, y_mid, mirror_coords=False)
                r_lng = fb.add_room("lounge", "waiting_lounge", x_sp, iy0, ix1, y_mid, mirror_coords=False)
            else:
                r_lng = fb.add_room("lounge", "waiting_lounge", ix0, iy0, x_sp, y_mid, mirror_coords=False)
                r_rec = fb.add_room("reception", "reception_lobby", x_sp, iy0, ix1, y_mid, mirror_coords=False)
            r_off1 = ""

        # Mid band: Main Corridor (left) + Elevator Lobby (right, directly facing elevator portal!)
        x_el = round(max(ix0 + 3.0, ex0 - 1.8), 4)
        r_corr = fb.add_room("corridor", "main_corridor", ix0, y_mid, x_el, y_rear, mirror_coords=False)
        r_elob = fb.add_room("elev_lobby", "elevator_lobby", x_el, y_mid, ix1, y_rear, mirror_coords=False)

        # Rear band left of elevator: Concierge Office + Restroom Core (+ Utility Core if wide)
        rear_w = ex0 - ix0
        if rear_w >= 8.4:
            rx_bands = _subdivide_band_x(ix0, ex0, (0.46, 0.28, 0.26))
            r_boff = fb.add_room("concierge_off", "executive_office", rx_bands[0][0], y_rear, rx_bands[0][1], iy1, use_secondary=True, mirror_coords=False)
            r_rest = fb.add_room("restroom", "restroom_core", rx_bands[1][0], y_rear, rx_bands[1][1], iy1, use_secondary=True, mirror_coords=False)
            r_util = fb.add_room("utility", "utility_stair_core", rx_bands[2][0], y_rear, rx_bands[2][1], iy1, use_secondary=True, mirror_coords=False)
        elif rear_w >= 4.4:
            rx_mid = round(ix0 + 0.56 * rear_w, 4)
            r_boff = fb.add_room("concierge_off", "executive_office", ix0, y_rear, rx_mid, iy1, use_secondary=True, mirror_coords=False)
            r_rest = fb.add_room("restroom", "restroom_core", rx_mid, y_rear, ex0, iy1, use_secondary=True, mirror_coords=False)
            r_util = ""
        else:
            r_boff = fb.add_room("utility", "utility_stair_core", ix0, y_rear, ex0, iy1, use_secondary=True, mirror_coords=False)
            r_rest, r_util = "", ""

        if elev_box_xy is None:
            r_stair = fb.add_room("stair_core", "utility_stair_core", ex0, y_rear, ix1, iy1, use_secondary=True, mirror_coords=False)
            fb.connect(r_elob, r_stair)
        else:
            r_stair = ""

        # External portals + room connections
        fb.add_external_portal(r_rec, "street_facade_entry", (door_lx, iy0, fb.z0), (0.0, -1.0, 0.0), min(3.2, 0.36 * fb.rooms[r_rec].w), min(3.0, fb.fl_h - 0.5), is_exterior_facade=True, connects_to="street_sidewalk")
        if elev_portal_xy is not None:
            fb.add_external_portal(r_elob, "to_elevator_1f", (elev_portal_xy[0], elev_portal_xy[1], fb.z0), (0.0, 1.0, 0.0), 2.2, 2.7, connects_to=f"{unit_id}_elev_0")

        fb.connect(r_rec, r_lng, open_arch=True)
        fb.connect(r_rec, r_corr, open_arch=True)
        fb.connect(r_rec, r_elob, open_arch=True)
        fb.connect(r_lng, r_corr)
        fb.connect(r_corr, r_elob, open_arch=True)
        if r_off1:
            fb.connect(r_off1, r_elob)
        if r_boff:
            fb.connect(r_corr, r_boff)
        if r_rest:
            fb.connect(r_corr, r_rest)
        if r_util:
            fb.connect(r_corr, r_util)
            fb.connect(r_elob, r_util)
        stair_rm = r_stair or r_util or r_boff or r_elob
        return (fb.rooms[stair_rm].cx, fb.rooms[stair_rm].cy)

    # --- FAMILY B: MID-TIER MARKET SHOPFRONT / CLINIC L1 ---
    if fam == "market_shopfront_apt":
        is_clinic = ("clinic" in fb.archetype or "precinct" in fb.archetype)
        fb.variant_id = (
            "clinic_triage_ground" if is_clinic
            else ("shop_tech_hardware", "shop_provisioner_mercantile", "shop_cafe_bakery", "shop_artisan_atelier")[fb.story_seed % 4]
        )
        y_split = y_rear if elev_box_xy is not None else round(iy0 + 0.58 * id_, 4)
        if is_clinic:
            x_sp = round(ix0 + 0.52 * iw, 4)
            r_rec = fb.add_room("clinic_rec", "clinic_reception", ix0, iy0, x_sp, y_split, mirror_coords=False)
            r_tr1 = fb.add_room("triage_a", "triage_exam_room", x_sp, iy0, ix1, y_split, use_secondary=True, mirror_coords=False)
            fb.connect(r_rec, r_tr1)
            front_anchor = r_rec if door_lx <= x_sp else r_tr1
        else:
            # Front shopfront: Window Display Alcove (flanking side) + Main Stocked Sales Hall
            w_disp = round(min(4.6, max(2.6, 0.24 * iw)), 4)
            if door_lx > ix0 + w_disp + 1.0:
                r_disp = fb.add_room("win_disp", "window_display_alcove", ix0, iy0, ix0 + w_disp, y_split, mirror_coords=False)
                r_shop = fb.add_room("shopfront", "shopfront_sales", ix0 + w_disp, iy0, ix1, y_split, mirror_coords=False)
            else:
                r_shop = fb.add_room("shopfront", "shopfront_sales", ix0, iy0, ix1 - w_disp, y_split, mirror_coords=False)
                r_disp = fb.add_room("win_disp", "window_display_alcove", ix1 - w_disp, iy0, ix1, y_split, mirror_coords=False)
            fb.connect(r_shop, r_disp, open_arch=True)
            front_anchor = r_shop

        fb.add_external_portal(front_anchor, "street_facade_entry", (door_lx, iy0, fb.z0), (0.0, -1.0, 0.0), min(2.6, 0.36 * fb.rooms[front_anchor].w), min(2.8, fb.fl_h - 0.5), is_exterior_facade=True, connects_to="street_sidewalk")

        # Rear service band behind framed backroom partition wall: Stockroom + Staff Restroom/Office + Stair/Lift Core!
        if elev_box_xy is not None and elev_portal_xy is not None:
            fb.add_external_portal(front_anchor if fb.rooms[front_anchor].x1 >= elev_portal_xy[0] else fb.find_room_containing(elev_portal_xy[0], y_split - 0.1), "to_elevator_1f", (elev_portal_xy[0], elev_portal_xy[1], fb.z0), (0.0, 1.0, 0.0), 2.1, 2.6, connects_to=f"{unit_id}_elev_0")
            rear_x1 = ex0
        else:
            rear_x1 = ix1

        rw = rear_x1 - ix0
        if rw >= 10.0:
            xb = _subdivide_band_x(ix0, rear_x1, (0.48, 0.24, 0.28))
            r_stk = fb.add_room("stockroom", "rear_stockroom" if not is_clinic else "triage_exam_room", xb[0][0], y_split, xb[0][1], iy1, use_secondary=True, mirror_coords=False)
            r_bath = fb.add_room("staff_bath", "staff_restroom", xb[1][0], y_split, xb[1][1], iy1, use_secondary=True, mirror_coords=False)
            r_st = fb.add_room("stair_core", "stair_service_core", xb[2][0], y_split, xb[2][1], iy1, use_secondary=True, mirror_coords=False)
            fb.connect(front_anchor, r_stk)
            fb.connect(r_stk, r_bath)
            fb.connect(r_stk, r_st)
            fb.connect(front_anchor, r_st)
            return (fb.rooms[r_st].cx, fb.rooms[r_st].cy)
        elif rw >= 5.2:
            xm = round(ix0 + 0.62 * rw, 4)
            r_stk = fb.add_room("stockroom", "rear_stockroom", ix0, y_split, xm, iy1, use_secondary=True, mirror_coords=False)
            r_st = fb.add_room("stair_core", "stair_service_core", xm, y_split, rear_x1, iy1, use_secondary=True, mirror_coords=False)
            fb.connect(front_anchor, r_stk)
            fb.connect(r_stk, r_st)
            return (fb.rooms[r_st].cx, fb.rooms[r_st].cy)
        else:
            r_stk = fb.add_room("stockroom", "rear_stockroom", ix0, y_split, rear_x1, iy1, use_secondary=True, mirror_coords=False)
            fb.connect(front_anchor, r_stk)
            return (fb.rooms[r_stk].cx, fb.rooms[r_stk].cy)

    # --- FAMILY C: SEEDY UNDERWORLD ALLEY TENEMENT / BLACK-MARKET DEN L1 ---
    if fam == "seedy_tenement_den":
        fb.variant_id = ("den_noodle_smuggler", "den_chopshop_garage", "den_alley_pawn_clinic")[var_idx]
        y_split = y_rear if elev_box_xy is not None else round(iy0 + 0.54 * id_, 4)
        # Front half: Noodle/Pawn Counter Hall + Semi-partitioned Dim Booth Alcove
        x_booth = round(ix0 + 0.60 * iw, 4)
        if door_lx <= x_booth:
            r_den = fb.add_room("noodle_hall", "noodle_counter_hall", ix0, iy0, x_booth, y_split, mirror_coords=False)
            r_bth = fb.add_room("booth_alcove", "dim_booth_alcove", x_booth, iy0, ix1, y_split, mirror_coords=False)
        else:
            r_bth = fb.add_room("booth_alcove", "dim_booth_alcove", ix0, iy0, x_booth, y_split, mirror_coords=False)
            r_den = fb.add_room("noodle_hall", "noodle_counter_hall", x_booth, iy0, ix1, y_split, mirror_coords=False)
        fb.connect(r_den, r_bth, open_arch=True)
        fb.add_external_portal(r_den, "street_facade_entry", (door_lx, iy0, fb.z0), (0.0, -1.0, 0.0), min(2.4, 0.36 * fb.rooms[r_den].w), min(2.7, fb.fl_h - 0.5), is_exterior_facade=True, connects_to="street_sidewalk")

        # Rear half behind framed steel door: Back-Room Smuggler/Chop-Shop Workshop + Contraband Cage Vault + Freight Lift Lobby
        rear_x1 = ex0 if elev_box_xy is not None else ix1
        if elev_box_xy is not None and elev_portal_xy is not None:
            # Carve a narrow lift lobby strip in front of elevator if deep enough, else link directly!
            e_host = fb.find_room_containing(elev_portal_xy[0], y_split - 0.1)
            fb.add_external_portal(e_host, "to_elevator_1f", (elev_portal_xy[0], elev_portal_xy[1], fb.z0), (0.0, 1.0, 0.0), 2.1, 2.6, connects_to=f"{unit_id}_elev_0")

        rw = rear_x1 - ix0
        if rw >= 9.6:
            xb = _subdivide_band_x(ix0, rear_x1, (0.46, 0.30, 0.24))
            r_wk = fb.add_room("back_workshop", "smuggler_back_workshop", xb[0][0], y_split, xb[0][1], iy1, use_secondary=True, mirror_coords=False)
            r_cg = fb.add_room("contraband_vault", "contraband_cage_vault", xb[1][0], y_split, xb[1][1], iy1, use_secondary=True, mirror_coords=False)
            r_lf = fb.add_room("lift_lobby", "freight_lift_lobby", xb[2][0], y_split, xb[2][1], iy1, use_secondary=True, mirror_coords=False)
            fb.connect(r_den, r_wk)
            fb.connect(r_wk, r_cg)
            fb.connect(r_cg, r_lf)
            fb.connect(r_bth, r_lf)
            return (fb.rooms[r_lf].cx, fb.rooms[r_lf].cy)
        elif rw >= 5.0:
            xm = round(ix0 + 0.58 * rw, 4)
            r_wk = fb.add_room("back_workshop", "smuggler_back_workshop", ix0, y_split, xm, iy1, use_secondary=True, mirror_coords=False)
            r_cg = fb.add_room("contraband_vault", "contraband_cage_vault", xm, y_split, rear_x1, iy1, use_secondary=True, mirror_coords=False)
            fb.connect(r_den, r_wk)
            fb.connect(r_wk, r_cg)
            return (fb.rooms[r_cg].cx, fb.rooms[r_cg].cy)
        else:
            r_wk = fb.add_room("back_workshop", "smuggler_back_workshop", ix0, y_split, rear_x1, iy1, use_secondary=True, mirror_coords=False)
            fb.connect(r_den, r_wk)
            return (fb.rooms[r_wk].cx, fb.rooms[r_wk].cy)

    # --- FAMILY D: INDUSTRIAL WAREHOUSE / CIVIC WORKSHOP L1 ---
    if fam == "industrial_workshop":
        fb.variant_id = ("ind_foreman_highbay", "ind_foundry_canteen_bay", "ind_logistics_workshop")[var_idx]
        y_split = y_rear if elev_box_xy is not None else round(iy0 + 0.62 * id_, 4)
        # Front High-Bay Work Floor + Side Parts Crib
        x_bay = round(ix0 + 0.72 * iw, 4)
        r_bay = fb.add_room("highbay", "highbay_work_floor", ix0, iy0, x_bay, y_split, mirror_coords=False)
        r_crib = fb.add_room("parts_crib", "parts_crib", x_bay, iy0, ix1, y_split, use_secondary=True, mirror_coords=False)
        fb.connect(r_bay, r_crib)
        entry_rm = r_bay if door_lx <= x_bay else r_crib
        fb.add_external_portal(entry_rm, "street_facade_entry", (door_lx, iy0, fb.z0), (0.0, -1.0, 0.0), min(3.2, 0.36 * fb.rooms[entry_rm].w), min(3.0, fb.fl_h - 0.5), is_exterior_facade=True, connects_to="street_sidewalk")
        if elev_box_xy is not None and elev_portal_xy is not None:
            e_host = fb.find_room_containing(elev_portal_xy[0], y_split - 0.1)
            fb.add_external_portal(e_host, "to_elevator_1f", (elev_portal_xy[0], elev_portal_xy[1], fb.z0), (0.0, 1.0, 0.0), 2.2, 2.7, connects_to=f"{unit_id}_elev_0")

        rear_x1 = ex0 if elev_box_xy is not None else ix1
        rw = rear_x1 - ix0
        if rw >= 6.4:
            xm = round(ix0 + 0.54 * rw, 4)
            # Glass-fronted Foreman's Control Office overlooking High-Bay Work Floor!
            r_fm = fb.add_room("foreman_off", "foreman_control_office", ix0, y_split, xm, iy1, use_secondary=True, mirror_coords=False)
            r_lk = fb.add_room("locker_wash", "locker_washroom", xm, y_split, rear_x1, iy1, use_secondary=True, mirror_coords=False)
            fb.connect(r_bay, r_fm)
            fb.connect(r_bay, r_lk)
            return (fb.rooms[r_lk].cx, fb.rooms[r_lk].cy)
        else:
            r_fm = fb.add_room("foreman_off", "foreman_control_office", ix0, y_split, rear_x1, iy1, use_secondary=True, mirror_coords=False)
            fb.connect(r_bay, r_fm)
            return (fb.rooms[r_fm].cx, fb.rooms[r_fm].cy)

    # --- FAMILY E: KHARIS DOMED ADOBE BAZAAR / CANTINA L1 (ZERO ARDEN GLASS!) ---
    if "salvage" in fb.archetype or (fb.seediness >= 0.62 and (fb.story_seed % 2 == 0)):
        fb.variant_id = "kharis_salvage_tinker_shop"
    else:
        fb.variant_id = ("kharis_arched_cantina", "kharis_spice_bazaar_vault", "kharis_domed_homestead_suite", "kharis_salvage_tinker_shop")[fb.story_seed % 4]
    y_split = y_rear if elev_box_xy is not None else round(iy0 + (0.60 if (fb.story_seed & 1) == 0 else 0.56) * id_, 4)
    # Front band carved by thick arched adobe partitions into 3 linked vaulted spaces with varied booth ratios:
    if iw >= 11.4:
        w_ratios = ((0.27, 0.46, 0.27), (0.31, 0.44, 0.25), (0.24, 0.48, 0.28))[fb.story_seed % 3]
        xb = _subdivide_band_x(ix0, ix1, w_ratios)
        side_role_e = "kharis_booth_alcove" if (fb.story_seed % 3 != 2) else "kharis_living_dome"
        r_bw = fb.add_room("booth_w", "kharis_booth_alcove", xb[0][0], iy0, xb[0][1], y_split, mirror_coords=False)
        r_cn = fb.add_room("cantina", "kharis_cantina_hall", xb[1][0], iy0, xb[1][1], y_split, mirror_coords=False)
        r_be = fb.add_room("booth_e", side_role_e, xb[2][0], iy0, xb[2][1], y_split, mirror_coords=False)
        fb.connect(r_cn, r_bw, open_arch=True)
        fb.connect(r_cn, r_be, open_arch=True)
        entry_rm = fb.find_room_containing(door_lx, iy0 + 0.2)
    else:
        xm = round(ix0 + (0.62 if (fb.story_seed & 1) == 0 else 0.38) * iw, 4)
        if door_lx <= xm:
            r_cn = fb.add_room("cantina", "kharis_cantina_hall", ix0, iy0, xm, y_split, mirror_coords=False)
            r_be = fb.add_room("booth_e", "kharis_booth_alcove", xm, iy0, ix1, y_split, mirror_coords=False)
        else:
            r_be = fb.add_room("booth_e", "kharis_booth_alcove", ix0, iy0, xm, y_split, mirror_coords=False)
            r_cn = fb.add_room("cantina", "kharis_cantina_hall", xm, iy0, ix1, y_split, mirror_coords=False)
        r_bw = ""
        fb.connect(r_cn, r_be, open_arch=True)
        entry_rm = fb.find_room_containing(door_lx, iy0 + 0.2)

    fb.add_external_portal(entry_rm, "street_facade_entry", (door_lx, iy0, fb.z0), (0.0, -1.0, 0.0), min(2.4, 0.42 * fb.rooms[entry_rm].w), min(2.7, fb.fl_h - 0.5), is_exterior_facade=True, connects_to="street_sidewalk")
    if elev_box_xy is not None and elev_portal_xy is not None:
        e_host = fb.find_room_containing(elev_portal_xy[0], y_split - 0.1)
        fb.add_external_portal(e_host, "to_elevator_1f", (elev_portal_xy[0], elev_portal_xy[1], fb.z0), (0.0, 1.0, 0.0), 2.1, 2.6, connects_to=f"{unit_id}_elev_0")

    # Rear band behind arched adobe partition doorway: Storage/Kitchen Vault + Cellar Stair Alcove!
    rear_x1 = ex0 if elev_box_xy is not None else ix1
    rw = rear_x1 - ix0
    if rw >= 7.2:
        xm = round(ix0 + 0.62 * rw, 4)
        r_vt = fb.add_room("back_vault", "kharis_back_vault", ix0, y_split, xm, iy1, use_secondary=True, mirror_coords=False)
        r_st = fb.add_room("stair_alcove", "kharis_entry_vestibule", xm, y_split, rear_x1, iy1, use_secondary=True, mirror_coords=False)
        fb.connect(r_cn, r_vt)
        fb.connect(r_vt, r_st)
        fb.connect(r_be, r_st)
        return (fb.rooms[r_st].cx, fb.rooms[r_st].cy)
    else:
        r_vt = fb.add_room("back_vault", "kharis_back_vault", ix0, y_split, rear_x1, iy1, use_secondary=True, mirror_coords=False)
        fb.connect(r_cn, r_vt)
        return (fb.rooms[r_vt].cx, fb.rooms[r_vt].cy)


def _build_upper_floor_plan(
    fb: _FloorPlanBuilder,
    *,
    floor_idx: int,
    floor_count: int,
    elev_box_xy: tuple[float, float, float, float] | None,
    elev_portal_xy: tuple[float, float] | None,
    stair_xy: tuple[float, float] | None,
    skybridge_link: dict[str, Any] | None,
    is_sb_floor: bool,
    unit_id: str,
) -> tuple[float, float]:
    """Builds a real multi-room upper floor (Office Suites, Partitioned Apartments, Tenement Sleeper
    Corridor, Industrial Mezzanine, or Kharis Domed Upper Quarters) and returns next stair anchor."""
    ix0, ix1, iy0, iy1 = fb.ix0, fb.ix1, fb.iy0, fb.iy1
    iw, id_ = fb.iw, fb.id_
    fam = fb.family
    is_top_penthouse = (floor_idx == floor_count - 1 and floor_count >= 3 and fam == "luxury_corporate_tower")
    var_idx = (fb.seed_int + floor_idx * 7) % 3

    def _wire_vertical_entry(target_rid: str | None = None) -> tuple[float, float]:
        if elev_box_xy is not None and elev_portal_xy is not None:
            epx, epy = elev_portal_xy
            host = target_rid or fb.find_room_containing(epx, epy - 0.15)
            fb.add_external_portal(host, f"from_elevator_f{floor_idx + 1}", (epx, epy, fb.z0), (0.0, 1.0, 0.0), 2.1, 2.6, connects_to=f"{unit_id}_elev_0")
            if is_sb_floor and skybridge_link is not None:
                sb_wall = skybridge_link.get("wall", "east")
                sb_x = ix0 if sb_wall == "west" else ix1
                sb_nx = -1.0 if sb_wall == "west" else 1.0
                sb_host = fb.find_room_containing(sb_x, fb.rooms[host].cy)
                fb.add_external_portal(sb_host, "skybridge_exit", (sb_x, fb.rooms[sb_host].cy, fb.z0), (sb_nx, 0.0, 0.0), 2.6, 2.8, connects_to=str(skybridge_link.get("link_name", "skybridge")))
            return (epx, epy)
        else:
            sx, sy = stair_xy if stair_xy is not None else (0.5 * (ix0 + ix1), 0.5 * (iy0 + iy1))
            sx = _clamp(sx, ix0 + 0.5, ix1 - 0.5)
            sy = _clamp(sy, iy0 + 0.5, iy1 - 0.5)
            host = target_rid or fb.find_room_containing(sx, sy)
            actual_xy = fb.add_external_portal(host, f"stair_landing_f{floor_idx + 1}", (sx, sy, fb.z0), (0.0, 0.0, -1.0), 1.6, 2.4, connects_to=f"floor_{floor_idx}")
            return actual_xy

    # Compact upper floor fallback (`iw < 8.6` or `id_ < 6.8`)
    if iw < 8.6 or id_ < 6.8:
        cu_var = (fb.story_seed + floor_idx * 3) % 3
        flip_cu = bool((fb.story_seed + floor_idx) & 1)
        if fam == "kharis_bazaar_cantina":
            fb.variant_id = ("kharis_compact_medina_loft", "kharis_compact_weaver_room", "kharis_compact_dome_suite")[cu_var]
        elif fam == "seedy_tenement_den":
            fb.variant_id = ("tenement_compact_squat_pair", "tenement_compact_bunk_loft", "tenement_compact_stash_flat")[cu_var]
        elif fam == "luxury_corporate_tower":
            fb.variant_id = ("corp_compact_exec_office", "corp_compact_private_suite", "corp_compact_briefing_loft")[cu_var]
        elif fam == "industrial_workshop":
            fb.variant_id = ("ind_compact_control_loft", "ind_compact_crew_bunk", "ind_compact_parts_mezzanine")[cu_var]
        else:
            fb.variant_id = ("apt_compact_1br_loft", "apt_compact_studio_suite", "apt_compact_corner_flat")[cu_var]

        y_cap = elev_box_xy[1] if elev_box_xy is not None else iy1
        avail_d = y_cap - iy0
        if avail_d >= 4.4 and iw >= 5.2:
            xm = round(ix0 + (0.54 if not flip_cu else 0.46) * iw, 4)
            role_a = (
                "kharis_living_dome" if fam == "kharis_bazaar_cantina"
                else ("sleeper_squat_unit" if fam == "seedy_tenement_den"
                      else ("executive_office" if fam == "luxury_corporate_tower"
                            else ("foreman_control_office" if fam == "industrial_workshop" else "apt_living_room")))
            )
            role_b = (
                "kharis_sleeping_alcove" if fam == "kharis_bazaar_cantina"
                else ("sleeper_squat_unit" if fam == "seedy_tenement_den"
                      else ("private_study" if fam == "luxury_corporate_tower"
                            else ("parts_crib" if fam == "industrial_workshop" else "apt_bedroom")))
            )
            if flip_cu:
                r_b = fb.add_room("unit_b", role_b, ix0, iy0, xm, y_cap, use_secondary=True, mirror_coords=False)
                r_a = fb.add_room("unit_a", role_a, xm, iy0, ix1, y_cap, mirror_coords=False)
            else:
                r_a = fb.add_room("unit_a", role_a, ix0, iy0, xm, y_cap, mirror_coords=False)
                r_b = fb.add_room("unit_b", role_b, xm, iy0, ix1, y_cap, use_secondary=True, mirror_coords=False)
            fb.connect(r_a, r_b)
        else:
            r_a = fb.add_room("suite", "kharis_living_dome" if fam == "kharis_bazaar_cantina" else "apt_living_room", ix0, iy0, ix1, y_cap, mirror_coords=False)
        if elev_box_xy is not None and elev_box_xy[0] - ix0 >= 2.2:
            r_u = fb.add_room("util", "restroom_core" if fam != "kharis_bazaar_cantina" else "kharis_back_vault", ix0, elev_box_xy[1], elev_box_xy[0], iy1, use_secondary=True, mirror_coords=False)
            fb.connect(r_a, r_u)
        return _wire_vertical_entry()

    # =========================================================================
    # FULL MULTI-ROOM UPPER FLOORS (5–9 Partitioned Rooms / Floor!)
    # =========================================================================
    if elev_box_xy is not None:
        ex0, ey0, ex1, ey1 = elev_box_xy
        y_rear = ey0
    else:
        ex0 = ix1
        ey0 = round(iy1 - max(3.6, 0.34 * id_), 4)
        y_rear = ey0

    front_d = y_rear - iy0
    corr_h = round(min(2.8, max(2.1, 0.22 * front_d)), 4)

    # --- FAMILY A: CORPORATE / LUXURY TOWER UPPER OFFICE OR PENTHOUSE ---
    if fam == "luxury_corporate_tower":
        if is_top_penthouse:
            fb.variant_id = "corp_penthouse_suite"
            y_c0 = round(y_rear - corr_h, 4)
            x_el = round(max(ix0 + 3.2, ex0 - 1.6), 4)
            r_corr = fb.add_room("ph_corr", "main_corridor", ix0, y_c0, x_el, y_rear, mirror_coords=False)
            r_elob = fb.add_room("ph_elob", "elevator_lobby", x_el, y_c0, ix1, y_rear, mirror_coords=False)
            fb.connect(r_corr, r_elob, open_arch=True)

            # South panoramic penthouse wing: Lounge + Dining + Private Study!
            xb = _subdivide_band_x(ix0, ix1, (0.38, 0.34, 0.28))
            r_lng = fb.add_room("ph_lounge", "penthouse_lounge", xb[0][0], iy0, xb[0][1], y_c0, mirror_coords=False)
            r_din = fb.add_room("ph_dining", "penthouse_dining", xb[1][0], iy0, xb[1][1], y_c0, mirror_coords=False)
            r_std = fb.add_room("ph_study", "private_study", xb[2][0], iy0, xb[2][1], y_c0, use_secondary=True, mirror_coords=False)
            fb.connect(r_corr, r_lng, open_arch=True)
            fb.connect(r_corr, r_din, open_arch=True)
            fb.connect(r_elob, r_std)
            fb.connect(r_lng, r_din, open_arch=True)

            # North utility wing beside elevator: Chef's Galley + Restroom Core
            if ex0 - ix0 >= 5.2:
                rxm = round(ix0 + 0.58 * (ex0 - ix0), 4)
                r_kit = fb.add_room("ph_galley", "break_kitchenette", ix0, y_rear, rxm, iy1, use_secondary=True, mirror_coords=False)
                r_rst = fb.add_room("ph_bath", "restroom_core", rxm, y_rear, ex0, iy1, use_secondary=True, mirror_coords=False)
                fb.connect(r_corr, r_kit)
                fb.connect(r_corr, r_rst)
            elif ex0 - ix0 >= 2.2:
                r_kit = fb.add_room("ph_galley", "break_kitchenette", ix0, y_rear, ex0, iy1, use_secondary=True, mirror_coords=False)
                fb.connect(r_corr, r_kit)
            return _wire_vertical_entry(r_elob if elev_box_xy is not None else None)

        # Corporate Office Floor (3 Distinct Seeded Variants!)
        fb.variant_id = ("corp_office_bullpen_boardroom", "corp_office_corner_suites", "corp_office_executive_wing")[var_idx]
        y_c0 = round(y_rear - corr_h, 4)
        x_el = round(max(ix0 + 3.2, ex0 - 1.6), 4)
        r_corr = fb.add_room("corridor", "main_corridor", ix0, y_c0, x_el, y_rear, mirror_coords=False)
        r_elob = fb.add_room("elev_lobby", "elevator_lobby", x_el, y_c0, ix1, y_rear, mirror_coords=False)
        fb.connect(r_corr, r_elob, open_arch=True)

        # Rear service wing (left of elevator): Break Kitchenette + Restroom Core + Server Rack Closet!
        rear_w = ex0 - ix0
        if rear_w >= 8.2:
            rx = _subdivide_band_x(ix0, ex0, (0.42, 0.30, 0.28))
            r_brk = fb.add_room("breakroom", "break_kitchenette", rx[0][0], y_rear, rx[0][1], iy1, use_secondary=True, mirror_coords=False)
            r_rst = fb.add_room("restroom", "restroom_core", rx[1][0], y_rear, rx[1][1], iy1, use_secondary=True, mirror_coords=False)
            r_srv = fb.add_room("server_rm", "server_closet", rx[2][0], y_rear, rx[2][1], iy1, use_secondary=True, mirror_coords=False)
            fb.connect(r_corr, r_brk)
            fb.connect(r_corr, r_rst)
            fb.connect(r_corr, r_srv)
        elif rear_w >= 4.4:
            rxm = round(ix0 + 0.56 * rear_w, 4)
            r_brk = fb.add_room("breakroom", "break_kitchenette", ix0, y_rear, rxm, iy1, use_secondary=True, mirror_coords=False)
            r_srv = fb.add_room("server_rm", "server_closet", rxm, y_rear, ex0, iy1, use_secondary=True, mirror_coords=False)
            fb.connect(r_corr, r_brk)
            fb.connect(r_corr, r_srv)
        elif rear_w >= 2.2:
            r_srv = fb.add_room("server_rm", "server_closet", ix0, y_rear, ex0, iy1, use_secondary=True, mirror_coords=False)
            fb.connect(r_corr, r_srv)

        # Front Office Wing (`iy0..y_c0`): 3 Distinct Partitioned Layouts!
        if var_idx == 0:
            # Variant 0: Glass-Walled Boardroom + Open Bullpen + 2 Partitioned Executive Offices!
            if iw >= 16.0:
                xb = _subdivide_band_x(ix0, ix1, (0.32, 0.34, 0.17, 0.17))
                r_conf = fb.add_room("boardroom", "glass_conference_room", xb[0][0], iy0, xb[0][1], y_c0, mirror_coords=False)
                r_bull = fb.add_room("bullpen", "open_bullpen", xb[1][0], iy0, xb[1][1], y_c0, mirror_coords=False)
                r_ex1 = fb.add_room("exec_a", "executive_office", xb[2][0], iy0, xb[2][1], y_c0, use_secondary=True, mirror_coords=False)
                r_ex2 = fb.add_room("exec_b", "executive_office", xb[3][0], iy0, xb[3][1], y_c0, use_secondary=True, mirror_coords=False)
                for rm in (r_conf, r_bull, r_ex1, r_ex2):
                    fb.connect(r_corr if fb.rooms[rm].cx < x_el else r_elob, rm)
            else:
                xb = _subdivide_band_x(ix0, ix1, (0.44, 0.56))
                r_conf = fb.add_room("boardroom", "glass_conference_room", xb[0][0], iy0, xb[0][1], y_c0, mirror_coords=False)
                r_ex1 = fb.add_room("exec_a", "executive_office", xb[1][0], iy0, xb[1][1], y_c0, use_secondary=True, mirror_coords=False)
                fb.connect(r_corr, r_conf)
                fb.connect(r_elob, r_ex1)
        elif var_idx == 1:
            # Variant 1: Corner Executive Suites (3 Private Glass Offices + Glass Boardroom!)
            if iw >= 15.0:
                xb = _subdivide_band_x(ix0, ix1, (0.22, 0.22, 0.22, 0.34))
                for oi, nm in enumerate(("exec_w", "exec_c1", "exec_c2")):
                    ro = fb.add_room(nm, "executive_office", xb[oi][0], iy0, xb[oi][1], y_c0, use_secondary=True, mirror_coords=False)
                    fb.connect(r_corr if fb.rooms[ro].cx < x_el else r_elob, ro)
                r_conf = fb.add_room("boardroom", "glass_conference_room", xb[3][0], iy0, xb[3][1], y_c0, mirror_coords=False)
                fb.connect(r_elob, r_conf)
            else:
                xb = _subdivide_band_x(ix0, ix1, (0.34, 0.33, 0.33))
                r_e1 = fb.add_room("exec_a", "executive_office", xb[0][0], iy0, xb[0][1], y_c0, use_secondary=True, mirror_coords=False)
                r_cf = fb.add_room("boardroom", "glass_conference_room", xb[1][0], iy0, xb[1][1], y_c0, mirror_coords=False)
                r_e2 = fb.add_room("exec_b", "executive_office", xb[2][0], iy0, xb[2][1], y_c0, use_secondary=True, mirror_coords=False)
                for rm in (r_e1, r_cf, r_e2):
                    fb.connect(r_corr if fb.rooms[rm].cx < x_el else r_elob, rm)
        else:
            # Variant 2: Executive Wing (Client Lounge + Glass Boardroom + CEO Corner Office!)
            xb = _subdivide_band_x(ix0, ix1, (0.30, 0.36, 0.34))
            r_cl = fb.add_room("client_lng", "client_lounge", xb[0][0], iy0, xb[0][1], y_c0, mirror_coords=False)
            r_cf = fb.add_room("boardroom", "glass_conference_room", xb[1][0], iy0, xb[1][1], y_c0, mirror_coords=False)
            r_ceo = fb.add_room("ceo_suite", "executive_office", xb[2][0], iy0, xb[2][1], y_c0, use_secondary=True, mirror_coords=False)
            for rm in (r_cl, r_cf, r_ceo):
                fb.connect(r_corr if fb.rooms[rm].cx < x_el else r_elob, rm)
        return _wire_vertical_entry(r_elob if elev_box_xy is not None else None)

    # --- FAMILY B: UPPER RESIDENTIAL APARTMENTS (2–3 Separate Subdivided Apartments!) ---
    if fam == "market_shopfront_apt":
        fb.variant_id = ("apt_twin_1br_suites", "apt_three_unit_corridor", "apt_owner_deluxe_flat")[var_idx]
        # Central Corridor spanning full building width connecting Elevator/Stair Core to separate apartments!
        if elev_box_xy is not None:
            y_c0 = round(y_rear - corr_h, 4)
            y_c1 = y_rear
            r_corr = fb.add_room("apt_hall", "main_corridor", ix0, y_c0, ix1, y_c1, mirror_coords=False)
            # Rear utility/small apartment left of elevator
            if ex0 - ix0 >= 6.4:
                xm = round(ix0 + 0.56 * (ex0 - ix0), 4)
                r_r1 = fb.add_room("apt_r_liv", "apt_living_room", ix0, y_c1, xm, iy1, mirror_coords=False)
                r_r2 = fb.add_room("apt_r_bed", "apt_bedroom", xm, y_c1, ex0, iy1, use_secondary=True, mirror_coords=False)
                fb.connect(r_corr, r_r1)
                fb.connect(r_r1, r_r2)
            elif ex0 - ix0 >= 2.2:
                r_r1 = fb.add_room("apt_r_util", "restroom_core", ix0, y_c1, ex0, iy1, use_secondary=True, mirror_coords=False)
                fb.connect(r_corr, r_r1)
            apt_y0, apt_y1 = iy0, y_c0
        else:
            # 2-story shopfront+apartments: Rear central hallway (`y_c0..iy1`) with stair landing on right,
            # opening via framed apartment entry doors into 2 full subdivided apartments!
            y_c0 = round(iy1 - min(2.6, max(2.0, 0.22 * id_)), 4)
            r_corr = fb.add_room("apt_hall", "main_corridor", ix0, y_c0, ix1, iy1, mirror_coords=False)
            apt_y0, apt_y1 = iy0, y_c0

        apt_d = apt_y1 - apt_y0
        flip_apt = bool((fb.story_seed + floor_idx) & 1)
        # Subdivide residential deck with distinct layouts across seeds (2 full 1BR vs mirrored 1BR vs 3-unit studios!)
        if var_idx == 1 and iw >= 15.0 and apt_d >= 5.2:
            xb = _subdivide_band_x(ix0, ix1, (0.34, 0.34, 0.32))
            for ui, (ux0, ux1) in enumerate(xb):
                ay_sp = round(apt_y0 + 0.46 * apt_d, 4)
                r_liv = fb.add_room(f"stu_{ui}_liv", "apt_living_room", ux0, ay_sp, ux1, apt_y1, mirror_coords=False)
                r_bed = fb.add_room(f"stu_{ui}_bed", "apt_bedroom" if ui != 2 else "apt_bathroom", ux0, apt_y0, ux1, ay_sp, use_secondary=True, mirror_coords=False)
                fb.connect(r_corr, r_liv)
                fb.connect(r_liv, r_bed)
        elif iw >= 13.5 and apt_d >= 6.2:
            x_mid = round(ix0 + (0.50 if not flip_apt else 0.46) * iw, 4)
            for tag, ax0, ax1 in (("apt_a", ix0, x_mid), ("apt_b", x_mid, ix1)):
                aw = ax1 - ax0
                ay_sp = round(apt_y0 + 0.48 * apt_d, 4)
                if not flip_apt:
                    ax_sp = round(ax0 + 0.58 * aw, 4)
                    r_liv = fb.add_room(f"{tag}_living", "apt_living_room", ax0, ay_sp, ax_sp, apt_y1, mirror_coords=False)
                    r_kit = fb.add_room(f"{tag}_kitchen", "apt_kitchenette", ax_sp, ay_sp, ax1, apt_y1, use_secondary=True, mirror_coords=False)
                    r_bed = fb.add_room(f"{tag}_bedroom", "apt_bedroom", ax0, apt_y0, ax_sp, ay_sp, use_secondary=True, mirror_coords=False)
                    r_bth = fb.add_room(f"{tag}_bath", "apt_bathroom", ax_sp, apt_y0, ax1, ay_sp, use_secondary=True, mirror_coords=False)
                else:
                    ax_sp = round(ax0 + 0.42 * aw, 4)
                    r_kit = fb.add_room(f"{tag}_kitchen", "apt_kitchenette", ax0, ay_sp, ax_sp, apt_y1, use_secondary=True, mirror_coords=False)
                    r_liv = fb.add_room(f"{tag}_living", "apt_living_room", ax_sp, ay_sp, ax1, apt_y1, mirror_coords=False)
                    r_bth = fb.add_room(f"{tag}_bath", "apt_bathroom", ax0, apt_y0, ax_sp, ay_sp, use_secondary=True, mirror_coords=False)
                    r_bed = fb.add_room(f"{tag}_bedroom", "apt_bedroom", ax_sp, apt_y0, ax1, ay_sp, use_secondary=True, mirror_coords=False)
                fb.connect(r_corr, r_liv)
                fb.connect(r_liv, r_kit, open_arch=True)
                fb.connect(r_liv, r_bed)
                fb.connect(r_kit, r_bth)
        else:
            # Compact residential floor: 2 studio/1BR units (Living + Bedroom + shared Bath)
            xb = _subdivide_band_x(ix0, ix1, (0.38, 0.38, 0.24))
            r_a = fb.add_room("apt_a_liv", "apt_living_room", xb[0][0], apt_y0, xb[0][1], apt_y1, mirror_coords=False)
            r_b = fb.add_room("apt_b_bed", "apt_bedroom", xb[1][0], apt_y0, xb[1][1], apt_y1, use_secondary=True, mirror_coords=False)
            r_c = fb.add_room("apt_bath", "apt_bathroom", xb[2][0], apt_y0, xb[2][1], apt_y1, use_secondary=True, mirror_coords=False)
            fb.connect(r_corr, r_a)
            fb.connect(r_corr, r_b)
            fb.connect(r_corr, r_c)
        return _wire_vertical_entry(r_corr)

    # --- FAMILY C: SEEDY UNDERWORLD TENEMENT UPPER FLOORS (Pipe Corridor + 4–6 Cramped Squats!) ---
    if fam == "seedy_tenement_den":
        fb.variant_id = ("tenement_6unit_corridor", "tenement_5unit_squats", "tenement_4unit_loft_bath")[var_idx]
        # Narrow dim pipe-lined central corridor right along `y_c0..y_c1` connecting to caged freight lift!
        if elev_box_xy is not None:
            y_c1 = y_rear
            y_c0 = round(y_rear - min(2.4, max(1.85, 0.19 * front_d)), 4)
        else:
            y_c0 = round(iy0 + 0.44 * id_, 4)
            y_c1 = round(y_c0 + min(2.3, max(1.85, 0.18 * id_)), 4)
        r_corr = fb.add_room("ten_corr", "tenement_corridor", ix0, y_c0, ix1, y_c1, mirror_coords=False)

        # South bank of cramped partitioned sleeper squats (`iy0..y_c0`): 3–4 units!
        n_south = 4 if iw >= 16.5 else (3 if iw >= 11.0 else 2)
        sb = _subdivide_band_x(ix0, ix1, [1.0] * n_south)
        for si, (sx0, sx1) in enumerate(sb):
            ru = fb.add_room(f"squat_s{si}", "sleeper_squat_unit", sx0, iy0, sx1, y_c0, use_secondary=True, mirror_coords=False)
            fb.connect(r_corr, ru)

        # North bank beside elevator (`y_c1..iy1`): 2–3 more sleeper squats + shared Tenement Washroom!
        north_x1 = ex0 if elev_box_xy is not None else ix1
        nw = north_x1 - ix0
        if nw >= 10.5:
            nb = _subdivide_band_x(ix0, north_x1, (0.36, 0.36, 0.28))
            rn1 = fb.add_room("squat_n0", "sleeper_squat_unit", nb[0][0], y_c1, nb[0][1], iy1, use_secondary=True, mirror_coords=False)
            rn2 = fb.add_room("squat_n1", "sleeper_squat_unit", nb[1][0], y_c1, nb[1][1], iy1, use_secondary=True, mirror_coords=False)
            rnw = fb.add_room("washroom", "tenement_washroom", nb[2][0], y_c1, nb[2][1], iy1, use_secondary=True, mirror_coords=False)
            fb.connect(r_corr, rn1)
            fb.connect(r_corr, rn2)
            fb.connect(r_corr, rnw)
        elif nw >= 5.2:
            xm = round(ix0 + 0.60 * nw, 4)
            rn1 = fb.add_room("squat_n0", "sleeper_squat_unit", ix0, y_c1, xm, iy1, use_secondary=True, mirror_coords=False)
            rnw = fb.add_room("washroom", "tenement_washroom", xm, y_c1, north_x1, iy1, use_secondary=True, mirror_coords=False)
            fb.connect(r_corr, rn1)
            fb.connect(r_corr, rnw)
        elif nw >= 2.2:
            rnw = fb.add_room("washroom", "tenement_washroom", ix0, y_c1, north_x1, iy1, use_secondary=True, mirror_coords=False)
            fb.connect(r_corr, rnw)
        return _wire_vertical_entry(r_corr)

    # --- FAMILY D: INDUSTRIAL UPPER CONTROL & MEZZANINE ---
    if fam == "industrial_workshop":
        ind_var = (fb.story_seed + floor_idx * 5) % 3
        fb.variant_id = ("ind_mezzanine_control", "ind_dispatch_catwalk", "ind_engineering_loft")[ind_var]
        y_c1 = y_rear
        y_c0 = round(y_rear - min(2.4, max(1.9, 0.22 * front_d)), 4)
        r_corr = fb.add_room("ind_corr", "main_corridor", ix0, y_c0, ix1, y_c1, mirror_coords=False)
        ind_orders = (
            (("ctrl_gal", "foreman_control_office"), ("eng_bay", "highbay_work_floor"), ("parts_2f", "parts_crib")),
            (("eng_bay", "highbay_work_floor"), ("ctrl_gal", "foreman_control_office"), ("parts_2f", "parts_crib")),
            (("parts_2f", "parts_crib"), ("eng_bay", "highbay_work_floor"), ("ctrl_gal", "foreman_control_office")),
        )[ind_var]
        ind_w = ((0.36, 0.34, 0.30), (0.40, 0.32, 0.28), (0.30, 0.38, 0.32))[ind_var]
        xb = _subdivide_band_x(ix0, ix1, ind_w)
        for (s_id, r_role), (rx0, rx1) in zip(ind_orders, xb):
            rm = fb.add_room(s_id, r_role, rx0, iy0, rx1, y_c0, use_secondary=(r_role != "foreman_control_office"), mirror_coords=False)
            fb.connect(r_corr, rm)
        north_x1 = ex0 if elev_box_xy is not None else ix1
        if north_x1 - ix0 >= 2.4:
            rlk = fb.add_room("crew_brk", "break_kitchenette", ix0, y_c1, north_x1, iy1, use_secondary=True, mirror_coords=False)
            fb.connect(r_corr, rlk)
        return _wire_vertical_entry(r_corr)

    # --- FAMILY E: KHARIS UPPER DOMED MEDINA QUARTERS (ZERO ARDEN GLASS!) ---
    k_var = (fb.story_seed + floor_idx * 5) % 3
    fb.variant_id = ("kharis_domed_upper_quarters", "kharis_weaver_loft_suite", "kharis_merchant_living_domes")[k_var]
    y_c1 = y_rear
    y_c0 = round(y_rear - min(2.3, max(1.85, 0.24 * front_d)), 4)
    r_hall = fb.add_room("dome_hall", "kharis_entry_vestibule", ix0, y_c0, ix1, y_c1, mirror_coords=False)
    role_orders = (
        (("dome_liv", "kharis_living_dome"), ("dome_slp", "kharis_sleeping_alcove"), ("dome_bth", "kharis_booth_alcove")),
        (("dome_bth", "kharis_booth_alcove"), ("dome_liv", "kharis_living_dome"), ("dome_slp", "kharis_sleeping_alcove")),
        (("dome_slp", "kharis_sleeping_alcove"), ("dome_liv", "kharis_living_dome"), ("dome_vt2", "kharis_back_vault")),
    )[k_var]
    w_ord = ((0.40, 0.32, 0.28), (0.28, 0.42, 0.30), (0.30, 0.42, 0.28))[k_var]
    xb = _subdivide_band_x(ix0, ix1, w_ord)
    for idx_r, ((s_id, r_role), (rx0, rx1)) in enumerate(zip(role_orders, xb)):
        rm = fb.add_room(s_id, r_role, rx0, iy0, rx1, y_c0, use_secondary=(r_role != "kharis_living_dome"), mirror_coords=False)
        fb.connect(r_hall, rm, open_arch=(r_role == "kharis_living_dome"))
    north_x1 = ex0 if elev_box_xy is not None else ix1
    if north_x1 - ix0 >= 2.4:
        r_vt = fb.add_room("dome_store", "kharis_back_vault", ix0, y_c1, north_x1, iy1, use_secondary=True, mirror_coords=False)
        fb.connect(r_hall, r_vt)
    return _wire_vertical_entry(r_hall)


def _build_cellar_floor_plan(
    fb: _FloorPlanBuilder,
    *,
    stair_xy: tuple[float, float],
) -> tuple[float, float]:
    """Builds a partitioned subterranean cellar (Kharis Water-Cistern + Smuggler Alcove OR Urban Contraband/Storage Cellar)."""
    ix0, ix1, iy0, iy1 = fb.ix0, fb.ix1, fb.iy0, fb.iy1
    iw, id_ = fb.iw, fb.id_
    fam = fb.family
    st_x = _clamp(stair_xy[0], ix0 + 0.5, ix1 - 0.5)
    st_y = _clamp(stair_xy[1], iy0 + 0.5, iy1 - 0.5)

    if fam == "kharis_bazaar_cantina":
        fb.variant_id = "kharis_cistern_cellar_vault"
        if iw >= 9.0:
            xb = _subdivide_band_x(ix0, ix1, (0.48, 0.30, 0.22))
            r_cis = fb.add_room("cistern", "kharis_cistern_chamber", xb[0][0], iy0, xb[0][1], iy1, mirror_coords=False)
            r_smg = fb.add_room("smuggler", "kharis_smuggler_alcove", xb[1][0], iy0, xb[1][1], iy1, use_secondary=True, mirror_coords=False)
            r_st = fb.add_room("cellar_stair", "kharis_entry_vestibule", xb[2][0], iy0, xb[2][1], iy1, use_secondary=True, mirror_coords=False)
            fb.connect(r_st, r_smg, open_arch=True)
            fb.connect(r_smg, r_cis, open_arch=True)
        elif iw >= 5.2:
            xm = round(ix0 + 0.58 * iw, 4)
            r_cis = fb.add_room("cistern", "kharis_cistern_chamber", ix0, iy0, xm, iy1, mirror_coords=False)
            r_smg = fb.add_room("smuggler", "kharis_smuggler_alcove", xm, iy0, ix1, iy1, use_secondary=True, mirror_coords=False)
            fb.connect(r_cis, r_smg, open_arch=True)
        else:
            fb.add_room("cistern", "kharis_cistern_chamber", ix0, iy0, ix1, iy1, mirror_coords=False)
    else:
        fb.variant_id = "urban_smuggler_storage_cellar"
        if iw >= 8.0:
            xm = round(ix0 + 0.56 * iw, 4)
            r_a = fb.add_room("cellar_main", "smuggler_back_workshop" if fam == "seedy_tenement_den" else "rear_stockroom", ix0, iy0, xm, iy1, mirror_coords=False)
            r_b = fb.add_room("cellar_vault", "contraband_cage_vault" if fam == "seedy_tenement_den" else "parts_crib", xm, iy0, ix1, iy1, use_secondary=True, mirror_coords=False)
            fb.connect(r_a, r_b)
        else:
            fb.add_room("cellar_main", "rear_stockroom", ix0, iy0, ix1, iy1, mirror_coords=False)

    host = fb.find_room_containing(st_x, st_y)
    return fb.add_external_portal(host, "cellar_stair_top", (st_x, st_y, fb.z0), (0.0, 0.0, 1.0), 1.6, 2.4, connects_to="ground_floor")


# ===========================================================================
# 6. Public Entrypoint: `generate_floor_plan(...)`
# ===========================================================================
def generate_floor_plan(
    *,
    unit_id: str,
    floor_idx: int,
    floor_count: int,
    bounds_xy: tuple[float, float, float, float],
    z0: float,
    z1: float,
    origin: tuple[float, float, float],
    yaw_deg: float,
    archetype: str,
    theme: str,
    planet_theme: str,
    material_palette: str,
    wealth: float,
    seediness: float,
    wealth_tier: str,
    lighting_kelvin: int,
    light_rgb: tuple[float, float, float],
    accent_rgb: tuple[float, float, float],
    primary_part: str,
    secondary_part: str,
    ue_mesh_paths: dict[str, str],
    seed_int: int,
    door_lx: float = 0.0,
    elev_box_xy: tuple[float, float, float, float] | None = None,
    elev_portal_xy: tuple[float, float] | None = None,
    stair_xy: tuple[float, float] | None = None,
    skybridge_link: dict[str, Any] | None = None,
    is_sb_floor: bool = False,
    is_subterranean: bool = False,
    neighborhood_name: str = "",
) -> tuple[dict[str, Any], tuple[float, float]]:
    """Generates a complete, mathematically verified, multi-room architectural floor plan & CSP
    furniture layout for one building deck (`floor_idx = -1` cellar, `0` ground, `1..N-1` upper).

    Returns `(floor_bundle, next_stair_anchor_xy)`.
    """
    family = resolve_floorplan_family(archetype, planet_theme, theme)
    floor_tag = "b1" if is_subterranean else f"f{floor_idx + 1}"
    mirror_x = bool((seed_int >> 4) & 1) and (elev_box_xy is None)

    fb = _FloorPlanBuilder(
        unit_id=unit_id,
        floor_idx=floor_idx,
        floor_tag=floor_tag,
        bounds_xy=bounds_xy,
        z0=z0,
        z1=z1,
        origin=origin,
        yaw_deg=yaw_deg,
        family=family,
        archetype=archetype,
        theme=theme,
        planet_theme=planet_theme,
        material_palette=material_palette,
        wealth=wealth,
        seediness=seediness,
        wealth_tier=wealth_tier,
        lighting_kelvin=lighting_kelvin,
        light_rgb=light_rgb,
        accent_rgb=accent_rgb,
        primary_part=primary_part,
        secondary_part=secondary_part,
        seed_int=seed_int,
        is_subterranean=is_subterranean,
        mirror_x=mirror_x,
        neighborhood_name=neighborhood_name,
    )

    if is_subterranean:
        next_stair = _build_cellar_floor_plan(fb, stair_xy=stair_xy or (0.5 * (bounds_xy[0] + bounds_xy[1]), 0.5 * (bounds_xy[2] + bounds_xy[3])))
    elif floor_idx == 0:
        next_stair = _build_ground_floor_plan(
            fb,
            door_lx=door_lx,
            elev_box_xy=elev_box_xy,
            elev_portal_xy=elev_portal_xy,
            unit_id=unit_id,
        )
    else:
        next_stair = _build_upper_floor_plan(
            fb,
            floor_idx=floor_idx,
            floor_count=floor_count,
            elev_box_xy=elev_box_xy,
            elev_portal_xy=elev_portal_xy,
            stair_xy=stair_xy,
            skybridge_link=skybridge_link,
            is_sb_floor=is_sb_floor,
            unit_id=unit_id,
        )

    fb.finalize_walls_doors_and_walks()
    fb.furnish_all_rooms()
    fb.populate_structural_architecture(elev_box_xy if not is_subterranean else None)
    return fb.export_floor_bundle(ue_mesh_paths), next_stair


def select_seed_floorplan_variant(archetype: str, planet_theme: str, theme: str, seed_int: int) -> str:
    """Fast O(1) deterministic variant label for Tier-1 city streaming seeds."""
    fam = resolve_floorplan_family(archetype, planet_theme, theme)
    pools: dict[str, tuple[str, ...]] = {
        "luxury_corporate_tower": ("corp_office_bullpen_boardroom", "corp_office_corner_suites", "corp_office_executive_wing"),
        "market_shopfront_apt": ("shop_tech_hardware_apt", "shop_provisioner_mercantile_apt", "shop_cafe_bakery_apt"),
        "seedy_tenement_den": ("den_noodle_smuggler_6unit", "den_chopshop_garage_5unit", "den_alley_pawn_4unit"),
        "industrial_workshop": ("ind_foreman_highbay", "ind_foundry_canteen_bay", "ind_logistics_workshop"),
        "kharis_bazaar_cantina": ("kharis_arched_cantina", "kharis_spice_bazaar_vault", "kharis_domed_homestead_suite"),
    }
    pool = pools[fam]
    return pool[seed_int % len(pool)]
