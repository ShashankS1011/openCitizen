"""Universal Multi-Culture Modular Grammar Contract & Validation Toolkit.

Defines the canonical spatial grid, navigability clearances, 5-axis style/biome
theme matrix, socket taxonomy, Nanite triangle-budget checks, and shared
`pbr_materials` binding contract for all SpaceGame architectural kits:
  - concord_civic
  - frontier_shanty
  - industrial_extraction
  - corporate_core
  - orbital_habitat

Designed to import cleanly both inside Blender (for builders/composers/previews)
and in standalone Python (for CI validation, UE5 manifest export, and tests).
"""

from __future__ import annotations

import json
import math
import os
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

# ==============================================================================================
# 1. Universal Spatial Grid & Navigability Constants (Meters, Right-Handed Blender/glTF)
# ==============================================================================================

GRID_M: float = 4.0                 # Primary horizontal snap module (X, Y)
HALF_GRID_M: float = 2.0            # Half-bay offset
DOUBLE_GRID_M: float = 8.0          # Major bazaar/plaza/arch span
PAD_GRID_M: float = 12.0            # Frontier / outpost starport pad footprint
GRID_H: float = 3.6                 # Exact floor-to-floor storey height (Z)

WALL_T_MIN: float = 0.22            # Minimum opaque thickness for UE5 Lumen Surface Cache
WALL_T_AEROSPACE: float = 0.28      # Standard Concord/orbital wall thickness
WALL_T_MASONRY: float = 0.42        # Thick hand-plastered adobe / stone wall thickness
FOUNDATION_DEPTH: float = -4.0      # Terrain-embedding retaining skirt depth below Z=0
SEAM_TAPER_M: float = 0.14          # Distance from snap seams where organic noise fades to 0

# Player & NPC walk-net clearances
PLAYER_RADIUS: float = 0.38
PLAYER_HEIGHT: float = 1.80
MIN_DOOR_W: float = 1.80            # Minimum clear doorway / archway width
MIN_DOOR_H: float = 2.50            # Minimum clear doorway / archway height
MIN_HEADROOM: float = 2.80          # Minimum walkable interior ceiling clearance
MIN_ALLEY_CLEAR_Z: float = 2.65     # Minimum overhead clearance for street awnings / gantries
STAIR_RISE: float = GRID_H          # 3.6 m rise per flight
STAIR_RUN: float = GRID_M           # 4.0 m horizontal run per flight
STAIR_MIN_WIDTH: float = 1.50

# Nanite high-poly targets
NANITE_HERO_MIN_TRIS: int = 3000
NANITE_HERO_MAX_TRIS: int = 45000
NANITE_PROP_MIN_TRIS: int = 1200

# ==============================================================================================
# 2. Canonical Enumerations & Registries
# ==============================================================================================

CULTURES: Tuple[str, ...] = (
    "concord_civic",
    "frontier_shanty",
    "industrial_extraction",
    "corporate_core",
    "orbital_habitat",
)

CLIMATES: Tuple[str, ...] = (
    "arid",
    "temperate",
    "arctic",
    "volcanic",
    "barren",
    "tropical",
)

SOCKET_KINDS: Tuple[str, ...] = (
    "wall_edge",
    "tier",
    "door_portal",
    "interior_floor",
    "stair_bottom",
    "stair_top",
    "alley_span",
    "roof_mount",
    "pad_edge",
    "prop_ground",
    "plaza",
)

# Exact base_id catalog provided by Tools/blender/loc_kit/pbr_materials.py
PBR_BASE_IDS: Tuple[str, ...] = (
    "adobe_plaster",
    "corrugated_rust",
    "sandstone_block",
    "weathered_wood",
    "canvas_tarp",
    "desert_dirt",
    "cliff_rock",
    "red_cliff_rock",
    "concrete_brutalist",
    "painted_steel",
    "dark_metal",
    "rusty_grate",
    "interior_plaster",
    "brushed_titanium",
    "asphalt_pad",
)

# ==============================================================================================
# 3. Data Structures
# ==============================================================================================

@dataclass(frozen=True)
class SocketSpec:
    name: str
    position: Tuple[float, float, float]
    normal: Tuple[float, float, float]
    kind: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "pos": [round(float(v), 4) for v in self.position],
            "normal": [round(float(v), 4) for v in self.normal],
            "kind": self.kind,
        }


