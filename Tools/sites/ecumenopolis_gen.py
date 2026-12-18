#!/usr/bin/env python3
"""SpaceGame Ecumenopolis ("CORUSCANT") Deterministic Planet-Wide Procedural Generator (Phase 2).

Accepts ANY spherical coordinate `(face, u, v)` or `(lat, lon)` on an `R = 637.1 km`
city-planet (`APlanetActor` cubemap quadtree, `PlanetCubeSphere` tan()-warped basis)
and deterministically synthesizes in < 5 ms:

  1. Continuous 3D-spherical Macro District Archetype (8 cohesive civilizations),
     Wealth / Density / Height Envelope, Atmospheric Smog Tint, 3D Multi-Altitude
     Traffic Sky-Lanes, and Cubemap Seam-Boulevard / Tri-Face Citadel detection.
  2. Complete 256 m x 256 m Multi-Stratum City Super-Block with REAL CONTINUOUS
     MULTI-LEVEL URBAN STREET FABRIC across ALL 4 navigable strata (ZERO isolated
     floating boxes, ZERO greenery spam):
       - Stratum 3 (Z = +300 m, Luxury Sky-Heights): Terraced multi-elevation sky-plazas,
         grand ceremonial stairs & ramps, cantilevered glass walkways & skybridges, VIP
         sky-pads, unified `megacity_v6` spire carapaces, and 3D sky-highway lanes.
       - Stratum 2 (Z = +140 m, Mid-Civic Concourse): Continuous multi-lane paved
         boulevards, raised curbed concrete sidewalks, crosswalk beacons, densely packed
         ground-floor shopfronts & kiosks, branching side-alleys, pedestrian overpasses,
         grand stairs/ramps to mezzanine walkways, and express glass turbolift towers.
       - Stratum 1 (Z = +54 m, Industrial Sub-Deck): Elevated freight mag-rails, heavy
         grated steel maintenance catwalks, pipe-choked service corridors, and sorting bays.
       - Stratum 0 (Z = 0 m, Seedy Neon Underworld): Continuous wet grated/asphalt
         labyrinth of cramped streets & branching alleys, stepped ramps, sunken cantinas,
         black-market vendor stalls, neon signs, overhead steam pipes, and sunken smuggler
         docking pits beneath kilometer-high vertical air-shaft canyons.
  3. Unified 4-Stratum Walk + Street + Stair/Ramp + Interior + Express Turbolift Graph
     verified 100% connected via BFS across `Z = 0 m <-> +54 m <-> +140 m <-> +300 m`.
  4. Combinatorial Diversity Audit (`--audit 1000`) & `spacegame_modular_site_v2`
     JSON export (`Content/Places/coruscant_slice_proto.json`), verifying 100% unique
     fingerprints, 100% valid `modular_master_registry.json` UE paths, 100% 4-stratum
     BFS connectivity, and < 5 ms generation latency.

Examples:
    python3 Tools/sites/ecumenopolis_gen.py --audit 1000
    python3 Tools/sites/ecumenopolis_gen.py --lat 14.25 --lon -72.80 \\
        --out Content/Places/coruscant_slice_proto.json
    python3 Tools/sites/ecumenopolis_gen.py --face 0 --u 0.12 --v -0.34
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import struct
import sys
import time
from collections import deque
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
REGISTRY_PATH = REPO_ROOT / "SourceAssets" / "generated" / "modular_master_registry.json"
DEFAULT_ATLAS_PATH = REPO_ROOT / "Content" / "Places" / "coruscant_macro_atlas.json"
DEFAULT_SLICE_OUT = REPO_ROOT / "Content" / "Places" / "coruscant_slice_proto.json"

PLANET_RADIUS_M = 637_100.0  # 637.1 km ecumenopolis (matching APlanetActor scale)
S2_LEVEL = 12                # Level 12 quadtree (~244.3 m edge, 256 m nominal local frame)
BLOCK_SPAN_M = 256.0
PLOT_SIZE_M = 32.0
GRID_M = 4.0
GRID_H = 3.6

# Stratum deck datums (metres above Stratum 0 bedrock crust)
STRATUM_Z: dict[int, float] = {
    0: 0.0,     # Seedy Neon Underworld (Z = 0..45 m)
    1: 54.0,    # Industrial Sub-Deck & Freight Infrastructure (Z = 45..140 m)
    2: 140.0,   # Mid-Level Civic Boulevard & Commercial Concourse (Z = 140..280 m)
    3: 300.0,   # Luxury Sky-Heights & Spire Crowns (Z = 280..900 m)
}

# Exact PlanetCubeSphere.cpp face bases: (N, U, V) with U x V = N
CUBE_FACES: tuple[tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]], ...] = (
    ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),   # 0: +X
    ((-1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)),  # 1: -X
    ((0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0)),   # 2: +Y
    ((0.0, -1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),  # 3: -Y
    ((0.0, 0.0, 1.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),   # 4: +Z
    ((0.0, 0.0, -1.0), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)),  # 5: -Z
)


# ---------------------------------------------------------------------------
# Vector Math & Exact PlanetCubeSphere / PlanetQuadtree Parity
# ---------------------------------------------------------------------------
def _dot(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _norm(v: tuple[float, float, float]) -> tuple[float, float, float]:
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if l < 1e-12:
        return (0.0, 0.0, 1.0)
    return (v[0] / l, v[1] / l, v[2] / l)


def _add(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _sub(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _scale(v: tuple[float, float, float], s: float) -> tuple[float, float, float]:
    return (v[0] * s, v[1] * s, v[2] * s)


def warp_cube_coord(t: float) -> float:
    if t == 1.0:
        return 1.0
    if t == -1.0:
        return -1.0
    return math.tan(t * (math.pi * 0.25))


def unwarp_cube_coord(t: float) -> float:
    return math.atan(t) * (4.0 / math.pi)


def face_uv_to_direction(face: int, u: float, v: float) -> tuple[float, float, float]:
    n, ax_u, ax_v = CUBE_FACES[face % 6]
    wu = warp_cube_coord(u)
    wv = warp_cube_coord(v)
    return _norm(_add(_add(n, _scale(ax_u, wu)), _scale(ax_v, wv)))


def direction_to_face_uv(d: tuple[float, float, float]) -> tuple[int, float, float]:
    dx, dy, dz = _norm(d)
    ax, ay, az = abs(dx), abs(dy), abs(dz)
    if ax >= ay and ax >= az:
        face = 0 if dx >= 0.0 else 1
    elif ay >= az:
        face = 2 if dy >= 0.0 else 3
    else:
        face = 4 if dz >= 0.0 else 5
    n, ax_u, ax_v = CUBE_FACES[face]
    dn = _dot((dx, dy, dz), n)
    u = unwarp_cube_coord(_dot((dx, dy, dz), ax_u) / dn)
    v = unwarp_cube_coord(_dot((dx, dy, dz), ax_v) / dn)
    return face, max(-1.0, min(1.0, u)), max(-1.0, min(1.0, v))


def lat_lon_to_direction(lat_deg: float, lon_deg: float) -> tuple[float, float, float]:
    lat = math.radians(max(-90.0, min(90.0, lat_deg)))
    lon = math.radians(lon_deg)
    clat = math.cos(lat)
    return (clat * math.cos(lon), clat * math.sin(lon), math.sin(lat))


def direction_to_lat_lon(d: tuple[float, float, float]) -> tuple[float, float]:
    dx, dy, dz = _norm(d)
    lat = math.degrees(math.asin(max(-1.0, min(1.0, dz))))
    lon = math.degrees(math.atan2(dy, dx))
    return lat, lon


def pack_node_id(face: int, level: int, x: int, y: int) -> int:
    return ((face & 0x7) << 61) | ((level & 0x1F) << 56) | ((x & 0x0FFFFFFF) << 28) | (y & 0x0FFFFFFF)


def node_containing(unit_dir: tuple[float, float, float], level: int) -> tuple[int, int, int, int]:
    face, u, v = direction_to_face_uv(unit_dir)
    cells = 1 << level
    ix = max(0, min(cells - 1, int(math.floor((u + 1.0) * 0.5 * cells))))
    iy = max(0, min(cells - 1, int(math.floor((v + 1.0) * 0.5 * cells))))
    return face, level, ix, iy


def build_tangent_frame(face: int, u: float, v: float) -> dict[str, Any]:
    """Builds exact orthonormal local tangent basis (ex, ey, up) + distortion audit metrics."""
    up = face_uv_to_direction(face, u, v)
    eps = 1e-4
    du = _sub(face_uv_to_direction(face, min(1.0, u + eps), v), face_uv_to_direction(face, max(-1.0, u - eps), v))
    dv = _sub(face_uv_to_direction(face, u, min(1.0, v + eps)), face_uv_to_direction(face, u, max(-1.0, v - eps)))
    tu = _norm(_sub(du, _scale(up, _dot(du, up))))
    tv = _norm(_sub(dv, _scale(up, _dot(dv, up))))
    ex = tu
    ey = _norm(_cross(up, ex))
    raw_shear_deg = math.degrees(math.acos(max(-1.0, min(1.0, _dot(tu, tv)))))
    wu, wv = warp_cube_coord(u), warp_cube_coord(v)
    metric_scale = 1.0 / math.sqrt(1.0 + wu * wu + wv * wv)
    inscribed_span_m = round(BLOCK_SPAN_M * max(0.70, min(1.0, 0.72 + 0.28 * metric_scale)), 2)
    return {
        "up": [round(x, 6) for x in up],
        "ex": [round(x, 6) for x in ex],
        "ey": [round(x, 6) for x in ey],
        "raw_cubemap_angle_deg": round(raw_shear_deg, 2),
        "tangent_frame_angle_deg": 90.0,
        "metric_scale": round(metric_scale, 4),
        "inscribed_orthogonal_span_m": inscribed_span_m,
        "curvature_sagitta_mm": round(((BLOCK_SPAN_M * 0.5) ** 2 / (2.0 * PLANET_RADIUS_M)) * 1000.0, 2),
    }


# ---------------------------------------------------------------------------
# Continuous 3D Spherical Noise & Macro-District Field (Zero Seams!)
# ---------------------------------------------------------------------------
def _hash_u64(*parts: Any) -> int:
    h = hashlib.blake2b(digest_size=8)
    for p in parts:
        h.update(str(p).encode("utf-8"))
        h.update(b"|")
    return struct.unpack("<Q", h.digest())[0]


def _grad3(ix: int, iy: int, iz: int, seed: int) -> tuple[float, float, float]:
    h = ((ix * 374761393) ^ (iy * 668265263) ^ (iz * 2147483647) ^ (seed * 1274126177)) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    a = ((h & 0xFF) / 255.0) * 2.0 - 1.0
    b = (((h >> 8) & 0xFF) / 255.0) * 2.0 - 1.0
    c = (((h >> 16) & 0xFF) / 255.0) * 2.0 - 1.0
    return _norm((a, b, c))


def value_noise_3d(x: float, y: float, z: float, seed: int) -> float:
    ix, iy, iz = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - ix, y - iy, z - iz
    ux = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)
    uy = fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0)
    uz = fz * fz * fz * (fz * (fz * 6.0 - 15.0) + 10.0)

    def _dot_g(ox: int, oy: int, oz: int) -> float:
        g = _grad3(ix + ox, iy + oy, iz + oz, seed)
        return g[0] * (fx - ox) + g[1] * (fy - oy) + g[2] * (fz - oz)

    c000 = _dot_g(0, 0, 0)
    c100 = _dot_g(1, 0, 0)
    c010 = _dot_g(0, 1, 0)
    c110 = _dot_g(1, 1, 0)
    c001 = _dot_g(0, 0, 1)
    c101 = _dot_g(1, 0, 1)
    c011 = _dot_g(0, 1, 1)
    c111 = _dot_g(1, 1, 1)

    x00 = c000 + (c100 - c000) * ux
    x10 = c010 + (c110 - c010) * ux
    x01 = c001 + (c101 - c001) * ux
    x11 = c011 + (c111 - c011) * ux
    y0 = x00 + (x10 - x00) * uy
    y1 = x01 + (x11 - x01) * uy
    return y0 + (y1 - y0) * uz


def fbm_sphere(d: tuple[float, float, float], freq: float, octaves: int, seed: int) -> float:
    amp = 0.5
    f = freq
    acc = 0.0
    norm_sum = 0.0
    dx, dy, dz = d
    for o in range(octaves):
        acc += amp * value_noise_3d(dx * f, dy * f, dz * f, seed + o * 1013)
        norm_sum += amp
        f *= 2.03
        amp *= 0.5
    return max(0.0, min(1.0, 0.5 + 0.68 * (acc / max(norm_sum, 1e-6))))


# 8 Cohesive Macro District Archetypes (Law #4: One Cohesive Architectural Culture per District)
MACRO_DISTRICTS: list[dict[str, Any]] = [
    {
        "id": "imperial_senate_core",
        "name": "Imperial Senate Core",
        "culture": "core_luxury",
        "primary_macro_kit": "megacity_v6",
        "secondary_macro_kit": "macro_arch_kit",
        "accent_kit": "orbital_v3",
        "wealth_bias": 0.94,
        "height_range_m": (420.0, 880.0),
        "smog_tint": [0.76, 0.86, 0.98],
        "traffic_density": 0.92,
        "palette": "pearl_ceramic_gold_steel",
    },
    {
        "id": "financial_spire_belt",
        "name": "Financial Spire Belt",
        "culture": "core_luxury",
        "primary_macro_kit": "megacity_v6",
        "secondary_macro_kit": "macro_arch_kit",
        "accent_kit": "starport_town_v2",
        "wealth_bias": 0.88,
        "height_range_m": (360.0, 760.0),
        "smog_tint": [0.68, 0.82, 0.96],
        "traffic_density": 0.98,
        "palette": "blue_steel_obsidian_glass",
    },
    {
        "id": "industrial_foundry_basin",
        "name": "Industrial Foundry Basin",
        "culture": "industrial_heavy",
        "primary_macro_kit": "megacity_industrial_v1",
        "secondary_macro_kit": "refinery_v3",
        "accent_kit": "cargo_hub_v1",
        "wealth_bias": 0.34,
        "height_range_m": (210.0, 510.0),
        "smog_tint": [0.88, 0.62, 0.42],
        "traffic_density": 0.74,
        "palette": "brutalist_concrete_gunmetal_amber",
    },
    {
        "id": "intermodal_orbital_tether_port",
        "name": "Intermodal Orbital-Tether Port",
        "culture": "industrial_heavy",
        "primary_macro_kit": "cargo_hub_v1",
        "secondary_macro_kit": "orbital_v3",
        "accent_kit": "starport_town_v2",
        "wealth_bias": 0.62,
        "height_range_m": (240.0, 600.0),
        "smog_tint": [0.74, 0.78, 0.84],
        "traffic_density": 1.00,
        "palette": "aerospace_titanium_hazard_ochre",
    },
    {
        "id": "residential_arcology_terrace",
        "name": "Residential Arcology Terrace",
        "culture": "core_luxury",
        "primary_macro_kit": "macro_arch_kit",
        "secondary_macro_kit": "megacity_v6",
        "accent_kit": "starport_town_v2",
        "wealth_bias": 0.72,
        "height_range_m": (200.0, 480.0),
        "smog_tint": [0.80, 0.86, 0.92],
        "traffic_density": 0.78,
        "palette": "warm_limestone_titanium_glass",
    },
    {
        "id": "old_quarter_bazaar_canyon",
        "name": "Old-Quarter Bazaar Canyon",
        "culture": "frontier_salvage",
        "primary_macro_kit": "starport_town_v2",
        "secondary_macro_kit": "shanty_v3",
        "accent_kit": "macro_arch_kit",
        "wealth_bias": 0.38,
        "height_range_m": (140.0, 360.0),
        "smog_tint": [0.86, 0.72, 0.56],
        "traffic_density": 0.82,
        "palette": "weathered_stucco_rust_neon",
    },
    {
        "id": "military_defense_bastion",
        "name": "Military Defense Bastion",
        "culture": "military_heavy",
        "primary_macro_kit": "military_v4_5",
        "secondary_macro_kit": "megacity_industrial_v1",
        "accent_kit": "macro_arch_kit",
        "wealth_bias": 0.76,
        "height_range_m": (220.0, 440.0),
        "smog_tint": [0.66, 0.72, 0.76],
        "traffic_density": 0.60,
        "palette": "olive_era_armor_slate_concrete",
    },
    {
        "id": "commercial_grand_concourse",
        "name": "Commercial Grand Concourse",
        "culture": "core_luxury",
        "primary_macro_kit": "megacity_v6",
        "secondary_macro_kit": "starport_town_v2",
        "accent_kit": "orbital_v3",
        "wealth_bias": 0.86,
        "height_range_m": (280.0, 640.0),
        "smog_tint": [0.76, 0.88, 0.94],
        "traffic_density": 0.95,
        "palette": "pearl_titanium_cyan_amber",
    },
]


def _generate_sector_centers(planet_seed: int, count: int = 64) -> list[tuple[tuple[float, float, float], int, int]]:
    """Deterministic Fibonacci-jittered macro-district centers on S^2."""
    rng = random.Random(planet_seed ^ 0x517CC1B7)
    sites: list[tuple[tuple[float, float, float], int, int]] = []
    golden_angle = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(count):
        y = 1.0 - (i / float(count - 1)) * 2.0
        r = math.sqrt(max(0.0, 1.0 - y * y))
        theta = golden_angle * i
        jx = math.cos(theta) * r + rng.uniform(-0.14, 0.14)
        jy = math.sin(theta) * r + rng.uniform(-0.14, 0.14)
        jz = y + rng.uniform(-0.14, 0.14)
        p = _norm((jx, jy, jz))
        arch_idx = (i + rng.randint(0, len(MACRO_DISTRICTS) - 1)) % len(MACRO_DISTRICTS)
        sites.append((p, arch_idx, i))
    return sites


# ---------------------------------------------------------------------------
# Registry Asset Index (100% Verified Against modular_master_registry.json)
# ---------------------------------------------------------------------------
class ModularRegistryIndex:
    """Indexes every valid UE asset path & GLB from modular_master_registry.json."""

    def __init__(self, registry_path: Path = REGISTRY_PATH) -> None:
        with registry_path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        self.raw = data
        self.by_id: dict[str, dict[str, Any]] = {}
        self.by_kit: dict[str, list[dict[str, Any]]] = {}
        self.valid_ue_paths: set[str] = set()

        for kit in data.get("modular_kits", []):
            culture = kit["culture"]
            ue_folder = kit["ue_content_folder"].rstrip("/")
            parts_list: list[dict[str, Any]] = []
            for p in kit.get("parts", []):
                pid = p["id"]
                ue_path = f"{ue_folder}/{pid}.{pid}"
                entry = {
                    "id": pid,
                    "kit": culture,
                    "ue_path": ue_path,
                    "visual_glb": p.get("visual_glb"),
                    "collision_glb": p.get("collision_glb"),
                    "triangles": p.get("triangles", 0),
                    "is_interior": bool(p.get("is_interior", False)),
                    "is_portal": bool(p.get("is_portal", False)),
                    "is_stair": bool(p.get("is_stair", False)),
                    "is_landing_pad": bool(p.get("is_landing_pad", False)),
                }
                self.by_id[pid] = entry
                self.valid_ue_paths.add(ue_path)
                parts_list.append(entry)
            self.by_kit[culture] = parts_list

    def ue_path(self, part_id: str) -> str:
        entry = self.by_id.get(part_id)
        if entry is None:
            raise KeyError(f"Unknown modular part_id not in registry: {part_id}")
        return entry["ue_path"]

    def variant_id(self, base_id: str, culture: str) -> str:
        cand = f"{base_id}__{culture}"
        if cand in self.by_id:
            return cand
        return base_id

    def verify_paths(self, ue_paths: list[str]) -> tuple[int, list[str]]:
        valid_set = self.valid_ue_paths
        invalid = [p for p in ue_paths if p not in valid_set]
        return len(ue_paths) - len(invalid), invalid


# Curated grammatical part pools (100% real part IDs in modular_master_registry.json)
GRAMMAR_POOLS: dict[str, dict[Any, list[str]]] = {
    "podiums": {
        "core_luxury": [
            "mac_cascading_terrace_podium_16m",
            "mac_monumental_arch_portal_20m",
            "mac_double_deck_skyvault_24m",
            "mc6_double_wide_civic_plaza_hall_72m",
            "mac_carved_sky_atrium_20m",
        ],
        "industrial_heavy": [
            "rf3_smelter_bastion_96m",
            "indc_double_wide_customs_hall_80m",
            "cg1_automated_container_vault_44m",
            "mac_recessed_hangar_canyon_20m",
            "indc_perimeter_blast_seawall_64m",
        ],
        "frontier_salvage": [
            "sh3_cliff_terrace_bazaar_16m",
            "sh3_bazaar_canopy_vault_12m",
            "sh3_cantina_vault_shell_16m",
            "st2_arcade_townhouse_wide_20m",
            "sh3_gantry_repair_arch_16m",
        ],
        "military_heavy": [
            "m45_garrison_hangar_monolith",
            "m45_outpost_command_bunker",
            "mac_battered_arcology_wall_28m",
            "mac_flared_mega_buttress_32m",
            "indc_perimeter_blast_seawall_64m",
        ],
    },
    "shafts": {
        "core_luxury": [
            "mc6_airfoil_blade_310m",
            "mc6_aspire_loop_arch_420m",
            "mc6_corporate_ziggurat_440m",
            "mc6_cornice_pilaster_tower_175m",
            "mc6_cornice_pilaster_slim_145m",
            "mc6_bevel_hood_monolith_130m",
            "mc6_curved_louver_wing_92m",
            "mc6_hooded_slate_slab_155m",
            "mac_diagrid_exoskeleton_24m",
            "mac_curved_prow_spine_32m",
            "mac_stepped_cantilever_spine_24m",
        ],
        "industrial_heavy": [
            "indc_cbd_megapyramid_460m",
            "indc_split_foundry_tower_310m",
            "indc_exhaust_spire_tower_240m",
            "indc_battered_wing_monolith_150m",
            "indc_stepped_workers_block_96m",
            "rf3_cracker_monolith_150m",
            "rf3_plasma_bore_headframe_56m",
            "cg1_freight_dispatch_tower_38m",
            "mac_twin_shaft_collar_16m",
        ],
        "frontier_salvage": [
            "st2_arcade_townhouse_wide_20m",
            "st2_arcade_townhouse_narrow_12m",
            "st2_trade_guildhall_32m",
            "st2_control_tower_monolith_36m",
            "st2_cargo_customs_warehouse_28m",
            "sh3_windcatcher_adobe_tower_16m",
            "sh3_crashed_nacelle_hab_16m",
            "sh3_salvage_derrick_crane_38m",
        ],
        "military_heavy": [
            "indc_battered_wing_monolith_150m",
            "indc_split_foundry_tower_310m",
            "m45_double_wide_carrier_arm_144m",
            "mac_battered_arcology_wall_28m",
            "mac_diagrid_exoskeleton_24m",
            "orb3_axial_command_core_120m",
        ],
    },
    "crowns": {
        "core_luxury": [
            "mac_crown_swept_sail_28m",
            "mac_civic_spire_needle_36m",
            "mac_crown_terraced_observatory_20m",
            "mac_crown_cantilever_helideck_16m",
            "mc6_arcology_biodome_96m",
            "orb3_comms_sensor_needle_90m",
        ],
        "industrial_heavy": [
            "mac_crown_foundry_stacks_24m",
            "mac_crown_split_monolith_24m",
            "orb3_fusion_reactor_bulb_64m",
            "cg1_cantilever_port_crane_48m",
            "rf3_cryo_tank_monolith_32m",
        ],
        "frontier_salvage": [
            "sh3_salvage_derrick_crane_38m",
            "sh3_water_cistern_silo_14m",
            "sh3_hull_rib_arch_24m",
            "st2_civic_plaza_monument_16m",
            "mac_crown_cantilever_helideck_16m",
        ],
        "military_heavy": [
            "mac_crown_split_monolith_24m",
            "orb3_comms_sensor_needle_90m",
            "mac_crown_cantilever_helideck_16m",
            "orb3_cantilever_docking_arm_80m",
        ],
    },
    "skybridges": {
        "core_luxury": ["mc6_elevated_maglev_viaduct_64m", "st2_street_skybridge_arcade_16m", "mac_cantilever_skyprow_16m"],
        "industrial_heavy": ["cg1_intermodal_magrail_viaduct_48m", "rf3_ore_conveyor_viaduct_48m", "indc_heavy_transit_viaduct_64m"],
        "frontier_salvage": ["sh3_canyon_suspension_bridge_24m", "st2_street_skybridge_arcade_16m"],
        "military_heavy": ["indc_heavy_transit_viaduct_64m", "orb3_radial_spoke_truss_140m"],
    },
    "shopfronts_s2": {
        "core_luxury": ["st2_arcade_townhouse_wide_20m", "st2_arcade_townhouse_narrow_12m", "st2_trade_guildhall_32m"],
        "industrial_heavy": ["st2_cargo_customs_warehouse_28m", "st2_arcade_townhouse_narrow_12m", "st2_perimeter_gatehouse_24m"],
        "frontier_salvage": ["st2_arcade_townhouse_wide_20m", "st2_arcade_townhouse_narrow_12m", "sh3_bazaar_canopy_vault_12m"],
        "military_heavy": ["st2_perimeter_gatehouse_24m", "st2_cargo_customs_warehouse_28m", "st2_control_tower_monolith_36m"],
    },
    "pads": {
        0: ["sh3_cantilever_salvage_pad_24m", "rf3_cargo_pad_apron_36m"],
        1: ["cg1_unified_heavy_cargo_deck_76m", "rf3_cargo_pad_apron_36m"],
        2: ["st2_unified_twin_starport_apron_64m", "mac_crown_cantilever_helideck_16m"],
        3: ["mc6_unified_skyport_apron_180m", "mac_crown_cantilever_helideck_16m", "orb3_cantilever_docking_arm_80m"],
    },
}

STRATUM_ROOM_PROGRAMS: dict[int, list[dict[str, Any]]] = {
    0: [
        {
            "use": "cantina",
            "label": "Underworld Neon Cantina",
            "culture": "frontier_salvage",
            "props": ["mkf_cantina_bar_module_4m", "mkf_padded_booth_table_4m", "mkf_holo_bounty_jukebox", "mkf_neon_blade_sign_unit"],
        },
        {
            "use": "bazaar",
            "label": "Black-Market Salvage Bazaar",
            "culture": "frontier_salvage",
            "props": ["mkf_street_kiosk_counter_4m", "mkf_strapped_cargo_cluster", "mkf_catenary_awning_4m", "mkf_cable_reel_and_hoses"],
        },
        {
            "use": "smuggler_bay",
            "label": "Unlicensed Smuggler Chop-Shop",
            "culture": "industrial_heavy",
            "props": ["mkf_tool_workbench_4m", "mkh_thruster_service_cradle", "mkh_hydraulic_jack_stand_pair", "mkh_cryo_fuel_cart"],
        },
        {
            "use": "flophouse",
            "label": "Sub-Deck Bunk Den",
            "culture": "frontier_salvage",
            "props": ["mkf_crew_bunk_pod_4m", "mkf_water_cistern_pod", "mk_switchgear_box"],
        },
        {
            "use": "alley_clinic",
            "label": "Back-Alley Street Clinic",
            "culture": "frontier_salvage",
            "props": ["mkl_medbay_scanner_bed", "mkl_surgical_instrument_trolley", "mkl_med_cabinet_wall_4m"],
        },
    ],
    1: [
        {
            "use": "reactor_ctrl",
            "label": "Sub-Deck Reactor Manifold Control",
            "culture": "industrial_heavy",
            "props": ["mk_int_tactical_console", "mk_pipe_bundle_4m", "mk_radiator_fin_bank", "mk_switchgear_box"],
        },
        {
            "use": "sorting_vault",
            "label": "Mag-Rail Sorting Warehouse",
            "culture": "industrial_heavy",
            "props": ["cg1_sorting_warehouse_interior_44m", "mk_gantry_trolley_hoist", "mkf_strapped_cargo_cluster", "mkh_mobile_power_apu_cart"],
        },
        {
            "use": "dispatch_deck",
            "label": "Freight Dispatch Gallery",
            "culture": "industrial_heavy",
            "props": ["cg1_dispatch_control_interior_20m", "mk_int_holo_pedestal", "mk_int_ergo_chair", "mkl_decon_airlock_arch"],
        },
        {
            "use": "scrubber_bay",
            "label": "Atmospheric Scrubber Gallery",
            "culture": "industrial_heavy",
            "props": ["mk_hvac_louver_bay_4m", "mk_cryo_sphere_cluster", "mk_turbine_exhaust_unit", "mk_catwalk_grate_4m"],
        },
    ],
    2: [
        {
            "use": "concourse",
            "label": "Mid-Level Transit Concourse",
            "culture": "core_luxury",
            "props": ["mkl_holo_directory_kiosk", "mkl_vending_dispenser_unit", "mkl_security_scanner_arch", "mkl_hologram_ad_pylon_6m"],
        },
        {
            "use": "clinic",
            "label": "Civic Trauma Medbay",
            "culture": "core_luxury",
            "props": ["mkl_medbay_scanner_bed", "mkl_cryo_stasis_pod", "mkl_med_cabinet_wall_4m", "mkl_bio_specimen_cylinder"],
        },
        {
            "use": "trade_hall",
            "label": "Customs & Trade Exchange",
            "culture": "core_luxury",
            "props": ["mkl_curved_reception_counter_4m", "st2_customs_trade_hall_interior_32m", "mk_int_holo_pedestal", "mkl_holo_directory_kiosk"],
        },
        {
            "use": "apartments",
            "label": "Mid-Deck Hab Apartments",
            "culture": "core_luxury",
            "props": ["mkl_sleep_bunk_pod_4m", "mkl_hab_galley_kitchenette_4m", "mkl_personal_workstation_desk", "mkl_crew_locker_bank_4m"],
        },
        {
            "use": "retail_arcade",
            "label": "Street-Level Commercial Shopfront",
            "culture": "core_luxury",
            "props": ["mkf_street_kiosk_counter_4m", "mkl_vending_dispenser_unit", "mkf_transit_totem_holo", "mkl_recycling_compactor_bin"],
        },
    ],
    3: [
        {
            "use": "penthouse",
            "label": "Executive Sky-Penthouse",
            "culture": "core_luxury",
            "props": ["mkl_lounge_sofa_curved", "mkl_holo_coffee_table", "mkl_ring_chandelier_4m", "mk_int_holo_pedestal"],
        },
        {
            "use": "senate_atrium",
            "label": "Diplomatic Spire Atrium",
            "culture": "core_luxury",
            "props": ["orb3_galleria_concourse_interior_36m", "mkl_curved_reception_counter_4m", "mkl_ring_chandelier_4m", "mkf_glass_balustrade_4m"],
        },
        {
            "use": "vip_lounge",
            "label": "VIP Skyport Arrivals Lounge",
            "culture": "core_luxury",
            "props": ["mkl_curved_reception_counter_4m", "mkl_lounge_sofa_curved", "mkl_security_scanner_arch", "mkf_glass_balustrade_4m"],
        },
        {
            "use": "sky_gallery",
            "label": "Skybridge Transit Gallery",
            "culture": "core_luxury",
            "props": ["mkl_holo_directory_kiosk", "mkl_hologram_ad_pylon_6m", "mkf_glass_balustrade_4m", "mkl_ring_chandelier_4m"],
        },
        {
            "use": "boardroom",
            "label": "Corporate Spire Command Suite",
            "culture": "core_luxury",
            "props": ["mk_int_holo_pedestal", "mk_int_ergo_chair", "mk_int_tactical_console", "mkl_ring_chandelier_4m"],
        },
    ],
}

STREET_TOPOLOGIES = [
    "cruciform_boulevard",
    "canyon_split_avenue",
    "central_airwell_courtyard",
    "twin_viaduct_trench",
    "diagonal_skyport_spine",
    "tiered_terrace_esplanade",
    "perimeter_ring_arcade",
    "offset_bazaar_labyrinth",
]


ARCHETYPE_BY_ID: dict[str, dict[str, Any]] = {arch["id"]: arch for arch in MACRO_DISTRICTS}


def _compute_atlas_sha256(atlas: dict[str, Any]) -> str:
    payload = json.dumps(atlas, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


# ---------------------------------------------------------------------------
# Core Ecumenopolis Generator (Phase 4: 1-to-1 Shared Orbit-Ground Atlas!)
# ---------------------------------------------------------------------------
class EcumenopolisGenerator:
    def __init__(
        self,
        planet_seed: int = 42019,
        registry: ModularRegistryIndex | None = None,
        atlas_path: Path = DEFAULT_ATLAS_PATH,
    ) -> None:
        self.planet_seed = planet_seed
        self.registry = registry or ModularRegistryIndex()
        self.atlas_path = Path(atlas_path)
        self.atlas: dict[str, Any] = {}
        self.atlas_sha256: str = ""
        self.atlas_regions: list[tuple[tuple[float, float, float], float, dict[str, Any]]] = []
        self.artery_waypoints: list[tuple[tuple[float, float, float], str, str]] = []

        if self.atlas_path.exists():
            with self.atlas_path.open("r", encoding="utf-8") as fh:
                self.atlas = json.load(fh)
            self.atlas_sha256 = _compute_atlas_sha256(self.atlas)
            self.planet_seed = int(self.atlas.get("planet_seed", planet_seed))
            for reg in (
                self.atlas.get("orbital_tether_spaceports", [])
                + self.atlas.get("industrial_works_basins", [])
                + self.atlas.get("metropolitan_hubs", [])
            ):
                ud = reg.get("unit_dir")
                if ud and len(ud) == 3:
                    d_vec = _norm((float(ud[0]), float(ud[1]), float(ud[2])))
                else:
                    d_vec = lat_lon_to_direction(float(reg["lat_deg"]), float(reg["lon_deg"]))
                rad_r = float(reg.get("radius_rad", math.radians(float(reg.get("radius_deg", 4.5)))))
                self.atlas_regions.append((d_vec, max(rad_r, 0.01), reg))
            for sp in self.atlas.get("super_artery_splines", []):
                sp_id = str(sp["id"])
                sp_type = str(sp.get("artery_type", "gold_civic_express"))
                for wlat, wlon in sp.get("waypoints_lat_lon", []):
                    self.artery_waypoints.append((lat_lon_to_direction(float(wlat), float(wlon)), sp_id, sp_type))
        else:
            # Fallback only if shared atlas JSON has not been generated yet
            fallback_centers = _generate_sector_centers(planet_seed, count=64)
            for sdir, arch_idx, sidx in fallback_centers:
                arch = MACRO_DISTRICTS[arch_idx]
                lat_d, lon_d = direction_to_lat_lon(sdir)
                self.atlas_regions.append((
                    sdir,
                    math.radians(4.5),
                    {
                        "id": f"fallback_{sidx:02d}",
                        "name": arch["name"],
                        "category": "metropolitan_hub",
                        "lat_deg": round(lat_d, 4),
                        "lon_deg": round(lon_d, 4),
                        "unit_dir": [round(x, 6) for x in sdir],
                        "radius_deg": 4.5,
                        "radius_rad": round(math.radians(4.5), 6),
                        "archetype": arch["id"],
                        "height_scale": 1.0,
                        "wealth": arch["wealth_bias"],
                        "light_tint": [1.0, 0.84, 0.54],
                    },
                ))

    def sample_macro_district(self, unit_dir: tuple[float, float, float]) -> dict[str, Any]:
        """Queries the shared spherical macro-district atlas (`coruscant_macro_atlas.json`)
        at `(lat, lon)` for 100% 1-to-1 Orbit <-> Descent <-> Ground coupling!"""
        dx, dy, dz = _norm(unit_dir)

        # 1. Direct unwarped spherical lookup across all 66 Atlas features (48 Hubs + 12 Works Basins + 6 Tether Ports)
        best_direct_norm = 1e9
        best_direct_ang = 1e9
        best_direct_reg = self.atlas_regions[0][2]
        for r_dir, r_rad, reg in self.atlas_regions:
            dot = max(-1.0, min(1.0, dx * r_dir[0] + dy * r_dir[1] + dz * r_dir[2]))
            ang = math.acos(dot)
            nd = ang / r_rad
            if nd < best_direct_norm:
                best_direct_norm = nd
                best_direct_ang = ang
                best_direct_reg = reg

        # 2. Inside any atlas hub / Works basin / Tether spaceport core (norm <= 0.85), preserve EXACT
        #    1-to-1 correspondence with the 4K orbital maps! Outside cores, apply subtle organic 3D
        #    domain warp so inter-hub urban sprawl borders weave organically without seams.
        if best_direct_norm <= 0.85:
            matched_reg = best_direct_reg
            matched_ang = best_direct_ang
            border_margin = max(0.0, 0.85 - best_direct_norm)
        else:
            wx = value_noise_3d(dx * 3.1, dy * 3.1, dz * 3.1, self.planet_seed + 11) * 0.045
            wy = value_noise_3d(dx * 3.1 + 7.3, dy * 3.1, dz * 3.1, self.planet_seed + 23) * 0.045
            wz = value_noise_3d(dx * 3.1, dy * 3.1 + 13.7, dz * 3.1, self.planet_seed + 37) * 0.045
            wx0, wy0, wz0 = _norm((dx + wx, dy + wy, dz + wz))

            best_norm = 1e9
            second_norm = 1e9
            best_ang = 1e9
            best_reg = self.atlas_regions[0][2]
            for r_dir, r_rad, reg in self.atlas_regions:
                dot = max(-1.0, min(1.0, wx0 * r_dir[0] + wy0 * r_dir[1] + wz0 * r_dir[2]))
                ang = math.acos(dot)
                # Outside direct cores, prevent large Works basins from swallowing distant sprawl
                eff_rad = min(r_rad, math.radians(4.8)) if reg.get("category") == "industrial_works_basin" else r_rad
                nd = ang / eff_rad
                if nd < best_norm:
                    second_norm = best_norm
                    best_norm = nd
                    best_ang = ang
                    best_reg = reg
                elif nd < second_norm:
                    second_norm = nd
            matched_reg = best_reg
            matched_ang = best_ang
            border_margin = max(0.0, second_norm - best_norm)

        # 3. Query nearest curved Super-Artery Spline waypoint from the shared atlas
        nearest_art_dot = -2.0
        nearest_art_id = "none"
        nearest_art_type = "none"
        for w_dir, sp_id, sp_type in self.artery_waypoints:
            d_w = dx * w_dir[0] + dy * w_dir[1] + dz * w_dir[2]
            if d_w > nearest_art_dot:
                nearest_art_dot = d_w
                nearest_art_id = sp_id
                nearest_art_type = sp_type
        nearest_art_deg = math.degrees(math.acos(max(-1.0, min(1.0, nearest_art_dot)))) if self.artery_waypoints else 90.0
        on_super_artery = nearest_art_deg <= 2.4

        arch = ARCHETYPE_BY_ID[matched_reg["archetype"]]
        reg_wealth = float(matched_reg.get("wealth", arch["wealth_bias"]))
        reg_height_scale = float(matched_reg.get("height_scale", 1.0))
        reg_tint = list(matched_reg.get("light_tint", [1.0, 0.85, 0.55]))

        wealth_noise = fbm_sphere(unit_dir, freq=5.5, octaves=3, seed=self.planet_seed + 101)
        density_noise = fbm_sphere(unit_dir, freq=8.0, octaves=3, seed=self.planet_seed + 211)
        height_noise = fbm_sphere(unit_dir, freq=6.2, octaves=3, seed=self.planet_seed + 307)

        # Core proximity slightly boosts density & wealth right inside a metropolitan hub!
        core_boost = max(0.0, 1.0 - best_direct_norm) * 0.14 if matched_reg.get("category") != "industrial_works_basin" else 0.0
        wealth = max(0.08, min(1.0, reg_wealth * 0.78 + wealth_noise * 0.22 + core_boost * 0.5))
        density = max(0.35, min(1.0, 0.52 + density_noise * 0.36 + core_boost + (0.08 if on_super_artery else 0.0)))
        h_min, h_max = arch["height_range_m"]
        max_spire_height_m = round(
            max(140.0, min(940.0, (h_min + (h_max - h_min) * (0.35 + 0.65 * height_noise)) * reg_height_scale)),
            1,
        )

        # Analytical multi-altitude 3D spline traffic sky-lanes across all 4 strata
        sky_lanes = [
            {
                "stratum": 0,
                "name": "underworld_smuggler_run",
                "altitude_m": round(22.0 + 10.0 * density_noise, 1),
                "speed_mps": 42.0,
                "flow": "illegal_low_alt",
                "waypoints_m": [[-128.0, -14.0, round(22.0 + 10.0 * density_noise, 1)], [0.0, 0.0, round(24.0 + 10.0 * density_noise, 1)], [128.0, 14.0, round(22.0 + 10.0 * density_noise, 1)]],
            },
            {
                "stratum": 1,
                "name": "subdeck_freight_corridor",
                "altitude_m": round(96.0 + 18.0 * wealth_noise, 1),
                "speed_mps": 68.0,
                "flow": "bulk_freighters",
                "waypoints_m": [[-128.0, -32.0, round(96.0 + 18.0 * wealth_noise, 1)], [0.0, -32.0, round(96.0 + 18.0 * wealth_noise, 1)], [128.0, -32.0, round(96.0 + 18.0 * wealth_noise, 1)]],
            },
            {
                "stratum": 2,
                "name": "civic_commuter_express",
                "altitude_m": round(192.0 + 24.0 * density_noise, 1),
                "speed_mps": 115.0,
                "flow": "commuter_shuttles",
                "waypoints_m": [[-128.0, 0.0, round(192.0 + 24.0 * density_noise, 1)], [0.0, 12.0, round(198.0 + 24.0 * density_noise, 1)], [128.0, 0.0, round(192.0 + 24.0 * density_noise, 1)]],
            },
            {
                "stratum": 3,
                "name": "luxury_sky_artery_low",
                "altitude_m": round(348.0 + 30.0 * height_noise, 1),
                "speed_mps": 185.0,
                "flow": "vip_speeders",
                "waypoints_m": [[0.0, -128.0, round(348.0 + 30.0 * height_noise, 1)], [16.0, 0.0, round(356.0 + 30.0 * height_noise, 1)], [0.0, 128.0, round(348.0 + 30.0 * height_noise, 1)]],
            },
            {
                "stratum": 3,
                "name": "orbital_approach_corridor",
                "altitude_m": round(min(max_spire_height_m + 90.0, 680.0), 1),
                "speed_mps": 290.0,
                "flow": "starships",
                "waypoints_m": [[-128.0, -128.0, round(min(max_spire_height_m + 90.0, 680.0), 1)], [0.0, 0.0, round(min(max_spire_height_m + 75.0, 665.0), 1)], [128.0, 128.0, round(min(max_spire_height_m + 90.0, 680.0), 1)]],
            },
        ]

        return {
            "archetype_id": arch["id"],
            "archetype_name": arch["name"],
            "atlas_schema": self.atlas.get("schema", "fallback"),
            "atlas_path": str(self.atlas_path.relative_to(REPO_ROOT)) if self.atlas_path.is_relative_to(REPO_ROOT) else str(self.atlas_path),
            "atlas_sha256": self.atlas_sha256,
            "atlas_region_id": matched_reg["id"],
            "atlas_region_name": matched_reg["name"],
            "atlas_region_category": matched_reg.get("category", "metropolitan_hub"),
            "atlas_region_lat_deg": matched_reg["lat_deg"],
            "atlas_region_lon_deg": matched_reg["lon_deg"],
            "atlas_region_radius_deg": matched_reg["radius_deg"],
            "atlas_angular_dist_deg": round(math.degrees(matched_ang), 4),
            "atlas_height_scale": reg_height_scale,
            "atlas_light_tint": reg_tint,
            "on_super_artery": on_super_artery,
            "nearest_artery_id": nearest_art_id,
            "nearest_artery_type": nearest_art_type,
            "nearest_artery_dist_deg": round(nearest_art_deg, 3),
            "sector_id": matched_reg["id"],
            "culture": arch["culture"],
            "palette": arch["palette"],
            "primary_macro_kit": arch["primary_macro_kit"],
            "secondary_macro_kit": arch["secondary_macro_kit"],
            "accent_kit": arch["accent_kit"],
            "wealth": round(wealth, 3),
            "density": round(density, 3),
            "max_spire_height_m": max_spire_height_m,
            "district_border_margin": round(border_margin, 5),
            "smog_tint": arch["smog_tint"],
            "traffic_density": round(arch["traffic_density"] * (0.75 + 0.25 * density), 3),
            "sky_lanes": sky_lanes,
        }

    # -----------------------------------------------------------------------
    # Continuous Multi-Level Street Fabric Synthesizer (ALL 4 Strata!)
    # -----------------------------------------------------------------------
    def _synthesize_stratum_street_fabric(
        self,
        stratum: int,
        base_z: float,
        street_topology: str,
        culture: str,
        turbolift_xy: list[tuple[float, float]],
        airwell_xy: tuple[float, float],
        lobby_nodes: dict[str, dict[str, Any]],
        rng: random.Random,
    ) -> dict[str, Any]:
        """Builds real continuous urban ground design (roads, curbed sidewalks, alleys,
        crosswalks, shopfronts, kiosks, elevated walkways, grand stairs & ramps, highways,
        catwalks, pipe corridors) and emits connected walkable graph nodes & edges."""
        reg = self.registry
        instances: list[dict[str, Any]] = []
        nodes: dict[str, dict[str, Any]] = {}
        edges: list[tuple[str, str]] = []
        walk_paths: list[dict[str, Any]] = []
        fabric: dict[str, list[dict[str, Any]]] = {
            "roads": [],
            "sidewalks": [],
            "alleys": [],
            "crosswalks": [],
            "stairs_and_ramps": [],
            "walkways_and_overpasses": [],
            "shopfronts_and_kiosks": [],
            "viaducts_and_magrails": [],
        }

        def _add_inst(part_id: str, role: str, pos: list[float], yaw_deg: float = 0.0) -> None:
            instances.append({
                "part_id": part_id,
                "ue_asset": reg.ue_path(part_id),
                "role": role,
                "stratum": stratum,
                "pos_m": [round(pos[0], 2), round(pos[1], 2), round(pos[2], 2)],
                "yaw_deg": float(yaw_deg),
            })

        def _add_node(nid: str, kind: str, pos: list[float]) -> str:
            nodes[nid] = {
                "id": nid,
                "stratum": stratum,
                "kind": kind,
                "pos_m": [round(pos[0], 2), round(pos[1], 2), round(pos[2], 2)],
            }
            return nid

        def _link(a: str, b: str, path_name: str | None = None) -> None:
            edges.append((a, b))
            if path_name:
                pa = (nodes.get(a) or lobby_nodes[a])["pos_m"]
                pb = (nodes.get(b) or lobby_nodes[b])["pos_m"]
                walk_paths.append({
                    "name": path_name,
                    "closed": False,
                    "points": [pa, [round(0.5 * (pa[0] + pb[0]), 2), round(0.5 * (pa[1] + pb[1]), 2), round(0.5 * (pa[2] + pb[2]), 2)], pb],
                })

        tl0_id = f"s{stratum}_turbolift_lobby"
        tl1_id = f"s{stratum}_turbolift_lobby_b"
        tx0, ty0 = turbolift_xy[0]
        tx1, ty1 = turbolift_xy[1]

        # Ensure primary street axis matches topology
        axis_flip = street_topology in ("canyon_split_avenue", "diagonal_skyport_spine")
        road_y_offset = rng.choice([-16.0, 0.0, 16.0]) if not axis_flip else 0.0
        road_x_offset = rng.choice([-16.0, 0.0, 16.0]) if axis_flip else 0.0

        if stratum == 3:
            # --- STRATUM 3 (Z = +300 m): LUXURY SKY-HEIGHTS ---
            # Continuous terraced multi-level sky-plazas (Z = 300 m, 304 m, 312 m VIP pad tier),
            # grand ceremonial stairs & ramps, cantilevered glass walkways & skybridges!
            plaza_lo_z = base_z
            plaza_mid_z = base_z + 3.6
            plaza_hi_z = base_z + 12.0  # matches VIP pad tier

            n_plaza_w = _add_node("s3_skyplaza_west", "sky_plaza", [-48.0, road_y_offset, plaza_lo_z + 0.08])
            n_plaza_c = _add_node("s3_skyplaza_center", "sky_plaza", [0.0, road_y_offset, plaza_mid_z + 0.08])
            n_plaza_e = _add_node("s3_skyplaza_east", "sky_plaza", [48.0, road_y_offset, plaza_lo_z + 0.08])
            n_skybridge = _add_node("s3_glass_skywalk_n", "sky_walkway", [0.0, road_y_offset + 44.0, plaza_mid_z + 0.08])
            n_vip_pad = _add_node("s3_vip_skypad_approach", "pad_approach", [airwell_xy[0] - 32.0, airwell_xy[1], plaza_hi_z + 0.08])

            _link(tl0_id, n_plaza_w, "s3_walk_tl0_to_plaza_w")
            _link(n_plaza_w, n_plaza_c, "s3_grand_stair_west_to_center")
            _link(n_plaza_c, n_plaza_e, "s3_grand_ramp_center_to_east")
            _link(n_plaza_e, tl1_id, "s3_walk_plaza_e_to_tl1")
            _link(n_plaza_c, n_skybridge, "s3_cantilever_glass_skywalk")
            _link(n_plaza_c, n_vip_pad, "s3_ceremonial_ramp_to_vip_pad")

            fabric["walkways_and_overpasses"].extend([
                {"id": "s3_terrace_esplanade", "start_m": [-96.0, road_y_offset, plaza_lo_z], "end_m": [96.0, road_y_offset, plaza_lo_z], "width_m": 16.0, "surface": "honed_pearl_stone_gold_inlay"},
                {"id": "s3_glass_skybridge_n", "start_m": [0.0, road_y_offset, plaza_mid_z], "end_m": [0.0, road_y_offset + 64.0, plaza_mid_z], "width_m": 8.0, "surface": "cantilever_glass_walkway"},
            ])
            fabric["stairs_and_ramps"].extend([
                {"id": "s3_grand_stair_w", "kind": "grand_ceremonial_stair", "from_m": [-28.0, road_y_offset, plaza_lo_z], "to_m": [-16.0, road_y_offset, plaza_mid_z], "width_m": 8.0},
                {"id": "s3_grand_ramp_e", "kind": "architectural_sky_ramp", "from_m": [16.0, road_y_offset, plaza_mid_z], "to_m": [28.0, road_y_offset, plaza_lo_z], "width_m": 6.0},
                {"id": "s3_vip_pad_stair_ramp", "kind": "tiered_stair_ramp", "from_m": [-8.0, road_y_offset, plaza_mid_z], "to_m": [airwell_xy[0] - 24.0, airwell_xy[1], plaza_hi_z], "width_m": 8.0},
            ])
            fabric["viaducts_and_magrails"].append({
                "id": "s3_sky_express_viaduct",
                "start_m": [-128.0, road_y_offset + 48.0, base_z + 24.0],
                "end_m": [128.0, road_y_offset + 48.0, base_z + 24.0],
                "lanes": 4,
            })

            stair_lux = reg.variant_id("mk_stair_flight_4m", "core_luxury")
            balc_lux = reg.variant_id("mk_maint_balcony_4m", "core_luxury")
            # Stamp grand stairs, stepped risers, continuous glass balustrades & sky-walkway modules
            for sx_pos in (-24.0, -20.0, 20.0, 24.0):
                _add_inst(stair_lux, "s3_grand_stair", [sx_pos, road_y_offset, plaza_lo_z], 0.0 if sx_pos < 0 else 180.0)
            for sy_step in (-8.0, -4.0, 0.0, 4.0):
                _add_inst("mkf_stone_step_riser_4m", "s3_terrace_step_riser", [-16.0, road_y_offset + sy_step, plaza_lo_z], 90.0)
            for bx in range(-48, 52, 8):
                _add_inst("mkf_glass_balustrade_4m", "s3_sky_balustrade", [float(bx), road_y_offset + 8.0, plaza_mid_z if abs(bx) <= 16 else plaza_lo_z], 0.0)
                _add_inst("mkf_glass_balustrade_4m", "s3_sky_balustrade", [float(bx), road_y_offset - 8.0, plaza_mid_z if abs(bx) <= 16 else plaza_lo_z], 180.0)
            for by in (12.0, 20.0, 28.0, 36.0):
                _add_inst(balc_lux, "s3_cantilever_walkway", [0.0, road_y_offset + by, plaza_mid_z], 0.0)
            # VIP sky-pad approach bollards & taxiway guidance strips
            for px_b in (-44.0, -36.0, -28.0):
                _add_inst("mkl_parking_stanchion_bollard", "s3_vip_bollard", [px_b, airwell_xy[1] - 12.0, plaza_hi_z], 0.0)
                _add_inst("mk_taxiway_guide_strip", "s3_vip_guide_strip", [px_b, airwell_xy[1], plaza_hi_z], 0.0)
            # Elevated high-altitude transit viaduct across Stratum 3
            _add_inst("mc6_elevated_maglev_viaduct_64m", "s3_sky_viaduct", [-32.0, road_y_offset + 48.0, base_z + 24.0], 0.0)
            _add_inst("mc6_elevated_maglev_viaduct_64m", "s3_sky_viaduct", [32.0, road_y_offset + 48.0, base_z + 24.0], 0.0)

        elif stratum == 2:
            # --- STRATUM 2 (Z = +140 m): MID-CIVIC BOULEVARD & COMMERCIAL CONCOURSE ---
            # Real multi-lane paved boulevards, raised curbed sidewalks, crosswalks, densely
            # packed shopfronts & kiosks, branching side-alleys, mezzanine overpasses & stairs!
            mezz_z = base_z + 7.2
            curb_z = base_z + 0.22

            # Primary 4-lane boulevard (X = -128..+128 m, 16 m roadbed + 4 m curbed sidewalks each side!)
            fabric["roads"].extend([
                {"id": "s2_grand_boulevard_ew", "start_m": [-128.0, road_y_offset, base_z], "end_m": [128.0, road_y_offset, base_z], "width_m": 16.0, "lanes": 4, "surface": "asphalt_civic_boulevard"},
                {"id": "s2_cross_avenue_ns", "start_m": [road_x_offset, -128.0, base_z], "end_m": [road_x_offset, 128.0, base_z], "width_m": 12.0, "lanes": 2, "surface": "asphalt_civic_avenue"},
            ])
            fabric["sidewalks"].extend([
                {"id": "s2_sidewalk_north", "start_m": [-128.0, road_y_offset + 10.0, curb_z], "end_m": [128.0, road_y_offset + 10.0, curb_z], "width_m": 4.5, "curb_height_m": 0.22},
                {"id": "s2_sidewalk_south", "start_m": [-128.0, road_y_offset - 10.0, curb_z], "end_m": [128.0, road_y_offset - 10.0, curb_z], "width_m": 4.5, "curb_height_m": 0.22},
            ])
            fabric["crosswalks"].extend([
                {"id": "s2_crosswalk_west", "from_m": [-32.0, road_y_offset - 10.0, base_z], "to_m": [-32.0, road_y_offset + 10.0, base_z], "width_m": 5.0},
                {"id": "s2_crosswalk_east", "from_m": [32.0, road_y_offset - 10.0, base_z], "to_m": [32.0, road_y_offset + 10.0, base_z], "width_m": 5.0},
            ])
            fabric["alleys"].extend([
                {"id": "s2_commercial_alley_nw", "start_m": [-56.0, road_y_offset + 12.0, curb_z], "end_m": [-56.0, road_y_offset + 68.0, curb_z], "width_m": 5.0},
                {"id": "s2_commercial_alley_se", "start_m": [52.0, road_y_offset - 12.0, curb_z], "end_m": [52.0, road_y_offset - 68.0, curb_z], "width_m": 5.0},
            ])
            fabric["stairs_and_ramps"].extend([
                {"id": "s2_mezz_stair_nw", "kind": "public_concourse_stair", "from_m": [-24.0, road_y_offset + 12.0, curb_z], "to_m": [-24.0, road_y_offset + 20.0, mezz_z], "width_m": 4.0},
                {"id": "s2_mezz_ramp_se", "kind": "pedestrian_access_ramp", "from_m": [24.0, road_y_offset - 12.0, curb_z], "to_m": [24.0, road_y_offset - 20.0, mezz_z], "width_m": 4.0},
            ])
            fabric["walkways_and_overpasses"].append({
                "id": "s2_pedestrian_overpass_center",
                "start_m": [0.0, road_y_offset - 16.0, mezz_z],
                "end_m": [0.0, road_y_offset + 16.0, mezz_z],
                "width_m": 6.0,
                "surface": "glazed_pedestrian_overpass",
            })
            fabric["viaducts_and_magrails"].append({
                "id": "s2_elevated_highway_viaduct",
                "start_m": [-128.0, road_y_offset + 36.0, base_z + 22.0],
                "end_m": [128.0, road_y_offset + 36.0, base_z + 22.0],
                "lanes": 4,
            })

            # Connected Street Walk-Graph Nodes (sidewalks + crosswalks + alleys + mezzanine overpass + pad!)
            n_sw_w = _add_node("s2_sidewalk_west", "sidewalk", [-48.0, road_y_offset - 10.0, curb_z])
            n_sw_nw = _add_node("s2_sidewalk_nw", "sidewalk", [-32.0, road_y_offset + 10.0, curb_z])
            n_sw_sw = _add_node("s2_sidewalk_sw", "sidewalk", [-32.0, road_y_offset - 10.0, curb_z])
            n_sw_ne = _add_node("s2_sidewalk_ne", "sidewalk", [32.0, road_y_offset + 10.0, curb_z])
            n_sw_se = _add_node("s2_sidewalk_se", "sidewalk", [32.0, road_y_offset - 10.0, curb_z])
            n_alley_nw = _add_node("s2_alley_nw", "side_alley", [-56.0, road_y_offset + 44.0, curb_z])
            n_alley_se = _add_node("s2_alley_se", "side_alley", [52.0, road_y_offset - 44.0, curb_z])
            n_mezz_n = _add_node("s2_mezzanine_n", "mezzanine_walkway", [-20.0, road_y_offset + 16.0, mezz_z])
            n_mezz_s = _add_node("s2_mezzanine_s", "mezzanine_walkway", [20.0, road_y_offset - 16.0, mezz_z])
            n_pad_s2 = _add_node("s2_starport_apron", "pad_approach", [airwell_xy[0] + 32.0, airwell_xy[1], base_z + 0.1])

            _link(tl0_id, n_sw_w, "s2_tl0_to_sidewalk")
            _link(n_sw_w, n_sw_sw, "s2_sidewalk_s_west_run")
            _link(n_sw_sw, n_sw_nw, "s2_crosswalk_west_crossing")
            _link(n_sw_nw, n_sw_ne, "s2_sidewalk_n_boulevard")
            _link(n_sw_sw, n_sw_se, "s2_sidewalk_s_boulevard")
            _link(n_sw_ne, n_sw_se, "s2_crosswalk_east_crossing")
            _link(n_sw_nw, n_alley_nw, "s2_branch_alley_nw")
            _link(n_sw_se, n_alley_se, "s2_branch_alley_se")
            _link(n_sw_nw, n_mezz_n, "s2_stair_to_mezz_n")
            _link(n_mezz_n, n_mezz_s, "s2_overpass_crossing")
            _link(n_mezz_s, n_sw_se, "s2_ramp_from_mezz_s")
            _link(n_sw_ne, n_pad_s2, "s2_walkway_to_starport_apron")
            _link(n_sw_ne, tl1_id, "s2_sidewalk_to_tl1")

            # Stamp continuous road markings, curbs, streetlights, crosswalk beacons, shopfronts & kiosks!
            shop_pool = GRAMMAR_POOLS["shopfronts_s2"][culture]
            stair_s2 = reg.variant_id("mk_stair_flight_4m", culture)
            for rx in (-64.0, -48.0, -32.0, -16.0, 0.0, 16.0, 32.0, 48.0, 64.0):
                # Boulevard center lane markings + drainage curbs on BOTH sidewalks
                _add_inst("mk_taxiway_guide_strip", "s2_road_lane_divider", [rx, road_y_offset, base_z], 0.0)
                _add_inst("mkl_street_drain_curb_4m", "s2_sidewalk_curb_n", [rx, road_y_offset + 8.2, base_z], 0.0)
                _add_inst("mkl_street_drain_curb_4m", "s2_sidewalk_curb_s", [rx, road_y_offset - 8.2, base_z], 180.0)
            for lx in (-48.0, -16.0, 16.0, 48.0):
                _add_inst("mkf_street_lamp_arch_4m", "s2_boulevard_lamp", [lx, road_y_offset + 9.4, curb_z], 180.0)
                _add_inst("mkf_street_lamp_arch_4m", "s2_boulevard_lamp", [lx, road_y_offset - 9.4, curb_z], 0.0)
            # Signalized crosswalk beacons
            for cx in (-32.0, 32.0):
                _add_inst("mkl_crosswalk_beacon_post", "s2_crosswalk_beacon", [cx, road_y_offset + 8.6, curb_z], 180.0)
                _add_inst("mkl_crosswalk_beacon_post", "s2_crosswalk_beacon", [cx, road_y_offset - 8.6, curb_z], 0.0)
            # Densely packed ground-floor shopfronts, kiosks, awnings, vending & holo signage along sidewalks!
            for idx_s, sx_shop in enumerate((-52.0, -24.0, 4.0, 36.0)):
                shop_n = rng.choice(shop_pool)
                shop_s = rng.choice(shop_pool)
                _add_inst(shop_n, "s2_ground_shopfront", [sx_shop, road_y_offset + 18.0, curb_z], 180.0)
                _add_inst(shop_s, "s2_ground_shopfront", [sx_shop + 8.0, road_y_offset - 18.0, curb_z], 0.0)
                kiosk_id = rng.choice(["mkf_street_kiosk_counter_4m", "mkl_vending_dispenser_unit", "mkl_holo_directory_kiosk", "mkl_hologram_ad_pylon_6m"])
                _add_inst(kiosk_id, "s2_sidewalk_kiosk", [sx_shop + 4.0, road_y_offset + 11.4, curb_z], 180.0)
                _add_inst("mkf_awning_membrane_civic_4m", "s2_shop_awning", [sx_shop, road_y_offset + 13.0, curb_z + 3.4], 180.0)
                fabric["shopfronts_and_kiosks"].append({
                    "id": f"s2_shop_{idx_s}",
                    "mesh": shop_n,
                    "pos_m": [sx_shop, road_y_offset + 18.0, curb_z],
                    "kiosk": kiosk_id,
                })
            # Stairs, ramps, pedestrian overpass & elevated multi-lane highway viaduct!
            _add_inst(stair_s2, "s2_mezz_stair", [-24.0, road_y_offset + 12.0, curb_z], 90.0)
            _add_inst(stair_s2, "s2_mezz_stair", [24.0, road_y_offset - 12.0, curb_z], 270.0)
            _add_inst("st2_street_skybridge_arcade_16m", "s2_pedestrian_overpass", [0.0, road_y_offset, mezz_z], 90.0)
            _add_inst("mkf_glass_balustrade_4m", "s2_mezz_balustrade", [-12.0, road_y_offset + 12.0, mezz_z], 180.0)
            _add_inst("mkf_glass_balustrade_4m", "s2_mezz_balustrade", [12.0, road_y_offset - 12.0, mezz_z], 0.0)
            _add_inst("mc6_elevated_maglev_viaduct_64m", "s2_elevated_highway", [-32.0, road_y_offset + 36.0, base_z + 22.0], 0.0)
            _add_inst("mc6_elevated_maglev_viaduct_64m", "s2_elevated_highway", [32.0, road_y_offset + 36.0, base_z + 22.0], 0.0)

        elif stratum == 1:
            # --- STRATUM 1 (Z = +54 m): INDUSTRIAL SUB-DECK & FREIGHT INFRASTRUCTURE ---
            # Elevated freight mag-rails, heavy grated steel catwalks, pipe-choked service corridors & sorting bays!
            catwalk_z = base_z + 7.2
            mag_id = rng.choice(["cg1_intermodal_magrail_viaduct_48m", "rf3_ore_conveyor_viaduct_48m", "indc_heavy_transit_viaduct_64m"])
            cat_id = reg.variant_id("mk_catwalk_grate_4m", "industrial_heavy")
            pipe_id = reg.variant_id("mk_pipe_bundle_4m", "industrial_heavy")
            stair_id = reg.variant_id("mk_stair_flight_4m", "industrial_heavy")
            truss_id = reg.variant_id("mk_warren_truss_4m", "industrial_heavy")

            fabric["viaducts_and_magrails"].append({
                "id": "s1_freight_magrail_trunk",
                "start_m": [-128.0, road_y_offset, base_z + 10.8],
                "end_m": [128.0, road_y_offset, base_z + 10.8],
                "mesh": mag_id,
            })
            fabric["walkways_and_overpasses"].extend([
                {"id": "s1_grate_catwalk_north", "start_m": [-80.0, road_y_offset + 12.0, catwalk_z], "end_m": [80.0, road_y_offset + 12.0, catwalk_z], "width_m": 4.0, "surface": "steel_grate_catwalk"},
                {"id": "s1_service_pipe_corridor", "start_m": [-80.0, road_y_offset - 12.0, base_z], "end_m": [80.0, road_y_offset - 12.0, base_z], "width_m": 6.0, "surface": "industrial_steel_deck"},
            ])
            fabric["stairs_and_ramps"].append({
                "id": "s1_catwalk_access_stair",
                "kind": "industrial_grate_stair",
                "from_m": [-28.0, road_y_offset - 12.0, base_z],
                "to_m": [-28.0, road_y_offset + 12.0, catwalk_z],
                "width_m": 3.0,
            })

            n_svc_w = _add_node("s1_service_corridor_w", "service_corridor", [-44.0, road_y_offset - 12.0, base_z + 0.08])
            n_svc_e = _add_node("s1_service_corridor_e", "service_corridor", [44.0, road_y_offset - 12.0, base_z + 0.08])
            n_cat_w = _add_node("s1_catwalk_west", "grate_catwalk", [-36.0, road_y_offset + 12.0, catwalk_z + 0.08])
            n_cat_e = _add_node("s1_catwalk_east", "grate_catwalk", [36.0, road_y_offset + 12.0, catwalk_z + 0.08])
            n_sort = _add_node("s1_sorting_bay_dock", "sorting_bay", [0.0, road_y_offset - 36.0, base_z + 0.08])

            _link(tl0_id, n_svc_w, "s1_tl0_to_service_corridor")
            _link(n_svc_w, n_svc_e, "s1_pipe_corridor_spine")
            _link(n_svc_w, n_cat_w, "s1_stair_to_catwalk_w")
            _link(n_cat_w, n_cat_e, "s1_upper_grate_catwalk")
            _link(n_cat_e, n_svc_e, "s1_stair_down_catwalk_e")
            _link(n_svc_w, n_sort, "s1_service_to_sorting_bay")
            _link(n_svc_e, tl1_id, "s1_service_to_tl1")

            for mx in (-48.0, 0.0, 48.0):
                _add_inst(mag_id, "s1_freight_magrail", [mx, road_y_offset, base_z + 10.8], 0.0)
            for cx in (-48.0, -32.0, -16.0, 0.0, 16.0, 32.0, 48.0):
                _add_inst(cat_id, "s1_maint_catwalk", [cx, road_y_offset + 12.0, catwalk_z], 0.0)
                _add_inst("mk_safety_rail_4m", "s1_catwalk_rail", [cx, road_y_offset + 10.2, catwalk_z], 0.0)
                _add_inst(pipe_id, "s1_service_pipe_run", [cx, road_y_offset - 15.0, base_z + 4.0], 0.0)
            _add_inst(stair_id, "s1_catwalk_stair", [-28.0, road_y_offset, base_z], 90.0)
            _add_inst(stair_id, "s1_catwalk_stair", [28.0, road_y_offset, base_z], 270.0)
            _add_inst(truss_id, "s1_overhead_gantry_truss", [0.0, road_y_offset - 12.0, base_z + 10.8], 0.0)
            _add_inst("mkl_transformer_substation_4m", "s1_substation", [-12.0, road_y_offset - 18.0, base_z], 0.0)
            _add_inst("cg1_automated_container_vault_44m", "s1_sorting_vault", [0.0, road_y_offset - 44.0, base_z], 0.0)

        else:
            # --- STRATUM 0 (Z = 0 m): SEEDY NEON UNDERWORLD LABYRINTH ---
            # Continuous wet grated/asphalt alleys, stepped ramps, sunken cantinas, black-market
            # stalls, flickering neon signs, overhead steam pipes & sunken smuggler docking pit!
            cat_z = base_z + 5.2
            cat_fs = reg.variant_id("mk_catwalk_grate_4m", "frontier_salvage")
            stair_fs = reg.variant_id("mk_stair_flight_4m", "frontier_salvage")
            pipe_fs = reg.variant_id("mk_pipe_bundle_4m", "frontier_salvage")
            pipe_ih = reg.variant_id("mk_pipe_bundle_4m", "industrial_heavy")

            fabric["alleys"].extend([
                {"id": "s0_neon_main_alley", "start_m": [-96.0, road_y_offset, base_z], "end_m": [96.0, road_y_offset, base_z], "width_m": 10.0, "surface": "wet_grated_asphalt"},
                {"id": "s0_back_alley_north", "start_m": [-24.0, road_y_offset + 6.0, base_z], "end_m": [-24.0, road_y_offset + 52.0, base_z], "width_m": 4.5, "surface": "wet_storm_grate"},
                {"id": "s0_back_alley_south", "start_m": [20.0, road_y_offset - 6.0, base_z], "end_m": [20.0, road_y_offset - 52.0, base_z], "width_m": 4.5, "surface": "wet_storm_grate"},
            ])
            fabric["sidewalks"].extend([
                {"id": "s0_alley_curb_l", "start_m": [-80.0, road_y_offset + 5.5, base_z + 0.18], "end_m": [80.0, road_y_offset + 5.5, base_z + 0.18], "width_m": 2.5},
                {"id": "s0_alley_curb_r", "start_m": [-80.0, road_y_offset - 5.5, base_z + 0.18], "end_m": [80.0, road_y_offset - 5.5, base_z + 0.18], "width_m": 2.5},
            ])
            fabric["stairs_and_ramps"].extend([
                {"id": "s0_stepped_alley_ramp_w", "kind": "narrow_stepped_ramp", "from_m": [-32.0, road_y_offset + 5.5, base_z], "to_m": [-32.0, road_y_offset + 12.0, cat_z], "width_m": 3.0},
                {"id": "s0_smuggler_pit_ramp", "kind": "sunken_pit_ramp", "from_m": [airwell_xy[0] - 18.0, airwell_xy[1], base_z], "to_m": [airwell_xy[0] - 8.0, airwell_xy[1], base_z - 0.6], "width_m": 4.0},
            ])
            fabric["walkways_and_overpasses"].append({
                "id": "s0_salvage_skywalk",
                "start_m": [-16.0, road_y_offset - 8.0, cat_z],
                "end_m": [-16.0, road_y_offset + 8.0, cat_z],
                "width_m": 3.2,
                "surface": "rusted_salvage_catwalk",
            })

            n_al_w = _add_node("s0_alley_west", "underworld_alley", [-40.0, road_y_offset, base_z + 0.08])
            n_al_c = _add_node("s0_alley_market_hub", "underworld_alley", [0.0, road_y_offset, base_z + 0.08])
            n_al_e = _add_node("s0_alley_east", "underworld_alley", [40.0, road_y_offset, base_z + 0.08])
            n_al_n = _add_node("s0_back_alley_n", "narrow_alley", [-24.0, road_y_offset + 34.0, base_z + 0.08])
            n_al_s = _add_node("s0_back_alley_s", "narrow_alley", [20.0, road_y_offset - 34.0, base_z + 0.08])
            n_cat_s0 = _add_node("s0_salvage_catwalk", "elevated_catwalk", [-16.0, road_y_offset + 8.0, cat_z + 0.08])
            n_pit = _add_node("s0_smuggler_pit_entry", "pad_approach", [airwell_xy[0], airwell_xy[1], base_z + 0.1])

            _link(tl0_id, n_al_w, "s0_tl0_to_alley")
            _link(n_al_w, n_al_c, "s0_main_neon_alley_w")
            _link(n_al_c, n_al_e, "s0_main_neon_alley_e")
            _link(n_al_w, n_al_n, "s0_branch_alley_north")
            _link(n_al_e, n_al_s, "s0_branch_alley_south")
            _link(n_al_w, n_cat_s0, "s0_stepped_ramp_to_catwalk")
            _link(n_cat_s0, n_al_c, "s0_catwalk_bridge_down")
            _link(n_al_c, n_pit, "s0_alley_to_smuggler_pit")
            _link(n_al_e, tl1_id, "s0_alley_to_tl1")

            for ax in (-48.0, -32.0, -16.0, 0.0, 16.0, 32.0, 48.0):
                _add_inst("mkf_storm_drain_curb_4m", "s0_wet_alley_curb", [ax, road_y_offset + 5.2, base_z], 0.0)
                _add_inst("mk_int_grate_trench_4m", "s0_floor_grate_drain", [ax, road_y_offset, base_z], 0.0)
                _add_inst(pipe_fs if (int(ax) % 32 == 0) else pipe_ih, "s0_overhead_steam_pipe", [ax, road_y_offset - 6.0, base_z + 4.4], 0.0)
            # Crowded black-market vendor stalls, cantina fronts, awnings & flickering neon blade signs!
            for idx_m, mx in enumerate((-36.0, -12.0, 12.0, 36.0)):
                stall_id = "mkf_cantina_bar_module_4m" if idx_m % 2 == 0 else "mkf_street_kiosk_counter_4m"
                _add_inst(stall_id, "s0_market_stall", [mx, road_y_offset + 7.4, base_z], 180.0)
                _add_inst("mkf_catenary_awning_4m", "s0_stall_awning", [mx, road_y_offset + 6.4, base_z + 3.2], 180.0)
                _add_inst("mkf_neon_blade_sign_unit", "s0_neon_sign", [mx + 2.0, road_y_offset + 5.6, base_z + 3.8], 0.0)
                _add_inst("mkf_neon_blade_sign_unit", "s0_neon_sign", [mx - 2.0, road_y_offset - 5.6, base_z + 4.0], 180.0)
                fabric["shopfronts_and_kiosks"].append({
                    "id": f"s0_stall_{idx_m}",
                    "mesh": stall_id,
                    "pos_m": [mx, road_y_offset + 7.4, base_z],
                })
            _add_inst(stair_fs, "s0_stepped_ramp", [-32.0, road_y_offset + 6.5, base_z], 90.0)
            _add_inst(cat_fs, "s0_elevated_catwalk", [-16.0, road_y_offset + 6.5, cat_z], 0.0)
            _add_inst("mkf_skywalk_timber_steel_4m", "s0_alley_overpass", [-16.0, road_y_offset, cat_z], 90.0)
            _add_inst("sh3_canyon_suspension_bridge_24m", "s0_high_alley_bridge", [8.0, road_y_offset, base_z + 9.6], 90.0)

        return {
            "fabric": fabric,
            "nodes": nodes,
            "edges": edges,
            "walk_paths": walk_paths,
            "instances": instances,
        }

    def _synthesize_stratum_interior_graph(
        self,
        stratum: int,
        base_z: float,
        turbolift_xy: list[tuple[float, float]],
        rng: random.Random,
        block_culture: str,
    ) -> dict[str, Any]:
        """Generates a BFS-verified connected multi-room walkable interior on the 4.0 m x 3.6 m grid."""
        reg = self.registry
        programs = STRATUM_ROOM_PROGRAMS[stratum]
        num_rooms = rng.randint(4, 7)
        chosen_progs = [rng.choice(programs) for _ in range(num_rooms)]
        if len(programs) >= 3:
            chosen_progs[0] = programs[0]
            chosen_progs[1] = programs[1]
            chosen_progs[2] = programs[2]
            rng.shuffle(chosen_progs)

        tx, ty = turbolift_xy[0]
        anchor_x = round((tx + (16.0 if tx < 0 else -16.0)) / GRID_M) * GRID_M
        anchor_y = round((ty + (12.0 if ty < 0 else -12.0)) / GRID_M) * GRID_M

        nodes: dict[str, dict[str, Any]] = {}
        edges: list[tuple[str, str]] = []
        enterable: dict[str, dict[str, Any]] = {}
        walk_paths: list[dict[str, Any]] = []
        interior_instances: list[dict[str, Any]] = []

        lobby_id = f"s{stratum}_turbolift_lobby"
        nodes[lobby_id] = {
            "id": lobby_id,
            "stratum": stratum,
            "kind": "turbolift_lobby",
            "pos_m": [tx, ty, round(base_z + 0.08, 2)],
        }
        if len(turbolift_xy) > 1:
            t2x, t2y = turbolift_xy[1]
            lobby2_id = f"s{stratum}_turbolift_lobby_b"
            nodes[lobby2_id] = {
                "id": lobby2_id,
                "stratum": stratum,
                "kind": "turbolift_lobby",
                "pos_m": [t2x, t2y, round(base_z + 0.08, 2)],
            }
            edges.append((lobby_id, lobby2_id))
            walk_paths.append({
                "name": f"s{stratum}_sky_concourse_spine",
                "closed": False,
                "points": [
                    [tx, ty, round(base_z + 0.08, 2)],
                    [round((tx + t2x) * 0.5, 2), round((ty + t2y) * 0.5, 2), round(base_z + 0.08, 2)],
                    [t2x, t2y, round(base_z + 0.08, 2)],
                ],
            })

        occupied_cells: set[tuple[int, int]] = {(0, 0)}
        frontier: list[tuple[int, int, str]] = [(0, 0, lobby_id)]
        room_cells: dict[tuple[int, int], str] = {}

        dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        for r_idx, prog in enumerate(chosen_progs):
            parent_cx, parent_cy, parent_node = rng.choice(frontier)
            rng.shuffle(dirs)
            placed = None
            for dx, dy in dirs:
                nc = (parent_cx + dx, parent_cy + dy)
                if nc not in occupied_cells:
                    placed = nc
                    break
            if placed is None:
                placed = (r_idx + 1, 0 if r_idx % 2 == 0 else 1)
                while placed in occupied_cells:
                    placed = (placed[0] + 1, placed[1])
            occupied_cells.add(placed)

            rw = rng.choice([8.0, 12.0, 16.0])
            rd = rng.choice([8.0, 12.0])
            storeys = 2 if (stratum >= 2 and rng.random() < 0.45) else 1
            rx = anchor_x + placed[0] * 16.0
            ry = anchor_y + placed[1] * 16.0
            rz = base_z

            room_id = f"s{stratum}_{prog['use']}_{r_idx}"
            room_culture = prog["culture"] if stratum in (0, 1) else block_culture
            nodes[room_id] = {
                "id": room_id,
                "stratum": stratum,
                "kind": prog["use"],
                "label": prog["label"],
                "pos_m": [round(rx, 2), round(ry, 2), round(rz + 0.08, 2)],
                "size_m": [rw, rd, round(storeys * GRID_H, 2)],
                "culture": room_culture,
            }
            edges.append((parent_node, room_id))
            for dx, dy in dirs:
                nb = (placed[0] + dx, placed[1] + dy)
                if nb in room_cells and rng.random() < 0.35:
                    edges.append((room_id, room_cells[nb]))

            room_cells[placed] = room_id
            frontier.append((placed[0], placed[1], room_id))

            enterable[room_id] = {
                "f": [round(rx - rw * 0.5, 2), round(rx + rw * 0.5, 2)],
                "r": [round(ry - rd * 0.5, 2), round(ry + rd * 0.5, 2)],
                "floor_u": round(rz + 0.08, 2),
                "ceiling_u": round(rz + storeys * GRID_H - 0.14, 2),
                "use": prog["use"],
                "stratum": stratum,
                "front": rng.choice(["n", "s", "e", "w"]),
            }

            p_pos = nodes[parent_node]["pos_m"]
            walk_paths.append({
                "name": f"walk_{parent_node}_to_{room_id}",
                "closed": False,
                "points": [
                    p_pos,
                    [round((p_pos[0] + rx) * 0.5, 2), round((p_pos[1] + ry) * 0.5, 2), round(rz + 0.08, 2)],
                    [round(rx, 2), round(ry, 2), round(rz + 0.08, 2)],
                ],
            })

            door_part = reg.variant_id("mk_int_bulkhead_frame", room_culture)
            wall_part = reg.variant_id("mk_armor_panel_4m", room_culture)
            win_part = reg.variant_id("mk_ballistic_window_4m", room_culture)
            interior_instances.append({
                "part_id": door_part,
                "ue_asset": reg.ue_path(door_part),
                "role": "interior_portal",
                "stratum": stratum,
                "room_id": room_id,
                "pos_m": [round(rx - rw * 0.5, 2), round(ry, 2), round(rz, 2)],
                "yaw_deg": 90.0,
            })
            interior_instances.append({
                "part_id": wall_part,
                "ue_asset": reg.ue_path(wall_part),
                "role": "interior_envelope",
                "stratum": stratum,
                "room_id": room_id,
                "pos_m": [round(rx, 2), round(ry + rd * 0.5, 2), round(rz, 2)],
                "yaw_deg": 0.0,
            })
            interior_instances.append({
                "part_id": win_part,
                "ue_asset": reg.ue_path(win_part),
                "role": "interior_viewport",
                "stratum": stratum,
                "room_id": room_id,
                "pos_m": [round(rx + rw * 0.5, 2), round(ry, 2), round(rz, 2)],
                "yaw_deg": 270.0,
            })

            if storeys >= 2:
                stair_part = reg.variant_id("mk_stair_flight_4m", room_culture)
                catwalk_part = reg.variant_id("mk_catwalk_grate_4m", room_culture)
                interior_instances.append({
                    "part_id": stair_part,
                    "ue_asset": reg.ue_path(stair_part),
                    "role": "interior_stair",
                    "stratum": stratum,
                    "room_id": room_id,
                    "pos_m": [round(rx - rw * 0.25, 2), round(ry - rd * 0.25, 2), round(rz, 2)],
                    "yaw_deg": 0.0,
                })
                interior_instances.append({
                    "part_id": catwalk_part,
                    "ue_asset": reg.ue_path(catwalk_part),
                    "role": "interior_mezzanine",
                    "stratum": stratum,
                    "room_id": room_id,
                    "pos_m": [round(rx, 2), round(ry - rd * 0.25, 2), round(rz + GRID_H, 2)],
                    "yaw_deg": 0.0,
                })
                walk_paths.append({
                    "name": f"stair_{room_id}",
                    "closed": False,
                    "points": [
                        [round(rx - rw * 0.25, 2), round(ry - rd * 0.25, 2), round(rz + 0.08, 2)],
                        [round(rx - rw * 0.25, 2), round(ry - rd * 0.25 + 2.0, 2), round(rz + GRID_H * 0.5 + 0.08, 2)],
                        [round(rx - rw * 0.25, 2), round(ry - rd * 0.25 + 4.0, 2), round(rz + GRID_H + 0.08, 2)],
                    ],
                })

            for p_i, raw_prop in enumerate(rng.sample(prog["props"], min(3, len(prog["props"])))):
                prop_id = reg.variant_id(raw_prop, room_culture)
                ox = (p_i - 1) * 2.4
                oy = ((p_i % 2) * 2 - 1) * 1.8
                interior_instances.append({
                    "part_id": prop_id,
                    "ue_asset": reg.ue_path(prop_id),
                    "role": "interior_prop",
                    "stratum": stratum,
                    "room_id": room_id,
                    "pos_m": [round(rx + ox, 2), round(ry + oy, 2), round(rz, 2)],
                    "yaw_deg": float(rng.choice([0, 90, 180, 270])),
                })

        return {
            "stratum": stratum,
            "nodes": nodes,
            "edges": edges,
            "enterable": enterable,
            "walk_paths": walk_paths,
            "instances": interior_instances,
        }

    def generate_block(
        self,
        *,
        face: int | None = None,
        u: float | None = None,
        v: float | None = None,
        lat: float | None = None,
        lon: float | None = None,
    ) -> dict[str, Any]:
        """Deterministically generates a complete 256 m x 256 m 4-stratum city super-block."""
        t0 = time.perf_counter()
        reg = self.registry

        if lat is not None and lon is not None:
            unit_dir = lat_lon_to_direction(lat, lon)
            face, u, v = direction_to_face_uv(unit_dir)
        elif face is not None and u is not None and v is not None:
            face = int(face) % 6
            u = max(-1.0, min(1.0, float(u)))
            v = max(-1.0, min(1.0, float(v)))
            unit_dir = face_uv_to_direction(face, u, v)
            lat, lon = direction_to_lat_lon(unit_dir)
        else:
            raise ValueError("Provide either (face, u, v) or (lat, lon).")

        n_face, n_level, nx, ny = node_containing(unit_dir, S2_LEVEL)
        node_key = pack_node_id(n_face, n_level, nx, ny)
        tangent = build_tangent_frame(n_face, u, v)

        max_cell = (1 << S2_LEVEL) - 1
        on_u_seam = (nx == 0) or (nx == max_cell) or abs(u) > 0.996
        on_v_seam = (ny == 0) or (ny == max_cell) or abs(v) > 0.996
        if on_u_seam and on_v_seam:
            seam_role = "tri_face_shield_citadel"
        elif on_u_seam or on_v_seam:
            seam_role = "seam_boulevard_mega_wall"
        else:
            seam_role = "standard_urban_block"

        macro = self.sample_macro_district(unit_dir)
        block_seed = _hash_u64(self.planet_seed, node_key, macro["archetype_id"])
        rng = random.Random(block_seed)

        culture = macro["culture"]
        street_topology = rng.choice(STREET_TOPOLOGIES)

        # 2 Express Vertical Turbolift Towers connecting Z = 0m <-> 54m <-> 140m <-> 300m
        tl_offsets = rng.choice([
            [(-44.0, -44.0), (44.0, 44.0)],
            [(-48.0, 28.0), (48.0, -28.0)],
            [(-28.0, -48.0), (28.0, 48.0)],
            [(-40.0, 0.0), (40.0, 0.0)],
        ])
        turbolifts: list[dict[str, Any]] = []
        modular_instances: list[dict[str, Any]] = []

        for tl_i, (tlx, tly) in enumerate(tl_offsets):
            stops = [STRATUM_Z[0], STRATUM_Z[1], STRATUM_Z[2], STRATUM_Z[3]]
            turbolifts.append({
                "id": f"turbolift_{tl_i}",
                "pos_xy_m": [tlx, tly],
                "stops_z_m": stops,
                "speed_mps": 18.0,
                "interact_class": "ASpaceTurboliftActor",
                "mesh": reg.ue_path("mkl_glass_elevator_car_4m"),
            })
            for s_idx, sz in enumerate(stops):
                modular_instances.append({
                    "part_id": "mkl_glass_elevator_car_4m",
                    "ue_asset": reg.ue_path("mkl_glass_elevator_car_4m"),
                    "role": "turbolift_car",
                    "stratum": s_idx,
                    "pos_m": [tlx, tly, sz],
                    "yaw_deg": 0.0,
                })
                collar_id = reg.variant_id("mk_corner_bumper_4m", "core_luxury" if s_idx >= 2 else "industrial_heavy")
                modular_instances.append({
                    "part_id": collar_id,
                    "ue_asset": reg.ue_path(collar_id),
                    "role": "turbolift_shaft_frame",
                    "stratum": s_idx,
                    "pos_m": [tlx + 2.4, tly + 2.4, sz],
                    "yaw_deg": 0.0,
                })

        # Open-Sky Air-Shaft Flight Well (100-120 m clear flight canyon straight from sky to Z=0!)
        airwell_xy = rng.choice([(0.0, 0.0), (0.0, 32.0), (-32.0, 0.0), (32.0, 0.0)])
        airwell_radius_m = rng.choice([42.0, 48.0, 56.0])

        # S3 Building Plots (32 m pitch) adapted smoothly to inscribed orthogonal span
        half_span = min(112.0, tangent["inscribed_orthogonal_span_m"] * 0.45)
        coords = [c for c in (-96.0, -64.0, -32.0, 0.0, 32.0, 64.0, 96.0) if abs(c) <= half_span]

        stratum_counts = {0: 0, 1: 0, 2: 0, 3: 0}
        plot_tokens: list[str] = []
        skybridge_count = 0

        for px in coords:
            for py in coords:
                dist_well = math.hypot(px - airwell_xy[0], py - airwell_xy[1])
                if dist_well < airwell_radius_m:
                    continue

                # Reserve continuous boulevard & alley corridors
                if street_topology == "cruciform_boulevard" and (abs(px) < 16.0 or abs(py) < 16.0):
                    continue
                if street_topology == "canyon_split_avenue" and abs(px) < 20.0:
                    continue
                if street_topology == "twin_viaduct_trench" and abs(abs(py) - 32.0) < 10.0:
                    continue

                plot_yaw = float(rng.choice([0, 90, 180, 270]))
                if seam_role == "seam_boulevard_mega_wall" and (abs(px) >= 96.0 or abs(py) >= 96.0):
                    wall_id = "indc_perimeter_blast_seawall_64m" if culture in ("industrial_heavy", "military_heavy") else "mac_battered_arcology_wall_28m"
                    modular_instances.append({
                        "part_id": wall_id,
                        "ue_asset": reg.ue_path(wall_id),
                        "role": "seam_mega_wall",
                        "stratum": 2,
                        "pos_m": [px, py, STRATUM_Z[2]],
                        "yaw_deg": 0.0 if abs(py) >= 96.0 else 90.0,
                    })
                    stratum_counts[2] += 1

                # Stratum 0: Underworld Structure + Salvage Pipe Trim
                s0_podium = rng.choice(GRAMMAR_POOLS["podiums"]["frontier_salvage"])
                s0_trim = reg.variant_id(rng.choice(["mk_pipe_bundle_4m", "mk_hvac_louver_bay_4m", "mk_armor_panel_4m"]), "frontier_salvage")
                modular_instances.append({
                    "part_id": s0_podium,
                    "ue_asset": reg.ue_path(s0_podium),
                    "role": "stratum0_underworld_structure",
                    "stratum": 0,
                    "pos_m": [px, py, STRATUM_Z[0]],
                    "yaw_deg": plot_yaw,
                })
                modular_instances.append({
                    "part_id": s0_trim,
                    "ue_asset": reg.ue_path(s0_trim),
                    "role": "stratum0_micro_trim",
                    "stratum": 0,
                    "pos_m": [px + 6.0, py - 6.0, STRATUM_Z[0] + 3.6],
                    "yaw_deg": plot_yaw,
                })
                stratum_counts[0] += 2

                # Stratum 1: Industrial Sub-Deck Core + Truss
                s1_mod = rng.choice(GRAMMAR_POOLS["podiums"]["industrial_heavy"])
                s1_trim = reg.variant_id(rng.choice(["mk_warren_truss_4m", "mk_pipe_bundle_4m", "mk_hvac_louver_bay_4m"]), "industrial_heavy")
                modular_instances.append({
                    "part_id": s1_mod,
                    "ue_asset": reg.ue_path(s1_mod),
                    "role": "stratum1_subdeck_core",
                    "stratum": 1,
                    "pos_m": [px, py, STRATUM_Z[1]],
                    "yaw_deg": plot_yaw,
                })
                modular_instances.append({
                    "part_id": s1_trim,
                    "ue_asset": reg.ue_path(s1_trim),
                    "role": "stratum1_infra_truss",
                    "stratum": 1,
                    "pos_m": [px - 8.0, py, STRATUM_Z[1] + 14.4],
                    "yaw_deg": plot_yaw,
                })
                stratum_counts[1] += 2

                # Stratum 2: Mid-Civic Commercial Podium + Street Hardware
                s2_podium = rng.choice(GRAMMAR_POOLS["podiums"][culture])
                s2_detail = rng.choice(["mkl_hologram_ad_pylon_6m", "mkl_holo_directory_kiosk", "mkl_street_drain_curb_4m", "mkf_street_lamp_arch_4m"])
                modular_instances.append({
                    "part_id": s2_podium,
                    "ue_asset": reg.ue_path(s2_podium),
                    "role": "stratum2_civic_podium",
                    "stratum": 2,
                    "pos_m": [px, py, STRATUM_Z[2]],
                    "yaw_deg": plot_yaw,
                })
                modular_instances.append({
                    "part_id": s2_detail,
                    "ue_asset": reg.ue_path(s2_detail),
                    "role": "stratum2_civic_prop",
                    "stratum": 2,
                    "pos_m": [px + 10.0, py + 10.0, STRATUM_Z[2]],
                    "yaw_deg": plot_yaw,
                })
                stratum_counts[2] += 2

                # Stratum 3: Unified Sky-Heights Spire Carapace (Shaft x Crown x Seam)
                if rng.random() < (0.55 + 0.35 * macro["density"]):
                    shaft_id = rng.choice(GRAMMAR_POOLS["shafts"][culture])
                    crown_id = rng.choice(GRAMMAR_POOLS["crowns"][culture])
                    seam_id = reg.variant_id(
                        rng.choice(["mk_maint_balcony_4m", "mk_ballistic_window_4m", "mk_comms_dish_assembly", "mk_floodlight_bank"]),
                        culture,
                    )
                    h_frac = rng.uniform(0.55, 1.0)
                    spire_top_z = round(min(900.0, STRATUM_Z[3] + (macro["max_spire_height_m"] - 260.0) * h_frac), 1)
                    spire_top_z = max(STRATUM_Z[3] + 48.0, spire_top_z)

                    modular_instances.append({
                        "part_id": shaft_id,
                        "ue_asset": reg.ue_path(shaft_id),
                        "role": "stratum3_spire_shaft",
                        "stratum": 3,
                        "pos_m": [px, py, STRATUM_Z[3]],
                        "yaw_deg": plot_yaw,
                        "height_envelope_m": spire_top_z,
                    })
                    modular_instances.append({
                        "part_id": crown_id,
                        "ue_asset": reg.ue_path(crown_id),
                        "role": "stratum3_spire_crown",
                        "stratum": 3,
                        "pos_m": [px, py, round(spire_top_z - 24.0, 1)],
                        "yaw_deg": float((int(plot_yaw) + rng.choice([0, 90])) % 360),
                    })
                    modular_instances.append({
                        "part_id": seam_id,
                        "ue_asset": reg.ue_path(seam_id),
                        "role": "stratum3_facade_seam",
                        "stratum": 3,
                        "pos_m": [px + 12.0, py, round(STRATUM_Z[3] + 18.0, 1)],
                        "yaw_deg": plot_yaw,
                    })
                    stratum_counts[3] += 3

                    if rng.random() < 0.28 and skybridge_count < 8:
                        bridge_id = rng.choice(GRAMMAR_POOLS["skybridges"][culture])
                        bridge_z = rng.choice([STRATUM_Z[2] + 18.0, STRATUM_Z[3] + 24.0, STRATUM_Z[3] + 72.0])
                        modular_instances.append({
                            "part_id": bridge_id,
                            "ue_asset": reg.ue_path(bridge_id),
                            "role": "skybridge_viaduct",
                            "stratum": 2 if bridge_z < 280.0 else 3,
                            "pos_m": [px + 16.0, py, bridge_z],
                            "yaw_deg": float(rng.choice([0, 90])),
                        })
                        skybridge_count += 1

                    plot_tokens.append(f"{px:.0f},{py:.0f}:{s0_podium}:{s1_mod}:{s2_podium}:{shaft_id}:{crown_id}:{spire_top_z:.0f}:{plot_yaw:.0f}")

        # Multi-Stratum Ship Landing Pads (Strata 0, 2, 3)
        pads = [
            {
                "name": "pad_s0_underworld_smuggler_pit",
                "stratum": 0,
                "centre": [airwell_xy[0], airwell_xy[1], STRATUM_Z[0] + 0.1],
                "nose": [1.0, 0.0, 0.0],
                "size_m": [28.0, 28.0],
                "clear_height_m": 900.0,
                "mesh": reg.ue_path(GRAMMAR_POOLS["pads"][0][0]),
                "note": "Sunken smuggler docking pit at the floor of the open-sky vertical air-shaft well",
            },
            {
                "name": "pad_s2_civic_concourse_apron",
                "stratum": 2,
                "centre": [airwell_xy[0] + 32.0, airwell_xy[1], STRATUM_Z[2] + 0.1],
                "nose": [0.0, 1.0, 0.0],
                "size_m": [44.0, 44.0],
                "clear_height_m": 420.0,
                "mesh": reg.ue_path(GRAMMAR_POOLS["pads"][2][0]),
                "note": "Mid-level public starport concourse landing apron linked directly to boulevard sidewalks",
            },
            {
                "name": "pad_s3_luxury_vip_skypad",
                "stratum": 3,
                "centre": [airwell_xy[0] - 32.0, airwell_xy[1], STRATUM_Z[3] + 12.0],
                "nose": [-1.0, 0.0, 0.0],
                "size_m": [48.0, 48.0],
                "clear_height_m": 600.0,
                "mesh": reg.ue_path(GRAMMAR_POOLS["pads"][3][0]),
                "note": "Cantilevered luxury VIP skyport pad connected via ceremonial stairs & ramps to sky-plaza",
            },
        ]
        for pad in pads:
            pad_pid = pad["mesh"].split(".")[-1]
            modular_instances.append({
                "part_id": pad_pid,
                "ue_asset": pad["mesh"],
                "role": "landing_pad",
                "stratum": pad["stratum"],
                "pos_m": pad["centre"],
                "yaw_deg": 0.0,
            })

        # Synthesize Unified 4-Stratum Street Fabric + Interior Floor-Plan Graphs + Express Turbolift Links
        all_nodes: dict[str, dict[str, Any]] = {}
        all_edges: list[tuple[str, str]] = []
        enterable: dict[str, dict[str, Any]] = {}
        walk_paths: list[dict[str, Any]] = []
        street_network_by_stratum: dict[str, Any] = {}
        street_counts = {
            "roads": 0,
            "sidewalks": 0,
            "alleys": 0,
            "crosswalks": 0,
            "stairs_and_ramps": 0,
            "walkways_and_overpasses": 0,
            "shopfronts_and_kiosks": 0,
            "viaducts_and_magrails": 0,
        }

        for s_idx in (0, 1, 2, 3):
            g_int = self._synthesize_stratum_interior_graph(s_idx, STRATUM_Z[s_idx], tl_offsets, rng, culture)
            all_nodes.update(g_int["nodes"])
            all_edges.extend(g_int["edges"])
            enterable.update(g_int["enterable"])
            walk_paths.extend(g_int["walk_paths"])
            modular_instances.extend(g_int["instances"])
            stratum_counts[s_idx] += len(g_int["instances"])

            g_st = self._synthesize_stratum_street_fabric(
                s_idx, STRATUM_Z[s_idx], street_topology, culture, tl_offsets, airwell_xy, g_int["nodes"], rng
            )
            all_nodes.update(g_st["nodes"])
            all_edges.extend(g_st["edges"])
            walk_paths.extend(g_st["walk_paths"])
            modular_instances.extend(g_st["instances"])
            stratum_counts[s_idx] += len(g_st["instances"])
            street_network_by_stratum[f"stratum_{s_idx}"] = g_st["fabric"]
            for k in street_counts:
                street_counts[k] += len(g_st["fabric"][k])

        # Vertical Express Turbolift Shaft edges (0 <-> 1 <-> 2 <-> 3)
        for s_idx in (0, 1, 2):
            all_edges.append((f"s{s_idx}_turbolift_lobby", f"s{s_idx + 1}_turbolift_lobby"))
            if f"s{s_idx}_turbolift_lobby_b" in all_nodes and f"s{s_idx + 1}_turbolift_lobby_b" in all_nodes:
                all_edges.append((f"s{s_idx}_turbolift_lobby_b", f"s{s_idx + 1}_turbolift_lobby_b"))

        # BFS Walkability + Street Network + Vertical Turbolift Connectivity Verification
        adj: dict[str, list[str]] = {nid: [] for nid in all_nodes}
        for a, b in all_edges:
            if a in adj and b in adj:
                adj[a].append(b)
                adj[b].append(a)

        start_node = "s0_turbolift_lobby"
        visited: set[str] = {start_node}
        q: deque[str] = deque([start_node])
        while q:
            cur = q.popleft()
            for nxt in adj[cur]:
                if nxt not in visited:
                    visited.add(nxt)
                    q.append(nxt)

        fully_connected = (len(visited) == len(all_nodes)) and all(
            f"s{s}_turbolift_lobby" in visited for s in (0, 1, 2, 3)
        )

        # Verify 100% of referenced UE asset paths exist in modular_master_registry.json
        all_ue_paths = [inst["ue_asset"] for inst in modular_instances]
        valid_count, invalid_paths = reg.verify_paths(all_ue_paths)

        # Fast deterministic block + street + interior combinatorial fingerprint
        fp_hash = hashlib.sha256()
        fp_hash.update(f"{macro['archetype_id']}|{seam_role}|{street_topology}|{tl_offsets}|{airwell_xy}|".encode("utf-8"))
        fp_hash.update(";".join(plot_tokens).encode("utf-8"))
        fp_hash.update(b"|")
        fp_hash.update(",".join(sorted(enterable.keys())).encode("utf-8"))
        fingerprint = fp_hash.hexdigest()[:24]

        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        return {
            "schema": "spacegame_modular_site_v2",
            "generator_version": "ecumenopolis_phase2_street_fabric",
            "name": f"ecumenopolis_f{n_face}_x{nx}_y{ny}",
            "title": f"Coruscant // {macro['archetype_name']} Sector {n_face}-{nx:04d}-{ny:04d}",
            "kind": "ecumenopolis_superblock",
            "wealth": macro["wealth"],
            "seed": block_seed,
            "in_orbit": False,
            "planet_coords": {
                "radius_m": PLANET_RADIUS_M,
                "face": n_face,
                "level": n_level,
                "x": nx,
                "y": ny,
                "packed_node_id": f"0x{node_key:016x}",
                "u": round(u, 6),
                "v": round(v, 6),
                "lat_deg": round(lat, 5),
                "lon_deg": round(lon, 5),
                "seam_role": seam_role,
                "tangent_frame": tangent,
            },
            "macro_district": macro,
            "street_topology": street_topology,
            "street_network": street_network_by_stratum,
            "air_shaft_well": {
                "center_xy_m": list(airwell_xy),
                "clear_radius_m": airwell_radius_m,
                "z_range_m": [0.0, 900.0],
            },
            "bounds": {
                "min_m": [-128.0, -128.0, -4.0],
                "max_m": [128.0, 128.0, macro["max_spire_height_m"]],
            },
            "strata_summary": {
                "stratum_0_underworld": {"z_m": [0.0, 45.0], "instances": stratum_counts[0]},
                "stratum_1_industrial_subdeck": {"z_m": [45.0, 140.0], "instances": stratum_counts[1]},
                "stratum_2_mid_civic_concourse": {"z_m": [140.0, 280.0], "instances": stratum_counts[2]},
                "stratum_3_luxury_sky_heights": {"z_m": [280.0, macro["max_spire_height_m"]], "instances": stratum_counts[3]},
            },
            "turbolifts": turbolifts,
            "sky_lanes": macro["sky_lanes"],
            "pads": pads,
            "approach": {
                "point": [airwell_xy[0] - 420.0, airwell_xy[1] - 280.0, 520.0],
                "facing": [0.81, 0.54, -0.22],
                "note": "High-altitude corridor dive into open-sky air-shaft well and VIP sky-pad",
            },
            "player_spots": {
                "arrivals_luxury_pad": {
                    "point": [airwell_xy[0] - 24.0, airwell_xy[1], STRATUM_Z[3] + 12.1],
                    "facing": [1.0, 0.0, 0.0],
                    "note": "Stratum 3 Luxury VIP Sky-Pad terraced arrival walkway",
                },
                "arrivals_civic_boulevard": {
                    "point": [-32.0, -10.0, STRATUM_Z[2] + 0.25],
                    "facing": [1.0, 0.0, 0.0],
                    "note": "Stratum 2 Mid-Level Civic Boulevard curbed sidewalk & crosswalk",
                },
                "arrivals_industrial_catwalk": {
                    "point": [-36.0, 12.0, STRATUM_Z[1] + 7.28],
                    "facing": [1.0, 0.0, 0.0],
                    "note": "Stratum 1 Industrial Sub-Deck steel maintenance catwalk",
                },
                "arrivals_underworld_alley": {
                    "point": [-24.0, 0.0, STRATUM_Z[0] + 0.1],
                    "facing": [1.0, 0.0, 0.0],
                    "note": "Stratum 0 Seedy Neon Underworld wet alley approaching smuggler pit",
                },
            },
            "enterable": enterable,
            "walk_paths": walk_paths,
            "interior_graph": {
                "node_count": len(all_nodes),
                "edge_count": len(all_edges),
                "reachable_from_s0_lobby": len(visited),
                "fully_connected_all_4_strata": fully_connected,
                "nodes": all_nodes,
                "edges": all_edges,
            },
            "modular_instances": modular_instances,
            "counts": {
                "total_instances": len(modular_instances),
                "unique_mesh_assets": len(set(all_ue_paths)),
                "enterable_rooms": len(enterable),
                "walk_paths": len(walk_paths),
                "skybridges": skybridge_count,
                "landing_pads": len(pads),
                "turbolifts": len(turbolifts),
                "street_fabric": street_counts,
            },
            "verification": {
                "fingerprint_sha256_24": fingerprint,
                "valid_registry_paths": valid_count,
                "invalid_registry_paths": len(invalid_paths),
                "invalid_path_samples": invalid_paths[:5],
                "walkable_graph_connected": fully_connected,
                "generation_ms": round(elapsed_ms, 3),
            },
            "views": [
                {"name": "luxury_sky_heights", "eye": [-96.0, -96.0, 336.0], "target": [0.0, 0.0, 312.0], "lens": 28.0},
                {"name": "midlevel_avenue_shops", "eye": [-52.0, -36.0, 146.0], "target": [18.0, 14.0, 152.0], "lens": 24.0},
                {"name": "underworld_alley", "eye": [-28.0, -18.0, 2.2], "target": [16.0, 10.0, 8.0], "lens": 22.0},
                {"name": "vertical_canyon_strata", "eye": [-118.0, -142.0, 390.0], "target": [0.0, 120.0, 145.0], "lens": 22.0},
            ],
            "notes": [
                "Generated deterministically by Tools/sites/ecumenopolis_gen.py (Phase 2 Multi-Level Street Fabric)",
                "100% verified /Game/Art/Modular/... Nanite assets from modular_master_registry.json",
                "Continuous multi-level urban ground (roads, sidewalks, alleys, shopfronts, crosswalks, stairs, ramps, walkways, viaducts) across all 4 strata",
            ],
        }


# ---------------------------------------------------------------------------
# Combinatorial Diversity Audit (--audit N)
# ---------------------------------------------------------------------------
def verify_atlas_orbit_ground_coupling(gen: EcumenopolisGenerator) -> dict[str, Any]:
    """Queries EVERY single region in `coruscant_macro_atlas.json` (48 Hubs + 12 Works Basins + 6 Tether Ports)
    at its exact `(lat_deg, lon_deg)` through `gen.sample_macro_district(...)` and verifies 100.0% 1-to-1
    Orbit <-> Descent <-> Ground coupling!"""
    total = len(gen.atlas_regions)
    exact_id_matches = 0
    exact_arch_matches = 0
    mismatches: list[dict[str, Any]] = []
    by_category: dict[str, dict[str, int]] = {}

    for _rdir, _rrad, reg in gen.atlas_regions:
        lat_d = float(reg["lat_deg"])
        lon_d = float(reg["lon_deg"])
        cat = str(reg.get("category", "unknown"))
        by_category.setdefault(cat, {"total": 0, "matched": 0})
        by_category[cat]["total"] += 1

        sampled = gen.sample_macro_district(lat_lon_to_direction(lat_d, lon_d))
        id_ok = sampled["atlas_region_id"] == reg["id"]
        arch_ok = sampled["archetype_id"] == reg["archetype"]
        if id_ok:
            exact_id_matches += 1
        if arch_ok:
            exact_arch_matches += 1
        if id_ok and arch_ok:
            by_category[cat]["matched"] += 1
        else:
            mismatches.append({
                "expected_id": reg["id"],
                "got_id": sampled["atlas_region_id"],
                "expected_arch": reg["archetype"],
                "got_arch": sampled["archetype_id"],
                "lat_deg": lat_d,
                "lon_deg": lon_d,
            })

    return {
        "atlas_path": str(gen.atlas_path.relative_to(REPO_ROOT)) if gen.atlas_path.is_relative_to(REPO_ROOT) else str(gen.atlas_path),
        "atlas_sha256": gen.atlas_sha256,
        "atlas_regions_checked": total,
        "exact_region_id_matches": exact_id_matches,
        "exact_archetype_matches": exact_arch_matches,
        "orbit_ground_coupling_pct": round(100.0 * exact_id_matches / max(1, total), 3),
        "by_category": by_category,
        "mismatches": mismatches[:10],
    }


def run_audit(gen: EcumenopolisGenerator, count: int, seed: int = 2026) -> dict[str, Any]:
    rng = random.Random(seed)
    fingerprints: set[str] = set()
    archetype_hist: dict[str, int] = {}
    seam_hist: dict[str, int] = {}
    latencies_ms: list[float] = []
    total_instances = 0
    total_valid_paths = 0
    total_invalid_paths = 0
    connected_blocks = 0
    unique_meshes_seen: set[str] = set()
    total_rooms = 0
    total_walk_nodes = 0
    total_walk_paths = 0

    for i in range(count):
        if i < 12:
            face = i % 6
            u = 0.999 if (i % 2 == 0) else rng.uniform(-0.95, 0.95)
            v = rng.uniform(-0.95, 0.95) if (i % 2 == 0) else -0.999
            block = gen.generate_block(face=face, u=u, v=v)
        elif i < 20:
            face = i % 6
            u = 0.999 if (i & 1) else -0.999
            v = 0.999 if (i & 2) else -0.999
            block = gen.generate_block(face=face, u=u, v=v)
        else:
            z = rng.uniform(-1.0, 1.0)
            lat = math.degrees(math.asin(z))
            lon = rng.uniform(-180.0, 180.0)
            block = gen.generate_block(lat=lat, lon=lon)

        ver = block["verification"]
        fingerprints.add(ver["fingerprint_sha256_24"])
        arch = block["macro_district"]["archetype_id"]
        archetype_hist[arch] = archetype_hist.get(arch, 0) + 1
        sr = block["planet_coords"]["seam_role"]
        seam_hist[sr] = seam_hist.get(sr, 0) + 1
        latencies_ms.append(ver["generation_ms"])
        total_instances += block["counts"]["total_instances"]
        total_valid_paths += ver["valid_registry_paths"]
        total_invalid_paths += ver["invalid_registry_paths"]
        if ver["walkable_graph_connected"]:
            connected_blocks += 1
        total_rooms += block["counts"]["enterable_rooms"]
        total_walk_nodes += block["interior_graph"]["node_count"]
        total_walk_paths += block["counts"]["walk_paths"]
        for inst in block["modular_instances"]:
            unique_meshes_seen.add(inst["ue_asset"])

    latencies_ms.sort()
    avg_ms = sum(latencies_ms) / max(1, len(latencies_ms))
    p95_ms = latencies_ms[int(len(latencies_ms) * 0.95)]
    max_ms = latencies_ms[-1]
    atlas_coupling = verify_atlas_orbit_ground_coupling(gen)

    return {
        "samples_audited": count,
        "unique_block_fingerprints": len(fingerprints),
        "uniqueness_pct": round(100.0 * len(fingerprints) / max(1, count), 3),
        "registry_paths_checked": total_valid_paths + total_invalid_paths,
        "registry_paths_valid_pct": round(100.0 * total_valid_paths / max(1, total_valid_paths + total_invalid_paths), 3),
        "invalid_registry_paths": total_invalid_paths,
        "walkable_4_stratum_connected_blocks": connected_blocks,
        "walkable_connected_pct": round(100.0 * connected_blocks / max(1, count), 3),
        "atlas_orbit_ground_coupling": atlas_coupling,
        "avg_generation_ms": round(avg_ms, 3),
        "p95_generation_ms": round(p95_ms, 3),
        "max_generation_ms": round(max_ms, 3),
        "under_5ms_avg_target": avg_ms < 5.0,
        "under_5ms_p95_target": p95_ms < 5.0,
        "avg_instances_per_block": round(total_instances / max(1, count), 1),
        "avg_enterable_rooms_per_block": round(total_rooms / max(1, count), 1),
        "avg_unified_walk_nodes_per_block": round(total_walk_nodes / max(1, count), 1),
        "avg_walk_paths_per_block": round(total_walk_paths / max(1, count), 1),
        "distinct_registry_meshes_exercised": len(unique_meshes_seen),
        "archetype_distribution": dict(sorted(archetype_hist.items())),
        "seam_role_distribution": dict(sorted(seam_hist.items())),
    }


# ---------------------------------------------------------------------------
# Phase 3: Multi-Sector Coruscant World Manifest (16 Distinct Playable Sectors)
# ---------------------------------------------------------------------------
CORUSCANT_16_SECTORS: list[dict[str, Any]] = [
    {
        "sector_id": "coruscant_sec_01",
        "display_name": "Imperial Concord Senate Plaza",
        "subtitle": "Executive Diplomatic Spire District",
        "target_archetype": "imperial_senate_core",
        "preferred_face": 0,
        "seam_mode": "interior",
        "featured_stratum": 3,
        "faction": "Concord Senate",
        "danger_level": "low_patrolled",
        "recommended_spawn": "arrivals_luxury_pad",
        "description": "Sunlit pearl-ceramic and champagne-gold monumental capitol spires linked by ceremonial sky-terraces and grand glass turbolift shafts.",
    },
    {
        "sector_id": "coruscant_sec_02",
        "display_name": "Orbital Tether Starport Alpha",
        "subtitle": "Primary Intermodal Orbital Spaceport",
        "target_archetype": "intermodal_orbital_tether_port",
        "preferred_face": 1,
        "seam_mode": "interior",
        "featured_stratum": 2,
        "faction": "Orbital Port Authority",
        "danger_level": "regulated",
        "recommended_spawn": "arrivals_civic_boulevard",
        "description": "Colossal aerospace titanium starport concourses, heavy freight aprons, and high-altitude orbital approach traffic corridors.",
    },
    {
        "sector_id": "coruscant_sec_03",
        "display_name": "Grand Commercial Concourse",
        "subtitle": "Mid-Level Boulevard & Transit Exchange",
        "target_archetype": "commercial_grand_concourse",
        "preferred_face": 2,
        "seam_mode": "interior",
        "featured_stratum": 2,
        "faction": "Core Trade Guilds",
        "danger_level": "low",
        "recommended_spawn": "arrivals_civic_boulevard",
        "description": "Bustling four-lane hover-cab boulevards, sidewalk cafes, glazed mezzanine overpasses, and express vertical glass turbolifts.",
    },
    {
        "sector_id": "coruscant_sec_04",
        "display_name": "Corporate Foundry Works",
        "subtitle": "Heavy Industrial Smelter & Reactor Basin",
        "target_archetype": "industrial_foundry_basin",
        "preferred_face": 3,
        "seam_mode": "interior",
        "featured_stratum": 1,
        "faction": "Works Foundry Syndicate",
        "danger_level": "medium_industrial",
        "recommended_spawn": "arrivals_industrial_catwalk",
        "description": "Brutalist foundry megapyramids, fiery exhaust vents, elevated freight mag-rails, and pipe-choked reactor sub-decks.",
    },
    {
        "sector_id": "coruscant_sec_05",
        "display_name": "Deep Underworld Level 1313",
        "subtitle": "Subterranean Neon Smuggler Labyrinth",
        "target_archetype": "old_quarter_bazaar_canyon",
        "preferred_face": 4,
        "seam_mode": "interior",
        "featured_stratum": 0,
        "faction": "Unaligned Syndicates",
        "danger_level": "high_lawless",
        "recommended_spawn": "arrivals_underworld_alley",
        "description": "Rain-slicked neon alley canyons beneath kilometer-high ventilation shafts, crowded with cantinas, black-market stalls, and sunken smuggler docking pits.",
    },
    {
        "sector_id": "coruscant_sec_06",
        "display_name": "Sky-Spire Financial District",
        "subtitle": "High-Altitude Corporate Trading Towers",
        "target_archetype": "financial_spire_belt",
        "preferred_face": 5,
        "seam_mode": "interior",
        "featured_stratum": 3,
        "faction": "Galactic Banking Consortium",
        "danger_level": "low_corporate_sec",
        "recommended_spawn": "arrivals_luxury_pad",
        "description": "Razor-thin blue-steel and obsidian-glass airfoil skyscrapers knit together by triple-stacked VIP skybridges and express speeder streams.",
    },
    {
        "sector_id": "coruscant_sec_07",
        "display_name": "Aegis Defense Bastion Citadel",
        "subtitle": "Planetary Garrison & Air-Defense Sector",
        "target_archetype": "military_defense_bastion",
        "preferred_face": 0,
        "seam_mode": "interior",
        "featured_stratum": 3,
        "faction": "Planetary Defense Fleet",
        "danger_level": "restricted_military",
        "recommended_spawn": "arrivals_luxury_pad",
        "description": "Fortified ERA-armored command bunkers, carrier-arm hangar monoliths, and heavily patrolled restricted flight lanes.",
    },
    {
        "sector_id": "coruscant_sec_08",
        "display_name": "Solstice Arcology Terraces",
        "subtitle": "Stepped Residential Megablock Plateau",
        "target_archetype": "residential_arcology_terrace",
        "preferred_face": 1,
        "seam_mode": "interior",
        "featured_stratum": 2,
        "faction": "Civic Housing Authority",
        "danger_level": "low",
        "recommended_spawn": "arrivals_civic_boulevard",
        "description": "Warm limestone and titanium stepped residential arcologies with multi-tier hab apartments, trauma clinics, and sunlit pedestrian walkways.",
    },
    {
        "sector_id": "coruscant_sec_09",
        "display_name": "Meridian Seam-Boulevard Exchange",
        "subtitle": "Great-Circle Planetary Super-Artery Wall",
        "target_archetype": None,
        "preferred_face": 2,
        "seam_mode": "seam_edge",
        "featured_stratum": 2,
        "faction": "Planetary Transit Directorate",
        "danger_level": "regulated",
        "recommended_spawn": "arrivals_civic_boulevard",
        "description": "Monumental 120m-wide cubemap seam super-artery flanked by battered retaining mega-walls and multi-altitude maglev transit viaducts.",
    },
    {
        "sector_id": "coruscant_sec_10",
        "display_name": "Polar Shield-Gate Tri-Face Citadel",
        "subtitle": "Octahedral Orbital Shield-Generator Hub",
        "target_archetype": None,
        "preferred_face": 4,
        "seam_mode": "tri_corner",
        "featured_stratum": 3,
        "faction": "Planetary Defense Fleet",
        "danger_level": "restricted_citadel",
        "recommended_spawn": "arrivals_luxury_pad",
        "description": "Iconic tri-face planetary shield-generator citadel resolving three converging continental Seam-Boulevards into an armored orbital hub.",
    },
    {
        "sector_id": "coruscant_sec_11",
        "display_name": "Chancery Diplomatic Spire Row",
        "subtitle": "Embassy Skybridges & Senatorial Villas",
        "target_archetype": "imperial_senate_core",
        "preferred_face": 3,
        "seam_mode": "interior",
        "featured_stratum": 3,
        "faction": "Diplomatic Corps",
        "danger_level": "low_patrolled",
        "recommended_spawn": "arrivals_luxury_pad",
        "description": "Embassy towers crowned with sweeping ceramic sails and cantilevered private arrival decks overlooking a 500m illuminated canyon.",
    },
    {
        "sector_id": "coruscant_sec_12",
        "display_name": "Deep-Core Smelter Trench",
        "subtitle": "Sub-Deck Geothermal Ore Refinery",
        "target_archetype": "industrial_foundry_basin",
        "preferred_face": 5,
        "seam_mode": "interior",
        "featured_stratum": 1,
        "faction": "Core Extraction Combine",
        "danger_level": "medium_hazard",
        "recommended_spawn": "arrivals_industrial_catwalk",
        "description": "Soot-stained industrial gorge packed with plasma-bore headframes, heavy sorting warehouses, and glowing amber furnace manifolds.",
    },
    {
        "sector_id": "coruscant_sec_13",
        "display_name": "Starlight Maglev Transit Hub",
        "subtitle": "Express Inter-Continental Terminal",
        "target_archetype": "commercial_grand_concourse",
        "preferred_face": 0,
        "seam_mode": "interior",
        "featured_stratum": 2,
        "faction": "Planetary Transit Directorate",
        "danger_level": "low",
        "recommended_spawn": "arrivals_civic_boulevard",
        "description": "High-throughput illuminated civic concourse linking six stacked maglev viaduct tiers with customs exchanges and vertical glass elevators.",
    },
    {
        "sector_id": "coruscant_sec_14",
        "display_name": "Rust-Market Salvage Canyon",
        "subtitle": "Lower-Level Chop-Shops & Scrap Bazaar",
        "target_archetype": "old_quarter_bazaar_canyon",
        "preferred_face": 1,
        "seam_mode": "interior",
        "featured_stratum": 0,
        "faction": "Scavenger Guilds",
        "danger_level": "high_contested",
        "recommended_spawn": "arrivals_underworld_alley",
        "description": "Deep stepped bazaar canyon draped in catenary awnings, salvaged hull ribs, unlicensed ship chop-shops, and neon noodle stalls.",
    },
    {
        "sector_id": "coruscant_sec_15",
        "display_name": "Vanguard Fleet Carrier Bastion",
        "subtitle": "Heavy Cruiser Drydock & Orbital Battery",
        "target_archetype": "military_defense_bastion",
        "preferred_face": 2,
        "seam_mode": "interior",
        "featured_stratum": 2,
        "faction": "Planetary Defense Fleet",
        "danger_level": "restricted_military",
        "recommended_spawn": "arrivals_civic_boulevard",
        "description": "Armored naval drydock superstructure featuring dual 144m carrier docking arms, blast seawalls, and tactical operations centers.",
    },
    {
        "sector_id": "coruscant_sec_16",
        "display_name": "High-Orbit Freight Tether South",
        "subtitle": "Southern Hemisphere Bulk Cargo Anchor",
        "target_archetype": "intermodal_orbital_tether_port",
        "preferred_face": 5,
        "seam_mode": "interior",
        "featured_stratum": 3,
        "faction": "Orbital Port Authority",
        "danger_level": "regulated",
        "recommended_spawn": "arrivals_luxury_pad",
        "description": "Southern hemisphere orbital elevator anchor surrounded by automated container vaults, port cranes, and continuous starship freight streams.",
    },
]


def count_non_finite_floats(obj: Any) -> int:
    """Recursively verifies zero NaN or Inf floating-point values exist in any JSON structure."""
    if isinstance(obj, float):
        return 0 if math.isfinite(obj) else 1
    if isinstance(obj, dict):
        return sum(count_non_finite_floats(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return sum(count_non_finite_floats(v) for v in obj)
    return 0


def _find_sector_coord(
    gen: EcumenopolisGenerator,
    spec: dict[str, Any],
    used_nodes: set[int],
    search_idx: int,
) -> tuple[int, float, float]:
    """Deterministically resolves a genuine planetary `(face, u, v)` coordinate matching the
    sector's exact archetype or cubemap seam/tri-face landmark role."""
    seam_mode = spec.get("seam_mode", "interior")
    pref_face = int(spec.get("preferred_face", search_idx % 6))

    if seam_mode == "tri_corner":
        for face in (pref_face, (pref_face + 1) % 6, 0, 1, 2, 3, 4, 5):
            for su in (0.9992, -0.9992):
                for sv in (0.9992, -0.9992):
                    d = face_uv_to_direction(face, su, sv)
                    nf, nl, nx, ny = node_containing(d, S2_LEVEL)
                    key = pack_node_id(nf, nl, nx, ny)
                    if key not in used_nodes:
                        return face, su, sv

    if seam_mode == "seam_edge":
        for face in (pref_face, (pref_face + 1) % 6, 0, 1, 2, 3, 4, 5):
            for step in range(24):
                v_cand = -0.78 + (step / 23.0) * 1.56
                u_cand = 0.9992 if (step % 2 == 0) else -0.9992
                d = face_uv_to_direction(face, u_cand, v_cand)
                nf, nl, nx, ny = node_containing(d, S2_LEVEL)
                key = pack_node_id(nf, nl, nx, ny)
                if key not in used_nodes:
                    return face, u_cand, v_cand

    target_arch = spec.get("target_archetype")
    # Phase 4: First look for an exact Shared-Atlas Hub / Works Basin / Tether Spaceport matching
    # this sector's archetype on `preferred_face`, then across any face, so every flagship sector
    # sits directly on a real orbital-map landmark!
    if target_arch is not None:
        face_order = [pref_face] + [f for f in range(6) if f != pref_face]
        for want_face in face_order:
            for r_dir, _r_rad, reg in gen.atlas_regions:
                if reg.get("archetype") != target_arch:
                    continue
                f_reg, u_reg, v_reg = direction_to_face_uv(r_dir)
                if f_reg != want_face:
                    continue
                # Keep interior sectors away from seam edges unless explicitly seam/corner
                if abs(u_reg) > 0.94 or abs(v_reg) > 0.94:
                    continue
                nf, nl, nx, ny = node_containing(r_dir, S2_LEVEL)
                key = pack_node_id(nf, nl, nx, ny)
                if key not in used_nodes:
                    return f_reg, round(u_reg, 6), round(v_reg, 6)

    rng = random.Random(gen.planet_seed ^ (search_idx * 7919 + 1337))
    # Fallback search across face grid if all exact atlas centers were already assigned
    face_order = [pref_face] + [f for f in range(6) if f != pref_face]
    for face in face_order:
        for _ in range(420):
            u_cand = round(rng.uniform(-0.86, 0.86), 5)
            v_cand = round(rng.uniform(-0.86, 0.86), 5)
            d = face_uv_to_direction(face, u_cand, v_cand)
            macro = gen.sample_macro_district(d)
            if target_arch is None or macro["archetype_id"] == target_arch:
                nf, nl, nx, ny = node_containing(d, S2_LEVEL)
                key = pack_node_id(nf, nl, nx, ny)
                if key not in used_nodes:
                    return face, u_cand, v_cand

    raise RuntimeError(f"Could not find planetary coordinate for sector {spec['sector_id']} ({target_arch})")


