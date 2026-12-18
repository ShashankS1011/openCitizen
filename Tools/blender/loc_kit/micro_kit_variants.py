"""SpaceGame Hyper-Detailed `micro_kit` Variant & Cross-Kitbash Factory (`micro_kit_variants.py`).

Proves rapid AAA asset multiplication by taking 8 of SpaceGame's highest-detail
Tier-1 `micro_kit.py` subcomponents and applying REAL procedural geometry
modifications + partial sub-mesh cross-kitbashing to generate 4 radically
distinct Cultural / Architectural Variants of EACH (`8 x 4 = 32` brand-new
hyper-detailed variant parts):

  1. `core_luxury`      (Sleek Corporate / Core Capital):
     Swept white-ceramic aerodynamic fairings, recessed curved brushed-gold &
     titanium trim inlays, flush frameless architectural glass, indirect cyan /
     warm architectural light coves.
  2. `military_heavy`   (Fortified Heavy-Armor):
     Thick angled Explosive Reactive Armor (ERA) sloped skirts & wedge bricks,
     chamfered blast-shutter hoods, armored viewport visors, heavy tie-down lugs,
     reinforced steel louver cages, and tactical red/amber strobe beacons.
  3. `frontier_salvage` (Shanty / Outer-Rim Salvaged):
     Surgically strips/cuts open outer cladding via BMesh spatial excision to
     expose internal ribs & pipes, welds asymmetrical dented 3D corrugated rust
     scrap-metal patches & mismatched bolted repair plates, drapes sculpted 3D
     canvas sun-shade tarps, hangs Bezier power wires & weathered amber cage lanterns.
  4. `industrial_heavy` (Refinery / Mining Heavy-Duty):
     Directly cross-kitbashes partial sub-meshes of `mk_pipe_bundle_4m`,
     `mk_radiator_fin_bank`, `mk_switchgear_box`, and `mk_catwalk_grate_4m`
     onto the base part — adding pressurized manifolds, red shutoff valves,
     pressure gauges, yellow/black hazard bumper guards, glowing thermal exhaust
     louvers, and heavy welded lifting pad-eyes.

Imports and reuses `loc_kit.micro_kit` cleanly without modifying `micro_kit.py`.
Compatible with Blender 4.2+ and Blender 5.x (Cycles OptiX / GLB export).
"""

from __future__ import annotations

import json
import math
import os
import sys
from typing import Any, Callable

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

# 100% Opaque Nanite-safe Tier-3 semantic material palettes per culture (ZERO translucent glass!)
_MKV_T3_PALETTE_LUXURY: dict[str, str] = {
    "hull": "mkv_white_ceramic",
    "gunmetal": "mkv_dark_marble",
    "frame": "mk_steel_frame",
    "dark": "mk_steel_dark",
    "chrome": "mk_chrome",
    "brass": "mkv_brushed_gold",
    "copper": "mkv_brushed_gold",
    "rubber": "mk_upholstery",
    "fabric": "mk_upholstery",
    "wood": "mkv_white_ceramic",
    "concrete": "mkv_dark_marble",
    "grate": "mk_grate",
    "ceramic": "mkv_white_ceramic",
    "accent": "mkv_brushed_gold",
    "accent_red": "mk_accent_red",
    "accent_blue": "mk_accent_blue",
    "hazard": "mkv_brushed_gold",
    "emi_cyan": "mkv_emissive_teal",
    "emi_amber": "mk_emissive_amber",
    "emi_warm": "mk_emissive_warm",
    "emi_red": "mk_emissive_red",
    "emi_green": "mkv_emissive_teal",
    "ui_screen": "mk_ui_screen",
    "signage": "mk_signage_plate",
}

_MKV_T3_PALETTE_MILITARY: dict[str, str] = {
    **t3.MICRO_KIT_PALETTE,
    "hull": "mkv_olive_armor",
    "gunmetal": "mkv_blast_steel",
    "accent": "mkv_olive_armor",
    "emi_red": "mkv_emissive_strobe",
}

_MKV_T3_PALETTE_SALVAGE: dict[str, str] = {
    **t3.MICRO_KIT_PALETTE,
    "hull": "mkv_scrap_plate",
    "frame": "mkv_corrugated_rust",
    "wood": "mkv_wood_plank",
    "fabric": "mkv_tarp_ochre",
    "accent": "mkv_scrap_teal",
    "copper": "mkv_ind_pipe_orange",
    "emi_amber": "mkv_emissive_lantern",
    "emi_cyan": "mkv_emissive_lantern",
}

_MKV_T3_PALETTE_INDUSTRIAL: dict[str, str] = {
    **t3.MICRO_KIT_PALETTE,
    "hull": "mkv_ind_cast",
    "copper": "mkv_ind_pipe_orange",
    "accent": "mkv_ind_pipe_orange",
    "hazard": "mk_hazard_yellow",
}

VARIANTS_OUT_DIR = os.path.join(
    PROJECT, "SourceAssets", "generated", "loc_kit", "micro_kit_variants"
)

# ---------------------------------------------------------------------------
# 4 Cultural Variant Definitions & Extended Canonical Material Slots
# ---------------------------------------------------------------------------
CULTURES: list[str] = [
    "core_luxury",
    "military_heavy",
    "frontier_salvage",
    "industrial_heavy",
]

CULTURE_META: dict[str, dict[str, Any]] = {
    "core_luxury": {
        "label": "CORE LUXURY",
        "short": "LUXURY",
        "color": (120, 224, 255),
        "desc": "Swept white-ceramic fairings, brushed-gold inlays, frameless glass & indirect coves",
    },
    "military_heavy": {
        "label": "MILITARY HEAVY",
        "short": "MILITARY",
        "color": (184, 214, 132),
        "desc": "Angled ERA reactive armor skirts, blast-shutter hoods, louver cages & tactical strobes",
    },
    "frontier_salvage": {
        "label": "FRONTIER SALVAGE",
        "short": "SALVAGE",
        "color": (246, 162, 82),
        "desc": "Stripped cladding exposing ribs/pipes, corrugated rust patches, draped tarps & cage lanterns",
    },
    "industrial_heavy": {
        "label": "INDUSTRIAL HEAVY",
        "short": "INDUSTRIAL",
        "color": (250, 206, 68),
        "desc": "Kitbashed pipe manifolds, red shutoff valves, thermal radiators, hazard bumpers & pad-eyes",
    },
}

EXTRA_VARIANT_SLOTS: list[str] = [
    "mkv_white_ceramic",
    "mkv_brushed_gold",
    "mkv_dark_marble",
    "mkv_luxury_glass",
    "mkv_olive_armor",
    "mkv_blast_steel",
    "mkv_corrugated_rust",
    "mkv_scrap_plate",
    "mkv_scrap_teal",
    "mkv_tarp_ochre",
    "mkv_tarp_cream",
    "mkv_wood_plank",
    "mkv_ind_cast",
    "mkv_ind_pipe_orange",
    "mkv_emissive_teal",
    "mkv_emissive_lantern",
    "mkv_emissive_strobe",
    "mkv_obsidian_glaze",
]

VARIANT_SLOTS: list[str] = list(mk.MICRO_SLOTS) + EXTRA_VARIANT_SLOTS
VARIANT_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(VARIANT_SLOTS)}

BASE_PART_IDS: list[str] = [
    "mk_armor_panel_4m",
    "mk_ballistic_window_4m",
    "mk_int_bulkhead_frame",
    "mk_warren_truss_4m",
    "mk_maint_balcony_4m",
    "mk_int_tactical_console",
    "mk_floodlight_bank",
    "mk_comms_dish_assembly",
]

# ---------------------------------------------------------------------------
# Scanned PBR Material Factory for All 4 Cultures + Base Studio
# (ZERO diamond-plate bleed: `rusty_grate` ONLY on `mk_grate` walkway grating)
# ---------------------------------------------------------------------------
def build_variant_materials(culture: str = "studio") -> dict[str, bpy.types.Material]:
    """Builds and caches all 38 PBR materials (21 base + 17 variant) tuned for a culture."""
    base_theme_map = {
        "studio": "studio",
        "core_luxury": "megacity_vesper",
        "military_heavy": "military_sherman",
        "frontier_salvage": "military_sherman",
        "industrial_heavy": "refinery_industrial",
    }
    bt = base_theme_map.get(culture, "studio")

    # Fine-tune base climate/wealth/wear per culture for authentic cohesion
    theme_kw: dict[str, dict[str, Any]] = {
        "studio":           {"climate": "none", "climate_amount": 0.0,  "wealth": 0.78, "wear": 0.26},
        "core_luxury":      {"climate": "none", "climate_amount": 0.0,  "wealth": 0.96, "wear": 0.08},
        "military_heavy":   {"climate": "arid", "climate_amount": 0.22, "wealth": 0.62, "wear": 0.48},
        "frontier_salvage": {"climate": "arid", "climate_amount": 0.42, "wealth": 0.28, "wear": 0.74},
        "industrial_heavy": {"climate": "volcanic", "climate_amount": 0.28, "wealth": 0.44, "wear": 0.64},
    }
    kw = theme_kw.get(culture, theme_kw["studio"])
    mats = mk.build_theme_materials(bt, **kw)

    clim = kw["climate"]
    camt = kw["climate_amount"]
    wlth = kw["wealth"]
    wr = kw["wear"]
    pfx = f"MKV_{culture}"

    # Culture-tuned overrides on base slots so shared skeletons read authentically
    if culture == "core_luxury":
        mats["mk_armor_hull"] = pbr.get_layered_material(
            f"{pfx}_base_armor", "interior_plaster",
            tint=(0.91, 0.93, 0.96), climate="none", climate_amount=0.0,
            wealth=0.96, wear=0.06, uv_scale=0.65, triplanar=True,
            rough_bias=-0.26, metallic_override=0.14, bump_strength=0.12,
        )
        mats["mk_steel_frame"] = pbr.get_layered_material(
            f"{pfx}_base_frame", "brushed_titanium",
            tint=(0.74, 0.78, 0.84), climate="none", climate_amount=0.0,
            wealth=0.95, wear=0.08, uv_scale=0.80, triplanar=True,
            rough_bias=-0.16, metallic_override=0.84, bump_strength=0.18,
        )
        mats["mk_gunmetal"] = pbr.get_layered_material(
            f"{pfx}_base_gunmetal", "brushed_titanium",
            tint=(0.24, 0.28, 0.34), climate="none", climate_amount=0.0,
            wealth=0.95, wear=0.08, uv_scale=0.85, triplanar=True,
            rough_bias=-0.14, metallic_override=0.88, bump_strength=0.22,
        )
    elif culture == "military_heavy":
        mats["mk_armor_hull"] = pbr.get_layered_material(
            f"{pfx}_base_armor", "painted_steel",
            tint=(0.24, 0.34, 0.25), climate="arid", climate_amount=0.10,
            wealth=0.66, wear=0.44, uv_scale=0.58, triplanar=True,
            rough_bias=0.04, metallic_override=0.50, bump_strength=0.52,
        )
    elif culture == "frontier_salvage":
        mats["mk_armor_hull"] = pbr.get_layered_material(
            f"{pfx}_base_armor", "painted_steel",
            tint=(0.50, 0.44, 0.37), climate="arid", climate_amount=0.38,
            wealth=0.30, wear=0.72, uv_scale=0.55, triplanar=True,
            rough_bias=0.10, metallic_override=0.58, bump_strength=0.72,
        )
        mats["mk_steel_frame"] = pbr.get_layered_material(
            f"{pfx}_base_frame", "painted_steel",
            tint=(0.36, 0.30, 0.25), climate="arid", climate_amount=0.40,
            wealth=0.26, wear=0.76, uv_scale=0.60, triplanar=True,
            rough_bias=0.12, metallic_override=0.66, bump_strength=0.78,
        )
    elif culture == "industrial_heavy":
        mats["mk_armor_hull"] = pbr.get_layered_material(
            f"{pfx}_base_armor", "painted_steel",
            tint=(0.36, 0.37, 0.38), climate="volcanic", climate_amount=0.20,
            wealth=0.46, wear=0.62, uv_scale=0.58, triplanar=True,
            rough_bias=0.06, metallic_override=0.68, bump_strength=0.64,
        )
        mats["mk_hazard_yellow"] = pbr.get_layered_material(
            f"{pfx}_base_hazyel", "painted_steel",
            tint=(1.00, 0.72, 0.06), climate="volcanic", climate_amount=0.08,
            wealth=0.68, wear=0.42, uv_scale=0.80, triplanar=True,
            rough_bias=-0.06, metallic_override=0.14, bump_strength=0.35,
        )

    extra: dict[str, bpy.types.Material] = {
        # --- Core Luxury ---
        "mkv_white_ceramic": pbr.get_layered_material(
            f"{pfx}_white_ceramic", "interior_plaster",
            tint=(0.96, 0.97, 0.99), climate="none", climate_amount=0.0,
            wealth=0.98, wear=0.03, uv_scale=0.60, triplanar=True,
            rough_bias=-0.34, metallic_override=0.08, bump_strength=0.06,
        ),
        "mkv_brushed_gold": pbr.get_layered_material(
            f"{pfx}_brushed_gold", "brushed_titanium",
            tint=(0.95, 0.74, 0.32), climate="none", climate_amount=0.0,
            wealth=0.98, wear=0.04, uv_scale=0.95, triplanar=True,
            rough_bias=-0.24, metallic_override=0.96, bump_strength=0.14,
        ),
        "mkv_dark_marble": pbr.get_layered_material(
            f"{pfx}_dark_marble", "concrete_brutalist",
            tint=(0.11, 0.13, 0.16), climate="none", climate_amount=0.0,
            wealth=0.96, wear=0.06, uv_scale=0.55, triplanar=True,
            rough_bias=-0.34, metallic_override=0.12, bump_strength=0.14,
        ),
        "mkv_luxury_glass": pbr.get_layered_material(
            f"{pfx}_obsidian_anodized_legacy", "brushed_titanium",
            tint=(0.06, 0.14, 0.19), climate="none", climate_amount=0.0,
            wealth=0.98, wear=0.02, uv_scale=0.90, triplanar=True,
            rough_bias=-0.38, metallic_override=0.72, bump_strength=0.04,
        ),
        "mkv_obsidian_glaze": pbr.get_layered_material(
            f"{pfx}_obsidian_glaze", "brushed_titanium",
            tint=(0.05, 0.13, 0.18), climate="none", climate_amount=0.0,
            wealth=0.98, wear=0.02, uv_scale=0.90, triplanar=True,
            rough_bias=-0.38, metallic_override=0.74, bump_strength=0.04,
        ),
        # --- Military Heavy ---
        "mkv_olive_armor": pbr.get_layered_material(
            f"{pfx}_olive_armor", "painted_steel",
            tint=(0.22, 0.34, 0.23), climate=clim, climate_amount=min(0.10, camt * 0.30),
            wealth=max(0.58, wlth), wear=max(0.38, wr * 0.85), uv_scale=0.55, triplanar=True,
            rough_bias=0.04, metallic_override=0.46, bump_strength=0.54,
        ),
        "mkv_blast_steel": pbr.get_layered_material(
            f"{pfx}_blast_steel", "brushed_titanium",
            tint=(0.15, 0.18, 0.19), climate=clim, climate_amount=min(0.10, camt * 0.25),
            wealth=max(0.55, wlth), wear=max(0.42, wr * 0.90), uv_scale=0.72, triplanar=True,
            rough_bias=0.04, metallic_override=0.88, bump_strength=0.48,
        ),
        # --- Frontier Salvage ---
        "mkv_corrugated_rust": pbr.get_layered_material(
            f"{pfx}_corrugated_rust", "corrugated_rust",
            tint=(0.70, 0.40, 0.24), climate="arid", climate_amount=0.32,
            wealth=0.22, wear=0.80, uv_scale=0.85, triplanar=True,
            rough_bias=0.08, metallic_override=0.62, bump_strength=0.95,
        ),
        "mkv_scrap_plate": pbr.get_layered_material(
            f"{pfx}_scrap_plate", "painted_steel",
            tint=(0.64, 0.36, 0.20), climate="arid", climate_amount=0.35,
            wealth=0.24, wear=0.78, uv_scale=0.65, triplanar=True,
            rough_bias=0.10, metallic_override=0.58, bump_strength=0.76,
        ),
        "mkv_scrap_teal": pbr.get_layered_material(
            f"{pfx}_scrap_teal", "painted_steel",
            tint=(0.24, 0.48, 0.48), climate="arid", climate_amount=0.36,
            wealth=0.28, wear=0.76, uv_scale=0.68, triplanar=True,
            rough_bias=0.12, metallic_override=0.46, bump_strength=0.74,
        ),
        "mkv_tarp_ochre": pbr.get_layered_material(
            f"{pfx}_tarp_ochre", "canvas_tarp",
            tint=(0.76, 0.35, 0.16), climate="arid", climate_amount=0.24,
            wealth=0.34, wear=0.64, uv_scale=1.35, triplanar=True,
            rough_bias=0.18, metallic_override=0.0, bump_strength=0.72,
        ),
        "mkv_tarp_cream": pbr.get_layered_material(
            f"{pfx}_tarp_cream", "canvas_tarp",
            tint=(0.86, 0.78, 0.64), climate="arid", climate_amount=0.28,
            wealth=0.36, wear=0.60, uv_scale=1.35, triplanar=True,
            rough_bias=0.18, metallic_override=0.0, bump_strength=0.68,
        ),
        "mkv_wood_plank": pbr.get_layered_material(
            f"{pfx}_wood_plank", "weathered_wood",
            tint=(0.56, 0.40, 0.25), climate="arid", climate_amount=0.25,
            wealth=0.30, wear=0.68, uv_scale=0.95, triplanar=True,
            rough_bias=0.14, metallic_override=0.0, bump_strength=0.85,
        ),
        # --- Industrial Heavy ---
        "mkv_ind_cast": pbr.get_layered_material(
            f"{pfx}_ind_cast", "painted_steel",
            tint=(0.34, 0.34, 0.32), climate="volcanic", climate_amount=0.26,
            wealth=0.40, wear=0.66, uv_scale=0.62, triplanar=True,
            rough_bias=0.08, metallic_override=0.76, bump_strength=0.74,
        ),
        "mkv_ind_pipe_orange": pbr.get_layered_material(
            f"{pfx}_ind_pipe_orange", "painted_steel",
            tint=(0.88, 0.38, 0.09), climate="volcanic", climate_amount=0.20,
            wealth=0.52, wear=0.56, uv_scale=0.75, triplanar=True,
            rough_bias=-0.02, metallic_override=0.42, bump_strength=0.50,
        ),
        # --- Specialized Emissives ---
        "mkv_emissive_teal": pbr.get_emissive_material(f"{pfx}_emi_teal", (0.20, 0.94, 1.00), strength=8.5),
        "mkv_emissive_lantern": pbr.get_emissive_material(f"{pfx}_emi_lantern", (1.00, 0.54, 0.12), strength=11.5),
        "mkv_emissive_strobe": pbr.get_emissive_material(f"{pfx}_emi_strobe", (1.00, 0.14, 0.06), strength=13.5),
    }
    mats.update(extra)
    return mats


# ---------------------------------------------------------------------------
# `VariantBuilder(mk.MicroBuilder)`: Real BMesh Geometry Modification &
# Cross-Kitbashing Engine + Cultural Architectural Primitives
# ---------------------------------------------------------------------------
_BUCKET_DOWNGRADE = {
    "heavy": "plate",
    "plate": "mech",
    "mech": "fine",
    "fine": "fine",
    "smooth": "smooth",
    "raw": "raw",
}


def _in_box(pt: Vector, bmin: tuple[float, float, float], bmax: tuple[float, float, float]) -> bool:
    return (
        bmin[0] <= pt.x <= bmax[0]
        and bmin[1] <= pt.y <= bmax[1]
        and bmin[2] <= pt.z <= bmax[2]
    )