@dataclass
class CultureTheme:
    """5-Axis Style & World Theme (Culture x Climate x Wealth x Wear x Faction Palette)."""

    theme_id: str
    label: str
    culture: str
    climate: str
    climate_amount: float = 0.35
    wealth: float = 0.30
    wear: float = 0.55

    # Palette tints (linear RGB multipliers applied over real PBR base textures)
    adobe_tint: Tuple[float, float, float] = (0.94, 0.80, 0.62)
    adobe_trim_tint: Tuple[float, float, float] = (0.78, 0.58, 0.42)
    sandstone_tint: Tuple[float, float, float] = (0.86, 0.72, 0.54)
    corrugated_tint: Tuple[float, float, float] = (0.82, 0.66, 0.54)
    corrugated_alt_tint: Tuple[float, float, float] = (0.58, 0.66, 0.70)
    wood_tint: Tuple[float, float, float] = (0.78, 0.62, 0.46)
    painted_steel_tint: Tuple[float, float, float] = (0.72, 0.44, 0.28)
    dark_metal_tint: Tuple[float, float, float] = (0.48, 0.50, 0.54)
    concrete_tint: Tuple[float, float, float] = (0.80, 0.74, 0.66)
    interior_plaster_tint: Tuple[float, float, float] = (0.92, 0.82, 0.68)
    dirt_tint: Tuple[float, float, float] = (0.88, 0.70, 0.50)

    # Multi-fabric cloth palette for market awnings, stall canopies & tarp covers
    cloth_tints: Tuple[Tuple[float, float, float], ...] = (
        (0.78, 0.34, 0.20),  # burnt terracotta
        (0.84, 0.66, 0.34),  # sun-bleached ochre
        (0.28, 0.42, 0.54),  # faded frontier indigo
    )

    # Emissive lighting palette
    emissive_warm: Tuple[float, float, float] = (1.00, 0.74, 0.38)
    emissive_amber: Tuple[float, float, float] = (1.00, 0.52, 0.14)
    emissive_cyan: Tuple[float, float, float] = (0.28, 0.86, 0.96)
    emissive_green: Tuple[float, float, float] = (0.24, 0.94, 0.42)
    lantern_strength: float = 8.5

    # Lighting / atmosphere hints for Cycles previews
    sun_elevation_deg: float = 18.0
    sun_azimuth_deg: float = 228.0
    sky_dust: float = 2.4
    sky_ozone: float = 1.0
    sky_air: float = 1.4
    sky_strength: float = 0.85

    def validate(self) -> List[str]:
        errs: List[str] = []
        if self.culture not in CULTURES:
            errs.append(f"Unknown culture '{self.culture}'")
        if self.climate not in CLIMATES:
            errs.append(f"Unknown climate '{self.climate}'")
        for fname, val in (
            ("climate_amount", self.climate_amount),
            ("wealth", self.wealth),
            ("wear", self.wear),
        ):
            if not (0.0 <= val <= 1.0):
                errs.append(f"{fname}={val} out of [0.0, 1.0]")
        return errs


@dataclass
class ComponentRecord:
    """Serialized manifest record for a single Tier-1 high-poly modular component."""

    name: str
    culture: str
    category: str
    label: str
    description: str
    mesh_file: str
    collision_file: Optional[str]
    triangles: int
    vertices: int
    bounds_min: Tuple[float, float, float]
    bounds_max: Tuple[float, float, float]
    sockets: List[Dict[str, Any]] = field(default_factory=list)
    material_slots: List[str] = field(default_factory=list)
    is_hero: bool = True
    navigable_portal: Optional[Dict[str, float]] = None
    no_helicopter_h_verified: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ==============================================================================================
# 4. Spatial Snap & Transform Helpers
# ==============================================================================================

def snap_grid_pos(
    gx: float,
    gy: float,
    storey: int = 0,
    z_offset: float = 0.0,
    grid_m: float = GRID_M,
    grid_h: float = GRID_H,
) -> Tuple[float, float, float]:
    """Converts (grid_x, grid_y, storey) coordinates to world meters."""
    return (
        float(gx) * grid_m,
        float(gy) * grid_m,
        float(storey) * grid_h + float(z_offset),
    )


def facing_yaw_rad(direction: str) -> float:
    """Returns Z-axis yaw in radians for a wall whose default exterior faces +Y."""
    d = direction.strip().upper()
    mapping = {
        "N": 0.0,
        "+Y": 0.0,
        "W": math.pi * 0.5,
        "-X": math.pi * 0.5,
        "S": math.pi,
        "-Y": math.pi,
        "E": -math.pi * 0.5,
        "+X": -math.pi * 0.5,
    }
    if d not in mapping:
        raise ValueError(f"Unsupported cardinal direction '{direction}'; expected N/S/E/W/+X/-X/+Y/-Y")
    return mapping[d]


