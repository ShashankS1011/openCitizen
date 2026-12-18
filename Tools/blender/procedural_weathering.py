#!/usr/bin/env python3
"""Shared Cycles Procedural Weathering, Architectural Facade PBR & Grime Micro-Scatter Engine.

`Tools/blender/procedural_weathering.py`

Mirrors our exact 5 UE 5.8 `M_SpaceGame_TieredMaster` procedural weathering vectors from
`Content/Data/World/weathering_profiles.json` inside Blender Cycles (4.x / 5.x):

  1. `DirtGrime`      — Ground-contact splash & baseboard grime (Z = 0..1.4 m) + ambient soot
  2. `SandblastWear`  — Multi-scale stucco/paint erosion exposing dark substrate + blown sand drifts
  3. `OilRustStreaks` — Vertical rain/oil/rust drips down exterior facades, pipes & under eaves
  4. `WetPuddleSheen` — Glossy rain-puddle roughness & dark porous sheen on upward alley floors
  5. `FloorScuffDust` — Foot-traffic floor scuffing, baseboard wear & tracked-in corner dust

Also completely eliminates flat-white / untextured building facades in Cycles by:
  - Assigning rich palette-driven multi-element architectural PBR paneling (colored stone,
    slate, concrete, brick, terracotta, titanium + horizontal trim seams + recessed lit windows)
    to every `mats=0` building GLB AND proper emissive shaders to `mats=0` neon signs & lamps.
  - Injecting world-space procedural micro-grain, panel seams & bump into untextured flat-RGB
    glTF materials before splicing the `SG_ProceduralWeathering` node group onto `Principled BSDF`.
  - Spawning deterministic weathering micro-scatter (oil spills, stained grates, alley trash,
    windblown desert sand drifts, soot halos & scuffed grime patches) scaled by the 5 vectors.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
UNREAL_DIR = REPO_ROOT / "Tools" / "unreal"
if str(UNREAL_DIR) not in sys.path:
    sys.path.insert(0, str(UNREAL_DIR))

import upgrade_master_pbr_weathering as uwp  # noqa: E402

try:
    import bpy  # type: ignore
    from mathutils import Euler, Vector  # type: ignore
except ImportError:  # pragma: no cover - pure-Python mode for unit tests
    bpy = None
    Euler = None
    Vector = None


PROFILES_PATH = uwp.PROFILES_PATH
WEATHERING_VECTORS = uwp.WEATHERING_VECTOR_NAMES
WEATHERING_TIERS = uwp.WEATHERING_TIERS

# Shot -> canonical weathering preset mapping for Street Vibes
STREET_SHOT_PRESETS: dict[str, str] = {
    "m1_neonoir_alley": "meridian_neonoir_underworld",
    "m2_dockside_industrial": "meridian_dockside_industrial",
    "m3_commercial_boulevard": "meridian_commercial_boulevard",
    "m4_upscale_civic_plaza": "meridian_upscale_plaza",
    "k1_mos_karran_bazaar": "kharis_bazaar_poor",
    "k2_mos_karran_outer_shanty": "kharis_jakku_shanty_village",
    "k3_kharis_loc03_jakku": "kharis_jakku_shanty_village",
    "k4_kharis_loc10_vaelen": "kharis_jakku_shanty_village",
}


# ===========================================================================
# 1. Pure-Python Profile & Architectural Facade Resolution
# ===========================================================================
def load_profiles() -> dict[str, Any]:
    return uwp.load_weathering_profiles(PROFILES_PATH)


def resolve_tier_weathering(
    tier_name: str,
    biome: str = "temperate",
    *,
    is_interior: bool = False,
    profiles_doc: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Resolves one of the 4 canonical ladder tiers (`tier1_baseline`..`tier4_derelict`)."""
    return uwp.get_tier_weathering(
        tier_name, biome=biome, is_interior=is_interior, profiles_doc=profiles_doc,
    )


def get_clean_profile(biome: str = "temperate", *, is_interior: bool = False) -> dict[str, Any]:
    doc = load_profiles()
    bkey = biome if biome in doc["biomes"] else "temperate"
    bcfg = doc["biomes"][bkey]
    return {
        "preset": "clean_baseline",
        "tier": "clean",
        "tier_index": 0,
        "label": "Clean Baseline (Unweathered)",
        "biome": bkey,
        "district_wealth": 1.0,
        "seediness": 0.0,
        "industrial_density": 0.0,
        "is_interior": is_interior,
        "DirtGrime": 0.0,
        "SandblastWear": 0.0,
        "OilRustStreaks": 0.0,
        "WetPuddleSheen": 0.0,
        "FloorScuffDust": 0.0,
        "grime_tint": list(bcfg["grime_tint"]),
        "dust_tint": list(bcfg["dust_tint"]),
        "rust_tint": list(bcfg["rust_tint"]),
        "oil_tint": list(bcfg["oil_tint"]),
        "substrate_tint": list(bcfg["substrate_tint"]),
    }


