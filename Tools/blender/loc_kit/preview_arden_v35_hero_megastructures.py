#!/usr/bin/env python3
"""Arden V3.5 Hero Megastructures Showcase & Curated `military_v4_5` GLB Exporter
(Cycles OptiX on AWS NVIDIA L4 GPU — 1600x900 full scanned PBR!).

Mode 1 (`--export-m45-glbs`):
  Exports all curated Sherman Mountain Citadel modular hero GLBs from `military_v4_5_composer.py`
  with Arden temperate poured-concrete & charcoal-titanium scanned PBR materials into
  `SourceAssets/generated/loc_kit/military_v4_5/` + writes `military_v4_5_hero_manifest.json`
  with exact real bounds so BOTH live UE 5.8 AND Blender Cycles render the exact same fortress!

Mode 2 (default — Render ALL 4 V3.5 Hero Megastructure Audit Shots + 2x2 Contact Sheet):
  1. ard_v35_1_abyssal_150m_open_pit_aerial.jpg      — Deepvein Gorge (`arden_loc_45`, -144 m 9-tier abyssal pit + tight V2.5 rim!)
  2. ard_v35_2_eye_level_abyssal_pit_vertigo.jpg     — HUMAN EYE-LEVEL (Z=-30.2m on pit scaffolding looking 114m down to -144m bore!)
  3. ard_v35_3_elevated_skybase_citadel_hero.jpg     — Citadel Vanguard (`arden_loc_43`, curated mountain-carved Sherman Citadel!)
  4. ard_v35_4_skybase_underdeck_low_angle_scale.jpg — Low-angle monumental scale shot from pine gorge looking UP at carrier piers & citadel!
  + ard_v35_contact_sheet_2x2.jpg

ALWAYS run on live NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_arden_v35_hero_megastructures.py \\
      --sync-in Content/Places --sync-in SourceAssets/generated/loc_kit/military_v4_5 \\
      --sync-out SourceAssets/generated/arden/v35_hero_audit -- --samples 64
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import struct
import sys
import time
from pathlib import Path
from typing import Any

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parents[2]
if str(THIS_DIR.parent) not in sys.path:
    sys.path.insert(0, str(THIS_DIR.parent))

from loc_kit import groundworks_kit as gw  # noqa: E402
from loc_kit import military_v4_5_composer as m45  # noqa: E402
from loc_kit import mine_pit_kit as mp  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import preview_arden_deep_audit as v25  # noqa: E402
from loc_kit.geom import export_glb  # noqa: E402

PLACES_DIR = REPO_ROOT / "Content" / "Places"
MIL45_DIR = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "military_v4_5"
MIL45_HERO_MANIFEST = MIL45_DIR / "military_v4_5_hero_manifest.json"
MP_MANIFEST_PATH = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "mine_pit_kit" / "mine_pit_kit_manifest.json"
OUT_DIR = REPO_ROOT / "SourceAssets" / "generated" / "arden" / "v35_hero_audit"

# Curated Sherman Mountain Citadel Hero Modular Parts to export as real UE 5.8 Nanite GLBs!
CURATED_M45_HERO_IDS: list[tuple[str, str]] = [
    ("m45_double_wide_carrier_arm_144m", "Unified 44m-wide x 144m-long double-wide cantilevered carrier launch arm"),
    ("m45_single_wide_carrier_arm_144m", "22m-wide x 144m-long single-wide cantilevered flanking carrier launch arm"),
    ("m45_single_wide_carrier_arm_84m",  "22m-wide x 84m-long mountain-ridge garrison cantilevered launch arm"),
    ("m45_viaduct_pier_64m",             "64m battered reinforced-concrete carrier viaduct pier w/ formwork & collars"),
    ("m45_pier_bent_tie_32m",            "32m unified double-wide twin-pier concrete & steel portal cross-beam tie"),
    ("m45_grand_bastion_monolith_320m",  "320m stepped battered concrete mountain citadel bastion w/ 46m hangar trench"),
    ("m45_grand_upper_citadel_220m",     "220m upper stepped concrete & armor citadel plinth w/ central glacis prow"),
    ("m45_command_monolith_56m",         "56m brutalist fleet command monolith tower w/ wrap-around armored bridge"),
    ("m45_garrison_control_tower_32m",   "32m tactical radar & ridge command control tower"),
    ("m45_squadron_hangar_34m",          "34m armored squadron fighter hangar bay w/ protruding blast cowl"),
    ("m45_garrison_hangar_monolith",     "84m unified double-deck armored barracks & enclosed capital hangar monolith"),
    ("m45_outpost_command_bunker",       "Overhanging armored recon & artillery command bunker w/ recessed visors"),
    ("m45_outpost_barricade_16m",        "16m weathered brutalist concrete perimeter blast barricade"),
    ("m4_carrier_deck_32m",              "32m x 32m dark wet-slate armored carrier apron deck slab"),
    ("m4_carrier_prow_32m",              "32m tapered stealth-faceted carrier flank bastion prow"),
    ("m4_hangar_trench_cowl_64m",        "64m armored open-maw hangar trench side blast cowl"),
    ("m4_skyvault_bridge_48m",           "48m enclosed armored command skyvault bridge spanning twin towers"),
    ("m4_orbital_railgun_barbette",      "Heavy sloped-barbette armored orbital & AA twin railgun turret"),
]


# ===========================================================================
# 1. Arden Temperate `military_v4_5` PBR Palette (ZERO snow, crisp concrete!)
# ===========================================================================
def build_arden_mil45_palette_v35() -> dict[str, bpy.types.Material]:
    """Unified Arden Temperate Mountain Military PBR palette (zero arctic snow, rich concrete grain!)."""
    mats = m45.build_mil45_palette()
    pfx = "ARD35_MIL45"
    mats["mk_concrete"] = m45._make_world_triplanar_pbr(
        f"{pfx}_concrete_brutalist", "concrete_brutalist",
        tint=(0.44, 0.46, 0.48),
        macro_scale=0.10, detail_scale=0.34, detail_blend=0.54,
        metallic=0.0, rough_lo=0.64, rough_hi=0.95, rough_bias=0.02,
        normal_strength=1.38, bump_strength=1.00, bump_distance=0.14,
        streak_amount=0.22, snow_amount=0.0, ao_distance=3.4, ao_strength=0.76,
        edge_wear=0.36, is_metal=False,
    )
    mats["mk_armor_hull"] = m45._make_world_triplanar_pbr(
        f"{pfx}_armor_hull", "brushed_titanium",
        tint=(0.30, 0.34, 0.38),
        macro_scale=0.14, detail_scale=0.38, detail_blend=0.24,
        metallic=0.68, rough_lo=0.30, rough_hi=0.70, rough_bias=-0.06,
        normal_strength=1.18, bump_strength=0.80, bump_distance=0.06,
        streak_amount=0.08, snow_amount=0.0, ao_distance=2.4, ao_strength=0.68,
        edge_wear=0.44, is_metal=True,
    )
    mats["mk_gunmetal"] = m45._make_world_triplanar_pbr(
        f"{pfx}_gunmetal", "brushed_titanium",
        tint=(0.17, 0.20, 0.24),
        macro_scale=0.16, detail_scale=0.44, detail_blend=0.24,
        metallic=0.84, rough_lo=0.26, rough_hi=0.64, rough_bias=-0.08,
        normal_strength=1.12, bump_strength=0.74, bump_distance=0.055,
        streak_amount=0.06, snow_amount=0.0, ao_distance=2.0, ao_strength=0.65,
        edge_wear=0.48, is_metal=True,
    )
    mats["mk_steel_frame"] = m45._make_world_triplanar_pbr(
        f"{pfx}_steel_frame", "brushed_titanium",
        tint=(0.24, 0.28, 0.33),
        macro_scale=0.18, detail_scale=0.46, detail_blend=0.24,
        metallic=0.78, rough_lo=0.30, rough_hi=0.68, rough_bias=-0.04,
        normal_strength=1.12, bump_strength=0.72, bump_distance=0.05,
        streak_amount=0.06, snow_amount=0.0, ao_distance=1.6, ao_strength=0.62,
        edge_wear=0.46, is_metal=True,
    )
    mats["mk_ceramic_tile"] = m45._make_world_triplanar_pbr(
        f"{pfx}_flight_deck_asphalt", "asphalt_pad",
        tint=(0.11, 0.13, 0.16),
        macro_scale=0.11, detail_scale=0.36, detail_blend=0.54,
        metallic=0.10, rough_lo=0.34, rough_hi=0.78, rough_bias=-0.06,
        normal_strength=1.28, bump_strength=0.86, bump_distance=0.065,
        streak_amount=0.06, snow_amount=0.0, ao_distance=2.0, ao_strength=0.64,
        edge_wear=0.22, is_metal=False,
    )
    mats["mkv_olive_armor"] = m45._make_world_triplanar_pbr(
        f"{pfx}_olive_armor", "brushed_titanium",
        tint=(0.25, 0.34, 0.27),
        macro_scale=0.22, detail_scale=0.55, detail_blend=0.25,
        metallic=0.48, rough_lo=0.38, rough_hi=0.78, rough_bias=0.02,
        normal_strength=1.15, bump_strength=0.76, bump_distance=0.045,
        streak_amount=0.05, snow_amount=0.0, ao_distance=1.4, ao_strength=0.64,
        edge_wear=0.46, is_metal=True,
    )
    mats["mkv_blast_steel"] = m45._make_world_triplanar_pbr(
        f"{pfx}_mkv_blast_steel", "brushed_titanium",
        tint=(0.16, 0.19, 0.23),
        macro_scale=0.22, detail_scale=0.55, detail_blend=0.25,
        metallic=0.86, rough_lo=0.28, rough_hi=0.66, rough_bias=-0.06,
        normal_strength=1.08, bump_strength=0.68, bump_distance=0.04,
        streak_amount=0.04, snow_amount=0.0, ao_distance=1.2, ao_strength=0.62,
        edge_wear=0.50, is_metal=True,
    )
    mats["mk_steel_dark"] = m45._make_world_triplanar_pbr(
        f"{pfx}_dark_recess", "brushed_titanium",
        tint=(0.085, 0.102, 0.130),
        macro_scale=0.20, detail_scale=0.50, detail_blend=0.25,
        metallic=0.74, rough_lo=0.36, rough_hi=0.74, rough_bias=0.04,
        normal_strength=0.95, bump_strength=0.56, bump_distance=0.04,
        streak_amount=0.04, snow_amount=0.0, ao_distance=1.4, ao_strength=0.60,
        edge_wear=0.32, is_metal=True,
    )
    mats["mk_accent_paint"] = m45._make_world_triplanar_pbr(
        f"{pfx}_hazard_stripe", "brushed_titanium",
        tint=(0.92, 0.52, 0.13),
        macro_scale=0.22, detail_scale=0.52, detail_blend=0.25,
        metallic=0.24, rough_lo=0.36, rough_hi=0.72, rough_bias=-0.04,
        normal_strength=0.85, bump_strength=0.45, bump_distance=0.03,
        streak_amount=0.04, snow_amount=0.0, ao_distance=1.2, ao_strength=0.45,
        edge_wear=0.32, is_metal=False,
    )
    mats["mk_grate"] = pbr.get_layered_material(
        f"{pfx}_grate", "rusty_grate",
        tint=(0.32, 0.36, 0.40), climate="temperate", climate_amount=0.10,
        wealth=0.74, wear=0.38, uv_scale=0.85, triplanar=True,
        rough_bias=-0.04, metallic_override=0.84, bump_strength=0.90,
    )
    # Give every emissive, visor, glass, signage & UI slot an unambiguous canonical ARD35_MIL45_* name
    # so UE 5.8 maps 100% of slots cleanly without any ambiguity!
    _canonical_renames = {
        "mk_glass": f"{pfx}_glass_tinted",
        "m4_visor_glass": f"{pfx}_visor_cyan",
        "m4_visor_amber": f"{pfx}_visor_amber",
        "mk_emissive_cyan": f"{pfx}_emissive_cyan",
        "mk_emissive_amber": f"{pfx}_emissive_amber",
        "mk_emissive_warm": f"{pfx}_window_warm",
        "mk_emissive_red": f"{pfx}_alert_red",
        "mkv_emissive_strobe": f"{pfx}_alert_red_strobe",
        "m4_laser_red": f"{pfx}_laser_red",
        "m4_laser_cyan": f"{pfx}_laser_cyan",
        "m4_skybeam": f"{pfx}_skybeam_cyan",
        "mk_signage_plate": f"{pfx}_signage_plate",
        "mk_ui_screen": f"{pfx}_ui_screen",
    }
    for slot_key, target_name in _canonical_renames.items():
        mat_obj = mats.get(slot_key)
        if mat_obj is not None:
            existing = bpy.data.materials.get(target_name)
            if existing is not None and existing is not mat_obj:
                mats[slot_key] = existing
            else:
                mat_obj.name = target_name
    for m in mats.values():
        m.use_fake_user = True
    return mats


def _read_glb_primitive_materials(glb_path: Path) -> tuple[list[str], list[str], int]:
    """Reads a glTF 2.0 .glb JSON chunk and returns (ordered_prim_mat_names, glb_mat_names, prim_count)."""
    raw = glb_path.read_bytes()
    if len(raw) < 20 or raw[:4] != b"glTF":
        raise RuntimeError(f"Invalid GLB header: {glb_path}")
    json_len, json_type = struct.unpack_from("<II", raw, 12)
    if json_type != 0x4E4F534A:
        raise RuntimeError(f"Invalid GLB JSON chunk: {glb_path}")
    j = json.loads(raw[20 : 20 + json_len].decode("utf-8"))
    glb_mats = [str(m.get("name", f"mat_{i}")) for i, m in enumerate(j.get("materials", []))]
    prims = [pr for m in j.get("meshes", []) for pr in m.get("primitives", [])]
    prim_mat_names: list[str] = []
    for pi, pr in enumerate(prims):
        mi = pr.get("material")
        if mi is None or not (0 <= int(mi) < len(glb_mats)):
            raise RuntimeError(
                f"GLB {glb_path.name} primitive {pi} has missing/invalid material index {mi} (materials={glb_mats})"
            )
        prim_mat_names.append(glb_mats[int(mi)])
    return prim_mat_names, glb_mats, len(prims)


def export_curated_mil45_hero_glbs() -> None:
    """Builds and exports all 18 curated Sherman Mountain Citadel hero GLBs + manifest JSON."""
    t0 = time.time()
    MIL45_DIR.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    v25.clear_scene_objects(scene)

    mats = build_arden_mil45_palette_v35()
    cache = m45.build_mil45_cache(mats, export_dir=None)
    parts_meta: list[dict[str, Any]] = []

    for idx, (pid, desc) in enumerate(CURATED_M45_HERO_IDS, start=1):
        assert pid in cache, f"Missing '{pid}' in military_v4_5 cache!"
        mesh = cache[pid]
        mesh.calc_loop_triangles()
        tris = len(mesh.loop_triangles)
        verts = len(mesh.vertices)
        if verts > 0:
            xs = [v.co.x for v in mesh.vertices]
            ys = [v.co.y for v in mesh.vertices]
            zs = [v.co.z for v in mesh.vertices]
            bmin = [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)]
            bmax = [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)]
        else:
            bmin, bmax = [-1.0, -1.0, 0.0], [1.0, 1.0, 2.0]

        out_glb = MIL45_DIR / f"{pid}.glb"
        tmp_obj = bpy.data.objects.new(pid, mesh)
        scene.collection.objects.link(tmp_obj)
        export_glb(tmp_obj, str(out_glb))
        bpy.data.objects.remove(tmp_obj, do_unlink=True)

        prim_mat_names, glb_mat_names, n_prims = _read_glb_primitive_materials(out_glb)
        assert len(prim_mat_names) == n_prims and n_prims >= 1, (
            f"Material count mismatch on {pid}: prims={n_prims} mats={prim_mat_names}"
        )

        size_bytes = out_glb.stat().st_size if out_glb.is_file() else 0
        rec = {
            "index": idx,
            "id": pid,
            "desc": desc,
            "visual_glb": f"SourceAssets/generated/loc_kit/military_v4_5/{pid}.glb",
            "glb": f"{pid}.glb",
            "ue_static_mesh": f"/Game/Art/Modular/military_v4_5/SM_{pid}.SM_{pid}",
            "triangles": tris,
            "tris": tris,
            "vertices": verts,
            "size_bytes": size_bytes,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": [round(bmax[i] - bmin[i], 3) for i in range(3)],
            "materials": prim_mat_names,
            "material_slots": prim_mat_names,
        }
        parts_meta.append(rec)
        print(
            f"  [M45-GLB {idx:02d}/{len(CURATED_M45_HERO_IDS)}] {pid:34s} | {tris:6,d} tris | "
            f"{size_bytes / 1024.0:6.1f} KB | mats={len(prim_mat_names):2d} {prim_mat_names}",
            flush=True,
        )

    manifest = {
        "schema_version": "1.0.0",
        "kit": "military_v4_5",
        "culture": "military_v4_5",
        "display_name": "Curated Sherman Mountain Citadel Hero Modules (18 GLBs, Arden Temperate PBR)",
        "ue_content_folder": "/Game/Art/Modular/military_v4_5",
        "part_count": len(parts_meta),
        "total_unique_tris": sum(p["triangles"] for p in parts_meta),
        "parts": parts_meta,
        "modules": parts_meta,
    }
    MIL45_HERO_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(
        f"[M45-EXPORT] Exported {len(parts_meta)} curated military_v4_5 hero GLBs -> {MIL45_HERO_MANIFEST} "
        f"({manifest['total_unique_tris']:,d} tris) in {time.time() - t0:.1f}s!",
        flush=True,
    )


# ===========================================================================
# 2. Extended Full-PBR Mesh Library (Mine Pit + ALL Curated `military_v4_5`!)
# ===========================================================================
class ArdenV35PBRMeshLibrary(v25.DeepAuditPBRMeshLibrary):
    def __init__(self) -> None:
        super().__init__()
        mp_man = json.loads(MP_MANIFEST_PATH.read_text(encoding="utf-8"))
        for p in mp_man["parts"]:
            self.reg_by_id[p["id"]] = {"culture": "mine_pit_kit", **p}
        if MIL45_HERO_MANIFEST.is_file():
            m45_man = json.loads(MIL45_HERO_MANIFEST.read_text(encoding="utf-8"))
            for p in m45_man["parts"]:
                self.reg_by_id[p["id"]] = {"culture": "military_v4_5", **p}
        else:
            for pid, _desc in CURATED_M45_HERO_IDS:
                self.reg_by_id.setdefault(pid, {"culture": "military_v4_5", "id": pid})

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
        if culture == "military_v4_5":
            if "military_v4_5" in self.caches and len(self.caches["military_v4_5"]) >= 50:
                return
            t0 = time.time()
            mats = build_arden_mil45_palette_v35()
            built = m45.build_mil45_cache(mats, export_dir=None)
            self._mark_persistent(built)
            self.caches["military_v4_5"] = built
            # Also reuse military_v4_5 micro_kit & military_heavy variant meshes when military_v4_5 is active!
            print(f"  [PBR-KIT] Built 'military_v4_5' (+{len(built)} meshes, Arden temperate PBR) in {time.time() - t0:.1f}s", flush=True)
            return
        if culture == "micro_kit" and "military_v4_5" in self.caches:
            # Reuse the matching dark military_v4_5 micro_kit palette when composing Citadel Vanguard!
            m45_c = self.caches["military_v4_5"]
            if needed_ids and all(pid in m45_c for pid in needed_ids):
                self.caches.setdefault("micro_kit", {}).update({pid: m45_c[pid] for pid in needed_ids})
                return
        super().ensure_kit(culture, needed_ids, visual_theme=visual_theme)


# ===========================================================================
# 3. High-Res Sculpted Terrain (Non-Uniform 2m-Step -144m Pit + Alpine Mountain Amphitheater!)
# ===========================================================================
def _smoothstep(e0: float, e1: float, x: float) -> float:
    if abs(e1 - e0) < 1e-6:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _ridged_mountain(x: float, y: float) -> float:
    wx = x + 46.0 * math.sin(y * 0.0036 + 0.4)
    wy = y + 46.0 * math.cos(x * 0.0034 - 0.8)
    r1 = 1.0 - abs(math.sin(wx * 0.0026 + wy * 0.0020 + 0.6))
    r2 = 1.0 - abs(math.sin(wx * 0.0060 - wy * 0.0048 + 1.9))
    r3 = 1.0 - abs(math.sin(wx * 0.0135 + wy * 0.0115 - 0.5))
    r4 = 1.0 - abs(math.cos(wx * 0.0280 - wy * 0.0230 + 1.1))
    ridge = (r1 ** 1.85) * 76.0 + (r2 ** 2.0) * 36.0 + (r3 ** 2.1) * 16.0 + (r4 ** 2.0) * 5.5
    broad = 22.0 * math.sin(wx * 0.0020 - 0.4) * math.cos(wy * 0.0019 + 0.7)
    return ridge + broad


def make_v35_landscape_material(kind: str) -> bpy.types.Material:
    mat_name = f"MAT_ArdenV35Landscape_{kind}"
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
        bsdf.inputs["Specular IOR Level"].default_value = 0.26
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

    rc_macro = _box_rock("col", "sRGB", 0.020)
    rc_det = _box_rock("col", "sRGB", 0.13)
    rd_macro = _box_rock("disp", "Non-Color", 0.020)
    rd_det = _box_rock("disp", "Non-Color", 0.13)

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.016
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 0.45
    n_micro.inputs["Detail"].default_value = 10.0
    n_micro.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], n_micro.inputs["Vector"])

    if kind == "abyssal_open_pit":
        grass_a = (0.026, 0.062, 0.020, 1.0)
        grass_b = (0.058, 0.086, 0.030, 1.0)
        rock_tint = (0.24, 0.22, 0.20)
    else:  # curated_mountain_citadel
        grass_a = (0.024, 0.064, 0.022, 1.0)
        grass_b = (0.056, 0.090, 0.032, 1.0)
        rock_tint = (0.29, 0.32, 0.36)

    mix_grass = nt.nodes.new("ShaderNodeMix")
    mix_grass.data_type = "RGBA"
    mix_grass.inputs["A"].default_value = grass_a
    mix_grass.inputs["B"].default_value = grass_b
    nt.links.new(n_macro.outputs["Fac"], mix_grass.inputs["Factor"])

    if rc_macro is not None and rc_det is not None:
        rock_mix = pbr._mix_rgba(nt, "MIX", 0.48, rc_macro.outputs["Color"], rc_det.outputs["Color"])
        rock_sock = pbr._mix_rgba(nt, "MULTIPLY", 1.0, rock_mix, rock_tint)
    else:
        rock_sock = (*rock_tint, 1.0)

    slope_ramp = nt.nodes.new("ShaderNodeValToRGB")
    slope_ramp.color_ramp.elements[0].position = 0.74
    slope_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    slope_ramp.color_ramp.elements[1].position = 0.91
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

    if kind == "abyssal_open_pit":
        # Expose dark quarried basalt/shale across the entire -144m pit AND blasted quarry rim!
        pit_mr = nt.nodes.new("ShaderNodeMapRange")
        pit_mr.clamp = True
        pit_mr.inputs["From Min"].default_value = -2.2
        pit_mr.inputs["From Max"].default_value = -0.35
        pit_mr.inputs["To Min"].default_value = 0.99
        pit_mr.inputs["To Max"].default_value = 0.0
        nt.links.new(sep_p.outputs["Z"], pit_mr.inputs["Value"])

        comb_xy = nt.nodes.new("ShaderNodeCombineXYZ")
        comb_xy.inputs["Z"].default_value = 0.0
        nt.links.new(sep_p.outputs["X"], comb_xy.inputs["X"])
        nt.links.new(sep_p.outputs["Y"], comb_xy.inputs["Y"])

        dist_p = nt.nodes.new("ShaderNodeVectorMath")
        dist_p.operation = "DISTANCE"
        dist_p.inputs[1].default_value = (0.0, 0.0, 0.0)
        nt.links.new(comb_xy.outputs["Vector"], dist_p.inputs[0])

        rim_mr = nt.nodes.new("ShaderNodeMapRange")
        rim_mr.clamp = True
        rim_mr.inputs["From Min"].default_value = 152.0
        rim_mr.inputs["From Max"].default_value = 225.0
        rim_mr.inputs["To Min"].default_value = 0.92
        rim_mr.inputs["To Max"].default_value = 0.0
        nt.links.new(dist_p.outputs["Value"], rim_mr.inputs["Value"])

        mx = nt.nodes.new("ShaderNodeMath")
        mx.operation = "MAXIMUM"
        nt.links.new(pit_mr.outputs["Result"], mx.inputs[0])
        nt.links.new(rim_mr.outputs["Result"], mx.inputs[1])

        mix_pit = nt.nodes.new("ShaderNodeMix")
        mix_pit.data_type = "RGBA"
        nt.links.new(mx.outputs["Value"], mix_pit.inputs["Factor"])
        nt.links.new(surf_col, mix_pit.inputs["A"])
        if isinstance(rock_sock, tuple):
            mix_pit.inputs["B"].default_value = rock_sock
        else:
            nt.links.new(rock_sock, mix_pit.inputs["B"])
        surf_col = mix_pit.outputs["Result"]
    else:
        # Expose weathered alpine granite on steep fortress rock-cuts & high craggy mountain ridges!
        alt_rock = nt.nodes.new("ShaderNodeMapRange")
        alt_rock.clamp = True
        alt_rock.inputs["From Min"].default_value = 115.0
        alt_rock.inputs["From Max"].default_value = 195.0
        alt_rock.inputs["To Min"].default_value = 0.0
        alt_rock.inputs["To Max"].default_value = 0.88
        nt.links.new(sep_p.outputs["Z"], alt_rock.inputs["Value"])

        mix_hi = nt.nodes.new("ShaderNodeMix")
        mix_hi.data_type = "RGBA"
        nt.links.new(alt_rock.outputs["Result"], mix_hi.inputs["Factor"])
        nt.links.new(surf_col, mix_hi.inputs["A"])
        if isinstance(rock_sock, tuple):
            mix_hi.inputs["B"].default_value = rock_sock
        else:
            nt.links.new(rock_sock, mix_hi.inputs["B"])
        surf_col = mix_hi.outputs["Result"]

        # High-resolution noise-broken alpine snow & couloir dusting on distant summits (Z > 195m)!
        # Multi-octave 3D noise breaks up altitude & slope cleanly so snow fills alpine couloirs
        # while dark craggy granite spurs poke dramatically through (ZERO jagged vertex snowlines!).
        sn_n1 = nt.nodes.new("ShaderNodeTexNoise")
        sn_n1.inputs["Scale"].default_value = 0.011
        sn_n1.inputs["Detail"].default_value = 7.0
        sn_n1.inputs["Roughness"].default_value = 0.62
        nt.links.new(geom.outputs["Position"], sn_n1.inputs["Vector"])

        sn_n2 = nt.nodes.new("ShaderNodeTexNoise")
        sn_n2.inputs["Scale"].default_value = 0.048
        sn_n2.inputs["Detail"].default_value = 6.0
        sn_n2.inputs["Roughness"].default_value = 0.68
        nt.links.new(geom.outputs["Position"], sn_n2.inputs["Vector"])

        sn_n_mix = nt.nodes.new("ShaderNodeMath")
        sn_n_mix.operation = "MULTIPLY_ADD"
        sn_n_mix.inputs[1].default_value = 68.0
        sn_n_mix.inputs[2].default_value = -34.0
        nt.links.new(sn_n1.outputs["Fac"], sn_n_mix.inputs[0])

        sn_n2_off = nt.nodes.new("ShaderNodeMath")
        sn_n2_off.operation = "MULTIPLY_ADD"
        sn_n2_off.inputs[1].default_value = 28.0
        sn_n2_off.inputs[2].default_value = -14.0
        nt.links.new(sn_n2.outputs["Fac"], sn_n2_off.inputs[0])

        sn_z_p1 = nt.nodes.new("ShaderNodeMath")
        sn_z_p1.operation = "ADD"
        nt.links.new(sep_p.outputs["Z"], sn_z_p1.inputs[0])
        nt.links.new(sn_n_mix.outputs["Value"], sn_z_p1.inputs[1])

        sn_z_pert = nt.nodes.new("ShaderNodeMath")
        sn_z_pert.operation = "ADD"
        nt.links.new(sn_z_p1.outputs["Value"], sn_z_pert.inputs[0])
        nt.links.new(sn_n2_off.outputs["Value"], sn_z_pert.inputs[1])

        sn_alt = nt.nodes.new("ShaderNodeMapRange")
        sn_alt.clamp = True
        sn_alt.interpolation_type = "SMOOTHSTEP"
        sn_alt.inputs["From Min"].default_value = 198.0
        sn_alt.inputs["From Max"].default_value = 258.0
        sn_alt.inputs["To Min"].default_value = 0.0
        sn_alt.inputs["To Max"].default_value = 0.78
        nt.links.new(sn_z_pert.outputs["Value"], sn_alt.inputs["Value"])

        sn_slope = nt.nodes.new("ShaderNodeMapRange")
        sn_slope.clamp = True
        sn_slope.interpolation_type = "SMOOTHSTEP"
        sn_slope.inputs["From Min"].default_value = 0.46
        sn_slope.inputs["From Max"].default_value = 0.80
        sn_slope.inputs["To Min"].default_value = 0.0
        sn_slope.inputs["To Max"].default_value = 1.0
        nt.links.new(sep_n.outputs["Z"], sn_slope.inputs["Value"])

        sn_mul = nt.nodes.new("ShaderNodeMath")
        sn_mul.operation = "MULTIPLY"
        nt.links.new(sn_alt.outputs["Result"], sn_mul.inputs[0])
        nt.links.new(sn_slope.outputs["Result"], sn_mul.inputs[1])
        mix_sn = nt.nodes.new("ShaderNodeMix")
        mix_sn.data_type = "RGBA"
        nt.links.new(sn_mul.outputs["Value"], mix_sn.inputs["Factor"])
        nt.links.new(surf_col, mix_sn.inputs["A"])
        mix_sn.inputs["B"].default_value = (0.76, 0.80, 0.85, 1.0)
        surf_col = mix_sn.outputs["Result"]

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
        b1.inputs["Strength"].default_value = 0.78
        b1.inputs["Distance"].default_value = 0.90
        nt.links.new(rd_macro.outputs["Color"], b1.inputs["Height"])
        normal_sock = b1.outputs["Normal"]
    if rd_det is not None:
        b2 = nt.nodes.new("ShaderNodeBump")
        b2.inputs["Strength"].default_value = 0.58
        b2.inputs["Distance"].default_value = 0.26
        nt.links.new(rd_det.outputs["Color"], b2.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, b2.inputs["Normal"])
        normal_sock = b2.outputs["Normal"]
    b3 = nt.nodes.new("ShaderNodeBump")
    b3.inputs["Strength"].default_value = 0.40
    b3.inputs["Distance"].default_value = 0.22
    nt.links.new(n_micro.outputs["Fac"], b3.inputs["Height"])
    if normal_sock is not None:
        nt.links.new(normal_sock, b3.inputs["Normal"])
    nt.links.new(b3.outputs["Normal"], bsdf.inputs["Normal"])

    mat.use_fake_user = True
    return mat


def _nonuniform_1d(lo: float, hi: float, fine_lo: float, fine_hi: float, fine_step: float, n_outer: int = 46) -> list[float]:
    """Builds a 1D coordinate axis with exact `fine_step` inside [fine_lo, fine_hi] and smooth geometric expansion outside."""
    neg = [fine_lo - (fine_lo - lo) * ((i / n_outer) ** 2.15) for i in range(n_outer, 0, -1)]
    n_fine = int(round((fine_hi - fine_lo) / fine_step))
    mid = [fine_lo + i * fine_step for i in range(n_fine + 1)]
    pos = [fine_hi + (hi - fine_hi) * ((i / n_outer) ** 2.15) for i in range(1, n_outer + 1)]
    return neg + mid + pos


def build_v35_terrain(scene: bpy.types.Scene, kind: str) -> bpy.types.Object:
    """Sculpts crisp high-resolution terrain for our V3.5 Hero Megastructures."""
    if kind == "abyssal_open_pit":
        # Exact 2.0m vertex grid across the ENTIRE 288m x 288m 9-tier pit ([-176..+176]) + crisp rim benches!
        xs = _nonuniform_1d(-1650.0, 1650.0, -176.0, 176.0, 2.0, n_outer=58)
        ys = _nonuniform_1d(-1650.0, 1650.0, -176.0, 176.0, 2.0, n_outer=58)
    else:
        # High-resolution alpine mountain amphitheater cradling Citadel Vanguard + crisp high-res snowy peaks!
        xs = _nonuniform_1d(-1750.0, 1750.0, -360.0, 360.0, 4.5, n_outer=96)
        ys = _nonuniform_1d(-1750.0, 1950.0, -240.0, 260.0, 4.5, n_outer=96)

    mesh = bpy.data.meshes.new(f"ArdenV35Terrain_{kind}")
    bm = bmesh.new()
    verts = []
    pit_radii = [144.0 - 12.0 * t for t in range(9)]  # 144, 132, 120, 108, 96, 84, 72, 60, 48

    for y in ys:
        row = []
        for x in xs:
            rmtn = _ridged_mountain(x, y)

            if kind == "abyssal_open_pit":
                # Deepvein Gorge (`arden_loc_45`): Tight V2.5 rim complex cradling a SUPER-DEEP -144m 9-tier pit!
                # Outer dramatic Arden mountain canyon rising steeply around the compact 640m mining basin
                basin_m = (
                    (1.0 - _smoothstep(345.0, 520.0, abs(x - 40.0)))
                    * (1.0 - _smoothstep(235.0, 395.0, abs(y)))
                )
                outer_hills = (1.0 - basin_m) * (28.0 + rmtn * 1.65)
                east_peaks = _smoothstep(355.0, 740.0, x) * (54.0 + rmtn * 1.45)
                # Steep sheer dark basalt cliff rising right over the North Mine Tunnel Portal at (-68, +188..+245)!
                north_cliff = (
                    _smoothstep(184.0, 212.0, y)
                    * (56.0 + rmtn * 0.55)
                    * (1.0 - _smoothstep(65.0, 155.0, abs(x + 68.0)))
                )
                z = -0.26 + outer_hills + east_peaks + north_cliff

                # Level tight rim pad/haulage shelf cleanly below Z = -0.26
                if x < 235.0 and y < 176.0:
                    rim_flat = (
                        (1.0 - _smoothstep(258.0, 315.0, abs(x + 12.0)))
                        * (1.0 - _smoothstep(218.0, 268.0, abs(y + 18.0)))
                    )
                    z = z * (1.0 - rim_flat) + (-0.26) * rim_flat

                # Stepped East Smelter & Flaming Catalytic Tower Bench (X in [238..352], Y in [-142..+142]) -> Z = +3.34m!
                smelt_m = (
                    _smoothstep(232.0, 242.0, x)
                    * (1.0 - _smoothstep(342.0, 368.0, x))
                    * (1.0 - _smoothstep(138.0, 165.0, abs(y)))
                )
                z = z * (1.0 - smelt_m) + 3.34 * smelt_m

                # EXACT 9-TIER STEPPED -144m OPEN-PIT CHASM CENTERED AT (0, 0)!!
                # Each 16.0m drop transitions cleanly inside [R_t - 0.6, R_t + 2.0] (100% inside the 5.5m wall body!)
                cheb = max(abs(x), abs(y))
                if cheb < 150.0:
                    pit_z = -0.18
                    for r_t in pit_radii:
                        pit_z -= (1.0 - _smoothstep(r_t - 0.6, r_t + 2.0, cheb)) * 16.0
                    # Gentle organic basalt micro-undulation on the exposed rock shelf strips (never poking coping!)
                    pit_z += 0.14 * math.sin(x * 0.19 + y * 0.17)
                    z = min(z, pit_z)

            else:  # curated_mountain_citadel (Citadel Vanguard `arden_loc_43`!)
                # Stepped Arden alpine mountain amphitheater cradling the curated Sherman Citadel (`military_v4_5`)!
                #   - Behind fortress (Y > +115): soaring craggy alpine massif rising to +180..+295m!
                #   - Flanking left/right ridges (|X| > 220, Y > +20): rocky pine slopes climbing up to +140..+220m!
                #   - Directly beneath the 3 cantilevered carrier launch arms (Y < +24): deep misty pine valley (-52m)!
                rear_wall = _smoothstep(88.0, 390.0, y) ** 1.15
                rear_peaks = _smoothstep(180.0, 760.0, y) ** 1.10
                flank_wall = _smoothstep(185.0, 560.0, abs(x)) ** 1.20
                valley_drop = _smoothstep(28.0, -34.0, y) * (1.0 - _smoothstep(260.0, 620.0, abs(x)))

                # Natural rolling mountain backdrop & valley floor
                gorge_floor = -48.0 - 10.0 * _smoothstep(-40.0, -340.0, y) + 0.16 * rmtn
                mountain_massif = (
                    max(rear_wall * 0.92, flank_wall * 0.72) * (128.0 + rmtn * 1.45)
                    + rear_peaks * (115.0 + rmtn * 1.15)
                )
                z = gorge_floor + mountain_massif - valley_drop * 6.0

                # Carve clean mountain shelf right behind the 320m Bastion (Y in [42..165], |X| < 180)
                # Rising cleanly behind the stepped bastion tiers (Z=0 at Y=40 -> +32 at Y=120 -> +58 at Y=168)
                # so the concrete fortress walls embed SOLIDLY into the alpine mountain face with ZERO gaps!
                cit_core_x = 1.0 - _smoothstep(155.0, 210.0, abs(x))
                cit_core_y = _smoothstep(26.0, 58.0, y) * (1.0 - _smoothstep(168.0, 218.0, y))
                cit_m = cit_core_x * cit_core_y
                if cit_m > 1e-4:
                    target_cit_z = -0.35 + _smoothstep(86.0, 128.0, y) * 32.0 + _smoothstep(134.0, 166.0, y) * 24.0
                    z = z * (1.0 - cit_m) + target_cit_z * cit_m

                # Keep the deep pine-forested alpine gorge open (-46..-54m) directly underneath the 3 cantilevered
                # carrier launch arms (`X in [-195..+195], Y in [-190..+24]`) so all 64m concrete piers stand tall!
                arms_gorge = (
                    (1.0 - _smoothstep(178.0, 232.0, abs(x)))
                    * _smoothstep(34.0, 8.0, y)
                    * (1.0 - _smoothstep(-175.0, -320.0, y))
                )
                if arms_gorge > 1e-4:
                    g_floor = -48.5 + 3.2 * math.sin(x * 0.025) * math.cos(y * 0.028)
                    z = z * (1.0 - arms_gorge) + g_floor * arms_gorge

                # WEST FLANKING CLIFF TERRACE: Heavy Logistics & Armor Garrison (`X in [-335..-192], Y in [26..126]`, Z=+3.35m)
                west_shelf = (
                    _smoothstep(-348.0, -326.0, x) * (1.0 - _smoothstep(-202.0, -182.0, x))
                    * _smoothstep(18.0, 34.0, y) * (1.0 - _smoothstep(118.0, 148.0, y))
                )
                z = z * (1.0 - west_shelf) + 3.35 * west_shelf
                # Gorge drop cleanly beneath the West Garrison's 84m cantilevered launch arm (`X in [-295..-215], Y < +20`)!
                west_arm_drop = (
                    _smoothstep(-305.0, -280.0, x) * (1.0 - _smoothstep(-225.0, -195.0, x))
                    * _smoothstep(24.0, -8.0, y) * (1.0 - _smoothstep(-115.0, -210.0, y))
                )
                z = z * (1.0 - west_arm_drop) + (-44.0) * west_arm_drop

                # EAST FLANKING CLIFF TERRACE: Lift ridge spur cleanly behind East Lower (Z=+7.2) & Upper (Z=+18.0) pads!
                east_spur = (
                    _smoothstep(176.0, 212.0, x) * (1.0 - _smoothstep(340.0, 440.0, x))
                    * _smoothstep(10.0, 32.0, y) * (1.0 - _smoothstep(160.0, 230.0, y))
                )
                z = max(z, -24.0 + east_spur * 32.0)
                east_lo = (
                    _smoothstep(184.0, 206.0, x) * (1.0 - _smoothstep(274.0, 294.0, x))
                    * _smoothstep(16.0, 26.0, y) * (1.0 - _smoothstep(96.0, 122.0, y))
                )
                z = z * (1.0 - east_lo) + 6.95 * east_lo
                # Upper East Ridge Radar & AA Railgun Summit (`X in [272..346], Y in [54..148]`, Z=+17.75m)!
                east_hi = (
                    _smoothstep(266.0, 286.0, x) * (1.0 - _smoothstep(338.0, 366.0, x))
                    * _smoothstep(48.0, 60.0, y) * (1.0 - _smoothstep(136.0, 166.0, y))
                )
                z = z * (1.0 - east_hi) + 17.75 * east_hi

                # Keep deep pine-forested valley floor at (-60, -175) low (-48m) so Shot 4 looks UP over emerald pine canopies
                # at the FULL 50m towering concrete piers & under-deck Warren steel trusses (ZERO bare grass foreground!)
                cam_clear = (
                    (1.0 - _smoothstep(55.0, 125.0, math.hypot(x + 64.0, y + 172.0)))
                )
                z = z * (1.0 - cam_clear * 0.80) + (-48.5) * (cam_clear * 0.80)

            row.append(bm.verts.new((x, y, z)))
        verts.append(row)

    ny, nx = len(ys), len(xs)
    for iy in range(ny - 1):
        for ix in range(nx - 1):
            bm.faces.new((verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]))
    bm.normal_update()
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(f"ArdenV35Terrain_{kind}", mesh)
    obj.data.materials.append(make_v35_landscape_material(kind))
    scene.collection.objects.link(obj)
    return obj


# ===========================================================================
# 4. Subterranean Pit Mist Volume, Blazing 160m Plasma Bore Beam & Alpine Valley Mist!
# ===========================================================================
def add_abyssal_pit_mist_and_beam(scene: bpy.types.Scene) -> None:
    """Adds atmospheric subterranean pit mist + blazing 160m cyan plasma bore beam inside the -144m chasm."""
    col = bpy.data.collections.new("AbyssalPitVFX")
    scene.collection.children.link(col)

    # 1. Localized Volumetric Subterranean Pit Mist (Z = -146m .. -42m, denser near bottom!)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    mesh_v = bpy.data.meshes.new("AbyssalPitMistVol")
    bm.to_mesh(mesh_v)
    bm.free()
    vobj = bpy.data.objects.new("AbyssalPitMistVol", mesh_v)
    vobj.location = Vector((0.0, 0.0, -94.0))
    vobj.scale = Vector((260.0, 260.0, 108.0))  # Z in [-148, -40]

    vmat = bpy.data.materials.new("MAT_AbyssalPitMistVol")
    vmat.use_nodes = True
    nt = vmat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vs = nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Color"].default_value = (0.28, 0.54, 0.72, 1.0)
    vs.inputs["Anisotropy"].default_value = 0.45

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    # Vertical density ramp: moody subterranean mist near -144m floor (crisp visibility, ZERO white-out!), fading to 0 by -44m!
    z_mr = nt.nodes.new("ShaderNodeMapRange")
    z_mr.clamp = True
    z_mr.interpolation_type = "SMOOTHSTEP"
    z_mr.inputs["From Min"].default_value = -144.0
    z_mr.inputs["From Max"].default_value = -44.0
    z_mr.inputs["To Min"].default_value = 0.0018
    z_mr.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], z_mr.inputs["Value"])

    # Gentle organic mist billow noise
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.022
    noise.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])
    n_mr = nt.nodes.new("ShaderNodeMapRange")
    n_mr.clamp = True
    n_mr.inputs["From Min"].default_value = 0.28
    n_mr.inputs["From Max"].default_value = 0.78
    n_mr.inputs["To Min"].default_value = 0.45
    n_mr.inputs["To Max"].default_value = 1.25
    nt.links.new(noise.outputs["Fac"], n_mr.inputs["Value"])

    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(z_mr.outputs["Result"], mul.inputs[0])
    nt.links.new(n_mr.outputs["Result"], mul.inputs[1])
    nt.links.new(mul.outputs["Value"], vs.inputs["Density"])
    nt.links.new(vs.outputs["Volume"], out.inputs["Volume"])
    vobj.data.materials.append(vmat)
    col.objects.link(vobj)

    # 2. Blazing 160m-Tall Plasma Bore Beam (Z = -146m up to Bridge Emitter Nozzle at Z = -20m!)
    def _make_beam_mat(name: str, rgb: tuple[float, float, float], strength: float, opacity: float) -> bpy.types.Material:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        mnt = m.node_tree
        mnt.nodes.clear()
        mo = mnt.nodes.new("ShaderNodeOutputMaterial")
        lp = mnt.nodes.new("ShaderNodeLightPath")
        ms = mnt.nodes.new("ShaderNodeMixShader")
        ms.inputs["Fac"].default_value = opacity
        tr = mnt.nodes.new("ShaderNodeBsdfTransparent")
        tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        em = mnt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*rgb, 1.0)
        em.inputs["Strength"].default_value = strength
        mnt.links.new(tr.outputs["BSDF"], ms.inputs[1])
        mnt.links.new(em.outputs["Emission"], ms.inputs[2])
        msh = mnt.nodes.new("ShaderNodeMixShader")
        mnt.links.new(lp.outputs["Is Shadow Ray"], msh.inputs["Fac"])
        mnt.links.new(ms.outputs["Shader"], msh.inputs[1])
        mnt.links.new(tr.outputs["BSDF"], msh.inputs[2])
        mnt.links.new(msh.outputs["Shader"], mo.inputs["Surface"])
        return m

    for bname, rad_top, rad_bot, rgb, strength, opa in (
        ("PlasmaBoreCore160m",   1.20, 1.02, (0.76, 0.97, 1.00), 22.0, 0.90),
        ("PlasmaBoreSheath160m", 2.95, 2.45, (0.06, 0.84, 1.00),  9.0, 0.30),
        ("PlasmaBoreHalo160m",   5.40, 4.20, (0.04, 0.68, 1.00),  2.6, 0.09),
    ):
        bm_b = bmesh.new()
        bmesh.ops.create_cone(
            bm_b, cap_ends=False, segments=28,
            radius1=rad_bot, radius2=rad_top, depth=130.0,
            matrix=Matrix.Translation(Vector((0.0, 0.0, -82.0))),
        )
        m_b = bpy.data.meshes.new(bname)
        bm_b.to_mesh(m_b)
        bm_b.free()
        m_b.shade_smooth()
        m_b.materials.append(_make_beam_mat(f"MAT_{bname}", rgb, strength, opa))
        col.objects.link(bpy.data.objects.new(bname, m_b))


def add_alpine_valley_mist(scene: bpy.types.Scene) -> None:
    """Adds subtle low-lying temperate morning valley mist weaving among the pines below the carrier piers!"""
    col = bpy.data.collections.new("AlpineValleyMist")
    scene.collection.children.link(col)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    mesh_v = bpy.data.meshes.new("AlpineMistVol")
    bm.to_mesh(mesh_v)
    bm.free()
    vobj = bpy.data.objects.new("AlpineMistVol", mesh_v)
    vobj.location = Vector((0.0, -140.0, -34.0))
    vobj.scale = Vector((1250.0, 620.0, 36.0))  # Z in [-52, -16] hugging valley floor only!

    vmat = bpy.data.materials.new("MAT_AlpineValleyMist")
    vmat.use_nodes = True
    nt = vmat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vs = nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Color"].default_value = (0.72, 0.82, 0.90, 1.0)
    vs.inputs["Anisotropy"].default_value = 0.55

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    z_mr = nt.nodes.new("ShaderNodeMapRange")
    z_mr.clamp = True
    z_mr.interpolation_type = "SMOOTHSTEP"
    z_mr.inputs["From Min"].default_value = -50.0
    z_mr.inputs["From Max"].default_value = -18.0
    z_mr.inputs["To Min"].default_value = 0.0028
    z_mr.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], z_mr.inputs["Value"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.012
    noise.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])
    n_mr = nt.nodes.new("ShaderNodeMapRange")
    n_mr.clamp = True
    n_mr.inputs["From Min"].default_value = 0.35
    n_mr.inputs["From Max"].default_value = 0.75
    n_mr.inputs["To Min"].default_value = 0.15
    n_mr.inputs["To Max"].default_value = 1.15
    nt.links.new(noise.outputs["Fac"], n_mr.inputs["Value"])

    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(z_mr.outputs["Result"], mul.inputs[0])
    nt.links.new(n_mr.outputs["Result"], mul.inputs[1])
    nt.links.new(mul.outputs["Value"], vs.inputs["Density"])
    nt.links.new(vs.outputs["Volume"], out.inputs["Volume"])
    vobj.data.materials.append(vmat)
    col.objects.link(vobj)


# ===========================================================================
# 5. 3D-Clear-Box-Aware Native Arden Conifer Forest Scatter
#    (Allows dense alpine pines on valley floor BELOW cantilevered carrier decks
#     while NEVER clipping any concrete pier, building, pit, or landing pad!)
# ===========================================================================
def _point_in_clear_boxes_3d(
    x: float, y: float, z: float,
    clear_boxes: list[list[float]],
    *,
    margin_xy: float = 3.5,
    tree_h: float = 16.0,
    use_3d_z: bool = False,
) -> bool:
    for cb in clear_boxes:
        cx, cy, cz, hx, hy, hz, yaw_deg = cb
        if use_3d_z:
            # Tree occupies [z, z + tree_h]; skip clear_box if tree crown sits cleanly BELOW the elevated deck!
            if (z + tree_h + 2.5) < (cz - hz) or (z - 1.0) > (cz + hz):
                continue
        dx, dy = x - cx, y - cy
        rad = math.radians(-yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        lx = dx * ca - dy * sa
        ly = dx * sa + dy * ca
        if abs(lx) <= (hx + margin_xy) and abs(ly) <= (hy + margin_xy):
            return True
    return False


def scatter_arden_pines_v35(
    scene: bpy.types.Scene,
    conifer_mesh: bpy.types.Mesh,
    terrain_obj: bpy.types.Object,
    clear_boxes: list[list[float]],
    *,
    radius_max: float,
    count: int,
    seed: int,
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    scale_range: tuple[float, float] = (0.95, 1.65),
    tree_margin: float = 4.2,
    min_z: float = -65.0,
    max_z: float = 195.0,
    use_3d_z: bool = False,
) -> int:
    rng = random.Random(seed)
    col = bpy.data.collections.new("ArdenV35RegionalConifers")
    scene.collection.children.link(col)
    eye_v = Vector(eye)
    tgt_v = Vector(target)
    cam_dir = (tgt_v - eye_v).normalized()
    cam_dist = (tgt_v - eye_v).length
    deps = bpy.context.evaluated_depsgraph_get()
    terrain_eval = terrain_obj.evaluated_get(deps)
    inv_m = terrain_eval.matrix_world.inverted()

    placed = 0
    tries = 0
    while placed < count and tries < count * 28:
        tries += 1
        if placed < count * 0.45:
            rad = rng.uniform(0.0, radius_max * 0.42)
        else:
            rad = math.sqrt(rng.uniform(0.04, 1.0)) * radius_max
        ang = rng.uniform(0.0, math.tau)
        x = rad * math.cos(ang)
        y = rad * math.sin(ang)
        if math.hypot(x - eye_v.x, y - eye_v.y) < 16.0:
            continue

        hit, loc, nor, _ = terrain_eval.ray_cast(inv_m @ Vector((x, y, 420.0)), Vector((0.0, 0.0, -1.0)))
        if not hit:
            continue
        wloc = terrain_eval.matrix_world @ loc
        if wloc.z < min_z or wloc.z > max_z or nor.z < 0.68:
            continue

        sc = rng.uniform(*scale_range)
        if _point_in_clear_boxes_3d(
            wloc.x, wloc.y, wloc.z, clear_boxes,
            margin_xy=tree_margin, tree_h=17.4 * sc, use_3d_z=use_3d_z,
        ):
            continue

        # Keep camera sightline unobstructed
        to_p = wloc - eye_v
        proj = to_p.dot(cam_dir)
        if 0.0 < proj < cam_dist * 0.72:
            perp = (to_p - cam_dir * proj).length
            if perp < 16.0:
                continue

        obj = bpy.data.objects.new(f"ArdenPine_{placed:04d}", conifer_mesh)
        obj.location = Vector((wloc.x, wloc.y, wloc.z - 0.65))
        obj.rotation_euler = Euler((0.0, 0.0, rng.uniform(0.0, math.tau)), "XYZ")
        obj.scale = Vector((sc, sc, sc))
        col.objects.link(obj)
        placed += 1
    print(f"  [BIOME] Scattered {placed} native Arden conifers (3D_z={use_3d_z}, clear_boxes={len(clear_boxes)})", flush=True)
    return placed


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
    out_im = bpy.data.images.new("ArdenV35Sheet2x2", width=W, height=H, alpha=False)
    out_im.pixels.foreach_set(canvas.ravel())
    out_im.filepath_raw = str(out_path)
    out_im.file_format = "JPEG"
    out_im.save()
    bpy.data.images.remove(out_im)
    print(f"[V3.5-AUDIT] Saved 2x2 contact sheet -> {out_path}", flush=True)


# ===========================================================================
# 6. ALL 4 REQUIRED V3.5 HERO MEGASTRUCTURE SHOTS (1600x900 Full Scanned PBR!)
# ===========================================================================
V35_HERO_SHOTS: list[dict[str, Any]] = [
    {
        "out": "ard_v35_1_abyssal_150m_open_pit_aerial.jpg",
        "site": "arden_loc_45.json",
        "terrain_kind": "abyssal_open_pit",
        "vfx": "abyssal_pit",
        # Framed cleanly so BOTH soaring 150m flaming smelter spires, tight V2.5 rim complex,
        # North cliff tunnel portal, and ALL 9 descending tiers down to -144m read in one iconic vista!
        "eye": (-332.0, -318.0, 262.0),
        "target": (46.0, 14.0, -28.0),
        "lens": 22.5,
        "sun_elev": 31.0,
        "sun_azim": -46.0,
        "exposure": 0.16,
        "wyvern_pads": (0, 1, 2, 5),
        "wyvern_yaws": {0: 180.0, 1: 172.0, 2: 185.0, 5: 45.0},
        "forest_r": 1250.0,
        "forest_count": 1050,
        "forest_scale": (0.95, 1.55),
        "tree_margin": 6.0,
        "min_z": -0.5,
        "use_3d_z": False,
        "extra_lights": [
            # Balanced electric-cyan 160m plasma bore shaft (crisp & readable -144m bore floor, ZERO white-out!)
            ((0.0, 0.0, -48.0),  (0.08, 0.84, 1.00),  65000.0, 6.0),
            ((0.0, 0.0, -96.0),  (0.06, 0.82, 1.00),  95000.0, 7.0),
            ((0.0, 0.0, -136.0), (0.06, 0.86, 1.00), 145000.0, 8.0),
            ((0.0, 0.0, -142.0), (1.00, 0.42, 0.08),  85000.0, 5.0),
            # Rich warm amber/sodium work-lamps down the 9-tier scaffolding & East zig-zag ore conveyors!
            ((-26.0, -108.0, -28.0), (1.00, 0.58, 0.16),  75000.0, 5.0),
            ((-26.0,  -84.0, -68.0), (1.00, 0.56, 0.14),  95000.0, 6.0),
            ((-26.0,  -60.0, -110.0), (1.00, 0.54, 0.14), 110000.0, 6.5),
            ((90.0,   42.0, -64.0),  (1.00, 0.58, 0.18), 115000.0, 6.5),
            ((90.0,  -42.0, -64.0),  (1.00, 0.58, 0.18), 115000.0, 6.5),
        ],
    },
    {
        "out": "ard_v35_2_eye_level_abyssal_pit_vertigo.jpg",
        "site": "arden_loc_45.json",
        "terrain_kind": "abyssal_open_pit",
        "vfx": "abyssal_pit",
        # HUMAN EYE-LEVEL (Z = -30.20m) standing ON the Tier-2 grated steel pit-wall catwalk (`X = -82.0`)!
        # Unobstructed panoramic vertigo plunge down 114 vertical meters past 7 cascading dark rock-bolted tiers,
        # stacked 9-tier switchback stair towers, zig-zag East conveyors, and towering concrete caisson super-piers
        # framing the blazing 160m cyan plasma beam striking the crisp glowing -144m bore chamber!
        "eye": (-82.0, -114.8, -30.20),
        "target": (14.0, 18.0, -82.0),
        "lens": 17.5,
        "sun_elev": 34.0,
        "sun_azim": -42.0,
        "exposure": 0.16,
        "wyvern_pads": (0, 1, 2),
        "wyvern_yaws": {0: 180.0, 1: 175.0, 2: 180.0},
        "forest_r": 620.0,
        "forest_count": 280,
        "forest_scale": (0.95, 1.50),
        "tree_margin": 6.0,
        "min_z": -0.5,
        "use_3d_z": False,
        "extra_lights": [
            # Foreground Tier-2 catwalk caged sodium work-lamps & warm stair glow descending down 7 tiers!
            ((-74.0, -114.8, -29.15), (1.00, 0.62, 0.20),  3800.0, 0.6),
            ((-56.0, -114.8, -29.15), (1.00, 0.60, 0.18),  5200.0, 0.8),
            ((-31.3, -111.0, -29.65), (1.00, 0.58, 0.16),  9500.0, 1.2),
            ((-26.0,  -98.0, -48.0),  (1.00, 0.56, 0.16), 34000.0, 2.8),
            ((-26.0,  -86.0, -68.0),  (1.00, 0.56, 0.16), 54000.0, 3.5),
            ((-26.0,  -74.0, -88.0),  (1.00, 0.54, 0.14), 72000.0, 4.2),
            ((-26.0,  -62.0, -112.0), (1.00, 0.54, 0.14), 88000.0, 4.8),
            ((-26.0,  -50.0, -134.0), (1.00, 0.54, 0.14), 96000.0, 5.2),
            # Crisp electric-cyan 160m plasma shaft + geothermal molten-amber glow inside -144m bore chamber!
            ((0.0, 0.0, -44.0),  (0.08, 0.84, 1.00),  68000.0, 6.0),
            ((0.0, 0.0, -90.0),  (0.06, 0.84, 1.00), 105000.0, 7.0),
            ((0.0, 0.0, -134.0), (0.06, 0.88, 1.00), 165000.0, 8.0),
            ((0.0, 0.0, -142.5), (1.00, 0.40, 0.08), 110000.0, 5.0),
            # East wall zig-zag ore conveyor warm sodium contrast pools
            ((66.0, -46.0, -96.0), (1.00, 0.58, 0.16),  95000.0, 5.5),
            ((98.0,  42.0, -56.0), (1.00, 0.60, 0.18),  95000.0, 5.5),
        ],
    },
    {
        "out": "ard_v35_3_elevated_skybase_citadel_hero.jpg",
        "site": "arden_loc_43.json",
        "terrain_kind": "curated_mountain_citadel",
        "vfx": "alpine_valley",
        # Sweeping golden-ratio 3/4 establishing vista framing 100% of Citadel Vanguard:
        # West Cliff Logistics Garrison (uncropped!) + Central 3-Arm Mountain-Carved Sherman Citadel + East Radar Summit!
        "eye": (-388.0, -356.0, 144.0),
        "target": (-16.0, 56.0, 24.0),
        "lens": 25.5,
        "sun_elev": 26.0,
        "sun_azim": -132.0,
        "exposure": 0.18,
        "wyvern_pads": (0, 1, 2, 3, 6),
        "wyvern_yaws": {0: 4.0, 1: -5.0, 2: 0.0, 3: -6.0, 6: 14.0},
        "extra_wyverns": [
            {"loc": (0.0, 34.0, 0.02), "yaw": 0.0, "tag": "Wyvern_TrenchDocked"},
        ],
        "forest_r": 1520.0,
        "forest_count": 2100,
        "forest_scale": (0.95, 1.65),
        "tree_margin": 4.0,
        "min_z": -62.0,
        "max_z": 185.0,
        "use_3d_z": True,
        "extra_lights": [
            # Warm/cyan illuminated central 46m Hangar Trench maw + flanking squadron hangar bays!
            ((0.0, 28.0, 11.0),   (0.55, 0.88, 1.00), 160000.0, 7.0),
            ((0.0, 52.0, 10.0),   (1.00, 0.80, 0.48), 140000.0, 7.0),
            ((-64.0, 34.0, 8.0),  (1.00, 0.78, 0.44),  85000.0, 5.0),
            ((+64.0, 34.0, 8.0),  (1.00, 0.78, 0.44),  85000.0, 5.0),
            ((-122.0, 48.0, 8.0), (1.00, 0.78, 0.44),  75000.0, 5.0),
            ((+122.0, 48.0, 8.0), (1.00, 0.78, 0.44),  75000.0, 5.0),
            ((-258.0, 58.0, 12.0), (0.62, 0.88, 1.00),  95000.0, 6.0),
            ((0.0, 108.0, 74.0),  (0.66, 0.88, 1.00), 190000.0, 9.0),
        ],
    },
    {
        "out": "ard_v35_4_skybase_underdeck_low_angle_scale.jpg",
        "site": "arden_loc_43.json",
        "terrain_kind": "curated_mountain_citadel",
        "vfx": "alpine_valley",
        # EPIC LOW-ANGLE MONUMENTAL SCALE SHOT perched just above the lush pine canopy in the -48m alpine gorge,
        # looking straight UP through the dramatic corridor between the West Wing Arm piers (left) and the colossal
        # Double-Wide Central Carrier Arm piers & Warren trusses (right) toward the glowing Hangar Trench & Citadel!
        "eye": (-58.0, -172.0, -22.0),
        "target": (4.0, 48.0, 36.0),
        "lens": 21.0,
        "sun_elev": 24.0,
        "sun_azim": -126.0,
        "exposure": 0.22,
        "wyvern_pads": (0, 1, 2, 3, 6),
        "wyvern_yaws": {0: 4.0, 1: -5.0, 2: 0.0, 3: -6.0, 6: 14.0},
        "extra_wyverns": [
            {"loc": (0.0, 34.0, 0.02), "yaw": 0.0, "tag": "Wyvern_TrenchDocked"},
            # Banking combat-configuration Wyvern V4.5 (retracted gear!) climbing heroically past the Citadel!
            {"loc": (28.0, -92.0, 40.0), "yaw": -32.0, "pitch": -12.0, "roll": 28.0, "in_flight": True, "tag": "Wyvern_CombatFlyby"},
        ],
        "forest_r": 1150.0,
        "forest_count": 1750,
        "forest_scale": (1.05, 1.75),
        "tree_margin": 4.0,
        "min_z": -62.0,
        "max_z": 185.0,
        "use_3d_z": True,
        "extra_lights": [
            # Uplighting under carrier deck trusses, concrete piers & shadowed aprons for crisp monumental scale!
            ((0.0, -68.0, -14.0),    (0.70, 0.88, 1.00), 180000.0, 8.0),
            ((0.0, -118.0, -16.0),   (0.72, 0.88, 1.00), 140000.0, 8.0),
            ((-96.0, -76.0, -14.0),  (1.00, 0.78, 0.46), 130000.0, 7.0),
            ((0.0, 28.0, 11.0),      (0.55, 0.88, 1.00), 210000.0, 7.0),
            ((0.0, 52.0, 10.0),      (1.00, 0.80, 0.48), 180000.0, 7.0),
            ((-64.0, 34.0, 8.0),     (1.00, 0.78, 0.44), 110000.0, 5.0),
            ((+64.0, 34.0, 8.0),     (1.00, 0.78, 0.44), 110000.0, 5.0),
            ((0.0, 108.0, 74.0),     (0.66, 0.88, 1.00), 220000.0, 9.0),
        ],
    },
]


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Export curated military_v4_5 GLBs & render 4 Arden V3.5 Hero Megastructure shots.")
    ap.add_argument("--export-m45-glbs", action="store_true", help="Export all 18 curated military_v4_5 hero GLBs + manifest JSON and exit")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--only", type=str, default="")
    args = ap.parse_args(argv)

    if args.export_m45_glbs:
        export_curated_mil45_hero_glbs()
        return

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t_all = time.time()
    scene = bpy.context.scene
    info = v25.configure_cycles(scene, samples=args.samples, width=args.width, height=args.height)
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 1.6
    scene.cycles.volume_max_steps = 64
    print(f"[V3.5-AUDIT] Cycles configured: {info}", flush=True)

    lib = ArdenV35PBRMeshLibrary()
    lib.ensure_kit("arden_outpost_v1")
    conifer_mesh = lib.get_mesh("ard_forest_conifer_hero_cluster")
    wyverns = v25.WyvernArdenCache()

    only_set = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else None
    rendered_paths: list[Path] = []
    report_path = OUT_DIR / "v35_hero_audit_report.json"
    existing_by_file: dict[str, dict[str, Any]] = {}
    if only_set and report_path.is_file():
        try:
            prev = json.loads(report_path.read_text(encoding="utf-8"))
            existing_by_file = {s["file"]: s for s in prev.get("shots", []) if "file" in s}
        except Exception:
            existing_by_file = {}
    report: dict[str, Any] = {"shots": []}

    for idx, shot in enumerate(V35_HERO_SHOTS, start=1):
        out_path = OUT_DIR / shot["out"]
        if only_set and shot["out"] not in only_set and str(idx) not in only_set:
            rendered_paths.append(out_path)
            if shot["out"] in existing_by_file:
                report["shots"].append(existing_by_file[shot["out"]])
            continue

        t0 = time.time()
        print(f"\n=== V3.5 HERO SHOT {idx}/{len(V35_HERO_SHOTS)}: {shot['out']} ({shot['site']}) ===", flush=True)
        v25.clear_scene_objects(scene)
        scene.view_settings.exposure = float(shot.get("exposure", 0.16))
        v25.setup_arden_atmosphere(scene, sun_elev_deg=shot["sun_elev"], sun_azim_deg=shot["sun_azim"])
        terrain_obj = build_v35_terrain(scene, shot["terrain_kind"])

        doc = v25.instantiate_site(
            scene, PLACES_DIR / shot["site"], lib, wyverns,
            wyvern_pads=shot["wyvern_pads"],
            wyvern_yaw_offsets=shot["wyvern_yaws"],
            extra_lights=shot.get("extra_lights"),
        )

        # Optional extra hero Wyvern placements (e.g. trench-docked & gear-retracted combat flyby!)
        if shot.get("extra_wyverns"):
            wcol = bpy.data.collections.new("HeroExtraWyverns")
            scene.collection.children.link(wcol)
            for wspec in shot["extra_wyverns"]:
                wloc = wspec["loc"]
                wyaw = float(wspec.get("yaw", 0.0))
                wpitch = float(wspec.get("pitch", 0.0))
                wroll = float(wspec.get("roll", 0.0))
                wtag = wspec["tag"]
                if wspec.get("in_flight", False):
                    parts = wyverns._load()
                    rot_m = Euler((math.radians(wroll), math.radians(wpitch), math.radians(wyaw)), "XYZ").to_matrix().to_4x4()
                    xf = Matrix.Translation(Vector(wloc)) @ rot_m
                    hull_m, hull_lm = parts[0]  # Main hull only (landing gear retracted!)
                    hobj = bpy.data.objects.new(wtag, hull_m)
                    hobj.matrix_world = xf @ hull_lm
                    wcol.objects.link(hobj)
                    hull_m.calc_loop_triangles()
                    print(f"  [WYVERN-FLIGHT] Placed {wtag} ({len(hull_m.loop_triangles):,d} tris, gear retracted, rot=({wroll},{wpitch},{wyaw})) at {wloc}", flush=True)
                else:
                    tris = wyverns.place(wcol, wloc, yaw_deg=wyaw, scale=1.0, tag=wtag)
                    print(f"  [WYVERN-HERO] Placed {wtag} ({tris:,d} tris) at {wloc}", flush=True)

        if shot.get("vfx") == "abyssal_pit":
            add_abyssal_pit_mist_and_beam(scene)
        elif shot.get("vfx") == "alpine_valley":
            add_alpine_valley_mist(scene)

        trees_n = scatter_arden_pines_v35(
            scene, conifer_mesh, terrain_obj, doc["clear_boxes"],
            radius_max=shot["forest_r"],
            count=shot["forest_count"],
            seed=9950 + idx * 31,
            eye=shot["eye"],
            target=shot["target"],
            scale_range=shot["forest_scale"],
            tree_margin=shot.get("tree_margin", 4.2),
            min_z=shot.get("min_z", -60.0),
            max_z=shot.get("max_z", 195.0),
            use_3d_z=bool(shot.get("use_3d_z", False)),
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
            "z_bounds_m": doc["bounds"]["z"],
            "instances": doc["counts"]["instances"],
            "groundworks_instances": doc["counts"]["groundworks_instances"],
            "mine_pit_instances": doc["counts"].get("mine_pit_instances", 0),
            "clear_boxes": len(doc["clear_boxes"]),
            "regional_biome_trees": trees_n,
            "render_s": round(dt, 1),
        })

    sheet_path = OUT_DIR / "ard_v35_contact_sheet_2x2.jpg"
    build_contact_sheet_2x2(rendered_paths, sheet_path)
    report["total_s"] = round(time.time() - t_all, 1)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\n[V3.5-AUDIT] All {len(V35_HERO_SHOTS)} full scanned-PBR hero shots + 2x2 sheet finished in {report['total_s']}s!", flush=True)


if __name__ == "__main__":
    main()
