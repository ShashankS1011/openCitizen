"""CityProfile & Verified Port Meridian Asset Catalog Loader for `city_gen_v2`.

Generalizable profile contract so `city_gen_v2` can generate:
  - Port Meridian Next (`meridian_next_v2.json`)
  - Future coastal, alpine, desert, or industrial capitals
  - Planet-scale ecumenopolis World Partition tiles

Reads 100% REAL verified asset dimensions & UE static mesh paths directly from
`SourceAssets/generated/modular_master_registry.json` plus verified extra kits
(`urban_subway_network_kit`, `civic_plaza_statues_kit`, `ArdenMeridian` hero landmarks).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

PROJECT_ROOT = Path(__file__).resolve().parents[3]
REGISTRY_PATH = PROJECT_ROOT / "SourceAssets" / "generated" / "modular_master_registry.json"


def _exp_gauss(d: float) -> float:
    return math.exp(-min(60.0, max(0.0, d)))


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / max(1e-6, edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


# ===========================================================================
# 1. Port Meridian Real Coastal Topography & River Estuary (Read-Only Mirror)
# ===========================================================================
def meridian_shore_y(x: float) -> float:
    """Crescent Meridian Bay shoreline Y(x). Water lies south (y < shore_y), land north."""
    base = -335.0 - 0.000016 * (x * x) / (1.0 + (x / 5400.0) ** 2)
    crescent_bay = +505.0 * _exp_gauss(((x - 80.0) / 1560.0) ** 2)
    inner_harbor_bite = +105.0 * _exp_gauss(((x - 620.0) / 520.0) ** 2)
    sw_headland = -360.0 * _exp_gauss(((x + 2760.0) / 680.0) ** 2)
    west_cove = +315.0 * _exp_gauss(((x + 3740.0) / 410.0) ** 2)
    far_west_cape = -260.0 * _exp_gauss(((x + 4680.0) / 460.0) ** 2)
    east_headland = -305.0 * _exp_gauss(((x - 2080.0) / 640.0) ** 2)
    east_channel = +680.0 * _exp_gauss((abs(x - 2900.0) / 340.0) ** 2.6)
    refinery_spit = -450.0 * _exp_gauss(((x - 3820.0) / 530.0) ** 2)
    detail = (
        44.0 * math.sin(x / 510.0 + 0.7)
        + 24.0 * math.cos(x / 245.0 - 1.1)
        + 13.0 * math.sin(x / 118.0 + 2.3)
    )
    return (
        base
        + crescent_bay
        + inner_harbor_bite
        + sw_headland
        + west_cove
        + far_west_cape
        + east_headland
        + east_channel
        + refinery_spit
        + detail
    )


def meridian_shore_tangent_rad(x: float) -> float:
    dy = meridian_shore_y(x + 18.0) - meridian_shore_y(x - 18.0)
    return math.atan2(dy, 36.0)


def river_center_x(y: float) -> float:
    """Winding Arden River Estuary entering Crescent Meridian Bay at (X~+800, Y~+220)."""
    t = y - 220.0
    diag = 800.0 + 0.50 * t
    meander = (
        165.0 * math.sin(t / 580.0 - 0.35)
        + 78.0 * math.cos(t / 290.0 + 0.8)
        + 28.0 * math.sin(t / 145.0)
    )
    return diag + meander


def river_tangent_rad(y: float) -> float:
    dx = river_center_x(y + 18.0) - river_center_x(y - 18.0)
    return math.atan2(36.0, dx)


def river_half_width(y: float) -> float:
    t = max(0.0, y - 160.0)
    funnel = 92.0 * _exp_gauss((t / 420.0) ** 1.6)
    base = 42.0 + 16.0 * _exp_gauss((t / 1500.0) ** 2)
    bank_var = 5.0 * math.sin(y / 210.0 + 0.5)
    return max(26.0, base + funnel + bank_var)


def river_signed_dist(x: float, y: float) -> float:
    if y < 80.0:
        return 9999.0
    rc = river_center_x(y)
    dx_dy = (river_center_x(y + 20.0) - river_center_x(y - 20.0)) / 40.0
    cos_t = 1.0 / math.hypot(1.0, dx_dy)
    return abs(x - rc) * cos_t - river_half_width(y)


def meridian_is_water(x: float, y: float, shore_margin: float = 0.0, river_margin: float = 0.0) -> bool:
    sy = meridian_shore_y(x)
    if y < sy + shore_margin:
        return True
    if y >= sy - 30.0 and river_signed_dist(x, y) < river_margin:
        return True
    return False


def meridian_smooth_elevation_z(x: float, y: float) -> float:
    """Smooth terrain-conforming urban elevation Z(x, y) over Crescent Meridian Bay & hills.

    Stays gently flat (`3.2–4.5 m`) along the waterfront promenade, Capitol basin, and Starport/Foundry
    docks, then climbs organically into terraced coastal hills (`12–42 m`) in Midtown West Harbor and
    Hillside Old-Town while keeping natural grades smooth and walkable!
    """
    sy = meridian_shore_y(x)
    d_inland = y - sy
    if d_inland < 0.0:
        return max(-16.0, 2.0 + d_inland * 0.14)

    # Smooth gentle coastal rise + rolling western/northern hillsides
    rise = 3.2 + 0.0155 * d_inland + 0.0000018 * (d_inland ** 2)
    west_hill = 18.0 * _exp_gauss(((x + 1150.0) / 760.0) ** 2 + ((y - 950.0) / 620.0) ** 2)
    north_hill = 15.0 * _exp_gauss(((x + 180.0) / 860.0) ** 2 + ((y - 1650.0) / 520.0) ** 2)
    east_ridge = 11.0 * _exp_gauss(((x - 1650.0) / 700.0) ** 2 + ((y - 1350.0) / 560.0) ** 2)

    fade = _smoothstep(40.0, 320.0, d_inland)
    undul = (
        4.2 * math.sin(x / 460.0 + 0.4 * math.cos(y / 380.0)) * math.cos(y / 410.0)
        + 2.4 * math.sin((x * 0.78 - y * 0.62) / 270.0)
    ) * fade

    z = rise + west_hill + north_hill + east_ridge + undul

    # Flatten Capitol waterfront basin & East Starport/Foundry port aprons cleanly near sea level
    cap_w = _exp_gauss(((x - 40.0) / 520.0) ** 2 + ((y - 380.0) / 260.0) ** 2)
    star_w = _exp_gauss(((x - 1350.0) / 540.0) ** 2 + ((y - 260.0) / 360.0) ** 2)
    flat_w = max(cap_w, star_w)
    z = z * (1.0 - 0.85 * flat_w) + 3.2 * (0.85 * flat_w)

    # Smooth riverbank depression near estuary
    rsd = river_signed_dist(x, y)
    if rsd < 240.0 and y >= sy - 20.0:
        rw = _exp_gauss((max(0.0, rsd) / 180.0) ** 2)
        bank_z = 3.2 + 0.006 * max(0.0, y - 200.0)
        z = z * (1.0 - 0.65 * rw) + bank_z * (0.65 * rw)

    return max(3.2, z)


# ===========================================================================
# 2. Verified Asset Metadata & Architectural Family Catalog
# ===========================================================================
@dataclass(frozen=True)
class AssetSpec:
    part_id: str
    ue_path: str
    sx: float
    sy: float
    sz: float
    zmin: float
    family: str
    palette: str
    kit: str
    is_building: bool = True
    is_enterable: bool = False
    weight: float = 1.0


@dataclass(frozen=True)
class DistrictSeed:
    district_id: str
    name: str
    cx: float
    cy: float
    radius_m: float
    preferred_yaw_deg: float
    palette: str
    wealth: float
    grunge: float
    industrial: float
    verticality: float
    greenness: float
    building_families: tuple[str, ...]
    alley_vibe: str  # "civic_lantern" | "neon_market" | "industrial_catwalk" | "hillside_stone"


@dataclass(frozen=True)
class HubAnchor:
    hub_id: str
    name: str
    x: float
    y: float
    radius_m: float
    kind: str  # "capitol" | "starport" | "grand_central" | "midtown" | "foundry" | "harbor" | "hillside"
    has_subway: bool = True
    has_elevated_train: bool = True


@dataclass(frozen=True)
class SkylinePocket:
    pocket_id: str
    name: str
    cx: float
    cy: float
    radius_m: float
    style: str  # "downtown_core" | "corporate_hub" | "industrial_foundry" | "midtown_towers" | "uptown_skygarden"
    max_height_m: float
    tower_density: float  # [0..1] density of >=90m skyscrapers
    is_dominant_core: bool = False


@dataclass
class CityProfile:
    city_id: str
    title: str
    subtitle: str
    seed: int
    bounds_xy: tuple[float, float, float, float]  # (xmin, ymin, xmax, ymax)
    districts: list[DistrictSeed]
    hubs: list[HubAnchor]
    skyline_pockets: list[SkylinePocket]
    is_water_fn: Callable[[float, float, float, float], bool]
    shore_y_fn: Callable[[float], float]
    shore_tangent_fn: Callable[[float], float]
    river_x_fn: Callable[[float], float]
    river_tangent_fn: Callable[[float], float]
    river_dist_fn: Callable[[float, float], float]
    elevation_fn: Callable[[float, float], float]
    in_city_mask_fn: Callable[[float, float], bool]
    assets: dict[str, AssetSpec] = field(default_factory=dict)
    buildings_by_family: dict[str, list[AssetSpec]] = field(default_factory=dict)
    palettes: dict[str, dict[str, Any]] = field(default_factory=dict)
    # Generator tuning knobs (cleanly overridable per city / planet!)
    target_buildings_min: int = 20500
    max_total_instances: int = 62000
    arterial_spacing_m: float = 235.0
    secondary_spacing_m: float = 78.0
    tertiary_split_threshold_m: float = 98.0
    chunk_size_m: float = 900.0
    # Optional custom multi-line subway & elevated transit route topologies (defaults to Meridian Next if None!)
    subway_lines: list[tuple[str, list[str], bool]] | None = None
    elevated_routes: list[tuple[str, list[str], bool, float]] | None = None


# Strictly BANNED rural/outpost/hydropod/shanty assets that NEVER belong inside Port Meridian Next!
BANNED_OUTPOST_BUILDING_IDS: frozenset[str] = frozenset({
    "hs3_hydro_pier_pod_14m",
    "hs3_aquaculture_dock_16m",
    "hs3_geodesic_agri_dome_14m",
    "hs3_drop_hab_monolith_12m",
    "hs3_homestead_interior_shell_12m",
    "sh3_crashed_nacelle_hab_16m",
    "sh3_bazaar_canopy_vault_12m",
    "sh3_cantina_vault_shell_16m",
    "sh3_cliff_terrace_bazaar_16m",
    "sh3_water_cistern_silo_14m",
    "ard_field_supply_depot_16m",
    "ard_crew_habitat_terrace_18m",
    "mc3_fuel_coolant_farm_16m",
    "hs3_coastal_lighthouse_beacon_26m",
})

# Curated architectural classification of verified Port Meridian URBAN buildings (ZERO hydropods/outpost pods!)
BUILDING_CATALOG_SPEC: list[tuple[str, str, str, float, bool]] = [
    # (part_id, family, palette, weight, is_enterable)
    # --- High-Rise Civic & Corporate Skyscrapers (61-488 m!) ---
    ("mc6_corporate_ziggurat_440m", "civic_tower", "arden_civic_slate_tower", 0.9, False),
    ("mc6_aspire_loop_arch_420m", "civic_tower", "arden_civic_slate_tower", 1.1, False),
    ("mc6_airfoil_blade_310m", "civic_tower", "arden_civic_slate_tower", 2.0, False),
    ("mc6_cornice_pilaster_tower_175m", "civic_tower", "arden_civic_slate_tower", 2.8, False),
    ("mc6_hooded_slate_slab_155m", "civic_tower", "arden_civic_slate_tower", 2.8, False),
    ("mc6_cornice_pilaster_slim_145m", "civic_tower", "arden_civic_slate_tower", 3.0, False),
    ("mc6_bevel_hood_monolith_130m", "civic_tower", "arden_civic_slate_tower", 3.4, False),
    ("mc6_curved_louver_wing_92m", "civic_tower", "arden_civic_limestone", 3.4, False),
    ("mc6_double_wide_civic_plaza_hall_72m", "civic_tower", "arden_civic_limestone", 2.2, False),
    ("mc6_arcology_biodome_96m", "civic_tower", "arden_civic_limestone", 1.8, False),
    ("cdi_cylindrical_atrium_tower_32m", "civic_tower", "arden_civic_limestone", 3.2, False),
    ("cdi_diagrid_corporate_midrise_32m", "civic_tower", "arden_civic_slate_tower", 3.4, False),
    ("cdi2_botanical_greenhouse_tower_32m", "civic_tower", "arden_civic_limestone", 3.0, False),
    ("cdi2_cantilever_research_lab_32m", "civic_tower", "arden_alpine_research", 2.8, False),
    ("mc3_control_monolith_48m", "civic_tower", "arden_civic_slate_tower", 1.8, True),
    ("st2_control_tower_monolith_36m", "civic_tower", "arden_civic_slate_tower", 2.0, True),
    ("ard_atmo_sensor_spire_34m", "civic_tower", "arden_alpine_research", 1.6, False),
    # --- Dense Urban Mid-Rise Offices, Blocks, Civic Halls & Gallerias (22-62 m!) ---
    ("urb_dense_midrise_row_48m", "midrise_office", "arden_urban_street", 5.2, False),
    ("urb_courtyard_block_48m", "midrise_office", "arden_urban_street", 4.4, False),
    ("urb_commercial_galleria_48m", "midrise_office", "arden_civic_limestone", 3.4, False),
    ("cdi3_skybridge_arcade_galleria_28m", "midrise_office", "arden_civic_limestone", 3.2, False),
    ("cdi2_civic_courthouse_hall_36m", "midrise_office", "arden_civic_limestone", 2.8, False),
    ("cdi3_high_society_embassy_pavilion_32m", "midrise_office", "arden_civic_limestone", 2.8, False),
    ("cdi_civic_library_pavilion_32m", "midrise_office", "arden_civic_limestone", 3.0, False),
    ("st2_trade_guildhall_32m", "midrise_office", "arden_civic_limestone", 3.0, False),
    ("st2_customs_trade_hall_interior_32m", "midrise_office", "arden_civic_limestone", 2.2, True),
    ("st2_civic_plaza_monument_16m", "midrise_office", "arden_civic_limestone", 1.2, False),
    ("mc3_plaza_transit_dome_24m", "midrise_office", "arden_civic_limestone", 1.4, True),
    ("cdi3_interior_civic_data_archive_library_22m", "midrise_office", "arden_civic_limestone", 2.4, True),
    ("cdi3_interior_concord_security_precinct_20m", "midrise_office", "arden_civic_slate_tower", 2.2, True),
    ("cdi2_interior_luxury_hotel_lobby_20m", "midrise_office", "arden_civic_limestone", 2.4, True),
    ("cdi2_interior_starport_customs_lounge_24m", "midrise_office", "arden_civic_limestone", 2.0, True),
    ("cdi3_interior_starport_observation_lounge_24m", "midrise_office", "arden_civic_slate_tower", 1.8, True),
    ("ard_cantilever_research_pavilion_32m", "midrise_office", "arden_alpine_research", 2.4, False),
    ("ard_botanical_conservatory_dome_18m", "midrise_office", "arden_civic_limestone", 1.6, False),
    # --- Dense Multi-Story Residential Mid-Rises, Tenements & Urban Townhomes (14-49 m!) ---
    ("cdi_stepped_terrace_apartments_32m", "residential_tenement", "arden_urban_street", 4.2, False),
    ("cdi2_artdeco_residential_crescent_32m", "residential_tenement", "arden_civic_limestone", 4.2, False),
    ("cdi_brutalist_concrete_tenement_32m", "residential_tenement", "arden_urban_street", 4.0, False),
    ("cdi2_modular_container_flats_32m", "residential_tenement", "arden_industrial_gritty", 3.4, False),
    ("cdi3_hillside_terrace_townhomes_24m", "residential_tenement", "arden_oldtown_maritime", 4.8, False),
    ("cdi3_interior_walkin_apartment_block_18m", "residential_tenement", "arden_urban_street", 2.8, True),
    ("cdi_interior_apartment_lobby_stairs_16m", "residential_tenement", "arden_urban_street", 2.6, True),
    ("st2_arcade_townhouse_wide_20m", "residential_tenement", "arden_oldtown_maritime", 3.8, False),
    ("st2_arcade_townhouse_narrow_12m", "residential_tenement", "arden_oldtown_maritime", 2.6, False),
    # --- Dense Urban Shops, Arcades, Markets & Underworld Blocks ---
    ("cdi3_underworld_noodle_alley_block_24m", "mixed_use_shop", "arden_shanty_working", 4.4, False),
    ("urb_shopfront_arcade_24m", "mixed_use_shop", "arden_urban_street", 4.0, False),
    ("cdi2_interior_covered_market_bazaar_24m", "mixed_use_shop", "arden_oldtown_maritime", 2.8, True),
    ("cdi3_interior_corner_cafe_bakery_16m", "mixed_use_shop", "arden_civic_limestone", 2.6, True),
    ("cdi_interior_tech_market_shop_16m", "mixed_use_shop", "arden_urban_street", 2.4, True),
    ("cdi_interior_city_cantina_bar_16m", "mixed_use_shop", "arden_shanty_working", 2.4, True),
    ("cdi_interior_medbay_clinic_16m", "mixed_use_shop", "arden_civic_limestone", 2.2, True),
    ("cdi3_interior_blackmarket_smuggler_den_18m", "mixed_use_shop", "arden_shanty_working", 2.4, True),
    ("cdi2_interior_bounty_armory_guild_16m", "mixed_use_shop", "arden_industrial_gritty", 2.2, True),
    ("cdi_interior_industrial_dive_diner_16m", "mixed_use_shop", "arden_shanty_working", 2.0, True),
    # --- Industrial Factories, Refineries, Foundry Lofts & Megatowers ---
    ("indc_exhaust_spire_tower_240m", "industrial_factory", "arden_industrial_gritty", 2.4, False),
    ("indc_split_foundry_tower_310m", "industrial_factory", "arden_industrial_gritty", 2.2, False),
    ("indc_battered_wing_monolith_150m", "industrial_factory", "arden_industrial_gritty", 2.6, False),
    ("indc_stepped_workers_block_96m", "industrial_factory", "arden_industrial_gritty", 2.8, False),
    ("indc_double_wide_customs_hall_80m", "industrial_factory", "arden_industrial_gritty", 2.4, False),
    ("rf3_smelter_bastion_96m", "industrial_factory", "arden_industrial_gritty", 2.2, False),
    ("rf3_smelter_hall_interior_40m", "industrial_factory", "arden_industrial_gritty", 2.6, True),
    ("rf3_cracker_monolith_150m", "industrial_factory", "arden_industrial_gritty", 2.2, False),
    ("cdi2_weathered_foundry_brewery_32m", "industrial_factory", "arden_industrial_gritty", 4.2, False),
    ("cdi_sawtooth_workshop_lofts_32m", "industrial_factory", "arden_industrial_gritty", 4.4, False),
    ("rf3_cryo_tank_monolith_32m", "industrial_factory", "arden_industrial_gritty", 3.2, False),
    ("rf3_ore_hopper_silo_24m", "industrial_factory", "arden_industrial_gritty", 2.4, False),
    ("rf3_straddle_gantry_crane_42m", "industrial_factory", "arden_industrial_gritty", 2.0, False),
    # --- Warehouses, Cargo Vaults & Port Facilities ---
    ("cg1_automated_container_vault_44m", "warehouse_cargo", "arden_harbor_industrial", 3.8, False),
    ("cg1_sorting_warehouse_interior_44m", "warehouse_cargo", "arden_harbor_industrial", 3.8, True),
    ("cg1_unified_heavy_cargo_deck_76m", "warehouse_cargo", "arden_harbor_industrial", 2.4, False),
    ("cg1_cantilever_port_crane_48m", "warehouse_cargo", "arden_harbor_industrial", 2.0, False),
    ("cg1_customs_inspection_arch_28m", "warehouse_cargo", "arden_harbor_industrial", 2.4, False),
    ("st2_cargo_customs_warehouse_28m", "warehouse_cargo", "arden_harbor_industrial", 3.6, False),
    ("cg1_bulk_cryo_transfer_bay_28m", "warehouse_cargo", "arden_harbor_industrial", 2.8, False),
    ("cg1_dispatch_control_interior_20m", "warehouse_cargo", "arden_harbor_industrial", 2.4, True),
    ("cg1_freight_dispatch_tower_38m", "warehouse_cargo", "arden_harbor_industrial", 2.2, True),
    ("cdi2_interior_ship_parts_garage_20m", "warehouse_cargo", "arden_harbor_industrial", 2.8, True),
    ("mc3_angled_hangar_bay_24m", "warehouse_cargo", "arden_harbor_industrial", 2.0, True),
    ("m45_garrison_hangar_monolith", "warehouse_cargo", "arden_citadel_military", 1.8, True),
    ("m45_double_wide_carrier_arm_144m", "warehouse_cargo", "arden_citadel_military", 1.0, False),
    ("rf3_container_stack_block_16m", "warehouse_cargo", "arden_harbor_industrial", 2.4, False),
    ("urb_freight_rail_yard_48m", "warehouse_cargo", "arden_industrial_gritty", 1.8, False),
    ("mc3_garrison_block_16m", "warehouse_cargo", "arden_citadel_military", 1.8, False),
    # --- Urban Maritime Harbor Guildhouses & Civic Waterfront ---
    ("cdi3_harbor_maritime_guildhouse_28m", "harbor_maritime", "arden_oldtown_maritime", 4.4, False),
    ("st2_trade_guildhall_32m", "harbor_maritime", "arden_oldtown_maritime", 3.2, False),
    ("cdi3_hillside_terrace_townhomes_24m", "harbor_maritime", "arden_oldtown_maritime", 3.4, False),
    ("st2_arcade_townhouse_wide_20m", "harbor_maritime", "arden_oldtown_maritime", 3.0, False),
]

# Non-building verified assets (transit, subway, skypaths, alley props, parks, statues, street furniture)
EXTRA_INFRA_ASSETS: dict[str, tuple[str, tuple[float, float, float], float, str, str]] = {
    # part_id -> (ue_path, (sx, sy, sz), zmin, family, palette)
    "mer_concord_capitol_140m": (
        "/Game/Art/Cities/ArdenMeridian/SM_mer_concord_capitol_140m.SM_mer_concord_capitol_140m",
        (140.0, 140.0, 128.0), -10.0, "hero_landmark", "arden_civic_limestone",
    ),
    "mer_concord_spire_540m": (
        "/Game/Art/Cities/ArdenMeridian/SM_mer_concord_spire_540m.SM_mer_concord_spire_540m",
        (92.0, 92.0, 540.0), -12.0, "hero_landmark", "arden_civic_slate_tower",
    ),
    "sub_tunnel_tube_32m": (
        "/Game/Art/Modular/urban_subway_network_kit/SM_sub_tunnel_tube_32m.SM_sub_tunnel_tube_32m",
        (32.0, 12.0, 6.5), 0.0, "subway", "arden_urban_street",
    ),
    "sub_station_concourse_32m": (
        "/Game/Art/Modular/urban_subway_network_kit/SM_sub_station_concourse_32m.SM_sub_station_concourse_32m",
        (32.0, 18.0, 7.5), 0.0, "subway", "arden_civic_limestone",
    ),
    "sub_entrance_portal_12m": (
        "/Game/Art/Modular/urban_subway_network_kit/SM_sub_entrance_portal_12m.SM_sub_entrance_portal_12m",
        (12.0, 6.0, 13.5), -9.5, "subway", "arden_civic_limestone",
    ),
    "sub_vertical_transfer_core_12m": (
        "/Game/Art/Modular/urban_subway_network_kit/SM_sub_vertical_transfer_core_12m.SM_sub_vertical_transfer_core_12m",
        (12.0, 12.0, 23.0), -9.5, "subway", "arden_civic_slate_tower",
    ),
    "statue_meridian_navigator_monument_6m": (
        "/Game/Art/Modular/civic_plaza_statues_kit/SM_statue_meridian_navigator_monument_6m.SM_statue_meridian_navigator_monument_6m",
        (4.2, 4.2, 6.4), 0.0, "park_statue", "arden_civic_limestone",
    ),
    "statue_concord_founder_obelisk_7m": (
        "/Game/Art/Modular/civic_plaza_statues_kit/SM_statue_concord_founder_obelisk_7m.SM_statue_concord_founder_obelisk_7m",
        (4.4, 4.4, 7.2), 0.0, "park_statue", "arden_civic_limestone",
    ),
}

# Verified registry-backed non-building kits (exact UE paths & dims read from registry!)
INFRA_REGISTRY_PARTS: dict[str, tuple[str, str]] = {
    # Elevated train / magrail & REAL Transit Hub buildings (zero tracks ending at random buildings!)
    "mc6_elevated_maglev_viaduct_64m": ("elevated_train", "arden_civic_slate_tower"),
    "cdi3_elevated_tram_maglev_transfer_hub_32m": ("elevated_station", "arden_civic_limestone"),
    "urb_transit_hub_plaza_48m": ("elevated_station", "arden_civic_limestone"),
    "indc_brutalist_transit_hall_interior_44m": ("elevated_station", "arden_industrial_gritty"),
    "cdi_interior_transit_skybridge_hall_24m": ("elevated_station", "arden_civic_limestone"),
    "cdi2_interior_underground_tram_station_24m": ("subway", "arden_civic_limestone"),
    "mktr_maglev_lead_cab_car_14m": ("elevated_train", "arden_civic_slate_tower"),
    "mktr_maglev_passenger_coach_14m": ("elevated_train", "arden_civic_slate_tower"),
    "mktr_overhead_departure_gantry_8m": ("elevated_station", "arden_civic_slate_tower"),
    "mktr_magrail_power_collector_pylon_6m": ("elevated_train", "arden_civic_slate_tower"),
    "mktr_station_escalator_bank_8m": ("vertical_link", "arden_urban_street"),
    "mktr_panoramic_turbolift_car_4m": ("vertical_link", "arden_civic_slate_tower"),
    # Skybridges & industrial catwalks
    "urb_pedestrian_skywalk_24m": ("skybridge", "arden_civic_limestone"),
    "mkvm_enclosed_glass_skybridge_8m": ("skybridge", "arden_civic_slate_tower"),
    "mkvm_open_mezzanine_catwalk_6m": ("catwalk", "arden_industrial_gritty"),
    "mc3_armored_skybridge_16m": ("catwalk", "arden_industrial_gritty"),
    # Street furniture & bus stops
    "mktr_platform_bench_and_shelter_6m": ("bus_stop", "arden_urban_street"),
    "mkst_solar_shade_pergola_6m": ("bus_stop", "arden_civic_limestone"),
    "mkf_civic_planter_bench_4m": ("street_bench", "arden_civic_limestone"),
    "mkst_terraced_amphitheater_bench_6m": ("street_bench", "arden_civic_limestone"),
    "mkst_tall_civic_streetlamp_7m": ("street_lamp", "arden_urban_street"),
    "mkst_neighborhood_holo_map_kiosk_3m": ("street_kiosk", "arden_urban_street"),
    "mktr_ticket_holo_kiosk_2m": ("street_kiosk", "arden_urban_street"),
    # Alley props & dressing
    "mku_vertical_neon_blade_sign_3m": ("alley_prop", "arden_shanty_working"),
    "mku_overhead_cable_festoon_6m": ("alley_prop", "arden_industrial_gritty"),
    "mkvm_alley_overhead_lantern_span_6m": ("alley_prop", "arden_oldtown_maritime"),
    "mkst_recessed_trench_drain_grate_4m": ("alley_prop", "arden_urban_street"),
    "mku_steam_vent_grate_2m": ("alley_prop", "arden_industrial_gritty"),
    "mku_alley_steam_chimney_4m": ("alley_prop", "arden_industrial_gritty"),
    "mkvm_harbor_hydro_market_stall_4m": ("alley_prop", "arden_oldtown_maritime"),
    "mkst_wall_alley_sconce_pair_2m": ("alley_prop", "arden_urban_street"),
    "mkvm_narrow_alley_stair_flight_4m": ("alley_stair", "arden_oldtown_maritime"),
    "mkst_cafe_bistro_patio_set_3m": ("alley_prop", "arden_civic_limestone"),
    "mkst_street_food_synth_cart_3m": ("alley_prop", "arden_shanty_working"),
    "mku_blackmarket_stall_canopy_4m": ("alley_prop", "arden_shanty_working"),
    "sh3_gantry_repair_arch_16m": ("alley_arch", "arden_industrial_gritty"),
    "mku_tangled_pipe_manifold_4m": ("alley_prop", "arden_industrial_gritty"),
    "mku_dripping_condenser_unit_2m": ("alley_prop", "arden_industrial_gritty"),
    "mkf_awning_membrane_civic_4m": ("alley_prop", "arden_civic_limestone"),
    "mku_battered_concrete_bollard_row_4m": ("alley_prop", "arden_industrial_gritty"),
    "mkst_low_path_bollard_cluster_4m": ("alley_prop", "arden_urban_street"),
    # Parks & plazas
    "mkhs_sculpted_olive_tree_planter_3m": ("park_tree", "arden_foliage_temperate"),
    "mkst_tree_grate_planter_bed_4m": ("park_tree", "arden_foliage_temperate"),
    "mkhs_tiered_marble_fountain_6m": ("park_fountain", "arden_civic_limestone"),
    "ard_forest_conifer_hero_cluster": ("park_tree", "arden_foliage_temperate"),
    # Starport pad
    "mc6_unified_skyport_apron_180m": ("starport_apron", "arden_civic_slate_tower"),
}


DEFAULT_PALETTES: dict[str, dict[str, Any]] = {
    "arden_civic_limestone": {"mode": "preserve_native_pbr", "climate": "Temperate", "wealth": "Pristine"},
    "arden_civic_slate_tower": {"mode": "preserve_native_pbr", "climate": "Temperate", "wealth": "Pristine"},
    "arden_urban_street": {"mode": "preserve_native_pbr", "climate": "Temperate", "wealth": "Pristine"},
    "arden_oldtown_maritime": {"mode": "preserve_native_pbr", "climate": "Temperate", "wealth": "Frontier"},
    "arden_industrial_gritty": {"mode": "preserve_native_pbr", "climate": "Temperate", "wealth": "Weathered"},
    "arden_harbor_industrial": {"mode": "preserve_native_pbr", "climate": "Temperate", "wealth": "Standard"},
    "arden_shanty_working": {"mode": "preserve_native_pbr", "climate": "Temperate", "wealth": "Frontier"},
    "arden_alpine_research": {"mode": "preserve_native_pbr", "climate": "Temperate", "wealth": "Pristine"},
    "arden_citadel_military": {"mode": "preserve_native_pbr", "climate": "Temperate", "wealth": "Pristine"},
    "arden_foliage_temperate": {"mode": "preserve_native_pbr", "climate": "Temperate", "wealth": "Natural"},
}


def load_verified_asset_catalog(
    registry_path: Path = REGISTRY_PATH,
) -> tuple[dict[str, AssetSpec], dict[str, list[AssetSpec]]]:
    """Loads exact verified part dimensions & UE paths from `modular_master_registry.json`."""
    reg = json.loads(registry_path.read_text(encoding="utf-8"))
    raw_meta: dict[str, tuple[str, str, list[float], list[float]]] = {}
    for kit in reg.get("modular_kits", []):
        ue_folder = kit.get("ue_content_folder") or f"/Game/Art/Modular/{kit['dir_name']}"
        kit_dir = kit["dir_name"]
        for p in kit.get("parts", []):
            pid = p["id"]
            bmin = p.get("bounds_min")
            bmax = p.get("bounds_max")
            if not bmin or not bmax:
                continue
            ue_path = f"{ue_folder}/SM_{pid}.SM_{pid}"
            raw_meta[pid] = (ue_path, kit_dir, bmin, bmax)

    assets: dict[str, AssetSpec] = {}
    by_family: dict[str, list[AssetSpec]] = {}

    for pid, family, palette, weight, is_ent in BUILDING_CATALOG_SPEC:
        if pid not in raw_meta:
            continue
        ue_path, kit_dir, bmin, bmax = raw_meta[pid]
        sx = max(4.0, float(bmax[0] - bmin[0]))
        sy = max(4.0, float(bmax[1] - bmin[1]))
        sz = max(4.0, float(bmax[2] - bmin[2]))
        spec = AssetSpec(
            part_id=pid,
            ue_path=ue_path,
            sx=round(sx, 2),
            sy=round(sy, 2),
            sz=round(sz, 2),
            zmin=round(float(bmin[2]), 2),
            family=family,
            palette=palette,
            kit=kit_dir,
            is_building=True,
            is_enterable=is_ent,
            weight=weight,
        )
        assets[pid] = spec
        by_family.setdefault(family, []).append(spec)

    for pid, (family, palette) in INFRA_REGISTRY_PARTS.items():
        if pid not in raw_meta:
            continue
        ue_path, kit_dir, bmin, bmax = raw_meta[pid]
        assets[pid] = AssetSpec(
            part_id=pid,
            ue_path=ue_path,
            sx=round(max(0.5, float(bmax[0] - bmin[0])), 2),
            sy=round(max(0.5, float(bmax[1] - bmin[1])), 2),
            sz=round(max(0.5, float(bmax[2] - bmin[2])), 2),
            zmin=round(float(bmin[2]), 2),
            family=family,
            palette=palette,
            kit=kit_dir,
            is_building=False,
        )

    for pid, (ue_path, dims, zmin, family, palette) in EXTRA_INFRA_ASSETS.items():
        assets[pid] = AssetSpec(
            part_id=pid,
            ue_path=ue_path,
            sx=dims[0],
            sy=dims[1],
            sz=dims[2],
            zmin=zmin,
            family=family,
            palette=palette,
            kit="extra_kit",
            is_building=(family == "hero_landmark"),
        )

    return assets, by_family


class MeridianNextProfile(CityProfile):
    """Port Meridian Next profile built on Port Meridian's real Crescent Bay & Arden Estuary."""


