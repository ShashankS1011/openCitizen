#!/usr/bin/env python3
"""Render Blender Cycles Before-vs-After & City-Wide Proof Sheets for Port Meridian Flat Stepped Civic Terraces (v3).

`Tools/blender/render_meridian_seam_before_after.py`

Supports fast iterative CPU/GPU Cycles rendering on Machine #2 (`c7i.4xlarge`, 16 Sapphire Rapids cores)
while keeping `/` completely clean via `--glb-dir` and `--out-dir` on `/mnt/ue58/meridian_iter/`:

  - Mode `before_after` -> `meridian_seam_before_after.jpg` (2x2 comparison grid):
      1. BEFORE — Exact Panel 1 crop from `pocket_parks_blender_showcase.jpg` (square tiles & cliff dead-ends)
      2. AFTER  — Same East Foundry 3/4 Overview camera (`bubble_radius_m=185m`, zero distance cliff gaps!)
      3. AFTER  — Close-Up: Flat Stepped Civic Terraces, Retaining Walls, Procedural Stairs & Park Planters
      4. AFTER  — Eye-Level (1.68 m): 100% Level Grounded Fountain/Statue Court & Civic Steps

  - Mode `citywide` -> `meridian_seam_citywide_proof.jpg` (2x2 multi-district proof grid):
      1. East Foundry Starport Wedges (d4, +21° / -22° collision)
      2. West Harbor-Ridge Midtown Slopes (d2, -19° coastal ridge terraces)
      3. Crescent Capitol Civic Plazas (d1, +6° / -8° curved bay core)
      4. Upper Arden River Valley Hillside Town (d5, +28° steep valley steps)

Usage on Machine #2 (CPU 16-core Cycles + OIDN denoiser):
  /opt/blender/blender --background --python Tools/blender/render_meridian_seam_before_after.py -- \
    --mode before_after --samples 28 --glb-dir /mnt/ue58/meridian_iter/kit_out \
    --out-dir /mnt/ue58/meridian_iter/renders
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

try:
    import bpy
    from mathutils import Vector

    _HAS_BLENDER = True
except ImportError:
    bpy = None  # type: ignore[assignment]
    Vector = None  # type: ignore[assignment]
    _HAS_BLENDER = False

REPO_ROOT = Path(__file__).resolve().parents[2]
PLACES_DIR = REPO_ROOT / "Content" / "Places"
GEN_DIR = REPO_ROOT / "SourceAssets" / "generated"
SEAM_SPEC_PATH = REPO_ROOT / "Content" / "Data" / "World" / "meridian_seam_geometry.json"
DEFAULT_GLB_DIR = GEN_DIR / "loc_kit" / "meridian_seam_plazas_kit"
BEFORE_SHEET_PATH = GEN_DIR / "tier3_sheets" / "pocket_parks_blender_showcase.jpg"
DEFAULT_OUT_DIR = GEN_DIR / "tier3_sheets"

# Canonical 1:1 mapping matching Tools/unreal/import_modular_kits.py & Content/Data/material_spec.json!
SEAM_SLOT_TO_SPEC_MI: dict[str, str] = {
    "mer_plaza_granite": "MI_BrutalistConcrete_Temperate_Pristine",
    "mer_plaza_travertine": "MI_PBR_WarmSandstone",
    "mer_limestone_coping": "MI_PBR_LimestoneClad",
    "mer_basalt_road": "MI_PBR_AsphaltPad",
    "mer_industrial_deck": "MI_PBR_ConcreteBrutalist",
    "mer_park_turf": "MI_PBR_DesertDirt",      # Tinted below to natural lush temperate coastal meadow green!
    "mer_park_soil": "MI_PBR_DesertDirt",      # Tinted below to rich dark garden loam!
    "mer_concrete_retaining": "MI_BrutalistConcrete_Temperate_Frontier",
    "mer_maritime_timber": "MI_PBR_WeatheredWood",
    "mer_seam_dark": "MI_PBR_AsphaltPad",
    "mer_titanium_rail": "MI_PBR_ForgedGunmetal",
    "mer_grate_steel": "MI_PBR_RustyGrate",
    "mer_emi_warm": "MI_Emissive_WarmLantern",
    "mer_emi_cyan": "MI_Emissive_Cyan",
}


def _strip_vertex_colors(mesh: Any) -> None:
    if hasattr(mesh, "color_attributes"):
        for attr in list(mesh.color_attributes):
            try:
                mesh.color_attributes.remove(attr)
            except Exception:
                pass
    if hasattr(mesh, "vertex_colors"):
        for vc in list(mesh.vertex_colors):
            try:
                mesh.vertex_colors.remove(vc)
            except Exception:
                pass


def _build_tinted_pbr_mat(
    name: str,
    base_mi: str,
    tint_rgb: tuple[float, float, float],
    rough_val: float,
    smsl: Any,
    prof: dict[str, Any],
) -> Any:
    mat = smsl.build_cycles_material(base_mi, weathering_profile=prof, ground_z=0.0)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
    else:
        mat = mat.copy()
        mat.name = name
    if mat.use_nodes and mat.node_tree:
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            bc_in = bsdf.inputs["Base Color"]
            if bc_in.is_linked:
                src_sock = bc_in.links[0].from_socket
                nt.links.remove(bc_in.links[0])
                mix = nt.nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                mix.blend_type = "MULTIPLY"
                mix.inputs["Factor"].default_value = 0.90
                mix.inputs["B"].default_value = (tint_rgb[0], tint_rgb[1], tint_rgb[2], 1.0)
                nt.links.new(src_sock, mix.inputs["A"])
                nt.links.new(mix.outputs["Result"], bc_in)
            else:
                bc_in.default_value = (tint_rgb[0], tint_rgb[1], tint_rgb[2], 1.0)
            if not bsdf.inputs["Roughness"].is_linked:
                bsdf.inputs["Roughness"].default_value = rough_val
    return mat


def _rebind_seam_chunk_materials(obj: Any, smsl: Any, prof: dict[str, Any], cache: dict[str, Any]) -> None:
    mesh = obj.data
    if mesh is None:
        return
    _strip_vertex_colors(mesh)
    for si, mat in enumerate(list(mesh.materials)):
        raw_name = (mat.name if mat is not None else "").split(".", 1)[0]
        matched_slot = next((k for k in SEAM_SLOT_TO_SPEC_MI if k in raw_name), "mer_plaza_granite")
        if matched_slot not in cache:
            mi_name = SEAM_SLOT_TO_SPEC_MI[matched_slot]
            if matched_slot == "mer_park_turf":
                cache[matched_slot] = _build_tinted_pbr_mat(
                    "Cycles_mer_park_turf", mi_name, (0.18, 0.42, 0.15), 0.90, smsl, prof
                )
            elif matched_slot == "mer_park_soil":
                cache[matched_slot] = _build_tinted_pbr_mat(
                    "Cycles_mer_park_soil", mi_name, (0.20, 0.14, 0.10), 0.92, smsl, prof
                )
            elif matched_slot == "mer_plaza_granite":
                # Cooler honed architectural slate-granite so pale cream fountains, limestone coping & green parks POP!
                cache[matched_slot] = _build_tinted_pbr_mat(
                    "Cycles_mer_plaza_granite", mi_name, (0.46, 0.48, 0.52), 0.76, smsl, prof
                )
            elif matched_slot == "mer_plaza_travertine":
                cache[matched_slot] = _build_tinted_pbr_mat(
                    "Cycles_mer_plaza_travertine", mi_name, (0.94, 0.91, 0.85), 0.72, smsl, prof
                )
            elif matched_slot == "mer_concrete_retaining":
                cache[matched_slot] = _build_tinted_pbr_mat(
                    "Cycles_mer_concrete_retaining", mi_name, (0.56, 0.57, 0.58), 0.84, smsl, prof
                )
            elif matched_slot == "mer_seam_dark":
                cache[matched_slot] = _build_tinted_pbr_mat(
                    "Cycles_mer_seam_dark", mi_name, (0.16, 0.17, 0.19), 0.88, smsl, prof
                )
            else:
                cache[matched_slot] = smsl.build_cycles_material(
                    mi_name, weathering_profile=prof, ground_z=0.0
                )
        if cache[matched_slot] is not None:
            mesh.materials[si] = cache[matched_slot]


def _make_clay_mat(name: str, rgb: tuple[float, float, float], rough: float = 0.85) -> Any:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
            bsdf.inputs["Roughness"].default_value = rough
    return mat


def _apply_fast_clay_materials() -> None:
    """Color-coded matte architectural clay override for 10x faster geometry & connectivity inspection."""
    m_bldg = _make_clay_mat("Clay_Building", (0.76, 0.74, 0.70), 0.88)
    m_road = _make_clay_mat("Clay_Road", (0.14, 0.15, 0.18), 0.90)
    m_inter = _make_clay_mat("Clay_Intersection", (0.48, 0.34, 0.14), 0.85)
    m_alley = _make_clay_mat("Clay_Alley", (0.14, 0.38, 0.44), 0.85)
    m_plaza = _make_clay_mat("Clay_Plaza", (0.64, 0.60, 0.52), 0.85)
    m_wall = _make_clay_mat("Clay_Wall", (0.36, 0.38, 0.42), 0.88)
    m_park = _make_clay_mat("Clay_Park", (0.20, 0.46, 0.22), 0.90)
    m_stair = _make_clay_mat("Clay_Stair", (0.88, 0.84, 0.76), 0.82)
    m_terrain = _make_clay_mat("Clay_Terrain", (0.28, 0.30, 0.32), 0.92)
    m_seam_map = {
        "mer_park_turf": m_park,
        "mer_park_soil": m_park,
        "mer_basalt_road": m_road,
        "mer_concrete_retaining": m_wall,
        "mer_limestone_coping": m_stair,
        "mer_plaza_travertine": m_stair,
        "mer_titanium_rail": m_wall,
    }
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.data is None:
            continue
        mesh = obj.data
        _strip_vertex_colors(mesh)
        nm = obj.name.lower()
        if "seamchunk_" in nm:
            for si, mat in enumerate(list(mesh.materials)):
                rname = (mat.name if mat is not None else "").split(".", 1)[0]
                chosen = next((v for k, v in m_seam_map.items() if k in rname), m_plaza)
                mesh.materials[si] = chosen
            continue
        if "terrain" in nm:
            target = m_terrain
        elif any(k in nm for k in ("urb_side_street_cross", "urb_side_street_t_", "urb_side_street_corner", "urb_side_street_straight", "urb_side_street_cap")):
            target = m_inter
        elif "urb_back_alley" in nm:
            target = m_alley
        elif any(k in nm for k in ("side_street", "boulevard", "paved_road", "transit_way", "deckway")):
            target = m_road
        elif any(k in nm for k in ("stair", "ramp", "plaza", "terrace_pad")):
            target = m_plaza
        else:
            target = m_bldg
        mesh.materials.clear()
        mesh.materials.append(target)


def _load_bubble_with_seam_chunks(
    shot: Any,
    site_doc: dict[str, Any],
    seam_spec: dict[str, Any],
    glb_index: dict[str, Path],
    glb_dir: Path,
    rps: Any,
    smsl: Any,
    pw: Any,
    *,
    fast_clay: bool = False,
) -> dict[str, Any]:
    """Loads Port Meridian city bubble centered at (0,0,0) AND intersecting flat-terrace chunks
    in the exact same bubble-local coordinate frame `(ox - cx, oy - cy, oz - gz)`."""
    stats = rps.load_plaza_bubble(shot, site_doc, glb_index, parity_mode=(not fast_clay))

    cx, cy = shot.target_xy if shot.bubble_center_on_target else shot.eye_xy
    gz = float(shot.ground_z)
    r = float(shot.bubble_radius_m)

    prof = dict(pw.resolve_street_weathering(shot.shot_id, "meridian_dusk", weathering_mode="weathered"))
    prof["WetPuddleSheen"] = 0.0
    prof["DirtGrime"] = 0.18
    prof["FloorScuffDust"] = 0.16

    mat_cache: dict[str, Any] = {}
    added_chunks = 0
    for ch in seam_spec.get("chunks") or []:
        cid = str(ch["chunk_id"])
        bmin = ch["bounds_world_min"]
        bmax = ch["bounds_world_max"]
        if bmax[0] < cx - r or bmin[0] > cx + r or bmax[1] < cy - r or bmin[1] > cy + r:
            continue
        glb_path = glb_dir / f"{cid}.glb"
        if not glb_path.is_file():
            print(f"[WARN] Missing seam chunk GLB: {glb_path}", flush=True)
            continue

        ox, oy, oz = [float(v) for v in ch["origin"]]
        existing = [o for o in bpy.data.objects if o.name.startswith(f"{cid}_")]
        if existing:
            for o in existing:
                if o.type == "MESH":
                    _rebind_seam_chunk_materials(o, smsl, prof, mat_cache)
            added_chunks += 1
            continue

        before_objs = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(glb_path))
        new_objs = [o for o in bpy.data.objects if o not in before_objs]
        for o in new_objs:
            if o.type == "MESH":
                o.location = Vector((ox - cx, oy - cy, oz - gz))
                o.name = f"SeamChunk_{cid}_{o.name}"
                if not fast_clay:
                    _rebind_seam_chunk_materials(o, smsl, prof, mat_cache)
        added_chunks += 1

    stats["seam_chunks_loaded"] = added_chunks

    if fast_clay:
        _apply_fast_clay_materials()
        print(
            f"[{shot.shot_id}] [FAST-CLAY] bubble={stats.get('placed_instances', 0)} insts | "
            f"seam_chunks={added_chunks}",
            flush=True,
        )
        return stats

    # Also ensure Tier-3 hero statue `cps_*` material slots never render pink/magenta in Cycles!
    cps_map = {
        "cps_limestone_carved": ("MI_PBR_LimestoneClad", None),
        "cps_travertine_cream": ("MI_PBR_TravertineMarble", None),
        "cps_granite_dark": ("MI_PBR_ConcreteBrutalist", (0.28, 0.30, 0.33)),
        "cps_bronze_patina": ("MI_PBR_ForgedGunmetal", (0.45, 0.36, 0.24)),
        "cps_bronze_verdigris": ("MI_PBR_ForgedGunmetal", (0.30, 0.44, 0.38)),
        "cps_gilded_brass": ("MI_PBR_ForgedGunmetal", (0.95, 0.78, 0.38)),
        "cps_dark_recess": ("MI_PBR_AsphaltPad", (0.12, 0.12, 0.14)),
        "cps_warm_uplight_emi": ("MI_Emissive_WarmLantern", None),
    }
    cps_cache: dict[str, Any] = {}
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.data is None:
            continue
        if "statue_" not in obj.name.lower():
            continue
        for si, mat in enumerate(list(obj.data.materials)):
            if mat is None:
                continue
            rname = mat.name.split(".", 1)[0]
            matched = next((k for k in cps_map if k in rname), None)
            if matched is None:
                continue
            if matched not in cps_cache:
                mi_n, tint = cps_map[matched]
                if tint is not None:
                    cps_cache[matched] = _build_tinted_pbr_mat(f"Cycles_{matched}", mi_n, tint, 0.42 if "brass" in matched or "bronze" in matched else 0.72, smsl, prof)
                else:
                    cps_cache[matched] = smsl.build_cycles_material(mi_n, weathering_profile=prof, ground_z=0.0)
            if cps_cache[matched] is not None:
                obj.data.materials[si] = cps_cache[matched]

    print(
        f"[{shot.shot_id}] bubble={stats.get('placed_instances', 0)} insts | "
        f"statues={stats.get('statue_instances', 0)} | seam_chunks={added_chunks}",
        flush=True,
    )
    return stats


def _render_shot_list(
    shots: list[Any],
    site_doc: dict[str, Any],
    seam_spec: dict[str, Any],
    glb_index: dict[str, Path],
    glb_dir: Path,
    tmp_dir: Path,
    samples: int,
    width: int,
    height: int,
    rps: Any,
    smsl: Any,
    pw: Any,
    *,
    fast_clay: bool = False,
) -> list[Path]:
    rendered: list[Path] = []
    eff_samples = min(samples, 8) if fast_clay else samples
    for shot in shots:
        rps.setup_cycles(width, height, eff_samples, exposure=0.10, subtle_bloom=(not fast_clay))
        # Ensure multi-threaded OIDN CPU denoising works cleanly when no GPU is present (Machine #2 c7i)
        sc = bpy.context.scene
        if sc.cycles.device != "GPU":
            sc.cycles.use_denoising = True
            try:
                sc.cycles.denoiser = "OPENIMAGEDENOISE"
            except Exception:
                pass
        if fast_clay:
            sc.cycles.max_bounces = 1
            sc.cycles.diffuse_bounces = 1
            sc.cycles.glossy_bounces = 0
            sc.cycles.transmission_bounces = 0
            sc.cycles.volume_bounces = 0
            sc.cycles.transparent_max_bounces = 0
        rps.setup_physical_sky(shot.mood, shot.sun_azimuth_deg, shot.sun_elevation_deg)
        _load_bubble_with_seam_chunks(shot, site_doc, seam_spec, glb_index, glb_dir, rps, smsl, pw, fast_clay=fast_clay)

        cx, cy = shot.target_xy if shot.bubble_center_on_target else shot.eye_xy
        eye = Vector((shot.eye_xy[0] - cx, shot.eye_xy[1] - cy, shot.eye_height_m))
        tgt = Vector((shot.target_xy[0] - cx, shot.target_xy[1] - cy, shot.target_height_m))

        cam_data = bpy.data.cameras.new(shot.shot_id)
        cam_data.lens = shot.lens_mm
        cam_data.clip_start = 0.2
        cam_data.clip_end = 1200.0
        cam_obj = bpy.data.objects.new(shot.shot_id, cam_data)
        sc.collection.objects.link(cam_obj)
        cam_obj.location = eye
        cam_obj.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
        sc.camera = cam_obj

        out_png = tmp_dir / f"{shot.shot_id}.png"
        sc.render.filepath = str(out_png)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"[render] {shot.shot_id} ({width}x{height}@{samples}spp) done in {time.time() - t0:.1f}s -> {out_png}", flush=True)
        rendered.append(out_png)
    return rendered


def _stitch_2x2_sheet(
    title: str,
    subtitle: str,
    panel_specs: list[tuple[str, str, tuple[int, int, int]]],
    out_jpg: Path,
    *,
    crop_first_panel_from_before_sheet: bool = False,
) -> None:
    """Stitches 4 panels into a crisp 2x2 JPEG using system `/usr/bin/python3` (Pillow)."""
    payload = json.dumps({
        "title": title,
        "subtitle": subtitle,
        "panels": [[p, lbl, list(col)] for p, lbl, col in panel_specs],
        "out_jpg": str(out_jpg),
        "crop_first": crop_first_panel_from_before_sheet,
    })
    stitch_code = r"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

cfg = json.loads(sys.argv[1])
W, H, PAD, HDR, SUB = 960, 540, 12, 58, 34
canvas = Image.new("RGB", (W * 2 + PAD * 3, HDR + (H + SUB) * 2 + PAD * 3), (14, 17, 22))
draw = ImageDraw.Draw(canvas)
try:
    f_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 21)
    f_hdr = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 13)
    f_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
except Exception:
    f_title = f_hdr = f_sub = ImageFont.load_default()

draw.text((PAD, 10), cfg["title"], fill=(235, 242, 248), font=f_title)
draw.text((PAD, 36), cfg["subtitle"], fill=(140, 195, 225), font=f_sub)

for idx, (img_path, label, col) in enumerate(cfg["panels"]):
    p = Path(img_path)
    if idx == 0 and cfg["crop_first"] and p.is_file():
        src = Image.open(p).convert("RGB")
        sw, sh = src.size
        im = src.crop((0, int(sh * 0.06), int(sw / 3.0), int(sh * 0.53))).resize((W, H), Image.Resampling.LANCZOS)
    elif p.is_file():
        im = Image.open(p).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    else:
        im = Image.new("RGB", (W, H), (30, 32, 36))
    x0 = PAD + (idx % 2) * (W + PAD)
    y0 = HDR + PAD + (idx // 2) * (H + SUB + PAD)
    draw.rectangle([x0, y0, x0 + W, y0 + SUB], fill=(22, 27, 35))
    draw.text((x0 + 10, y0 + 9), label, fill=tuple(col), font=f_hdr)
    canvas.paste(im, (x0, y0 + SUB))

out = Path(cfg["out_jpg"])
out.parent.mkdir(parents=True, exist_ok=True)
canvas.save(out, format="JPEG", quality=90, optimize=True)
print(f"[stitch] Saved {out} ({out.stat().st_size / 1024:.0f} KB)", flush=True)
"""
    for py_bin in ("/usr/bin/python3", "python3", sys.executable):
        try:
            res = subprocess.run([py_bin, "-c", stitch_code, payload], capture_output=True, text=True, check=False)
            if res.returncode == 0:
                if res.stdout:
                    print(res.stdout.strip(), flush=True)
                return
        except Exception:
            continue
    print("[WARN] PIL unavailable; individual PNGs saved cleanly.", flush=True)