def resolve_street_weathering(
    shot_id: str,
    mood: str,
    *,
    palette_name: str = "",
    weathering_mode: str = "weathered",
    profiles_doc: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Resolves the exact 5-vector weathering profile for a street shot (supports `clean`,
    `weathered`, or explicit 4-tier ladder `tier1_baseline`..`tier4_derelict`)."""
    doc = profiles_doc if profiles_doc is not None else load_profiles()
    biome = "arid" if mood == "desert_golden" else "temperate"
    if weathering_mode == "clean":
        return get_clean_profile(biome=biome, is_interior=False)
    if weathering_mode in WEATHERING_TIERS:
        return resolve_tier_weathering(weathering_mode, biome=biome, is_interior=False, profiles_doc=doc)

    preset_name = STREET_SHOT_PRESETS.get(shot_id)
    if not preset_name and palette_name:
        pal_ov = doc.get("palette_overrides", {}).get(palette_name)
        if pal_ov and "preset" in pal_ov:
            preset_name = pal_ov["preset"]
    if not preset_name:
        preset_name = "kharis_bazaar_poor" if biome == "arid" else "meridian_commercial_boulevard"
    return uwp.get_preset_weathering(preset_name, doc)


def resolve_interior_weathering(
    shot: dict[str, Any],
    shell: dict[str, Any],
    *,
    weathering_mode: str = "weathered",
    profiles_doc: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Continuously derives the exact 5-vector weathering profile for any procedural city interior room
    (supports `clean`, `weathered`, or explicit 4-tier ladder `tier1_baseline`..`tier4_derelict`)."""
    doc = profiles_doc if profiles_doc is not None else load_profiles()
    slug = str(shot.get("manifest_slug", ""))
    is_kharis = slug.startswith("mos_karran") or shell.get("planet_theme") == "arid_frontier"
    biome = "arid" if is_kharis else "temperate"
    if weathering_mode == "clean":
        return get_clean_profile(biome=biome, is_interior=True)
    if weathering_mode in WEATHERING_TIERS:
        return resolve_tier_weathering(weathering_mode, biome=biome, is_interior=True, profiles_doc=doc)

    wealth_tier = str(shot.get("wealth_tier", shell.get("wealth_tier", "mid_tier"))).lower()
    seediness_tier = str(shot.get("seediness_tier", shell.get("seediness_tier", "lived_in"))).lower()
    palette = str(shot.get("material_palette", shell.get("material_palette", ""))).lower()
    role = str(shot.get("room_role", "")).lower()

    # Map categorical tiers -> continuous [0..1] wealth/seediness/industrial inputs
    wealth_map = {
        "luxury": 0.94,
        "upscale": 0.78,
        "mid_tier": 0.54,
        "working_poor": 0.16,
        "poor": 0.16,
        "derelict": 0.10,
    }
    seedy_map = {
        "pristine": 0.04,
        "lived_in": 0.34,
        "gritty": 0.72,
        "underworld": 0.90,
    }
    w = wealth_map.get(wealth_tier, 0.52)
    s = seedy_map.get(seediness_tier, 0.35)
    ind = 0.08
    if any(tok in palette or tok in role for tok in ("industrial", "foundry", "chop", "workshop", "crib", "garage", "salvage", "foreman")):
        ind = 0.86
    elif any(tok in palette or tok in role for tok in ("shanty", "slum", "smuggler", "noodle", "tenement", "squat", "vault", "dive")):
        ind = 0.64
    elif any(tok in palette or tok in role for tok in ("bazaar", "cantina", "poor", "homestead")):
        ind = 0.34

    # Kharis poor/bazaar/slum rooms get genuinely worn & sandblasted even if manifest tagged mid_tier/upscale!
    if is_kharis:
        if any(tok in palette or tok in role for tok in ("slum_soot", "vault", "smuggler")):
            w = min(w, 0.12)
            s = max(s, 0.86)
            ind = max(ind, 0.56)
        elif any(tok in palette or tok in role for tok in ("adobe_poor", "rust_salvage", "bazaar", "cantina", "homestead", "salvage")):
            w = min(w, 0.22)
            s = max(s, 0.64)
            ind = max(ind, 0.36)
        else:
            w = min(w, 0.44)
            s = max(s, 0.40)

    return uwp.compute_weathering_profile(
        district_wealth=w,
        seediness=s,
        industrial_density=ind,
        biome=biome,
        is_interior=True,
        profiles_doc=doc,
    )


def resolve_facade_recipe(
    pid: str,
    palette_name: str,
    mood: str,
    *,
    profiles_doc: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Deterministically classifies ANY `mats=0` part ID + real site palette into a rich colored
    architectural PBR recipe (ZERO flat white clay!)."""
    doc = profiles_doc if profiles_doc is not None else load_profiles()
    pl = (pid or "").lower()
    pal_ov = doc.get("palette_overrides", {}).get(palette_name, {})

    # 1. Neon & Practical Light Fixtures (were previously mats=0 flat grey concrete!!)
    if any(tok in pl for tok in ("neon_blade", "flicker_noodle_sign", "holo_art_pedestal")):
        h = int(hashlib.md5(pid.encode("utf-8")).hexdigest()[:6], 16)
        neon_palette = [
            (0.14, 0.88, 1.00),  # Neo-noir cyan
            (1.00, 0.48, 0.12),  # Warm ramen amber
            (1.00, 0.18, 0.52),  # Alley magenta
            (0.24, 0.96, 0.64),  # Synth jade
        ]
        em = neon_palette[h % len(neon_palette)]
        if "noodle" in pl:
            em = (1.00, 0.46, 0.10)
        return {
            "kind": "neon_fixture",
            "base_rgb": (0.10, 0.11, 0.14),
            "trim_rgb": (0.18, 0.20, 0.24),
            "accent_rgb": em,
            "emission_rgb": em,
            "emission_strength": 15.0 if mood == "meridian_dusk" else 6.0,
            "metallic": 0.65,
            "roughness": 0.36,
        }

    if any(tok in pl for tok in ("cage_floodlight", "street_lantern", "lantern_post")):
        em = (1.00, 0.66, 0.24) if mood == "desert_golden" else (1.00, 0.72, 0.34)
        return {
            "kind": "lantern_fixture",
            "base_rgb": (0.14, 0.13, 0.12),
            "trim_rgb": (0.28, 0.22, 0.16),
            "accent_rgb": em,
            "emission_rgb": em,
            "emission_strength": 11.5 if mood == "meridian_dusk" else 8.0,
            "metallic": 0.72,
            "roughness": 0.44,
        }

    # 2. Botanical Foliage & Planters
    if any(tok in pl for tok in ("planter_tree", "palm_planter", "foliage", "olive")):
        return {
            "kind": "foliage",
            "base_rgb": (0.12, 0.24, 0.09),
            "trim_rgb": (0.22, 0.16, 0.10),
            "accent_rgb": (0.18, 0.32, 0.12),
            "metallic": 0.0,
            "roughness": 0.76,
        }

    # 3. Upscale Marble Fountains & Ceremonial Monuments
    if any(tok in pl for tok in ("marble_fountain", "banner_pylon", "accent_armchair")):
        return {
            "kind": "marble_civic",
            "base_rgb": (0.58, 0.54, 0.47),
            "trim_rgb": (0.68, 0.52, 0.24),
            "accent_rgb": (0.12, 0.42, 0.48),
            "metallic": 0.12,
            "roughness": 0.34,
        }

    # 4. Desert / Kharis Parts (`fs_*`, `sh2_*`, `sh3_*` or desert_golden mood)
    is_desert = mood == "desert_golden" or pl.startswith(("fs_", "sh2_", "sh3_"))
    if is_desert:
        if any(tok in pl for tok in ("awning", "canopy", "stall", "cloth", "tarp")):
            return {
                "kind": "desert_tarp",
                "base_rgb": (0.56, 0.26, 0.13),
                "trim_rgb": (0.68, 0.52, 0.34),
                "accent_rgb": (0.24, 0.22, 0.20),
                "metallic": 0.0,
                "roughness": 0.90,
            }
        if any(tok in pl for tok in ("corrugated", "pipe", "cistern", "tank", "fuel", "generator", "vaporator", "dish", "crate", "skid", "rib", "crane", "silo", "scrap", "workbench")):
            return {
                "kind": "desert_rust_metal",
                "base_rgb": (0.34, 0.21, 0.13),
                "trim_rgb": (0.22, 0.16, 0.12),
                "accent_rgb": (0.54, 0.32, 0.16),
                "metallic": 0.58,
                "roughness": 0.62,
            }
        if any(tok in pl for tok in ("plaza", "floor", "track", "boardwalk", "stair", "pad", "skirt", "blast_wall")):
            return {
                "kind": "desert_sandstone_floor",
                "base_rgb": (0.56, 0.41, 0.26),
                "trim_rgb": (0.42, 0.30, 0.18),
                "accent_rgb": (0.66, 0.52, 0.34),
                "metallic": 0.0,
                "roughness": 0.88,
            }
        base_rgb = tuple(pal_ov.get("facade_base_rgb", (0.64, 0.46, 0.29)))
        trim_rgb = tuple(pal_ov.get("facade_trim_rgb", (0.40, 0.27, 0.16)))
        return {
            "kind": "desert_adobe",
            "base_rgb": base_rgb,
            "trim_rgb": trim_rgb,
            "accent_rgb": tuple(pal_ov.get("facade_accent_rgb", (0.54, 0.24, 0.12))),
            "metallic": 0.0,
            "roughness": 0.88,
        }

    # 5. Urban Industrial Pipes, Machinery, Transit Rails & Street Clutter
    if any(tok in pl for tok in ("pipe", "manifold", "condenser", "fire_escape", "scrubber", "chimney", "festoon", "cable", "vent_grate", "roll_shutter", "magrail", "cradle", "mast", "solar_wing", "cistern")):
        return {
            "kind": "industrial_metal",
            "base_rgb": (0.16, 0.18, 0.21),
            "trim_rgb": (0.34, 0.19, 0.12),
            "accent_rgb": (0.62, 0.36, 0.12),
            "metallic": 0.74,
            "roughness": 0.46,
        }

    if any(tok in pl for tok in ("dumpster", "vending", "kiosk", "breaker", "generator", "noodle_bar", "cargo", "fuel_cart", "bollard", "canopy", "awning")):
        return {
            "kind": "painted_metal_prop",
            "base_rgb": (0.15, 0.25, 0.29),
            "trim_rgb": (0.36, 0.20, 0.12),
            "accent_rgb": (0.76, 0.38, 0.10),
            "metallic": 0.56,
            "roughness": 0.48,
        }

    # 6. Hero Urban Building Facades (`cdi_*`, `cdi2_*`, `urb_city_block_plinth_*`, `mc6_*`, `urb_pedestrian_skywalk_*`, etc.)
    base_rgb = tuple(pal_ov.get("facade_base_rgb", (0.28, 0.30, 0.34)))
    trim_rgb = tuple(pal_ov.get("facade_trim_rgb", (0.18, 0.20, 0.23)))
    accent_rgb = tuple(pal_ov.get("facade_accent_rgb", (0.58, 0.30, 0.12)))
    win_glow = tuple(pal_ov.get("window_glow_rgb", (1.0, 0.72, 0.34)))
    style = str(pal_ov.get("style", "midtown_concrete"))

    # Per-building deterministic color variation so adjacent tenements/towers never look monotonous!
    h = int(hashlib.md5(f"{pid}:{palette_name}".encode("utf-8")).hexdigest()[:6], 16)
    hue_shift = ((h % 100) / 100.0 - 0.5) * 0.14
    base_rgb = (
        max(0.08, min(0.72, base_rgb[0] * (1.0 + hue_shift))),
        max(0.08, min(0.70, base_rgb[1] * (1.0 + hue_shift * 0.6))),
        max(0.08, min(0.70, base_rgb[2] * (1.0 - hue_shift * 0.5))),
    )
    if "foundry" in pl or "garage" in pl or "armory" in pl:
        style = "industrial_steel"
        base_rgb = (0.22, 0.23, 0.26)
        trim_rgb = (0.36, 0.19, 0.12)
    elif "tenement" in pl or "diner" in pl:
        style = "underworld_tenement"
        base_rgb = (0.26, 0.25, 0.24)
        trim_rgb = (0.17, 0.21, 0.24)
    elif "plinth" in pl:
        style = "plinth_stone"
        base_rgb = (0.20, 0.21, 0.24)
        trim_rgb = (0.14, 0.15, 0.18)

    return {
        "kind": "hero_urban_facade",
        "style": style,
        "base_rgb": base_rgb,
        "trim_rgb": trim_rgb,
        "accent_rgb": accent_rgb,
        "window_glow_rgb": win_glow,
        "metallic": 0.42 if style in ("titanium_curtain", "industrial_steel") else 0.10,
        "roughness": 0.48 if style == "titanium_curtain" else 0.76,
    }


def format_weathering_badge(profile: dict[str, Any]) -> str:
    return (
        f"DG:{profile['DirtGrime']:.2f} "
        f"SB:{profile['SandblastWear']:.2f} "
        f"OR:{profile['OilRustStreaks']:.2f} "
        f"WP:{profile['WetPuddleSheen']:.2f} "
        f"FS:{profile['FloorScuffDust']:.2f}"
    )


# ===========================================================================
# 2. Cycles Shader Node Builders (Blender 4.x & 5.x Safe)
# ===========================================================================
def _add_ng_socket(ng, name: str, in_out: str, sock_type: str, default=None, min_val=None, max_val=None):
    sock = ng.interface.new_socket(name=name, in_out=in_out, socket_type=sock_type)
    if default is not None and hasattr(sock, "default_value"):
        sock.default_value = default
    if min_val is not None and hasattr(sock, "min_value"):
        sock.min_value = min_val
    if max_val is not None and hasattr(sock, "max_value"):
        sock.max_value = max_val
    return sock


def _make_mix_rgba(nt, x: int = 0, y: int = 0, blend_type: str = "MIX", clamp_factor: bool = True):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = blend_type
    m.clamp_factor = clamp_factor
    m.location = (x, y)
    return m


def _make_mix_float(nt, x: int = 0, y: int = 0, clamp_factor: bool = True):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "FLOAT"
    m.clamp_factor = clamp_factor
    m.location = (x, y)
    return m


def _make_math(nt, op: str, x: int = 0, y: int = 0, clamp: bool = False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    n.location = (x, y)
    return n


def _make_vmath(nt, op: str, x: int = 0, y: int = 0):
    n = nt.nodes.new("ShaderNodeVectorMath")
    n.operation = op
    n.location = (x, y)
    return n


def get_or_create_weathering_node_group(name: str = "SG_ProceduralWeathering"):
    """Builds the universal Cycles `SG_ProceduralWeathering` shader node group implementing
    all 5 UE 5.8 weathering vectors (`DirtGrime`, `SandblastWear`, `OilRustStreaks`,
    `WetPuddleSheen`, `FloorScuffDust`) with per-object random offset & world-space masks."""
    if bpy is None:
        raise RuntimeError("Cycles node builder requires Blender (`bpy`).")

    existing = bpy.data.node_groups.get(name)
    if existing is not None:
        return existing

    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")

    # Interface inputs
    _add_ng_socket(ng, "Base Color", "INPUT", "NodeSocketColor", (0.5, 0.5, 0.5, 1.0))
    _add_ng_socket(ng, "Roughness", "INPUT", "NodeSocketFloat", 0.65, 0.0, 1.0)
    _add_ng_socket(ng, "Metallic", "INPUT", "NodeSocketFloat", 0.0, 0.0, 1.0)
    _add_ng_socket(ng, "Normal", "INPUT", "NodeSocketVector")
    _add_ng_socket(ng, "DirtGrime", "INPUT", "NodeSocketFloat", 0.0, 0.0, 1.0)
    _add_ng_socket(ng, "SandblastWear", "INPUT", "NodeSocketFloat", 0.0, 0.0, 1.0)
    _add_ng_socket(ng, "OilRustStreaks", "INPUT", "NodeSocketFloat", 0.0, 0.0, 1.0)
    _add_ng_socket(ng, "WetPuddleSheen", "INPUT", "NodeSocketFloat", 0.0, 0.0, 1.0)
    _add_ng_socket(ng, "FloorScuffDust", "INPUT", "NodeSocketFloat", 0.0, 0.0, 1.0)
    _add_ng_socket(ng, "GroundZ", "INPUT", "NodeSocketFloat", 0.0)
    _add_ng_socket(ng, "GrimeColor", "INPUT", "NodeSocketColor", (0.042, 0.040, 0.038, 1.0))
    _add_ng_socket(ng, "DustColor", "INPUT", "NodeSocketColor", (0.66, 0.48, 0.30, 1.0))
    _add_ng_socket(ng, "RustColor", "INPUT", "NodeSocketColor", (0.16, 0.062, 0.025, 1.0))
    _add_ng_socket(ng, "SubstrateColor", "INPUT", "NodeSocketColor", (0.24, 0.15, 0.09, 1.0))

    # Interface outputs
    _add_ng_socket(ng, "Base Color", "OUTPUT", "NodeSocketColor")
    _add_ng_socket(ng, "Roughness", "OUTPUT", "NodeSocketFloat")
    _add_ng_socket(ng, "Metallic", "OUTPUT", "NodeSocketFloat")
    _add_ng_socket(ng, "Normal", "OUTPUT", "NodeSocketVector")
    _add_ng_socket(ng, "Coat Weight", "OUTPUT", "NodeSocketFloat")

    gin = ng.nodes.new("NodeGroupInput")
    gin.location = (-1600, 0)
    gout = ng.nodes.new("NodeGroupOutput")
    gout.location = (1600, 0)

    # World Position + Normal + Per-Object Random Offset (neighbors never share identical grime!)
    geom = ng.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1600, 420)
    oinfo = ng.nodes.new("ShaderNodeObjectInfo")
    oinfo.location = (-1600, 620)

    rand_vec = ng.nodes.new("ShaderNodeCombineXYZ")
    rand_vec.location = (-1380, 620)
    r_x = _make_math(ng, "MULTIPLY", -1500, 680)
    r_x.inputs[1].default_value = 17.3
    r_y = _make_math(ng, "MULTIPLY", -1500, 580)
    r_y.inputs[1].default_value = 9.7
    r_z = _make_math(ng, "MULTIPLY", -1500, 480)
    r_z.inputs[1].default_value = 4.1
    ng.links.new(oinfo.outputs["Random"], r_x.inputs[0])
    ng.links.new(oinfo.outputs["Random"], r_y.inputs[0])
    ng.links.new(oinfo.outputs["Random"], r_z.inputs[0])
    ng.links.new(r_x.outputs["Value"], rand_vec.inputs["X"])
    ng.links.new(r_y.outputs["Value"], rand_vec.inputs["Y"])
    ng.links.new(r_z.outputs["Value"], rand_vec.inputs["Z"])

    pos_seeded = _make_vmath(ng, "ADD", -1180, 460)
    ng.links.new(geom.outputs["Position"], pos_seeded.inputs[0])
    ng.links.new(rand_vec.outputs["Vector"], pos_seeded.inputs[1])

    sep_pos = ng.nodes.new("ShaderNodeSeparateXYZ")
    sep_pos.location = (-1360, 260)
    ng.links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    sep_nrm = ng.nodes.new("ShaderNodeSeparateXYZ")
    sep_nrm.location = (-1360, 100)
    ng.links.new(geom.outputs["Normal"], sep_nrm.inputs["Vector"])

    # Masks: ground_h = max(Pos.Z - GroundZ, 0), vert_wall = 1 - smooth(0.45..0.78, |N.Z|), top_face = smooth(0.74..0.90, N.Z)
    ground_h = _make_math(ng, "SUBTRACT", -1160, 260)
    ng.links.new(sep_pos.outputs["Z"], ground_h.inputs[0])
    ng.links.new(gin.outputs["GroundZ"], ground_h.inputs[1])
    ground_h_pos = _make_math(ng, "MAXIMUM", -1000, 260)
    ground_h_pos.inputs[1].default_value = 0.0
    ng.links.new(ground_h.outputs["Value"], ground_h_pos.inputs[0])

    abs_nz = _make_math(ng, "ABSOLUTE", -1160, 100)
    ng.links.new(sep_nrm.outputs["Z"], abs_nz.inputs[0])
    vert_wall = ng.nodes.new("ShaderNodeMapRange")
    vert_wall.clamp = True
    vert_wall.inputs["From Min"].default_value = 0.45
    vert_wall.inputs["From Max"].default_value = 0.78
    vert_wall.inputs["To Min"].default_value = 1.0
    vert_wall.inputs["To Max"].default_value = 0.0
    vert_wall.location = (-980, 100)
    ng.links.new(abs_nz.outputs["Value"], vert_wall.inputs["Value"])

    top_face = ng.nodes.new("ShaderNodeMapRange")
    top_face.clamp = True
    top_face.inputs["From Min"].default_value = 0.72
    top_face.inputs["From Max"].default_value = 0.90
    top_face.inputs["To Min"].default_value = 0.0
    top_face.inputs["To Max"].default_value = 1.0
    top_face.location = (-980, -80)
    ng.links.new(sep_nrm.outputs["Z"], top_face.inputs["Value"])

    # Procedural noise fields (zero texture maps!)
    n_drift = ng.nodes.new("ShaderNodeTexNoise")
    n_drift.inputs["Scale"].default_value = 0.62
    n_drift.inputs["Detail"].default_value = 9.0
    n_drift.inputs["Roughness"].default_value = 0.72
    n_drift.location = (-980, 520)
    ng.links.new(pos_seeded.outputs["Vector"], n_drift.inputs["Vector"])

    # Large-scale scorch/soot blotch noise for Tier 3/4 decay
    n_blotch = ng.nodes.new("ShaderNodeTexNoise")
    n_blotch.inputs["Scale"].default_value = 0.28
    n_blotch.inputs["Detail"].default_value = 7.0
    n_blotch.inputs["Roughness"].default_value = 0.68
    n_blotch.location = (-980, 380)
    ng.links.new(pos_seeded.outputs["Vector"], n_blotch.inputs["Vector"])

    # Vertical anisotropic streak coordinate (tight XY, stretched Z)
    streak_scale = _make_vmath(ng, "MULTIPLY", -1000, 740)
    streak_scale.inputs[1].default_value = (2.25, 2.25, 0.15)
    ng.links.new(pos_seeded.outputs["Vector"], streak_scale.inputs[0])
    n_streak = ng.nodes.new("ShaderNodeTexNoise")
    n_streak.inputs["Scale"].default_value = 1.0
    n_streak.inputs["Detail"].default_value = 9.0
    n_streak.inputs["Roughness"].default_value = 0.72
    n_streak.location = (-800, 740)
    ng.links.new(streak_scale.outputs["Vector"], n_streak.inputs["Vector"])

    # Sandblast & Peeling-Plaster multi-scale erosion noise (high contrast + deep relief!)
    n_erode = ng.nodes.new("ShaderNodeTexNoise")
    n_erode.inputs["Scale"].default_value = 1.45
    n_erode.inputs["Detail"].default_value = 12.0
    n_erode.inputs["Roughness"].default_value = 0.80
    n_erode.location = (-800, 340)
    ng.links.new(pos_seeded.outputs["Vector"], n_erode.inputs["Vector"])

    # Puddle low-frequency noise (horizontal XY pools)
    puddle_scale = _make_vmath(ng, "MULTIPLY", -1000, -280)
    puddle_scale.inputs[1].default_value = (0.24, 0.24, 0.05)
    ng.links.new(pos_seeded.outputs["Vector"], puddle_scale.inputs[0])
    n_puddle = ng.nodes.new("ShaderNodeTexNoise")
    n_puddle.inputs["Scale"].default_value = 1.0
    n_puddle.inputs["Detail"].default_value = 5.0
    n_puddle.inputs["Roughness"].default_value = 0.56
    n_puddle.location = (-800, -280)
    ng.links.new(puddle_scale.outputs["Vector"], n_puddle.inputs["Vector"])

    # 4-Tier Escalation Curves (Tier 1 ~0.18 gentle, Tier 2 ~0.46 worn, Tier 3 ~0.78 heavy, Tier 4 ~0.96 extreme!)
    heavy_dirt = ng.nodes.new("ShaderNodeMapRange")
    heavy_dirt.clamp = True
    heavy_dirt.inputs["From Min"].default_value = 0.42
    heavy_dirt.inputs["From Max"].default_value = 0.90
    heavy_dirt.inputs["To Min"].default_value = 0.0
    heavy_dirt.inputs["To Max"].default_value = 1.0
    heavy_dirt.location = (-1160, 880)
    ng.links.new(gin.outputs["DirtGrime"], heavy_dirt.inputs["Value"])

    heavy_sand = ng.nodes.new("ShaderNodeMapRange")
    heavy_sand.clamp = True
    heavy_sand.inputs["From Min"].default_value = 0.42
    heavy_sand.inputs["From Max"].default_value = 0.92
    heavy_sand.inputs["To Min"].default_value = 0.0
    heavy_sand.inputs["To Max"].default_value = 1.0
    heavy_sand.location = (-1160, 740)
    ng.links.new(gin.outputs["SandblastWear"], heavy_sand.inputs["Value"])

    # Downward-facing ceiling mask (N.Z < -0.65) for Tier 3/4 soot-blackened ceilings & eaves!
    ceil_face = ng.nodes.new("ShaderNodeMapRange")
    ceil_face.clamp = True
    ceil_face.inputs["From Min"].default_value = -0.55
    ceil_face.inputs["From Max"].default_value = -0.88
    ceil_face.inputs["To Min"].default_value = 0.0
    ceil_face.inputs["To Max"].default_value = 1.0
    ceil_face.location = (-980, -200)
    ng.links.new(sep_nrm.outputs["Z"], ceil_face.inputs["Value"])

    # ---- LAYER 1: Ground-contact splash (scales 1.15m -> 2.35m!) + Upper Eave/Ceiling Soot + Scorch Blotches ----
    splash_max_h = _make_mix_float(ng, -960, 220)
    ng.links.new(heavy_dirt.outputs["Result"], splash_max_h.inputs["Factor"])
    splash_max_h.inputs["A"].default_value = 1.15
    splash_max_h.inputs["B"].default_value = 2.35

    splash_h = ng.nodes.new("ShaderNodeMapRange")
    splash_h.clamp = True
    splash_h.inputs["From Min"].default_value = 0.04
    splash_h.inputs["To Min"].default_value = 1.0
    splash_h.inputs["To Max"].default_value = 0.0
    splash_h.location = (-740, 220)
    ng.links.new(splash_max_h.outputs["Result"], splash_h.inputs["From Max"])
    # Perturb height by driftNoise * 0.62 for organic wavy splash climb
    h_jitter = _make_math(ng, "MULTIPLY_ADD", -860, 240)
    h_jitter.inputs[1].default_value = 0.62
    ng.links.new(n_drift.outputs["Fac"], h_jitter.inputs[0])
    ng.links.new(ground_h_pos.outputs["Value"], h_jitter.inputs[2])
    ng.links.new(h_jitter.outputs["Value"], splash_h.inputs["Value"])

    splash_w = _make_math(ng, "MULTIPLY", -540, 200, clamp=True)
    ng.links.new(splash_h.outputs["Result"], splash_w.inputs[0])
    ng.links.new(vert_wall.outputs["Result"], splash_w.inputs[1])

    # Upper eave & ceiling corner soot (Z >= 2.15m) kicks in at Tier 3/4!
    eave_h = ng.nodes.new("ShaderNodeMapRange")
    eave_h.clamp = True
    eave_h.inputs["From Min"].default_value = 2.15
    eave_h.inputs["From Max"].default_value = 3.10
    eave_h.inputs["To Min"].default_value = 0.0
    eave_h.inputs["To Max"].default_value = 0.95
    eave_h.location = (-740, 80)
    ng.links.new(h_jitter.outputs["Value"], eave_h.inputs["Value"])

    eave_surf = _make_math(ng, "MAXIMUM", -540, 80, clamp=True)
    ng.links.new(vert_wall.outputs["Result"], eave_surf.inputs[0])
    ng.links.new(ceil_face.outputs["Result"], eave_surf.inputs[1])

    eave_m1 = _make_math(ng, "MULTIPLY", -420, 80, clamp=True)
    ng.links.new(eave_h.outputs["Result"], eave_m1.inputs[0])
    ng.links.new(eave_surf.outputs["Value"], eave_m1.inputs[1])

    eave_soot = _make_math(ng, "MULTIPLY", -300, 80, clamp=True)
    ng.links.new(eave_m1.outputs["Value"], eave_soot.inputs[0])
    ng.links.new(heavy_dirt.outputs["Result"], eave_soot.inputs[1])

    # Tightened ambient grime + Tier 3/4 dark soot/scorch blotches across open walls, props & rugs!
    amb_grime = ng.nodes.new("ShaderNodeMapRange")
    amb_grime.clamp = True
    amb_grime.inputs["From Min"].default_value = 0.34
    amb_grime.inputs["From Max"].default_value = 0.62
    amb_grime.inputs["To Min"].default_value = 0.0
    amb_grime.inputs["To Max"].default_value = 0.88
    amb_grime.location = (-540, 420)
    ng.links.new(n_drift.outputs["Fac"], amb_grime.inputs["Value"])

    blotch_ramp = ng.nodes.new("ShaderNodeMapRange")
    blotch_ramp.clamp = True
    blotch_ramp.inputs["From Min"].default_value = 0.42
    blotch_ramp.inputs["From Max"].default_value = 0.60
    blotch_ramp.inputs["To Min"].default_value = 0.0
    blotch_ramp.inputs["To Max"].default_value = 0.92
    blotch_ramp.location = (-540, 320)
    ng.links.new(n_blotch.outputs["Fac"], blotch_ramp.inputs["Value"])

    blotch_heavy = _make_math(ng, "MULTIPLY", -360, 420, clamp=True)
    ng.links.new(blotch_ramp.outputs["Result"], blotch_heavy.inputs[0])
    ng.links.new(heavy_dirt.outputs["Result"], blotch_heavy.inputs[1])

    dirt_s1 = _make_math(ng, "ADD", -360, 260, clamp=True)
    ng.links.new(splash_w.outputs["Value"], dirt_s1.inputs[0])
    ng.links.new(amb_grime.outputs["Result"], dirt_s1.inputs[1])

    dirt_s2 = _make_math(ng, "ADD", -260, 260, clamp=True)
    ng.links.new(dirt_s1.outputs["Value"], dirt_s2.inputs[0])
    ng.links.new(blotch_heavy.outputs["Value"], dirt_s2.inputs[1])

    dirt_s3 = _make_math(ng, "ADD", -200, 180, clamp=True)
    ng.links.new(dirt_s2.outputs["Value"], dirt_s3.inputs[0])
    ng.links.new(eave_soot.outputs["Value"], dirt_s3.inputs[1])

    dirt_mask = _make_math(ng, "MULTIPLY", -100, 320, clamp=True)
    ng.links.new(dirt_s3.outputs["Value"], dirt_mask.inputs[0])
    ng.links.new(gin.outputs["DirtGrime"], dirt_mask.inputs[1])

    col_1 = _make_mix_rgba(ng, 60, 320)
    ng.links.new(dirt_mask.outputs["Value"], col_1.inputs["Factor"])
    ng.links.new(gin.outputs["Base Color"], col_1.inputs["A"])
    ng.links.new(gin.outputs["GrimeColor"], col_1.inputs["B"])

    rgh_1 = _make_mix_float(ng, 60, 120)
    ng.links.new(dirt_mask.outputs["Value"], rgh_1.inputs["Factor"])
    ng.links.new(gin.outputs["Roughness"], rgh_1.inputs["A"])
    rgh_1.inputs["B"].default_value = 0.96

    # ---- LAYER 2: Bold High-Contrast Vertical Oil / Rain / Rust Runoff Streaks ----
    streak_ramp = ng.nodes.new("ShaderNodeMapRange")
    streak_ramp.clamp = True
    streak_ramp.inputs["From Min"].default_value = 0.36
    streak_ramp.inputs["From Max"].default_value = 0.60
    streak_ramp.inputs["To Min"].default_value = 0.0
    streak_ramp.inputs["To Max"].default_value = 0.96
    streak_ramp.location = (-540, 740)
    ng.links.new(n_streak.outputs["Fac"], streak_ramp.inputs["Value"])

    streak_vert = _make_math(ng, "MULTIPLY", -340, 720, clamp=True)
    ng.links.new(streak_ramp.outputs["Result"], streak_vert.inputs[0])
    ng.links.new(vert_wall.outputs["Result"], streak_vert.inputs[1])

    streak_mask = _make_math(ng, "MULTIPLY", -160, 720, clamp=True)
    ng.links.new(streak_vert.outputs["Value"], streak_mask.inputs[0])
    ng.links.new(gin.outputs["OilRustStreaks"], streak_mask.inputs[1])

    # Blend oil soot (non-metal) vs rust oxide (metal/warm industrial streak)
    rust_fac = _make_math(ng, "MULTIPLY_ADD", -320, 580, clamp=True)
    rust_fac.inputs[1].default_value = 0.72
    rust_fac.inputs[2].default_value = 0.24
    ng.links.new(gin.outputs["Metallic"], rust_fac.inputs[0])

    drip_col = _make_mix_rgba(ng, -160, 560)
    ng.links.new(rust_fac.outputs["Value"], drip_col.inputs["Factor"])
    drip_col.inputs["A"].default_value = (0.015, 0.017, 0.021, 1.0)
    ng.links.new(gin.outputs["RustColor"], drip_col.inputs["B"])

    col_2 = _make_mix_rgba(ng, 280, 420)
    ng.links.new(streak_mask.outputs["Value"], col_2.inputs["Factor"])
    ng.links.new(col_1.outputs["Result"], col_2.inputs["A"])
    ng.links.new(drip_col.outputs["Result"], col_2.inputs["B"])

    rgh_2 = _make_mix_float(ng, 280, 180)
    ng.links.new(streak_mask.outputs["Value"], rgh_2.inputs["Factor"])
    ng.links.new(rgh_1.outputs["Result"], rgh_2.inputs["A"])
    rgh_2.inputs["B"].default_value = 0.84

    # ---- LAYER 3: Sharp Peeling/Blistered Paint & Sandblasted Plaster Reveal + Blown Sand Drift Base ----
    sb_ramp = ng.nodes.new("ShaderNodeMapRange")
    sb_ramp.clamp = True
    sb_ramp.inputs["From Min"].default_value = 0.36
    sb_ramp.inputs["From Max"].default_value = 0.58
    sb_ramp.inputs["To Min"].default_value = 0.0
    sb_ramp.inputs["To Max"].default_value = 0.96
    sb_ramp.location = (-540, 560)
    ng.links.new(n_erode.outputs["Fac"], sb_ramp.inputs["Value"])

    # High-contrast sharp-edged peeling blister mask for Tier 3/4!
    peel_ramp = ng.nodes.new("ShaderNodeMapRange")
    peel_ramp.clamp = True
    peel_ramp.inputs["From Min"].default_value = 0.45
    peel_ramp.inputs["From Max"].default_value = 0.53
    peel_ramp.inputs["To Min"].default_value = 0.0
    peel_ramp.inputs["To Max"].default_value = 0.96
    peel_ramp.location = (-540, 480)
    ng.links.new(n_erode.outputs["Fac"], peel_ramp.inputs["Value"])

    peel_driver = _make_math(ng, "MAXIMUM", -360, 520, clamp=True)
    ng.links.new(heavy_sand.outputs["Result"], peel_driver.inputs[0])
    ng.links.new(heavy_dirt.outputs["Result"], peel_driver.inputs[1])

    peel_mask = _make_math(ng, "MULTIPLY", -240, 520, clamp=True)
    ng.links.new(peel_ramp.outputs["Result"], peel_mask.inputs[0])
    ng.links.new(peel_driver.outputs["Value"], peel_mask.inputs[1])

    sb_raw = _make_math(ng, "MULTIPLY", -240, 440, clamp=True)
    ng.links.new(sb_ramp.outputs["Result"], sb_raw.inputs[0])
    ng.links.new(gin.outputs["SandblastWear"], sb_raw.inputs[1])

    sb_mask = _make_math(ng, "MAXIMUM", -100, 480, clamp=True)
    ng.links.new(sb_raw.outputs["Value"], sb_mask.inputs[0])
    ng.links.new(peel_mask.outputs["Value"], sb_mask.inputs[1])

    col_3a = _make_mix_rgba(ng, 520, 420)
    ng.links.new(sb_mask.outputs["Value"], col_3a.inputs["Factor"])
    ng.links.new(col_2.outputs["Result"], col_3a.inputs["A"])
    ng.links.new(gin.outputs["SubstrateColor"], col_3a.inputs["B"])

    # Blown sand/dust drift at wall base (Z = 0..1.85 m) when SandblastWear > 0
    sand_base_mask = _make_math(ng, "MULTIPLY", 280, 620, clamp=True)
    ng.links.new(splash_w.outputs["Value"], sand_base_mask.inputs[0])
    ng.links.new(gin.outputs["SandblastWear"], sand_base_mask.inputs[1])

    col_3b = _make_mix_rgba(ng, 740, 420)
    ng.links.new(sand_base_mask.outputs["Value"], col_3b.inputs["Factor"])
    ng.links.new(col_3a.outputs["Result"], col_3b.inputs["A"])
    ng.links.new(gin.outputs["DustColor"], col_3b.inputs["B"])

    sb_or_base = _make_math(ng, "MAXIMUM", 520, 180, clamp=True)
    ng.links.new(sb_mask.outputs["Value"], sb_or_base.inputs[0])
    ng.links.new(sand_base_mask.outputs["Value"], sb_or_base.inputs[1])

    rgh_3 = _make_mix_float(ng, 740, 180)
    ng.links.new(sb_or_base.outputs["Value"], rgh_3.inputs["Factor"])
    ng.links.new(rgh_2.outputs["Result"], rgh_3.inputs["A"])
    rgh_3.inputs["B"].default_value = 0.97

    # ---- LAYER 4: Heavy Floor Scuff, Tracked Grime & Corner Dust (100% Pure Shader-Level!) ----
    scuff_ramp = ng.nodes.new("ShaderNodeMapRange")
    scuff_ramp.clamp = True
    scuff_ramp.inputs["From Min"].default_value = 0.30
    scuff_ramp.inputs["From Max"].default_value = 0.62
    scuff_ramp.inputs["To Min"].default_value = 0.0
    scuff_ramp.inputs["To Max"].default_value = 0.92
    scuff_ramp.location = (-540, -60)
    ng.links.new(n_drift.outputs["Fac"], scuff_ramp.inputs["Value"])

    scuff_top = _make_math(ng, "MULTIPLY", -340, -60, clamp=True)
    ng.links.new(scuff_ramp.outputs["Result"], scuff_top.inputs[0])
    ng.links.new(top_face.outputs["Result"], scuff_top.inputs[1])

    scuff_mask = _make_math(ng, "MULTIPLY", -140, -60, clamp=True)
    ng.links.new(scuff_top.outputs["Value"], scuff_mask.inputs[0])
    ng.links.new(gin.outputs["FloorScuffDust"], scuff_mask.inputs[1])

    scuff_col = _make_mix_rgba(ng, 520, -60)
    ng.links.new(gin.outputs["SandblastWear"], scuff_col.inputs["Factor"])
    ng.links.new(gin.outputs["GrimeColor"], scuff_col.inputs["A"])
    ng.links.new(gin.outputs["DustColor"], scuff_col.inputs["B"])

    col_4 = _make_mix_rgba(ng, 960, 360)
    ng.links.new(scuff_mask.outputs["Value"], col_4.inputs["Factor"])
    ng.links.new(col_3b.outputs["Result"], col_4.inputs["A"])
    ng.links.new(scuff_col.outputs["Result"], col_4.inputs["B"])

    rgh_4 = _make_mix_float(ng, 960, 140)
    ng.links.new(scuff_mask.outputs["Value"], rgh_4.inputs["Factor"])
    ng.links.new(rgh_3.outputs["Result"], rgh_4.inputs["A"])
    rgh_4.inputs["B"].default_value = 0.95

    # ---- LAYER 5: Pure Shader-Level Rain Puddles (Flat Mirror Water Normal + Dark Porous Damp Halo, ZERO Raised Geometry!) ----
    # Wider porous damp concrete/asphalt rim surrounding each puddle
    halo_ramp = ng.nodes.new("ShaderNodeMapRange")
    halo_ramp.clamp = True
    halo_ramp.inputs["From Min"].default_value = 0.34
    halo_ramp.inputs["From Max"].default_value = 0.54
    halo_ramp.inputs["To Min"].default_value = 0.0
    halo_ramp.inputs["To Max"].default_value = 1.0
    halo_ramp.location = (-540, -190)
    ng.links.new(n_puddle.outputs["Fac"], halo_ramp.inputs["Value"])

    halo_top = _make_math(ng, "MULTIPLY", -340, -190, clamp=True)
    ng.links.new(halo_ramp.outputs["Result"], halo_top.inputs[0])
    ng.links.new(top_face.outputs["Result"], halo_top.inputs[1])

    halo_mask = _make_math(ng, "MULTIPLY", -140, -190, clamp=True)
    ng.links.new(halo_top.outputs["Value"], halo_mask.inputs[0])
    ng.links.new(gin.outputs["WetPuddleSheen"], halo_mask.inputs[1])

    # Crisp organic standing-water puddle pool core inside the damp halo
    puddle_ramp = ng.nodes.new("ShaderNodeMapRange")
    puddle_ramp.clamp = True
    puddle_ramp.inputs["From Min"].default_value = 0.50
    puddle_ramp.inputs["From Max"].default_value = 0.58
    puddle_ramp.inputs["To Min"].default_value = 0.0
    puddle_ramp.inputs["To Max"].default_value = 1.0
    puddle_ramp.location = (-540, -320)
    ng.links.new(n_puddle.outputs["Fac"], puddle_ramp.inputs["Value"])

    puddle_top = _make_math(ng, "MULTIPLY", -340, -320, clamp=True)
    ng.links.new(puddle_ramp.outputs["Result"], puddle_top.inputs[0])
    ng.links.new(top_face.outputs["Result"], puddle_top.inputs[1])

    puddle_mask = _make_math(ng, "MULTIPLY", -140, -320, clamp=True)
    ng.links.new(puddle_top.outputs["Value"], puddle_mask.inputs[0])
    ng.links.new(gin.outputs["WetPuddleSheen"], puddle_mask.inputs[1])

    # Darken porous wet asphalt/stone in damp halo, then deeper water absorption in puddle core
    halo_dark = _make_mix_rgba(ng, 1080, 360, blend_type="MULTIPLY")
    ng.links.new(halo_mask.outputs["Value"], halo_dark.inputs["Factor"])
    ng.links.new(col_4.outputs["Result"], halo_dark.inputs["A"])
    halo_dark.inputs["B"].default_value = (0.50, 0.52, 0.56, 1.0)

    wet_dark = _make_mix_rgba(ng, 1240, 340, blend_type="MULTIPLY")
    ng.links.new(puddle_mask.outputs["Value"], wet_dark.inputs["Factor"])
    ng.links.new(halo_dark.outputs["Result"], wet_dark.inputs["A"])
    wet_dark.inputs["B"].default_value = (0.48, 0.50, 0.56, 1.0)

    # Damp asphalt drops roughness slightly; standing water puddle core becomes mirror-smooth (0.018)
    rgh_halo = _make_mix_float(ng, 1080, 140)
    ng.links.new(halo_mask.outputs["Value"], rgh_halo.inputs["Factor"])
    ng.links.new(rgh_4.outputs["Result"], rgh_halo.inputs["A"])
    rgh_halo.inputs["B"].default_value = 0.34

    rgh_5 = _make_mix_float(ng, 1240, 120)
    ng.links.new(puddle_mask.outputs["Value"], rgh_5.inputs["Factor"])
    ng.links.new(rgh_halo.outputs["Result"], rgh_5.inputs["A"])
    rgh_5.inputs["B"].default_value = 0.018

    # Damp metallic suppression under grime/sandblast/streaks
    cov_sum = _make_math(ng, "ADD", 960, -80, clamp=True)
    ng.links.new(dirt_mask.outputs["Value"], cov_sum.inputs[0])
    ng.links.new(sb_mask.outputs["Value"], cov_sum.inputs[1])
    cov_all = _make_math(ng, "ADD", 1120, -80, clamp=True)
    ng.links.new(cov_sum.outputs["Value"], cov_all.inputs[0])
    ng.links.new(streak_mask.outputs["Value"], cov_all.inputs[1])
    met_out = _make_mix_float(ng, 1320, -80)
    ng.links.new(cov_all.outputs["Value"], met_out.inputs["Factor"])
    ng.links.new(gin.outputs["Metallic"], met_out.inputs["A"])
    met_out.inputs["B"].default_value = 0.04

    # Strong pitted & peeling plaster/rust bump relief (scales up to 0.85 at Tier 4!),
    # still flattened to pure mirror water normal inside standing puddles!
    w_bump_str = _make_math(ng, "MULTIPLY", 960, -280, clamp=True)
    ng.links.new(sb_mask.outputs["Value"], w_bump_str.inputs[0])
    w_bump_str.inputs[1].default_value = 0.85
    w_bump = ng.nodes.new("ShaderNodeBump")
    w_bump.inputs["Distance"].default_value = 0.042
    w_bump.location = (1140, -280)
    ng.links.new(w_bump_str.outputs["Value"], w_bump.inputs["Strength"])
    ng.links.new(n_erode.outputs["Fac"], w_bump.inputs["Height"])
    ng.links.new(gin.outputs["Normal"], w_bump.inputs["Normal"])

    # Flatten normal to pure vertical geometric surface normal inside standing water puddles
    nrm_flat = ng.nodes.new("ShaderNodeMix")
    nrm_flat.data_type = "VECTOR"
    nrm_flat.clamp_factor = True
    nrm_flat.location = (1320, -340)
    ng.links.new(puddle_mask.outputs["Value"], nrm_flat.inputs["Factor"])
    ng.links.new(w_bump.outputs["Normal"], nrm_flat.inputs["A"])
    ng.links.new(geom.outputs["Normal"], nrm_flat.inputs["B"])

    coat_out = _make_math(ng, "MULTIPLY", 1320, -200, clamp=True)
    ng.links.new(puddle_mask.outputs["Value"], coat_out.inputs[0])
    coat_out.inputs[1].default_value = 1.0

    ng.links.new(wet_dark.outputs["Result"], gout.inputs["Base Color"])
    ng.links.new(rgh_5.outputs["Result"], gout.inputs["Roughness"])
    ng.links.new(met_out.outputs["Result"], gout.inputs["Metallic"])
    ng.links.new(nrm_flat.outputs["Result"], gout.inputs["Normal"])
    ng.links.new(coat_out.outputs["Value"], gout.inputs["Coat Weight"])
    return ng


def _is_emissive_or_glass_material(mat) -> bool:
    """Returns True for pure emissive neon/screens/lamps or transparent glass/water that shouldn't be muddied."""
    if not mat or not mat.use_nodes or not mat.node_tree:
        return True
    mname = mat.name.lower()
    skip_tokens = (
        "neon", "emissive", "_emi_", "emi_", "glow", "holo", "screen", "beacon",
        "marquee", "display", "led", "bulb", "lantern", "lamp", "glass", "glaze",
        "pane", "window", "water", "skylight", "fluor", "sodium", "pend", "st_mon",
    )
    if any(tok in mname for tok in skip_tokens):
        return True
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return True
    em_str = bsdf.inputs.get("Emission Strength")
    if em_str and not em_str.is_linked and float(em_str.default_value) > 0.25:
        return True
    alpha = bsdf.inputs.get("Alpha")
    if alpha and not alpha.is_linked and float(alpha.default_value) < 0.85:
        return True
    trans = bsdf.inputs.get("Transmission Weight") or bsdf.inputs.get("Transmission")
    if trans and not trans.is_linked and float(trans.default_value) > 0.25:
        return True
    return False


def splice_weathering_onto_material(
    mat,
    profile: dict[str, Any],
    *,
    ground_z: float = 0.0,
    is_floor: bool = False,
    intensity_scale: float = 1.0,
) -> bool:
    """Splices `SG_ProceduralWeathering` cleanly onto any Principled BSDF material without clobbering
    existing procedural or image textures! Idempotent: updates existing weathering node in-place."""
    if bpy is None or mat is None or not mat.use_nodes or not mat.node_tree:
        return False
    if _is_emissive_or_glass_material(mat):
        return False

    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return False

    # Reuse existing weathering node if already spliced
    w_node = next((n for n in nt.nodes if n.type == "GROUP" and n.node_tree and n.node_tree.name == "SG_ProceduralWeathering"), None)
    if w_node is None:
        ng = get_or_create_weathering_node_group()
        w_node = nt.nodes.new("ShaderNodeGroup")
        w_node.node_tree = ng
        w_node.name = "SG_ProceduralWeathering"
        w_node.location = (bsdf.location.x - 280, bsdf.location.y)

        # Forward existing Base Color / Roughness / Metallic / Normal links or defaults into w_node
        for sock_name in ("Base Color", "Roughness", "Metallic", "Normal"):
            inp = bsdf.inputs.get(sock_name)
            w_inp = w_node.inputs.get(sock_name)
            if inp is None or w_inp is None:
                continue
            if inp.is_linked:
                src_sock = inp.links[0].from_socket
                nt.links.remove(inp.links[0])
                nt.links.new(src_sock, w_inp)
            elif hasattr(w_inp, "default_value") and hasattr(inp, "default_value"):
                try:
                    w_inp.default_value = inp.default_value
                except Exception:
                    pass
            nt.links.new(w_node.outputs[sock_name], inp)

        coat_inp = bsdf.inputs.get("Coat Weight")
        if coat_inp is not None and not coat_inp.is_linked and float(coat_inp.default_value) < 0.05:
            nt.links.new(w_node.outputs["Coat Weight"], coat_inp)

    s = max(0.0, float(intensity_scale))
    w_node.inputs["DirtGrime"].default_value = min(1.0, float(profile["DirtGrime"]) * s)
    w_node.inputs["SandblastWear"].default_value = min(1.0, float(profile["SandblastWear"]) * s)
    w_node.inputs["OilRustStreaks"].default_value = min(1.0, float(profile["OilRustStreaks"]) * s)
    w_node.inputs["WetPuddleSheen"].default_value = min(1.0, float(profile["WetPuddleSheen"]) * (1.15 if is_floor else 0.70) * s)
    w_node.inputs["FloorScuffDust"].default_value = min(1.0, float(profile["FloorScuffDust"]) * (1.15 if is_floor else 0.90) * s)
    w_node.inputs["GroundZ"].default_value = float(ground_z)
    w_node.inputs["GrimeColor"].default_value = (*profile["grime_tint"], 1.0)
    w_node.inputs["DustColor"].default_value = (*profile["dust_tint"], 1.0)
    w_node.inputs["RustColor"].default_value = (*profile["rust_tint"], 1.0)
    w_node.inputs["SubstrateColor"].default_value = (*profile["substrate_tint"], 1.0)
    return True


def build_architectural_fallback_material(
    pid: str,
    palette_name: str,
    mood: str,
    profile: dict[str, Any],
    *,
    ground_z: float = 0.0,
):
    """Builds a rich, palette-accurate Cycles architectural PBR shader for `mats=0` GLBs:
      - Hero urban buildings get colored masonry/concrete/slate/titanium paneling, horizontal floor-slab
        trim ledges, brick/panel mortar joints, recessed dark window bands with warm/cool lit glow!
      - Neon blade signs & cage floodlights get real emissive neon/lantern shaders!
      - Desert adobe gets rich warm ochre/terracotta plaster with sun-baked brick variation!
      - Pipes/machinery get oiled gunmetal & oxidized industrial iron!
    """
    if bpy is None:
        raise RuntimeError("Requires Blender (`bpy`).")

    rec = resolve_facade_recipe(pid, palette_name, mood)
    kind = rec["kind"]
    style = rec.get("style", kind)
    key = hashlib.md5(f"{kind}:{style}:{palette_name}:{mood}:{pid if kind in ('hero_urban_facade', 'neon_fixture') else ''}".encode("utf-8")).hexdigest()[:10]
    mat_name = f"SGArch_{kind}_{key}"
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        splice_weathering_onto_material(existing, profile, ground_z=ground_z)
        return existing

    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)
    out.location = (740, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    base_rgb = rec["base_rgb"]
    trim_rgb = rec["trim_rgb"]
    bsdf.inputs["Metallic"].default_value = float(rec.get("metallic", 0.0))
    bsdf.inputs["Roughness"].default_value = float(rec.get("roughness", 0.78))

    # Neon & Lantern Fixtures: dark housing with crisp glowing emission!
    if kind in ("neon_fixture", "lantern_fixture"):
        em_rgb = rec["emission_rgb"]
        em_str = float(rec["emission_strength"])
        bsdf.inputs["Base Color"].default_value = (*em_rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.20
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*em_rgb, 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = em_str
        return mat

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1000, 120)
    sep_pos = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_pos.location = (-800, 260)
    nt.links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])
    sep_nrm = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_nrm.location = (-800, 60)
    nt.links.new(geom.outputs["Normal"], sep_nrm.inputs["Vector"])

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.55 if kind == "hero_urban_facade" else 1.4
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.68
    n_macro.location = (-600, 320)
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    # Panel / Masonry Brick Pattern (gives architectural seams & micro-variation, ZERO flat clay!)
    brk = nt.nodes.new("ShaderNodeTexBrick")
    brk.location = (-600, 60)
    if kind == "hero_urban_facade":
        brk.inputs["Scale"].default_value = 0.42 if style != "weathered_brick" else 1.85
        brk.inputs["Brick Width"].default_value = 2.4 if style != "weathered_brick" else 0.45
        brk.inputs["Row Height"].default_value = 1.2 if style != "weathered_brick" else 0.18
        brk.inputs["Mortar Size"].default_value = 0.025
        brk.inputs["Mortar Smooth"].default_value = 0.15
    elif kind == "desert_adobe":
        brk.inputs["Scale"].default_value = 0.75
        brk.inputs["Brick Width"].default_value = 1.4
        brk.inputs["Row Height"].default_value = 0.65
        brk.inputs["Mortar Size"].default_value = 0.018
        brk.inputs["Mortar Smooth"].default_value = 0.45
    else:
        brk.inputs["Scale"].default_value = 1.2
        brk.inputs["Brick Width"].default_value = 1.2
        brk.inputs["Row Height"].default_value = 0.6
        brk.inputs["Mortar Size"].default_value = 0.02
    brk.inputs["Color1"].default_value = (*base_rgb, 1.0)
    brk.inputs["Color2"].default_value = (
        max(0.02, base_rgb[0] * 0.84),
        max(0.02, base_rgb[1] * 0.84),
        max(0.02, base_rgb[2] * 0.84),
        1.0,
    )
    brk.inputs["Mortar"].default_value = (*trim_rgb, 1.0)
    # Triplanar-like XY+Z projection for Brick node
    xy_sum = _make_math(nt, "ADD", -680, 160)
    nt.links.new(sep_pos.outputs["X"], xy_sum.inputs[0])
    nt.links.new(sep_pos.outputs["Y"], xy_sum.inputs[1])
    comb_uv = nt.nodes.new("ShaderNodeCombineXYZ")
    comb_uv.location = (-680, 60)
    nt.links.new(xy_sum.outputs["Value"], comb_uv.inputs["X"])
    nt.links.new(sep_pos.outputs["Z"], comb_uv.inputs["Y"])
    nt.links.new(comb_uv.outputs["Vector"], brk.inputs["Vector"])

    # Mix panel brick with macro variation
    mix_wall = _make_mix_rgba(nt, -260, 180)
    mix_wall.inputs["Factor"].default_value = 0.32
    nt.links.new(brk.outputs["Color"], mix_wall.inputs["A"])
    mix_var = _make_mix_rgba(nt, -420, 320)
    nt.links.new(n_macro.outputs["Fac"], mix_var.inputs["Factor"])
    mix_var.inputs["A"].default_value = (*trim_rgb, 1.0)
    mix_var.inputs["B"].default_value = (
        min(0.95, base_rgb[0] * 1.16),
        min(0.95, base_rgb[1] * 1.16),
        min(0.95, base_rgb[2] * 1.16),
        1.0,
    )
    nt.links.new(mix_var.outputs["Result"], mix_wall.inputs["B"])

    final_col_sock = mix_wall.outputs["Result"]
    final_rgh_sock = None

    # Hero Urban Facades: add horizontal floor-slab trim ledges + recessed dark window bands on upper vertical walls!
    if kind == "hero_urban_facade" and style != "plinth_stone":
        # Vertical wall mask (exclude roofs/floors) & above ground floor (Z > 2.2 m)
        abs_nz = _make_math(nt, "ABSOLUTE", -600, -140)
        nt.links.new(sep_nrm.outputs["Z"], abs_nz.inputs[0])
        is_vert = nt.nodes.new("ShaderNodeMapRange")
        is_vert.clamp = True
        is_vert.inputs["From Min"].default_value = 0.35
        is_vert.inputs["From Max"].default_value = 0.65
        is_vert.inputs["To Min"].default_value = 1.0
        is_vert.inputs["To Max"].default_value = 0.0
        is_vert.location = (-440, -140)
        nt.links.new(abs_nz.outputs["Value"], is_vert.inputs["Value"])

        above_gnd = nt.nodes.new("ShaderNodeMapRange")
        above_gnd.clamp = True
        above_gnd.inputs["From Min"].default_value = 2.0
        above_gnd.inputs["From Max"].default_value = 2.5
        above_gnd.inputs["To Min"].default_value = 0.0
        above_gnd.inputs["To Max"].default_value = 1.0
        above_gnd.location = (-440, -320)
        nt.links.new(sep_pos.outputs["Z"], above_gnd.inputs["Value"])

        # Window rhythm grid: 3.6 m floor height, 2.8 m horizontal bay
        win_z_mod = _make_math(nt, "MODULO", -600, -480)
        win_z_mod.inputs[1].default_value = 3.6
        nt.links.new(sep_pos.outputs["Z"], win_z_mod.inputs[0])
        win_z_lo = _make_math(nt, "GREATER_THAN", -440, -460)
        win_z_lo.inputs[1].default_value = 1.15
        nt.links.new(win_z_mod.outputs["Value"], win_z_lo.inputs[0])
        win_z_hi = _make_math(nt, "LESS_THAN", -440, -560)
        win_z_hi.inputs[1].default_value = 2.75
        nt.links.new(win_z_mod.outputs["Value"], win_z_hi.inputs[0])
        win_z_band = _make_math(nt, "MULTIPLY", -280, -500, clamp=True)
        nt.links.new(win_z_lo.outputs["Value"], win_z_band.inputs[0])
        nt.links.new(win_z_hi.outputs["Value"], win_z_band.inputs[1])

        win_x_mod = _make_math(nt, "MODULO", -600, -680)
        win_x_mod.inputs[1].default_value = 2.8
        nt.links.new(xy_sum.outputs["Value"], win_x_mod.inputs[0])
        win_x_abs = _make_math(nt, "ABSOLUTE", -440, -680)
        nt.links.new(win_x_mod.outputs["Value"], win_x_abs.inputs[0])
        win_x_lo = _make_math(nt, "GREATER_THAN", -280, -640)
        win_x_lo.inputs[1].default_value = 0.45
        nt.links.new(win_x_abs.outputs["Value"], win_x_lo.inputs[0])
        win_x_hi = _make_math(nt, "LESS_THAN", -280, -740)
        win_x_hi.inputs[1].default_value = 2.35
        nt.links.new(win_x_abs.outputs["Value"], win_x_hi.inputs[0])
        win_x_band = _make_math(nt, "MULTIPLY", -120, -680, clamp=True)
        nt.links.new(win_x_lo.outputs["Value"], win_x_band.inputs[0])
        nt.links.new(win_x_hi.outputs["Value"], win_x_band.inputs[1])

        win_m1 = _make_math(nt, "MULTIPLY", -100, -320, clamp=True)
        ng_a = win_m1
        nt.links.new(is_vert.outputs["Result"], ng_a.inputs[0])
        nt.links.new(above_gnd.outputs["Result"], ng_a.inputs[1])
        win_m2 = _make_math(nt, "MULTIPLY", 40, -480, clamp=True)
        nt.links.new(win_z_band.outputs["Value"], win_m2.inputs[0])
        nt.links.new(win_x_band.outputs["Value"], win_m2.inputs[1])
        win_mask = _make_math(nt, "MULTIPLY", 180, -380, clamp=True)
        nt.links.new(win_m1.outputs["Value"], win_mask.inputs[0])
        nt.links.new(win_m2.outputs["Value"], win_mask.inputs[1])

        # Dark reflective architectural glass in window recesses!
        mix_win = _make_mix_rgba(nt, 200, 180)
        nt.links.new(win_mask.outputs["Value"], mix_win.inputs["Factor"])
        nt.links.new(mix_wall.outputs["Result"], mix_win.inputs["A"])
        mix_win.inputs["B"].default_value = (0.04, 0.06, 0.09, 1.0)
        final_col_sock = mix_win.outputs["Result"]

        # Lower roughness on glass window panes
        rgh_win = _make_mix_float(nt, 200, -40)
        nt.links.new(win_mask.outputs["Value"], rgh_win.inputs["Factor"])
        rgh_win.inputs["A"].default_value = float(rec.get("roughness", 0.76))
        rgh_win.inputs["B"].default_value = 0.08
        final_rgh_sock = rgh_win.outputs["Result"]

        # Subtle warm interior window glow on ~35% of dusk windows so facades feel alive!
        if mood == "meridian_dusk":
            vor = nt.nodes.new("ShaderNodeTexVoronoi")
            vor.inputs["Scale"].default_value = 0.35
            vor.inputs["Randomness"].default_value = 0.0
            vor.location = (-280, -880)
            nt.links.new(geom.outputs["Position"], vor.inputs["Vector"])
            lit_chance = _make_math(nt, "GREATER_THAN", -100, -880)
            lit_chance.inputs[1].default_value = 0.62
            nt.links.new(vor.outputs["Color"], lit_chance.inputs[0])
            win_em = _make_math(nt, "MULTIPLY", 160, -820, clamp=True)
            nt.links.new(win_mask.outputs["Value"], win_em.inputs[0])
            nt.links.new(lit_chance.outputs["Value"], win_em.inputs[1])
            em_mul = _make_math(nt, "MULTIPLY", 280, -820)
            nt.links.new(win_em.outputs["Value"], em_mul.inputs[0])
            em_mul.inputs[1].default_value = 1.65
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = (*rec.get("window_glow_rgb", (1.0, 0.72, 0.34)), 1.0)
            if "Emission Strength" in bsdf.inputs:
                nt.links.new(em_mul.outputs["Value"], bsdf.inputs["Emission Strength"])

    # Tactile bump from panel joints + macro grain
    bump_h = _make_math(nt, "MULTIPLY_ADD", -80, -120)
    bump_h.inputs[1].default_value = 0.55
    nt.links.new(brk.outputs["Fac"], bump_h.inputs[0])
    nt.links.new(n_macro.outputs["Fac"], bump_h.inputs[2])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.24 if kind in ("hero_urban_facade", "desert_adobe") else 0.16
    bump.inputs["Distance"].default_value = 0.03
    bump.location = (180, -180)
    nt.links.new(bump_h.outputs["Value"], bump.inputs["Height"])

    nt.links.new(final_col_sock, bsdf.inputs["Base Color"])
    if final_rgh_sock is not None:
        nt.links.new(final_rgh_sock, bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Splice universal procedural weathering!
    splice_weathering_onto_material(
        mat,
        profile,
        ground_z=ground_z,
        is_floor=(kind in ("desert_sandstone_floor",)),
    )
    return mat


def upgrade_untextured_glb_materials_and_weather(
    profile: dict[str, Any],
    *,
    mood: str = "meridian_dusk",
    shot_id: str = "",
    ground_z: float = 0.0,
) -> dict[str, int]:
    """Upgrades ALL untextured flat-RGB GLB materials in the scene (eliminating white plastic/clay!)
    with world-space procedural architectural grain/seams/bump, AND splices `SG_ProceduralWeathering`
    onto every non-emissive, non-glass material!"""
    if bpy is None:
        return {"upgraded_flat": 0, "weathered": 0}

    road_tokens = ("asphalt", "road", "pavement", "street", "sidewalk", "plaza", "concrete_deck", "concrete_curb", "tarmac", "floor", "sandstone")
    accent_keep = ("accent", "hazard", "yellow", "red", "orange", "brass", "copper", "gold", "teal", "cyan", "magenta", "foliage", "leaf", "plant", "wood", "cedar", "walnut", "oak", "kilim")

    is_gritty = float(profile["DirtGrime"]) >= 0.55
    is_arid = profile["biome"] == "arid"
    upgraded_flat = 0
    weathered = 0

    for mat in list(bpy.data.materials):
        if _is_emissive_or_glass_material(mat):
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue

        mname = mat.name.lower()
        is_floor = any(tok in mname for tok in road_tokens)
        base_col = bsdf.inputs.get("Base Color")
        rough_inp = bsdf.inputs.get("Roughness")

        # 1. Catch untextured flat-RGB glTF materials (NO Base Color link yet!)
        if base_col is not None and not base_col.is_linked:
            bc = list(base_col.default_value)
            lum = 0.299 * bc[0] + 0.587 * bc[1] + 0.114 * bc[2]
            is_accent = any(tok in mname for tok in accent_keep)

            # Ground flat chalk-white architectural materials so buildings NEVER look untextured/white!
            if lum > 0.60 and not is_accent:
                if is_arid:
                    # Warm sun-baked desert ochre/sandstone instead of chalk white!
                    bc = [bc[0] * 0.78, bc[1] * 0.62, bc[2] * 0.42, 1.0]
                elif is_gritty:
                    # Gritty weathered dark slate-concrete in underworld/industrial districts!
                    bc = [bc[0] * 0.44, bc[1] * 0.45, bc[2] * 0.48, 1.0]
                elif mood == "meridian_dusk":
                    # Grounded warm travertine/limestone or slate under twilight!
                    bc = [bc[0] * 0.66, bc[1] * 0.64, bc[2] * 0.61, 1.0]

            # Inject world-space procedural architectural grain + subtle panel/masonry seams + bump!
            geom = nt.nodes.new("ShaderNodeNewGeometry")
            geom.location = (bsdf.location.x - 900, bsdf.location.y + 120)
            n_g = nt.nodes.new("ShaderNodeTexNoise")
            n_g.inputs["Scale"].default_value = 1.8 if not is_floor else 2.6
            n_g.inputs["Detail"].default_value = 7.0
            n_g.inputs["Roughness"].default_value = 0.68
            n_g.location = (bsdf.location.x - 680, bsdf.location.y + 160)
            nt.links.new(geom.outputs["Position"], n_g.inputs["Vector"])

            mix_g = _make_mix_rgba(nt, bsdf.location.x - 460, bsdf.location.y + 120)
            nt.links.new(n_g.outputs["Fac"], mix_g.inputs["Factor"])
            mix_g.inputs["A"].default_value = (bc[0] * 0.80, bc[1] * 0.79, bc[2] * 0.78, 1.0)
            mix_g.inputs["B"].default_value = (min(0.95, bc[0] * 1.12), min(0.95, bc[1] * 1.11), min(0.95, bc[2] * 1.10), 1.0)
            nt.links.new(mix_g.outputs["Result"], base_col)

            if rough_inp is not None and not rough_inp.is_linked:
                r0 = float(rough_inp.default_value)
                rm = nt.nodes.new("ShaderNodeMapRange")
                rm.clamp = True
                rm.inputs["To Min"].default_value = max(0.15, r0 - 0.10)
                rm.inputs["To Max"].default_value = min(0.96, r0 + 0.14)
                rm.location = (bsdf.location.x - 460, bsdf.location.y - 60)
                nt.links.new(n_g.outputs["Fac"], rm.inputs["Value"])
                nt.links.new(rm.outputs["Result"], rough_inp)

            nrm_inp = bsdf.inputs.get("Normal")
            if nrm_inp is not None and not nrm_inp.is_linked:
                bmp = nt.nodes.new("ShaderNodeBump")
                bmp.inputs["Strength"].default_value = 0.16 if not is_floor else 0.12
                bmp.inputs["Distance"].default_value = 0.02
                bmp.location = (bsdf.location.x - 460, bsdf.location.y - 240)
                nt.links.new(n_g.outputs["Fac"], bmp.inputs["Height"])
                nt.links.new(bmp.outputs["Normal"], nrm_inp)

            upgraded_flat += 1

        # 2. Splice universal 5-vector procedural weathering node group onto EVERY material!
        if splice_weathering_onto_material(mat, profile, ground_z=ground_z, is_floor=is_floor):
            weathered += 1

    return {"upgraded_flat": upgraded_flat, "weathered": weathered}


# ===========================================================================
# 3. Procedural Micro-Scatter Grime, Litter, Oil Spills & Blown Sand Drifts
# ===========================================================================
def _add_scatter_box(scene, name: str, loc, size, mat, rot_rad=(0.0, 0.0, 0.0)):
    sx, sy, sz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    verts = [
        (-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
        (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz),
    ]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (2, 3, 7, 6),
        (1, 2, 6, 5), (3, 0, 4, 7),
    ]
    mesh = bpy.data.meshes.new(f"{name}_M")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot_rad, "XYZ")
    obj.data.materials.append(mat)
    scene.collection.objects.link(obj)
    return obj


