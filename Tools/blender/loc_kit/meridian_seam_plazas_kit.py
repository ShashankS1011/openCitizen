#!/usr/bin/env python3
"""Port Meridian Flat Stepped Civic Terraces, Stairs, Ramps & Road-Closure Kit (`meridian_seam_plazas_kit.py` v3).

Consumes `Content/Data/World/meridian_seam_geometry.json` (v3 flat-terrace spec) and exports
district-batched, 100% opaque Nanite-ready `.glb` chunks + paired `_c.glb` walkable collision
hulls into:
    `SourceAssets/generated/loc_kit/meridian_seam_plazas_kit/`

Architectural Craft Guarantees (v3):
  - 100% Horizontally Flat Civic Terrace Plateaus (`normal.z == 1.000` on every plaza deck face!)
    with architectural warm-slate granite paving, contrasting pale travertine coping borders,
    and clean rotated dark expansion-joint masonry accent lines.
  - Crisp Vertical Board-Formed Concrete Retaining Walls separating elevation tiers, topped with
    overhanging honed pale limestone coping caps (`+0.12 m`) and `1.08 m` brushed-titanium
    architectural safety balustrades (automatically opening clean gateways at every stair & ramp!).
  - Real Procedural 3D Civic Staircases (`0.17 m` risers x `0.32 m` treads, intermediate flat
    landings on rises `> 2.2 m`, limestone cheek-walls, titanium handrails, warm step-nosing LEDs)
    AND dedicated `<= 1:10` Accessible Ramps with flat top/bottom landings & raised curbs.
  - Lush Raised Chamfered Limestone Seat-Wall Pocket-Park Planter Beds with manicured temperate
    turf, dark garden loam edging, and sculpted Mediterranean olive/cypress planter greenery.
  - Smooth Cubic-Hermite Conforming Road Connectors, Flush Building Forecourts & Waterfront/Perimeter
    Overlook Turnaround Balustrade Courts.
  - Zero `dark_metal`, zero glass, zero stray `COLOR_0` vertex colors, 100% box-projected UVs!

ALWAYS run on AWS GPU/CPU Workstation (NEVER local Mac Blender!):
    /opt/blender/blender --background --python Tools/blender/loc_kit/meridian_seam_plazas_kit.py
    /opt/blender/blender --background --python Tools/blender/loc_kit/meridian_seam_plazas_kit.py -- --chunks meridian_seam_chunk_17
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

try:
    import bmesh
    import bpy
    from mathutils import Euler, Matrix, Vector

    from loc_kit import pbr_materials as pbr
    from loc_kit.geom import PROJECT, export_glb

    _HAS_BLENDER = True
except ImportError:
    bmesh = None  # type: ignore[assignment]
    bpy = None  # type: ignore[assignment]
    Euler = Matrix = Vector = None  # type: ignore[assignment]
    pbr = None  # type: ignore[assignment]
    PROJECT = os.path.abspath(os.path.join(_THIS_DIR, "..", "..", ".."))
    export_glb = None  # type: ignore[assignment]
    _HAS_BLENDER = False

SEAM_KIT_OUT_DIR = os.path.join(
    PROJECT, "SourceAssets", "generated", "loc_kit", "meridian_seam_plazas_kit"
)
SEAM_KIT_UE_FOLDER = "/Game/Art/Modular/meridian_seam_plazas_kit"
DEFAULT_SPEC_PATH = os.path.join(
    PROJECT, "Content", "Data", "World", "meridian_seam_geometry.json"
)

# ===========================================================================
# 1. Canonical 100% Opaque PBR Material Slots (Zero Glass / Zero dark_metal)
# ===========================================================================
SEAM_SLOTS: list[str] = [
    "mer_plaza_granite",       # 0: Honed warm-slate architectural granite plaza pavers
    "mer_plaza_travertine",    # 1: Lighter warm honed travertine borders & stair treads
    "mer_limestone_coping",    # 2: Crisp pale civic limestone retaining coping, curbs & balustrades
    "mer_basalt_road",         # 3: Dark honed basalt carriageway matching urb_side_street_24m
    "mer_industrial_deck",     # 4: Cast brutalist concrete foundry/industrial courtyard deck
    "mer_park_turf",           # 5: Natural temperate coastal meadow grass / moss park bed
    "mer_park_soil",           # 6: Dark damp garden mulch / soil planter edging
    "mer_concrete_retaining",  # 7: Weathered board-formed concrete retaining walls & abutments
    "mer_maritime_timber",     # 8: Weathered coastal cedar boardwalk planks
    "mer_seam_dark",           # 9: Deep matte shadow expansion-joint masonry grooves
    "mer_titanium_rail",       # 10: Brushed architectural slate-titanium handrails & stanchions
    "mer_grate_steel",         # 11: Slotted steel cable-trench drainage grating
    "mer_emi_warm",            # 12: Warm 3000K architectural step-nosing & bollard light strips
    "mer_emi_cyan",            # 13: Subtle Arden Concord slate-cyan plaza edge accent
]
SEAM_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(SEAM_SLOTS)}

MAT_ID_TO_SLOT: dict[int, str] = {
    0: "mer_plaza_granite",
    1: "mer_plaza_travertine",
    2: "mer_limestone_coping",
    3: "mer_basalt_road",
    4: "mer_industrial_deck",
    5: "mer_park_turf",
    6: "mer_park_soil",
    7: "mer_concrete_retaining",
    8: "mer_maritime_timber",
    9: "mer_seam_dark",
}

STYLE_ROAD_MAT: dict[str, tuple[str, str]] = {
    "civic_granite": ("mer_basalt_road", "mer_limestone_coping"),
    "civic_stone": ("mer_plaza_granite", "mer_limestone_coping"),
    "service_basalt": ("mer_basalt_road", "mer_concrete_retaining"),
    "industrial_deck": ("mer_industrial_deck", "mer_concrete_retaining"),
    "maritime_timber": ("mer_maritime_timber", "mer_concrete_retaining"),
    "gravel_track": ("mer_park_soil", "mer_concrete_retaining"),
    "grand_boulevard": ("mer_plaza_granite", "mer_limestone_coping"),
}


def build_seam_materials(twilight: bool = False) -> dict[str, Any]:
    """Builds 100% opaque Nanite-ready PBR materials matching Port Meridian's civic stone palette."""
    if not _HAS_BLENDER:
        raise RuntimeError("build_seam_materials() requires Blender (bpy).")
    em_mult = 1.6 if twilight else 1.0
    mats: dict[str, Any] = {
        "mer_plaza_granite": pbr.get_layered_material(
            "mer_plaza_granite", "sandstone_block",
            tint=(0.56, 0.56, 0.54), climate="temperate", climate_amount=0.20,
            wealth=0.82, wear=0.28, uv_scale=0.36, triplanar=True,
            rough_bias=0.06, metallic_override=0.0, bump_strength=0.68,
        ),
        "mer_plaza_travertine": pbr.get_layered_material(
            "mer_plaza_travertine", "sandstone_block",
            tint=(0.76, 0.73, 0.67), climate="temperate", climate_amount=0.14,
            wealth=0.88, wear=0.20, uv_scale=0.40, triplanar=True,
            rough_bias=0.04, metallic_override=0.0, bump_strength=0.56,
        ),
        "mer_limestone_coping": pbr.get_layered_material(
            "mer_limestone_coping", "sandstone_block",
            tint=(0.80, 0.77, 0.71), climate="temperate", climate_amount=0.16,
            wealth=0.86, wear=0.24, uv_scale=0.46, triplanar=True,
            rough_bias=0.06, metallic_override=0.0, bump_strength=0.60,
        ),
        "mer_basalt_road": pbr.get_layered_material(
            "mer_basalt_road", "asphalt_pad",
            tint=(0.29, 0.30, 0.32), climate="temperate", climate_amount=0.22,
            wealth=0.72, wear=0.34, uv_scale=0.32, triplanar=True,
            rough_bias=0.04, metallic_override=0.0, bump_strength=0.76,
        ),
        "mer_industrial_deck": pbr.get_layered_material(
            "mer_industrial_deck", "concrete_brutalist",
            tint=(0.48, 0.49, 0.48), climate="temperate", climate_amount=0.26,
            wealth=0.60, wear=0.42, uv_scale=0.32, triplanar=True,
            rough_bias=0.08, metallic_override=0.0, bump_strength=0.80,
        ),
        "mer_park_turf": pbr.get_layered_material(
            "mer_park_turf", "desert_dirt",
            tint=(0.24, 0.36, 0.19), climate="temperate", climate_amount=0.50,
            wealth=0.80, wear=0.38, uv_scale=0.28, triplanar=True,
            rough_bias=0.22, metallic_override=0.0, bump_strength=0.88,
        ),
        "mer_park_soil": pbr.get_layered_material(
            "mer_park_soil", "desert_dirt",
            tint=(0.21, 0.16, 0.11), climate="temperate", climate_amount=0.34,
            wealth=0.65, wear=0.50, uv_scale=0.42, triplanar=True,
            rough_bias=0.22, metallic_override=0.0, bump_strength=0.92,
        ),
        "mer_concrete_retaining": pbr.get_layered_material(
            "mer_concrete_retaining", "concrete_brutalist",
            tint=(0.35, 0.36, 0.35), climate="temperate", climate_amount=0.34,
            wealth=0.62, wear=0.48, uv_scale=0.24, triplanar=True,
            rough_bias=0.10, metallic_override=0.0, bump_strength=0.86,
        ),
        "mer_maritime_timber": pbr.get_layered_material(
            "mer_maritime_timber", "weathered_wood",
            tint=(0.52, 0.43, 0.33), climate="temperate", climate_amount=0.28,
            wealth=0.68, wear=0.42, uv_scale=0.52, triplanar=True,
            rough_bias=0.10, metallic_override=0.0, bump_strength=0.78,
        ),
        "mer_titanium_rail": pbr.get_layered_material(
            "mer_titanium_rail", "brushed_titanium",
            tint=(0.56, 0.59, 0.62), climate="temperate", climate_amount=0.14,
            wealth=0.86, wear=0.22, uv_scale=0.72, triplanar=True,
            rough_bias=-0.06, metallic_override=0.86, bump_strength=0.34,
        ),
        "mer_grate_steel": pbr.get_layered_material(
            "mer_grate_steel", "rusty_grate",
            tint=(0.38, 0.39, 0.40), climate="temperate", climate_amount=0.22,
            wealth=0.65, wear=0.42, uv_scale=0.95, triplanar=True,
            rough_bias=-0.02, metallic_override=0.78, bump_strength=0.72,
        ),
        "mer_emi_warm": pbr.get_emissive_material(
            "mer_emi_warm", (1.00, 0.86, 0.58), strength=5.6 * em_mult
        ),
        "mer_emi_cyan": pbr.get_emissive_material(
            "mer_emi_cyan", (0.48, 0.86, 0.96), strength=4.6 * em_mult
        ),
    }

    seam_dark = bpy.data.materials.get("mer_seam_dark")
    if seam_dark is None:
        seam_dark = bpy.data.materials.new("mer_seam_dark")
        seam_dark.use_nodes = True
        bsdf = seam_dark.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (0.055, 0.055, 0.058, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.90
    mats["mer_seam_dark"] = seam_dark
    return mats


# ===========================================================================
# 2. BMesh Geometry Helpers
# ===========================================================================
def _add_face_safe(bm: Any, verts: list[Any], mat_idx: int) -> Any | None:
    if len(verts) < 3:
        return None
    clean = []
    for v in verts:
        if not clean or clean[-1] != v:
            clean.append(v)
    if len(clean) >= 2 and clean[0] == clean[-1]:
        clean.pop()
    if len(clean) < 3:
        return None
    try:
        f = bm.faces.new(clean)
        f.material_index = mat_idx
        return f
    except ValueError:
        return None


def _add_box_aligned(
    bm: Any,
    origin: tuple[float, float, float],
    fwd: tuple[float, float],
    length: float,
    width: float,
    height: float,
    mat_idx: int,
    *,
    col_bm: Any | None = None,
) -> None:
    fx, fy = fwd
    mag = math.hypot(fx, fy)
    if mag < 1e-6:
        fx, fy = 1.0, 0.0
    else:
        fx, fy = fx / mag, fy / mag
    rx, ry = -fy, fx
    hl, hw, hh = 0.5 * length, 0.5 * width, 0.5 * height
    ox, oy, oz = origin

    def _emit(target_bm: Any) -> None:
        pts = []
        for sz in (-hh, hh):
            for sx, sy in ((-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw)):
                pts.append(target_bm.verts.new((ox + fx * sx + rx * sy, oy + fy * sx + ry * sy, oz + sz)))
        for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            _add_face_safe(target_bm, [pts[i] for i in q], mat_idx)

    _emit(bm)
    if col_bm is not None:
        _emit(col_bm)


def _add_prism_quad(
    bm: Any,
    top_pts: list[tuple[float, float, float]],
    bot_pts: list[tuple[float, float, float]],
    top_mat: int,
    side_mat: int,
    *,
    col_bm: Any | None = None,
) -> None:
    if len(top_pts) != 4 or len(bot_pts) != 4:
        return
    tv = [bm.verts.new(p) for p in top_pts]
    bv = [bm.verts.new(p) for p in bot_pts]
    _add_face_safe(bm, tv, top_mat)
    for i in range(4):
        j = (i + 1) % 4
        _add_face_safe(bm, [bv[i], bv[j], tv[j], tv[i]], side_mat)
    if col_bm is not None:
        ctv = [col_bm.verts.new(p) for p in top_pts]
        _add_face_safe(col_bm, ctv, 0)


def _add_planter_shrub(
    bm: Any,
    cx: float,
    cy: float,
    base_z: float,
    radius: float,
    height: float,
    trunk_mat: int,
    foliage_mat: int,
) -> None:
    """Adds a crisp architectural Mediterranean cypress/olive planter accent shrub (100% opaque)."""
    # Short cedar trunk + 3 tiered faceted architectural canopy crowns
    _add_box_aligned(bm, (cx, cy, base_z + height * 0.20), (1.0, 0.0), radius * 0.24, radius * 0.24, height * 0.42, trunk_mat)
    for tier_i, (zf, rf, hf) in enumerate(((0.46, 1.00, 0.34), (0.68, 0.78, 0.30), (0.86, 0.48, 0.24))):
        z_bot = base_z + height * (zf - 0.5 * hf)
        z_top = base_z + height * (zf + 0.5 * hf)
        r_b = radius * rf
        r_t = radius * rf * 0.62
        segs = 6
        rot0 = tier_i * 0.52
        vb = [bm.verts.new((cx + r_b * math.cos(rot0 + 2 * math.pi * k / segs), cy + r_b * math.sin(rot0 + 2 * math.pi * k / segs), z_bot)) for k in range(segs)]
        vt = [bm.verts.new((cx + r_t * math.cos(rot0 + 2 * math.pi * k / segs), cy + r_t * math.sin(rot0 + 2 * math.pi * k / segs), z_top)) for k in range(segs)]
        _add_face_safe(bm, vt, foliage_mat)
        _add_face_safe(bm, list(reversed(vb)), foliage_mat)
        for k in range(segs):
            kn = (k + 1) % segs
            _add_face_safe(bm, [vb[k], vb[kn], vt[kn], vt[k]], foliage_mat)


def _apply_box_uvs(bm: Any, scale: float = 0.25) -> None:
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        if az >= ax and az >= ay:
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (co.x * scale, co.y * scale)
        elif ax >= ay:
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (co.y * scale, co.z * scale)
        else:
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (co.x * scale, co.z * scale)


def _clip_line_to_tri_2d(
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    axis_val: float,
    coord_fn: Any,
) -> tuple[tuple[float, float], tuple[float, float]] | None:
    """Intersects the line `coord_fn(x, y) == axis_val` with triangle (p0, p1, p2) in 2D."""
    pts = (p0, p1, p2)
    vals = (coord_fn(p0[0], p0[1]) - axis_val, coord_fn(p1[0], p1[1]) - axis_val, coord_fn(p2[0], p2[1]) - axis_val)
    hits: list[tuple[float, float]] = []
    for i in range(3):
        j = (i + 1) % 3
        va, vb = vals[i], vals[j]
        if (va < 0.0 and vb > 0.0) or (va > 0.0 and vb < 0.0):
            t = -va / (vb - va)
            hits.append((pts[i][0] + t * (pts[j][0] - pts[i][0]), pts[i][1] + t * (pts[j][1] - pts[i][1])))
        elif abs(va) <= 1e-7:
            hits.append(pts[i])
    if len(hits) < 2:
        return None
    # Deduplicate near-identical hits
    uniq = [hits[0]]
    for h in hits[1:]:
        if math.hypot(h[0] - uniq[0][0], h[1] - uniq[0][1]) > 0.12:
            uniq.append(h)
            break
    if len(uniq) < 2:
        return None
    return uniq[0], uniq[1]


def _emit_flat_terrace_masonry_grid(
    bm: Any,
    raw_verts: list[list[float]],
    raw_faces: list[list[int]],
    district_yaw_deg: float,
    seam_idx: int,
    *,
    pitch_m: float = 4.0,
    joint_w: float = 0.075,
) -> None:
    """Overlays crisp rotated architectural stone paving tile-grid expansion joints on every
    100% flat horizontal plaza terrace (Star Citizen civic plaza masonry rhythm!)."""
    rad = math.radians(district_yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def u_fn(x: float, y: float) -> float:
        return x * ca + y * sa

    def v_fn(x: float, y: float) -> float:
        return -x * sa + y * ca

    for fspec in raw_faces:
        if len(fspec) < 4:
            continue
        v0, v1, v2 = raw_verts[int(fspec[1])], raw_verts[int(fspec[2])], raw_verts[int(fspec[3])]
        z_f = float(v0[2])
        p0, p1, p2 = (float(v0[0]), float(v0[1])), (float(v1[0]), float(v1[1])), (float(v2[0]), float(v2[1]))
        area2 = abs((p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0]))
        if area2 < 4.0:
            continue

        for coord_fn, perp_vec in ((u_fn, (ca, sa)), (v_fn, (-sa, ca))):
            cs = (coord_fn(*p0), coord_fn(*p1), coord_fn(*p2))
            k0 = int(math.ceil(min(cs) / pitch_m))
            k1 = int(math.floor(max(cs) / pitch_m))
            if k1 < k0 or (k1 - k0) > 16:
                continue
            hw = 0.5 * joint_w
            px_o, py_o = perp_vec[0] * hw, perp_vec[1] * hw
            for k in range(k0, k1 + 1):
                seg = _clip_line_to_tri_2d(p0, p1, p2, k * pitch_m, coord_fn)
                if seg is None:
                    continue
                a, b = seg
                if math.hypot(b[0] - a[0], b[1] - a[1]) < 0.35:
                    continue
                q = [
                    bm.verts.new((a[0] - px_o, a[1] - py_o, z_f + 0.009)),
                    bm.verts.new((b[0] - px_o, b[1] - py_o, z_f + 0.009)),
                    bm.verts.new((b[0] + px_o, b[1] + py_o, z_f + 0.009)),
                    bm.verts.new((a[0] + px_o, a[1] + py_o, z_f + 0.009)),
                ]
                _add_face_safe(bm, q, seam_idx)


def _subtract_gateways(gateways: list[list[float]]) -> list[tuple[float, float]]:
    """Returns solid [t0, t1] balustrade spans along [0, 1] after removing stair/ramp gateway openings."""
    if not gateways:
        return [(0.0, 1.0)]
    g_sorted = sorted((max(0.0, float(a)), min(1.0, float(b))) for a, b in gateways if b > a)
    spans: list[tuple[float, float]] = []
    cur = 0.0
    for a, b in g_sorted:
        if a > cur + 0.01:
            spans.append((cur, a))
        cur = max(cur, b)
    if cur < 0.99:
        spans.append((cur, 1.0))
    return spans


# ===========================================================================
# 3. Chunk Mesh Assembly (Flat Terraces + Retaining Walls + Stairs + Ramps + Beds)
# ===========================================================================
def build_chunk_meshes(
    chunk: dict[str, Any],
    mats: dict[str, Any],
) -> tuple[Any, Any]:
    """Builds the visual Nanite mesh and paired walkable collision mesh for one spatial chunk."""
    if not _HAS_BLENDER:
        raise RuntimeError("build_chunk_meshes() requires Blender (bpy).")

    cid = str(chunk["chunk_id"])
    bm = bmesh.new()
    col_bm = bmesh.new()

    ret_idx = SEAM_SLOT_IDX["mer_concrete_retaining"]
    cope_idx = SEAM_SLOT_IDX["mer_limestone_coping"]
    soil_idx = SEAM_SLOT_IDX["mer_park_soil"]
    turf_idx = SEAM_SLOT_IDX["mer_park_turf"]
    timber_idx = SEAM_SLOT_IDX["mer_maritime_timber"]
    rail_idx = SEAM_SLOT_IDX["mer_titanium_rail"]
    grate_idx = SEAM_SLOT_IDX["mer_grate_steel"]
    seam_idx = SEAM_SLOT_IDX["mer_seam_dark"]
    emi_warm_idx = SEAM_SLOT_IDX["mer_emi_warm"]
    granite_idx = SEAM_SLOT_IDX["mer_plaza_granite"]
    trav_idx = SEAM_SLOT_IDX["mer_plaza_travertine"]

    # -----------------------------------------------------------------------
    # A. 100% Horizontally Flat Architectural Terrace Decks
    # -----------------------------------------------------------------------
    raw_verts: list[list[float]] = chunk.get("verts") or []
    raw_faces: list[list[int]] = chunk.get("faces") or []

    bm_verts = [bm.verts.new((float(v[0]), float(v[1]), float(v[2]))) for v in raw_verts]
    col_verts = [col_bm.verts.new((float(v[0]), float(v[1]), float(v[2]))) for v in raw_verts]

    for fspec in raw_faces:
        if len(fspec) < 4:
            continue
        mat_id = int(fspec[0])
        vids = [int(i) for i in fspec[1:]]
        slot_name = MAT_ID_TO_SLOT.get(mat_id, "mer_plaza_granite")
        m_idx = SEAM_SLOT_IDX[slot_name]
        fverts = [bm_verts[vi] for vi in vids]
        cverts = [col_verts[vi] for vi in vids]
        _add_face_safe(bm, fverts, m_idx)
        _add_face_safe(col_bm, cverts, 0)

    # A1b. Rotated 4m x 4m Architectural Stone Paving Masonry Joints on Every Flat Terrace!
    _emit_flat_terrace_masonry_grid(
        bm, raw_verts, raw_faces, float(chunk.get("district_yaw_deg", 0.0)), seam_idx,
        pitch_m=4.0, joint_w=0.08,
    )

    # Collect all staircase top/bottom entries so no balustrade rail ever crosses a staircase opening!
    stair_anchors: list[tuple[float, float, float, float]] = []
    for st in (chunk.get("stairs_ramps") or []):
        hw_s = float(st.get("half_width", 2.2)) + 0.75
        stair_anchors.append((float(st["start"][0]), float(st["start"][1]), float(st["start"][2]), hw_s))
        stair_anchors.append((float(st["end"][0]), float(st["end"][1]), float(st["end"][2]), hw_s))
    for rmp in (chunk.get("accessible_ramps") or []):
        stair_anchors.append((float(rmp["start"][0]), float(rmp["start"][1]), float(rmp["start"][2]), 2.2))
        stair_anchors.append((float(rmp["end"][0]), float(rmp["end"][1]), float(rmp["end"][2]), 2.2))

    # -----------------------------------------------------------------------
    # A2. Crisp Vertical Retaining Walls + Honed Limestone Coping Caps + Titanium Balustrades
    # -----------------------------------------------------------------------
    for wall in (chunk.get("retaining_walls") or []):
        p0 = wall["p0"]
        p1 = wall["p1"]
        z_top = float(wall["z_top"])
        z_bot = float(wall["z_bot"])
        has_coping = bool(wall.get("has_coping", False))
        has_bal = bool(wall.get("has_balustrade", False))
        wkind = str(wall.get("kind", "tucked_skirt"))
        gateways = [list(g) for g in (wall.get("gateways") or [])]

        dx, dy = float(p1[0]) - float(p0[0]), float(p1[1]) - float(p0[1])
        elen = math.hypot(dx, dy)
        if elen < 0.12:
            continue
        # Outward normal (to right of CCW edge p0 -> p1)
        nx_o, ny_o = dy / elen, -dx / elen

        # Automatically carve extra balustrade gateways if ANY staircase/ramp meets this wall!
        if has_bal and stair_anchors:
            l2 = dx * dx + dy * dy
            for ax_s, ay_s, az_s, r_s in stair_anchors:
                if abs(az_s - z_top) > 1.2:
                    continue
                t_p = ((ax_s - p0[0]) * dx + (ay_s - p0[1]) * dy) / l2
                if -0.2 <= t_p <= 1.2:
                    qx = p0[0] + max(0.0, min(1.0, t_p)) * dx
                    qy = p0[1] + max(0.0, min(1.0, t_p)) * dy
                    if math.hypot(ax_s - qx, ay_s - qy) <= r_s + 0.65:
                        dt = r_s / elen
                        gateways.append([max(0.0, t_p - dt), min(1.0, t_p + dt)])

        # 1) Vertical board-formed concrete retaining wall face (slight outward batter on open rims)
        batter = 0.45 if wkind == "open_perimeter_wall" else (0.14 if wkind == "tier_retaining_wall" else 0.06)
        t0 = bm.verts.new((p0[0], p0[1], z_top + 0.01))
        t1 = bm.verts.new((p1[0], p1[1], z_top + 0.01))
        b1 = bm.verts.new((p1[0] + nx_o * batter, p1[1] + ny_o * batter, z_bot))
        b0 = bm.verts.new((p0[0] + nx_o * batter, p0[1] + ny_o * batter, z_bot))
        _add_face_safe(bm, [t0, b0, b1, t1], ret_idx)

        if has_coping:
            # 2) Contrasting pale honed travertine architectural walkway border inset on top deck (1.2m wide!)
            mx_in = 0.5 * (p0[0] + p1[0]) - nx_o * 0.72
            my_in = 0.5 * (p0[1] + p1[1]) - ny_o * 0.72
            _add_box_aligned(bm, (mx_in, my_in, z_top + 0.008), (dx, dy), elen + 0.10, 1.15, 0.024, trav_idx)
            mx_gr = 0.5 * (p0[0] + p1[0]) - nx_o * 1.32
            my_gr = 0.5 * (p0[1] + p1[1]) - ny_o * 1.32
            _add_box_aligned(bm, (mx_gr, my_gr, z_top + 0.010), (dx, dy), elen, 0.08, 0.020, seam_idx)

            # 3) Overhanging pale honed limestone coping cap (+0.12m overhang over wall face!)
            mx_c = 0.5 * (p0[0] + p1[0]) - nx_o * 0.14
            my_c = 0.5 * (p0[1] + p1[1]) - ny_o * 0.14
            _add_box_aligned(
                bm, (mx_c, my_c, z_top + 0.05), (dx, dy), elen + 0.16, 0.54, 0.18, cope_idx, col_bm=col_bm
            )
        elif bool(wall.get("has_residual_border", False)) and elen >= 1.5:
            # Exact-Polygon Residual Lot Perimeter Border: crisp flush 0.52 m honed pale-limestone
            # border hugging building walls & street curbs + dark expansion groove + contrasting inlay!
            mx_b = 0.5 * (p0[0] + p1[0]) - nx_o * 0.30
            my_b = 0.5 * (p0[1] + p1[1]) - ny_o * 0.30
            _add_box_aligned(bm, (mx_b, my_b, z_top + 0.012), (dx, dy), elen + 0.08, 0.52, 0.028, cope_idx)
            mx_g = 0.5 * (p0[0] + p1[0]) - nx_o * 0.60
            my_g = 0.5 * (p0[1] + p1[1]) - ny_o * 0.60
            _add_box_aligned(bm, (mx_g, my_g, z_top + 0.013), (dx, dy), elen, 0.065, 0.022, seam_idx)
            inlay_mat = granite_idx if bool(wall.get("deck_is_travertine", False)) else trav_idx
            mx_i = 0.5 * (p0[0] + p1[0]) - nx_o * 1.06
            my_i = 0.5 * (p0[1] + p1[1]) - ny_o * 1.06
            _add_box_aligned(bm, (mx_i, my_i, z_top + 0.009), (dx, dy), elen, 0.84, 0.020, inlay_mat)

        if has_bal and elen >= 1.2:
            # 4) Brushed-titanium 1.08m architectural safety balustrade (carved cleanly at stair/ramp gateways!)
            spans = _subtract_gateways(gateways)
            for t_a, t_b in spans:
                slen = (t_b - t_a) * elen
                if slen < 0.75:
                    continue
                ax = p0[0] + dx * t_a - nx_o * 0.18
                ay = p0[1] + dy * t_a - ny_o * 0.18
                bx = p0[0] + dx * t_b - nx_o * 0.18
                by = p0[1] + dy * t_b - ny_o * 0.18
                smx, smy = 0.5 * (ax + bx), 0.5 * (ay + by)
                _add_box_aligned(bm, (smx, smy, z_top + 0.22), (dx, dy), slen, 0.22, 0.26, cope_idx)
                _add_box_aligned(bm, (smx, smy, z_top + 1.06), (dx, dy), slen, 0.10, 0.07, rail_idx)
                _add_box_aligned(bm, (smx, smy, z_top + 0.72), (dx, dy), slen, 0.05, 0.04, rail_idx)
                _add_box_aligned(bm, (smx, smy, z_top + 0.48), (dx, dy), slen, 0.05, 0.04, rail_idx)
                _add_box_aligned(col_bm, (smx, smy, z_top + 0.55), (dx, dy), slen, 0.24, 1.10, 0)
                n_posts = max(2, int(round(slen / 2.8)) + 1)
                for pi in range(n_posts):
                    tp = pi / float(n_posts - 1)
                    px = ax + (bx - ax) * tp
                    py = ay + (by - ay) * tp
                    _add_box_aligned(bm, (px, py, z_top + 0.64), (dx, dy), 0.08, 0.09, 0.84, rail_idx)

    # -----------------------------------------------------------------------
    # A3. Lush Oriented Chamfered Limestone Seat-Wall Pocket-Park Planter Beds
    # -----------------------------------------------------------------------
    for bed in (chunk.get("park_beds") or []):
        bx, by, bz = [float(v) for v in bed["center"]]
        yaw_r = math.radians(float(bed.get("yaw_deg", 0.0)))
        ca, sa = math.cos(yaw_r), math.sin(yaw_r)
        hw = float(bed.get("half_w", 4.0))
        hd = float(bed.get("half_d", 3.0))
        ch = min(float(bed.get("chamfer_m", 0.9)), 0.35 * min(hw, hd))
        sh = float(bed.get("seat_h", 0.44))
        wall_t = 0.44

        def _oct_ring(r_hw: float, r_hd: float, r_ch: float, z_val: float) -> list[tuple[float, float, float]]:
            local_pts = [
                (-r_hw + r_ch, -r_hd), (r_hw - r_ch, -r_hd),
                (r_hw, -r_hd + r_ch),  (r_hw, r_hd - r_ch),
                (r_hw - r_ch, r_hd),   (-r_hw + r_ch, r_hd),
                (-r_hw, r_hd - r_ch),  (-r_hw, -r_hd + r_ch),
            ]
            return [(bx + lx * ca - ly * sa, by + lx * sa + ly * ca, z_val) for lx, ly in local_pts]

        # Contrasting pale travertine apron frame flush around planter base (+0.014m)
        apron_outer = _oct_ring(hw + 0.85, hd + 0.85, ch + 0.35, bz + 0.014)
        apron_inner = _oct_ring(hw - 0.05, hd - 0.05, ch, bz + 0.014)
        ao_v = [bm.verts.new(p) for p in apron_outer]
        ai_v = [bm.verts.new(p) for p in apron_inner]
        for i in range(8):
            j = (i + 1) % 8
            _add_face_safe(bm, [ao_v[i], ao_v[j], ai_v[j], ai_v[i]], trav_idx)

        outer_top = _oct_ring(hw, hd, ch, bz + sh)
        outer_bot = _oct_ring(hw, hd, ch, bz - 0.10)
        inner_top = _oct_ring(hw - wall_t, hd - wall_t, max(0.25, ch - 0.20), bz + sh)
        soil_ring = _oct_ring(hw - wall_t + 0.02, hd - wall_t + 0.02, max(0.22, ch - 0.22), bz + sh - 0.09)
        turf_ring = _oct_ring(hw - wall_t - 0.22, hd - wall_t - 0.22, max(0.20, ch - 0.28), bz + sh - 0.05)

        ot_v = [bm.verts.new(p) for p in outer_top]
        ob_v = [bm.verts.new(p) for p in outer_bot]
        it_v = [bm.verts.new(p) for p in inner_top]
        sr_v = [bm.verts.new(p) for p in soil_ring]
        tr_v = [bm.verts.new(p) for p in turf_ring]
        cot_v = [col_bm.verts.new(p) for p in outer_top]

        for i in range(8):
            j = (i + 1) % 8
            _add_face_safe(bm, [ot_v[i], ot_v[j], it_v[j], it_v[i]], cope_idx)
            _add_face_safe(bm, [ob_v[i], ob_v[j], ot_v[j], ot_v[i]], cope_idx)
            _add_face_safe(bm, [it_v[i], it_v[j], sr_v[j], sr_v[i]], soil_idx)
            _add_face_safe(bm, [sr_v[i], sr_v[j], tr_v[j], tr_v[i]], soil_idx)
        _add_face_safe(bm, tr_v, turf_idx)
        _add_face_safe(col_bm, cot_v, 0)

        # Architectural sculpted cypress/olive foliage accents inside generous planters!
        if bed.get("with_trees", True):
            if hw >= 5.0:
                tree_offs = [(-hw * 0.42, 0.0, 1.05, 3.2), (hw * 0.42, 0.0, 0.95, 2.8), (0.0, hd * 0.25, 0.72, 1.9)]
            elif hw >= 4.0:
                tree_offs = [(-hw * 0.34, 0.0, 0.92, 2.7), (hw * 0.34, 0.0, 0.78, 2.1)]
            else:
                tree_offs = [(0.0, 0.0, 0.85, 2.4)]
            for tlx, tly, tr, th in tree_offs:
                tx_w = bx + tlx * ca - tly * sa
                ty_w = by + tlx * sa + tly * ca
                _add_planter_shrub(bm, tx_w, ty_w, bz + sh - 0.06, tr, th, timber_idx, turf_idx)

    # -----------------------------------------------------------------------
    # A4. Exact-Fit Residual Lot-Space Courtyard Features (Planter Troughs, Benches & Bollards!)
    # -----------------------------------------------------------------------
    for tr in (chunk.get("residual_troughs") or []):
        tx, ty, tz = [float(v) for v in tr["center"]]
        yr = math.radians(float(tr.get("yaw_deg", 0.0)))
        ca, sa = math.cos(yr), math.sin(yr)
        hl = float(tr.get("half_len", 2.0))
        hw = float(tr.get("half_w", 0.72))
        sh = float(tr.get("seat_h", 0.44))
        wt = min(0.24, 0.30 * hw)
        # Flush contrasting apron frame around planter trough base
        _add_box_aligned(bm, (tx, ty, tz + 0.012), (ca, sa), hl * 2.0 + 0.65, hw * 2.0 + 0.65, 0.024, granite_idx)
        # Raised honed-limestone outer planter walls & coping rim
        _add_box_aligned(bm, (tx, ty, tz + 0.5 * sh), (ca, sa), hl * 2.0, hw * 2.0, sh, cope_idx, col_bm=col_bm)
        # Recessed dark soil & lush emerald ornamental turf bed inside rim
        in_l = max(0.4, hl * 2.0 - 2.0 * wt)
        in_w = max(0.3, hw * 2.0 - 2.0 * wt)
        _add_box_aligned(bm, (tx, ty, tz + sh - 0.02), (ca, sa), in_l, in_w, 0.06, soil_idx)
        _add_box_aligned(bm, (tx, ty, tz + sh + 0.02), (ca, sa), max(0.3, in_l - 0.14), max(0.22, in_w - 0.14), 0.05, turf_idx)
        # Proportional olive/cypress architectural shrubs & accent trees
        n_sh = max(1, int(tr.get("shrub_count", 2)))
        with_t = bool(tr.get("with_trees", False))
        for si in range(n_sh):
            frac = 0.0 if n_sh == 1 else (-0.58 + 1.16 * (si / float(n_sh - 1)))
            sx_w = tx + ca * (frac * (hl - 0.35))
            sy_w = ty + sa * (frac * (hl - 0.35))
            sr = min(0.75, hw * 0.82) if (with_t and si == n_sh // 2) else min(0.50, hw * 0.64)
            sh_h = (2.35 if (with_t and si == n_sh // 2) else 1.15)
            _add_planter_shrub(bm, sx_w, sy_w, tz + sh + 0.02, sr, sh_h, timber_idx, turf_idx)

    for bn in (chunk.get("residual_benches") or []):
        bx, by, bz = [float(v) for v in bn["center"]]
        yr = math.radians(float(bn.get("yaw_deg", 0.0)))
        ca, sa = math.cos(yr), math.sin(yr)
        blen = float(bn.get("length", 2.2))
        bw = float(bn.get("width", 0.68))
        # Honed limestone twin plinth legs + warm weathered cedar slat seat + sleek backrest bar
        for end_s in (-0.36, 0.36):
            _add_box_aligned(bm, (bx + ca * (end_s * blen), by + sa * (end_s * blen), bz + 0.19), (ca, sa), 0.24, bw * 0.88, 0.38, cope_idx)
        _add_box_aligned(bm, (bx, by, bz + 0.41), (ca, sa), blen, bw, 0.08, timber_idx, col_bm=col_bm)
        _add_box_aligned(bm, (bx - sa * (0.42 * bw), by + ca * (0.42 * bw), bz + 0.68), (ca, sa), blen * 0.94, 0.08, 0.22, timber_idx)

    for bl in (chunk.get("residual_bollards") or []):
        px, py, pz = [float(v) for v in bl["pos"]]
        # Sleek brushed-titanium civic walkway bollard + warm amber LED emitter ring!
        _add_box_aligned(bm, (px, py, pz + 0.40), (1.0, 0.0), 0.16, 0.16, 0.80, rail_idx)
        _add_box_aligned(bm, (px, py, pz + 0.72), (1.0, 0.0), 0.175, 0.175, 0.09, emi_warm_idx)
        _add_box_aligned(bm, (px, py, pz + 0.81), (1.0, 0.0), 0.18, 0.18, 0.05, cope_idx)

    # -----------------------------------------------------------------------
    # B. Smooth Cubic-Hermite Conforming Road Connectors
    # -----------------------------------------------------------------------
    for conn in (chunk.get("connectors") or []):
        samps = conn.get("samples") or []
        if len(samps) < 2:
            continue
        style = str(conn.get("style") or "civic_granite")
        road_slot, curb_slot = STYLE_ROAD_MAT.get(style, ("mer_basalt_road", "mer_limestone_coping"))
        r_mat = SEAM_SLOT_IDX[road_slot]
        c_mat = SEAM_SLOT_IDX[curb_slot]
        curb_h = float(conn.get("curb_h", 0.14))
        c_skirt = float(conn.get("skirt_depth_m", 8.0))
        stepped = bool(conn.get("stepped", False))

        norms: list[tuple[float, float]] = []
        n_s = len(samps)
        for i in range(n_s):
            if i == 0:
                tx, ty = samps[1][0] - samps[0][0], samps[1][1] - samps[0][1]
            elif i == n_s - 1:
                tx, ty = samps[-1][0] - samps[-2][0], samps[-1][1] - samps[-2][1]
            else:
                tx, ty = samps[i + 1][0] - samps[i - 1][0], samps[i + 1][1] - samps[i - 1][1]
            mag = math.hypot(tx, ty)
            norms.append((0.0, 1.0) if mag < 1e-6 else (-ty / mag, tx / mag))

        for i in range(n_s - 1):
            x0, y0, z0, w0 = samps[i]
            x1, y1, z1, w1 = samps[i + 1]
            nx0, ny0 = norms[i]
            nx1, ny1 = norms[i + 1]

            cw0, cw1 = w0 * 0.80, w1 * 0.80
            top_q = [
                (x0 - nx0 * cw0, y0 - ny0 * cw0, z0),
                (x1 - nx1 * cw1, y1 - ny1 * cw1, z1),
                (x1 + nx1 * cw1, y1 + ny1 * cw1, z1),
                (x0 + nx0 * cw0, y0 + ny0 * cw0, z0),
            ]
            bot_q = [
                (x0 - nx0 * (w0 + 0.45), y0 - ny0 * (w0 + 0.45), z0 - c_skirt),
                (x1 - nx1 * (w1 + 0.45), y1 - ny1 * (w1 + 0.45), z1 - c_skirt),
                (x1 + nx1 * (w1 + 0.45), y1 + ny1 * (w1 + 0.45), z1 - c_skirt),
                (x0 + nx0 * (w0 + 0.45), y0 + ny0 * (w0 + 0.45), z0 - c_skirt),
            ]
            _add_prism_quad(bm, top_q, bot_q, r_mat, ret_idx, col_bm=col_bm)

            gw = min(0.54, 0.16 * min(w0, w1))
            gt_top = [
                (x0 - nx0 * gw, y0 - ny0 * gw, z0 + 0.014),
                (x1 - nx1 * gw, y1 - ny1 * gw, z1 + 0.014),
                (x1 + nx1 * gw, y1 + ny1 * gw, z1 + 0.014),
                (x0 + nx0 * gw, y0 + ny0 * gw, z0 + 0.014),
            ]
            _add_prism_quad(bm, gt_top, [(p[0], p[1], p[2] - 0.04) for p in gt_top], grate_idx, seam_idx)

            for sgn in (-1.0, 1.0):
                ia0, ib0, ia1, ib1 = sgn * cw0, sgn * w0, sgn * cw1, sgn * w1
                if sgn < 0:
                    c_top = [
                        (x0 + nx0 * ib0, y0 + ny0 * ib0, z0 + curb_h),
                        (x1 + nx1 * ib1, y1 + ny1 * ib1, z1 + curb_h),
                        (x1 + nx1 * ia1, y1 + ny1 * ia1, z1 + curb_h),
                        (x0 + nx0 * ia0, y0 + ny0 * ia0, z0 + curb_h),
                    ]
                else:
                    c_top = [
                        (x0 + nx0 * ia0, y0 + ny0 * ia0, z0 + curb_h),
                        (x1 + nx1 * ia1, y1 + ny1 * ia1, z1 + curb_h),
                        (x1 + nx1 * ib1, y1 + ny1 * ib1, z1 + curb_h),
                        (x0 + nx0 * ib0, y0 + ny0 * ib0, z0 + curb_h),
                    ]
                _add_prism_quad(bm, c_top, [(p[0], p[1], p[2] - curb_h - 0.18) for p in c_top], c_mat, ret_idx, col_bm=col_bm)

            if stepped and abs(z1 - z0) > 0.30:
                n_tr = max(2, int(round(abs(z1 - z0) / 0.22)))
                sdx, sdy = x1 - x0, y1 - y0
                slen = math.hypot(sdx, sdy)
                tw_step = min(cw0, cw1) * 1.45
                for k in range(n_tr):
                    t_a = (k + 0.5) / float(n_tr)
                    _add_box_aligned(
                        bm, (x0 + sdx * t_a, y0 + sdy * t_a, z0 + (z1 - z0) * t_a + 0.04),
                        (sdx, sdy), (slen / n_tr) * 0.86, tw_step, 0.12, cope_idx,
                    )

    # -----------------------------------------------------------------------
    # C. Real Procedural 3D Civic Staircases (0.17m Risers, Intermediate Landings, Handrails!)
    # -----------------------------------------------------------------------
    for st in (chunk.get("stairs_ramps") or []):
        sx, sy, sz = [float(v) for v in st["start"]]
        ex, ey, ez = [float(v) for v in st["end"]]
        dx, dy = ex - sx, ey - sy
        run_len = math.hypot(dx, dy)
        if run_len < 0.5:
            continue
        fx, fy = dx / run_len, dy / run_len
        rx, ry = -fy, fx
        hw = float(st.get("half_width", 2.2))
        steps = max(3, int(st.get("steps", 8)))
        has_mid = bool(st.get("mid_landing", False)) and steps >= 10
        s_skirt = float(st.get("skirt_depth_m", 8.0))
        stair_hw = hw - 0.36  # Clean 0.36m limestone cheek walls flanking the steps

        # 1) Solid sloped structural foundation prism (walkable collision ramp!)
        top_slope = [
            (sx - rx * hw, sy - ry * hw, sz - 0.06),
            (ex - rx * hw, ey - ry * hw, ez - 0.06),
            (ex + rx * hw, ey + ry * hw, ez - 0.06),
            (sx + rx * hw, sy + ry * hw, sz - 0.06),
        ]
        bot_slope = [
            (sx - rx * (hw + 0.25), sy - ry * (hw + 0.25), min(sz, ez) - s_skirt),
            (ex - rx * (hw + 0.25), ey - ry * (hw + 0.25), min(sz, ez) - s_skirt),
            (ex + rx * (hw + 0.25), ey + ry * (hw + 0.25), min(sz, ez) - s_skirt),
            (sx + rx * (hw + 0.25), sy + ry * (hw + 0.25), min(sz, ez) - s_skirt),
        ]
        _add_prism_quad(bm, top_slope, bot_slope, ret_idx, ret_idx, col_bm=col_bm)

        # 2) Individual 3D horizontal honed travertine/granite treads + optional flat mid-landing!
        mid_len = 1.6 if has_mid else 0.0
        mid_k = steps // 2 if has_mid else -1
        step_d = (run_len - mid_len) / float(steps)
        step_h = (sz - ez) / float(steps)
        dist_cursor = 0.0
        for k in range(steps):
            if has_mid and k == mid_k:
                # Flat intermediate resting landing!
                lz = sz - k * step_h
                cx_l = sx + fx * (dist_cursor + 0.5 * mid_len)
                cy_l = sy + fy * (dist_cursor + 0.5 * mid_len)
                _add_box_aligned(bm, (cx_l, cy_l, lz - 0.14), (fx, fy), mid_len + 0.06, stair_hw * 2.0, 0.28, trav_idx)
                dist_cursor += mid_len
            top_z = sz - k * step_h
            bot_z = sz - (k + 1) * step_h - 0.14
            cx_s = sx + fx * (dist_cursor + 0.5 * step_d)
            cy_s = sy + fy * (dist_cursor + 0.5 * step_d)
            h_box = max(0.14, top_z - bot_z)
            _add_box_aligned(
                bm, (cx_s, cy_s, top_z - 0.5 * h_box), (fx, fy), step_d + 0.04, stair_hw * 2.0, h_box,
                trav_idx if (k % 2 == 0) else granite_idx,
            )
            if k % 3 == 0:
                nx_s = sx + fx * (dist_cursor + step_d)
                ny_s = sy + fy * (dist_cursor + step_d)
                _add_box_aligned(bm, (nx_s, ny_s, top_z - 0.03), (fx, fy), 0.04, stair_hw * 1.80, 0.035, emi_warm_idx)
            dist_cursor += step_d

        # 3) Flanking chamfered limestone cheek-walls + brushed-titanium handrails
        for sgn in (-1.0, 1.0):
            a_off = min(sgn * stair_hw, sgn * hw)
            b_off = max(sgn * stair_hw, sgn * hw)
            cheek_top = [
                (sx + rx * a_off, sy + ry * a_off, sz + 0.28),
                (ex + rx * a_off, ey + ry * a_off, ez + 0.28),
                (ex + rx * b_off, ey + ry * b_off, ez + 0.28),
                (sx + rx * b_off, sy + ry * b_off, sz + 0.28),
            ]
            _add_prism_quad(bm, cheek_top, [(p[0], p[1], p[2] - 0.55) for p in cheek_top], cope_idx, ret_idx, col_bm=col_bm)

            ry_off = sgn * (hw - 0.16)
            rail_top = [
                (sx + rx * (ry_off - 0.04), sy + ry * (ry_off - 0.04), sz + 1.06),
                (ex + rx * (ry_off - 0.04), ey + ry * (ry_off - 0.04), ez + 1.06),
                (ex + rx * (ry_off + 0.04), ey + ry * (ry_off + 0.04), ez + 1.06),
                (sx + rx * (ry_off + 0.04), sy + ry * (ry_off + 0.04), sz + 1.06),
            ]
            _add_prism_quad(bm, rail_top, [(p[0], p[1], p[2] - 0.07) for p in rail_top], rail_idx, rail_idx)
            n_posts = max(2, int(round(run_len / 2.2)) + 1)
            for pi in range(n_posts):
                tp = pi / float(n_posts - 1)
                _add_box_aligned(
                    bm, (sx + dx * tp + rx * ry_off, sy + dy * tp + ry * ry_off, sz + (ez - sz) * tp + 0.64),
                    (fx, fy), 0.08, 0.08, 0.84, rail_idx,
                )

    # -----------------------------------------------------------------------
    # C2. Dedicated Gentle Accessible Ramps (<= 1:10 Slope, Flat Landings, Curbs & Handrails!)
    # -----------------------------------------------------------------------
    for rmp in (chunk.get("accessible_ramps") or []):
        sx, sy, sz = [float(v) for v in rmp["start"]]
        ex, ey, ez = [float(v) for v in rmp["end"]]
        dx, dy = ex - sx, ey - sy
        rlen = math.hypot(dx, dy)
        if rlen < 2.0:
            continue
        fx, fy = dx / rlen, dy / rlen
        rx, ry = -fy, fx
        hw = float(rmp.get("half_width", 1.15))

        # Smooth <= 1:10 travertine ramp deck + concrete retaining base
        top_r = [
            (sx - rx * hw, sy - ry * hw, sz),
            (ex - rx * hw, ey - ry * hw, ez),
            (ex + rx * hw, ey + ry * hw, ez),
            (sx + rx * hw, sy + ry * hw, sz),
        ]
        bot_r = [(p[0], p[1], min(sz, ez) - 1.2) for p in top_r]
        _add_prism_quad(bm, top_r, bot_r, trav_idx, ret_idx, col_bm=col_bm)

        # Flat top & bottom landings (1.6m long)
        _add_box_aligned(bm, (sx - fx * 0.80, sy - fy * 0.80, sz - 0.14), (fx, fy), 1.65, hw * 2.0, 0.28, trav_idx, col_bm=col_bm)
        _add_box_aligned(bm, (ex + fx * 0.80, ey + fy * 0.80, ez - 0.14), (fx, fy), 1.65, hw * 2.0, 0.28, trav_idx, col_bm=col_bm)

        # Raised limestone edge curbs + titanium handrails on both sides
        for sgn in (-1.0, 1.0):
            c_in, c_out = sgn * (hw - 0.20), sgn * hw
            a_o, b_o = min(c_in, c_out), max(c_in, c_out)
            ct = [
                (sx + rx * a_o, sy + ry * a_o, sz + 0.16),
                (ex + rx * a_o, ey + ry * a_o, ez + 0.16),
                (ex + rx * b_o, ey + ry * b_o, ez + 0.16),
                (sx + rx * b_o, sy + ry * b_o, sz + 0.16),
            ]
            _add_prism_quad(bm, ct, [(p[0], p[1], p[2] - 0.30) for p in ct], cope_idx, ret_idx)
            ry_o = sgn * (hw - 0.10)
            rt = [
                (sx + rx * (ry_o - 0.035), sy + ry * (ry_o - 0.035), sz + 1.02),
                (ex + rx * (ry_o - 0.035), ey + ry * (ry_o - 0.035), ez + 1.02),
                (ex + rx * (ry_o + 0.035), ey + ry * (ry_o + 0.035), ez + 1.02),
                (sx + rx * (ry_o + 0.035), sy + ry * (ry_o + 0.035), sz + 1.02),
            ]
            _add_prism_quad(bm, rt, [(p[0], p[1], p[2] - 0.06) for p in rt], rail_idx, rail_idx)
            n_p = max(2, int(round(rlen / 2.6)) + 1)
            for pi in range(n_p):
                tp = pi / float(n_p - 1)
                _add_box_aligned(
                    bm, (sx + dx * tp + rx * ry_o, sy + dy * tp + ry * ry_o, sz + (ez - sz) * tp + 0.56),
                    (fx, fy), 0.07, 0.07, 0.88, rail_idx,
                )

    # -----------------------------------------------------------------------
    # D. Flush Building Forecourt Threshold Aprons
    # -----------------------------------------------------------------------
    for fc in (chunk.get("forecourts") or []):
        ex, ey, ez = [float(v) for v in fc["end"]]
        fx, fy = [float(v) for v in fc["dir"]]
        hw = float(fc.get("half_width", 4.5))
        depth = float(fc.get("depth_m", 3.4))
        f_skirt = float(fc.get("skirt_depth_m", 8.0))
        rx, ry = -fy, fx

        cx = ex + fx * (0.5 * depth - 0.35)
        cy = ey + fy * (0.5 * depth - 0.35)
        _add_box_aligned(bm, (cx, cy, ez - 0.14), (fx, fy), depth + 0.70, hw * 2.0, 0.28, trav_idx, col_bm=col_bm)
        _add_box_aligned(bm, (cx, cy, ez - 0.28 - 0.5 * f_skirt), (fx, fy), depth + 0.70, hw * 2.0 + 0.3, f_skirt, ret_idx)
        for sgn in (-1.0, 1.0):
            bx = ex + fx * (depth * 0.45) + rx * (sgn * (hw - 0.65))
            by = ey + fy * (depth * 0.45) + ry * (sgn * (hw - 0.65))
            _add_box_aligned(bm, (bx, by, ez + 0.42), (fx, fy), 0.24, 0.24, 0.84, rail_idx, col_bm=col_bm)
            _add_box_aligned(bm, (bx, by, ez + 0.86), (fx, fy), 0.20, 0.20, 0.08, emi_warm_idx)

    # -----------------------------------------------------------------------
    # E. Waterfront & Outer-Perimeter Architectural Overlook / Turnaround Caps
    # -----------------------------------------------------------------------
    for ov in (chunk.get("overlooks") or []):
        ex, ey, ez = [float(v) for v in ov["end"]]
        fx, fy = [float(v) for v in ov["dir"]]
        hw = float(ov.get("half_width", 5.0))
        proj = float(ov.get("projection_m", 6.0))
        flare = float(ov.get("flare_m", 1.6))
        bal_h = float(ov.get("balustrade_h", 1.08))
        o_skirt = float(ov.get("skirt_depth_m", 10.0))
        rx, ry = -fy, fx
        full_hw = hw + flare

        chamfer_d = proj * 0.62
        front_hw = full_hw * 0.66
        poly_xy = [
            (ex - fx * 0.35 - rx * hw, ey - fy * 0.35 - ry * hw),
            (ex + fx * chamfer_d - rx * full_hw, ey + fy * chamfer_d - ry * full_hw),
            (ex + fx * proj - rx * front_hw, ey + fy * proj - ry * front_hw),
            (ex + fx * proj + rx * front_hw, ey + fy * proj + ry * front_hw),
            (ex + fx * chamfer_d + rx * full_hw, ey + fy * chamfer_d + ry * full_hw),
            (ex - fx * 0.35 + rx * hw, ey - fy * 0.35 + ry * hw),
        ]
        t_vs = [bm.verts.new((px, py, ez)) for px, py in poly_xy]
        c_vs = [col_bm.verts.new((px, py, ez)) for px, py in poly_xy]
        _add_face_safe(bm, t_vs, trav_idx)
        _add_face_safe(col_bm, c_vs, 0)

        ocx = sum(p[0] for p in poly_xy) / len(poly_xy)
        ocy = sum(p[1] for p in poly_xy) / len(poly_xy)
        b_vs = []
        for px, py in poly_xy:
            vx, vy = px - ocx, py - ocy
            vm = max(1e-4, math.hypot(vx, vy))
            b_vs.append(bm.verts.new((px + 0.65 * vx / vm, py + 0.65 * vy / vm, ez - o_skirt)))
        for i in range(len(poly_xy)):
            j = (i + 1) % len(poly_xy)
            _add_face_safe(bm, [b_vs[i], b_vs[j], t_vs[j], t_vs[i]], ret_idx)

        med_r = min(hw * 0.65, proj * 0.36)
        _add_box_aligned(
            bm, (ex + fx * (proj * 0.45), ey + fy * (proj * 0.45), ez + 0.015),
            (fx, fy), med_r * 2.0, med_r * 2.0, 0.03, granite_idx,
        )

        for i in range(5):
            ax, ay = poly_xy[i]
            bx, by = poly_xy[i + 1]
            edx, edy = bx - ax, by - ay
            elen = math.hypot(edx, edy)
            if elen < 0.2:
                continue
            emx, emy = 0.5 * (ax + bx), 0.5 * (ay + by)
            _add_box_aligned(bm, (emx, emy, ez + 0.27), (edx, edy), elen, 0.38, 0.54, cope_idx)
            _add_box_aligned(col_bm, (emx, emy, ez + 0.54), (edx, edy), elen, 0.38, bal_h, 0)
            _add_box_aligned(bm, (emx, emy, ez + bal_h), (edx, edy), elen, 0.14, 0.08, rail_idx)
            n_bp = max(2, int(round(elen / 2.2)))
            for k in range(1, n_bp):
                tk = k / float(n_bp)
                _add_box_aligned(bm, (ax + edx * tk, ay + edy * tk, ez + 0.80), (edx, edy), 0.12, 0.12, 0.52, rail_idx)

        for px, py in poly_xy[1:5]:
            _add_box_aligned(bm, (px, py, ez + 0.62), (fx, fy), 0.56, 0.56, 1.24, cope_idx)
            _add_box_aligned(bm, (px, py, ez + 1.28), (fx, fy), 0.44, 0.44, 0.10, emi_warm_idx)
            _add_box_aligned(bm, (px, py, ez + 1.38), (fx, fy), 0.58, 0.58, 0.10, cope_idx)

    # -----------------------------------------------------------------------
    # Finalize Normals, Box UVs & Convert to Blender Meshes (Zero COLOR_0!)
    # -----------------------------------------------------------------------
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _apply_box_uvs(bm, scale=0.25)

    vis_mesh = bpy.data.meshes.new(cid)
    bm.to_mesh(vis_mesh)
    bm.free()

    for sname in SEAM_SLOTS:
        vis_mesh.materials.append(mats[sname])
    vis_mesh["seam_slot_keys"] = json.dumps(SEAM_SLOTS)

    bmesh.ops.recalc_face_normals(col_bm, faces=col_bm.faces)
    col_mesh = bpy.data.meshes.new(f"{cid}_c")
    col_bm.to_mesh(col_mesh)
    col_bm.free()

    return vis_mesh, col_mesh


def _mesh_tri_count(mesh: Any) -> int:
    return sum(max(1, len(p.vertices) - 2) for p in mesh.polygons)


def _mesh_bounds(mesh: Any) -> tuple[list[float], list[float]]:
    if not mesh.vertices:
        return [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    return (
        [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
        [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)],
    )


def export_meridian_seam_plazas_kit(
    spec_path: str = DEFAULT_SPEC_PATH,
    export_dir: str = SEAM_KIT_OUT_DIR,
    *,
    chunk_ids: list[str] | None = None,
    verbose: bool = True,
) -> dict[str, Any]:
    if not _HAS_BLENDER:
        raise RuntimeError("export_meridian_seam_plazas_kit() requires Blender (bpy).")

    t0 = time.time()
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    chunks = spec.get("chunks") or []
    wanted = set(chunk_ids) if chunk_ids else None
    target_chunks = [c for c in chunks if wanted is None or c["chunk_id"] in wanted]

    os.makedirs(export_dir, exist_ok=True)
    mats = build_seam_materials(twilight=False)

    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0
    total_col_tris = 0

    for idx, ch in enumerate(target_chunks, 1):
        cid = str(ch["chunk_id"])
        vis_mesh, col_mesh = build_chunk_meshes(ch, mats)
        tris = _mesh_tri_count(vis_mesh)
        col_tris = _mesh_tri_count(col_mesh)
        verts = len(vis_mesh.vertices)
        bmin, bmax = _mesh_bounds(vis_mesh)
        size = [round(bmax[i] - bmin[i], 2) for i in range(3)]
        total_tris += tris
        total_col_tris += col_tris

        vis_obj = bpy.data.objects.new(cid, vis_mesh)
        bpy.context.scene.collection.objects.link(vis_obj)
        export_glb(vis_obj, os.path.join(export_dir, f"{cid}.glb"))
        bpy.data.objects.remove(vis_obj, do_unlink=True)
        bpy.data.meshes.remove(vis_mesh)

        col_obj = bpy.data.objects.new(f"{cid}_c", col_mesh)
        bpy.context.scene.collection.objects.link(col_obj)
        export_glb(col_obj, os.path.join(export_dir, f"{cid}_c.glb"))
        bpy.data.objects.remove(col_obj, do_unlink=True)
        bpy.data.meshes.remove(col_mesh)

        manifest_parts.append({
            "index": idx,
            "id": cid,
            "district": ch.get("district", ""),
            "origin": ch.get("origin", [0.0, 0.0, 0.0]),
            "ue_block_path": ch.get("ue_block_path", f"{SEAM_KIT_UE_FOLDER}/SM_{cid}.SM_{cid}"),
            "has_collider": True,
            "materials": list(SEAM_SLOTS),
            "tris": tris,
            "verts": verts,
            "collision_tris": col_tris,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "glb": f"{cid}.glb",
            "collision_glb": f"{cid}_c.glb",
        })
        if verbose:
            print(
                f"[meridian_seam_plazas_kit] ({idx:2d}/{len(target_chunks):2d}) {cid:26s} | "
                f"{tris:7,d} tris | col={col_tris:6,d} | {size[0]:.0f}x{size[1]:.0f}x{size[2]:.0f}m",
                flush=True,
            )

    manifest = {
        "library": "SpaceGame_Meridian_Seam_Plazas_Kit_v3_FlatTerraces",
        "version": "3.0",
        "ue_content_folder": SEAM_KIT_UE_FOLDER,
        "spec_source": os.path.relpath(spec_path, PROJECT),
        "chunk_count": len(manifest_parts),
        "total_tris": total_tris,
        "total_collision_tris": total_col_tris,
        "build_time_s": round(time.time() - t0, 2),
        "modules": manifest_parts,
    }
    mpath = os.path.join(export_dir, "meridian_seam_plazas_kit_manifest.json")
    with open(mpath, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    return manifest


def main() -> None:
    if not _HAS_BLENDER:
        raise RuntimeError(
            "Run meridian_seam_plazas_kit.py inside Blender (`blender --background --python ...`)."
        )
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Export Port Meridian Flat Stepped Civic Terrace Chunks")
    parser.add_argument("--spec", default=DEFAULT_SPEC_PATH, help="Path to meridian_seam_geometry.json")
    parser.add_argument("--out-dir", default=SEAM_KIT_OUT_DIR, help="Output GLB directory")
    parser.add_argument("--chunks", default="", help="Optional comma-separated chunk IDs to export")
    args = parser.parse_args(argv)

    chunk_list = [s.strip() for s in args.chunks.split(",") if s.strip()] or None
    bpy.ops.wm.read_factory_settings(use_empty=True)
    export_meridian_seam_plazas_kit(args.spec, args.out_dir, chunk_ids=chunk_list, verbose=True)


if __name__ == "__main__":
    main()
