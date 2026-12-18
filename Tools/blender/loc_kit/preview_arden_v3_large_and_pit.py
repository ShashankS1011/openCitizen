#!/usr/bin/env python3
"""Arden V3 Scale Calibration, Engineered Walkable Open-Pit & TRUE Large Showcase Renderer
(Cycles OptiX on AWS NVIDIA L4 GPU — 1600x900 full scanned PBR!).

Renders ALL 4 required V3 showcase shots + 2x2 contact sheet into
`SourceAssets/generated/arden/v3_large_audit/`:

  1. ard_v3_1_engineered_open_pit_aerial.jpg      — Deepvein Gorge (`arden_loc_45`, TRUE Large ~1.11 km)
  2. ard_v3_2_eye_level_pit_scaffolding_descent.jpg — HUMAN EYE-LEVEL (Z=-18.25m on pit scaffolding looking
                                                    down to -48m plasma bore & up to quarry pads/sky-bridge!)
  3. ard_v3_3_true_large_military_superbase.jpg   — Citadel Vanguard (`arden_loc_43`, TRUE Large ~1.15 km)
  4. ard_v3_4_true_large_regional_megatown.jpg    — Highreach Regional Town (`arden_loc_47`, TRUE Large ~1.05 km)
  + ard_v3_contact_sheet_2x2.jpg

ALWAYS run on live NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_arden_v3_large_and_pit.py \\
      --sync-in Content/Places --sync-in Tools/blender/loc_kit/mine_pit_kit.py \\
      --sync-in SourceAssets/generated/loc_kit/mine_pit_kit \\
      --sync-out SourceAssets/generated/arden/v3_large_audit -- --samples 64
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from pathlib import Path
from typing import Any

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector

THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parents[2]
if str(THIS_DIR.parent) not in sys.path:
    sys.path.insert(0, str(THIS_DIR.parent))

from loc_kit import arden_outpost_v1_kit as ard  # noqa: E402
from loc_kit import cargo_hub_v1_kit as cg1  # noqa: E402
from loc_kit import groundworks_kit as gw  # noqa: E402
from loc_kit import macro_arch_kit as mac  # noqa: E402
from loc_kit import megacity_v6_kit as mc6  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_hangar_armory as mkh  # noqa: E402
from loc_kit import micro_kit_living_civic as mkl  # noqa: E402
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import micro_kit_variants_wave2 as mkv2  # noqa: E402
from loc_kit import military_v3_components as mc3  # noqa: E402
from loc_kit import military_v4_5_composer as m45  # noqa: E402
from loc_kit import military_v4_composer as m4  # noqa: E402
from loc_kit import mine_pit_kit as mp  # noqa: E402
from loc_kit import mine_v3_kit as mn3  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import refinery_v3_kit as rf3  # noqa: E402
from loc_kit import starport_town_v2_kit as st2  # noqa: E402
from loc_kit import preview_arden_deep_audit as v25  # noqa: E402

REGISTRY_PATH = REPO_ROOT / "SourceAssets" / "generated" / "modular_master_registry.json"
GW_MANIFEST_PATH = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "groundworks_kit" / "groundworks_kit_manifest.json"
MP_MANIFEST_PATH = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "mine_pit_kit" / "mine_pit_kit_manifest.json"
PLACES_DIR = REPO_ROOT / "Content" / "Places"
OUT_DIR = REPO_ROOT / "SourceAssets" / "generated" / "arden" / "v3_large_audit"


# ===========================================================================
# 1. Extended Full-PBR Mesh Library (Adds `mine_pit_kit` to V2.5 PBR Library!)
# ===========================================================================
class ArdenV3PBRMeshLibrary(v25.DeepAuditPBRMeshLibrary):
    def __init__(self) -> None:
        super().__init__()
        mp_man = json.loads(MP_MANIFEST_PATH.read_text(encoding="utf-8"))
        for p in mp_man["parts"]:
            self.reg_by_id[p["id"]] = {"culture": "mine_pit_kit", **p}

    def ensure_kit(self, culture: str, needed_ids: list[str] | None = None, *, visual_theme: str = "concord_civic") -> None:
        if culture == "mine_pit_kit":
            if "mine_pit_kit" in self.caches and len(self.caches["mine_pit_kit"]) >= 6:
                return
            t0 = time.time()
            mats = mp.build_mine_pit_materials()
            built, _man = mp.build_mine_pit_kit_cache(mats, export_dir=None, verbose=False)
            self._mark_persistent(built)
            self.caches["mine_pit_kit"] = built
            print(f"  [PBR-KIT] Built 'mine_pit_kit' (+{len(built)} meshes) in {time.time() - t0:.1f}s", flush=True)
            return
        super().ensure_kit(culture, needed_ids, visual_theme=visual_theme)


# ===========================================================================
# 2. Bespoke Large-Scale Sculpted Terrain (1.1-1.3 km Complexes + Exact -48m Pit!)
# ===========================================================================
def _smoothstep(e0: float, e1: float, x: float) -> float:
    if abs(e1 - e0) < 1e-6:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _ridged_mountain(x: float, y: float) -> float:
    wx = x + 48.0 * math.sin(y * 0.0034 + 0.4)
    wy = y + 48.0 * math.cos(x * 0.0032 - 0.8)
    r1 = 1.0 - abs(math.sin(wx * 0.0024 + wy * 0.0018 + 0.6))
    r2 = 1.0 - abs(math.sin(wx * 0.0056 - wy * 0.0044 + 1.9))
    r3 = 1.0 - abs(math.sin(wx * 0.0125 + wy * 0.0110 - 0.5))
    r4 = 1.0 - abs(math.cos(wx * 0.0260 - wy * 0.0210 + 1.1))
    ridge = (r1 ** 1.8) * 68.0 + (r2 ** 2.0) * 32.0 + (r3 ** 2.1) * 14.0 + (r4 ** 2.0) * 5.0
    broad = 20.0 * math.sin(wx * 0.0019 - 0.4) * math.cos(wy * 0.0018 + 0.7)
    return ridge + broad


def make_v3_landscape_material(kind: str) -> bpy.types.Material:
    mat_name = f"MAT_ArdenV3Landscape_{kind}"
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.24
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    mats_meta = pbr.list_available_materials()
    rock_maps = mats_meta.get("cliff_rock", {}).get("maps", {})

    def _box_rock(key: str, cs: str, scale: float):
        rel = rock_maps.get(key)
        if not rel:
            return None
        path = pbr.PBR_LIB_DIR / rel
        if not path.exists():
            return None
        mp_n = nt.nodes.new("ShaderNodeMapping")
        mp_n.inputs["Scale"].default_value = (scale, scale, scale)
        nt.links.new(geom.outputs["Position"], mp_n.inputs["Vector"])
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = pbr._load_image_cached(path, colorspace=cs)
        tex.projection = "BOX"
        tex.projection_blend = 0.28
        nt.links.new(mp_n.outputs["Vector"], tex.inputs["Vector"])
        return tex

    rc_macro = _box_rock("col", "sRGB", 0.022)
    rc_det = _box_rock("col", "sRGB", 0.14)
    rd_macro = _box_rock("disp", "Non-Color", 0.022)
    rd_det = _box_rock("disp", "Non-Color", 0.14)

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.018
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 0.50
    n_micro.inputs["Detail"].default_value = 10.0
    n_micro.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], n_micro.inputs["Vector"])

    palettes = {
        "large_open_pit":         ((0.028, 0.064, 0.022, 1.0), (0.060, 0.086, 0.032, 1.0), (0.27, 0.24, 0.21)),
        "large_military_superbase": ((0.030, 0.066, 0.024, 1.0), (0.064, 0.090, 0.034, 1.0), (0.31, 0.33, 0.36)),
        "large_regional_megatown":  ((0.030, 0.080, 0.022, 1.0), (0.068, 0.112, 0.034, 1.0), (0.37, 0.38, 0.36)),
    }
    grass_a, grass_b, rock_tint = palettes[kind]

    mix_grass = nt.nodes.new("ShaderNodeMix")
    mix_grass.data_type = "RGBA"
    mix_grass.inputs["A"].default_value = grass_a
    mix_grass.inputs["B"].default_value = grass_b
    nt.links.new(n_macro.outputs["Fac"], mix_grass.inputs["Factor"])

    if rc_macro is not None and rc_det is not None:
        rock_mix = pbr._mix_rgba(nt, "MIX", 0.45, rc_macro.outputs["Color"], rc_det.outputs["Color"])
        rock_sock = pbr._mix_rgba(nt, "MULTIPLY", 1.0, rock_mix, rock_tint)
    else:
        rock_sock = (*rock_tint, 1.0)

    slope_ramp = nt.nodes.new("ShaderNodeValToRGB")
    slope_ramp.color_ramp.elements[0].position = 0.76
    slope_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    slope_ramp.color_ramp.elements[1].position = 0.93
    slope_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep_n.outputs["Z"], slope_ramp.inputs["Fac"])

    mix_rock = nt.nodes.new("ShaderNodeMix")
    mix_rock.data_type = "RGBA"
    nt.links.new(slope_ramp.outputs["Color"], mix_rock.inputs["Factor"])
    nt.links.new(mix_grass.outputs["Result"], mix_rock.inputs["A"])
    if isinstance(rock_sock, tuple):
        mix_rock.inputs["B"].default_value = rock_sock
    else:
        nt.links.new(rock_sock, mix_rock.inputs["B"])
    surf_col = mix_rock.outputs["Result"]

    # For large_open_pit: expose dark quarried basalt/shale across the entire -48m pit & blasted quarry rims!
    if kind == "large_open_pit":
        pit_mr = nt.nodes.new("ShaderNodeMapRange")
        pit_mr.clamp = True
        pit_mr.inputs["From Min"].default_value = -2.0
        pit_mr.inputs["From Max"].default_value = -0.35
        pit_mr.inputs["To Min"].default_value = 0.99
        pit_mr.inputs["To Max"].default_value = 0.0
        nt.links.new(sep_p.outputs["Z"], pit_mr.inputs["Value"])

        comb_xy = nt.nodes.new("ShaderNodeCombineXYZ")
        comb_xy.inputs["Z"].default_value = 0.0
        nt.links.new(sep_p.outputs["X"], comb_xy.inputs["X"])
        nt.links.new(sep_p.outputs["Y"], comb_xy.inputs["Y"])

        dist_p1 = nt.nodes.new("ShaderNodeVectorMath")
        dist_p1.operation = "DISTANCE"
        dist_p1.inputs[1].default_value = (-236.0, 0.0, 0.0)
        nt.links.new(comb_xy.outputs["Vector"], dist_p1.inputs[0])
        rim_mr1 = nt.nodes.new("ShaderNodeMapRange")
        rim_mr1.clamp = True
        rim_mr1.inputs["From Min"].default_value = 96.0
        rim_mr1.inputs["From Max"].default_value = 148.0
        rim_mr1.inputs["To Min"].default_value = 0.94
        rim_mr1.inputs["To Max"].default_value = 0.0
        nt.links.new(dist_p1.outputs["Value"], rim_mr1.inputs["Value"])

        dist_p2 = nt.nodes.new("ShaderNodeVectorMath")
        dist_p2.operation = "DISTANCE"
        dist_p2.inputs[1].default_value = (-436.0, 128.0, 0.0)
        nt.links.new(comb_xy.outputs["Vector"], dist_p2.inputs[0])
        rim_mr2 = nt.nodes.new("ShaderNodeMapRange")
        rim_mr2.clamp = True
        rim_mr2.inputs["From Min"].default_value = 44.0
        rim_mr2.inputs["From Max"].default_value = 72.0
        rim_mr2.inputs["To Min"].default_value = 0.90
        rim_mr2.inputs["To Max"].default_value = 0.0
        nt.links.new(dist_p2.outputs["Value"], rim_mr2.inputs["Value"])

        mx1 = nt.nodes.new("ShaderNodeMath")
        mx1.operation = "MAXIMUM"
        nt.links.new(pit_mr.outputs["Result"], mx1.inputs[0])
        nt.links.new(rim_mr1.outputs["Result"], mx1.inputs[1])
        mx2 = nt.nodes.new("ShaderNodeMath")
        mx2.operation = "MAXIMUM"
        nt.links.new(mx1.outputs["Value"], mx2.inputs[0])
        nt.links.new(rim_mr2.outputs["Result"], mx2.inputs[1])

        mix_pit = nt.nodes.new("ShaderNodeMix")
        mix_pit.data_type = "RGBA"
        nt.links.new(mx2.outputs["Value"], mix_pit.inputs["Factor"])
        nt.links.new(surf_col, mix_pit.inputs["A"])
        if isinstance(rock_sock, tuple):
            mix_pit.inputs["B"].default_value = rock_sock
        else:
            nt.links.new(rock_sock, mix_pit.inputs["B"])
        surf_col = mix_pit.outputs["Result"]

    mix_det = nt.nodes.new("ShaderNodeMix")
    mix_det.data_type = "RGBA"
    mix_det.blend_type = "MULTIPLY"
    mix_det.inputs["Factor"].default_value = 0.34
    nt.links.new(surf_col, mix_det.inputs["A"])
    nt.links.new(n_micro.outputs["Color"], mix_det.inputs["B"])
    nt.links.new(mix_det.outputs["Result"], bsdf.inputs["Base Color"])

    normal_sock = None
    if rd_macro is not None:
        b1 = nt.nodes.new("ShaderNodeBump")
        b1.inputs["Strength"].default_value = 0.72
        b1.inputs["Distance"].default_value = 0.85
        nt.links.new(rd_macro.outputs["Color"], b1.inputs["Height"])
        normal_sock = b1.outputs["Normal"]
    if rd_det is not None:
        b2 = nt.nodes.new("ShaderNodeBump")
        b2.inputs["Strength"].default_value = 0.56
        b2.inputs["Distance"].default_value = 0.25
        nt.links.new(rd_det.outputs["Color"], b2.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, b2.inputs["Normal"])
        normal_sock = b2.outputs["Normal"]
    b3 = nt.nodes.new("ShaderNodeBump")
    b3.inputs["Strength"].default_value = 0.38
    b3.inputs["Distance"].default_value = 0.20
    nt.links.new(n_micro.outputs["Fac"], b3.inputs["Height"])
    if normal_sock is not None:
        nt.links.new(normal_sock, b3.inputs["Normal"])
    nt.links.new(b3.outputs["Normal"], bsdf.inputs["Normal"])

    mat.use_fake_user = True
    return mat


def build_v3_terrain(scene: bpy.types.Scene, kind: str) -> bpy.types.Object:
    """Sculpts crisp 4 km ridged Arden alpine terrain matching each TRUE Large 1.1-1.3 km complex!"""
    extent, grid_n = 2100.0, 320
    mesh = bpy.data.meshes.new(f"ArdenV3Terrain_{kind}")
    bm = bmesh.new()
    step = (2.0 * extent) / grid_n
    verts = []

    for iy in range(grid_n + 1):
        row = []
        y = -extent + iy * step
        for ix in range(grid_n + 1):
            x = -extent + ix * step
            rmtn = _ridged_mountain(x, y)

            if kind == "large_open_pit":
                # Deepvein Gorge (`arden_loc_45`, 1.11 km valley: X in [-490..+610], Y in [-240..+240]!)
                # Base rolling canyon mountains around the 1.1 km valley
                valley_mask = (1.0 - _smoothstep(540.0, 740.0, abs(x - 60.0))) * (1.0 - _smoothstep(185.0, 340.0, abs(y)))
                bg_hills = (1.0 - valley_mask) * (24.0 + rmtn * 1.45)
                north_cliff = _smoothstep(126.0, 170.0, y) * (32.0 + rmtn * 0.45) * (1.0 - _smoothstep(70.0, 150.0, abs(x + 260.0)))
                z = -0.26 + bg_hills + north_cliff

                # Stepped Smelter Bench (X in [98..276], Y in [-100..+100]) -> Z = +3.34m
                smelter_m = (
                    _smoothstep(90.0, 102.0, x) * (1.0 - _smoothstep(270.0, 284.0, x))
                    * (1.0 - _smoothstep(94.0, 112.0, abs(y)))
                )
                z = z * (1.0 - smelter_m) + 3.34 * smelter_m

                # Keep the entire industrial floor corridor clean below Z = -0.26m where needed
                if x < 92.0 or x > 282.0:
                    flat_m = (1.0 - _smoothstep(555.0, 665.0, abs(x - 60.0))) * (1.0 - _smoothstep(155.0, 215.0, abs(y)))
                    if y < 126.0:
                        z = z * (1.0 - flat_m) + (-0.26) * flat_m

                # EXACT 3-TIER STEPPED OPEN-PIT EXCAVATION AT (-236.0, 0.0) matching `mine_pit_kit` walls!
                # Tier 0 Wall at R=80 (0 -> -16), Tier 1 Wall at R=64 (-16 -> -32), Tier 2 Wall at R=48 (-32 -> -48)!
                cheb = max(abs(x + 236.0), abs(y))
                if cheb < 86.0:
                    # Smoothly step straight down just INSIDE each concrete retaining wall (so wall back-embed swallows transition!)
                    drop1 = (1.0 - _smoothstep(77.5, 81.5, cheb)) * 16.0
                    drop2 = (1.0 - _smoothstep(61.5, 65.5, cheb)) * 16.0
                    drop3 = (1.0 - _smoothstep(45.5, 49.5, cheb)) * 16.0
                    pit_z = -0.28 - drop1 - drop2 - drop3
                    z = min(z, pit_z)

                # Auxiliary Satellite Pit at (-436.0, +128.0) -> -16.35m!
                cheb_aux = max(abs(x + 436.0), abs(y - 128.0))
                if cheb_aux < 40.0:
                    z = min(z, -0.28 - (1.0 - _smoothstep(29.5, 34.0, cheb_aux)) * 16.2)

            elif kind == "large_military_superbase":
                # Citadel Vanguard (`arden_loc_43`, 1.15 km highland massif: X in [-420..+780], Y in [-340..+340]!)
                # Sweeping alpine peaks surrounding the entire super-base
                base_mask = (1.0 - _smoothstep(640.0, 880.0, abs(x - 180.0))) * (1.0 - _smoothstep(300.0, 480.0, abs(y)))
                outer_peaks = (1.0 - base_mask) * (36.0 + rmtn * 1.65)
                east_ridge = _smoothstep(750.0, 1150.0, x) * (58.0 + rmtn * 1.4)

                # Stepped Military Base Terraces along X:
                # Flight Apron (X < +12): Z = -0.24
                # Lower Bastion & SE Logistics (+16..+520, Y < -56 or X < +100): Z = +3.36
                # Upper Command Citadel & NE Barracks (+104..+510, Y > -56): Z = +6.95
                # Mountain Radar Citadel (+595..+760, |Y| < 90): Z = +17.75
                t_mid = _smoothstep(8.0, 20.0, x) * 3.60
                t_cit = _smoothstep(96.0, 108.0, x) * _smoothstep(-68.0, -48.0, y) * 3.60
                t_rad = _smoothstep(500.0, 602.0, x) * (1.0 - _smoothstep(105.0, 210.0, abs(y))) * 10.80
                z = -0.24 + t_mid + t_cit + t_rad + outer_peaks + east_ridge

                # Protect flat terraces from outer mountain bleed
                if x < 12.0:
                    apron_m = (1.0 - _smoothstep(160.0, 220.0, abs(x + 140.0))) * (1.0 - _smoothstep(260.0, 325.0, abs(y)))
                    z = z * (1.0 - apron_m) + (-0.24) * apron_m
                # Sweeping dramatic alpine gorge dropping -36m directly beneath BOTH twin cantilevered carrier decks!
                gorge_x = _smoothstep(-264.0, -312.0, x) * (1.0 - _smoothstep(-520.0, -760.0, x))
                gorge_y = 1.0 - _smoothstep(165.0, 212.0, abs(y))
                z -= gorge_x * gorge_y * 36.0
                # Ensure SE Logistics yard stays cleanly at Z=+3.36 and NE Barracks/Citadel cleanly at Z=+6.95
                se_m = _smoothstep(260.0, 280.0, x) * (1.0 - _smoothstep(515.0, 560.0, x)) * _smoothstep(-270.0, -240.0, y) * (1.0 - _smoothstep(-64.0, -48.0, y))
                z = z * (1.0 - se_m) + 3.36 * se_m
                ne_m = _smoothstep(106.0, 120.0, x) * (1.0 - _smoothstep(505.0, 545.0, x)) * _smoothstep(-48.0, -32.0, y) * (1.0 - _smoothstep(255.0, 295.0, y))
                z = z * (1.0 - ne_m) + 6.95 * ne_m
                rad_m = _smoothstep(596.0, 610.0, x) * (1.0 - _smoothstep(742.0, 775.0, x)) * (1.0 - _smoothstep(72.0, 108.0, abs(y)))
                z = z * (1.0 - rad_m) + 17.75 * rad_m

            else:  # large_regional_megatown (Highreach `arden_loc_47`, 1.05 km valley!)
                town_mask = (1.0 - _smoothstep(580.0, 820.0, abs(x - 20.0))) * (1.0 - _smoothstep(340.0, 520.0, abs(y)))
                outer_hills = (1.0 - town_mask) * (28.0 + rmtn * 1.45)
                east_ridge = _smoothstep(610.0, 1050.0, x) * (48.0 + rmtn * 1.35)

                t1 = _smoothstep(148.0, 160.0, x) * 3.58
                t2 = _smoothstep(216.0, 228.0, x) * 3.58
                t3 = _smoothstep(468.0, 492.0, x) * 3.58
                z = -0.24 + t1 + t2 + t3 + outer_hills + east_ridge

                # Keep wide West starport, civic core, south freight & north residential meadows cleanly flat at Z=-0.24
                if x < 150.0:
                    core_m = (1.0 - _smoothstep(340.0, 410.0, abs(x + 185.0))) * (1.0 - _smoothstep(335.0, 410.0, abs(y)))
                    z = z * (1.0 - core_m) + (-0.24) * core_m
                cap_m = _smoothstep(224.0, 236.0, x) * (1.0 - _smoothstep(462.0, 488.0, x)) * (1.0 - _smoothstep(175.0, 235.0, abs(y)))
                z = z * (1.0 - cap_m) + 6.94 * cap_m
                obs_m = _smoothstep(488.0, 502.0, x) * (1.0 - _smoothstep(595.0, 645.0, x)) * (1.0 - _smoothstep(95.0, 145.0, abs(y)))
                z = z * (1.0 - obs_m) + 10.52 * obs_m

            row.append(bm.verts.new((x, y, z)))
        verts.append(row)

    for iy in range(grid_n):
        for ix in range(grid_n):
            bm.faces.new((verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]))
    bm.normal_update()
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(f"ArdenV3Terrain_{kind}", mesh)
    obj.data.materials.append(make_v3_landscape_material(kind))
    scene.collection.objects.link(obj)
    return obj


# ===========================================================================
# 3. 2x2 Contact Sheet Builder
# ===========================================================================
def build_contact_sheet_2x2(image_paths: list[Path], out_path: Path) -> None:
    tw, th = 800, 450
    W, H = tw * 2, th * 2
    canvas = np.zeros((H, W, 4), dtype=np.float32)
    canvas[:, :, 3] = 1.0
    for idx, p in enumerate(image_paths[:4]):
        if not p.is_file():
            continue
        im = bpy.data.images.load(str(p), check_existing=False)
        im.scale(tw, th)
        px = np.array(im.pixels[:], dtype=np.float32).reshape((th, tw, 4))
        bpy.data.images.remove(im)
        col = idx % 2
        row = 1 - (idx // 2)
        canvas[row * th : (row + 1) * th, col * tw : (col + 1) * tw, :] = px
    out_im = bpy.data.images.new("ArdenV3Sheet2x2", width=W, height=H, alpha=False)
    out_im.pixels.foreach_set(canvas.ravel())
    out_im.filepath_raw = str(out_path)
    out_im.file_format = "JPEG"
    out_im.save()
    bpy.data.images.remove(out_im)
    print(f"[V3-AUDIT] Saved 2x2 contact sheet -> {out_path}", flush=True)


# ===========================================================================
# 4. ALL 4 REQUIRED V3 SHOWCASE SHOTS (1600x900 Full Scanned PBR Cycles OptiX!)
# ===========================================================================
V3_SHOWCASE_SHOTS: list[dict[str, Any]] = [
    {
        "out": "ard_v3_1_engineered_open_pit_aerial.jpg",
        "site": "arden_loc_45.json",
        "terrain_kind": "large_open_pit",
        "eye": (-430.0, -325.0, 210.0),
        "target": (-20.0, 8.0, -14.0),
        "lens": 25.0,
        "sun_elev": 29.0,
        "sun_azim": -50.0,
        "exposure": 0.16,
        "wyvern_pads": (0, 1, 2, 4),
        "wyvern_yaws": {0: 180.0, 1: 168.0, 2: 90.0, 4: -90.0},
        "forest_r": 1250.0,
        "forest_count": 980,
        "forest_scale": (0.95, 1.55),
        "tree_margin": 4.5,
        "min_z": -0.5,
        "extra_lights": [
            ((-236.0, 0.0, -40.0), (0.14, 0.88, 1.0), 420000.0, 10.0),
            ((-236.0, 0.0, -18.0), (0.16, 0.84, 1.0), 220000.0, 8.0),
            ((-270.0, -56.0, -18.0), (1.00, 0.70, 0.28), 180000.0, 6.0),
            ((-270.0, -40.0, -36.0), (1.00, 0.68, 0.26), 180000.0, 6.0),
            ((-202.0, 56.0, -24.0), (1.00, 0.70, 0.28), 160000.0, 6.0),
        ],
    },
    {
        "out": "ard_v3_2_eye_level_pit_scaffolding_descent.jpg",
        "site": "arden_loc_45.json",
        "terrain_kind": "large_open_pit",
        # HUMAN EYE-LEVEL standing right on the bolted grated-steel Terrace-1 pit catwalk (Z = -16.0 + 1.80m eye)!
        # Zero obstructing beams: brushed-steel handrail & warm glowing catwalk arch lead straight into the
        # Tower 2 switchback descent stairs on the right, while left/center opens 100% unobstructed across the
        # glowing -48m plasma-bore chamber, twin inclined ore conveyors, stepped rock-bolted walls & soaring bore-bridge!
        "eye": (-287.8, -58.4, -14.20),
        "target": (-232.0, -8.0, -27.5),
        "lens": 20.0,
        "sun_elev": 33.0,
        "sun_azim": -44.0,
        "exposure": 0.24,
        "wyvern_pads": (0, 1),
        "wyvern_yaws": {0: 180.0, 1: 170.0},
        "forest_r": 680.0,
        "forest_count": 320,
        "forest_scale": (0.95, 1.50),
        "tree_margin": 4.5,
        "min_z": -0.5,
        "extra_lights": [
            # Warm industrial caged work-lamps on the foreground catwalk arch & Tower 2/3 switchback stairs!
            ((-281.0, -58.8, -13.15), (1.00, 0.74, 0.34), 4200.0, 0.65),
            ((-275.3, -55.2, -13.65), (1.00, 0.74, 0.34), 6500.0, 0.9),
            ((-275.3, -55.2, -21.65), (1.00, 0.72, 0.32), 11000.0, 1.2),
            ((-270.0, -40.5, -34.0), (1.00, 0.70, 0.30), 34000.0, 2.2),
            ((-264.7, -40.0, -38.0), (1.00, 0.70, 0.30), 28000.0, 2.2),
            # Glowing -48m plasma-bore floor chamber + molten geothermal core + hopper & conveyor lights!
            ((-236.0, 0.0, -44.0), (0.14, 0.88, 1.00), 560000.0, 8.0),
            ((-236.0, 0.0, -47.0), (1.00, 0.44, 0.12), 220000.0, 5.0),
            ((-218.0, -16.0, -38.0), (1.00, 0.68, 0.26), 150000.0, 4.5),
            ((-196.0, -16.0, -22.0), (1.00, 0.76, 0.42), 170000.0, 5.5),
            ((-236.0, 0.0, -18.0), (0.18, 0.86, 1.00), 280000.0, 7.0),
        ],
    },
    {
        "out": "ard_v3_3_true_large_military_superbase.jpg",
        "site": "arden_loc_43.json",
        "terrain_kind": "large_military_superbase",
        "eye": (-665.0, -485.0, 238.0),
        "target": (65.0, 8.0, 18.0),
        "lens": 28.0,
        "sun_elev": 28.0,
        "sun_azim": -54.0,
        "exposure": 0.14,
        "wyvern_pads": (0, 1, 2, 3, 4, 6),
        "wyvern_yaws": {0: 0.0, 1: 0.0, 2: 0.0, 3: 0.0, 4: 20.0, 6: -90.0},
        "forest_r": 1450.0,
        "forest_count": 1150,
        "forest_scale": (0.95, 1.55),
        "tree_margin": 4.5,
        "extra_lights": [
            ((-188.0, -112.0, 10.0), (0.35, 0.88, 1.0), 95000.0, 6.0),
            ((-188.0,  112.0, 10.0), (0.35, 0.88, 1.0), 95000.0, 6.0),
            ((160.0, 0.0, 32.0), (0.68, 0.88, 1.0), 220000.0, 10.0),
        ],
    },
    {
        "out": "ard_v3_4_true_large_regional_megatown.jpg",
        "site": "arden_loc_47.json",
        "terrain_kind": "large_regional_megatown",
        "eye": (-685.0, -475.0, 232.0),
        "target": (18.0, 6.0, 14.0),
        "lens": 28.0,
        "sun_elev": 28.0,
        "sun_azim": -54.0,
        "exposure": 0.12,
        "wyvern_pads": (0, 2, 4, 5),
        "wyvern_yaws": {0: 0.0, 2: 14.0, 4: 0.0, 5: -12.0},
        "forest_r": 1450.0,
        "forest_count": 1250,
        "forest_scale": (0.95, 1.55),
        "tree_margin": 4.2,
    },
]


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Render 4 full scanned-PBR Arden V3 Large & Open-Pit showcase shots.")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--only", type=str, default="")
    args = ap.parse_args(argv)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t_all = time.time()
    scene = bpy.context.scene
    info = v25.configure_cycles(scene, samples=args.samples, width=args.width, height=args.height)
    print(f"[V3-AUDIT] Cycles configured: {info}", flush=True)

    lib = ArdenV3PBRMeshLibrary()
    lib.ensure_kit("arden_outpost_v1")
    conifer_mesh = lib.get_mesh("ard_forest_conifer_hero_cluster")
    wyverns = v25.WyvernArdenCache()

    only_set = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else None
    rendered_paths: list[Path] = []
    report_path = OUT_DIR / "v3_large_audit_report.json"
    existing_by_file: dict[str, dict[str, Any]] = {}
    if only_set and report_path.is_file():
        try:
            prev = json.loads(report_path.read_text(encoding="utf-8"))
            existing_by_file = {s["file"]: s for s in prev.get("shots", []) if "file" in s}
        except Exception:
            existing_by_file = {}
    report: dict[str, Any] = {"shots": []}

    for idx, shot in enumerate(V3_SHOWCASE_SHOTS, start=1):
        out_path = OUT_DIR / shot["out"]
        if only_set and shot["out"] not in only_set and str(idx) not in only_set:
            rendered_paths.append(out_path)
            if shot["out"] in existing_by_file:
                report["shots"].append(existing_by_file[shot["out"]])
            continue
        t0 = time.time()
        print(f"\n=== V3 SHOT {idx}/{len(V3_SHOWCASE_SHOTS)}: {shot['out']} ({shot['site']}) ===", flush=True)
        v25.clear_scene_objects(scene)
        scene.view_settings.exposure = float(shot.get("exposure", 0.10))
        v25.setup_arden_atmosphere(scene, sun_elev_deg=shot["sun_elev"], sun_azim_deg=shot["sun_azim"])
        terrain_obj = build_v3_terrain(scene, shot["terrain_kind"])

        doc = v25.instantiate_site(
            scene, PLACES_DIR / shot["site"], lib, wyverns,
            wyvern_pads=shot["wyvern_pads"],
            wyvern_yaw_offsets=shot["wyvern_yaws"],
            extra_lights=shot.get("extra_lights"),
        )
        trees_n = v25.scatter_regional_biome_trees(
            scene, conifer_mesh, terrain_obj, doc["clear_boxes"],
            radius_max=shot["forest_r"],
            count=shot["forest_count"],
            seed=9700 + idx * 23,
            eye=shot["eye"],
            target=shot["target"],
            scale_range=shot["forest_scale"],
            tree_margin=shot.get("tree_margin", 4.2),
            min_z=shot.get("min_z", -0.6),
        )
        v25.set_camera(scene, shot["eye"], shot["target"], lens=shot["lens"])
        scene.camera.data.clip_end = 7500.0
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        print(f"  [RENDER] Saved {out_path} in {dt:.1f}s", flush=True)
        rendered_paths.append(out_path)
        report["shots"].append({
            "file": shot["out"],
            "site_id": doc["site_id"],
            "title": doc["title"],
            "size_tier": doc.get("size_tier"),
            "visual_theme": doc["visual_theme"],
            "footprint_span_m": doc["bounds"]["footprint_span_m"],
            "instances": doc["counts"]["instances"],
            "groundworks_instances": doc["counts"]["groundworks_instances"],
            "mine_pit_instances": doc["counts"].get("mine_pit_instances", 0),
            "clear_boxes": len(doc["clear_boxes"]),
            "regional_biome_trees": trees_n,
            "render_s": round(dt, 1),
        })

    sheet_path = OUT_DIR / "ard_v3_contact_sheet_2x2.jpg"
    build_contact_sheet_2x2(rendered_paths, sheet_path)
    report["total_s"] = round(time.time() - t_all, 1)
    (OUT_DIR / "v3_large_audit_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\n[V3-AUDIT] All {len(V3_SHOWCASE_SHOTS)} full scanned-PBR shots + 2x2 sheet finished in {report['total_s']}s!", flush=True)


if __name__ == "__main__":
    main()
