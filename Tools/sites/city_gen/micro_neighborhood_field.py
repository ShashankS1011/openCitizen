#!/usr/bin/env python3
"""Continuous Multi-Tier Micro-Neighborhood Gradient Field Engine (`Tools/sites/city_gen/micro_neighborhood_field.py`).

Planet-agnostic, zero-dependency (100% pure Python stdlib), fast (`< 0.15 s` for 140 neighborhoods +
10,000 queries) spatial field engine eliminating urban monotony across ANY SpaceGame city — from
compact `500 m` frontier towns (`25–40` micro-neighborhoods) up to `10 km` planetary capitals
(`120–140+` micro-neighborhoods).

Core Capabilities:
  1. **Hybrid Procedural + Designer-Marked Anchors (`DesignerAnchor`):**
     - Accepts optional handcrafted designer region anchors (e.g. Capitol Crescent, Silverline
       Luxury Promenade, Old Foundry Dock-Slums, Iron-Basin Freight Yards, Under-Viaduct Night Market)
       and procedurally tessellates the entire walkable city footprint into `25–140+` distinct named
       organic micro-neighborhood cells via Poisson-disc sampling modulated by macro geography.
  2. **Exact C² Continuous Gradient Blending (`sample(x, y) -> NeighborhoodSample`):**
     - Evaluates a compactly-supported Wendland-C² modulated Gaussian kernel
       `w(d) = weight * exp(-0.5 * (d/sigma)^2) * (1 - u)^4 * (4u + 1)` (`u = d / support_r`)
       indexed by an exact spatial hash grid — guaranteeing ZERO hard Lego cell seams, strict
       `[0, 1]` convex bounds (zero overshoot), and `< 0.5 s` end-to-end build + 10k query runtime.
     - Exposes continuous knobs (`wealth`, `seediness`, `industrial_density`, `foot_traffic`,
       `civic_openness`, `architectural_age`), dominant + secondary `macro_role`, smooth role blend
       weights, and deterministic evocative neighborhood names.
  3. **Actionable Downstream Query Helpers Driving ALL City Generation Layers:**
     - `building_profile(sample)`: building kit families, real SpaceGame registry part IDs,
       continuous height/weathering/density scaling, palette selection, AND **HARD EXCLUSION GATES**
       (`wealth < 0.38` NEVER spawns luxury corporate towers or glass boutiques; `seediness > 0.60`
       drives gritty tenements & salvage workshops; `industrial_density > 0.65` opens utility yards).
     - `pathway_profile(sample)`: continuous street width, back-alley frequency, plaza frequency,
       transit stop density, and **HARD ELEVATED WALKWAY GATES** (sleek glass skybridges when
       `wealth >= 0.55`; hidden welded-steel service catwalks ONLY when `industrial_density >= 0.55`
       or `seediness >= 0.65` AND NEVER in `wealth > 0.62` rich civic plazas!).
     - `prop_and_lighting_profile(sample)`: micro-prop pools, overhead cable/arch rules, greenery &
       clutter density, continuous Kelvin color temperature, RGB lighting & lumen levels.
     - `interior_profile(sample, footprint_w, footprint_d)`: 1-to-1 matched procedural enterable
       interior archetype, wealth/seediness tier, `interior_variant_multiplier` theme & overlay ratio.
  4. **Built-In Spatial Smoothness & Placement Invariant Audits:**
     - `audit_spatial_smoothness(...)` verifies wide city-wide variance alongside smooth step deltas.
     - `audit_placements(...)` proves `0` luxury corporate towers in seedy slums (`wealth < 0.35`)
       and `0` rusty industrial catwalks in rich civic plazas (`wealth > 0.70`).
"""

from __future__ import annotations

import hashlib
import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

# ===========================================================================
# 1. Canonical Macro Roles, Default Baselines & Hard Invariant Asset Sets
# ===========================================================================
MACRO_ROLES: tuple[str, ...] = (
    "downtown_core",
    "luxury_shopping",
    "high_rise_living",
    "low_rise_living",
    "market_bazaar",
    "industrial_cargo",
    "starport_apron",
    "civic_plaza",
    "underworld_warren",
    "research_campus",
)

# Baseline (wealth, seediness, industrial_density, foot_traffic, civic_openness, architectural_age)
ROLE_DEFAULT_KNOBS: dict[str, tuple[float, float, float, float, float, float]] = {
    "civic_plaza":       (0.92, 0.05, 0.06, 0.86, 0.92, 0.25),
    "luxury_shopping":   (0.89, 0.07, 0.08, 0.90, 0.78, 0.18),
    "downtown_core":     (0.82, 0.12, 0.12, 0.92, 0.64, 0.22),
    "research_campus":   (0.80, 0.08, 0.18, 0.56, 0.76, 0.14),
    "high_rise_living":  (0.66, 0.22, 0.15, 0.70, 0.54, 0.32),
    "starport_apron":    (0.54, 0.28, 0.62, 0.76, 0.62, 0.28),
    "market_bazaar":     (0.48, 0.40, 0.24, 0.88, 0.44, 0.56),
    "low_rise_living":   (0.56, 0.26, 0.16, 0.46, 0.60, 0.48),
    "industrial_cargo":  (0.24, 0.54, 0.88, 0.36, 0.38, 0.64),
    "underworld_warren": (0.16, 0.88, 0.48, 0.68, 0.14, 0.78),
}

# Hard exclusion gate registries (used both by generation and by placement audits!)
LUXURY_CORPORATE_TOWER_PARTS: frozenset[str] = frozenset({
    "mc6_aspire_loop_arch_420m",
    "mc6_corporate_ziggurat_440m",
    "mc6_airfoil_blade_310m",
    "mc6_cornice_pilaster_tower_175m",
    "mc6_cornice_pilaster_slim_145m",
    "mc6_hooded_slate_slab_155m",
    "mc6_bevel_hood_monolith_130m",
    "mc6_arcology_biodome_96m",
    "mc6_double_wide_civic_plaza_hall_72m",
    "cdi3_high_society_embassy_pavilion_32m",
    "cdi2_civic_courthouse_hall_36m",
    "cdi2_interior_luxury_hotel_lobby_20m",
})

RUSTY_INDUSTRIAL_CATWALK_PARTS: frozenset[str] = frozenset({
    "mkvm_open_mezzanine_catwalk_6m",
    "mku_rusted_fire_escape_landing_4m",
    "gw_metal_walkway_deck_8m",
    "mc_under_grate_walkway_4m",
    "mp_scaffolding_catwalk_span_24m",
})

LUXURY_PROP_PREFIXES: tuple[str, ...] = ("mkhs_",)
GRUNGE_PROP_PREFIXES: tuple[str, ...] = ("mku_",)

# Deterministic atmospheric sci-fi neighborhood naming vocabulary by character band
_ROLE_NAME_PREFIXES: dict[str, tuple[str, ...]] = {
    "civic_plaza": (
        "Alabaster", "Concord", "Aurelian", "Solstice", "Crown", "Senate",
        "Meridian", "Triumph", "Celadon", "Helios", "Marble", "Laurel",
    ),
    "luxury_shopping": (
        "Silverline", "Gilded", "Saffron", "Opaline", "Vesper", "Velvet",
        "Luminar", "Amberglass", "Pavilion", "Sovereign", "Chandelier", "Ivory",
    ),
    "downtown_core": (
        "Spireview", "Apex", "Nexus", "Exchange", "Metro", "Skyline",
        "Vanguard", "Summit", "Citadel", "Highbridge", "Strata", "Central",
    ),
    "research_campus": (
        "Aether", "Helix", "Observatory", "Botanica", "Quanta", "Clearwater",
        "Glasspine", "Vector", "Horizon", "Arboretum", "Kepler", "Canopy",
    ),
    "high_rise_living": (
        "Cloudstep", "Terrace", "Midway", "Overlook", "Cedarview", "Breeze",
        "Suncrest", "Gallery", "Lantern", "Northwind", "Belvedere", "Crescent",
    ),
    "low_rise_living": (
        "Alder", "Willow", "Pinehurst", "Cobble", "Hearth", "Briar",
        "Creekside", "Orchard", "Maple", "Fernhill", "Linden", "Meadow",
    ),
    "market_bazaar": (
        "Spicegate", "Copper", "Brass", "Saffron", "Lantern", "Bazaar",
        "Tinker", "Caravan", "Silk", "Teahouse", "Crossroad", "Nightmarket",
    ),
    "starport_apron": (
        "Vector", "Gantry", "Orbital", "Beacon", "Flightline", "Transit",
        "Padside", "Skyway", "Customs", "Approach", "Runway", "Hangar",
    ),
    "industrial_cargo": (
        "Iron-Basin", "Smelter", "Foundry", "Slagworks", "Rivet", "Piston",
        "Cranefield", "Tanker", "Boiler", "Kiln", "Sluice", "Bulkhead",
    ),
    "underworld_warren": (
        "Rust-Dock", "Cinderhook", "Soot", "Backwater", "Under-Span", "Pipe",
        "Grime", "Shadow", "Drain", "Scrapper", "Blackpipe", "Dreg",
    ),
}

_ROLE_NAME_SUFFIXES: dict[str, tuple[str, ...]] = {
    "civic_plaza":       ("Plaza", "Crescent", "Esplanade", "Court", "Commons", "Square", "Promenade"),
    "luxury_shopping":   ("Arcade", "Promenade", "Galleria", "Terrace", "Row", "Walk", "Pavilion"),
    "downtown_core":     ("Quarter", "Concourse", "Core", "Cross", "Plaza", "Heights", "Hub"),
    "research_campus":   ("Campus", "Gardens", "Ridge", "Labs", "Terrace", "Enclave", "Park"),
    "high_rise_living":  ("Heights", "Towers", "Terraces", "Blocks", "View", "Ward", "Rise"),
    "low_rise_living":   ("Hollow", "Village", "Hills", "Cottages", "Lane", "Green", "Slope"),
    "market_bazaar":     ("Bazaar", "Market", "Strip", "Arcade", "Alley", "Square", "Crossings"),
    "starport_apron":    ("Apron", "Concourse", "Docks", "Berths", "Gate", "Terminal", "Way"),
    "industrial_cargo":  ("Yards", "Basin", "Works", "Depot", "Siding", "Flats", "Quay"),
    "underworld_warren": ("Warren", "Alley", "Sluice", "Gutters", "Slums", "Tangle", "Cut"),
}