def generate_world_manifest(
    gen: EcumenopolisGenerator,
    out_dir: Path,
) -> dict[str, Any]:
    """Generates 16 distinct, deterministically seeded, 100% BFS-connected & registry-validated
    Coruscant playable sector manifests (`coruscant_sec_01..16.json`) + `coruscant_world_manifest.json`."""
    t_all = time.perf_counter()
    out_dir.mkdir(parents=True, exist_ok=True)

    used_nodes: set[int] = set()
    fingerprints: set[str] = set()
    faces_covered: set[int] = set()
    archetypes_covered: set[str] = set()
    cultures_covered: set[str] = set()
    sector_summaries: list[dict[str, Any]] = []
    sector_dirs: list[tuple[float, float, float]] = []

    total_instances = 0
    total_valid_paths = 0
    total_invalid_paths = 0
    total_non_finite = 0
    total_rooms = 0
    connected_count = 0
    unique_meshes: set[str] = set()

    for idx, spec in enumerate(CORUSCANT_16_SECTORS, start=1):
        face, u, v = _find_sector_coord(gen, spec, used_nodes, idx)
        block = gen.generate_block(face=face, u=u, v=v)
        pcoords = block["planet_coords"]
        node_key = int(pcoords["packed_node_id"], 16)
        used_nodes.add(node_key)
        u_dir = face_uv_to_direction(face, u, v)
        sector_dirs.append(u_dir)

        # Enrich block with Phase 4 Shared-Atlas Sector Identity & Multi-Sector Metadata
        sid = spec["sector_id"]
        block["generator_version"] = "ecumenopolis_phase4_shared_atlas"
        block["name"] = sid
        block["title"] = f"Coruscant // {spec['display_name']}"
        block["sector_metadata"] = {
            "sector_id": sid,
            "sector_index": idx,
            "display_name": spec["display_name"],
            "subtitle": spec["subtitle"],
            "featured_stratum": spec["featured_stratum"],
            "faction": spec["faction"],
            "danger_level": spec["danger_level"],
            "recommended_spawn_spot": spec["recommended_spawn"],
            "description": spec["description"],
            "atlas_region_id": block["macro_district"]["atlas_region_id"],
            "atlas_region_name": block["macro_district"]["atlas_region_name"],
            "atlas_region_category": block["macro_district"]["atlas_region_category"],
            "atlas_sha256": gen.atlas_sha256,
            "macro_atlas": "Content/Places/coruscant_macro_atlas.json",
            "world_manifest": "Content/Places/coruscant_world_manifest.json",
        }
        block["notes"].append(
            f"Phase 4 Shared-Atlas Sector {idx:02d}/16 ({spec['display_name']} -> {block['macro_district']['atlas_region_id']}) coupled 1-to-1 to coruscant_macro_atlas.json"
        )

        # Strict Per-Sector Validation: 0 invalid registry paths, 0 NaNs/Infs, 100% 4-stratum BFS connected!
        nf_count = count_non_finite_floats(block)
        ver = block["verification"]
        ver["non_finite_floats"] = nf_count
        total_non_finite += nf_count
        total_instances += block["counts"]["total_instances"]
        total_valid_paths += ver["valid_registry_paths"]
        total_invalid_paths += ver["invalid_registry_paths"]
        total_rooms += block["counts"]["enterable_rooms"]
        if ver["walkable_graph_connected"]:
            connected_count += 1
        fingerprints.add(ver["fingerprint_sha256_24"])
        faces_covered.add(pcoords["face"])
        archetypes_covered.add(block["macro_district"]["archetype_id"])
        cultures_covered.add(block["macro_district"]["culture"])
        for inst in block["modular_instances"]:
            unique_meshes.add(inst["ue_asset"])

        sec_path = out_dir / f"{sid}.json"
        with sec_path.open("w", encoding="utf-8") as fh:
            json.dump(block, fh, indent=2, allow_nan=False)

        sector_summaries.append({
            "sector_id": sid,
            "sector_index": idx,
            "display_name": spec["display_name"],
            "subtitle": spec["subtitle"],
            "manifest_path": f"Content/Places/{sid}.json",
            "archetype_id": block["macro_district"]["archetype_id"],
            "archetype_name": block["macro_district"]["archetype_name"],
            "atlas_region_id": block["macro_district"]["atlas_region_id"],
            "atlas_region_name": block["macro_district"]["atlas_region_name"],
            "atlas_region_category": block["macro_district"]["atlas_region_category"],
            "atlas_angular_dist_deg": block["macro_district"]["atlas_angular_dist_deg"],
            "on_super_artery": block["macro_district"]["on_super_artery"],
            "culture": block["macro_district"]["culture"],
            "palette": block["macro_district"]["palette"],
            "featured_stratum": spec["featured_stratum"],
            "faction": spec["faction"],
            "danger_level": spec["danger_level"],
            "recommended_spawn_spot": spec["recommended_spawn"],
            "wealth": block["wealth"],
            "max_spire_height_m": block["macro_district"]["max_spire_height_m"],
            "street_topology": block["street_topology"],
            "planet_coords": {
                "face": pcoords["face"],
                "level": pcoords["level"],
                "x": pcoords["x"],
                "y": pcoords["y"],
                "packed_node_id": pcoords["packed_node_id"],
                "u": pcoords["u"],
                "v": pcoords["v"],
                "lat_deg": pcoords["lat_deg"],
                "lon_deg": pcoords["lon_deg"],
                "seam_role": pcoords["seam_role"],
            },
            "counts": {
                "total_instances": block["counts"]["total_instances"],
                "unique_mesh_assets": block["counts"]["unique_mesh_assets"],
                "enterable_rooms": block["counts"]["enterable_rooms"],
                "walk_nodes": block["interior_graph"]["node_count"],
                "walk_paths": block["counts"]["walk_paths"],
                "landing_pads": block["counts"]["landing_pads"],
                "turbolifts": block["counts"]["turbolifts"],
            },
            "validation": {
                "fingerprint_sha256_24": ver["fingerprint_sha256_24"],
                "valid_registry_paths": ver["valid_registry_paths"],
                "invalid_registry_paths": ver["invalid_registry_paths"],
                "walkable_graph_connected": ver["walkable_graph_connected"],
                "non_finite_floats": nf_count,
                "generation_ms": ver["generation_ms"],
            },
        })

    # Build Inter-Sector Express Planetary Sky-Corridors (each sector linked to its 3 nearest planetary neighbors!)
    corridors: list[dict[str, Any]] = []
    seen_pairs: set[tuple[int, int]] = set()
    for i in range(len(sector_summaries)):
        dists = []
        for j in range(len(sector_summaries)):
            if i == j:
                continue
            ang = math.acos(max(-1.0, min(1.0, _dot(sector_dirs[i], sector_dirs[j]))))
            dists.append((ang, j))
        dists.sort()
        neighbors = []
        for ang, j in dists[:3]:
            dist_km = round(ang * PLANET_RADIUS_M / 1000.0, 1)
            neighbors.append({"sector_id": sector_summaries[j]["sector_id"], "distance_km": dist_km})
            pair = (min(i, j), max(i, j))
            if pair not in seen_pairs:
                seen_pairs.add(pair)
                corridors.append({
                    "from": sector_summaries[pair[0]]["sector_id"],
                    "to": sector_summaries[pair[1]]["sector_id"],
                    "great_circle_km": dist_km,
                    "cruise_altitude_m": 620.0 if (i + j) % 2 == 0 else 480.0,
                    "corridor_type": "orbital_express_lane" if dist_km > 700.0 else "continental_sky_artery",
                })
        sector_summaries[i]["nearest_transit_links"] = neighbors

    atlas_coupling = verify_atlas_orbit_ground_coupling(gen)
    world_manifest: dict[str, Any] = {
        "schema": "spacegame_planet_world_manifest_v1",
        "generator_version": "ecumenopolis_phase4_shared_atlas",
        "planet": {
            "id": "coruscant",
            "name": "Coruscant",
            "archetype": "Ecumenopolis",
            "seed": gen.planet_seed,
            "radius_m": PLANET_RADIUS_M,
            "surface_area_km2": round(4.0 * math.pi * (PLANET_RADIUS_M / 1000.0) ** 2, 1),
            "quadtree_streaming_level": S2_LEVEL,
            "block_span_m": BLOCK_SPAN_M,
            "shared_macro_atlas": {
                "path": "Content/Places/coruscant_macro_atlas.json",
                "schema": gen.atlas.get("schema", "spacegame_ecumenopolis_macro_atlas_v1"),
                "sha256": gen.atlas_sha256,
                "counts": gen.atlas.get("counts", {}),
            },
            "strata_datums_m": {
                "stratum_0_underworld": STRATUM_Z[0],
                "stratum_1_industrial_subdeck": STRATUM_Z[1],
                "stratum_2_mid_civic_concourse": STRATUM_Z[2],
                "stratum_3_luxury_sky_heights": STRATUM_Z[3],
            },
            "orbital_maps": {
                "albedo_4k": "SourceAssets/generated/cities/ecumenopolis_proto/maps/coruscant_albedo_4k.png",
                "emission_4k": "SourceAssets/generated/cities/ecumenopolis_proto/maps/coruscant_emission_4k.png",
                "orm_4k": "SourceAssets/generated/cities/ecumenopolis_proto/maps/coruscant_orm_4k.png",
                "height_4k": "SourceAssets/generated/cities/ecumenopolis_proto/maps/coruscant_height_4k.png",
                "clouds_4k": "SourceAssets/generated/cities/ecumenopolis_proto/maps/coruscant_clouds_4k.png",
                "manifest": "SourceAssets/generated/cities/ecumenopolis_proto/maps/orbital_maps_manifest.json",
            },
        },
        "sector_count": len(sector_summaries),
        "sectors": sector_summaries,
        "inter_sector_sky_corridors": corridors,
        "validation_summary": {
            "sectors_generated": len(sector_summaries),
            "unique_fingerprints": len(fingerprints),
            "unique_quadtree_nodes": len(used_nodes),
            "cubemap_faces_covered": sorted(faces_covered),
            "archetypes_covered": sorted(archetypes_covered),
            "cultures_covered": sorted(cultures_covered),
            "atlas_orbit_ground_coupling_pct": atlas_coupling["orbit_ground_coupling_pct"],
            "atlas_regions_verified": atlas_coupling["atlas_regions_checked"],
            "atlas_exact_matches": atlas_coupling["exact_region_id_matches"],
            "atlas_sha256": gen.atlas_sha256,
            "total_modular_instances": total_instances,
            "distinct_registry_meshes": len(unique_meshes),
            "total_enterable_rooms": total_rooms,
            "valid_registry_paths": total_valid_paths,
            "invalid_registry_paths": total_invalid_paths,
            "registry_valid_pct": round(100.0 * total_valid_paths / max(1, total_valid_paths + total_invalid_paths), 3),
            "walkable_4_stratum_connected_sectors": connected_count,
            "walkable_connected_pct": round(100.0 * connected_count / max(1, len(sector_summaries)), 3),
            "non_finite_floats": total_non_finite,
            "total_generation_ms": round((time.perf_counter() - t_all) * 1000.0, 2),
        },
    }

    manifest_non_finite = count_non_finite_floats(world_manifest)
    world_manifest["validation_summary"]["manifest_non_finite_floats"] = manifest_non_finite

    manifest_path = out_dir / "coruscant_world_manifest.json"
    with manifest_path.open("w", encoding="utf-8") as fh:
        json.dump(world_manifest, fh, indent=2, allow_nan=False)

    return world_manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="SpaceGame Ecumenopolis Planet-Wide Procedural Generator (Phase 3)")
    parser.add_argument("--seed", type=int, default=42019, help="Planet seed")
    parser.add_argument("--face", type=int, default=None, help="Cubemap face 0..5")
    parser.add_argument("--u", type=float, default=None, help="Face U in [-1, 1]")
    parser.add_argument("--v", type=float, default=None, help="Face V in [-1, 1]")
    parser.add_argument("--lat", type=float, default=None, help="Latitude in [-90, 90]")
    parser.add_argument("--lon", type=float, default=None, help="Longitude in [-180, 180]")
    parser.add_argument("--audit", type=int, default=0, help="Run combinatorial diversity audit over N coordinates")
    parser.add_argument("--generate-world", action="store_true", help="Generate 16 playable sectors + coruscant_world_manifest.json")
    parser.add_argument("--world-dir", type=str, default=str(REPO_ROOT / "Content" / "Places"), help="Directory for multi-sector manifests")
    parser.add_argument("--out", type=str, default=None, help="Output path for single spacegame_modular_site_v2 JSON")
    args = parser.parse_args()

    gen = EcumenopolisGenerator(planet_seed=args.seed)

    if args.audit > 0:
        audit_report = run_audit(gen, args.audit)
        print(json.dumps(audit_report, indent=2))
        if (
            audit_report["uniqueness_pct"] < 100.0
            or audit_report["invalid_registry_paths"] > 0
            or audit_report["walkable_connected_pct"] < 100.0
        ):
            return 2

    if args.generate_world:
        wm = generate_world_manifest(gen, Path(args.world_dir))
        vs = wm["validation_summary"]
        print(json.dumps(vs, indent=2))
        if (
            vs["sectors_generated"] != 16
            or vs["unique_fingerprints"] != 16
            or vs["invalid_registry_paths"] > 0
            or vs["walkable_connected_pct"] < 100.0
            or vs["non_finite_floats"] > 0
            or vs["manifest_non_finite_floats"] > 0
        ):
            return 3

    if args.out is not None or (args.audit == 0 and not args.generate_world):
        if args.face is not None and args.u is not None and args.v is not None:
            block = gen.generate_block(face=args.face, u=args.u, v=args.v)
        else:
            lat = args.lat if args.lat is not None else 14.25
            lon = args.lon if args.lon is not None else -72.80
            block = gen.generate_block(lat=lat, lon=lon)

        out_path = Path(args.out) if args.out else DEFAULT_SLICE_OUT
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w", encoding="utf-8") as fh:
            json.dump(block, fh, indent=2, allow_nan=False)
        print(
            f"[ecumenopolis_gen] Exported {out_path} | "
            f"district={block['macro_district']['archetype_id']} | "
            f"instances={block['counts']['total_instances']} | "
            f"rooms={block['counts']['enterable_rooms']} | "
            f"walk_nodes={block['interior_graph']['node_count']} | "
            f"connected={block['verification']['walkable_graph_connected']} | "
            f"valid_paths={block['verification']['valid_registry_paths']}/{block['counts']['total_instances']} | "
            f"gen={block['verification']['generation_ms']} ms"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