def seam_taper_factor(
    x: float,
    z: float,
    half_w: float = HALF_GRID_M,
    z_min: float = 0.0,
    z_max: float = GRID_H,
    margin: float = SEAM_TAPER_M,
) -> float:
    """Smooth [0..1] falloff that reaches 0.0 at wall snap seams so organic noise stays watertight."""
    dx = max(0.0, half_w - abs(x))
    dz_lo = max(0.0, z - z_min)
    dz_hi = max(0.0, z_max - z)
    d = min(dx, dz_lo, dz_hi)
    t = max(0.0, min(1.0, d / max(margin, 1e-4)))
    return t * t * (3.0 - 2.0 * t)


# ==============================================================================================
# 5. Contract Validators
# ==============================================================================================

def validate_component_manifest(
    records: Sequence[ComponentRecord],
    expected_count: Optional[int] = None,
) -> Dict[str, Any]:
    """Validates a full kit's Tier-1 component records against the Universal Modular Grammar."""
    errors: List[str] = []
    warnings: List[str] = []

    if expected_count is not None and len(records) != expected_count:
        errors.append(f"Expected {expected_count} components, found {len(records)}")

    seen = set()
    total_tris = 0
    for rec in records:
        if rec.name in seen:
            errors.append(f"Duplicate component name '{rec.name}'")
        seen.add(rec.name)
        total_tris += rec.triangles

        if rec.culture not in CULTURES:
            errors.append(f"{rec.name}: invalid culture '{rec.culture}'")
        if rec.collision_file is None:
            warnings.append(f"{rec.name}: missing collision mesh (<id>_c.glb)")

        min_budget = NANITE_HERO_MIN_TRIS if rec.is_hero else NANITE_PROP_MIN_TRIS
        if rec.triangles < min_budget:
            warnings.append(
                f"{rec.name}: tri count {rec.triangles} below Nanite target ({min_budget})"
            )
        if rec.triangles > NANITE_HERO_MAX_TRIS:
            warnings.append(
                f"{rec.name}: tri count {rec.triangles} exceeds soft ceiling ({NANITE_HERO_MAX_TRIS})"
            )

        if rec.navigable_portal:
            pw = rec.navigable_portal.get("width", 0.0)
            ph = rec.navigable_portal.get("height", 0.0)
            if pw < MIN_DOOR_W:
                errors.append(f"{rec.name}: portal width {pw:.2f}m < {MIN_DOOR_W:.2f}m")
            if ph < MIN_DOOR_H:
                errors.append(f"{rec.name}: portal height {ph:.2f}m < {MIN_DOOR_H:.2f}m")

        for sock in rec.sockets:
            skind = sock.get("kind")
            if skind not in SOCKET_KINDS:
                errors.append(f"{rec.name}: invalid socket kind '{skind}'")

        if "pad" in rec.name and not rec.no_helicopter_h_verified:
            errors.append(f"{rec.name}: starport pad failed no-helicopter-H verification")

    return {
        "ok": len(errors) == 0,
        "component_count": len(records),
        "total_triangles": total_tris,
        "avg_triangles": round(total_tris / max(len(records), 1), 1),
        "errors": errors,
        "warnings": warnings,
    }