def _add_scatter_mound(scene, name: str, loc, rx: float, ry: float, hz: float, mat, yaw_rad: float = 0.0):
    """Smooth 4-ring cosine-tapered organic sand drift / grime mound / feathered stain disc."""
    segs = 18
    rings = 4
    verts = [(0.0, 0.0, hz)]
    uvs_per_vert = [(0.5, 0.5)]
    for ri in range(1, rings + 1):
        t = ri / float(rings)
        # Smoothstep/cosine bell curve tapering tangentially to buried rim (-0.015m for 3D mounds)
        profile_z = hz * (0.5 * (1.0 + math.cos(math.pi * t))) ** 1.6
        if hz > 0.025 and ri == rings:
            profile_z = -0.025
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            wob = 0.88 + 0.20 * math.sin(a * 3.0 + rx * 2.1) + 0.08 * math.cos(a * 5.0 - ry * 1.7)
            x = rx * t * wob * math.cos(a)
            y = ry * t * wob * math.sin(a)
            verts.append((x, y, profile_z))
            uvs_per_vert.append((0.5 + 0.5 * t * math.cos(a), 0.5 + 0.5 * t * math.sin(a)))
    faces = []
    # Center fan to ring 1
    for i in range(segs):
        ni = (i + 1) % segs
        faces.append((0, 1 + i, 1 + ni))
    # Quads between rings
    for ri in range(1, rings):
        r0 = 1 + (ri - 1) * segs
        r1 = 1 + ri * segs
        for i in range(segs):
            ni = (i + 1) % segs
            faces.append((r0 + i, r1 + i, r1 + ni, r0 + ni))
    mesh = bpy.data.meshes.new(f"{name}_M")
    mesh.from_pydata(verts, [], faces)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            uv_layer.data[li].uv = uvs_per_vert[vi]
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler((0.0, 0.0, yaw_rad), "XYZ")
    obj.data.materials.append(mat)
    scene.collection.objects.link(obj)
    return obj


