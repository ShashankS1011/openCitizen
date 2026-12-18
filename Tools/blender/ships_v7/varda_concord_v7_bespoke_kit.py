#!/usr/bin/env python3
"""Varda Aerospace & Concord Naval Yards V7 Bespoke Exterior Kit (`varda_concord_v7_ext`).

Replaces generic procedurally stamped `sc_ext_*` boxes with 16 hand-sculpted, ship-tailored,
hull-conformed exterior sub-assemblies split cleanly into:
  - 8 Shrike V7 Varda Stealth Interceptor assemblies (`vdv7_shr_*`)
  - 8 Bastion V7 Concord 155 m Capital Carrier assemblies (`cdv7_bst_*`)

Exported back into `SourceAssets/generated/ship_kits/varda_concord_v7_ext/` alongside
`varda_concord_v7_ext_manifest.json` to organically expand SpaceGame's bespoke V7 ship library!

Design & Material Laws:
  - Strict ZERO clearcoat (`Coat Weight = 0.0`, `Clearcoat = 0.0`, `Sheen Weight = 0.0`)
  - Dead-matte realistic military aerospace metal (`Roughness 0.55-0.80`)
  - ZERO bright toy orange/amber, ZERO muddy olive camo
  - 4K Star-Citizen Herringbone-Torus UV projection (`project_herringbone_torus_uvs`)
  - 100% deterministic UE 5.8 Material Instance resolution via `import_modular_kits.py`
  - Reuses `project_herringbone_torus_uvs()`, zero-clearcoat audit & 6-angle Cycles OptiX studio
    helpers from `tessel_v7_bespoke_kit.py`!

Usage (AWS NVIDIA L4 GPU via Tools/cloud_gpu.py — NEVER local Mac Blender):
    python3 Tools/cloud_gpu.py blender Tools/blender/ships_v7/varda_concord_v7_bespoke_kit.py \
      --sync-in SourceAssets/generated/ship_textures \
      --sync-out SourceAssets/generated/ship_kits/varda_concord_v7_ext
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


VARDA_CONCORD_V7_EXT_OUT_DIR = os.path.join(
    PROJECT, "SourceAssets", "generated", "ship_kits", "varda_concord_v7_ext"
)
VARDA_CONCORD_V7_EXT_MANIFEST_PATH = os.path.join(
    VARDA_CONCORD_V7_EXT_OUT_DIR, "varda_concord_v7_ext_manifest.json"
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

# 20 Canonical Varda Stealth V7 Exterior Slots (`vdv7_sc_ext_*`) +
# 20 Canonical Concord Capital V7 Exterior Slots (`cdv7_sc_ext_*`).
# Distinct faction prefixes prevent Blender datablock collisions when exporting all 16 parts
# together AND ensure `import_modular_kits.resolve_material_instance_path()` binds 4K Star-Citizen
# Herringbone-Torus MIs with 0 unmapped, 0 toy orange, 0 olive camo!
VDV7_SLOTS: list[str] = [f"vdv7_sc_ext_{s}" for s in _SLOT_SUFFIXES]
CDV7_SLOTS: list[str] = [f"cdv7_sc_ext_{s}" for s in _SLOT_SUFFIXES]
VCV7_SLOTS: list[str] = list(VDV7_SLOTS) + list(CDV7_SLOTS)

# Offline-auditable metadata for all 16 bespoke ship-specific Varda & Concord V7 assemblies
BESPOKE_KIT_SPECS: dict[str, dict[str, Any]] = {
    # --- GROUP A: SHRIKE V7 VARDA STEALTH INTERCEPTOR ASSEMBLIES (8 PARTS) ---
    "vdv7_shr_sawtooth_mandible_intake": {
        "ship_class": "shrike_v7",
        "manufacturer": "Varda Aerospace",
        "category": "shrike_mandible_intake",
        "mount_mode": "hull_conformed",
        "dims": (2.55, 0.96, 0.62),
        "desc": "Sawtooth radar-baffled split-mandible intake scoop conformed to Shrike's 28-deg sweep w/ S-duct vanes",
    },
    "vdv7_shr_faceted_chin_cannon_bay": {
        "ship_class": "shrike_v7",
        "manufacturer": "Varda Aerospace",
        "category": "shrike_chin_weapon",
        "mount_mode": "recessed",
        "dims": (3.15, 0.64, 0.34),
        "desc": "Flush recessed stealth chin autocannon fairing w/ sawtooth muzzle blast deflectors & twin rotary clusters",
    },
    "vdv7_shr_hinged_s1_maintenance_deck": {
        "ship_class": "shrike_v7",
        "manufacturer": "Varda Aerospace",
        "category": "shrike_s1_service",
        "mount_mode": "recessed",
        "dims": (2.60, 0.92, 0.16),
        "desc": "Flush hinged avionics/S1 service hatch deck w/ micro-latch cam locks, twin hinges & recessed cooling gills",
    },
    "vdv7_shr_sawtooth_spine_louver_trough": {
        "ship_class": "shrike_v7",
        "manufacturer": "Varda Aerospace",
        "category": "shrike_dorsal_thermal",
        "mount_mode": "recessed",
        "dims": (2.85, 0.86, 0.18),
        "desc": "Recessed stealth dorsal radar-absorbent heat-dissipation louver trough w/ sawtooth RAM lips & cryo headers",
    },
    "vdv7_shr_chined_wingroot_strake": {
        "ship_class": "shrike_v7",
        "manufacturer": "Varda Aerospace",
        "category": "shrike_wingroot_aero",
        "mount_mode": "hull_conformed",
        "dims": (3.20, 1.05, 0.36),
        "desc": "Compound-faceted stealth chine-blend wingroot strake w/ titanium leading edge & flush formation nav-slit",
    },
    "vdv7_shr_recessed_elevon_actuator_pod": {
        "ship_class": "shrike_v7",
        "manufacturer": "Varda Aerospace",
        "category": "shrike_wing_aero",
        "mount_mode": "hull_conformed",
        "dims": (1.28, 0.30, 0.13),
        "desc": "Razor-thin buried wing-trailing stealth elevon actuator housing w/ recessed chrome hydraulic pushrod",
    },
    "vdv7_shr_stealth_2d_vector_nozzle": {
        "ship_class": "shrike_v7",
        "manufacturer": "Varda Aerospace",
        "category": "shrike_aft_propulsion",
        "mount_mode": "hull_conformed",
        "dims": (2.10, 1.18, 0.78),
        "desc": "Sawtooth F-22/Eclipse 2D thrust-vectoring rectangular stealth exhaust shroud w/ serrated heat-blued lips",
    },
    "vdv7_shr_dorsal_sensor_eots_prism": {
        "ship_class": "shrike_v7",
        "manufacturer": "Varda Aerospace",
        "category": "shrike_bow_sensor",
        "mount_mode": "recessed",
        "dims": (0.86, 0.56, 0.18),
        "desc": "Faceted sapphire-framed electro-optical targeting prism recessed cleanly into Shrike's nose chine",
    },
    # --- GROUP B: BASTION V7 CONCORD 155M CAPITAL CARRIER ASSEMBLIES (8 PARTS) ---
    "cdv7_bst_prow_heavy_turret_barbette": {
        "ship_class": "bastion_v7",
        "manufacturer": "Concord Naval Yards",
        "category": "bastion_prow_artillery",
        "mount_mode": "recessed",
        "dims": (7.60, 7.60, 2.35),
        "desc": "Sunken armored capital-grade twin electromagnetic railgun barbette nested into bow deck recesses",
    },
    "cdv7_bst_flightdeck_recessed_catapult_trench": {
        "ship_class": "bastion_v7",
        "manufacturer": "Concord Naval Yards",
        "category": "bastion_flightdeck",
        "mount_mode": "recessed",
        "dims": (16.40, 3.10, 0.54),
        "desc": "Longitudinal recessed electromagnetic catapult & deck service channel w/ deck ribs & flush arrestor hooks",
    },
    "cdv7_bst_starboard_bridge_island_tier": {
        "ship_class": "bastion_v7",
        "manufacturer": "Concord Naval Yards",
        "category": "bastion_bridge_island",
        "mount_mode": "hull_conformed",
        "dims": (15.80, 9.60, 5.20),
        "desc": "Bespoke armored sloped Polaris/Idris-style capital bridge island tier w/ armored brow & view slits",
    },
    "cdv7_bst_flank_ciws_casemate_gallery": {
        "ship_class": "bastion_v7",
        "manufacturer": "Concord Naval Yards",
        "category": "bastion_flank_defense",
        "mount_mode": "recessed",
        "dims": (6.40, 3.10, 2.20),
        "desc": "Recessed sloped hull-flank point-defense CIWS gallery w/ rotary cannon turret & countermeasure bank",
    },
    "cdv7_bst_broadside_hangar_blast_portal": {
        "ship_class": "bastion_v7",
        "manufacturer": "Concord Naval Yards",
        "category": "bastion_hangar_portal",
        "mount_mode": "recessed",
        "dims": (16.20, 3.40, 4.90),
        "desc": "Armored capital hangar bay door collar w/ recessed blast shutters, guide lights & docking tractor rails",
    },
    "cdv7_bst_dorsal_radiator_spine_bay": {
        "ship_class": "bastion_v7",
        "manufacturer": "Concord Naval Yards",
        "category": "bastion_reactor_radiator",
        "mount_mode": "recessed",
        "dims": (9.80, 5.40, 0.56),
        "desc": "Deep 0.55m recessed capital reactor radiator & Warren-truss cooling canyon w/ flush armored coaming",
    },
    "cdv7_bst_stern_hex_drive_cowling": {
        "ship_class": "bastion_v7",
        "manufacturer": "Concord Naval Yards",
        "category": "bastion_stern_propulsion",
        "mount_mode": "hull_conformed",
        "dims": (13.60, 8.20, 6.40),
        "desc": "Sculpted beveled heavy armor cowling framing Bastion's 6-engine capital thruster cluster w/ heat baffles",
    },
    "cdv7_bst_armored_comms_cic_array": {
        "ship_class": "bastion_v7",
        "manufacturer": "Concord Naval Yards",
        "category": "bastion_cic_comms",
        "mount_mode": "hull_conformed",
        "dims": (8.60, 6.80, 5.10),
        "desc": "Low-profile armored fleet CIC phased-array radar & directional comms mast w/ swept ECM whips",
    },
}

BESPOKE_PART_ORDER: list[str] = list(BESPOKE_KIT_SPECS.keys())
SHRIKE_BESPOKE_PARTS: list[str] = [
    k for k, v in BESPOKE_KIT_SPECS.items() if v["ship_class"] == "shrike_v7"
]
BASTION_BESPOKE_PARTS: list[str] = [
    k for k, v in BESPOKE_KIT_SPECS.items() if v["ship_class"] == "bastion_v7"
]

BESPOKE_KIT_CONTRACT: dict[str, Any] = {
    "kit_name": "varda_concord_v7_ext",
    "manufacturers": ["Varda Aerospace", "Concord Naval Yards"],
    "part_count": len(BESPOKE_PART_ORDER),
    "shrike_part_count": len(SHRIKE_BESPOKE_PARTS),
    "bastion_part_count": len(BASTION_BESPOKE_PARTS),
    "coat_weight": 0.0,
    "roughness_range": [0.55, 0.80],
    "uv_projection": "herringbone_torus_4k_conformed",
    "out_dir_rel": "SourceAssets/generated/ship_kits/varda_concord_v7_ext",
}


def get_v7_bespoke_kit_material_slots() -> list[str]:
    """Returns all 40 canonical GLB material slot names emitted by varda_concord_v7_ext."""
    return list(VCV7_SLOTS)


def get_varda_v7_kit_material_slots() -> list[str]:
    """Returns the 20 canonical Varda Stealth V7 kit slots (`vdv7_sc_ext_*`)."""
    return list(VDV7_SLOTS)


def get_concord_v7_kit_material_slots() -> list[str]:
    """Returns the 20 canonical Concord Capital V7 kit slots (`cdv7_sc_ext_*`)."""
    return list(CDV7_SLOTS)


# ---------------------------------------------------------------------------
# Blender 5.2 Runtime Implementation (Shaders, 16 Bespoke Parts & Warship Sky)
# ---------------------------------------------------------------------------
if _HAS_BLENDER:

    def _build_faction_v7_materials(
        prefix: str,
        *,
        uv_scale: float,
        dark_tint: tuple[float, float, float],
        slate_tint: tuple[float, float, float],
        light_tint: tuple[float, float, float],
        blue_tint: tuple[float, float, float],
        trim_tint: tuple[float, float, float],
        panel_normal_strength: float,
        ao_strength: float,
        soot_level: float = 0.42,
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
                rough_min=0.58, rough_max=0.78, metallic_scale=0.82, metallic_bias=0.06,
                specular=0.28, normal_strength=panel_normal_strength * 0.88, ao_strength=ao_strength * 0.90,
                edge_wear=0.16, micro_bump=0.045,
            ),
            f"{p}armor_stripe_blue": make_sc_4k_panel_material(
                f"{p}armor_stripe_blue", "sc_hull_panel_light_4k",
                tint=blue_tint, uv_scale=uv_scale * 1.12,
                rough_min=0.60, rough_max=0.78, metallic_scale=0.45, metallic_bias=0.02,
                specular=0.25, normal_strength=panel_normal_strength * 0.80, ao_strength=ao_strength,
                edge_wear=0.18, micro_bump=0.04,
            ),
            f"{p}greeble_trim": make_sc_4k_panel_material(
                f"{p}greeble_trim", "sc_hull_greeble_trim_4k",
                tint=trim_tint, uv_scale=uv_scale * 1.35,
                rough_min=0.58, rough_max=0.80, metallic_scale=0.84, metallic_bias=0.06,
                specular=0.28, normal_strength=0.96, ao_strength=0.54,
                edge_wear=0.20, micro_bump=0.06,
            ),
            f"{p}recess_iron": _make_solid_aerospace_metal(
                f"{p}recess_iron", (0.044, 0.050, 0.060),
                metallic=0.54, rough_min=0.68, rough_max=0.84, specular=0.23,
                ao_strength=0.64, edge_wear=0.08, noise_scale=16.0, bump_strength=0.08,
            ),
            f"{p}truss_steel": _make_solid_aerospace_metal(
                f"{p}truss_steel", (0.135, 0.150, 0.172),
                metallic=0.78, rough_min=0.56, rough_max=0.72, specular=0.31,
                ao_strength=0.56, edge_wear=0.22, noise_scale=22.0, bump_strength=0.08,
            ),
            f"{p}titanium_machined": _make_solid_aerospace_metal(
                f"{p}titanium_machined", (0.46, 0.50, 0.55),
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
                f"{p}pipe_copper", (0.44, 0.25, 0.14),
                metallic=0.82, rough_min=0.46, rough_max=0.62, specular=0.34,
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
            f"{p}emi_ion_blue": _make_jewel_emissive(f"{p}emi_ion_blue", (0.18, 0.64, 1.00), strength=7.4),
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

    def build_varda_v7_ext_materials(
        uv_scale: float = 0.36,
        panel_normal_strength: float = 0.88,
        ao_strength: float = 0.52,
    ) -> dict[str, bpy.types.Material]:
        """Builds the 20 Have-Glass V dead-matte Varda Stealth V7 PBR shaders (Coat = 0.0!)."""
        return _build_faction_v7_materials(
            "vdv7",
            uv_scale=uv_scale,
            dark_tint=(0.24, 0.27, 0.33),
            slate_tint=(0.44, 0.49, 0.57),
            light_tint=(0.54, 0.59, 0.66),
            blue_tint=(0.16, 0.28, 0.44),
            trim_tint=(0.28, 0.31, 0.37),
            panel_normal_strength=panel_normal_strength,
            ao_strength=ao_strength,
            soot_level=0.48,
        )

    def build_concord_v7_ext_materials(
        uv_scale: float = 0.195,
        panel_normal_strength: float = 0.84,
        ao_strength: float = 0.50,
    ) -> dict[str, bpy.types.Material]:
        """Builds the 20 Concord Naval Capital V7 PBR shaders (~10.2 m warship scale, Coat = 0.0!)."""
        return _build_faction_v7_materials(
            "cdv7",
            uv_scale=uv_scale,
            dark_tint=(0.50, 0.55, 0.62),
            slate_tint=(0.74, 0.80, 0.87),
            light_tint=(0.74, 0.78, 0.83),
            blue_tint=(0.22, 0.36, 0.52),
            trim_tint=(0.46, 0.50, 0.57),
            panel_normal_strength=panel_normal_strength,
            ao_strength=ao_strength,
            soot_level=0.40,
        )

    def build_varda_concord_v7_ext_materials() -> dict[str, bpy.types.Material]:
        """Builds all 40 Varda + Concord V7 bespoke kit shaders together with zero collisions."""
        mats: dict[str, bpy.types.Material] = {}
        mats.update(build_varda_v7_ext_materials())
        mats.update(build_concord_v7_ext_materials())
        return mats

    # -----------------------------------------------------------------------
    # Sculpting Sub-Helpers (Compound Bevels, Sawtooth RAM Edges & Pistons!)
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
        bed_z: float = 0.022,
    ) -> None:
        sec0 = [(x, y, z0) for x, y in ob]
        sec1 = [(x, y, z1) for x, y in ot]
        sec2 = [(x, y, z1) for x, y in it]
        sec3 = [(x, y, z0 + bed_z) for x, y in it]
        b.loft_sections(
            [sec0, sec1, sec2, sec3], mat=mat, bucket=bucket, cap_start=False, cap_end=False, closed_ring=True
        )

    def _hex_bolt(
        b: ShipKitBuilder,
        prefix: str,
        pos: tuple[float, float, float],
        r: float = 0.015,
        h: float = 0.012,
    ) -> None:
        p = f"{prefix}_sc_ext_"
        b.push_tr(pos, (0.0, 0.0, 0.0))
        b.cylinder((0.0, 0.0, h * 0.25), r * 1.38, h * 0.5, f"{p}recess_iron", segs=12, bucket="fine")
        b.cylinder((0.0, 0.0, h * 0.65), r, h * 0.70, f"{p}titanium_machined", segs=6, bucket="fine")
        b.pop_xform()

    def _vc_piston(
        b: ShipKitBuilder,
        prefix: str,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        barrel_r: float = 0.030,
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
            tuple(vm - u * (barrel_r * 1.1)),
            tuple(vm + u * (barrel_r * 0.5)),
            barrel_r * 1.22,
            f"{p}titanium_machined",
            segs=14,
            bucket="mech",
        )
        b.tube(tuple(vm), tuple(v1), barrel_r * 0.54, f"{p}chrome_piston", segs=14, bucket="smooth")
        for ep in (v0, v1):
            b.sphere(tuple(ep), barrel_r * 0.90, f"{p}titanium_machined", u_segs=12, v_segs=10, bucket="smooth")

    def _vc_hinge_knuckle(
        b: ShipKitBuilder,
        prefix: str,
        pos: tuple[float, float, float],
        width: float = 0.14,
        r: float = 0.020,
    ) -> None:
        p = f"{prefix}_sc_ext_"
        b.push_tr(pos, (0.0, 0.0, 0.0))
        b.box((0.0, 0.0, 0.0), (width, r * 2.2, r * 1.5), f"{p}truss_steel", bucket="mech")
        b.cylinder(
            (0.0, 0.0, r * 0.6), r, width * 1.08, f"{p}titanium_machined",
            segs=14, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0),
        )
        b.cylinder(
            (0.0, 0.0, r * 0.6), r * 0.55, width * 1.22, f"{p}chrome_piston",
            segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0),
        )
        b.pop_xform()

    # =======================================================================
    # GROUP A: 8 SHRIKE V7 VARDA STEALTH INTERCEPTOR ASSEMBLIES (`vdv7_shr_*`)
    # =======================================================================

    def build_vdv7_shr_sawtooth_mandible_intake(b: ShipKitBuilder) -> None:
        """1. Sawtooth radar-baffled split-mandible intake scoop conformed to Shrike's 28-deg sweep."""
        p = "vdv7_sc_ext_"
        # 28-deg forward-raked caretaker diamond/caret stealth intake shroud (X = +1.28 fwd -> -1.26 aft)
        cowl_secs = [
            [(+1.28, -0.42, 0.56), (+0.82, +0.46, 0.48), (+0.48, +0.48, 0.04), (+0.86, -0.44, 0.02)],
            [(+0.20, -0.46, 0.60), (+0.20, +0.48, 0.54), (+0.20, +0.48, 0.02), (+0.20, -0.46, 0.00)],
            [(-1.26, -0.48, 0.62), (-1.26, +0.46, 0.56), (-1.26, +0.44, 0.00), (-1.26, -0.48, 0.00)],
        ]
        b.loft_sections(cowl_secs, mat=f"{p}armor_dark", bucket="heavy", cap_start=False, cap_end=True)

        # Sawtooth stepped RAM upper roof armor tile + brushed-titanium caret lip edge
        b.loft_sections([
            [(+1.14, -0.36, 0.57), (+0.74, +0.40, 0.49), (+0.74, +0.34, 0.55), (+1.14, -0.30, 0.63)],
            [(-1.18, -0.42, 0.62), (-1.18, +0.40, 0.56), (-1.18, +0.34, 0.62), (-1.18, -0.36, 0.67)],
        ], mat=f"{p}armor_slate", bucket="plate")
        b.beam((+1.28, -0.42, 0.56), (+0.82, +0.46, 0.48), 0.042, 0.056, f"{p}titanium_machined", bucket="mech")
        b.beam((+0.82, +0.46, 0.48), (+0.48, +0.48, 0.04), 0.038, 0.052, f"{p}titanium_machined", bucket="mech")
        b.beam((+0.48, +0.48, 0.04), (+0.86, -0.44, 0.02), 0.036, 0.048, f"{p}titanium_machined", bucket="mech")
        b.beam((+0.86, -0.44, 0.02), (+1.28, -0.42, 0.56), 0.038, 0.052, f"{p}titanium_machined", bucket="mech")

        # Deep radar-baffled S-duct dark intake cavity + angled DSI diverter ramp + 5 serrated vanes
        b.box((-0.10, 0.0, 0.30), (1.36, 0.78, 0.48), f"{p}recess_iron", bucket="mech")
        b.chamfer_box((+0.44, -0.14, 0.30), (0.82, 0.055, 0.46), cut=0.015, mat=f"{p}armor_dark", bucket="mech",
                      rot=(0.0, 0.0, math.radians(-14.0)))
        for vi in range(5):
            vz = 0.12 + vi * 0.095
            vx = 0.48 + (vz - 0.12) * 0.52
            b.box((vx, 0.02, vz), (0.46, 0.74, 0.024), f"{p}truss_steel", bucket="mech",
                  rot=(0.0, math.radians(-18.0), math.radians(-10.0)))

        # Flush boundary-layer bleed louver gills + muted Polaris steel-blue chevron band on outboard flank
        b.chamfer_box((-0.34, +0.47, 0.40), (1.06, 0.042, 0.10), cut=0.014, mat=f"{p}armor_stripe_blue", bucket="fine")
        for bi in range(5):
            b.box((-0.88 + bi * 0.21, +0.472, 0.21), (0.12, 0.035, 0.12), f"{p}recess_iron", bucket="fine",
                  rot=(0.0, 0.0, math.radians(-28.0)))
        # Sawtooth serrated aft root blend trim
        for si in range(3):
            b.chamfer_box((-1.18, -0.26 + si * 0.26, 0.61), (0.24, 0.18, 0.026), cut=0.02,
                          mat=f"{p}armor_light", bucket="fine", rot=(0.0, 0.0, math.radians(45.0)))
        b.add_socket("intake_root", (0.0, -0.46, 0.30), (0.0, -1.0, 0.0))

    def build_vdv7_shr_faceted_chin_cannon_bay(b: ShipKitBuilder) -> None:
        """2. Flush recessed stealth chin autocannon fairing w/ muzzle blast deflectors."""
        p = "vdv7_sc_ext_"
        # Compound-faceted stealth chin fairing housing (X = -1.15 aft -> +0.85 fwd, barrels reach +1.98)
        bay_secs = [
            [(-1.15, -0.32, 0.02), (-1.15, +0.32, 0.02), (-1.15, +0.26, 0.30), (-1.15, -0.26, 0.30)],
            [(+0.20, -0.30, 0.03), (+0.20, +0.30, 0.03), (+0.20, +0.24, 0.32), (+0.20, -0.24, 0.32)],
            [(+0.88, -0.22, 0.08), (+0.88, +0.22, 0.08), (+0.88, +0.16, 0.26), (+0.88, -0.16, 0.26)],
        ]
        b.loft_sections(bay_secs, mat=f"{p}armor_dark", bucket="heavy")

        # Sawtooth top blast-deflector shroud deck + recessed heat louvers
        b.chamfer_box((-0.18, 0.0, 0.31), (1.72, 0.42, 0.055), cut=0.025, mat=f"{p}armor_slate", bucket="plate")
        b.box((+0.12, 0.0, 0.33), (0.86, 0.24, 0.030), f"{p}recess_iron", bucket="mech")
        for li in range(7):
            b.box((-0.24 + li * 0.12, 0.0, 0.34), (0.035, 0.22, 0.020), f"{p}truss_steel", bucket="fine",
                  rot=(0.0, math.radians(-28.0), 0.0))

        # Sunken weapon bay trough + serrated blast-deflector cheek lips
        b.box((-0.10, 0.0, 0.15), (1.66, 0.40, 0.20), f"{p}recess_iron", bucket="mech")
        for sy in (-1.0, 1.0):
            b.chamfer_box((+0.55, sy * 0.24, 0.16), (0.76, 0.055, 0.14), cut=0.015, mat=f"{p}titanium_machined",
                          bucket="mech", rot=(0.0, 0.0, sy * math.radians(-6.0)))
            _vc_piston(b, "vdv7", (-0.82, sy * 0.18, 0.14), (+0.28, sy * 0.16, 0.14), barrel_r=0.018, barrel_frac=0.58)

        # Twin-cluster 4-barrel recessed stealth rotary autocannons + stabilizer rings + soot muzzle brakes
        for sy_g in (-0.115, +0.115):
            b.cylinder((+0.96, sy_g, 0.14), 0.022, 1.98, f"{p}titanium_machined", segs=12, bucket="smooth",
                       rot=(0.0, math.pi * 0.5, 0.0))
            for bi in range(4):
                ba = bi * (math.pi * 0.5) + math.pi * 0.25
                by = sy_g + math.cos(ba) * 0.038
                bz = 0.14 + math.sin(ba) * 0.038
                b.cylinder((+1.00, by, bz), 0.015, 2.04,
                           f"{p}titanium_heatblued" if bi % 2 else f"{p}titanium_machined",
                           segs=10, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            for cx in (+0.48, +1.02, +1.56, +1.90):
                b.ring((cx, sy_g, 0.14), 0.068, 0.030, 0.048, f"{p}titanium_machined", segs=16, bucket="mech",
                       rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((+1.98, sy_g, 0.14), 0.064, 0.10, f"{p}blast_soot", segs=14, bucket="mech",
                       rot=(0.0, math.pi * 0.5, 0.0))
        b.add_socket("chin_bay_top", (0.0, 0.0, 0.32), (0.0, 0.0, 1.0))

    def build_vdv7_shr_hinged_s1_maintenance_deck(b: ShipKitBuilder) -> None:
        """3. Flush hinged avionics/S1 service hatch deck w/ micro-latch cam locks & recessed cooling gills."""
        p = "vdv7_sc_ext_"
        ob = _oct2d(1.30, 0.46, 0.16)
        ot = _oct2d(1.22, 0.40, 0.14)
        it = _oct2d(1.08, 0.32, 0.10)
        b.extrude_poly(ob, 0.022, axis="Z", center=(0.0, 0.0, 0.011), mat=f"{p}recess_iron", bucket="plate")
        _tapered_collar(b, ob, ot, it, 0.0, 0.11, mat=f"{p}armor_dark", bucket="plate")

        # Recessed avionics deck sub-ribs + dual cryo-coolant & braided data harnesses
        for xi in range(-3, 4):
            b.box((xi * 0.32, 0.0, 0.036), (0.038, 0.62, 0.042), f"{p}truss_steel", bucket="mech")
        b.tube((-1.02, -0.18, 0.066), (+1.02, -0.18, 0.066), 0.022, f"{p}pipe_copper", segs=12, bucket="smooth")
        b.tube((-1.02, +0.18, 0.066), (+1.02, +0.18, 0.066), 0.024, f"{p}pipe_braid", segs=12, bucket="smooth")

        # 3 Interlocking flush stealth S1 access hatch plates w/ sawtooth parting seams & cooling gills
        for hx, hw, hmat in ((-0.74, 0.70, f"{p}armor_slate"), (0.0, 0.72, f"{p}armor_light"), (+0.74, 0.70, f"{p}armor_slate")):
            b.chamfer_box((hx, 0.0, 0.115), (hw, 0.66, 0.036), cut=0.025, mat=hmat, bucket="plate")
            # Recessed micro-latch cam pockets along inboard edge
            for lx in (hx - hw * 0.30, hx + hw * 0.30):
                b.box((lx, -0.24, 0.132), (0.075, 0.045, 0.014), f"{p}recess_iron", bucket="fine")
                b.box((lx, -0.24, 0.136), (0.052, 0.018, 0.010), f"{p}titanium_machined", bucket="fine")
                _hex_bolt(b, "vdv7", (lx, +0.26, 0.134), r=0.010, h=0.008)

        # Recessed aft cooling gills integrated flush into aft hatch panel
        b.box((-0.74, +0.02, 0.125), (0.48, 0.28, 0.028), f"{p}recess_iron", bucket="mech")
        for gi in range(6):
            b.box((-0.94 + gi * 0.08, +0.02, 0.130), (0.026, 0.24, 0.020), f"{p}truss_steel", bucket="fine",
                  rot=(0.0, math.radians(-26.0), 0.0))

        # Twin precision external hinge knuckles along outboard hinge spine + hooded status micro-slit
        for hx in (-0.88, -0.28, +0.28, +0.88):
            _vc_hinge_knuckle(b, "vdv7", (hx, +0.36, 0.112), width=0.12, r=0.016)
        b.chamfer_box((+0.74, -0.34, 0.118), (0.58, 0.06, 0.026), cut=0.01, mat=f"{p}armor_stripe_blue", bucket="fine")
        b.box((+0.74, 0.0, 0.118), (0.36, 0.032, 0.016), f"{p}emi_slit_amber", bucket="raw")
        b.chamfer_box((+0.74, 0.0, 0.140), (0.44, 0.10, 0.024), cut=0.012, mat=f"{p}armor_dark", bucket="mech")
        b.add_socket("s1_deck_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_vdv7_shr_sawtooth_spine_louver_trough(b: ShipKitBuilder) -> None:
        """4. Recessed stealth dorsal radar-absorbent heat-dissipation louver trough."""
        p = "vdv7_sc_ext_"
        ob = _oct2d(1.42, 0.43, 0.16)
        ot = _oct2d(1.34, 0.37, 0.14)
        it = _oct2d(1.20, 0.28, 0.10)
        b.extrude_poly(ob, 0.022, axis="Z", center=(0.0, 0.0, 0.011), mat=f"{p}recess_iron", bucket="plate")
        _tapered_collar(b, ob, ot, it, 0.0, 0.135, mat=f"{p}armor_dark", bucket="heavy")

        # Sawtooth RAM flanking coaming serrations & central machined titanium splitter rail
        for sy in (-1.0, 1.0):
            b.chamfer_box((0.0, sy * 0.35, 0.146), (2.48, 0.11, 0.036), cut=0.018, mat=f"{p}armor_slate", bucket="plate")
            for si in range(6):
                sx = -1.02 + si * 0.41
                b.chamfer_box((sx, sy * 0.30, 0.154), (0.18, 0.14, 0.022), cut=0.015, mat=f"{p}armor_light",
                              bucket="fine", rot=(0.0, 0.0, math.radians(45.0)))
        b.chamfer_box((0.0, 0.0, 0.115), (2.42, 0.075, 0.055), cut=0.012, mat=f"{p}titanium_machined", bucket="mech")

        # Twin staggered banks of 12 radar-baffled matte angled cooling louvers
        for sy in (-0.155, +0.155):
            for i in range(12):
                lx = -1.06 + i * 0.192
                b.box((lx, sy, 0.078), (0.036, 0.20, 0.075), f"{p}truss_steel", bucket="mech",
                      rot=(0.0, math.radians(-32.0), 0.0))

        # Internal cryo header pipes + hooded indirect warm-amber thermal slit tucked aft
        b.tube((-1.14, -0.06, 0.062), (+1.14, -0.06, 0.062), 0.020, f"{p}pipe_copper", segs=12, bucket="smooth")
        b.tube((-1.14, +0.06, 0.062), (+1.14, +0.06, 0.062), 0.020, f"{p}pipe_braid", segs=12, bucket="smooth")
        b.box((-1.10, 0.0, 0.095), (0.07, 0.46, 0.020), f"{p}emi_slit_amber", bucket="raw")
        b.chamfer_box((-1.15, 0.0, 0.142), (0.24, 0.58, 0.036), cut=0.018, mat=f"{p}armor_dark", bucket="mech")
        b.add_socket("louver_trough_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_vdv7_shr_chined_wingroot_strake(b: ShipKitBuilder) -> None:
        """5. Compound-faceted stealth chine-blend strake with flush formation nav-slit."""
        p = "vdv7_sc_ext_"
        # Compound-swept chined wingroot LERX blend loft (X = +1.60 fwd -> -1.60 aft, Y = 0 inboard -> +1.05 outboard)
        strake_secs = [
            [(+1.60, 0.00, 0.02), (+1.60, 0.24, 0.06), (+1.60, 0.18, 0.16), (+1.60, 0.00, 0.20)],
            [(+0.55, 0.00, 0.00), (+0.55, 0.72, 0.08), (+0.55, 0.58, 0.28), (+0.55, 0.00, 0.34)],
            [(-0.65, 0.00, 0.00), (-0.65, 1.02, 0.10), (-0.65, 0.84, 0.32), (-0.65, 0.00, 0.36)],
            [(-1.60, 0.00, 0.02), (-1.60, 0.88, 0.08), (-1.60, 0.72, 0.24), (-1.60, 0.00, 0.28)],
        ]
        b.loft_sections(strake_secs, mat=f"{p}armor_dark", bucket="heavy")

        # Stepped interlocking 45-deg diamond stealth skin plates (2-3 cm crisp shadow steps)
        b.loft_sections([
            [(+1.32, 0.06, 0.18), (+1.32, 0.30, 0.14), (+1.32, 0.26, 0.18), (+1.32, 0.08, 0.22)],
            [(+0.10, 0.08, 0.33), (+0.10, 0.68, 0.27), (+0.10, 0.62, 0.31), (+0.10, 0.10, 0.37)],
        ], mat=f"{p}armor_slate", bucket="plate")
        b.loft_sections([
            [(-0.04, 0.08, 0.34), (-0.04, 0.76, 0.29), (-0.04, 0.70, 0.33), (-0.04, 0.10, 0.38)],
            [(-1.42, 0.08, 0.27), (-1.42, 0.68, 0.23), (-1.42, 0.62, 0.27), (-1.42, 0.10, 0.31)],
        ], mat=f"{p}armor_light", bucket="plate")

        # Razor brushed-titanium leading chine blade + recessed boundary-layer bleed vent pocket
        b.beam((+1.60, 0.24, 0.09), (+0.55, 0.72, 0.12), 0.048, 0.062, f"{p}titanium_machined", bucket="mech")
        b.beam((+0.55, 0.72, 0.12), (-0.65, 1.02, 0.14), 0.046, 0.060, f"{p}titanium_machined", bucket="mech")
        b.box((-0.36, 0.42, 0.33), (0.86, 0.26, 0.042), f"{p}recess_iron", bucket="mech")
        for vi in range(6):
            b.box((-0.72 + vi * 0.14, 0.42, 0.34), (0.036, 0.22, 0.026), f"{p}truss_steel", bucket="fine",
                  rot=(0.0, math.radians(-26.0), 0.0))

        # Muted Polaris steel-blue chevron accent + flush hooded amber formation nav-slit
        b.chamfer_box((+0.42, 0.42, 0.32), (0.82, 0.10, 0.024), cut=0.012, mat=f"{p}armor_stripe_blue",
                      bucket="fine", rot=(0.0, 0.0, math.radians(-22.0)))
        b.box((-0.74, 0.88, 0.20), (0.48, 0.042, 0.024), f"{p}emi_slit_amber", bucket="raw",
              rot=(0.0, 0.0, math.radians(-14.0)))
        b.chamfer_box((-0.74, 0.85, 0.228), (0.56, 0.085, 0.022), cut=0.01, mat=f"{p}armor_dark",
                      bucket="mech", rot=(0.0, 0.0, math.radians(-14.0)))
        b.add_socket("strake_root", (0.0, 0.0, 0.18), (0.0, -1.0, 0.0))

    def build_vdv7_shr_recessed_elevon_actuator_pod(b: ShipKitBuilder) -> None:
        """6. Razor-thin buried wing-trailing actuator housing (`0.13 m` profile)."""
        p = "vdv7_sc_ext_"
        # Sleek diamond-faceted stealth fairing canoe loft (X = +0.64 fwd -> -0.64 aft)
        pod_secs = [
            [(+0.64, -0.02, 0.00), (+0.64, +0.02, 0.00), (+0.64, +0.015, 0.036), (+0.64, -0.015, 0.036)],
            [(+0.28, -0.13, 0.00), (+0.28, +0.13, 0.00), (+0.28, +0.09,  0.112), (+0.28, -0.09,  0.112)],
            [(-0.08, -0.15, 0.00), (-0.08, +0.15, 0.00), (-0.08, +0.10,  0.128), (-0.08, -0.10,  0.128)],
            [(-0.42, -0.11, 0.00), (-0.42, +0.11, 0.00), (-0.42, +0.075, 0.092), (-0.42, -0.075, 0.092)],
            [(-0.64, -0.04, 0.01), (-0.64, +0.04, 0.01), (-0.64, +0.03,  0.056), (-0.64, -0.03,  0.056)],
        ]
        b.loft_sections(pod_secs, mat=f"{p}armor_slate", bucket="plate")
        # Sawtooth root cap + buried aft actuator recess w/ gleaming chrome pushrod & titanium clevis
        b.chamfer_box((+0.12, 0.0, 0.120), (0.56, 0.14, 0.022), cut=0.015, mat=f"{p}armor_dark", bucket="mech")
        b.box((-0.34, 0.0, 0.056), (0.44, 0.11, 0.068), f"{p}recess_iron", bucket="mech")
        _vc_piston(b, "vdv7", (-0.14, 0.0, 0.060), (-0.60, 0.0, 0.042), barrel_r=0.018, barrel_frac=0.52)
        _vc_hinge_knuckle(b, "vdv7", (-0.60, 0.0, 0.040), width=0.10, r=0.015)
        b.add_socket("pod_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_vdv7_shr_stealth_2d_vector_nozzle(b: ShipKitBuilder) -> None:
        """7. Sawtooth F-22/Eclipse 2D thrust-vectoring rectangular stealth exhaust shroud w/ serrated lips."""
        p = "vdv7_sc_ext_"
        # Multi-layered diamond-chamfered outer Have-Glass V 2D stealth cowling (X = +1.05 fwd -> -0.52 aft)
        outer_r = _oct2d(0.58, 0.37, 0.13)
        inner_r = _oct2d(0.47, 0.27, 0.09)
        b.hollow_frame_extrude(
            outer_r, inner_r, 1.56, axis="X", center=(+0.26, 0.0, 0.39), mat=f"{p}armor_dark", bucket="heavy"
        )

        # Stepped RAM dorsal fairing hood + sawtooth aft exhaust collar + recessed bleed gills
        b.chamfer_box((+0.34, 0.0, 0.76), (1.18, 0.90, 0.072), cut=0.04, mat=f"{p}armor_slate", bucket="plate")
        b.chamfer_box((-0.30, 0.0, 0.75), (0.36, 0.96, 0.058), cut=0.03, mat=f"{p}armor_stripe_blue", bucket="fine")
        b.box((+0.36, 0.0, 0.77), (0.78, 0.48, 0.042), f"{p}recess_iron", bucket="mech")
        for i in range(6):
            b.box((+0.66 - i * 0.125, 0.0, 0.785), (0.035, 0.44, 0.022), f"{p}truss_steel", bucket="fine",
                  rot=(0.0, math.radians(-26.0), 0.0))

        # Deep scorched blast-soot 2D rectangular afterburner cavity + recessed ion plasma core & radar blocker
        b.hollow_frame_extrude(
            _oct2d(0.46, 0.26, 0.08), _oct2d(0.39, 0.19, 0.06), 1.32,
            axis="X", center=(+0.10, 0.0, 0.39), mat=f"{p}blast_soot", bucket="mech",
        )
        b.box((+0.38, 0.0, 0.39), (0.10, 0.76, 0.36), f"{p}emi_ion_blue", bucket="raw")
        for gy in (-0.22, 0.0, +0.22):
            b.box((+0.24, gy, 0.39), (0.14, 0.036, 0.36), f"{p}blast_soot", bucket="mech")
        b.box((+0.24, 0.0, 0.39), (0.14, 0.78, 0.036), f"{p}blast_soot", bucket="mech")

        # Articulated Upper & Lower Sawtooth Serrated 2D Vectoring Exhaust Paddles (X = -0.45 -> -1.05!)
        for sz, pitch_deg in ((+1.0, -9.5), (-1.0, +9.5)):
            pz = 0.39 + sz * 0.32
            b.push_tr((-0.72, 0.0, pz), (0.0, math.radians(pitch_deg), 0.0))
            b.chamfer_box((0.0, 0.0, sz * 0.026), (0.58, 0.90, 0.052), cut=0.025, mat=f"{p}armor_slate", bucket="plate")
            # 5 sawtooth-chevron heat-blued inner thrust-vectoring lips!
            for pi in range(5):
                py = -0.34 + pi * 0.17
                b.chamfer_box((-0.05, py, -sz * 0.022), (0.52, 0.145, 0.026), cut=0.012,
                              mat=f"{p}titanium_heatblued", bucket="mech")
                # Serrated sawtooth stealth trailing tooth tip
                b.chamfer_box((-0.30, py, -sz * 0.010), (0.14, 0.12, 0.022), cut=0.010,
                              mat=f"{p}titanium_heatblued", bucket="fine", rot=(0.0, 0.0, math.radians(45.0)))
            b.pop_xform()

        # Side recessed hydraulic thrust-vector actuator pockets & chrome pitch rods
        for sy in (-1.0, 1.0):
            b.chamfer_box((+0.12, sy * 0.56, 0.39), (0.96, 0.10, 0.36), cut=0.03, mat=f"{p}armor_slate", bucket="mech")
            b.box((+0.04, sy * 0.58, 0.39), (0.74, 0.065, 0.24), f"{p}recess_iron", bucket="mech")
            for sz in (-1.0, 1.0):
                _vc_piston(
                    b, "vdv7", (+0.38, sy * 0.59, 0.39 + sz * 0.14), (-0.64, sy * 0.48, 0.39 + sz * 0.30),
                    barrel_r=0.020, barrel_frac=0.56,
                )
        b.add_socket("nozzle_fwd", (+1.02, 0.0, 0.39), (+1.0, 0.0, 0.0))

    def build_vdv7_shr_dorsal_sensor_eots_prism(b: ShipKitBuilder) -> None:
        """8. Faceted sapphire-framed electro-optical targeting prism recessed into nose chine."""
        p = "vdv7_sc_ext_"
        # Sawtooth diamond-beveled radar-absorbent mounting bezel sitting flush into nose chine
        ob = _oct2d(0.43, 0.28, 0.12)
        ot = _oct2d(0.38, 0.23, 0.10)
        it = _oct2d(0.30, 0.17, 0.07)
        b.extrude_poly(ob, 0.020, axis="Z", center=(0.0, 0.0, 0.010), mat=f"{p}recess_iron", bucket="plate")
        _tapered_collar(b, ob, ot, it, 0.0, 0.065, mat=f"{p}armor_dark", bucket="mech")

        # 5-facet F-35-style stealth EOTS sapphire optical prism turret (total Z = 0.18 m!)
        prism_secs = [
            [(-0.26, -0.15, 0.055), (+0.12, -0.15, 0.055), (+0.28, 0.0, 0.055), (+0.12, +0.15, 0.055), (-0.26, +0.15, 0.055)],
            [(-0.22, -0.11, 0.135), (+0.08, -0.11, 0.135), (+0.21, 0.0, 0.120), (+0.08, +0.11, 0.135), (-0.22, +0.11, 0.135)],
            [(-0.14, -0.06, 0.172), (+0.04, -0.06, 0.172), (+0.12, 0.0, 0.156), (+0.04, +0.06, 0.172), (-0.14, +0.06, 0.172)],
        ]
        b.loft_sections(prism_secs, mat=f"{p}optic_lens", bucket="raw")

        # Precision machined titanium sapphire window mullions & internal FLIR optical aperture
        for p0, p1 in (
            ((+0.28, 0.0, 0.055), (+0.12, 0.0, 0.156)),
            ((+0.12, -0.15, 0.055), (+0.04, -0.06, 0.172)),
            ((+0.12, +0.15, 0.055), (+0.04, +0.06, 0.172)),
            ((-0.26, -0.15, 0.055), (-0.14, -0.06, 0.172)),
            ((-0.26, +0.15, 0.055), (-0.14, +0.06, 0.172)),
        ):
            b.beam(p0, p1, 0.014, 0.014, f"{p}titanium_machined", bucket="fine")
        b.cylinder((+0.02, 0.0, 0.095), 0.056, 0.048, f"{p}truss_steel", segs=18, bucket="smooth",
                   rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((+0.05, 0.0, 0.095), 0.044, 0.030, 0.018, f"{p}emi_ion_blue", segs=18, bucket="raw",
               rot=(0.0, math.pi * 0.5, 0.0))

        # Flush aft dielectric laser-designator patch & micro-fasteners
        b.chamfer_box((-0.24, 0.0, 0.152), (0.20, 0.14, 0.028), cut=0.010, mat=f"{p}radar_dielectric", bucket="fine")
        for sx in (-0.34, +0.34):
            for sy in (-0.18, +0.18):
                _hex_bolt(b, "vdv7", (sx, sy, 0.065), r=0.010, h=0.008)
        b.add_socket("eots_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    # =======================================================================
    # GROUP B: 8 BASTION V7 CONCORD 155M CAPITAL CARRIER ASSEMBLIES (`cdv7_bst_*`)
    # =======================================================================

    def build_cdv7_bst_prow_heavy_turret_barbette(b: ShipKitBuilder) -> None:
        """9. Sunken armored capital-grade twin railgun barbette nested into bow deck recesses."""
        p = "cdv7_sc_ext_"
        # Massive sloped octagonal capital glacis ring collar (7.6 m footprint, low sunken 2.35 m height!)
        ob = _oct2d(3.80, 3.80, 1.48)
        ot = _oct2d(3.22, 3.22, 1.24)
        it = _oct2d(2.60, 2.60, 0.98)
        b.extrude_poly(ob, 0.10, axis="Z", center=(0.0, 0.0, 0.05), mat=f"{p}recess_iron", bucket="heavy")
        _tapered_collar(b, ob, ot, it, 0.0, 0.68, mat=f"{p}armor_dark", bucket="heavy", bed_z=0.08)

        # Heavy machined titanium slew bearing ring + 12 perimeter armored clamp bolts
        b.ring((0.0, 0.0, 0.74), 2.58, 2.04, 0.24, f"{p}titanium_machined", segs=32, bucket="mech")
        for bi in range(12):
            a = bi * (2.0 * math.pi / 12.0)
            _hex_bolt(b, "cdv7", (math.cos(a) * 2.95, math.sin(a) * 2.95, 0.68), r=0.070, h=0.050)

        # Low-profile monolithic Polaris/Idris faceted capital twin-railgun turret gunhouse
        gh_secs = [
            [(-2.70, -2.05, 0.80), (-2.70, +2.05, 0.80), (-2.70, +1.58, 1.92), (-2.70, -1.58, 1.92)],
            [(+0.25, -2.35, 0.80), (+0.25, +2.35, 0.80), (+0.25, +1.76, 2.08), (+0.25, -1.76, 2.08)],
            [(+2.15, -1.80, 0.88), (+2.15, +1.80, 0.88), (+2.15, +1.34, 1.78), (+2.15, -1.34, 1.78)],
        ]
        b.loft_sections(gh_secs, mat=f"{p}armor_slate", bucket="heavy")
        # Interlocking cool-chalk roof armor slabs + Polaris steel-blue flank fascia + aft cooling bustle
        b.chamfer_box((-0.30, 0.0, 2.12), (3.85, 2.68, 0.22), cut=0.14, mat=f"{p}armor_light", bucket="plate")
        for sy in (-1.0, 1.0):
            b.chamfer_box((-0.25, sy * 2.22, 1.42), (3.10, 0.26, 0.30), cut=0.06, mat=f"{p}armor_stripe_blue", bucket="plate")
        b.box((-2.72, 0.0, 1.38), (0.28, 2.68, 0.68), f"{p}recess_iron", bucket="mech")
        for i in range(7):
            b.box((-2.80, -1.08 + i * 0.36, 1.38), (0.12, 0.08, 0.60), f"{p}truss_steel", bucket="fine")

        # Armored top fire-control EO/IR sensor blister
        b.chamfer_box((+0.82, 0.0, 2.28), (1.08, 0.96, 0.34), cut=0.08, mat=f"{p}armor_dark", bucket="mech")
        b.box((+1.32, 0.0, 2.28), (0.14, 0.68, 0.18), f"{p}optic_lens", bucket="raw")

        # Twin capital electromagnetic railgun barrels (6.8 m reach) w/ copper coils & heavy recoil pistons
        for sy in (-0.86, +0.86):
            b.chamfer_box((+2.55, sy, 1.38), (1.80, 0.60, 0.66), cut=0.08, mat=f"{p}armor_dark", bucket="heavy")
            for sz in (-0.16, +0.16):
                b.chamfer_box((+5.15, sy, 1.38 + sz), (4.65, 0.24, 0.13), cut=0.03,
                              mat=f"{p}titanium_heatblued", bucket="mech")
            b.box((+4.95, sy, 1.38), (4.10, 0.13, 0.18), f"{p}pipe_copper", bucket="fine")
            for rx in (+3.60, +4.75, +5.90, +6.95):
                b.chamfer_box((rx, sy, 1.38), (0.32, 0.44, 0.50), cut=0.05, mat=f"{p}titanium_machined", bucket="mech")
            _vc_piston(b, "cdv7", (+1.95, sy, 0.96), (+4.05, sy, 0.96), barrel_r=0.085, barrel_frac=0.56)
        b.add_socket("barbette_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_cdv7_bst_flightdeck_recessed_catapult_trench(b: ShipKitBuilder) -> None:
        """10. Longitudinal recessed electromagnetic catapult & deck service channel (16.4m x 3.1m x 0.54m)."""
        p = "cdv7_sc_ext_"
        # Deep 0.54 m recessed catapult trench channel sitting flush inside split flight-deck armor!
        ob = _oct2d(8.20, 1.55, 0.34)
        ot = _oct2d(8.02, 1.42, 0.30)
        it = _oct2d(7.72, 1.18, 0.24)
        b.extrude_poly(ob, 0.06, axis="Z", center=(0.0, 0.0, 0.03), mat=f"{p}recess_iron", bucket="heavy")
        _tapered_collar(b, ob, ot, it, 0.0, 0.50, mat=f"{p}armor_dark", bucket="heavy", bed_z=0.06)

        # Flush beveled outer deck coaming curbs framing the trench
        for sy in (-1.0, 1.0):
            b.chamfer_box((0.0, sy * 1.34, 0.51), (15.60, 0.38, 0.08), cut=0.04, mat=f"{p}armor_slate", bucket="plate")
            b.box((0.0, sy * 1.12, 0.48), (14.80, 0.08, 0.04), f"{p}armor_stripe_blue", bucket="fine")

        # 13 Transverse structural deck ribs bridging the recessed channel floor
        for i in range(13):
            rx = -7.20 + i * 1.20
            b.box((rx, 0.0, 0.14), (0.14, 2.30, 0.18), f"{p}truss_steel", bucket="mech")

        # Twin electromagnetic induction launch rails + recessed copper/braided busbars
        for sy in (-0.42, +0.42):
            b.chamfer_box((0.0, sy, 0.34), (15.10, 0.20, 0.22), cut=0.03, mat=f"{p}titanium_machined", bucket="mech")
            b.tube((-7.40, sy * 2.02, 0.28), (+7.40, sy * 2.02, 0.28), 0.068, f"{p}pipe_copper", segs=12, bucket="smooth")
            b.tube((-7.40, sy * 2.34, 0.24), (+7.40, sy * 2.34, 0.24), 0.058, f"{p}pipe_braid", segs=12, bucket="smooth")

        # Magnetic launch shuttle sled + 3 flush deck arrestor-hook anchor pockets
        b.chamfer_box((+2.20, 0.0, 0.44), (1.85, 0.96, 0.16), cut=0.06, mat=f"{p}armor_light", bucket="plate")
        b.chamfer_box((+2.20, 0.0, 0.52), (0.85, 0.46, 0.08), cut=0.03, mat=f"{p}titanium_machined", bucket="mech")
        for ax in (-5.40, -1.80, +5.40):
            b.chamfer_box((ax, 0.0, 0.28), (0.72, 1.72, 0.16), cut=0.04, mat=f"{p}armor_dark", bucket="mech")
            b.cylinder((ax, 0.0, 0.34), 0.055, 1.56, f"{p}chrome_piston", segs=12, bucket="smooth",
                       rot=(math.pi * 0.5, 0.0, 0.0))

        # Hooded indirect launch-corridor amber & cool-white edge guide slits tucked inside curb!
        for sx in (-4.80, 0.0, +4.80):
            for sy in (-1.0, 1.0):
                b.box((sx, sy * 1.12, 0.42), (1.80, 0.05, 0.036),
                      f"{p}emi_slit_amber" if sx > 0 else f"{p}emi_flood_cool", bucket="raw")
        b.add_socket("catapult_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_cdv7_bst_starboard_bridge_island_tier(b: ShipKitBuilder) -> None:
        """11. Bespoke armored sloped Polaris/Idris-style capital bridge island tier w/ armored brow & slits."""
        p = "cdv7_sc_ext_"
        # Sloped armored monolithic superstructure tier (X = -7.9..+7.9, Y = -4.8..+4.8, Z = 0..5.2m)
        tier_secs = [
            [(-7.90, -4.80, 0.00), (+7.90, -4.60, 0.00), (+7.90, +4.60, 0.00), (-7.90, +4.80, 0.00)],
            [(-7.50, -4.40, 2.80), (+7.50, -4.20, 2.80), (+7.50, +4.20, 2.80), (-7.50, +4.40, 2.80)],
            [(-7.10, -3.95, 4.95), (+7.20, -3.80, 4.95), (+7.20, +3.80, 4.95), (-7.10, +3.95, 4.95)],
        ]
        b.loft_sections(tier_secs, mat=f"{p}armor_dark", bucket="heavy")

        # Stepped cool-chalk monolithic flanking armor slabs + muted Polaris steel-blue fleet band
        for sy in (-1.0, 1.0):
            b.chamfer_box((-0.20, sy * 4.42, 2.35), (12.80, 0.46, 3.60), cut=0.22, mat=f"{p}armor_light",
                          bucket="plate", rot=(sy * math.radians(-10.0), 0.0, 0.0))
            b.box((-0.20, sy * 4.68, 1.15), (11.40, 0.14, 0.42), f"{p}armor_stripe_blue", bucket="fine",
                  rot=(sy * math.radians(-10.0), 0.0, 0.0))
            # Recessed panoramic CIC observation view slits w/ slanted armored mullions!
            b.box((+0.40, sy * 4.26, 3.65), (9.60, 0.34, 0.92), f"{p}recess_iron", bucket="mech",
                  rot=(sy * math.radians(-10.0), 0.0, 0.0))
            b.box((+0.40, sy * 4.38, 3.65), (9.00, 0.12, 0.64), f"{p}optic_lens", bucket="raw",
                  rot=(sy * math.radians(-10.0), 0.0, 0.0))
            for mx in (-3.20, -1.40, +0.40, +2.20, +4.00):
                b.box((mx, sy * 4.44, 3.65), (0.24, 0.22, 0.88), f"{p}armor_dark", bucket="mech",
                      rot=(sy * math.radians(-10.0), 0.0, 0.0))
            # Flush lateral AESA phased-array dielectric cheek panel
            b.chamfer_box((-5.60, sy * 4.35, 3.30), (2.40, 0.22, 1.35), cut=0.08, mat=f"{p}titanium_machined",
                          bucket="mech", rot=(sy * math.radians(-10.0), 0.0, 0.0))
            b.box((-5.60, sy * 4.46, 3.30), (2.05, 0.06, 1.05), f"{p}radar_dielectric", bucket="fine",
                  rot=(sy * math.radians(-10.0), 0.0, 0.0))

        # Overhanging armored command brow visor + stepped dorsal roof deck armor ribs
        b.chamfer_box((+0.30, 0.0, 5.02), (14.80, 8.60, 0.48), cut=0.28, mat=f"{p}armor_slate", bucket="heavy")
        b.chamfer_box((-0.40, 0.0, 5.24), (11.60, 6.20, 0.28), cut=0.20, mat=f"{p}armor_light", bucket="plate")
        for rx in (-4.80, -1.60, +1.60, +4.80):
            b.chamfer_box((rx, 0.0, 5.36), (0.58, 6.80, 0.22), cut=0.08, mat=f"{p}armor_dark", bucket="mech")

        # Hooded forward signal slit & bridge-wing navigation flood pods
        for sy in (-1.0, 1.0):
            b.box((+7.25, sy * 3.10, 4.78), (0.28, 1.40, 0.14), f"{p}emi_slit_amber", bucket="raw")
        b.add_socket("island_tier_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_cdv7_bst_flank_ciws_casemate_gallery(b: ShipKitBuilder) -> None:
        """12. Recessed sloped hull-flank point-defense CIWS gallery & countermeasure bank."""
        p = "cdv7_sc_ext_"
        # Sloped compound-faceted armored casemate sponson (X = -3.2..+3.2, Y = -1.55..+1.55, Z = -1.1..+1.1)
        case_secs = [
            [(-3.20, -1.45, -1.05), (-3.20, +1.45, -1.05), (-3.20, +1.25, +1.05), (-3.20, -1.25, +1.05)],
            [( 0.00, -1.55, -1.10), ( 0.00, +1.55, -1.10), ( 0.00, +1.35, +1.10), ( 0.00, -1.35, +1.10)],
            [(+3.20, -1.35, -0.95), (+3.20, +1.35, -0.95), (+3.20, +1.15, +0.95), (+3.20, -1.15, +0.95)],
        ]
        b.loft_sections(case_secs, mat=f"{p}armor_dark", bucket="heavy")
        b.chamfer_box((0.0, 0.0, +1.10), (5.60, 2.25, 0.24), cut=0.12, mat=f"{p}armor_light", bucket="plate")

        # Deep sunken outboard CIWS turret alcove + recessed countermeasure decoy tubes
        b.box((+0.40, +1.20, 0.00), (2.60, 0.72, 1.38), f"{p}recess_iron", bucket="mech")
        b.ring((+0.40, +1.35, 0.00), 0.72, 0.50, 0.24, f"{p}titanium_machined", segs=22, bucket="mech",
               rot=(math.pi * 0.5, 0.0, 0.0))
        # Compact twin-barrel rapid-fire point-defense rotary CIWS turret projecting outboard
        b.chamfer_box((+0.40, +1.62, 0.00), (1.15, 0.74, 0.72), cut=0.10, mat=f"{p}armor_slate", bucket="mech")
        b.box((+0.40, +1.96, +0.26), (0.48, 0.14, 0.20), f"{p}optic_lens", bucket="raw")
        for sz in (-0.14, +0.14):
            b.cylinder((+0.40, +2.48, sz), 0.072, 1.55, f"{p}titanium_heatblued", segs=14, bucket="smooth",
                       rot=(math.pi * 0.5, 0.0, 0.0))
            b.cylinder((+0.40, +3.24, sz), 0.095, 0.18, f"{p}blast_soot", segs=14, bucket="mech",
                       rot=(math.pi * 0.5, 0.0, 0.0))

        # Flanking recessed 12-tube chaff/flare decoy countermeasure launcher bank (aft of CIWS!)
        b.chamfer_box((-1.85, +1.32, 0.00), (1.68, 0.36, 1.18), cut=0.06, mat=f"{p}armor_slate", bucket="mech")
        b.box((-1.85, +1.46, 0.00), (1.36, 0.16, 0.92), f"{p}recess_iron", bucket="mech")
        for row in range(3):
            for col in range(4):
                tx = -2.30 + col * 0.30
                tz = -0.28 + row * 0.28
                b.cylinder((tx, +1.52, tz), 0.078, 0.24, f"{p}truss_steel", segs=12, bucket="fine",
                           rot=(math.pi * 0.5, 0.0, 0.0))
        # Muted steel-blue trim & hooded amber defense warning slit
        b.chamfer_box((+2.15, +1.40, +0.42), (1.20, 0.14, 0.22), cut=0.04, mat=f"{p}armor_stripe_blue", bucket="fine")
        b.box((+2.15, +1.44, -0.32), (0.88, 0.06, 0.08), f"{p}emi_slit_amber", bucket="raw")
        b.add_socket("casemate_inboard", (0.0, -1.45, 0.0), (0.0, -1.0, 0.0))

    def build_cdv7_bst_broadside_hangar_blast_portal(b: ShipKitBuilder) -> None:
        """13. Armored capital hangar bay door collar w/ recessed blast shutters, guide lights & tractor rails."""
        p = "cdv7_sc_ext_"
        # Monumental octagonal chamfered hangar blast collar (16.2m W x 3.4m D x 4.9m H, faces +Y outboard)
        outer_p = _oct2d(8.10, 2.45, 0.85)
        inner_p = _oct2d(6.85, 1.65, 0.55)
        b.hollow_frame_extrude(
            outer_p, inner_p, 3.20, axis="Y", center=(0.0, 0.0, 0.0), mat=f"{p}armor_dark", bucket="heavy"
        )
        # Stepped cool-chalk upper & lower armored portal brow beams + Polaris steel-blue fascia
        b.chamfer_box((0.0, +0.35, +2.38), (14.40, 2.65, 0.44), cut=0.18, mat=f"{p}armor_light", bucket="plate")
        b.chamfer_box((0.0, +0.35, -2.38), (14.40, 2.65, 0.44), cut=0.18, mat=f"{p}armor_slate", bucket="plate")
        b.box((0.0, +1.64, +2.22), (12.80, 0.12, 0.28), f"{p}armor_stripe_blue", bucket="fine")

        # Deep dark interior airlock/hangar vestibule recess + partially retracted segmented blast shutters!
        b.box((0.0, -0.45, 0.0), (13.40, 2.10, 3.25), f"{p}recess_iron", bucket="heavy")
        for sx in (-1.0, 1.0):
            # Partially open armored blast shutter leaf w/ diagonal stiffening ribs & twin hydraulic rams
            b.chamfer_box((sx * 5.35, +0.65, 0.0), (2.75, 0.46, 3.12), cut=0.12, mat=f"{p}armor_slate", bucket="heavy")
            b.chamfer_box((sx * 4.02, +0.65, 0.0), (0.28, 0.56, 3.16), cut=0.06, mat=f"{p}titanium_machined", bucket="mech")
            for sz in (-0.95, +0.95):
                _vc_piston(b, "cdv7", (sx * 7.65, +0.85, sz), (sx * 5.80, +0.85, sz), barrel_r=0.12, barrel_frac=0.54)

        # Top & bottom magnetic docking tractor guide rails + recessed cool-white/amber alignment strips
        for sz in (-1.56, +1.56):
            b.chamfer_box((0.0, +0.92, sz), (13.20, 0.72, 0.24), cut=0.06, mat=f"{p}titanium_machined", bucket="mech")
            for gx in (-4.8, -2.4, 0.0, +2.4, +4.8):
                b.box((gx, +1.34, sz), (1.35, 0.08, 0.12),
                      f"{p}emi_flood_cool" if sz > 0 else f"{p}emi_slit_amber", bucket="raw")
        for sx in (-7.20, +7.20):
            b.box((sx, +1.62, 0.0), (0.22, 0.10, 2.10), f"{p}emi_nav_red" if sx < 0 else f"{p}emi_nav_green", bucket="raw")
        b.add_socket("portal_inboard", (0.0, -1.60, 0.0), (0.0, -1.0, 0.0))

    def build_cdv7_bst_dorsal_radiator_spine_bay(b: ShipKitBuilder) -> None:
        """14. Deep 0.55m recessed capital reactor radiator & Warren-truss cooling canyon."""
        p = "cdv7_sc_ext_"
        # Wide 9.8m x 5.4m x 0.56m recessed mechanical canyon collar sitting FLUSH w/ Bastion armor!
        ob = _oct2d(4.90, 2.70, 0.56)
        ot = _oct2d(4.72, 2.54, 0.50)
        it = _oct2d(4.36, 2.18, 0.42)
        b.extrude_poly(ob, 0.06, axis="Z", center=(0.0, 0.0, 0.03), mat=f"{p}recess_iron", bucket="heavy")
        _tapered_collar(b, ob, ot, it, 0.0, 0.52, mat=f"{p}armor_dark", bucket="heavy", bed_z=0.06)

        # Flush perimeter beveled deck coaming rails & central structural spine girder
        for sy in (-1.0, 1.0):
            b.chamfer_box((0.0, sy * 2.38, 0.54), (8.90, 0.48, 0.10), cut=0.05, mat=f"{p}armor_slate", bucket="plate")
        b.chamfer_box((0.0, 0.0, 0.36), (8.60, 0.46, 0.28), cut=0.06, mat=f"{p}armor_dark", bucket="heavy")

        # Exposed Capital Warren-Truss Diagonal Cross-Bracing spanning the deep 0.55m canyon!
        for sy in (-1.12, +1.12):
            for ti in range(5):
                x0 = -4.00 + ti * 1.60
                x1 = x0 + 1.60
                y_in = sy - 0.85 * (1.0 if sy > 0 else -1.0)
                y_out = sy + 0.85 * (1.0 if sy > 0 else -1.0)
                b.beam((x0, y_in, 0.44), (x1, y_out, 0.44), 0.14, 0.12, f"{p}truss_steel", bucket="mech")
                b.beam((x0, y_out, 0.44), (x1, y_in, 0.44), 0.14, 0.12, f"{p}truss_steel", bucket="mech")
            # Twin recessed banks of 18 angled dark heavy heat-exchanger radiator fins below the truss!
            for fi in range(18):
                fx = -4.08 + fi * 0.48
                b.box((fx, sy, 0.20), (0.09, 1.56, 0.26), f"{p}truss_steel", bucket="mech",
                      rot=(0.0, math.radians(-28.0), 0.0))

        # High-pressure copper & braided titanium cryo-reactor manifolds clamped along central spine
        for py, pmat in ((-0.36, f"{p}pipe_copper"), (+0.36, f"{p}pipe_braid")):
            b.tube((-4.22, py, 0.42), (+4.22, py, 0.42), 0.095, pmat, segs=14, bucket="smooth")
            for cx in (-3.20, -1.60, 0.0, +1.60, +3.20):
                b.box((cx, py, 0.42), (0.22, 0.28, 0.24), f"{p}titanium_machined", bucket="fine")

        # Deep hooded indirect warm-amber reactor thermal dissipation slits under armored shadow baffles!
        for sx in (-2.40, +2.40):
            b.box((sx, 0.0, 0.42), (2.80, 0.14, 0.06), f"{p}emi_slit_amber", bucket="raw")
            b.chamfer_box((sx, 0.0, 0.52), (3.10, 0.56, 0.10), cut=0.04, mat=f"{p}armor_light", bucket="plate")
        b.add_socket("radiator_bay_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_cdv7_bst_stern_hex_drive_cowling(b: ShipKitBuilder) -> None:
        """15. Sculpted beveled heavy armor cowling framing Bastion's 6-engine capital thruster cluster."""
        p = "cdv7_sc_ext_"
        # Monumental octagonal chamfered capital thruster cowling (X = +6.4 fwd -> -3.2 aft, 8.2m W x 6.4m H)
        c_out = _oct2d(4.05, 3.15, 1.15)
        c_in = _oct2d(3.25, 2.45, 0.88)
        b.hollow_frame_extrude(
            c_out, c_in, 9.20, axis="X", center=(+1.60, 0.0, 0.0), mat=f"{p}armor_dark", bucket="heavy"
        )

        # Stepped cool-chalk dorsal hood + Polaris steel-blue aft collar + recessed dorsal heat-baffle louvers
        b.chamfer_box((+2.20, 0.0, +3.18), (7.40, 5.80, 0.52), cut=0.28, mat=f"{p}armor_light", bucket="plate")
        b.chamfer_box((-1.90, 0.0, +3.08), (1.85, 6.10, 0.42), cut=0.16, mat=f"{p}armor_stripe_blue", bucket="plate")
        b.box((+2.10, 0.0, +3.26), (5.20, 3.10, 0.26), f"{p}recess_iron", bucket="mech")
        for i in range(9):
            b.box((+4.25 - i * 0.54, 0.0, +3.34), (0.14, 2.85, 0.16), f"{p}truss_steel", bucket="fine",
                  rot=(0.0, math.radians(-26.0), 0.0))

        # Machined titanium actuator collar ring + deep scorched blast-soot afterburner liner
        b.ring((-2.65, 0.0, 0.0), 3.35, 2.75, 0.92, f"{p}titanium_machined", segs=32, bucket="mech",
               rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((-0.60, 0.0, 0.0), 2.78, 4.60, f"{p}blast_soot", segs=32, bucket="smooth",
                   rot=(0.0, math.pi * 0.5, 0.0), cap_ends=False)

        # Deep recessed ion-blue capital plasma ring, 8 turbine stator vanes & central plasma cone
        b.ring((+0.25, 0.0, 0.0), 2.52, 1.12, 0.36, f"{p}emi_ion_blue", segs=32, bucket="raw",
               rot=(0.0, math.pi * 0.5, 0.0))
        b.lathe(
            [(0.06, 1.70), (0.72, 0.65), (1.12, -0.95), (0.95, -1.20)],
            center=(+0.05, 0.0, 0.0), segs=24, mat=f"{p}titanium_heatblued", bucket="smooth",
            rot=(0.0, -math.pi * 0.5, 0.0), closed=False,
        )
        for vi in range(8):
            a = vi * (math.pi * 0.25)
            b.push_tr((0.0, 0.0, 0.0), (a, 0.0, 0.0))
            b.box((-0.15, +1.78, 0.0), (0.62, 1.48, 0.12), f"{p}blast_soot", bucket="mech")
            b.pop_xform()

        # 12 Overlapping Heavy Scorched Heat-Blued Vectoring Petals + 12 Radial Hydraulic Actuators!
        n_petals = 12
        for pi in range(n_petals):
            a = pi * (2.0 * math.pi / n_petals)
            b.push_tr((-4.35, 0.0, 0.0), (a, 0.0, 0.0))
            b.chamfer_box((0.0, +2.70, 0.0), (3.55, 0.32, 1.24), cut=0.08,
                          mat=f"{p}titanium_heatblued", bucket="mech", rot=(0.0, 0.0, math.radians(+7.0)))
            b.chamfer_box((+0.32, +2.90, 0.0), (2.55, 0.20, 0.96), cut=0.05,
                          mat=f"{p}armor_slate", bucket="plate", rot=(0.0, 0.0, math.radians(+7.0)))
            _vc_piston(b, "cdv7", (+2.05, +3.18, 0.0), (-0.95, +2.82, 0.0), barrel_r=0.095, barrel_frac=0.56)
            b.pop_xform()
        b.add_socket("cowling_fwd", (+6.20, 0.0, 0.0), (+1.0, 0.0, 0.0))

    def build_cdv7_bst_armored_comms_cic_array(b: ShipKitBuilder) -> None:
        """16. Low-profile armored fleet CIC phased-array radar & directional comms mast."""
        p = "cdv7_sc_ext_"
        # Pyramidal sloped armored fleet CIC electronics pedestal (X = -4.3..+4.3, Y = -2.4..+2.4, Z = 0..2.2)
        ped_secs = [
            [(-4.30, -2.40, 0.00), (+4.30, -2.20, 0.00), (+4.30, +2.20, 0.00), (-4.30, +2.40, 0.00)],
            [(-3.40, -1.85, 1.65), (+3.20, -1.65, 1.65), (+3.20, +1.65, 1.65), (-3.40, +1.85, 1.65)],
            [(-2.40, -1.35, 2.35), (+2.20, -1.20, 2.35), (+2.20, +1.20, 2.35), (-2.40, +1.35, 2.35)],
        ]
        b.loft_sections(ped_secs, mat=f"{p}armor_dark", bucket="heavy")
        b.chamfer_box((-0.15, 0.0, 2.42), (4.20, 2.35, 0.28), cut=0.12, mat=f"{p}armor_light", bucket="plate")

        # 4 Canted Flush Fleet AESA Phased-Array Dielectric Panels (Port, Stbd, Fwd, Aft)
        for sy in (-1.0, 1.0):
            b.push_tr((-0.10, sy * 2.02, 1.05), (sy * math.radians(-18.0), 0.0, 0.0))
            b.chamfer_box((0.0, 0.0, 0.0), (4.80, 0.22, 1.12), cut=0.06, mat=f"{p}titanium_machined", bucket="mech")
            b.box((0.0, sy * 0.10, 0.0), (4.35, 0.08, 0.84), f"{p}radar_dielectric", bucket="fine")
            b.pop_xform()
        for sx in (-1.0, 1.0):
            b.push_tr((sx * 3.65, 0.0, 1.05), (0.0, sx * math.radians(24.0), 0.0))
            b.chamfer_box((0.0, 0.0, 0.0), (0.22, 2.80, 0.96), cut=0.06, mat=f"{p}titanium_machined", bucket="mech")
            b.box((sx * 0.10, 0.0, 0.0), (0.08, 2.42, 0.72), f"{p}radar_dielectric", bucket="fine")
            b.pop_xform()

        # Braced lattice fleet radar mast supporting wide armored X-band scanning bar
        for lx in (-1.65, +1.35):
            for ly in (-0.95, +0.95):
                b.beam((lx, ly, 2.40), (lx * 0.65, ly * 0.60, 4.45), 0.24, 0.24, f"{p}truss_steel", bucket="mech")
        b.beam((-1.65, -0.95, 2.55), (+1.35, +0.95, 4.35), 0.15, 0.15, f"{p}titanium_machined", bucket="fine")
        b.beam((+1.35, -0.95, 2.55), (-1.65, +0.95, 4.35), 0.15, 0.15, f"{p}titanium_machined", bucket="fine")
        b.chamfer_box((-0.15, 0.0, 4.55), (1.35, 6.80, 0.44), cut=0.14, mat=f"{p}armor_slate", bucket="mech")
        b.box((+0.55, 0.0, 4.55), (0.14, 5.80, 0.16), f"{p}emi_ion_blue", bucket="raw")
        b.box((-0.15, 0.0, 4.95), (0.36, 0.36, 0.22), f"{p}emi_nav_red", bucket="raw")

        # Armored forward EO/IR tracking dome & twin swept ECM comms whip aerials
        b.chamfer_box((+1.55, 0.0, 2.68), (0.92, 0.84, 0.38), cut=0.08, mat=f"{p}armor_slate", bucket="mech")
        b.sphere((+1.82, 0.0, 2.68), (0.28, 0.24, 0.20), f"{p}optic_lens", u_segs=18, v_segs=12, bucket="smooth")
        for sy in (-1.0, 1.0):
            b.tube((-1.45, sy * 1.05, 2.50), (-3.85, sy * 1.45, 5.05),
                   0.068, f"{p}titanium_machined", segs=12, bucket="smooth", r1=0.022)
            b.sphere((-3.85, sy * 1.45, 5.05), 0.055, f"{p}emi_nav_red", u_segs=10, v_segs=8, bucket="raw")
        b.add_socket("cic_array_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    BESPOKE_BUILDERS: dict[str, Callable[[ShipKitBuilder], None]] = {
        "vdv7_shr_sawtooth_mandible_intake": build_vdv7_shr_sawtooth_mandible_intake,
        "vdv7_shr_faceted_chin_cannon_bay": build_vdv7_shr_faceted_chin_cannon_bay,
        "vdv7_shr_hinged_s1_maintenance_deck": build_vdv7_shr_hinged_s1_maintenance_deck,
        "vdv7_shr_sawtooth_spine_louver_trough": build_vdv7_shr_sawtooth_spine_louver_trough,
        "vdv7_shr_chined_wingroot_strake": build_vdv7_shr_chined_wingroot_strake,
        "vdv7_shr_recessed_elevon_actuator_pod": build_vdv7_shr_recessed_elevon_actuator_pod,
        "vdv7_shr_stealth_2d_vector_nozzle": build_vdv7_shr_stealth_2d_vector_nozzle,
        "vdv7_shr_dorsal_sensor_eots_prism": build_vdv7_shr_dorsal_sensor_eots_prism,
        "cdv7_bst_prow_heavy_turret_barbette": build_cdv7_bst_prow_heavy_turret_barbette,
        "cdv7_bst_flightdeck_recessed_catapult_trench": build_cdv7_bst_flightdeck_recessed_catapult_trench,
        "cdv7_bst_starboard_bridge_island_tier": build_cdv7_bst_starboard_bridge_island_tier,
        "cdv7_bst_flank_ciws_casemate_gallery": build_cdv7_bst_flank_ciws_casemate_gallery,
        "cdv7_bst_broadside_hangar_blast_portal": build_cdv7_bst_broadside_hangar_blast_portal,
        "cdv7_bst_dorsal_radiator_spine_bay": build_cdv7_bst_dorsal_radiator_spine_bay,
        "cdv7_bst_stern_hex_drive_cowling": build_cdv7_bst_stern_hex_drive_cowling,
        "cdv7_bst_armored_comms_cic_array": build_cdv7_bst_armored_comms_cic_array,
    }

    def build_bespoke_part(
        part_id: str,
        mats: dict[str, bpy.types.Material] | None = None,
    ) -> tuple[bpy.types.Object, list[dict[str, Any]]]:
        """Builds a single Varda/Concord V7 bespoke assembly w/ 4K Herringbone-Torus UVs & Coat=0.0."""
        if part_id not in BESPOKE_BUILDERS:
            raise KeyError(f"Unknown Varda/Concord V7 bespoke part_id: {part_id!r}")
        is_shrike = part_id.startswith("vdv7_")
        slots = VDV7_SLOTS if is_shrike else CDV7_SLOTS
        if mats is None:
            mats = build_varda_v7_ext_materials() if is_shrike else build_concord_v7_ext_materials()
        b = ShipKitBuilder(part_id, slots=slots)
        BESPOKE_BUILDERS[part_id](b)
        obj = b.finish(mats)
        uv_pm = 0.52 if is_shrike else 0.50
        project_herringbone_torus_uvs(obj.data, uv_per_meter=uv_pm, cylindrical_wrap=False)
        return obj, b.sockets

    def get_varda_concord_bespoke_part_mesh(
        part_id: str,
        mats: dict[str, bpy.types.Material],
        cache: dict[str, bpy.types.Mesh],
        prefix: str = "vcv7",
    ) -> bpy.types.Mesh:
        """Caches & returns a single bespoke Varda/Concord V7 mesh datablock for instancing."""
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

    def build_and_export_varda_concord_v7_bespoke_kit(
        out_dir: str = VARDA_CONCORD_V7_EXT_OUT_DIR,
        mats: dict[str, bpy.types.Material] | None = None,
        keep_meshes: bool = False,
        only_prefix: str | None = None,
    ) -> tuple[dict[str, Any], dict[str, bpy.types.Mesh]]:
        """Builds & exports all 16 bespoke Varda/Concord V7 exterior assemblies to GLB + manifest."""
        os.makedirs(out_dir, exist_ok=True)
        full_mats = dict(build_varda_concord_v7_ext_materials())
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
            is_shrike = part_id.startswith("vdv7_")
            part_mats = {k: v for k, v in full_mats.items() if k.startswith("vdv7_" if is_shrike else "cdv7_")}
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
                cache_prefix = "vdv7" if is_shrike else "cdv7"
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
            raise RuntimeError(f"Varda/Concord V7 bespoke kit clearcoat audit FAILED: {cc_audit}")

        manifest = {
            "kit_name": "varda_concord_v7_ext",
            "manufacturers": ["Varda Aerospace", "Concord Naval Yards"],
            "version": "v7.0_bespoke_shrike_bastion_exterior_kit",
            "part_count": len(manifest_parts),
            "shrike_part_count": len(SHRIKE_BESPOKE_PARTS),
            "bastion_part_count": len(BASTION_BESPOKE_PARTS),
            "total_tris": total_tris,
            "uv_projection": "herringbone_torus_4k_conformed",
            "clearcoat_audit": cc_audit,
            "parts": manifest_parts,
        }
        man_path = os.path.join(out_dir, "varda_concord_v7_ext_manifest.json")
        with open(man_path, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        print(
            f"[varda_concord_v7_bespoke_kit] EXPORTED {len(manifest_parts)} bespoke GLBs ({total_tris:,d} tris) "
            f"| clearcoat_pass={cc_audit['zero_clearcoat_pass']} -> {out_dir}",
            flush=True,
        )
        return manifest, mesh_cache

    def set_v7_warship_atmospheric_sky(scene: bpy.types.Scene, strength: float = 1.78) -> None:
        """Crisp Polaris-grade high-altitude atmospheric warship sky dome for 155m capital carrier studio."""
        world = bpy.data.worlds.get("V7_WarshipAtmoSky") or bpy.data.worlds.new("V7_WarshipAtmoSky")
        scene.world = world
        world.use_nodes = True
        nt = world.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputWorld")
        bg = nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Strength"].default_value = strength

        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

        mp_c = nt.nodes.new("ShaderNodeMapping")
        mp_c.inputs["Scale"].default_value = (0.65, 0.65, 1.80)
        nt.links.new(tc.outputs["Generated"], mp_c.inputs["Vector"])

        noise_big = nt.nodes.new("ShaderNodeTexNoise")
        noise_big.inputs["Scale"].default_value = 1.55
        noise_big.inputs["Detail"].default_value = 5.0
        noise_big.inputs["Roughness"].default_value = 0.52
        noise_big.inputs["Distortion"].default_value = 0.12
        nt.links.new(mp_c.outputs["Vector"], noise_big.inputs["Vector"])

        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = -0.32
        mr.inputs["From Max"].default_value = 0.48
        nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

        sky_ramp = nt.nodes.new("ShaderNodeValToRGB")
        cr = sky_ramp.color_ramp
        cr.elements[0].position = 0.00
        cr.elements[0].color = (0.145, 0.180, 0.230, 1.0)
        e1 = cr.elements.new(0.28)
        e1.color = (0.285, 0.340, 0.415, 1.0)
        e2 = cr.elements.new(0.46)
        e2.color = (0.540, 0.600, 0.675, 1.0)
        e3 = cr.elements.new(0.70)
        e3.color = (0.165, 0.225, 0.315, 1.0)
        cr.elements[1].position = 0.98
        cr.elements[1].color = (0.048, 0.072, 0.118, 1.0)
        nt.links.new(mr.outputs["Result"], sky_ramp.inputs["Fac"])

        c_ramp = nt.nodes.new("ShaderNodeValToRGB")
        c_ramp.color_ramp.elements[0].position = 0.28
        c_ramp.color_ramp.elements[0].color = (0.82, 0.85, 0.90, 1.0)
        c_ramp.color_ramp.elements[1].position = 0.76
        c_ramp.color_ramp.elements[1].color = (1.18, 1.19, 1.20, 1.0)
        nt.links.new(noise_big.outputs["Fac"], c_ramp.inputs["Fac"])

        mix_sky = nt.nodes.new("ShaderNodeMix")
        mix_sky.data_type = "RGBA"
        mix_sky.blend_type = "MULTIPLY"
        mix_sky.clamp_result = False
        mix_sky.inputs[0].default_value = 0.36
        nt.links.new(sky_ramp.outputs["Color"], mix_sky.inputs[6])
        nt.links.new(c_ramp.outputs["Color"], mix_sky.inputs[7])
        nt.links.new(mix_sky.outputs[2], bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Re-export shared studio helpers so Shrike V7 & Bastion V7 import cleanly from one place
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
        ap = argparse.ArgumentParser(description="Export all 16 Varda/Concord V7 bespoke exterior GLBs")
        ap.add_argument("--out-dir", default=VARDA_CONCORD_V7_EXT_OUT_DIR)
        return ap.parse_args(argv)

    def main() -> int:
        t0 = time.time()
        args = _parse_kit_args()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        build_and_export_varda_concord_v7_bespoke_kit(out_dir=args.out_dir, keep_meshes=False)
        print(f"[varda_concord_v7_bespoke_kit] COMPLETE in {time.time() - t0:.1f}s!", flush=True)
        return 0


if __name__ == "__main__":
    if not _HAS_BLENDER:
        print("Run varda_concord_v7_bespoke_kit.py inside AWS Blender 5.2 via Tools/cloud_gpu.py!", file=sys.stderr)
        raise SystemExit(2)
    raise SystemExit(main())