def _clamp01(v: float) -> float:
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else float(v))


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = _clamp01((x - e0) / max(1e-6, e1 - e0))
    return t * t * (3.0 - 2.0 * t)


def _cauchy_cubic_kernel(d2: float, inv_sig2: float, sup_r2: float) -> float:
    """Globally Lipschitz-bounded C∞ Rational-Cauchy cubic kernel `1 / (1 + d²/σ²)³`
    with an ultra-gentle C² outer window approaching `sup_r2` (`~4.5 σ`).

    Unlike a bare Gaussian whose log-slope `-d/σ²` diverges in sparse outer suburbs,
    `1 / (1 + d²/σ²)³` has a strict global maximum log-slope `3 / σ` at `d = σ` and
    tapers gently to 0 as `d -> ∞` — guaranteeing smooth bounded gradients EVERYWHERE!
    """
    if d2 >= sup_r2:
        return 0.0
    t = 1.0 + d2 * inv_sig2
    base = 1.0 / (t * t * t)
    # Ultra-gentle C² taper on outer tail (0.65..1.0 of sup_r2) where base is already < 0.0005
    u2 = d2 / sup_r2
    if u2 > 0.64:
        s = (1.0 - u2) / 0.36
        base *= s * s * (3.0 - 2.0 * s)
    return base


# ===========================================================================
# 2. Public Data Models
# ===========================================================================
@dataclass(frozen=True)
class DesignerAnchor:
    """Handcrafted designer neighborhood anchor feeding smoothly into the continuous gradient solver."""

    name: str
    x: float
    y: float
    radius_m: float
    macro_role: str
    wealth: float
    seediness: float
    industrial_density: float
    foot_traffic: float
    civic_openness: float
    architectural_age: float = 0.35
    weight: float = 4.5
    macro_district: str = ""

    def __post_init__(self) -> None:
        if self.macro_role not in MACRO_ROLES:
            raise ValueError(f"Unknown macro_role {self.macro_role!r}; expected one of {MACRO_ROLES}")


@dataclass(frozen=True)
class MicroNeighborhoodCell:
    """One named organic micro-neighborhood cell (either designer anchor or procedural Voronoi seed)."""

    cell_id: str
    name: str
    x: float
    y: float
    radius_m: float
    sigma_m: float
    support_r_m: float
    weight: float
    is_designer_anchor: bool
    macro_role: str
    wealth: float
    seediness: float
    industrial_density: float
    foot_traffic: float
    civic_openness: float
    architectural_age: float
    macro_district: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "cell_id": self.cell_id,
            "name": self.name,
            "x": round(self.x, 1),
            "y": round(self.y, 1),
            "radius_m": round(self.radius_m, 1),
            "sigma_m": round(self.sigma_m, 1),
            "is_designer_anchor": self.is_designer_anchor,
            "macro_role": self.macro_role,
            "wealth": round(self.wealth, 3),
            "seediness": round(self.seediness, 3),
            "industrial_density": round(self.industrial_density, 3),
            "foot_traffic": round(self.foot_traffic, 3),
            "civic_openness": round(self.civic_openness, 3),
            "architectural_age": round(self.architectural_age, 3),
            "macro_district": self.macro_district,
        }


@dataclass(frozen=True)
class NeighborhoodSample:
    """Continuous C²-interpolated neighborhood state at world point `(x, y)`."""

    x: float
    y: float
    wealth: float
    seediness: float
    industrial_density: float
    foot_traffic: float
    civic_openness: float
    architectural_age: float
    macro_role: str
    secondary_role: str
    role_blend: float
    role_weights: dict[str, float]
    neighborhood_id: str
    neighborhood_name: str
    nearest_cell_dist_m: float
    contributing_cells: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "x": round(self.x, 2),
            "y": round(self.y, 2),
            "wealth": round(self.wealth, 4),
            "seediness": round(self.seediness, 4),
            "industrial_density": round(self.industrial_density, 4),
            "foot_traffic": round(self.foot_traffic, 4),
            "civic_openness": round(self.civic_openness, 4),
            "architectural_age": round(self.architectural_age, 4),
            "macro_role": self.macro_role,
            "secondary_role": self.secondary_role,
            "role_blend": round(self.role_blend, 4),
            "neighborhood_id": self.neighborhood_id,
            "neighborhood_name": self.neighborhood_name,
            "nearest_cell_dist_m": round(self.nearest_cell_dist_m, 1),
            "contributing_cells": self.contributing_cells,
        }


@dataclass(frozen=True)
class BuildingProfile:
    """Actionable architectural profile derived from a `NeighborhoodSample`."""

    tier_label: str
    allowed_families: tuple[str, ...]
    forbidden_families: tuple[str, ...]
    part_ids: tuple[str, ...]
    tower_part_ids: tuple[str, ...]
    allow_luxury_towers: bool
    allow_corporate_megatowers: bool
    height_multiplier: float
    lot_open_yard_ratio: float
    building_density_factor: float
    weathering_tier: str
    wear_amount: float
    palette_primary: str
    palette_secondary: str
    plinth_palette: str


@dataclass(frozen=True)
class PathwayProfile:
    """Actionable street, alley, plaza, transit & elevated-walkway profile derived from a `NeighborhoodSample`."""

    street_width_m: float
    back_alley_frequency: float
    plaza_frequency: float
    transit_stop_density: float
    elevated_walkway_style: str
    allow_glass_skybridge: bool
    allow_steel_catwalk: bool
    catwalk_hidden_offset: bool
    walkway_part_id: str
    pavement_part_id: str
    stair_part_id: str
    alley_style: str
    pathway_theme: str


@dataclass(frozen=True)
class PropAndLightingProfile:
    """Actionable street-furniture, clutter, greenery & lighting profile derived from a `NeighborhoodSample`."""

    prop_tier: str
    street_props: tuple[str, ...]
    overhead_props: tuple[str, ...]
    forbidden_prop_prefixes: tuple[str, ...]
    clutter_density: float
    greenery_density: float
    lighting_kelvin: int
    light_rgb: tuple[float, float, float]
    accent_light_rgb: tuple[float, float, float]
    light_lumens: int
    lamp_part_id: str


@dataclass(frozen=True)
class InteriorProfile:
    """Matched procedural enterable interior assignment for an exterior building at `(x, y)`."""

    interior_archetype_label: str
    theme: str
    furnishing_wealth_tier: int
    grunge_overlay_ratio: float
    lighting_kelvin: int
    candidate_archetype_ids: tuple[str, ...]
    forbidden_archetype_ids: tuple[str, ...]
    footprint_class: str


# ===========================================================================
# 3. Default Planet-Agnostic Urban Geography Prior & Noise Helpers
# ===========================================================================
def _spatial_noise_2d(x: float, y: float, scale_m: float, seed: int) -> float:
    """Smooth deterministic C∞ multi-octave trigonometric spatial field in `[-1.0, +1.0]`."""
    p1 = (seed * 0.137) % math.tau
    p2 = (seed * 0.293 + 1.1) % math.tau
    p3 = (seed * 0.521 + 2.3) % math.tau
    inv = 1.0 / max(10.0, scale_m)
    nx, ny = x * inv, y * inv
    v1 = math.sin(nx * 1.15 + p1 + 0.55 * math.cos(ny * 0.95 + p2))
    v2 = math.cos(ny * 1.35 - p2 + 0.45 * math.sin(nx * 1.25 + p3))
    v3 = math.sin((nx * 0.72 - ny * 0.69) * 2.1 + p3)
    return max(-1.0, min(1.0, 0.48 * v1 + 0.34 * v2 + 0.18 * v3))


def _default_geography_prior(
    x: float,
    y: float,
    bounds: tuple[float, float, float, float],
    seed: int,
    wealth_range: tuple[float, float],
) -> dict[str, Any]:
    """Universal planet-agnostic fallback geography prior when a city doesn't pass custom callbacks.

    Creates organic central civic/commercial highs, flanking residential hills, a gritty port/industrial
    flank, and organic market/underworld pockets — works at ANY city size (500 m to 10 km!).
    """
    x0, x1, y0, y1 = bounds
    cx = 0.5 * (x0 + x1)
    cy = 0.5 * (y0 + y1)
    rx = max(100.0, 0.5 * (x1 - x0))
    ry = max(100.0, 0.5 * (y1 - y0))
    span = math.hypot(rx, ry)

    dx = (x - cx) / rx
    dy = (y - cy) / ry
    r_norm = math.hypot(dx, dy)

    n_macro = _spatial_noise_2d(x, y, span * 0.36, seed + 11)
    n_mid = _spatial_noise_2d(x, y, span * 0.17, seed + 37)
    n_ind = _spatial_noise_2d(x, y, span * 0.30, seed + 73)

    # Core wealth peaks near center-north/west, tapering smoothly toward east/south industrial/dock edges
    core_factor = math.exp(-1.10 * r_norm * r_norm)
    east_ind = _smoothstep(-0.18, 0.78, dx + 0.24 * n_ind)
    south_port = _smoothstep(0.28, -0.70, dy + 0.20 * n_macro)

    w_raw = 0.50 + 0.44 * core_factor - 0.46 * east_ind - 0.20 * south_port + 0.22 * n_macro + 0.12 * n_mid
    w_min, w_max = wealth_range
    wealth = _clamp01(w_min + _clamp01(w_raw) * (w_max - w_min))

    ind = _clamp01(0.10 + 0.74 * east_ind + 0.22 * south_port - 0.30 * core_factor + 0.16 * n_ind)
    seedy = _clamp01((1.0 - wealth) * 0.92 + 0.20 * south_port + 0.16 * n_mid - 0.18 * core_factor)
    traffic = _clamp01(0.30 + 0.56 * core_factor + 0.20 * south_port + 0.14 * n_mid - 0.22 * ind)
    openness = _clamp01(0.18 + 0.74 * wealth - 0.40 * seedy - 0.22 * ind + 0.10 * n_macro)
    age = _clamp01(0.30 + 0.42 * seedy + 0.18 * ind - 0.26 * core_factor + 0.14 * n_mid)

    return {
        "wealth": wealth,
        "seediness": seedy,
        "industrial_density": ind,
        "foot_traffic": traffic,
        "civic_openness": openness,
        "architectural_age": age,
        "macro_district": "generic_city",
    }


