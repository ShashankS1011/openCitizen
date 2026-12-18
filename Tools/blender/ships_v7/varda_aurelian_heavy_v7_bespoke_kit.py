#!/usr/bin/env python3
"""Varda Aerospace & Aurelian Works Heavy V7 Bespoke Exterior Kit (`varda_aurelian_heavy_v7_ext`).

Replaces generic procedurally stamped `sc_ext_*` boxes with 16 hand-sculpted, ship-tailored,
hull-conformed exterior sub-assemblies split cleanly into:
  - 8 Nightjar V7 Varda Diamond-Faceted Stealth Spec-Ops Corvette assemblies (`vdv7_njr_*`)
  - 8 Foundry V7 Aurelian 66 m Heavy Mining & Ore-Refinery Leviathan assemblies (`auv7_fnd_*`)

Exported back into `SourceAssets/generated/ship_kits/varda_aurelian_heavy_v7_ext/` alongside
`varda_aurelian_heavy_v7_ext_manifest.json` to organically expand SpaceGame's bespoke V7 library!

Design & Material Laws:
  - Strict ZERO clearcoat (`Coat Weight = 0.0`, `Clearcoat = 0.0`, `Sheen Weight = 0.0`)
  - Dead-matte realistic military/industrial aerospace metal (`Roughness 0.55-0.80`)
  - ZERO bright toy orange, ZERO muddy olive camo
  - 4K Star-Citizen Herringbone-Torus UV projection (`project_herringbone_torus_uvs`)
  - 100% deterministic UE 5.8 Material Instance resolution via `import_modular_kits.py`:
      * Nightjar kit slots use `va_vdv7_sc_ext_*` -> binds Varda Have-Glass V 4K MIs
      * Foundry kit slots use `aw_auv7_sc_ext_*` -> binds Aurelian Warm-Chalk / Gunship-Slate 4K MIs
  - Reuses `project_herringbone_torus_uvs()`, zero-clearcoat audit & 6-angle Cycles OptiX studio
    helpers from `tessel_v7_bespoke_kit.py`!

Usage (AWS NVIDIA L4 GPU via Tools/cloud_gpu.py — NEVER local Mac Blender):
    python3 Tools/cloud_gpu.py blender Tools/blender/ships_v7/varda_aurelian_heavy_v7_bespoke_kit.py \
      --sync-in SourceAssets/generated/ship_textures \
      --sync-out SourceAssets/generated/ship_kits/varda_aurelian_heavy_v7_ext
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from typing import Any, Callable

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
_PROJECT_ROOT = os.path.dirname(os.path.dirname(_BLENDER_DIR))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

try:
    import bmesh  # noqa: E402
    import bpy  # noqa: E402
    from mathutils import Vector  # noqa: E402

    _HAS_BLENDER = True
except ImportError:
    bmesh = None  # type: ignore[assignment]
    bpy = None  # type: ignore[assignment]
    Vector = None  # type: ignore[assignment]
    _HAS_BLENDER = False

if _HAS_BLENDER:
    from loc_kit.geom import PROJECT  # noqa: E402
    from ship_kits.exterior_paneling_kit import (  # noqa: E402
        _make_jewel_emissive,
        _make_smoked_optic_lens,
        _make_solid_aerospace_metal,
        make_sc_4k_panel_material,
    )
    from ship_kits.ship_geom import ShipKitBuilder, export_ship_glb  # noqa: E402
    from ship_kits.tessel_yards_kit import inspect_glb_materials  # noqa: E402
    from ships.build_wyvern_v6 import _build_heatblued_exhaust_shader  # noqa: E402
    from ships_v7.tessel_v7_bespoke_kit import (  # noqa: E402
        add_v7_area,
        add_v7_camera,
        add_v7_daylight_tarmac,
        add_v7_orbital_horizon,
        add_v7_point,
        add_v7_sun,
        cleanup_lights_and_cams,
        cleanup_props,
        compose_2up_clean_split,
        compose_6up_inspection_sheet,
        configure_v7_cycles_agx,
        enforce_and_audit_zero_clearcoat_objs,
        enforce_zero_clearcoat_material,
        project_herringbone_torus_uvs,
        render_to_rgb_u8,
        set_v7_daylight_sky,
        set_v7_interior_world,
    )
else:
    PROJECT = _PROJECT_ROOT


VARDA_AURELIAN_HEAVY_V7_EXT_OUT_DIR = os.path.join(
    PROJECT, "SourceAssets", "generated", "ship_kits", "varda_aurelian_heavy_v7_ext"
)
VARDA_AURELIAN_HEAVY_V7_EXT_MANIFEST_PATH = os.path.join(
    VARDA_AURELIAN_HEAVY_V7_EXT_OUT_DIR, "varda_aurelian_heavy_v7_ext_manifest.json"
)

_SLOT_SUFFIXES: list[str] = [
    "armor_dark",
    "armor_slate",
    "armor_light",
    "armor_stripe_blue",
    "greeble_trim",
    "recess_iron",
    "truss_steel",
    "titanium_machined",
    "titanium_heatblued",
    "chrome_piston",
    "pipe_braid",
    "pipe_copper",
    "blast_soot",
    "radar_dielectric",
    "optic_lens",
    "emi_slit_amber",
    "emi_nav_red",
    "emi_nav_green",
    "emi_flood_cool",
    "emi_ion_blue",
]

# 20 Canonical Nightjar V7 Varda Stealth Exterior Slots (`va_vdv7_sc_ext_*`) +
# 20 Canonical Foundry V7 Aurelian Heavy Mining Exterior Slots (`aw_auv7_sc_ext_*`).
# Leading `va_`/`aw_` + `sc_ext_` guarantees 100% manufacturer-authentic 4K Herringbone-Torus
# UE 5.8 MI binding via `import_modular_kits.resolve_material_instance_path()`
# (0 unmapped, 0 toy orange, 0 olive camo!).
VDV7_NJR_SLOTS: list[str] = [f"va_vdv7_sc_ext_{s}" for s in _SLOT_SUFFIXES]
AUV7_FND_SLOTS: list[str] = [f"aw_auv7_sc_ext_{s}" for s in _SLOT_SUFFIXES]
VAHV7_SLOTS: list[str] = list(VDV7_NJR_SLOTS) + list(AUV7_FND_SLOTS)

# Offline-auditable metadata for all 16 bespoke Nightjar V7 & Foundry V7 assemblies
BESPOKE_KIT_SPECS: dict[str, dict[str, Any]] = {
    # --- GROUP A: NIGHTJAR V7 VARDA DIAMOND-FACETED STEALTH SPEC-OPS CORVETTE (8 PARTS) ---
    "vdv7_njr_sensor_cheek_scoop": {
        "ship_class": "nightjar_v7",
        "manufacturer": "Varda Aerospace",
        "category": "nightjar_bow_sensor_cheek",
        "mount_mode": "hull_conformed",
        "dims": (5.20, 1.48, 0.72),
        "desc": "Faceted Have-Glass V bow sensor cheek & passive IRST/ELINT array flanking the frameless 3-seat canopy",
    },
    "vdv7_njr_diamond_dorsal_truss_bay": {
        "ship_class": "nightjar_v7",
        "manufacturer": "Varda Aerospace",
        "category": "nightjar_dorsal_spine",
        "mount_mode": "recessed",
        "recess_depth_m": 0.24,
        "dims": (4.40, 1.56, 0.24),
        "desc": "Carved 0.24 m recessed stealth spine cooling bay w/ serrated diamond cover latches & buried louvers",
    },
    "vdv7_njr_cranked_wingtip_ew_pod": {
        "ship_class": "nightjar_v7",
        "manufacturer": "Varda Aerospace",
        "category": "nightjar_wingtip_ew",
        "mount_mode": "hull_conformed",
        "dims": (5.60, 0.96, 0.56),
        "desc": "Bespoke cranked downturned radar-deflecting wingtip electronic warfare & ECM shroud",
    },
    "vdv7_njr_flush_specops_airlock_hatch": {
        "ship_class": "nightjar_v7",
        "manufacturer": "Varda Aerospace",
        "category": "nightjar_flank_airlock",
        "mount_mode": "recessed",
        "recess_depth_m": 0.14,
        "dims": (2.35, 1.95, 0.22),
        "desc": "Flush beveled stealth boarding & EVA airlock collar conformed to sloped fuselage flank",
    },
    "vdv7_njr_recessed_dorsal_turret_cap": {
        "ship_class": "nightjar_v7",
        "manufacturer": "Varda Aerospace",
        "category": "nightjar_dorsal_spine",
        "mount_mode": "recessed",
        "recess_depth_m": 0.18,
        "dims": (2.20, 2.00, 0.44),
        "desc": "Sunken low-observable retractable twin-cannon dorsal turret blister w/ sawtooth stealth collar",
    },
    "vdv7_njr_ventral_drop_ramp_fairing": {
        "ship_class": "nightjar_v7",
        "manufacturer": "Varda Aerospace",
        "category": "nightjar_aft_ramp",
        "mount_mode": "hull_conformed",
        "dims": (3.20, 0.78, 1.38),
        "desc": "Sculpted covert aft ventral insertion ramp & hydraulic fairing cheek w/ chrome actuators",
    },
    "vdv7_njr_sawtooth_vector_trough": {
        "ship_class": "nightjar_v7",
        "manufacturer": "Varda Aerospace",
        "category": "nightjar_aft_propulsion",
        "mount_mode": "recessed",
        "recess_depth_m": 0.24,
        "dims": (5.80, 1.84, 0.96),
        "desc": "Recessed twin 2D stealth vectoring exhaust trough w/ serrated IR-baffle chevrons & heat-blued tiles",
    },
    "vdv7_njr_stealth_wingroot_baffle": {
        "ship_class": "nightjar_v7",
        "manufacturer": "Varda Aerospace",
        "category": "nightjar_wingroot_thermal",
        "mount_mode": "recessed",
        "recess_depth_m": 0.20,
        "dims": (3.30, 2.05, 0.28),
        "desc": "Sawtooth radar-absorbent wing-root thermal bleed duct & buried S-duct radiator louver deck",
    },
    # --- GROUP B: FOUNDRY V7 AURELIAN 66m HEAVY MINING & ORE-REFINERY LEVIATHAN (8 PARTS) ---
    "auv7_fnd_mining_laser_mandible_boom": {
        "ship_class": "foundry_v7",
        "manufacturer": "Aurelian Works",
        "category": "foundry_bow_mining_boom",
        "mount_mode": "hull_conformed",
        "dims": (14.20, 3.40, 2.90),
        "desc": "Heavy industrial articulated twin mining-laser & ore-crusher mandible gantry boom",
    },
    "auv7_fnd_split_carapace_refinery_trench": {
        "ship_class": "foundry_v7",
        "manufacturer": "Aurelian Works",
        "category": "foundry_refinery_trench",
        "mount_mode": "recessed",
        "recess_depth_m": 0.36,
        "dims": (6.40, 3.30, 0.38),
        "desc": "Deep 0.36 m recessed split-carapace smelter heat-exchanger, pipe manifold & Warren-truss canyon",
    },
    "auv7_fnd_ore_hopper_silo_pod": {
        "ship_class": "foundry_v7",
        "manufacturer": "Aurelian Works",
        "category": "foundry_ventral_hopper",
        "mount_mode": "hull_conformed",
        "dims": (9.40, 3.55, 3.65),
        "desc": "Bespoke armored ventral cylindrical ore-hopper & magnetic separator silo pod w/ structural clamp rings",
    },
    "auv7_fnd_hydraulic_landing_leg_strut": {
        "ship_class": "foundry_v7",
        "manufacturer": "Aurelian Works",
        "category": "foundry_landing_gear",
        "mount_mode": "hull_conformed",
        "dims": (2.90, 2.85, 4.35),
        "desc": "Splayed heavy hydraulic deep-world landing leg & articulated footpad housing",
    },
    "auv7_fnd_outrigger_quad_thruster_pod": {
        "ship_class": "foundry_v7",
        "manufacturer": "Aurelian Works",
        "category": "foundry_outrigger_drives",
        "mount_mode": "hull_conformed",
        "dims": (7.80, 4.40, 4.15),
        "desc": "Industrial armored outrigger quad-drive nacelle w/ heavy blast-shield louvers & vector rings",
    },
    "auv7_fnd_cantilever_mining_bridge_cowl": {
        "ship_class": "foundry_v7",
        "manufacturer": "Aurelian Works",
        "category": "foundry_mining_bridge",
        "mount_mode": "hull_conformed",
        "dims": (10.60, 8.80, 1.25),
        "desc": "Bespoke industrial armored forward Mining Bridge cowl guaranteeing 100% unobstructed mining sightlines",
    },
    "auv7_fnd_industrial_ore_conveyor_spine": {
        "ship_class": "foundry_v7",
        "manufacturer": "Aurelian Works",
        "category": "foundry_refinery_trench",
        "mount_mode": "hull_conformed",
        "dims": (1.85, 7.60, 0.72),
        "desc": "External armored ore-slurry conduit & maintenance catwalk spine rib bridging split carapace",
    },
    "auv7_fnd_foundry_exhaust_scrubber_stack": {
        "ship_class": "foundry_v7",
        "manufacturer": "Aurelian Works",
        "category": "foundry_refinery_trench",
        "mount_mode": "recessed",
        "recess_depth_m": 0.32,
        "dims": (5.20, 2.45, 0.44),
        "desc": "Low-profile recessed industrial slag-vent heat baffle & radiator louver bank",
    },
}

BESPOKE_PART_ORDER: list[str] = list(BESPOKE_KIT_SPECS.keys())
NIGHTJAR_BESPOKE_PARTS: list[str] = [
    k for k, v in BESPOKE_KIT_SPECS.items() if v["ship_class"] == "nightjar_v7"
]
FOUNDRY_BESPOKE_PARTS: list[str] = [
    k for k, v in BESPOKE_KIT_SPECS.items() if v["ship_class"] == "foundry_v7"
]

BESPOKE_KIT_CONTRACT: dict[str, Any] = {
    "kit_name": "varda_aurelian_heavy_v7_ext",
    "manufacturers": ["Varda Aerospace", "Aurelian Works"],
    "part_count": len(BESPOKE_PART_ORDER),
    "nightjar_part_count": len(NIGHTJAR_BESPOKE_PARTS),
    "foundry_part_count": len(FOUNDRY_BESPOKE_PARTS),
    "coat_weight": 0.0,
    "roughness_range": [0.55, 0.80],
    "uv_projection": "herringbone_torus_4k_conformed",
    "out_dir_rel": "SourceAssets/generated/ship_kits/varda_aurelian_heavy_v7_ext",
}


def get_v7_bespoke_kit_material_slots() -> list[str]:
    """Returns all 40 canonical GLB material slot names emitted by varda_aurelian_heavy_v7_ext."""
    return list(VAHV7_SLOTS)


def get_nightjar_v7_kit_material_slots() -> list[str]:
    """Returns the 20 canonical Nightjar V7 Varda Stealth kit slots (`va_vdv7_sc_ext_*`)."""
    return list(VDV7_NJR_SLOTS)


def get_foundry_v7_kit_material_slots() -> list[str]:
    """Returns the 20 canonical Foundry V7 Aurelian Mining kit slots (`aw_auv7_sc_ext_*`)."""
    return list(AUV7_FND_SLOTS)


# ---------------------------------------------------------------------------
# Blender 5.2 Runtime Implementation (Dead-Matte 4K Shaders & 16 Bespoke Parts)
# ---------------------------------------------------------------------------
if _HAS_BLENDER:

    def _build_faction_heavy_v7_materials(
        prefix: str,
        *,
        uv_scale: float,
        dark_tint: tuple[float, float, float],
        slate_tint: tuple[float, float, float],
        light_tint: tuple[float, float, float],
        blue_tint: tuple[float, float, float],
        trim_tint: tuple[float, float, float],
        copper_tint: tuple[float, float, float],
        panel_normal_strength: float,
        ao_strength: float,
        light_metallic_scale: float = 0.82,
        light_metallic_bias: float = 0.05,
        soot_level: float = 0.44,
    ) -> dict[str, bpy.types.Material]:
        """Builds a 20-slot dead-matte 4K Herringbone-Torus PBR shader set (strict Coat = 0.0!)."""
        p = f"{prefix}_sc_ext_"
        mats: dict[str, bpy.types.Material] = {
            f"{p}armor_dark": make_sc_4k_panel_material(
                f"{p}armor_dark", "sc_hull_panel_dark_4k",
                tint=dark_tint, uv_scale=uv_scale,
                rough_min=0.58, rough_max=0.78, metallic_scale=0.80, metallic_bias=0.06,
                specular=0.27, normal_strength=panel_normal_strength, ao_strength=ao_strength,
                edge_wear=0.24, micro_bump=0.05,
            ),
            f"{p}armor_slate": make_sc_4k_panel_material(
                f"{p}armor_slate", "sc_hull_panel_dark_4k",
                tint=slate_tint, uv_scale=uv_scale,
                rough_min=0.56, rough_max=0.76, metallic_scale=0.88, metallic_bias=0.08,
                specular=0.29, normal_strength=panel_normal_strength * 0.94, ao_strength=ao_strength * 0.94,
                edge_wear=0.22, micro_bump=0.05,
            ),
            f"{p}armor_light": make_sc_4k_panel_material(
                f"{p}armor_light", "sc_hull_panel_light_4k",
                tint=light_tint, uv_scale=uv_scale,
                rough_min=0.58, rough_max=0.78,
                metallic_scale=light_metallic_scale, metallic_bias=light_metallic_bias,
                specular=0.27, normal_strength=panel_normal_strength * 0.88, ao_strength=ao_strength * 0.90,
                edge_wear=0.16, micro_bump=0.045,
            ),
            f"{p}armor_stripe_blue": make_sc_4k_panel_material(
                f"{p}armor_stripe_blue", "sc_hull_panel_light_4k",
                tint=blue_tint, uv_scale=uv_scale * 1.12,
                rough_min=0.58, rough_max=0.78, metallic_scale=0.45, metallic_bias=0.02,
                specular=0.25, normal_strength=panel_normal_strength * 0.80, ao_strength=ao_strength,
                edge_wear=0.18, micro_bump=0.04,
            ),
            f"{p}greeble_trim": make_sc_4k_panel_material(
                f"{p}greeble_trim", "sc_hull_greeble_trim_4k",
                tint=trim_tint, uv_scale=uv_scale * 1.35,
                rough_min=0.60, rough_max=0.80, metallic_scale=0.82, metallic_bias=0.06,
                specular=0.26, normal_strength=0.96, ao_strength=0.54,
                edge_wear=0.18, micro_bump=0.06,
            ),
            f"{p}recess_iron": _make_solid_aerospace_metal(
                f"{p}recess_iron", (0.044, 0.050, 0.060),
                metallic=0.54, rough_min=0.68, rough_max=0.84, specular=0.23,
                ao_strength=0.64, edge_wear=0.08, noise_scale=16.0, bump_strength=0.08,
            ),
            f"{p}truss_steel": _make_solid_aerospace_metal(
                f"{p}truss_steel", (0.142, 0.156, 0.178),
                metallic=0.78, rough_min=0.56, rough_max=0.72, specular=0.31,
                ao_strength=0.56, edge_wear=0.22, noise_scale=22.0, bump_strength=0.08,
            ),
            f"{p}titanium_machined": _make_solid_aerospace_metal(
                f"{p}titanium_machined", (0.48, 0.52, 0.56),
                metallic=0.86, rough_min=0.44, rough_max=0.58, specular=0.34,
                ao_strength=0.44, edge_wear=0.12, noise_scale=28.0, bump_strength=0.05,
            ),
            f"{p}chrome_piston": _make_solid_aerospace_metal(
                f"{p}chrome_piston", (0.76, 0.80, 0.84),
                metallic=0.95, rough_min=0.20, rough_max=0.30, specular=0.36,
                ao_strength=0.26, edge_wear=0.0, noise_scale=38.0, bump_strength=0.02,
            ),
            f"{p}pipe_braid": _make_solid_aerospace_metal(
                f"{p}pipe_braid", (0.100, 0.112, 0.128),
                metallic=0.38, rough_min=0.64, rough_max=0.80, specular=0.24,
                ao_strength=0.54, edge_wear=0.10, noise_scale=44.0, bump_strength=0.14,
            ),
            f"{p}pipe_copper": _make_solid_aerospace_metal(
                f"{p}pipe_copper", copper_tint,
                metallic=0.82, rough_min=0.48, rough_max=0.64, specular=0.32,
                ao_strength=0.48, edge_wear=0.14, noise_scale=24.0, bump_strength=0.06,
            ),
            f"{p}blast_soot": _make_solid_aerospace_metal(
                f"{p}blast_soot", (0.038, 0.040, 0.046),
                metallic=0.42, rough_min=0.72, rough_max=0.86, specular=0.22,
                ao_strength=0.64, edge_wear=0.06, noise_scale=28.0, bump_strength=0.10,
            ),
            f"{p}radar_dielectric": _make_solid_aerospace_metal(
                f"{p}radar_dielectric", (0.084, 0.094, 0.112),
                metallic=0.14, rough_min=0.66, rough_max=0.80, specular=0.22,
                ao_strength=0.54, edge_wear=0.06, noise_scale=48.0, bump_strength=0.08,
            ),
            f"{p}optic_lens": _make_smoked_optic_lens(f"{p}optic_lens"),
            f"{p}emi_slit_amber": _make_jewel_emissive(f"{p}emi_slit_amber", (1.00, 0.42, 0.09), strength=7.8),
            f"{p}emi_nav_red": _make_jewel_emissive(f"{p}emi_nav_red", (0.98, 0.10, 0.06), strength=7.2),
            f"{p}emi_nav_green": _make_jewel_emissive(f"{p}emi_nav_green", (0.10, 0.90, 0.34), strength=6.8),
            f"{p}emi_flood_cool": _make_jewel_emissive(f"{p}emi_flood_cool", (0.88, 0.95, 1.00), strength=7.6),
            f"{p}emi_ion_blue": _make_jewel_emissive(f"{p}emi_ion_blue", (0.18, 0.64, 1.00), strength=7.6),
        }

        hb_name = f"{p}titanium_heatblued"
        old_hb = bpy.data.materials.get(hb_name)
        if old_hb is not None:
            bpy.data.materials.remove(old_hb)
        m_hb = bpy.data.materials.new(hb_name)
        _build_heatblued_exhaust_shader(m_hb, soot_level=soot_level)
        mats[hb_name] = m_hb

        for m in mats.values():
            enforce_zero_clearcoat_material(m)
        return mats

    def build_nightjar_v7_ext_materials(
        uv_scale: float = 0.26,
        panel_normal_strength: float = 0.84,
        ao_strength: float = 0.50,
    ) -> dict[str, bpy.types.Material]:
        """Builds the 20 Have-Glass V dead-matte Varda Spec-Ops Corvette PBR shaders (Coat = 0.0!)."""
        return _build_faction_heavy_v7_materials(
            "va_vdv7",
            uv_scale=uv_scale,
            dark_tint=(0.24, 0.28, 0.34),
            slate_tint=(0.48, 0.54, 0.63),
            light_tint=(0.60, 0.65, 0.72),
            blue_tint=(0.16, 0.29, 0.45),
            trim_tint=(0.20, 0.23, 0.28),
            copper_tint=(0.42, 0.26, 0.14),
            panel_normal_strength=panel_normal_strength,
            ao_strength=ao_strength,
            light_metallic_scale=0.90,
            light_metallic_bias=0.08,
            soot_level=0.46,
        )

    def build_foundry_v7_ext_materials(
        uv_scale: float = 0.21,
        panel_normal_strength: float = 0.86,
        ao_strength: float = 0.50,
    ) -> dict[str, bpy.types.Material]:
        """Builds the 20 Aurelian warm-chalk / battleship-slate / gunship-iron / aged-bronze shaders (Coat = 0.0!)."""
        return _build_faction_heavy_v7_materials(
            "aw_auv7",
            uv_scale=uv_scale,
            dark_tint=(0.25, 0.29, 0.35),
            slate_tint=(0.54, 0.60, 0.68),
            light_tint=(0.83, 0.82, 0.78),
            blue_tint=(0.17, 0.31, 0.38),
            trim_tint=(0.20, 0.23, 0.28),
            copper_tint=(0.44, 0.34, 0.20),  # Dull oxidized aged-bronze structural rings (ZERO toy orange!)
            panel_normal_strength=panel_normal_strength,
            ao_strength=ao_strength,
            light_metallic_scale=0.52,
            light_metallic_bias=0.04,
            soot_level=0.50,
        )

    def build_varda_aurelian_heavy_v7_ext_materials() -> dict[str, bpy.types.Material]:
        """Builds all 40 Nightjar V7 + Foundry V7 bespoke kit materials."""
        out = build_nightjar_v7_ext_materials()
        out.update(build_foundry_v7_ext_materials())
        return out

    # -----------------------------------------------------------------------
    # Shared Hard-Surface CAD Sculpting Sub-Helpers
    # -----------------------------------------------------------------------
    def _oct2d(hx: float, hy: float, c: float) -> list[tuple[float, float]]:
        cc = min(c, hx * 0.58, hy * 0.58)
        return [
            (-hx + cc, -hy), (hx - cc, -hy), (hx, -hy + cc), (hx, hy - cc),
            (hx - cc, hy), (-hx + cc, hy), (-hx, hy - cc), (-hx, -hy + cc),
        ]

    def _tapered_collar(
        b: ShipKitBuilder,
        ob: list[tuple[float, float]],
        ot: list[tuple[float, float]],
        it: list[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str,
        bucket: str = "plate",
    ) -> None:
        sec0 = [(x, y, z0) for x, y in ob]
        sec1 = [(x, y, z1) for x, y in ot]
        sec2 = [(x, y, z1) for x, y in it]
        sec3 = [(x, y, z0 + 0.024) for x, y in it]
        b.loft_sections(
            [sec0, sec1, sec2, sec3],
            mat=mat, bucket=bucket, cap_start=False, cap_end=False, closed_ring=True,
        )

    def _hex_bolt(
        b: ShipKitBuilder,
        prefix: str,
        pos: tuple[float, float, float],
        r: float = 0.016,
        h: float = 0.012,
    ) -> None:
        p = f"{prefix}_sc_ext_"
        b.push_tr(pos, (0.0, 0.0, 0.0))
        b.cylinder((0.0, 0.0, h * 0.25), r * 1.38, h * 0.5, f"{p}recess_iron", segs=12, bucket="fine")
        b.cylinder((0.0, 0.0, h * 0.65), r, h * 0.70, f"{p}titanium_machined", segs=6, bucket="fine")
        b.pop_xform()

    def _cad_piston(
        b: ShipKitBuilder,
        prefix: str,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        barrel_r: float = 0.036,
        barrel_frac: float = 0.55,
    ) -> None:
        p = f"{prefix}_sc_ext_"
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        if d.length < 1e-4:
            return
        u = d.normalized()
        vm = v0 + u * (d.length * barrel_frac)
        b.tube(tuple(v0), tuple(vm), barrel_r, f"{p}truss_steel", segs=16, bucket="smooth")
        b.tube(
            tuple(vm - u * (barrel_r * 1.15)),
            tuple(vm + u * (barrel_r * 0.55)),
            barrel_r * 1.24,
            f"{p}titanium_machined",
            segs=14,
            bucket="mech",
        )
        b.tube(tuple(vm), tuple(v1), barrel_r * 0.56, f"{p}chrome_piston", segs=14, bucket="smooth")
        for ep in (v0, v1):
            b.sphere(tuple(ep), barrel_r * 0.92, f"{p}titanium_machined", u_segs=12, v_segs=10, bucket="smooth")

    def _sawtooth_strip(
        b: ShipKitBuilder,
        center: tuple[float, float, float],
        length: float,
        tooth_w: float,
        tooth_d: float,
        thick: float,
        mat: str,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Faceted B-21/YF-23 radar-deflecting sawtooth RAM seam trim strip."""
        n_teeth = max(2, int(round(length / max(0.08, tooth_w))))
        tw = length / n_teeth
        x0 = -length * 0.5
        b.push_tr(center, rot)
        for i in range(n_teeth):
            xa = x0 + i * tw
            xm = xa + tw * 0.5
            xb = xa + tw
            tri = [(xa, 0.0), (xb, 0.0), (xm, tooth_d)]
            b.extrude_poly(tri, thick, axis="Z", center=(0.0, 0.0, 0.0), mat=mat, bucket="fine")
        b.pop_xform()

    def _hinge_knuckle(
        b: ShipKitBuilder,
        prefix: str,
        pos: tuple[float, float, float],
        width: float = 0.18,
        r: float = 0.024,
    ) -> None:
        p = f"{prefix}_sc_ext_"
        b.push_tr(pos, (0.0, 0.0, 0.0))
        b.box((0.0, 0.0, 0.0), (width, r * 2.2, r * 1.5), f"{p}truss_steel", bucket="mech")
        b.cylinder(
            (0.0, 0.0, r * 0.6), r, width * 1.08, f"{p}titanium_machined",
            segs=14, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0),
        )
        b.cylinder(
            (0.0, 0.0, r * 0.6), r * 0.52, width * 1.22, f"{p}chrome_piston",
            segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0),
        )
        b.pop_xform()

    # =======================================================================
    # GROUP A: 8 NIGHTJAR V7 VARDA DIAMOND-FACETED STEALTH CORVETTE ASSEMBLIES
    # =======================================================================

    def build_vdv7_njr_sensor_cheek_scoop(b: ShipKitBuilder) -> None:
        """1. Faceted Have-Glass V bow sensor cheek & passive IRST/ELINT array flanking the 3-seat canopy."""
        p = "va_vdv7_sc_ext_"
        # Low-profile swept faceted diamond housing (X = -2.60 aft -> +2.60 fwd, tapering cleanly forward)
        cheek_secs = [
            [(-2.60, -0.72, 0.00), (-2.60, +0.72, 0.00), (-2.60, +0.58, 0.44), (-2.60, -0.58, 0.44)],
            [(-0.30, -0.68, 0.00), (-0.30, +0.68, 0.00), (-0.30, +0.52, 0.40), (-0.30, -0.52, 0.40)],
            [(+1.55, -0.52, 0.02), (+1.55, +0.52, 0.02), (+1.55, +0.36, 0.28), (+1.55, -0.36, 0.28)],
            [(+2.60, -0.26, 0.04), (+2.60, +0.26, 0.04), (+2.60, +0.16, 0.14), (+2.60, -0.16, 0.14)],
        ]
        b.loft_sections(cheek_secs, mat=f"{p}armor_dark", bucket="heavy")

        # Recessed dorsal ELINT/cooling pocket framed by twin split stealth coaming rails (depth 0.18 m!)
        b.chamfer_box((-0.72, 0.0, 0.36), (3.15, 0.82, 0.06), cut=0.03, mat=f"{p}recess_iron", bucket="mech")
        for sy in (-1.0, 1.0):
            b.chamfer_box((-0.72, sy * 0.46, 0.47), (3.35, 0.20, 0.14), cut=0.03, mat=f"{p}armor_slate", bucket="plate")
        # Buried passive ELINT AESA phased array (fwd) & staggered micro-louver bleed deck (aft)
        b.chamfer_box((+0.20, 0.0, 0.41), (1.18, 0.62, 0.04), cut=0.02, mat=f"{p}radar_dielectric", bucket="mech")
        b.chamfer_box((+0.20, 0.0, 0.39), (1.28, 0.70, 0.03), cut=0.02, mat=f"{p}titanium_machined", bucket="fine")
        for i in range(9):
            lx = -2.05 + i * 0.18
            b.box((lx, 0.0, 0.40), (0.042, 0.62, 0.068), f"{p}truss_steel", bucket="mech",
                  rot=(0.0, math.radians(-26.0), 0.0))

        # Forward faceted passive IRST sapphire optical prism & hooded amber thermal slit
        b.chamfer_box((+1.55, 0.0, 0.29), (0.74, 0.42, 0.12), cut=0.04, mat=f"{p}armor_slate", bucket="mech")
        b.chamfer_box((+1.84, 0.0, 0.29), (0.28, 0.26, 0.085), cut=0.03, mat=f"{p}optic_lens", bucket="raw")
        b.box((-2.28, 0.0, 0.43), (0.10, 0.54, 0.024), f"{p}emi_slit_amber", bucket="raw")
        b.chamfer_box((-2.30, 0.0, 0.49), (0.28, 0.68, 0.042), cut=0.02, mat=f"{p}armor_dark", bucket="mech")

        # Flush Side-Looking AESA SLAR panel on outboard cheek + recessed quad RCS vernier pocket
        b.chamfer_box((-0.55, +0.66, 0.22), (2.25, 0.08, 0.24), cut=0.02, mat=f"{p}titanium_machined", bucket="mech")
        b.box((-0.55, +0.695, 0.22), (2.05, 0.025, 0.17), f"{p}radar_dielectric", bucket="fine")
        b.chamfer_box((+1.25, +0.54, 0.18), (0.48, 0.10, 0.18), cut=0.02, mat=f"{p}recess_iron", bucket="mech")
        for dx_n in (-0.11, +0.11):
            b.cylinder((+1.25 + dx_n, +0.58, 0.18), 0.042, 0.06, f"{p}blast_soot", segs=12, bucket="mech",
                       rot=(math.pi * 0.5, 0.0, 0.0))

        # Razor titanium RAM leading chine & muted stealth steel-blue tactical chevron
        b.beam((-0.30, +0.68, 0.04), (+2.60, +0.26, 0.06), 0.075, 0.085, f"{p}armor_light", bucket="mech")
        b.chamfer_box((+1.05, 0.0, 0.34), (0.72, 0.28, 0.024), cut=0.02, mat=f"{p}armor_stripe_blue", bucket="fine")
        _sawtooth_strip(b, (-0.72, +0.57, 0.545), 3.10, 0.34, 0.09, 0.018, f"{p}armor_light")
        b.add_socket("cheek_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_vdv7_njr_diamond_dorsal_truss_bay(b: ShipKitBuilder) -> None:
        """2. Carved 0.24 m recessed stealth spine cooling bay w/ serrated diamond cover latches & buried louvers."""
        p = "va_vdv7_sc_ext_"
        ob = _oct2d(2.20, 0.78, 0.26)
        ot = _oct2d(2.08, 0.70, 0.22)
        it = _oct2d(1.88, 0.58, 0.18)
        b.extrude_poly(ob, 0.028, axis="Z", center=(0.0, 0.0, 0.014), mat=f"{p}recess_iron", bucket="plate")
        _tapered_collar(b, ob, ot, it, 0.0, 0.22, mat=f"{p}armor_dark", bucket="heavy")

        # Deep 0.24 m recessed Warren-truss structural sub-frame & longitudinal cryo-coolant pipes
        for sy in (-0.42, +0.42):
            b.box((0.0, sy, 0.075), (3.64, 0.055, 0.085), f"{p}truss_steel", bucket="mech")
        for i in range(6):
            x0 = -1.74 + i * 0.58
            x1 = x0 + 0.58
            b.beam((x0, -0.42, 0.075), (x1, +0.42, 0.075), 0.042, 0.052, f"{p}truss_steel", bucket="mech")
            b.beam((x0, +0.42, 0.075), (x1, -0.42, 0.075), 0.042, 0.052, f"{p}truss_steel", bucket="mech")
        for py, pmat, pr in (
            (-0.22, f"{p}pipe_braid", 0.036),
            (0.00, f"{p}pipe_copper", 0.030),
            (+0.22, f"{p}titanium_machined", 0.032),
        ):
            b.tube((-1.78, py, 0.135), (+1.78, py, 0.135), pr, pmat, segs=14, bucket="smooth")
            for cx in (-1.20, 0.0, +1.20):
                b.box((cx, py, 0.135), (0.07, pr * 2.5, pr * 2.3), f"{p}truss_steel", bucket="fine")

        # Buried stealth radiator louver clusters fore & aft + overhanging serrated diamond cover hatches!
        for sx in (-1.18, +1.18):
            for li in range(7):
                lx = sx - 0.52 + li * 0.172
                b.box((lx, 0.0, 0.175), (0.040, 0.92, 0.068), f"{p}truss_steel", bucket="mech",
                      rot=(0.0, math.radians(-28.0), 0.0))

        # Center diamond-faceted removable stealth cowling lid w/ sawtooth latches & hooded amber exhaust slits
        b.chamfer_box((0.0, 0.0, 0.225), (1.34, 1.02, 0.042), cut=0.18, mat=f"{p}armor_slate", bucket="plate")
        b.chamfer_box((0.0, 0.0, 0.250), (0.86, 0.42, 0.022), cut=0.08, mat=f"{p}armor_stripe_blue", bucket="fine")
        for sy in (-1.0, 1.0):
            _sawtooth_strip(
                b, (0.0, sy * 0.50, 0.242), 3.45, 0.36, 0.09, 0.018, f"{p}armor_light",
                rot=(0.0, 0.0, 0.0 if sy > 0 else math.pi),
            )
            for hx in (-1.45, -0.55, +0.55, +1.45):
                _hinge_knuckle(b, "va_vdv7", (hx, sy * 0.64, 0.218), width=0.14, r=0.020)
                _hex_bolt(b, "va_vdv7", (hx, sy * 0.54, 0.236), r=0.013, h=0.009)
        for sx in (-0.72, +0.72):
            b.box((sx, 0.0, 0.195), (0.09, 0.78, 0.024), f"{p}emi_slit_amber", bucket="raw")
        b.add_socket("truss_bay_floor", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_vdv7_njr_cranked_wingtip_ew_pod(b: ShipKitBuilder) -> None:
        """3. Bespoke cranked downturned radar-deflecting wingtip electronic warfare & ECM shroud."""
        p = "va_vdv7_sc_ext_"
        # Multi-station faceted diamond wingtip knuckle & ECM pod loft (X = -2.80 aft -> +2.80 fwd)
        pod_secs = [
            [(+2.80, -0.14, -0.06), (+2.80, +0.14, -0.06), (+2.80, +0.08, +0.10), (+2.80, -0.08, +0.10)],
            [(+1.45, -0.44, -0.20), (+1.45, +0.44, -0.20), (+1.45, +0.34, +0.26), (+1.45, -0.34, +0.26)],
            [(-0.65, -0.48, -0.24), (-0.65, +0.48, -0.24), (-0.65, +0.36, +0.28), (-0.65, -0.36, +0.28)],
            [(-2.25, -0.34, -0.16), (-2.25, +0.34, -0.16), (-2.25, +0.24, +0.18), (-2.25, -0.24, +0.18)],
            [(-2.80, -0.14, -0.08), (-2.80, +0.14, -0.08), (-2.80, +0.10, +0.08), (-2.80, -0.10, +0.08)],
        ]
        b.loft_sections(pod_secs, mat=f"{p}armor_slate", bucket="heavy")

        # Stepped dark-graphite dorsal ridge + muted steel-blue tactical ECM stripe
        b.chamfer_box((+0.15, 0.0, +0.285), (3.45, 0.56, 0.065), cut=0.06, mat=f"{p}armor_dark", bucket="plate")
        b.chamfer_box((+0.25, 0.0, +0.325), (2.25, 0.24, 0.022), cut=0.03, mat=f"{p}armor_stripe_blue", bucket="fine")

        # Flush canted port & starboard wideband EW/ECM dielectric jammer radome cheeks
        for sy in (-1.0, 1.0):
            b.chamfer_box((+0.20, sy * 0.44, 0.02), (2.45, 0.08, 0.24), cut=0.02, mat=f"{p}titanium_machined", bucket="mech")
            b.box((+0.20, sy * 0.475, 0.02), (2.22, 0.025, 0.16), f"{p}radar_dielectric", bucket="fine")

        # Forward ESM laser-warning prism blister & recessed dorsal linear RCS vernier cluster
        b.chamfer_box((+2.25, 0.0, +0.04), (0.68, 0.28, 0.16), cut=0.04, mat=f"{p}armor_dark", bucket="mech")
        b.sphere((+2.58, 0.0, +0.04), (0.14, 0.10, 0.08), f"{p}optic_lens", u_segs=16, v_segs=12, bucket="smooth")
        b.chamfer_box((-1.35, 0.0, +0.25), (0.96, 0.36, 0.08), cut=0.02, mat=f"{p}recess_iron", bucket="mech")
        for rx in (-1.62, -1.35, -1.08):
            b.cylinder((rx, 0.0, +0.28), 0.052, 0.05, f"{p}blast_soot", segs=12, bucket="mech")

        # Swept aft ECM static-discharge needles & hooded jewel formation slit
        for sz in (-0.06, +0.08):
            b.tube((-2.45, 0.0, sz), (-3.45, 0.0, sz + 0.04), 0.022, f"{p}titanium_machined",
                   segs=12, bucket="smooth", r1=0.007)
        b.box((+1.55, +0.46, +0.04), (0.48, 0.04, 0.045), f"{p}emi_nav_red", bucket="raw")
        b.add_socket("ew_pod_root", (0.0, -0.44, 0.0), (0.0, -1.0, 0.0))

    def build_vdv7_njr_flush_specops_airlock_hatch(b: ShipKitBuilder) -> None:
        """4. Flush beveled stealth boarding & EVA airlock collar conformed to sloped fuselage flank."""
        p = "va_vdv7_sc_ext_"
        ob = _oct2d(1.18, 0.98, 0.34)
        ot = _oct2d(1.06, 0.88, 0.30)
        it = _oct2d(0.88, 0.72, 0.24)
        b.extrude_poly(ob, 0.028, axis="Z", center=(0.0, 0.0, 0.014), mat=f"{p}recess_iron", bucket="plate")
        _tapered_collar(b, ob, ot, it, 0.0, 0.16, mat=f"{p}armor_slate", bucket="heavy")

        # Recessed Have-Glass stealth pressure door leaf w/ flush diamond stiffening ribs & RAM seal gasket
        b.extrude_poly(_oct2d(0.85, 0.69, 0.22), 0.075, axis="Z", center=(0.0, 0.0, 0.068),
                       mat=f"{p}armor_dark", bucket="plate")
        b.extrude_poly(_oct2d(0.89, 0.73, 0.24), 0.020, axis="Z", center=(0.0, 0.0, 0.105),
                       mat=f"{p}blast_soot", bucket="mech")
        for ang in (-0.52, +0.52):
            b.box((0.0, 0.0, 0.112), (1.42, 0.065, 0.028), f"{p}truss_steel", bucket="mech", rot=(0.0, 0.0, ang))
        b.chamfer_box((0.0, 0.0, 0.118), (0.48, 0.32, 0.032), cut=0.05, mat=f"{p}titanium_machined", bucket="mech")

        # 8 Flush magnetic boarding clamp latches + sawtooth perimeter RAM seams + external EVA keypad recess
        for sy in (-1.0, 1.0):
            _sawtooth_strip(
                b, (0.0, sy * 0.84, 0.165), 1.48, 0.30, 0.07, 0.016, f"{p}armor_light",
                rot=(0.0, 0.0, 0.0 if sy > 0 else math.pi),
            )
            for bx in (-0.64, -0.22, +0.22, +0.64):
                b.chamfer_box((bx, sy * 0.76, 0.155), (0.16, 0.11, 0.045), cut=0.02, mat=f"{p}truss_steel", bucket="fine")
                _hex_bolt(b, "va_vdv7", (bx, sy * 0.82, 0.164), r=0.013, h=0.009)
        # Recessed keypad & hooded amber/cool status micro-slits
        b.chamfer_box((+0.96, 0.0, 0.145), (0.18, 0.38, 0.048), cut=0.02, mat=f"{p}armor_dark", bucket="mech")
        b.box((+0.98, +0.08, 0.168), (0.06, 0.12, 0.018), f"{p}emi_flood_cool", bucket="raw")
        b.box((+0.98, -0.08, 0.168), (0.06, 0.12, 0.018), f"{p}emi_slit_amber", bucket="raw")
        b.add_socket("airlock_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_vdv7_njr_recessed_dorsal_turret_cap(b: ShipKitBuilder) -> None:
        """5. Sunken low-observable retractable twin-cannon dorsal turret blister w/ sawtooth stealth collar."""
        p = "va_vdv7_sc_ext_"
        # Low-observable faceted octagonal stealth glacis well
        ob = _oct2d(1.10, 1.00, 0.42)
        ot = _oct2d(0.92, 0.84, 0.34)
        it = _oct2d(0.74, 0.68, 0.26)
        b.extrude_poly(ob, 0.030, axis="Z", center=(0.0, 0.0, 0.015), mat=f"{p}recess_iron", bucket="plate")
        _tapered_collar(b, ob, ot, it, 0.0, 0.14, mat=f"{p}armor_dark", bucket="heavy")
        b.ring((0.0, 0.0, 0.148), 0.70, 0.56, 0.055, f"{p}titanium_machined", segs=24, bucket="mech")

        # Ultra-low-profile diamond stealth cupola (ONLY 0.44 m total height — zero bulky bubble!)
        cup_secs = [
            [(-0.68, -0.46, 0.16), (-0.68, +0.46, 0.16), (-0.68, +0.28, 0.38), (-0.68, -0.28, 0.38)],
            [(+0.06, -0.56, 0.16), (+0.06, +0.56, 0.16), (+0.06, +0.34, 0.42), (+0.06, -0.34, 0.42)],
            [(+0.64, -0.42, 0.18), (+0.64, +0.42, 0.18), (+0.64, +0.24, 0.35), (+0.64, -0.24, 0.35)],
        ]
        b.loft_sections(cup_secs, mat=f"{p}armor_slate", bucket="heavy")
        b.chamfer_box((-0.04, 0.0, 0.425), (0.98, 0.54, 0.042), cut=0.08, mat=f"{p}armor_dark", bucket="plate")
        for sy in (-1.0, 1.0):
            b.chamfer_box((-0.05, sy * 0.46, 0.28), (0.72, 0.06, 0.075), cut=0.02,
                          mat=f"{p}armor_stripe_blue", bucket="fine")

        # Flush EO/IR diamond prism & twin shrouded stealth autocannon barrels
        b.chamfer_box((+0.58, 0.0, 0.34), (0.16, 0.28, 0.095), cut=0.02, mat=f"{p}armor_dark", bucket="mech")
        b.box((+0.65, 0.0, 0.34), (0.04, 0.20, 0.052), f"{p}optic_lens", bucket="raw")
        for sy in (-0.23, +0.23):
            b.chamfer_box((+0.88, sy, 0.27), (0.64, 0.13, 0.12), cut=0.025, mat=f"{p}armor_dark", bucket="mech")
            b.cylinder((+1.26, sy, 0.27), 0.036, 1.18, f"{p}titanium_heatblued", segs=16, bucket="smooth",
                       rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((+1.86, sy, 0.27), 0.046, 0.14, f"{p}blast_soot", segs=14, bucket="mech",
                       rot=(0.0, math.pi * 0.5, 0.0))
        b.add_socket("turret_cap_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_vdv7_njr_ventral_drop_ramp_fairing(b: ShipKitBuilder) -> None:
        """6. Sculpted covert aft ventral insertion ramp & hydraulic fairing cheek w/ chrome actuators."""
        p = "va_vdv7_sc_ext_"
        # Swept faceted ramp cheek cowling (X = -1.60 aft -> +1.60 fwd, Z = 0.0 -> +1.38)
        cheek_secs = [
            [(+1.60, -0.38, 0.04), (+1.60, +0.38, 0.04), (+1.60, +0.30, 1.34), (+1.60, -0.30, 1.34)],
            [(+0.25, -0.38, 0.02), (+0.25, +0.38, 0.02), (+0.25, +0.28, 1.24), (+0.25, -0.28, 1.24)],
            [(-1.05, -0.32, 0.00), (-1.05, +0.32, 0.00), (-1.05, +0.22, 0.78), (-1.05, -0.22, 0.78)],
            [(-1.60, -0.24, 0.00), (-1.60, +0.24, 0.00), (-1.60, +0.16, 0.40), (-1.60, -0.16, 0.40)],
        ]
        b.loft_sections(cheek_secs, mat=f"{p}armor_dark", bucket="heavy")

        # Stepped slate upper bevel shroud & recessed inboard actuator bay housing twin chrome hydraulic rams
        b.chamfer_box((+0.35, +0.34, 0.72), (2.25, 0.14, 0.78), cut=0.04, mat=f"{p}armor_slate", bucket="plate")
        b.chamfer_box((+0.30, +0.42, 0.72), (1.65, 0.05, 0.14), cut=0.02, mat=f"{p}armor_stripe_blue", bucket="fine")
        b.box((-0.15, -0.34, 0.62), (2.15, 0.18, 0.78), f"{p}recess_iron", bucket="mech")

        # Heavy twin articulating chrome hydraulic ramp actuators & machined titanium clevis hinges
        _cad_piston(b, "va_vdv7", (+0.95, -0.32, 1.05), (-1.28, -0.32, 0.24), barrel_r=0.058, barrel_frac=0.56)
        _cad_piston(b, "va_vdv7", (+0.85, -0.32, 0.42), (-0.82, -0.32, 0.14), barrel_r=0.042, barrel_frac=0.58)
        b.cylinder((+1.10, -0.32, 0.18), 0.14, 0.42, f"{p}titanium_machined", segs=18, bucket="mech",
                   rot=(math.pi * 0.5, 0.0, 0.0))

        # Recessed aft drop-zone hooded amber approach marker & reinforced titanium lower skid bumper
        b.chamfer_box((-1.15, 0.0, 0.06), (0.98, 0.52, 0.12), cut=0.03, mat=f"{p}titanium_machined", bucket="mech")
        b.box((-1.54, 0.0, 0.30), (0.08, 0.24, 0.055), f"{p}emi_slit_amber", bucket="raw")
        b.box((-1.54, 0.0, 0.20), (0.08, 0.20, 0.045), f"{p}emi_flood_cool", bucket="raw")
        b.add_socket("ramp_fairing_inboard", (0.0, -0.38, 0.55), (0.0, -1.0, 0.0))

    def build_vdv7_njr_sawtooth_vector_trough(b: ShipKitBuilder) -> None:
        """7. Recessed twin 2D stealth vectoring exhaust trough w/ serrated IR-baffle chevrons & heat-blued tiles."""
        p = "va_vdv7_sc_ext_"
        # Deeply recessed scorched heat-blued blast trough floor (X = -2.90 aft -> +2.90 fwd)
        b.chamfer_box((0.0, 0.0, 0.08), (5.55, 1.56, 0.16), cut=0.05, mat=f"{p}titanium_heatblued", bucket="heavy")
        # Flanking angled Have-Glass V IR-shielding trough coaming walls (+0.48 m above blast bed!)
        for sy in (-1.0, 1.0):
            wall_secs = [
                [(+2.85, sy * 0.76, 0.00), (+2.85, sy * 0.92, 0.00), (+2.85, sy * 0.90, 0.68), (+2.85, sy * 0.72, 0.62)],
                [( 0.00, sy * 0.76, 0.00), ( 0.00, sy * 0.92, 0.00), ( 0.00, sy * 0.88, 0.58), ( 0.00, sy * 0.72, 0.52)],
                [(-2.75, sy * 0.74, 0.00), (-2.75, sy * 0.88, 0.00), (-2.75, sy * 0.84, 0.44), (-2.75, sy * 0.70, 0.38)],
            ]
            b.loft_sections(wall_secs if sy > 0 else [list(reversed(s)) for s in wall_secs],
                            mat=f"{p}armor_slate", bucket="heavy")
            b.chamfer_box((+0.10, sy * 0.86, 0.58), (4.80, 0.12, 0.06), cut=0.02, mat=f"{p}armor_dark", bucket="plate")

        # Forward 2D stealth nozzle shroud hood (+2.90 -> +0.85) shielding the hot engine core from above!
        hood_secs = [
            [(+2.90, -0.88, 0.52), (+2.90, +0.88, 0.52), (+2.90, +0.76, 0.94), (+2.90, -0.76, 0.94)],
            [(+1.15, -0.84, 0.48), (+1.15, +0.84, 0.48), (+1.15, +0.72, 0.82), (+1.15, -0.72, 0.82)],
        ]
        b.loft_sections(hood_secs, mat=f"{p}armor_dark", bucket="heavy")
        # Deep recessed 2D afterburner plenum, soot radar-blocker vertical vanes & ion-blue plasma throat!
        b.box((+1.55, 0.0, 0.42), (1.10, 1.38, 0.50), f"{p}blast_soot", bucket="mech")
        b.box((+1.82, 0.0, 0.42), (0.14, 1.26, 0.42), f"{p}emi_ion_blue", bucket="raw")
        for vy in (-0.42, -0.14, +0.14, +0.42):
            b.box((+1.36, vy, 0.42), (0.48, 0.048, 0.44), f"{p}blast_soot", bucket="mech")
        # Articulated upper & lower 2D pitch-vectoring flaps + chrome hydraulic linkage rods
        b.chamfer_box((+0.86, 0.0, 0.68), (0.76, 1.38, 0.068), cut=0.02, mat=f"{p}titanium_heatblued", bucket="mech",
                      rot=(0.0, math.radians(-10.0), 0.0))
        for sy in (-0.76, +0.76):
            _cad_piston(b, "va_vdv7", (+2.10, sy, 0.66), (+0.95, sy, 0.66), barrel_r=0.032, barrel_frac=0.55)

        # Interlocking serrated thermal-ceramic IR-baffle chevrons across the open blast deck
        for tx in (+0.15, -0.58, -1.30, -2.02):
            b.chamfer_box((tx, 0.0, 0.175), (0.28, 1.38, 0.036), cut=0.02, mat=f"{p}blast_soot", bucket="mech")
            b.chamfer_box((tx - 0.34, 0.0, 0.168), (0.26, 1.36, 0.026), cut=0.02, mat=f"{p}recess_iron", bucket="fine")
        # Iconic B-2 / YF-23 sawtooth stealth trailing lip!
        _sawtooth_strip(
            b, (-2.80, 0.0, 0.14), 1.62, 0.40, 0.32, 0.055, f"{p}titanium_heatblued",
            rot=(0.0, 0.0, math.pi * 0.5),
        )
        b.add_socket("trough_fwd", (+2.85, 0.0, 0.35), (+1.0, 0.0, 0.0))

    def build_vdv7_njr_stealth_wingroot_baffle(b: ShipKitBuilder) -> None:
        """8. Sawtooth radar-absorbent wing-root thermal bleed duct & buried S-duct radiator louver deck."""
        p = "va_vdv7_sc_ext_"
        ob = _oct2d(1.65, 1.02, 0.24)
        ot = _oct2d(1.54, 0.92, 0.20)
        it = _oct2d(1.36, 0.76, 0.16)
        b.extrude_poly(ob, 0.028, axis="Z", center=(0.0, 0.0, 0.014), mat=f"{p}recess_iron", bucket="plate")
        _tapered_collar(b, ob, ot, it, 0.0, 0.20, mat=f"{p}armor_dark", bucket="heavy")

        # Stepped longitudinal stealth frame dividers + buried dual-bank radar-baffled radiator louvers
        b.chamfer_box((0.0, 0.0, 0.16), (2.72, 0.16, 0.095), cut=0.02, mat=f"{p}armor_slate", bucket="mech")
        for sy in (-0.42, +0.42):
            for i in range(12):
                lx = -1.16 + i * 0.212
                b.box((lx, sy, 0.108), (0.044, 0.56, 0.105), f"{p}truss_steel", bucket="mech",
                      rot=(0.0, math.radians(-30.0), 0.0))
        # Exposed hydraulic & cryo-bleed pipes tucked cleanly under the central divider spine
        for sy, pmat in ((-0.16, f"{p}pipe_copper"), (+0.16, f"{p}pipe_braid")):
            b.tube((-1.32, sy, 0.145), (+1.32, sy, 0.145), 0.032, pmat, segs=12, bucket="smooth")

        # Overhanging sawtooth caret radar-blocker hood along forward lip + hooded aft amber slit
        b.chamfer_box((+1.16, 0.0, 0.235), (0.62, 1.56, 0.055), cut=0.04, mat=f"{p}armor_slate", bucket="plate",
                      rot=(0.0, math.radians(6.0), 0.0))
        _sawtooth_strip(
            b, (+0.85, 0.0, 0.238), 1.50, 0.30, 0.12, 0.022, f"{p}armor_light",
            rot=(0.0, 0.0, math.pi * 0.5),
        )
        b.box((-1.26, 0.0, 0.155), (0.08, 1.18, 0.024), f"{p}emi_slit_amber", bucket="raw")
        b.chamfer_box((-1.32, 0.0, 0.215), (0.34, 1.42, 0.048), cut=0.02, mat=f"{p}armor_dark", bucket="mech")
        b.add_socket("baffle_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    # =======================================================================
    # GROUP B: 8 FOUNDRY V7 AURELIAN 66m HEAVY MINING & REFINERY ASSEMBLIES
    # =======================================================================

    def build_auv7_fnd_mining_laser_mandible_boom(b: ShipKitBuilder) -> None:
        """9. Heavy industrial articulated twin mining-laser & ore-crusher mandible gantry boom."""
        p = "aw_auv7_sc_ext_"
        # Heavy tapered Nostromo/MOLE armored gantry boom chord (X = -5.60 aft root -> +3.80 turret knuckle)
        boom_secs = [
            [(-5.60, -1.68, -1.25), (-5.60, +1.68, -1.25), (-5.60, +1.46, +1.35), (-5.60, -1.46, +1.35)],
            [(-0.60, -1.42, -1.05), (-0.60, +1.42, -1.05), (-0.60, +1.22, +1.18), (-0.60, -1.22, +1.18)],
            [(+3.40, -1.16, -0.84), (+3.40, +1.16, -0.84), (+3.40, +0.98, +0.96), (+3.40, -0.98, +0.96)],
        ]
        b.loft_sections(boom_secs, mat=f"{p}armor_slate", bucket="heavy")

        # Broad warm-chalk upper carapace hood w/ recessed top conduit trench & aged-bronze collar bands
        b.chamfer_box((-1.15, 0.0, +1.28), (8.20, 2.25, 0.28), cut=0.14, mat=f"{p}armor_light", bucket="plate",
                      rot=(0.0, math.radians(2.2), 0.0))
        b.chamfer_box((-1.15, 0.0, +1.36), (6.60, 0.88, 0.12), cut=0.04, mat=f"{p}recess_iron", bucket="mech",
                      rot=(0.0, math.radians(2.2), 0.0))
        for py, pmat in ((-0.24, f"{p}pipe_copper"), (+0.24, f"{p}pipe_braid")):
            b.tube((-4.35, py, +1.46), (+2.05, py, +1.24), 0.085, pmat, segs=14, bucket="smooth")
        for rx in (-3.60, -1.00, +1.60):
            b.chamfer_box((rx, 0.0, +0.06), (0.36, 3.12, 2.52), cut=0.22, mat=f"{p}armor_dark", bucket="heavy")
            b.box((rx, 0.0, +1.35), (0.24, 2.36, 0.08), f"{p}pipe_copper", bucket="mech")

        # Recessed lateral work-flood & cooling louver bay along boom flank
        for sy in (-1.0, 1.0):
            b.box((-1.20, sy * 1.40, +0.06), (4.60, 0.14, 0.88), f"{p}recess_iron", bucket="mech")
            for i in range(10):
                b.box((-3.20 + i * 0.44, sy * 1.44, +0.06), (0.08, 0.09, 0.72), f"{p}truss_steel", bucket="mech")
            b.box((+2.10, sy * 1.24, +0.62), (0.64, 0.08, 0.16), f"{p}emi_flood_cool", bucket="raw")

        # Articulated Heavy Plasma Mining-Laser Barrel + Twin Flanking Crusher-Mandible Pincer Jaws (X=+3.4..+8.6)
        b.cylinder((+3.85, 0.0, +0.06), 1.02, 2.05, f"{p}armor_dark", segs=22, bucket="heavy")
        b.ring((+3.85, 0.0, +1.05), 1.12, 0.78, 0.22, f"{p}pipe_copper", segs=22, bucket="mech")
        # Central high-output plasma core-drill emitter barrel w/ 3 aged-bronze focal coils
        b.cylinder((+6.15, 0.0, +0.06), 0.56, 4.40, f"{p}titanium_heatblued", segs=24, bucket="smooth",
                   rot=(0.0, math.pi * 0.5, 0.0))
        for fx in (+4.95, +6.25, +7.55):
            b.ring((fx, 0.0, +0.06), 0.86, 0.56, 0.24, f"{p}pipe_copper", segs=24, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((+8.42, 0.0, +0.06), 0.38, 0.26, f"{p}emi_ion_blue", segs=22, bucket="raw",
                   rot=(0.0, math.pi * 0.5, 0.0))
        # Twin articulated pincer/stabilizer mandible jaws + chrome hydraulic load rams
        for sy in (-1.0, 1.0):
            p0 = (+3.85, sy * 0.94, +0.06)
            p1 = (+6.35, sy * 1.56, +0.06)
            p2 = (+8.35, sy * 0.72, +0.06)
            b.beam(p0, p1, 0.44, 0.68, f"{p}armor_slate", bucket="heavy")
            b.beam(p1, p2, 0.34, 0.56, f"{p}titanium_machined", bucket="heavy")
            b.cylinder(p1, 0.30, 0.88, f"{p}pipe_copper", segs=18, bucket="mech")
            _cad_piston(b, "aw_auv7", (+3.75, sy * 0.54, +0.62), (+6.15, sy * 1.32, +0.44), barrel_r=0.088, barrel_frac=0.56)
            _cad_piston(b, "aw_auv7", (+3.75, sy * 0.54, -0.50), (+6.15, sy * 1.32, -0.32), barrel_r=0.088, barrel_frac=0.56)
        b.add_socket("boom_root_aft", (-5.50, 0.0, 0.06), (-1.0, 0.0, 0.0))

    def build_auv7_fnd_split_carapace_refinery_trench(b: ShipKitBuilder) -> None:
        """10. Deep 0.36 m recessed split-carapace smelter heat-exchanger, pipe manifold & Warren-truss canyon."""
        p = "aw_auv7_sc_ext_"
        ob = _oct2d(3.20, 1.65, 0.32)
        ot = _oct2d(3.04, 1.52, 0.28)
        it = _oct2d(2.80, 1.32, 0.22)
        b.extrude_poly(ob, 0.040, axis="Z", center=(0.0, 0.0, 0.020), mat=f"{p}recess_iron", bucket="heavy")
        _tapered_collar(b, ob, ot, it, 0.0, 0.36, mat=f"{p}armor_dark", bucket="heavy")

        # Stepped warm-chalk split-carapace coaming curbs + aged-bronze inner rail trim
        for sy in (-1.0, 1.0):
            b.chamfer_box((0.0, sy * 1.46, 0.375), (5.85, 0.34, 0.085), cut=0.04, mat=f"{p}armor_light", bucket="plate")
            b.box((0.0, sy * 1.30, 0.395), (5.65, 0.065, 0.045), f"{p}pipe_copper", bucket="mech")

        # Exposed Industrial Warren-Truss Canyon Girders (0.36 m recessed below carapace!)
        for sy in (-1.12, 0.0, +1.12):
            b.box((0.0, sy, 0.14), (5.45, 0.09, 0.14), f"{p}truss_steel", bucket="mech")
        for i in range(6):
            x0 = -2.70 + i * 0.90
            x1 = x0 + 0.90
            for sy0, sy1 in ((-1.12, 0.0), (0.0, +1.12)):
                b.beam((x0, sy0, 0.14), (x1, sy1, 0.14), 0.068, 0.078, f"{p}truss_steel", bucket="mech")
                b.beam((x0, sy1, 0.14), (x1, sy0, 0.14), 0.068, 0.078, f"{p}truss_steel", bucket="mech")

        # Triple High-Pressure Ore-Smelter Coolant & Slurry Pipe Manifolds + Valve Drums
        for py, pmat, pr in (
            (-0.76, f"{p}pipe_copper", 0.092),
            (-0.44, f"{p}pipe_braid", 0.078),
            (+0.44, f"{p}titanium_machined", 0.084),
            (+0.76, f"{p}pipe_copper", 0.092),
        ):
            b.tube((-2.72, py, 0.24), (+2.72, py, 0.24), pr, pmat, segs=16, bucket="smooth")
            for cx in (-2.00, -0.68, +0.68, +2.00):
                b.ring((cx, py, 0.24), pr * 1.42, pr * 1.02, 0.12, f"{p}truss_steel", segs=16, bucket="mech",
                       rot=(0.0, math.pi * 0.5, 0.0))

        # Staggered heat-exchanger louver banks + hooded warm-amber smelter thermal slits
        for sx in (-1.65, +1.65):
            b.chamfer_box((sx, 0.0, 0.22), (1.35, 0.68, 0.18), cut=0.04, mat=f"{p}armor_slate", bucket="mech")
            for li in range(6):
                b.box((sx - 0.45 + li * 0.18, 0.0, 0.31), (0.052, 0.52, 0.072), f"{p}truss_steel", bucket="fine",
                      rot=(0.0, math.radians(-28.0), 0.0))
        b.box((0.0, 0.0, 0.26), (1.28, 0.14, 0.045), f"{p}emi_slit_amber", bucket="raw")
        b.chamfer_box((0.0, 0.0, 0.34), (1.44, 0.42, 0.068), cut=0.03, mat=f"{p}armor_dark", bucket="mech")
        b.add_socket("trench_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_auv7_fnd_ore_hopper_silo_pod(b: ShipKitBuilder) -> None:
        """11. Bespoke armored ventral cylindrical ore-hopper & magnetic separator silo pod w/ clamp rings."""
        p = "aw_auv7_sc_ext_"
        # Heavy battleship-slate ribbed pressure drum (X = -4.25 .. +4.25, radius = 1.65 m)
        b.cylinder((0.0, 0.0, 0.0), 1.64, 8.20, f"{p}armor_slate", segs=28, bucket="smooth",
                   rot=(0.0, math.pi * 0.5, 0.0))
        # Domed dark-iron armored end-bulkheads + oxidized aged-bronze magnetic separator end-rings
        for sx in (-1.0, 1.0):
            b.cylinder((sx * 4.30, 0.0, 0.0), 1.50, 0.52, f"{p}armor_dark", segs=26, bucket="heavy",
                       rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((sx * 4.60, 0.0, 0.0), 1.18, 0.24, f"{p}titanium_machined", segs=24, bucket="mech",
                       rot=(0.0, math.pi * 0.5, 0.0))
            b.ring((sx * 4.54, 0.0, 0.0), 1.38, 0.96, 0.20, f"{p}pipe_copper", segs=24, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))

        # 4 Heavy forged gunship-iron & aged-bronze clamping saddle rings + overhead hull mount brackets
        for bx in (-3.15, -1.05, +1.05, +3.15):
            b.ring((bx, 0.0, 0.0), 1.78, 1.58, 0.36, f"{p}armor_dark", segs=28, bucket="heavy",
                   rot=(0.0, math.pi * 0.5, 0.0))
            b.ring((bx, 0.0, 0.0), 1.83, 1.72, 0.14, f"{p}pipe_copper", segs=28, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))
            b.chamfer_box((bx, 0.0, +1.68), (0.52, 1.48, 0.54), cut=0.08, mat=f"{p}truss_steel", bucket="heavy")

        # Stepped warm-chalk armored lateral protection skirt + recessed ore-level sight strip & pressure pipes
        for sy in (-1.0, 1.0):
            b.chamfer_box((0.0, sy * 1.62, +0.28), (6.40, 0.26, 0.88), cut=0.06, mat=f"{p}armor_light", bucket="plate")
            b.box((0.0, sy * 1.75, -0.22), (4.60, 0.06, 0.12), f"{p}emi_slit_amber", bucket="raw")
            b.tube((-3.80, sy * 1.48, -0.82), (+3.80, sy * 1.48, -0.82), 0.095, f"{p}pipe_braid", segs=14, bucket="smooth")

        # Overhead pressurized ore-transfer conveyor neck & ventral emergency slag dump valve
        b.cylinder((0.0, 0.0, +1.76), 0.64, 0.72, f"{p}armor_dark", segs=22, bucket="mech")
        b.ring((0.0, 0.0, +1.96), 0.78, 0.56, 0.18, f"{p}pipe_copper", segs=22, bucket="mech")
        b.chamfer_box((0.0, 0.0, -1.68), (2.20, 1.10, 0.28), cut=0.06, mat=f"{p}truss_steel", bucket="mech")
        b.add_socket("hopper_top_mount", (0.0, 0.0, +2.05), (0.0, 0.0, +1.0))

    def build_auv7_fnd_hydraulic_landing_leg_strut(b: ShipKitBuilder) -> None:
        """12. Splayed heavy hydraulic deep-world landing leg & articulated footpad housing (grounded Z=0.0!)."""
        p = "aw_auv7_sc_ext_"
        # Origin at tarmac ground Z = 0.00 m -> rises to hip housing at Z = +4.30 m!
        # Heavy 4-toe articulated octagonal industrial mud/rock terrain footpad (Z = 0.00..+0.44 m)
        b.extrude_poly(_oct2d(1.38, 1.38, 0.52), 0.22, axis="Z", center=(0.0, 0.0, 0.11),
                       mat=f"{p}armor_dark", bucket="heavy")
        b.extrude_poly(_oct2d(1.16, 1.16, 0.42), 0.18, axis="Z", center=(0.0, 0.0, 0.28),
                       mat=f"{p}armor_slate", bucket="heavy")
        for ang in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
            b.push_tr((0.0, 0.0, 0.16), (0.0, 0.0, ang))
            b.chamfer_box((+1.16, 0.0, 0.02), (0.62, 0.58, 0.26), cut=0.06, mat=f"{p}truss_steel", bucket="mech")
            b.box((+1.38, 0.0, -0.06), (0.14, 0.44, 0.14), f"{p}titanium_machined", bucket="fine")
            b.pop_xform()

        # Central ankle universal ball-joint + heavy aged-bronze load collar
        b.sphere((0.0, 0.0, 0.54), 0.46, f"{p}titanium_machined", u_segs=20, v_segs=14, bucket="smooth")
        b.ring((0.0, 0.0, 0.72), 0.62, 0.44, 0.20, f"{p}pipe_copper", segs=22, bucket="mech")

        # Main heavy splayed upper armored box-leg column (tilting slightly inboard toward hip at Z=+4.20)
        b.beam((0.0, 0.0, 0.56), (0.0, -0.42, 3.65), 1.18, 1.04, f"{p}armor_slate", bucket="heavy")
        b.chamfer_box((0.0, +0.26, 2.35), (1.36, 0.42, 2.15), cut=0.14, mat=f"{p}armor_light", bucket="plate",
                      rot=(math.radians(7.0), 0.0, 0.0))

        # Twin massive flanking chrome hydraulic shock-absorber oleo rams + diagonal torque scissors!
        for sx in (-0.74, +0.74):
            _cad_piston(b, "aw_auv7", (sx, -0.32, 3.65), (sx * 0.88, +0.06, 0.42), barrel_r=0.145, barrel_frac=0.54)
            b.beam((sx * 0.62, -0.10, 0.78), (sx * 0.76, -0.68, 2.25), 0.18, 0.18, f"{p}truss_steel", bucket="mech")
            b.beam((sx * 0.76, -0.68, 2.25), (sx * 0.62, -0.45, 3.55), 0.18, 0.18, f"{p}truss_steel", bucket="mech")

        # Armored upper hip swivel housing + recessed tarmac approach work-floodlight
        b.chamfer_box((0.0, -0.46, 3.88), (2.20, 2.10, 0.92), cut=0.26, mat=f"{p}armor_dark", bucket="heavy")
        b.ring((0.0, -0.46, 3.38), 0.84, 0.62, 0.22, f"{p}pipe_copper", segs=22, bucket="mech")
        b.chamfer_box((0.0, +0.58, 3.62), (0.62, 0.18, 0.34), cut=0.03, mat=f"{p}armor_dark", bucket="mech")
        b.box((0.0, +0.67, 3.62), (0.44, 0.04, 0.18), f"{p}emi_flood_cool", bucket="raw")
        b.add_socket("leg_hip_top", (0.0, -0.46, 4.32), (0.0, 0.0, +1.0))

    def build_auv7_fnd_outrigger_quad_thruster_pod(b: ShipKitBuilder) -> None:
        """13. Industrial armored outrigger quad-drive nacelle w/ heavy blast-shield louvers & vector rings."""
        p = "aw_auv7_sc_ext_"
        # Massive chamfered industrial nacelle armor housing (X = +3.60 fwd -> -1.80 aft)
        c_out = _oct2d(2.12, 1.96, 0.56)
        c_in = _oct2d(1.66, 1.50, 0.42)
        b.hollow_frame_extrude(c_out, c_in, 5.20, axis="X", center=(+0.88, 0.0, 0.0),
                               mat=f"{p}armor_light", bucket="heavy")
        # Forward ram-intake blast ring & aged-bronze industrial compression flange
        b.ring((+3.52, 0.0, 0.0), 1.88, 1.28, 0.46, f"{p}armor_dark", segs=28, bucket="heavy",
               rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((+3.72, 0.0, 0.0), 1.96, 1.72, 0.20, f"{p}pipe_copper", segs=28, bucket="mech",
               rot=(0.0, math.pi * 0.5, 0.0))
        # Forward intake dark debris-breaker grille vanes (essential for asteroid mining!)
        for vi in range(5):
            vz = -1.04 + vi * 0.52
            b.box((+3.40, 0.0, vz), (0.42, 2.48, 0.085), f"{p}truss_steel", bucket="mech")

        # Recessed dorsal heavy blast-shield cooling louver bay + deep teal industrial flank trim
        b.chamfer_box((+0.85, 0.0, +1.98), (3.85, 2.45, 0.24), cut=0.10, mat=f"{p}armor_slate", bucket="plate")
        b.box((+0.85, 0.0, +2.06), (3.15, 1.56, 0.14), f"{p}recess_iron", bucket="mech")
        for i in range(9):
            b.box((+2.18 - i * 0.34, 0.0, +2.10), (0.078, 1.42, 0.12), f"{p}truss_steel", bucket="mech",
                  rot=(0.0, math.radians(-26.0), 0.0))
        for sy in (-1.0, 1.0):
            b.chamfer_box((+0.90, sy * 2.12, 0.0), (3.85, 0.14, 0.48), cut=0.04,
                          mat=f"{p}armor_stripe_blue", bucket="plate")
            b.box((+0.90, sy * 2.08, -0.78), (2.95, 0.18, 0.52), f"{p}recess_iron", bucket="mech")
            for li in range(7):
                b.box((-0.35 + li * 0.42, sy * 2.13, -0.78), (0.065, 0.10, 0.42), f"{p}truss_steel", bucket="fine")

        # Inboard heavy gimbal trunnion collar linking pod to outrigger pylon
        b.cylinder((+0.60, -2.28, 0.0), 0.78, 0.92, f"{p}pipe_copper", segs=22, bucket="mech",
                   rot=(math.pi * 0.5, 0.0, 0.0))

        # Deep scorched afterburner chamber, recessed cobalt-blue ion core & 8 heavy industrial vector petals!
        b.ring((-1.78, 0.0, 0.0), 1.84, 1.52, 0.48, f"{p}titanium_machined", segs=28, bucket="mech",
               rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((-0.65, 0.0, 0.0), 1.52, 2.35, f"{p}blast_soot", segs=28, bucket="smooth",
                   rot=(0.0, math.pi * 0.5, 0.0), cap_ends=False)
        b.ring((-0.15, 0.0, 0.0), 1.38, 0.58, 0.18, f"{p}emi_ion_blue", segs=28, bucket="raw",
               rot=(0.0, math.pi * 0.5, 0.0))
        for vi in range(8):
            a = vi * (math.pi * 0.25)
            b.push_tr((0.0, 0.0, 0.0), (a, 0.0, 0.0))
            b.box((-0.38, +0.96, 0.0), (0.34, 0.78, 0.075), f"{p}blast_soot", bucket="mech")
            b.pop_xform()

        n_petals = 8
        for pi in range(n_petals):
            a = pi * (2.0 * math.pi / n_petals)
            b.push_tr((-2.78, 0.0, 0.0), (a, 0.0, 0.0))
            b.chamfer_box((0.0, +1.48, 0.0), (1.96, 0.22, 0.88), cut=0.05,
                          mat=f"{p}titanium_heatblued", bucket="heavy", rot=(0.0, 0.0, math.radians(+6.5)))
            b.chamfer_box((+0.22, +1.62, 0.0), (1.35, 0.12, 0.68), cut=0.03,
                          mat=f"{p}armor_slate", bucket="plate", rot=(0.0, 0.0, math.radians(+6.5)))
            _cad_piston(b, "aw_auv7", (+1.18, +1.78, 0.0), (-0.42, +1.56, 0.0), barrel_r=0.068, barrel_frac=0.56)
            b.pop_xform()
        b.add_socket("thruster_pylon_inboard", (+0.60, -2.55, 0.0), (0.0, -1.0, 0.0))

    def build_auv7_fnd_cantilever_mining_bridge_cowl(b: ShipKitBuilder) -> None:
        """14. Bespoke armored forward Mining Bridge cowl strictly ABOVE glazing (100% clear sightlines!)."""
        p = "aw_auv7_sc_ext_"
        # Origin at bridge roof deck base Z = 0.0 -> rises UP (+0.0..+1.25 m) so ZERO geometry intrudes below Z=0!
        cowl_secs = [
            [(-5.20, -4.35, 0.00), (-5.20, +4.35, 0.00), (-5.20, +3.75, 0.84), (-5.20, -3.75, 0.84)],
            [(+0.20, -4.40, 0.00), (+0.20, +4.40, 0.00), (+0.20, +3.70, 0.78), (+0.20, -3.70, 0.78)],
            [(+3.65, -3.75, 0.00), (+3.65, +3.75, 0.00), (+3.65, +3.10, 0.62), (+3.65, -3.10, 0.62)],
            [(+5.25, -2.65, 0.04), (+5.25, +2.65, 0.04), (+5.25, +2.15, 0.36), (+5.25, -2.15, 0.36)],
        ]
        b.loft_sections(cowl_secs, mat=f"{p}armor_light", bucket="heavy")

        # Recessed 0.28 m-deep central bridge roof sensor/conduit canyon + twin battleship-slate shoulders
        b.chamfer_box((-0.65, 0.0, 0.66), (7.60, 2.05, 0.10), cut=0.04, mat=f"{p}recess_iron", bucket="mech")
        for sy in (-1.0, 1.0):
            b.chamfer_box((-0.65, sy * 1.52, 0.88), (7.80, 0.92, 0.28), cut=0.06, mat=f"{p}armor_slate", bucket="plate")
            b.beam((-4.50, sy * 1.06, 1.02), (+3.20, sy * 1.06, 0.86), 0.065, 0.065, f"{p}pipe_copper", bucket="mech")

        # Buried roof pipe manifold (aft) + flush ore-assay phased AESA scanner pad (fwd)
        for py, pmat in ((-0.54, f"{p}pipe_copper"), (0.0, f"{p}pipe_braid"), (+0.54, f"{p}titanium_machined")):
            b.tube((-4.20, py, 0.78), (+0.45, py, 0.74), 0.064, pmat, segs=12, bucket="smooth")
        b.chamfer_box((+1.85, 0.0, 0.74), (2.15, 1.58, 0.08), cut=0.04, mat=f"{p}titanium_machined", bucket="mech")
        b.box((+1.85, 0.0, 0.79), (1.92, 1.36, 0.03), f"{p}radar_dielectric", bucket="fine")

        # Overhanging industrial sunshield visor lip w/ recessed work-flood pods & dual comms aerials!
        b.chamfer_box((+4.85, 0.0, 0.24), (0.96, 5.10, 0.22), cut=0.06, mat=f"{p}armor_dark", bucket="heavy")
        for sy in (-1.0, 1.0):
            b.chamfer_box((+4.65, sy * 2.15, 0.22), (0.48, 0.56, 0.20), cut=0.03, mat=f"{p}armor_slate", bucket="mech")
            b.box((+4.90, sy * 2.15, 0.22), (0.06, 0.42, 0.10), f"{p}emi_flood_cool", bucket="raw")
            b.box((+4.45, sy * 2.85, 0.34), (0.58, 0.14, 0.08), f"{p}emi_slit_amber", bucket="raw")
            # Swept industrial survey comms needles aft of roof brow
            b.chamfer_box((-3.85, sy * 2.45, 0.90), (0.52, 0.24, 0.22), cut=0.03, mat=f"{p}armor_dark", bucket="mech")
            b.tube((-3.85, sy * 2.45, 0.98), (-5.20, sy * 2.65, 2.25), 0.036, f"{p}titanium_machined",
                   segs=12, bucket="smooth", r1=0.012)
        b.add_socket("bridge_cowl_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_auv7_fnd_industrial_ore_conveyor_spine(b: ShipKitBuilder) -> None:
        """15. External armored ore-slurry conduit & maintenance catwalk spine rib bridging split carapace."""
        p = "aw_auv7_sc_ext_"
        # Heavy transverse arched structural tie-gantry rib (Y = -3.80 .. +3.80)
        b.chamfer_box((0.0, 0.0, 0.28), (1.18, 7.40, 0.34), cut=0.08, mat=f"{p}armor_dark", bucket="heavy")
        for sy in (-1.0, 1.0):
            b.chamfer_box((0.0, sy * 3.35, 0.12), (1.42, 0.92, 0.42), cut=0.08, mat=f"{p}armor_slate", bucket="heavy")
            b.beam((0.0, sy * 2.95, 0.02), (0.0, sy * 1.95, 0.34), 0.42, 0.24, f"{p}truss_steel", bucket="mech")
            for bx in (-0.42, +0.42):
                _hex_bolt(b, "aw_auv7", (bx, sy * 3.45, 0.34), r=0.036, h=0.024)

        # Twin pressurized armored ore-slurry transfer conduits w/ oxidized aged-bronze expansion flanges
        for sx in (-0.34, +0.34):
            b.tube((sx, -3.45, 0.54), (sx, +3.45, 0.54), 0.145, f"{p}armor_slate", segs=18, bucket="smooth")
            for cy in (-2.40, -0.95, +0.95, +2.40):
                b.ring((sx, cy, 0.54), 0.205, 0.145, 0.16, f"{p}pipe_copper", segs=18, bucket="mech",
                       rot=(math.pi * 0.5, 0.0, 0.0))

        # Grated center maintenance catwalk bridge, handrail stanchions & tie-down hoist lugs
        b.chamfer_box((0.0, 0.0, 0.50), (0.36, 5.20, 0.06), cut=0.02, mat=f"{p}greeble_trim", bucket="plate")
        for sx in (-0.68, +0.68):
            b.tube((sx, -2.55, 0.70), (sx, +2.55, 0.70), 0.028, f"{p}titanium_machined", segs=10, bucket="smooth")
            for py in (-2.40, -1.20, 0.0, +1.20, +2.40):
                b.box((sx, py, 0.52), (0.05, 0.05, 0.36), f"{p}truss_steel", bucket="fine")
        b.add_socket("spine_rib_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_auv7_fnd_foundry_exhaust_scrubber_stack(b: ShipKitBuilder) -> None:
        """16. Low-profile recessed industrial slag-vent heat baffle & radiator louver bank."""
        p = "aw_auv7_sc_ext_"
        ob = _oct2d(2.60, 1.22, 0.28)
        ot = _oct2d(2.46, 1.12, 0.24)
        it = _oct2d(2.24, 0.94, 0.18)
        b.extrude_poly(ob, 0.036, axis="Z", center=(0.0, 0.0, 0.018), mat=f"{p}recess_iron", bucket="heavy")
        _tapered_collar(b, ob, ot, it, 0.0, 0.32, mat=f"{p}armor_slate", bucket="heavy")

        # Stepped battleship-slate armored slag-vent coaming curbs & central baffle divider
        for sy in (-1.0, 1.0):
            b.chamfer_box((0.0, sy * 1.06, 0.35), (4.68, 0.24, 0.075), cut=0.03, mat=f"{p}armor_dark", bucket="plate")
        b.chamfer_box((0.0, 0.0, 0.24), (4.30, 0.30, 0.18), cut=0.03, mat=f"{p}armor_dark", bucket="mech")

        # 12 Heavy staggered angled industrial slag-heat baffle louvers (2 deep banks)
        for sy in (-0.54, +0.54):
            for i in range(12):
                lx = -1.96 + i * 0.356
                b.box((lx, sy, 0.18), (0.072, 0.72, 0.19), f"{p}truss_steel", bucket="mech",
                      rot=(0.0, math.radians(-30.0), 0.0))

        # Twin recessed cyclone slag-scrubber collector drums + oxidized aged-bronze relief valves & hooded slits!
        for sx in (-1.22, +1.22):
            b.cylinder((sx, 0.0, 0.28), 0.36, 0.32, f"{p}armor_slate", segs=20, bucket="mech")
            b.ring((sx, 0.0, 0.42), 0.40, 0.26, 0.09, f"{p}pipe_copper", segs=20, bucket="mech")
            b.cylinder((sx, 0.0, 0.44), 0.22, 0.06, f"{p}blast_soot", segs=18, bucket="fine")
        b.box((0.0, 0.0, 0.28), (1.36, 0.12, 0.042), f"{p}emi_slit_amber", bucket="raw")
        b.chamfer_box((0.0, 0.0, 0.36), (1.56, 0.38, 0.062), cut=0.03, mat=f"{p}armor_light", bucket="plate")
        b.add_socket("scrubber_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    BESPOKE_BUILDERS: dict[str, Callable[[ShipKitBuilder], None]] = {
        "vdv7_njr_sensor_cheek_scoop": build_vdv7_njr_sensor_cheek_scoop,
        "vdv7_njr_diamond_dorsal_truss_bay": build_vdv7_njr_diamond_dorsal_truss_bay,
        "vdv7_njr_cranked_wingtip_ew_pod": build_vdv7_njr_cranked_wingtip_ew_pod,
        "vdv7_njr_flush_specops_airlock_hatch": build_vdv7_njr_flush_specops_airlock_hatch,
        "vdv7_njr_recessed_dorsal_turret_cap": build_vdv7_njr_recessed_dorsal_turret_cap,
        "vdv7_njr_ventral_drop_ramp_fairing": build_vdv7_njr_ventral_drop_ramp_fairing,
        "vdv7_njr_sawtooth_vector_trough": build_vdv7_njr_sawtooth_vector_trough,
        "vdv7_njr_stealth_wingroot_baffle": build_vdv7_njr_stealth_wingroot_baffle,
        "auv7_fnd_mining_laser_mandible_boom": build_auv7_fnd_mining_laser_mandible_boom,
        "auv7_fnd_split_carapace_refinery_trench": build_auv7_fnd_split_carapace_refinery_trench,
        "auv7_fnd_ore_hopper_silo_pod": build_auv7_fnd_ore_hopper_silo_pod,
        "auv7_fnd_hydraulic_landing_leg_strut": build_auv7_fnd_hydraulic_landing_leg_strut,
        "auv7_fnd_outrigger_quad_thruster_pod": build_auv7_fnd_outrigger_quad_thruster_pod,
        "auv7_fnd_cantilever_mining_bridge_cowl": build_auv7_fnd_cantilever_mining_bridge_cowl,
        "auv7_fnd_industrial_ore_conveyor_spine": build_auv7_fnd_industrial_ore_conveyor_spine,
        "auv7_fnd_foundry_exhaust_scrubber_stack": build_auv7_fnd_foundry_exhaust_scrubber_stack,
    }

    def build_bespoke_part(
        part_id: str,
        mats: dict[str, bpy.types.Material] | None = None,
    ) -> tuple[bpy.types.Object, list[dict[str, Any]]]:
        """Builds a single Nightjar V7 / Foundry V7 bespoke assembly w/ 4K Herringbone-Torus UVs & Coat=0.0."""
        if part_id not in BESPOKE_BUILDERS:
            raise KeyError(f"Unknown Varda/Aurelian Heavy V7 bespoke part_id: {part_id!r}")
        is_nightjar = part_id.startswith("vdv7_")
        slots = VDV7_NJR_SLOTS if is_nightjar else AUV7_FND_SLOTS
        if mats is None:
            mats = build_nightjar_v7_ext_materials() if is_nightjar else build_foundry_v7_ext_materials()
        b = ShipKitBuilder(part_id, slots=slots)
        BESPOKE_BUILDERS[part_id](b)
        obj = b.finish(mats)
        project_herringbone_torus_uvs(
            obj.data,
            uv_per_meter=0.48 if is_nightjar else 0.40,
            cylindrical_wrap=False,
        )
        return obj, b.sockets

    def get_varda_aurelian_heavy_bespoke_part_mesh(
        part_id: str,
        mats: dict[str, bpy.types.Material],
        cache: dict[str, bpy.types.Mesh],
        prefix: str = "vahv7",
    ) -> bpy.types.Mesh:
        """Caches & returns a single bespoke Nightjar/Foundry V7 mesh datablock for zero-overhead instancing."""
        key = f"{prefix}__{part_id}"
        cached = cache.get(key)
        if cached is not None:
            return cached
        obj, _sockets = build_bespoke_part(part_id, mats=mats)
        mesh = obj.data
        mesh.name = key
        mesh.use_fake_user = True
        bpy.data.objects.remove(obj, do_unlink=True)
        cache[key] = mesh
        return mesh

    def build_and_export_varda_aurelian_heavy_v7_bespoke_kit(
        out_dir: str = VARDA_AURELIAN_HEAVY_V7_EXT_OUT_DIR,
        mats: dict[str, bpy.types.Material] | None = None,
        keep_meshes: bool = False,
        only_prefix: str | None = None,
    ) -> tuple[dict[str, Any], dict[str, bpy.types.Mesh]]:
        """Builds & exports all 16 bespoke Nightjar V7 + Foundry V7 exterior assemblies to GLB + manifest."""
        os.makedirs(out_dir, exist_ok=True)
        full_mats = dict(build_varda_aurelian_heavy_v7_ext_materials())
        for _m in full_mats.values():
            _m.use_fake_user = True
        if mats is not None:
            # Refresh caller dict in-place so recreating materials by name never leaves stale StructRNA refs!
            for _k in list(mats.keys()):
                if _k in full_mats:
                    mats[_k] = full_mats[_k]
                else:
                    full_mats[_k] = mats[_k]

        manifest_parts: dict[str, Any] = {}
        mesh_cache: dict[str, bpy.types.Mesh] = {}
        total_tris = 0

        for part_id in BESPOKE_PART_ORDER:
            is_nightjar = part_id.startswith("vdv7_")
            part_mats = {
                k: v for k, v in full_mats.items()
                if k.startswith("va_vdv7_" if is_nightjar else "aw_auv7_")
            }
            obj, sockets = build_bespoke_part(part_id, mats=part_mats)
            glb_path = os.path.join(out_dir, f"{part_id}.glb")
            export_ship_glb(obj, glb_path)
            glb_info = inspect_glb_materials(glb_path)

            me = obj.data
            me.calc_loop_triangles()
            tris = len(me.loop_triangles)
            total_tris += tris
            xs = [v.co.x for v in me.vertices] or [0.0]
            ys = [v.co.y for v in me.vertices] or [0.0]
            zs = [v.co.z for v in me.vertices] or [0.0]

            spec = BESPOKE_KIT_SPECS[part_id]
            manifest_parts[part_id] = {
                "id": part_id,
                "file": f"{part_id}.glb",
                "ship_class": spec["ship_class"],
                "manufacturer": spec["manufacturer"],
                "category": spec["category"],
                "mount_mode": spec["mount_mode"],
                "desc": spec["desc"],
                "tris": tris,
                "verts": len(me.vertices),
                "bbox_min": [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)],
                "bbox_max": [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)],
                "sockets": sockets,
                "glb": glb_info,
            }

            keep_this = keep_meshes and (only_prefix is None or part_id.startswith(only_prefix))
            if keep_this:
                me.use_fake_user = True
                cache_prefix = "njr7" if is_nightjar else "fnd7"
                mesh_cache[f"{cache_prefix}__{part_id}"] = me
                bpy.data.objects.remove(obj, do_unlink=True)
            else:
                bpy.data.objects.remove(obj, do_unlink=True)
                if me.users == 0:
                    bpy.data.meshes.remove(me)

        cc_audit = {
            "checked_bsdf": sum(
                1 for m in full_mats.values() if m.use_nodes and m.node_tree
                for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"
            ),
            "clearcoat_violations": [
                f"{nm}: Coat Weight={inp.default_value}"
                for nm, m in full_mats.items() if m.use_nodes and m.node_tree
                for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"
                for inp in [n.inputs.get("Coat Weight") or n.inputs.get("Clearcoat")]
                if inp is not None and float(inp.default_value) > 1e-5
            ],
        }
        cc_audit["zero_clearcoat_pass"] = len(cc_audit["clearcoat_violations"]) == 0
        if not cc_audit["zero_clearcoat_pass"]:
            raise RuntimeError(f"Varda/Aurelian Heavy V7 bespoke kit clearcoat audit FAILED: {cc_audit}")

        manifest = {
            "kit_name": "varda_aurelian_heavy_v7_ext",
            "manufacturers": ["Varda Aerospace", "Aurelian Works"],
            "version": "v7.0_bespoke_nightjar_foundry_exterior_kit",
            "part_count": len(manifest_parts),
            "nightjar_part_count": len(NIGHTJAR_BESPOKE_PARTS),
            "foundry_part_count": len(FOUNDRY_BESPOKE_PARTS),
            "total_tris": total_tris,
            "uv_projection": "herringbone_torus_4k_conformed",
            "clearcoat_audit": cc_audit,
            "parts": manifest_parts,
        }
        man_path = os.path.join(out_dir, "varda_aurelian_heavy_v7_ext_manifest.json")
        with open(man_path, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        print(
            f"[varda_aurelian_heavy_v7_bespoke_kit] EXPORTED {len(manifest_parts)} bespoke GLBs ({total_tris:,d} tris) "
            f"| clearcoat_pass={cc_audit['zero_clearcoat_pass']} -> {out_dir}",
            flush=True,
        )
        return manifest, mesh_cache

    # Re-export shared V7 inspection studio, UV & zero-clearcoat helpers for Nightjar V7 & Foundry V7
    __STUDIO_EXPORTS = (
        add_v7_area,
        add_v7_camera,
        add_v7_daylight_tarmac,
        add_v7_orbital_horizon,
        add_v7_point,
        add_v7_sun,
        cleanup_lights_and_cams,
        cleanup_props,
        compose_2up_clean_split,
        compose_6up_inspection_sheet,
        configure_v7_cycles_agx,
        enforce_and_audit_zero_clearcoat_objs,
        enforce_zero_clearcoat_material,
        project_herringbone_torus_uvs,
        render_to_rgb_u8,
        set_v7_daylight_sky,
        set_v7_interior_world,
    )

    def _parse_kit_args() -> argparse.Namespace:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
        ap = argparse.ArgumentParser(description="Export all 16 Varda/Aurelian Heavy V7 bespoke exterior GLBs")
        ap.add_argument("--out-dir", default=VARDA_AURELIAN_HEAVY_V7_EXT_OUT_DIR)
        return ap.parse_args(argv)

    def main() -> int:
        t0 = time.time()
        args = _parse_kit_args()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        build_and_export_varda_aurelian_heavy_v7_bespoke_kit(out_dir=args.out_dir, keep_meshes=False)
        print(f"[varda_aurelian_heavy_v7_bespoke_kit] COMPLETE in {time.time() - t0:.1f}s!", flush=True)
        return 0


if __name__ == "__main__":
    if not _HAS_BLENDER:
        print(
            "Run varda_aurelian_heavy_v7_bespoke_kit.py inside AWS Blender 5.2 via Tools/cloud_gpu.py!",
            file=sys.stderr,
        )
        raise SystemExit(2)
    raise SystemExit(main())