def _simple_scatter_mat(
    name: str,
    rgb,
    roughness: float = 0.85,
    metallic: float = 0.0,
    coat: float = 0.0,
    feather_alpha: float = 0.0,
):
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if feather_alpha > 0.0:
        # Soft noisy radial alpha falloff using UV distance from center (0.5, 0.5) -> zero hard decal rim!
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sub = nt.nodes.new("ShaderNodeVectorMath")
        sub.operation = "DISTANCE"
        sub.inputs[1].default_value = (0.5, 0.5, 0.0)
        nt.links.new(tc.outputs["UV"], sub.inputs[0])

        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 7.5
        noise.inputs["Detail"].default_value = 6.0
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

        jitter = nt.nodes.new("ShaderNodeMath")
        jitter.operation = "MULTIPLY_ADD"
        jitter.inputs[1].default_value = 0.16
        jitter.inputs[2].default_value = -0.08
        nt.links.new(noise.outputs["Fac"], jitter.inputs[0])

        dist_j = nt.nodes.new("ShaderNodeMath")
        dist_j.operation = "ADD"
        nt.links.new(sub.outputs["Value"], dist_j.inputs[0])
        nt.links.new(jitter.outputs["Value"], dist_j.inputs[1])

        ramp = nt.nodes.new("ShaderNodeMapRange")
        ramp.clamp = True
        ramp.inputs["From Min"].default_value = 0.14
        ramp.inputs["From Max"].default_value = 0.46
        ramp.inputs["To Min"].default_value = float(feather_alpha)
        ramp.inputs["To Max"].default_value = 0.0
        nt.links.new(dist_j.outputs["Value"], ramp.inputs["Value"])
        nt.links.new(ramp.outputs["Result"], bsdf.inputs["Alpha"])
    return mat


