"""Builds, exports, and renders SpaceGame's Wave 2 32-Part `micro_kit` Variant Factory (`preview_micro_kit_variants_w2.py`).

Usage (run on live NVIDIA L4 GPU workstation via Tools/cloud_gpu.py):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_micro_kit_variants_w2.py \
      --sync-out SourceAssets/generated/loc_kit/micro_kit_variants_w2

Outputs into SourceAssets/generated/loc_kit/micro_kit_variants_w2/:
  - 32 individual hyper-detailed Wave 2 variant `.glb` files (`<base_id>__<culture>.glb`)
  - `micro_kit_variants_w2_manifest.json` (exact tri counts, deltas, bounds, materials)
  - `mkvw2_1_variant_matrix_top4.jpg` (2400x1800, 96 samples: Base + 4 Cultures x Parts 1-4)
  - `mkvw2_2_variant_matrix_bot4.jpg` (2400x1800, 96 samples: Base + 4 Cultures x Parts 5-8)
  - `mkvw2_3_same_interior_4_cultures.jpg` (2200x1350, 96 samples: ULTIMATE INTERIOR MODULAR
     PROOF — ONE 100% identical navigable 16m x 12m double-height Command & Mezzanine Interior
     combining Wave 1 + Wave 2 variants across all 4 civilizations!)
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import micro_kit_variants_wave2 as mkvw2  # noqa: E402
from loc_kit import preview_micro_kit_variants as pmv  # noqa: E402

OUT_DIR = mkvw2.VARIANTS_W2_OUT_DIR

# Per-base-part camera framing presets: (azimuth_deg from -Y, elevation_deg, dist_mult)
MATRIX_CAM_PRESETS_W2: dict[str, tuple[float, float, float]] = {
    "mk_corner_bumper_4m":    (-42.0, 14.0, 1.18),
    "mk_stair_flight_4m":     (-46.0, 18.0, 1.16),
    "mk_catwalk_grate_4m":    (-28.0, 20.0, 1.16),
    "mk_hvac_louver_bay_4m":  (-24.0, 14.0, 1.18),
    "mk_int_holo_pedestal":   (-34.0, 24.0, 1.16),
    "mk_int_ergo_chair":      (-34.0, 18.0, 1.18),
    "mk_int_wall_cabinet":    (-26.0, 15.0, 1.18),
    "mk_pipe_bundle_4m":      (-25.0, 18.0, 1.15),
}

# Wave 1 parts combined with Wave 2 inside the double-height Command & Mezzanine Interior proof
INTERIOR_W1_BASE_IDS: list[str] = [
    "mk_armor_panel_4m",
    "mk_ballistic_window_4m",
    "mk_int_bulkhead_frame",
    "mk_warren_truss_4m",
    "mk_int_tactical_console",
    "mk_floodlight_bank",
]


def setup_studio_rig_w2(scene: bpy.types.Scene, center: Vector, radius: float, culture: str = "studio") -> None:
    """Crisp studio 4-point rig with strong cool rim & balanced front-fill so dark olive Military bevels pop!"""
    r = max(0.85, float(radius))
    pwr = (r / 2.2) ** 2
    boost = 1.28 if culture == "military_heavy" else (1.12 if culture == "industrial_heavy" else 1.0)
    pmv.add_area_light(
        scene, "KeyLight", center + Vector((-r * 2.1, -r * 2.3, r * 1.85)), center,
        energy=820.0 * pwr * boost, size=r * 1.65, color=(1.0, 0.96, 0.92),
    )
    pmv.add_area_light(
        scene, "FillLight", center + Vector((r * 2.3, -r * 1.7, r * 1.25)), center,
        energy=430.0 * pwr * boost, size=r * 2.2, color=(0.78, 0.90, 1.0),
    )
    # Crisp cool rim light to catch chamfered ERA bevels, gold edges, and corrugated metal ridges!
    pmv.add_area_light(
        scene, "RimLight", center + Vector((r * 0.55, r * 2.35, r * 1.95)), center,
        energy=680.0 * pwr * boost, size=r * 1.75, color=(0.86, 0.95, 1.0),
    )
    pmv.add_area_light(
        scene, "TopSoftbox", center + Vector((0.0, -r * 0.35, r * 2.75)), center,
        energy=290.0 * pwr * boost, size=r * 2.3, color=(0.94, 0.97, 1.0),
    )
    if culture == "military_heavy":
        # Subtle low front-left grazing kicker specifically revealing olive-drab armor panel reliefs & hex bolts
        pmv.add_area_light(
            scene, "MilKicker", center + Vector((-r * 1.4, -r * 2.5, r * 0.45)), center,
            energy=240.0 * pwr, size=r * 1.8, color=(0.90, 0.96, 1.0),
        )


# ---------------------------------------------------------------------------
# 1 & 2. 4x5 Wave 2 Transformation Matrices (2400x1800 EXACT!)
# ---------------------------------------------------------------------------
def render_variant_matrix_w2(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    base_ids: list[str],
    out_path: str,
    sheet_title: str,
    samples: int = 96,
) -> None:
    """Renders 4 Wave 2 base parts x 5 columns (Base + 4 Cultures) into a crisp 2400x1800 matrix."""
    W, H = 2400, 1800
    header_h = 64
    col_hdr_h = 36
    margin_x = 16
    margin_y = 12
    pad_x = 12
    pad_y = 12
    tile_w = 464   # 2*16 + 5*464 + 4*12 = 2400 EXACT
    tile_h = 410   # 64 + 36 + 12 + 4*410 + 3*12 + 12 = 1800 EXACT

    canvas = np.full((H, W, 3), (11, 14, 19), dtype=np.uint8)
    pmv.draw_rect(canvas, 0, 0, W, header_h, (17, 22, 30))
    pmv.draw_rect(canvas, 0, header_h - 3, W, header_h, (76, 198, 248))
    pmv.draw_text(canvas, sheet_title, 22, 20, scale=2, col=(240, 246, 252))

    # Column header strip
    y_ch = header_h
    pmv.draw_rect(canvas, 0, y_ch, W, y_ch + col_hdr_h, (15, 19, 26))
    for c, (col_lbl, col_rgb) in enumerate(pmv.COL_HEADERS):
        x0 = margin_x + c * (tile_w + pad_x)
        pmv.draw_rect(canvas, x0, y_ch + col_hdr_h - 3, x0 + tile_w, y_ch + col_hdr_h, col_rgb)
        pmv.draw_text(canvas, col_lbl, x0 + 10, y_ch + 10, scale=2, col=col_rgb)

    pmv.configure_cycles(scene, width=tile_w, height=tile_h, samples=samples, exposure=0.18)
    pmv.set_studio_world(scene, horizon=(0.17, 0.21, 0.28), zenith=(0.08, 0.11, 0.16), ground=(0.045, 0.055, 0.068), strength=0.92)

    total_variants_tris = 0
    for r, base_id in enumerate(base_ids):
        az_deg, el_deg, d_mult = MATRIX_CAM_PRESETS_W2.get(base_id, (-28.0, 18.0, 1.18))
        base_tris = mk._mesh_tri_count(cache[base_id])

        col_entries: list[tuple[str, str, str, str, tuple[int, int, int]]] = [
            (base_id, "studio", "BASE PART", base_id.replace("mk_", "").upper(), (186, 202, 222)),
        ]
        for cult in mkvw2.CULTURES:
            vid = mkvw2.variant_id(base_id, cult)
            spec = mkvw2.VARIANT_W2_BY_ID[vid]
            meta = mkvw2.CULTURE_META[cult]
            col_entries.append((vid, cult, meta["short"], spec["title"].upper(), meta["color"]))

        for c, (pid, cult_tag, badge_tag, title_lbl, col_rgb) in enumerate(col_entries):
            pmv.clear_scene_keep_cache(scene)
            obj = mk.stamp(cache, pid, loc=(0.0, 0.0, 0.0))
            bpy.context.view_layer.update()
            bmin, bmax = pmv.object_world_bounds([obj])
            center = (bmin + bmax) * 0.5
            ext = bmax - bmin
            radius = max(0.38, ext.length * 0.5)

            pmv.add_studio_floor(scene, z=bmin.z - 0.015, size=max(26.0, radius * 16.0), center=(center.x, center.y))
            setup_studio_rig_w2(scene, center, radius, culture=cult_tag)

            az = math.radians(az_deg)
            el = math.radians(el_deg)
            dist = radius * 2.38 * d_mult
            eye = center + Vector((
                math.sin(az) * math.cos(el) * dist,
                -math.cos(az) * math.cos(el) * dist,
                math.sin(el) * dist,
            ))
            pmv.set_camera(scene, eye, center + Vector((0.0, 0.0, -ext.z * 0.03)), lens=45.0)
            tile_rgb = pmv.render_to_u8(scene)

            x0 = margin_x + c * (tile_w + pad_x)
            y0 = header_h + col_hdr_h + margin_y + r * (tile_h + pad_y)
            pmv.draw_rect(canvas, x0 - 2, y0 - 2, x0 + tile_w + 2, y0 + tile_h + 2, (42, 52, 66))
            canvas[y0:y0 + tile_h, x0:x0 + tile_w] = tile_rgb

            # Top-left badge pill
            pw_pill = max(92, len(badge_tag) * 6 + 22)
            pmv.draw_rect(canvas, x0 + 6, y0 + 6, x0 + 6 + pw_pill, y0 + 26, (13, 17, 23))
            pmv.draw_rect(canvas, x0 + 6, y0 + 6, x0 + 12, y0 + 26, col_rgb)
            pmv.draw_text(canvas, badge_tag, x0 + 18, y0 + 12, scale=1, col=col_rgb)

            # Top-right exact tri count (+delta for variants!)
            tris = mk._mesh_tri_count(cache[pid])
            if c == 0:
                t_lbl = f"{tris:,d} TRIS"
            else:
                total_variants_tris += tris
                delta = tris - base_tris
                sign = "+" if delta >= 0 else ""
                t_lbl = f"{tris:,d} ({sign}{delta:,d})"
            bw = len(t_lbl) * 6 + 14
            pmv.draw_rect(canvas, x0 + tile_w - bw - 6, y0 + 6, x0 + tile_w - 6, y0 + 26, (13, 17, 23))
            pmv.draw_text(canvas, t_lbl, x0 + tile_w - bw + 1, y0 + 12, scale=1, col=(244, 214, 122))

            # Bottom caption bar
            pmv.draw_rect(canvas, x0, y0 + tile_h - 32, x0 + tile_w, y0 + tile_h, (13, 17, 23))
            pmv.draw_rect(canvas, x0, y0 + tile_h - 32, x0 + tile_w, y0 + tile_h - 30, col_rgb)
            pmv.draw_text(canvas, title_lbl[:34], x0 + 10, y0 + tile_h - 23, scale=2 if len(title_lbl) <= 22 else 1, col=(240, 244, 250))

            print(f"  [matrix_w2] r{r+1}c{c+1} {pid:44s} | {tris:6,d} tris", flush=True)

    stat_txt = f"WAVE 2: 4 BASE -> 16 VARIANTS | {total_variants_tris:,d} TRIS"
    pmv.draw_text(canvas, stat_txt, W - len(stat_txt) * 12 - 22, 20, scale=2, col=(120, 228, 255))

    pmv.save_rgb_jpeg(out_path, canvas, quality=94)
    print(f"[preview_micro_kit_variants_w2] Saved matrix: {out_path} ({W}x{H})", flush=True)


# ---------------------------------------------------------------------------
# 3. ULTIMATE INTERIOR MODULAR PROOF (`mkvw2_3_same_interior_4_cultures.jpg`, 2200x1350):
#    ONE IDENTICAL NAVIGABLE 16m x 12m DOUBLE-HEIGHT COMMAND & MEZZANINE INTERIOR
#    instantiated 4 times — swapping ONLY Wave 1 + Wave 2 culture variants!
# ---------------------------------------------------------------------------
def build_interior_w1_variants(
    cache: dict[str, bpy.types.Mesh],
    culture_mats: dict[str, dict[str, bpy.types.Material]],
) -> None:
    """Builds the 6 Wave 1 interior variant families into `cache` using VariantBuilderW2."""
    for base_id in INTERIOR_W1_BASE_IDS:
        for culture in mkvw2.CULTURES:
            vid = mkv.variant_id(base_id, culture)
            if vid in cache:
                continue
            spec = mkv.VARIANT_BY_ID[vid]
            vb = mkvw2.VariantBuilderW2(vid)
            spec["builder"](vb)
            cache[vid] = vb.finish(culture_mats[culture])


def stamp_identical_16x12_interior(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    culture_mats: dict[str, dict[str, bpy.types.Material]],
    culture: str,
) -> dict[str, Any]:
    """Instantiates ONE IDENTICAL navigable 16m x 12m double-height (7.2m) Command &
    Mezzanine Interior combining Wave 1 + Wave 2 variants. Every coordinate, rotation,
    and count is 100% IDENTICAL across all 4 civilizations!
    """
    mats = culture_mats[culture]
    asm = mk.MicroAssembler(cache, mat_overrides=mats)

    def v(base_id: str) -> str:
        return mkvw2.variant_id(base_id, culture)

    slab_mat_key = {
        "core_luxury": "mkv_white_ceramic",
        "military_heavy": "mkv_olive_armor",
        "frontier_salvage": "mk_concrete",
        "industrial_heavy": "mkv_ind_cast",
    }[culture]
    floor_mat_key = {
        "core_luxury": "mkv_dark_marble",
        "military_heavy": "mkv_blast_steel",
        "frontier_salvage": "mk_concrete",
        "industrial_heavy": "mk_gunmetal",
    }[culture]
    trim_mat_key = {
        "core_luxury": "mkv_brushed_gold",
        "military_heavy": "mkv_blast_steel",
        "frontier_salvage": "mkv_corrugated_rust",
        "industrial_heavy": "mk_hazard_yellow",
    }[culture]

    # =====================================================================
    # SHARED 16m x 12m DOUBLE-HEIGHT ARCHITECTURAL ENVELOPE (X=-8..+8, Y=-6..+6, Z=0..7.2)
    # =====================================================================
    # Main ground floor deck slab + subtle raised central command dais beneath holo-table!
    pmv.add_box_mesh(scene, f"_floor_{culture}", (0.0, 0.0, -0.12), (17.2, 13.2, 0.24), mats[floor_mat_key])
    pmv.add_box_mesh(scene, f"_dais_{culture}", (-0.20, 0.40, 0.03), (2.64, 2.64, 0.06), mats[trim_mat_key])
    pmv.add_box_mesh(scene, f"_dais_top_{culture}", (-0.20, 0.40, 0.055), (2.44, 2.44, 0.05), mats[floor_mat_key])
    # Exterior horizon backdrop pad outside right windows & corridor backdrop behind back portal
    pmv.add_box_mesh(scene, f"_corridor_floor_{culture}", (-2.0, 8.2, -0.12), (6.4, 4.4, 0.24), mats[floor_mat_key])
    pmv.add_box_mesh(scene, f"_corridor_back_{culture}", (-2.0, 10.2, 1.80), (6.4, 0.24, 3.60), mats["mk_interior_wall"])
    pmv.add_box_mesh(scene, f"_corridor_ceil_{culture}", (-2.0, 8.2, 3.65), (6.4, 4.4, 0.22), mats[slab_mat_key])
    # Solid mezzanine corner landing & wall infill behind catwalk decks (Z=3.44..3.60)
    pmv.add_box_mesh(scene, f"_mezz_infill_b_{culture}", (-1.6, 5.58, 3.52), (12.8, 0.96, 0.16), mats[slab_mat_key])
    pmv.add_box_mesh(scene, f"_mezz_corner_{culture}", (5.92, 4.88, 3.52), (4.20, 2.24, 0.16), mats[slab_mat_key])
    pmv.add_box_mesh(scene, f"_mezz_infill_r_{culture}", (7.58, 0.0, 3.52), (0.96, 8.0, 0.16), mats[slab_mat_key])
    # Ceiling roof deck slab (Z=7.30..7.54) closing the room cleanly overhead
    pmv.add_box_mesh(scene, f"_ceil_{culture}", (0.0, 0.0, 7.42), (17.2, 13.2, 0.24), mats[slab_mat_key])

    # Helper: window bay + knee/head surround filling full 3.6m storey height cleanly
    def _stamp_window_bay(loc, rot_z_deg: float = 0.0):
        x, y, z = loc
        asm.stamp(v("mk_ballistic_window_4m"), loc=(x, y, z + 0.54), rot_deg=(0.0, 0.0, rot_z_deg))
        if abs(rot_z_deg) < 1.0:
            pmv.add_box_mesh(scene, f"_wk_{x}_{z}", (x, y + 0.04, z + 0.27), (4.00, 0.44, 0.54), mats[slab_mat_key])
            pmv.add_box_mesh(scene, f"_wh_{x}_{z}", (x, y + 0.04, z + 3.37), (4.00, 0.44, 0.46), mats[slab_mat_key])
        else:
            pmv.add_box_mesh(scene, f"_wk_{x}_{y}_{z}", (x + 0.04, y, z + 0.27), (0.44, 4.00, 0.54), mats[slab_mat_key])
            pmv.add_box_mesh(scene, f"_wh_{x}_{y}_{z}", (x + 0.04, y, z + 3.37), (0.44, 4.00, 0.46), mats[slab_mat_key])

    # Helper: HVAC bay (height 2.4m) + knee/head surround filling full 3.6m storey height cleanly
    def _stamp_hvac_bay(loc, rot_z_deg: float = 0.0):
        x, y, z = loc
        asm.stamp(v("mk_hvac_louver_bay_4m"), loc=(x, y, z + 0.60), rot_deg=(0.0, 0.0, rot_z_deg))
        if abs(rot_z_deg) < 1.0:
            pmv.add_box_mesh(scene, f"_hk_{x}_{z}", (x, y + 0.04, z + 0.30), (4.00, 0.46, 0.60), mats[slab_mat_key])
            pmv.add_box_mesh(scene, f"_hh_{x}_{z}", (x, y + 0.04, z + 3.30), (4.00, 0.46, 0.60), mats[slab_mat_key])
        else:
            pmv.add_box_mesh(scene, f"_hk_{x}_{y}_{z}", (x + 0.04, y, z + 0.30), (0.46, 4.00, 0.60), mats[slab_mat_key])
            pmv.add_box_mesh(scene, f"_hh_{x}_{y}_{z}", (x + 0.04, y, z + 3.30), (0.46, 4.00, 0.60), mats[slab_mat_key])

    # 1. BACK WALL (Y = +6.00m, X = -6, -2, +2, +6)
    # Ground floor (Z = 0.0)
    asm.stamp(v("mk_armor_panel_4m"),     loc=(-6.0, 6.00, 0.0))
    asm.stamp(v("mk_int_bulkhead_frame"), loc=(-2.0, 6.00, 0.0))
    asm.stamp(v("mk_armor_panel_4m"),     loc=(+2.0, 6.00, 0.0))
    asm.stamp(v("mk_armor_panel_4m"),     loc=(+6.0, 6.00, 0.0))
    # Upper mezzanine wall (Z = 3.60)
    _stamp_window_bay((-6.0, 6.00, 3.60), rot_z_deg=0.0)
    _stamp_hvac_bay((-2.0, 5.94, 3.60),   rot_z_deg=0.0)
    _stamp_window_bay((+2.0, 6.00, 3.60), rot_z_deg=0.0)
    asm.stamp(v("mk_armor_panel_4m"),     loc=(+6.0, 6.00, 3.60))

    # 2. RIGHT SIDE WALL (X = +8.00m, Y = +4, 0, -4, facing -X into interior)
    # Ground floor (Z = 0.0)
    asm.stamp(v("mk_armor_panel_4m"),     loc=(8.00, +4.0, 0.0), rot_deg=(0.0, 0.0, -90.0))
    _stamp_window_bay((8.00,  0.0, 0.0),  rot_z_deg=-90.0)
    _stamp_hvac_bay((7.94,  -4.0, 0.0),   rot_z_deg=-90.0)
    # Upper mezzanine wall (Z = 3.60)
    asm.stamp(v("mk_armor_panel_4m"),     loc=(8.00, +4.0, 3.60), rot_deg=(0.0, 0.0, -90.0))
    _stamp_window_bay((8.00,  0.0, 3.60), rot_z_deg=-90.0)
    asm.stamp(v("mk_armor_panel_4m"),     loc=(8.00, -4.0, 3.60), rot_deg=(0.0, 0.0, -90.0))

    # 3. STRUCTURAL CORNER PILLARS (W2 `mk_corner_bumper_4m` stacked 2 storeys = 7.6m, showcase -45° faces INTO room!)
    for z_col in (0.0, 3.60):
        asm.stamp(v("mk_corner_bumper_4m"), loc=(+7.55, +5.55, z_col), rot_deg=(0.0, 0.0, 0.0))
        asm.stamp(v("mk_corner_bumper_4m"), loc=(-7.55, +5.55, z_col), rot_deg=(0.0, 0.0, 90.0))
        asm.stamp(v("mk_corner_bumper_4m"), loc=(+7.55, -5.55, z_col), rot_deg=(0.0, 0.0, -90.0))

    # 4. MEZZANINE CATWALK GALLERY (W2 `mk_catwalk_grate_4m` at Z = 3.60m!)
    asm.stamp(v("mk_catwalk_grate_4m"), loc=(-6.0, 4.45, 3.60))
    asm.stamp(v("mk_catwalk_grate_4m"), loc=(-2.0, 4.45, 3.60))
    asm.stamp(v("mk_catwalk_grate_4m"), loc=(+2.0, 4.45, 3.60))
    asm.stamp(v("mk_catwalk_grate_4m"), loc=(+6.45, +1.80, 3.60), rot_deg=(0.0, 0.0, -90.0))
    asm.stamp(v("mk_catwalk_grate_4m"), loc=(+6.45, -2.20, 3.60), rot_deg=(0.0, 0.0, -90.0))

    # 5. GRAND NAVIGABLE STAIRCASE (W2 `mk_stair_flight_4m` climbing Z=0 -> Z=3.60 flush to mezzanine landing!)
    asm.stamp(v("mk_stair_flight_4m"), loc=(+4.75, +0.19, 0.0), rot_deg=(0.0, 0.0, 0.0))

    # 6. WALL-MOUNTED PIPE BUNDLES (W2 `mk_pipe_bundle_4m` on upper right wall & back-right wall!)
    asm.stamp(v("mk_pipe_bundle_4m"), loc=(+7.45, -4.00, 5.45), rot_deg=(0.0, 0.0, -90.0))
    asm.stamp(v("mk_pipe_bundle_4m"), loc=(+5.60, +5.48, 5.45), rot_deg=(0.0, 0.0, 0.0))

    # 7. SUPPLY LOCKERS & CARGO CASE STACKS (W2 `mk_int_wall_cabinet` seated along back & mezzanine walls!)
    asm.stamp(v("mk_int_wall_cabinet"), loc=(-5.30, +5.42, 0.0),  rot_deg=(0.0, 0.0, 0.0))
    asm.stamp(v("mk_int_wall_cabinet"), loc=(+1.90, +5.42, 0.0),  rot_deg=(0.0, 0.0, 0.0))
    asm.stamp(v("mk_int_wall_cabinet"), loc=(+5.90, +5.40, 3.60), rot_deg=(0.0, 0.0, 0.0))

    # 8. HERO COMMAND FLOOR: CENTRAL HOLO-PEDESTAL + TACTICAL CONSOLES + OPERATOR CHAIRS!
    # Central Holographic Command Pedestal (W2) elevated cleanly on the central dais (Z = 0.08)!
    asm.stamp(v("mk_int_holo_pedestal"), loc=(-0.20, +0.40, 0.08), rot_deg=(0.0, 0.0, 18.0))
    # Flanking Wave 1 Tactical Consoles angled semi-circularly around the holo-table
    asm.stamp(v("mk_int_tactical_console"), loc=(-3.65, +1.55, 0.0), rot_deg=(0.0, 0.0, -34.0))
    asm.stamp(v("mk_int_tactical_console"), loc=(+2.10, -2.55, 0.0), rot_deg=(0.0, 0.0, +38.0))
    # 3 Wave 2 Ergonomic Operator Chairs seated naturally around consoles & holo-pedestal!
    asm.stamp(v("mk_int_ergo_chair"), loc=(-2.85, +0.42, 0.0), rot_deg=(0.0, 0.0, +138.0))
    asm.stamp(v("mk_int_ergo_chair"), loc=(-1.75, -1.18, 0.0), rot_deg=(0.0, 0.0, +162.0))
    asm.stamp(v("mk_int_ergo_chair"), loc=(+1.25, -3.28, 0.0), rot_deg=(0.0, 0.0, -124.0))
    # Mezzanine overview chair on the upper corner gallery!
    asm.stamp(v("mk_int_ergo_chair"), loc=(+6.35, +0.20, 3.60), rot_deg=(0.0, 0.0, +82.0))

    # 9. OVERHEAD DOUBLE-HEIGHT ROOF WARREN TRUSSES (W1) & MEZZANINE FLOODLIGHTS (W1)
    asm.line(v("mk_warren_truss_4m"), (-6.0, +1.80, 6.76), (+6.0, +1.80, 6.76), count=4)
    asm.line(v("mk_warren_truss_4m"), (-6.0, -2.20, 6.76), (+6.0, -2.20, 6.76), count=4)
    asm.stamp(v("mk_floodlight_bank"), loc=(-6.55, +4.45, 3.60), rot_deg=(0.0, 0.0, -35.0))
    asm.stamp(v("mk_floodlight_bank"), loc=(+6.45, -3.65, 3.60), rot_deg=(0.0, 0.0, -125.0))

    # =====================================================================
    # RICH INTERIOR LIGHTING PER CIVILIZATION (crisp bounce + sunlit windows + portal depth!)
    # =====================================================================
    env_cfgs: dict[str, dict[str, Any]] = {
        "core_luxury": {
            "horizon": (0.34, 0.44, 0.56), "zenith": (0.14, 0.24, 0.38), "ground": (0.10, 0.12, 0.16),
            "strength": 1.05, "key_col": (0.96, 0.98, 1.00), "key_e": 1400.0,
            "fill_col": (0.76, 0.94, 1.00), "fill_e": 760.0, "sun_col": (1.00, 0.98, 0.95), "sun_e": 3.4,
            "portal_col": (0.78, 0.96, 1.00),
        },
        "military_heavy": {
            "horizon": (0.22, 0.28, 0.30), "zenith": (0.10, 0.14, 0.18), "ground": (0.06, 0.08, 0.07),
            "strength": 1.00, "key_col": (0.98, 0.96, 0.92), "key_e": 1750.0,
            "fill_col": (0.80, 0.90, 1.00), "fill_e": 960.0, "sun_col": (1.00, 0.95, 0.88), "sun_e": 3.8,
            "portal_col": (1.00, 0.62, 0.48),
        },
        "frontier_salvage": {
            "horizon": (0.40, 0.26, 0.15), "zenith": (0.15, 0.12, 0.14), "ground": (0.10, 0.07, 0.05),
            "strength": 1.00, "key_col": (1.00, 0.84, 0.62), "key_e": 1520.0,
            "fill_col": (0.76, 0.86, 0.96), "fill_e": 740.0, "sun_col": (1.00, 0.82, 0.58), "sun_e": 3.6,
            "portal_col": (1.00, 0.72, 0.36),
        },
        "industrial_heavy": {
            "horizon": (0.24, 0.21, 0.20), "zenith": (0.09, 0.10, 0.13), "ground": (0.06, 0.05, 0.05),
            "strength": 0.96, "key_col": (1.00, 0.90, 0.76), "key_e": 1620.0,
            "fill_col": (0.76, 0.88, 1.00), "fill_e": 860.0, "sun_col": (1.00, 0.88, 0.72), "sun_e": 3.4,
            "portal_col": (1.00, 0.68, 0.30),
        },
    }
    ec = env_cfgs[culture]
    pmv.set_studio_world(scene, horizon=ec["horizon"], zenith=ec["zenith"], ground=ec["ground"], strength=ec["strength"])
    # Ceiling main architectural softboxes illuminating central holo-pedestal, consoles, stairs & mezzanine!
    pmv.add_area_light(scene, f"CeilMain_{culture}", (-0.5, 0.5, 6.25), (0.5, 1.5, 0.6),
                       energy=ec["key_e"], size=4.6, color=ec["key_col"])
    pmv.add_area_light(scene, f"CeilStair_{culture}", (4.2, 2.2, 6.20), (5.2, 2.4, 1.8),
                       energy=ec["key_e"] * 0.78, size=3.4, color=ec["key_col"])
    # Cool camera-side architectural bounce fill so shadows stay rich & readable (especially on Military olive armor!)
    pmv.add_area_light(scene, f"CamFill_{culture}", (-5.4, -4.4, 3.8), (1.8, 2.2, 1.8),
                       energy=ec["fill_e"], size=4.2, color=ec["fill_col"])
    # Sun raking through the right-side ballistic windows onto the central command deck!
    pmv.add_sun_light(scene, f"WinSun_{culture}", (52, -18, 62), energy=ec["sun_e"], color=ec["sun_col"])
    # Inviting corridor glow behind the open back bulkhead portal!
    pmv.add_area_light(scene, f"PortalGlow_{culture}", (-2.0, 8.2, 2.9), (-2.0, 5.2, 1.0),
                       energy=620.0, size=2.4, color=ec["portal_col"])

    # 100% IDENTICAL WIDE ARCHITECTURAL INTERIOR CAMERA ACROSS ALL 4 CIVILIZATIONS!
    pmv.set_camera(scene, (-6.75, -5.45, 3.10), (1.35, 2.05, 2.22), lens=21.0)
    return asm.stats()


def render_same_interior_4_cultures(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    culture_mats: dict[str, dict[str, bpy.types.Material]],
    out_path: str,
    samples: int = 96,
) -> dict[str, Any]:
    """2200x1350 EXACT 2x2 ULTIMATE INTERIOR MODULAR PROOF: 1 identical 16m x 12m interior -> 4 civilizations!"""
    W, H = 2200, 1350
    header_h = 68
    margin_x = 15
    margin_y = 14
    pad = 14
    pw = 1078   # 2*15 + 14 + 2*1078 = 2200 EXACT
    ph = 620    # 68 + 14 + 620 + 14 + 620 + 14 = 1350 EXACT

    canvas = np.full((H, W, 3), (11, 14, 19), dtype=np.uint8)
    pmv.draw_rect(canvas, 0, 0, W, header_h, (17, 22, 30))
    pmv.draw_rect(canvas, 0, header_h - 3, W, header_h, (86, 228, 178))
    pmv.draw_text(
        canvas,
        "ULTIMATE INTERIOR PROOF: 1 IDENTICAL 16MX12M COMMAND HALL -> 4 CIVILIZATIONS (WAVE 1 + WAVE 2 VARIANTS)",
        18, 22, scale=2, col=(240, 246, 252),
    )

    pmv.configure_cycles(scene, width=pw, height=ph, samples=samples, exposure=0.22)
    all_stats: dict[str, Any] = {}

    for idx, culture in enumerate(mkvw2.CULTURES):
        pmv.clear_scene_keep_cache(scene)
        st = stamp_identical_16x12_interior(scene, cache, culture_mats, culture)
        all_stats[culture] = st
        img = pmv.render_to_u8(scene)

        meta = mkvw2.CULTURE_META[culture]
        col_rgb = meta["color"]
        r, c = idx // 2, idx % 2
        x0 = margin_x + c * (pw + pad)
        y0 = header_h + margin_y + r * (ph + pad)
        pmv.draw_rect(canvas, x0 - 2, y0 - 2, x0 + pw + 2, y0 + ph + 2, col_rgb)
        canvas[y0:y0 + ph, x0:x0 + pw] = img

        # Crisp bottom civilization caption bar with instance & tri stats
        pmv.draw_rect(canvas, x0, y0 + ph - 40, x0 + pw, y0 + ph, (13, 17, 23))
        pmv.draw_rect(canvas, x0, y0 + ph - 40, x0 + pw, y0 + ph - 37, col_rgb)
        pmv.draw_text(canvas, f"{idx+1}. {meta['label']}", x0 + 14, y0 + ph - 27, scale=2, col=col_rgb)
        badge = f"SAME 16MX12M INTERIOR | {st['instances']} PARTS | {st['total_tris']:,d} TRIS"
        pmv.draw_text(canvas, badge, x0 + pw - len(badge) * 12 - 14, y0 + ph - 27, scale=2, col=(236, 242, 248))
        print(f"  [interior 4-cultures {idx+1}/4] {culture:18s} -> {st}", flush=True)

    pmv.save_rgb_jpeg(out_path, canvas, quality=94)
    print(f"[preview_micro_kit_variants_w2] Saved 4-culture interior proof: {out_path} ({W}x{H})", flush=True)
    return all_stats


# ---------------------------------------------------------------------------
# CLI Entry Point
# ---------------------------------------------------------------------------
def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build, export, and render SpaceGame micro_kit Variant Factory Wave 2.")
    parser.add_argument("--samples", type=int, default=96, help="Cycles OptiX samples for all renders (default: 96).")
    parser.add_argument("--skip-export", action="store_true", help="Skip exporting the 32 GLB files.")
    parser.add_argument("--only", choices=["all", "top4", "bot4", "interior"], default="all")
    args = parser.parse_args(argv)

    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    print("[preview_micro_kit_variants_w2] Building 8 NEW Wave 2 base parts + 32 culture-modified/kitbashed variants...", flush=True)
    export_dir = None if args.skip_export else OUT_DIR
    cache, culture_mats, manifest = mkvw2.build_variant_w2_kit_cache(
        export_dir=export_dir,
        include_bases=True,
        verbose=True,
    )
    print(
        f"[preview_micro_kit_variants_w2] Built {manifest['variant_count']} Wave 2 variants "
        f"({manifest['total_variant_tris']:,d} unique variant tris, avg {manifest['avg_tris_per_variant']:,.0f}/part) "
        f"in {time.time() - t0:.1f}s",
        flush=True,
    )

    if args.only in ("all", "top4"):
        render_variant_matrix_w2(
            scene, cache, mkvw2.BASE_PART_IDS_W2[:4],
            os.path.join(OUT_DIR, "mkvw2_1_variant_matrix_top4.jpg"),
            "MICRO_KIT VARIANTS WAVE 2 (1-4): PILLAR, STAIR, CATWALK & HVAC MATRIX",
            samples=args.samples,
        )

    if args.only in ("all", "bot4"):
        render_variant_matrix_w2(
            scene, cache, mkvw2.BASE_PART_IDS_W2[4:],
            os.path.join(OUT_DIR, "mkvw2_2_variant_matrix_bot4.jpg"),
            "MICRO_KIT VARIANTS WAVE 2 (5-8): HOLO-TABLE, CHAIR, LOCKER+CARGO & PIPES",
            samples=args.samples,
        )

    interior_stats: dict[str, Any] = {}
    if args.only in ("all", "interior"):
        print("[preview_micro_kit_variants_w2] Building Wave 1 interior variants for combined 16m x 12m proof...", flush=True)
        build_interior_w1_variants(cache, culture_mats)
        interior_stats = render_same_interior_4_cultures(
            scene, cache, culture_mats,
            os.path.join(OUT_DIR, "mkvw2_3_same_interior_4_cultures.jpg"),
            samples=args.samples,
        )

    summary = {
        "wave": 2,
        "base_part_count": manifest["base_part_count"],
        "variant_count": manifest["variant_count"],
        "total_variant_tris": manifest["total_variant_tris"],
        "avg_tris_per_variant": manifest["avg_tris_per_variant"],
        "interior_4_cultures_stats": interior_stats,
        "elapsed_sec": round(time.time() - t0, 1),
    }
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "micro_kit_variants_w2_render_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(f"[preview_micro_kit_variants_w2] ALL DONE in {summary['elapsed_sec']}s!", flush=True)


if __name__ == "__main__":
    main()