def _meridian_next_in_city_mask(x: float, y: float) -> bool:
    """Organic coastal metropolis envelope (~6.4 x 2.7 km continuous urban fabric, ~8.2 km^2 buildable land!)."""
    if meridian_is_water(x, y, shore_margin=10.0, river_margin=14.0):
        return False
    # Multi-lobe organic coastal metropolis hugging Crescent Bay, West Ridge, Cove Headland, East Foundry & River Valley
    lobes = (
        ((x - 20.0) / 1540.0) ** 2 + ((y - 880.0) / 1220.0) ** 2,    # Downtown Capitol + North Uptown
        ((x + 1380.0) / 1280.0) ** 2 + ((y - 780.0) / 1120.0) ** 2,  # Midtown West Harbor + Ridge
        ((x - 1640.0) / 1280.0) ** 2 + ((y - 500.0) / 1120.0) ** 2,  # East Foundry + Starport
        ((x - 1540.0) / 1180.0) ** 2 + ((y - 1760.0) / 940.0) ** 2,  # Upper Arden River Valley Town
        ((x + 720.0) / 1240.0) ** 2 + ((y - 1820.0) / 900.0) ** 2,   # Hillside Old-Town Crest
        ((x + 2620.0) / 1060.0) ** 2 + ((y - 240.0) / 920.0) ** 2,   # West Cove Maritime Headland
        ((x + 2520.0) / 1020.0) ** 2 + ((y - 1340.0) / 840.0) ** 2,  # High Western Research Ridge
        ((x - 2720.0) / 980.0) ** 2 + ((y - 220.0) / 900.0) ** 2,    # Far-East Foundry / Port Point
    )
    # Subtle organic edge warp so outer perimeter never looks like a clean ellipse
    warp = 0.08 * math.sin(x / 310.0 + 0.6 * math.cos(y / 290.0)) + 0.05 * math.cos((x + y) / 210.0)
    return min(lobes) <= 1.0 + warp