def spawn_street_weathering_scatter(
    scene,
    profile: dict[str, Any],
    *,
    cam_dir_xy: tuple[float, float],
    ground_z: float = 0.0,
    seed: int = 101,
) -> int:
    """Spawns solid 3D foreground/midground street clutter scaled across the 4-Tier Ladder
    (ZERO raised puddle/stain/sand-drift discs — puddles & stains are 100% pure shader-level!).
      - Tier 1 Baseline (peak < 0.32): 0 clutter
      - Tier 2 Worn     (peak ~0.46): light grounded solid debris
      - Tier 3 Heavy    (peak ~0.80): heavier solid 3D trash bags, grates, crates, rubble & rusted scrap
      - Tier 4 Derelict (peak ~0.96): dense solid urban/desert salvage & broken masonry clutter!"""
    if bpy is None:
        return 0

    dg = float(profile["DirtGrime"])
    sb = float(profile["SandblastWear"])
    or_s = float(profile["OilRustStreaks"])
    peak = max(dg, sb, or_s)
    if peak < 0.32:
        return 0

    # Non-linear tier scaling: Tier 2 (~0.48) -> 0.35x, Tier 3 (~0.80) -> 1.0x, Tier 4 (~0.98) -> 1.65x!
    density = max(0.25, min(1.70, ((peak - 0.30) / 0.50) ** 1.35))
    rng = random.Random(seed)
    dx, dy = cam_dir_xy
    ln = math.hypot(dx, dy) or 1.0
    fx, fy = dx / ln, dy / ln
    rx, ry = -fy, fx  # right vector
    spawned = 0

    if profile["biome"] == "arid" and sb >= 0.42:
        m_rubble = _simple_scatter_mat("Scat_SandstoneRubble", (0.38, 0.25, 0.15), roughness=0.92)
        m_scrap = _simple_scatter_mat("Scat_RustScrapPlate", (0.26, 0.13, 0.07), roughness=0.74, metallic=0.58)
        m_tarp_rag = _simple_scatter_mat("Scat_FrayedCloth", (0.42, 0.21, 0.12), roughness=0.94)
        m_crate = _simple_scatter_mat("Scat_SalvageCrate", (0.28, 0.19, 0.12), roughness=0.86)

        n_debris = int(round(24 * density))
        for i in range(n_debris):
            fwd = rng.uniform(2.8, 19.0)
            side = rng.choice((-1.0, 1.0)) * rng.uniform(1.4, 5.8) if (i % 4 == 3) else rng.uniform(-5.5, 5.5)
            px = fx * fwd + rx * side
            py = fy * fwd + ry * side
            pick = i % 4
            if pick == 0:
                _add_scatter_box(
                    scene, f"Scat_Rubble_{i}", (px, py, ground_z + 0.05),
                    (rng.uniform(0.14, 0.38), rng.uniform(0.12, 0.32), rng.uniform(0.08, 0.18)),
                    m_rubble, (rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), rng.uniform(0, math.tau)),
                )
            elif pick == 1:
                _add_scatter_box(
                    scene, f"Scat_Scrap_{i}", (px, py, ground_z + 0.02),
                    (rng.uniform(0.30, 0.68), rng.uniform(0.24, 0.48), 0.028),
                    m_scrap, (0.04, -0.03, rng.uniform(0, math.tau)),
                )
            elif pick == 2:
                _add_scatter_box(
                    scene, f"Scat_Rag_{i}", (px, py, ground_z + 0.015),
                    (rng.uniform(0.34, 0.66), rng.uniform(0.24, 0.50), 0.018),
                    m_tarp_rag, (0.0, 0.0, rng.uniform(0, math.tau)),
                )
            else:
                # Grounded weathered wooden/salvage crate tucked along street edge (Tier 3/4)
                ch = rng.uniform(0.32, 0.54)
                _add_scatter_box(
                    scene, f"Scat_Crate_{i}", (px, py, ground_z + 0.5 * ch),
                    (rng.uniform(0.42, 0.68), rng.uniform(0.36, 0.58), ch),
                    m_crate, (0.0, 0.0, rng.uniform(0, math.tau)),
                )
            spawned += 1
        return spawned

    # Urban / Neo-Noir / Industrial Solid 3D Clutter (ZERO raised puddle/oil discs!)
    m_grate = _simple_scatter_mat("Scat_StainedGrate", (0.07, 0.065, 0.062), roughness=0.72, metallic=0.65)
    m_trash = _simple_scatter_mat("Scat_WetTrashBag", (0.035, 0.042, 0.048), roughness=0.24, coat=0.55)
    m_cardboard = _simple_scatter_mat("Scat_WetCardboard", (0.20, 0.14, 0.09), roughness=0.90)
    m_can = _simple_scatter_mat("Scat_TinCan", (0.44, 0.14, 0.10), roughness=0.44, metallic=0.65)
    m_crate = _simple_scatter_mat("Scat_AlleyCrate", (0.14, 0.16, 0.18), roughness=0.68, metallic=0.45)

    n_litter = int(round(26 * density))
    for i in range(n_litter):
        fwd = rng.uniform(2.8, 19.5)
        side = rng.choice((-1.0, 1.0)) * rng.uniform(1.6, 5.4)
        px = fx * fwd + rx * side
        py = fy * fwd + ry * side
        pick = i % 5
        if pick == 0:
            _add_scatter_box(
                scene, f"Scat_Grate_{i}", (px, py, ground_z + 0.010),
                (0.72, 0.48, 0.020), m_grate, (0.0, 0.0, rng.uniform(0, math.tau)),
            )
        elif pick == 1:
            _add_scatter_mound(
                scene, f"Scat_TrashBag_{i}", (px, py, ground_z),
                rng.uniform(0.24, 0.38), rng.uniform(0.22, 0.36), rng.uniform(0.30, 0.48),
                m_trash, yaw_rad=rng.uniform(0, math.tau),
            )
        elif pick == 2:
            _add_scatter_box(
                scene, f"Scat_Cardboard_{i}", (px, py, ground_z + 0.015),
                (rng.uniform(0.32, 0.64), rng.uniform(0.25, 0.50), 0.022),
                m_cardboard, (0.0, 0.0, rng.uniform(0, math.tau)),
            )
        elif pick == 3:
            _add_scatter_box(
                scene, f"Scat_Can_{i}", (px, py, ground_z + 0.04),
                (0.08, 0.08, 0.13), m_can, (rng.uniform(0, 1.5), 0.2, rng.uniform(0, math.tau)),
            )
        else:
            ch = rng.uniform(0.34, 0.52)
            _add_scatter_box(
                scene, f"Scat_AlleyCrate_{i}", (px, py, ground_z + 0.5 * ch),
                (rng.uniform(0.42, 0.65), rng.uniform(0.36, 0.54), ch),
                m_crate, (0.0, 0.0, rng.uniform(0, math.tau)),
            )
        spawned += 1
    return spawned


