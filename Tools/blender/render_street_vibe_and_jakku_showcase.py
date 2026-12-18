#!/usr/bin/env python3
"""Render cinematic eye-level (1.68 m) Cycles OPTIX 2x2 visual showcase sheets for:
  1. Port Meridian Upgraded Street "VIBE" Districts (`street_vibe_meridian_sheet.jpg`)
     - Neo-Noir Underworld Alley (Dusk, warm amber + cool cyan neon/lanterns)
     - Dockside Industrial Street (Dusk, overhead cables, pipes, floodlights, neon blades)
     - Commercial Boulevard (Dusk, street food carts, cafes, parcel lockers, sconces)
     - Upscale Civic Plaza (Dusk, marble fountains, brass balustrades, olive planters, warm 3200K lamps)
  2. Mos Karran & Kharis Jakku-Style Desert Villages (`street_vibe_kharis_jakku_sheet.jpg`)
     - Mos Karran Grand Bazaar Souk (Golden late-afternoon desert sun + warm bazaar lanterns)
     - Mos Karran Outer Gate Shanty Camp (Jakku tarp pavilions, hoop tents, scrap troughs & city wall)
     - Kharis `kharis_loc_03` Jakku Nomad Tarp-Stead (Crooked radial tarps, low hoop tents, sacks, drums)
     - Kharis `kharis_loc_10` Mos Vaelen Crossroads Bazaar (Jakku bazaar camp + Mos Vaelen crossroads)

Loads the REAL exported Tier-3 `.glb` meshes from `SourceAssets/generated/` directly from the
real site JSONs (`meridian_v2.json`, `mos_karran_v2.json`, `kharis_loc_03.json`, `kharis_loc_10.json`),
crops a 70 m local neighborhood bubble around each eye-level camera, converts real site JSON lights
into physical Cycles lights, boosts emissive signage/lanterns, and composites crisp labeled 2x2 sheets.

Usage (Machine #1 GPU with flock lock):
  flock /tmp/blender_gpu.lock /opt/blender/blender --background --python \
    Tools/blender/render_street_vibe_and_jakku_showcase.py -- \
    --out-dir SourceAssets/generated/street_vibe_showcase --pass-label "PASS 1" --samples 56
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

if "--compose-only" not in sys.argv and "--dry-run" not in sys.argv:
    try:
        import bpy
        import numpy as np
        from mathutils import Euler, Matrix, Vector
    except ImportError:
        bpy = None  # type: ignore
        np = None  # type: ignore
        Euler = Matrix = Vector = None  # type: ignore
else:
    bpy = None  # type: ignore
    np = None  # type: ignore
    Euler = Matrix = Vector = None  # type: ignore

import procedural_weathering as pw  # noqa: E402
import shared_material_spec_loader as smsl  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
PLACES_DIR = REPO_ROOT / "Content" / "Places"
GEN_DIR = REPO_ROOT / "SourceAssets" / "generated"
REGISTRY_PATH = GEN_DIR / "modular_master_registry.json"
DEFAULT_OUT_DIR = GEN_DIR / "street_vibe_showcase"

WEATHERING_COMPARISON_SHOT_IDS: tuple[str, ...] = (
    "m1_neonoir_alley",
    "m2_dockside_industrial",
    "k1_mos_karran_bazaar",
    "k3_kharis_loc03_jakku",
)


@dataclass(frozen=True)
class ShotSpec:
    shot_id: str
    sheet: str  # "meridian" | "kharis"
    title: str
    subtitle: str
    site_json: str
    eye_xy: tuple[float, float]
    target_xy: tuple[float, float]
    ground_z: float
    eye_height_m: float
    target_height_m: float
    lens_mm: float
    mood: str  # "meridian_dusk" | "desert_golden"
    sun_azimuth_deg: float
    bubble_radius_m: float = 72.0


SHOTS: tuple[ShotSpec, ...] = (
    # --- SHEET 1: Port Meridian Street "VIBE" Districts (Dusk / Neo-Noir) ---
    ShotSpec(
        shot_id="m1_neonoir_alley",
        sheet="meridian",
        title="1. NEO-NOIR UNDERWORLD ALLEY (EAST FOUNDRY)",
        subtitle="Dusk wet-asphalt | vertical neon blades, overhead cables, noodle stalls, amber/cyan contrast",
        site_json="meridian_v2.json",
        eye_xy=(1900.0, -130.8),
        target_xy=(1924.0, -140.6),
        ground_z=3.42,
        eye_height_m=1.68,
        target_height_m=2.65,
        lens_mm=28.0,
        mood="meridian_dusk",
        sun_azimuth_deg=38.0,
    ),
    ShotSpec(
        shot_id="m2_dockside_industrial",
        sheet="meridian",
        title="2. DOCKSIDE INDUSTRIAL STREET (EAST REFINERY)",
        subtitle="Dusk refinery corridor | pipe manifolds, neon blades, overhead cables, floodlights & gritty clutter",
        site_json="meridian_v2.json",
        eye_xy=(3608.2, -469.6),
        target_xy=(3634.0, -481.2),
        ground_z=3.42,
        eye_height_m=1.68,
        target_height_m=2.70,
        lens_mm=26.0,
        mood="meridian_dusk",
        sun_azimuth_deg=52.0,
    ),
    ShotSpec(
        shot_id="m3_commercial_boulevard",
        sheet="meridian",
        title="3. COMMERCIAL BOULEVARD (WEST MIDTOWN)",
        subtitle="Twilight street | synth food carts, cafe patios, parcel lockers, civic sconces & tree planters",
        site_json="meridian_v2.json",
        eye_xy=(-1374.0, 314.9),
        target_xy=(-1346.0, 305.2),
        ground_z=23.42,
        eye_height_m=1.68,
        target_height_m=2.55,
        lens_mm=28.0,
        mood="meridian_dusk",
        sun_azimuth_deg=-45.0,
    ),
    ShotSpec(
        shot_id="m4_upscale_civic_plaza",
        sheet="meridian",
        title="4. UPSCALE CIVIC PLAZA (SUNKEN 3-TIER CORE)",
        subtitle="Twilight capitol | brass-glass balustrades, marble fountains, olive planters, warm 3200K lamps",
        site_json="meridian_v2.json",
        eye_xy=(379.5, 537.5),
        target_xy=(377.5, 566.0),
        ground_z=3.42,
        eye_height_m=1.68,
        target_height_m=3.20,
        lens_mm=26.0,
        mood="meridian_dusk",
        sun_azimuth_deg=-30.0,
    ),
    # --- SHEET 2: Mos Karran & Kharis Jakku-Style Desert Villages (Golden Late Afternoon) ---
    ShotSpec(
        shot_id="k1_mos_karran_bazaar",
        sheet="kharis",
        title="1. MOS KARRAN GRAND BAZAAR SOUK",
        subtitle="Golden late-afternoon | dense adobe souk, corrugated awnings, stalls, burlap sacks & warm lanterns",
        site_json="mos_karran_v2.json",
        eye_xy=(-234.5, 13.8),
        target_xy=(-202.0, 6.8),
        ground_z=8.30,
        eye_height_m=1.68,
        target_height_m=2.50,
        lens_mm=28.0,
        mood="desert_golden",
        sun_azimuth_deg=62.0,
    ),
    ShotSpec(
        shot_id="k2_mos_karran_outer_shanty",
        sheet="kharis",
        title="2. MOS KARRAN OUTER GATE SHANTY CAMP",
        subtitle="East Gate Jakku encampment | radial tarp pavilion, low hoop tent, scrap troughs, drums & gate wall",
        site_json="mos_karran_v2.json",
        eye_xy=(527.5, 36.5),
        target_xy=(504.0, 19.0),
        ground_z=8.15,
        eye_height_m=1.68,
        target_height_m=2.10,
        lens_mm=28.0,
        mood="desert_golden",
        sun_azimuth_deg=118.0,
    ),
    ShotSpec(
        shot_id="k3_kharis_loc03_jakku",
        sheet="kharis",
        title="3. KHARIS LOC 03: DUNE-WELL JAKKU TARP-STEAD",
        subtitle="Nomad scavenger camp | radial tarp pavilions, adobe dome shack, burlap sacks, drums & pennant poles",
        site_json="kharis_loc_03.json",
        eye_xy=(7.5, 21.5),
        target_xy=(-12.5, 8.5),
        ground_z=0.0,
        eye_height_m=1.68,
        target_height_m=2.15,
        lens_mm=24.0,
        mood="desert_golden",
        sun_azimuth_deg=118.0,
    ),
    ShotSpec(
        shot_id="k4_kharis_loc10_vaelen",
        sheet="kharis",
        title="4. KHARIS LOC 10: MOS VAELEN CROSSROADS BAZAAR",
        subtitle="Jakku triple-tarp bazaar cluster | radial canopies, hoop tents, salvage shacks, scrap bins & sacks",
        site_json="kharis_loc_10.json",
        eye_xy=(-107.0, 4.5),
        target_xy=(-125.0, 32.0),
        ground_z=0.0,
        eye_height_m=1.68,
        target_height_m=2.15,
        lens_mm=24.0,
        mood="desert_golden",
        sun_azimuth_deg=62.0,
    ),
)


# ---------------------------------------------------------------------------
# GLB Resolution & Material Polish
# ---------------------------------------------------------------------------
def build_glb_index() -> dict[str, Path]:
    idx: dict[str, Path] = {}
    if REGISTRY_PATH.is_file():
        reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        for kit in reg.get("modular_kits", []):
            for p in kit.get("parts", []):
                glb = REPO_ROOT / p["visual_glb"]
                if glb.is_file():
                    idx[p["id"]] = glb
    for g in GEN_DIR.rglob("*.glb"):
        idx.setdefault(g.stem, g)
    return idx


def _make_ue_fallback_material(
    pid: str,
    mood: str,
    palette_name: str = "",
    profile: dict[str, Any] | None = None,
    *,
    parity_mode: bool = False,
) -> Any:
    """Builds a rich palette-driven Cycles architectural PBR material for `mats=0` GLBs.

    In `--parity-mode`, strictly consumes `Content/Data/material_spec.json` + Poly Haven 2K
    textures via `shared_material_spec_loader.py` so Blender renders 1:1 with UE 5.8!"""
    prof = profile if profile is not None else pw.resolve_street_weathering("", mood, palette_name=palette_name)
    if parity_mode:
        return smsl.build_cycles_material_for_street_part(
            pid, palette_name, mood, weathering_profile=prof, ground_z=0.0,
        )
    return pw.build_architectural_fallback_material(pid, palette_name, mood, prof, ground_z=0.0)


def _apply_fallback_materials_to_template(
    pid: str,
    parts: list[tuple[Any, Matrix]],
    mood: str,
    palette_name: str = "",
    profile: dict[str, Any] | None = None,
    *,
    parity_mode: bool = False,
) -> None:
    """Replaces blank `mats=0` or raw UE vertex-color-mask placeholder materials with rich architectural PBR."""
    fallback = None
    for mesh_data, _ in parts:
        needs_fix = (len(mesh_data.materials) == 0)
        if not needs_fix:
            # Also catch glTF-synthesized single Material that pipes raw UE `COLOR_0` wear masks to Base Color!
            if len(mesh_data.materials) == 1:
                m0 = mesh_data.materials[0]
                if m0 is None or m0.name.startswith(("Material", "glTF_not_exported")):
                    needs_fix = True
                elif pid.startswith("fs_") and m0.use_nodes and m0.node_tree:
                    for n in m0.node_tree.nodes:
                        if n.type in ("VERTEX_COLOR", "ATTRIBUTE"):
                            needs_fix = True
                            break
        if needs_fix:
            if fallback is None:
                fallback = _make_ue_fallback_material(
                    pid, mood, palette_name=palette_name, profile=profile, parity_mode=parity_mode,
                )
            mesh_data.materials.clear()
            mesh_data.materials.append(fallback)


def _enhance_materials_for_mood(
    mood: str,
    shot_id: str = "",
    profile: dict[str, Any] | None = None,
    *,
    parity_mode: bool = False,
) -> dict[str, int]:
    """Boosts true emissive signage/lanterns, grounds flat-white untextured glTF materials into rich
    architectural PBR, and splices our universal 5-vector procedural weathering node group.

    In `--parity-mode`, disables ALL Blender-only ad-hoc emissive/road/albedo multipliers and
    strictly upgrades scene materials from canonical `Content/Data/material_spec.json`."""
    prof = profile if profile is not None else pw.resolve_street_weathering(shot_id, mood)
    if parity_mode:
        pbr_theme = "kharis" if mood == "desert_golden" else (
            "underworld" if float(prof.get("DirtGrime", 0.0)) >= 0.55 else "market"
        )
        return smsl.upgrade_scene_materials_from_spec(
            prof, pbr_theme=pbr_theme, mood=mood, shot_id=shot_id, ground_z=0.0,
        )

    emissive_tokens = (
        "neon", "emissive", "_emi_", "emi_", "glow", "holo",
        "screen", "beacon", "marquee", "display", "led", "bulb",
        "lantern_glass", "lamp_glass", "sign_face",
    )
    window_tokens = ("window", "glass", "glaze", "pane", "skylight")
    road_tokens = ("asphalt", "road", "pavement", "street", "sidewalk", "plaza", "concrete_deck", "concrete_curb", "tarmac")
    wet_puddle = float(prof.get("WetPuddleSheen", 0.0))
    is_gritty_dusk = mood == "meridian_dusk" and float(prof.get("DirtGrime", 0.0)) >= 0.55

    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        mname = mat.name.lower()

        em_str_inp = bsdf.inputs.get("Emission Strength")
        em_col_inp = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
        base_col = bsdf.inputs.get("Base Color")
        rough_inp = bsdf.inputs.get("Roughness")

        cur_em = float(em_str_inp.default_value) if (em_str_inp and not em_str_inp.is_linked) else 0.0
        is_em_name = any(tok in mname for tok in emissive_tokens)
        if cur_em > 0.05 or is_em_name:
            if em_str_inp and not em_str_inp.is_linked:
                boost = 11.0 if mood == "meridian_dusk" else 5.5
                if "neon" in mname or "holo" in mname or "marquee" in mname:
                    boost = 16.0 if mood == "meridian_dusk" else 7.0
                em_str_inp.default_value = max(cur_em * 2.0, boost)
            if em_col_inp and not em_col_inp.is_linked:
                ec = list(em_col_inp.default_value)
                if ec[0] + ec[1] + ec[2] < 0.08 and base_col and not base_col.is_linked:
                    bc = list(base_col.default_value)
                    if bc[0] + bc[1] + bc[2] > 0.15:
                        em_col_inp.default_value = (bc[0], bc[1], bc[2], 1.0)
                    elif mood == "meridian_dusk":
                        em_col_inp.default_value = (0.18, 0.88, 1.0, 1.0) if ("holo" in mname or "cyan" in mname or "screen" in mname) else (1.0, 0.56, 0.18, 1.0)
                    else:
                        em_col_inp.default_value = (1.0, 0.64, 0.22, 1.0)
            continue

        if mood == "meridian_dusk":
            if any(tok in mname for tok in window_tokens):
                if em_str_inp and not em_str_inp.is_linked:
                    em_str_inp.default_value = 1.45
                if em_col_inp and not em_col_inp.is_linked:
                    em_col_inp.default_value = (1.0, 0.74, 0.40, 1.0)
                if rough_inp and not rough_inp.is_linked:
                    rough_inp.default_value = 0.08
            elif any(tok in mname for tok in road_tokens):
                # Rain-dampened wet asphalt scales cleanly with WetPuddleSheen (dry matte in clean baseline!)
                if base_col and not base_col.is_linked:
                    bc = list(base_col.default_value)
                    dark = 0.56 - 0.34 * wet_puddle
                    base_col.default_value = (bc[0] * dark, bc[1] * dark, bc[2] * dark * 1.04, 1.0)
                if rough_inp and not rough_inp.is_linked:
                    rough_inp.default_value = 0.74 - 0.56 * wet_puddle
                coat = bsdf.inputs.get("Coat Weight")
                if coat and not coat.is_linked:
                    coat.default_value = 0.78 * wet_puddle
            elif is_gritty_dusk and base_col and not base_col.is_linked:
                # Weathered soot-darkened neo-noir alley walls instead of pale white clay!
                bc = list(base_col.default_value)
                lum = 0.299 * bc[0] + 0.587 * bc[1] + 0.114 * bc[2]
                if lum > 0.52 and not any(tok in mname for tok in ("accent", "hazard", "yellow", "red", "orange", "brass", "copper")):
                    base_col.default_value = (bc[0] * 0.46, bc[1] * 0.48, bc[2] * 0.54, 1.0)

    # Upgrade ALL remaining flat-RGB untextured glTF materials + splice 5-vector procedural weathering!
    return pw.upgrade_untextured_glb_materials_and_weather(
        prof, mood=mood, shot_id=shot_id, ground_z=0.0,
    )


# ---------------------------------------------------------------------------
# Cycles OPTIX + Atmospheric Lighting Setup
# ---------------------------------------------------------------------------
def setup_cycles(width: int, height: int, samples: int, mood: str) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.025
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 6
    sc.cycles.volume_bounces = 0
    sc.cycles.sample_clamp_direct = 12.0
    sc.cycles.sample_clamp_indirect = 6.0
    sc.cycles.use_denoising = True

    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA", "METAL"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                if any(d.type == dev_type for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = (d.type == dev_type)
                    sc.cycles.device = "GPU"
                    sc.cycles.denoiser = "OPENIMAGEDENOISE"
                    print(f"[Cycles] Active GPU backend: {dev_type} (denoiser=OPENIMAGEDENOISE)", flush=True)
                    break
            except Exception:
                continue
    except Exception:
        sc.cycles.device = "CPU"

    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"

    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        sc.view_settings.view_transform = "Filmic"
    sc.view_settings.exposure = -0.85 if mood == "meridian_dusk" else -1.80

    # Subtle cinematic bloom/glare in compositor for glowing neon signs & bazaar lanterns
    try:
        sc.use_nodes = True
        nt = sc.node_tree
        if nt is not None:
            rl = next((n for n in nt.nodes if n.type == "R_LAYERS"), None)
            comp = next((n for n in nt.nodes if n.type == "COMPOSITE"), None)
            if rl and comp:
                glare = nt.nodes.new("CompositorNodeGlare")
                glare.glare_type = "FOG_GLOW"
                glare.quality = "MEDIUM"
                glare.threshold = 1.6 if mood == "meridian_dusk" else 3.0
                glare.mix = -0.35 if mood == "meridian_dusk" else -0.65
                glare.size = 7
                nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
                nt.links.new(glare.outputs["Image"], comp.inputs["Image"])
    except Exception:
        pass


def setup_world_and_ground(
    mood: str,
    sun_azimuth_deg: float,
    profile: dict[str, Any] | None = None,
    *,
    parity_mode: bool = False,
) -> bool:
    """Configures world sky + directional sun.

    Returns True iff a Blender-only helper ground plane was spawned (strictly False in `--parity-mode`
    so Blender NEVER injects `MeridianWetAsphaltGround` or `KharisDesertSandGround` cheats!)."""
    sc = bpy.context.scene
    world = bpy.data.worlds.new(f"World_{mood}")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    wet_puddle = float(profile.get("WetPuddleSheen", 0.72)) if profile is not None else 0.72
    ground_plane_spawned = False

    if mood == "meridian_dusk":
        # Rich neo-noir twilight sky gradient: warm amber-magenta horizon fading into deep indigo zenith
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.04, 0.05, 0.09, 1.0)
        e1 = ramp.color_ramp.elements.new(0.06)
        e1.color = (0.28, 0.14, 0.11, 1.0)
        e2 = ramp.color_ramp.elements.new(0.18)
        e2.color = (0.07, 0.09, 0.18, 1.0)
        ramp.color_ramp.elements[-1].position = 0.55
        ramp.color_ramp.elements[-1].color = (0.015, 0.025, 0.062, 1.0)

        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.42

        # Subtle grazing warm twilight rim sun to model architecture silhouettes & overhead cables
        sun_d = bpy.data.lights.new("DuskRimSun", type="SUN")
        sun_d.energy = 0.36
        sun_d.color = (1.0, 0.52, 0.28)
        sun_d.angle = math.radians(3.2)
        sun_o = bpy.data.objects.new("DuskRimSun", sun_d)
        sun_o.rotation_euler = (math.radians(82.0), 0.0, math.radians(sun_azimuth_deg))
        sc.collection.objects.link(sun_o)

        if not parity_mode:
            # Legacy non-parity helper ground plane (DISABLED under --parity-mode!)
            ground_plane_spawned = True
            bpy.ops.mesh.primitive_plane_add(size=240.0, location=(0.0, 0.0, -0.06))
            gnd = bpy.context.active_object
            gnd.name = "MeridianWetAsphaltGround"
            gmat = bpy.data.materials.new("MeridianWetAsphaltMat")
            gmat.use_nodes = True
            gnt = gmat.node_tree
            bsdf = gnt.nodes.get("Principled BSDF")
            tc_g = gnt.nodes.new("ShaderNodeTexCoord")
            # Fine aggregate asphalt grain
            noise = gnt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 0.24
            noise.inputs["Detail"].default_value = 8.0
            noise.inputs["Roughness"].default_value = 0.65
            # Organic large-scale rain-puddle depressions (100% shader-level, zero raised geometry!)
            p_noise = gnt.nodes.new("ShaderNodeTexNoise")
            p_noise.inputs["Scale"].default_value = 0.085
            p_noise.inputs["Detail"].default_value = 5.0
            p_noise.inputs["Roughness"].default_value = 0.52

            # Damp porous halo surrounding standing water
            halo_r = gnt.nodes.new("ShaderNodeMapRange")
            halo_r.clamp = True
            halo_r.inputs["From Min"].default_value = 0.36
            halo_r.inputs["From Max"].default_value = 0.56
            halo_r.inputs["To Min"].default_value = 0.0
            halo_r.inputs["To Max"].default_value = float(wet_puddle)

            # Crisp standing-water puddle pool core (flat mirror normal + ultra-low roughness 0.016)
            pool_r = gnt.nodes.new("ShaderNodeMapRange")
            pool_r.clamp = True
            pool_r.inputs["From Min"].default_value = 0.52
            pool_r.inputs["From Max"].default_value = 0.59
            pool_r.inputs["To Min"].default_value = 0.0
            pool_r.inputs["To Max"].default_value = float(wet_puddle)

            ramp_c = gnt.nodes.new("ShaderNodeValToRGB")
            ramp_c.color_ramp.elements[0].position = 0.28
            ramp_c.color_ramp.elements[0].color = (0.042, 0.046, 0.055, 1.0)
            ramp_c.color_ramp.elements[1].position = 0.72
            ramp_c.color_ramp.elements[1].color = (0.095, 0.100, 0.112, 1.0)

            col_halo = gnt.nodes.new("ShaderNodeMix")
            col_halo.data_type = "RGBA"
            col_halo.blend_type = "MULTIPLY"
            col_halo.clamp_factor = True
            col_halo.inputs["B"].default_value = (0.48, 0.50, 0.56, 1.0)

            col_pool = gnt.nodes.new("ShaderNodeMix")
            col_pool.data_type = "RGBA"
            col_pool.blend_type = "MULTIPLY"
            col_pool.clamp_factor = True
            col_pool.inputs["B"].default_value = (0.42, 0.44, 0.52, 1.0)

            rgh_halo = gnt.nodes.new("ShaderNodeMix")
            rgh_halo.data_type = "FLOAT"
            rgh_halo.clamp_factor = True
            rgh_halo.inputs["A"].default_value = 0.84
            rgh_halo.inputs["B"].default_value = 0.34

            rgh_pool = gnt.nodes.new("ShaderNodeMix")
            rgh_pool.data_type = "FLOAT"
            rgh_pool.clamp_factor = True
            rgh_pool.inputs["B"].default_value = 0.016

            # Asphalt aggregate bump suppressed to 0.0 inside standing water -> flat mirror puddles!
            inv_pool = gnt.nodes.new("ShaderNodeMath")
            inv_pool.operation = "SUBTRACT"
            inv_pool.use_clamp = True
            inv_pool.inputs[0].default_value = 1.0
            bump_str = gnt.nodes.new("ShaderNodeMath")
            bump_str.operation = "MULTIPLY"
            bump_str.inputs[1].default_value = 0.16
            bump = gnt.nodes.new("ShaderNodeBump")
            bump.inputs["Distance"].default_value = 0.03

            gnt.links.new(tc_g.outputs["Object"], noise.inputs["Vector"])
            gnt.links.new(tc_g.outputs["Object"], p_noise.inputs["Vector"])
            gnt.links.new(p_noise.outputs["Fac"], halo_r.inputs["Value"])
            gnt.links.new(p_noise.outputs["Fac"], pool_r.inputs["Value"])
            gnt.links.new(noise.outputs["Fac"], ramp_c.inputs["Fac"])
            gnt.links.new(halo_r.outputs["Result"], col_halo.inputs["Factor"])
            gnt.links.new(ramp_c.outputs["Color"], col_halo.inputs["A"])
            gnt.links.new(pool_r.outputs["Result"], col_pool.inputs["Factor"])
            gnt.links.new(col_halo.outputs["Result"], col_pool.inputs["A"])
            gnt.links.new(halo_r.outputs["Result"], rgh_halo.inputs["Factor"])
            gnt.links.new(pool_r.outputs["Result"], rgh_pool.inputs["Factor"])
            gnt.links.new(rgh_halo.outputs["Result"], rgh_pool.inputs["A"])
            gnt.links.new(pool_r.outputs["Result"], inv_pool.inputs[1])
            gnt.links.new(inv_pool.outputs["Value"], bump_str.inputs[0])
            gnt.links.new(bump_str.outputs["Value"], bump.inputs["Strength"])
            gnt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            gnt.links.new(col_pool.outputs["Result"], bsdf.inputs["Base Color"])
            gnt.links.new(rgh_pool.outputs["Result"], bsdf.inputs["Roughness"])
            gnt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
            if "Coat Weight" in bsdf.inputs:
                gnt.links.new(pool_r.outputs["Result"], bsdf.inputs["Coat Weight"])
            gnd.data.materials.append(gmat)

    else:
        # Golden late-afternoon harsh desert sun (Blender 5.2 MULTIPLE_SCATTERING physical sky) for Mos Karran & Jakku villages!
        sky = nt.nodes.new("ShaderNodeTexSky")
        for st in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
            try:
                sky.sky_type = st
                break
            except Exception:
                continue
        for attr, val in (
            ("sun_disc", True),
            ("sun_size", math.radians(1.3)),
            ("sun_intensity", 0.68),
            ("sun_elevation", math.radians(14.5)),
            ("sun_rotation", math.radians(sun_azimuth_deg)),
            ("altitude", 350.0),
            ("air_density", 1.75),
            ("dust_density", 3.8),
            ("ozone_density", 0.85),
        ):
            if hasattr(sky, attr):
                try:
                    setattr(sky, attr, val)
                except Exception:
                    pass
        nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.16

        if not parity_mode:
            # Legacy non-parity desert ground plane (DISABLED under --parity-mode!)
            ground_plane_spawned = True
            bpy.ops.mesh.primitive_plane_add(size=320.0, location=(0.0, 0.0, -0.05))
            gnd = bpy.context.active_object
            gnd.name = "KharisDesertSandGround"
            gmat = bpy.data.materials.new("KharisDesertSandMat")
            gmat.use_nodes = True
            gnt = gmat.node_tree
            bsdf = gnt.nodes.get("Principled BSDF")
            tc_g = gnt.nodes.new("ShaderNodeTexCoord")
            noise = gnt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 0.09
            noise.inputs["Detail"].default_value = 9.0
            noise.inputs["Roughness"].default_value = 0.65
            wave = gnt.nodes.new("ShaderNodeTexWave")
            wave.wave_type = "BANDS"
            wave.bands_direction = "DIAGONAL"
            wave.inputs["Scale"].default_value = 0.45
            wave.inputs["Distortion"].default_value = 4.5
            wave.inputs["Detail"].default_value = 4.0
            ramp_c = gnt.nodes.new("ShaderNodeValToRGB")
            ramp_c.color_ramp.elements[0].position = 0.25
            ramp_c.color_ramp.elements[0].color = (0.36, 0.24, 0.14, 1.0)
            e_mid = ramp_c.color_ramp.elements.new(0.55)
            e_mid.color = (0.50, 0.36, 0.22, 1.0)
            ramp_c.color_ramp.elements[-1].position = 0.82
            ramp_c.color_ramp.elements[-1].color = (0.62, 0.47, 0.30, 1.0)
            mix_h = gnt.nodes.new("ShaderNodeMath")
            mix_h.operation = "MULTIPLY_ADD"
            mix_h.inputs[1].default_value = 0.35
            bump = gnt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.22
            bump.inputs["Distance"].default_value = 0.08

            gnt.links.new(tc_g.outputs["Object"], noise.inputs["Vector"])
            gnt.links.new(tc_g.outputs["Object"], wave.inputs["Vector"])
            gnt.links.new(noise.outputs["Fac"], ramp_c.inputs["Fac"])
            gnt.links.new(wave.outputs["Fac"], mix_h.inputs[0])
            gnt.links.new(noise.outputs["Fac"], mix_h.inputs[2])
            gnt.links.new(mix_h.outputs["Value"], bump.inputs["Height"])
            gnt.links.new(ramp_c.outputs["Color"], bsdf.inputs["Base Color"])
            bsdf.inputs["Roughness"].default_value = 0.90
            gnt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
            gnd.data.materials.append(gmat)

    sc.world = world
    return ground_plane_spawned


# ---------------------------------------------------------------------------
# Bubble Scene Loader (Linked Mesh Instancing + Real Site Lights)
# ---------------------------------------------------------------------------
def load_site_bubble(
    shot: ShotSpec,
    site_doc: dict[str, Any],
    glb_index: dict[str, Path],
    *,
    profile: dict[str, Any] | None = None,
    weathering_mode: str = "weathered",
    parity_mode: bool = False,
) -> dict[str, Any]:
    """Loads all site instances within `shot.bubble_radius_m` centered around `shot.eye_xy`,
    preserving each instance's real site palette (`palette_names[row[1]]`) for zero flat-white
    facades and applying full 5-vector wealth/biome procedural weathering.

    In `--parity-mode`, strictly renders ONLY real site JSON instances with canonical
    `Content/Data/material_spec.json` materials and ZERO Blender-only 3D scatter debris!"""
    ex, ey = shot.eye_xy
    gz = shot.ground_z
    r2 = shot.bubble_radius_m * shot.bubble_radius_m
    prof = profile if profile is not None else pw.resolve_street_weathering(shot.shot_id, shot.mood, weathering_mode=weathering_mode)

    bp = site_doc["block_part_ids"]
    pal_names = site_doc.get("palette_names", [])
    selected_rows: list[tuple[str, str, float, float, float, float, float, float, float]] = []
    unique_keys: set[tuple[str, str]] = set()

    for row in site_doc.get("instances", []):
        x, y, z = float(row[2]), float(row[3]), float(row[4])
        dx, dy = x - ex, y - ey
        if dx * dx + dy * dy > r2:
            continue
        pid = bp[int(row[0])]
        pidx = int(row[1]) if len(row) >= 2 else -1
        pal_name = str(pal_names[pidx]) if (0 <= pidx < len(pal_names)) else ""
        yaw = float(row[5])
        pitch = float(row[6]) if len(row) >= 7 else 0.0
        roll = float(row[7]) if len(row) >= 8 else 0.0
        scale = float(row[8]) if len(row) >= 9 else 1.0
        selected_rows.append((pid, pal_name, x, y, z, yaw, pitch, roll, scale))
        unique_keys.add((pid, pal_name))

    # Import each unique GLB ONCE, then clone mesh data per distinct site palette when mats=0
    raw_glb_parts: dict[str, list[tuple[Any, Matrix]]] = {}
    templates: dict[tuple[str, str], list[tuple[Any, Matrix]]] = {}
    missing_pids: list[str] = []
    sc = bpy.context.scene

    for pid in sorted({k[0] for k in unique_keys}):
        glb = glb_index.get(pid)
        if glb is None or not glb.is_file():
            missing_pids.append(pid)
            continue
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=str(glb))
        except Exception as exc:
            print(f"[WARN] Failed importing {glb.name}: {exc}", flush=True)
            continue
        bpy.context.view_layer.update()
        added = [o for o in bpy.data.objects if o not in before]
        parts: list[tuple[Any, Matrix]] = []
        for obj in added:
            if obj.type == "MESH" and obj.data is not None:
                parts.append((obj.data, obj.matrix_world.copy()))
        for obj in added:
            bpy.data.objects.remove(obj, do_unlink=True)
        raw_glb_parts[pid] = parts

    by_pid_pals: dict[str, list[str]] = {}
    for pid, pal_name in sorted(unique_keys):
        by_pid_pals.setdefault(pid, []).append(pal_name)

    for pid, pals in by_pid_pals.items():
        base_parts = raw_glb_parts.get(pid)
        if not base_parts:
            continue
        for pi_idx, pal_name in enumerate(pals):
            if pi_idx == 0:
                pal_parts = base_parts
            else:
                pal_parts = [(md.copy(), lm.copy()) for md, lm in base_parts]
            _apply_fallback_materials_to_template(
                pid, pal_parts, shot.mood, palette_name=pal_name, profile=prof, parity_mode=parity_mode,
            )
            templates[(pid, pal_name)] = pal_parts

    # Spawn linked instances centered around (0, 0, 0) = (ex, ey, gz)
    placed_insts = 0
    vibe_insts = 0
    jv_insts = 0
    for idx, (pid, pal_name, x, y, z, yaw, pitch, roll, scale) in enumerate(selected_rows):
        parts = templates.get((pid, pal_name))
        if not parts:
            continue
        m_trans = Matrix.Translation((x - ex, y - ey, z - gz))
        m_rot = Euler((math.radians(roll), math.radians(pitch), math.radians(yaw)), "XYZ").to_matrix().to_4x4()
        m_scl = Matrix.Scale(scale, 4)
        m_world = m_trans @ m_rot @ m_scl
        for pi, (mesh_data, local_mat) in enumerate(parts):
            obj = bpy.data.objects.new(f"{pid}_{idx}_{pi}", mesh_data)
            obj.matrix_world = m_world @ local_mat
            sc.collection.objects.link(obj)
        placed_insts += 1
        if pid.startswith(("mku_", "mkst_", "mkhs_", "mkvm_", "mkf_", "mkl_", "jv_", "sh2_")):
            vibe_insts += 1
        if pid.startswith("jv_"):
            jv_insts += 1

    # Material polish (emissive glow + flat-white fix + universal 5-vector procedural weathering!)
    w_stats = _enhance_materials_for_mood(shot.mood, shot.shot_id, profile=prof, parity_mode=parity_mode)

    # Procedural weathering micro-scatter (STRICTLY DISABLED under --parity-mode -> ZERO Blender-only 3D scatter!)
    scatter_n = 0
    if not parity_mode and weathering_mode != "clean":
        cam_dir_xy = (shot.target_xy[0] - ex, shot.target_xy[1] - ey)
        scatter_n = pw.spawn_street_weathering_scatter(
            sc, prof, cam_dir_xy=cam_dir_xy, ground_z=0.0,
            seed=sum(ord(c) for c in shot.shot_id) * 17,
        )

    # Spawn real site JSON lights within bubble
    light_count = 0
    for li, lt in enumerate(site_doc.get("lights", [])):
        pt = lt.get("point")
        if not pt or len(pt) < 3:
            continue
        lx, ly, lz = float(pt[0]), float(pt[1]), float(pt[2])
        if (lx - ex) ** 2 + (ly - ey) ** 2 > (shot.bubble_radius_m * 0.92) ** 2:
            continue
        kind = str(lt.get("kind", ""))
        col = lt.get("colour") or lt.get("color") or [1.0, 0.78, 0.42]
        lumens = float(lt.get("lumens_suggested") or lt.get("intensity") or 42000.0)
        if shot.mood == "meridian_dusk":
            energy = max(110.0, min(920.0, lumens / 105.0))
            if kind == "interior_warm_glow":
                energy *= 0.40
        else:
            energy = max(320.0, min(2800.0, lumens / 35.0))
            if kind == "interior_warm_glow":
                energy *= 0.55

        ld = bpy.data.lights.new(f"SiteLight_{li}_{kind}", type="POINT")
        ld.color = (float(col[0]), float(col[1]), float(col[2]))
        ld.energy = energy
        ld.shadow_soft_size = 0.40
        lo = bpy.data.objects.new(f"SiteLight_{li}", ld)
        lo.location = (lx - ex, ly - ey, lz - gz)
        sc.collection.objects.link(lo)
        light_count += 1

    if missing_pids:
        print(f"[WARN] {shot.shot_id}: {len(missing_pids)} missing GLBs: {missing_pids[:6]}", flush=True)

    return {
        "placed_instances": placed_insts,
        "unique_glbs": len(raw_glb_parts),
        "vibe_props": vibe_insts,
        "jakku_props": jv_insts,
        "site_lights": light_count,
        "upgraded_flat_mats": w_stats.get("upgraded_flat", 0),
        "weathered_mats": w_stats.get("weathered", 0),
        "weathering_scatter": scatter_n,
        "weathering_mode": weathering_mode,
        "parity_mode": parity_mode,
        "material_source": "Content/Data/material_spec.json" if parity_mode else "procedural_weathering",
        "weathering_profile": {k: prof[k] for k in pw.WEATHERING_VECTORS},
    }


def render_single_shot(
    shot: ShotSpec,
    site_doc: dict[str, Any],
    glb_index: dict[str, Path],
    out_png: Path,
    *,
    width: int,
    height: int,
    samples: int,
    weathering_mode: str = "weathered",
    parity_mode: bool = False,
) -> dict[str, Any]:
    t0 = time.time()
    prof = pw.resolve_street_weathering(shot.shot_id, shot.mood, weathering_mode=weathering_mode)
    setup_cycles(width, height, samples, shot.mood)
    ground_plane_spawned = setup_world_and_ground(
        shot.mood, shot.sun_azimuth_deg, profile=prof, parity_mode=parity_mode,
    )
    stats = load_site_bubble(
        shot, site_doc, glb_index, profile=prof, weathering_mode=weathering_mode, parity_mode=parity_mode,
    )
    stats["blender_only_ground_plane_spawned"] = bool(ground_plane_spawned)

    # Eye-level 1.68 m camera at origin (0, 0, eye_height_m) looking toward (tx - ex, ty - ey, target_height_m)
    sc = bpy.context.scene
    cam_data = bpy.data.cameras.new(f"Cam_{shot.shot_id}")
    cam_data.lens = shot.lens_mm
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 500.0
    cam_obj = bpy.data.objects.new(f"Cam_{shot.shot_id}", cam_data)
    sc.collection.objects.link(cam_obj)
    sc.camera = cam_obj

    eye_local = Vector((0.0, 0.0, shot.eye_height_m))
    tgt_local = Vector((shot.target_xy[0] - shot.eye_xy[0], shot.target_xy[1] - shot.eye_xy[1], shot.target_height_m))
    cam_obj.location = eye_local
    cam_obj.rotation_euler = (tgt_local - eye_local).normalized().to_track_quat("-Z", "Y").to_euler()

    out_png.parent.mkdir(parents=True, exist_ok=True)
    sc.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)

    dt = time.time() - t0
    stats["render_sec"] = round(dt, 1)
    print(
        f"[Showcase] Rendered {shot.shot_id} [{weathering_mode}] in {dt:.1f}s | insts={stats['placed_instances']} "
        f"(vibe={stats['vibe_props']}, scatter={stats['weathering_scatter']}, flat_fixed={stats['upgraded_flat_mats']}, "
        f"lights={stats['site_lights']}) | {pw.format_weathering_badge(prof)}",
        flush=True,
    )
    return stats


# ---------------------------------------------------------------------------
# 2x2 Sheet Composer (PIL with crisp typography, fallback to Blender image save)
# ---------------------------------------------------------------------------
def compose_2x2_sheet(
    sheet_title: str,
    sheet_subtitle: str,
    panels: list[tuple[ShotSpec, Path, dict[str, Any]]],
    out_jpg: Path,
    *,
    panel_w: int,
    panel_h: int,
) -> None:
    from PIL import Image, ImageDraw, ImageFont

    def _font(sz: int):
        for fp in (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ):
            if os.path.exists(fp):
                try:
                    return ImageFont.truetype(fp, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    def _font_reg(sz: int):
        for fp in (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ):
            if os.path.exists(fp):
                try:
                    return ImageFont.truetype(fp, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    pad = 12
    top_hdr = 68
    cell_hdr = 44
    W = pad * 3 + panel_w * 2
    H = top_hdr + pad * 3 + (cell_hdr + panel_h) * 2

    canvas = Image.new("RGB", (W, H), (11, 14, 20))
    dr = ImageDraw.Draw(canvas)

    is_desert = any(s.mood == "desert_golden" for s, _, _ in panels)
    accent = (238, 158, 62) if is_desert else (56, 204, 245)

    # Top header banner
    dr.rectangle([0, 0, W, top_hdr], fill=(18, 23, 33))
    dr.rectangle([0, top_hdr - 3, W, top_hdr], fill=accent)
    dr.text((18, 10), sheet_title, fill=(244, 248, 255), font=_font(24))
    dr.text((18, 41), sheet_subtitle, fill=(168, 192, 214), font=_font_reg(14))

    f_ptitle = _font(15)
    f_psub = _font_reg(12)
    f_badge = _font(11)

    for idx, (shot, png_path, stats) in enumerate(panels[:4]):
        r, c = divmod(idx, 2)
        x0 = pad + c * (panel_w + pad)
        y0 = top_hdr + pad + r * (cell_hdr + panel_h + pad)

        # Panel header bar
        dr.rectangle([x0, y0, x0 + panel_w, y0 + cell_hdr], fill=(22, 28, 40))
        dr.rectangle([x0, y0, x0 + 5, y0 + cell_hdr], fill=accent)
        dr.text((x0 + 13, y0 + 5), shot.title, fill=(242, 246, 252), font=f_ptitle)
        dr.text((x0 + 13, y0 + 25), shot.subtitle, fill=(156, 180, 204), font=f_psub)

        # Right-aligned live stats badge
        badge = f"INST:{stats['placed_instances']} | VIBE:{stats['vibe_props']} | LT:{stats['site_lights']}"
        if stats["jakku_props"] > 0:
            badge += f" | JV:{stats['jakku_props']}"
        bw = dr.textlength(badge, font=f_badge)
        dr.text((x0 + panel_w - bw - 10, y0 + 7), badge, fill=accent, font=f_badge)

        im = Image.open(png_path).convert("RGB")
        if im.size != (panel_w, panel_h):
            im = im.resize((panel_w, panel_h), Image.LANCZOS)
        canvas.paste(im, (x0, y0 + cell_hdr))
        dr.rectangle([x0, y0, x0 + panel_w - 1, y0 + cell_hdr + panel_h - 1], outline=(48, 62, 82), width=1)

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_jpg, format="JPEG", quality=90, optimize=True)
    print(f"[Showcase] Saved sheet {out_jpg} ({W}x{H}, {out_jpg.stat().st_size // 1024} KB)", flush=True)


def compose_weathering_comparison_sheet(
    rows: list[tuple[ShotSpec, Path, Path, dict[str, Any], dict[str, Any]]],
    out_jpg: Path,
    *,
    pass_label: str,
    panel_w: int,
    panel_h: int,
) -> None:
    """Composites a side-by-side 4-row x 2-col BEFORE (CLEAN BASELINE) vs AFTER (WEALTH-WEATHERED)
    comparison sheet across Neo-Noir Alley, Dockside Industrial, Mos Karran Bazaar & Kharis Jakku Village!"""
    from PIL import Image, ImageDraw, ImageFont

    def _font(sz: int):
        for fp in (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ):
            if os.path.exists(fp):
                try:
                    return ImageFont.truetype(fp, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    def _font_reg(sz: int):
        for fp in (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ):
            if os.path.exists(fp):
                try:
                    return ImageFont.truetype(fp, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    pad = 12
    top_hdr = 74
    col_hdr = 34
    cell_hdr = 42
    n_rows = len(rows)
    W = pad * 3 + panel_w * 2
    H = top_hdr + col_hdr + pad * (n_rows + 2) + (cell_hdr + panel_h) * n_rows

    canvas = Image.new("RGB", (W, H), (10, 13, 19))
    dr = ImageDraw.Draw(canvas)

    dr.rectangle([0, 0, W, top_hdr], fill=(16, 22, 32))
    dr.rectangle([0, top_hdr - 3, W, top_hdr], fill=(242, 162, 58))
    dr.text(
        (18, 10),
        f"STREET VIBES PROCEDURAL WEATHERING COMPARISON ({pass_label}) — CLEAN vs WEALTH/BIOME WEATHERED",
        fill=(244, 248, 255),
        font=_font(22),
    )
    dr.text(
        (18, 43),
        "Zero flat-white facades (palette-driven architectural PBR) + 5 UE 5.8 Weathering Vectors (DirtGrime, SandblastWear, OilRustStreaks, WetPuddleSheen, FloorScuffDust)",
        fill=(170, 192, 214),
        font=_font_reg(13),
    )

    # Column banners
    y_ch = top_hdr + pad // 2
    dr.rectangle([pad, y_ch, pad + panel_w, y_ch + col_hdr], fill=(26, 36, 48))
    dr.text((pad + 14, y_ch + 8), "BEFORE — CLEAN BASELINE (Wealth=1.0, Zero Grime / Zero Sandblast / Dry)", fill=(154, 214, 245), font=_font(15))
    x_r = pad * 2 + panel_w
    dr.rectangle([x_r, y_ch, x_r + panel_w, y_ch + col_hdr], fill=(44, 28, 22))
    dr.text((x_r + 14, y_ch + 8), "AFTER — WEALTH & BIOME WEATHERED (Grime, Oil/Rust Streaks, Wet Puddles, Sandblast & Scatter)", fill=(252, 188, 92), font=_font(15))

    f_title = _font(14)
    f_sub = _font_reg(11)
    f_badge = _font(11)

    for ri, (shot, clean_png, weath_png, clean_stats, weath_stats) in enumerate(rows):
        y0 = top_hdr + col_hdr + pad + ri * (cell_hdr + panel_h + pad)
        is_desert = shot.mood == "desert_golden"
        accent_r = (242, 162, 58) if is_desert else (56, 204, 245)

        for ci, (png_path, tag, st, accent_c) in enumerate((
            (clean_png, "CLEAN", clean_stats, (110, 170, 210)),
            (weath_png, "WEATHERED", weath_stats, accent_r),
        )):
            x0 = pad + ci * (panel_w + pad)
            dr.rectangle([x0, y0, x0 + panel_w, y0 + cell_hdr], fill=(21, 27, 38))
            dr.rectangle([x0, y0, x0 + 5, y0 + cell_hdr], fill=accent_c)
            dr.text((x0 + 12, y0 + 5), f"{shot.title} [{tag}]", fill=(242, 246, 252), font=f_title)
            wp_dict = st.get("weathering_profile") or pw.resolve_street_weathering(
                shot.shot_id, shot.mood, weathering_mode=("clean" if ci == 0 else "weathered")
            )
            sub = pw.format_weathering_badge(wp_dict) + f"  |  Scatter:{st.get('weathering_scatter', 0)}  FlatFixed:{st.get('upgraded_flat_mats', 0)}"
            dr.text((x0 + 12, y0 + 24), sub, fill=(166, 188, 208), font=f_sub)
            badge = f"INST:{st.get('placed_instances', 0)} | LT:{st.get('site_lights', 0)}"
            bw = dr.textlength(badge, font=f_badge)
            dr.text((x0 + panel_w - bw - 10, y0 + 7), badge, fill=accent_c, font=f_badge)

            im = Image.open(png_path).convert("RGB")
            if im.size != (panel_w, panel_h):
                im = im.resize((panel_w, panel_h), Image.LANCZOS)
            canvas.paste(im, (x0, y0 + cell_hdr))
            dr.rectangle([x0, y0, x0 + panel_w - 1, y0 + cell_hdr + panel_h - 1], outline=(48, 62, 82), width=1)

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_jpg, format="JPEG", quality=90, optimize=True)
    print(f"[Showcase] Saved comparison sheet {out_jpg} ({W}x{H}, {out_jpg.stat().st_size // 1024} KB)", flush=True)


def compose_weathering_4tier_sheet(
    rows: list[tuple[ShotSpec, list[tuple[str, Path, dict[str, Any]]]]],
    out_jpg: Path,
    *,
    pass_label: str,
    panel_w: int,
    panel_h: int,
) -> None:
    """Composites a crisp 4-row x 4-col 4-Tier Weathering Ladder progression sheet:
       COL 1: Tier 1 Baseline | COL 2: Tier 2 Worn | COL 3: Tier 3 Heavy | COL 4: Tier 4 Derelict
       ROW 1..4: Neo-Noir Alley | Dockside Industrial | Mos Karran Bazaar | Kharis Jakku Tarp-Stead!"""
    from PIL import Image, ImageDraw, ImageFont

    def _font(sz: int):
        for fp in (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ):
            if os.path.exists(fp):
                try:
                    return ImageFont.truetype(fp, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    def _font_reg(sz: int):
        for fp in (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ):
            if os.path.exists(fp):
                try:
                    return ImageFont.truetype(fp, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    # Keep 4-column sheet ultra-sharp yet compact (< 2.5 MB)
    tw = min(int(panel_w), 640)
    th = max(240, int(round(tw * (float(panel_h) / max(1.0, float(panel_w))))))
    pad = 10
    top_hdr = 74
    col_hdr = 38
    cell_hdr = 42
    n_rows = len(rows)
    n_cols = 4
    W = pad * (n_cols + 1) + tw * n_cols
    H = top_hdr + col_hdr + pad * (n_rows + 2) + (cell_hdr + th) * n_rows

    canvas = Image.new("RGB", (W, H), (9, 12, 18))
    dr = ImageDraw.Draw(canvas)

    dr.rectangle([0, 0, W, top_hdr], fill=(16, 22, 32))
    dr.rectangle([0, top_hdr - 3, W, top_hdr], fill=(244, 166, 58))
    dr.text(
        (18, 10),
        f"STREET VIBES — 4-TIER PROCEDURAL WEATHERING PROGRESSION ({pass_label})",
        fill=(244, 248, 255),
        font=_font(24),
    )
    dr.text(
        (18, 43),
        "Tier 1 Lived-In Baseline -> Tier 2 Frontier/Worn -> Tier 3 Heavy Grime/Sandblast -> Tier 4 Extreme Derelict | 100% Pure Shader-Level Puddles (Zero Raised Geometry)",
        fill=(170, 192, 214),
        font=_font_reg(14),
    )

    tier_cols = (
        ("TIER 1: LIVED-IN BASELINE", (22, 36, 48), (132, 206, 245)),
        ("TIER 2: FRONTIER / WORN", (24, 38, 36), (110, 224, 182)),
        ("TIER 3: HEAVY GRIME / SANDBLAST", (46, 32, 20), (248, 182, 76)),
        ("TIER 4: EXTREME DERELICT / SCORCHED", (52, 20, 22), (248, 108, 96)),
    )
    y_ch = top_hdr + pad // 2
    for ci, (ctitle, bg_c, fg_c) in enumerate(tier_cols):
        x0 = pad + ci * (tw + pad)
        dr.rectangle([x0, y_ch, x0 + tw, y_ch + col_hdr], fill=bg_c)
        dr.rectangle([x0, y_ch + col_hdr - 3, x0 + tw, y_ch + col_hdr], fill=fg_c)
        dr.text((x0 + 12, y_ch + 10), ctitle, fill=fg_c, font=_font(15))

    f_title = _font(13)
    f_sub = _font_reg(11)

    for ri, (shot, tier_entries) in enumerate(rows):
        y0 = top_hdr + col_hdr + pad + ri * (cell_hdr + th + pad)
        short_shot = shot.title.split(".", 1)[-1].strip() if "." in shot.title else shot.title
        for ci, (tname, png_path, st) in enumerate(tier_entries[:4]):
            x0 = pad + ci * (tw + pad)
            accent_c = tier_cols[ci][2]
            dr.rectangle([x0, y0, x0 + tw, y0 + cell_hdr], fill=(20, 26, 36))
            dr.rectangle([x0, y0, x0 + 5, y0 + cell_hdr], fill=accent_c)
            dr.text((x0 + 11, y0 + 5), f"{short_shot}  [T{ci + 1}]", fill=(242, 246, 252), font=f_title)
            wp_dict = st.get("weathering_profile") or pw.resolve_street_weathering(
                shot.shot_id, shot.mood, weathering_mode=tname,
            )
            sub = pw.format_weathering_badge(wp_dict) + f" | Clutter:{st.get('weathering_scatter', 0)}"
            dr.text((x0 + 11, y0 + 23), sub, fill=(166, 188, 208), font=f_sub)

            im = Image.open(png_path).convert("RGB")
            if im.size != (tw, th):
                im = im.resize((tw, th), Image.LANCZOS)
            canvas.paste(im, (x0, y0 + cell_hdr))
            dr.rectangle([x0, y0, x0 + tw - 1, y0 + cell_hdr + th - 1], outline=(48, 62, 82), width=1)

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    for q in (90, 84, 78):
        canvas.save(out_jpg, format="JPEG", quality=q, optimize=True)
        if out_jpg.stat().st_size <= 2400 * 1024:
            break
    print(f"[Showcase] Saved 4-Tier progression sheet {out_jpg} ({W}x{H}, {out_jpg.stat().st_size // 1024} KB)", flush=True)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    if argv is None:
        raw = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    else:
        raw = list(argv)
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    p.add_argument("--pass-label", default="PASS 2 WEATHERED")
    p.add_argument("--samples", type=int, default=56)
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--height", type=int, default=540)
    p.add_argument("--only", choices=("all", "meridian", "kharis"), default="all")
    p.add_argument(
        "--weathering-mode",
        choices=("weathered", "clean", *pw.WEATHERING_TIERS),
        default="weathered",
    )
    p.add_argument("--weathering-comparison", action="store_true", help="Render Clean vs Wealth-Weathered side-by-side comparison sheet")
    p.add_argument("--weathering-4tier", action="store_true", help="Render 4-Tier (T1 Baseline -> T4 Derelict) progression sheet")
    p.add_argument(
        "--parity-mode",
        action="store_true",
        help="Strict UE 5.8 parity: ZERO Blender-only ground planes, ZERO 3D scatter debris, 100% canonical material_spec.json PBR",
    )
    p.add_argument("--compose-only", action="store_true")
    p.add_argument("--skip-existing", action="store_true")
    p.add_argument("--dry-run", action="store_true", help="Validate shot configs, profiles & facade recipes without Blender")
    return p.parse_args(raw)


def _compose_all_from_disk(
    out_dir: Path,
    pass_label: str,
    width: int,
    height: int,
    only: str,
    *,
    weathering_comparison: bool = False,
    weathering_4tier: bool = False,
) -> None:
    if weathering_4tier:
        rep_path = out_dir / "weathering_4tier_report.json"
        report = json.loads(rep_path.read_text(encoding="utf-8")) if rep_path.is_file() else {"shots": {}}
        panels_dir = out_dir / "panels"
        shots_by_id = {s.shot_id: s for s in SHOTS}
        tier_rows = []
        for sid in WEATHERING_COMPARISON_SHOT_IDS:
            shot = shots_by_id[sid]
            if only != "all" and shot.sheet != only:
                continue
            entries = []
            for tname in pw.WEATHERING_TIERS:
                p_t = panels_dir / f"{sid}_{tname}.png"
                if p_t.is_file():
                    entries.append((tname, p_t, report.get("shots", {}).get(f"{sid}_{tname}", {})))
            if len(entries) == 4:
                tier_rows.append((shot, entries))
        if tier_rows:
            compose_weathering_4tier_sheet(
                tier_rows,
                out_dir / "street_vibe_weathering_4tier_sheet.jpg",
                pass_label=pass_label,
                panel_w=width,
                panel_h=height,
            )
        return

    rep_path = out_dir / ("weathering_comparison_report.json" if weathering_comparison else "showcase_render_report.json")
    report = json.loads(rep_path.read_text(encoding="utf-8")) if rep_path.is_file() else {"shots": {}}
    panels_dir = out_dir / "panels"

    if weathering_comparison:
        shots_by_id = {s.shot_id: s for s in SHOTS}
        comp_rows = []
        for sid in WEATHERING_COMPARISON_SHOT_IDS:
            shot = shots_by_id[sid]
            if only != "all" and shot.sheet != only:
                continue
            p_clean = panels_dir / f"{sid}_clean.png"
            p_weath = panels_dir / f"{sid}_weathered.png"
            if p_clean.is_file() and p_weath.is_file():
                st_c = report.get("shots", {}).get(f"{sid}_clean", {})
                st_w = report.get("shots", {}).get(f"{sid}_weathered", {})
                comp_rows.append((shot, p_clean, p_weath, st_c, st_w))
        if comp_rows:
            compose_weathering_comparison_sheet(
                comp_rows,
                out_dir / "street_vibe_weathering_comparison_sheet.jpg",
                pass_label=pass_label,
                panel_w=width,
                panel_h=height,
            )
        return

    by_sheet: dict[str, list[tuple[ShotSpec, Path, dict[str, Any]]]] = {"meridian": [], "kharis": []}
    for shot in SHOTS:
        if only != "all" and shot.sheet != only:
            continue
        p = panels_dir / f"{shot.shot_id}.png"
        if p.is_file():
            stats = report.get("shots", {}).get(
                shot.shot_id,
                {"placed_instances": 0, "vibe_props": 0, "jakku_props": 0, "site_lights": 0},
            )
            by_sheet[shot.sheet].append((shot, p, stats))

    if by_sheet["meridian"]:
        compose_2x2_sheet(
            f"PORT MERIDIAN STREET 'VIBE' SHOWCASE ({pass_label}) — EYE-LEVEL 1.68M CYCLES OPTIX",
            "Real meridian_v2.json Tier-3 GLBs & Practical Lights | Palette Architectural PBR + Wealth/Biome Procedural Weathering",
            by_sheet["meridian"],
            out_dir / "street_vibe_meridian_sheet.jpg",
            panel_w=width,
            panel_h=height,
        )
    if by_sheet["kharis"]:
        compose_2x2_sheet(
            f"MOS KARRAN & KHARIS JAKKU VILLAGE SHOWCASE ({pass_label}) — EYE-LEVEL 1.68M CYCLES OPTIX",
            "Real mos_karran_v2.json, kharis_loc_03 & kharis_loc_10 Tier-3 GLBs | Sandblasted Desert Adobe, Windblown Sand Drifts & Warm Lanterns",
            by_sheet["kharis"],
            out_dir / "street_vibe_kharis_jakku_sheet.jpg",
            panel_w=width,
            panel_h=height,
        )


def run_dry_check(
    only: str = "all",
    weathering_comparison: bool = False,
    weathering_4tier: bool = False,
    parity_mode: bool = False,
) -> dict[str, Any]:
    shots = [s for s in SHOTS if only == "all" or s.sheet == only]
    if weathering_comparison or weathering_4tier:
        shots = [s for s in shots if s.shot_id in WEATHERING_COMPARISON_SHOT_IDS]
    out_shots = {}
    for s in shots:
        if weathering_4tier:
            tiers_d = {}
            for tname in pw.WEATHERING_TIERS:
                tp = pw.resolve_street_weathering(s.shot_id, s.mood, weathering_mode=tname)
                tiers_d[tname] = {k: tp[k] for k in pw.WEATHERING_VECTORS}
            out_shots[s.shot_id] = {
                "sheet": s.sheet,
                "site_json_exists": (PLACES_DIR / s.site_json).is_file(),
                "tiers": tiers_d,
            }
        else:
            weath = pw.resolve_street_weathering(s.shot_id, s.mood, weathering_mode="weathered")
            clean = pw.resolve_street_weathering(s.shot_id, s.mood, weathering_mode="clean")
            out_shots[s.shot_id] = {
                "sheet": s.sheet,
                "site_json_exists": (PLACES_DIR / s.site_json).is_file(),
                "clean": {k: clean[k] for k in pw.WEATHERING_VECTORS},
                "weathered": {k: weath[k] for k in pw.WEATHERING_VECTORS},
            }
    res: dict[str, Any] = {
        "mode": "weathering_4tier" if weathering_4tier else ("weathering_comparison" if weathering_comparison else "standard"),
        "parity_mode": parity_mode,
        "zero_blender_only_ground_planes": parity_mode,
        "zero_blender_only_scatter": parity_mode,
        "material_source": "Content/Data/material_spec.json" if parity_mode else "procedural_weathering",
        "shot_count": len(out_shots),
        "tiers": list(pw.WEATHERING_TIERS),
        "comparison_shots": list(WEATHERING_COMPARISON_SHOT_IDS),
        "shots": out_shots,
    }
    if parity_mode:
        res["spec_summary"] = smsl.summarize_spec_parity()
    return res


def main() -> int:
    args = _parse_args()
    if args.dry_run:
        print(
            json.dumps(
                run_dry_check(
                    args.only,
                    args.weathering_comparison,
                    args.weathering_4tier,
                    parity_mode=args.parity_mode,
                ),
                indent=2,
            )
        )
        return 0

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.compose_only:
        _compose_all_from_disk(
            out_dir, args.pass_label, args.width, args.height, args.only,
            weathering_comparison=args.weathering_comparison,
            weathering_4tier=args.weathering_4tier,
        )
        return 0

    panels_dir = out_dir / "panels"
    panels_dir.mkdir(parents=True, exist_ok=True)

    glb_index = build_glb_index()
    print(f"[Showcase] Indexed {len(glb_index)} Tier-3 GLBs under {GEN_DIR}", flush=True)

    site_cache: dict[str, dict[str, Any]] = {}

    if args.weathering_4tier:
        rep_path = out_dir / "weathering_4tier_report.json"
        existing_rep = json.loads(rep_path.read_text(encoding="utf-8")) if rep_path.is_file() else {}
        report: dict[str, Any] = {
            "pass_label": args.pass_label,
            "mode": "weathering_4tier",
            "parity_mode": args.parity_mode,
            "tiers": list(pw.WEATHERING_TIERS),
            "shots": dict(existing_rep.get("shots", {})),
        }
        shots_by_id = {s.shot_id: s for s in SHOTS}
        for sid in WEATHERING_COMPARISON_SHOT_IDS:
            shot = shots_by_id[sid]
            if args.only != "all" and shot.sheet != args.only:
                continue
            if shot.site_json not in site_cache:
                site_cache[shot.site_json] = json.loads((PLACES_DIR / shot.site_json).read_text(encoding="utf-8"))
            for tname in pw.WEATHERING_TIERS:
                key = f"{sid}_{tname}"
                out_png = panels_dir / f"{key}.png"
                if args.skip_existing and out_png.is_file() and key in report["shots"]:
                    print(f"[Showcase] Skipping existing {key}", flush=True)
                    continue
                stats = render_single_shot(
                    shot,
                    site_cache[shot.site_json],
                    glb_index,
                    out_png,
                    width=args.width,
                    height=args.height,
                    samples=args.samples,
                    weathering_mode=tname,
                    parity_mode=args.parity_mode,
                )
                report["shots"][key] = stats
        rep_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    elif args.weathering_comparison:
        rep_path = out_dir / "weathering_comparison_report.json"
        existing_rep = json.loads(rep_path.read_text(encoding="utf-8")) if rep_path.is_file() else {}
        report = {
            "pass_label": args.pass_label,
            "mode": "weathering_comparison",
            "parity_mode": args.parity_mode,
            "shots": dict(existing_rep.get("shots", {})),
        }
        shots_by_id = {s.shot_id: s for s in SHOTS}
        for sid in WEATHERING_COMPARISON_SHOT_IDS:
            shot = shots_by_id[sid]
            if args.only != "all" and shot.sheet != args.only:
                continue
            if shot.site_json not in site_cache:
                site_cache[shot.site_json] = json.loads((PLACES_DIR / shot.site_json).read_text(encoding="utf-8"))
            for wmode in ("clean", "weathered"):
                key = f"{sid}_{wmode}"
                out_png = panels_dir / f"{key}.png"
                if args.skip_existing and out_png.is_file() and key in report["shots"]:
                    print(f"[Showcase] Skipping existing {key}", flush=True)
                    continue
                stats = render_single_shot(
                    shot,
                    site_cache[shot.site_json],
                    glb_index,
                    out_png,
                    width=args.width,
                    height=args.height,
                    samples=args.samples,
                    weathering_mode=wmode,
                    parity_mode=args.parity_mode,
                )
                report["shots"][key] = stats
        rep_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    else:
        rep_path = out_dir / "showcase_render_report.json"
        existing_rep = json.loads(rep_path.read_text(encoding="utf-8")) if rep_path.is_file() else {}
        report = {
            "pass_label": args.pass_label,
            "weathering_mode": args.weathering_mode,
            "parity_mode": args.parity_mode,
            "shots": dict(existing_rep.get("shots", {})),
        }

        for shot in SHOTS:
            if args.only != "all" and shot.sheet != args.only:
                continue
            out_png = panels_dir / f"{shot.shot_id}.png"
            if args.skip_existing and out_png.is_file():
                print(f"[Showcase] Skipping existing {shot.shot_id}", flush=True)
                continue
            if shot.site_json not in site_cache:
                site_cache[shot.site_json] = json.loads((PLACES_DIR / shot.site_json).read_text(encoding="utf-8"))
            stats = render_single_shot(
                shot,
                site_cache[shot.site_json],
                glb_index,
                out_png,
                width=args.width,
                height=args.height,
                samples=args.samples,
                weathering_mode=args.weathering_mode,
                parity_mode=args.parity_mode,
            )
            report["shots"][shot.shot_id] = stats

        rep_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    try:
        import PIL  # noqa: F401
        _compose_all_from_disk(
            out_dir, args.pass_label, args.width, args.height, args.only,
            weathering_comparison=args.weathering_comparison,
            weathering_4tier=args.weathering_4tier,
        )
    except ImportError:
        py_bin = "/usr/bin/python3" if os.path.exists("/usr/bin/python3") else "python3"
        cmd = [
            py_bin,
            str(Path(__file__).resolve()),
            "--compose-only",
            "--out-dir",
            str(out_dir),
            "--pass-label",
            args.pass_label,
            "--width",
            str(args.width),
            "--height",
            str(args.height),
            "--only",
            args.only,
        ]
        if args.weathering_comparison:
            cmd.append("--weathering-comparison")
        if args.weathering_4tier:
            cmd.append("--weathering-4tier")
        subprocess.run(cmd, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
