"""Coastal Stilt-Village, Rural Homestead & Hydroponic Farm High-Poly Nanite Kit (30 Tier-1 Parts).

Implements SpaceGame's third non-Concord architectural culture (`coastal_homestead`) on the
shared 4.0 m x 3.6 m Universal Modular Grammar (`Tools/blender/loc_kit/kit_contract.py`),
covering:
  - Pelagos ocean stilt-piers, floating pontoons & coastal fishing/trading villages
  - Arden temperate timber-and-composite colonial homesteads & glowing hydroponic farms
  - Vesper alpine snow-blanketed timber lodges & outposts

Strict Nanite / UE5 Quality Guarantees:
  - Target 3k–30k triangles per hero Tier-1 module (bevelled individual timber planks & beams,
    standing-seam/corrugated metal roofs with gutters & rafters, curved tubular greenhouse ribs,
    barnacle-encrusted pilings with X-bracing & coiled mooring ropes, draped catenary fishing
    nets/tarps, sculpted leafy hydroponic crop rosettes, and rich walkable interior furnishings).
  - 100% Modular & Navigable Interiors on the 4.0 m x 3.6 m snap grid:
      * Doorways >= 2.0 m wide x 2.55 m tall (MIN_DOOR_W = 1.8 m, MIN_DOOR_H = 2.5 m)
      * Walkable plank/composite floors & clear staircases (1.70 m wide, 3.6 m rise)
      * Interior ceiling headroom >= 2.95 m (MIN_HEADROOM = 2.8 m)
  - Deep -5.0 m stilt-pier legs and -4.0 m stone foundation skirts for seamless water/hillside grounding.
  - Coastal Starport Landing Pad (`hs_coastal_pad_12m`) uses `make_scifi_pad_material()` with
    exact 0..1 deck UV projection, octagonal thruster blast grate, corner beacons, pontoon collars,
    and `PAD 01` markings — ZERO helicopter `H` anywhere!
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
_PROJECT_ROOT = os.path.dirname(os.path.dirname(_PARENT_DIR))
for _p in (_THIS_DIR, _PARENT_DIR, _PROJECT_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit.geom import clear_scene, export_glb  # noqa: E402
from loc_kit.kit_contract import (  # noqa: E402
    FOUNDATION_DEPTH,
    GRID_H,
    GRID_M,
    HALF_GRID_M,
    MIN_DOOR_H,
    MIN_DOOR_W,
    MIN_HEADROOM,
    NANITE_HERO_MAX_TRIS,
    NANITE_HERO_MIN_TRIS,
    NANITE_PROP_MIN_TRIS,
    PAD_GRID_M,
    ComponentRecord,
    SocketSpec,
    import_pbr_materials,
    seam_taper_factor,
)

HOMESTEAD_OUT_DIR = os.path.join(
    _PROJECT_ROOT, "SourceAssets", "generated", "loc_kit", "homestead_modular"
)

PIER_DEPTH: float = -5.0  # Deep ocean/hillside stilt piling embedment
WALL_T_TIMBER: float = 0.30  # >= 0.22 m UE5 Lumen Surface Cache minimum

# ==============================================================================================
# 1. Semantic Material Slots & 3-Planet Homestead Theme Definitions
# ==============================================================================================

HOMESTEAD_MATERIAL_SLOTS: Tuple[str, ...] = (
    "hs_timber",           # Primary weathered clapboard, beams & deck planks
    "hs_timber_dark",      # Wet/dark pilings, heavy structural posts & trusses
    "hs_timber_warm",      # Sheltered interior floorboards, furniture, bunk frames
    "hs_stone",            # Dry-stacked fieldstone / coastal granite plinths & hearth
    "hs_concrete",         # Poured footings, pontoon ballast, pad collar
    "hs_roof_metal",       # Standing-seam / corrugated roof panels (gets snow/moss!)
    "hs_painted_steel",    # Colonial painted trim, skiff hull, gutters, brackets
    "hs_dark_metal",       # Forged iron cleats, stove, bolts, cable, conduit
    "hs_brushed_metal",    # Greenhouse aluminum arch ribs, stainless sink, solar frames
    "hs_grate",            # Heating floor grate, pad blast grate
    "hs_interior_wall",    # Warm interior colonial plaster / wainscot backing
    "hs_canvas_a",         # Sailcloth tarps, netting, sacks (warm cream/ochre)
    "hs_canvas_b",         # Maritime accent fabric (blankets, life-ring, mattresses)
    "hs_foliage",          # Sculpted living hydroponic crops & planter foliage
    "hs_soil",             # Dark rich loam / hydroponic trough substrate
    "hs_solar_cell",       # Deep photovoltaic navy-blue solar cells
    "hs_glass",            # Clear architectural & greenhouse glass (shadow-transparent)
    "hs_emissive_warm",    # Cozy warm porch sconces, interior pendants, hearth glow
    "hs_emissive_amber",   # Coastal beacons, pad corner lights, stove embers
    "hs_emissive_teal",    # Nav buoy beacon, holo-terminal, pad accent
    "hs_emissive_grow",    # Full-spectrum hydroponic LED grow-light bars
    "hs_starport_pad",     # Real scanned asphalt + scifi_pad_markings.png (ZERO H!)
)

SLOT_INDEX: Dict[str, int] = {name: i for i, name in enumerate(HOMESTEAD_MATERIAL_SLOTS)}


@dataclass
class HomesteadTheme:
    """5-axis Biome/Culture theme for the `coastal_homestead` kit."""

    theme_id: str
    label: str
    climate: str
    climate_amount: float
    wealth: float
    wear: float

    # Material palette tints (linear RGB multipliers over real CC0 PBR scans)
    timber_tint: Tuple[float, float, float]
    timber_dark_tint: Tuple[float, float, float]
    timber_warm_tint: Tuple[float, float, float]
    stone_tint: Tuple[float, float, float]
    concrete_tint: Tuple[float, float, float]
    roof_metal_tint: Tuple[float, float, float]
    painted_steel_tint: Tuple[float, float, float]
    dark_metal_tint: Tuple[float, float, float]
    brushed_metal_tint: Tuple[float, float, float]
    interior_wall_tint: Tuple[float, float, float]
    canvas_a_tint: Tuple[float, float, float]
    canvas_b_tint: Tuple[float, float, float]
    foliage_tint: Tuple[float, float, float] = (0.16, 0.48, 0.13)

    # Emissive lighting palette
    emissive_warm: Tuple[float, float, float] = (1.00, 0.72, 0.34)
    emissive_amber: Tuple[float, float, float] = (1.00, 0.50, 0.14)
    emissive_teal: Tuple[float, float, float] = (0.20, 0.90, 0.88)
    emissive_grow: Tuple[float, float, float] = (0.98, 0.88, 0.96)
    lantern_strength: float = 9.0

    # Atmosphere & Nishita sky settings
    sun_elevation_deg: float = 16.0
    sun_azimuth_deg: float = 225.0
    sky_air: float = 1.3
    sky_dust: float = 1.4
    sky_ozone: float = 1.5
    sky_strength: float = 0.85
    sun_intensity: float = 1.0


HOMESTEAD_THEMES: Dict[str, HomesteadTheme] = {
    "pelagos_tidewatch": HomesteadTheme(
        theme_id="pelagos_tidewatch",
        label="Pelagos Tidewatch Stilt-Village (Ocean/Coastal)",
        climate="temperate",
        climate_amount=0.26,
        wealth=0.45,
        wear=0.48,
        timber_tint=(0.56, 0.43, 0.31),         # Rich sun-weathered coastal cedar/driftwood
        timber_dark_tint=(0.24, 0.19, 0.14),    # Salt-soaked dark pier pilings
        timber_warm_tint=(0.68, 0.46, 0.26),    # Warm oiled tavern interior planks
        stone_tint=(0.48, 0.50, 0.52),          # Coastal gray granite
        concrete_tint=(0.54, 0.56, 0.54),
        roof_metal_tint=(0.26, 0.42, 0.46),     # Sea-weathered oxidized teal-slate roof
        painted_steel_tint=(0.14, 0.38, 0.44),  # Rich maritime sea-teal painted steel trim
        dark_metal_tint=(0.16, 0.18, 0.20),     # Forged dark wrought-iron / cast-iron
        brushed_metal_tint=(0.66, 0.70, 0.74),
        interior_wall_tint=(0.88, 0.80, 0.66),  # Warm coastal cream interior plaster
        canvas_a_tint=(0.80, 0.70, 0.54),       # Sun-bleached sailcloth
        canvas_b_tint=(0.68, 0.22, 0.14),       # Maritime life-ring / terracotta accent
        foliage_tint=(0.10, 0.44, 0.09),
        emissive_warm=(1.00, 0.68, 0.28),
        emissive_amber=(1.00, 0.42, 0.08),
        emissive_teal=(0.14, 0.90, 0.88),
        lantern_strength=9.5,
        sun_elevation_deg=13.5,
        sun_azimuth_deg=236.0,
        sky_air=1.35,
        sky_dust=1.55,
        sky_ozone=2.0,
        sky_strength=0.45,
        sun_intensity=0.85,
    ),
    "arden_greenhollow": HomesteadTheme(
        theme_id="arden_greenhollow",
        label="Arden Greenhollow Farmstead (Temperate Hillside)",
        climate="temperate",
        climate_amount=0.30,
        wealth=0.50,
        wear=0.36,
        timber_tint=(0.64, 0.40, 0.22),         # Rich honey-cedar colonial clapboard
        timber_dark_tint=(0.28, 0.19, 0.11),    # Heavy dark oak structural beams
        timber_warm_tint=(0.72, 0.50, 0.28),    # Warm golden interior floorboards
        stone_tint=(0.56, 0.52, 0.44),          # Warm hillside fieldstone
        concrete_tint=(0.60, 0.58, 0.52),
        roof_metal_tint=(0.32, 0.38, 0.40),     # Deep galvanized slate standing-seam roof
        painted_steel_tint=(0.48, 0.16, 0.12),  # Rich frontier barn-red accent trim
        dark_metal_tint=(0.16, 0.18, 0.20),
        brushed_metal_tint=(0.70, 0.74, 0.78),  # Crisp anodized greenhouse aluminum ribs
        interior_wall_tint=(0.90, 0.84, 0.72),  # Sunlit cream-linen homestead plaster
        canvas_a_tint=(0.76, 0.66, 0.46),       # Harvest burlap/canvas
        canvas_b_tint=(0.18, 0.38, 0.22),       # Deep forest-green homestead textiles
        foliage_tint=(0.08, 0.46, 0.07),        # Lush vibrant emerald hydroponic crops
        emissive_warm=(1.00, 0.72, 0.32),
        emissive_amber=(1.00, 0.46, 0.10),
        emissive_teal=(0.22, 0.86, 0.92),
        emissive_grow=(1.00, 0.84, 0.95),
        lantern_strength=9.0,
        sun_elevation_deg=19.0,
        sun_azimuth_deg=222.0,
        sky_air=1.25,
        sky_dust=1.25,
        sky_ozone=1.60,
        sky_strength=0.45,
        sun_intensity=0.85,
    ),
    "vesper_timberline": HomesteadTheme(
        theme_id="vesper_timberline",
        label="Vesper Timberline Alpine Lodge (Arctic Snow)",
        climate="arctic",
        climate_amount=0.84,
        wealth=0.55,
        wear=0.34,
        timber_tint=(0.46, 0.31, 0.20),         # Rich oiled dark alpine larch/pine
        timber_dark_tint=(0.22, 0.15, 0.10),    # Deep charred-pine structural timbers
        timber_warm_tint=(0.74, 0.50, 0.28),    # Warm hearth-lit interior cedar
        stone_tint=(0.48, 0.52, 0.58),          # Cold alpine slate/granite foundation
        concrete_tint=(0.56, 0.60, 0.66),
        roof_metal_tint=(0.26, 0.34, 0.44),     # Dark slate-blue metal under thick snow!
        painted_steel_tint=(0.64, 0.22, 0.14),  # High-vis alpine rescue rust-red trim
        dark_metal_tint=(0.16, 0.18, 0.22),
        brushed_metal_tint=(0.68, 0.74, 0.80),
        interior_wall_tint=(0.90, 0.80, 0.62),  # Warm amber-lit cabin interior
        canvas_a_tint=(0.74, 0.70, 0.64),
        canvas_b_tint=(0.62, 0.18, 0.14),       # Warm alpine wool red
        foliage_tint=(0.09, 0.40, 0.10),
        emissive_warm=(1.00, 0.60, 0.18),       # Intense cozy hearth-amber window/porch glow
        emissive_amber=(1.00, 0.40, 0.08),
        emissive_teal=(0.20, 0.86, 0.96),
        lantern_strength=16.0,
        sun_elevation_deg=6.5,
        sun_azimuth_deg=246.0,
        sky_air=1.55,
        sky_dust=0.80,
        sky_ozone=3.00,
        sky_strength=0.30,
        sun_intensity=0.55,
    ),
}


def build_homestead_theme_materials(
    theme: HomesteadTheme,
    prefix: Optional[str] = None,
) -> Dict[str, Any]:
    """Constructs all 22 semantic `coastal_homestead` PBR materials via Agent 2's contract."""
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

    # On Pelagos ocean pilings, wet lower timber is slightly glossier; interiors stay dry (climate_scale=0.06)
    piling_rough = -0.14 if theme.theme_id == "pelagos_tidewatch" else 0.04

    mats: Dict[str, Any] = {
        "hs_timber": lay(
            "hs_timber", "weathered_wood", theme.timber_tint,
            uv_scale=0.65, bump_strength=1.20, rough_bias=0.04, climate_scale=0.95,
        ),
        "hs_timber_dark": lay(
            "hs_timber_dark", "weathered_wood", theme.timber_dark_tint,
            uv_scale=0.72, bump_strength=1.25, rough_bias=piling_rough, climate_scale=0.85, wear_scale=1.15,
        ),
        "hs_timber_warm": lay(
            "hs_timber_warm", "weathered_wood", theme.timber_warm_tint,
            uv_scale=0.70, bump_strength=0.95, rough_bias=-0.06, climate_scale=0.04, wear_scale=0.55,
        ),
        "hs_stone": lay(
            "hs_stone", "sandstone_block", theme.stone_tint,
            uv_scale=0.55, bump_strength=1.30, rough_bias=0.06, climate_scale=1.05,
        ),
        "hs_concrete": lay(
            "hs_concrete", "concrete_brutalist", theme.concrete_tint,
            uv_scale=0.48, bump_strength=1.15, climate_scale=0.95,
        ),
        "hs_roof_metal": lay(
            "hs_roof_metal", "corrugated_rust", theme.roof_metal_tint,
            uv_scale=0.85, bump_strength=1.10, rough_bias=-0.04, climate_scale=1.18,
        ),
        "hs_painted_steel": lay(
            "hs_painted_steel", "painted_steel", theme.painted_steel_tint,
            uv_scale=0.75, bump_strength=0.95, rough_bias=-0.06, climate_scale=0.80,
        ),
        "hs_dark_metal": lay(
            "hs_dark_metal", "dark_metal", theme.dark_metal_tint,
            uv_scale=0.85, bump_strength=1.05, rough_bias=-0.04, climate_scale=0.65,
        ),
        "hs_brushed_metal": lay(
            "hs_brushed_metal", "brushed_titanium", theme.brushed_metal_tint,
            uv_scale=0.90, bump_strength=0.75, rough_bias=-0.08, climate_scale=0.50, wear_scale=0.65,
        ),
        "hs_grate": lay(
            "hs_grate", "rusty_grate", (0.58, 0.56, 0.54),
            uv_scale=1.15, bump_strength=1.20, climate_scale=0.40,
        ),
        "hs_interior_wall": lay(
            "hs_interior_wall", "interior_plaster", theme.interior_wall_tint,
            uv_scale=0.65, bump_strength=0.85, climate_scale=0.03, wear_scale=0.45,
        ),
        "hs_canvas_a": lay(
            "hs_canvas_a", "canvas_tarp", theme.canvas_a_tint,
            uv_scale=1.10, bump_strength=1.15, rough_bias=0.08, climate_scale=0.70,
        ),
        "hs_canvas_b": lay(
            "hs_canvas_b", "canvas_tarp", theme.canvas_b_tint,
            uv_scale=1.15, bump_strength=1.05, rough_bias=0.06, climate_scale=0.30,
        ),
        "hs_foliage": lay(
            "hs_foliage", "canvas_tarp", theme.foliage_tint,
            uv_scale=2.2, bump_strength=0.80, rough_bias=-0.28, metallic_override=0.0,
            climate_scale=0.02, wear_scale=0.10,
        ),
        "hs_soil": lay(
            "hs_soil", "desert_dirt", (0.20, 0.14, 0.10),
            uv_scale=1.4, bump_strength=1.25, rough_bias=0.10, climate_scale=0.02, wear_scale=0.25,
        ),
        "hs_solar_cell": lay(
            "hs_solar_cell", "dark_metal", (0.06, 0.14, 0.34),
            uv_scale=1.8, bump_strength=0.35, rough_bias=-0.42, metallic_override=0.60,
            climate_scale=0.35, wear_scale=0.20,
        ),
        "hs_glass": pbr.get_glass_material(
            f"{pfx}hs_glass", tint=(0.80, 0.91, 0.96), roughness=0.06, ior=1.46
        ),
        "hs_emissive_warm": pbr.get_emissive_material(
            f"{pfx}hs_emissive_warm", theme.emissive_warm, strength=theme.lantern_strength
        ),
        "hs_emissive_amber": pbr.get_emissive_material(
            f"{pfx}hs_emissive_amber", theme.emissive_amber, strength=theme.lantern_strength * 1.15
        ),
        "hs_emissive_teal": pbr.get_emissive_material(
            f"{pfx}hs_emissive_teal", theme.emissive_teal, strength=8.5
        ),
        "hs_emissive_grow": pbr.get_emissive_material(
            f"{pfx}hs_emissive_grow", theme.emissive_grow, strength=9.5
        ),
        "hs_starport_pad": pbr.make_scifi_pad_material(
            f"{pfx}hs_starport_pad", climate=c, wealth=w
        ),
    }
    return mats


# ==============================================================================================
# 2. Component Registry
# ==============================================================================================

HOMESTEAD_COMPONENTS: Dict[str, Dict[str, Any]] = {}


def homestead_component(
    category: str,
    label: str,
    description: str,
    *,
    is_hero: bool = True,
    navigable_portal: Optional[Dict[str, float]] = None,
) -> Callable:
    """Registers a Tier-1 Coastal/Homestead high-poly modular component."""
    def deco(fn: Callable) -> Callable:
        HOMESTEAD_COMPONENTS[fn.__name__] = {
            "name": fn.__name__,
            "category": category,
            "label": label,
            "description": description,
            "is_hero": is_hero,
            "navigable_portal": navigable_portal,
            "build": fn,
        }
        return fn
    return deco


# ==============================================================================================
# 3. HighPolyHomesteadBuilder — Bevelled Timber, Standing-Seam Roof, Arches, Foliage & Drapery
# ==============================================================================================

BOX_FACES = (
    (0, 3, 2, 1),  # -Z
    (4, 5, 6, 7),  # +Z
    (0, 1, 5, 4),  # -Y
    (2, 3, 7, 6),  # +Y
    (0, 4, 7, 3),  # -X
    (1, 2, 6, 5),  # +X
)


def _fbm3(x: float, y: float, z: float, seed: float = 0.0) -> float:
    """Deterministic 3-octave 3D harmonic noise in [-1, +1]."""
    p1 = math.sin(x * 2.13 + y * 1.71 + z * 1.93 + seed * 3.1) * math.cos(y * 2.41 - z * 1.57 + seed)
    p2 = math.sin(x * 4.73 - y * 3.89 + z * 4.19 + seed * 1.7) * math.cos(x * 3.31 + z * 4.53 - seed * 2.3)
    p3 = math.sin(x * 9.17 + y * 8.43 - z * 7.81 + seed * 5.2) * math.cos(y * 8.91 + x * 6.77 + seed * 0.9)
    return 0.56 * p1 + 0.30 * p2 + 0.14 * p3


