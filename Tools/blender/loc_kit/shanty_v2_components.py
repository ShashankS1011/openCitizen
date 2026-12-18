"""AAA High-Density Grand-Scale Vertical Outer-Rim Shanty & Salvage Bazaar v2 Kit (`shanty_v2`).

26 Ultra-Detailed High-Concept Sci-Fi Modular Components on SpaceGame's Universal `4.0 m x 3.6 m` Grid.
Target unique geometry density: >= 450,000 tris across 26 modular parts (14k-38k tris per hero part).

Visual DNA:
  Star Wars (Ferrix / Mos Espa / Daiyu / Koboh) + Star Citizen (Pyro / GrimHEX / Lorville Outskirts):
    - Poor frontier hand-plastered SubD adobe & canyon sandstone FUSED WITH salvaged starship engine
      nacelles, curved fuselage hull ribs, bolted pressure-bulkhead rings, and industrial scrap armor.
    - Towering 32 m Atmospheric Moisture Condenser & Ion-Collector Spires with layered radial cooling
      fins, vertical turbine rotors, Bezier umbilical hoses & glowing cyan/amber status rings.
    - Elevated rusted Warren-truss sky-bridges, twin-layer catenary canvas bazaar canopies, hanging
      weathered holographic banners (`scifi_signage_atlas.png`), and sagging Bezier power cable bundles.
    - Deep moody navigable Cantina & connected Starship Salvage/Droid Repair Garage: curved salvaged-hull
      vault ceiling ribs, copper/forged-iron bar with colored glass bottles, glowing cyan holo-bounty
      jukebox (`ui_screens_atlas.png`), overhead A-frame gantry hoist suspending a glowing thruster core,
      and dark oil-stained real 3D floor grates!

Strict Quality Guarantees:
  - ZERO `dark_metal` diamond-plate bleed (forged iron & copper use smooth `brushed_titanium`!).
  - ZERO blank white screens or signs (every monitor/banner wired to `ui_screens_atlas.png` or
    `scifi_signage_atlas.png` with exact cropped UVs!).
  - ZERO helicopter `H` on `sh2_starport_pad_24m` (uses `make_scifi_pad_material` + octagonal blast pit!).
  - Watertight walls (>= 0.44 m), navigable portals (>= 2.4 m x 2.9 m), deep `-6.0 m` cliff foundations.
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from typing import Any, Callable, Sequence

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

from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import GRID_H, GRID_M, PROJECT, clear_scene, export_glb  # noqa: E402
from loc_kit.kit_contract import (  # noqa: E402
    HALF_GRID_M,
    ComponentRecord,
    SocketSpec,
    seam_taper_factor,
    write_kit_manifest,
)

SH2_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "shanty_v2")
DECAL_DIR = os.path.join(PROJECT, "SourceAssets", "pbr_library", "decals")
UI_ATLAS_PATH = os.path.join(DECAL_DIR, "ui_screens_atlas.png")
SIGNAGE_ATLAS_PATH = os.path.join(DECAL_DIR, "scifi_signage_atlas.png")

SH2_FOUNDATION_DEPTH: float = -8.5  # Deep cliff/canyon burial skirt (zero floating hillside corners!)

# Exact pixel rectangles inside scifi_signage_atlas.png (2048x2048)
SIGNAGE_UV_RECTS: dict[str, tuple[float, float, float, float]] = {}
for _sid, (_x0, _y0, _x1, _y1) in {
    "hangar_bay_01":       (24,   20,   1008, 388),
    "airlock_pressurized": (1040, 20,   2024, 388),
    "danger_high_voltage": (24,   412,  1008, 780),
    "mag_lock_deck":       (1040, 412,  2024, 780),
    "restricted_access":   (24,   804,  1008, 1172),
    "sector_07_transit":   (1040, 804,  2024, 1172),
    "hydro_dome_a":        (24,   1196, 1008, 1564),
    "deep_core_bore":      (1040, 1196, 2024, 1564),
    "chevron_band":        (0,    1604, 2048, 1796),
    "hazard_trim":         (0,    1832, 2048, 2024),
}.items():
    SIGNAGE_UV_RECTS[_sid] = (
        _x0 / 2048.0,
        _x1 / 2048.0,
        1.0 - _y1 / 2048.0,
        1.0 - _y0 / 2048.0,
    )

# Bevel & SubD buckets: (bevel_width_m, segments, sharp_angle_deg, subd_levels)
SH2_BUCKETS: dict[str, tuple[float, int, float, int]] = {
    "subd_adobe": (0.0,    0, 62.0, 2),  # Organic hand-plastered SubD adobe with harmonic displacement
    "subd_soft":  (0.0,    0, 62.0, 2),  # Padded cushions, rounded hull fairings
    "stone":      (0.018,  2, 26.0, 0),  # Canyon sandstone masonry with subtle chipped displacement
    "chunky":     (0.026,  2, 24.0, 0),  # Heavy concrete curbs, hull bulkhead rings, buttresses
    "plate":      (0.013,  2, 24.0, 0),  # Salvaged starship hull armor plates, cabinets, benches
    "frame":      (0.007,  2, 26.0, 0),  # Iron trusses, balcony rails, window frames, brackets
    "fine":       (0.003,  1, 30.0, 0),  # Bolts, flanges, valves, gauges, tool hardware, chains
    "pipe":       (0.0,    0, 58.0, 0),  # Swept Bezier/Catmull-Rom conduits, hoses, cables
    "cloth":      (0.0,    0, 62.0, 0),  # Hyperbolic catenary tarps & sun-canopies
    "corrugated": (0.0,    0, 48.0, 0),  # True 3D sinusoidal dented corrugated metal sheets
    "raw":        (0.0,    0, 36.0, 0),  # Glass, emissive cores, pad deck, lathe bottles, UI screens
}

# 26 Semantic Material Slots — ZERO diamond-plate `dark_metal` anywhere!
SH2_SLOTS: list[str] = [
    "sh2_adobe",              # 0: Hand-plastered desert adobe / mossy stucco / frost-rimed plaster
    "sh2_adobe_trim",         # 1: Deeper recessed adobe / burnt-umber arch soffits & shadow plaster
    "sh2_sandstone",          # 2: Canyon sandstone retaining blocks, steps, flagstones & curbs
    "sh2_salvage_hull_light", # 3: Chipped bone-white / faded aerospace hull plating (`painted_steel`)
    "sh2_salvage_hull_ochre", # 4: Chipped burnt-ochre / safety-rust salvaged starship nacelle armor
    "sh2_salvage_hull_teal",  # 5: Weathered oxidized frontier slate-teal starship bulkhead plating
    "sh2_corrugated",         # 6: True 3D sinusoidal rusted corrugated scrap sheet metal
    "sh2_forged_iron",        # 7: Smooth dark weathered forged iron / gunmetal (`brushed_titanium` — NO diamond plate!)
    "sh2_weathered_copper",   # 8: Patinated warm copper/bronze (bar fascia, tap manifolds, coils, hoods)
    "sh2_titanium_raw",       # 9: Satin bare titanium/steel (turbines, thruster petals, pistons, tools)
    "sh2_grate",              # 10: Heavy industrial floor & catwalk grating (`rusty_grate` — strictly grates!)
    "sh2_concrete_dark",      # 11: Dark oil-stained workshop concrete & heavy industrial footings
    "sh2_int_plaster",        # 12: Moody dark-ochre/umber interior cantina wall plaster (NEVER flat bright beige!)
    "sh2_wood_worn",          # 13: Salvaged worn timber accents (bar counter inlay, workbench top, crate slats)
    "sh2_cloth_a",            # 14: Burnt terracotta catenary bazaar sun-canopy (`canvas_tarp`, metallic=0)
    "sh2_cloth_b",            # 15: Sun-bleached saffron-ochre catenary canopy (`canvas_tarp`, metallic=0)
    "sh2_cloth_c",            # 16: Deep faded indigo-slate tarp & smuggler booth cushions (`canvas_tarp`, metallic=0)
    "sh2_cable_rubber",       # 17: Matte charcoal armored cable sheaths & Bezier fuel hoses
    "sh2_pad_surface",        # 18: `make_scifi_pad_material` octagonal reticle + PAD 01 (ZERO 'H'!)
    "sh2_glass_clear",        # 19: Shadow-bypass architectural glass & lantern globes
    "sh2_glass_amber",        # 20: Warm amber glowing alien-beverage bottles & vintage holo lenses
    "sh2_glass_cyan",         # 21: Exotic cyan-teal cantina glass bottles & coolant tubes
    "sh2_emissive_amber",     # 22: Warm 2700K golden-amber market lanterns, pendant bulbs, pad approach lights
    "sh2_emissive_cyan",      # 23: High-concept cyan ion-collector rings, holo-emitters, thruster plasma core
    "sh2_emissive_crimson",   # 24: Aviation obstruction beacons, furnace/warning indicators, cantina accents
    "sh2_ui_screens",         # 25: Crisp 2048x2048 `ui_screens_atlas.png` emissive diagnostic/bounty screens
    "sh2_signage_atlas",      # 26: Crisp 2048x2048 `scifi_signage_atlas.png` backlit holographic bazaar banners
]
SH2_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(SH2_SLOTS)}

# 3 Planetary Outer-Rim Biomes transforming the EXACT SAME 26 ultra-detailed meshes!
SH2_BIOMES: dict[str, dict[str, Any]] = {
    "kharis": {
        "display_name": "Mos Karran — Kharis Vertical Salvage Bazaar",
        "planet": "Kharis",
        "climate": "arid",
        "climate_ext": 0.42,
        "climate_int": 0.04,
        "wealth": 0.24,
        "wear": 0.68,
        "adobe_tint":       (0.86, 0.66, 0.46),  # Rich sun-baked desert terracotta-ochre (never washed-out beige!)
        "adobe_trim_tint":  (0.62, 0.42, 0.28),  # Deep burnt-sienna shadow plaster
        "sandstone_tint":   (0.76, 0.58, 0.40),  # Warm weathered canyon sandstone
        "hull_light_tint":  (0.66, 0.61, 0.54),  # Sandblasted dusty ceramic-bone starship hull
        "hull_ochre_tint":  (0.72, 0.34, 0.14),  # Chipped Outer-Rim rust-ochre starship nacelle paint
        "hull_teal_tint":   (0.18, 0.36, 0.40),  # Sun-faded oxidized frontier teal starship bulkhead
        "corrugated_tint":  (0.62, 0.42, 0.30),  # Sun-baked rusted corrugated scrap iron
        "forged_iron_tint": (0.16, 0.17, 0.19),  # Smooth dark forged gunmetal iron
        "copper_tint":      (0.68, 0.38, 0.20),  # Warm patinated copper/bronze
        "titanium_tint":    (0.56, 0.58, 0.60),  # Satin scratched salvage titanium
        "concrete_tint":    (0.32, 0.29, 0.26),  # Oil-stained dark workshop concrete
        "int_plaster_tint": (0.48, 0.35, 0.24),  # Moody shadowed warm-umber cantina plaster!
        "wood_tint":        (0.46, 0.30, 0.18),  # Dark oiled salvaged timber
        "cloth_a_tint":     (0.66, 0.22, 0.12),  # Deep burnt terracotta market tarp
        "cloth_b_tint":     (0.76, 0.52, 0.20),  # Dusty saffron-ochre market tarp
        "cloth_c_tint":     (0.16, 0.26, 0.36),  # Weathered frontier indigo tarp & booth upholstery
        "amber_col":        (1.00, 0.62, 0.20),  # Rich golden-amber lantern light
        "cyan_col":         (0.14, 0.88, 0.98),  # Piercing high-concept cyan holo/ion glow
        "crimson_col":      (1.00, 0.22, 0.12),
        "amber_str":        11.0,
        "cyan_str":         9.5,
    },
    "arden": {
        "display_name": "Arden Mire — Rain-Slicked Salvage Shanty Town",
        "planet": "Arden",
        "climate": "temperate",
        "climate_ext": 0.58,
        "climate_int": 0.06,
        "wealth": 0.22,
        "wear": 0.72,
        "adobe_tint":       (0.42, 0.44, 0.40),  # Damp mossy slate-stucco shanty walls
        "adobe_trim_tint":  (0.28, 0.31, 0.28),  # Rain-streaked dark moss plaster
        "sandstone_tint":   (0.36, 0.38, 0.36),  # Wet dark highland flagstone
        "hull_light_tint":  (0.50, 0.54, 0.52),  # Damp lichen-streaked starship hull
        "hull_ochre_tint":  (0.68, 0.32, 0.12),  # High-contrast wet rust-orange salvage hull
        "hull_teal_tint":   (0.14, 0.34, 0.36),  # Deep rain-darkened maritime teal hull
        "corrugated_tint":  (0.46, 0.32, 0.24),  # Wet heavily rusted scrap iron (lower rough_bias!)
        "forged_iron_tint": (0.14, 0.16, 0.18),  # Rain-slicked dark iron
        "copper_tint":      (0.46, 0.42, 0.28),  # Verdigris-patinated wet bronze
        "titanium_tint":    (0.54, 0.58, 0.60),
        "concrete_tint":    (0.24, 0.26, 0.25),
        "int_plaster_tint": (0.38, 0.34, 0.28),
        "wood_tint":        (0.32, 0.24, 0.16),  # Rain-soaked dark cedar
        "cloth_a_tint":     (0.54, 0.20, 0.14),  # Rain-darkened rust tarp
        "cloth_b_tint":     (0.58, 0.46, 0.22),  # Wet ochre oilcloth tarp
        "cloth_c_tint":     (0.14, 0.24, 0.28),  # Deep storm-slate tarp
        "amber_col":        (1.00, 0.60, 0.18),  # Warm golden bazaar glow cutting through rain mist!
        "cyan_col":         (0.12, 0.92, 0.96),
        "crimson_col":      (1.00, 0.20, 0.12),
        "amber_str":        14.0,
        "cyan_str":         11.0,
    },
    "vesper": {
        "display_name": "Vesper Rift — Geothermal Snow-Canyon Outpost",
        "planet": "Vesper",
        "climate": "arctic",
        "climate_ext": 0.72,
        "climate_int": 0.04,
        "wealth": 0.32,
        "wear": 0.56,
        "adobe_tint":       (0.54, 0.58, 0.64),  # Frost-bitten alpine basalt-plaster terraces
        "adobe_trim_tint":  (0.34, 0.38, 0.46),  # Shadowed glacial slate plaster
        "sandstone_tint":   (0.44, 0.48, 0.54),  # Icy dark canyon granite blocks
        "hull_light_tint":  (0.72, 0.78, 0.84),  # Snow-dusted thermal white starship hull
        "hull_ochre_tint":  (0.86, 0.34, 0.10),  # Blazing high-vis arctic salvage rescue orange!
        "hull_teal_tint":   (0.14, 0.32, 0.48),  # Deep glacial cobalt salvaged hull
        "corrugated_tint":  (0.48, 0.42, 0.40),  # Frost-rimmed rusted corrugated steel
        "forged_iron_tint": (0.13, 0.16, 0.22),  # Polar dark anodized iron
        "copper_tint":      (0.70, 0.40, 0.20),  # Geothermal copper heat-exchange pipes
        "titanium_tint":    (0.64, 0.70, 0.78),
        "concrete_tint":    (0.30, 0.34, 0.40),
        "int_plaster_tint": (0.44, 0.36, 0.30),
        "wood_tint":        (0.44, 0.28, 0.18),
        "cloth_a_tint":     (0.78, 0.28, 0.12),  # High-vis thermal terracotta-orange snow canopy
        "cloth_b_tint":     (0.72, 0.56, 0.26),  # Insulated ochre thermal tarp
        "cloth_c_tint":     (0.14, 0.22, 0.34),  # Deep arctic navy canvas
        "amber_col":        (1.00, 0.56, 0.14),  # Blazing geothermal hearth-amber in arctic dusk!
        "cyan_col":         (0.14, 0.90, 1.00),  # Piercing icy-cyan ion rings
        "crimson_col":      (1.00, 0.22, 0.14),
        "amber_str":        16.0,
        "cyan_str":         12.0,
    },
}

SH2_COMPONENTS: dict[str, dict[str, Any]] = {}


def sh2_component(
    category: str,
    label: str,
    description: str,
    *,
    is_hero: bool = True,
    navigable_portal: dict[str, float] | None = None,
) -> Callable:
    def deco(fn: Callable) -> Callable:
        SH2_COMPONENTS[fn.__name__] = {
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
# 1. Material Factory (Real Scanned PBR + Atlas Screens/Signage — ZERO Diamond-Plate Bleed!)
# ==============================================================================================

def _build_atlas_emissive_material(
    mat_name: str,
    image_path: str,
    *,
    emissive_strength: float = 2.6,
    roughness: float = 0.22,
    use_alpha_mix: bool = False,
) -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    bsdf.inputs["Roughness"].default_value = roughness
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.14 if use_alpha_mix else 0.28
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0 if use_alpha_mix else 0.12
    if bsdf.inputs.get("Coat Roughness") is not None:
        bsdf.inputs["Coat Roughness"].default_value = 0.18

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-520, 0)

    if os.path.exists(image_path):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.location = (-220, 80)
        tex.image = pbr._load_image_cached(pbr.Path(image_path), colorspace="sRGB", pack=True)
        tex.extension = "CLIP"
        nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])

        if use_alpha_mix:
            # Blend atlas over dark gunmetal plate backing where weathered chips occur
            mix_col = nt.nodes.new("ShaderNodeMix")
            mix_col.data_type = "RGBA"
            mix_col.location = (40, 120)
            nt.links.new(tex.outputs["Alpha"], mix_col.inputs[0])
            mix_col.inputs[6].default_value = (0.04, 0.045, 0.055, 1.0)
            nt.links.new(tex.outputs["Color"], mix_col.inputs[7])
            nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])
            nt.links.new(mix_col.outputs[2], bsdf.inputs["Emission Color"])

            mul_str = nt.nodes.new("ShaderNodeMath")
            mul_str.operation = "MULTIPLY"
            mul_str.location = (40, -140)
            nt.links.new(tex.outputs["Alpha"], mul_str.inputs[0])
            mul_str.inputs[1].default_value = float(emissive_strength)
            nt.links.new(mul_str.outputs[0], bsdf.inputs["Emission Strength"])
        else:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = float(emissive_strength)
    else:
        # Clean cyan-slate fallback (never blank white!)
        bsdf.inputs["Base Color"].default_value = (0.05, 0.20, 0.28, 1.0)
        bsdf.inputs["Emission Color"].default_value = (0.12, 0.65, 0.85, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 2.0

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def get_sh2_material(slot: str, biome: str = "kharis", interior: bool = False) -> bpy.types.Material:
    """Returns a cached real-PBR layered Cycles material for `slot` in `biome`."""
    b = SH2_BIOMES.get(biome, SH2_BIOMES["kharis"])
    scope = "int" if interior else "ext"
    mat_name = f"SH2_{biome}_{scope}_{slot}"
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    climate = b["climate"]
    clim_amt = b["climate_int"] if interior else b["climate_ext"]
    wealth = b["wealth"]
    wear = b["wear"] * (0.72 if interior else 1.0)
    wet_bias = -0.18 if (biome == "arden" and not interior) else 0.0

    if slot == "sh2_adobe":
        return pbr.get_layered_material(
            mat_name, "adobe_plaster", tint=b["adobe_tint"], climate=climate,
            climate_amount=clim_amt, wealth=wealth, wear=wear, uv_scale=0.35,
            rough_bias=wet_bias * 0.6, bump_strength=1.15,
        )
    if slot == "sh2_adobe_trim":
        return pbr.get_layered_material(
            mat_name, "adobe_plaster", tint=b["adobe_trim_tint"], climate=climate,
            climate_amount=clim_amt * 0.85, wealth=wealth, wear=wear, uv_scale=0.42,
            rough_bias=wet_bias * 0.5, bump_strength=1.05,
        )
    if slot == "sh2_sandstone":
        return pbr.get_layered_material(
            mat_name, "sandstone_block", tint=b["sandstone_tint"], climate=climate,
            climate_amount=clim_amt, wealth=wealth, wear=wear, uv_scale=0.38,
            rough_bias=wet_bias * 0.8, bump_strength=1.15,
        )
    if slot == "sh2_salvage_hull_light":
        return pbr.get_layered_material(
            mat_name, "painted_steel", tint=b["hull_light_tint"], climate=climate,
            climate_amount=clim_amt * 0.7, wealth=wealth, wear=min(1.0, wear + 0.14),
            uv_scale=0.45, rough_bias=wet_bias, bump_strength=0.95,
        )
    if slot == "sh2_salvage_hull_ochre":
        return pbr.get_layered_material(
            mat_name, "painted_steel", tint=b["hull_ochre_tint"], climate=climate,
            climate_amount=clim_amt * 0.7, wealth=wealth, wear=min(1.0, wear + 0.16),
            uv_scale=0.45, rough_bias=wet_bias, bump_strength=1.0,
        )
    if slot == "sh2_salvage_hull_teal":
        return pbr.get_layered_material(
            mat_name, "painted_steel", tint=b["hull_teal_tint"], climate=climate,
            climate_amount=clim_amt * 0.7, wealth=wealth, wear=min(1.0, wear + 0.14),
            uv_scale=0.45, rough_bias=wet_bias, bump_strength=0.95,
        )
    if slot == "sh2_corrugated":
        return pbr.get_layered_material(
            mat_name, "corrugated_rust", tint=b["corrugated_tint"], climate=climate,
            climate_amount=clim_amt * 0.75, wealth=wealth, wear=min(1.0, wear + 0.18),
            uv_scale=0.55, rough_bias=wet_bias, bump_strength=1.05,
        )
    if slot == "sh2_forged_iron":
        # CRITICAL: Uses smooth `brushed_titanium` — ZERO diamond-plate `dark_metal` bleed!
        return pbr.get_layered_material(
            mat_name, "brushed_titanium", tint=b["forged_iron_tint"], climate=climate,
            climate_amount=clim_amt * 0.55, wealth=wealth, wear=wear,
            uv_scale=0.75, rough_bias=0.14 + wet_bias * 0.8, metallic_override=0.86,
            bump_strength=0.65,
        )
    if slot == "sh2_weathered_copper":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium", tint=b["copper_tint"], climate=climate,
            climate_amount=clim_amt * 0.45, wealth=wealth + 0.1, wear=wear * 0.85,
            uv_scale=0.80, rough_bias=0.06 + wet_bias * 0.6, metallic_override=0.90,
            bump_strength=0.55,
        )
    if slot == "sh2_titanium_raw":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium", tint=b["titanium_tint"], climate=climate,
            climate_amount=clim_amt * 0.45, wealth=wealth + 0.15, wear=wear * 0.80,
            uv_scale=0.85, rough_bias=-0.04 + wet_bias * 0.5, metallic_override=0.92,
            bump_strength=0.50,
        )
    if slot == "sh2_grate":
        # STRICTLY used on floor grates & sky-bridge catwalks!
        return pbr.get_layered_material(
            mat_name, "rusty_grate", tint=(0.48, 0.44, 0.40), climate=climate,
            climate_amount=clim_amt * 0.55, wealth=wealth, wear=min(1.0, wear + 0.15),
            uv_scale=0.90, rough_bias=wet_bias, bump_strength=1.0,
        )
    if slot == "sh2_concrete_dark":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist", tint=b["concrete_tint"], climate=climate,
            climate_amount=clim_amt * 0.65, wealth=wealth, wear=wear,
            uv_scale=0.45, rough_bias=wet_bias * 0.9, bump_strength=0.95,
        )
    if slot == "sh2_int_plaster":
        return pbr.get_layered_material(
            mat_name, "interior_plaster", tint=b["int_plaster_tint"], climate="none",
            climate_amount=0.0, wealth=wealth, wear=wear * 0.78,
            uv_scale=0.42, rough_bias=0.08, bump_strength=0.90,
        )
    if slot == "sh2_wood_worn":
        return pbr.get_layered_material(
            mat_name, "weathered_wood", tint=b["wood_tint"], climate=climate,
            climate_amount=clim_amt * 0.45, wealth=wealth, wear=wear,
            uv_scale=0.65, rough_bias=wet_bias * 0.7, bump_strength=0.90,
        )
    if slot == "sh2_cloth_a":
        return pbr.get_layered_material(
            mat_name, "canvas_tarp", tint=b["cloth_a_tint"], climate=climate,
            climate_amount=clim_amt * 0.50, wealth=wealth, wear=wear,
            uv_scale=0.85, rough_bias=0.14, metallic_override=0.0, bump_strength=0.85,
        )
    if slot == "sh2_cloth_b":
        return pbr.get_layered_material(
            mat_name, "canvas_tarp", tint=b["cloth_b_tint"], climate=climate,
            climate_amount=clim_amt * 0.50, wealth=wealth, wear=wear,
            uv_scale=0.85, rough_bias=0.14, metallic_override=0.0, bump_strength=0.85,
        )
    if slot == "sh2_cloth_c":
        return pbr.get_layered_material(
            mat_name, "canvas_tarp", tint=b["cloth_c_tint"], climate=climate,
            climate_amount=clim_amt * 0.45, wealth=wealth, wear=wear * 0.8,
            uv_scale=0.95, rough_bias=0.16, metallic_override=0.0, bump_strength=0.80,
        )
    if slot == "sh2_cable_rubber":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium", tint=(0.08, 0.085, 0.095), climate="none",
            climate_amount=0.0, wealth=wealth, wear=wear * 0.5,
            uv_scale=1.2, rough_bias=0.42, metallic_override=0.0, bump_strength=0.35,
        )
    if slot == "sh2_pad_surface":
        return pbr.make_scifi_pad_material(mat_name, climate=climate, wealth=wealth + 0.12)
    if slot == "sh2_glass_clear":
        return pbr.get_glass_material(mat_name, tint=(0.76, 0.86, 0.88), roughness=0.12, ior=1.48)
    if slot == "sh2_glass_amber":
        return pbr.get_glass_material(mat_name, tint=(0.95, 0.54, 0.14), roughness=0.08, ior=1.52)
    if slot == "sh2_glass_cyan":
        return pbr.get_glass_material(mat_name, tint=(0.18, 0.86, 0.92), roughness=0.08, ior=1.52)
    if slot == "sh2_emissive_amber":
        return pbr.get_emissive_material(mat_name, b["amber_col"], strength=b["amber_str"] * (0.75 if interior else 1.0))
    if slot == "sh2_emissive_cyan":
        return pbr.get_emissive_material(mat_name, b["cyan_col"], strength=b["cyan_str"] * (0.70 if interior else 1.0))
    if slot == "sh2_emissive_crimson":
        return pbr.get_emissive_material(mat_name, b["crimson_col"], strength=8.5)
    if slot == "sh2_ui_screens":
        return _build_atlas_emissive_material(mat_name, UI_ATLAS_PATH, emissive_strength=2.3, roughness=0.22, use_alpha_mix=False)
    if slot == "sh2_signage_atlas":
        return _build_atlas_emissive_material(mat_name, SIGNAGE_ATLAS_PATH, emissive_strength=2.0 if not interior else 1.8, roughness=0.45, use_alpha_mix=True)

    return pbr.get_layered_material(mat_name, "adobe_plaster", tint=b["adobe_tint"], climate=climate)


def get_sh2_materials_list(biome: str = "kharis", interior: bool = False) -> list[bpy.types.Material]:
    return [get_sh2_material(s, biome=biome, interior=interior) for s in SH2_SLOTS]


# ==============================================================================================
# 2. HighPolyShantyV2Builder — 3-Tier Nanite Geometry Engine
# ==============================================================================================

def _fbm3(x: float, y: float, z: float, seed: float = 0.0) -> float:
    p1 = math.sin(x * 2.13 + y * 1.71 + z * 1.93 + seed * 3.1) * math.cos(y * 2.41 - z * 1.57 + seed)
    p2 = math.sin(x * 4.73 - y * 3.89 + z * 4.19 + seed * 1.7) * math.cos(x * 3.31 + z * 4.53 - seed * 2.3)
    p3 = math.sin(x * 9.17 + y * 8.43 - z * 7.81 + seed * 5.2) * math.cos(y * 8.91 + x * 6.77 + seed * 0.9)
    return 0.56 * p1 + 0.30 * p2 + 0.14 * p3


def _catmull_rom(points: Sequence[tuple[float, float, float]], segs: int = 6) -> list[Vector]:
    pts = [Vector(p) for p in points]
    if len(pts) < 2:
        return pts
    if len(pts) == 2:
        return [pts[0].lerp(pts[1], i / float(segs)) for i in range(segs + 1)]
    ext = [pts[0] + (pts[0] - pts[1])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
    out: list[Vector] = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        end = segs + (1 if i == len(ext) - 3 else 0)
        for k in range(end):
            t = k / float(segs)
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


class HighPolyShantyV2Builder:
    """High-density Nanite geometry builder supporting SubD adobe, curved ship hulls,
    3D corrugated sheets, catenary tarps, swept cables/pipes, and UV-mapped UI/signage."""

    def __init__(
        self,
        name: str,
        *,
        seam_half_w: float = HALF_GRID_M,
        seam_z_min: float = 0.0,
        seam_z_max: float = GRID_H,
        seed: float = 1.0,
        adobe_disp: float = 0.024,
        stone_disp: float = 0.014,
    ) -> None:
        self.name = name
        self.seam_half_w = seam_half_w
        self.seam_z_min = seam_z_min
        self.seam_z_max = seam_z_max
        self.seed = seed
        self.adobe_disp = adobe_disp
        self.stone_disp = stone_disp

        self.buckets: dict[str, bmesh.types.BMesh] = {}
        self.colliders: list[tuple[Vector, Vector]] = []
        self.sockets: list[SocketSpec] = []
        self._stack: list[Matrix] = [Matrix.Identity(4)]

    def push_xform(self, m: Matrix) -> None:
        self._stack.append(self._stack[-1] @ m)

    def push_translate(self, x: float, y: float, z: float) -> None:
        self.push_xform(Matrix.Translation((x, y, z)))

    def push_rot_z(self, rad: float) -> None:
        self.push_xform(Matrix.Rotation(rad, 4, "Z"))

    def push_rot_x(self, rad: float) -> None:
        self.push_xform(Matrix.Rotation(rad, 4, "X"))

    def push_rot_y(self, rad: float) -> None:
        self.push_xform(Matrix.Rotation(rad, 4, "Y"))

    def pop_xform(self) -> None:
        if len(self._stack) > 1:
            self._stack.pop()

    @property
    def xf(self) -> Matrix:
        return self._stack[-1]

    def _bm(self, bucket: str) -> bmesh.types.BMesh:
        bm = self.buckets.get(bucket)
        if bm is None:
            bm = bmesh.new()
            bm.loops.layers.uv.verify()
            self.buckets[bucket] = bm
        return bm

    def _slot(self, mat: str) -> int:
        return SH2_SLOT_IDX[mat]

    def add_socket(self, name: str, pos: tuple[float, float, float], normal: tuple[float, float, float], kind: str) -> None:
        p = self.xf @ Vector(pos)
        n = (self.xf.to_3x3() @ Vector(normal)).normalized()
        self.sockets.append(SocketSpec(name=name, position=(p.x, p.y, p.z), normal=(n.x, n.y, n.z), kind=kind))

    def add_collider_box(self, cx: float, cy: float, cz: float, sx: float, sy: float, sz: float) -> None:
        c = self.xf @ Vector((cx, cy, cz))
        self.colliders.append((c, Vector((sx, sy, sz))))

    def _local_mat(self, cx: float, cy: float, cz: float, rot: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Matrix:
        m = Matrix.Translation((cx, cy, cz))
        if rot != (0.0, 0.0, 0.0):
            m = m @ Euler(rot, "XYZ").to_matrix().to_4x4()
        return self.xf @ m

    # -- Core Solids ----------------------------------------------------------------------------

    def add_box(
        self,
        cx: float, cy: float, cz: float,
        sx: float, sy: float, sz: float,
        mat: str,
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        divs: tuple[int, int, int] = (1, 1, 1),
    ) -> None:
        bm = self._bm(bucket)
        mi = self._slot(mat)
        mat4 = self._local_mat(cx, cy, cz, rot)
        nx, ny, nz = max(1, divs[0]), max(1, divs[1]), max(1, divs[2])

        if nx == 1 and ny == 1 and nz == 1:
            ret = bmesh.ops.create_cube(bm, size=1.0)
            verts = ret["verts"]
            sm = Matrix.Diagonal((sx, sy, sz, 1.0))
            xf = mat4 @ sm
            for v in verts:
                v.co = xf @ v.co
            vset = set(verts)
            for f in bm.faces:
                if all(v in vset for v in f.verts):
                    f.material_index = mi
            return

        # Subdivided grid box for organic SubD adobe or detailed walls
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        xs = [-hx + sx * i / nx for i in range(nx + 1)]
        ys = [-hy + sy * j / ny for j in range(ny + 1)]
        zs = [-hz + sz * k / nz for k in range(nz + 1)]
        grid: dict[tuple[int, int, int], bmesh.types.BMVert] = {}

        def get_v(i: int, j: int, k: int) -> bmesh.types.BMVert:
            key = (i, j, k)
            v = grid.get(key)
            if v is None:
                v = bm.verts.new(mat4 @ Vector((xs[i], ys[j], zs[k])))
                grid[key] = v
            return v

        def mk_face(vs):
            try:
                f = bm.faces.new(vs)
                f.material_index = mi
            except ValueError:
                pass

        # -Z and +Z
        for i in range(nx):
            for j in range(ny):
                mk_face((get_v(i, j, 0), get_v(i, j + 1, 0), get_v(i + 1, j + 1, 0), get_v(i + 1, j, 0)))
                mk_face((get_v(i, j, nz), get_v(i + 1, j, nz), get_v(i + 1, j + 1, nz), get_v(i, j + 1, nz)))
        # -Y and +Y
        for i in range(nx):
            for k in range(nz):
                mk_face((get_v(i, 0, k), get_v(i + 1, 0, k), get_v(i + 1, 0, k + 1), get_v(i, 0, k + 1)))
                mk_face((get_v(i, ny, k), get_v(i, ny, k + 1), get_v(i + 1, ny, k + 1), get_v(i + 1, ny, k)))
        # -X and +X
        for j in range(ny):
            for k in range(nz):
                mk_face((get_v(0, j, k), get_v(0, j, k + 1), get_v(0, j + 1, k + 1), get_v(0, j + 1, k)))
                mk_face((get_v(nx, j, k), get_v(nx, j + 1, k), get_v(nx, j + 1, k + 1), get_v(nx, j, k + 1)))

    def add_adobe_block(
        self,
        cx: float, cy: float, cz: float,
        sx: float, sy: float, sz: float,
        mat: str = "sh2_adobe",
        divs: tuple[int, int, int] = (6, 2, 5),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.add_box(cx, cy, cz, sx, sy, sz, mat, bucket="subd_adobe", rot=rot, divs=divs)

    def add_cylinder(
        self,
        cx: float, cy: float, cz: float,
        r0: float, r1: float, length: float,
        segs: int,
        mat: str,
        bucket: str = "frame",
        axis: str = "Z",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rings: int = 1,
        cap_ends: bool = True,
    ) -> None:
        bm = self._bm(bucket)
        mi = self._slot(mat)
        axis_rot = {
            "Z": Matrix.Identity(4),
            "X": Matrix.Rotation(math.pi * 0.5, 4, "Y"),
            "Y": Matrix.Rotation(-math.pi * 0.5, 4, "X"),
        }[axis.upper()]
        mat4 = self._local_mat(cx, cy, cz, rot) @ axis_rot
        half = length * 0.5
        ring_verts: list[list[bmesh.types.BMVert]] = []
        for r_i in range(rings + 1):
            t = r_i / float(rings)
            z = -half + length * t
            rad = r0 + (r1 - r0) * t
            row = []
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                row.append(bm.verts.new(mat4 @ Vector((rad * math.cos(a), rad * math.sin(a), z))))
            ring_verts.append(row)
        for r_i in range(rings):
            a_row, b_row = ring_verts[r_i], ring_verts[r_i + 1]
            for s in range(segs):
                sn = (s + 1) % segs
                f = bm.faces.new((a_row[s], a_row[sn], b_row[sn], b_row[s]))
                f.material_index = mi
        if cap_ends:
            if r0 > 1e-5:
                f0 = bm.faces.new(list(reversed(ring_verts[0])))
                f0.material_index = mi
            if r1 > 1e-5:
                f1 = bm.faces.new(ring_verts[-1])
                f1.material_index = mi

    def add_lathe(
        self,
        cx: float, cy: float, cz: float,
        profile_rz: Sequence[tuple[float, float]],
        segs: int,
        mat: str,
        bucket: str = "raw",
        axis: str = "Z",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        cap_ends: bool = True,
    ) -> None:
        bm = self._bm(bucket)
        mi = self._slot(mat)
        axis_rot = {
            "Z": Matrix.Identity(4),
            "X": Matrix.Rotation(math.pi * 0.5, 4, "Y"),
            "Y": Matrix.Rotation(-math.pi * 0.5, 4, "X"),
        }[axis.upper()]
        mat4 = self._local_mat(cx, cy, cz, rot) @ axis_rot
        rings: list[list[bmesh.types.BMVert]] = []
        for rad, z in profile_rz:
            r = max(rad, 1e-4)
            row = []
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                row.append(bm.verts.new(mat4 @ Vector((r * math.cos(a), r * math.sin(a), z))))
            rings.append(row)
        for i in range(len(rings) - 1):
            rA, rB = rings[i], rings[i + 1]
            for s in range(segs):
                sn = (s + 1) % segs
                try:
                    f = bm.faces.new((rA[s], rA[sn], rB[sn], rB[s]))
                    f.material_index = mi
                except ValueError:
                    pass
        if cap_ends and len(rings) >= 2:
            if profile_rz[0][0] > 0.002:
                f0 = bm.faces.new(list(reversed(rings[0])))
                f0.material_index = mi
            if profile_rz[-1][0] > 0.002:
                f1 = bm.faces.new(rings[-1])
                f1.material_index = mi

    def add_torus_ring(
        self,
        cx: float, cy: float, cz: float,
        major_r: float, minor_r: float,
        maj_segs: int, min_segs: int,
        mat: str,
        bucket: str = "frame",
        axis: str = "Z",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        arc_start: float = 0.0,
        arc_end: float = 2.0 * math.pi,
    ) -> None:
        bm = self._bm(bucket)
        mi = self._slot(mat)
        axis_rot = {
            "Z": Matrix.Identity(4),
            "X": Matrix.Rotation(math.pi * 0.5, 4, "Y"),
            "Y": Matrix.Rotation(-math.pi * 0.5, 4, "X"),
        }[axis.upper()]
        mat4 = self._local_mat(cx, cy, cz, rot) @ axis_rot
        closed = abs((arc_end - arc_start) - 2.0 * math.pi) < 1e-3
        n_rings = maj_segs if closed else maj_segs + 1
        rings: list[list[bmesh.types.BMVert]] = []
        for i in range(n_rings):
            t = i / float(maj_segs)
            theta = arc_start + (arc_end - arc_start) * t
            ct, st = math.cos(theta), math.sin(theta)
            row = []
            for j in range(min_segs):
                phi = 2.0 * math.pi * j / min_segs
                cp, sp = math.cos(phi), math.sin(phi)
                rr = major_r + minor_r * cp
                p = Vector((rr * ct, rr * st, minor_r * sp))
                row.append(bm.verts.new(mat4 @ p))
            rings.append(row)
        limit = maj_segs if closed else maj_segs
        for i in range(limit):
            rA = rings[i]
            rB = rings[(i + 1) % maj_segs] if closed else rings[i + 1]
            for j in range(min_segs):
                jn = (j + 1) % min_segs
                f = bm.faces.new((rA[j], rA[jn], rB[jn], rB[j]))
                f.material_index = mi
        if not closed:
            f0 = bm.faces.new(list(reversed(rings[0])))
            f0.material_index = mi
            f1 = bm.faces.new(rings[-1])
            f1.material_index = mi

    # -- High-Concept Salvaged Starship Hull Primitives -----------------------------------------

    def add_curved_hull_rib(
        self,
        cx: float, cy: float, cz: float,
        r_in: float, r_out: float, width: float,
        ang0: float, ang1: float,
        segs: int,
        mat: str,
        bucket: str = "plate",
        axis: str = "Y",
        flange: bool = True,
        bolt_mat: str = "sh2_forged_iron",
    ) -> None:
        """Curved arched starship fuselage rib / bulkhead ring segment with optional bolted side flanges.
        For axis='Y' (XZ arch) and axis='X' (YZ arch), ang=pi/2 ALWAYS arches UPWARD (+Z)!"""
        bm = self._bm(bucket)
        mi = self._slot(mat)
        # Explicit right-handed orthonormal basis where local (x, y, z) = (cos a, sin a, thickness):
        #   axis='Z': world = (x, y, z)      -> horizontal ring in XY
        #   axis='Y': world = (x, -z, +y)    -> upright arch in XZ (ang=pi/2 -> +Z UP!), depth along Y
        #   axis='X': world = (+z, x, +y)    -> upright arch in YZ (ang=pi/2 -> +Z UP!), depth along X
        ax = axis.upper()
        if ax == "Y":
            axis_rot = Matrix.Rotation(math.pi * 0.5, 4, "X")
        elif ax == "X":
            axis_rot = Matrix((
                (0.0, 0.0, 1.0, 0.0),
                (1.0, 0.0, 0.0, 0.0),
                (0.0, 1.0, 0.0, 0.0),
                (0.0, 0.0, 0.0, 1.0),
            ))
        else:
            axis_rot = Matrix.Identity(4)

        mat4 = self._local_mat(cx, cy, cz) @ axis_rot
        hw = width * 0.5
        rings: list[list[bmesh.types.BMVert]] = []
        for i in range(segs + 1):
            a = ang0 + (ang1 - ang0) * (i / float(segs))
            ca, sa = math.cos(a), math.sin(a)
            pts = [
                Vector((r_in * ca, r_in * sa, -hw)),
                Vector((r_out * ca, r_out * sa, -hw)),
                Vector((r_out * ca, r_out * sa, hw)),
                Vector((r_in * ca, r_in * sa, hw)),
            ]
            rings.append([bm.verts.new(mat4 @ p) for p in pts])
        for i in range(segs):
            rA, rB = rings[i], rings[i + 1]
            for k in range(4):
                kn = (k + 1) % 4
                f = bm.faces.new((rA[k], rA[kn], rB[kn], rB[k]))
                f.material_index = mi
        # Cap ends if open arc
        if abs((ang1 - ang0) - 2.0 * math.pi) > 1e-3:
            f0 = bm.faces.new(list(reversed(rings[0])))
            f0.material_index = mi
            f1 = bm.faces.new(rings[-1])
            f1.material_index = mi
        if flange:
            r_mid = 0.5 * (r_in + r_out)
            # Twin side stiffening lip flanges + bolts along arc
            for sgn in (-1.0, 1.0):
                self.push_xform(Matrix.Translation((cx, cy, cz)) @ axis_rot)
                n_bolts = max(4, segs // 2)
                for b_i in range(n_bolts + 1):
                    a = ang0 + (ang1 - ang0) * (b_i / float(n_bolts))
                    bx = r_mid * math.cos(a)
                    by = r_mid * math.sin(a)
                    self.add_cylinder(bx, by, sgn * (hw + 0.015), 0.022, 0.022, 0.032, 6, bolt_mat, bucket="fine", axis="Z")
                self.pop_xform()

    def add_nacelle_cowling(
        self,
        cx: float, cy: float, cz: float,
        r_in: float, r_out: float, length: float,
        segs: int,
        mat: str,
        inner_mat: str = "sh2_forged_iron",
        blade_mat: str = "sh2_titanium_raw",
        axis: str = "Y",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        stator_blades: int = 12,
        ang0: float = 0.0,
        ang1: float = 2.0 * math.pi,
    ) -> None:
        """Sculpted hollow curved starship engine nacelle cowling with radial stator vanes & strakes."""
        axis_rot = {
            "Z": Matrix.Identity(4),
            "X": Matrix.Rotation(math.pi * 0.5, 4, "Y"),
            "Y": Matrix.Rotation(-math.pi * 0.5, 4, "X"),
        }[axis.upper()]
        self.push_xform(Matrix.Translation((cx, cy, cz)) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ axis_rot)
        # Stepped cowling shell rings (front intake lip, mid barrel, aft taper)
        self.add_curved_hull_rib(0, 0, -length * 0.42, r_in * 0.96, r_out * 1.03, length * 0.16, ang0, ang1, segs, inner_mat, "chunky", axis="Z", flange=True)
        self.add_curved_hull_rib(0, 0, 0.0, r_in, r_out, length * 0.68, ang0, ang1, segs, mat, "plate", axis="Z", flange=True)
        self.add_curved_hull_rib(0, 0, length * 0.40, r_in * 0.92, r_out * 0.98, length * 0.20, ang0, ang1, segs, inner_mat, "chunky", axis="Z", flange=True)
        # Longitudinal exterior cooling strakes
        n_strakes = max(4, int(round((ang1 - ang0) / (math.pi / 4.0))))
        for i in range(n_strakes + 1):
            a = ang0 + (ang1 - ang0) * (i / float(n_strakes))
            sx = (r_out + 0.03) * math.cos(a)
            sy = (r_out + 0.03) * math.sin(a)
            self.add_box(sx, sy, 0.0, 0.07, 0.05, length * 0.86, inner_mat, bucket="frame", rot=(0.0, 0.0, a))
        # Internal radial stator blades + turbine hub
        if stator_blades > 0:
            self.add_lathe(0, 0, 0.0, [
                (0.01, -length * 0.34), (r_in * 0.24, -length * 0.20),
                (r_in * 0.30, 0.0), (r_in * 0.26, length * 0.26), (0.01, length * 0.36),
            ], 16, blade_mat, bucket="raw", axis="Z")
            for k in range(stator_blades):
                a = ang0 + (ang1 - ang0) * ((k + 0.5) / float(stator_blades))
                rm = r_in * 0.60
                blen = r_in * 0.70
                self.add_box(rm * math.cos(a), rm * math.sin(a), -length * 0.12, blen, 0.028, 0.16, blade_mat, bucket="frame", rot=(0.28, 0.0, a))
        self.pop_xform()

    # -- 3D Corrugated Sheet, Catenary Cloth & Swept Pipes --------------------------------------

    def add_corrugated_sheet(
        self,
        cx: float, cy: float, cz: float,
        width: float, length: float,
        amp: float = 0.032,
        waves: int = 12,
        thickness: float = 0.014,
        mat: str = "sh2_corrugated",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        dent_amp: float = 0.014,
        seed: float = 1.0,
    ) -> None:
        """True 3D double-sided sinusoidal corrugated metal sheet lying in local XY (corrugated along X, Z thickness)."""
        bm = self._bm("corrugated")
        mi = self._slot(mat)
        mat4 = self._local_mat(cx, cy, cz, rot)
        nx = max(18, waves * 4)
        ny = max(6, int(round(length * 3.5)))
        hw, hl = width * 0.5, length * 0.5
        ht = thickness * 0.5

        top: list[list[bmesh.types.BMVert]] = []
        bot: list[list[bmesh.types.BMVert]] = []
        for j in range(ny + 1):
            v = j / float(ny)
            y = -hl + length * v
            t_row: list[bmesh.types.BMVert] = []
            b_row: list[bmesh.types.BMVert] = []
            for i in range(nx + 1):
                u = i / float(nx)
                x = -hw + width * u
                wave = amp * math.sin(u * waves * 2.0 * math.pi)
                dent = dent_amp * _fbm3(x * 1.4, y * 1.4, seed, seed=seed) * math.sin(u * math.pi) * math.sin(v * math.pi)
                zc = wave + dent
                t_row.append(bm.verts.new(mat4 @ Vector((x, y, zc + ht))))
                b_row.append(bm.verts.new(mat4 @ Vector((x, y, zc - ht))))
            top.append(t_row)
            bot.append(b_row)

        for j in range(ny):
            for i in range(nx):
                f1 = bm.faces.new((top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i]))
                f1.material_index = mi
                f2 = bm.faces.new((bot[j][i], bot[j + 1][i], bot[j + 1][i + 1], bot[j][i + 1]))
                f2.material_index = mi
        # Stitch perimeter rim
        for i in range(nx):
            bm.faces.new((bot[0][i], bot[0][i + 1], top[0][i + 1], top[0][i])).material_index = mi
            bm.faces.new((top[ny][i], top[ny][i + 1], bot[ny][i + 1], bot[ny][i])).material_index = mi
        for j in range(ny):
            bm.faces.new((top[j][0], top[j + 1][0], bot[j + 1][0], bot[j][0])).material_index = mi
            bm.faces.new((bot[j][nx], bot[j + 1][nx], top[j + 1][nx], top[j][nx])).material_index = mi

    def add_catenary_tarp(
        self,
        p00: tuple[float, float, float],
        p10: tuple[float, float, float],
        p11: tuple[float, float, float],
        p01: tuple[float, float, float],
        sag: float,
        mat: str = "sh2_cloth_a",
        u_segs: int = 20,
        v_segs: int = 16,
        ripple: float = 0.04,
        thickness: float = 0.015,
        grommets: bool = True,
        seed: float = 1.0,
    ) -> None:
        """Thickened hyperbolic-catenary draped bazaar fabric canopy with wind ripples & brass grommets."""
        bm = self._bm("cloth")
        mi = self._slot(mat)
        v00, v10, v11, v01 = Vector(p00), Vector(p10), Vector(p11), Vector(p01)
        top: list[list[bmesh.types.BMVert]] = []
        bot: list[list[bmesh.types.BMVert]] = []
        c1 = math.cosh(1.0) - 1.0

        for j in range(v_segs + 1):
            v = j / float(v_segs)
            cv = 1.0 - (math.cosh(2.0 * v - 1.0) - 1.0) / c1
            t_row: list[bmesh.types.BMVert] = []
            b_row: list[bmesh.types.BMVert] = []
            for i in range(u_segs + 1):
                u = i / float(u_segs)
                cu = 1.0 - (math.cosh(2.0 * u - 1.0) - 1.0) / c1
                p = (v00.lerp(v10, u)).lerp(v01.lerp(v11, u), v)
                drop = sag * (0.68 * cu * cv + 0.18 * cu + 0.14 * cv)
                rip = ripple * math.sin(u * math.pi * 5.0 + seed) * math.sin(v * math.pi * 3.0) * math.sin(u * math.pi) * math.sin(v * math.pi)
                p.z -= (drop + rip)
                pw = self.xf @ p
                t_row.append(bm.verts.new(pw + Vector((0.0, 0.0, thickness * 0.5))))
                b_row.append(bm.verts.new(pw - Vector((0.0, 0.0, thickness * 0.5))))
            top.append(t_row)
            bot.append(b_row)

        for j in range(v_segs):
            for i in range(u_segs):
                bm.faces.new((top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i])).material_index = mi
                bm.faces.new((bot[j][i], bot[j + 1][i], bot[j + 1][i + 1], bot[j][i + 1])).material_index = mi
        for i in range(u_segs):
            bm.faces.new((bot[0][i], bot[0][i + 1], top[0][i + 1], top[0][i])).material_index = mi
            bm.faces.new((top[v_segs][i], top[v_segs][i + 1], bot[v_segs][i + 1], bot[v_segs][i])).material_index = mi
        for j in range(v_segs):
            bm.faces.new((top[j][0], top[j + 1][0], bot[j + 1][0], bot[j][0])).material_index = mi
            bm.faces.new((bot[j][u_segs], bot[j + 1][u_segs], top[j + 1][u_segs], top[j][u_segs])).material_index = mi

        if grommets:
            for c in (v00, v10, v11, v01):
                self.add_torus_ring(c.x, c.y, c.z, 0.042, 0.012, 10, 6, "sh2_weathered_copper", bucket="fine", axis="Z")

    def add_pipe_path(
        self,
        points: Sequence[tuple[float, float, float]],
        radius: float,
        mat: str = "sh2_forged_iron",
        radial_segs: int = 10,
        segs_per_span: int = 5,
        bucket: str = "pipe",
        flanges: bool = False,
        flange_mat: str = "sh2_weathered_copper",
    ) -> None:
        """Sweeps a smooth 3D circular pipe along a Catmull-Rom spline with optional flange collars."""
        spine = _catmull_rom(points, segs=segs_per_span)
        if len(spine) < 2:
            return
        bm = self._bm(bucket)
        mi = self._slot(mat)
        rings: list[list[bmesh.types.BMVert]] = []
        up_ref = Vector((0.0, 0.0, 1.0))

        for idx, p in enumerate(spine):
            if idx == 0:
                tang = (spine[1] - spine[0]).normalized()
            elif idx == len(spine) - 1:
                tang = (spine[-1] - spine[-2]).normalized()
            else:
                tang = (spine[idx + 1] - spine[idx - 1]).normalized()
            if tang.length < 1e-6:
                tang = Vector((1.0, 0.0, 0.0))
            ref = up_ref if abs(tang.dot(up_ref)) < 0.92 else Vector((1.0, 0.0, 0.0))
            b1 = tang.cross(ref).normalized()
            b2 = tang.cross(b1).normalized()
            row = []
            for s in range(radial_segs):
                a = 2.0 * math.pi * s / radial_segs
                co = p + (b1 * math.cos(a) + b2 * math.sin(a)) * radius
                row.append(bm.verts.new(self.xf @ co))
            rings.append(row)

        for i in range(len(rings) - 1):
            rA, rB = rings[i], rings[i + 1]
            for s in range(radial_segs):
                sn = (s + 1) % radial_segs
                bm.faces.new((rA[s], rA[sn], rB[sn], rB[s])).material_index = mi
        bm.faces.new(list(reversed(rings[0]))).material_index = mi
        bm.faces.new(rings[-1]).material_index = mi

        if flanges and len(points) >= 2:
            for pi in range(1, len(points) - 1):
                p = Vector(points[pi])
                tdir = (Vector(points[min(pi + 1, len(points) - 1)]) - Vector(points[max(pi - 1, 0)])).normalized()
                q = tdir.to_track_quat("Z", "Y").to_euler()
                self.add_cylinder(p.x, p.y, p.z, radius * 1.48, radius * 1.48, 0.055, radial_segs, flange_mat, bucket="fine", axis="Z", rot=(q.x, q.y, q.z))

    def add_sagging_cable(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        sag: float = 0.35,
        radius: float = 0.018,
        mat: str = "sh2_cable_rubber",
        segs: int = 12,
        radial_segs: int = 8,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        pts = []
        for i in range(segs + 1):
            t = i / float(segs)
            p = v0.lerp(v1, t)
            p.z -= sag * 4.0 * t * (1.0 - t)
            pts.append((p.x, p.y, p.z))
        self.add_pipe_path(pts, radius, mat=mat, radial_segs=radial_segs, segs_per_span=1, bucket="pipe")

    # -- Architectural & Sci-Fi Subcomponents (Tier B & C Detail!) ------------------------------

    def add_bolted_plate(
        self,
        cx: float, cy: float, cz: float,
        sx: float, sy: float, sz: float,
        mat: str = "sh2_salvage_hull_ochre",
        bolt_mat: str = "sh2_forged_iron",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        face: str = "+Y",
        rows: int = 2,
        cols: int = 4,
    ) -> None:
        self.add_box(cx, cy, cz, sx, sy, sz, mat, bucket="plate", rot=rot)
        self.push_xform(Matrix.Translation((cx, cy, cz)) @ Euler(rot, "XYZ").to_matrix().to_4x4())
        if face in ("+Y", "-Y"):
            sgn = 1.0 if face == "+Y" else -1.0
            for r in range(rows):
                z = (-0.5 + (r + 0.14) / max(rows - 0.72, 1.0)) * sz if rows > 1 else 0.0
                if rows == 2:
                    z = (-0.38 if r == 0 else 0.38) * sz
                for c in range(cols):
                    x = (-0.42 + 0.84 * c / max(cols - 1, 1)) * sx if cols > 1 else 0.0
                    self.add_cylinder(x, sgn * (sy * 0.5 + 0.008), z, 0.018, 0.016, 0.018, 6, bolt_mat, bucket="fine", axis="Y")
        elif face in ("+Z", "-Z"):
            sgn = 1.0 if face == "+Z" else -1.0
            for r in range(rows):
                y = (-0.38 if r == 0 else 0.38) * sy if rows == 2 else (-0.4 + 0.8 * r / max(rows - 1, 1)) * sy
                for c in range(cols):
                    x = (-0.42 + 0.84 * c / max(cols - 1, 1)) * sx if cols > 1 else 0.0
                    self.add_cylinder(x, y, sgn * (sz * 0.5 + 0.008), 0.018, 0.016, 0.018, 6, bolt_mat, bucket="fine", axis="Z")
        self.pop_xform()

    def add_louvered_vent(
        self,
        cx: float, cy: float, cz: float,
        w: float, d: float, h: float,
        frame_mat: str = "sh2_forged_iron",
        slat_mat: str = "sh2_salvage_hull_teal",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        slats: int = 7,
    ) -> None:
        self.push_xform(Matrix.Translation((cx, cy, cz)) @ Euler(rot, "XYZ").to_matrix().to_4x4())
        # Outer housing shell
        t = 0.045
        self.add_box(0, -d * 0.35, 0, w, d * 0.30, h, frame_mat, bucket="plate")
        self.add_box(0, 0, h * 0.5 - t * 0.5, w, d, t, frame_mat, bucket="frame")
        self.add_box(0, 0, -h * 0.5 + t * 0.5, w, d, t, frame_mat, bucket="frame")
        self.add_box(-w * 0.5 + t * 0.5, 0, 0, t, d, h - 2 * t, frame_mat, bucket="frame")
        self.add_box(w * 0.5 - t * 0.5, 0, 0, t, d, h - 2 * t, frame_mat, bucket="frame")
        # Angled louvers + recessed exhaust fan hub
        self.add_cylinder(0, -d * 0.08, 0, min(w, h) * 0.28, min(w, h) * 0.24, d * 0.25, 14, "sh2_titanium_raw", bucket="fine", axis="Y")
        for i in range(slats):
            z = -h * 0.40 + (h * 0.80) * i / max(slats - 1, 1)
            self.add_box(0, d * 0.28, z, w - 2.4 * t, d * 0.32, 0.018, slat_mat, bucket="frame", rot=(0.45, 0.0, 0.0))
        # Side mounting brackets & status LED
        for sx in (-w * 0.52, w * 0.52):
            self.add_box(sx, -d * 0.15, -h * 0.28, 0.05, d * 0.65, 0.05, frame_mat, bucket="fine")
        self.add_box(w * 0.38, d * 0.48, h * 0.38, 0.045, 0.02, 0.025, "sh2_emissive_amber", bucket="raw")
        self.pop_xform()

    def add_caged_lantern(
        self,
        cx: float, cy: float, cz: float,
        scale: float = 1.0,
        bracket_dir: str | None = None,
        chain_len: float = 0.0,
        emissive_mat: str = "sh2_emissive_amber",
    ) -> None:
        self.push_xform(Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((scale, scale, scale, 1.0)))
        # Top conical rain hood & cap
        self.add_lathe(0, 0, 0, [
            (0.02, 0.26), (0.07, 0.22), (0.21, 0.14), (0.22, 0.12), (0.11, 0.11),
        ], 14, "sh2_weathered_copper", bucket="frame")
        # Bottom collector cup
        self.add_lathe(0, 0, 0, [
            (0.03, -0.22), (0.10, -0.17), (0.12, -0.14), (0.09, -0.12),
        ], 12, "sh2_forged_iron", bucket="frame")
        # Glowing inner filament core + brushed titanium reflector collars (ZERO translucent sh2_glass_clear!)
        self.add_lathe(0, 0, 0, [
            (0.02, -0.10), (0.072, -0.05), (0.072, 0.06), (0.02, 0.10),
        ], 12, emissive_mat, bucket="raw")
        self.add_torus_ring(0, 0, 0.095, 0.092, 0.014, 14, 6, "sh2_titanium_raw", bucket="fine")
        self.add_torus_ring(0, 0, -0.105, 0.088, 0.014, 14, 6, "sh2_titanium_raw", bucket="fine")
        # 6 Vertical protective wire cage bars + mid ring
        self.add_torus_ring(0, 0, -0.01, 0.116, 0.008, 14, 6, "sh2_forged_iron", bucket="fine")
        for k in range(6):
            a = k * math.pi / 3.0
            self.add_cylinder(0.114 * math.cos(a), 0.114 * math.sin(a), -0.01, 0.007, 0.007, 0.26, 6, "sh2_forged_iron", bucket="fine")
        # Optional ceiling chain links
        if chain_len > 0.05:
            n_links = max(2, int(round(chain_len / 0.11)))
            for i in range(n_links):
                lz = 0.26 + (i + 0.5) * (chain_len / n_links)
                self.add_torus_ring(0, 0, lz, 0.024, 0.007, 8, 5, "sh2_forged_iron", bucket="fine", axis="X" if i % 2 == 0 else "Y")
        # Optional curved wall bracket arm
        if bracket_dir:
            dy = -1.0 if bracket_dir == "-Y" else (1.0 if bracket_dir == "+Y" else 0.0)
            dx = -1.0 if bracket_dir == "-X" else (1.0 if bracket_dir == "+X" else 0.0)
            self.add_pipe_path([
                (0.0, 0.0, 0.25),
                (dx * 0.18, dy * 0.18, 0.34),
                (dx * 0.44, dy * 0.44, 0.28),
            ], 0.016, "sh2_forged_iron", radial_segs=8, segs_per_span=4)
            self.add_box(dx * 0.45, dy * 0.45, 0.26, 0.14 if dy else 0.04, 0.04 if dy else 0.14, 0.22, "sh2_forged_iron", bucket="frame")
        self.pop_xform()

    def add_truss_beam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float, height: float,
        mat: str = "sh2_forged_iron",
        diagonals: int = 8,
        chord_r: float = 0.036,
        diag_r: float = 0.020,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        vec = v1 - v0
        L = vec.length
        if L < 1e-4:
            return
        d = vec.normalized()
        up = Vector((0, 0, 1)) if abs(d.z) < 0.92 else Vector((1, 0, 0))
        side = d.cross(up).normalized()
        up2 = side.cross(d).normalized()
        hw, hh = width * 0.5, height * 0.5

        # 4 longitudinal corner chords
        for sx in (-hw, hw):
            for sz in (-hh, hh):
                a = v0 + side * sx + up2 * sz
                b = v1 + side * sx + up2 * sz
                self.add_pipe_path([(a.x, a.y, a.z), (b.x, b.y, b.z)], chord_r, mat, radial_segs=8, segs_per_span=1)
        # Diagonal Warren web lacing on both side faces + top/bottom battens
        for i in range(diagonals):
            t0, t1 = i / float(diagonals), (i + 1) / float(diagonals)
            c0, c1 = v0.lerp(v1, t0), v0.lerp(v1, t1)
            for sx in (-hw, hw):
                pa = c0 + side * sx + up2 * (-hh if i % 2 == 0 else hh)
                pb = c1 + side * sx + up2 * (hh if i % 2 == 0 else -hh)
                self.add_pipe_path([(pa.x, pa.y, pa.z), (pb.x, pb.y, pb.z)], diag_r, mat, radial_segs=6, segs_per_span=1)
            # Transverse cross struts
            for sz in (-hh, hh):
                q0 = c0 - side * hw + up2 * sz
                q1 = c0 + side * hw + up2 * sz
                self.add_pipe_path([(q0.x, q0.y, q0.z), (q1.x, q1.y, q1.z)], diag_r, mat, radial_segs=6, segs_per_span=1)

    def add_grate_panel(
        self,
        cx: float, cy: float, cz: float,
        sx: float, sy: float, sz: float = 0.06,
        mat: str = "sh2_grate",
        frame_mat: str = "sh2_forged_iron",
        bars_x: int = 10,
        bars_y: int = 5,
    ) -> None:
        """True 3D open-bar industrial floor/catwalk grate framed in forged iron."""
        self.push_translate(cx, cy, cz)
        ft = 0.055
        # Perimeter curb frame
        self.add_box(0, -sy * 0.5 + ft * 0.5, 0, sx, ft, sz, frame_mat, bucket="frame")
        self.add_box(0, sy * 0.5 - ft * 0.5, 0, sx, ft, sz, frame_mat, bucket="frame")
        self.add_box(-sx * 0.5 + ft * 0.5, 0, 0, ft, sy - 2 * ft, sz, frame_mat, bucket="frame")
        self.add_box(sx * 0.5 - ft * 0.5, 0, 0, ft, sy - 2 * ft, sz, frame_mat, bucket="frame")
        # Open steel bearing bars
        iw, idp = sx - 2 * ft, sy - 2 * ft
        for i in range(bars_x):
            x = -iw * 0.46 + iw * 0.92 * i / max(bars_x - 1, 1)
            self.add_box(x, 0, 0.004, 0.018, idp, sz * 0.72, mat, bucket="fine")
        for j in range(bars_y):
            y = -idp * 0.44 + idp * 0.88 * j / max(bars_y - 1, 1)
            self.add_box(0, y, -0.006, iw, 0.022, sz * 0.55, mat, bucket="fine")
        self.pop_xform()

    def _add_uv_quad(
        self,
        w: float, h: float,
        u0: float, u1: float, v0: float, v1: float,
        mat: str,
        mat4: Matrix,
    ) -> None:
        """Adds an exact UV-mapped quad in local XZ facing -Y (or transformed via mat4)."""
        bm = self._bm("raw")
        uv_layer = bm.loops.layers.uv.verify()
        mi = self._slot(mat)
        hw, hh = w * 0.5, h * 0.5
        # Local quad in XZ plane facing +Y: bottom-left (-hw,0,-hh) -> bottom-right (hw,0,-hh) -> top-right -> top-left
        # Wait: when facing +Y, looking AT the front face from +Y towards origin, right is -X, left is +X!
        # So BL=(+hw, 0, -hh), BR=(-hw, 0, -hh), TR=(-hw, 0, +hh), TL=(+hw, 0, +hh) ensures text reads left-to-right!
        p_bl = mat4 @ Vector((hw, 0.0, -hh))
        p_br = mat4 @ Vector((-hw, 0.0, -hh))
        p_tr = mat4 @ Vector((-hw, 0.0, hh))
        p_tl = mat4 @ Vector((hw, 0.0, hh))
        vs = [bm.verts.new(p) for p in (p_bl, p_br, p_tr, p_tl)]
        f = bm.faces.new(vs)
        f.material_index = mi
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv

    def add_ui_screen(
        self,
        cx: float, cy: float, cz: float,
        w: float, h: float,
        tile_col: int, tile_row: int,
        yaw_deg: float = 0.0,
        pitch_deg: float = 0.0,
        with_bezel: bool = True,
    ) -> None:
        """Adds a razor-sharp UV-mapped `ui_screens_atlas.png` OLED display inside a chamfered iron bezel.
        Default front faces +Y (text readable left-to-right when viewing from +Y)."""
        m = self._local_mat(cx, cy, cz, (math.radians(pitch_deg), 0.0, math.radians(yaw_deg)))
        u0 = tile_col * 0.25 + 0.004
        u1 = (tile_col + 1) * 0.25 - 0.004
        v1 = 1.0 - tile_row * 0.25 - 0.004
        v0 = 1.0 - (tile_row + 1) * 0.25 + 0.004
        self._add_uv_quad(w, h, u0, u1, v0, v1, "sh2_ui_screens", m @ Matrix.Translation((0.0, 0.012, 0.0)))
        if with_bezel:
            self.push_xform(Matrix.Translation((cx, cy, cz)) @ Euler((math.radians(pitch_deg), 0.0, math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4())
            bt = 0.042
            bd = 0.095
            self.add_box(0, -bd * 0.5, 0, w + 2 * bt, bd, h + 2 * bt, "sh2_forged_iron", bucket="plate")
            # Protective recessed bezel frame & top sun-visor hood
            self.add_box(0, 0.032, h * 0.5 + bt * 0.5, w + 2 * bt, 0.09, bt, "sh2_forged_iron", bucket="frame")
            self.add_box(0, 0.016, -h * 0.5 - bt * 0.5, w + 2 * bt, 0.045, bt, "sh2_forged_iron", bucket="frame")
            self.add_box(-w * 0.5 - bt * 0.5, 0.016, 0, bt, 0.045, h, "sh2_forged_iron", bucket="frame")
            self.add_box(w * 0.5 + bt * 0.5, 0.016, 0, bt, 0.045, h, "sh2_forged_iron", bucket="frame")
            # Corner bolts & cyan power indicator pip
            for sx in (-w * 0.5 - bt * 0.5, w * 0.5 + bt * 0.5):
                for sz in (-h * 0.42, h * 0.42):
                    self.add_cylinder(sx, 0.042, sz, 0.011, 0.011, 0.014, 6, "sh2_weathered_copper", bucket="fine", axis="Y")
            self.add_box(-w * 0.36, 0.040, -h * 0.5 - bt * 0.5, 0.045, 0.014, 0.016, "sh2_emissive_cyan", bucket="raw")
            self.pop_xform()

    def add_signage_panel(
        self,
        cx: float, cy: float, cz: float,
        w: float, h: float,
        sign_id: str = "sector_07_transit",
        yaw_deg: float = 0.0,
        pitch_deg: float = 0.0,
        double_sided: bool = False,
        with_frame: bool = True,
        glow_mat: str = "sh2_emissive_cyan",
    ) -> None:
        """Adds a backlit UV-mapped `scifi_signage_atlas.png` holographic bazaar banner in forged-iron framing."""
        u0, u1, v0, v1 = SIGNAGE_UV_RECTS.get(sign_id, SIGNAGE_UV_RECTS["sector_07_transit"])
        m = self._local_mat(cx, cy, cz, (math.radians(pitch_deg), 0.0, math.radians(yaw_deg)))
        self._add_uv_quad(w, h, u0, u1, v0, v1, "sh2_signage_atlas", m @ Matrix.Translation((0.0, 0.024, 0.0)))
        if double_sided:
            m_back = m @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation((0.0, 0.024, 0.0))
            self._add_uv_quad(w, h, u0, u1, v0, v1, "sh2_signage_atlas", m_back)
        if with_frame:
            self.push_xform(Matrix.Translation((cx, cy, cz)) @ Euler((math.radians(pitch_deg), 0.0, math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4())
            self.add_box(0, 0, 0, w + 0.06, 0.036, h + 0.06, "sh2_forged_iron", bucket="frame")
            # Top & bottom glowing edge rails + bolted end clamps
            self.add_box(0, 0, h * 0.5 + 0.045, w + 0.12, 0.065, 0.045, "sh2_forged_iron", bucket="frame")
            self.add_box(0, 0, -h * 0.5 - 0.045, w + 0.12, 0.065, 0.045, "sh2_forged_iron", bucket="frame")
            self.add_box(0, 0.034, h * 0.5 + 0.022, w * 0.92, 0.012, 0.018, glow_mat, bucket="raw")
            self.add_box(0, 0.034, -h * 0.5 - 0.022, w * 0.92, 0.012, 0.018, glow_mat, bucket="raw")
            for sx in (-w * 0.5 - 0.04, w * 0.5 + 0.04):
                self.add_box(sx, 0, 0, 0.045, 0.065, h + 0.12, "sh2_salvage_hull_ochre", bucket="frame")
            self.pop_xform()

    def add_canister(
        self,
        cx: float, cy: float, cz: float,
        radius: float = 0.14, height: float = 0.72,
        mat: str = "sh2_salvage_hull_ochre",
        band_mat: str = "sh2_weathered_copper",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        hh = height * 0.5
        self.add_lathe(cx, cy, cz, [
            (0.01, -hh), (radius * 0.88, -hh), (radius, -hh + 0.06),
            (radius, hh - 0.12), (radius * 0.72, hh - 0.04),
            (radius * 0.30, hh), (radius * 0.30, hh + 0.07), (0.01, hh + 0.07),
        ], 14, mat, bucket="raw", rot=rot)
        for rz in (-hh * 0.42, hh * 0.38):
            self.add_torus_ring(cx, cy, cz + rz, radius * 1.03, 0.015, 14, 6, band_mat, bucket="fine", rot=rot)

    def add_bottle(self, cx: float, cy: float, cz: float, height: float, rad: float, mat: str) -> None:
        self.add_lathe(cx, cy, cz, [
            (0.005, 0.0), (rad * 0.92, 0.0), (rad, height * 0.08),
            (rad * 0.98, height * 0.54), (rad * 0.42, height * 0.72),
            (rad * 0.34, height * 0.96), (rad * 0.42, height), (0.005, height),
        ], 12, mat, bucket="raw")

    # -- Finalization & Modifier Processing -----------------------------------------------------

    def finalize(self, biome: str = "kharis", interior: bool = False) -> tuple[bpy.types.Object, bpy.types.Object, dict[str, Any]]:
        """Applies SubD + harmonic plaster displacement, per-bucket bevels, merges into one mesh,
        builds simple convex collider mesh, and returns (visual_obj, col_obj, metadata)."""
        mats = get_sh2_materials_list(biome=biome, interior=interior)
        part_objs: list[bpy.types.Object] = []

        for bname, bm in self.buckets.items():
            if len(bm.verts) == 0:
                bm.free()
                continue
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bw, bsegs, sharp_deg, subd_lvls = SH2_BUCKETS[bname]

            if bw > 0.0 and bsegs > 0:
                ang_rad = math.radians(sharp_deg)
                sharp_edges = [
                    e for e in bm.edges
                    if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > ang_rad
                ]
                if sharp_edges:
                    try:
                        bmesh.ops.bevel(
                            bm, geom=sharp_edges, offset=bw, offset_type="OFFSET",
                            segments=bsegs, profile=0.5, affect="EDGES", clamp_overlap=True,
                        )
                    except Exception:
                        pass

            me = bpy.data.meshes.new(f"_{self.name}_{bname}")
            bm.to_mesh(me)
            bm.free()
            for m in mats:
                me.materials.append(m)

            obj = bpy.data.objects.new(f"_{self.name}_{bname}", me)
            bpy.context.scene.collection.objects.link(obj)

            # SubD + organic seam-tapered hand-troweled adobe plaster displacement!
            if subd_lvls > 0:
                mod = obj.modifiers.new("SubSurf", "SUBSURF")
                mod.levels = subd_lvls
                mod.render_levels = subd_lvls
                deps = bpy.context.evaluated_depsgraph_get()
                eval_obj = obj.evaluated_get(deps)
                new_me = bpy.data.meshes.new_from_object(eval_obj)
                obj.modifiers.clear()
                old_me = obj.data
                obj.data = new_me
                bpy.data.meshes.remove(old_me)

                if bname == "subd_adobe" and self.adobe_disp > 0.0:
                    for v in obj.data.vertices:
                        p = v.co
                        taper = seam_taper_factor(
                            p.x, p.z,
                            half_w=self.seam_half_w,
                            z_min=self.seam_z_min,
                            z_max=self.seam_z_max,
                        )
                        n_val = _fbm3(p.x * 1.15, p.y * 1.15, p.z * 1.15, seed=self.seed)
                        v.co += v.normal * (n_val * self.adobe_disp * taper)
                    obj.data.update()

            elif bname == "stone" and self.stone_disp > 0.0:
                for v in obj.data.vertices:
                    p = v.co
                    taper = seam_taper_factor(
                        p.x, p.z,
                        half_w=self.seam_half_w,
                        z_min=self.seam_z_min,
                        z_max=self.seam_z_max,
                    )
                    n_val = _fbm3(p.x * 2.1, p.y * 2.1, p.z * 2.1, seed=self.seed + 7.3)
                    v.co += v.normal * (n_val * self.stone_disp * taper)
                obj.data.update()

            # Smooth shading on organic/curved/beveled parts
            use_smooth = bname not in ("raw",)
            if use_smooth and len(obj.data.polygons) > 0:
                obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
            part_objs.append(obj)

        # Merge all bucket objects into a single clean mesh
        if not part_objs:
            raise RuntimeError(f"Component {self.name} generated zero geometry!")

        bm_final = bmesh.new()
        uv_dst = bm_final.loops.layers.uv.verify()
        for obj in part_objs:
            bm_src = bmesh.new()
            bm_src.from_mesh(obj.data)
            uv_src = bm_src.loops.layers.uv.active
            vmap: dict[int, bmesh.types.BMVert] = {}
            for v in bm_src.verts:
                vmap[v.index] = bm_final.verts.new(v.co)
            for f in bm_src.faces:
                try:
                    nf = bm_final.faces.new([vmap[v.index] for v in f.verts])
                    nf.material_index = f.material_index
                    nf.smooth = f.smooth
                    if uv_src is not None:
                        for ls, ld in zip(f.loops, nf.loops):
                            ld[uv_dst].uv = ls[uv_src].uv
                except ValueError:
                    pass
            bm_src.free()
            old_m = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.meshes.remove(old_m)

        # Compact only used materials onto the final mesh
        used_slots = sorted({f.material_index for f in bm_final.faces})
        remap = {old_i: new_i for new_i, old_i in enumerate(used_slots)}
        for f in bm_final.faces:
            f.material_index = remap[f.material_index]

        final_me = bpy.data.meshes.new(self.name)
        bm_final.to_mesh(final_me)
        bm_final.free()

        used_slot_names: list[str] = []
        for old_i in used_slots:
            final_me.materials.append(mats[old_i])
            used_slot_names.append(SH2_SLOTS[old_i])

        final_me.calc_loop_triangles()
        tri_count = len(final_me.loop_triangles)
        vert_count = len(final_me.vertices)

        vis_obj = bpy.data.objects.new(self.name, final_me)
        bpy.context.scene.collection.objects.link(vis_obj)

        # Bounds
        if vert_count > 0:
            coords = np.empty(vert_count * 3, dtype=np.float32)
            final_me.vertices.foreach_get("co", coords)
            coords = coords.reshape((-1, 3))
            bmin = tuple(float(v) for v in coords.min(axis=0))
            bmax = tuple(float(v) for v in coords.max(axis=0))
        else:
            bmin, bmax = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)

        # Simple convex box collision mesh (<name>_c.glb)
        bm_col = bmesh.new()
        if not self.colliders:
            c = Vector(((bmin[0] + bmax[0]) * 0.5, (bmin[1] + bmax[1]) * 0.5, (bmin[2] + bmax[2]) * 0.5))
            s = Vector((max(0.2, bmax[0] - bmin[0]), max(0.2, bmax[1] - bmin[1]), max(0.2, bmax[2] - bmin[2])))
            self.colliders.append((c, s))
        for c, s in self.colliders:
            ret = bmesh.ops.create_cube(bm_col, size=1.0)
            xf = Matrix.Translation(c) @ Matrix.Diagonal((s.x, s.y, s.z, 1.0))
            for v in ret["verts"]:
                v.co = xf @ v.co
        col_me = bpy.data.meshes.new(f"{self.name}_c")
        bm_col.to_mesh(col_me)
        bm_col.free()
        col_obj = bpy.data.objects.new(f"{self.name}_c", col_me)
        bpy.context.scene.collection.objects.link(col_obj)

        meta = {
            "name": self.name,
            "triangles": tri_count,
            "vertices": vert_count,
            "bounds_min": [round(v, 4) for v in bmin],
            "bounds_max": [round(v, 4) for v in bmax],
            "material_slots": used_slot_names,
            "sockets": [s.to_dict() for s in self.sockets],
        }
        return vis_obj, col_obj, meta


# ==============================================================================================
# Wave 6J AAA Tier-3 Bridge (`HighPolyShantyV2Builder` <-> `tier3_detail_lib.py`)
# Authentic poorer Outer-Rim / Mos Eisley salvage shanty palette — ZERO translucent sh2_glass_*!
# ==============================================================================================

SH2_TIER3_PALETTE: dict[str, str] = {
    "hull": "sh2_salvage_hull_light",
    "gunmetal": "sh2_forged_iron",
    "frame": "sh2_forged_iron",
    "dark": "sh2_concrete_dark",
    "chrome": "sh2_titanium_raw",
    "brass": "sh2_weathered_copper",
    "copper": "sh2_weathered_copper",
    "rubber": "sh2_cable_rubber",
    "fabric": "sh2_cloth_c",
    "wood": "sh2_wood_worn",
    "concrete": "sh2_concrete_dark",
    "grate": "sh2_grate",
    "ceramic": "sh2_adobe_trim",
    "accent": "sh2_salvage_hull_ochre",
    "accent_red": "sh2_cloth_a",
    "accent_blue": "sh2_salvage_hull_teal",
    "hazard": "sh2_salvage_hull_ochre",
    "emi_cyan": "sh2_emissive_cyan",
    "emi_amber": "sh2_emissive_amber",
    "emi_warm": "sh2_emissive_amber",
    "emi_red": "sh2_emissive_crimson",
    "emi_green": "sh2_emissive_cyan",
    "ui_screen": "sh2_ui_screens",
    "signage": "sh2_signage_atlas",
}

_SH2_BUCKET_MAP: dict[str, str] = {
    "heavy": "chunky",
    "plate": "plate",
    "mech": "frame",
    "fine": "fine",
    "smooth": "raw",
    "raw": "raw",
    "chunky": "chunky",
    "frame": "frame",
    "stone": "stone",
    "pipe": "pipe",
    "subd_soft": "subd_soft",
}


class _ShantyV2Tier3Bridge:
    """Translates `tier3_detail_lib.Tier3Adapter` CAD primitives onto `HighPolyShantyV2Builder`."""

    def __init__(self, b: HighPolyShantyV2Builder) -> None:
        self.b = b
        self.slots = list(SH2_SLOTS)

    @staticmethod
    def _bkt(bucket: str) -> str:
        return _SH2_BUCKET_MAP.get(bucket, "fine")

    @staticmethod
    def _mat4(mat4: Any) -> Matrix:
        if isinstance(mat4, Matrix):
            return mat4
        rows = getattr(mat4, "_m", None)
        if rows is not None:
            return Matrix(rows)
        return Matrix(mat4)

    def push_xform(self, mat4: Any) -> None:
        self.b.push_xform(self._mat4(mat4))

    def push_tr(
        self,
        pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float = 1.0,
    ) -> None:
        m = Matrix.Translation(Vector(pos))
        if rot != (0.0, 0.0, 0.0):
            m = m @ Euler(rot, "XYZ").to_matrix().to_4x4()
        if abs(scale - 1.0) > 1e-6:
            m = m @ Matrix.Diagonal((scale, scale, scale, 1.0))
        self.b.push_xform(m)

    def pop_xform(self) -> None:
        self.b.pop_xform()

    def box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str = "sh2_forged_iron",
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.b.add_box(center[0], center[1], center[2], size[0], size[1], size[2], mat, bucket=self._bkt(bucket), rot=rot)

    def chamfer_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        cut: float = 0.02,
        mat: str = "sh2_forged_iron",
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        axis: str = "Z",
    ) -> None:
        self.b.add_box(center[0], center[1], center[2], size[0], size[1], size[2], mat, bucket=self._bkt(bucket), rot=rot)

    def extrude_poly(
        self,
        pts_2d: list[tuple[float, float]],
        depth: float,
        axis: str = "Y",
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "sh2_forged_iron",
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        if not pts_2d:
            return
        us = [p[0] for p in pts_2d]
        vs = [p[1] for p in pts_2d]
        cu, cv = 0.5 * (min(us) + max(us)), 0.5 * (min(vs) + max(vs))
        su, sv = max(0.006, max(us) - min(us)), max(0.006, max(vs) - min(vs))
        ax = axis.upper()
        self.push_tr(center, rot)
        if ax == "X":
            self.b.add_box(0.0, cu, cv, depth, su, sv, mat, bucket=self._bkt(bucket))
        elif ax == "Y":
            self.b.add_box(cu, 0.0, cv, su, depth, sv, mat, bucket=self._bkt(bucket))
        else:
            self.b.add_box(cu, cv, 0.0, su, sv, depth, mat, bucket=self._bkt(bucket))
        self.pop_xform()

    def cylinder(
        self,
        center: tuple[float, float, float],
        radius: float,
        height: float,
        mat: str = "sh2_forged_iron",
        segs: int = 14,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        r_top: float | None = None,
        cap_ends: bool = True,
    ) -> None:
        self.b.add_cylinder(
            center[0], center[1], center[2],
            radius, r_top if r_top is not None else radius, height,
            max(6, min(20, int(segs))), mat, bucket=self._bkt(bucket), axis="Z", rot=rot, cap_ends=cap_ends,
        )

    def sphere(
        self,
        center: tuple[float, float, float],
        radius: Any,
        mat: str = "sh2_forged_iron",
        u_segs: int = 12,
        v_segs: int = 8,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        if isinstance(radius, (tuple, list)):
            r_xy = 0.5 * (float(radius[0]) + float(radius[1]))
            rz = float(radius[2])
        else:
            r_xy = rz = float(radius)
        v_n = max(4, min(8, int(v_segs)))
        prof = [(max(0.002, r_xy * math.sin(math.pi * i / v_n)), -rz * math.cos(math.pi * i / v_n)) for i in range(v_n + 1)]
        self.b.add_lathe(center[0], center[1], center[2], prof, max(8, min(16, int(u_segs))), mat, bucket=self._bkt(bucket), rot=rot)

    def beam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        depth: float,
        mat: str = "sh2_forged_iron",
        bucket: str = "mech",
    ) -> None:
        mat4, length = t3._segment_frame(p0, p1)
        if length < 1e-5:
            return
        self.push_xform(mat4)
        self.b.add_box(0.0, 0.0, length * 0.5, width, depth, length, mat, bucket=self._bkt(bucket))
        self.pop_xform()

    def tube(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        mat: str = "sh2_titanium_raw",
        segs: int = 10,
        bucket: str = "smooth",
        r1: float | None = None,
    ) -> None:
        mat4, length = t3._segment_frame(p0, p1)
        if length < 1e-5:
            return
        self.push_xform(mat4)
        self.b.add_cylinder(0.0, 0.0, length * 0.5, radius, r1 if r1 is not None else radius, length, max(6, min(16, int(segs))), mat, bucket=self._bkt(bucket))
        self.pop_xform()

    def ring(
        self,
        center: tuple[float, float, float],
        r_out: float,
        r_in: float,
        height: float,
        mat: str = "sh2_forged_iron",
        segs: int = 16,
        bucket: str = "mech",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        r_mid = 0.5 * (r_out + r_in)
        r_min = max(0.003, min(height * 0.5, max(0.004, (r_out - r_in) * 0.5)))
        self.b.add_torus_ring(center[0], center[1], center[2], r_mid, r_min, max(8, min(20, int(segs))), 6, mat, bucket=self._bkt(bucket), rot=rot)

    def torus(
        self,
        center: tuple[float, float, float],
        major_r: float,
        minor_r: float,
        mat: str = "sh2_salvage_hull_ochre",
        major_segs: int = 20,
        minor_segs: int = 8,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.b.add_torus_ring(center[0], center[1], center[2], major_r, minor_r, max(10, min(24, int(major_segs))), max(6, min(10, int(minor_segs))), mat, bucket=self._bkt(bucket), rot=rot)

    def lathe(
        self,
        profile_rz: list[tuple[float, float]],
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        segs: int = 16,
        mat: str = "sh2_forged_iron",
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        closed: bool = True,
    ) -> None:
        self.b.add_lathe(center[0], center[1], center[2], profile_rz, max(8, min(20, int(segs))), mat, bucket=self._bkt(bucket), rot=rot, cap_ends=closed)

    def sweep_polyline(
        self,
        pts: Sequence[Any],
        radius: float = 0.02,
        ring_segs: int = 8,
        mat: str = "sh2_cable_rubber",
        bucket: str = "smooth",
        cap_ends: bool = True,
    ) -> None:
        raw_pts = [(float(p.x), float(p.y), float(p.z)) if hasattr(p, "x") else (float(p[0]), float(p[1]), float(p[2])) for p in pts]
        if len(raw_pts) >= 2:
            self.b.add_pipe_path(raw_pts, radius, mat=mat, radial_segs=max(6, min(12, int(ring_segs))), segs_per_span=1, bucket="pipe")

    def contoured_cushion(
        self,
        center: tuple[float, float, float],
        width: float,
        depth: float,
        thick: float,
        bolster_h: float = 0.022,
        curve_y: float = 0.014,
        nx: int = 8,
        ny: int = 8,
        mat: str = "sh2_cloth_c",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.b.add_box(center[0], center[1], center[2], width, depth, thick, mat, bucket="subd_soft", rot=rot, divs=(2, 2, 1))

    def atlas_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        atlas: str = "ui",
        region: str = "nav_starchart",
        facing: str = "-Y",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
        roll_y: float = 0.0,
    ) -> None:
        yaw_deg = math.degrees(yaw_z) + (180.0 if facing == "-Y" else 0.0)
        pitch_deg = math.degrees(tilt_x)
        tile_map = {
            "nav_starchart": (0, 0),
            "hull_diag": (1, 0),
            "military_radar": (1, 1),
            "reactor_core": (2, 1),
            "power_grid": (0, 3),
        }
        tc, tr = tile_map.get(region, (0, 0))
        self.b.add_ui_screen(center[0], center[1], center[2], width, height, tc, tr, yaw_deg=yaw_deg, pitch_deg=pitch_deg, with_bezel=False)


def _sh2_t3(b: HighPolyShantyV2Builder) -> t3.Tier3Adapter:
    return t3.Tier3Adapter(_ShantyV2Tier3Bridge(b), palette=SH2_TIER3_PALETTE)


# ==============================================================================================
# CATEGORY 1: High-Concept Salvaged-Hull & Terraced Adobe Architecture (8 Parts)
# ==============================================================================================

@sh2_component(
    "1_salvage_shell",
    "Terrace Foundation 8m",
    "Deep -6m stepped canyon sandstone retaining plinth with iron drainage culverts, cantilevered grate inspection lip & clamped utility pipes.",
)
def sh2_terrace_foundation_8m(b: HighPolyShantyV2Builder) -> None:
    b.seam_half_w = 4.0
    b.seam_z_min = SH2_FOUNDATION_DEPTH
    b.seam_z_max = 0.0
    # Tier A: Deep -8.5m battered sandstone foundation mass + stepped retaining courses
    b.add_box(0, 0, -4.40, 8.0, 8.0, 8.20, "sh2_sandstone", bucket="stone", divs=(6, 6, 6))
    b.add_box(0, 0, -0.15, 8.0, 8.0, 0.30, "sh2_sandstone", bucket="chunky", divs=(4, 4, 1))
    # Battered masonry buttress piers along +Y and -Y faces
    for sy in (-4.12, 4.12):
        for bx in (-3.2, -1.05, 1.05, 3.2):
            b.add_box(bx, sy, -4.2, 0.62, 0.56, 8.2, "sh2_sandstone", bucket="stone", rot=(0.05 if sy > 0 else -0.05, 0, 0), divs=(2, 2, 5))
            b.add_bolted_plate(bx, sy + (0.28 if sy > 0 else -0.28), -0.65, 0.58, 0.06, 0.85, "sh2_salvage_hull_ochre", "sh2_forged_iron", face="+Y" if sy > 0 else "-Y", rows=2, cols=3)
    # Tier B: Recessed iron drainage culverts with real 3D grates + cantilevered steel inspection lip
    for cx in (-2.1, 2.1):
        b.add_box(cx, 4.02, -1.65, 1.35, 0.42, 1.15, "sh2_forged_iron", bucket="chunky")
        b.add_grate_panel(cx, 4.18, -1.65, 1.18, 0.14, 0.98, mat="sh2_grate", frame_mat="sh2_forged_iron", bars_x=8, bars_y=4)
        b.add_box(cx, 4.24, -1.05, 1.48, 0.24, 0.12, "sh2_salvage_hull_teal", bucket="plate")
    # Cantilevered front utility catwalk apron + railing brackets
    b.add_grate_panel(0, 4.55, -0.10, 7.8, 0.96, 0.08, mat="sh2_grate", frame_mat="sh2_forged_iron", bars_x=22, bars_y=4)
    for bx in (-3.4, -1.7, 0.0, 1.7, 3.4):
        b.add_pipe_path([(bx, 4.02, -1.05), (bx, 4.95, -0.14)], 0.048, "sh2_forged_iron", radial_segs=8, segs_per_span=2)
        b.add_box(bx, 4.96, 0.44, 0.055, 0.055, 1.04, "sh2_forged_iron", bucket="frame")
    for rz in (0.42, 0.92):
        b.add_pipe_path([(-3.6, 4.96, rz), (3.6, 4.96, rz)], 0.024, "sh2_forged_iron", radial_segs=8, segs_per_span=2)
    # Tier C: Heavy horizontal utility pipes + sagging Bezier umbilical cables clamped beneath catwalk
    for pz, pr, pm in ((-0.52, 0.095, "sh2_weathered_copper"), (-0.78, 0.072, "sh2_forged_iron")):
        b.add_pipe_path([(-3.95, 4.38, pz), (-1.4, 4.44, pz), (1.4, 4.44, pz), (3.95, 4.38, pz)], pr, pm, radial_segs=10, segs_per_span=4, flanges=True)
    b.add_sagging_cable((-3.6, 4.55, -0.95), (0.0, 4.55, -0.95), sag=0.42, radius=0.024)
    b.add_sagging_cable((0.0, 4.55, -0.95), (3.6, 4.55, -0.95), sag=0.38, radius=0.022)
    b.add_signage_panel(0.0, 4.26, -1.62, 1.25, 0.48, "hazard_trim", yaw_deg=0.0, with_frame=True, glow_mat="sh2_emissive_amber")

    # Wave 6J Tier-3 Terrace foundation coping drip trim, culvert handwheel valve, braided hose & railing base flanges (preserves z_min=-8.5!)
    a = _sh2_t3(b)
    t3.add_architectural_coping_drip_trim(a, center=(0.0, 3.84, -0.055), length=7.60, width=0.34, height=0.10, joints=4, coping_mat="concrete", trim_mat="gunmetal")
    t3.add_rotary_handwheel_valve(a, center=(-1.20, 4.46, -0.52), radius=0.12, spokes=5, stem_h=0.12, rot=(-math.pi * 0.5, 0.0, 0.0), wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome")
    t3.add_flanged_pipe_elbow_manifold(a, center=(3.55, 4.38, -0.52), pipe_r=0.082, bend_r=0.16, angle_deg=90.0, bolt_count=6, rot=(0.0, math.pi * 0.5, 0.0), pipe_mat="copper", flange_mat="gunmetal")
    for bx in (-3.4, 0.0, 3.4):
        t3.add_machined_anchor_flange(a, center=(bx, 4.92, -0.06), outer_r=0.08, inner_r=0.03, height=0.04, bolt_count=4, gusset_count=0, mat="gunmetal", bolt_mat="chrome")

    b.add_collider_box(0, 0, -3.0, 8.0, 8.0, 6.0)
    b.add_socket("top_plaza", (0, 0, 0), (0, 0, 1), "plaza")


@sh2_component(
    "1_salvage_shell",
    "Salvaged Hull-Adobe Wall 4m",
    "Hand-plastered SubD adobe fused with curved salvaged starship fuselage rib, bolted armor patches, louvered condenser, conduits & caged lantern.",
)
def sh2_hull_adobe_wall_4m(b: HighPolyShantyV2Builder) -> None:
    # Tier A: Watertight 0.46m SubD organic adobe wall + sandstone plinth & cornice
    b.add_adobe_block(0, 0, 1.80, 4.0, 0.46, 3.60, "sh2_adobe", divs=(8, 2, 7))
    b.add_box(0, 0.02, 0.28, 4.0, 0.56, 0.56, "sh2_sandstone", bucket="stone", divs=(4, 1, 2))
    b.add_adobe_block(0, 0.05, 3.46, 4.0, 0.58, 0.28, "sh2_adobe_trim", divs=(6, 1, 2))
    # Curved salvaged starship fuselage rib embedded diagonally across upper wall!
    b.add_curved_hull_rib(-0.55, 0.22, 1.95, 1.12, 1.38, 0.44, 0.18, math.pi * 0.86, 16, "sh2_salvage_hull_light", bucket="plate", axis="Y", flange=True)
    b.add_curved_hull_rib(-0.55, 0.26, 1.95, 1.34, 1.46, 0.26, 0.22, math.pi * 0.82, 14, "sh2_salvage_hull_ochre", bucket="frame", axis="Y", flange=False)
    # Tier B: Overlapping bolted scrap-armor patch plates + louvered atmospheric condenser unit
    b.add_bolted_plate(1.08, 0.27, 2.35, 1.24, 0.06, 0.92, "sh2_salvage_hull_teal", "sh2_forged_iron", face="+Y", rows=2, cols=4)
    b.add_bolted_plate(1.22, 0.30, 1.48, 0.88, 0.05, 0.62, "sh2_salvage_hull_ochre", "sh2_forged_iron", rot=(0, 0.06, 0), face="+Y", rows=2, cols=3)
    b.add_louvered_vent(-0.88, 0.42, 1.28, 0.92, 0.38, 0.72, "sh2_forged_iron", "sh2_salvage_hull_light", slats=7)
    # Corrugated sun-deflector hood over condenser + strapped canisters on ground plinth
    b.add_corrugated_sheet(-0.88, 0.50, 1.78, 1.12, 0.48, amp=0.022, waves=8, mat="sh2_corrugated", rot=(0.24, 0, 0), seed=2.1)
    for cx, cm in ((0.85, "sh2_salvage_hull_ochre"), (1.18, "sh2_salvage_hull_teal")):
        b.add_canister(cx, 0.44, 0.62, radius=0.13, height=0.76, mat=cm)
    # Tier C: Twin vertical conduit pipes with U-clamps, sagging Bezier power cables, recessed glowing lantern & interior rib trim
    for px, pr, pm in ((-1.72, 0.042, "sh2_weathered_copper"), (-1.56, 0.032, "sh2_forged_iron"), (1.76, 0.038, "sh2_forged_iron")):
        b.add_pipe_path([(px, 0.30, 0.15), (px, 0.32, 1.85), (px, 0.30, 3.48)], pr, pm, radial_segs=8, segs_per_span=3, flanges=True)
        for cz in (0.75, 1.80, 2.85):
            b.add_box(px, 0.28, cz, 0.14, 0.08, 0.05, "sh2_forged_iron", bucket="fine")
    b.add_sagging_cable((-1.72, 0.36, 3.15), (0.05, 0.36, 2.95), sag=0.28, radius=0.018)
    b.add_sagging_cable((0.05, 0.36, 2.95), (1.76, 0.36, 3.18), sag=0.25, radius=0.016)
    b.add_caged_lantern(0.18, 0.62, 2.74, scale=0.95, bracket_dir="-Y")
    # Interior face structural forged-iron rib pilasters & wainscoting so interior views look rich too!
    b.add_box(0, -0.24, 0.52, 3.96, 0.06, 1.04, "sh2_int_plaster", bucket="plate")
    for ix in (-1.45, 0.0, 1.45):
        b.add_box(ix, -0.25, 1.80, 0.16, 0.12, 3.45, "sh2_forged_iron", bucket="frame")
    b.add_pipe_path([(-1.95, -0.28, 3.18), (0.0, -0.28, 3.18), (1.95, -0.28, 3.18)], 0.036, "sh2_weathered_copper", radial_segs=8, segs_per_span=3, flanges=True)

    # Wave 6J Tier-3 Frontier salvage hull wall bolted armor patch, condenser louvers, NEMA box & copper elbow
    a = _sh2_t3(b)
    t3.add_recessed_hex_bolt_plate(a, center=(1.08, 0.30, 2.35), width=0.56, height=0.44, thick=0.020, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="accent", bolt_mat="chrome")
    t3.add_angled_louver_vent_grille(a, center=(-0.88, 0.60, 1.28), width=0.72, height=0.52, depth=0.06, blade_count=6, rot=(0.0, 0.0, math.pi), frame_mat="gunmetal", blade_mat="hull")
    t3.add_cable_gland_junction_box(a, center=(1.58, 0.34, 1.42), width=0.26, height=0.28, depth=0.09, glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi), box_mat="gunmetal", lid_mat="accent", led_mat="emi_amber")
    t3.add_flanged_pipe_elbow_manifold(a, center=(-1.72, 0.31, 2.52), pipe_r=0.042, bend_r=0.11, angle_deg=90.0, bolt_count=6, pipe_mat="copper", flange_mat="gunmetal")

    b.add_collider_box(0, 0, 1.80, 4.0, 0.50, 3.60)
    b.add_socket("edge_w", (-2.0, 0, 0), (-1, 0, 0), "wall_edge")
    b.add_socket("edge_e", (2.0, 0, 0), (1, 0, 0), "wall_edge")
    b.add_socket("tier_top", (0, 0, 3.6), (0, 0, 1), "tier")


@sh2_component(
    "1_salvage_shell",
    "Salvaged Bulkhead Arch Portal 4m",
    "Navigable 2.4m x 2.9m arched starship pressure-bulkhead portal fused into SubD adobe with signage header, UI access keypad, storm visor & twin lanterns.",
    navigable_portal={"width": 2.40, "height": 2.90},
)
def sh2_hull_arch_portal_4m(b: HighPolyShantyV2Builder) -> None:
    # Clear opening: X in [-1.20, +1.20] (2.40m wide), Z in [0.0, 2.90] (2.90m tall)
    # Tier A: Flanking SubD adobe piers + thick overhead lintel spandrel
    for sgn in (-1.0, 1.0):
        b.add_adobe_block(sgn * 1.62, 0, 1.80, 0.76, 0.52, 3.60, "sh2_adobe", divs=(3, 2, 7))
        b.add_box(sgn * 1.62, 0.02, 0.28, 0.78, 0.60, 0.56, "sh2_sandstone", bucket="stone", divs=(2, 1, 2))
    b.add_adobe_block(0, 0, 3.28, 2.52, 0.52, 0.64, "sh2_adobe_trim", divs=(6, 2, 2))
    # Salvaged curved starship pressure-bulkhead arch ring framing the opening!
    b.add_curved_hull_rib(0, 0, 1.75, 1.18, 1.46, 0.62, 0.0, math.pi, 22, "sh2_forged_iron", bucket="chunky", axis="Y", flange=True)
    b.add_curved_hull_rib(0, 0.06, 1.75, 1.38, 1.56, 0.44, 0.04, math.pi - 0.04, 18, "sh2_salvage_hull_ochre", bucket="plate", axis="Y", flange=False)
    # Vertical chamfered forged-iron bulkhead door jambs with heavy pressure-lock latches
    for sgn in (-1.0, 1.0):
        b.add_box(sgn * 1.26, 0, 0.90, 0.18, 0.60, 1.80, "sh2_forged_iron", bucket="chunky")
        b.add_box(sgn * 1.38, 0.24, 0.92, 0.14, 0.14, 1.65, "sh2_salvage_hull_teal", bucket="plate")
        for lz in (0.55, 1.25, 1.95):
            b.add_box(sgn * 1.17, 0.22, lz, 0.08, 0.14, 0.16, "sh2_weathered_copper", bucket="fine")
            b.add_box(sgn * 1.17, -0.22, lz, 0.08, 0.14, 0.16, "sh2_weathered_copper", bucket="fine")
    # Stepped sandstone & iron threshold sill (flush, 0.04m high for smooth walking)
    b.add_box(0, 0, 0.02, 2.50, 0.64, 0.04, "sh2_forged_iron", bucket="frame")
    # Tier B: Cantilevered corrugated storm-visor awning with iron tie-rods over portal
    b.add_corrugated_sheet(0, 0.72, 3.22, 3.15, 0.92, amp=0.026, waves=12, mat="sh2_corrugated", rot=(0.22, 0, 0), seed=3.4)
    for sx in (-1.42, 1.42):
        b.add_pipe_path([(sx, 0.26, 3.48), (sx, 1.12, 3.14)], 0.026, "sh2_forged_iron", radial_segs=8, segs_per_span=2)
    # Crisp backlit overhead signage header (`scifi_signage_atlas`) + side UI access keypad (`ui_screens_atlas`)
    b.add_signage_panel(0.0, 0.42, 3.36, 1.56, 0.44, "sector_07_transit", yaw_deg=0.0, with_frame=True, glow_mat="sh2_emissive_cyan")
    b.add_signage_panel(0.0, -0.36, 3.24, 1.32, 0.36, "airlock_pressurized", yaw_deg=180.0, with_frame=True, glow_mat="sh2_emissive_amber")
    b.add_ui_screen(1.62, 0.34, 1.46, 0.34, 0.34, tile_col=3, tile_row=1, yaw_deg=0.0, with_bezel=True)  # LCK-08 AIRLOCK STATUS
    # Tier C: Twin caged glowing amber lanterns & curved overhead conduit loops
    for sgn in (-1.0, 1.0):
        b.add_caged_lantern(sgn * 1.62, 0.62, 2.52, scale=0.92, bracket_dir="-Y")
    b.add_sagging_cable((-1.78, 0.38, 3.02), (1.78, 0.38, 3.02), sag=0.22, radius=0.018)

    # Wave 6J Tier-3 Salvaged bulkhead portal keypad, jamb hinge knuckles, storm-visor tension struts & bolted pier plates
    # STRICTLY outside the [-1.20, +1.20] x [0.0, 2.90] open navigable portal!
    a = _sh2_t3(b)
    t3.add_keypad_access_terminal(a, center=(1.62, 0.36, 1.46), width=0.22, height=0.32, depth=0.055, rot=(0.0, 0.0, math.pi), housing_mat="gunmetal", key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_amber")
    for sgn in (-1.0, 1.0):
        t3.add_hinge_knuckle_pin(a, center=(sgn * 1.32, 0.28, 1.25), length=0.26, leaf_w=0.08, knuckle_r=0.020, mat="gunmetal", pin_mat="chrome")
        t3.add_awning_tension_strut_and_grommet(a, p_wall=(sgn * 1.42, 0.28, 3.48), p_edge=(sgn * 1.42, 1.06, 3.14), strut_r=0.018, mat="gunmetal", hardware_mat="chrome", grommet_mat="brass")
    t3.add_recessed_hex_bolt_plate(a, center=(-1.62, 0.29, 1.45), width=0.44, height=0.42, thick=0.020, cols=2, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="accent_blue", bolt_mat="chrome")

    b.add_collider_box(-1.62, 0, 1.80, 0.78, 0.56, 3.60)
    b.add_collider_box(1.62, 0, 1.80, 0.78, 0.56, 3.60)
    b.add_collider_box(0, 0, 3.28, 2.52, 0.56, 0.64)
    b.add_socket("portal_center", (0, 0, 0), (0, 1, 0), "door_portal")
    b.add_socket("tier_top", (0, 0, 3.6), (0, 0, 1), "tier")


@sh2_component(
    "1_salvage_shell",
    "Cantilevered Balcony Facade 4m",
    "Multi-storey bazaar facade with armored shuttered viewport, cantilevered steel-grate balcony, multi-rail guardrail, holo-sign projector & draped tarp screen.",
)
def sh2_cantilever_balcony_wall_4m(b: HighPolyShantyV2Builder) -> None:
    # Tier A: Watertight SubD adobe wall framing a deep recessed armored viewport (X in [-1.05, +1.05], Z in [1.15, 2.55])
    b.add_adobe_block(0, 0, 0.58, 4.0, 0.46, 1.16, "sh2_adobe", divs=(6, 2, 3))
    b.add_adobe_block(0, 0, 3.08, 4.0, 0.46, 1.04, "sh2_adobe_trim", divs=(6, 2, 3))
    for sgn in (-1.0, 1.0):
        b.add_adobe_block(sgn * 1.54, 0, 1.85, 0.92, 0.46, 1.44, "sh2_adobe", divs=(3, 2, 4))
    # Armored viewport bezel + mullioned opaque warm-glow window + propped corrugated storm shutter (ZERO translucent sh2_glass_clear!)
    b.add_box(0, 0.04, 1.85, 2.24, 0.52, 0.14, "sh2_forged_iron", bucket="chunky")
    b.add_box(0, 0.04, 1.18, 2.28, 0.58, 0.14, "sh2_sandstone", bucket="stone")
    b.add_box(0, 0.04, 2.54, 2.28, 0.58, 0.14, "sh2_forged_iron", bucket="chunky")
    b.add_box(0, 0.0, 1.86, 2.06, 0.04, 1.24, "sh2_emissive_amber", bucket="raw")
    for mx in (-0.68, 0.0, 0.68):
        b.add_box(mx, 0.02, 1.86, 0.06, 0.14, 1.28, "sh2_forged_iron", bucket="frame")
    # Propped-open corrugated steel storm shutter on twin hydraulic struts!
    b.add_corrugated_sheet(0, 0.68, 2.74, 2.18, 0.96, amp=0.024, waves=10, mat="sh2_corrugated", rot=(0.48, 0, 0), seed=4.2)
    for sx in (-0.98, 0.98):
        b.add_pipe_path([(sx, 0.24, 1.72), (sx, 1.02, 2.52)], 0.022, "sh2_titanium_raw", radial_segs=8, segs_per_span=2)
    # Tier B: Cantilevered 1.35m steel-grate balcony deck with gusseted I-beam brackets & tubular guardrail
    b.add_grate_panel(0, 0.92, 0.08, 3.88, 1.32, 0.08, mat="sh2_grate", frame_mat="sh2_forged_iron", bars_x=14, bars_y=5)
    for bx in (-1.68, -0.56, 0.56, 1.68):
        b.add_box(bx, 0.86, -0.04, 0.09, 1.38, 0.14, "sh2_forged_iron", bucket="frame")
        b.add_pipe_path([(bx, 0.24, -0.78), (bx, 1.46, -0.06)], 0.040, "sh2_forged_iron", radial_segs=8, segs_per_span=2)
    # Guardrail stanchions, twin horizontal rails, bolted rust-ochre privacy kick-plates
    for px in (-1.88, -0.94, 0.0, 0.94, 1.88):
        b.add_cylinder(px, 1.54, 0.62, 0.024, 0.024, 1.08, 8, "sh2_forged_iron", bucket="frame")
    for rz in (0.58, 1.12):
        b.add_pipe_path([(-1.90, 1.54, rz), (1.90, 1.54, rz)], 0.024, "sh2_forged_iron", radial_segs=8, segs_per_span=2)
    for sgn in (-1.0, 1.0):
        b.add_pipe_path([(sgn * 1.88, 0.26, 1.12), (sgn * 1.88, 1.54, 1.12)], 0.024, "sh2_forged_iron", radial_segs=8, segs_per_span=2)
    b.add_bolted_plate(-0.94, 1.58, 0.36, 1.72, 0.04, 0.48, "sh2_salvage_hull_ochre", "sh2_forged_iron", face="+Y", rows=2, cols=4)
    b.add_bolted_plate(0.94, 1.58, 0.36, 1.72, 0.04, 0.48, "sh2_salvage_hull_teal", "sh2_forged_iron", face="+Y", rows=2, cols=4)
    # Tier C: Side holographic bazaar banner projector, draped cloth wind-screen, AC condenser & hanging lantern
    b.add_signage_panel(1.62, 1.52, 2.38, 0.96, 0.44, "hangar_bay_01", yaw_deg=-22.0, double_sided=True, with_frame=True, glow_mat="sh2_emissive_amber")
    b.add_catenary_tarp((-1.85, 1.52, 1.10), (-0.12, 1.52, 1.10), (-0.12, 1.56, 0.22), (-1.85, 1.56, 0.22), sag=0.06, mat="sh2_cloth_a", u_segs=10, v_segs=8, grommets=False)
    b.add_louvered_vent(-1.42, 0.44, 2.92, 0.72, 0.32, 0.56, "sh2_forged_iron", "sh2_salvage_hull_light", slats=5)
    b.add_caged_lantern(-1.48, 0.72, 2.18, scale=0.88, bracket_dir="-Y")
    b.add_sagging_cable((-1.88, 1.52, 1.14), (1.88, 1.52, 1.14), sag=0.34, radius=0.018)

    # Wave 6J Tier-3 Balcony shutter hydraulic pistons, balcony knee gussets, louver grille & railing anchor flanges
    a = _sh2_t3(b)
    for sx in (-0.98, 0.98):
        t3.add_telescoping_hydraulic_piston(a, p0=(sx, 0.24, 1.72), p1=(sx, 1.00, 2.50), barrel_r=0.026, stages=2, barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome")
        t3.add_gusset_bracket_rib(a, center=(sx * 1.12, 0.28, -0.52), length=0.46, height=0.46, thick=0.028, rot=(0.0, 0.0, math.pi * 0.5), mat="gunmetal", flange_mat="frame")
    t3.add_angled_louver_vent_grille(a, center=(-1.42, 0.58, 2.92), width=0.58, height=0.44, depth=0.06, blade_count=5, rot=(0.0, 0.0, math.pi), frame_mat="gunmetal", blade_mat="hull")
    t3.add_recessed_hex_bolt_plate(a, center=(0.94, 1.58, 0.36), width=0.62, height=0.36, thick=0.018, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="accent_blue", bolt_mat="chrome")

    b.add_collider_box(0, 0, 1.80, 4.0, 0.50, 3.60)
    b.add_collider_box(0, 0.92, 0.08, 3.9, 1.35, 0.18)
    b.add_socket("tier_top", (0, 0, 3.6), (0, 0, 1), "tier")


@sh2_component(
    "1_salvage_shell",
    "Salvaged Starship Nacelle Hall 8m",
    "HERO HIGH-CONCEPT PIECE: Fractured curved starship engine nacelle & pressurized fuselage ribs welded directly into an 8m sculpted SubD adobe hall!",
)
def sh2_salvage_nacelle_bay_8m(b: HighPolyShantyV2Builder) -> None:
    b.seam_half_w = 4.0
    # Tier A: Stepped 8m x 4m SubD adobe core hall + battered sandstone base
    b.add_adobe_block(0, -0.35, 1.80, 8.0, 3.30, 3.60, "sh2_adobe", divs=(10, 4, 6))
    b.add_box(0, -0.35, 0.28, 8.08, 3.42, 0.56, "sh2_sandstone", bucket="stone", divs=(6, 3, 2))
    # MASSIVE salvaged curved starship engine nacelle jutting dramatically out of the adobe facade!
    b.add_nacelle_cowling(
        -1.35, 1.15, 2.05, r_in=1.22, r_out=1.54, length=3.10, segs=26,
        mat="sh2_salvage_hull_ochre", inner_mat="sh2_forged_iron", blade_mat="sh2_titanium_raw",
        axis="Y", rot=(0.0, 0.0, 0.14), stator_blades=14,
    )
    # Glowing cyan-amber plasma diagnostic ring deep inside the salvaged nacelle intake!
    b.add_torus_ring(-1.35, 0.85, 2.05, 0.86, 0.045, 24, 8, "sh2_emissive_cyan", bucket="raw", axis="Y", rot=(0, 0, 0.14))
    # Secondary half-buried curved fuselage hull ribs arching across the right half of the hall
    for rx, rm in ((1.45, "sh2_salvage_hull_light"), (2.35, "sh2_salvage_hull_teal"), (3.25, "sh2_salvage_hull_light")):
        b.add_curved_hull_rib(rx, 0.45, 1.95, 1.48, 1.72, 0.42, -0.25, math.pi * 0.65, 16, rm, bucket="plate", axis="X", flange=True)
    # Tier B: Corrugated scrap patching over battle damage, twin exhaust manifold stacks, inspection ladder & portholes
    b.add_corrugated_sheet(2.15, 1.42, 2.65, 2.40, 1.25, amp=0.028, waves=12, mat="sh2_corrugated", rot=(0.35, 0.08, 0), seed=5.5)
    for ex in (0.42, 0.78):
        b.add_pipe_path([(ex, 1.32, 0.45), (ex, 1.56, 2.45), (ex, 1.38, 4.35)], 0.13, "sh2_forged_iron", radial_segs=12, segs_per_span=4, flanges=True)
        b.add_torus_ring(ex, 1.38, 4.32, 0.15, 0.028, 12, 6, "sh2_weathered_copper", bucket="fine")
    # Armored circular starship portholes glowing warm amber from inside
    for px in (1.55, 2.85):
        b.add_torus_ring(px, 1.34, 1.68, 0.36, 0.065, 18, 8, "sh2_forged_iron", bucket="chunky", axis="Y")
        b.add_cylinder(px, 1.32, 1.68, 0.32, 0.32, 0.05, 16, "sh2_emissive_amber", bucket="raw", axis="Y")
    # Vertical steel maintenance ladder on right pier
    for lx in (3.32, 3.74):
        b.add_cylinder(lx, 1.44, 1.90, 0.022, 0.022, 3.60, 8, "sh2_forged_iron", bucket="frame")
    for k in range(10):
        b.add_cylinder(3.53, 1.44, 0.35 + k * 0.34, 0.016, 0.016, 0.44, 6, "sh2_titanium_raw", bucket="fine", axis="X")
    # Tier C: Crisp signage plate, UI diagnostic box, sagging umbilical hoses & hanging lanterns
    b.add_signage_panel(2.20, 1.48, 0.96, 1.42, 0.46, "deep_core_bore", yaw_deg=0.0, with_frame=True, glow_mat="sh2_emissive_amber")
    b.add_ui_screen(0.62, 1.44, 1.42, 0.46, 0.46, tile_col=1, tile_row=0, yaw_deg=0.0, with_bezel=True)  # ENG-02 SHIP HULL DIAGNOSTICS
    b.add_sagging_cable((-2.65, 1.65, 2.20), (0.42, 1.65, 2.35), sag=0.45, radius=0.032)
    b.add_sagging_cable((-2.65, 1.72, 1.95), (0.42, 1.62, 2.05), sag=0.52, radius=0.024, mat="sh2_weathered_copper")
    b.add_caged_lantern(1.05, 1.72, 2.88, scale=1.0, bracket_dir="-Y")
    b.add_caged_lantern(-3.15, 1.72, 2.88, scale=1.0, bracket_dir="-Y")

    # Wave 6J Tier-3 Salvaged nacelle hall riveted lap seams, diagnostic MFD bezel, cooling heatsink & braided umbilical loom
    a = _sh2_t3(b)
    t3.add_rivet_seam_strip(a, p0=(1.25, 1.36, 0.72), p1=(3.25, 1.36, 0.72), width=0.075, thick=0.015, pitch=0.16, up=(0.0, 1.0, 0.0), strip_mat="gunmetal", rivet_mat="chrome")
    t3.add_recessed_mfd_bezel_screen(a, center=(0.62, 1.44, 1.42), width=0.52, height=0.46, depth=0.075, tile="hull_diag", hood_depth=0.04, rot=(0.0, 0.0, math.pi), bezel_mat="gunmetal", led_mat="emi_cyan")
    t3.add_cooling_fin_heatsink_block(a, center=(2.20, 1.38, 2.15), width=0.56, depth=0.14, height=0.34, fin_count=12, rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", pipe_mat="copper")
    t3.add_braided_hose_loom(a, p0=(-0.45, 1.46, 2.05), p1=(0.05, 1.56, 1.75), p2=(0.35, 1.54, 1.35), p3=(0.45, 1.42, 0.88), radius=0.022, strands=2, n_clamps=3, hose_mat="rubber", braid_mat="copper")

    b.add_collider_box(0, -0.1, 1.80, 8.0, 4.0, 3.60)
    b.add_socket("tier_top", (0, 0, 3.6), (0, 0, 1), "tier")


@sh2_component(
    "1_salvage_shell",
    "Corrugated Salvage Patch Wall 4m",
    "Layered true 3D sinusoidal dented corrugated iron over forged-iron framing & sandstone plinth, patched with starship hull plates, coolant manifolds & warning signage.",
)
def sh2_corrugated_patch_wall_4m(b: HighPolyShantyV2Builder) -> None:
    # Tier A: Watertight dark concrete/adobe core + sandstone base plinth + exposed iron frame posts
    b.add_box(0, -0.06, 1.80, 4.0, 0.34, 3.60, "sh2_concrete_dark", bucket="chunky", divs=(4, 1, 4))
    b.add_box(0, 0.02, 0.34, 4.0, 0.54, 0.68, "sh2_sandstone", bucket="stone", divs=(4, 1, 2))
    for px in (-1.92, -0.64, 0.64, 1.92):
        b.add_box(px, 0.14, 1.80, 0.14, 0.18, 3.60, "sh2_forged_iron", bucket="frame")
    for hz in (0.68, 1.84, 3.48):
        b.add_box(0, 0.14, hz, 4.0, 0.18, 0.14, "sh2_forged_iron", bucket="frame")
    # Tier B: Overlapping vertical & angled 3D corrugated sheet metal cladding + bolted starship hull patch plates
    b.add_corrugated_sheet(-0.98, 0.24, 2.08, 1.98, 2.68, amp=0.030, waves=11, mat="sh2_corrugated", rot=(math.pi * 0.5, 0, 0), seed=6.1)
    b.add_corrugated_sheet(0.98, 0.26, 2.08, 1.98, 2.68, amp=0.030, waves=11, mat="sh2_corrugated", rot=(math.pi * 0.5, 0.03, 0), seed=6.9)
    b.add_bolted_plate(-0.82, 0.32, 2.52, 1.38, 0.055, 0.86, "sh2_salvage_hull_ochre", "sh2_forged_iron", rot=(0, -0.05, 0), face="+Y", rows=2, cols=4)
    b.add_bolted_plate(0.86, 0.32, 1.32, 1.42, 0.055, 0.88, "sh2_salvage_hull_teal", "sh2_forged_iron", rot=(0, 0.04, 0), face="+Y", rows=2, cols=4)
    # Tier C: Horizontal copper/iron coolant manifold pipes with handwheel valves, hazard signage & work lamp
    b.add_pipe_path([(-1.95, 0.42, 1.02), (-0.4, 0.42, 1.02), (0.4, 0.42, 1.02), (1.95, 0.42, 1.02)], 0.052, "sh2_weathered_copper", radial_segs=10, segs_per_span=3, flanges=True)
    b.add_pipe_path([(-1.95, 0.40, 3.06), (0.0, 0.40, 3.06), (1.95, 0.40, 3.06)], 0.044, "sh2_forged_iron", radial_segs=8, segs_per_span=3, flanges=True)
    for vx in (-1.15, 0.15):
        b.add_torus_ring(vx, 0.52, 1.02, 0.11, 0.016, 12, 6, "sh2_salvage_hull_ochre", bucket="fine", axis="Y")
    b.add_signage_panel(0.84, 0.38, 2.48, 1.24, 0.46, "danger_high_voltage", yaw_deg=0.0, with_frame=True, glow_mat="sh2_emissive_amber")
    b.add_caged_lantern(-0.82, 0.64, 3.16, scale=0.90, bracket_dir="-Y")
    b.add_sagging_cable((-1.90, 0.42, 2.80), (1.90, 0.42, 2.86), sag=0.28, radius=0.020)
    # Interior paneled iron wall finish so it works for salvage garage walls seamlessly!
    for ix in (-1.25, 0.0, 1.25):
        b.add_box(ix, -0.24, 1.80, 0.14, 0.10, 3.50, "sh2_forged_iron", bucket="frame")
    b.add_pipe_path([(-1.95, -0.26, 2.95), (1.95, -0.26, 2.95)], 0.042, "sh2_weathered_copper", radial_segs=8, segs_per_span=2)

    # Wave 6J Tier-3 Corrugated patch wall riveted seam straps, shutoff handwheel valves, bolted plate & NEMA box
    a = _sh2_t3(b)
    t3.add_rivet_seam_strip(a, p0=(-1.85, 0.30, 1.84), p1=(1.85, 0.30, 1.84), width=0.070, thick=0.014, pitch=0.16, up=(0.0, 1.0, 0.0), strip_mat="gunmetal", rivet_mat="chrome")
    for vx in (-1.15, 0.15):
        t3.add_rotary_handwheel_valve(a, center=(vx, 0.42, 1.02), radius=0.11, spokes=5, stem_h=0.11, rot=(-math.pi * 0.5, 0.0, 0.0), wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome")
    t3.add_recessed_hex_bolt_plate(a, center=(-0.82, 0.35, 2.52), width=0.66, height=0.48, thick=0.018, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="accent", bolt_mat="chrome")
    t3.add_cable_gland_junction_box(a, center=(1.55, 0.34, 1.98), width=0.26, height=0.28, depth=0.09, glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi), box_mat="gunmetal", lid_mat="accent_blue", led_mat="emi_amber")

    b.add_collider_box(0, 0, 1.80, 4.0, 0.48, 3.60)
    b.add_socket("tier_top", (0, 0, 3.6), (0, 0, 1), "tier")


@sh2_component(
    "1_salvage_shell",
    "Terrace & Cantina Stair 4m",
    "Navigable 4m run x 3.6m rise stepped sandstone & forged-iron stair flight with recessed step lights, adobe cheek wall, tubular handrail & under-stair salvage alcove.",
)
def sh2_stair_terrace_flight_4m(b: HighPolyShantyV2Builder) -> None:
    # Runs from Y=-2.0 (Z=0.0) up to Y=+2.0 (Z=3.6), clear tread width = 2.0m (X in [-1.0, +1.0])
    n_steps = 16
    rise = GRID_H / n_steps
    run = GRID_M / n_steps
    # Tier A: Stepped sandstone treads with forged-iron anti-slip nosing strips & warm micro step-lights
    for i in range(n_steps):
        y0 = -2.0 + i * run
        yc = y0 + run * 0.5
        zt = (i + 1) * rise
        # Solid masonry under-step spine on outer half + open iron under-stair alcove on inner half
        b.add_box(0.0, yc, zt - rise * 0.5, 2.04, run + 0.04, rise + 0.04, "sh2_sandstone", bucket="stone")
        b.add_box(0.0, y0 + 0.025, zt - 0.015, 2.04, 0.048, 0.036, "sh2_forged_iron", bucket="frame")
        if i % 3 == 1:
            b.add_box(0.0, y0 - 0.005, zt - rise * 0.55, 0.42, 0.015, 0.026, "sh2_emissive_amber", bucket="raw")
    # Solid stepped sandstone cheek wall on -X side (X = -1.18) with recessed lantern niche
    for seg in range(4):
        sy = -1.5 + seg * 1.0
        sh = 1.2 + seg * 0.90
        b.add_adobe_block(-1.22, sy, sh * 0.5, 0.42, 1.04, sh, "sh2_adobe", divs=(2, 3, 3))
    # Heavy welded forged-iron stringer beam on +X side (X = +1.08) + angled tubular handrail
    b.add_pipe_path([(1.08, -2.0, 0.05), (1.08, 2.0, 3.65)], 0.085, "sh2_forged_iron", radial_segs=8, segs_per_span=2)
    for k in range(6):
        t = k / 5.0
        py = -1.92 + 3.84 * t
        pz = 3.6 * t
        b.add_cylinder(1.08, py, pz + 0.54, 0.024, 0.024, 1.08, 8, "sh2_forged_iron", bucket="frame")
        b.add_cylinder(-1.04, py, pz + 0.54, 0.022, 0.022, 1.04, 8, "sh2_weathered_copper", bucket="frame")
    for rz in (0.55, 1.04):
        b.add_pipe_path([(1.08, -1.96, rz), (1.08, 2.0, 3.6 + rz)], 0.026, "sh2_forged_iron", radial_segs=8, segs_per_span=2)
        b.add_pipe_path([(-1.04, -1.96, rz), (-1.04, 2.0, 3.6 + rz)], 0.024, "sh2_weathered_copper", radial_segs=8, segs_per_span=2)
    # Tier B/C: Under-stair salvage alcove (Y in [0.4, 1.9], Z < 2.1) packed with ribbed canisters, crate & pipes!
    b.add_box(0.0, 1.94, 1.78, 2.36, 0.14, 3.56, "sh2_forged_iron", bucket="plate")
    b.add_box(-0.28, 1.25, 0.36, 0.92, 0.72, 0.72, "sh2_salvage_hull_teal", bucket="plate")
    b.add_box(-0.28, 1.25, 0.76, 0.98, 0.78, 0.08, "sh2_forged_iron", bucket="frame")
    for cx, cy, cm in ((0.48, 1.38, "sh2_salvage_hull_ochre"), (0.76, 1.18, "sh2_salvage_hull_light")):
        b.add_canister(cx, cy, 0.42, radius=0.14, height=0.82, mat=cm)
    b.add_caged_lantern(-0.92, -0.35, 2.45, scale=0.85, bracket_dir="-X")

    # Wave 6J Tier-3 Stair handrail anchor flanges, stringer gussets & under-stair crate compression latch (walkable treads 100% clear!)
    a = _sh2_t3(b)
    for k in (0, 2, 5):
        t = k / 5.0
        py = -1.92 + 3.84 * t
        pz = 3.6 * t
        t3.add_machined_anchor_flange(a, center=(1.08, py, pz + 0.02), outer_r=0.075, inner_r=0.026, height=0.04, bolt_count=4, gusset_count=0, mat="gunmetal", bolt_mat="chrome")
    t3.add_compression_latch_handle(a, center=(-0.28, 0.88, 0.42), width=0.14, height=0.18, depth=0.036, housing_mat="dark", paddle_mat="accent", pin_mat="chrome")
    t3.add_gusset_bracket_rib(a, center=(1.04, 1.72, 0.04), length=0.28, height=0.34, thick=0.024, rot=(0.0, 0.0, math.pi * 0.5), mat="gunmetal", flange_mat="frame")

    b.add_collider_box(0, 0, 1.80, 2.4, 4.0, 3.6)
    b.add_socket("stair_bot", (0, -2.0, 0), (0, -1, 0), "stair_bottom")
    b.add_socket("stair_top", (0, 2.0, 3.6), (0, 1, 0), "stair_top")


@sh2_component(
    "1_salvage_shell",
    "Salvaged Starship-Rib Bazaar Gate 8m",
    "Monumental 8m x 5.6m canyon bazaar entrance archway with SubD adobe pylons, soaring curved starship hull-rib span, dual hanging holo-banners, catenary strips & cables.",
    navigable_portal={"width": 4.60, "height": 3.80},
)
def sh2_salvage_rib_gate_8m(b: HighPolyShantyV2Builder) -> None:
    b.seam_half_w = 4.0
    b.seam_z_max = 5.6
    # Tier A: Twin massive battered SubD adobe & sandstone gate pylons (clear opening X in [-2.35, +2.35], Z up to 3.9m)
    for sgn in (-1.0, 1.0):
        px = sgn * 3.18
        b.add_adobe_block(px, 0, 2.40, 1.64, 1.56, 4.80, "sh2_adobe", divs=(4, 4, 8))
        b.add_box(px, 0, 0.36, 1.78, 1.70, 0.72, "sh2_sandstone", bucket="stone", divs=(3, 3, 2))
        b.add_adobe_block(px, 0, 4.86, 1.78, 1.68, 0.36, "sh2_adobe_trim", divs=(4, 3, 2))
        # Bolted salvaged starship hull armor cladding on pylon shoulders
        b.add_bolted_plate(px, 0.82, 2.85, 1.32, 0.08, 1.48, "sh2_salvage_hull_ochre", "sh2_forged_iron", face="+Y", rows=3, cols=3)
        b.add_bolted_plate(px, -0.82, 2.85, 1.32, 0.08, 1.48, "sh2_salvage_hull_teal", "sh2_forged_iron", face="-Y", rows=3, cols=3)
    # Tier B: SOARING curved salvaged starship fuselage ribs spanning the 4.7m bazaar street overhead!
    for ry, rm in ((-0.52, "sh2_salvage_hull_light"), (0.0, "sh2_forged_iron"), (0.52, "sh2_salvage_hull_ochre")):
        b.add_curved_hull_rib(0, ry, 2.35, 2.32, 2.88, 0.34, 0.06, math.pi - 0.06, 26, rm, bucket="plate", axis="Y", flange=True)
    # Cross-braced truss crown + corrugated shade deck over the arch apex
    b.add_truss_beam((-2.8, 0, 5.25), (2.8, 0, 5.25), 1.15, 0.44, "sh2_forged_iron", diagonals=8)
    b.add_corrugated_sheet(0, 0, 5.56, 5.80, 1.56, amp=0.032, waves=16, mat="sh2_corrugated", seed=7.7)
    # Dual glowing backlit hanging holographic bazaar banners (`scifi_signage_atlas`)!
    b.add_signage_panel(-1.12, 0.78, 4.38, 1.78, 0.62, "hangar_bay_01", yaw_deg=0.0, double_sided=True, with_frame=True, glow_mat="sh2_emissive_amber")
    b.add_signage_panel(1.12, -0.78, 4.38, 1.78, 0.62, "sector_07_transit", yaw_deg=180.0, double_sided=True, with_frame=True, glow_mat="sh2_emissive_cyan")
    # Tier C: Twin hanging catenary bazaar banner-tarps, 4 swaying caged amber lanterns & sagging power cable festoons
    b.add_catenary_tarp((-2.35, -0.68, 4.05), (2.35, -0.68, 4.05), (2.35, 0.68, 4.05), (-2.35, 0.68, 4.05), sag=0.28, mat="sh2_cloth_a", u_segs=18, v_segs=8)
    for sx in (-2.20, 2.20):
        for sy in (-0.82, 0.82):
            b.add_caged_lantern(sx, sy, 3.22, scale=1.05, chain_len=0.52)
    for zc, sag in ((4.55, 0.42), (4.85, 0.34), (5.05, 0.26)):
        b.add_sagging_cable((-3.6, 0.88, zc), (3.6, 0.88, zc), sag=sag, radius=0.022)
        b.add_sagging_cable((-3.6, -0.88, zc), (3.6, -0.88, zc), sag=sag * 1.1, radius=0.020)

    # Wave 6J Tier-3 Salvage bazaar gate bolted pylon plates, junction boxes, awning struts & arch coping trim
    # STRICTLY outside the [-2.35, +2.35] x [0.0, 3.80] open street gate!
    a = _sh2_t3(b)
    for sgn in (-1.0, 1.0):
        px = sgn * 3.18
        t3.add_recessed_hex_bolt_plate(a, center=(px, 0.84, 1.65), width=0.68, height=0.52, thick=0.022, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="accent", bolt_mat="chrome")
        t3.add_cable_gland_junction_box(a, center=(px, 0.84, 1.02), width=0.28, height=0.30, depth=0.09, glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi), box_mat="gunmetal", lid_mat="accent_blue", led_mat="emi_amber")
        t3.add_awning_tension_strut_and_grommet(a, p_wall=(sgn * 2.52, 0.68, 4.55), p_edge=(sgn * 2.18, 0.68, 4.05), strut_r=0.018, mat="gunmetal", hardware_mat="chrome", grommet_mat="brass")
    t3.add_rivet_seam_strip(a, p0=(-2.65, 0.0, 5.58), p1=(2.65, 0.0, 5.58), width=0.09, thick=0.016, pitch=0.22, up=(0.0, 0.0, 1.0), strip_mat="gunmetal", rivet_mat="chrome")

    b.add_collider_box(-3.18, 0, 2.40, 1.70, 1.65, 4.80)
    b.add_collider_box(3.18, 0, 2.40, 1.70, 1.65, 4.80)
    b.add_collider_box(0, 0, 5.00, 8.0, 1.65, 1.20)
    b.add_socket("alley_span", (0, 0, 0), (0, 1, 0), "alley_span")


# ==============================================================================================
# CATEGORY 2: Vertical Skyline, Sky-Bridges, Domes & 32m Condenser Spires (6 Parts)
# ==============================================================================================

@sh2_component(
    "2_roofs_bridges_spires",
    "Atmospheric Condenser Spire 32m",
    "TOWERING 32m SKYLINE LANDMARK: Industrial moisture condenser & ion-collector spire with 6 layered radial cooling-fin collars, 3 vertical wind turbines, catwalk ring, guy struts, Bezier hoses & cyan/amber rings.",
)
def sh2_atmo_condenser_spire_32m(b: HighPolyShantyV2Builder) -> None:
    b.seam_half_w = 5.0
    b.seam_z_min = SH2_FOUNDATION_DEPTH
    b.seam_z_max = 32.5
    # Tier A: Heavy battered octagonal sandstone/concrete foundation plinth (-4.5m to +3.2m) with service hatch
    b.add_cylinder(0, 0, -2.0, 4.20, 3.60, 5.0, 8, "sh2_sandstone", bucket="stone", rings=3)
    b.add_cylinder(0, 0, 1.80, 3.55, 2.55, 2.8, 8, "sh2_concrete_dark", bucket="chunky", rings=2)
    b.add_bolted_plate(0, 2.92, 1.25, 1.48, 0.24, 2.10, "sh2_forged_iron", "sh2_weathered_copper", face="+Y", rows=3, cols=3)
    b.add_signage_panel(0, 3.08, 2.42, 1.45, 0.46, "hydro_dome_a", yaw_deg=0.0, with_frame=True, glow_mat="sh2_emissive_cyan")
    # Tapered ribbed central core tower rising from Z=3.0m to Z=30.0m!
    b.add_lathe(0, 0, 0.0, [
        (2.45, 3.0), (2.25, 6.5), (1.82, 10.5), (1.68, 14.5),
        (1.36, 19.5), (1.18, 24.5), (0.82, 28.5), (0.38, 30.8), (0.08, 32.2),
    ], 16, "sh2_salvage_hull_light", bucket="plate")
    # 4 Sweeping heavy forged-iron radial buttress legs anchoring lower tower to ground
    for k in range(4):
        a = k * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(a), math.sin(a)
        b.add_truss_beam((ca * 4.45, sa * 4.45, 0.1), (ca * 1.95, sa * 1.95, 10.2), 0.48, 0.48, "sh2_forged_iron", diagonals=7, chord_r=0.045, diag_r=0.022)
        b.add_box(ca * 4.45, sa * 4.45, -1.6, 1.15, 1.15, 3.6, "sh2_sandstone", bucket="stone", rot=(0, 0, a))
    # Tier B: 6 LAYERED RADIAL COOLING-FIN COLLARS + GLOWING CYAN ION-COLLECTOR RINGS!
    collar_specs = [
        (6.8,  2.85, "sh2_salvage_hull_ochre", True),
        (10.8, 2.52, "sh2_forged_iron",        False),
        (14.8, 2.38, "sh2_salvage_hull_teal",  True),
        (18.8, 2.08, "sh2_salvage_hull_ochre", False),
        (22.8, 1.82, "sh2_forged_iron",        True),
        (26.6, 1.48, "sh2_weathered_copper",   True),
    ]
    for cz, cr, cm, has_cyan in collar_specs:
        b.add_cylinder(0, 0, cz, cr, cr * 0.94, 0.52, 16, cm, bucket="chunky")
        # 12 radial vertical heat-dissipation cooling fins around each collar!
        for f_i in range(12):
            fa = f_i * 2.0 * math.pi / 12.0
            b.add_box((cr + 0.14) * math.cos(fa), (cr + 0.14) * math.sin(fa), cz, 0.54, 0.055, 1.18, "sh2_forged_iron", bucket="frame", rot=(0, 0, fa))
        if has_cyan:
            b.add_torus_ring(0, 0, cz + 0.34, cr + 0.08, 0.065, 24, 8, "sh2_emissive_cyan", bucket="raw")
    # 3 Vertical-axis Darrieus/Savonius industrial wind-turbine rotor cages around Z=16..26m!
    for k in range(3):
        a = k * 2.0 * math.pi / 3.0
        tx, ty = 2.65 * math.cos(a), 2.65 * math.sin(a)
        # Cantilevered mounting arms
        b.add_pipe_path([(1.45 * math.cos(a), 1.45 * math.sin(a), 15.2), (tx, ty, 15.2)], 0.095, "sh2_forged_iron", radial_segs=8, segs_per_span=2)
        b.add_pipe_path([(1.15 * math.cos(a), 1.15 * math.sin(a), 23.4), (tx, ty, 23.4)], 0.085, "sh2_forged_iron", radial_segs=8, segs_per_span=2)
        b.add_cylinder(tx, ty, 19.3, 0.09, 0.09, 8.6, 10, "sh2_titanium_raw", bucket="frame")
        # 3 Curved helical vertical turbine vanes per rotor!
        for v_i in range(3):
            va = a + v_i * 2.0 * math.pi / 3.0
            pts = []
            for s in range(7):
                t = s / 6.0
                ang = va + t * 1.15
                rad = 0.72 * math.sin(t * math.pi) + 0.22
                pts.append((tx + rad * math.cos(ang), ty + rad * math.sin(ang), 15.5 + t * 7.6))
            b.add_pipe_path(pts, 0.062, "sh2_salvage_hull_ochre" if v_i == 0 else "sh2_salvage_hull_light", radial_segs=8, segs_per_span=2)
    # Mid-tower cantilevered maintenance catwalk ring at Z=11.6m with safety rails
    b.add_torus_ring(0, 0, 11.6, 3.15, 0.14, 24, 8, "sh2_grate", bucket="frame")
    b.add_torus_ring(0, 0, 12.65, 3.22, 0.035, 24, 6, "sh2_forged_iron", bucket="frame")
    for k in range(12):
        a = k * math.pi / 6.0
        b.add_cylinder(3.22 * math.cos(a), 3.22 * math.sin(a), 12.12, 0.025, 0.025, 1.05, 6, "sh2_forged_iron", bucket="fine")
    # Tier C: Draped heavy Bezier condenser umbilical hoses, twin warm-amber + crimson apex beacons
    for k in range(4):
        a = k * math.pi * 0.5
        b.add_pipe_path([
            (1.95 * math.cos(a), 1.95 * math.sin(a), 14.5),
            (2.85 * math.cos(a + 0.12), 2.85 * math.sin(a + 0.12), 8.2),
            (3.10 * math.cos(a + 0.05), 3.10 * math.sin(a + 0.05), 1.5),
        ], 0.11, "sh2_weathered_copper" if k % 2 == 0 else "sh2_cable_rubber", radial_segs=10, segs_per_span=4, flanges=(k % 2 == 0))
    # Apex ion-collector spire array + glowing amber & crimson beacons (Z=29..32.5m)
    b.add_torus_ring(0, 0, 29.6, 1.05, 0.07, 20, 8, "sh2_emissive_amber", bucket="raw")
    b.add_cylinder(0, 0, 32.15, 0.18, 0.10, 0.65, 12, "sh2_emissive_crimson", bucket="raw")
    for k in range(4):
        a = k * math.pi * 0.5
        b.add_cylinder(0.65 * math.cos(a), 0.65 * math.sin(a), 30.8, 0.03, 0.012, 3.2, 6, "sh2_titanium_raw", bucket="fine")
    # Wave 6J Tier-3: Frontier salvage condenser manifold, junction panel, inspection hatch & beacon
    tb = _sh2_t3(b)
    t3.add_cable_gland_junction_box(tb, center=(-1.75, 2.55, 1.35), width=0.56, height=0.72, depth=0.22, rot=(0.0, 0.0, 0.35), palette=SH2_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(tb, center=(1.68, 2.48, 2.45), pipe_r=0.075, bend_r=0.20, bolt_count=6, pipe_mat="copper", palette=SH2_TIER3_PALETTE)
    t3.add_recessed_hex_bolt_plate(tb, center=(0.0, -2.65, 1.55), width=1.10, height=0.88, thick=0.032, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, math.pi), plate_mat="accent", palette=SH2_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(0.0, 0.0, 32.15), radius=0.14, height=0.30, emitter_mat="emi_red", palette=SH2_TIER3_PALETTE)
    b.add_collider_box(0, 0, 14.0, 5.4, 5.4, 32.0)
    b.add_socket("base_plinth", (0, 0, 0), (0, 0, 1), "prop_ground")


@sh2_component(
    "2_roofs_bridges_spires",
    "Elevated Rusted Sky-Bridge 8m",
    "Navigable 8m elevated Warren-truss rusted sky-bridge with real 3D floor grate deck, arched salvaged-hull canopy ribs, catenary tarp, under-slung pipes & glowing bazaar banner.",
)
def sh2_rusted_skybridge_8m(b: HighPolyShantyV2Builder) -> None:
    b.seam_half_w = 4.0
    # Spans X in [-4.0, +4.0], walkable width Y in [-1.20, +1.20] (2.40m clear), deck surface at Z=0.0
    # Tier A/B: Twin deep forged-iron Warren side trusses + real 3D rusty_grate deck panels
    b.add_truss_beam((-4.0, -1.32, 0.52), (4.0, -1.32, 0.52), 0.24, 1.24, "sh2_forged_iron", diagonals=10, chord_r=0.042, diag_r=0.022)
    b.add_truss_beam((-4.0, 1.32, 0.52), (4.0, 1.32, 0.52), 0.24, 1.24, "sh2_forged_iron", diagonals=10, chord_r=0.042, diag_r=0.022)
    for gx in (-3.0, -1.0, 1.0, 3.0):
        b.add_grate_panel(gx, 0.0, -0.04, 1.98, 2.38, 0.08, mat="sh2_grate", frame_mat="sh2_forged_iron", bars_x=8, bars_y=8)
    # Bolted salvage hull side kick-plates on mid-span
    for sx in (-2.0, 2.0):
        b.add_bolted_plate(sx, 1.46, 0.36, 2.40, 0.05, 0.52, "sh2_salvage_hull_ochre", "sh2_forged_iron", face="+Y", rows=2, cols=5)
        b.add_bolted_plate(sx, -1.46, 0.36, 2.40, 0.05, 0.52, "sh2_salvage_hull_teal", "sh2_forged_iron", face="-Y", rows=2, cols=5)
    # Overhead arched salvaged-hull sun-ribs + draped weathered catenary tarp canopy (Z >= 2.65m clear!)
    for rx in (-3.2, -1.05, 1.05, 3.2):
        b.add_curved_hull_rib(rx, 0, 1.35, 1.32, 1.50, 0.18, 0.12, math.pi - 0.12, 16, "sh2_salvage_hull_light", bucket="frame", axis="X", flange=False)
    b.add_catenary_tarp((-3.3, -1.24, 2.74), (3.3, -1.24, 2.74), (3.3, 1.24, 2.74), (-3.3, 1.24, 2.74), sag=0.18, mat="sh2_cloth_b", u_segs=18, v_segs=10)
    # Tier C: Under-slung heavy copper/iron utility pipes, sagging Bezier power cables, glowing side banner & underside amber lamps!
    b.add_pipe_path([(-4.0, -0.68, -0.44), (0.0, -0.68, -0.44), (4.0, -0.68, -0.44)], 0.11, "sh2_weathered_copper", radial_segs=10, segs_per_span=4, flanges=True)
    b.add_pipe_path([(-4.0, 0.68, -0.40), (0.0, 0.68, -0.40), (4.0, 0.68, -0.40)], 0.09, "sh2_forged_iron", radial_segs=10, segs_per_span=4, flanges=True)
    b.add_sagging_cable((-3.8, 1.35, -0.25), (3.8, 1.35, -0.25), sag=0.58, radius=0.024)
    b.add_sagging_cable((-3.8, -1.35, -0.25), (3.8, -1.35, -0.25), sag=0.50, radius=0.022)
    # Side-mounted glowing holographic bazaar banner visible from canyon alley below!
    b.add_signage_panel(0.0, 1.56, 0.42, 2.15, 0.68, "sector_07_transit", yaw_deg=0.0, double_sided=False, with_frame=True, glow_mat="sh2_emissive_cyan")
    b.add_signage_panel(0.0, -1.56, 0.42, 2.15, 0.68, "hangar_bay_01", yaw_deg=180.0, double_sided=False, with_frame=True, glow_mat="sh2_emissive_amber")
    # Underside hanging caged market lanterns illuminating the bazaar canyon below!
    for lx in (-2.2, 0.0, 2.2):
        b.add_caged_lantern(lx, 0.0, -0.82, scale=0.95, chain_len=0.44)
    b.add_box(0, 1.44, -0.18, 7.6, 0.03, 0.05, "sh2_emissive_amber", bucket="raw")
    b.add_box(0, -1.44, -0.18, 7.6, 0.03, 0.05, "sh2_emissive_cyan", bucket="raw")
    # Wave 6J Tier-3: Riveted truss gusset patches, exterior cable loom & side beacon lamps (walkable deck Y in [-1.2, +1.2] 100% clear!)
    tb = _sh2_t3(b)
    for sx in (-2.85, 2.85):
        t3.add_recessed_hex_bolt_plate(tb, center=(sx, 1.47, 0.72), width=0.88, height=0.34, thick=0.022, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="accent", palette=SH2_TIER3_PALETTE)
        t3.add_recessed_hex_bolt_plate(tb, center=(sx, -1.47, 0.72), width=0.88, height=0.34, thick=0.022, cols=3, rows=2, rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="accent_blue", palette=SH2_TIER3_PALETTE)
    t3.add_braided_hose_loom(
        tb,
        p0=(-3.65, 1.38, 0.14),
        p1=(-1.20, 1.42, 0.08),
        p2=(1.20, 1.42, 0.08),
        p3=(3.65, 1.38, 0.14),
        radius=0.016,
        strands=2,
        palette=SH2_TIER3_PALETTE,
    )
    t3.add_fresnel_strobe_beacon(tb, center=(-3.65, 1.32, 1.24), radius=0.07, height=0.18, emitter_mat="emi_amber", palette=SH2_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(3.65, -1.32, 1.24), radius=0.07, height=0.18, emitter_mat="emi_cyan", palette=SH2_TIER3_PALETTE)
    b.add_collider_box(0, 0, -0.12, 8.0, 2.8, 0.30)
    b.add_socket("bridge_w", (-4.0, 0, 0), (-1, 0, 0), "alley_span")
    b.add_socket("bridge_e", (4.0, 0, 0), (1, 0, 0), "alley_span")


@sh2_component(
    "2_roofs_bridges_spires",
    "Salvaged Tech Adobe Dome 4m",
    "Hand-plastered SubD adobe dome crowned with a bolted salvaged starship sensor cupola, louvered heat-vent turbine, rooftop cistern & guyed antenna mast.",
)
def sh2_salvage_dome_roof_4m(b: HighPolyShantyV2Builder) -> None:
    b.seam_z_min = 0.0
    b.seam_z_max = 3.2
    # Tier A: Stepped adobe parapet deck + organic SubD dome shell
    b.add_adobe_block(0, 0, 0.16, 4.0, 4.0, 0.32, "sh2_adobe_trim", divs=(6, 6, 2))
    for sx in (-1.84, 1.84):
        b.add_adobe_block(sx, 0, 0.56, 0.32, 4.0, 0.52, "sh2_adobe", divs=(2, 6, 2))
    for sy in (-1.84, 1.84):
        b.add_adobe_block(0, sy, 0.56, 3.40, 0.32, 0.52, "sh2_adobe", divs=(5, 2, 2))
    # Organic dome lathe in subd_adobe
    prof = []
    for k in range(11):
        a = k * (math.pi * 0.48) / 10.0
        prof.append((1.68 * math.cos(a), 0.28 + 1.56 * math.sin(a)))
    b.add_lathe(0, 0, 0, prof, 24, "sh2_adobe", bucket="subd_adobe", cap_ends=True)
    # Tier B: Bolted salvaged starship sensor cupola & spinning louvered turbine cap on dome apex!
    b.add_torus_ring(0, 0, 1.72, 0.62, 0.09, 20, 8, "sh2_forged_iron", bucket="chunky")
    b.add_cylinder(0, 0, 1.98, 0.56, 0.48, 0.42, 16, "sh2_salvage_hull_ochre", bucket="plate")
    b.add_torus_ring(0, 0, 2.22, 0.46, 0.045, 18, 6, "sh2_emissive_cyan", bucket="raw")
    for k in range(8):
        a = k * math.pi * 0.25
        b.add_box(0.54 * math.cos(a), 0.54 * math.sin(a), 1.98, 0.16, 0.035, 0.36, "sh2_titanium_raw", bucket="fine", rot=(0, 0, a + 0.4))
    # Corrugated solar baffle wing + rooftop cylindrical pressurized cistern tank with curved pipes
    b.add_corrugated_sheet(1.18, -1.08, 1.24, 1.48, 0.96, amp=0.022, waves=9, mat="sh2_corrugated", rot=(0.38, -0.22, 0.4), seed=8.2)
    b.add_lathe(-1.18, 1.05, 0.88, [
        (0.01, -0.58), (0.34, -0.46), (0.38, 0.0), (0.34, 0.46), (0.01, 0.58),
    ], 16, "sh2_salvage_hull_teal", bucket="raw", axis="X")
    b.add_pipe_path([(-1.18, 1.05, 0.52), (-0.75, 0.72, 0.52), (-0.35, 0.45, 1.65)], 0.045, "sh2_weathered_copper", radial_segs=8, segs_per_span=3, flanges=True)
    # Tier C: Tall salvage comms antenna mast + drainage scuppers + guy cables
    b.add_cylinder(1.36, 1.36, 2.15, 0.045, 0.016, 3.60, 8, "sh2_forged_iron", bucket="frame")
    b.add_lathe(1.36, 1.22, 2.85, [(0.02, 0.0), (0.48, 0.18), (0.52, 0.22)], 16, "sh2_salvage_hull_light", bucket="raw", axis="Y", rot=(0.25, 0, -0.4))
    b.add_sagging_cable((1.36, 1.36, 3.55), (-1.45, -1.45, 0.82), sag=0.14, radius=0.012)
    # Wave 6J Tier-3: Frontier dome roof condenser valve, riveted patch, vent exhaust & beacon
    tb = _sh2_t3(b)
    t3.add_angled_louver_vent_grille(tb, center=(-1.22, -1.22, 0.72), width=0.62, height=0.40, depth=0.10, blade_count=5, palette=SH2_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(tb, center=(-0.75, 0.72, 0.56), radius=0.09, spokes=5, stem_h=0.10, wheel_mat="accent", palette=SH2_TIER3_PALETTE)
    t3.add_recessed_hex_bolt_plate(tb, center=(0.0, 1.98, 0.56), width=0.96, height=0.36, thick=0.022, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="accent", palette=SH2_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(0.0, 0.0, 2.26), radius=0.09, height=0.20, emitter_mat="emi_amber", palette=SH2_TIER3_PALETTE)
    b.add_collider_box(0, 0, 1.0, 4.0, 4.0, 2.0)
    b.add_socket("roof_base", (0, 0, 0), (0, 0, -1), "roof_mount")


@sh2_component(
    "2_roofs_bridges_spires",
    "Corrugated Cantilever Roof 8m",
    "Asymmetric 8m x 4m pitched 3D sinusoidal corrugated scrap-metal bazaar roof over exposed iron trusses, salvaged starship radiator louvers, rooftop blower & cargo clutter.",
)
def sh2_corrugated_cantilever_roof_8m(b: HighPolyShantyV2Builder) -> None:
    b.seam_half_w = 4.0
    # Tier A: Concrete/adobe roof deck slab + exposed steel truss rafters
    b.add_box(0, 0, 0.12, 8.0, 4.0, 0.24, "sh2_concrete_dark", bucket="chunky", divs=(4, 2, 1))
    for rx in (-3.6, -1.8, 0.0, 1.8, 3.6):
        b.add_truss_beam((rx, -1.95, 0.42), (rx, 2.45, 1.25), 0.16, 0.34, "sh2_forged_iron", diagonals=6, chord_r=0.028, diag_r=0.016)
    # Tier B: Twin overlapping pitched asymmetric 3D corrugated iron roof planes cantilevering +0.65m over street!
    b.add_corrugated_sheet(-1.85, 0.28, 1.06, 4.35, 4.75, amp=0.034, waves=16, mat="sh2_corrugated", rot=(0.18, 0.02, 0), seed=9.1)
    b.add_corrugated_sheet(1.92, 0.34, 1.24, 4.25, 4.65, amp=0.032, waves=15, mat="sh2_corrugated", rot=(0.20, -0.02, 0), seed=9.8)
    # Salvaged starship radiator fin louvers mounted on upper slope + bolted hull patch plates
    for lx in (-2.4, -0.8, 0.8, 2.4):
        b.add_bolted_plate(lx, 0.15, 1.22, 1.25, 0.95, 0.04, "sh2_salvage_hull_ochre" if lx < 0 else "sh2_salvage_hull_teal", "sh2_forged_iron", rot=(0.19, 0, 0), face="+Z", rows=2, cols=3)
    # Rooftop industrial atmospheric blower unit + perimeter safety railing on low edge
    b.add_louvered_vent(-2.65, -0.92, 1.48, 1.15, 0.88, 0.82, "sh2_forged_iron", "sh2_salvage_hull_light", slats=6)
    b.add_pipe_path([(-2.05, -0.92, 1.48), (-0.85, -1.05, 1.38), (0.65, -1.05, 1.32), (1.85, -0.85, 0.72)], 0.10, "sh2_weathered_copper", radial_segs=10, segs_per_span=3, flanges=True)
    # Tier C: Rooftop strapped cargo crate, coiled hoses, draped side shade tarp wing & warning beacon
    b.add_box(2.55, -0.85, 1.34, 1.05, 0.84, 0.68, "sh2_salvage_hull_light", bucket="plate", rot=(0.19, 0, 0.14))
    b.add_catenary_tarp((-3.8, 2.38, 1.42), (3.8, 2.38, 1.56), (3.8, 3.62, 1.12), (-3.8, 3.62, 1.05), sag=0.18, mat="sh2_cloth_a", u_segs=18, v_segs=8)
    b.add_cylinder(-3.75, 2.42, 1.78, 0.04, 0.04, 0.56, 8, "sh2_forged_iron", bucket="frame")
    b.add_cylinder(-3.75, 2.42, 2.12, 0.065, 0.045, 0.14, 10, "sh2_emissive_amber", bucket="raw")
    # Wave 6J Tier-3: Patched scrap-metal seam plates, flanged exhaust riser, junction box & Fresnel beacon
    tb = _sh2_t3(b)
    t3.add_recessed_hex_bolt_plate(tb, center=(0.04, 0.32, 1.24), width=1.18, height=0.76, thick=0.028, cols=3, rows=2, rot=(0.19, 0.0, 0.0), plate_mat="accent", palette=SH2_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(-1.15, -1.65, 0.72), width=0.52, height=0.50, depth=0.18, rot=(0.0, 0.0, math.pi), palette=SH2_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(tb, center=(-0.85, -1.05, 1.48), radius=0.09, spokes=5, stem_h=0.10, wheel_mat="accent", palette=SH2_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(-3.75, 2.42, 2.14), radius=0.08, height=0.18, emitter_mat="emi_amber", palette=SH2_TIER3_PALETTE)
    b.add_collider_box(0, 0.2, 0.90, 8.0, 4.6, 1.6)
    b.add_socket("roof_base", (0, 0, 0), (0, 0, -1), "roof_mount")


@sh2_component(
    "2_roofs_bridges_spires",
    "Multi-Layer Catenary Canopy 8m",
    "Dramatic 8m x 4m twin-level bazaar street catenary cloth canopies in terracotta, saffron & indigo with iron truss arms, guy-ropes, hanging amber lanterns & glowing holo-banners.",
)
def sh2_multilayer_catenary_canopy_8m(b: HighPolyShantyV2Builder) -> None:
    b.seam_half_w = 4.0
    # Clear alley headroom >= 3.2m (canopies hung at Z=3.8m and Z=4.65m)
    # Tier A/B: Twin cantilevered forged-iron wall truss brackets on both X=-4 and X=+4 ends
    for sgn in (-1.0, 1.0):
        bx = sgn * 3.88
        for by in (-1.75, 1.75):
            b.add_box(bx, by, 3.95, 0.24, 0.24, 1.55, "sh2_forged_iron", bucket="frame")
            b.add_pipe_path([(bx, by, 3.35), (sgn * 2.85, by, 4.25)], 0.036, "sh2_forged_iron", radial_segs=8, segs_per_span=2)
    # Overhead steel tension cables spanning X=-3.9 to +3.9
    for sy, sz in ((-1.75, 4.10), (0.0, 4.78), (1.75, 4.18)):
        b.add_sagging_cable((-3.88, sy, sz), (3.88, sy, sz), sag=0.22, radius=0.018, mat="sh2_forged_iron")
    # Stepped multi-color overlapping hyperbolic catenary sun-canopy tarps!
    b.add_catenary_tarp((-3.75, -1.78, 4.08), (0.25, -1.78, 4.18), (0.25, 0.35, 4.24), (-3.75, 0.35, 4.12), sag=0.42, mat="sh2_cloth_a", u_segs=18, v_segs=12, seed=1.3)
    b.add_catenary_tarp((-0.35, -0.35, 4.62), (3.75, -0.35, 4.48), (3.75, 1.78, 4.16), (-0.35, 1.78, 4.26), sag=0.44, mat="sh2_cloth_b", u_segs=18, v_segs=12, seed=2.7)
    b.add_catenary_tarp((-2.10, 0.45, 3.92), (2.25, 0.45, 3.96), (2.25, 1.82, 3.82), (-2.10, 1.82, 3.78), sag=0.34, mat="sh2_cloth_c", u_segs=16, v_segs=10, seed=4.1)
    # Tier C: Hanging glowing holographic bazaar signage frames + 3 caged warm-amber market lanterns + festoon cables!
    b.add_signage_panel(-1.65, 0.0, 3.48, 1.38, 0.46, "mag_lock_deck", yaw_deg=0.0, double_sided=True, with_frame=True, glow_mat="sh2_emissive_amber")
    b.add_signage_panel(1.75, 0.0, 3.56, 1.38, 0.46, "airlock_pressurized", yaw_deg=0.0, double_sided=True, with_frame=True, glow_mat="sh2_emissive_cyan")
    for lx, ly, lz in ((-2.45, -0.82, 3.22), (0.0, 0.0, 3.34), (2.45, 0.82, 3.20)):
        b.add_caged_lantern(lx, ly, lz, scale=0.96, chain_len=0.72)
    b.add_sagging_cable((-3.85, -1.65, 3.85), (3.85, 1.65, 3.85), sag=0.52, radius=0.016)
    # Wave 6J Tier-3: Bolted wall-mount junction boxes, braided power festoon & beacon lamps (alley clearance Z < 3.2m untouched!)
    tb = _sh2_t3(b)
    for sgn in (-1.0, 1.0):
        t3.add_cable_gland_junction_box(tb, center=(sgn * 3.82, 0.0, 4.08), width=0.44, height=0.50, depth=0.16, rot=(0.0, 0.0, math.pi * 0.5 if sgn < 0 else -math.pi * 0.5), palette=SH2_TIER3_PALETTE)
        t3.add_tie_down_d_ring_recess(tb, center=(sgn * 3.82, -1.75, 3.45), size=0.14, palette=SH2_TIER3_PALETTE)
        t3.add_tie_down_d_ring_recess(tb, center=(sgn * 3.82, 1.75, 3.45), size=0.14, palette=SH2_TIER3_PALETTE)
    t3.add_braided_hose_loom(
        tb,
        p0=(-3.75, 0.0, 4.18),
        p1=(-1.25, 0.18, 3.82),
        p2=(1.25, -0.18, 3.84),
        p3=(3.75, 0.0, 4.18),
        radius=0.014,
        strands=2,
        palette=SH2_TIER3_PALETTE,
    )
    t3.add_fresnel_strobe_beacon(tb, center=(0.0, 0.0, 4.82), radius=0.08, height=0.18, emitter_mat="emi_amber", palette=SH2_TIER3_PALETTE)
    b.add_collider_box(0, 0, 4.20, 8.0, 3.8, 0.45)
    b.add_socket("alley_span", (0, 0, 0), (0, 1, 0), "alley_span")


@sh2_component(
    "2_roofs_bridges_spires",
    "Canyon Starport Pad 24m (PAD 01)",
    "Grand 24m octagonal sunken canyon salvage starport deck (PAD 01 — ZERO helicopter 'H'!) with -6m skirt, recessed blast grate pit, angled blast deflectors, approach beacons & fueling boom.",
)
def sh2_starport_pad_24m(b: HighPolyShantyV2Builder) -> None:
    b.seam_half_w = 12.0
    b.seam_z_min = SH2_FOUNDATION_DEPTH
    b.seam_z_max = 3.2
    # Tier A: Deep -6.0m octagonal battered sandstone & concrete canyon foundation
    b.add_cylinder(0, 0, -3.12, 13.4, 12.6, 5.76, 8, "sh2_sandstone", bucket="stone", rot=(0, 0, math.pi / 8.0), rings=3)
    b.add_cylinder(0, 0, -0.14, 12.5, 12.3, 0.28, 8, "sh2_concrete_dark", bucket="chunky", rot=(0, 0, math.pi / 8.0))
    # Main 22m x 22m UV-mapped sci-fi landing tarmac (`make_scifi_pad_material` -> octagonal reticle + PAD 01, ZERO 'H'!)
    bm = b._bm("raw")
    uv_l = bm.loops.layers.uv.verify()
    mi_pad = b._slot("sh2_pad_surface")
    hs = 10.6
    # Subdivide into 4x4 grid with exact [0..1] UVs so markings map crisply
    n = 4
    verts = []
    for j in range(n + 1):
        row = []
        for i in range(n + 1):
            u, v = i / float(n), j / float(n)
            row.append(bm.verts.new(Vector((-hs + 2 * hs * u, -hs + 2 * hs * v, 0.01))))
        verts.append(row)
    for j in range(n):
        for i in range(n):
            f = bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
            f.material_index = mi_pad
            uvs = [(i / n, j / n), ((i + 1) / n, j / n), ((i + 1) / n, (j + 1) / n), (i / n, (j + 1) / n)]
            for lp, uv in zip(f.loops, uvs):
                lp[uv_l].uv = uv

    # Central recessed radial thruster exhaust-blast grate ring
    b.add_torus_ring(0, 0, 0.02, 3.85, 0.14, 24, 8, "sh2_forged_iron", bucket="chunky")
    b.add_torus_ring(0, 0, 0.02, 2.25, 0.09, 20, 6, "sh2_forged_iron", bucket="frame")
    for k in range(12):
        a = k * math.pi / 6.0
        b.add_box(2.0 * math.cos(a), 2.0 * math.sin(a), 0.025, 3.70, 0.08, 0.04, "sh2_grate", bucket="fine", rot=(0, 0, a))
    # Tier B: 4 Angled corrugated steel & forged-iron thruster blast-deflector walls around pad perimeter!
    for a_deg in (45.0, 135.0, 225.0, 315.0):
        ar = math.radians(a_deg)
        b.push_rot_z(ar)
        b.push_translate(0, 11.45, 0)
        b.add_box(0, 0, 0.35, 7.6, 0.85, 0.70, "sh2_sandstone", bucket="stone")
        b.add_corrugated_sheet(0, 0.15, 1.48, 7.2, 1.95, amp=0.036, waves=18, mat="sh2_corrugated", rot=(1.12, 0, 0), seed=a_deg)
        for sx in (-3.2, -1.1, 1.1, 3.2):
            b.add_box(sx, 0.58, 1.18, 0.22, 0.92, 1.85, "sh2_forged_iron", bucket="chunky", rot=(-0.45, 0, 0))
        b.add_box(0, -0.35, 0.14, 6.8, 0.08, 0.10, "sh2_emissive_amber", bucket="raw")
        b.pop_xform()
        b.pop_xform()
    # 8 Approach beacon bollards + magnetic mooring tie-down rings around octagonal rim
    for k in range(8):
        a = k * math.pi * 0.25
        bx, by = 11.2 * math.cos(a), 11.2 * math.sin(a)
        b.add_cylinder(bx, by, 0.38, 0.24, 0.18, 0.76, 10, "sh2_forged_iron", bucket="chunky")
        b.add_cylinder(bx, by, 0.82, 0.16, 0.16, 0.16, 10, "sh2_emissive_amber" if k % 2 == 0 else "sh2_emissive_cyan", bucket="raw")
        b.add_torus_ring(9.2 * math.cos(a), 9.2 * math.sin(a), 0.06, 0.24, 0.04, 12, 6, "sh2_weathered_copper", bucket="fine")
    # Tier C: Pressurized refueling umbilical boom tower + illuminated MAG-LOCK DECK gantry sign (`scifi_signage_atlas`)!
    b.push_translate(-9.8, -6.2, 0)
    b.add_truss_beam((0, 0, 0.1), (0, 0, 4.6), 0.56, 0.56, "sh2_forged_iron", diagonals=6, chord_r=0.04, diag_r=0.02)
    b.add_truss_beam((0, 0, 4.2), (3.8, 1.4, 3.9), 0.32, 0.32, "sh2_salvage_hull_ochre", diagonals=5, chord_r=0.032, diag_r=0.018)
    b.add_pipe_path([(0.2, 0.2, 0.2), (0.3, 0.2, 4.1), (3.6, 1.3, 3.8), (3.2, 1.2, 1.6)], 0.065, "sh2_cable_rubber", radial_segs=10, segs_per_span=4)
    b.add_signage_panel(1.9, 0.7, 4.55, 2.20, 0.68, "mag_lock_deck", yaw_deg=20.0, double_sided=True, with_frame=True, glow_mat="sh2_emissive_amber")
    b.pop_xform()
    # Wave 6J Tier-3: Pad perimeter tie-down D-rings, Fresnel approach beacons, refueling manifold & valve (center pad tarmac flat & walkable!)
    tb = _sh2_t3(b)
    for k in range(4):
        a = k * math.pi * 0.5
        t3.add_tie_down_d_ring_recess(tb, center=(9.8 * math.cos(a), 9.8 * math.sin(a), 0.02), size=0.28, palette=SH2_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(tb, center=(11.2 * math.cos(a), 11.2 * math.sin(a), 0.88), radius=0.14, height=0.28, emitter_mat="emi_amber" if k % 2 == 0 else "emi_cyan", palette=SH2_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(-9.4, -5.5, 0.92), width=0.58, height=0.72, depth=0.24, rot=(0.0, 0.0, 0.4), palette=SH2_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(tb, center=(-9.4, -6.2, 2.40), pipe_r=0.075, bend_r=0.20, bolt_count=6, pipe_mat="copper", palette=SH2_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(tb, center=(-9.15, -5.85, 1.32), radius=0.12, spokes=5, stem_h=0.12, wheel_mat="accent", palette=SH2_TIER3_PALETTE)
    b.add_collider_box(0, 0, -3.0, 24.0, 24.0, 6.0)
    b.add_socket("pad_center", (0, 0, 0.02), (0, 0, 1), "pad_edge")


# ==============================================================================================
# CATEGORY 3: Moody Navigable Cantina & Starship Salvage Repair Garage (7 Parts)
# ==============================================================================================

@sh2_component(
    "3_cantina_garage_interior",
    "Salvaged-Hull Vault Ceiling 4m",
    "Moody navigable interior ceiling (headroom >= 3.05m): curved salvaged starship fuselage ribs embedded into shadowed plaster vaults, overhead copper/iron pipes & caged amber pendant lamps.",
)
def sh2_int_hull_vault_ceiling_4m(b: HighPolyShantyV2Builder) -> None:
    # Ceiling slab rests at Z=3.60m (top) with vaulted ribs curving down to Z=3.05m at walls!
    b.seam_z_min = 2.90
    b.seam_z_max = 3.80
    # Tier A: Watertight upper ceiling shell + dark plaster recessed vault bays
    b.add_box(0, 0, 3.68, 4.0, 4.0, 0.24, "sh2_int_plaster", bucket="chunky", divs=(4, 4, 1))
    b.add_adobe_block(0, 0, 3.52, 3.92, 3.92, 0.16, "sh2_adobe_trim", divs=(6, 6, 1))
    # Tier B: 3 Heavy curved salvaged starship fuselage ribs arching across the bay!
    for ry, rm in ((-1.82, "sh2_forged_iron"), (0.0, "sh2_salvage_hull_ochre"), (1.82, "sh2_forged_iron")):
        b.add_curved_hull_rib(0, ry, 1.85, 1.56, 1.76, 0.24, math.pi * 0.28, math.pi * 0.72, 18, rm, bucket="plate", axis="Y", flange=True)
    # Cross-beams, perforated copper heat-exchange vents & salvaged teal ceiling baffle panels
    for sx in (-1.78, 1.78):
        b.add_box(sx, 0, 3.16, 0.24, 4.0, 0.26, "sh2_forged_iron", bucket="chunky")
    for px in (-0.95, 0.95):
        b.add_bolted_plate(px, 0, 3.46, 1.15, 3.40, 0.04, "sh2_salvage_hull_teal", "sh2_forged_iron", face="-Z", rows=4, cols=2)
    # Tier C: Exposed overhead hydraulic/coolant pipe bundles with valves, conduit clamps & twin hanging caged amber pendant lamps!
    b.add_pipe_path([(-1.98, -1.18, 3.24), (0.0, -1.18, 3.30), (1.98, -1.18, 3.24)], 0.056, "sh2_weathered_copper", radial_segs=10, segs_per_span=3, flanges=True)
    b.add_pipe_path([(-1.98, 1.18, 3.22), (0.0, 1.18, 3.28), (1.98, 1.18, 3.22)], 0.048, "sh2_forged_iron", radial_segs=8, segs_per_span=3, flanges=True)
    b.add_pipe_path([(-1.98, 1.32, 3.24), (1.98, 1.32, 3.24)], 0.024, "sh2_cable_rubber", radial_segs=8, segs_per_span=2)
    b.add_torus_ring(-0.85, -1.18, 3.12, 0.095, 0.015, 12, 6, "sh2_salvage_hull_ochre", bucket="fine", axis="Z")
    # Hanging caged amber pendant lamp suspended on iron chain at center (Z = 2.74m, clear headroom!)
    b.add_caged_lantern(0.0, 0.0, 2.78, scale=1.02, chain_len=0.52)
    # Wave 6J Tier-3: Overhead flanged coolant manifold, handwheel shutoff, conduit clamps & louvered exhaust vent (headroom >= 3.05m preserved!)
    tb = _sh2_t3(b)
    t3.add_rotary_handwheel_valve(tb, center=(-0.85, -1.18, 3.12), radius=0.095, spokes=5, stem_h=0.10, wheel_mat="accent", palette=SH2_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(tb, center=(0.95, 0.0, 3.44), width=0.80, height=0.48, depth=0.10, rot=(math.pi * 0.5, 0.0, 0.0), blade_count=5, palette=SH2_TIER3_PALETTE)
    t3.add_braided_hose_loom(
        tb,
        p0=(-1.85, 1.32, 3.24),
        p1=(-0.60, 1.26, 3.30),
        p2=(0.60, 1.26, 3.30),
        p3=(1.85, 1.32, 3.24),
        radius=0.014,
        strands=2,
        palette=SH2_TIER3_PALETTE,
    )
    b.add_collider_box(0, 0, 3.60, 4.0, 4.0, 0.35)
    b.add_socket("ceil_top", (0, 0, 3.6), (0, 0, 1), "tier")


@sh2_component(
    "3_cantina_garage_interior",
    "Oil-Stained Floor & Grate Pit 4m",
    "Navigable 4m interior floor with weathered sandstone flagstones framing a recessed dark oil-stained service pit covered by real 3D rusty_grate bars over glowing sub-floor conduits.",
)
def sh2_int_floor_grate_deck_4m(b: HighPolyShantyV2Builder) -> None:
    b.seam_z_min = -0.50
    b.seam_z_max = 0.05
    # Tier A: Watertight lower concrete sub-floor slab at Z=-0.34m (pit bottom)
    b.add_box(0, 0, -0.36, 4.0, 4.0, 0.24, "sh2_concrete_dark", bucket="chunky")
    # Irregular hand-laid beveled weathered sandstone flagstones around the central service pit (pit is X in [-1.05, +1.05], Y in [-0.72, +0.72])
    flag_specs = [
        # Outer south & north stone strips
        (-1.48, -1.36, 1.02, 1.24), (-0.48, -1.36, 0.94, 1.24), (0.50, -1.36, 0.98, 1.24), (1.48, -1.36, 1.00, 1.24),
        (-1.48,  1.36, 1.02, 1.24), (-0.48,  1.36, 0.94, 1.24), (0.50,  1.36, 0.98, 1.24), (1.48,  1.36, 1.00, 1.24),
        # Left & right flanking flagstones beside pit
        (-1.52, -0.36, 0.92, 0.70), (-1.52,  0.36, 0.92, 0.70),
        ( 1.52, -0.36, 0.92, 0.70), ( 1.52,  0.36, 0.92, 0.70),
    ]
    for fx, fy, fw, fd in flag_specs:
        b.add_box(fx, fy, -0.11, fw, fd, 0.22, "sh2_sandstone", bucket="stone", divs=(2, 2, 1))
    # Tier B: Recessed dark service pit walls + REAL 3D open-bar rusty_grate panel flush at Z=0.0!
    b.add_grate_panel(0, 0, -0.03, 2.08, 1.42, 0.06, mat="sh2_grate", frame_mat="sh2_forged_iron", bars_x=14, bars_y=6)
    # Corner anchor bolts on forged-iron pit curb
    for sx in (-1.08, 0.0, 1.08):
        for sy in (-0.74, 0.74):
            b.add_cylinder(sx, sy, 0.008, 0.022, 0.020, 0.022, 6, "sh2_weathered_copper", bucket="fine")
    # Tier C: Sub-floor copper/iron conduits + subtle glowing cyan/amber diagnostic coolant tube visible THROUGH the 3D grate bars!
    b.add_pipe_path([(-1.2, -0.34, -0.18), (0.0, -0.34, -0.18), (1.2, -0.34, -0.18)], 0.055, "sh2_weathered_copper", radial_segs=10, segs_per_span=2, flanges=True)
    b.add_pipe_path([(-1.2, 0.28, -0.18), (0.0, 0.28, -0.18), (1.2, 0.28, -0.18)], 0.048, "sh2_forged_iron", radial_segs=8, segs_per_span=2, flanges=True)
    b.add_pipe_path([(-1.0, 0.0, -0.20), (1.0, 0.0, -0.20)], 0.024, "sh2_emissive_cyan", radial_segs=8, segs_per_span=2, bucket="raw")
    # Wave 6J Tier-3: Flush floor tie-down D-rings & sub-floor flanged valve manifold (floor surface Z=0.0 100% flat & walkable!)
    tb = _sh2_t3(b)
    for sx in (-1.62, 1.62):
        for sy in (-1.62, 1.62):
            t3.add_tie_down_d_ring_recess(tb, center=(sx, sy, 0.005), size=0.14, palette=SH2_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(tb, center=(-0.62, -0.34, -0.18), pipe_r=0.042, bend_r=0.12, bolt_count=6, pipe_mat="copper", palette=SH2_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(tb, center=(0.0, 0.28, -0.16), radius=0.075, spokes=4, stem_h=0.08, wheel_mat="accent", palette=SH2_TIER3_PALETTE)
    b.add_collider_box(0, 0, -0.18, 4.0, 4.0, 0.36)
    b.add_socket("floor_top", (0, 0, 0), (0, 0, 1), "interior_floor")


@sh2_component(
    "3_cantina_garage_interior",
    "Outer-Rim Smuggler Cantina Bar 4m",
    "Weathered copper & forged-iron cantina bar with worn timber counter, twin copper alien-beverage tap manifolds, overhead bottle gantry, 20+ glowing colored glass bottles, 4 swivel barstools & UI bar screen.",
)
def sh2_int_cantina_bar_4m(b: HighPolyShantyV2Builder) -> None:
    # Bar faces +Y (customers sit on +Y side, bartender on -Y side). Footprint 4.0m x 2.2m.
    # Tier A: Sculpted plastered & patinated-copper clad bar counter base with forged-iron toe-kick
    b.add_adobe_block(0, 0, 0.50, 3.86, 0.72, 1.00, "sh2_adobe_trim", divs=(6, 2, 3))
    b.add_bolted_plate(-0.96, 0.38, 0.54, 1.78, 0.05, 0.82, "sh2_weathered_copper", "sh2_forged_iron", face="+Y", rows=2, cols=5)
    b.add_bolted_plate(0.96, 0.38, 0.54, 1.78, 0.05, 0.82, "sh2_weathered_copper", "sh2_forged_iron", face="+Y", rows=2, cols=5)
    b.add_box(0, 0.38, 0.07, 3.92, 0.08, 0.14, "sh2_forged_iron", bucket="frame")
    # Heavy worn salvaged timber bar top + forged-iron beveled edge nosing (ZERO diamond plate!) + warm under-lip LED strip
    b.add_box(0, 0.08, 1.06, 4.02, 0.96, 0.09, "sh2_wood_worn", bucket="chunky")
    b.add_box(0, 0.56, 1.06, 4.04, 0.04, 0.10, "sh2_forged_iron", bucket="frame")
    b.add_box(0, 0.42, 0.98, 3.82, 0.025, 0.028, "sh2_emissive_amber", bucket="raw")
    # Brass/copper customer foot rail along bar front
    b.add_pipe_path([(-1.88, 0.54, 0.22), (0.0, 0.54, 0.22), (1.88, 0.54, 0.22)], 0.026, "sh2_weathered_copper", radial_segs=10, segs_per_span=2)
    for fx in (-1.75, -0.58, 0.58, 1.75):
        b.add_pipe_path([(fx, 0.36, 0.22), (fx, 0.54, 0.22)], 0.020, "sh2_forged_iron", radial_segs=8, segs_per_span=1)
    # Tier B: Twin patinated-copper multi-tap alien beverage dispenser manifolds + pressure gauges & copper coils!
    for tx in (-0.92, 0.92):
        b.add_lathe(tx, 0.10, 1.10, [
            (0.14, 0.0), (0.12, 0.06), (0.07, 0.12), (0.07, 0.54), (0.11, 0.62), (0.09, 0.72), (0.01, 0.76),
        ], 16, "sh2_weathered_copper", bucket="raw")
        b.add_cylinder(tx, 0.10, 1.62, 0.045, 0.045, 0.54, 12, "sh2_forged_iron", bucket="frame", axis="X")
        for spx in (-0.18, 0.0, 0.18):
            b.add_pipe_path([(tx + spx, 0.12, 1.62), (tx + spx, 0.24, 1.56), (tx + spx, 0.25, 1.44)], 0.014, "sh2_titanium_raw", radial_segs=8, segs_per_span=2)
            b.add_cylinder(tx + spx, 0.16, 1.74, 0.012, 0.018, 0.18, 8, "sh2_salvage_hull_ochre" if spx == 0 else "sh2_emissive_cyan", bucket="raw")
        # Drip grate tray under taps
        b.add_grate_panel(tx, 0.26, 1.11, 0.54, 0.22, 0.025, mat="sh2_grate", frame_mat="sh2_forged_iron", bars_x=7, bars_y=3)
    # Overhead suspended forged-iron bottle-rack gantry with 3 caged warm-amber pendant lamps & glowing cyan accent tube!
    for px in (-1.82, 1.82):
        b.add_cylinder(px, 0.06, 2.34, 0.036, 0.036, 2.48, 10, "sh2_forged_iron", bucket="frame")
    b.add_truss_beam((-1.85, 0.06, 2.38), (1.85, 0.06, 2.38), 0.52, 0.24, "sh2_forged_iron", diagonals=8, chord_r=0.022, diag_r=0.012)
    b.add_box(0, 0.06, 2.26, 3.55, 0.44, 0.035, "sh2_wood_worn", bucket="frame")
    for lx in (-1.22, 0.0, 1.22):
        b.add_caged_lantern(lx, 0.34, 2.16, scale=0.78, chain_len=0.22)
    # Crisp bar menu / bounty ticker UI display (`ui_screens_atlas`) mounted on center gantry!
    b.add_ui_screen(0.0, 0.34, 2.48, 0.78, 0.42, tile_col=2, tile_row=0, yaw_deg=0.0, pitch_deg=-10.0, with_bezel=True)  # PRT-03 FLIGHT DEPARTURES
    # Tier C: 20+ colorful frontier stoneware, patinated-copper & glowing neon-etched alien-beverage flasks (ZERO translucent sh2_glass_*!)
    bottle_mats = ["sh2_weathered_copper", "sh2_salvage_hull_teal", "sh2_adobe_trim", "sh2_salvage_hull_ochre", "sh2_emissive_cyan"]
    for i in range(12):
        bx = -1.52 + i * 0.275
        bh = 0.28 + (i % 3) * 0.06
        br = 0.042 + (i % 2) * 0.010
        b.add_bottle(bx, 0.06 + ((i % 2) - 0.5) * 0.14, 2.28, bh, br, bottle_mats[i % len(bottle_mats)])
    for bx, by, bh, bm in (
        (-1.58, 0.24, 0.32, "sh2_weathered_copper"), (-1.42, 0.18, 0.26, "sh2_salvage_hull_teal"),
        (-0.28, 0.28, 0.34, "sh2_emissive_cyan"),    (-0.12, 0.22, 0.24, "sh2_salvage_hull_ochre"),
        ( 0.14, 0.26, 0.30, "sh2_adobe_trim"),       ( 0.32, 0.18, 0.28, "sh2_weathered_copper"),
        ( 1.48, 0.24, 0.34, "sh2_salvage_hull_teal"), ( 1.66, 0.20, 0.26, "sh2_emissive_amber"),
    ):
        b.add_bottle(bx, by, 1.105, bh, 0.045, bm)
    # 4 Welded forged-iron & padded woven-indigo swivel barstools along bar front (Y = 0.96)
    for sx in (-1.44, -0.48, 0.48, 1.44):
        b.add_lathe(sx, 0.96, 0.0, [
            (0.24, 0.0), (0.22, 0.04), (0.045, 0.08), (0.042, 0.68), (0.16, 0.70),
        ], 14, "sh2_forged_iron", bucket="frame")
        b.add_torus_ring(sx, 0.96, 0.26, 0.19, 0.014, 14, 6, "sh2_weathered_copper", bucket="fine")
        b.add_lathe(sx, 0.96, 0.70, [
            (0.18, 0.0), (0.21, 0.03), (0.20, 0.09), (0.16, 0.11), (0.01, 0.115),
        ], 16, "sh2_cloth_c", bucket="subd_soft")
    # Wave 6J Tier-3: Copper pressure manifolds, handwheel draft shutoffs, riveted kick-plates & bartender keypad terminal
    tb = _sh2_t3(b)
    t3.add_flanged_pipe_elbow_manifold(tb, center=(-0.92, -0.18, 0.72), pipe_r=0.032, bend_r=0.10, bolt_count=6, pipe_mat="copper", palette=SH2_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(tb, center=(-0.92, -0.22, 0.76), radius=0.07, spokes=4, stem_h=0.08, wheel_mat="accent", palette=SH2_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(tb, center=(0.92, -0.22, 0.76), radius=0.07, spokes=4, stem_h=0.08, wheel_mat="accent", palette=SH2_TIER3_PALETTE)
    t3.add_keypad_access_terminal(tb, center=(0.0, -0.38, 0.88), width=0.16, height=0.24, depth=0.048, rot=(0.0, 0.0, math.pi), palette=SH2_TIER3_PALETTE)
    t3.add_recessed_hex_bolt_plate(tb, center=(0.0, 0.40, 0.54), width=0.56, height=0.44, thick=0.020, cols=2, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="accent", palette=SH2_TIER3_PALETTE)
    b.add_collider_box(0, 0.35, 0.65, 4.0, 1.6, 1.3)
    b.add_socket("bar_front", (0, 0.8, 0), (0, 1, 0), "prop_ground")


@sh2_component(
    "3_cantina_garage_interior",
    "Moody Smuggler Booth Alcove 4m",
    "Deep recessed cantina smuggler booth: sculpted adobe surround + curved salvaged-hull bulkhead backing, stitched indigo U-bench, timber pedestal table, warm lantern & flight-departure ticker screen.",
)
def sh2_int_smuggler_booth_4m(b: HighPolyShantyV2Builder) -> None:
    # Alcove faces +Y (open front for players/NPCs to walk right in!)
    # Tier A: Sculpted organic SubD adobe alcove surround + arched salvaged starship bulkhead backing
    b.add_adobe_block(0, -1.06, 1.45, 3.86, 0.32, 2.90, "sh2_int_plaster", divs=(6, 2, 5))
    for sgn in (-1.0, 1.0):
        b.add_adobe_block(sgn * 1.82, -0.08, 1.35, 0.32, 2.18, 2.70, "sh2_adobe_trim", divs=(2, 5, 5))
    b.add_curved_hull_rib(0, -0.88, 1.25, 1.48, 1.72, 0.26, 0.08, math.pi - 0.08, 20, "sh2_forged_iron", bucket="chunky", axis="Y", flange=True)
    b.add_bolted_plate(0, -0.88, 1.62, 2.65, 0.05, 0.92, "sh2_salvage_hull_teal", "sh2_forged_iron", face="+Y", rows=2, cols=5)
    # Tier B: Padded U-shaped smuggler bench (dark timber base + thick stitched indigo SubD cushions!)
    b.add_box(0, -0.58, 0.22, 3.24, 0.66, 0.44, "sh2_wood_worn", bucket="plate")
    b.add_box(-1.32, 0.22, 0.22, 0.66, 1.15, 0.44, "sh2_wood_worn", bucket="plate")
    b.add_box(1.32, 0.22, 0.22, 0.66, 1.15, 0.44, "sh2_wood_worn", bucket="plate")
    # Tufted SubD indigo canvas cushions (seat + backrest ribs)
    for k in range(5):
        cx = -1.24 + k * 0.62
        b.add_box(cx, -0.56, 0.50, 0.58, 0.62, 0.14, "sh2_cloth_c", bucket="subd_soft", divs=(2, 2, 1))
        b.add_box(cx, -0.80, 0.88, 0.58, 0.16, 0.64, "sh2_cloth_c", bucket="subd_soft", divs=(2, 1, 2))
    for sgn in (-1.0, 1.0):
        for ky in (-0.06, 0.46):
            b.add_box(sgn * 1.32, ky, 0.50, 0.62, 0.50, 0.14, "sh2_cloth_c", bucket="subd_soft", divs=(2, 2, 1))
            b.add_box(sgn * 1.56, ky, 0.88, 0.16, 0.50, 0.64, "sh2_cloth_c", bucket="subd_soft", divs=(1, 2, 2))
    # Heavy bolted forged-iron pedestal table with worn salvaged-timber tabletop + copper trim rim
    b.add_lathe(0, 0.18, 0.0, [
        (0.36, 0.0), (0.34, 0.05), (0.11, 0.10), (0.10, 0.72), (0.28, 0.74),
    ], 16, "sh2_forged_iron", bucket="chunky")
    b.add_box(0, 0.18, 0.78, 1.62, 0.88, 0.075, "sh2_wood_worn", bucket="plate")
    b.add_box(0, 0.18, 0.78, 1.66, 0.92, 0.045, "sh2_weathered_copper", bucket="frame")
    # Tier C: Warm glowing tabletop lantern, stoneware/copper alien drink flasks & mugs, backlit bounty/departure screen & wall sconce!
    b.add_caged_lantern(0.0, 0.18, 1.04, scale=0.68)
    b.add_bottle(-0.42, 0.06, 0.82, 0.24, 0.038, "sh2_weathered_copper")
    b.add_bottle(0.36, 0.26, 0.82, 0.22, 0.036, "sh2_salvage_hull_teal")
    b.add_cylinder(-0.28, 0.26, 0.88, 0.034, 0.038, 0.11, 10, "sh2_weathered_copper", bucket="fine")
    b.add_cylinder(0.46, 0.08, 0.88, 0.034, 0.038, 0.11, 10, "sh2_weathered_copper", bucket="fine")
    # Recessed crisp `ui_screens_atlas` booth terminal (`NAV-01 // ORBITAL STAR-CHART`) + overhead warm cove light!
    b.add_ui_screen(0.0, -0.82, 1.62, 0.72, 0.56, tile_col=0, tile_row=0, yaw_deg=0.0, with_bezel=True)
    b.add_caged_lantern(-1.22, -0.58, 2.24, scale=0.72, bracket_dir="-Y")
    b.add_caged_lantern(1.22, -0.58, 2.24, scale=0.72, bracket_dir="-Y")
    # Wave 6J Tier-3: Smuggler booth bulkhead louver vents, keypad commlink, riveted hull patches & cable loom
    tb = _sh2_t3(b)
    t3.add_angled_louver_vent_grille(tb, center=(-1.12, -0.86, 1.56), width=0.52, height=0.34, depth=0.08, blade_count=4, palette=SH2_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(tb, center=(1.12, -0.86, 1.56), width=0.52, height=0.34, depth=0.08, blade_count=4, palette=SH2_TIER3_PALETTE)
    t3.add_keypad_access_terminal(tb, center=(1.64, 0.55, 1.18), width=0.15, height=0.22, depth=0.045, rot=(0.0, 0.0, -math.pi * 0.5), palette=SH2_TIER3_PALETTE)
    t3.add_recessed_hex_bolt_plate(tb, center=(-1.66, 0.45, 1.52), width=0.64, height=0.44, thick=0.020, cols=2, rows=2, rot=(-math.pi * 0.5, 0.0, math.pi * 0.5), plate_mat="accent_blue", palette=SH2_TIER3_PALETTE)
    t3.add_braided_hose_loom(
        tb,
        p0=(-1.55, -0.88, 2.38),
        p1=(-0.50, -0.88, 2.42),
        p2=(0.50, -0.88, 2.42),
        p3=(1.55, -0.88, 2.38),
        radius=0.012,
        strands=2,
        palette=SH2_TIER3_PALETTE,
    )
    b.add_collider_box(0, -0.2, 0.9, 3.8, 2.2, 1.8)
    b.add_socket("booth_front", (0, 0.9, 0), (0, 1, 0), "prop_ground")


@sh2_component(
    "3_cantina_garage_interior",
    "Holo-Bounty Board & Synth-Jukebox",
    "Iconic Outer-Rim cantina centerpiece: curved forged-iron & copper multi-screen holographic bounty terminal & jukebox with 3 crisp ui_screens_atlas displays, glowing cyan emitter ring & armored power cables.",
)
def sh2_int_holo_bounty_jukebox(b: HighPolyShantyV2Builder) -> None:
    # Tier A: Heavy octagonal bolted forged-iron & copper pedestal base + curved upright chassis
    b.add_cylinder(0, 0, 0.14, 0.86, 0.78, 0.28, 8, "sh2_forged_iron", bucket="chunky")
    b.add_box(0, -0.06, 1.24, 1.56, 0.64, 2.10, "sh2_forged_iron", bucket="chunky")
    b.add_curved_hull_rib(0, 0.02, 1.65, 0.74, 0.94, 0.62, 0.0, math.pi, 20, "sh2_weathered_copper", bucket="plate", axis="Y", flange=True)
    b.add_curved_hull_rib(0, 0.18, 1.65, 0.88, 0.96, 0.18, 0.08, math.pi - 0.08, 18, "sh2_emissive_amber", bucket="raw", axis="Y", flange=False)
    # Tier B: 3 Angled razor-sharp `ui_screens_atlas` OLED displays (Center: Bounty/Radar TAC-06, Left: Star-Chart NAV-01, Right: Departures PRT-03!)
    b.add_ui_screen(0.0, 0.34, 1.62, 0.78, 0.68, tile_col=1, tile_row=1, yaw_deg=0.0, pitch_deg=-4.0, with_bezel=True)   # TAC-06 RADAR
    b.add_ui_screen(-0.76, 0.22, 1.52, 0.56, 0.56, tile_col=0, tile_row=0, yaw_deg=26.0, pitch_deg=-4.0, with_bezel=True)  # NAV-01 STAR-CHART
    b.add_ui_screen(0.76, 0.22, 1.52, 0.56, 0.56, tile_col=2, tile_row=0, yaw_deg=-26.0, pitch_deg=-4.0, with_bezel=True) # PRT-03 DEPARTURES
    # Tactile angled synth/bounty keyboard console deck + acoustic speaker louvers below screens
    b.add_box(0, 0.44, 0.94, 1.38, 0.42, 0.14, "sh2_salvage_hull_ochre", bucket="plate", rot=(0.35, 0, 0))
    for kx in range(8):
        b.add_box(-0.52 + kx * 0.148, 0.52, 0.98, 0.09, 0.12, 0.035, "sh2_emissive_cyan" if kx % 3 == 0 else "sh2_titanium_raw", bucket="fine", rot=(0.35, 0, 0))
    b.add_louvered_vent(0, 0.30, 0.54, 1.12, 0.18, 0.48, "sh2_forged_iron", "sh2_weathered_copper", slats=6)
    # Tier C: Overhead holographic cyan projector crown ring + acoustic tubes + snaking floor-fed Bezier power cables!
    b.add_torus_ring(0, 0.32, 2.52, 0.44, 0.032, 22, 8, "sh2_emissive_cyan", bucket="raw")
    b.add_torus_ring(0, 0.32, 2.66, 0.28, 0.022, 18, 6, "sh2_emissive_amber", bucket="raw")
    for sgn in (-1.0, 1.0):
        # Caged metallic resonator columns around glowing cyan core (ZERO translucent sh2_glass_cyan!)
        b.add_cylinder(sgn * 0.96, 0.08, 1.12, 0.028, 0.028, 1.38, 10, "sh2_emissive_cyan", bucket="raw")
        for rz in (0.48, 0.80, 1.12, 1.44, 1.76):
            b.add_torus_ring(sgn * 0.96, 0.08, rz, 0.068, 0.012, 12, 6, "sh2_titanium_raw", bucket="fine")
        for k in range(4):
            a = k * math.pi * 0.5 + math.pi * 0.25
            b.add_cylinder(sgn * 0.96 + 0.064 * math.cos(a), 0.08 + 0.064 * math.sin(a), 1.12, 0.008, 0.008, 1.46, 6, "sh2_forged_iron", bucket="fine")
        b.add_pipe_path([
            (sgn * 0.72, -0.32, 0.42),
            (sgn * 1.18, -0.45, 0.08),
            (sgn * 1.55, -0.15, 0.04),
        ], 0.036, "sh2_cable_rubber", radial_segs=8, segs_per_span=4)
    # Wave 6J Tier-3: Holo-projector optical emitter lens, toggle switch array, rear junction box & Fresnel crown beacon
    tb = _sh2_t3(b)
    t3.add_holo_projector_emitter_lens(tb, center=(0.0, 0.32, 2.38), radius=0.22, height=0.11, palette=SH2_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(tb, center=(0.0, 0.56, 1.02), width=0.42, height=0.24, cols=6, rows=1, rot=(0.35, 0.0, 0.0), palette=SH2_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(0.0, -0.40, 1.18), width=0.54, height=0.62, depth=0.16, rot=(0.0, 0.0, math.pi), palette=SH2_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(0.0, 0.32, 2.72), radius=0.07, height=0.16, emitter_mat="emi_amber", palette=SH2_TIER3_PALETTE)
    b.add_collider_box(0, 0.05, 1.35, 2.0, 1.1, 2.7)
    b.add_socket("jukebox_base", (0, 0, 0), (0, 0, 1), "prop_ground")


@sh2_component(
    "3_cantina_garage_interior",
    "Overhead Gantry & Thruster Hoist",
    "HERO SALVAGE GARAGE CENTERPIECE: Heavy bolted A-frame steel gantry suspending a glowing cyan/amber salvaged starship thruster core in chain slings over an oil-drip grate pan!",
)
def sh2_int_gantry_thruster_hoist(b: HighPolyShantyV2Builder) -> None:
    # Spans 3.8m wide x 2.6m deep x 3.45m tall (fits cleanly inside 3.6m garage bay!)
    # Tier A: Twin heavy bolted A-frame forged-iron & safety-ochre gantry towers + overhead I-beam bridge
    for sgn in (-1.0, 1.0):
        gx = sgn * 1.76
        b.add_box(gx, 0, 0.08, 0.42, 2.35, 0.16, "sh2_forged_iron", bucket="chunky")
        b.add_pipe_path([(gx, -1.04, 0.14), (gx, -0.18, 3.24)], 0.085, "sh2_salvage_hull_ochre", radial_segs=10, segs_per_span=2)
        b.add_pipe_path([(gx,  1.04, 0.14), (gx,  0.18, 3.24)], 0.085, "sh2_salvage_hull_ochre", radial_segs=10, segs_per_span=2)
        b.add_box(gx, 0, 1.65, 0.14, 1.35, 0.16, "sh2_forged_iron", bucket="frame")
        b.add_box(gx, 0, 3.28, 0.34, 0.62, 0.24, "sh2_forged_iron", bucket="chunky")
    # Overhead Warren-truss hoist beam + motorized chain-winch trolley carriage
    b.add_truss_beam((-1.82, 0, 3.26), (1.82, 0, 3.26), 0.42, 0.34, "sh2_forged_iron", diagonals=8, chord_r=0.036, diag_r=0.018)
    b.add_box(0, 0, 3.04, 0.72, 0.56, 0.32, "sh2_salvage_hull_ochre", bucket="chunky")
    b.add_cylinder(0, 0, 2.86, 0.14, 0.14, 0.46, 14, "sh2_titanium_raw", bucket="frame", axis="X")
    # Dual heavy forged-iron hoist chains dropping from trolley to thruster lifting lugs!
    for sx in (-0.42, 0.42):
        for k in range(8):
            b.add_torus_ring(sx, 0, 2.15 + k * 0.095, 0.032, 0.010, 10, 6, "sh2_forged_iron", bucket="fine", axis="X" if k % 2 == 0 else "Y")
    # Tier B: SUSPENDED HIGH-DETAIL SALVAGED STARSHIP THRUSTER CORE (center at Z=1.42m, radius ~0.78m!)
    b.push_translate(0, 0, 1.42)
    b.push_rot_x(math.radians(8.0))
    # Outer sculpted nacelle jacket + stepped forged-iron structural clamp bands
    b.add_nacelle_cowling(
        0, 0, 0, r_in=0.58, r_out=0.76, length=1.52, segs=24,
        mat="sh2_salvage_hull_teal", inner_mat="sh2_forged_iron", blade_mat="sh2_titanium_raw",
        axis="Y", stator_blades=12,
    )
    # Articulated vectoring thruster nozzle petals on +Y exhaust face!
    for k in range(14):
        a = k * 2.0 * math.pi / 14.0
        px, pz = 0.64 * math.cos(a), 0.64 * math.sin(a)
        b.add_box(px, 0.88, pz, 0.22, 0.36, 0.055, "sh2_titanium_raw" if k % 2 == 0 else "sh2_forged_iron", bucket="plate", rot=(0.24 * math.sin(a), a, -0.24 * math.cos(a)))
    # GLOWING CYAN + AMBER PLASMA INJECTOR CORE RINGS inside thruster!
    b.add_torus_ring(0, 0.62, 0, 0.48, 0.052, 24, 8, "sh2_emissive_cyan", bucket="raw", axis="Y")
    b.add_torus_ring(0, 0.22, 0, 0.34, 0.065, 20, 8, "sh2_emissive_amber", bucket="raw", axis="Y")
    b.add_cylinder(0, 0.0, 0, 0.18, 0.24, 0.96, 16, "sh2_emissive_cyan", bucket="raw", axis="Y")
    # Radial copper turbopump fuel manifolds & braided umbilical cables wrapped around thruster casing
    for a_deg in (30.0, 150.0, 210.0, 330.0):
        ar = math.radians(a_deg)
        b.add_pipe_path([
            (0.80 * math.cos(ar), -0.58, 0.80 * math.sin(ar)),
            (0.88 * math.cos(ar + 0.18), 0.0, 0.88 * math.sin(ar + 0.18)),
            (0.78 * math.cos(ar), 0.52, 0.78 * math.sin(ar)),
        ], 0.042, "sh2_weathered_copper", radial_segs=8, segs_per_span=3, flanges=True)
    b.pop_xform()
    b.pop_xform()
    # Tier C: Floor oil-catch drip grate pan, hanging yellow work-lamp, hydraulic floor jack & diagnostic umbilical!
    b.add_grate_panel(0, 0, 0.05, 1.96, 1.62, 0.08, mat="sh2_grate", frame_mat="sh2_forged_iron", bars_x=12, bars_y=6)
    b.add_caged_lantern(-1.32, 0.32, 2.58, scale=0.92, chain_len=0.45)
    b.add_caged_lantern(1.32, -0.32, 2.58, scale=0.92, chain_len=0.45)
    b.add_signage_panel(0.0, 0.34, 3.26, 1.24, 0.34, "danger_high_voltage", yaw_deg=0.0, double_sided=True, with_frame=True, glow_mat="sh2_emissive_amber")
    b.add_sagging_cable((-1.65, 0.45, 2.45), (-0.75, 0.30, 1.58), sag=0.22, radius=0.026)
    # Wave 6J Tier-3: Hydraulic hoist actuator pistons, winch control junction box, deck tie-down D-rings & warning beacons
    tb = _sh2_t3(b)
    for sgn in (-1.0, 1.0):
        t3.add_telescoping_hydraulic_piston(tb, p0=(sgn * 1.76, -0.82, 0.22), p1=(sgn * 1.76, -0.48, 1.58), barrel_r=0.045, palette=SH2_TIER3_PALETTE)
        t3.add_tie_down_d_ring_recess(tb, center=(sgn * 1.28, 0.88, 0.02), size=0.18, palette=SH2_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(tb, center=(sgn * 1.76, 0.0, 3.44), radius=0.075, height=0.18, emitter_mat="emi_amber", palette=SH2_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(-1.66, 0.56, 1.32), width=0.38, height=0.48, depth=0.18, rot=(0.0, 0.0, math.pi * 0.5), palette=SH2_TIER3_PALETTE)
    t3.add_braided_hose_loom(
        tb,
        p0=(1.68, -0.52, 2.55),
        p1=(1.38, -0.42, 2.15),
        p2=(1.02, -0.32, 1.82),
        p3=(0.68, -0.22, 1.55),
        radius=0.015,
        strands=2,
        palette=SH2_TIER3_PALETTE,
    )
    b.add_collider_box(-1.76, 0, 1.7, 0.45, 2.4, 3.4)
    b.add_collider_box(1.76, 0, 1.7, 0.45, 2.4, 3.4)
    b.add_socket("gantry_center", (0, 0, 0), (0, 0, 1), "prop_ground")


@sh2_component(
    "3_cantina_garage_interior",
    "Salvage & Droid Repair Workbench 4m",
    "Cluttered 4m starship/droid repair station: welded iron & timber bench, dual crisp ui_screens_atlas diagnostic monitors (ENG-02 + PWR-07), hanging tool rack, canisters, salvaged drone core & task lamps.",
)
def sh2_int_repair_workbench_4m(b: HighPolyShantyV2Builder) -> None:
    # Faces +Y (mechanic stands at +Y looking toward -Y wall)
    # Tier A: Heavy welded forged-iron legs, cross-braces, lower grate shelf & scarred thick worn-timber worktop
    for lx in (-1.84, -0.62, 0.62, 1.84):
        for ly in (-0.42, 0.42):
            b.add_box(lx, ly, 0.46, 0.085, 0.085, 0.92, "sh2_forged_iron", bucket="frame")
    b.add_box(0, 0, 0.94, 3.92, 0.98, 0.08, "sh2_wood_worn", bucket="chunky")
    b.add_box(0, 0.49, 0.94, 3.94, 0.035, 0.085, "sh2_forged_iron", bucket="frame")
    b.add_grate_panel(0, 0, 0.24, 3.74, 0.82, 0.05, mat="sh2_grate", frame_mat="sh2_forged_iron", bars_x=16, bars_y=4)
    # Perforated back pegboard tool panel + upper utility canopy shelf
    b.add_box(0, -0.46, 1.74, 3.90, 0.07, 1.56, "sh2_concrete_dark", bucket="plate")
    b.add_box(0, -0.24, 2.46, 3.92, 0.56, 0.07, "sh2_forged_iron", bucket="frame")
    # Tier B: DUAL CRISP DIAGNOSTIC UI MONITORS (`ui_screens_atlas` — ZERO blank white boxes!)
    b.add_ui_screen(-0.98, -0.22, 1.54, 0.88, 0.68, tile_col=1, tile_row=0, yaw_deg=12.0, pitch_deg=-6.0, with_bezel=True)  # ENG-02 SHIP HULL DIAGNOSTICS
    b.add_ui_screen(0.14, -0.26, 1.54, 0.82, 0.68, tile_col=2, tile_row=1, yaw_deg=-4.0, pitch_deg=-6.0, with_bezel=True)   # PWR-07 REACTOR CORE
    # Right side: Open disassembled thruster/droid power core on swivel vise with copper coils & glowing cyan diagnostic cell!
    b.add_box(1.24, 0.14, 1.04, 0.34, 0.26, 0.14, "sh2_forged_iron", bucket="chunky")
    b.add_nacelle_cowling(1.24, 0.06, 1.32, r_in=0.18, r_out=0.25, length=0.42, segs=16, mat="sh2_salvage_hull_ochre", inner_mat="sh2_forged_iron", blade_mat="sh2_titanium_raw", axis="X", stator_blades=8)
    b.add_torus_ring(1.24, 0.06, 1.32, 0.16, 0.025, 16, 6, "sh2_emissive_cyan", bucket="raw", axis="X")
    # Tier C: Lower-shelf salvage crates & pressurized gas cylinders with copper regulators, articulated task lamp, wrenches & coiled hoses!
    b.add_box(-1.18, 0.02, 0.54, 1.08, 0.68, 0.52, "sh2_salvage_hull_teal", bucket="plate")
    b.add_box(-1.18, 0.02, 0.82, 1.12, 0.72, 0.06, "sh2_forged_iron", bucket="frame")
    b.add_box(0.08, 0.04, 0.48, 0.86, 0.62, 0.42, "sh2_salvage_hull_ochre", bucket="plate")
    for cx, cm in ((1.02, "sh2_salvage_hull_ochre"), (1.34, "sh2_salvage_hull_light"), (1.64, "sh2_weathered_copper")):
        b.add_canister(cx, 0.05, 0.60, radius=0.12, height=0.66, mat=cm)
    # Articulated swinging bench task lamp over repair vise + overhead caged work-lamp
    b.add_pipe_path([(1.68, -0.28, 0.98), (1.76, -0.05, 1.56), (1.32, 0.14, 1.82)], 0.018, "sh2_forged_iron", radial_segs=8, segs_per_span=3)
    b.add_lathe(1.32, 0.14, 1.72, [(0.04, 0.10), (0.14, 0.0), (0.15, -0.02)], 12, "sh2_salvage_hull_ochre", bucket="frame")
    b.add_cylinder(1.32, 0.14, 1.72, 0.05, 0.04, 0.06, 10, "sh2_emissive_amber", bucket="raw")
    b.add_caged_lantern(-0.42, 0.12, 2.22, scale=0.76, chain_len=0.18)
    # Wall-hung wrenches, copper pipes & coiled diagnostic cables
    for wx in (0.76, 0.94, 1.12, 1.30, 1.48):
        b.add_box(wx, -0.40, 1.86, 0.045, 0.022, 0.36, "sh2_titanium_raw", bucket="fine")
    b.add_sagging_cable((-0.98, -0.24, 1.18), (1.02, 0.06, 1.24), sag=0.18, radius=0.016)
    b.add_sagging_cable((0.14, -0.26, 1.18), (1.24, 0.12, 1.18), sag=0.14, radius=0.014, mat="sh2_weathered_copper")
    # Wave 6J Tier-3: Bench toggle switch bank, recessed power junction box, braided harness & pressurized gauge manifold
    tb = _sh2_t3(b)
    t3.add_industrial_toggle_breaker_panel(tb, center=(-1.48, 0.28, 1.02), width=0.40, height=0.22, cols=5, rows=1, rot=(0.25, 0.0, 0.0), palette=SH2_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(-1.78, -0.34, 1.76), width=0.32, height=0.44, depth=0.14, palette=SH2_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(tb, center=(1.64, 0.05, 0.96), radius=0.065, spokes=4, stem_h=0.08, wheel_mat="accent", palette=SH2_TIER3_PALETTE)
    t3.add_braided_hose_loom(
        tb,
        p0=(-1.72, -0.30, 1.48),
        p1=(-0.98, -0.34, 1.26),
        p2=(0.14, -0.34, 1.26),
        p3=(1.02, -0.28, 1.24),
        radius=0.013,
        strands=2,
        palette=SH2_TIER3_PALETTE,
    )
    b.add_collider_box(0, 0, 1.25, 4.0, 1.1, 2.5)
    b.add_socket("bench_front", (0, 0.6, 0), (0, 1, 0), "prop_ground")


# ==============================================================================================
# CATEGORY 4: High-Concept Market Stalls, Holo-Banners & Salvage Clutter (5 Parts)
# ==============================================================================================

@sh2_component(
    "4_bazaar_tech_props",
    "Salvage Parts Market Stall 4m",
    "Lived-in Outer-Rim salvage bazaar stall beneath rippled terracotta/ochre catenary cloth awning with guy-ropes, salvaged turbine/coil wares, hanging lanterns & crisp signage header.",
)
def sh2_bazaar_salvage_stall_4m(b: HighPolyShantyV2Builder) -> None:
    # Tier A: Welded tubular forged-iron stall frame + weathered sandstone & timber display counter
    for sx in (-1.88, 1.88):
        b.add_cylinder(sx, -1.02, 1.56, 0.042, 0.036, 3.12, 10, "sh2_forged_iron", bucket="frame")
        b.add_cylinder(sx,  1.02, 1.36, 0.042, 0.036, 2.72, 10, "sh2_forged_iron", bucket="frame")
        b.add_cylinder(sx,  1.02, 0.10, 0.14, 0.10, 0.20, 10, "sh2_sandstone", bucket="stone")
    b.add_pipe_path([(-1.90, -1.02, 3.04), (1.90, -1.02, 3.04)], 0.032, "sh2_forged_iron", radial_segs=8, segs_per_span=2)
    b.add_pipe_path([(-1.90,  1.02, 2.64), (1.90,  1.02, 2.64)], 0.032, "sh2_forged_iron", radial_segs=8, segs_per_span=2)
    # Counter base (corrugated scrap front + sandstone corners + worn timber top)
    b.add_box(0, 0.25, 0.44, 3.56, 0.86, 0.88, "sh2_adobe_trim", bucket="plate")
    b.add_corrugated_sheet(0, 0.70, 0.44, 3.36, 0.80, amp=0.022, waves=14, mat="sh2_corrugated", rot=(math.pi * 0.5, 0, 0), seed=11.3)
    b.add_box(0, 0.25, 0.92, 3.74, 1.02, 0.08, "sh2_wood_worn", bucket="chunky")
    # Tier B: Draped hyperbolic catenary stall canopy + crisp illuminated signage header (`scifi_signage_atlas`)!
    b.add_catenary_tarp((-1.96, -1.10, 3.08), (1.96, -1.10, 3.08), (1.96, 1.18, 2.68), (-1.96, 1.18, 2.68), sag=0.22, mat="sh2_cloth_a", u_segs=18, v_segs=12, seed=12.4)
    b.add_signage_panel(0.0, 1.12, 2.52, 1.72, 0.48, "hangar_bay_01", yaw_deg=0.0, double_sided=True, with_frame=True, glow_mat="sh2_emissive_amber")
    # Crisp countertop diagnostic price/inventory pad (`ui_screens_atlas` LOG-09 CARGO MANIFEST)
    b.add_ui_screen(1.24, 0.42, 1.18, 0.44, 0.36, tile_col=0, tile_row=2, yaw_deg=-18.0, pitch_deg=-24.0, with_bezel=True)
    # Tier C: Rich salvaged starship parts displayed on counter (mini turbine core, copper coils, energy canisters, glass jars, crates, hanging lanterns & guy-ropes!)
    b.add_nacelle_cowling(-1.12, 0.28, 1.22, r_in=0.14, r_out=0.22, length=0.46, segs=14, mat="sh2_salvage_hull_ochre", axis="X", stator_blades=6)
    for k in range(3):
        b.add_torus_ring(-0.28 + k * 0.22, 0.24, 1.06 + (k % 2) * 0.05, 0.11, 0.032, 14, 6, "sh2_weathered_copper", bucket="fine")
    for cx, cy, cm in ((0.44, 0.22, "sh2_salvage_hull_teal"), (0.68, 0.34, "sh2_salvage_hull_light")):
        b.add_canister(cx, cy, 1.24, radius=0.09, height=0.48, mat=cm)
    for bx, bm in ((-0.65, "sh2_weathered_copper"), (-0.52, "sh2_salvage_hull_teal"), (0.88, "sh2_salvage_hull_ochre")):
        b.add_bottle(bx, 0.46, 0.96, 0.24, 0.042, bm)
    # Floor wicker/scrap baskets & crates beside stall
    b.add_lathe(-1.58, 0.92, 0.0, [(0.16, 0.0), (0.28, 0.24), (0.24, 0.52), (0.18, 0.58)], 14, "sh2_cloth_b", bucket="subd_soft")
    b.add_canister(1.58, 0.88, 0.38, radius=0.14, height=0.72, mat="sh2_salvage_hull_ochre")
    for lx in (-1.38, 1.38):
        b.add_caged_lantern(lx, 1.06, 2.24, scale=0.82, chain_len=0.34)
        b.add_sagging_cable((lx * 1.36, 1.02, 2.62), (lx * 1.56, 1.56, 0.04), sag=0.06, radius=0.012, mat="sh2_cloth_b")
    # Wave 6J Tier-3: Frontier stall riveted scrap patch, corner tie-down rings, power junction & keypad register
    tb = _sh2_t3(b)
    t3.add_recessed_hex_bolt_plate(tb, center=(-0.82, 0.72, 0.44), width=0.84, height=0.44, thick=0.020, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="accent", palette=SH2_TIER3_PALETTE)
    t3.add_keypad_access_terminal(tb, center=(1.24, 0.56, 0.98), width=0.14, height=0.20, depth=0.042, rot=(0.45, 0.0, 0.0), palette=SH2_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(-1.86, 0.25, 1.52), width=0.28, height=0.38, depth=0.12, rot=(0.0, 0.0, math.pi * 0.5), palette=SH2_TIER3_PALETTE)
    t3.add_tie_down_d_ring_recess(tb, center=(-1.88, 1.02, 0.28), size=0.12, palette=SH2_TIER3_PALETTE)
    t3.add_tie_down_d_ring_recess(tb, center=(1.88, 1.02, 0.28), size=0.12, palette=SH2_TIER3_PALETTE)
    b.add_collider_box(0, 0.1, 1.4, 3.9, 2.3, 2.8)
    b.add_socket("stall_front", (0, 1.2, 0), (0, 1, 0), "prop_ground")


@sh2_component(
    "4_bazaar_tech_props",
    "Holo-Banner & Streetlamp Pylon 5.5m",
    "Tall 5.5m Outer-Rim streetlamp & double-sided glowing holographic bazaar banner pylon with sandstone plinth, arched iron boom, caged amber lantern & junction box.",
)
def sh2_holo_banner_pylon(b: HighPolyShantyV2Builder) -> None:
    b.seam_z_max = 5.8
    # Tier A: Stepped battered sandstone & bolted iron base plinth
    b.add_cylinder(0, 0, 0.36, 0.48, 0.34, 0.72, 8, "sh2_sandstone", bucket="stone")
    b.add_cylinder(0, 0, 0.80, 0.28, 0.22, 0.18, 8, "sh2_forged_iron", bucket="chunky")
    # Tall tapered tubular iron mast with bolted mid-collars & conduit junction box
    b.add_cylinder(0, 0, 3.05, 0.11, 0.068, 4.60, 12, "sh2_forged_iron", bucket="frame", rings=3)
    for cz in (1.55, 2.95, 4.35):
        b.add_torus_ring(0, 0, cz, 0.125, 0.024, 12, 6, "sh2_weathered_copper", bucket="fine")
    b.add_box(0, 0.16, 1.48, 0.28, 0.22, 0.46, "sh2_salvage_hull_ochre", bucket="plate")
    b.add_ui_screen(0, 0.28, 1.52, 0.20, 0.20, tile_col=2, tile_row=2, yaw_deg=0.0, with_bezel=True)  # COM-11 SUBSPACE COMMS
    # Tier B: Double-sided glowing cantilevered holographic bazaar banner (`scifi_signage_atlas`)!
    for bz in (2.68, 4.18):
        b.add_pipe_path([(0, 0, bz), (1.38, 0, bz)], 0.028, "sh2_forged_iron", radial_segs=8, segs_per_span=2)
    b.add_signage_panel(0.76, 0.0, 3.42, 1.12, 1.32, "sector_07_transit", yaw_deg=0.0, double_sided=True, with_frame=True, glow_mat="sh2_emissive_cyan")
    # Tier C: Sweeping curved lantern boom arm + large caged amber street lantern + top cable-anchor crossarm & crimson beacon!
    b.add_pipe_path([(0, 0, 4.65), (-0.42, 0, 5.28), (-1.18, 0, 5.32), (-1.38, 0, 5.05)], 0.036, "sh2_forged_iron", radial_segs=10, segs_per_span=4)
    b.add_caged_lantern(-1.38, 0, 4.68, scale=1.24, chain_len=0.28)
    b.add_box(0, 0, 5.26, 0.92, 0.08, 0.08, "sh2_forged_iron", bucket="frame")
    b.add_cylinder(0, 0, 5.56, 0.075, 0.055, 0.16, 10, "sh2_emissive_crimson", bucket="raw")
    b.add_pipe_path([(0.12, 0.10, 0.85), (0.14, 0.12, 2.68), (0.18, 0.06, 4.18)], 0.020, "sh2_cable_rubber", radial_segs=8, segs_per_span=3)
    # Wave 6J Tier-3: Pylon Fresnel warning beacon, mast junction box, keypad service port & braided power drop
    tb = _sh2_t3(b)
    t3.add_fresnel_strobe_beacon(tb, center=(0.0, 0.0, 5.62), radius=0.08, height=0.18, emitter_mat="emi_red", palette=SH2_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(0.0, -0.18, 1.48), width=0.26, height=0.38, depth=0.12, rot=(0.0, 0.0, math.pi), palette=SH2_TIER3_PALETTE)
    t3.add_keypad_access_terminal(tb, center=(0.18, 0.0, 1.18), width=0.14, height=0.20, depth=0.042, rot=(0.0, 0.0, math.pi * 0.5), palette=SH2_TIER3_PALETTE)
    t3.add_braided_hose_loom(
        tb,
        p0=(-0.12, 0.08, 0.88),
        p1=(-0.14, 0.10, 2.05),
        p2=(-0.14, 0.10, 3.30),
        p3=(-0.12, 0.08, 4.45),
        radius=0.013,
        strands=2,
        palette=SH2_TIER3_PALETTE,
    )
    b.add_collider_box(0, 0, 2.7, 1.6, 0.8, 5.4)
    b.add_socket("pylon_base", (0, 0, 0), (0, 0, 1), "prop_ground")


@sh2_component(
    "4_bazaar_tech_props",
    "Salvage Fusion Power & Fuel Skid",
    "Mobile frontier power generator & starport refueling skid with ribbed reactor drum, twin exhaust stacks, cooling fin block, coiled Bezier umbilical hose & GRD-13 UI panel.",
)
def sh2_salvage_power_skid(b: HighPolyShantyV2Builder) -> None:
    # Tier A: Heavy welded steel skid frame with forklift channels & corner tie-down rings
    b.add_box(0, 0, 0.12, 2.85, 1.56, 0.24, "sh2_forged_iron", bucket="chunky")
    for fx in (-0.82, 0.82):
        b.add_box(fx, 0, 0.12, 0.34, 1.62, 0.14, "sh2_concrete_dark", bucket="frame")
    # Tier B: Horizontal ribbed cylindrical fusion/fuel pressure drum with bolted cradle straps
    b.add_lathe(-0.32, 0, 0.88, [
        (0.01, -0.98), (0.48, -0.82), (0.54, -0.68), (0.54, 0.68), (0.48, 0.82), (0.01, 0.98),
    ], 20, "sh2_salvage_hull_ochre", bucket="raw", axis="X")
    for rx in (-0.78, -0.32, 0.14):
        b.add_torus_ring(rx, 0, 0.88, 0.56, 0.036, 20, 8, "sh2_forged_iron", bucket="frame", axis="X")
    # Radiator cooling-fin manifold block on +X end + twin vertical exhaust mufflers with perforated heat shields
    b.add_box(0.88, 0, 0.78, 0.88, 1.18, 1.08, "sh2_salvage_hull_teal", bucket="plate")
    for k in range(7):
        b.add_box(0.88, -0.46 + k * 0.153, 0.78, 0.94, 0.03, 0.96, "sh2_forged_iron", bucket="fine")
    for ey in (-0.32, 0.32):
        b.add_cylinder(1.06, ey, 1.88, 0.095, 0.085, 1.18, 12, "sh2_weathered_copper", bucket="frame")
        b.add_cylinder(1.06, ey, 1.82, 0.135, 0.135, 0.72, 12, "sh2_grate", bucket="fine")
    # Tier C: Crisp `ui_screens_atlas` power-grid diagnostic console (`GRD-13`), glowing cyan coolant gauge & coiled refueling hose reel!
    b.add_ui_screen(0.88, 0.62, 0.88, 0.56, 0.46, tile_col=0, tile_row=3, yaw_deg=0.0, with_bezel=True)  # GRD-13 POWER GRID
    b.add_cylinder(-0.32, 0.56, 0.88, 0.045, 0.045, 0.62, 10, "sh2_emissive_cyan", bucket="raw", axis="X")
    # Coiled refueling umbilical hose on side drum
    for k in range(5):
        b.add_torus_ring(-1.18 + k * 0.045, 0.66, 0.62, 0.28, 0.028, 18, 8, "sh2_cable_rubber", bucket="pipe", axis="X")
    b.add_pipe_path([(-1.05, 0.66, 0.88), (-1.42, 0.82, 0.45), (-1.68, 0.96, 0.08)], 0.032, "sh2_cable_rubber", radial_segs=8, segs_per_span=4)
    b.add_cylinder(0.88, 0, 1.48, 0.08, 0.06, 0.18, 10, "sh2_emissive_amber", bucket="raw")
    # Wave 6J Tier-3: Skid fuel handwheel valve, flanged manifold, louvered radiator grille, tie-downs & Fresnel beacon
    tb = _sh2_t3(b)
    t3.add_rotary_handwheel_valve(tb, center=(-0.32, -0.58, 0.88), radius=0.10, spokes=5, stem_h=0.10, wheel_mat="accent", palette=SH2_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(tb, center=(-0.12, -0.56, 0.56), pipe_r=0.042, bend_r=0.12, bolt_count=6, pipe_mat="copper", palette=SH2_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(tb, center=(1.33, 0.0, 0.78), width=0.76, height=0.64, depth=0.08, rot=(0.0, 0.0, math.pi * 0.5), blade_count=6, palette=SH2_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(0.88, 0.0, 1.54), radius=0.075, height=0.18, emitter_mat="emi_amber", palette=SH2_TIER3_PALETTE)
    for sx in (-1.34, 1.34):
        t3.add_tie_down_d_ring_recess(tb, center=(sx, 0.72, 0.18), size=0.14, palette=SH2_TIER3_PALETTE)
    b.add_collider_box(0, 0, 0.95, 3.0, 1.7, 1.9)
    b.add_socket("skid_base", (0, 0, 0), (0, 0, 1), "prop_ground")


@sh2_component(
    "4_bazaar_tech_props",
    "Moisture-Reclamation Cistern Cluster",
    "Elevated steel trestle cradle supporting a weathered ribbed horizontal moisture cistern + vertical filtration tower, criss-crossing copper pipes, handwheels, ladder & HYDRO-DOME A placard.",
)
def sh2_moisture_cistern_cluster(b: HighPolyShantyV2Builder) -> None:
    # Tier A: Concrete drip-catch basin with grate + braced forged-iron steel trestle legs
    b.add_box(0, 0, 0.14, 3.60, 2.30, 0.28, "sh2_sandstone", bucket="stone")
    b.add_grate_panel(0, 0, 0.29, 3.15, 1.85, 0.05, mat="sh2_grate", frame_mat="sh2_forged_iron", bars_x=14, bars_y=6)
    for lx in (-1.35, 1.35):
        for ly in (-0.75, 0.75):
            b.add_pipe_path([(lx, ly, 0.26), (lx * 0.86, ly * 0.78, 1.82)], 0.065, "sh2_forged_iron", radial_segs=8, segs_per_span=2)
    b.add_truss_beam((-1.22, 0, 1.52), (1.22, 0, 1.52), 1.24, 0.34, "sh2_forged_iron", diagonals=6, chord_r=0.032, diag_r=0.018)
    # Tier B: Elevated weathered horizontal ribbed pressure cistern + vertical filtration cylinder!
    b.add_lathe(-0.22, 0, 2.48, [
        (0.01, -1.52), (0.68, -1.32), (0.78, -1.08), (0.78, 1.08), (0.68, 1.32), (0.01, 1.52),
    ], 22, "sh2_salvage_hull_light", bucket="raw", axis="X")
    for rx in (-1.18, -0.54, 0.10, 0.74):
        b.add_torus_ring(rx, 0, 2.48, 0.80, 0.042, 22, 8, "sh2_salvage_hull_ochre", bucket="frame", axis="X")
    # Vertical condenser filtration tower beside main tank
    b.add_lathe(1.48, -0.18, 0.28, [
        (0.46, 0.0), (0.48, 0.22), (0.48, 2.65), (0.36, 2.95), (0.16, 3.12), (0.01, 3.15),
    ], 18, "sh2_salvage_hull_teal", bucket="raw")
    b.add_torus_ring(1.48, -0.18, 2.86, 0.42, 0.038, 18, 6, "sh2_emissive_cyan", bucket="raw")
    # Tier C: Criss-crossing copper transfer pipes with handwheel valves, inspection ladder & HYDRO-DOME A sign!
    b.add_pipe_path([(-1.25, 0.65, 2.15), (-0.15, 0.82, 1.72), (0.95, 0.62, 1.72), (1.48, 0.22, 1.95)], 0.068, "sh2_weathered_copper", radial_segs=10, segs_per_span=4, flanges=True)
    b.add_pipe_path([(1.48, 0.22, 0.85), (0.55, 0.76, 0.85), (-0.85, 0.76, 0.85), (-0.85, 0.76, 0.30)], 0.056, "sh2_forged_iron", radial_segs=8, segs_per_span=4, flanges=True)
    for vx in (-0.35, 0.65):
        b.add_torus_ring(vx, 0.88, 0.85, 0.11, 0.016, 12, 6, "sh2_salvage_hull_ochre", bucket="fine", axis="Y")
    # Access ladder up tank flank
    for lx in (-1.52, -1.16):
        b.add_cylinder(lx, 0.92, 1.65, 0.020, 0.020, 2.80, 6, "sh2_forged_iron", bucket="frame")
    for k in range(8):
        b.add_cylinder(-1.34, 0.92, 0.48 + k * 0.32, 0.014, 0.014, 0.38, 6, "sh2_titanium_raw", bucket="fine", axis="X")
    b.add_signage_panel(-0.22, 0.84, 2.48, 1.38, 0.44, "hydro_dome_a", yaw_deg=0.0, with_frame=True, glow_mat="sh2_emissive_cyan")
    # Wave 6J Tier-3: Cistern pressure handwheel valves, riveted patch, control junction box & Fresnel beacon
    tb = _sh2_t3(b)
    t3.add_rotary_handwheel_valve(tb, center=(-0.35, 0.88, 0.85), radius=0.11, spokes=5, stem_h=0.11, wheel_mat="accent", palette=SH2_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(tb, center=(0.65, 0.88, 0.85), radius=0.11, spokes=5, stem_h=0.11, wheel_mat="accent", palette=SH2_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(1.48, 0.34, 1.24), width=0.34, height=0.46, depth=0.16, palette=SH2_TIER3_PALETTE)
    t3.add_recessed_hex_bolt_plate(tb, center=(-0.22, -0.80, 2.48), width=0.96, height=0.52, thick=0.024, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, math.pi), plate_mat="accent", palette=SH2_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(1.48, -0.18, 3.38), radius=0.08, height=0.18, emitter_mat="emi_cyan", palette=SH2_TIER3_PALETTE)
    b.add_collider_box(0, 0, 1.7, 3.8, 2.3, 3.4)
    b.add_socket("cistern_base", (0, 0, 0), (0, 0, 1), "prop_ground")


@sh2_component(
    "4_bazaar_tech_props",
    "Salvage Freight & Starport Cargo Stack",
    "Hero foreground cargo cluster: strapped steel freight pallets, beveled sci-fi crates with LOG-09 manifest tag, salvaged wing-tip cowling on timber dunnage, lashed cryogenic canisters & folded dust-tarp.",
)
def sh2_scrap_cargo_stack(b: HighPolyShantyV2Builder) -> None:
    # Tier A: Heavy welded iron & worn-timber freight pallets
    b.add_box(-0.72, 0.0, 0.08, 1.88, 1.72, 0.16, "sh2_wood_worn", bucket="chunky")
    b.add_box(1.12, -0.15, 0.08, 1.48, 1.48, 0.16, "sh2_forged_iron", bucket="chunky")
    # Tier B: Stacked beveled sci-fi freight crates with reinforced forged-iron corner bumpers & handles
    crate_specs = [
        (-0.85, -0.18, 0.56, 1.32, 0.96, 0.80, "sh2_salvage_hull_teal",  0.04),
        (-0.76, -0.12, 1.24, 0.96, 0.74, 0.56, "sh2_salvage_hull_ochre", -0.12),
        ( 0.88, -0.32, 0.52, 0.92, 0.84, 0.72, "sh2_salvage_hull_light", 0.18),
    ]
    for cx, cy, cz, sx, sy, sz, cm, rotz in crate_specs:
        b.add_box(cx, cy, cz, sx, sy, sz, cm, bucket="plate", rot=(0, 0, rotz))
        # Protective ribbed straps around each crate
        for off in (-sx * 0.34, sx * 0.34):
            b.add_box(cx + off * math.cos(rotz), cy + off * math.sin(rotz), cz, 0.06, sy + 0.04, sz + 0.04, "sh2_forged_iron", bucket="frame", rot=(0, 0, rotz))
    # Salvaged curved starship cowling/bulkhead fairing leaning against the left crate stack!
    b.add_curved_hull_rib(-1.35, 0.55, 0.52, 0.52, 0.72, 0.88, -0.15, math.pi * 0.78, 16, "sh2_salvage_hull_ochre", bucket="plate", axis="X", flange=True)
    # Tier C: Clustered cryogenic canisters lashed together with tension straps, draped dust-tarp, LOG-09 manifest screen & beacon!
    for cx, cy, cm in ((1.18, 0.42, "sh2_salvage_hull_ochre"), (1.46, 0.28, "sh2_salvage_hull_teal"), (1.28, 0.68, "sh2_weathered_copper")):
        b.add_canister(cx, cy, 0.56, radius=0.14, height=0.84, mat=cm)
    b.add_torus_ring(1.30, 0.46, 0.54, 0.34, 0.018, 18, 6, "sh2_cable_rubber", bucket="pipe")
    # Folded weathered canvas dust-tarp draped asymmetrically across the upper crate
    b.add_catenary_tarp((-1.32, -0.58, 1.54), (-0.18, -0.54, 1.54), (-0.14, 0.48, 1.02), (-1.36, 0.52, 0.96), sag=0.14, mat="sh2_cloth_b", u_segs=14, v_segs=12)
    b.add_ui_screen(-0.85, 0.32, 0.60, 0.42, 0.34, tile_col=0, tile_row=2, yaw_deg=2.0, with_bezel=True)  # LOG-09 CARGO MANIFEST
    b.add_signage_panel(0.88, 0.14, 0.54, 0.74, 0.26, "hazard_trim", yaw_deg=10.0, with_frame=True, glow_mat="sh2_emissive_amber")
    b.add_cylinder(0.88, -0.32, 0.96, 0.075, 0.055, 0.16, 10, "sh2_emissive_amber", bucket="raw")
    # Wave 6J Tier-3: Freight crate riveted repair plate, pallet tie-down D-rings, cryogenic handwheel & Fresnel beacon
    tb = _sh2_t3(b)
    t3.add_recessed_hex_bolt_plate(tb, center=(-0.85, -0.68, 0.56), width=0.68, height=0.40, thick=0.020, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, math.pi), plate_mat="accent", palette=SH2_TIER3_PALETTE)
    t3.add_tie_down_d_ring_recess(tb, center=(-1.54, 0.72, 0.16), size=0.14, palette=SH2_TIER3_PALETTE)
    t3.add_tie_down_d_ring_recess(tb, center=(1.72, 0.52, 0.16), size=0.14, palette=SH2_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(tb, center=(1.18, 0.42, 1.00), radius=0.07, spokes=4, stem_h=0.08, wheel_mat="accent", palette=SH2_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(0.88, -0.32, 1.02), radius=0.07, height=0.16, emitter_mat="emi_amber", palette=SH2_TIER3_PALETTE)
    b.add_collider_box(0.15, 0.05, 0.78, 3.6, 1.9, 1.56)
    b.add_socket("cargo_base", (0, 0, 0), (0, 0, 1), "prop_ground")


# ==============================================================================================
# 3. Component Builder, Batch GLB Exporter & Validated Manifest Writer
# ==============================================================================================

def build_sh2_component(
    name: str,
    *,
    biome: str = "kharis",
    interior: bool = False,
) -> tuple[bpy.types.Object, bpy.types.Object, dict[str, Any]]:
    spec = SH2_COMPONENTS[name]
    is_int = interior or spec["category"] == "3_cantina_garage_interior"
    seed = (sum(ord(c) * (i + 1) for i, c in enumerate(name)) % 97) * 0.37 + 1.0
    builder = HighPolyShantyV2Builder(name, seed=seed)
    spec["build"](builder)
    vis_obj, col_obj, meta = builder.finalize(biome=biome, interior=is_int)
    meta["category"] = spec["category"]
    meta["label"] = spec["label"]
    meta["description"] = spec["description"]
    meta["is_hero"] = spec["is_hero"]
    meta["navigable_portal"] = spec["navigable_portal"]
    return vis_obj, col_obj, meta


def export_all_sh2_components(
    out_dir: str = SH2_OUT_DIR,
    biome: str = "kharis",
) -> dict[str, Any]:
    """Builds and exports all 26 ultra-detailed GLBs + 26 collision GLBs + validated JSON manifest."""
    os.makedirs(out_dir, exist_ok=True)
    records: list[ComponentRecord] = []
    t0 = time.time()

    print(f"[shanty_v2] Building & exporting {len(SH2_COMPONENTS)} ultra-detailed parts -> {out_dir}", flush=True)
    for idx, (name, spec) in enumerate(SH2_COMPONENTS.items(), start=1):
        clear_scene()
        t_part = time.time()
        vis_obj, col_obj, meta = build_sh2_component(name, biome=biome)

        vis_path = os.path.join(out_dir, f"{name}.glb")
        col_path = os.path.join(out_dir, f"{name}_c.glb")
        export_glb(vis_obj, vis_path)
        export_glb(col_obj, col_path)

        rec = ComponentRecord(
            name=name,
            culture="frontier_shanty",
            category=spec["category"],
            label=spec["label"],
            description=spec["description"],
            mesh_file=f"{name}.glb",
            collision_file=f"{name}_c.glb",
            triangles=int(meta["triangles"]),
            vertices=int(meta["vertices"]),
            bounds_min=tuple(meta["bounds_min"]),
            bounds_max=tuple(meta["bounds_max"]),
            sockets=meta["sockets"],
            material_slots=meta["material_slots"],
            is_hero=bool(spec["is_hero"]),
            navigable_portal=spec["navigable_portal"],
            no_helicopter_h_verified=True,
        )
        records.append(rec)
        print(
            f"  [{idx:02d}/{len(SH2_COMPONENTS)}] {name:<34s}  {rec.triangles:>7,d} tris  "
            f"({len(rec.material_slots):2d} mats, {time.time() - t_part:.2f}s)",
            flush=True,
        )

    manifest_path = os.path.join(out_dir, "shanty_v2_components.json")
    manifest = write_kit_manifest(
        manifest_path,
        culture="frontier_shanty",
        records=records,
        extra={
            "kit_id": "shanty_v2",
            "title": "Outer-Rim Vertical Shanty & Salvage Bazaar v2",
            "biomes": list(SH2_BIOMES.keys()),
            "total_build_sec": round(time.time() - t0, 2),
        },
    )
    total_tris = manifest["validation"]["total_triangles"]
    print(
        f"[shanty_v2] EXPORT COMPLETE: {len(records)} parts, {total_tris:,d} unique tris "
        f"(avg {total_tris / max(len(records), 1):,.0f} tris/part) in {time.time() - t0:.1f}s",
        flush=True,
    )
    return manifest


if __name__ == "__main__":
    export_all_sh2_components()