def build_meridian_next_profile(seed: int = 202612) -> MeridianNextProfile:
    """Constructs the complete Port Meridian Next CityProfile with verified Port Meridian assets."""
    assets, by_family = load_verified_asset_catalog()
    # These modules are variations of already packed parcels. Register
    # them for validation without changing the initial packing weights.
    if __package__:
        from .skyline import BLADE, KIT, PLANS, SLIM, object_path, part
    else:
        from skyline import BLADE, KIT, PLANS, SLIM, object_path, part
    for style,(w,d,h) in PLANS.items():
        source = assets[BLADE if w>50. else SLIM]
        pid = part(style)
        assets[pid] = AssetSpec(
            part_id=pid, ue_path=object_path(pid), sx=min(74.,w), sy=d, sz=h+14.,
            zmin=-13.93, family=source.family, palette=source.palette, kit=KIT,
            is_building=True, is_enterable=False, weight=0.)

    districts = [
        DistrictSeed(
            district_id="capitol_civic",
            name="Crescent Capitol & Civic High-Rise",
            cx=20.0, cy=520.0, radius_m=620.0, preferred_yaw_deg=0.0,
            palette="arden_civic_limestone",
            wealth=0.94, grunge=0.05, industrial=0.06, verticality=0.95, greenness=0.72,
            building_families=("civic_tower", "midrise_office", "mixed_use_shop", "residential_tenement"),
            alley_vibe="civic_lantern",
        ),
        DistrictSeed(
            district_id="neon_underworld",
            name="Saffron Neon Market & Underworld Warren",
            cx=-380.0, cy=740.0, radius_m=480.0, preferred_yaw_deg=0.0,
            palette="arden_shanty_working",
            wealth=0.28, grunge=0.84, industrial=0.42, verticality=0.72, greenness=0.18,
            building_families=("mixed_use_shop", "residential_tenement", "warehouse_cargo", "midrise_office"),
            alley_vibe="neon_market",
        ),
        DistrictSeed(
            district_id="midtown_residential",
            name="West Harbor Midtown Dense Residential",
            cx=-980.0, cy=560.0, radius_m=580.0, preferred_yaw_deg=0.0,
            palette="arden_urban_street",
            wealth=0.66, grunge=0.24, industrial=0.18, verticality=0.76, greenness=0.58,
            building_families=("residential_tenement", "mixed_use_shop", "midrise_office", "civic_tower"),
            alley_vibe="civic_lantern",
        ),
        DistrictSeed(
            district_id="hillside_oldtown",
            name="Arden Hillside Old-Town Terraces",
            cx=-520.0, cy=1320.0, radius_m=620.0, preferred_yaw_deg=-14.0,
            palette="arden_oldtown_maritime",
            wealth=0.74, grunge=0.16, industrial=0.10, verticality=0.52, greenness=0.82,
            building_families=("residential_tenement", "mixed_use_shop", "harbor_maritime", "midrise_office"),
            alley_vibe="hillside_stone",
        ),
        DistrictSeed(
            district_id="maritime_harbor",
            name="West Cove Maritime Harbor Quarter",
            cx=-1420.0, cy=160.0, radius_m=520.0, preferred_yaw_deg=+16.0,
            palette="arden_oldtown_maritime",
            wealth=0.54, grunge=0.38, industrial=0.45, verticality=0.46, greenness=0.42,
            building_families=("harbor_maritime", "warehouse_cargo", "mixed_use_shop", "residential_tenement"),
            alley_vibe="neon_market",
        ),
        DistrictSeed(
            district_id="east_foundry",
            name="East Foundry Industrial Docks & Refinery",
            cx=1280.0, cy=220.0, radius_m=560.0, preferred_yaw_deg=+12.0,
            palette="arden_industrial_gritty",
            wealth=0.24, grunge=0.78, industrial=0.95, verticality=0.78, greenness=0.14,
            building_families=("industrial_factory", "warehouse_cargo", "mixed_use_shop", "residential_tenement"),
            alley_vibe="industrial_catwalk",
        ),
        DistrictSeed(
            district_id="grand_starport",
            name="Grand Riverfront Starport & Trade Concourse",
            cx=1120.0, cy=960.0, radius_m=620.0, preferred_yaw_deg=+12.0,
            palette="arden_civic_slate_tower",
            wealth=0.82, grunge=0.18, industrial=0.38, verticality=0.84, greenness=0.48,
            building_families=("midrise_office", "civic_tower", "warehouse_cargo", "mixed_use_shop"),
            alley_vibe="industrial_catwalk",
        ),
    ]

    hubs = [
        # Inner Downtown & Core Hubs (0-deg rectilinear Downtown + Riverfront; Capitol Dome at (32.5,343.4) stays 100% rail-free!)
        HubAnchor("hub_capitol", "Capitol Civic Hub", 20.0, 480.0, 115.0, "capitol", True, True),
        HubAnchor("hub_downtown_waterfront", "Crescent Waterfront Concourse", 340.0, 360.0, 88.0, "capitol", True, True),
        HubAnchor("hub_grand_central", "Grand Central Riverfront Interchange", 560.0, 560.0, 105.0, "grand_central", True, True),
        HubAnchor("hub_neon_market", "Saffron Market Hub", -420.0, 740.0, 90.0, "midtown", True, True),
        HubAnchor("hub_midtown_south", "Midtown Bayfront Plaza", -620.0, 280.0, 88.0, "midtown", True, True),
        HubAnchor("hub_midtown_west", "Midtown West Harbor Hub", -1040.0, 600.0, 95.0, "midtown", True, True),
        HubAnchor("hub_uptown_north", "Uptown North Exchange", 260.0, 1180.0, 90.0, "capitol", True, True),
        # Outer Metropolitan Ring & Cross-River Hubs
        HubAnchor("hub_harbor_quay", "Maritime Harbor Quay Hub", -1440.0, 220.0, 88.0, "harbor", True, True),
        HubAnchor("hub_west_cove", "West Cove Maritime Terminal", -2120.0, 260.0, 85.0, "harbor", True, True),
        HubAnchor("hub_west_ridge", "West Ridge Transit Center", -1620.0, 960.0, 88.0, "midtown", True, True),
        HubAnchor("hub_hillside", "Hillside Old-Town Terrace Hub", -520.0, 1340.0, 90.0, "hillside", True, True),
        HubAnchor("hub_north_hills", "Arden North Crest Station", -940.0, 1780.0, 85.0, "hillside", True, True),
        HubAnchor("hub_uptown_east", "Uptown River Terrace Hub", 500.0, 1680.0, 88.0, "capitol", True, True),
        HubAnchor("hub_foundry", "East Foundry Industrial Hub", 1280.0, 260.0, 95.0, "foundry", True, True),
        HubAnchor("hub_foundry_docks", "East Industrial Port Docks", 2060.0, 120.0, 88.0, "foundry", True, True),
        HubAnchor("hub_starport", "Grand Starport Concourse", 1240.0, 940.0, 115.0, "starport", True, True),
        HubAnchor("hub_starport_east", "East Starport Logistics Hub", 2080.0, 820.0, 90.0, "starport", True, True),
        HubAnchor("hub_river_north", "Upper Arden Valley Exchange", 1480.0, 1600.0, 88.0, "starport", True, True),
    ]

    skyline_pockets = [
        # 1. DOMINANT DOWNTOWN CAPITOL & FINANCIAL MEGA-CORE (BY FAR the most skyscrapers!)
        SkylinePocket(
            "pocket_downtown_core",
            "Downtown Capitol & Crescent Financial Skyscraper Core",
            cx=80.0, cy=580.0, radius_m=720.0,
            style="downtown_core", max_height_m=500.0, tower_density=1.0, is_dominant_core=True,
        ),
        # 2. Secondary Pocket: Grand Starport & Riverfront Corporate Cluster
        SkylinePocket(
            "pocket_starport_trade",
            "Grand Starport & Riverfront Corporate Towers",
            cx=1380.0, cy=960.0, radius_m=460.0,
            style="corporate_hub", max_height_m=240.0, tower_density=0.72,
        ),
        # 3. Secondary Pocket: East Foundry Industrial Megatowers
        SkylinePocket(
            "pocket_east_foundry",
            "East Foundry Industrial Megatower Cluster",
            cx=1340.0, cy=220.0, radius_m=360.0,
            style="industrial_foundry", max_height_m=340.0, tower_density=0.65,
        ),
        # 4. Secondary Pocket: Midtown West Harbor Business & High-Rise Cluster
        SkylinePocket(
            "pocket_midtown_west",
            "Midtown West Harbor High-Rise Pocket",
            cx=-1060.0, cy=580.0, radius_m=350.0,
            style="midtown_towers", max_height_m=225.0, tower_density=0.58,
        ),
        # 5. Secondary Pocket: Uptown North Skygarden Towers
        SkylinePocket(
            "pocket_uptown_north",
            "Uptown North Skygarden Tower Pocket",
            cx=240.0, cy=1300.0, radius_m=270.0,
            style="uptown_skygarden", max_height_m=190.0, tower_density=0.48,
        ),
    ]

    return MeridianNextProfile(
        city_id="meridian_next_v2",
        title="Port Meridian Next",
        subtitle="Clean-Sheet Tensor-Field Coastal Metropolis — Skyscraper Pockets, Universal Any-to-Any Alleys & Native Multi-Layer Transit",
        seed=seed,
        bounds_xy=(-3750.0, -760.0, 3750.0, 2850.0),
        districts=districts,
        hubs=hubs,
        skyline_pockets=skyline_pockets,
        is_water_fn=meridian_is_water,
        shore_y_fn=meridian_shore_y,
        shore_tangent_fn=meridian_shore_tangent_rad,
        river_x_fn=river_center_x,
        river_tangent_fn=river_tangent_rad,
        river_dist_fn=river_signed_dist,
        elevation_fn=meridian_smooth_elevation_z,
        in_city_mask_fn=_meridian_next_in_city_mask,
        assets=assets,
        buildings_by_family=by_family,
        palettes=dict(DEFAULT_PALETTES),
    )


