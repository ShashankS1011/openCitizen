"""AAA High-Density Industrial Mega-Refinery, Smelter & Starport Cargo Hub Kit (`refinery_v2`).

24 Brand-New Ultra-Detailed Industrial Macro & Navigable Interior Components
(700k - 1.1M unique tris total; ~26k-55k tris per macro component) built on
SpaceGame's Universal `4 m / 8 m / 16 m / 24 m` modular grid.

3-Tier Hard-Surface Nanite Craftsmanship (ZERO blocky extrusions):
  - Tier 1: Primary load-bearing I-beam / Warren-truss exoskeletons, battered concrete plinths,
            heavy pressurized vessels & watertight >=0.45 m navigable interior shells
  - Tier 2: Recessed chamfered industrial armor cladding, 3D corrugated steel walls, spiral
            grated catwalks, panoramic canted armored glass, deep storm/furnace louver bays
  - Tier 3: Flanged Bezier pipe manifolds, spoked valve handwheels, pressure gauges, bolted
            gusset plates, caged floodlight banks, crane hoist trolleys, matte ergonomic chairs,
            crisp `ui_screens_atlas.png` monitors & `scifi_signage_atlas.png` weathered signage!

3 Planetary Industrial Biome Themes:
  - `cinder` : Cinder Volcanic Mega-Refinery & Smelter Hub (soot charcoal, molten amber, volcanic ash)
  - `hale`   : Hale Arctic Cryo-Refinery & Propellant Depot (frosted slate-white, piercing cyan, snow)
  - `kharis` : Kharis Desert Ore-Refinery & Freight Stop (sun-baked ochre steel, rust, golden dust)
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
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

RF2_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "refinery_v2")
DECAL_DIR = os.path.join(PROJECT, "SourceAssets", "pbr_library", "decals")
UI_ATLAS_PATH = os.path.join(DECAL_DIR, "ui_screens_atlas.png")
SIGNAGE_ATLAS_PATH = os.path.join(DECAL_DIR, "scifi_signage_atlas.png")

RF2_SKIRT_DEPTH: float = -6.0  # Deep terrain-embedding concrete skirt below Z=0

# Exact UV rectangles inside scifi_signage_atlas.png (2048x2048, Blender V=0 at bottom)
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

# 4x4 grid inside ui_screens_atlas.png (col 0..3 left-to-right, row 0..3 top-to-bottom)
UI_TILES: dict[str, tuple[int, int]] = {
    "NAV-01": (0, 0),
    "ENG-02": (1, 0),
    "PRT-03": (2, 0),
    "MIN-04": (3, 0),
    "BIO-05": (0, 1),
    "TAC-06": (1, 1),
    "PWR-07": (2, 1),
    "LCK-08": (3, 1),
    "LOG-09": (0, 2),
    "MET-10": (1, 2),
    "COM-11": (2, 2),
    "SEC-12": (3, 2),
    "GRD-13": (0, 3),
    "MED-14": (1, 3),
    "REF-15": (2, 3),
    "FLT-16": (3, 3),
}

# Hard-surface bevel buckets: (bevel_width_m, segments, sharp_angle_deg)
RF2_BUCKETS: dict[str, tuple[float, int, float]] = {
    "mega":   (0.065, 2, 24.0),  # Colossal concrete plinths, blast walls, pier footings
    "plate":  (0.026, 2, 24.0),  # Heavy steel armor cladding, girders, silos, blast doors
    "frame":  (0.012, 2, 26.0),  # Trusses, I-beams, mullions, handrails, louvers, consoles
    "fine":   (0.005, 1, 30.0),  # Bolts, flanges, valve wheels, lamp cages, brackets
    "pipe":   (0.0,   0, 56.0),  # Smooth cylindrical vessels, spheres, Bezier pipes, chairs
    "raw":    (0.0,   0, 36.0),  # Glass panes, pad tarmac, emissive strips, corrugated sheets
}

# 24 Semantic Material Slots — ZERO diamond-plate `dark_metal` anywhere!
RF2_SLOTS: list[str] = [
    "rf2_steel_hull",        # 0: Primary heavy weathered industrial steel cladding (`painted_steel`)
    "rf2_steel_accent",      # 1: Safety burnt-orange / industrial rust-ochre accent steel (`painted_steel`)
    "rf2_steel_alt",         # 2: Industrial slate-blue / cargo container steel (`painted_steel`)
    "rf2_steel_cream",       # 3: Dirty industrial bone-white / cryo vessel steel (`painted_steel`)
    "rf2_concrete_brutal",   # 4: Poured brutalist concrete plinths, curbs & aprons (`concrete_brutalist`)
    "rf2_concrete_dark",     # 5: Soot-stained oil-dark foundation concrete (`concrete_brutalist`)
    "rf2_corrugated_rust",   # 6: Heavily weathered corrugated iron / container walls (`corrugated_rust`)
    "rf2_gunmetal",          # 7: Smooth dark forged gunmetal trusses, beams, chassis (`brushed_titanium` — NO diamond plate!)
    "rf2_raw_steel",         # 8: Satin bare machined steel flanges, crane rails, pistons (`brushed_titanium`)
    "rf2_copper_pipe",       # 9: Oxidized warm copper/bronze thermal coolant pipes (`brushed_titanium`)
    "rf2_grate",             # 10: Heavy industrial steel floor & catwalk grating (`rusty_grate` — strictly grates!)
    "rf2_asphalt_apron",     # 11: Oil-stained starport cargo apron tarmac (`asphalt_pad`)
    "rf2_pad_surface",       # 12: Heavy sci-fi freight landing pad (`make_scifi_pad_material()` — ZERO 'H'!)
    "rf2_hazard_yellow",     # 13: Worn safety yellow handrails, crane booms & spreaders (`painted_steel`)
    "rf2_rubber_matte",      # 14: Matte dark rubber hoses, cable sheaths & ergonomic seat cushions (metallic=0!)
    "rf2_int_wall_slate",    # 15: Moody dark architectural interior hall & control wall panels (`painted_steel`)
    "rf2_glass_armored",     # 16: Panoramic canted armored control-deck & crane-cab glass
    "rf2_emissive_furnace",  # 17: Blazing molten orange-amber plasma-smelter core glow
    "rf2_emissive_amber",    # 18: Warm sodium industrial high-bay lamps & thermal louvers
    "rf2_emissive_cyan",     # 19: Piercing industrial/cryo cyan floodlights & plasma containment rings
    "rf2_emissive_red",      # 20: Crisp red aviation warning strobes & airlock beacons
    "rf2_emissive_white",    # 21: High-intensity apron floodlight lamp emitters
    "rf2_ui_screens",        # 22: Crisp 2048x2048 `ui_screens_atlas.png` emissive console screens
    "rf2_signage_atlas",     # 23: Crisp 2048x2048 `scifi_signage_atlas.png` weathered architectural signage
]
RF2_SLOT_IDX: dict[str, int] = {s: i for i, s in enumerate(RF2_SLOTS)}

RF2_BIOMES: dict[str, dict[str, Any]] = {
    "cinder": {
        "display_name": "Cinder Caldera Mega-Refinery & Intermodal Starport",
        "climate": "volcanic",
        "climate_ext": 0.44,
        "climate_int": 0.08,
        "wealth": 0.44,
        "wear": 0.58,
        "steel_hull": (0.20, 0.23, 0.27),
        "steel_accent": (0.82, 0.32, 0.09),
        "steel_alt": (0.16, 0.30, 0.40),
        "steel_cream": (0.66, 0.62, 0.56),
        "concrete_brutal": (0.26, 0.26, 0.27),
        "concrete_dark": (0.11, 0.11, 0.12),
        "corrugated": (0.56, 0.34, 0.22),
        "gunmetal": (0.12, 0.14, 0.17),
        "raw_steel": (0.54, 0.58, 0.64),
        "copper": (0.74, 0.40, 0.20),
        "hazard_yellow": (0.96, 0.64, 0.08),
        "int_wall": (0.15, 0.18, 0.22),
        "glass_tint": (0.48, 0.68, 0.80),
        "furnace_col": (1.00, 0.34, 0.04),
        "amber_col": (1.00, 0.58, 0.14),
        "cyan_col": (0.12, 0.88, 1.00),
        "red_col": (1.00, 0.09, 0.05),
        "white_col": (0.94, 0.96, 1.00),
        "wet_bias": -0.08,
    },
    "hale": {
        "display_name": "Hale Arctic Cryo-Refinery & Propellant Depot",
        "climate": "arctic",
        "climate_ext": 0.58,
        "climate_int": 0.10,
        "wealth": 0.62,
        "wear": 0.42,
        "steel_hull": (0.62, 0.68, 0.75),
        "steel_accent": (0.86, 0.40, 0.12),
        "steel_alt": (0.18, 0.38, 0.58),
        "steel_cream": (0.86, 0.90, 0.95),
        "concrete_brutal": (0.52, 0.56, 0.62),
        "concrete_dark": (0.22, 0.26, 0.32),
        "corrugated": (0.52, 0.58, 0.64),
        "gunmetal": (0.18, 0.22, 0.28),
        "raw_steel": (0.74, 0.80, 0.86),
        "copper": (0.62, 0.46, 0.34),
        "hazard_yellow": (0.96, 0.72, 0.12),
        "int_wall": (0.30, 0.36, 0.44),
        "glass_tint": (0.58, 0.82, 0.96),
        "furnace_col": (0.16, 0.84, 1.00),  # Cryo-plasma core glow on Hale!
        "amber_col": (1.00, 0.68, 0.24),
        "cyan_col": (0.16, 0.92, 1.00),
        "red_col": (1.00, 0.12, 0.08),
        "white_col": (0.88, 0.96, 1.00),
        "wet_bias": -0.04,
    },
    "kharis": {
        "display_name": "Kharis Desert Ore-Refinery & Freight Stop",
        "climate": "arid",
        "climate_ext": 0.54,
        "climate_int": 0.14,
        "wealth": 0.38,
        "wear": 0.68,
        "steel_hull": (0.64, 0.50, 0.36),
        "steel_accent": (0.82, 0.36, 0.14),
        "steel_alt": (0.26, 0.42, 0.42),
        "steel_cream": (0.84, 0.74, 0.58),
        "concrete_brutal": (0.72, 0.56, 0.40),
        "concrete_dark": (0.36, 0.27, 0.19),
        "corrugated": (0.74, 0.44, 0.24),
        "gunmetal": (0.22, 0.19, 0.17),
        "raw_steel": (0.66, 0.58, 0.48),
        "copper": (0.80, 0.46, 0.24),
        "hazard_yellow": (0.96, 0.68, 0.12),
        "int_wall": (0.32, 0.27, 0.23),
        "glass_tint": (0.42, 0.68, 0.66),
        "furnace_col": (1.00, 0.44, 0.06),
        "amber_col": (1.00, 0.66, 0.20),
        "cyan_col": (0.14, 0.88, 0.82),
        "red_col": (1.00, 0.14, 0.08),
        "white_col": (1.00, 0.92, 0.80),
        "wet_bias": 0.05,
    },
}


# ==============================================================================================
# 1. Crisp 5x7 Pixel Font (for Catalogue Labels) & Real Scanned PBR Material Factory
# ==============================================================================================
_FONT_5X7: dict[str, list[str]] = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ",": ["00000", "00000", "00000", "00000", "00100", "00100", "01000"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
}


def draw_pixel_text(img, text: str, x0: int, y0: int, scale: int = 1, color=(238, 242, 248)) -> None:
    h, w, _ = img.shape
    cx = x0
    for ch in text.upper():
        rows = _FONT_5X7.get(ch, _FONT_5X7[" "])
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == "1":
                    px0 = cx + rx * scale
                    py0 = y0 + ry * scale
                    px1 = min(w, px0 + scale)
                    py1 = min(h, py0 + scale)
                    if px0 < w and py0 < h and px1 > 0 and py1 > 0:
                        img[max(0, py0):py1, max(0, px0):px1] = color
        cx += 6 * scale


def _build_atlas_material(
    mat_name: str,
    image_path: str,
    *,
    emissive_strength: float = 2.6,
    roughness: float = 0.20,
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
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.22
    if bsdf.inputs.get("Coat Roughness") is not None:
        bsdf.inputs["Coat Roughness"].default_value = 0.10

    tc = nt.nodes.new("ShaderNodeTexCoord")
    if os.path.exists(image_path):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = pbr._load_image_cached(pbr.Path(image_path), colorspace="sRGB", pack=True)
        tex.extension = "CLIP"
        nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])
        if use_alpha_mix:
            mix_col = nt.nodes.new("ShaderNodeMix")
            mix_col.data_type = "RGBA"
            nt.links.new(tex.outputs["Alpha"], mix_col.inputs[0])
            mix_col.inputs[6].default_value = (0.04, 0.045, 0.055, 1.0)
            nt.links.new(tex.outputs["Color"], mix_col.inputs[7])
            nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])
            nt.links.new(mix_col.outputs[2], bsdf.inputs["Emission Color"])

            mul = nt.nodes.new("ShaderNodeMath")
            mul.operation = "MULTIPLY"
            nt.links.new(tex.outputs["Alpha"], mul.inputs[0])
            mul.inputs[1].default_value = float(emissive_strength)
            nt.links.new(mul.outputs[0], bsdf.inputs["Emission Strength"])
        else:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = float(emissive_strength)
    else:
        bsdf.inputs["Base Color"].default_value = (0.05, 0.18, 0.25, 1.0)
        bsdf.inputs["Emission Color"].default_value = (0.14, 0.68, 0.88, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 2.2

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def get_rf2_material(slot: str, biome: str = "cinder", interior: bool = False) -> bpy.types.Material:
    """Returns a cached CC0 real-PBR layered Cycles material for `slot` in `biome`."""
    b = RF2_BIOMES.get(biome, RF2_BIOMES["cinder"])
    scope = "int" if interior else "ext"
    mat_name = f"RF2_{biome}_{scope}_{slot}"
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    climate = b["climate"]
    clim_amt = b["climate_int"] if interior else b["climate_ext"]
    wealth = b["wealth"]
    wear = b["wear"] * (0.68 if interior else 1.0)
    wb = 0.0 if interior else b["wet_bias"]

    if slot == "rf2_steel_hull":
        return pbr.get_layered_material(
            mat_name, "painted_steel", tint=b["steel_hull"], climate=climate,
            climate_amount=clim_amt * 0.72, wealth=wealth, wear=wear,
            uv_scale=0.35, rough_bias=wb, bump_strength=0.95,
        )
    if slot == "rf2_steel_accent":
        return pbr.get_layered_material(
            mat_name, "painted_steel", tint=b["steel_accent"], climate=climate,
            climate_amount=clim_amt * 0.65, wealth=wealth, wear=min(1.0, wear + 0.10),
            uv_scale=0.38, rough_bias=wb, bump_strength=0.95,
        )
    if slot == "rf2_steel_alt":
        return pbr.get_layered_material(
            mat_name, "painted_steel", tint=b["steel_alt"], climate=climate,
            climate_amount=clim_amt * 0.65, wealth=wealth, wear=wear,
            uv_scale=0.38, rough_bias=wb, bump_strength=0.95,
        )
    if slot == "rf2_steel_cream":
        return pbr.get_layered_material(
            mat_name, "painted_steel", tint=b["steel_cream"], climate=climate,
            climate_amount=clim_amt * 0.70, wealth=wealth + 0.08, wear=wear * 0.90,
            uv_scale=0.36, rough_bias=wb, bump_strength=0.85,
        )
    if slot == "rf2_concrete_brutal":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist", tint=b["concrete_brutal"], climate=climate,
            climate_amount=clim_amt * 0.88, wealth=wealth, wear=wear,
            uv_scale=0.28, rough_bias=wb * 0.7, bump_strength=1.15,
        )
    if slot == "rf2_concrete_dark":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist", tint=b["concrete_dark"], climate=climate,
            climate_amount=clim_amt * 0.75, wealth=wealth, wear=min(1.0, wear + 0.12),
            uv_scale=0.32, rough_bias=wb * 0.8, bump_strength=1.10,
        )
    if slot == "rf2_corrugated_rust":
        return pbr.get_layered_material(
            mat_name, "corrugated_rust", tint=b["corrugated"], climate=climate,
            climate_amount=clim_amt * 0.75, wealth=wealth, wear=min(1.0, wear + 0.16),
            uv_scale=0.52, rough_bias=wb, bump_strength=1.05,
        )
    if slot == "rf2_gunmetal":
        # CRITICAL: Uses smooth `brushed_titanium` — ZERO diamond-plate `dark_metal` bleed!
        return pbr.get_layered_material(
            mat_name, "brushed_titanium", tint=b["gunmetal"], climate=climate,
            climate_amount=clim_amt * 0.45, wealth=wealth, wear=wear * 0.9,
            uv_scale=0.65, rough_bias=0.14 + wb * 0.7, metallic_override=0.86,
            bump_strength=0.55,
        )
    if slot == "rf2_raw_steel":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium", tint=b["raw_steel"], climate=climate,
            climate_amount=clim_amt * 0.40, wealth=wealth + 0.10, wear=wear * 0.80,
            uv_scale=0.72, rough_bias=0.04 + wb * 0.6, metallic_override=0.92,
            bump_strength=0.50,
        )
    if slot == "rf2_copper_pipe":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium", tint=b["copper"], climate=climate,
            climate_amount=clim_amt * 0.45, wealth=wealth, wear=wear * 0.85,
            uv_scale=0.75, rough_bias=0.08 + wb * 0.5, metallic_override=0.88,
            bump_strength=0.55,
        )
    if slot == "rf2_grate":
        # Strictly on catwalks, stair treads & drainage grates!
        return pbr.get_layered_material(
            mat_name, "rusty_grate", tint=(0.48, 0.50, 0.54), climate=climate,
            climate_amount=clim_amt * 0.50, wealth=wealth, wear=wear,
            uv_scale=1.05, rough_bias=wb, bump_strength=1.15,
        )
    if slot == "rf2_asphalt_apron":
        return pbr.get_layered_material(
            mat_name, "asphalt_pad", tint=b["concrete_brutal"], climate=climate,
            climate_amount=clim_amt * 0.80, wealth=wealth, wear=wear,
            uv_scale=0.25, rough_bias=wb * 1.1, bump_strength=1.05,
        )
    if slot == "rf2_pad_surface":
        return pbr.make_scifi_pad_material(mat_name, climate=climate, wealth=wealth)
    if slot == "rf2_hazard_yellow":
        return pbr.get_layered_material(
            mat_name, "painted_steel", tint=b["hazard_yellow"], climate=climate,
            climate_amount=clim_amt * 0.55, wealth=wealth, wear=min(1.0, wear + 0.10),
            uv_scale=0.55, rough_bias=wb, bump_strength=0.85,
        )
    if slot == "rf2_rubber_matte":
        # Smooth non-metallic dark rubber/upholstery for hoses & matte ergonomic seats — ZERO diamond plate!
        return pbr.get_layered_material(
            mat_name, "interior_plaster", tint=(0.11, 0.12, 0.14), climate=climate,
            climate_amount=clim_amt * 0.25, wealth=0.75, wear=0.22,
            uv_scale=1.20, rough_bias=0.02, metallic_override=0.0, bump_strength=0.28,
        )
    if slot == "rf2_int_wall_slate":
        return pbr.get_layered_material(
            mat_name, "painted_steel", tint=b["int_wall"], climate=climate,
            climate_amount=0.06, wealth=0.68, wear=0.35,
            uv_scale=0.40, rough_bias=0.08, bump_strength=0.65,
        )
    if slot == "rf2_glass_armored":
        # Crystal-clear architectural armored thin-glass (zero refraction blur through panoramic windows!)
        mat = bpy.data.materials.new(name=mat_name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        mix = nt.nodes.new("ShaderNodeMixShader")
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.16 if interior else 0.34
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        gt = b["glass_tint"]
        if interior:
            transp.inputs["Color"].default_value = (0.78 + gt[0] * 0.20, 0.84 + gt[1] * 0.14, 0.88 + gt[2] * 0.10, 1.0)
        else:
            transp.inputs["Color"].default_value = (gt[0] * 0.45, gt[1] * 0.55, gt[2] * 0.65, 1.0)
        gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
        gloss.inputs["Color"].default_value = (0.75 + gt[0] * 0.25, 0.82 + gt[1] * 0.18, 0.90 + gt[2] * 0.10, 1.0)
        gloss.inputs["Roughness"].default_value = 0.025 if interior else 0.05
        nt.links.new(lw.outputs["Facing"], mix.inputs["Fac"])
        nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
        nt.links.new(gloss.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        return mat
    if slot == "rf2_emissive_furnace":
        return pbr.get_emissive_material(mat_name, b["furnace_col"], strength=10.0 if interior else 16.0)
    if slot == "rf2_emissive_amber":
        return pbr.get_emissive_material(mat_name, b["amber_col"], strength=7.5 if interior else 11.5)
    if slot == "rf2_emissive_cyan":
        return pbr.get_emissive_material(mat_name, b["cyan_col"], strength=7.5 if interior else 12.5)
    if slot == "rf2_emissive_red":
        return pbr.get_emissive_material(mat_name, b["red_col"], strength=12.0 if interior else 18.0)
    if slot == "rf2_emissive_white":
        return pbr.get_emissive_material(mat_name, b["white_col"], strength=10.0 if interior else 18.0)
    if slot == "rf2_ui_screens":
        return _build_atlas_material(mat_name, UI_ATLAS_PATH, emissive_strength=2.6, roughness=0.16, use_alpha_mix=False)
    if slot == "rf2_signage_atlas":
        return _build_atlas_material(mat_name, SIGNAGE_ATLAS_PATH, emissive_strength=2.2 if interior else 2.8, roughness=0.22, use_alpha_mix=True)

    return pbr.get_layered_material(mat_name, "painted_steel", tint=b["steel_hull"], climate=climate)


def get_rf2_materials_list(biome: str = "cinder", interior: bool = False) -> list[bpy.types.Material]:
    return [get_rf2_material(s, biome=biome, interior=interior) for s in RF2_SLOTS]


# ==============================================================================================
# 2. Rf2Builder — High-Density 3-Tier Industrial CAD Geometry Engine
# ==============================================================================================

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
            t2, t3 = t * t, t * t * t
            v = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append(v)
    return out


class Rf2Builder:
    """3-Tier Industrial CAD Builder with hard-surface bevel buckets, weighted normals,
    exact UV-mapped UI/signage quads, swept Bezier pipe bundles & collision hull export."""

    def __init__(self, name: str, *, pad_uv_span: float | None = None, interior: bool = False):
        self.name = name
        self.pad_uv_span = pad_uv_span
        self.interior = interior
        self.buckets: dict[str, bmesh.types.BMesh] = {}
        self.uv_quads: list[tuple[list[Vector], tuple[float, float, float, float], str]] = []
        self.colliders: list[dict[str, Any]] = []
        self.sockets: list[dict[str, Any]] = []
        self._xstack: list[Matrix] = [Matrix.Identity(4)]

    def _bm(self, bucket: str) -> bmesh.types.BMesh:
        bm = self.buckets.get(bucket)
        if bm is None:
            bm = bmesh.new()
            self.buckets[bucket] = bm
        return bm

    def push_xform(self, mat4: Matrix) -> None:
        self._xstack.append(self._xstack[-1] @ mat4)

    def pop_xform(self) -> None:
        if len(self._xstack) > 1:
            self._xstack.pop()

    def _cur(self) -> Matrix:
        return self._xstack[-1]

    def _local_mat(
        self,
        center: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> Matrix:
        return self._cur() @ Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()

    def add_socket(
        self,
        name: str,
        pos: tuple[float, float, float],
        direction: tuple[float, float, float],
        tag: str = "module_snap",
    ) -> None:
        self.sockets.append({
            "name": name,
            "pos": [round(float(v), 4) for v in pos],
            "dir": [round(float(v), 4) for v in direction],
            "tag": tag,
        })

    def add_collider_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
    ) -> None:
        cx, cy, cz = center
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        pts = [
            (cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz),
            (cx - hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz + hz),
            (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz),
        ]
        faces = [
            (0, 3, 2, 1), (4, 5, 6, 7),
            (0, 1, 5, 4), (2, 3, 7, 6),
            (1, 2, 6, 5), (3, 0, 4, 7),
        ]
        self.colliders.append({"pts": pts, "faces": faces})

    def _tag_faces(self, faces, mat: str) -> None:
        idx = RF2_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    # --- Tier 1 Primitives ---
    def add_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str,
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        bm = self._bm(bucket)
        sx, sy, sz = size
        if sx <= 1e-5 or sy <= 1e-5 or sz <= 1e-5:
            return
        m = self._local_mat(center, rot) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_beam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        depth: float,
        mat: str,
        bucket: str = "frame",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        mid = (v0 + v1) * 0.5
        quat = d.normalized().to_track_quat("Z", "Y")
        bm = self._bm(bucket)
        m = self._cur() @ Matrix.Translation(mid) @ quat.to_matrix().to_4x4() @ Matrix.Diagonal((width, depth, length, 1.0))
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_cylinder(
        self,
        center: tuple[float, float, float],
        radius: float,
        height: float,
        mat: str,
        segs: int = 20,
        bucket: str = "pipe",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        radius_top: float | None = None,
    ) -> None:
        bm = self._bm(bucket)
        rt = radius if radius_top is None else radius_top
        m = self._local_mat(center, rot)
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=radius, radius2=rt, depth=height, matrix=m,
        )
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_tube(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        mat: str,
        segs: int = 12,
        bucket: str = "pipe",
        radius_end: float | None = None,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        mid = (v0 + v1) * 0.5
        quat = d.normalized().to_track_quat("Z", "Y")
        bm = self._bm(bucket)
        m = self._cur() @ Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=radius, radius2=radius if radius_end is None else radius_end,
            depth=length, matrix=m,
        )
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_uvsphere(
        self,
        center: tuple[float, float, float],
        radius: tuple[float, float, float],
        mat: str,
        u_segs: int = 36,
        v_rings: int = 20,
        bucket: str = "pipe",
    ) -> None:
        bm = self._bm(bucket)
        m = self._local_mat(center) @ Matrix.Diagonal((radius[0], radius[1], radius[2], 1.0))
        res = bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_rings, radius=1.0, matrix=m)
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_prism(
        self,
        pts_xy: list[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str,
        bucket: str = "mega",
    ) -> None:
        bm = self._bm(bucket)
        cur = self._cur()
        n = len(pts_xy)
        bot = [bm.verts.new(cur @ Vector((x, y, z0))) for x, y in pts_xy]
        top = [bm.verts.new(cur @ Vector((x, y, z1))) for x, y in pts_xy]
        faces = []
        try:
            faces.append(bm.faces.new(list(reversed(bot))))
        except ValueError:
            pass
        try:
            faces.append(bm.faces.new(top))
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                faces.append(bm.faces.new([bot[i], bot[j], top[j], top[i]]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_tapered_prism(
        self,
        pts_bot: list[tuple[float, float]],
        pts_top: list[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str,
        bucket: str = "mega",
    ) -> None:
        bm = self._bm(bucket)
        cur = self._cur()
        n = len(pts_bot)
        bot = [bm.verts.new(cur @ Vector((x, y, z0))) for x, y in pts_bot]
        top = [bm.verts.new(cur @ Vector((x, y, z1))) for x, y in pts_top]
        faces = []
        try:
            faces.append(bm.faces.new(list(reversed(bot))))
        except ValueError:
            pass
        try:
            faces.append(bm.faces.new(top))
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                faces.append(bm.faces.new([bot[i], bot[j], top[j], top[i]]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_torus_ring(
        self,
        center: tuple[float, float, float],
        major_r: float,
        minor_r: float,
        mat: str,
        major_segs: int = 24,
        minor_segs: int = 10,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        bucket: str = "pipe",
    ) -> None:
        bm = self._bm(bucket)
        m = self._local_mat(center, rot)
        rings: list[list[bmesh.types.BMVert]] = []
        for i in range(major_segs):
            a = 2.0 * math.pi * i / major_segs
            ca, sa = math.cos(a), math.sin(a)
            ring = []
            for j in range(minor_segs):
                b = 2.0 * math.pi * j / minor_segs
                r = major_r + minor_r * math.cos(b)
                z = minor_r * math.sin(b)
                ring.append(bm.verts.new(m @ Vector((r * ca, r * sa, z))))
            rings.append(ring)
        faces = []
        for i in range(major_segs):
            ni = (i + 1) % major_segs
            for j in range(minor_segs):
                nj = (j + 1) % minor_segs
                try:
                    faces.append(bm.faces.new([rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]]))
                except ValueError:
                    pass
        self._tag_faces(faces, mat)

    def add_bezier_pipe(
        self,
        control_pts: Sequence[tuple[float, float, float]],
        radius: float,
        mat: str,
        *,
        flange_mat: str = "rf2_gunmetal",
        segs_per_span: int = 5,
        radial_segs: int = 12,
        add_flanges: bool = True,
        flange_every: int = 5,
    ) -> None:
        """Sweeps a smooth continuous 3D Catmull-Rom pipe with bolted collar flanges."""
        pts = _catmull_rom(control_pts, segs=segs_per_span)
        if len(pts) < 2:
            return
        bm = self._bm("pipe")
        cur = self._cur()
        rings: list[list[bmesh.types.BMVert]] = []
        prev_u = Vector((1.0, 0.0, 0.0))
        for idx, p in enumerate(pts):
            if idx == 0:
                tang = (pts[1] - pts[0]).normalized()
            elif idx == len(pts) - 1:
                tang = (pts[-1] - pts[-2]).normalized()
            else:
                tang = (pts[idx + 1] - pts[idx - 1]).normalized()
            if tang.length < 1e-5:
                tang = Vector((0.0, 0.0, 1.0))
            if abs(tang.dot(prev_u)) > 0.92:
                prev_u = Vector((0.0, 1.0, 0.0)) if abs(tang.y) < 0.8 else Vector((1.0, 0.0, 0.0))
            u = (prev_u - tang * prev_u.dot(tang)).normalized()
            v = tang.cross(u).normalized()
            prev_u = u
            ring = []
            for j in range(radial_segs):
                ang = 2.0 * math.pi * j / radial_segs
                pt = p + (u * math.cos(ang) + v * math.sin(ang)) * radius
                ring.append(bm.verts.new(cur @ pt))
            rings.append(ring)

        faces = []
        for i in range(len(rings) - 1):
            for j in range(radial_segs):
                nj = (j + 1) % radial_segs
                try:
                    faces.append(bm.faces.new([rings[i][j], rings[i][nj], rings[i + 1][nj], rings[i + 1][j]]))
                except ValueError:
                    pass
        try:
            faces.append(bm.faces.new(list(reversed(rings[0]))))
            faces.append(bm.faces.new(rings[-1]))
        except ValueError:
            pass
        self._tag_faces(faces, mat)

        if add_flanges and len(pts) >= 3:
            for idx in range(0, len(pts), max(2, flange_every)):
                if idx == 0:
                    d = (pts[1] - pts[0]).normalized()
                elif idx == len(pts) - 1:
                    d = (pts[-1] - pts[-2]).normalized()
                else:
                    d = (pts[idx + 1] - pts[idx - 1]).normalized()
                p = pts[idx]
                self.add_tube(
                    tuple(p - d * max(0.05, radius * 0.32)),
                    tuple(p + d * max(0.05, radius * 0.32)),
                    radius * 1.34, flange_mat, segs=radial_segs, bucket="fine",
                )

    # --- Tier 2 & 3 Industrial CAD Subcomponents ---
    def add_ibeam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        depth: float,
        mat: str,
        *,
        flange_t: float | None = None,
        web_t: float | None = None,
        stiffeners: int = 0,
        bucket: str = "frame",
    ) -> None:
        """True 3-part structural steel I-beam / H-column with optional welded web stiffeners."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        ft = flange_t if flange_t is not None else max(0.035, depth * 0.16)
        wt = web_t if web_t is not None else max(0.03, width * 0.16)
        mid = (v0 + v1) * 0.5
        quat = d.normalized().to_track_quat("Z", "Y")
        self.push_xform(Matrix.Translation(mid) @ quat.to_matrix().to_4x4())
        # Web + 2 Flanges
        self.add_box((0.0, 0.0, 0.0), (wt, depth - 2.0 * ft, length), mat, bucket=bucket)
        self.add_box((0.0,  depth * 0.5 - ft * 0.5, 0.0), (width, ft, length), mat, bucket=bucket)
        self.add_box((0.0, -depth * 0.5 + ft * 0.5, 0.0), (width, ft, length), mat, bucket=bucket)
        if stiffeners > 0:
            for i in range(stiffeners):
                z = -length * 0.42 + length * 0.84 * (i / max(1, stiffeners - 1)) if stiffeners > 1 else 0.0
                self.add_box((0.0, 0.0, z), (width * 0.94, depth - 2.0 * ft, ft * 0.7), mat, bucket="fine")
        self.pop_xform()

    def add_warren_truss(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        height: float,
        bays: int,
        mat: str = "rf2_gunmetal",
        chord_r: float = 0.11,
        diag_r: float = 0.075,
        gusset_mat: str = "rf2_steel_accent",
    ) -> None:
        """Dense 3D 4-chord industrial Warren lattice girder with triangulated diagonals & gussets."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 0.2:
            return
        mid = (v0 + v1) * 0.5
        quat = d.normalized().to_track_quat("Z", "Y")
        self.push_xform(Matrix.Translation(mid) @ quat.to_matrix().to_4x4())
        hw, hh, hl = width * 0.5, height * 0.5, length * 0.5
        # 4 longitudinal chords
        for sx in (-hw, hw):
            for sy in (-hh, hh):
                self.add_box((sx, sy, 0.0), (chord_r * 2.0, chord_r * 2.0, length), mat, bucket="frame")
        # Bay cross-frames + alternating Warren diagonals on all 4 faces
        step = length / max(1, bays)
        for i in range(bays + 1):
            z = -hl + i * step
            self.add_box((0.0, -hh, z), (width, diag_r * 1.8, diag_r * 1.8), mat, bucket="frame")
            self.add_box((0.0,  hh, z), (width, diag_r * 1.8, diag_r * 1.8), mat, bucket="frame")
            self.add_box((-hw, 0.0, z), (diag_r * 1.8, height, diag_r * 1.8), mat, bucket="frame")
            self.add_box(( hw, 0.0, z), (diag_r * 1.8, height, diag_r * 1.8), mat, bucket="frame")
            # Bolted corner gusset plates
            for sx in (-hw, hw):
                for sy in (-hh, hh):
                    self.add_box((sx, sy, z), (chord_r * 2.7, chord_r * 2.7, chord_r * 2.4), gusset_mat, bucket="fine")
            if i < bays:
                zn = z + step
                if i % 2 == 0:
                    self.add_beam((-hw, -hh, z), (-hw,  hh, zn), diag_r * 1.6, diag_r * 1.6, mat, bucket="frame")
                    self.add_beam(( hw, -hh, z), ( hw,  hh, zn), diag_r * 1.6, diag_r * 1.6, mat, bucket="frame")
                    self.add_beam((-hw,  hh, z), ( hw,  hh, zn), diag_r * 1.4, diag_r * 1.4, mat, bucket="frame")
                    self.add_beam((-hw, -hh, z), ( hw, -hh, zn), diag_r * 1.4, diag_r * 1.4, mat, bucket="frame")
                else:
                    self.add_beam((-hw,  hh, z), (-hw, -hh, zn), diag_r * 1.6, diag_r * 1.6, mat, bucket="frame")
                    self.add_beam(( hw,  hh, z), ( hw, -hh, zn), diag_r * 1.6, diag_r * 1.6, mat, bucket="frame")
                    self.add_beam(( hw,  hh, z), (-hw,  hh, zn), diag_r * 1.4, diag_r * 1.4, mat, bucket="frame")
                    self.add_beam(( hw, -hh, z), (-hw, -hh, zn), diag_r * 1.4, diag_r * 1.4, mat, bucket="frame")
        self.pop_xform()

    def add_paneled_cladding(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        thickness: float,
        nx: int,
        nz: int,
        mat: str,
        *,
        seam_mat: str = "rf2_gunmetal",
        gap: float = 0.08,
        rot_z: float = 0.0,
        add_bolts: bool = True,
        bucket: str = "plate",
    ) -> None:
        """Segmented chamfered industrial cladding panels over recessed dark seams + corner bolts."""
        self.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot_z, 4, "Z"))
        self.add_box((0.0, 0.0, 0.0), (width - 0.04, thickness * 0.55, height - 0.04), seam_mat, bucket="frame")
        pw = (width - gap * (nx + 1)) / max(1, nx)
        ph = (height - gap * (nz + 1)) / max(1, nz)
        for ix in range(nx):
            for iz in range(nz):
                lx = -width * 0.5 + gap + pw * 0.5 + ix * (pw + gap)
                lz = -height * 0.5 + gap + ph * 0.5 + iz * (ph + gap)
                self.add_box((lx, -thickness * 0.28, lz), (pw, thickness * 0.56, ph), mat, bucket=bucket)
                if add_bolts:
                    for bx in (-pw * 0.40, pw * 0.40):
                        for bz in (-ph * 0.40, ph * 0.40):
                            self.add_box((lx + bx, -thickness * 0.58, lz + bz), (0.075, 0.055, 0.075), "rf2_raw_steel", bucket="fine")
        self.pop_xform()

    def add_louver_bank(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float,
        n_blades: int = 8,
        *,
        frame_mat: str = "rf2_gunmetal",
        blade_mat: str = "rf2_steel_hull",
        back_mat: str = "rf2_emissive_furnace",
        rot_z: float = 0.0,
    ) -> None:
        """Recessed furnace/HVAC storm louver bank with pitched 3D blades and dark or glowing plenum."""
        self.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot_z, 4, "Z"))
        ft = min(0.16, width * 0.08, height * 0.08)
        self.add_box((0.0, 0.0,  height * 0.5 - ft * 0.5), (width, depth, ft), frame_mat, bucket="frame")
        self.add_box((0.0, 0.0, -height * 0.5 + ft * 0.5), (width, depth, ft), frame_mat, bucket="frame")
        for dx in (-width * 0.5 + ft * 0.5, 0.0, width * 0.5 - ft * 0.5):
            self.add_box((dx, 0.0, 0.0), (ft, depth, height), frame_mat, bucket="frame")
        self.add_box((0.0, depth * 0.36, 0.0), (width - ft * 1.2, 0.10, height - ft * 1.2), back_mat, bucket="raw")
        step = (height - ft * 2.0) / max(1, n_blades)
        for i in range(n_blades):
            lz = -height * 0.5 + ft + (i + 0.5) * step
            self.add_box((0.0, -depth * 0.08, lz), (width - ft * 1.6, depth * 0.74, max(0.05, step * 0.32)),
                         blade_mat, bucket="frame", rot=(math.radians(28), 0.0, 0.0))
        self.pop_xform()

    def add_corrugated_panel(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float,
        ribs: int,
        mat: str = "rf2_corrugated_rust",
        rot_z: float = 0.0,
        vertical: bool = True,
    ) -> None:
        """True 3D folded corrugated metal cladding panel (no flat boxes!)."""
        self.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot_z, 4, "Z"))
        self.add_box((0.0, depth * 0.25, 0.0), (width, depth * 0.45, height), mat, bucket="raw")
        if vertical:
            step = width / max(1, ribs)
            for i in range(ribs):
                lx = -width * 0.5 + (i + 0.5) * step
                self.add_box((lx, -depth * 0.22, 0.0), (step * 0.52, depth * 0.56, height - 0.04), mat, bucket="frame")
        else:
            step = height / max(1, ribs)
            for i in range(ribs):
                lz = -height * 0.5 + (i + 0.5) * step
                self.add_box((0.0, -depth * 0.22, lz), (width - 0.04, depth * 0.56, step * 0.52), mat, bucket="frame")
        self.pop_xform()

    def add_catwalk_run(
        self,
        center: tuple[float, float, float],
        length: float,
        depth: float = 1.45,
        rot_z: float = 0.0,
        *,
        rail_front: bool = True,
        rail_back: bool = False,
        rail_mat: str = "rf2_hazard_yellow",
        frame_mat: str = "rf2_gunmetal",
        brackets: bool = True,
    ) -> None:
        """Industrial grated maintenance catwalk with perimeter channels, kickplates, stanchions & handrails."""
        self.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot_z, 4, "Z"))
        # Grating deck + steel channel curbs
        self.add_box((0.0, 0.0, -0.05), (length - 0.06, depth - 0.14, 0.09), "rf2_grate", bucket="raw")
        self.add_box((0.0, -depth * 0.5 + 0.05, -0.06), (length, 0.10, 0.18), frame_mat, bucket="frame")
        self.add_box((0.0,  depth * 0.5 - 0.05, -0.06), (length, 0.10, 0.18), frame_mat, bucket="frame")
        n_posts = max(2, int(length / 1.8) + 1)
        for ry_flag, ry in ((rail_front, -depth * 0.5 + 0.06), (rail_back, depth * 0.5 - 0.06)):
            if not ry_flag:
                continue
            self.add_box((0.0, ry, 0.11), (length, 0.04, 0.16), rail_mat, bucket="frame")
            self.add_box((0.0, ry, 0.58), (length, 0.045, 0.045), rail_mat, bucket="fine")
            self.add_box((0.0, ry, 1.08), (length, 0.065, 0.065), rail_mat, bucket="frame")
            for i in range(n_posts):
                px = -length * 0.5 + 0.08 + (length - 0.16) * i / max(1, n_posts - 1)
                self.add_box((px, ry, 0.54), (0.06, 0.06, 1.08), rail_mat, bucket="fine")
        if brackets:
            for i in range(n_posts):
                px = -length * 0.5 + 0.18 + (length - 0.36) * i / max(1, n_posts - 1)
                self.add_box((px, 0.0, -0.14), (0.10, depth, 0.12), frame_mat, bucket="frame")
                self.add_beam((px, -depth * 0.44, -0.16), (px, depth * 0.44, -depth * 0.68), 0.09, 0.09, frame_mat, bucket="frame")
        self.pop_xform()

    def add_valve_handwheel(
        self,
        center: tuple[float, float, float],
        radius: float = 0.26,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        wheel_mat: str = "rf2_steel_accent",
        body_mat: str = "rf2_gunmetal",
    ) -> None:
        """Industrial pipe valve body, bonnet, stem & spoked red/orange handwheel."""
        self.push_xform(Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4())
        self.add_cylinder((0.0, 0.0, 0.0), radius * 0.42, radius * 0.9, body_mat, segs=12, bucket="fine")
        self.add_cylinder((0.0, 0.0, radius * 0.65), radius * 0.14, radius * 0.85, "rf2_raw_steel", segs=10, bucket="fine")
        self.add_torus_ring((0.0, 0.0, radius * 1.05), radius, radius * 0.13, wheel_mat, major_segs=16, minor_segs=8, bucket="pipe")
        for k in range(4):
            a = k * math.pi * 0.5
            self.add_beam((0.0, 0.0, radius * 1.05), (math.cos(a) * radius, math.sin(a) * radius, radius * 1.05),
                          radius * 0.11, radius * 0.11, wheel_mat, bucket="fine")
        self.pop_xform()

    def add_caged_lamp(
        self,
        center: tuple[float, float, float],
        width: float = 1.2,
        height: float = 0.28,
        depth: float = 0.34,
        emit_mat: str = "rf2_emissive_amber",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Hooded heavy industrial luminaire with protective wire cage bars and glowing lamp tube."""
        self.push_xform(Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4())
        self.add_box((0.0, 0.0, height * 0.22), (width + 0.14, depth, height * 0.56), "rf2_gunmetal", bucket="frame")
        self.add_box((0.0, 0.0, -height * 0.16), (width, depth * 0.62, height * 0.36), emit_mat, bucket="raw")
        for sx in (-width * 0.42, -width * 0.14, width * 0.14, width * 0.42):
            self.add_box((sx, 0.0, -height * 0.22), (0.03, depth * 0.82, height * 0.48), "rf2_raw_steel", bucket="fine")
        self.pop_xform()

    def add_beacon_mast(
        self,
        base: tuple[float, float, float],
        height: float = 2.8,
        emit_mat: str = "rf2_emissive_red",
    ) -> None:
        bx, by, bz = base
        self.add_cylinder((bx, by, bz + 0.12), 0.18, 0.24, "rf2_gunmetal", segs=10, bucket="fine")
        self.add_cylinder((bx, by, bz + height * 0.5), 0.055, height, "rf2_raw_steel", segs=10, bucket="pipe", radius_top=0.028)
        self.add_cylinder((bx, by, bz + height + 0.12), 0.14, 0.24, emit_mat, segs=12, bucket="raw")
        self.add_torus_ring((bx, by, bz + height + 0.12), 0.19, 0.022, "rf2_gunmetal", major_segs=12, minor_segs=6, bucket="fine")

    def add_caged_ladder(
        self,
        base: tuple[float, float, float],
        height: float,
        rot_z: float = 0.0,
        cage_start: float = 2.4,
    ) -> None:
        """Vertical steel maintenance ladder with individual rungs and safety hoops."""
        self.push_xform(Matrix.Translation(Vector(base)) @ Matrix.Rotation(rot_z, 4, "Z"))
        w = 0.52
        for sx in (-w * 0.5, w * 0.5):
            self.add_box((sx, 0.0, height * 0.5), (0.045, 0.06, height), "rf2_hazard_yellow", bucket="fine")
        n_rungs = max(4, int(height / 0.36))
        for i in range(n_rungs):
            z = 0.22 + i * (height - 0.36) / max(1, n_rungs - 1)
            self.add_tube((-w * 0.5, 0.0, z), (w * 0.5, 0.0, z), 0.018, "rf2_raw_steel", segs=8, bucket="fine")
        # Safety cage hoops above cage_start
        if height > cage_start + 0.8:
            z = cage_start
            while z <= height - 0.2:
                for k in range(8):
                    a0 = math.pi * k / 8.0
                    a1 = math.pi * (k + 1) / 8.0
                    p0 = (0.44 * math.cos(a0), -0.36 - 0.42 * math.sin(a0), z)
                    p1 = (0.44 * math.cos(a1), -0.36 - 0.42 * math.sin(a1), z)
                    self.add_beam(p0, p1, 0.032, 0.032, "rf2_hazard_yellow", bucket="fine")
                z += 1.35
            for ang in (math.pi * 0.22, math.pi * 0.5, math.pi * 0.78):
                cx = 0.44 * math.cos(ang)
                cy = -0.36 - 0.42 * math.sin(ang)
                self.add_box((cx, cy, (cage_start + height) * 0.5), (0.03, 0.03, height - cage_start), "rf2_hazard_yellow", bucket="fine")
        self.pop_xform()

    def add_ergonomic_chair(
        self,
        pos: tuple[float, float, float],
        yaw_deg: float = 0.0,
        accent_mat: str = "rf2_steel_accent",
    ) -> None:
        """Sculpted matte aerospace/industrial operator chair — ZERO diamond plate!"""
        self.push_xform(Matrix.Translation(Vector(pos)) @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z"))
        # 5-star caster base + pneumatic stem
        self.add_cylinder((0.0, 0.0, 0.26), 0.045, 0.42, "rf2_raw_steel", segs=12, bucket="pipe")
        self.add_cylinder((0.0, 0.0, 0.14), 0.075, 0.12, "rf2_gunmetal", segs=12, bucket="fine")
        for k in range(5):
            a = 2.0 * math.pi * k / 5.0
            x1, y1 = 0.34 * math.cos(a), 0.34 * math.sin(a)
            self.add_beam((0.0, 0.0, 0.12), (x1, y1, 0.065), 0.048, 0.042, "rf2_gunmetal", bucket="frame")
            self.add_cylinder((x1, y1, 0.032), 0.032, 0.04, "rf2_rubber_matte", segs=10, bucket="pipe", rot=(math.pi * 0.5, 0.0, a))
        # Matte sculpted seat pan + bolsters
        self.add_box((0.0, 0.02, 0.47), (0.50, 0.48, 0.085), "rf2_rubber_matte", bucket="frame")
        self.add_box((0.0, 0.02, 0.425), (0.46, 0.44, 0.04), "rf2_gunmetal", bucket="frame")
        for sx in (-0.23, 0.23):
            self.add_box((sx, 0.02, 0.50), (0.07, 0.44, 0.06), accent_mat, bucket="frame")
            # Armrest uprights + matte arm pads
            self.add_box((sx * 1.18, -0.02, 0.57), (0.04, 0.06, 0.22), "rf2_gunmetal", bucket="fine")
            self.add_box((sx * 1.18, 0.02, 0.68), (0.085, 0.32, 0.038), "rf2_rubber_matte", bucket="frame")
        # Curved multi-segment ergonomic backrest + matte headrest (ZERO diamond plate!)
        self.add_box((0.0, -0.22, 0.66), (0.14, 0.055, 0.44), "rf2_gunmetal", bucket="frame", rot=(math.radians(-12), 0.0, 0.0))
        self.add_box((0.0, -0.20, 0.72), (0.46, 0.075, 0.36), "rf2_rubber_matte", bucket="frame", rot=(math.radians(-10), 0.0, 0.0))
        self.add_box((0.0, -0.24, 0.99), (0.40, 0.070, 0.22), "rf2_rubber_matte", bucket="frame", rot=(math.radians(-14), 0.0, 0.0))
        self.add_box((0.0, -0.265, 1.15), (0.28, 0.068, 0.14), "rf2_rubber_matte", bucket="frame", rot=(math.radians(-6), 0.0, 0.0))
        self.add_box((0.0, -0.295, 1.15), (0.24, 0.025, 0.10), "rf2_gunmetal", bucket="fine", rot=(math.radians(-6), 0.0, 0.0))
        self.pop_xform()

    def _add_uv_quad(
        self,
        w: float,
        h: float,
        u0: float,
        u1: float,
        v0: float,
        v1: float,
        mat: str,
        mat4: Matrix,
    ) -> None:
        """Exact UV-mapped quad facing +Y in local space (readable left-to-right from +Y)."""
        hw, hh = w * 0.5, h * 0.5
        pts = [
            mat4 @ Vector(( hw, 0.0, -hh)),
            mat4 @ Vector((-hw, 0.0, -hh)),
            mat4 @ Vector((-hw, 0.0,  hh)),
            mat4 @ Vector(( hw, 0.0,  hh)),
        ]
        self.uv_quads.append((pts, (u0, u1, v0, v1), mat))

    def add_ui_screen(
        self,
        center: tuple[float, float, float],
        w: float,
        h: float,
        tile_key: str = "REF-15",
        *,
        yaw_deg: float = 0.0,
        pitch_deg: float = 0.0,
        with_bezel: bool = True,
    ) -> None:
        """Adds a crisp UV-mapped `ui_screens_atlas.png` monitor inside a hooded gunmetal bezel.
        Default front faces +Y (text reads left-to-right when viewed from +Y)."""
        col, row = UI_TILES.get(tile_key, (2, 3))
        u0 = col * 0.25 + 0.004
        u1 = (col + 1) * 0.25 - 0.004
        v1 = 1.0 - row * 0.25 - 0.004
        v0 = 1.0 - (row + 1) * 0.25 + 0.004
        m = self._local_mat(center, (math.radians(pitch_deg), 0.0, math.radians(yaw_deg)))
        self._add_uv_quad(w, h, u0, u1, v0, v1, "rf2_ui_screens", m @ Matrix.Translation((0.0, 0.015, 0.0)))
        if with_bezel:
            self.push_xform(Matrix.Translation(Vector(center)) @ Euler((math.radians(pitch_deg), 0.0, math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4())
            bt, bd = 0.042, 0.095
            self.add_box((0.0, -bd * 0.5, 0.0), (w + 2 * bt, bd, h + 2 * bt), "rf2_gunmetal", bucket="plate")
            self.add_box((0.0, 0.036, h * 0.5 + bt * 0.5), (w + 2 * bt, 0.095, bt), "rf2_gunmetal", bucket="frame")
            self.add_box((0.0, 0.018, -h * 0.5 - bt * 0.5), (w + 2 * bt, 0.048, bt), "rf2_gunmetal", bucket="frame")
            self.add_box((-w * 0.5 - bt * 0.5, 0.018, 0.0), (bt, 0.048, h), "rf2_gunmetal", bucket="frame")
            self.add_box(( w * 0.5 + bt * 0.5, 0.018, 0.0), (bt, 0.048, h), "rf2_gunmetal", bucket="frame")
            self.add_box((-w * 0.36, 0.042, -h * 0.5 - bt * 0.5), (0.055, 0.014, 0.016), "rf2_emissive_cyan", bucket="raw")
            self.pop_xform()

    def add_signage_plate(
        self,
        center: tuple[float, float, float],
        w: float,
        h: float,
        sign_id: str = "hangar_bay_01",
        *,
        yaw_deg: float = 0.0,
        pitch_deg: float = 0.0,
        double_sided: bool = False,
        with_frame: bool = True,
        glow_mat: str = "rf2_emissive_amber",
    ) -> None:
        """Adds a crisp UV-mapped `scifi_signage_atlas.png` industrial signage plate with bolted steel frame.
        Default front faces +Y (text reads left-to-right when viewed from +Y)."""
        u0, u1, v0, v1 = SIGNAGE_UV_RECTS.get(sign_id, SIGNAGE_UV_RECTS["hangar_bay_01"])
        m = self._local_mat(center, (math.radians(pitch_deg), 0.0, math.radians(yaw_deg)))
        self._add_uv_quad(w, h, u0, u1, v0, v1, "rf2_signage_atlas", m @ Matrix.Translation((0.0, 0.024, 0.0)))
        if double_sided:
            m_b = m @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation((0.0, 0.024, 0.0))
            self._add_uv_quad(w, h, u0, u1, v0, v1, "rf2_signage_atlas", m_b)
        if with_frame:
            self.push_xform(Matrix.Translation(Vector(center)) @ Euler((math.radians(pitch_deg), 0.0, math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4())
            self.add_box((0.0, 0.0, 0.0), (w + 0.08, 0.036, h + 0.08), "rf2_gunmetal", bucket="frame")
            self.add_box((0.0, 0.0,  h * 0.5 + 0.05), (w + 0.14, 0.075, 0.055), "rf2_gunmetal", bucket="frame")
            self.add_box((0.0, 0.0, -h * 0.5 - 0.05), (w + 0.14, 0.075, 0.055), "rf2_gunmetal", bucket="frame")
            self.add_box((0.0, 0.038,  h * 0.5 + 0.022), (w * 0.90, 0.014, 0.022), glow_mat, bucket="raw")
            self.add_box((0.0, 0.038, -h * 0.5 - 0.022), (w * 0.90, 0.014, 0.022), glow_mat, bucket="raw")
            for sx in (-w * 0.5 - 0.045, w * 0.5 + 0.045):
                self.add_box((sx, 0.0, 0.0), (0.05, 0.07, h + 0.14), "rf2_steel_accent", bucket="frame")
            self.pop_xform()

    # --- Mesh Finalization (BEVEL + set_sharp_from_angle + WEIGHTED_NORMAL + UV Preservation) ---
    def _eval_bucket(self, bucket: str, bm: bmesh.types.BMesh) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for _ in RF2_SLOTS:
            mesh.materials.append(None)

        obj = bpy.data.objects.new(f"{self.name}_{bucket}", mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = RF2_BUCKETS[bucket]
        if b_width > 0.0 and b_segs > 0:
            bev = obj.modifiers.new("Bevel", "BEVEL")
            bev.width = b_width
            bev.segments = b_segs
            bev.limit_method = "ANGLE"
            bev.angle_limit = math.radians(angle_deg)
            bev.harden_normals = False
            bev.use_clamp_overlap = True

        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        try:
            mesh.set_sharp_from_angle(angle=math.radians(angle_deg))
        except Exception:
            pass
        if bucket not in ("raw", "pipe"):
            try:
                wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
                wn.keep_sharp = True
            except Exception:
                pass

        dg = bpy.context.evaluated_depsgraph_get()
        eval_obj = obj.evaluated_get(dg)
        new_mesh = bpy.data.meshes.new_from_object(eval_obj)
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)

        # Box-projected metric UVs (except pad surface which maps exact [0..1])
        bm2 = bmesh.new()
        bm2.from_mesh(new_mesh)
        uv_layer = bm2.loops.layers.uv.verify()
        pad_idx = RF2_SLOT_IDX["rf2_pad_surface"]
        for f in bm2.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            if self.pad_uv_span is not None and f.material_index == pad_idx and az >= 0.7:
                half = self.pad_uv_span * 0.5
                for lp in f.loops:
                    co = lp.vert.co
                    lp[uv_layer].uv = ((co.x + half) / self.pad_uv_span, (co.y + half) / self.pad_uv_span)
            else:
                for lp in f.loops:
                    co = lp.vert.co
                    if az >= ax and az >= ay:
                        u, v = co.x * 0.25, co.y * 0.25
                    elif ax >= ay:
                        u, v = co.y * 0.25, co.z * 0.25
                    else:
                        u, v = co.x * 0.25, co.z * 0.25
                    lp[uv_layer].uv = (u, v)
        bm2.to_mesh(new_mesh)
        bm2.free()

        out_obj = bpy.data.objects.new(f"{self.name}_{bucket}", new_mesh)
        bpy.context.scene.collection.objects.link(out_obj)
        return out_obj

    def _make_uv_quads_obj(self) -> bpy.types.Object | None:
        if not self.uv_quads:
            return None
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.verify()
        for pts, (u0, u1, v0, v1), mat in self.uv_quads:
            vs = [bm.verts.new(p) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = RF2_SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_uvquads")
        bm.to_mesh(mesh)
        bm.free()
        for _ in RF2_SLOTS:
            mesh.materials.append(None)
        obj = bpy.data.objects.new(f"{self.name}_uvquads", mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finish(self, biome: str = "cinder") -> tuple[bpy.types.Object, bpy.types.Object | None]:
        parts: list[bpy.types.Object] = []
        for bucket, bm in self.buckets.items():
            if len(bm.verts) == 0:
                bm.free()
                continue
            parts.append(self._eval_bucket(bucket, bm))
        self.buckets.clear()

        uv_obj = self._make_uv_quads_obj()
        if uv_obj is not None:
            parts.append(uv_obj)

        final_bm = bmesh.new()
        final_uv = final_bm.loops.layers.uv.verify()
        used_indices: set[int] = set()

        for p_obj in parts:
            src_bm = bmesh.new()
            src_bm.from_mesh(p_obj.data)
            src_uv = src_bm.loops.layers.uv.active
            vmap = {v.index: final_bm.verts.new(v.co) for v in src_bm.verts}
            for f in src_bm.faces:
                try:
                    nf = final_bm.faces.new([vmap[v.index] for v in f.verts])
                    nf.material_index = f.material_index
                    nf.smooth = f.smooth
                    used_indices.add(f.material_index)
                    if src_uv is not None:
                        for slp, nlp in zip(f.loops, nf.loops):
                            nlp[final_uv].uv = slp[src_uv].uv
                except ValueError:
                    pass
            src_bm.free()
            pm = p_obj.data
            bpy.data.objects.remove(p_obj, do_unlink=True)
            bpy.data.meshes.remove(pm)

        sorted_used = sorted(used_indices)
        remap = {old_i: new_i for new_i, old_i in enumerate(sorted_used)}
        for f in final_bm.faces:
            f.material_index = remap[f.material_index]

        final_mesh = bpy.data.meshes.new(self.name)
        final_bm.to_mesh(final_mesh)
        final_bm.free()

        mats = get_rf2_materials_list(biome=biome, interior=self.interior)
        for old_i in sorted_used:
            final_mesh.materials.append(mats[old_i])

        try:
            final_mesh.set_sharp_from_angle(angle=math.radians(34.0))
        except Exception:
            pass

        final_obj = bpy.data.objects.new(self.name, final_mesh)
        final_obj["rf2_slots"] = [RF2_SLOTS[i] for i in sorted_used]
        final_obj["rf2_interior"] = self.interior
        bpy.context.scene.collection.objects.link(final_obj)

        # Build collision proxy object
        col_obj: bpy.types.Object | None = None
        if self.colliders:
            cbm = bmesh.new()
            for cdef in self.colliders:
                vs = [cbm.verts.new(Vector(p)) for p in cdef["pts"]]
                for fi in cdef["faces"]:
                    try:
                        cbm.faces.new([vs[i] for i in fi])
                    except ValueError:
                        pass
            bmesh.ops.recalc_face_normals(cbm, faces=cbm.faces)
            cmesh = bpy.data.meshes.new(f"{self.name}_c")
            cbm.to_mesh(cmesh)
            cbm.free()
            col_obj = bpy.data.objects.new(f"{self.name}_c", cmesh)
            bpy.context.scene.collection.objects.link(col_obj)

        return final_obj, col_obj


# ==============================================================================================
# 3. Group 1 — Colossal Cracking, Smelting & Tank Infrastructure (8 Parts)
# ==============================================================================================

def build_rf2_cracker_base_16m() -> Rf2Builder:
    """1. Massive brutalist concrete & I-beam truss foundation plinth housing glowing furnace crucibles,
    heavy manifold valves, maintenance stairs & -6m terrain-embedding skirt."""
    b = Rf2Builder("rf2_cracker_base_16m")
    # Deep -6m concrete foundation skirt + chamfered plinth core
    b.add_box((0.0, 0.0, RF2_SKIRT_DEPTH * 0.5), (16.4, 16.4, -RF2_SKIRT_DEPTH), "rf2_concrete_dark", bucket="mega")
    b.add_tapered_prism(
        [(-8.0, -8.0), (8.0, -8.0), (8.0, 8.0), (-8.0, 8.0)],
        [(-7.2, -7.2), (7.2, -7.2), (7.2, 7.2), (-7.2, 7.2)],
        0.0, 4.4, "rf2_concrete_brutal", bucket="mega",
    )
    # Central furnace reactor chamber (Z=4.4..16.0)
    b.add_cylinder((0.0, 0.0, 10.2), 4.6, 11.6, "rf2_steel_hull", segs=24, bucket="pipe")
    for z in (5.2, 8.2, 11.4, 14.8):
        b.add_cylinder((0.0, 0.0, z), 5.05, 0.58, "rf2_gunmetal", segs=24, bucket="plate")
        b.add_torus_ring((0.0, 0.0, z + 0.35), 4.92, 0.14, "rf2_steel_accent", major_segs=24, minor_segs=8)

    # 4 colossal angled corner concrete buttresses + heavy H-column exoskeleton piers
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx, by = sx * 6.4, sy * 6.4
            b.add_tapered_prism(
                [(bx - 1.5, by - 1.5), (bx + 1.5, by - 1.5), (bx + 1.5, by + 1.5), (bx - 1.5, by + 1.5)],
                [(bx - 0.9, by - 0.9), (bx + 0.9, by - 0.9), (bx + 0.9, by + 0.9), (bx - 0.9, by + 0.9)],
                0.0, 6.0, "rf2_concrete_brutal", bucket="mega",
            )
            b.add_ibeam((sx * 6.0, sy * 6.0, 5.6), (sx * 5.6, sy * 5.6, 16.0), 1.05, 1.05, "rf2_gunmetal", stiffeners=5)
            # Diagonal structural struts anchoring corner columns to reactor core
            b.add_beam((sx * 5.8, sy * 5.8, 6.2), (sx * 3.4, sy * 3.4, 11.8), 0.38, 0.38, "rf2_steel_accent", bucket="frame")
            b.add_beam((sx * 5.8, sy * 5.8, 15.2), (sx * 3.6, sy * 3.6, 11.2), 0.34, 0.34, "rf2_gunmetal", bucket="frame")

    # 4-sided recessed blazing furnace crucible bays + heavy louvers + manifold pipes + handwheel valves!
    for face_idx in range(4):
        ang = face_idx * math.pi * 0.5
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        # Armored furnace housing box + blazing recessed thermal louver bank
        b.add_box((0.0, -5.6, 9.2), (6.4, 2.0, 6.6), "rf2_steel_hull", bucket="plate")
        b.add_louver_bank((0.0, -6.55, 9.2), 4.8, 4.6, 0.65, n_blades=9,
                          frame_mat="rf2_gunmetal", blade_mat="rf2_steel_hull", back_mat="rf2_emissive_furnace")
        # Upper perimeter Warren truss collar girder at Z=14.6
        b.add_warren_truss((-5.6, -5.8, 14.8), (5.6, -5.8, 14.8), 0.9, 1.2, 6, "rf2_gunmetal")
        # Wrap-around grated maintenance catwalk at Z=5.0
        b.add_catwalk_run((0.0, -7.2, 5.0), 11.4, depth=1.6, rail_front=True, rail_mat="rf2_hazard_yellow")
        # Curved Bezier pressurized manifold pipes rising from plinth into furnace core
        for px in (-2.8, -1.9, 1.9, 2.8):
            pmat = "rf2_copper_pipe" if abs(px) < 2.2 else "rf2_raw_steel"
            b.add_bezier_pipe(
                [(px, -6.4, 0.4), (px, -6.9, 3.2), (px, -6.4, 5.6), (px * 0.88, -5.2, 7.6), (px * 0.85, -4.7, 15.8)],
                0.24, pmat, flange_mat="rf2_gunmetal", segs_per_span=4, flange_every=4,
            )
            b.add_valve_handwheel((px, -7.25, 3.6), radius=0.28, rot=(math.pi * 0.5, 0.0, 0.0))
        # Caged industrial work lamps under catwalk & signage plate
        b.add_caged_lamp((-2.6, -7.2, 4.65), width=1.4, emit_mat="rf2_emissive_amber")
        b.add_caged_lamp(( 2.6, -7.2, 4.65), width=1.4, emit_mat="rf2_emissive_amber")
        sign_id = "danger_high_voltage" if face_idx % 2 == 0 else "deep_core_bore"
        b.add_signage_plate((0.0, -6.65, 13.0), 2.8, 1.05, sign_id, yaw_deg=180.0, glow_mat="rf2_emissive_amber")
        b.pop_xform()

    # Exterior access staircase climbing from Z=0 to Z=5.0 catwalk on South face
    n_steps = 16
    for i in range(n_steps):
        t = (i + 0.5) / n_steps
        x = -4.2 + t * 5.2
        z = t * 4.95
        b.add_box((x, -7.5, z), (0.36, 1.25, 0.08), "rf2_grate", bucket="fine")
    b.add_beam((-4.2, -8.1, 0.0), (1.0, -8.1, 4.95), 0.12, 0.24, "rf2_gunmetal", bucket="frame")
    b.add_beam((-4.2, -6.9, 0.0), (1.0, -6.9, 4.95), 0.12, 0.24, "rf2_gunmetal", bucket="frame")
    b.add_beam((-4.2, -8.1, 1.05), (1.0, -8.1, 6.0), 0.06, 0.06, "rf2_hazard_yellow", bucket="fine")

    b.add_collider_box((0.0, 0.0, 8.0), (15.6, 15.6, 16.0))
    b.add_socket("top_stack", (0.0, 0.0, 16.0), (0.0, 0.0, 1.0), "tier")
    return b


def build_rf2_cracker_tower_seg_16m() -> Rf2Builder:
    """2. Dense 3D Warren-truss catalytic cracking / smelter column wrapped in spiral catwalks,
    vertical pipe risers, glowing thermal core louvers & beacon collars — stacks 3-5x to 80-110m!"""
    b = Rf2Builder("rf2_cracker_tower_seg_16m")
    # Central insulated catalytic cracking vessel (Z=0..16.0)
    b.add_cylinder((0.0, 0.0, 8.0), 3.65, 16.0, "rf2_steel_hull", segs=24, bucket="pipe")
    # Heavy banded expansion collars + glowing molten thermal inspection slots
    for z in (1.2, 5.2, 9.2, 13.2, 15.6):
        b.add_cylinder((0.0, 0.0, z), 4.10, 0.52, "rf2_gunmetal", segs=24, bucket="plate")
        b.add_torus_ring((0.0, 0.0, z), 4.22, 0.11, "rf2_steel_accent", major_segs=24, minor_segs=8)
    for tier_z in (3.2, 7.2, 11.2):
        for k in range(4):
            a = k * math.pi * 0.5 + math.pi * 0.25
            b.push_xform(Matrix.Rotation(a, 4, "Z"))
            b.add_louver_bank((0.0, -3.72, tier_z), 2.5, 2.2, 0.55, n_blades=6,
                              frame_mat="rf2_gunmetal", blade_mat="rf2_steel_hull", back_mat="rf2_emissive_furnace")
            b.pop_xform()

    # Colossal 4-corner H-beam structural cage + 3 tiers of perimeter Warren-truss collars!
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.add_ibeam((sx * 5.6, sy * 5.6, 0.0), (sx * 5.6, sy * 5.6, 16.0), 0.88, 0.88, "rf2_gunmetal", stiffeners=6)
            # Corner aviation beacon collars
            b.add_box((sx * 6.05, sy * 6.05, 8.0), (0.36, 0.36, 0.72), "rf2_gunmetal", bucket="fine")
            b.add_box((sx * 6.18, sy * 6.18, 8.0), (0.20, 0.20, 0.48), "rf2_emissive_red", bucket="raw")
            # Cross-bracing X-struts between levels
            for z0, z1 in ((0.4, 5.2), (5.6, 10.4), (10.8, 15.6)):
                b.add_beam((sx * 5.6, sy * 5.6, z0), (sx * 3.8, sy * 3.8, z1), 0.22, 0.22, "rf2_steel_accent", bucket="frame")

    # 3 tiers of horizontal perimeter Warren truss cages wrapping all 4 faces
    for z in (0.7, 5.6, 10.6, 15.3):
        for side in range(4):
            b.push_xform(Matrix.Rotation(side * math.pi * 0.5, 4, "Z"))
            b.add_warren_truss((-5.5, -5.6, z), (5.5, -5.6, z), 0.72, 0.92, 6, "rf2_gunmetal")
            b.pop_xform()

    # Continuous 360-degree climbing SPIRAL grated maintenance catwalk (16 segments climbing 16m!)
    n_seg = 16
    r_cat = 6.55
    for i in range(n_seg):
        a0 = 2.0 * math.pi * i / n_seg
        a1 = 2.0 * math.pi * (i + 1) / n_seg
        am = (a0 + a1) * 0.5
        z0 = 16.0 * i / n_seg
        z1 = 16.0 * (i + 1) / n_seg
        zm = (z0 + z1) * 0.5
        seg_len = r_cat * (a1 - a0) * 1.05
        pitch = math.atan2(z1 - z0, seg_len)
        cx, cy = r_cat * math.cos(am), r_cat * math.sin(am)
        b.push_xform(Matrix.Translation((cx, cy, zm)) @ Matrix.Rotation(am + math.pi * 0.5, 4, "Z"))
        b.add_box((0.0, 0.0, 0.0), (seg_len, 1.25, 0.09), "rf2_grate", bucket="raw", rot=(0.0, -pitch, 0.0))
        b.add_box((0.0, -0.60, 0.0), (seg_len, 0.09, 0.16), "rf2_gunmetal", bucket="frame", rot=(0.0, -pitch, 0.0))
        b.add_box((0.0, -0.60, 0.56), (seg_len, 0.045, 0.045), "rf2_hazard_yellow", bucket="fine", rot=(0.0, -pitch, 0.0))
        b.add_box((0.0, -0.60, 1.06), (seg_len, 0.06, 0.06), "rf2_hazard_yellow", bucket="frame", rot=(0.0, -pitch, 0.0))
        b.add_box((0.0, -0.60, 0.52), (0.06, 0.06, 1.06), "rf2_hazard_yellow", bucket="fine")
        b.add_beam((0.0, -0.56, -0.10), (0.0, 1.05, -0.95), 0.09, 0.09, "rf2_gunmetal", bucket="frame")
        b.pop_xform()

    # 8 Heavy vertical flanged process pipe risers + curved Bezier crossover loops + auxiliary drum vessels
    for k in range(8):
        a = k * math.pi * 0.25 + math.pi * 0.125
        rr = 4.65 if k % 2 == 0 else 5.05
        px, py = rr * math.cos(a), rr * math.sin(a)
        pmat = "rf2_copper_pipe" if k % 3 == 0 else ("rf2_steel_accent" if k % 3 == 1 else "rf2_raw_steel")
        rad = 0.28 if k % 2 == 0 else 0.20
        b.add_cylinder((px, py, 8.0), rad, 16.0, pmat, segs=12, bucket="pipe")
        for fz in (1.5, 4.8, 8.0, 11.2, 14.5):
            b.add_cylinder((px, py, fz), rad * 1.38, 0.22, "rf2_gunmetal", segs=12, bucket="fine")
        if k % 2 == 0:
            # Horizontal auxiliary reflux pressure drum + Bezier tie-in
            dx, dy = 5.05 * math.cos(a), 5.05 * math.sin(a)
            b.add_cylinder((dx, dy, 8.2), 0.72, 3.6, "rf2_steel_cream", segs=16, bucket="pipe",
                           rot=(math.pi * 0.5, 0.0, a))
            b.add_bezier_pipe(
                [(px, py, 6.2), (dx * 1.08, dy * 1.08, 6.6), (dx * 1.04, dy * 1.04, 8.2)],
                0.18, "rf2_copper_pipe", segs_per_span=4, flange_every=3,
            )

    b.add_collider_box((0.0, 0.0, 8.0), (13.6, 13.6, 16.0))
    b.add_socket("bot_stack", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "tier")
    b.add_socket("top_stack", (0.0, 0.0, 16.0), (0.0, 0.0, 1.0), "tier")
    return b


def build_rf2_flare_exhaust_crown_24m() -> Rf2Builder:
    """3. Towering reinforced refinery exhaust chimney crown with glowing thermal vent rings,
    catwalk ring, lightning arresters & aircraft warning strobes!"""
    b = Rf2Builder("rf2_flare_exhaust_crown_24m")
    # Heavy bolted transition adapter collar (Z=0..2.4)
    b.add_cylinder((0.0, 0.0, 1.2), 5.2, 2.4, "rf2_gunmetal", segs=24, bucket="plate", radius_top=4.3)
    b.add_torus_ring((0.0, 0.0, 0.35), 5.3, 0.24, "rf2_steel_accent", major_segs=24, minor_segs=8)
    # Main tapered refinery flare stack (Z=2.4..21.0)
    b.add_cylinder((0.0, 0.0, 8.2), 3.9, 11.6, "rf2_steel_hull", segs=28, bucket="pipe", radius_top=2.9)
    b.add_cylinder((0.0, 0.0, 17.5), 2.85, 7.2, "rf2_gunmetal", segs=28, bucket="pipe", radius_top=2.25)

    # 3 Concentric glowing molten thermal vent rings & flared exhaust crown petals
    for vz, vr, vh in ((11.4, 3.35, 0.72), (16.0, 2.82, 0.85), (20.8, 2.42, 1.15)):
        b.add_cylinder((0.0, 0.0, vz), vr, vh, "rf2_emissive_furnace", segs=24, bucket="raw")
        b.add_torus_ring((0.0, 0.0, vz - vh * 0.55), vr + 0.18, 0.18, "rf2_gunmetal", major_segs=24, minor_segs=8)
        b.add_torus_ring((0.0, 0.0, vz + vh * 0.55), vr + 0.18, 0.18, "rf2_steel_accent", major_segs=24, minor_segs=8)
    # Inner blazing plasma flare throat at crown top
    b.add_cylinder((0.0, 0.0, 21.4), 1.95, 1.2, "rf2_emissive_furnace", segs=24, bucket="raw")

    # 4 Radial structural heat-dissipation fins + storm louver vents + auxiliary bypass exhaust stacks!
    for k in range(4):
        a = k * math.pi * 0.5
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        b.add_tapered_prism(
            [(-0.48, -5.8), (0.48, -5.8), (0.48, -3.1), (-0.48, -3.1)],
            [(-0.32, -3.4), (0.32, -3.4), (0.32, -2.2), (-0.32, -2.2)],
            0.8, 17.6, "rf2_steel_hull", bucket="plate",
        )
        # Diagonal Warren brace ribs along fin flank
        for z0 in (2.2, 6.2, 10.2, 14.0):
            b.add_beam((0.0, -5.0 + z0 * 0.11, z0), (0.0, -3.4 + z0 * 0.07, z0 + 3.2), 0.24, 0.24, "rf2_steel_accent", bucket="frame")
        # Secondary angled exhaust bypass stack on diagonal offset
        b.add_bezier_pipe(
            [(2.4, -2.4, 0.4), (3.4, -3.4, 5.2), (3.2, -3.2, 11.4), (2.7, -2.7, 15.2)],
            0.46, "rf2_raw_steel", flange_mat="rf2_gunmetal", segs_per_span=4, flange_every=3,
        )
        b.add_cylinder((2.7, -2.7, 15.6), 0.52, 0.45, "rf2_emissive_amber", segs=16, bucket="raw")
        # Tall lightning arrester mast + blazing red aviation warning strobe!
        b.add_beacon_mast((0.0, -3.65, 17.6), height=6.2, emit_mat="rf2_emissive_red")
        b.pop_xform()

    # Circular cantilevered inspection catwalk ring at Z=12.6m (16 segments) + caged access ladder
    n_ring = 16
    rc = 4.65
    for i in range(n_ring):
        a0 = 2.0 * math.pi * i / n_ring
        a1 = 2.0 * math.pi * (i + 1) / n_ring
        am = (a0 + a1) * 0.5
        seg_l = rc * (a1 - a0) * 1.06
        b.add_catwalk_run((rc * math.cos(am), rc * math.sin(am), 12.6), seg_l, depth=1.25,
                          rot_z=am + math.pi * 0.5, rail_front=True, brackets=True)
    b.add_caged_ladder((0.0, -5.1, 0.6), 12.2, rot_z=0.0)

    b.add_collider_box((0.0, 0.0, 12.0), (11.6, 11.6, 24.0))
    b.add_socket("bot_stack", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "tier")
    return b


def build_rf2_cryo_tank_sphere_16m() -> Rf2Builder:
    """4. Giant 11.6m pressurized spherical cryo-propellant tank inside an 8-leg bolted steel
    structural truss cradle with upper catwalk bridge, relief valves & -6m skirt!"""
    b = Rf2Builder("rf2_cryo_tank_sphere_16m")
    # Deep -6m concrete containment basin + raised octagonal concrete plinth
    b.add_box((0.0, 0.0, RF2_SKIRT_DEPTH * 0.5), (16.2, 16.2, -RF2_SKIRT_DEPTH), "rf2_concrete_dark", bucket="mega")
    oct_pts = [(7.6 * math.cos(math.pi * (2 * i + 1) / 8), 7.6 * math.sin(math.pi * (2 * i + 1) / 8)) for i in range(8)]
    b.add_prism(oct_pts, 0.0, 1.4, "rf2_concrete_brutal", bucket="mega")

    # Colossal 11.6m pressurized cryo sphere (center Z=9.2, R=5.8)
    cz, rad = 9.2, 5.8
    b.add_uvsphere((0.0, 0.0, cz), (rad, rad, rad), "rf2_steel_cream", u_segs=36, v_rings=22, bucket="pipe")
    # Equatorial structural steel weld belt + 2 latitude bands + 8 meridian reinforcing ribs!
    b.add_torus_ring((0.0, 0.0, cz), rad + 0.06, 0.24, "rf2_steel_accent", major_segs=36, minor_segs=10)
    b.add_torus_ring((0.0, 0.0, cz + 2.8), math.sqrt(rad**2 - 2.8**2) + 0.04, 0.14, "rf2_gunmetal", major_segs=32, minor_segs=8)
    b.add_torus_ring((0.0, 0.0, cz - 2.8), math.sqrt(rad**2 - 2.8**2) + 0.04, 0.14, "rf2_gunmetal", major_segs=32, minor_segs=8)
    for k in range(8):
        a = k * math.pi * 0.25
        # 8 heavy tubular steel support legs anchored to concrete piers + cross-braced Warren ties
        lx, ly = 6.35 * math.cos(a), 6.35 * math.sin(a)
        b.add_box((lx, ly, 1.9), (1.35, 1.35, 1.2), "rf2_concrete_brutal", bucket="mega", rot=(0.0, 0.0, a))
        b.add_tube((lx, ly, 2.2), (5.85 * math.cos(a), 5.85 * math.sin(a), cz + 0.6), 0.34, "rf2_gunmetal", segs=12, bucket="pipe")
        b.add_cylinder((5.92 * math.cos(a), 5.92 * math.sin(a), cz), 0.56, 1.35, "rf2_steel_accent", segs=12, bucket="plate")
        # Cross X-bracing between adjacent support legs
        an = (k + 1) * math.pi * 0.25
        nx, ny = 6.35 * math.cos(an), 6.35 * math.sin(an)
        b.add_tube((lx, ly, 2.6), (nx, ny, 7.6), 0.14, "rf2_raw_steel", segs=10, bucket="frame")
        b.add_tube((nx, ny, 2.6), (lx, ly, 7.6), 0.14, "rf2_raw_steel", segs=10, bucket="frame")
        b.add_tube((lx, ly, 5.2), (nx, ny, 5.2), 0.16, "rf2_gunmetal", segs=10, bucket="frame")

    # Polar crown pressure-relief valve manifold dome + upper inspection catwalk bridge + aviation beacon!
    b.add_cylinder((0.0, 0.0, cz + rad + 0.35), 1.65, 0.95, "rf2_gunmetal", segs=20, bucket="plate")
    b.add_catwalk_run((0.0, 0.0, cz + rad + 0.92), 6.8, depth=1.6, rail_front=True, rail_back=True, brackets=False)
    for px in (-1.2, 0.0, 1.2):
        b.add_cylinder((px, 0.0, cz + rad + 1.5), 0.26, 1.3, "rf2_raw_steel", segs=12, bucket="pipe")
        b.add_valve_handwheel((px, -0.45, cz + rad + 1.85), radius=0.26, rot=(math.pi * 0.5, 0.0, 0.0))
    b.add_beacon_mast((2.8, 0.0, cz + rad + 0.92), height=2.6, emit_mat="rf2_emissive_red")

    # Bottom cryo-discharge manifold + 4 sweeping Bezier feed pipes + pump skids + signage!
    b.add_cylinder((0.0, 0.0, 2.6), 1.45, 2.4, "rf2_gunmetal", segs=20, bucket="plate")
    for k in range(4):
        a = k * math.pi * 0.5 + math.pi * 0.25
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        b.add_bezier_pipe(
            [(0.0, -1.2, 2.4), (0.0, -4.4, 2.4), (0.0, -6.2, 2.8), (0.0, -7.8, 2.8)],
            0.32, "rf2_copper_pipe" if k % 2 == 0 else "rf2_raw_steel", segs_per_span=4, flange_every=3,
        )
        b.add_valve_handwheel((0.0, -5.2, 3.25), radius=0.34)
        b.add_caged_lamp((0.0, -6.8, 4.8), width=1.1, emit_mat="rf2_emissive_cyan")
        b.pop_xform()
    b.add_caged_ladder((0.0, -6.8, 1.4), 14.5, rot_z=0.0)
    b.add_signage_plate((0.0, -7.55, 2.6), 2.8, 1.05, "danger_high_voltage", yaw_deg=180.0, glow_mat="rf2_emissive_cyan")

    b.add_collider_box((0.0, 0.0, 8.2), (15.6, 15.6, 16.4))
    b.add_socket("pipe_s", (0.0, -8.0, 2.8), (0.0, -1.0, 0.0), "pipe")
    b.add_socket("pipe_n", (0.0,  8.0, 2.8), (0.0,  1.0, 0.0), "pipe")
    return b


def build_rf2_silo_battery_16m() -> Rf2Builder:
    """5. Clustered triple cylindrical ore/fuel silos banded by heavy structural collars,
    crossover catwalks, caged ladders, cyclone tops & conical discharge hoppers!"""
    b = Rf2Builder("rf2_silo_battery_16m")
    b.add_box((0.0, 0.0, RF2_SKIRT_DEPTH * 0.5), (16.2, 16.2, -RF2_SKIRT_DEPTH), "rf2_concrete_dark", bucket="mega")
    b.add_box((0.0, 0.0, 0.65), (15.8, 15.8, 1.3), "rf2_concrete_brutal", bucket="mega")

    # 3 Heavy cylindrical silos in tight triangular industrial cluster (R=3.35m, H=15m)
    silo_centers = [(-4.1, -3.2), (4.1, -3.2), (0.0, 3.9)]
    silo_mats = ["rf2_steel_hull", "rf2_steel_alt", "rf2_steel_hull"]
    for idx, ((sx, sy), smat) in enumerate(zip(silo_centers, silo_mats)):
        # 4 steel trestle columns supporting conical discharge hopper
        for kx in (-2.4, 2.4):
            for ky in (-2.4, 2.4):
                b.add_ibeam((sx + kx, sy + ky, 1.2), (sx + kx, sy + ky, 5.4), 0.42, 0.42, "rf2_gunmetal")
        b.add_cylinder((sx, sy, 3.8), 0.95, 2.8, "rf2_gunmetal", segs=24, bucket="pipe", radius_top=3.35)
        b.add_cylinder((sx, sy, 9.8), 3.35, 9.4, smat, segs=28, bucket="pipe")
        b.add_cylinder((sx, sy, 15.1), 3.35, 1.4, "rf2_steel_accent", segs=28, bucket="pipe", radius_top=1.15)
        # 5 heavy horizontal stiffening collar bands + vertical weld ribs
        for cz in (5.6, 7.8, 10.0, 12.2, 14.3):
            b.add_torus_ring((sx, sy, cz), 3.44, 0.13, "rf2_gunmetal", major_segs=28, minor_segs=8)
        for k in range(6):
            a = k * math.pi / 3.0
            b.add_box((sx + 3.42 * math.cos(a), sy + 3.42 * math.sin(a), 9.8), (0.14, 0.24, 9.2), "rf2_gunmetal",
                      bucket="frame", rot=(0.0, 0.0, a))
        # Top cyclone dust separator & discharge rotary valve
        b.add_cylinder((sx, sy, 16.5), 0.85, 1.6, "rf2_raw_steel", segs=16, bucket="pipe")
        b.add_cylinder((sx, sy, 2.1), 0.68, 1.0, "rf2_steel_accent", segs=14, bucket="fine")
        b.add_valve_handwheel((sx, sy - 1.1, 2.1), radius=0.28, rot=(math.pi * 0.5, 0.0, 0.0))

    # Elevated crossover catwalk bridge linking all 3 silo crowns at Z=14.9m
    b.add_catwalk_run((0.0, -3.2, 14.9), 11.4, depth=1.5, rail_front=True, rail_back=True)
    b.add_catwalk_run((-2.05, 0.35, 14.9), 8.4, depth=1.35, rot_z=math.radians(60), rail_front=True, rail_back=True)
    b.add_catwalk_run(( 2.05, 0.35, 14.9), 8.4, depth=1.35, rot_z=math.radians(-60), rail_front=True, rail_back=True)

    # Overhead pressurized collector pipe header connecting all 3 cyclones + caged ladder + beacons!
    b.add_bezier_pipe([(-4.1, -3.2, 17.3), (-2.0, -0.5, 17.8), (0.0, 3.9, 17.3)], 0.32, "rf2_copper_pipe", segs_per_span=4)
    b.add_bezier_pipe([( 4.1, -3.2, 17.3), ( 2.0, -0.5, 17.8), (0.0, 3.9, 17.3)], 0.32, "rf2_copper_pipe", segs_per_span=4)
    b.add_bezier_pipe([(-4.1, -3.2, 17.3), (0.0, -3.2, 17.6), (4.1, -3.2, 17.3)], 0.32, "rf2_raw_steel", segs_per_span=4)
    b.add_caged_ladder((-4.1, -6.75, 1.3), 13.7, rot_z=0.0)
    b.add_beacon_mast((0.0, 3.9, 17.3), height=2.8, emit_mat="rf2_emissive_red")
    b.add_signage_plate((0.0, -6.9, 3.6), 3.2, 1.15, "deep_core_bore", yaw_deg=180.0, glow_mat="rf2_emissive_amber")

    b.add_collider_box((0.0, 0.0, 8.5), (15.6, 15.6, 17.0))
    b.add_socket("conveyor_w", (-8.0, 0.0, 7.0), (-1.0, 0.0, 0.0), "conveyor")
    b.add_socket("conveyor_e", ( 8.0, 0.0, 7.0), ( 1.0, 0.0, 0.0), "conveyor")
    return b


def build_rf2_pipe_viaduct_16m() -> Rf2Builder:
    """6. Elevated multi-tier 6-pipe heavy refinery viaduct & cable tray spanning 16m along X
    on braced steel A-frame trestles!"""
    b = Rf2Builder("rf2_pipe_viaduct_16m")
    # Twin braced steel A-frame trestle bents at X=-6.0 and X=+6.0 with concrete footings
    for tx in (-6.0, 6.0):
        for sy in (-2.4, 2.4):
            b.add_box((tx, sy, RF2_SKIRT_DEPTH * 0.5), (1.8, 1.8, -RF2_SKIRT_DEPTH + 0.8), "rf2_concrete_dark", bucket="mega")
            b.add_ibeam((tx, sy, 0.4), (tx, sy * 0.78, 8.8), 0.48, 0.48, "rf2_gunmetal", stiffeners=4)
        # Trestle crossbeams & X-bracing
        for tz in (3.2, 6.0, 8.6):
            b.add_ibeam((tx, -2.5, tz), (tx, 2.5, tz), 0.36, 0.42, "rf2_gunmetal")
        b.add_beam((tx, -2.2, 1.0), (tx, 2.0, 5.8), 0.18, 0.18, "rf2_steel_accent", bucket="frame")
        b.add_beam((tx,  2.2, 1.0), (tx, -2.0, 5.8), 0.18, 0.18, "rf2_steel_accent", bucket="frame")

    # Twin longitudinal 16m Warren truss side girders carrying the pipe rack
    for sy in (-2.15, 2.15):
        b.add_warren_truss((-8.0, sy, 7.3), (8.0, sy, 7.3), 0.55, 2.4, 8, "rf2_gunmetal")

    # Tier A (Z=6.55): 3 colossal pressurized refinery slurry/fuel mains with bolted flanges & saddles
    for idx, (py, rad, pmat) in enumerate((
        (-1.25, 0.48, "rf2_steel_hull"),
        ( 0.00, 0.56, "rf2_steel_accent"),
        ( 1.25, 0.48, "rf2_steel_hull"),
    )):
        b.add_tube((-8.0, py, 6.65), (8.0, py, 6.65), rad, pmat, segs=18, bucket="pipe")
        for fx in (-7.2, -4.0, -0.8, 2.4, 5.6, 7.6):
            b.add_tube((fx - 0.14, py, 6.65), (fx + 0.14, py, 6.65), rad * 1.28, "rf2_gunmetal", segs=18, bucket="fine")
            b.add_box((fx, py, 6.05), (0.34, rad * 2.1, 0.36), "rf2_raw_steel", bucket="frame")

    # Tier B (Z=8.35): 3 upper copper/steel pressurized steam lines + center thermal expansion U-loop!
    for py, rad, pmat in ((-1.15, 0.28, "rf2_copper_pipe"), (0.0, 0.32, "rf2_raw_steel"), (1.15, 0.28, "rf2_copper_pipe")):
        if py == 0.0:
            # Authentic industrial thermal expansion U-loop rising above the bridge!
            b.add_bezier_pipe(
                [(-8.0, 0.0, 8.4), (-2.6, 0.0, 8.4), (-2.2, 0.0, 10.6), (2.2, 0.0, 10.6), (2.6, 0.0, 8.4), (8.0, 0.0, 8.4)],
                rad, pmat, segs_per_span=4, flange_every=4,
            )
        else:
            b.add_tube((-8.0, py, 8.4), (8.0, py, 8.4), rad, pmat, segs=14, bucket="pipe")
            for fx in (-6.0, -2.0, 2.0, 6.0):
                b.add_tube((fx - 0.12, py, 8.4), (fx + 0.12, py, 8.4), rad * 1.35, "rf2_gunmetal", segs=14, bucket="fine")
                if fx in (-2.0, 2.0):
                    b.add_valve_handwheel((fx, py, 8.75), radius=0.26)

    # Side cantilevered service catwalk + armored cable tray + underslung amber warning lamps
    b.add_catwalk_run((0.0, -3.15, 6.2), 16.0, depth=1.3, rail_front=True, brackets=True)
    b.add_box((0.0, 2.65, 7.6), (16.0, 0.55, 0.22), "rf2_grate", bucket="frame")
    for lx in (-4.5, 0.0, 4.5):
        b.add_caged_lamp((lx, 0.0, 5.72), width=1.6, emit_mat="rf2_emissive_amber")

    b.add_collider_box((0.0, 0.0, 7.5), (16.0, 6.2, 4.2))
    b.add_socket("span_w", (-8.0, 0.0, 7.0), (-1.0, 0.0, 0.0), "pipe_viaduct")
    b.add_socket("span_e", ( 8.0, 0.0, 7.0), ( 1.0, 0.0, 0.0), "pipe_viaduct")
    return b


def build_rf2_heat_exchanger_bank_16m() -> Rf2Builder:
    """7. Massive bank of 4 ducted industrial cooling fans, 3D radiator fin banks,
    steam louver hoods & Bezier coolant manifolds!"""
    b = Rf2Builder("rf2_heat_exchanger_bank_16m")
    b.add_box((0.0, 0.0, RF2_SKIRT_DEPTH * 0.5), (16.2, 12.2, -RF2_SKIRT_DEPTH), "rf2_concrete_dark", bucket="mega")
    b.add_box((0.0, 0.0, 0.65), (15.8, 11.8, 1.3), "rf2_concrete_brutal", bucket="mega")

    # Heavy I-beam steel chassis frame (Z=1.3..7.4)
    for ix in (-7.4, -3.7, 0.0, 3.7, 7.4):
        for iy in (-5.2, 5.2):
            b.add_ibeam((ix, iy, 1.2), (ix, iy, 7.6), 0.46, 0.46, "rf2_gunmetal", stiffeners=3)
    b.add_box((0.0, 0.0, 7.35), (15.4, 11.0, 0.58), "rf2_steel_hull", bucket="plate")

    # Angled 3D radiator fin banks along both long sides (-Y and +Y) — real dense cooling louvers!
    for sy_sign in (-1, 1):
        rot_z = 0.0 if sy_sign < 0 else math.pi
        for bx in (-5.55, -1.85, 1.85, 5.55):
            b.add_louver_bank((bx, sy_sign * 4.85, 4.3), 3.35, 5.2, 0.78, n_blades=12,
                              frame_mat="rf2_gunmetal", blade_mat="rf2_raw_steel", back_mat="rf2_concrete_dark", rot_z=rot_z)
            # Glowing heat-core indicator strips recessed behind upper radiator header
            b.add_box((bx, sy_sign * 5.25, 7.35), (2.4, 0.14, 0.18), "rf2_emissive_amber", bucket="raw")

    # 4 Colossal top-mounted ducted axial cooling fan shrouds (D=3.3m) with 8 pitched blades & safety grilles!
    for fx in (-5.55, -1.85, 1.85, 5.55):
        # Tapered venturi fan cowl ring
        b.add_cylinder((fx, 0.0, 8.75), 1.82, 2.3, "rf2_steel_hull", segs=24, bucket="pipe", radius_top=1.64)
        b.add_torus_ring((fx, 0.0, 9.88), 1.66, 0.14, "rf2_steel_accent", major_segs=24, minor_segs=8)
        b.add_torus_ring((fx, 0.0, 7.72), 1.86, 0.14, "rf2_gunmetal", major_segs=24, minor_segs=8)
        # Central motor hub + 8 pitched 3D fan rotor blades
        b.add_cylinder((fx, 0.0, 8.85), 0.44, 0.95, "rf2_gunmetal", segs=16, bucket="pipe")
        for k in range(8):
            a = k * math.pi * 0.25
            b.push_xform(Matrix.Translation((fx, 0.0, 8.85)) @ Matrix.Rotation(a, 4, "Z"))
            b.add_box((0.95, 0.0, 0.0), (1.12, 0.34, 0.07), "rf2_raw_steel", bucket="frame", rot=(math.radians(28), 0.0, 0.0))
            b.pop_xform()
        # Crossed protective safety grille bars at top of cowl
        for gx in (-0.95, -0.32, 0.32, 0.95):
            b.add_box((fx + gx, 0.0, 9.86), (0.045, 3.1, 0.05), "rf2_gunmetal", bucket="fine")
            b.add_box((fx, gx, 9.90), (3.1, 0.045, 0.05), "rf2_gunmetal", bucket="fine")

    # Sweeping Bezier coolant supply & return pipe manifolds on East & West ends + handwheel valves!
    for ex in (-7.6, 7.6):
        sgn = -1.0 if ex < 0 else 1.0
        for py in (-2.6, 0.0, 2.6):
            b.add_bezier_pipe(
                [(ex - sgn * 0.4, py, 6.2), (ex + sgn * 0.65, py, 6.2), (ex + sgn * 0.85, py, 3.4), (ex + sgn * 0.85, py, 1.2)],
                0.28, "rf2_copper_pipe" if py != 0.0 else "rf2_steel_accent", segs_per_span=4, flange_every=3,
            )
            b.add_valve_handwheel((ex + sgn * 1.22, py, 3.6), radius=0.28, rot=(0.0, sgn * math.pi * 0.5, 0.0))

    # Perimeter upper inspection catwalk along South edge + caged ladder + electrical control cabinets
    b.add_catwalk_run((0.0, -6.15, 7.55), 15.6, depth=1.35, rail_front=True, brackets=True)
    b.add_caged_ladder((-7.0, -6.85, 1.3), 6.4, rot_z=0.0)
    b.add_signage_plate((0.0, -5.42, 6.5), 3.0, 1.05, "danger_high_voltage", yaw_deg=180.0, glow_mat="rf2_emissive_amber")

    b.add_collider_box((0.0, 0.0, 5.4), (16.0, 12.6, 10.8))
    return b


def build_rf2_smelter_furnace_bay_16m() -> Rf2Builder:
    """8. Heavy armored exterior smelting block with recessed molten/plasma exhaust vents,
    overhead crane rail, twin exhaust flues & service balconies!"""
    b = Rf2Builder("rf2_smelter_furnace_bay_16m")
    b.add_box((0.0, 0.0, RF2_SKIRT_DEPTH * 0.5), (16.2, 16.2, -RF2_SKIRT_DEPTH), "rf2_concrete_dark", bucket="mega")
    # Battered brutalist armored smelter citadel hull (Z=0..14.0)
    b.add_tapered_prism(
        [(-7.8, -7.8), (7.8, -7.8), (7.8, 7.8), (-7.8, 7.8)],
        [(-7.0, -7.0), (7.0, -7.0), (7.0, 7.0), (-7.0, 7.0)],
        0.0, 13.6, "rf2_steel_hull", bucket="mega",
    )
    # Heavy segmented steel armor cladding plates on East & West flanks
    for sx, rot_z in ((-7.4, -math.pi * 0.5), (7.4, math.pi * 0.5)):
        b.add_paneled_cladding((sx, 0.0, 6.8), 13.6, 11.4, 0.65, 4, 3, "rf2_steel_hull", rot_z=rot_z)
        b.add_louver_bank((sx + (-0.38 if sx < 0 else 0.38), 0.0, 9.8), 8.4, 2.8, 0.55, n_blades=7,
                          back_mat="rf2_emissive_furnace", rot_z=rot_z)

    # Hero South front facade: Recessed glowing slag/furnace discharge bay + heavy blast baffle hoods!
    b.add_box((0.0, -7.2, 4.4), (9.8, 1.4, 7.4), "rf2_gunmetal", bucket="plate")
    b.add_louver_bank((0.0, -7.65, 4.4), 8.2, 5.8, 0.85, n_blades=10,
                      frame_mat="rf2_gunmetal", blade_mat="rf2_steel_accent", back_mat="rf2_emissive_furnace")
    # Massive hydraulic slag-gate actuator cylinders flanking the furnace bay
    for sx in (-5.2, 5.2):
        b.add_ibeam((sx, -7.6, 0.0), (sx, -7.2, 13.8), 0.82, 0.82, "rf2_gunmetal", stiffeners=5)
        b.add_cylinder((sx * 0.86, -7.95, 5.8), 0.28, 4.4, "rf2_steel_accent", segs=14, bucket="pipe")
        b.add_cylinder((sx * 0.86, -7.95, 2.8), 0.16, 2.8, "rf2_raw_steel", segs=12, bucket="pipe")

    # Cantilevered upper bridge-crane monorail beam projecting over the South slag bay (Z=12.6)
    for sx in (-6.0, 6.0):
        b.add_ibeam((sx, -6.8, 12.4), (sx, -10.8, 12.4), 0.45, 0.68, "rf2_hazard_yellow")
        b.add_beam((sx, -7.2, 9.4), (sx, -10.2, 12.1), 0.28, 0.28, "rf2_gunmetal", bucket="frame")
    b.add_warren_truss((-6.2, -9.8, 12.4), (6.2, -9.8, 12.4), 0.72, 0.85, 6, "rf2_hazard_yellow")
    # Service balcony at Z=8.8m + backlit signage + caged bay floodlights
    b.add_catwalk_run((0.0, -8.1, 8.8), 14.4, depth=1.55, rail_front=True, brackets=True)
    b.add_signage_plate((0.0, -7.35, 11.1), 3.6, 1.30, "deep_core_bore", yaw_deg=180.0, glow_mat="rf2_emissive_furnace")
    for lx in (-4.4, 0.0, 4.4):
        b.add_caged_lamp((lx, -8.3, 12.1), width=1.4, emit_mat="rf2_emissive_amber")

    # Roof twin armored exhaust stacks + glowing vent collars + cooling manifolds
    for fx in (-3.8, 3.8):
        b.add_cylinder((fx, 2.6, 16.4), 1.65, 5.8, "rf2_gunmetal", segs=22, bucket="pipe", radius_top=1.38)
        b.add_cylinder((fx, 2.6, 18.8), 1.46, 0.68, "rf2_emissive_furnace", segs=22, bucket="raw")
        b.add_torus_ring((fx, 2.6, 19.3), 1.52, 0.16, "rf2_steel_accent", major_segs=22, minor_segs=8)
        b.add_bezier_pipe([(fx, -2.5, 13.8), (fx, 0.0, 15.2), (fx, 1.4, 15.6)], 0.36, "rf2_copper_pipe", segs_per_span=4)
    b.add_beacon_mast((-6.4, -6.4, 13.6), height=3.2, emit_mat="rf2_emissive_red")
    b.add_beacon_mast(( 6.4,  6.4, 13.6), height=3.2, emit_mat="rf2_emissive_red")

    b.add_collider_box((0.0, 0.0, 7.0), (15.6, 16.0, 14.0))
    return b


# ==============================================================================================
# 4. Group 2 — Intermodal Starport Cargo Apron & Freight Logistics (8 Parts)
# ==============================================================================================

def build_rf2_cargo_pad_24m() -> Rf2Builder:
    """9. Heavy 24m freight starport pad using `make_scifi_pad_material()` (ZERO helicopter 'H'!),
    octagonal blast pit, hydraulic deflectors, tie-down anchors & floodlight bollards!"""
    b = Rf2Builder("rf2_cargo_pad_24m", pad_uv_span=19.2)
    # Deep -6m concrete foundation skirt + heavy chamfered apron deck
    b.add_box((0.0, 0.0, RF2_SKIRT_DEPTH * 0.5), (24.4, 24.4, -RF2_SKIRT_DEPTH), "rf2_concrete_dark", bucket="mega")
    b.add_box((0.0, 0.0, 0.45), (24.0, 24.0, 0.90), "rf2_concrete_brutal", bucket="mega")

    # Recessed 19.2m sci-fi landing pad deck mapped [0..1] to `make_scifi_pad_material()` (PAD 01, ZERO 'H'!)
    b.add_box((0.0, 0.0, 0.92), (19.2, 19.2, 0.08), "rf2_pad_surface", bucket="raw")

    # Perimeter recessed steel blast-exhaust drainage trenches + heavy hazard curbs
    for side in range(4):
        b.push_xform(Matrix.Rotation(side * math.pi * 0.5, 4, "Z"))
        b.add_box((0.0, -10.35, 0.90), (19.6, 1.35, 0.14), "rf2_grate", bucket="raw")
        b.add_box((0.0, -11.45, 1.10), (22.8, 0.85, 0.42), "rf2_concrete_dark", bucket="mega")
        # 5 heavy angled blast-deflector armor vanes with rear hydraulic struts on North & East/West edges
        if side in (1, 2, 3):
            for vx in (-6.4, -3.2, 0.0, 3.2, 6.4):
                b.add_box((vx, -11.35, 2.05), (2.55, 0.24, 2.05), "rf2_steel_hull", bucket="plate", rot=(math.radians(-30), 0.0, 0.0))
                b.add_box((vx, -11.20, 2.85), (2.40, 0.12, 0.24), "rf2_hazard_yellow", bucket="frame", rot=(math.radians(-30), 0.0, 0.0))
                b.add_tube((vx - 0.65, -11.85, 1.1), (vx - 0.65, -11.55, 2.4), 0.09, "rf2_raw_steel", segs=10, bucket="pipe")
                b.add_tube((vx + 0.65, -11.85, 1.1), (vx + 0.65, -11.55, 2.4), 0.09, "rf2_raw_steel", segs=10, bucket="pipe")
        else:
            # South cargo-loading entry apron ramp with flush approach amber LED strips & signage!
            b.add_tapered_prism(
                [(-8.0, -12.8), (8.0, -12.8), (8.0, -11.1), (-8.0, -11.1)],
                [(-8.0, -11.3), (8.0, -11.3), (8.0, -11.1), (-8.0, -11.1)],
                0.0, 0.92, "rf2_asphalt_apron", bucket="mega",
            )
            for lx in (-5.5, -2.75, 0.0, 2.75, 5.5):
                b.add_box((lx, -10.8, 0.98), (1.1, 0.24, 0.08), "rf2_emissive_amber", bucket="raw")
        # Magnetic tie-down deck anchors + glowing cyan deck edge guide markers
        for ax in (-7.2, 0.0, 7.2):
            b.add_box((ax, -9.8, 1.02), (0.65, 0.65, 0.22), "rf2_gunmetal", bucket="frame")
            b.add_torus_ring((ax, -9.8, 1.18), 0.22, 0.055, "rf2_hazard_yellow", major_segs=14, minor_segs=6)
        for gx in (-8.4, -4.2, 4.2, 8.4):
            b.add_box((gx, -10.95, 1.18), (0.36, 0.36, 0.32), "rf2_gunmetal", bucket="fine")
            b.add_box((gx, -10.95, 1.36), (0.24, 0.24, 0.14), "rf2_emissive_cyan", bucket="raw")
        b.pop_xform()

    # 4 Corner approach light stanchions + fuel umbilical junction box + illuminated MAG-LOCK DECK sign!
    for sx in (-10.8, 10.8):
        for sy in (-10.8, 10.8):
            b.add_box((sx, sy, 1.65), (1.15, 1.15, 1.45), "rf2_concrete_brutal", bucket="mega")
            b.add_ibeam((sx, sy, 2.2), (sx, sy, 4.6), 0.34, 0.34, "rf2_gunmetal")
            b.add_box((sx, sy, 4.75), (0.72, 0.42, 0.44), "rf2_gunmetal", bucket="frame",
                      rot=(0.0, 0.0, math.atan2(-sy, -sx) + math.pi * 0.5))
            b.add_box((sx * 0.97, sy * 0.97, 4.75), (0.58, 0.18, 0.30), "rf2_emissive_white", bucket="raw",
                      rot=(0.0, 0.0, math.atan2(-sy, -sx) + math.pi * 0.5))
            b.add_beacon_mast((sx, sy, 4.95), height=1.25, emit_mat="rf2_emissive_red")

    b.add_signage_plate((-10.8, -8.2, 2.55), 2.8, 1.05, "mag_lock_deck", yaw_deg=-90.0, glow_mat="rf2_emissive_amber")
    b.add_collider_box((0.0, 0.0, 0.48), (24.0, 24.0, 0.96))
    b.add_socket("pad_center", (0.0, 0.0, 0.96), (0.0, 0.0, 1.0), "ship_pad")
    return b


def build_rf2_straddle_gantry_crane_24m() -> Rf2Builder:
    """10. Iconic 24m-tall spanning rail-mounted container straddle gantry crane with lattice
    girder bridge, glazed operator cab, wheeled hoist trolley & dangling spreader locks!"""
    b = Rf2Builder("rf2_straddle_gantry_crane_24m")
    span_x = 20.4  # Clear straddle span between rail trucks
    half_x = span_x * 0.5  # 10.2m

    # Dual heavy rail bogie trucks on West (-10.2) and East (+10.2) with 4 flanged steel wheels each!
    for sx in (-half_x, half_x):
        b.add_box((sx, 0.0, 1.15), (1.35, 11.2, 1.10), "rf2_gunmetal", bucket="plate")
        b.add_box((sx, 0.0, 1.78), (1.45, 11.4, 0.24), "rf2_hazard_yellow", bucket="frame")
        for wy in (-4.4, -2.2, 2.2, 4.4):
            b.add_cylinder((sx, wy, 0.56), 0.56, 0.44, "rf2_raw_steel", segs=18, bucket="pipe", rot=(0.0, math.pi * 0.5, 0.0))
            b.add_cylinder((sx, wy, 0.56), 0.64, 0.10, "rf2_gunmetal", segs=18, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        # Twin angled Warren-truss A-frame portal legs rising from rail truck to Z=21.2m bridge!
        for sy_s in (-1, 1):
            b.add_warren_truss((sx, sy_s * 4.5, 1.8), (sx * 0.96, sy_s * 1.55, 20.8), 1.05, 1.05, 9,
                               mat="rf2_steel_accent", gusset_mat="rf2_gunmetal")
        # Portal tie-beams & cross-bracing between A-frame legs
        for tz, ty in ((7.6, 3.6), (14.2, 2.55), (20.4, 1.65)):
            b.add_ibeam((sx, -ty, tz), (sx, ty, tz), 0.55, 0.62, "rf2_gunmetal", stiffeners=3)
        b.add_beam((sx, -3.5, 7.8), (sx,  2.5, 14.0), 0.24, 0.24, "rf2_hazard_yellow", bucket="frame")
        b.add_beam((sx,  3.5, 7.8), (sx, -2.5, 14.0), 0.24, 0.24, "rf2_hazard_yellow", bucket="frame")
        # Diesel/fusion power-pack house mounted on lower rail sill
        if sx < 0:
            b.add_box((sx - 1.05, 0.0, 2.85), (1.6, 4.2, 2.2), "rf2_steel_hull", bucket="plate")
            b.add_louver_bank((sx - 1.85, 0.0, 2.85), 3.4, 1.5, 0.32, n_blades=6, back_mat="rf2_concrete_dark", rot_z=-math.pi * 0.5)
            b.add_caged_ladder((sx + 0.72, -3.6, 1.8), 19.6, rot_z=math.pi * 0.5)

    # Massive 26m cantilevered twin lattice box-girder overhead bridge (Z=20.4..23.2m)!
    for sy in (-1.65, 1.65):
        b.add_warren_truss((-13.4, sy, 21.8), (13.4, sy, 21.8), 1.05, 2.35, 13,
                           mat="rf2_steel_accent", gusset_mat="rf2_hazard_yellow")
        # Top trolley rail steel track
        b.add_box((0.0, sy, 23.08), (26.8, 0.24, 0.22), "rf2_raw_steel", bucket="frame")
    # Overhead bridge cross-ties + full-length inspection catwalk + crane bay floodlights
    for bx in (-12.5, -8.5, -4.5, 0.0, 4.5, 8.5, 12.5):
        b.add_ibeam((bx, -1.9, 22.9), (bx, 1.9, 22.9), 0.36, 0.42, "rf2_gunmetal")
    b.add_catwalk_run((0.0, -2.95, 21.4), 25.6, depth=1.35, rail_front=True, brackets=True)
    for lx in (-7.2, 0.0, 7.2):
        b.add_caged_lamp((lx, 0.0, 20.35), width=1.8, emit_mat="rf2_emissive_white")

    # Motorized wheeled hoist trolley riding on the bridge at X=-1.8m with dual cable drums!
    tx = -1.8
    b.add_box((tx, 0.0, 23.45), (3.8, 3.8, 0.85), "rf2_gunmetal", bucket="plate")
    for sy in (-1.65, 1.65):
        for wx in (tx - 1.35, tx + 1.35):
            b.add_cylinder((wx, sy, 23.28), 0.34, 0.28, "rf2_raw_steel", segs=14, bucket="pipe", rot=(math.pi * 0.5, 0.0, 0.0))
    for dy in (-0.85, 0.85):
        b.add_cylinder((tx, dy, 24.15), 0.58, 2.4, "rf2_steel_hull", segs=18, bucket="pipe", rot=(0.0, math.pi * 0.5, 0.0))
        b.add_torus_ring((tx - 1.15, dy, 24.15), 0.68, 0.09, "rf2_hazard_yellow", major_segs=16, minor_segs=6, rot=(0.0, math.pi * 0.5, 0.0))
        b.add_torus_ring((tx + 1.15, dy, 24.15), 0.68, 0.09, "rf2_hazard_yellow", major_segs=16, minor_segs=6, rot=(0.0, math.pi * 0.5, 0.0))

    # Glazed panoramic operator control cab suspended beneath the trolley at Z=18.2m!
    b.add_box((tx, -2.55, 18.25), (2.4, 2.2, 2.35), "rf2_gunmetal", bucket="plate")
    b.add_box((tx, -2.55, 18.25), (2.05, 2.32, 1.45), "rf2_glass_armored", bucket="raw")
    b.add_box((tx, -2.55, 17.02), (2.05, 1.85, 0.14), "rf2_glass_armored", bucket="raw")  # Floor viewport glass!
    b.add_box((tx, -2.55, 18.25), (1.5, 1.2, 0.22), "rf2_emissive_cyan", bucket="raw")    # Interior console glow

    # Dangling steel hoist cables + hydraulic yellow ISO container spreader beam at Z=11.4m!
    sp_z = 11.4
    for cx_o in (-1.35, 1.35):
        for cy_o in (-0.95, 0.95):
            b.add_tube((tx + cx_o, cy_o, 23.2), (tx + cx_o, cy_o, sp_z + 0.55), 0.045, "rf2_raw_steel", segs=8, bucket="pipe")
            b.add_cylinder((tx + cx_o, cy_o, sp_z + 0.65), 0.24, 0.16, "rf2_gunmetal", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    # Telescoping yellow hydraulic ISO container spreader frame with corner twist-lock flippers
    b.add_box((tx, 0.0, sp_z), (6.4, 2.55, 0.52), "rf2_hazard_yellow", bucket="plate")
    b.add_box((tx, 0.0, sp_z + 0.38), (3.4, 2.2, 0.44), "rf2_gunmetal", bucket="frame")
    for sx_c in (-3.05, 3.05):
        for sy_c in (-1.22, 1.22):
            b.add_box((tx + sx_c, sy_c, sp_z - 0.35), (0.36, 0.36, 0.48), "rf2_gunmetal", bucket="fine")
            b.add_box((tx + sx_c, sy_c, sp_z - 0.56), (0.24, 0.42, 0.24), "rf2_steel_accent", bucket="fine", rot=(math.radians(22), 0.0, 0.0))

    # Signage & twin red aviation warning beacons atop the crane bridge!
    b.add_signage_plate((4.6, -2.30, 21.8), 3.6, 1.25, "hangar_bay_01", yaw_deg=180.0, glow_mat="rf2_emissive_amber")
    b.add_beacon_mast((-12.8, 0.0, 23.2), height=2.2, emit_mat="rf2_emissive_red")
    b.add_beacon_mast(( 12.8, 0.0, 23.2), height=2.2, emit_mat="rf2_emissive_red")

    b.add_collider_box((-half_x, 0.0, 11.0), (2.2, 11.2, 22.0))
    b.add_collider_box(( half_x, 0.0, 11.0), (2.2, 11.2, 22.0))
    b.add_collider_box((0.0, 0.0, 22.0), (26.4, 4.6, 3.2))
    return b


def _add_iso_container(
    b: Rf2Builder,
    center: tuple[float, float, float],
    yaw_deg: float,
    body_mat: str,
    accent_mat: str,
    sign_id: str,
) -> None:
    """Detailed 6.4m x 2.55m x 2.75m corrugated sci-fi ISO freight container with twist-locks & doors."""
    L, W, H = 6.4, 2.55, 2.75
    b.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z"))
    # Chamfered outer skeletal ISO box frame (12 perimeter rails + 8 corner twist-lock castings)
    for sy in (-W * 0.5 + 0.10, W * 0.5 - 0.10):
        for sz in (0.12, H - 0.12):
            b.add_box((0.0, sy, sz), (L, 0.22, 0.22), accent_mat, bucket="frame")
    for sx in (-L * 0.5 + 0.10, L * 0.5 - 0.10):
        for sz in (0.12, H - 0.12):
            b.add_box((sx, 0.0, sz), (0.22, W, 0.22), accent_mat, bucket="frame")
        for sy in (-W * 0.5 + 0.10, W * 0.5 - 0.10):
            b.add_box((sx, sy, H * 0.5), (0.24, 0.24, H), accent_mat, bucket="frame")
            for sz in (0.12, H - 0.12):
                b.add_box((sx, sy, sz), (0.30, 0.30, 0.28), "rf2_gunmetal", bucket="fine")
    # Corrugated metal sidewalls & roof
    b.add_corrugated_panel((0.0, -W * 0.5 + 0.12, H * 0.5), L - 0.48, H - 0.44, 0.18, 16, mat=body_mat, rot_z=0.0)
    b.add_corrugated_panel((0.0,  W * 0.5 - 0.12, H * 0.5), L - 0.48, H - 0.44, 0.18, 16, mat=body_mat, rot_z=math.pi)
    b.add_box((0.0, 0.0, H - 0.10), (L - 0.42, W - 0.42, 0.12), body_mat, bucket="plate")
    b.add_box((0.0, 0.0, 0.12), (L - 0.42, W - 0.42, 0.16), "rf2_gunmetal", bucket="frame")
    # Armored end-bulkhead & double-leaf locking bar doors (+X end)
    b.add_box((-L * 0.5 + 0.14, 0.0, H * 0.5), (0.16, W - 0.36, H - 0.36), body_mat, bucket="plate")
    b.add_box(( L * 0.5 - 0.14, -W * 0.24, H * 0.5), (0.14, W * 0.44, H - 0.40), body_mat, bucket="plate")
    b.add_box(( L * 0.5 - 0.14,  W * 0.24, H * 0.5), (0.14, W * 0.44, H - 0.40), body_mat, bucket="plate")
    for ly in (-0.82, -0.30, 0.30, 0.82):
        b.add_cylinder((L * 0.5 - 0.03, ly, H * 0.5), 0.028, H - 0.48, "rf2_raw_steel", segs=8, bucket="fine")
    # Side ventilation pod + crisp weathered stenciled cargo signage plate (`scifi_signage_atlas`)!
    b.add_signage_plate((0.0, -W * 0.5 - 0.02, H * 0.56), 2.35, 0.86, sign_id, yaw_deg=180.0, glow_mat="rf2_emissive_amber")
    b.add_signage_plate((0.0,  W * 0.5 + 0.02, H * 0.56), 2.35, 0.86, sign_id, yaw_deg=0.0, glow_mat="rf2_emissive_amber")
    b.add_signage_plate((0.0, -W * 0.5 - 0.02, 0.36), 4.6, 0.24, "hazard_trim", yaw_deg=180.0, with_frame=False)
    b.pop_xform()


def build_rf2_iso_container_stack_8m() -> Rf2Builder:
    """11. Detailed stacked corrugated sci-fi ISO freight containers with stenciled cargo markings
    from `scifi_signage_atlas.png`, corner twist-locks, tie-down straps & pallet base!"""
    b = Rf2Builder("rf2_iso_container_stack_8m")
    # Heavy steel freight pallet dunnage base with forklift slots
    b.add_box((0.0, 0.0, 0.16), (7.6, 5.8, 0.32), "rf2_concrete_dark", bucket="plate")
    for fx in (-2.8, 0.0, 2.8):
        b.add_box((fx, 0.0, 0.34), (0.65, 5.9, 0.14), "rf2_hazard_yellow", bucket="frame")

    # 2 bottom side-by-side ISO containers + 1 upper offset container for realistic port silhouette!
    _add_iso_container(b, (0.0, -1.42, 0.40), 0.0, "rf2_steel_accent", "rf2_gunmetal", "mag_lock_deck")
    _add_iso_container(b, (0.15, 1.42, 0.40), 1.5, "rf2_steel_alt", "rf2_gunmetal", "hangar_bay_01")
    _add_iso_container(b, (-0.18, -0.15, 3.16), -2.5, "rf2_corrugated_rust", "rf2_steel_cream", "restricted_access")

    # Side strapped magnetic cargo barrels & tie-down chains on pallet edge
    for cy in (-2.1, -1.4, -0.7):
        b.add_cylinder((3.52, cy, 0.92), 0.28, 1.05, "rf2_steel_cream", segs=14, bucket="pipe")
        b.add_torus_ring((3.52, cy, 0.68), 0.295, 0.032, "rf2_steel_accent", major_segs=14, minor_segs=6)
        b.add_torus_ring((3.52, cy, 1.16), 0.295, 0.032, "rf2_steel_accent", major_segs=14, minor_segs=6)

    b.add_collider_box((0.0, 0.0, 3.0), (7.6, 5.8, 6.0))
    return b


def build_rf2_cargo_warehouse_bay_16m() -> Rf2Builder:
    """12. Deep-recessed armored freight hangar mouth (12m x 7.6m clear opening) with rolled
    blast shutter, cantilevered loading canopy, glowing dock signage & floodlights!"""
    b = Rf2Builder("rf2_cargo_warehouse_bay_16m")
    b.add_box((0.0, 0.0, RF2_SKIRT_DEPTH * 0.5), (16.4, 12.4, -RF2_SKIRT_DEPTH), "rf2_concrete_dark", bucket="mega")
    b.add_box((0.0, 0.0, 0.20), (16.0, 12.0, 0.40), "rf2_concrete_brutal", bucket="mega")

    # Heavy left/right armored bulkhead piers (2.0m wide each => 12.0m clear opening!) & upper header
    for sx in (-7.0, 7.0):
        b.add_box((sx, 0.0, 6.2), (2.2, 11.6, 12.0), "rf2_concrete_brutal", bucket="mega")
        b.add_paneled_cladding((sx, -5.9, 6.2), 2.1, 11.2, 0.42, 1, 4, "rf2_steel_hull")
        b.add_ibeam((sx + (-0.95 if sx < 0 else 0.95), -6.1, 0.4), (sx + (-0.95 if sx < 0 else 0.95), -6.1, 12.2), 0.48, 0.48, "rf2_gunmetal")
        # Heavy yellow concrete bumper bollards flanking the freight doorway
        b.add_cylinder((sx * 0.82, -6.55, 0.95), 0.28, 1.55, "rf2_hazard_yellow", segs=14, bucket="pipe")
        b.add_torus_ring((sx * 0.82, -6.55, 1.45), 0.30, 0.05, "rf2_gunmetal", major_segs=14, minor_segs=6)
    # Armored rear warehouse back wall & corrugated interior roof ceiling
    b.add_box((0.0, 5.4, 6.2), (16.0, 1.0, 12.0), "rf2_steel_hull", bucket="mega")
    b.add_box((0.0, 0.0, 11.4), (16.0, 12.0, 1.6), "rf2_steel_hull", bucket="mega")
    b.add_box((0.0, -4.6, 9.8), (12.4, 2.8, 3.6), "rf2_steel_hull", bucket="plate")
    # Ribbed rolled-up blast shutter door tucked at Z=7.9..8.7m
    b.add_corrugated_panel((0.0, -5.85, 8.2), 12.0, 1.35, 0.36, 6, mat="rf2_gunmetal", vertical=False)

    # Cantilevered steel-truss loading canopy projecting 4.6m forward over the freight dock!
    for sx in (-6.8, -2.3, 2.3, 6.8):
        b.add_ibeam((sx, -5.8, 9.4), (sx, -10.4, 8.8), 0.36, 0.56, "rf2_gunmetal")
        b.add_beam((sx, -6.0, 11.6), (sx, -9.8, 9.0), 0.20, 0.20, "rf2_steel_accent", bucket="frame")
    b.add_box((0.0, -8.1, 9.35), (15.4, 4.8, 0.28), "rf2_corrugated_rust", bucket="plate", rot=(math.radians(7), 0.0, 0.0))
    b.add_warren_truss((-7.4, -10.2, 9.0), (7.4, -10.2, 9.0), 0.45, 0.72, 8, "rf2_hazard_yellow")

    # Crisp illuminated HANGAR BAY 01 & chevron signage header + 4 suspended floodlights!
    b.add_signage_plate((0.0, -10.52, 9.05), 4.6, 1.65, "hangar_bay_01", yaw_deg=180.0, glow_mat="rf2_emissive_amber")
    b.add_signage_plate((-4.8, -6.12, 9.45), 3.4, 0.36, "chevron_band", yaw_deg=180.0, with_frame=False)
    b.add_signage_plate(( 4.8, -6.12, 9.45), 3.4, 0.36, "chevron_band", yaw_deg=180.0, with_frame=False)
    for lx in (-4.8, -1.6, 1.6, 4.8):
        b.add_caged_lamp((lx, -8.4, 8.65), width=1.4, emit_mat="rf2_emissive_white")
        b.add_caged_lamp((lx, -1.0, 10.35), width=1.6, emit_mat="rf2_emissive_amber")

    # Roof industrial HVAC chillers, ducting & exhaust vents
    for hx in (-4.5, 4.5):
        b.add_box((hx, 0.5, 13.0), (4.6, 3.8, 1.8), "rf2_steel_hull", bucket="plate")
        b.add_louver_bank((hx, -1.42, 13.0), 3.8, 1.25, 0.35, n_blades=5, back_mat="rf2_concrete_dark")
        b.add_bezier_pipe([(hx, 2.4, 13.0), (hx, 4.4, 13.4), (hx, 4.4, 12.2)], 0.32, "rf2_raw_steel", segs_per_span=3)

    # Interior doorway side switchgear + crane rail
    b.add_ibeam((-6.0, -5.0, 9.6), (6.0, -5.0, 9.6), 0.34, 0.45, "rf2_hazard_yellow")
    b.add_collider_box((-7.0, 0.0, 6.0), (2.2, 12.0, 12.0))
    b.add_collider_box(( 7.0, 0.0, 6.0), (2.2, 12.0, 12.0))
    b.add_collider_box((0.0, 5.4, 6.0), (16.0, 1.2, 12.0))
    b.add_collider_box((0.0, 0.0, 11.4), (16.0, 12.0, 1.6))
    return b


def build_rf2_apron_slab_16m() -> Rf2Builder:
    """13. Heavy industrial concrete freight apron deck with recessed trench grates,
    embedded steel crane rails, safety curbs & -6m burial skirt."""
    b = Rf2Builder("rf2_apron_slab_16m")
    b.add_box((0.0, 0.0, RF2_SKIRT_DEPTH * 0.5), (16.0, 16.0, -RF2_SKIRT_DEPTH), "rf2_concrete_dark", bucket="mega")
    # Segmented expansion-joint concrete & oil-stained asphalt apron bays (2x2 slabs)
    for sx in (-4.0, 4.0):
        for sy in (-4.0, 4.0):
            b.add_box((sx, sy, 0.18), (7.86, 7.86, 0.36), "rf2_asphalt_apron", bucket="plate")
    # Recessed linear steel drainage grate channels running crosswise
    b.add_box((0.0, 0.0, 0.35), (16.0, 0.72, 0.06), "rf2_grate", bucket="raw")
    b.add_box((0.0, 0.0, 0.35), (0.72, 16.0, 0.06), "rf2_grate", bucket="raw")
    for bar_x in (-7.2, -5.6, -4.0, -2.4, -0.8, 0.8, 2.4, 4.0, 5.6, 7.2):
        b.add_box((bar_x, 0.0, 0.37), (0.08, 0.74, 0.04), "rf2_gunmetal", bucket="fine")
        b.add_box((0.0, bar_x, 0.37), (0.74, 0.08, 0.04), "rf2_gunmetal", bucket="fine")

    # Twin embedded heavy gantry crane steel rails along Y at X=-5.2 and X=+5.2 with bolted tie plates!
    for rx in (-5.2, 5.2):
        b.add_box((rx, 0.0, 0.36), (0.48, 16.0, 0.06), "rf2_concrete_brutal", bucket="frame")
        b.add_box((rx, 0.0, 0.42), (0.14, 16.0, 0.14), "rf2_raw_steel", bucket="frame")
        for ty in (-7.2, -5.6, -4.0, -2.4, -0.8, 0.8, 2.4, 4.0, 5.6, 7.2):
            b.add_box((rx, ty, 0.39), (0.34, 0.22, 0.04), "rf2_gunmetal", bucket="fine")

    # Subtle chamfered concrete curbs & weathered steel tie-down plates (NO bright repeating dot grid!)
    for gy in (-5.6, 5.6):
        b.add_box((-7.62, gy, 0.40), (0.36, 1.45, 0.09), "rf2_concrete_brutal", bucket="frame")
        b.add_box(( 7.62, gy, 0.40), (0.36, 1.45, 0.09), "rf2_concrete_brutal", bucket="frame")
        b.add_box((-7.62, gy, 0.45), (0.12, 0.85, 0.03), "rf2_hazard_yellow", bucket="fine")
        b.add_box(( 7.62, gy, 0.45), (0.12, 0.85, 0.03), "rf2_hazard_yellow", bucket="fine")
    # Recessed industrial floor inspection hatches & bolted tie-down rings in each quadrant
    for qx in (-4.0, 4.0):
        for qy in (-4.0, 4.0):
            b.add_box((qx, qy, 0.37), (1.35, 1.35, 0.05), "rf2_gunmetal", bucket="frame")
            b.add_box((qx, qy, 0.385), (1.12, 1.12, 0.04), "rf2_grate", bucket="raw")
            for bx in (-0.58, 0.58):
                for by in (-0.58, 0.58):
                    b.add_cylinder((qx + bx, qy + by, 0.40), 0.055, 0.04, "rf2_raw_steel", segs=8, bucket="fine")

    b.add_collider_box((0.0, 0.0, 0.18), (16.0, 16.0, 0.36))
    return b


def build_rf2_fuel_transfer_skid_8m() -> Rf2Builder:
    """14. Dense starship refueling & cryo-transfer manifold station with coiled heavy hoses,
    pump skids, pressure dials, PWR-07 UI monitor & blast hood!"""
    b = Rf2Builder("rf2_fuel_transfer_skid_8m")
    # Heavy welded I-beam steel transport skid base
    b.add_box((0.0, 0.0, 0.22), (7.8, 5.4, 0.44), "rf2_gunmetal", bucket="plate")
    b.add_box((0.0, 0.0, 0.46), (7.4, 5.0, 0.08), "rf2_grate", bucket="raw")
    for sx in (-3.8, 3.8):
        b.add_box((sx, 0.0, 0.24), (0.28, 5.5, 0.48), "rf2_hazard_yellow", bucket="frame")

    # Twin horizontal pressurized cryo-fuel buffer tanks with welded saddle cradles
    for ty in (1.15, -0.25):
        b.add_cylinder((-1.2, ty, 1.55), 0.78, 4.4, "rf2_steel_cream", segs=22, bucket="pipe", rot=(0.0, math.pi * 0.5, 0.0))
        b.add_uvsphere((-3.4, ty, 1.55), (0.55, 0.78, 0.78), "rf2_steel_accent", u_segs=20, v_rings=12)
        b.add_uvsphere(( 1.0, ty, 1.55), (0.55, 0.78, 0.78), "rf2_steel_accent", u_segs=20, v_rings=12)
        for sx in (-2.6, -1.2, 0.2):
            b.add_box((sx, ty, 0.85), (0.34, 1.45, 0.72), "rf2_gunmetal", bucket="frame")
            b.add_torus_ring((sx, ty, 1.55), 0.82, 0.06, "rf2_gunmetal", major_segs=20, minor_segs=6, rot=(0.0, math.pi * 0.5, 0.0))

    # 3 Centrifugal cryo-transfer pump housings + manifold valves + pressure gauges!
    for idx, px in enumerate((-2.4, -0.9, 0.6)):
        b.add_cylinder((px, -1.65, 1.05), 0.38, 0.92, "rf2_steel_alt", segs=16, bucket="pipe", rot=(math.pi * 0.5, 0.0, 0.0))
        b.add_bezier_pipe(
            [(px, -0.25, 1.55), (px, -1.2, 2.35), (px, -1.65, 1.55)],
            0.14, "rf2_copper_pipe", segs_per_span=4, flange_every=2,
        )
        b.add_valve_handwheel((px, -2.05, 1.82), radius=0.22, rot=(math.pi * 0.5, 0.0, 0.0))

    # Dual coiled heavy matte-rubber starship refueling hose reels + draped umbilical hose!
    for hy in (-1.15, 0.95):
        b.add_cylinder((2.45, hy, 1.45), 0.72, 0.78, "rf2_steel_accent", segs=18, bucket="pipe", rot=(math.pi * 0.5, 0.0, 0.0))
        for k in range(5):
            b.add_torus_ring((2.45, hy - 0.30 + k * 0.15, 1.45), 0.58, 0.085, "rf2_rubber_matte",
                             major_segs=18, minor_segs=8, rot=(math.pi * 0.5, 0.0, 0.0))
        b.add_box((2.45, hy - 0.52, 0.95), (0.95, 0.14, 1.05), "rf2_gunmetal", bucket="frame")
        b.add_box((2.45, hy + 0.52, 0.95), (0.95, 0.14, 1.05), "rf2_gunmetal", bucket="frame")
    b.add_bezier_pipe(
        [(2.45, -1.6, 1.2), (3.65, -2.2, 0.85), (4.2, -1.4, 0.65), (3.85, -0.5, 1.15)],
        0.10, "rf2_rubber_matte", flange_mat="rf2_raw_steel", segs_per_span=5, flange_every=4,
    )

    # Protective yellow steel roll-cage blast canopy + operator diagnostic terminal (`PWR-07`) + beacon!
    for sx in (-3.6, 0.0, 3.6):
        for sy in (-2.4, 2.4):
            b.add_ibeam((sx, sy, 0.45), (sx, sy, 3.85), 0.24, 0.24, "rf2_hazard_yellow")
    b.add_box((0.0, 0.0, 3.92), (7.6, 5.2, 0.24), "rf2_steel_hull", bucket="plate")
    b.add_caged_lamp((0.0, -1.8, 3.68), width=2.4, emit_mat="rf2_emissive_cyan")
    b.add_box((2.5, -2.25, 1.35), (1.05, 0.55, 1.65), "rf2_gunmetal", bucket="plate")
    b.add_ui_screen((2.5, -2.54, 1.58), 0.78, 0.62, "PWR-07", yaw_deg=180.0, pitch_deg=-12.0)
    b.add_signage_plate((-1.2, -2.48, 3.55), 2.4, 0.88, "danger_high_voltage", yaw_deg=180.0, glow_mat="rf2_emissive_amber")
    b.add_beacon_mast((3.5, -2.3, 4.04), height=1.25, emit_mat="rf2_emissive_amber")

    b.add_collider_box((0.0, 0.0, 2.1), (8.0, 5.6, 4.2))
    return b


def build_rf2_freight_conveyor_bridge_16m() -> Rf2Builder:
    """15. Enclosed angled armored ore/cargo conveyor truss spanning 16m between refinery silos
    and warehouse bays, with ribbed weather hood, side catwalk & braced support bents!"""
    b = Rf2Builder("rf2_freight_conveyor_bridge_16m")
    # Twin braced steel support trestles at X=-6.2 and X=+6.2
    for tx in (-6.2, 6.2):
        for sy in (-2.0, 2.0):
            b.add_box((tx, sy, RF2_SKIRT_DEPTH * 0.5), (1.5, 1.5, -RF2_SKIRT_DEPTH + 0.6), "rf2_concrete_dark", bucket="mega")
            b.add_ibeam((tx, sy, 0.3), (tx, sy * 0.85, 6.0), 0.38, 0.38, "rf2_gunmetal")
        b.add_ibeam((tx, -2.1, 5.9), (tx, 2.1, 5.9), 0.36, 0.42, "rf2_gunmetal")
        b.add_beam((tx, -1.9, 0.8), (tx, 1.8, 5.6), 0.16, 0.16, "rf2_hazard_yellow", bucket="frame")
        b.add_beam((tx,  1.9, 0.8), (tx, -1.8, 5.6), 0.16, 0.16, "rf2_hazard_yellow", bucket="frame")

    # 16m longitudinal Warren truss frame on both flanks + armored floor deck
    for sy in (-1.85, 1.85):
        b.add_warren_truss((-8.0, sy, 7.25), (8.0, sy, 7.25), 0.44, 2.4, 8, "rf2_gunmetal", gusset_mat="rf2_steel_accent")
    b.add_box((0.0, 0.0, 6.15), (16.0, 3.9, 0.32), "rf2_steel_hull", bucket="plate")

    # Ribbed arched corrugated weather hood enclosing the belt trough with glowing side observation slots!
    n_ribs = 9
    for i in range(n_ribs):
        rx = -7.6 + 15.2 * i / (n_ribs - 1)
        b.add_torus_ring((rx, 0.0, 7.35), 1.92, 0.16, "rf2_gunmetal", major_segs=18, minor_segs=6, rot=(0.0, math.pi * 0.5, 0.0))
    # Upper arched steel hood shells (angled segments forming octagonal tunnel crown)
    for ang_deg in (-55, -25, 0, 25, 55):
        a = math.radians(ang_deg)
        cy = 1.88 * math.sin(a)
        cz = 7.35 + 1.88 * math.cos(a)
        b.add_box((0.0, cy, cz), (15.8, 0.96, 0.16), "rf2_corrugated_rust" if abs(ang_deg) == 25 else "rf2_steel_hull",
                  bucket="plate", rot=(-a, 0.0, 0.0))

    # Internal motorized belt conveyor + steel rollers + stenciled ore pods riding inside!
    b.add_box((0.0, 0.0, 6.72), (16.0, 1.85, 0.16), "rf2_rubber_matte", bucket="raw")
    for rx in range(-7, 8):
        b.add_cylinder((float(rx), 0.0, 6.56), 0.12, 2.0, "rf2_raw_steel", segs=10, bucket="pipe", rot=(math.pi * 0.5, 0.0, 0.0))
    for cx in (-5.0, -1.5, 2.0, 5.5):
        b.add_box((cx, 0.0, 7.25), (1.6, 1.35, 0.88), "rf2_steel_accent", bucket="frame")
    # Glowing cyan status strips along outer truss fascia + cantilevered side maintenance catwalk
    b.add_box((0.0, -2.14, 8.38), (15.2, 0.10, 0.14), "rf2_emissive_amber", bucket="raw")
    b.add_catwalk_run((0.0, -2.85, 6.2), 16.0, depth=1.25, rail_front=True, brackets=True)

    b.add_collider_box((0.0, 0.0, 7.4), (16.0, 5.6, 3.6))
    b.add_socket("span_w", (-8.0, 0.0, 6.8), (-1.0, 0.0, 0.0), "conveyor")
    b.add_socket("span_e", ( 8.0, 0.0, 6.8), ( 1.0, 0.0, 0.0), "conveyor")
    return b


def build_rf2_floodlight_tower_24m() -> Rf2Builder:
    """16. Tall 24m triangulated 4-leg steel lattice starport apron light mast crowned with
    dual 8-lamp caged floodlight banks, transformer base & caged maintenance ladder!"""
    b = Rf2Builder("rf2_floodlight_tower_24m")
    # Deep concrete footing + chamfered plinth + high-voltage transformer cabinet
    b.add_box((0.0, 0.0, RF2_SKIRT_DEPTH * 0.5), (4.8, 4.8, -RF2_SKIRT_DEPTH), "rf2_concrete_dark", bucket="mega")
    b.add_tapered_prism(
        [(-2.3, -2.3), (2.3, -2.3), (2.3, 2.3), (-2.3, 2.3)],
        [(-1.7, -1.7), (1.7, -1.7), (1.7, 1.7), (-1.7, 1.7)],
        0.0, 1.8, "rf2_concrete_brutal", bucket="mega",
    )
    b.add_box((0.0, -1.65, 2.75), (1.65, 0.95, 1.85), "rf2_steel_hull", bucket="plate")
    b.add_signage_plate((0.0, -2.15, 2.95), 1.35, 0.52, "danger_high_voltage", yaw_deg=180.0, glow_mat="rf2_emissive_amber")

    # 21.5m tapered 4-leg steel lattice tower (base half-w 1.45m -> top half-w 0.62m)
    z_bot, z_top = 1.7, 22.8
    n_tiers = 10
    def _hw(z: float) -> float:
        t = (z - z_bot) / (z_top - z_bot)
        return 1.45 * (1.0 - t) + 0.62 * t

    for sx in (-1, 1):
        for sy in (-1, 1):
            b.add_beam((sx * 1.45, sy * 1.45, z_bot), (sx * 0.62, sy * 0.62, z_top), 0.19, 0.19, "rf2_gunmetal", bucket="frame")

    for i in range(n_tiers):
        z0 = z_bot + (z_top - z_bot) * i / n_tiers
        z1 = z_bot + (z_top - z_bot) * (i + 1) / n_tiers
        w0, w1 = _hw(z0), _hw(z1)
        for side in range(4):
            b.push_xform(Matrix.Rotation(side * math.pi * 0.5, 4, "Z"))
            b.add_beam((-w0, -w0, z0), (w0, -w0, z0), 0.12, 0.12, "rf2_gunmetal", bucket="frame")
            if i % 2 == 0:
                b.add_beam((-w0, -w0, z0), ( w1, -w1, z1), 0.09, 0.09, "rf2_steel_accent", bucket="frame")
                b.add_beam(( w0, -w0, z0), (-w1, -w1, z1), 0.09, 0.09, "rf2_gunmetal", bucket="frame")
            else:
                b.add_beam(( w0, -w0, z0), (-w1, -w1, z1), 0.09, 0.09, "rf2_steel_accent", bucket="frame")
                b.add_beam((-w0, -w0, z0), ( w1, -w1, z1), 0.09, 0.09, "rf2_gunmetal", bucket="frame")
            b.pop_xform()

    # Mid-height rest catwalk platform (Z=12.4m) + full-height caged maintenance ladder
    b.add_catwalk_run((0.0, -1.55, 12.4), 2.8, depth=1.2, rail_front=True, brackets=True)
    b.add_caged_ladder((0.0, 1.35, 1.8), 20.8, rot_z=math.pi)

    # Crown maintenance platform + DUAL 8-lamp cantilevered caged floodlight banks (16 hooded lamps!)
    b.add_catwalk_run((0.0, 0.0, 22.8), 4.6, depth=2.6, rail_front=True, rail_back=True, brackets=False)
    for bank_y, yaw, tilt in ((-1.15, 0.0, 26.0), (1.15, math.pi, 26.0)):
        b.push_xform(Matrix.Translation((0.0, bank_y, 23.85)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(math.radians(tilt), 4, "X"))
        b.add_box((0.0, 0.12, 0.0), (4.6, 0.22, 1.55), "rf2_gunmetal", bucket="plate")
        for row_z in (-0.36, 0.36):
            for col_x in (-1.65, -0.55, 0.55, 1.65):
                # Individual armored floodlight hood + bright white emitter lens + cooling fins
                b.add_box((col_x, -0.05, row_z), (0.86, 0.42, 0.58), "rf2_gunmetal", bucket="frame")
                b.add_box((col_x, -0.25, row_z), (0.74, 0.08, 0.44), "rf2_emissive_white", bucket="raw")
                b.add_box((col_x, -0.28, row_z), (0.78, 0.04, 0.04), "rf2_raw_steel", bucket="fine")
        b.pop_xform()
    b.add_beacon_mast((-1.9, 0.0, 24.4), height=2.2, emit_mat="rf2_emissive_red")
    b.add_beacon_mast(( 1.9, 0.0, 24.4), height=2.2, emit_mat="rf2_emissive_red")

    b.add_collider_box((0.0, 0.0, 12.0), (3.8, 3.8, 24.0))
    return b


# ==============================================================================================
# 5. Group 3 — Soaring Navigable Refinery & Cargo Control Interiors (8 Parts, >=0.45m Shells!)
# ==============================================================================================

def build_rf2_int_hall_truss_16m() -> Rf2Builder:
    """17. Soaring 16m-wide x 8m-long x 12.6m-tall heavy vaulted steel-and-concrete industrial
    smelter/cargo hall arch rib with >=0.55m watertight shell, overhead bridge-crane rail & high-bay lamps!"""
    b = Rf2Builder("rf2_int_hall_truss_16m", interior=True)
    # Watertight >=0.55m industrial armored floor slab with central recessed drainage grate channel
    b.add_box((0.0, 0.0, -0.30), (16.8, 8.0, 0.60), "rf2_concrete_brutal", bucket="mega")
    b.add_box((0.0, 0.0, 0.01), (14.4, 7.8, 0.04), "rf2_concrete_dark", bucket="plate")
    b.add_box((0.0, 0.0, 0.03), (2.2, 8.0, 0.04), "rf2_grate", bucket="raw")
    for sy in (-3.6, -1.8, 0.0, 1.8, 3.6):
        b.add_box((0.0, sy, 0.04), (2.26, 0.09, 0.04), "rf2_gunmetal", bucket="fine")
    # Safety-yellow painted lane boundary curbs
    for sx in (-4.8, 4.8):
        b.add_box((sx, 0.0, 0.03), (0.24, 8.0, 0.05), "rf2_hazard_yellow", bucket="frame")

    # Watertight vaulted roof shell (>=0.55m thick outer carapace + ribbed interior roof purlins)
    b.add_box((0.0, 0.0, 12.45), (17.2, 8.0, 0.65), "rf2_steel_hull", bucket="mega")
    for sx in (-6.6, 6.6):
        sgn = -1.0 if sx < 0 else 1.0
        b.add_box((sx, 0.0, 11.4), (3.8, 8.0, 0.55), "rf2_int_wall_slate", bucket="plate", rot=(0.0, sgn * math.radians(22), 0.0))

    # Twin massive vaulted steel portal arch ribs at Y=-3.55 and Y=+3.55 + diagonal roof cross-bracing!
    for ry in (-3.55, 3.55):
        for sx in (-7.65, 7.65):
            sgn = -1.0 if sx < 0 else 1.0
            # Heavy vertical perimeter H-columns + angled haunch knee braces
            b.add_ibeam((sx, ry, 0.0), (sx, ry, 11.6), 0.78, 0.85, "rf2_gunmetal", stiffeners=5)
            b.add_beam((sx, ry, 8.2), (sx - sgn * 2.6, ry, 11.6), 0.42, 0.58, "rf2_steel_accent", bucket="plate")
            # Crane runway corbel bracket at Z=8.9m
            b.add_box((sx - sgn * 0.72, ry, 8.65), (1.15, 0.65, 0.75), "rf2_gunmetal", bucket="plate")
        # Soaring 15.4m overhead Warren truss roof arch spanning X=-7.6..+7.6 at Z=11.4m
        b.add_warren_truss((-7.5, ry, 11.35), (7.5, ry, 11.35), 0.65, 1.35, 10, "rf2_gunmetal", gusset_mat="rf2_steel_accent")

    # Longitudinal overhead crane runway girders along both sides (X=-6.9 & +6.9, Z=9.1m) + Travelling Bridge Crane Beam!
    for sx in (-6.85, 6.85):
        b.add_ibeam((sx, -4.0, 9.2), (sx, 4.0, 9.2), 0.42, 0.68, "rf2_hazard_yellow", stiffeners=4)
        b.add_box((sx, 0.0, 9.58), (0.14, 8.0, 0.14), "rf2_raw_steel", bucket="frame")
    # Travelling overhead yellow bridge-crane girder spanning the hall at Y=0.2m, Z=9.9m!
    b.add_warren_truss((-6.8, 0.2, 10.0), (6.8, 0.2, 10.0), 0.52, 0.85, 8, "rf2_hazard_yellow", gusset_mat="rf2_gunmetal")
    b.add_box((1.8, 0.2, 9.45), (1.8, 1.25, 0.62), "rf2_gunmetal", bucket="plate")  # Hoist trolley

    # Overhead longitudinal coolant/ventilation trunk ducts + 6 suspended caged industrial high-bay lamps!
    for dx in (-3.6, 3.6):
        b.add_cylinder((dx, 0.0, 11.8), 0.42, 8.0, "rf2_copper_pipe", segs=16, bucket="pipe", rot=(math.pi * 0.5, 0.0, 0.0))
        for fy in (-2.4, 2.4):
            b.add_cylinder((dx, fy, 11.8), 0.52, 0.18, "rf2_gunmetal", segs=16, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    for lx in (-4.4, 0.0, 4.4):
        for ly in (-2.0, 2.0):
            emit = "rf2_emissive_amber" if lx != 0.0 else "rf2_emissive_cyan"
            b.add_tube((lx, ly, 11.4), (lx, ly, 10.55), 0.035, "rf2_gunmetal", segs=8, bucket="fine")
            b.add_caged_lamp((lx, ly, 10.45), width=1.65, emit_mat=emit)

    b.add_collider_box((0.0, 0.0, -0.30), (16.8, 8.0, 0.60))
    b.add_collider_box((0.0, 0.0, 12.45), (17.2, 8.0, 0.65))
    b.add_socket("hall_s", (0.0, -4.0, 0.0), (0.0, -1.0, 0.0), "hall_span")
    b.add_socket("hall_n", (0.0,  4.0, 0.0), (0.0,  1.0, 0.0), "hall_span")
    return b


def build_rf2_int_hall_wall_8m() -> Rf2Builder:
    """18. Deeply layered two-storey (8m x 12m, >=0.55m thick) industrial interior wall bay with
    vertical pipe chases, recessed switchgear cabinets, scifi_signage_atlas plates & upper catwalk bay!"""
    b = Rf2Builder("rf2_int_hall_wall_8m", interior=True)
    # Watertight >=0.55m outer structural backing wall (Y=0.0..+0.60, interior face faces -Y!)
    b.add_box((0.0, 0.32, 6.0), (8.0, 0.64, 12.2), "rf2_steel_hull", bucket="mega")
    # Heavy concrete dado base plinth (Z=0..1.4m) + upper ribbed dark-slate armor cladding
    b.add_box((0.0, -0.14, 0.70), (8.0, 0.42, 1.40), "rf2_concrete_brutal", bucket="mega")
    b.add_paneled_cladding((0.0, -0.02, 4.4), 7.2, 5.4, 0.34, 3, 2, "rf2_int_wall_slate")
    b.add_paneled_cladding((0.0, -0.02, 9.6), 7.2, 4.4, 0.34, 3, 2, "rf2_int_wall_slate")

    # Flanking structural fluted columns + mid-storey Z=4.0m structural ledger beam
    for sx in (-3.75, 3.75):
        b.add_ibeam((sx, -0.34, 0.0), (sx, -0.34, 12.0), 0.56, 0.72, "rf2_gunmetal", stiffeners=6)
    b.add_box((0.0, -0.28, 3.95), (8.0, 0.58, 0.44), "rf2_gunmetal", bucket="plate")
    b.add_box((0.0, -0.28, 8.20), (8.0, 0.52, 0.38), "rf2_gunmetal", bucket="plate")

    # Twin recessed vertical coolant/hydraulic pipe chases flanking center bay!
    for px in (-2.85, -2.45, 2.45, 2.85):
        pmat = "rf2_copper_pipe" if abs(px) < 2.6 else "rf2_raw_steel"
        b.add_cylinder((px, -0.32, 6.0), 0.13, 11.8, pmat, segs=12, bucket="pipe")
        for fz in (1.8, 4.2, 6.6, 9.0, 11.2):
            b.add_cylinder((px, -0.32, fz), 0.18, 0.14, "rf2_gunmetal", segs=12, bucket="fine")
            b.add_box((px, -0.18, fz), (0.36, 0.28, 0.14), "rf2_gunmetal", bucket="fine")
    b.add_valve_handwheel((-2.45, -0.52, 2.25), radius=0.22, rot=(math.pi * 0.5, 0.0, 0.0))
    b.add_valve_handwheel(( 2.45, -0.52, 2.25), radius=0.22, rot=(math.pi * 0.5, 0.0, 0.0))

    # Ground-floor recessed industrial electrical switchgear & breaker cabinets + status screen (`GRD-13`)!
    for cx in (-1.05, 1.05):
        b.add_box((cx, -0.32, 1.95), (1.65, 0.52, 2.25), "rf2_steel_hull", bucket="plate")
        b.add_box((cx, -0.56, 2.45), (1.35, 0.10, 0.72), "rf2_gunmetal", bucket="frame")
        b.add_louver_bank((cx, -0.56, 1.38), 1.32, 0.78, 0.18, n_blades=5, back_mat="rf2_concrete_dark")
        # Breaker handles & gauges
        for kx in (-0.42, 0.0, 0.42):
            b.add_box((cx + kx, -0.62, 2.45), (0.14, 0.09, 0.24), "rf2_steel_accent", bucket="fine")
    b.add_ui_screen((0.0, -0.58, 2.55), 0.62, 0.48, "GRD-13", yaw_deg=180.0)

    # Upper-storey (Z=4.2m) recessed armored maintenance doorway + backlit signage (`scifi_signage_atlas`)!
    b.add_box((0.0, -0.22, 5.55), (2.25, 0.34, 2.85), "rf2_gunmetal", bucket="plate")
    b.add_box((0.0, -0.32, 5.55), (1.72, 0.18, 2.42), "rf2_steel_alt", bucket="plate")
    b.add_box((0.0, -0.42, 5.55), (0.85, 0.08, 0.45), "rf2_glass_armored", bucket="raw")
    b.add_signage_plate((0.0, -0.38, 7.42), 2.8, 1.02, "danger_high_voltage", yaw_deg=180.0, glow_mat="rf2_emissive_amber")
    b.add_signage_plate((0.0, -0.38, 0.55), 5.2, 0.28, "hazard_trim", yaw_deg=180.0, with_frame=False)

    # Recessed upper furnace/HVAC exhaust louvers (Z=9.8m) + glowing wall sconce fixtures
    b.add_louver_bank((0.0, -0.25, 10.1), 4.2, 2.2, 0.42, n_blades=6, back_mat="rf2_emissive_amber")
    for lx in (-2.8, 2.8):
        b.add_caged_lamp((lx, -0.55, 3.65), width=1.1, emit_mat="rf2_emissive_amber")
        b.add_caged_lamp((lx, -0.55, 7.85), width=1.1, emit_mat="rf2_emissive_cyan")

    b.add_collider_box((0.0, 0.15, 6.0), (8.0, 0.95, 12.2))
    return b


def build_rf2_int_catwalk_stair_8m() -> Rf2Builder:
    """19. Elevated cantilevered steel grating maintenance walkway (Z=4.0m) + full industrial
    staircase climbing 4.0m cleanly with individual grated treads & yellow safety rails!"""
    b = Rf2Builder("rf2_int_catwalk_stair_8m", interior=True)
    # Upper cantilevered grated landing walkway at Z=4.0m (X=-4..+4, Y=0.35..2.05)
    b.add_catwalk_run((0.0, 1.20, 4.00), 8.0, depth=1.70, rail_front=True, rail_back=False, brackets=True)
    # Remove front handrail opening on X in [-3.4..-1.8] visually by framing stair landing portal cleanly
    # Heavy vertical steel support columns anchoring catwalk to floor at X=-3.7 and X=+3.7
    for sx in (-3.75, 3.75):
        b.add_ibeam((sx, 1.95, 0.0), (sx, 1.95, 4.0), 0.34, 0.34, "rf2_gunmetal")
        b.add_ibeam((sx, 0.45, 0.0), (sx, 0.45, 4.0), 0.28, 0.28, "rf2_gunmetal")
        b.add_beam((sx, 1.90, 2.2), (sx, 0.50, 3.85), 0.16, 0.16, "rf2_steel_accent", bucket="frame")

    # Full 4.0m industrial steel-stringer staircase climbing from (X=+3.2, Z=0) to (X=-2.4, Z=4.0) along Y=-0.45!
    x0, x1 = 3.2, -2.4
    z0, z1 = 0.0, 4.0
    sy_c = -0.45
    sw = 1.50
    n_treads = 16
    # Twin heavy C-channel steel stair stringers
    for dy in (-sw * 0.5 - 0.06, sw * 0.5 + 0.06):
        b.add_beam((x0, sy_c + dy, z0), (x1, sy_c + dy, z1), 0.10, 0.30, "rf2_gunmetal", bucket="plate")
        # Dual yellow tubular stair handrails + stanchion posts
        b.add_beam((x0, sy_c + dy, z0 + 1.05), (x1, sy_c + dy, z1 + 1.05), 0.06, 0.06, "rf2_hazard_yellow", bucket="frame")
        b.add_beam((x0, sy_c + dy, z0 + 0.55), (x1, sy_c + dy, z1 + 0.55), 0.04, 0.04, "rf2_hazard_yellow", bucket="fine")
        for pi in range(5):
            t = pi / 4.0
            px = x0 + (x1 - x0) * t
            pz = z0 + (z1 - z0) * t
            b.add_box((px, sy_c + dy, pz + 0.52), (0.055, 0.055, 1.06), "rf2_hazard_yellow", bucket="fine")
    # 16 individual grated treads with yellow anti-slip nosing strips!
    for i in range(n_treads):
        t = (i + 0.5) / n_treads
        tx = x0 + (x1 - x0) * t
        tz = z0 + (z1 - z0) * t
        b.add_box((tx, sy_c, tz), (0.36, sw, 0.06), "rf2_grate", bucket="frame")
        b.add_box((tx + 0.16, sy_c, tz + 0.025), (0.05, sw - 0.04, 0.03), "rf2_hazard_yellow", bucket="fine")

    # Under-deck pressurized utility conduit run + caged walkway work lamps!
    for pz in (3.55, 3.25):
        b.add_tube((-4.0, 1.65, pz), (4.0, 1.65, pz), 0.095, "rf2_copper_pipe" if pz > 3.4 else "rf2_raw_steel", segs=10, bucket="pipe")
    for lx in (-2.2, 2.2):
        b.add_caged_lamp((lx, 0.85, 3.68), width=1.15, emit_mat="rf2_emissive_amber")
    # Intermediate stair support column
    b.add_ibeam((0.4, sy_c - sw * 0.5, 0.0), (0.4, sy_c - sw * 0.5, 2.0), 0.22, 0.22, "rf2_gunmetal")

    b.add_collider_box((0.0, 1.2, 3.92), (8.0, 1.7, 0.22))
    return b


def build_rf2_int_blast_gate_8m() -> Rf2Builder:
    """20. Heavy parted double-leaf industrial freight airlock bulkhead (6.0m x 5.2m clear opening!)
    with thick retracted door leaves, hydraulic rams, signage header & LCK-08 access keypad!"""
    b = Rf2Builder("rf2_int_blast_gate_8m", interior=True)
    # Thick >=0.65m watertight concrete & steel airlock surround frame (total 8.0m x 1.6m x 8.0m; clear opening 5.8m x 5.2m!)
    for sx in (-3.45, 3.45):
        b.add_box((sx, 0.0, 4.0), (1.10, 1.55, 8.0), "rf2_steel_hull", bucket="mega")
        b.add_ibeam((sx + (0.45 if sx < 0 else -0.45), -0.68, 0.0), (sx + (0.45 if sx < 0 else -0.45), -0.68, 8.0), 0.32, 0.42, "rf2_gunmetal")
        b.add_ibeam((sx + (0.45 if sx < 0 else -0.45),  0.68, 0.0), (sx + (0.45 if sx < 0 else -0.45),  0.68, 8.0), 0.32, 0.42, "rf2_gunmetal")
    # Heavy armored lintel bulkhead above Z=5.2m (Z=5.2..8.0m)
    b.add_box((0.0, 0.0, 6.6), (8.0, 1.55, 2.8), "rf2_steel_hull", bucket="mega")
    b.add_paneled_cladding((0.0, -0.78, 6.7), 6.2, 2.3, 0.24, 3, 1, "rf2_int_wall_slate")
    b.add_paneled_cladding((0.0,  0.78, 6.7), 6.2, 2.3, 0.24, 3, 1, "rf2_int_wall_slate", rot_z=math.pi)

    # Parted thick chamfered blast door leaves retracted cleanly into left/right pockets (clear gap X=-2.55..+2.55 = 5.1m wide!)
    for sx_sign in (-1, 1):
        dx = sx_sign * 3.12
        b.add_box((dx, 0.0, 2.6), (1.12, 0.62, 5.10), "rf2_steel_accent", bucket="plate")
        # Bevelled door locking dogs & vertical hazard stripe edge
        b.add_box((dx - sx_sign * 0.56, 0.0, 2.6), (0.14, 0.68, 5.02), "rf2_hazard_yellow", bucket="frame")
        for lz in (0.95, 2.60, 4.25):
            b.add_cylinder((dx - sx_sign * 0.64, 0.0, lz), 0.12, 0.28, "rf2_raw_steel", segs=12, bucket="pipe", rot=(0.0, math.pi * 0.5, 0.0))
        # Massive diagonal overhead hydraulic door actuator rams on both faces!
        for fy in (-0.82, 0.82):
            b.add_tube((sx_sign * 3.55, fy, 7.25), (sx_sign * 1.45, fy, 5.65), 0.16, "rf2_steel_accent", segs=14, bucket="pipe")
            b.add_tube((sx_sign * 2.20, fy, 6.22), (sx_sign * 0.95, fy, 5.32), 0.095, "rf2_raw_steel", segs=12, bucket="pipe")
        # Warning strobe beacons on both sides
        b.add_box((sx_sign * 3.25, -0.86, 4.75), (0.34, 0.26, 0.44), "rf2_gunmetal", bucket="fine")
        b.add_cylinder((sx_sign * 3.25, -0.96, 4.75), 0.11, 0.24, "rf2_emissive_amber", segs=12, bucket="raw")

    # Bolted steel floor door-track sill & recessed hazard strips
    b.add_box((0.0, 0.0, 0.04), (6.0, 1.52, 0.08), "rf2_gunmetal", bucket="frame")
    b.add_box((0.0, 0.0, 0.06), (5.8, 0.34, 0.05), "rf2_grate", bucket="raw")

    # Crisp illuminated AIRLOCK // PRESSURIZED header sign + hazard trim + LCK-08 biometric keypad!
    b.add_signage_plate((0.0, -0.92, 6.55), 3.6, 1.32, "airlock_pressurized", yaw_deg=180.0, glow_mat="rf2_emissive_cyan")
    b.add_signage_plate((0.0, -0.90, 5.45), 5.6, 0.34, "hazard_trim", yaw_deg=180.0, with_frame=False)
    b.add_box((3.28, -0.84, 1.55), (0.64, 0.22, 0.92), "rf2_gunmetal", bucket="frame")
    b.add_ui_screen((3.28, -0.96, 1.65), 0.44, 0.38, "LCK-08", yaw_deg=180.0)

    b.add_collider_box((-3.45, 0.0, 4.0), (1.15, 1.6, 8.0))
    b.add_collider_box(( 3.45, 0.0, 4.0), (1.15, 1.6, 8.0))
    b.add_collider_box((0.0, 0.0, 6.6), (8.0, 1.6, 2.8))
    return b


def build_rf2_int_smelter_core_unit() -> Rf2Builder:
    """21. Hero interior industrial centerpiece: colossal glowing plasma-smelter / ore-refining
    containment vessel with sweeping Bezier slag/coolant pipes, spoked valves, gauges & catwalk!"""
    b = Rf2Builder("rf2_int_smelter_core_unit", interior=True)
    # Heavy octagonal concrete & gunmetal crucible pedestal base (Z=0..2.2m)
    oct_b = [(3.45 * math.cos(math.pi * (2 * i + 1) / 8), 3.45 * math.sin(math.pi * (2 * i + 1) / 8)) for i in range(8)]
    oct_t = [(2.95 * math.cos(math.pi * (2 * i + 1) / 8), 2.95 * math.sin(math.pi * (2 * i + 1) / 8)) for i in range(8)]
    b.add_tapered_prism(oct_b, oct_t, 0.0, 2.0, "rf2_concrete_brutal", bucket="mega")
    b.add_cylinder((0.0, 0.0, 2.25), 2.75, 0.55, "rf2_gunmetal", segs=24, bucket="plate")

    # Central BLAZING MOLTEN PLASMA-SMELTER CONTAINMENT CORE (Z=2.5..8.4m)
    b.add_cylinder((0.0, 0.0, 5.45), 1.48, 5.8, "rf2_emissive_furnace", segs=24, bucket="raw")
    # Magnetic plasma containment induction coils (6 heavy dark bronze/gunmetal rings + cyan plasma arcs!)
    for cz in (3.1, 4.1, 5.1, 6.1, 7.1, 8.1):
        b.add_torus_ring((0.0, 0.0, cz), 1.88, 0.22, "rf2_gunmetal", major_segs=28, minor_segs=10)
        b.add_torus_ring((0.0, 0.0, cz), 1.62, 0.075, "rf2_emissive_cyan" if cz in (4.1, 7.1) else "rf2_copper_pipe",
                         major_segs=28, minor_segs=8)

    # 6 Heavy vertical armored containment ribs + sweeping Bezier slag/coolant manifold pipes!
    for k in range(6):
        a = k * math.pi / 3.0
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        # Massive curved structural armored rib framing the glowing core
        b.add_box((0.0, -2.28, 5.5), (0.48, 0.68, 6.4), "rf2_steel_hull", bucket="plate")
        b.add_box((0.0, -2.62, 5.5), (0.24, 0.22, 5.8), "rf2_steel_accent", bucket="frame")
        # Sweeping Bezier high-pressure coolant & molten-slag pipe curving from upper vessel to floor manifold!
        pmat = "rf2_copper_pipe" if k % 2 == 0 else "rf2_raw_steel"
        b.add_bezier_pipe(
            [(0.55, -2.15, 8.6), (0.85, -3.15, 7.6), (0.85, -3.45, 4.2), (0.75, -3.25, 1.3), (0.55, -2.65, 0.6)],
            0.22, pmat, flange_mat="rf2_gunmetal", segs_per_span=4, flange_every=3,
        )
        b.add_valve_handwheel((0.85, -3.72, 1.55), radius=0.26, rot=(math.pi * 0.5, 0.0, 0.0))
        # Floor pump & slag collector manifold block
        b.add_box((0.0, -3.15, 0.55), (1.15, 0.95, 1.10), "rf2_gunmetal", bucket="plate")
        b.pop_xform()

    # Circumferential octagonal grated inspection balcony at Z=4.0m (connects seamlessly to hall catwalks!)
    n_seg = 8
    rc = 3.25
    for i in range(n_seg):
        a = i * math.pi * 0.25
        b.add_catwalk_run((rc * math.cos(a), rc * math.sin(a), 4.0), 2.75, depth=1.15,
                          rot_z=a + math.pi * 0.5, rail_front=True, brackets=True)

    # Upper exhaust collector hood, tapered plasma chimney throat & ceiling coupling flange (Z=8.4..11.4m)
    b.add_cylinder((0.0, 0.0, 9.2), 2.65, 1.6, "rf2_gunmetal", segs=24, bucket="plate", radius_top=1.75)
    b.add_cylinder((0.0, 0.0, 10.7), 1.68, 1.6, "rf2_steel_hull", segs=24, bucket="pipe")
    b.add_torus_ring((0.0, 0.0, 11.45), 1.88, 0.22, "rf2_steel_accent", major_segs=24, minor_segs=8)
    # Control diagnostics pedestal & REF-15 UI monitor mounted at front (-Y) base
    b.add_box((0.0, -3.65, 1.05), (1.25, 0.58, 1.35), "rf2_gunmetal", bucket="plate")
    b.add_ui_screen((0.0, -3.96, 1.35), 0.92, 0.68, "REF-15", yaw_deg=180.0, pitch_deg=-15.0)
    b.add_signage_plate((0.0, -2.95, 8.95), 2.4, 0.88, "deep_core_bore", yaw_deg=180.0, glow_mat="rf2_emissive_furnace")

    b.add_collider_box((0.0, 0.0, 5.6), (6.4, 6.4, 11.2))
    return b


def build_rf2_int_control_overlook_8m() -> Rf2Builder:
    """22. Elevated cantilevered panoramic canted-glass Refinery & Cargo Logistics Control Room
    (8.0m x 6.4m x 4.4m, >=0.45m watertight shell!) overlooking the 12m smelter/cargo hall!"""
    b = Rf2Builder("rf2_int_control_overlook_8m", interior=True)
    # Watertight >=0.48m structural floor slab (Z=-0.48..0.0) & cantilevered under-belly steel truss brackets!
    b.add_box((0.0, 0.0, -0.24), (8.2, 6.6, 0.48), "rf2_steel_hull", bucket="mega")
    b.add_box((0.0, 0.0, 0.01), (7.6, 6.0, 0.04), "rf2_concrete_dark", bucket="plate")
    # Recessed grated sub-floor cable trench running across the control room
    b.add_box((0.0, 0.65, 0.03), (7.2, 0.85, 0.04), "rf2_grate", bucket="raw")
    for sx in (-3.6, -1.2, 1.2, 3.6):
        b.add_ibeam((sx, 3.2, -0.5), (sx, -3.2, -0.5), 0.34, 0.48, "rf2_gunmetal")
        b.add_beam((sx, 3.1, -3.2), (sx, -2.8, -0.52), 0.28, 0.28, "rf2_steel_accent", bucket="frame")

    # Watertight >=0.48m ceiling deck (Z=3.92..4.42) with recessed armored overhead cable trays & linear LED troffers
    b.add_box((0.0, 0.0, 4.18), (8.2, 6.6, 0.50), "rf2_steel_hull", bucket="mega")
    for ry in (-2.0, 0.0, 2.0):
        b.add_ibeam((-3.9, ry, 3.82), (3.9, ry, 3.82), 0.28, 0.34, "rf2_gunmetal")
    for lx in (-2.4, 0.0, 2.4):
        b.add_caged_lamp((lx, 0.35, 3.72), width=1.65, emit_mat="rf2_emissive_cyan")
        b.add_caged_lamp((lx, -1.65, 3.72), width=1.45, emit_mat="rf2_emissive_amber")

    # Watertight >=0.48m West & East sidewalls (X=-4.0, +4.0) with wall racks, conduits & backlit signage!
    for sx_sign in (-1, 1):
        wx = sx_sign * 3.92
        b.add_box((wx, 0.0, 2.0), (0.52, 6.6, 4.2), "rf2_int_wall_slate", bucket="mega")
        b.add_paneled_cladding((wx - sx_sign * 0.26, 0.2, 2.0), 5.4, 3.5, 0.18, 3, 2, "rf2_int_wall_slate",
                               rot_z=math.pi * 0.5 if sx_sign < 0 else -math.pi * 0.5)
        # Side telemetry wall displays & server/relay cabinets
        if sx_sign < 0:
            b.add_ui_screen((wx + 0.34, 0.4, 2.05), 1.35, 0.85, "GRD-13", yaw_deg=-90.0)
            b.add_signage_plate((wx + 0.34, -1.5, 2.75), 1.65, 0.62, "restricted_access", yaw_deg=-90.0, glow_mat="rf2_emissive_amber")
        else:
            b.add_ui_screen((wx - 0.34, 0.4, 2.05), 1.35, 0.85, "MET-10", yaw_deg=90.0)
            b.add_signage_plate((wx - 0.34, -1.5, 2.75), 1.65, 0.62, "sector_07_transit", yaw_deg=90.0, glow_mat="rf2_emissive_cyan")

    # Watertight >=0.48m Rear Wall (+Y = +3.2m) with central access airlock bulkhead door & pipe chases
    b.add_box((0.0, 3.16, 2.0), (8.2, 0.52, 4.2), "rf2_int_wall_slate", bucket="mega")
    b.add_box((0.0, 2.86, 1.45), (1.85, 0.18, 2.75), "rf2_gunmetal", bucket="plate")
    b.add_signage_plate((0.0, 2.78, 3.15), 2.4, 0.88, "airlock_pressurized", yaw_deg=180.0, glow_mat="rf2_emissive_cyan")

    # HERO FRONT (-Y = -3.2m): Panoramic 16-deg outward-canted armored viewport glazing + heavy mullions!
    # Low armored knee-wall apron (Z=0..0.95m) + upper glare visor fascia (Z=3.25..3.95m)
    b.add_box((0.0, -3.05, 0.48), (8.0, 0.42, 0.96), "rf2_gunmetal", bucket="plate")
    b.add_box((0.0, -3.45, 3.62), (8.0, 0.46, 0.72), "rf2_gunmetal", bucket="plate")
    # 5 heavy sloped steel window mullions + 4 wide panoramic canted armored glass panes!
    tilt = math.radians(-14.0)
    for mx in (-3.68, -1.84, 0.0, 1.84, 3.68):
        b.add_box((mx, -3.28, 2.15), (0.20, 0.34, 2.55), "rf2_gunmetal", bucket="frame", rot=(tilt, 0.0, 0.0))
    for gx in (-2.76, -0.92, 0.92, 2.76):
        b.add_box((gx, -3.28, 2.15), (1.66, 0.05, 2.38), "rf2_glass_armored", bucket="raw", rot=(tilt, 0.0, 0.0))
    # Exterior armored glare brow & warning light strip over viewport
    b.add_box((0.0, -3.85, 3.85), (8.2, 0.75, 0.22), "rf2_steel_accent", bucket="plate")
    b.add_box((0.0, -3.88, 3.72), (7.6, 0.12, 0.10), "rf2_emissive_amber", bucket="raw")

    b.add_collider_box((0.0, 0.0, -0.24), (8.2, 6.6, 0.48))
    b.add_collider_box((0.0, 0.0, 4.18), (8.2, 6.6, 0.50))
    return b


def build_rf2_int_logistics_console() -> Rf2Builder:
    """23. Curved multi-screen industrial refinery & cargo-manifest workstation mapped cleanly to
    `ui_screens_atlas.png` (REF-15, LOG-09, PWR-07, PRT-03 — ZERO blank white screens!) + 2 matte ergonomic chairs!"""
    b = Rf2Builder("rf2_int_logistics_console", interior=True)
    # Heavy chamfered curved multi-station gunmetal console pedestal & cable bay (operator sits at +Y facing -Y!)
    # Wait: let's orient console front monitors facing +Y (so operator sits at +Y looking toward -Y,
    # and in Render 5 camera sits at +Y looking past screens toward -Y panoramic glass window!)
    b.add_box((0.0, -0.15, 0.42), (3.45, 0.85, 0.84), "rf2_gunmetal", bucket="plate")
    b.add_box((-1.55, 0.12, 0.42), (0.85, 0.75, 0.84), "rf2_gunmetal", bucket="plate", rot=(0.0, 0.0, math.radians(-22)))
    b.add_box(( 1.55, 0.12, 0.42), (0.85, 0.75, 0.84), "rf2_gunmetal", bucket="plate", rot=(0.0, 0.0, math.radians( 22)))
    # Sloped dark-slate operator work desk surface + matte rubber wrist rests
    b.add_box((0.0, 0.05, 0.84), (3.55, 0.92, 0.08), "rf2_int_wall_slate", bucket="plate")
    b.add_box((0.0, 0.44, 0.89), (3.20, 0.14, 0.04), "rf2_rubber_matte", bucket="frame")
    # Recessed lower footwell illumination strip & side server vents
    b.add_box((0.0, 0.30, 0.18), (2.8, 0.06, 0.06), "rf2_emissive_cyan", bucket="raw")
    for sx in (-1.35, 1.35):
        b.add_louver_bank((sx, -0.58, 0.42), 0.72, 0.56, 0.12, n_blades=4, back_mat="rf2_concrete_dark")

    # Tactile sloped keyboards, crane-gantry throttle quadrants, rotary dials & illuminated switches!
    for kx in (-0.82, 0.82):
        b.add_box((kx, 0.22, 0.90), (0.72, 0.28, 0.045), "rf2_gunmetal", bucket="frame", rot=(math.radians(-10), 0.0, 0.0))
        for ki in range(6):
            for kj in range(3):
                b.add_box((kx - 0.26 + ki * 0.104, 0.15 + kj * 0.065, 0.935), (0.075, 0.045, 0.02),
                          "rf2_raw_steel" if (ki + kj) % 4 != 0 else "rf2_emissive_amber", bucket="fine")
        # Heavy industrial dual crane-hoist / smelter throttle levers
        b.add_box((kx + 0.52, 0.20, 0.91), (0.22, 0.26, 0.06), "rf2_gunmetal", bucket="frame")
        for lx in (-0.045, 0.045):
            b.add_beam((kx + 0.52 + lx, 0.20, 0.94), (kx + 0.52 + lx, 0.12, 1.12), 0.022, 0.022, "rf2_raw_steel", bucket="fine")
            b.add_cylinder((kx + 0.52 + lx, 0.12, 1.13), 0.028, 0.09, "rf2_steel_accent", segs=10, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # Elevated curved monitor bridge holding 4 CRISP UV-mapped `ui_screens_atlas.png` hooded OLED monitors!
    # Monitors face +Y (yaw_deg=0.0 => front faces +Y, text reads left-to-right when viewed from +Y!)
    b.add_box((0.0, -0.32, 1.02), (3.35, 0.22, 0.34), "rf2_gunmetal", bucket="plate")
    b.add_ui_screen(( 0.00, -0.18, 1.32), 0.92, 0.62, "REF-15", yaw_deg=0.0,   pitch_deg=-10.0)
    b.add_ui_screen((-1.02, -0.02, 1.32), 0.88, 0.60, "LOG-09", yaw_deg=-18.0, pitch_deg=-10.0)
    b.add_ui_screen(( 1.02, -0.02, 1.32), 0.88, 0.60, "PWR-07", yaw_deg= 18.0, pitch_deg=-10.0)
    # Angled upper overhead dispatch ticker screen (`PRT-03 // FLIGHT DEPARTURES`) on articulated steel arms!
    b.add_beam((-0.55, -0.38, 1.25), (-0.55, -0.32, 1.88), 0.045, 0.045, "rf2_gunmetal", bucket="frame")
    b.add_beam(( 0.55, -0.38, 1.25), ( 0.55, -0.32, 1.88), 0.045, 0.045, "rf2_gunmetal", bucket="frame")
    b.add_ui_screen((0.0, -0.26, 1.92), 1.15, 0.42, "PRT-03", yaw_deg=0.0, pitch_deg=-18.0)

    # 2 Sculpted MATTE ERGONOMIC OPERATOR CHAIRS seated cleanly at +Y facing the screens (-Y)!
    # Chair default backrest is at -Y so facing -Y means yaw_deg=180!
    b.add_ergonomic_chair((-0.82, 1.08, 0.0), yaw_deg=172.0, accent_mat="rf2_steel_accent")
    b.add_ergonomic_chair(( 0.82, 1.12, 0.0), yaw_deg=188.0, accent_mat="rf2_steel_alt")

    b.add_collider_box((0.0, 0.25, 0.95), (3.8, 2.2, 1.9))
    return b


def build_rf2_int_cargo_pallet_loader() -> Rf2Builder:
    """24. Detailed interior freight-handling pallet racks, strapped magnetic cryo-canisters,
    heavy tool chest, coiled air-hose & motorized hydraulic pallet loader!"""
    b = Rf2Builder("rf2_int_cargo_pallet_loader", interior=True)
    # Heavy 2-tier industrial steel pallet rack (X=-2.8..+1.0, Y=-1.1..+1.1, Z=0..3.6m)
    for rx in (-2.75, -0.85, 1.05):
        for ry in (-0.95, 0.95):
            b.add_ibeam((rx, ry, 0.0), (rx, ry, 3.65), 0.14, 0.14, "rf2_steel_alt")
        b.add_beam((rx, -0.92, 0.2), (rx, 0.92, 1.8), 0.07, 0.07, "rf2_gunmetal", bucket="frame")
        b.add_beam((rx,  0.92, 1.8), (rx, -0.92, 3.4), 0.07, 0.07, "rf2_gunmetal", bucket="frame")
    for tz in (0.12, 1.82, 3.48):
        for ry in (-0.95, 0.95):
            b.add_box((-0.85, ry, tz), (3.92, 0.12, 0.16), "rf2_hazard_yellow", bucket="frame")
        b.add_box((-0.85, 0.0, tz + 0.06), (3.72, 1.82, 0.06), "rf2_grate", bucket="raw")

    # Loaded freight crates & strapped magnetic cryo-canister pallets across both rack tiers!
    for cx, cz, cmat in ((-1.80, 0.72, "rf2_steel_accent"), (0.10, 0.72, "rf2_steel_hull"), (-1.80, 2.42, "rf2_steel_cream")):
        b.add_box((cx, 0.0, cz), (1.48, 1.38, 1.02), cmat, bucket="plate")
        for sx in (-0.52, 0.52):
            b.add_box((cx + sx, 0.0, cz), (0.09, 1.44, 1.08), "rf2_gunmetal", bucket="frame")
        b.add_box((cx, -0.71, cz + 0.18), (0.82, 0.05, 0.22), "rf2_hazard_yellow", bucket="fine")
    # Upper-right rack bay: 6 upright magnetic cryo-fuel canisters bound in yellow frame!
    for ix in (-0.32, 0.10, 0.52):
        for iy in (-0.34, 0.34):
            b.add_cylinder((ix, iy, 2.45), 0.17, 1.08, "rf2_steel_cream", segs=14, bucket="pipe")
            b.add_torus_ring((ix, iy, 2.25), 0.18, 0.025, "rf2_steel_accent", major_segs=14, minor_segs=6)
            b.add_torus_ring((ix, iy, 2.75), 0.18, 0.025, "rf2_emissive_cyan", major_segs=14, minor_segs=6)

    # Motorized hydraulic industrial pallet-jack / mini-forklift parked on right side (X=+2.25)!
    lx = 2.28
    b.add_box((lx, 0.15, 0.52), (1.28, 1.52, 0.72), "rf2_hazard_yellow", bucket="plate")
    b.add_box((lx, 0.45, 1.18), (1.16, 0.78, 0.64), "rf2_gunmetal", bucket="plate")
    # Dual heavy vertical mast rails + hydraulic lift cylinder + twin steel forks!
    for mx in (lx - 0.42, lx + 0.42):
        b.add_ibeam((mx, -0.68, 0.18), (mx, -0.68, 2.65), 0.14, 0.18, "rf2_gunmetal")
        b.add_box((mx, -1.25, 0.22), (0.16, 1.18, 0.07), "rf2_raw_steel", bucket="frame")
    b.add_cylinder((lx, -0.62, 1.35), 0.09, 2.15, "rf2_raw_steel", segs=12, bucket="pipe")
    # Roll-cage overhead guard + 4 rugged industrial rubber wheels + amber warning strobe!
    for sx in (lx - 0.54, lx + 0.54):
        b.add_beam((sx, 0.82, 1.48), (sx, -0.64, 2.18), 0.06, 0.06, "rf2_gunmetal", bucket="frame")
    b.add_box((lx, 0.08, 2.18), (1.18, 1.52, 0.08), "rf2_gunmetal", bucket="frame")
    b.add_cylinder((lx, 0.72, 2.34), 0.09, 0.20, "rf2_emissive_amber", segs=12, bucket="raw")
    for wx in (lx - 0.66, lx + 0.66):
        for wy in (-0.42, 0.62):
            b.add_cylinder((wx, wy, 0.28), 0.28, 0.22, "rf2_rubber_matte", segs=14, bucket="pipe", rot=(0.0, math.pi * 0.5, 0.0))
            b.add_cylinder((wx, wy, 0.28), 0.14, 0.24, "rf2_steel_accent", segs=12, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # Heavy red/orange rolling mechanic tool chest + signage plate on rack end!
    b.add_box((-3.35, -0.15, 0.64), (0.82, 1.25, 1.18), "rf2_steel_accent", bucket="plate")
    for dz in (0.28, 0.52, 0.76, 1.00):
        b.add_box((-3.78, -0.15, dz), (0.04, 1.06, 0.18), "rf2_gunmetal", bucket="fine")
        b.add_box((-3.82, -0.15, dz + 0.04), (0.04, 0.72, 0.03), "rf2_raw_steel", bucket="fine")
    b.add_signage_plate((-0.85, -1.04, 3.55), 1.95, 0.72, "mag_lock_deck", yaw_deg=180.0, glow_mat="rf2_emissive_amber")

    b.add_collider_box((-0.2, 0.0, 1.8), (6.6, 2.8, 3.6))
    return b


# ==============================================================================================
# 6. Component Registry & Export Pipeline (24 Visual GLBs + 24 Collision GLBs + JSON Manifest)
# ==============================================================================================

RF2_COMPONENTS: dict[str, dict[str, Any]] = {
    # Group 1: Colossal Cracking, Smelting & Tank Infrastructure (8)
    "rf2_cracker_base_16m":          {"fn": build_rf2_cracker_base_16m,          "category": "1_refinery_towers"},
    "rf2_cracker_tower_seg_16m":     {"fn": build_rf2_cracker_tower_seg_16m,     "category": "1_refinery_towers"},
    "rf2_flare_exhaust_crown_24m":   {"fn": build_rf2_flare_exhaust_crown_24m,   "category": "1_refinery_towers"},
    "rf2_cryo_tank_sphere_16m":      {"fn": build_rf2_cryo_tank_sphere_16m,      "category": "1_refinery_towers"},
    "rf2_silo_battery_16m":          {"fn": build_rf2_silo_battery_16m,          "category": "1_refinery_towers"},
    "rf2_pipe_viaduct_16m":          {"fn": build_rf2_pipe_viaduct_16m,          "category": "1_refinery_towers"},
    "rf2_heat_exchanger_bank_16m":   {"fn": build_rf2_heat_exchanger_bank_16m,   "category": "1_refinery_towers"},
    "rf2_smelter_furnace_bay_16m":   {"fn": build_rf2_smelter_furnace_bay_16m,   "category": "1_refinery_towers"},
    # Group 2: Intermodal Starport Cargo Apron & Freight Logistics (8)
    "rf2_cargo_pad_24m":             {"fn": build_rf2_cargo_pad_24m,             "category": "2_cargo_starport"},
    "rf2_straddle_gantry_crane_24m": {"fn": build_rf2_straddle_gantry_crane_24m, "category": "2_cargo_starport"},
    "rf2_iso_container_stack_8m":    {"fn": build_rf2_iso_container_stack_8m,    "category": "2_cargo_starport"},
    "rf2_cargo_warehouse_bay_16m":   {"fn": build_rf2_cargo_warehouse_bay_16m,   "category": "2_cargo_starport"},
    "rf2_apron_slab_16m":            {"fn": build_rf2_apron_slab_16m,            "category": "2_cargo_starport"},
    "rf2_fuel_transfer_skid_8m":     {"fn": build_rf2_fuel_transfer_skid_8m,     "category": "2_cargo_starport"},
    "rf2_freight_conveyor_bridge_16m": {"fn": build_rf2_freight_conveyor_bridge_16m, "category": "2_cargo_starport"},
    "rf2_floodlight_tower_24m":      {"fn": build_rf2_floodlight_tower_24m,      "category": "2_cargo_starport"},
    # Group 3: Soaring Navigable Refinery & Cargo Control Interiors (8)
    "rf2_int_hall_truss_16m":        {"fn": build_rf2_int_hall_truss_16m,        "category": "3_navigable_interiors"},
    "rf2_int_hall_wall_8m":          {"fn": build_rf2_int_hall_wall_8m,          "category": "3_navigable_interiors"},
    "rf2_int_catwalk_stair_8m":      {"fn": build_rf2_int_catwalk_stair_8m,      "category": "3_navigable_interiors"},
    "rf2_int_blast_gate_8m":         {"fn": build_rf2_int_blast_gate_8m,         "category": "3_navigable_interiors"},
    "rf2_int_smelter_core_unit":     {"fn": build_rf2_int_smelter_core_unit,     "category": "3_navigable_interiors"},
    "rf2_int_control_overlook_8m":   {"fn": build_rf2_int_control_overlook_8m,   "category": "3_navigable_interiors"},
    "rf2_int_logistics_console":     {"fn": build_rf2_int_logistics_console,     "category": "3_navigable_interiors"},
    "rf2_int_cargo_pallet_loader":   {"fn": build_rf2_int_cargo_pallet_loader,   "category": "3_navigable_interiors"},
}


def build_component(name: str, biome: str = "cinder") -> tuple[bpy.types.Object, bpy.types.Object | None, dict[str, Any]]:
    spec = RF2_COMPONENTS[name]
    builder: Rf2Builder = spec["fn"]()
    obj, col_obj = builder.finish(biome=biome)
    mesh = obj.data
    mesh.calc_loop_triangles()
    tris = len(mesh.loop_triangles)
    verts = len(mesh.vertices)
    xs = [v.co.x for v in mesh.vertices] or [0.0]
    ys = [v.co.y for v in mesh.vertices] or [0.0]
    zs = [v.co.z for v in mesh.vertices] or [0.0]
    meta = {
        "name": name,
        "category": spec["category"],
        "interior": builder.interior,
        "tris": tris,
        "verts": verts,
        "bounds_min": [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
        "bounds_max": [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)],
        "slots": list(obj.get("rf2_slots", [])),
        "sockets": builder.sockets,
    }
    return obj, col_obj, meta


def export_all_components(out_dir: str = RF2_OUT_DIR, biome: str = "cinder") -> dict[str, Any]:
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    manifest: dict[str, Any] = {
        "kit": "refinery_v2",
        "biome": biome,
        "count": len(RF2_COMPONENTS),
        "total_tris": 0,
        "components": {},
    }

    for pname in RF2_COMPONENTS.keys():
        # Clear scene objects between exports
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        for m in list(bpy.data.meshes):
            if m.users == 0:
                bpy.data.meshes.remove(m)

        obj, col_obj, meta = build_component(pname, biome=biome)
        vis_path = os.path.join(out_dir, f"{pname}.glb")
        export_glb(obj, vis_path)
        if col_obj is not None:
            col_path = os.path.join(out_dir, f"{pname}_c.glb")
            export_glb(col_obj, col_path)
            meta["collision_glb"] = f"{pname}_c.glb"
        meta["visual_glb"] = f"{pname}.glb"
        manifest["components"][pname] = meta
        manifest["total_tris"] += meta["tris"]
        print(f"[refinery_v2] Exported {pname:<34s} | {meta['tris']:>7,d} tris | bounds Z=[{meta['bounds_min'][2]:.1f}, {meta['bounds_max'][2]:.1f}]", flush=True)

    manifest["elapsed_s"] = round(time.time() - t0, 2)
    mpath = os.path.join(out_dir, "refinery_v2_components.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[refinery_v2] ALL 24 COMPONENTS EXPORTED: {manifest['total_tris']:,d} UNIQUE TRIS in {manifest['elapsed_s']:.1f}s -> {mpath}", flush=True)
    return manifest
