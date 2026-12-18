#!/usr/bin/env python3
"""Tier-3 Architectural & Prop Wealth/Cleanliness/Seediness/Height Variant Multiplier.

`Tools/sites/city_gen/tier3_variant_multiplier.py`

Composable, deterministic, zero-dependency Python engine that multiplies visual variety
across SpaceGame cities, towns, and outposts by >= 3-4x across 4 orthogonal Tier-3 axes
using ONLY verified Tier-3 Nanite / Tier-1 MicroKit mesh IDs from
`SourceAssets/generated/modular_master_registry.json` and real UE `MI_PBR_*` / native
palette Material Instances from `Content/Materials/PBR/Instances/` — WITHOUT ever
dropping below Tier-3 quality and WITHOUT squashing actor scale (`scale == 1.00`,
zero non-uniform scale).

Four Orthogonal Multiplication Axes (driven by `Content/Data/World/tier3_variant_profiles.json`):
  1. Axis 1 — Height / Story Stacking Variants (1x to 4x stories):
     Clean vertical modular composition matching exact roof-deck elevations and
     progressive upper-story setbacks with unobstructed ground-floor doorways and
     zero overlapping floors (`upper_bottom_z >= lower_top_z`).
  2. Axis 2 — Rooftop Crown & Mechanical Silhouette Variants (6+ distinct archetypes
     per district/biome): HVAC/chiller decks, comms/radar mast clusters, solar/water-tank
     arrays, upscale rooftop pergola/skygardens, salvaged tarp/dish rigs, parapet beacon
     trims, industrial exhaust/davit decks, and desert bazaar shade/cistern terraces.
  3. Axis 3 — Facade Attachment Variants (awnings, balconies, vertical neon/holo signage,
     wall conduits/pipes, canopy overhangs, architectural fins):
     Deterministic per-building facade slots strictly clear of doorways (`>= 3.2 m` clear
     apron), sidewalk vertical headroom (`>= 2.8 m`), neighboring footprints, and pads.
  4. Axis 4 — Wealth / Cleanliness / Seediness Palette & Wear Stratification (5 Tiers):
     `pristine_civic`, `affluent_commercial`, `working_industrial`, `gritty_underworld`,
     `destitute_frontier` mapped to real UE `MI_PBR_*` / native PBR palette overrides with
     strict biome locks (zero Arden neon in Mos Karran; zero Kharis mudbrick in Meridian
     luxury plazas!).

Usage (strictly read-only dry-run audit against existing city JSONs):
    python3 Tools/sites/city_gen/tier3_variant_multiplier.py --dry-run \\
        Content/Places/meridian_v2.json Content/Places/mos_karran_v2.json
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Sequence

# ===========================================================================
# 1. Canonical Paths & Hard Policy Constants
# ===========================================================================
HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parents[2]
REGISTRY_PATH = PROJECT_ROOT / "SourceAssets" / "generated" / "modular_master_registry.json"
PROFILES_PATH = PROJECT_ROOT / "Content" / "Data" / "World" / "tier3_variant_profiles.json"
PBR_INSTANCES_DIR = PROJECT_ROOT / "Content" / "Materials" / "PBR" / "Instances"

ARCHITECTURAL_SHELL_SCALE = 1.0
MIN_DOORWAY_CLEAR_APRON_M = 3.2
TARGET_DOORWAY_CLEAR_APRON_M = 3.4
MIN_SIDEWALK_HEADROOM_M = 2.8
TARGET_SIDEWALK_HEADROOM_M = 2.95
FLOOR_OVERLAP_TOLERANCE_M = 0.01

CANONICAL_WEALTH_TIERS: tuple[str, ...] = (
    "pristine_civic",
    "affluent_commercial",
    "working_industrial",
    "gritty_underworld",
    "destitute_frontier",
)

# Standalone building shell prefixes vs infrastructure/surface exclusions
STANDALONE_BUILDING_PREFIXES: tuple[str, ...] = (
    "mc6_",
    "mc3_",
    "indc_",
    "cdi_",
    "cdi2_",
    "cdi3_",
    "st2_",
    "ard_",
    "hs3_",
    "rf3_",
    "cg1_",
    "m45_",
    "mer_",
    "urb_",
    "kwg_wall_attached_",
    "kwg_wall_exterior_",
    "sh2_salvage_nacelle_bay",
    "sh3_crashed_nacelle_hab",
    "sh3_cantina_vault_shell",
    "sh3_cliff_terrace_bazaar",
    "sh3_bazaar_canopy_vault",
    "sh3_windcatcher_adobe_tower",
    "jv_adobe_tarp_hut",
    "jv_salvage_shelter_shack",
    "jv_tarp_pavilion_market",
    "jv_tarp_canopy_cluster",
)

NON_BUILDING_SUBSTRINGS: tuple[str, ...] = (
    "street",
    "alley",
    "plinth",
    "boulevard",
    "viaduct",
    "onramp",
    "road",
    "plaza_tile",
    "terrace_pad",
    "boardwalk",
    "deckway",
    "junction",
    "quay",
    "seawall",
    "stairs",
    "skywalk",
    "skybridge",
    "apron",
    "_pad_",
    "pad_24m",
    "fence",
    "track",
    "conifer",
    "turret",
    "crane",
    "pier_60m",
    "fuel_coolant_farm",
    "_ramp_",
    "pod_cluster",
    "intersection_plaza",
    "wavebreak",
)

MODULAR_ROOF_TILE_IDS: frozenset[str] = frozenset({
    "fs_roof_dome_4m",
    "fs_roof_terrace_4m",
    "fs_roof_corrugated_shed_4m",
    "sh2_salvage_dome_roof_4m",
})

MODULAR_DOOR_TILE_IDS: frozenset[str] = frozenset({
    "fs_wall_arch_door_4m",
    "sh2_hull_arch_portal_4m",
})


# ===========================================================================
# 2. Data Structures
# ===========================================================================
@dataclass(frozen=True)
class PartRecord:
    part_id: str
    kit_dir: str
    tier: str
    ue_content_folder: str
    bounds_min: tuple[float, float, float]
    bounds_max: tuple[float, float, float]
    triangles: int
    is_interior: bool
    visual_valid: bool

    @property
    def dx(self) -> float:
        return max(0.0, self.bounds_max[0] - self.bounds_min[0])

    @property
    def dy(self) -> float:
        return max(0.0, self.bounds_max[1] - self.bounds_min[1])

    @property
    def dz(self) -> float:
        return max(0.0, self.bounds_max[2] - self.bounds_min[2])

    @property
    def radius_xy(self) -> float:
        return max(0.35, 0.5 * math.hypot(self.dx, self.dy))

    @property
    def ue_asset_path(self) -> str:
        sm = f"SM_{self.part_id}"
        return f"{self.ue_content_folder}/{sm}.{sm}"


@dataclass
class BuildingRecord:
    building_id: str
    base_shell_id: str
    original_palette: str
    x: float
    y: float
    base_z: float
    roof_z: float
    yaw_deg: float
    dx: float
    dy: float
    wall_height_m: float
    instance_indices: list[int]
    is_modular_cluster: bool = False
    is_domed_modular: bool = False
    is_enterable: bool = False
    can_stack_and_crown: bool = True
    source_scale: float = 1.0


@dataclass
class EmittedInstance:
    axis: str  # "axis_1_stack" | "axis_2_crown" | "axis_3_facade"
    building_id: str
    part_id: str
    palette_id: str
    x: float
    y: float
    z: float
    yaw_deg: float
    scale: float
    support_top_z: float
    building_base_z: float
    mesh_bottom_z: float
    mesh_top_z: float
    radius_xy: float


@dataclass
class BuildingVariantAssignment:
    building_id: str
    base_shell_id: str
    original_palette: str
    wealth_tier: str
    assigned_palette_id: str
    requested_stack: str
    actual_stack: str
    stories_total: int
    actual_crown: str
    actual_facade: str
    wealth_sample: float
    seediness_sample: float
    industrial_sample: float
    is_luxury_plaza: bool
    emitted: list[EmittedInstance] = field(default_factory=list)

    @property
    def before_fingerprint(self) -> tuple[str, str]:
        return (self.base_shell_id, self.original_palette)

    @property
    def after_fingerprint(self) -> tuple[str, str, str, str, str]:
        return (
            self.base_shell_id,
            self.assigned_palette_id,
            self.actual_stack,
            self.actual_crown,
            self.actual_facade,
        )


@dataclass
class VariantMultiplicationResult:
    site_name: str
    biome: str
    seed: int
    buildings_total: int
    before_unique_fingerprints: int
    after_unique_fingerprints: int
    multiplication_factor: float
    added_instances_count: int
    normalized_shell_count: int
    assignments: list[BuildingVariantAssignment]
    emitted_instances: list[EmittedInstance]
    injected_palettes: dict[str, dict[str, Any]]
    audit: dict[str, Any]
    augmented_site: dict[str, Any] | None = None

    def summary_dict(self) -> dict[str, Any]:
        tier_counts = Counter(a.wealth_tier for a in self.assignments)
        stack_counts = Counter(a.actual_stack for a in self.assignments)
        crown_counts = Counter(a.actual_crown for a in self.assignments)
        facade_counts = Counter(a.actual_facade for a in self.assignments)
        palette_counts = Counter(a.assigned_palette_id for a in self.assignments)
        return {
            "site_name": self.site_name,
            "biome": self.biome,
            "seed": self.seed,
            "buildings_total": self.buildings_total,
            "before_unique_fingerprints": self.before_unique_fingerprints,
            "after_unique_fingerprints": self.after_unique_fingerprints,
            "multiplication_factor": round(self.multiplication_factor, 3),
            "added_instances_count": self.added_instances_count,
            "normalized_shell_count": self.normalized_shell_count,
            "distinct_wealth_tiers": len(tier_counts),
            "distinct_palettes_used": len(palette_counts),
            "distinct_stacks_used": len(stack_counts),
            "distinct_crowns_used": len([k for k in crown_counts if k != "none"]),
            "distinct_facades_used": len([k for k in facade_counts if k != "none"]),
            "by_wealth_tier": dict(sorted(tier_counts.items())),
            "by_stack": dict(sorted(stack_counts.items())),
            "by_crown": dict(sorted(crown_counts.items())),
            "by_facade": dict(sorted(facade_counts.items())),
            "audit": self.audit,
        }


# ===========================================================================
# 3. Tier-3 Registry & Profile Loader / Validator
# ===========================================================================
class Tier3Registry:
    """Read-only index over `SourceAssets/generated/modular_master_registry.json`."""

    def __init__(self, registry_path: Path = REGISTRY_PATH) -> None:
        self.registry_path = Path(registry_path)
        with self.registry_path.open("r", encoding="utf-8") as fh:
            raw = json.load(fh)
        self.parts: dict[str, PartRecord] = {}
        self.kit_by_part: dict[str, str] = {}
        for kit in raw.get("modular_kits", []):
            kit_dir = str(kit.get("dir_name", ""))
            tier = str(kit.get("tier", ""))
            ue_folder = str(kit.get("ue_content_folder", "/Game/Art/Modular"))
            for p in kit.get("parts", []):
                pid = str(p.get("id", ""))
                if not pid:
                    continue
                bmin = p.get("bounds_min") or [0.0, 0.0, 0.0]
                bmax = p.get("bounds_max") or [0.0, 0.0, 0.0]
                rec = PartRecord(
                    part_id=pid,
                    kit_dir=kit_dir,
                    tier=tier,
                    ue_content_folder=ue_folder,
                    bounds_min=(float(bmin[0]), float(bmin[1]), float(bmin[2])),
                    bounds_max=(float(bmax[0]), float(bmax[1]), float(bmax[2])),
                    triangles=int(p.get("triangles", 0) or 0),
                    is_interior=bool(p.get("is_interior", False)),
                    visual_valid=bool(p.get("visual_valid", True)),
                )
                self.parts[pid] = rec
                self.kit_by_part[pid] = kit_dir

    def has_part(self, part_id: str) -> bool:
        return part_id in self.parts

    def get(self, part_id: str) -> PartRecord:
        return self.parts[part_id]

    def ue_path(self, part_id: str) -> str:
        return self.parts[part_id].ue_asset_path


def load_variant_profiles(profiles_path: Path = PROFILES_PATH) -> dict[str, Any]:
    with Path(profiles_path).open("r", encoding="utf-8") as fh:
        return json.load(fh)


def collect_profile_mesh_ids(profiles: dict[str, Any]) -> set[str]:
    mesh_ids: set[str] = set()
    for stack_spec in profiles.get("axis_1_height_stacks", {}).values():
        for layers in stack_spec.get("biome_layers", {}).values():
            for layer in layers:
                for cand in layer.get("candidates", []):
                    mesh_ids.add(cand["part_id"])
    for crown_spec in profiles.get("axis_2_rooftop_crowns", {}).values():
        for pieces in crown_spec.get("biome_assemblies", {}).values():
            for piece in pieces:
                mesh_ids.add(piece["part_id"])
    for facade_spec in profiles.get("axis_3_facade_attachments", {}).values():
        for pid in facade_spec.get("parts", []):
            mesh_ids.add(pid)
    return mesh_ids


def collect_profile_material_paths(profiles: dict[str, Any]) -> set[str]:
    mats: set[str] = set()
    for tier_spec in profiles.get("axis_4_wealth_wear_tiers", {}).values():
        for pal_list in tier_spec.get("biome_palettes", {}).values():
            for pal in pal_list:
                mo = pal.get("material_override")
                if mo:
                    mats.add(mo)
                for slot_val in pal.get("pbr_slots", {}).values():
                    if slot_val:
                        mats.add(slot_val)
    return mats


def is_mesh_biome_allowed(part_id: str, biome: str, profiles: dict[str, Any]) -> bool:
    lock = profiles.get("biome_locks", {}).get(biome, {})
    for pref in lock.get("forbidden_mesh_prefixes", []):
        if part_id.startswith(pref):
            return False
    if part_id in set(lock.get("forbidden_mesh_ids", [])):
        return False
    return True


def is_emissive_biome_allowed(mat_path: str | None, biome: str, profiles: dict[str, Any]) -> bool:
    if not mat_path:
        return True
    lock = profiles.get("biome_locks", {}).get(biome, {})
    return mat_path not in set(lock.get("forbidden_emissive_materials", []))


def validate_profiles(
    profiles: dict[str, Any],
    registry: Tier3Registry,
    pbr_instances_dir: Path = PBR_INSTANCES_DIR,
) -> dict[str, Any]:
    """Validate all mesh IDs, UE material assets, and biome-lock consistency in profiles."""
    mesh_ids = collect_profile_mesh_ids(profiles)
    missing_meshes = sorted(pid for pid in mesh_ids if not registry.has_part(pid))

    mat_paths = collect_profile_material_paths(profiles)
    missing_materials: list[str] = []
    if pbr_instances_dir.exists():
        for mp in sorted(mat_paths):
            asset_name = mp.rsplit("/", 1)[-1].split(".", 1)[0]
            if not (pbr_instances_dir / f"{asset_name}.uasset").exists():
                missing_materials.append(mp)

    biome_conflicts: list[str] = []
    # Check Axis 1
    for s_name, s_spec in profiles.get("axis_1_height_stacks", {}).items():
        for biome, layers in s_spec.get("biome_layers", {}).items():
            for layer in layers:
                for cand in layer.get("candidates", []):
                    pid = cand["part_id"]
                    if not is_mesh_biome_allowed(pid, biome, profiles):
                        biome_conflicts.append(f"axis_1:{s_name}:{biome}:{pid}")
    # Check Axis 2
    for c_name, c_spec in profiles.get("axis_2_rooftop_crowns", {}).items():
        for biome, pieces in c_spec.get("biome_assemblies", {}).items():
            for piece in pieces:
                pid = piece["part_id"]
                if not is_mesh_biome_allowed(pid, biome, profiles):
                    biome_conflicts.append(f"axis_2:{c_name}:{biome}:{pid}")
    # Check Axis 3
    for f_name, f_spec in profiles.get("axis_3_facade_attachments", {}).items():
        for biome in f_spec.get("allowed_biomes", []):
            for pid in f_spec.get("parts", []):
                if not is_mesh_biome_allowed(pid, biome, profiles):
                    biome_conflicts.append(f"axis_3:{f_name}:{biome}:{pid}")
    # Check Axis 4 emissives
    for t_name, t_spec in profiles.get("axis_4_wealth_wear_tiers", {}).items():
        for biome, pal_list in t_spec.get("biome_palettes", {}).items():
            for pal in pal_list:
                em = pal.get("pbr_slots", {}).get("emissive")
                if not is_emissive_biome_allowed(em, biome, profiles):
                    biome_conflicts.append(f"axis_4:{t_name}:{biome}:{pal['palette_id']}:{em}")

    return {
        "total_mesh_ids": len(mesh_ids),
        "missing_meshes": missing_meshes,
        "total_material_paths": len(mat_paths),
        "missing_materials": missing_materials,
        "biome_conflicts": biome_conflicts,
        "passed": not missing_meshes and not missing_materials and not biome_conflicts,
    }


# ===========================================================================
# 4. Deterministic Hashing & Fast 2D Spatial Hash
# ===========================================================================
def _stable_hash_int(*parts: Any) -> int:
    h = hashlib.blake2b(digest_size=8)
    for part in parts:
        h.update(str(part).encode("utf-8"))
        h.update(b"|")
    return int.from_bytes(h.digest(), "big")


def _stable_unit_float(*parts: Any) -> float:
    return (_stable_hash_int(*parts) % 10_000_000) / 10_000_000.0


def _rotate_xy(lx: float, ly: float, yaw_deg: float) -> tuple[float, float]:
    rad = math.radians(yaw_deg)
    c = math.cos(rad)
    s = math.sin(rad)
    return (lx * c - ly * s, lx * s + ly * c)


class SpatialHash2D:
    """Fast 2D spatial hash grid for doorway aprons, footprints, and overlap checks."""

    def __init__(self, cell_size: float = 12.0) -> None:
        self.cell_size = max(1.0, float(cell_size))
        self._cells: dict[tuple[int, int], list[Any]] = defaultdict(list)

    def insert(self, x: float, y: float, radius: float, item: Any) -> None:
        cs = self.cell_size
        min_cx = int(math.floor((x - radius) / cs))
        max_cx = int(math.floor((x + radius) / cs))
        min_cy = int(math.floor((y - radius) / cs))
        max_cy = int(math.floor((y + radius) / cs))
        for cx in range(min_cx, max_cx + 1):
            for cy in range(min_cy, max_cy + 1):
                self._cells[(cx, cy)].append(item)

    def query(self, x: float, y: float, radius: float) -> list[Any]:
        cs = self.cell_size
        min_cx = int(math.floor((x - radius) / cs))
        max_cx = int(math.floor((x + radius) / cs))
        min_cy = int(math.floor((y - radius) / cs))
        max_cy = int(math.floor((y + radius) / cs))
        seen: set[int] = set()
        out: list[Any] = []
        for cx in range(min_cx, max_cx + 1):
            for cy in range(min_cy, max_cy + 1):
                for item in self._cells.get((cx, cy), ()):
                    oid = id(item)
                    if oid not in seen:
                        seen.add(oid)
                        out.append(item)
        return out


# ===========================================================================
# 5. Biome Inference & Micro-Neighborhood Gradient Sampler
# ===========================================================================
def infer_site_biome(site_data: dict[str, Any]) -> str:
    climate = str(site_data.get("climate", "")).lower()
    biome_target = str(site_data.get("biome_target", "")).lower()
    archetype = str(site_data.get("archetype", "")).lower()
    name = str(site_data.get("name", "")).lower()
    joined = " ".join((climate, biome_target, archetype, name))

    if any(tok in joined for tok in ("arid", "desert", "kharis", "mos_karran", "dune", "medina")):
        return "arid_frontier"
    if any(tok in joined for tok in ("arctic", "glacier", "vesper", "frost", "tundra")):
        return "arctic_outpost"
    if any(tok in joined for tok in ("volcanic", "cinder", "obsidian", "lava", "basalt")):
        return "volcanic_foundry"
    return "temperate_urban"


class NeighborhoodGradientSampler:
    """Evaluates continuous (wealth, seediness, industrial_density) from site cells."""

    def __init__(self, site_data: dict[str, Any], biome: str) -> None:
        self.biome = biome
        self.cells: list[dict[str, Any]] = []
        raw_cells: list[dict[str, Any]] = []
        if isinstance(site_data.get("micro_neighborhoods"), dict):
            raw_cells = list(site_data["micro_neighborhoods"].get("cells", []))
        elif isinstance(site_data.get("micro_neighborhood_field"), dict):
            raw_cells = list(site_data["micro_neighborhood_field"].get("cells", []))

        for c in raw_cells:
            if "x" in c and "y" in c:
                cx, cy = float(c["x"]), float(c["y"])
            elif isinstance(c.get("centre"), Sequence) and len(c["centre"]) >= 2:
                cx, cy = float(c["centre"][0]), float(c["centre"][1])
            else:
                continue
            sigma = max(25.0, float(c.get("sigma_m", 120.0)))
            self.cells.append({
                "x": cx,
                "y": cy,
                "sigma": sigma,
                "wealth": float(c.get("wealth", 0.5)),
                "seediness": float(c.get("seediness", 0.35)),
                "industrial_density": float(c.get("industrial_density", 0.30)),
                "macro_role": str(c.get("macro_role", "")),
            })

        site_wealth_num = float(site_data.get("wealth", 2))
        if site_wealth_num <= 1.0:
            self.default_wealth = 0.24 if biome == "arid_frontier" else 0.36
            self.default_seediness = 0.62 if biome == "arid_frontier" else 0.50
        elif site_wealth_num >= 3.0:
            self.default_wealth = 0.68
            self.default_seediness = 0.24
        else:
            self.default_wealth = 0.48
            self.default_seediness = 0.38

    def sample(self, x: float, y: float) -> dict[str, Any]:
        if not self.cells:
            return {
                "wealth": self.default_wealth,
                "seediness": self.default_seediness,
                "industrial_density": 0.35,
                "macro_role": "",
            }
        w_sum = 0.0
        wealth = 0.0
        seediness = 0.0
        ind = 0.0
        best_w = -1.0
        best_role = ""
        for c in self.cells:
            dx = x - c["x"]
            dy = y - c["y"]
            d2 = dx * dx + dy * dy
            s = c["sigma"]
            if d2 > (3.5 * s) ** 2:
                continue
            wt = math.exp(-0.5 * d2 / (s * s))
            w_sum += wt
            wealth += wt * c["wealth"]
            seediness += wt * c["seediness"]
            ind += wt * c["industrial_density"]
            if wt > best_w:
                best_w = wt
                best_role = c["macro_role"]

        if w_sum <= 1e-9:
            # Nearest cell fallback
            nearest = min(self.cells, key=lambda c: (x - c["x"]) ** 2 + (y - c["y"]) ** 2)
            return {
                "wealth": nearest["wealth"],
                "seediness": nearest["seediness"],
                "industrial_density": nearest["industrial_density"],
                "macro_role": nearest["macro_role"],
            }
        return {
            "wealth": max(0.0, min(1.0, wealth / w_sum)),
            "seediness": max(0.0, min(1.0, seediness / w_sum)),
            "industrial_density": max(0.0, min(1.0, ind / w_sum)),
            "macro_role": best_role,
        }


def classify_wealth_tier(
    wealth: float,
    seediness: float,
    industrial_density: float,
    macro_role: str,
    biome: str,
    profiles: dict[str, Any],
    jitter_u: float,
) -> tuple[str, bool]:
    """Deterministically stratify a building into one of the 5 canonical wealth/wear tiers."""
    lock = profiles.get("biome_locks", {}).get(biome, {})
    allowed_tiers = set(lock.get("allowed_wealth_tiers", CANONICAL_WEALTH_TIERS))
    lux_w_min = float(lock.get("luxury_plaza_wealth_min", 0.72))
    lux_s_max = float(lock.get("luxury_plaza_seediness_max", 0.18))
    lux_forbidden = set(lock.get("luxury_plaza_forbidden_tiers", []))
    is_luxury_plaza = (wealth >= lux_w_min and seediness <= lux_s_max) or (
        macro_role in ("civic_plaza", "luxury_shopping") and wealth >= lux_w_min - 0.04
    )

    # Small deterministic local architectural age jitter (+/- 0.06) so adjacent buildings
    # on a gradient boundary naturally exhibit authentic block-level diversity without
    # ever violating luxury plaza or biome gates!
    w_eff = max(0.0, min(1.0, wealth + (jitter_u - 0.5) * 0.12))
    s_eff = max(0.0, min(1.0, seediness - (jitter_u - 0.5) * 0.10))

    if biome == "arid_frontier":
        if w_eff >= 0.62 and s_eff <= 0.22:
            tier = "pristine_civic"
        elif w_eff >= 0.44 and s_eff <= 0.38:
            tier = "affluent_commercial"
        elif (industrial_density >= 0.46 and w_eff >= 0.25) or (0.30 <= w_eff < 0.48 and s_eff < 0.56):
            tier = "working_industrial"
        elif s_eff >= 0.52 and w_eff >= 0.18:
            tier = "gritty_underworld"
        else:
            tier = "destitute_frontier"
    else:
        if (w_eff >= 0.76 and s_eff <= 0.20) or (macro_role == "civic_plaza" and w_eff >= 0.70):
            tier = "pristine_civic"
        elif w_eff >= 0.54 and s_eff <= 0.36:
            tier = "affluent_commercial"
        elif (industrial_density >= 0.52 and w_eff >= 0.24) or (0.32 <= w_eff < 0.56 and s_eff < 0.56):
            tier = "working_industrial"
        elif s_eff >= 0.48 and w_eff >= 0.14:
            tier = "gritty_underworld"
        else:
            tier = "destitute_frontier"

    # Hard luxury plaza gate
    if is_luxury_plaza and tier in lux_forbidden:
        tier = "pristine_civic" if "pristine_civic" in allowed_tiers else "affluent_commercial"

    # Ensure tier has at least one palette for this biome
    tiers_cfg = profiles.get("axis_4_wealth_wear_tiers", {})
    if tier not in allowed_tiers or not tiers_cfg.get(tier, {}).get("biome_palettes", {}).get(biome):
        for fallback in ("working_industrial", "affluent_commercial", "gritty_underworld", "destitute_frontier", "pristine_civic"):
            if fallback in allowed_tiers and tiers_cfg.get(fallback, {}).get("biome_palettes", {}).get(biome):
                if not (is_luxury_plaza and fallback in lux_forbidden):
                    tier = fallback
                    break

    return tier, is_luxury_plaza


# ===========================================================================
# 6. Building, Doorway & Pad Extraction (Standalone Shells + Modular Clusters)
# ===========================================================================
def _is_standalone_building_shell(part_id: str) -> bool:
    if not part_id.startswith(STANDALONE_BUILDING_PREFIXES):
        return False
    if any(tok in part_id for tok in NON_BUILDING_SUBSTRINGS):
        return False
    return True


def _support_height(pid: str, profiles: dict[str, Any], fallback: float) -> float:
    """Local load-bearing surface, excluding parapets, beacons, tanks and aerials."""
    levels = profiles.get("roof_support_m", {})
    if pid not in levels:
        return fallback
    level = float(levels[pid])
    if not (0 < level <= fallback + .001):
        raise ValueError(f"{pid} roof support {level} outside mesh height {fallback}")
    return level


def _can_stack_and_crown_shell(part_id: str, profiles: dict[str, Any]) -> bool:
    pl = part_id.lower()
    for tok in profiles.get("excluded_stack_and_crown_substrings", []):
        if tok in pl:
            return False
    return True


def extract_doorways_and_pads(
    site_data: dict[str, Any],
) -> tuple[list[tuple[float, float, float]], list[dict[str, float]]]:
    """Extract all doorway points (portals, rear portals, modular arch doors) & pad clearances."""
    doorways: list[tuple[float, float, float]] = []
    for ent in site_data.get("enterable", {}).values():
        if not isinstance(ent, dict):
            continue
        for key in ("portal", "rear_portal"):
            pt = ent.get(key)
            if isinstance(pt, Sequence) and len(pt) >= 3:
                doorways.append((float(pt[0]), float(pt[1]), float(pt[2])))

    block_part_ids = site_data.get("block_part_ids", [])
    for inst in site_data.get("instances", []):
        if len(inst) < 6:
            continue
        bidx = int(inst[0])
        if 0 <= bidx < len(block_part_ids):
            pid = block_part_ids[bidx]
            if pid in MODULAR_DOOR_TILE_IDS:
                doorways.append((float(inst[2]), float(inst[3]), float(inst[4])))

    pads: list[dict[str, float]] = []
    for pad in site_data.get("pads", []):
        if not isinstance(pad, dict):
            continue
        c = pad.get("centre")
        if not (isinstance(c, Sequence) and len(c) >= 3):
            continue
        r = float(pad.get("radius_m", 0.0) or 0.0)
        if r <= 0.0:
            sz = pad.get("size_m")
            if isinstance(sz, Sequence) and len(sz) >= 2:
                r = 0.5 * math.hypot(float(sz[0]), float(sz[1]))
            else:
                r = 18.0
        pads.append({
            "x": float(c[0]),
            "y": float(c[1]),
            "z": float(c[2]),
            "radius_m": r + 2.0,
            "clear_height_m": float(pad.get("clear_height_m", 32.0) or 32.0),
        })

    return doorways, pads


def extract_site_buildings(
    site_data: dict[str, Any],
    registry: Tier3Registry,
    profiles: dict[str, Any],
) -> list[BuildingRecord]:
    """Extract all standalone Tier-3 building shells AND modular roof-cluster buildings."""
    block_part_ids = site_data.get("block_part_ids", [])
    palette_names = site_data.get("palette_names", [])
    instances = site_data.get("instances", [])

    # Build fast lookup of enterable centres
    enterable_pts: list[tuple[float, float]] = []
    for ent in site_data.get("enterable", {}).values():
        if isinstance(ent, dict) and isinstance(ent.get("centre"), Sequence) and len(ent["centre"]) >= 2:
            enterable_pts.append((float(ent["centre"][0]), float(ent["centre"][1])))

    buildings: list[BuildingRecord] = []
    modular_roof_tiles: list[tuple[int, str, str, list[Any]]] = []
    modular_wall_index = SpatialHash2D(cell_size=8.0)

    # First pass: standalone shells + collect modular roof tiles & walls
    standalone_seq = 0
    for idx, inst in enumerate(instances):
        if len(inst) < 6:
            continue
        bidx = int(inst[0])
        pidx = int(inst[1])
        if not (0 <= bidx < len(block_part_ids) and 0 <= pidx < len(palette_names)):
            continue
        pid = block_part_ids[bidx]
        pal = palette_names[pidx]
        x, y, z, yaw = float(inst[2]), float(inst[3]), float(inst[4]), float(inst[5])
        src_scale = float(inst[8]) if len(inst) >= 9 else 1.0

        if _is_standalone_building_shell(pid):
            if registry.has_part(pid):
                rec = registry.get(pid)
                dx, dy = rec.dx, rec.dy
                # Ground plane is local Z=0 (negative bounds_min[2] is underground foundation skirt)
                above_h = _support_height(pid, profiles, max(3.6, rec.bounds_max[2]))
            else:
                dx, dy, above_h = 16.0, 12.0, 12.0
            is_ent = registry.has_part(pid) and registry.get(pid).is_interior
            if not is_ent:
                for ex, ey in enterable_pts:
                    if abs(ex - x) <= 4.0 and abs(ey - y) <= 4.0:
                        is_ent = True
                        break
            buildings.append(
                BuildingRecord(
                    building_id=f"bldg_{standalone_seq:05d}",
                    base_shell_id=pid,
                    original_palette=pal,
                    x=x,
                    y=y,
                    base_z=z,
                    roof_z=z + above_h,
                    yaw_deg=yaw,
                    dx=dx,
                    dy=dy,
                    wall_height_m=above_h,
                    instance_indices=[idx],
                    is_modular_cluster=False,
                    is_domed_modular=False,
                    is_enterable=is_ent,
                    can_stack_and_crown=_can_stack_and_crown_shell(pid, profiles),
                    source_scale=src_scale,
                )
            )
            standalone_seq += 1
        elif pid in MODULAR_ROOF_TILE_IDS:
            modular_roof_tiles.append((idx, pid, pal, inst))
        elif pid in ("fs_wall_adobe_4m", "fs_wall_corrugated_4m", "fs_wall_window_shutter_4m", "fs_wall_arch_door_4m"):
            modular_wall_index.insert(x, y, 2.0, (x, y, z))

    # Second pass: cluster modular roof tiles (e.g. Mos Karran FrontierShanty buildings)
    if modular_roof_tiles:
        tile_hash = SpatialHash2D(cell_size=6.0)
        for ti, (idx, pid, pal, inst) in enumerate(modular_roof_tiles):
            tile_hash.insert(float(inst[2]), float(inst[3]), 3.0, ti)

        visited = [False] * len(modular_roof_tiles)
        cluster_seq = 0
        for ti in range(len(modular_roof_tiles)):
            if visited[ti]:
                continue
            stack = [ti]
            visited[ti] = True
            comp: list[int] = []
            while stack:
                cur = stack.pop()
                comp.append(cur)
                cx = float(modular_roof_tiles[cur][3][2])
                cy = float(modular_roof_tiles[cur][3][3])
                cz = float(modular_roof_tiles[cur][3][4])
                for nb in tile_hash.query(cx, cy, 6.0):
                    if visited[nb]:
                        continue
                    nx = float(modular_roof_tiles[nb][3][2])
                    ny = float(modular_roof_tiles[nb][3][3])
                    nz = float(modular_roof_tiles[nb][3][4])
                    if math.hypot(nx - cx, ny - cy) <= 5.8 and abs(nz - cz) <= 1.2:
                        visited[nb] = True
                        stack.append(nb)

            xs = [float(modular_roof_tiles[i][3][2]) for i in comp]
            ys = [float(modular_roof_tiles[i][3][3]) for i in comp]
            zs = [float(modular_roof_tiles[i][3][4]) for i in comp]
            pids = Counter(modular_roof_tiles[i][1] for i in comp)
            pals = Counter(modular_roof_tiles[i][2] for i in comp)
            yaws = Counter(round(float(modular_roof_tiles[i][3][5]) % 360.0, 1) for i in comp)

            dom_pid = pids.most_common(1)[0][0]
            dom_pal = pals.most_common(1)[0][0]
            dom_yaw = yaws.most_common(1)[0][0]
            cx = 0.5 * (min(xs) + max(xs))
            cy = 0.5 * (min(ys) + max(ys))
            z_tile_max = max(zs)

            # Project tile centers into building-local frame for accurate rotated footprint
            local_xs: list[float] = []
            local_ys: list[float] = []
            for tx, ty in zip(xs, ys):
                lx, ly = _rotate_xy(tx - cx, ty - cy, -dom_yaw)
                local_xs.append(lx)
                local_ys.append(ly)
            dx = max(4.0, (max(local_xs) - min(local_xs)) + 4.0)
            dy = max(4.0, (max(local_ys) - min(local_ys)) + 4.0)

            # Infer ground base_z from nearby modular walls (fallback: 1 story = 3.6m)
            near_walls = modular_wall_index.query(cx, cy, max(dx, dy) * 0.6 + 2.0)
            valid_wzs = [wz for wx, wy, wz in near_walls if wz <= z_tile_max - 1.5]
            base_z = min(valid_wzs) if valid_wzs else (z_tile_max - 3.6)
            wall_h = max(3.6, z_tile_max - base_z)

            is_domed = dom_pid in ("fs_roof_dome_4m", "sh2_salvage_dome_roof_4m")
            # Flat terrace / shed roofs sit at z_tile_max + 0.4; dome tops sit at z_tile_max + 2.0
            roof_z = z_tile_max + (2.0 if is_domed else 0.4)

            buildings.append(
                BuildingRecord(
                    building_id=f"mod_{cluster_seq:05d}",
                    base_shell_id=dom_pid,
                    original_palette=dom_pal,
                    x=cx,
                    y=cy,
                    base_z=base_z,
                    roof_z=roof_z,
                    yaw_deg=dom_yaw,
                    dx=dx,
                    dy=dy,
                    wall_height_m=wall_h,
                    instance_indices=[modular_roof_tiles[i][0] for i in comp],
                    is_modular_cluster=True,
                    is_domed_modular=is_domed,
                    is_enterable=False,
                    can_stack_and_crown=True,
                    source_scale=1.0,
                )
            )
            cluster_seq += 1

    return buildings


# ===========================================================================
# 7. Four-Axis Variant Placement Engine
# ===========================================================================
def _inside_any_pad_xy(x: float, y: float, z_top: float, radius: float, pads: list[dict[str, float]]) -> bool:
    for pad in pads:
        if math.hypot(x - pad["x"], y - pad["y"]) < (pad["radius_m"] + radius):
            if z_top >= pad["z"] - 2.0 and z_top <= pad["z"] + pad["clear_height_m"] + 4.0:
                return True
    return False


def _select_palette_for_building(
    wealth_tier: str,
    biome: str,
    profiles: dict[str, Any],
    h_int: int,
) -> dict[str, Any]:
    tier_cfg = profiles["axis_4_wealth_wear_tiers"][wealth_tier]
    pals = tier_cfg.get("biome_palettes", {}).get(biome, [])
    if not pals:
        # Fallback to first available biome palette in tier
        for plist in tier_cfg.get("biome_palettes", {}).values():
            if plist:
                pals = plist
                break
    return pals[h_int % len(pals)]


def _select_stack_profile_key(
    profiles: dict[str, Any],
    u: float,
) -> str:
    stacks = profiles["axis_1_height_stacks"]
    keys = list(stacks.keys())
    weights = [float(stacks[k].get("weight", 0.25)) for k in keys]
    total = sum(weights) or 1.0
    acc = 0.0
    for k, w in zip(keys, weights):
        acc += w / total
        if u <= acc:
            return k
    return keys[-1]


def _build_stack_layers(
    bldg: BuildingRecord,
    stack_key: str,
    wealth_tier: str,
    assigned_palette_id: str,
    biome: str,
    registry: Tier3Registry,
    profiles: dict[str, Any],
    pads: list[dict[str, float]],
    seed: int,
) -> tuple[str, int, float, float, float, list[EmittedInstance]]:
    """Compose Axis 1 upper-story setback stack with zero overlapping floors & scale == 1.0."""
    if not bldg.can_stack_and_crown or bldg.base_shell_id in profiles.get("roof_terraces", {}):
        return ("1x_base", 1, bldg.roof_z, bldg.dx, bldg.dy, [])
    # Never stack heavy floors directly on top of a small single-tile rounded dome
    if bldg.is_domed_modular and (bldg.dx < 8.5 or bldg.dy < 8.5):
        return ("1x_base", 1, bldg.roof_z, bldg.dx, bldg.dy, [])

    stack_spec = profiles["axis_1_height_stacks"].get(stack_key, {})
    layers = stack_spec.get("biome_layers", {}).get(biome, [])
    if not layers:
        return ("1x_base", 1, bldg.roof_z, bldg.dx, bldg.dy, [])

    cur_top_z = bldg.roof_z
    cur_dx = bldg.dx
    cur_dy = bldg.dy
    emitted: list[EmittedInstance] = []
    placed_layers = 0

    for layer in layers:
        setback = float(layer.get("setback_m", 0.6))
        eligible: list[dict[str, Any]] = []
        for cand in layer.get("candidates", []):
            pid = cand["part_id"]
            if not registry.has_part(pid):
                continue
            if not is_mesh_biome_allowed(pid, biome, profiles):
                continue
            if wealth_tier not in cand.get("allowed_tiers", CANONICAL_WEALTH_TIERS):
                continue
            rec = registry.get(pid)
            req_dx = max(float(cand.get("min_roof_dx_m", 0.0)), rec.dx + 2.0 * setback)
            req_dy = max(float(cand.get("min_roof_dy_m", 0.0)), rec.dy + 2.0 * setback)
            if cur_dx >= req_dx and cur_dy >= req_dy:
                eligible.append(cand)
        if not eligible:
            break

        pick_idx = _stable_hash_int(seed, bldg.building_id, "stack_layer", layer.get("layer_index", placed_layers)) % len(eligible)
        chosen = eligible[pick_idx]
        pid = chosen["part_id"]
        rec = registry.get(pid)
        yaw_deg = (bldg.yaw_deg + float(chosen.get("yaw_offset_deg", 0.0))) % 360.0

        # Place flush on top of cur_top_z so mesh bottom_z >= cur_top_z (ZERO floor overlap!)
        z_place = cur_top_z - min(0.0, rec.bounds_min[2])
        bottom_z = z_place + rec.bounds_min[2]
        top_z = z_place + rec.bounds_max[2]

        if _inside_any_pad_xy(bldg.x, bldg.y, top_z, rec.radius_xy, pads):
            break

        emitted.append(
            EmittedInstance(
                axis="axis_1_stack",
                building_id=bldg.building_id,
                part_id=pid,
                palette_id=assigned_palette_id,
                x=round(bldg.x, 3),
                y=round(bldg.y, 3),
                z=round(z_place, 3),
                yaw_deg=round(yaw_deg, 2),
                scale=ARCHITECTURAL_SHELL_SCALE,
                support_top_z=round(cur_top_z, 3),
                building_base_z=round(bldg.base_z, 3),
                mesh_bottom_z=round(bottom_z, 3),
                mesh_top_z=round(top_z, 3),
                radius_xy=round(rec.radius_xy, 3),
            )
        )
        placed_layers += 1
        cur_top_z = z_place + _support_height(pid, profiles, rec.bounds_max[2])
        # Update next-tier roof rectangle taking yaw rotation into account
        if abs(float(chosen.get("yaw_offset_deg", 0.0)) % 180.0 - 90.0) < 1.0:
            cur_dx, cur_dy = rec.dy, rec.dx
        else:
            cur_dx, cur_dy = rec.dx, rec.dy

    if placed_layers == 0:
        actual_key = "1x_base"
    elif placed_layers == 1:
        actual_key = "2x_penthouse_setback"
    elif placed_layers == 2:
        actual_key = "3x_stepped_loft"
    else:
        actual_key = "4x_stepped_crown"

    return (actual_key, 1 + placed_layers, cur_top_z, cur_dx, cur_dy, emitted)


def _build_rooftop_crown(
    bldg: BuildingRecord,
    top_z: float,
    top_dx: float,
    top_dy: float,
    wealth_tier: str,
    assigned_palette_id: str,
    biome: str,
    registry: Tier3Registry,
    profiles: dict[str, Any],
    pads: list[dict[str, float]],
    seed: int,
    support_id: str = "",
) -> tuple[str, list[EmittedInstance]]:
    """Compose Axis 2 rooftop crown silhouette strictly within top roof deck with 0 overlap."""
    if not bldg.can_stack_and_crown:
        return ("none", [])

    crowns_cfg = profiles.get("axis_2_rooftop_crowns", {})
    min_spacing = float(profiles.get("safety_invariants", {}).get("min_rooftop_prop_spacing_m", 0.35))

    eligible_keys: list[str] = []
    for c_key, c_spec in crowns_cfg.items():
        if biome not in c_spec.get("allowed_biomes", []):
            continue
        if wealth_tier not in c_spec.get("allowed_tiers", []):
            continue
        if top_dx < float(c_spec.get("min_roof_dx_m", 3.0)) or top_dy < float(c_spec.get("min_roof_dy_m", 2.4)):
            continue
        assembly = c_spec.get("biome_assemblies", {}).get(biome, [])
        if not assembly:
            continue
        # Ensure primary piece fits cleanly inside roof deck
        p0 = assembly[0]["part_id"]
        if not registry.has_part(p0) or not is_mesh_biome_allowed(p0, biome, profiles):
            continue
        r0 = registry.get(p0)
        if r0.dx <= top_dx + 0.3 and r0.dy <= top_dy + 0.3:
            eligible_keys.append(c_key)

    if not eligible_keys:
        return ("none", [])

    # Deterministic rotation over all eligible rooftop crown archetypes
    start_idx = _stable_hash_int(seed, bldg.building_id, "rooftop_crown", wealth_tier) % len(eligible_keys)
    ordered_keys = eligible_keys[start_idx:] + eligible_keys[:start_idx]
    # Some shells reserve the deck for a public terrace instead of an upper storey.
    preferred = profiles.get("roof_terraces", {}).get(bldg.base_shell_id)
    if preferred in ordered_keys:
        ordered_keys.remove(preferred)
        ordered_keys.insert(0, preferred)

    for c_key in ordered_keys:
        assembly = crowns_cfg[c_key]["biome_assemblies"][biome]
        placed: list[EmittedInstance] = []
        placed_circles: list[tuple[float, float, float]] = []

        for piece in assembly:
            pid = piece["part_id"]
            if not registry.has_part(pid) or not is_mesh_biome_allowed(pid, biome, profiles):
                continue
            rec = registry.get(pid)
            yaw_off = float(piece.get("yaw_offset_deg", 0.0))
            eff_dx, eff_dy = (rec.dy, rec.dx) if abs(yaw_off % 180.0 - 90.0) < 1.0 else (rec.dx, rec.dy)
            if eff_dx > top_dx + 0.3 or eff_dy > top_dy + 0.3:
                if piece.get("optional"):
                    continue
                else:
                    placed = []
                    break

            max_lx = max(0.0, 0.5 * (top_dx - eff_dx))
            max_ly = max(0.0, 0.5 * (top_dy - eff_dy))
            lx = max(-max_lx, min(max_lx, float(piece.get("rel_x", 0.0)) * top_dx))
            ly = max(-max_ly, min(max_ly, float(piece.get("rel_y", 0.0)) * top_dy))

            rx, ry = _rotate_xy(lx, ly, bldg.yaw_deg)
            wx, wy = bldg.x + rx, bldg.y + ry
            # A narrow cap near the back of a sloped stairwell sits below
            # its centre. Offsets are measured before rotating into site space.
            grade = profiles.get("roof_grade", {}).get(support_id, (0.0, 0.0))
            surface_z = top_z + grade[0] * lx + grade[1] * ly
            z_place = surface_z - min(0.0, rec.bounds_min[2])
            bottom_z = z_place + rec.bounds_min[2]
            mesh_top_z = z_place + rec.bounds_max[2]

            if _inside_any_pad_xy(wx, wy, mesh_top_z, rec.radius_xy, pads):
                if piece.get("optional"):
                    continue
                placed = []
                break

            # Pairwise rooftop non-overlap check
            overlaps = False
            for px, py, pr in placed_circles:
                if math.hypot(wx - px, wy - py) < (pr + rec.radius_xy + min_spacing):
                    overlaps = True
                    break
            if overlaps:
                if piece.get("optional"):
                    continue
                placed = []
                break

            placed_circles.append((wx, wy, rec.radius_xy))
            placed.append(
                EmittedInstance(
                    axis="axis_2_crown",
                    building_id=bldg.building_id,
                    part_id=pid,
                    palette_id=assigned_palette_id,
                    x=round(wx, 3),
                    y=round(wy, 3),
                    z=round(z_place, 3),
                    yaw_deg=round((bldg.yaw_deg + yaw_off) % 360.0, 2),
                    scale=ARCHITECTURAL_SHELL_SCALE,
                    support_top_z=round(surface_z, 3),
                    building_base_z=round(bldg.base_z, 3),
                    mesh_bottom_z=round(bottom_z, 3),
                    mesh_top_z=round(mesh_top_z, 3),
                    radius_xy=round(rec.radius_xy, 3),
                )
            )

        if placed:
            return (c_key, placed)

    return ("none", [])


def _build_facade_attachment(
    bldg: BuildingRecord,
    effective_roof_z: float,
    wealth_tier: str,
    assigned_palette_id: str,
    biome: str,
    registry: Tier3Registry,
    profiles: dict[str, Any],
    doorway_hash: SpatialHash2D,
    building_hash: SpatialHash2D,
    attachment_hash: SpatialHash2D,
    pads: list[dict[str, float]],
    seed: int,
) -> tuple[str, list[EmittedInstance]]:
    """Compose Axis 3 facade attachment strictly clear of doorways (>=3.2m) & headroom (>=2.8m)."""
    facades_cfg = profiles.get("axis_3_facade_attachments", {})
    inv = profiles.get("safety_invariants", {})
    apron_m = max(MIN_DOORWAY_CLEAR_APRON_M, float(inv.get("target_doorway_clear_apron_m", TARGET_DOORWAY_CLEAR_APRON_M)))
    headroom_m = max(MIN_SIDEWALK_HEADROOM_M, float(inv.get("target_sidewalk_headroom_m", TARGET_SIDEWALK_HEADROOM_M)))

    avail_wall_h = effective_roof_z - bldg.base_z
    eligible_keys: list[str] = []
    for f_key, f_spec in facades_cfg.items():
        if biome not in f_spec.get("allowed_biomes", []):
            continue
        if wealth_tier not in f_spec.get("allowed_tiers", []):
            continue
        if avail_wall_h < float(f_spec.get("min_wall_height_m", 3.4)):
            continue
        if max(bldg.dx, bldg.dy) < float(f_spec.get("min_wall_width_m", 3.2)):
            continue
        valid_parts = [
            p for p in f_spec.get("parts", [])
            if registry.has_part(p) and is_mesh_biome_allowed(p, biome, profiles)
        ]
        if valid_parts:
            eligible_keys.append(f_key)

    if not eligible_keys:
        return ("none", [])

    start_idx = _stable_hash_int(seed, bldg.building_id, "facade_arch", wealth_tier) % len(eligible_keys)
    ordered_keys = eligible_keys[start_idx:] + eligible_keys[:start_idx]

    # Candidate wall faces in building-local coords: (local_nx, local_ny, wall_span, face_yaw_offset)
    faces = [
        (0.0, 1.0, bldg.dx, 0.0, 0.5 * bldg.dy),
        (0.0, -1.0, bldg.dx, 180.0, 0.5 * bldg.dy),
        (1.0, 0.0, bldg.dy, 90.0, 0.5 * bldg.dx),
        (-1.0, 0.0, bldg.dy, 270.0, 0.5 * bldg.dx),
    ]
    face_rot = _stable_hash_int(seed, bldg.building_id, "facade_face") % 4
    ordered_faces = faces[face_rot:] + faces[:face_rot]

    for f_key in ordered_keys:
        f_spec = facades_cfg[f_key]
        valid_parts = [
            p for p in f_spec.get("parts", [])
            if registry.has_part(p) and is_mesh_biome_allowed(p, biome, profiles)
        ]
        part_rot = _stable_hash_int(seed, bldg.building_id, "facade_part", f_key) % len(valid_parts)
        ordered_parts = valid_parts[part_rot:] + valid_parts[:part_rot]

        mount_z_off = max(headroom_m, float(f_spec.get("mount_z_offset_m", TARGET_SIDEWALK_HEADROOM_M)))
        outset = float(f_spec.get("wall_outset_m", 0.6))

        for pid in ordered_parts:
            rec = registry.get(pid)
            # Compute z_place so mesh_bottom_z >= base_z + headroom_m (strictly >= 2.8m!)
            z_place = bldg.base_z + mount_z_off - min(0.0, rec.bounds_min[2])
            bottom_z = z_place + rec.bounds_min[2]
            top_z = z_place + rec.bounds_max[2]
            if bottom_z < bldg.base_z + MIN_SIDEWALK_HEADROOM_M:
                z_place += (bldg.base_z + TARGET_SIDEWALK_HEADROOM_M) - bottom_z
                bottom_z = z_place + rec.bounds_min[2]
                top_z = z_place + rec.bounds_max[2]

            # Never float above roofline
            if top_z > effective_roof_z + 0.6:
                continue

            for nx, ny, wall_span, face_yaw, half_depth in ordered_faces:
                if wall_span < rec.dx + 0.4:
                    continue

                # Try center and +/- lateral offsets along the wall to steer cleanly clear of doorways
                max_lat = max(0.0, 0.5 * (wall_span - rec.dx) - 0.3)
                lat_offsets = [0.0]
                if max_lat >= 1.2:
                    lat_offsets.extend([max_lat * 0.75, -max_lat * 0.75])

                for lat in lat_offsets:
                    # Wall tangent is (-ny, nx)
                    lx = nx * (half_depth + outset) + (-ny) * lat
                    ly = ny * (half_depth + outset) + nx * lat
                    rx, ry = _rotate_xy(lx, ly, bldg.yaw_deg)
                    wx, wy = bldg.x + rx, bldg.y + ry

                    # 1. Strict doorway clear apron (>= 3.2m + attachment radius, targeted 3.4m)
                    door_clear = True
                    search_r = apron_m + rec.radius_xy + 1.0
                    for dpx, dpy, _dpz in doorway_hash.query(wx, wy, search_r):
                        if math.hypot(wx - dpx, wy - dpy) < (apron_m + rec.radius_xy):
                            door_clear = False
                            break
                    if not door_clear:
                        continue

                    # 2. Landing pad clearance
                    if _inside_any_pad_xy(wx, wy, top_z, rec.radius_xy, pads):
                        continue

                    # 3. Neighboring building non-penetration check
                    neighbor_clear = True
                    for nb in building_hash.query(wx, wy, rec.radius_xy + 30.0):
                        if nb.building_id == bldg.building_id:
                            continue
                        # Transform (wx, wy) into neighbor's local frame
                        nlx, nly = _rotate_xy(wx - nb.x, wy - nb.y, -nb.yaw_deg)
                        if (
                            abs(nlx) < 0.5 * nb.dx + rec.radius_xy * 0.55
                            and abs(nly) < 0.5 * nb.dy + rec.radius_xy * 0.55
                        ):
                            neighbor_clear = False
                            break
                    if not neighbor_clear:
                        continue

                    # 4. Pairwise facade attachment non-overlap check
                    attach_clear = True
                    for other in attachment_hash.query(wx, wy, rec.radius_xy + 4.0):
                        if math.hypot(wx - other.x, wy - other.y) < (rec.radius_xy + other.radius_xy + 0.25):
                            if not (top_z <= other.mesh_bottom_z or bottom_z >= other.mesh_top_z):
                                attach_clear = False
                                break
                    if not attach_clear:
                        continue

                    em = EmittedInstance(
                        axis="axis_3_facade",
                        building_id=bldg.building_id,
                        part_id=pid,
                        palette_id=assigned_palette_id,
                        x=round(wx, 3),
                        y=round(wy, 3),
                        z=round(z_place, 3),
                        yaw_deg=round((bldg.yaw_deg + face_yaw) % 360.0, 2),
                        scale=ARCHITECTURAL_SHELL_SCALE,
                        support_top_z=round(bldg.base_z, 3),
                        building_base_z=round(bldg.base_z, 3),
                        mesh_bottom_z=round(bottom_z, 3),
                        mesh_top_z=round(top_z, 3),
                        radius_xy=round(rec.radius_xy, 3),
                    )
                    attachment_hash.insert(wx, wy, rec.radius_xy, em)
                    return (f_key, [em])

    return ("none", [])


# ===========================================================================
# 8. Independent Geometry & Policy Auditor
# ===========================================================================
def audit_variant_multiplication(
    site_name: str,
    biome: str,
    buildings: list[BuildingRecord],
    assignments: list[BuildingVariantAssignment],
    emitted: list[EmittedInstance],
    injected_palettes: dict[str, dict[str, Any]],
    doorways: list[tuple[float, float, float]],
    registry: Tier3Registry,
    profiles: dict[str, Any],
    normalized_shell_scales: dict[int, float] | None = None,
) -> dict[str, Any]:
    """Independently verify 0 missing meshes, 0 scale squash, 0 blocked doors, 0 overlaps, 0 biome leaks."""
    missing_meshes: list[str] = []
    scale_violations: list[str] = []
    doorway_violations: list[str] = []
    headroom_violations: list[str] = []
    floor_overlaps: list[str] = []
    prop_overlaps: list[str] = []
    biome_lock_violations: list[str] = []

    door_hash = SpatialHash2D(cell_size=8.0)
    for pt in doorways:
        door_hash.insert(pt[0], pt[1], 1.0, pt)

    # 1. Check all emitted instances
    crown_by_bldg: dict[str, list[EmittedInstance]] = defaultdict(list)
    facade_hash = SpatialHash2D(cell_size=8.0)

    for em in emitted:
        if not registry.has_part(em.part_id):
            missing_meshes.append(f"{em.building_id}:{em.part_id}")
        if abs(em.scale - ARCHITECTURAL_SHELL_SCALE) > 1e-6:
            scale_violations.append(f"emitted:{em.building_id}:{em.part_id}:scale={em.scale}")
        if not is_mesh_biome_allowed(em.part_id, biome, profiles):
            biome_lock_violations.append(f"mesh:{em.building_id}:{em.part_id}:biome={biome}")

        if em.axis in ("axis_1_stack", "axis_2_crown"):
            if em.mesh_bottom_z < em.support_top_z - FLOOR_OVERLAP_TOLERANCE_M:
                floor_overlaps.append(
                    f"{em.axis}:{em.building_id}:{em.part_id}:bottom={em.mesh_bottom_z}<support={em.support_top_z}"
                )
            if em.axis == "axis_2_crown":
                crown_by_bldg[em.building_id].append(em)

        elif em.axis == "axis_3_facade":
            if em.mesh_bottom_z < em.building_base_z + MIN_SIDEWALK_HEADROOM_M - 1e-3:
                headroom_violations.append(
                    f"{em.building_id}:{em.part_id}:headroom={em.mesh_bottom_z - em.building_base_z:.2f}m"
                )
            for dpx, dpy, _dpz in door_hash.query(em.x, em.y, MIN_DOORWAY_CLEAR_APRON_M + em.radius_xy + 1.0):
                d_edge = math.hypot(em.x - dpx, em.y - dpy) - em.radius_xy
                if d_edge < MIN_DOORWAY_CLEAR_APRON_M:
                    doorway_violations.append(
                        f"{em.building_id}:{em.part_id}:edge_dist={d_edge:.2f}m"
                    )
                    break
            for other in facade_hash.query(em.x, em.y, em.radius_xy + 4.0):
                if math.hypot(em.x - other.x, em.y - other.y) < (em.radius_xy + other.radius_xy):
                    if not (em.mesh_top_z <= other.mesh_bottom_z or em.mesh_bottom_z >= other.mesh_top_z):
                        prop_overlaps.append(f"facade:{em.building_id}:{em.part_id}<->{other.building_id}:{other.part_id}")
            facade_hash.insert(em.x, em.y, em.radius_xy, em)

    # Check pairwise rooftop crown overlaps within each building
    for b_id, pieces in crown_by_bldg.items():
        for i in range(len(pieces)):
            for j in range(i + 1, len(pieces)):
                a, b = pieces[i], pieces[j]
                if math.hypot(a.x - b.x, a.y - b.y) < (a.radius_xy + b.radius_xy):
                    prop_overlaps.append(f"crown:{b_id}:{a.part_id}<->{b.part_id}")

    # 2. Check normalized architectural shell scales if provided
    if normalized_shell_scales:
        for idx, s in normalized_shell_scales.items():
            if abs(s - ARCHITECTURAL_SHELL_SCALE) > 1e-6:
                scale_violations.append(f"shell_idx_{idx}:scale={s}")

    # 3. Check biome locks on injected palettes & luxury plaza gates
    lock = profiles.get("biome_locks", {}).get(biome, {})
    lux_forbidden = set(lock.get("luxury_plaza_forbidden_tiers", []))
    for pal_id, pal_def in injected_palettes.items():
        em_mat = pal_def.get("pbr_slots", {}).get("emissive")
        if not is_emissive_biome_allowed(em_mat, biome, profiles):
            biome_lock_violations.append(f"emissive:{pal_id}:{em_mat}:biome={biome}")

    for asgn in assignments:
        if asgn.is_luxury_plaza and asgn.wealth_tier in lux_forbidden:
            biome_lock_violations.append(f"luxury_plaza_tier:{asgn.building_id}:{asgn.wealth_tier}")

    passed = (
        len(missing_meshes) == 0
        and len(scale_violations) == 0
        and len(doorway_violations) == 0
        and len(headroom_violations) == 0
        and len(floor_overlaps) == 0
        and len(prop_overlaps) == 0
        and len(biome_lock_violations) == 0
    )

    return {
        "site_name": site_name,
        "biome": biome,
        "missing_mesh_count": len(missing_meshes),
        "scale_violation_count": len(scale_violations),
        "doorway_violation_count": len(doorway_violations),
        "headroom_violation_count": len(headroom_violations),
        "floor_overlap_count": len(floor_overlaps),
        "prop_overlap_count": len(prop_overlaps),
        "biome_lock_violation_count": len(biome_lock_violations),
        "missing_meshes_sample": missing_meshes[:10],
        "scale_violations_sample": scale_violations[:10],
        "doorway_violations_sample": doorway_violations[:10],
        "headroom_violations_sample": headroom_violations[:10],
        "floor_overlaps_sample": floor_overlaps[:10],
        "prop_overlaps_sample": prop_overlaps[:10],
        "biome_lock_violations_sample": biome_lock_violations[:10],
        "passed": passed,
    }


# ===========================================================================
# 9. Public Composable API (Dry-Run & In-Memory Apply)
# ===========================================================================
def apply_tier3_variants(
    site_data: dict[str, Any],
    *,
    registry: Tier3Registry | None = None,
    profiles: dict[str, Any] | None = None,
    biome: str | None = None,
    seed: int | None = None,
    normalize_shell_scales: bool = True,
    max_added_instances: int | None = None,
    build_augmented_site: bool = False,
) -> VariantMultiplicationResult:
    """Apply deterministic 4-axis Tier-3 architectural variant multiplication to a site dict.

    Never mutates `site_data` in place. Set `build_augmented_site=True` to receive a
    complete `spacegame_modular_site_v2` dict ready for Wave-2 city builder export.
    """
    reg = registry or Tier3Registry()
    prof = profiles or load_variant_profiles()

    site_name = str(site_data.get("name", "unnamed_site"))
    resolved_biome = biome or infer_site_biome(site_data)
    resolved_seed = int(seed if seed is not None else site_data.get("seed", 202609))

    doorways, pads = extract_doorways_and_pads(site_data)
    buildings = extract_site_buildings(site_data, reg, prof)
    sampler = NeighborhoodGradientSampler(site_data, resolved_biome)

    doorway_hash = SpatialHash2D(cell_size=8.0)
    for pt in doorways:
        doorway_hash.insert(pt[0], pt[1], 1.0, pt)

    building_hash = SpatialHash2D(cell_size=24.0)
    for b in buildings:
        building_hash.insert(b.x, b.y, max(b.dx, b.dy) * 0.6, b)

    attachment_hash = SpatialHash2D(cell_size=8.0)

    assignments: list[BuildingVariantAssignment] = []
    all_emitted: list[EmittedInstance] = []
    injected_palettes: dict[str, dict[str, Any]] = {}
    normalized_shell_scales: dict[int, float] = {}

    before_fps: set[tuple[str, str]] = set()
    after_fps: set[tuple[str, str, str, str, str]] = set()

    # Deterministic processing order
    for bldg in buildings:
        before_fps.add((bldg.base_shell_id, bldg.original_palette))
        sample = sampler.sample(bldg.x, bldg.y)
        jitter_u = _stable_unit_float(resolved_seed, site_name, bldg.building_id, "tier_jitter")
        wealth_tier, is_lux = classify_wealth_tier(
            sample["wealth"],
            sample["seediness"],
            sample["industrial_density"],
            sample["macro_role"],
            resolved_biome,
            prof,
            jitter_u,
        )

        # Axis 4 — Wealth / Cleanliness / Seediness Palette & Wear Stratification
        pal_h = _stable_hash_int(resolved_seed, site_name, bldg.building_id, "palette", wealth_tier)
        pal_def = _select_palette_for_building(wealth_tier, resolved_biome, prof, pal_h)
        pal_id = pal_def["palette_id"]
        if pal_id not in injected_palettes:
            injected_palettes[pal_id] = copy.deepcopy(pal_def)

        budget_ok = (max_added_instances is None) or (len(all_emitted) < max_added_instances)

        # Axis 1 — Height / Story Stacking (1x to 4x)
        stack_u = _stable_unit_float(resolved_seed, site_name, bldg.building_id, "stack_axis")
        req_stack = _select_stack_profile_key(prof, stack_u)
        if budget_ok:
            actual_stack, stories_total, top_z, top_dx, top_dy, stack_emitted = _build_stack_layers(
                bldg, req_stack, wealth_tier, pal_id, resolved_biome, reg, prof, pads, resolved_seed
            )
            if max_added_instances is not None and len(all_emitted) + len(stack_emitted) > max_added_instances:
                actual_stack, stories_total, top_z, top_dx, top_dy, stack_emitted = (
                    "1x_base", 1, bldg.roof_z, bldg.dx, bldg.dy, []
                )
        else:
            actual_stack, stories_total, top_z, top_dx, top_dy, stack_emitted = (
                "1x_base", 1, bldg.roof_z, bldg.dx, bldg.dy, []
            )

        # Axis 2 — Rooftop Crown & Mechanical Silhouette
        if budget_ok and ((max_added_instances is None) or (len(all_emitted) + len(stack_emitted) < max_added_instances)):
            actual_crown, crown_emitted = _build_rooftop_crown(
                bldg, top_z, top_dx, top_dy, wealth_tier, pal_id, resolved_biome, reg, prof, pads, resolved_seed,
                support_id=stack_emitted[-1].part_id if stack_emitted else bldg.base_shell_id,
            )
            if max_added_instances is not None and len(all_emitted) + len(stack_emitted) + len(crown_emitted) > max_added_instances:
                actual_crown, crown_emitted = ("none", [])
        else:
            actual_crown, crown_emitted = ("none", [])

        # Axis 3 — Facade Attachments (Doorway >= 3.2m clear, Sidewalk Headroom >= 2.8m)
        if budget_ok and ((max_added_instances is None) or (len(all_emitted) + len(stack_emitted) + len(crown_emitted) < max_added_instances)):
            actual_facade, facade_emitted = _build_facade_attachment(
                bldg, top_z, wealth_tier, pal_id, resolved_biome, reg, prof,
                doorway_hash, building_hash, attachment_hash, pads, resolved_seed
            )
            if max_added_instances is not None and len(all_emitted) + len(stack_emitted) + len(crown_emitted) + len(facade_emitted) > max_added_instances:
                actual_facade, facade_emitted = ("none", [])
        else:
            actual_facade, facade_emitted = ("none", [])

        b_emitted = stack_emitted + crown_emitted + facade_emitted
        all_emitted.extend(b_emitted)

        if normalize_shell_scales and not bldg.is_modular_cluster:
            for idx in bldg.instance_indices:
                normalized_shell_scales[idx] = ARCHITECTURAL_SHELL_SCALE

        asgn = BuildingVariantAssignment(
            building_id=bldg.building_id,
            base_shell_id=bldg.base_shell_id,
            original_palette=bldg.original_palette,
            wealth_tier=wealth_tier,
            assigned_palette_id=pal_id,
            requested_stack=req_stack,
            actual_stack=actual_stack,
            stories_total=stories_total,
            actual_crown=actual_crown,
            actual_facade=actual_facade,
            wealth_sample=round(sample["wealth"], 4),
            seediness_sample=round(sample["seediness"], 4),
            industrial_sample=round(sample["industrial_density"], 4),
            is_luxury_plaza=is_lux,
            emitted=b_emitted,
        )
        assignments.append(asgn)
        after_fps.add(asgn.after_fingerprint)

    before_count = len(before_fps)
    after_count = len(after_fps)
    mult_factor = (after_count / before_count) if before_count > 0 else 1.0

    audit = audit_variant_multiplication(
        site_name=site_name,
        biome=resolved_biome,
        buildings=buildings,
        assignments=assignments,
        emitted=all_emitted,
        injected_palettes=injected_palettes,
        doorways=doorways,
        registry=reg,
        profiles=prof,
        normalized_shell_scales=normalized_shell_scales if normalize_shell_scales else None,
    )

    augmented_site: dict[str, Any] | None = None
    if build_augmented_site:
        augmented_site = _compose_augmented_site_dict(
            site_data=site_data,
            buildings=buildings,
            assignments=assignments,
            emitted=all_emitted,
            injected_palettes=injected_palettes,
            registry=reg,
            normalize_shell_scales=normalize_shell_scales,
            summary={
                "before_unique_fingerprints": before_count,
                "after_unique_fingerprints": after_count,
                "multiplication_factor": round(mult_factor, 3),
                "added_instances_count": len(all_emitted),
                "biome": resolved_biome,
                "audit_passed": audit["passed"],
            },
        )

    return VariantMultiplicationResult(
        site_name=site_name,
        biome=resolved_biome,
        seed=resolved_seed,
        buildings_total=len(buildings),
        before_unique_fingerprints=before_count,
        after_unique_fingerprints=after_count,
        multiplication_factor=mult_factor,
        added_instances_count=len(all_emitted),
        normalized_shell_count=len(normalized_shell_scales),
        assignments=assignments,
        emitted_instances=all_emitted,
        injected_palettes=injected_palettes,
        audit=audit,
        augmented_site=augmented_site,
    )


def _compose_augmented_site_dict(
    *,
    site_data: dict[str, Any],
    buildings: list[BuildingRecord],
    assignments: list[BuildingVariantAssignment],
    emitted: list[EmittedInstance],
    injected_palettes: dict[str, dict[str, Any]],
    registry: Tier3Registry,
    normalize_shell_scales: bool,
    summary: dict[str, Any],
) -> dict[str, Any]:
    """Return a new `spacegame_modular_site_v2` dict with palettes, normalized shells, and emitted parts."""
    out = copy.deepcopy(site_data)
    blocks: list[str] = list(out.get("blocks", []))
    block_part_ids: list[str] = list(out.get("block_part_ids", []))
    palette_names: list[str] = list(out.get("palette_names", []))
    palettes: dict[str, Any] = dict(out.get("palettes", {}))
    instances: list[list[Any]] = [list(row) for row in out.get("instances", [])]

    part_to_bidx: dict[str, int] = {pid: i for i, pid in enumerate(block_part_ids)}
    pal_to_pidx: dict[str, int] = {pname: i for i, pname in enumerate(palette_names)}

    for pal_id, pal_def in injected_palettes.items():
        if pal_id not in pal_to_pidx:
            pal_to_pidx[pal_id] = len(palette_names)
            palette_names.append(pal_id)
        palettes[pal_id] = {
            k: v for k, v in pal_def.items() if k != "palette_id"
        }

    # Update building palettes + enforce scale == 1.00 on architectural shells
    for bldg, asgn in zip(buildings, assignments):
        pidx = pal_to_pidx[asgn.assigned_palette_id]
        for idx in bldg.instance_indices:
            row = instances[idx]
            row[1] = pidx
            if normalize_shell_scales and not bldg.is_modular_cluster:
                if len(row) >= 9:
                    row[8] = ARCHITECTURAL_SHELL_SCALE

    # Append emitted Tier-3 variant instances with exact scale == 1.00 (6-elem tuple)
    for em in emitted:
        if em.part_id not in part_to_bidx:
            part_to_bidx[em.part_id] = len(block_part_ids)
            block_part_ids.append(em.part_id)
            blocks.append(registry.ue_path(em.part_id))
        bidx = part_to_bidx[em.part_id]
        pidx = pal_to_pidx[em.palette_id]
        instances.append([bidx, pidx, em.x, em.y, em.z, em.yaw_deg])

    out["blocks"] = blocks
    out["block_part_ids"] = block_part_ids
    out["palette_names"] = palette_names
    out["palettes"] = palettes
    out["instances"] = instances
    out["tier3_variant_multiplier_report"] = summary
    return out


def dry_run_site_file(
    site_path: Path,
    *,
    registry: Tier3Registry | None = None,
    profiles: dict[str, Any] | None = None,
    biome: str | None = None,
    seed: int | None = None,
    max_added_instances: int | None = None,
) -> VariantMultiplicationResult:
    """Read-only quantitative dry-run simulation against a city JSON file on disk."""
    with Path(site_path).open("r", encoding="utf-8") as fh:
        site_data = json.load(fh)
    return apply_tier3_variants(
        site_data,
        registry=registry,
        profiles=profiles,
        biome=biome,
        seed=seed,
        normalize_shell_scales=True,
        max_added_instances=max_added_instances,
        build_augmented_site=False,
    )


# ===========================================================================
# 10. CLI Entry Point
# ===========================================================================
def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Tier-3 Architectural & Prop Wealth/Cleanliness/Seediness/Height Variant Multiplier"
    )
    parser.add_argument(
        "site_jsons",
        nargs="+",
        type=Path,
        help="Path(s) to spacegame_modular_site_v2 city/town JSON files (read-only in --dry-run mode).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=True,
        help="Run read-only quantitative simulation without modifying input files (default: True).",
    )
    parser.add_argument(
        "--profiles",
        type=Path,
        default=PROFILES_PATH,
        help="Path to tier3_variant_profiles.json",
    )
    parser.add_argument(
        "--registry",
        type=Path,
        default=REGISTRY_PATH,
        help="Path to modular_master_registry.json",
    )
    parser.add_argument(
        "--max-added-instances",
        type=int,
        default=None,
        help="Optional cap on emitted variant instances.",
    )
    parser.add_argument(
        "--json-out",
        type=Path,
        default=None,
        help="Optional path to write JSON report summary.",
    )
    args = parser.parse_args(argv)

    registry = Tier3Registry(args.registry)
    profiles = load_variant_profiles(args.profiles)
    prof_audit = validate_profiles(profiles, registry)

    print("=== Tier-3 Variant Profile Audit ===")
    print(json.dumps(prof_audit, indent=2))
    if not prof_audit["passed"]:
        return 1

    reports: list[dict[str, Any]] = []
    all_passed = True
    for site_path in args.site_jsons:
        res = dry_run_site_file(
            site_path,
            registry=registry,
            profiles=profiles,
            max_added_instances=args.max_added_instances,
        )
        summary = res.summary_dict()
        reports.append(summary)
        if not res.audit["passed"]:
            all_passed = False
        print(f"\n=== Dry-Run Report: {site_path} ===")
        print(
            f"  Biome: {res.biome} | Buildings: {res.buildings_total} | "
            f"Unique Fingerprints: {res.before_unique_fingerprints} -> {res.after_unique_fingerprints} "
            f"({res.multiplication_factor:.2f}x)"
        )
        print(
            f"  Emitted Tier-3 Instances: +{res.added_instances_count} (100% scale=1.00) | "
            f"Normalized Shells: {res.normalized_shell_count}"
        )
        print(
            f"  Axes Active: tiers={summary['distinct_wealth_tiers']}/5, "
            f"palettes={summary['distinct_palettes_used']}, "
            f"stacks={summary['distinct_stacks_used']}/4, "
            f"crowns={summary['distinct_crowns_used']}, "
            f"facades={summary['distinct_facades_used']}"
        )
        print(f"  Audit: {json.dumps(res.audit)}")

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(
            json.dumps({"profile_audit": prof_audit, "sites": reports}, indent=2),
            encoding="utf-8",
        )

    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