# ===========================================================================
# Second City Profile: Cinderhook Ecumenopolis Sector (Zero-Shoreline City-Planet Proof!)
# ===========================================================================
def _ecumenopolis_elevation_z(x: float, y: float) -> float:
    """Sculpted multi-tier continental megacity deck (8m central transit deck rising smoothly to 36m outer sectors)."""
    r = math.hypot(x, y)
    base = 10.0 + 18.0 * (1.0 - math.exp(-((r / 950.0) ** 2)))
    undul = 3.2 * math.sin(x / 420.0) * math.cos(y / 420.0) + 1.8 * math.cos((x - y) / 540.0)
    return round(base + undul, 3)


def _ecumenopolis_in_mask(x: float, y: float) -> bool:
    """Octagonal-superellipse landlocked cyberpunk megacity sector (~2.9 x 2.9 km, ~6.8 km^2 urban deck)."""
    ax, ay = abs(x) / 1460.0, abs(y) / 1460.0
    return (ax ** 3 + ay ** 3) <= 1.0


def build_ecumenopolis_sector_profile(seed: int = 202699) -> CityProfile:
    """Second City Profile proving true multi-city & ecumenopolis city-planet generalizability using the
    EXACT SAME clean-sheet `city_gen_v2` generator & `WorldReservationLedger`!

    Features:
      - Zero ocean shoreline / zero river (100% landlocked continental megacity deck!)
      - 3 dramatic stacked cyberpunk skyline megacores (Central Citadel + SE Foundry Smelter + NW Corporate Triad)
      - 16 concentric/radial hubs served by an 8-line underground subway web & 6 dual-tier swept elevated expressways!
    """
    assets, by_family = load_verified_asset_catalog()

    districts = [
        DistrictSeed(
            district_id="capitol_civic",
            name="Cinderhook Central Citadel Spire Core",
            cx=0.0, cy=0.0, radius_m=560.0, preferred_yaw_deg=0.0,
            palette="arden_civic_slate_tower",
            wealth=0.92, grunge=0.14, industrial=0.22, verticality=1.0, greenness=0.25,
            building_families=("civic_tower", "midrise_office", "mixed_use_shop", "residential_tenement"),
            alley_vibe="neon_market",
        ),
        DistrictSeed(
            district_id="east_foundry",
            name="Sector-9 Deep Foundry & Smelter Canyons",
            cx=860.0, cy=-460.0, radius_m=560.0, preferred_yaw_deg=+15.0,
            palette="arden_industrial_gritty",
            wealth=0.22, grunge=0.88, industrial=0.98, verticality=0.92, greenness=0.08,
            building_families=("industrial_factory", "warehouse_cargo", "mixed_use_shop", "residential_tenement"),
            alley_vibe="industrial_catwalk",
        ),
        DistrictSeed(
            district_id="neon_underworld",
            name="Neon Undercity Bazaar & Noodle Warrens",
            cx=-680.0, cy=-540.0, radius_m=520.0, preferred_yaw_deg=0.0,
            palette="arden_shanty_working",
            wealth=0.30, grunge=0.86, industrial=0.45, verticality=0.82, greenness=0.12,
            building_families=("mixed_use_shop", "residential_tenement", "warehouse_cargo", "midrise_office"),
            alley_vibe="neon_market",
        ),
        DistrictSeed(
            district_id="grand_starport",
            name="NW Corporate Triad & Orbital Trade Core",
            cx=-820.0, cy=560.0, radius_m=560.0, preferred_yaw_deg=-15.0,
            palette="arden_civic_slate_tower",
            wealth=0.85, grunge=0.18, industrial=0.36, verticality=0.94, greenness=0.32,
            building_families=("civic_tower", "midrise_office", "warehouse_cargo", "mixed_use_shop"),
            alley_vibe="civic_lantern",
        ),
        DistrictSeed(
            district_id="midtown_residential",
            name="NE High-Density Habitation Stacks",
            cx=740.0, cy=620.0, radius_m=580.0, preferred_yaw_deg=0.0,
            palette="arden_urban_street",
            wealth=0.58, grunge=0.34, industrial=0.26, verticality=0.84, greenness=0.40,
            building_families=("residential_tenement", "mixed_use_shop", "midrise_office", "civic_tower"),
            alley_vibe="civic_lantern",
        ),
    ]

    # 16 concentric + cardinal + diagonal Ecumenopolis transit hubs!
    hubs = [
        # Inner Ring (4 mega-hubs around Central Citadel)
        HubAnchor("ecu_core_north", "Citadel North Concourse", 0.0, 360.0, 105.0, "capitol", True, True),
        HubAnchor("ecu_core_east", "Citadel East Exchange", 380.0, 0.0, 100.0, "grand_central", True, True),
        HubAnchor("ecu_core_south", "Citadel South Hub", 0.0, -360.0, 100.0, "grand_central", True, True),
        HubAnchor("ecu_core_west", "Citadel West Terminal", -380.0, 0.0, 100.0, "midtown", True, True),
        # Outer Ring (8 cardinal + diagonal sector hubs)
        HubAnchor("ecu_outer_n", "North Habitation Spire Hub", 0.0, 1040.0, 90.0, "midtown", True, True),
        HubAnchor("ecu_outer_ne", "NE Habitation Stacks Hub", 820.0, 780.0, 90.0, "midtown", True, True),
        HubAnchor("ecu_outer_e", "East Logistics Terminus", 1120.0, 40.0, 95.0, "foundry", True, True),
        HubAnchor("ecu_outer_se", "Sector-9 Foundry Megahub", 880.0, -680.0, 105.0, "foundry", True, True),
        HubAnchor("ecu_outer_s", "South Freight Conduit Hub", 0.0, -1040.0, 90.0, "foundry", True, True),
        HubAnchor("ecu_outer_sw", "Neon Undercity Bazaar Hub", -820.0, -720.0, 95.0, "midtown", True, True),
        HubAnchor("ecu_outer_w", "West Orbital Concourse", -1120.0, 0.0, 95.0, "starport", True, True),
        HubAnchor("ecu_outer_nw", "Corporate Triad Megahub", -840.0, 760.0, 105.0, "starport", True, True),
    ]

    subway_lines: list[tuple[str, list[str], bool]] = [
        ("C1_Citadel_Inner_Ring", ["ecu_core_north", "ecu_core_east", "ecu_core_south", "ecu_core_west"], True),
        ("C2_Sector_Outer_Ring", ["ecu_outer_n", "ecu_outer_ne", "ecu_outer_e", "ecu_outer_se", "ecu_outer_s", "ecu_outer_sw", "ecu_outer_w", "ecu_outer_nw"], True),
        ("C3_NorthSouth_Spine", ["ecu_outer_n", "ecu_core_north", "ecu_core_south", "ecu_outer_s"], False),
        ("C4_EastWest_Express", ["ecu_outer_w", "ecu_core_west", "ecu_core_east", "ecu_outer_e"], False),
        ("C5_Diagonal_NW_SE", ["ecu_outer_nw", "ecu_core_north", "ecu_core_east", "ecu_outer_se"], False),
        ("C6_Diagonal_NE_SW", ["ecu_outer_ne", "ecu_core_east", "ecu_core_south", "ecu_outer_sw"], False),
        ("C7_Foundry_Freight_Line", ["ecu_outer_e", "ecu_outer_se", "ecu_core_south", "ecu_outer_sw"], False),
        ("C8_Triad_Spire_Line", ["ecu_outer_w", "ecu_outer_nw", "ecu_core_north", "ecu_outer_ne"], False),
    ]

    elevated_routes: list[tuple[str, list[str], bool, float]] = [
        ("E1_Citadel_Loop", ["ecu_core_north", "ecu_core_east", "ecu_core_south", "ecu_core_west"], True, 0.0),
        ("E2_Outer_Concentric_Ring", ["ecu_outer_n", "ecu_outer_ne", "ecu_outer_e", "ecu_outer_se", "ecu_outer_s", "ecu_outer_sw", "ecu_outer_w", "ecu_outer_nw"], True, 0.0),
        ("E3_EastWest_Skyway", ["ecu_outer_w", "ecu_core_west", "ecu_core_east", "ecu_outer_e"], False, 5.4),
        ("E4_NorthSouth_Skyway", ["ecu_outer_n", "ecu_core_north", "ecu_core_south", "ecu_outer_s"], False, 5.4),
        ("E5_Triad_Foundry_Diag", ["ecu_outer_nw", "ecu_core_west", "ecu_core_south", "ecu_outer_se"], False, 0.0),
        ("E6_Hab_Bazaar_Diag", ["ecu_outer_ne", "ecu_core_east", "ecu_core_north", "ecu_outer_nw"], False, 5.4),
    ]

    skyline_pockets = [
        # 3 Stacked Ecumenopolis Skyscraper Megacores!
        SkylinePocket(
            "ecu_pocket_citadel_core",
            "Cinderhook Central Citadel Spire Core",
            cx=0.0, cy=0.0, radius_m=560.0,
            style="downtown_core", max_height_m=540.0, tower_density=1.0, is_dominant_core=True,
        ),
        SkylinePocket(
            "ecu_pocket_foundry_mega",
            "Sector-9 Industrial Smelter Megacore",
            cx=860.0, cy=-520.0, radius_m=420.0,
            style="industrial_foundry", max_height_m=340.0, tower_density=0.82,
        ),
        SkylinePocket(
            "ecu_pocket_corporate_triad",
            "NW Corporate Triad Skyscraper Core",
            cx=-820.0, cy=560.0, radius_m=420.0,
            style="corporate_hub", max_height_m=340.0, tower_density=0.80,
        ),
        SkylinePocket(
            "ecu_pocket_hab_stacks",
            "NE High-Density Habitation Towers",
            cx=760.0, cy=620.0, radius_m=340.0,
            style="midtown_towers", max_height_m=240.0, tower_density=0.68,
        ),
    ]

    return CityProfile(
        city_id="ecumenopolis_sector_v2",
        title="Cinderhook Ecumenopolis Sector",
        subtitle="Multi-Core Cyberpunk City-Planet Sector — 3 Stacked Skyline Cores, 8-Line Subway & Dual-Tier Skyways",
        seed=seed,
        bounds_xy=(-1620.0, -1620.0, 1620.0, 1620.0),
        districts=districts,
        hubs=hubs,
        skyline_pockets=skyline_pockets,
        is_water_fn=lambda x, y, shore_margin=0.0, river_margin=0.0: False,
        shore_y_fn=lambda x: -9999.0,
        shore_tangent_fn=lambda x: 0.0,
        river_x_fn=lambda y: 9999.0,
        river_tangent_fn=lambda y: math.pi * 0.5,
        river_dist_fn=lambda x, y: 9999.0,
        elevation_fn=_ecumenopolis_elevation_z,
        in_city_mask_fn=_ecumenopolis_in_mask,
        assets=assets,
        buildings_by_family=by_family,
        palettes=dict(DEFAULT_PALETTES),
        subway_lines=subway_lines,
        elevated_routes=elevated_routes,
    )