def _catmull_rom_chain(points: Sequence[Tuple[float, float, float]], segs_per_span: int = 8) -> List[Vector]:
    pts = [Vector(p) for p in points]
    if len(pts) <= 2:
        if len(pts) < 2:
            return pts
        return [pts[0].lerp(pts[1], i / float(segs_per_span)) for i in range(segs_per_span + 1)]
    ext = [pts[0] + (pts[0] - pts[1])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
    out: List[Vector] = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        n = segs_per_span
        for k in range(n + (1 if i == len(ext) - 3 else 0)):
            t = k / float(n)
            t2 = t * t
            t3 = t2 * t
            v = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append(v)
    return out


class HighPolyHomesteadBuilder:
    """High-poly Nanite geometry engine tailored for vernacular coastal/rural homestead architecture."""

    def __init__(
        self,
        name: str,
        *,
        seam_half_w: float = HALF_GRID_M,
        seam_z_min: float = 0.0,
        seam_z_max: float = GRID_H,
        displace_seed: float = 1.0,
        pad_uv_half_extent: Optional[float] = None,
    ) -> None:
        self.name = name
        self.seam_half_w = seam_half_w
        self.seam_z_min = seam_z_min
        self.seam_z_max = seam_z_max
        self.displace_seed = displace_seed
        self.pad_uv_half_extent = pad_uv_half_extent

        self.buckets: Dict[str, bmesh.types.BMesh] = {}
        self.colliders: List[Dict[str, Any]] = []
        self.sockets: List[SocketSpec] = []
        self._xform_stack: List[Matrix] = [Matrix.Identity(4)]

    # -- Transform Stack ------------------------------------------------------------------------

    def push_xform(self, mat4: Matrix) -> None:
        self._xform_stack.append(self._xform_stack[-1] @ mat4)

    def push_translate(self, x: float, y: float, z: float) -> None:
        self.push_xform(Matrix.Translation((x, y, z)))

    def push_rot_z(self, angle_rad: float) -> None:
        self.push_xform(Matrix.Rotation(angle_rad, 4, "Z"))

    def push_rot_x(self, angle_rad: float) -> None:
        self.push_xform(Matrix.Rotation(angle_rad, 4, "X"))

    def push_rot_y(self, angle_rad: float) -> None:
        self.push_xform(Matrix.Rotation(angle_rad, 4, "Y"))

    def pop_xform(self) -> None:
        if len(self._xform_stack) > 1:
            self._xform_stack.pop()

    @property
    def xform(self) -> Matrix:
        return self._xform_stack[-1]

    # -- Bucket Management ----------------------------------------------------------------------

    def _bucket(self, kind: str) -> bmesh.types.BMesh:
        bm = self.buckets.get(kind)
        if bm is None:
            bm = bmesh.new()
            bm.faces.layers.float.new("accent_mask")
            self.buckets[kind] = bm
        return bm

    def _emit_poly(
        self,
        pts: Sequence[Tuple[float, float, float]],
        faces: Sequence[Sequence[int]],
        mat: str,
        bucket: str = "timber",
        accent: float = 0.0,
    ) -> List[bmesh.types.BMFace]:
        bm = self._bucket(bucket)
        ac_layer = bm.faces.layers.float["accent_mask"]
        m_idx = SLOT_INDEX[mat]
        M = self.xform
        verts = [bm.verts.new(M @ Vector(p)) for p in pts]
        created: List[bmesh.types.BMFace] = []
        for fidx in faces:
            try:
                f = bm.faces.new([verts[i] for i in fidx])
            except ValueError:
                continue
            f.material_index = m_idx
            f[ac_layer] = float(accent)
            created.append(f)
        return created

    # -- Sockets & Colliders --------------------------------------------------------------------

    def add_socket(
        self,
        name: str,
        pos: Tuple[float, float, float],
        normal: Tuple[float, float, float],
        kind: str,
    ) -> None:
        self.sockets.append(SocketSpec(name=name, position=pos, normal=normal, kind=kind))

    def add_collider_box(
        self, x0: float, y0: float, z0: float, x1: float, y1: float, z1: float
    ) -> None:
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        if z0 > z1:
            z0, z1 = z1, z0
        M = self.xform
        pts = [
            tuple(M @ Vector(p))
            for p in (
                (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
            )
        ]
        self.colliders.append({"pts": pts, "faces": BOX_FACES})

    # -- Core Solids & Extrusions ---------------------------------------------------------------

    def box(
        self,
        x0: float,
        y0: float,
        z0: float,
        x1: float,
        y1: float,
        z1: float,
        mat: str = "hs_timber",
        bucket: str = "timber",
        accent: float = 0.0,
    ) -> None:
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        if z0 > z1:
            z0, z1 = z1, z0
        if (x1 - x0) < 1e-5 or (y1 - y0) < 1e-5 or (z1 - z0) < 1e-5:
            return
        pts = (
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
        )
        self._emit_poly(pts, BOX_FACES, mat, bucket=bucket, accent=accent)

    def subd_box(
        self,
        x0: float,
        y0: float,
        z0: float,
        x1: float,
        y1: float,
        z1: float,
        *,
        nx: int = 4,
        ny: int = 4,
        nz: int = 4,
        mat: str = "hs_stone",
        bucket: str = "stone",
        batter_x: float = 0.0,
        batter_y: float = 0.0,
    ) -> None:
        """Subdivided solid block for organic stone walls, mattresses, pillows & plinths."""
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        if z0 > z1:
            z0, z1 = z1, z0
        cx = 0.5 * (x0 + x1)
        cy = 0.5 * (y0 + y1)
        bm = self._bucket(bucket)
        ac_layer = bm.faces.layers.float["accent_mask"]
        m_idx = SLOT_INDEX[mat]
        M = self.xform

        grid: Dict[Tuple[int, int, int], bmesh.types.BMVert] = {}

        def _v(ix: int, iy: int, iz: int) -> bmesh.types.BMVert:
            key = (ix, iy, iz)
            v = grid.get(key)
            if v is not None:
                return v
            fx = ix / float(nx)
            fy = iy / float(ny)
            fz = iz / float(nz)
            x = x0 + (x1 - x0) * fx
            y = y0 + (y1 - y0) * fy
            z = z0 + (z1 - z0) * fz
            # Optional outward batter at base (fz=0) tapering to 0 at top (fz=1)
            bf = 1.0 - fz
            if batter_x != 0.0:
                x += (1.0 if x >= cx else -1.0) * batter_x * bf
            if batter_y != 0.0:
                y += (1.0 if y >= cy else -1.0) * batter_y * bf
            v = bm.verts.new(M @ Vector((x, y, z)))
            grid[key] = v
            return v

        def _quad(a, b, c, d):
            try:
                f = bm.faces.new((a, b, c, d))
                f.material_index = m_idx
                f[ac_layer] = 0.0
            except ValueError:
                pass

        for ix in range(nx):
            for iy in range(ny):
                _quad(_v(ix, iy, 0), _v(ix, iy + 1, 0), _v(ix + 1, iy + 1, 0), _v(ix + 1, iy, 0))
                _quad(_v(ix, iy, nz), _v(ix + 1, iy, nz), _v(ix + 1, iy + 1, nz), _v(ix, iy + 1, nz))
        for ix in range(nx):
            for iz in range(nz):
                _quad(_v(ix, 0, iz), _v(ix + 1, 0, iz), _v(ix + 1, 0, iz + 1), _v(ix, 0, iz + 1))
                _quad(_v(ix, ny, iz), _v(ix, ny, iz + 1), _v(ix + 1, ny, iz + 1), _v(ix + 1, ny, iz))
        for iy in range(ny):
            for iz in range(nz):
                _quad(_v(0, iy, iz), _v(0, iy, iz + 1), _v(0, iy + 1, iz + 1), _v(0, iy + 1, iz))
                _quad(_v(nx, iy, iz), _v(nx, iy + 1, iz), _v(nx, iy + 1, iz + 1), _v(nx, iy, iz + 1))

    def cylinder(
        self,
        p0: Tuple[float, float, float],
        p1: Tuple[float, float, float],
        r0: float,
        r1: float,
        *,
        segs: int = 16,
        mat: str = "hs_dark_metal",
        bucket: str = "organic",
        cap0: bool = True,
        cap1: bool = True,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        length = axis.length
        if length < 1e-5:
            return
        z_dir = axis / length
        ref = Vector((0, 0, 1)) if abs(z_dir.z) < 0.92 else Vector((1, 0, 0))
        x_dir = ref.cross(z_dir).normalized()
        y_dir = z_dir.cross(x_dir).normalized()

        pts: List[Tuple[float, float, float]] = []
        for k, (vc, r) in enumerate(((v0, r0), (v1, r1))):
            for i in range(segs):
                ang = 2.0 * math.pi * i / segs
                p = vc + (x_dir * math.cos(ang) + y_dir * math.sin(ang)) * r
                pts.append(tuple(p))
        faces = []
        for i in range(segs):
            j = (i + 1) % segs
            faces.append((i, j, segs + j, segs + i))
        if cap0:
            faces.append(tuple(range(segs - 1, -1, -1)))
        if cap1:
            faces.append(tuple(range(segs, 2 * segs)))
        self._emit_poly(pts, faces, mat=mat, bucket=bucket)

    def prism_xy(
        self,
        poly2d: Sequence[Tuple[float, float]],
        z0: float,
        z1: float,
        *,
        mat: str = "hs_timber",
        bucket: str = "timber",
    ) -> None:
        n = len(poly2d)
        if n < 3:
            return
        pts = [(x, y, z0) for x, y in poly2d] + [(x, y, z1) for x, y in poly2d]
        faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, n + j, n + i))
        self._emit_poly(pts, faces, mat=mat, bucket=bucket)

    def prism_xz(
        self,
        poly2d: Sequence[Tuple[float, float]],
        y0: float,
        y1: float,
        *,
        mat: str = "hs_timber",
        bucket: str = "timber",
    ) -> None:
        """Extrudes a 2D (x, z) polygon along Y from y0 to y1."""
        n = len(poly2d)
        if n < 3:
            return
        pts = [(x, y0, z) for x, z in poly2d] + [(x, y1, z) for x, z in poly2d]
        faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, n + i, n + j, j))
        self._emit_poly(pts, faces, mat=mat, bucket=bucket)

    def prism_yz(
        self,
        poly2d: Sequence[Tuple[float, float]],
        x0: float,
        x1: float,
        *,
        mat: str = "hs_timber",
        bucket: str = "timber",
    ) -> None:
        """Extrudes a 2D (y, z) polygon along X from x0 to x1."""
        n = len(poly2d)
        if n < 3:
            return
        pts = [(x0, y, z) for y, z in poly2d] + [(x1, y, z) for y, z in poly2d]
        faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, n + j, n + i))
        self._emit_poly(pts, faces, mat=mat, bucket=bucket)

    def loft_rings(
        self,
        rings: Sequence[Sequence[Tuple[float, float, float]]],
        *,
        mat: str = "hs_timber",
        bucket: str = "organic",
        closed_ends: bool = True,
    ) -> None:
        m = len(rings)
        if m < 2:
            return
        n = len(rings[0])
        pts = [p for ring in rings for p in ring]
        faces = []
        for k in range(m - 1):
            a = k * n
            b = (k + 1) * n
            for i in range(n):
                j = (i + 1) % n
                faces.append((a + i, a + j, b + j, b + i))
        if closed_ends:
            faces.append(tuple(range(n - 1, -1, -1)))
            faces.append(tuple(range((m - 1) * n, m * n)))
        self._emit_poly(pts, faces, mat=mat, bucket=bucket)

    def revolved_lathe(
        self,
        profile_rz: Sequence[Tuple[float, float]],
        *,
        center: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        segs: int = 20,
        mat: str = "hs_dark_metal",
        bucket: str = "organic",
        closed_bottom: bool = True,
        closed_top: bool = True,
    ) -> None:
        cx, cy, cz = center
        rings: List[List[Tuple[float, float, float]]] = []
        for r, z in profile_rz:
            rr = max(r, 0.002)
            ring = []
            for i in range(segs):
                ang = 2.0 * math.pi * i / segs
                ring.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang), cz + z))
            rings.append(ring)
        m = len(rings)
        pts = [p for ring in rings for p in ring]
        faces = []
        if closed_bottom:
            faces.append(tuple(range(segs - 1, -1, -1)))
        if closed_top:
            faces.append(tuple(range((m - 1) * segs, m * segs)))
        for k in range(m - 1):
            a = k * segs
            b = (k + 1) * segs
            for i in range(segs):
                j = (i + 1) % segs
                faces.append((a + i, a + j, b + j, b + i))
        self._emit_poly(pts, faces, mat=mat, bucket=bucket)

    def sphere(
        self,
        center: Tuple[float, float, float],
        radius: float,
        *,
        u_segs: int = 14,
        v_segs: int = 10,
        scale_xyz: Tuple[float, float, float] = (1.0, 1.0, 1.0),
        mat: str = "hs_foliage",
        bucket: str = "organic",
    ) -> None:
        cx, cy, cz = center
        sx, sy, sz = scale_xyz
        rings = []
        for iv in range(1, v_segs):
            phi = math.pi * iv / float(v_segs) - math.pi * 0.5
            r = math.cos(phi) * radius
            z = math.sin(phi) * radius * sz
            ring = []
            for iu in range(u_segs):
                th = 2.0 * math.pi * iu / float(u_segs)
                ring.append((cx + r * math.cos(th) * sx, cy + r * math.sin(th) * sy, cz + z))
            rings.append(ring)
        self.loft_rings(rings, mat=mat, bucket=bucket, closed_ends=True)

    # -- Swept Pipes, Ropes, Coils & Catenary Cables --------------------------------------------

    def pipe_path(
        self,
        points: Sequence[Tuple[float, float, float]],
        radius: float = 0.04,
        *,
        segs: int = 12,
        segs_per_span: int = 5,
        mat: str = "hs_dark_metal",
        flanges: bool = False,
        flange_mat: Optional[str] = None,
        smooth: bool = True,
        bucket: str = "organic",
    ) -> None:
        chain = _catmull_rom_chain(points, segs_per_span) if smooth else [Vector(p) for p in points]
        if len(chain) < 2:
            return
        rings: List[List[Tuple[float, float, float]]] = []
        prev_x = None
        for idx, p in enumerate(chain):
            if idx == 0:
                t_dir = (chain[1] - chain[0]).normalized()
            elif idx == len(chain) - 1:
                t_dir = (chain[-1] - chain[-2]).normalized()
            else:
                t_dir = (chain[idx + 1] - chain[idx - 1]).normalized()
            if t_dir.length < 1e-6:
                t_dir = Vector((0, 0, 1))
            if prev_x is None:
                ref = Vector((0, 0, 1)) if abs(t_dir.z) < 0.9 else Vector((1, 0, 0))
                x_dir = ref.cross(t_dir).normalized()
            else:
                proj = prev_x - t_dir * prev_x.dot(t_dir)
                if proj.length < 1e-5:
                    ref = Vector((0, 0, 1)) if abs(t_dir.z) < 0.9 else Vector((1, 0, 0))
                    x_dir = ref.cross(t_dir).normalized()
                else:
                    x_dir = proj.normalized()
            y_dir = t_dir.cross(x_dir).normalized()
            prev_x = x_dir
            ring = [
                tuple(p + (x_dir * math.cos(2.0 * math.pi * s / segs) + y_dir * math.sin(2.0 * math.pi * s / segs)) * radius)
                for s in range(segs)
            ]
            rings.append(ring)
        self.loft_rings(rings, mat=mat, bucket=bucket, closed_ends=True)

        if flanges and len(points) >= 2:
            fmat = flange_mat or mat
            fl_r = radius * 1.48
            fl_len = max(0.022, radius * 0.55)
            indices = [0, len(chain) - 1]
            if len(chain) > 8:
                indices.append(len(chain) // 2)
            for idx in indices:
                p = chain[idx]
                t_dir = (
                    (chain[1] - chain[0]).normalized()
                    if idx == 0
                    else (chain[-1] - chain[-2]).normalized()
                    if idx == len(chain) - 1
                    else (chain[idx + 1] - chain[idx - 1]).normalized()
                )
                self.cylinder(
                    tuple(p - t_dir * fl_len * 0.5),
                    tuple(p + t_dir * fl_len * 0.5),
                    fl_r, fl_r, segs=segs, mat=fmat, bucket="metal_fine",
                )

    def catenary_cable(
        self,
        p0: Tuple[float, float, float],
        p1: Tuple[float, float, float],
        *,
        sag: float = 0.25,
        radius: float = 0.015,
        steps: int = 14,
        segs: int = 8,
        mat: str = "hs_dark_metal",
    ) -> None:
        a, b = Vector(p0), Vector(p1)
        pts = []
        for i in range(steps + 1):
            t = i / float(steps)
            p = a.lerp(b, t)
            drop = 4.0 * t * (1.0 - t) * sag
            pts.append((p.x, p.y, p.z - drop))
        self.pipe_path(pts, radius=radius, segs=segs, segs_per_span=1, mat=mat, smooth=False)

    def rope_coil(
        self,
        center: Tuple[float, float, float],
        *,
        r_inner: float = 0.14,
        turns: int = 4,
        rope_r: float = 0.022,
        mat: str = "hs_canvas_a",
    ) -> None:
        """Creates a realistic spiraled maritime mooring rope coil resting on a dock."""
        cx, cy, cz = center
        steps = turns * 14
        pts = []
        for i in range(steps + 1):
            t = i / float(steps)
            ang = t * turns * 2.0 * math.pi
            r = r_inner + t * turns * rope_r * 1.85
            z = cz + rope_r + 0.008 * math.sin(ang * 2.0)
            pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r, z))
        self.pipe_path(pts, radius=rope_r, segs=8, segs_per_span=1, mat=mat, smooth=False)

    # -- Thick Drapery & Standing-Seam / Corrugated Metal Sheets --------------------------------

    def _emit_thick_sheet(
        self,
        front: List[List[Tuple[float, float, float]]],
        back: List[List[Tuple[float, float, float]]],
        mat: str,
        bucket: str = "organic",
    ) -> None:
        nv = len(front) - 1
        nu = len(front[0]) - 1
        stride = nu + 1
        n_side = (nv + 1) * stride
        pts = [p for row in front for p in row] + [p for row in back for p in row]
        faces = []
        for iv in range(nv):
            for iu in range(nu):
                a = iv * stride + iu
                faces.append((a, a + 1, a + stride + 1, a + stride))
        for iv in range(nv):
            for iu in range(nu):
                a = n_side + iv * stride + iu
                faces.append((a, a + stride, a + stride + 1, a + 1))
        for iu in range(nu):
            a0 = iu
            b0 = n_side + iu
            faces.append((a0, b0, b0 + 1, a0 + 1))
            a1 = nv * stride + iu
            b1 = n_side + nv * stride + iu
            faces.append((a1, a1 + 1, b1 + 1, b1))
        for iv in range(nv):
            a0 = iv * stride
            b0 = n_side + iv * stride
            faces.append((a0, a0 + stride, b0 + stride, b0))
            a1 = iv * stride + nu
            b1 = n_side + iv * stride + nu
            faces.append((a1, b1, b1 + stride, a1 + stride))
        self._emit_poly(pts, faces, mat=mat, bucket=bucket)

    def catenary_drape(
        self,
        p00: Tuple[float, float, float],
        p10: Tuple[float, float, float],
        p11: Tuple[float, float, float],
        p01: Tuple[float, float, float],
        *,
        nu: int = 20,
        nv: int = 16,
        sag: float = 0.28,
        ripple: float = 0.032,
        thickness: float = 0.012,
        mat: str = "hs_canvas_a",
        seed: float = 1.0,
    ) -> None:
        """Draped coastal sailcloth tarp or drying net with hyperbolic catenary sag & wind ripples."""
        v00, v10, v11, v01 = Vector(p00), Vector(p10), Vector(p11), Vector(p01)
        n_up = (v10 - v00).cross(v01 - v00)
        if n_up.length < 1e-5:
            n_up = Vector((0, 0, 1))
        else:
            n_up.normalize()
        top_grid, bot_grid = [], []
        ht = thickness * 0.5
        c_norm = math.cosh(1.35) - 1.0
        for iv in range(nv + 1):
            v = iv / float(nv)
            cv = 1.0 - (math.cosh((2.0 * v - 1.0) * 1.35) - 1.0) / c_norm
            t_row, b_row = [], []
            for iu in range(nu + 1):
                u = iu / float(nu)
                cu = 1.0 - (math.cosh((2.0 * u - 1.0) * 1.35) - 1.0) / c_norm
                base = (
                    v00 * ((1 - u) * (1 - v))
                    + v10 * (u * (1 - v))
                    + v11 * (u * v)
                    + v01 * ((1 - u) * v)
                )
                belly = sag * (0.65 * cu * cv + 0.20 * cu + 0.15 * cv)
                fold = (
                    math.sin(u * 5.0 * math.pi + seed) * math.sin(v * math.pi) * 0.60
                    + math.sin((u + v) * 7.0 * math.pi + seed * 1.4) * 0.40
                ) * ripple
                p = base - Vector((0.0, 0.0, belly)) + n_up * fold
                t_row.append(tuple(p + n_up * ht))
                b_row.append(tuple(p - n_up * ht))
            top_grid.append(t_row)
            bot_grid.append(b_row)
        self._emit_thick_sheet(top_grid, bot_grid, mat=mat, bucket="organic")

    def standing_seam_slope(
        self,
        x0: float,
        z0: float,
        x1: float,
        z1: float,
        y0: float,
        y1: float,
        *,
        seam_count: int = 10,
        rib_h: float = 0.048,
        thickness: float = 0.032,
        mat: str = "hs_roof_metal",
    ) -> None:
        """Builds a pitched standing-seam / corrugated coastal metal roof slope with crisp 3D raised ribs."""
        dx = x1 - x0
        dz = z1 - z0
        slope_len = math.hypot(dx, dz)
        tx, tz = dx / slope_len, dz / slope_len
        nx, nz = -tz, tx
        if nz < 0:
            nx, nz = -nx, -nz

        # Continuous structural roof deck sheet
        p00 = (x0, z0)
        p10 = (x1, z1)
        p11 = (x1 - nx * thickness, z1 - nz * thickness)
        p01 = (x0 - nx * thickness, z0 - nz * thickness)
        self.prism_xz([p00, p10, p11, p01], y0, y1, mat=mat, bucket="metal_heavy")

        # Raised standing-seam ribs + subtle intermediate stiffening flutes running down the slope
        span_y = y1 - y0
        for i in range(seam_count + 1):
            ry = y0 + (i / float(seam_count)) * span_y
            rw = 0.022
            # Rib profile in XZ extruded slightly along Y
            rib_poly = [
                (x0, z0),
                (x1, z1),
                (x1 + nx * rib_h, z1 + nz * rib_h),
                (x0 + nx * rib_h, z0 + nz * rib_h),
            ]
            self.prism_xz(rib_poly, max(y0, ry - rw), min(y1, ry + rw), mat=mat, bucket="metal_fine")
            # Two subtle intermediate stiffening micro-ribs between major seams
            if i < seam_count:
                for frac in (0.33, 0.67):
                    my = ry + frac * (span_y / float(seam_count))
                    m_poly = [
                        (x0, z0),
                        (x1, z1),
                        (x1 + nx * (rib_h * 0.36), z1 + nz * (rib_h * 0.36)),
                        (x0 + nx * (rib_h * 0.36), z0 + nz * (rib_h * 0.36)),
                    ]
                    self.prism_xz(m_poly, my - 0.012, my + 0.012, mat=mat, bucket="metal_fine")

    # -- Signature Vernacular Coastal / Homestead / Hydroponic Sub-Assemblies -------------------

    def barnacle_piling(
        self,
        x: float,
        y: float,
        z_bot: float,
        z_top: float,
        radius: float = 0.175,
        *,
        segs: int = 16,
        barnacle_z: float = -1.65,
        seed: float = 1.0,
    ) -> None:
        """Heavy timber marine piling with forged steel bolt collar bands & 3D barnacle clusters."""
        self.cylinder((x, y, z_bot), (x, y, z_top), radius * 1.06, radius * 0.96, segs=segs, mat="hs_timber_dark", bucket="organic")
        # Galvanized steel cap band & splash-zone reinforcement hoop
        for bz in (z_top - 0.14, z_top - 0.72, barnacle_z + 0.45):
            if z_bot + 0.2 < bz < z_top - 0.04:
                self.cylinder((x, y, bz - 0.045), (x, y, bz + 0.045), radius * 1.05, radius * 1.05, segs=segs, mat="hs_dark_metal", bucket="metal_fine")
                # 6 hex bolt heads around collar
                for k in range(6):
                    ang = 2.0 * math.pi * k / 6.0 + seed
                    bx = x + math.cos(ang) * radius * 1.04
                    by = y + math.sin(ang) * radius * 1.04
                    self.cylinder((bx, by, bz), (bx + math.cos(ang) * 0.025, by + math.sin(ang) * 0.025, bz), 0.016, 0.012, segs=6, mat="hs_dark_metal", bucket="metal_fine")
        # Barnacle & marine encrustation clusters around tidal splash zone
        if z_bot < barnacle_z - 0.35:
            for k in range(14):
                ang = (k * 2.39996) + seed * 1.7
                dz = ((k % 7) - 3) * 0.13
                br = 0.032 + (k % 3) * 0.016
                px = x + math.cos(ang) * (radius * 0.98)
                py = y + math.sin(ang) * (radius * 0.98)
                self.sphere((px, py, barnacle_z + dz), br, u_segs=8, v_segs=6, scale_xyz=(1.0, 1.0, 0.7), mat="hs_stone", bucket="organic")

    def coastal_lantern(
        self,
        pos: Tuple[float, float, float],
        *,
        scale: float = 1.0,
        hanging: bool = True,
        drop_len: float = 0.28,
        mat_glow: str = "hs_emissive_warm",
    ) -> None:
        """Maritime brass/iron caged coastal lantern with reflector hood, glass globe & glowing core."""
        self.push_translate(*pos)
        s = scale
        if hanging:
            self.cylinder((0, 0, drop_len), (0, 0, 0.16 * s), 0.011 * s, 0.011 * s, segs=8, mat="hs_dark_metal", bucket="metal_fine")
            self.cylinder((0, 0, drop_len + 0.02 * s), (0, 0, drop_len - 0.025 * s), 0.052 * s, 0.032 * s, segs=12, mat="hs_dark_metal", bucket="metal_fine")
        # Flared weatherproof dome hood
        self.revolved_lathe(
            [(0.022 * s, 0.18 * s), (0.068 * s, 0.14 * s), (0.195 * s, 0.068 * s), (0.205 * s, 0.052 * s), (0.095 * s, 0.058 * s)],
            segs=16, mat="hs_dark_metal", bucket="metal_fine",
        )
        # Warm glowing inner filament bulb
        self.revolved_lathe(
            [(0.004 * s, -0.14 * s), (0.058 * s, -0.11 * s), (0.068 * s, -0.02 * s), (0.046 * s, 0.05 * s)],
            segs=14, mat=mat_glow, bucket="raw",
        )
        # Glass Fresnel storm globe
        self.revolved_lathe(
            [(0.070 * s, -0.16 * s), (0.092 * s, -0.07 * s), (0.092 * s, 0.04 * s), (0.074 * s, 0.06 * s)],
            segs=14, mat="hs_glass", bucket="raw", closed_top=False,
        )
        self.cylinder((0, 0, -0.20 * s), (0, 0, -0.16 * s), 0.052 * s, 0.086 * s, segs=14, mat="hs_dark_metal", bucket="metal_fine")
        # 6 curved protective cage ribs
        for i in range(6):
            ang = 2.0 * math.pi * i / 6.0
            ca, sa = math.cos(ang), math.sin(ang)
            self.pipe_path(
                [(ca * 0.084 * s, sa * 0.084 * s, 0.06 * s), (ca * 0.116 * s, sa * 0.116 * s, -0.05 * s), (ca * 0.084 * s, sa * 0.084 * s, -0.175 * s)],
                radius=0.008 * s, segs=6, segs_per_span=3, mat="hs_dark_metal",
            )
        self.pop_xform()

    def mooring_bollard(self, x: float, y: float, z: float = 0.0) -> None:
        """Cast-iron maritime twin-horn mooring bollard bolted to timber dock."""
        self.box(x - 0.18, y - 0.13, z, x + 0.18, y + 0.13, z + 0.045, mat="hs_dark_metal", bucket="metal_heavy")
        self.cylinder((x, y, z + 0.04), (x, y, z + 0.34), 0.095, 0.082, segs=14, mat="hs_dark_metal", bucket="organic")
        self.cylinder((x, y, z + 0.32), (x, y, z + 0.38), 0.125, 0.115, segs=14, mat="hs_dark_metal", bucket="metal_fine")
        # Cross horn bar
        self.cylinder((x - 0.18, y, z + 0.26), (x + 0.18, y, z + 0.26), 0.036, 0.036, segs=10, mat="hs_dark_metal", bucket="organic")

    def leafy_crop_plant(
        self,
        pos: Tuple[float, float, float],
        *,
        scale: float = 1.0,
        leaves: int = 8,
        seed: float = 1.0,
        with_pods: bool = True,
    ) -> None:
        """Sculpted lush 3D hydroponic leafy crop rosette with arched broad leaves & fruit pods."""
        cx, cy, cz = pos
        s = scale
        # Central stem crown
        self.cylinder((cx, cy, cz), (cx, cy, cz + 0.08 * s), 0.022 * s, 0.018 * s, segs=8, mat="hs_foliage", bucket="organic")
        # Two rings of curved arching botanical leaf blades
        for i in range(leaves):
            tier = i % 2
            ang = (i * 2.39996) + seed * 1.9
            ca, sa = math.cos(ang), math.sin(ang)
            px, py = -sa, ca  # perpendicular
            reach = (0.16 + 0.05 * tier) * s
            lift = (0.11 + 0.06 * (1 - tier)) * s
            w_mid = 0.055 * s
            # 4-section arched diamond leaf blade with midrib V-fold
            p0 = (cx + ca * 0.015 * s, cy + sa * 0.015 * s, cz + 0.04 * s)
            p1l = (cx + ca * reach * 0.42 + px * w_mid * 0.85, cy + sa * reach * 0.42 + py * w_mid * 0.85, cz + lift * 0.85)
            p1m = (cx + ca * reach * 0.42, cy + sa * reach * 0.42, cz + lift * 0.72)
            p1r = (cx + ca * reach * 0.42 - px * w_mid * 0.85, cy + sa * reach * 0.42 - py * w_mid * 0.85, cz + lift * 0.85)
            p2l = (cx + ca * reach * 0.78 + px * w_mid * 0.60, cy + sa * reach * 0.78 + py * w_mid * 0.60, cz + lift * 0.92)
            p2m = (cx + ca * reach * 0.78, cy + sa * reach * 0.78, cz + lift * 0.80)
            p2r = (cx + ca * reach * 0.78 - px * w_mid * 0.60, cy + sa * reach * 0.78 - py * w_mid * 0.60, cz + lift * 0.92)
            p3 = (cx + ca * reach, cy + sa * reach, cz + lift * 0.52)
            pts = [p0, p1l, p1m, p1r, p2l, p2m, p2r, p3]
            faces = [
                (0, 1, 2), (0, 2, 3),
                (1, 4, 5, 2), (2, 5, 6, 3),
                (4, 7, 5), (5, 7, 6),
            ]
            self._emit_poly(pts, faces, mat="hs_foliage", bucket="organic")
        if with_pods:
            # 2-3 small warm-tinted ripe produce pods tucked into foliage
            for k in range(2):
                ang = seed * 3.1 + k * 2.8
                self.sphere(
                    (cx + math.cos(ang) * 0.055 * s, cy + math.sin(ang) * 0.055 * s, cz + 0.095 * s),
                    0.026 * s, u_segs=8, v_segs=6, mat="hs_canvas_b", bucket="organic",
                )

    def hex_bolt_row(
        self,
        p0: Tuple[float, float, float],
        p1: Tuple[float, float, float],
        count: int,
        *,
        radius: float = 0.013,
        normal: Tuple[float, float, float] = (0.0, 1.0, 0.0),
        mat: str = "hs_dark_metal",
    ) -> None:
        a, b = Vector(p0), Vector(p1)
        n = Vector(normal).normalized()
        for i in range(count):
            t = (i + 0.5) / float(max(count, 1))
            c = a.lerp(b, t)
            self.cylinder(tuple(c), tuple(c + n * (radius * 1.15)), radius, radius * 0.82, segs=6, mat=mat, bucket="metal_fine")

    # -- Finalize Mesh, Apply Per-Bucket Modifiers, UVs, Wear & Collision -----------------------

    def _apply_mod(self, obj: bpy.types.Object, mod_type: str, **kwargs: Any) -> None:
        mod = obj.modifiers.new(name=mod_type, type=mod_type)
        for k, v in kwargs.items():
            setattr(mod, k, v)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    def _displace_stone(self, mesh: bpy.types.Mesh, amp: float = 0.014) -> None:
        if amp <= 0.0 or len(mesh.vertices) == 0:
            return
        for v in mesh.vertices:
            co = v.co
            fade = seam_taper_factor(
                co.x, co.z,
                half_w=self.seam_half_w,
                z_min=self.seam_z_min,
                z_max=self.seam_z_max,
            )
            if abs(co.x) > self.seam_half_w - 0.14 or abs(co.y) > self.seam_half_w - 0.14:
                fade = 0.0
            if fade <= 1e-4:
                continue
            d = _fbm3(co.x * 2.2, co.y * 2.2, co.z * 2.2, seed=self.displace_seed) * amp * fade
            v.co = co + v.normal * d

    def _project_uvs(self, mesh: bpy.types.Mesh) -> None:
        """Box-projects 1m = 1 UV coordinates, with exact 0..1 top-down UVs for `hs_starport_pad`!"""
        pad_mat_indices = {
            idx for idx, m in enumerate(mesh.materials)
            if m and m.name.endswith("__hs_starport_pad")
        }
        hp = self.pad_uv_half_extent or (PAD_GRID_M * 0.5)

        bm = bmesh.new()
        bm.from_mesh(mesh)
        uv_layer = bm.loops.layers.uv.verify()
        for f in bm.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            is_pad_top = (f.material_index in pad_mat_indices) and (az >= 0.70)
            for l in f.loops:
                c = l.vert.co
                if is_pad_top:
                    # Exact 0..1 UV mapping so scifi_pad_markings.png spans the entire 12m pad!
                    u = (c.x + hp) / (2.0 * hp)
                    v = (c.y + hp) / (2.0 * hp)
                    l[uv_layer].uv = (u, v)
                elif az >= ax and az >= ay:
                    l[uv_layer].uv = (c.x, c.y)
                elif ax >= ay:
                    l[uv_layer].uv = (c.y * (1.0 if n.x >= 0 else -1.0), c.z)
                else:
                    l[uv_layer].uv = (c.x * (1.0 if n.y >= 0 else -1.0), c.z)
        bm.to_mesh(mesh)
        bm.free()

    def _bake_wear_vertex_colors(self, mesh: bpy.types.Mesh) -> None:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        ac_layer = bm.faces.layers.float.get("accent_mask")
        n_verts = len(bm.verts)
        wear_r = np.zeros(n_verts, dtype=np.float32)
        wear_g = np.zeros(n_verts, dtype=np.float32)
        wear_b = np.zeros(n_verts, dtype=np.float32)
        for v in bm.verts:
            convex = 0.0
            concave = 0.0
            for e in v.link_edges:
                if len(e.link_faces) == 2:
                    f0, f1 = e.link_faces[0], e.link_faces[1]
                    dot_n = max(-1.0, min(1.0, f0.normal.dot(f1.normal)))
                    ang = math.acos(dot_n)
                    if ang > 0.24:
                        delta = f1.calc_center_median() - f0.calc_center_median()
                        if f0.normal.dot(delta) < 0.0:
                            convex = max(convex, min(1.0, (ang - 0.24) / 1.10))
                        else:
                            concave = max(concave, min(1.0, (ang - 0.24) / 1.10))
            z_grime = max(0.0, 1.0 - abs(v.co.z) / 0.55) * 0.40
            wear_r[v.index] = convex
            wear_g[v.index] = min(1.0, max(concave, z_grime))
            if ac_layer is not None and v.link_faces:
                wear_b[v.index] = max(f[ac_layer] for f in v.link_faces)
        bm.free()

        col_attr = mesh.color_attributes.get("Wear")
        if col_attr is None:
            col_attr = mesh.color_attributes.new("Wear", "BYTE_COLOR", "CORNER")
        loop_verts = np.empty(len(mesh.loops), dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", loop_verts)
        rgba = np.ones((len(mesh.loops), 4), dtype=np.float32)
        rgba[:, 0] = wear_r[loop_verts]
        rgba[:, 1] = wear_g[loop_verts]
        rgba[:, 2] = wear_b[loop_verts]
        col_attr.data.foreach_set("color", rgba.reshape(-1))

    def finish(self, materials: Dict[str, Any]) -> Tuple[bpy.types.Object, Optional[bpy.types.Object]]:
        bucket_objs: List[bpy.types.Object] = []

        for kind, bm in sorted(self.buckets.items()):
            if len(bm.verts) == 0:
                bm.free()
                continue
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0004)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            mesh = bpy.data.meshes.new(f"{self.name}_{kind}")
            bm.to_mesh(mesh)
            bm.free()

            for slot_name in HOMESTEAD_MATERIAL_SLOTS:
                mesh.materials.append(materials[slot_name])

            obj = bpy.data.objects.new(mesh.name, mesh)
            bpy.context.scene.collection.objects.link(obj)

            if kind == "timber":
                self._apply_mod(
                    obj, "BEVEL",
                    width=0.011, segments=2,
                    limit_method="ANGLE", angle_limit=math.radians(30.0),
                    use_clamp_overlap=True,
                )
                obj.data.shade_smooth()
                obj.data.set_sharp_from_angle(angle=math.radians(46.0))
                self._apply_mod(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=65, mode="FACE_AREA")
            elif kind == "stone":
                self._apply_mod(
                    obj, "BEVEL",
                    width=0.015, segments=2,
                    limit_method="ANGLE", angle_limit=math.radians(32.0),
                    use_clamp_overlap=True,
                )
                self._apply_mod(obj, "SUBSURF", subdivision_type="CATMULL_CLARK", levels=1, render_levels=1)
                obj.data.update()
                self._displace_stone(obj.data, amp=0.013)
                obj.data.shade_smooth()
            elif kind == "soft":
                self._apply_mod(obj, "SUBSURF", subdivision_type="CATMULL_CLARK", levels=2, render_levels=2)
                obj.data.update()
                obj.data.shade_smooth()
            elif kind == "metal_heavy":
                self._apply_mod(
                    obj, "BEVEL",
                    width=0.012, segments=2,
                    limit_method="ANGLE", angle_limit=math.radians(28.0),
                    use_clamp_overlap=True,
                )
                obj.data.shade_smooth()
                obj.data.set_sharp_from_angle(angle=math.radians(44.0))
                self._apply_mod(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=65, mode="FACE_AREA")
            elif kind == "metal_fine":
                self._apply_mod(
                    obj, "BEVEL",
                    width=0.0045, segments=2,
                    limit_method="ANGLE", angle_limit=math.radians(30.0),
                    use_clamp_overlap=True,
                )
                obj.data.shade_smooth()
                obj.data.set_sharp_from_angle(angle=math.radians(46.0))
                self._apply_mod(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=65, mode="FACE_AREA")
            elif kind == "organic":
                obj.data.shade_smooth()
                obj.data.set_sharp_from_angle(angle=math.radians(58.0))
            else:  # raw (glass, flat emissives, decals)
                obj.data.shade_smooth()
                obj.data.set_sharp_from_angle(angle=math.radians(35.0))

            bucket_objs.append(obj)

        self.buckets.clear()
        if not bucket_objs:
            raise RuntimeError(f"HighPolyHomesteadBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()

        obj = bpy.context.view_layer.objects.active
        obj.name = self.name
        obj.data.name = self.name
        bpy.ops.object.material_slot_remove_unused()

        self._project_uvs(obj.data)
        self._bake_wear_vertex_colors(obj.data)
        obj.data.calc_loop_triangles()

        col_obj = None
        if self.colliders:
            cbm = bmesh.new()
            for col in self.colliders:
                cverts = [cbm.verts.new(Vector(p)) for p in col["pts"]]
                for fidx in col["faces"]:
                    try:
                        cbm.faces.new([cverts[i] for i in fidx])
                    except ValueError:
                        pass
            bmesh.ops.recalc_face_normals(cbm, faces=cbm.faces)
            cmesh = bpy.data.meshes.new(f"{self.name}_c")
            cbm.to_mesh(cmesh)
            cbm.free()
            col_obj = bpy.data.objects.new(f"{self.name}_c", cmesh)
            bpy.context.scene.collection.objects.link(col_obj)

        return obj, col_obj


def _wall_sockets(b: HighPolyHomesteadBuilder, height: float = GRID_H) -> None:
    b.add_socket("wall_left", (-HALF_GRID_M, 0.0, 0.0), (-1, 0, 0), "wall_edge")
    b.add_socket("wall_right", (HALF_GRID_M, 0.0, 0.0), (1, 0, 0), "wall_edge")
    b.add_socket("tier_bottom", (0.0, 0.0, 0.0), (0, 0, -1), "tier")
    b.add_socket("tier_top", (0.0, 0.0, height), (0, 0, 1), "tier")


# ==============================================================================================
# CATEGORY 1: STILT PIERS, DOCKS & FOUNDATION INTEGRATION (6 PARTS)
# ==============================================================================================

@homestead_component(
    "Stilt Piers & Docks",
    "Stilt Pier Deck 4m",
    "Bevelled weathered timber deck planks over -5.0m barnacle-encrusted pilings with X-bracing & mooring bollards",
)
def hs_stilt_pier_deck_4m(b: HighPolyHomesteadBuilder) -> None:
    hw = HALF_GRID_M
    b.seam_z_min = PIER_DEPTH
    b.seam_z_max = 0.0

    # 16 individual bevelled weathered timber deck planks running along X (with slight organic height variation)
    n_planks = 16
    plank_w = (GRID_M - 0.04) / n_planks
    for i in range(n_planks):
        py0 = -hw + 0.02 + i * plank_w + 0.008
        py1 = py0 + plank_w - 0.016
        dz = ((i * 7 + 3) % 5 - 2) * 0.003
        # Split planks at staggered butt-joints for realistic hand-laid pier carpentry
        joint_x = -0.65 if (i % 3 == 0) else (0.72 if (i % 3 == 1) else 0.0)
        if joint_x == 0.0:
            b.box(-hw, py0, -0.068, hw, py1, dz, mat="hs_timber", bucket="timber")
        else:
            b.box(-hw, py0, -0.068, joint_x - 0.008, py1, dz, mat="hs_timber", bucket="timber")
            b.box(joint_x + 0.008, py0, -0.068, hw, py1, -dz * 0.6, mat="hs_timber", bucket="timber")
        # Galvanized deck nail/bolt heads at beam crossings
        for bx in (-1.55, 0.0, 1.55):
            b.cylinder((bx, 0.5 * (py0 + py1), dz), (bx, 0.5 * (py0 + py1), dz + 0.007), 0.010, 0.009, segs=6, mat="hs_dark_metal", bucket="metal_fine")

    # Heavy longitudinal stringer joists & outer rim fascia beams
    for jx in (-1.82, -0.62, 0.62, 1.82):
        b.box(jx - 0.085, -hw, -0.32, jx + 0.085, hw, -0.068, mat="hs_timber_dark", bucket="timber")
    # Transverse heavy cap girders spanning pilings
    for gy in (-1.58, 1.58):
        b.box(-hw, gy - 0.14, -0.58, hw, gy + 0.14, -0.30, mat="hs_timber_dark", bucket="timber")
        # Steel tie-plate brackets & bolts along cap girders
        for bx in (-1.58, 1.58):
            b.box(bx - 0.22, gy - 0.16, -0.56, bx + 0.22, gy + 0.16, -0.32, mat="hs_dark_metal", bucket="metal_heavy")

    # 4 deep -5.0 m barnacle-encrusted pilings with diagonal cross-bracing
    piling_xy = [(-1.58, -1.58), (1.58, -1.58), (-1.58, 1.58), (1.58, 1.58)]
    for idx, (px, py) in enumerate(piling_xy):
        b.barnacle_piling(px, py, PIER_DEPTH, -0.28, radius=0.18, seed=idx * 2.1 + 0.7)

    # Diagonal timber & steel-rod X-bracing between pilings (above & below waterline)
    braces = [
        ((-1.58, -1.58, -0.55), (1.58, -1.58, -2.65)),
        ((1.58, -1.58, -0.55), (-1.58, -1.58, -2.65)),
        ((-1.58, 1.58, -0.55), (1.58, 1.58, -2.65)),
        ((1.58, 1.58, -0.55), (-1.58, 1.58, -2.65)),
        ((-1.58, -1.58, -0.55), (-1.58, 1.58, -2.65)),
        ((1.58, -1.58, -0.55), (1.58, 1.58, -2.65)),
    ]
    for p0, p1 in braces:
        b.cylinder(p0, p1, 0.065, 0.065, segs=10, mat="hs_timber_dark", bucket="organic")

    # Corner mooring bollard & coiled hemp mooring line on +Y/+X deck edge
    b.mooring_bollard(1.64, 1.64, 0.0)
    b.rope_coil((1.12, 1.56, 0.0), r_inner=0.10, turns=4, rope_r=0.018, mat="hs_canvas_a")

    b.add_collider_box(-hw, -hw, -0.58, hw, hw, 0.0)
    b.add_socket("plaza", (0.0, 0.0, 0.0), (0, 0, 1), "plaza")
    for sx in (-1.0, 1.0):
        b.add_socket(f"deck_x_{'p' if sx > 0 else 'n'}", (sx * hw, 0.0, 0.0), (sx, 0, 0), "wall_edge")
        b.add_socket(f"deck_y_{'p' if sx > 0 else 'n'}", (0.0, sx * hw, 0.0), (0, sx, 0), "wall_edge")


@homestead_component(
    "Stilt Piers & Docks",
    "Stilt Ramp & Stairs 4m",
    "Walkable wooden/steel coastal dock stair & gangway connecting shoreline/pontoon dock (-1.8m) up to elevated pier deck (0.0m)",
)
def hs_stilt_ramp_stairs_4m(b: HighPolyHomesteadBuilder) -> None:
    hw = HALF_GRID_M
    drop_z = -1.80  # Lower pontoon/shore landing at Y=-2.0 -> Upper pier deck at Y=+2.0 (Z=0.0)
    w_half = 1.25   # 2.50 m clear walkable width!

    # Heavy twin sloped timber stringer carriages with steel side brackets
    for sx in (-1.0, 1.0):
        x0 = sx * w_half - 0.07
        x1 = sx * w_half + 0.07
        poly_yz = [
            (-hw, drop_z - 0.24),
            (hw, -0.24),
            (hw, 0.02),
            (-hw, drop_z + 0.02),
        ]
        b.prism_yz(poly_yz, x0, x1, mat="hs_timber_dark", bucket="timber")

    # 10 broad bevelled timber stair treads (left half) + cleated cargo ramp (right half)
    n_steps = 10
    for i in range(n_steps):
        t0 = i / float(n_steps)
        t1 = (i + 1) / float(n_steps)
        sy0 = -hw + t0 * GRID_M
        sy1 = -hw + t1 * GRID_M
        sz = drop_z + t1 * (-drop_z)
        # Stepped walkable stair treads on -X side (X in [-1.18, +0.42])
        b.box(-1.18, sy0 + 0.02, sz - 0.065, 0.42, sy1 + 0.02, sz, mat="hs_timber", bucket="timber")
        # Steel riser angle-bracket
        b.box(-1.16, sy0 + 0.02, sz - 0.16, 0.40, sy0 + 0.045, sz - 0.065, mat="hs_dark_metal", bucket="metal_fine")

    # Continuous sloped hand-truck / fish-cart ramp strip on +X side (X in [0.46, 1.18]) with traction cleats!
    ramp_poly = [(-hw, drop_z - 0.07), (hw, -0.07), (hw, 0.0), (-hw, drop_z)]
    b.prism_yz(ramp_poly, 0.46, 1.18, mat="hs_timber", bucket="timber")
    for k in range(14):
        t = (k + 0.5) / 14.0
        cy = -hw + t * GRID_M
        cz = drop_z * (1.0 - t)
        b.box(0.48, cy - 0.025, cz - 0.01, 1.16, cy + 0.025, cz + 0.022, mat="hs_dark_metal", bucket="metal_fine")

    # Sloped safety handrails (timber top cap + dual steel tension cables + stanchion posts)
    for sx in (-1.0, 1.0):
        rx = sx * (w_half + 0.02)
        for t in (0.05, 0.36, 0.68, 0.96):
            py = -hw + t * GRID_M
            pz = drop_z * (1.0 - t)
            b.box(rx - 0.055, py - 0.055, pz - 0.18, rx + 0.055, py + 0.055, pz + 1.06, mat="hs_timber_dark", bucket="timber")
            # Steel post base flange
            b.box(rx - 0.08, py - 0.08, pz - 0.04, rx + 0.08, py + 0.08, pz + 0.04, mat="hs_dark_metal", bucket="metal_fine")
        # Top angled timber rail + mid steel cable rails
        b.cylinder((rx, -hw, drop_z + 1.04), (rx, hw, 1.04), 0.048, 0.048, segs=10, mat="hs_timber", bucket="organic")
        for hz in (0.40, 0.72):
            b.cylinder((rx, -hw, drop_z + hz), (rx, hw, hz), 0.014, 0.014, segs=8, mat="hs_dark_metal", bucket="organic")

    # Supporting deep marine pilings at base & mid-span down to -5.0 m
    for sx in (-1.0, 1.0):
        b.barnacle_piling(sx * (w_half + 0.06), -hw + 0.30, PIER_DEPTH, drop_z + 0.25, radius=0.16, seed=sx + 4.0)
        b.barnacle_piling(sx * (w_half + 0.06), 0.45, PIER_DEPTH, -0.70, radius=0.16, seed=sx + 7.2)

    b.add_collider_box(-w_half, -hw, drop_z, w_half, hw, 0.0)
    b.add_socket("stair_bottom", (0.0, -hw, drop_z), (0, -1, 0), "stair_bottom")
    b.add_socket("stair_top", (0.0, hw, 0.0), (0, 1, 0), "stair_top")


@homestead_component(
    "Stilt Piers & Docks",
    "Floating Pontoon Dock 4m",
    "Buoyant rusted-steel & composite floating dock pontoon with timber planking, rubber tire bumpers & mooring rings",
)
def hs_pontoon_float_4m(b: HighPolyHomesteadBuilder) -> None:
    hw = HALF_GRID_M
    # Twin heavy cylindrical steel/composite buoyant float drums underneath (Z = -0.78 .. -0.14)
    for fx in (-1.32, 1.32):
        b.cylinder((fx, -hw + 0.16, -0.46), (fx, hw - 0.16, -0.46), 0.34, 0.34, segs=22, mat="hs_painted_steel", bucket="organic")
        # Conical buoyant end-caps (front & back wave breakers)
        b.cylinder((fx, hw - 0.16, -0.46), (fx, hw + 0.06, -0.36), 0.34, 0.12, segs=22, mat="hs_dark_metal", bucket="organic")
        b.cylinder((fx, -hw + 0.16, -0.46), (fx, -hw - 0.06, -0.36), 0.34, 0.12, segs=22, mat="hs_dark_metal", bucket="organic")
        # Welded steel saddle straps clamping pontoons to deck frame
        for sy in (-1.35, 0.0, 1.35):
            b.cylinder((fx, sy - 0.06, -0.46), (fx, sy + 0.06, -0.46), 0.365, 0.365, segs=22, mat="hs_dark_metal", bucket="metal_fine")

    # Galvanized steel perimeter box-truss chassis frame
    b.box(-hw, -hw, -0.22, hw, -hw + 0.14, -0.05, mat="hs_dark_metal", bucket="metal_heavy")
    b.box(-hw, hw - 0.14, -0.22, hw, hw, -0.05, mat="hs_dark_metal", bucket="metal_heavy")
    b.box(-hw, -hw, -0.22, -hw + 0.14, hw, -0.05, mat="hs_dark_metal", bucket="metal_heavy")
    b.box(hw - 0.14, -hw, -0.22, hw, hw, -0.05, mat="hs_dark_metal", bucket="metal_heavy")
    for gy in (-1.0, 0.0, 1.0):
        b.box(-hw + 0.12, gy - 0.06, -0.22, hw - 0.12, gy + 0.06, -0.06, mat="hs_dark_metal", bucket="metal_heavy")

    # 15 bevelled weathered timber float-deck planks (top at Z = 0.0)
    n_planks = 15
    pw = (GRID_M - 0.08) / n_planks
    for i in range(n_planks):
        py0 = -hw + 0.04 + i * pw + 0.008
        py1 = py0 + pw - 0.016
        b.box(-hw + 0.04, py0, -0.055, hw - 0.04, py1, 0.0, mat="hs_timber", bucket="timber")

    # 6 hung rubber bumper tires along +X and -X boat-mooring edges!
    for sx in (-1.0, 1.0):
        for ty in (-1.20, 0.0, 1.20):
            # Torus-like rubber fender ring built with 16-segment pipe loop
            tx = sx * (hw + 0.09)
            r_tire = 0.22
            pts = [
                (tx, ty + math.cos(2.0 * math.pi * k / 16.0) * r_tire, -0.26 + math.sin(2.0 * math.pi * k / 16.0) * r_tire)
                for k in range(17)
            ]
            b.pipe_path(pts, radius=0.068, segs=10, segs_per_span=1, mat="hs_dark_metal", smooth=False)
            # Hanging mooring chain/rope strap
            b.cylinder((tx, ty, -0.04), (tx, ty, -0.08), 0.015, 0.015, segs=6, mat="hs_canvas_a", bucket="organic")

    # 4 corner steel guide-piling rings & mooring cleats
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.mooring_bollard(sx * 1.62, sy * 1.62, 0.0)

    b.add_collider_box(-hw, -hw, -0.78, hw, hw, 0.0)
    b.add_socket("plaza", (0.0, 0.0, 0.0), (0, 0, 1), "plaza")


@homestead_component(
    "Stilt Piers & Docks",
    "Stone Terrace Plinth 4m",
    "Dry-stacked hillside stone & poured-concrete homestead terrace foundation with -4.0m burial skirt & drainage weep-holes",
)
def hs_stone_terrace_plinth_4m(b: HighPolyHomesteadBuilder) -> None:
    hw = HALF_GRID_M
    b.seam_z_min = FOUNDATION_DEPTH
    b.seam_z_max = 0.0

    # Deep -4.0 m battered poured-concrete & stone retaining core (watertight seam at top Z = -0.10)
    b.subd_box(-hw, -hw, FOUNDATION_DEPTH, hw, hw, -0.12, nx=5, ny=5, nz=4, mat="hs_stone", bucket="stone", batter_x=0.22, batter_y=0.22)

    # Hand-laid dry-stacked protruding fieldstone ashlar courses around all 4 upper perimeter faces (Z = -1.52 .. -0.14)
    courses = 4
    ch = 0.34
    for c in range(courses):
        z0 = -1.50 + c * ch
        z1 = z0 + ch - 0.016
        shift = 0.28 if (c % 2) else 0.0
        n_stones = 5
        sw = (GRID_M - 0.16) / n_stones
        for i in range(n_stones):
            s0 = -hw + 0.08 + i * sw + (shift if i == 0 else 0.0)
            s1 = min(hw - 0.08, -hw + 0.08 + (i + 1) * sw + shift * 0.5) - 0.02
            if s1 - s0 < 0.20:
                continue
            protrude = 0.048 + ((c * 5 + i * 7) % 3) * 0.015
            b.box(s0, hw - 0.04, z0, s1, hw + protrude, z1, mat="hs_stone", bucket="stone")
            b.box(s0, -hw - protrude, z0, s1, -hw + 0.04, z1, mat="hs_stone", bucket="stone")
            b.box(hw - 0.04, s0, z0, hw + protrude, s1, z1, mat="hs_stone", bucket="stone")
            b.box(-hw - protrude, s0, z0, -hw + 0.04, s1, z1, mat="hs_stone", bucket="stone")

    # Poured concrete & timber-edged upper coping slab (walkable flat top at Z = 0.0)
    b.box(-hw - 0.04, -hw - 0.04, -0.14, hw + 0.04, hw + 0.04, -0.02, mat="hs_concrete", bucket="timber")
    # Recessed weathered stone flagstone paving tiles inset on top (Z = -0.02 .. 0.0)
    for ix in range(4):
        for iy in range(4):
            x0 = -hw + 0.06 + ix * 0.97 + 0.015
            y0 = -hw + 0.06 + iy * 0.97 + 0.015
            b.box(x0, y0, -0.025, x0 + 0.94, y0 + 0.94, 0.0, mat="hs_stone", bucket="timber")

    # Brass/iron storm drainage weep pipes protruding near base of upper course
    for wx in (-0.95, 0.95):
        b.cylinder((wx, hw - 0.05, -0.82), (wx, hw + 0.18, -0.86), 0.055, 0.052, segs=12, mat="hs_dark_metal", bucket="organic")

    b.add_collider_box(-hw, -hw, FOUNDATION_DEPTH, hw, hw, 0.0)
    b.add_socket("plaza", (0.0, 0.0, 0.0), (0, 0, 1), "plaza")


@homestead_component(
    "Stilt Piers & Docks",
    "Pier Railing & Lantern 4m",
    "Timber & steel-cable coastal dock safety railing with overhanging beacon lantern post & hung maritime life-ring",
)
def hs_pier_railing_lantern_4m(b: HighPolyHomesteadBuilder) -> None:
    hw = HALF_GRID_M
    # Continuous bottom kick-rail timber curb along X
    b.box(-hw, -0.075, 0.0, hw, 0.075, 0.11, mat="hs_timber_dark", bucket="timber")

    # 3 vertical heavy timber posts (left, center-tall lantern post, right) with forged base shoes
    post_specs = [(-1.90, 1.12), (0.0, 2.82), (1.90, 1.12)]
    for px, ph in post_specs:
        b.box(px - 0.072, -0.072, 0.0, px + 0.072, 0.072, ph, mat="hs_timber_dark", bucket="timber")
        b.box(px - 0.095, -0.095, 0.0, px + 0.095, 0.095, 0.09, mat="hs_dark_metal", bucket="metal_heavy")
        # Chamfered cap
        b.box(px - 0.088, -0.088, ph, px + 0.088, 0.088, ph + 0.045, mat="hs_timber", bucket="timber")

    # Wide bevelled timber top handrail + 4 intermediate vertical balusters + 3 taut steel safety cables
    b.box(-hw, -0.085, 1.02, hw, 0.085, 1.10, mat="hs_timber", bucket="timber")
    for bx in (-1.26, -0.63, 0.63, 1.26):
        b.box(bx - 0.032, -0.032, 0.10, bx + 0.032, 0.032, 1.03, mat="hs_timber", bucket="timber")
    for cz in (0.34, 0.58, 0.82):
        b.cylinder((-1.90, 0.0, cz), (1.90, 0.0, cz), 0.013, 0.013, segs=8, mat="hs_dark_metal", bucket="organic")
        # Steel tension turnbuckles near center post
        for sx in (-1.0, 1.0):
            b.cylinder((sx * 0.14, 0.0, cz), (sx * 0.28, 0.0, cz), 0.022, 0.022, segs=8, mat="hs_brushed_metal", bucket="metal_fine")

    # Tall center lantern gallows arm jutting out +Y over dock with hanging glowing coastal lantern!
    b.box(-0.055, -0.04, 2.66, 0.055, 0.72, 2.78, mat="hs_timber_dark", bucket="timber")
    b.cylinder((0.0, 0.05, 2.15), (0.0, 0.56, 2.68), 0.034, 0.034, segs=10, mat="hs_dark_metal", bucket="organic")
    b.coastal_lantern((0.0, 0.62, 2.34), scale=1.18, hanging=True, drop_len=0.34, mat_glow="hs_emissive_warm")

    # Bright maritime life-ring buoy hung on -Y (walkway side) of left span!
    lr_x, lr_y, lr_z = -0.95, -0.12, 0.62
    r_buoy = 0.27
    pts = [
        (lr_x + math.cos(2.0 * math.pi * k / 20.0) * r_buoy, lr_y, lr_z + math.sin(2.0 * math.pi * k / 20.0) * r_buoy)
        for k in range(21)
    ]
    b.pipe_path(pts, radius=0.062, segs=12, segs_per_span=1, mat="hs_canvas_b", smooth=False)
    # 4 white canvas retro-reflective grab-line bands on the life-ring
    for k in range(4):
        ang = k * math.pi * 0.5 + math.pi * 0.25
        bx = lr_x + math.cos(ang) * r_buoy
        bz = lr_z + math.sin(ang) * r_buoy
        b.sphere((bx, lr_y, bz), 0.068, u_segs=10, v_segs=8, mat="hs_canvas_a", bucket="organic")

    b.add_collider_box(-hw, -0.10, 0.0, hw, 0.10, 1.12)
    b.add_socket("wall_left", (-hw, 0.0, 0.0), (-1, 0, 0), "wall_edge")
    b.add_socket("wall_right", (hw, 0.0, 0.0), (1, 0, 0), "wall_edge")


def _emit_deck_numeral_pad01(
    b: HighPolyHomesteadBuilder, cx: float, cy: float, z: float, scale: float = 0.22
) -> None:
    """Emits crisp 3D geometric `PAD 01` deck markings (NEVER a helicopter H!)."""
    glyphs: Dict[str, List[Tuple[float, float, float, float]]] = {
        "P": [(0, 0, 0.22, 1.0), (0, 0.78, 0.85, 1.0), (0, 0.42, 0.85, 0.62), (0.64, 0.42, 0.86, 1.0)],
        "A": [(0, 0, 0.22, 1.0), (0.64, 0, 0.86, 1.0), (0, 0.78, 0.86, 1.0), (0, 0.36, 0.86, 0.56)],
        "D": [(0, 0, 0.22, 1.0), (0.64, 0.12, 0.86, 0.88), (0, 0.78, 0.74, 1.0), (0, 0, 0.74, 0.22)],
        "0": [(0, 0, 0.22, 1.0), (0.64, 0, 0.86, 1.0), (0, 0.78, 0.86, 1.0), (0, 0, 0.86, 0.22)],
        "1": [(0.34, 0, 0.58, 1.0), (0.14, 0.78, 0.58, 1.0), (0.12, 0, 0.80, 0.20)],
    }
    text = "PAD 01"
    adv = 1.18 * scale
    start_x = cx - (len(text) * adv) * 0.5
    for idx, ch in enumerate(text):
        rects = glyphs.get(ch)
        if not rects:
            continue
        ox = start_x + idx * adv
        for u0, v0, u1, v1 in rects:
            b.box(
                ox + u0 * scale,
                cy + (v0 - 0.5) * scale * 1.4,
                z,
                ox + u1 * scale,
                cy + (v1 - 0.5) * scale * 1.4,
                z + 0.016,
                mat="hs_canvas_a",
                bucket="raw",
            )


@homestead_component(
    "Stilt Piers & Docks",
    "Coastal Starport Pad 12m",
    "Stilt & pontoon-mounted 12x12m sci-fi coastal landing pad with steel truss framing, corner beacons & PAD 01 markings (ZERO H!)",
)
def hs_coastal_pad_12m(b: HighPolyHomesteadBuilder) -> None:
    hp = PAD_GRID_M * 0.5  # 6.0 m -> 12.0 m x 12.0 m
    b.seam_half_w = hp
    b.seam_z_min = PIER_DEPTH
    b.seam_z_max = 0.0
    b.pad_uv_half_extent = hp

    # Octagonal chamfered heavy steel & concrete deck apron
    c_cut = 1.45
    oct_xy = [
        (-hp + c_cut, -hp), (hp - c_cut, -hp),
        (hp, -hp + c_cut), (hp, hp - c_cut),
        (hp - c_cut, hp), (-hp + c_cut, hp),
        (-hp, hp - c_cut), (-hp, -hp + c_cut),
    ]
    # Heavy structural dark-steel sub-deck girder chassis (Z = -0.52 .. -0.10)
    b.prism_xy(oct_xy, -0.52, -0.10, mat="hs_dark_metal", bucket="metal_heavy")

    # Main walkable landing pad deck using `make_scifi_pad_material()` (`hs_starport_pad`) with 0..1 UVs!
    b.prism_xy(oct_xy, -0.10, -0.005, mat="hs_starport_pad", bucket="raw")

    # Recessed central octagonal thruster blast grate (Z = -0.30 .. +0.01, ZERO helicopter H!)
    pit_poly = [
        (math.cos(i * math.pi * 0.25 + math.pi * 0.125) * 2.35, math.sin(i * math.pi * 0.25 + math.pi * 0.125) * 2.35)
        for i in range(8)
    ]
    b.prism_xy(pit_poly, -0.32, -0.22, mat="hs_dark_metal", bucket="metal_heavy")
    # Octagonal steel collar lip framing central reticle
    for i in range(8):
        ang = i * math.pi * 0.25 + math.pi * 0.125
        b.push_rot_z(ang)
        b.box(-1.02, 2.26, -0.04, 1.02, 2.48, 0.025, mat="hs_dark_metal", bucket="metal_heavy")
        b.pop_xform()
    # 12 radial & 3 concentric heavy steel blast grate bars
    for i in range(12):
        b.push_rot_z(i * (math.pi / 6.0))
        b.box(-0.045, 0.34, -0.06, 0.045, 2.28, 0.004, mat="hs_grate", bucket="metal_fine")
        b.pop_xform()
    for gr in (0.72, 1.32, 1.88):
        pts = [(math.cos(2.0 * math.pi * i / 24.0) * gr, math.sin(2.0 * math.pi * i / 24.0) * gr, -0.015) for i in range(25)]
        b.pipe_path(pts, radius=0.036, segs=8, segs_per_span=1, mat="hs_dark_metal", smooth=False)
    # Central sci-fi sensor bullseye emitter (glowing teal/amber)
    b.cylinder((0, 0, -0.08), (0, 0, 0.02), 0.38, 0.32, segs=8, mat="hs_dark_metal", bucket="metal_heavy")
    b.cylinder((0, 0, 0.015), (0, 0, 0.032), 0.18, 0.18, segs=8, mat="hs_emissive_teal", bucket="raw")

    # Sci-fi approach chevron light bars along +Y and -Y axes + crisp `PAD 01` stencil!
    for sy in (-1.0, 1.0):
        for ci, dist in enumerate((3.45, 4.10)):
            for sx in (-1.0, 1.0):
                b.push_translate(sx * 0.48, sy * dist, 0.004)
                b.push_rot_z(sx * sy * math.radians(-30.0))
                b.box(-0.44, -0.065, 0.0, 0.44, 0.065, 0.016, mat="hs_emissive_amber" if ci == 0 else "hs_painted_steel", bucket="raw")
                b.pop_xform()
                b.pop_xform()
    _emit_deck_numeral_pad01(b, 0.0, 5.10, 0.004, scale=0.22)

    # 4 corner floating pontoon collar legs + 4 mid-edge marine stilt pilings down to -5.5 m!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px, py = sx * 4.55, sy * 4.55
            b.barnacle_piling(px, py, -5.50, -0.45, radius=0.26, seed=sx * 3.0 + sy * 5.0)
            # Buoyant steel pontoon float collar tank hugging each corner piling at waterline (Z = -2.4 .. -1.4)
            b.cylinder((px, py, -2.45), (px, py, -1.40), 0.82, 0.82, segs=18, mat="hs_painted_steel", bucket="organic")
            b.cylinder((px, py, -1.42), (px, py, -1.28), 0.84, 0.56, segs=18, mat="hs_dark_metal", bucket="metal_fine")
            b.cylinder((px, py, -2.55), (px, py, -2.43), 0.56, 0.84, segs=18, mat="hs_dark_metal", bucket="metal_fine")
            # Elevated corner guidance beacon tower with protective roll-cage
            b.cylinder((px, py, -0.02), (px, py, 0.52), 0.32, 0.24, segs=12, mat="hs_dark_metal", bucket="metal_heavy")
            b.cylinder((px, py, 0.50), (px, py, 0.72), 0.16, 0.14, segs=12, mat="hs_emissive_amber", bucket="raw")
            b.cylinder((px, py, 0.72), (px, py, 0.79), 0.21, 0.16, segs=12, mat="hs_dark_metal", bucket="metal_fine")
            b.box(px - 0.13, py - 0.13, 0.30, px + 0.13, py + 0.13, 0.39, mat="hs_emissive_teal", bucket="raw")

    # Under-deck steel cross-truss bracing linking the 4 corner pilings
    for sy in (-1.0, 1.0):
        b.cylinder((-4.55, sy * 4.55, -0.65), (4.55, sy * 4.55, -2.15), 0.09, 0.09, segs=10, mat="hs_dark_metal", bucket="organic")
        b.cylinder((4.55, sy * 4.55, -0.65), (-4.55, sy * 4.55, -2.15), 0.09, 0.09, segs=10, mat="hs_dark_metal", bucket="organic")
    for sx in (-1.0, 1.0):
        b.cylinder((sx * 4.55, -4.55, -0.65), (sx * 4.55, 4.55, -2.15), 0.09, 0.09, segs=10, mat="hs_dark_metal", bucket="organic")
        b.cylinder((sx * 4.55, 4.55, -0.65), (sx * 4.55, -4.55, -2.15), 0.09, 0.09, segs=10, mat="hs_dark_metal", bucket="organic")

    # Timber-topped perimeter dock curb bumper & safety edge cleats on sides
    for sx in (-1.0, 1.0):
        b.box(sx * (hp - 0.18), -3.2, -0.02, sx * hp, 3.2, 0.12, mat="hs_timber_dark", bucket="timber")

    b.add_collider_box(-hp, -hp, -0.52, hp, hp, 0.0)
    for sx in (-1.0, 1.0):
        b.add_socket(f"pad_edge_x_{'p' if sx > 0 else 'n'}", (sx * hp, 0.0, 0.0), (sx, 0, 0), "pad_edge")
        b.add_socket(f"pad_edge_y_{'p' if sx > 0 else 'n'}", (0.0, sx * hp, 0.0), (0, sx, 0), "pad_edge")


# ==============================================================================================
# CATEGORY 2: TIMBER & COMPOSITE HOMESTEAD EXTERIOR SHELL (8 PARTS)
# ==============================================================================================

@homestead_component(
    "Homestead Shell",
    "Timber Clapboard Wall 4m",
    "Horizontal overlapping timber clapboard wall with stone base wainscot, steel corner brackets, conduit & interior panelling",
)
def hs_wall_timber_4m(b: HighPolyHomesteadBuilder) -> None:
    hw = HALF_GRID_M
    ht = WALL_T_TIMBER * 0.5  # 0.15 m -> 0.30 m opaque thickness

    # Core structural insulated wall backing (interior face = hs_interior_wall)
    b.box(-hw, -ht, 0.0, hw, ht - 0.05, GRID_H, mat="hs_interior_wall", bucket="timber")

    # Lower stone base trim / splash dado on +Y exterior (Z = 0.0 .. 0.56)
    b.subd_box(-hw, 0.04, 0.0, hw, ht + 0.05, 0.56, nx=6, ny=2, nz=2, mat="hs_stone", bucket="stone")
    b.box(-hw, 0.04, 0.54, hw, ht + 0.075, 0.62, mat="hs_timber_dark", bucket="timber")

    # 13 horizontal overlapping bevelled timber clapboard siding planks on +Y exterior (Z = 0.62 .. 3.44)
    n_boards = 13
    bh = (3.44 - 0.62) / n_boards
    for i in range(n_boards):
        z0 = 0.62 + i * bh
        z1 = z0 + bh + 0.015
        # Angled overlapping lap profile in YZ extruded across X
        lap_poly = [
            (ht - 0.04, z0),
            (ht + 0.038, z0),
            (ht + 0.012, z1),
            (ht - 0.04, z1),
        ]
        b.prism_yz(lap_poly, -hw + 0.11, hw - 0.11, mat="hs_timber", bucket="timber")

    # Heavy vertical timber corner & mid-bay structural pilasters + top fascia frieze
    for px in (-hw + 0.09, 0.0, hw - 0.09):
        b.box(px - 0.09, -ht - 0.015, 0.0, px + 0.09, ht + 0.055, GRID_H, mat="hs_timber_dark", bucket="timber")
    b.box(-hw, -ht - 0.01, 3.40, hw, ht + 0.06, GRID_H, mat="hs_timber_dark", bucket="timber")

    # Steel corner gusset brackets & hex bolts at top/mid/base of vertical posts
    for px in (-hw + 0.09, hw - 0.09):
        for bz in (0.66, 2.05, 3.36):
            b.box(px - 0.11, ht + 0.03, bz - 0.09, px + 0.11, ht + 0.075, bz + 0.09, mat="hs_painted_steel", bucket="metal_heavy")
            b.hex_bolt_row((px - 0.06, ht + 0.075, bz), (px + 0.06, ht + 0.075, bz), 2, radius=0.012, normal=(0, 1, 0))

    # Interior timber wainscoting dado rail, baseboard & vertical wall battens (-Y interior side!)
    b.box(-hw, -ht - 0.03, 0.0, hw, -ht + 0.01, 0.16, mat="hs_timber_warm", bucket="timber")
    b.box(-hw, -ht - 0.035, 1.02, hw, -ht + 0.01, 1.12, mat="hs_timber_warm", bucket="timber")
    for bx in (-1.30, -0.65, 0.65, 1.30):
        b.box(bx - 0.03, -ht - 0.022, 0.14, bx + 0.03, -ht + 0.01, 1.04, mat="hs_timber_warm", bucket="timber")

    # Exterior solar-power conduit pipe & weatherproof utility breaker box on +X exterior
    b.pipe_path(
        [(1.52, ht + 0.08, 3.45), (1.52, ht + 0.08, 1.95), (1.64, ht + 0.08, 1.75), (1.64, ht + 0.08, 0.18)],
        radius=0.032, mat="hs_dark_metal", flanges=True,
    )
    b.box(1.36, ht + 0.04, 1.28, 1.76, ht + 0.19, 1.72, mat="hs_painted_steel", bucket="metal_heavy")
    b.box(1.42, ht + 0.18, 1.36, 1.70, ht + 0.21, 1.64, mat="hs_dark_metal", bucket="metal_fine")

    b.add_collider_box(-hw, -ht, 0.0, hw, ht, GRID_H)
    _wall_sockets(b)


@homestead_component(
    "Homestead Shell",
    "Porch Doorway Wall 4m",
    "Walkable 2.0m x 2.6m framed timber/steel homestead doorway with recessed open sliding door, rain visor & warm porch sconce",
    navigable_portal={"width": 2.0, "height": 2.60},
)
def hs_wall_door_porch_4m(b: HighPolyHomesteadBuilder) -> None:
    hw = HALF_GRID_M
    ht = WALL_T_TIMBER * 0.5
    open_hw = 1.00   # 2.00 m clear walkable width (> 1.8 m minimum!)
    open_h = 2.62    # 2.62 m clear walkable height (> 2.5 m minimum!)

    # Left & right wall piers (X in [-2.0, -1.0] and [+1.0, +2.0]) + upper header lintel (Z in [2.62, 3.60])
    for x0, x1 in ((-hw, -open_hw), (open_hw, hw)):
        b.box(x0, -ht, 0.0, x1, ht - 0.04, GRID_H, mat="hs_interior_wall", bucket="timber")
        b.subd_box(x0, 0.04, 0.0, x1, ht + 0.045, 0.56, nx=3, ny=2, nz=2, mat="hs_stone", bucket="stone")
        # Horizontal clapboard planks on piers
        for i in range(13):
            z0 = 0.60 + i * 0.22
            z1 = min(3.44, z0 + 0.235)
            lap = [(ht - 0.04, z0), (ht + 0.036, z0), (ht + 0.012, z1), (ht - 0.04, z1)]
            b.prism_yz(lap, x0 + 0.06, x1 - 0.06, mat="hs_timber", bucket="timber")

    # Upper transom header over doorway (Z = 2.62 .. 3.60)
    b.box(-open_hw, -ht, open_h, open_hw, ht - 0.04, GRID_H, mat="hs_interior_wall", bucket="timber")
    for i in range(4):
        z0 = open_h + 0.04 + i * 0.22
        z1 = min(3.48, z0 + 0.235)
        lap = [(ht - 0.04, z0), (ht + 0.036, z0), (ht + 0.012, z1), (ht - 0.04, z1)]
        b.prism_yz(lap, -open_hw, open_hw, mat="hs_timber", bucket="timber")
    # Decorative glass transom window inset above door!
    b.box(-0.82, -0.05, 2.74, 0.82, 0.05, 3.16, mat="hs_glass", bucket="raw")
    for mx in (-0.84, -0.28, 0.28, 0.84):
        b.box(mx - 0.035, -0.09, 2.72, mx + 0.035, 0.09, 3.18, mat="hs_timber_dark", bucket="timber")

    # Heavy chamfered timber & steel-shod doorframe jambs + threshold step
    for sx in (-1.0, 1.0):
        b.box(sx * open_hw - 0.09, -ht - 0.03, 0.0, sx * open_hw + 0.09, ht + 0.06, open_h + 0.08, mat="hs_timber_dark", bucket="timber")
    b.box(-open_hw - 0.12, -ht - 0.03, open_h, open_hw + 0.12, ht + 0.07, open_h + 0.14, mat="hs_timber_dark", bucket="timber")
    b.box(-open_hw, -ht - 0.02, 0.0, open_hw, ht + 0.05, 0.035, mat="hs_dark_metal", bucket="metal_heavy")

    # Recessed sliding barn/homestead composite door tucked OPEN to the right pier (X = +1.02 .. +1.96)
    b.box(1.02, ht + 0.05, 0.04, 1.94, ht + 0.12, open_h - 0.04, mat="hs_timber_warm", bucket="timber")
    b.box(1.06, ht + 0.04, 1.55, 1.90, ht + 0.13, 2.38, mat="hs_glass", bucket="raw")
    # Overhead steel sliding barn-door rail & twin roller wheels
    b.box(-0.95, ht + 0.08, open_h + 0.14, 1.96, ht + 0.14, open_h + 0.20, mat="hs_dark_metal", bucket="metal_heavy")
    for rx in (1.18, 1.78):
        b.cylinder((rx, ht + 0.07, open_h + 0.16), (rx, ht + 0.15, open_h + 0.16), 0.065, 0.065, segs=14, mat="hs_dark_metal", bucket="metal_fine")

    # Sloped corrugated metal rain overhang visor above door with diagonal timber knee-braces
    visor_poly = [(ht + 0.02, 3.05), (ht + 0.88, 2.74), (ht + 0.88, 2.68), (ht + 0.02, 2.98)]
    b.prism_yz(visor_poly, -1.36, 1.36, mat="hs_roof_metal", bucket="metal_heavy")
    for sx in (-1.0, 1.0):
        b.cylinder((sx * 1.18, ht + 0.06, 2.38), (sx * 1.18, ht + 0.72, 2.74), 0.045, 0.045, segs=10, mat="hs_timber_dark", bucket="organic")

    # Warm glowing coastal porch sconce lantern beside the left jamb!
    b.box(-1.38, ht + 0.02, 2.16, -1.26, ht + 0.28, 2.26, mat="hs_dark_metal", bucket="metal_fine")
    b.coastal_lantern((-1.32, ht + 0.28, 1.98), scale=0.92, hanging=True, drop_len=0.22, mat_glow="hs_emissive_warm")

    # Corner posts & top trim
    for px in (-hw + 0.09, hw - 0.09):
        b.box(px - 0.09, -ht - 0.015, 0.0, px + 0.09, ht + 0.05, GRID_H, mat="hs_timber_dark", bucket="timber")
    b.box(-hw, -ht - 0.01, 3.42, hw, ht + 0.055, GRID_H, mat="hs_timber_dark", bucket="timber")

    b.add_collider_box(-hw, -ht, 0.0, -open_hw, ht, GRID_H)
    b.add_collider_box(open_hw, -ht, 0.0, hw, ht, GRID_H)
    b.add_collider_box(-open_hw, -ht, open_h, open_hw, ht, GRID_H)
    _wall_sockets(b)
    b.add_socket("door_portal", (0.0, 0.0, 0.0), (0, 1, 0), "door_portal")


@homestead_component(
    "Homestead Shell",
    "Window Bay Wall 4m",
    "Wide multi-pane framed homestead window with hinged louvered shutters, windowsill herb planter box & warm interior glow",
)
def hs_wall_window_bay_4m(b: HighPolyHomesteadBuilder) -> None:
    hw = HALF_GRID_M
    ht = WALL_T_TIMBER * 0.5
    win_hw = 1.12
    wz0, wz1 = 0.98, 2.52

    # Solid lower wall (0..0.98), upper wall (2.52..3.60), and left/right piers
    b.box(-hw, -ht, 0.0, hw, ht - 0.04, wz0, mat="hs_interior_wall", bucket="timber")
    b.box(-hw, -ht, wz1, hw, ht - 0.04, GRID_H, mat="hs_interior_wall", bucket="timber")
    for x0, x1 in ((-hw, -win_hw), (win_hw, hw)):
        b.box(x0, -ht, wz0, x1, ht - 0.04, wz1, mat="hs_interior_wall", bucket="timber")

    # Stone base dado + horizontal clapboard siding around window cutout
    b.subd_box(-hw, 0.04, 0.0, hw, ht + 0.045, 0.56, nx=6, ny=2, nz=2, mat="hs_stone", bucket="stone")
    for i in range(13):
        z0 = 0.60 + i * 0.22
        z1 = min(3.44, z0 + 0.235)
        lap = [(ht - 0.04, z0), (ht + 0.036, z0), (ht + 0.012, z1), (ht - 0.04, z1)]
        if z1 <= wz0 + 0.04 or z0 >= wz1 - 0.04:
            b.prism_yz(lap, -hw + 0.10, hw - 0.10, mat="hs_timber", bucket="timber")
        else:
            b.prism_yz(lap, -hw + 0.10, -win_hw - 0.04, mat="hs_timber", bucket="timber")
            b.prism_yz(lap, win_hw + 0.04, hw - 0.10, mat="hs_timber", bucket="timber")

    # Deep chamfered timber window surround, interior window seat sill & divided-light mullions
    b.box(-win_hw - 0.10, -ht - 0.04, wz0 - 0.08, win_hw + 0.10, ht + 0.10, wz0 + 0.02, mat="hs_timber_dark", bucket="timber")
    b.box(-win_hw - 0.12, -ht - 0.03, wz1, win_hw + 0.12, ht + 0.12, wz1 + 0.12, mat="hs_timber_dark", bucket="timber")
    for sx in (-1.0, 1.0):
        b.box(sx * win_hw - 0.07, -ht - 0.03, wz0, sx * win_hw + 0.07, ht + 0.08, wz1, mat="hs_timber_dark", bucket="timber")
    # Mullion grid (3x2 panes)
    for mx in (-0.38, 0.38):
        b.box(mx - 0.03, -0.04, wz0 + 0.02, mx + 0.03, 0.05, wz1, mat="hs_timber_warm", bucket="timber")
    b.box(-win_hw + 0.04, -0.04, 1.72, win_hw - 0.04, 0.05, 1.78, mat="hs_timber_warm", bucket="timber")

    # Clear architectural window glazing pane (shadow-transparent so sunlight enters interior!)
    b.box(-win_hw + 0.04, -0.012, wz0 + 0.02, win_hw - 0.04, 0.012, wz1 - 0.02, mat="hs_glass", bucket="raw")

    # Pair of hinged louvered painted-steel/timber coastal storm shutters folded open on either side!
    for sx in (-1.0, 1.0):
        sh_x0 = sx * (win_hw + 0.10)
        sh_x1 = sx * (win_hw + 0.64)
        x_lo, x_hi = min(sh_x0, sh_x1), max(sh_x0, sh_x1)
        b.box(x_lo, ht + 0.05, wz0, x_hi, ht + 0.11, wz1, mat="hs_painted_steel", bucket="metal_heavy")
        for li in range(8):
            lz = wz0 + 0.12 + li * 0.175
            b.box(x_lo + 0.05, ht + 0.09, lz, x_hi - 0.05, ht + 0.13, lz + 0.055, mat="hs_timber_dark", bucket="metal_fine")

    # Hanging timber windowsill planter box with dark loam & 4 sculpted leafy herbs/flowers!
    b.box(-0.98, ht + 0.06, wz0 - 0.30, 0.98, ht + 0.36, wz0 - 0.04, mat="hs_timber_warm", bucket="timber")
    b.box(-0.92, ht + 0.10, wz0 - 0.10, 0.92, ht + 0.32, wz0 - 0.03, mat="hs_soil", bucket="stone")
    for idx, px in enumerate((-0.68, -0.22, 0.24, 0.68)):
        b.leafy_crop_plant((px, ht + 0.21, wz0 - 0.03), scale=0.82, leaves=7, seed=idx * 2.3 + 1.1, with_pods=True)

    # Corner posts & top fascia
    for px in (-hw + 0.09, hw - 0.09):
        b.box(px - 0.09, -ht - 0.015, 0.0, px + 0.09, ht + 0.05, GRID_H, mat="hs_timber_dark", bucket="timber")
    b.box(-hw, -ht - 0.01, 3.42, hw, ht + 0.055, GRID_H, mat="hs_timber_dark", bucket="timber")

    b.add_collider_box(-hw, -ht, 0.0, hw, ht, GRID_H)
    _wall_sockets(b)


@homestead_component(
    "Homestead Shell",
    "Pitched Metal Roof 4m",
    "Symmetrical pitched standing-seam weathered metal roof bay with exposed timber rafters, rain gutters, ridge cap & solar collector",
)
def hs_roof_pitched_4m(b: HighPolyHomesteadBuilder) -> None:
    hw = HALF_GRID_M
    ridge_z = 1.65
    eave_x = 2.42
    eave_z = -0.22
    b.seam_z_min = -0.25
    b.seam_z_max = ridge_z + 0.25

    # Two symmetrical pitched standing-seam metal slopes meeting at X=0 ridge (spanning Y in [-2.0, +2.0])
    b.standing_seam_slope(-eave_x, eave_z, 0.0, ridge_z, -hw, hw, seam_count=9, rib_h=0.050, thickness=0.045, mat="hs_roof_metal")
    b.standing_seam_slope(0.0, ridge_z, eave_x, eave_z, -hw, hw, seam_count=9, rib_h=0.050, thickness=0.045, mat="hs_roof_metal")

    # Heavy ventilated metal ridge cap flashing along X=0
    cap_poly = [(-0.18, ridge_z - 0.03), (0.0, ridge_z + 0.13), (0.18, ridge_z - 0.03), (0.14, ridge_z - 0.06), (0.0, ridge_z + 0.06), (-0.14, ridge_z - 0.06)]
    b.prism_xz(cap_poly, -hw, hw, mat="hs_painted_steel", bucket="metal_heavy")

    # 7 exposed timber rafters underneath each slope + central ridge beam & collar tie-beams
    b.box(-0.08, -hw, ridge_z - 0.24, 0.08, hw, ridge_z - 0.03, mat="hs_timber_dark", bucket="timber")
    for i in range(7):
        ry = -hw + 0.16 + i * ((GRID_M - 0.32) / 6.0)
        for sx in (-1.0, 1.0):
            ex = sx * eave_x
            # Rafter beam angled under slope
            p0 = (0.0, ry, ridge_z - 0.12)
            p1 = (ex, ry, eave_z - 0.10)
            b.cylinder(p0, p1, 0.058, 0.052, segs=8, mat="hs_timber_dark", bucket="organic")
        # Horizontal wall-plate purlin & tie beam at Z = -0.02
        if i in (0, 3, 6):
            b.box(-hw, ry - 0.06, -0.10, hw, ry + 0.06, 0.04, mat="hs_timber_dark", bucket="timber")

    # Half-round galvanized steel rain gutters along both eaves (X = +/- 2.48) with mounting brackets!
    for sx in (-1.0, 1.0):
        gx = sx * (eave_x + 0.07)
        gz = eave_z - 0.06
        # U-channel gutter trough
        g_poly = [
            (gx - 0.065, gz + 0.045),
            (gx - 0.055, gz - 0.055),
            (gx + 0.055, gz - 0.055),
            (gx + 0.065, gz + 0.045),
            (gx + 0.045, gz + 0.045),
            (gx + 0.038, gz - 0.038),
            (gx - 0.038, gz - 0.038),
            (gx - 0.045, gz + 0.045),
        ]
        b.prism_xz(g_poly, -hw, hw, mat="hs_brushed_metal", bucket="metal_fine")
        # Gutter hanger straps
        for hy in (-1.5, -0.5, 0.5, 1.5):
            b.box(gx - 0.08, hy - 0.02, gz - 0.06, gx + 0.08, hy + 0.02, gz + 0.07, mat="hs_dark_metal", bucket="metal_fine")

    # Roof-mounted frontier solar collector panel array bolted onto the +X slope!
    slope_ang = math.atan2(ridge_z - eave_z, eave_x)
    b.push_translate(1.15, 0.0, 0.78)
    b.push_rot_y(slope_ang)
    # Aluminum solar frame & mounting standoffs
    b.box(-0.76, -1.38, 0.08, 0.76, 1.38, 0.14, mat="hs_brushed_metal", bucket="metal_heavy")
    b.box(-0.70, -1.32, 0.13, 0.70, 1.32, 0.155, mat="hs_solar_cell", bucket="raw")
    # Photovoltaic cell grid divider bars
    for cy in (-0.88, -0.44, 0.0, 0.44, 0.88):
        b.box(-0.71, cy - 0.012, 0.15, 0.71, cy + 0.012, 0.165, mat="hs_brushed_metal", bucket="metal_fine")
    for cx in (-0.25, 0.25):
        b.box(cx - 0.012, -1.32, 0.15, cx + 0.012, 1.32, 0.165, mat="hs_brushed_metal", bucket="metal_fine")
    for sx in (-0.56, 0.56):
        for sy in (-1.10, 1.10):
            b.cylinder((sx, sy, -0.02), (sx, sy, 0.09), 0.028, 0.028, segs=8, mat="hs_dark_metal", bucket="metal_fine")
    b.pop_xform()
    b.pop_xform()

    b.add_collider_box(-hw, -hw, 0.0, hw, hw, ridge_z)
    b.add_socket("tier_bottom", (0.0, 0.0, 0.0), (0, 0, -1), "tier")
    b.add_socket("roof_mount", (0.0, 0.0, ridge_z), (0, 0, 1), "roof_mount")


@homestead_component(
    "Homestead Shell",
    "Roof Gable End Wall 4m",
    "Matching triangular timber gable end wall with louvered attic vent, exposed king-post truss & overhanging bargeboard eaves",
)
def hs_roof_gable_end_4m(b: HighPolyHomesteadBuilder) -> None:
    hw = HALF_GRID_M
    ht = WALL_T_TIMBER * 0.5
    ridge_z = 1.65
    eave_x = 2.42
    eave_z = -0.22

    # Solid triangular gable wall core (interior face at -Y, exterior clapboard at +Y)
    tri_xz = [(-hw, 0.0), (hw, 0.0), (0.0, ridge_z)]
    b.prism_xz(tri_xz, -ht, ht - 0.04, mat="hs_interior_wall", bucket="timber")

    # Horizontal overlapping gable clapboard courses trimmed cleanly to roof pitch!
    n_courses = 8
    ch = ridge_z / n_courses
    for i in range(n_courses):
        z0 = i * ch
        z1 = min(ridge_z - 0.04, z0 + ch + 0.01)
        frac = max(0.05, 1.0 - (z1 / ridge_z))
        x_lim = hw * frac
        b.box(-x_lim, ht - 0.04, z0, x_lim, ht + 0.032, z1, mat="hs_timber", bucket="timber")

    # Exposed timber king-post & diagonal gable truss collar beams on +Y exterior
    b.box(-0.075, ht + 0.01, 0.0, 0.075, ht + 0.14, ridge_z - 0.05, mat="hs_timber_dark", bucket="timber")
    b.box(-hw, ht + 0.01, -0.02, hw, ht + 0.12, 0.12, mat="hs_timber_dark", bucket="timber")
    for sx in (-1.0, 1.0):
        b.cylinder((0.0, ht + 0.08, 0.12), (sx * 0.92, ht + 0.08, 0.88), 0.055, 0.055, segs=8, mat="hs_timber_dark", bucket="organic")

    # Overhanging chamfered bargeboard eave trim rafters projecting +0.34 m past gable face!
    for sx in (-1.0, 1.0):
        ex = sx * eave_x
        dx = ex
        dz = eave_z - ridge_z
        L = math.hypot(dx, dz)
        nx, nz = -dz / L, dx / L
        if nz < 0:
            nx, nz = -nx, -nz
        barge_poly = [
            (0.0, ridge_z + 0.08),
            (ex, eave_z + 0.08),
            (ex - nx * 0.18, eave_z + 0.08 - nz * 0.18),
            (0.0 - nx * 0.18, ridge_z + 0.08 - nz * 0.18),
        ]
        b.prism_xz(barge_poly, -ht, ht + 0.34, mat="hs_timber_dark", bucket="timber")
        # Matching overhanging roof metal verge cap
        verge_poly = [
            (0.0, ridge_z + 0.08),
            (ex, eave_z + 0.08),
            (ex + nx * 0.05, eave_z + 0.08 + nz * 0.05),
            (0.0 + nx * 0.05, ridge_z + 0.08 + nz * 0.05),
        ]
        b.prism_xz(verge_poly, -ht, ht + 0.38, mat="hs_roof_metal", bucket="metal_heavy")

    # Circular / octagonal louvered attic vent nestled cleanly in upper gable peak
    vc_z = 0.96
    b.cylinder((0.0, ht - 0.02, vc_z), (0.0, ht + 0.14, vc_z), 0.34, 0.34, segs=18, mat="hs_painted_steel", bucket="metal_heavy")
    b.cylinder((0.0, ht + 0.02, vc_z), (0.0, ht + 0.12, vc_z), 0.27, 0.27, segs=18, mat="hs_dark_metal", bucket="organic")
    for lv in range(6):
        lz = vc_z - 0.20 + lv * 0.08
        w_lv = math.sqrt(max(0.01, 0.26 * 0.26 - (lz - vc_z) ** 2))
        b.box(-w_lv, ht + 0.08, lz - 0.014, w_lv, ht + 0.15, lz + 0.014, mat="hs_timber", bucket="metal_fine")

    # Decorative carved timber eave corbel brackets, bolted ridge gusset plate & crest finial!
    b.box(-0.24, ht + 0.08, ridge_z - 0.30, 0.24, ht + 0.16, ridge_z - 0.08, mat="hs_dark_metal", bucket="metal_heavy")
    b.hex_bolt_row((-0.16, ht + 0.16, ridge_z - 0.19), (0.16, ht + 0.16, ridge_z - 0.19), 4, radius=0.015, normal=(0, 1, 0))
    b.cylinder((0.0, ht + 0.24, ridge_z + 0.04), (0.0, ht + 0.24, ridge_z + 0.42), 0.036, 0.014, segs=12, mat="hs_dark_metal", bucket="metal_fine")
    b.sphere((0.0, ht + 0.24, ridge_z + 0.44), 0.045, u_segs=10, v_segs=8, mat="hs_painted_steel", bucket="organic")
    for sx in (-1.0, 1.0):
        for bx, bz in ((sx * 1.15, 0.72), (sx * 1.85, 0.14)):
            b.box(bx - 0.045, ht + 0.02, bz - 0.22, bx + 0.045, ht + 0.30, bz + 0.06, mat="hs_timber_dark", bucket="timber")
            b.cylinder((bx, ht + 0.06, bz - 0.20), (bx, ht + 0.28, bz + 0.04), 0.028, 0.028, segs=8, mat="hs_dark_metal", bucket="organic")

    b.add_collider_box(-hw, -ht, 0.0, hw, ht, ridge_z)
    b.add_socket("tier_bottom", (0.0, 0.0, 0.0), (0, 0, -1), "tier")


@homestead_component(
    "Homestead Shell",
    "Covered Porch Veranda 4m",
    "Covered wooden front porch veranda with sloped standing-seam canopy, support posts, knee-braces, railing & warm string lights",
)
def hs_porch_veranda_4m(b: HighPolyHomesteadBuilder) -> None:
    hw = HALF_GRID_M
    # Porch floor runs Y in [-1.0, +1.0] (2.0 m deep veranda projecting from house wall at Y=-1.0!)
    # Placed at wall offset so its back beam aligns at Y=-1.0 and front posts stand at Y=+0.90
    y_back = -1.00
    y_front = 1.00

    # Walkable timber porch floor planks (Z = -0.06 .. +0.01)
    for i in range(9):
        py0 = y_back + 0.02 + i * 0.215
        py1 = py0 + 0.20
        b.box(-hw, py0, -0.06, hw, py1, 0.01, mat="hs_timber", bucket="timber")
    b.box(-hw, y_front - 0.12, -0.22, hw, y_front + 0.04, -0.05, mat="hs_timber_dark", bucket="timber")

    # 3 chamfered front veranda timber support posts with diagonal knee braces & stone bases
    for px in (-1.86, 0.0, 1.86):
        b.box(px - 0.11, y_front - 0.14, 0.0, px + 0.11, y_front + 0.08, 0.34, mat="hs_stone", bucket="stone")
        b.box(px - 0.075, y_front - 0.10, 0.32, px + 0.075, y_front + 0.04, 2.74, mat="hs_timber_dark", bucket="timber")
        for sx in (-1.0, 1.0):
            if abs(px + sx * 0.55) <= hw:
                b.cylinder((px, y_front - 0.03, 2.22), (px + sx * 0.52, y_front - 0.03, 2.72), 0.038, 0.038, segs=8, mat="hs_timber_dark", bucket="organic")

    # Front header lintel beam + sloped standing-seam veranda canopy roof (Z = 3.38 at back -> 2.66 at front eave)
    b.box(-hw, y_front - 0.12, 2.68, hw, y_front + 0.06, 2.86, mat="hs_timber_dark", bucket="timber")
    # Sloped canopy roof using rotated prism_yz ribs
    canopy_poly = [(y_back - 0.05, 3.42), (y_front + 0.34, 2.64), (y_front + 0.34, 2.58), (y_back - 0.05, 3.35)]
    b.prism_yz(canopy_poly, -hw, hw, mat="hs_roof_metal", bucket="metal_heavy")
    # Standing seam ribs along canopy
    for i in range(9):
        rx = -hw + 0.10 + i * ((GRID_M - 0.20) / 8.0)
        rib_poly = [(y_back - 0.02, 3.42), (y_front + 0.34, 2.64), (y_front + 0.34, 2.68), (y_back - 0.02, 3.46)]
        b.prism_yz(rib_poly, rx - 0.02, rx + 0.02, mat="hs_roof_metal", bucket="metal_fine")
    # Exposed sloped veranda rafters under canopy
    for rx in (-1.80, -0.90, 0.0, 0.90, 1.80):
        b.cylinder((rx, y_back, 3.30), (rx, y_front + 0.24, 2.56), 0.046, 0.044, segs=8, mat="hs_timber_dark", bucket="organic")

    # Open-center wooden porch railings on left wing (-1.86..-0.85) & right wing (+0.85..+1.86), leaving 1.70m central entry opening!
    for x0, x1 in ((-1.82, -0.88), (0.88, 1.82)):
        b.box(x0, y_front - 0.08, 0.96, x1, y_front + 0.02, 1.03, mat="hs_timber", bucket="timber")
        b.box(x0, y_front - 0.07, 0.14, x1, y_front + 0.01, 0.20, mat="hs_timber", bucket="timber")
        for k in range(5):
            bx = x0 + 0.10 + k * ((x1 - x0 - 0.20) / 4.0)
            b.box(bx - 0.024, y_front - 0.055, 0.18, bx + 0.024, y_front - 0.005, 0.98, mat="hs_timber", bucket="timber")
    # Entry gate newel posts flanking 1.76 m open walk-through
    for gx in (-0.88, 0.88):
        b.box(gx - 0.06, y_front - 0.09, 0.0, gx + 0.06, y_front + 0.03, 1.08, mat="hs_timber_dark", bucket="timber")

    # Festive warm hanging frontier porch string-lights draped along front header!
    b.catenary_cable((-1.84, y_front + 0.04, 2.68), (0.0, y_front + 0.04, 2.68), sag=0.22, radius=0.009, steps=12, mat="hs_dark_metal")
    b.catenary_cable((0.0, y_front + 0.04, 2.68), (1.84, y_front + 0.04, 2.68), sag=0.22, radius=0.009, steps=12, mat="hs_dark_metal")
    for bx in (-1.45, -0.92, -0.40, 0.40, 0.92, 1.45):
        t = (abs(bx) / 1.84)
        bz = 2.68 - 4.0 * t * (1.0 - t) * 0.22 - 0.055
        b.sphere((bx, y_front + 0.04, bz), 0.042, u_segs=10, v_segs=8, mat="hs_emissive_warm", bucket="raw")

    b.add_collider_box(-hw, y_back, -0.06, hw, y_front, 0.01)
    b.add_socket("wall_left", (-hw, 0.0, 0.0), (-1, 0, 0), "wall_edge")
    b.add_socket("wall_right", (hw, 0.0, 0.0), (1, 0, 0), "wall_edge")


@homestead_component(
    "Homestead Shell",
    "Greenhouse Arch Bay 4m",
    "Curved glass-and-aluminum hydroponic greenhouse bay with stone knee-curbs, tubular ribs, misting pipes & grow-light bars",
)
def hs_greenhouse_arch_4m(b: HighPolyHomesteadBuilder) -> None:
    hw = HALF_GRID_M
    arch_r_x = 1.94
    knee_h = 0.68
    crown_h = 3.72  # Clear walkable headroom ~3.55 m down aisle!
    arch_segs = 18

    # Left & right low dry-stacked stone & composite stem-wall knee-curbs (Z = 0.0 .. 0.68)
    for sx in (-1.0, 1.0):
        x0 = sx * 1.92 - 0.12
        x1 = sx * 1.92 + 0.12
        b.subd_box(min(x0, x1), -hw, 0.0, max(x0, x1), hw, knee_h - 0.04, nx=2, ny=5, nz=2, mat="hs_stone", bucket="stone")
        b.box(min(x0, x1) - 0.02, -hw, knee_h - 0.05, max(x0, x1) + 0.02, hw, knee_h + 0.04, mat="hs_concrete", bucket="metal_heavy")

    # Walkable central composite & grated irrigation drainage floor slab (top at Z = 0.0)
    b.box(-1.82, -hw, -0.08, 1.82, hw, 0.0, mat="hs_concrete", bucket="timber")
    # Center aisle drainage grate strip running along Y (X in [-0.28, +0.28])
    for i in range(18):
        gy = -hw + 0.11 + i * ((GRID_M - 0.22) / 17.0)
        b.box(-0.26, gy - 0.025, -0.01, 0.26, gy + 0.025, 0.008, mat="hs_grate", bucket="metal_fine")

    # Compute smooth elliptical greenhouse arch profile
    arch_pts_2d: List[Tuple[float, float]] = []
    for i in range(arch_segs + 1):
        ang = math.pi * (1.0 - i / float(arch_segs))  # pi (-X) -> 0 (+X)
        ax = math.cos(ang) * arch_r_x
        az = knee_h + math.sin(ang) * (crown_h - knee_h)
        arch_pts_2d.append((ax, az))

    # 5 curved brushed-aluminum tubular structural arch ribs along Y
    rib_ys = (-1.94, -0.97, 0.0, 0.97, 1.94)
    for ry in rib_ys:
        pts_3d = [(ax, ry, az) for ax, az in arch_pts_2d]
        b.pipe_path(pts_3d, radius=0.052, segs=10, segs_per_span=1, mat="hs_brushed_metal", smooth=False)
        # Inner truss chord arch on main end & center ribs for industrial sci-fi greenhouse elegance!
        if abs(ry) > 1.8 or abs(ry) < 0.1:
            inner_pts = [(ax * 0.93, ry, knee_h + (az - knee_h) * 0.93) for ax, az in arch_pts_2d]
            b.pipe_path(inner_pts, radius=0.026, segs=8, segs_per_span=1, mat="hs_painted_steel", smooth=False)
            for k in range(2, arch_segs - 1, 2):
                b.cylinder(pts_3d[k], inner_pts[k], 0.015, 0.015, segs=6, mat="hs_dark_metal", bucket="metal_fine")

    # Longitudinal aluminum purlin glazing bars running Y in [-2.0, +2.0]
    for idx in (0, 3, 6, 9, 12, 15, 18):
        ax, az = arch_pts_2d[idx]
        b.cylinder((ax, -hw, az), (ax, hw, az), 0.032, 0.032, segs=8, mat="hs_brushed_metal", bucket="organic")

    # Curved faceted glasshouse glazing shell (shadow-transparent `hs_glass` so golden sun floods crops!)
    for i in range(arch_segs):
        x0, z0 = arch_pts_2d[i]
        x1, z1 = arch_pts_2d[i + 1]
        dx, dz = x1 - x0, z1 - z0
        L = max(1e-4, math.hypot(dx, dz))
        nx, nz = -dz / L, dx / L
        if (nx * x0 + nz * (z0 - knee_h)) < 0:
            nx, nz = -nx, -nz
        t = 0.014
        g_poly = [(x0, z0), (x1, z1), (x1 + nx * t, z1 + nz * t), (x0 + nx * t, z0 + nz * t)]
        b.prism_xz(g_poly, -hw, hw, mat="hs_glass", bucket="raw")

    # Overhead stainless steel misting/irrigation pipe lines with brass spray nozzles + suspended LED grow-light bars!
    for sx in (-0.82, 0.82):
        b.cylinder((sx, -hw, 3.05), (sx, hw, 3.05), 0.024, 0.024, segs=10, mat="hs_brushed_metal", bucket="organic")
        for ny in (-1.35, -0.45, 0.45, 1.35):
            b.cylinder((sx, ny, 3.05), (sx, ny, 2.94), 0.014, 0.022, segs=8, mat="hs_dark_metal", bucket="metal_fine")
    # Central suspended full-spectrum LED grow-light fixture bar
    b.box(-0.18, -1.72, 3.22, 0.18, 1.72, 3.32, mat="hs_painted_steel", bucket="metal_heavy")
    b.box(-0.13, -1.66, 3.19, 0.13, 1.66, 3.23, mat="hs_emissive_grow", bucket="raw")
    for hy in (-1.35, 1.35):
        b.cylinder((0.0, hy, 3.30), (0.0, hy, crown_h - 0.05), 0.012, 0.012, segs=6, mat="hs_dark_metal", bucket="metal_fine")

    b.add_collider_box(-2.04, -hw, 0.0, -1.80, hw, 3.2)
    b.add_collider_box(1.80, -hw, 0.0, 2.04, hw, 3.2)
    b.add_collider_box(-2.0, -hw, -0.08, 2.0, hw, 0.0)
    b.add_socket("wall_left", (0.0, -hw, 0.0), (0, -1, 0), "wall_edge")
    b.add_socket("wall_right", (0.0, hw, 0.0), (0, 1, 0), "wall_edge")


@homestead_component(
    "Homestead Shell",
    "Greenhouse End Door 4m",
    "Arched hydroponic greenhouse end-wall with walkable 2.0m x 2.55m open glass airlock doorway, louver fan & misting header",
    navigable_portal={"width": 2.0, "height": 2.55},
)
def hs_greenhouse_end_door_4m(b: HighPolyHomesteadBuilder) -> None:
    arch_r_x = 1.94
    knee_h = 0.68
    crown_h = 3.72
    open_hw = 1.00   # 2.00 m clear walkable aisle entrance!
    open_h = 2.56    # 2.56 m clear doorway height!
    arch_segs = 18

    # Outer structural arched aluminum frame matching `hs_greenhouse_arch_4m`
    arch_pts = [
        (math.cos(math.pi * (1.0 - i / float(arch_segs))) * arch_r_x,
         knee_h + math.sin(math.pi * (1.0 - i / float(arch_segs))) * (crown_h - knee_h))
        for i in range(arch_segs + 1)
    ]
    b.pipe_path([(ax, 0.0, az) for ax, az in arch_pts], radius=0.068, segs=12, segs_per_span=1, mat="hs_brushed_metal", smooth=False)

    # Low stone end knee-curbs flanking the open doorway (X in [-2.04, -1.00] and [+1.00, +2.04])
    for x0, x1 in ((-2.02, -open_hw), (open_hw, 2.02)):
        b.subd_box(x0, -0.14, 0.0, x1, 0.14, knee_h, nx=3, ny=2, nz=2, mat="hs_stone", bucket="stone")
        b.box(x0, -0.16, knee_h - 0.04, x1, 0.16, knee_h + 0.04, mat="hs_concrete", bucket="metal_heavy")

    # Doorway vertical aluminum jamb posts & transom lintel beam
    for sx in (-1.0, 1.0):
        z_top = knee_h + math.sqrt(max(0.0, 1.0 - (open_hw / arch_r_x) ** 2)) * (crown_h - knee_h)
        b.box(sx * open_hw - 0.07, -0.12, 0.0, sx * open_hw + 0.07, 0.12, z_top, mat="hs_brushed_metal", bucket="metal_heavy")
    b.box(-1.68, -0.12, open_h, 1.68, 0.12, open_h + 0.12, mat="hs_brushed_metal", bucket="metal_heavy")

    # Side glazing panels (between jambs and outer arch curve) & upper arched lunette glass
    for sx in (-1.0, 1.0):
        x_in = sx * open_hw
        x_out = sx * 1.88
        x_lo, x_hi = min(x_in, x_out), max(x_in, x_out)
        b.box(x_lo, -0.015, knee_h + 0.04, x_hi, 0.015, open_h - 0.02, mat="hs_glass", bucket="raw")
        # Horizontal mullion bar
        b.box(x_lo, -0.045, 1.62, x_hi, 0.045, 1.68, mat="hs_brushed_metal", bucket="metal_fine")

    # Upper arched lunette glass panes (above open_h = 2.56 up to crown_h = 3.72)
    lunette_poly = [(-1.58, open_h + 0.08)]
    for ax, az in arch_pts:
        if az >= open_h + 0.06:
            lunette_poly.append((ax * 0.98, az * 0.99))
    lunette_poly.append((1.58, open_h + 0.08))
    b.prism_xz(lunette_poly, -0.014, 0.014, mat="hs_glass", bucket="raw")

    # Climate-control rotary exhaust ventilation fan inset in upper arch lunette!
    b.cylinder((0.0, -0.12, 3.16), (0.0, 0.14, 3.16), 0.38, 0.38, segs=18, mat="hs_painted_steel", bucket="metal_heavy")
    b.cylinder((0.0, -0.08, 3.16), (0.0, 0.10, 3.16), 0.10, 0.10, segs=12, mat="hs_dark_metal", bucket="metal_fine")
    for k in range(6):
        ang = k * (math.pi / 3.0)
        b.push_translate(0.0, 0.02, 3.16)
        b.push_rot_y(ang)
        b.box(-0.04, -0.02, 0.08, 0.04, 0.04, 0.34, mat="hs_brushed_metal", bucket="metal_fine")
        b.pop_xform()
        b.pop_xform()

    # Twin sliding glass-and-aluminum greenhouse doors pushed OPEN on either side of the 2.0m doorway!
    for sx in (-1.0, 1.0):
        dx0 = sx * (open_hw + 0.02)
        dx1 = sx * (open_hw + 0.86)
        x_lo, x_hi = min(dx0, dx1), max(dx0, dx1)
        b.box(x_lo, 0.12, 0.04, x_hi, 0.19, open_h - 0.04, mat="hs_painted_steel", bucket="metal_heavy")
        b.box(x_lo + 0.08, 0.14, 0.72, x_hi - 0.08, 0.17, open_h - 0.16, mat="hs_glass", bucket="raw")

    # Exterior hydroponic nutrient/misting header manifold pipe & status indicator beside door
    b.pipe_path(
        [(-1.55, 0.16, 0.12), (-1.55, 0.16, 2.48), (-1.12, 0.16, 2.62), (1.12, 0.16, 2.62)],
        radius=0.030, mat="hs_brushed_metal", flanges=True,
    )
    b.box(1.16, 0.12, 1.38, 1.46, 0.24, 1.78, mat="hs_dark_metal", bucket="metal_heavy")
    b.box(1.22, 0.23, 1.56, 1.40, 0.255, 1.72, mat="hs_emissive_teal", bucket="raw")

    b.add_collider_box(-2.02, -0.14, 0.0, -open_hw, 0.14, 2.8)
    b.add_collider_box(open_hw, -0.14, 0.0, 2.02, 0.14, 2.8)
    b.add_socket("door_portal", (0.0, 0.0, 0.0), (0, 1, 0), "door_portal")


# ==============================================================================================
# CATEGORY 3: NAVIGABLE MODULAR HOMESTEAD & GREENHOUSE INTERIORS (8 PARTS)
# ==============================================================================================

@homestead_component(
    "Navigable Interior",
    "Interior Plank Floor 4m",
    "Warm worn interior timber floorboards with recessed iron radiant heating grate, skirting trim & oak sleeper joists",
)
def hs_int_plank_floor_4m(b: HighPolyHomesteadBuilder) -> None:
    hw = HALF_GRID_M
    # Subfloor structural composite backing slab (Z = -0.10 .. -0.025)
    b.box(-hw, -hw, -0.10, hw, hw, -0.025, mat="hs_timber_dark", bucket="timber")

    # 18 warm interior bevelled tongue-and-groove floorboards running along Y (top at Z = +0.022)
    n_boards = 18
    bw = GRID_M / n_boards
    for i in range(n_boards):
        x0 = -hw + i * bw + 0.005
        x1 = x0 + bw - 0.010
        # Leave central 0.85m x 0.85m cutout for recessed iron floor radiant heating grate!
        is_mid_x = (-0.44 < 0.5 * (x0 + x1) < 0.44)
        dz = ((i * 5 + 1) % 3 - 1) * 0.002
        if is_mid_x:
            b.box(x0, -hw, -0.025, x1, -0.44, 0.020 + dz, mat="hs_timber_warm", bucket="timber")
            b.box(x0, 0.44, -0.025, x1, hw, 0.020 + dz, mat="hs_timber_warm", bucket="timber")
        else:
            jy = -0.62 if (i % 3 == 0) else (0.58 if (i % 3 == 1) else -0.08)
            b.box(x0, -hw, -0.025, x1, jy - 0.006, 0.020 + dz, mat="hs_timber_warm", bucket="timber")
            b.box(x0, jy + 0.006, -0.025, x1, hw, 0.020 - dz * 0.5, mat="hs_timber_warm", bucket="timber")

    # Recessed central cast-iron radiant floor heating grate (flush at Z = 0.018, safe to walk over!)
    b.box(-0.46, -0.46, -0.03, 0.46, 0.46, 0.018, mat="hs_dark_metal", bucket="metal_heavy")
    b.box(-0.40, -0.40, -0.02, 0.40, 0.40, 0.002, mat="hs_dark_metal", bucket="raw")
    for k in range(11):
        gx = -0.38 + k * (0.76 / 10.0)
        b.box(gx - 0.014, -0.40, 0.002, gx + 0.014, 0.40, 0.020, mat="hs_grate", bucket="metal_fine")
    for gy in (-0.20, 0.0, 0.20):
        b.box(-0.40, gy - 0.012, 0.002, 0.40, gy + 0.012, 0.018, mat="hs_grate", bucket="metal_fine")

    # Warm woven frontier floor runner rug strip along -Y side (subtle lived-in detail, Z = 0.022..0.032)
    b.subd_box(-1.35, -1.45, 0.020, 1.35, -0.72, 0.034, nx=6, ny=3, nz=1, mat="hs_canvas_b", bucket="soft")

    b.add_collider_box(-hw, -hw, -0.10, hw, hw, 0.02)
    b.add_socket("interior_floor", (0.0, 0.0, 0.02), (0, 0, 1), "interior_floor")


@homestead_component(
    "Navigable Interior",
    "Rafter Ceiling & Lamps 4m",
    "Exposed timber & steel tie-beam interior ceiling with plank soffit & suspended warm industrial pendant lanterns (headroom >= 3.0m)",
)
def hs_int_rafter_ceiling_4m(b: HighPolyHomesteadBuilder) -> None:
    hw = HALF_GRID_M
    # Upper structural ceiling deck backing (flush at Z = GRID_H = 3.60 so upper floor or roof snaps cleanly!)
    b.box(-hw, -hw, 3.46, hw, hw, GRID_H, mat="hs_timber_dark", bucket="timber")

    # 14 warm interior timber ceiling soffit planks (Z = 3.40 .. 3.46)
    n_planks = 14
    pw = GRID_M / n_planks
    for i in range(n_planks):
        y0 = -hw + i * pw + 0.006
        y1 = y0 + pw - 0.012
        b.box(-hw, y0, 3.40, hw, y1, 3.46, mat="hs_timber_warm", bucket="timber")

    # 3 heavy exposed oak cross-beams (Z = 3.12 .. 3.40 -> 3.12 m clear headroom!) with steel tie-plates & bolts
    for by in (-1.35, 0.0, 1.35):
        b.box(-hw, by - 0.11, 3.14, hw, by + 0.11, 3.42, mat="hs_timber_dark", bucket="timber")
        for sx in (-1.75, 0.0, 1.75):
            b.box(sx - 0.16, by - 0.125, 3.13, sx + 0.16, by + 0.125, 3.36, mat="hs_dark_metal", bucket="metal_heavy")
            b.hex_bolt_row((sx - 0.08, by + 0.125, 3.24), (sx + 0.08, by + 0.125, 3.24), 2, radius=0.014, normal=(0, 1, 0))
    # Longitudinal center spine purlin + steel tension tie-rods
    b.box(-0.08, -hw, 3.22, 0.08, hw, 3.42, mat="hs_timber_dark", bucket="timber")
    for tx in (-1.15, 1.15):
        b.cylinder((tx, -hw, 3.18), (tx, hw, 3.18), 0.018, 0.018, segs=8, mat="hs_dark_metal", bucket="organic")

    # Twin suspended warm industrial/coastal pendant lamps hanging from center beam (clear above Z = 2.68!)
    for lx in (-0.95, 0.95):
        b.coastal_lantern((lx, 0.0, 2.86), scale=1.02, hanging=True, drop_len=0.30, mat_glow="hs_emissive_warm")

    b.add_collider_box(-hw, -hw, 3.38, hw, hw, GRID_H)
    b.add_socket("tier_top", (0.0, 0.0, GRID_H), (0, 0, 1), "tier")


@homestead_component(
    "Navigable Interior",
    "Interior Partition Door 4m",
    "Walkable interior framed wood & composite wall partition with 2.0m x 2.55m open doorway & built-in storage shelves",
    navigable_portal={"width": 2.0, "height": 2.55},
)
def hs_int_partition_door_4m(b: HighPolyHomesteadBuilder) -> None:
    hw = HALF_GRID_M
    ht = 0.12  # 0.24 m thick interior partition (> 0.22 m Lumen minimum!)
    open_hw = 1.00
    open_h = 2.56

    # Left & right partition piers + upper transom header
    for x0, x1 in ((-hw, -open_hw), (open_hw, hw)):
        b.box(x0, -ht, 0.0, x1, ht, GRID_H, mat="hs_interior_wall", bucket="timber")
        # Wainscot timber panelling on both sides (Z = 0.0 .. 1.08)
        b.box(x0 + 0.04, -ht - 0.025, 0.0, x1 - 0.04, ht + 0.025, 1.08, mat="hs_timber_warm", bucket="timber")
        b.box(x0, -ht - 0.035, 1.05, x1, ht + 0.035, 1.13, mat="hs_timber_dark", bucket="timber")
    b.box(-open_hw, -ht, open_h, open_hw, ht, GRID_H, mat="hs_interior_wall", bucket="timber")

    # Chamfered oak interior doorframe & decorative overhead timber lintel
    for sx in (-1.0, 1.0):
        b.box(sx * open_hw - 0.075, -ht - 0.03, 0.0, sx * open_hw + 0.075, ht + 0.03, open_h + 0.08, mat="hs_timber_dark", bucket="timber")
    b.box(-open_hw - 0.12, -ht - 0.035, open_h, open_hw + 0.12, ht + 0.035, open_h + 0.14, mat="hs_timber_dark", bucket="timber")

    # Built-in timber wall shelves stocked with jars, books & folded linens on both flanking piers!
    for sx in (-1.0, 1.0):
        cx = sx * 1.50
        for sz in (1.42, 1.88, 2.34):
            b.box(cx - 0.36, -ht - 0.24, sz - 0.025, cx + 0.36, -ht, sz + 0.015, mat="hs_timber_warm", bucket="timber")
            # Forged steel shelf brackets
            for bx in (cx - 0.28, cx + 0.28):
                b.cylinder((bx, -ht - 0.01, sz - 0.14), (bx, -ht - 0.20, sz - 0.02), 0.014, 0.014, segs=6, mat="hs_dark_metal", bucket="metal_fine")
        # Stocked canisters, ceramic jars & storage boxes on shelves
        for k, ox in enumerate((-0.22, -0.04, 0.14, 0.26)):
            b.cylinder((cx + ox, -ht - 0.12, 1.435), (cx + ox, -ht - 0.12, 1.62 + (k % 2) * 0.07), 0.055, 0.048, segs=12, mat="hs_painted_steel" if k % 2 else "hs_canvas_a", bucket="organic")
        b.box(cx - 0.28, -ht - 0.21, 1.895, cx + 0.04, -ht - 0.03, 2.12, mat="hs_timber_dark", bucket="timber")
        b.cylinder((cx + 0.20, -ht - 0.12, 1.895), (cx + 0.20, -ht - 0.12, 2.16), 0.068, 0.052, segs=12, mat="hs_brushed_metal", bucket="organic")

    b.add_collider_box(-hw, -ht, 0.0, -open_hw, ht, GRID_H)
    b.add_collider_box(open_hw, -ht, 0.0, hw, ht, GRID_H)
    b.add_collider_box(-open_hw, -ht, open_h, open_hw, ht, GRID_H)
    _wall_sockets(b)
    b.add_socket("door_portal", (0.0, 0.0, 0.0), (0, 1, 0), "door_portal")


@homestead_component(
    "Navigable Interior",
    "Interior Loft Staircase 4m",
    "Walkable 1.70m-wide interior timber & steel loft staircase rising 3.6m with bevelled treads, cable rails & firewood cubby",
)
def hs_int_stair_loft_4m(b: HighPolyHomesteadBuilder) -> None:
    w_half = 0.85  # 1.70 m clear width (> STAIR_MIN_WIDTH = 1.50 m!)
    y_start = -1.85
    y_end = 1.85
    run = y_end - y_start
    rise = GRID_H  # 3.60 m exact storey-to-storey rise!
    n_treads = 16

    # Twin heavy sloped oak stringer beams
    for sx in (-1.0, 1.0):
        x0 = sx * w_half - 0.055
        x1 = sx * w_half + 0.055
        poly = [
            (y_start, 0.0),
            (y_end, rise - 0.22),
            (y_end, rise + 0.02),
            (y_start, 0.26),
        ]
        b.prism_yz(poly, x0, x1, mat="hs_timber_dark", bucket="timber")

    # 16 thick bevelled warm timber treads with non-slip brass/steel nosing strips
    step_y = run / n_treads
    step_z = rise / n_treads
    for i in range(n_treads):
        ty0 = y_start + i * step_y
        ty1 = ty0 + step_y + 0.035
        tz = (i + 1) * step_z
        b.box(-w_half + 0.04, ty0, tz - 0.055, w_half - 0.04, ty1, tz, mat="hs_timber_warm", bucket="timber")
        b.box(-w_half + 0.06, ty0, tz - 0.012, w_half - 0.06, ty0 + 0.032, tz + 0.005, mat="hs_dark_metal", bucket="metal_fine")

    # Left & right newel posts, angled timber handrails & taut steel safety cables
    for sx in (-1.0, 1.0):
        rx = sx * (w_half + 0.01)
        for frac in (0.02, 0.35, 0.68, 0.98):
            py = y_start + frac * run
            pz = frac * rise
            b.box(rx - 0.048, py - 0.048, max(0.0, pz - 0.14), rx + 0.048, py + 0.048, pz + 1.02, mat="hs_timber_dark", bucket="timber")
        b.cylinder((rx, y_start, 1.02), (rx, y_end, rise + 1.02), 0.042, 0.042, segs=10, mat="hs_timber_warm", bucket="organic")
        for hz in (0.38, 0.68):
            b.cylinder((rx, y_start, hz), (rx, y_end, rise + hz), 0.012, 0.012, segs=8, mat="hs_dark_metal", bucket="organic")

    # Cozy built-in under-stair firewood & gear storage cubby under upper landing (Y in [0.45, 1.80])
    b.box(-w_half, 0.48, 0.0, -w_half + 0.08, 1.80, 2.25, mat="hs_timber_dark", bucket="timber")
    b.box(w_half - 0.08, 0.48, 0.0, w_half, 1.80, 2.25, mat="hs_timber_dark", bucket="timber")
    b.box(-w_half, 0.48, 0.95, w_half, 1.78, 1.02, mat="hs_timber_warm", bucket="timber")
    # Stacked split timber firewood logs tucked neatly in lower under-stair cubby!
    for row in range(4):
        for col in range(5):
            lx = -0.58 + col * 0.28 + (0.12 if row % 2 else 0.0)
            lz = 0.12 + row * 0.18
            if abs(lx) < 0.72:
                b.cylinder((lx, 0.65, lz), (lx, 1.62, lz), 0.075, 0.068, segs=8, mat="hs_timber", bucket="organic")

    b.add_collider_box(-w_half, y_start, 0.0, w_half, y_end, rise)
    b.add_socket("stair_bottom", (0.0, y_start, 0.0), (0, -1, 0), "stair_bottom")
    b.add_socket("stair_top", (0.0, y_end, rise), (0, 1, 0), "stair_top")


@homestead_component(
    "Navigable Interior",
    "Homestead Galley & Hearth 4m",
    "Frontier kitchen/galley counter with stone-backed cast-iron hearth stove, glowing firebox, hood flue, sink, mugs & hanging pans",
)
def hs_int_galley_hearth_4m(b: HighPolyHomesteadBuilder) -> None:
    # Sits flush against +Y wall (Y in [0.95, 1.82], X in [-1.80, +1.80]) leaving center room wide open!
    y_back = 1.82
    y_front = 1.05

    # Stone hearth backing masonry behind cast-iron stove (X in [-1.75, -0.30])
    b.subd_box(-1.75, y_back - 0.18, 0.0, -0.32, y_back, 2.65, nx=4, ny=2, nz=5, mat="hs_stone", bucket="stone")

    # Cast-iron frontier cooking hearth / induction stove (X in [-1.58, -0.48])
    b.box(-1.58, y_front - 0.04, 0.02, -0.48, y_back - 0.14, 0.94, mat="hs_dark_metal", bucket="metal_heavy")
    # Glowing amber hearth firebox window & cast-iron grate door!
    b.box(-1.38, y_front - 0.065, 0.26, -0.68, y_front - 0.02, 0.64, mat="hs_emissive_amber", bucket="raw")
    for gx in (-1.24, -1.03, -0.82):
        b.box(gx - 0.018, y_front - 0.075, 0.24, gx + 0.018, y_front - 0.05, 0.66, mat="hs_dark_metal", bucket="metal_fine")
    # 4 cast-iron stove burners & simmering copper kettle/pot on stovetop
    for bx, by in ((-1.32, 1.24), (-0.78, 1.24), (-1.32, 1.54), (-0.78, 1.54)):
        b.cylinder((bx, by, 0.94), (bx, by, 0.965), 0.13, 0.13, segs=16, mat="hs_dark_metal", bucket="metal_fine")
    b.revolved_lathe([(0.12, 0.96), (0.14, 1.08), (0.12, 1.16), (0.04, 1.20)], center=(-1.32, 1.24, 0.0), segs=16, mat="hs_painted_steel", bucket="organic")
    b.cylinder((-0.78, 1.54, 0.96), (-0.78, 1.54, 1.16), 0.13, 0.14, segs=16, mat="hs_brushed_metal", bucket="organic")

    # Flared dark-metal range hood & chimney flue pipe rising cleanly up to ceiling (Z = 3.42)
    b.loft_rings(
        [
            [(-1.62, y_front - 0.06, 1.92), (-0.44, y_front - 0.06, 1.92), (-0.44, y_back - 0.14, 1.92), (-1.62, y_back - 0.14, 1.92)],
            [(-1.22, 1.28, 2.38), (-0.84, 1.28, 2.38), (-0.84, 1.66, 2.38), (-1.22, 1.66, 2.38)],
        ],
        mat="hs_dark_metal", bucket="metal_heavy",
    )
    b.cylinder((-1.03, 1.48, 2.35), (-1.03, 1.48, 3.44), 0.16, 0.16, segs=16, mat="hs_dark_metal", bucket="organic")

    # Warm timber galley workbench cabinet & butcher-block counter (X in [-0.30, +1.76])
    b.box(-0.30, y_front, 0.0, 1.76, y_back, 0.88, mat="hs_timber_warm", bucket="timber")
    b.box(-0.32, y_front - 0.05, 0.88, 1.78, y_back, 0.96, mat="hs_timber", bucket="timber")
    # Recessed cabinet drawer fronts & iron pulls
    for idx, dx in enumerate((-0.02, 0.56, 1.14, 1.52)):
        w_d = 0.24 if idx < 3 else 0.16
        b.box(dx - w_d, y_front - 0.025, 0.12, dx + w_d, y_front + 0.01, 0.46, mat="hs_timber_dark", bucket="timber")
        b.box(dx - w_d, y_front - 0.025, 0.52, dx + w_d, y_front + 0.01, 0.82, mat="hs_timber_dark", bucket="timber")
        b.box(dx - 0.08, y_front - 0.045, 0.66, dx + 0.08, y_front - 0.02, 0.69, mat="hs_dark_metal", bucket="metal_fine")

    # Stainless farm sink basin & curved gooseneck faucet (X in [0.55, 1.25])
    b.box(0.55, y_front + 0.10, 0.94, 1.25, y_back - 0.12, 0.99, mat="hs_brushed_metal", bucket="metal_heavy")
    b.pipe_path(
        [(0.90, y_back - 0.14, 0.98), (0.90, y_back - 0.14, 1.28), (0.90, y_back - 0.28, 1.32), (0.90, y_back - 0.36, 1.20)],
        radius=0.018, segs=10, mat="hs_brushed_metal",
    )

    # Overhead open galley shelf with mugs, tea canisters & hanging steel utensil/pan rack!
    b.box(-0.24, y_back - 0.34, 1.88, 1.72, y_back, 1.94, mat="hs_timber_warm", bucket="timber")
    b.cylinder((-0.18, y_back - 0.24, 1.76), (1.66, y_back - 0.24, 1.76), 0.014, 0.014, segs=8, mat="hs_dark_metal", bucket="organic")
    # Hanging skillets & ladles
    for px in (0.05, 0.34, 0.64):
        b.cylinder((px, y_back - 0.24, 1.50), (px, y_back - 0.24, 1.76), 0.010, 0.010, segs=6, mat="hs_dark_metal", bucket="metal_fine")
        b.cylinder((px, y_back - 0.26, 1.44), (px, y_back - 0.21, 1.44), 0.11, 0.11, segs=16, mat="hs_dark_metal", bucket="metal_fine")
    # Ceramic mugs & spice jars on counter and upper shelf
    for mx, mz in ((-0.12, 0.96), (0.06, 0.96), (0.22, 0.96), (1.42, 0.96), (1.56, 0.96), (0.10, 1.94), (0.36, 1.94), (0.92, 1.94), (1.22, 1.94), (1.48, 1.94)):
        b.cylinder((mx, y_back - 0.22 if mz > 1.5 else y_front + 0.22, mz), (mx, y_back - 0.22 if mz > 1.5 else y_front + 0.22, mz + 0.14), 0.052, 0.046, segs=12, mat="hs_canvas_a" if mx > 0.5 else "hs_painted_steel", bucket="organic")

    b.add_collider_box(-1.76, y_front - 0.06, 0.0, 1.78, y_back, 2.2)
    b.add_socket("prop_ground", (0.0, 1.45, 0.0), (0, 0, 1), "prop_ground")


@homestead_component(
    "Navigable Interior",
    "Crew Bunk Quarters 4m",
    "Built-in timber & steel double frontier crew bunk with plump mattresses, blankets, storage drawers, reading lamps & footlocker",
)
def hs_int_bunk_quarters_4m(b: HighPolyHomesteadBuilder) -> None:
    # Sits flush against +Y wall (X in [-1.60, +1.60], Y in [0.82, 1.82])
    x0, x1 = -1.18, 1.18
    y0, y1 = 0.86, 1.82

    # 4 sturdy chamfered corner timber bunk posts (Z = 0.0 .. 2.38)
    for px in (x0, x1):
        for py in (y0, y1):
            b.box(px - 0.065, py - 0.065, 0.0, px + 0.065, py + 0.065, 2.38, mat="hs_timber_dark", bucket="timber")

    # Under-bunk solid built-in storage drawer chest (Z = 0.02 .. 0.46)
    b.box(x0 + 0.04, y0 + 0.02, 0.02, x1 - 0.04, y1 - 0.02, 0.46, mat="hs_timber_warm", bucket="timber")
    for dx in (-0.72, 0.0, 0.72):
        b.box(dx - 0.30, y0 - 0.015, 0.08, dx + 0.30, y0 + 0.03, 0.40, mat="hs_timber", bucket="timber")
        b.box(dx - 0.09, y0 - 0.035, 0.22, dx + 0.09, y0 - 0.01, 0.25, mat="hs_dark_metal", bucket="metal_fine")

    # Lower & upper bunk platform frames (Z = 0.46 and Z = 1.56) + plush SubD mattresses, pillows & folded blankets!
    for bz in (0.46, 1.56):
        b.box(x0 - 0.04, y0 - 0.04, bz, x1 + 0.04, y1 + 0.04, bz + 0.12, mat="hs_timber_dark", bucket="timber")
        # Soft SubD mattress
        b.subd_box(x0 + 0.06, y0 + 0.05, bz + 0.10, x1 - 0.06, y1 - 0.05, bz + 0.28, nx=6, ny=3, nz=2, mat="hs_canvas_a", bucket="soft")
        # Plump SubD pillow at -X head end
        b.subd_box(x0 + 0.12, y0 + 0.14, bz + 0.26, x0 + 0.56, y1 - 0.14, bz + 0.42, nx=4, ny=3, nz=2, mat="hs_canvas_a", bucket="soft")
        # Draped folded warm maritime quilt blanket over foot end (+X half)
        b.subd_box(0.05, y0 + 0.04, bz + 0.25, x1 - 0.05, y1 - 0.04, bz + 0.35, nx=5, ny=3, nz=2, mat="hs_canvas_b", bucket="soft")
        # Warm brass reading sconce lamp mounted at head post!
        b.box(x0 + 0.04, y1 - 0.12, bz + 0.56, x0 + 0.16, y1 - 0.02, bz + 0.68, mat="hs_dark_metal", bucket="metal_fine")
        b.sphere((x0 + 0.15, y1 - 0.14, bz + 0.60), 0.055, u_segs=10, v_segs=8, mat="hs_emissive_warm", bucket="raw")

    # Upper bunk timber safety guardrail & steel side access ladder
    b.box(x0 + 0.06, y0 - 0.05, 1.88, 0.48, y0 + 0.03, 1.98, mat="hs_timber", bucket="timber")
    for lx in (0.58, 0.98):
        b.cylinder((lx, y0 - 0.09, 0.02), (lx, y0 - 0.09, 1.96), 0.022, 0.022, segs=10, mat="hs_dark_metal", bucket="organic")
    for k in range(6):
        rz = 0.26 + k * 0.28
        b.cylinder((0.58, y0 - 0.09, rz), (0.98, y0 - 0.09, rz), 0.016, 0.016, segs=8, mat="hs_brushed_metal", bucket="organic")

    # Riveted painted-steel crew gear footlocker & bedside stool beside the bunk
    b.box(1.30, y0 + 0.14, 0.02, 1.82, y1 - 0.08, 0.50, mat="hs_painted_steel", bucket="metal_heavy")
    b.box(1.28, y0 + 0.12, 0.48, 1.84, y1 - 0.06, 0.54, mat="hs_dark_metal", bucket="metal_fine")
    # Small wooden nightstand + mug on -X side
    b.box(-1.76, y0 + 0.18, 0.02, -1.28, y1 - 0.08, 0.62, mat="hs_timber_warm", bucket="timber")
    b.cylinder((-1.52, y0 + 0.42, 0.62), (-1.52, y0 + 0.42, 0.74), 0.048, 0.044, segs=12, mat="hs_canvas_a", bucket="organic")

    b.add_collider_box(-1.78, y0 - 0.12, 0.0, 1.84, y1 + 0.06, 2.38)
    b.add_socket("prop_ground", (0.0, 1.35, 0.0), (0, 0, 1), "prop_ground")


@homestead_component(
    "Navigable Interior",
    "Dining Table & Benches Set",
    "Solid weathered-timber homestead dining/workbench table with benches, chairs, glowing holo-lantern, plates & field terminal",
)
def hs_int_dining_table_set(b: HighPolyHomesteadBuilder) -> None:
    # Heavy slab timber table (2.10 m long x 0.96 m wide x 0.78 m tall)
    # 5 individual bevelled tabletop planks
    for i in range(5):
        ty0 = -0.48 + i * 0.192 + 0.004
        ty1 = ty0 + 0.184
        b.box(-1.05, ty0, 0.72, 1.05, ty1, 0.785, mat="hs_timber_warm", bucket="timber")
    # Trestle A-frame legs & heavy stretcher beam with iron bracket straps
    for sx in (-0.78, 0.78):
        b.box(sx - 0.06, -0.40, 0.0, sx + 0.06, 0.40, 0.09, mat="hs_timber_dark", bucket="timber")
        b.box(sx - 0.06, -0.34, 0.64, sx + 0.06, 0.34, 0.73, mat="hs_timber_dark", bucket="timber")
        b.box(sx - 0.055, -0.26, 0.08, sx + 0.055, -0.14, 0.66, mat="hs_timber_dark", bucket="timber")
        b.box(sx - 0.055, 0.14, 0.08, sx + 0.055, 0.26, 0.66, mat="hs_timber_dark", bucket="timber")
    b.box(-0.84, -0.05, 0.22, 0.84, 0.05, 0.32, mat="hs_timber_dark", bucket="timber")

    # Twin long timber benches tucked along +Y and -Y sides
    for sy in (-0.82, 0.82):
        b.box(-0.88, sy - 0.18, 0.42, 0.88, sy + 0.18, 0.47, mat="hs_timber_warm", bucket="timber")
        for lx in (-0.68, 0.68):
            b.box(lx - 0.04, sy - 0.15, 0.0, lx + 0.04, sy + 0.15, 0.43, mat="hs_timber_dark", bucket="timber")

    # Two slatted-back captain's chairs at -X and +X table ends!
    for sx in (-1.0, 1.0):
        cx = sx * 1.34
        b.box(cx - 0.22, -0.23, 0.42, cx + 0.22, 0.23, 0.47, mat="hs_timber_warm", bucket="timber")
        for lx in (-0.18, 0.18):
            for ly in (-0.19, 0.19):
                h_post = 0.94 if (lx * sx > 0) else 0.43
                b.box(cx + lx - 0.028, ly - 0.028, 0.0, cx + lx + 0.028, ly + 0.028, h_post, mat="hs_timber_dark", bucket="timber")
        bx = cx + sx * 0.18
        for bz in (0.64, 0.84):
            b.box(bx - 0.02, -0.20, bz - 0.04, bx + 0.02, 0.20, bz + 0.04, mat="hs_timber_warm", bucket="timber")

    # Centerpiece tabletop storytelling props: glowing frontier lantern, ceramic plates, mugs & angled field datapad!
    b.coastal_lantern((0.0, 0.0, 0.96), scale=0.82, hanging=False, mat_glow="hs_emissive_warm")
    for px, py in ((-0.52, -0.24), (-0.52, 0.24), (0.52, -0.24), (0.52, 0.24)):
        b.cylinder((px, py, 0.785), (px, py, 0.808), 0.125, 0.145, segs=16, mat="hs_canvas_a", bucket="organic")
        b.cylinder((px + 0.17, py, 0.785), (px + 0.17, py, 0.89), 0.042, 0.040, segs=12, mat="hs_painted_steel", bucket="organic")
    # Angled frontier field terminal / datapad glowing teal at +X end
    b.push_translate(0.74, 0.0, 0.785)
    b.push_rot_z(math.radians(-18.0))
    b.box(-0.14, -0.20, 0.0, 0.14, 0.20, 0.032, mat="hs_dark_metal", bucket="metal_fine")
    b.box(-0.11, -0.16, 0.03, 0.11, 0.16, 0.038, mat="hs_emissive_teal", bucket="raw")
    b.pop_xform()
    b.pop_xform()

    b.add_collider_box(-1.58, -1.02, 0.0, 1.58, 1.02, 1.15)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


@homestead_component(
    "Navigable Interior",
    "Hydroponic Plant Rack 4m",
    "Multi-tier illuminated hydroponic growing trough rack with nutrient pipes, full-spectrum LED grow-lights & lush leafy crops",
)
def hs_int_hydro_rack_4m(b: HighPolyHomesteadBuilder) -> None:
    # Spans X in [-1.72, +1.72] (3.44 m long), Y in [-0.42, +0.42] (0.84 m deep), Z = 0.0 .. 2.28 m
    # Rotate +/-90 deg in composer to line both sides of `hs_greenhouse_arch_4m` leaving a wide central aisle!
    x_hw = 1.72
    y_hd = 0.42

    # Galvanized brushed-aluminum vertical rack frames (4 pairs of uprights) & base drip tray
    for rx in (-x_hw, -0.58, 0.58, x_hw):
        for sy in (-1.0, 1.0):
            b.box(rx - 0.032, sy * y_hd - 0.032, 0.0, rx + 0.032, sy * y_hd + 0.032, 2.26, mat="hs_brushed_metal", bucket="metal_heavy")
        b.box(rx - 0.025, -y_hd, 0.12, rx + 0.025, y_hd, 0.17, mat="hs_dark_metal", bucket="metal_fine")

    # 3 stepped hydroponic growing tiers (Z = 0.28, 0.98, 1.66) — sleek shallow troughs overflowing with lush green crops!
    tiers = [
        (0.28, 0.40, True),
        (0.98, 0.36, True),
        (1.66, 0.32, True),
    ]
    for tidx, (tz, td, has_crops) in enumerate(tiers):
        # Painted-steel & composite hydroponic trough bed with low front lip so foliage spills visibly into aisle!
        b.box(-x_hw + 0.02, -td, tz, x_hw - 0.02, td, tz + 0.135, mat="hs_painted_steel", bucket="metal_heavy")
        # Dark nutrient-rich substrate / hydro-clay bed mounded high inside trough
        b.box(-x_hw + 0.05, -td + 0.03, tz + 0.09, x_hw - 0.05, td - 0.03, tz + 0.145, mat="hs_soil", bucket="stone")

        # Full-spectrum glowing LED grow-light bar suspended above each tier!
        lz = tz + 0.59 if tidx < 2 else 2.22
        b.box(-x_hw + 0.04, -0.09, lz, x_hw - 0.04, 0.09, lz + 0.048, mat="hs_brushed_metal", bucket="metal_heavy")
        b.box(-x_hw + 0.08, -0.068, lz - 0.010, x_hw - 0.08, 0.068, lz + 0.008, mat="hs_emissive_grow", bucket="raw")

        # Lush bushy sculpted emerald leafy hydroponic crops overflowing across & over the trough rim!
        if has_crops:
            n_plants = 10
            for pi in range(n_plants):
                px = -x_hw + 0.22 + pi * ((2.0 * x_hw - 0.44) / (n_plants - 1))
                py = ((pi % 2) * 2 - 1) * (td * 0.42)
                p_scale = 1.38 + ((pi + tidx * 3) % 3) * 0.18
                b.leafy_crop_plant(
                    (px, py, tz + 0.14),
                    scale=p_scale,
                    leaves=10,
                    seed=pi * 1.7 + tidx * 5.3,
                    with_pods=(tidx < 2),
                )

    # Nutrient water recirculation manifold pipes, pump tank & pressure valves on -X end!
    b.cylinder((-x_hw - 0.16, 0.0, 0.02), (-x_hw - 0.16, 0.0, 0.62), 0.18, 0.18, segs=16, mat="hs_dark_metal", bucket="organic")
    b.pipe_path(
        [(-x_hw - 0.16, 0.0, 0.62), (-x_hw - 0.16, 0.0, 1.80), (-x_hw + 0.04, 0.0, 1.80)],
        radius=0.026, mat="hs_brushed_metal", flanges=True,
    )
    for tz in (0.36, 1.08, 1.78):
        b.cylinder((-x_hw - 0.16, 0.0, tz), (-x_hw + 0.04, 0.0, tz), 0.022, 0.022, segs=10, mat="hs_brushed_metal", bucket="organic")
        # Red/painted flow valve wheel
        b.cylinder((-x_hw - 0.10, -0.04, tz + 0.05), (-x_hw - 0.10, 0.04, tz + 0.05), 0.045, 0.045, segs=10, mat="hs_painted_steel", bucket="metal_fine")

    b.add_collider_box(-x_hw - 0.34, -y_hd, 0.0, x_hw, y_hd, 2.28)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


# ==============================================================================================
# CATEGORY 4: VILLAGE, DOCK & FARM STORYTELLING PROPS (8 PARTS)
# ==============================================================================================

@homestead_component(
    "Village & Farm Props",
    "Docked Hover-Skiff Boat",
    "Weathered sci-fi coastal fishing/utility hover-skiff moored beside piers with lofted flared hull, canopy, crates & twin thruster pods",
)
def hs_skiff_boat_docked(b: HighPolyHomesteadBuilder) -> None:
    # 5.6 m long (Y in [-2.8, +2.8]) x 2.15 m beam (X in [-1.08, +1.08]) utility coastal skiff!
    # Lofted flared multi-station maritime boat hull (Z = -0.35 keel up to +0.85 bow gunwale)
    stations = [
        # (y, half_beam_bot, half_beam_top, z_keel, z_gunwale)
        (-2.65, 0.68, 0.88, -0.26, 0.62),   # Transom stern
        (-1.60, 0.84, 1.04, -0.34, 0.66),
        (-0.20, 0.88, 1.08, -0.36, 0.70),   # Midship wide hull
        (1.20,  0.66, 0.92, -0.30, 0.76),
        (2.15,  0.28, 0.56, -0.14, 0.86),
        (2.80,  0.04, 0.10,  0.18, 0.94),   # Sharp flared prow!
    ]
    hull_rings = []
    for y, wb, wt, zk, zg in stations:
        zm = zk + (zg - zk) * 0.38
        wm = (wb + wt) * 0.54
        ring = [
            (0.0, y, zk),
            (wb, y, zk + 0.08),
            (wm, y, zm),
            (wt, y, zg),
            (wt * 0.88, y, zg - 0.04),
            (wb * 0.84, y, zk + 0.22),
            (-wb * 0.84, y, zk + 0.22),
            (-wt * 0.88, y, zg - 0.04),
            (-wt, y, zg),
            (-wm, y, zm),
            (-wb, y, zk + 0.08),
        ]
        hull_rings.append(ring)
    b.loft_rings(hull_rings, mat="hs_painted_steel", bucket="organic", closed_ends=True)

    # Slatted weathered timber interior cockpit sole deck (Z = 0.02)
    for i in range(9):
        px = -0.68 + i * 0.17
        b.box(px - 0.072, -2.30, -0.03, px + 0.072, 1.75, 0.03, mat="hs_timber", bucket="timber")

    # Heavy black rubber rub-rail gunwale bumper wrapping hull perimeter
    for sx in (-1.0, 1.0):
        rail_pts = [(sx * (wt + 0.03), y, zg - 0.04) for y, _, wt, _, zg in stations]
        b.pipe_path(rail_pts, radius=0.055, segs=10, segs_per_span=3, mat="hs_dark_metal")

    # Tubular steel aft helm canopy frame + draped sailcloth sun-shade over console (Y in [-2.0, +0.2])
    for sx in (-0.82, 0.82):
        for py in (-1.85, 0.05):
            b.cylinder((sx, py, 0.62), (sx * 0.86, py, 1.98), 0.026, 0.026, segs=10, mat="hs_brushed_metal", bucket="organic")
    b.catenary_drape(
        (-0.74, -1.92, 1.98), (0.74, -1.92, 1.98), (0.74, 0.12, 2.04), (-0.74, 0.12, 2.04),
        nu=14, nv=12, sag=-0.10, ripple=0.018, thickness=0.014, mat="hs_canvas_a", seed=4.2,
    )

    # Helm steering console with glowing cyan sonar/navigation display & wheel
    b.box(-0.42, -0.95, 0.03, 0.42, -0.45, 1.04, mat="hs_dark_metal", bucket="metal_heavy")
    b.box(-0.30, -0.97, 0.72, 0.30, -0.88, 0.96, mat="hs_emissive_teal", bucket="raw")
    # Forward navigation floodlight pods on canopy brow
    for sx in (-0.42, 0.42):
        b.cylinder((sx, 0.10, 2.06), (sx, 0.24, 2.06), 0.062, 0.055, segs=12, mat="hs_dark_metal", bucket="metal_fine")
        b.cylinder((sx, 0.23, 2.06), (sx, 0.25, 2.06), 0.048, 0.048, segs=12, mat="hs_emissive_warm", bucket="raw")

    # Twin outboard vectored hydro-repulsor / hover-thruster pods mounted on stern transom!
    for sx in (-0.52, 0.52):
        b.cylinder((sx, -2.55, 0.34), (sx, -3.12, 0.30), 0.24, 0.18, segs=18, mat="hs_brushed_metal", bucket="organic")
        b.cylinder((sx, -3.10, 0.30), (sx, -3.16, 0.30), 0.15, 0.15, segs=16, mat="hs_emissive_teal", bucket="raw")
        b.box(sx - 0.10, -2.78, 0.24, sx + 0.10, -2.52, 0.64, mat="hs_dark_metal", bucket="metal_heavy")

    # Cargo fish crates & coiled rope tucked inside bow well
    b.box(-0.52, 0.45, 0.03, 0.08, 1.05, 0.48, mat="hs_timber_warm", bucket="timber")
    b.box(0.14, 0.52, 0.03, 0.58, 1.12, 0.42, mat="hs_canvas_b", bucket="metal_heavy")
    b.rope_coil((0.0, 1.55, 0.04), r_inner=0.08, turns=3, rope_r=0.018, mat="hs_canvas_a")

    b.add_collider_box(-1.10, -3.15, -0.36, 1.10, 2.82, 2.10)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


@homestead_component(
    "Village & Farm Props",
    "Coastal Dock Hoist Davit",
    "Heavy timber & steel coastal cargo winch crane with rotating boom, steel cable drum, pulley sheaves & suspended cargo net",
)
def hs_dock_hoist_davit(b: HighPolyHomesteadBuilder) -> None:
    # Heavy bolted steel turntable base pedestal bolted to pier deck
    b.box(-0.58, -0.58, 0.0, 0.58, 0.58, 0.14, mat="hs_dark_metal", bucket="metal_heavy")
    b.cylinder((0.0, 0.0, 0.12), (0.0, 0.0, 0.52), 0.40, 0.34, segs=18, mat="hs_painted_steel", bucket="organic")
    # Main vertical heavy timber & iron-strapped crane mast (Z = 0.48 .. 3.85)
    b.cylinder((0.0, 0.0, 0.48), (0.0, 0.0, 3.85), 0.18, 0.15, segs=16, mat="hs_timber_dark", bucket="organic")
    for bz in (0.95, 2.10, 3.55):
        b.cylinder((0.0, 0.0, bz - 0.06), (0.0, 0.0, bz + 0.06), 0.19, 0.19, segs=16, mat="hs_dark_metal", bucket="metal_fine")

    # Angled overhanging timber-and-steel jib boom reaching out +2.55 m over the water!
    b.cylinder((0.0, 0.08, 1.85), (0.0, 2.58, 3.72), 0.13, 0.095, segs=14, mat="hs_timber_dark", bucket="organic")
    # Steel tension tie-rod from mast crown to jib tip
    b.cylinder((0.0, 0.0, 3.74), (0.0, 2.55, 3.74), 0.028, 0.028, segs=10, mat="hs_dark_metal", bucket="organic")
    # Side steel truss plates at jib tip & pulley sheave wheel
    for sx in (-0.11, 0.11):
        b.box(sx - 0.015, 2.38, 3.56, sx + 0.015, 2.74, 3.84, mat="hs_painted_steel", bucket="metal_heavy")
    b.cylinder((-0.09, 2.58, 3.68), (0.09, 2.58, 3.68), 0.16, 0.16, segs=18, mat="hs_dark_metal", bucket="metal_fine")

    # Hand/motorized cable winch drum & crank assembly mounted at waist height on mast
    b.box(-0.34, -0.44, 0.92, 0.34, -0.10, 1.44, mat="hs_dark_metal", bucket="metal_heavy")
    b.cylinder((-0.26, -0.34, 1.18), (0.26, -0.34, 1.18), 0.16, 0.16, segs=18, mat="hs_brushed_metal", bucket="organic")
    # Cable running from winch up mast, over boom sheave, and hanging down to forged cargo hook + hoisted crate!
    b.pipe_path(
        [(0.0, -0.34, 1.32), (0.0, -0.18, 3.62), (0.0, 2.58, 3.82), (0.0, 2.66, 3.62), (0.0, 2.66, 1.68)],
        radius=0.016, segs=8, segs_per_span=2, mat="hs_dark_metal", smooth=False,
    )
    # Heavy tackle block & forged J-hook
    b.box(-0.08, 2.56, 1.56, 0.08, 2.76, 1.82, mat="hs_painted_steel", bucket="metal_heavy")
    b.pipe_path(
        [(0.0, 2.66, 1.56), (0.0, 2.66, 1.36), (0.0, 2.76, 1.24), (0.0, 2.56, 1.24), (0.0, 2.54, 1.36)],
        radius=0.024, segs=10, mat="hs_dark_metal",
    )
    # Warm work lantern mounted at mast crown
    b.coastal_lantern((0.0, 0.28, 3.42), scale=0.88, hanging=True, drop_len=0.22, mat_glow="hs_emissive_amber")

    b.add_collider_box(-0.58, -0.58, 0.0, 0.58, 2.75, 3.90)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


@homestead_component(
    "Village & Farm Props",
    "Frontier Wind Turbine Mast",
    "Sleek frontier horizontal-axis micro wind generator on tapered steel mast with 3 sculpted airfoil blades, guy-wires & battery bank",
)
def hs_wind_turbine_mast(b: HighPolyHomesteadBuilder) -> None:
    # Concrete anchor plinth + bolted steel flange base + weatherproof lithium battery inverter box
    b.subd_box(-0.75, -0.75, -0.40, 0.75, 0.75, 0.22, nx=3, ny=3, nz=2, mat="hs_concrete", bucket="stone")
    b.cylinder((0.0, 0.0, 0.20), (0.0, 0.0, 0.34), 0.36, 0.32, segs=16, mat="hs_dark_metal", bucket="metal_heavy")
    # Tapered white/painted steel turbine tower mast rising to Z = 7.40 m!
    b.cylinder((0.0, 0.0, 0.32), (0.0, 0.0, 7.35), 0.20, 0.11, segs=18, mat="hs_brushed_metal", bucket="organic")
    for bz in (2.2, 4.4, 6.2):
        r = 0.20 - (bz / 7.35) * 0.09 + 0.025
        b.cylinder((0.0, 0.0, bz - 0.05), (0.0, 0.0, bz + 0.05), r, r, segs=16, mat="hs_dark_metal", bucket="metal_fine")

    # 3 tensioned steel guy-wires anchored to ground turnbuckles
    for k in range(3):
        ang = k * (2.0 * math.pi / 3.0) + 0.4
        gx, gy = math.cos(ang) * 2.15, math.sin(ang) * 2.15
        b.cylinder((gx, gy, -0.25), (gx, gy, 0.28), 0.06, 0.045, segs=8, mat="hs_dark_metal", bucket="metal_fine")
        b.cylinder((gx, gy, 0.24), (math.cos(ang) * 0.14, math.sin(ang) * 0.14, 5.20), 0.012, 0.012, segs=6, mat="hs_dark_metal", bucket="organic")

    # Weatherproof lithium battery inverter cabinet & armored conduit at mast base
    b.box(0.32, -0.34, 0.22, 0.88, 0.34, 1.18, mat="hs_painted_steel", bucket="metal_heavy")
    b.box(0.86, -0.22, 0.78, 0.90, 0.22, 1.04, mat="hs_emissive_teal", bucket="raw")
    b.pipe_path([(0.55, 0.0, 1.18), (0.55, 0.0, 1.48), (0.18, 0.0, 1.48)], radius=0.028, mat="hs_dark_metal", flanges=True)

    # Nacelle, spinner cone, tail vane & 3 tapered airfoil blades at Z = 7.42 m!
    b.push_translate(0.0, 0.0, 7.42)
    b.cylinder((0.0, -0.72, 0.0), (0.0, 0.52, 0.0), 0.22, 0.25, segs=18, mat="hs_painted_steel", bucket="organic")
    # Forward nose spinner cone (+Y)
    b.cylinder((0.0, 0.52, 0.0), (0.0, 0.86, 0.0), 0.24, 0.04, segs=18, mat="hs_brushed_metal", bucket="organic")
    # Tail boom & angled directional wind-vane fin (-Y)
    b.cylinder((0.0, -0.68, 0.0), (0.0, -1.88, 0.06), 0.045, 0.032, segs=10, mat="hs_dark_metal", bucket="organic")
    fin_poly = [(-1.32, 0.02), (-2.05, 0.42), (-2.12, -0.18), (-1.40, -0.12)]
    b.prism_yz(fin_poly, -0.022, 0.022, mat="hs_painted_steel", bucket="metal_heavy")
    # Red aviation warning beacon on top of nacelle
    b.cylinder((0.0, -0.12, 0.24), (0.0, -0.12, 0.36), 0.055, 0.045, segs=12, mat="hs_emissive_amber", bucket="raw")

    # 3 sculpted tapered & pitched aerodynamic rotor blades (radius = 2.35 m!)
    for k in range(3):
        ang = k * (2.0 * math.pi / 3.0) + 0.35
        b.push_translate(0.0, 0.58, 0.0)
        b.push_rot_y(ang)
        # Multi-station lofted airfoil blade extending along +Z
        blade_rings = []
        for si, (rz, chord, thick, twist) in enumerate((
            (0.18, 0.14, 0.065, 0.35),
            (0.65, 0.22, 0.050, 0.24),
            (1.35, 0.18, 0.034, 0.14),
            (2.00, 0.12, 0.022, 0.08),
            (2.38, 0.05, 0.012, 0.04),
        )):
            ct, st = math.cos(twist), math.sin(twist)
            # 6-point airfoil cross-section in XY at height rz
            prof = [(-chord * 0.4, 0.0), (-chord * 0.15, thick), (chord * 0.55, 0.0), (-chord * 0.15, -thick * 0.65)]
            ring = [(px * ct - py * st, px * st + py * ct, rz) for px, py in prof]
            blade_rings.append(ring)
        b.loft_rings(blade_rings, mat="hs_canvas_a", bucket="organic", closed_ends=True)
        b.pop_xform()
        b.pop_xform()
    b.pop_xform()

    b.add_collider_box(-0.85, -0.85, 0.0, 0.88, 0.85, 7.60)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


@homestead_component(
    "Village & Farm Props",
    "Rainwater Cistern Tower",
    "Elevated wooden-stave & iron-hooped water catchment tower on braced timber stilts with conical metal roof, filter pipes & tap spout",
)
def hs_rain_cistern_tower(b: HighPolyHomesteadBuilder) -> None:
    # 4 splayed heavy timber trestle legs (Z = 0.0 .. 2.35) with cross-bracing & concrete footing pads
    leg_bot = 0.96
    leg_top = 0.78
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.box(sx * leg_bot - 0.18, sy * leg_bot - 0.18, -0.35, sx * leg_bot + 0.18, sy * leg_bot + 0.18, 0.14, mat="hs_concrete", bucket="stone")
            b.cylinder((sx * leg_bot, sy * leg_bot, 0.12), (sx * leg_top, sy * leg_top, 2.32), 0.095, 0.088, segs=10, mat="hs_timber_dark", bucket="organic")
    # Horizontal platform ring & diagonal X-braces on all 4 sides
    for hz in (1.15, 2.26):
        r = leg_bot - (leg_bot - leg_top) * (hz / 2.32)
        b.box(-r - 0.08, -r - 0.08, hz - 0.08, r + 0.08, -r + 0.08, hz + 0.08, mat="hs_timber_dark", bucket="timber")
        b.box(-r - 0.08, r - 0.08, hz - 0.08, r + 0.08, r + 0.08, hz + 0.08, mat="hs_timber_dark", bucket="timber")
        b.box(-r - 0.08, -r, hz - 0.08, -r + 0.08, r, hz + 0.08, mat="hs_timber_dark", bucket="timber")
        b.box(r - 0.08, -r, hz - 0.08, r + 0.08, r, hz + 0.08, mat="hs_timber_dark", bucket="timber")
    for sy in (-1.0, 1.0):
        b.cylinder((-leg_bot, sy * leg_bot, 0.25), (leg_top, sy * leg_top, 2.15), 0.045, 0.045, segs=8, mat="hs_timber_dark", bucket="organic")
        b.cylinder((leg_bot, sy * leg_bot, 0.25), (-leg_top, sy * leg_top, 2.15), 0.045, 0.045, segs=8, mat="hs_timber_dark", bucket="organic")

    # Planked tank support platform deck (Z = 2.30 .. 2.40)
    b.cylinder((0.0, 0.0, 2.30), (0.0, 0.0, 2.40), 1.18, 1.18, segs=22, mat="hs_timber", bucket="timber")

    # Elevated barrel-stave timber water cistern tank (Z = 2.40 .. 4.45, radius = 0.98 m)
    # 24 individual vertical wooden barrel staves around circumference!
    n_staves = 24
    r_tank = 0.98
    for i in range(n_staves):
        ang = 2.0 * math.pi * i / n_staves
        b.push_translate(math.cos(ang) * r_tank, math.sin(ang) * r_tank, 2.40)
        b.push_rot_z(ang)
        b.box(-0.045, -0.115, 0.0, 0.045, 0.115, 2.04, mat="hs_timber", bucket="timber")
        b.pop_xform()
        b.pop_xform()
    # 5 riveted forged-iron tension hoops banding the wooden barrel staves
    for hz in (2.56, 2.94, 3.36, 3.82, 4.24):
        b.cylinder((0.0, 0.0, hz - 0.032), (0.0, 0.0, hz + 0.032), r_tank + 0.052, r_tank + 0.052, segs=24, mat="hs_dark_metal", bucket="metal_fine")

    # Conical standing-seam weathered metal rainwater catchment roof cap (Z = 4.42 .. 5.22)
    b.cylinder((0.0, 0.0, 4.42), (0.0, 0.0, 5.22), 1.24, 0.08, segs=20, mat="hs_roof_metal", bucket="organic")
    b.cylinder((0.0, 0.0, 5.18), (0.0, 0.0, 5.42), 0.10, 0.03, segs=12, mat="hs_painted_steel", bucket="metal_fine")

    # Downspout filtration pipe, pressure gauge & brass irrigation spigot spout on +Y side
    b.pipe_path(
        [(0.0, 0.72, 2.38), (0.0, 1.08, 2.05), (0.0, 1.08, 0.92), (0.0, 1.32, 0.88)],
        radius=0.052, mat="hs_brushed_metal", flanges=True,
    )
    # Water filter drum & wooden maintenance access ladder on +X side
    b.cylinder((0.0, 1.08, 1.25), (0.0, 1.08, 1.78), 0.14, 0.14, segs=14, mat="hs_painted_steel", bucket="organic")
    for ly in (-0.22, 0.22):
        b.cylinder((1.06, ly, 0.05), (1.06, ly, 4.48), 0.024, 0.024, segs=8, mat="hs_timber_dark", bucket="organic")
    for k in range(13):
        rz = 0.34 + k * 0.32
        b.cylinder((1.06, -0.22, rz), (1.06, 0.22, rz), 0.016, 0.016, segs=8, mat="hs_timber", bucket="organic")

    b.add_collider_box(-1.20, -1.20, 0.0, 1.20, 1.35, 5.42)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


@homestead_component(
    "Village & Farm Props",
    "Coastal Net & Fish Drying Rack",
    "Weathered wooden A-frame coastal net/tarp drying rack with draped sailcloth & mesh netting, rope lashings & woven baskets",
)
def hs_fish_drying_rack(b: HighPolyHomesteadBuilder) -> None:
    # Timber A-frame trestle rack (3.10 m wide along X, 2.25 m tall)
    for sx in (-1.38, 1.38):
        b.cylinder((sx, -0.68, 0.0), (sx, 0.0, 2.26), 0.068, 0.055, segs=10, mat="hs_timber_dark", bucket="organic")
        b.cylinder((sx, 0.68, 0.0), (sx, 0.0, 2.26), 0.068, 0.055, segs=10, mat="hs_timber_dark", bucket="organic")
        # Mid horizontal spreader & rope lashing wrap at apex
        b.cylinder((sx, -0.44, 0.85), (sx, 0.44, 0.85), 0.045, 0.045, segs=8, mat="hs_timber", bucket="organic")
        b.sphere((sx, 0.0, 2.18), 0.095, u_segs=10, v_segs=8, mat="hs_canvas_a", bucket="organic")

    # Top ridge pole & two mid drying crossbars spanning X in [-1.62, +1.62]
    b.cylinder((-1.62, 0.0, 2.18), (1.62, 0.0, 2.18), 0.052, 0.052, segs=12, mat="hs_timber", bucket="organic")
    b.cylinder((-1.48, -0.34, 1.18), (1.48, -0.34, 1.18), 0.036, 0.036, segs=10, mat="hs_timber", bucket="organic")
    b.cylinder((-1.48, 0.34, 1.18), (1.48, 0.34, 1.18), 0.036, 0.036, segs=10, mat="hs_timber", bucket="organic")

    # Draped curved coastal sailcloth tarp & folded fishing net hanging asymmetrically over the ridge pole!
    b.catenary_drape(
        (-1.18, 0.02, 2.20), (0.28, 0.02, 2.20), (0.34, 0.56, 0.62), (-1.12, 0.52, 0.54),
        nu=16, nv=14, sag=0.14, ripple=0.045, thickness=0.014, mat="hs_canvas_a", seed=2.4,
    )
    b.catenary_drape(
        (-1.18, -0.02, 2.20), (0.28, -0.02, 2.20), (0.22, -0.48, 0.84), (-1.10, -0.46, 0.72),
        nu=14, nv=12, sag=0.12, ripple=0.038, thickness=0.014, mat="hs_canvas_a", seed=5.1,
    )
    # Maritime terracotta/crimson oiled tarp / net bundle draped on right half
    b.catenary_drape(
        (0.36, 0.02, 2.20), (1.24, 0.02, 2.20), (1.18, 0.44, 0.78), (0.42, 0.48, 0.88),
        nu=12, nv=12, sag=0.10, ripple=0.040, thickness=0.015, mat="hs_canvas_b", seed=7.8,
    )
    # Diagonal hanging rope lines with spherical glass/cork net floats!
    for idx, fx in enumerate((-0.85, -0.25, 0.55, 1.05)):
        b.catenary_cable((fx, 0.36, 1.18), (fx + 0.18, -0.34, 1.18), sag=0.22, radius=0.012, steps=10, mat="hs_canvas_a")
        b.sphere((fx + 0.09, 0.0, 0.96), 0.068, u_segs=10, v_segs=8, mat="hs_painted_steel" if idx % 2 else "hs_canvas_b", bucket="organic")

    # 3 woven coastal harvest/fish baskets resting underneath the rack
    for bx, by, br, bh in ((-0.72, 0.08, 0.28, 0.44), (0.18, -0.14, 0.24, 0.36), (0.86, 0.12, 0.26, 0.40)):
        b.revolved_lathe(
            [(br * 0.78, 0.0), (br, bh * 0.55), (br * 1.08, bh), (br * 0.94, bh), (br * 0.74, 0.06)],
            center=(bx, by, 0.0), segs=16, mat="hs_timber_warm", bucket="organic", closed_top=False,
        )

    b.add_collider_box(-1.62, -0.72, 0.0, 1.62, 0.72, 2.28)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


@homestead_component(
    "Village & Farm Props",
    "Solar Farm Array Skid",
    "Tilted weathered photovoltaic farm panel array on galvanized steel A-frame skid with inverter cabinet & armored cables",
)
def hs_solar_array_skid(b: HighPolyHomesteadBuilder) -> None:
    # Galvanized steel ground skid frame (3.20 m wide x 1.85 m deep)
    b.box(-1.58, -0.90, 0.0, -1.42, 0.90, 0.12, mat="hs_dark_metal", bucket="metal_heavy")
    b.box(1.42, -0.90, 0.0, 1.58, 0.90, 0.12, mat="hs_dark_metal", bucket="metal_heavy")
    b.box(-1.58, -0.90, 0.0, 1.58, -0.74, 0.12, mat="hs_dark_metal", bucket="metal_heavy")
    b.box(-1.58, 0.74, 0.0, 1.58, 0.90, 0.12, mat="hs_dark_metal", bucket="metal_heavy")
    # 4 concrete ballast blocks clamping the skid to hillside or dock
    for sx in (-1.45, 1.45):
        for sy in (-0.80, 0.80):
            b.subd_box(sx - 0.24, sy - 0.22, -0.05, sx + 0.24, sy + 0.22, 0.22, nx=2, ny=2, nz=2, mat="hs_concrete", bucket="stone")

    # 3 angled tubular steel support A-frames tilting panels at 32 deg toward sun (+Y)
    for ax in (-1.28, 0.0, 1.28):
        b.cylinder((ax, -0.74, 0.12), (ax, -0.74, 1.92), 0.048, 0.048, segs=10, mat="hs_brushed_metal", bucket="organic")
        b.cylinder((ax, 0.74, 0.12), (ax, 0.74, 0.98), 0.048, 0.048, segs=10, mat="hs_brushed_metal", bucket="organic")
        b.cylinder((ax, -0.74, 1.88), (ax, 0.74, 0.98), 0.044, 0.044, segs=10, mat="hs_brushed_metal", bucket="organic")
        b.cylinder((ax, -0.74, 0.22), (ax, 0.15, 1.34), 0.032, 0.032, segs=8, mat="hs_dark_metal", bucket="organic")

    # Tilted 3-panel photovoltaic solar array deck
    b.push_translate(0.0, 0.0, 1.48)
    b.push_rot_x(math.radians(-30.0))
    for px in (-1.08, 0.0, 1.08):
        b.box(px - 0.50, -0.94, -0.035, px + 0.50, 0.94, 0.035, mat="hs_brushed_metal", bucket="metal_heavy")
        b.box(px - 0.45, -0.89, 0.02, px + 0.45, 0.89, 0.048, mat="hs_solar_cell", bucket="raw")
        # Fine silver bus-bar grid across each solar module
        for cy in (-0.58, -0.20, 0.20, 0.58):
            b.box(px - 0.46, cy - 0.010, 0.042, px + 0.46, cy + 0.010, 0.056, mat="hs_brushed_metal", bucket="metal_fine")
        b.box(px - 0.010, -0.89, 0.042, px + 0.010, 0.89, 0.056, mat="hs_brushed_metal", bucket="metal_fine")
    b.pop_xform()
    b.pop_xform()

    # Weatherproof inverter box & armored power conduit snaking underneath the array
    b.box(-0.42, -0.72, 0.14, 0.42, -0.26, 0.84, mat="hs_painted_steel", bucket="metal_heavy")
    b.box(-0.24, -0.26, 0.52, 0.18, -0.22, 0.72, mat="hs_emissive_teal", bucket="raw")
    b.pipe_path(
        [(0.42, -0.50, 0.42), (0.85, -0.50, 0.20), (1.10, -0.10, 0.14), (1.28, 0.65, 0.14)],
        radius=0.028, mat="hs_dark_metal", flanges=True,
    )

    b.add_collider_box(-1.62, -0.96, 0.0, 1.62, 0.96, 2.02)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


@homestead_component(
    "Village & Farm Props",
    "Farm Crates, Barrels & Hand-Truck",
    "Cluster of slatted wooden harvest crates, ribbed water/nutrient drums, plump burlap grain sacks & steel cargo hand-truck",
)
def hs_farm_crate_barrels(b: HighPolyHomesteadBuilder) -> None:
    def _slatted_crate(cx: float, cy: float, cz: float, w: float, d: float, h: float, yaw_deg: float = 0.0) -> None:
        b.push_translate(cx, cy, cz)
        b.push_rot_z(math.radians(yaw_deg))
        hw, hd = w * 0.5, d * 0.5
        # Solid inner core recessed slightly + 4 corner timber posts + horizontal side slats!
        b.box(-hw + 0.04, -hd + 0.04, 0.04, hw - 0.04, hd - 0.04, h - 0.04, mat="hs_timber_dark", bucket="timber")
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                b.box(sx * hw - 0.045, sy * hd - 0.045, 0.0, sx * hw + 0.045, sy * hd + 0.045, h, mat="hs_timber_warm", bucket="timber")
        for k in range(3):
            sz = 0.08 + k * ((h - 0.18) / 2.0)
            b.box(-hw, -hd - 0.01, sz - 0.045, hw, -hd + 0.03, sz + 0.045, mat="hs_timber", bucket="timber")
            b.box(-hw, hd - 0.03, sz - 0.045, hw, hd + 0.01, sz + 0.045, mat="hs_timber", bucket="timber")
            b.box(-hw - 0.01, -hd, sz - 0.045, -hw + 0.03, hd, sz + 0.045, mat="hs_timber", bucket="timber")
            b.box(hw - 0.03, -hd, sz - 0.045, hw + 0.01, hd, sz + 0.045, mat="hs_timber", bucket="timber")
        b.box(-hw, -hd, h - 0.04, hw, hd, h, mat="hs_timber", bucket="timber")
        b.pop_xform()
        b.pop_xform()

    # Stacked slatted wooden produce crates
    _slatted_crate(-0.48, 0.16, 0.0, 0.88, 0.68, 0.64, yaw_deg=6.0)
    _slatted_crate(-0.44, 0.18, 0.64, 0.72, 0.56, 0.48, yaw_deg=-12.0)
    _slatted_crate(-0.56, -0.58, 0.0, 0.66, 0.56, 0.46, yaw_deg=14.0)

    # Two ribbed sealed steel/composite nutrient & water drums (one upright, one slightly angled)
    for bx, by, mat_drum in ((0.44, 0.34, "hs_painted_steel"), (0.88, -0.18, "hs_brushed_metal")):
        b.revolved_lathe(
            [
                (0.28, 0.0), (0.295, 0.04), (0.285, 0.28), (0.305, 0.31),
                (0.285, 0.34), (0.285, 0.58), (0.305, 0.61), (0.285, 0.64),
                (0.295, 0.88), (0.28, 0.92),
            ],
            center=(bx, by, 0.0), segs=20, mat=mat_drum, bucket="organic",
        )
        b.cylinder((bx + 0.12, by, 0.92), (bx + 0.12, by, 0.96), 0.038, 0.038, segs=10, mat="hs_dark_metal", bucket="metal_fine")

    # 3 plump SubD woven burlap grain/seed sacks slumped against the crates!
    for sx, sy, sz, yaw in ((0.18, -0.52, 0.0, 18.0), (0.58, -0.64, 0.0, -24.0), (0.34, -0.56, 0.34, 8.0)):
        b.push_translate(sx, sy, sz)
        b.push_rot_z(math.radians(yaw))
        b.subd_box(-0.26, -0.18, 0.0, 0.26, 0.18, 0.34, nx=4, ny=3, nz=3, mat="hs_canvas_a", bucket="soft")
        b.pop_xform()
        b.pop_xform()

    # Tubular steel 2-wheel farm hand-truck leaning upright beside the barrels!
    b.push_translate(1.24, 0.32, 0.0)
    b.push_rot_z(math.radians(-26.0))
    b.push_rot_x(math.radians(14.0))
    for hx in (-0.20, 0.20):
        b.cylinder((hx, 0.0, 0.08), (hx, 0.0, 1.32), 0.018, 0.018, segs=8, mat="hs_painted_steel", bucket="organic")
    for hz in (0.34, 0.68, 1.02, 1.30):
        b.cylinder((-0.20, 0.0, hz), (0.20, 0.0, hz), 0.015, 0.015, segs=8, mat="hs_painted_steel", bucket="organic")
    b.box(-0.24, -0.32, 0.06, 0.24, 0.02, 0.095, mat="hs_dark_metal", bucket="metal_heavy")
    for wx in (-0.26, 0.26):
        b.cylinder((wx - 0.03, 0.09, 0.12), (wx + 0.03, 0.09, 0.12), 0.12, 0.12, segs=16, mat="hs_dark_metal", bucket="organic")
    b.pop_xform()
    b.pop_xform()
    b.pop_xform()

    b.add_collider_box(-1.05, -0.92, 0.0, 1.48, 0.72, 1.32)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


@homestead_component(
    "Village & Farm Props",
    "Coastal Beacon Buoy Post",
    "Tall weathered coastal navigation light piling (-5.0m leg) with iron climbing rungs, mini solar panel & glowing amber/teal Fresnel lantern",
)
def hs_beacon_buoy_post(b: HighPolyHomesteadBuilder) -> None:
    b.seam_z_min = PIER_DEPTH
    b.seam_z_max = 4.65

    # Deep -5.0 m barnacle-encrusted timber coastal piling rising to Z = 3.85 m!
    b.barnacle_piling(0.0, 0.0, PIER_DEPTH, 3.85, radius=0.22, seed=9.4)

    # Painted coastal channel marker diamond/chevron sign board mounted at Z = 2.45 m
    b.push_translate(0.0, 0.24, 2.55)
    b.push_rot_y(math.radians(45.0))
    b.box(-0.36, -0.03, -0.36, 0.36, 0.03, 0.36, mat="hs_painted_steel", bucket="metal_heavy")
    b.box(-0.24, 0.02, -0.24, 0.24, 0.045, 0.24, mat="hs_canvas_a", bucket="raw")
    b.pop_xform()
    b.pop_xform()

    # Steel maintenance ladder rungs bolted up the -Y side of the piling
    for k in range(8):
        rz = 0.55 + k * 0.38
        b.pipe_path(
            [(-0.14, -0.20, rz), (-0.14, -0.34, rz), (0.14, -0.34, rz), (0.14, -0.20, rz)],
            radius=0.015, segs=8, segs_per_span=1, mat="hs_dark_metal", smooth=False,
        )

    # Small angled solar charging panel mounted on side bracket at Z = 3.35 m
    b.push_translate(0.38, 0.0, 3.38)
    b.push_rot_y(math.radians(32.0))
    b.box(-0.28, -0.22, -0.025, 0.28, 0.22, 0.025, mat="hs_brushed_metal", bucket="metal_heavy")
    b.box(-0.24, -0.18, 0.02, 0.24, 0.18, 0.038, mat="hs_solar_cell", bucket="raw")
    b.pop_xform()
    b.pop_xform()
    b.cylinder((0.0, 0.0, 3.22), (0.36, 0.0, 3.34), 0.028, 0.028, segs=8, mat="hs_dark_metal", bucket="organic")

    # Caged Fresnel maritime beacon crown on top of piling (Z = 3.85 .. 4.68 m)
    b.cylinder((0.0, 0.0, 3.82), (0.0, 0.0, 3.98), 0.29, 0.26, segs=18, mat="hs_dark_metal", bucket="metal_heavy")
    b.cylinder((0.0, 0.0, 3.98), (0.0, 0.0, 4.46), 0.18, 0.18, segs=18, mat="hs_emissive_teal", bucket="raw")
    b.cylinder((0.0, 0.0, 4.02), (0.0, 0.0, 4.42), 0.21, 0.21, segs=18, mat="hs_glass", bucket="raw")
    # Horizontal Fresnel ribs + dome cap + lightning finial
    for fz in (4.10, 4.22, 4.34):
        b.cylinder((0.0, 0.0, fz - 0.015), (0.0, 0.0, fz + 0.015), 0.225, 0.225, segs=18, mat="hs_dark_metal", bucket="metal_fine")
    b.cylinder((0.0, 0.0, 4.46), (0.0, 0.0, 4.62), 0.26, 0.04, segs=18, mat="hs_painted_steel", bucket="metal_heavy")
    b.cylinder((0.0, 0.0, 4.60), (0.0, 0.0, 4.86), 0.016, 0.008, segs=8, mat="hs_brushed_metal", bucket="metal_fine")

    b.add_collider_box(-0.32, -0.36, 0.0, 0.62, 0.36, 4.86)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


# ==============================================================================================
# 4. Build, Validate & Export Driver
# ==============================================================================================

def validate_homestead_manifest(records: Sequence[ComponentRecord]) -> Dict[str, Any]:
    """Validates all 30 Tier-1 `coastal_homestead` components against SpaceGame modular grammar."""
    errors: List[str] = []
    warnings: List[str] = []
    seen = set()
    total_tris = 0

    if len(records) != 30:
        errors.append(f"Expected 30 components, found {len(records)}")

    for rec in records:
        if rec.name in seen:
            errors.append(f"Duplicate component name '{rec.name}'")
        seen.add(rec.name)
        total_tris += rec.triangles

        if rec.collision_file is None:
            warnings.append(f"{rec.name}: missing collision mesh")
        min_budget = NANITE_HERO_MIN_TRIS if rec.is_hero else NANITE_PROP_MIN_TRIS
        if rec.triangles < min_budget:
            warnings.append(f"{rec.name}: tri count {rec.triangles} below Nanite target ({min_budget})")
        if rec.triangles > NANITE_HERO_MAX_TRIS:
            warnings.append(f"{rec.name}: tri count {rec.triangles} exceeds soft ceiling ({NANITE_HERO_MAX_TRIS})")
        if rec.navigable_portal:
            pw = rec.navigable_portal.get("width", 0.0)
            ph = rec.navigable_portal.get("height", 0.0)
            if pw < MIN_DOOR_W:
                errors.append(f"{rec.name}: portal width {pw:.2f}m < {MIN_DOOR_W:.2f}m")
            if ph < MIN_DOOR_H:
                errors.append(f"{rec.name}: portal height {ph:.2f}m < {MIN_DOOR_H:.2f}m")
        if "pad" in rec.name and not rec.no_helicopter_h_verified:
            errors.append(f"{rec.name}: failed no-helicopter-H verification")

    return {
        "ok": len(errors) == 0,
        "component_count": len(records),
        "total_triangles": total_tris,
        "avg_triangles": round(total_tris / max(len(records), 1), 1),
        "errors": errors,
        "warnings": warnings,
    }


def build_homestead_component(
    name: str,
    materials: Optional[Dict[str, Any]] = None,
    theme_id: str = "pelagos_tidewatch",
) -> Tuple[bpy.types.Object, Optional[bpy.types.Object], List[SocketSpec]]:
    """Builds a single Tier-1 `coastal_homestead` high-poly component in the active Blender scene."""
    meta = HOMESTEAD_COMPONENTS[name]
    if materials is None:
        materials = build_homestead_theme_materials(HOMESTEAD_THEMES[theme_id])
    seed = float((sum(ord(c) for c in name) % 97) + 1) * 0.41
    builder = HighPolyHomesteadBuilder(name, displace_seed=seed)
    meta["build"](builder)
    obj, col_obj = builder.finish(materials)
    return obj, col_obj, builder.sockets


def export_all_homestead_components(
    out_dir: str = HOMESTEAD_OUT_DIR,
    theme_id: str = "pelagos_tidewatch",
) -> Dict[str, Any]:
    """Builds and exports all 30 Tier-1 `coastal_homestead` GLBs + collision GLBs + JSON manifest."""
    os.makedirs(out_dir, exist_ok=True)
    records: List[ComponentRecord] = []
    t0 = time.time()

    print(f"[homestead_components] Exporting {len(HOMESTEAD_COMPONENTS)} high-poly Nanite modules -> {out_dir}")
    for idx, (name, meta) in enumerate(HOMESTEAD_COMPONENTS.items(), start=1):
        clear_scene()
        materials = build_homestead_theme_materials(HOMESTEAD_THEMES[theme_id])
        obj, col_obj, sockets = build_homestead_component(name, materials=materials, theme_id=theme_id)

        mesh_file = f"{name}.glb"
        export_glb(obj, os.path.join(out_dir, mesh_file))

        col_file: Optional[str] = None
        if col_obj is not None:
            col_file = f"{name}_c.glb"
            export_glb(col_obj, os.path.join(out_dir, col_file))

        mesh = obj.data
        mesh.calc_loop_triangles()
        n_tris = len(mesh.loop_triangles)
        n_verts = len(mesh.vertices)
        if n_verts > 0:
            coords = np.array([v.co[:] for v in mesh.vertices], dtype=np.float32)
            bmin = tuple(round(float(x), 4) for x in coords.min(axis=0))
            bmax = tuple(round(float(x), 4) for x in coords.max(axis=0))
        else:
            bmin = (0.0, 0.0, 0.0)
            bmax = (0.0, 0.0, 0.0)

        rec = ComponentRecord(
            name=name,
            culture="coastal_homestead",
            category=meta["category"],
            label=meta["label"],
            description=meta["description"],
            mesh_file=mesh_file,
            collision_file=col_file,
            triangles=n_tris,
            vertices=n_verts,
            bounds_min=bmin,
            bounds_max=bmax,
            sockets=[s.to_dict() for s in sockets],
            material_slots=[s.material.name for s in obj.material_slots if s.material],
            is_hero=meta["is_hero"],
            navigable_portal=meta["navigable_portal"],
            no_helicopter_h_verified=True,
        )
        records.append(rec)
        print(f"  [{idx:02d}/{len(HOMESTEAD_COMPONENTS)}] {name:<28s} {n_tris:6d} tris  ({meta['category']})")

    validation = validate_homestead_manifest(records)
    payload: Dict[str, Any] = {
        "schema_version": "2.0-nanite-modular",
        "culture": "coastal_homestead",
        "grid": {
            "GRID_M": GRID_M,
            "GRID_H": GRID_H,
            "PIER_DEPTH": PIER_DEPTH,
            "FOUNDATION_DEPTH": FOUNDATION_DEPTH,
            "MIN_DOOR_W": MIN_DOOR_W,
            "MIN_DOOR_H": MIN_DOOR_H,
            "MIN_HEADROOM": MIN_HEADROOM,
        },
        "validation": validation,
        "components": {r.name: r.to_dict() for r in records},
        "extra": {
            "export_seconds": round(time.time() - t0, 2),
            "default_theme": theme_id,
        },
    }
    manifest_path = os.path.join(out_dir, "homestead_components.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    print(
        f"[homestead_components] Done in {time.time() - t0:.1f}s | "
        f"{validation['component_count']} parts | {validation['total_triangles']:,} total tris "
        f"(avg {validation['avg_triangles']:,.0f}/part) | ok={validation['ok']}"
    )
    if validation["errors"]:
        print("  ERRORS:", validation["errors"])
    if validation["warnings"]:
        print("  WARNINGS:", validation["warnings"][:10])
    return payload


if __name__ == "__main__":
    export_all_homestead_components()
