#!/usr/bin/env python3
"""Tessel Yards V7 Bespoke Ship-Specific Exterior Architectural Kit (`tessel_yards_v7_ext`).

Replaces generic procedurally stamped flat boxes with 16 hand-sculpted, ship-tailored,
hull-conformed exterior sub-assemblies split cleanly into Wyvern V7 (8 courier assemblies)
and Halcyon V7 (8 curved-carapace corvette assemblies), exported back into
`SourceAssets/generated/ship_kits/tessel_yards_v7_ext/` to expand the Tessel Yards library!

Design & Material Laws:
  - Strict ZERO clearcoat (`Coat Weight = 0.0`, `Clearcoat = 0.0`, `Sheen Weight = 0.0`)
  - Dead-matte to satin-matte military aerospace finishes (`Roughness 0.54-0.80`)
  - ZERO bright toy orange, ZERO muddy olive camo!
  - 4K Star-Citizen Herringbone-Torus UV projection (`sc_hull_panel_{dark,light}_4k`,
    `sc_hull_greeble_trim_4k`) with hull-conformed parametric curvature wrap for curved vaults
  - 100% deterministic UE 5.8 Material Instance resolution via `import_modular_kits.py`
  - Also provides shared V7 6-angle brutal inspection Cycles OptiX studio helpers!

Usage (AWS NVIDIA L4 GPU via Tools/cloud_gpu.py — NEVER local Mac Blender):
    python3 Tools/cloud_gpu.py blender Tools/blender/ships_v7/tessel_v7_bespoke_kit.py \
      --sync-in SourceAssets/generated/ship_textures \
      --sync-out SourceAssets/generated/ship_kits/tessel_yards_v7_ext
"""

from __future__ import annotations

import argparse
import json
import math
import os
import struct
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
    import numpy as np  # noqa: E402
    from mathutils import Euler, Matrix, Vector  # noqa: E402

    _HAS_BLENDER = True
except ImportError:
    bmesh = None  # type: ignore[assignment]
    bpy = None  # type: ignore[assignment]
    np = None  # type: ignore[assignment]
    Euler = None  # type: ignore[assignment]
    Matrix = None  # type: ignore[assignment]
    Vector = None  # type: ignore[assignment]
    _HAS_BLENDER = False

if _HAS_BLENDER:
    from loc_kit import pbr_materials as pbr  # noqa: E402
    from loc_kit.geom import PROJECT, export_objs_glb  # noqa: E402
    from ship_kits.exterior_paneling_kit import (  # noqa: E402
        _make_jewel_emissive,
        _make_smoked_optic_lens,
        _make_solid_aerospace_metal,
        make_sc_4k_panel_material,
    )
    from ship_kits.preview_exterior_paneling_kit import (  # noqa: E402
        draw_text,
        fill_rect,
        fit_rgb_u8,
        read_image_u8,
        save_jpeg_under_limit,
    )
    from ship_kits.ship_geom import ShipKitBuilder, export_ship_glb  # noqa: E402
    from ship_kits.tessel_yards_kit import inspect_glb_materials  # noqa: E402
    from ships.build_wyvern_v6 import _build_heatblued_exhaust_shader  # noqa: E402
else:
    PROJECT = _PROJECT_ROOT


TESSEL_V7_EXT_OUT_DIR = os.path.join(
    PROJECT, "SourceAssets", "generated", "ship_kits", "tessel_yards_v7_ext"
)
TESSEL_V7_EXT_MANIFEST_PATH = os.path.join(
    TESSEL_V7_EXT_OUT_DIR, "tessel_yards_v7_ext_manifest.json"
)

# 20 Canonical Bespoke V7 Tessel Yards Exterior Slots (`tyv7_sc_ext_*`):
# Every slot includes `sc_ext_` so `import_modular_kits.resolve_material_instance_path()`
# binds 4K Star-Citizen Herringbone-Torus MIs cleanly (0 unmapped, 0 orange, 0 olive!).
TYV7_SLOTS: list[str] = [
    "tyv7_sc_ext_armor_dark",
    "tyv7_sc_ext_armor_slate",
    "tyv7_sc_ext_armor_light",
    "tyv7_sc_ext_armor_stripe_blue",
    "tyv7_sc_ext_greeble_trim",
    "tyv7_sc_ext_recess_iron",
    "tyv7_sc_ext_truss_steel",
    "tyv7_sc_ext_titanium_machined",
    "tyv7_sc_ext_titanium_heatblued",
    "tyv7_sc_ext_chrome_piston",
    "tyv7_sc_ext_pipe_braid",
    "tyv7_sc_ext_pipe_copper",
    "tyv7_sc_ext_blast_soot",
    "tyv7_sc_ext_radar_dielectric",
    "tyv7_sc_ext_optic_lens",
    "tyv7_sc_ext_emi_slit_amber",
    "tyv7_sc_ext_emi_nav_red",
    "tyv7_sc_ext_emi_nav_green",
    "tyv7_sc_ext_emi_flood_cool",
    "tyv7_sc_ext_emi_ion_blue",
]

# Offline-auditable metadata for all 16 bespoke ship-specific Tessel Yards V7 assemblies
BESPOKE_KIT_SPECS: dict[str, dict[str, Any]] = {
    # --- GROUP A: WYVERN V7 ARROW-COURIER BESPOKE ASSEMBLIES (8 PARTS) ---
    "tyv7_wyv_glacis_sensor_prow_hood": {
        "ship_class": "wyvern_v7",
        "category": "wyvern_bow_glacis",
        "mount_mode": "hull_conformed",
        "dims": (2.80, 1.55, 0.24),
        "desc": "Hull-conformed faceted Wyvern nose glacis armor hood w/ recessed twin LIDAR slots & centerline seam",
    },
    "tyv7_wyv_wingroot_cheek_intake": {
        "ship_class": "wyvern_v7",
        "category": "wyvern_wingroot_intake",
        "mount_mode": "recessed",
        "dims": (2.65, 1.18, 0.88),
        "desc": "Swept supersonic Wyvern wing-root cheek scoop intake w/ splitter vane & dark radiator louvers",
    },
    "tyv7_wyv_cheek_gun_trough": {
        "ship_class": "wyvern_v7",
        "category": "wyvern_weapon_bay",
        "mount_mode": "recessed",
        "dims": (2.45, 0.62, 0.44),
        "desc": "Armored sunken forward-fuselage cheek cannon trough cradling twin-stage rotary autocannon",
    },
    "tyv7_wyv_dorsal_service_pocket": {
        "ship_class": "wyvern_v7",
        "category": "wyvern_dorsal_service",
        "mount_mode": "recessed",
        "dims": (3.40, 1.24, 0.22),
        "desc": "Recessed mid-hull dorsal service bay pocket w/ hinged beveled cowling doors, manifolds & amber slits",
    },
    "tyv7_wyv_clamshell_drive_shroud": {
        "ship_class": "wyvern_v7",
        "category": "wyvern_aft_drive",
        "mount_mode": "hull_conformed",
        "dims": (2.35, 1.72, 1.32),
        "desc": "Articulated clamshell thrust-reverser 2D vectoring engine shroud w/ heat-blued petals & actuators",
    },
    "tyv7_wyv_nacelle_gill_deck": {
        "ship_class": "wyvern_v7",
        "category": "wyvern_aft_drive",
        "mount_mode": "recessed",
        "dims": (3.60, 1.18, 0.20),
        "desc": "Bevel-framed Wyvern nacelle dorsal heat-exchanger gill deck w/ staggered dark louver banks",
    },
    "tyv7_wyv_wingroot_actuator_fairing": {
        "ship_class": "wyvern_v7",
        "category": "wyvern_wing_aero",
        "mount_mode": "hull_conformed",
        "dims": (1.68, 0.44, 0.22),
        "desc": "Beveled canoe-shaped aerodynamic wing hydraulic flap-actuator fairing w/ recessed chrome linkage",
    },
    "tyv7_wyv_flush_turret_barbette": {
        "ship_class": "wyvern_v7",
        "category": "wyvern_dorsal_service",
        "mount_mode": "recessed",
        "dims": (1.85, 1.85, 0.46),
        "desc": "Low-profile sunken octagonal Wyvern dorsal turret barbette & streamlined twin-autocannon cupola",
    },
    # --- GROUP B: HALCYON V7 CURVED-CARAPACE CORVETTE BESPOKE ASSEMBLIES (8 PARTS) ---
    "tyv7_hal_curved_carapace_rib_arch": {
        "ship_class": "halcyon_v7",
        "category": "halcyon_curved_carapace",
        "mount_mode": "hull_conformed",
        "dims": (1.25, 5.80, 1.45),
        "desc": "Elliptically curved Halcyon transverse structural carapace armor rib following exact hull arch",
    },
    "tyv7_hal_spine_louver_manifold": {
        "ship_class": "halcyon_v7",
        "category": "halcyon_spine_canyon",
        "mount_mode": "recessed",
        "dims": (4.80, 1.72, 0.30),
        "desc": "Recessed twin-bank corvette spine canyon cooling louver manifold w/ copper headers & hooded slits",
    },
    "tyv7_hal_sunken_corvette_barbette": {
        "ship_class": "halcyon_v7",
        "category": "halcyon_spine_canyon",
        "mount_mode": "recessed",
        "dims": (4.20, 4.20, 1.18),
        "desc": "Sunken corvette dorsal S3 twin-railgun turret & sloped octagonal armored ring barbette collar",
    },
    "tyv7_hal_flush_docking_collar": {
        "ship_class": "halcyon_v7",
        "category": "halcyon_spine_canyon",
        "mount_mode": "recessed",
        "dims": (2.55, 2.55, 0.34),
        "desc": "Flush-recessed naval corvette docking airlock collar w/ 8 radial magnetic clamps & seal ring",
    },
    "tyv7_hal_keel_buttress_rib": {
        "ship_class": "halcyon_v7",
        "category": "halcyon_undercut_keel",
        "mount_mode": "hull_conformed",
        "dims": (1.15, 3.45, 1.75),
        "desc": "Sculpted diagonal structural undercut buttress rib w/ armored hydraulic/coolant conduit saddles",
    },
    "tyv7_hal_flank_casemate_bay": {
        "ship_class": "halcyon_v7",
        "category": "halcyon_undercut_keel",
        "mount_mode": "recessed",
        "dims": (4.40, 1.65, 1.55),
        "desc": "Recessed armored corvette forward flank casemate gun housing cradling twin-linked broadside cannon",
    },
    "tyv7_hal_quad_drive_cowling": {
        "ship_class": "halcyon_v7",
        "category": "halcyon_stern_drives",
        "mount_mode": "hull_conformed",
        "dims": (5.40, 3.15, 2.35),
        "desc": "Interlocking corvette stern drive cowling w/ 12 heat-blued segmented vector petals & bleed vents",
    },
    "tyv7_hal_armored_sensor_mast": {
        "ship_class": "halcyon_v7",
        "category": "halcyon_spine_canyon",
        "mount_mode": "hull_conformed",
        "dims": (3.60, 1.05, 1.15),
        "desc": "Swept armored corvette dorsal sensor spine shroud w/ flush AESA cheeks & twin canted ECM needles",
    },
}

BESPOKE_PART_ORDER: list[str] = list(BESPOKE_KIT_SPECS.keys())
WYVERN_BESPOKE_PARTS: list[str] = [
    k for k, v in BESPOKE_KIT_SPECS.items() if v["ship_class"] == "wyvern_v7"
]
HALCYON_BESPOKE_PARTS: list[str] = [
    k for k, v in BESPOKE_KIT_SPECS.items() if v["ship_class"] == "halcyon_v7"
]

BESPOKE_KIT_CONTRACT: dict[str, Any] = {
    "kit_name": "tessel_yards_v7_ext",
    "manufacturer": "Tessel Yards",
    "part_count": len(BESPOKE_PART_ORDER),
    "wyvern_part_count": len(WYVERN_BESPOKE_PARTS),
    "halcyon_part_count": len(HALCYON_BESPOKE_PARTS),
    "coat_weight": 0.0,
    "roughness_range": [0.54, 0.80],
    "uv_projection": "herringbone_torus_4k_conformed",
    "out_dir_rel": "SourceAssets/generated/ship_kits/tessel_yards_v7_ext",
}


def get_v7_bespoke_kit_material_slots() -> list[str]:
    """Returns all 20 canonical GLB material slot names emitted by tessel_yards_v7_ext."""
    return list(TYV7_SLOTS)