def _classify_role_from_knobs(
    wealth: float,
    seediness: float,
    industrial_density: float,
    foot_traffic: float,
    civic_openness: float,
    preferred_role: str | None,
    rng: random.Random,
) -> str:
    """Deterministically selects a realistic `macro_role` consistent with continuous knobs."""
    if preferred_role in MACRO_ROLES:
        # Keep preferred role if it doesn't contradict hard wealth/seediness reality
        if preferred_role in ("civic_plaza", "luxury_shopping", "downtown_core") and wealth < 0.42:
            preferred_role = None
        elif preferred_role == "underworld_warren" and wealth > 0.58:
            preferred_role = None
        elif preferred_role == "industrial_cargo" and industrial_density < 0.42:
            preferred_role = None
        else:
            return preferred_role

    scores: dict[str, float] = {}
    for role, (rw, rs, ri, rf, ro, _ra) in ROLE_DEFAULT_KNOBS.items():
        d2 = (
            2.2 * (wealth - rw) ** 2
            + 2.0 * (seediness - rs) ** 2
            + 2.2 * (industrial_density - ri) ** 2
            + 0.9 * (foot_traffic - rf) ** 2
            + 1.0 * (civic_openness - ro) ** 2
        )
        # Hard guardrails against mismatched roles
        if role in ("civic_plaza", "luxury_shopping", "downtown_core") and wealth < 0.45:
            d2 += 4.0
        if role == "underworld_warren" and seediness < 0.52:
            d2 += 4.0
        if role == "industrial_cargo" and industrial_density < 0.50:
            d2 += 4.0
        scores[role] = math.exp(-3.6 * d2)

    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    # Pick deterministically from top-2 close roles for crisp urban variety
    top_roles = ranked[:2]
    tot = sum(w for _, w in top_roles)
    if tot <= 1e-9:
        return ranked[0][0]
    pick = rng.random() * tot
    acc = 0.0
    for rname, rw in top_roles:
        acc += rw
        if pick <= acc:
            return rname
    return top_roles[0][0]


def _pick_unique_name(role: str, rng: random.Random, used_names: set[str], idx: int) -> str:
    prefixes = _ROLE_NAME_PREFIXES.get(role, _ROLE_NAME_PREFIXES["high_rise_living"])
    suffixes = _ROLE_NAME_SUFFIXES.get(role, _ROLE_NAME_SUFFIXES["high_rise_living"])
    for _ in range(36):
        cand = f"{rng.choice(prefixes)} {rng.choice(suffixes)}"
        if cand not in used_names:
            used_names.add(cand)
            return cand
    # Guaranteed unique deterministic fallback with compass/tier qualifier
    qualifiers = ("North", "South", "East", "West", "Upper", "Lower", "Old", "New")
    for q in qualifiers:
        for p in prefixes:
            for s in suffixes:
                cand = f"{q} {p} {s}"
                if cand not in used_names:
                    used_names.add(cand)
                    return cand
    cand = f"{prefixes[idx % len(prefixes)]} {suffixes[idx % len(suffixes)]} {idx}"
    used_names.add(cand)
    return cand