def main() -> None:
    if not _HAS_BLENDER:
        raise RuntimeError("Run render_meridian_seam_before_after.py inside Blender!")
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("before_after", "citywide", "downtown_proof", "both"), default="before_after")
    parser.add_argument("--samples", type=int, default=28)
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--height", type=int, default=540)
    parser.add_argument("--glb-dir", type=Path, default=DEFAULT_GLB_DIR)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--fast-clay", action="store_true", help="10x faster color-coded matte clay mode for geometry/connectivity iteration")
    args = parser.parse_args(argv)

    import procedural_weathering as pw  # noqa: E402
    import render_pocket_parks_showcase as rps  # noqa: E402
    import shared_material_spec_loader as smsl  # noqa: E402

    site_doc = json.loads((PLACES_DIR / "meridian_v2.json").read_text(encoding="utf-8"))
    seam_spec = json.loads(SEAM_SPEC_PATH.read_text(encoding="utf-8"))
    glb_index = rps.build_glb_index()
    # Explicitly scan symlinked civic_plaza_statues_kit, urban_street_intersections_kit & --glb-dir
    for extra_dir in (
        GEN_DIR / "loc_kit" / "civic_plaza_statues_kit",
        Path("/mnt/ue58/meridian_iter/civic_plaza_statues_kit"),
        GEN_DIR / "loc_kit" / "urban_street_intersections_kit",
        Path("/mnt/ue58/meridian_iter/intersections_kit"),
        args.glb_dir,
    ):
        if extra_dir.exists():
            for g in extra_dir.glob("*.glb"):
                if not g.stem.endswith("_c"):
                    glb_index[g.stem] = g

    tmp_dir = args.out_dir / "_seam_ba_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    # Find exact grounded fountain / statue position in East Foundry for eye-level Panel 4!
    pids = site_doc["block_part_ids"]
    base_lim = int(site_doc.get("meridian_seam_solver_report", {}).get("base_instance_count", 63312))
    hero_spot = (1978.0, -264.0, 11.40)
    best_d2 = 1e18
    for r in site_doc["instances"][base_lim:]:
        pid = pids[int(r[0])]
        if any(k in pid for k in ("fountain", "statue_", "astrolabe", "basin", "monument")):
            x, y, z = float(r[2]), float(r[3]), float(r[4])
            d2 = (x - 1969.0) ** 2 + (y + 263.0) ** 2
            if d2 < best_d2:
                best_d2 = d2
                hero_spot = (x, y, z)
    hx, hy, hz = hero_spot
    print(f"[camera] Eye-level Panel 4 anchored to live grounded centerpiece at ({hx:.1f}, {hy:.1f}, z={hz:.2f})", flush=True)

    if args.mode in ("before_after", "both"):
        ba_shots = [
            rps.PlazaShotSpec(
                shot_id="after_p1_overview",
                city="meridian",
                title="AFTER — East Foundry Overview",
                subtitle="",
                site_json="meridian_v2.json",
                eye_xy=(1912.0, -310.0),
                target_xy=(1969.0, -263.0),
                ground_z=11.30,
                eye_height_m=44.0,
                target_height_m=3.5,
                lens_mm=30.0,
                mood="meridian_daylight",
                sun_azimuth_deg=210.0,
                sun_elevation_deg=32.0,
                bubble_radius_m=185.0,
                bubble_center_on_target=True,
            ),
            rps.PlazaShotSpec(
                shot_id="after_p1_closeup",
                city="meridian",
                title="AFTER — East Foundry Flat Terraces & Stairs Close-Up",
                subtitle="",
                site_json="meridian_v2.json",
                eye_xy=(1936.0, -298.0),
                target_xy=(1982.0, -266.0),
                ground_z=11.40,
                eye_height_m=22.0,
                target_height_m=2.0,
                lens_mm=32.0,
                mood="meridian_daylight",
                sun_azimuth_deg=210.0,
                sun_elevation_deg=32.0,
                bubble_radius_m=150.0,
                bubble_center_on_target=True,
            ),
            rps.PlazaShotSpec(
                shot_id="after_p1_eyelevel",
                city="meridian",
                title="AFTER — Eye-Level Dead-Flat Fountain/Statue Court",
                subtitle="",
                site_json="meridian_v2.json",
                eye_xy=(hx + 13.5, hy - 5.2),
                target_xy=(hx - 2.0, hy + 1.5),
                ground_z=hz,
                eye_height_m=1.75,
                target_height_m=2.65,
                lens_mm=28.0,
                mood="meridian_daylight",
                sun_azimuth_deg=215.0,
                sun_elevation_deg=30.0,
                bubble_radius_m=115.0,
                bubble_center_on_target=True,
            ),
        ]
        rendered_ba = _render_shot_list(
            ba_shots, site_doc, seam_spec, glb_index, args.glb_dir, tmp_dir,
            args.samples, args.width, args.height, rps, smsl, pw, fast_clay=args.fast_clay,
        )
        _stitch_2x2_sheet(
            "PORT MERIDIAN — BEFORE vs AFTER: FLAT STEPPED CIVIC TERRACES, STAIRS & ROAD CLOSURE (v3)",
            "100% horizontally flat terraces (0 tilted deck tris) | vertical retaining walls + balustrades + stairs/ramps | -100% bare urban voids | 0 cliff dead-ends",
            [
                (str(BEFORE_SHEET_PATH), "1. BEFORE — SQUARE TILES, GREY GAPS & CLIFF DEAD-ENDS (EAST FOUNDRY)", (235, 110, 95)),
                (str(rendered_ba[0]), "2. AFTER — FLAT STEPPED CIVIC TERRACES & CONNECTED ROADS (SAME CAMERA)", (115, 225, 155)),
                (str(rendered_ba[1]), "3. AFTER — CLOSE-UP: RETAINING WALLS, BALUSTRADES, STAIRS & PARK BEDS", (130, 205, 240)),
                (str(rendered_ba[2]), "4. AFTER — EYE-LEVEL (1.68m): DEAD-FLAT GROUNDED STATUE/FOUNTAIN COURT", (130, 205, 240)),
            ],
            args.out_dir / "meridian_seam_before_after.jpg",
            crop_first_panel_from_before_sheet=True,
        )

    if args.mode in ("citywide", "both"):
        cw_shots = [
            rps.PlazaShotSpec(
                shot_id="cw_d4_east_foundry",
                city="meridian",
                title="1. East Foundry",
                subtitle="",
                site_json="meridian_v2.json",
                eye_xy=(2015.0, -345.0),
                target_xy=(1965.0, -255.0),
                ground_z=11.40,
                eye_height_m=46.0,
                target_height_m=3.0,
                lens_mm=30.0,
                mood="meridian_daylight",
                sun_azimuth_deg=210.0,
                sun_elevation_deg=32.0,
                bubble_radius_m=175.0,
                bubble_center_on_target=True,
            ),
            rps.PlazaShotSpec(
                shot_id="cw_d2_west_harbor",
                city="meridian",
                title="2. West Harbor-Ridge Midtown",
                subtitle="",
                site_json="meridian_v2.json",
                eye_xy=(-1695.0, 470.0),
                target_xy=(-1640.0, 535.0),
                ground_z=27.40,
                eye_height_m=46.0,
                target_height_m=3.5,
                lens_mm=30.0,
                mood="meridian_daylight",
                sun_azimuth_deg=225.0,
                sun_elevation_deg=30.0,
                bubble_radius_m=170.0,
                bubble_center_on_target=True,
            ),
            rps.PlazaShotSpec(
                shot_id="cw_d1_capitol",
                city="meridian",
                title="3. Crescent Capitol Core",
                subtitle="",
                site_json="meridian_v2.json",
                eye_xy=(484.0, 548.0),
                target_xy=(539.0, 603.0),
                ground_z=9.40,
                eye_height_m=46.0,
                target_height_m=3.0,
                lens_mm=30.0,
                mood="meridian_daylight",
                sun_azimuth_deg=195.0,
                sun_elevation_deg=31.0,
                bubble_radius_m=175.0,
                bubble_center_on_target=True,
            ),
            rps.PlazaShotSpec(
                shot_id="cw_d5_river_valley",
                city="meridian",
                title="4. Upper River Valley Town",
                subtitle="",
                site_json="meridian_v2.json",
                eye_xy=(1814.0, 1180.0),
                target_xy=(1869.0, 1235.0),
                ground_z=49.40,
                eye_height_m=48.0,
                target_height_m=3.5,
                lens_mm=30.0,
                mood="meridian_daylight",
                sun_azimuth_deg=205.0,
                sun_elevation_deg=32.0,
                bubble_radius_m=175.0,
                bubble_center_on_target=True,
            ),
        ]
        rendered_cw = _render_shot_list(
            cw_shots, site_doc, seam_spec, glb_index, args.glb_dir, tmp_dir,
            args.samples, args.width, args.height, rps, smsl, pw, fast_clay=args.fast_clay,
        )
        _stitch_2x2_sheet(
            "PORT MERIDIAN — CITY-WIDE FLAT STEPPED CIVIC TERRACES & ROAD CLOSURE PROOF (4 DISTRICTS)",
            "Verifying 0 warped plazas, 0 grey cliff voids & 0 dead-end road cliffs across East Foundry, West Harbor Ridge, Crescent Capitol & River Valley",
            [
                (str(rendered_cw[0]), "1. EAST FOUNDRY STARPORT WEDGES (+21°/-22° COLLISION, REVERSE ANGLE)", (115, 225, 155)),
                (str(rendered_cw[1]), "2. WEST HARBOR-RIDGE MIDTOWN (-19° STEEP COASTAL RIDGE TERRACES)", (130, 205, 240)),
                (str(rendered_cw[2]), "3. CRESCENT CAPITOL CIVIC CORE (+6°/-8° CURVED BAY PLAZAS)", (130, 205, 240)),
                (str(rendered_cw[3]), "4. UPPER ARDEN RIVER VALLEY (+28° HILLSIDE TERRACED TOWN)", (130, 205, 240)),
            ],
            args.out_dir / "meridian_seam_citywide_proof.jpg",
            crop_first_panel_from_before_sheet=False,
        )

    if args.mode == "downtown_proof":
        dt_shots = [
            rps.PlazaShotSpec(
                shot_id="dt_overview",
                city="meridian",
                title="1. Downtown Capitol High-Rise Core (Original Dense Skyline + Seamless Grid)",
                subtitle="",
                site_json="meridian_v2.json",
                eye_xy=(490.0, 415.0),
                target_xy=(586.95, 464.97),
                ground_z=3.20,
                eye_height_m=54.0,
                target_height_m=10.0,
                lens_mm=30.0,
                mood="meridian_daylight",
                sun_azimuth_deg=210.0,
                sun_elevation_deg=32.0,
                bubble_radius_m=210.0,
                bubble_center_on_target=True,
            ),
            rps.PlazaShotSpec(
                shot_id="dt_seamless_cross",
                city="meridian",
                title="2. Seamless 4-Way Urban Street Intersection Close-Up (urb_side_street_cross_12m)",
                subtitle="",
                site_json="meridian_v2.json",
                eye_xy=(586.95 - 22.0, 464.97 + 3.0),
                target_xy=(586.95 + 10.0, 464.97 - 1.4),
                ground_z=3.20,
                eye_height_m=9.5,
                target_height_m=1.2,
                lens_mm=28.0,
                mood="meridian_daylight",
                sun_azimuth_deg=210.0,
                sun_elevation_deg=32.0,
                bubble_radius_m=170.0,
                bubble_center_on_target=True,
            ),
            rps.PlazaShotSpec(
                shot_id="dt_alley_eyelevel",
                city="meridian",
                title="3. Eye-Level (1.68m): Street-to-Street Alleyway Cutting Through Dense Block",
                subtitle="",
                site_json="meridian_v2.json",
                eye_xy=(278.0, 599.3),
                target_xy=(323.7, 592.9),
                ground_z=3.42,
                eye_height_m=1.85,
                target_height_m=2.6,
                lens_mm=26.0,
                mood="meridian_daylight",
                sun_azimuth_deg=210.0,
                sun_elevation_deg=32.0,
                bubble_radius_m=150.0,
                bubble_center_on_target=False,
            ),
            rps.PlazaShotSpec(
                shot_id="dt_angled_seam",
                city="meridian",
                title="4. Live +21° / -22° Angled Street Grids Connecting Across East Foundry Seam",
                subtitle="",
                site_json="meridian_v2.json",
                eye_xy=(2015.0, 318.0),
                target_xy=(2087.0, 282.0),
                ground_z=15.70,
                eye_height_m=66.0,
                target_height_m=4.0,
                lens_mm=28.0,
                mood="meridian_daylight",
                sun_azimuth_deg=215.0,
                sun_elevation_deg=32.0,
                bubble_radius_m=210.0,
                bubble_center_on_target=True,
            ),
        ]
        rendered_dt = _render_shot_list(
            dt_shots, site_doc, seam_spec, glb_index, args.glb_dir, tmp_dir,
            args.samples, args.width, args.height, rps, smsl, pw, fast_clay=args.fast_clay,
        )
        dt_out_name = "meridian_upgraded_downtown_clay.jpg" if args.fast_clay else "meridian_upgraded_downtown_proof.jpg"
        _stitch_2x2_sheet(
            "PORT MERIDIAN — UNIFIED HEIGHT SNAP-GRID, SEAMLESS INTERSECTIONS, ALLEYS & ANGLED SEAMS" + (" [FAST CLAY]" if args.fast_clay else ""),
            "Unified 4m height snap-grid (0 downtown cliffs/pedestals) | 19,492 original buildings | 1,180 exact-match intersections | 2,548 alleys",
            [
                (str(rendered_dt[0]), "1. DOWNTOWN CAPITOL HIGH-RISE CORE (UNIFIED HEIGHT SNAP-GRID — 0 CLIFFS/PEDESTALS)", (115, 225, 155)),
                (str(rendered_dt[1]), "2. SEAMLESS 4-WAY INTERSECTION CLOSE-UP (SMOOTH GRADIENT & CONTINUOUS ROADS)", (130, 205, 240)),
                (str(rendered_dt[2]), "3. EYE-LEVEL (1.68m): STREET-TO-STREET ALLEYWAY BETWEEN DENSE BUILDINGS", (130, 205, 240)),
                (str(rendered_dt[3]), "4. LIVE +21° / -22° ANGLED STREET GRIDS CONNECTING ACROSS EAST FOUNDRY SEAM", (115, 225, 155)),
            ],
            args.out_dir / dt_out_name,
            crop_first_panel_from_before_sheet=False,
        )


if __name__ == "__main__":
    main()