# ---------------------------------------------------------------------------
# Blender 5.2 Runtime Implementation (Materials, 4K Herringbone-Torus UV, 16 Parts & Studio)
# ---------------------------------------------------------------------------
if _HAS_BLENDER:

    # Crisp Polaris Aerospace Inspection Sheet Palette (ZERO toy orange, ZERO olive!)
    UI_BAR_BG = (16, 20, 26)
    UI_ACCENT_STEEL = (68, 108, 146)
    UI_ACCENT_SLATE = (114, 134, 152)
    UI_TEXT_CHALK = (232, 238, 244)
    UI_TEXT_SUB = (168, 184, 202)

    def enforce_zero_clearcoat_material(mat: bpy.types.Material | None) -> None:
        """Strictly enforces Coat Weight = 0.0, Clearcoat = 0.0, Sheen Weight = 0.0."""
        if mat is None or not mat.use_nodes or mat.node_tree is None:
            return
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                for inp_name in ("Coat Weight", "Clearcoat", "Sheen Weight"):
                    inp = node.inputs.get(inp_name)
                    if inp is not None:
                        inp.default_value = 0.0

    def enforce_and_audit_zero_clearcoat_objs(objs: list[bpy.types.Object]) -> dict[str, Any]:
        """Forces Coat Weight = 0.0 across all materials on `objs` and verifies 0 violations."""
        seen: dict[str, bpy.types.Material] = {}
        for ob in objs:
            if ob.type == "MESH" and ob.data is not None:
                for m in ob.data.materials:
                    if m is not None and m.name not in seen:
                        seen[m.name] = m
        checked = 0
        violations: list[str] = []
        for name, mat in seen.items():
            enforce_zero_clearcoat_material(mat)
            if not mat.use_nodes or mat.node_tree is None:
                continue
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    checked += 1
                    cw = node.inputs.get("Coat Weight") or node.inputs.get("Clearcoat")
                    if cw is not None and float(cw.default_value) > 1e-5:
                        violations.append(f"{name}: Coat Weight={cw.default_value}")
        return {
            "checked_bsdf": checked,
            "material_count": len(seen),
            "clearcoat_violations": violations,
            "zero_clearcoat_pass": len(violations) == 0,
        }

    def project_herringbone_torus_uvs(
        mesh: bpy.types.Mesh,
        uv_per_meter: float = 0.50,
        cylindrical_wrap: bool = False,
        arch_z_base: float = 2.45,
        arch_radius_m: float = 10.6,
        skip_mat_substrings: tuple[str, ...] = ("mfd", "stencil", "registry", "decal"),
    ) -> None:
        """Applies clean 4K Herringbone-Torus UV projection to `mesh` without disturbing atlas decals.

        - Standard faceted hulls & bespoke assemblies: coherent tangent-aligned planar/box UVs
          flowing along longitudinal (+X) & lateral/vertical axes so 4K Herringbone-Torus panel
          seams align cleanly with hull bulkheads and sweep chines.
        - Curved vaulted carapace mode (`cylindrical_wrap=True`): continuously wraps V along the
          elliptical arch arc-length around Halcyon's upper vault so ZERO harsh 45-deg triplanar
          projection seams break across the curved armor!
        """
        mat_names = [m.name.lower() if m is not None else "" for m in mesh.materials]
        bm = bmesh.new()
        bm.from_mesh(mesh)
        uv_layer = bm.loops.layers.uv.verify()

        for f in bm.faces:
            mname = mat_names[f.material_index] if f.material_index < len(mat_names) else ""
            if any(sub in mname for sub in skip_mat_substrings):
                continue

            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            fc = f.calc_center_median()

            # Smooth continuous arch-parameterized Herringbone-Torus UV wrap on Halcyon's upper vault
            if cylindrical_wrap and fc.z >= arch_z_base and ax < 0.72:
                for lp in f.loops:
                    co = lp.vert.co
                    dz = max(0.0, co.z - arch_z_base)
                    theta = math.atan2(co.y, max(0.25, dz * 1.45))
                    u = co.x * uv_per_meter
                    v = theta * arch_radius_m * 0.55 * uv_per_meter
                    lp[uv_layer].uv = (u, v)
            else:
                for lp in f.loops:
                    co = lp.vert.co
                    if az >= ax and az >= ay:
                        lp[uv_layer].uv = (co.x * uv_per_meter, co.y * uv_per_meter)
                    elif ax >= ay:
                        lp[uv_layer].uv = (co.y * uv_per_meter, co.z * uv_per_meter)
                    else:
                        lp[uv_layer].uv = (co.x * uv_per_meter, co.z * uv_per_meter)

        bm.to_mesh(mesh)
        bm.free()

    def build_tessel_v7_ext_materials(
        uv_scale: float = 0.22,
        panel_normal_strength: float = 0.78,
        ao_strength: float = 0.46,
    ) -> dict[str, bpy.types.Material]:
        """Builds all 20 calibrated Star-Citizen Polaris-grade matte-satin Tessel Yards V7 PBR shaders.

        Calibrated specifically for clean readable military armor rest areas (subtle crisp 4K
        Herringbone-Torus seams instead of heavy ink-drawn wallpaper, Coat Weight = 0.0!).
        """
        mats: dict[str, bpy.types.Material] = {
            "tyv7_sc_ext_armor_dark": make_sc_4k_panel_material(
                "tyv7_sc_ext_armor_dark", "sc_hull_panel_dark_4k",
                tint=(0.46, 0.50, 0.57), uv_scale=uv_scale,
                rough_min=0.55, rough_max=0.76, metallic_scale=0.90, metallic_bias=0.08,
                specular=0.29, normal_strength=panel_normal_strength, ao_strength=ao_strength,
                edge_wear=0.22, micro_bump=0.045,
            ),
            "tyv7_sc_ext_armor_slate": make_sc_4k_panel_material(
                "tyv7_sc_ext_armor_slate", "sc_hull_panel_dark_4k",
                tint=(0.72, 0.77, 0.84), uv_scale=uv_scale,
                rough_min=0.55, rough_max=0.75, metallic_scale=0.92, metallic_bias=0.08,
                specular=0.30, normal_strength=panel_normal_strength * 0.94, ao_strength=ao_strength * 0.94,
                edge_wear=0.20, micro_bump=0.045,
            ),
            "tyv7_sc_ext_armor_light": make_sc_4k_panel_material(
                "tyv7_sc_ext_armor_light", "sc_hull_panel_light_4k",
                tint=(0.64, 0.69, 0.75), uv_scale=uv_scale * 0.90,
                rough_min=0.58, rough_max=0.78, metallic_scale=0.80, metallic_bias=0.05,
                specular=0.27, normal_strength=panel_normal_strength * 0.72, ao_strength=ao_strength * 0.68,
                edge_wear=0.14, micro_bump=0.045,
            ),
            "tyv7_sc_ext_armor_stripe_blue": make_sc_4k_panel_material(
                "tyv7_sc_ext_armor_stripe_blue", "sc_hull_panel_light_4k",
                tint=(0.20, 0.34, 0.50), uv_scale=uv_scale * 1.15,
                rough_min=0.58, rough_max=0.78, metallic_scale=0.45, metallic_bias=0.02,
                specular=0.25, normal_strength=panel_normal_strength * 0.80, ao_strength=ao_strength,
                edge_wear=0.18, micro_bump=0.04,
            ),
            "tyv7_sc_ext_greeble_trim": make_sc_4k_panel_material(
                "tyv7_sc_ext_greeble_trim", "sc_hull_greeble_trim_4k",
                tint=(0.56, 0.60, 0.66), uv_scale=0.34,
                rough_min=0.56, rough_max=0.78, metallic_scale=0.88, metallic_bias=0.06,
                specular=0.29, normal_strength=0.96, ao_strength=0.52,
                edge_wear=0.20, micro_bump=0.06,
            ),
            "tyv7_sc_ext_recess_iron": _make_solid_aerospace_metal(
                "tyv7_sc_ext_recess_iron", (0.048, 0.054, 0.064),
                metallic=0.52, rough_min=0.68, rough_max=0.84, specular=0.24,
                ao_strength=0.64, edge_wear=0.08, noise_scale=16.0, bump_strength=0.08,
            ),
            "tyv7_sc_ext_truss_steel": _make_solid_aerospace_metal(
                "tyv7_sc_ext_truss_steel", (0.140, 0.156, 0.178),
                metallic=0.78, rough_min=0.54, rough_max=0.70, specular=0.32,
                ao_strength=0.56, edge_wear=0.24, noise_scale=22.0, bump_strength=0.08,
            ),
            "tyv7_sc_ext_titanium_machined": _make_solid_aerospace_metal(
                "tyv7_sc_ext_titanium_machined", (0.48, 0.52, 0.56),
                metallic=0.86, rough_min=0.44, rough_max=0.58, specular=0.35,
                ao_strength=0.44, edge_wear=0.12, noise_scale=28.0, bump_strength=0.05,
            ),
            "tyv7_sc_ext_chrome_piston": _make_solid_aerospace_metal(
                "tyv7_sc_ext_chrome_piston", (0.76, 0.80, 0.84),
                metallic=0.95, rough_min=0.20, rough_max=0.30, specular=0.36,
                ao_strength=0.26, edge_wear=0.0, noise_scale=38.0, bump_strength=0.02,
            ),
            "tyv7_sc_ext_pipe_braid": _make_solid_aerospace_metal(
                "tyv7_sc_ext_pipe_braid", (0.105, 0.116, 0.132),
                metallic=0.38, rough_min=0.64, rough_max=0.80, specular=0.24,
                ao_strength=0.54, edge_wear=0.10, noise_scale=44.0, bump_strength=0.14,
            ),
            "tyv7_sc_ext_pipe_copper": _make_solid_aerospace_metal(
                "tyv7_sc_ext_pipe_copper", (0.44, 0.25, 0.14),
                metallic=0.82, rough_min=0.46, rough_max=0.62, specular=0.34,
                ao_strength=0.48, edge_wear=0.14, noise_scale=24.0, bump_strength=0.06,
            ),
            "tyv7_sc_ext_blast_soot": _make_solid_aerospace_metal(
                "tyv7_sc_ext_blast_soot", (0.040, 0.042, 0.048),
                metallic=0.42, rough_min=0.72, rough_max=0.86, specular=0.22,
                ao_strength=0.64, edge_wear=0.06, noise_scale=28.0, bump_strength=0.10,
            ),
            "tyv7_sc_ext_radar_dielectric": _make_solid_aerospace_metal(
                "tyv7_sc_ext_radar_dielectric", (0.090, 0.100, 0.116),
                metallic=0.14, rough_min=0.66, rough_max=0.80, specular=0.22,
                ao_strength=0.54, edge_wear=0.06, noise_scale=48.0, bump_strength=0.08,
            ),
            "tyv7_sc_ext_optic_lens": _make_smoked_optic_lens("tyv7_sc_ext_optic_lens"),
            "tyv7_sc_ext_emi_slit_amber": _make_jewel_emissive("tyv7_sc_ext_emi_slit_amber", (1.00, 0.40, 0.08), strength=8.5),
            "tyv7_sc_ext_emi_nav_red": _make_jewel_emissive("tyv7_sc_ext_emi_nav_red", (0.98, 0.10, 0.06), strength=7.5),
            "tyv7_sc_ext_emi_nav_green": _make_jewel_emissive("tyv7_sc_ext_emi_nav_green", (0.10, 0.90, 0.34), strength=7.0),
            "tyv7_sc_ext_emi_flood_cool": _make_jewel_emissive("tyv7_sc_ext_emi_flood_cool", (0.88, 0.95, 1.00), strength=8.0),
            "tyv7_sc_ext_emi_ion_blue": _make_jewel_emissive("tyv7_sc_ext_emi_ion_blue", (0.18, 0.64, 1.00), strength=7.5),
        }

        # Heat-blued scorched titanium vectoring petals (strict Coat Weight = 0.0!)
        old_hb = bpy.data.materials.get("tyv7_sc_ext_titanium_heatblued")
        if old_hb is not None:
            bpy.data.materials.remove(old_hb)
        m_hb = bpy.data.materials.new("tyv7_sc_ext_titanium_heatblued")
        _build_heatblued_exhaust_shader(m_hb, soot_level=0.38)
        mats["tyv7_sc_ext_titanium_heatblued"] = m_hb

        for m in mats.values():
            enforce_zero_clearcoat_material(m)
        return mats

    # -----------------------------------------------------------------------
    # Sculpting Sub-Helpers (Zero Boxy Slabs — Compound Bevels & Pistons!)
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
        mat: str = "tyv7_sc_ext_armor_dark",
        bucket: str = "plate",
    ) -> None:
        sec0 = [(x, y, z0) for x, y in ob]
        sec1 = [(x, y, z1) for x, y in ot]
        sec2 = [(x, y, z1) for x, y in it]
        sec3 = [(x, y, z0 + 0.022) for x, y in it]
        b.loft_sections([sec0, sec1, sec2, sec3], mat=mat, bucket=bucket, cap_start=False, cap_end=False, closed_ring=True)

    def _hex_bolt(b: ShipKitBuilder, pos: tuple[float, float, float], r: float = 0.015, h: float = 0.012) -> None:
        b.push_tr(pos, (0.0, 0.0, 0.0))
        b.cylinder((0.0, 0.0, h * 0.25), r * 1.38, h * 0.5, "tyv7_sc_ext_recess_iron", segs=12, bucket="fine")
        b.cylinder((0.0, 0.0, h * 0.65), r, h * 0.70, "tyv7_sc_ext_titanium_machined", segs=6, bucket="fine")
        b.pop_xform()

    def _v7_piston(
        b: ShipKitBuilder,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        barrel_r: float = 0.032,
        barrel_frac: float = 0.55,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        if d.length < 1e-4:
            return
        u = d.normalized()
        vm = v0 + u * (d.length * barrel_frac)
        b.tube(tuple(v0), tuple(vm), barrel_r, "tyv7_sc_ext_truss_steel", segs=16, bucket="smooth")
        b.tube(tuple(vm - u * (barrel_r * 1.1)), tuple(vm + u * (barrel_r * 0.5)), barrel_r * 1.22,
               "tyv7_sc_ext_titanium_machined", segs=14, bucket="mech")
        b.tube(tuple(vm), tuple(v1), barrel_r * 0.54, "tyv7_sc_ext_chrome_piston", segs=14, bucket="smooth")
        for ep in (v0, v1):
            b.sphere(tuple(ep), barrel_r * 0.90, "tyv7_sc_ext_titanium_machined", u_segs=12, v_segs=10, bucket="smooth")

    def _v7_hinge_knuckle(b: ShipKitBuilder, pos: tuple[float, float, float], width: float = 0.16, r: float = 0.024) -> None:
        b.push_tr(pos, (0.0, 0.0, 0.0))
        b.box((0.0, 0.0, 0.0), (width, r * 2.2, r * 1.5), "tyv7_sc_ext_truss_steel", bucket="mech")
        b.cylinder((0.0, 0.0, r * 0.6), r, width * 1.08, "tyv7_sc_ext_titanium_machined", segs=14, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((0.0, 0.0, r * 0.6), r * 0.55, width * 1.22, "tyv7_sc_ext_chrome_piston", segs=12, bucket="smooth",
                   rot=(0.0, math.pi * 0.5, 0.0))
        b.pop_xform()

    # =======================================================================
    # GROUP A: 8 WYVERN V7 BESPOKE ARROW-COURIER ARCHITECTURAL ASSEMBLIES
    # =======================================================================

    def build_tyv7_wyv_glacis_sensor_prow_hood(b: ShipKitBuilder) -> None:
        """1. Razor-tapered flush Wyvern nose glacis armor fairing w/ recessed LIDAR slots & inspection seams."""
        # Low-profile tapered dark recessed sub-deck pan (X = -1.40..+1.40, tapering aft->fwd)
        pan_secs = [
            [(-1.40, -0.74, 0.00), (-1.40, +0.74, 0.00), (-1.40, +0.70, 0.024), (-1.40, -0.70, 0.024)],
            [( 0.00, -0.56, 0.00), ( 0.00, +0.56, 0.00), ( 0.00, +0.52, 0.024), ( 0.00, -0.52, 0.024)],
            [(+1.40, -0.32, 0.00), (+1.40, +0.32, 0.00), (+1.40, +0.28, 0.020), (+1.40, -0.28, 0.020)],
        ]
        b.loft_sections(pan_secs, mat="tyv7_sc_ext_recess_iron", bucket="plate")

        # Twin sleek razor-chamfered glacis armor skins (`6.8 cm` max rise -> flows seamlessly into stealth nose!)
        for sy in (-1.0, 1.0):
            shell_secs = [
                [(-1.38, sy * 0.11, 0.014), (-1.38, sy * 0.72, 0.012), (-1.38, sy * 0.64, 0.056), (-1.38, sy * 0.14, 0.068)],
                [(-0.08, sy * 0.10, 0.016), (-0.08, sy * 0.54, 0.014), (-0.08, sy * 0.46, 0.058), (-0.08, sy * 0.13, 0.068)],
                [(+1.26, sy * 0.07, 0.012), (+1.26, sy * 0.32, 0.010), (+1.26, sy * 0.25, 0.036), (+1.26, sy * 0.10, 0.042)],
            ]
            if sy < 0:
                shell_secs = [list(reversed(s)) for s in shell_secs]
            b.loft_sections(shell_secs, mat="tyv7_sc_ext_armor_light", bucket="plate")

            # Flush recessed dark-slate sensor cheek bay + smoked LIDAR optic window + micro-hooded amber slit
            b.chamfer_box((+0.64, sy * 0.24, 0.044), (0.56, 0.15, 0.030), cut=0.012, mat="tyv7_sc_ext_armor_dark", bucket="mech",
                          rot=(0.0, 0.0, sy * -0.14))
            b.box((+0.80, sy * 0.22, 0.054), (0.20, 0.07, 0.016), "tyv7_sc_ext_optic_lens", bucket="raw",
                  rot=(0.0, 0.0, sy * -0.14))
            b.box((-0.62, sy * 0.61, 0.038), (0.38, 0.028, 0.014), "tyv7_sc_ext_emi_slit_amber", bucket="raw",
                  rot=(0.0, 0.0, sy * -0.14))
            b.chamfer_box((-0.80, sy * 0.40, 0.068), (0.68, 0.11, 0.014), cut=0.01, mat="tyv7_sc_ext_armor_stripe_blue", bucket="fine",
                          rot=(0.0, 0.0, sy * -0.11))
            for bx in (-1.10, -0.44, +0.24):
                _hex_bolt(b, (bx, sy * (0.46 - bx * 0.11), 0.064), r=0.011, h=0.006)

        # Centerline recessed maintenance spine: titanium latch rail + dark dielectric nose AESA strip
        b.chamfer_box((-0.44, 0.0, 0.038), (1.50, 0.17, 0.028), cut=0.012, mat="tyv7_sc_ext_radar_dielectric", bucket="mech")
        b.box((+0.64, 0.0, 0.034), (0.60, 0.11, 0.022), "tyv7_sc_ext_titanium_machined", bucket="mech")
        b.loft_sections([
            [(+1.22, -0.30, 0.010), (+1.22, +0.30, 0.010), (+1.22, +0.24, 0.042), (+1.22, -0.24, 0.042)],
            [(+1.44, -0.20, 0.012), (+1.44, +0.20, 0.012), (+1.44, +0.15, 0.030), (+1.44, -0.15, 0.030)],
        ], mat="tyv7_sc_ext_titanium_machined", bucket="mech")
        b.add_socket("prow_mount", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_tyv7_wyv_wingroot_cheek_intake(b: ShipKitBuilder) -> None:
        """2. Sleek F-15/Spirit-swept Wyvern wing-root cheek intake blended smoothly into the fuselage chine!"""
        # Swept 22-deg low-profile outer aerodynamic cowl (blends inboard into hull, zero boxy mailbox overhang!)
        cowl_secs = [
            [(+1.18, -0.46, 0.58), (+0.62, +0.42, 0.52), (+0.26, +0.46, 0.06), (+0.68, -0.48, 0.04)],
            [(+0.12, -0.54, 0.64), (+0.05, +0.46, 0.58), (+0.05, +0.46, 0.02), (+0.12, -0.54, 0.02)],
            [(-1.42, -0.58, 0.66), (-1.42, +0.44, 0.60), (-1.42, +0.42, 0.00), (-1.42, -0.58, 0.00)],
        ]
        b.loft_sections(cowl_secs, mat="tyv7_sc_ext_armor_slate", bucket="heavy", cap_start=False, cap_end=True)

        # Conformal dark-slate upper shoulder fairing blending seamlessly into the wing-root chine
        b.loft_sections([
            [(+1.04, -0.42, 0.59), (+0.52, +0.36, 0.53), (+0.52, +0.30, 0.58), (+1.04, -0.36, 0.64)],
            [(-1.36, -0.52, 0.66), (-1.36, +0.38, 0.60), (-1.36, +0.30, 0.66), (-1.36, -0.44, 0.72)],
        ], mat="tyv7_sc_ext_armor_dark", bucket="plate")

        # Razor-sharp swept machined titanium supersonic intake lip
        b.beam((+1.18, -0.46, 0.58), (+0.62, +0.42, 0.52), 0.042, 0.054, "tyv7_sc_ext_titanium_machined", bucket="mech")
        b.beam((+0.62, +0.42, 0.52), (+0.26, +0.46, 0.06), 0.038, 0.050, "tyv7_sc_ext_titanium_machined", bucket="mech")
        b.beam((+0.26, +0.46, 0.06), (+0.68, -0.48, 0.04), 0.038, 0.048, "tyv7_sc_ext_titanium_machined", bucket="mech")
        b.beam((+0.68, -0.48, 0.04), (+1.18, -0.46, 0.58), 0.040, 0.050, "tyv7_sc_ext_titanium_machined", bucket="mech")

        # Deep dark recessed intake plenum cavity + recessed boundary-layer splitter & 4 dark stator vanes
        b.box((-0.18, -0.05, 0.31), (1.32, 0.84, 0.50), "tyv7_sc_ext_recess_iron", bucket="mech")
        b.chamfer_box((+0.28, -0.04, 0.31), (0.76, 0.048, 0.48), cut=0.012, mat="tyv7_sc_ext_armor_dark", bucket="mech")
        for i in range(4):
            vz = 0.14 + i * 0.115
            vx = 0.46 + (vz - 0.14) * 0.52
            b.box((vx, -0.04, vz), (0.48, 0.78, 0.026), "tyv7_sc_ext_truss_steel", bucket="mech",
                  rot=(0.0, math.radians(-18.0), 0.0))
        b.chamfer_box((-0.46, +0.45, 0.42), (1.12, 0.04, 0.11), cut=0.012, mat="tyv7_sc_ext_armor_stripe_blue", bucket="fine")
        for bi in range(4):
            b.box((-0.90 + bi * 0.24, +0.455, 0.24), (0.14, 0.035, 0.12), "tyv7_sc_ext_recess_iron", bucket="fine")
        b.add_socket("intake_root", (0.0, -0.54, 0.32), (0.0, -1.0, 0.0))

    def build_tyv7_wyv_cheek_gun_trough(b: ShipKitBuilder) -> None:
        """3. Sculpted sunken chin/cheek armored weapon trough cradling a recessed rotary autocannon."""
        # Sleek tapered outer blast cowling shell wrapping top & sides of sunken gun bay
        shroud_secs = [
            [(-1.22, -0.30, 0.02), (-1.22, +0.30, 0.02), (-1.22, +0.26, 0.40), (-1.22, -0.26, 0.40)],
            [(+0.25, -0.29, 0.04), (+0.25, +0.29, 0.04), (+0.25, +0.24, 0.38), (+0.25, -0.24, 0.38)],
            [(+0.78, -0.24, 0.12), (+0.78, +0.24, 0.12), (+0.78, +0.19, 0.34), (+0.78, -0.19, 0.34)],
        ]
        b.loft_sections(shroud_secs, mat="tyv7_sc_ext_armor_dark", bucket="heavy")
        # Stepped slate upper armored trough eyebrow
        b.chamfer_box((-0.24, 0.0, 0.39), (1.78, 0.44, 0.075), cut=0.03, mat="tyv7_sc_ext_armor_slate", bucket="plate")
        # Deep dark sunken weapon cradle recess
        b.box((-0.18, 0.0, 0.18), (1.72, 0.40, 0.24), "tyv7_sc_ext_recess_iron", bucket="mech")

        # Armored gun receiver breech + underslung ammo feed chute + twin chrome recoil dampers
        b.chamfer_box((-0.42, 0.0, 0.20), (1.02, 0.28, 0.22), cut=0.03, mat="tyv7_sc_ext_truss_steel", bucket="mech")
        b.chamfer_box((-0.65, 0.0, 0.06), (0.66, 0.22, 0.11), cut=0.02, mat="tyv7_sc_ext_armor_slate", bucket="mech")
        for sy in (-0.15, +0.15):
            _v7_piston(b, (-0.82, sy, 0.20), (+0.28, sy, 0.20), barrel_r=0.022, barrel_frac=0.58)

        # Clustered 3-barrel rotary autocannon protruding cleanly from sunken trough
        for bi in range(3):
            ang = bi * (2.0 * math.pi / 3.0) + math.pi / 6.0
            by = math.cos(ang) * 0.052
            bz = 0.20 + math.sin(ang) * 0.052
            b.cylinder((+0.55, by, bz), 0.024, 1.38, "tyv7_sc_ext_titanium_heatblued", segs=14, bucket="smooth",
                       rot=(0.0, math.pi * 0.5, 0.0))
        # Perforated titanium barrel stabilizer collars & slotted muzzle brake
        for cx in (+0.18, +0.58, +0.96, +1.18):
            b.ring((cx, 0.0, 0.20), 0.095, 0.062, 0.048, "tyv7_sc_ext_titanium_machined", segs=18, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((+1.22, 0.0, 0.20), 0.088, 0.12, "tyv7_sc_ext_blast_soot", segs=16, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))
        b.add_socket("gun_trough_mount", (0.0, 0.0, 0.42), (0.0, 0.0, 1.0))

    def build_tyv7_wyv_dorsal_service_pocket(b: ShipKitBuilder) -> None:
        """4. Recessed mid-hull Wyvern dorsal service bay pocket w/ hinged beveled cowling doors & manifolds."""
        ob = _oct2d(1.70, 0.62, 0.20)
        ot = _oct2d(1.60, 0.55, 0.18)
        it = _oct2d(1.42, 0.44, 0.14)
        # Flush dark recessed bay bed
        b.extrude_poly(ob, 0.026, axis="Z", center=(0.0, 0.0, 0.013), mat="tyv7_sc_ext_recess_iron", bucket="plate")
        _tapered_collar(b, ob, ot, it, 0.0, 0.18, mat="tyv7_sc_ext_armor_dark", bucket="plate")

        # Internal recessed bulkhead cross-stiffeners & hydraulic/thermal coolant trunk lines
        for xi in range(-4, 5):
            b.box((xi * 0.34, 0.0, 0.048), (0.045, 0.86, 0.055), "tyv7_sc_ext_truss_steel", bucket="mech")
        for py, pmat, pr in ((-0.26, "tyv7_sc_ext_pipe_braid", 0.032), (-0.12, "tyv7_sc_ext_pipe_copper", 0.028),
                             (+0.12, "tyv7_sc_ext_titanium_machined", 0.026), (+0.26, "tyv7_sc_ext_pipe_braid", 0.032)):
            b.tube((-1.36, py, 0.105), (+1.36, py, 0.105), pr, pmat, segs=14, bucket="smooth")
            for cx in (-0.95, 0.0, +0.95):
                b.box((cx, py, 0.105), (0.06, pr * 2.6, pr * 2.4), "tyv7_sc_ext_truss_steel", bucket="fine")

        # Recessed central hydraulic pressure manifold block + hooded warm-amber thermal slit tucked aft
        b.chamfer_box((+0.25, 0.0, 0.115), (0.64, 0.34, 0.095), cut=0.02, mat="tyv7_sc_ext_armor_slate", bucket="mech")
        for gx in (+0.05, +0.25, +0.45):
            b.cylinder((gx, 0.0, 0.165), 0.042, 0.024, "tyv7_sc_ext_titanium_machined", segs=14, bucket="fine")
        b.box((-0.92, 0.0, 0.125), (0.76, 0.055, 0.024), "tyv7_sc_ext_emi_slit_amber", bucket="raw")
        # Overhanging baffled hood above the amber slit (authentic Polaris indirect slit glow!)
        b.chamfer_box((-0.92, 0.0, 0.175), (0.86, 0.16, 0.036), cut=0.015, mat="tyv7_sc_ext_armor_dark", bucket="mech")

        # Hinged beveled interlocking cowling doors framing left & right edges of the pocket
        for sy in (-1.0, 1.0):
            b.chamfer_box((+0.74, sy * 0.36, 0.195), (1.36, 0.24, 0.046), cut=0.03, mat="tyv7_sc_ext_armor_light", bucket="plate")
            b.chamfer_box((-0.78, sy * 0.36, 0.195), (1.28, 0.24, 0.046), cut=0.03, mat="tyv7_sc_ext_armor_slate", bucket="plate")
            for hx in (-1.15, -0.42, +0.36, +1.12):
                _v7_hinge_knuckle(b, (hx, sy * 0.49, 0.185), width=0.14, r=0.020)
                _hex_bolt(b, (hx, sy * 0.32, 0.218), r=0.012, h=0.008)
        b.add_socket("pocket_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_tyv7_wyv_clamshell_drive_shroud(b: ShipKitBuilder) -> None:
        """5. Articulated clamshell thrust-reverser 2D vectoring engine shroud w/ heat-blued petals & actuators."""
        # Multi-layered chamfered outer armor cowling (X = +1.15 fwd -> -0.65 aft)
        outer_r = _oct2d(0.84, 0.64, 0.22)
        inner_r = _oct2d(0.68, 0.48, 0.16)
        b.hollow_frame_extrude(outer_r, inner_r, 1.56, axis="X", center=(+0.28, 0.0, 0.66),
                               mat="tyv7_sc_ext_armor_dark", bucket="heavy")
        # Stepped chalk-grey upper shroud hood + muted Polaris steel-blue aft fascia collar
        b.chamfer_box((+0.36, 0.0, 1.28), (1.32, 1.26, 0.11), cut=0.06, mat="tyv7_sc_ext_armor_light", bucket="plate")
        b.chamfer_box((-0.36, 0.0, 1.25), (0.42, 1.32, 0.09), cut=0.04, mat="tyv7_sc_ext_armor_stripe_blue", bucket="plate")
        # Recessed dorsal heat-dissipation gills in shroud roof
        b.box((+0.34, 0.0, 1.29), (0.96, 0.66, 0.06), "tyv7_sc_ext_recess_iron", bucket="mech")
        for i in range(6):
            b.box((+0.72 - i * 0.15, 0.0, 1.31), (0.045, 0.60, 0.032), "tyv7_sc_ext_truss_steel", bucket="fine",
                  rot=(0.0, math.radians(-26.0), 0.0))

        # Deep scorched blast-soot inner 2D rectangular afterburner plenum + recessed ion plasma vanes
        b.hollow_frame_extrude(
            _oct2d(0.66, 0.46, 0.14), _oct2d(0.56, 0.36, 0.10), 1.38,
            axis="X", center=(+0.08, 0.0, 0.66), mat="tyv7_sc_ext_blast_soot", bucket="mech",
        )
        # Recessed glowing ion-blue plasma throat core & dark diffuser grid (deep inside nozzle!)
        b.box((+0.34, 0.0, 0.66), (0.12, 1.04, 0.66), "tyv7_sc_ext_emi_ion_blue", bucket="raw")
        for gy in (-0.32, 0.0, +0.32):
            b.box((+0.22, gy, 0.66), (0.16, 0.045, 0.66), "tyv7_sc_ext_blast_soot", bucket="mech")
        b.box((+0.22, 0.0, 0.66), (0.16, 1.06, 0.048), "tyv7_sc_ext_blast_soot", bucket="mech")

        # Articulated Upper & Lower Clamshell Thrust-Reverser Petals (X = -0.45 -> -1.16)
        for sz, pitch_deg in ((+1.0, -11.0), (-1.0, +11.0)):
            pz = 0.66 + sz * 0.56
            b.push_tr((-0.82, 0.0, pz), (0.0, math.radians(pitch_deg), 0.0))
            # Outer titanium-slate armor clamshell lid
            b.chamfer_box((0.0, 0.0, sz * 0.04), (0.72, 1.28, 0.075), cut=0.04, mat="tyv7_sc_ext_armor_slate", bucket="plate")
            # 5 overlapping scorched heat-blued inner vectoring deflector petals
            for pi in range(5):
                py = -0.48 + pi * 0.24
                b.chamfer_box((-0.04, py, -sz * 0.03), (0.64, 0.21, 0.036), cut=0.015,
                              mat="tyv7_sc_ext_titanium_heatblued", bucket="mech")
            b.pop_xform()

        # Side recessed hydraulic thrust-reverser actuator pockets & gleaming chrome linkages
        for sy in (-1.0, 1.0):
            b.chamfer_box((+0.12, sy * 0.82, 0.66), (1.18, 0.14, 0.56), cut=0.04, mat="tyv7_sc_ext_armor_slate", bucket="mech")
            b.box((+0.02, sy * 0.85, 0.66), (0.92, 0.09, 0.36), "tyv7_sc_ext_recess_iron", bucket="mech")
            for sz in (-1.0, 1.0):
                _v7_piston(b, (+0.42, sy * 0.86, 0.66 + sz * 0.24), (-0.72, sy * 0.68, 0.66 + sz * 0.52),
                           barrel_r=0.030, barrel_frac=0.56)
        b.add_socket("drive_mount_fwd", (+1.06, 0.0, 0.66), (+1.0, 0.0, 0.0))

    def build_tyv7_wyv_nacelle_gill_deck(b: ShipKitBuilder) -> None:
        """6. Flush-recessed Wyvern nacelle dorsal heat-exchanger gill deck w/ dark beveled cheek frames."""
        ob = _oct2d(1.76, 0.55, 0.16)
        ot = _oct2d(1.68, 0.49, 0.14)
        it = _oct2d(1.52, 0.39, 0.11)
        b.extrude_poly(ob, 0.020, axis="Z", center=(0.0, 0.0, 0.010), mat="tyv7_sc_ext_recess_iron", bucket="plate")
        _tapered_collar(b, ob, ot, it, 0.0, 0.078, mat="tyv7_sc_ext_armor_dark", bucket="plate")

        # Sleek flush dark-slate border cheeks & low recessed machined titanium divider spine (zero boxy white rails!)
        for sy in (-1.0, 1.0):
            b.chamfer_box((0.0, sy * 0.46, 0.082), (3.08, 0.12, 0.028), cut=0.012, mat="tyv7_sc_ext_armor_slate", bucket="plate")
        b.chamfer_box((0.0, 0.0, 0.072), (3.00, 0.08, 0.036), cut=0.012, mat="tyv7_sc_ext_titanium_machined", bucket="mech")

        # Staggered dual banks of 14 deeply recessed dark angled heat-exchanger louver fins
        for sy in (-0.21, +0.21):
            for i in range(14):
                lx = -1.30 + i * 0.200
                b.box((lx, sy, 0.048), (0.038, 0.29, 0.052), "tyv7_sc_ext_truss_steel", bucket="mech",
                      rot=(0.0, math.radians(-30.0), 0.0))

        # Hooded aft warm-amber thermal dissipation slit tucked flush beneath dark aft cap
        b.box((-1.42, 0.0, 0.058), (0.07, 0.64, 0.018), "tyv7_sc_ext_emi_slit_amber", bucket="raw")
        b.chamfer_box((-1.46, 0.0, 0.084), (0.24, 0.78, 0.028), cut=0.012, mat="tyv7_sc_ext_armor_dark", bucket="mech")
        b.add_socket("gill_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_tyv7_wyv_wingroot_actuator_fairing(b: ShipKitBuilder) -> None:
        """7. Sleek aerodynamic canoe-shaped wing flap-actuator fairing w/ recessed chrome hydraulic linkage."""
        # Multi-station teardrop aerodynamic canoe loft (X = +0.84 fwd -> -0.84 aft)
        canoe_secs = [
            [(+0.84, -0.04, 0.00), (+0.84, +0.04, 0.00), (+0.84, +0.03, 0.055), (+0.84, -0.03, 0.055)],
            [(+0.42, -0.18, 0.00), (+0.42, +0.18, 0.00), (+0.42, +0.13, 0.165), (+0.42, -0.13, 0.165)],
            [(-0.08, -0.22, 0.00), (-0.08, +0.22, 0.00), (-0.08, +0.16, 0.205), (-0.08, -0.16, 0.205)],
            [(-0.56, -0.16, 0.00), (-0.56, +0.16, 0.00), (-0.56, +0.11, 0.150), (-0.56, -0.11, 0.150)],
            [(-0.84, -0.06, 0.02), (-0.84, +0.06, 0.02), (-0.84, +0.04, 0.085), (-0.84, -0.04, 0.085)],
        ]
        b.loft_sections(canoe_secs, mat="tyv7_sc_ext_armor_slate", bucket="plate")
        # Stepped dark crown cap & recessed aft actuator pocket with exposed chrome piston
        b.chamfer_box((+0.12, 0.0, 0.195), (0.76, 0.20, 0.036), cut=0.02, mat="tyv7_sc_ext_armor_dark", bucket="mech")
        b.box((-0.44, 0.0, 0.088), (0.58, 0.16, 0.10), "tyv7_sc_ext_recess_iron", bucket="mech")
        _v7_piston(b, (-0.18, 0.0, 0.095), (-0.78, 0.0, 0.065), barrel_r=0.026, barrel_frac=0.52)
        _v7_hinge_knuckle(b, (-0.78, 0.0, 0.062), width=0.14, r=0.022)
        b.add_socket("canoe_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_tyv7_wyv_flush_turret_barbette(b: ShipKitBuilder) -> None:
        """8. Low-profile sunken octagonal Wyvern dorsal turret barbette & streamlined twin-autocannon cupola."""
        # Sloped octagonal outer glacis apron collar
        ob = _oct2d(0.92, 0.92, 0.36)
        ot = _oct2d(0.76, 0.76, 0.30)
        it = _oct2d(0.62, 0.62, 0.24)
        b.extrude_poly(ob, 0.028, axis="Z", center=(0.0, 0.0, 0.014), mat="tyv7_sc_ext_recess_iron", bucket="plate")
        _tapered_collar(b, ob, ot, it, 0.0, 0.13, mat="tyv7_sc_ext_armor_dark", bucket="heavy")
        # Sunken machined titanium slew ring + bolt perimeter
        b.ring((0.0, 0.0, 0.145), 0.60, 0.46, 0.055, "tyv7_sc_ext_titanium_machined", segs=24, bucket="mech")
        for bi in range(8):
            a = bi * (math.pi * 0.25) + math.pi * 0.125
            _hex_bolt(b, (math.cos(a) * 0.72, math.sin(a) * 0.72, 0.13), r=0.014, h=0.010)

        # Low-drag angular armored remote turret gunhouse (NO tall boxy toy dome!)
        tur_secs = [
            [(-0.56, -0.44, 0.17), (-0.56, +0.44, 0.17), (-0.56, +0.34, 0.40), (-0.56, -0.34, 0.40)],
            [(+0.05, -0.48, 0.17), (+0.05, +0.48, 0.17), (+0.05, +0.36, 0.44), (+0.05, -0.36, 0.44)],
            [(+0.52, -0.36, 0.19), (+0.52, +0.36, 0.19), (+0.52, +0.26, 0.38), (+0.52, -0.26, 0.38)],
        ]
        b.loft_sections(tur_secs, mat="tyv7_sc_ext_armor_slate", bucket="heavy")
        b.chamfer_box((-0.06, 0.0, 0.445), (0.86, 0.62, 0.055), cut=0.04, mat="tyv7_sc_ext_armor_light", bucket="plate")
        for sy in (-1.0, 1.0):
            b.chamfer_box((-0.08, sy * 0.44, 0.30), (0.64, 0.06, 0.08), cut=0.015, mat="tyv7_sc_ext_armor_stripe_blue", bucket="fine")

        # Recessed EO/IR optical targeting visor + twin parallel heavy S2 autocannon barrels
        b.chamfer_box((+0.48, 0.0, 0.36), (0.14, 0.28, 0.10), cut=0.02, mat="tyv7_sc_ext_armor_dark", bucket="mech")
        b.box((+0.54, 0.0, 0.36), (0.04, 0.20, 0.055), "tyv7_sc_ext_optic_lens", bucket="raw")
        for sy in (-0.22, +0.22):
            b.cylinder((+0.96, sy, 0.29), 0.036, 1.05, "tyv7_sc_ext_titanium_heatblued", segs=16, bucket="smooth",
                       rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((+0.68, sy, 0.29), 0.052, 0.36, "tyv7_sc_ext_truss_steel", segs=16, bucket="mech",
                       rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((+1.50, sy, 0.29), 0.046, 0.12, "tyv7_sc_ext_blast_soot", segs=14, bucket="mech",
                       rot=(0.0, math.pi * 0.5, 0.0))
        b.add_socket("barbette_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    # =======================================================================
    # GROUP B: 8 HALCYON V7 BESPOKE CURVED-CARAPACE CORVETTE ASSEMBLIES
    # =======================================================================

    def build_tyv7_hal_curved_carapace_rib_arch(b: ShipKitBuilder) -> None:
        """9. Sleek flush conformal Halcyon transverse structural armor rib hugging the exact carapace vault (ZERO protruding horns!)."""
        # Gentle conformal elliptical arch curving smoothly from outer shoulder (+Y=+2.6 m, Z=0.0 m)
        # up to inner spine canyon rim (+Y=-2.6 m, Z=+1.08 m) — hugs Halcyon's broad curved shell flush!
        n_seg = 11
        web_secs = []
        cap_secs = []
        for i in range(n_seg):
            u = i / (n_seg - 1)  # 0 = inner spine rim, 1 = outer chine rim
            y = -2.55 + u * 5.10
            # Exact smooth vault dome profile: highest near inner edge (u=0 -> z=0.98), curving smoothly down to outer chine (u=1 -> z=0.0)
            z = 0.98 * math.cos(u * math.pi * 0.48) ** 0.88
            # Outward normal along the smooth arch curve
            dz_du = -0.98 * 0.88 * (math.pi * 0.48) * math.sin(u * math.pi * 0.48) * (max(0.05, math.cos(u * math.pi * 0.48)) ** -0.12)
            dy_du = 5.10
            ny = -dz_du
            nz = dy_du
            nl = max(1e-5, math.hypot(ny, nz))
            ny, nz = ny / nl, nz / nl

            # Tapered flush dark expansion-seam web seated cleanly inside the carapace split
            w_h = 0.48 - 0.10 * u
            web_secs.append([
                (-w_h, y, z - 0.10), (+w_h, y, z - 0.10),
                (+w_h * 0.82, y + ny * 0.055, z + nz * 0.055), (-w_h * 0.82, y + ny * 0.055, z + nz * 0.055),
            ])
            # Ultra-sleek flush titanium-slate cap band (+4.5 cm proud, zero vertical rabbit-ear horn!)
            c_h = 0.24 - 0.05 * u
            cap_secs.append([
                (-c_h, y + ny * 0.045, z + nz * 0.045), (+c_h, y + ny * 0.045, z + nz * 0.045),
                (+c_h * 0.74, y + ny * 0.105, z + nz * 0.105), (-c_h * 0.74, y + ny * 0.105, z + nz * 0.105),
            ])
            if i in (2, 5, 8):
                tilt = math.atan2(-ny, nz)
                b.chamfer_box((0.0, y + ny * 0.085, z + nz * 0.085), (0.68, 0.22, 0.075), cut=0.02,
                              mat="tyv7_sc_ext_titanium_machined", bucket="mech",
                              rot=(tilt, 0.0, 0.0))
                b.box((0.0, y + ny * 0.120, z + nz * 0.120), (0.34, 0.06, 0.024), "tyv7_sc_ext_armor_stripe_blue", bucket="fine",
                      rot=(tilt, 0.0, 0.0))

        b.loft_sections(web_secs, mat="tyv7_sc_ext_armor_dark", bucket="heavy")
        b.loft_sections(cap_secs, mat="tyv7_sc_ext_armor_slate", bucket="plate")
        b.add_socket("arch_mid", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_tyv7_hal_spine_louver_manifold(b: ShipKitBuilder) -> None:
        """10. Recessed dual-bank corvette spine canyon cooling louver manifold w/ copper pipes & hooded slits."""
        ob = _oct2d(2.40, 0.86, 0.22)
        ot = _oct2d(2.30, 0.78, 0.20)
        it = _oct2d(2.12, 0.64, 0.16)
        b.extrude_poly(ob, 0.032, axis="Z", center=(0.0, 0.0, 0.016), mat="tyv7_sc_ext_recess_iron", bucket="plate")
        _tapered_collar(b, ob, ot, it, 0.0, 0.26, mat="tyv7_sc_ext_armor_dark", bucket="heavy")

        # Stepped longitudinal canyon coaming curbs & central armored manifold header spine
        for sy in (-1.0, 1.0):
            b.chamfer_box((0.0, sy * 0.74, 0.275), (4.35, 0.22, 0.065), cut=0.03, mat="tyv7_sc_ext_armor_slate", bucket="plate")
        b.chamfer_box((0.0, 0.0, 0.195), (4.20, 0.24, 0.12), cut=0.03, mat="tyv7_sc_ext_armor_dark", bucket="mech")

        # Twin deep recessed banks of 18 angled dark thermal radiator fins
        for sy in (-0.36, +0.36):
            for i in range(18):
                lx = -1.96 + i * 0.23
                b.box((lx, sy, 0.125), (0.048, 0.44, 0.145), "tyv7_sc_ext_truss_steel", bucket="mech",
                      rot=(0.0, math.radians(-28.0), 0.0))

        # High-pressure copper & braided titanium cryo-coolant pipes clamped neatly inside the canyon
        for py, pmat in ((-0.16, "tyv7_sc_ext_pipe_copper"), (+0.16, "tyv7_sc_ext_pipe_braid")):
            b.tube((-2.06, py, 0.245), (+2.06, py, 0.245), 0.042, pmat, segs=14, bucket="smooth")
            for cx in (-1.50, -0.50, +0.50, +1.50):
                b.box((cx, py, 0.245), (0.09, 0.12, 0.11), "tyv7_sc_ext_titanium_machined", bucket="fine")

        # Hooded warm-amber Polaris thermal exhaust glow slits tucked deep under overhanging shadow baffles!
        for sx in (-1.15, +1.15):
            b.box((sx, 0.0, 0.235), (1.35, 0.055, 0.026), "tyv7_sc_ext_emi_slit_amber", bucket="raw")
            b.chamfer_box((sx, 0.0, 0.285), (1.48, 0.22, 0.048), cut=0.02, mat="tyv7_sc_ext_armor_light", bucket="plate")
        b.add_socket("canyon_floor", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_tyv7_hal_sunken_corvette_barbette(b: ShipKitBuilder) -> None:
        """11. Sunken corvette dorsal S3 twin-railgun turret & sloped octagonal armored ring barbette collar."""
        # Wide sloped chamfered outer armored glacis collar blending into Halcyon's spine
        ob = _oct2d(2.10, 2.10, 0.82)
        ot = _oct2d(1.78, 1.78, 0.68)
        it = _oct2d(1.42, 1.42, 0.54)
        b.extrude_poly(ob, 0.045, axis="Z", center=(0.0, 0.0, 0.022), mat="tyv7_sc_ext_recess_iron", bucket="heavy")
        _tapered_collar(b, ob, ot, it, 0.0, 0.38, mat="tyv7_sc_ext_armor_dark", bucket="heavy")

        # Machined titanium heavy recessed slew bearing ring + 12 perimeter clamp bolts
        b.ring((0.0, 0.0, 0.42), 1.42, 1.12, 0.14, "tyv7_sc_ext_titanium_machined", segs=32, bucket="mech")
        for bi in range(12):
            a = bi * (2.0 * math.pi / 12.0)
            _hex_bolt(b, (math.cos(a) * 1.62, math.sin(a) * 1.62, 0.38), r=0.030, h=0.022)

        # Low-slung faceted armored corvette S3 turret gunhouse
        gh_secs = [
            [(-1.42, -1.08, 0.46), (-1.42, +1.08, 0.46), (-1.42, +0.86, 1.04), (-1.42, -0.86, 1.04)],
            [(+0.12, -1.24, 0.46), (+0.12, +1.24, 0.46), (+0.12, +0.94, 1.12), (+0.12, -0.94, 1.12)],
            [(+1.16, -0.96, 0.50), (+1.16, +0.96, 0.50), (+1.16, +0.72, 0.96), (+1.16, -0.72, 0.96)],
        ]
        b.loft_sections(gh_secs, mat="tyv7_sc_ext_armor_slate", bucket="heavy")
        # Stepped chalk-grey interlocking roof armor slabs + muted steel-blue cheek trim + rear vent bustle
        b.chamfer_box((-0.18, 0.0, 1.14), (2.05, 1.46, 0.11), cut=0.08, mat="tyv7_sc_ext_armor_light", bucket="plate")
        for sy in (-1.0, 1.0):
            b.chamfer_box((-0.15, sy * 1.18, 0.78), (1.65, 0.14, 0.16), cut=0.03, mat="tyv7_sc_ext_armor_stripe_blue", bucket="plate")
        b.box((-1.44, 0.0, 0.76), (0.14, 1.42, 0.36), "tyv7_sc_ext_recess_iron", bucket="mech")
        for i in range(6):
            b.box((-1.48, -0.58 + i * 0.23, 0.76), (0.06, 0.04, 0.32), "tyv7_sc_ext_truss_steel", bucket="fine")

        # Armored top fire-control EO/IR sensor housing
        b.chamfer_box((+0.42, 0.0, 1.24), (0.56, 0.52, 0.18), cut=0.04, mat="tyv7_sc_ext_armor_dark", bucket="mech")
        b.box((+0.68, 0.0, 1.24), (0.08, 0.36, 0.10), "tyv7_sc_ext_optic_lens", bucket="raw")

        # Twin heavy S3 electromagnetic railgun barrels (3.6m reach) w/ copper accelerator coils & recoil sleeves
        for sy in (-0.46, +0.46):
            b.chamfer_box((+1.38, sy, 0.76), (0.96, 0.30, 0.34), cut=0.04, mat="tyv7_sc_ext_armor_dark", bucket="heavy")
            for sz in (-0.085, +0.085):
                b.chamfer_box((+2.75, sy, 0.76 + sz), (2.45, 0.12, 0.068), cut=0.015,
                              mat="tyv7_sc_ext_titanium_heatblued", bucket="mech")
            b.box((+2.65, sy, 0.76), (2.15, 0.065, 0.095), "tyv7_sc_ext_pipe_copper", bucket="fine")
            for rx in (+1.95, +2.55, +3.15, +3.68):
                b.chamfer_box((rx, sy, 0.76), (0.16, 0.22, 0.26), cut=0.03, mat="tyv7_sc_ext_titanium_machined", bucket="mech")
            _v7_piston(b, (+1.05, sy, 0.54), (+2.15, sy, 0.54), barrel_r=0.045, barrel_frac=0.56)
        b.add_socket("corvette_barbette_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_tyv7_hal_flush_docking_collar(b: ShipKitBuilder) -> None:
        """12. Flush-recessed naval corvette docking airlock collar w/ 8 radial magnetic clamps & iris hatch."""
        ob = _oct2d(1.28, 1.28, 0.48)
        ot = _oct2d(1.16, 1.16, 0.42)
        it = _oct2d(0.96, 0.96, 0.36)
        b.extrude_poly(ob, 0.035, axis="Z", center=(0.0, 0.0, 0.017), mat="tyv7_sc_ext_recess_iron", bucket="heavy")
        _tapered_collar(b, ob, ot, it, 0.0, 0.28, mat="tyv7_sc_ext_armor_slate", bucket="heavy")

        # Concentric machined titanium docking ring & dark rubberized seal collar
        b.ring((0.0, 0.0, 0.24), 0.92, 0.74, 0.12, "tyv7_sc_ext_titanium_machined", segs=32, bucket="mech")
        b.ring((0.0, 0.0, 0.28), 0.76, 0.68, 0.06, "tyv7_sc_ext_blast_soot", segs=32, bucket="smooth")

        # Sunken armored central iris pressure door w/ X-stiffening ribs
        b.cylinder((0.0, 0.0, 0.12), 0.68, 0.14, "tyv7_sc_ext_armor_dark", segs=28, bucket="plate")
        for ang in (0.0, math.pi * 0.25, math.pi * 0.5, math.pi * 0.75):
            b.box((0.0, 0.0, 0.19), (1.26, 0.065, 0.035), "tyv7_sc_ext_truss_steel", bucket="mech", rot=(0.0, 0.0, ang))
        b.ring((0.0, 0.0, 0.20), 0.24, 0.15, 0.045, "tyv7_sc_ext_titanium_machined", segs=20, bucket="mech")

        # 8 Radial articulated magnetic docking clamp jaws + 4 hooded alignment slit beacons
        for i in range(8):
            a = i * (math.pi * 0.25)
            b.push_tr((math.cos(a) * 0.88, math.sin(a) * 0.88, 0.26), (0.0, 0.0, a))
            b.chamfer_box((0.0, 0.0, 0.02), (0.24, 0.14, 0.12), cut=0.02, mat="tyv7_sc_ext_truss_steel", bucket="mech")
            b.box((-0.10, 0.0, 0.06), (0.10, 0.08, 0.04), "tyv7_sc_ext_titanium_machined", bucket="fine")
            b.pop_xform()
        for i in range(4):
            a = i * (math.pi * 0.5) + math.pi * 0.25
            b.push_tr((math.cos(a) * 1.06, math.sin(a) * 1.06, 0.28), (0.0, 0.0, a))
            b.box((0.0, 0.0, 0.0), (0.12, 0.20, 0.055), "tyv7_sc_ext_armor_dark", bucket="mech")
            b.box((0.04, 0.0, 0.01), (0.04, 0.14, 0.022), "tyv7_sc_ext_emi_flood_cool" if i % 2 == 0 else "tyv7_sc_ext_emi_slit_amber",
                  bucket="raw")
            b.pop_xform()
        b.add_socket("dock_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    def build_tyv7_hal_keel_buttress_rib(b: ShipKitBuilder) -> None:
        """13. Sculpted diagonal structural undercut buttress rib w/ armored hydraulic/coolant conduit saddles."""
        # Upper hull anchor plate (Z=+1.72, spanning outward Y=0..+3.25) & lower keel anchor plate (Y=0, Z=0..+1.72)
        b.chamfer_box((0.0, +1.55, +1.68), (1.12, 3.30, 0.16), cut=0.08, mat="tyv7_sc_ext_armor_dark", bucket="heavy")
        b.chamfer_box((0.0, +0.08, +0.86), (1.12, 0.20, 1.72), cut=0.08, mat="tyv7_sc_ext_armor_dark", bucket="heavy")

        # Main diagonal cantilevered box-girder buttress chord (from lower keel (0,0.14,0.12) up to overhang (0,3.10,1.62))
        b.beam((0.0, +0.16, +0.14), (0.0, +3.12, +1.64), 0.56, 0.36, "tyv7_sc_ext_armor_slate", bucket="heavy")
        # Outer chamfered armor cap plates flanking the buttress web
        for sx in (-0.30, +0.30):
            b.beam((sx, +0.20, +0.18), (sx, +3.08, +1.60), 0.09, 0.42, "tyv7_sc_ext_armor_dark", bucket="plate")
        # Recessed triangular structural web + diagonal bracing strut
        b.beam((0.0, +0.22, +1.55), (0.0, +1.78, +0.96), 0.34, 0.24, "tyv7_sc_ext_truss_steel", bucket="mech")
        b.beam((0.0, +1.15, +1.60), (0.0, +2.35, +1.28), 0.26, 0.20, "tyv7_sc_ext_titanium_machined", bucket="mech")

        # 3 Clamped armored hydraulic / power / coolant conduit saddles running orthogonally along X!
        for sy, sz, pmat, pr in (
            (+0.62, +1.26, "tyv7_sc_ext_pipe_braid", 0.115),
            (+1.02, +1.34, "tyv7_sc_ext_pipe_copper", 0.082),
            (+1.38, +1.40, "tyv7_sc_ext_titanium_machined", 0.072),
        ):
            b.ring((0.0, sy, sz), pr * 1.48, pr * 1.05, 0.42, "tyv7_sc_ext_truss_steel", segs=18, bucket="mech",
                   rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((0.0, sy, sz), pr, 1.18, pmat, segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.add_socket("buttress_keel", (0.0, 0.0, 0.86), (0.0, -1.0, 0.0))

    def build_tyv7_hal_flank_casemate_bay(b: ShipKitBuilder) -> None:
        """14. Recessed armored corvette forward flank casemate gun housing cradling twin-linked broadside cannon."""
        # Sloped compound-faceted armored casemate shroud conforming to Halcyon's forward chin curve
        case_secs = [
            [(-2.15, -0.78, -0.68), (-2.15, +0.78, -0.68), (-2.15, +0.72, +0.74), (-2.15, -0.72, +0.74)],
            [(+0.25, -0.82, -0.66), (+0.25, +0.82, -0.66), (+0.25, +0.70, +0.72), (+0.25, -0.70, +0.72)],
            [(+1.45, -0.66, -0.52), (+1.45, +0.66, -0.52), (+1.45, +0.54, +0.58), (+1.45, -0.54, +0.58)],
        ]
        b.loft_sections(case_secs, mat="tyv7_sc_ext_armor_dark", bucket="heavy")

        # Stepped chalk-grey upper blast apron & muted Polaris steel-blue lateral tactical stripe
        b.chamfer_box((-0.38, 0.0, +0.74), (3.15, 1.18, 0.16), cut=0.08, mat="tyv7_sc_ext_armor_light", bucket="plate")
        b.chamfer_box((-0.45, +0.80, +0.16), (2.40, 0.10, 0.22), cut=0.03, mat="tyv7_sc_ext_armor_stripe_blue", bucket="plate")
        # Recessed lateral cooling louver deck on casemate cheek
        b.box((-0.55, +0.78, -0.22), (1.72, 0.12, 0.36), "tyv7_sc_ext_recess_iron", bucket="mech")
        for i in range(8):
            b.box((-1.25 + i * 0.20, +0.82, -0.22), (0.045, 0.08, 0.30), "tyv7_sc_ext_truss_steel", bucket="fine",
                  rot=(0.0, 0.0, math.radians(-24.0)))

        # Recessed forward spherical gimbal mantlet collar + titanium pivot trunnions
        b.ring((+1.44, 0.0, 0.02), 0.56, 0.38, 0.32, "tyv7_sc_ext_titanium_machined", segs=22, bucket="mech",
               rot=(0.0, math.pi * 0.5, 0.0))
        b.sphere((+1.26, 0.0, 0.02), 0.42, "tyv7_sc_ext_armor_slate", u_segs=20, v_segs=14, bucket="smooth")

        # Twin-linked heavy corvette forward cannon barrels + armored cooling shroud + recoil cylinders
        b.chamfer_box((+1.82, 0.0, 0.02), (0.96, 0.52, 0.44), cut=0.06, mat="tyv7_sc_ext_armor_slate", bucket="mech")
        for sz in (-0.11, +0.11):
            b.cylinder((+2.96, 0.0, 0.02 + sz), 0.068, 2.35, "tyv7_sc_ext_titanium_heatblued", segs=18, bucket="smooth",
                       rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((+4.18, 0.0, 0.02 + sz), 0.088, 0.26, "tyv7_sc_ext_blast_soot", segs=16, bucket="mech",
                       rot=(0.0, math.pi * 0.5, 0.0))
        for rx in (+2.55, +3.35):
            b.chamfer_box((rx, 0.0, 0.02), (0.18, 0.24, 0.40), cut=0.03, mat="tyv7_sc_ext_titanium_machined", bucket="mech")
        for sy in (-0.26, +0.26):
            _v7_piston(b, (+1.42, sy, 0.02), (+2.52, sy, 0.02), barrel_r=0.042, barrel_frac=0.58)
        b.add_socket("casemate_inboard", (0.0, -0.78, 0.0), (0.0, -1.0, 0.0))

    def build_tyv7_hal_quad_drive_cowling(b: ShipKitBuilder) -> None:
        """15. Sculpted interlocking stern drive cowling w/ 12 heat-blued segmented vector petals & actuators."""
        # Multi-station faceted octagonal outer armored nacelle cowling (X = +2.50 fwd -> -1.10 aft)
        c_out = _oct2d(1.56, 1.16, 0.44)
        c_in = _oct2d(1.26, 0.90, 0.32)
        b.hollow_frame_extrude(c_out, c_in, 3.40, axis="X", center=(+0.70, 0.0, 0.0),
                               mat="tyv7_sc_ext_armor_dark", bucket="heavy")
        # Stepped chalk-grey dorsal armor hood + muted Polaris steel-blue rear band + recessed dorsal louvers
        b.chamfer_box((+0.92, 0.0, +1.18), (2.75, 2.28, 0.20), cut=0.12, mat="tyv7_sc_ext_armor_light", bucket="plate")
        b.chamfer_box((-0.64, 0.0, +1.14), (0.72, 2.38, 0.16), cut=0.06, mat="tyv7_sc_ext_armor_stripe_blue", bucket="plate")
        b.box((+0.90, 0.0, +1.22), (1.92, 1.18, 0.10), "tyv7_sc_ext_recess_iron", bucket="mech")
        for i in range(8):
            b.box((+1.68 - i * 0.22, 0.0, +1.26), (0.055, 1.08, 0.055), "tyv7_sc_ext_truss_steel", bucket="fine",
                  rot=(0.0, math.radians(-26.0), 0.0))

        # Deep scorched blast-soot inner afterburner liner + machined titanium actuator collar ring
        b.ring((-0.92, 0.0, 0.0), 1.30, 1.08, 0.36, "tyv7_sc_ext_titanium_machined", segs=28, bucket="mech",
               rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((-0.15, 0.0, 0.0), 1.08, 1.75, "tyv7_sc_ext_blast_soot", segs=28, bucket="smooth",
                   rot=(0.0, math.pi * 0.5, 0.0), cap_ends=False)

        # Deep recessed ion-blue plasma ring, turbine stator vanes & central plasma cone
        b.ring((+0.12, 0.0, 0.0), 0.96, 0.42, 0.14, "tyv7_sc_ext_emi_ion_blue", segs=28, bucket="raw",
               rot=(0.0, math.pi * 0.5, 0.0))
        b.lathe([(0.02, 0.65), (0.28, 0.25), (0.42, -0.35), (0.36, -0.45)], center=(+0.02, 0.0, 0.0),
                segs=22, mat="tyv7_sc_ext_titanium_heatblued", bucket="smooth",
                rot=(0.0, -math.pi * 0.5, 0.0), closed=False)
        for vi in range(8):
            a = vi * (math.pi * 0.25)
            b.push_tr((0.0, 0.0, 0.0), (a, 0.0, 0.0))
            b.box((-0.05, +0.68, 0.0), (0.24, 0.56, 0.048), "tyv7_sc_ext_blast_soot", bucket="mech")
            b.pop_xform()

        # 12 Overlapping Scorched Heat-Blued Segmented Vectoring Nozzle Petals + 12 Radial Hydraulic Actuators!
        n_petals = 12
        for pi in range(n_petals):
            a = pi * (2.0 * math.pi / n_petals)
            b.push_tr((-1.58, 0.0, 0.0), (a, 0.0, 0.0))
            # Cant petal slightly inward aft for authentic fighter/corvette convergent-divergent nozzle!
            b.chamfer_box((0.0, +1.04, 0.0), (1.36, 0.12, 0.48), cut=0.03,
                          mat="tyv7_sc_ext_titanium_heatblued", bucket="mech",
                          rot=(0.0, 0.0, math.radians(+7.5)))
            b.chamfer_box((+0.12, +1.12, 0.0), (0.98, 0.075, 0.36), cut=0.02,
                          mat="tyv7_sc_ext_armor_slate", bucket="plate",
                          rot=(0.0, 0.0, math.radians(+7.5)))
            _v7_piston(b, (+0.78, +1.22, 0.0), (-0.36, +1.08, 0.0), barrel_r=0.036, barrel_frac=0.56)
            b.pop_xform()
        b.add_socket("cowling_fwd", (+2.40, 0.0, 0.0), (+1.0, 0.0, 0.0))

    def build_tyv7_hal_armored_sensor_mast(b: ShipKitBuilder) -> None:
        """16. Swept armored corvette dorsal sensor spine shroud w/ flush AESA cheeks & twin canted ECM needles."""
        # Sleek multi-station tapered aerodynamic dorsal spine shroud (X = -1.80..+1.80)
        mast_secs = [
            [(-1.80, -0.52, 0.00), (-1.80, +0.52, 0.00), (-1.80, +0.34, 0.48), (-1.80, -0.34, 0.48)],
            [(-0.35, -0.48, 0.00), (-0.35, +0.48, 0.00), (-0.35, +0.28, 0.56), (-0.35, -0.28, 0.56)],
            [(+0.95, -0.36, 0.00), (+0.95, +0.36, 0.00), (+0.95, +0.18, 0.36), (+0.95, -0.18, 0.36)],
            [(+1.80, -0.18, 0.00), (+1.80, +0.18, 0.00), (+1.80, +0.08, 0.14), (+1.80, -0.08, 0.14)],
        ]
        b.loft_sections(mast_secs, mat="tyv7_sc_ext_armor_dark", bucket="heavy")
        b.chamfer_box((-0.62, 0.0, 0.54), (1.85, 0.48, 0.085), cut=0.04, mat="tyv7_sc_ext_armor_light", bucket="plate")

        # Flush canted port & starboard AESA phased-array dielectric panels framed in machined titanium
        for sy in (-1.0, 1.0):
            b.push_tr((-0.25, sy * 0.40, 0.28), (sy * math.radians(-18.0), 0.0, sy * math.radians(-6.0)))
            b.chamfer_box((0.0, 0.0, 0.0), (1.36, 0.075, 0.28), cut=0.02, mat="tyv7_sc_ext_titanium_machined", bucket="mech")
            b.box((0.0, sy * 0.032, 0.0), (1.22, 0.03, 0.20), "tyv7_sc_ext_radar_dielectric", bucket="fine")
            b.pop_xform()

        # Recessed forward EO/IR optical tracking turret blister
        b.chamfer_box((+0.96, 0.0, 0.32), (0.44, 0.32, 0.16), cut=0.03, mat="tyv7_sc_ext_armor_slate", bucket="mech")
        b.sphere((+1.06, 0.0, 0.32), (0.14, 0.12, 0.10), "tyv7_sc_ext_optic_lens", u_segs=18, v_segs=12, bucket="smooth")

        # Swept razor-thin twin titanium comms/ECM whip aerials projecting aft-upward from armored root fairings
        for sy, x_r, length, z_tip in ((+1.0, -0.95, 1.42, 1.15), (-1.0, -1.25, 1.12, 0.96)):
            b.chamfer_box((x_r, sy * 0.22, 0.56), (0.34, 0.12, 0.16), cut=0.02, mat="tyv7_sc_ext_armor_slate", bucket="mech")
            b.tube((x_r, sy * 0.22, 0.62), (x_r - length * 0.86, sy * (0.22 + 0.18), z_tip),
                   0.024, "tyv7_sc_ext_titanium_machined", segs=12, bucket="smooth", r1=0.008)
            b.sphere((x_r - length * 0.86, sy * (0.22 + 0.18), z_tip), 0.016, "tyv7_sc_ext_emi_nav_red", u_segs=10, v_segs=8, bucket="raw")
        b.add_socket("mast_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    BESPOKE_BUILDERS: dict[str, Callable[[ShipKitBuilder], None]] = {
        "tyv7_wyv_glacis_sensor_prow_hood": build_tyv7_wyv_glacis_sensor_prow_hood,
        "tyv7_wyv_wingroot_cheek_intake": build_tyv7_wyv_wingroot_cheek_intake,
        "tyv7_wyv_cheek_gun_trough": build_tyv7_wyv_cheek_gun_trough,
        "tyv7_wyv_dorsal_service_pocket": build_tyv7_wyv_dorsal_service_pocket,
        "tyv7_wyv_clamshell_drive_shroud": build_tyv7_wyv_clamshell_drive_shroud,
        "tyv7_wyv_nacelle_gill_deck": build_tyv7_wyv_nacelle_gill_deck,
        "tyv7_wyv_wingroot_actuator_fairing": build_tyv7_wyv_wingroot_actuator_fairing,
        "tyv7_wyv_flush_turret_barbette": build_tyv7_wyv_flush_turret_barbette,
        "tyv7_hal_curved_carapace_rib_arch": build_tyv7_hal_curved_carapace_rib_arch,
        "tyv7_hal_spine_louver_manifold": build_tyv7_hal_spine_louver_manifold,
        "tyv7_hal_sunken_corvette_barbette": build_tyv7_hal_sunken_corvette_barbette,
        "tyv7_hal_flush_docking_collar": build_tyv7_hal_flush_docking_collar,
        "tyv7_hal_keel_buttress_rib": build_tyv7_hal_keel_buttress_rib,
        "tyv7_hal_flank_casemate_bay": build_tyv7_hal_flank_casemate_bay,
        "tyv7_hal_quad_drive_cowling": build_tyv7_hal_quad_drive_cowling,
        "tyv7_hal_armored_sensor_mast": build_tyv7_hal_armored_sensor_mast,
    }

    def build_bespoke_part(
        part_id: str,
        mats: dict[str, bpy.types.Material] | None = None,
    ) -> tuple[bpy.types.Object, list[dict[str, Any]]]:
        """Builds a single bespoke V7 Tessel Yards exterior assembly w/ 4K Herringbone-Torus UVs & Coat=0.0."""
        if part_id not in BESPOKE_BUILDERS:
            raise KeyError(f"Unknown Tessel Yards V7 bespoke part_id: {part_id!r}")
        if mats is None:
            mats = build_tessel_v7_ext_materials()
        b = ShipKitBuilder(part_id, slots=TYV7_SLOTS)
        BESPOKE_BUILDERS[part_id](b)
        obj = b.finish(mats)
        project_herringbone_torus_uvs(obj.data, uv_per_meter=0.50, cylindrical_wrap=False)
        return obj, b.sockets

    def get_bespoke_part_mesh(
        part_id: str,
        mats: dict[str, bpy.types.Material],
        cache: dict[str, bpy.types.Mesh],
        prefix: str = "tyv7",
    ) -> bpy.types.Mesh:
        """Caches & returns a single bespoke V7 mesh datablock for zero-overhead instancing."""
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

    def build_and_export_v7_bespoke_kit(
        out_dir: str = TESSEL_V7_EXT_OUT_DIR,
        mats: dict[str, bpy.types.Material] | None = None,
        keep_meshes: bool = False,
    ) -> tuple[dict[str, Any], dict[str, bpy.types.Mesh]]:
        """Builds & exports all 16 bespoke Tessel Yards V7 exterior assemblies to GLB + manifest."""
        os.makedirs(out_dir, exist_ok=True)
        if mats is None:
            mats = build_tessel_v7_ext_materials()

        manifest_parts: dict[str, Any] = {}
        mesh_cache: dict[str, bpy.types.Mesh] = {}
        total_tris = 0

        for part_id in BESPOKE_PART_ORDER:
            obj, sockets = build_bespoke_part(part_id, mats=mats)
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

            if keep_meshes:
                me.use_fake_user = True
                mesh_cache[f"tyv7__{part_id}"] = me
                bpy.data.objects.remove(obj, do_unlink=True)
            else:
                bpy.data.objects.remove(obj, do_unlink=True)
                if me.users == 0:
                    bpy.data.meshes.remove(me)

        cc_audit = {
            "checked_bsdf": sum(
                1 for m in mats.values() if m.use_nodes and m.node_tree
                for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"
            ),
            "clearcoat_violations": [
                f"{nm}: Coat Weight={inp.default_value}"
                for nm, m in mats.items() if m.use_nodes and m.node_tree
                for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"
                for inp in [n.inputs.get("Coat Weight") or n.inputs.get("Clearcoat")]
                if inp is not None and float(inp.default_value) > 1e-5
            ],
        }
        cc_audit["zero_clearcoat_pass"] = len(cc_audit["clearcoat_violations"]) == 0
        if not cc_audit["zero_clearcoat_pass"]:
            raise RuntimeError(f"Tessel V7 bespoke kit clearcoat audit FAILED: {cc_audit}")

        manifest = {
            "kit_name": "tessel_yards_v7_ext",
            "manufacturer": "Tessel Yards",
            "version": "v7.0_bespoke_ship_exterior_kit",
            "part_count": len(manifest_parts),
            "total_tris": total_tris,
            "uv_projection": "herringbone_torus_4k_conformed",
            "clearcoat_audit": cc_audit,
            "parts": manifest_parts,
        }
        man_path = os.path.join(out_dir, "tessel_yards_v7_ext_manifest.json")
        with open(man_path, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        print(
            f"[tessel_v7_bespoke_kit] EXPORTED {len(manifest_parts)} bespoke GLBs ({total_tris:,d} tris) "
            f"| clearcoat_pass={cc_audit['zero_clearcoat_pass']} -> {out_dir}",
            flush=True,
        )
        return manifest, mesh_cache

    # -----------------------------------------------------------------------
    # Shared V7 6-Angle Brutal Visual Inspection Studio Helpers (Blender 5.2 Cycles OptiX)
    # -----------------------------------------------------------------------

    def configure_v7_cycles_agx(
        scene: bpy.types.Scene,
        width: int,
        height: int,
        samples: int = 96,
        exposure: float = 0.12,
    ) -> None:
        pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
        scene.cycles.adaptive_threshold = 0.015
        scene.cycles.max_bounces = 8
        scene.cycles.diffuse_bounces = 4
        scene.cycles.glossy_bounces = 4
        scene.cycles.transmission_bounces = 6
        scene.cycles.transparent_max_bounces = 8
        scene.render.image_settings.file_format = "PNG"
        scene.view_settings.exposure = exposure
        try:
            scene.view_settings.view_transform = "AgX"
            scene.view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            pass

    def cleanup_lights_and_cams(scene: bpy.types.Scene) -> None:
        for ob in list(bpy.data.objects):
            if ob.type in ("LIGHT", "CAMERA"):
                bpy.data.objects.remove(ob, do_unlink=True)
        for cam in list(bpy.data.cameras):
            if cam.users == 0:
                bpy.data.cameras.remove(cam)
        for lgt in list(bpy.data.lights):
            if lgt.users == 0:
                bpy.data.lights.remove(lgt)

    def cleanup_props(prop_objs: list[bpy.types.Object]) -> None:
        for ob in prop_objs:
            try:
                me = ob.data if ob.type == "MESH" else None
                bpy.data.objects.remove(ob, do_unlink=True)
                if me is not None and me.users == 0:
                    bpy.data.meshes.remove(me)
            except Exception:
                pass
        prop_objs.clear()

    def add_v7_camera(
        scene: bpy.types.Scene,
        pos: tuple[float, float, float],
        target: tuple[float, float, float],
        lens: float = 34.0,
        clip_start: float = 0.05,
        clip_end: float = 800.0,
    ) -> bpy.types.Object:
        cam_d = bpy.data.cameras.new("V7StudioCam")
        cam_d.lens = lens
        cam_d.clip_start = clip_start
        cam_d.clip_end = clip_end
        cam = bpy.data.objects.new("V7StudioCam", cam_d)
        scene.collection.objects.link(cam)
        cam.location = Vector(pos)
        d = Vector(target) - Vector(pos)
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        scene.camera = cam
        return cam

    def add_v7_sun(
        scene: bpy.types.Scene,
        name: str,
        azimuth_deg: float,
        elevation_deg: float = 22.0,
        energy: float = 5.6,
        color: tuple[float, float, float] = (1.0, 0.96, 0.90),
        angle_deg: float = 0.85,
    ) -> bpy.types.Object:
        el = math.radians(elevation_deg)
        az = math.radians(azimuth_deg)
        sun_pos = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
        lgt = bpy.data.lights.new(name, type="SUN")
        lgt.energy = energy
        lgt.color = color
        lgt.angle = math.radians(angle_deg)
        ob = bpy.data.objects.new(name, lgt)
        scene.collection.objects.link(ob)
        ob.location = sun_pos * 50.0
        ob.rotation_euler = (-sun_pos).to_track_quat("-Z", "Y").to_euler()
        return ob

    def add_v7_point(
        scene: bpy.types.Scene,
        name: str,
        pos: tuple[float, float, float],
        energy: float,
        color: tuple[float, float, float] = (1.0, 1.0, 1.0),
        radius: float = 0.25,
        hide_glossy: bool = False,
    ) -> bpy.types.Object:
        lgt = bpy.data.lights.new(name, type="POINT")
        lgt.energy = energy
        lgt.color = color
        lgt.shadow_soft_size = radius
        ob = bpy.data.objects.new(name, lgt)
        scene.collection.objects.link(ob)
        ob.location = Vector(pos)
        if hide_glossy:
            ob.visible_camera = False
            ob.visible_glossy = False
            ob.visible_transmission = False
        return ob

    def add_v7_area(
        scene: bpy.types.Scene,
        name: str,
        pos: tuple[float, float, float],
        target: tuple[float, float, float],
        energy: float,
        color: tuple[float, float, float] = (1.0, 1.0, 1.0),
        size: float = 2.0,
        size_y: float | None = None,
        hide_glossy: bool = False,
    ) -> bpy.types.Object:
        lgt = bpy.data.lights.new(name, type="AREA")
        lgt.energy = energy
        lgt.color = color
        if size_y is not None:
            lgt.shape = "RECTANGLE"
            lgt.size = size
            lgt.size_y = size_y
        else:
            lgt.shape = "SQUARE"
            lgt.size = size
        ob = bpy.data.objects.new(name, lgt)
        scene.collection.objects.link(ob)
        ob.location = Vector(pos)
        d = Vector(target) - Vector(pos)
        ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        if hide_glossy:
            ob.visible_camera = False
            ob.visible_glossy = False
            ob.visible_transmission = False
        return ob

    def set_v7_daylight_sky(scene: bpy.types.Scene, strength: float = 1.75) -> None:
        world = bpy.data.worlds.get("V7_DaylightSky") or bpy.data.worlds.new("V7_DaylightSky")
        scene.world = world
        world.use_nodes = True
        nt = world.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputWorld")
        bg = nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Strength"].default_value = strength

        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = -0.10
        mr.inputs["From Max"].default_value = 0.65

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        cr = ramp.color_ramp
        cr.elements[0].position = 0.0
        cr.elements[0].color = (0.26, 0.27, 0.28, 1.0)
        e_h = cr.elements.new(0.16)
        e_h.color = (0.75, 0.80, 0.86, 1.0)
        e_m = cr.elements.new(0.46)
        e_m.color = (0.48, 0.60, 0.76, 1.0)
        cr.elements[1].position = 0.92
        cr.elements[1].color = (0.26, 0.40, 0.64, 1.0)

        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    def set_v7_interior_world(scene: bpy.types.Scene, strength: float = 0.22) -> None:
        world = bpy.data.worlds.get("V7_InteriorWorld") or bpy.data.worlds.new("V7_InteriorWorld")
        scene.world = world
        world.use_nodes = True
        nt = world.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputWorld")
        bg = nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Color"].default_value = (0.03, 0.04, 0.055, 1.0)
        bg.inputs["Strength"].default_value = strength
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    def _make_v7_tarmac_mat(slab_scale: float = 0.16) -> bpy.types.Material:
        key = f"V7_MatteConcrete_{slab_scale:.2f}"
        mat = bpy.data.materials.get(key)
        if mat is not None:
            return mat
        mat = bpy.data.materials.new(key)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Metallic"].default_value = 0.0
        if bsdf.inputs.get("Specular IOR Level") is not None:
            bsdf.inputs["Specular IOR Level"].default_value = 0.18
        enforce_zero_clearcoat_material(mat)

        tc = nt.nodes.new("ShaderNodeTexCoord")
        brick = nt.nodes.new("ShaderNodeTexBrick")
        brick.offset = 0.0
        brick.inputs["Scale"].default_value = slab_scale
        brick.inputs["Mortar Size"].default_value = 0.0035
        brick.inputs["Mortar Smooth"].default_value = 0.40
        brick.inputs["Brick Width"].default_value = 1.0
        brick.inputs["Row Height"].default_value = 1.0
        brick.inputs["Color1"].default_value = (0.285, 0.290, 0.290, 1.0)
        brick.inputs["Color2"].default_value = (0.248, 0.252, 0.252, 1.0)
        brick.inputs["Mortar"].default_value = (0.135, 0.138, 0.140, 1.0)
        nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])

        n_mac = nt.nodes.new("ShaderNodeTexNoise")
        n_mac.inputs["Scale"].default_value = 0.10
        n_mac.inputs["Detail"].default_value = 8.0
        n_mac.inputs["Roughness"].default_value = 0.70
        nt.links.new(tc.outputs["Object"], n_mac.inputs["Vector"])

        n_fin = nt.nodes.new("ShaderNodeTexNoise")
        n_fin.inputs["Scale"].default_value = 5.5
        n_fin.inputs["Detail"].default_value = 6.0
        n_fin.inputs["Roughness"].default_value = 0.75
        nt.links.new(tc.outputs["Object"], n_fin.inputs["Vector"])

        st_mr = nt.nodes.new("ShaderNodeMapRange")
        st_mr.clamp = True
        st_mr.inputs["From Min"].default_value = 0.46
        st_mr.inputs["From Max"].default_value = 0.80
        st_mr.inputs["To Min"].default_value = 0.0
        st_mr.inputs["To Max"].default_value = 0.30
        nt.links.new(n_mac.outputs["Fac"], st_mr.inputs["Value"])

        mix_st = nt.nodes.new("ShaderNodeMix")
        mix_st.data_type = "RGBA"
        mix_st.inputs[7].default_value = (0.125, 0.128, 0.130, 1.0)
        nt.links.new(st_mr.outputs["Result"], mix_st.inputs[0])
        nt.links.new(brick.outputs["Color"], mix_st.inputs[6])
        nt.links.new(mix_st.outputs[2], bsdf.inputs["Base Color"])

        r_mr = nt.nodes.new("ShaderNodeMapRange")
        r_mr.clamp = True
        r_mr.inputs["From Min"].default_value = 0.0
        r_mr.inputs["From Max"].default_value = 0.30
        r_mr.inputs["To Min"].default_value = 0.94
        r_mr.inputs["To Max"].default_value = 0.84
        nt.links.new(st_mr.outputs["Result"], r_mr.inputs["Value"])
        nt.links.new(r_mr.outputs["Result"], bsdf.inputs["Roughness"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.14
        bump.inputs["Distance"].default_value = 0.012
        nt.links.new(n_fin.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat

    def _make_v7_tarmac_paint(name: str, rgb: tuple[float, float, float]) -> bpy.types.Material:
        mat = bpy.data.materials.get(name)
        if mat is not None:
            return mat
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.0
            bsdf.inputs["Roughness"].default_value = 0.90
            if bsdf.inputs.get("Specular IOR Level") is not None:
                bsdf.inputs["Specular IOR Level"].default_value = 0.16
        enforce_zero_clearcoat_material(mat)
        return mat

    def add_v7_daylight_tarmac(
        scene: bpy.types.Scene,
        z_floor: float,
        pad_rx: float = 18.0,
        pad_ry: float = 15.0,
        slab_scale: float = 0.16,
    ) -> list[bpy.types.Object]:
        created: list[bpy.types.Object] = []
        m_conc = _make_v7_tarmac_mat(slab_scale=slab_scale)
        m_line = _make_v7_tarmac_paint("V7_TarmacOchre", (0.48, 0.42, 0.24))
        m_chalk = _make_v7_tarmac_paint("V7_TarmacChalk", (0.55, 0.56, 0.56))
        m_grate = _make_v7_tarmac_paint("V7_TarmacGrate", (0.14, 0.15, 0.16))

        bpy.ops.mesh.primitive_plane_add(size=max(320.0, pad_rx * 18.0), location=(0.0, 0.0, z_floor))
        fl = bpy.context.active_object
        fl.name = "V7_ConcreteTarmac"
        fl.data.materials.append(m_conc)
        created.append(fl)

        for y_g in (-pad_ry * 0.46, +pad_ry * 0.46):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, y_g, z_floor + 0.005))
            gr = bpy.context.active_object
            gr.scale = (pad_rx * 1.15, 1.25, 0.01)
            gr.data.materials.append(m_grate)
            created.append(gr)

        for lx, ly, sx, sy, m in (
            (0.0, -pad_ry, pad_rx * 2.0, 0.28, m_line),
            (0.0, +pad_ry, pad_rx * 2.0, 0.28, m_line),
            (-pad_rx, 0.0, 0.28, pad_ry * 2.0, m_line),
            (+pad_rx, 0.0, 0.28, pad_ry * 2.0, m_line),
            (0.0, 0.0, pad_rx * 1.6, 0.14, m_chalk),
        ):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(lx, ly, z_floor + 0.007))
            ln = bpy.context.active_object
            ln.scale = (sx, sy, 0.008)
            ln.data.materials.append(m)
            created.append(ln)
        return created

    def add_v7_orbital_horizon(scene: bpy.types.Scene, planet_x: float = 210.0) -> list[bpy.types.Object]:
        """Deep-space sunlit ringed-planet horizon proving 100% unobstructed pilot/corvette cockpit POV!"""
        created: list[bpy.types.Object] = []
        world = bpy.data.worlds.get("V7_OrbitalWorld") or bpy.data.worlds.new("V7_OrbitalWorld")
        scene.world = world
        world.use_nodes = True
        nt = world.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputWorld")
        bg = nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Strength"].default_value = 0.55

        tc = nt.nodes.new("ShaderNodeTexCoord")
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 260.0
        sr = nt.nodes.new("ShaderNodeMapRange")
        sr.clamp = True
        sr.inputs["From Min"].default_value = 0.0
        sr.inputs["From Max"].default_value = 0.055
        sr.inputs["To Min"].default_value = 1.0
        sr.inputs["To Max"].default_value = 0.0
        mix_s = nt.nodes.new("ShaderNodeMix")
        mix_s.data_type = "RGBA"
        mix_s.inputs[6].default_value = (0.012, 0.018, 0.032, 1.0)
        mix_s.inputs[7].default_value = (0.86, 0.90, 1.00, 1.0)
        nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
        nt.links.new(vor.outputs["Distance"], sr.inputs["Value"])
        nt.links.new(sr.outputs["Result"], mix_s.inputs[0])
        nt.links.new(mix_s.outputs[2], bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

        p_loc = (planet_x, -14.0, -16.0)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=54.0, location=p_loc)
        pl = bpy.context.active_object
        pl.name = "V7_OrbitalPlanet"
        pl.data.polygons.foreach_set("use_smooth", [True] * len(pl.data.polygons))
        m_pl = bpy.data.materials.new("V7_PlanetMat")
        m_pl.use_nodes = True
        pnt = m_pl.node_tree
        pnt.nodes.clear()
        pout = pnt.nodes.new("ShaderNodeOutputMaterial")
        pbsdf = pnt.nodes.new("ShaderNodeBsdfPrincipled")
        pbsdf.inputs["Roughness"].default_value = 0.88
        enforce_zero_clearcoat_material(m_pl)
        ptc = pnt.nodes.new("ShaderNodeTexCoord")
        psep = pnt.nodes.new("ShaderNodeSeparateXYZ")
        pn = pnt.nodes.new("ShaderNodeTexNoise")
        pn.inputs["Scale"].default_value = 3.2
        pn.inputs["Detail"].default_value = 6.0
        pramp = pnt.nodes.new("ShaderNodeValToRGB")
        pramp.color_ramp.elements[0].position = 0.25
        pramp.color_ramp.elements[0].color = (0.08, 0.18, 0.34, 1.0)
        e1 = pramp.color_ramp.elements.new(0.58)
        e1.color = (0.28, 0.44, 0.62, 1.0)
        pramp.color_ramp.elements[1].position = 0.86
        pramp.color_ramp.elements[1].color = (0.74, 0.82, 0.90, 1.0)
        pmix = pnt.nodes.new("ShaderNodeMix")
        pmix.data_type = "FLOAT"
        pmix.inputs[0].default_value = 0.35
        pnt.links.new(ptc.outputs["Generated"], psep.inputs["Vector"])
        pnt.links.new(ptc.outputs["Generated"], pn.inputs["Vector"])
        pnt.links.new(psep.outputs["Z"], pmix.inputs[2])
        pnt.links.new(pn.outputs["Fac"], pmix.inputs[3])
        pnt.links.new(pmix.outputs[0], pramp.inputs["Fac"])
        pnt.links.new(pramp.outputs["Color"], pbsdf.inputs["Base Color"])
        pnt.links.new(pbsdf.outputs["BSDF"], pout.inputs["Surface"])
        pl.data.materials.append(m_pl)
        created.append(pl)

        mat_r1 = pbr.get_emissive_material("V7_Ring1", (0.58, 0.68, 0.78), strength=0.95)
        mat_r2 = pbr.get_emissive_material("V7_Ring2", (0.74, 0.68, 0.56), strength=0.75)
        for ri, (maj_r, min_r, r_m) in enumerate(((80.0, 2.2, mat_r1), (92.0, 1.5, mat_r2))):
            bpy.ops.mesh.primitive_torus_add(
                major_segments=128, minor_segments=20, major_radius=maj_r, minor_radius=min_r,
                location=p_loc, rotation=(math.radians(68.0), math.radians(-22.0), math.radians(16.0)),
            )
            rg = bpy.context.active_object
            rg.scale = (1.0, 1.0, 0.05)
            rg.name = f"V7_Ring_{ri}"
            rg.data.polygons.foreach_set("use_smooth", [True] * len(rg.data.polygons))
            rg.data.materials.append(r_m)
            created.append(rg)

        created.append(add_v7_sun(scene, "V7_OrbitalSun", azimuth_deg=55.0, elevation_deg=26.0, energy=5.4))
        return created

    def render_to_rgb_u8(scene: bpy.types.Scene, tmp_png: str) -> np.ndarray:
        scene.render.filepath = tmp_png
        bpy.ops.render.render(write_still=True)
        return read_image_u8(tmp_png)

    def _cover_fit(arr: np.ndarray, out_w: int, out_h: int) -> np.ndarray:
        h, w, _ = arr.shape
        target_ar = out_w / float(out_h)
        src_ar = w / float(h)
        if src_ar > target_ar:
            new_w = max(2, int(round(h * target_ar)))
            x0 = (w - new_w) // 2
            cropped = arr[:, x0:x0 + new_w]
        else:
            new_h = max(2, int(round(w / target_ar)))
            y0 = (h - new_h) // 2
            cropped = arr[y0:y0 + new_h, :]
        return fit_rgb_u8(cropped, out_w, out_h, bg=(14, 17, 22))

    def compose_2up_clean_split(
        title: str,
        badge: str,
        left_img: np.ndarray,
        left_lbl: str,
        right_img: np.ndarray,
        right_lbl: str,
        out_w: int = 1360,
        out_h: int = 620,
    ) -> np.ndarray:
        pad = 8
        header_h = 44
        cap_h = 24
        pw = (out_w - pad * 3) // 2
        ph = out_h - header_h - cap_h - pad * 2
        canvas = np.zeros((out_h, out_w, 3), dtype=np.uint8)
        canvas[:, :] = (13, 16, 21)

        fill_rect(canvas, 0, 0, out_w, header_h, UI_BAR_BG)
        fill_rect(canvas, 0, header_h - 3, out_w, header_h, UI_ACCENT_STEEL)
        draw_text(canvas, title, 14, 14, scale=2, col=UI_TEXT_CHALK)
        draw_text(canvas, badge, out_w - len(badge) * 12 - 14, 14, scale=2, col=UI_TEXT_SUB)

        for idx, (im, lbl) in enumerate(((left_img, left_lbl), (right_img, right_lbl))):
            x0 = pad + idx * (pw + pad)
            y0 = header_h + pad
            canvas[y0:y0 + ph, x0:x0 + pw] = _cover_fit(im, pw, ph)
            ly = y0 + ph
            fill_rect(canvas, x0, ly, x0 + pw, ly + cap_h, UI_BAR_BG)
            fill_rect(canvas, x0, ly, x0 + 5, ly + cap_h, UI_ACCENT_STEEL if idx == 0 else UI_ACCENT_SLATE)
            draw_text(canvas, lbl, x0 + 12, ly + 8, scale=1, col=UI_TEXT_CHALK)
        return canvas

    def compose_6up_inspection_sheet(
        title: str,
        subtitle: str,
        tiles: list[tuple[str, np.ndarray]],
        out_w: int = 1396,
        out_h: int = 910,
    ) -> np.ndarray:
        """Composes a crisp 3x2 labeled 6-angle brutal visual inspection sheet (<= 1400x920)."""
        pad = 8
        header_h = 54
        cap_h = 24
        cols, rows = 3, 2
        tw = (out_w - pad * (cols + 1)) // cols
        th = (out_h - header_h - pad * (rows + 1)) // rows
        ih = th - cap_h

        sheet = np.zeros((out_h, out_w, 3), dtype=np.uint8)
        sheet[:, :] = (12, 15, 20)

        fill_rect(sheet, 0, 0, out_w, header_h, UI_BAR_BG)
        fill_rect(sheet, 0, header_h - 3, out_w, header_h, UI_ACCENT_STEEL)
        draw_text(sheet, title, 14, 9, scale=2, col=UI_TEXT_CHALK)
        draw_text(sheet, subtitle, 14, 34, scale=1, col=UI_TEXT_SUB)

        for idx, (lbl, im) in enumerate(tiles[:6]):
            r, c = divmod(idx, cols)
            x0 = pad + c * (tw + pad)
            y0 = header_h + pad + r * (th + pad)
            # Keep wide 2-up composite panels uncropped so split headers/captions stay 100% legible!
            if im.shape[1] / max(1.0, float(im.shape[0])) > 1.88:
                sheet[y0:y0 + ih, x0:x0 + tw] = fit_rgb_u8(im, tw, ih, bg=(12, 15, 20))
            else:
                sheet[y0:y0 + ih, x0:x0 + tw] = _cover_fit(im, tw, ih)
            fill_rect(sheet, x0, y0 + ih, x0 + tw, y0 + th, UI_BAR_BG)
            fill_rect(sheet, x0, y0 + ih, x0 + 5, y0 + th, UI_ACCENT_STEEL if r == 0 else UI_ACCENT_SLATE)
            draw_text(sheet, lbl, x0 + 12, y0 + ih + 8, scale=1, col=UI_TEXT_CHALK)
        return sheet

    def _parse_kit_args() -> argparse.Namespace:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
        ap = argparse.ArgumentParser(description="Export all 16 Tessel Yards V7 bespoke exterior GLBs")
        ap.add_argument("--out-dir", default=TESSEL_V7_EXT_OUT_DIR)
        return ap.parse_args(argv)

    def main() -> int:
        t0 = time.time()
        args = _parse_kit_args()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        build_and_export_v7_bespoke_kit(out_dir=args.out_dir, keep_meshes=False)
        print(f"[tessel_v7_bespoke_kit] COMPLETE in {time.time() - t0:.1f}s!", flush=True)
        return 0


if __name__ == "__main__":
    if not _HAS_BLENDER:
        print("Run tessel_v7_bespoke_kit.py inside AWS Blender 5.2 via Tools/cloud_gpu.py!", file=sys.stderr)
        raise SystemExit(2)
    raise SystemExit(main())