def write_kit_manifest(
    out_path: str,
    culture: str,
    records: Sequence[ComponentRecord],
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Serializes a kit manifest JSON with validation telemetry."""
    validation = validate_component_manifest(records)
    payload: Dict[str, Any] = {
        "schema_version": "2.0-nanite-modular",
        "culture": culture,
        "grid": {
            "GRID_M": GRID_M,
            "GRID_H": GRID_H,
            "FOUNDATION_DEPTH": FOUNDATION_DEPTH,
            "MIN_DOOR_W": MIN_DOOR_W,
            "MIN_DOOR_H": MIN_DOOR_H,
            "MIN_HEADROOM": MIN_HEADROOM,
        },
        "validation": validation,
        "components": {r.name: r.to_dict() for r in records},
    }
    if extra:
        payload["extra"] = extra
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload


# ==============================================================================================
# 6. Shared Interface Bridge to Agent 2's `loc_kit.pbr_materials`
# ==============================================================================================

def import_pbr_materials():
    """Imports the shared layered PBR library provided by `Tools/blender/loc_kit/pbr_materials.py`."""
    try:
        from loc_kit import pbr_materials  # type: ignore
        return pbr_materials
    except ImportError:
        from Tools.blender.loc_kit import pbr_materials  # type: ignore
        return pbr_materials


def build_shanty_theme_materials(theme: CultureTheme, prefix: Optional[str] = None) -> Dict[str, Any]:
    """Constructs all semantic Frontier/Shanty material slots for a given 5-axis CultureTheme.

    Calls Agent 2's `pbr_materials.py` shared contract:
      - get_layered_material(...)
      - get_emissive_material(...)
      - get_glass_material(...)
      - make_scifi_pad_material(...)

    Returns a dict mapping canonical slot role names (e.g. 'fs_adobe', 'fs_corrugated', ...)
    to Blender `bpy.types.Material` datablocks.
    """
    pbr = import_pbr_materials()
    pfx = f"{prefix or theme.theme_id}__"
    c = theme.climate
    ca = theme.climate_amount
    w = theme.wealth
    wr = theme.wear

    def lay(
        role: str,
        base_id: str,
        tint: Tuple[float, float, float],
        *,
        uv_scale: float = 1.0,
        triplanar: bool = True,
        rough_bias: float = 0.0,
        metallic_override: Optional[float] = None,
        bump_strength: float = 1.0,
        climate_scale: float = 1.0,
        wear_scale: float = 1.0,
        emissive_color: Optional[Tuple[float, float, float]] = None,
        emissive_strength: float = 0.0,
    ):
        return pbr.get_layered_material(
            f"{pfx}{role}",
            base_id,
            tint=tint,
            climate=c,
            climate_amount=max(0.0, min(1.0, ca * climate_scale)),
            wealth=w,
            wear=max(0.0, min(1.0, wr * wear_scale)),
            uv_scale=uv_scale,
            triplanar=triplanar,
            emissive_color=emissive_color,
            emissive_strength=emissive_strength,
            rough_bias=rough_bias,
            metallic_override=metallic_override,
            bump_strength=bump_strength,
        )

    c0 = theme.cloth_tints[0]
    c1 = theme.cloth_tints[1] if len(theme.cloth_tints) > 1 else c0
    c2 = theme.cloth_tints[2] if len(theme.cloth_tints) > 2 else c1

    # On damp temperate or arctic frontier worlds, adobe walls shift slightly wetter/grittier
    # while interior plaster stays shielded from top-down snow/rain accumulation (climate_scale=0.12).
    mats = {
        "fs_adobe": lay(
            "fs_adobe", "adobe_plaster", theme.adobe_tint,
            uv_scale=0.55, bump_strength=1.25, rough_bias=0.04,
        ),
        "fs_adobe_trim": lay(
            "fs_adobe_trim", "adobe_plaster", theme.adobe_trim_tint,
            uv_scale=0.70, bump_strength=1.15, wear_scale=1.15,
        ),
        "fs_sandstone": lay(
            "fs_sandstone", "sandstone_block", theme.sandstone_tint,
            uv_scale=0.60, bump_strength=1.20,
        ),
        "fs_corrugated": lay(
            "fs_corrugated", "corrugated_rust", theme.corrugated_tint,
            uv_scale=0.85, bump_strength=1.10, wear_scale=1.15,
        ),
        "fs_corrugated_alt": lay(
            "fs_corrugated_alt", "painted_steel", theme.corrugated_alt_tint,
            uv_scale=0.75, bump_strength=0.95, wear_scale=1.10,
        ),
        "fs_wood": lay(
            "fs_wood", "weathered_wood", theme.wood_tint,
            uv_scale=0.80, bump_strength=1.15,
        ),
        "fs_canvas_a": lay(
            "fs_canvas_a", "canvas_tarp", c0,
            uv_scale=1.20, triplanar=False, bump_strength=0.90, climate_scale=0.35,
        ),
        "fs_canvas_b": lay(
            "fs_canvas_b", "canvas_tarp", c1,
            uv_scale=1.20, triplanar=False, bump_strength=0.90, climate_scale=0.35,
        ),
        "fs_canvas_c": lay(
            "fs_canvas_c", "canvas_tarp", c2,
            uv_scale=1.20, triplanar=False, bump_strength=0.90, climate_scale=0.35,
        ),
        "fs_dark_metal": lay(
            "fs_dark_metal", "dark_metal", theme.dark_metal_tint,
            uv_scale=0.95, bump_strength=0.95, metallic_override=0.82,
        ),
        "fs_painted_metal": lay(
            "fs_painted_metal", "painted_steel", theme.painted_steel_tint,
            uv_scale=0.85, bump_strength=0.95, wear_scale=1.15,
        ),
        "fs_rusty_grate": lay(
            "fs_rusty_grate", "rusty_grate", (0.76, 0.70, 0.66),
            uv_scale=1.10, bump_strength=1.20, metallic_override=0.78,
        ),
        "fs_brushed_metal": lay(
            "fs_brushed_metal", "brushed_titanium", (0.78, 0.78, 0.76),
            uv_scale=0.90, bump_strength=0.75, climate_scale=0.20, metallic_override=0.85,
        ),
        "fs_concrete": lay(
            "fs_concrete", "concrete_brutalist", theme.concrete_tint,
            uv_scale=0.50, bump_strength=1.15,
        ),
        "fs_dirt": lay(
            "fs_dirt", "desert_dirt", theme.dirt_tint,
            uv_scale=0.35, bump_strength=1.20,
        ),
        "fs_interior_plaster": lay(
            "fs_interior_plaster", "interior_plaster", theme.interior_plaster_tint,
            uv_scale=0.65, bump_strength=1.05, climate_scale=0.10, wear_scale=0.80,
        ),
        "fs_interior_floor": lay(
            "fs_interior_floor", "sandstone_block",
            (theme.sandstone_tint[0] * 0.90, theme.sandstone_tint[1] * 0.88, theme.sandstone_tint[2] * 0.84),
            uv_scale=0.75, bump_strength=1.00, climate_scale=0.12, wear_scale=0.85,
        ),
        "fs_cushion": lay(
            "fs_cushion", "canvas_tarp", (0.48, 0.22, 0.16),
            uv_scale=1.80, triplanar=False, bump_strength=0.80, climate_scale=0.05, rough_bias=0.10,
        ),
        "fs_starport_pad": pbr.make_scifi_pad_material(
            f"{pfx}fs_starport_pad", climate=c, wealth=w,
        ),
        "fs_glass": pbr.get_glass_material(
            f"{pfx}fs_glass", tint=(0.76, 0.86, 0.92), roughness=0.10,
        ),
        "fs_emissive_warm": pbr.get_emissive_material(
            f"{pfx}fs_emissive_warm", theme.emissive_warm, strength=theme.lantern_strength,
        ),
        "fs_emissive_amber": pbr.get_emissive_material(
            f"{pfx}fs_emissive_amber", theme.emissive_amber, strength=theme.lantern_strength * 1.15,
        ),
        "fs_emissive_cyan": pbr.get_emissive_material(
            f"{pfx}fs_emissive_cyan", theme.emissive_cyan, strength=5.5,
        ),
        "fs_emissive_green": pbr.get_emissive_material(
            f"{pfx}fs_emissive_green", theme.emissive_green, strength=4.8,
        ),
    }
    return mats


# Canonical default slot order for deterministic GLB material slot binding
SHANTY_MATERIAL_SLOTS: Tuple[str, ...] = (
    "fs_adobe",
    "fs_adobe_trim",
    "fs_sandstone",
    "fs_corrugated",
    "fs_corrugated_alt",
    "fs_wood",
    "fs_canvas_a",
    "fs_canvas_b",
    "fs_canvas_c",
    "fs_dark_metal",
    "fs_painted_metal",
    "fs_rusty_grate",
    "fs_brushed_metal",
    "fs_concrete",
    "fs_dirt",
    "fs_interior_plaster",
    "fs_interior_floor",
    "fs_cushion",
    "fs_starport_pad",
    "fs_glass",
    "fs_emissive_warm",
    "fs_emissive_amber",
    "fs_emissive_cyan",
    "fs_emissive_green",
)


# ==============================================================================================
# 7. Predefined Multi-Biome Themes for Frontier / Shanty Settlements
# ==============================================================================================

SHANTY_THEMES: Dict[str, CultureTheme] = {
    "kharis_mos_karran": CultureTheme(
        theme_id="kharis_mos_karran",
        label="Mos Karran Outpost (Kharis — Arid Desert)",
        culture="frontier_shanty",
        climate="arid",
        climate_amount=0.45,
        wealth=0.25,
        wear=0.62,
        adobe_tint=(0.96, 0.80, 0.60),
        adobe_trim_tint=(0.82, 0.56, 0.36),
        sandstone_tint=(0.88, 0.72, 0.52),
        corrugated_tint=(0.84, 0.60, 0.44),
        corrugated_alt_tint=(0.64, 0.62, 0.56),
        wood_tint=(0.76, 0.58, 0.40),
        painted_steel_tint=(0.76, 0.38, 0.22),
        dark_metal_tint=(0.46, 0.44, 0.42),
        concrete_tint=(0.84, 0.74, 0.60),
        interior_plaster_tint=(0.94, 0.82, 0.66),
        dirt_tint=(0.90, 0.70, 0.48),
        cloth_tints=(
            (0.80, 0.30, 0.16),  # sun-baked terracotta
            (0.88, 0.66, 0.28),  # saffron ochre
            (0.26, 0.42, 0.52),  # faded desert indigo
        ),
        emissive_warm=(1.00, 0.76, 0.38),
        emissive_amber=(1.00, 0.50, 0.12),
        lantern_strength=9.0,
        sun_elevation_deg=15.0,
        sun_azimuth_deg=232.0,
        sky_dust=3.0,
        sky_air=1.6,
        sky_strength=0.28,
    ),
    "arden_rusthollow": CultureTheme(
        theme_id="arden_rusthollow",
        label="Rusthollow Scrap Camp (Arden — Temperate Mossy)",
        culture="frontier_shanty",
        climate="temperate",
        climate_amount=0.68,
        wealth=0.20,
        wear=0.76,
        adobe_tint=(0.54, 0.56, 0.48),        # weathered damp mossy stucco / timber
        adobe_trim_tint=(0.40, 0.44, 0.36),
        sandstone_tint=(0.48, 0.50, 0.44),
        corrugated_tint=(0.64, 0.40, 0.30),   # wet iron-oxide corrugated steel
        corrugated_alt_tint=(0.30, 0.44, 0.36),  # deep olive salvage sheet metal
        wood_tint=(0.46, 0.38, 0.28),         # damp dark timber
        painted_steel_tint=(0.28, 0.44, 0.34),
        dark_metal_tint=(0.34, 0.38, 0.40),
        concrete_tint=(0.50, 0.54, 0.48),
        interior_plaster_tint=(0.72, 0.68, 0.60),
        dirt_tint=(0.28, 0.32, 0.20),         # dark mossy muddy temperate earth
        cloth_tints=(
            (0.28, 0.42, 0.30),  # olive canvas
            (0.58, 0.38, 0.20),  # weathered russet tarp
            (0.26, 0.34, 0.42),  # slate oilskin
        ),
        emissive_warm=(1.00, 0.78, 0.42),
        emissive_amber=(1.00, 0.54, 0.16),
        lantern_strength=13.0,
        sun_elevation_deg=22.0,
        sun_azimuth_deg=148.0,
        sky_dust=1.8,
        sky_air=2.6,
        sky_strength=0.24,
    ),
    "vesper_frostbite": CultureTheme(
        theme_id="vesper_frostbite",
        label="Frostbite Drift Shanty (Vesper — Arctic Snow-Drifted)",
        culture="frontier_shanty",
        climate="arctic",
        climate_amount=0.82,
        wealth=0.30,
        wear=0.55,
        adobe_tint=(0.68, 0.74, 0.82),        # frost-rimed insulated composite / stone
        adobe_trim_tint=(0.48, 0.54, 0.64),
        sandstone_tint=(0.58, 0.64, 0.72),
        corrugated_tint=(0.52, 0.58, 0.66),   # cold galvanized / frost-dusted steel
        corrugated_alt_tint=(0.78, 0.36, 0.18),  # high-vis arctic safety orange panels
        wood_tint=(0.54, 0.48, 0.42),
        painted_steel_tint=(0.82, 0.34, 0.16),   # expedition orange trim
        dark_metal_tint=(0.34, 0.40, 0.48),
        concrete_tint=(0.64, 0.70, 0.78),
        interior_plaster_tint=(0.86, 0.80, 0.72),
        dirt_tint=(0.74, 0.82, 0.90),         # packed snow & frost-hardened gravel
        cloth_tints=(
            (0.86, 0.34, 0.16),  # arctic expedition orange
            (0.28, 0.46, 0.66),  # slate cobalt tarp
            (0.74, 0.78, 0.84),  # frost-bleached canvas
        ),
        emissive_warm=(1.00, 0.70, 0.28),
        emissive_amber=(1.00, 0.46, 0.10),
        lantern_strength=18.0,
        sun_elevation_deg=6.5,
        sun_azimuth_deg=298.0,
        sky_dust=0.5,
        sky_ozone=3.2,
        sky_air=1.3,
        sky_strength=0.18,
    ),
}
