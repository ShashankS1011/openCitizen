#!/usr/bin/env python3
"""Universal Cohesive Mini-Neighborhood Patch & Urban Enclave Generator.

Planet-agnostic, config-driven procedural enclave builder under `Tools/sites/city_gen/`:
  - Builds discrete, cohesive paved Mini-Neighborhood Patches / Urban Enclaves across a
    3-tier hierarchy (Tier 1 Large Terraces, Tier 2 Urban Villages, Tier 3 Outer Hamlets)
    on dedicated paved concrete/stone terrace pads with automatic downhill retaining skirts
    (`0` floating pads, `0` scattered confetti singletons on green grass!).
  - Guarantees UNIFORM street-level density & enterable interiors inside outer patches:
      * Every patch (`100%`) receives 1–3 theme-matched enterable variant buildings
        (Corner Cafes, Walk-In Apartments, Covered Bazaars, Clinics, Tech Shops, Cantinas,
        Diners, Garages) facing cleanly onto the patch's paved plaza/lane!
      * Mixes Wave 1, Wave 2 & Wave 3 architectural silhouettes (`cdi3_hillside_terrace_townhomes_24m`,
        `cdi3_skybridge_arcade_galleria_28m`, `cdi2_*`, `cdi_*`) with clustered homes!
      * Generates internal procedural back-alleys (`urb_back_alley_16m`) & automatic stepped
        hillside stairs (`gw_concrete_grand_stairs_8m` / `gw_access_ramp_12m`) connecting every
        elevation step inside sloping patches!
      * Dresses every patch plaza & lane with Tier-1 micro-kit streetlamps, benches, planters,
        transit boarding shelters (`mktr_platform_bench_and_shelter_6m`) & holo kiosks!
      * Supports an optional parametric stepped-terrace focal street (`vista_terrace=True` on any
        sloping Tier-1 patch) for dramatic terraced hillside walks overlooking a valley/skyline!

ZERO hardcoded city coordinates — driven purely by caller-supplied `PatchSpec` list & terrain callbacks!
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class PatchSpec:
    patch_id: str
    tier: int         # 1: Large Transition Terrace (140-240m) | 2: Mid-Ring Urban Village (75-145m) | 3: Outer Hamlet (45-85m)
    cx: float
    cy: float
    yaw_deg: float
    nx: int
    ny: int
    shape: str        # "rect_bevel", "l_shape", "stepped", "crescent", "courtyard", "ridge_bar"
    style: str        # "civic", "midtown", "foundry", "valley", "alpine", "cove", "naval"
    district: str
    bridgehead: bool = False
    vista_terrace: bool = False  # Optional parametric stepped-plaza terrace street layout!


def patch_tile_pitch(patch: PatchSpec) -> float:
    return 48.0 if patch.tier == 1 else 23.5


def patch_active_cells(patch: PatchSpec) -> list[tuple[int, int]]:
    """Returns a single connected 4-adjacent set of `(ix, iy)` tile coordinates forming an organic,
    non-rectangular paved neighborhood terrace footprint."""
    nx, ny = patch.nx, patch.ny
    cells: list[tuple[int, int]] = []
    for iy in range(ny):
        for ix in range(nx):
            drop = False
            if patch.shape == "rect_bevel":
                if (ix == 0 and iy == ny - 1) or (nx >= 4 and ix == nx - 1 and iy == 0):
                    drop = True
            elif patch.shape == "l_shape":
                if nx >= 4 and ny >= 3 and ix >= nx - 2 and iy == ny - 1:
                    drop = True
            elif patch.shape == "stepped":
                if (ix == 0 and iy == 0) or (ix == nx - 1 and iy == ny - 1):
                    drop = True
            elif patch.shape == "crescent":
                if ny >= 3 and ((ix == 0 and iy == 0) or (ix == nx - 1 and iy == 0)):
                    drop = True
            elif patch.shape == "ridge_bar":
                if ny >= 3 and ((ix == 0 and iy == ny - 1) or (ix == nx - 1 and iy == ny - 1)):
                    drop = True
            elif patch.shape == "courtyard":
                if nx >= 4 and ny >= 3 and (ix == 0 and iy == ny - 1):
                    drop = True
            if not drop:
                cells.append((ix, iy))
    return cells


def patch_world_bounds(patch: PatchSpec) -> tuple[float, float, float]:
    pitch = patch_tile_pitch(patch)
    hx = 0.5 * patch.nx * pitch + 2.5
    hy = 0.5 * patch.ny * pitch + 2.5
    return (hx, hy, math.hypot(hx, hy) + 22.0)


def _l2w(lx: float, ly: float, origin: tuple[float, float], yaw_deg: float) -> tuple[float, float]:
    r = math.radians(yaw_deg)
    c, s = math.cos(r), math.sin(r)
    return (origin[0] + lx * c - ly * s, origin[1] + lx * s + ly * c)


STYLE_TO_THEME: dict[str, str] = {
    "civic": "neighborhood_cozy",
    "midtown": "midtown_civic",
    "valley": "neighborhood_cozy",
    "alpine": "concord_pristine",
    "cove": "harbor_maritime",
    "foundry": "foundry_industrial",
    "naval": "midtown_civic",
    # Planet-agnostic Desert / Arid Canyon patch styles
    "desert_oasis": "concord_pristine",
    "desert_mesa": "neighborhood_cozy",
    "desert_bazaar": "desert_bazaar",
    "desert_refinery": "foundry_industrial",
    "desert_slum": "underworld_grunge",
    # Sand-blended, transit-free Mos Eisley domed-adobe desert shanty cluster (ZERO concrete slabs!)
    "desert_shanty_mos_eisley": "kharis_shanty_poor",
}

STYLE_ENTERABLE_POOLS: dict[str, list[str]] = {
    "civic": [
        "cdi3_interior_corner_cafe_bakery_16m",
        "cdi3_interior_walkin_apartment_block_18m",
        "cdi_interior_medbay_clinic_16m",
        "cdi_interior_tech_market_shop_16m",
        "cdi_interior_apartment_lobby_stairs_16m",
        "cdi_interior_city_cantina_bar_16m",
    ],
    "midtown": [
        "cdi3_interior_corner_cafe_bakery_16m",
        "cdi3_interior_walkin_apartment_block_18m",
        "cdi_interior_tech_market_shop_16m",
        "cdi_interior_medbay_clinic_16m",
        "cdi_interior_city_cantina_bar_16m",
        "cdi2_interior_covered_market_bazaar_24m",
    ],
    "valley": [
        "cdi3_interior_corner_cafe_bakery_16m",
        "cdi3_interior_walkin_apartment_block_18m",
        "cdi_interior_medbay_clinic_16m",
        "cdi_interior_tech_market_shop_16m",
        "cdi_interior_city_cantina_bar_16m",
        "cdi_interior_apartment_lobby_stairs_16m",
    ],
    "alpine": [
        "cdi3_interior_corner_cafe_bakery_16m",
        "cdi3_interior_walkin_apartment_block_18m",
        "cdi_interior_medbay_clinic_16m",
        "cdi_interior_tech_market_shop_16m",
        "cdi3_interior_civic_data_archive_library_22m",
    ],
    "cove": [
        "cdi3_interior_corner_cafe_bakery_16m",
        "cdi_interior_city_cantina_bar_16m",
        "cdi3_interior_walkin_apartment_block_18m",
        "cdi_interior_medbay_clinic_16m",
        "cdi_interior_industrial_dive_diner_16m",
        "cdi2_interior_ship_parts_garage_20m",
    ],
    "foundry": [
        "cdi_interior_industrial_dive_diner_16m",
        "cdi2_interior_ship_parts_garage_20m",
        "cdi3_interior_blackmarket_smuggler_den_18m",
        "cdi2_interior_bounty_armory_guild_16m",
        "cdi_interior_apartment_lobby_stairs_16m",
        "cdi_interior_city_cantina_bar_16m",
    ],
    "naval": [
        "cdi3_interior_concord_security_precinct_20m",
        "cdi2_interior_bounty_armory_guild_16m",
        "cdi3_interior_corner_cafe_bakery_16m",
        "cdi_interior_medbay_clinic_16m",
    ],
    "desert_oasis": [
        "cdi2_interior_covered_market_bazaar_24m",
        "cdi_interior_city_cantina_bar_16m",
        "cdi3_interior_corner_cafe_bakery_16m",
        "cdi3_interior_walkin_apartment_block_18m",
        "cdi_interior_medbay_clinic_16m",
        "cdi_interior_tech_market_shop_16m",
    ],
    "desert_mesa": [
        "cdi3_interior_corner_cafe_bakery_16m",
        "cdi3_interior_walkin_apartment_block_18m",
        "cdi_interior_city_cantina_bar_16m",
        "cdi_interior_tech_market_shop_16m",
        "cdi_interior_medbay_clinic_16m",
        "cdi_interior_apartment_lobby_stairs_16m",
        "cdi2_interior_bounty_armory_guild_16m",
    ],
    "desert_bazaar": [
        "cdi2_interior_covered_market_bazaar_24m",
        "cdi_interior_city_cantina_bar_16m",
        "cdi_interior_industrial_dive_diner_16m",
        "cdi3_interior_blackmarket_smuggler_den_18m",
        "cdi2_interior_bounty_armory_guild_16m",
        "cdi2_interior_ship_parts_garage_20m",
        "cdi_interior_tech_market_shop_16m",
    ],
    "desert_refinery": [
        "cdi2_interior_ship_parts_garage_20m",
        "cdi_interior_industrial_dive_diner_16m",
        "cdi2_interior_bounty_armory_guild_16m",
        "cdi3_interior_blackmarket_smuggler_den_18m",
        "cdi_interior_medbay_clinic_16m",
        "cdi_interior_apartment_lobby_stairs_16m",
    ],
    "desert_slum": [
        "cdi3_interior_blackmarket_smuggler_den_18m",
        "cdi_interior_industrial_dive_diner_16m",
        "cdi2_interior_ship_parts_garage_20m",
        "cdi_interior_city_cantina_bar_16m",
        "cdi_interior_apartment_lobby_stairs_16m",
        "cdi2_interior_bounty_armory_guild_16m",
    ],
    "desert_shanty_mos_eisley": [
        "cdi_interior_city_cantina_bar_16m",
        "cdi_interior_industrial_dive_diner_16m",
        "cdi2_interior_ship_parts_garage_20m",
        "cdi3_interior_blackmarket_smuggler_den_18m",
        "cdi2_interior_bounty_armory_guild_16m",
        "cdi_interior_medbay_clinic_16m",
        "cdi_interior_tech_market_shop_16m",
    ],
}


class NeighborhoodPatchGenerator:
    """Universal cohesive mini-neighborhood patch generator with uniform enterables, alleys & stairs."""

    def __init__(self, seed: int = 202607) -> None:
        self.rng = random.Random(seed)
        self.vista_patch_info: dict[str, dict[str, Any]] = {}

    def build_patches(
        self,
        arch: Any,
        patches: tuple[PatchSpec, ...] | list[PatchSpec],
        *,
        natural_terrain_z_fn: Callable[[float, float], float],
        is_water_fn: Callable[[float, float, float, float], bool],
        enterable_placer: Any,
        alley_gen: Any,
        min_ground_z: float = 2.0,
        enable_transit: bool = True,
        frontier_compound_fn: Callable[..., int] | None = None,
        overlay_remap: dict[str, str] | None = None,
        crown_enterable_fn: Callable[..., None] | None = None,
    ) -> list[dict[str, Any]]:
        civic_houses_big = ["st2_arcade_townhouse_wide_20m", "ard_crew_habitat_terrace_18m", "st2_trade_guildhall_32m"]
        civic_houses_sm = ["st2_arcade_townhouse_narrow_12m", "ard_crew_habitat_terrace_18m", "hs3_drop_hab_monolith_12m", "hs3_homestead_courtyard_pergola_10m"]
        alpine_houses = ["ard_crew_habitat_terrace_18m", "ard_cantilever_research_pavilion_32m", "ard_botanical_conservatory_dome_18m", "hs3_geodesic_agri_dome_14m", "st2_arcade_townhouse_wide_20m"]
        cove_houses = ["st2_arcade_townhouse_narrow_12m", "st2_arcade_townhouse_wide_20m", "hs3_drop_hab_monolith_12m", "hs3_homestead_courtyard_pergola_10m", "hs3_homestead_interior_shell_12m", "sh3_cantina_vault_shell_16m"]
        foundry_houses = ["sh3_cantina_vault_shell_16m", "sh3_cliff_terrace_bazaar_16m", "sh3_bazaar_canopy_vault_12m", "st2_cargo_customs_warehouse_28m", "ard_field_supply_depot_16m", "rf3_container_stack_block_16m"]
        # Pure grounded Mos Eisley / Tatooine frontier desert shanty & adobe pools (1–3 stories max — ZERO skyscrapers!)
        desert_civic_big = ["sh3_cantina_vault_shell_16m", "sh3_cliff_terrace_bazaar_16m", "st2_arcade_townhouse_wide_20m", "sh3_crashed_nacelle_hab_16m"]
        desert_civic_sm = ["sh3_bazaar_canopy_vault_12m", "sh3_windcatcher_adobe_tower_16m", "st2_arcade_townhouse_narrow_12m", "hs3_drop_hab_monolith_12m", "hs3_wind_sculpted_granary_10m", "hs3_homestead_interior_shell_12m", "hs3_homestead_courtyard_pergola_10m", "sh3_water_cistern_silo_14m"]
        desert_slum_houses = ["sh3_cantina_vault_shell_16m", "sh3_cliff_terrace_bazaar_16m", "sh3_bazaar_canopy_vault_12m", "sh3_windcatcher_adobe_tower_16m", "sh3_crashed_nacelle_hab_16m", "sh3_water_cistern_silo_14m", "hs3_homestead_interior_shell_12m", "hs3_drop_hab_monolith_12m"]

        style_palette = {
            "civic": "arden_civic_limestone",
            "midtown": "arden_civic_limestone",
            "valley": "arden_civic_limestone",
            "alpine": "arden_alpine_research",
            "cove": "arden_oldtown_maritime",
            "foundry": "arden_shanty_working",
            "naval": "arden_civic_slate_tower",
            "desert_oasis": "kharis_sandstone_civic",
            "desert_mesa": "kharis_sandstone_civic",
            "desert_bazaar": "kharis_terracotta_bazaar",
            "desert_refinery": "kharis_ore_refinery",
            "desert_slum": "kharis_canyon_shanty",
            "desert_shanty_mos_eisley": "mos_karran_adobe_poor",
        }
        style_plinth_pal = {
            "civic": "arden_urban_street",
            "midtown": "arden_urban_street",
            "valley": "arden_urban_street",
            "alpine": "arden_alpine_research",
            "cove": "arden_oldtown_maritime",
            "foundry": "arden_industrial_gritty",
            "naval": "arden_urban_street",
            "desert_oasis": "kharis_ochre_terrace",
            "desert_mesa": "kharis_ochre_terrace",
            "desert_bazaar": "kharis_ochre_terrace",
            "desert_refinery": "kharis_basalt_apron",
            "desert_slum": "kharis_ochre_terrace",
            "desert_shanty_mos_eisley": "mos_karran_sandstone_dust",
        }

        reports: list[dict[str, Any]] = []

        for p_idx, patch in enumerate(patches):
            pitch = patch_tile_pitch(patch)
            cells = patch_active_cells(patch)
            pal = style_palette.get(patch.style, "arden_civic_limestone")
            plinth_pal = style_plinth_pal.get(patch.style, "arden_urban_street")
            theme = STYLE_TO_THEME.get(patch.style, "neighborhood_cozy")
            ent_pool = STYLE_ENTERABLE_POOLS.get(patch.style, STYLE_ENTERABLE_POOLS["civic"])
            is_desert = patch.style.startswith("desert_")
            ent_pal_ovr = pal if is_desert else None
            band_key = (
                "patch_tier1_terrace" if patch.tier == 1
                else ("patch_tier2_village" if patch.tier == 2 else "patch_tier3_hamlet")
            )

            # Sand-blended, transit-free Mos Eisley domed-adobe frontier shanty enclave mode!
            # Embeds clustered domed adobe compounds + gritty re-themed enterables directly into
            # wind-rippled desert sand & rocky ledges (ZERO stark concrete plinth boxes, ZERO trams!)
            if patch.style == "desert_shanty_mos_eisley":
                rep = self._build_sand_blended_shanty_patch(
                    arch,
                    patch,
                    p_idx=p_idx,
                    pitch=pitch,
                    cells=cells,
                    pal=pal,
                    plinth_pal=plinth_pal,
                    theme=theme,
                    ent_pool=ent_pool,
                    band_key=band_key,
                    natural_terrain_z_fn=natural_terrain_z_fn,
                    is_water_fn=is_water_fn,
                    enterable_placer=enterable_placer,
                    alley_gen=alley_gen,
                    min_ground_z=min_ground_z,
                    frontier_compound_fn=frontier_compound_fn,
                    overlay_remap=overlay_remap,
                    crown_enterable_fn=crown_enterable_fn,
                )
                if rep is not None:
                    reports.append(rep)
                continue

            # 1. Pre-sample dry-land world coords & natural elevation for every active tile
            tile_coords: list[tuple[int, int, float, float, float]] = []
            for ix, iy in cells:
                lx = (ix - 0.5 * (patch.nx - 1)) * pitch
                ly = (iy - 0.5 * (patch.ny - 1)) * pitch
                wx, wy = _l2w(lx, ly, (patch.cx, patch.cy), patch.yaw_deg)
                if is_water_fn(wx, wy, 20.0, 24.0):
                    continue
                nz = natural_terrain_z_fn(wx, wy)
                if nz < min_ground_z:
                    continue
                tile_coords.append((ix, iy, wx, wy, nz))

            if not tile_coords:
                continue

            z_min_patch = min(t[4] for t in tile_coords)
            z_max_patch = max(t[4] for t in tile_coords)
            use_flat = (patch.tier >= 2 and (z_max_patch - z_min_patch) <= 4.2)
            flat_z = round(max(3.2, z_max_patch + 0.55), 2)

            center_tile = min(tile_coords, key=lambda t: (t[2] - patch.cx) ** 2 + (t[3] - patch.cy) ** 2)
            plaza_ij = (center_tile[0], center_tile[1])

            # Pick deterministic enterable anchor tiles INSIDE EVERY patch (Tier 1: 3 enterables; Tier 2: 2; Tier 3: 1!)
            non_plaza = [t for t in tile_coords if (t[0], t[1]) != plaza_ij]
            # Sort closest to plaza so enterables face straight onto the central neighborhood square!
            non_plaza.sort(key=lambda t: (t[2] - center_tile[2]) ** 2 + (t[3] - center_tile[3]) ** 2)
            n_ent_target = 3 if patch.tier == 1 else (2 if patch.tier == 2 else 1)
            ent_tile_ijs = {(t[0], t[1]) for t in non_plaza[:n_ent_target]}

            # Precompute snapped tz for all tiles so stairs connect adjacent elevations cleanly!
            tile_z_map: dict[tuple[int, int], tuple[float, float, float]] = {}
            for ix, iy, wx, wy, nz in tile_coords:
                if patch.tier == 1:
                    tz = round(max(3.2, math.ceil((nz + 0.55) / 4.0) * 4.0), 2)
                elif use_flat:
                    tz = flat_z
                else:
                    tz = round(max(3.2, math.ceil((nz + 0.45) / 3.5) * 3.5), 2)
                # For parametric vista terraces, snap south overhang neatly within 4.0m of middle terrace for seamless stair flight!
                if patch.vista_terrace and patch.tier == 1 and iy == 0:
                    mid_zs = [
                        round(max(3.2, math.ceil((t[4] + 0.55) / 4.0) * 4.0), 2)
                        for t in tile_coords if t[1] == 1
                    ]
                    if mid_zs:
                        tz = max(tz, min(mid_zs) - 4.0)
                tile_z_map[(ix, iy)] = (wx, wy, tz)

            patch_bldgs = 0
            patch_tiles_placed = 0
            patch_enterables = 0
            patch_z_vals: list[float] = []

            # Optional Parametric Stepped-Terrace Vista Layout (e.g. hillside patch overlooking valley/skyline!)
            vista_handled: set[tuple[int, int]] = set()
            if patch.vista_terrace and patch.tier == 1 and (1, 1) in tile_z_map and (2, 1) in tile_z_map:
                patch_bldgs, patch_enterables, vista_handled = self._build_vista_terrace_showcase(
                    arch, patch, tile_z_map, pal, plinth_pal, theme, band_key, enterable_placer, alley_gen, natural_terrain_z_fn
                )
                for ij in vista_handled:
                    patch_z_vals.append(tile_z_map[ij][2])
                    patch_tiles_placed += 1

            for ix, iy, wx, wy, nz in tile_coords:
                if (ix, iy) in vista_handled:
                    continue
                _, _, tz = tile_z_map[(ix, iy)]
                patch_z_vals.append(tz)
                patch_tiles_placed += 1
                is_plaza = ((ix, iy) == plaza_ij)
                is_ent_tile = ((ix, iy) in ent_tile_ijs)
                tile_rot = patch.yaw_deg + [0.0, 90.0, 180.0, -90.0][(p_idx + ix * 3 + iy * 5) % 4]

                # Compute yaw so an enterable building's -Y doorway faces straight toward the central patch plaza!
                ang_to_plaza = math.degrees(math.atan2(center_tile[3] - wy, center_tile[2] - wx))
                # Snap cleanly to nearest 90° increment in patch's local grid frame!
                rel_a = (ang_to_plaza + 90.0 - patch.yaw_deg) % 360.0
                ent_yaw = (patch.yaw_deg + round(rel_a / 90.0) * 90.0) % 360.0

                if patch.tier == 1:
                    # --- TIER 1: LARGE NEIGHBORHOOD TERRACE (48 m interlocking paved plinths, -14 m skirts!) ---
                    if hasattr(arch, "occ"):
                        arch.occ.add(wx, wy, 23.0)
                    min_cnz = min(
                        natural_terrain_z_fn(wx + ox, wy + oy)
                        for ox, oy in ((-22.0, -22.0), (22.0, -22.0), (-22.0, 22.0), (22.0, 22.0))
                    )
                    if tz - min_cnz > 12.2:
                        arch.place("urb_city_block_plinth_48m", wx, wy, tz - 10.0, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)

                    if is_plaza and patch.bridgehead:
                        arch.place("urb_transit_hub_plaza_48m", wx, wy, tz, yaw=patch.yaw_deg, palette=pal, ring=3, district=patch.district, is_building=True, building_weight=2, band=band_key)
                        shx, shy = _l2w(-14.0, -14.0, (wx, wy), patch.yaw_deg)
                        arch.place("mktr_platform_bench_and_shelter_6m", shx, shy, tz + 0.22, yaw=patch.yaw_deg, palette=pal, ring=3, district=patch.district)
                        patch_bldgs += 2
                    elif is_plaza:
                        arch.place("urb_city_block_plinth_48m", wx, wy, tz, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
                        arch.place("gw_plaza_courtyard_tile_16m", wx, wy, tz + 0.22, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
                        # Rich `mkst_*` Urban Streetscape plaza dressing across EVERY Tier-1 neighborhood terrace!
                        for pid_p, ox, oy, dz_p, ryaw_p, sc_p in (
                            ("mkst_solar_shade_pergola_6m",          -12.5, +12.5,  0.0,   0.0, 0.98),
                            ("mkst_cafe_bistro_patio_set_3m",        -12.5,  +9.2,  0.0,   0.0, 0.96),
                            ("mkst_terraced_amphitheater_bench_6m",  +12.0, -13.0,  0.0, 180.0, 0.96),
                            ("mkst_street_food_synth_cart_3m",       +12.5, +11.0,  0.0, -90.0, 0.96),
                            ("mkst_neighborhood_holo_map_kiosk_3m",  -14.0,  -4.0,  0.0,  90.0, 0.96),
                            ("mkst_parcel_drop_locker_bank_4m",      +14.5,  +2.0,  0.0, -90.0, 0.94),
                            ("mkst_civic_water_fountain_dispenser_2m", 0.0, -13.5,  0.0, 180.0, 0.98),
                            ("mkst_tree_grate_planter_bed_4m",       -13.5, -13.5,  0.0,  20.0, 0.96),
                            ("mkst_tree_grate_planter_bed_4m",       +13.5, +14.0,  0.0, -25.0, 0.96),
                            ("mkst_tall_civic_streetlamp_7m",        +13.0,  -7.0,  0.0,   0.0, 0.98),
                            ("mkst_recessed_trench_drain_grate_4m",   -4.5,   0.0, -0.19,  0.0, 1.00),
                            ("mktr_platform_bench_and_shelter_6m",   -14.0,  +4.5,  0.0,  90.0, 0.95),
                        ):
                            tp = _l2w(ox, oy, (wx, wy), patch.yaw_deg)
                            arch.place(pid_p, tp[0], tp[1], tz + 0.22 + dz_p, yaw=(patch.yaw_deg + ryaw_p) % 360.0, scale=sc_p, palette=pal, ring=3, district=patch.district)
                            alley_gen._track_prop(pid_p)
                        if patch.style == "alpine":
                            arch.place("ard_botanical_conservatory_dome_18m", wx, wy, tz + 0.22, yaw=patch.yaw_deg, scale=0.92, palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                            patch_bldgs += 1
                        elif is_desert:
                            arch.place("mkst_kinetic_plaza_wind_sculpture_5m", wx, wy, tz + 0.22, yaw=patch.yaw_deg, scale=1.05, palette=pal, ring=3, district=patch.district)
                            alley_gen._track_prop("mkst_kinetic_plaza_wind_sculpture_5m")
                        else:
                            arch.place("st2_civic_plaza_monument_16m", wx, wy, tz + 0.22, yaw=patch.yaw_deg, scale=0.82, palette=pal, ring=3, district=patch.district)
                    elif is_ent_tile:
                        # Procedural Walkable Back-Alley + Enterable Variant Building + Hillside Townhome!
                        arch.place("urb_city_block_plinth_48m", wx, wy, tz, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
                        # Internal procedural back-alley slicing through this Tier 1 neighborhood block!
                        for alx in (-15.0, +15.0):
                            ax, ay = _l2w(alx, 0.0, (wx, wy), patch.yaw_deg)
                            arch.place("urb_back_alley_16m", ax, ay, tz + 0.22, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
                            alley_gen.stats.alley_segments += 1
                        alley_gen.stats.procedural_back_alleys += 1
                        alley_gen.stats.alleys_by_district[patch.district] = alley_gen.stats.alleys_by_district.get(patch.district, 0) + 1
                        alley_gen.dress_alley_segment(arch, wx, wy, tz + 0.22, patch.yaw_deg, theme=theme, district=patch.district, length_m=24.0, half_width_m=2.6, ring=3, palette=pal)

                        e1x, e1y = _l2w(-2.0, +13.0, (wx, wy), patch.yaw_deg)
                        enterable_placer.place_variant(
                            arch, e1x, e1y, tz + 0.22, patch.yaw_deg,
                            district=patch.district, theme=theme,
                            archetype_ids=ent_pool, max_footprint_m=26.0, scale=0.92,
                            ring=3, band=band_key, patch_id=patch.patch_id,
                            add_portal_npc=(patch_enterables == 0), add_interior_light=True,
                            palette_override=ent_pal_ovr,
                        )
                        patch_enterables += 1
                        patch_bldgs += 2
                        # Opposite flank: Sci-Fi Hillside Terrace Townhomes or Container Flats!
                        h2x, h2y = _l2w(+2.0, -13.0, (wx, wy), patch.yaw_deg)
                        h2_pid = "cdi2_modular_container_flats_32m" if patch.style in ("foundry", "desert_refinery", "desert_slum") else "cdi3_hillside_terrace_townhomes_24m"
                        arch.place(
                            h2_pid, h2x, h2y, tz + 0.22,
                            yaw=(patch.yaw_deg + 180.0) % 360.0,
                            scale=0.78 if "32m" in h2_pid else 0.92,
                            palette=pal, ring=3, district=patch.district,
                            is_building=True, building_weight=2, band=band_key,
                        )
                        patch_bldgs += 2
                    else:
                        h = (p_idx * 31 + ix * 17 + iy * 13) % 100
                        if patch.style in ("foundry", "desert_refinery", "desert_slum"):
                            d_pal = pal if is_desert else "arden_industrial_gritty"
                            house_pool = desert_slum_houses if is_desert else foundry_houses
                            if is_desert:
                                # Authentic 1–3 story Mos Eisley adobe/shanty clusters (ZERO tall corporate midrises!)
                                arch.place("urb_city_block_plinth_48m", wx, wy, tz, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
                                for ox, oy, sr in ((-11.0, -10.5, 0.0), (+11.0, -10.0, 90.0), (-10.0, +11.0, 180.0), (+10.5, +10.5, -90.0)):
                                    sp = _l2w(ox, oy, (wx, wy), patch.yaw_deg)
                                    arch.place(self.rng.choice(house_pool), sp[0], sp[1], tz + 0.22, yaw=(tile_rot + sr) % 360.0, scale=self.rng.uniform(0.90, 1.08), palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                                    patch_bldgs += 1
                            elif h < 38:
                                arch.place("urb_city_block_plinth_48m", wx, wy, tz, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
                                cdi_p = self.rng.choice(["cdi2_weathered_foundry_brewery_32m", "cdi2_modular_container_flats_32m", "cdi3_underworld_noodle_alley_block_24m", "cdi_brutalist_concrete_tenement_32m", "cdi_sawtooth_workshop_lofts_32m"])
                                arch.place(cdi_p, wx, wy, tz + 0.22, yaw=tile_rot, scale=self.rng.uniform(0.90, 1.06), palette=d_pal, ring=3, district=patch.district, is_building=True, building_weight=3, band=band_key)
                                patch_bldgs += 3
                            elif h < 64:
                                arch.place("urb_courtyard_block_48m", wx, wy, tz, yaw=tile_rot, palette=d_pal, ring=3, district=patch.district, is_building=True, building_weight=4, band=band_key)
                                patch_bldgs += 4
                            else:
                                arch.place("urb_city_block_plinth_48m", wx, wy, tz, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
                                for ox, oy, sr in ((-11.0, -10.5, 0.0), (+11.0, -10.0, 90.0), (-10.0, +11.0, 180.0), (+10.5, +10.5, -90.0)):
                                    sp = _l2w(ox, oy, (wx, wy), patch.yaw_deg)
                                    arch.place(self.rng.choice(house_pool), sp[0], sp[1], tz + 0.22, yaw=(tile_rot + sr) % 360.0, scale=self.rng.uniform(0.92, 1.12), palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                                    patch_bldgs += 1
                        elif patch.style in ("desert_oasis", "desert_mesa", "desert_bazaar"):
                            # Low-slung 1–3 story Tatooine/Mos Eisley adobe clusters & bazaar terraces!
                            arch.place("urb_city_block_plinth_48m", wx, wy, tz, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
                            for ox, oy, sr in ((-11.0, -10.0, 0.0), (+11.0, -10.0, 90.0), (-10.0, +11.0, 180.0), (+11.0, +10.0, -90.0)):
                                sp = _l2w(ox, oy, (wx, wy), patch.yaw_deg)
                                arch.place(self.rng.choice(desert_civic_big if sr in (0.0, 180.0) else desert_civic_sm), sp[0], sp[1], tz + 0.22, yaw=(tile_rot + sr) % 360.0, scale=self.rng.uniform(0.88, 1.04), palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                                patch_bldgs += 1
                        elif patch.style == "cove":
                            if h < 38:
                                arch.place("urb_city_block_plinth_48m", wx, wy, tz, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
                                cdi_p = self.rng.choice(["cdi3_hillside_terrace_townhomes_24m", "cdi3_harbor_maritime_guildhouse_28m", "cdi_sawtooth_workshop_lofts_32m", "cdi_civic_library_pavilion_32m"])
                                arch.place(cdi_p, wx, wy, tz + 0.22, yaw=tile_rot, scale=0.96, palette=pal, ring=3, district=patch.district, is_building=True, building_weight=3, band=band_key)
                                patch_bldgs += 3
                            elif h < 60:
                                arch.place("urb_courtyard_block_48m", wx, wy, tz, yaw=tile_rot, palette=pal, ring=3, district=patch.district, is_building=True, building_weight=4, band=band_key)
                                patch_bldgs += 4
                            else:
                                arch.place("urb_city_block_plinth_48m", wx, wy, tz, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
                                for ox, oy, sr in ((-11.0, -10.0, 0.0), (+11.0, -10.0, 90.0), (-10.0, +11.0, 180.0), (+11.0, +10.5, -90.0)):
                                    sp = _l2w(ox, oy, (wx, wy), patch.yaw_deg)
                                    arch.place(self.rng.choice(cove_houses), sp[0], sp[1], tz + 0.22, yaw=(tile_rot + sr) % 360.0, scale=self.rng.uniform(0.92, 1.10), palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                                    patch_bldgs += 1
                        elif patch.style == "alpine":
                            if h < 46:
                                arch.place("urb_city_block_plinth_48m", wx, wy, tz, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
                                cdi_p = self.rng.choice(["cdi3_hillside_terrace_townhomes_24m", "cdi2_botanical_greenhouse_tower_32m", "cdi2_cantilever_research_lab_32m", "cdi_stepped_terrace_apartments_32m", "cdi_civic_library_pavilion_32m"])
                                arch.place(cdi_p, wx, wy, tz + 0.22, yaw=tile_rot, scale=0.96, palette=pal, ring=3, district=patch.district, is_building=True, building_weight=3, band=band_key)
                                patch_bldgs += 3
                            elif h < 70:
                                arch.place("urb_courtyard_block_48m", wx, wy, tz, yaw=tile_rot, palette=pal, ring=3, district=patch.district, is_building=True, building_weight=4, band=band_key)
                                patch_bldgs += 4
                            else:
                                arch.place("urb_city_block_plinth_48m", wx, wy, tz, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
                                for ox, oy, sr in ((-10.5, -9.5, 0.0), (+10.5, +9.5, 180.0), (+10.5, -10.0, 90.0)):
                                    sp = _l2w(ox, oy, (wx, wy), patch.yaw_deg)
                                    arch.place(self.rng.choice(alpine_houses), sp[0], sp[1], tz + 0.22, yaw=(tile_rot + sr) % 360.0, scale=self.rng.uniform(0.90, 1.06), palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                                    patch_bldgs += 1
                        else:
                            if h < 40:
                                arch.place("urb_city_block_plinth_48m", wx, wy, tz, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
                                cdi_p = self.rng.choice(["cdi3_hillside_terrace_townhomes_24m", "cdi3_skybridge_arcade_galleria_28m", "cdi2_artdeco_residential_crescent_32m", "cdi2_botanical_greenhouse_tower_32m", "cdi_stepped_terrace_apartments_32m", "cdi_civic_library_pavilion_32m"])
                                arch.place(cdi_p, wx, wy, tz + 0.22, yaw=tile_rot, scale=self.rng.uniform(0.92, 1.06), palette=pal, ring=3, district=patch.district, is_building=True, building_weight=3, band=band_key)
                                patch_bldgs += 3
                            elif h < 64:
                                arch.place("urb_courtyard_block_48m", wx, wy, tz, yaw=tile_rot, palette=pal, ring=3, district=patch.district, is_building=True, building_weight=4, band=band_key)
                                patch_bldgs += 4
                            elif h < 78:
                                arch.place("urb_commercial_galleria_48m", wx, wy, tz, yaw=tile_rot, palette=pal, ring=3, district=patch.district, is_building=True, building_weight=3, band=band_key)
                                patch_bldgs += 3
                            else:
                                arch.place("urb_city_block_plinth_48m", wx, wy, tz, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
                                for ox, oy, sr in ((-11.0, -10.0, 0.0), (+11.0, -10.0, 90.0), (-10.0, +11.0, 180.0), (+11.0, +10.0, -90.0)):
                                    sp = _l2w(ox, oy, (wx, wy), patch.yaw_deg)
                                    arch.place(self.rng.choice(civic_houses_big if sr in (0.0, 180.0) else civic_houses_sm), sp[0], sp[1], tz + 0.22, yaw=(tile_rot + sr) % 360.0, scale=self.rng.uniform(0.88, 1.04), palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                                    patch_bldgs += 1

                else:
                    # --- TIER 2 (MID-RING URBAN VILLAGE) & TIER 3 (OUTER HAMLET ENCLAVE) ---
                    if hasattr(arch, "occ"):
                        arch.occ.add(wx, wy, 12.5)
                    arch.place("gw_concrete_terrace_pad_24m", wx, wy, tz, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
                    min_cnz = min(
                        natural_terrain_z_fn(wx + ox, wy + oy)
                        for ox, oy in ((-11.0, -11.0), (11.0, -11.0), (-11.0, 11.0), (11.0, 11.0))
                    )
                    if tz - min_cnz > 6.2:
                        arch.place("gw_concrete_terrace_pad_24m", wx, wy, tz - 5.5, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)

                    if is_plaza:
                        arch.place("gw_plaza_courtyard_tile_16m", wx, wy, tz + 0.05, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
                        for pid_q, ox, oy, ryaw_q, sc_q in (
                            ("mkst_solar_shade_pergola_6m",          -5.5, +6.2,   0.0, 0.88),
                            ("mkst_cafe_bistro_patio_set_3m",        -5.5, +3.6,   0.0, 0.88),
                            ("mkst_tall_civic_streetlamp_7m",        +6.6, +6.2,   0.0, 0.94),
                            ("mkst_street_food_synth_cart_3m",       +5.8, -5.8, 180.0, 0.90),
                            ("mkst_civic_water_fountain_dispenser_2m", 0.0, -6.4, 180.0, 0.92),
                            ("mkst_tree_grate_planter_bed_4m",       -6.5, -6.2,  25.0, 0.86),
                            ("mkst_neighborhood_holo_map_kiosk_3m",  +6.8, +0.5, -90.0, 0.90),
                        ):
                            tp = _l2w(ox, oy, (wx, wy), patch.yaw_deg)
                            arch.place(pid_q, tp[0], tp[1], tz + 0.84, yaw=(patch.yaw_deg + ryaw_q) % 360.0, scale=sc_q, palette=pal, ring=3, district=patch.district)
                            alley_gen._track_prop(pid_q)
                        if patch.tier == 2:
                            sh_p = _l2w(+6.5, -5.5, (wx, wy), patch.yaw_deg)
                            arch.place("mktr_platform_bench_and_shelter_6m", sh_p[0], sh_p[1], tz + 0.84, yaw=(patch.yaw_deg + 90.0) % 360.0, scale=0.88, palette=pal, ring=3, district=patch.district)
                    elif is_ent_tile:
                        # EVERY Tier 2 & Tier 3 patch gets real enterable Corner Cafes, Walk-In Apartments, Clinics, Diners facing the courtyard!
                        enterable_placer.place_variant(
                            arch, wx, wy, tz + 0.82, ent_yaw,
                            district=patch.district, theme=theme,
                            archetype_ids=ent_pool, max_footprint_m=18.5,
                            scale=0.92, ring=3, band=band_key, patch_id=patch.patch_id,
                            add_portal_npc=(patch_enterables == 0 and patch.tier == 2),
                            add_interior_light=True,
                            palette_override=ent_pal_ovr,
                        )
                        patch_enterables += 1
                        patch_bldgs += 2
                    else:
                        h = (p_idx * 41 + ix * 19 + iy * 23) % 100
                        if patch.style in ("foundry", "desert_refinery", "desert_slum"):
                            d_pal = pal if is_desert else "arden_industrial_gritty"
                            house_pool = desert_slum_houses if is_desert else foundry_houses
                            if is_desert:
                                p1 = _l2w(-5.4, -3.4, (wx, wy), patch.yaw_deg)
                                p2 = _l2w(+5.4, +3.4, (wx, wy), patch.yaw_deg)
                                arch.place(self.rng.choice(house_pool), p1[0], p1[1], tz + 0.82, yaw=tile_rot, scale=0.98, palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                                arch.place(self.rng.choice(house_pool), p2[0], p2[1], tz + 0.82, yaw=(tile_rot + 90.0) % 360.0, scale=0.94, palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                                patch_bldgs += 2
                            elif h < 34 and patch.tier == 2:
                                cdi_f = self.rng.choice(["cdi2_modular_container_flats_32m", "cdi3_underworld_noodle_alley_block_24m", "cdi_sawtooth_workshop_lofts_32m"])
                                arch.place(cdi_f, wx, wy, tz + 0.82, yaw=tile_rot, scale=0.72 if "32m" in cdi_f else 0.86, palette=d_pal, ring=3, district=patch.district, is_building=True, building_weight=2, band=band_key)
                                patch_bldgs += 2
                            elif h < 60:
                                arch.place(self.rng.choice(["st2_cargo_customs_warehouse_28m", "sh3_cliff_terrace_bazaar_16m", "sh3_cantina_vault_shell_16m"]), wx, wy, tz + 0.82, yaw=tile_rot, scale=self.rng.uniform(0.92, 1.12), palette=pal, ring=3, district=patch.district, is_building=True, building_weight=2, band=band_key)
                                patch_bldgs += 2
                            else:
                                p1 = _l2w(-5.4, -3.4, (wx, wy), patch.yaw_deg)
                                p2 = _l2w(+5.4, +3.4, (wx, wy), patch.yaw_deg)
                                arch.place(self.rng.choice(house_pool), p1[0], p1[1], tz + 0.82, yaw=tile_rot, scale=1.02, palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                                arch.place(self.rng.choice(house_pool), p2[0], p2[1], tz + 0.82, yaw=(tile_rot + 90.0) % 360.0, scale=0.98, palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                                patch_bldgs += 2
                        elif patch.style in ("desert_oasis", "desert_mesa", "desert_bazaar"):
                            if h < 48:
                                arch.place(self.rng.choice(desert_civic_big), wx, wy, tz + 0.82, yaw=tile_rot, scale=self.rng.uniform(0.90, 1.04), palette=pal, ring=3, district=patch.district, is_building=True, building_weight=2, band=band_key)
                                patch_bldgs += 2
                            else:
                                p1 = _l2w(-5.4, -3.0, (wx, wy), patch.yaw_deg)
                                p2 = _l2w(+5.4, +3.2, (wx, wy), patch.yaw_deg)
                                arch.place(self.rng.choice(desert_civic_sm), p1[0], p1[1], tz + 0.82, yaw=tile_rot, scale=0.98, palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                                arch.place(self.rng.choice(desert_civic_sm), p2[0], p2[1], tz + 0.82, yaw=(tile_rot + 90.0) % 360.0, scale=0.94, palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                                patch_bldgs += 2
                        elif patch.style == "cove":
                            if h < 32 and patch.tier == 2:
                                cdi_c = self.rng.choice(["cdi3_hillside_terrace_townhomes_24m", "cdi_sawtooth_workshop_lofts_32m", "cdi_civic_library_pavilion_32m"])
                                arch.place(cdi_c, wx, wy, tz + 0.82, yaw=tile_rot, scale=0.86 if "24m" in cdi_c else 0.70, palette=pal, ring=3, district=patch.district, is_building=True, building_weight=2, band=band_key)
                                patch_bldgs += 2
                            elif h < 58:
                                arch.place(self.rng.choice(["st2_arcade_townhouse_wide_20m", "st2_trade_guildhall_32m", "ard_crew_habitat_terrace_18m"]), wx, wy, tz + 0.82, yaw=tile_rot, scale=self.rng.uniform(0.96, 1.12), palette=pal, ring=3, district=patch.district, is_building=True, building_weight=2, band=band_key)
                                patch_bldgs += 2
                            else:
                                p1 = _l2w(-5.4, -3.2, (wx, wy), patch.yaw_deg)
                                p2 = _l2w(+5.4, +3.2, (wx, wy), patch.yaw_deg)
                                arch.place(self.rng.choice(cove_houses), p1[0], p1[1], tz + 0.82, yaw=tile_rot, scale=1.02, palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                                arch.place(self.rng.choice(cove_houses), p2[0], p2[1], tz + 0.82, yaw=(tile_rot + 90.0) % 360.0, scale=0.98, palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                                patch_bldgs += 2
                        elif patch.style == "alpine":
                            if h < 36 and patch.tier == 2:
                                cdi_a = self.rng.choice(["cdi3_hillside_terrace_townhomes_24m", "cdi_stepped_terrace_apartments_32m", "cdi_civic_library_pavilion_32m"])
                                arch.place(cdi_a, wx, wy, tz + 0.82, yaw=tile_rot, scale=0.88 if "24m" in cdi_a else 0.72, palette=pal, ring=3, district=patch.district, is_building=True, building_weight=2, band=band_key)
                                patch_bldgs += 2
                            elif h < 62:
                                arch.place(self.rng.choice(["ard_crew_habitat_terrace_18m", "ard_botanical_conservatory_dome_18m", "ard_cantilever_research_pavilion_32m"]), wx, wy, tz + 0.82, yaw=tile_rot, scale=0.96, palette=pal, ring=3, district=patch.district, is_building=True, building_weight=2, band=band_key)
                                patch_bldgs += 2
                            else:
                                p1 = _l2w(-5.2, -3.0, (wx, wy), patch.yaw_deg)
                                p2 = _l2w(+5.2, +3.0, (wx, wy), patch.yaw_deg)
                                arch.place("ard_crew_habitat_terrace_18m", p1[0], p1[1], tz + 0.82, yaw=tile_rot, scale=0.90, palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                                arch.place("hs3_geodesic_agri_dome_14m", p2[0], p2[1], tz + 0.82, yaw=tile_rot + 45.0, scale=0.94, palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                                patch_bldgs += 2
                        else:
                            if h < 34 and patch.tier == 2:
                                cdi_v = self.rng.choice(["cdi3_hillside_terrace_townhomes_24m", "cdi_stepped_terrace_apartments_32m", "cdi_civic_library_pavilion_32m"])
                                arch.place(cdi_v, wx, wy, tz + 0.82, yaw=tile_rot, scale=0.88 if "24m" in cdi_v else 0.72, palette=pal, ring=3, district=patch.district, is_building=True, building_weight=2, band=band_key)
                                patch_bldgs += 2
                            elif h < 60:
                                arch.place(self.rng.choice(["st2_arcade_townhouse_wide_20m", "ard_crew_habitat_terrace_18m", "st2_trade_guildhall_32m"]), wx, wy, tz + 0.82, yaw=tile_rot, scale=self.rng.uniform(0.96, 1.12), palette=pal, ring=3, district=patch.district, is_building=True, building_weight=2, band=band_key)
                                patch_bldgs += 2
                            else:
                                p1 = _l2w(-5.4, -3.0, (wx, wy), patch.yaw_deg)
                                p2 = _l2w(+5.4, +3.2, (wx, wy), patch.yaw_deg)
                                arch.place(self.rng.choice(civic_houses_sm), p1[0], p1[1], tz + 0.82, yaw=tile_rot, scale=1.02, palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                                arch.place(self.rng.choice(civic_houses_sm), p2[0], p2[1], tz + 0.82, yaw=(tile_rot + 90.0) % 360.0, scale=0.98, palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                                patch_bldgs += 2

            # Automatically connect ALL stepped elevation transitions inside this patch with `gw_concrete_grand_stairs_8m` / ramps!
            stairs_here = alley_gen.connect_stepped_terraces_with_stairs(
                arch, tile_z_map,
                pitch_m=pitch, palette=plinth_pal, district=patch.district, ring=3,
                prefer_ramp=(patch.style == "foundry"), max_stairs=4,
            )

            lcol = [1.0, 0.56, 0.20] if patch.style == "foundry" else ([0.62, 0.90, 1.0] if patch.style == "alpine" else [1.0, 0.82, 0.48])
            avg_z = sum(patch_z_vals) / max(1, len(patch_z_vals))
            arch.add_light("patch_plaza_lamp", patch.cx, patch.cy, avg_z + 14.0, lcol, 38000 if patch.tier == 1 else 22000, 48.0 if patch.tier == 1 else 32.0)

            reports.append({
                "patch_id": patch.patch_id,
                "tier": patch.tier,
                "style": patch.style,
                "shape": patch.shape,
                "district": patch.district,
                "centre": [round(patch.cx, 1), round(patch.cy, 1), round(avg_z, 1)],
                "yaw_deg": patch.yaw_deg,
                "span_m": [round(patch.nx * pitch, 1), round(patch.ny * pitch, 1)],
                "paved_tiles": patch_tiles_placed,
                "buildings": patch_bldgs,
                "enterables": patch_enterables,
                "stairs_and_ramps": stairs_here,
                "bridgehead": patch.bridgehead,
                "vista_terrace": patch.vista_terrace,
            })

        return reports

    def _build_vista_terrace_showcase(
        self,
        arch: Any,
        patch: PatchSpec,
        tile_z_map: dict[tuple[int, int], tuple[float, float, float]],
        pal: str,
        plinth_pal: str,
        theme: str,
        band_key: str,
        enterable_placer: Any,
        alley_gen: Any,
        natural_terrain_z_fn: Callable[[float, float], float],
    ) -> tuple[int, int, set[tuple[int, int]]]:
        """Parametric stepped hillside terrace neighborhood street layout for any sloping Tier-1 `vista_terrace` patch!
        Creates an open paved central terrace promenade stepping down via `gw_concrete_grand_stairs_8m` flanked by
        enterable Corner Cafe & Walk-In Apartment + Hillside Terrace Townhomes + warm streetlamps + olive planters,
        leaving a dramatic scenic overlook vista on the downhill side!"""
        handled: set[tuple[int, int]] = set()
        bldgs = 0
        ents = 0

        # Lay clean interlocked plinths across the central vista cells (ix in 1..2, iy in 0..2)
        focus_cells = [(1, 1), (2, 1), (1, 0), (2, 0), (1, 2), (2, 2)]
        for ij in focus_cells:
            if ij not in tile_z_map:
                continue
            wx, wy, tz = tile_z_map[ij]
            if hasattr(arch, "occ"):
                arch.occ.add(wx, wy, 23.0)
            arch.place("urb_city_block_plinth_48m", wx, wy, tz, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
            min_cnz = min(
                natural_terrain_z_fn(wx + ox, wy + oy)
                for ox, oy in ((-22.0, -22.0), (22.0, -22.0), (-22.0, 22.0), (22.0, 22.0))
            )
            if tz - min_cnz > 12.2:
                arch.place("urb_city_block_plinth_48m", wx, wy, tz - 10.0, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
            handled.add(ij)

        # Middle terrace elevation (shared across (1,1) and (2,1))!
        # Note: `gw_plaza_courtyard_tile_16m` top surface is Z=0.0, whereas `urb_city_block_plinth_48m` curbs reach Z=+0.25 ->
        # placing courtyard pavers at `mid_z + 0.28` seals the plinth seam & storm drains 100% cleanly with ZERO z-fighting!
        mid_z = tile_z_map[(1, 1)][2]
        surf_mid = mid_z + 0.28
        lo_z = tile_z_map[(1, 0)][2] if (1, 0) in tile_z_map else (mid_z - 4.0)
        surf_lo = lo_z + 0.28
        hi_z = tile_z_map[(1, 2)][2] if (1, 2) in tile_z_map else (mid_z + 4.0)

        # Seamless paved stone courtyard covering the full terrace street (`lx in -16..+16, ly in -16..+16`)!
        for plx in (-16.0, 0.0, +16.0):
            for ply in (-16.0, 0.0, +16.0):
                px, py = _l2w(plx, ply, (patch.cx, patch.cy), patch.yaw_deg)
                arch.place("gw_plaza_courtyard_tile_16m", px, py, surf_mid, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
        # Lower overlook terrace paving (`iy = 0`, centered at lx = -16..+16, ly = -44)
        for plx in (-16.0, 0.0, +16.0):
            px, py = _l2w(plx, -44.0, (patch.cx, patch.cy), patch.yaw_deg)
            arch.place("gw_plaza_courtyard_tile_16m", px, py, surf_lo, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)

        # 1. WEST FLANK OF PAVED TERRACE STREET (`lx = -18.0`, yaw = patch.yaw + 90 -> -Y portal faces EAST straight onto the street!)
        #    A. Open Enterable Corner Cafe & Bakery (`cdi3_interior_corner_cafe_bakery_16m`)
        is_desert = patch.style.startswith("desert_")
        ent_pal_ovr = pal if is_desert else None
        cfx, cfy = _l2w(-18.5, +4.0, (patch.cx, patch.cy), patch.yaw_deg)
        enterable_placer.place_variant(
            arch, cfx, cfy, surf_mid, (patch.yaw_deg + 90.0) % 360.0,
            district=patch.district, theme=theme if is_desert else "neighborhood_cozy",
            archetype_ids=["cdi3_interior_corner_cafe_bakery_16m"],
            ring=3, band=band_key, patch_id=patch.patch_id,
            add_portal_npc=True, add_interior_light=True,
            palette_override=ent_pal_ovr,
        )
        ents += 1
        bldgs += 2

        #    B. Hillside Terrace Townhomes (or Desert Adobe Cliff Bazaar & Windcatcher Tower!) flanking NW
        th1x, th1y = _l2w(-22.0, +42.0, (patch.cx, patch.cy), patch.yaw_deg)
        arch.place(
            "sh3_cliff_terrace_bazaar_16m" if is_desert else "cdi3_hillside_terrace_townhomes_24m",
            th1x, th1y, hi_z + 0.22, yaw=patch.yaw_deg, scale=1.05 if is_desert else 1.0,
            palette=pal, ring=3, district=patch.district, is_building=True, building_weight=2 if is_desert else 3, band=band_key,
        )
        bldgs += 2 if is_desert else 3

        # 2. EAST FLANK OF PAVED TERRACE STREET (`lx = +18.5`, yaw = patch.yaw - 90 -> -Y portal faces WEST straight onto the street!)
        #    A. Open Enterable Walk-In Apartment Block (`cdi3_interior_walkin_apartment_block_18m`)
        apx, apy = _l2w(+18.5, +2.0, (patch.cx, patch.cy), patch.yaw_deg)
        enterable_placer.place_variant(
            arch, apx, apy, surf_mid, (patch.yaw_deg - 90.0) % 360.0,
            district=patch.district, theme=theme if is_desert else "neighborhood_cozy",
            archetype_ids=["cdi3_interior_walkin_apartment_block_18m"],
            ring=3, band=band_key, patch_id=patch.patch_id,
            add_portal_npc=True, add_interior_light=True,
            palette_override=ent_pal_ovr,
        )
        ents += 1
        bldgs += 2

        #    B. Lower SE Terrace Flanking Building (Adobe Cantina Vault / Hillside Townhomes!)
        th2x, th2y = _l2w(+28.0, -48.0, (patch.cx, patch.cy), patch.yaw_deg)
        arch.place(
            "sh3_cantina_vault_shell_16m" if is_desert else "cdi3_hillside_terrace_townhomes_24m",
            th2x, th2y, lo_z + 0.22, yaw=(patch.yaw_deg - 90.0) % 360.0, scale=1.02 if is_desert else 0.98,
            palette=pal, ring=3, district=patch.district, is_building=True, building_weight=2 if is_desert else 3, band=band_key,
        )
        bldgs += 2 if is_desert else 3

        #    C. Upper NE Flanking Building (Adobe Windcatcher + Bazaar Vault / Hillside Townhomes!)
        th3x, th3y = _l2w(+22.0, +44.0, (patch.cx, patch.cy), patch.yaw_deg)
        arch.place(
            "sh3_windcatcher_adobe_tower_16m" if is_desert else "cdi3_hillside_terrace_townhomes_24m",
            th3x, th3y, hi_z + 0.22, yaw=patch.yaw_deg, scale=1.0,
            palette=pal, ring=3, district=patch.district, is_building=True, building_weight=2 if is_desert else 3, band=band_key,
        )
        bldgs += 2 if is_desert else 3
        if is_desert:
            # Add iconic Tatooine moisture vaporator, grounded salvage stall & domed cistern framing the desert mesa vista
            # (ZERO unanchored overhead canopies hovering over the open downhill canyon vista!)
            for pid_d, dlx, dly, dz_d, dyaw in (
                ("sh2_bazaar_salvage_stall_4m",     -11.2, -13.0, surf_mid,       +90.0),
                ("hs3_atmo_moisture_spire_18m",     +26.0, -24.0, lo_z + 0.22,     30.0),
                ("sh2_moisture_cistern_cluster",    -22.0, -24.0, surf_mid,       +15.0),
                ("sh2_salvage_dome_roof_4m",        -26.0, -38.0, lo_z + 0.22,     45.0),
            ):
                dx_w, dy_w = _l2w(dlx, dly, (patch.cx, patch.cy), patch.yaw_deg)
                arch.place(pid_d, dx_w, dy_w, dz_d, yaw=(patch.yaw_deg + dyaw) % 360.0, scale=1.0, palette=pal, ring=3, district=patch.district)

        #    D. Lower SW Enterable Medbay Clinic / Tech Shop tucked neatly at `lx = -32.0, ly = -52.0` (keeps central-SW skyline vista 100% OPEN!)
        m3x, m3y = _l2w(-36.0, -52.0, (patch.cx, patch.cy), patch.yaw_deg)
        enterable_placer.place_variant(
            arch, m3x, m3y, lo_z + 0.22, (patch.yaw_deg + 90.0) % 360.0,
            district=patch.district, theme=theme if is_desert else "neighborhood_cozy",
            archetype_ids=["cdi_interior_tech_market_shop_16m"],
            ring=3, band=band_key, patch_id=patch.patch_id,
            add_interior_light=True,
            palette_override=ent_pal_ovr,
        )
        ents += 1
        bldgs += 2

        # 3. MONUMENTAL STEPPED GRAND STAIRS (`gw_concrete_grand_stairs_8m` + `mkst_hillside_stair_railing_flight_4m`!) CONNECTING ALL LEVELS!
        #    - Lower Flight: ascends from `surf_lo` (`ly = -33`) NORTH (+Y -> yaw = patch.yaw + 90°) up to `surf_mid` (`ly = -21`)!
        st_lo_x, st_lo_y = _l2w(0.0, -27.2, (patch.cx, patch.cy), patch.yaw_deg)
        arch.place("gw_concrete_grand_stairs_8m", st_lo_x, st_lo_y, surf_lo - 0.02, yaw=(patch.yaw_deg + 90.0) % 360.0, scale=1.0, palette=plinth_pal, ring=3, district=patch.district)
        alley_gen.stats.hillside_stairs_placed += 1
        #    - Flanking illuminated titanium-and-glass `mkst_hillside_stair_railing_flight_4m` pedestrian stairways
        #      supported by solid `gw_concrete_terrace_pad_12m` mid-landings (top at surf_lo + 2.00 -> ZERO floating!)
        for fl_sgn in (-1.0, +1.0):
            # Solid mid-landing terrace pad (`top = surf_lo + 2.00`, `-6m` skirt into earth, clear of central grand stairs!)
            plx_m, ply_m = _l2w(fl_sgn * 13.4, -28.0, (patch.cx, patch.cy), patch.yaw_deg)
            arch.place("gw_concrete_terrace_pad_12m", plx_m, ply_m, surf_lo + 1.15, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
            # Lower half (`surf_lo` -> `surf_lo + 2.00` at scale=1.25; climbs along +Y -> yaw = patch.yaw!)
            s1x, s1y = _l2w(fl_sgn * 8.4, -35.2, (patch.cx, patch.cy), patch.yaw_deg)
            arch.place("mkst_hillside_stair_railing_flight_4m", s1x, s1y, surf_lo, yaw=patch.yaw_deg, scale=1.25, palette=pal, ring=3, district=patch.district)
            alley_gen._track_prop("mkst_hillside_stair_railing_flight_4m")
            alley_gen.stats.mkst_stair_flights_placed += 1
            # Upper half (`surf_lo + 2.00` -> `surf_mid`, seated 100% solidly on the mid-landing pad!)
            s2x, s2y = _l2w(fl_sgn * 8.4, -25.2, (patch.cx, patch.cy), patch.yaw_deg)
            arch.place("mkst_hillside_stair_railing_flight_4m", s2x, s2y, surf_lo + 2.00, yaw=patch.yaw_deg, scale=1.25, palette=pal, ring=3, district=patch.district)
            alley_gen._track_prop("mkst_hillside_stair_railing_flight_4m")
            alley_gen.stats.mkst_stair_flights_placed += 1
        #    - Upper Flight: ascends from `surf_mid` (`ly = +22`) NORTH (+Y -> yaw = patch.yaw + 90°) up to `hi_z` (`ly = +34`)!
        st_hi_x, st_hi_y = _l2w(0.0, +28.0, (patch.cx, patch.cy), patch.yaw_deg)
        arch.place("gw_concrete_grand_stairs_8m", st_hi_x, st_hi_y, surf_mid - 0.02, yaw=(patch.yaw_deg + 90.0) % 360.0, scale=1.0, palette=plinth_pal, ring=3, district=patch.district)
        alley_gen.stats.hillside_stairs_placed += 1

        # 4. Warm Neighborhood Streetscape Dressing (`mkst_*` + `mkf_` + `mkhs_` + `mktr_`) framing the central lane cleanly!
        #    Central lane X in [-5.8, +5.8] kept 100% open & walkable!
        vista_props = [
            # Tall 7m twin-arm brushed-titanium civic streetlamps & cozy arched lamps lining both flanks
            ("mkst_tall_civic_streetlamp_7m", -8.0, +14.0, surf_mid,  90.0, 1.0),
            ("mkst_tall_civic_streetlamp_7m", +8.0, +14.0, surf_mid, -90.0, 1.0),
            ("mkst_tall_civic_streetlamp_7m", -8.2, -42.0, lo_z + 0.22,  90.0, 1.0),
            ("mkst_tall_civic_streetlamp_7m", +8.2, -42.0, lo_z + 0.22, -90.0, 1.0),
            # Hero `mkst_*` Solar Shade Pergola, Cafe Bistro Patio, Street-Food Synth Cart & Civic Amenities!
            ("mkst_solar_shade_pergola_6m",          -8.4,  -6.5, surf_mid,  90.0, 0.98),
            ("mkst_cafe_bistro_patio_set_3m",        -7.2,  -6.5, surf_mid,  90.0, 0.96),
            ("mkst_street_food_synth_cart_3m",       +7.8,  -9.5, surf_mid, -90.0, 0.98),
            ("mkst_terraced_amphitheater_bench_6m",  +8.4,  +9.0, surf_mid, -90.0, 0.96),
            ("mkst_neighborhood_holo_map_kiosk_3m",  -7.6, -16.5, surf_mid,  45.0, 0.98),
            ("mkst_parcel_drop_locker_bank_4m",      +8.6, +15.8, surf_mid, -90.0, 0.95),
            ("mkst_civic_water_fountain_dispenser_2m", +7.2, -16.2, surf_mid, -90.0, 0.98),
            ("mkst_smart_recycling_compactor_2m",    -7.8, +10.2, surf_mid,  90.0, 0.94),
            ("mkst_tree_grate_planter_bed_4m",       -7.6,  +2.0, surf_mid,  25.0, 0.94),
            ("mkst_tree_grate_planter_bed_4m",       +7.6,  -1.5, surf_mid, -20.0, 0.94),
            ("mkst_low_path_bollard_cluster_4m",     -6.2, -19.5, surf_mid,  90.0, 0.96),
            ("mkst_low_path_bollard_cluster_4m",     +6.2, -19.5, surf_mid,  90.0, 0.96),
            ("mkst_recessed_trench_drain_grate_4m",   0.0,  +4.0, surf_mid - 0.19, 90.0, 1.0),
            ("mkst_recessed_trench_drain_grate_4m",   0.0, -12.0, surf_mid - 0.19, 90.0, 1.0),
            ("mkst_public_comm_booth_pod_3m",        +9.8, -38.0, lo_z + 0.22, -90.0, 0.96),
            ("mktr_platform_bench_and_shelter_6m",  +10.0, -48.0, lo_z + 0.22, -90.0, 0.92),
            ("mktr_ticket_holo_kiosk_2m",            +9.0, -42.0, lo_z + 0.22, -90.0, 0.96),
            # Scenic glass-and-brass overlook balustrades along the lower terrace rim facing the distant skyline!
            ("mkhs_curved_brass_glass_balustrade_4m", -12.0, -68.0, lo_z + 0.22, 0.0, 1.0),
            ("mkhs_curved_brass_glass_balustrade_4m",  -4.0, -68.0, lo_z + 0.22, 0.0, 1.0),
            ("mkhs_curved_brass_glass_balustrade_4m",  +4.0, -68.0, lo_z + 0.22, 0.0, 1.0),
            ("mkhs_curved_brass_glass_balustrade_4m", +12.0, -68.0, lo_z + 0.22, 0.0, 1.0),
            # Upper terrace balustrade flanking the upper grand stairs
            ("mkhs_curved_brass_glass_balustrade_4m", -13.0, -22.5, surf_mid, 0.0, 1.0),
            ("mkhs_curved_brass_glass_balustrade_4m", +13.0, -22.5, surf_mid, 0.0, 1.0),
        ]
        for pid, lx, ly, pz, ryaw, sc in vista_props:
            px, py = _l2w(lx, ly, (patch.cx, patch.cy), patch.yaw_deg)
            arch.place(pid, px, py, pz, yaw=(patch.yaw_deg + ryaw) % 360.0, scale=sc, palette=pal, ring=3, district=patch.district)
            alley_gen._track_prop(pid)

        # Warm glowing neighborhood streetlights for Twilight & Daylight bounce!
        for ly_l, lz_l in ((+10.0, surf_mid + 4.4), (-10.0, surf_mid + 4.4), (-44.0, lo_z + 4.6)):
            px, py = _l2w(0.0, ly_l, (patch.cx, patch.cy), patch.yaw_deg)
            arch.add_light("patch_street_lamp", px, py, lz_l, [1.0, 0.84, 0.56], 18000, 18.0)

        self.vista_patch_info[patch.patch_id] = {
            "cx": patch.cx,
            "cy": patch.cy,
            "yaw_deg": patch.yaw_deg,
            "mid_z": surf_mid,
            "lo_z": lo_z + 0.22,
            "hi_z": hi_z + 0.22,
        }
        return (bldgs, ents, handled)

    def _build_sand_blended_shanty_patch(
        self,
        arch: Any,
        patch: PatchSpec,
        *,
        p_idx: int,
        pitch: float,
        cells: list[tuple[int, int]],
        pal: str,
        plinth_pal: str,
        theme: str,
        ent_pool: list[str],
        band_key: str,
        natural_terrain_z_fn: Callable[[float, float], float],
        is_water_fn: Callable[[float, float, float, float], bool],
        enterable_placer: Any,
        alley_gen: Any,
        min_ground_z: float,
        frontier_compound_fn: Callable[..., int] | None,
        overlay_remap: dict[str, str] | None,
        crown_enterable_fn: Callable[..., None] | None,
    ) -> dict[str, Any] | None:
        """Sand-blended, transit-free Mos Eisley domed-adobe moisture-farmer / scrapper enclave!

        Embeds EVERY domed adobe house, rusted corrugated lean-to, moisture vaporator & gritty
        enterable interior directly into rolling wind-rippled desert sand & irregular sandstone
        ledges — ZERO concrete plinth boxes, ZERO transit shelters, ZERO singletons on sand!
        """
        tile_coords: list[tuple[int, int, float, float, float]] = []
        for ix, iy in cells:
            lx = (ix - 0.5 * (patch.nx - 1)) * pitch
            ly = (iy - 0.5 * (patch.ny - 1)) * pitch
            wx, wy = _l2w(lx, ly, (patch.cx, patch.cy), patch.yaw_deg)
            if is_water_fn(wx, wy, 10.0, 10.0):
                continue
            nz = natural_terrain_z_fn(wx, wy)
            if nz < min_ground_z:
                continue
            tile_coords.append((ix, iy, wx, wy, nz))

        if not tile_coords:
            return None

        center_tile = min(tile_coords, key=lambda t: (t[2] - patch.cx) ** 2 + (t[3] - patch.cy) ** 2)
        plaza_ij = (center_tile[0], center_tile[1])
        non_plaza = [t for t in tile_coords if (t[0], t[1]) != plaza_ij]
        non_plaza.sort(key=lambda t: (t[2] - center_tile[2]) ** 2 + (t[3] - center_tile[3]) ** 2)
        n_ent_target = 2 if patch.tier <= 2 else 1
        ent_tile_ijs = {(t[0], t[1]) for t in non_plaza[:n_ent_target]}

        patch_bldgs = 0
        patch_enterables = 0
        patch_z_vals: list[float] = []
        stairs_here = 0

        for ix, iy, wx, wy, nz in tile_coords:
            # Ground organically right into wind-drifted desert sand (buildings have -4 m skirts!)
            tz = round(nz - 0.08, 2)
            patch_z_vals.append(tz)
            if hasattr(arch, "occ"):
                arch.occ.add(wx, wy, 12.0)

            is_plaza = ((ix, iy) == plaza_ij)
            is_ent = ((ix, iy) in ent_tile_ijs)
            tile_rot = (patch.yaw_deg + [0.0, 90.0, 180.0, -90.0][(p_idx + ix * 3 + iy * 5) % 4] + self.rng.uniform(-9.0, 9.0)) % 360.0

            # Compute yaw so enterables open straight toward the enclave's central sandy courtyard!
            ang_to_plaza = math.degrees(math.atan2(center_tile[3] - wy, center_tile[2] - wx))
            rel_a = (ang_to_plaza + 90.0 - patch.yaw_deg) % 360.0
            ent_yaw = (patch.yaw_deg + round(rel_a / 90.0) * 90.0) % 360.0

            if is_plaza:
                # Organic weathered sandstone flagstone patch half-buried in wind-drifted sand!
                for fx, fy in ((-4.0, -4.0), (+4.0, -4.0), (-4.0, +4.0), (+4.0, +4.0)):
                    px, py = _l2w(fx, fy, (wx, wy), patch.yaw_deg)
                    pz = natural_terrain_z_fn(px, py) - 0.06
                    arch.place("fs_bazaar_plaza_tile_8m", px, py, pz, yaw=patch.yaw_deg, palette=plinth_pal, ring=3, district=patch.district)
                # Draped cloth sun-awning, clay-jar stall, caged lanterns, vaporator, cistern & crates!
                for pid_p, ox, oy, ryaw_p, sc_p in (
                    ("fs_awning_canopy_4m",    -2.6, +3.2,  +12.0, 1.00),
                    ("fs_market_stall_4m",     -3.8, -3.5,  +90.0, 1.00),
                    ("fs_street_lantern_post", +5.2, +5.0,  -45.0, 1.00),
                    ("fs_street_lantern_post", -5.8, -5.2, +135.0, 1.00),
                    ("fs_moisture_vaporator",  +8.8, -6.8,  +22.0, 1.05),
                    ("fs_water_cistern_tank",  -8.4, +7.2,  +78.0, 1.00),
                    ("fs_crate_cluster_a",     +4.2, -5.4,  +18.0, 1.00),
                    ("fs_junk_generator",      +6.4, +2.4,  -30.0, 1.00),
                ):
                    px, py = _l2w(ox, oy, (wx, wy), patch.yaw_deg)
                    pz = natural_terrain_z_fn(px, py) - 0.04
                    arch.place(pid_p, px, py, pz, yaw=(patch.yaw_deg + ryaw_p) % 360.0, scale=sc_p, palette=pal, ring=3, district=patch.district)
                    alley_gen._track_prop(pid_p)
                # Internal short dirt/flagstone alley connector dressed with gritty props
                alley_gen.stats.procedural_back_alleys += 1
                alley_gen.stats.alley_segments += 1
                alley_gen.stats.alleys_by_district[patch.district] = alley_gen.stats.alleys_by_district.get(patch.district, 0) + 1
            elif is_ent:
                # Gritty poor/sandy/rusty re-themed enterable (Cantina / Diner / Garage / Smuggler Den / Medbay)
                # embedded directly into desert terrain (-4 m skirt!) & crowned with circular adobe domes!
                ent_rec = enterable_placer.place_variant(
                    arch, wx, wy, tz, ent_yaw,
                    district=patch.district,
                    theme=theme,
                    archetype_ids=ent_pool,
                    max_footprint_m=20.0,
                    scale=0.90,
                    ring=3,
                    band=band_key,
                    patch_id=patch.patch_id,
                    add_portal_npc=(patch_enterables == 0),
                    add_interior_light=True,
                    palette_override=pal,
                    overlay_remap=overlay_remap,
                )
                if crown_enterable_fn is not None:
                    crown_enterable_fn(arch, ent_rec, pal, 3)
                # Flagstone threshold apron blending doorway softly into drifted sand
                tx, ty = _l2w(0.0, -9.8, (wx, wy), ent_yaw)
                arch.place("fs_bazaar_plaza_tile_8m", tx, ty, natural_terrain_z_fn(tx, ty) - 0.08, yaw=ent_yaw, palette=plinth_pal, ring=3, district=patch.district)
                patch_enterables += 1
                patch_bldgs += 2
            else:
                if frontier_compound_fn is not None:
                    n_added = frontier_compound_fn(
                        arch, wx, wy, tz, tile_rot,
                        district=patch.district,
                        ring=3,
                        band=band_key,
                        palette=pal,
                    )
                    patch_bldgs += max(1, int(n_added))
                else:
                    arch.place("sh3_cantina_vault_shell_16m", wx, wy, tz, yaw=tile_rot, scale=0.92, palette=pal, ring=3, district=patch.district, is_building=True, band=band_key)
                    patch_bldgs += 1
                # Occasional perimeter moisture vaporator & rustic sandstone steps on sloping edges!
                if (ix + iy) % 2 == 0:
                    vx, vy = _l2w(+8.8, +7.2, (wx, wy), tile_rot)
                    arch.place("fs_moisture_vaporator", vx, vy, natural_terrain_z_fn(vx, vy) - 0.05, yaw=(tile_rot + 28.0) % 360.0, palette=pal, ring=3, district=patch.district)
                if abs(nz - center_tile[4]) >= 1.2:
                    sx, sy = _l2w(0.0, -7.2, (wx, wy), ent_yaw)
                    arch.place("mkf_stone_step_riser_4m", sx, sy, natural_terrain_z_fn(sx, sy) - 0.15, yaw=ent_yaw, palette=plinth_pal, ring=3, district=patch.district)
                    stairs_here += 1

        avg_z = sum(patch_z_vals) / max(1, len(patch_z_vals))
        arch.add_light("patch_lantern_glow", patch.cx, patch.cy, avg_z + 8.0, [1.0, 0.72, 0.34], 20000, 34.0)
        return {
            "patch_id": patch.patch_id,
            "tier": patch.tier,
            "style": patch.style,
            "shape": patch.shape,
            "district": patch.district,
            "centre": [round(patch.cx, 1), round(patch.cy, 1), round(avg_z, 1)],
            "yaw_deg": patch.yaw_deg,
            "span_m": [round(patch.nx * pitch, 1), round(patch.ny * pitch, 1)],
            "paved_tiles": 0,  # Zero stark concrete slab plinths — 100% sand-blended!
            "buildings": patch_bldgs,
            "enterables": patch_enterables,
            "stairs_and_ramps": stairs_here,
            "bridgehead": False,
            "vista_terrace": patch.vista_terrace,
            "sand_blended": True,
        }
