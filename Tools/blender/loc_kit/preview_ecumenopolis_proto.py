#!/usr/bin/env python3
"""SpaceGame Ecumenopolis ("CORUSCANT") Phase 3 5-Shot Film-Grade Full-PBR Proof Renderer.

Uses IN-MEMORY multi-slot builders (`megacity_v6_kit`, `meridian_landmarks_kit`,
`starport_town_v2_kit`, `shanty_v3_kit`, `megacity_industrial_v1_kit`, `orbital_v3_kit`,
`macro_arch_kit`, `micro_kit_living_civic`, `micro_kit_frontier`, `micro_kit_variants`,
`micro_kit_variants_wave2`) so EVERY tower, arcade, kiosk, elevator, cantina, and
industrial gantry keeps 100% of its 18-50 distinct scanned-PBR material slots
(ZERO bare smooth canyon slabs, ZERO plain grey floor cubes, ZERO orbital waffle grids,
ZERO snow/moss on Coruscant, ZERO greenery spam!), plus our Phase 3 4K film-grade
pinpoint Coruscant orbital maps and real 171k-tri Wyvern V4.5 + ALL 5 landing gear GLBs!

Renders 5 high-resolution 1600x900 Cycles OptiX + OpenImageDenoise shots into
`SourceAssets/generated/cities/ecumenopolis_proto/`:
  1. `ecu_v3_1_orbital_coruscant_planet.jpg`        — Film-Grade Pinpoint Coruscant From Orbit + Rim-Lit Wyvern V4.5
  2. `ecu_v3_2_luxury_sky_heights.jpg`              — Sunlit Luxury Sky-Heights (Z=+320m), terraced plazas & sculpted sky-traffic
  3. `ecu_v3_3_midlevel_avenue_shops_and_lifts.jpg` — Lived-In Mid-Level Avenue (Z=+140m), sculpted hover-cabs, cafes & lifts
  4. `ecu_v3_4_seedy_underworld_alley_labyrinth.jpg`— Seedy Neon Underworld (Z=0m), crystal-clear signage, wet puddles & smuggler pit
  5. `ecu_v3_5_vertical_canyon_strata_cutaway.jpg`  — 500m Architectural Vertical Cutaway (clad canyon walls & detailed Stratum 0 roofs!)

Usage (ALWAYS run on live NVIDIA L4 GPU workstation — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_ecumenopolis_proto.py \\
      --sync-in SourceAssets/generated/cities/ecumenopolis_proto/maps \\
      --sync-out SourceAssets/generated/cities/ecumenopolis_proto -- --samples 72
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import cargo_hub_v1_kit as cg1  # noqa: E402
from loc_kit import macro_arch_kit as mac  # noqa: E402
from loc_kit import megacity_industrial_v1_kit as indc  # noqa: E402
from loc_kit import megacity_v6_kit as mc6  # noqa: E402
from loc_kit import meridian_landmarks_kit as mlk  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_living_civic as mkl  # noqa: E402
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import micro_kit_variants_wave2 as mkw2  # noqa: E402
from loc_kit import orbital_v3_kit as orb3  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import refinery_v3_kit as rf3  # noqa: E402
from loc_kit import shanty_v3_kit as sh3  # noqa: E402
from loc_kit import starport_town_v2_kit as st2  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "cities", "ecumenopolis_proto")
MAPS_DIR = os.path.join(OUT_DIR, "maps")
DECALS_DIR = os.path.join(PROJECT, "SourceAssets", "pbr_library", "decals")
SIGNAGE_ATLAS_PATH = os.path.join(DECALS_DIR, "scifi_signage_atlas.png")
UI_SCREENS_ATLAS_PATH = os.path.join(DECALS_DIR, "ui_screens_atlas.png")

SIGNAGE_UV_CROPS: dict[str, tuple[float, float, float, float]] = {
    "hangar_bay": (0.015, 0.808, 0.490, 0.990),
    "airlock": (0.510, 0.808, 0.985, 0.990),
    "high_voltage": (0.015, 0.616, 0.490, 0.798),
    "maglock_deck": (0.510, 0.616, 0.985, 0.798),
    "restricted": (0.015, 0.425, 0.490, 0.606),
    "sector_transit": (0.510, 0.425, 0.985, 0.606),
    "hydro_dome": (0.015, 0.234, 0.490, 0.415),
    "deep_core": (0.510, 0.234, 0.985, 0.415),
    "chevrons": (0.005, 0.122, 0.995, 0.212),
    "hazard": (0.005, 0.015, 0.995, 0.102),
}


# ---------------------------------------------------------------------------
# Render Engine Setup (OptiX NVIDIA L4 GPU + OpenImageDenoise)
# ---------------------------------------------------------------------------
def configure_cycles(
    scene: bpy.types.Scene,
    samples: int = 72,
    width: int = 1600,
    height: int = 900,
    exposure: float = 0.0,
) -> str:
    info = pbr.enable_gpu_cycles(scene, samples=samples, width=width, height=height)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 95
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.volume_bounces = 1
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_direct = 16.0
    scene.cycles.sample_clamp_indirect = 6.0
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    try:
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        if hasattr(scene.cycles, "denoising_use_gpu"):
            scene.cycles.denoising_use_gpu = (scene.cycles.device == "GPU")
    except Exception:
        pass
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
        scene.view_settings.look = "High Contrast"
    scene.view_settings.exposure = exposure
    backend = f"{info.get('backend', scene.cycles.device)} ({info.get('devices', [])})"
    print(f"[ecumenopolis_v2] Cycles backend: {backend}", flush=True)
    return backend


def reset_scene() -> bpy.types.Collection:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("EcumenopolisScene")
    bpy.context.scene.collection.children.link(col)
    return col


# ---------------------------------------------------------------------------
# Unified Coruscant Material Palettes (ZERO Snow, ZERO Moss, ZERO Brick Stripes!)
# ---------------------------------------------------------------------------
def build_coruscant_mc6_materials(*, twilight: bool = False) -> dict[str, bpy.types.Material]:
    """Unified Coruscant Imperial Sky-Heights 19-slot PBR palette for `megacity_v6` carapaces:
    warm pearl-ivory ceramic cladding, satin cool blue-steel titanium, brushed champagne-gold
    inlays, forged gunmetal structural mullions, sky-reflecting dark curtain glass w/ subtle
    warm interior office life, luminous cyan/gold chamfer slits (ZERO snow, ZERO striped bricks!)."""
    pfx = f"CorMC6_{'Tw' if twilight else 'Day'}"
    emi = 2.0 if twilight else 1.25

    return {
        "mc6_pearl_cladding": mc6._make_arch_cladding_material(
            f"{pfx}_pearl_cladding", "interior_plaster",
            tint=(0.86, 0.88, 0.92) if not twilight else (0.58, 0.64, 0.74),
            metallic=0.14, rough_lo=0.26, rough_hi=0.56, rough_bias=-0.08,
            scan_scale=0.45, bump_strength=0.60, panel_scale=0.13,
            panel_seam_strength=0.58, panel_var=0.070, frost_amount=0.0,
            grime_amount=0.18, wet_bias=0.0,
        ),
        "mc6_pearl_trim": mc6._make_arch_cladding_material(
            f"{pfx}_pearl_trim", "painted_steel",
            tint=(0.78, 0.82, 0.88) if not twilight else (0.52, 0.58, 0.68),
            metallic=0.40, rough_lo=0.22, rough_hi=0.48, rough_bias=-0.08,
            scan_scale=0.55, bump_strength=0.52, panel_scale=0.20,
            panel_seam_strength=0.44, panel_var=0.055, frost_amount=0.0,
            grime_amount=0.16, wet_bias=0.0,
        ),
        "mc6_steel_blue": mc6._make_arch_cladding_material(
            f"{pfx}_steel_blue", "brushed_titanium",
            tint=(0.24, 0.36, 0.52) if not twilight else (0.15, 0.24, 0.38),
            metallic=0.78, rough_lo=0.20, rough_hi=0.46, rough_bias=-0.08,
            scan_scale=0.48, bump_strength=0.64, panel_scale=0.15,
            panel_seam_strength=0.56, panel_var=0.065, frost_amount=0.0,
            grime_amount=0.22, wet_bias=0.0,
        ),
        "mc6_slate_armor": mc6._make_arch_cladding_material(
            f"{pfx}_slate_armor", "brushed_titanium",
            tint=(0.14, 0.19, 0.27) if not twilight else (0.10, 0.14, 0.22),
            metallic=0.78, rough_lo=0.22, rough_hi=0.50, rough_bias=-0.04,
            scan_scale=0.46, bump_strength=0.68, panel_scale=0.15,
            panel_seam_strength=0.52, panel_var=0.065, frost_amount=0.0,
            grime_amount=0.26, wet_bias=0.0,
        ),
        "mc6_gunmetal_mech": mc6._make_arch_cladding_material(
            f"{pfx}_gunmetal_mech", "brushed_titanium",
            tint=(0.16, 0.20, 0.26),
            metallic=0.84, rough_lo=0.24, rough_hi=0.54, rough_bias=0.0,
            scan_scale=0.65, bump_strength=0.72, panel_scale=0.26,
            panel_seam_strength=0.35, panel_var=0.05, frost_amount=0.0,
            grime_amount=0.30, wet_bias=0.0,
        ),
        "mc6_concrete_light": mc6._make_arch_cladding_material(
            f"{pfx}_concrete_light", "concrete_brutalist",
            tint=(0.62, 0.65, 0.70) if not twilight else (0.34, 0.39, 0.46),
            metallic=0.04, rough_lo=0.42, rough_hi=0.82, rough_bias=0.0,
            scan_scale=0.40, bump_strength=0.72, panel_scale=0.12,
            panel_seam_strength=0.62, panel_var=0.075, frost_amount=0.0,
            grime_amount=0.24, wet_bias=0.0,
        ),
        "mc6_concrete_dark": mc6._make_arch_cladding_material(
            f"{pfx}_concrete_dark", "concrete_brutalist",
            tint=(0.22, 0.26, 0.32),
            metallic=0.04, rough_lo=0.46, rough_hi=0.84, rough_bias=0.04,
            scan_scale=0.38, bump_strength=0.78, panel_scale=0.12,
            panel_seam_strength=0.54, panel_var=0.08, frost_amount=0.0,
            grime_amount=0.34, wet_bias=0.0,
        ),
        "mc6_brushed_champagne": mc6._make_arch_cladding_material(
            f"{pfx}_brushed_champagne", "brushed_titanium",
            tint=(0.88, 0.74, 0.44),
            metallic=0.95, rough_lo=0.14, rough_hi=0.32, rough_bias=-0.18,
            scan_scale=0.75, bump_strength=0.34, panel_scale=0.30,
            panel_seam_strength=0.16, panel_var=0.03, frost_amount=0.0,
            grime_amount=0.08, wet_bias=0.0,
        ),
        "mc6_dark_terrazzo": mc6._make_arch_cladding_material(
            f"{pfx}_dark_terrazzo", "concrete_brutalist",
            tint=(0.14, 0.16, 0.21),
            metallic=0.12, rough_lo=0.16, rough_hi=0.40, rough_bias=-0.22,
            scan_scale=0.55, bump_strength=0.36, panel_scale=0.18,
            panel_seam_strength=0.44, panel_var=0.04, frost_amount=0.0,
            grime_amount=0.14, wet_bias=0.0,
        ),
        "mc6_glass_curtain": mc6._make_mc6_curtain_glass(f"{pfx}_glass_curtain", twilight=twilight),
        "mc6_glass_atrium": mc6._make_frosted_atrium_glass(f"{pfx}_glass_atrium", twilight=twilight),
        "mc6_glass_clear": mc6._make_clear_biodome_glass(f"{pfx}_glass_clear"),
        "mc6_pad_deck": pbr.make_scifi_pad_material(f"{pfx}_pad_deck", climate="none", wealth=0.94),
        "mc6_emi_cyan": pbr.get_emissive_material(f"{pfx}_emi_cyan", (0.18, 0.88, 1.00), strength=8.0 * emi),
        "mc6_emi_violet": pbr.get_emissive_material(f"{pfx}_emi_gold_slit", (1.00, 0.76, 0.34), strength=7.5 * emi),
        "mc6_emi_gold": pbr.get_emissive_material(f"{pfx}_emi_gold", (1.00, 0.74, 0.30), strength=8.5 * emi),
        "mc6_emi_beacon": pbr.get_emissive_material(f"{pfx}_emi_beacon", (1.00, 0.14, 0.08), strength=16.0 * emi),
        "mc6_ui_screen": mk._make_atlas_material(
            f"{pfx}_ui_screen", mk.UI_ATLAS_PATH, emission_strength=4.2 * emi,
            roughness=0.12, base_mult=0.22,
        ),
        "mc6_signage_plate": mk._make_atlas_material(
            f"{pfx}_signage_plate", mk.SIGNAGE_ATLAS_PATH, emission_strength=2.6 * emi,
            roughness=0.22, base_mult=0.52,
        ),
    }


def build_coruscant_mer_materials(mc6_mats: dict[str, bpy.types.Material], *, twilight: bool = False) -> dict[str, bpy.types.Material]:
    """Maps all 18 `mer_concord_spire_540m` / `mer_concord_capitol_140m` slots cleanly onto
    the exact unified Coruscant Luxury pearl/blue-steel/champagne-gold palette (ZERO moss!)."""
    return {
        "mer_limestone_cladding": mc6_mats["mc6_pearl_cladding"],
        "mer_limestone_trim":     mc6_mats["mc6_pearl_trim"],
        "mer_slate_titanium":     mc6_mats["mc6_steel_blue"],
        "mer_gunmetal_mech":      mc6_mats["mc6_gunmetal_mech"],
        "mer_concrete_seawall":   mc6_mats["mc6_concrete_dark"],
        "mer_concrete_plaza":     mc6_mats["mc6_concrete_light"],
        "mer_terrazzo_dark":      mc6_mats["mc6_dark_terrazzo"],
        "mer_champagne_gold":     mc6_mats["mc6_brushed_champagne"],
        "mer_cedar_soffit":       mc6_mats["mc6_brushed_champagne"],
        "mer_glass_curtain":      mc6_mats["mc6_glass_curtain"],
        "mer_glass_atrium":       mc6_mats["mc6_glass_atrium"],
        "mer_glass_clear":        mc6_mats["mc6_glass_clear"],
        "mer_pad_deck":           mc6_mats["mc6_pad_deck"],
        "mer_emi_gold":           mc6_mats["mc6_emi_gold"],
        "mer_emi_cyan":           mc6_mats["mc6_emi_cyan"],
        "mer_emi_beacon":         mc6_mats["mc6_emi_beacon"],
        "mer_foliage_emerald":    mc6_mats["mc6_dark_terrazzo"],  # Zero exterior moss/foliage spam!
        "mer_water_pool":         mc6_mats["mc6_dark_terrazzo"],
    }


# ---------------------------------------------------------------------------
# Fast Selective In-Memory Multi-Slot Cache Builders (100% Intact PBR!)
# ---------------------------------------------------------------------------
def build_mc6_subset(mats: dict[str, bpy.types.Material], ids: list[str]) -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    out: dict[str, bpy.types.Mesh] = {}
    for spec in mc6.MC6_CATALOG:
        mid = spec["id"]
        if mid not in want:
            continue
        b = mc6.MegaBuilderV6(mid)
        spec["builder"](b)
        mesh = b.finish(mats)
        mesh.use_fake_user = True
        out[mid] = mesh
    return out


def build_indc_subset(mats: dict[str, bpy.types.Material], ids: list[str]) -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    out: dict[str, bpy.types.Mesh] = {}
    for spec in indc.INDC_CATALOG:
        mid = spec["id"]
        if mid not in want:
            continue
        b = indc.FoundryBuilder(mid)
        spec["builder"](b)
        mesh = b.finish(mats)
        mesh.use_fake_user = True
        out[mid] = mesh
    return out


def build_st2_subset(mats: dict[str, bpy.types.Material], ids: list[str]) -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    out: dict[str, bpy.types.Mesh] = {}
    for spec in st2.ST2_CATALOG:
        mid = spec["id"]
        if mid not in want:
            continue
        b = st2.TownBuilder(mid)
        spec["builder"](b)
        mesh = b.finish(mats)
        mesh.use_fake_user = True
        out[mid] = mesh
    return out


def build_sh3_subset(mats: dict[str, bpy.types.Material], ids: list[str]) -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    out: dict[str, bpy.types.Mesh] = {}
    for spec in sh3.SHANTY_V3_CATALOG:
        mid = spec["id"]
        if mid not in want:
            continue
        b = sh3.ShantyV3Builder(mid)
        spec["builder"](b)
        mesh = b.finish(mats)
        mesh.use_fake_user = True
        out[mid] = mesh
    return out


def build_orb3_subset(mats: dict[str, bpy.types.Material], ids: list[str]) -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    out: dict[str, bpy.types.Mesh] = {}
    for spec in orb3.ORB3_CATALOG:
        mid = spec["id"]
        if mid not in want:
            continue
        b = orb3.OrbitalBuilder(mid)
        spec["builder"](b)
        mesh = b.finish(mats)
        mesh.use_fake_user = True
        out[mid] = mesh
    return out


def build_rf3_subset(mats: dict[str, bpy.types.Material], ids: list[str]) -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    out: dict[str, bpy.types.Mesh] = {}
    for spec in rf3.RF3_CATALOG:
        mid = spec["id"]
        if mid not in want:
            continue
        b = rf3.RefineryBuilder(mid)
        spec["builder"](b)
        mesh = b.finish(mats)
        mesh.use_fake_user = True
        out[mid] = mesh
    return out


def build_cg1_subset(mats: dict[str, bpy.types.Material], ids: list[str]) -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    out: dict[str, bpy.types.Mesh] = {}
    for spec in cg1.CG1_CATALOG:
        mid = spec["id"]
        if mid not in want:
            continue
        b = cg1.CargoHubBuilder(mid)
        spec["builder"](b)
        mesh = b.finish(mats)
        mesh.use_fake_user = True
        out[mid] = mesh
    return out


def build_macro_subset(ids: list[str], theme: str = "megacity_vesper") -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    mats = mac.build_macro_theme_materials(theme)
    out: dict[str, bpy.types.Mesh] = {}
    for spec in mac.MACRO_CATALOG:
        mid = spec["id"]
        if mid not in want:
            continue
        b = mac.MacroBuilder(mid)
        spec["builder"](b)
        mesh = b.finish(mats)
        mesh.use_fake_user = True
        out[mid] = mesh
    return out


def build_variant_subset(ids: list[str]) -> dict[str, bpy.types.Mesh]:
    want = set(ids)
    out: dict[str, bpy.types.Mesh] = {}
    # Wave 1
    w1_mats: dict[str, dict[str, bpy.types.Material]] = {}
    for spec in mkv.VARIANT_CATALOG:
        vid = spec["id"]
        if vid not in want:
            continue
        cult = spec["culture"]
        if cult not in w1_mats:
            w1_mats[cult] = mkv.build_variant_materials(cult)
        vb = mkv.VariantBuilder(vid)
        spec["builder"](vb)
        mesh = vb.finish(w1_mats[cult])
        mesh.use_fake_user = True
        out[vid] = mesh
    # Wave 2
    w2_mats: dict[str, dict[str, bpy.types.Material]] = {}
    for spec in mkw2.VARIANT_CATALOG_W2:
        vid = spec["id"]
        if vid not in want:
            continue
        cult = spec["culture"]
        if cult not in w2_mats:
            w2_mats[cult] = mkw2.build_variant_materials_w2(cult)
        vb = mkw2.VariantBuilderW2(vid)
        spec["builder"](vb)
        mesh = vb.finish(w2_mats[cult])
        mesh.use_fake_user = True
        out[vid] = mesh
    return out


def stamp_mesh(
    col: bpy.types.Collection,
    mesh: bpy.types.Mesh,
    loc: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float | tuple[float, float, float] = 1.0,
    ground_z: bool = True,
    center_xy: bool = True,
    name: str | None = None,
) -> bpy.types.Object:
    sx, sy, sz = (scale, scale, scale) if isinstance(scale, (int, float)) else scale
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for v in mesh.vertices:
        c = v.co
        if c.x < lo.x: lo.x = c.x
        if c.x > hi.x: hi.x = c.x
        if c.y < lo.y: lo.y = c.y
        if c.y > hi.y: hi.y = c.y
        if c.z < lo.z: lo.z = c.z
        if c.z > hi.z: hi.z = c.z
    cx = 0.5 * (lo.x + hi.x) if center_xy else 0.0
    cy = 0.5 * (lo.y + hi.y) if center_xy else 0.0
    cz = lo.z if ground_z else 0.0

    shift = Matrix.Translation(Vector((-cx, -cy, -cz)))
    smat = Matrix.Diagonal((sx, sy, sz, 1.0))
    rmat = Euler(
        (math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), "XYZ"
    ).to_matrix().to_4x4()
    obj = bpy.data.objects.new(name or mesh.name, mesh)
    obj.matrix_world = Matrix.Translation(Vector(loc)) @ rmat @ smat @ shift
    col.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Real Sculpted Wyvern V4.5 + ALL 5 Deployed Landing Gear GLBs
# ---------------------------------------------------------------------------
class WyvernLoader:
    GEAR_FILES = (
        "part_gear_main_l.glb",
        "part_gear_main_r.glb",
        "part_gear_nose.glb",
        "part_gear_nose_foot.glb",
        "part_gear_nose_brace.glb",
    )

    def __init__(self) -> None:
        self.hull_parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        self.gear_parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        self.shift_grounded = Matrix.Identity(4)
        self.shift_flight = Matrix.Identity(4)
        self._loaded = False

    def _remap_mat(self, mname: str) -> bpy.types.Material:
        ml = mname.lower()
        if "glass" in ml:
            nm = pbr.get_glass_material("Ecu2_WyvernGlass", tint=(0.12, 0.24, 0.36), roughness=0.04, ior=1.52)
        elif "engine" in ml or "glow" in ml:
            nm = pbr.get_emissive_material("Ecu2_WyvernEngine", (0.16, 0.90, 1.00), strength=24.0)
        elif "light_red" in ml:
            nm = pbr.get_emissive_material("Ecu2_WyvernRed", (1.00, 0.16, 0.08), strength=14.0)
        elif "light_green" in ml:
            nm = pbr.get_emissive_material("Ecu2_WyvernGreen", (0.14, 0.96, 0.45), strength=12.0)
        elif "light" in ml or "screen" in ml or "display" in ml:
            nm = pbr.get_emissive_material("Ecu2_WyvernLight", (0.94, 0.96, 1.00), strength=8.0)
        elif "hazard" in ml:
            nm = pbr.get_layered_material("Ecu2_WyvernHazard", "painted_steel", tint=(0.94, 0.62, 0.10), climate="none", wealth=0.88, wear=0.18, metallic_override=0.18)
        elif "accent" in ml:
            nm = pbr.get_layered_material("Ecu2_WyvernAccent", "painted_steel", tint=(0.16, 0.38, 0.62), climate="none", wealth=0.90, wear=0.14, metallic_override=0.45)
        elif "chrome" in ml or "piston" in ml:
            nm = pbr.get_layered_material("Ecu2_WyvernChrome", "brushed_titanium", tint=(0.90, 0.92, 0.96), climate="none", wealth=0.96, wear=0.06, rough_bias=-0.26, metallic_override=0.95)
        elif "hull_primary" in ml or "hull_trim" in ml:
            nm = pbr.get_layered_material("Ecu2_WyvernHullPri", "brushed_titanium", tint=(0.86, 0.90, 0.95), climate="none", wealth=0.92, wear=0.14, rough_bias=-0.08, metallic_override=0.58)
        elif "hull_secondary" in ml or "metal_bare" in ml or "strut" in ml or "gear" in ml:
            nm = pbr.get_layered_material("Ecu2_WyvernHullSec", "brushed_titanium", tint=(0.38, 0.46, 0.56), climate="none", wealth=0.88, wear=0.20, metallic_override=0.84)
        else:
            nm = pbr.get_layered_material("Ecu2_WyvernDarkArmor", "brushed_titanium", tint=(0.14, 0.18, 0.24), climate="none", wealth=0.84, wear=0.24, metallic_override=0.84)
        nm.use_fake_user = True
        return nm

    def _import_glb(self, path: str) -> list[tuple[bpy.types.Mesh, Matrix]]:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        new_objs = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()
        parts = []
        for o in new_objs:
            if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0:
                wm = o.matrix_world.copy()
                m = o.data
                m.use_fake_user = True
                for mi, mat in enumerate(m.materials):
                    m.materials[mi] = self._remap_mat(mat.name if mat else "")
                parts.append((m, wm))
        for o in new_objs:
            bpy.data.objects.remove(o, do_unlink=True)
        return parts

    def load(self) -> bool:
        if self._loaded:
            return len(self.hull_parts) > 0
        self._loaded = True
        ship_dir = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4")
        hull_path = os.path.join(ship_dir, "ship.glb")
        if not os.path.isfile(hull_path):
            return False
        self.hull_parts = self._import_glb(hull_path)
        self.gear_parts = []
        for gf in self.GEAR_FILES:
            gp = os.path.join(ship_dir, gf)
            if os.path.isfile(gp):
                self.gear_parts.extend(self._import_glb(gp))

        def _bounds(plist):
            lo = Vector((1e9, 1e9, 1e9))
            hi = Vector((-1e9, -1e9, -1e9))
            for m, wm in plist:
                for v in m.vertices:
                    wp = wm @ v.co
                    lo.x, hi.x = min(lo.x, wp.x), max(hi.x, wp.x)
                    lo.y, hi.y = min(lo.y, wp.y), max(hi.y, wp.y)
                    lo.z, hi.z = min(lo.z, wp.z), max(hi.z, wp.z)
            return lo, hi

        lo_g, hi_g = _bounds(self.hull_parts + self.gear_parts)
        self.shift_grounded = Matrix.Translation(Vector((-0.5 * (lo_g.x + hi_g.x), -0.5 * (lo_g.y + hi_g.y), -lo_g.z)))
        lo_f, hi_f = _bounds(self.hull_parts)
        self.shift_flight = Matrix.Translation(Vector((-0.5 * (lo_f.x + hi_f.x), -0.5 * (lo_f.y + hi_f.y), -0.5 * (lo_f.z + hi_f.z))))
        return True

    def place(
        self,
        col: bpy.types.Collection,
        loc: tuple[float, float, float],
        yaw_deg: float = 0.0,
        pitch_deg: float = 0.0,
        roll_deg: float = 0.0,
        scale: float = 1.0,
        gear_deployed: bool = True,
        cast_shadow: bool = True,
        label: str = "Wyvern",
    ) -> list[bpy.types.Object]:
        if not self.load():
            return []
        parts = (self.hull_parts + self.gear_parts) if gear_deployed else self.hull_parts
        shift = self.shift_grounded if gear_deployed else self.shift_flight
        base_m = (
            Matrix.Translation(Vector(loc))
            @ Euler((math.radians(pitch_deg), math.radians(roll_deg), math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
            @ Matrix.Scale(scale, 4)
            @ shift
        )
        out = []
        for idx, (mesh, lm) in enumerate(parts):
            o = bpy.data.objects.new(f"{label}_{idx}", mesh)
            o.matrix_world = base_m @ lm
            o.visible_shadow = cast_shadow
            col.objects.link(o)
            out.append(o)
        return out


# ---------------------------------------------------------------------------
# True Multi-Level Urban Street, Stair, Sidewalk, Shopfront & Bridge Builders
# ---------------------------------------------------------------------------
def add_grooved_pbr_deck(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    size: tuple[float, float, float],
    mat: bpy.types.Material,
    seam_mat: bpy.types.Material | None = None,
    tile_m: float = 8.0,
) -> bpy.types.Object:
    sx, sy, sz = size
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    top_edges = [e for e in bm.edges if all(v.co.z > 0.0 for v in e.verts)]
    if top_edges:
        bmesh.ops.bevel(bm, geom=top_edges, offset=min(0.22, sz * 0.22), segments=2, affect="EDGES")

    if seam_mat and tile_m > 0.5:
        nx = max(1, int(sx // tile_m))
        ny = max(1, int(sy // tile_m))
        half_z = sz * 0.5
        seam_w = 0.10
        seam_h = 0.03
        for ix in range(-nx // 2 + 1, nx // 2):
            x = ix * tile_m
            if abs(x) < sx * 0.48:
                ret = bmesh.ops.create_cube(bm, size=1.0)
                bmesh.ops.scale(bm, vec=(seam_w, sy * 0.98, seam_h), verts=ret["verts"])
                bmesh.ops.translate(bm, vec=(x, 0.0, half_z + seam_h * 0.2), verts=ret["verts"])
                for f in set(f for v in ret["verts"] for f in v.link_faces):
                    f.material_index = 1
        for iy in range(-ny // 2 + 1, ny // 2):
            y = iy * tile_m
            if abs(y) < sy * 0.48:
                ret = bmesh.ops.create_cube(bm, size=1.0)
                bmesh.ops.scale(bm, vec=(sx * 0.98, seam_w, seam_h), verts=ret["verts"])
                bmesh.ops.translate(bm, vec=(0.0, y, half_z + seam_h * 0.2), verts=ret["verts"])
                for f in set(f for v in ret["verts"] for f in v.link_faces):
                    f.material_index = 1

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    if seam_mat:
        mesh.materials.append(seam_mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (loc[0], loc[1], loc[2] - sz * 0.5)
    col.objects.link(obj)
    return obj


def add_ceremonial_stair_flight(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    rot_z_deg: float,
    width_x: float,
    run_y: float,
    rise_z: float,
    steps: int,
    step_mat: bpy.types.Material,
    trim_mat: bpy.types.Material,
    glow_mat: bpy.types.Material,
    open_stringer: bool = False,
) -> bpy.types.Object:
    """Real carved architectural stairs with sleek SLOPED stringer cheek walls (never giant solid cubes!)
    and recessed illuminated step nosing."""
    bm = bmesh.new()
    dy = run_y / max(1, steps)
    dz = rise_z / max(1, steps)
    for i in range(steps):
        sh = (i + 1) * dz
        cy = -run_y * 0.5 + (i + 0.5) * dy
        if open_stringer:
            # Sleek open-riser cantilevered tread slab (so alleys & turbolifts stay visible underneath!)
            tread_h = max(0.24, dz * 1.15)
            ret = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(width_x, dy * 1.04, tread_h), verts=ret["verts"])
            bmesh.ops.translate(bm, vec=(0.0, cy, sh - tread_h * 0.5), verts=ret["verts"])
        else:
            ret = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(width_x, dy * 1.02, sh), verts=ret["verts"])
            bmesh.ops.translate(bm, vec=(0.0, cy, sh * 0.5), verts=ret["verts"])
        for f in set(f for v in ret["verts"] for f in v.link_faces):
            f.material_index = 0
        rg = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(width_x * 0.94, 0.05, 0.035), verts=rg["verts"])
        bmesh.ops.translate(bm, vec=(0.0, cy - dy * 0.50, sh - 0.035), verts=rg["verts"])
        for f in set(f for v in rg["verts"] for f in v.link_faces):
            f.material_index = 2

    # True SLOPED angled stringer / balustrade rails following the exact incline (only 1.05 m above treads!)
    slope_len = math.hypot(run_y, rise_z)
    slope_pitch = math.atan2(rise_z, run_y)
    rail_w = 0.28 if open_stringer else 0.42
    rail_h = 1.05
    for side in (-1.0, 1.0):
        sx = side * (width_x * 0.5 + rail_w * 0.5)
        rc = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(rail_w, slope_len + 0.3, rail_h), verts=rc["verts"])
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Euler((slope_pitch, 0.0, 0.0), "XYZ").to_matrix(), verts=rc["verts"])
        bmesh.ops.translate(bm, vec=(sx, 0.0, rise_z * 0.5 + rail_h * 0.35), verts=rc["verts"])
        for f in set(f for v in rc["verts"] for f in v.link_faces):
            f.material_index = 1

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(step_mat)
    mesh.materials.append(trim_mat)
    mesh.materials.append(glow_mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    col.objects.link(obj)
    return obj


def add_urban_boulevard_street(
    col: bpy.types.Collection,
    name: str,
    y_start: float,
    y_end: float,
    z_road: float,
    road_width: float,
    sidewalk_width: float,
    asphalt_mat: bpy.types.Material,
    sidewalk_mat: bpy.types.Material,
    curb_mat: bpy.types.Material,
    line_white_mat: bpy.types.Material,
    line_amber_mat: bpy.types.Material,
    crosswalk_ys: list[float],
    alley_gaps_left: list[tuple[float, float]] = (),
    alley_gaps_right: list[tuple[float, float]] = (),
) -> bpy.types.Object:
    """Real multi-lane paved city boulevard with raised curbed sidewalks, painted crosswalks,
    dashed lane markings, double-amber center divider, and branching side-alley curb cutouts!"""
    bm = bmesh.new()
    length = y_end - y_start
    cy = 0.5 * (y_start + y_end)
    half_r = road_width * 0.5

    def _box(loc, size, mat_idx):
        ret = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=ret["verts"])
        bmesh.ops.translate(bm, vec=loc, verts=ret["verts"])
        for f in set(f for v in ret["verts"] for f in v.link_faces):
            f.material_index = mat_idx

    # 1. Continuous paved asphalt roadbed
    _box((0.0, cy, z_road - 1.5), (road_width + sidewalk_width * 2.0 + 18.0, length, 3.0), 0)

    # 2. Raised curbed concrete sidewalks on BOTH sides (skipping side-alley turnoffs cleanly!)
    def _build_sidewalk(side: float, gaps: list[tuple[float, float]]):
        sx = side * (half_r + sidewalk_width * 0.5)
        cx_curb = side * (half_r + 0.16)
        spans = [(y_start, y_end)]
        for g0, g1 in sorted(gaps):
            nxt = []
            for a, b in spans:
                if g1 <= a or g0 >= b:
                    nxt.append((a, b))
                else:
                    if a < g0: nxt.append((a, g0))
                    if b > g1: nxt.append((g1, b))
            spans = nxt
        for a, b in spans:
            slen = b - a
            scy = 0.5 * (a + b)
            _box((sx, scy, z_road + 0.13), (sidewalk_width, slen, 0.26), 1)
            _box((cx_curb, scy, z_road + 0.14), (0.34, slen, 0.28), 2)

    _build_sidewalk(-1.0, list(alley_gaps_left))
    _build_sidewalk(1.0, list(alley_gaps_right))

    # 3. Flush painted double-amber center divider + dashed white lane lines (0.004 m flush, ZERO floating planks!)
    for dx in (-0.18, 0.18):
        _box((dx, cy, z_road + 0.003), (0.12, length * 0.96, 0.005), 4)
    y_cur = y_start + 3.0
    while y_cur < y_end - 3.0:
        in_cw = any(abs(y_cur - cwy) < 3.6 for cwy in crosswalk_ys)
        if not in_cw:
            for lx in (-half_r * 0.5, half_r * 0.5):
                _box((lx, y_cur, z_road + 0.003), (0.14, 3.2, 0.005), 3)
        y_cur += 7.5

    # 4. Flush painted zebra crosswalk stripes + stop bars
    for cwy in crosswalk_ys:
        n_stripes = max(5, int(road_width // 1.45))
        for si in range(n_stripes):
            sx_s = -half_r + 0.95 + si * ((road_width - 1.9) / max(1, n_stripes - 1))
            _box((sx_s, cwy, z_road + 0.004), (0.58, 3.6, 0.006), 3)
        _box((-half_r * 0.5, cwy - 3.0, z_road + 0.004), (half_r - 0.6, 0.36, 0.006), 3)
        _box((half_r * 0.5, cwy + 3.0, z_road + 0.004), (half_r - 0.6, 0.36, 0.006), 3)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in (asphalt_mat, sidewalk_mat, curb_mat, line_white_mat, line_amber_mat):
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def make_shop_window_material(
    name: str,
    glass_tint: tuple[float, float, float],
    interior_glow: tuple[float, float, float],
    strength: float = 1.65,
) -> bpy.types.Material:
    """Realistic glossy retail/tavern storefront glazing with interior shelf/depth breakup
    (ZERO blown-out solid white glowing boxes!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*glass_tint, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.25
    bsdf.inputs["Roughness"].default_value = 0.08
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.85
        bsdf.inputs["Coat Roughness"].default_value = 0.04

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    # Procedural warm interior shelves, posters & lit display bays behind dark smoked glass!
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 1.6
    brick.inputs["Mortar Size"].default_value = 0.08
    brick.inputs["Color1"].default_value = (*interior_glow, 1.0)
    brick.inputs["Color2"].default_value = (interior_glow[0] * 0.30, interior_glow[1] * 0.28, interior_glow[2] * 0.25, 1.0)
    brick.inputs["Mortar"].default_value = (0.04, 0.05, 0.06, 1.0)
    nt.links.new(geom.outputs["Position"], brick.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.65
    noise.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.72
    nt.links.new(brick.outputs["Color"], mix.inputs["A"])
    nt.links.new(noise.outputs["Color"], mix.inputs["B"])

    if "Emission Color" in bsdf.inputs:
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def add_lit_shopfront_row(
    col: bpy.types.Collection,
    name: str,
    x_front: float,
    y_positions: list[float],
    z_base: float,
    facing_dir: float,  # +1 faces +X (left side of street), -1 faces -X (right side)
    frame_mat: bpy.types.Material,
    glass_warm_mat: bpy.types.Material,
    glass_cyan_mat: bpy.types.Material,
    awning_mat: bpy.types.Material,
    trim_mat: bpy.types.Material,
    shop_width_y: float = 5.6,
    shop_height_z: float = 4.2,
    fascia_glow_mat: bpy.types.Material | None = None,
) -> bpy.types.Object:
    """Densely packed ground-floor urban shopfronts with recessed glazed display windows,
    realistic interior retail breakup, structural mullions, and cantilevered canopies!"""
    bm = bmesh.new()

    def _box(loc, size, mat_idx):
        ret = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=ret["verts"])
        bmesh.ops.translate(bm, vec=loc, verts=ret["verts"])
        for f in set(f for v in ret["verts"] for f in v.link_faces):
            f.material_index = mat_idx

    for idx, yp in enumerate(y_positions):
        _box((x_front - facing_dir * 0.5, yp - shop_width_y * 0.46, z_base + shop_height_z * 0.5), (1.1, 0.45, shop_height_z), 0)
        _box((x_front - facing_dir * 0.5, yp + shop_width_y * 0.46, z_base + shop_height_z * 0.5), (1.1, 0.45, shop_height_z), 0)
        _box((x_front - facing_dir * 0.35, yp, z_base + shop_height_z - 0.35), (1.2, shop_width_y, 0.72), 0)
        win_m = 1 if (idx % 3 != 1) else 2
        _box((x_front - facing_dir * 0.72, yp, z_base + shop_height_z * 0.44), (0.14, shop_width_y * 0.84, shop_height_z * 0.70), win_m)
        # Rich horizontal + vertical window mullions & protective kickplate
        _box((x_front - facing_dir * 0.56, yp - shop_width_y * 0.16, z_base + shop_height_z * 0.44), (0.16, 0.12, shop_height_z * 0.72), 4)
        _box((x_front - facing_dir * 0.56, yp + shop_width_y * 0.16, z_base + shop_height_z * 0.44), (0.16, 0.12, shop_height_z * 0.72), 4)
        _box((x_front - facing_dir * 0.56, yp, z_base + shop_height_z * 0.62), (0.14, shop_width_y * 0.84, 0.10), 4)
        _box((x_front - facing_dir * 0.52, yp, z_base + 0.32), (0.35, shop_width_y * 0.88, 0.64), 4)
        # Cantilevered shop awning projecting over sidewalk
        _box((x_front + facing_dir * 0.75, yp, z_base + shop_height_z - 0.65), (1.75, shop_width_y * 0.94, 0.18), 3)
        # Subtle luminous shop fascia sign bar
        _box((x_front + facing_dir * 0.28, yp, z_base + shop_height_z - 0.28), (0.10, shop_width_y * 0.72, 0.16), 5 if fascia_glow_mat else win_m)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in (frame_mat, glass_warm_mat, glass_cyan_mat, awning_mat, trim_mat):
        mesh.materials.append(m)
    if fascia_glow_mat is not None:
        mesh.materials.append(fascia_glow_mat)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def add_enclosed_glass_turbolift_shaft(
    col: bpy.types.Collection,
    name: str,
    xy: tuple[float, float],
    z_bottom: float,
    z_top: float,
    frame_mat: bpy.types.Material,
    glass_mat: bpy.types.Material,
    rail_glow_mat: bpy.types.Material,
    cab_mesh: bpy.types.Mesh | None,
    cab_zs: list[float],
    rot_z_deg: float = 0.0,
) -> bpy.types.Object:
    """Continuous vertical steel-framed glass express turbolift shaft with glowing guide rails
    and real multi-slot `mkl_glass_elevator_car_4m` cabins (ZERO floating detached cubes!)."""
    bm = bmesh.new()
    h = z_top - z_bottom
    cz = 0.5 * (z_bottom + z_top)
    w = 4.4

    def _box(loc, size, mat_idx):
        ret = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=ret["verts"])
        bmesh.ops.translate(bm, vec=loc, verts=ret["verts"])
        for f in set(f for v in ret["verts"] for f in v.link_faces):
            f.material_index = mat_idx

    # 4 continuous vertical structural corner columns
    for sx in (-w * 0.5, w * 0.5):
        for sy in (-w * 0.5, w * 0.5):
            _box((sx, sy, cz), (0.36, 0.36, h), 0)
    # Horizontal structural floor collar rings every 6.0 m
    z_r = z_bottom
    while z_r <= z_top + 0.1:
        _box((0.0, -w * 0.5, z_r), (w + 0.3, 0.32, 0.34), 0)
        _box((0.0, w * 0.5, z_r), (w + 0.3, 0.32, 0.34), 0)
        _box((-w * 0.5, 0.0, z_r), (0.32, w + 0.3, 0.34), 0)
        _box((w * 0.5, 0.0, z_r), (0.32, w + 0.3, 0.34), 0)
        z_r += 6.0
    # 2 continuous vertical luminous cyan magnetic guide-rails
    _box((-w * 0.44, 0.0, cz), (0.14, 0.18, h), 2)
    _box((w * 0.44, 0.0, cz), (0.14, 0.18, h), 2)
    # Continuous clear glazed shaft enclosure panels on all 4 sides
    _box((0.0, -w * 0.48, cz), (w * 0.88, 0.06, h), 1)
    _box((0.0, w * 0.48, cz), (w * 0.88, 0.06, h), 1)
    _box((-w * 0.48, 0.0, cz), (0.06, w * 0.88, h), 1)
    _box((w * 0.48, 0.0, cz), (0.06, w * 0.88, h), 1)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(frame_mat)
    mesh.materials.append(glass_mat)
    mesh.materials.append(rail_glow_mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (xy[0], xy[1], 0.0)
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    col.objects.link(obj)

    if cab_mesh is not None:
        for ci, cz_cab in enumerate(cab_zs):
            stamp_mesh(col, cab_mesh, loc=(xy[0], xy[1], cz_cab), rot_deg=(0, 0, rot_z_deg), scale=1.05, ground_z=True, name=f"{name}_Cab_{ci}")
    return obj


def add_anchored_skybridge(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    rot_z_deg: float,
    span_x: float,
    width_y: float,
    height_z: float,
    frame_mat: bpy.types.Material,
    glass_mat: bpy.types.Material,
    glow_mat: bpy.types.Material,
    is_highway_viaduct: bool = False,
) -> bpy.types.Object:
    """Architectural skybridge or multi-lane highway viaduct anchored cleanly at both ends."""
    bm = bmesh.new()

    def _box(l, s, mi):
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=s, verts=r["verts"])
        bmesh.ops.translate(bm, vec=l, verts=r["verts"])
        for f in set(f for v in r["verts"] for f in v.link_faces):
            f.material_index = mi

    if is_highway_viaduct:
        # Heavy double-box structural girder deck + parapet guardrails + illuminated traffic cove
        _box((0, 0, -height_z * 0.25), (span_x, width_y, height_z * 0.50), 0)
        _box((0, -width_y * 0.48, height_z * 0.14), (span_x, 0.55, height_z * 0.34), 0)
        _box((0, width_y * 0.48, height_z * 0.14), (span_x, 0.55, height_z * 0.34), 0)
        _box((0, -width_y * 0.49, height_z * 0.22), (span_x * 0.99, 0.14, 0.28), 2)
        _box((0, width_y * 0.49, height_z * 0.22), (span_x * 0.99, 0.14, 0.28), 2)
        _box((0, 0, -height_z * 0.52), (span_x * 0.98, width_y * 0.22, 0.35), 2)
    else:
        _box((0, 0, -height_z * 0.32), (span_x, width_y, height_z * 0.34), 0)
        _box((0, 0, height_z * 0.39), (span_x, width_y * 1.04, height_z * 0.22), 0)
        _box((0, 0, height_z * 0.05), (span_x * 0.99, width_y * 0.88, height_z * 0.48), 1)
        n_ribs = max(4, int(span_x // 12.0))
        for i in range(-n_ribs // 2, n_ribs // 2 + 1):
            _box((i * (span_x / max(1, n_ribs)), 0, 0), (0.65, width_y * 1.08, height_z * 1.02), 0)
        _box((0, -width_y * 0.44, -height_z * 0.50), (span_x * 0.98, 0.35, 0.28), 2)
        _box((0, width_y * 0.44, -height_z * 0.50), (span_x * 0.98, 0.35, 0.28), 2)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(frame_mat)
    mesh.materials.append(glass_mat)
    mesh.materials.append(glow_mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    col.objects.link(obj)
    return obj


def make_signage_material(
    name: str,
    crop_key: str,
    emissive_strength: float = 5.5,
    tint: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.20
    bsdf.inputs["Metallic"].default_value = 0.12

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(SIGNAGE_ATLAS_PATH, check_existing=True)

    uv = nt.nodes.new("ShaderNodeTexCoord")
    u0, v0, u1, v1 = SIGNAGE_UV_CROPS[crop_key]
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Location"].default_value = (u0, v0, 0.0)
    mapping.inputs["Scale"].default_value = (u1 - u0, v1 - v0, 1.0)
    nt.links.new(uv.outputs["UV"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    mix.inputs["B"].default_value = (tint[0], tint[1], tint[2], 1.0)
    nt.links.new(tex.outputs["Color"], mix.inputs["A"])

    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emissive_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def add_framed_billboard(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    rot_deg: tuple[float, float, float],
    width: float,
    height: float,
    crop_key: str,
    frame_mat: bpy.types.Material,
    emissive_strength: float = 5.5,
    tint: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> bpy.types.Object:
    sign_mat = make_signage_material(f"Sign_{name}_{crop_key}", crop_key, emissive_strength=emissive_strength, tint=tint)
    bm = bmesh.new()
    ret_box = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(width + 0.36, 0.34, height + 0.32), verts=ret_box["verts"])
    for f in set(f for v in ret_box["verts"] for f in v.link_faces):
        f.material_index = 0

    uv_layer = bm.loops.layers.uv.verify()
    hw, hh = width * 0.5, height * 0.5
    y_face = -0.19
    v0 = bm.verts.new((-hw, y_face, -hh))
    v1 = bm.verts.new((hw, y_face, -hh))
    v2 = bm.verts.new((hw, y_face, hh))
    v3 = bm.verts.new((-hw, y_face, hh))
    face = bm.faces.new((v0, v1, v2, v3))
    face.material_index = 1
    for loop, uvc in zip(face.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uvc

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(frame_mat)
    mesh.materials.append(sign_mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    col.objects.link(obj)
    return obj


def add_coruscant_hover_vehicle(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    yaw_deg: float,
    body_mat: bpy.types.Material,
    chassis_mat: bpy.types.Material,
    glass_mat: bpy.types.Material,
    headlight_mat: bpy.types.Material,
    taillight_mat: bpy.types.Material,
    repulsor_mat: bpy.types.Material,
    is_taxi: bool = False,
    scale: float = 1.0,
) -> bpy.types.Object:
    """Sculpted futuristic Coruscant ground hover-cab / civilian repulsor airspeeder
    (beveled wedge nose, curved canopy cabin, twin flank repulsor nacelles, rear diffuser,
    wraparound LED headlights/taillights, and glowing underside repulsor hover pads!)."""
    bm = bmesh.new()

    # Clean sub-bmesh helper so every chamfered sub-component gets exact material_index & rotation!
    def _part(pos, size, mat_idx, rot_deg=(0.0, 0.0, 0.0), bevel_amt=0.0, taper_front=1.0):
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=1.0)
        bmesh.ops.scale(sub, vec=size, verts=sub.verts)
        if taper_front != 1.0:
            for v in sub.verts:
                if v.co.y > 0.0:
                    v.co.x *= taper_front
                    v.co.z *= (0.65 + 0.35 * taper_front)
        if bevel_amt > 0.0:
            bmesh.ops.bevel(sub, geom=list(sub.edges), offset=bevel_amt, segments=2, affect="EDGES")
        rmat = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), "XYZ").to_matrix()
        bmesh.ops.rotate(sub, cent=(0.0, 0.0, 0.0), matrix=rmat, verts=sub.verts)
        bmesh.ops.translate(sub, vec=pos, verts=sub.verts)
        vmap = {}
        for v in sub.verts:
            vmap[v.index] = bm.verts.new(v.co)
        for f in sub.faces:
            try:
                nf = bm.faces.new([vmap[v.index] for v in f.verts])
                nf.material_index = mat_idx
                nf.smooth = (mat_idx in (0, 2))
            except ValueError:
                pass
        sub.free()

    # Forward axis = +Y!
    # 1. Lower dark armored repulsor chassis pan + front splitter & rear diffuser
    _part((0.0, 0.0, 0.24), (1.72, 4.35, 0.28), 1, bevel_amt=0.05, taper_front=0.82)
    _part((0.0, 2.18, 0.20), (1.36, 0.36, 0.14), 1, rot_deg=(6.0, 0.0, 0.0), bevel_amt=0.03)
    _part((0.0, -2.14, 0.26), (1.62, 0.34, 0.26), 1, bevel_amt=0.04)

    # 2. Sleek tapered sculpted main body shell (swept nose + muscular rear haunches)
    _part((0.0, 0.15, 0.56), (1.84, 4.25, 0.44), 0, bevel_amt=0.08, taper_front=0.76)
    _part((0.0, 1.48, 0.58), (1.42, 1.55, 0.34), 0, rot_deg=(-7.0, 0.0, 0.0), bevel_amt=0.07, taper_front=0.72)
    _part((0.0, -1.42, 0.66), (1.88, 1.45, 0.42), 0, rot_deg=(4.0, 0.0, 0.0), bevel_amt=0.08)

    # 3. Twin aerodynamic outrigger flank repulsor nacelles (signature Star Wars Coruscant speeder silhouette!)
    for sx in (-1.0, 1.0):
        _part((sx * 0.96, -0.10, 0.44), (0.38, 3.25, 0.36), 0, bevel_amt=0.06, taper_front=0.68)
        _part((sx * 0.96, 1.52, 0.42), (0.28, 0.22, 0.24), 1, bevel_amt=0.02)  # front intake scoop
        _part((sx * 0.96, -1.72, 0.44), (0.30, 0.24, 0.26), 1, bevel_amt=0.02)  # rear thruster shroud
        _part((sx * 0.96, -1.85, 0.44), (0.20, 0.08, 0.16), 5)  # glowing cyan thruster core
        # Sleek angled rear stabilizer fin on each nacelle
        _part((sx * 0.98, -1.68, 0.76), (0.10, 0.92, 0.34), 0, rot_deg=(12.0, sx * -14.0, 0.0), bevel_amt=0.02)
        # Underside glowing repulsor-lift hover emitters!
        _part((sx * 0.72, 1.15, 0.09), (0.42, 0.62, 0.06), 5)
        _part((sx * 0.72, -1.15, 0.09), (0.48, 0.72, 0.06), 5)

    # 4. Teardrop glossy tinted cockpit canopy + roof arch + dark A-pillars
    _part((0.0, -0.10, 0.98), (1.42, 2.25, 0.46), 2, bevel_amt=0.10, taper_front=0.78)
    _part((0.0, -0.35, 1.22), (1.12, 1.28, 0.10), 0, bevel_amt=0.03)
    if is_taxi:
        # Illuminated rooftop Coruscant hover-cab beacon pod!
        _part((0.0, -0.25, 1.32), (0.62, 0.24, 0.14), 1, bevel_amt=0.02)
        _part((0.0, -0.25, 1.33), (0.52, 0.18, 0.10), 3)

    # 5. Crisp dual forward LED headlights + wraparound crimson rear taillight bar!
    for sx in (-1.0, 1.0):
        _part((sx * 0.58, 2.24, 0.48), (0.36, 0.09, 0.11), 3)
        _part((sx * 0.94, 1.58, 0.48), (0.14, 0.08, 0.07), 3)
    _part((0.0, -2.18, 0.62), (1.68, 0.08, 0.12), 4)
    for sx in (-1.0, 1.0):
        _part((sx * 0.88, -2.14, 0.56), (0.28, 0.10, 0.14), 4)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in (body_mat, chassis_mat, glass_mat, headlight_mat, taillight_mat, repulsor_mat):
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    obj.scale = (scale, scale, scale)
    col.objects.link(obj)
    return obj


def add_civic_sidewalk_life(
    col: bpy.types.Collection,
    name: str,
    bench_locs: list[tuple[float, float, float, float]],
    cafe_locs: list[tuple[float, float, float]],
    stone_mat: bpy.types.Material,
    metal_mat: bpy.types.Material,
    wood_mat: bpy.types.Material,
    warm_glow_mat: bpy.types.Material,
    cyan_glow_mat: bpy.types.Material,
) -> bpy.types.Object:
    """Sculpted beveled civic street benches w/ recessed LED under-glow + outdoor lit café
    bistro tables, stools, and warm glowing tabletop holo-lanterns (ZERO greenery spam!)."""
    bm = bmesh.new()

    def _box(pos, size, mat_idx, rot_z_deg=0.0):
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=r["verts"])
        if rot_z_deg != 0.0:
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Euler((0, 0, math.radians(rot_z_deg)), "XYZ").to_matrix(), verts=r["verts"])
        bmesh.ops.translate(bm, vec=pos, verts=r["verts"])
        for f in set(f for v in r["verts"] for f in v.link_faces):
            f.material_index = mat_idx

    def _cyl(pos, radius, depth, mat_idx, segs=14):
        r = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
        bmesh.ops.translate(bm, vec=pos, verts=r["verts"])
        for f in set(f for v in r["verts"] for f in v.link_faces):
            f.material_index = mat_idx

    # Sculpted modern architectural street benches (2.4 m long, cantilevered seat + backrest + under-seat glow)
    for bx, by, bz, yaw in bench_locs:
        rad = math.radians(yaw)
        ca, sa = math.cos(rad), math.sin(rad)

        def _off(lx, ly, lz):
            return (bx + lx * ca - ly * sa, by + lx * sa + ly * ca, bz + lz)

        _box(_off(0.0, 0.0, 0.24), (0.58, 2.20, 0.36), 0, yaw)  # beveled stone monolith base
        _box(_off(0.02, 0.0, 0.48), (0.68, 2.42, 0.10), 2, yaw)  # warm satin composite seat slat
        _box(_off(-0.28, 0.0, 0.78), (0.10, 2.38, 0.44), 1, yaw)  # brushed titanium backrest
        _box(_off(0.28, 0.0, 0.40), (0.04, 2.10, 0.04), 3, yaw)  # warm recessed under-seat LED strip
        for sy in (-1.14, 1.14):
            _box(_off(0.02, sy, 0.58), (0.64, 0.08, 0.24), 1, yaw)  # metal armrest

    # Outdoor lit sidewalk café bistro tables + pair of brushed-metal stools + glowing tabletop holo-lanterns!
    for idx, (cx, cy, cz) in enumerate(cafe_locs):
        _cyl((cx, cy, cz + 0.04), 0.34, 0.08, 1, segs=16)  # weighted floor base
        _cyl((cx, cy, cz + 0.42), 0.06, 0.76, 1, segs=12)  # pedestal stem
        _cyl((cx, cy, cz + 0.80), 0.56, 0.06, 2, segs=18)  # round café tabletop
        _cyl((cx, cy, cz + 0.82), 0.58, 0.03, 1, segs=18)  # metallic rim trim
        # Glowing tabletop bistro lantern + small holo menu projector!
        _cyl((cx, cy, cz + 0.96), 0.09, 0.22, 3 if idx % 2 == 0 else 4, segs=12)
        _cyl((cx, cy, cz + 1.09), 0.12, 0.04, 1, segs=12)
        # 2 café stools flanking the table
        for dy in (-0.78, 0.78):
            _cyl((cx, cy + dy, cz + 0.03), 0.20, 0.06, 1, segs=12)
            _cyl((cx, cy + dy, cz + 0.26), 0.04, 0.46, 1, segs=10)
            _cyl((cx, cy + dy, cz + 0.50), 0.22, 0.07, 0, segs=14)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in (stone_mat, metal_mat, wood_mat, warm_glow_mat, cyan_glow_mat):
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def make_canyon_window_band_material(
    name: str,
    glass_tint: tuple[float, float, float] = (0.04, 0.06, 0.09),
    warm_col: tuple[float, float, float] = (1.00, 0.78, 0.42),
    cool_col: tuple[float, float, float] = (0.44, 0.84, 1.00),
    strength: float = 3.2,
    floor_scale: float = 0.45,
) -> bpy.types.Material:
    """Photorealistic multi-storey skyscraper office/residential curtain-glass window band
    with dark structural mullions, varied room occupancy, and warm/cool interior lighting
    (ZERO solid neon slabs!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*glass_tint, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.35
    bsdf.inputs["Roughness"].default_value = 0.08
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.90
        bsdf.inputs["Coat Roughness"].default_value = 0.04

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    # Swizzle world (Y, Z) -> (U, V) so X-facing canyon walls get TRUE horizontal multi-storey floor bands
    # and distinct rectangular office windows (ZERO vertical barcode stripes!)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["Y"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

    # Crisp horizontal skyscraper office window grid (wide dark mullions + randomized warm/cool rooms!)
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = floor_scale
    brick.inputs["Brick Width"].default_value = 1.65
    brick.inputs["Row Height"].default_value = 0.72
    brick.inputs["Mortar Size"].default_value = 0.14
    brick.inputs["Mortar Smooth"].default_value = 0.0
    brick.inputs["Color1"].default_value = (*warm_col, 1.0)
    brick.inputs["Color2"].default_value = (cool_col[0] * 0.45, cool_col[1] * 0.50, cool_col[2] * 0.60, 1.0)
    brick.inputs["Mortar"].default_value = (0.01, 0.012, 0.018, 1.0)
    nt.links.new(comb.outputs["Vector"], brick.inputs["Vector"])

    # Room occupancy mask so ~60% of windows are dark reflective glass, ~25% softly lit, ~15% warm glowing!
    occ_n = nt.nodes.new("ShaderNodeTexNoise")
    occ_n.inputs["Scale"].default_value = floor_scale * 0.85
    occ_n.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], occ_n.inputs["Vector"])

    occ_mr = nt.nodes.new("ShaderNodeMapRange")
    occ_mr.inputs["From Min"].default_value = 0.44
    occ_mr.inputs["From Max"].default_value = 0.78
    occ_mr.inputs["To Min"].default_value = 0.02
    occ_mr.inputs["To Max"].default_value = 1.0
    nt.links.new(occ_n.outputs["Fac"], occ_mr.inputs["Value"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    nt.links.new(brick.outputs["Color"], mix.inputs["A"])
    nt.links.new(occ_mr.outputs["Result"], mix.inputs["B"])

    if "Emission Color" in bsdf.inputs:
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = strength * 0.65
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def add_stratified_canyon_wall_architecture(
    col: bpy.types.Collection,
    name: str,
    side: float,  # -1.0 = Left wall (faces +X), +1.0 = Right wall (faces -X)
    y_start: float,
    y_end: float,
    armor_mat: bpy.types.Material,
    steel_mat: bpy.types.Material,
    rib_mat: bpy.types.Material,
    rust_mat: bpy.types.Material,
    win_civic_mat: bpy.types.Material,
    win_ind_mat: bpy.types.Material,
    emi_amber: bpy.types.Material,
    emi_cyan: bpy.types.Material,
    emi_gold: bpy.types.Material,
    pearl_mat: bpy.types.Material,
    glass_mat: bpy.types.Material,
) -> bpy.types.Object:
    """Clads EVERY visible face of the 320m left/right canyon walls in rich multi-tier Coruscant
    architectural relief (ZERO bare smooth slabs!):
      - Recessed vertical structural buttress ribs & stepped armor pilasters every 18 m
      - Horizontal cantilevered maintenance catwalk ledges every 35 m (Z = 35..245 m) w/ knee brackets & rails
      - Glowing horizontal residential/office window bands recessed into shadowed structural bays
      - Cantilevered horizontal & vertical cylindrical pipe/vent manifolds + louvered intake hoods
      - Deeply recessed steel-framed blast bays & service hangar alcoves w/ glowing guidance coves
      - Stepped architectural cornice fascia, under-deck girder brackets & glass sky-balustrades on S3 rim!
    """
    bm = bmesh.new()
    inward = -side  # points INTO the canyon (+1 for Left wall, -1 for Right wall)

    def _box(pos, size, mat_idx):
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=r["verts"])
        bmesh.ops.translate(bm, vec=pos, verts=r["verts"])
        for f in set(f for v in r["verts"] for f in v.link_faces):
            f.material_index = mat_idx

    def _cyl_y(pos, radius, length, mat_idx, segs=10):
        r = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=length)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Euler((math.radians(90.0), 0.0, 0.0), "XYZ").to_matrix(), verts=r["verts"])
        bmesh.ops.translate(bm, vec=pos, verts=r["verts"])
        for f in set(f for v in r["verts"] for f in v.link_faces):
            f.material_index = mat_idx

    def _cyl_z(pos, radius, height, mat_idx, segs=10):
        r = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=height)
        bmesh.ops.translate(bm, vec=pos, verts=r["verts"])
        for f in set(f for v in r["verts"] for f in v.link_faces):
            f.material_index = mat_idx

    length = y_end - y_start
    cy = 0.5 * (y_start + y_end)

    # Exact canyon wall X profiles:
    # Lower S0/S1 step ledge face sits at X = side * 74.0 (Z = 0..96 m)
    # Main MegaCliffWall face sits at X = side * 114.0 (Z = 96..274 m, spanning both S1->S2 and S2->S3!)
    # S2 Civic Ledge rim sits at X = side * 79.0 (Z = 146..158 m)
    # S3 Luxury Rim Ledge edge sits at X = side * 92.0 (Z = 264..278 m)
    x_lower = side * 74.0
    x_upper = side * 114.0
    x_rim = side * 92.0

    # 1. VERTICAL STRUCTURAL BUTTRESS RIBS & STEPPED ARMOR PILASTERS every 18 m (eliminates all flat wall spans!)
    y_rib = y_start + 8.0
    rib_idx = 0
    while y_rib < y_end - 4.0:
        # Upper + mid canyon wall massive vertical megastructure buttress pier (Z = 96..274 m, projects 5.2 m inward!)
        _box((x_upper + inward * 2.4, y_rib, 185.0), (5.4, 3.6, 178.0), 2)
        _box((x_upper + inward * 4.8, y_rib, 185.0), (1.6, 1.9, 176.0), 1)
        # Stepped diagonal haunch corbel supporting the S3 rim deck overhead (Z = 250..268 m)
        _box((x_upper + inward * 10.5, y_rib, 261.0), (22.0, 2.4, 7.5), 1)
        _box((x_upper + inward * 14.5, y_rib, 265.0), (14.0, 1.6, 4.2), 2)
        # Stepped haunch corbel supporting the S2 civic ledge (Z = 136..148 m)
        _box((x_upper + inward * 16.0, y_rib, 143.0), (34.0, 2.4, 6.4), 2)

        # Lower canyon wall heavy industrial buttress rib (Z = 0..96 m, projects 3.8 m inward!)
        _box((x_lower + inward * 1.8, y_rib, 48.0), (4.2, 3.4, 96.0), 0 if rib_idx % 2 == 0 else 3)
        _box((x_lower + inward * 3.6, y_rib, 48.0), (1.2, 1.4, 94.0), 2)

        # Vertical pressurized conduit riser pipes flanking alternate buttress piers (Z = 8..264 m!)
        if rib_idx % 2 == 0:
            for dy_p in (-2.6, 2.6):
                _cyl_z((x_upper + inward * 2.2, y_rib + dy_p, 185.0), 0.72, 172.0, 2, segs=10)
                _cyl_z((x_lower + inward * 2.2, y_rib + dy_p, 48.0), 0.85, 92.0, 3, segs=10)

        # Horizontal recessed armor panel dividers between piers so wall bays read as modular megastructure plates
        if rib_idx % 2 == 1:
            for z_pan in (116.0, 134.0, 170.0, 206.0, 242.0):
                _box((x_upper + inward * 1.4, y_rib + 9.0, z_pan), (2.4, 14.2, 1.6), 0)

        y_rib += 18.0
        rib_idx += 1

    # 2. HORIZONTAL MAINTENANCE CATWALK LEDGES every 35 m (Z = 35, 70, 105, 140, 175, 210, 245 m)!
    for z_cat in (35.0, 70.0, 105.0, 140.0, 175.0, 210.0, 245.0):
        wx = x_lower if z_cat < 96.0 else x_upper
        cat_depth = 4.6 if z_cat < 96.0 else 5.8
        # Continuous cantilevered steel catwalk deck + front safety parapet + luminous deck edge strip!
        _box((wx + inward * (cat_depth * 0.5), cy, z_cat), (cat_depth, length, 1.15), 2)
        _box((wx + inward * (cat_depth - 0.18), cy, z_cat + 1.35), (0.32, length, 1.55), 1)
        glow_idx = 6 if z_cat < 115.0 else (7 if side < 0 else 8)
        _box((wx + inward * (cat_depth + 0.08), cy, z_cat + 0.25), (0.24, length * 0.96, 0.34), glow_idx)
        # Angled structural support brackets spaced every 12 m under each catwalk
        y_bk = y_start + 6.0
        while y_bk < y_end - 4.0:
            _box((wx + inward * (cat_depth * 0.45), y_bk, z_cat - 2.2), (cat_depth * 0.85, 0.75, 3.4), 0)
            y_bk += 12.0

    # 3. RECESSED GLOWING HORIZONTAL RESIDENTIAL / OFFICE WINDOW BANDS across upper & mid canyon walls!
    # Rich multi-storey curtain-glass bays tucked cleanly between the vertical buttress piers (ZERO bare slabs!)
    for z_win, h_win, m_idx in [
        (164.0, 7.2, 4),
        (184.5, 8.6, 4),
        (201.0, 7.8, 4),
        (221.5, 9.2, 4),
        (236.5, 7.6, 4),
        (254.0, 7.0, 4),
        # Industrial control-gallery window slits on Stratum 1 walls (both X=114 above ledge & X=74 below!)
        (114.0, 6.2, 5),
        (130.0, 5.8, 5),
        (52.0, 4.8, 5),
        (84.0, 4.8, 5),
    ]:
        wx = x_lower if z_win < 96.0 else x_upper
        # Dark recessed window mullion backing + glowing multi-storey glass curtain + top/bottom projecting brow hoods!
        _box((wx + inward * 0.65, cy, z_win), (0.85, length * 0.98, h_win), m_idx)
        _box((wx + inward * 1.95, cy, z_win + h_win * 0.5 + 0.55), (2.8, length * 0.98, 0.95), 1)
        _box((wx + inward * 1.55, cy, z_win - h_win * 0.5 - 0.45), (2.0, length * 0.98, 0.75), 2)

    # 4. CANTILEVERED HORIZONTAL PIPE / VENT MANIFOLDS & LOUVERED EXHAUST HOODS!
    for z_pipe, r_pipe, m_p in [
        (26.0, 1.35, 3),
        (29.2, 1.05, 2),
        (61.0, 1.45, 3),
        (102.0, 1.55, 2),
        (124.0, 1.35, 3),
        (170.5, 1.15, 1),
        (206.5, 1.10, 2),
    ]:
        wx = x_lower if z_pipe < 96.0 else x_upper
        _cyl_y((wx + inward * 3.1, cy, z_pipe), r_pipe, length * 0.96, m_p, segs=10)
    # Protruding louvered ventilation intake manifold boxes every 28 m along the canyon walls!
    y_vent = y_start + 16.0
    while y_vent < y_end - 12.0:
        for z_v in (44.0, 118.0, 192.0, 232.0):
            wx = x_lower if z_v < 96.0 else x_upper
            _box((wx + inward * 3.4, y_vent, z_v), (5.2, 8.8, 6.2), 2)
            # Horizontal louver slats across intake face
            for sl in (-2.0, -0.7, 0.6, 1.9):
                _box((wx + inward * 6.0, y_vent, z_v + sl), (0.45, 7.6, 0.48), 0)
            # Warm industrial/vent indicator slit inside louver throat
            _box((wx + inward * 5.6, y_vent, z_v), (0.25, 6.8, 4.4), 6 if z_v < 140.0 else 7)
        y_vent += 28.0

    # 5. RECESSED BLAST BAYS & SERVICE HANGAR ALCOVES (deep shadowed bays w/ glowing interior ceiling coves!)
    for y_bay in (24.0, 76.0, 134.0, 206.0, 286.0):
        for z_bay in (122.0, 194.0, 234.0):
            # Heavy sloped armored portal frame jutting outward around a deeply recessed dark hangar bay
            _box((x_upper + inward * 4.2, y_bay, z_bay + 7.2), (8.2, 18.0, 2.8), 1)  # top blast lintel
            _box((x_upper + inward * 5.2, y_bay, z_bay - 7.0), (10.2, 18.4, 2.2), 2)  # cantilevered landing apron
            _box((x_upper + inward * 4.2, y_bay - 8.4, z_bay), (8.2, 2.4, 15.2), 1)  # left jamb
            _box((x_upper + inward * 4.2, y_bay + 8.4, z_bay), (8.2, 2.4, 15.2), 1)  # right jamb
            _box((x_upper + inward * 0.4, y_bay, z_bay), (1.2, 14.4, 12.2), 0)  # dark recessed blast door interior
            # Recessed glowing hangar ceiling light strip + deck edge beacon!
            _box((x_upper + inward * 4.8, y_bay, z_bay + 5.6), (1.8, 13.5, 0.55), 6 if z_bay < 140.0 else (8 if side < 0 else 7))
            _box((x_upper + inward * 10.3, y_bay, z_bay - 6.8), (0.35, 16.0, 0.45), 7 if side < 0 else 8)

    # 6. CLAD THE UPPER S3 LUXURY RIM LEDGE FASCIA (Z = 264..280 m, X = +-92 m — ZERO bare flat ribbon!)
    # Multi-stepped architectural cornice moldings + recessed warm gold cove + glass sky-balustrade parapet!
    _box((x_rim + inward * 1.2, cy, 274.8), (2.6, length, 2.2), 9)   # top pearl chamfered cornice lip
    _box((x_rim + inward * 0.5, cy, 270.4), (1.6, length, 5.4), 1)   # recessed dark steel-blue fascia channel
    _box((x_rim + inward * 1.4, cy, 266.8), (2.8, length, 1.8), 2)   # lower girder trim molding
    _box((x_rim + inward * 0.9, cy, 270.4), (0.4, length * 0.98, 0.55), 8)  # crisp champagne-gold accent cove!
    # Continuous glass & titanium balustrade along the sunlit upper sky-promenade rim (Z = 276..279.6 m)
    _box((x_rim + inward * 1.8, cy, 278.0), (0.35, length, 3.2), 10)  # glass balustrade pane
    _box((x_rim + inward * 1.8, cy, 279.7), (0.55, length, 0.42), 1)  # metallic top handrail
    # Coffered fascia vertical mullion ribs along the S3 rim every 10 m
    y_m = y_start + 5.0
    while y_m < y_end - 4.0:
        _box((x_rim + inward * 1.9, y_m, 272.2), (1.4, 1.1, 13.8), 1)
        y_m += 10.0

    # Also clad the S2 Civic Ledge Fascia (Z = 148..160 m, X = +-79 m) with structural mullions & railing!
    x_s2rim = side * 79.0
    _box((x_s2rim + inward * 1.1, cy, 157.8), (2.4, length, 1.6), 1)
    _box((x_s2rim + inward * 1.1, cy, 151.0), (2.2, length, 1.6), 2)
    _box((x_s2rim + inward * 1.4, cy, 154.5), (0.35, length * 0.96, 0.65), 7 if side < 0 else 8)
    y_m2 = y_start + 7.0
    while y_m2 < y_end - 4.0:
        _box((x_s2rim + inward * 1.5, y_m2, 154.2), (1.3, 1.2, 11.2), 2)
        y_m2 += 14.0

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in (armor_mat, steel_mat, rib_mat, rust_mat, win_civic_mat, win_ind_mat, emi_amber, emi_cyan, emi_gold, pearl_mat, glass_mat):
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def add_detailed_underworld_rooftops(
    col: bpy.types.Collection,
    name: str,
    dark_concrete: bpy.types.Material,
    rust_metal: bpy.types.Material,
    steel_pipe: bpy.types.Material,
    win_neon_mat: bpy.types.Material,
    emi_cyan: bpy.types.Material,
    emi_magenta: bpy.types.Material,
    emi_amber: bpy.types.Material,
    seed: int = 505,
) -> bpy.types.Object:
    """Replaces ALL plain grey floor cubes at Stratum 0 (Z = 0..50 m) with richly detailed,
    weathered multi-tier industrial/shanty tenement rooftops packed with setback penthouses,
    corrugated roof awnings, recessed alley window bays, cylindrical cisterns, HVAC chillers,
    rooftop exhaust pipes, overhead pipe bridges, and glowing vertical neon alley signage!"""
    rng = random.Random(seed)
    bm = bmesh.new()

    def _box(pos, size, mat_idx):
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=r["verts"])
        bmesh.ops.translate(bm, vec=pos, verts=r["verts"])
        for f in set(f for v in r["verts"] for f in v.link_faces):
            f.material_index = mat_idx

    def _cyl(pos, radius, height, mat_idx, segs=10, axis="Z"):
        r = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=height)
        if axis == "X":
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Euler((0.0, math.radians(90.0), 0.0), "XYZ").to_matrix(), verts=r["verts"])
        elif axis == "Y":
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Euler((math.radians(90.0), 0.0, 0.0), "XYZ").to_matrix(), verts=r["verts"])
        bmesh.ops.translate(bm, vec=pos, verts=r["verts"])
        for f in set(f for v in r["verts"] for f in v.link_faces):
            f.material_index = mat_idx

    centers: list[tuple[float, float, float]] = []

    for gx in range(-66, 68, 17):
        for gy in range(38, 405, 21):
            # Keep central smuggler docking pit open around (0, 205)
            if abs(gx) < 14 and 180 < gy < 232:
                continue
            cx = gx + rng.uniform(-1.6, 1.6)
            cy = gy + rng.uniform(-2.0, 2.0)
            bw = rng.uniform(10.5, 13.8)
            bd = rng.uniform(13.2, 17.6)
            bh = rng.uniform(18.0, 38.0)
            centers.append((cx, cy, bh))

            # 1. Stepped battered lower tenement mass + recessed structural corner buttresses
            base_m = 0 if rng.random() < 0.65 else 1
            _box((cx, cy, bh * 0.5), (bw, bd, bh), base_m)
            for sx in (-1.0, 1.0):
                for sy in (-1.0, 1.0):
                    _box((cx + sx * (bw * 0.48), cy + sy * (bd * 0.48), bh * 0.52), (1.3, 1.3, bh * 1.04), 2)

            # 2. Recessed multi-storey glowing tenement window bands on visible vertical sides
            n_bands = max(2, int(bh // 9.0))
            for bi in range(n_bands):
                bz = 5.5 + bi * 8.2
                if bz < bh - 4.0:
                    _box((cx, cy - bd * 0.5 - 0.12, bz), (bw * 0.80, 0.28, 2.6), 3)
                    _box((cx + bw * 0.5 + 0.12, cy, bz), (0.28, bd * 0.78, 2.6), 3)
                    _box((cx - bw * 0.5 - 0.12, cy, bz), (0.28, bd * 0.78, 2.6), 3)

            # 3. Parapet rim wall around rooftop perimeter (gives true architectural roof tray depth!)
            par_h = 1.6
            _box((cx, cy - bd * 0.47, bh + par_h * 0.5), (bw, 0.75, par_h), 1)
            _box((cx, cy + bd * 0.47, bh + par_h * 0.5), (bw, 0.75, par_h), 1)
            _box((cx - bw * 0.47, cy, bh + par_h * 0.5), (0.75, bd, par_h), 1)
            _box((cx + bw * 0.47, cy, bh + par_h * 0.5), (0.75, bd, par_h), 1)

            # 4. Stepped upper corrugated shanty penthouse / mechanical equipment room on every roof!
            pw = bw * rng.uniform(0.42, 0.64)
            pd = bd * rng.uniform(0.38, 0.60)
            ph = rng.uniform(4.2, 9.5)
            px = cx + rng.uniform(-bw * 0.14, bw * 0.14)
            py = cy + rng.uniform(-bd * 0.14, bd * 0.14)
            _box((px, py, bh + ph * 0.5), (pw, pd, ph), 1 if base_m == 0 else 2)
            # Sloped overhanging corrugated roof canopy + glowing skylight slit!
            _box((px, py, bh + ph + 0.45), (pw + 1.4, pd + 1.4, 0.55), 1)
            _box((px, py - pd * 0.5 - 0.12, bh + ph * 0.55), (pw * 0.68, 0.22, ph * 0.36), 3)

            # 5. Rooftop Mechanical Clutter: Cylindrical Cistern Tanks, HVAC Chillers & Exhaust Stacks!
            tx = cx - (px - cx) * 0.9 + rng.uniform(-1.5, 1.5)
            ty = cy - (py - cy) * 0.9 + rng.uniform(-1.5, 1.5)
            _cyl((tx, ty, bh + 2.6), rng.uniform(1.3, 2.2), 5.0, 2, segs=10, axis="Z")
            _cyl((tx, ty, bh + 5.2), 1.0, 0.6, 1, segs=10, axis="Z")
            # HVAC chiller housing + glowing vent grill
            hx = cx + rng.uniform(-bw * 0.25, bw * 0.25)
            hy = cy + rng.uniform(-bd * 0.25, bd * 0.25)
            _box((hx, hy, bh + 1.8), (3.4, 2.6, 3.2), 2)
            _box((hx, hy, bh + 3.5), (2.4, 1.8, 0.28), rng.choice([4, 5, 6]))
            # Twin rooftop exhaust vent pipes
            for vi in range(2):
                vx = cx + rng.uniform(-bw * 0.34, bw * 0.34)
                vy = cy + rng.uniform(-bd * 0.34, bd * 0.34)
                vh = rng.uniform(4.5, 10.5)
                _cyl((vx, vy, bh + vh * 0.5), 0.52, vh, 1, segs=8, axis="Z")
                if rng.random() < 0.45:
                    _cyl((vx, vy, bh + vh + 0.15), 0.42, 0.35, 6, segs=8, axis="Z")  # subtle ember stack glow!

            # 6. Projecting Vertical Neon Signage Blades overhanging the narrow dark alley canyons!
            if rng.random() < 0.72:
                sign_side = rng.choice([-1.0, 1.0])
                sign_mat = rng.choice([4, 5, 6])
                sx = cx + sign_side * (bw * 0.5 + 1.3)
                sz = bh * rng.uniform(0.55, 0.92)
                _box((sx, cy, sz), (2.2, 0.42, rng.uniform(5.5, 10.5)), 2)
                _box((sx, cy - 0.26, sz), (1.8, 0.12, rng.uniform(4.4, 8.8)), sign_mat)
                _box((sx, cy + 0.26, sz), (1.8, 0.12, rng.uniform(4.4, 8.8)), sign_mat)

            # 7. Ground-level glowing shopfront awning strips tucked inside the narrow alleys!
            alley_mat = rng.choice([4, 5, 6])
            _box((cx + bw * 0.5 + 0.9, cy, 4.2), (1.8, bd * 0.76, 0.45), 1)
            _box((cx + bw * 0.5 + 0.4, cy, 2.4), (0.35, bd * 0.70, 2.4), alley_mat)

    # 8. Overhead Crisscrossing Rooftop Pipe Bridges & Cable Catwalks linking neighboring rooftops!
    for i in range(len(centers)):
        x0, y0, h0 = centers[i]
        for j in range(i + 1, min(i + 8, len(centers))):
            x1, y1, h1 = centers[j]
            dist = math.hypot(x1 - x0, y1 - y0)
            if 13.0 < dist < 24.0 and rng.random() < 0.34:
                zm = min(h0, h1) - rng.uniform(1.5, 5.0)
                if zm > 8.0:
                    mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
                    ang = math.atan2(y1 - y0, x1 - x0)
                    r = bmesh.ops.create_cube(bm, size=1.0)
                    bmesh.ops.scale(bm, vec=(dist, 1.25, 0.95), verts=r["verts"])
                    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Euler((0, 0, ang), "XYZ").to_matrix(), verts=r["verts"])
                    bmesh.ops.translate(bm, vec=(mx, my, zm), verts=r["verts"])
                    for f in set(f for v in r["verts"] for f in v.link_faces):
                        f.material_index = 2

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in (dark_concrete, rust_metal, steel_pipe, win_neon_mat, emi_cyan, emi_magenta, emi_amber):
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def add_traffic_sky_lanes(col: bpy.types.Collection, lanes: list[dict[str, Any]], seed: int = 77) -> None:
    """Graceful curved/straight directional Coruscant sky-traffic rivers with sculpted micro-speeder
    hulls + delicate fine tapered headlight/taillight motion streaks (ZERO chunky glowing white bars!)."""
    rng = random.Random(seed)
    hull_mat = pbr.get_layered_material("Ecu3_SpeederHull", "brushed_titanium", tint=(0.14, 0.17, 0.22), climate="none", wealth=0.80, wear=0.22, metallic_override=0.82)
    amber_mat = pbr.get_emissive_material("Ecu3_TrafficAmber", (1.00, 0.52, 0.12), strength=16.0)
    red_mat = pbr.get_emissive_material("Ecu3_TrafficRed", (1.00, 0.16, 0.06), strength=15.0)
    cyan_mat = pbr.get_emissive_material("Ecu3_TrafficCyan", (0.28, 0.84, 1.00), strength=13.5)
    white_mat = pbr.get_emissive_material("Ecu3_TrafficWarmGold", (1.00, 0.86, 0.62), strength=14.0)

    for l_idx, lane in enumerate(lanes):
        p0 = Vector(lane["start"])
        p1 = Vector(lane["end"])
        ctrl = Vector(lane["ctrl"]) if "ctrl" in lane else 0.5 * (p0 + p1)
        count = lane.get("count", 36)
        spread_xy = lane.get("spread_xy", 8.0)
        spread_z = lane.get("spread_z", 2.4)
        inbound = lane.get("inbound", True)
        lead_mat = (amber_mat if rng.random() < 0.60 else red_mat) if inbound else (white_mat if rng.random() < 0.60 else cyan_mat)
        trail_mat = red_mat if inbound else white_mat

        bm = bmesh.new()
        for _ in range(count):
            t = rng.uniform(0.02, 0.98)
            omt = 1.0 - t
            pos = (omt * omt) * p0 + (2.0 * omt * t) * ctrl + (t * t) * p1
            tang = (2.0 * omt * (ctrl - p0) + 2.0 * t * (p1 - ctrl)).normalized()
            yaw = math.atan2(tang.y, tang.x)
            pitch = -math.asin(max(-0.99, min(0.99, tang.z)))
            perp = Vector((-tang.y, tang.x, 0.0))
            if perp.length > 1e-4:
                perp.normalize()
            pos = pos + perp * rng.uniform(-spread_xy, spread_xy) + Vector((0.0, 0.0, rng.uniform(-spread_z, spread_z)))
            rmat = Euler((0.0, pitch, yaw), "XYZ").to_matrix()

            s_scale = lane.get("streak_scale", 1.0)
            r_scale = lane.get("radius_scale", 1.0)
            # 1. Tiny dark sculpted aerodynamic speeder hull silhouette (slot 0)
            hull_l = rng.uniform(2.6, 4.4) * min(1.3, s_scale)
            hull_w = rng.uniform(0.75, 1.25) * r_scale
            hull_h = hull_w * 0.42
            rh = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(hull_l, hull_w, hull_h), verts=rh["verts"])
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rmat, verts=rh["verts"])
            bmesh.ops.translate(bm, vec=pos, verts=rh["verts"])
            for f in set(f for v in rh["verts"] for f in v.link_faces):
                f.material_index = 0

            # 2. Crisp pin-bright vehicle headlamp/taillamp core (slot 1)
            lamp_off = rmat @ Vector((hull_l * 0.52 if not inbound else -hull_l * 0.52, 0.0, 0.0))
            rl = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(0.55, hull_w * 0.72, hull_h * 0.55), verts=rl["verts"])
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rmat, verts=rl["verts"])
            bmesh.ops.translate(bm, vec=pos + lamp_off, verts=rl["verts"])
            for f in set(f for v in rl["verts"] for f in v.link_faces):
                f.material_index = 1

            # 3. Razor-thin tapered motion streak behind the speeder (slot 2 — fine needle, NOT fat white bar!)
            streak_len = rng.uniform(4.2, 9.8) * s_scale
            streak_r = rng.uniform(0.065, 0.135) * r_scale
            rt = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=6, radius1=streak_r, radius2=0.008, depth=streak_len)
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Euler((0.0, math.radians(-90.0), 0.0), "XYZ").to_matrix(), verts=rt["verts"])
            bmesh.ops.translate(bm, vec=(-hull_l * 0.48 - streak_len * 0.5, 0.0, 0.0), verts=rt["verts"])
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rmat, verts=rt["verts"])
            bmesh.ops.translate(bm, vec=pos, verts=rt["verts"])
            for f in set(f for v in rt["verts"] for f in v.link_faces):
                f.material_index = 2

        mesh = bpy.data.meshes.new(f"TrafficLane_{l_idx}")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(hull_mat)
        mesh.materials.append(lead_mat)
        mesh.materials.append(trail_mat)
        obj = bpy.data.objects.new(f"TrafficLane_{l_idx}", mesh)
        col.objects.link(obj)


def make_camera(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    lens_mm: float = 28.0,
    clip_end: float = 6000.0,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens_mm
    cam_data.clip_start = 0.2
    cam_data.clip_end = clip_end
    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.location = loc
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    return cam_obj


def add_light(
    col: bpy.types.Collection,
    name: str,
    ltype: str,
    loc: tuple[float, float, float],
    energy: float,
    color: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    size: float = 4.0,
    angle_deg: float = 1.5,
    spot_deg: float = 45.0,
    spot_blend: float = 0.35,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name, type=ltype)
    ldata.energy = energy
    ldata.color = color
    if ltype == "SUN":
        ldata.angle = math.radians(angle_deg)
    elif ltype == "AREA":
        ldata.size = size
    elif ltype == "SPOT":
        ldata.spot_size = math.radians(spot_deg)
        ldata.spot_blend = spot_blend
        ldata.shadow_soft_size = size
    elif ltype == "POINT":
        ldata.shadow_soft_size = size
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = loc
    lobj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    col.objects.link(lobj)
    return lobj


def add_volume_box(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    size: tuple[float, float, float],
    density: float,
    color: tuple[float, float, float],
    anisotropy: float = 0.65,
    noise_scale: float = 0.03,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    mat = bpy.data.materials.new(f"Vol_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (color[0], color[1], color[2], 1.0)
    vol.inputs["Anisotropy"].default_value = anisotropy

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.80
    mr.inputs["To Min"].default_value = density * 0.45
    mr.inputs["To Max"].default_value = density * 1.45
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    col.objects.link(obj)
    return obj


# ===========================================================================
# SHOT 1: ecu_v3_1_orbital_coruscant_planet.jpg (PHASE 3 FILM-GRADE PINPOINT!)
# True Trillions-of-Pinpoints Coruscant From Orbit (4K Pinpoint Maps, ZERO Waffle Grid!),
# crisp metallic daylight megacity relief, wispy clouds, Rayleigh limb & rim-lit Wyvern V4.5!
# ===========================================================================
def render_shot_1_orbital(samples: int) -> str:
    col = reset_scene()
    scene = bpy.context.scene
    configure_cycles(scene, samples=samples, width=1600, height=900, exposure=0.18)

    # Pitch-black crisp starfield background
    world = bpy.data.worlds.new("OrbitalSpaceV3")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 480.0
    nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (1.0, 0.96, 0.90, 1.0)
    ramp.color_ramp.elements[1].position = 0.036
    ramp.color_ramp.elements[1].color = (0.0003, 0.0007, 0.0024, 1.0)
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Sweeping cinematic orbital framing (~65 deg planetary curvature arc across frame!)
    R = 320.0
    planet_center = Vector((58.0, 500.0, -246.0))

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=256, v_segments=128, radius=R)
    for f in bm.faces:
        f.smooth = True
    pmesh = bpy.data.meshes.new("CoruscantPlanet4K")
    bm.to_mesh(pmesh)
    bm.free()

    alb_path = os.path.join(MAPS_DIR, "coruscant_albedo_4k.png")
    em_path = os.path.join(MAPS_DIR, "coruscant_emission_4k.png")
    orm_path = os.path.join(MAPS_DIR, "coruscant_orm_4k.png")
    ht_path = os.path.join(MAPS_DIR, "coruscant_height_4k.png")
    cl_path = os.path.join(MAPS_DIR, "coruscant_clouds_4k.png")

    pmat = bpy.data.materials.new("Coruscant4KCrustV3")
    pmat.use_nodes = True
    pnt = pmat.node_tree
    pnt.nodes.clear()
    p_out = pnt.nodes.new("ShaderNodeOutputMaterial")
    p_bsdf = pnt.nodes.new("ShaderNodeBsdfPrincipled")

    geom = pnt.nodes.new("ShaderNodeNewGeometry")
    tc_p = pnt.nodes.new("ShaderNodeTexCoord")

    def _env_tex(path: str, colorspace: str = "sRGB", interp: str = "Linear"):
        t = pnt.nodes.new("ShaderNodeTexEnvironment")
        img = bpy.data.images.load(path, check_existing=True)
        img.colorspace_settings.name = colorspace
        t.image = img
        t.interpolation = interp
        pnt.links.new(tc_p.outputs["Object"], t.inputs["Vector"])
        return t

    t_alb = _env_tex(alb_path, "sRGB", interp="Linear")
    t_em = _env_tex(em_path, "sRGB", interp="Linear")  # Linear preserves razor-fine 1-2 px pinpoints!
    t_orm = _env_tex(orm_path, "Non-Color", interp="Linear")
    t_ht = _env_tex(ht_path, "Non-Color", interp="Cubic")

    sep_orm = pnt.nodes.new("ShaderNodeSeparateColor")
    pnt.links.new(t_orm.outputs["Color"], sep_orm.inputs["Color"])

    # Crisp metallic silver-grey & warm-steel daylight crust darkened by Canyon AO
    alb_ao = pnt.nodes.new("ShaderNodeMix")
    alb_ao.data_type = "RGBA"
    alb_ao.blend_type = "MULTIPLY"
    alb_ao.inputs["Factor"].default_value = 0.78
    pnt.links.new(t_alb.outputs["Color"], alb_ao.inputs["A"])
    pnt.links.new(sep_orm.outputs["Red"], alb_ao.inputs["B"])

    # Lift metallic daylight readability slightly so sunlit left limb gleams cleanly silver-steel!
    alb_bright = pnt.nodes.new("ShaderNodeBrightContrast")
    alb_bright.inputs["Bright"].default_value = 0.06
    alb_bright.inputs["Contrast"].default_value = 0.14
    pnt.links.new(alb_ao.outputs["Result"], alb_bright.inputs["Color"])
    pnt.links.new(alb_bright.outputs["Color"], p_bsdf.inputs["Base Color"])
    pnt.links.new(sep_orm.outputs["Green"], p_bsdf.inputs["Roughness"])
    pnt.links.new(sep_orm.outputs["Blue"], p_bsdf.inputs["Metallic"])

    # Combine 4K megaspire relief heightmap with ultra-fine procedural Cycles city-plate micro-relief
    # so grazing daylight across the sunlit limb reveals crisp metallic silver skyscraper topography!
    day_micro = pnt.nodes.new("ShaderNodeTexNoise")
    day_micro.inputs["Scale"].default_value = 540.0
    day_micro.inputs["Detail"].default_value = 8.0
    day_micro.inputs["Roughness"].default_value = 0.62
    pnt.links.new(tc_p.outputs["Object"], day_micro.inputs["Vector"])

    ht_mix = pnt.nodes.new("ShaderNodeMix")
    ht_mix.data_type = "FLOAT"
    ht_mix.inputs["Factor"].default_value = 0.24
    pnt.links.new(t_ht.outputs["Color"], ht_mix.inputs["A"])
    pnt.links.new(day_micro.outputs["Fac"], ht_mix.inputs["B"])

    bump = pnt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.94
    bump.inputs["Distance"].default_value = 1.35
    pnt.links.new(ht_mix.outputs["Result"], bump.inputs["Height"])
    pnt.links.new(bump.outputs["Normal"], p_bsdf.inputs["Normal"])

    # Grazing terminator sun mask: smooth warm atmospheric dusk band transitioning cleanly from
    # crisp metallic silver-steel daylight limb into the blazing jewel-like pinpoint night metropolis!
    sun_vec = pnt.nodes.new("ShaderNodeCombineXYZ")
    sun_vec.inputs["X"].default_value = -0.88
    sun_vec.inputs["Y"].default_value = -0.38
    sun_vec.inputs["Z"].default_value = 0.28
    dot_sun = pnt.nodes.new("ShaderNodeVectorMath")
    dot_sun.operation = "DOT_PRODUCT"
    pnt.links.new(geom.outputs["Normal"], dot_sun.inputs[0])
    pnt.links.new(sun_vec.outputs["Vector"], dot_sun.inputs[1])

    night_mr = pnt.nodes.new("ShaderNodeMapRange")
    night_mr.interpolation_type = "SMOOTHSTEP"
    night_mr.inputs["From Min"].default_value = -0.10
    night_mr.inputs["From Max"].default_value = 0.34
    night_mr.inputs["To Min"].default_value = 1.0
    night_mr.inputs["To Max"].default_value = 0.04
    pnt.links.new(dot_sun.outputs["Value"], night_mr.inputs["Value"])

    # Crisp pinpoint emission preservation + subtle sub-pixel Cycles skyscraper jewel sparkle
    # (floor raised to 0.80 so razor-thin spiderweb arteries stay unbroken and jewel-crisp!)
    em_pow = pnt.nodes.new("ShaderNodeGamma")
    em_pow.inputs["Gamma"].default_value = 1.08
    pnt.links.new(t_em.outputs["Color"], em_pow.inputs["Color"])

    micro_n = pnt.nodes.new("ShaderNodeTexNoise")
    micro_n.inputs["Scale"].default_value = 920.0
    micro_n.inputs["Detail"].default_value = 8.0
    micro_n.inputs["Roughness"].default_value = 0.72
    pnt.links.new(tc_p.outputs["Object"], micro_n.inputs["Vector"])

    micro_mr = pnt.nodes.new("ShaderNodeMapRange")
    micro_mr.inputs["From Min"].default_value = 0.24
    micro_mr.inputs["From Max"].default_value = 0.78
    micro_mr.inputs["To Min"].default_value = 0.80
    micro_mr.inputs["To Max"].default_value = 1.54
    pnt.links.new(micro_n.outputs["Fac"], micro_mr.inputs["Value"])

    em_detail = pnt.nodes.new("ShaderNodeMix")
    em_detail.data_type = "RGBA"
    em_detail.blend_type = "MULTIPLY"
    em_detail.inputs["Factor"].default_value = 1.0
    pnt.links.new(em_pow.outputs["Color"], em_detail.inputs["A"])
    pnt.links.new(micro_mr.outputs["Result"], em_detail.inputs["B"])

    em_str = pnt.nodes.new("ShaderNodeMath")
    em_str.operation = "MULTIPLY"
    em_str.inputs[1].default_value = 8.2
    pnt.links.new(night_mr.outputs["Result"], em_str.inputs[0])

    pnt.links.new(em_detail.outputs["Result"], p_bsdf.inputs["Emission Color"])
    pnt.links.new(em_str.outputs["Value"], p_bsdf.inputs["Emission Strength"])
    pnt.links.new(p_bsdf.outputs["BSDF"], p_out.inputs["Surface"])

    pmesh.materials.append(pmat)
    planet_obj = bpy.data.objects.new("CoruscantPlanet4K", pmesh)
    planet_obj.location = planet_center
    # Orient so rich Senate circular hubs, cool cyan orbital tether ports, spiderweb arteries & sweeping Works chasms frame the night arc!
    planet_obj.rotation_euler = (math.radians(16.0), math.radians(-14.0), math.radians(196.0))
    col.objects.link(planet_obj)

    # Gossamer High-Altitude Atmospheric Cloud Wisps (gleaming softly on sunlit crescent & dusk terminator, translucent over night pinpoints!)
    bm_c = bmesh.new()
    bmesh.ops.create_uvsphere(bm_c, u_segments=160, v_segments=80, radius=R + 1.6)
    for f in bm_c.faces:
        f.smooth = True
    cmesh = bpy.data.meshes.new("CoruscantCloudWisps")
    bm_c.to_mesh(cmesh)
    bm_c.free()

    cmat = bpy.data.materials.new("CoruscantCloudsMat")
    cmat.use_nodes = True
    cnt = cmat.node_tree
    cnt.nodes.clear()
    c_out = cnt.nodes.new("ShaderNodeOutputMaterial")
    c_trans = cnt.nodes.new("ShaderNodeBsdfTransparent")
    c_bsdf = cnt.nodes.new("ShaderNodeBsdfPrincipled")
    c_bsdf.inputs["Base Color"].default_value = (0.96, 0.93, 0.89, 1.0)
    c_bsdf.inputs["Roughness"].default_value = 0.82
    c_tc = cnt.nodes.new("ShaderNodeTexCoord")
    t_cl = cnt.nodes.new("ShaderNodeTexEnvironment")
    img_cl = bpy.data.images.load(cl_path, check_existing=True)
    img_cl.colorspace_settings.name = "Non-Color"
    t_cl.image = img_cl
    cnt.links.new(c_tc.outputs["Object"], t_cl.inputs["Vector"])

    # Daylight modulation so clouds pop softly on the sunlit limb & dusk terminator while staying delicate over night lights
    c_geom = cnt.nodes.new("ShaderNodeNewGeometry")
    c_sun = cnt.nodes.new("ShaderNodeCombineXYZ")
    c_sun.inputs["X"].default_value = -0.88
    c_sun.inputs["Y"].default_value = -0.38
    c_sun.inputs["Z"].default_value = 0.28
    c_dot = cnt.nodes.new("ShaderNodeVectorMath")
    c_dot.operation = "DOT_PRODUCT"
    cnt.links.new(c_geom.outputs["Normal"], c_dot.inputs[0])
    cnt.links.new(c_sun.outputs["Vector"], c_dot.inputs[1])
    c_day = cnt.nodes.new("ShaderNodeMapRange")
    c_day.inputs["From Min"].default_value = -0.18
    c_day.inputs["From Max"].default_value = 0.42
    c_day.inputs["To Min"].default_value = 0.14
    c_day.inputs["To Max"].default_value = 0.40
    cnt.links.new(c_dot.outputs["Value"], c_day.inputs["Value"])

    c_op = cnt.nodes.new("ShaderNodeMath")
    c_op.operation = "MULTIPLY"
    cnt.links.new(t_cl.outputs["Color"], c_op.inputs[0])
    cnt.links.new(c_day.outputs["Result"], c_op.inputs[1])

    c_mix = cnt.nodes.new("ShaderNodeMixShader")
    cnt.links.new(c_op.outputs["Value"], c_mix.inputs["Fac"])
    cnt.links.new(c_trans.outputs["BSDF"], c_mix.inputs[1])
    cnt.links.new(c_bsdf.outputs["BSDF"], c_mix.inputs[2])
    cnt.links.new(c_mix.outputs["Shader"], c_out.inputs["Surface"])

    cmesh.materials.append(cmat)
    cobj = bpy.data.objects.new("CoruscantCloudWisps", cmesh)
    cobj.location = planet_center
    cobj.rotation_euler = (math.radians(14.0), math.radians(-8.0), math.radians(110.0))
    cobj.visible_shadow = False
    col.objects.link(cobj)

    # Dual Thin Rayleigh-Blue Atmospheric Scattering Limb Shells (crisp electric blue atmospheric halo!)
    for shell_idx, (rad_offset, col_rgb, rim_power, strength) in enumerate([
        (3.0, (0.30, 0.76, 1.00), 4.4, 6.2),
        (8.6, (0.12, 0.46, 1.00), 6.0, 2.9),
    ]):
        bm_a = bmesh.new()
        bmesh.ops.create_uvsphere(bm_a, u_segments=140, v_segments=70, radius=R + rad_offset)
        for f in bm_a.faces:
            f.smooth = True
        amesh = bpy.data.meshes.new(f"RayleighShell_{shell_idx}")
        bm_a.to_mesh(amesh)
        bm_a.free()

        amat = bpy.data.materials.new(f"RayleighMat_{shell_idx}")
        amat.use_nodes = True
        ant = amat.node_tree
        ant.nodes.clear()
        a_out = ant.nodes.new("ShaderNodeOutputMaterial")
        a_trans = ant.nodes.new("ShaderNodeBsdfTransparent")
        a_emit = ant.nodes.new("ShaderNodeEmission")
        a_emit.inputs["Color"].default_value = (col_rgb[0], col_rgb[1], col_rgb[2], 1.0)
        a_emit.inputs["Strength"].default_value = strength

        lw = ant.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.24
        pw = ant.nodes.new("ShaderNodeMath")
        pw.operation = "POWER"
        pw.inputs[1].default_value = rim_power
        ant.links.new(lw.outputs["Facing"], pw.inputs[0])

        a_geom = ant.nodes.new("ShaderNodeNewGeometry")
        a_sun = ant.nodes.new("ShaderNodeCombineXYZ")
        a_sun.inputs["X"].default_value = -0.88
        a_sun.inputs["Y"].default_value = -0.38
        a_sun.inputs["Z"].default_value = 0.28
        a_dot = ant.nodes.new("ShaderNodeVectorMath")
        a_dot.operation = "DOT_PRODUCT"
        ant.links.new(a_geom.outputs["Normal"], a_dot.inputs[0])
        ant.links.new(a_sun.outputs["Vector"], a_dot.inputs[1])
        a_day = ant.nodes.new("ShaderNodeMapRange")
        a_day.inputs["From Min"].default_value = -0.35
        a_day.inputs["From Max"].default_value = 0.45
        a_day.inputs["To Min"].default_value = 0.22
        a_day.inputs["To Max"].default_value = 1.0
        ant.links.new(a_dot.outputs["Value"], a_day.inputs["Value"])

        a_mul = ant.nodes.new("ShaderNodeMath")
        a_mul.operation = "MULTIPLY"
        ant.links.new(pw.outputs["Value"], a_mul.inputs[0])
        ant.links.new(a_day.outputs["Result"], a_mul.inputs[1])

        a_mix = ant.nodes.new("ShaderNodeMixShader")
        ant.links.new(a_mul.outputs["Value"], a_mix.inputs["Fac"])
        ant.links.new(a_trans.outputs["BSDF"], a_mix.inputs[1])
        ant.links.new(a_emit.outputs["Emission"], a_mix.inputs[2])
        ant.links.new(a_mix.outputs["Shader"], a_out.inputs["Surface"])

        amesh.materials.append(amat)
        aobj = bpy.data.objects.new(f"RayleighShell_{shell_idx}", amesh)
        aobj.location = planet_center
        aobj.visible_shadow = False
        col.objects.link(aobj)

    # Hero Pair of Wyvern V4.5s descending toward the illuminated pinpoint city-planet!
    wyvern = WyvernLoader()
    wyvern.place(col, loc=(-13.5, 44.0, 17.5), yaw_deg=138.0, pitch_deg=-12.0, roll_deg=-22.0, scale=1.0, gear_deployed=False, cast_shadow=False, label="WyvernLead")
    wyvern.place(col, loc=(22.0, 102.0, 22.0), yaw_deg=152.0, pitch_deg=-15.0, roll_deg=16.0, scale=0.62, gear_deployed=False, cast_shadow=False, label="WyvernWingman")

    # Grazing sunlight illuminating left silver-steel crescent (softer dusk terminator!) + crisp cool Rayleigh-blue rim on Wyvern!
    add_light(col, "OrbitalSun", "SUN", (0, 0, 0), energy=8.0, color=(1.00, 0.93, 0.82), rot_deg=(72.0, -16.0, -112.0), angle_deg=3.4)
    add_light(col, "DuskTerminatorWarm", "SUN", (0, 0, 0), energy=0.85, color=(1.00, 0.56, 0.24), rot_deg=(74.0, -14.0, -104.0), angle_deg=6.0)
    add_light(col, "PlanetGoldBounce", "AREA", (-10.0, 44.0, -6.0), energy=2800.0, color=(1.00, 0.66, 0.24), rot_deg=(12.0, 0.0, 0.0), size=22.0)

    def _aim_light(lobj, target_pt):
        d = Vector(target_pt) - lobj.location
        lobj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

    rim_top = add_light(col, "AtmoRimBlueTop", "AREA", (-20.0, 58.0, 29.5), energy=3600.0, color=(0.28, 0.74, 1.00), size=9.0)
    _aim_light(rim_top, (-13.5, 44.0, 17.5))
    rim_port = add_light(col, "AtmoRimCyanPort", "AREA", (-29.0, 38.0, 22.0), energy=2200.0, color=(0.42, 0.80, 1.00), size=11.0)
    _aim_light(rim_port, (-13.5, 44.0, 17.5))
    rim_wing = add_light(col, "AtmoRimWingman", "AREA", (14.0, 114.0, 32.0), energy=2400.0, color=(0.30, 0.76, 1.00), size=10.0)
    _aim_light(rim_wing, (22.0, 102.0, 22.0))

    make_camera(col, "CamOrbitalV3", loc=(0.0, 0.0, 24.0), target=(16.0, 260.0, -34.0), lens_mm=30.0, clip_end=4500.0)

    out_path = os.path.join(OUT_DIR, "ecu_v3_1_orbital_coruscant_planet.jpg")
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return out_path


# ===========================================================================
# SHOT 2: ecu_v2_2_luxury_sky_heights_v2.jpg
# Unified Luxury Sky-Heights (Z=+320m): REAL multi-slot `megacity_v6` + `mer_concord_spire_540m`
# carapaces (ZERO brick stripes!), multi-level terraced sky-plazas + grand stairs & ramps,
# anchored skybridges (ZERO floating ends!), VIP Wyvern V4.5 pad & curved sky-traffic!
# ===========================================================================
def render_shot_2_luxury(samples: int) -> str:
    col = reset_scene()
    scene = bpy.context.scene
    configure_cycles(scene, samples=samples, width=1600, height=900, exposure=-0.12)

    # Golden-hour Coruscant high-altitude sky
    world = bpy.data.worlds.new("LuxurySkyV2")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    w_out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.48
    sky = nt.nodes.new("ShaderNodeTexSky")
    for _st in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA"):
        try:
            sky.sky_type = _st
            break
        except TypeError:
            continue
    sky.sun_disc = True
    sky.sun_elevation = math.radians(11.5)
    sky.sun_rotation = math.radians(56.0)
    if hasattr(sky, "altitude"):
        sky.altitude = 2400.0
    if hasattr(sky, "air_density"):
        sky.air_density = 1.4
    if hasattr(sky, "aerosol_density"):
        sky.aerosol_density = 1.8
    elif hasattr(sky, "dust_density"):
        sky.dust_density = 1.8
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

    # IN-MEMORY Unified Coruscant Luxury Multi-Slot PBR Materials & Meshes!
    mc6_mats = build_coruscant_mc6_materials(twilight=False)
    mer_mats = build_coruscant_mer_materials(mc6_mats, twilight=False)

    mc6_cache = build_mc6_subset(mc6_mats, [
        "mc6_aspire_loop_arch_420m",
        "mc6_corporate_ziggurat_440m",
        "mc6_airfoil_blade_310m",
        "mc6_cornice_pilaster_tower_175m",
        "mc6_cornice_pilaster_slim_145m",
        "mc6_hooded_slate_slab_155m",
        "mc6_bevel_hood_monolith_130m",
        "mc6_arcology_biodome_96m",
    ])
    orb_mats = orb3.build_orb3_materials("core_aerospace")
    orb_cache = build_orb3_subset(orb_mats, ["orb3_comms_sensor_needle_90m"])

    # Real in-memory 540 m Concord Spire re-themed seamlessly into Coruscant pearl/gold/blue-steel!
    spire_hero_obj = mlk.build_concord_spire_540m(mer_mats, collection=None)
    spire_hero_mesh = spire_hero_obj.data
    spire_hero_mesh.use_fake_user = True
    bpy.data.objects.remove(spire_hero_obj, do_unlink=True)

    # In-memory multi-slot micro-kit props (glowing 2K UI screens, glass balustrades, bollards!)
    mkl_mats = mkl.build_theme_materials("megacity_vesper")
    mkl_cache = mkl.build_living_civic_cache(mkl_mats, part_ids=[
        "mkl_hologram_ad_pylon_6m",
        "mkl_holo_directory_kiosk",
        "mkl_glass_elevator_car_4m",
        "mkl_parking_stanchion_bollard",
    ], verbose=False)
    mkf_mats = mkf.build_theme_materials("megacity_vesper")
    mkf_cache = mkf.build_micro_kit_frontier_cache(mkf_mats, part_ids=[
        "mkf_glass_balustrade_4m",
        "mkf_transit_totem_holo",
        "mkf_street_lamp_arch_4m",
    ], verbose=False)
    var_cache = build_variant_subset([
        "mk_armor_panel_4m__core_luxury",
        "mk_ballistic_window_4m__core_luxury",
        "mk_maint_balcony_4m__core_luxury",
        "mk_comms_dish_assembly__core_luxury",
    ])

    # Multi-Level Terraced Sky-Plaza:
    # Lower arrival promenade (Z = 0.0 m) -> Grand Illuminated Ceremonial Stairs & Sloped Ramp ->
    # Upper Executive Sky-Deck & Cantilevered VIP Landing Pad (Z = +2.4 m)! (ZERO greenery spam!)
    pearl_stone = mc6_mats["mc6_concrete_light"]
    dark_terrazzo = mc6_mats["mc6_dark_terrazzo"]
    gold_trim = mc6_mats["mc6_brushed_champagne"]
    steel_blue = mc6_mats["mc6_steel_blue"]
    emi_gold = mc6_mats["mc6_emi_gold"]
    emi_cyan = mc6_mats["mc6_emi_cyan"]
    pad_mat = mc6_mats["mc6_pad_deck"]

    # Lower promenade deck (foreground)
    add_grooved_pbr_deck(col, "LowerSkyPromenade", loc=(-14.0, -14.0, 0.0), size=(44.0, 22.0, 3.2), mat=pearl_stone, seam_mat=gold_trim, tile_m=4.0)
    # Upper executive terrace deck (Z = +2.4 m, connected seamlessly via grand stairs!)
    add_grooved_pbr_deck(col, "UpperExecTerrace", loc=(-18.0, 6.0, 2.4), size=(36.0, 18.0, 3.2), mat=dark_terrazzo, seam_mat=gold_trim, tile_m=4.0)
    # Cantilevered VIP Sky-Pad deck at Z = +2.4 m
    add_grooved_pbr_deck(col, "VipPadStructure", loc=(18.5, 14.0, 2.1), size=(36.0, 34.0, 4.2), mat=steel_blue, seam_mat=gold_trim, tile_m=6.0)
    # Continuous walkway ramp linking lower promenade straight to the VIP pad!
    add_ceremonial_stair_flight(
        col, "GrandCeremonialStairs", loc=(-12.0, -4.5, 0.0), rot_z_deg=0.0,
        width_x=11.0, run_y=5.2, rise_z=2.4, steps=12,
        step_mat=pearl_stone, trim_mat=gold_trim, glow_mat=emi_gold,
    )
    add_ceremonial_stair_flight(
        col, "VipPadApproachStairs", loc=(4.0, -2.5, 0.0), rot_z_deg=24.0,
        width_x=7.0, run_y=5.2, rise_z=2.4, steps=12,
        step_mat=pearl_stone, trim_mat=steel_blue, glow_mat=emi_cyan,
    )

    # Crisp sci-fi octagonal pad markings on the VIP sky-pad (Z = +2.45 m)
    bm_p = bmesh.new()
    uv_l = bm_p.loops.layers.uv.verify()
    for vx, vy in ((-15.0, -15.0), (15.0, -15.0), (15.0, 15.0), (-15.0, 15.0)):
        bm_p.verts.new((vx, vy, 0.08))
    bm_p.verts.ensure_lookup_table()
    fp = bm_p.faces.new(bm_p.verts[:4])
    for lp, uvc in zip(fp.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        lp[uv_l].uv = uvc
    pm = bpy.data.meshes.new("VipPadMarkingsV2")
    bm_p.to_mesh(pm)
    bm_p.free()
    pm.materials.append(pad_mat)
    pobj = bpy.data.objects.new("VipPadMarkingsV2", pm)
    pobj.location = (18.5, 14.0, 2.4)
    col.objects.link(pobj)

    # Real Wyvern V4.5 + ALL 5 Deployed Landing Gear GLBs heroically parked & 100% unclipped on the VIP pad!
    wyvern = WyvernLoader()
    wyvern.place(col, loc=(14.5, 16.5, 2.52), yaw_deg=-134.0, scale=1.0, gear_deployed=True, label="WyvernVipPadV2")
    wyvern.place(col, loc=(-14.0, 155.0, 44.0), yaw_deg=118.0, pitch_deg=-6.0, roll_deg=24.0, scale=1.1, gear_deployed=False, label="WyvernCanyonFlightV2")

    # Glass balustrades along upper sky-deck overlooking the canyon + lit 2K UI kiosks & bollards!
    for x in (-32.0, -28.0, -24.0, -20.0, -16.0, -12.0, -8.0, -4.0):
        stamp_mesh(col, mkf_cache["mkf_glass_balustrade_4m"], loc=(x, 14.6, 2.4), rot_deg=(0, 0, 0))
    for x in (-28.0, -24.0, -20.0):
        stamp_mesh(col, mkf_cache["mkf_glass_balustrade_4m"], loc=(x, -3.2, 0.0), rot_deg=(0, 0, 0))
    # Illuminated 2K UI Hologram Ad Pylon & Transit Directory Kiosk rotated to face camera cleanly!
    stamp_mesh(col, mkl_cache["mkl_hologram_ad_pylon_6m"], loc=(-22.0, 8.0, 2.4), rot_deg=(0, 0, 155))
    stamp_mesh(col, mkl_cache["mkl_holo_directory_kiosk"], loc=(-3.8, -9.0, 0.0), rot_deg=(0, 0, 162))
    stamp_mesh(col, mkf_cache["mkf_transit_totem_holo"], loc=(-22.5, -10.0, 0.0), rot_deg=(0, 0, -155))
    stamp_mesh(col, mkf_cache["mkf_street_lamp_arch_4m"], loc=(-18.5, -6.5, 0.0), rot_deg=(0, 0, 0))
    stamp_mesh(col, mkf_cache["mkf_street_lamp_arch_4m"], loc=(0.5, 4.5, 2.4), rot_deg=(0, 0, 90))
    for by in (4.0, 10.0, 16.0, 22.0):
        stamp_mesh(col, mkl_cache["mkl_parking_stanchion_bollard"], loc=(1.6, by, 2.4), rot_deg=(0, 0, 0))
    # Luxury architectural pavilion wall framing the far left edge of the terrace
    for y in (-16.0, -12.0, -8.0, -4.0):
        stamp_mesh(col, var_cache["mk_armor_panel_4m__core_luxury"], loc=(-34.0, y, 0.0), rot_deg=(0, 0, 90))
        stamp_mesh(col, var_cache["mk_ballistic_window_4m__core_luxury"], loc=(-34.0, y, 3.6), rot_deg=(0, 0, 90))
    stamp_mesh(col, var_cache["mk_maint_balcony_4m__core_luxury"], loc=(-32.2, -10.0, 4.0), rot_deg=(0, 0, 90))
    stamp_mesh(col, var_cache["mk_comms_dish_assembly__core_luxury"], loc=(34.0, 28.0, 2.4), rot_deg=(0, 0, -45))

    # Enclosed vertical glass turbolift tower rising seamlessly from the canyon beside the upper sky-deck!
    add_enclosed_glass_turbolift_shaft(
        col, "LuxuryTurboliftShaft", xy=(-29.5, 12.0), z_bottom=-90.0, z_top=44.0,
        frame_mat=steel_blue, glass_mat=mc6_mats["mc6_glass_clear"], rail_glow_mat=emi_cyan,
        cab_mesh=mkl_cache["mkl_glass_elevator_car_4m"], cab_zs=[2.4, 22.0, -24.0], rot_z_deg=90.0,
    )

    # UNIFIED CORUSCANT MEGASPIRES (100% in-memory multi-slot `megacity_v6` + `mer_concord_spire_540m`!)
    # ZERO striped brick windows — genuine sculpted pearl cladding, blue-steel ribs, champagne gold & glass!
    spires = [
        # Left Grand Canyon Wall (X = -86 .. -170 m)
        (mc6_cache["mc6_cornice_pilaster_slim_145m"], (-90.0, 102.0, -90.0), (0, 0, 15), 1.18),
        (mc6_cache["mc6_aspire_loop_arch_420m"],      (-118.0, 215.0, -170.0), (0, 0, 18), 1.12),
        (mc6_cache["mc6_arcology_biodome_96m"],       (-148.0, 142.0, -28.0), (0, 0, 0), 1.10),
        (mc6_cache["mc6_corporate_ziggurat_440m"],    (-165.0, 365.0, -175.0), (0, 0, 10), 1.22),
        (mc6_cache["mc6_airfoil_blade_310m"],         (-88.0, 465.0, -140.0), (0, 0, 16), 1.28),
        # Right Grand Canyon Wall (X = +126 .. +190 m — clean sightline past the VIP Wyvern!)
        (mc6_cache["mc6_cornice_pilaster_tower_175m"], (126.0, 178.0, -96.0), (0, 0, -24), 1.20),
        (mc6_cache["mc6_corporate_ziggurat_440m"],     (154.0, 305.0, -170.0), (0, 0, -16), 1.12),
        (mc6_cache["mc6_hooded_slate_slab_155m"],      (184.0, 215.0, -92.0), (0, 0, -10), 1.22),
        (mc6_cache["mc6_airfoil_blade_310m"],          (118.0, 410.0, -140.0), (0, 0, -20), 1.24),
        (mc6_cache["mc6_aspire_loop_arch_420m"],       (172.0, 520.0, -170.0), (0, 0, -8), 1.28),
        # Iconic Central Horizon Senate Concord Spire (540 m!) + flanking blades!
        (spire_hero_mesh,                              (-4.0, 580.0, -180.0), (0, 0, 20), 1.15),
        (mc6_cache["mc6_bevel_hood_monolith_130m"],    (-62.0, 320.0, -110.0), (0, 0, 32), 1.16),
        (mc6_cache["mc6_airfoil_blade_310m"],          (58.0, 510.0, -150.0), (0, 0, -10), 1.18),
        # Aerospace pinnacle spire needles
        (orb_cache["orb3_comms_sensor_needle_90m"],    (-118.0, 215.0, 278.0), (0, 0, 0), 1.0),
    ]
    for mesh, loc, rot, sc in spires:
        stamp_mesh(col, mesh, loc=loc, rot_deg=rot, scale=sc, ground_z=True)

    # ANCHORED Tower-to-Tower Skybridges (BOTH ends embedded deeply inside flanking towers — ZERO floating ends!)
    # Left wall at Y=175..220 is X=-118, right wall at Y=178 is X=+126 -> span_x=270 embeds +15m inside BOTH towers!
    add_anchored_skybridge(
        col, "SkybridgeHighAnchored", loc=(4.0, 198.0, 72.0), rot_z_deg=-6.0,
        span_x=280.0, width_y=11.0, height_z=8.2,
        frame_mat=mc6_mats["mc6_pearl_trim"], glass_mat=mc6_mats["mc6_glass_curtain"], glow_mat=emi_gold,
    )
    add_anchored_skybridge(
        col, "SkybridgeMidAnchored", loc=(18.0, 168.0, 22.0), rot_z_deg=24.0,
        span_x=268.0, width_y=9.5, height_z=7.2,
        frame_mat=steel_blue, glass_mat=mc6_mats["mc6_glass_atrium"], glow_mat=emi_cyan,
    )
    add_anchored_skybridge(
        col, "SkybridgeLowerViaduct", loc=(8.0, 235.0, -48.0), rot_z_deg=-4.0,
        span_x=295.0, width_y=12.0, height_z=7.6,
        frame_mat=mc6_mats["mc6_slate_armor"], glass_mat=mc6_mats["mc6_glass_curtain"], glow_mat=emi_gold,
        is_highway_viaduct=True,
    )

    # Deep lower urban crust + warm golden atmospheric chasm haze!
    abyss_mat = mc6_mats["mc6_concrete_dark"]
    add_grooved_pbr_deck(col, "DeepCanyonCrustV2", loc=(0.0, 340.0, -195.0), size=(1200.0, 1200.0, 12.0), mat=abyss_mat, tile_m=32.0)
    add_volume_box(col, "CanyonAbyssHazeV2", loc=(0.0, 310.0, -110.0), size=(900.0, 860.0, 180.0), density=0.0022, color=(0.95, 0.78, 0.58), anisotropy=0.72, noise_scale=0.012)

    # Graceful Sweeping Horizontal & Diagonal Sky-Traffic Rivers (sculpted micro-speeders + fine tapered streaks!)
    add_traffic_sky_lanes(col, [
        {"start": (-260, 132, 34),  "ctrl": (0, 148, 36),  "end": (260, 162, 38),  "count": 44, "spread_xy": 8.0,  "spread_z": 1.8, "inbound": True,  "streak_scale": 1.15, "radius_scale": 0.88},
        {"start": (260, 178, 52),   "ctrl": (0, 164, 54),  "end": (-260, 152, 50), "count": 42, "spread_xy": 8.0,  "spread_z": 1.8, "inbound": False, "streak_scale": 1.15, "radius_scale": 0.88},
        {"start": (-260, 250, 96),  "ctrl": (0, 266, 102), "end": (260, 276, 98),  "count": 40, "spread_xy": 12.0, "spread_z": 2.6, "inbound": True,  "streak_scale": 1.30, "radius_scale": 0.90},
        {"start": (260, 290, 118),  "ctrl": (0, 304, 122), "end": (-260, 315, 116),"count": 38, "spread_xy": 12.0, "spread_z": 2.6, "inbound": False, "streak_scale": 1.30, "radius_scale": 0.90},
        {"start": (-200, 142, -16), "ctrl": (0, 168, -14), "end": (220, 192, -12), "count": 48, "spread_xy": 14.0, "spread_z": 3.0, "inbound": True,  "streak_scale": 1.05, "radius_scale": 0.85},
        {"start": (220, 215, -58),  "ctrl": (0, 232, -55), "end": (-200, 245, -60),"count": 48, "spread_xy": 16.0, "spread_z": 4.0, "inbound": False, "streak_scale": 1.05, "radius_scale": 0.85},
    ], seed=212)

    add_light(col, "PromenadeWarmBounce", "AREA", (-10.0, -8.0, 7.0), energy=1150.0, color=(1.00, 0.80, 0.52), rot_deg=(0, 0, 0), size=12.0)
    add_light(col, "VipPadKeyAccent", "AREA", (24.0, -2.0, 12.0), energy=1750.0, color=(1.00, 0.84, 0.62), rot_deg=(36, 0, 34), size=14.0)
    add_light(col, "GoldenRimSunFill", "SUN", (0, 0, 0), energy=2.4, color=(1.00, 0.78, 0.48), rot_deg=(78.0, 0.0, 56.0), angle_deg=1.4)

    make_camera(col, "CamLuxuryV3", loc=(-14.5, -26.5, 4.9), target=(8.5, 94.0, 17.5), lens_mm=21.0, clip_end=3500.0)

    out_path = os.path.join(OUT_DIR, "ecu_v3_2_luxury_sky_heights.jpg")
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return out_path


# ===========================================================================
# SHOT 3: ecu_v2_3_midlevel_avenue_shops_and_lifts.jpg
# Dense Mid-Level Street Canyon (Z=+140m): Continuous 4-lane paved avenue, raised curbed
# sidewalks, crosswalks, densely packed lit ground-floor shopfronts & kiosks, branching
# alleys, stairs up to mezzanine walkways, elevated highway viaducts & glass turbolift tower!
# ===========================================================================
def render_shot_3_midlevel_avenue(samples: int) -> str:
    col = reset_scene()
    scene = bpy.context.scene
    configure_cycles(scene, samples=samples, width=1600, height=900, exposure=-0.22)

    # High-altitude blue sky slot slicing down between kilometer-tall canyon spires
    world = bpy.data.worlds.new("MidCivicSkyV2")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    w_out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.26
    sky = nt.nodes.new("ShaderNodeTexSky")
    for _st in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA"):
        try:
            sky.sky_type = _st
            break
        except TypeError:
            continue
    sky.sun_disc = True
    sky.sun_elevation = math.radians(38.0)
    sky.sun_rotation = math.radians(-34.0)
    if hasattr(sky, "air_density"):
        sky.air_density = 1.6
    if hasattr(sky, "aerosol_density"):
        sky.aerosol_density = 1.8
    elif hasattr(sky, "dust_density"):
        sky.dust_density = 1.8
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

    # IN-MEMORY Multi-Slot PBR Builders (ZERO stripped GLBs, ZERO striped bricks!)
    mc6_mats = build_coruscant_mc6_materials(twilight=False)
    mc6_cache = build_mc6_subset(mc6_mats, [
        "mc6_cornice_pilaster_tower_175m",
        "mc6_airfoil_blade_310m",
        "mc6_aspire_loop_arch_420m",
        "mc6_hooded_slate_slab_155m",
    ])
    st2_mats = st2.build_starport_town_v2_materials("frontier_civic")
    st2_cache = build_st2_subset(st2_mats, [
        "st2_arcade_townhouse_wide_20m",
        "st2_arcade_townhouse_narrow_12m",
        "st2_trade_guildhall_32m",
        "st2_control_tower_monolith_36m",
    ])
    mkl_mats = mkl.build_theme_materials("megacity_vesper")
    mkl_cache = mkl.build_living_civic_cache(mkl_mats, part_ids=[
        "mkl_holo_directory_kiosk",
        "mkl_hologram_ad_pylon_6m",
        "mkl_vending_dispenser_unit",
        "mkl_glass_elevator_car_4m",
        "mkl_crosswalk_beacon_post",
        "mkl_street_drain_curb_4m",
        "mkl_recycling_compactor_bin",
        "mkl_parking_stanchion_bollard",
        "mkl_holo_coffee_table",
    ], verbose=False)
    mkf_mats = mkf.build_theme_materials("megacity_vesper")
    mkf_cache = mkf.build_micro_kit_frontier_cache(mkf_mats, part_ids=[
        "mkf_street_kiosk_counter_4m",
        "mkf_transit_totem_holo",
        "mkf_street_lamp_arch_4m",
        "mkf_glass_balustrade_4m",
        "mkf_awning_membrane_civic_4m",
        "mkf_neon_blade_sign_unit",
        "mkf_strapped_cargo_cluster",
        "mkf_padded_booth_table_4m",
    ], verbose=False)
    mac_cache = build_macro_subset(["mac_flared_mega_buttress_32m", "mac_battered_arcology_wall_28m"])

    # Scanned PBR Urban Road, Curbed Sidewalk & Shopfront Materials
    asphalt_mat = pbr.get_layered_material("EcuCiv_Asphalt", "asphalt_pad", tint=(0.18, 0.20, 0.23), climate="none", wealth=0.72, wear=0.36, uv_scale=0.22, triplanar=True, rough_bias=-0.10)
    sidewalk_mat = pbr.get_layered_material("EcuCiv_Sidewalk", "concrete_brutalist", tint=(0.56, 0.58, 0.62), climate="none", wealth=0.80, wear=0.24, uv_scale=0.18, triplanar=True, rough_bias=-0.06)
    curb_mat = pbr.get_layered_material("EcuCiv_Curb", "concrete_brutalist", tint=(0.34, 0.37, 0.42), climate="none", wealth=0.76, wear=0.30, uv_scale=0.24, triplanar=True)
    line_white = pbr.get_layered_material("EcuCiv_LineWhite", "painted_steel", tint=(0.86, 0.88, 0.90), climate="none", wealth=0.78, wear=0.32, metallic_override=0.05)
    line_amber = pbr.get_emissive_material("EcuCiv_LineAmber", (1.00, 0.68, 0.16), strength=3.0)
    shop_warm = make_shop_window_material("EcuCiv_ShopWarm", (0.10, 0.12, 0.14), (1.00, 0.72, 0.34), strength=1.55)
    shop_cyan = make_shop_window_material("EcuCiv_ShopCyan", (0.08, 0.14, 0.18), (0.24, 0.84, 1.00), strength=1.45)
    fascia_amber = pbr.get_emissive_material("EcuCiv_FasciaAmber", (1.00, 0.72, 0.28), strength=3.2)
    frame_dark = mc6_mats["mc6_slate_armor"]
    steel_trim = mc6_mats["mc6_steel_blue"]
    emi_cyan = mc6_mats["mc6_emi_cyan"]
    emi_gold = mc6_mats["mc6_emi_gold"]

    # 1. REAL Continuous 4-Lane Paved Boulevard + Raised Curbed Sidewalks + Crosswalks + Side-Alley Gaps!
    add_urban_boulevard_street(
        col, "MidLevelGrandBoulevard",
        y_start=-12.0, y_end=150.0, z_road=0.0,
        road_width=13.5, sidewalk_width=5.4,
        asphalt_mat=asphalt_mat, sidewalk_mat=sidewalk_mat, curb_mat=curb_mat,
        line_white_mat=line_white, line_amber_mat=line_amber,
        crosswalk_ys=[13.0, 48.0, 86.0],
        alley_gaps_left=[(29.0, 35.0), (66.0, 72.0)],
        alley_gaps_right=[(27.0, 33.0), (64.0, 70.0)],
    )

    # Elevated Mezzanine Pedestrian Walkways (Z = +7.2 m) along BOTH sides of the boulevard!
    add_grooved_pbr_deck(col, "MezzWalkwayLeft", loc=(-12.6, 54.0, 7.2), size=(5.6, 118.0, 1.1), mat=sidewalk_mat, seam_mat=steel_trim, tile_m=4.0)
    add_grooved_pbr_deck(col, "MezzWalkwayRight", loc=(12.6, 54.0, 7.2), size=(5.6, 118.0, 1.1), mat=sidewalk_mat, seam_mat=steel_trim, tile_m=4.0)

    # Sleek Open-Stringer Sloped Public Stairs climbing cleanly from BOTH sidewalks up to Mezzanine Walkways!
    add_ceremonial_stair_flight(
        col, "SidewalkStairLeft", loc=(-10.2, 22.0, 0.24), rot_z_deg=0.0,
        width_x=2.2, run_y=10.8, rise_z=6.96, steps=24,
        step_mat=sidewalk_mat, trim_mat=steel_trim, glow_mat=emi_cyan, open_stringer=True,
    )
    add_ceremonial_stair_flight(
        col, "SidewalkStairRight", loc=(10.2, 41.0, 0.24), rot_z_deg=180.0,
        width_x=2.2, run_y=10.8, rise_z=6.96, steps=24,
        step_mat=sidewalk_mat, trim_mat=steel_trim, glow_mat=emi_gold, open_stringer=True,
    )

    # 2. DENSE Ground-Floor Lit Commercial Shopfronts lining BOTH sidewalks (with realistic glazed interior breakup!)
    add_lit_shopfront_row(
        col, "ShopfrontsLeft", x_front=-12.2,
        y_positions=[7.0, 13.5, 20.0, 25.6, 39.0, 45.5, 52.0, 58.5, 76.0, 82.5],
        z_base=0.24, facing_dir=1.0,
        frame_mat=frame_dark, glass_warm_mat=shop_warm, glass_cyan_mat=shop_cyan,
        awning_mat=steel_trim, trim_mat=mc6_mats["mc6_brushed_champagne"], fascia_glow_mat=fascia_amber,
    )
    add_lit_shopfront_row(
        col, "ShopfrontsRight", x_front=12.2,
        y_positions=[6.0, 12.5, 19.0, 24.4, 37.5, 44.0, 50.5, 57.0, 74.5, 81.0],
        z_base=0.24, facing_dir=-1.0,
        frame_mat=frame_dark, glass_warm_mat=shop_warm, glass_cyan_mat=shop_cyan,
        awning_mat=steel_trim, trim_mat=mc6_mats["mc6_brushed_champagne"], fascia_glow_mat=fascia_amber,
    )

    # 3. Multi-Storey Commercial Arcades & Soaring Unified Megastructures Framing the Canyon!
    # Left & Right building blocks leave dark branching side-alley gaps at Y=29..35 and Y=64..72!
    civic_macro = [
        (st2_cache["st2_arcade_townhouse_wide_20m"],   (-20.5, 14.0, 0.24), (0, 0, -90), 1.0),
        (st2_cache["st2_trade_guildhall_32m"],         (-23.0, 50.0, 0.24), (0, 0, -90), 1.0),
        (st2_cache["st2_arcade_townhouse_narrow_12m"], (-20.0, 80.0, 0.24), (0, 0, -90), 1.0),
        (st2_cache["st2_arcade_townhouse_wide_20m"],   (20.5, 13.0, 0.24),  (0, 0, 90),  1.0),
        (st2_cache["st2_control_tower_monolith_36m"],  (22.5, 48.0, 0.24),  (0, 0, 90),  1.0),
        (st2_cache["st2_arcade_townhouse_wide_20m"],   (20.5, 82.0, 0.24),  (0, 0, 90),  1.0),
        (mac_cache["mac_flared_mega_buttress_32m"],    (-38.0, 44.0, -8.0), (0, 0, -90), 1.55),
        (mac_cache["mac_flared_mega_buttress_32m"],    (38.0, 46.0, -8.0),  (0, 0, 90),  1.55),
        (mac_cache["mac_battered_arcology_wall_28m"],  (-46.0, 96.0, -10.0),(0, 0, -90), 1.75),
        (mac_cache["mac_battered_arcology_wall_28m"],  (46.0, 98.0, -10.0), (0, 0, 90),  1.75),
        # Unified multi-slot `megacity_v6` sky-towers soaring above the street canyon (ZERO brick stripes!)
        (mc6_cache["mc6_cornice_pilaster_tower_175m"], (-46.0, 165.0, -45.0), (0, 0, 12), 1.18),
        (mc6_cache["mc6_hooded_slate_slab_155m"],      (48.0, 172.0, -45.0),  (0, 0, -14), 1.18),
        (mc6_cache["mc6_airfoil_blade_310m"],          (34.0, 235.0, -65.0),  (0, 0, -12), 1.15),
        (mc6_cache["mc6_aspire_loop_arch_420m"],       (-6.0, 295.0, -80.0),  (0, 0, 0),   1.12),
    ]
    for mesh, loc, rot, sc in civic_macro:
        stamp_mesh(col, mesh, loc=loc, rot_deg=rot, scale=sc, ground_z=True)

    # 4. Glazed Pedestrian Overpass (Z=+10.4 m) + Stacked Multi-Lane Elevated Highway Viaducts Overhead!
    add_anchored_skybridge(
        col, "PedestrianOverpassNear", loc=(0.0, 32.0, 11.4), rot_z_deg=0.0,
        span_x=44.0, width_y=5.4, height_z=4.0,
        frame_mat=steel_trim, glass_mat=mc6_mats["mc6_glass_atrium"], glow_mat=emi_cyan,
    )
    add_anchored_skybridge(
        col, "ElevatedHighwayMid", loc=(0.0, 62.0, 22.5), rot_z_deg=0.0,
        span_x=78.0, width_y=9.0, height_z=5.4,
        frame_mat=frame_dark, glass_mat=mc6_mats["mc6_glass_curtain"], glow_mat=emi_gold,
        is_highway_viaduct=True,
    )
    add_anchored_skybridge(
        col, "ElevatedHighwayFar", loc=(0.0, 104.0, 38.0), rot_z_deg=4.0,
        span_x=108.0, width_y=10.5, height_z=6.2,
        frame_mat=steel_trim, glass_mat=mc6_mats["mc6_glass_curtain"], glow_mat=emi_cyan,
        is_highway_viaduct=True,
    )

    # 5. Tall Enclosed Vertical Glass Express Turbolift Shafts framed cleanly in open sightlines!
    add_enclosed_glass_turbolift_shaft(
        col, "MidCivicTurboliftTowerL", xy=(-10.8, 37.0), z_bottom=0.0, z_top=74.0,
        frame_mat=steel_trim, glass_mat=mc6_mats["mc6_glass_clear"], rail_glow_mat=emi_cyan,
        cab_mesh=mkl_cache["mkl_glass_elevator_car_4m"], cab_zs=[0.4, 15.2, 32.0], rot_z_deg=90.0,
    )
    add_enclosed_glass_turbolift_shaft(
        col, "MidCivicTurboliftTowerR", xy=(11.2, 28.5), z_bottom=0.0, z_top=74.0,
        frame_mat=steel_trim, glass_mat=mc6_mats["mc6_glass_clear"], rail_glow_mat=emi_gold,
        cab_mesh=mkl_cache["mkl_glass_elevator_car_4m"], cab_zs=[5.2, 21.5], rot_z_deg=-90.0,
    )

    # 6. Bustling Street-Level Sidewalk Kiosks, Crosswalk Beacons, Streetlamps & Glass Balustrades (ZERO foliage spam!)
    sidewalk_props = [
        (mkl_cache["mkl_crosswalk_beacon_post"],    (-7.3, 10.5, 0.24), (0, 0, 90)),
        (mkl_cache["mkl_crosswalk_beacon_post"],    (7.3,  10.5, 0.24), (0, 0, -90)),
        (mkl_cache["mkl_crosswalk_beacon_post"],    (-7.3, 45.5, 0.24), (0, 0, 90)),
        (mkl_cache["mkl_crosswalk_beacon_post"],    (7.3,  45.5, 0.24), (0, 0, -90)),
        (mkf_cache["mkf_street_kiosk_counter_4m"],  (-10.4, 16.0, 0.24), (0, 0, -90)),
        (mkf_cache["mkf_street_kiosk_counter_4m"],  (10.4,  19.5, 0.24), (0, 0, 90)),
        (mkl_cache["mkl_hologram_ad_pylon_6m"],     (8.4,   15.5, 0.24), (0, 0, 150)),
        (mkl_cache["mkl_holo_directory_kiosk"],     (-8.5,  14.5, 0.24), (0, 0, -155)),
        (mkl_cache["mkl_vending_dispenser_unit"],   (11.0,  11.0, 0.24), (0, 0, 90)),
        (mkl_cache["mkl_vending_dispenser_unit"],   (11.0,  13.4, 0.24), (0, 0, 90)),
        (mkf_cache["mkf_transit_totem_holo"],       (-8.4,  38.0, 0.24), (0, 0, -160)),
        (mkl_cache["mkl_recycling_compactor_bin"],  (8.2,   8.0,  0.24), (0, 0, 110)),
        (mkf_cache["mkf_neon_blade_sign_unit"],     (-11.4, 18.0, 4.4),  (0, 0, 0)),
        (mkf_cache["mkf_neon_blade_sign_unit"],     (11.4,  21.5, 4.4),  (0, 0, 180)),
        (mkf_cache["mkf_neon_blade_sign_unit"],     (-11.4, 41.0, 4.6),  (0, 0, 0)),
        (mkf_cache["mkf_neon_blade_sign_unit"],     (11.4,  44.0, 4.6),  (0, 0, 180)),
    ]
    for y_lamp in (17.5, 36.0, 56.0, 76.0):
        sidewalk_props.append((mkf_cache["mkf_street_lamp_arch_4m"], (-7.8, y_lamp, 0.24), (0, 0, -90)))
        sidewalk_props.append((mkf_cache["mkf_street_lamp_arch_4m"], (7.8,  y_lamp, 0.24), (0, 0, 90)))
    for y_bal in (10.0, 14.0, 18.0, 22.0, 26.0, 38.0, 42.0, 46.0):
        sidewalk_props.append((mkf_cache["mkf_glass_balustrade_4m"], (-9.8, y_bal, 7.2), (0, 0, 90)))
        sidewalk_props.append((mkf_cache["mkf_glass_balustrade_4m"], (9.8,  y_bal, 7.2), (0, 0, -90)))
    for bx in (-7.2, 7.2):
        for by in (7.0, 19.0, 25.0, 41.0):
            sidewalk_props.append((mkl_cache["mkl_parking_stanchion_bollard"], (bx, by, 0.24), (0, 0, 0)))
    for mesh, loc, rot in sidewalk_props:
        stamp_mesh(col, mesh, loc=loc, rot_deg=rot, scale=1.0, ground_z=True)

    # Crisp Illuminated `scifi_signage_atlas` Overhead Billboards (ZERO railing clipping!)
    add_framed_billboard(col, "BillboardTransitV3", loc=(0.0, 29.1, 11.4), rot_deg=(0, 0, 0), width=10.6, height=3.4, crop_key="sector_transit", frame_mat=frame_dark, emissive_strength=6.8)
    add_framed_billboard(col, "BillboardAirlockV3", loc=(0.0, 57.2, 22.8), rot_deg=(0, 0, 0), width=14.0, height=4.4, crop_key="airlock", frame_mat=frame_dark, emissive_strength=7.2)
    add_framed_billboard(col, "BillboardHangarV3", loc=(11.6, 20.0, 10.6), rot_deg=(0, 0, -68), width=5.2, height=1.8, crop_key="hangar_bay", frame_mat=frame_dark, emissive_strength=6.0)
    add_framed_billboard(col, "BillboardDeepCoreV3", loc=(-11.6, 20.0, 10.6), rot_deg=(0, 0, 68), width=5.2, height=1.8, crop_key="deep_core", frame_mat=frame_dark, emissive_strength=6.2)

    # 7. SCULPTED FUTURISTIC GROUND HOVER-CABS & CIVILIAN TRANSPORT SPEEDERS ON THE BOULEVARD!
    cab_yellow = pbr.get_layered_material("Ecu3_HoverCabGold", "painted_steel", tint=(0.88, 0.56, 0.08), climate="none", wealth=0.88, wear=0.18, rough_bias=-0.22, metallic_override=0.35)
    cab_pearl = pbr.get_layered_material("Ecu3_HoverPearl", "painted_steel", tint=(0.76, 0.80, 0.86), climate="none", wealth=0.94, wear=0.10, rough_bias=-0.26, metallic_override=0.52)
    cab_cobalt = pbr.get_layered_material("Ecu3_HoverCobalt", "painted_steel", tint=(0.14, 0.30, 0.54), climate="none", wealth=0.86, wear=0.16, rough_bias=-0.22, metallic_override=0.55)
    cab_chassis = pbr.get_layered_material("Ecu3_HoverChassis", "brushed_titanium", tint=(0.11, 0.13, 0.17), climate="none", wealth=0.80, wear=0.28, metallic_override=0.85)
    cab_glass = pbr.get_glass_material("Ecu3_HoverCanopy", tint=(0.06, 0.12, 0.18), roughness=0.04, ior=1.52)
    cab_head = pbr.get_emissive_material("Ecu3_HoverHead", (1.00, 0.90, 0.72), strength=18.0)
    cab_tail = pbr.get_emissive_material("Ecu3_HoverTail", (1.00, 0.14, 0.05), strength=20.0)
    cab_rep = pbr.get_emissive_material("Ecu3_HoverRepulsor", (0.18, 0.88, 1.00), strength=14.0)

    # Outbound right lane (+Y away from camera) & inbound left lane (-Y toward camera), hovering 0.42m above asphalt!
    hover_fleet = [
        ("HoverCabHero",       (3.15,  19.8, 0.44),   2.0, cab_yellow, True,  1.00),
        ("HoverSedanInbound",  (-3.25, 25.5, 0.42), 178.0, cab_pearl,  False, 0.98),
        ("HoverExecutiveMid",  (3.30,  38.5, 0.46),  -1.0, cab_pearl,  False, 1.02),
        ("HoverCabInboundMid", (-3.10, 50.0, 0.44), 181.0, cab_yellow, True,  1.00),
        ("HoverCourierFar",    (3.25,  64.0, 0.45),   0.0, cab_cobalt, False, 1.04),
        ("HoverSpeederFar",    (-3.20, 79.0, 0.44), 180.0, cab_cobalt, False, 1.00),
    ]
    for vname, vloc, vyaw, vmat, vtaxi, vsc in hover_fleet:
        add_coruscant_hover_vehicle(
            col, vname, loc=vloc, yaw_deg=vyaw,
            body_mat=vmat, chassis_mat=cab_chassis, glass_mat=cab_glass,
            headlight_mat=cab_head, taillight_mat=cab_tail, repulsor_mat=cab_rep,
            is_taxi=vtaxi, scale=vsc,
        )
    # Subtle repulsor-lift pavement reflections & taillight spill under the two nearest hover-cabs!
    add_light(col, "CabHeroRepulsorGlow", "POINT", (3.15, 19.8, 0.32), energy=95.0, color=(0.18, 0.88, 1.00), size=0.8)
    add_light(col, "CabHeroTailSpill",    "POINT", (3.15, 17.2, 0.85), energy=65.0, color=(1.00, 0.16, 0.06), size=0.6)
    add_light(col, "SedanInRepulsorGlow", "POINT", (-3.25, 25.5, 0.32), energy=90.0, color=(0.18, 0.88, 1.00), size=0.8)
    add_light(col, "SedanInHeadSpill",    "SPOT",  (-3.25, 23.0, 0.85), energy=650.0, color=(1.00, 0.90, 0.72), rot_deg=(78.0, 0.0, 180.0), size=0.5, spot_deg=48.0, spot_blend=0.5)

    # 8. RICH LIVED-IN SIDEWALK LIFE: Benches, Lit Outdoor Café Tables & Delivery Cargo Crates!
    cafe_wood = pbr.get_layered_material("Ecu3_CafeWarmTrim", "painted_steel", tint=(0.48, 0.34, 0.22), climate="none", wealth=0.84, wear=0.18, rough_bias=-0.08, metallic_override=0.22)
    cafe_warm_lamp = pbr.get_emissive_material("Ecu3_CafeLantern", (1.00, 0.76, 0.34), strength=9.5)
    add_civic_sidewalk_life(
        col, "MidBoulevardSidewalkLife",
        bench_locs=[
            (-8.5,  8.8,  0.24,   0.0),
            (8.5,   9.6,  0.24, 180.0),
            (-8.6, 22.8,  0.24,   0.0),
            (8.6,  23.2,  0.24, 180.0),
            (-8.6, 40.2,  0.24,   0.0),
            (8.6,  41.0,  0.24, 180.0),
        ],
        cafe_locs=[
            (-10.5, 11.4, 0.24),
            (-10.5, 13.4, 0.24),
            (10.5,  14.8, 0.24),
            (10.5,  17.2, 0.24),
            (-10.4, 37.5, 0.24),
            (10.4,  38.2, 0.24),
        ],
        stone_mat=curb_mat, metal_mat=steel_trim, wood_mat=cafe_wood,
        warm_glow_mat=cafe_warm_lamp, cyan_glow_mat=emi_cyan,
    )
    # Delivery cargo crate clusters & outdoor booth/table micro-props near shopfronts and side-alley entries
    lived_in_props = [
        (mkf_cache["mkf_strapped_cargo_cluster"], (-10.6, 27.2, 0.24), (0, 0, 18)),
        (mkf_cache["mkf_strapped_cargo_cluster"], (10.6,  25.6, 0.24), (0, 0, -24)),
        (mkf_cache["mkf_strapped_cargo_cluster"], (-10.2, 35.8, 0.24), (0, 0, 82)),
        (mkl_cache["mkl_holo_coffee_table"],      (-10.2,  7.4, 0.24), (0, 0, 0)),
        (mkf_cache["mkf_padded_booth_table_4m"],  (10.8,   6.4, 0.24), (0, 0, 90)),
    ]
    for mesh, loc, rot in lived_in_props:
        stamp_mesh(col, mesh, loc=loc, rot_deg=rot, scale=0.88, ground_z=True)

    # Subtle Distant Sculpted Sky-Lane Streams Overhead (viaduct lanes + high skyscraper canyon traffic — ZERO bare road ticks!)
    add_traffic_sky_lanes(col, [
        {"start": (-120, 62, 25.5), "end": (120, 62, 25.5), "count": 26, "spread_xy": 3.5, "spread_z": 0.4, "inbound": True,  "streak_scale": 0.85, "radius_scale": 0.85},
        {"start": (120, 104, 41.5), "end": (-120, 104, 41.5), "count": 30, "spread_xy": 4.2, "spread_z": 0.5, "inbound": False, "streak_scale": 0.95, "radius_scale": 0.85},
        {"start": (-140, 148, 62.0), "ctrl": (0, 156, 65.0), "end": (140, 150, 62.0), "count": 24, "spread_xy": 6.0, "spread_z": 1.6, "inbound": True,  "streak_scale": 1.05, "radius_scale": 0.80},
        {"start": (150, 188, 86.0), "ctrl": (0, 194, 88.0), "end": (-150, 186, 86.0), "count": 26, "spread_xy": 7.0, "spread_z": 2.0, "inbound": False, "streak_scale": 1.15, "radius_scale": 0.82},
    ], seed=313)

    # Soaring golden sunshaft slicing diagonally across the shaded commercial avenue + warm shopfront & café bounce!
    add_light(col, "AvenueSunShaft", "SUN", (0, 0, 0), energy=6.8, color=(1.00, 0.88, 0.66), rot_deg=(46.0, 16.0, -34.0), angle_deg=0.9)
    add_light(col, "LeftShopsWarm", "AREA", (-9.5, 16.0, 3.2), energy=750.0, color=(1.00, 0.74, 0.36), rot_deg=(0, 82, 0), size=7.0)
    add_light(col, "RightShopsCyan", "AREA", (9.5, 18.0, 3.2), energy=650.0, color=(0.30, 0.86, 1.00), rot_deg=(0, -82, 0), size=7.0)
    add_light(col, "TurboliftGlow", "POINT", (-10.0, 40.0, 8.0), energy=1200.0, color=(0.24, 0.88, 1.00), size=2.2)

    add_volume_box(col, "AvenueSunMist", loc=(0.0, 72.0, 26.0), size=(90.0, 150.0, 62.0), density=0.0018, color=(0.86, 0.90, 0.96), anisotropy=0.72, noise_scale=0.025)

    make_camera(col, "CamMidAvenueV3", loc=(-2.2, 0.2, 2.3), target=(0.8, 46.0, 7.6), lens_mm=22.0, clip_end=2500.0)

    out_path = os.path.join(OUT_DIR, "ecu_v3_3_midlevel_avenue_shops_and_lifts.jpg")
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return out_path


# ===========================================================================
# SHOT 4: ecu_v2_4_seedy_underworld_alley_labyrinth.jpg
# Seedy Neon Underworld (Z=0m): Wet reflective streets & stepped alleys, crowded lit
# cantina & black-market stalls, dense `industrial_heavy` & `frontier_salvage` pipes,
# elevated catwalks + stairs, crisp unobstructed neon signs & sunken Wyvern smuggler bay!
# ===========================================================================
def render_shot_4_underworld(samples: int) -> str:
    col = reset_scene()
    scene = bpy.context.scene
    configure_cycles(scene, samples=samples, width=1600, height=900, exposure=0.18)

    world = bpy.data.worlds.new("UnderworldNightV2")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    w_out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.012, 0.020, 0.042, 1.0)
    bg.inputs["Strength"].default_value = 0.28
    nt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

    # IN-MEMORY Multi-Slot Builders for Shanty, Industrial Foundry, Frontier Props & Cultural Variants!
    sh3_mats = sh3.build_sh3_materials("frontier_arid", twilight=True)
    sh3_cache = build_sh3_subset(sh3_mats, [
        "sh3_cantina_vault_shell_16m",
        "sh3_bazaar_canopy_vault_12m",
        "sh3_cliff_terrace_bazaar_16m",
        "sh3_gantry_repair_arch_16m",
        "sh3_canyon_suspension_bridge_24m",
        "sh3_water_cistern_silo_14m",
        "sh3_salvage_derrick_crane_38m",
    ])
    indc_mats = indc.build_indc_materials("smog_dusk")
    indc_cache = build_indc_subset(indc_mats, [
        "indc_battered_wing_monolith_150m",
        "indc_exhaust_spire_tower_240m",
        "indc_heavy_transit_viaduct_64m",
    ])
    mkf_mats = mkf.build_theme_materials("shanty_frontier")
    mkf_cache = mkf.build_micro_kit_frontier_cache(mkf_mats, part_ids=[
        "mkf_street_kiosk_counter_4m",
        "mkf_cantina_bar_module_4m",
        "mkf_padded_booth_table_4m",
        "mkf_catenary_awning_4m",
        "mkf_neon_blade_sign_unit",
        "mkf_strapped_cargo_cluster",
        "mkf_cable_reel_and_hoses",
        "mkf_water_cistern_pod",
        "mkf_holo_bounty_jukebox",
        "mkf_storm_drain_curb_4m",
    ], verbose=False)
    var_cache = build_variant_subset([
        "mk_pipe_bundle_4m__industrial_heavy",
        "mk_pipe_bundle_4m__frontier_salvage",
        "mk_hvac_louver_bay_4m__industrial_heavy",
        "mk_catwalk_grate_4m__frontier_salvage",
        "mk_catwalk_grate_4m__industrial_heavy",
        "mk_stair_flight_4m__frontier_salvage",
        "mk_armor_panel_4m__frontier_salvage",
        "mk_warren_truss_4m__industrial_heavy",
        "mk_floodlight_bank__frontier_salvage",
        "mk_floodlight_bank__industrial_heavy",
    ])

    # Rain-Slicked Wet Reflective Asphalt Street w/ Puddle Mirror Mask + Gritty Curbed Sidewalks!
    wet_asphalt = pbr.get_layered_material("EcuUnd2_WetAsphalt", "asphalt_pad", tint=(0.13, 0.15, 0.19), climate="none", wealth=0.16, wear=0.84, uv_scale=0.22, triplanar=True, rough_bias=-0.42, metallic_override=0.18, bump_strength=0.45)
    wf_nt = wet_asphalt.node_tree
    bsdf_nodes = [n for n in wf_nt.nodes if n.type == "BSDF_PRINCIPLED"]
    if bsdf_nodes:
        wbsdf = bsdf_nodes[0]
        tc_p = wf_nt.nodes.new("ShaderNodeTexCoord")
        n_p = wf_nt.nodes.new("ShaderNodeTexNoise")
        n_p.inputs["Scale"].default_value = 0.22
        n_p.inputs["Detail"].default_value = 6.0
        n_p.inputs["Roughness"].default_value = 0.55
        wf_nt.links.new(tc_p.outputs["Object"], n_p.inputs["Vector"])
        r_p = wf_nt.nodes.new("ShaderNodeMapRange")
        r_p.inputs["From Min"].default_value = 0.36
        r_p.inputs["From Max"].default_value = 0.58
        r_p.inputs["To Min"].default_value = 0.025
        r_p.inputs["To Max"].default_value = 0.48
        wf_nt.links.new(n_p.outputs["Fac"], r_p.inputs["Value"])
        wf_nt.links.new(r_p.outputs["Result"], wbsdf.inputs["Roughness"])

    gritty_walk = pbr.get_layered_material("EcuUnd2_Sidewalk", "concrete_brutalist", tint=(0.20, 0.22, 0.26), climate="none", wealth=0.20, wear=0.86, uv_scale=0.24, triplanar=True, rough_bias=-0.22)
    rust_steel = pbr.get_layered_material("EcuUnd2_Rust", "corrugated_rust", tint=(0.30, 0.22, 0.18), climate="none", wealth=0.18, wear=0.88, uv_scale=0.30, triplanar=True, metallic_override=0.65)
    dark_steel = pbr.get_layered_material("EcuUnd2_DarkSteel", "brushed_titanium", tint=(0.11, 0.13, 0.17), climate="none", wealth=0.20, wear=0.84, uv_scale=0.40, triplanar=True, rough_bias=-0.18, metallic_override=0.84)
    grate_mat = pbr.get_layered_material("EcuUnd2_Grate", "rusty_grate", tint=(0.24, 0.26, 0.30), climate="none", wealth=0.22, wear=0.82, uv_scale=0.45, triplanar=True, metallic_override=0.80)
    warn_amber = pbr.get_emissive_material("EcuUnd2_WarnAmber", (1.00, 0.56, 0.12), strength=5.0)
    neon_warm = make_shop_window_material("EcuUnd2_ShopWarm", (0.08, 0.06, 0.05), (1.00, 0.52, 0.12), strength=2.2)
    neon_cyan = make_shop_window_material("EcuUnd2_ShopCyan", (0.05, 0.10, 0.14), (0.14, 0.88, 1.00), strength=2.0)
    fascia_neon = pbr.get_emissive_material("EcuUnd2_FasciaNeon", (1.00, 0.42, 0.14), strength=4.2)

    # Real Wet Underworld Street with Raised Gritty Sidewalks + Branching Side Alleys (Y=18..22) leading to Smuggler Pit!
    add_urban_boulevard_street(
        col, "UnderworldWetStreet",
        y_start=-6.0, y_end=58.0, z_road=0.0,
        road_width=8.8, sidewalk_width=3.6,
        asphalt_mat=wet_asphalt, sidewalk_mat=gritty_walk, curb_mat=grate_mat,
        line_white_mat=grate_mat, line_amber_mat=warn_amber,
        crosswalk_ys=[],
        alley_gaps_left=[(18.0, 22.5), (30.0, 56.0)],
        alley_gaps_right=[(17.5, 22.0), (30.0, 56.0)],
    )
    # Recessed iron drainage grate strip down the center of the wet street
    add_grooved_pbr_deck(col, "CenterDrainGrate", loc=(0.0, 16.0, 0.03), size=(0.95, 36.0, 0.06), mat=grate_mat, tile_m=2.0)

    # Overhead Megastructure Sub-Deck Canopy framing an Open Vertical Air-Shaft Well right over the Smuggler Pit (Y=28..52)!
    add_grooved_pbr_deck(col, "OverheadCanopyNearV2", loc=(0.0, 9.0, 22.0), size=(90.0, 34.0, 5.0), mat=rust_steel, tile_m=8.0)
    add_grooved_pbr_deck(col, "OverheadCanopyFarV2", loc=(0.0, 78.0, 28.0), size=(115.0, 54.0, 6.0), mat=rust_steel, tile_m=8.0)
    add_grooved_pbr_deck(col, "OverheadCanopyLeftV2", loc=(-34.0, 40.0, 25.0), size=(42.0, 36.0, 5.0), mat=rust_steel, tile_m=8.0)
    add_grooved_pbr_deck(col, "OverheadCanopyRightV2", loc=(34.0, 40.0, 25.0), size=(42.0, 36.0, 5.0), mat=rust_steel, tile_m=8.0)

    # Gritty Smoked-Glass Tavern & Black-Market Shopfronts tucked beneath the rusted arcades (ZERO blown-out white boxes!)
    add_lit_shopfront_row(
        col, "UnderworldCantinaFrontsL", x_front=-8.2,
        y_positions=[7.5, 13.5, 25.5], z_base=0.24, facing_dir=1.0,
        frame_mat=rust_steel, glass_warm_mat=neon_warm, glass_cyan_mat=neon_cyan,
        awning_mat=dark_steel, trim_mat=grate_mat, shop_width_y=4.8, shop_height_z=3.6, fascia_glow_mat=fascia_neon,
    )
    add_lit_shopfront_row(
        col, "UnderworldMarketFrontsR", x_front=8.2,
        y_positions=[8.0, 14.0, 25.5], z_base=0.24, facing_dir=-1.0,
        frame_mat=rust_steel, glass_warm_mat=neon_cyan, glass_cyan_mat=neon_warm,
        awning_mat=dark_steel, trim_mat=grate_mat, shop_width_y=4.8, shop_height_z=3.6, fascia_glow_mat=fascia_neon,
    )

    # Multi-slot Shanty + Industrial Foundry Canyon Walls!
    under_macro = [
        (sh3_cache["sh3_cantina_vault_shell_16m"],     (-14.5, 12.0, 0.24), (0, 0, -90), 1.0),
        (sh3_cache["sh3_bazaar_canopy_vault_12m"],     (14.0,  11.5, 0.24), (0, 0, 90),  1.0),
        (sh3_cache["sh3_cliff_terrace_bazaar_16m"],    (-16.5, 29.0, 0.24), (0, 0, -90), 1.0),
        (sh3_cache["sh3_gantry_repair_arch_16m"],      (16.0,  28.5, 0.24), (0, 0, 90),  1.0),
        # Raised +1.40 m (Z=11.20) so ZERO foreground catenary festoon wire crosses MAG-LOCK DECK!
        (sh3_cache["sh3_canyon_suspension_bridge_24m"],(0.0,   20.5, 11.20),(0, 0, 0),   1.05),
        (sh3_cache["sh3_water_cistern_silo_14m"],      (-18.5, 46.0, 0.0),  (0, 0, 30),  1.0),
        (sh3_cache["sh3_salvage_derrick_crane_38m"],   (19.0,  45.0, 0.0),  (0, 0, 135), 0.92),
        (indc_cache["indc_battered_wing_monolith_150m"],(-34.0, 74.0, -6.0),(0, 0, -10), 0.72),
        (indc_cache["indc_exhaust_spire_tower_240m"],   (34.0,  78.0, -6.0),(0, 0, 14),  0.65),
        (indc_cache["indc_heavy_transit_viaduct_64m"],  (0.0,   15.0, 16.5),(0, 0, 0),   0.80),
    ]
    for mesh, loc, rot, sc in under_macro:
        stamp_mesh(col, mesh, loc=loc, rot_deg=rot, scale=sc, ground_z=True)

    # Recessed Smuggler Docking Pit Pad + Stepped Concrete Apron Rim + Real Wyvern V4.5!
    smug_pad_mat = pbr.make_scifi_pad_material("EcuUnd2_SmugPad", climate="none", wealth=0.22)
    bm_sp = bmesh.new()
    uv_sp = bm_sp.loops.layers.uv.verify()
    for vx, vy in ((-12.0, -12.0), (12.0, -12.0), (12.0, 12.0), (-12.0, 12.0)):
        bm_sp.verts.new((vx, vy, 0.06))
    bm_sp.verts.ensure_lookup_table()
    sfp = bm_sp.faces.new(bm_sp.verts[:4])
    for lp, uvc in zip(sfp.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        lp[uv_sp].uv = uvc
    spm = bpy.data.meshes.new("SmugglerPitPadV2")
    bm_sp.to_mesh(spm)
    bm_sp.free()
    spm.materials.append(smug_pad_mat)
    spobj = bpy.data.objects.new("SmugglerPitPadV2", spm)
    spobj.location = (0.6, 39.5, 0.0)
    col.objects.link(spobj)

    wyvern = WyvernLoader()
    wyvern.place(col, loc=(0.6, 39.5, 0.10), yaw_deg=-148.0, scale=0.94, gear_deployed=True, label="WyvernSmugglerPitV2")

    # Stepped Alley Ramp & Dense `industrial_heavy` / `frontier_salvage` Pipework + Market Stalls!
    under_props = [
        (var_cache["mk_pipe_bundle_4m__industrial_heavy"],  (-6.8, 7.5,  4.4), (0, 0, 90)),
        (var_cache["mk_pipe_bundle_4m__frontier_salvage"],  (-6.8, 12.0, 4.4), (0, 0, 90)),
        (var_cache["mk_pipe_bundle_4m__industrial_heavy"],  (6.8,  9.0,  4.6), (0, 0, -90)),
        (var_cache["mk_pipe_bundle_4m__frontier_salvage"],  (6.8,  13.5, 4.6), (0, 0, -90)),
        (var_cache["mk_hvac_louver_bay_4m__industrial_heavy"], (7.6, 16.0, 1.8), (0, 0, -90)),
        (var_cache["mk_catwalk_grate_4m__frontier_salvage"],(-6.6, 17.5, 5.2), (0, 0, 90)),
        (var_cache["mk_catwalk_grate_4m__industrial_heavy"],(6.6,  18.5, 5.4), (0, 0, -90)),
        (var_cache["mk_stair_flight_4m__frontier_salvage"], (8.2,  24.0, 0.24), (0, 0, 180)),
        (var_cache["mk_stair_flight_4m__frontier_salvage"], (-8.2, 23.0, 0.24), (0, 0, 0)),
        (var_cache["mk_warren_truss_4m__industrial_heavy"], (0.0,  13.5, 9.0), (0, 0, 0)),
        (var_cache["mk_floodlight_bank__frontier_salvage"], (-6.8, 27.0, 6.4), (0, 0, -55)),
        (var_cache["mk_floodlight_bank__industrial_heavy"], (6.8,  29.0, 6.6), (0, 0, 140)),
        (mkf_cache["mkf_street_kiosk_counter_4m"],          (6.2,  10.8, 0.24), (0, 0, 90)),
        (mkf_cache["mkf_cantina_bar_module_4m"],            (-6.2, 12.5, 0.24), (0, 0, -90)),
        (mkf_cache["mkf_padded_booth_table_4m"],            (-6.2, 7.6,  0.24), (0, 0, -90)),
        (mkf_cache["mkf_catenary_awning_4m"],               (-5.4, 12.5, 3.4), (0, 0, -90)),
        (mkf_cache["mkf_catenary_awning_4m"],               (5.4,  10.8, 3.4), (0, 0, 90)),
        (mkf_cache["mkf_neon_blade_sign_unit"],             (-5.6, 10.2, 3.8), (0, 0, 0)),
        (mkf_cache["mkf_neon_blade_sign_unit"],             (5.6,  13.8, 3.8), (0, 0, 180)),
        (mkf_cache["mkf_strapped_cargo_cluster"],           (-5.4, 16.0, 0.24), (0, 0, 25)),
        (mkf_cache["mkf_cable_reel_and_hoses"],             (5.2,  7.6,  0.24), (0, 0, -35)),
        (mkf_cache["mkf_holo_bounty_jukebox"],              (-5.8, 15.2, 0.24), (0, 0, -75)),
        (mkf_cache["mkf_water_cistern_pod"],                (-9.2, 28.0, 0.0), (0, 0, 0)),
    ]
    for mesh, loc, rot in under_props:
        stamp_mesh(col, mesh, loc=loc, rot_deg=rot, scale=1.0, ground_z=True)

    # Unobstructed, Cleanly Spaced Crisp Neon Signage (ZERO catenary wire crossing MAG-LOCK DECK!)
    add_framed_billboard(col, "NeonDeepCoreV3", loc=(-6.2, 11.2, 5.4), rot_deg=(0, 0, -56), width=4.4, height=1.5, crop_key="deep_core", frame_mat=dark_steel, emissive_strength=9.5, tint=(1.0, 0.72, 0.22))
    add_framed_billboard(col, "NeonHighVoltV3", loc=(6.2,  12.6, 5.6), rot_deg=(0, 0, 56),  width=4.4, height=1.5, crop_key="high_voltage", frame_mat=dark_steel, emissive_strength=9.8, tint=(0.20, 0.94, 1.0))
    add_framed_billboard(col, "NeonRestrictedV3", loc=(-5.8, 22.8, 6.8), rot_deg=(0, 0, -24), width=4.8, height=1.6, crop_key="restricted", frame_mat=dark_steel, emissive_strength=10.2, tint=(1.0, 0.16, 0.56))
    add_framed_billboard(col, "NeonMaglockV3", loc=(0.0,  22.5, 10.25), rot_deg=(0, 0, 0), width=8.2, height=2.1, crop_key="maglock_deck", frame_mat=dark_steel, emissive_strength=9.2, tint=(1.0, 0.65, 0.18))
    add_framed_billboard(col, "NeonChevronV3", loc=(0.0,  22.5, 8.55),  rot_deg=(0, 0, 0), width=10.2, height=0.72, crop_key="chevrons", frame_mat=dark_steel, emissive_strength=8.0, tint=(0.24, 0.94, 1.0))
    add_framed_billboard(col, "NeonTransitV3", loc=(7.6,  24.2, 6.4), rot_deg=(0, 0, 44), width=4.6, height=1.5, crop_key="sector_transit", frame_mat=dark_steel, emissive_strength=9.2, tint=(0.18, 0.88, 1.0))

    # Dramatic Vertical Air-Shaft Beam illuminating the Wyvern V4.5 + Warm Cantina/Kiosk Spill Lights!
    add_light(col, "AirShaftSkyBeamV3", "SPOT", (0.6, 39.5, 48.0), energy=220000.0, color=(0.56, 0.82, 1.00), rot_deg=(0.0, 0.0, 0.0), size=3.4, spot_deg=34.0, spot_blend=0.42)
    add_light(col, "WyvernRimAmberV3", "SPOT", (-12.0, 33.0, 9.5), energy=24000.0, color=(1.00, 0.58, 0.18), rot_deg=(62.0, 0.0, -52.0), size=2.0, spot_deg=48.0, spot_blend=0.5)
    add_light(col, "CantinaInteriorGlow", "AREA", (-5.4, 12.0, 2.6), energy=1250.0, color=(1.00, 0.50, 0.12), rot_deg=(0, 76, 0), size=4.2)
    add_light(col, "CantinaBoothGlow", "POINT", (-5.2, 7.6, 2.2), energy=550.0, color=(1.00, 0.56, 0.16), size=1.2)
    add_light(col, "KioskCyanGlow", "AREA", (5.4, 11.2, 3.0), energy=1250.0, color=(0.14, 0.90, 1.00), rot_deg=(0, -76, 0), size=4.2)
    add_light(col, "AlleyMagentaGlow", "POINT", (-4.6, 21.5, 6.0), energy=1650.0, color=(1.00, 0.14, 0.58), size=1.4)
    add_light(col, "PitCyanRimV3", "POINT", (9.2, 37.5, 4.4), energy=2800.0, color=(0.18, 0.88, 1.00), size=1.8)

    add_traffic_sky_lanes(col, [
        {"start": (-22, 46, 21), "end": (24, 52, 22), "count": 10, "spread_xy": 3.5, "spread_z": 1.6, "inbound": True, "streak_scale": 0.72, "radius_scale": 0.85},
    ], seed=414)

    add_volume_box(col, "UnderworldSteamHazeV3", loc=(0.0, 32.0, 14.0), size=(58.0, 84.0, 34.0), density=0.0054, color=(0.56, 0.72, 0.90), anisotropy=0.74, noise_scale=0.055)

    make_camera(col, "CamUnderworldV3", loc=(-0.2, -1.6, 2.1), target=(0.6, 39.5, 4.4), lens_mm=22.0, clip_end=500.0)

    out_path = os.path.join(OUT_DIR, "ecu_v3_4_seedy_underworld_alley_labyrinth.jpg")
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return out_path


# ===========================================================================
# SHOT 5 (PHASE 3 ARCHITECTURAL OVERHAUL!): ecu_v3_5_vertical_canyon_strata_cutaway.jpg
# Dramatic 500 m-Deep Continuous Illuminated Coruscant Urban Canyon Revealing
# ALL 4 STRATA Simultaneously — ZERO bare canyon slabs, ZERO plain grey cubes!
# Rich multi-tier clad canyon walls (buttresses, 35m catwalks, window bands,
# pipes/vents, blast bays, holo-sign blades) & detailed weathered Stratum 0 rooftops!
# ===========================================================================
def render_shot_5_vertical_canyon(samples: int) -> str:
    col = reset_scene()
    scene = bpy.context.scene
    configure_cycles(scene, samples=samples, width=1600, height=900, exposure=-0.10)

    # Low raking cross-canyon golden sunset sky: top spires blaze in gold while deep canyon drops into rich shadow!
    world = bpy.data.worlds.new("CanyonStrataSkyV3")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    w_out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.28
    sky = nt.nodes.new("ShaderNodeTexSky")
    for _st in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA"):
        try:
            sky.sky_type = _st
            break
        except TypeError:
            continue
    sky.sun_disc = True
    sky.sun_elevation = math.radians(10.5)
    sky.sun_rotation = math.radians(88.0)  # Perpendicular cross-canyon -> casts real deep shadow into lower strata!
    if hasattr(sky, "altitude"):
        sky.altitude = 2400.0
    if hasattr(sky, "air_density"):
        sky.air_density = 1.5
    if hasattr(sky, "aerosol_density"):
        sky.aerosol_density = 2.1
    elif hasattr(sky, "dust_density"):
        sky.dust_density = 2.1
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

    # IN-MEMORY Multi-Slot Builders across ALL 9 hyper-detailed architectural kits (ZERO bare slabs!)
    mc6_mats = build_coruscant_mc6_materials(twilight=False)
    mer_mats = build_coruscant_mer_materials(mc6_mats, twilight=False)
    indc_mats = indc.build_indc_materials("smog_dusk")
    st2_mats = st2.build_starport_town_v2_materials("frontier_civic")
    sh3_mats = sh3.build_sh3_materials("frontier_arid", twilight=True)
    rf3_mats = rf3.build_refinery_v3_materials("megarefinery")
    cg1_mats = cg1.build_cargo_hub_v1_materials("harbor_port")
    orb_mats = orb3.build_orb3_materials("core_aerospace")

    mc6_cache = build_mc6_subset(mc6_mats, [
        "mc6_aspire_loop_arch_420m",
        "mc6_corporate_ziggurat_440m",
        "mc6_airfoil_blade_310m",
        "mc6_cornice_pilaster_tower_175m",
        "mc6_cornice_pilaster_slim_145m",
        "mc6_hooded_slate_slab_155m",
        "mc6_bevel_hood_monolith_130m",
        "mc6_curved_louver_wing_92m",
        "mc6_double_wide_civic_plaza_hall_72m",
    ])
    spire_hero_obj = mlk.build_concord_spire_540m(mer_mats, collection=None)
    spire_hero_mesh = spire_hero_obj.data
    spire_hero_mesh.use_fake_user = True
    bpy.data.objects.remove(spire_hero_obj, do_unlink=True)

    mac_cache = build_macro_subset([
        "mac_diagrid_exoskeleton_24m",
        "mac_recessed_hangar_canyon_20m",
        "mac_double_deck_skyvault_24m",
        "mac_stepped_cantilever_spine_24m",
        "mac_battered_arcology_wall_28m",
        "mac_flared_mega_buttress_32m",
        "mac_cantilever_skyprow_16m",
        "mac_cascading_terrace_podium_16m",
    ], theme="megacity_vesper")

    indc_cache = build_indc_subset(indc_mats, [
        "indc_battered_wing_monolith_150m",
        "indc_split_foundry_tower_310m",
        "indc_exhaust_spire_tower_240m",
        "indc_stepped_workers_block_96m",
        "indc_perimeter_blast_seawall_64m",
    ])
    rf3_cache = build_rf3_subset(rf3_mats, [
        "rf3_smelter_bastion_96m",
        "rf3_cryo_tank_monolith_32m",
        "rf3_plasma_bore_headframe_56m",
        "rf3_straddle_gantry_crane_42m",
        "rf3_container_stack_block_16m",
    ])
    cg1_cache = build_cg1_subset(cg1_mats, [
        "cg1_cantilever_port_crane_48m",
        "cg1_automated_container_vault_44m",
        "cg1_freight_dispatch_tower_38m",
        "cg1_iso_freight_pod_cluster_16m",
    ])
    orb_cache = build_orb3_subset(orb_mats, [
        "orb3_cantilever_docking_arm_80m",
        "orb3_radial_spoke_truss_140m",
        "orb3_fuel_depot_pod_48m",
    ])
    st2_cache = build_st2_subset(st2_mats, [
        "st2_arcade_townhouse_wide_20m",
        "st2_trade_guildhall_32m",
        "st2_control_tower_monolith_36m",
    ])
    sh3_cache = build_sh3_subset(sh3_mats, [
        "sh3_cantina_vault_shell_16m",
        "sh3_bazaar_canopy_vault_12m",
        "sh3_cliff_terrace_bazaar_16m",
        "sh3_gantry_repair_arch_16m",
        "sh3_water_cistern_silo_14m",
        "sh3_canyon_suspension_bridge_24m",
        "sh3_salvage_derrick_crane_38m",
        "sh3_hull_rib_arch_24m",
        "sh3_windcatcher_adobe_tower_16m",
        "sh3_crashed_nacelle_hab_16m",
    ])
    mkl_mats = mkl.build_theme_materials("megacity_vesper")
    mkl_cache = mkl.build_living_civic_cache(mkl_mats, part_ids=[
        "mkl_glass_elevator_car_4m",
        "mkl_rooftop_hvac_chiller_4m",
        "mkl_transformer_substation_4m",
    ], verbose=False)
    mkf_mats = mkf.build_theme_materials("megacity_vesper")
    mkf_cache = mkf.build_micro_kit_frontier_cache(mkf_mats, part_ids=[
        "mkf_glass_balustrade_4m",
    ], verbose=False)
    var_cache = build_variant_subset([
        "mk_pipe_bundle_4m__industrial_heavy",
        "mk_hvac_louver_bay_4m__industrial_heavy",
        "mk_warren_truss_4m__industrial_heavy",
        "mk_warren_truss_4m__core_luxury",
        "mk_maint_balcony_4m__core_luxury",
        "mk_armor_panel_4m__industrial_heavy",
        "mk_floodlight_bank__industrial_heavy",
    ])

    # Rich Stratified Materials
    pearl_deck = mc6_mats["mc6_concrete_light"]
    steel_blue = mc6_mats["mc6_steel_blue"]
    slate_dark = mc6_mats["mc6_slate_armor"]
    gunmetal = mc6_mats["mc6_gunmetal_mech"]
    gold_trim = mc6_mats["mc6_brushed_champagne"]
    cliff_dark = pbr.get_layered_material("Canyon3_CliffDark", "concrete_brutalist", tint=(0.11, 0.13, 0.17), climate="none", wealth=0.25, wear=0.80, uv_scale=0.14, triplanar=True)
    ind_rust = pbr.get_layered_material("Canyon3_IndRust", "corrugated_rust", tint=(0.24, 0.17, 0.14), climate="none", wealth=0.20, wear=0.85, uv_scale=0.24, triplanar=True, metallic_override=0.65)
    wet_abyss = pbr.get_layered_material("Canyon3_AbyssFloor", "asphalt_pad", tint=(0.05, 0.07, 0.10), climate="none", wealth=0.18, wear=0.85, uv_scale=0.16, triplanar=True, rough_bias=-0.38, metallic_override=0.24)
    emi_gold = pbr.get_emissive_material("Canyon3_EmiGold", (1.00, 0.68, 0.22), strength=12.0)
    emi_amber = pbr.get_emissive_material("Canyon3_EmiAmber", (1.00, 0.42, 0.08), strength=18.0)
    emi_cyan = pbr.get_emissive_material("Canyon3_EmiCyan", (0.14, 0.90, 1.00), strength=15.0)
    emi_magenta = pbr.get_emissive_material("Canyon3_EmiMagenta", (1.00, 0.14, 0.56), strength=16.5)
    civic_glow_strip = make_shop_window_material("Canyon3_CivicStrip", (0.08, 0.12, 0.16), (1.00, 0.76, 0.36), strength=3.4)
    # Multi-storey glowing office/residential & industrial canyon wall window materials (ZERO flat neon ribbons!)
    win_civic_band = make_canyon_window_band_material("Canyon3_OfficeWindows", (0.04, 0.06, 0.10), (1.00, 0.80, 0.44), (0.48, 0.86, 1.00), strength=3.6, floor_scale=0.38)
    win_ind_band = make_canyon_window_band_material("Canyon3_IndWindows", (0.06, 0.05, 0.05), (1.00, 0.50, 0.12), (0.30, 0.72, 0.85), strength=3.2, floor_scale=0.42)
    win_under_band = make_canyon_window_band_material("Canyon3_UnderWindows", (0.04, 0.05, 0.07), (1.00, 0.54, 0.16), (0.16, 0.88, 1.00), strength=4.2, floor_scale=0.55)

    # =========================================================================
    # CONTINUOUS PLANETARY MEGA-CRUST BACKING + FULL ARCHITECTURAL WALL CLADDING
    # (100% ZERO SKY VOID + ZERO BARE SMOOTH CANYON SLABS!)
    # =========================================================================
    # Colossal continuous bedrock floor spanning 1800 x 1800 m at Z = 0 m
    add_grooved_pbr_deck(col, "S0_PlanetBedrockFloor", loc=(0.0, 380.0, 0.0), size=(1800.0, 1800.0, 12.0), mat=wet_abyss, tile_m=32.0)
    # Structural light-blocking outer cliff bulkheads (recessed cleanly BEHIND our rich architectural wall relief!)
    add_grooved_pbr_deck(col, "MegaCliffWallLeft",  loc=(-245.0, 320.0, 278.0), size=(260.0, 1100.0, 300.0), mat=cliff_dark, tile_m=0.0)
    add_grooved_pbr_deck(col, "MegaCliffWallRight", loc=(245.0,  320.0, 278.0), size=(260.0, 1100.0, 300.0), mat=cliff_dark, tile_m=0.0)
    add_grooved_pbr_deck(col, "S1_StepLedgeLeft",   loc=(-105.0, 290.0, 96.0),  size=(62.0,  820.0, 106.0), mat=cliff_dark, seam_mat=ind_rust, tile_m=24.0)
    add_grooved_pbr_deck(col, "S1_StepLedgeRight",  loc=(105.0,  290.0, 96.0),  size=(62.0,  820.0, 106.0), mat=cliff_dark, seam_mat=ind_rust, tile_m=24.0)
    add_grooved_pbr_deck(col, "S2_CivicLedgeLeft",  loc=(-108.0, 290.0, 158.0), size=(58.0,  820.0, 12.0),  mat=slate_dark, seam_mat=emi_cyan, tile_m=20.0)
    add_grooved_pbr_deck(col, "S2_CivicLedgeRight", loc=(108.0,  290.0, 158.0), size=(58.0,  820.0, 12.0),  mat=slate_dark, seam_mat=emi_gold, tile_m=20.0)
    add_grooved_pbr_deck(col, "S3_LuxLedgeLeft",    loc=(-138.0, 300.0, 276.0), size=(92.0,  840.0, 12.0),  mat=pearl_deck, seam_mat=gold_trim, tile_m=14.0)
    add_grooved_pbr_deck(col, "S3_LuxLedgeRight",   loc=(138.0,  300.0, 276.0), size=(92.0,  840.0, 12.0),  mat=pearl_deck, seam_mat=gold_trim, tile_m=14.0)

    # RICH MULTI-TIER ARCHITECTURAL WALL CLADDING OVER EVERY VISIBLE LEFT & RIGHT CANYON FACE (Z = 0..280 m!)
    add_stratified_canyon_wall_architecture(
        col, "CanyonWallCladdingLeft", side=-1.0, y_start=-36.0, y_end=410.0,
        armor_mat=cliff_dark, steel_mat=steel_blue, rib_mat=gunmetal, rust_mat=ind_rust,
        win_civic_mat=win_civic_band, win_ind_mat=win_ind_band,
        emi_amber=emi_amber, emi_cyan=emi_cyan, emi_gold=emi_gold,
        pearl_mat=pearl_deck, glass_mat=mc6_mats["mc6_glass_clear"],
    )
    add_stratified_canyon_wall_architecture(
        col, "CanyonWallCladdingRight", side=1.0, y_start=-36.0, y_end=410.0,
        armor_mat=cliff_dark, steel_mat=steel_blue, rib_mat=gunmetal, rust_mat=ind_rust,
        win_civic_mat=win_civic_band, win_ind_mat=win_ind_band,
        emi_amber=emi_amber, emi_cyan=emi_cyan, emi_gold=emi_gold,
        pearl_mat=pearl_deck, glass_mat=mc6_mats["mc6_glass_clear"],
    )

    # =========================================================================
    # HYPER-DETAILED MODULAR ARCHITECTURAL KIT CANYON WALLS (Z = 0..285 m!)
    # Properly scaled (1.15-1.35x) authentic multi-slot architectural bays —
    # ZERO oversized flat boxes, ZERO solid seawall slabs blocking the S3 promenade!
    # =========================================================================
    # A. Mid-to-Upper Canyon Cliff Facades (Z = 158..264 m): crisp interlocking diagrid, hangar alcoves & curved louver wings!
    wall_kit_seq = [
        mac_cache["mac_diagrid_exoskeleton_24m"],
        mac_cache["mac_recessed_hangar_canyon_20m"],
        mac_cache["mac_double_deck_skyvault_24m"],
        mac_cache["mac_stepped_cantilever_spine_24m"],
    ]
    for idx_y, wy in enumerate(range(14, 340, 32)):
        m_left = wall_kit_seq[idx_y % len(wall_kit_seq)]
        m_right = wall_kit_seq[(idx_y + 2) % len(wall_kit_seq)]
        stamp_mesh(col, m_left,  loc=(-110.0, float(wy), 158.0), rot_deg=(0, 0, -90), scale=1.35, ground_z=True)
        stamp_mesh(col, m_right, loc=(110.0,  float(wy), 158.0), rot_deg=(0, 0,  90), scale=1.35, ground_z=True)
        # Second architectural tier stacked cleanly above (Z = 212..258 m) — crisp diagrid & recessed hangar bays!
        m_top_l = wall_kit_seq[(idx_y + 1) % len(wall_kit_seq)]
        m_top_r = wall_kit_seq[(idx_y + 3) % len(wall_kit_seq)]
        stamp_mesh(col, m_top_l, loc=(-111.0, float(wy + 12), 212.0), rot_deg=(0, 0, -90), scale=1.28, ground_z=True)
        stamp_mesh(col, m_top_r, loc=(111.0,  float(wy + 12), 212.0), rot_deg=(0, 0,  90), scale=1.28, ground_z=True)

    # Sculpted curved louver wings & glazed skyvault arcades clothing the foreground upper flanks (Z = 158..258 m)!
    stamp_mesh(col, mc6_cache["mc6_curved_louver_wing_92m"],         loc=(-116.0, 74.0,  164.0), rot_deg=(0, 0, -90), scale=0.96, ground_z=True)
    stamp_mesh(col, mc6_cache["mc6_curved_louver_wing_92m"],         loc=(116.0,  80.0,  164.0), rot_deg=(0, 0,  90), scale=0.96, ground_z=True)
    stamp_mesh(col, mc6_cache["mc6_double_wide_civic_plaza_hall_72m"],loc=(-118.0, 160.0, 162.0), rot_deg=(0, 0, -90), scale=0.98, ground_z=True)
    stamp_mesh(col, mc6_cache["mc6_double_wide_civic_plaza_hall_72m"],loc=(118.0,  168.0, 162.0), rot_deg=(0, 0,  90), scale=0.98, ground_z=True)

    # B. Upper S3 Luxury Promenade Rim Edge (`Z = 264..285 m`): sculpted cascading sky-terraces, cantilevered skyprows & glass balustrades (NO flat seawalls!)
    for y_prow in (8.0, 56.0, 108.0, 164.0, 224.0, 286.0):
        stamp_mesh(col, mac_cache["mac_cantilever_skyprow_16m"],       loc=(-91.0, y_prow, 260.0), rot_deg=(0, 0, -90), scale=1.18, ground_z=True)
        stamp_mesh(col, mac_cache["mac_cantilever_skyprow_16m"],       loc=(91.0,  y_prow + 14.0, 260.0), rot_deg=(0, 0, 90), scale=1.18, ground_z=True)
        stamp_mesh(col, mac_cache["mac_cascading_terrace_podium_16m"], loc=(-108.0, y_prow + 26.0, 276.0), rot_deg=(0, 0, -90), scale=1.15, ground_z=True)
        stamp_mesh(col, mac_cache["mac_cascading_terrace_podium_16m"], loc=(108.0,  y_prow + 26.0, 276.0), rot_deg=(0, 0,  90), scale=1.15, ground_z=True)

    # C. Cantilevered Orbital Docking Arms & Aerospace Fuel Pods projecting boldly out from the mid-canyon cliffs!
    stamp_mesh(col, orb_cache["orb3_cantilever_docking_arm_80m"], loc=(-80.0, 146.0, 212.0), rot_deg=(0, 0, 0),   scale=0.56, ground_z=True)
    stamp_mesh(col, orb_cache["orb3_cantilever_docking_arm_80m"], loc=(80.0,  218.0, 218.0), rot_deg=(0, 0, 180), scale=0.56, ground_z=True)
    stamp_mesh(col, orb_cache["orb3_fuel_depot_pod_48m"],         loc=(-92.0, 224.0, 108.0), rot_deg=(0, 0, -90), scale=0.82, ground_z=True)
    stamp_mesh(col, orb_cache["orb3_fuel_depot_pod_48m"],         loc=(92.0,  162.0, 108.0), rot_deg=(0, 0,  90), scale=0.82, ground_z=True)

    # D. Dense Micro-Kit Mechanical Greebles (under-overhang warren trusses, pipe manifolds, HVAC chillers, floodlights, sky balustrades)!
    for y_fg in (-6.0, 10.0, 26.0, 42.0, 58.0, 76.0, 96.0, 116.0):
        for sx, rot_z in ((-1.0, -90.0), (1.0, 90.0)):
            stamp_mesh(col, var_cache["mk_warren_truss_4m__core_luxury"],       loc=(sx * 95.0,  y_fg, 256.0), rot_deg=(0, 0, rot_z), scale=2.6, ground_z=True)
            stamp_mesh(col, var_cache["mk_pipe_bundle_4m__industrial_heavy"],   loc=(sx * 102.0, y_fg, 206.0), rot_deg=(0, 0, rot_z), scale=3.0, ground_z=True)
            stamp_mesh(col, var_cache["mk_hvac_louver_bay_4m__industrial_heavy"],loc=(sx * 103.0, y_fg + 8.0, 236.0), rot_deg=(0, 0, rot_z), scale=2.5, ground_z=True)
            stamp_mesh(col, var_cache["mk_maint_balcony_4m__core_luxury"],      loc=(sx * 101.0, y_fg + 4.0, 175.0), rot_deg=(0, 0, rot_z), scale=2.6, ground_z=True)
            stamp_mesh(col, mkl_cache["mkl_rooftop_hvac_chiller_4m"],           loc=(sx * 88.0,  y_fg + 4.0, 158.0), rot_deg=(0, 0, rot_z), scale=2.5, ground_z=True)
            stamp_mesh(col, mkl_cache["mkl_transformer_substation_4m"],         loc=(sx * 82.0,  y_fg + 10.0, 158.0), rot_deg=(0, 0, rot_z), scale=2.3, ground_z=True)
            stamp_mesh(col, var_cache["mk_floodlight_bank__industrial_heavy"],  loc=(sx * 76.0,  y_fg + 6.0, 160.0), rot_deg=(0, 0, rot_z), scale=2.3, ground_z=True)
            stamp_mesh(col, mkf_cache["mkf_glass_balustrade_4m"],               loc=(sx * 90.5,  y_fg, 276.0), rot_deg=(0, 0, rot_z), scale=2.2, ground_z=True)

    # Unobstructed Hanging Cantilevered Holographic Signage Blades projecting cleanly proud of BOTH canyon walls!
    canyon_blades = [
        ("CanyonBladeL_S3", (-86.0,  46.0,  228.0), (0, 0, -24), 18.0, 6.0, "sector_transit", (0.24, 0.90, 1.00), 9.8),
        ("CanyonBladeR_S3", (86.0,   58.0,  226.0), (0, 0,  24), 18.0, 6.0, "hangar_bay",     (1.00, 0.72, 0.24), 9.8),
        ("CanyonBladeL_S2", (-84.0,  94.0,  186.0), (0, 0, -20), 16.0, 5.4, "airlock",        (1.00, 0.76, 0.28), 9.2),
        ("CanyonBladeR_S2", (84.0,   106.0, 184.0), (0, 0,  20), 16.0, 5.4, "maglock_deck",   (0.22, 0.92, 1.00), 9.2),
        ("CanyonBladeL_S1", (-62.0,  92.0,  112.0), (0, 0, -26), 16.0, 5.2, "high_voltage",   (1.00, 0.46, 0.10), 11.2),
        ("CanyonBladeR_S1", (62.0,   112.0, 110.0), (0, 0,  26), 16.0, 5.2, "deep_core",      (1.00, 0.22, 0.56), 11.2),
    ]
    for bname, bloc, brot, bw, bh, bkey, btint, bstr in canyon_blades:
        add_framed_billboard(col, bname, loc=bloc, rot_deg=brot, width=bw, height=bh, crop_key=bkey, frame_mat=slate_dark, emissive_strength=bstr, tint=btint)

    # =========================================================================
    # STRATUM 0 (Z = 0 .. 52 m): HYPER-DETAILED SHANTY/INDUSTRIAL ROOFTOP LABYRINTH & NEON ALLEYS
    # 24+ REAL multi-slot `shanty_v3` + `refinery_v3` + `cargo_hub_v1` modules woven into neon rooftops!
    # =========================================================================
    add_detailed_underworld_rooftops(
        col, "S0_DetailedUnderworldRooftops",
        dark_concrete=cliff_dark, rust_metal=ind_rust, steel_pipe=gunmetal,
        win_neon_mat=win_under_band, emi_cyan=emi_cyan, emi_magenta=emi_magenta, emi_amber=emi_amber,
        seed=505,
    )
    # Dense fleet of real multi-slot `shanty_v3` + `refinery_v3` + `cargo_hub_v1` landmarks across Stratum 0!
    s0_hero_shanties = [
        (sh3_cache["sh3_cantina_vault_shell_16m"],     (-34.0, 96.0,  0.0), (0, 0, 12),  1.45),
        (sh3_cache["sh3_bazaar_canopy_vault_12m"],     (34.0,  104.0, 0.0), (0, 0, -18), 1.50),
        (sh3_cache["sh3_cliff_terrace_bazaar_16m"],    (-46.0, 152.0, 0.0), (0, 0, -90), 1.45),
        (sh3_cache["sh3_gantry_repair_arch_16m"],      (44.0,  162.0, 0.0), (0, 0, 90),  1.50),
        (sh3_cache["sh3_crashed_nacelle_hab_16m"],     (-28.0, 236.0, 0.0), (0, 0, 28),  1.55),
        (sh3_cache["sh3_windcatcher_adobe_tower_16m"], (32.0,  248.0, 0.0), (0, 0, -32), 1.65),
        (sh3_cache["sh3_hull_rib_arch_24m"],           (0.0,   118.0, 0.0), (0, 0, 0),   1.55),
        (sh3_cache["sh3_hull_rib_arch_24m"],           (0.0,   295.0, 0.0), (0, 0, 0),   1.65),
        (sh3_cache["sh3_water_cistern_silo_14m"],      (-22.0, 142.0, 22.0),(0, 0, 35),  1.25),
        (sh3_cache["sh3_water_cistern_silo_14m"],      (26.0,  228.0, 24.0),(0, 0, -25), 1.25),
        (sh3_cache["sh3_salvage_derrick_crane_38m"],   (-48.0, 218.0, 14.0),(0, 0, -50), 1.10),
        (sh3_cache["sh3_salvage_derrick_crane_38m"],   (48.0,  144.0, 14.0),(0, 0, 130), 1.10),
        (sh3_cache["sh3_canyon_suspension_bridge_24m"],(0.0,   162.0, 26.0),(0, 0, 0),   1.85),
        (sh3_cache["sh3_canyon_suspension_bridge_24m"],(0.0,   258.0, 28.0),(0, 0, 6),   1.85),
        (rf3_cache["rf3_container_stack_block_16m"],   (-18.0, 180.0, 14.0),(0, 0, 14),  1.10),
        (rf3_cache["rf3_container_stack_block_16m"],   (22.0,  188.0, 14.0),(0, 0, -14), 1.10),
        (cg1_cache["cg1_iso_freight_pod_cluster_16m"], (-38.0, 272.0, 18.0),(0, 0, 0),   1.20),
        (cg1_cache["cg1_iso_freight_pod_cluster_16m"], (38.0,  290.0, 18.0),(0, 0, 90),  1.20),
    ]
    for mesh, loc, rot, sc in s0_hero_shanties:
        stamp_mesh(col, mesh, loc=loc, rot_deg=rot, scale=sc, ground_z=True)

    # Organic segmented wet neon alley glow pools tucked between underworld blocks (ZERO rigid laser grid lines!)
    for ux, uy0, uy1, em in [
        (-42.0, 60.0,  165.0, emi_cyan),
        (-16.0, 95.0,  190.0, emi_magenta),
        (16.0,  75.0,  175.0, emi_amber),
        (42.0,  120.0, 245.0, emi_cyan),
        (-28.0, 215.0, 330.0, emi_amber),
        (24.0,  220.0, 340.0, emi_magenta),
    ]:
        add_grooved_pbr_deck(col, f"S0_AlleyPool_{ux}_{uy0}", loc=(ux, 0.5 * (uy0 + uy1), 0.55), size=(1.6, uy1 - uy0, 0.35), mat=em, tile_m=0.0)
    # Illuminated underworld smuggler landing pad glowing deep in the chasm center!
    smug_pad = pbr.make_scifi_pad_material("Canyon3_S0SmugPad", climate="none", wealth=0.22)
    add_grooved_pbr_deck(col, "S0_SmugglerPadGlow", loc=(0.0, 205.0, 1.2), size=(26.0, 26.0, 0.8), mat=smug_pad, seam_mat=emi_amber, tile_m=0.0)
    # Glowing lower underworld neon billboards mounted cleanly on the bottom canyon walls (Z = 22..36 m)
    add_framed_billboard(col, "S0_SignL1", loc=(-68.0, 145.0, 26.0), rot_deg=(0, 0, -80), width=24.0, height=7.2, crop_key="deep_core", frame_mat=slate_dark, emissive_strength=15.0, tint=(1.0, 0.18, 0.58))
    add_framed_billboard(col, "S0_SignR1", loc=(68.0,  195.0, 28.0), rot_deg=(0, 0, 80),  width=24.0, height=7.2, crop_key="high_voltage", frame_mat=slate_dark, emissive_strength=15.0, tint=(0.16, 0.94, 1.0))
    add_framed_billboard(col, "S0_SignL2", loc=(-68.0, 275.0, 30.0), rot_deg=(0, 0, -80), width=26.0, height=7.6, crop_key="restricted", frame_mat=slate_dark, emissive_strength=14.0, tint=(1.0, 0.45, 0.12))

    # =========================================================================
    # STRATUM 1 (Z = 54 .. 158 m): HYPER-DETAILED REFINERY, CARGO PORT CRANES & FOUNDRY DECKS!
    # Replaces bare foreground angled slopes with REAL multi-slot `refinery_v3` + `cargo_hub_v1` machinery!
    # =========================================================================
    for vy in (80.0, 135.0, 190.0, 245.0, 300.0, 355.0):
        for sx in (-1.0, 1.0):
            add_grooved_pbr_deck(col, f"S1_FurnaceCore_{sx}_{vy}", loc=(sx * 72.2, vy, 74.0), size=(1.6, 18.0, 5.4), mat=emi_amber, tile_m=0.0)
            for slz in (72.2, 74.0, 75.8):
                add_grooved_pbr_deck(col, f"S1_FurnaceSlat_{sx}_{vy}_{slz}", loc=(sx * 71.0, vy, slz), size=(1.2, 19.2, 0.65), mat=gunmetal, tile_m=0.0)

    # Foreground & Midground Hyper-Detailed Industrial Superstructures (ZERO bare foreground dark slopes!)
    s1_structs = [
        # Foreground Left & Right Industrial Complexes (Y = 10..65 m — packed with real refinery/cargo kit silhouette!)
        (rf3_cache["rf3_smelter_bastion_96m"],            (-104.0, 26.0,  0.0),   (0, 0, -90), 1.48),
        (rf3_cache["rf3_smelter_bastion_96m"],            (104.0,  32.0,  0.0),   (0, 0,  90), 1.48),
        (rf3_cache["rf3_plasma_bore_headframe_56m"],      (-82.0,  34.0,  112.0), (0, 0, -70), 0.95),
        (rf3_cache["rf3_plasma_bore_headframe_56m"],      (82.0,   42.0,  112.0), (0, 0,  70), 0.95),
        (cg1_cache["cg1_cantilever_port_crane_48m"],      (-78.0,  64.0,  140.0), (0, 0, -90), 0.92),
        (cg1_cache["cg1_cantilever_port_crane_48m"],      (78.0,   76.0,  140.0), (0, 0,  90), 0.92),
        (rf3_cache["rf3_cryo_tank_monolith_32m"],         (-88.0,  12.0,  136.0), (0, 0,  15), 1.10),
        (rf3_cache["rf3_cryo_tank_monolith_32m"],         (88.0,   16.0,  136.0), (0, 0, -15), 1.10),
        (cg1_cache["cg1_freight_dispatch_tower_38m"],     (-92.0,  58.0,  142.0), (0, 0, -90), 1.05),
        (cg1_cache["cg1_freight_dispatch_tower_38m"],     (92.0,   64.0,  142.0), (0, 0,  90), 1.05),
        (rf3_cache["rf3_straddle_gantry_crane_42m"],      (-84.0,  118.0, 144.0), (0, 0,  0),  0.88),
        (rf3_cache["rf3_straddle_gantry_crane_42m"],      (84.0,   128.0, 144.0), (0, 0,  0),  0.88),
        (cg1_cache["cg1_automated_container_vault_44m"],  (-96.0,  158.0, 96.0),  (0, 0, -90), 1.15),
        (cg1_cache["cg1_automated_container_vault_44m"],  (96.0,   164.0, 96.0),  (0, 0,  90), 1.15),
        # Lower perimeter blast seawalls along the Stratum 0-1 step face
        (indc_cache["indc_perimeter_blast_seawall_64m"],  (-82.0,  100.0, 0.0),   (0, 0, -90), 1.25),
        (indc_cache["indc_perimeter_blast_seawall_64m"],  (82.0,   108.0, 0.0),   (0, 0,  90), 1.25),
        # Deep midground/far foundry towers rooted at Z = 0 m
        (indc_cache["indc_stepped_workers_block_96m"],    (-108.0, 108.0, 0.0),   (0, 0, -90), 1.25),
        (indc_cache["indc_battered_wing_monolith_150m"],  (-118.0, 215.0, 0.0),   (0, 0, -90), 1.15),
        (indc_cache["indc_exhaust_spire_tower_240m"],     (-132.0, 345.0, 0.0),   (0, 0, -80), 1.05),
        (indc_cache["indc_stepped_workers_block_96m"],    (108.0,  116.0, 0.0),   (0, 0,  90), 1.25),
        (indc_cache["indc_battered_wing_monolith_150m"],  (118.0,  220.0, 0.0),   (0, 0,  90), 1.15),
        (indc_cache["indc_split_foundry_tower_310m"],     (138.0,  355.0, 0.0),   (0, 0,  85), 0.92),
    ]
    for mesh, loc, rot, sc in s1_structs:
        stamp_mesh(col, mesh, loc=loc, rot_deg=rot, scale=sc, ground_z=True)

    # Real `orb3_radial_spoke_truss_140m` aerospace lattice girders underslung cleanly beneath the cross-canyon viaducts!
    stamp_mesh(col, orb_cache["orb3_radial_spoke_truss_140m"], loc=(0.0, 148.0, 62.0),  rot_deg=(0, 0, 0),  scale=(1.42, 0.72, 0.72), ground_z=True)
    stamp_mesh(col, orb_cache["orb3_radial_spoke_truss_140m"], loc=(0.0, 126.0, 152.0), rot_deg=(0, 0, 0),  scale=(1.50, 0.78, 0.72), ground_z=True)
    stamp_mesh(col, orb_cache["orb3_radial_spoke_truss_140m"], loc=(0.0, 232.0, 180.0), rot_deg=(0, 0, 5),  scale=(1.56, 0.78, 0.72), ground_z=True)
    add_anchored_skybridge(col, "S1_FreightBridgeNear", loc=(0.0, 148.0, 76.0),  rot_z_deg=0.0,  span_x=196.0, width_y=12.0, height_z=8.5, frame_mat=ind_rust,   glass_mat=slate_dark, glow_mat=emi_amber, is_highway_viaduct=True)
    add_anchored_skybridge(col, "S1_FreightBridgeFar",  loc=(0.0, 265.0, 106.0), rot_z_deg=-4.0, span_x=204.0, width_y=12.0, height_z=8.2, frame_mat=cliff_dark, glass_mat=slate_dark, glow_mat=emi_amber, is_highway_viaduct=True)

    # =========================================================================
    # STRATUM 2 (Z = 148 .. 255 m): MID-LEVEL COMMERCIAL BOULEVARDS, HIGHWAYS & TURBOLIFTS
    # =========================================================================
    add_grooved_pbr_deck(col, "S2_LitArcadeStripL", loc=(-81.0, 250.0, 168.0), size=(2.0, 560.0, 10.0), mat=civic_glow_strip, tile_m=0.0)
    add_grooved_pbr_deck(col, "S2_LitArcadeStripR", loc=(81.0,  250.0, 168.0), size=(2.0, 560.0, 10.0), mat=civic_glow_strip, tile_m=0.0)
    for sy in (95.0, 145.0, 195.0, 245.0, 295.0, 345.0):
        stamp_mesh(col, st2_cache["st2_arcade_townhouse_wide_20m"], loc=(-92.0, sy, 158.0),       rot_deg=(0, 0, -90), scale=1.25)
        stamp_mesh(col, st2_cache["st2_arcade_townhouse_wide_20m"], loc=(92.0,  sy + 10.0, 158.0), rot_deg=(0, 0, 90),  scale=1.25)
    stamp_mesh(col, st2_cache["st2_trade_guildhall_32m"],       loc=(-96.0, 175.0, 158.0), rot_deg=(0, 0, -90), scale=1.2)
    stamp_mesh(col, st2_cache["st2_control_tower_monolith_36m"], loc=(96.0,  180.0, 158.0), rot_deg=(0, 0, 90),  scale=1.2)

    # Multi-Lane Elevated Mid-Level Highway Viaducts spanning wall-to-wall!
    add_anchored_skybridge(col, "S2_HighwayCrossNear", loc=(0.0, 126.0, 166.0), rot_z_deg=0.0, span_x=210.0, width_y=14.0, height_z=7.4, frame_mat=steel_blue, glass_mat=mc6_mats["mc6_glass_curtain"], glow_mat=emi_cyan, is_highway_viaduct=True)
    add_anchored_skybridge(col, "S2_HighwayCrossMid",  loc=(0.0, 232.0, 194.0), rot_z_deg=5.0, span_x=218.0, width_y=14.0, height_z=7.8, frame_mat=slate_dark, glass_mat=mc6_mats["mc6_glass_curtain"], glow_mat=emi_gold, is_highway_viaduct=True)
    add_framed_billboard(col, "S2_HighwaySignV3", loc=(0.0, 118.8, 168.0), rot_deg=(0, 0, 0), width=28.0, height=7.6, crop_key="sector_transit", frame_mat=slate_dark, emissive_strength=9.5)

    # Twin Continuous 320 m Vertical Glass Express Turbolift Shafts anchored flush to BOTH canyon walls!
    add_enclosed_glass_turbolift_shaft(
        col, "CanyonTurboliftLeftV3", xy=(-78.0, 158.0), z_bottom=0.0, z_top=320.0,
        frame_mat=steel_blue, glass_mat=mc6_mats["mc6_glass_clear"], rail_glow_mat=emi_cyan,
        cab_mesh=mkl_cache["mkl_glass_elevator_car_4m"], cab_zs=[26.0, 112.0, 184.0, 278.0], rot_z_deg=90.0,
    )
    add_enclosed_glass_turbolift_shaft(
        col, "CanyonTurboliftRightV3", xy=(78.0, 192.0), z_bottom=0.0, z_top=320.0,
        frame_mat=steel_blue, glass_mat=mc6_mats["mc6_glass_clear"], rail_glow_mat=emi_gold,
        cab_mesh=mkl_cache["mkl_glass_elevator_car_4m"], cab_zs=[44.0, 148.0, 244.0], rot_z_deg=-90.0,
    )

    # =========================================================================
    # STRATUM 3 (Z = +260 .. +580 m): SUNLIT LUXURY SKY-SPIRES & FAR HORIZON WALL
    # =========================================================================
    s3_spires = [
        # Left Sunlit Luxury Canyon Rim (rooted solidly into Z = 220..250 inside MegaCliffWallLeft!)
        (mc6_cache["mc6_cornice_pilaster_tower_175m"], (-132.0, 118.0, 230.0), (0, 0, 10),  1.25),
        (mc6_cache["mc6_aspire_loop_arch_420m"],       (-162.0, 240.0, 165.0), (0, 0, 14),  1.15),
        (mc6_cache["mc6_airfoil_blade_310m"],          (-138.0, 380.0, 180.0), (0, 0, 8),   1.28),
        (mc6_cache["mc6_corporate_ziggurat_440m"],     (-210.0, 480.0, 60.0),  (0, 0, 6),   1.25),
        # Right Sunlit Luxury Canyon Rim (rooted solidly into MegaCliffWallRight!)
        (mc6_cache["mc6_cornice_pilaster_slim_145m"],  (126.0,  112.0, 240.0), (0, 0, -12), 1.25),
        (mc6_cache["mc6_corporate_ziggurat_440m"],     (185.0,  255.0, 140.0), (0, 0, -14), 1.12),
        (mc6_cache["mc6_hooded_slate_slab_155m"],      (142.0,  375.0, 225.0), (0, 0, -18), 1.30),
        (mc6_cache["mc6_aspire_loop_arch_420m"],       (205.0,  495.0, 80.0),  (0, 0, -10), 1.25),
        # Dense Far-Horizon Megacity Skyline Wall rooted ALL THE WAY DOWN AT Z = 0 m!
        (spire_hero_mesh,                              (0.0,    560.0, 0.0),   (0, 0, 18),  1.12),
        (mc6_cache["mc6_corporate_ziggurat_440m"],     (-115.0, 610.0, 0.0),   (0, 0, 12),  1.20),
        (mc6_cache["mc6_corporate_ziggurat_440m"],     (120.0,  620.0, 0.0),   (0, 0, -12), 1.20),
        (mc6_cache["mc6_aspire_loop_arch_420m"],       (-240.0, 680.0, 0.0),   (0, 0, 8),   1.35),
        (mc6_cache["mc6_aspire_loop_arch_420m"],       (245.0,  690.0, 0.0),   (0, 0, -8),  1.35),
        (mc6_cache["mc6_airfoil_blade_310m"],          (-68.0,  515.0, 0.0),   (0, 0, 14),  1.35),
        (mc6_cache["mc6_airfoil_blade_310m"],          (72.0,   525.0, 0.0),   (0, 0, -14), 1.35),
        (indc_cache["indc_split_foundry_tower_310m"],  (-50.0,  440.0, 0.0),   (0, 0, 0),   0.85),
        (indc_cache["indc_split_foundry_tower_310m"],  (54.0,   450.0, 0.0),   (0, 0, 180), 0.85),
    ]
    for mesh, loc, rot, sc in s3_spires:
        stamp_mesh(col, mesh, loc=loc, rot_deg=rot, scale=sc, ground_z=True)

    # Soaring Sunlit Luxury Glass Skybridge spanning cleanly across the top canyon rim at Z = +296 m!
    add_anchored_skybridge(col, "S3_LuxurySkybridgeTop", loc=(0.0, 188.0, 296.0), rot_z_deg=-4.0, span_x=290.0, width_y=12.0, height_z=9.0, frame_mat=mc6_mats["mc6_pearl_trim"], glass_mat=mc6_mats["mc6_glass_atrium"], glow_mat=emi_gold)
    add_anchored_skybridge(col, "S3_LuxurySkybridgeFar", loc=(0.0, 325.0, 324.0), rot_z_deg=5.0,  span_x=310.0, width_y=13.0, height_z=9.4, frame_mat=steel_blue, glass_mat=mc6_mats["mc6_glass_curtain"], glow_mat=emi_cyan)

    # Hero Wyvern V4.5 banking gracefully through the sunlit-to-shadow chasm + distant wingman!
    wyvern = WyvernLoader()
    wyvern.place(col, loc=(14.0, 88.0, 214.0), yaw_deg=114.0, pitch_deg=-18.0, roll_deg=-26.0, scale=1.0, gear_deployed=False, label="WyvernCanyonDiveV3")
    wyvern.place(col, loc=(-20.0, 185.0, 130.0), yaw_deg=72.0, pitch_deg=-10.0, roll_deg=18.0, scale=0.88, gear_deployed=False, label="WyvernMidStratumV3")

    # Multi-Altitude Sculpted Traffic Rivers across ALL 4 STRATA (fine tapered trails, ZERO fat white sticks!)
    add_traffic_sky_lanes(col, [
        {"start": (-220, 126, 170), "end": (220, 126, 170), "count": 44, "spread_xy": 4.2, "spread_z": 0.5, "inbound": True,  "streak_scale": 1.0, "radius_scale": 0.85},
        {"start": (220, 232, 198),  "end": (-220, 232, 198),"count": 44, "spread_xy": 4.2, "spread_z": 0.5, "inbound": False, "streak_scale": 1.0, "radius_scale": 0.85},
        {"start": (-240, 250, 336), "ctrl": (0, 265, 340),  "end": (240, 276, 338), "count": 42, "spread_xy": 12.0, "spread_z": 3.0, "inbound": True,  "streak_scale": 1.3, "radius_scale": 0.90},
        {"start": (240, 165, 256),  "ctrl": (0, 172, 252),  "end": (-240, 180, 258),"count": 42, "spread_xy": 10.0, "spread_z": 2.4, "inbound": False, "streak_scale": 1.25, "radius_scale": 0.85},
        {"start": (-200, 148, 82),  "end": (200, 148, 82),  "count": 36, "spread_xy": 4.0, "spread_z": 0.8, "inbound": True,  "streak_scale": 1.05, "radius_scale": 0.85},
        {"start": (-14, 40, 42),    "ctrl": (4, 210, 40),   "end": (14, 420, 44),   "count": 38, "spread_xy": 18.0, "spread_z": 3.5, "inbound": False, "streak_scale": 1.0, "radius_scale": 0.82},
    ], seed=525)

    # Layered Atmospheric Steam Haze Rising From Stratum 0 Vents + Cobalt Deep Mist + Subtle Golden Horizon Depth Haze!
    add_volume_box(col, "S0_RisingSteamPlumes",  loc=(0.0, 190.0, 28.0),  size=(155.0, 390.0, 56.0),  density=0.0052, color=(0.34, 0.52, 0.72), anisotropy=0.76, noise_scale=0.032)
    add_volume_box(col, "S0_UnderworldDeepMist", loc=(0.0, 230.0, 66.0),  size=(210.0, 520.0, 96.0),  density=0.0026, color=(0.14, 0.30, 0.52), anisotropy=0.72, noise_scale=0.016)
    add_volume_box(col, "FarSkylineGoldHaze",    loc=(0.0, 520.0, 260.0), size=(680.0, 340.0, 360.0), density=0.0007, color=(0.90, 0.72, 0.50), anisotropy=0.72, noise_scale=0.008)

    # Stratified Lighting: Low Cross-Canyon Sunset + Warm Canyon Wall Accent Bounce + Fiery S1 + Neon S0!
    add_light(col, "CanyonCrossSunset",     "SUN",  (0, 0, 0),            energy=7.5,      color=(1.00, 0.80, 0.52), rot_deg=(79.5, 0.0, 88.0), angle_deg=0.8)
    add_light(col, "S2_CanyonWallFillL",    "AREA", (-76.0, 62.0, 212.0), energy=36000.0,  color=(0.56, 0.78, 1.00), rot_deg=(0, -80, 0), size=48.0)
    add_light(col, "S2_CanyonWallFillR",    "AREA", (76.0,  68.0, 212.0), energy=42000.0,  color=(1.00, 0.78, 0.48), rot_deg=(0, 80, 0),  size=48.0)
    add_light(col, "S1_IndustrialFurnaceL", "AREA", (-52.0, 175.0, 82.0), energy=120000.0, color=(1.00, 0.42, 0.08), rot_deg=(0, 75, 0), size=55.0)
    add_light(col, "S1_IndustrialFurnaceR", "AREA", (52.0,  225.0, 82.0), energy=120000.0, color=(1.00, 0.42, 0.08), rot_deg=(0, -75, 0), size=55.0)
    add_light(col, "S0_UnderworldCyanUp",   "AREA", (-24.0, 155.0, 14.0), energy=62000.0,  color=(0.08, 0.86, 1.00), rot_deg=(180, 0, 0), size=55.0)
    add_light(col, "S0_UnderworldMagUp",    "AREA", (24.0,  225.0, 14.0), energy=58000.0,  color=(1.00, 0.14, 0.56), rot_deg=(180, 0, 0), size=55.0)
    add_light(col, "WyvernCanyonRim",       "AREA", (-14.0, 72.0, 232.0), energy=4200.0,   color=(1.00, 0.84, 0.58), rot_deg=(30, 0, -25), size=14.0)

    # Ultra-Wide Hero Vertical Cutaway Framing revealing ALL 4 richly clad strata simultaneously!
    make_camera(col, "CamVerticalCanyonV3", loc=(-6.0, -48.0, 266.0), target=(0.0, 240.0, 204.0), lens_mm=17.5, clip_end=4500.0)

    out_path = os.path.join(OUT_DIR, "ecu_v3_5_vertical_canyon_strata_cutaway.jpg")
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return out_path


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------
def main() -> int:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    parser = argparse.ArgumentParser(description="SpaceGame Ecumenopolis Phase 3 5-Shot Proof Renderer")
    parser.add_argument("--samples", type=int, default=72, help="Cycles samples per shot")
    parser.add_argument("--shots", type=str, default="1,2,3,4,5", help="Comma-separated shot numbers to render (1..5)")
    args = parser.parse_args(argv)

    os.makedirs(OUT_DIR, exist_ok=True)
    wanted = {int(s.strip()) for s in args.shots.split(",") if s.strip()}

    shot_funcs = {
        1: ("ecu_v3_1_orbital_coruscant_planet.jpg", render_shot_1_orbital),
        2: ("ecu_v3_2_luxury_sky_heights.jpg", render_shot_2_luxury),
        3: ("ecu_v3_3_midlevel_avenue_shops_and_lifts.jpg", render_shot_3_midlevel_avenue),
        4: ("ecu_v3_4_seedy_underworld_alley_labyrinth.jpg", render_shot_4_underworld),
        5: ("ecu_v3_5_vertical_canyon_strata_cutaway.jpg", render_shot_5_vertical_canyon),
    }

    summary: dict[str, Any] = {"samples": args.samples, "phase": 3, "shots": {}}
    t_all = time.perf_counter()
    for idx in sorted(wanted):
        if idx not in shot_funcs:
            continue
        fname, fn = shot_funcs[idx]
        t0 = time.perf_counter()
        print(f"[ecumenopolis_v3] === Phase 3 Shot {idx}: {fname} ({args.samples} samples) ===", flush=True)
        out_path = fn(args.samples)
        dt = time.perf_counter() - t0
        size_kb = round(os.path.getsize(out_path) / 1024.0, 1) if os.path.isfile(out_path) else 0.0
        print(f"[ecumenopolis_v3] DONE Shot {idx}: {out_path} ({size_kb} KB, {dt:.1f}s)", flush=True)
        summary["shots"][fname] = {"path": out_path, "size_kb": size_kb, "render_sec": round(dt, 1)}

    summary["total_sec"] = round(time.perf_counter() - t_all, 1)
    with open(os.path.join(OUT_DIR, "ecumenopolis_v3_render_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(f"[ecumenopolis_v3] PHASE 3 RENDER PASS COMPLETE in {summary['total_sec']}s!", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