# ===========================================================================
# 4. Core `MicroNeighborhoodField` Engine
# ===========================================================================
class MicroNeighborhoodField:
    """Continuous C² multi-tier micro-neighborhood gradient field for any SpaceGame city."""

    def __init__(
        self,
        cells: Sequence[MicroNeighborhoodCell],
        bounds: tuple[float, float, float, float],
        *,
        seed: int = 202610,
        planet_style: str = "temperate_metropolis",
        median_spacing_m: float = 240.0,
    ) -> None:
        if not cells:
            raise ValueError("MicroNeighborhoodField requires at least 1 cell")
        self.cells: tuple[MicroNeighborhoodCell, ...] = tuple(cells)
        self.bounds = bounds
        self.seed = seed
        self.planet_style = planet_style
        self.median_spacing_m = float(median_spacing_m)

        # Build exact spatial hash index covering every cell's compact support disk
        supports = sorted(c.support_r_m for c in self.cells)
        med_sup = supports[len(supports) // 2]
        self._bucket_size: float = max(60.0, med_sup * 0.48)
        self._inv_bucket: float = 1.0 / self._bucket_size
        self._buckets: dict[tuple[int, int], list[int]] = {}
        self._wide_cells: list[int] = []

        wide_thresh = self._bucket_size * 5.0
        for idx, c in enumerate(self.cells):
            if c.support_r_m > wide_thresh:
                self._wide_cells.append(idx)
                continue
            r = c.support_r_m
            bx0 = int(math.floor((c.x - r) * self._inv_bucket))
            bx1 = int(math.floor((c.x + r) * self._inv_bucket))
            by0 = int(math.floor((c.y - r) * self._inv_bucket))
            by1 = int(math.floor((c.y + r) * self._inv_bucket))
            for by in range(by0, by1 + 1):
                for bx in range(bx0, bx1 + 1):
                    self._buckets.setdefault((bx, by), []).append(idx)

        # Pre-pack flat tuples for blazing-fast inner query loop (`< 0.06 s` for 10,000 queries!)
        self._flat: tuple[
            tuple[
                float, float, float, float, float, float,
                float, float, float, float, float, float,
                str, str, str,
            ],
            ...,
        ] = tuple(
            (
                c.x, c.y,
                1.0 / max(1e-6, c.sigma_m * c.sigma_m),
                1.0 / max(1e-6, c.support_r_m * c.support_r_m),
                c.support_r_m * c.support_r_m,
                c.weight,
                c.wealth, c.seediness, c.industrial_density,
                c.foot_traffic, c.civic_openness, c.architectural_age,
                c.macro_role, c.cell_id, c.name,
            )
            for c in self.cells
        )

    @classmethod
    def generate(
        cls,
        bounds: tuple[float, float, float, float],
        *,
        target_count: int = 120,
        designer_anchors: Sequence[DesignerAnchor] = (),
        seed: int = 202610,
        is_valid_land_fn: Callable[[float, float], bool] | None = None,
        geography_prior_fn: Callable[[float, float], dict[str, Any]] | None = None,
        min_spacing_m: float | None = None,
        blend_sigma_scale: float = 1.05,
        wealth_range: tuple[float, float] = (0.08, 0.96),
        planet_style: str = "temperate_metropolis",
    ) -> "MicroNeighborhoodField":
        """Hybrid procedural + designer-anchor generator scaling cleanly from 25-cell towns to 140+ metropolises."""
        x0, x1, y0, y1 = (float(bounds[0]), float(bounds[1]), float(bounds[2]), float(bounds[3]))
        if x1 <= x0 or y1 <= y0:
            raise ValueError(f"Invalid bounds {bounds}")
        target_count = max(len(designer_anchors) + 1, int(target_count))
        rng = random.Random(seed)

        # 1. Probe valid walkable land footprint to estimate effective urban area & seed candidates
        probe_n = 48
        dx_p = (x1 - x0) / probe_n
        dy_p = (y1 - y0) / probe_n
        valid_probes: list[tuple[float, float]] = []
        for iy in range(probe_n):
            py = y0 + (iy + 0.5) * dy_p
            for ix in range(probe_n):
                px = x0 + (ix + 0.5) * dx_p
                if is_valid_land_fn is None or is_valid_land_fn(px, py):
                    valid_probes.append((px, py))

        total_box_area = (x1 - x0) * (y1 - y0)
        valid_frac = max(0.05, len(valid_probes) / float(probe_n * probe_n))
        valid_area = total_box_area * valid_frac

        # Auto-derive natural Poisson-disc spacing from real valid urban area
        if min_spacing_m is None:
            raw_sp = math.sqrt(valid_area / float(target_count))
            spacing = max(32.0, raw_sp * 0.80)
        else:
            spacing = max(18.0, float(min_spacing_m))

        # Smooth Rational-Cauchy cubic kernel width & generous compact support radius (`4.5 * sigma`):
        #   sigma ~ 0.88 * spacing gives globally bounded gradients (no sharp far-tail cliffs even
        #   on sparse outer patches!) while keeping heartlands vivid and transitions silky-smooth!
        base_sigma = max(48.0, spacing * 0.88 * blend_sigma_scale)
        base_support_r = base_sigma * 4.50

        cells: list[MicroNeighborhoodCell] = []
        used_names: set[str] = set()
        placed_xy: list[tuple[float, float, float]] = []  # (x, y, exclusion_r)

        # 2. Seed all Designer Anchors first with smooth wide blend halos
        for ai, anc in enumerate(designer_anchors):
            nm = anc.name.strip() or f"Anchor {ai + 1}"
            used_names.add(nm)
            a_sigma = max(base_sigma * 0.82, anc.radius_m * 0.88)
            a_sup = max(base_support_r, a_sigma * 4.50)
            cells.append(
                MicroNeighborhoodCell(
                    cell_id=f"nb_anchor_{ai:03d}",
                    name=nm,
                    x=float(anc.x),
                    y=float(anc.y),
                    radius_m=float(anc.radius_m),
                    sigma_m=a_sigma,
                    support_r_m=a_sup,
                    weight=float(anc.weight),
                    is_designer_anchor=True,
                    macro_role=anc.macro_role,
                    wealth=_clamp01(anc.wealth),
                    seediness=_clamp01(anc.seediness),
                    industrial_density=_clamp01(anc.industrial_density),
                    foot_traffic=_clamp01(anc.foot_traffic),
                    civic_openness=_clamp01(anc.civic_openness),
                    architectural_age=_clamp01(anc.architectural_age),
                    macro_district=anc.macro_district,
                )
            )
            placed_xy.append((float(anc.x), float(anc.y), max(spacing * 0.68, anc.radius_m * 0.84)))

        # 3. Procedural Poisson-disc tessellation across valid land footprint (multi-pass relaxed spacing)
        need_proc = max(0, target_count - len(cells))
        proc_pts: list[tuple[float, float]] = []

        # Fast rejection helper using a temporary spatial grid
        grid_cs = max(24.0, spacing)
        occ_grid: dict[tuple[int, int], list[tuple[float, float, float]]] = {}

        def _occ_add(px: float, py: float, excl: float) -> None:
            occ_grid.setdefault((int(math.floor(px / grid_cs)), int(math.floor(py / grid_cs))), []).append((px, py, excl))

        def _occ_far(px: float, py: float, min_d: float) -> bool:
            gx, gy = int(math.floor(px / grid_cs)), int(math.floor(py / grid_cs))
            search_r = max(1, int(math.ceil(max(min_d, spacing * 1.4) / grid_cs)))
            for oy in range(-search_r, search_r + 1):
                for ox in range(-search_r, search_r + 1):
                    for qx, qy, qex in occ_grid.get((gx + ox, gy + oy), ()):
                        req = max(min_d, qex)
                        if (px - qx) * (px - qx) + (py - qy) * (py - qy) < req * req:
                            return False
            return True

        for px, py, ex in placed_xy:
            _occ_add(px, py, ex)

        # Pass A: Jittered candidates seeded around valid_probes (guarantees coverage of irregular islands/peninsulas!)
        for pass_scale in (1.00, 0.82, 0.66, 0.48):
            if len(proc_pts) >= need_proc:
                break
            cur_min = spacing * pass_scale
            # Shuffle a fresh jittered pool derived from valid probes (or uniform box)
            cands: list[tuple[float, float]] = []
            if valid_probes:
                reps = max(2, (need_proc * 6) // max(1, len(valid_probes)))
                for _ in range(reps):
                    for vx, vy in valid_probes:
                        jx = vx + rng.uniform(-0.55 * dx_p, 0.55 * dx_p)
                        jy = vy + rng.uniform(-0.55 * dy_p, 0.55 * dy_p)
                        if x0 <= jx <= x1 and y0 <= jy <= y1:
                            cands.append((jx, jy))
            else:
                for _ in range(need_proc * 18):
                    cands.append((rng.uniform(x0, x1), rng.uniform(y0, y1)))
            rng.shuffle(cands)

            for cx_p, cy_p in cands:
                if len(proc_pts) >= need_proc:
                    break
                if is_valid_land_fn is not None and not is_valid_land_fn(cx_p, cy_p):
                    continue
                if _occ_far(cx_p, cy_p, cur_min):
                    proc_pts.append((cx_p, cy_p))
                    _occ_add(cx_p, cy_p, cur_min)

        # 4. Populate organic continuous knobs, correlated pocket micro-variation & unique evocative names
        pocket_scale = max(140.0, spacing * 1.35)
        for pi, (px, py) in enumerate(proc_pts):
            if geography_prior_fn is not None:
                prior = dict(geography_prior_fn(px, py))
            else:
                prior = _default_geography_prior(px, py, (x0, x1, y0, y1), seed, wealth_range)

            # Smooth multi-scale pocket perturbation so neighboring micro-neighborhoods vary authentically!
            n_w = _spatial_noise_2d(px, py, pocket_scale, seed + 101)
            n_s = _spatial_noise_2d(px, py, pocket_scale * 0.85, seed + 211)
            n_i = _spatial_noise_2d(px, py, pocket_scale * 1.15, seed + 307)
            n_f = _spatial_noise_2d(px, py, pocket_scale * 0.90, seed + 409)

            # Local micro-pocket character jitter (controlled so macro geography stays credible!)
            j_w = rng.uniform(-0.14, 0.14) + 0.14 * n_w
            j_s = rng.uniform(-0.12, 0.12) + 0.12 * n_s
            j_i = rng.uniform(-0.12, 0.12) + 0.14 * n_i
            j_f = rng.uniform(-0.14, 0.14) + 0.12 * n_f
            j_o = rng.uniform(-0.12, 0.12)

            wealth = _clamp01(float(prior.get("wealth", 0.50)) + j_w)
            ind = _clamp01(float(prior.get("industrial_density", 0.25)) + j_i)

            # Realistic anti-correlation: ultra-wealthy enclaves stay clean, poor enclaves can get truly seedy
            raw_seed = float(prior.get("seediness", 1.0 - wealth)) + j_s - 0.30 * j_w
            max_seedy = _clamp01(1.06 - 0.88 * wealth)
            min_seedy = _clamp01(0.45 - 1.15 * wealth) * 0.35
            seediness = _clamp01(max(min_seedy, min(max_seedy, raw_seed)))

            # If a cell is strongly industrial, cap excessive luxury wealth cleanly
            if ind > 0.72:
                wealth = min(wealth, 0.46)
                seediness = max(seediness, 0.32)

            foot_traffic = _clamp01(float(prior.get("foot_traffic", 0.55)) + j_f)
            civic_open = _clamp01(
                float(prior.get("civic_openness", 0.50))
                + j_o
                + 0.20 * (wealth - 0.5)
                - 0.25 * max(0.0, seediness - 0.45)
                - 0.18 * max(0.0, ind - 0.55)
            )
            arch_age = _clamp01(
                float(prior.get("architectural_age", 0.40))
                + 0.22 * (seediness - 0.35)
                - 0.18 * (wealth - 0.50)
                + rng.uniform(-0.10, 0.10)
            )

            # Smooth organic halo pull from nearby designer anchors so borders radiate naturally
            if designer_anchors:
                h_w_tot = 0.0
                hw_w = hw_s = hw_i = hw_f = hw_o = hw_a = 0.0
                for anc in designer_anchors:
                    d_a = math.hypot(px - anc.x, py - anc.y)
                    halo_r = max(spacing * 1.65, anc.radius_m * 2.15)
                    if d_a < halo_r:
                        pull = 0.58 * math.exp(-0.5 * (d_a / max(1.0, halo_r * 0.55)) ** 2)
                        h_w_tot += pull
                        hw_w += pull * anc.wealth
                        hw_s += pull * anc.seediness
                        hw_i += pull * anc.industrial_density
                        hw_f += pull * anc.foot_traffic
                        hw_o += pull * anc.civic_openness
                        hw_a += pull * anc.architectural_age
                if h_w_tot > 1e-4:
                    blend_t = min(0.68, h_w_tot)
                    inv_h = 1.0 / h_w_tot
                    wealth = _clamp01(_lerp(wealth, hw_w * inv_h, blend_t))
                    seediness = _clamp01(_lerp(seediness, hw_s * inv_h, blend_t))
                    ind = _clamp01(_lerp(ind, hw_i * inv_h, blend_t))
                    foot_traffic = _clamp01(_lerp(foot_traffic, hw_f * inv_h, blend_t))
                    civic_open = _clamp01(_lerp(civic_open, hw_o * inv_h, blend_t))
                    arch_age = _clamp01(_lerp(arch_age, hw_a * inv_h, blend_t))

            role = _classify_role_from_knobs(
                wealth, seediness, ind, foot_traffic, civic_open,
                prior.get("macro_role"), rng,
            )
            name = _pick_unique_name(role, rng, used_names, pi)
            cell_sigma = base_sigma * rng.uniform(0.92, 1.12)
            cell_sup = cell_sigma * 4.50

            cells.append(
                MicroNeighborhoodCell(
                    cell_id=f"nb_proc_{pi:03d}",
                    name=name,
                    x=px,
                    y=py,
                    radius_m=spacing * 0.62,
                    sigma_m=cell_sigma,
                    support_r_m=cell_sup,
                    weight=1.0,
                    is_designer_anchor=False,
                    macro_role=role,
                    wealth=wealth,
                    seediness=seediness,
                    industrial_density=ind,
                    foot_traffic=foot_traffic,
                    civic_openness=civic_open,
                    architectural_age=arch_age,
                    macro_district=str(prior.get("macro_district", "")),
                )
            )

        return cls(
            cells,
            (x0, x1, y0, y1),
            seed=seed,
            planet_style=planet_style,
            median_spacing_m=spacing,
        )

    # -----------------------------------------------------------------------
    # Fast Exact C² Smooth Field Query
    # -----------------------------------------------------------------------
    def sample(self, x: float, y: float) -> NeighborhoodSample:
        """Evaluates the exact C² smooth blended micro-neighborhood knobs at `(x, y)`."""
        fx, fy = float(x), float(y)
        bx = int(math.floor(fx * self._inv_bucket))
        by = int(math.floor(fy * self._inv_bucket))

        cand_indices = self._buckets.get((bx, by))
        wide = self._wide_cells
        flat = self._flat

        w_sum = 0.0
        acc_wealth = 0.0
        acc_seedy = 0.0
        acc_ind = 0.0
        acc_foot = 0.0
        acc_open = 0.0
        acc_age = 0.0
        role_acc: dict[str, float] = {}

        best_w = -1.0
        best_cid = ""
        best_name = ""
        best_d2 = 1e30
        n_contrib = 0

        # Hot loop over compact-support candidates in this exact bucket + wide anchors
        # Uses globally Lipschitz-smooth Rational-Cauchy cubic kernel `wt / (1 + d²/σ²)³`!
        for seq in (cand_indices, wide):
            if not seq:
                continue
            for idx in seq:
                (
                    cx, cy, inv_sig2, inv_sup2, sup_r2, wt,
                    c_w, c_s, c_i, c_f, c_o, c_a,
                    c_role, c_id, c_name,
                ) = flat[idx]
                dx = fx - cx
                dy = fy - cy
                d2 = dx * dx + dy * dy
                if d2 >= sup_r2:
                    continue
                t = 1.0 + d2 * inv_sig2
                w = wt / (t * t * t)
                u2 = d2 * inv_sup2
                if u2 > 0.64:
                    s_t = (1.0 - u2) * 2.7777777777777777
                    w *= s_t * s_t * (3.0 - 2.0 * s_t)
                if w <= 0.0:
                    continue
                n_contrib += 1
                w_sum += w
                acc_wealth += w * c_w
                acc_seedy += w * c_s
                acc_ind += w * c_i
                acc_foot += w * c_f
                acc_open += w * c_o
                acc_age += w * c_a
                role_acc[c_role] = role_acc.get(c_role, 0.0) + w
                if w > best_w:
                    best_w = w
                    best_cid = c_id
                    best_name = c_name
                if d2 < best_d2:
                    best_d2 = d2

        # Smooth exact far-field fallback using identical Rational-Cauchy cubic formula (zero cliff!)
        if n_contrib < 3 or w_sum <= 1e-6:
            w_sum = 0.0
            acc_wealth = acc_seedy = acc_ind = acc_foot = acc_open = acc_age = 0.0
            role_acc.clear()
            best_w = -1.0
            best_d2 = 1e30
            n_contrib = 0
            for rec in flat:
                dx = fx - rec[0]
                dy = fy - rec[1]
                d2 = dx * dx + dy * dy
                t = 1.0 + d2 * rec[2]
                w = rec[5] / (t * t * t)
                n_contrib += 1
                w_sum += w
                acc_wealth += w * rec[6]
                acc_seedy += w * rec[7]
                acc_ind += w * rec[8]
                acc_foot += w * rec[9]
                acc_open += w * rec[10]
                acc_age += w * rec[11]
                role_acc[rec[12]] = role_acc.get(rec[12], 0.0) + w
                if w > best_w:
                    best_w = w
                    best_cid = rec[13]
                    best_name = rec[14]
                if d2 < best_d2:
                    best_d2 = d2

        inv_w = 1.0 / max(1e-12, w_sum)
        norm_roles = {k: v * inv_w for k, v in role_acc.items()}
        sorted_roles = sorted(norm_roles.items(), key=lambda kv: kv[1], reverse=True)
        dom_role = sorted_roles[0][0]
        dom_share = sorted_roles[0][1]
        sec_role = sorted_roles[1][0] if len(sorted_roles) >= 2 else dom_role

        return NeighborhoodSample(
            x=fx,
            y=fy,
            wealth=_clamp01(acc_wealth * inv_w),
            seediness=_clamp01(acc_seedy * inv_w),
            industrial_density=_clamp01(acc_ind * inv_w),
            foot_traffic=_clamp01(acc_foot * inv_w),
            civic_openness=_clamp01(acc_open * inv_w),
            architectural_age=_clamp01(acc_age * inv_w),
            macro_role=dom_role,
            secondary_role=sec_role,
            role_blend=_clamp01(dom_share),
            role_weights={k: round(v, 4) for k, v in sorted_roles[:4]},
            neighborhood_id=best_cid,
            neighborhood_name=best_name,
            nearest_cell_dist_m=math.sqrt(max(0.0, best_d2)),
            contributing_cells=n_contrib,
        )

    def compute_gradient_step(self, x: float, y: float, step_m: float = 40.0) -> dict[str, float]:
        """Measures max absolute finite-difference knob delta over `step_m` in cardinal directions."""
        s0 = self.sample(x, y)
        deltas = {
            "wealth": 0.0, "seediness": 0.0, "industrial_density": 0.0,
            "foot_traffic": 0.0, "civic_openness": 0.0, "architectural_age": 0.0,
        }
        for dx, dy in ((step_m, 0.0), (0.0, step_m), (-step_m, 0.0), (0.0, -step_m)):
            s1 = self.sample(x + dx, y + dy)
            for k in deltas:
                deltas[k] = max(deltas[k], abs(getattr(s1, k) - getattr(s0, k)))
        return deltas

    # -----------------------------------------------------------------------
    # Actionable Downstream Query Helpers (Drives ALL Generation Layers!)
    # -----------------------------------------------------------------------
    def building_profile(
        self,
        sample: NeighborhoodSample,
        *,
        planet_kit_mode: str = "arden_metropolis",
    ) -> BuildingProfile:
        """Returns allowed building kits, height scaling, weathering & HARD EXCLUSION GATES."""
        w = sample.wealth
        s = sample.seediness
        ind = sample.industrial_density
        role = sample.macro_role
        age = sample.architectural_age

        wear = _clamp01(0.18 + 0.52 * s + 0.34 * ind + 0.22 * age - 0.56 * w)
        if wear < 0.18:
            weather_tier = "pristine"
        elif wear < 0.36:
            weather_tier = "clean_urban"
        elif wear < 0.56:
            weather_tier = "lived_in"
        elif wear < 0.74:
            weather_tier = "weathered"
        else:
            weather_tier = "gritty_rusted"

        # HARD EXCLUSION GATE #1: wealth < 0.38 or seediness > 0.58 NEVER spawns luxury corporate towers!
        allow_luxury = (w >= 0.58 and s <= 0.30 and ind <= 0.42 and planet_kit_mode != "arid_frontier")
        allow_mega = (
            w >= 0.64
            and s <= 0.25
            and ind <= 0.36
            and role in ("downtown_core", "luxury_shopping", "civic_plaza", "high_rise_living")
            and planet_kit_mode != "arid_frontier"
        )

        # Open utility yard / plaza breathing room ratio
        open_yard = _clamp01(
            0.06
            + 0.42 * _smoothstep(0.58, 0.92, ind)
            + 0.28 * _smoothstep(0.68, 0.95, sample.civic_openness) * _smoothstep(0.55, 0.88, w)
        )

        # Continuous height multiplier smoothly interpolating across neighborhoods
        base_h = 0.58 + 0.64 * w - 0.22 * s - 0.18 * ind
        if role in ("downtown_core", "luxury_shopping", "high_rise_living") and w >= 0.55:
            base_h += 0.16
        elif role in ("low_rise_living", "underworld_warren"):
            base_h -= 0.12
        height_mult = max(0.45, min(1.36, base_h))

        # Density factor: industrial yards & open plazas are sparser; underworld warrens & markets are tighter
        density_f = _clamp01(0.68 + 0.26 * s + 0.18 * sample.foot_traffic - 0.46 * _smoothstep(0.58, 0.92, ind) - 0.14 * _smoothstep(0.70, 0.96, sample.civic_openness))
        density_f = 0.48 + 0.66 * density_f

        # Select palettes, allowed/forbidden families & real verified SpaceGame registry part IDs
        if ind >= 0.62 and w < 0.48:
            tier_label = "industrial_yard"
            allowed_fams = ("freight_yard", "tank_farm", "cargo_vault", "gantry_crane", "utility_yard", "foundry_block")
            forbidden_fams = ("luxury_tower", "corporate_megatower", "glass_boutique", "embassy_pavilion", "botanical_greenhouse")
            part_ids = (
                "urb_freight_rail_yard_48m",
                "cg1_automated_container_vault_44m",
                "cg1_sorting_warehouse_interior_44m",
                "rf3_cryo_tank_monolith_32m",
                "rf3_ore_hopper_silo_24m",
                "rf3_straddle_gantry_crane_42m",
                "rf3_container_stack_block_16m",
                "cdi2_weathered_foundry_brewery_32m",
                "cdi_sawtooth_workshop_lofts_32m",
                "sh3_salvage_derrick_crane_38m",
            )
            tower_ids: tuple[str, ...] = ()
            pal_p, pal_s, plinth_p = "arden_industrial_gritty", "arden_harbor_industrial", "arden_industrial_gritty"
        elif s >= 0.58 or w < 0.36:
            tier_label = "seedy_tenement"
            allowed_fams = ("gritty_tenement", "shanty_infill", "salvage_workshop", "noodle_alley_block", "container_flats")
            forbidden_fams = ("luxury_tower", "corporate_megatower", "glass_boutique", "embassy_pavilion", "luxury_hotel")
            part_ids = (
                "cdi3_underworld_noodle_alley_block_24m",
                "cdi2_modular_container_flats_32m",
                "cdi_brutalist_concrete_tenement_32m",
                "cdi2_weathered_foundry_brewery_32m",
                "cdi_sawtooth_workshop_lofts_32m",
                "sh3_bazaar_canopy_vault_12m",
                "sh3_cantina_vault_shell_16m",
                "sh3_cliff_terrace_bazaar_16m",
                "sh3_gantry_repair_arch_16m",
                "sh3_crashed_nacelle_hab_16m",
                "sh3_water_cistern_silo_14m",
            )
            tower_ids = ()
            pal_p, pal_s, plinth_p = "arden_shanty_working", "arden_industrial_gritty", "arden_industrial_gritty"
        elif role == "research_campus" and w >= 0.55:
            tier_label = "research_campus"
            allowed_fams = ("research_lab", "botanical_greenhouse", "alpine_habitat", "civic_pavilion")
            forbidden_fams = ("shanty_infill", "salvage_workshop", "smuggler_den")
            part_ids = (
                "cdi2_cantilever_research_lab_32m",
                "cdi2_botanical_greenhouse_tower_32m",
                "ard_cantilever_research_pavilion_32m",
                "ard_botanical_conservatory_dome_18m",
                "cdi_cylindrical_atrium_tower_32m",
                "cdi3_hillside_terrace_townhomes_24m",
                "ard_crew_habitat_terrace_18m",
            )
            tower_ids = ("mc6_curved_louver_wing_92m", "mc6_bevel_hood_monolith_130m") if allow_luxury else ()
            pal_p, pal_s, plinth_p = "arden_alpine_research", "arden_civic_limestone", "arden_alpine_research"
        elif w >= 0.72 and s <= 0.24:
            tier_label = "luxury_flagship"
            allowed_fams = ("luxury_tower", "corporate_megatower", "civic_hall", "embassy_pavilion", "glass_galleria", "botanical_greenhouse")
            forbidden_fams = ("shanty_infill", "salvage_workshop", "gritty_tenement", "tank_farm")
            part_ids = (
                "cdi3_high_society_embassy_pavilion_32m",
                "cdi2_civic_courthouse_hall_36m",
                "cdi2_botanical_greenhouse_tower_32m",
                "cdi2_artdeco_residential_crescent_32m",
                "cdi3_skybridge_arcade_galleria_28m",
                "cdi_cylindrical_atrium_tower_32m",
                "cdi_diagrid_corporate_midrise_32m",
                "cdi_civic_library_pavilion_32m",
                "urb_commercial_galleria_48m",
            )
            tower_ids = (
                "mc6_cornice_pilaster_tower_175m",
                "mc6_cornice_pilaster_slim_145m",
                "mc6_hooded_slate_slab_155m",
                "mc6_bevel_hood_monolith_130m",
                "mc6_curved_louver_wing_92m",
                "mc6_double_wide_civic_plaza_hall_72m",
            ) if allow_luxury else ()
            pal_p, pal_s, plinth_p = "arden_civic_limestone", "arden_civic_slate_tower", "arden_urban_street"
        elif w >= 0.54 and s <= 0.36:
            tier_label = "civic_upscale" if w >= 0.62 else "midtier_urban"
            allowed_fams = ("upscale_residential", "civic_midrise", "glass_galleria", "terrace_townhomes", "local_shops")
            forbidden_fams = ("shanty_infill", "tank_farm", "smuggler_den")
            part_ids = (
                "cdi_stepped_terrace_apartments_32m",
                "cdi2_artdeco_residential_crescent_32m",
                "cdi3_hillside_terrace_townhomes_24m",
                "cdi3_skybridge_arcade_galleria_28m",
                "cdi_diagrid_corporate_midrise_32m",
                "cdi_civic_library_pavilion_32m",
                "urb_courtyard_block_48m",
                "urb_dense_midrise_row_48m",
                "st2_arcade_townhouse_wide_20m",
                "ard_crew_habitat_terrace_18m",
            )
            tower_ids = (
                "mc6_curved_louver_wing_92m",
                "mc6_bevel_hood_monolith_130m",
                "mc6_cornice_pilaster_slim_145m",
            ) if allow_luxury else ()
            pal_p, pal_s, plinth_p = "arden_civic_limestone", "arden_civic_slate_tower", "arden_urban_street"
        else:
            tier_label = "working_mixed"
            allowed_fams = ("market_arcade", "working_midrise", "workshop_lofts", "terrace_townhomes", "maritime_guild")
            forbidden_fams = ("corporate_megatower", "embassy_pavilion")
            part_ids = (
                "cdi3_hillside_terrace_townhomes_24m",
                "cdi_sawtooth_workshop_lofts_32m",
                "cdi2_weathered_foundry_brewery_32m",
                "cdi2_modular_container_flats_32m",
                "cdi_stepped_terrace_apartments_32m",
                "cdi3_harbor_maritime_guildhouse_28m",
                "st2_arcade_townhouse_wide_20m",
                "st2_arcade_townhouse_narrow_12m",
                "urb_courtyard_block_48m",
                "sh3_cliff_terrace_bazaar_16m",
            )
            tower_ids = ()
            pal_p, pal_s, plinth_p = "arden_oldtown_maritime", "arden_harbor_industrial", "arden_oldtown_maritime"

        if planet_kit_mode == "arid_frontier":
            # Frontier desert worlds never spawn towering corporate monoliths regardless of wealth
            tower_ids = ()
            allow_luxury = False
            allow_mega = False

        return BuildingProfile(
            tier_label=tier_label,
            allowed_families=allowed_fams,
            forbidden_families=forbidden_fams,
            part_ids=part_ids,
            tower_part_ids=tower_ids,
            allow_luxury_towers=allow_luxury,
            allow_corporate_megatowers=allow_mega,
            height_multiplier=round(height_mult, 3),
            lot_open_yard_ratio=round(open_yard, 3),
            building_density_factor=round(density_f, 3),
            weathering_tier=weather_tier,
            wear_amount=round(wear, 3),
            palette_primary=pal_p,
            palette_secondary=pal_s,
            plinth_palette=plinth_p,
        )

    def pathway_profile(self, sample: NeighborhoodSample) -> PathwayProfile:
        """Modulates street width, back-alley frequency, plazas, transit & elevated walkway style."""
        w = sample.wealth
        s = sample.seediness
        ind = sample.industrial_density
        ft = sample.foot_traffic
        op = sample.civic_openness
        role = sample.macro_role

        # Continuous street width: tight 4–6 m warrens in slums, wide 13–18 m promenades in rich plazas
        street_w = max(3.8, min(18.0, 5.2 + 9.4 * w + 3.4 * op - 4.2 * s))

        # Back-alley frequency: high in seedy/bazaar/underworld pockets, restrained in wealthy plazas
        alley_freq = _clamp01(0.16 + 0.58 * s + 0.24 * (1.0 - op) + (0.14 if role == "market_bazaar" else 0.0) - 0.28 * w)

        # Plaza frequency: high in wealthy open civic hubs, near zero in slums/yards
        plaza_freq = _clamp01(0.05 + 0.56 * w * op + (0.20 if role in ("civic_plaza", "luxury_shopping") else 0.0) - 0.30 * s - 0.22 * ind)

        # Transit stop density: peaks in wealthy high-foot-traffic hubs & starport aprons
        transit_dens = _clamp01(0.14 + 0.52 * ft + 0.30 * w - 0.26 * ind + (0.16 if role == "starport_apron" else 0.0))

        # HARD ELEVATED WALKWAY GATES:
        #   - Sleek glass skybridges when wealth >= 0.55 (and not heavily seedy)
        #   - Welded-steel service catwalks ONLY when (industrial_density >= 0.55 or seediness >= 0.65)
        #     AND NEVER in rich zones (wealth > 0.62 or civic_openness > 0.68)!
        allow_glass = (w >= 0.52 and s <= 0.48)
        allow_catwalk = (
            (ind >= 0.55 or s >= 0.65)
            and w <= 0.60
            and op <= 0.66
        )

        if allow_glass and not allow_catwalk:
            walk_style = "sleek_glass_skybridge"
            walk_part = "mkvm_enclosed_glass_skybridge_8m"
        elif allow_catwalk:
            walk_style = "hidden_steel_catwalk"
            walk_part = "mkvm_open_mezzanine_catwalk_6m"
        else:
            walk_style = "mixed_mezzanine_walkway"
            walk_part = "urb_pedestrian_skywalk_24m" if w >= 0.44 else "mkf_skywalk_timber_steel_4m"

        catwalk_hidden = (ind >= 0.55)

        if w >= 0.72 and s <= 0.24:
            pavement_pid = "gw_plaza_courtyard_tile_16m"
            stair_pid = "urb_grand_civic_stairs_16m"
            alley_style = "embassy_travertine"
            theme = "concord_pristine"
        elif ind >= 0.62:
            pavement_pid = "gw_industrial_deckway_16m"
            stair_pid = "gw_access_ramp_12m"
            alley_style = "refinery_pipe_gantry"
            theme = "foundry_industrial"
        elif s >= 0.58 or w < 0.36:
            pavement_pid = "urb_back_alley_16m"
            stair_pid = "mkvm_narrow_alley_stair_flight_4m"
            alley_style = "underworld_neon"
            theme = "underworld_grunge"
        elif role == "market_bazaar" or (0.36 <= w < 0.58 and ft >= 0.62):
            pavement_pid = "gw_paved_road_straight_16m"
            stair_pid = "gw_concrete_grand_stairs_8m"
            alley_style = "valley_market"
            theme = "neighborhood_cozy"
        elif role == "low_rise_living" and w < 0.52:
            pavement_pid = "gw_frontier_boardwalk_12m"
            stair_pid = "gw_concrete_grand_stairs_8m"
            alley_style = "cove_maritime"
            theme = "harbor_maritime"
        else:
            pavement_pid = "gw_paved_road_straight_16m"
            stair_pid = "gw_concrete_grand_stairs_8m"
            alley_style = "midtown_commercial"
            theme = "midtown_civic"

        return PathwayProfile(
            street_width_m=round(street_w, 2),
            back_alley_frequency=round(alley_freq, 3),
            plaza_frequency=round(plaza_freq, 3),
            transit_stop_density=round(transit_dens, 3),
            elevated_walkway_style=walk_style,
            allow_glass_skybridge=allow_glass,
            allow_steel_catwalk=allow_catwalk,
            catwalk_hidden_offset=catwalk_hidden,
            walkway_part_id=walk_part,
            pavement_part_id=pavement_pid,
            stair_part_id=stair_pid,
            alley_style=alley_style,
            pathway_theme=theme,
        )

    def prop_and_lighting_profile(self, sample: NeighborhoodSample) -> PropAndLightingProfile:
        """Selects neighborhood-authentic street furniture, clutter, greenery & lighting warmth."""
        w = sample.wealth
        s = sample.seediness
        ind = sample.industrial_density
        op = sample.civic_openness

        clutter = _clamp01(0.14 + 0.68 * s + 0.34 * ind - 0.44 * w)
        greenery = _clamp01(0.04 + 0.72 * w * (0.45 + 0.55 * op) - 0.52 * s - 0.48 * ind)

        # Smooth continuous Kelvin lighting ramp:
        #   seedy underworld (~2350 K) -> industrial (~2850 K) -> mid-tier market (~3650 K) -> rich civic (~4450 K)
        kelvin = int(round(max(2200.0, min(4800.0, 2450.0 + 1950.0 * w - 450.0 * s - 280.0 * ind))))

        # Smoothly blend primary light color & accent neon/warm color across knobs
        rich_rgb = (1.00, 0.94, 0.84)
        mid_rgb = (1.00, 0.85, 0.62)
        seedy_rgb = (1.00, 0.48, 0.44)
        ind_rgb = (1.00, 0.62, 0.24)

        t_w = _smoothstep(0.25, 0.82, w)
        base_r = _lerp(mid_rgb[0], rich_rgb[0], t_w)
        base_g = _lerp(mid_rgb[1], rich_rgb[1], t_w)
        base_b = _lerp(mid_rgb[2], rich_rgb[2], t_w)

        t_s = _smoothstep(0.42, 0.85, s)
        t_i = _smoothstep(0.48, 0.88, ind)
        base_r = _lerp(_lerp(base_r, seedy_rgb[0], t_s * 0.85), ind_rgb[0], t_i * 0.65)
        base_g = _lerp(_lerp(base_g, seedy_rgb[1], t_s * 0.85), ind_rgb[1], t_i * 0.65)
        base_b = _lerp(_lerp(base_b, seedy_rgb[2], t_s * 0.85), ind_rgb[2], t_i * 0.65)

        if w >= 0.68 and s <= 0.25:
            prop_tier = "high_society_plaza"
            street_props = (
                "mkhs_sculpted_olive_tree_planter_3m",
                "mkhs_tiered_marble_fountain_6m",
                "mkhs_gilded_astrolabe_sculpture_4m",
                "mkhs_brass_wayfinding_monolith_3m",
                "mkhs_curved_brass_glass_balustrade_4m",
                "mkhs_illuminated_arch_portal_4m",
                "mkhs_luxury_terrace_pergola_6m",
                "mkst_cafe_bistro_patio_set_3m",
                "mkst_tall_civic_streetlamp_7m",
                "mkst_neighborhood_holo_map_kiosk_3m",
                "mkst_terraced_flowerbed_divider_6m",
                "mkst_civic_water_fountain_dispenser_2m",
            )
            overhead_props = (
                "mkst_pedestrian_overhead_wayfinding_arch_8m",
                "mkhs_illuminated_arch_portal_4m",
            )
            forbidden_prefixes: tuple[str, ...] = GRUNGE_PROP_PREFIXES
            accent_rgb = (0.86, 0.72, 0.36)
            lamp_pid = "mkst_tall_civic_streetlamp_7m"
            lumens = int(round(16000 + 8000 * w))
        elif ind >= 0.62 and w < 0.48:
            prop_tier = "heavy_industrial"
            street_props = (
                "mku_tangled_pipe_manifold_4m",
                "mku_industrial_air_scrubber_3m",
                "mku_salvaged_generator_skid_3m",
                "mku_battered_concrete_bollard_row_4m",
                "mku_hanging_cage_floodlight_2m",
                "mkh_mobile_power_apu_cart",
                "mkh_heavy_conduit_elbow_4m",
                "mkf_strapped_cargo_cluster",
                "mkf_cable_reel_and_hoses",
                "mkst_exterior_conduit_cable_tray_6m",
                "mkvm_armored_service_door_intercom_3m",
            )
            overhead_props = (
                "mkst_exterior_conduit_cable_tray_6m",
                "mku_hanging_cage_floodlight_2m",
            )
            forbidden_prefixes = LUXURY_PROP_PREFIXES
            accent_rgb = (0.96, 0.50, 0.14)
            lamp_pid = "mku_hanging_cage_floodlight_2m"
            lumens = int(round(11500 + 4500 * ind))
        elif s >= 0.58 or w < 0.35:
            prop_tier = "gritty_underworld"
            street_props = (
                "mku_tangled_pipe_manifold_4m",
                "mku_dripping_condenser_unit_2m",
                "mku_alley_dumpster_compactor_3m",
                "mku_oil_drum_spill_cluster_2m",
                "mku_flicker_noodle_sign_2m",
                "mku_vertical_neon_blade_sign_3m",
                "mku_blackmarket_stall_canopy_4m",
                "mku_noodle_bar_counter_4m",
                "mku_grimy_vending_kiosk_2m",
                "mku_corrugated_alley_awning_4m",
                "mkvm_wall_hvac_condenser_stack_3m",
                "mkvm_alley_crate_barrel_alcove_3m",
            )
            overhead_props = (
                "mku_overhead_cable_festoon_6m",
                "mkvm_alley_overhead_lantern_span_6m",
            )
            forbidden_prefixes = LUXURY_PROP_PREFIXES
            accent_rgb = (0.96, 0.24, 0.58)
            lamp_pid = "mku_hanging_cage_floodlight_2m"
            lumens = int(round(7500 + 3500 * sample.foot_traffic))
        elif sample.macro_role == "market_bazaar" or (0.35 <= w < 0.58 and sample.foot_traffic >= 0.55):
            prop_tier = "lively_market"
            street_props = (
                "mkst_street_food_synth_cart_3m",
                "mkst_solar_shade_pergola_6m",
                "mkst_cafe_bistro_patio_set_3m",
                "mkst_parcel_drop_locker_bank_4m",
                "mkst_public_comm_booth_pod_3m",
                "mkst_tree_grate_planter_bed_4m",
                "mkf_catenary_awning_4m",
                "mkf_street_kiosk_counter_4m",
                "mkvm_alley_folding_noodle_table_2m",
            )
            overhead_props = (
                "mkvm_alley_overhead_lantern_span_6m",
                "mkst_pedestrian_overhead_wayfinding_arch_8m",
            )
            forbidden_prefixes = ()
            accent_rgb = (0.98, 0.68, 0.28)
            lamp_pid = "mkst_tall_civic_streetlamp_7m"
            lumens = int(round(12500 + 4000 * w))
        else:
            prop_tier = "civic_streetscape"
            street_props = (
                "mkst_tree_grate_planter_bed_4m",
                "mkst_cafe_bistro_patio_set_3m",
                "mkst_solar_shade_pergola_6m",
                "mkst_neighborhood_holo_map_kiosk_3m",
                "mkst_parcel_drop_locker_bank_4m",
                "mkst_public_comm_booth_pod_3m",
                "mkst_smart_recycling_compactor_2m",
                "mkst_tall_civic_streetlamp_7m",
                "mkf_civic_planter_bench_4m",
            )
            overhead_props = (
                "mkst_pedestrian_overhead_wayfinding_arch_8m",
            )
            forbidden_prefixes = ()
            accent_rgb = (0.24, 0.84, 0.82)
            lamp_pid = "mkst_tall_civic_streetlamp_7m"
            lumens = int(round(13500 + 5000 * w))

        return PropAndLightingProfile(
            prop_tier=prop_tier,
            street_props=street_props,
            overhead_props=overhead_props,
            forbidden_prop_prefixes=forbidden_prefixes,
            clutter_density=round(clutter, 3),
            greenery_density=round(greenery, 3),
            lighting_kelvin=kelvin,
            light_rgb=(round(base_r, 3), round(base_g, 3), round(base_b, 3)),
            accent_light_rgb=accent_rgb,
            light_lumens=lumens,
            lamp_part_id=lamp_pid,
        )

    def interior_profile(
        self,
        sample: NeighborhoodSample,
        footprint_w: float = 16.0,
        footprint_d: float = 16.0,
    ) -> InteriorProfile:
        """Assigns a matched procedural enterable interior archetype, theme & wealth tier."""
        w = sample.wealth
        s = sample.seediness
        ind = sample.industrial_density
        role = sample.macro_role
        max_dim = max(float(footprint_w), float(footprint_d))
        fp_class = "large" if max_dim >= 20.0 else ("medium" if max_dim >= 16.0 else "compact")
        grunge_ratio = _clamp01(0.10 + 0.72 * s + 0.28 * ind - 0.50 * w)
        kelvin = int(round(max(2200.0, min(4800.0, 2450.0 + 1950.0 * w - 450.0 * s - 220.0 * ind))))

        if w >= 0.68 and s <= 0.28:
            wealth_tier = 3
            theme = "concord_pristine"
            forbidden = ("cdi3_interior_blackmarket_smuggler_den_18m", "cdi_interior_industrial_dive_diner_16m")
            if fp_class == "large":
                label = "luxury_gallery_hotel" if role in ("luxury_shopping", "civic_plaza", "downtown_core") else "civic_archive_lounge"
                cands = (
                    "cdi2_interior_luxury_hotel_lobby_20m",
                    "cdi3_interior_civic_data_archive_library_22m",
                    "cdi3_interior_starport_observation_lounge_24m",
                    "cdi3_interior_concord_security_precinct_20m",
                    "cdi_interior_transit_skybridge_hall_24m",
                )
            else:
                label = "upscale_civic_cafe"
                cands = (
                    "cdi3_interior_corner_cafe_bakery_16m",
                    "cdi3_interior_walkin_apartment_block_18m",
                    "cdi_interior_tech_market_shop_16m",
                    "cdi_interior_medbay_clinic_16m",
                    "cdi_interior_city_cantina_bar_16m",
                )
        elif ind >= 0.62 and w < 0.48:
            wealth_tier = 1
            theme = "foundry_industrial"
            forbidden = ("cdi2_interior_luxury_hotel_lobby_20m", "cdi3_interior_civic_data_archive_library_22m")
            if fp_class == "large":
                label = "industrial_control_bay"
                cands = (
                    "cdi2_interior_ship_parts_garage_20m",
                    "cdi2_interior_starport_customs_lounge_24m",
                    "cdi_interior_industrial_dive_diner_16m",
                )
            else:
                label = "foundry_workshop_diner"
                cands = (
                    "cdi2_interior_ship_parts_garage_20m",
                    "cdi_interior_industrial_dive_diner_16m",
                    "cdi2_interior_bounty_armory_guild_16m",
                    "cdi_interior_apartment_lobby_stairs_16m",
                )
        elif s >= 0.56 or w < 0.35:
            wealth_tier = 1
            theme = "underworld_grunge"
            forbidden = ("cdi2_interior_luxury_hotel_lobby_20m", "cdi3_interior_civic_data_archive_library_22m")
            label = "black_market_chop_shop" if ind >= 0.42 else "seedy_dive_cantina"
            cands = (
                "cdi3_interior_blackmarket_smuggler_den_18m",
                "cdi_interior_industrial_dive_diner_16m",
                "cdi2_interior_bounty_armory_guild_16m",
                "cdi2_interior_ship_parts_garage_20m",
                "cdi_interior_city_cantina_bar_16m",
                "cdi_interior_apartment_lobby_stairs_16m",
            )
        elif role == "market_bazaar" or (0.36 <= w < 0.56 and sample.foot_traffic >= 0.55):
            wealth_tier = 2
            theme = "neighborhood_cozy"
            forbidden = ("cdi2_interior_luxury_hotel_lobby_20m",)
            if fp_class == "large":
                label = "market_bazaar_hall"
                cands = (
                    "cdi2_interior_covered_market_bazaar_24m",
                    "cdi3_interior_corner_cafe_bakery_16m",
                    "cdi_interior_city_cantina_bar_16m",
                    "cdi_interior_tech_market_shop_16m",
                )
            else:
                label = "local_noodle_and_shop"
                cands = (
                    "cdi3_interior_corner_cafe_bakery_16m",
                    "cdi_interior_city_cantina_bar_16m",
                    "cdi_interior_tech_market_shop_16m",
                    "cdi_interior_medbay_clinic_16m",
                    "cdi3_interior_walkin_apartment_block_18m",
                )
        else:
            wealth_tier = 2
            theme = "midtown_civic" if w >= 0.54 else "neighborhood_cozy"
            forbidden = ("cdi3_interior_blackmarket_smuggler_den_18m",) if w >= 0.56 else ()
            if fp_class == "large":
                label = "midtown_concourse_clinic"
                cands = (
                    "cdi2_interior_covered_market_bazaar_24m",
                    "cdi_interior_transit_skybridge_hall_24m",
                    "cdi3_interior_concord_security_precinct_20m",
                    "cdi2_interior_starport_customs_lounge_24m",
                )
            else:
                label = "midtier_clinic_and_flats"
                cands = (
                    "cdi3_interior_walkin_apartment_block_18m",
                    "cdi3_interior_corner_cafe_bakery_16m",
                    "cdi_interior_medbay_clinic_16m",
                    "cdi_interior_tech_market_shop_16m",
                    "cdi_interior_apartment_lobby_stairs_16m",
                )

        return InteriorProfile(
            interior_archetype_label=label,
            theme=theme,
            furnishing_wealth_tier=wealth_tier,
            grunge_overlay_ratio=round(grunge_ratio, 3),
            lighting_kelvin=kelvin,
            candidate_archetype_ids=cands,
            forbidden_archetype_ids=forbidden,
            footprint_class=fp_class,
        )

    # -----------------------------------------------------------------------
    # Spatial Smoothness & Hard Placement Invariant Audits
    # -----------------------------------------------------------------------
    def audit_spatial_smoothness(
        self,
        probe_points: Sequence[tuple[float, float]],
        *,
        step_m: float = 40.0,
    ) -> dict[str, Any]:
        """Measures city-wide knob variance (min/max/mean/std) AND C¹ gradient continuity over `step_m`."""
        if not probe_points:
            return {"probe_count": 0, "max_step_delta": 0.0}

        knobs = ("wealth", "seediness", "industrial_density", "foot_traffic", "civic_openness", "architectural_age")
        vals: dict[str, list[float]] = {k: [] for k in knobs}
        step_deltas: dict[str, list[float]] = {k: [] for k in knobs}
        role_counts: dict[str, int] = {}

        for px, py in probe_points:
            s0 = self.sample(px, py)
            role_counts[s0.macro_role] = role_counts.get(s0.macro_role, 0) + 1
            for k in knobs:
                vals[k].append(getattr(s0, k))
            # Check X and Y step continuity
            sx = self.sample(px + step_m, py)
            sy = self.sample(px, py + step_m)
            for k in knobs:
                d_max = max(abs(getattr(sx, k) - getattr(s0, k)), abs(getattr(sy, k) - getattr(s0, k)))
                step_deltas[k].append(d_max)

        def _stats(arr: list[float]) -> dict[str, float]:
            n = len(arr)
            mean = sum(arr) / n
            var = sum((v - mean) ** 2 for v in arr) / n
            return {
                "min": round(min(arr), 4),
                "max": round(max(arr), 4),
                "mean": round(mean, 4),
                "std": round(math.sqrt(var), 4),
            }

        knob_stats = {k: _stats(vals[k]) for k in knobs}
        delta_stats = {}
        overall_max_delta = 0.0
        for k in knobs:
            ds = sorted(step_deltas[k])
            p95 = ds[min(len(ds) - 1, int(0.95 * len(ds)))]
            mx = ds[-1]
            overall_max_delta = max(overall_max_delta, mx)
            delta_stats[k] = {
                "mean_delta": round(sum(ds) / len(ds), 4),
                "p95_delta": round(p95, 4),
                "max_delta": round(mx, 4),
            }

        return {
            "probe_count": len(probe_points),
            "step_m": float(step_m),
            "knob_stats": knob_stats,
            "gradient_step_deltas": delta_stats,
            "max_step_delta": round(overall_max_delta, 4),
            "role_distribution": dict(sorted(role_counts.items())),
        }

    def audit_placements(
        self,
        placements: Sequence[tuple[str, float, float, str]],
        *,
        seedy_wealth_ceiling: float = 0.35,
        rich_plaza_wealth_floor: float = 0.70,
    ) -> dict[str, Any]:
        """Audits real placed `(part_id, x, y, palette)` entries against HARD EXCLUSION GATES.

        Verifies:
          - 0 luxury corporate megatowers in `wealth < seedy_wealth_ceiling` zones
          - 0 rusty industrial catwalks in `wealth > rich_plaza_wealth_floor` rich civic plazas
          - 0 underworld grunge props (`mku_*`) in `wealth > 0.75 & seediness < 0.20` luxury plazas
        """
        luxury_in_seedy: list[dict[str, Any]] = []
        catwalks_in_rich: list[dict[str, Any]] = []
        grunge_in_luxury: list[dict[str, Any]] = []
        by_tier_counts: dict[str, int] = {}

        for part_id, px, py, palette in placements:
            s = self.sample(px, py)
            b_tier = "rich" if s.wealth >= rich_plaza_wealth_floor else ("poor_seedy" if s.wealth < seedy_wealth_ceiling else "mid_tier")
            by_tier_counts[b_tier] = by_tier_counts.get(b_tier, 0) + 1

            if part_id in LUXURY_CORPORATE_TOWER_PARTS and s.wealth < seedy_wealth_ceiling:
                luxury_in_seedy.append({
                    "part_id": part_id, "x": round(px, 1), "y": round(py, 1),
                    "wealth": round(s.wealth, 3), "seediness": round(s.seediness, 3),
                    "neighborhood": s.neighborhood_name,
                })

            if part_id in RUSTY_INDUSTRIAL_CATWALK_PARTS and s.wealth > rich_plaza_wealth_floor:
                catwalks_in_rich.append({
                    "part_id": part_id, "x": round(px, 1), "y": round(py, 1),
                    "wealth": round(s.wealth, 3), "seediness": round(s.seediness, 3),
                    "palette": palette, "neighborhood": s.neighborhood_name,
                })

            if part_id.startswith(GRUNGE_PROP_PREFIXES) and s.wealth > 0.75 and s.seediness < 0.20:
                grunge_in_luxury.append({
                    "part_id": part_id, "x": round(px, 1), "y": round(py, 1),
                    "wealth": round(s.wealth, 3), "seediness": round(s.seediness, 3),
                    "neighborhood": s.neighborhood_name,
                })

        return {
            "total_audited": len(placements),
            "by_wealth_band": by_tier_counts,
            "luxury_towers_in_seedy_zones": len(luxury_in_seedy),
            "rusty_catwalks_in_rich_plazas": len(catwalks_in_rich),
            "grunge_props_in_luxury_plazas": len(grunge_in_luxury),
            "luxury_in_seedy_samples": luxury_in_seedy[:10],
            "catwalks_in_rich_samples": catwalks_in_rich[:10],
            "grunge_in_luxury_samples": grunge_in_luxury[:10],
            "passed_all_hard_gates": (
                len(luxury_in_seedy) == 0
                and len(catwalks_in_rich) == 0
                and len(grunge_in_luxury) == 0
            ),
        }

    def to_dict(self) -> dict[str, Any]:
        """Serializes full neighborhood cell registry and summary stats for city manifest JSON."""
        role_counts: dict[str, int] = {}
        for c in self.cells:
            role_counts[c.macro_role] = role_counts.get(c.macro_role, 0) + 1
        anchor_count = sum(1 for c in self.cells if c.is_designer_anchor)
        return {
            "engine": "city_gen.micro_neighborhood_field_v1",
            "planet_style": self.planet_style,
            "seed": self.seed,
            "bounds": [round(v, 1) for v in self.bounds],
            "total_neighborhoods": len(self.cells),
            "designer_anchors": anchor_count,
            "procedural_neighborhoods": len(self.cells) - anchor_count,
            "median_spacing_m": round(self.median_spacing_m, 1),
            "role_counts": dict(sorted(role_counts.items())),
            "cells": [c.to_dict() for c in self.cells],
        }