def _trs_matrix(
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> Matrix:
    if isinstance(scale, (int, float)):
        sx = sy = sz = float(scale)
    else:
        sx, sy, sz = float(scale[0]), float(scale[1]), float(scale[2])
    rx, ry, rz = (math.radians(a) for a in rot_deg)
    return (
        Matrix.Translation(Vector(loc))
        @ Euler((rx, ry, rz), "XYZ").to_matrix().to_4x4()
        @ Matrix.Diagonal((sx, sy, sz, 1.0))
    )


class VariantBuilder(mk.MicroBuilder):
    """Extends `MicroBuilder` with 38 material slots, spatial BMesh stripping,
    vertex denting, partial sub-mesh cross-kitbashing from any `micro_kit.py`
    builder, and bespoke geometric generators for all 4 SpaceGame cultures.
    """

    def _tag(self, faces, mat: str) -> None:
        idx = VARIANT_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    # -- Geometry Modification & Cross-Kitbash Operators --

    def include_part(
        self,
        builder_fn: Callable[[mk.MicroBuilder], None],
        *,
        loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
        keep_box: tuple[tuple[float, float, float], tuple[float, float, float]] | None = None,
        strip_boxes: list[tuple[tuple[float, float, float], tuple[float, float, float], set[str] | None]] | None = None,
        dent_boxes: list[tuple[tuple[float, float, float], tuple[float, float, float], float, int]] | None = None,
        mat_remap: dict[str, str] | None = None,
        downgrade_buckets: bool | None = None,
    ) -> None:
        """Builds a `micro_kit.py` base or donor part, surgically strips/clips/dents
        its BMesh geometry, remaps materials, transforms it, and merges it directly
        into this variant's bevel buckets + atlas quads!
        """
        tmp = VariantBuilder(f"{self.name}_inc")
        builder_fn(tmp)

        # 1. Partial sub-mesh clipping (keep ONLY faces inside keep_box)
        if keep_box is not None:
            kmin, kmax = keep_box
            for bname, bm in list(tmp.buckets.items()):
                del_faces = [f for f in bm.faces if not _in_box(f.calc_center_median(), kmin, kmax)]
                if del_faces:
                    bmesh.ops.delete(bm, geom=del_faces, context="FACES")
                    # Remove orphaned edges/verts
                    orphan_v = [v for v in bm.verts if not v.link_faces]
                    if orphan_v:
                        bmesh.ops.delete(bm, geom=orphan_v, context="VERTS")
            tmp.atlas_quads = [
                q for q in tmp.atlas_quads
                if _in_box(sum((Vector(p) for p in q[0]), Vector((0, 0, 0))) / len(q[0]), kmin, kmax)
            ]

        # 2. Surgical face stripping (e.g., peel off cladding plates, strip mullions/ladders)
        if strip_boxes:
            for smin, smax, allowed_mats in strip_boxes:
                allowed_idx = {VARIANT_SLOT_IDX[m] for m in allowed_mats} if allowed_mats else None
                for bname, bm in list(tmp.buckets.items()):
                    del_faces = []
                    for f in bm.faces:
                        if allowed_idx is not None and f.material_index not in allowed_idx:
                            continue
                        if _in_box(f.calc_center_median(), smin, smax):
                            del_faces.append(f)
                    if del_faces:
                        bmesh.ops.delete(bm, geom=del_faces, context="FACES")
                        orphan_v = [v for v in bm.verts if not v.link_faces]
                        if orphan_v:
                            bmesh.ops.delete(bm, geom=orphan_v, context="VERTS")
                if allowed_mats is None or ("mk_ui_screen" in allowed_mats or "mk_signage_plate" in allowed_mats):
                    tmp.atlas_quads = [
                        q for q in tmp.atlas_quads
                        if not _in_box(sum((Vector(p) for p in q[0]), Vector((0, 0, 0))) / len(q[0]), smin, smax)
                    ]

        # 3. Deterministic salvage denting / warping
        if dent_boxes:
            for dmin, dmax, amp, seed in dent_boxes:
                for bm in tmp.buckets.values():
                    for v in bm.verts:
                        if _in_box(v.co, dmin, dmax):
                            p = v.co
                            w = math.sin(p.x * 3.7 + seed) * math.cos(p.z * 4.3 + seed * 1.7)
                            w2 = math.sin((p.x + p.z) * 6.1 + seed * 0.5)
                            v.co.y += (w * 0.7 + w2 * 0.3) * amp
                            v.co.x += math.sin(p.z * 5.2 + seed) * amp * 0.28
                            v.co.z += math.cos(p.x * 4.8 + seed) * amp * 0.25

        # 4. Material slot remapping
        idx_remap: dict[int, int] = {}
        if mat_remap:
            for k, v in mat_remap.items():
                if k in VARIANT_SLOT_IDX and v in VARIANT_SLOT_IDX:
                    idx_remap[VARIANT_SLOT_IDX[k]] = VARIANT_SLOT_IDX[v]

        # 5. Transform & merge BMesh buckets + atlas quads
        m_local = _trs_matrix(loc, rot_deg, scale)
        m_full = self.xform @ m_local
        min_scale = min(scale) if isinstance(scale, tuple) else float(scale)
        do_downgrade = (min_scale < 0.72) if downgrade_buckets is None else downgrade_buckets

        for bname, bm_src in tmp.buckets.items():
            if len(bm_src.verts) == 0:
                bm_src.free()
                continue
            dst_bucket = _BUCKET_DOWNGRADE[bname] if do_downgrade else bname
            bm_dst = self._bm(dst_bucket)
            vmap: dict[bmesh.types.BMVert, bmesh.types.BMVert] = {}
            for v in bm_src.verts:
                vmap[v] = bm_dst.verts.new(m_full @ v.co)
            for f in bm_src.faces:
                try:
                    nf = bm_dst.faces.new([vmap[v] for v in f.verts])
                    nf.material_index = idx_remap.get(f.material_index, f.material_index)
                except ValueError:
                    pass
            bm_src.free()
        tmp.buckets.clear()

        for pts, mat, uv_rect in tmp.atlas_quads:
            new_pts = [tuple(m_full @ Vector(p)) for p in pts]
            new_mat = mat_remap.get(mat, mat) if mat_remap else mat
            self.atlas_quads.append((new_pts, new_mat, uv_rect))
        tmp.atlas_quads.clear()

    # -- Culture-Specific High-Craft Procedural Geometry Primitives --

    def reactive_armor_brick(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        tilt_x_deg: float = 18.0,
        mat: str = "mkv_olive_armor",
        frame_mat: str = "mkv_blast_steel",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Thick angled Explosive Reactive Armor (ERA) tile brick with steel standoff frame & mounting bolts."""
        sx, sy, sz = size
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat_local(rot))
        # Steel standoff mounting shoe on rear (+Y)
        self.box((0.0, sy * 0.38, 0.0), (sx * 0.88, sy * 0.36, sz * 0.82), frame_mat, bucket="mech")
        # Angled wedge ERA armor block protruding toward -Y
        tx = math.radians(tilt_x_deg)
        self.push_xform(Matrix.Rotation(tx, 4, "X"))
        self.chamfer_box((0.0, -sy * 0.14, 0.0), (sx, sy * 0.72, sz), cut=min(0.04, sx * 0.08, sz * 0.14),
                         mat=mat, bucket="plate", axis="Y")
        # Recessed front tactical ID bevel rib + 4 countersunk corner hex retention bolts
        self.box((0.0, -sy * 0.50, 0.0), (sx * 0.68, 0.025, sz * 0.24), frame_mat, bucket="fine")
        for bx in (-sx * 0.36, sx * 0.36):
            for bz in (-sz * 0.32, sz * 0.32):
                self.hex_bolt((bx, -sy * 0.505, bz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.015, mat="mk_chrome")
        self.pop_xform()
        self.pop_xform()

    def tactical_strobe(
        self,
        center: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float = 1.0,
        glow_mat: str = "mkv_emissive_strobe",
    ) -> None:
        """Armored military strobe beacon with bolted base collar & protective steel roll-cage hoops."""
        s = float(scale)
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat_local(rot) @ Matrix.Diagonal((s, s, s, 1.0)))
        self.chamfer_box((0.0, 0.0, 0.025), (0.18, 0.18, 0.05), cut=0.03, mat="mkv_blast_steel", bucket="mech")
        self.cylinder((0.0, 0.0, 0.075), 0.068, 0.055, "mk_gunmetal", segs=16, bucket="fine")
        self.cylinder((0.0, 0.0, 0.145), 0.052, 0.10, glow_mat, segs=16, bucket="raw", r_top=0.040)
        self.sphere((0.0, 0.0, 0.195), 0.040, glow_mat, u_segs=14, v_segs=10, bucket="raw")
        # Protective dual crossed steel roll-cage bars over beacon dome
        for rz in (0.0, math.pi * 0.5):
            pts = [
                Vector((math.cos(a) * 0.078 * math.cos(rz), math.cos(a) * 0.078 * math.sin(rz), 0.08 + math.sin(a) * 0.155))
                for a in [math.pi * i / 10.0 for i in range(11)]
            ]
            self.sweep_polyline(pts, radius=0.008, ring_segs=8, mat="mkv_blast_steel", bucket="smooth")
        self.pop_xform()

    def corrugated_sheet(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        amp: float = 0.026,
        ridges: int = 9,
        thick: float = 0.016,
        mat: str = "mkv_corrugated_rust",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        warp: float = 0.016,
        bolts: bool = True,
        horizontal: bool = False,
    ) -> None:
        """True 3D sinusoidal corrugated scrap-metal sheet with bent corners & bolted fasteners!"""
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat_local(rot))
        bm = self._bm("fine")
        nx = max(12, ridges * 4)
        nz = 6
        front_g = []
        back_g = []
        for iz in range(nz + 1):
            tz = iz / nz
            z = (tz - 0.5) * height
            row_f, row_b = [], []
            for ix in range(nx + 1):
                tx = ix / nx
                x = (tx - 0.5) * width
                phase = (tz if horizontal else tx) * ridges * 2.0 * math.pi
                corrug = math.sin(phase) * amp
                corner_curl = warp * ((2.0 * tx - 1.0) ** 2) * ((2.0 * tz - 1.0) ** 2)
                yf = -thick * 0.5 + corrug - corner_curl
                yb = +thick * 0.5 + corrug - corner_curl
                row_f.append(bm.verts.new(m @ Vector((x, yf, z))))
                row_b.append(bm.verts.new(m @ Vector((x, yb, z))))
            front_g.append(row_f)
            back_g.append(row_b)

        faces = []
        for iz in range(nz):
            for ix in range(nx):
                try:
                    faces.append(bm.faces.new([front_g[iz][ix], front_g[iz][ix + 1], front_g[iz + 1][ix + 1], front_g[iz + 1][ix]]))
                    faces.append(bm.faces.new([back_g[iz][ix], back_g[iz + 1][ix], back_g[iz + 1][ix + 1], back_g[iz][ix + 1]]))
                except ValueError:
                    pass
        # Perimeter thickness closure
        for ix in range(nx):
            for ri, fl in ((0, False), (nz, True)):
                quad = [front_g[ri][ix], back_g[ri][ix], back_g[ri][ix + 1], front_g[ri][ix + 1]]
                try:
                    faces.append(bm.faces.new(quad if not fl else list(reversed(quad))))
                except ValueError:
                    pass
        for iz in range(nz):
            for ci, fl in ((0, True), (nx, False)):
                quad = [front_g[iz][ci], back_g[iz][ci], back_g[iz + 1][ci], front_g[iz + 1][ci]]
                try:
                    faces.append(bm.faces.new(quad if not fl else list(reversed(quad))))
                except ValueError:
                    pass
        self._tag(faces, mat)

        if bolts:
            self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat_local(rot))
            for bx in (-width * 0.42, 0.0, width * 0.42):
                for bz in (-height * 0.40, height * 0.40):
                    self.hex_bolt((bx, -amp - 0.015, bz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.015, mat="mk_gunmetal")
            self.pop_xform()

    def draped_tarp(
        self,
        p00: tuple[float, float, float],
        p10: tuple[float, float, float],
        p11: tuple[float, float, float],
        p01: tuple[float, float, float],
        sag: float = 0.16,
        folds: int = 5,
        fold_amp: float = 0.028,
        thick: float = 0.016,
        mat: str = "mkv_tarp_ochre",
        nx: int = 14,
        ny: int = 10,
        grommets: bool = True,
    ) -> None:
        """Sculpted 3D double-sided draped canvas sun-shade tarp with catenary sag, organic cloth folds & corner grommets."""
        v00, v10, v11, v01 = Vector(p00), Vector(p10), Vector(p11), Vector(p01)
        bm = self._bm("smooth")
        top_g, bot_g = [], []
        for iy in range(ny + 1):
            v = iy / ny
            row_t, row_b = [], []
            for ix in range(nx + 1):
                u = ix / nx
                base = v00.lerp(v10, u).lerp(v01.lerp(v11, u), v)
                # Natural gravity catenary sag (deepest in middle, anchored at corners!)
                cat = math.sin(u * math.pi) * math.sin(v * math.pi) * sag
                # Secondary edge flutter/drape along front lip (v=1)
                lip_drape = (v ** 2) * (0.045 * math.sin(u * folds * math.pi) + 0.03 * math.sin(u * math.pi))
                fold = math.sin(u * folds * math.pi + v * 1.4) * fold_amp * (0.25 + 0.75 * v)
                p = base + Vector((0.0, 0.0, -cat - lip_drape + fold))
                row_t.append(bm.verts.new(self.xform @ (p + Vector((0.0, 0.0, thick * 0.5)))))
                row_b.append(bm.verts.new(self.xform @ (p - Vector((0.0, 0.0, thick * 0.5)))))
            top_g.append(row_t)
            bot_g.append(row_b)

        faces = []
        for iy in range(ny):
            for ix in range(nx):
                try:
                    faces.append(bm.faces.new([top_g[iy][ix], top_g[iy][ix + 1], top_g[iy + 1][ix + 1], top_g[iy + 1][ix]]))
                    faces.append(bm.faces.new([bot_g[iy][ix], bot_g[iy + 1][ix], bot_g[iy + 1][ix + 1], bot_g[iy][ix + 1]]))
                except ValueError:
                    pass
        # Stitched hem edges
        for ix in range(nx):
            for ri, fl in ((0, False), (ny, True)):
                quad = [bot_g[ri][ix], bot_g[ri][ix + 1], top_g[ri][ix + 1], top_g[ri][ix]]
                try:
                    faces.append(bm.faces.new(quad if not fl else list(reversed(quad))))
                except ValueError:
                    pass
        for iy in range(ny):
            for ci, fl in ((0, True), (nx, False)):
                quad = [bot_g[iy][ci], bot_g[iy + 1][ci], top_g[iy + 1][ci], top_g[iy][ci]]
                try:
                    faces.append(bm.faces.new(quad if not fl else list(reversed(quad))))
                except ValueError:
                    pass
        self._tag(faces, mat)

        if grommets:
            for c in (v00, v10, v11, v01):
                self.ring(tuple(c), 0.032, 0.016, 0.022, "mk_gunmetal", segs=12, bucket="fine")

    def cage_lantern(
        self,
        center: tuple[float, float, float],
        scale: float = 1.0,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        cord_top: tuple[float, float, float] | None = None,
    ) -> None:
        """Weathered frontier hanging amber cage lantern with dome hood, wire guard ribs & warm glowing bulb."""
        s = float(scale)
        if cord_top is not None:
            self.tube(cord_top, (center[0], center[1], center[2] + 0.16 * s), 0.008 * s, "mk_upholstery", segs=8, bucket="smooth")
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat_local(rot) @ Matrix.Diagonal((s, s, s, 1.0)))
        # Hanging hook ring + rusted metal dome shade
        self.ring((0.0, 0.0, 0.18), 0.032, 0.020, 0.014, "mk_gunmetal", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        self.cylinder((0.0, 0.0, 0.12), 0.15, 0.075, "mkv_corrugated_rust", segs=18, bucket="mech", r_top=0.055)
        # Warm glowing amber glass lantern bulb core
        self.cylinder((0.0, 0.0, -0.02), 0.068, 0.19, "mkv_emissive_lantern", segs=16, bucket="raw", r_top=0.058)
        self.sphere((0.0, 0.0, -0.11), 0.064, "mkv_emissive_lantern", u_segs=14, v_segs=10, bucket="raw")
        # Protective dark wire cage hoops & 4 vertical guard ribs
        for hz, rr in ((0.06, 0.095), (-0.03, 0.105), (-0.12, 0.088)):
            self.ring((0.0, 0.0, hz), rr, rr - 0.011, 0.012, "mk_gunmetal", segs=16, bucket="fine")
        for i in range(4):
            a = i * math.pi * 0.5 + math.pi * 0.25
            ca, sa = math.cos(a), math.sin(a)
            pts = [
                Vector((ca * 0.09, sa * 0.09, 0.09)),
                Vector((ca * 0.106, sa * 0.106, -0.03)),
                Vector((ca * 0.084, sa * 0.084, -0.13)),
                Vector((ca * 0.02, sa * 0.02, -0.18)),
            ]
            self.sweep_polyline(pts, radius=0.007, ring_segs=6, mat="mk_gunmetal", bucket="smooth")
        self.pop_xform()

    def lifting_padeye(
        self,
        center: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float = 1.0,
        mat: str = "mk_hazard_yellow",
    ) -> None:
        """Heavy welded industrial crane lifting pad-eye lug with doubler plate & reinforced shackle eye."""
        s = float(scale)
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat_local(rot) @ Matrix.Diagonal((s, s, s, 1.0)))
        self.chamfer_box((0.0, 0.0, 0.018), (0.24, 0.14, 0.036), cut=0.02, mat="mkv_ind_cast", bucket="mech")
        self.ring((0.0, 0.0, 0.12), 0.095, 0.048, 0.042, mat, segs=18, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
        self.box((0.0, 0.0, 0.058), (0.18, 0.042, 0.075), mat, bucket="mech")
        for sx in (-0.085, 0.085):
            self.hex_bolt((sx, 0.0, 0.04), radius=0.014, mat="mk_chrome")
        self.pop_xform()

    def hazard_bumper(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float = 0.042,
        segments: int = 7,
    ) -> None:
        """Tubular yellow/black alternating hazard-striped heavy industrial crash-guard bumper bar."""
        v0, v1 = Vector(p0), Vector(p1)
        for i in range(segments):
            t0 = i / segments
            t1 = (i + 1) / segments
            a = v0.lerp(v1, t0)
            b_pt = v0.lerp(v1, t1)
            mat = "mk_hazard_yellow" if (i % 2 == 0) else "mk_steel_dark"
            self.tube(tuple(a), tuple(b_pt), radius, mat, segs=14, bucket="smooth")
        for end in (p0, p1):
            self.sphere(end, radius * 1.15, "mk_gunmetal", u_segs=12, v_segs=8)

    def swept_ceramic_fin(
        self,
        center: tuple[float, float, float],
        height: float,
        depth: float,
        width: float = 0.18,
        mat: str = "mkv_white_ceramic",
        inlay_mat: str = "mkv_brushed_gold",
        glow_mat: str = "mkv_emissive_teal",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Sculpted curved aerodynamic corporate ceramic pilaster fin with brushed-gold edge & light slot."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat_local(rot))
        n_seg = 6
        for i in range(n_seg):
            t0, t1 = i / n_seg, (i + 1) / n_seg
            z0, z1 = (t0 - 0.5) * height, (t1 - 0.5) * height
            d0 = depth * (0.55 + 0.45 * math.sin(t0 * math.pi))
            d1 = depth * (0.55 + 0.45 * math.sin(t1 * math.pi))
            w0 = width * (0.72 + 0.28 * math.sin(t0 * math.pi))
            w1 = width * (0.72 + 0.28 * math.sin(t1 * math.pi))
            pts0 = [(-w0 * 0.5, 0.0), (w0 * 0.5, 0.0), (w0 * 0.34, -d0 * 0.72), (0.02, -d0), (-0.02, -d0), (-w0 * 0.34, -d0 * 0.72)]
            pts1 = [(-w1 * 0.5, 0.0), (w1 * 0.5, 0.0), (w1 * 0.34, -d1 * 0.72), (0.02, -d1), (-0.02, -d1), (-w1 * 0.34, -d1 * 0.72)]
            self.tapered_prism(pts0, pts1, z0, z1, mat=mat, bucket="plate")
        # Brushed-gold sleek spine rib + recessed indirect glow channel
        self.box((0.0, -depth * 0.94, 0.0), (0.028, 0.04, height * 0.84), inlay_mat, bucket="fine")
        self.box((0.0, -depth * 0.62, 0.0), (width * 0.92, 0.022, height * 0.76), glow_mat, bucket="raw")
        self.pop_xform()

    # -- Finalization Override (uses 38 VARIANT_SLOTS cleanly!) --

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for slot_name in VARIANT_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = mk.MICRO_BUCKETS[bucket]
        if b_width > 0.0 and b_segs > 0:
            bev = obj.modifiers.new("Bevel", "BEVEL")
            bev.width = b_width
            bev.segments = b_segs
            bev.limit_method = "ANGLE"
            bev.angle_limit = math.radians(angle_deg)
            bev.harden_normals = False
            bev.use_clamp_overlap = True

        dg = bpy.context.evaluated_depsgraph_get()
        eval_obj = obj.evaluated_get(dg)
        eval_mesh = bpy.data.meshes.new_from_object(eval_obj)
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)

        bm_uv = bmesh.new()
        bm_uv.from_mesh(eval_mesh)
        uv_layer = bm_uv.loops.layers.uv.verify()
        for f in bm_uv.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for lp in f.loops:
                co = lp.vert.co
                if az >= ax and az >= ay:
                    lp[uv_layer].uv = (co.x * 0.5, co.y * 0.5)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 0.5, co.z * 0.5)
                else:
                    lp[uv_layer].uv = (co.x * 0.5, co.z * 0.5)
        bm_uv.to_mesh(eval_mesh)
        bm_uv.free()

        eval_mesh.polygons.foreach_set("use_smooth", [True] * len(eval_mesh.polygons))
        sharp_deg = angle_deg if b_width == 0.0 else max(angle_deg, 42.0)
        if hasattr(eval_mesh, "set_sharp_from_angle"):
            eval_mesh.set_sharp_from_angle(angle=math.radians(sharp_deg))

        out_obj = bpy.data.objects.new(f"{self.name}_{bucket}", eval_mesh)
        bpy.context.scene.collection.objects.link(out_obj)

        if bucket not in ("raw", "smooth"):
            try:
                wn = out_obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
                wn.keep_sharp = True
                wn.weight = 65
                wn.mode = "FACE_AREA"
                bpy.ops.object.select_all(action="DESELECT")
                out_obj.select_set(True)
                bpy.context.view_layer.objects.active = out_obj
                bpy.ops.object.modifier_apply(modifier=wn.name)
            except Exception:
                pass
        return out_obj

    def _build_atlas_obj(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object | None:
        if not self.atlas_quads:
            return None
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.verify()
        for pts, mat, (u0, v0, u1, v1) in self.atlas_quads:
            vs = [bm.verts.new(Vector(p)) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = VARIANT_SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_atlas")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in VARIANT_SLOTS:
            mesh.materials.append(theme_mats[slot_name])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finish(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        bucket_objs: list[bpy.types.Object] = []
        for bucket in sorted(self.buckets.keys()):
            bm = self.buckets[bucket]
            if len(bm.verts) == 0:
                bm.free()
                continue
            bucket_objs.append(self._build_bucket_obj(bucket, bm, theme_mats))
        self.buckets.clear()

        atlas_obj = self._build_atlas_obj(theme_mats)
        if atlas_obj is not None:
            bucket_objs.append(atlas_obj)

        if not bucket_objs:
            raise RuntimeError(f"VariantBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        orig_mat_indices = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_mat_indices)
        used_indices = sorted(set(orig_mat_indices))
        remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
        slot_keys = [VARIANT_SLOTS[i] for i in used_indices]

        mesh.materials.clear()
        for sk in slot_keys:
            mesh.materials.append(theme_mats[sk])
        mesh.polygons.foreach_set("material_index", [remap[i] for i in orig_mat_indices])
        mesh["mk_slot_keys"] = json.dumps(slot_keys)

        old_same = bpy.data.meshes.get(self.name)
        if old_same is not None and old_same != mesh:
            old_same.name = f"{self.name}_old"
        mesh.name = self.name
        mesh.use_fake_user = True
        mesh.calc_loop_triangles()

        bpy.data.objects.remove(joined, do_unlink=True)
        return mesh


def _rot_mat_local(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


# ===========================================================================
# SHARED MATERIAL REMAP PRESETS (used when modifying base micro_kit skeletons)
# ===========================================================================
REMAP_LUXURY = {
    "mk_armor_hull": "mkv_white_ceramic",
    "mk_accent_paint": "mkv_brushed_gold",
    "mk_hazard_yellow": "mkv_brushed_gold",
    "mk_glass": "mkv_obsidian_glaze",
    "mk_emissive_cyan": "mkv_emissive_teal",
}
REMAP_MILITARY = {
    "mk_armor_hull": "mkv_olive_armor",
    "mk_gunmetal": "mkv_blast_steel",
    "mk_accent_paint": "mkv_olive_armor",
    "mk_glass": "mkv_blast_steel",
}
REMAP_SALVAGE = {
    "mk_armor_hull": "mkv_scrap_plate",
    "mk_accent_paint": "mkv_scrap_teal",
    "mk_glass": "mk_steel_dark",
    "mk_emissive_cyan": "mkv_emissive_lantern",
}
REMAP_INDUSTRIAL = {
    "mk_armor_hull": "mkv_ind_cast",
    "mk_accent_paint": "mkv_ind_pipe_orange",
    "mk_glass": "mkv_ind_cast",
}


# ===========================================================================
# PART 1: `mk_armor_panel_4m` -> 4 RADICALLY DISTINCT VARIANTS
# ===========================================================================
def build_armor_panel_core_luxury(b: VariantBuilder) -> None:
    """Luxury Ceramic Wall (Tier-3): Swept white-ceramic aero fairings, curved gold trim inlays,
    recessed dark-anodized obsidian feature band, HVAC louver vents & precision rivet seams (ZERO glass!)."""
    # Keep structural chassis, strip bulky industrial front latch & raw bolts
    b.include_part(
        mk.build_mk_armor_panel_4m,
        strip_boxes=[((-1.80, -0.35, 0.25), (1.80, -0.135, 3.35), {"mk_gunmetal", "mk_hazard_yellow", "mk_accent_paint", "mk_chrome"})],
        mat_remap=REMAP_LUXURY,
    )
    # 3 sculpted swept white-ceramic horizontal aerodynamic fairing ribbons wrapping the facade!
    for cz, h, bulge in ((0.64, 0.86, 0.26), (1.82, 0.96, 0.30), (2.98, 0.86, 0.25)):
        prof_yz = [
            (-0.06, cz - h * 0.48), (-bulge * 0.65, cz - h * 0.44), (-bulge, cz - h * 0.16),
            (-bulge * 1.04, cz), (-bulge, cz + h * 0.16), (-bulge * 0.65, cz + h * 0.44), (-0.06, cz + h * 0.48),
        ]
        b.extrude_poly(prof_yz, 3.74, axis="X", center=(0.0, 0.0, 0.0), mat="mkv_white_ceramic", bucket="plate")
        b.chamfer_box((0.0, -bulge - 0.015, cz), (3.62, 0.045, 0.065), cut=0.012, mat="mkv_brushed_gold", bucket="fine", axis="X")
    # Recessed continuous warm & cyan indirect architectural light channels in the deep shadow seams!
    for lz, lmat in ((1.18, "mk_emissive_warm"), (2.42, "mkv_emissive_teal"), (0.16, "mk_emissive_warm"), (3.46, "mkv_emissive_teal")):
        b.box((0.0, -0.18, lz), (3.64, 0.06, 0.048), "mkv_dark_marble", bucket="mech")
        b.box((0.0, -0.215, lz), (3.54, 0.020, 0.024), lmat, bucket="raw")
    # Recessed dark-anodized obsidian feature band + chamfered brushed-gold mullions & backlit bezels (ZERO glass!)
    b.box((0.0, -0.305, 1.82), (2.36, 0.028, 0.62), "mkv_dark_marble", bucket="mech")
    b.box((0.0, -0.320, 1.82), (2.26, 0.016, 0.54), "mkv_obsidian_glaze", bucket="mech")
    for mx in (-0.75, 0.0, 0.75):
        b.chamfer_box((mx, -0.332, 1.82), (0.042, 0.028, 0.56), cut=0.008, mat="mkv_brushed_gold", bucket="fine")
    for sz in (-0.28, 0.28):
        b.box((0.0, -0.326, 1.82 + sz), (2.24, 0.014, 0.018), "mkv_emissive_teal", bucket="raw")
    for sx in (-1.24, 1.24):
        b.swept_ceramic_fin((sx, -0.06, 1.80), height=3.36, depth=0.36, width=0.16,
                            mat="mkv_white_ceramic", inlay_mat="mkv_brushed_gold", glow_mat="mkv_emissive_teal")

    # Wave 4B Tier-3 AAA Hard-Surface Sub-Assemblies (strictly within [-2.00..2.00, -0.42..0.21, 0.00..3.60])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_LUXURY)
    # 1. Architectural watershed coping drip trim crowning the upper ceramic lintel
    t3.add_architectural_coping_drip_trim(
        a, center=(0.0, -0.06, 3.54), length=3.86, width=0.34, height=0.095, joints=3,
        coping_mat="ceramic", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
    )
    # 2. Aerospace vertical rivet splice strips flanking left & right structural bays
    for sx in (-1.86, 1.86):
        t3.add_rivet_seam_strip(
            a, p0=(sx, -0.18, 0.22), p1=(sx, -0.18, 3.38),
            width=0.052, thick=0.010, pitch=0.14, up=(0.0, -1.0, 0.0),
            strip_mat="brass", groove_mat="dark", rivet_mat="chrome",
        )
    # 3. Recessed acoustic HVAC intake louver grilles on lower & upper bays
    for lz in (0.64, 2.98):
        t3.add_angled_louver_vent_grille(
            a, center=(0.0, -0.28, lz), width=1.68, height=0.42, depth=0.065,
            blade_count=7, angle_deg=26.0, frame_mat="gunmetal", blade_mat="brass", plenum_mat="dark",
        )
    # 4. Recessed hex-bolt maintenance access plates & compression latches on side wings
    for sx in (-1.58, 1.58):
        for pz in (0.64, 2.98):
            t3.add_recessed_hex_bolt_plate(
                a, center=(sx, -0.29, pz), width=0.36, height=0.28, thick=0.016, cols=2, rows=2,
                rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
        t3.add_compression_latch_handle(
            a, center=(sx, -0.30, 1.82), width=0.14, height=0.20, depth=0.036,
            housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
        )
    # 5. Recessed environmental keypad access terminal & rear NEMA junction box + thermal heatsink
    t3.add_keypad_access_terminal(
        a, center=(1.58, -0.30, 1.32), width=0.16, height=0.24, depth=0.042,
        housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_warm",
    )
    t3.add_cable_gland_junction_box(
        a, center=(-1.54, 0.14, 1.24), width=0.26, height=0.22, depth=0.085, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
    )
    t3.add_cooling_fin_heatsink_block(
        a, center=(0.0, 0.14, 1.82), width=0.84, depth=0.09, height=0.38, fin_count=16,
        rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
    )


def build_armor_panel_military_heavy(b: VariantBuilder) -> None:
    """Reactive-Armor Wall: Thick angled ERA armor skirts, blast buttresses, steel louver cages, lugs & strobe."""
    b.include_part(mk.build_mk_armor_panel_4m, mat_remap=REMAP_MILITARY)
    # 2 rows x 4 thick angled Explosive Reactive Armor (ERA) wedge bricks bolted across lower & mid wall!
    for rz, tilt in ((0.76, 20.0), (1.84, 15.0)):
        for cx in (-1.28, -0.43, 0.43, 1.28):
            b.reactive_armor_brick((cx, -0.26, rz), (0.76, 0.24, 0.78), tilt_x_deg=tilt,
                                   mat="mkv_olive_armor", frame_mat="mkv_blast_steel")
    # Heavy chamfered vertical blast-rib armor buttresses flanking left/right/center
    for bx in (-1.84, 0.0, 1.84):
        b.chamfer_box((bx, -0.22, 1.80), (0.24, 0.34, 3.36), cut=0.05, mat="mkv_blast_steel", bucket="heavy")
        b.bolt_row((bx, -0.395, 0.35), (bx, -0.395, 3.25), 7, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.018, mat="mk_chrome")
    # Armored overhanging blast brow hood + reinforced steel louver cages over upper vents
    b.chamfer_box((0.0, -0.26, 3.44), (3.98, 0.46, 0.26), cut=0.06, mat="mkv_olive_armor", bucket="heavy", axis="X")
    for cx in (-0.90, 0.90):
        b.chamfer_box((cx, -0.24, 2.88), (1.16, 0.16, 0.44), cut=0.03, mat="mkv_blast_steel", bucket="mech", axis="Y")
        for gx in (-0.42, -0.21, 0.0, 0.21, 0.42):
            b.tube((cx + gx, -0.33, 2.68), (cx + gx, -0.33, 3.08), 0.014, "mk_steel_frame", segs=8, bucket="smooth")
    # Heavy forged tie-down lugs + tactical red strobe beacon + military stencil
    for lx in (-1.45, 1.45):
        b.clevis_yoke((lx, -0.24, 0.16), rot=(math.pi * 0.5, 0.0, 0.0), width=0.26, depth=0.18, pin_r=0.032, mat="mkv_blast_steel")
    b.tactical_strobe((1.66, -0.34, 3.56), scale=1.05)
    b.atlas_quad((0.0, -0.402, 2.88), 0.96, 0.34, atlas="signage", region="restricted_access", facing="-Y")

    # Wave 6I Tier-3 Military Heavy Detailing (strictly within [-2.00..2.00, -0.50..0.21, 0.00..3.81])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_MILITARY)
    for sx in (-1.62, 1.62):
        t3.add_rivet_seam_strip(
            a, p0=(sx, -0.22, 0.28), p1=(sx, -0.22, 3.30),
            width=0.056, thick=0.012, pitch=0.14, up=(0.0, -1.0, 0.0),
            strip_mat="gunmetal", groove_mat="dark", rivet_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx, 0.14, 0.72), width=0.38, height=0.28, thick=0.016, cols=3, rows=2,
            rot=(math.pi * 0.5, 0.0, math.pi), plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
    for lx in (-0.90, 0.90):
        t3.add_angled_louver_vent_grille(
            a, center=(lx, -0.26, 2.88), width=1.04, height=0.36, depth=0.07,
            blade_count=6, angle_deg=30.0, frame_mat="gunmetal", blade_mat="hull", plenum_mat="dark",
        )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-1.56, -0.34, 2.38), width=0.28, height=0.22, depth=0.042, cols=4, rows=2,
        panel_mat="hull", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_red",
    )
    t3.add_compression_latch_handle(
        a, center=(1.56, -0.34, 2.38), width=0.15, height=0.22, depth=0.040,
        housing_mat="dark", paddle_mat="hazard", pin_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.14, 1.48), width=0.30, height=0.24, depth=0.085, glands_bottom=4, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_red",
    )
    t3.add_cooling_fin_heatsink_block(
        a, center=(0.0, 0.14, 2.52), width=0.92, depth=0.09, height=0.42, fin_count=16,
        rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
    )


def build_armor_panel_frontier_salvage(b: VariantBuilder) -> None:
    """Patched Salvage Wall: Strips outer cladding exposing internal ribs/pipes, corrugated rust patches, wires, tarp & lantern."""
    # Surgically strip lower-left and upper-right front armor sub-plates to reveal bare interior frame!
    b.include_part(
        mk.build_mk_armor_panel_4m,
        strip_boxes=[
            ((-1.75, -0.25, 0.22), (-0.06, -0.02, 2.38), {"mk_armor_hull", "mk_accent_paint", "mk_gunmetal"}),
            ((0.06, -0.25, 2.36), (1.75, -0.02, 3.38), {"mk_armor_hull", "mk_gunmetal"}),
        ],
        dent_boxes=[((-1.85, -0.30, 0.20), (1.85, 0.05, 3.40), 0.024, 11)],
        mat_remap=REMAP_SALVAGE,
    )
    # Exposed internal structural steel ribs & corroded coolant pipes visible inside the stripped cavities!
    for rx in (-1.48, -0.96, -0.44):
        b.box((rx, -0.02, 1.30), (0.065, 0.11, 2.15), "mk_steel_frame", bucket="mech")
    for pz, r, pm in ((0.65, 0.045, "mkv_corrugated_rust"), (1.10, 0.036, "mkv_scrap_teal"), (1.85, 0.042, "mk_accent_red")):
        b.tube((-1.76, -0.06, pz), (-0.08, -0.06, pz + 0.08), r, pm, segs=12, bucket="smooth")
    for rz in (2.56, 2.92, 3.22):
        b.tube((0.08, -0.05, rz), (1.74, -0.05, rz - 0.05), 0.034, "mkv_corrugated_rust", segs=10, bucket="smooth")

    # Welded asymmetrical dented 3D corrugated rust scrap-metal patches & mismatched teal repair plates!
    b.corrugated_sheet((-1.02, -0.16, 1.24), 1.34, 1.18, amp=0.028, ridges=9, mat="mkv_corrugated_rust",
                       rot=(0.04, 0.09, -0.05), warp=0.022)
    b.corrugated_sheet((0.94, -0.18, 2.74), 1.48, 0.88, amp=0.026, ridges=10, mat="mkv_corrugated_rust",
                       rot=(-0.03, -0.08, 0.04), warp=0.020, horizontal=True)
    # Mismatched bolted faded-teal scrap repair patch angled across lower-right
    b.chamfer_box((0.88, -0.19, 0.94), (1.32, 0.045, 0.86), cut=0.05, mat="mkv_scrap_teal", bucket="mech",
                  rot=(0.0, 0.06, 0.0), axis="Y")
    b.bolt_row((0.30, -0.22, 1.28), (1.46, -0.22, 1.24), 5, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.015, mat="mk_chrome")
    b.bolt_row((0.30, -0.22, 0.60), (1.46, -0.22, 0.56), 5, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.015, mat="mk_chrome")
    # Salvaged wood plank brace bolted diagonally across lower-left opening
    b.box((-0.92, -0.12, 0.42), (1.42, 0.045, 0.18), "mkv_wood_plank", bucket="mech", rot=(0.0, 0.14, 0.0))

    # Draped weathered canvas sun-shade tarp flap anchored over upper-left corner!
    b.draped_tarp((-1.92, -0.16, 3.44), (0.35, -0.16, 3.38), (0.28, -0.68, 2.72), (-1.86, -0.74, 2.66),
                  sag=0.14, folds=4, mat="mkv_tarp_ochre")
    # Hanging sagging Bezier power wires + weathered amber cage lantern dangling from rebar hook!
    b.bezier_hose((-1.78, -0.20, 2.95), (-0.75, -0.46, 1.95), (0.55, -0.44, 2.02), (1.76, -0.22, 2.86),
                  radius=0.018, segs=22, mat="mk_upholstery", clamp_mat="mkv_corrugated_rust", n_clamps=2)
    b.bezier_hose((-1.62, -0.18, 2.38), (-0.40, -0.34, 1.48), (0.72, -0.36, 1.56), (1.68, -0.20, 2.25),
                  radius=0.013, segs=20, mat="mkv_ind_pipe_orange", clamp_mat="mk_gunmetal", n_clamps=1)
    b.tube((1.42, -0.14, 2.35), (1.42, -0.54, 2.42), 0.018, "mk_steel_frame", segs=8, bucket="smooth")
    b.cage_lantern((1.42, -0.52, 2.04), scale=1.08, cord_top=(1.42, -0.52, 2.40))

    # Wave 6I Tier-3 Frontier Salvage Detailing (strictly within [-2.00..2.00, -0.77..0.21, 0.00..3.60])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_SALVAGE)
    t3.add_cable_gland_junction_box(
        a, center=(0.88, -0.24, 1.78), width=0.30, height=0.26, depth=0.09, glands_bottom=4, glands_side=2,
        box_mat="frame", lid_mat="accent", led_mat="emi_amber",
    )
    t3.add_braided_hose_loom(
        a, p0=(-1.62, -0.16, 1.62), p1=(-0.82, -0.36, 1.24), p2=(0.14, -0.34, 1.42), p3=(0.74, -0.22, 1.72),
        radius=0.016, strands=3, segs=20, ring_segs=10, n_clamps=3,
        hose_mat="rubber", braid_mat="frame", clamp_mat="gunmetal", accent_mat="copper",
    )
    t3.add_rotary_handwheel_valve(
        a, center=(-0.94, -0.14, 1.12), radius=0.11, spokes=5, stem_h=0.11,
        rot=(0.0, math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.24, -0.22, 1.80), width=0.28, height=0.22, depth=0.042, cols=4, rows=2,
        panel_mat="hull", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )
    t3.add_recessed_hex_bolt_plate(
        a, center=(-1.56, 0.14, 1.82), width=0.40, height=0.32, thick=0.016, cols=3, rows=2,
        rot=(math.pi * 0.5, 0.0, math.pi), plate_mat="frame", bolt_mat="chrome", recess_mat="dark",
    )
    t3.add_rivet_seam_strip(
        a, p0=(1.82, -0.20, 0.28), p1=(1.82, -0.20, 3.30),
        width=0.052, thick=0.010, pitch=0.15, up=(0.0, -1.0, 0.0),
        strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
    )


def build_armor_panel_industrial_heavy(b: VariantBuilder) -> None:
    """Pipe-Manifold Industrial Wall: Cross-kitbashes pipe bundle, radiator fin bank, switchgear box, hazard bumpers & pad-eyes."""
    b.include_part(mk.build_mk_armor_panel_4m, mat_remap=REMAP_INDUSTRIAL)
    # KITBASH 1: 3.6m pressurized slice of `mk_pipe_bundle_4m` (pipes, flanges, red shutoff valves, gauges & hose!)
    b.include_part(
        mk.build_mk_pipe_bundle_4m,
        loc=(0.0, -0.38, 1.12),
        scale=(0.92, 0.90, 0.90),
        keep_box=((-1.92, -0.80, -0.80), (1.92, 0.80, 0.80)),
        mat_remap={"mk_armor_hull": "mkv_ind_cast", "mk_accent_paint": "mkv_ind_pipe_orange"},
    )
    # KITBASH 2: Glowing thermal exhaust `mk_radiator_fin_bank` embedded into upper-right bay!
    b.include_part(
        mk.build_mk_radiator_fin_bank,
        loc=(0.82, -0.26, 2.02),
        scale=(0.56, 0.42, 0.56),
        mat_remap={"mk_armor_hull": "mkv_ind_cast"},
    )
    # KITBASH 3: Compact armored `mk_switchgear_box` bolted onto upper-left bay!
    b.include_part(
        mk.build_mk_switchgear_box,
        loc=(-1.12, -0.28, 1.98),
        scale=(0.72, 0.65, 0.72),
        mat_remap={"mk_armor_hull": "mkv_ind_cast"},
    )
    # Heavy yellow/black hazard bumper crash guards protecting the lower pipe manifold!
    b.hazard_bumper((-1.88, -0.68, 0.52), (1.88, -0.68, 0.52), radius=0.044, segments=9)
    for gx in (-1.82, 0.0, 1.82):
        b.tube((gx, -0.18, 0.52), (gx, -0.68, 0.52), 0.036, "mk_gunmetal", segs=10, bucket="smooth")
        b.tube((gx, -0.68, 0.06), (gx, -0.68, 0.52), 0.036, "mk_gunmetal", segs=10, bucket="smooth")
    # Heavy welded crane lifting pad-eyes on top rail
    for px in (-1.45, 1.45):
        b.lifting_padeye((px, -0.08, 3.60), scale=1.10)

    # Wave 6I Tier-3 Industrial Heavy Detailing (strictly within [-2.00..2.00, -0.73..0.21, 0.00..3.83])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_INDUSTRIAL)
    for vx in (-1.24, 1.24):
        t3.add_rotary_handwheel_valve(
            a, center=(vx, -0.44, 1.38), radius=0.13, spokes=5, stem_h=0.11,
            rot=(0.0, math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(0.0, -0.44, 1.72), pipe_r=0.062, bend_r=0.10, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(-1.54, -0.34, 1.54), pipe_r=0.048, bend_r=0.14, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(-0.18, -0.24, 2.82), width=0.34, height=0.28, depth=0.10, glands_bottom=4, glands_side=2,
        box_mat="frame", lid_mat="hull", led_mat="emi_amber",
    )
    t3.add_cooling_fin_heatsink_block(
        a, center=(0.0, 0.13, 1.92), width=1.12, depth=0.09, height=0.46, fin_count=18,
        rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
    )
    t3.add_machined_anchor_flange(
        a, center=(-1.82, -0.60, 0.0), outer_r=0.095, inner_r=0.045, height=0.045,
        bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_machined_anchor_flange(
        a, center=(1.82, -0.60, 0.0), outer_r=0.095, inner_r=0.045, height=0.045,
        bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )


# ===========================================================================
# PART 2: `mk_ballistic_window_4m` -> 4 RADICALLY DISTINCT VARIANTS
# ===========================================================================
def build_window_core_luxury(b: VariantBuilder) -> None:
    """Panoramic Atrium Window (Tier-3): Swept ceramic frame, opaque anodized obsidian recess,
    chamfered brushed-gold mullions, brow gussets, acoustic sill louvers & indirect coves (ZERO glass!)."""
    # Keep outer structural casing, strip central mullions, transom bars & industrial sill louvers
    b.include_part(
        mk.build_mk_ballistic_window_4m,
        strip_boxes=[
            ((-1.78, -0.45, 0.42), (1.78, 0.20, 2.25), {"mk_gunmetal", "mk_armor_hull", "mk_chrome", "mk_glass"}),
            ((-1.75, -0.42, 0.05), (1.75, -0.15, 0.34), {"mk_gunmetal", "mk_steel_dark"}),
        ],
        mat_remap=REMAP_LUXURY,
    )
    # Swept aerodynamic white-ceramic sculpted outer brow & curving sill fascia
    brow_prof = [(-0.08, 2.30), (-0.54, 2.38), (-0.64, 2.50), (-0.50, 2.66), (0.28, 2.64), (0.28, 2.30)]
    b.extrude_poly(brow_prof, 4.08, axis="X", center=(0.0, 0.0, 0.0), mat="mkv_white_ceramic", bucket="heavy")
    sill_prof = [(-0.08, 0.0), (-0.50, 0.04), (-0.56, 0.24), (-0.42, 0.38), (0.28, 0.38), (0.28, 0.0)]
    b.extrude_poly(sill_prof, 4.08, axis="X", center=(0.0, 0.0, 0.0), mat="mkv_white_ceramic", bucket="heavy")
    # Recessed brushed-gold curved horizontal trim inlays along brow & sill
    b.chamfer_box((0.0, -0.58, 2.48), (3.94, 0.055, 0.068), cut=0.015, mat="mkv_brushed_gold", bucket="fine", axis="X")
    b.chamfer_box((0.0, -0.52, 0.22), (3.94, 0.055, 0.062), cut=0.015, mat="mkv_brushed_gold", bucket="fine", axis="X")
    # Swept sculpted side ceramic pilasters with brushed-gold edge ribs
    for sx in (-1.86, 1.86):
        b.swept_ceramic_fin((sx, -0.12, 1.32), height=2.24, depth=0.44, width=0.22,
                            mat="mkv_white_ceramic", inlay_mat="mkv_brushed_gold", glow_mat="mkv_emissive_teal")
    # Recessed opaque dark-anodized obsidian architectural window cavity + chamfered brushed-gold mullions (ZERO glass!)
    b.box((0.0, -0.02, 1.34), (3.44, 0.048, 1.92), "mkv_dark_marble", bucket="mech")
    b.box((0.0, -0.06, 1.34), (3.36, 0.024, 1.86), "mkv_obsidian_glaze", bucket="mech")
    for mx in (-1.12, 0.0, 1.12):
        b.chamfer_box((mx, -0.09, 1.34), (0.056, 0.14, 1.90), cut=0.012, mat="mkv_brushed_gold", bucket="mech")
        b.box((mx, -0.16, 1.34), (0.016, 0.018, 1.84), "mkv_emissive_teal", bucket="raw")
    # Horizontal mid-transom architectural louver bar dividing upper clerestory & lower viewport bay
    b.chamfer_box((0.0, -0.10, 1.86), (3.42, 0.12, 0.058), cut=0.012, mat="mkv_dark_marble", bucket="mech", axis="X")
    b.box((0.0, -0.16, 1.86), (3.36, 0.018, 0.022), "mkv_brushed_gold", bucket="fine")
    # Recessed warm & teal indirect cove lighting under brow and above sill!
    b.box((0.0, -0.44, 2.30), (3.52, 0.035, 0.028), "mk_emissive_warm", bucket="raw")
    b.box((0.0, -0.38, 0.39), (3.52, 0.030, 0.024), "mkv_emissive_teal", bucket="raw")

    # Wave 4B Tier-3 AAA Hard-Surface Sub-Assemblies (strictly within [-2.04..2.04, -0.63..0.33, 0.00..2.66])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_LUXURY)
    # 1. Sloped watershed architectural coping drip trim along brow crest
    t3.add_architectural_coping_drip_trim(
        a, center=(0.0, -0.12, 2.60), length=3.92, width=0.52, height=0.095, joints=3,
        coping_mat="ceramic", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
    )
    # 2. Twin recessed angled acoustic HVAC intake louver vents along lower sill fascia
    for lx in (-0.98, 0.98):
        t3.add_angled_louver_vent_grille(
            a, center=(lx, -0.48, 0.20), width=1.12, height=0.22, depth=0.055,
            blade_count=5, angle_deg=24.0, frame_mat="gunmetal", blade_mat="brass", plenum_mat="dark",
        )
    # 3. 4 structural gusset bracket ribs supporting the cantilevered brow overhang
    for gx in (-1.54, -0.56, 0.56, 1.54):
        t3.add_gusset_bracket_rib(
            a, center=(gx, -0.18, 2.08), length=0.26, height=0.22, thick=0.024, flange_w=0.064,
            lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="ceramic", flange_mat="brass", bolt_mat="chrome",
        )
    # 4. Twin vertical aerospace rivet seam strips + recessed hex-bolt sill anchor plates
    for sx in (-1.86, 1.86):
        t3.add_rivet_seam_strip(
            a, p0=(sx, -0.34, 0.42), p1=(sx, -0.34, 2.26),
            width=0.048, thick=0.009, pitch=0.12, up=(0.0, -1.0, 0.0),
            strip_mat="brass", groove_mat="dark", rivet_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 0.92, -0.50, 0.20), width=0.28, height=0.20, thick=0.014, cols=2, rows=2,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_compression_latch_handle(
            a, center=(sx * 0.96, -0.22, 1.02), width=0.12, height=0.18, depth=0.032,
            housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
        )
    # 5. Environmental shade-control keypad terminal + twin upper cooling-fin diffusers + rear junction box
    t3.add_keypad_access_terminal(
        a, center=(1.70, -0.20, 1.44), width=0.14, height=0.22, depth=0.038,
        housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_warm",
    )
    for hx in (-0.82, 0.82):
        t3.add_cooling_fin_heatsink_block(
            a, center=(hx, 0.22, 2.42), width=0.58, depth=0.10, height=0.20, fin_count=12,
            rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
    t3.add_cable_gland_junction_box(
        a, center=(-1.52, 0.22, 0.92), width=0.24, height=0.20, depth=0.08, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
    )


def build_window_military_heavy(b: VariantBuilder) -> None:
    """Armored Pillbox Visor Window: Massive cantilevered blast visor hood, ERA cheek skirts, blast-slit slats & strobes."""
    b.include_part(mk.build_mk_ballistic_window_4m, mat_remap=REMAP_MILITARY)
    # Massive overhanging sloped ballistic pillbox visor brow hood projecting -0.78m!
    visor_prof = [(-0.22, 2.58), (-0.86, 2.38), (-0.90, 2.12), (-0.72, 2.02), (-0.28, 2.26), (-0.22, 2.26)]
    b.extrude_poly(visor_prof, 4.10, axis="X", center=(0.0, 0.0, 0.0), mat="mkv_olive_armor", bucket="heavy")
    b.bolt_row((-1.82, -0.89, 2.25), (1.82, -0.89, 2.25), 9, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.018, mat="mk_chrome")
    # Heavy horizontal armored blast-shutter visor slats narrowing viewport to a fortified firing slit!
    for sz in (1.78, 1.98, 0.64):
        b.chamfer_box((0.0, -0.30, sz), (3.56, 0.18, 0.22), cut=0.035, mat="mkv_blast_steel", bucket="plate", axis="X")
        b.bolt_row((-1.62, -0.40, sz), (1.62, -0.40, sz), 7, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.014, mat="mk_chrome")
    # Angled ERA reactive armor cheek shields on left & right jambs + solid sill armor skirt
    b.chamfer_box((0.0, -0.26, 0.22), (3.88, 0.32, 0.36), cut=0.04, mat="mkv_blast_steel", bucket="heavy", axis="X")
    for sx in (-1.84, 1.84):
        b.reactive_armor_brick((sx, -0.36, 1.32), (0.42, 0.22, 1.56), tilt_x_deg=0.0,
                               mat="mkv_olive_armor", frame_mat="mkv_blast_steel", rot=(0.0, 0.0, sx * 0.14))
    for cx in (-1.18, 0.0, 1.18):
        b.reactive_armor_brick((cx, -0.38, 0.24), (1.06, 0.20, 0.34), tilt_x_deg=20.0,
                               mat="mkv_olive_armor", frame_mat="mkv_blast_steel")
        # Protective steel louver cage bars across the firing slit
        b.tube((cx - 0.35, -0.36, 0.72), (cx - 0.35, -0.36, 1.72), 0.016, "mkv_blast_steel", segs=8, bucket="smooth")
        b.tube((cx + 0.35, -0.36, 0.72), (cx + 0.35, -0.36, 1.72), 0.016, "mkv_blast_steel", segs=8, bucket="smooth")
    # Twin top tactical strobes + heavy tie-down lugs on sill corners
    for sx in (-1.68, 1.68):
        b.tactical_strobe((sx, -0.52, 2.58), scale=0.95)
        b.clevis_yoke((sx, -0.42, 0.22), rot=(math.pi * 0.5, 0.0, 0.0), width=0.22, depth=0.16, pin_r=0.028, mat="mkv_blast_steel")

    # Wave 6I Tier-3 Military Heavy Detailing (strictly within [-2.06..2.06, -0.90..0.32, 0.00..2.81])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_MILITARY)
    for gx in (-1.52, -0.52, 0.52, 1.52):
        t3.add_gusset_bracket_rib(
            a, center=(gx, -0.34, 2.08), length=0.32, height=0.24, thick=0.028, flange_w=0.072,
            lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="gunmetal", flange_mat="hull", bolt_mat="chrome",
        )
    t3.add_angled_louver_vent_grille(
        a, center=(0.0, -0.44, 0.22), width=1.12, height=0.22, depth=0.055,
        blade_count=5, angle_deg=30.0, frame_mat="gunmetal", blade_mat="hull", plenum_mat="dark",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-1.56, 0.22, 1.24), width=0.28, height=0.22, depth=0.042, cols=4, rows=2,
        rot=(0.0, 0.0, math.pi), panel_mat="hull", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_red",
    )
    t3.add_cable_gland_junction_box(
        a, center=(1.54, 0.22, 1.18), width=0.26, height=0.22, depth=0.08, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_red",
    )
    t3.add_recessed_hex_bolt_plate(
        a, center=(0.0, 0.23, 0.24), width=0.52, height=0.22, thick=0.016, cols=4, rows=2,
        rot=(math.pi * 0.5, 0.0, math.pi), plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
    )
    t3.add_rivet_seam_strip(
        a, p0=(-1.84, -0.82, 2.24), p1=(1.84, -0.82, 2.24),
        width=0.046, thick=0.010, pitch=0.16, up=(0.0, -1.0, 0.0),
        strip_mat="gunmetal", groove_mat="dark", rivet_mat="chrome",
    )


def build_window_frontier_salvage(b: VariantBuilder) -> None:
    """Shutter+Tarp Frontier Window: Strips right panel, boards w/ corrugated rust, propped shutter, draped awning tarp & lanterns."""
    # Strip right viewport pane & right mullion to make room for boarded scrap-metal patching!
    b.include_part(
        mk.build_mk_ballistic_window_4m,
        strip_boxes=[((0.05, -0.25, 0.45), (1.85, 0.25, 2.25), {"mk_gunmetal", "mk_armor_hull", "mk_steel_dark"})],
        dent_boxes=[((-1.90, -0.42, 0.0), (1.90, 0.10, 0.44), 0.025, 23)],
        mat_remap=REMAP_SALVAGE,
    )
    # Boarded-up right half: mismatched corrugated rust sheets + salvaged timber plank braces!
    b.corrugated_sheet((0.92, -0.18, 1.38), 1.74, 1.72, amp=0.028, ridges=11, mat="mkv_corrugated_rust",
                       rot=(0.03, -0.05, 0.02), warp=0.024)
    b.box((0.92, -0.26, 1.75), (1.82, 0.045, 0.16), "mkv_wood_plank", bucket="mech", rot=(0.0, 0.09, 0.0))
    b.box((0.92, -0.26, 0.92), (1.82, 0.045, 0.16), "mkv_wood_plank", bucket="mech", rot=(0.0, -0.07, 0.0))
    # Propped-open hinged salvaged corrugated storm shutter over left half (tilted up 48 deg!)
    b.corrugated_sheet((-0.92, -0.78, 2.24), 1.76, 1.05, amp=0.024, ridges=10, mat="mkv_scrap_teal",
                       rot=(math.radians(52), 0.0, 0.0), warp=0.014, horizontal=True)
    for sx in (-1.62, -0.22):
        b.tube((sx, -0.32, 0.56), (sx, -1.10, 1.90), 0.020, "mk_steel_frame", segs=8, bucket="smooth")  # prop sticks!

    # Wide sculpted 3D draped burnt-ochre canvas sun-shade awning tarp overhanging the entire window!
    b.draped_tarp((-2.02, -0.32, 2.54), (2.02, -0.32, 2.54), (1.94, -1.42, 2.12), (-1.96, -1.42, 2.08),
                  sag=0.15, folds=6, mat="mkv_tarp_ochre")
    for px in (-1.94, 1.94):
        b.tube((px, -0.26, 1.45), (px, -1.42, 2.10), 0.024, "mkv_corrugated_rust", segs=10, bucket="smooth")
        b.tube((px, -1.42, 2.10), (px, -0.32, 0.34), 0.010, "mk_upholstery", segs=6, bucket="smooth")  # guy rope
    # Hanging Bezier power wires + 2 warm amber cage lanterns glowing beneath the awning!
    b.bezier_hose((-1.84, -0.40, 2.30), (-0.65, -0.76, 1.74), (0.65, -0.72, 1.82), (1.84, -0.40, 2.34),
                  radius=0.016, segs=22, mat="mk_upholstery", clamp_mat="mk_gunmetal", n_clamps=2)
    b.cage_lantern((-1.15, -0.96, 1.78), scale=1.05, cord_top=(-1.15, -0.96, 2.22))
    b.cage_lantern((1.12, -0.98, 1.80), scale=1.02, cord_top=(1.12, -0.98, 2.24))

    # Wave 6I Tier-3 Frontier Salvage Detailing (strictly within [-2.05..2.05, -1.45..0.32, 0.00..2.60])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_SALVAGE)
    for hx in (-1.52, -0.32):
        t3.add_hinge_knuckle_pin(
            a, center=(hx, -0.34, 2.28), length=0.22, leaf_w=0.075, leaf_t=0.014,
            knuckle_r=0.018, knuckles=5, rot=(0.0, math.pi * 0.5, 0.0),
            mat="frame", pin_mat="chrome", dark_mat="dark",
        )
    t3.add_cable_gland_junction_box(
        a, center=(1.68, -0.34, 0.88), width=0.26, height=0.22, depth=0.085, glands_bottom=3, glands_side=1,
        box_mat="frame", lid_mat="accent", led_mat="emi_amber",
    )
    t3.add_braided_hose_loom(
        a, p0=(1.62, -0.36, 0.78), p1=(1.02, -0.46, 0.34), p2=(-0.42, -0.44, 0.28), p3=(-1.58, -0.34, 0.52),
        radius=0.014, strands=2, segs=20, ring_segs=10, n_clamps=3,
        hose_mat="rubber", braid_mat="frame", clamp_mat="gunmetal", accent_mat="copper",
    )
    t3.add_recessed_hex_bolt_plate(
        a, center=(0.92, -0.24, 0.22), width=0.44, height=0.20, thick=0.014, cols=3, rows=2,
        rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="frame", bolt_mat="chrome", recess_mat="dark",
    )
    t3.add_compression_latch_handle(
        a, center=(0.18, -0.26, 1.32), width=0.14, height=0.20, depth=0.036,
        housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )
    t3.add_angled_louver_vent_grille(
        a, center=(-0.92, -0.34, 0.22), width=0.96, height=0.20, depth=0.05,
        blade_count=4, angle_deg=26.0, frame_mat="frame", blade_mat="hull", plenum_mat="dark",
    )


def build_window_industrial_heavy(b: VariantBuilder) -> None:
    """Caged Thermal-Monitor Window: Heavy guard cage, kitbashed overhead pipe manifold, radiator sill & switchgear monitor."""
    b.include_part(mk.build_mk_ballistic_window_4m, mat_remap=REMAP_INDUSTRIAL)
    # Heavy welded impact-guard protective steel mesh cage spanning the entire window face!
    for gx in (-1.56, -1.18, -0.78, -0.38, 0.0, 0.38, 0.78, 1.18, 1.56):
        b.tube((gx, -0.34, 0.42), (gx, -0.34, 2.28), 0.015, "mkv_ind_cast", segs=8, bucket="smooth")
    for gz in (0.76, 1.32, 1.88):
        b.tube((-1.72, -0.34, gz), (1.72, -0.34, gz), 0.018, "mk_steel_frame", segs=10, bucket="smooth")
    # KITBASH 1: Pressurized pipe manifold slice from `mk_pipe_bundle_4m` mounted right across the upper brow!
    b.include_part(
        mk.build_mk_pipe_bundle_4m,
        loc=(0.15, -0.44, 2.58),
        scale=(0.86, 0.74, 0.74),
        keep_box=((-1.90, -0.80, -0.80), (1.90, 0.80, 0.80)),
        mat_remap={"mk_armor_hull": "mkv_ind_cast", "mk_accent_paint": "mkv_ind_pipe_orange"},
    )
    # KITBASH 2: Glowing thermal exhaust `mk_radiator_fin_bank` mounted across the lower sill!
    b.include_part(
        mk.build_mk_radiator_fin_bank,
        loc=(0.35, -0.40, -0.02),
        scale=(0.74, 0.38, 0.24),
        mat_remap={"mk_armor_hull": "mkv_ind_cast"},
    )
    # KITBASH 3: Compact `mk_switchgear_box` thermal monitor junction bolted solidly to left jamb + UI screen!
    b.chamfer_box((-1.68, -0.26, 0.96), (0.64, 0.32, 1.10), cut=0.03, mat="mkv_ind_cast", bucket="mech")
    b.include_part(
        mk.build_mk_switchgear_box,
        loc=(-1.66, -0.38, 0.44),
        scale=(0.50, 0.54, 0.56),
        mat_remap={"mk_armor_hull": "mkv_ind_cast"},
    )
    b.chamfer_box((-1.66, -0.54, 1.18), (0.48, 0.05, 0.36), cut=0.02, mat="mk_gunmetal", bucket="fine", axis="Y")
    b.atlas_quad((-1.66, -0.57, 1.18), 0.42, 0.30, atlas="ui", region="ore_refinery", facing="-Y")
    # Heavy yellow/black hazard bumper guard bar along sill + lifting pad-eyes on brow
    b.hazard_bumper((-1.94, -0.62, 0.22), (1.94, -0.62, 0.22), radius=0.042, segments=9)
    for gx in (-1.88, 0.0, 1.88):
        b.tube((gx, -0.26, 0.22), (gx, -0.62, 0.22), 0.032, "mk_gunmetal", segs=8, bucket="smooth")
    for px in (-1.52, 1.52):
        b.lifting_padeye((px, -0.18, 2.74), scale=1.0)

    # Wave 6I Tier-3 Industrial Heavy Detailing (strictly within [-2.04..2.00, -0.73..0.32, -0.02..2.95])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_INDUSTRIAL)
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(1.58, -0.38, 1.62), pipe_r=0.055, bend_r=0.10, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_rotary_handwheel_valve(
        a, center=(1.58, -0.44, 1.12), radius=0.11, spokes=5, stem_h=0.11,
        rot=(0.0, math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(1.60, 0.22, 1.14), width=0.28, height=0.22, depth=0.085, glands_bottom=4, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="hull", led_mat="emi_amber",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-1.66, -0.54, 1.54), width=0.34, height=0.22, depth=0.042, cols=4, rows=2,
        panel_mat="hull", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )
    t3.add_cooling_fin_heatsink_block(
        a, center=(0.0, 0.22, 2.42), width=0.96, depth=0.09, height=0.24, fin_count=16,
        rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
    )
    t3.add_recessed_hex_bolt_plate(
        a, center=(0.0, 0.23, 0.22), width=0.52, height=0.20, thick=0.016, cols=4, rows=2,
        rot=(math.pi * 0.5, 0.0, math.pi), plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
    )


# ===========================================================================
# PART 3: `mk_int_bulkhead_frame` -> 4 RADICALLY DISTINCT VARIANTS
# ===========================================================================
def build_bulkhead_core_luxury(b: VariantBuilder) -> None:
    """Sleek Civic Portal (Tier-3): Swept ceramic grand arch surround, brushed-gold inlays,
    recessed obsidian light pilasters, overhead sliding-door roller track & biometric UI (ZERO glass!)."""
    # Keep inner pocket frame & threshold, strip heavy industrial bolts, hazard yellow door edge & signage
    b.include_part(
        mk.build_mk_int_bulkhead_frame,
        scale=(1.0, 0.91, 1.0),
        strip_boxes=[
            ((-1.98, -0.42, 0.05), (1.98, -0.27, 3.55), {"mk_chrome", "mk_signage_plate"}),
            ((-1.32, -0.20, 0.05), (1.32, 0.20, 2.84), {"mk_hazard_yellow"}),
        ],
        mat_remap=REMAP_LUXURY,
    )
    # Sculpted swept white-ceramic monolithic portal architraves wrapping both jambs & sweeping overhead crown!
    for sx in (-1.0, 1.0):
        b.swept_ceramic_fin((sx * 1.62, -0.22, 1.80), height=3.54, depth=0.38, width=0.58,
                            mat="mkv_white_ceramic", inlay_mat="mkv_brushed_gold", glow_mat="mkv_emissive_teal")
        # Recessed dark-anodized obsidian light pilasters w/ brushed-gold louver trim & backlit warm cove (ZERO glass!)
        b.box((sx * 1.24, -0.35, 1.44), (0.14, 0.06, 2.68), "mkv_dark_marble", bucket="mech")
        b.box((sx * 1.24, -0.385, 1.44), (0.09, 0.022, 2.58), "mkv_obsidian_glaze", bucket="mech")
        b.box((sx * 1.24, -0.398, 1.44), (0.036, 0.012, 2.52), "mk_emissive_warm", bucket="raw")
        for bz in (0.42, 1.08, 1.74, 2.40):
            b.chamfer_box((sx * 1.24, -0.402, bz), (0.12, 0.022, 0.028), cut=0.005, mat="mkv_brushed_gold", bucket="fine")
        # Sleek brushed-gold inner arch bevel trim
        b.beam((sx * 1.24, -0.36, 2.46), (sx * 0.84, -0.36, 2.86), 0.075, 0.14, "mkv_brushed_gold", bucket="fine")
    # Swept aerodynamic overhead crown fascia with recessed gold speed-line & indirect cyan cove
    crown_prof = [(-0.26, 2.86), (-0.54, 3.04), (-0.58, 3.38), (-0.42, 3.62), (0.34, 3.62), (0.34, 2.86)]
    b.extrude_poly(crown_prof, 4.06, axis="X", center=(0.0, 0.0, 0.0), mat="mkv_white_ceramic", bucket="heavy")
    b.chamfer_box((0.0, -0.57, 3.22), (3.84, 0.05, 0.075), cut=0.015, mat="mkv_brushed_gold", bucket="fine", axis="X")
    b.box((0.0, -0.50, 2.94), (2.48, 0.032, 0.036), "mkv_emissive_teal", bucket="raw")

    # Wave 4B Tier-3 AAA Hard-Surface Sub-Assemblies (strictly within [-2.03..2.03, -0.60..0.35, 0.00..3.62])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_LUXURY)
    # 1. Precision extruded overhead sliding bulkhead door track, chrome rollers & acoustic brush seal
    t3.add_sliding_door_track_and_seal(
        a, center=(0.0, -0.04, 2.84), length=2.40, track_w=0.18, track_h=0.09, is_overhead=True,
        track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="brass",
    )
    # 2. Recessed concierge MFD display bezel + biometric RFID keypad access terminal on right jamb
    t3.add_recessed_mfd_bezel_screen(
        a, center=(1.60, -0.49, 1.54), width=0.38, height=0.44, depth=0.068,
        tile="flight_departures", hood_depth=0.042, bezel_mat="brass", recess_mat="dark", key_mat="ceramic", led_mat="emi_cyan",
    )
    t3.add_keypad_access_terminal(
        a, center=(1.60, -0.50, 1.04), width=0.18, height=0.26, depth=0.048,
        housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_warm",
    )
    # 3. Guarded airlock override toggle breaker panel + flush compression latch on left jamb
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-1.60, -0.51, 1.48), width=0.34, height=0.26, depth=0.042, cols=4, rows=2,
        panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_cyan",
    )
    t3.add_compression_latch_handle(
        a, center=(-1.60, -0.51, 1.04), width=0.15, height=0.22, depth=0.040,
        housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
    )
    # 4. Twin overhead recessed air-curtain HVAC louver grilles across portal header
    for lx in (-0.64, 0.64):
        t3.add_angled_louver_vent_grille(
            a, center=(lx, -0.50, 3.22), width=0.96, height=0.28, depth=0.055,
            blade_count=6, angle_deg=28.0, frame_mat="gunmetal", blade_mat="brass", plenum_mat="dark",
        )
    # 5. Heavy armored door knuckle hinge assemblies + rivet splice seams + floor anchor bolt plates
    for sx in (-1.0, 1.0):
        t3.add_hinge_knuckle_pin(
            a, center=(sx * 1.18, -0.22, 0.72), length=0.28, leaf_w=0.085, leaf_t=0.014,
            knuckle_r=0.020, knuckles=5, mat="gunmetal", pin_mat="chrome", dark_mat="dark",
        )
        t3.add_hinge_knuckle_pin(
            a, center=(sx * 1.18, -0.22, 2.08), length=0.28, leaf_w=0.085, leaf_t=0.014,
            knuckle_r=0.020, knuckles=5, mat="gunmetal", pin_mat="chrome", dark_mat="dark",
        )
        t3.add_rivet_seam_strip(
            a, p0=(sx * 1.94, -0.32, 0.22), p1=(sx * 1.94, -0.32, 3.38),
            width=0.048, thick=0.010, pitch=0.14, up=(0.0, -1.0, 0.0),
            strip_mat="brass", groove_mat="dark", rivet_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 1.60, -0.44, 0.22), width=0.34, height=0.22, thick=0.016, cols=3, rows=2,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
    # 6. Rear NEMA cable gland junction box & architectural crown coping trim
    t3.add_cable_gland_junction_box(
        a, center=(-1.56, 0.20, 1.24), width=0.26, height=0.22, depth=0.075, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
    )
    t3.add_architectural_coping_drip_trim(
        a, center=(0.0, -0.06, 3.55), length=3.92, width=0.46, height=0.095, joints=3,
        coping_mat="ceramic", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
    )


def build_bulkhead_military_heavy(b: VariantBuilder) -> None:
    """Heavy Hydraulic Blast-Lock Portal: ERA cheek skirts, twin hydraulic lock rams, blast brow hood & dual strobes."""
    b.include_part(mk.build_mk_int_bulkhead_frame, mat_remap=REMAP_MILITARY)
    # Thick angled ERA reactive armor shields bolted onto both front jamb piers!
    for sx in (-1.0, 1.0):
        for rz in (0.76, 1.66, 2.52):
            b.reactive_armor_brick((sx * 1.62, -0.44, rz), (0.68, 0.22, 0.78), tilt_x_deg=14.0,
                                   mat="mkv_olive_armor", frame_mat="mkv_blast_steel")
        # Heavy locking deadbolt lug ears inside portal jamb
        for dz in (0.95, 1.90):
            b.chamfer_box((sx * 1.18, -0.34, dz), (0.16, 0.22, 0.24), cut=0.03, mat="mkv_blast_steel", bucket="mech")
            b.cylinder((sx * 1.06, -0.34, dz), 0.042, 0.16, "mk_chrome", segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        # KITBASH: Twin exposed angled hydraulic blast-lock actuator rams flanking the armored portal header!
        b.include_part(
            mk.build_mk_hydraulic_actuator,
            loc=(sx * 1.24, -0.66, 2.74),
            rot_deg=(0.0, sx * 38.0, 0.0),
            scale=0.44,
            mat_remap=REMAP_MILITARY,
        )
    # Massive cantilevered armored blast-shutter header hood projecting -0.74m over doorway!
    hood_prof = [(-0.28, 3.62), (-0.78, 3.44), (-0.82, 3.06), (-0.64, 2.86), (-0.30, 2.96)]
    b.extrude_poly(hood_prof, 4.06, axis="X", center=(0.0, 0.0, 0.0), mat="mkv_olive_armor", bucket="heavy")
    b.bolt_row((-1.78, -0.82, 3.24), (1.78, -0.82, 3.24), 9, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.018, mat="mk_chrome")
    # Twin red tactical strobes + heavy floor tie-down anchor lugs
    for sx in (-1.62, 1.62):
        b.tactical_strobe((sx, -0.58, 3.62), scale=1.05)
        b.clevis_yoke((sx, -0.44, 0.16), rot=(math.pi * 0.5, 0.0, 0.0), width=0.24, depth=0.18, pin_r=0.030, mat="mkv_blast_steel")

    # Wave 6I Tier-3 Military Heavy Detailing (strictly within [-2.03..2.03, -0.83..0.38, 0.00..3.87])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_MILITARY)
    t3.add_sliding_door_track_and_seal(
        a, center=(0.0, -0.04, 2.84), length=2.40, track_w=0.18, track_h=0.09, is_overhead=True,
        track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="hull",
    )
    for sx in (-1.0, 1.0):
        t3.add_hinge_knuckle_pin(
            a, center=(sx * 1.18, -0.24, 1.42), length=0.34, leaf_w=0.09, leaf_t=0.016,
            knuckle_r=0.022, knuckles=5, mat="gunmetal", pin_mat="chrome", dark_mat="dark",
        )
        t3.add_telescoping_hydraulic_piston(
            a, p0=(sx * 1.66, -0.56, 2.18), p1=(sx * 1.32, -0.62, 2.94),
            barrel_r=0.032, extend_frac=0.45, stages=2,
            barrel_mat="gunmetal", collar_mat="hull", rod_mat="chrome", seal_mat="rubber",
        )
    t3.add_keypad_access_terminal(
        a, center=(1.58, -0.56, 1.32), width=0.18, height=0.26, depth=0.045,
        housing_mat="gunmetal", recess_mat="dark", key_mat="chrome", scan_mat="emi_red", status_mat="emi_amber",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-1.58, -0.56, 1.32), width=0.30, height=0.22, depth=0.042, cols=4, rows=2,
        panel_mat="hull", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_red",
    )
    t3.add_cable_gland_junction_box(
        a, center=(-1.56, 0.28, 1.32), width=0.26, height=0.22, depth=0.08, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_red",
    )
    t3.add_rivet_seam_strip(
        a, p0=(-1.92, -0.78, 3.24), p1=(1.92, -0.78, 3.24),
        width=0.050, thick=0.010, pitch=0.16, up=(0.0, -1.0, 0.0),
        strip_mat="gunmetal", groove_mat="dark", rivet_mat="chrome",
    )


def build_bulkhead_frontier_salvage(b: VariantBuilder) -> None:
    """Welded Scrap Arch Portal: Strips left/header cladding exposing ribs/pipes, corrugated arch gussets, tarp curtain & lanterns."""
    b.include_part(
        mk.build_mk_int_bulkhead_frame,
        strip_boxes=[
            ((-1.95, -0.40, 0.35), (-1.22, -0.10, 3.35), {"mk_armor_hull", "mk_chrome"}),
            ((-1.20, -0.42, 2.95), (1.20, -0.18, 3.56), {"mk_signage_plate", "mk_emissive_cyan"}),
        ],
        dent_boxes=[((-1.95, -0.38, 0.20), (1.95, 0.05, 3.55), 0.022, 37)],
        mat_remap=REMAP_SALVAGE,
    )
    # Exposed internal vertical steel ribs & bare conduit pipes inside stripped left jamb!
    for rx in (-1.78, -1.44):
        b.box((rx, -0.20, 1.80), (0.07, 0.12, 3.20), "mk_steel_frame", bucket="mech")
    b.tube((-1.60, -0.26, 0.25), (-1.60, -0.26, 3.35), 0.048, "mkv_corrugated_rust", segs=12, bucket="smooth")
    b.tube((-1.36, -0.26, 0.25), (-1.36, -0.26, 3.35), 0.032, "mkv_scrap_teal", segs=10, bucket="smooth")

    # Welded asymmetrical corrugated rust & faded-teal scrap-metal gusset patches framing a rough salvaged arch!
    b.corrugated_sheet((-1.58, -0.34, 1.48), 0.78, 1.56, amp=0.026, ridges=6, mat="mkv_corrugated_rust",
                       rot=(0.02, 0.07, -0.04), warp=0.018)
    b.corrugated_sheet((0.0, -0.38, 3.24), 2.96, 0.68, amp=0.028, ridges=14, mat="mkv_corrugated_rust",
                       rot=(-0.04, 0.03, 0.0), warp=0.020, horizontal=True)
    b.corrugated_sheet((1.58, -0.36, 2.38), 0.76, 1.12, amp=0.024, ridges=6, mat="mkv_scrap_teal",
                       rot=(0.03, -0.06, 0.05), warp=0.016)
    # Welded angled scrap-metal corner haunch plates
    for sx in (-1.0, 1.0):
        b.box((sx * 1.04, -0.36, 2.66), (0.64, 0.04, 0.26), "mkv_scrap_plate", bucket="mech", rot=(0.0, sx * 0.74, 0.0))

    # Draped weathered canvas dust-curtain tarp canopy projecting over doorway!
    b.draped_tarp((-1.62, -0.36, 3.10), (1.62, -0.36, 3.10), (1.48, -1.16, 2.64), (-1.52, -1.16, 2.68),
                  sag=0.14, folds=5, mat="mkv_tarp_cream")
    for sx in (-1.48, 1.48):
        b.tube((sx, -0.30, 2.18), (sx, -1.14, 2.66), 0.022, "mkv_corrugated_rust", segs=8, bucket="smooth")
    # Hanging sagging Bezier power wires + 2 warm glowing amber cage lanterns flanking the portal!
    b.bezier_hose((-1.72, -0.36, 3.30), (-0.55, -0.68, 2.52), (0.55, -0.66, 2.56), (1.72, -0.36, 3.26),
                  radius=0.018, segs=22, mat="mk_upholstery", clamp_mat="mk_gunmetal", n_clamps=2)
    b.cage_lantern((-1.40, -0.82, 2.26), scale=1.08, cord_top=(-1.40, -0.82, 2.74))
    b.cage_lantern((1.40, -0.82, 2.26), scale=1.08, cord_top=(1.40, -0.82, 2.74))

    # Wave 6I Tier-3 Frontier Salvage Detailing (strictly within [-2.02..2.00, -1.19..0.38, 0.00..3.62])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_SALVAGE)
    t3.add_sliding_door_track_and_seal(
        a, center=(0.0, -0.04, 2.84), length=2.36, track_w=0.16, track_h=0.08, is_overhead=True,
        track_mat="frame", rail_mat="gunmetal", seal_mat="rubber", carriage_mat="accent",
    )
    t3.add_cable_gland_junction_box(
        a, center=(1.58, -0.40, 1.36), width=0.28, height=0.24, depth=0.085, glands_bottom=4, glands_side=1,
        box_mat="frame", lid_mat="accent", led_mat="emi_amber",
    )
    t3.add_braided_hose_loom(
        a, p0=(-1.60, -0.34, 2.48), p1=(-1.84, -0.52, 1.72), p2=(-1.82, -0.48, 0.96), p3=(-1.56, -0.32, 0.44),
        radius=0.015, strands=2, segs=18, ring_segs=10, n_clamps=3,
        hose_mat="rubber", braid_mat="frame", clamp_mat="gunmetal", accent_mat="copper",
    )
    t3.add_keypad_access_terminal(
        a, center=(1.58, -0.40, 1.02), width=0.16, height=0.24, depth=0.042,
        housing_mat="frame", recess_mat="dark", key_mat="hull", scan_mat="emi_amber", status_mat="emi_warm",
    )
    t3.add_rotary_handwheel_valve(
        a, center=(-1.56, -0.32, 0.62), radius=0.10, spokes=5, stem_h=0.11,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
    )
    t3.add_recessed_hex_bolt_plate(
        a, center=(1.58, 0.28, 1.44), width=0.34, height=0.26, thick=0.016, cols=3, rows=2,
        rot=(math.pi * 0.5, 0.0, math.pi), plate_mat="frame", bolt_mat="chrome", recess_mat="dark",
    )


def build_bulkhead_industrial_heavy(b: VariantBuilder) -> None:
    """Hazard Pressurized Airlock Portal: Kitbashed pipe manifold, switchgear, thermal louvers, grated sill & hazard bumpers."""
    b.include_part(mk.build_mk_int_bulkhead_frame, mat_remap=REMAP_INDUSTRIAL)
    # KITBASH 1: Pressurized pipe manifold slice (`mk_pipe_bundle_4m`) spanning the overhead header w/ red valve & gauges!
    b.include_part(
        mk.build_mk_pipe_bundle_4m,
        loc=(0.0, -0.52, 3.22),
        scale=(0.94, 0.72, 0.72),
        keep_box=((-1.95, -0.80, -0.80), (1.95, 0.80, 0.80)),
        mat_remap={"mk_armor_hull": "mkv_ind_cast", "mk_accent_paint": "mkv_ind_pipe_orange"},
    )
    # KITBASH 2: Scaled `mk_switchgear_box` airlock pressure-control cabinet bolted onto left jamb!
    b.include_part(
        mk.build_mk_switchgear_box,
        loc=(-1.60, -0.46, 0.92),
        scale=(0.54, 0.58, 0.62),
        mat_remap={"mk_armor_hull": "mkv_ind_cast"},
    )
    # KITBASH 3: Compact glowing `mk_radiator_fin_bank` exhaust louvers mounted on right jamb!
    b.include_part(
        mk.build_mk_radiator_fin_bank,
        loc=(1.60, -0.44, 1.86),
        scale=(0.24, 0.34, 0.42),
        mat_remap={"mk_armor_hull": "mkv_ind_cast"},
    )
    # KITBASH 4: Walkable `mk_catwalk_grate_4m` grated pressure-sill ramp slice at doorway floor!
    b.include_part(
        mk.build_mk_catwalk_grate_4m,
        loc=(0.0, -0.56, 0.04),
        scale=(0.62, 0.44, 0.45),
        keep_box=((-1.95, -0.72, -0.25), (1.95, 0.72, 0.25)),
        mat_remap=REMAP_INDUSTRIAL,
    )
    # Heavy yellow/black hazard bumper crash guards protecting both lower door jambs + hoist pad-eyes!
    for sx in (-1.0, 1.0):
        b.hazard_bumper((sx * 1.94, -0.56, 0.20), (sx * 1.94, -0.56, 1.50), radius=0.042, segments=6)
        b.hazard_bumper((sx * 1.24, -0.56, 0.20), (sx * 1.94, -0.56, 0.20), radius=0.042, segments=4)
        b.lifting_padeye((sx * 1.56, -0.24, 3.60), scale=1.12)

    # Wave 6I Tier-3 Industrial Heavy Detailing (strictly within [-2.01..2.02, -0.87..0.38, -0.07..3.83])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_INDUSTRIAL)
    t3.add_sliding_door_track_and_seal(
        a, center=(0.0, -0.04, 2.84), length=2.40, track_w=0.18, track_h=0.09, is_overhead=True,
        track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="hazard",
    )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(1.58, -0.44, 1.28), pipe_r=0.055, bend_r=0.10, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_rotary_handwheel_valve(
        a, center=(1.58, -0.48, 0.84), radius=0.12, spokes=5, stem_h=0.11,
        rot=(0.0, math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-1.58, -0.44, 2.26), width=0.32, height=0.24, depth=0.045, cols=4, rows=2,
        panel_mat="hull", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )
    t3.add_cable_gland_junction_box(
        a, center=(-1.56, 0.28, 1.48), width=0.28, height=0.24, depth=0.085, glands_bottom=4, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="hull", led_mat="emi_amber",
    )
    t3.add_grated_trench_frame(
        a, center=(0.0, -0.56, 0.08), length=2.16, width=0.34, depth=0.048, bar_pitch=0.06,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )


# ===========================================================================
# PART 4: `mk_warren_truss_4m` -> 4 RADICALLY DISTINCT VARIANTS
# ===========================================================================
def build_truss_core_luxury(b: VariantBuilder) -> None:
    """Shrouded Aero-Skybridge Truss (Tier-3): Sculpted white-ceramic aero nacelle fairings, curved gold trim, opaque anodized obsidian inlays & acoustic louvers (ZERO glass!)."""
    b.include_part(mk.build_mk_warren_truss_4m, mat_remap=REMAP_LUXURY)
    # Swept sculpted white-ceramic aerodynamic belly & crown shroud nacelles wrapping top & bottom chords!
    top_prof = [(-0.46, 0.42), (-0.64, 0.56), (-0.54, 0.72), (0.54, 0.72), (0.64, 0.56), (0.46, 0.42)]
    bot_prof = [(-0.46, -0.42), (-0.62, -0.58), (-0.42, -0.74), (0.42, -0.74), (0.62, -0.58), (0.46, -0.42)]
    b.extrude_poly(top_prof, 4.02, axis="X", center=(0.0, 0.0, 0.0), mat="mkv_white_ceramic", bucket="plate")
    b.extrude_poly(bot_prof, 4.02, axis="X", center=(0.0, 0.0, 0.0), mat="mkv_white_ceramic", bucket="plate")
    # Recessed brushed-gold aerodynamic trim spines & continuous indirect teal/warm light channels!
    for sy in (-1.0, 1.0):
        b.chamfer_box((0.0, sy * 0.63, 0.56), (3.92, 0.05, 0.068), cut=0.015, mat="mkv_brushed_gold", bucket="fine", axis="X")
        b.chamfer_box((0.0, sy * 0.61, -0.58), (3.92, 0.05, 0.068), cut=0.015, mat="mkv_brushed_gold", bucket="fine", axis="X")
        b.box((0.0, sy * 0.54, 0.43), (3.86, 0.024, 0.028), "mkv_emissive_teal", bucket="raw")
        b.box((0.0, sy * 0.54, -0.43), (3.86, 0.024, 0.028), "mk_emissive_warm", bucket="raw")
        # Opaque dark-anodized obsidian architectural fascia + brushed-gold mullions enclosing truss bays (ZERO glass!)
        b.box((0.0, sy * 0.48, 0.0), (3.84, 0.024, 0.78), "mkv_obsidian_glaze", bucket="mech")
        for mx in (-1.24, -0.62, 0.62, 1.24):
            b.chamfer_box((mx, sy * 0.50, 0.0), (0.042, 0.036, 0.78), cut=0.008, mat="mkv_brushed_gold", bucket="fine")
    # Sculpted curved ceramic structural fairing ribs at end splices & center
    for rx in (-1.86, 0.0, 1.86):
        b.chamfer_box((rx, 0.0, 0.0), (0.22, 1.24, 1.38), cut=0.14, mat="mkv_white_ceramic", bucket="plate", axis="X")
        b.chamfer_box((rx, 0.0, 0.0), (0.25, 1.28, 0.14), cut=0.03, mat="mkv_brushed_gold", bucket="fine", axis="X")

    # Wave 6I Tier-3 Core Luxury Detailing (strictly within [-2.09..2.09, -0.65..0.65, -0.74..0.72])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_LUXURY)
    for sy in (-1.0, 1.0):
        t3.add_rivet_seam_strip(
            a, p0=(-1.88, sy * 0.58, 0.64), p1=(1.88, sy * 0.58, 0.64),
            width=0.044, thick=0.008, pitch=0.16, up=(0.0, sy, 0.0),
            strip_mat="brass", groove_mat="dark", rivet_mat="chrome",
        )
        for lx in (-0.94, 0.94):
            t3.add_angled_louver_vent_grille(
                a, center=(lx, sy * 0.50, 0.0), width=0.52, height=0.44, depth=0.05,
                blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi),
                frame_mat="gunmetal", blade_mat="brass", plenum_mat="dark",
            )
    for ex in (-1.86, 1.86):
        t3.add_recessed_hex_bolt_plate(
            a, center=(ex, -0.60, 0.0), width=0.16, height=0.42, thick=0.014, cols=2, rows=3,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_compression_latch_handle(
            a, center=(ex, 0.60, 0.0), width=0.12, height=0.18, depth=0.032,
            rot=(0.0, 0.0, math.pi), housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
        )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, -0.58, -0.34), width=0.22, height=0.18, depth=0.065, glands_bottom=3, glands_side=1,
        box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
    )


def build_truss_military_heavy(b: VariantBuilder) -> None:
    """Heavy Armored Viaduct Truss: Sloped ERA armor side-skirts, blast baffles, louver cages, tie-down lugs & strobes."""
    b.include_part(mk.build_mk_warren_truss_4m, mat_remap=REMAP_MILITARY)
    # Thick angled ERA reactive armor side-skirt shields along front (-Y) lower & upper chords!
    for cx in (-1.42, -0.48, 0.48, 1.42):
        b.reactive_armor_brick((cx, -0.54, -0.32), (0.86, 0.20, 0.52), tilt_x_deg=22.0,
                               mat="mkv_olive_armor", frame_mat="mkv_blast_steel")
        b.reactive_armor_brick((cx, -0.52, 0.42), (0.86, 0.18, 0.34), tilt_x_deg=-18.0,
                               mat="mkv_olive_armor", frame_mat="mkv_blast_steel")
        # Protective steel louver cage bars across the central inspection slit
        for gx in (-0.28, 0.0, 0.28):
            b.tube((cx + gx, -0.52, -0.10), (cx + gx, -0.52, 0.28), 0.015, "mkv_blast_steel", segs=8, bucket="smooth")
    # Heavy chamfered blast-shutter armor splice hoods on both ends + top deck armor plate
    for ex in (-1.82, 1.82):
        b.chamfer_box((ex, 0.0, 0.0), (0.36, 1.14, 1.28), cut=0.08, mat="mkv_blast_steel", bucket="heavy", axis="X")
    b.chamfer_box((0.0, 0.0, 0.62), (3.86, 0.96, 0.12), cut=0.03, mat="mkv_olive_armor", bucket="plate", axis="X")
    # Forged top rigging tie-down lugs + tactical red strobes on front corners
    for lx in (-1.45, 0.0, 1.45):
        b.clevis_yoke((lx, 0.0, 0.68), width=0.26, depth=0.18, pin_r=0.030, mat="mkv_blast_steel")
    for sx in (-1.78, 1.78):
        b.tactical_strobe((sx, -0.48, 0.68), scale=0.92)

    # Wave 6I Tier-3 Military Heavy Detailing (strictly within [-2.09..2.09, -0.72..0.57, -0.64..0.90])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_MILITARY)
    for gx in (-1.12, 0.0, 1.12):
        t3.add_gusset_bracket_rib(
            a, center=(gx, 0.24, 0.36), length=0.28, height=0.24, thick=0.026, flange_w=0.068,
            lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5),
            mat="gunmetal", flange_mat="hull", bolt_mat="chrome",
        )
    t3.add_tie_down_d_ring_recess(
        a, center=(-0.74, 0.0, 0.68), size=0.22, depth=0.036, ring_r=0.060,
        pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
    )
    t3.add_tie_down_d_ring_recess(
        a, center=(0.74, 0.0, 0.68), size=0.22, depth=0.036, ring_r=0.060,
        pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
    )
    for ex in (-1.82, 1.82):
        t3.add_recessed_hex_bolt_plate(
            a, center=(ex, -0.55, 0.0), width=0.24, height=0.44, thick=0.016, cols=2, rows=3,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.48, 0.04), width=0.28, height=0.22, depth=0.075, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_red",
    )
    t3.add_rivet_seam_strip(
        a, p0=(-1.72, 0.0, 0.68), p1=(1.72, 0.0, 0.68),
        width=0.052, thick=0.010, pitch=0.18, up=(0.0, 0.0, 1.0),
        strip_mat="gunmetal", groove_mat="dark", rivet_mat="chrome",
    )


def build_truss_frontier_salvage(b: VariantBuilder) -> None:
    """Exposed Bent-Cable Salvage Truss: Strips gussets, welds corrugated scrap baffles, sagging cables, tarp & cage lanterns."""
    b.include_part(
        mk.build_mk_warren_truss_4m,
        strip_boxes=[((-1.55, -0.55, -0.55), (-0.15, -0.35, 0.58), {"mk_gunmetal", "mk_chrome"})],
        dent_boxes=[((-1.90, -0.48, -0.55), (1.90, 0.48, 0.55), 0.022, 41)],
        mat_remap=REMAP_SALVAGE,
    )
    # Welded asymmetrical corrugated-rust & faded-teal scrap wind-baffles bolted over sections of truss!
    b.corrugated_sheet((-1.05, -0.48, 0.02), 1.48, 0.94, amp=0.026, ridges=10, mat="mkv_corrugated_rust",
                       rot=(0.04, 0.08, -0.03), warp=0.022)
    b.corrugated_sheet((1.12, -0.46, -0.10), 1.26, 0.72, amp=0.024, ridges=8, mat="mkv_scrap_teal",
                       rot=(-0.03, -0.07, 0.04), warp=0.018, horizontal=True)
    # Lashed weathered cream canvas shade tarp draped along the upper rear/front flank!
    b.draped_tarp((-1.82, 0.42, 0.60), (0.85, 0.42, 0.58), (0.78, -0.58, 0.52), (-1.78, -0.58, 0.56),
                  sag=0.12, folds=5, mat="mkv_tarp_cream")
    # Heavy sagging Bezier power cables & bundled wire loops hanging prominently beneath the span!
    b.bezier_hose((-1.92, -0.34, -0.48), (-0.85, -0.52, -1.08), (0.85, -0.48, -1.02), (1.92, -0.34, -0.48),
                  radius=0.026, segs=24, mat="mk_upholstery", clamp_mat="mkv_corrugated_rust", n_clamps=2)
    b.bezier_hose((-1.84, -0.10, -0.44), (-0.55, -0.32, -0.88), (0.65, -0.30, -0.92), (1.84, -0.10, -0.44),
                  radius=0.018, segs=22, mat="mkv_ind_pipe_orange", clamp_mat="mk_gunmetal", n_clamps=1)
    # 2 weathered amber cage lanterns dangling beneath the truss!
    b.cage_lantern((-0.95, -0.42, -0.94), scale=1.05, cord_top=(-0.95, -0.42, -0.52))
    b.cage_lantern((0.95, -0.42, -0.92), scale=1.05, cord_top=(0.95, -0.42, -0.52))

    # Wave 6I Tier-3 Frontier Salvage Detailing (strictly within [-2.09..2.09, -0.61..0.48, -1.13..0.61])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_SALVAGE)
    t3.add_braided_hose_loom(
        a, p0=(-1.82, 0.34, -0.44), p1=(-0.64, 0.42, -0.82), p2=(0.64, 0.40, -0.78), p3=(1.82, 0.34, -0.44),
        radius=0.015, strands=3, segs=20, ring_segs=10, n_clamps=3,
        hose_mat="rubber", braid_mat="frame", clamp_mat="gunmetal", accent_mat="copper",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.12, -0.46, 0.14), width=0.28, height=0.22, depth=0.08, glands_bottom=4, glands_side=1,
        box_mat="frame", lid_mat="accent", led_mat="emi_amber",
    )
    t3.add_rotary_handwheel_valve(
        a, center=(0.0, 0.38, -0.22), radius=0.10, spokes=5, stem_h=0.11,
        rot=(0.0, math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
    )
    t3.add_recessed_hex_bolt_plate(
        a, center=(-1.74, 0.38, 0.0), width=0.26, height=0.40, thick=0.014, cols=2, rows=3,
        rot=(math.pi * 0.5, 0.0, math.pi), plate_mat="frame", bolt_mat="chrome", recess_mat="dark",
    )
    t3.add_recessed_hex_bolt_plate(
        a, center=(1.74, 0.38, 0.0), width=0.26, height=0.40, thick=0.014, cols=2, rows=3,
        rot=(math.pi * 0.5, 0.0, math.pi), plate_mat="frame", bolt_mat="chrome", recess_mat="dark",
    )
    t3.add_compression_latch_handle(
        a, center=(0.12, -0.46, -0.24), width=0.14, height=0.18, depth=0.036,
        housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )


def build_truss_industrial_heavy(b: VariantBuilder) -> None:
    """Pipe-Carrier Refinery Truss: Kitbashes full pipe bundle, top catwalk grate deck, radiator pack, hazard bumpers & pad-eyes."""
    b.include_part(mk.build_mk_warren_truss_4m, mat_remap=REMAP_INDUSTRIAL)
    # KITBASH 1: Full 4m `mk_pipe_bundle_4m` pressurized manifold slung cleanly along front of truss!
    b.include_part(
        mk.build_mk_pipe_bundle_4m,
        loc=(0.0, -0.58, -0.04),
        scale=(0.96, 0.85, 0.85),
        mat_remap={"mk_armor_hull": "mkv_ind_cast", "mk_accent_paint": "mkv_ind_pipe_orange"},
    )
    # KITBASH 2: Walkable `mk_catwalk_grate_4m` inspection deck bolted onto top chord of truss!
    b.include_part(
        mk.build_mk_catwalk_grate_4m,
        loc=(0.0, 0.0, 0.66),
        scale=(0.98, 0.78, 0.50),
        keep_box=((-2.05, -0.80, -0.22), (2.05, 0.80, 0.22)),
        mat_remap=REMAP_INDUSTRIAL,
    )
    # KITBASH 3: Glowing `mk_radiator_fin_bank` thermal rejection core bolted under the right bay!
    b.include_part(
        mk.build_mk_radiator_fin_bank,
        loc=(0.95, 0.0, -0.98),
        scale=(0.54, 0.56, 0.36),
        mat_remap={"mk_armor_hull": "mkv_ind_cast"},
    )
    # Heavy yellow/black hazard bumper guards on both ends + top crane lifting pad-eyes!
    for sx in (-1.86, 1.86):
        b.hazard_bumper((sx, -0.82, -0.52), (sx, -0.82, 0.52), radius=0.040, segments=5)
        b.lifting_padeye((sx * 0.78, 0.0, 0.72), scale=1.08)

    # Wave 6I Tier-3 Industrial Heavy Detailing (strictly within [-2.09..2.09, -0.91..0.57, -0.98..0.95])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_INDUSTRIAL)
    for vx in (-1.18, 1.18):
        t3.add_rotary_handwheel_valve(
            a, center=(vx, -0.72, 0.24), radius=0.12, spokes=5, stem_h=0.11,
            rot=(0.0, math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(0.0, -0.74, 0.24), pipe_r=0.056, bend_r=0.10, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(-0.94, 0.44, 0.06), width=0.28, height=0.22, depth=0.085, glands_bottom=4, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="hull", led_mat="emi_amber",
    )
    t3.add_grated_trench_frame(
        a, center=(0.0, 0.0, 0.69), length=2.40, width=0.46, depth=0.04, bar_pitch=0.065,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    t3.add_cooling_fin_heatsink_block(
        a, center=(-0.88, 0.0, -0.58), width=0.72, depth=0.42, height=0.18, fin_count=14,
        rot=(math.pi, 0.0, 0.0), fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
    )


# ===========================================================================
# PART 5: `mk_maint_balcony_4m` -> 4 RADICALLY DISTINCT VARIANTS
# ===========================================================================
def build_balcony_core_luxury(b: VariantBuilder) -> None:
    """VIP Sky-Balcony (Tier-3): Ceramic yacht-hull soffit, brushed-gold mullioned obsidian parapet,
    bullnose lounge bench, grated deck drains, machined stanchion flanges & structural gussets (ZERO glass!)."""
    # Keep cantilevered structural deck frame, strip industrial safety cage ladder, pipes/railings & yellow kickplate
    b.include_part(
        mk.build_mk_maint_balcony_4m,
        strip_boxes=[
            ((0.75, -1.40, 0.04), (2.10, 0.05, 2.65), None),  # strip entire right safety-cage ladder
            ((-2.10, -1.70, 0.02), (2.10, 0.05, 1.25), {"mk_hazard_yellow", "mk_armor_hull", "mk_gunmetal", "mk_steel_frame"}),
        ],
        mat_remap=REMAP_LUXURY,
    )
    # Sculpted swept white-ceramic yacht-hull cantilevered soffit fairing wrapping underside!
    soffit_prof = [(0.02, -0.02), (0.02, -0.96), (-0.52, -0.78), (-1.18, -0.44), (-1.62, -0.18), (-1.66, 0.02)]
    b.extrude_poly(soffit_prof, 4.06, axis="X", center=(0.0, 0.0, 0.0), mat="mkv_white_ceramic", bucket="heavy")
    # Dark polished luxury architectural deck surface + brushed-gold perimeter fascia trim
    b.chamfer_box((0.0, -0.78, 0.02), (3.94, 1.54, 0.06), cut=0.02, mat="mkv_dark_marble", bucket="plate")
    b.chamfer_box((0.0, -1.66, -0.04), (4.06, 0.06, 0.14), cut=0.02, mat="mkv_brushed_gold", bucket="fine", axis="X")
    # Continuous recessed warm & teal indirect under-deck cove lighting!
    b.box((0.0, -1.60, -0.16), (3.88, 0.036, 0.032), "mkv_emissive_teal", bucket="raw")
    b.box((0.0, -1.52, 0.075), (3.86, 0.028, 0.024), "mk_emissive_warm", bucket="raw")
    # Recessed opaque dark-anodized obsidian architectural parapet panels w/ chamfered gold mullions (ZERO glass!)
    for gx in (-1.30, 0.0, 1.30):
        b.chamfer_box((gx, -1.56, 0.60), (1.22, 0.042, 0.96), cut=0.008, mat="mkv_dark_marble", bucket="mech")
        b.box((gx, -1.56, 0.60), (1.14, 0.026, 0.86), "mkv_obsidian_glaze", bucket="mech")
        # Precision horizontal champagne-gold louver sight-rails across each bay
        for lz in (0.34, 0.60, 0.86):
            b.box((gx, -1.585, lz), (1.16, 0.018, 0.022), "mkv_brushed_gold", bucket="fine")
        b.box((gx, -1.582, 1.04), (1.10, 0.016, 0.018), "mkv_emissive_teal", bucket="raw")
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 1.96, -0.78, 0.60), (0.042, 1.46, 0.96), cut=0.008, mat="mkv_dark_marble", bucket="mech")
        b.box((sx * 1.96, -0.78, 0.60), (0.026, 1.36, 0.86), "mkv_obsidian_glaze", bucket="mech")
        for lz in (0.34, 0.60, 0.86):
            b.box((sx * 1.982, -0.78, lz), (0.018, 1.38, 0.022), "mkv_brushed_gold", bucket="fine")
    # Brushed-gold minimalist balustrade posts & slim swept illuminated handrail
    for px in (-1.96, -0.65, 0.65, 1.96):
        b.chamfer_box((px, -1.56, 0.56), (0.055, 0.075, 1.08), cut=0.015, mat="mkv_brushed_gold", bucket="fine")
    b.chamfer_box((0.0, -1.56, 1.15), (4.00, 0.085, 0.048), cut=0.015, mat="mkv_brushed_gold", bucket="fine", axis="X")
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 1.96, -0.78, 1.15), (0.085, 1.56, 0.048), cut=0.015, mat="mkv_brushed_gold", bucket="fine", axis="Y")
    # Sculpted curved white-ceramic VIP lounge bench plinth along left side
    b.chamfer_box((-1.12, -0.46, 0.24), (1.46, 0.50, 0.42), cut=0.06, mat="mkv_white_ceramic", bucket="plate")

    # Wave 4B Tier-3 AAA Hard-Surface Sub-Assemblies (strictly within [-2.05..2.05, -1.69..0.08, -1.20..1.17])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_LUXURY)
    # 1. Bullnose slat lounge bench deck + sculpted tufted bolster cushion on VIP bench
    t3.add_bullnose_slat_bench_deck(
        a, center=(-1.12, -0.46, 0.47), length=1.42, depth=0.46, thick=0.048, slat_count=5,
        slat_mat="ceramic", rail_mat="brass", bolt_mat="chrome", spacer_mat="dark",
    )
    t3.add_tufted_bolster_cushion(
        a, center=(-1.12, -0.46, 0.54), width=1.18, depth=0.38, thick=0.078, bolster_h=0.020,
        tufts_x=3, tufts_y=2, cushion_mat="fabric", welt_mat="dark", button_mat="brass",
    )
    # 2. 4 machined deck anchor flanges anchoring the main balustrade stanchions
    for px in (-1.92, -0.65, 0.65, 1.92):
        t3.add_machined_anchor_flange(
            a, center=(px, -1.54, 0.05), outer_r=0.095, inner_r=0.045, height=0.045,
            bolt_count=6, gusset_count=3, mat="brass", gasket_mat="dark", bolt_mat="chrome",
        )
    # 3. Twin recessed linear open-bar deck drainage trenches along front walking aisle
    for tx in (-0.98, 0.98):
        t3.add_grated_trench_frame(
            a, center=(tx, -1.32, 0.032), length=1.64, width=0.24, depth=0.045, bar_pitch=0.055,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
    # 4. 3 structural cantilevered underside gusset bracket ribs beneath the yacht-hull soffit
    for gx in (-1.42, 0.0, 1.42):
        t3.add_gusset_bracket_rib(
            a, center=(gx, -0.14, -0.94), length=0.62, height=0.52, thick=0.042, flange_w=0.11,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="ceramic", flange_mat="brass", bolt_mat="chrome",
        )
    # 5. Recessed concierge MFD intercom panel on right side return + flush tie-down maintenance anchor + underside junction box
    t3.add_recessed_mfd_bezel_screen(
        a, center=(1.88, -0.46, 0.72), width=0.32, height=0.24, depth=0.055,
        tile="weather_atmo", hood_depth=0.035, rot=(0.0, 0.0, math.pi * 0.5),
        bezel_mat="brass", recess_mat="dark", key_mat="ceramic", led_mat="emi_cyan",
    )
    t3.add_tie_down_d_ring_recess(
        a, center=(1.42, -0.48, 0.052), size=0.20, depth=0.034, ring_r=0.056,
        pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="brass",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.56, -0.18, -0.58), width=0.26, height=0.20, depth=0.085, glands_bottom=3, glands_side=1,
        box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
    )
    t3.add_rivet_seam_strip(
        a, p0=(-1.92, -1.67, -0.10), p1=(1.92, -1.67, -0.10),
        width=0.046, thick=0.008, pitch=0.14, up=(0.0, -1.0, 0.0),
        strip_mat="brass", groove_mat="dark", rivet_mat="chrome",
    )


def build_balcony_military_heavy(b: VariantBuilder) -> None:
    """Armored Gunner Overlook Deck: Sloped ERA ballistic parapet shields, firing-port visors, blast skirt, pintle & strobes."""
    b.include_part(mk.build_mk_maint_balcony_4m, mat_remap=REMAP_MILITARY)
    # Thick sloped ERA reactive-armor crenellated ballistic parapet shields along front & sides!
    for cx in (-1.38, -0.46, 0.46, 1.38):
        b.reactive_armor_brick((cx, -1.64, 0.58), (0.84, 0.22, 0.98), tilt_x_deg=14.0,
                               mat="mkv_olive_armor", frame_mat="mkv_blast_steel")
        # Armored firing-port visor hood over upper lip
        b.chamfer_box((cx, -1.72, 1.16), (0.86, 0.26, 0.14), cut=0.03, mat="mkv_blast_steel", bucket="mech", axis="X")
    for sx in (-1.0, 1.0):
        b.reactive_armor_brick((sx * 2.04, -0.82, 0.58), (1.36, 0.20, 0.96), tilt_x_deg=12.0,
                               mat="mkv_olive_armor", frame_mat="mkv_blast_steel", rot=(0.0, 0.0, sx * math.pi * 0.5))
    # Heavy bolted sloped underside armor blast skirt enclosing the structural knee brackets
    skirt_prof = [(0.0, -1.16), (-1.56, -0.14), (-1.68, -0.14), (-0.08, -1.24)]
    b.extrude_poly(skirt_prof, 3.84, axis="X", center=(0.0, 0.0, 0.0), mat="mkv_blast_steel", bucket="heavy")
    # Central tactical sensor/gunner pintle turret mount on front rail + corner strobes + tie-down lugs
    b.cylinder((-0.35, -1.32, 0.54), 0.12, 1.08, "mkv_blast_steel", segs=16, bucket="mech")
    b.clevis_yoke((-0.35, -1.32, 1.08), width=0.30, depth=0.26, pin_r=0.038, mat="mkv_olive_armor")
    b.chamfer_box((-0.35, -1.44, 1.28), (0.28, 0.54, 0.22), cut=0.04, mat="mkv_blast_steel", bucket="mech")
    b.cylinder((-0.35, -1.76, 1.28), 0.045, 0.34, "mk_gunmetal", segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    for sx in (-1.88, 1.88):
        b.tactical_strobe((sx, -1.66, 1.24), scale=0.95)
        b.clevis_yoke((sx, -1.62, -0.08), rot=(math.pi * 0.5, 0.0, 0.0), width=0.22, depth=0.16, pin_r=0.028, mat="mkv_blast_steel")

    # Wave 6I Tier-3 Military Heavy Detailing (strictly within [-2.23..2.23, -1.93..0.07, -1.23..2.55])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_MILITARY)
    t3.add_machined_anchor_flange(
        a, center=(-0.35, -1.32, 0.04), outer_r=0.20, inner_r=0.12, height=0.06,
        bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    for gx in (-1.42, 0.0, 1.42):
        t3.add_gusset_bracket_rib(
            a, center=(gx, -0.18, -0.94), length=0.58, height=0.48, thick=0.042, flange_w=0.10,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="gunmetal", flange_mat="hull", bolt_mat="chrome",
        )
    t3.add_grated_trench_frame(
        a, center=(0.56, -0.82, 0.03), length=1.68, width=0.38, depth=0.045, bar_pitch=0.06,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    t3.add_tie_down_d_ring_recess(
        a, center=(-1.42, -0.78, 0.04), size=0.22, depth=0.036, ring_r=0.060,
        pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(1.88, -0.76, 0.62), width=0.30, height=0.22, depth=0.042, cols=4, rows=2,
        rot=(0.0, 0.0, math.pi * 0.5), panel_mat="hull", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_red",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.82, -0.22, -0.52), width=0.26, height=0.22, depth=0.08, glands_bottom=3, glands_side=1,
        box_mat="frame", lid_mat="gunmetal", led_mat="emi_red",
    )


def build_balcony_frontier_salvage(b: VariantBuilder) -> None:
    """Awning-Shaded Bazaar Balcony: Corrugated scrap railing panels, bent poles, wide draped canvas awning & 3 cage lanterns."""
    b.include_part(
        mk.build_mk_maint_balcony_4m,
        dent_boxes=[((-2.0, -1.65, -0.15), (2.0, 0.0, 1.15), 0.020, 53)],
        mat_remap=REMAP_SALVAGE,
    )
    # Mismatched corrugated rust & faded-teal & wood scrap privacy panels wired onto the front railing!
    b.corrugated_sheet((-1.26, -1.60, 0.58), 1.34, 0.94, amp=0.026, ridges=9, mat="mkv_corrugated_rust",
                       rot=(0.03, 0.05, -0.02), warp=0.020)
    b.corrugated_sheet((0.12, -1.59, 0.54), 1.28, 0.88, amp=0.024, ridges=8, mat="mkv_scrap_teal",
                       rot=(-0.02, -0.05, 0.02), warp=0.018, horizontal=True)
    b.box((1.36, -1.58, 0.56), (1.16, 0.045, 0.86), "mkv_wood_plank", bucket="mech", rot=(0.02, 0.04, 0.0))
    # Bent salvaged pipe awning poles rising to Z=2.58m supporting a wide 3D draped ochre canvas bazaar tarp!
    for px in (-1.94, 0.0, 1.94):
        b.tube((px, -1.54, 1.08), (px, -1.72, 2.42), 0.026, "mkv_corrugated_rust", segs=10, bucket="smooth")
        b.tube((px, -0.04, 2.74), (px, -1.72, 2.42), 0.022, "mk_steel_frame", segs=10, bucket="smooth")
    b.draped_tarp((-2.04, -0.04, 2.74), (2.04, -0.04, 2.74), (2.02, -1.82, 2.38), (-2.02, -1.82, 2.42),
                  sag=0.18, folds=7, mat="mkv_tarp_ochre")
    # Hanging Bezier festoon power cables + 3 glowing warm amber bazaar cage lanterns under the awning!
    b.bezier_hose((-1.92, -1.64, 2.36), (-0.70, -1.76, 2.02), (0.70, -1.76, 2.04), (1.92, -1.64, 2.34),
                  radius=0.016, segs=24, mat="mk_upholstery", clamp_mat="mk_gunmetal", n_clamps=2)
    for lx in (-1.28, 0.0, 1.28):
        b.cage_lantern((lx, -1.56, 1.94), scale=1.02, cord_top=(lx, -1.56, 2.42))
    # Salvaged cargo crate sitting on deck corner
    b.chamfer_box((-1.36, -0.58, 0.34), (0.76, 0.62, 0.62), cut=0.03, mat="mkv_wood_plank", bucket="mech")

    # Wave 6I Tier-3 Frontier Salvage Detailing (strictly within [-2.07..2.07, -1.85..0.07, -1.20..2.76])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_SALVAGE)
    t3.add_compression_latch_handle(
        a, center=(-1.36, -0.89, 0.44), width=0.14, height=0.18, depth=0.034,
        housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(1.76, -0.24, 0.68), width=0.26, height=0.22, depth=0.08, glands_bottom=3, glands_side=1,
        box_mat="frame", lid_mat="accent", led_mat="emi_amber",
    )
    t3.add_braided_hose_loom(
        a, p0=(1.76, -0.28, 0.62), p1=(1.86, -0.96, 0.32), p2=(1.88, -1.46, 0.64), p3=(1.88, -1.58, 1.48),
        radius=0.014, strands=2, segs=18, ring_segs=10, n_clamps=3,
        hose_mat="rubber", braid_mat="frame", clamp_mat="gunmetal", accent_mat="copper",
    )
    t3.add_grated_trench_frame(
        a, center=(0.42, -0.94, 0.03), length=1.64, width=0.34, depth=0.04, bar_pitch=0.06,
        frame_mat="frame", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    for px in (-1.92, 0.0, 1.92):
        t3.add_machined_anchor_flange(
            a, center=(px, -1.52, 0.03), outer_r=0.085, inner_r=0.04, height=0.042,
            bolt_count=6, gusset_count=3, mat="frame", gasket_mat="dark", bolt_mat="chrome",
        )
    t3.add_tie_down_d_ring_recess(
        a, center=(-0.42, -0.64, 0.03), size=0.20, depth=0.032, ring_r=0.055,
        pan_mat="dark", bezel_mat="frame", ring_mat="chrome", hazard_mat="accent",
    )


def build_balcony_industrial_heavy(b: VariantBuilder) -> None:
    """Valve-Manifold Catwalk Deck: Kitbashed front pipe manifold w/ red valves, switchgear, underside radiator & hazard bumpers."""
    b.include_part(mk.build_mk_maint_balcony_4m, mat_remap=REMAP_INDUSTRIAL)
    # KITBASH 1: Pressurized `mk_pipe_bundle_4m` manifold with red shutoff handwheel valves mounted along front rail!
    b.include_part(
        mk.build_mk_pipe_bundle_4m,
        loc=(0.0, -1.72, 0.62),
        scale=(0.94, 0.78, 0.78),
        mat_remap={"mk_armor_hull": "mkv_ind_cast", "mk_accent_paint": "mkv_ind_pipe_orange"},
    )
    # KITBASH 2: Scaled `mk_switchgear_box` valve-telemetry cabinet bolted to left side of balcony!
    b.include_part(
        mk.build_mk_switchgear_box,
        loc=(-1.55, -0.58, 0.02),
        rot_deg=(0.0, 0.0, -90.0),
        scale=(0.64, 0.64, 0.66),
        mat_remap={"mk_armor_hull": "mkv_ind_cast"},
    )
    # KITBASH 3: Glowing `mk_radiator_fin_bank` thermal heat-exchanger slung cleanly beneath balcony deck!
    b.include_part(
        mk.build_mk_radiator_fin_bank,
        loc=(-0.35, -0.78, -0.92),
        scale=(0.76, 0.56, 0.36),
        mat_remap={"mk_armor_hull": "mkv_ind_cast"},
    )
    # Heavy yellow/black hazard bumper crash guard along front fascia + heavy overhead crane davit pad-eyes!
    b.hazard_bumper((-2.02, -1.96, 0.02), (2.02, -1.96, 0.02), radius=0.046, segments=9)
    for gx in (-1.94, 0.0, 1.94):
        b.tube((gx, -1.55, 0.02), (gx, -1.96, 0.02), 0.036, "mk_gunmetal", segs=10, bucket="smooth")
    for px in (-1.80, 0.0):
        b.lifting_padeye((px, -1.55, 1.16), scale=1.08)

    # Wave 6I Tier-3 Industrial Heavy Detailing (strictly within [-2.07..2.07, -2.03..0.07, -1.20..2.55])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_INDUSTRIAL)
    for vx in (-1.04, 1.04):
        t3.add_rotary_handwheel_valve(
            a, center=(vx, -1.80, 0.86), radius=0.12, spokes=5, stem_h=0.11,
            rot=(0.0, math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(0.0, -1.82, 0.88), pipe_r=0.056, bend_r=0.10, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_grated_trench_frame(
        a, center=(0.24, -0.82, 0.03), length=1.84, width=0.42, depth=0.045, bar_pitch=0.06,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    t3.add_tie_down_d_ring_recess(
        a, center=(1.42, -0.78, 0.03), size=0.22, depth=0.036, ring_r=0.060,
        pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
    )
    t3.add_cable_gland_junction_box(
        a, center=(1.22, -0.22, -0.52), width=0.28, height=0.22, depth=0.085, glands_bottom=4, glands_side=1,
        box_mat="frame", lid_mat="hull", led_mat="emi_amber",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-1.55, -0.24, 0.92), width=0.30, height=0.22, depth=0.042, cols=4, rows=2,
        panel_mat="hull", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )


# ===========================================================================
# PART 6: `mk_int_tactical_console` -> 4 RADICALLY DISTINCT VARIANTS
# ===========================================================================
def build_console_core_luxury(b: VariantBuilder) -> None:
    """Sleek Curved Executive Concierge Desk: Monolithic curved ceramic wrap, brushed-gold ribs & floating frameless glass UI."""
    # Keep internal skeleton & keypad geometry, strip chunky monitor hoods & rugged legs
    b.include_part(
        mk.build_mk_int_tactical_console,
        strip_boxes=[
            ((-1.15, -0.10, 0.92), (1.15, 0.45, 1.56), None),  # replace upper monitor bridge w/ floating frameless glass!
        ],
        mat_remap=REMAP_LUXURY,
    )
    # Swept sculpted curved monolithic white-ceramic executive reception wrap apron!
    n_arc = 14
    arc_pts_out = []
    arc_pts_in = []
    for i in range(n_arc + 1):
        t = i / n_arc
        ang = -math.pi * 0.40 + math.pi * 0.80 * t
        arc_pts_out.append((math.sin(ang) * 1.24, 0.48 - math.cos(ang) * 0.98))
        arc_pts_in.append((math.sin(ang) * 1.06, 0.48 - math.cos(ang) * 0.82))
    # Build swept curved apron wall along front/sides of desk
    for i in range(n_arc):
        p0, p1 = arc_pts_out[i], arc_pts_out[i + 1]
        q0, q1 = arc_pts_in[i], arc_pts_in[i + 1]
        poly = [p0, p1, q1, q0]
        b.extrude_poly(poly, 0.78, axis="Z", center=(0.0, 0.0, 0.44), mat="mkv_white_ceramic", bucket="plate")
        # Curved brushed-gold horizontal inlay band + recessed indirect teal light cove!
        mid_x = (p0[0] + p1[0]) * 0.5
        mid_y = (p0[1] + p1[1]) * 0.5
        seg_l = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) + 0.02
        yaw = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        b.box((mid_x, mid_y, 0.66), (seg_l, 0.05, 0.055), "mkv_brushed_gold", bucket="fine", rot=(0.0, 0.0, yaw))
        b.box((mid_x, mid_y, 0.08), (seg_l, 0.04, 0.032), "mkv_emissive_teal", bucket="raw", rot=(0.0, 0.0, yaw))
    # Dark polished obsidian marble executive desktop inlay
    b.chamfer_box((0.0, -0.02, 0.845), (2.28, 0.88, 0.045), cut=0.14, mat="mkv_dark_marble", bucket="plate")
    # 3 sleek floating obsidian-backed OLED concierge screens on sculpted brushed-gold stems (ZERO translucent glass!)
    lux_screens = [
        (-0.72, 0.14, 1.22, 0.64, 0.44, math.radians(-20), "flight_departures"),
        ( 0.00, 0.22, 1.25, 0.76, 0.48, 0.0,               "nav_starchart"),
        (+0.72, 0.14, 1.22, 0.64, 0.44, math.radians(+20), "subspace_comms"),
    ]
    for sx, sy, sz, sw, sh, yaw, tile in lux_screens:
        b.push_xform(Matrix.Translation(Vector((sx, sy, sz))) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(math.radians(-8), 4, "X"))
        # Opaque dark-anodized obsidian OLED chassis backing + brushed-gold perimeter lip
        b.box((0.0, 0.012, 0.0), (sw + 0.06, 0.016, sh + 0.06), "mkv_obsidian_glaze", bucket="mech")
        b.box((0.0, 0.012, -sh * 0.5 - 0.032), (sw + 0.06, 0.024, 0.022), "mkv_brushed_gold", bucket="fine")
        b.box((0.0, 0.012, +sh * 0.5 + 0.032), (sw + 0.06, 0.022, 0.016), "mkv_brushed_gold", bucket="fine")
        b.atlas_quad((0.0, -0.002, 0.0), sw, sh, atlas="ui", region=tile, facing="-Y")
        b.cylinder((0.0, 0.02, -0.34), 0.022, 0.28, "mkv_brushed_gold", segs=16, bucket="smooth")
        b.pop_xform()

    # Wave 6I Tier-3 Core Luxury Detailing (strictly within [-1.20..1.20, -0.52..0.55, 0.00..1.51])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_LUXURY)
    t3.add_keypad_access_terminal(
        a, center=(0.76, -0.24, 0.88), width=0.18, height=0.22, depth=0.035,
        rot=(math.radians(-78.0), 0.0, 0.0), housing_mat="gunmetal", recess_mat="dark",
        key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_warm",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-0.76, -0.22, 0.88), width=0.26, height=0.18, depth=0.032, cols=4, rows=2,
        rot=(math.radians(-78.0), 0.0, 0.0), panel_mat="ceramic", frame_mat="brass",
        lever_mat="chrome", guard_mat="accent_red", led_mat="emi_cyan",
    )
    t3.add_holo_projector_emitter_lens(
        a, center=(0.0, -0.18, 0.88), radius=0.075, height=0.055,
        housing_mat="brass", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_cyan",
    )
    t3.add_angled_louver_vent_grille(
        a, center=(0.0, 0.46, 0.44), width=0.84, height=0.34, depth=0.05,
        blade_count=6, angle_deg=24.0, rot=(0.0, 0.0, math.pi),
        frame_mat="gunmetal", blade_mat="brass", plenum_mat="dark",
    )
    t3.add_cable_gland_junction_box(
        a, center=(-0.68, 0.44, 0.36), width=0.24, height=0.20, depth=0.075, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
    )
    t3.add_cooling_fin_heatsink_block(
        a, center=(0.68, 0.44, 0.40), width=0.38, depth=0.08, height=0.28, fin_count=10,
        rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
    )


def build_console_military_heavy(b: VariantBuilder) -> None:
    """Armored Tactical C2 Battle Station: ERA blast shields around desk, heavy armored combat-visor monitor hood & strobe."""
    b.include_part(mk.build_mk_int_tactical_console, mat_remap=REMAP_MILITARY)
    # Thick angled ERA ballistic blast shields bolting around the sides & front knee wings!
    for sx in (-1.0, 1.0):
        b.reactive_armor_brick((sx * 1.18, 0.08, 0.48), (0.94, 0.18, 0.78), tilt_x_deg=12.0,
                               mat="mkv_olive_armor", frame_mat="mkv_blast_steel", rot=(0.0, 0.0, sx * math.pi * 0.5))
        # Armored combat-visor hinged blast-shutter side wings enclosing the 3 tactical monitors!
        b.chamfer_box((sx * 1.14, 0.06, 1.20), (0.12, 0.58, 0.68), cut=0.04, mat="mkv_olive_armor", bucket="plate",
                      rot=(0.0, 0.0, sx * 0.24))
        b.clevis_yoke((sx * 1.06, -0.38, 0.06), rot=(math.pi * 0.5, 0.0, 0.0), width=0.20, depth=0.14, pin_r=0.024, mat="mkv_blast_steel")
    # Massive chamfered overhanging armored combat-visor blast brow hood over all 3 displays!
    b.chamfer_box((0.0, 0.14, 1.54), (2.28, 0.62, 0.16), cut=0.05, mat="mkv_olive_armor", bucket="heavy", axis="X")
    b.bolt_row((-0.96, -0.18, 1.54), (0.96, -0.18, 1.54), 7, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.015, mat="mk_chrome")
    # Armored roll-bar guard + tactical red alert strobe beacon on top of hood!
    b.tube((-1.10, -0.14, 0.86), (-1.10, -0.14, 1.52), 0.028, "mkv_blast_steel", segs=10, bucket="smooth")
    b.tube((+1.10, -0.14, 0.86), (+1.10, -0.14, 1.52), 0.028, "mkv_blast_steel", segs=10, bucket="smooth")
    b.tactical_strobe((0.88, 0.06, 1.62), scale=0.88)
    # Armored rear radiator louver cage on back of console
    for gx in (-0.64, -0.32, 0.0, 0.32, 0.64):
        b.tube((gx, 0.52, 0.14), (gx, 0.52, 0.74), 0.014, "mkv_blast_steel", segs=8, bucket="smooth")

    # Wave 6I Tier-3 Military Heavy Detailing (strictly within [-1.34..1.34, -0.53..0.55, 0.00..1.83])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_MILITARY)
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-0.74, -0.18, 0.87), width=0.28, height=0.18, depth=0.036, cols=4, rows=2,
        rot=(math.radians(-78.0), 0.0, 0.0), panel_mat="hull", frame_mat="gunmetal",
        lever_mat="chrome", guard_mat="accent_red", led_mat="emi_red",
    )
    t3.add_keypad_access_terminal(
        a, center=(0.74, -0.18, 0.87), width=0.18, height=0.22, depth=0.038,
        rot=(math.radians(-78.0), 0.0, 0.0), housing_mat="gunmetal", recess_mat="dark",
        key_mat="chrome", scan_mat="emi_red", status_mat="emi_amber",
    )
    t3.add_cooling_fin_heatsink_block(
        a, center=(0.0, 0.44, 0.44), width=0.82, depth=0.09, height=0.36, fin_count=14,
        rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(-0.76, 0.44, 0.38), width=0.24, height=0.20, depth=0.075, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_red",
    )
    t3.add_compression_latch_handle(
        a, center=(0.76, 0.44, 0.44), width=0.14, height=0.20, depth=0.036,
        rot=(0.0, 0.0, math.pi), housing_mat="dark", paddle_mat="hazard", pin_mat="chrome",
    )
    t3.add_rivet_seam_strip(
        a, p0=(-1.04, -0.14, 1.54), p1=(1.04, -0.14, 1.54),
        width=0.044, thick=0.009, pitch=0.14, up=(0.0, -1.0, 0.0),
        strip_mat="gunmetal", groove_mat="dark", rivet_mat="chrome",
    )


def build_console_frontier_salvage(b: VariantBuilder) -> None:
    """Jury-Rigged Smuggler Salvage Terminal: Stripped side cheek, corrugated scrap plates, jury-rigged monitor, cables & lamp."""
    # Strip right side cheek & right monitor so we can replace with crooked jury-rigged salvage rig!
    b.include_part(
        mk.build_mk_int_tactical_console,
        strip_boxes=[
            ((0.36, -0.15, 0.92), (1.18, 0.45, 1.55), None),  # remove clean right monitor
            ((-1.15, -0.25, 0.12), (-0.98, 0.45, 0.78), {"mk_armor_hull"}),  # strip left cheek cover
        ],
        dent_boxes=[((-1.10, -0.45, 0.70), (1.10, 0.45, 0.90), 0.016, 61)],
        mat_remap=REMAP_SALVAGE,
    )
    # Welded corrugated-rust & mismatched teal scrap shield plates bolted onto desk sides!
    b.corrugated_sheet((-1.08, 0.08, 0.44), 0.76, 0.68, amp=0.022, ridges=6, mat="mkv_corrugated_rust",
                       rot=(0.0, 0.0, -math.pi * 0.5 + 0.05), warp=0.014)
    b.corrugated_sheet((1.08, 0.08, 0.44), 0.76, 0.68, amp=0.020, ridges=6, mat="mkv_scrap_teal",
                       rot=(0.0, 0.0, math.pi * 0.5 - 0.04), warp=0.014, horizontal=True)
    # Crooked jury-rigged salvaged right monitor clamped to welded rebar arm (showing cargo_manifest!)
    b.tube((0.72, 0.24, 0.82), (0.76, 0.18, 1.18), 0.024, "mkv_corrugated_rust", segs=8, bucket="smooth")
    b.push_xform(Matrix.Translation(Vector((0.74, 0.14, 1.24))) @ Matrix.Rotation(math.radians(22), 4, "Z") @ Matrix.Rotation(math.radians(-6), 4, "Y"))
    b.chamfer_box((0.0, 0.04, 0.0), (0.64, 0.09, 0.48), cut=0.02, mat="mkv_scrap_teal", bucket="mech", axis="Y")
    b.atlas_quad((0.0, -0.008, 0.0), 0.56, 0.40, atlas="ui", region="cargo_manifest", facing="-Y")
    b.pop_xform()
    # Jury-rigged external battery pack & tangled sagging Bezier jumper cables across desktop & floor!
    b.chamfer_box((-1.36, 0.18, 0.22), (0.42, 0.36, 0.42), cut=0.03, mat="mkv_corrugated_rust", bucket="mech")
    b.bezier_hose((-1.32, 0.05, 0.42), (-1.18, -0.42, 0.66), (-0.82, -0.46, 0.82), (-0.54, -0.22, 0.86),
                  radius=0.018, segs=20, mat="mkv_ind_pipe_orange", clamp_mat="mk_gunmetal", n_clamps=1)
    b.bezier_hose((-1.26, 0.22, 0.42), (-0.98, 0.42, 0.96), (0.20, 0.44, 1.08), (0.72, 0.24, 1.20),
                  radius=0.016, segs=22, mat="mk_upholstery", clamp_mat="mkv_corrugated_rust", n_clamps=2)
    # Draped folded canvas cloth on corner + glowing amber cage work-lantern on improvised bent gooseneck pipe!
    b.draped_tarp((-1.14, -0.34, 0.86), (-0.64, -0.34, 0.86), (-0.68, -0.58, 0.56), (-1.18, -0.58, 0.52),
                  sag=0.05, folds=3, mat="mkv_tarp_ochre", nx=8, ny=6, grommets=False)
    b.tube((-0.96, 0.26, 0.84), (-1.08, -0.10, 1.62), 0.018, "mk_steel_frame", segs=8, bucket="smooth")
    b.cage_lantern((-1.08, -0.14, 1.38), scale=0.82, cord_top=(-1.08, -0.10, 1.62))

    # Wave 6I Tier-3 Frontier Salvage Detailing (strictly within [-1.57..1.14, -0.58..0.55, 0.00..1.62])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_SALVAGE)
    t3.add_cable_gland_junction_box(
        a, center=(-1.36, 0.0, 0.22), width=0.24, height=0.20, depth=0.08, glands_bottom=3, glands_side=1,
        box_mat="frame", lid_mat="accent", led_mat="emi_amber",
    )
    t3.add_braided_hose_loom(
        a, p0=(-1.24, 0.14, 0.40), p1=(-0.92, 0.42, 0.62), p2=(0.14, 0.44, 0.58), p3=(0.82, 0.36, 0.80),
        radius=0.013, strands=3, segs=18, ring_segs=10, n_clamps=3,
        hose_mat="rubber", braid_mat="frame", clamp_mat="gunmetal", accent_mat="copper",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.52, -0.20, 0.86), width=0.26, height=0.18, depth=0.036, cols=4, rows=2,
        rot=(math.radians(-78.0), 0.0, 0.0), panel_mat="hull", frame_mat="frame",
        lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(-0.38, 0.42, 0.52), pipe_r=0.048, bend_r=0.10, angle_deg=90.0, bolt_count=6,
        rot=(0.0, 0.0, math.pi), pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_recessed_hex_bolt_plate(
        a, center=(0.36, 0.44, 0.44), width=0.38, height=0.28, thick=0.014, cols=3, rows=2,
        rot=(math.pi * 0.5, 0.0, math.pi), plate_mat="frame", bolt_mat="chrome", recess_mat="dark",
    )


def build_console_industrial_heavy(b: VariantBuilder) -> None:
    """Industrial Refinery Control Desk: Kitbashed switchgear flank, pipe manifold w/ valve, radiator heat-sink & roll-cage."""
    b.include_part(mk.build_mk_int_tactical_console, mat_remap=REMAP_INDUSTRIAL)
    # Override screens with refinery telemetry UI tiles
    for sx, sy, sz, sw, sh, yaw, tile in (
        (-0.68, 0.155, 1.18, 0.62, 0.44, math.radians(-18), "ore_refinery"),
        ( 0.00, 0.215, 1.20, 0.70, 0.48, 0.0,               "reactor_core"),
        (+0.68, 0.155, 1.18, 0.62, 0.44, math.radians(+18), "deep_core_bore"),
    ):
        b.push_xform(Matrix.Translation(Vector((sx, sy, sz))) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(math.radians(-10), 4, "X"))
        b.atlas_quad((0.0, -0.006, 0.0), sw, sh, atlas="ui", region=tile, facing="-Y")
        b.pop_xform()
    # KITBASH 1: Miniaturized `mk_switchgear_box` breaker cabinet bolted onto right flank!
    b.include_part(
        mk.build_mk_switchgear_box,
        loc=(1.36, 0.14, 0.0),
        scale=(0.50, 0.56, 0.58),
        mat_remap={"mk_armor_hull": "mkv_ind_cast"},
    )
    # KITBASH 2: Pressurized coolant pipe + red valve + gauge slice from `mk_pipe_bundle_4m` on left/rear!
    b.include_part(
        mk.build_mk_pipe_bundle_4m,
        loc=(-1.24, 0.12, 0.56),
        rot_deg=(0.0, 0.0, 90.0),
        scale=(0.30, 0.52, 0.52),
        keep_box=((-1.35, -0.80, -0.80), (1.35, 0.80, 0.80)),
        mat_remap={"mk_armor_hull": "mkv_ind_cast", "mk_accent_paint": "mkv_ind_pipe_orange"},
    )
    # KITBASH 3: Compact glowing `mk_radiator_fin_bank` heat-exchanger in lower rear bay!
    b.include_part(
        mk.build_mk_radiator_fin_bank,
        loc=(0.0, 0.48, 0.04),
        scale=(0.48, 0.34, 0.34),
        mat_remap={"mk_armor_hull": "mkv_ind_cast"},
    )
    # Heavy yellow/black tubular hazard crash roll-cage framing the console (clear desktop & screens!) + pad-eyes!
    b.hazard_bumper((-1.14, -0.50, 0.14), (1.14, -0.50, 0.14), radius=0.032, segments=9)
    for sx in (-1.14, 1.14):
        b.hazard_bumper((sx, -0.50, 0.04), (sx, -0.50, 1.54), radius=0.030, segments=6)
        b.tube((sx, -0.50, 1.54), (sx, 0.36, 1.54), 0.030, "mk_gunmetal", segs=10, bucket="smooth")
        b.lifting_padeye((sx * 0.85, 0.28, 1.56), scale=0.82)
    b.hazard_bumper((-1.14, -0.50, 1.54), (1.14, -0.50, 1.54), radius=0.030, segments=9)

    # Wave 6I Tier-3 Industrial Heavy Detailing (strictly within [-1.40..1.74, -0.53..0.72, -0.16..1.73])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_INDUSTRIAL)
    t3.add_keypad_access_terminal(
        a, center=(-0.74, -0.18, 0.88), width=0.18, height=0.22, depth=0.036,
        rot=(math.radians(-78.0), 0.0, 0.0), housing_mat="gunmetal", recess_mat="dark",
        key_mat="ceramic", scan_mat="emi_amber", status_mat="emi_warm",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.74, -0.18, 0.88), width=0.28, height=0.18, depth=0.036, cols=4, rows=2,
        rot=(math.radians(-78.0), 0.0, 0.0), panel_mat="hull", frame_mat="gunmetal",
        lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )
    t3.add_rotary_handwheel_valve(
        a, center=(-1.22, -0.12, 0.56), radius=0.10, spokes=5, stem_h=0.11,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(1.36, -0.14, 0.72), width=0.24, height=0.20, depth=0.075, glands_bottom=3, glands_side=1,
        box_mat="frame", lid_mat="hull", led_mat="emi_amber",
    )
    t3.add_cooling_fin_heatsink_block(
        a, center=(0.68, 0.44, 0.42), width=0.42, depth=0.09, height=0.32, fin_count=12,
        rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
    )


# ===========================================================================
# PART 7: `mk_floodlight_bank` -> 4 RADICALLY DISTINCT VARIANTS
# ===========================================================================
def build_floodlight_core_luxury(b: VariantBuilder) -> None:
    """Sculpted Architectural Civic Uplight (Tier-3): Swept ceramic airfoil cowl, chrome parabolic
    baffles, machined deck anchor flange, twin elevation pistons, heatsinks & NEMA controls (ZERO glass!)."""
    # Keep swivel pedestal core, strip industrial wire lens cages & harsh glare visor
    b.include_part(
        mk.build_mk_floodlight_bank,
        strip_boxes=[
            ((-0.85, -0.40, 0.50), (0.85, -0.12, 1.18), {"mk_gunmetal", "mk_steel_dark"}),
            ((-0.85, 0.06, 0.50), (0.85, 0.38, 1.18), {"mk_gunmetal"}),
        ],
        mat_remap=REMAP_LUXURY,
    )
    # Tapered sculpted ceramic & brushed-gold civic pedestal shroud
    b.lathe([(0.34, 0.0), (0.28, 0.08), (0.22, 0.42), (0.18, 0.52), (0.14, 0.52)],
            center=(0.0, 0.0, 0.0), segs=28, mat="mkv_white_ceramic", bucket="smooth")
    b.ring((0.0, 0.0, 0.14), 0.285, 0.255, 0.045, "mkv_brushed_gold", segs=28, bucket="fine")
    b.ring((0.0, 0.0, 0.42), 0.235, 0.205, 0.038, "mkv_emissive_teal", segs=28, bucket="raw")
    # Swept aerodynamic white-ceramic luminaire wing cowl enveloping the light bank!
    b.push_xform(Matrix.Translation(Vector((0.0, 0.0, 0.84))) @ Matrix.Rotation(math.radians(-16.0), 4, "X"))
    cowl_prof = [(-0.22, -0.22), (0.18, -0.26), (0.32, -0.10), (0.34, 0.12), (0.18, 0.28), (-0.22, 0.24), (-0.26, 0.14), (-0.16, 0.14), (-0.16, -0.14), (-0.26, -0.14)]
    b.extrude_poly(cowl_prof, 1.72, axis="X", center=(0.0, 0.0, 0.0), mat="mkv_white_ceramic", bucket="plate")
    # Continuous curved brushed-gold accent trim ribs + opaque multi-bay optical diffuser baffles (ZERO glass!)
    b.chamfer_box((0.0, -0.24, 0.25), (1.68, 0.06, 0.045), cut=0.012, mat="mkv_brushed_gold", bucket="fine", axis="X")
    b.chamfer_box((0.0, -0.24, -0.23), (1.68, 0.06, 0.045), cut=0.012, mat="mkv_brushed_gold", bucket="fine", axis="X")
    b.box((0.0, -0.175, 0.0), (1.56, 0.018, 0.34), "mk_emissive_warm", bucket="raw")
    # Precision chrome & brushed-gold anti-glare cellular optical baffle grid across emitter face
    for lx in (-0.54, -0.18, 0.18, 0.54):
        b.chamfer_box((lx, -0.215, 0.0), (0.028, 0.065, 0.36), cut=0.005, mat="mkv_brushed_gold", bucket="fine")
        b.ring((lx, -0.195, 0.0), 0.125, 0.105, 0.022, "mk_chrome", segs=18, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    for lz in (-0.08, 0.08):
        b.box((0.0, -0.212, lz), (1.56, 0.048, 0.014), "mk_chrome", bucket="fine")
    for sx in (-0.84, 0.84):
        b.chamfer_box((sx, 0.04, 0.0), (0.06, 0.56, 0.52), cut=0.08, mat="mkv_brushed_gold", bucket="mech", axis="X")
    b.pop_xform()

    # Wave 4B Tier-3 AAA Hard-Surface Sub-Assemblies (strictly within [-0.87..0.87, -0.34..0.36, 0.00..1.17])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_LUXURY)
    # 1. Ground-seated machined deck anchor flange with neoprene isolation gasket & 8 hex bolts (Z=0.000)
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.0), outer_r=0.33, inner_r=0.21, height=0.072,
        bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    # 2. Twin rear thermal heatsink fin banks mounted behind luminaire cowl
    for hx in (-0.44, 0.44):
        t3.add_cooling_fin_heatsink_block(
            a, center=(hx, 0.24, 0.84), width=0.52, depth=0.11, height=0.24, fin_count=12,
            rot=(math.radians(-16.0), 0.0, math.pi), fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
    # 3. Twin telescoping elevation hydraulic actuators + braided power hose looms from base to cowl
    for sx in (-1.0, 1.0):
        t3.add_telescoping_hydraulic_piston(
            a, p0=(sx * 0.24, 0.14, 0.14), p1=(sx * 0.34, 0.14, 0.66),
            barrel_r=0.026, extend_frac=0.45, stages=2,
            barrel_mat="gunmetal", collar_mat="brass", rod_mat="chrome", seal_mat="rubber",
        )
        t3.add_braided_hose_loom(
            a,
            p0=(sx * 0.18, 0.06, 0.18), p1=(sx * 0.32, 0.20, 0.36),
            p2=(sx * 0.42, 0.24, 0.56), p3=(sx * 0.26, 0.18, 0.72),
            radius=0.012, strands=2, segs=16, ring_segs=10, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 0.85, 0.04, 0.84), width=0.26, height=0.22, thick=0.012, cols=2, rows=2,
            rot=(0.0, sx * math.pi * 0.5, 0.0), plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
    # 4. Pedestal NEMA cable gland junction box & guarded dimmer breaker panel + top optical sensor lens
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.24, 0.30), width=0.22, height=0.18, depth=0.075, glands_bottom=3, glands_side=0,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.0, -0.23, 0.28), width=0.22, height=0.16, depth=0.036, cols=4, rows=1,
        panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_cyan",
    )
    t3.add_holo_projector_emitter_lens(
        a, center=(0.0, 0.04, 1.07), radius=0.085, height=0.065,
        housing_mat="brass", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_cyan",
    )


def build_floodlight_military_heavy(b: VariantBuilder) -> None:
    """Armored Turret Searchlight: ERA turret cheeks, heavy blast-shutter visor hood, anti-glare louvers & tactical strobe."""
    b.include_part(mk.build_mk_floodlight_bank, mat_remap=REMAP_MILITARY)
    # Thick angled ERA reactive armor shields bolted solidly onto armored pedestal turret collar!
    b.chamfer_box((0.0, 0.0, 0.24), (0.58, 0.42, 0.34), cut=0.08, mat="mkv_blast_steel", bucket="heavy")
    for sx in (-0.28, 0.28):
        b.reactive_armor_brick((sx, -0.22, 0.26), (0.34, 0.14, 0.32), tilt_x_deg=16.0,
                               mat="mkv_olive_armor", frame_mat="mkv_blast_steel", rot=(0.0, 0.0, sx * 0.45))
    # Heavy chamfered armored turret blast-shutter visor hood enclosing all 4 lamps!
    b.push_xform(Matrix.Translation(Vector((0.0, 0.0, 0.82))) @ Matrix.Rotation(math.radians(-16.0), 4, "X"))
    b.chamfer_box((0.0, -0.20, 0.29), (1.68, 0.46, 0.10), cut=0.03, mat="mkv_olive_armor", bucket="heavy", axis="X")
    b.chamfer_box((0.0, -0.16, -0.27), (1.68, 0.38, 0.08), cut=0.025, mat="mkv_blast_steel", bucket="plate", axis="X")
    for sx in (-0.82, 0.82):
        b.chamfer_box((sx, -0.08, 0.0), (0.14, 0.58, 0.58), cut=0.05, mat="mkv_olive_armor", bucket="plate", axis="X")
    # Deep armored anti-glare tactical steel louver baffles across lamp faces
    for lx in (-0.54, -0.18, 0.18, 0.54):
        for bz in (-0.10, 0.0, 0.10):
            b.box((lx, -0.25, bz), (0.30, 0.14, 0.020), "mkv_blast_steel", bucket="fine")
    # Coaxial laser target-designator pod on right flank + top red tactical strobe!
    b.cylinder((0.96, -0.06, 0.12), 0.085, 0.44, "mkv_blast_steel", segs=16, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((0.96, -0.29, 0.12), 0.055, 0.02, "mk_emissive_red", segs=14, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    b.tactical_strobe((0.0, -0.06, 0.34), scale=0.88)
    b.pop_xform()
    # Heavy base tie-down lugs
    for sx in (-0.34, 0.34):
        b.clevis_yoke((sx, -0.30, 0.05), rot=(math.pi * 0.5, 0.0, 0.0), width=0.16, depth=0.12, pin_r=0.020, mat="mkv_blast_steel")

    # Wave 6I Tier-3 Military Heavy Detailing (strictly within [-0.89..1.04, -0.43..0.30, 0.00..1.36])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_MILITARY)
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.0), outer_r=0.32, inner_r=0.20, height=0.068,
        bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    for sx in (-1.0, 1.0):
        t3.add_telescoping_hydraulic_piston(
            a, p0=(sx * 0.24, 0.14, 0.18), p1=(sx * 0.32, 0.12, 0.64),
            barrel_r=0.025, extend_frac=0.45, stages=2,
            barrel_mat="gunmetal", collar_mat="hull", rod_mat="chrome", seal_mat="rubber",
        )
    t3.add_cooling_fin_heatsink_block(
        a, center=(0.0, 0.20, 0.82), width=0.88, depth=0.09, height=0.26, fin_count=14,
        rot=(math.radians(-16.0), 0.0, math.pi), fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.20, 0.28), width=0.22, height=0.18, depth=0.075, glands_bottom=3, glands_side=0,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_red",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.0, -0.22, 0.26), width=0.22, height=0.16, depth=0.036, cols=4, rows=1,
        panel_mat="hull", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_red",
    )


def build_floodlight_frontier_salvage(b: VariantBuilder) -> None:
    """Hanging Scrap-Caged Bazaar Lamp: Strips 1 pod w/ dangling wires, corrugated rain hood, rebar cage, tarp & amber lantern."""
    # Strip the far-right pod (x > 0.36) to leave an asymmetric broken/salvaged socket!
    b.include_part(
        mk.build_mk_floodlight_bank,
        strip_boxes=[((0.36, -0.35, 0.55), (0.72, 0.35, 1.15), None)],
        dent_boxes=[((-0.85, -0.30, 0.45), (0.85, 0.30, 1.15), 0.018, 71)],
        mat_remap=REMAP_SALVAGE,
    )
    # Dangling cut jumper wires sparking out of the empty right pod socket!
    b.bezier_hose((0.46, 0.04, 0.84), (0.58, -0.18, 0.62), (0.64, -0.26, 0.40), (0.54, -0.18, 0.24),
                  radius=0.014, segs=16, mat="mkv_ind_pipe_orange", clamp_mat="mk_gunmetal", n_clamps=0)
    b.bezier_hose((0.52, 0.06, 0.80), (0.66, -0.04, 0.56), (0.58, 0.14, 0.38), (0.48, 0.08, 0.28),
                  radius=0.012, segs=14, mat="mk_upholstery", clamp_mat="mk_gunmetal", n_clamps=0)
    # Bent corrugated-rust makeshift rain-hood & welded scrap-rebar guard bars across remaining pods!
    b.corrugated_sheet((-0.14, -0.18, 1.16), 1.48, 0.48, amp=0.022, ridges=9, mat="mkv_corrugated_rust",
                       rot=(math.radians(78), 0.08, 0.0), warp=0.018)
    for gz in (0.66, 0.86, 1.02):
        b.tube((-0.78, -0.32, gz), (0.38, -0.30, gz + 0.04), 0.012, "mkv_corrugated_rust", segs=8, bucket="smooth")
    # Draped sun-bleached cream canvas dust-flap over rear heat-sink fins
    b.draped_tarp((-0.72, 0.18, 1.08), (0.36, 0.18, 1.06), (0.40, 0.42, 0.56), (-0.76, 0.40, 0.58),
                  sag=0.06, folds=4, mat="mkv_tarp_cream", nx=8, ny=6)
    # Weathered glowing amber cage lantern dangling off extended left scrap-pipe arm!
    b.tube((-0.74, 0.0, 0.84), (-1.18, -0.14, 0.96), 0.020, "mk_steel_frame", segs=8, bucket="smooth")
    b.cage_lantern((-1.16, -0.14, 0.62), scale=1.02, cord_top=(-1.16, -0.14, 0.96))

    # Wave 6I Tier-3 Frontier Salvage Detailing (strictly within [-1.30..0.83, -0.42..0.45, 0.00..1.27])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_SALVAGE)
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.0), outer_r=0.30, inner_r=0.18, height=0.062,
        bolt_count=6, gusset_count=3, mat="frame", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.22, 0.28), width=0.22, height=0.18, depth=0.075, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="accent", led_mat="emi_amber",
    )
    t3.add_braided_hose_loom(
        a, p0=(-0.16, 0.16, 0.26), p1=(-0.44, 0.12, 0.48), p2=(-0.62, 0.06, 0.72), p3=(-0.74, 0.0, 0.84),
        radius=0.012, strands=2, segs=16, ring_segs=10, n_clamps=2,
        hose_mat="rubber", braid_mat="frame", clamp_mat="gunmetal", accent_mat="copper",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.0, -0.20, 0.28), width=0.20, height=0.15, depth=0.034, cols=3, rows=1,
        panel_mat="hull", frame_mat="frame", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )
    t3.add_recessed_hex_bolt_plate(
        a, center=(-0.72, 0.02, 0.84), width=0.22, height=0.20, thick=0.012, cols=2, rows=2,
        rot=(0.0, -math.pi * 0.5, 0.0), plate_mat="frame", bolt_mat="chrome", recess_mat="dark",
    )


def build_floodlight_industrial_heavy(b: VariantBuilder) -> None:
    """Twin Industrial Smelter Flood Bank: Kitbashed rear radiator core, coolant valve, ballast switchgear, roll-cage & pad-eyes."""
    b.include_part(mk.build_mk_floodlight_bank, mat_remap=REMAP_INDUSTRIAL)
    # KITBASH 1: Glowing thermal `mk_radiator_fin_bank` cooling pack bolted directly behind the floodlight yoke!
    b.include_part(
        mk.build_mk_radiator_fin_bank,
        loc=(0.0, 0.34, 0.46),
        scale=(0.44, 0.38, 0.34),
        mat_remap={"mk_armor_hull": "mkv_ind_cast"},
    )
    # KITBASH 2: Miniaturized `mk_switchgear_box` high-voltage ballast cabinet bolted to pedestal base!
    b.include_part(
        mk.build_mk_switchgear_box,
        loc=(-0.48, 0.12, 0.02),
        rot_deg=(0.0, 0.0, 22.0),
        scale=(0.38, 0.44, 0.36),
        mat_remap={"mk_armor_hull": "mkv_ind_cast"},
    )
    # KITBASH 3: High-pressure coolant feed pipe + red shutoff handwheel valve & pressure gauge!
    b.include_part(
        mk.build_mk_pipe_bundle_4m,
        loc=(0.56, 0.10, 0.36),
        rot_deg=(0.0, 90.0, 0.0),
        scale=(0.18, 0.42, 0.42),
        keep_box=((-0.85, -0.60, -0.60), (0.85, 0.60, 0.60)),
        mat_remap={"mk_armor_hull": "mkv_ind_cast", "mk_accent_paint": "mkv_ind_pipe_orange"},
    )
    # Heavy yellow/black tubular hazard crash roll-cage protecting the floodlight bank + top lifting pad-eyes!
    b.hazard_bumper((-0.94, -0.38, 1.18), (0.94, -0.38, 1.18), radius=0.032, segments=7)
    b.hazard_bumper((-0.94, -0.38, 0.44), (0.94, -0.38, 0.44), radius=0.032, segments=7)
    for sx in (-0.94, 0.94):
        b.hazard_bumper((sx, -0.38, 0.44), (sx, -0.38, 1.18), radius=0.032, segments=5)
        b.tube((sx, -0.38, 0.44), (sx, 0.34, 0.44), 0.028, "mk_gunmetal", segs=10, bucket="smooth")
        b.tube((sx, -0.38, 1.18), (sx, 0.34, 1.18), 0.028, "mk_gunmetal", segs=10, bucket="smooth")
        b.lifting_padeye((sx * 0.72, 0.08, 1.22), scale=0.84)

    # Wave 6I Tier-3 Industrial Heavy Detailing (strictly within [-0.97..0.97, -0.41..0.50, -0.08..1.39])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_INDUSTRIAL)
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.0), outer_r=0.32, inner_r=0.20, height=0.068,
        bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(0.48, -0.14, 0.32), pipe_r=0.044, bend_r=0.10, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_rotary_handwheel_valve(
        a, center=(0.56, -0.04, 0.16), radius=0.085, spokes=5, stem_h=0.11,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(-0.44, -0.12, 0.28), width=0.20, height=0.16, depth=0.07, glands_bottom=3, glands_side=0,
        box_mat="frame", lid_mat="hull", led_mat="emi_amber",
    )
    t3.add_fresnel_strobe_beacon(
        a, center=(0.0, 0.12, 1.16), radius=0.068, height=0.16, guard_posts=4,
        base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
    )


# ===========================================================================
# PART 8: `mk_comms_dish_assembly` -> 4 RADICALLY DISTINCT VARIANTS
# ===========================================================================
def build_comms_core_luxury(b: VariantBuilder) -> None:
    """Sleek Shrouded Radome Array (Tier-3): Closed aerodynamic ceramic phased-array radome,
    opaque obsidian dielectric facets, brushed-gold meridian ribs, RF emitter core, hydraulic elevation
    pistons, waveguide manifolds & machined deck anchor flange (ZERO glass, ZERO open edges!)."""
    b.include_part(mk.build_mk_comms_dish_assembly, mat_remap=REMAP_LUXURY)
    # Sleek tapered white-ceramic architectural shroud encasing the pedestal turret!
    ped_prof = [(0.56, 0.0), (0.52, 0.14), (0.40, 0.48), (0.34, 0.98), (0.38, 1.12), (0.28, 1.12)]
    b.lathe(ped_prof, center=(0.0, 0.0, 0.0), segs=32, mat="mkv_white_ceramic", bucket="smooth")
    b.ring((0.0, 0.0, 0.24), 0.49, 0.45, 0.055, "mkv_brushed_gold", segs=32, bucket="fine")
    b.ring((0.0, 0.0, 0.88), 0.38, 0.34, 0.042, "mkv_emissive_teal", segs=32, bucket="raw")
    # Sculpted swept aerodynamic white-ceramic radome shell + closed opaque phased-array collar (ZERO glass!)
    b.push_xform(Matrix.Translation(Vector((0.0, -0.18, 1.56))) @ Matrix.Rotation(math.radians(56.0), 4, "X"))
    rear_prof = [(0.14, -0.52), (0.58, -0.44), (0.94, -0.18), (1.10, 0.16), (1.12, 0.38), (1.04, 0.42), (1.00, 0.16), (0.78, -0.16), (0.40, -0.34)]
    b.lathe(rear_prof, center=(0.0, 0.0, 0.0), segs=32, mat="mkv_white_ceramic", bucket="smooth")
    # Brushed-gold equatorial rim ring + cyan indirect perimeter ring light!
    b.ring((0.0, 0.0, 0.40), 1.14, 1.03, 0.085, "mkv_brushed_gold", segs=32, bucket="mech")
    b.ring((0.0, 0.0, 0.44), 1.06, 1.01, 0.032, "mkv_emissive_teal", segs=32, bucket="raw")
    # Closed opaque dielectric phased-array concentric rings & central emitter turret (ZERO glass, closed!)
    for rr_o, rr_i, zz, rm in (
        (0.96, 0.72, 0.44, "mkv_obsidian_glaze"),
        (0.68, 0.42, 0.56, "mkv_dark_marble"),
        (0.40, 0.18, 0.70, "mkv_obsidian_glaze"),
    ):
        b.ring((0.0, 0.0, zz), rr_o, rr_i, 0.048, rm, segs=28, bucket="mech")
    # 4 sculpted brushed-gold meridian ribs arching gracefully to the central phased-array feedhorn crown
    dome_pts = [(1.04, 0.42), (0.90, 0.68), (0.62, 0.90), (0.28, 1.04), (0.14, 1.06)]
    for i in range(4):
        a_rib = i * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(a_rib), math.sin(a_rib)
        pts = [Vector((ca * r, sa * r, z)) for r, z in dome_pts]
        b.sweep_polyline(pts, radius=0.024, ring_segs=10, mat="mkv_brushed_gold", bucket="smooth")
    # Precision optical/RF feed-horn emitter spire at dome apex (100% opaque Nanite-native, preserving exact 2.07m Y reach!)
    b.lathe(
        [(0.18, 0.90), (0.14, 1.06), (0.11, 1.22), (0.06, 1.35), (0.0, 1.38)],
        center=(0.0, 0.0, 0.0), segs=22, mat="mkv_brushed_gold", bucket="smooth",
    )
    a_local = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_LUXURY)
    t3.add_holo_projector_emitter_lens(
        a_local, center=(0.0, 0.0, 1.18), radius=0.14, height=0.14,
        housing_mat="brass", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_cyan",
    )
    b.pop_xform()

    # Wave 4B Tier-3 AAA Hard-Surface Sub-Assemblies (strictly within [-1.14..1.14, -1.33..0.74, 0.00..2.75])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_LUXURY)
    # 1. Heavy ground-seated machined deck anchor flange w/ 12 bolts & 6 gussets (Z=0.000)
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.0), outer_r=0.58, inner_r=0.40, height=0.095,
        bolt_count=12, gusset_count=6, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    # 2. Twin telescoping elevation hydraulic actuators + braided RF waveguide hose looms
    for sx in (-1.0, 1.0):
        t3.add_telescoping_hydraulic_piston(
            a, p0=(sx * 0.42, 0.14, 0.34), p1=(sx * 0.48, -0.02, 1.24),
            barrel_r=0.036, extend_frac=0.46, stages=2,
            barrel_mat="gunmetal", collar_mat="brass", rod_mat="chrome", seal_mat="rubber",
        )
        t3.add_braided_hose_loom(
            a,
            p0=(sx * 0.32, 0.24, 0.24), p1=(sx * 0.56, 0.42, 0.62),
            p2=(sx * 0.54, 0.36, 1.04), p3=(sx * 0.28, 0.14, 1.24),
            radius=0.016, strands=2, segs=18, ring_segs=10, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 0.39, 0.0, 0.62), width=0.26, height=0.22, thick=0.016, cols=2, rows=2,
            rot=(0.0, sx * math.pi * 0.5, 0.0), plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
    # 3. Rear flanged RF coolant pipe elbow manifold + cooling fin heatsink bank
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(0.0, 0.38, 0.68), pipe_r=0.044, bend_r=0.14, angle_deg=90.0, bolt_count=6,
        rot=(0.0, 0.0, math.pi * 0.5), pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_cooling_fin_heatsink_block(
        a, center=(0.0, 0.46, 0.96), width=0.44, depth=0.12, height=0.26, fin_count=12,
        rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
    )
    # 4. Pedestal telemetry toggle breaker panel + NEMA cable gland junction box + Fresnel aviation strobe
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.0, -0.40, 0.60), width=0.30, height=0.22, depth=0.042, cols=4, rows=2,
        panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_cyan",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.42, 0.36), width=0.26, height=0.20, depth=0.085, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
    )
    t3.add_fresnel_strobe_beacon(
        a, center=(0.0, 0.48, 1.12), radius=0.075, height=0.18, guard_posts=4,
        base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_cyan",
    )


def build_comms_military_heavy(b: VariantBuilder) -> None:
    """Armored Military Phased-ECM Dish: ERA pedestal skirts, armored rim collar petals, twin flanking ECM pods & strobe."""
    b.include_part(mk.build_mk_comms_dish_assembly, mat_remap=REMAP_MILITARY)
    # 4 angled ERA reactive armor skirt plates surrounding the azimuth pedestal!
    for i in range(4):
        ang = i * math.pi * 0.5 + math.pi * 0.25
        cx, cy = math.cos(ang) * 0.52, math.sin(ang) * 0.52
        b.reactive_armor_brick((cx, cy, 0.48), (0.62, 0.16, 0.66), tilt_x_deg=14.0,
                               mat="mkv_olive_armor", frame_mat="mkv_blast_steel", rot=(0.0, 0.0, ang + math.pi * 0.5))
    # Twin flanking armored Phased-ECM transmitter pod arrays mounted to the elevation yoke!
    for sx in (-0.86, 0.86):
        b.beam((sx * 0.42, 0.04, 1.24), (sx, 0.04, 1.24), 0.12, 0.14, "mkv_blast_steel", bucket="mech")
        b.chamfer_box((sx, -0.02, 1.32), (0.44, 0.36, 0.78), cut=0.06, mat="mkv_olive_armor", bucket="plate")
        b.chamfer_box((sx, -0.20, 1.32), (0.34, 0.06, 0.62), cut=0.03, mat="mk_ceramic_tile", bucket="fine", axis="Y")
        for gz in (1.08, 1.24, 1.40, 1.56):
            b.box((sx, -0.24, gz), (0.32, 0.022, 0.024), "mkv_blast_steel", bucket="fine")
    # 6 bolted armored blast-shutter collar petals shielding the parabolic dish perimeter!
    b.push_xform(Matrix.Translation(Vector((0.0, -0.18, 1.56))) @ Matrix.Rotation(math.radians(56.0), 4, "X"))
    for i in range(6):
        a = i * math.pi / 3.0
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        b.chamfer_box((0.0, -1.04, 0.46), (0.86, 0.16, 0.38), cut=0.04, mat="mkv_olive_armor", bucket="plate",
                      rot=(math.radians(-18), 0.0, 0.0))
        b.bolt_row((-0.30, -1.13, 0.46), (0.30, -1.13, 0.46), 3, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.014, mat="mk_chrome")
        b.pop_xform()
    b.pop_xform()
    # Top tactical red strobe on counterweight + heavy base tie-down lugs
    b.tactical_strobe((0.0, 0.58, 1.18), scale=1.05)
    for sx in (-0.48, 0.48):
        b.clevis_yoke((sx, -0.52, 0.10), rot=(math.pi * 0.5, 0.0, 0.0), width=0.20, depth=0.16, pin_r=0.026, mat="mkv_blast_steel")

    # Wave 6I Tier-3 Military Heavy Detailing (strictly within [-1.20..1.20, -1.31..0.74, 0.00..2.80])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_MILITARY)
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.0), outer_r=0.58, inner_r=0.40, height=0.09,
        bolt_count=12, gusset_count=6, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    for sx in (-1.0, 1.0):
        t3.add_telescoping_hydraulic_piston(
            a, p0=(sx * 0.40, 0.16, 0.36), p1=(sx * 0.46, 0.02, 1.18),
            barrel_r=0.034, extend_frac=0.46, stages=2,
            barrel_mat="gunmetal", collar_mat="hull", rod_mat="chrome", seal_mat="rubber",
        )
        t3.add_cooling_fin_heatsink_block(
            a, center=(sx * 0.86, 0.18, 1.32), width=0.34, depth=0.09, height=0.42, fin_count=10,
            rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.46, 0.54), width=0.26, height=0.22, depth=0.085, glands_bottom=4, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_red",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.0, -0.46, 0.62), width=0.28, height=0.20, depth=0.042, cols=4, rows=2,
        panel_mat="hull", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_red",
    )


def build_comms_frontier_salvage(b: VariantBuilder) -> None:
    """Patched Scrap Dish w/ Exposed Coax: Strips dish rim wedge, rivets corrugated patches, looping coax, tarp & cage lantern."""
    # Strip upper-right wedge of outer dish reflector rim to expose skeletal stiffening ribs!
    b.include_part(
        mk.build_mk_comms_dish_assembly,
        strip_boxes=[((0.18, -1.20, 1.85), (1.15, -0.05, 2.75), {"mk_armor_hull"})],
        dent_boxes=[((-1.05, -1.10, 0.90), (1.05, 0.50, 2.65), 0.022, 83)],
        mat_remap=REMAP_SALVAGE,
    )
    # 2 mismatched riveted corrugated-rust & faded-teal scrap-metal patch plates across the dish face!
    b.push_xform(Matrix.Translation(Vector((0.0, -0.18, 1.56))) @ Matrix.Rotation(math.radians(56.0), 4, "X"))
    b.corrugated_sheet((0.44, 0.38, 0.24), 0.78, 0.64, amp=0.020, ridges=7, mat="mkv_corrugated_rust",
                       rot=(math.radians(74), 0.0, math.radians(-38)), warp=0.016)
    b.corrugated_sheet((-0.46, -0.34, 0.22), 0.72, 0.56, amp=0.018, ridges=6, mat="mkv_scrap_teal",
                       rot=(math.radians(102), 0.0, math.radians(32)), warp=0.014, horizontal=True)
    # Jury-rigged welded scrap-pipe cross-brace propping the feed-horn tripod
    b.tube((0.68, -0.52, 0.30), (0.06, -0.04, 0.84), 0.024, "mkv_corrugated_rust", segs=8, bucket="smooth")
    b.pop_xform()
    # Draped weathered canvas dust-tarp cover strapped over servo yoke & counterweight!
    b.draped_tarp((-0.44, -0.08, 1.46), (0.44, -0.08, 1.46), (0.48, 0.84, 1.18), (-0.48, 0.84, 1.14),
                  sag=0.10, folds=4, mat="mkv_tarp_ochre", nx=10, ny=8)
    # Heavy looping exposed Bezier coax RF cables dangling wildly down to the base!
    b.bezier_hose((-0.34, -0.12, 1.38), (-0.86, -0.36, 0.96), (-0.78, -0.28, 0.28), (-0.28, -0.18, 0.18),
                  radius=0.026, segs=22, mat="mk_upholstery", clamp_mat="mkv_corrugated_rust", n_clamps=2)
    b.bezier_hose((0.36, 0.14, 1.44), (0.88, -0.22, 1.02), (0.82, -0.14, 0.34), (0.34, 0.10, 0.22),
                  radius=0.020, segs=20, mat="mkv_ind_pipe_orange", clamp_mat="mk_gunmetal", n_clamps=2)
    # Weathered glowing amber cage lantern hanging off rear counterweight boom!
    b.tube((0.0, 0.56, 1.08), (-0.52, 0.68, 1.16), 0.020, "mk_steel_frame", segs=8, bucket="smooth")
    b.cage_lantern((-0.52, 0.68, 0.82), scale=1.02, cord_top=(-0.52, 0.68, 1.16))

    # Wave 6I Tier-3 Frontier Salvage Detailing (strictly within [-1.05..1.04, -1.11..0.87, 0.00..2.66])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_SALVAGE)
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.0), outer_r=0.54, inner_r=0.38, height=0.085,
        bolt_count=8, gusset_count=4, mat="frame", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, -0.40, 0.58), width=0.26, height=0.22, depth=0.08, glands_bottom=4, glands_side=1,
        box_mat="frame", lid_mat="accent", led_mat="emi_amber",
    )
    t3.add_braided_hose_loom(
        a, p0=(-0.22, -0.34, 0.54), p1=(-0.58, -0.18, 0.82), p2=(-0.52, 0.22, 1.12), p3=(-0.18, 0.34, 1.24),
        radius=0.015, strands=3, segs=18, ring_segs=10, n_clamps=3,
        hose_mat="rubber", braid_mat="frame", clamp_mat="gunmetal", accent_mat="copper",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.0, 0.42, 0.64), width=0.26, height=0.20, depth=0.04, cols=4, rows=2,
        rot=(0.0, 0.0, math.pi), panel_mat="hull", frame_mat="frame", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )
    t3.add_recessed_hex_bolt_plate(
        a, center=(0.38, 0.0, 0.56), width=0.26, height=0.24, thick=0.014, cols=2, rows=2,
        rot=(0.0, math.pi * 0.5, 0.0), plate_mat="frame", bolt_mat="chrome", recess_mat="dark",
    )


def build_comms_industrial_heavy(b: VariantBuilder) -> None:
    """Industrial Telemetry Sensor Tower: Kitbashed catwalk waist ring, switchgear amp, pipe manifold, radiator & bumpers."""
    b.include_part(mk.build_mk_comms_dish_assembly, mat_remap=REMAP_INDUSTRIAL)
    # KITBASH 1: Walkable `mk_catwalk_grate_4m` maintenance inspection collar deck bolted around pedestal waist!
    b.include_part(
        mk.build_mk_catwalk_grate_4m,
        loc=(0.0, -0.28, 0.72),
        scale=(0.46, 0.76, 0.54),
        keep_box=((-1.95, -0.78, -0.32), (1.95, 0.78, 0.30)),
        mat_remap=REMAP_INDUSTRIAL,
    )
    # KITBASH 2: Scaled `mk_switchgear_box` RF amplifier & telemetry cabinet bolted to left pedestal flank!
    b.include_part(
        mk.build_mk_switchgear_box,
        loc=(-0.64, 0.06, 0.04),
        rot_deg=(0.0, 0.0, 26.0),
        scale=(0.44, 0.48, 0.52),
        mat_remap={"mk_armor_hull": "mkv_ind_cast"},
    )
    # KITBASH 3: Pressurized waveguide/coolant pipe manifold + red shutoff valve & gauge (`mk_pipe_bundle_4m`) on right flank!
    b.include_part(
        mk.build_mk_pipe_bundle_4m,
        loc=(0.56, 0.08, 0.72),
        rot_deg=(0.0, 90.0, 0.0),
        scale=(0.34, 0.50, 0.50),
        keep_box=((-1.60, -0.80, -0.80), (1.60, 0.80, 0.80)),
        mat_remap={"mk_armor_hull": "mkv_ind_cast", "mk_accent_paint": "mkv_ind_pipe_orange"},
    )
    # KITBASH 4: Glowing thermal `mk_radiator_fin_bank` heat-rejection pack bolted onto the rear counterweight!
    b.include_part(
        mk.build_mk_radiator_fin_bank,
        loc=(0.0, 0.78, 0.68),
        scale=(0.38, 0.40, 0.36),
        mat_remap={"mk_armor_hull": "mkv_ind_cast"},
    )
    # Heavy yellow/black hazard bumper guard rails around pedestal base + crane lifting pad-eyes!
    b.hazard_bumper((-0.96, -0.78, 0.14), (0.96, -0.78, 0.14), radius=0.040, segments=7)
    for sx in (-0.92, 0.92):
        b.hazard_bumper((sx, -0.78, 0.14), (sx, 0.68, 0.14), radius=0.038, segments=5)
        b.lifting_padeye((sx * 0.52, -0.50, 0.76), scale=0.95)

    # Wave 6I Tier-3 Industrial Heavy Detailing (strictly within [-1.05..1.05, -1.11..0.94, -0.10..2.66])
    a = t3.Tier3Adapter(b, palette=_MKV_T3_PALETTE_INDUSTRIAL)
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.0), outer_r=0.56, inner_r=0.38, height=0.09,
        bolt_count=12, gusset_count=6, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(0.56, -0.26, 0.78), pipe_r=0.048, bend_r=0.10, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_rotary_handwheel_valve(
        a, center=(0.56, -0.16, 0.42), radius=0.10, spokes=5, stem_h=0.11,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, -0.44, 0.44), width=0.26, height=0.22, depth=0.08, glands_bottom=4, glands_side=1,
        box_mat="frame", lid_mat="hull", led_mat="emi_amber",
    )
    t3.add_fresnel_strobe_beacon(
        a, center=(0.0, 0.62, 1.24), radius=0.072, height=0.17, guard_posts=4,
        base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
    )


# ===========================================================================
# COMPLETE 32-VARIANT REGISTRY (`8 Base Parts x 4 Cultures`)
# ===========================================================================
VARIANT_CATALOG: list[dict[str, Any]] = [
    # 1. mk_armor_panel_4m
    {"id": "mk_armor_panel_4m__core_luxury",      "base_id": "mk_armor_panel_4m",      "culture": "core_luxury",      "title": "Luxury Ceramic Wall",    "builder": build_armor_panel_core_luxury},
    {"id": "mk_armor_panel_4m__military_heavy",   "base_id": "mk_armor_panel_4m",      "culture": "military_heavy",   "title": "Reactive-Armor Wall",    "builder": build_armor_panel_military_heavy},
    {"id": "mk_armor_panel_4m__frontier_salvage", "base_id": "mk_armor_panel_4m",      "culture": "frontier_salvage", "title": "Patched Salvage Wall",   "builder": build_armor_panel_frontier_salvage},
    {"id": "mk_armor_panel_4m__industrial_heavy", "base_id": "mk_armor_panel_4m",      "culture": "industrial_heavy", "title": "Pipe-Manifold Wall",     "builder": build_armor_panel_industrial_heavy},
    # 2. mk_ballistic_window_4m
    {"id": "mk_ballistic_window_4m__core_luxury",      "base_id": "mk_ballistic_window_4m", "culture": "core_luxury",      "title": "Panoramic Atrium Win",   "builder": build_window_core_luxury},
    {"id": "mk_ballistic_window_4m__military_heavy",   "base_id": "mk_ballistic_window_4m", "culture": "military_heavy",   "title": "Armored Pillbox Visor",  "builder": build_window_military_heavy},
    {"id": "mk_ballistic_window_4m__frontier_salvage", "base_id": "mk_ballistic_window_4m", "culture": "frontier_salvage", "title": "Shutter+Tarp Window",    "builder": build_window_frontier_salvage},
    {"id": "mk_ballistic_window_4m__industrial_heavy", "base_id": "mk_ballistic_window_4m", "culture": "industrial_heavy", "title": "Caged Thermal Window",   "builder": build_window_industrial_heavy},
    # 3. mk_int_bulkhead_frame
    {"id": "mk_int_bulkhead_frame__core_luxury",      "base_id": "mk_int_bulkhead_frame",  "culture": "core_luxury",      "title": "Civic Glass Portal",     "builder": build_bulkhead_core_luxury},
    {"id": "mk_int_bulkhead_frame__military_heavy",   "base_id": "mk_int_bulkhead_frame",  "culture": "military_heavy",   "title": "Blast-Lock Portal",      "builder": build_bulkhead_military_heavy},
    {"id": "mk_int_bulkhead_frame__frontier_salvage", "base_id": "mk_int_bulkhead_frame",  "culture": "frontier_salvage", "title": "Welded Scrap Portal",    "builder": build_bulkhead_frontier_salvage},
    {"id": "mk_int_bulkhead_frame__industrial_heavy", "base_id": "mk_int_bulkhead_frame",  "culture": "industrial_heavy", "title": "Hazard Airlock Portal",  "builder": build_bulkhead_industrial_heavy},
    # 4. mk_warren_truss_4m
    {"id": "mk_warren_truss_4m__core_luxury",      "base_id": "mk_warren_truss_4m",     "culture": "core_luxury",      "title": "Shrouded Aero Truss",    "builder": build_truss_core_luxury},
    {"id": "mk_warren_truss_4m__military_heavy",   "base_id": "mk_warren_truss_4m",     "culture": "military_heavy",   "title": "Armored Viaduct Truss",  "builder": build_truss_military_heavy},
    {"id": "mk_warren_truss_4m__frontier_salvage", "base_id": "mk_warren_truss_4m",     "culture": "frontier_salvage", "title": "Bent-Cable Truss",       "builder": build_truss_frontier_salvage},
    {"id": "mk_warren_truss_4m__industrial_heavy", "base_id": "mk_warren_truss_4m",     "culture": "industrial_heavy", "title": "Pipe-Carrier Truss",     "builder": build_truss_industrial_heavy},
    # 5. mk_maint_balcony_4m
    {"id": "mk_maint_balcony_4m__core_luxury",      "base_id": "mk_maint_balcony_4m",    "culture": "core_luxury",      "title": "Glass VIP Balcony",      "builder": build_balcony_core_luxury},
    {"id": "mk_maint_balcony_4m__military_heavy",   "base_id": "mk_maint_balcony_4m",    "culture": "military_heavy",   "title": "Armored Gunner Deck",    "builder": build_balcony_military_heavy},
    {"id": "mk_maint_balcony_4m__frontier_salvage", "base_id": "mk_maint_balcony_4m",    "culture": "frontier_salvage", "title": "Awning Bazaar Deck",     "builder": build_balcony_frontier_salvage},
    {"id": "mk_maint_balcony_4m__industrial_heavy", "base_id": "mk_maint_balcony_4m",    "culture": "industrial_heavy", "title": "Valve-Manifold Deck",    "builder": build_balcony_industrial_heavy},
    # 6. mk_int_tactical_console
    {"id": "mk_int_tactical_console__core_luxury",      "base_id": "mk_int_tactical_console", "culture": "core_luxury",      "title": "Executive Desk",         "builder": build_console_core_luxury},
    {"id": "mk_int_tactical_console__military_heavy",   "base_id": "mk_int_tactical_console", "culture": "military_heavy",   "title": "Armored C2 Station",     "builder": build_console_military_heavy},
    {"id": "mk_int_tactical_console__frontier_salvage", "base_id": "mk_int_tactical_console", "culture": "frontier_salvage", "title": "Salvage Terminal",       "builder": build_console_frontier_salvage},
    {"id": "mk_int_tactical_console__industrial_heavy", "base_id": "mk_int_tactical_console", "culture": "industrial_heavy", "title": "Refinery Control Desk",  "builder": build_console_industrial_heavy},
    # 7. mk_floodlight_bank
    {"id": "mk_floodlight_bank__core_luxury",      "base_id": "mk_floodlight_bank",     "culture": "core_luxury",      "title": "Civic Aero Uplight",     "builder": build_floodlight_core_luxury},
    {"id": "mk_floodlight_bank__military_heavy",   "base_id": "mk_floodlight_bank",     "culture": "military_heavy",   "title": "Armored Searchlight",    "builder": build_floodlight_military_heavy},
    {"id": "mk_floodlight_bank__frontier_salvage", "base_id": "mk_floodlight_bank",     "culture": "frontier_salvage", "title": "Scrap Bazaar Lamp",      "builder": build_floodlight_frontier_salvage},
    {"id": "mk_floodlight_bank__industrial_heavy", "base_id": "mk_floodlight_bank",     "culture": "industrial_heavy", "title": "Smelter Flood Bank",     "builder": build_floodlight_industrial_heavy},
    # 8. mk_comms_dish_assembly
    {"id": "mk_comms_dish_assembly__core_luxury",      "base_id": "mk_comms_dish_assembly", "culture": "core_luxury",      "title": "Shrouded Radome",        "builder": build_comms_core_luxury},
    {"id": "mk_comms_dish_assembly__military_heavy",   "base_id": "mk_comms_dish_assembly", "culture": "military_heavy",   "title": "Armored Phased-ECM",     "builder": build_comms_military_heavy},
    {"id": "mk_comms_dish_assembly__frontier_salvage", "base_id": "mk_comms_dish_assembly", "culture": "frontier_salvage", "title": "Patched Scrap Dish",     "builder": build_comms_frontier_salvage},
    {"id": "mk_comms_dish_assembly__industrial_heavy", "base_id": "mk_comms_dish_assembly", "culture": "industrial_heavy", "title": "Telemetry Sensor Tower", "builder": build_comms_industrial_heavy},
]

VARIANT_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in VARIANT_CATALOG}


def variant_id(base_id: str, culture: str) -> str:
    return f"{base_id}__{culture}"


def build_variant_kit_cache(
    *,
    export_dir: str | None = None,
    include_bases: bool = True,
    extra_base_ids: list[str] | None = None,
    part_ids: list[str] | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, dict[str, bpy.types.Material]], dict[str, Any]]:
    """Builds and caches the 8 base `micro_kit` parts + all 32 culture-variant Mesh datablocks.

    Each variant is built with its dedicated culture PBR material palette so
    both individual `.glb` exports and renders look authentic out of the box,
    while preserving `mesh['mk_slot_keys']` for runtime `MicroAssembler` overrides.
    """
    wanted = set(part_ids) if part_ids else None
    active_specs = [s for s in VARIANT_CATALOG if wanted is None or s["id"] in wanted]
    needed_cultures = {s["culture"] for s in active_specs}
    culture_mats: dict[str, dict[str, bpy.types.Material]] = {
        **({"studio": build_variant_materials("studio")} if include_bases else {}),
        **{c: build_variant_materials(c) for c in CULTURES if wanted is None or c in needed_cultures},
    }

    cache: dict[str, bpy.types.Mesh] = {}
    base_stats: dict[str, dict[str, Any]] = {}

    if include_bases:
        ids_to_build = list(BASE_PART_IDS)
        for pid in (extra_base_ids or []):
            if pid not in ids_to_build:
                ids_to_build.append(pid)
        base_cache = mk.build_micro_kit_cache(
            culture_mats["studio"], part_ids=ids_to_build, export_dir=None, verbose=False,
        )
        for pid, mesh in base_cache.items():
            cache[pid] = mesh
            tris = mk._mesh_tri_count(mesh)
            bmin, bmax = mk._mesh_bounds(mesh)
            base_stats[pid] = {
                "tris": tris,
                "verts": len(mesh.vertices),
                "size_m": [round(bmax[i] - bmin[i], 4) for i in range(3)],
            }
            if verbose:
                print(f"[micro_kit_variants] BASE {pid:26s} | {tris:6,d} tris", flush=True)

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    manifest_variants: list[dict[str, Any]] = []
    total_variant_tris = 0

    for idx, spec in enumerate(active_specs, 1):
        vid = spec["id"]
        culture = spec["culture"]
        mats = culture_mats[culture]
        vb = VariantBuilder(vid)
        spec["builder"](vb)
        mesh = vb.finish(mats)
        cache[vid] = mesh

        tris = mk._mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = mk._mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 4) for i in range(3)]
        slot_keys = json.loads(mesh.get("mk_slot_keys", "[]"))
        total_variant_tris += tris

        if export_dir:
            tmp_obj = bpy.data.objects.new(vid, mesh)
            bpy.context.scene.collection.objects.link(tmp_obj)
            glb_path = os.path.join(export_dir, f"{vid}.glb")
            export_glb(tmp_obj, glb_path)
            bpy.data.objects.remove(tmp_obj, do_unlink=True)

        base_t = base_stats.get(spec["base_id"], {}).get("tris", 0)
        delta_t = tris - base_t if base_t else 0
        manifest_variants.append({
            "index": idx,
            "id": vid,
            "base_id": spec["base_id"],
            "culture": culture,
            "title": spec["title"],
            "tris": tris,
            "base_tris": base_t,
            "delta_tris": delta_t,
            "verts": verts,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "materials": slot_keys,
            "glb": f"{vid}.glb" if export_dir else None,
        })
        if verbose:
            print(
                f"[micro_kit_variants] ({idx:02d}/{len(VARIANT_CATALOG):02d}) {vid:44s} | "
                f"{tris:6,d} tris (delta {delta_t:+6,d}) | {size[0]:.2f}x{size[1]:.2f}x{size[2]:.2f}m",
                flush=True,
            )

    manifest = {
        "library": "SpaceGame_MicroKit_VariantFactory",
        "version": "1.0",
        "base_part_count": len(BASE_PART_IDS),
        "culture_count": len(CULTURES),
        "variant_count": len(manifest_variants),
        "total_variant_tris": total_variant_tris,
        "avg_tris_per_variant": round(total_variant_tris / max(1, len(manifest_variants)), 1),
        "cultures": CULTURES,
        "base_parts": base_stats,
        "variants": manifest_variants,
    }

    if export_dir:
        mpath = os.path.join(export_dir, "micro_kit_variants_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[micro_kit_variants] Manifest written: {mpath} "
                f"({len(manifest_variants)} variants, {total_variant_tris:,d} total unique tris)",
                flush=True,
            )

    return cache, culture_mats, manifest