def spawn_interior_weathering_scatter(
    scene,
    room: dict[str, Any],
    profile: dict[str, Any],
    *,
    floor_z: float,
    seed: int = 202,
) -> int:
    """Spawns room-scale solid 3D debris/salvage clutter scaled across the 4-Tier Ladder
    (ZERO raised puddle/stain/dust discs — all floor dust, soot & oil stains are 100% pure shader-level!)."""
    if bpy is None:
        return 0

    dg = float(profile["DirtGrime"])
    sb = float(profile["SandblastWear"])
    or_s = float(profile["OilRustStreaks"])
    fs = float(profile["FloorScuffDust"])
    peak = max(dg, sb, or_s, fs)
    if peak < 0.36:
        return 0

    density = max(0.35, min(1.80, ((peak - 0.32) / 0.48) ** 1.3))
    x0, y0, _z0, x1, y1, _z1 = [float(v) for v in room["local_aabb"]]
    rng = random.Random(seed)
    spawned = 0

    if profile["biome"] == "arid" and sb >= 0.42:
        m_shard = _simple_scatter_mat("IntScat_ClayShard", (0.44, 0.24, 0.13), roughness=0.90)
        m_brick = _simple_scatter_mat("IntScat_FallenAdobe", (0.38, 0.25, 0.15), roughness=0.94)
        n_items = int(round(9 * density))
        for i in range(n_items):
            # Cluster solid plaster spall & broken mudbrick along walls/corners
            if i % 2 == 0:
                px = rng.choice((x0 + rng.uniform(0.28, 0.72), x1 - rng.uniform(0.28, 0.72)))
                py = rng.uniform(y0 + 0.4, y1 - 0.4)
            else:
                px = rng.uniform(x0 + 0.4, x1 - 0.4)
                py = rng.choice((y0 + rng.uniform(0.28, 0.72), y1 - rng.uniform(0.28, 0.72)))
            if i % 3 == 0:
                _add_scatter_box(
                    scene, f"IntScat_AdobeSpall_{i}", (px, py, floor_z + 0.032),
                    (rng.uniform(0.14, 0.28), rng.uniform(0.10, 0.22), rng.uniform(0.05, 0.09)),
                    m_brick, (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), rng.uniform(0, math.tau)),
                )
            else:
                _add_scatter_box(
                    scene, f"IntScat_Spall_{i}", (px, py, floor_z + 0.014),
                    (rng.uniform(0.09, 0.20), rng.uniform(0.08, 0.16), 0.024),
                    m_shard, (0.05, -0.04, rng.uniform(0, math.tau)),
                )
            spawned += 1
        return spawned

    # Meridian Underworld / Industrial Interior Solid 3D Debris Scatter (ZERO raised stain discs!)
    m_scrap = _simple_scatter_mat("IntScat_DebrisScrap", (0.20, 0.18, 0.17), roughness=0.84)
    m_card = _simple_scatter_mat("IntScat_CardboardBox", (0.24, 0.17, 0.11), roughness=0.88)
    m_can = _simple_scatter_mat("IntScat_RustCan", (0.36, 0.14, 0.09), roughness=0.60, metallic=0.58)
    n_items = int(round(9 * density))
    for i in range(n_items):
        edge_x = rng.choice((x0 + rng.uniform(0.26, 0.52), x1 - rng.uniform(0.26, 0.52)))
        py = rng.uniform(y0 + 0.5, y1 - 0.5)
        pick = i % 3
        if pick == 0:
            _add_scatter_box(
                scene, f"IntScat_Scrap_{i}", (edge_x, py, floor_z + 0.015),
                (rng.uniform(0.20, 0.40), rng.uniform(0.16, 0.34), 0.026),
                m_scrap, (0.0, 0.0, rng.uniform(0, math.tau)),
            )
        elif pick == 1:
            bh = rng.uniform(0.16, 0.30)
            _add_scatter_box(
                scene, f"IntScat_Box_{i}", (edge_x, py, floor_z + 0.5 * bh),
                (rng.uniform(0.28, 0.44), rng.uniform(0.24, 0.38), bh),
                m_card, (0.0, 0.0, rng.uniform(0, math.tau)),
            )
        else:
            _add_scatter_box(
                scene, f"IntScat_Can_{i}", (edge_x, py, floor_z + 0.05),
                (0.08, 0.08, 0.14), m_can, (0.0, 0.0, rng.uniform(0, math.tau)),
            )
        spawned += 1
    return spawned
