#!/usr/bin/env python3
"""Varda Aerospace & Aurelian Works V7 Bespoke Exterior Kit (`varda_aurelian_v7_ext`).

Replaces generic procedurally stamped `sc_ext_*` boxes with 16 hand-sculpted, ship-tailored,
hull-conformed exterior sub-assemblies split cleanly into:
  - 8 Kestrel V7 Varda Asymmetric Twin-Boom Stealth Gunship assemblies (`vdv7_kes_*`)
  - 8 Sovereign V7 Aurelian Vaulted-Saucer / Trussed Salvage-Keel Frigate assemblies (`auv7_sov_*`)

Exported back into `SourceAssets/generated/ship_kits/varda_aurelian_v7_ext/` alongside
`varda_aurelian_v7_ext_manifest.json` to organically expand SpaceGame's bespoke V7 ship library!

Design & Material Laws:
  - Strict ZERO clearcoat (`Coat Weight = 0.0`, `Clearcoat = 0.0`, `Sheen Weight = 0.0`)
  - Dead-matte realistic aerospace metal (`Roughness 0.55-0.80`)
  - ZERO bright toy orange, ZERO muddy olive camo!
  - 4K Star-Citizen Herringbone-Torus UV projection (`project_herringbone_torus_uvs`) with
    continuous arch-wrapped UVs (`cylindrical_wrap=True`) on curved vaulted saucer assemblies!
  - 100% deterministic UE 5.8 Material Instance resolution via `import_modular_kits.py`
  - Reuses `project_herringbone_torus_uvs()`, zero-clearcoat audit & 6-angle Cycles OptiX studio
    helpers from `tessel_v7_bespoke_kit.py`!

Usage (AWS NVIDIA L4 GPU via Tools/cloud_gpu.py — NEVER local Mac Blender):
    python3 Tools/cloud_gpu.py blender Tools/blender/ships_v7/varda_aurelian_v7_bespoke_kit.py \
      --sync-in SourceAssets/generated/ship_textures \
      --sync-out SourceAssets/generated/ship_kits/varda_aurelian_v7_ext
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


VARDA_AURELIAN_V7_EXT_OUT_DIR = os.path.join(
    PROJECT, "SourceAssets", "generated", "ship_kits", "varda_aurelian_v7_ext"
)
VARDA_AURELIAN_V7_EXT_MANIFEST_PATH = os.path.join(
    VARDA_AURELIAN_V7_EXT_OUT_DIR, "varda_aurelian_v7_ext_manifest.json"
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
# 20 Canonical Aurelian Works V7 Exterior Slots (`auv7_sc_ext_*`).
# Every slot carries `sc_ext_` so `import_modular_kits.resolve_material_instance_path()` binds
# 4K Star-Citizen Herringbone-Torus MIs cleanly (0 unmapped, 0 toy orange, 0 olive camo!).
VDV7_KES_SLOTS: list[str] = [f"vdv7_sc_ext_{s}" for s in _SLOT_SUFFIXES]
AUV7_SOV_SLOTS: list[str] = [f"auv7_sc_ext_{s}" for s in _SLOT_SUFFIXES]
VAV7_SLOTS: list[str] = list(VDV7_KES_SLOTS) + list(AUV7_SOV_SLOTS)

# Offline-auditable metadata for all 16 bespoke ship-specific Varda & Aurelian V7 assemblies
BESPOKE_KIT_SPECS: dict[str, dict[str, Any]] = {
    # --- GROUP A: KESTREL V7 VARDA ASYMMETRIC TWIN-BOOM STEALTH GUNSHIP ASSEMBLIES (8 PARTS) ---
    "vdv7_kes_asymmetric_boom_intake": {
        "ship_class": "kestrel_v7",
        "manufacturer": "Varda Aerospace",
        "category": "kestrel_boom_intake",
        "mount_mode": "hull_conformed",
        "dims": (2.75, 1.18, 0.86),
        "desc": "Faceted radar-baffled caret S-duct intake conformed to Kestrel's asymmetric twin-boom nose cheeks",
    },
    "vdv7_kes_twin_boom_crossbrace_trough": {
        "ship_class": "kestrel_v7",
        "manufacturer": "Varda Aerospace",
        "category": "kestrel_spine_trough",
        "mount_mode": "recessed",
        "dims": (3.80, 1.32, 0.22),
        "desc": "Recessed stealth mechanical spine channel linking main fuselage & booms w/ buried cryo/coolant manifold",
    },
    "vdv7_kes_heavy_autocannon_chin_pod": {
        "ship_class": "kestrel_v7",
        "manufacturer": "Varda Aerospace",
        "category": "kestrel_weapons_boom",
        "mount_mode": "recessed",
        "dims": (3.45, 0.76, 0.48),
        "desc": "Armored faceted ventral rotary heavy autocannon pod & flush linkless ammunition feed fairing",
    },
    "vdv7_kes_stealth_missilerack_bay": {
        "ship_class": "kestrel_v7",
        "manufacturer": "Varda Aerospace",
        "category": "kestrel_weapons_boom",
        "mount_mode": "recessed",
        "dims": (3.85, 1.48, 0.34),
        "desc": "Recessed flush ventral/shoulder internal munitions bay doors w/ serrated sawtooth RAM edges & 4 missiles",
    },
    "vdv7_kes_dorsal_thermal_sink_bay": {
        "ship_class": "kestrel_v7",
        "manufacturer": "Varda Aerospace",
        "category": "kestrel_thermal_deck",
        "mount_mode": "recessed",
        "dims": (3.40, 1.12, 0.18),
        "desc": "Carved stealth heat-sink louver deck buried below outer Have-Glass armor skin w/ hooded amber slit",
    },
    "vdv7_kes_canted_tail_stabilizer_root": {
        "ship_class": "kestrel_v7",
        "manufacturer": "Varda Aerospace",
        "category": "kestrel_tail_aero",
        "mount_mode": "hull_conformed",
        "dims": (3.60, 0.92, 0.68),
        "desc": "Faceted canted tail-root fairing w/ buried chrome hydraulic trim actuator & flush chaff/flare cassette",
    },
    "vdv7_kes_sawtooth_twin_exhaust_trough": {
        "ship_class": "kestrel_v7",
        "manufacturer": "Varda Aerospace",
        "category": "kestrel_aft_propulsion",
        "mount_mode": "hull_conformed",
        "dims": (3.10, 1.72, 1.08),
        "desc": "Recessed YF-23/F-22 stealth twin-boom 2D exhaust trough w/ serrated heat-blued trailing vector lips",
    },
    "vdv7_kes_ew_recon_sensor_cheek": {
        "ship_class": "kestrel_v7",
        "manufacturer": "Varda Aerospace",
        "category": "kestrel_ew_recon",
        "mount_mode": "hull_conformed",
        "dims": (2.85, 0.56, 0.72),
        "desc": "Faceted electronic-warfare phased-array SLAR/AESA & EO/IR cheek blister conformed to starboard bow",
    },
    # --- GROUP B: SOVEREIGN V7 AURELIAN VAULTED-SAUCER / SALVAGE-KEEL FRIGATE ASSEMBLIES (8 PARTS) ---
    "auv7_sov_vaulted_saucer_arch_rib": {
        "ship_class": "sovereign_v7",
        "manufacturer": "Aurelian Works",
        "category": "sovereign_vaulted_saucer",
        "mount_mode": "hull_conformed",
        "uv_mode": "cylindrical_arch_wrap",
        "dims": (1.40, 6.20, 1.56),
        "desc": "Compound-curved heavy structural saucer carapace rib conformed to Sovereign's curved dome vault w/ arch-wrapped 4K UVs",
    },
    "auv7_sov_split_carapace_truss_bay": {
        "ship_class": "sovereign_v7",
        "manufacturer": "Aurelian Works",
        "category": "sovereign_vaulted_saucer",
        "mount_mode": "recessed",
        "uv_mode": "cylindrical_arch_wrap",
        "dims": (4.60, 2.35, 0.30),
        "desc": "Deep 0.30m recessed curved mechanical bay holding Aurelian Warren trusses, pressure vessels & warm amber cooling slits",
    },
    "auv7_sov_offset_bridge_brow_housing": {
        "ship_class": "sovereign_v7",
        "manufacturer": "Aurelian Works",
        "category": "sovereign_offset_bridge",
        "mount_mode": "hull_conformed",
        "dims": (6.40, 2.80, 0.62),
        "desc": "Bespoke armored starboard-offset bridge cowl & sensor brow strictly above glass guaranteeing 100% clear command sightlines",
    },
    "auv7_sov_salvage_keel_gantry_rib": {
        "ship_class": "sovereign_v7",
        "manufacturer": "Aurelian Works",
        "category": "sovereign_salvage_keel",
        "mount_mode": "hull_conformed",
        "dims": (3.60, 1.55, 3.15),
        "desc": "Exposed Nostromo-grade structural ventral keel cross-frame, cryo drums & heavy grapple winch rail",
    },
    "auv7_sov_parabolic_ion_cowling": {
        "ship_class": "sovereign_v7",
        "manufacturer": "Aurelian Works",
        "category": "sovereign_outrigger_drives",
        "mount_mode": "hull_conformed",
        "dims": (5.80, 4.40, 3.70),
        "desc": "Sculpted matte warm-chalk & dark gunmetal outrigger parabolic ion thruster cowling w/ 8 radial heat vanes",
    },
    "auv7_sov_radial_docking_airlock_ring": {
        "ship_class": "sovereign_v7",
        "manufacturer": "Aurelian Works",
        "category": "sovereign_vaulted_saucer",
        "mount_mode": "recessed",
        "dims": (2.85, 2.85, 0.36),
        "desc": "Flush curved hull-rim pressurized boarding & cargo transfer airlock collar w/ 8 radial magnetic clamps",
    },
    "auv7_sov_dorsal_sensor_rotodome_cradle": {
        "ship_class": "sovereign_v7",
        "manufacturer": "Aurelian Works",
        "category": "sovereign_offset_bridge",
        "mount_mode": "recessed",
        "dims": (3.90, 3.90, 1.25),
        "desc": "Low-profile recessed deep-space gravimetric survey rotodome cradle & 360-deg phased-scanner ring",
    },
    "auv7_sov_defensive_turret_ring": {
        "ship_class": "sovereign_v7",
        "manufacturer": "Aurelian Works",
        "category": "sovereign_salvage_keel",
        "mount_mode": "recessed",
        "dims": (3.60, 3.60, 1.15),
        "desc": "Sunken armored twin-cannon defensive frigate turret barbette set cleanly into the saucer rim & dorsal spine",
    },
}

BESPOKE_PART_ORDER: list[str] = list(BESPOKE_KIT_SPECS.keys())
KESTREL_BESPOKE_PARTS: list[str] = [
    k for k, v in BESPOKE_KIT_SPECS.items() if v["ship_class"] == "kestrel_v7"
]
SOVEREIGN_BESPOKE_PARTS: list[str] = [
    k for k, v in BESPOKE_KIT_SPECS.items() if v["ship_class"] == "sovereign_v7"
]

BESPOKE_KIT_CONTRACT: dict[str, Any] = {
    "kit_name": "varda_aurelian_v7_ext",
    "manufacturers": ["Varda Aerospace", "Aurelian Works"],
    "part_count": len(BESPOKE_PART_ORDER),
    "kestrel_part_count": len(KESTREL_BESPOKE_PARTS),
    "sovereign_part_count": len(SOVEREIGN_BESPOKE_PARTS),
    "coat_weight": 0.0,
    "roughness_range": [0.55, 0.80],
    "uv_projection": "herringbone_torus_4k_conformed_and_arch_wrapped",
    "out_dir_rel": "SourceAssets/generated/ship_kits/varda_aurelian_v7_ext",
}


def get_v7_bespoke_kit_material_slots() -> list[str]:
    """Returns all 40 canonical GLB material slot names emitted by varda_aurelian_v7_ext."""
    return list(VAV7_SLOTS)


def get_kestrel_v7_kit_material_slots() -> list[str]:
    """Returns the 20 canonical Varda Stealth V7 kit slots (`vdv7_sc_ext_*`)."""
    return list(VDV7_KES_SLOTS)


def get_sovereign_v7_kit_material_slots() -> list[str]:
    """Returns the 20 canonical Aurelian Frigate V7 kit slots (`auv7_sc_ext_*`)."""
    return list(AUV7_SOV_SLOTS)


# ---------------------------------------------------------------------------
# Blender 5.2 Runtime Implementation (Dead-Matte 4K Shaders & 16 Bespoke Parts)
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
        copper_tint: tuple[float, float, float],
        panel_normal_strength: float,
        ao_strength: float,
        light_metallic_scale: float = 0.78,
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
                f"{p}truss_steel", (0.138, 0.152, 0.174),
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
                metallic=0.82, rough_min=0.46, rough_max=0.62, specular=0.33,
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
            f"{p}emi_ion_blue": _make_jewel_emissive(f"{p}emi_ion_blue", (0.18, 0.64, 1.00), strength=7.5),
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

    def build_kestrel_v7_ext_materials(
        uv_scale: float = 0.28,
        panel_normal_strength: float = 0.86,
        ao_strength: float = 0.50,
    ) -> dict[str, bpy.types.Material]:
        """Builds the 20 Have-Glass V dead-matte Varda Gunship V7 PBR shaders (Coat = 0.0!)."""
        return _build_faction_v7_materials(
            "vdv7",
            uv_scale=uv_scale,
            dark_tint=(0.25, 0.28, 0.34),
            slate_tint=(0.48, 0.54, 0.63),
            light_tint=(0.60, 0.65, 0.72),
            blue_tint=(0.17, 0.30, 0.46),
            trim_tint=(0.22, 0.25, 0.30),
            copper_tint=(0.44, 0.26, 0.14),
            panel_normal_strength=panel_normal_strength,
            ao_strength=ao_strength,
            light_metallic_scale=0.90,
            light_metallic_bias=0.08,
            soot_level=0.46,
        )

    def build_sovereign_v7_ext_materials(
        uv_scale: float = 0.22,
        panel_normal_strength: float = 0.84,
        ao_strength: float = 0.48,
    ) -> dict[str, bpy.types.Material]:
        """Builds the 20 Aurelian warm-chalk / battleship-slate / gunship-iron / aged-bronze shaders (Coat = 0.0!)."""
        return _build_faction_v7_materials(
            "auv7",
            uv_scale=uv_scale,
            dark_tint=(0.30, 0.34, 0.40),
            slate_tint=(0.62, 0.68, 0.76),
            light_tint=(0.86, 0.855, 0.82),
            blue_tint=(0.18, 0.34, 0.40),
            trim_tint=(0.24, 0.27, 0.32),
            copper_tint=(0.50, 0.39, 0.23),
            panel_normal_strength=panel_normal_strength,
            ao_strength=ao_strength,
            light_metallic_scale=0.52,
            light_metallic_bias=0.04,
            soot_level=0.40,
        )

    def build_varda_aurelian_v7_ext_materials() -> dict[str, bpy.types.Material]:
        """Builds all 40 Varda + Aurelian V7 bespoke kit shaders together with zero collisions."""
        mats: dict[str, bpy.types.Material] = {}
        mats.update(build_kestrel_v7_ext_materials())
        mats.update(build_sovereign_v7_ext_materials())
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
        bed_z: float = 0.024,
    ) -> None:
        sec0 = [(x, y, z0) for x, y in ob]
        sec1 = [(x, y, z1) for x, y in ot]
        sec2 = [(x, y, z1) for x, y in it]
        sec3 = [(x, y, z0 + bed_z) for x, y in it]
        b.loft_sections(
            [sec0, sec1, sec2, sec3],
            mat=mat,
            bucket=bucket,
            cap_start=False,
            cap_end=False,
            closed_ring=True,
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

    def _va_piston(
        b: ShipKitBuilder,
        prefix: str,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        barrel_r: float = 0.032,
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

    def _va_hinge_knuckle(
        b: ShipKitBuilder,
        prefix: str,
        pos: tuple[float, float, float],
        width: float = 0.16,
        r: float = 0.022,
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

    def _stealth_diamond_missile(
        b: ShipKitBuilder,
        prefix: str,
        center: tuple[float, float, float],
        length: float = 2.40,
        r: float = 0.088,
    ) -> None:
        """Faceted low-observable stealth air-to-surface missile cradled inside Kestrel's bay."""
        p = f"{prefix}_sc_ext_"
        cx, cy, cz = center
        hl = length * 0.5
        secs = [
            [(cx - hl, cy - r * 0.85, cz), (cx - hl, cy, cz - r * 0.72),
             (cx - hl, cy + r * 0.85, cz), (cx - hl, cy, cz + r * 0.72)],
            [(cx + hl * 0.45, cy - r, cz), (cx + hl * 0.45, cy, cz - r * 0.82),
             (cx + hl * 0.45, cy + r, cz), (cx + hl * 0.45, cy, cz + r * 0.82)],
            [(cx + hl, cy - r * 0.14, cz), (cx + hl, cy, cz - r * 0.12),
             (cx + hl, cy + r * 0.14, cz), (cx + hl, cy, cz + r * 0.12)],
        ]
        b.loft_sections(secs, mat=f"{p}armor_slate", bucket="mech")
        b.chamfer_box((cx + hl * 0.52, cy, cz), (0.18, r * 2.08, r * 1.66), cut=0.012,
                      mat=f"{p}armor_stripe_blue", bucket="fine")
        for ang in (math.radians(45.0), math.radians(-45.0)):
            b.box((cx - hl * 0.78, cy, cz), (0.34, r * 3.1, 0.016), f"{p}armor_dark", bucket="fine",
                  rot=(ang, 0.0, 0.0))
        b.cylinder((cx - hl - 0.03, cy, cz), r * 0.54, 0.08, f"{p}blast_soot", segs=12, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))

    # =======================================================================
    # GROUP A: 8 KESTREL V7 VARDA ASYMMETRIC TWIN-BOOM STEALTH ASSEMBLIES
    # =======================================================================

    def build_vdv7_kes_asymmetric_boom_intake(b: ShipKitBuilder) -> None:
        """1. Faceted radar-baffled caret S-duct intake conformed to Kestrel's asymmetric boom nose."""
        p = "vdv7_sc_ext_"
        # Swept asymmetric caret intake cowl (X = +1.38 overhanging forward lip -> -1.36 aft root blend)
        cowl_secs = [
            [(+1.38, -0.46, 0.78), (+0.92, +0.56, 0.70), (+0.50, +0.58, 0.06), (+0.88, -0.52, 0.04)],
            [(+0.20, -0.56, 0.84), (+0.20, +0.58, 0.78), (+0.20, +0.58, 0.02), (+0.20, -0.56, 0.00)],
            [(-1.36, -0.58, 0.86), (-1.36, +0.56, 0.80), (-1.36, +0.54, 0.00), (-1.36, -0.58, 0.00)],
        ]
        b.loft_sections(cowl_secs, mat=f"{p}armor_dark", bucket="heavy", cap_start=False, cap_end=True)

        # Stepped gunship-slate RAM upper aero hood + sawtooth aft tile overlap
        b.loft_sections([
            [(+1.22, -0.40, 0.79), (+0.82, +0.48, 0.71), (+0.82, +0.40, 0.79), (+1.22, -0.32, 0.87)],
            [(-1.28, -0.52, 0.86), (-1.28, +0.48, 0.80), (-1.28, +0.40, 0.88), (-1.28, -0.44, 0.93)],
        ], mat=f"{p}armor_slate", bucket="plate")

        # Sharp brushed-titanium caret razor intake lip framing the radar-baffled throat
        b.beam((+1.38, -0.46, 0.78), (+0.92, +0.56, 0.70), 0.052, 0.068, f"{p}titanium_machined", bucket="mech")
        b.beam((+0.92, +0.56, 0.70), (+0.50, +0.58, 0.06), 0.048, 0.064, f"{p}titanium_machined", bucket="mech")
        b.beam((+0.50, +0.58, 0.06), (+0.88, -0.52, 0.04), 0.046, 0.060, f"{p}titanium_machined", bucket="mech")
        b.beam((+0.88, -0.52, 0.04), (+1.38, -0.46, 0.78), 0.048, 0.064, f"{p}titanium_machined", bucket="mech")

        # Deep radar-baffled dark S-duct plenum + angled boundary-layer diverter ramp + 5 compression vanes
        b.box((-0.12, 0.0, 0.42), (1.42, 0.94, 0.66), f"{p}recess_iron", bucket="mech")
        b.chamfer_box((+0.44, -0.14, 0.42), (0.88, 0.065, 0.64), cut=0.018, mat=f"{p}armor_dark", bucket="mech",
                      rot=(0.0, 0.0, math.radians(-14.0)))
        for vi in range(5):
            vz = 0.16 + vi * 0.130
            vx = 0.56 + (vz - 0.16) * 0.50
            b.box((vx, 0.02, vz), (0.50, 0.90, 0.030), f"{p}truss_steel", bucket="mech",
                  rot=(0.0, math.radians(-18.0), math.radians(-10.0)))

        # Outboard muted Varda steel-blue tactical chevron + recessed boundary-layer bleed gills
        b.chamfer_box((-0.36, +0.57, 0.56), (1.24, 0.048, 0.13), cut=0.015, mat=f"{p}armor_stripe_blue", bucket="fine")
        for bi in range(5):
            b.box((-0.94 + bi * 0.24, +0.575, 0.30), (0.14, 0.040, 0.15), f"{p}recess_iron", bucket="fine",
                  rot=(0.0, 0.0, math.radians(-26.0)))
        for si in range(3):
            b.chamfer_box((-1.26, -0.32 + si * 0.32, 0.87), (0.28, 0.20, 0.032), cut=0.02,
                          mat=f"{p}armor_light", bucket="fine", rot=(0.0, 0.0, math.radians(45.0)))
        b.add_socket("boom_intake_root", (0.0, -0.56, 0.42), (0.0, -1.0, 0.0))

    def build_vdv7_kes_twin_boom_crossbrace_trough(b: ShipKitBuilder) -> None:
        """2. Recessed stealth mechanical spine channel linking main fuselage & port/stbd gun booms."""
        p = "vdv7_sc_ext_"
        ob = _oct2d(1.90, 0.66, 0.22)
        ot = _oct2d(1.80, 0.58, 0.20)
        it = _oct2d(1.62, 0.46, 0.14)
        b.extrude_poly(ob, 0.028, axis="Z", center=(0.0, 0.0, 0.014), mat=f"{p}recess_iron", bucket="plate")
        _tapered_collar(b, ob, ot, it, 0.0, 0.18, mat=f"{p}armor_dark", bucket="heavy")

        # Internal triangulated Warren cross-brace stiffeners bridging the recessed channel
        for xi in range(-4, 5):
            bx = xi * 0.38
            b.box((bx, 0.0, 0.052), (0.050, 0.90, 0.062), f"{p}truss_steel", bucket="mech")
            if xi < 4:
                b.beam((bx, -0.40, 0.056), (bx + 0.38, +0.40, 0.056), 0.036, 0.042, f"{p}truss_steel", bucket="mech")

        # 4 Buried longitudinal cryo-coolant & braided hydraulic cross-boom trunk lines w/ titanium clamps
        for py, pmat, pr in (
            (-0.28, f"{p}pipe_braid", 0.034),
            (-0.12, f"{p}pipe_copper", 0.030),
            (+0.12, f"{p}titanium_machined", 0.028),
            (+0.28, f"{p}pipe_braid", 0.034),
        ):
            b.tube((-1.54, py, 0.108), (+1.54, py, 0.108), pr, pmat, segs=14, bucket="smooth")
            for cx in (-1.10, -0.35, +0.35, +1.10):
                b.box((cx, py, 0.108), (0.072, pr * 2.6, pr * 2.5), f"{p}titanium_machined", bucket="fine")

        # Central recessed cryo distribution manifold block + hooded indirect warm-amber thermal slit
        b.chamfer_box((+0.36, 0.0, 0.118), (0.76, 0.38, 0.096), cut=0.025, mat=f"{p}armor_slate", bucket="mech")
        for gx in (+0.12, +0.36, +0.60):
            b.cylinder((gx, 0.0, 0.168), 0.046, 0.024, f"{p}titanium_machined", segs=14, bucket="fine")
        b.box((-0.96, 0.0, 0.126), (0.88, 0.058, 0.024), f"{p}emi_slit_amber", bucket="raw")
        b.chamfer_box((-0.96, 0.0, 0.178), (0.98, 0.18, 0.038), cut=0.018, mat=f"{p}armor_dark", bucket="mech")

        # Hinged beveled RAM inspection cowling leaves framing port & starboard rim shoulders
        for sy in (-1.0, 1.0):
            b.chamfer_box((+0.84, sy * 0.39, 0.194), (1.48, 0.24, 0.044), cut=0.03, mat=f"{p}armor_slate", bucket="plate")
            b.chamfer_box((-0.84, sy * 0.39, 0.194), (1.48, 0.24, 0.044), cut=0.03, mat=f"{p}armor_dark", bucket="plate")
            b.chamfer_box((+0.84, sy * 0.45, 0.214), (0.88, 0.08, 0.018), cut=0.01, mat=f"{p}armor_stripe_blue", bucket="fine")
            for hx in (-1.30, -0.46, +0.46, +1.30):
                _va_hinge_knuckle(b, "vdv7", (hx, sy * 0.53, 0.184), width=0.14, r=0.020)
                _hex_bolt(b, "vdv7", (hx, sy * 0.35, 0.218), r=0.013, h=0.009)
        b.add_socket("crossbrace_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_vdv7_kes_heavy_autocannon_chin_pod(b: ShipKitBuilder) -> None:
        """3. Armored faceted ventral rotary gun pod & flush ammunition feed fairing."""
        p = "vdv7_sc_ext_"
        # Compound-faceted Have-Glass armored gun shroud loft (X = -1.38 aft -> +0.86 fwd, barrels reach +2.06)
        pod_secs = [
            [(-1.38, -0.36, 0.02), (-1.38, +0.36, 0.02), (-1.38, +0.30, 0.44), (-1.38, -0.30, 0.44)],
            [(+0.15, -0.38, 0.03), (+0.15, +0.38, 0.03), (+0.15, +0.30, 0.46), (+0.15, -0.30, 0.46)],
            [(+0.88, -0.28, 0.10), (+0.88, +0.28, 0.10), (+0.88, +0.22, 0.38), (+0.88, -0.22, 0.38)],
        ]
        b.loft_sections(pod_secs, mat=f"{p}armor_dark", bucket="heavy")

        # Flush underslung linkless ammunition feed fairing hugging the pod rear belly
        feed_secs = [
            [(-1.26, -0.28, -0.06), (-1.26, +0.28, -0.06), (-1.26, +0.32, 0.06), (-1.26, -0.32, 0.06)],
            [(-0.22, -0.24, -0.04), (-0.22, +0.24, -0.04), (-0.22, +0.28, 0.06), (-0.22, -0.28, 0.06)],
            [(+0.42, -0.16,  0.02), (+0.42, +0.16,  0.02), (+0.42, +0.20, 0.08), (+0.42, -0.20, 0.08)],
        ]
        b.loft_sections(feed_secs, mat=f"{p}armor_slate", bucket="plate")

        # Stepped gunship-slate dorsal eyebrow + recessed gas-bleed cooling louvers
        b.chamfer_box((-0.26, 0.0, 0.45), (1.92, 0.50, 0.072), cut=0.035, mat=f"{p}armor_slate", bucket="plate")
        b.box((+0.08, 0.0, 0.475), (0.94, 0.28, 0.034), f"{p}recess_iron", bucket="mech")
        for li in range(8):
            b.box((-0.32 + li * 0.115, 0.0, 0.485), (0.036, 0.24, 0.024), f"{p}truss_steel", bucket="fine",
                  rot=(0.0, math.radians(-26.0), 0.0))

        # Sunken heavy receiver cradle, sawtooth muzzle blast deflectors & twin chrome recoil cylinders
        b.box((-0.18, 0.0, 0.22), (1.84, 0.48, 0.28), f"{p}recess_iron", bucket="mech")
        b.chamfer_box((-0.46, 0.0, 0.22), (1.12, 0.34, 0.24), cut=0.03, mat=f"{p}truss_steel", bucket="mech")
        for sy in (-1.0, 1.0):
            b.chamfer_box((+0.64, sy * 0.28, 0.22), (0.72, 0.06, 0.18), cut=0.015, mat=f"{p}titanium_machined",
                          bucket="mech", rot=(0.0, 0.0, sy * math.radians(-6.0)))
            _va_piston(b, "vdv7", (-0.96, sy * 0.22, 0.22), (+0.34, sy * 0.20, 0.22), barrel_r=0.024, barrel_frac=0.58)

        # Heavy 4-barrel staggered rotary autocannon cluster + machined stabilizer clamps + soot muzzle brake
        b.cylinder((+1.04, 0.0, 0.22), 0.030, 1.98, f"{p}titanium_machined", segs=14, bucket="smooth",
                   rot=(0.0, math.pi * 0.5, 0.0))
        for bi in range(4):
            ba = bi * (math.pi * 0.5) + math.pi * 0.25
            by = math.cos(ba) * 0.064
            bz = 0.22 + math.sin(ba) * 0.064
            b.cylinder((+1.08, by, bz), 0.024, 2.04,
                       f"{p}titanium_heatblued" if bi % 2 == 0 else f"{p}titanium_machined",
                       segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        for cx in (+0.52, +1.06, +1.60, +1.96):
            b.ring((cx, 0.0, 0.22), 0.112, 0.046, 0.056, f"{p}titanium_machined", segs=18, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((+2.06, 0.0, 0.22), 0.104, 0.14, f"{p}blast_soot", segs=16, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))
        b.add_socket("chin_pod_top", (0.0, 0.0, 0.46), (0.0, 0.0, 1.0))

    def build_vdv7_kes_stealth_missilerack_bay(b: ShipKitBuilder) -> None:
        """4. Recessed flush ventral/shoulder internal munitions bay doors w/ serrated edges."""
        p = "vdv7_sc_ext_"
        ob = _oct2d(1.92, 0.74, 0.22)
        ot = _oct2d(1.82, 0.66, 0.20)
        it = _oct2d(1.66, 0.54, 0.14)
        b.extrude_poly(ob, 0.032, axis="Z", center=(0.0, 0.0, 0.016), mat=f"{p}recess_iron", bucket="heavy")
        _tapered_collar(b, ob, ot, it, 0.0, 0.28, mat=f"{p}armor_dark", bucket="heavy")

        # Internal longitudinal munitions strongback rail + 5 cross-bulkheads + 4 low-observable stealth missiles!
        b.chamfer_box((0.0, 0.0, 0.095), (3.18, 0.16, 0.10), cut=0.02, mat=f"{p}truss_steel", bucket="mech")
        for rx in (-1.35, -0.68, 0.0, +0.68, +1.35):
            b.box((rx, 0.0, 0.068), (0.055, 1.06, 0.088), f"{p}truss_steel", bucket="mech")
        for my, mz in ((-0.36, 0.145), (-0.13, 0.145), (+0.13, 0.145), (+0.36, 0.145)):
            _stealth_diamond_missile(b, "vdv7", (+0.04, my, mz), length=2.68, r=0.072)
            for sx in (-0.85, +0.65):
                b.box((sx, my, 0.085), (0.08, 0.12, 0.08), f"{p}titanium_machined", bucket="fine")

        # Flush serrated sawtooth RAM bay doors framing the munitions recess (partially cracked for mechanical read!)
        for sy in (-1.0, 1.0):
            b.push_tr((0.0, sy * 0.60, 0.285), (sy * math.radians(-18.0), 0.0, 0.0))
            b.chamfer_box((0.0, -sy * 0.14, 0.018), (3.24, 0.30, 0.042), cut=0.02, mat=f"{p}armor_slate", bucket="plate")
            # Sawtooth RAM serration teeth along door closing seam!
            for ti in range(7):
                tx = -1.26 + ti * 0.42
                b.chamfer_box((tx, -sy * 0.28, 0.022), (0.24, 0.18, 0.030), cut=0.015,
                              mat=f"{p}armor_light", bucket="fine", rot=(0.0, 0.0, math.radians(45.0)))
            b.pop_xform()
            for hx in (-1.20, 0.0, +1.20):
                _va_hinge_knuckle(b, "vdv7", (hx, sy * 0.62, 0.275), width=0.16, r=0.020)
            for ax in (-0.75, +0.75):
                _va_piston(b, "vdv7", (ax, sy * 0.50, 0.12), (ax, sy * 0.44, 0.27), barrel_r=0.020, barrel_frac=0.55)
        b.add_socket("missile_bay_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_vdv7_kes_dorsal_thermal_sink_bay(b: ShipKitBuilder) -> None:
        """5. Carved stealth heat-sink louver deck buried below outer Have-Glass armor skin."""
        p = "vdv7_sc_ext_"
        ob = _oct2d(1.70, 0.56, 0.18)
        ot = _oct2d(1.62, 0.50, 0.16)
        it = _oct2d(1.46, 0.39, 0.12)
        b.extrude_poly(ob, 0.024, axis="Z", center=(0.0, 0.0, 0.012), mat=f"{p}recess_iron", bucket="plate")
        _tapered_collar(b, ob, ot, it, 0.0, 0.145, mat=f"{p}armor_dark", bucket="heavy")

        # Sawtooth RAM flanking coaming rails & machined titanium thermal divider spine
        for sy in (-1.0, 1.0):
            b.chamfer_box((0.0, sy * 0.45, 0.156), (3.02, 0.14, 0.038), cut=0.018, mat=f"{p}armor_slate", bucket="plate")
            for si in range(7):
                sx = -1.26 + si * 0.42
                b.chamfer_box((sx, sy * 0.38, 0.164), (0.20, 0.15, 0.024), cut=0.015, mat=f"{p}armor_light",
                              bucket="fine", rot=(0.0, 0.0, math.radians(45.0)))
        b.chamfer_box((0.0, 0.0, 0.118), (2.94, 0.092, 0.062), cut=0.014, mat=f"{p}titanium_machined", bucket="mech")

        # Dual staggered banks of 14 angled dark radar-absorbent heat-sink louver fins
        for sy in (-0.21, +0.21):
            for i in range(14):
                lx = -1.30 + i * 0.20
                b.box((lx, sy, 0.082), (0.040, 0.27, 0.084), f"{p}truss_steel", bucket="mech",
                      rot=(0.0, math.radians(-30.0), 0.0))

        # Buried cryo manifold headers + hooded aft warm-amber thermal bleed slit
        b.tube((-1.38, -0.075, 0.062), (+1.38, -0.075, 0.062), 0.022, f"{p}pipe_copper", segs=12, bucket="smooth")
        b.tube((-1.38, +0.075, 0.062), (+1.38, +0.075, 0.062), 0.022, f"{p}pipe_braid", segs=12, bucket="smooth")
        b.box((-1.36, 0.0, 0.098), (0.08, 0.58, 0.022), f"{p}emi_slit_amber", bucket="raw")
        b.chamfer_box((-1.40, 0.0, 0.148), (0.28, 0.72, 0.038), cut=0.02, mat=f"{p}armor_dark", bucket="mech")
        b.add_socket("thermal_sink_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_vdv7_kes_canted_tail_stabilizer_root(b: ShipKitBuilder) -> None:
        """6. Faceted canted tail-root fairing w/ buried hydraulic trim actuator & chaff bank."""
        p = "vdv7_sc_ext_"
        # Multi-station diamond-faceted aerodynamic tail-root fillet loft (X = +1.80 fwd -> -1.80 aft)
        root_secs = [
            [(+1.80, -0.10, 0.00), (+1.80, +0.10, 0.00), (+1.80, +0.06, 0.18), (+1.80, -0.06, 0.18)],
            [(+0.70, -0.42, 0.00), (+0.70, +0.42, 0.00), (+0.70, +0.26, 0.62), (+0.70, -0.26, 0.62)],
            [(-0.55, -0.46, 0.00), (-0.55, +0.46, 0.00), (-0.55, +0.28, 0.68), (-0.55, -0.28, 0.68)],
            [(-1.80, -0.26, 0.02), (-1.80, +0.26, 0.02), (-1.80, +0.14, 0.36), (-1.80, -0.14, 0.36)],
        ]
        b.loft_sections(root_secs, mat=f"{p}armor_dark", bucket="heavy")

        # Stepped gunship-slate dorsal root collar & brushed-titanium leading erosion blade
        b.chamfer_box((-0.05, 0.0, 0.66), (1.76, 0.48, 0.075), cut=0.04, mat=f"{p}armor_slate", bucket="plate")
        b.beam((+1.80, 0.0, 0.10), (+0.70, 0.0, 0.64), 0.065, 0.088, f"{p}titanium_machined", bucket="mech")

        # Buried aft hydraulic trim actuator pocket + gleaming chrome linkage & hinge clevis
        b.box((-1.15, 0.0, 0.30), (0.98, 0.32, 0.24), f"{p}recess_iron", bucket="mech")
        for sy in (-0.11, +0.11):
            _va_piston(b, "vdv7", (-0.68, sy, 0.30), (-1.62, sy, 0.24), barrel_r=0.028, barrel_frac=0.54)
        _va_hinge_knuckle(b, "vdv7", (-1.64, 0.0, 0.24), width=0.26, r=0.028)

        # Flush recessed 4x3 hexagonal chaff/flare countermeasure dispenser cassette on flank cheek
        for sy in (-1.0, 1.0):
            b.push_tr((+0.12, sy * 0.38, 0.34), (sy * math.radians(-16.0), 0.0, 0.0))
            b.chamfer_box((0.0, 0.0, 0.0), (0.86, 0.075, 0.30), cut=0.02, mat=f"{p}titanium_machined", bucket="mech")
            b.box((0.0, sy * 0.015, 0.0), (0.76, 0.055, 0.22), f"{p}recess_iron", bucket="mech")
            for ci in range(4):
                for ri in range(2):
                    cx = -0.24 + ci * 0.16
                    cz = -0.055 + ri * 0.11
                    b.cylinder((cx, sy * 0.036, cz), 0.034, 0.036, f"{p}blast_soot", segs=6, bucket="fine",
                               rot=(math.pi * 0.5, 0.0, 0.0))
            b.pop_xform()
        b.chamfer_box((+0.88, 0.0, 0.44), (0.58, 0.36, 0.040), cut=0.015, mat=f"{p}armor_stripe_blue", bucket="fine",
                      rot=(0.0, math.radians(-22.0), 0.0))
        b.box((-0.10, +0.34, 0.56), (0.42, 0.036, 0.024), f"{p}emi_slit_amber", bucket="raw")
        b.add_socket("tail_root_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_vdv7_kes_sawtooth_twin_exhaust_trough(b: ShipKitBuilder) -> None:
        """7. Recessed stealth twin-boom 2D exhaust trough w/ serrated heat-blued trailing lips."""
        p = "vdv7_sc_ext_"
        # Faceted diamond-chamfered Have-Glass outer 2D nozzle shroud (X = +1.35 fwd -> -0.35 aft)
        outer_r = _oct2d(0.84, 0.52, 0.18)
        inner_r = _oct2d(0.68, 0.38, 0.12)
        b.hollow_frame_extrude(
            outer_r, inner_r, 1.70, axis="X", center=(+0.50, 0.0, 0.54), mat=f"{p}armor_dark", bucket="heavy"
        )

        # Stepped gunship-slate dorsal hood + muted steel-blue band + recessed bleed-air louvers
        b.chamfer_box((+0.58, 0.0, 1.04), (1.38, 1.24, 0.095), cut=0.05, mat=f"{p}armor_slate", bucket="plate")
        b.chamfer_box((-0.12, 0.0, 1.03), (0.42, 1.30, 0.078), cut=0.04, mat=f"{p}armor_stripe_blue", bucket="fine")
        b.box((+0.60, 0.0, 1.05), (0.94, 0.68, 0.055), f"{p}recess_iron", bucket="mech")
        for i in range(7):
            b.box((+0.96 - i * 0.14, 0.0, 1.07), (0.040, 0.62, 0.028), f"{p}truss_steel", bucket="fine",
                  rot=(0.0, math.radians(-26.0), 0.0))

        # Deep scorched blast-soot 2D afterburner cavity + deep-set ion plasma throat + radar-blocker grid
        b.hollow_frame_extrude(
            _oct2d(0.66, 0.36, 0.10), _oct2d(0.56, 0.27, 0.08), 1.48,
            axis="X", center=(+0.34, 0.0, 0.54), mat=f"{p}blast_soot", bucket="mech",
        )
        b.box((+0.64, 0.0, 0.54), (0.12, 1.08, 0.52), f"{p}emi_ion_blue", bucket="raw")
        for gy in (-0.34, 0.0, +0.34):
            b.box((+0.48, gy, 0.54), (0.18, 0.046, 0.52), f"{p}blast_soot", bucket="mech")
        b.box((+0.48, 0.0, 0.54), (0.18, 1.10, 0.048), f"{p}blast_soot", bucket="mech")

        # Articulated Upper & Lower Sawtooth-Chevron 2D Vectoring Paddles (X = -0.35 -> -1.10)
        for sz, pitch_deg in ((+1.0, -9.5), (-1.0, +9.5)):
            pz = 0.54 + sz * 0.44
            b.push_tr((-0.68, 0.0, pz), (0.0, math.radians(pitch_deg), 0.0))
            b.chamfer_box((0.0, 0.0, sz * 0.036), (0.70, 1.24, 0.068), cut=0.03, mat=f"{p}armor_slate", bucket="plate")
            for pi in range(5):
                py = -0.48 + pi * 0.24
                b.chamfer_box((-0.14, py, -sz * 0.025), (0.58, 0.22, 0.036), cut=0.02,
                              mat=f"{p}titanium_heatblued", bucket="mech", rot=(0.0, 0.0, math.radians(45.0)))
            b.pop_xform()

        # YF-23 Black Widow Extended Lower Heat-Blued Stealth Blast Trough Deck (X = -0.35 -> -1.72!)
        b.chamfer_box((-1.02, 0.0, 0.14), (1.42, 1.34, 0.14), cut=0.08, mat=f"{p}titanium_heatblued", bucket="heavy")
        for sy in (-1.0, 1.0):
            # Angled RAM trough cheek walls flanking the scorched exhaust floor
            b.chamfer_box((-0.98, sy * 0.72, 0.34), (1.36, 0.14, 0.34), cut=0.04, mat=f"{p}armor_dark", bucket="mech",
                          rot=(sy * math.radians(16.0), 0.0, 0.0))
            # Recessed side vectoring hydraulic actuator pockets & chrome pushrods
            b.chamfer_box((+0.32, sy * 0.84, 0.54), (1.16, 0.14, 0.46), cut=0.04, mat=f"{p}armor_slate", bucket="mech")
            b.box((+0.24, sy * 0.87, 0.54), (0.90, 0.09, 0.28), f"{p}recess_iron", bucket="mech")
            for sz in (-1.0, 1.0):
                _va_piston(b, "vdv7", (+0.62, sy * 0.88, 0.54 + sz * 0.18), (-0.64, sy * 0.68, 0.54 + sz * 0.42),
                           barrel_r=0.028, barrel_frac=0.56)
        b.add_socket("exhaust_mount_fwd", (+1.35, 0.0, 0.54), (+1.0, 0.0, 0.0))

    def build_vdv7_kes_ew_recon_sensor_cheek(b: ShipKitBuilder) -> None:
        """8. Faceted electronic-warfare phased-array cheek blister conformed to starboard bow."""
        p = "vdv7_sc_ext_"
        # Compound-faceted diamond SLAR/EW cheek blister (X = -1.42 aft -> +1.42 fwd, Y = 0 root -> +0.54 out)
        blister_secs = [
            [(-1.42, 0.00, -0.34), (-1.42, 0.26, -0.22), (-1.42, 0.30, +0.22), (-1.42, 0.00, +0.34)],
            [(-0.35, 0.00, -0.36), (-0.35, 0.48, -0.24), (-0.35, 0.52, +0.24), (-0.35, 0.00, +0.36)],
            [(+0.75, 0.00, -0.32), (+0.75, 0.46, -0.20), (+0.75, 0.48, +0.20), (+0.75, 0.00, +0.32)],
            [(+1.42, 0.00, -0.18), (+1.42, 0.18, -0.10), (+1.42, 0.18, +0.10), (+1.42, 0.00, +0.18)],
        ]
        b.loft_sections(blister_secs, mat=f"{p}armor_dark", bucket="heavy")

        # Flush dual-panel dark radar-dielectric SLAR / AESA phased array framed in machined titanium
        b.chamfer_box((-0.18, 0.50, 0.0), (1.76, 0.075, 0.44), cut=0.025, mat=f"{p}titanium_machined", bucket="mech")
        for sx in (-0.58, +0.22):
            b.box((sx, 0.532, 0.0), (0.76, 0.032, 0.34), f"{p}radar_dielectric", bucket="fine")
        for bx in (-0.98, -0.18, +0.62):
            for bz in (-0.18, +0.18):
                b.push_tr((bx, 0.54, bz), (-math.pi * 0.5, 0.0, 0.0))
                _hex_bolt(b, "vdv7", (0.0, 0.0, 0.0), r=0.014, h=0.010)
                b.pop_xform()

        # Forward faceted sapphire-smoked EO/IR targeting prism window recessed under armored brow
        b.chamfer_box((+0.96, 0.34, 0.0), (0.50, 0.18, 0.28), cut=0.03, mat=f"{p}armor_slate", bucket="mech",
                      rot=(0.0, 0.0, math.radians(-22.0)))
        b.box((+1.06, 0.40, 0.0), (0.34, 0.08, 0.18), f"{p}optic_lens", bucket="raw",
              rot=(0.0, 0.0, math.radians(-22.0)))

        # Rear recessed avionics cooling micro-gills + muted steel-blue upper stripe + twin ECM blade aerials
        b.box((-1.16, 0.34, 0.0), (0.38, 0.09, 0.34), f"{p}recess_iron", bucket="mech",
              rot=(0.0, 0.0, math.radians(16.0)))
        for gi in range(5):
            b.box((-1.28 + gi * 0.06, 0.37, 0.0), (0.024, 0.05, 0.28), f"{p}truss_steel", bucket="fine",
                  rot=(0.0, 0.0, math.radians(22.0)))
        b.chamfer_box((+0.05, 0.26, +0.34), (1.42, 0.18, 0.034), cut=0.015, mat=f"{p}armor_stripe_blue", bucket="fine")
        for ax, az in ((-0.75, +0.38), (-1.10, -0.36)):
            b.tube((ax, 0.24, az), (ax - 0.52, 0.34, az + (0.28 if az > 0 else -0.24)),
                   0.018, f"{p}titanium_machined", segs=10, bucket="smooth", r1=0.007)
        b.add_socket("sensor_cheek_root", (0.0, 0.0, 0.0), (0.0, -1.0, 0.0))

    # =======================================================================
    # GROUP B: 8 SOVEREIGN V7 AURELIAN VAULTED-SAUCER / SALVAGE-KEEL ASSEMBLIES
    # =======================================================================

    def build_auv7_sov_vaulted_saucer_arch_rib(b: ShipKitBuilder) -> None:
        """9. Compound-curved heavy structural saucer carapace rib conformed to Sovereign's curved dome vault!"""
        p = "auv7_sc_ext_"
        # Parametric arch matching Sovereign's cos^0.84 / sin^0.88 super-elliptical upper saucer vault
        n_seg = 11
        web_secs = []
        cap_secs = []
        chalk_secs = []
        for i in range(n_seg):
            u = i / (n_seg - 1)
            ang = u * (math.pi * 0.48)
            cy = math.pow(max(0.0, math.cos(ang)), 0.84)
            sz = math.pow(max(0.0, math.sin(ang)), 0.88)
            y = (1.0 - cy) * 6.20 - 3.10
            z = sz * 1.56
            ny = max(0.14, cy)
            nz = max(0.14, sz)
            nl = math.hypot(ny, nz)
            ny, nz = ny / nl, nz / nl

            # Wide gunship-iron structural web flange sitting flush along saucer expansion bay seam
            w_h = 0.68 - 0.16 * u
            web_secs.append([
                (-w_h, y, z - 0.10), (+w_h, y, z - 0.10),
                (+w_h * 0.80, y - ny * 0.20, z + nz * 0.20), (-w_h * 0.80, y - ny * 0.20, z + nz * 0.20),
            ])
            # Stepped battleship-slate curved carapace spine rib cap
            c_h = 0.40 - 0.10 * u
            cap_secs.append([
                (-c_h, y - ny * 0.18, z + nz * 0.18), (+c_h, y - ny * 0.18, z + nz * 0.18),
                (+c_h * 0.74, y - ny * 0.30, z + nz * 0.30), (-c_h * 0.74, y - ny * 0.30, z + nz * 0.30),
            ])
            # Warm-chalk crown bevel inlay following arch curvature
            k_h = 0.18 - 0.04 * u
            chalk_secs.append([
                (-k_h, y - ny * 0.28, z + nz * 0.28), (+k_h, y - ny * 0.28, z + nz * 0.28),
                (+k_h * 0.76, y - ny * 0.34, z + nz * 0.34), (-k_h * 0.76, y - ny * 0.34, z + nz * 0.34),
            ])
            # Machined titanium expansion clamp cleats & oxidized aged-bronze bolts at quarter stations
            if i in (2, 5, 8):
                rot_x = math.atan2(ny, nz)
                b.chamfer_box((0.0, y - ny * 0.24, z + nz * 0.24), (1.02, 0.28, 0.16), cut=0.035,
                              mat=f"{p}titanium_machined", bucket="mech", rot=(rot_x, 0.0, 0.0))
                b.box((0.0, y - ny * 0.32, z + nz * 0.32), (0.56, 0.10, 0.048), f"{p}armor_stripe_blue",
                      bucket="fine", rot=(rot_x, 0.0, 0.0))
                for sx in (-0.38, +0.38):
                    b.cylinder((sx, y - ny * 0.32, z + nz * 0.32), 0.040, 0.045, f"{p}pipe_copper", segs=8,
                               bucket="fine", rot=(rot_x, 0.0, 0.0))

        b.loft_sections(web_secs, mat=f"{p}armor_dark", bucket="heavy")
        b.loft_sections(cap_secs, mat=f"{p}armor_slate", bucket="plate")
        b.loft_sections(chalk_secs, mat=f"{p}armor_light", bucket="plate")
        b.add_socket("arch_rib_mid", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_auv7_sov_split_carapace_truss_bay(b: ShipKitBuilder) -> None:
        """10. Deep 0.30m recessed curved mechanical bay holding Aurelian Warren trusses, pressure vessels & warm amber slits."""
        p = "auv7_sc_ext_"
        # Gently arch-cambered 0.30m deep recessed pocket frame (matches Sovereign's split curved carapace cutouts!)
        # Local Z = 0.00 is recessed bed floor; Z = +0.30 is flush warm-chalk carapace rim!
        ob = _oct2d(2.30, 1.18, 0.26)
        ot = _oct2d(2.18, 1.08, 0.22)
        it = _oct2d(1.98, 0.90, 0.16)
        b.extrude_poly(ob, 0.036, axis="Z", center=(0.0, 0.0, 0.018), mat=f"{p}recess_iron", bucket="heavy")
        _tapered_collar(b, ob, ot, it, 0.0, 0.30, mat=f"{p}armor_dark", bucket="heavy", bed_z=0.030)

        # Flush warm-chalk & battleship-slate perimeter framing bezels curving subtly over Y camber
        for sy in (-1.0, 1.0):
            b.chamfer_box((0.0, sy * 1.00, 0.295), (4.16, 0.24, 0.068), cut=0.03,
                          mat=f"{p}armor_light", bucket="plate", rot=(sy * math.radians(-5.0), 0.0, 0.0))
        for sx in (-2.08, +2.08):
            b.chamfer_box((sx, 0.0, 0.295), (0.24, 1.96, 0.068), cut=0.03, mat=f"{p}armor_slate", bucket="plate")

        # Exposed Aurelian triangulated Warren space-frame trusses bridging the deep 0.30m bay
        truss_xs = [-1.80, -1.20, -0.60, 0.00, +0.60, +1.20, +1.80]
        for ti, tx in enumerate(truss_xs):
            b.beam((tx, -0.86, 0.11), (tx, +0.86, 0.11), 0.075, 0.085, f"{p}truss_steel", bucket="mech")
            if ti < len(truss_xs) - 1:
                tx_n = truss_xs[ti + 1]
                b.beam((tx, -0.82, 0.11), (tx_n, +0.82, 0.11), 0.056, 0.064, f"{p}titanium_machined", bucket="mech")
                b.beam((tx, +0.82, 0.11), (tx_n, -0.82, 0.11), 0.048, 0.056, f"{p}truss_steel", bucket="mech")

        # Twin pressurized Aurelian cryo/coolant cylinders strapped w/ oxidized aged-bronze bands!
        for sy in (-0.48, +0.48):
            b.cylinder((0.0, sy, 0.185), 0.145, 3.62, f"{p}armor_slate", segs=20, bucket="smooth",
                       rot=(0.0, math.pi * 0.5, 0.0))
            for bx in (-1.35, -0.45, +0.45, +1.35):
                b.ring((bx, sy, 0.185), 0.172, 0.140, 0.075, f"{p}pipe_copper", segs=20, bucket="mech",
                       rot=(0.0, math.pi * 0.5, 0.0))

        # Central high-pressure cryo manifold pipes + recessed warm amber-dim cooling slits under shadow baffles!
        b.tube((-1.86, -0.14, 0.215), (+1.86, -0.14, 0.215), 0.046, f"{p}pipe_braid", segs=14, bucket="smooth")
        b.tube((-1.86, +0.14, 0.215), (+1.86, +0.14, 0.215), 0.042, f"{p}pipe_copper", segs=14, bucket="smooth")
        for sx in (-1.05, +1.05):
            b.box((sx, 0.0, 0.235), (1.36, 0.068, 0.026), f"{p}emi_slit_amber", bucket="raw")
            # Overhanging matte baffle hood shielding direct glare -> authentic indirect amber pocket glow!
            b.chamfer_box((sx, 0.0, 0.295), (1.52, 0.28, 0.048), cut=0.02, mat=f"{p}armor_dark", bucket="mech")
        b.add_socket("split_bay_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_auv7_sov_offset_bridge_brow_housing(b: ShipKitBuilder) -> None:
        """11. Bespoke armored starboard-offset bridge cowl & sensor brow (100% ABOVE window glass!)."""
        p = "auv7_sc_ext_"
        # Sculpted tapered roof shroud conforming cleanly atop Sovereign's cantilevered bridge roof (Z = 0..0.62)
        cowl_secs = [
            [(-3.20, -1.38, 0.00), (-3.20, +1.38, 0.00), (-3.20, +1.02, 0.56), (-3.20, -1.02, 0.56)],
            [(+0.20, -1.36, 0.00), (+0.20, +1.36, 0.00), (+0.20, +0.96, 0.52), (+0.20, -0.96, 0.52)],
            [(+2.45, -1.16, 0.00), (+2.45, +1.16, 0.00), (+2.45, +0.76, 0.38), (+2.45, -0.76, 0.38)],
            [(+3.20, -0.82, 0.00), (+3.20, +0.82, 0.00), (+3.20, +0.52, 0.22), (+3.20, -0.52, 0.22)],
        ]
        b.loft_sections(cowl_secs, mat=f"{p}armor_slate", bucket="heavy")

        # Twin split warm-chalk shoulder cowls framing a deep recessed dorsal sensor/conduit channel
        for sy in (-1.0, 1.0):
            b.chamfer_box((-0.45, sy * 0.86, 0.54), (4.80, 0.62, 0.14), cut=0.06, mat=f"{p}armor_light", bucket="plate")
            b.chamfer_box((-0.60, sy * 1.24, 0.30), (4.40, 0.10, 0.16), cut=0.025, mat=f"{p}armor_stripe_blue", bucket="fine")
        b.box((-0.35, 0.0, 0.42), (4.85, 1.04, 0.16), f"{p}recess_iron", bucket="mech")

        # Recessed cryo-coolant & power trunks + thermal louver banks buried in bridge roof channel
        for py, pmat in ((-0.32, f"{p}pipe_braid"), (+0.32, f"{p}pipe_copper")):
            b.tube((-2.65, py, 0.48), (+2.05, py, 0.48), 0.048, pmat, segs=14, bucket="smooth")
        for li in range(12):
            lx = -2.35 + li * 0.36
            b.box((lx, 0.0, 0.45), (0.055, 0.46, 0.095), f"{p}truss_steel", bucket="mech",
                  rot=(0.0, math.radians(-26.0), 0.0))

        # Sloped forward AESA navigation radar array + armored optical LIDAR brow pod + aged-bronze brow trim
        b.chamfer_box((+2.35, 0.0, 0.36), (1.08, 1.04, 0.14), cut=0.04, mat=f"{p}titanium_machined", bucket="mech",
                      rot=(0.0, math.radians(12.0), 0.0))
        b.box((+2.42, 0.0, 0.42), (0.86, 0.84, 0.045), f"{p}radar_dielectric", bucket="fine",
              rot=(0.0, math.radians(12.0), 0.0))
        b.chamfer_box((+3.08, 0.0, 0.22), (0.34, 0.62, 0.14), cut=0.03, mat=f"{p}armor_dark", bucket="mech")
        b.box((+3.22, 0.0, 0.22), (0.06, 0.42, 0.075), f"{p}optic_lens", bucket="raw")
        b.box((+3.18, 0.0, 0.08), (0.14, 1.56, 0.055), f"{p}pipe_copper", bucket="fine")

        # Twin swept aft command comms aerials & restrained hooded bridge-brow flood slits
        for sy in (-0.82, +0.82):
            b.chamfer_box((-2.45, sy, 0.60), (0.54, 0.22, 0.20), cut=0.03, mat=f"{p}armor_dark", bucket="mech")
            b.tube((-2.50, sy, 0.68), (-3.85, sy * 1.12, 1.48), 0.030, f"{p}titanium_machined",
                   segs=12, bucket="smooth", r1=0.010)
            b.box((+1.85, sy * 1.28, 0.28), (0.48, 0.048, 0.032), f"{p}emi_slit_amber", bucket="raw")
        b.add_socket("bridge_brow_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_auv7_sov_salvage_keel_gantry_rib(b: ShipKitBuilder) -> None:
        """12. Exposed Nostromo-grade structural ventral keel cross-frame & grapple winch rail."""
        p = "auv7_sc_ext_"
        # Heavy vertical gunship-iron structural keel H-frame columns (X = -1.65 & +1.65, Z = 0..3.15)
        for sx in (-1.62, +1.62):
            b.chamfer_box((sx, 0.22, 1.56), (0.38, 0.48, 3.12), cut=0.06, mat=f"{p}armor_dark", bucket="heavy")
            b.chamfer_box((sx, 0.44, 1.56), (0.20, 0.16, 2.96), cut=0.03, mat=f"{p}armor_slate", bucket="mech")

        # Upper & Lower longitudinal keel stringer chords + triangulated titanium Nostromo X-trusses!
        b.chamfer_box((0.0, 0.22, 2.98), (3.60, 0.56, 0.30), cut=0.05, mat=f"{p}armor_slate", bucket="heavy")
        b.chamfer_box((0.0, 0.22, 0.16), (3.60, 0.56, 0.30), cut=0.05, mat=f"{p}armor_dark", bucket="heavy")
        b.beam((-1.55, 0.46, 0.26), (+1.55, 0.46, 2.86), 0.15, 0.17, f"{p}titanium_machined", bucket="mech")
        b.beam((-1.55, 0.46, 2.86), (+1.55, 0.46, 0.26), 0.13, 0.15, f"{p}truss_steel", bucket="mech")

        # Recessed keel mechanical bulkhead service pocket behind the X-truss
        b.box((0.0, 0.10, 1.56), (2.85, 0.22, 2.38), f"{p}recess_iron", bucket="mech")
        for li in range(8):
            b.box((-1.05 + li * 0.30, 0.22, 2.25), (0.06, 0.12, 0.52), f"{p}truss_steel", bucket="fine",
                  rot=(0.0, 0.0, math.radians(-22.0)))

        # Exposed pressurized salvage cryo drum strapped w/ oxidized aged-bronze bands + cryo/hydraulic umbilical pipes
        b.cylinder((0.0, 0.68, 0.92), 0.36, 2.68, f"{p}armor_slate", segs=22, bucket="smooth",
                   rot=(0.0, math.pi * 0.5, 0.0))
        for bx in (-0.95, 0.0, +0.95):
            b.ring((bx, 0.68, 0.92), 0.41, 0.35, 0.13, f"{p}pipe_copper", segs=22, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))
        b.tube((-1.55, 0.56, 1.72), (+1.55, 0.56, 1.72), 0.068, f"{p}pipe_braid", segs=14, bucket="smooth")
        b.tube((-1.55, 0.56, 1.98), (+1.55, 0.56, 1.98), 0.062, f"{p}pipe_copper", segs=14, bucket="smooth")

        # Cantilevered Grapple Winch Gantry I-Beam Rail + Sliding Trolley Block + Chrome Hydraulic Tensioner!
        b.chamfer_box((0.0, 1.12, 2.66), (3.56, 0.34, 0.24), cut=0.04, mat=f"{p}titanium_machined", bucket="heavy")
        for sx in (-1.45, +1.45):
            b.beam((sx, 0.42, 2.90), (sx, 1.12, 2.70), 0.22, 0.26, f"{p}armor_dark", bucket="heavy")
            b.beam((sx, 0.42, 1.95), (sx, 1.06, 2.58), 0.14, 0.16, f"{p}truss_steel", bucket="mech")
        # Heavy salvage winch trolley & grapple shackle hung cleanly on rail
        b.chamfer_box((+0.15, 1.12, 2.42), (0.86, 0.46, 0.36), cut=0.05, mat=f"{p}armor_slate", bucket="mech")
        b.cylinder((+0.15, 1.12, 2.24), 0.16, 0.52, f"{p}pipe_copper", segs=18, bucket="mech",
                   rot=(math.pi * 0.5, 0.0, 0.0))
        _va_piston(b, "auv7", (-1.15, 1.12, 2.46), (-0.28, 1.12, 2.46), barrel_r=0.046, barrel_frac=0.56)
        b.box((0.0, 1.30, 2.68), (0.62, 0.045, 0.045), f"{p}emi_slit_amber", bucket="raw")
        b.add_socket("keel_gantry_inboard", (0.0, 0.0, 1.56), (0.0, -1.0, 0.0))

    def build_auv7_sov_parabolic_ion_cowling(b: ShipKitBuilder) -> None:
        """13. Sculpted matte warm-chalk & dark gunmetal outrigger parabolic ion thruster cowling w/ 8 radial heat vanes."""
        p = "auv7_sc_ext_"
        # Sculpted compound parabolic outer nacelle cowling (X = +2.85 fwd intake collar -> -1.25 aft nozzle ring)
        outer_o = _oct2d(2.14, 1.82, 0.68)
        inner_o = _oct2d(1.74, 1.44, 0.50)
        b.hollow_frame_extrude(
            outer_o, inner_o, 3.85, axis="X", center=(+0.80, 0.0, 0.0), mat=f"{p}armor_light", bucket="heavy"
        )

        # Stepped battleship-slate dorsal/ventral armor hoods + muted deep naval-teal flank stripe + cooling gills
        for sz in (-1.0, 1.0):
            b.chamfer_box((+0.96, 0.0, sz * 1.84), (3.10, 2.45, 0.24), cut=0.14, mat=f"{p}armor_slate", bucket="plate")
        for sy in (-1.0, 1.0):
            b.chamfer_box((+0.90, sy * 2.15, +0.28), (2.85, 0.12, 0.36), cut=0.04, mat=f"{p}armor_stripe_blue", bucket="plate")
            b.box((+1.05, sy * 2.12, -0.34), (2.15, 0.14, 0.52), f"{p}recess_iron", bucket="mech")
            for gi in range(9):
                b.box((+1.98 - gi * 0.23, sy * 2.16, -0.34), (0.055, 0.10, 0.44), f"{p}truss_steel", bucket="fine",
                      rot=(0.0, 0.0, sy * math.radians(-24.0)))

        # Oxidized aged-bronze forward transition ring & heavy machined-titanium aft actuator ring
        b.ring((+2.72, 0.0, 0.0), 1.98, 1.66, 0.24, f"{p}pipe_copper", segs=32, bucket="mech",
               rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((-1.10, 0.0, 0.0), 1.82, 1.48, 0.44, f"{p}titanium_machined", segs=32, bucket="heavy",
               rot=(0.0, math.pi * 0.5, 0.0))

        # Deep scorched blast-soot afterburner liner + recessed cobalt-ion plasma annulus + central turbine cone
        b.cylinder((-0.25, 0.0, 0.0), 1.46, 2.25, f"{p}blast_soot", segs=32, bucket="smooth",
                   rot=(0.0, math.pi * 0.5, 0.0), cap_ends=False)
        b.ring((+0.18, 0.0, 0.0), 1.32, 0.62, 0.18, f"{p}emi_ion_blue", segs=32, bucket="raw",
               rot=(0.0, math.pi * 0.5, 0.0))
        b.lathe(
            [(0.04, 0.88), (0.42, 0.36), (0.62, -0.42), (0.54, -0.56)],
            center=(+0.08, 0.0, 0.0), segs=24, mat=f"{p}titanium_heatblued", bucket="smooth",
            rot=(0.0, -math.pi * 0.5, 0.0), closed=False,
        )
        for si in range(8):
            sa = si * (math.pi * 0.25)
            b.push_tr((0.0, 0.0, 0.0), (sa, 0.0, 0.0))
            b.box((+0.02, +0.94, 0.0), (0.28, 0.72, 0.064), f"{p}blast_soot", bucket="mech")
            b.pop_xform()

        # 8 SCULPTED RADIAL HEAT-DISSIPATION VANES & HYDRAULIC VECTOR ACTUATORS (X = -1.10 -> -2.88!)
        for vi in range(8):
            a = vi * (2.0 * math.pi / 8.0) + math.pi / 8.0
            b.push_tr((-1.96, 0.0, 0.0), (a, 0.0, 0.0))
            # Inner heat-blued convergent vectoring deflector petal
            b.chamfer_box((0.0, +1.42, 0.0), (1.76, 0.15, 0.74), cut=0.04,
                          mat=f"{p}titanium_heatblued", bucket="heavy", rot=(0.0, 0.0, math.radians(+7.0)))
            # Outer sculpted radial radiator fin vane projecting outward into slipstream!
            b.chamfer_box((+0.06, +1.76, 0.0), (1.58, 0.54, 0.12), cut=0.03,
                          mat=f"{p}armor_dark", bucket="plate", rot=(0.0, 0.0, math.radians(+5.0)))
            b.chamfer_box((+0.12, +2.02, 0.0), (1.28, 0.08, 0.16), cut=0.02,
                          mat=f"{p}pipe_copper", bucket="fine", rot=(0.0, 0.0, math.radians(+5.0)))
            _va_piston(b, "auv7", (+0.96, +1.64, 0.0), (-0.42, +1.48, 0.0), barrel_r=0.044, barrel_frac=0.56)
            b.pop_xform()
        b.add_socket("ion_cowling_fwd", (+2.75, 0.0, 0.0), (+1.0, 0.0, 0.0))

    def build_auv7_sov_radial_docking_airlock_ring(b: ShipKitBuilder) -> None:
        """14. Flush curved hull-rim pressurized boarding & cargo transfer collar."""
        p = "auv7_sc_ext_"
        ob = _oct2d(1.42, 1.42, 0.54)
        ot = _oct2d(1.28, 1.28, 0.48)
        it = _oct2d(1.06, 1.06, 0.40)
        b.extrude_poly(ob, 0.038, axis="Z", center=(0.0, 0.0, 0.019), mat=f"{p}recess_iron", bucket="heavy")
        _tapered_collar(b, ob, ot, it, 0.0, 0.30, mat=f"{p}armor_slate", bucket="heavy")

        # Concentric machined titanium docking collar, oxidized bronze pressure ring & dark gasket seal
        b.ring((0.0, 0.0, 0.25), 1.04, 0.84, 0.14, f"{p}titanium_machined", segs=32, bucket="mech")
        b.ring((0.0, 0.0, 0.29), 1.09, 1.02, 0.06, f"{p}pipe_copper", segs=32, bucket="fine")
        b.ring((0.0, 0.0, 0.30), 0.86, 0.76, 0.07, f"{p}blast_soot", segs=32, bucket="smooth")

        # Sunken armored circular iris pressure hatch w/ X-stiffening ribs & central handwheel lock
        b.cylinder((0.0, 0.0, 0.13), 0.76, 0.16, f"{p}armor_dark", segs=28, bucket="plate")
        for ang in (0.0, math.pi * 0.25, math.pi * 0.5, math.pi * 0.75):
            b.box((0.0, 0.0, 0.21), (1.40, 0.075, 0.040), f"{p}truss_steel", bucket="mech", rot=(0.0, 0.0, ang))
        b.ring((0.0, 0.0, 0.23), 0.28, 0.18, 0.055, f"{p}pipe_copper", segs=20, bucket="mech")

        # 8 Radial articulated magnetic docking clamps + 4 hooded indirect alignment beacons
        for i in range(8):
            a = i * (math.pi * 0.25)
            b.push_tr((math.cos(a) * 0.98, math.sin(a) * 0.98, 0.28), (0.0, 0.0, a))
            b.chamfer_box((0.0, 0.0, 0.02), (0.28, 0.16, 0.13), cut=0.025, mat=f"{p}truss_steel", bucket="mech")
            b.box((-0.11, 0.0, 0.07), (0.12, 0.09, 0.045), f"{p}titanium_machined", bucket="fine")
            b.pop_xform()
        for i in range(4):
            a = i * (math.pi * 0.5) + math.pi * 0.25
            b.push_tr((math.cos(a) * 1.18, math.sin(a) * 1.18, 0.30), (0.0, 0.0, a))
            b.box((0.0, 0.0, 0.0), (0.14, 0.24, 0.060), f"{p}armor_dark", bucket="mech")
            b.box((0.05, 0.0, 0.01), (0.045, 0.16, 0.024),
                  f"{p}emi_flood_cool" if i % 2 == 0 else f"{p}emi_slit_amber", bucket="raw")
            b.pop_xform()
        b.add_socket("dock_collar_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_auv7_sov_dorsal_sensor_rotodome_cradle(b: ShipKitBuilder) -> None:
        """15. Low-profile recessed deep-space survey array & phased-scanner ring."""
        p = "auv7_sc_ext_"
        # Sunken octagonal armored cradle plinth w/ cooling louvers & 8 perimeter bolts
        ob = _oct2d(1.95, 1.95, 0.78)
        ot = _oct2d(1.68, 1.68, 0.66)
        it = _oct2d(1.36, 1.36, 0.52)
        b.extrude_poly(ob, 0.048, axis="Z", center=(0.0, 0.0, 0.024), mat=f"{p}recess_iron", bucket="heavy")
        _tapered_collar(b, ob, ot, it, 0.0, 0.34, mat=f"{p}armor_dark", bucket="heavy")
        b.ring((0.0, 0.0, 0.38), 1.38, 1.06, 0.16, f"{p}titanium_machined", segs=32, bucket="mech")
        for bi in range(8):
            a = bi * (math.pi * 0.25)
            _hex_bolt(b, "auv7", (math.cos(a) * 1.54, math.sin(a) * 1.54, 0.35), r=0.032, h=0.022)

        # Twin angled armored support struts lifting the low-profile survey rotodome above the bearing ring
        for sy in (-0.82, +0.82):
            b.beam((0.0, sy, 0.34), (0.0, sy * 0.62, 0.86), 0.44, 0.24, f"{p}armor_slate", bucket="heavy")
            b.box((0.0, sy * 0.92, 0.58), (0.34, 0.10, 0.22), f"{p}recess_iron", bucket="mech")
        b.cylinder((0.0, 0.0, 0.62), 0.46, 0.48, f"{p}truss_steel", segs=24, bucket="mech")

        # Sleek faceted octagonal Aurelian deep-space gravimetric survey rotodome dish (Z = 0.74..1.24)
        d_bot = _oct2d(1.52, 1.52, 0.60)
        d_mid = _oct2d(1.86, 1.86, 0.74)
        d_top = _oct2d(1.36, 1.36, 0.54)
        b.loft_sections([
            [(x, y, 0.76) for x, y in d_bot],
            [(x, y, 0.94) for x, y in d_mid],
            [(x, y, 1.06) for x, y in d_mid],
            [(x, y, 1.22) for x, y in d_top],
        ], mat=f"{p}armor_light", bucket="plate")

        # 360-deg dark dielectric phased-scanner perimeter ring + oxidized aged-bronze crown collar
        b.ring((0.0, 0.0, 1.00), 1.90, 1.76, 0.14, f"{p}radar_dielectric", segs=32, bucket="mech")
        b.ring((0.0, 0.0, 1.23), 1.08, 0.88, 0.06, f"{p}pipe_copper", segs=24, bucket="fine")
        b.chamfer_box((0.0, 0.0, 1.24), (0.96, 0.96, 0.08), cut=0.26, mat=f"{p}armor_stripe_blue", bucket="plate")

        # Forward optical gravimetric lens aperture & twin swept aft calibration dipoles
        b.box((+1.84, 0.0, 1.00), (0.12, 0.54, 0.12), f"{p}optic_lens", bucket="raw")
        for sy in (-0.52, +0.52):
            b.tube((-1.45, sy, 1.02), (-2.35, sy * 1.15, 1.28), 0.026, f"{p}titanium_machined",
                   segs=12, bucket="smooth", r1=0.009)
        b.add_socket("rotodome_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_auv7_sov_defensive_turret_ring(b: ShipKitBuilder) -> None:
        """16. Sunken armored twin-cannon defensive turret barbette set cleanly into the saucer rim."""
        p = "auv7_sc_ext_"
        # Sloped octagonal outer glacis apron collar
        ob = _oct2d(1.80, 1.80, 0.70)
        ot = _oct2d(1.52, 1.52, 0.58)
        it = _oct2d(1.22, 1.22, 0.46)
        b.extrude_poly(ob, 0.042, axis="Z", center=(0.0, 0.0, 0.021), mat=f"{p}recess_iron", bucket="heavy")
        _tapered_collar(b, ob, ot, it, 0.0, 0.34, mat=f"{p}armor_dark", bucket="heavy")

        # Sunken machined-titanium slew bearing ring + oxidized bronze trim + 12 perimeter clamp bolts
        b.ring((0.0, 0.0, 0.38), 1.24, 0.96, 0.13, f"{p}titanium_machined", segs=32, bucket="mech")
        b.ring((0.0, 0.0, 0.43), 1.28, 1.20, 0.05, f"{p}pipe_copper", segs=32, bucket="fine")
        for bi in range(12):
            a = bi * (2.0 * math.pi / 12.0)
            _hex_bolt(b, "auv7", (math.cos(a) * 1.38, math.sin(a) * 1.38, 0.35), r=0.026, h=0.018)

        # Low-slung sloped Aurelian battleship-slate & warm-chalk gunhouse cupola
        gh_secs = [
            [(-1.24, -0.94, 0.42), (-1.24, +0.94, 0.42), (-1.24, +0.74, 0.96), (-1.24, -0.74, 0.96)],
            [(+0.10, -1.08, 0.42), (+0.10, +1.08, 0.42), (+0.10, +0.82, 1.04), (+0.10, -0.82, 1.04)],
            [(+1.02, -0.84, 0.46), (+1.02, +0.84, 0.46), (+1.02, +0.62, 0.88), (+1.02, -0.62, 0.88)],
        ]
        b.loft_sections(gh_secs, mat=f"{p}armor_slate", bucket="heavy")
        b.chamfer_box((-0.14, 0.0, 1.05), (1.82, 1.28, 0.10), cut=0.07, mat=f"{p}armor_light", bucket="plate")
        for sy in (-1.0, 1.0):
            b.chamfer_box((-0.12, sy * 1.02, 0.72), (1.44, 0.12, 0.14), cut=0.03,
                          mat=f"{p}armor_stripe_blue", bucket="plate")
        # Rear heat-exhaust bustle louver recess + top fire-control optical visor
        b.box((-1.26, 0.0, 0.70), (0.12, 1.22, 0.32), f"{p}recess_iron", bucket="mech")
        for i in range(6):
            b.box((-1.30, -0.50 + i * 0.20, 0.70), (0.055, 0.038, 0.28), f"{p}truss_steel", bucket="fine")
        b.chamfer_box((+0.36, 0.0, 1.15), (0.50, 0.46, 0.16), cut=0.04, mat=f"{p}armor_dark", bucket="mech")
        b.box((+0.59, 0.0, 1.15), (0.07, 0.32, 0.09), f"{p}optic_lens", bucket="raw")

        # Twin heavy defensive rail/autocannon barrels w/ aged-bronze accelerator rails & chrome recoil dampers
        for sy in (-0.40, +0.40):
            b.chamfer_box((+1.22, sy, 0.70), (0.86, 0.28, 0.32), cut=0.04, mat=f"{p}armor_dark", bucket="heavy")
            for sz in (-0.075, +0.075):
                b.chamfer_box((+2.48, sy, 0.70 + sz), (2.25, 0.11, 0.062), cut=0.015,
                              mat=f"{p}titanium_heatblued", bucket="mech")
            b.box((+2.38, sy, 0.70), (1.96, 0.060, 0.088), f"{p}pipe_copper", bucket="fine")
            for rx in (+1.76, +2.32, +2.88, +3.38):
                b.chamfer_box((rx, sy, 0.70), (0.14, 0.20, 0.24), cut=0.025,
                              mat=f"{p}titanium_machined", bucket="mech")
            _va_piston(b, "auv7", (+0.92, sy, 0.48), (+1.96, sy, 0.48), barrel_r=0.040, barrel_frac=0.56)
        b.add_socket("turret_ring_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    BESPOKE_BUILDERS: dict[str, Callable[[ShipKitBuilder], None]] = {
        "vdv7_kes_asymmetric_boom_intake": build_vdv7_kes_asymmetric_boom_intake,
        "vdv7_kes_twin_boom_crossbrace_trough": build_vdv7_kes_twin_boom_crossbrace_trough,
        "vdv7_kes_heavy_autocannon_chin_pod": build_vdv7_kes_heavy_autocannon_chin_pod,
        "vdv7_kes_stealth_missilerack_bay": build_vdv7_kes_stealth_missilerack_bay,
        "vdv7_kes_dorsal_thermal_sink_bay": build_vdv7_kes_dorsal_thermal_sink_bay,
        "vdv7_kes_canted_tail_stabilizer_root": build_vdv7_kes_canted_tail_stabilizer_root,
        "vdv7_kes_sawtooth_twin_exhaust_trough": build_vdv7_kes_sawtooth_twin_exhaust_trough,
        "vdv7_kes_ew_recon_sensor_cheek": build_vdv7_kes_ew_recon_sensor_cheek,
        "auv7_sov_vaulted_saucer_arch_rib": build_auv7_sov_vaulted_saucer_arch_rib,
        "auv7_sov_split_carapace_truss_bay": build_auv7_sov_split_carapace_truss_bay,
        "auv7_sov_offset_bridge_brow_housing": build_auv7_sov_offset_bridge_brow_housing,
        "auv7_sov_salvage_keel_gantry_rib": build_auv7_sov_salvage_keel_gantry_rib,
        "auv7_sov_parabolic_ion_cowling": build_auv7_sov_parabolic_ion_cowling,
        "auv7_sov_radial_docking_airlock_ring": build_auv7_sov_radial_docking_airlock_ring,
        "auv7_sov_dorsal_sensor_rotodome_cradle": build_auv7_sov_dorsal_sensor_rotodome_cradle,
        "auv7_sov_defensive_turret_ring": build_auv7_sov_defensive_turret_ring,
    }

    def build_bespoke_part(
        part_id: str,
        mats: dict[str, bpy.types.Material] | None = None,
    ) -> tuple[bpy.types.Object, list[dict[str, Any]]]:
        """Builds a single Varda/Aurelian V7 bespoke assembly w/ 4K Herringbone-Torus UVs & Coat=0.0."""
        if part_id not in BESPOKE_BUILDERS:
            raise KeyError(f"Unknown Varda/Aurelian V7 bespoke part_id: {part_id!r}")
        is_kestrel = part_id.startswith("vdv7_")
        slots = VDV7_KES_SLOTS if is_kestrel else AUV7_SOV_SLOTS
        if mats is None:
            mats = build_kestrel_v7_ext_materials() if is_kestrel else build_sovereign_v7_ext_materials()
        b = ShipKitBuilder(part_id, slots=slots)
        BESPOKE_BUILDERS[part_id](b)
        obj = b.finish(mats)
        use_arch_wrap = BESPOKE_KIT_SPECS[part_id].get("uv_mode") == "cylindrical_arch_wrap"
        project_herringbone_torus_uvs(
            obj.data,
            uv_per_meter=0.50 if is_kestrel else 0.46,
            cylindrical_wrap=use_arch_wrap,
            arch_z_base=-0.10,
            arch_radius_m=6.4,
        )
        return obj, b.sockets

    def get_varda_aurelian_bespoke_part_mesh(
        part_id: str,
        mats: dict[str, bpy.types.Material],
        cache: dict[str, bpy.types.Mesh],
        prefix: str = "vav7",
    ) -> bpy.types.Mesh:
        """Caches & returns a single bespoke Varda/Aurelian V7 mesh datablock for zero-overhead instancing."""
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

    def build_and_export_varda_aurelian_v7_bespoke_kit(
        out_dir: str = VARDA_AURELIAN_V7_EXT_OUT_DIR,
        mats: dict[str, bpy.types.Material] | None = None,
        keep_meshes: bool = False,
        only_prefix: str | None = None,
    ) -> tuple[dict[str, Any], dict[str, bpy.types.Mesh]]:
        """Builds & exports all 16 bespoke Varda/Aurelian V7 exterior assemblies to GLB + manifest."""
        os.makedirs(out_dir, exist_ok=True)
        full_mats = dict(build_varda_aurelian_v7_ext_materials())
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
            is_kestrel = part_id.startswith("vdv7_")
            part_mats = {k: v for k, v in full_mats.items() if k.startswith("vdv7_" if is_kestrel else "auv7_")}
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
                "uv_mode": spec.get("uv_mode", "herringbone_planar_conformed"),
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
                cache_prefix = "vdv7" if is_kestrel else "auv7"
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
            raise RuntimeError(f"Varda/Aurelian V7 bespoke kit clearcoat audit FAILED: {cc_audit}")

        manifest = {
            "kit_name": "varda_aurelian_v7_ext",
            "manufacturers": ["Varda Aerospace", "Aurelian Works"],
            "version": "v7.0_bespoke_kestrel_sovereign_exterior_kit",
            "part_count": len(manifest_parts),
            "kestrel_part_count": len(KESTREL_BESPOKE_PARTS),
            "sovereign_part_count": len(SOVEREIGN_BESPOKE_PARTS),
            "total_tris": total_tris,
            "uv_projection": "herringbone_torus_4k_conformed_and_arch_wrapped",
            "clearcoat_audit": cc_audit,
            "parts": manifest_parts,
        }
        man_path = os.path.join(out_dir, "varda_aurelian_v7_ext_manifest.json")
        with open(man_path, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        print(
            f"[varda_aurelian_v7_bespoke_kit] EXPORTED {len(manifest_parts)} bespoke GLBs ({total_tris:,d} tris) "
            f"| clearcoat_pass={cc_audit['zero_clearcoat_pass']} -> {out_dir}",
            flush=True,
        )
        return manifest, mesh_cache

    # Re-export shared V7 inspection studio & UV/clearcoat helpers so Kestrel V7 & Sovereign V7 import cleanly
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
        ap = argparse.ArgumentParser(description="Export all 16 Varda/Aurelian V7 bespoke exterior GLBs")
        ap.add_argument("--out-dir", default=VARDA_AURELIAN_V7_EXT_OUT_DIR)
        return ap.parse_args(argv)

    def main() -> int:
        t0 = time.time()
        args = _parse_kit_args()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        build_and_export_varda_aurelian_v7_bespoke_kit(out_dir=args.out_dir, keep_meshes=False)
        print(f"[varda_aurelian_v7_bespoke_kit] COMPLETE in {time.time() - t0:.1f}s!", flush=True)
        return 0


if __name__ == "__main__":
    if not _HAS_BLENDER:
        print(
            "Run varda_aurelian_v7_bespoke_kit.py inside AWS Blender 5.2 via Tools/cloud_gpu.py!",
            file=sys.stderr,
        )
        raise SystemExit(2)
    raise SystemExit(main())
