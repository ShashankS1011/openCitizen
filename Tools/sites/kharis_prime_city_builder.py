#!/usr/bin/env python3
"""Kharis Prime V1 — Compact Desert Canyon & Oasis Frontier Capital Hub (Example City #2).

Built 100% on the reusable planet-agnostic `Tools/sites/city_gen/` procedural engine, proving that
the exact same pipeline that builds a `9.2 km` temperate planetary metropolis (Port Meridian) scales
effortlessly down to an authentic, intimate **`~1.5 km` (`~750–1,050` buildings)** arid desert
frontier hub nestled inside a dramatic red-rock canyon & turquoise oasis gorge!

Generates **`Content/Places/kharis_prime_v1.json`** (`spacegame_modular_site_v2` format compatible
with `ASpaceSite` C++ runtime, version **`kharis_prime_v1`**):
  - **Compact Organic Frontier Scale (`~1.4–1.7 km` span, `~750–1,050` buildings, `2–4` stories max — ZERO giant skyscrapers!)**:
    1. `k1_oasis_grand_bazaar` — Tight sun-baked West & East Oasis Canyon Bazaar & Civic Core hugging the
       turquoise desert aquifer pool (`~400–520` low/mid-rise sandstone & terracotta buildings, Grand Bazaar
       Civic Promenade with `GRAND BAZAAR` portal + shaded procedural desert back-alleys!).
    2. `k2_desert_starport_refinery` — Adjacent Eastern Mesa Starport Apron & Ore-Refinery Yard
       (`~180–260` trade/industrial buildings + 4 starship landing pads + flight control tower) linked directly
       across the canyon gorge by a dramatic short canyon-spanning Maglev viaduct!
    3. `k3_mesa_rim_citadel` — Compact perched Western Red-Rock Citadel & Solar Observatory Overlook
       (`~90–140` 2–4 story sandstone civic/guild/observatory buildings overlooking the oasis pool!).
    4. **6 Small Cohesive Paved Sandstone Oasis & Mesa-Rim Hamlet Patches** (`10–30` clustered homes/shops on
       their own sandstone terrace pads, `0` singletons on bare sand!), including a stepped Mesa-Rim Vista
       Terrace (`vista_terrace=True`) looking straight across the canyon to the oasis hub & red-rock cliffs!
  - **Full Reusable `city_gen/` Parity at Frontier Scale**:
    * ALL `24/24` brand-new `micro_kit_urban_streetscape` (`mkst_*`) parts wired cleanly into promenades,
      plazas, shaded alleys, transit stops, mesa hamlets, stepped stairs & flat roofs!
    * `~60–90` enterable multi-floor interiors across ALL `3/3` districts & ALL `6/6` hamlet patches via
      `city_gen.interior_variant_multiplier` (`180`-variant catalog, `18/18` Wave 1–3 archetypes!).
    * `~50–80` tight shaded desert back-alleys + `~45–75` stepped sandstone stairs (`gw_stairs` + `mkst_hillside_stair_railing_flight_4m`).
    * `2` clean connected desert sci-fi transit lines (`M1` Canyon-Crossing Maglev + `T1` Oasis Street Tram,
      serving `3/3` hubs & `3/3` districts with `0` disconnected stubs and `0` road cars!).

Usage:
    python3 Tools/sites/kharis_prime_city_builder.py
    python3 Tools/sites/kharis_prime_city_builder.py --out Content/Places/kharis_prime_v1.json
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from collections import deque
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from city_gen import (  # noqa: E402
    DISTRICT_STYLE_PROFILES,
    MICRO_KIT_URBAN_STREETSCAPE_PARTS,
    URBAN_SIGNAGE_REMAP_RULES,
    AlleyAndBlockGenerator,
    EnterableInteriorPlacer,
    InteriorVariantPicker,
    MaglevSpanSpec,
    NeighborhoodPatchGenerator,
    PatchSpec,
    StreetTramStopSpec,
    TransitHubSpec,
    TransitNetworkGenerator,
    generate_catalog,
    patch_world_bounds,
)

REGISTRY_PATH = PROJECT / "SourceAssets" / "generated" / "modular_master_registry.json"
URBAN_KIT_MANIFEST_PATH = (
    PROJECT / "SourceAssets" / "generated" / "loc_kit" / "urban_street_kit" / "urban_street_kit_manifest.json"
)
GROUNDWORKS_MANIFEST_PATH = (
    PROJECT / "SourceAssets" / "generated" / "loc_kit" / "groundworks_kit" / "groundworks_kit_manifest.json"
)
DEFAULT_OUT = PROJECT / "Content" / "Places" / "kharis_prime_v1.json"

WATER_Z = 2.0
LOT_PITCH = 48.0

# Canonical Compact Frontier Hub Frames (imported identically by `preview_kharis_prime.py`!)
PROMENADE_ORIGIN = (-185.0, +20.0)
PROMENADE_YAW = +12.0  # Runs WSW -> ENE along West Oasis Bank with Red-Rock Mesa Citadel rising behind!

DESERT_ALLEY_ORIGIN = (+185.0, +55.0)
DESERT_ALLEY_YAW = -14.0  # Intimate shaded desert bazaar & smuggler back-alley on East Oasis Bank!

CITADEL_ORIGIN = (-550.0, +210.0)
CITADEL_YAW = +22.0  # Compact Western Red-Rock Citadel & Observatory Mesa (`Z = 48 m`)

STARPORT_ORIGIN = (+485.0, -130.0)
STARPORT_YAW = -22.0  # Adjacent Eastern Mesa Starport Apron & Ore Refinery Yard (`Z = 28 m`)

VISTA_PATCH_ID = "p_k_vista_se_mesa"
VISTA_PATCH_ORIGIN = (+390.0, -545.0)
VISTA_PATCH_YAW = 216.0  # Local -Y points NW (+126 deg) straight across the canyon to Oasis Bazaar & Mesa Citadel!


def local_to_world(lx: float, ly: float, origin: tuple[float, float], yaw_deg: float) -> tuple[float, float]:
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    return (origin[0] + lx * c - ly * s, origin[1] + lx * s + ly * c)


def world_to_local(wx: float, wy: float, origin: tuple[float, float], yaw_deg: float) -> tuple[float, float]:
    rad = math.radians(-yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    dx, dy = wx - origin[0], wy - origin[1]
    return (dx * c - dy * s, dx * s + dy * c)


def _exp_gauss(d: float) -> float:
    return math.exp(-min(60.0, max(0.0, d)))


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / max(1e-6, edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


# ===========================================================================
# 1. Analytical Compact Red-Rock Oasis Canyon, Turquoise Aquifer & Towering Outer Mesas
# ===========================================================================
def _canyon_raw_x(y: float) -> float:
    return (
        0.28 * y
        + 130.0 * math.sin(y / 460.0 + 0.30)
        + 48.0 * math.cos(y / 220.0 - 0.50)
    )


_CANYON_X0 = _canyon_raw_x(0.0)


def canyon_center_x(y: float) -> float:
    """Winding Red-Rock Oasis Gorge meandering from SW through (0, 0) out NNE."""
    return _canyon_raw_x(y) - _CANYON_X0


def oasis_half_width(y: float) -> float:
    """Jewel-like Turquoise Oasis Aquifer Pool (~64 m half-width at center) narrowing gracefully
    into a ~24–32 m stepped canyon aqueduct canal and terminating naturally in a red-rock
    box-canyon oasis spring headwall around `y = +820 m` (ZERO trench slicing through northern mesas!)."""
    if y > 860.0:
        return -120.0
    reservoir = 36.0 * _exp_gauss((abs(y - 10.0) / 260.0) ** 2.2)
    south_basin = 12.0 * _exp_gauss(((y + 520.0) / 180.0) ** 2)
    north_basin = 14.0 * _exp_gauss(((y - 580.0) / 170.0) ** 2)
    ripple = 4.5 * math.sin(y / 145.0 + 0.4)
    w = max(20.0, 26.0 + reservoir + south_basin + north_basin + ripple)
    # Taper smoothly to a rounded desert spring headpool between y=+700 and y=+860
    if y > 700.0:
        t_head = _smoothstep(700.0, 855.0, y)
        w = w * (1.0 - t_head) - 65.0 * (t_head ** 2)
    return w


def canyon_signed_dist(x: float, y: float) -> float:
    """Perpendicular signed distance outside the turquoise oasis pool/canal (<0 in water, >0 on land)."""
    cx = canyon_center_x(y)
    dx_dy = (canyon_center_x(y + 15.0) - canyon_center_x(y - 15.0)) / 30.0
    cos_t = 1.0 / math.hypot(1.0, dx_dy)
    hw = oasis_half_width(y)
    if y > 780.0:
        # Rounded radial distance around the north headspring cove at (canyon_center_x(780), 780)
        hx = canyon_center_x(780.0)
        rad_head = math.hypot(x - hx, y - 780.0) - 24.0
        return max(abs(x - cx) * cos_t - hw, rad_head)
    return abs(x - cx) * cos_t - hw


def is_water(x: float, y: float, shore_margin: float = 0.0, river_margin: float = 0.0) -> bool:
    """True if (x, y) lies inside the turquoise oasis aquifer pool or canyon aqueduct canal."""
    margin = max(shore_margin, river_margin)
    return canyon_signed_dist(x, y) < margin


def kharis_terrain_z(x: float, y: float) -> float:
    """Sculpted Red-Rock Desert Canyon, Terraced Oasis Benches & Vast Towering Empty Outer Mesas:
      - Oasis Aquifer Bed: carved cleanly to `Z = -5.5 m` beneath `WATER_Z = 2.0 m`
      - Inner Oasis Bazaar & Canal Quays (`sd in [0..260 m]`): sunlit sandstone ledges (`Z = 7..18 m`)
      - Mid-Canyon Starport & Mesa Ledges (`sd in [260..720 m]`): stepped sandstone benches (`Z = 18..52 m`)
      - Towering Stratified Monument-Valley Red-Rock Mesas & Cliffs (`130–245 m` tall!) encircling the
        intimate 1.5 km frontier hub and opening onto vast empty sunlit desert plains & spires!"""
    sd = canyon_signed_dist(x, y)

    if sd < 0.0:
        depth = min(1.0, -sd / 28.0)
        return WATER_Z - 1.0 - 6.8 * (depth ** 0.85)

    # Canyon floor -> stepped desert sandstone terraces -> dramatic mesa escarpments!
    bank_rise = 6.2 + 9.5 * _smoothstep(0.0, 210.0, sd)
    mid_bench = 24.0 * _smoothstep(180.0, 560.0, sd)
    mesa_wall = 44.0 * _smoothstep(540.0, 1080.0, sd)
    outer_desert = 28.0 * _smoothstep(1150.0, 2400.0, sd)

    # Organic canyon undulations & eroded sandstone arroyos
    strata_var = (
        12.0 * math.sin(x / 460.0 + 0.5 * math.cos(y / 440.0))
        + 7.5 * math.cos((x * 0.7 - y * 0.7) / 260.0)
        + 3.5 * math.sin((x + y) / 130.0)
    ) * _smoothstep(90.0, 420.0, sd)

    # Dramatic dry side-arroyo slicing between the Oasis Core & Starport Mesa so our Canyon Maglev Bridge
    # leaps visibly across a carved red-rock gorge (`X in [140..360], Y ≈ -70`)!
    gorge_dip = -12.0 * _exp_gauss(((x - 245.0) / 95.0) ** 2) * _exp_gauss(((y + 65.0) / 115.0) ** 2)

    # Iconic flat-topped Monument-Valley Red-Rock Mesas & Craggy Buttes (135–245 m tall!) framing the compact hub!
    buttes = 0.0
    for bx, by, brx, bry, bh, bang in (
        # Near-rim dramatic red-rock cliffs framing the oasis canyon & skyline (all clear of headspring!)
        (-1340.0,  +720.0, 460.0, 290.0, 165.0, +20.0),
        (-1480.0,  -360.0, 410.0, 310.0, 148.0, -14.0),
        ( -540.0, +1380.0, 500.0, 290.0, 178.0, +12.0),
        ( +680.0, +1440.0, 520.0, 310.0, 172.0, -22.0),
        (+1420.0,  +480.0, 440.0, 320.0, 158.0, +16.0),
        (+1500.0,  -780.0, 450.0, 310.0, 144.0, -24.0),
        ( -960.0, -1240.0, 440.0, 290.0, 138.0, +26.0),
        # Far horizon towering desert cathedral buttes & red-rock mesas (visible in aerials & eye-level!)
        (-2850.0, +2100.0, 740.0, 440.0, 225.0, +14.0),
        ( +120.0, +2650.0, 820.0, 480.0, 235.0,  -6.0),
        (+2750.0, +1950.0, 680.0, 440.0, 215.0, -20.0),
        (+3150.0,  -220.0, 640.0, 460.0, 192.0, +12.0),
        (-3100.0,  +240.0, 640.0, 480.0, 202.0, -18.0),
    ):
        blx, bly = world_to_local(x, y, (bx, by), bang)
        # Angular faceted erosion warp so mesas look like real fractured Utah/Wadi Rum buttes, NOT smooth cones!
        ang_b = math.atan2(bly, blx + 1e-6)
        facet = 1.0 + 0.14 * math.sin(3.0 * ang_b + bx * 0.01) + 0.08 * math.cos(5.0 * ang_b - by * 0.01) + 0.05 * math.sin(9.0 * ang_b)
        r_b = math.hypot(blx / brx, bly / bry) * facet
        plateau = 1.0 - _smoothstep(0.60, 1.08, r_b)
        # Add craggy talus spur steps around mesa skirts
        talus = 0.24 * (1.0 - _smoothstep(0.95, 1.38, r_b))
        buttes = max(buttes, bh * min(1.0, plateau + talus))

    z = bank_rise + mid_bench + mesa_wall + outer_desert + strata_var + gorge_dip + buttes

    # Subtle sandstone geological stratification benches on cliffs
    if sd > 260.0:
        st_blend = _smoothstep(260.0, 680.0, sd) * 0.22
        step_z = math.floor(z / 16.0) * 16.0 + 16.0 * _smoothstep(0.18, 0.82, (z % 16.0) / 16.0)
        z = z * (1.0 - st_blend) + step_z * st_blend

    # Engineered Compact Frontier Hero Plateaus (smooth sandstone escarpment blends!)
    # A. West Oasis Grand Bazaar Promenade Shelf (`PROMENADE_ORIGIN`, Z = 10.0 m)
    plx, ply = world_to_local(x, y, PROMENADE_ORIGIN, PROMENADE_YAW)
    w_prom = _exp_gauss((max(0.0, abs(plx) - 120.0) / 48.0) ** 2) * _exp_gauss((max(0.0, abs(ply) - 56.0) / 40.0) ** 2)
    z = z * (1.0 - w_prom) + 10.0 * w_prom

    # B. East Oasis Bank Shaded Back-Alley Terrace (`DESERT_ALLEY_ORIGIN`, Z = 14.0 m)
    alx, aly = world_to_local(x, y, DESERT_ALLEY_ORIGIN, DESERT_ALLEY_YAW)
    w_ally = _exp_gauss((max(0.0, abs(alx) - 72.0) / 42.0) ** 2) * _exp_gauss((max(0.0, abs(aly) - 48.0) / 36.0) ** 2)
    z = z * (1.0 - w_ally) + 14.0 * w_ally

    # C. Compact Western Red-Rock Citadel & Observatory Mesa (`CITADEL_ORIGIN`, Z = 48.0 m!)
    clx, cly = world_to_local(x, y, CITADEL_ORIGIN, CITADEL_YAW)
    w_cit = _exp_gauss((max(0.0, abs(clx) - 125.0) / 56.0) ** 2) * _exp_gauss((max(0.0, abs(cly) - 105.0) / 52.0) ** 2)
    z = z * (1.0 - w_cit) + 48.0 * w_cit

    # D. Adjacent Eastern Mesa Starport Apron & Ore Refinery Shelf (`STARPORT_ORIGIN`, Z = 28.0 m!)
    slx, sly = world_to_local(x, y, STARPORT_ORIGIN, STARPORT_YAW)
    w_sp = _exp_gauss((max(0.0, abs(slx) - 185.0) / 68.0) ** 2) * _exp_gauss((max(0.0, abs(sly) - 135.0) / 58.0) ** 2)
    z = z * (1.0 - w_sp) + 28.0 * w_sp

    # E. Hero SE Mesa-Rim Vista Patch (`VISTA_PATCH_ORIGIN`, yaw=216 deg)
    #    Slopes smoothly downhill along local -Y (toward NW oasis canyon!) from Z=44m down to Z=32m!
    vlx, vly = world_to_local(x, y, VISTA_PATCH_ORIGIN, VISTA_PATCH_YAW)
    w_vis = _exp_gauss((max(0.0, abs(vlx) - 96.0) / 56.0) ** 2) * _exp_gauss((max(0.0, abs(vly) - 82.0) / 52.0) ** 2)
    vis_target = 38.0 + 0.085 * vly
    z = z * (1.0 - w_vis) + vis_target * w_vis

    return max(WATER_Z + 1.5, z)


def terrace_z(x: float, y: float) -> float:
    """Snaps terrain elevation cleanly to 4.0 m architectural sandstone mesa terraces."""
    nz = kharis_terrain_z(x, y)
    return round(max(6.0, math.ceil((nz + 0.35) / 4.0) * 4.0), 2)


# ===========================================================================
# 2. Compact Frontier Hub Urban Density Field (~1.4–1.7 km Organic Footprint!)
# ===========================================================================
def _warp_xy(x: float, y: float) -> tuple[float, float]:
    wx = 44.0 * math.sin(y / 210.0 + 0.45 * math.cos(x / 240.0)) + 20.0 * math.cos((x * 0.6 + y * 0.8) / 130.0)
    wy = 44.0 * math.cos(x / 220.0 - 0.45 * math.sin(y / 230.0)) + 20.0 * math.sin((x * 0.7 - y * 0.7) / 125.0)
    return (x + wx, y + wy)


def _rot_gauss(
    x: float, y: float, cx: float, cy: float, ang_deg: float, rx: float, ry: float, weight: float = 1.0
) -> float:
    lx, ly = world_to_local(x, y, (cx, cy), ang_deg)
    return weight * _exp_gauss((lx / rx) ** 2 + (ly / ry) ** 2)


def urban_density(x: float, y: float) -> float:
    """Compact Frontier Desert Hub Density Field in [0.0, 1.2] (~1.2 km core surrounded by vast open desert!):
      - >= 0.72 : Tight Oasis Bazaar, Starport Apron & Citadel Core
      - 0.50..0.72 : Stepped Sandstone Canyon Rim Terraces
      - < 0.50  : Open red-rock desert canyon & cliffs hosting 6 small cohesive paved hamlet patches (`0` singletons!)"""
    if is_water(x, y, shore_margin=10.0):
        return 0.0
    wx, wy = _warp_xy(x, y)
    mx = x + 0.45 * (wx - x)
    my = y + 0.45 * (wy - y)
    kernels = [
        # k1: Tight Central Mos Eisley Oasis Bazaar & Shanty Core (West + East banks around the turquoise aquifer pool!)
        _rot_gauss(mx, my, -225.0,  +20.0, +12.0, 315.0, 290.0, 1.16),
        _rot_gauss(mx, my, +210.0,  +75.0, -14.0, 265.0, 245.0, 1.12),
        _rot_gauss(wx, wy, -175.0, -235.0,  +8.0, 205.0, 175.0, 0.88),
        _rot_gauss(wx, wy,  -60.0, +270.0, +16.0, 195.0, 165.0, 0.86),
        # k2: Adjacent Eastern Mesa Dusty Starport Bays & Ore-Refinery Yard
        _rot_gauss(mx, my, +505.0, -135.0, -22.0, 310.0, 260.0, 1.14),
        # k3: Compact Perched Western Red-Rock Mesa Guild & Moisture Terraces
        _rot_gauss(mx, my, -560.0, +215.0, +22.0, 240.0, 215.0, 1.10),
    ]
    return min(1.2, max(kernels))


# ===========================================================================
# 3. 7 Small Cohesive Paved Sandstone Oasis & Mesa-Rim Shanty Hamlet Patches (`0` Singletons!)
# ===========================================================================
NEIGHBORHOOD_PATCHES: tuple[PatchSpec, ...] = (
    # HERO SHOT 4 VISTA PATCH: Compact Stepped Sandstone Mesa-Rim Terrace looking NW across the canyon to Oasis Hub & Citadel!
    PatchSpec(VISTA_PATCH_ID,            1, VISTA_PATCH_ORIGIN[0], VISTA_PATCH_ORIGIN[1], VISTA_PATCH_YAW, 4, 3, "rect_bevel", "desert_mesa", "k2_desert_starport_refinery", vista_terrace=True),
    # 6 Intimate Cohesive Desert Oasis & Canyon-Ledge Shanty Enclaves (`10–30` clustered homes/shops each on paved sandstone pads!)
    PatchSpec("p_k_hamlet_south_oasis",  2, -230.0, -565.0, -16.0, 4, 3, "stepped",    "desert_oasis",  "k1_oasis_grand_bazaar"),
    PatchSpec("p_k_hamlet_north_gorge",  2, +385.0, +535.0, +26.0, 4, 3, "crescent",   "desert_slum",   "k1_oasis_grand_bazaar"),
    PatchSpec("p_k_hamlet_west_bench",   2, -665.0, -245.0, +16.0, 4, 3, "courtyard",  "desert_bazaar", "k3_mesa_rim_citadel"),
    PatchSpec("p_k_hamlet_east_scrap",   2, +745.0, -425.0, -20.0, 3, 3, "l_shape",    "desert_refinery", "k2_desert_starport_refinery"),
    PatchSpec("p_k_hamlet_ne_ridge",     3, +655.0, +335.0, -24.0, 3, 3, "rect_bevel", "desert_mesa",   "k2_desert_starport_refinery"),
    PatchSpec("p_k_hamlet_nw_terrace",   3, -395.0, +580.0, +14.0, 3, 3, "ridge_bar",  "desert_oasis",  "k3_mesa_rim_citadel"),
)


def urban_crust_weight(x: float, y: float) -> float:
    """Blends compacted desert sandstone paving cleanly beneath the compact hub & all 6 paved hamlets."""
    d = urban_density(x, y)
    w = _smoothstep(0.44, 0.72, d)
    for p in NEIGHBORHOOD_PATCHES:
        hx, hy, r_lim = patch_world_bounds(p)
        if abs(x - p.cx) > r_lim or abs(y - p.cy) > r_lim:
            continue
        lx, ly = world_to_local(x, y, (p.cx, p.cy), p.yaw_deg)
        dx = max(0.0, abs(lx) - hx)
        dy = max(0.0, abs(ly) - hy)
        w = max(w, _exp_gauss((dx * dx + dy * dy) / (22.0 * 22.0)))
    return min(1.0, w)


# ===========================================================================
# 4. Unified Kharis Desert Sci-Fi Material Palettes (Warm Sun-Baked Sandstone / Ochre / Bronze)
# ===========================================================================
KHARIS_DESERT_PALETTES: dict[str, dict[str, Any]] = {
    "kharis_sandstone_civic": {
        "mode": "preserve_native_pbr",
        "climate": "Arid",
        "wealth": "Pristine",
        "material_override": "/Game/Materials/PBR/Instances/MI_Sandstone_Arid_Pristine",
        "k_wall": {"base_color": [0.84, 0.70, 0.54], "metallic": 0.06, "roughness": 0.52},
        "k_trim": {"base_color": [0.42, 0.31, 0.22], "metallic": 0.72, "roughness": 0.36},
        "k_accent": {"base_color": [0.16, 0.76, 0.72], "metallic": 0.25, "roughness": 0.30},
    },
    "kharis_terracotta_bazaar": {
        "mode": "preserve_native_pbr",
        "climate": "Arid",
        "wealth": "Standard",
        "material_override": "/Game/Materials/PBR/Instances/MI_AdobePlaster_Arid_Standard",
        "k_wall": {"base_color": [0.76, 0.52, 0.36], "metallic": 0.04, "roughness": 0.64},
        "k_trim": {"base_color": [0.36, 0.25, 0.18], "metallic": 0.62, "roughness": 0.44},
        "k_accent": {"base_color": [0.92, 0.62, 0.20], "metallic": 0.45, "roughness": 0.32},
    },
    "kharis_citadel_bronze": {
        "mode": "preserve_native_pbr",
        "climate": "Arid",
        "wealth": "Pristine",
        "material_override": "/Game/Materials/PBR/Instances/MI_CivicTitanium_Arid_Pristine",
        "k_wall": {"base_color": [0.89, 0.80, 0.66], "metallic": 0.14, "roughness": 0.40},
        "k_trim": {"base_color": [0.68, 0.52, 0.30], "metallic": 0.84, "roughness": 0.28},
        "k_accent": {"base_color": [0.18, 0.84, 0.82], "metallic": 0.22, "roughness": 0.24},
    },
    "kharis_ochre_terrace": {
        "mode": "preserve_native_pbr",
        "climate": "Arid",
        "wealth": "Standard",
        "material_override": "/Game/Materials/PBR/Instances/MI_Sandstone_Arid_Standard",
        "k_wall": {"base_color": [0.68, 0.50, 0.35], "metallic": 0.0, "roughness": 0.68},
        "k_trim": {"base_color": [0.32, 0.23, 0.17], "metallic": 0.14, "roughness": 0.52},
        "k_accent": {"base_color": [0.86, 0.64, 0.32], "metallic": 0.72, "roughness": 0.34},
    },
    "kharis_ore_refinery": {
        "mode": "preserve_native_pbr",
        "climate": "Arid",
        "wealth": "Weathered",
        "material_override": "/Game/Materials/PBR/Instances/MI_IndustrialSteel_Arid_Frontier",
        "k_wall": {"base_color": [0.46, 0.32, 0.24], "metallic": 0.54, "roughness": 0.68},
        "k_trim": {"base_color": [0.28, 0.22, 0.18], "metallic": 0.68, "roughness": 0.58},
        "k_accent": {"base_color": [0.94, 0.48, 0.12], "metallic": 0.24, "roughness": 0.44},
    },
    "kharis_canyon_shanty": {
        "mode": "preserve_native_pbr",
        "climate": "Arid",
        "wealth": "Frontier",
        "material_override": "/Game/Materials/PBR/Instances/MI_AdobePlaster_Arid_Frontier",
        "k_wall": {"base_color": [0.64, 0.44, 0.30], "metallic": 0.18, "roughness": 0.78},
        "k_trim": {"base_color": [0.34, 0.24, 0.18], "metallic": 0.52, "roughness": 0.72},
        "k_accent": {"base_color": [0.90, 0.52, 0.16], "metallic": 0.18, "roughness": 0.54},
    },
    "kharis_basalt_apron": {
        "mode": "preserve_native_pbr",
        "climate": "Arid",
        "wealth": "Standard",
        "material_override": "/Game/Materials/PBR/Instances/MI_BrutalistConcrete_Arid_Standard",
        "k_wall": {"base_color": [0.34, 0.29, 0.25], "metallic": 0.12, "roughness": 0.64},
        "k_trim": {"base_color": [0.56, 0.40, 0.26], "metallic": 0.64, "roughness": 0.38},
        "k_accent": {"base_color": [0.94, 0.68, 0.24], "metallic": 0.30, "roughness": 0.36},
    },
}


# ===========================================================================
# 5. Registry Catalog & Spatial Occupancy
# ===========================================================================
class RegistryCatalog:
    def __init__(self) -> None:
        reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        self.parts: dict[str, dict[str, Any]] = {}
        for kit in reg.get("modular_kits", []):
            ue_folder = kit["ue_content_folder"].rstrip("/")
            for p in kit.get("parts", []):
                pid = p["id"]
                self.parts[pid] = {
                    "id": pid,
                    "culture": kit["culture"],
                    "ue_mesh": f"{ue_folder}/SM_{pid}.SM_{pid}",
                    "visual_glb": p.get("visual_glb", ""),
                    "triangles": int(p.get("triangles", 0)),
                    "bounds_min": p.get("bounds_min") or [-8.0, -8.0, 0.0],
                    "bounds_max": p.get("bounds_max") or [8.0, 8.0, 16.0],
                }
        for mpath, culture in ((URBAN_KIT_MANIFEST_PATH, "urban_street_kit"), (GROUNDWORKS_MANIFEST_PATH, "groundworks_kit")):
            if mpath.exists():
                man = json.loads(mpath.read_text(encoding="utf-8"))
                for item in man.get("parts", man.get("modules", [])):
                    pid = item["id"]
                    self.parts[pid] = {
                        "id": pid,
                        "culture": culture,
                        "ue_mesh": item["ue_static_mesh"],
                        "visual_glb": item["visual_glb"],
                        "triangles": int(item.get("triangles", item.get("tris", 0))),
                        "bounds_min": item.get("bounds_min", [-8.0, -8.0, -4.0]),
                        "bounds_max": item.get("bounds_max", [8.0, 8.0, 4.0]),
                    }

    def get(self, part_id: str) -> dict[str, Any]:
        if part_id not in self.parts:
            raise KeyError(f"Part '{part_id}' not found in modular_master_registry.json / manifests!")
        return self.parts[part_id]


class SpatialOccupancy:
    def __init__(self, cell_size: float = 48.0) -> None:
        self.cs = cell_size
        self._cells: dict[tuple[int, int], list[tuple[float, float, float]]] = {}

    def add(self, x: float, y: float, radius: float) -> None:
        r = max(2.0, radius)
        ix0, ix1 = int(math.floor((x - r) / self.cs)), int(math.floor((x + r) / self.cs))
        iy0, iy1 = int(math.floor((y - r) / self.cs)), int(math.floor((y + r) / self.cs))
        item = (x, y, r)
        for iy in range(iy0, iy1 + 1):
            for ix in range(ix0, ix1 + 1):
                self._cells.setdefault((ix, iy), []).append(item)

    def overlaps(self, x: float, y: float, radius: float) -> bool:
        ix0, ix1 = int(math.floor((x - radius - 48.0) / self.cs)), int(math.floor((x + radius + 48.0) / self.cs))
        iy0, iy1 = int(math.floor((y - radius - 48.0) / self.cs)), int(math.floor((y + radius + 48.0) / self.cs))
        for iy in range(iy0, iy1 + 1):
            for ix in range(ix0, ix1 + 1):
                for ox, oy, orad in self._cells.get((ix, iy), ()):
                    md = radius + orad
                    if (x - ox) ** 2 + (y - oy) ** 2 < md * md:
                        return True
        return False


# ===========================================================================
# 6. KharisPrimeArchitect (Compact Frontier Hub Built 100% on `Tools/sites/city_gen/`)
# ===========================================================================
class KharisPrimeArchitect:
    def __init__(self, catalog: RegistryCatalog, seed: int = 202609) -> None:
        self.cat = catalog
        self.seed = seed
        self.rng = random.Random(seed)

        self._blocks: list[str] = []
        self._block_part_ids: list[str] = []
        self._block_idx: dict[str, int] = {}
        self._palettes: list[str] = []
        self._pal_idx: dict[str, int] = {}

        self.instances: list[list[Any]] = []
        self.pads: list[dict[str, Any]] = []
        self.lights: list[dict[str, Any]] = []
        self.npc_spots: list[dict[str, Any]] = []
        self.walk_paths: list[dict[str, Any]] = []
        self.player_spots: dict[str, dict[str, Any]] = {}
        self.enterable: dict[str, dict[str, Any]] = {}
        self.districts: list[dict[str, Any]] = []
        self.clear_boxes: list[dict[str, Any]] = []
        self.approach: dict[str, Any] = {}

        self.occ = SpatialOccupancy(cell_size=48.0)
        self.patch_reports: list[dict[str, Any]] = []
        self.singleton_buildings_on_sand: int = 0

        # Reusable planet-agnostic SpaceGame `city_gen/` procedural engines!
        self.variant_catalog = generate_catalog(variants_per_archetype=10)
        self.variant_picker = InteriorVariantPicker(self.variant_catalog, seed=seed + 77)
        self.enterable_placer = EnterableInteriorPlacer(self.variant_picker)
        self.alley_gen = AlleyAndBlockGenerator(seed=seed + 101)
        self.transit_gen = TransitNetworkGenerator()
        self.patch_gen = NeighborhoodPatchGenerator(seed=seed + 202)
        self.transit_report: dict[str, Any] = {}
        self.desert_alley_info: dict[str, Any] = {}

        self.building_counts: dict[str, int] = {"ring1": 0, "ring2": 0, "ring3": 0}
        self.band_buildings: dict[str, int] = {
            "band1_core": 0,
            "band2_inner": 0,
            "patch_tier1_terrace": 0,
            "patch_tier2_village": 0,
            "patch_tier3_hamlet": 0,
        }
        self.region_buildings: dict[str, int] = {}
        self.instance_counts: dict[str, int] = {"ring1": 0, "ring2": 0, "ring3": 0}
        self.mkst_part_counts: dict[str, int] = {}
        self.street_stats: dict[str, int] = {
            "scifi_grand_promenades": 0,
            "octagonal_concourse_plazas": 0,
            "gw_stone_concourses": 0,
            "gw_plaza_courtyard_tiles": 0,
            "gw_terrace_pads_24m": 0,
            "gw_terrace_pads_12m": 0,
            "gw_stairs_and_ramps": 0,
            "mkst_stair_flights": 0,
            "city_block_plinths": 0,
            "mag_skyway_viaducts": 0,
            "shopfront_arcades": 0,
            "tier1_micro_props": 0,
            "mkst_micro_props": 0,
        }

    def _ensure_block(self, part_id: str) -> int:
        if part_id in self._block_idx:
            return self._block_idx[part_id]
        rec = self.cat.get(part_id)
        idx = len(self._blocks)
        self._blocks.append(rec["ue_mesh"])
        self._block_part_ids.append(part_id)
        self._block_idx[part_id] = idx
        return idx

    def _ensure_palette(self, pal_name: str) -> int:
        if pal_name not in KHARIS_DESERT_PALETTES:
            pal_name = "kharis_sandstone_civic"
        if pal_name in self._pal_idx:
            return self._pal_idx[pal_name]
        idx = len(self._palettes)
        self._palettes.append(pal_name)
        self._pal_idx[pal_name] = idx
        return idx

    def place(
        self,
        part_id: str,
        x: float,
        y: float,
        z: float,
        *,
        yaw: float = 0.0,
        pitch: float = 0.0,
        roll: float = 0.0,
        scale: float = 1.0,
        palette: str = "kharis_sandstone_civic",
        ring: int = 1,
        district: str = "k1_oasis_grand_bazaar",
        is_building: bool = False,
        building_weight: int = 1,
        band: str | None = None,
    ) -> None:
        bi = self._ensure_block(part_id)
        pi = self._ensure_palette(palette)
        row: list[Any] = [bi, pi, round(x, 2), round(y, 2), round(z, 2), round(yaw % 360.0, 2)]
        if abs(pitch) > 1e-3 or abs(roll) > 1e-3 or abs(scale - 1.0) > 1e-3:
            row.extend([round(pitch, 2), round(roll, 2), round(scale, 3)])
        self.instances.append(row)

        rk = f"ring{max(1, min(3, ring))}"
        self.instance_counts[rk] += 1
        if is_building:
            self.building_counts[rk] += building_weight
            self.region_buildings[district] = self.region_buildings.get(district, 0) + building_weight
            if band and band in self.band_buildings:
                self.band_buildings[band] += building_weight

        if part_id == "urb_boulevard_4lane_32m":
            self.street_stats["scifi_grand_promenades"] += 1
        elif part_id == "urb_intersection_plaza_32m":
            self.street_stats["octagonal_concourse_plazas"] += 1
        elif part_id == "gw_paved_road_straight_16m":
            self.street_stats["gw_stone_concourses"] += 1
        elif part_id == "gw_plaza_courtyard_tile_16m":
            self.street_stats["gw_plaza_courtyard_tiles"] += 1
        elif part_id == "gw_concrete_terrace_pad_24m":
            self.street_stats["gw_terrace_pads_24m"] += 1
        elif part_id == "gw_concrete_terrace_pad_12m":
            self.street_stats["gw_terrace_pads_12m"] += 1
        elif part_id in ("gw_concrete_grand_stairs_8m", "gw_access_ramp_12m", "urb_grand_civic_stairs_16m"):
            self.street_stats["gw_stairs_and_ramps"] += 1
        elif part_id == "mkst_hillside_stair_railing_flight_4m":
            self.street_stats["mkst_stair_flights"] += 1
            self.street_stats["gw_stairs_and_ramps"] += 1
        elif part_id == "urb_city_block_plinth_48m":
            self.street_stats["city_block_plinths"] += 1
        elif part_id in ("mc6_elevated_maglev_viaduct_64m", "urb_highway_viaduct_48m"):
            self.street_stats["mag_skyway_viaducts"] += 1
        elif part_id == "urb_shopfront_arcade_24m":
            self.street_stats["shopfront_arcades"] += 1

        if part_id.startswith(("mkf_", "mkl_", "mkh_", "mku_", "mkhs_", "mktr_", "mkst_", "mk_")):
            self.street_stats["tier1_micro_props"] += 1
            if part_id.startswith("mkst_"):
                self.street_stats["mkst_micro_props"] += 1
                self.mkst_part_counts[part_id] = self.mkst_part_counts.get(part_id, 0) + 1

    def add_light(self, kind: str, x: float, y: float, z: float, color: list[float], intensity: float, radius: float) -> None:
        self.lights.append({
            "kind": kind,
            "point": [round(x, 2), round(y, 2), round(z, 2)],
            "color": color,
            "intensity": intensity,
            "radius_m": radius,
        })

    def add_spot(self, role: str, x: float, y: float, z: float, yaw: float, activity: str, note: str) -> None:
        self.npc_spots.append({
            "role": role,
            "point": [round(x, 2), round(y, 2), round(z, 2)],
            "yaw": round(yaw % 360.0, 2),
            "activity": activity,
            "note": note,
        })

    def add_walk(self, name: str, pts: list[list[float]], *, loop: bool = False) -> None:
        if len(pts) >= 2:
            self.walk_paths.append({"name": name, "loop": loop, "points": pts})

    def _place_viaduct_chain(
        self,
        points: list[tuple[float, float, float]],
        *,
        part_id: str = "mc6_elevated_maglev_viaduct_64m",
        step_m: float = 61.0,
        palette: str = "kharis_citadel_bronze",
        ring: int = 2,
        district: str = "transit_maglev",
        reserve_occ: float = 12.0,
    ) -> None:
        for a, b in zip(points[:-1], points[1:]):
            dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            dist = max(1.0, math.hypot(dx, dy))
            n_seg = max(1, int(round(dist / step_m)))
            yaw = math.degrees(math.atan2(dy, dx))
            pitch = -math.degrees(math.atan2(dz, dist)) if abs(dz) > 0.4 else 0.0
            for i in range(n_seg):
                t = (i + 0.5) / n_seg
                px = a[0] + dx * t
                py = a[1] + dy * t
                pz = a[2] + dz * t
                self.place(part_id, px, py, pz, yaw=yaw, pitch=pitch, scale=1.0, palette=palette, ring=ring, district=district)
                if reserve_occ > 0.0:
                    self.occ.add(px, py, reserve_occ)

    # -----------------------------------------------------------------------
    # Pass 1: Grand Oasis Bazaar Civic Promenade (`k1_oasis_grand_bazaar` — Shot 2 Hero!)
    # -----------------------------------------------------------------------
    def build_grand_bazaar_promenade(self) -> None:
        orig = PROMENADE_ORIGIN
        yaw = PROMENADE_YAW
        deck_z = 10.0
        surf_z = deck_z + 0.22
        dist = "k1_oasis_grand_bazaar"
        pal = "kharis_sandstone_civic"
        plinth_pal = "kharis_ochre_terrace"

        # 1. Compact solid sandstone promenade deck (`lx in [-96..+96], ly in [-48..+48]`)
        for plx in (-96.0, -48.0, 0.0, +48.0, +96.0):
            for ply in (-24.0, +24.0):
                wx, wy = local_to_world(plx, ply, orig, yaw)
                if not is_water(wx, wy, shore_margin=4.0):
                    self.place("urb_city_block_plinth_48m", wx, wy, deck_z, yaw=yaw, palette=plinth_pal, ring=1, district=dist)
                    self.occ.add(wx, wy, 24.0)

        # 2. Sun-Baked Flagstone & Packed-Dirt Desert Market Street (`ly = 0.0`, NO glossy sleek highway!)
        #    Exact non-overlapping 16m tile spacing (`qy = -24, -8, +8, +24`) so ZERO double curbs cross the tramway!
        for qx in range(-88, 96, 16):
            for qy in (-24.0, -8.0, +8.0, +24.0):
                wx, wy = local_to_world(float(qx), qy, orig, yaw)
                if not is_water(wx, wy, shore_margin=4.0):
                    self.place("gw_plaza_courtyard_tile_16m", wx, wy, surf_z, yaw=yaw, palette=plinth_pal, ring=1, district=dist)
        # Iconic Mos Eisley rusted starship hull-rib arches framing the bazaar avenue cleanly!
        # (Unanchored catenary canopies stay strictly inside narrow 9m alleys where walls support them!)
        for ax_r in (-60.0, -4.0, +46.0):
            wx, wy = local_to_world(ax_r, 0.0, orig, yaw)
            if not is_water(wx, wy, shore_margin=4.0):
                self.place("sh3_hull_rib_arch_24m", wx, wy, surf_z, yaw=(yaw + 90.0) % 360.0, scale=0.96, palette="kharis_canyon_shanty", ring=1, district=dist)

        # 3. HERO NORTH FLANK (`ly = +25..+27`, facing SOUTH `-Y` onto the Grand Bazaar Market Street!):
        #    A. Open Enterable `GRAND BAZAAR` (`cdi2_interior_covered_market_bazaar_24m`, remapped cleanly from HYDRO-DOME A!)
        #       Placed FRONT-AND-CENTER RIGHT (`lx = +12.0, ly = +24.5`) so its crisp `GRAND BAZAAR` sign shines in Shot 2!
        bzx, bzy = local_to_world(+12.0, +24.5, orig, yaw)
        self.enterable_placer.place_variant(
            self, bzx, bzy, surf_z, yaw,
            district=dist, theme="desert_bazaar",
            archetype_ids=["cdi2_interior_covered_market_bazaar_24m"],
            ring=1, band="band1_core",
            key_override="kharis_grand_bazaar_hero",
            add_portal_npc=True, add_interior_light=True,
            reserve_occ_radius=16.0,
            note_override="Kharis Prime Grand Oasis Covered Market Bazaar (GRAND BAZAAR portal)",
            palette_override="kharis_terracotta_bazaar",
        )
        #    B. Flanking Enterable Desert Starport Lounge / Cafe (`lx = -22.0`) & Bounty Armory (`lx = -52.0`)
        cfx, cfy = local_to_world(-22.0, +25.5, orig, yaw)
        self.enterable_placer.place_variant(
            self, cfx, cfy, surf_z, yaw,
            district=dist, theme="desert_bazaar",
            archetype_ids=["cdi3_interior_corner_cafe_bakery_16m"],
            ring=1, band="band1_core",
            key_override="kharis_oasis_cafe_hero",
            add_portal_npc=True, add_interior_light=True,
            reserve_occ_radius=12.0,
            palette_override=pal,
        )
        bax, bay = local_to_world(-52.0, +26.5, orig, yaw)
        self.enterable_placer.place_variant(
            self, bax, bay, surf_z, yaw,
            district=dist, theme="desert_bazaar",
            archetype_ids=["cdi2_interior_bounty_armory_guild_16m"],
            ring=1, band="band1_core",
            key_override="kharis_bazaar_armory",
            add_portal_npc=True, add_interior_light=True,
            reserve_occ_radius=12.0,
            palette_override="kharis_canyon_shanty",
        )
        #    C. Adobe Bazaar Vaults, Windcatchers & Shopfront Arcade w/ `mkst_rooftop_*` solar & HVAC on flat Z=+6.92m roof!
        sx, sy = local_to_world(+52.0, +24.0, orig, yaw)
        if not is_water(sx, sy, shore_margin=4.0):
            self.place("urb_shopfront_arcade_24m", sx, sy, surf_z, yaw=yaw, palette="kharis_terracotta_bazaar", ring=1, district=dist, is_building=True, building_weight=2, band="band1_core")
            rx, ry = local_to_world(+47.5, +25.8, orig, yaw)
            self.place("mkst_rooftop_solar_fin_array_6m", rx, ry, surf_z + 6.92, yaw=yaw, scale=0.92, palette=pal, ring=1, district=dist)
            hx, hy = local_to_world(+56.8, +25.8, orig, yaw)
            self.place("mkst_rooftop_hvac_air_handler_4m", hx, hy, surf_z + 6.92, yaw=yaw, scale=0.92, palette=pal, ring=1, district=dist)
        for sh_pid, sx_l, sy_l, syaw_l in (
            ("sh3_cantina_vault_shell_16m",   -78.0, +26.0,   0.0),
            ("sh3_windcatcher_adobe_tower_16m", -36.0, +36.0, 22.0),
            ("sh3_cliff_terrace_bazaar_16m",  -82.0, -26.0, 180.0),
            ("sh3_bazaar_canopy_vault_12m",   -54.0, -26.0, 180.0),
            ("sh2_atmo_condenser_spire_32m",  -66.0, +42.0,  15.0),
            ("hs3_atmo_moisture_spire_18m",   +36.0, +34.0, -20.0),
            ("sh2_salvage_dome_roof_4m",      +32.0, +26.0,  45.0),
        ):
            wx, wy = local_to_world(sx_l, sy_l, orig, yaw)
            if not is_water(wx, wy, shore_margin=4.0):
                self.place(sh_pid, wx, wy, surf_z, yaw=(yaw + syaw_l) % 360.0, scale=1.0, palette="kharis_canyon_shanty", ring=1, district=dist, is_building=("spire" not in sh_pid), building_weight=1, band="band1_core")

        # 4. HERO SOUTH FLANK (`ly = -26.5`, facing NORTH `+Y` onto the Grand Bazaar Market Street):
        for ex_l, ey_l, aid, ekey, epal in (
            (-20.0, -26.5, "cdi_interior_city_cantina_bar_16m", "kharis_oasis_cantina", "kharis_terracotta_bazaar"),
            (+18.0, -26.5, "cdi_interior_tech_market_shop_16m", "kharis_oasis_salvage_tech", "kharis_canyon_shanty"),
            (+50.0, -26.5, "cdi_interior_medbay_clinic_16m", "kharis_oasis_medbay", pal),
        ):
            ex, ey = local_to_world(ex_l, ey_l, orig, yaw)
            if not is_water(ex, ey, shore_margin=4.0):
                self.enterable_placer.place_variant(
                    self, ex, ey, surf_z, (yaw + 180.0) % 360.0,
                    district=dist, theme="desert_bazaar",
                    archetype_ids=[aid], ring=1, band="band1_core",
                    key_override=ekey, add_portal_npc=True, add_interior_light=True,
                    reserve_occ_radius=13.0, palette_override=epal,
                )
                if aid == "cdi_interior_medbay_clinic_16m":
                    self.alley_gen.dress_rooftop_deck(self, ex, ey, surf_z + 4.82, (yaw + 180.0) % 360.0, district=dist, palette=pal, ring=1)

        # 5. MOS EISLEY MARKET STALLS (`sh2_`, `mkf_`, `mku_`) + WEATHERED `mkst_*` URBAN STREETSCAPE DRESSING (Shot 2 Star!)
        prom_mkst = [
            # Desert Salvage Bazaar Stalls, Moisture Cisterns, Draped Cloth Awnings & Cargo Stacks!
            ("sh2_bazaar_salvage_stall_4m",           -6.0, +13.5, 0.0,   0.0, 0.96),
            ("sh2_bazaar_salvage_stall_4m",          -28.0, -13.5, 0.0, 180.0, 0.96),
            ("sh2_moisture_cistern_cluster",         +44.0, -13.5, 0.0, 160.0, 0.92),
            ("sh2_scrap_cargo_stack",                -42.0, -13.0, 0.0,  22.0, 0.92),
            ("mkf_catenary_awning_4m",                -6.0, +13.5, 0.0,   0.0, 1.00),
            ("mkf_atmo_condenser_fin_unit",          -40.0, +14.8, 0.0,  15.0, 1.00),
            ("mkf_water_cistern_pod",                +39.0, +14.8, 0.0, -25.0, 1.00),
            # Weathered `mkst_*` streetscape assets woven naturally into the dusty desert market street
            # (cleanly framing BOTH flanks, keeping central tramway Y in [-7.5..+7.5] & GRAND BAZAAR entrance 100% CLEAR!)
            ("mkst_pedestrian_overhead_wayfinding_arch_8m", +34.0, -13.0, 0.0,  90.0, 0.94),
            ("mkst_solar_shade_pergola_6m",          +26.0, +13.5, 0.0,   0.0, 0.96),
            ("mkst_cafe_bistro_patio_set_3m",        +26.0, +10.8, 0.0,   0.0, 0.94),
            ("mkst_solar_shade_pergola_6m",          -34.0, +13.8, 0.0,   0.0, 0.98),
            ("mkst_cafe_bistro_patio_set_3m",        -34.0, +11.0, 0.0, -10.0, 0.96),
            ("mkst_terraced_amphitheater_bench_6m",  +10.0, -13.5, 0.0, 180.0, 0.96),
            ("mkst_rain_shelter_walkway_canopy_8m",  +34.0, -14.2, 0.0, 180.0, 0.96),
            ("mkst_kinetic_plaza_wind_sculpture_5m", -11.0, -12.2, 0.0,  22.0, 0.96),
            ("mkst_parcel_drop_locker_bank_4m",      +20.5, +15.2, 0.0,   0.0, 0.96),
            ("mkst_street_food_synth_cart_3m",       +22.0, -11.8, 0.0, 180.0, 0.98),
            ("mkst_street_food_synth_cart_3m",       -26.0, +12.2, 0.0,   0.0, 0.98),
            ("mkst_neighborhood_holo_map_kiosk_3m",  +35.0, +11.2, 0.0,  90.0, 0.96),
            ("mkst_public_comm_booth_pod_3m",        +32.0, +15.5, 0.0,   0.0, 0.96),
            ("mkst_civic_water_fountain_dispenser_2m", +6.0, -11.2, 0.0, 180.0, 0.98),
            ("mkst_smart_recycling_compactor_2m",    +27.5, -14.8, 0.0, 180.0, 0.96),
            ("mkst_fire_suppression_hydrant_pylon_2m",+38.5, -11.0, 0.0, 180.0, 0.96),
            ("mkst_tree_grate_planter_bed_4m",        +4.0, -12.5, 0.0, -25.0, 0.94),
            ("mkst_tree_grate_planter_bed_4m",       -48.0, +12.8, 0.0,  35.0, 0.94),
            ("mkst_terraced_flowerbed_divider_6m",   +28.0,  +9.0, 0.0,   0.0, 0.94),
            ("mkst_terraced_flowerbed_divider_6m",   -16.0,  -9.0, 0.0, 180.0, 0.94),
            ("mkst_low_path_bollard_cluster_4m",     +34.0,  +9.2, 0.0,   0.0, 0.96),
            ("mkst_low_path_bollard_cluster_4m",     +34.0,  -9.2, 0.0,   0.0, 0.96),
            ("mkst_tall_civic_streetlamp_7m",        +42.0,  +8.6, 0.0,   0.0, 0.96),
            ("mkst_tall_civic_streetlamp_7m",         +2.0,  -8.6, 0.0,   0.0, 0.96),
            ("mkst_tall_civic_streetlamp_7m",        -36.0,  +8.6, 0.0,   0.0, 0.96),
            ("mkst_recessed_trench_drain_grate_4m",  +32.0,  +9.8, -0.19, 0.0, 1.00),
            ("mkst_recessed_trench_drain_grate_4m",  +10.0,  +9.8, -0.19, 0.0, 1.00),
            ("mkst_recessed_trench_drain_grate_4m",  -16.0,  +9.8, -0.19, 0.0, 1.00),
            ("mkst_recessed_trench_drain_grate_4m",  +24.0,  -9.8, -0.19, 0.0, 1.00),
            ("mkst_wall_alley_sconce_pair_2m",       +44.0, +20.2, 2.65,  0.0, 1.00),
            ("mkst_exterior_conduit_cable_tray_6m",  +58.0, +20.2, 0.70,  0.0, 1.00),
        ]
        for pid, lx, ly, dz, ryaw, sc in prom_mkst:
            px, py = local_to_world(lx, ly, orig, yaw)
            if not is_water(px, py, shore_margin=3.0):
                self.place(pid, px, py, surf_z + dz, yaw=(yaw + ryaw) % 360.0, scale=sc, palette=pal, ring=1, district=dist)

        for lx_l in (-50.0, -16.0, +16.0, +42.0):
            px, py = local_to_world(lx_l, 0.0, orig, yaw)
            self.add_light("promenade_lantern", px, py, surf_z + 6.5, [1.0, 0.84, 0.56], 24000, 26.0)

        # Stepped Sandstone Aqueduct Quay overlooking the Turquoise Oasis Pool (`lx = +105`)
        qx, qy = local_to_world(+102.0, 0.0, orig, yaw)
        if not is_water(qx, qy, shore_margin=2.0):
            self.place("urb_harbor_promenade_quay_48m", qx, qy, deck_z - 2.0, yaw=(yaw - 90.0) % 360.0, palette=plinth_pal, ring=1, district=dist)

        p_pts = []
        for lxw in range(-88, 96, 16):
            wx, wy = local_to_world(float(lxw), +9.8, orig, yaw)
            p_pts.append([round(wx, 2), round(wy, 2), round(surf_z, 2)])
        self.add_walk("walk_k1_grand_bazaar_promenade", p_pts)

        sp_x, sp_y = local_to_world(+42.0, +8.5, orig, yaw)
        self.player_spots["promenade_start"] = {
            "point": [round(sp_x, 2), round(sp_y, 2), round(surf_z, 2)],
            "yaw": round((yaw + 180.0) % 360.0, 2),
            "note": "Kharis Prime Grand Bazaar Promenade overlooking GRAND BAZAAR portal & Red-Rock Mesa Citadel",
        }
        self.approach = {
            "entry_point": [-480.0, -960.0, 380.0],
            "target": [0.0, 0.0, 25.0],
            "note": "Golden-hour canyon approach over the turquoise aquifer toward Kharis Prime",
        }

    # -----------------------------------------------------------------------
    # Pass 2: Shaded Desert Back-Alley (Shot 3!) + Compact Mesa Citadel (`k3`) + Starport & Ore Yard (`k2` — Shot 5!)
    # -----------------------------------------------------------------------
    def build_district_heroes_and_starport(self) -> None:
        # A. HERO SHADED DESERT BAZAAR & SMUGGLER BACK-ALLEY CORRIDOR via `city_gen.AlleyAndBlockGenerator`!
        self.desert_alley_info = self.alley_gen.build_back_alley_corridor(
            self,
            self.enterable_placer,
            DESERT_ALLEY_ORIGIN,
            DESERT_ALLEY_YAW,
            deck_z=14.0,
            theme="desert_bazaar",
            district="k1_oasis_grand_bazaar",
            palette="kharis_terracotta_bazaar",
            ring=1,
            flank_north_archetypes=[
                "cdi_interior_city_cantina_bar_16m",
                "cdi_interior_tech_market_shop_16m",
            ],
            flank_south_archetypes=[
                "cdi3_interior_blackmarket_smuggler_den_18m",
                "cdi2_interior_bounty_armory_guild_16m",
            ],
            backdrop_silhouettes=[
                "cdi3_hillside_terrace_townhomes_24m",
                "cdi_stepped_terrace_apartments_32m",
                "sh3_cliff_terrace_bazaar_16m",
            ],
            include_terminus_conduit=True,
            corridor_name="walk_k1_shaded_desert_back_alley",
        )
        self.add_walk("walk_k1_shaded_desert_back_alley", self.desert_alley_info["walk_points"])
        tmx, tmy = local_to_world(+10.5, +11.6, DESERT_ALLEY_ORIGIN, DESERT_ALLEY_YAW)
        self.alley_gen.dress_rooftop_deck(self, tmx, tmy, 14.22 + 4.82, DESERT_ALLEY_YAW, district="k1_oasis_grand_bazaar", palette="kharis_terracotta_bazaar", ring=1)

        # B. COMPACT WESTERN RED-ROCK MESA-RIM GUILD & SHANTY ACROPOLIS (`k3_mesa_rim_citadel`, Z = 48.0 m!)
        #    Low-slung 1–3 story Tatooine/Mos Eisley adobe guildhall, windcatchers, moisture spires & domed huts (ZERO glass towers!)
        cz = 48.0
        cit_dist = "k3_mesa_rim_citadel"
        for clx in (-48.0, 0.0, +48.0):
            for cly in (-48.0, 0.0, +48.0):
                wx, wy = local_to_world(clx, cly, CITADEL_ORIGIN, CITADEL_YAW)
                self.place("urb_city_block_plinth_48m", wx, wy, cz, yaw=CITADEL_YAW, palette="kharis_ochre_terrace", ring=2, district=cit_dist)
                self.occ.add(wx, wy, 24.0)

        cit_buildings = [
            # Weathered Sandstone Trade Guildhall & Frontier Adobe Cluster (1–3 stories max!)
            ("st2_trade_guildhall_32m",           0.0, +34.0, 0.88,   0.0, 3),
            ("sh3_cliff_terrace_bazaar_16m",    -44.0, +26.0, 1.04, +12.0, 2),
            ("sh3_cantina_vault_shell_16m",     +44.0, +24.0, 1.02, -14.0, 2),
            ("sh3_windcatcher_adobe_tower_16m", -56.0, -18.0, 1.00, +45.0, 1),
            ("sh3_windcatcher_adobe_tower_16m", +56.0, -16.0, 1.00, -45.0, 1),
            ("sh3_bazaar_canopy_vault_12m",     -42.0, -34.0, 1.00, +90.0, 1),
            ("hs3_wind_sculpted_granary_10m",   +44.0, -34.0, 1.05,   0.0, 1),
            ("sh2_atmo_condenser_spire_32m",    -74.0, +46.0, 0.90, +24.0, 1),
            ("hs3_atmo_moisture_spire_18m",     +72.0, +44.0, 1.05, -24.0, 1),
            ("sh2_salvage_dome_roof_4m",        -24.0,  -4.0, 1.15,  15.0, 1),
            ("sh2_salvage_dome_roof_4m",        +24.0,  -4.0, 1.15, -15.0, 1),
            ("sh2_moisture_cistern_cluster",     0.0,  +8.0, 1.00,   0.0, 0),
        ]
        for pid, lx, ly, sc, ryaw, bw in cit_buildings:
            wx, wy = local_to_world(lx, ly, CITADEL_ORIGIN, CITADEL_YAW)
            self.place(pid, wx, wy, cz + 0.22, yaw=(CITADEL_YAW + ryaw) % 360.0, scale=sc, palette="kharis_sandstone_civic" if pid.startswith("st2_") else "kharis_canyon_shanty", ring=2, district=cit_dist, is_building=(bw > 0), building_weight=max(1, bw), band="band1_core")
            self.occ.add(wx, wy, 18.0)

        cpx, cpy = local_to_world(0.0, -12.0, CITADEL_ORIGIN, CITADEL_YAW)
        self.alley_gen.dress_civic_plaza(self, cpx, cpy, cz + 0.22, CITADEL_YAW, district=cit_dist, palette="kharis_sandstone_civic", ring=2, span_x=28.0, span_y=16.0, include_wind_sculpture=False, include_wayfinding_arch=False)
        cit_pts: list[list[float]] = []
        for olx, oly, aid in ((-24.0, -30.0, "cdi_interior_city_cantina_bar_16m"), (+24.0, -30.0, "cdi2_interior_bounty_armory_guild_16m")):
            wx, wy = local_to_world(olx, oly, CITADEL_ORIGIN, CITADEL_YAW)
            self.enterable_placer.place_variant(
                self, wx, wy, cz + 0.22, CITADEL_YAW,
                district=cit_dist, theme="desert_bazaar",
                archetype_ids=[aid], ring=2, band="band1_core",
                add_portal_npc=True, add_interior_light=True,
                palette_override="kharis_terracotta_bazaar",
            )
            cit_pts.append([round(wx, 2), round(wy, 2), round(cz + 0.22, 2)])
        self.add_walk("walk_k3_citadel_mesa_plaza", cit_pts)
        self.add_light("citadel_courthouse_glow", cpx, cpy, cz + 26.0, [1.0, 0.76, 0.38], 240000, 110.0)

        # C. ADJACENT EASTERN MESA DUSTY FRONTIER STARPORT BAYS & ORE-REFINERY YARD (`k2_desert_starport_refinery`, Z = 28.0 m — Shot 5!)
        sz = 28.0
        sp_dist = "k2_desert_starport_refinery"
        for slx in (-96.0, -48.0, 0.0, +48.0, +96.0, +144.0):
            for sly in (-72.0, -24.0, +24.0, +72.0):
                wx, wy = local_to_world(slx, sly, STARPORT_ORIGIN, STARPORT_YAW)
                if not is_water(wx, wy, shore_margin=14.0):
                    self.place("urb_city_block_plinth_48m", wx, wy, sz, yaw=STARPORT_YAW, palette="kharis_basalt_apron", ring=2, district=sp_dist)
                    self.occ.add(wx, wy, 24.0)

        # 4 Dusty Mos Eisley Starship Bays + Weathered Control Tower + Salvage Derrick Crane + Low Ore Yard!
        pad_locs = [
            ("pad_k1_desert_freight_w",  -76.0, -46.0, 56.0),
            ("pad_k2_desert_freight_c",   +8.0, -46.0, 56.0),
            ("pad_k3_desert_ore_hauler", +92.0, -46.0, 52.0),
            ("pad_k4_desert_shuttle_n",  -34.0, +38.0, 44.0),
        ]
        sp_walk: list[list[float]] = []
        for pname, lx, ly, psize in pad_locs:
            wx, wy = local_to_world(lx, ly, STARPORT_ORIGIN, STARPORT_YAW)
            self.pads.append({
                "name": pname,
                "centre": [round(wx, 2), round(wy, 2), round(sz + 0.35, 2)],
                "radius_m": round(psize * 0.5, 1),
                "yaw_deg": STARPORT_YAW,
                "district": sp_dist,
            })
            sp_walk.append([round(wx, 2), round(wy, 2), round(sz + 0.35, 2)])
        self.add_walk("walk_k2_starport_apron", sp_walk)

        sp_heroes = [
            ("st2_control_tower_monolith_36m",     +32.0, +44.0, 0.94,   0.0, "kharis_sandstone_civic", 2),
            ("st2_cargo_customs_warehouse_28m",    -88.0, +58.0, 0.96,   0.0, "kharis_basalt_apron",    2),
            ("st2_cargo_customs_warehouse_28m",    +92.0, +54.0, 0.94, 180.0, "kharis_basalt_apron",    2),
            ("st2_perimeter_gatehouse_24m",       -124.0,  -4.0, 0.94, +90.0, "kharis_sandstone_civic", 2),
            ("sh3_salvage_derrick_crane_38m",      +74.0, +76.0, 0.88, -25.0, "kharis_ore_refinery",    1),
            ("sh3_gantry_repair_arch_16m",         -34.0, +14.0, 1.00,   0.0, "kharis_ore_refinery",    1),
            ("sh3_crashed_nacelle_hab_16m",       +126.0, +72.0, 1.00, +35.0, "kharis_canyon_shanty",   2),
            ("sh3_water_cistern_silo_14m",        +136.0, -78.0, 1.00,   0.0, "kharis_ore_refinery",    1),
            ("rf3_smelter_bastion_96m",           +162.0, -34.0, 0.56, +12.0, "kharis_ore_refinery",    3),
            ("rf3_cryo_tank_monolith_32m",        +148.0, +44.0, 0.82,   0.0, "kharis_ore_refinery",    2),
            ("rf3_ore_hopper_silo_24m",           +182.0, +16.0, 0.88,  45.0, "kharis_ore_refinery",    2),
            ("mn3_mineral_silo_battery_28m",      +184.0, -80.0, 0.84,  15.0, "kharis_ore_refinery",    2),
        ]
        for pid, lx, ly, sc, ryaw, ppal, bw in sp_heroes:
            wx, wy = local_to_world(lx, ly, STARPORT_ORIGIN, STARPORT_YAW)
            self.place(pid, wx, wy, sz + 0.22, yaw=(STARPORT_YAW + ryaw) % 360.0, scale=sc, palette=ppal, ring=2, district=sp_dist, is_building=True, building_weight=bw, band="band1_core")
            self.occ.add(wx, wy, 22.0)
            if pid == "st2_cargo_customs_warehouse_28m":
                self.alley_gen.dress_rooftop_deck(self, wx, wy, sz + 0.22 + 12.26 * sc, (STARPORT_YAW + ryaw) % 360.0, district=sp_dist, palette=ppal, ring=2)

        for lx, ly, aid in (
            (-24.0, +78.0, "cdi2_interior_starport_customs_lounge_24m"),
            (+42.0, +78.0, "cdi2_interior_ship_parts_garage_20m"),
            (-96.0, +88.0, "cdi_interior_industrial_dive_diner_16m"),
            (+108.0, +86.0, "cdi2_interior_bounty_armory_guild_16m"),
        ):
            wx, wy = local_to_world(lx, ly, STARPORT_ORIGIN, STARPORT_YAW)
            self.enterable_placer.place_variant(
                self, wx, wy, sz + 0.22, STARPORT_YAW,
                district=sp_dist, theme="foundry_industrial",
                archetype_ids=[aid], ring=2, band="band1_core",
                add_portal_npc=True, add_interior_light=True,
                palette_override="kharis_basalt_apron",
            )

    # -----------------------------------------------------------------------
    # Pass 3: Gritty Frontier Industrial Canyon Rail + Desert Bazaar Tram (ZERO Chrome Mega-Hubs!)
    # -----------------------------------------------------------------------
    def build_connected_transit_network(self) -> None:
        hub_k1_xy = local_to_world(-62.0, -56.0, PROMENADE_ORIGIN, PROMENADE_YAW)
        hub_k2_xy = local_to_world(-108.0, +24.0, STARPORT_ORIGIN, STARPORT_YAW)
        hub_k3_xy = local_to_world(+58.0, -68.0, CITADEL_ORIGIN, CITADEL_YAW)

        # Weathered frontier rail depots (`place_transfer_hub_mesh=False` -> no sleek chrome mega-hubs;
        # we place rugged salvage gantry depot sheds + enterable subterranean desert stations instead!)
        hubs = [
            TransitHubSpec(
                "hub_k1_oasis_bazaar", "Bazaar Edge Freight-Tram Depot", "k1_oasis_grand_bazaar",
                hub_k1_xy[0], hub_k1_xy[1], PROMENADE_YAW, z_override=10.0,
                place_transfer_hub_mesh=False, place_underground_station=True,
                theme="desert_bazaar", palette="kharis_terracotta_bazaar", plinth_palette="kharis_ochre_terrace",
                ring=1, lines=("M1", "T1"),
            ),
            TransitHubSpec(
                "hub_k2_starport_yard", "Starport & Ore Yard Rail Depot", "k2_desert_starport_refinery",
                hub_k2_xy[0], hub_k2_xy[1], STARPORT_YAW, z_override=28.0,
                place_transfer_hub_mesh=False, place_underground_station=True,
                theme="foundry_industrial", palette="kharis_basalt_apron", plinth_palette="kharis_basalt_apron",
                ring=2, lines=("M1",),
            ),
            TransitHubSpec(
                "hub_k3_mesa_citadel", "Mesa Rim Rail Overlook Stop", "k3_mesa_rim_citadel",
                hub_k3_xy[0], hub_k3_xy[1], CITADEL_YAW, z_override=48.0,
                place_transfer_hub_mesh=False, place_underground_station=True,
                theme="desert_bazaar", palette="kharis_sandstone_civic", plinth_palette="kharis_ochre_terrace",
                ring=2, lines=("M1",),
            ),
        ]
        self.transit_gen.build_hubs(
            self, self.enterable_placer, hubs,
            terrace_z_fn=terrace_z,
            is_water_fn=lambda x, y: is_water(x, y, shore_margin=10.0),
        )
        # Stamp weathered frontier depot gantry arches & canopies over each desert rail stop!
        for hx, hy, hz, hyaw, hdist, hpal in (
            (hub_k1_xy[0], hub_k1_xy[1], 10.22, PROMENADE_YAW, "k1_oasis_grand_bazaar", "kharis_terracotta_bazaar"),
            (hub_k2_xy[0], hub_k2_xy[1], 28.22, STARPORT_YAW, "k2_desert_starport_refinery", "kharis_ore_refinery"),
            (hub_k3_xy[0], hub_k3_xy[1], 48.22, CITADEL_YAW, "k3_mesa_rim_citadel", "kharis_sandstone_civic"),
        ):
            self.place("sh3_gantry_repair_arch_16m", hx, hy, hz, yaw=hyaw, scale=1.0, palette=hpal, ring=2, district=hdist)
            self.place("mktr_tram_boarding_canopy_shelter_10m", hx, hy, hz, yaw=hyaw, scale=0.96, palette=hpal, ring=2, district=hdist)
            self.place("mktr_ticket_holo_kiosk_2m", hx + 7.0, hy - 4.0, hz, yaw=hyaw, scale=0.96, palette=hpal, ring=2, district=hdist)

        # ONE rugged weathered industrial desert canyon rail trestle (`urb_highway_viaduct_48m` concrete/iron piers,
        # NOT gleaming chrome!) linking Mesa Rim -> Bazaar Edge -> leaping across the Oasis Canyon into the Starport/Ore Yard!
        spans = [
            MaglevSpanSpec(
                "M1", "m1_mesa_to_bazaar_canyon_rail",
                points=(
                    (hub_k3_xy[0], hub_k3_xy[1], 44.0),
                    (-390.0, +58.0, 26.0),
                    (hub_k1_xy[0], hub_k1_xy[1], 12.0),
                ),
                part_id="urb_highway_viaduct_48m", step_m=46.0,
                palette="kharis_ochre_terrace", train_palette="kharis_ore_refinery",
                ring=2, district="k3_mesa_rim_citadel",
                connects_hubs=("hub_k3_mesa_citadel", "hub_k1_oasis_bazaar"),
                trainset_fractions=(0.50,), track_side=+1.0, place_switch_at_start=True,
            ),
            MaglevSpanSpec(
                "M1", "m1_canyon_gorge_rail_to_starport",
                points=(
                    (hub_k1_xy[0], hub_k1_xy[1], 12.0),
                    (-20.0, -52.0, 15.0),
                    (+190.0, -78.0, 21.0),
                    (hub_k2_xy[0], hub_k2_xy[1], 28.0),
                ),
                part_id="urb_highway_viaduct_48m", step_m=46.0,
                palette="kharis_ochre_terrace", train_palette="kharis_ore_refinery",
                ring=1, district="k2_desert_starport_refinery",
                connects_hubs=("hub_k1_oasis_bazaar", "hub_k2_starport_yard"),
                trainset_fractions=(0.38, 0.74), track_side=-1.0, place_switch_at_start=True,
            ),
        ]
        self.transit_gen.build_maglev_spans(self, spans)

        # Line `T1`: Weathered Articulated Desert Bazaar Street Tram gliding past GRAND BAZAAR!
        tram_stops = [
            StreetTramStopSpec(
                "stop_t1_grand_bazaar", "T1", "k1_oasis_grand_bazaar",
                origin=PROMENADE_ORIGIN, yaw_deg=PROMENADE_YAW, deck_z=10.22,
                tram_local_positions=(
                    (+16.0, -2.4, 0.02, 180.0),
                    (-54.0, +2.4, 0.02,   0.0),
                ),
                shelter_local_positions=(
                    (+26.0, -8.2, 0.0, 180.0),
                    (-14.0, -8.2, 0.0, 180.0),
                ),
                gantry_local_xs=(+14.0,),
                kiosk_local_positions=((+20.5, -8.0, 0.0, 180.0),),
                palette="kharis_terracotta_bazaar", train_palette="kharis_ore_refinery",
                ring=1, connects_hub="hub_k1_oasis_bazaar",
            ),
        ]
        self.transit_gen.build_street_tram_corridors(self, tram_stops)

    # -----------------------------------------------------------------------
    # Pass 4: Compact Low-Slung 1–3 Story Tatooine / Mos Eisley Shanty & Bazaar Blocks!
    # -----------------------------------------------------------------------
    def build_compact_desert_cores(self) -> None:
        core_specs = [
            ("k1_oasis_grand_bazaar", "Oasis Grand Bazaar & Adobe Quarter", (-200.0, +25.0), +12.0, "desert_bazaar", 1, 8, 7),
            ("k1_oasis_grand_bazaar", "East Oasis Shanty & Smuggler Terraces", (+200.0, +70.0), -14.0, "desert_canyon_slum", 1, 6, 6),
            ("k2_desert_starport_refinery", "Desert Starport & Ore-Refinery Yard", (+500.0, -135.0), -22.0, "desert_starport_refinery", 2, 7, 6),
            ("k3_mesa_rim_citadel", "Mesa Rim Guild & Moisture Terraces", (-550.0, +210.0), +22.0, "desert_citadel", 2, 5, 5),
        ]

        # Strictly low-slung 1–3 story Mos Eisley / Tatooine shanty, adobe & frontier trade silhouettes (ZERO skyscrapers!)
        low_silhouettes = {
            "desert_bazaar": [
                "sh3_cliff_terrace_bazaar_16m",
                "sh3_cantina_vault_shell_16m",
                "sh3_bazaar_canopy_vault_12m",
                "sh3_windcatcher_adobe_tower_16m",
                "sh3_crashed_nacelle_hab_16m",
                "st2_arcade_townhouse_wide_20m",
                "st2_arcade_townhouse_narrow_12m",
            ],
            "desert_canyon_slum": [
                "sh3_crashed_nacelle_hab_16m",
                "sh3_cliff_terrace_bazaar_16m",
                "sh3_cantina_vault_shell_16m",
                "sh3_bazaar_canopy_vault_12m",
                "sh3_windcatcher_adobe_tower_16m",
                "sh3_water_cistern_silo_14m",
            ],
            "desert_starport_refinery": [
                "sh3_crashed_nacelle_hab_16m",
                "sh3_gantry_repair_arch_16m",
                "sh3_cantina_vault_shell_16m",
                "sh3_water_cistern_silo_14m",
                "st2_cargo_customs_warehouse_28m",
                "rf3_container_stack_block_16m",
            ],
            "desert_citadel": [
                "st2_arcade_townhouse_wide_20m",
                "st2_arcade_townhouse_narrow_12m",
                "sh3_cliff_terrace_bazaar_16m",
                "sh3_cantina_vault_shell_16m",
                "sh3_windcatcher_adobe_tower_16m",
                "hs3_wind_sculpted_granary_10m",
            ],
        }
        desert_bazaar_sm = [
            "sh3_cantina_vault_shell_16m", "sh3_cliff_terrace_bazaar_16m",
            "sh3_bazaar_canopy_vault_12m", "sh3_windcatcher_adobe_tower_16m",
            "st2_arcade_townhouse_narrow_12m", "hs3_wind_sculpted_granary_10m",
            "hs3_homestead_interior_shell_12m", "hs3_drop_hab_monolith_12m",
            "hs3_homestead_courtyard_pergola_10m", "sh2_salvage_dome_roof_4m",
        ]
        desert_ind_sm = [
            "sh3_crashed_nacelle_hab_16m", "sh3_cantina_vault_shell_16m",
            "sh3_cliff_terrace_bazaar_16m", "sh3_bazaar_canopy_vault_12m",
            "sh3_water_cistern_silo_14m", "hs3_drop_hab_monolith_12m",
            "rf3_container_stack_block_16m", "sh2_salvage_nacelle_bay_8m",
        ]
        shanty_courtyard_accents = [
            "sh2_bazaar_salvage_stall_4m", "sh2_moisture_cistern_cluster",
            "sh2_scrap_cargo_stack", "sh2_salvage_power_skid",
            "mkf_catenary_awning_4m", "mkf_atmo_condenser_fin_unit",
            "mkf_water_cistern_pod", "mkst_solar_shade_pergola_6m",
        ]

        seen_districts: dict[str, dict[str, Any]] = {}
        for dist_id, dlabel, orig, yaw, style, ring, nbx, nby in core_specs:
            prof = DISTRICT_STYLE_PROFILES[style]
            pal = prof["palette"]
            plinth_pal = prof["plinth_palette"]
            tile_map: dict[tuple[int, int], tuple[float, float, float]] = {}
            walk_pts: list[list[float]] = []

            for iy in range(-nby, nby + 1):
                for ix in range(-nbx, nbx + 1):
                    wx, wy = local_to_world(ix * LOT_PITCH, iy * LOT_PITCH, orig, yaw)
                    if is_water(wx, wy, shore_margin=22.0):
                        continue
                    dens = urban_density(wx, wy)
                    if dens < 0.50:
                        continue
                    if self.occ.overlaps(wx, wy, 21.5):
                        continue

                    tz = terrace_z(wx, wy)
                    if tz > 82.0:
                        continue
                    self.occ.add(wx, wy, 22.5)
                    tile_map[(ix, iy)] = (wx, wy, tz)

                    min_cnz = min(
                        kharis_terrain_z(wx + ox, wy + oy)
                        for ox, oy in ((-22.0, -22.0), (22.0, -22.0), (-22.0, 22.0), (22.0, 22.0))
                    )
                    if tz - min_cnz > 12.2:
                        self.place("urb_city_block_plinth_48m", wx, wy, tz - 10.0, yaw=yaw, palette=plinth_pal, ring=ring, district=dist_id)

                    band = "band1_core" if dens >= 0.72 else "band2_inner"
                    h_code = (abs(ix * 37 + iy * 53) + self.seed) % 100
                    blk_yaw = (yaw + [0.0, 90.0, 180.0, -90.0][(ix * 3 + iy * 5) % 4]) % 360.0

                    # ~38% of compact frontier blocks become walkable shaded desert back-alley blocks w/ enterable interiors!
                    if h_code < 38:
                        self.alley_gen.build_walkable_alley_block(
                            self, self.enterable_placer, wx, wy, tz, yaw,
                            style=style, district=dist_id, ring=ring, band=band,
                            allow_conduit_variant=False,
                            palette_override=pal, plinth_palette_override=plinth_pal,
                        )
                        walk_pts.append([round(wx, 2), round(wy, 2), round(tz + 0.22, 2)])
                    # ~22% Low-slung Tatooine/Mos Eisley adobe bazaar compounds (main vault + 2 flanking domed huts & shade tarps!)
                    elif h_code < 60:
                        self.place("urb_city_block_plinth_48m", wx, wy, tz, yaw=yaw, palette=plinth_pal, ring=ring, district=dist_id)
                        sil = self.rng.choice(low_silhouettes[style])
                        self.place(sil, wx, wy, tz + 0.22, yaw=blk_yaw, scale=self.rng.uniform(0.92, 1.05), palette=pal, ring=ring, district=dist_id, is_building=True, building_weight=2, band=band)
                        # Flanking adobe domes, granaries & cloth canopies packed tightly around the compound!
                        for ox_h, oy_h, sr_h in ((-15.5, -14.5, 0.0), (+15.5, +14.5, 180.0)):
                            hx_w, hy_w = local_to_world(ox_h, oy_h, (wx, wy), yaw)
                            self.place(self.rng.choice(["hs3_wind_sculpted_granary_10m", "hs3_homestead_interior_shell_12m", "sh3_bazaar_canopy_vault_12m", "sh2_salvage_dome_roof_4m"]), hx_w, hy_w, tz + 0.22, yaw=(blk_yaw + sr_h) % 360.0, scale=0.96, palette=pal, ring=ring, district=dist_id, is_building=True, building_weight=1, band=band)
                        for ox_a, oy_a in ((-14.0, +13.0), (+14.0, -13.0)):
                            ax_w, ay_w = local_to_world(ox_a, oy_a, (wx, wy), yaw)
                            acc_pid = self.rng.choice(shanty_courtyard_accents)
                            dz_a = 0.75 if acc_pid == "sh2_multilayer_catenary_canopy_8m" else 0.0
                            self.place(acc_pid, ax_w, ay_w, tz + 0.22 + dz_a, yaw=(blk_yaw + 45.0) % 360.0, scale=0.95, palette=pal, ring=ring, district=dist_id)
                    # ~40% Dense Mos Eisley 6-structure shanty clusters (adobe domes, cantina vaults, crashed-nacelle habs & windcatchers!)
                    else:
                        self.place("urb_city_block_plinth_48m", wx, wy, tz, yaw=yaw, palette=plinth_pal, ring=ring, district=dist_id)
                        pool = desert_ind_sm if style in ("desert_starport_refinery", "desert_canyon_slum") else desert_bazaar_sm
                        for ox, oy, sr in (
                            (-13.5, -12.5,   0.0), (+13.5, -12.5,  90.0),
                            (-13.5, +12.5, 180.0), (+13.5, +12.5, -90.0),
                            (  0.0, -14.5,   0.0), (  0.0, +14.5, 180.0),
                        ):
                            sp_x, sp_y = local_to_world(ox, oy, (wx, wy), yaw)
                            is_mid = (abs(ox) < 1.0)
                            pid_c = self.rng.choice(["sh2_salvage_dome_roof_4m", "hs3_wind_sculpted_granary_10m", "sh3_bazaar_canopy_vault_12m", "hs3_homestead_courtyard_pergola_10m"]) if is_mid else self.rng.choice(pool)
                            self.place(pid_c, sp_x, sp_y, tz + 0.22, yaw=(blk_yaw + sr) % 360.0, scale=self.rng.uniform(0.88, 1.04), palette=pal, ring=ring, district=dist_id, is_building=True, building_weight=1, band=band)
                        # Central cloth sun-tarp or moisture vaporator in the shaded adobe courtyard!
                        c_acc = self.rng.choice(["sh2_multilayer_catenary_canopy_8m", "hs3_atmo_moisture_spire_18m", "sh2_moisture_cistern_cluster", "sh2_bazaar_salvage_stall_4m"])
                        dz_c = 0.85 if c_acc == "sh2_multilayer_catenary_canopy_8m" else 0.0
                        self.place(c_acc, wx, wy, tz + 0.22 + dz_c, yaw=blk_yaw, scale=0.95, palette=pal, ring=ring, district=dist_id)

            # Connect ALL stepped canyon terraces automatically with `gw_concrete_grand_stairs_8m` + `mkst_hillside_stair_railing_flight_4m`!
            self.alley_gen.connect_stepped_terraces_with_stairs(
                self, tile_map,
                pitch_m=LOT_PITCH, palette=plinth_pal, district=dist_id, ring=ring,
                prefer_ramp=(style == "desert_starport_refinery"), max_stairs=20, stair_style="auto",
            )

            if len(walk_pts) >= 2:
                walk_pts.sort(key=lambda p: (p[0], p[1]))
                self.add_walk(f"walk_{dist_id}_{abs(int(orig[0]))}", walk_pts[:16])

            if dist_id not in seen_districts:
                seen_districts[dist_id] = {
                    "id": dist_id,
                    "label": dlabel,
                    "centre": [round(orig[0], 1), round(orig[1], 1), round(terrace_z(orig[0], orig[1]), 1)],
                    "yaw_deg": yaw,
                    "style": style,
                    "palette": pal,
                    "buildings": 0,
                    "enterables": 0,
                }
        self.districts = list(seen_districts.values())

    # -----------------------------------------------------------------------
    # Pass 5: 6 Cohesive Paved Desert Oasis & Mesa-Rim Hamlet Patches (`city_gen.NeighborhoodPatchGenerator`)
    # -----------------------------------------------------------------------
    def build_cohesive_desert_patches(self) -> None:
        self.patch_reports = self.patch_gen.build_patches(
            self,
            NEIGHBORHOOD_PATCHES,
            natural_terrain_z_fn=kharis_terrain_z,
            is_water_fn=is_water,
            enterable_placer=self.enterable_placer,
            alley_gen=self.alley_gen,
            min_ground_z=WATER_Z + 1.0,
        )
        for pr in self.patch_reports:
            cx, cy, cz = pr["centre"]
            yaw = pr["yaw_deg"]
            p0 = local_to_world(-16.0, 0.0, (cx, cy), yaw)
            p1 = local_to_world(+16.0, 0.0, (cx, cy), yaw)
            self.add_walk(
                f"walk_{pr['patch_id']}",
                [[round(p0[0], 2), round(p0[1], 2), round(cz, 2)], [round(cx, 2), round(cy, 2), round(cz, 2)], [round(p1[0], 2), round(p1[1], 2), round(cz, 2)]],
            )

    # -----------------------------------------------------------------------
    # Pass 6: Walk-Graph Spine Unifying All 3 Districts, 6 Hamlets, Pads, Hubs & Alleys
    # -----------------------------------------------------------------------
    def build_citywide_walk_graph(self) -> None:
        hub_order = ["hub_k3_mesa_citadel", "hub_k1_oasis_bazaar", "hub_k2_starport_yard"]
        spine_pts = [self.transit_gen.hubs[hid]["centre"] for hid in hub_order if hid in self.transit_gen.hubs]
        dense_spine: list[list[float]] = []
        for a, b in zip(spine_pts[:-1], spine_pts[1:]):
            dist = max(1.0, math.hypot(b[0] - a[0], b[1] - a[1]))
            steps = max(1, int(math.ceil(dist / 24.0)))
            for i in range(steps):
                t = i / steps
                dense_spine.append([
                    round(a[0] + (b[0] - a[0]) * t, 2),
                    round(a[1] + (b[1] - a[1]) * t, 2),
                    round(a[2] + (b[2] - a[2]) * t, 2),
                ])
        if spine_pts:
            dense_spine.append(spine_pts[-1])
        self.add_walk("walk_kharis_canyon_master_spine", dense_spine)

        hub_centres = [h["centre"] for h in self.transit_gen.hubs.values()]

        def _link_to_hub(tag: str, pt: list[float]) -> None:
            nh = min(hub_centres, key=lambda c: (c[0] - pt[0]) ** 2 + (c[1] - pt[1]) ** 2)
            dist = max(1.0, math.hypot(nh[0] - pt[0], nh[1] - pt[1]))
            steps = max(1, int(math.ceil(dist / 24.0)))
            pts = [
                [
                    round(pt[0] + (nh[0] - pt[0]) * (i / steps), 2),
                    round(pt[1] + (nh[1] - pt[1]) * (i / steps), 2),
                    round(pt[2] + (nh[2] - pt[2]) * (i / steps), 2),
                ]
                for i in range(steps + 1)
            ]
            self.add_walk(f"walk_link_{tag}", pts)

        for idx_w, wp in enumerate(list(self.walk_paths)):
            if wp["name"] == "walk_kharis_canyon_master_spine":
                continue
            _link_to_hub(f"path_{idx_w}", wp["points"][0])
        for pd in self.pads:
            _link_to_hub(pd["name"], pd["centre"])
        for sp_i, sp in enumerate(self.npc_spots):
            _link_to_hub(f"npc_{sp_i}", sp["point"])

        for d in self.districts:
            self.clear_boxes.append({
                "name": f"clear_{d['id']}",
                "centre": d["centre"],
                "half_extents_m": [260.0, 220.0, 120.0],
                "yaw_deg": d["yaw_deg"],
            })

    # -----------------------------------------------------------------------
    # Pass 7: BFS Walk Graph & Validation Suite
    # -----------------------------------------------------------------------
    def verify_walk_graph(self) -> dict[str, Any]:
        nodes: list[tuple[float, float, float, int]] = []
        for wi, wp in enumerate(self.walk_paths):
            for pt in wp["points"]:
                nodes.append((float(pt[0]), float(pt[1]), float(pt[2]), wi))
        n = len(nodes)
        if n == 0:
            return {"points_on_walks": 0, "walks_total": 0, "walks_joined": 0, "all_walks_in_one_net": False, "spots_total": 0, "spots_reached": 0, "all_spots_reachable": False, "pads_total": 0, "pads_reached": 0, "all_pads_reachable": False}

        cs = 32.0
        grid: dict[tuple[int, int], list[int]] = {}
        for i, (x, y, _z, _wi) in enumerate(nodes):
            grid.setdefault((int(math.floor(x / cs)), int(math.floor(y / cs))), []).append(i)

        adj: list[list[int]] = [[] for _ in range(n)]
        cursor = 0
        for wp in self.walk_paths:
            m = len(wp["points"])
            for k in range(m - 1):
                adj[cursor + k].append(cursor + k + 1)
                adj[cursor + k + 1].append(cursor + k)
            cursor += m
        for i, (x, y, _z, _wi) in enumerate(nodes):
            gx, gy = int(math.floor(x / cs)), int(math.floor(y / cs))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    for j in grid.get((gx + dx, gy + dy), ()):
                        if j > i and math.hypot(x - nodes[j][0], y - nodes[j][1]) <= 30.0:
                            adj[i].append(j)
                            adj[j].append(i)

        visited = [False] * n
        q = deque([0])
        visited[0] = True
        while q:
            u = q.popleft()
            for v in adj[u]:
                if not visited[v]:
                    visited[v] = True
                    q.append(v)

        paths_reached = {nodes[i][3] for i in range(n) if visited[i]}

        def _point_reachable(px: float, py: float, tol: float = 34.0) -> bool:
            gx, gy = int(math.floor(px / cs)), int(math.floor(py / cs))
            for dy in (-2, -1, 0, 1, 2):
                for dx in (-2, -1, 0, 1, 2):
                    for idx in grid.get((gx + dx, gy + dy), ()):
                        if visited[idx] and math.hypot(px - nodes[idx][0], py - nodes[idx][1]) <= tol:
                            return True
            return False

        spots_reached = sum(1 for sp in self.npc_spots if _point_reachable(sp["point"][0], sp["point"][1], 32.0))
        pads_reached = sum(1 for pd in self.pads if _point_reachable(pd["centre"][0], pd["centre"][1], 48.0))
        return {
            "points_on_walks": n,
            "walks_total": len(self.walk_paths),
            "walks_joined": len(paths_reached),
            "all_walks_in_one_net": len(paths_reached) == len(self.walk_paths),
            "spots_total": len(self.npc_spots),
            "spots_reached": spots_reached,
            "all_spots_reachable": spots_reached == len(self.npc_spots),
            "pads_total": len(self.pads),
            "pads_reached": pads_reached,
            "all_pads_reachable": pads_reached == len(self.pads),
        }

    def build(self) -> dict[str, Any]:
        self.build_grand_bazaar_promenade()
        self.build_district_heroes_and_starport()
        self.build_connected_transit_network()
        self.build_compact_desert_cores()
        self.build_cohesive_desert_patches()
        self.build_citywide_walk_graph()

        for d in self.districts:
            did = d["id"]
            d["buildings"] = self.region_buildings.get(did, 0)
            d["enterables"] = self.enterable_placer.by_district.get(did, 0)

        all_district_ids = [d["id"] for d in self.districts]
        self.transit_report = self.transit_gen.validate_and_report(all_district_ids)
        variant_summary = self.enterable_placer.summary()

        all_24_mkst = {p for grp in MICRO_KIT_URBAN_STREETSCAPE_PARTS.values() for p in grp}
        mkst_used_set = set(self.mkst_part_counts.keys())
        mkst_missing = sorted(all_24_mkst - mkst_used_set)

        xs, ys, zs = [], [], []
        total_tris = 0
        nan_count = 0
        for row in self.instances:
            pid = self._block_part_ids[row[0]]
            rec = self.cat.get(pid)
            sc = float(row[8]) if len(row) >= 9 else 1.0
            for v in row[2:]:
                if math.isnan(float(v)) or math.isinf(float(v)):
                    nan_count += 1
            bmin, bmax = rec["bounds_min"], rec["bounds_max"]
            xs.extend([row[2] + bmin[0] * sc, row[2] + bmax[0] * sc])
            ys.extend([row[3] + bmin[1] * sc, row[3] + bmax[1] * sc])
            zs.extend([row[4] + bmin[2] * sc, row[4] + bmax[2] * sc])
            total_tris += rec["triangles"]

        missing_glbs = []
        for pid in self._block_part_ids:
            rel = self.cat.get(pid).get("visual_glb", "")
            if not rel or not (PROJECT / rel).exists():
                missing_glbs.append((pid, rel))

        walk_check = self.verify_walk_graph()
        total_buildings = sum(self.building_counts.values())
        patches_with_ents = sum(1 for r in self.patch_reports if r.get("enterables", 0) > 0)
        districts_with_ents = sum(1 for d in self.districts if d.get("enterables", 0) > 0)
        min_patch_bldgs = min((r["buildings"] for r in self.patch_reports), default=0)

        passed = (
            nan_count == 0
            and len(missing_glbs) == 0
            and len(mkst_missing) == 0
            and walk_check["all_walks_in_one_net"]
            and walk_check["all_spots_reachable"]
            and walk_check["all_pads_reachable"]
            and self.singleton_buildings_on_sand == 0
            and min_patch_bldgs >= 4
            and 550 <= total_buildings <= 1250
            and len(self.enterable) >= 55
            and districts_with_ents == len(self.districts)
            and patches_with_ents == len(self.patch_reports)
            and self.street_stats["gw_stairs_and_ramps"] >= 30
            and self.alley_gen.stats.procedural_back_alleys >= 40
            and self.transit_report["all_hubs_connected"]
            and self.transit_report["all_districts_transit_served"]
            and self.transit_report["disconnected_track_stubs"] == 0
            and self.transit_report["road_cars"] == 0
        )

        doc: dict[str, Any] = {
            "schema": "spacegame_modular_site_v2",
            "version": "kharis_prime_v1",
            "name": "kharis_prime",
            "title": "Kharis Prime",
            "subtitle": "Compact Red-Rock Canyon & Turquoise Oasis Frontier Capital Hub (Kharis)",
            "kind": "frontier_capital_hub",
            "archetype": "kharis_desert_canyon_frontier_hub_v1_reusable_city_gen",
            "biome_target": "arid_red_rock_canyon_oasis",
            "flat_radius_m": 280.0,
            "blend_radius_m": 1100.0,
            "wealth": 2,
            "seed": self.seed,
            "built_from": "city_gen_v2_mkst_streetscape_universal_walkable_engine",
            "procedural_city_gen_engine": {
                "package": "Tools/sites/city_gen",
                "modules": [
                    "interior_variant_multiplier",
                    "alley_and_block_generator",
                    "transit_network_generator",
                    "neighborhood_patch_generator",
                ],
                "signage_remap_rules": URBAN_SIGNAGE_REMAP_RULES,
                "city_role": "Example City #2 (Kharis Prime on Kharis) — proves `city_gen/` scales seamlessly from 9.2 km capitals down to 1.5 km arid frontier hubs!",
            },
            "in_orbit": False,
            "map_color": [0.84, 0.48, 0.22],
            "comment": (
                "Kharis Prime V1 — Authentic compact Desert Canyon & Turquoise Oasis Frontier Capital Hub (~1.5 km span) "
                "built 100% on the reusable SpaceGame `Tools/sites/city_gen/` engine! Tightly packed 2–4 story sun-baked "
                "sandstone/terracotta Oasis Bazaar Core, adjacent Mesa Starport & Ore-Refinery Yard joined by a short "
                "canyon-spanning Maglev viaduct, perched Red-Rock Citadel overlook, 6 small cohesive paved hamlet patches "
                "(0 singletons on sand), ALL 24 `micro_kit_urban_streetscape` (`mkst_*`) parts, shaded desert back-alleys, "
                "stepped canyon stairs, 60–90+ enterable interiors & connected desert transit (0 road cars, 0 stubs)."
            ),
            "bounds": {
                "x": [round(min(xs), 1), round(max(xs), 1)],
                "y": [round(min(ys), 1), round(max(ys), 1)],
                "z": [round(min(zs), 1), round(max(zs), 1)],
            },
            "clear_boxes": self.clear_boxes,
            "blocks": self._blocks,
            "block_part_ids": self._block_part_ids,
            "palette_names": self._palettes,
            "palettes": {name: KHARIS_DESERT_PALETTES[name] for name in self._palettes},
            "instances": self.instances,
            "rings": {
                "ring1": {
                    "label": "Oasis Grand Bazaar & Shaded Canyon Alleys — GRAND BAZAAR Portal, Articulated Desert Street Tram & Full `mkst_*` Streetscape",
                    "buildings": self.building_counts["ring1"],
                    "instances": self.instance_counts["ring1"],
                    "cull_dist_m": 3000.0,
                    "collision": "complex_as_simple",
                },
                "ring2": {
                    "label": "Adjacent Desert Starport Apron + Ore-Refinery Yard & Perched Mesa-Rim Citadel Joined by Canyon Maglev Viaduct",
                    "buildings": self.building_counts["ring2"],
                    "instances": self.instance_counts["ring2"],
                    "cull_dist_m": 12000.0,
                    "collision": "simple_box",
                },
                "ring3": {
                    "label": "6 Small Cohesive Paved Sandstone Oasis & Mesa-Rim Hamlet Patches (0 singletons on bare sand)",
                    "buildings": self.building_counts["ring3"],
                    "instances": self.instance_counts["ring3"],
                    "cull_dist_m": 35000.0,
                    "collision": "none_hlod",
                },
            },
            "districts": self.districts,
            "transit_network": self.transit_report,
            "interior_variants_summary": variant_summary,
            "procedural_alleys_summary": {
                "procedural_back_alleys": self.alley_gen.stats.procedural_back_alleys,
                "alley_segments": self.alley_gen.stats.alley_segments,
                "noodle_alley_conduits": self.alley_gen.stats.noodle_alley_conduits,
                "skybridge_galleria_passages": self.alley_gen.stats.skybridge_galleria_passages,
                "hillside_stairs_and_ramps": self.street_stats["gw_stairs_and_ramps"],
                "mkst_stair_flights": self.street_stats["mkst_stair_flights"],
                "alley_micro_props_placed": self.alley_gen.stats.alley_micro_props_placed,
                "rooftop_assemblies_placed": self.alley_gen.stats.rooftop_assemblies_placed,
                "alleys_by_district": dict(sorted(self.alley_gen.stats.alleys_by_district.items())),
            },
            "micro_kit_urban_streetscape_summary": {
                "unique_mkst_parts_used": len(mkst_used_set),
                "total_mkst_catalog_parts": len(all_24_mkst),
                "missing_mkst_parts": mkst_missing,
                "total_mkst_instances": self.street_stats["mkst_micro_props"],
                "counts_by_part": dict(sorted(self.mkst_part_counts.items())),
            },
            "neighborhood_patches": {
                "total_patches": len(self.patch_reports),
                "patches_with_enterables": patches_with_ents,
                "tier_counts": {
                    "tier1_large_terraces": sum(1 for r in self.patch_reports if r["tier"] == 1),
                    "tier2_urban_villages": sum(1 for r in self.patch_reports if r["tier"] == 2),
                    "tier3_outer_hamlets": sum(1 for r in self.patch_reports if r["tier"] == 3),
                },
                "min_buildings_per_patch": min_patch_bldgs,
                "max_buildings_per_patch": max((r["buildings"] for r in self.patch_reports), default=0),
                "total_patch_buildings": sum(r["buildings"] for r in self.patch_reports),
                "total_patch_enterables": sum(r.get("enterables", 0) for r in self.patch_reports),
                "singleton_buildings_on_sand": self.singleton_buildings_on_sand,
                "patches": self.patch_reports,
            },
            "density_band_buildings": self.band_buildings,
            "street_network_counts": self.street_stats,
            "counts": {
                "total_buildings": total_buildings,
                "ring1_buildings": self.building_counts["ring1"],
                "ring2_buildings": self.building_counts["ring2"],
                "ring3_buildings": self.building_counts["ring3"],
                "core_buildings": self.band_buildings["band1_core"] + self.band_buildings["band2_inner"],
                "patch_buildings": (
                    self.band_buildings["patch_tier1_terrace"]
                    + self.band_buildings["patch_tier2_village"]
                    + self.band_buildings["patch_tier3_hamlet"]
                ),
                "neighborhood_patch_count": len(self.patch_reports),
                "patches_with_enterables": patches_with_ents,
                "districts_with_enterables": districts_with_ents,
                "singleton_buildings_on_sand": self.singleton_buildings_on_sand,
                "total_instances": len(self.instances),
                "unique_blocks": len(self._blocks),
                "gw_stairs_and_ramps": self.street_stats["gw_stairs_and_ramps"],
                "mkst_stair_flights": self.street_stats["mkst_stair_flights"],
                "procedural_back_alleys": self.alley_gen.stats.procedural_back_alleys,
                "tier1_micro_props": self.street_stats["tier1_micro_props"],
                "mkst_micro_props": self.street_stats["mkst_micro_props"],
                "total_pads": len(self.pads),
                "total_enterable": len(self.enterable),
                "distinct_interior_variants_used": variant_summary["distinct_variants_used"],
                "total_catalog_variants": variant_summary["total_catalog_variants"],
                "total_npc_spots": len(self.npc_spots),
                "total_lights": len(self.lights),
                "clear_boxes": len(self.clear_boxes),
                "estimated_instanced_triangles": total_tris,
                "metro_width_m": round(max(xs) - min(xs), 1),
                "metro_depth_m": round(max(ys) - min(ys), 1),
            },
            "pads": self.pads,
            "enterable": self.enterable,
            "player_spots": self.player_spots,
            "approach": self.approach,
            "npc_spots": self.npc_spots,
            "walk_paths": self.walk_paths,
            "lights": self.lights,
            "validation": {
                "passed": passed,
                "nan_or_inf_values": nan_count,
                "missing_glbs": missing_glbs,
                "missing_mkst_parts": mkst_missing,
                "mesh_resolution_pct": round(100.0 * (len(self._blocks) - len(missing_glbs)) / max(1, len(self._blocks)), 2),
                "singleton_buildings_on_sand": self.singleton_buildings_on_sand,
                "min_buildings_per_patch": min_patch_bldgs,
                "total_enterables": len(self.enterable),
                "distinct_interior_variants_used": variant_summary["distinct_variants_used"],
                "districts_with_enterables": districts_with_ents,
                "patches_with_enterables": patches_with_ents,
                "gw_stairs_and_ramps": self.street_stats["gw_stairs_and_ramps"],
                "procedural_back_alleys": self.alley_gen.stats.procedural_back_alleys,
                "mkst_unique_parts": len(mkst_used_set),
                "mkst_total_instances": self.street_stats["mkst_micro_props"],
                "transit_all_hubs_connected": self.transit_report["all_hubs_connected"],
                "transit_all_districts_served": self.transit_report["all_districts_transit_served"],
                "transit_disconnected_stubs": self.transit_report["disconnected_track_stubs"],
                "road_cars": self.transit_report["road_cars"],
                "walk_graph_connected": walk_check["all_walks_in_one_net"],
                "walk_graph_details": walk_check,
            },
        }
        return doc


def main() -> int:
    ap = argparse.ArgumentParser(description="Build Kharis Prime V1 Compact Desert Canyon Frontier Hub JSON via reusable `city_gen`")
    ap.add_argument("--out", type=str, default=str(DEFAULT_OUT))
    ap.add_argument("--seed", type=int, default=202609)
    args = ap.parse_args()

    catalog = RegistryCatalog()
    architect = KharisPrimeArchitect(catalog, seed=args.seed)
    doc = architect.build()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(doc, indent=2), encoding="utf-8")

    c = doc["counts"]
    v = doc["validation"]
    np_info = doc["neighborhood_patches"]
    tr = doc["transit_network"]
    iv = doc["interior_variants_summary"]
    al = doc["procedural_alleys_summary"]
    ms = doc["micro_kit_urban_streetscape_summary"]
    print(f"[kharis_prime_city_builder V1] Wrote {out_path} ({out_path.stat().st_size // 1024} KB)")
    print(f"  Hub Span         : {c['metro_width_m']:.0f} m × {c['metro_depth_m']:.0f} m | X={doc['bounds']['x']} Y={doc['bounds']['y']} Z={doc['bounds']['z']}")
    print(f"  Total Buildings  : {c['total_buildings']:,} (Core={c['core_buildings']:,} | Patches={c['patch_buildings']:,} | R1={c['ring1_buildings']} | R2={c['ring2_buildings']} | R3={c['ring3_buildings']})")
    print(f"  Patch Summary    : {np_info['total_patches']} patches ({np_info['patches_with_enterables']} w/ enterables | {np_info['total_patch_enterables']} patch enterables) | singletons={np_info['singleton_buildings_on_sand']}")
    print(f"  Enterables (180v): {c['total_enterable']} total across {c['districts_with_enterables']}/{len(doc['districts'])} districts | {iv['distinct_variants_used']}/{iv['total_catalog_variants']} distinct variants | {iv['distinct_archetypes_used']}/18 archetypes | {iv['interior_overlay_props_placed']} interior overlays")
    print(f"  Alleys & Stairs  : {al['procedural_back_alleys']} shaded back-alleys ({al['alley_segments']} segs, {al['noodle_alley_conduits']} conduits, {al['skybridge_galleria_passages']} gallerias) | {c['gw_stairs_and_ramps']} stairs/ramps ({c['mkst_stair_flights']} mkst_ flights) | {c['tier1_micro_props']:,} Tier-1 micro-props")
    print(f"  Streetscape mkst : {ms['unique_mkst_parts_used']}/{ms['total_mkst_catalog_parts']} unique parts | {ms['total_mkst_instances']:,} mkst_* instances | missing={ms['missing_mkst_parts']}")
    print(f"  Connected Transit: lines={tr.get('total_lines', 0)} | hubs={tr.get('hubs_connected_in_one_network', 0)}/{tr.get('total_hubs', 0)} connected | all_districts={tr.get('all_districts_transit_served')} | stubs={tr.get('disconnected_track_stubs')} | road_cars={tr.get('road_cars')} | counts={tr.get('counts')}")
    print(f"  Total HISM Inst  : {c['total_instances']:,} across {c['unique_blocks']} unique meshes")
    print(f"  Districts (3)    : " + " | ".join(f"{d['id']}={d['buildings']}b/{d.get('enterables', 0)}e" for d in doc["districts"]))
    print(f"  Validation       : passed={v['passed']} | mesh_res={v['mesh_resolution_pct']}% | NaNs={v['nan_or_inf_values']} | walk_BFS={v['walk_graph_details']}")
    if not v["passed"]:
        print("VALIDATION FAILED!", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
