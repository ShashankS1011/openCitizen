"""SpaceGame Shared Tier-1 Micro-Subcomponent Expansion Pack (`micro_kit_frontier.py`).

Expands SpaceGame's shared Tier-1 micro-library from 50 -> 80 hyper-detailed
subcomponents (`0.5 m - 4.0 m`, `6k - 18k` tris each, `250k - 400k` total unique
tris) across 3 specialized Frontier, Civic & Organic families:
  1. Frontier & Salvage Architectural Micro-Parts (10)
  2. Sleek Core-Civic & Urban Streetscape Micro-Parts (10)
  3. Lived-In Clutter, Furniture & Sculpted Organic Foliage Micro-Parts (10)

Matches the exact `MicroBuilder`, `MicroAssembler`, `build_theme_materials()`,
and `stamp()` / `stamp_line()` / `stamp_grid()` API of `loc_kit.micro_kit`,
with full superset material compatibility so all 80 parts can be stamped
seamlessly together into unified Tier-2 buildings, interiors, plazas, and bays.

Compatible with Blender 4.2+ and Blender 5.x (Cycles OptiX / GLB export).
"""

from __future__ import annotations

import json
import math
import os
import random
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

_T3_FRONTIER_PALETTE: dict[str, str] = {
    "wood": "mkf_weathered_wood",
    "brass": "mkf_brass_copper",
    "copper": "mkf_brass_copper",
    "ceramic": "mkf_ceramic_white",
    "concrete": "mkf_sandstone",
    "emi_green": "mkf_emissive_green",
}

MICRO_FRONTIER_OUT_DIR = os.path.join(
    PROJECT, "SourceAssets", "generated", "loc_kit", "micro_kit_frontier"
)

# ---------------------------------------------------------------------------
# Extended Bevel & SubD Buckets + 38 Canonical Material Slots (21 base + 17)
# ---------------------------------------------------------------------------
# (bevel_width_m, bevel_segments, sharp_angle_deg, subd_levels)
FRONTIER_BUCKETS: dict[str, tuple[float, int, float, int]] = {
    "heavy":  (0.020,  2, 26.0, 0),
    "plate":  (0.011,  2, 25.0, 0),
    "mech":   (0.0055, 2, 28.0, 0),
    "fine":   (0.0022, 1, 32.0, 0),
    "smooth": (0.0,    0, 58.0, 0),
    "raw":    (0.0,    0, 32.0, 0),
    "subd1":  (0.0,    0, 65.0, 1),
    "subd2":  (0.0,    0, 68.0, 2),
}

EXTRA_FRONTIER_SLOTS: list[str] = [
    "mkf_adobe_plaster",
    "mkf_sandstone",
    "mkf_corrugated_rust",
    "mkf_weathered_wood",
    "mkf_canvas_tarp",
    "mkf_canvas_cream",
    "mkf_ceramic_white",
    "mkf_brass_copper",
    "mkf_bark_organic",
    "mkf_foliage_lush",
    "mkf_foliage_accent",
    "mkf_soil_mulch",
    "mkf_solar_cell",
    "mkf_bottle_amber",
    "mkf_bottle_green",
    "mkf_emissive_magenta",
    "mkf_emissive_green",
]

FRONTIER_SLOTS: list[str] = list(mk.MICRO_SLOTS) + EXTRA_FRONTIER_SLOTS
FRONTIER_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(FRONTIER_SLOTS)}


# ---------------------------------------------------------------------------
# Theme Presets & Real Scanned PBR + Botanical Material Builder
# ---------------------------------------------------------------------------
FRONTIER_THEMES: dict[str, dict[str, Any]] = {
    "studio": {
        "base_theme": "studio",
        "climate": "none", "climate_amount": 0.0, "wealth": 0.72, "wear": 0.32,
        "adobe_plaster":   (0.84, 0.72, 0.56),
        "sandstone":       (0.76, 0.65, 0.50),
        "corrugated_rust": (0.72, 0.44, 0.30),
        "weathered_wood":  (0.62, 0.46, 0.31),
        "canvas_tarp":     (0.76, 0.42, 0.22),
        "canvas_cream":    (0.95, 0.94, 0.91),
        "ceramic_white":   (0.93, 0.95, 0.97),
        "brass_copper":    (0.84, 0.56, 0.28),
        "bark_organic":    (0.32, 0.22, 0.15),
        "foliage_lush":    (0.10, 0.38, 0.14),
        "foliage_accent":  (0.24, 0.50, 0.15),
        "soil_mulch":      (0.18, 0.13, 0.09),
        "solar_cell":      (0.03, 0.09, 0.28),
        "bottle_amber":    (0.76, 0.38, 0.08),
        "bottle_green":    (0.14, 0.54, 0.24),
        "magenta":         (1.00, 0.18, 0.56),
        "green":           (0.22, 0.96, 0.46),
    },
    "frontier_arid": {
        "base_theme": "military_sherman",
        "climate": "arid", "climate_amount": 0.36, "wealth": 0.44, "wear": 0.56,
        "adobe_plaster":   (0.82, 0.66, 0.48),
        "sandstone":       (0.74, 0.59, 0.42),
        "corrugated_rust": (0.68, 0.38, 0.24),
        "weathered_wood":  (0.56, 0.41, 0.27),
        "canvas_tarp":     (0.74, 0.34, 0.18),
        "canvas_cream":    (0.84, 0.78, 0.66),
        "ceramic_white":   (0.84, 0.80, 0.74),
        "brass_copper":    (0.78, 0.48, 0.22),
        "bark_organic":    (0.30, 0.21, 0.14),
        "foliage_lush":    (0.14, 0.34, 0.16),
        "foliage_accent":  (0.28, 0.44, 0.18),
        "soil_mulch":      (0.22, 0.16, 0.11),
        "solar_cell":      (0.07, 0.13, 0.24),
        "bottle_amber":    (0.80, 0.38, 0.06),
        "bottle_green":    (0.16, 0.52, 0.22),
        "magenta":         (1.00, 0.22, 0.48),
        "green":           (0.24, 0.92, 0.42),
    },
    "megacity_civic": {
        "base_theme": "megacity_vesper",
        "climate": "none", "climate_amount": 0.0, "wealth": 0.92, "wear": 0.14,
        "adobe_plaster":   (0.86, 0.84, 0.80),
        "sandstone":       (0.72, 0.73, 0.75),
        "corrugated_rust": (0.58, 0.44, 0.36),
        "weathered_wood":  (0.54, 0.36, 0.22),
        "canvas_tarp":     (0.18, 0.46, 0.64),
        "canvas_cream":    (0.93, 0.94, 0.96),
        "ceramic_white":   (0.95, 0.96, 0.98),
        "brass_copper":    (0.88, 0.66, 0.34),
        "bark_organic":    (0.28, 0.20, 0.14),
        "foliage_lush":    (0.10, 0.39, 0.15),
        "foliage_accent":  (0.22, 0.52, 0.18),
        "soil_mulch":      (0.16, 0.12, 0.09),
        "solar_cell":      (0.05, 0.12, 0.30),
        "bottle_amber":    (0.78, 0.40, 0.08),
        "bottle_green":    (0.12, 0.58, 0.28),
        "magenta":         (1.00, 0.14, 0.62),
        "green":           (0.18, 0.98, 0.52),
    },
    "biodome_colony": {
        "base_theme": "interior_clean",
        "climate": "temperate", "climate_amount": 0.18, "wealth": 0.84, "wear": 0.18,
        "adobe_plaster":   (0.85, 0.82, 0.74),
        "sandstone":       (0.74, 0.70, 0.62),
        "corrugated_rust": (0.64, 0.44, 0.32),
        "weathered_wood":  (0.60, 0.44, 0.28),
        "canvas_tarp":     (0.34, 0.52, 0.36),
        "canvas_cream":    (0.92, 0.93, 0.90),
        "ceramic_white":   (0.94, 0.96, 0.95),
        "brass_copper":    (0.84, 0.58, 0.30),
        "bark_organic":    (0.30, 0.21, 0.13),
        "foliage_lush":    (0.09, 0.40, 0.14),
        "foliage_accent":  (0.26, 0.56, 0.16),
        "soil_mulch":      (0.15, 0.11, 0.07),
        "solar_cell":      (0.06, 0.14, 0.28),
        "bottle_amber":    (0.76, 0.38, 0.08),
        "bottle_green":    (0.14, 0.58, 0.26),
        "magenta":         (0.96, 0.22, 0.56),
        "green":           (0.20, 0.98, 0.44),
    },
    "salvage_mechanic": {
        "base_theme": "refinery_industrial",
        "climate": "arid", "climate_amount": 0.22, "wealth": 0.42, "wear": 0.62,
        "adobe_plaster":   (0.74, 0.62, 0.48),
        "sandstone":       (0.64, 0.54, 0.42),
        "corrugated_rust": (0.72, 0.38, 0.22),
        "weathered_wood":  (0.50, 0.36, 0.23),
        "canvas_tarp":     (0.72, 0.42, 0.16),
        "canvas_cream":    (0.78, 0.74, 0.64),
        "ceramic_white":   (0.78, 0.78, 0.76),
        "brass_copper":    (0.80, 0.50, 0.22),
        "bark_organic":    (0.28, 0.19, 0.12),
        "foliage_lush":    (0.13, 0.34, 0.15),
        "foliage_accent":  (0.26, 0.46, 0.17),
        "soil_mulch":      (0.18, 0.13, 0.09),
        "solar_cell":      (0.07, 0.13, 0.25),
        "bottle_amber":    (0.82, 0.38, 0.06),
        "bottle_green":    (0.14, 0.52, 0.22),
        "magenta":         (1.00, 0.20, 0.46),
        "green":           (0.22, 0.94, 0.42),
    },
}


def _make_botanical_leaf_material(
    mat_name: str,
    base_rgb: tuple[float, float, float],
    tip_rgb: tuple[float, float, float],
    roughness: float = 0.40,
    subsurf_weight: float = 0.22,
) -> bpy.types.Material:
    """Builds a Cycles botanical foliage shader with natural chlorophyll variation, micro-vein bump & SSS."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (740, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (380, 0)
    bsdf.inputs["Roughness"].default_value = roughness
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.44
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.12
    if bsdf.inputs.get("Coat Roughness") is not None:
        bsdf.inputs["Coat Roughness"].default_value = 0.36
    if bsdf.inputs.get("Subsurface Weight") is not None:
        bsdf.inputs["Subsurface Weight"].default_value = subsurf_weight
    if bsdf.inputs.get("Subsurface Scale") is not None:
        bsdf.inputs["Subsurface Scale"].default_value = 0.015

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-560, 120)

    # Organic macro chlorophyll color breakup across the canopy
    n_col = nt.nodes.new("ShaderNodeTexNoise")
    n_col.location = (-320, 220)
    n_col.inputs["Scale"].default_value = 3.6
    n_col.inputs["Detail"].default_value = 6.0
    n_col.inputs["Roughness"].default_value = 0.62
    nt.links.new(geom.outputs["Position"], n_col.inputs["Vector"])

    # Fine leaf vein micro-bump
    n_vein = nt.nodes.new("ShaderNodeTexNoise")
    n_vein.location = (-320, -140)
    n_vein.inputs["Scale"].default_value = 42.0
    n_vein.inputs["Detail"].default_value = 5.0
    n_vein.inputs["Roughness"].default_value = 0.55
    nt.links.new(geom.outputs["Position"], n_vein.inputs["Vector"])

    # AO darkening deep inside the leaf canopy
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-320, 420)
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.32

    mix_var = nt.nodes.new("ShaderNodeMix")
    mix_var.data_type = "RGBA"
    mix_var.location = (-40, 220)
    mix_var.inputs[6].default_value = (*base_rgb, 1.0)
    mix_var.inputs[7].default_value = (*tip_rgb, 1.0)
    nt.links.new(n_col.outputs["Fac"], mix_var.inputs[0])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.location = (160, 260)
    mix_ao.inputs[0].default_value = 0.45
    nt.links.new(mix_var.outputs[2], mix_ao.inputs[6])
    nt.links.new(ao.outputs["Color"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    # Subtle roughness breakup
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (80, 0)
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.75
    mr.inputs["To Min"].default_value = max(0.22, roughness - 0.10)
    mr.inputs["To Max"].default_value = min(0.75, roughness + 0.14)
    nt.links.new(n_col.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (140, -180)
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(n_vein.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_theme_materials(
    theme: str = "studio",
    *,
    climate: str | None = None,
    climate_amount: float | None = None,
    wealth: float | None = None,
    wear: float | None = None,
    overrides: dict[str, bpy.types.Material] | None = None,
) -> dict[str, bpy.types.Material]:
    """Builds and caches all 38 unified Tier-1 PBR materials (21 base micro_kit + 17 frontier/civic/organic).

    Returns a superset dictionary directly compatible with both `micro_kit.py` and
    `micro_kit_frontier.py` inside a shared `MicroAssembler`.
    """
    cfg = dict(FRONTIER_THEMES.get(theme, FRONTIER_THEMES["studio"]))
    clim = cfg["climate"] if climate is None else climate
    camt = cfg["climate_amount"] if climate_amount is None else float(climate_amount)
    wlth = cfg["wealth"] if wealth is None else float(wealth)
    wr = cfg["wear"] if wear is None else float(wear)

    mats = mk.build_theme_materials(
        cfg["base_theme"],
        climate=clim,
        climate_amount=camt,
        wealth=wlth,
        wear=wr,
    )
    pfx = f"MKF_{theme}_{clim}_{int(round(wlth * 100))}"

    fl_base = cfg["foliage_lush"]
    fl_tip = (min(1.0, fl_base[0] * 1.65 + 0.05), min(1.0, fl_base[1] * 1.45 + 0.06), min(1.0, fl_base[2] * 1.20))
    fa_base = cfg["foliage_accent"]
    fa_tip = (min(1.0, fa_base[0] * 1.45 + 0.08), min(1.0, fa_base[1] * 1.32 + 0.05), min(1.0, fa_base[2] * 1.15))

    extra: dict[str, bpy.types.Material] = {
        "mkf_adobe_plaster": pbr.get_layered_material(
            f"{pfx}_adobe_plaster", "adobe_plaster",
            tint=cfg["adobe_plaster"], climate=clim, climate_amount=camt * 0.60,
            wealth=wlth * 0.82, wear=wr * 1.05, uv_scale=0.55, triplanar=True,
            rough_bias=0.04, metallic_override=0.0, bump_strength=0.92,
        ),
        "mkf_sandstone": pbr.get_layered_material(
            f"{pfx}_sandstone", "sandstone_block",
            tint=cfg["sandstone"], climate=clim, climate_amount=camt * 0.65,
            wealth=wlth * 0.80, wear=wr * 1.10, uv_scale=0.45, triplanar=True,
            rough_bias=0.05, metallic_override=0.0, bump_strength=1.05,
        ),
        "mkf_corrugated_rust": pbr.get_layered_material(
            f"{pfx}_corrugated_rust", "corrugated_rust",
            tint=cfg["corrugated_rust"], climate=clim, climate_amount=camt * 0.45,
            wealth=wlth * 0.70, wear=min(0.95, wr * 1.35), uv_scale=0.65, triplanar=True,
            rough_bias=0.04, metallic_override=0.62, bump_strength=0.95,
        ),
        "mkf_weathered_wood": pbr.get_layered_material(
            f"{pfx}_weathered_wood", "weathered_wood",
            tint=cfg["weathered_wood"], climate=clim, climate_amount=camt * 0.35,
            wealth=wlth * 0.85, wear=wr * 0.90, uv_scale=0.80, triplanar=True,
            rough_bias=0.02, metallic_override=0.0, bump_strength=0.88,
        ),
        "mkf_canvas_tarp": pbr.get_layered_material(
            f"{pfx}_canvas_tarp", "canvas_tarp",
            tint=cfg["canvas_tarp"], climate=clim, climate_amount=camt * 0.30,
            wealth=wlth * 0.82, wear=wr * 0.80, uv_scale=1.35, triplanar=True,
            rough_bias=0.14, metallic_override=0.0, bump_strength=0.72,
        ),
        "mkf_canvas_cream": pbr.get_layered_material(
            f"{pfx}_canvas_cream", "canvas_tarp",
            tint=cfg["canvas_cream"], climate="none", climate_amount=0.0,
            wealth=max(0.78, wlth), wear=wr * 0.38, uv_scale=1.50, triplanar=True,
            rough_bias=0.10, metallic_override=0.0, bump_strength=0.48,
        ),
        "mkf_ceramic_white": pbr.get_layered_material(
            f"{pfx}_ceramic_white", "interior_plaster",
            tint=cfg["ceramic_white"], climate="none", climate_amount=0.0,
            wealth=max(0.86, wlth), wear=wr * 0.25, uv_scale=0.75, triplanar=True,
            rough_bias=-0.38, metallic_override=0.08, bump_strength=0.14,
        ),
        "mkf_brass_copper": pbr.get_layered_material(
            f"{pfx}_brass_copper", "brushed_titanium",
            tint=cfg["brass_copper"], climate=clim, climate_amount=camt * 0.18,
            wealth=max(0.76, wlth), wear=wr * 0.72, uv_scale=0.95, triplanar=True,
            rough_bias=-0.16, metallic_override=0.94, bump_strength=0.22,
        ),
        "mkf_bark_organic": pbr.get_layered_material(
            f"{pfx}_bark_organic", "weathered_wood",
            tint=cfg["bark_organic"], climate="none", climate_amount=0.0,
            wealth=0.45, wear=0.72, uv_scale=1.45, triplanar=True,
            rough_bias=0.18, metallic_override=0.0, bump_strength=1.25,
        ),
        "mkf_foliage_lush": _make_botanical_leaf_material(
            f"{pfx}_foliage_lush", fl_base, fl_tip, roughness=0.38, subsurf_weight=0.24,
        ),
        "mkf_foliage_accent": _make_botanical_leaf_material(
            f"{pfx}_foliage_accent", fa_base, fa_tip, roughness=0.42, subsurf_weight=0.28,
        ),
        "mkf_soil_mulch": pbr.get_layered_material(
            f"{pfx}_soil_mulch", "desert_dirt",
            tint=cfg["soil_mulch"], climate="none", climate_amount=0.0,
            wealth=0.35, wear=0.80, uv_scale=1.60, triplanar=True,
            rough_bias=0.20, metallic_override=0.0, bump_strength=1.15,
        ),
        "mkf_solar_cell": pbr.get_layered_material(
            f"{pfx}_solar_cell", "brushed_titanium",
            tint=cfg["solar_cell"], climate="none", climate_amount=0.0,
            wealth=0.94, wear=0.12, uv_scale=1.20, triplanar=True,
            rough_bias=-0.32, metallic_override=0.48, bump_strength=0.12,
        ),
        "mkf_bottle_amber": pbr.get_glass_material(
            f"{pfx}_bottle_amber", tint=cfg["bottle_amber"], roughness=0.06, ior=1.52,
        ),
        "mkf_bottle_green": pbr.get_glass_material(
            f"{pfx}_bottle_green", tint=cfg["bottle_green"], roughness=0.06, ior=1.52,
        ),
        "mkf_emissive_magenta": pbr.get_emissive_material(
            f"{pfx}_emi_magenta", cfg["magenta"], strength=8.8,
        ),
        "mkf_emissive_green": pbr.get_emissive_material(
            f"{pfx}_emi_green", cfg["green"], strength=7.8,
        ),
    }
    mats.update(extra)
    if overrides:
        mats.update(overrides)
    return mats


# ---------------------------------------------------------------------------
# High-Craft Frontier / Civic / Organic CAD Builder (`FrontierMicroBuilder`)
# ---------------------------------------------------------------------------
def _rot_mat(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


class FrontierMicroBuilder(mk.MicroBuilder):
    """Extends `micro_kit.MicroBuilder` with 38 unified material slots, SubD buckets,
    catenary woven canopies, 3D corrugated sheet metal, curved shells, helical coils,
    tapered organic branching wood, and multi-quad 3D sculpted botanical leaves.
    """

    def _tag(self, faces, mat: str) -> None:
        idx = FRONTIER_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    # -- Specialized Frontier, Civic & Organic Geometry Primitives --

    def loft_rings(
        self,
        rings_pts: list[list[Vector]],
        mat: str = "mkf_ceramic_white",
        bucket: str = "smooth",
        cap_start: bool = True,
        cap_end: bool = True,
        closed_ring: bool = True,
    ) -> None:
        """Lofts a clean quad surface through a sequence of same-length 3D cross-section rings."""
        if len(rings_pts) < 2:
            return
        n_per = len(rings_pts[0])
        if n_per < 2:
            return
        bm = self._bm(bucket)
        bm_rings = [[bm.verts.new(self.xform @ Vector(p)) for p in ring] for ring in rings_pts]
        faces = []
        seg_stop = n_per if closed_ring else n_per - 1
        for ri in range(len(bm_rings) - 1):
            r0, r1 = bm_rings[ri], bm_rings[ri + 1]
            for i in range(seg_stop):
                j = (i + 1) % n_per
                try:
                    faces.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
                except ValueError:
                    pass
        if closed_ring and n_per >= 3:
            if cap_start:
                try:
                    faces.append(bm.faces.new(list(reversed(bm_rings[0]))))
                except ValueError:
                    pass
            if cap_end:
                try:
                    faces.append(bm.faces.new(bm_rings[-1]))
                except ValueError:
                    pass
        self._tag(faces, mat)

    def catenary_cloth(
        self,
        width: float,
        depth: float,
        sag_x: float = 0.24,
        sag_y: float = 0.14,
        slope_z: float = -0.32,
        ripple_amp: float = 0.022,
        thick: float = 0.016,
        nx: int = 24,
        ny: int = 16,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "mkf_canvas_tarp",
        scallop_x: float = 0.06,
        saddle_twist: float = 0.0,
    ) -> None:
        """True 3D hyperbolic catenary draped cloth/sail with thickness, sag, scallops & wind ripples."""
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm("smooth")
        top_g: list[list[Any]] = []
        bot_g: list[list[Any]] = []

        def _cosh_sag(u: float) -> float:
            # Normalized catenary curve: 0 at edges (u=+-1), -1 at center (u=0)
            k = 1.6
            return (math.cosh(k * u) - math.cosh(k)) / (math.cosh(k) - 1.0)

        for iy in range(ny + 1):
            ty = iy / ny  # 0 (back +Y) -> 1 (front -Y)
            uy = ty * 2.0 - 1.0  # -1..+1
            row_t, row_b = [], []
            for ix in range(nx + 1):
                tx = ix / nx
                ux = tx * 2.0 - 1.0  # -1..+1
                # Scalloped inward pull along edges between corner anchors
                pull_y = scallop_x * (1.0 - ux * ux) * (1.0 if abs(uy) > 0.01 else 0.0)
                pull_x = scallop_x * 0.65 * (1.0 - uy * uy)
                x = ux * (width * 0.5 - pull_x)
                y = -uy * (depth * 0.5 - pull_y)
                # True hyperbolic catenary sag + front slope + wind tension ripples + optional saddle hypar
                z = (
                    slope_z * (ty - 0.5)
                    + sag_x * _cosh_sag(ux) * (0.55 + 0.45 * (1.0 - 0.5 * uy * uy))
                    + sag_y * _cosh_sag(uy)
                    + saddle_twist * ux * uy
                    + ripple_amp * math.sin(tx * math.pi * 5.0 + ty * 1.4) * (1.0 - ux * ux * 0.7) * (1.0 - uy * uy * 0.6)
                )
                row_t.append(bm.verts.new(m @ Vector((x, y, z + thick * 0.5))))
                row_b.append(bm.verts.new(m @ Vector((x, y, z - thick * 0.5))))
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
        # Stitch thickened canvas hem perimeter
        for ix in range(nx):
            for row_i, flip in ((0, True), (ny, False)):
                a, b, c, d = bot_g[row_i][ix], bot_g[row_i][ix + 1], top_g[row_i][ix + 1], top_g[row_i][ix]
                try:
                    faces.append(bm.faces.new([a, b, c, d] if not flip else [b, a, d, c]))
                except ValueError:
                    pass
        for iy in range(ny):
            for col_i, flip in ((0, False), (nx, True)):
                a, b, c, d = bot_g[iy][col_i], bot_g[iy + 1][col_i], top_g[iy + 1][col_i], top_g[iy][col_i]
                try:
                    faces.append(bm.faces.new([a, b, c, d] if not flip else [b, a, d, c]))
                except ValueError:
                    pass
        self._tag(faces, mat)

    def corrugated_sheet(
        self,
        width: float,
        height: float,
        wave_amp: float = 0.028,
        wave_pitch: float = 0.14,
        thick: float = 0.012,
        dent_amp: float = 0.016,
        dent_seed: float = 1.7,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "mkf_corrugated_rust",
        vertical_waves: bool = True,
    ) -> None:
        """True 3D sinusoidal dented corrugated sheet metal facing -Y with front+back thickness."""
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm("smooth")
        if vertical_waves:
            n_waves = max(4, int(round(width / wave_pitch)))
            nx = min(72, n_waves * 4)
            nz = 14
        else:
            n_waves = max(4, int(round(height / wave_pitch)))
            nz = min(72, n_waves * 4)
            nx = 14

        front_g, back_g = [], []
        for iz in range(nz + 1):
            tz = iz / nz
            z = (tz - 0.5) * height
            rf, rb = [], []
            for ix in range(nx + 1):
                tx = ix / nx
                x = (tx - 0.5) * width
                phase = (x / wave_pitch) * 2.0 * math.pi if vertical_waves else (z / wave_pitch) * 2.0 * math.pi
                wave = wave_amp * math.sin(phase)
                # Subtle organic hammer-denting & bow
                dent = dent_amp * (
                    math.sin(tx * 7.3 + dent_seed) * math.cos(tz * 5.1 + dent_seed * 0.7) * 0.65
                    + math.sin(tx * 13.7 + tz * 9.3 + dent_seed) * 0.35
                ) * (1.0 - (2.0 * tx - 1.0) ** 4)
                y = wave + dent
                rf.append(bm.verts.new(m @ Vector((x, y - thick * 0.5, z))))
                rb.append(bm.verts.new(m @ Vector((x, y + thick * 0.5, z))))
            front_g.append(rf)
            back_g.append(rb)

        faces = []
        for iz in range(nz):
            for ix in range(nx):
                try:
                    faces.append(bm.faces.new([front_g[iz][ix], front_g[iz][ix + 1], front_g[iz + 1][ix + 1], front_g[iz + 1][ix]]))
                    faces.append(bm.faces.new([back_g[iz][ix], back_g[iz + 1][ix], back_g[iz + 1][ix + 1], back_g[iz][ix + 1]]))
                except ValueError:
                    pass
        for ix in range(nx):
            for ri, flip in ((0, True), (nz, False)):
                a, b, c, d = back_g[ri][ix], back_g[ri][ix + 1], front_g[ri][ix + 1], front_g[ri][ix]
                try:
                    faces.append(bm.faces.new([a, b, c, d] if not flip else [b, a, d, c]))
                except ValueError:
                    pass
        for iz in range(nz):
            for ci, flip in ((0, False), (nx, True)):
                a, b, c, d = back_g[iz][ci], back_g[iz + 1][ci], front_g[iz + 1][ci], front_g[iz][ci]
                try:
                    faces.append(bm.faces.new([a, b, c, d] if not flip else [b, a, d, c]))
                except ValueError:
                    pass
        self._tag(faces, mat)

    def curved_shell(
        self,
        radius_out: float,
        radius_in: float,
        length: float,
        ang_start_deg: float,
        ang_end_deg: float,
        segs_arc: int = 24,
        segs_len: int = 4,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "mk_armor_hull",
        bucket: str = "smooth",
        taper_end: float = 1.0,
    ) -> None:
        """Thick cylindrical/conical arc shell extruded along local X (arc in YZ plane, 0 deg = +Z)."""
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)
        a0 = math.radians(ang_start_deg)
        a1 = math.radians(ang_end_deg)
        out_g, in_g = [], []
        for il in range(segs_len + 1):
            tl = il / segs_len
            x = (tl - 0.5) * length
            sc = 1.0 + (taper_end - 1.0) * tl
            ro_row, ri_row = [], []
            for ia in range(segs_arc + 1):
                ta = ia / segs_arc
                a = a0 + (a1 - a0) * ta
                sy, sz = math.sin(a), math.cos(a)
                ro_row.append(bm.verts.new(m @ Vector((x, sy * radius_out * sc, sz * radius_out * sc))))
                ri_row.append(bm.verts.new(m @ Vector((x, sy * radius_in * sc, sz * radius_in * sc))))
            out_g.append(ro_row)
            in_g.append(ri_row)

        faces = []
        for il in range(segs_len):
            for ia in range(segs_arc):
                try:
                    faces.append(bm.faces.new([out_g[il][ia], out_g[il + 1][ia], out_g[il + 1][ia + 1], out_g[il][ia + 1]]))
                    faces.append(bm.faces.new([in_g[il][ia], in_g[il][ia + 1], in_g[il + 1][ia + 1], in_g[il + 1][ia]]))
                except ValueError:
                    pass
        # End caps along length & arc ends
        for ia in range(segs_arc):
            try:
                faces.append(bm.faces.new([in_g[0][ia], out_g[0][ia], out_g[0][ia + 1], in_g[0][ia + 1]]))
                faces.append(bm.faces.new([out_g[segs_len][ia], in_g[segs_len][ia], in_g[segs_len][ia + 1], out_g[segs_len][ia + 1]]))
            except ValueError:
                pass
        for il in range(segs_len):
            try:
                faces.append(bm.faces.new([out_g[il][0], in_g[il][0], in_g[il + 1][0], out_g[il + 1][0]]))
                faces.append(bm.faces.new([in_g[il][segs_arc], out_g[il][segs_arc], out_g[il + 1][segs_arc], in_g[il + 1][segs_arc]]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def tapered_branch_sweep(
        self,
        pts: list[Vector],
        radii: list[float],
        ring_segs: int = 10,
        mat: str = "mkf_bark_organic",
        bucket: str = "smooth",
        gnarl: float = 0.0,
        seed: float = 0.0,
        cap_ends: bool = True,
    ) -> None:
        """Sweeps a smooth organically tapered trunk/branch tube along a 3D spline with optional bark gnarl."""
        if len(pts) < 2 or len(pts) != len(radii):
            return
        bm = self._bm(bucket)
        tangents: list[Vector] = []
        for i, p in enumerate(pts):
            if i == 0:
                t = pts[1] - pts[0]
            elif i == len(pts) - 1:
                t = pts[-1] - pts[-2]
            else:
                t = pts[i + 1] - pts[i - 1]
            tangents.append(t.normalized() if t.length > 1e-6 else Vector((0.0, 0.0, 1.0)))

        t0 = tangents[0]
        ref = Vector((0.0, 0.0, 1.0)) if abs(t0.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        u = t0.cross(ref).normalized()
        v = t0.cross(u).normalized()

        rings = []
        for idx, (p, t, r) in enumerate(zip(pts, tangents, radii)):
            if idx > 0:
                prev_t = tangents[idx - 1]
                axis = prev_t.cross(t)
                if axis.length > 1e-6:
                    ang = math.acos(max(-1.0, min(1.0, prev_t.dot(t))))
                    rm = Matrix.Rotation(ang, 3, axis.normalized())
                    u = (rm @ u).normalized()
                    v = t.cross(u).normalized()
            ring_v = []
            frac = idx / max(1, len(pts) - 1)
            for s in range(ring_segs):
                a = 2.0 * math.pi * s / ring_segs
                flute = 1.0 + gnarl * math.sin(a * 3.0 + frac * 5.0 + seed)
                rr = max(0.002, r * flute)
                co = p + (u * math.cos(a) + v * math.sin(a)) * rr
                ring_v.append(bm.verts.new(self.xform @ co))
            rings.append(ring_v)

        faces = []
        for ri in range(len(rings) - 1):
            r0, r1 = rings[ri], rings[ri + 1]
            for s in range(ring_segs):
                sn = (s + 1) % ring_segs
                try:
                    faces.append(bm.faces.new([r0[s], r0[sn], r1[sn], r1[s]]))
                except ValueError:
                    pass
        if cap_ends:
            try:
                faces.append(bm.faces.new(list(reversed(rings[0]))))
            except ValueError:
                pass
            try:
                faces.append(bm.faces.new(rings[-1]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def sculpted_leaf(
        self,
        origin: tuple[float, float, float],
        direction: tuple[float, float, float],
        length: float = 0.20,
        width: float = 0.095,
        arch: float = 0.045,
        fold_v: float = 0.016,
        roll_rad: float = 0.0,
        mat: str = "mkf_foliage_lush",
        segs_len: int = 4,
    ) -> None:
        """True 3D curved botanical leaf blade with central midrib V-fold, arched spine & tapered tip.

        Builds a clean double-sided-looking smooth curved quad ribbon (ZERO flat triangles or spheres!).
        """
        d = Vector(direction)
        if d.length < 1e-5:
            d = Vector((0.0, 1.0, 0.3))
        d.normalize()
        up_ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        side = d.cross(up_ref).normalized()
        up = side.cross(d).normalized()
        if abs(roll_rad) > 1e-4:
            rm = Matrix.Rotation(roll_rad, 3, d)
            side = (rm @ side).normalized()
            up = (rm @ up).normalized()

        bm = self._bm("smooth")
        o = Vector(origin)
        # 5 longitudinal stations -> left edge, center midrib, right edge (tapered tip & base!)
        rows_l, rows_c, rows_r = [], [], []
        for i in range(segs_len + 1):
            t = i / segs_len
            # Botanical ovate/lanceolate width profile: narrow petiole base -> plump belly at t=0.38 -> pointed tip
            w_prof = math.sin(math.pi * (t ** 0.78)) * width * 0.5
            if i == 0:
                w_prof = width * 0.06
            elif i == segs_len:
                w_prof = width * 0.02
            # Graceful upward-then-drooping natural arch
            z_arch = arch * (math.sin(t * math.pi) - 0.42 * (t ** 2.1))
            mid_p = o + d * (t * length) + up * z_arch
            edge_lift = fold_v * math.sin(t * math.pi)
            p_l = mid_p - side * w_prof + up * edge_lift
            p_c = mid_p - up * (edge_lift * 0.25)
            p_r = mid_p + side * w_prof + up * edge_lift
            rows_l.append(bm.verts.new(self.xform @ p_l))
            rows_c.append(bm.verts.new(self.xform @ p_c))
            rows_r.append(bm.verts.new(self.xform @ p_r))

        faces = []
        for i in range(segs_len):
            try:
                faces.append(bm.faces.new([rows_l[i], rows_c[i], rows_c[i + 1], rows_l[i + 1]]))
                faces.append(bm.faces.new([rows_c[i], rows_r[i], rows_r[i + 1], rows_c[i + 1]]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def helical_coil(
        self,
        center: tuple[float, float, float],
        coil_r: float,
        height: float,
        turns: float,
        tube_r: float,
        steps_per_turn: int = 18,
        ring_segs: int = 8,
        mat: str = "mkf_brass_copper",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Smooth 3D helical tube coil along local Z (for copper condenser coils, wound reels & hoses)."""
        total_steps = max(8, int(round(turns * steps_per_turn)))
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        pts = []
        for i in range(total_steps + 1):
            t = i / total_steps
            a = t * turns * 2.0 * math.pi
            z = (t - 0.5) * height
            pts.append(Vector((math.cos(a) * coil_r, math.sin(a) * coil_r, z)))
        self.sweep_polyline(pts, radius=tube_r, ring_segs=ring_segs, mat=mat, bucket="smooth")
        self.pop_xform()

    def bar_bottle(
        self,
        base_pos: tuple[float, float, float],
        height: float = 0.28,
        radius: float = 0.038,
        mat: str = "mkf_bottle_amber",
        cap_mat: str = "mkf_brass_copper",
        label_mat: str = "mkf_canvas_cream",
    ) -> None:
        """Lathe-turned realistic glass beverage bottle with shoulder, neck, cap & collar label."""
        bx, by, bz = base_pos
        prof = [
            (radius * 0.88, 0.0),
            (radius, height * 0.05),
            (radius, height * 0.54),
            (radius * 0.86, height * 0.65),
            (radius * 0.38, height * 0.76),
            (radius * 0.34, height * 0.94),
            (radius * 0.42, height * 0.96),
            (radius * 0.36, height * 1.00),
        ]
        self.lathe(prof, center=(bx, by, bz), segs=16, mat=mat, bucket="smooth", closed=False)
        self.cylinder((bx, by, bz + height * 1.015), radius * 0.39, height * 0.045, cap_mat, segs=12, bucket="fine")
        self.cylinder((bx, by, bz + height * 0.32), radius * 1.025, height * 0.17, label_mat, segs=16, bucket="raw", cap_ends=False)

    # -- Finalization Supporting 38 Slots + SubD + Weighted Normals --

    def _build_bucket_obj(
        self,
        bucket: str,
        bm: bmesh.types.BMesh,
        theme_mats: dict[str, bpy.types.Material],
    ) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for slot_name in FRONTIER_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg, subd_lvl = FRONTIER_BUCKETS[bucket]
        if subd_lvl > 0:
            sub = obj.modifiers.new("Subsurf", "SUBSURF")
            sub.levels = subd_lvl
            sub.render_levels = subd_lvl
            sub.subdivision_type = "CATMULL_CLARK"
        elif b_width > 0.0 and b_segs > 0:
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

        # Clean 1m=0.5 box-projected UVs for GLB/UE5 export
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

        if bucket not in ("raw", "smooth", "subd1", "subd2"):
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
                f.material_index = FRONTIER_SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_atlas")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in FRONTIER_SLOTS:
            mesh.materials.append(theme_mats[slot_name])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finish(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        """Joins all bevel/SubD buckets & atlas quads into one clean cached Mesh datablock."""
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
            raise RuntimeError(f"FrontierMicroBuilder '{self.name}' produced zero geometry")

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
        slot_keys = [FRONTIER_SLOTS[i] for i in used_indices]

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


# ===========================================================================
# CATEGORY 1: FRONTIER & SALVAGE ARCHITECTURAL MICRO-PARTS (1 - 10)
# ===========================================================================

def build_mkf_adobe_arch_rib_4m(b: FrontierMicroBuilder) -> None:
    """SubD sculpted hand-plastered organic adobe archway fused with riveted salvaged titanium ribs & wall lantern."""
    # 1. Sculpted organic SubD hand-plastered adobe vault arch (battered piers + smooth horseshoe arch)
    # Build continuous quad loft around the arch path (left base -> crown -> right base) in subd2!
    n_path = 18
    rings: list[list[Vector]] = []
    # Path stations along the centerline of the arch rib
    path_pts: list[tuple[float, float, float, float, float]] = []
    # Left battered pier rising from Z=0..1.72
    for iz in range(5):
        t = iz / 4.0
        z = t * 1.72
        x = -1.56 + 0.08 * t
        thick_x = 0.88 - 0.14 * t
        thick_y = 0.96 - 0.14 * t
        path_pts.append((x, z, thick_x, thick_y, 0.0))
    # Smooth arched vault sweeping from -1.48 to +1.48 across crown Z=3.32
    for ia in range(1, 10):
        t = ia / 10.0
        ang = math.pi * (1.0 - t)  # pi -> 0
        cx = math.cos(ang) * 1.48
        cz = 1.72 + math.sin(ang) * 1.56
        thick_r = 0.68 - 0.08 * math.sin(ang)
        thick_y = 0.82 - 0.08 * math.sin(ang)
        path_pts.append((cx, cz, thick_r, thick_y, ang))
    # Right battered pier descending from Z=1.72..0.0
    for iz in range(5):
        t = iz / 4.0
        z = (1.0 - t) * 1.72
        x = 1.48 + 0.08 * t
        thick_x = 0.74 + 0.14 * t
        thick_y = 0.82 + 0.14 * t
        path_pts.append((x, z, thick_x, thick_y, 0.0))

    # Build 10-vertex rounded cross-section ring at each path station
    n_sec = 10
    for idx, (px, pz, rad_in, dy, _a) in enumerate(path_pts):
        if idx == 0:
            tx, tz = path_pts[1][0] - px, path_pts[1][1] - pz
        elif idx == len(path_pts) - 1:
            tx, tz = px - path_pts[idx - 1][0], pz - path_pts[idx - 1][1]
        else:
            tx, tz = path_pts[idx + 1][0] - path_pts[idx - 1][0], path_pts[idx + 1][1] - path_pts[idx - 1][1]
        tlen = max(1e-5, math.hypot(tx, tz))
        nx_v, nz_v = -tz / tlen, tx / tlen  # outward normal in XZ
        ring: list[Vector] = []
        for s in range(n_sec):
            ang_s = 2.0 * math.pi * s / n_sec
            ca, sa = math.cos(ang_s), math.sin(ang_s)
            # Slightly squared-off adobe profile (superellipse exponent)
            sx = math.copysign(abs(ca) ** 0.78, ca) * (rad_in * 0.5)
            sy = math.copysign(abs(sa) ** 0.78, sa) * (dy * 0.5)
            # Subtle hand-plaster organic waviness
            wob = 0.015 * math.sin(idx * 1.1 + s * 0.9)
            wx = px + nx_v * (sx + wob)
            wz = max(0.0, pz + nz_v * (sx + wob))
            ring.append(Vector((wx, sy, wz)))
        rings.append(ring)

    b.loft_rings(rings, mat="mkf_adobe_plaster", bucket="subd2", cap_start=True, cap_end=True)

    # Heavy hand-dressed sandstone footing plinth blocks beneath both piers
    for sx in (-1.56, 1.56):
        b.chamfer_box((sx, 0.0, 0.14), (1.04, 1.08, 0.28), cut=0.06, mat="mkf_sandstone", bucket="heavy")
    # Smooth stepped adobe spandrel coping parapet crowning the arch cleanly (zero protruding ear stubs!)
    b.chamfer_box((0.0, 0.0, 3.44), (3.88, 0.72, 0.26), cut=0.06, mat="mkf_adobe_plaster", bucket="subd1")
    for sx in (-1.48, 1.48):
        b.tapered_prism(
            [(-0.34, -0.36), (0.34, -0.36), (0.34, 0.36), (-0.34, 0.36)],
            [(-0.42, -0.34), (0.42, -0.34), (0.42, 0.34), (-0.42, 0.34)],
            2.38, 3.38, mat="mkf_adobe_plaster", bucket="subd1", center=(sx, 0.0, 0.0),
        )

    # 2. Riveted salvaged starship titanium arch rib plates & keystone clamp!
    for ia in range(7):
        ang = math.radians(24 + ia * 22)
        rx, rz = math.cos(ang) * 1.56, 1.72 + math.sin(ang) * 1.56
        yaw_y = ang - math.pi * 0.5
        b.push_xform(Matrix.Translation(Vector((rx, 0.0, rz))) @ Matrix.Rotation(-yaw_y, 4, "Y"))
        # Wrap-around titanium C-strap plate hugging the adobe arch face
        b.box((0.0, -0.40, 0.0), (0.36, 0.055, 0.62), "mk_armor_hull", bucket="plate")
        b.box((0.0, +0.40, 0.0), (0.36, 0.055, 0.62), "mk_armor_hull", bucket="plate")
        b.box((0.0, 0.0, -0.32), (0.32, 0.84, 0.045), "mk_gunmetal", bucket="mech")
        # Rivet rows on outer titanium rib plate
        b.bolt_row((-0.12, -0.43, -0.22), (-0.12, -0.43, 0.22), 4, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.015, mat="mk_chrome")
        b.bolt_row((+0.12, -0.43, -0.22), (+0.12, -0.43, 0.22), 4, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.015, mat="mk_chrome")
        b.pop_xform()

    # Salvaged titanium keystone flange collar with weathered accent stripe at crown
    b.chamfer_box((0.0, -0.41, 3.28), (0.58, 0.11, 0.44), cut=0.04, mat="mk_accent_paint", bucket="plate")
    b.bolt_row((-0.22, -0.47, 3.40), (0.22, -0.47, 3.40), 4, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.018, mat="mk_gunmetal")
    b.bolt_row((-0.22, -0.47, 3.16), (0.22, -0.47, 3.16), 4, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.018, mat="mk_gunmetal")

    # Exposed salvaged steel conduit & curved hose tucked along inner arch reveal
    arc_pts = [Vector((math.cos(math.radians(165 - i * 15)) * 1.12, -0.24, 1.72 + math.sin(math.radians(165 - i * 15)) * 1.18)) for i in range(11)]
    b.sweep_polyline(arc_pts, radius=0.024, ring_segs=10, mat="mk_gunmetal", bucket="smooth")
    for pt in arc_pts[1::2]:
        b.cylinder((pt.x, pt.y, pt.z), 0.036, 0.032, "mkf_brass_copper", segs=10, bucket="fine")

    # 3. Recessed wall lantern bracket on right pier + wrought-brass warm frontier lantern!
    lx, ly, lz = 1.50, -0.48, 2.02
    b.chamfer_box((lx, ly + 0.06, lz), (0.34, 0.14, 0.54), cut=0.03, mat="mk_gunmetal", bucket="mech")
    b.bolt_row((lx - 0.12, ly - 0.02, lz - 0.20), (lx - 0.12, ly - 0.02, lz + 0.20), 3, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.012)
    b.bolt_row((lx + 0.12, ly - 0.02, lz - 0.20), (lx + 0.12, ly - 0.02, lz + 0.20), 3, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.012)
    # Forged curved goose-neck bracket arm projecting -Y
    b.bezier_hose(
        (lx, ly, lz + 0.18), (lx, ly - 0.18, lz + 0.28), (lx, ly - 0.30, lz + 0.22), (lx, ly - 0.32, lz + 0.08),
        radius=0.016, segs=14, ring_segs=10, mat="mk_gunmetal", clamp_mat="mkf_brass_copper", n_clamps=1,
    )
    # Hanging opaque wrought-brass caged frontier lantern body (100% OPAQUE Nanite — ZERO translucent glass!)
    pal = _T3_FRONTIER_PALETTE
    lcy = ly - 0.32
    b.lathe(
        [(0.02, 0.08), (0.09, 0.04), (0.14, 0.0), (0.11, -0.02)],
        center=(lx, lcy, lz + 0.02), segs=16, mat="mkf_brass_copper", bucket="smooth", closed=False,
    )
    t3.add_fresnel_strobe_beacon(
        b, center=(lx, lcy, lz - 0.22), radius=0.092, height=0.22, guard_posts=6,
        base_mat="brass", cage_mat="gunmetal", reflector_mat="chrome", emitter_mat="emi_warm", palette=pal,
    )
    # Power whip feeding from pier conduit into lantern base + Wave 6G Tier-3 keystone & pier splice plates
    t3.add_braided_hose_loom(
        b, p0=(lx - 0.26, ly + 0.10, lz - 0.28), p1=(lx - 0.14, ly - 0.10, lz - 0.34),
        p2=(lx - 0.04, ly - 0.08, lz - 0.26), p3=(lx, ly, lz - 0.18),
        radius=0.012, strands=2, segs=12, ring_segs=8, n_clamps=1,
        hose_mat="rubber", clamp_mat="brass", accent_mat="brass", palette=pal,
    )
    t3.add_recessed_hex_bolt_plate(
        b, center=(0.0, -0.455, 3.28), width=0.52, height=0.38, thick=0.016, cols=3, rows=2,
        rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="accent", bolt_mat="brass", palette=pal,
    )
    for sx in (-1.56, 1.56):
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx, -0.52, 0.14), width=0.44, height=0.18, thick=0.014, cols=2, rows=2,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass", palette=pal,
        )
    t3.add_rivet_seam_strip(
        b, (-1.74, -0.36, 3.44), (1.74, -0.36, 3.44), width=0.042, thick=0.008,
        pitch=0.20, up=(0.0, -1.0, 0.0), strip_mat="gunmetal", rivet_mat="brass", palette=pal,
    )


def build_mkf_salvage_nacelle_shell_4m(b: FrontierMicroBuilder) -> None:
    """Curved weathered salvaged starship engine cowling & ribbed heat-shield vault repurposed as a frontier roof/wall."""
    # Main curved starship nacelle barrel shell (146-deg vault arc, 4.0m long, raised on cradle feet)
    cz = 0.88
    r_out, r_in = 1.28, 1.14
    b.curved_shell(
        r_out, r_in, 4.00, -73.0, 73.0, segs_arc=28, segs_len=6,
        center=(0.0, 0.0, cz), mat="mk_armor_hull", bucket="smooth", taper_end=0.93,
    )
    # Layered weathered accent-painted cowling band & bolted inspection hatch plates along the arc
    b.curved_shell(
        r_out + 0.035, r_out - 0.005, 1.32, -62.0, 62.0, segs_arc=24, segs_len=3,
        center=(-0.65, 0.0, cz), mat="mk_accent_paint", bucket="smooth", taper_end=0.97,
    )
    b.curved_shell(
        r_out + 0.028, r_out - 0.005, 0.96, -34.0, 34.0, segs_arc=16, segs_len=2,
        center=(0.95, 0.0, cz), mat="mkf_corrugated_rust", bucket="smooth", taper_end=0.98,
    )
    # Heavy bolted circumferential nacelle stiffening ribs (5 structural bulkheads!)
    for ix, x in enumerate((-1.88, -0.96, 0.0, 0.96, 1.88)):
        sc = 1.0 - 0.035 * ((x + 2.0) / 4.0)
        b.curved_shell(
            (r_out + 0.085) * sc, (r_in - 0.06) * sc, 0.14, -76.0, 76.0, segs_arc=24, segs_len=1,
            center=(x, 0.0, cz), mat="mk_gunmetal", bucket="mech",
        )
        # Bolts along outer rib flange
        for ia in range(9):
            a = math.radians(-64.0 + ia * 16.0)
            rr = (r_out + 0.095) * sc
            b.hex_bolt(
                (x, math.sin(a) * rr, cz + math.cos(a) * rr),
                rot=(-a, 0.0, 0.0), radius=0.018, height=0.018, mat="mk_chrome",
            )

    # 7 longitudinal aerodynamic heat-shield strake ribs running down the cowling back
    for ia in range(-3, 4):
        a = math.radians(ia * 21.0)
        p0 = Vector((-1.92, math.sin(a) * (r_out + 0.04), cz + math.cos(a) * (r_out + 0.04)))
        p1 = Vector((+1.92, math.sin(a) * (r_out * 0.93 + 0.04), cz + math.cos(a) * (r_out * 0.93 + 0.04)))
        b.beam(tuple(p0), tuple(p1), 0.055, 0.075, "mk_steel_frame", bucket="mech")

    # Leading-edge ablative ceramic heat-shield lip tiles along X=-1.98 intake rim!
    for ia in range(11):
        a = math.radians(-65.0 + ia * 13.0)
        py = math.sin(a) * (r_out + 0.025)
        pz = cz + math.cos(a) * (r_out + 0.025)
        b.chamfer_box(
            (-1.96, py, pz), (0.24, 0.24, 0.065), cut=0.035,
            mat="mk_ceramic_tile", bucket="plate", rot=(-a, 0.0, 0.0),
        )

    # Remnant turbine stator vanes tucked inside the intake throat (-X end)
    for ia in range(11):
        a = math.radians(-65.0 + ia * 13.0)
        p0 = (-1.74, math.sin(a) * (r_in - 0.02), cz + math.cos(a) * (r_in - 0.02))
        p1 = (-1.74, math.sin(a) * (r_in * 0.56), cz + math.cos(a) * (r_in * 0.56))
        b.beam(p0, p1, 0.085, 0.022, "mk_gunmetal", bucket="mech")
    b.curved_shell(
        r_in * 0.58, r_in * 0.52, 0.22, -68.0, 68.0, segs_arc=18, segs_len=1,
        center=(-1.74, 0.0, cz), mat="mk_steel_dark", bucket="mech",
    )

    # Heavy salvaged frontier mounting cradle sleepers (weathered timber beams + bolted steel brackets at Z=0..0.42)
    for sy in (-1.18, 1.18):
        b.box((0.0, sy, 0.11), (4.00, 0.24, 0.22), "mkf_weathered_wood", bucket="heavy")
        for x in (-1.65, -0.55, 0.55, 1.65):
            b.chamfer_box((x, sy, 0.26), (0.26, 0.28, 0.16), cut=0.025, mat="mk_steel_frame", bucket="mech")
            b.beam((x, sy, 0.30), (x, sy * 0.96, 1.18), 0.10, 0.12, "mk_gunmetal", bucket="mech")
            b.hex_bolt((x, sy - 0.12 * (1 if sy < 0 else -1), 0.26), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.022, mat="mk_chrome")

    # Exterior salvaged fuel bleed pipe + glowing amber warning strip along flank + Wave 6G Tier-3 frontier hardware
    pal = _T3_FRONTIER_PALETTE
    b.tube((-1.75, -1.26, 1.16), (1.75, -1.22, 1.14), 0.036, "mkf_brass_copper", segs=12, bucket="smooth")
    b.flange_joint((-0.45, -1.24, 1.15), (0.0, math.pi * 0.5, 0.0), 0.036, mat="mk_gunmetal", bolt_count=6)
    b.flange_joint((+0.65, -1.23, 1.145), (0.0, math.pi * 0.5, 0.0), 0.036, mat="mk_gunmetal", bolt_count=6)
    b.box((0.0, -1.25, 1.05), (1.10, 0.025, 0.032), "mk_emissive_amber", bucket="raw")
    t3.add_rotary_handwheel_valve(
        b, center=(0.12, -1.28, 1.15), radius=0.088, spokes=5, stem_h=0.09,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", nut_mat="brass", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, center=(-1.12, -1.24, 0.96), width=0.26, height=0.20, depth=0.075, glands_bottom=2, glands_side=1,
        box_mat="gunmetal", gland_mat="brass", palette=pal,
    )
    for sy in (-1.18, 1.18):
        sgn = 1.0 if sy > 0 else -1.0
        t3.add_rivet_seam_strip(
            b, (-1.86, sy + sgn * 0.122, 0.12), (1.86, sy + sgn * 0.122, 0.12), width=0.044, thick=0.008,
            pitch=0.22, up=(0.0, sgn, 0.0), strip_mat="gunmetal", rivet_mat="brass", palette=pal,
        )
        for bx in (-1.10, 1.10):
            t3.add_recessed_hex_bolt_plate(
                b, center=(bx, sy + sgn * 0.125, 0.26), width=0.24, height=0.14, thick=0.012, cols=2, rows=2,
                rot=(-sgn * math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass", palette=pal,
            )


def build_mkf_catenary_awning_4m(b: FrontierMicroBuilder) -> None:
    """True hyperbolic catenary draped woven canvas sun-canopy with ripples, brass grommets, lashed spars & guy ropes."""
    # Rear weathered timber ledger beam (wall mount at Y=+1.05, Z=2.62) + steel pivot wall brackets
    b.box((0.0, 1.04, 2.64), (4.06, 0.16, 0.18), "mkf_weathered_wood", bucket="heavy")
    for x in (-1.82, 0.0, 1.82):
        b.chamfer_box((x, 1.14, 2.64), (0.20, 0.10, 0.44), cut=0.02, mat="mk_gunmetal", bucket="mech")
        b.bolt_row((x, 1.08, 2.48), (x, 1.08, 2.80), 3, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.015, mat="mk_chrome")
        b.clevis_yoke((x, 0.98, 2.58), rot=(-math.pi * 0.5, 0.0, 0.0), width=0.14, depth=0.14, pin_r=0.022, mat="mk_steel_frame")

    # Twin front raked steel/carbon support posts (Z=0..2.22, Y=-1.10) with bolted ground plates & guy anchors
    for sx in (-1.92, 1.92):
        # Ground footing plate + bolts
        b.chamfer_box((sx, -1.08, 0.04), (0.34, 0.34, 0.08), cut=0.04, mat="mk_gunmetal", bucket="heavy")
        b.bolt_circle((sx, -1.08, 0.085), 0.12, 4, bolt_r=0.014, mat="mk_chrome")
        # Slightly raked tubular steel mast
        b.tube((sx, -1.08, 0.08), (sx * 1.02, -1.16, 2.26), 0.038, "mk_steel_frame", segs=14, bucket="smooth")
        b.cylinder((sx * 1.02, -1.16, 2.28), 0.050, 0.08, "mkf_brass_copper", segs=12, bucket="fine")
        # Sloped lashed outrigger spar tying rear ledger to front post top
        b.tube((sx * 0.96, 1.00, 2.64), (sx * 1.02, -1.24, 2.22), 0.032, "mk_gunmetal", segs=12, bucket="smooth")
        # Rope lashing wraps around spar/post intersection
        b.helical_coil((sx * 1.01, -1.14, 2.22), 0.056, 0.12, 4.5, 0.010, steps_per_turn=14, ring_segs=6, mat="mkf_canvas_cream")
        # Taut diagonal guy-rope with brass turnbuckle down to front ground stake!
        stake = (sx * 1.06, -1.58, 0.06)
        b.cylinder((stake[0], stake[1], 0.10), 0.024, 0.22, "mk_steel_frame", segs=8, bucket="fine", rot=(0.28, 0.0, 0.0))
        b.tube((sx * 1.02, -1.16, 2.24), stake, 0.008, "mkf_canvas_cream", segs=8, bucket="smooth")
        mid_g = Vector((sx * 1.02, -1.16, 2.24)).lerp(Vector(stake), 0.68)
        b.cylinder(tuple(mid_g), 0.018, 0.16, "mkf_brass_copper", segs=10, bucket="fine", rot=(0.20, 0.0, 0.0))

    # Central light ridge spar + front tension wire
    b.tube((0.0, 1.00, 2.64), (0.0, -1.14, 2.26), 0.026, "mkf_weathered_wood", segs=12, bucket="smooth")
    b.tube((-1.95, -1.16, 2.23), (1.95, -1.16, 2.23), 0.012, "mk_chrome", segs=10, bucket="smooth")

    # True hyperbolic catenary draped woven canvas canopy (2 stitched overlapping panels for lived-in bazaar character!)
    b.catenary_cloth(
        width=2.04, depth=2.26, sag_x=0.16, sag_y=0.18, slope_z=-0.42, ripple_amp=0.026,
        thick=0.018, nx=18, ny=16, center=(-0.97, -0.08, 2.42), mat="mkf_canvas_tarp", scallop_x=0.075,
    )
    b.catenary_cloth(
        width=2.04, depth=2.26, sag_x=0.18, sag_y=0.16, slope_z=-0.42, ripple_amp=0.024,
        thick=0.018, nx=18, ny=16, center=(+0.97, -0.08, 2.43), mat="mkf_canvas_cream", scallop_x=0.075,
    )

    # 10 real brass grommet rings + tie-cords along front & back edges of the draped canopy!
    for gx in (-1.86, -0.96, 0.0, 0.96, 1.86):
        b.ring((gx, -1.14, 2.22), 0.036, 0.018, 0.022, "mkf_brass_copper", segs=14, bucket="fine")
        b.ring((gx, 0.96, 2.62), 0.036, 0.018, 0.022, "mkf_brass_copper", segs=14, bucket="fine")
        b.tube((gx, -1.14, 2.22), (gx, -1.16, 2.23), 0.009, "mkf_canvas_cream", segs=6, bucket="smooth")

    # Warm festoon string lights draped cleanly underneath the front edge + Wave 6G Tier-3 tension struts & anchor plates!
    pal = _T3_FRONTIER_PALETTE
    fest_pts = [Vector((-1.90 + i * 0.38, -1.12, 2.16 - 0.16 * math.sin(math.pi * i / 10.0))) for i in range(11)]
    b.sweep_polyline(fest_pts, radius=0.007, ring_segs=6, mat="mk_steel_dark", bucket="smooth")
    for pt in fest_pts[1:-1]:
        b.cylinder((pt.x, pt.y, pt.z - 0.03), 0.014, 0.035, "mkf_brass_copper", segs=10, bucket="fine")
        b.sphere((pt.x, pt.y, pt.z - 0.072), 0.032, "mk_emissive_warm", u_segs=12, v_segs=8, bucket="raw")
    for sx in (-1.92, 1.92):
        t3.add_machined_anchor_flange(
            b, center=(sx, -1.08, 0.0), outer_r=0.165, inner_r=0.072, height=0.068, bolt_count=4, gusset_count=4,
            mat="gunmetal", bolt_mat="brass", palette=pal,
        )
        t3.add_awning_tension_strut_and_grommet(
            b, p_wall=(sx * 0.94, 1.02, 2.62), p_edge=(sx * 0.98, -1.14, 2.22),
            strut_r=0.018, wire_r=0.006, mat="frame", hardware_mat="chrome", grommet_mat="brass", palette=pal,
        )
    for x in (-1.82, 0.0, 1.82):
        t3.add_recessed_hex_bolt_plate(
            b, center=(x, 1.08, 2.64), width=0.18, height=0.38, thick=0.014, cols=2, rows=3,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass", palette=pal,
        )


def build_mkf_corrugated_patch_4m(b: FrontierMicroBuilder) -> None:
    """3D sinusoidal dented rusted corrugated iron shanty wall panel with bolted angle-iron frame, rivets & junction box."""
    W, H = 4.00, 3.20
    # Heavy welded angle-iron / C-channel perimeter frame
    b.c_channel((-W * 0.5, 0.0, 0.06), (W * 0.5, 0.0, 0.06), depth=0.14, flange_w=0.12, mat="mk_steel_frame", bucket="mech")
    b.c_channel((-W * 0.5, 0.0, H - 0.06), (W * 0.5, 0.0, H - 0.06), depth=0.14, flange_w=0.12, mat="mk_steel_frame", bucket="mech")
    b.c_channel((-W * 0.5 + 0.06, 0.0, 0.0), (-W * 0.5 + 0.06, 0.0, H), depth=0.14, flange_w=0.12, mat="mk_steel_frame", bucket="mech")
    b.c_channel((+W * 0.5 - 0.06, 0.0, 0.0), (+W * 0.5 - 0.06, 0.0, H), depth=0.14, flange_w=0.12, mat="mk_steel_frame", bucket="mech")
    # Horizontal mid-girts & rear diagonal X-bracing
    for mz in (1.08, 2.14):
        b.box((0.0, 0.045, mz), (W - 0.16, 0.06, 0.085), "mk_gunmetal", bucket="mech")
    b.beam((-1.86, 0.07, 0.14), (1.86, 0.07, H - 0.14), 0.045, 0.032, "mk_steel_frame", bucket="mech")
    b.beam((-1.86, 0.07, H - 0.14), (1.86, 0.07, 0.14), 0.045, 0.032, "mk_steel_frame", bucket="mech")

    # 3 staggered overlapping true 3D sinusoidal rusted corrugated iron sheets!
    b.corrugated_sheet(
        1.48, H - 0.16, wave_amp=0.030, wave_pitch=0.135, thick=0.012, dent_amp=0.018, dent_seed=1.1,
        center=(-1.24, -0.02, H * 0.5), mat="mkf_corrugated_rust", vertical_waves=True,
    )
    b.corrugated_sheet(
        1.52, H - 0.16, wave_amp=0.030, wave_pitch=0.135, thick=0.012, dent_amp=0.020, dent_seed=3.4,
        center=(0.02, -0.048, H * 0.5), mat="mkf_corrugated_rust", vertical_waves=True,
    )
    b.corrugated_sheet(
        1.46, H - 0.16, wave_amp=0.030, wave_pitch=0.135, thick=0.012, dent_amp=0.015, dent_seed=5.9,
        center=(+1.26, -0.024, H * 0.5), mat="mkf_corrugated_rust", vertical_waves=True,
    )

    # Riveted mismatched salvaged painted starship hull patch bolted across lower-left quadrant!
    b.chamfer_box((-0.92, -0.088, 1.06), (1.28, 0.032, 0.96), cut=0.06, mat="mk_accent_paint", bucket="plate", rot=(0.0, 0.025, 0.0))
    b.bolt_row((-1.48, -0.106, 1.48), (-0.36, -0.106, 1.48), 6, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.014, mat="mk_chrome")
    b.bolt_row((-1.48, -0.106, 0.64), (-0.36, -0.106, 0.64), 6, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.014, mat="mk_chrome")
    # Horizontal bolted steel batten strap across upper seam + hex fasteners
    b.box((0.0, -0.082, 2.14), (W - 0.14, 0.028, 0.075), "mk_gunmetal", bucket="mech")
    b.bolt_row((-1.80, -0.098, 2.14), (1.80, -0.098, 2.14), 12, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.014, mat="mk_chrome")
    # Corner gusset plates with bolts
    for sx in (-1.0, 1.0):
        for sz in (0.18, H - 0.18):
            b.box((sx * 1.82, -0.088, sz), (0.28, 0.035, 0.28), "mk_gunmetal", bucket="mech")
            b.hex_bolt((sx * 1.82, -0.11, sz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.018, mat="mk_chrome")

    # Exterior weathered frontier electrical junction box + glowing amber pilot light + sagging Bezier conduit!
    jx, jy, jz = 1.18, -0.14, 1.56
    b.chamfer_box((jx, jy, jz), (0.42, 0.18, 0.54), cut=0.022, mat="mk_armor_hull", bucket="plate")
    b.box((jx, jy - 0.095, jz), (0.36, 0.025, 0.46), "mk_gunmetal", bucket="mech")
    b.box((jx + 0.12, jy - 0.11, jz + 0.15), (0.045, 0.02, 0.045), "mk_emissive_amber", bucket="raw")
    b.cylinder((jx - 0.11, jy - 0.11, jz + 0.15), 0.028, 0.024, "mk_accent_red", segs=10, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.atlas_quad((jx, jy - 0.112, jz - 0.08), 0.30, 0.12, atlas="signage", region="danger_high_voltage", facing="-Y")
    # Rigid conduit rising out of top + Wave 6G Tier-3 rugged frontier patch cladding, NEMA box, breaker & braided whip!
    pal = _T3_FRONTIER_PALETTE
    b.tube((jx - 0.08, jy, jz + 0.27), (jx - 0.08, jy + 0.02, H - 0.10), 0.022, "mk_steel_frame", segs=10, bucket="smooth")
    t3.add_cable_gland_junction_box(
        b, center=(jx, jy - 0.06, jz), width=0.34, height=0.38, depth=0.085, glands_bottom=3, glands_side=1,
        box_mat="hull", lid_mat="gunmetal", gland_mat="brass", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, p0=(jx + 0.06, jy, jz - 0.24), p1=(jx + 0.18, jy - 0.10, jz - 0.68),
        p2=(jx + 0.56, jy - 0.08, jz - 0.62), p3=(1.86, -0.08, 0.92),
        radius=0.016, strands=2, segs=18, ring_segs=8, n_clamps=2,
        hose_mat="rubber", clamp_mat="brass", accent_mat="brass", palette=pal,
    )
    t3.add_corrugated_ribbed_sheet_panel(
        b, center=(0.88, -0.052, 2.66), width=1.44, height=0.86, depth=0.038, ribs=8,
        sheet_mat="mkf_corrugated_rust", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
    )
    t3.add_rivet_seam_strip(
        b, (-1.82, -0.095, 2.14), (1.82, -0.095, 2.14), width=0.048, thick=0.008,
        pitch=0.16, up=(0.0, -1.0, 0.0), strip_mat="gunmetal", rivet_mat="brass", palette=pal,
    )
    t3.add_recessed_hex_bolt_plate(
        b, center=(-0.92, -0.100, 1.06), width=0.72, height=0.52, thick=0.014, cols=3, rows=2,
        rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="accent", bolt_mat="brass", palette=pal,
    )


def build_mkf_shutter_window_4m(b: FrontierMicroBuilder) -> None:
    """Deep recessed frontier louvered metal storm-shutter window with exterior AC/atmospheric condenser & drip hose."""
    W, H = 4.00, 2.40
    # Thick sculpted adobe wall surround with deep chamfered window reveal (opening 2.10 x 1.32m at Z=0.78..2.10)
    b.box((-1.50, 0.0, H * 0.5), (1.00, 0.44, H), "mkf_adobe_plaster", bucket="heavy")
    b.box((+1.50, 0.0, H * 0.5), (1.00, 0.44, H), "mkf_adobe_plaster", bucket="heavy")
    b.box((0.0, 0.0, 0.39), (2.06, 0.44, 0.78), "mkf_adobe_plaster", bucket="heavy")
    b.box((0.0, 0.0, 2.24), (2.06, 0.44, 0.32), "mkf_adobe_plaster", bucket="heavy")
    # Heavy projecting carved sandstone sill + lintel hood
    b.chamfer_box((0.0, -0.08, 0.74), (2.36, 0.64, 0.14), cut=0.03, mat="mkf_sandstone", bucket="heavy")
    b.chamfer_box((0.0, -0.06, 2.14), (2.42, 0.58, 0.18), cut=0.035, mat="mkf_sandstone", bucket="heavy")

    # Recessed weathered steel window frame, mullions & forged desert security bars (100% OPAQUE — ZERO glass!)
    pal = _T3_FRONTIER_PALETTE
    b.box((0.0, 0.14, 1.44), (2.04, 0.028, 1.28), "mk_steel_dark", bucket="mech")
    for mx in (-0.98, 0.0, 0.98):
        b.box((mx, 0.06, 1.44), (0.075, 0.14, 1.32), "mk_steel_dark", bucket="mech")
    for mz in (0.82, 1.44, 2.06):
        b.box((0.0, 0.06, mz), (2.04, 0.14, 0.065), "mk_steel_dark", bucket="mech")
    for b_bar in (-0.64, -0.32, 0.32, 0.64):
        b.cylinder((b_bar, 0.05, 1.44), 0.011, 1.24, "mkf_corrugated_rust", segs=8, bucket="smooth")
    # Warm recessed ambient interior sconce slit so window reads warmly lived-in
    b.box((0.0, 0.11, 1.12), (1.84, 0.014, 0.065), "mk_emissive_warm", bucket="raw")

    # Twin hinged louvered metal storm shutters (left open 128 deg, right ajar 58 deg) with strap hinges & prop rods!
    for side, open_deg in ((-1.0, -124.0), (+1.0, 56.0)):
        hinge_x = side * 1.03
        hinge_y = -0.22
        b.push_xform(Matrix.Translation(Vector((hinge_x, hinge_y, 1.44))) @ Matrix.Rotation(math.radians(open_deg), 4, "Z"))
        sx_off = -side * 0.50
        # Outer welded shutter stile & rail frame
        b.box((sx_off, 0.0, 0.61), (1.00, 0.055, 0.08), "mk_accent_paint", bucket="mech")
        b.box((sx_off, 0.0, -0.61), (1.00, 0.055, 0.08), "mk_accent_paint", bucket="mech")
        b.box((sx_off - 0.46, 0.0, 0.0), (0.08, 0.055, 1.26), "mk_accent_paint", bucket="mech")
        b.box((sx_off + 0.46, 0.0, 0.0), (0.08, 0.055, 1.26), "mk_accent_paint", bucket="mech")
        # 11 angled ventilation storm louver blades
        b.louver_slats((sx_off, 0.0, 0.0), width=0.84, height=1.10, depth=0.065, count=11, angle_deg=32.0, mat="mk_gunmetal")
        # Forged hinge barrels + bolted iron straps
        for hz in (-0.42, 0.42):
            b.cylinder((0.0, 0.0, hz), 0.024, 0.14, "mk_gunmetal", segs=10, bucket="fine")
            b.box((sx_off * 0.42, -0.032, hz), (0.36, 0.016, 0.048), "mk_steel_dark", bucket="fine")
        b.pop_xform()
    # Stay rod propping the right ajar shutter
    b.tube((0.92, -0.24, 0.84), (1.42, -0.62, 0.90), 0.010, "mk_chrome", segs=8, bucket="smooth")

    # Exterior AC / Atmospheric Condenser Unit mounted under right side of window sill (Z=0.14..0.68)!
    cx, cy, cz = 0.68, -0.44, 0.40
    # Twin L-brackets bolted to adobe wall
    for bx in (cx - 0.34, cx + 0.34):
        b.box((bx, -0.24, cz - 0.14), (0.055, 0.06, 0.42), "mk_steel_frame", bucket="mech")
        b.box((bx, -0.44, cz - 0.26), (0.055, 0.44, 0.055), "mk_steel_frame", bucket="mech")
        b.beam((bx, -0.24, cz - 0.36), (bx, -0.58, cz - 0.25), 0.035, 0.035, "mk_gunmetal", bucket="mech")
    # Condenser cabinet housing
    b.chamfer_box((cx, cy, cz), (0.86, 0.38, 0.48), cut=0.025, mat="mk_armor_hull", bucket="plate")
    # Circular fan shroud + 7-blade impeller + concentric wire safety grille!
    fx = cx - 0.14
    b.ring((fx, cy - 0.19, cz), 0.19, 0.16, 0.05, "mk_gunmetal", segs=24, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((fx, cy - 0.15, cz), 0.165, 0.04, "mk_steel_dark", segs=20, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((fx, cy - 0.17, cz), 0.042, 0.05, "mk_chrome", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    for bi in range(7):
        a = bi * 2.0 * math.pi / 7.0
        b.push_xform(Matrix.Translation(Vector((fx, cy - 0.17, cz))) @ Matrix.Rotation(a, 4, "Y"))
        b.box((0.09, 0.0, 0.0), (0.12, 0.012, 0.046), "mk_gunmetal", bucket="fine", rot=(0.45, 0.0, 0.0))
        b.pop_xform()
    for gr in (0.075, 0.125, 0.172):
        b.ring((fx, cy - 0.215, cz), gr + 0.006, gr, 0.008, "mk_chrome", segs=20, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    # Side cooling louvers + copper refrigerant coils + pressure gauge + Wave 6G Tier-3 shutter hinges, louvers & drip loom!
    t3.add_angled_louver_vent_grille(
        b, center=(cx + 0.26, cy - 0.19, cz), width=0.22, height=0.34, depth=0.042, blade_count=6, angle_deg=26.0, palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, center=(cx, cy + 0.14, cz), width=0.58, depth=0.085, height=0.34, fin_count=10,
        rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", pipe_mat="brass", palette=pal,
    )
    b.helical_coil((cx + 0.48, cy + 0.02, cz), 0.055, 0.26, 4.5, 0.012, steps_per_turn=14, ring_segs=8, mat="mkf_brass_copper")
    b.pressure_gauge((cx + 0.26, cy - 0.20, cz + 0.17), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.038, glow_mat="mk_emissive_cyan")
    t3.add_braided_hose_loom(
        b, p0=(cx - 0.36, cy + 0.04, cz - 0.22), p1=(cx - 0.52, cy - 0.10, cz - 0.36),
        p2=(cx - 0.78, -0.28, 0.14), p3=(cx - 1.05, -0.26, 0.04),
        radius=0.013, strands=2, segs=16, ring_segs=8, n_clamps=2,
        hose_mat="rubber", clamp_mat="brass", accent_mat="brass", palette=pal,
    )
    for sx_h in (-1.03, 1.03):
        for hz in (1.02, 1.86):
            t3.add_hinge_knuckle_pin(
                b, center=(sx_h, -0.22, hz), length=0.14, leaf_w=0.046, leaf_t=0.010, knuckle_r=0.014,
                knuckles=5, mat="gunmetal", pin_mat="brass", palette=pal,
            )
    t3.add_architectural_coping_drip_trim(
        b, center=(0.0, -0.06, 2.20), length=2.36, width=0.52, height=0.068, joints=2,
        coping_mat="concrete", trim_mat="gunmetal", palette=pal,
    )


def build_mkf_stone_step_riser_4m(b: FrontierMicroBuilder) -> None:
    """Sculpted chipped cyclopean sandstone frontier stair steps flanked by welded rusted-pipe handrails & step lanterns."""
    n_steps = 5
    step_h = 0.24
    step_d = 0.40
    # 5 courses of individually hand-cut bevelled cyclopean sandstone blocks (staggered masonry seams!)
    block_splits = [
        [-1.65, -0.62, 0.44, 1.65],
        [-1.65, -0.35, 0.78, 1.65],
        [-1.65, -0.82, 0.22, 1.65],
        [-1.65, -0.48, 0.60, 1.65],
        [-1.65, -0.70, 0.36, 1.65],
    ]
    for si in range(n_steps):
        z_top = (si + 1) * step_h
        y_front = -1.00 + si * step_d
        y_back = 1.04
        depth_full = y_back - y_front
        # Structural sandstone fill core beneath each tread
        b.box((0.0, (y_front + y_back) * 0.5, z_top - step_h * 0.5), (3.30, depth_full, step_h - 0.01), "mkf_sandstone", bucket="heavy")
        # Sculpted chipped individual overhanging tread stones along the front nose!
        splits = block_splits[si]
        for bi in range(len(splits) - 1):
            x0, x1 = splits[bi], splits[bi + 1]
            cx = (x0 + x1) * 0.5
            bw = (x1 - x0) - 0.018
            # Slight authentic frontier height/skew variation per block
            dz_var = 0.006 * math.sin(si * 2.3 + bi * 1.7)
            b.chamfer_box(
                (cx, y_front + step_d * 0.50, z_top - 0.045 + dz_var),
                (bw, step_d + 0.04, 0.095), cut=0.022,
                mat="mkf_sandstone", bucket="heavy",
            )

    # Heavy battered sandstone flank cheek walls on both sides (X=+-1.80)
    for sx in (-1.80, 1.80):
        pts_cheek = [(-1.04, 0.0), (1.06, 0.0), (1.06, 1.32), (-0.72, 1.32), (-1.04, 0.42)]
        b.extrude_poly(pts_cheek, 0.36, axis="X", center=(sx, 0.0, 0.0), mat="mkf_sandstone", bucket="heavy")
        # Weathered sandstone sloped coping capstones
        b.chamfer_box((sx, 0.16, 1.34), (0.42, 1.86, 0.09), cut=0.025, mat="mkf_adobe_plaster", bucket="heavy")

    # Welded rusted-pipe industrial handrails flanking both sides with bolted floor flanges & tee fittings!
    for sx in (-1.52, 1.52):
        posts = [
            (sx, -0.92, step_h * 1.0, step_h * 1.0 + 0.94),
            (sx, -0.02, step_h * 3.0, step_h * 3.0 + 0.94),
            (sx, +0.86, step_h * 5.0, step_h * 5.0 + 0.94),
        ]
        for px, py, z0, z1 in posts:
            b.cylinder((px, py, z0 + 0.018), 0.072, 0.036, "mk_gunmetal", segs=12, bucket="mech")
            b.bolt_circle((px, py, z0 + 0.040), 0.052, 4, bolt_r=0.009, mat="mk_chrome")
            b.tube((px, py, z0 + 0.03), (px, py, z1), 0.026, "mkf_corrugated_rust", segs=12, bucket="smooth")
            b.cylinder((px, py, z1), 0.036, 0.068, "mk_gunmetal", segs=12, bucket="fine")
            b.cylinder((px, py, z0 + 0.52), 0.034, 0.062, "mk_gunmetal", segs=12, bucket="fine")
        # Sloped top rail & mid knee rail
        b.tube((sx, -0.98, posts[0][3] - 0.04), (sx, 0.96, posts[2][3] + 0.04), 0.028, "mk_steel_frame", segs=14, bucket="smooth")
        b.tube((sx, -0.92, posts[0][2] + 0.52), (sx, 0.86, posts[2][2] + 0.52), 0.020, "mkf_corrugated_rust", segs=10, bucket="smooth")

    # 4 recessed brass-louvered warm LED step lanterns built into the stone risers!
    for si in (0, 2, 4):
        lz = si * step_h + step_h * 0.48
        ly = -1.00 + si * step_d - 0.015
        for lx in (-1.12, 1.12):
            b.chamfer_box((lx, ly, lz), (0.24, 0.045, 0.11), cut=0.012, mat="mkf_brass_copper", bucket="fine")
            b.box((lx, ly - 0.022, lz - 0.01), (0.18, 0.014, 0.055), "mk_emissive_warm", bucket="raw")
            # Protective slanted brass louver hood over the warm lens
            b.box((lx, ly - 0.032, lz + 0.026), (0.20, 0.045, 0.014), "mkf_brass_copper", bucket="fine", rot=(0.35, 0.0, 0.0))
    # Wave 6G Tier-3 cheek wall sandstone coping drip trim, handrail anchor flanges & rusted iron splice plates
    pal = _T3_FRONTIER_PALETTE
    for sx in (-1.80, 1.80):
        t3.add_architectural_coping_drip_trim(
            b, center=(sx, 0.16, 1.35), length=1.78, width=0.38, height=0.072, joints=2,
            rot=(0.0, 0.0, math.pi * 0.5), coping_mat="concrete", trim_mat="brass", palette=pal,
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx, -1.04, 0.24), width=0.26, height=0.22, thick=0.014, cols=2, rows=2,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass", palette=pal,
        )
    for sx in (-1.52, 1.52):
        for py, z0 in ((-0.92, step_h * 1.0), (-0.02, step_h * 3.0), (0.86, step_h * 5.0)):
            t3.add_machined_anchor_flange(
                b, center=(sx, py, z0), outer_r=0.076, inner_r=0.032, height=0.042, bolt_count=4, gusset_count=2,
                mat="gunmetal", bolt_mat="brass", palette=pal,
            )


def build_mkf_skywalk_timber_steel_4m(b: FrontierMicroBuilder) -> None:
    """Hybrid frontier elevated walkway combining heavy weathered steel trusses, bevelled timber slats & cable rails."""
    W = 4.00
    D = 1.66
    deck_z = 0.44
    # 1. Underslung heavy steel Warren side trusses (Z=0.04..0.42) + cross-stringers
    for sy in (-D * 0.44, +D * 0.44):
        b.ibeam((-W * 0.5, sy, 0.06), (W * 0.5, sy, 0.06), depth=0.09, flange_w=0.09, web_t=0.022, flange_t=0.024, mat="mk_steel_frame", bucket="mech")
        b.ibeam((-W * 0.5, sy, deck_z - 0.05), (W * 0.5, sy, deck_z - 0.05), depth=0.09, flange_w=0.09, web_t=0.022, flange_t=0.024, mat="mk_steel_frame", bucket="mech")
        n_bays = 6
        step_x = W / n_bays
        for bi in range(n_bays):
            x0 = -W * 0.5 + bi * step_x
            x1 = x0 + step_x
            if bi % 2 == 0:
                b.beam((x0, sy, 0.06), (x1, sy, deck_z - 0.05), 0.045, 0.048, "mk_gunmetal", bucket="mech")
            else:
                b.beam((x0, sy, deck_z - 0.05), (x1, sy, 0.06), 0.045, 0.048, "mk_gunmetal", bucket="mech")
            b.box((x0, sy, deck_z - 0.05), (0.14, 0.11, 0.12), "mk_gunmetal", bucket="mech")
            b.hex_bolt((x0, sy + (0.06 if sy > 0 else -0.06), deck_z - 0.05), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.014, mat="mk_chrome")
    # Transverse floor support cross-beams & center spine
    for ix in range(7):
        x = -W * 0.5 + ix * (W / 6.0)
        b.beam((x, -D * 0.46, deck_z - 0.06), (x, D * 0.46, deck_z - 0.06), 0.065, 0.075, "mk_steel_frame", bucket="mech")
    b.beam((-W * 0.5, 0.0, deck_z - 0.08), (W * 0.5, 0.0, deck_z - 0.08), 0.08, 0.09, "mk_gunmetal", bucket="mech")

    # 2. 20 individual bevelled weathered composite/timber deck planks with authentic plank spacing & bolts!
    n_planks = 20
    plank_pitch = W / n_planks
    for ip in range(n_planks):
        px = -W * 0.5 + (ip + 0.5) * plank_pitch
        dz_j = 0.004 * math.sin(ip * 1.9)
        b.chamfer_box(
            (px, 0.0, deck_z + 0.026 + dz_j),
            (plank_pitch - 0.020, D - 0.12, 0.052), cut=0.012,
            mat="mkf_weathered_wood", bucket="plate",
        )
        # Carriage bolt heads holding each plank onto side steel stringers
        for sy in (-D * 0.36, D * 0.36):
            b.cylinder((px, sy, deck_z + 0.054 + dz_j), 0.012, 0.010, "mk_gunmetal", segs=8, bucket="fine")

    # Steel perforated kick-plates & warm under-rail LED guide strip along both deck edges
    for sy in (-D * 0.47, D * 0.47):
        b.box((0.0, sy, deck_z + 0.095), (W, 0.028, 0.12), "mk_gunmetal", bucket="mech")
        b.box((0.0, sy * 0.94, deck_z + 0.055), (W - 0.24, 0.018, 0.022), "mk_emissive_warm", bucket="raw")

    # 3. Side steel stanchions + bevelled weathered timber top handrail + 3 tensioned rope/steel safety cables!
    for sy in (-D * 0.48, D * 0.48):
        sgn = 1.0 if sy > 0 else -1.0
        for x in (-1.92, -0.64, 0.64, 1.92):
            b.beam((x, sy, deck_z - 0.04), (x, sy + sgn * 0.06, deck_z + 1.02), 0.058, 0.068, "mk_steel_frame", bucket="mech")
            b.chamfer_box((x, sy + sgn * 0.02, deck_z + 0.06), (0.12, 0.11, 0.14), cut=0.016, mat="mk_gunmetal", bucket="mech")
            # Brass cable eyelets on every stanchion
            for cz in (deck_z + 0.32, deck_z + 0.56, deck_z + 0.80):
                b.ring((x, sy + sgn * 0.03, cz), 0.024, 0.012, 0.028, "mkf_brass_copper", segs=10, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        # Bevelled hardwood top handrail cap
        b.chamfer_box((0.0, sy + sgn * 0.06, deck_z + 1.04), (W, 0.088, 0.058), cut=0.015, mat="mkf_weathered_wood", bucket="plate")
        # 3 tensioned safety cables (top & bottom braided steel, middle hemp/composite rope) + turnbuckles!
        for ci, (cz, cmat) in enumerate(((deck_z + 0.32, "mk_chrome"), (deck_z + 0.56, "mkf_canvas_cream"), (deck_z + 0.80, "mk_chrome"))):
            b.tube((-W * 0.5, sy + sgn * 0.03, cz), (W * 0.5, sy + sgn * 0.03, cz), 0.011, cmat, segs=8, bucket="smooth")
            b.cylinder((-1.55 + ci * 0.14, sy + sgn * 0.03, cz), 0.020, 0.14, "mkf_brass_copper", segs=8, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    # Wave 6G Tier-3 kickplate rivet seams, truss knee gussets, bullnose deck reinforcement & bolted stanchion plates
    pal = _T3_FRONTIER_PALETTE
    t3.add_bullnose_slat_bench_deck(
        b, center=(0.0, 0.0, deck_z + 0.022), length=3.84, depth=0.62, thick=0.048, slat_count=5,
        slat_mat="wood", rail_mat="gunmetal", bolt_mat="brass", palette=pal,
    )
    for sy in (-D * 0.44, D * 0.44):
        sgn = 1.0 if sy > 0 else -1.0
        t3.add_rivet_seam_strip(
            b, (-1.92, sy + sgn * 0.045, deck_z + 0.095), (1.92, sy + sgn * 0.045, deck_z + 0.095),
            width=0.040, thick=0.008, pitch=0.18, up=(0.0, sgn, 0.0), strip_mat="gunmetal", rivet_mat="brass", palette=pal,
        )
        for bx in (-1.34, 0.0, 1.34):
            t3.add_recessed_hex_bolt_plate(
                b, center=(bx, sy + sgn * 0.048, 0.24), width=0.22, height=0.24, thick=0.014, cols=2, rows=2,
                rot=(-sgn * math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass", palette=pal,
            )
    for sx in (-1.92, 1.92):
        t3.add_gusset_bracket_rib(
            b, center=(sx, -D * 0.36, deck_z - 0.04), length=0.22, height=0.22, thick=0.018, flange_w=0.050,
            lightening_holes=1, rot=(math.pi, 0.0, math.pi * 0.5), mat="frame", flange_mat="gunmetal", palette=pal,
        )


def build_mkf_atmo_condenser_fin_unit(b: FrontierMicroBuilder) -> None:
    """High-detail atmospheric moisture-vaporator cooling-fin stack with gauges, copper coils & tripod braces."""
    # 1. Heavy braced tripod anchor legs with bolted footing shoes & turnbuckle stabilizer struts
    for i in range(3):
        a = i * 2.0 * math.pi / 3.0 + math.radians(30.0)
        ca, sa = math.cos(a), math.sin(a)
        fx, fy = ca * 0.68, sa * 0.68
        # Footing pad + anchor bolts
        b.chamfer_box((fx, fy, 0.04), (0.28, 0.28, 0.08), cut=0.04, mat="mk_gunmetal", bucket="heavy", rot=(0.0, 0.0, a))
        b.bolt_circle((fx, fy, 0.085), 0.095, 4, bolt_r=0.012, mat="mk_chrome")
        # Main angled tripod leg & cross-tie brace
        b.ibeam((fx, fy, 0.08), (ca * 0.28, sa * 0.28, 1.12), depth=0.08, flange_w=0.07, web_t=0.02, flange_t=0.022, mat="mk_steel_frame", bucket="mech")
        b.tube((fx * 0.78, fy * 0.78, 0.36), (0.0, 0.0, 0.52), 0.022, "mk_gunmetal", segs=10, bucket="smooth")
        b.clevis_yoke((ca * 0.32, sa * 0.32, 1.06), rot=(0.0, 0.0, a), width=0.12, depth=0.12, pin_r=0.020, mat="mk_gunmetal")

    # 2. Central pressurized moisture collection tank (Z=0.42..1.38) + bolted waist manifold
    b.lathe(
        [(0.06, 0.38), (0.28, 0.48), (0.34, 0.62), (0.34, 1.24), (0.28, 1.38), (0.20, 1.44)],
        center=(0.0, 0.0, 0.0), segs=24, mat="mk_armor_hull", bucket="smooth", closed=False,
    )
    b.ring((0.0, 0.0, 0.68), 0.375, 0.335, 0.075, "mk_gunmetal", segs=24, bucket="mech")
    b.ring((0.0, 0.0, 1.18), 0.375, 0.335, 0.075, "mk_gunmetal", segs=24, bucket="mech")
    b.bolt_circle((0.0, 0.0, 1.22), 0.355, 10, bolt_r=0.011, mat="mk_chrome")

    # 3. Tall 22-fin concentric aluminum/titanium vaporator cooling-fin stack (Z=1.44..2.66)!
    b.cylinder((0.0, 0.0, 2.05), 0.165, 1.26, "mk_steel_dark", segs=20, bucket="smooth")
    for fi in range(22):
        fz = 1.48 + fi * 0.054
        # Alternating slightly scalloped cooling fin diameters for authentic sci-fi condenser silhouette
        r_fin = 0.31 - 0.055 * (fi / 21.0) + (0.018 if fi % 4 == 0 else 0.0)
        b.ring((0.0, 0.0, fz), r_fin, 0.16, 0.016, "mk_armor_hull" if fi % 4 else "mk_chrome", segs=24, bucket="fine")
    # 4 vertical chrome tie-rods clamping the entire fin stack!
    for ri in range(4):
        a = ri * math.pi * 0.5 + math.pi * 0.25
        rx, ry = math.cos(a) * 0.24, math.sin(a) * 0.24
        b.tube((rx, ry, 1.42), (rx, ry, 2.68), 0.012, "mk_chrome", segs=8, bucket="smooth")

    # 4. Helical copper condenser coils wrapping the mid-tank + gauges + Tier-3 rotary bleed valve, MFD & tripod flanges!
    pal = _T3_FRONTIER_PALETTE
    b.helical_coil((0.0, 0.0, 0.94), 0.39, 0.44, 5.5, 0.016, steps_per_turn=20, ring_segs=8, mat="mkf_brass_copper")
    b.pressure_gauge((-0.26, -0.32, 1.06), rot=(math.pi * 0.5, 0.0, -0.55), radius=0.052, glow_mat="mk_emissive_cyan")
    b.pressure_gauge((+0.26, -0.32, 1.06), rot=(math.pi * 0.5, 0.0, +0.55), radius=0.052, glow_mat="mk_emissive_amber")
    t3.add_rotary_handwheel_valve(
        b, center=(0.0, -0.36, 0.72), radius=0.105, spokes=5, stem_h=0.10,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", nut_mat="brass", palette=pal,
    )
    t3.add_recessed_mfd_bezel_screen(
        b, center=(0.0, -0.37, 1.06), width=0.28, height=0.22, depth=0.055,
        tile="weather_atmo", hood_depth=0.024, bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_cyan", palette=pal,
    )
    for i in range(3):
        a = i * 2.0 * math.pi / 3.0 + math.radians(30.0)
        t3.add_machined_anchor_flange(
            b, center=(math.cos(a) * 0.68, math.sin(a) * 0.68, 0.0), outer_r=0.145, inner_r=0.068,
            height=0.060, bolt_count=4, gusset_count=2, mat="gunmetal", bolt_mat="brass", palette=pal,
        )
    t3.add_cooling_fin_heatsink_block(
        b, center=(0.0, 0.34, 0.96), width=0.34, depth=0.095, height=0.34, fin_count=10,
        rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", pipe_mat="brass", palette=pal,
    )

    # 5. Upper atmospheric intake cowl, spun turbine dome & Tier-3 Fresnel wind-vane beacon (Z=2.66..3.25)
    b.lathe(
        [(0.24, 2.66), (0.28, 2.74), (0.26, 2.86), (0.14, 2.96), (0.05, 3.02)],
        center=(0.0, 0.0, 0.0), segs=20, mat="mk_accent_paint", bucket="smooth", closed=False,
    )
    t3.add_fresnel_strobe_beacon(
        b, center=(0.0, 0.0, 3.00), radius=0.055, height=0.22, guard_posts=4,
        base_mat="gunmetal", cage_mat="brass", emitter_mat="emi_cyan", palette=pal,
    )
    for wi in range(3):
        a = wi * 2.0 * math.pi / 3.0
        b.tube((0.0, 0.0, 3.12), (math.cos(a) * 0.22, math.sin(a) * 0.22, 3.12), 0.008, "mk_chrome", segs=6, bucket="smooth")
        b.sphere((math.cos(a) * 0.23, math.sin(a) * 0.23, 3.12), 0.026, "mkf_brass_copper", u_segs=10, v_segs=8, bucket="smooth")


def build_mkf_solar_wing_panel_4m(b: FrontierMicroBuilder) -> None:
    """Sleek cantilevered articulated photovoltaic collector panel on hydraulic tilt yoke w/ junction leads & hail-guard."""
    # 1. Heavy bolted concrete/steel anchor plinth + slewing azimuth turret pedestal (Z=0..1.35)
    b.chamfer_box((0.0, 0.18, 0.09), (0.86, 0.86, 0.18), cut=0.08, mat="mk_concrete", bucket="heavy")
    b.cylinder((0.0, 0.18, 0.24), 0.34, 0.12, "mk_gunmetal", segs=20, bucket="mech")
    b.bolt_circle((0.0, 0.18, 0.305), 0.28, 8, bolt_r=0.015, mat="mk_chrome")
    b.cylinder((0.0, 0.18, 0.72), 0.21, 0.86, "mk_armor_hull", segs=20, bucket="smooth", r_top=0.17)
    b.ring((0.0, 0.18, 0.96), 0.23, 0.17, 0.10, "mk_gunmetal", segs=20, bucket="mech")

    # Twin forged tilt clevis yoke arms + central elevation pivot shaft (Z=1.12..1.52)
    b.clevis_yoke((0.0, 0.18, 1.18), width=0.52, depth=0.38, pin_r=0.055, mat="mk_steel_frame")
    # Hydraulic elevation tilt actuator connecting pedestal ear to underside of tilted solar panel!
    b.cylinder((0.0, -0.04, 0.96), 0.055, 0.56, "mk_gunmetal", segs=14, bucket="smooth", rot=(math.radians(38.0), 0.0, 0.0))
    b.cylinder((0.0, -0.24, 1.24), 0.030, 0.48, "mk_chrome", segs=12, bucket="smooth", rot=(math.radians(38.0), 0.0, 0.0))

    # 2. Articulated 3.92m x 1.84m photovoltaic collector wing tilted 28 deg toward -Y sun!
    tilt = math.radians(28.0)
    b.push_xform(Matrix.Translation(Vector((0.0, 0.10, 1.66))) @ Matrix.Rotation(tilt, 4, "X"))
    pw, pd = 3.92, 1.84
    # Rear aluminum structural torque tube & 4 transverse mounting rails
    b.cylinder((0.0, 0.0, -0.10), 0.068, pw - 0.30, "mk_gunmetal", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for rx in (-1.52, -0.52, 0.52, 1.52):
        b.box((rx, 0.0, -0.055), (0.075, pd - 0.12, 0.055), "mk_steel_frame", bucket="mech")
    # Extruded brushed-titanium hail-guard perimeter frame with chamfered corner bumper shoes!
    for sy in (-pd * 0.5 + 0.045, pd * 0.5 - 0.045):
        b.box((0.0, sy, 0.0), (pw, 0.09, 0.085), "mk_armor_hull", bucket="mech")
    for sx in (-pw * 0.5 + 0.045, pw * 0.5 - 0.045):
        b.box((sx, 0.0, 0.0), (0.09, pd - 0.16, 0.085), "mk_armor_hull", bucket="mech")
    for sx in (-pw * 0.5 + 0.04, pw * 0.5 - 0.04):
        for sy in (-pd * 0.5 + 0.04, pd * 0.5 - 0.04):
            b.chamfer_box((sx, sy, 0.008), (0.16, 0.16, 0.10), cut=0.03, mat="mk_accent_paint", bucket="plate")
    # Backing substrate plate
    b.box((0.0, 0.0, -0.018), (pw - 0.16, pd - 0.16, 0.028), "mk_steel_dark", bucket="plate")

    # 18 individual chamfered monocrystalline photovoltaic cell panels (6 cols x 3 rows) + crisp silver busbars!
    nx, ny = 6, 3
    cell_w = (pw - 0.24) / nx
    cell_d = (pd - 0.24) / ny
    for iy in range(ny):
        cy = -(pd - 0.24) * 0.5 + (iy + 0.5) * cell_d
        for ix in range(nx):
            cx = -(pw - 0.24) * 0.5 + (ix + 0.5) * cell_w
            b.chamfer_box((cx, cy, 0.016), (cell_w - 0.026, cell_d - 0.026, 0.024), cut=0.020, mat="mkf_solar_cell", bucket="fine")
            # Fine silver conductor busbars & sub-cell collector grid running across each PV module
            for by_off in (-cell_d * 0.24, 0.0, cell_d * 0.24):
                b.box((cx, cy + by_off, 0.029), (cell_w - 0.04, 0.008, 0.004), "mk_chrome", bucket="raw")
            for bx_off in (-cell_w * 0.28, 0.0, cell_w * 0.28):
                b.box((cx + bx_off, cy, 0.029), (0.007, cell_d - 0.04, 0.004), "mk_chrome", bucket="raw")
    # Rear DC inverter junction box + charge status LED
    b.chamfer_box((0.65, 0.24, -0.14), (0.38, 0.28, 0.14), cut=0.02, mat="mk_gunmetal", bucket="mech")
    b.box((0.65, 0.09, -0.14), (0.14, 0.02, 0.03), "mkf_emissive_green", bucket="raw")
    b.pop_xform()

    # Braided Bezier DC power conduit leads + Wave 6G Tier-3 hydraulic tilt actuator, anchor flange & inverter junction!
    pal = _T3_FRONTIER_PALETTE
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.18, 0.18), outer_r=0.34, inner_r=0.20, height=0.072, bolt_count=8, gusset_count=4,
        mat="gunmetal", bolt_mat="brass", palette=pal,
    )
    t3.add_telescoping_hydraulic_piston(
        b, p0=(0.0, 0.10, 0.72), p1=(0.0, -0.34, 1.38), barrel_r=0.052, extend_frac=0.45, stages=2,
        barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, center=(0.62, 0.34, 1.56), width=0.28, height=0.20, depth=0.085, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="gunmetal", gland_mat="brass", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, p0=(0.65, 0.34, 1.52), p1=(0.62, 0.44, 1.05), p2=(0.34, 0.42, 0.62), p3=(0.18, 0.28, 0.44),
        radius=0.018, strands=2, segs=16, ring_segs=8, n_clamps=2,
        hose_mat="rubber", clamp_mat="chrome", accent_mat="brass", palette=pal,
    )
    t3.add_recessed_hex_bolt_plate(
        b, center=(-0.22, 0.18, 0.58), width=0.22, height=0.26, thick=0.014, cols=2, rows=2,
        rot=(0.0, -math.pi * 0.5, 0.0), plate_mat="gunmetal", bolt_mat="brass", palette=pal,
    )


def build_mkf_biodome_hex_rib_4m(b: FrontierMicroBuilder) -> None:
    """Curved geodesic hexagonal titanium-and-glass bio-dome arch rib segment w/ misting nozzles & grow-light strip."""
    # Curved dome section sweeping 54 deg vertically (R=4.2m centered behind at Y=-3.3, Z=0.0)
    R = 4.20
    yc, zc = -3.45, -0.15

    def _dome_pt(x: float, elev_deg: float, r_off: float = 0.0) -> Vector:
        a = math.radians(elev_deg)
        rr = R + r_off
        return Vector((x, yc + math.cos(a) * rr, zc + math.sin(a) * rr))

    # Heavy curved bolted foundation curb shoe at base (elev=4 deg, Z~0.14)
    b.chamfer_box((0.0, _dome_pt(0.0, 4.0).y, 0.14), (4.00, 0.56, 0.28), cut=0.04, mat="mk_concrete", bucket="heavy")
    b.box((0.0, _dome_pt(0.0, 4.0).y, 0.30), (4.00, 0.38, 0.06), "mk_gunmetal", bucket="mech")

    # 3 main curved geodesic titanium arch ribs (X=-1.92, 0.0, +1.92) rising smoothly from 5 deg -> 58 deg!
    elevs = [5.0 + i * 5.3 for i in range(11)]
    for rx in (-1.92, 0.0, 1.92):
        for i in range(len(elevs) - 1):
            p0 = _dome_pt(rx, elevs[i], 0.0)
            p1 = _dome_pt(rx, elevs[i + 1], 0.0)
            b.ibeam(tuple(p0), tuple(p1), depth=0.18, flange_w=0.14, web_t=0.032, flange_t=0.032, mat="mkf_ceramic_white", bucket="mech")
        # Anchor base gusset foot
        p_base = _dome_pt(rx, 5.0, 0.0)
        b.chamfer_box((rx, p_base.y, 0.36), (0.30, 0.40, 0.22), cut=0.025, mat="mk_armor_hull", bucket="plate")
        b.bolt_circle((rx, p_base.y, 0.48), 0.11, 4, bolt_r=0.013, mat="mk_chrome")

    # Geodesic hexagonal lattice mullions + cast circular star-node hubs + curved triangular/hex glass panes!
    hex_rows = [(8.0, 24.0), (24.0, 40.0), (40.0, 56.0)]
    for row_i, (e0, e1) in enumerate(hex_rows):
        em = (e0 + e1) * 0.5
        for side_x in (-0.96, +0.96):
            # 6 vertices of each geodesic hexagon projected onto dome sphere surface
            pts_hex = [
                _dome_pt(side_x - 0.92, em, 0.02),
                _dome_pt(side_x - 0.48, e0, 0.02),
                _dome_pt(side_x + 0.48, e0, 0.02),
                _dome_pt(side_x + 0.92, em, 0.02),
                _dome_pt(side_x + 0.48, e1, 0.02),
                _dome_pt(side_x - 0.48, e1, 0.02),
            ]
            # Perimeter titanium hex mullions
            for vi in range(6):
                pa, pb = pts_hex[vi], pts_hex[(vi + 1) % 6]
                b.beam(tuple(pa), tuple(pb), 0.068, 0.088, "mk_armor_hull", bucket="mech")
                # Cast geodesic bolted node hub at every vertex
                hub_n = Vector((0.0, pa.y - yc, pa.z - zc)).normalized()
                q_hub = hub_n.to_track_quat("Z", "X").to_euler()
                b.cylinder(tuple(pa), 0.082, 0.095, "mk_gunmetal", segs=12, bucket="mech", rot=tuple(q_hub))
                b.hex_bolt(tuple(pa + hub_n * 0.052), rot=tuple(q_hub), radius=0.020, height=0.016, mat="mk_chrome")

            # Open geodesic tension diagrid spokes inside each hex cell (100% OPAQUE Nanite — ZERO translucent glass!)
            c_pt = _dome_pt(side_x, em, 0.030)
            hub_cn = Vector((0.0, c_pt.y - yc, c_pt.z - zc)).normalized()
            q_chub = hub_cn.to_track_quat("Z", "X").to_euler()
            b.cylinder(tuple(c_pt), 0.048, 0.042, "mkf_brass_copper", segs=12, bucket="fine", rot=tuple(q_chub))
            for vi in range(6):
                b.tube(tuple(pts_hex[vi]), tuple(c_pt), 0.010, "mk_chrome", segs=8, bucket="smooth")

    # Continuous full-spectrum botanical grow-light strip + stainless misting pipe w/ 6 brass atomizing nozzles on inner soffit!
    pal = _T3_FRONTIER_PALETTE
    for rx in (-1.92, 0.0, 1.92):
        p_base = _dome_pt(rx, 5.0, 0.0)
        t3.add_machined_anchor_flange(
            b, center=(rx, p_base.y, 0.28), outer_r=0.18, inner_r=0.09, height=0.068, bolt_count=6, gusset_count=4,
            mat="gunmetal", bolt_mat="brass", palette=pal,
        )
    t3.add_rotary_handwheel_valve(
        b, center=(-1.88, _dome_pt(0.0, 24.0, -0.18).y, _dome_pt(0.0, 24.0, -0.18).z),
        radius=0.085, spokes=5, stem_h=0.085, rot=(0.0, -math.pi * 0.5, 0.0),
        wheel_mat="accent_red", nut_mat="brass", palette=pal,
    )
    t3.add_rivet_seam_strip(
        b, (-1.86, _dome_pt(0.0, 4.0).y - 0.19, 0.30), (1.86, _dome_pt(0.0, 4.0).y - 0.19, 0.30),
        width=0.040, thick=0.008, pitch=0.20, up=(0.0, -1.0, 0.0), strip_mat="gunmetal", rivet_mat="brass", palette=pal,
    )
    for i in range(len(elevs) - 1):
        p0 = _dome_pt(0.0, elevs[i], -0.14)
        p1 = _dome_pt(0.0, elevs[i + 1], -0.14)
        b.beam(tuple(p0), tuple(p1), 0.095, 0.048, "mk_gunmetal", bucket="mech")
        g0 = _dome_pt(0.0, elevs[i], -0.175)
        g1 = _dome_pt(0.0, elevs[i + 1], -0.175)
        b.beam(tuple(g0), tuple(g1), 0.055, 0.022, "mkf_emissive_green" if i % 2 == 0 else "mk_emissive_warm", bucket="raw")
    # Horizontal stainless misting manifold + 6 brass atomizing misting nozzles along mid-arch & upper-arch!
    for me in (24.0, 48.0):
        mp0 = _dome_pt(-1.88, me, -0.18)
        mp1 = _dome_pt(+1.88, me, -0.18)
        b.tube(tuple(mp0), tuple(mp1), 0.018, "mk_chrome", segs=10, bucket="smooth")
        for nx_pos in (-1.35, 0.0, 1.35):
            np_pt = _dome_pt(nx_pos, me, -0.18)
            inward = Vector((0.0, yc - np_pt.y, zc - np_pt.z)).normalized()
            q_noz = inward.to_track_quat("Z", "X").to_euler()
            b.cylinder(tuple(np_pt + inward * 0.04), 0.024, 0.075, "mkf_brass_copper", segs=10, bucket="fine", rot=tuple(q_noz), r_top=0.014)
            b.cylinder(tuple(np_pt + inward * 0.085), 0.010, 0.025, "mk_chrome", segs=8, bucket="fine", rot=tuple(q_noz))


# ===========================================================================
# CATEGORY 2: SLEEK CORE-CIVIC & URBAN STREETSCAPE MICRO-PARTS (11 - 20)
# ===========================================================================

def build_mkf_ceramic_aero_fin_4m(b: FrontierMicroBuilder) -> None:
    """Swept sculpted white-ceramic & brushed-titanium corporate skyscraper facade fin w/ recessed cyan edge channel."""
    # 1. Rear brushed-titanium structural spine channel + heavy top/bottom facade anchor brackets (Z=0..4.0m)
    b.box((0.0, 0.56, 2.00), (0.30, 0.24, 3.96), "mk_gunmetal", bucket="plate")
    b.ibeam((0.0, 0.42, 0.06), (0.0, 0.42, 3.94), depth=0.22, flange_w=0.26, web_t=0.04, flange_t=0.04, mat="mk_armor_hull", bucket="mech")
    for bz in (0.14, 1.98, 3.86):
        b.chamfer_box((0.0, 0.62, bz), (0.46, 0.24, 0.24), cut=0.03, mat="mk_gunmetal", bucket="heavy")
        for sx in (-0.16, 0.16):
            b.hex_bolt((sx, 0.745, bz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.018, mat="mk_chrome")

    # 2. Swept sculpted compound-curved white ceramic aerodynamic airfoil fin lofted cleanly along Z=0.08..3.92!
    n_z = 16
    rings_fin: list[list[Vector]] = []
    for iz in range(n_z + 1):
        tz = iz / n_z
        z = 0.08 + tz * 3.84
        # Dramatic swept forward belly curve (tapers sleekly at top & bottom like a luxury tower blade!)
        sweep_y = -0.34 - 0.56 * math.sin(tz * math.pi) ** 0.78 - 0.14 * tz
        half_w = 0.11 + 0.15 * (math.sin(tz * math.pi) ** 0.65)
        y_rear = 0.44
        # 10-point sleek teardropped airfoil section from leading nose (sweep_y) back to titanium spine (y_rear)
        ring = [
            Vector((0.0, sweep_y, z)),
            Vector((+half_w * 0.58, sweep_y + 0.14, z)),
            Vector((+half_w, sweep_y + 0.42, z)),
            Vector((+half_w * 0.92, y_rear - 0.12, z)),
            Vector((+half_w * 0.54, y_rear, z)),
            Vector((-half_w * 0.54, y_rear, z)),
            Vector((-half_w * 0.92, y_rear - 0.12, z)),
            Vector((-half_w, sweep_y + 0.42, z)),
            Vector((-half_w * 0.58, sweep_y + 0.14, z)),
        ]
        rings_fin.append(ring)
    b.loft_rings(rings_fin, mat="mkf_ceramic_white", bucket="subd1", cap_start=True, cap_end=True)

    # 3. Recessed dark anodized leading-edge light groove + luminous cyan architectural edge tube!
    groove_pts = []
    light_pts = []
    for iz in range(n_z + 1):
        tz = iz / n_z
        z = 0.14 + tz * 3.72
        sy = -0.34 - 0.56 * math.sin(tz * math.pi) ** 0.78 - 0.14 * tz
        groove_pts.append(Vector((0.0, sy + 0.02, z)))
        light_pts.append(Vector((0.0, sy - 0.015, z)))
    b.sweep_polyline(groove_pts, radius=0.036, ring_segs=10, mat="mk_steel_dark", bucket="smooth")
    b.sweep_polyline(light_pts, radius=0.018, ring_segs=10, mat="mk_emissive_cyan", bucket="raw")

    # 4. Sculpted brushed-titanium architectural rib collar bands & side vent reveal slots!
    for tz in (0.20, 0.50, 0.80):
        z = 0.08 + tz * 3.84
        sy = -0.34 - 0.56 * math.sin(tz * math.pi) ** 0.78 - 0.14 * tz
        hw = 0.11 + 0.15 * (math.sin(tz * math.pi) ** 0.65)
        b.chamfer_box((0.0, (sy + 0.44) * 0.5 + 0.04, z), (hw * 2.18, (0.44 - sy) * 0.88, 0.068), cut=0.024, mat="mk_armor_hull", bucket="mech")
        for sx in (-1.0, 1.0):
            b.hex_bolt((sx * (hw * 1.08), 0.18, z), rot=(0.0, sx * math.pi * 0.5, 0.0), radius=0.015, mat="mk_chrome")
    # Wave 6G Tier-3 facade anchor plates, spine rivet seams, cooling louvers & root structural gussets
    pal = _T3_FRONTIER_PALETTE
    for bz in (0.14, 1.98, 3.86):
        t3.add_recessed_hex_bolt_plate(
            b, center=(0.0, 0.74, bz), width=0.38, height=0.20, thick=0.014, cols=2, rows=2,
            rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome", palette=pal,
        )
    for sx in (-0.155, 0.155):
        t3.add_rivet_seam_strip(
            b, (sx, 0.56, 0.36), (sx, 0.56, 3.64), width=0.038, thick=0.008,
            pitch=0.20, up=(1.0 if sx > 0 else -1.0, 0.0, 0.0), strip_mat="frame", palette=pal,
        )
        t3.add_angled_louver_vent_grille(
            b, center=(sx * 1.25, 0.18, 2.00), width=0.34, height=0.44, depth=0.036, blade_count=6, angle_deg=26.0,
            rot=(0.0, 0.0, math.pi * 0.5 * (1.0 if sx > 0 else -1.0)), palette=pal,
        )
    t3.add_gusset_bracket_rib(
        b, center=(0.0, 0.44, 0.16), length=0.24, height=0.28, thick=0.020, flange_w=0.056,
        lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5), mat="frame", flange_mat="gunmetal", palette=pal,
    )


def build_mkf_curved_glass_bay_4m(b: FrontierMicroBuilder) -> None:
    """Sweeping curved panoramic civic storefront / atrium glazing unit w/ chamfered mullions, bench sill & transom vent."""
    # Gentle panoramic bow arc: 4.0m chord (-2.0..+2.0), bowing 0.58m forward toward -Y!
    # Radius R = 3.74m, center at Y = +3.16m -> arc spans +-32.3 deg around -Y!
    R = 3.74
    yc = 3.16
    half_ang = math.radians(32.3)

    def _arc_pt(t: float, r_off: float = 0.0, z: float = 0.0) -> Vector:
        # t in [-1, +1] -> x from -2.0 to +2.0
        a = t * half_ang
        rr = R + r_off
        return Vector((math.sin(a) * rr, yc - math.cos(a) * rr, z))

    # 1. Curved ceramic-and-sandstone base plinth & cornice header swept along the bow arc!
    n_arc = 20
    # Lower curved ceramic knee wall (Z=0.0..0.54)
    plinth_rings = []
    cornice_rings = []
    bench_rings = []
    for i in range(n_arc + 1):
        t = -1.0 + 2.0 * (i / n_arc)
        p_in = _arc_pt(t, -0.26, 0.0)
        p_out = _arc_pt(t, +0.16, 0.0)
        p_mid = _arc_pt(t, +0.20, 0.0)
        plinth_rings.append([
            Vector((p_in.x, p_in.y, 0.0)),
            Vector((p_out.x, p_out.y, 0.0)),
            Vector((p_mid.x, p_mid.y, 0.08)),
            Vector((p_mid.x, p_mid.y, 0.48)),
            Vector((p_out.x, p_out.y, 0.54)),
            Vector((p_in.x, p_in.y, 0.54)),
        ])
        # Upper curved sleek architectural cornice header (Z=2.84..3.38)
        c_in = _arc_pt(t, -0.24, 0.0)
        c_out = _arc_pt(t, +0.28, 0.0)
        cornice_rings.append([
            Vector((c_in.x, c_in.y, 2.84)),
            Vector((c_out.x, c_out.y, 2.84)),
            Vector((c_out.x, c_out.y, 3.38)),
            Vector((c_in.x, c_in.y, 3.38)),
        ])
        # Curved hardwood interior/exterior window bench sill (Z=0.54..0.60)
        b_in = _arc_pt(t, -0.44, 0.0)
        b_out = _arc_pt(t, +0.24, 0.0)
        bench_rings.append([
            Vector((b_in.x, b_in.y, 0.54)),
            Vector((b_out.x, b_out.y, 0.54)),
            Vector((b_out.x, b_out.y, 0.605)),
            Vector((b_in.x, b_in.y, 0.605)),
        ])
    b.loft_rings(plinth_rings, mat="mkf_ceramic_white", bucket="smooth", cap_start=True, cap_end=True)
    b.loft_rings(cornice_rings, mat="mkf_ceramic_white", bucket="smooth", cap_start=True, cap_end=True)
    b.loft_rings(bench_rings, mat="mkf_weathered_wood", bucket="smooth", cap_start=True, cap_end=True)

    # Recessed warm toe-kick cove & soffit downlight strips following the curve!
    toe_pts = [_arc_pt(-0.96 + 1.92 * i / 16.0, +0.18, 0.05) for i in range(17)]
    soffit_pts = [_arc_pt(-0.96 + 1.92 * i / 16.0, +0.16, 2.82) for i in range(17)]
    b.sweep_polyline(toe_pts, radius=0.014, ring_segs=8, mat="mk_emissive_warm", bucket="raw")
    b.sweep_polyline(soffit_pts, radius=0.016, ring_segs=8, mat="mk_emissive_warm", bucket="raw")

    # 2. Curved panoramic open-arcade transom & security-bar curtain bay (100% OPAQUE Nanite — ZERO translucent glass!)
    # Slim horizontal brushed-brass & gunmetal safety rails across the panoramic arcade opening
    for rz_bar in (0.96, 1.38, 1.84, 2.58):
        rail_pts = [_arc_pt(-0.98 + 1.96 * i / 18.0, 0.0, rz_bar) for i in range(19)]
        b.sweep_polyline(rail_pts, radius=0.015 if rz_bar != 1.84 else 0.022, ring_segs=8, mat="mkf_brass_copper" if rz_bar in (0.96, 2.58) else "mk_chrome", bucket="smooth")

    # 5 radial chamfered vertical aluminum/titanium structural mullions + precision spider clamp brackets!
    pal = _T3_FRONTIER_PALETTE
    for mi in range(5):
        t = -1.0 + 0.5 * mi
        a = t * half_ang
        pm = _arc_pt(t, 0.0, 1.72)
        b.chamfer_box(tuple(pm), (0.095, 0.19, 2.28), cut=0.018, mat="mk_gunmetal", bucket="mech", rot=(0.0, 0.0, -a))
        # Brushed titanium exterior fin cap on every mullion
        pf = _arc_pt(t, +0.11, 1.72)
        b.box(tuple(pf), (0.042, 0.09, 2.26), "mk_armor_hull", bucket="mech", rot=(0.0, 0.0, -a))
        # Machined chrome spider clamp bolts along mullion
        for cz in (0.86, 1.72, 2.58):
            pc = _arc_pt(t, +0.06, cz)
            b.cylinder(tuple(pc), 0.024, 0.055, "mk_chrome", segs=10, bucket="fine", rot=(math.pi * 0.5, 0.0, -a))
        # Base & head structural gusset brackets anchoring mullions into knee wall and cornice
        pb_l = _arc_pt(t, -0.08, 0.62)
        t3.add_recessed_hex_bolt_plate(
            b, center=tuple(_arc_pt(t, +0.16, 0.28)), width=0.22, height=0.26, thick=0.014, cols=2, rows=2,
            rot=(math.pi * 0.5, 0.0, -a), plate_mat="gunmetal", bolt_mat="brass", palette=pal,
        )
        if mi in (0, 2, 4):
            t3.add_gusset_bracket_rib(
                b, center=tuple(pb_l), length=0.18, height=0.22, thick=0.016, flange_w=0.044,
                lightening_holes=1, rot=(0.0, 0.0, -a - math.pi * 0.5), mat="frame", flange_mat="gunmetal", palette=pal,
            )
    # Horizontal curved transom bar at Z=2.34 dividing main showcase bays from upper transom louvers
    transom_pts = [_arc_pt(-1.0 + 2.0 * i / 18.0, +0.04, 2.34) for i in range(19)]
    b.sweep_polyline(transom_pts, radius=0.042, ring_segs=8, mat="mk_gunmetal", bucket="mech")

    # 3. Recessed curved Tier-3 HVAC transom vent louver grilles along upper header fascia (Z=2.98..3.26)
    for vi in range(4):
        t_mid = -0.75 + vi * 0.50
        a = t_mid * half_ang
        pv = _arc_pt(t_mid, +0.25, 3.12)
        t3.add_angled_louver_vent_grille(
            b, center=tuple(pv), width=0.76, height=0.24, depth=0.042, blade_count=5, angle_deg=25.0,
            rot=(0.0, 0.0, -a), frame_mat="gunmetal", blade_mat="frame", palette=pal,
        )
    # Rivet seam trim along the lower knee wall fascia
    p_rl = _arc_pt(-0.88, +0.19, 0.46)
    p_rr = _arc_pt(+0.88, +0.19, 0.46)
    t3.add_rivet_seam_strip(
        b, tuple(p_rl), tuple(p_rr), width=0.036, thick=0.008, pitch=0.22,
        up=(0.0, -1.0, 0.0), strip_mat="brass", rivet_mat="chrome", palette=pal,
    )


def build_mkf_neon_blade_sign_unit(b: FrontierMicroBuilder) -> None:
    """Double-sided architectural cantilevered street blade sign with raised copper lettering w/ neon tubes."""
    # Wall mount plate at Y=+0.95 (projects out toward -Y to Y=-0.92, height Z=0.0..2.45m!)
    wy = 0.92
    b.chamfer_box((0.0, wy, 1.25), (0.34, 0.12, 2.15), cut=0.03, mat="mk_gunmetal", bucket="heavy")
    b.bolt_row((-0.11, wy - 0.065, 0.35), (-0.11, wy - 0.065, 2.15), 5, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.016, mat="mk_chrome")
    b.bolt_row((+0.11, wy - 0.065, 0.35), (+0.11, wy - 0.065, 2.15), 5, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.016, mat="mk_chrome")

    # Twin heavy cantilevered steel bracket arms + diagonal top tension stay struts
    for bz in (0.48, 1.98):
        b.ibeam((0.0, wy - 0.02, bz), (0.0, -0.78, bz), depth=0.085, flange_w=0.095, web_t=0.022, flange_t=0.022, mat="mk_steel_frame", bucket="mech")
        b.clevis_yoke((0.0, wy - 0.10, bz), rot=(-math.pi * 0.5, 0.0, 0.0), width=0.14, depth=0.14, pin_r=0.022, mat="mk_gunmetal")
    b.tube((0.0, wy - 0.04, 2.28), (0.0, -0.64, 2.02), 0.022, "mk_chrome", segs=10, bucket="smooth")
    b.tube((0.0, wy - 0.04, 0.24), (0.0, -0.54, 0.46), 0.022, "mk_chrome", segs=10, bucket="smooth")

    # Main sleek double-sided dark-anodized cantilevered blade housing (centered at Y=-0.16, Z=1.22)
    cy = -0.16
    b.chamfer_box((0.0, cy, 1.22), (0.20, 1.48, 1.62), cut=0.08, mat="mk_steel_dark", bucket="plate", axis="X")
    # Outer metallic perimeter trim bezel & upper rain-drip hood
    b.chamfer_box((0.0, cy, 2.06), (0.30, 1.58, 0.09), cut=0.025, mat="mk_armor_hull", bucket="mech")
    b.chamfer_box((0.0, cy, 0.38), (0.28, 1.54, 0.09), cut=0.025, mat="mk_armor_hull", bucket="mech")

    # Enamel and wrought copper letters on the existing cantilevered housing.
    if (__package__ or "").startswith("Tools."):
        from Tools.site_letters.panels import applied_letters
    else:
        from pathlib import Path as _Path
        import sys as _sys
        _tools = str(_Path(__file__).resolve().parents[2])
        if _tools not in _sys.path:
            _sys.path.insert(0, _tools)
        from site_letters.panels import applied_letters
    applied_letters(b, "mkf_neon_blade_sign_unit")
    pal = _T3_FRONTIER_PALETTE
    for sx in (-0.106, +0.106):
        sgn = -1.0 if sx < 0 else 1.0
        # Opaque riveted metallic horizontal divider bar & bezel trim framing the crisp signage panels
        t3.add_rivet_seam_strip(
            b, (sx + sgn * 0.004, cy - 0.64, 1.10), (sx + sgn * 0.004, cy + 0.64, 1.10),
            width=0.040, thick=0.008, pitch=0.16, up=(sgn, 0.0, 0.0), strip_mat="brass", rivet_mat="chrome", palette=pal,
        )

    # Iconic glowing curved neon edge light-tubes (cyan upper/outer U-loop + vibrant magenta side/lower accents!)
    outer_y = cy - 0.78
    for sx in (-0.115, +0.115):
        neon_c = [
            Vector((sx, cy + 0.68, 1.96)),
            Vector((sx, outer_y + 0.06, 1.96)),
            Vector((sx, outer_y, 1.88)),
            Vector((sx, outer_y, 1.16)),
        ]
        b.sweep_polyline(neon_c, radius=0.017, ring_segs=10, mat="mk_emissive_cyan", bucket="raw")
        neon_m = [
            Vector((sx, outer_y, 1.08)),
            Vector((sx, outer_y, 0.54)),
            Vector((sx, outer_y + 0.06, 0.46)),
            Vector((sx, cy + 0.68, 0.46)),
        ]
        b.sweep_polyline(neon_m, radius=0.017, ring_segs=10, mat="mkf_emissive_magenta", bucket="raw")
        # Chrome neon stand-off isolator clips
        for nz in (0.68, 1.24, 1.78):
            b.cylinder((sx * 0.85, outer_y, nz), 0.014, 0.045, "mk_chrome", segs=8, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # Front nose beacon strip & Tier-3 braided power loom, wall anchor plates, gussets & ballast junction box!
    b.box((0.0, outer_y - 0.015, 1.22), (0.045, 0.025, 1.38), "mk_emissive_cyan", bucket="raw")
    t3.add_braided_hose_loom(
        b, p0=(0.08, wy - 0.02, 1.62), p1=(0.18, wy - 0.28, 1.54),
        p2=(0.18, cy + 0.58, 1.44), p3=(0.08, cy + 0.66, 1.56),
        radius=0.016, strands=2, segs=16, ring_segs=8, n_clamps=2,
        hose_mat="rubber", clamp_mat="brass", accent_mat="brass", palette=pal,
    )
    for bz in (0.48, 1.98):
        t3.add_recessed_hex_bolt_plate(
            b, center=(0.0, wy - 0.058, bz), width=0.28, height=0.22, thick=0.014, cols=2, rows=2,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome", palette=pal,
        )
    t3.add_cable_gland_junction_box(
        b, center=(0.0, wy - 0.065, 1.24), width=0.22, height=0.26, depth=0.075, glands_bottom=2, glands_side=1,
        palette=pal,
    )
    t3.add_gusset_bracket_rib(
        b, center=(0.0, wy - 0.06, 1.94), length=0.24, height=0.24, thick=0.018, flange_w=0.048,
        lightening_holes=1, rot=(math.pi, 0.0, -math.pi * 0.5), mat="frame", flange_mat="gunmetal", palette=pal,
    )


def build_mkf_street_kiosk_counter_4m(b: FrontierMicroBuilder) -> None:
    """Tier-3 AAA urban/bazaar street vendor & data-broker kiosk counter w/ tensioned canopy, recessed MFD menus, drawer bay & tufted swivel stools."""
    W = 3.92
    pal = _T3_FRONTIER_PALETTE

    # 1. Heavy chamfered architectural kiosk base counter (Z=0.0..1.05) with recessed cyan toe-kick & louvered service apron!
    b.chamfer_box((0.0, 0.05, 0.06), (W - 0.14, 0.88, 0.12), cut=0.05, mat="mk_steel_dark", bucket="heavy")
    b.box((0.0, -0.39, 0.075), (W - 0.34, 0.025, 0.028), "mk_emissive_cyan", bucket="raw")
    b.chamfer_box((0.0, 0.05, 0.54), (W, 0.96, 0.86), cut=0.06, mat="mkf_ceramic_white", bucket="plate")
    # Front architectural apron bays: flanking HVAC louver intakes + central bolted vendor insignia plate + brass rivet straps
    for px in (-1.22, 0.0, 1.22):
        b.chamfer_box((px, -0.44, 0.54), (1.06, 0.055, 0.66), cut=0.025, mat="mk_accent_paint" if px == 0.0 else "mk_gunmetal", bucket="plate")
        b.bolt_row((px - 0.46, -0.472, 0.82), (px + 0.46, -0.472, 0.82), 5, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.011, mat="mk_chrome")
    for lx in (-1.22, 1.22):
        t3.add_angled_louver_vent_grille(
            b, center=(lx, -0.468, 0.50), width=0.86, height=0.44, depth=0.045,
            blade_count=7, angle_deg=28.0, frame_mat="gunmetal", blade_mat="frame", palette=pal,
        )
    t3.add_recessed_hex_bolt_plate(
        b, center=(0.0, -0.468, 0.54), width=0.72, height=0.42, thick=0.020, cols=3, rows=2,
        rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome", palette=pal,
    )
    t3.add_rivet_seam_strip(b, (-1.88, -0.455, 0.91), (1.88, -0.455, 0.91), width=0.048, thick=0.012, pitch=0.14, up=(0.0, -1.0, 0.0), strip_mat="brass", palette=pal)
    t3.add_rivet_seam_strip(b, (-1.88, -0.455, 0.16), (1.88, -0.455, 0.16), width=0.044, thick=0.010, pitch=0.14, up=(0.0, -1.0, 0.0), strip_mat="gunmetal", palette=pal)

    # Rear-facing under-counter vendor cabinetry (3 recessed drawer bays + power/breaker control boxes on counter ends)
    for dx in (-1.18, 0.0, 1.18):
        for dz in (0.34, 0.68):
            t3.add_recessed_drawer_pull_front(
                b, center=(dx, 0.525, dz), width=0.96, height=0.28, thick=0.028,
                rot=(0.0, 0.0, math.pi), front_mat="ceramic", pull_mat="brass", trim_mat="gunmetal", palette=pal,
            )
    t3.add_cable_gland_junction_box(
        b, center=(-1.96, 0.10, 0.56), width=0.28, height=0.24, depth=0.08, glands_bottom=3, glands_side=0,
        rot=(0.0, 0.0, -math.pi * 0.5), palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, center=(1.96, 0.10, 0.58), width=0.32, height=0.24, depth=0.045, cols=4, rows=2,
        rot=(0.0, 0.0, math.pi * 0.5), palette=pal,
    )

    # Warm cantilevered weathered hardwood serving counter top (Z=1.01, exact Smart-Object IK height!) + brass footrail!
    b.chamfer_box((0.0, -0.04, 1.01), (W + 0.14, 1.22, 0.085), cut=0.025, mat="mkf_weathered_wood", bucket="plate")
    b.chamfer_box((0.0, -0.04, 0.962), (W + 0.10, 1.18, 0.022), cut=0.012, mat="mkf_brass_copper", bucket="mech")
    b.tube((-W * 0.48, -0.54, 0.24), (W * 0.48, -0.54, 0.24), 0.020, "mkf_brass_copper", segs=14, bucket="smooth")
    for fx in (-1.65, -0.55, 0.55, 1.65):
        b.tube((fx, -0.54, 0.24), (fx, -0.42, 0.24), 0.016, "mk_gunmetal", segs=10, bucket="smooth")
        b.cylinder((fx, -0.54, 0.12), 0.014, 0.24, "mk_gunmetal", segs=10, bucket="smooth")
        b.cylinder((fx, -0.54, 0.012), 0.048, 0.024, "mk_steel_dark", segs=14, bucket="fine")

    # 2. Rear structural tubular steel frame + machined anchor flanges + tensioned cantilevered bazaar canopy (Z=0..2.89)!
    for sx in (-1.86, 1.86):
        t3.add_machined_anchor_flange(b, center=(sx, 0.46, 0.0), outer_r=0.11, inner_r=0.052, height=0.068, bolt_count=6, gusset_count=3, palette=pal)
        b.tube((sx, 0.46, 0.06), (sx, 0.46, 2.74), 0.048, "mk_gunmetal", segs=16, bucket="smooth")
        b.beam((sx, 0.46, 2.66), (sx, -1.04, 2.34), 0.055, 0.075, "mk_steel_frame", bucket="mech")
        t3.add_gusset_bracket_rib(
            b, center=(sx, 0.42, 2.32), length=0.34, height=0.32, thick=0.022, flange_w=0.064,
            rot=(0.0, 0.0, -math.pi * 0.5), palette=pal,
        )
    # 4 Precision architectural canopy tension struts with stainless turnbuckles & brass awning grommets
    for ax in (-1.84, -0.62, 0.62, 1.84):
        t3.add_awning_tension_strut_and_grommet(
            b, p_wall=(ax, 0.45, 2.66), p_edge=(ax, -1.02, 2.35), strut_r=0.018, wire_r=0.005, palette=pal,
        )
    # Sloped corrugated-and-canvas bazaar canopy roof + front neon fascia sign!
    b.catenary_cloth(
        width=W + 0.22, depth=1.64, sag_x=0.08, sag_y=0.06, slope_z=-0.34, ripple_amp=0.014,
        thick=0.018, nx=20, ny=12, center=(0.0, -0.28, 2.52), mat="mkf_canvas_tarp", scallop_x=0.035,
    )
    # Illuminated hanging signage fascia bar across canopy front lip (mapped to scifi_signage_atlas!)
    b.chamfer_box((0.0, -1.04, 2.34), (W + 0.14, 0.12, 0.34), cut=0.02, mat="mk_steel_dark", bucket="mech")
    b.atlas_quad((-0.96, -1.104, 2.34), 1.65, 0.28, atlas="signage", region="sector_07_transit", facing="-Y")
    b.atlas_quad((+0.96, -1.104, 2.34), 1.65, 0.28, atlas="signage", region="chevron_band", facing="-Y")
    # 4 hanging warm brass vendor pendant lamps beneath the canopy
    for lx in (-1.35, -0.45, 0.45, 1.35):
        b.tube((lx, -0.58, 2.42), (lx, -0.58, 2.04), 0.008, "mk_steel_dark", segs=8, bucket="smooth")
        b.lathe([(0.02, 0.06), (0.09, 0.02), (0.13, -0.02)], center=(lx, -0.58, 2.02), segs=18, mat="mkf_brass_copper", bucket="smooth", closed=False)
        b.sphere((lx, -0.58, 1.98), 0.036, "mk_emissive_warm", u_segs=12, v_segs=8, bucket="raw")

    # 3. Twin Tier-3 recessed MFD menu / data-broker terminals w/ sun-hoods, soft-keys & encoders!
    for mx, region, yaw in ((-1.18, "cargo_manifest", 0.14), (1.18, "flight_departures", -0.14)):
        b.push_xform(Matrix.Translation(Vector((mx, 0.12, 1.46))) @ Matrix.Rotation(yaw, 4, "Z"))
        b.cylinder((0.0, 0.0, -0.26), 0.035, 0.36, "mk_gunmetal", segs=14, bucket="smooth")
        t3.add_recessed_mfd_bezel_screen(
            b, center=(0.0, 0.0, 0.02), width=0.86, height=0.56, depth=0.085,
            tile=region, hood_depth=0.065, rot=(math.radians(-10.0), 0.0, 0.0),
            bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_cyan", palette=pal,
        )
        b.pop_xform()

    # 4. Stainless noodle/food steam-vent hood, flanged copper exhaust manifold & braided boiler supply!
    b.tapered_prism(
        [(-0.52, -0.24), (0.52, -0.24), (0.52, 0.36), (-0.52, 0.36)],
        [(-0.24, -0.06), (0.24, -0.06), (0.24, 0.24), (-0.24, 0.24)],
        1.92, 2.28, mat="mk_chrome", bucket="mech",
    )
    b.cylinder((0.0, 0.10, 2.58), 0.12, 0.62, "mkf_brass_copper", segs=18, bucket="smooth")
    b.ring((0.0, 0.10, 2.84), 0.15, 0.11, 0.05, "mk_gunmetal", segs=18, bucket="fine")
    # Countertop espresso/tea boiler urn, flanged steam valve, braided steam hose, bowls & bottles
    b.cylinder((-0.26, 0.14, 1.24), 0.14, 0.38, "mk_chrome", segs=20, bucket="smooth")
    b.cylinder((-0.26, 0.14, 1.45), 0.15, 0.05, "mkf_brass_copper", segs=20, bucket="mech")
    t3.add_rotary_handwheel_valve(
        b, center=(-0.42, 0.14, 1.32), radius=0.055, spokes=4, stem_h=0.07,
        rot=(0.0, -math.pi * 0.5, 0.0), wheel_mat="accent_red", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, p0=(-0.26, 0.26, 1.22), p1=(-0.20, 0.38, 1.26), p2=(-0.06, 0.38, 1.18), p3=(0.04, 0.28, 1.06),
        radius=0.011, strands=2, segs=14, ring_segs=8, n_clamps=2, palette=pal,
    )
    b.cylinder((+0.26, 0.08, 1.14), 0.16, 0.16, "mk_steel_dark", segs=18, bucket="smooth")
    b.bar_bottle((0.52, 0.04, 1.055), height=0.25, radius=0.034, mat="mkf_bottle_amber")
    b.bar_bottle((0.64, 0.08, 1.055), height=0.23, radius=0.032, mat="mkf_bottle_green")

    # 5. 3 Tier-3 tufted swivel street-kiosk counter stools out front (Y=-0.86, Z=0.0..0.75)!
    for sx in (-1.18, 0.0, 1.18):
        t3.add_machined_anchor_flange(b, center=(sx, -0.86, 0.0), outer_r=0.20, inner_r=0.08, height=0.055, bolt_count=6, gusset_count=3, palette=pal)
        t3.add_telescoping_hydraulic_piston(
            b, p0=(sx, -0.86, 0.04), p1=(sx, -0.86, 0.66), barrel_r=0.034, extend_frac=0.45, stages=1, palette=pal,
        )
        b.ring((sx, -0.86, 0.24), 0.17, 0.15, 0.022, "mk_chrome", segs=20, bucket="smooth")
        for si in range(3):
            a = si * 2.0 * math.pi / 3.0
            b.tube((sx, -0.86, 0.24), (sx + math.cos(a) * 0.16, -0.86 + math.sin(a) * 0.16, 0.24), 0.010, "mk_chrome", segs=10, bucket="smooth")
        t3.add_tufted_bolster_cushion(
            b, center=(sx, -0.86, 0.70), width=0.38, depth=0.38, thick=0.09, bolster_h=0.016,
            tufts_x=2, tufts_y=2, cushion_mat="fabric", welt_mat="dark", button_mat="brass", palette=pal,
        )


def build_mkf_civic_planter_bench_4m(b: FrontierMicroBuilder) -> None:
    """Sculpted modern curved stone-and-titanium plaza bench w/ architectural coping, bronze details & lush urban shrubs."""
    # Gentle C-curved modern plaza planter-bench sweeping across X=-1.96..+1.96 (preserves exact Smart-Object seating!)
    n_seg = 28

    def _bench_curve(t: float) -> tuple[float, float, float]:
        # t in [-1, 1]
        x = t * 1.96
        y = 0.22 * math.cos(t * math.pi * 0.5)
        dy_dx = -0.22 * (math.pi * 0.5 / 1.96) * math.sin(t * math.pi * 0.5)
        yaw = math.atan2(dy_dx, 1.0)
        return x, y, yaw

    # 1. Sculpted sweeping architectural limestone/ceramic planter basin w/ overhanging mitered coping lip (Z=0.08..0.728)
    basin_rings = []
    coping_rings = []
    soil_rings = []
    for i in range(n_seg + 1):
        t = -1.0 + 2.0 * (i / n_seg)
        x, y0, _ = _bench_curve(t)
        # Flared modern trapezoidal planter body with subtle recessed top drip reveal under coping
        basin_rings.append([
            Vector((x, y0 - 0.14, 0.08)),
            Vector((x, y0 + 0.78, 0.08)),
            Vector((x, y0 + 0.87, 0.67)),
            Vector((x, y0 + 0.72, 0.67)),
            Vector((x, y0 + 0.68, 0.56)),
            Vector((x, y0 - 0.06, 0.56)),
            Vector((x, y0 - 0.10, 0.67)),
            Vector((x, y0 - 0.23, 0.67)),
        ])
        # Overhanging beveled mitered coping stone cap wrapping front & rear rims (Z=0.668..0.728)
        coping_rings.append([
            Vector((x, y0 - 0.255, 0.670)),
            Vector((x, y0 - 0.082, 0.670)),
            Vector((x, y0 - 0.082, 0.718)),
            Vector((x, y0 - 0.095, 0.728)),
            Vector((x, y0 - 0.242, 0.728)),
            Vector((x, y0 - 0.255, 0.716)),
        ])
        # Gently undulating organic mulch/soil bed inside basin
        undul = 0.014 * math.sin(t * math.pi * 2.5) + 0.008 * math.cos(t * math.pi * 4.0)
        soil_rings.append([
            Vector((x, y0 - 0.075, 0.58)),
            Vector((x, y0 + 0.695, 0.58)),
            Vector((x, y0 + 0.62, 0.642 + undul)),
            Vector((x, y0 + 0.30, 0.662 + undul * 1.2)),
            Vector((x, y0 + 0.01, 0.640 + undul)),
        ])
    b.loft_rings(basin_rings, mat="mkf_ceramic_white", bucket="smooth", cap_start=True, cap_end=True)
    b.loft_rings(coping_rings, mat="mkf_ceramic_white", bucket="smooth", cap_start=True, cap_end=True)

    # Rear stone coping stone lip (Z=0.668..0.728) + dark drip-groove reveal strip beneath front coping overhang
    rear_coping_rings = []
    drip_reveal_rings = []
    for i in range(n_seg + 1):
        t = -1.0 + 2.0 * (i / n_seg)
        x, y0, _ = _bench_curve(t)
        rear_coping_rings.append([
            Vector((x, y0 + 0.702, 0.670)),
            Vector((x, y0 + 0.895, 0.670)),
            Vector((x, y0 + 0.895, 0.716)),
            Vector((x, y0 + 0.882, 0.728)),
            Vector((x, y0 + 0.715, 0.728)),
            Vector((x, y0 + 0.702, 0.718)),
        ])
        drip_reveal_rings.append([
            Vector((x, y0 - 0.236, 0.652)),
            Vector((x, y0 - 0.220, 0.652)),
            Vector((x, y0 - 0.220, 0.672)),
            Vector((x, y0 - 0.236, 0.672)),
        ])
    b.loft_rings(rear_coping_rings, mat="mkf_ceramic_white", bucket="smooth", cap_start=True, cap_end=True)
    b.loft_rings(drip_reveal_rings, mat="mk_gunmetal", bucket="fine", cap_start=True, cap_end=True)
    b.loft_rings(soil_rings, mat="mkf_soil_mulch", bucket="smooth", cap_start=True, cap_end=True)

    # End coping bridges flush with vertical X=+/-1.96 planter end walls + brushed-bronze miter end trim!
    for end_t in (-1.0, 1.0):
        ex, ey0, _ = _bench_curve(end_t)
        b.chamfer_box((ex - end_t * 0.055, ey0 + 0.32, 0.699), (0.140, 1.148, 0.058), cut=0.012, mat="mkf_ceramic_white", bucket="smooth")
        b.chamfer_box((ex + end_t * 0.008, ey0 + 0.32, 0.699), (0.020, 1.152, 0.060), cut=0.005, mat="mkf_brass_copper", bucket="fine")

    # 5 crisp recessed architectural expansion-joint reveal bands + bronze rim miter cleats along curved basin!
    for jt in (-0.68, -0.34, 0.0, 0.34, 0.68):
        jx, jy0, jyaw = _bench_curve(jt)
        b.push_xform(Matrix.Translation(Vector((jx, jy0, 0.0))) @ Matrix.Rotation(jyaw, 4, "Z"))
        # Dark titanium vertical expansion reveal seam hugging outer curved faces
        b.box((0.0, -0.188, 0.375), (0.016, 0.095, 0.59), "mk_gunmetal", bucket="fine", rot=(math.radians(-8.5), 0.0, 0.0))
        b.box((0.0, +0.828, 0.375), (0.016, 0.095, 0.59), "mk_gunmetal", bucket="fine", rot=(math.radians(+8.5), 0.0, 0.0))
        # Precision brushed-bronze architectural coping miter trim cleats on front & rear rim
        b.chamfer_box((0.0, -0.170, 0.701), (0.030, 0.178, 0.060), cut=0.004, mat="mkf_brass_copper", bucket="fine")
        b.chamfer_box((0.0, +0.798, 0.701), (0.030, 0.198, 0.060), cut=0.004, mat="mkf_brass_copper", bucket="fine")
        b.pop_xform()

    # Recessed dark titanium shadow-gap plinth + bronze diffuser trim + continuous warm base LED sweep!
    plinth_rings = []
    baffle_pts = []
    led_pts = []
    for i in range(n_seg + 1):
        t = -1.0 + 2.0 * (i / n_seg)
        x, y0, _ = _bench_curve(t)
        plinth_rings.append([
            Vector((x, y0 - 0.08, 0.0)),
            Vector((x, y0 + 0.72, 0.0)),
            Vector((x, y0 + 0.72, 0.09)),
            Vector((x, y0 - 0.08, 0.09)),
        ])
        baffle_pts.append(Vector((x, y0 - 0.132, 0.080)))
        led_pts.append(Vector((x, y0 - 0.118, 0.062)))
    b.loft_rings(plinth_rings, mat="mk_gunmetal", bucket="mech", cap_start=True, cap_end=True)
    b.sweep_polyline(baffle_pts, radius=0.011, ring_segs=8, mat="mkf_brass_copper", bucket="fine")
    b.sweep_polyline(led_pts, radius=0.016, ring_segs=8, mat="mk_emissive_warm", bucket="raw")

    # 2. Cantilevered modern plaza bench wrapping front (-Y): micro-beveled titanium brackets + 6 bullnose hardwood slats!
    rib_ts = (-0.82, -0.41, 0.0, 0.41, 0.82)
    for rx_t in rib_ts:
        x, y0, yaw = _bench_curve(rx_t)
        b.push_xform(Matrix.Translation(Vector((x, y0 - 0.16, 0.0))) @ Matrix.Rotation(yaw, 4, "Z"))
        # Sculpted tapered titanium cantilever bracket
        pts_rib = [(0.02, 0.11), (-0.16, 0.18), (-0.56, 0.35), (-0.56, 0.435), (0.04, 0.44), (0.04, 0.11)]
        b.extrude_poly(pts_rib, 0.056, axis="X", center=(0.0, 0.0, 0.0), mat="mk_armor_hull", bucket="mech")
        # Recessed dark stiffening gusset web & structural wall-anchor backing flange
        pts_web = [(-0.02, 0.16), (-0.48, 0.36), (-0.48, 0.415), (-0.01, 0.415)]
        b.extrude_poly(pts_web, 0.064, axis="X", center=(0.0, 0.0, 0.0), mat="mk_gunmetal", bucket="fine")
        b.chamfer_box((0.0, -0.005, 0.275), (0.115, 0.032, 0.31), cut=0.010, mat="mk_gunmetal", bucket="mech")
        # Wall-mount anchor bolts into curved stone face
        for bz in (0.165, 0.385):
            for bsx in (-0.036, +0.036):
                b.hex_bolt((bsx, -0.022, bz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.010, height=0.008, mat="mk_chrome", washer=True)
        # Under-slat support saddle pad
        b.chamfer_box((0.0, -0.275, 0.436), (0.074, 0.54, 0.018), cut=0.004, mat="mk_gunmetal", bucket="fine")
        b.pop_xform()

    # 6 contoured chamfered bullnose hardwood slats (EXACT z_ergo seat height preserved for Smart-Object sit slots!)
    slat_hw = 0.034
    slat_ch = 0.008
    for slat_i in range(6):
        dy = -0.22 - slat_i * 0.084
        z_ergo = 0.45 + 0.015 * math.sin(slat_i / 5.0 * math.pi)
        slat_rings = []
        for i in range(n_seg + 1):
            t = -1.0 + 2.0 * (i / n_seg)
            x, y0, _ = _bench_curve(t)
            cy_s = y0 + dy
            z_b, z_t = z_ergo - 0.018, z_ergo + 0.022
            # 8-vertex chamfered bullnose profile (CCW in YZ for outward normals)
            slat_rings.append([
                Vector((x, cy_s - slat_hw + slat_ch, z_b)),
                Vector((x, cy_s + slat_hw - slat_ch, z_b)),
                Vector((x, cy_s + slat_hw, z_b + slat_ch)),
                Vector((x, cy_s + slat_hw, z_t - slat_ch)),
                Vector((x, cy_s + slat_hw - slat_ch, z_t)),
                Vector((x, cy_s - slat_hw + slat_ch, z_t)),
                Vector((x, cy_s - slat_hw, z_t - slat_ch)),
                Vector((x, cy_s - slat_hw, z_b + slat_ch)),
            ])
        b.loft_rings(slat_rings, mat="mkf_weathered_wood", bucket="smooth", cap_start=True, cap_end=True)

        # Recessed brushed-bronze end-cap ferrules flush with vertical X=+/-1.96 slat ends
        for end_t in (-1.0, 1.0):
            ex, ey0, _ = _bench_curve(end_t)
            b.chamfer_box((ex + end_t * 0.004, ey0 + dy, z_ergo + 0.002), (0.024, slat_hw * 2.06, 0.043), cut=0.006, mat="mkf_brass_copper", bucket="fine", axis="X")

        # Countersunk chrome slat-to-rib fasteners at every bracket intersection
        for rx_t in rib_ts:
            fx, fy0, _ = _bench_curve(rx_t)
            b.hex_bolt((fx, fy0 + dy, z_ergo + 0.023), radius=0.0085, height=0.004, mat="mk_chrome", washer=False)

    # 3. Sculptural pebbled mulch mounds & 3 recessed bronze botanical uplight fixtures
    rng = random.Random(202615)
    mound_specs = [
        (-1.32, 0.34, 0.34, 0.24, 0.065),
        (-0.68, 0.28, 0.28, 0.22, 0.055),
        (-0.02, 0.38, 0.38, 0.26, 0.072),
        (+0.66, 0.30, 0.28, 0.22, 0.055),
        (+1.30, 0.34, 0.34, 0.24, 0.065),
    ]
    for mx, my_off, rx_m, ry_m, rz_m in mound_specs:
        _, y_c, _ = _bench_curve(mx / 1.96)
        b.sphere((mx, y_c + my_off, 0.635), (rx_m, ry_m, rz_m), "mkf_soil_mulch", u_segs=14, v_segs=8, bucket="smooth")

    # Smooth decorative river pebbles nestled across soil bed
    pebble_mats = ("mk_concrete", "mk_gunmetal", "mkf_sandstone")
    for pi in range(24):
        px = rng.uniform(-1.74, 1.74)
        _, y_c, _ = _bench_curve(px / 1.96)
        py = y_c + rng.uniform(0.06, 0.56)
        prx = rng.uniform(0.024, 0.046)
        pry = prx * rng.uniform(0.72, 1.15)
        prz = prx * rng.uniform(0.38, 0.55)
        b.sphere((px, py, 0.650), (prx, pry, prz), pebble_mats[pi % 3], u_segs=10, v_segs=6, bucket="smooth", rot=(0.0, 0.0, rng.uniform(0.0, math.pi)))

    # 3 recessed botanical pathway uplight housings aimed up into the shrubs (100% OPAQUE Nanite optics — ZERO glass!)
    pal = _T3_FRONTIER_PALETTE
    for ux in (-0.94, 0.0, +0.94):
        _, y_c, _ = _bench_curve(ux / 1.96)
        uy = y_c + 0.14
        b.push_xform(Matrix.Translation(Vector((ux, uy, 0.655))) @ _rot_mat((math.radians(-16.0), 0.0, 0.0)))
        b.cylinder((0.0, 0.0, 0.028), 0.042, 0.064, "mk_gunmetal", segs=16, bucket="mech", r_top=0.038)
        b.ring((0.0, 0.0, 0.060), 0.044, 0.031, 0.016, "mkf_brass_copper", segs=16, bucket="fine")
        b.ring((0.0, 0.0, 0.056), 0.031, 0.021, 0.008, "mk_chrome", segs=16, bucket="fine")
        b.cylinder((0.0, 0.0, 0.052), 0.022, 0.012, "mk_emissive_warm", segs=14, bucket="raw")
        b.pop_xform()
    # Wave 6G Tier-3 recessed bronze end anchor plates, bench-bracket gussets & plinth rivet trim (EXACT Smart-Object bounds!)
    for end_t in (-1.0, 1.0):
        ex, ey0, _ = _bench_curve(end_t)
        t3.add_recessed_hex_bolt_plate(
            b, center=(ex - end_t * 0.004, ey0 + 0.32, 0.36), width=0.46, height=0.28, thick=0.012, cols=2, rows=2,
            rot=(0.0, end_t * math.pi * 0.5, 0.0), plate_mat="gunmetal", bolt_mat="brass", palette=pal,
        )
    for rx_t in (-0.41, 0.0, 0.41):
        gx, gy0, gyaw = _bench_curve(rx_t)
        t3.add_gusset_bracket_rib(
            b, center=(gx, gy0 - 0.17, 0.22), length=0.16, height=0.16, thick=0.014, flange_w=0.040,
            lightening_holes=1, rot=(0.0, 0.0, gyaw - math.pi * 0.5), mat="gunmetal", flange_mat="brass", palette=pal,
        )
    t3.add_rivet_seam_strip(
        b, (-1.78, -0.05, 0.045), (1.78, -0.05, 0.045), width=0.036, thick=0.006, pitch=0.22,
        up=(0.0, -1.0, 0.0), strip_mat="gunmetal", rivet_mat="brass", palette=pal,
    )

    # 4. Lush architectural urban landscaping: multi-stem woody shrubs w/ small rounded curved leaves + graceful ornamental grasses!
    # A) 3 multi-stem branching Mediterranean/urban ornamental shrubs (kept inside Y >= y_c + 0.04 so zero clipping into seated NPCs!)
    shrub_centers = [(-1.28, 0.36, 1.02), (-0.02, 0.40, 1.14), (+1.28, 0.36, 1.00)]
    for si, (sx, sy_off, scale_s) in enumerate(shrub_centers):
        _, y_c, _ = _bench_curve(sx / 1.96)
        cy = y_c + sy_off
        cz = 0.645
        n_stems = 4
        for st_i in range(n_stems):
            base_az = (st_i + si * 0.35) * (2.0 * math.pi / n_stems) + rng.uniform(-0.28, 0.28)
            lean_r = rng.uniform(0.11, 0.18) * scale_s
            stem_h = rng.uniform(0.32, 0.44) * scale_s
            # Bias slightly rearward (+Y) so canopies never encroach over bench backrest
            dy_bias = 0.035
            p0 = Vector((sx + math.cos(base_az) * 0.025, cy + math.sin(base_az) * 0.025, cz))
            p1 = Vector((sx + math.cos(base_az) * lean_r * 0.42, cy + math.sin(base_az) * lean_r * 0.38 + dy_bias * 0.4, cz + stem_h * 0.38))
            p2 = Vector((sx + math.cos(base_az + 0.18) * lean_r * 0.78, cy + math.sin(base_az + 0.18) * lean_r * 0.68 + dy_bias * 0.8, cz + stem_h * 0.74))
            p3 = Vector((sx + math.cos(base_az + 0.12) * lean_r, cy + math.sin(base_az + 0.12) * lean_r * 0.82 + dy_bias, cz + stem_h))
            b.tapered_branch_sweep(
                [p0, p1, p2, p3],
                [0.020 * scale_s, 0.014 * scale_s, 0.009 * scale_s, 0.005 * scale_s],
                ring_segs=7,
                mat="mkf_bark_organic",
                bucket="smooth",
                gnarl=0.08,
                seed=float(si * 13 + st_i * 5),
            )
            # Fork 2 graceful secondary woody twigs off each main stem
            twig_tips: list[tuple[Vector, float]] = [(p2, 0.55), (p3, 1.0)]
            for tw_i, sign_tw in enumerate((-1.0, 1.0)):
                tw_az = base_az + sign_tw * rng.uniform(0.55, 0.95)
                tw_start = p1.lerp(p2, 0.45 + 0.25 * tw_i)
                tw_len = rng.uniform(0.12, 0.19) * scale_s
                tw_mid = tw_start + Vector((math.cos(tw_az) * tw_len * 0.55, math.sin(tw_az) * tw_len * 0.48, tw_len * 0.42))
                tw_end = tw_start + Vector((math.cos(tw_az) * tw_len, math.sin(tw_az) * tw_len * 0.85, tw_len * 0.68))
                b.tapered_branch_sweep(
                    [tw_start, tw_mid, tw_end],
                    [0.0085 * scale_s, 0.0055 * scale_s, 0.003 * scale_s],
                    ring_segs=6,
                    mat="mkf_bark_organic",
                    bucket="smooth",
                )
                twig_tips.append((tw_mid, 0.65))
                twig_tips.append((tw_end, 0.95))

            # Clothe every branch/twig node in rich natural sprays of small rounded 3D oval shrub leaves!
            for node_pt, sun_fac in twig_tips:
                n_spray = 6 if sun_fac > 0.8 else 5
                for lf_i in range(n_spray):
                    laz = base_az + lf_i * (2.0 * math.pi / n_spray) + rng.uniform(-0.35, 0.35)
                    lel = rng.uniform(-0.08, 0.72) + (0.18 if sun_fac > 0.8 else 0.0)
                    ldir = (math.cos(laz) * math.cos(lel), math.sin(laz) * math.cos(lel), math.sin(lel))
                    l_off = Vector((math.cos(laz) * 0.012, math.sin(laz) * 0.012, rng.uniform(-0.012, 0.016)))
                    l_mat = "mkf_foliage_accent" if (sun_fac > 0.85 and lf_i % 2 == 0) else "mkf_foliage_lush"
                    b.sculpted_leaf(
                        tuple(node_pt + l_off),
                        ldir,
                        length=rng.uniform(0.088, 0.132) * scale_s,
                        width=rng.uniform(0.048, 0.070) * scale_s,
                        arch=rng.uniform(0.020, 0.034),
                        fold_v=0.009,
                        roll_rad=rng.uniform(-0.38, 0.38),
                        mat=l_mat,
                        segs_len=5,
                    )

    # B) 4 graceful weeping ornamental fountain-grass / sedge tufts interspersed between the shrubs!
    grass_tufts = [
        (-1.54, 0.30, 24, 0.86),
        (-0.66, 0.32, 28, 1.04),
        (+0.66, 0.34, 28, 1.02),
        (+1.54, 0.30, 24, 0.86),
    ]
    for gi, (gx, gy_off, n_blades, g_sc) in enumerate(grass_tufts):
        _, y_c, _ = _bench_curve(gx / 1.96)
        cy = y_c + gy_off
        cz = 0.652
        for bi in range(n_blades):
            ring_frac = bi / n_blades
            az = bi * 2.399963 + gi * 1.1 + rng.uniform(-0.18, 0.18)  # golden-angle phyllotaxis!
            rad_off = rng.uniform(0.008, 0.055)
            # Inner blades rise steeper; outer blades arch softly outward in fountain curves
            el = (1.18 - 0.62 * ring_frac) + rng.uniform(-0.10, 0.10)
            # Keep front-facing blades slightly steeper so they never intrude over the bench seat
            if math.sin(az) < -0.25:
                el = max(el, 0.82)
            dx = math.cos(az) * math.cos(el)
            dy_v = math.sin(az) * math.cos(el)
            dz = math.sin(el)
            b.sculpted_leaf(
                (gx + math.cos(az) * rad_off, cy + math.sin(az) * rad_off, cz + rng.uniform(0.0, 0.018)),
                (dx, dy_v, dz),
                length=rng.uniform(0.26, 0.41) * g_sc,
                width=rng.uniform(0.018, 0.030),
                arch=rng.uniform(0.13, 0.21) * g_sc,
                fold_v=0.004,
                roll_rad=rng.uniform(-0.22, 0.22),
                mat="mkf_foliage_accent" if (bi % 3 == 0) else "mkf_foliage_lush",
                segs_len=7,
            )

    # C) Low trailing rosemary/ivy sprigs spilling softly over the rear (+Y) stone coping lip for 360-deg richness
    for tx in (-1.45, -0.82, -0.24, +0.34, +0.92, +1.48):
        _, y_c, _ = _bench_curve(tx / 1.96)
        ty = y_c + 0.66
        for sp_i in range(5):
            saz = math.pi * 0.5 + rng.uniform(-0.85, 0.85)
            sel = rng.uniform(-0.32, 0.18)
            b.sculpted_leaf(
                (tx + rng.uniform(-0.08, 0.08), ty + rng.uniform(-0.04, 0.05), 0.722),
                (math.cos(saz) * math.cos(sel), math.sin(saz) * math.cos(sel), math.sin(sel)),
                length=rng.uniform(0.11, 0.17),
                width=rng.uniform(0.042, 0.062),
                arch=rng.uniform(0.025, 0.045),
                fold_v=0.007,
                roll_rad=rng.uniform(-0.30, 0.30),
                mat="mkf_foliage_lush" if sp_i % 2 == 0 else "mkf_foliage_accent",
                segs_len=5,
            )


def build_mkf_transit_totem_holo(b: FrontierMicroBuilder) -> None:
    """Sleek urban wayfinding transit monolith displaying crisp departures/sector graphics + glowing beacon crown."""
    # 1. Stepped architectural stone/concrete & gunmetal base plinth (Z=0..0.34)
    b.chamfer_box((0.0, 0.0, 0.08), (1.16, 0.62, 0.16), cut=0.08, mat="mk_concrete", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.22), (1.02, 0.50, 0.16), cut=0.06, mat="mk_gunmetal", bucket="plate")
    b.box((0.0, -0.255, 0.16), (0.84, 0.018, 0.022), "mk_emissive_cyan", bucket="raw")

    # 2. Tapered sleek monolith body (Z=0.30..2.84): dark anodized core flanked by pearl-white ceramic side wings!
    b.tapered_prism(
        [(-0.46, -0.20), (0.46, -0.20), (0.46, 0.20), (-0.46, 0.20)],
        [(-0.40, -0.17), (0.40, -0.17), (0.40, 0.17), (-0.40, 0.17)],
        0.30, 2.80, mat="mk_steel_dark", bucket="plate",
    )
    # Sculpted curved pearl-white ceramic cheek fins embracing both flanks (+X / -X)!
    for sx in (-1.0, 1.0):
        pts_wing = [(0.0, 0.30), (0.14 * sx, 0.36), (0.17 * sx, 1.65), (0.11 * sx, 2.78), (0.0, 2.86)]
        # Offset outward cleanly along X
        b.push_xform(Matrix.Translation(Vector((sx * 0.44, 0.0, 0.0))))
        b.extrude_poly([(p[0], p[1]) for p in pts_wing], 0.42, axis="Y", center=(0.0, 0.0, 0.0), mat="mkf_ceramic_white", bucket="plate")
        # Recessed vertical glowing cyan accent channel running along the outer fin spine!
        b.box((sx * 0.16, 0.0, 1.56), (0.025, 0.055, 2.28), "mk_emissive_cyan", bucket="raw")
        b.pop_xform()

    # 3. Front & rear crisp UV-mapped wayfinding displays (ui_screens_atlas + scifi_signage_atlas!)
    for sy, facing, tile in ((-0.205, "-Y", "flight_departures"), (+0.205, "+Y", "nav_starchart")):
        sgn = -1.0 if sy < 0 else 1.0
        # Recessed dark bezel surround tucked cleanly behind the luminous UI display plane!
        b.chamfer_box((0.0, sy * 0.86, 1.56), (0.82, 0.04, 1.48), cut=0.025, mat="mk_gunmetal", bucket="mech")
        # Top illuminated transit sector header plate
        b.atlas_quad((0.0, sy + sgn * 0.012, 2.44), 0.74, 0.26, atlas="signage", region="sector_07_transit", facing=facing)
        # Main tall illuminated departures / star-chart monitor (unobscured, crisp emissive UI!)
        b.atlas_quad((0.0, sy + sgn * 0.012, 1.56), 0.74, 1.24, atlas="ui", region=tile, facing=facing)
        # Subtle machined chrome perimeter frame strips hugging the screen edges
        for fx in (-0.38, 0.38):
            b.box((fx, sy + sgn * 0.010, 1.56), (0.022, 0.024, 1.30), "mk_chrome", bucket="fine")
        for fz in (0.93, 2.19):
            b.box((0.0, sy + sgn * 0.010, fz), (0.78, 0.024, 0.022), "mk_chrome", bucket="fine")
        # Tactile angled NFC / ticket-tap scanner console pad below screen (Z=0.78)
        b.chamfer_box((0.0, sy + sgn * 0.06, 0.76), (0.58, 0.14, 0.12), cut=0.02, mat="mk_armor_hull", bucket="mech", rot=(sgn * 0.35, 0.0, 0.0))
        b.box((0.0, sy + sgn * 0.11, 0.80), (0.24, 0.03, 0.04), "mk_emissive_amber", bucket="raw")

    # 4. Sculpted glowing ringed holographic beacon crown (Z=2.82..3.26, 100% OPAQUE Nanite — ZERO translucent glass!)
    pal = _T3_FRONTIER_PALETTE
    b.chamfer_box((0.0, 0.0, 2.86), (0.88, 0.36, 0.12), cut=0.04, mat="mk_armor_hull", bucket="plate")
    t3.add_fresnel_strobe_beacon(
        b, center=(0.0, 0.0, 2.92), radius=0.175, height=0.26, guard_posts=6,
        base_mat="gunmetal", cage_mat="chrome", reflector_mat="chrome", emitter_mat="emi_cyan", palette=pal,
    )
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, 0.0, 3.18), radius=0.11, height=0.06,
        housing_mat="gunmetal", ring_mat="brass", emitter_mat="emi_cyan", palette=pal,
    )
    b.ring((0.0, 0.0, 3.16), 0.28, 0.245, 0.026, "mk_emissive_cyan", segs=28, bucket="raw")
    b.ring((0.0, 0.0, 3.24), 0.20, 0.175, 0.022, "mkf_emissive_magenta", segs=24, bucket="raw")
    # 3 slim chrome crown struts + Tier-3 base anchor plates, side rivet seams & NFC access keypad
    for ci in range(3):
        a = ci * 2.0 * math.pi / 3.0
        b.tube((math.cos(a) * 0.22, math.sin(a) * 0.14, 2.90), (math.cos(a) * 0.24, math.sin(a) * 0.24, 3.16), 0.012, "mk_chrome", segs=8, bucket="smooth")
    for sy_p, sgn_p in ((-0.252, -1.0), (0.252, 1.0)):
        t3.add_recessed_hex_bolt_plate(
            b, center=(0.0, sy_p, 0.22), width=0.58, height=0.12, thick=0.012, cols=3, rows=1,
            rot=(sgn_p * -math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome", palette=pal,
        )
    t3.add_keypad_access_terminal(
        b, center=(0.0, -0.255, 0.78), width=0.18, height=0.20, depth=0.032,
        rot=(-0.35, 0.0, 0.0), housing_mat="gunmetal", scan_mat="emi_amber", palette=pal,
    )
    for sx_r in (-0.42, 0.42):
        t3.add_rivet_seam_strip(
            b, (sx_r, -0.205, 0.46), (sx_r, -0.205, 2.66), width=0.032, thick=0.008, pitch=0.18,
            up=(0.0, -1.0, 0.0), strip_mat="frame", rivet_mat="chrome", palette=pal,
        )


def build_mkf_street_lamp_arch_4m(b: FrontierMicroBuilder) -> None:
    """Curved futuristic cantilevered civic streetlamp mast w/ dual optical lens pods, sensor camera & base cover."""
    # 1. Chamfered hexagonal base access cabinet (Z=0.0..0.92) with bolted inspection door & status LED
    b.cylinder((0.0, 0.45, 0.05), 0.34, 0.10, "mk_gunmetal", segs=6, bucket="heavy")
    b.bolt_circle((0.0, 0.45, 0.105), 0.27, 6, bolt_r=0.015, mat="mk_chrome")
    b.cylinder((0.0, 0.45, 0.50), 0.24, 0.82, "mk_armor_hull", segs=6, bucket="plate", r_top=0.18)
    # Bolted front service junction door
    b.chamfer_box((0.0, 0.24, 0.48), (0.20, 0.05, 0.48), cut=0.015, mat="mk_gunmetal", bucket="mech")
    b.box((0.0, 0.21, 0.64), (0.06, 0.015, 0.02), "mk_emissive_cyan", bucket="raw")

    # 2. Graceful sweeping cantilevered parabolic streetlamp mast rising from (0, 0.45, 0.88) -> curving forward to (0, -1.28, 3.98)!
    n_s = 20
    mast_rings = []
    spine_pts = []
    for i in range(n_s + 1):
        t = i / n_s
        # Smooth cubic Bezier path: vertical rise -> sweeping graceful forward arch
        p0 = Vector((0.0, 0.45, 0.86))
        p1 = Vector((0.0, 0.48, 2.95))
        p2 = Vector((0.0, 0.05, 4.22))
        p3 = Vector((0.0, -1.24, 3.94))
        u = 1.0 - t
        p = (u**3) * p0 + 3 * (u**2) * t * p1 + 3 * u * (t**2) * p2 + (t**3) * p3
        spine_pts.append(p)

    # Loft sleek tapered hexagonal/aerodynamic mast cross-section along spine_pts
    for i, p in enumerate(spine_pts):
        t = i / n_s
        tang = (spine_pts[min(n_s, i + 1)] - spine_pts[max(0, i - 1)]).normalized()
        nrm = Vector((1.0, 0.0, 0.0)).cross(tang).normalized()
        rx = 0.125 * (1.0 - 0.54 * t)
        ry = 0.165 * (1.0 - 0.52 * t)
        ring = []
        for s in range(8):
            a = 2.0 * math.pi * s / 8.0 + math.pi / 8.0
            co = p + Vector((math.cos(a) * rx, 0.0, 0.0)) + nrm * (math.sin(a) * ry)
            ring.append(co)
        mast_rings.append(ring)
    b.loft_rings(mast_rings, mat="mk_armor_hull", bucket="smooth", cap_start=True, cap_end=True)

    # Accent ceramic rib strip running along the upper arch spine
    cer_pts = [p + Vector((0.0, 0.0, 0.07 * (1.0 - 0.4 * (i / n_s)))) for i, p in enumerate(spine_pts[5:])]
    b.sweep_polyline(cer_pts, radius=0.032, ring_segs=8, mat="mkf_ceramic_white", bucket="smooth")

    # 3. Dual aerodynamic cantilevered optical LED lens pods at mast tip (Y=-1.26, Z=3.92, 100% OPAQUE Nanite — ZERO glass!)
    pal = _T3_FRONTIER_PALETTE
    tip = spine_pts[-1]
    b.chamfer_box((0.0, tip.y - 0.06, tip.z + 0.02), (0.64, 0.24, 0.10), cut=0.03, mat="mk_gunmetal", bucket="mech")
    for sx in (-0.28, +0.28):
        b.push_xform(Matrix.Translation(Vector((sx, tip.y - 0.16, tip.z - 0.02))) @ Matrix.Rotation(math.radians(-10), 4, "X"))
        # Sculpted aerodynamic white-ceramic luminaire hood + Tier-3 machined heatsink fins!
        b.chamfer_box((0.0, 0.0, 0.03), (0.28, 0.48, 0.10), cut=0.035, mat="mkf_ceramic_white", bucket="plate")
        t3.add_cooling_fin_heatsink_block(
            b, center=(0.0, 0.02, 0.095), width=0.20, depth=0.34, height=0.036, fin_count=8,
            base_mat="gunmetal", fin_mat="frame", palette=pal,
        )
        # Glowing recessed warm optical LED array framed by opaque brushed-chrome baffle grid (ZERO glass!)
        b.box((0.0, -0.02, -0.024), (0.20, 0.36, 0.022), "mk_emissive_warm", bucket="raw")
        for bi in range(4):
            by_b = -0.14 + bi * 0.08
            b.box((0.0, by_b, -0.036), (0.21, 0.014, 0.012), "mk_chrome", bucket="fine")
        b.pop_xform()

    # 4. Mid-mast articulated civic security dome camera + air-quality sensor pod (Z=2.68, 100% OPAQUE optics!)
    mp = spine_pts[10]
    b.tube((0.0, mp.y, mp.z), (0.0, mp.y - 0.36, mp.z - 0.04), 0.024, "mk_gunmetal", segs=10, bucket="smooth")
    b.cylinder((0.0, mp.y - 0.36, mp.z - 0.06), 0.088, 0.075, "mkf_ceramic_white", segs=16, bucket="mech")
    b.sphere((0.0, mp.y - 0.36, mp.z - 0.10), 0.068, "mk_steel_dark", u_segs=16, v_segs=10, bucket="smooth")
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, mp.y - 0.36, mp.z - 0.14), radius=0.042, height=0.032,
        rot=(math.pi, 0.0, 0.0), housing_mat="gunmetal", ring_mat="brass", emitter_mat="emi_cyan", palette=pal,
    )
    b.ring((0.0, mp.y - 0.36, mp.z - 0.07), 0.092, 0.084, 0.016, "mk_emissive_cyan", segs=18, bucket="raw")
    # Wave 6G Tier-3 mast base anchor flange & bolted service panel
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.45, 0.0), outer_r=0.33, inner_r=0.22, height=0.095, bolt_count=6, gusset_count=3, palette=pal,
    )
    t3.add_recessed_hex_bolt_plate(
        b, center=(0.0, 0.225, 0.48), width=0.18, height=0.42, thick=0.014, cols=2, rows=3,
        rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome", palette=pal,
    )


def build_mkf_storm_drain_curb_4m(b: FrontierMicroBuilder) -> None:
    """Detailed urban sidewalk curb w/ recessed 3D cast-iron storm-drain grate, tactile paving & crosswalk bollards."""
    W = 4.00
    # 1. Brushed-concrete sidewalk deck (Y=+0.05..+0.78, Z=0.0..0.22) + lower street gutter apron (Y=-0.68..+0.05, Z=0.0..0.09)
    b.box((0.0, 0.42, 0.11), (W, 0.74, 0.22), "mk_concrete", bucket="heavy")
    # Street gutter slab split cleanly around the central recessed storm-drain catch basin (X=-0.56..+0.56)!
    b.box((-1.28, -0.32, 0.045), (1.44, 0.74, 0.09), "mk_concrete", bucket="heavy")
    b.box((+1.28, -0.32, 0.045), (1.44, 0.74, 0.09), "mk_concrete", bucket="heavy")
    b.box((0.0, -0.58, 0.045), (1.16, 0.22, 0.09), "mk_concrete", bucket="heavy")
    # Dark interior storm catch-basin pit floor underneath the 3D drain grate so real depth shows through!
    b.box((0.0, -0.22, 0.015), (1.16, 0.56, 0.03), "mk_steel_dark", bucket="raw")

    # 2. Chamfered carved granite/sandstone curbstone blocks along curb edge (Y=+0.06, Z=0.08..0.24)
    for cx in (-1.50, -0.50, 0.50, 1.50):
        b.chamfer_box((cx, 0.06, 0.16), (0.98, 0.18, 0.17), cut=0.025, mat="mkf_sandstone", bucket="heavy")
    # Recessed curb throat water-intake opening right behind the gutter grate
    b.box((0.0, 0.01, 0.12), (1.06, 0.10, 0.085), "mk_steel_dark", bucket="mech")

    # 3. True 3D cast-iron Tier-3 storm-drain trench frame & grate recessed flush into the gutter (X=-0.54..+0.54, Y=-0.46..-0.02)!
    pal = _T3_FRONTIER_PALETTE
    t3.add_grated_trench_frame(
        b, center=(0.0, -0.24, 0.072), length=1.08, width=0.46, depth=0.042,
        bar_pitch=0.065, frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", palette=pal,
    )

    # 4. Raised tactile blind-paving warning tile strip along sidewalk edge (hazard yellow w/ 3D tactile domes!)
    for tx in (-1.35, -0.45, 0.45, 1.35):
        b.chamfer_box((tx, 0.34, 0.228), (0.86, 0.32, 0.018), cut=0.008, mat="mk_hazard_yellow", bucket="fine")
        for iy in range(3):
            for ix in range(6):
                dx = tx - 0.35 + ix * 0.14
                dy = 0.24 + iy * 0.10
                b.cylinder((dx, dy, 0.240), 0.018, 0.010, "mk_hazard_yellow", segs=8, bucket="fine", r_top=0.011)

    # 5. Twin sleek brushed-titanium glowing urban crosswalk bollards (X=-1.68 & +1.68, Y=0.14, Z=0.22..0.96, ZERO glass!)
    for bx in (-1.68, 1.68):
        t3.add_machined_anchor_flange(
            b, center=(bx, 0.14, 0.22), outer_r=0.125, inner_r=0.080, height=0.055, bolt_count=4, gusset_count=2, palette=pal,
        )
        b.cylinder((bx, 0.14, 0.54), 0.082, 0.56, "mk_armor_hull", segs=20, bucket="smooth")
        # Illuminated 360-deg opaque Fresnel caged crosswalk beacon crown (ZERO translucent glass!)
        t3.add_fresnel_strobe_beacon(
            b, center=(bx, 0.14, 0.78), radius=0.082, height=0.165, guard_posts=4,
            base_mat="gunmetal", cage_mat="chrome", reflector_mat="ceramic",
            emitter_mat="emi_cyan" if bx < 0 else "emi_amber", palette=pal,
        )
    # Bolted curb drainage access inspection hatches flanking the gutter catch basin
    for hx in (-0.98, 0.98):
        t3.add_recessed_hex_bolt_plate(
            b, center=(hx, -0.26, 0.092), width=0.34, height=0.24, thick=0.010, cols=2, rows=2,
            plate_mat="gunmetal", bolt_mat="chrome", palette=pal,
        )


def build_mkf_glass_balustrade_4m(b: FrontierMicroBuilder) -> None:
    """Frameless tempered architectural glass mezzanine/balcony railing clamped into titanium shoes w/ warm LED handrail."""
    W = 4.00
    # 1. Heavy continuous machined brushed-titanium floor clamping base shoe (Z=0.0..0.14) w/ expansion joints & torque bolts!
    b.chamfer_box((0.0, 0.0, 0.07), (W, 0.16, 0.14), cut=0.018, mat="mk_armor_hull", bucket="plate")
    b.box((0.0, 0.0, 0.012), (W + 0.02, 0.21, 0.024), "mk_gunmetal", bucket="mech")
    # 6 heavy stainless glass spigot clamp blocks along the shoe + countersunk chrome bolts!
    for sx in (-1.75, -1.05, -0.35, 0.35, 1.05, 1.75):
        b.chamfer_box((sx, 0.0, 0.15), (0.14, 0.19, 0.10), cut=0.014, mat="mk_gunmetal", bucket="mech")
        for sy in (-0.098, 0.098):
            b.cylinder((sx, sy, 0.15), 0.020, 0.016, "mk_chrome", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.hex_bolt((sx, -0.085, 0.03), radius=0.012, height=0.014, mat="mk_chrome")
        b.hex_bolt((sx, +0.085, 0.03), radius=0.012, height=0.014, mat="mk_chrome")

    # 2. 3 open-grille architectural frontier tension-cable & oxidized-brass balustrade bays (100% OPAQUE Nanite — ZERO glass!)
    pal = _T3_FRONTIER_PALETTE
    panel_w = (W - 0.14) / 3.0
    for pi in range(3):
        px = -W * 0.5 + 0.05 + (pi + 0.5) * (panel_w + 0.02)
        # 5 horizontal stainless/brass tension cables + central perforated-guard mid-batten
        for rz in (0.30, 0.48, 0.66, 0.84, 0.98):
            b.tube((px - panel_w * 0.48, 0.0, rz), (px + panel_w * 0.48, 0.0, rz), 0.008 if rz != 0.66 else 0.013, "mk_chrome" if rz != 0.66 else "mkf_brass_copper", segs=8, bucket="smooth")
        # Central vertical stiffening spacer bar tying the horizontal tension rods
        b.box((px, 0.0, 0.64), (0.026, 0.028, 0.82), "mk_gunmetal", bucket="mech")
        # Twin brushed-chrome clamping spider standoffs at bay ends
        for jx in (px - panel_w * 0.44, px + panel_w * 0.44):
            b.cylinder((jx, 0.0, 0.28), 0.032, 0.052, "mk_chrome", segs=14, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
            b.cylinder((jx, 0.0, 0.96), 0.032, 0.052, "mk_chrome", segs=14, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    # Intermediate & end slim titanium stanchion posts framing bays (X=+-1.97, +-0.66)
    for ex in (-1.97, -0.66, 0.66, 1.97):
        b.chamfer_box((ex, 0.0, 0.61), (0.055, 0.075, 1.06), cut=0.012, mat="mk_armor_hull", bucket="mech")
    # Wave 6G Tier-3 bolted shoe splice plates, stanchion gussets & base rivet strip
    for gx in (-1.32, 0.0, 1.32):
        t3.add_recessed_hex_bolt_plate(
            b, center=(gx, -0.078, 0.072), width=0.34, height=0.10, thick=0.010, cols=3, rows=1,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass", palette=pal,
        )
    for ex in (-1.94, 1.94):
        sgn_e = -1.0 if ex < 0 else 1.0
        t3.add_gusset_bracket_rib(
            b, center=(ex - sgn_e * 0.04, 0.0, 0.18), length=0.14, height=0.16, thick=0.014, flange_w=0.036,
            lightening_holes=1, rot=(0.0, 0.0, 0.0 if sgn_e < 0 else math.pi), mat="frame", flange_mat="gunmetal", palette=pal,
        )
    t3.add_rivet_seam_strip(
        b, (-1.88, 0.078, 0.072), (1.88, 0.078, 0.072), width=0.034, thick=0.008, pitch=0.20,
        up=(0.0, 1.0, 0.0), strip_mat="gunmetal", rivet_mat="chrome", palette=pal,
    )

    # 3. Sleek architectural brushed-titanium & warm hardwood cap handrail (Z=1.10..1.18) w/ recessed warm downward LED!
    b.chamfer_box((0.0, 0.0, 1.11), (W, 0.068, 0.044), cut=0.012, mat="mk_armor_hull", bucket="mech")
    b.chamfer_box((0.0, 0.0, 1.152), (W, 0.086, 0.042), cut=0.015, mat="mkf_weathered_wood", bucket="plate")
    # Downward-glowing continuous warm handrail LED groove illuminating the tempered glass edge!
    b.box((0.0, 0.0, 1.084), (W - 0.14, 0.020, 0.012), "mk_emissive_warm", bucket="raw")


def build_mkf_awning_membrane_civic_4m(b: FrontierMicroBuilder) -> None:
    """Sleek tensioned curved white architectural PTFE shade-sail wing on polished titanium masts."""
    # 1. Twin tall raked polished brushed-titanium structural masts (X=-1.88 & +1.88, tilted gracefully outward)
    mast_bases = [(-1.76, 0.58, 0.0), (1.76, -0.58, 0.0)]
    mast_tops = [(-1.98, 0.92, 3.28), (1.98, -0.92, 3.28)]
    low_bases = [(-1.76, -0.78, 0.0), (1.76, 0.78, 0.0)]
    low_tops = [(-1.92, -1.04, 2.38), (1.92, 1.04, 2.38)]

    for (bx, by, _), (tx, ty, tz), is_tall in (
        (mast_bases[0], mast_tops[0], True),
        (mast_bases[1], mast_tops[1], True),
        (low_bases[0], low_tops[0], False),
        (low_bases[1], low_tops[1], False),
    ):
        r_m = 0.064 if is_tall else 0.048
        # Heavy bolted circular machined stainless base plate + architectural uplight collar!
        b.cylinder((bx, by, 0.04), 0.22, 0.08, "mk_gunmetal", segs=20, bucket="heavy")
        b.bolt_circle((bx, by, 0.085), 0.17, 6, bolt_r=0.012, mat="mk_chrome")
        b.tube((bx, by, 0.06), (tx, ty, tz), r_m, "mk_armor_hull", segs=16, bucket="smooth", r1=r_m * 0.72)
        # Polished chrome finial cap & forged clevis shackle ring at top
        b.cylinder((tx, ty, tz + 0.03), r_m * 0.95, 0.08, "mk_chrome", segs=14, bucket="fine")
        b.ring((tx, ty, tz - 0.06), r_m * 1.45, r_m * 0.95, 0.045, "mk_chrome", segs=14, bucket="fine")
        # Architectural plaza uplight fixture clamped near base illuminating the glowing white PTFE canopy!
        if is_tall:
            uy = by - 0.16 if by > 0 else by + 0.16
            b.cylinder((bx, uy, 0.32), 0.045, 0.12, "mk_gunmetal", segs=14, bucket="mech", rot=(0.35 if by > 0 else -0.35, 0.0, 0.0))
            b.cylinder((bx, uy, 0.38), 0.036, 0.018, "mk_emissive_warm", segs=12, bucket="raw", rot=(0.35 if by > 0 else -0.35, 0.0, 0.0))

    # 2. Dramatic hyperbolic-paraboloid (saddle!) white architectural PTFE tensioned shade-sail wing!
    b.catenary_cloth(
        width=3.86, depth=2.14, sag_x=0.06, sag_y=0.05, slope_z=0.0, ripple_amp=0.008,
        thick=0.018, nx=24, ny=18, center=(0.0, 0.0, 2.74), mat="mkf_canvas_cream",
        scallop_x=0.14, saddle_twist=-0.42,
    )

    # 3. Reinforced perimeter stainless catenary tension cables & Tier-3 corner turnbuckles, anchor flanges & base uplights!
    pal = _T3_FRONTIER_PALETTE
    sail_corners = [
        ((-1.78, 0.88, 3.16), mast_tops[0]),
        ((+1.78, -0.88, 3.16), mast_tops[1]),
        ((-1.78, -0.88, 2.34), low_tops[0]),
        ((+1.78, +0.88, 2.34), low_tops[1]),
    ]
    for sc, mt in sail_corners:
        t3.add_awning_tension_strut_and_grommet(
            b, p_wall=mt, p_edge=sc, strut_r=0.016, wire_r=0.005, palette=pal,
        )
        # Stainless corner-reinforcement patch plate
        b.cylinder(sc, 0.075, 0.028, "mk_chrome", segs=14, bucket="fine")
    for bx, by, _ in (mast_bases[0], mast_bases[1], low_bases[0], low_bases[1]):
        t3.add_machined_anchor_flange(
            b, center=(bx, by, 0.0), outer_r=0.22, inner_r=0.085, height=0.082, bolt_count=6, gusset_count=3, palette=pal,
        )
    for bx, by, _ in (mast_bases[0], mast_bases[1]):
        uy = by - 0.16 if by > 0 else by + 0.16
        t3.add_fresnel_strobe_beacon(
            b, center=(bx, uy, 0.24), radius=0.048, height=0.14, guard_posts=4,
            base_mat="gunmetal", cage_mat="brass", reflector_mat="chrome", emitter_mat="emi_warm", palette=pal,
        )

    # Subtle glowing architectural cyan edge accent wire spanning the ridge diagonal
    diag_pts = [Vector((-1.76 + 3.52 * i / 12.0, 0.86 - 1.72 * i / 12.0, 3.14 - 0.36 * math.sin(math.pi * i / 12.0))) for i in range(13)]
    b.sweep_polyline(diag_pts, radius=0.012, ring_segs=8, mat="mk_chrome", bucket="smooth")


# ===========================================================================
# CATEGORY 3: LIVED-IN CLUTTER, FURNITURE & SCULPTED ORGANIC FOLIAGE (21 - 30)
# ===========================================================================

def build_mkf_sculpted_planter_tree(b: FrontierMicroBuilder) -> None:
    """HIGH-POLY multi-branch organic bonsai/ornamental alien plaza tree in bevelled composite pot (ZERO lollipop spheres!)."""
    # 1. Sculpted chamfered octagonal modern composite-and-titanium plaza planter pot (Z=0.0..0.76)
    oct_bot = [(math.cos(i * math.pi / 4.0 + math.pi / 8.0) * 0.62, math.sin(i * math.pi / 4.0 + math.pi / 8.0) * 0.62) for i in range(8)]
    oct_mid = [(math.cos(i * math.pi / 4.0 + math.pi / 8.0) * 0.78, math.sin(i * math.pi / 4.0 + math.pi / 8.0) * 0.78) for i in range(8)]
    oct_top = [(math.cos(i * math.pi / 4.0 + math.pi / 8.0) * 0.84, math.sin(i * math.pi / 4.0 + math.pi / 8.0) * 0.84) for i in range(8)]
    b.tapered_prism(oct_bot, [(x * 0.96, y * 0.96) for x, y in oct_bot], 0.0, 0.09, mat="mk_gunmetal", bucket="heavy")
    b.ring((0.0, 0.0, 0.095), 0.61, 0.57, 0.024, "mk_emissive_warm", segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8.0))
    b.tapered_prism(oct_bot, oct_mid, 0.11, 0.64, mat="mkf_ceramic_white", bucket="plate")
    b.tapered_prism(oct_mid, oct_top, 0.64, 0.74, mat="mk_armor_hull", bucket="plate")
    # Recessed dark planter collar rim + mounded organic damp mulch & smooth river stones!
    b.ring((0.0, 0.0, 0.74), 0.85, 0.70, 0.06, "mk_gunmetal", segs=8, bucket="mech", rot=(0.0, 0.0, math.pi / 8.0))
    b.lathe(
        [(0.72, 0.64), (0.64, 0.71), (0.36, 0.77), (0.04, 0.80)],
        center=(0.0, 0.0, 0.0), segs=20, mat="mkf_soil_mulch", bucket="smooth", closed=False,
    )
    rng = random.Random(202621)
    for si in range(7):
        sa = si * 2.0 * math.pi / 7.0 + rng.uniform(-0.2, 0.2)
        sr = rng.uniform(0.32, 0.58)
        b.sphere(
            (math.cos(sa) * sr, math.sin(sa) * sr, 0.73),
            (rng.uniform(0.065, 0.105), rng.uniform(0.055, 0.085), rng.uniform(0.032, 0.048)),
            "mkf_sandstone", u_segs=12, v_segs=8, bucket="smooth", rot=(0.0, 0.0, sa),
        )

    # 2. Flared organic surface roots gripping the soil mound!
    for ri in range(6):
        ra = ri * 2.0 * math.pi / 6.0 + rng.uniform(-0.18, 0.18)
        ca, sa = math.cos(ra), math.sin(ra)
        r_pts = [
            Vector((ca * 0.06, sa * 0.06, 0.96)),
            Vector((ca * 0.16, sa * 0.16, 0.84)),
            Vector((ca * 0.30, sa * 0.30, 0.77)),
            Vector((ca * 0.48, sa * 0.48, 0.71)),
        ]
        b.tapered_branch_sweep(r_pts, [0.062, 0.052, 0.036, 0.016], ring_segs=8, mat="mkf_bark_organic", gnarl=0.14, seed=ri * 1.7)

    # 3. Sculpted sinuous gnarled bonsai main trunk sweeping gracefully from Z=0.72 -> Z=2.36!
    trunk_ctrl = [
        Vector((0.00,  0.00, 0.72)),
        Vector((0.06, -0.05, 1.02)),
        Vector((0.14, -0.08, 1.32)),
        Vector((0.04,  0.04, 1.64)),
        Vector((-0.08, 0.09, 1.94)),
        Vector((-0.02, 0.02, 2.24)),
        Vector((0.04, -0.02, 2.48)),
    ]
    trunk_r = [0.145, 0.118, 0.098, 0.082, 0.064, 0.046, 0.028]
    b.tapered_branch_sweep(trunk_ctrl, trunk_r, ring_segs=12, mat="mkf_bark_organic", gnarl=0.12, seed=0.5)

    # Helper: spawn a lush layered bonsai botanical leaf cloud around a terminal twig tip!
    def _add_canopy_pad(tip: Vector, n_leaves: int, spread_xy: float, spread_z: float, base_len: float) -> None:
        for li in range(n_leaves):
            # Golden-angle phyllotaxis spiral distribution for lush, natural overlapping botanical foliage!
            frac = (li + 0.5) / n_leaves
            az = li * 2.399963 + rng.uniform(-0.22, 0.22)
            rad = spread_xy * (frac ** 0.55)
            ox = tip.x + math.cos(az) * rad
            oy = tip.y + math.sin(az) * rad
            oz = tip.z + (0.5 - frac) * spread_z + rng.uniform(-0.04, 0.05)
            # Leaves radiate gently outward and slightly upward/horizontal like real ornamental broadleaves
            el = rng.uniform(-0.18, 0.58)
            dx = math.cos(az) * math.cos(el)
            dy = math.sin(az) * math.cos(el)
            dz = math.sin(el)
            lmat = "mkf_foliage_accent" if (li % 3 == 0 or oz > tip.z + 0.02) else "mkf_foliage_lush"
            b.sculpted_leaf(
                (ox, oy, oz),
                (dx, dy, dz),
                length=base_len * rng.uniform(0.84, 1.26),
                width=base_len * rng.uniform(0.46, 0.60),
                arch=base_len * rng.uniform(0.24, 0.38),
                fold_v=0.018,
                roll_rad=rng.uniform(-0.35, 0.35),
                mat=lmat,
                segs_len=5,
            )

    # 4. 6 primary spreading bonsai boughs -> 18 secondary limbs -> terminal twigs + ~340 sculpted 3D curved leaves!
    boughs = [
        # (start_idx_on_trunk, az_deg, reach, rise, start_r, leaf_count)
        (2, -135.0, 0.66, 0.42, 0.058, 56),
        (3,  -30.0, 0.72, 0.48, 0.056, 60),
        (4,   75.0, 0.68, 0.50, 0.050, 56),
        (4,  170.0, 0.62, 0.46, 0.046, 54),
        (5,   15.0, 0.48, 0.56, 0.042, 58),
        (6,  -80.0, 0.34, 0.44, 0.030, 56),
    ]
    for bi, (tidx, az_deg, reach, rise, r0, l_cnt) in enumerate(boughs):
        p_start = trunk_ctrl[tidx]
        az = math.radians(az_deg)
        ca, sa = math.cos(az), math.sin(az)
        p1 = p_start + Vector((ca * reach * 0.38, sa * reach * 0.38, rise * 0.45))
        p2 = p_start + Vector((ca * reach * 0.76 + sa * 0.06, sa * reach * 0.76 - ca * 0.06, rise * 0.84))
        p3 = p_start + Vector((ca * reach, sa * reach, rise))
        b.tapered_branch_sweep([p_start, p1, p2, p3], [r0, r0 * 0.74, r0 * 0.48, r0 * 0.24], ring_segs=8, mat="mkf_bark_organic", gnarl=0.08, seed=bi * 2.1)

        # 3 forked secondary twigs sprouting off each primary bough
        per_twig = max(12, l_cnt // 3)
        for ti, (sub_origin, d_az, s_reach, s_rise) in enumerate((
            (p2, az - 0.68, 0.32, 0.20),
            (p2, az + 0.65, 0.30, 0.18),
            (p3, az + 0.12, 0.24, 0.18),
        )):
            t_mid = sub_origin + Vector((math.cos(d_az) * s_reach * 0.55, math.sin(d_az) * s_reach * 0.55, s_rise * 0.65))
            t_end = sub_origin + Vector((math.cos(d_az) * s_reach, math.sin(d_az) * s_reach, s_rise))
            b.tapered_branch_sweep(
                [sub_origin, t_mid, t_end],
                [r0 * 0.38, r0 * 0.22, 0.008],
                ring_segs=6, mat="mkf_bark_organic",
            )
            _add_canopy_pad(t_end, per_twig, spread_xy=0.28, spread_z=0.14, base_len=0.20)


def build_mkf_aeroponic_foliage_cluster(b: FrontierMicroBuilder) -> None:
    """Lush multi-layered sculpted curved-leaf hydroponic crop cluster inside an illuminated stainless misting ring."""
    # 1. Machined cylindrical ceramic-and-titanium aeroponic reservoir pod (Z=0.0..0.64)
    b.cylinder((0.0, 0.0, 0.04), 0.62, 0.08, "mk_gunmetal", segs=28, bucket="heavy")
    b.bolt_circle((0.0, 0.0, 0.085), 0.55, 8, bolt_r=0.012, mat="mk_chrome")
    b.lathe(
        [(0.58, 0.08), (0.64, 0.20), (0.64, 0.52), (0.58, 0.62)],
        center=(0.0, 0.0, 0.0), segs=28, mat="mkf_ceramic_white", bucket="smooth", closed=False,
    )
    b.ring((0.0, 0.0, 0.62), 0.63, 0.48, 0.07, "mk_armor_hull", segs=28, bucket="mech")
    # Glowing emerald nutrient level sight-glass window + brass pressure valve on front (-Y)!
    b.chamfer_box((0.0, -0.62, 0.35), (0.20, 0.08, 0.34), cut=0.018, mat="mk_gunmetal", bucket="mech")
    b.cylinder((0.0, -0.65, 0.34), 0.036, 0.26, "mkf_emissive_green", segs=14, bucket="raw")
    b.cylinder((0.0, -0.65, 0.34), 0.048, 0.28, "mk_glass", segs=14, bucket="raw")
    b.pressure_gauge((0.36, -0.56, 0.42), rot=(math.pi * 0.5, 0.0, 0.52), radius=0.048, glow_mat="mkf_emissive_green")
    b.handwheel_valve((-0.36, -0.56, 0.34), rot=(math.pi * 0.5, 0.0, -0.52), radius=0.085, mat="mk_accent_blue")

    # 2. 4 curved stainless-steel arch struts holding the mid misting halo ring (Z=0.88) & overhead grow-light halo (Z=1.38)!
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(a), math.sin(a)
        pts = [
            Vector((ca * 0.58, sa * 0.58, 0.62)),
            Vector((ca * 0.72, sa * 0.72, 0.90)),
            Vector((ca * 0.64, sa * 0.64, 1.24)),
            Vector((ca * 0.46, sa * 0.46, 1.38)),
        ]
        b.sweep_polyline(pts, radius=0.020, ring_segs=10, mat="mk_chrome", bucket="smooth")
        b.cylinder((ca * 0.58, sa * 0.58, 0.64), 0.042, 0.06, "mk_gunmetal", segs=10, bucket="fine")

    # Illuminated stainless misting halo ring (Z=0.88, R=0.70) with 8 inward-aimed brass atomizing mist nozzles!
    n_ring = 32
    m_pts = [Vector((math.cos(2.0 * math.pi * i / n_ring) * 0.70, math.sin(2.0 * math.pi * i / n_ring) * 0.70, 0.88)) for i in range(n_ring + 1)]
    b.sweep_polyline(m_pts, radius=0.022, ring_segs=10, mat="mk_chrome", bucket="smooth", cap_ends=False)
    for ni in range(8):
        a = ni * math.pi * 0.25
        ca, sa = math.cos(a), math.sin(a)
        inward = Vector((-ca, -sa, -0.25)).normalized()
        q = inward.to_track_quat("Z", "Y").to_euler()
        b.cylinder((ca * 0.66, sa * 0.66, 0.88), 0.022, 0.075, "mkf_brass_copper", segs=10, bucket="fine", rot=tuple(q), r_top=0.012)

    # Overhead full-spectrum circular grow-light luminaire ring (Z=1.38, R=0.46)!
    b.ring((0.0, 0.0, 1.40), 0.52, 0.40, 0.065, "mkf_ceramic_white", segs=32, bucket="mech")
    b.ring((0.0, 0.0, 1.365), 0.49, 0.43, 0.020, "mk_emissive_warm", segs=32, bucket="raw")
    b.ring((0.0, 0.0, 1.355), 0.50, 0.42, 0.010, "mkf_emissive_green", segs=32, bucket="raw")

    # 3. Tiered central perforated aeroponic root-column + ~170 lush broad sculpted curved hydroponic leaves!
    b.cylinder((0.0, 0.0, 0.60), 0.48, 0.06, "mkf_soil_mulch", segs=22, bucket="smooth")
    b.cylinder((0.0, 0.0, 0.86), 0.16, 0.52, "mk_armor_hull", segs=16, bucket="smooth", r_top=0.11)
    rng = random.Random(202622)
    # 5 lush concentric foliage tiers bursting outward from Z=0.62 to Z=1.18!
    tiers = [
        (0.64, 0.30, 26, 0.18, 0.42, 0.16, 0.12, "mkf_foliage_lush"),
        (0.74, 0.24, 24, 0.36, 0.38, 0.15, 0.11, "mkf_foliage_lush"),
        (0.86, 0.18, 22, 0.52, 0.34, 0.14, 0.10, "mkf_foliage_accent"),
        (0.98, 0.14, 18, 0.70, 0.30, 0.12, 0.09, "mkf_foliage_lush"),
        (1.08, 0.08, 14, 0.92, 0.25, 0.11, 0.07, "mkf_foliage_accent"),
    ]
    for ti, (tz, rad_o, n_lf, elev, l_len, l_w, arch, lmat) in enumerate(tiers):
        for li in range(n_lf):
            az = (li + ti * 0.37) * (2.0 * math.pi / n_lf) + rng.uniform(-0.14, 0.14)
            el = elev + rng.uniform(-0.12, 0.14)
            dx = math.cos(az) * math.cos(el)
            dy = math.sin(az) * math.cos(el)
            dz = math.sin(el)
            mat_use = "mkf_foliage_accent" if (li % 4 == 0) else lmat
            b.sculpted_leaf(
                (math.cos(az) * rad_o, math.sin(az) * rad_o, tz + rng.uniform(-0.02, 0.02)),
                (dx, dy, dz),
                length=l_len * rng.uniform(0.85, 1.15),
                width=l_w * rng.uniform(0.88, 1.14),
                arch=arch * rng.uniform(0.85, 1.18),
                fold_v=0.022,
                roll_rad=rng.uniform(-0.22, 0.22),
                mat=mat_use,
                segs_len=4,
            )
    # 9 ripe glowing/warm exotic alien hydroponic fruit/bud pods nestled among the leaves!
    for fi in range(9):
        a = fi * 2.0 * math.pi / 9.0 + 0.25
        fr = 0.24 + 0.10 * (fi % 2)
        fz = 0.80 + 0.14 * (fi % 3)
        b.sphere((math.cos(a) * fr, math.sin(a) * fr, fz), (0.042, 0.042, 0.056), "mk_accent_paint", u_segs=12, v_segs=8, bucket="smooth")


def build_mkf_cantina_bar_module_4m(b: FrontierMicroBuilder) -> None:
    """Hyper-detailed weathered frontier/civic bar counter w/ iron footrail, twin tap towers, bottles & 3 barstools."""
    W = 3.96
    # 1. Heavy cantina bar counter body (Y=-0.05..+0.68, Z=0.0..1.08) with recessed warm amber foot-cove!
    b.chamfer_box((0.0, 0.34, 0.06), (W - 0.16, 0.64, 0.12), cut=0.04, mat="mk_steel_dark", bucket="heavy")
    b.box((0.0, 0.01, 0.07), (W - 0.26, 0.024, 0.032), "mk_emissive_amber", bucket="raw")
    # Main plastered/ribbed steel cantina bar apron
    b.chamfer_box((0.0, 0.34, 0.56), (W, 0.72, 0.88), cut=0.05, mat="mkf_adobe_plaster", bucket="plate")
    # 4 recessed weathered dark-steel & brass decorative bar front panels with rivets
    for px in (-1.42, -0.48, 0.48, 1.42):
        b.chamfer_box((px, -0.02, 0.56), (0.82, 0.05, 0.68), cut=0.022, mat="mk_gunmetal", bucket="plate")
        b.box((px, -0.048, 0.56), (0.72, 0.02, 0.56), "mk_accent_paint" if abs(px) < 1.0 else "mkf_weathered_wood", bucket="mech")
        b.bolt_row((px - 0.34, -0.052, 0.86), (px + 0.34, -0.052, 0.86), 4, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.010, mat="mkf_brass_copper")
        b.bolt_row((px - 0.34, -0.052, 0.26), (px + 0.34, -0.052, 0.26), 4, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.010, mat="mkf_brass_copper")

    # Thick overhanging chamfered hardwood bar counter slab (Z=1.00..1.09) + brass trim lip!
    b.chamfer_box((0.0, 0.24, 1.045), (W + 0.12, 0.96, 0.09), cut=0.028, mat="mkf_weathered_wood", bucket="plate")
    b.box((0.0, -0.245, 1.045), (W + 0.10, 0.022, 0.048), "mkf_brass_copper", bucket="mech")
    # Under-counter warm ambient glow strip illuminating the front apron
    b.box((0.0, -0.06, 0.985), (W - 0.24, 0.022, 0.020), "mk_emissive_warm", bucket="raw")

    # 2. Forged iron & brass tubular customer footrail running along the entire front (-Y)!
    b.tube((-W * 0.48, -0.22, 0.22), (W * 0.48, -0.22, 0.22), 0.024, "mkf_brass_copper", segs=14, bucket="smooth")
    for fx in (-1.75, -0.88, 0.0, 0.88, 1.75):
        b.cylinder((fx, -0.22, 0.11), 0.018, 0.20, "mk_gunmetal", segs=10, bucket="smooth")
        b.cylinder((fx, -0.22, 0.016), 0.052, 0.032, "mk_gunmetal", segs=12, bucket="fine")
        b.tube((fx, -0.22, 0.22), (fx, 0.0, 0.22), 0.018, "mk_gunmetal", segs=10, bucket="smooth")

    # 3. Twin sculpted glowing chrome-and-brass beverage draft tap towers + Tier-3 recessed stainless drip trays!
    pal = _T3_FRONTIER_PALETTE
    t3.add_rivet_seam_strip(
        b, (-1.88, -0.025, 0.94), (1.88, -0.025, 0.94), width=0.044, thick=0.008, pitch=0.16,
        up=(0.0, -1.0, 0.0), strip_mat="brass", rivet_mat="chrome", palette=pal,
    )
    for px in (-1.42, 1.42):
        t3.add_recessed_hex_bolt_plate(
            b, center=(px, -0.052, 0.56), width=0.58, height=0.40, thick=0.012, cols=3, rows=2,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass", palette=pal,
        )
    for tx, glow in ((-0.82, "mk_emissive_amber"), (+0.82, "mk_emissive_cyan")):
        b.chamfer_box((tx, 0.18, 1.095), (0.44, 0.22, 0.022), cut=0.01, mat="mk_chrome", bucket="fine")
        t3.add_grated_trench_frame(
            b, center=(tx, 0.14, 1.106), length=0.38, width=0.14, depth=0.018,
            bar_pitch=0.036, frame_mat="gunmetal", grate_mat="chrome", trough_mat="dark", palette=pal,
        )
        # Arched chrome/brass bridge tap tower
        b.cylinder((tx - 0.13, 0.24, 1.32), 0.038, 0.46, "mkf_brass_copper", segs=16, bucket="smooth")
        b.cylinder((tx + 0.13, 0.24, 1.32), 0.038, 0.46, "mkf_brass_copper", segs=16, bucket="smooth")
        b.cylinder((tx, 0.24, 1.54), 0.044, 0.34, "mk_chrome", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        # 3 draft tap faucets + handles + glowing circular brew medallions!
        for ti, dx in enumerate((-0.09, 0.0, 0.09)):
            b.cylinder((tx + dx, 0.18, 1.54), 0.016, 0.12, "mk_chrome", segs=10, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
            b.cylinder((tx + dx, 0.13, 1.49), 0.010, 0.07, "mk_chrome", segs=8, bucket="fine")
            b.cylinder((tx + dx, 0.16, 1.62), 0.014, 0.13, "mkf_weathered_wood" if ti != 1 else "mk_accent_red", segs=10, bucket="smooth", r_top=0.022, rot=(-0.18, 0.0, 0.0))
        b.cylinder((tx, 0.20, 1.55), 0.045, 0.022, glow, segs=16, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))

    # 4. Backlit tiered riser shelf + 12 opaque Outer-Rim ceramic jugs, hammered brass flasks, enamel bottles & pewter mugs (ZERO glass!)
    b.chamfer_box((0.0, 0.56, 1.15), (1.34, 0.26, 0.12), cut=0.015, mat="mk_gunmetal", bucket="mech")
    b.box((0.0, 0.56, 1.212), (1.26, 0.20, 0.012), "mk_emissive_amber", bucket="raw")
    bottle_specs = [
        (-0.54, 0.56, 1.218, 0.29, 0.036, "mkf_brass_copper"),
        (-0.42, 0.54, 1.218, 0.25, 0.038, "mkf_ceramic_white"),
        (-0.30, 0.58, 1.218, 0.31, 0.034, "mk_accent_paint"),
        (-0.18, 0.55, 1.218, 0.27, 0.040, "mk_accent_red"),
        (-0.04, 0.57, 1.218, 0.30, 0.035, "mkf_ceramic_white"),
        (+0.10, 0.55, 1.218, 0.26, 0.038, "mkf_brass_copper"),
        (+0.24, 0.57, 1.218, 0.32, 0.034, "mk_accent_blue"),
        (+0.38, 0.54, 1.218, 0.28, 0.039, "mkf_ceramic_white"),
        (+0.52, 0.56, 1.218, 0.26, 0.036, "mk_accent_paint"),
        # Casual served stoneware & enamel cantina bottles out on the bar counter!
        (-1.46, 0.28, 1.09, 0.27, 0.036, "mkf_brass_copper"),
        (-1.34, 0.32, 1.09, 0.24, 0.034, "mkf_ceramic_white"),
        (+1.42, 0.26, 1.09, 0.28, 0.037, "mk_accent_red"),
    ]
    for bx, by, bz, bh, br, bmat in bottle_specs:
        b.bar_bottle((bx, by, bz), height=bh, radius=br, mat=bmat)
    # Opaque hammered pewter & brass cantina tankards with glowing rim bands (ZERO translucent glass!)
    for gx, gy in ((-1.18, 0.02), (-0.18, -0.02), (1.16, 0.02), (1.28, 0.08)):
        b.cylinder((gx, gy, 1.145), 0.034, 0.11, "mk_chrome" if gx < 0 else "mkf_brass_copper", segs=14, bucket="smooth", r_top=0.040)
        b.ring((gx, gy, 1.195), 0.041, 0.034, 0.012, "mk_emissive_amber" if gx < 0 else "mk_emissive_cyan", segs=14, bucket="raw")
        b.ring((gx + 0.040, gy, 1.145), 0.024, 0.014, 0.012, "mk_gunmetal", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))

    # 5. 3 sculpted Tier-3 tufted cantina barstools along the front (Y=-0.72, exact 0.76m ergonomic seat top)!
    for sx in (-1.24, 0.0, 1.24):
        t3.add_machined_anchor_flange(
            b, center=(sx, -0.72, 0.0), outer_r=0.22, inner_r=0.075, height=0.056, bolt_count=6, gusset_count=3, palette=pal,
        )
        b.cylinder((sx, -0.72, 0.38), 0.038, 0.68, "mk_chrome", segs=16, bucket="smooth")
        b.ring((sx, -0.72, 0.25), 0.19, 0.17, 0.022, "mkf_brass_copper", segs=20, bucket="smooth")
        for si in range(4):
            a = si * math.pi * 0.5
            b.tube((sx, -0.72, 0.25), (sx + math.cos(a) * 0.18, -0.72 + math.sin(a) * 0.18, 0.25), 0.011, "mk_chrome", segs=8, bucket="smooth")
        # Tier-3 tufted upholstered cantina stool cushion (top at Z=0.76m) + curved lumbar backrest!
        t3.add_tufted_bolster_cushion(
            b, center=(sx, -0.72, 0.715), width=0.40, depth=0.38, thick=0.09, bolster_h=0.016,
            tufts_x=2, tufts_y=2, cushion_mat="fabric", welt_mat="dark", button_mat="brass", palette=pal,
        )
        b.tube((sx - 0.14, -0.88, 0.72), (sx - 0.14, -0.94, 0.94), 0.015, "mk_chrome", segs=8, bucket="smooth")
        b.tube((sx + 0.14, -0.88, 0.72), (sx + 0.14, -0.94, 0.94), 0.015, "mk_chrome", segs=8, bucket="smooth")
        b.contoured_cushion((sx, -0.94, 0.96), 0.42, 0.09, 0.18, bolster_h=0.018, curve_y=0.025, nx=8, ny=6, mat="mk_accent_red", rot=(math.radians(82), 0.0, 0.0))


def build_mkf_padded_booth_table_4m(b: FrontierMicroBuilder) -> None:
    """Tier-3 AAA tufted dining/cantina booth w/ exact Smart-Object seat & table heights, brass lantern, MFD order pad & opaque Nanite optics."""
    pal = _T3_FRONTIER_PALETTE

    # 1. Rear timber & brushed-brass partition divider wall (Z=0..1.38, Y=+0.88) w/ coping rail & architectural rivet battens!
    b.chamfer_box((0.0, 0.88, 0.68), (3.10, 0.16, 1.36), cut=0.03, mat="mkf_weathered_wood", bucket="plate")
    t3.add_architectural_coping_drip_trim(
        b, center=(0.0, 0.88, 1.345), length=3.08, width=0.17, height=0.065, joints=3,
        coping_mat="wood", trim_mat="brass", drip_mat="dark", palette=pal,
    )
    for bx in (-1.34, -0.68, 0.68, 1.34):
        t3.add_rivet_seam_strip(
            b, (bx, 0.80, 0.14), (bx, 0.80, 1.28), width=0.044, thick=0.010, pitch=0.14,
            up=(0.0, -1.0, 0.0), strip_mat="brass", palette=pal,
        )
    # Recessed diner booth table-order MFD terminal & call-server keypad flush on rear partition
    t3.add_recessed_mfd_bezel_screen(
        b, center=(-0.48, 0.80, 1.09), width=0.36, height=0.22, depth=0.045,
        tile="cargo_manifest", hood_depth=0.025, bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_amber", palette=pal,
    )
    t3.add_keypad_access_terminal(
        b, center=(0.48, 0.80, 1.09), width=0.16, height=0.22, depth=0.040,
        housing_mat="gunmetal", scan_mat="emi_amber", palette=pal,
    )

    # Twin facing cozy tufted padded benches (left X=-1.08 facing +X, right X=+1.08 facing -X; canonical seat pan Z=0.480!)
    for sx in (-1.08, 1.08):
        sgn = 1.0 if sx > 0 else -1.0
        # Bevelled steel & wood booth frame plinth w/ recessed HVAC toe-kick louvers & bolted side trim plates!
        b.chamfer_box((sx, 0.02, 0.17), (0.72, 1.62, 0.34), cut=0.03, mat="mk_gunmetal", bucket="plate")
        b.chamfer_box((sx + sgn * 0.30, 0.02, 0.62), (0.14, 1.68, 1.24), cut=0.03, mat="mkf_weathered_wood", bucket="plate")
        t3.add_angled_louver_vent_grille(
            b, center=(sx - sgn * 0.362, 0.02, 0.17), width=0.86, height=0.22, depth=0.032,
            blade_count=5, angle_deg=26.0, rot=(0.0, 0.0, sgn * math.pi * 0.5), palette=pal,
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx + sgn * 0.372, -0.44, 0.62), width=0.46, height=0.34, thick=0.014,
            cols=2, rows=2, rot=(0.0, sgn * math.pi * 0.5, 0.0), plate_mat="gunmetal", bolt_mat="brass", palette=pal,
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx + sgn * 0.372, 0.44, 0.62), width=0.46, height=0.34, thick=0.014,
            cols=2, rows=2, rot=(0.0, sgn * math.pi * 0.5, 0.0), plate_mat="gunmetal", bolt_mat="brass", palette=pal,
        )
        # Sculpted tufted bolster seat cushions (EXACT center Z=0.41, thick=0.14 -> top Z=0.480 canonical seat pan!)
        for sy in (-0.38, 0.38):
            t3.add_tufted_bolster_cushion(
                b, center=(sx - sgn * 0.06, sy, 0.41), width=0.60, depth=0.74, thick=0.14,
                bolster_h=0.022, tufts_x=2, tufts_y=3, cushion_mat="fabric", welt_mat="dark", button_mat="brass", palette=pal,
            )
            # Plush tufted upholstered backrest cushion tilted ergonomically!
            t3.add_tufted_bolster_cushion(
                b, center=(sx + sgn * 0.18, sy, 0.80), width=0.74, depth=0.56, thick=0.14,
                bolster_h=0.028, tufts_x=3, tufts_y=2, rot=(math.radians(80.0), 0.0, sgn * math.pi * 0.5),
                cushion_mat="mkf_canvas_tarp", welt_mat="dark", button_mat="brass", palette=pal,
            )
            # Padded headrest bolster roll + machined brass end ferrules!
            b.cylinder((sx + sgn * 0.20, sy, 1.12), 0.068, 0.72, "mk_upholstery", segs=18, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
            for fy in (-0.36, 0.36):
                b.ring((sx + sgn * 0.20, sy + fy, 1.12), 0.072, 0.048, 0.022, "mkf_brass_copper", segs=16, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))

    # Rear connecting U-booth corner banquette cushion along Y=+0.54 (canonical seat pan top Z=0.480!)
    b.chamfer_box((0.0, 0.54, 0.17), (1.46, 0.56, 0.34), cut=0.03, mat="mk_gunmetal", bucket="plate")
    t3.add_tufted_bolster_cushion(
        b, center=(0.0, 0.50, 0.41), width=1.42, depth=0.54, thick=0.14,
        bolster_h=0.020, tufts_x=4, tufts_y=2, cushion_mat="fabric", welt_mat="dark", button_mat="brass", palette=pal,
    )
    t3.add_tufted_bolster_cushion(
        b, center=(0.0, 0.72, 0.80), width=1.42, depth=0.56, thick=0.14,
        bolster_h=0.024, tufts_x=4, tufts_y=2, rot=(math.radians(80.0), 0.0, 0.0),
        cushion_mat="mkf_canvas_tarp", welt_mat="dark", button_mat="brass", palette=pal,
    )

    # 2. Central pedestal cantina dining table (Z=0..0.760, EXACT canonical ergonomic tabletop height -> 0.28 m clearance over 0.48 m seat!)
    b.chamfer_box((0.0, -0.14, 0.035), (0.64, 0.82, 0.07), cut=0.06, mat="mk_gunmetal", bucket="heavy")
    for py in (-0.34, 0.06):
        t3.add_machined_anchor_flange(b, center=(0.0, py, 0.055), outer_r=0.14, inner_r=0.072, height=0.065, bolt_count=6, gusset_count=3, palette=pal)
        b.cylinder((0.0, py, 0.3775), 0.068, 0.635, "mk_gunmetal", segs=20, bucket="smooth")
        b.ring((0.0, py, 0.38), 0.082, 0.068, 0.036, "mkf_brass_copper", segs=20, bucket="fine")
        for sx_g in (-1.0, 1.0):
            t3.add_gusset_bracket_rib(
                b, center=(sx_g * 0.06, py, 0.686), length=0.26, height=0.20, thick=0.018, flange_w=0.052,
                lightening_holes=1, rot=(math.pi, 0.0, 0.0 if sx_g > 0 else math.pi), palette=pal,
            )
    b.chamfer_box((0.0, -0.14, 0.722), (1.16, 1.18, 0.068), cut=0.08, mat="mkf_weathered_wood", bucket="plate")
    b.chamfer_box((0.0, -0.14, 0.699), (1.18, 1.20, 0.028), cut=0.08, mat="mk_armor_hull", bucket="mech")
    b.box((0.0, -0.14, 0.757), (1.00, 1.02, 0.004), "mkf_brass_copper", bucket="fine")
    b.box((0.0, -0.14, 0.759), (0.96, 0.98, 0.002), "mkf_weathered_wood", bucket="fine")

    # 3. Tabletop storytelling props (resting flush on canonical Z=0.760 tabletop): OPAQUE Fresnel brass lantern, datapad, mugs & amber bottle!
    t3.add_fresnel_strobe_beacon(
        b, center=(0.0, 0.12, 0.760), radius=0.078, height=0.28, guard_posts=4,
        base_mat="brass", cage_mat="gunmetal", reflector_mat="chrome", emitter_mat="emi_warm", palette=pal,
    )
    # Rugged beveled field datapad lying angled on the table displaying crisp orbital starchart!
    b.push_xform(Matrix.Translation(Vector((-0.24, -0.34, 0.772))) @ Matrix.Rotation(math.radians(22.0), 4, "Z"))
    b.chamfer_box((0.0, 0.0, 0.0), (0.28, 0.20, 0.022), cut=0.014, mat="mk_gunmetal", bucket="fine")
    b.atlas_quad((0.0, 0.0, 0.013), 0.23, 0.16, atlas="ui", region="nav_starchart", facing="+Z")
    b.pop_xform()
    # Twin ceramic cantina mugs on wood coasters + bottle on table
    for mx, my in ((0.28, -0.26), (-0.28, 0.02)):
        b.cylinder((mx, my, 0.764), 0.052, 0.008, "mk_gunmetal", segs=16, bucket="fine")
        b.cylinder((mx, my, 0.818), 0.042, 0.11, "mkf_ceramic_white", segs=16, bucket="smooth")
        b.ring((mx + 0.045, my, 0.818), 0.032, 0.020, 0.014, "mkf_ceramic_white", segs=14, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.bar_bottle((0.26, -0.02, 0.760), height=0.25, radius=0.034, mat="mkf_bottle_amber")

    # 4. Warm hooded frontier wall sconce centered on rear partition (Y=0.72, Z=1.18, 100% OPAQUE Fresnel optics — ZERO glass!)
    b.chamfer_box((0.0, 0.79, 1.20), (0.22, 0.05, 0.24), cut=0.02, mat="mkf_brass_copper", bucket="mech")
    t3.add_fresnel_strobe_beacon(
        b, center=(0.0, 0.70, 1.12), radius=0.068, height=0.22, guard_posts=4,
        base_mat="gunmetal", cage_mat="brass", reflector_mat="chrome", emitter_mat="emi_warm", palette=pal,
    )


def build_mkf_crew_bunk_pod_4m(b: FrontierMicroBuilder) -> None:
    """Tier-3 AAA built-in frontier crew sleeping pod w/ sliding rail track, recessed drawers, tufted mattress, bedside MFD & privacy keypad."""
    W, D, H = 2.52, 1.26, 2.20
    pal = _T3_FRONTIER_PALETTE

    # 1. Chamfered composite outer bulkhead sleeping-alcove shell (open front toward -Y, exact Z=0..2.20!)
    #    Under-bunk plinth height = 0.34 m so the 0.18 m tufted mattress top sits at canonical Z=0.520 m!
    b.chamfer_box((0.0, 0.0, 0.17), (W, D, 0.34), cut=0.04, mat="mk_armor_hull", bucket="plate")
    b.box((0.0, D * 0.5 - 0.07, H * 0.5), (W, 0.14, H), "mk_interior_wall", bucket="plate")
    b.chamfer_box((0.0, 0.0, H - 0.12), (W, D, 0.24), cut=0.04, mat="mk_armor_hull", bucket="plate")
    for sx in (-W * 0.5 + 0.11, +W * 0.5 - 0.11):
        b.chamfer_box((sx, 0.0, H * 0.5), (0.22, D, H - 0.08), cut=0.04, mat="mk_armor_hull", bucket="plate")
    # Chamfered dark metallic front portal collar + vertical aerospace rivet seam straps + corner anchor plates!
    b.box((-W * 0.5 + 0.20, -D * 0.5 + 0.04, 1.26), (0.12, 0.10, 1.48), "mk_gunmetal", bucket="mech")
    b.box((+W * 0.5 - 0.20, -D * 0.5 + 0.04, 1.26), (0.12, 0.10, 1.48), "mk_gunmetal", bucket="mech")
    b.box((0.0, -D * 0.5 + 0.04, 1.98), (W - 0.28, 0.10, 0.12), "mk_gunmetal", bucket="mech")
    for sx in (-1.0, 1.0):
        t3.add_rivet_seam_strip(
            b, (sx * (W * 0.5 - 0.10), -D * 0.5 - 0.004, 0.54), (sx * (W * 0.5 - 0.10), -D * 0.5 - 0.004, 1.96),
            width=0.050, thick=0.010, pitch=0.14, up=(0.0, -1.0, 0.0), strip_mat="frame", palette=pal,
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx * (W * 0.5 - 0.10), -D * 0.5 - 0.002, 2.08), width=0.16, height=0.16, thick=0.014,
            cols=2, rows=2, rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", palette=pal,
        )
    # Exterior crew-berth security keycard terminal on left front jamb (-X) at canonical keypad height Z=1.12 m!
    t3.add_keypad_access_terminal(
        b, center=(-W * 0.5 + 0.11, -D * 0.5 - 0.015, 1.12), width=0.15, height=0.24, depth=0.042,
        housing_mat="gunmetal", scan_mat="emi_cyan", palette=pal,
    )

    # 2. 3 Tier-3 pull-out under-bunk crew storage drawers (Z=0.05..0.29) w/ shadow reveals & chrome bar pulls!
    for ix, dx in enumerate((-0.72, 0.0, 0.72)):
        pull_y = -0.08 if ix == 1 else 0.0  # middle drawer cracked open for lived-in detail (exact Y_min=-0.752!)
        b.chamfer_box((dx, -D * 0.5 + 0.02 + pull_y, 0.17), (0.66, 0.08, 0.24), cut=0.016, mat="mk_gunmetal" if ix != 1 else "mk_accent_blue", bucket="mech")
        t3.add_recessed_drawer_pull_front(
            b, center=(dx, -D * 0.5 - 0.020 + pull_y, 0.17), width=0.62, height=0.20, thick=0.026,
            front_mat="accent_blue" if ix == 1 else "gunmetal", pull_mat="chrome", trim_mat="frame", palette=pal,
        )
        b.box((dx + 0.22, -D * 0.5 - 0.036 + pull_y, 0.255), (0.08, 0.012, 0.016), "mk_emissive_cyan", bucket="raw")

    # 3. Sculpted tufted mattress (EXACT top Z=0.520 m!), folded quilted blanket & pillow (top Z=0.620 m canonical)!
    t3.add_tufted_bolster_cushion(
        b, center=(0.0, 0.04, 0.43), width=2.02, depth=0.96, thick=0.18, bolster_h=0.014,
        tufts_x=5, tufts_y=2, cushion_mat="mkf_canvas_cream", welt_mat="gunmetal", button_mat="dark", palette=pal,
    )
    b.contoured_cushion((0.46, 0.03, 0.535), 1.06, 0.98, 0.055, bolster_h=0.016, curve_y=0.014, nx=12, ny=8, mat="mk_accent_blue")
    b.contoured_cushion((0.02, 0.03, 0.548), 0.26, 0.99, 0.050, bolster_h=0.014, curve_y=0.012, nx=8, ny=8, mat="mkf_canvas_tarp")
    b.contoured_cushion((-0.74, 0.08, 0.560), 0.44, 0.68, 0.12, bolster_h=0.018, curve_y=0.018, nx=10, ny=10, mat="mkf_canvas_cream", rot=(0.0, math.radians(14.0), 0.05))

    # 4. Tier-3 overhead sliding privacy shutter track w/ chrome roller rods, brush seals, louvered leaf & flush latch!
    t3.add_sliding_door_track_and_seal(
        b, center=(0.0, -D * 0.5 + 0.09, 1.90), length=W - 0.44, track_w=0.11, track_h=0.068,
        is_overhead=True, palette=pal,
    )
    b.box((0.58, -D * 0.5 + 0.09, 1.24), (0.86, 0.045, 1.30), "mk_gunmetal", bucket="mech")
    t3.add_angled_louver_vent_grille(
        b, center=(0.58, -D * 0.5 + 0.068, 1.24), width=0.76, height=1.18, depth=0.048,
        blade_count=12, angle_deg=26.0, frame_mat="gunmetal", blade_mat="frame", palette=pal,
    )
    t3.add_compression_latch_handle(
        b, center=(0.20, -D * 0.5 + 0.062, 1.24), width=0.10, height=0.18, depth=0.032,
        paddle_mat="brass", palette=pal,
    )

    # 5. Cozy interior lighting & amenities: warm cove strip, braided reading lamp, recessed MFD vitals, toggle panel & HVAC vent!
    b.box((0.0, 0.44, 1.88), (1.88, 0.08, 0.032), "mk_emissive_warm", bucket="raw")
    # Articulated headboard reading lamp (-X head bulkhead) w/ braided gooseneck conduit
    b.cylinder((-1.02, 0.26, 1.32), 0.045, 0.04, "mkf_brass_copper", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    t3.add_braided_hose_loom(
        b, p0=(-1.00, 0.26, 1.32), p1=(-0.88, 0.22, 1.40), p2=(-0.82, 0.16, 1.36), p3=(-0.78, 0.14, 1.26),
        radius=0.010, strands=1, segs=12, ring_segs=8, n_clamps=1, hose_mat="chrome", accent_mat="brass", palette=pal,
    )
    b.cylinder((-0.78, 0.14, 1.23), 0.048, 0.08, "mk_gunmetal", segs=14, bucket="mech", r_top=0.025)
    b.sphere((-0.78, 0.14, 1.19), 0.030, "mk_emissive_warm", u_segs=10, v_segs=8, bucket="raw")
    # Bedside recessed MFD personal vitals/alarm screen (`medbay_bio`) + cabin toggle switch bank!
    t3.add_recessed_mfd_bezel_screen(
        b, center=(-0.54, 0.515, 1.24), width=0.50, height=0.34, depth=0.055,
        tile="medbay_bio", hood_depth=0.032, bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_cyan", palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, center=(0.06, 0.525, 1.24), width=0.32, height=0.22, depth=0.040, cols=4, rows=2,
        panel_mat="ceramic", guard_mat="accent_red", led_mat="emi_green", palette=pal,
    )
    # Recessed overhead climate louver vent, thermal heatsink module, environmental conduit & chrome entry grab handle
    t3.add_angled_louver_vent_grille(
        b, center=(0.34, 0.520, 1.62), width=0.52, height=0.24, depth=0.045,
        blade_count=6, angle_deg=24.0, frame_mat="gunmetal", blade_mat="frame", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, center=(-0.48, 0.525, 1.64), width=0.44, depth=0.075, height=0.22, fin_count=12, palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, center=(0.82, 0.520, 1.38), width=0.22, height=0.20, depth=0.068, glands_bottom=2, glands_side=1, palette=pal,
    )
    t3.add_braided_hose_loom(
        b, p0=(0.82, 0.50, 1.24), p1=(0.86, 0.44, 1.02), p2=(0.94, 0.38, 0.94), p3=(0.98, 0.30, 0.84),
        radius=0.012, strands=2, segs=14, ring_segs=8, n_clamps=2, hose_mat="rubber", braid_mat="gunmetal", palette=pal,
    )
    for sx_p in (-1.0, 1.0):
        for sz_p in (0.36, 1.82):
            t3.add_recessed_hex_bolt_plate(
                b, center=(sx_p * (W * 0.5 - 0.008), 0.0, sz_p), width=0.38, height=0.28, thick=0.014,
                cols=2, rows=2, rot=(0.0, sx_p * math.pi * 0.5, 0.0), plate_mat="gunmetal", bolt_mat="chrome", palette=pal,
            )
    b.tube((-1.16, -D * 0.5 - 0.03, 0.86), (-1.16, -D * 0.5 - 0.03, 1.48), 0.018, "mk_chrome", segs=12, bucket="smooth")
    for gz in (0.86, 1.48):
        b.tube((-1.16, -D * 0.5 + 0.01, gz), (-1.16, -D * 0.5 - 0.03, gz), 0.014, "mk_gunmetal", segs=10, bucket="smooth")


def build_mkf_strapped_cargo_cluster(b: FrontierMicroBuilder) -> None:
    """Detailed multi-piece strapped composite cargo crates, pressurized gas cylinders w/ valve caps & wooden pallet."""
    # 1. Heavy slatted weathered-timber & steel-cornered spaceport shipping pallet (Z=0.0..0.15)
    pw, pd = 1.96, 1.56
    for sx in (-0.86, 0.0, 0.86):
        b.box((sx, 0.0, 0.055), (0.14, pd - 0.04, 0.11), "mkf_weathered_wood", bucket="heavy")
        for sy in (-0.64, 0.64):
            b.box((sx, sy, 0.055), (0.16, 0.18, 0.12), "mk_gunmetal", bucket="mech")
    for iy in range(8):
        py = -pd * 0.5 + 0.10 + iy * ((pd - 0.20) / 7.0)
        b.chamfer_box((0.0, py, 0.132), (pw, 0.155, 0.038), cut=0.008, mat="mkf_weathered_wood", bucket="plate")
    # Recessed pallet tie-down steel D-rings along edges
    for tx in (-0.52, 0.42):
        for sy in (-pd * 0.5 - 0.01, pd * 0.5 + 0.01):
            b.ring((tx, sy, 0.10), 0.035, 0.020, 0.018, "mk_chrome", segs=10, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))

    # 2. Large primary rugged composite cargo crate (left-rear, slightly rotated for organic staging!)
    b.push_xform(Matrix.Translation(Vector((-0.34, 0.06, 0.56))) @ Matrix.Rotation(math.radians(3.5), 4, "Z"))
    cw, cd, ch = 1.12, 0.94, 0.82
    b.chamfer_box((0.0, 0.0, 0.0), (cw, cd, ch), cut=0.055, mat="mk_accent_paint", bucket="plate")
    # Molded structural stiffening ribs & heavy elastomeric corner shock bumpers!
    for rx in (-0.36, 0.0, 0.36):
        b.box((rx, 0.0, 0.0), (0.075, cd + 0.04, ch - 0.12), "mk_gunmetal", bucket="mech")
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                b.chamfer_box((sx * (cw * 0.5 - 0.02), sy * (cd * 0.5 - 0.02), sz * (ch * 0.5 - 0.02)), (0.14, 0.14, 0.14), cut=0.025, mat="mk_steel_dark", bucket="mech")
    # Lid parting seam, twin chrome draw-latches, folding carry handle & crisp cargo signage stencil!
    b.box((0.0, 0.0, ch * 0.5 - 0.12), (cw + 0.02, cd + 0.02, 0.032), "mk_gunmetal", bucket="mech")
    for lx in (-0.28, 0.28):
        b.box((lx, -cd * 0.5 - 0.02, ch * 0.5 - 0.12), (0.075, 0.038, 0.14), "mk_hazard_yellow", bucket="fine")
        b.box((lx, -cd * 0.5 - 0.035, ch * 0.5 - 0.12), (0.04, 0.02, 0.09), "mk_chrome", bucket="fine")
    b.atlas_quad((0.0, -cd * 0.5 - 0.025, -0.02), 0.56, 0.22, atlas="signage", region="mag_lock_deck", facing="-Y")
    b.pop_xform()

    # 3. Medium stacked grey-titanium equipment case perched atop the primary crate (Z=0.97..1.34)!
    b.push_xform(Matrix.Translation(Vector((-0.38, 0.04, 1.145))) @ Matrix.Rotation(math.radians(-6.0), 4, "Z"))
    b.chamfer_box((0.0, 0.0, 0.0), (0.78, 0.58, 0.35), cut=0.035, mat="mk_armor_hull", bucket="plate")
    b.box((0.0, 0.0, 0.08), (0.80, 0.60, 0.026), "mk_gunmetal", bucket="mech")
    for lx in (-0.22, 0.22):
        b.box((lx, -0.30, 0.08), (0.06, 0.028, 0.10), "mk_chrome", bucket="fine")
    b.tube((-0.12, -0.31, -0.04), (0.12, -0.31, -0.04), 0.014, "mk_gunmetal", segs=8, bucket="smooth")
    b.pop_xform()

    # 4. Small front-left ammo/spare-parts footlocker case (Z=0.15..0.50)
    b.push_xform(Matrix.Translation(Vector((-0.32, -0.54, 0.33))) @ Matrix.Rotation(math.radians(4.0), 4, "Z"))
    b.chamfer_box((0.0, 0.0, 0.0), (0.74, 0.36, 0.36), cut=0.025, mat="mk_gunmetal", bucket="plate")
    b.box((0.0, -0.185, 0.08), (0.58, 0.018, 0.055), "mk_hazard_yellow", bucket="fine")
    b.pop_xform()

    # 5. Twin tall pressurized industrial gas cylinders (red & blue) with brass valve trees & protective neck rings!
    for cy_x, cy_y, c_mat in ((0.56, 0.26, "mk_accent_red"), (0.58, -0.26, "mk_accent_blue")):
        b.lathe(
            [(0.18, 0.15), (0.20, 0.18), (0.20, 0.92), (0.16, 1.04), (0.075, 1.12), (0.055, 1.16)],
            center=(cy_x, cy_y, 0.0), segs=22, mat=c_mat, bucket="smooth", closed=False,
        )
        # Protective welded steel collar guard + brass shutoff valve & pressure gauge!
        b.ring((cy_x, cy_y, 1.16), 0.12, 0.095, 0.12, "mk_gunmetal", segs=16, bucket="mech")
        b.cylinder((cy_x, cy_y, 1.22), 0.028, 0.12, "mkf_brass_copper", segs=10, bucket="fine")
        b.cylinder((cy_x, cy_y, 1.29), 0.062, 0.022, "mk_chrome", segs=10, bucket="fine")
        b.pressure_gauge((cy_x - 0.05, cy_y - 0.06, 1.23), rot=(math.pi * 0.5, 0.0, -0.4), radius=0.034, glow_mat="mk_emissive_amber")
        # Rubber shock bands around tank body
        for bz in (0.38, 0.78):
            b.ring((cy_x, cy_y, bz), 0.212, 0.198, 0.042, "mk_steel_dark", segs=22, bucket="fine")

    # 6. Real 3D tensioned yellow nylon ratchet straps + chrome ratchet buckles cinching the whole cargo pallet tight!
    for sx in (-0.54, -0.14):
        strap_pts = [
            Vector((sx, -0.78, 0.11)),
            Vector((sx, -0.74, 0.52)),
            Vector((sx, -0.45, 0.98)),
            Vector((sx, -0.32, 1.335)),
            Vector((sx, +0.34, 1.335)),
            Vector((sx, +0.54, 0.98)),
            Vector((sx, +0.76, 0.11)),
        ]
        # Flat wide strap ribbon via beam segments
        for si in range(len(strap_pts) - 1):
            b.beam(tuple(strap_pts[si]), tuple(strap_pts[si + 1]), 0.052, 0.012, "mk_hazard_yellow", bucket="fine")
        # Chrome mechanical ratchet tensioner buckle on front slope!
        b.chamfer_box((sx, -0.58, 0.74), (0.085, 0.055, 0.14), cut=0.012, mat="mk_chrome", bucket="fine", rot=(0.45, 0.0, 0.0))
    # Horizontal strap cinching the twin pressurized gas cylinders together + Wave 6G Tier-3 cargo hardware!
    pal = _T3_FRONTIER_PALETTE
    b.ring((0.57, 0.0, 0.64), 0.48, 0.46, 0.052, "mk_hazard_yellow", segs=24, bucket="fine")
    for tx in (-0.52, 0.42):
        t3.add_tie_down_d_ring_recess(
            b, center=(tx, -pd * 0.5 + 0.015, 0.09), size=0.11, depth=0.022, ring_r=0.034,
            rot=(math.pi * 0.5, 0.0, 0.0), pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", palette=pal,
        )
    t3.add_compression_latch_handle(
        b, center=(-0.34, -0.41, 0.66), width=0.12, height=0.16, depth=0.028,
        paddle_mat="hazard", housing_mat="gunmetal", palette=pal,
    )
    for cy_x, cy_y in ((0.56, 0.26), (0.58, -0.26)):
        t3.add_rotary_handwheel_valve(
            b, center=(cy_x, cy_y, 1.24), radius=0.058, spokes=4, stem_h=0.055,
            wheel_mat="brass", stem_mat="chrome", palette=pal,
        )
    t3.add_recessed_hex_bolt_plate(
        b, center=(-0.32, -0.715, 0.33), width=0.38, height=0.18, thick=0.012, cols=3, rows=1,
        rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass", palette=pal,
    )
    t3.add_rivet_seam_strip(
        b, (-0.86, -0.77, 0.132), (0.86, -0.77, 0.132), width=0.032, thick=0.008, pitch=0.18,
        up=(0.0, -1.0, 0.0), strip_mat="gunmetal", rivet_mat="chrome", palette=pal,
    )


def build_mkf_tool_workbench_4m(b: FrontierMicroBuilder) -> None:
    """Tier-3 AAA frontier mechanic workbench w/ gusseted steel frame, recessed tool-chest drawers, MFD diag monitor, braided air hose & vice."""
    W, D = 3.16, 1.02
    top_z = 0.92
    pal = _T3_FRONTIER_PALETTE

    # 1. Heavy welded steel A-frame bench chassis w/ machined deck anchor flanges, gusset knees & lower storage shelf (Z=0..0.96)
    for sx in (-W * 0.46, 0.0, W * 0.46):
        for sy in (-D * 0.42, D * 0.42):
            t3.add_machined_anchor_flange(b, center=(sx, sy, 0.0), outer_r=0.088, inner_r=0.044, height=0.052, bolt_count=4, gusset_count=2, palette=pal)
            b.box((sx, sy, top_z * 0.5), (0.08, 0.08, top_z - 0.04), "mk_steel_frame", bucket="mech")
        b.beam((sx, -D * 0.42, 0.24), (sx, D * 0.42, 0.24), 0.055, 0.055, "mk_steel_frame", bucket="mech")
        if sx != 0.0:
            t3.add_gusset_bracket_rib(
                b, center=(sx, -D * 0.36, 0.88), length=0.26, height=0.24, thick=0.020, flange_w=0.056,
                lightening_holes=1, rot=(math.pi, 0.0, math.pi * 0.5), palette=pal,
            )
    b.box((0.0, 0.0, 0.24), (W - 0.20, D - 0.18, 0.045), "mk_gunmetal", bucket="plate")
    # Scarred thick butcher-block weathered hardwood workbench slab (EXACT top_z=0.92!) w/ riveted steel front edge!
    b.chamfer_box((0.0, 0.0, top_z), (W, D, 0.082), cut=0.016, mat="mkf_weathered_wood", bucket="plate")
    b.box((0.0, -D * 0.50, top_z), (W + 0.02, 0.022, 0.075), "mk_gunmetal", bucket="mech")
    t3.add_rivet_seam_strip(
        b, (-W * 0.48, -D * 0.512, top_z), (W * 0.48, -D * 0.512, top_z),
        width=0.050, thick=0.008, pitch=0.14, up=(0.0, -1.0, 0.0), strip_mat="frame", palette=pal,
    )

    # 2. Lockable red-enamel mechanic rolling tool drawer chest tucked under right bay (X=+0.74) w/ Tier-3 recessed drawer fronts!
    b.chamfer_box((0.74, 0.0, 0.56), (1.28, D - 0.14, 0.62), cut=0.022, mat="mk_accent_red", bucket="plate")
    for di in range(4):
        dz = 0.34 + di * 0.145
        t3.add_recessed_drawer_pull_front(
            b, center=(0.74, -D * 0.445, dz), width=1.18, height=0.125, thick=0.028,
            front_mat="accent_red", pull_mat="chrome", trim_mat="gunmetal", palette=pal,
        )
    # Spare parts ammo crate, cooling-fin PSU heatsink & fluid jug sitting on left lower shelf!
    b.chamfer_box((-0.86, 0.02, 0.42), (0.64, 0.48, 0.32), cut=0.025, mat="mk_armor_hull", bucket="plate")
    t3.add_compression_latch_handle(b, center=(-0.86, -0.22, 0.46), width=0.12, height=0.16, depth=0.028, paddle_mat="hazard", palette=pal)
    t3.add_cooling_fin_heatsink_block(b, center=(-0.86, -0.14, 0.72), width=0.42, depth=0.12, height=0.18, fin_count=12, palette=pal)
    b.cylinder((-0.34, -0.08, 0.42), 0.12, 0.32, "mk_hazard_yellow", segs=16, bucket="smooth")

    # 3. Full rear perforated steel pegboard tool rack (Z=0.96..2.06, Y=+0.45) + overhead hood, louvers & power panels!
    b.box((0.0, 0.45, 1.50), (W - 0.06, 0.055, 1.08), "mk_gunmetal", bucket="plate")
    for sx in (-W * 0.46, W * 0.46):
        b.box((sx, 0.44, 1.52), (0.08, 0.10, 1.14), "mk_steel_frame", bucket="mech")
        t3.add_rivet_seam_strip(b, (sx, 0.39, 1.02), (sx, 0.39, 2.00), width=0.048, thick=0.008, pitch=0.14, up=(0.0, -1.0, 0.0), strip_mat="frame", palette=pal)
    # Overhead top shelf, fume-extraction louver & warm LED shop strip light!
    b.chamfer_box((0.0, 0.24, 2.04), (W, 0.48, 0.075), cut=0.02, mat="mk_steel_frame", bucket="mech")
    b.box((0.0, 0.12, 1.995), (W - 0.40, 0.075, 0.024), "mk_emissive_warm", bucket="raw")
    t3.add_angled_louver_vent_grille(
        b, center=(0.48, 0.42, 1.76), width=0.68, height=0.26, depth=0.045, blade_count=6, angle_deg=26.0, palette=pal,
    )
    # Industrial toggle breaker distribution panel + NEMA power junction box + pneumatic shutoff valve & braided air hose!
    t3.add_industrial_toggle_breaker_panel(
        b, center=(0.98, 0.42, 1.72), width=0.38, height=0.24, depth=0.046, cols=5, rows=2, palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, center=(-0.92, 0.40, 1.18), width=0.26, height=0.22, depth=0.085, glands_bottom=3, glands_side=1, palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, center=(1.26, 0.39, 1.24), radius=0.072, spokes=4, stem_h=0.08,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, p0=(1.26, 0.38, 1.18), p1=(1.36, 0.24, 1.04), p2=(1.40, -0.06, 0.98), p3=(1.32, -0.34, 0.96),
        radius=0.013, strands=2, segs=16, ring_segs=8, n_clamps=2, hose_mat="accent_red", braid_mat="rubber", palette=pal,
    )

    # Hung 3D pegboard mechanic tools: 5 graduated chrome wrenches, modular bins & coiled cable!
    for wi in range(5):
        wx = -1.26 + wi * 0.15
        w_len = 0.24 + wi * 0.045
        b.box((wx, 0.405, 1.62), (0.026, 0.012, w_len), "mk_chrome", bucket="fine")
        b.ring((wx, 0.405, 1.62 + w_len * 0.5), 0.032, 0.016, 0.016, "mk_chrome", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((wx, 0.405, 1.62 - w_len * 0.5), 0.028, 0.014, 0.016, "mk_chrome", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    for bi in range(4):
        bx = 0.18 + bi * 0.24
        b.chamfer_box((bx, 0.36, 1.32), (0.19, 0.16, 0.14), cut=0.015, mat="mk_accent_blue" if bi % 2 == 0 else "mk_hazard_yellow", bucket="mech")
    b.helical_coil((1.24, 0.38, 1.64), 0.10, 0.05, 3.5, 0.012, steps_per_turn=14, ring_segs=8, mat="mk_accent_red", rot=(math.pi * 0.5, 0.0, 0.0))

    # 4. Tier-3 recessed MFD diagnostic monitor (`hull_diag`) on articulated arm (X=-0.36)!
    b.push_xform(Matrix.Translation(Vector((-0.36, 0.24, 1.38))) @ Matrix.Rotation(math.radians(12.0), 4, "Z"))
    b.cylinder((0.0, 0.12, -0.22), 0.032, 0.42, "mk_gunmetal", segs=14, bucket="smooth")
    t3.add_recessed_mfd_bezel_screen(
        b, center=(0.0, 0.0, 0.0), width=0.78, height=0.52, depth=0.085,
        tile="hull_diag", hood_depth=0.060, rot=(math.radians(-8.0), 0.0, 0.0),
        bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_cyan", palette=pal,
    )
    b.pop_xform()

    # 5. Bolted cast-iron mechanic bench vice (front-left), articulated swing-arm lamp & disassembled starship thruster!
    vx, vy, vz = -1.16, -0.34, top_z + 0.04
    b.cylinder((vx, vy, vz + 0.03), 0.12, 0.06, "mk_accent_blue", segs=16, bucket="mech")
    b.bolt_circle((vx, vy, vz + 0.062), 0.095, 4, bolt_r=0.009, mat="mk_chrome")
    b.chamfer_box((vx, vy + 0.04, vz + 0.12), (0.18, 0.16, 0.14), cut=0.016, mat="mk_accent_blue", bucket="mech")
    b.chamfer_box((vx, vy - 0.10, vz + 0.12), (0.18, 0.08, 0.14), cut=0.014, mat="mk_accent_blue", bucket="mech")
    b.box((vx, vy - 0.05, vz + 0.18), (0.19, 0.025, 0.04), "mk_chrome", bucket="fine")
    b.cylinder((vx, vy - 0.17, vz + 0.10), 0.022, 0.14, "mk_chrome", segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.tube((vx - 0.14, vy - 0.22, vz + 0.10), (vx + 0.14, vy - 0.22, vz + 0.10), 0.010, "mk_chrome", segs=10, bucket="smooth")

    b.cylinder((-1.36, 0.18, top_z + 0.06), 0.075, 0.04, "mk_gunmetal", segs=16, bucket="mech")
    b.tube((-1.36, 0.18, top_z + 0.08), (-1.42, 0.12, top_z + 0.46), 0.014, "mk_chrome", segs=10, bucket="smooth")
    b.tube((-1.42, 0.12, top_z + 0.46), (-1.12, -0.06, top_z + 0.62), 0.014, "mk_chrome", segs=10, bucket="smooth")
    b.lathe([(0.02, 0.08), (0.09, 0.02), (0.13, -0.04)], center=(-1.06, -0.08, top_z + 0.56), segs=18, mat="mk_accent_paint", bucket="smooth", closed=False, rot=(0.25, -0.25, 0.0))
    b.sphere((-1.06, -0.08, top_z + 0.54), 0.036, "mk_emissive_warm", u_segs=12, v_segs=8, bucket="raw")

    b.lathe(
        [(0.18, 0.0), (0.20, 0.04), (0.13, 0.16), (0.11, 0.26), (0.15, 0.34), (0.14, 0.36)],
        center=(0.68, -0.04, top_z + 0.042), segs=24, mat="mk_chrome", bucket="smooth", closed=False,
    )
    b.ring((0.68, -0.04, top_z + 0.22), 0.165, 0.125, 0.045, "mkf_brass_copper", segs=20, bucket="mech")
    b.helical_coil((1.12, -0.10, top_z + 0.12), 0.085, 0.14, 4.0, 0.014, steps_per_turn=14, ring_segs=8, mat="mkf_brass_copper")
    b.cylinder((0.24, -0.22, top_z + 0.11), 0.048, 0.14, "mk_accent_red", segs=16, bucket="smooth", r_top=0.018)


def build_mkf_cable_reel_and_hoses(b: FrontierMicroBuilder) -> None:
    """Industrial steel power-cable drum wound w/ heavy Bezier/helical cable coils + coiled fuel hoses & coupler nozzle."""
    # 1. Welded tubular steel rolling A-frame cable-reel stand (left side X=-0.34, Z=0.0..1.28)
    rx, ry, rz = -0.32, 0.06, 0.64
    # Base skid rails + 4 heavy caster feet
    for sx in (-0.36, 0.36):
        b.tube((rx + sx, ry - 0.52, 0.06), (rx + sx, ry + 0.52, 0.06), 0.030, "mk_steel_frame", segs=12, bucket="smooth")
        b.tube((rx + sx, ry - 0.44, 0.06), (rx + sx, ry, rz), 0.028, "mk_steel_frame", segs=12, bucket="smooth")
        b.tube((rx + sx, ry + 0.44, 0.06), (rx + sx, ry, rz), 0.028, "mk_steel_frame", segs=12, bucket="smooth")
        b.cylinder((rx + sx, ry, rz), 0.075, 0.065, "mk_gunmetal", segs=14, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        for sy in (-0.48, 0.48):
            b.chamfer_box((rx + sx, ry + sy, 0.028), (0.12, 0.14, 0.056), cut=0.015, mat="mk_gunmetal", bucket="mech")
    b.tube((rx - 0.36, ry - 0.48, 0.06), (rx + 0.36, ry - 0.48, 0.06), 0.026, "mk_steel_frame", segs=10, bucket="smooth")
    b.tube((rx - 0.36, ry + 0.48, 0.06), (rx + 0.36, ry + 0.48, 0.06), 0.026, "mk_steel_frame", segs=10, bucket="smooth")

    # Central horizontal steel axle + flanged yellow/orange industrial drum cheeks with radial ribs & hand crank!
    b.cylinder((rx, ry, rz), 0.048, 0.92, "mk_chrome", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for sx in (-0.28, 0.28):
        b.ring((rx + sx, ry, rz), 0.54, 0.14, 0.036, "mk_accent_paint", segs=28, bucket="plate", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((rx + sx, ry, rz), 0.56, 0.51, 0.052, "mk_gunmetal", segs=28, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        for si in range(6):
            a = si * math.pi / 3.0
            b.beam(
                (rx + sx, ry + math.cos(a) * 0.14, rz + math.sin(a) * 0.14),
                (rx + sx, ry + math.cos(a) * 0.52, rz + math.sin(a) * 0.52),
                0.045, 0.042, "mk_gunmetal", bucket="mech",
            )
    # Folding hand-rewind crank handle on right flange
    b.tube((rx + 0.42, ry, rz), (rx + 0.42, ry - 0.26, rz + 0.18), 0.020, "mk_chrome", segs=10, bucket="smooth")
    b.cylinder((rx + 0.50, ry - 0.26, rz + 0.18), 0.026, 0.14, "mk_upholstery", segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))

    # Multi-layer tightly wound 3D helical heavy armored power cable wrapped onto the drum!
    b.cylinder((rx, ry, rz), 0.22, 0.54, "mk_steel_dark", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.helical_coil((rx, ry, rz), 0.28, 0.48, 9.5, 0.028, steps_per_turn=20, ring_segs=8, mat="mk_upholstery", rot=(0.0, math.pi * 0.5, 0.0))
    b.helical_coil((rx, ry, rz), 0.34, 0.46, 8.5, 0.028, steps_per_turn=20, ring_segs=8, mat="mk_upholstery", rot=(0.0, math.pi * 0.5, 0.0))
    b.helical_coil((rx, ry, rz), 0.40, 0.42, 7.5, 0.028, steps_per_turn=20, ring_segs=8, mat="mk_hazard_yellow", rot=(0.0, math.pi * 0.5, 0.0))

    # Loose heavy armored power cable tail draping off the drum onto the deck & ending in a machined multipin coupler plug!
    b.bezier_hose(
        (rx + 0.18, ry - 0.40, rz - 0.08), (rx + 0.24, ry - 0.62, 0.24),
        (rx + 0.04, ry - 0.66, 0.04), (rx - 0.22, ry - 0.64, 0.045),
        radius=0.028, segs=18, ring_segs=10, mat="mk_upholstery", clamp_mat="mkf_brass_copper", n_clamps=1,
    )
    b.cylinder((rx - 0.30, ry - 0.64, 0.052), 0.052, 0.18, "mkf_brass_copper", segs=14, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((rx - 0.41, ry - 0.64, 0.052), 0.036, 0.05, "mk_chrome", segs=12, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # 2. Tidy double-stack coiled flexible red fuel-transfer hose beside the reel (X=+0.54, Y=-0.12) w/ brass coupler nozzle!
    hx, hy = 0.52, -0.14
    b.helical_coil((hx, hy, 0.12), 0.28, 0.18, 3.6, 0.026, steps_per_turn=22, ring_segs=10, mat="mk_accent_red")
    b.helical_coil((hx + 0.02, hy + 0.02, 0.14), 0.21, 0.14, 2.8, 0.024, steps_per_turn=20, ring_segs=8, mat="mk_upholstery")
    # Loose hose leader rising to an angled brass quick-disconnect fuel coupler nozzle resting atop the coil!
    b.bezier_hose(
        (hx + 0.24, hy - 0.12, 0.22), (hx + 0.28, hy - 0.34, 0.30),
        (hx + 0.12, hy - 0.42, 0.14), (hx - 0.06, hy - 0.38, 0.08),
        radius=0.025, segs=16, ring_segs=10, mat="mk_accent_red", clamp_mat="mk_chrome", n_clamps=1,
    )
    # Machined brass camlock fueling nozzle with trigger guard, shutoff lever & Wave 6G Tier-3 industrial reel hardware!
    pal = _T3_FRONTIER_PALETTE
    b.cylinder((hx - 0.14, hy - 0.36, 0.085), 0.044, 0.16, "mkf_brass_copper", segs=14, bucket="mech", rot=(0.0, math.pi * 0.5, 0.2))
    b.cylinder((hx - 0.26, hy - 0.33, 0.095), 0.020, 0.16, "mk_chrome", segs=12, bucket="smooth", rot=(0.0, math.pi * 0.46, 0.2))
    b.box((hx - 0.14, hy - 0.36, 0.145), (0.14, 0.018, 0.032), "mk_gunmetal", bucket="fine", rot=(0.0, 0.0, 0.2))
    t3.add_cable_gland_junction_box(
        b, center=(rx - 0.36, ry - 0.24, 0.34), width=0.18, height=0.20, depth=0.070, glands_bottom=2, glands_side=1,
        rot=(0.0, 0.0, -math.pi * 0.5), palette=pal,
    )
    t3.add_braided_hose_loom(
        b, p0=(rx - 0.36, ry - 0.24, 0.22), p1=(rx - 0.30, ry - 0.42, 0.16),
        p2=(rx - 0.18, ry - 0.48, 0.10), p3=(rx - 0.04, ry - 0.48, 0.07),
        radius=0.014, strands=2, segs=12, ring_segs=8, n_clamps=1,
        hose_mat="rubber", clamp_mat="brass", accent_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, center=(rx - 0.40, ry, rz), radius=0.095, spokes=4, stem_h=0.06,
        rot=(0.0, -math.pi * 0.5, 0.0), wheel_mat="accent_red", stem_mat="chrome", palette=pal,
    )
    for sx_p in (-0.36, 0.36):
        t3.add_recessed_hex_bolt_plate(
            b, center=(rx + sx_p, ry - 0.48, 0.056), width=0.11, height=0.12, thick=0.010, cols=2, rows=2,
            plate_mat="gunmetal", bolt_mat="chrome", palette=pal,
        )


def build_mkf_water_cistern_pod(b: FrontierMicroBuilder) -> None:
    """Banded weathered titanium/composite domestic water tank on braced steel legs w/ drip spigot, sight-glass & solar pump."""
    # 1. 4 heavy splayed & cross-braced structural steel support legs (Z=0.0..0.92) w/ bolted footpads
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(a), math.sin(a)
        b.chamfer_box((ca * 0.78, sa * 0.78, 0.04), (0.26, 0.26, 0.08), cut=0.035, mat="mk_gunmetal", bucket="heavy", rot=(0.0, 0.0, a))
        b.bolt_circle((ca * 0.78, sa * 0.78, 0.085), 0.09, 4, bolt_r=0.011, mat="mk_chrome")
        b.ibeam((ca * 0.78, sa * 0.78, 0.06), (ca * 0.68, sa * 0.68, 1.04), depth=0.09, flange_w=0.08, web_t=0.024, flange_t=0.024, mat="mk_steel_frame", bucket="mech")
        # Cross-bracing X-struts connecting adjacent legs!
        na = a + math.pi * 0.5
        nca, nsa = math.cos(na), math.sin(na)
        b.tube((ca * 0.76, sa * 0.76, 0.18), (nca * 0.70, nsa * 0.70, 0.84), 0.018, "mk_gunmetal", segs=8, bucket="smooth")
        b.tube((ca * 0.70, sa * 0.70, 0.84), (nca * 0.76, nsa * 0.76, 0.18), 0.018, "mk_gunmetal", segs=8, bucket="smooth")
    b.ring((0.0, 0.0, 0.88), 0.76, 0.64, 0.09, "mk_steel_frame", segs=24, bucket="mech")

    # 2. Ribbed & banded vertical cylindrical weathered titanium/composite water cistern tank (Z=0.72..2.42)!
    b.lathe(
        [(0.04, 0.68), (0.42, 0.74), (0.66, 0.88), (0.72, 1.02), (0.72, 2.16), (0.64, 2.30), (0.36, 2.40), (0.04, 2.44)],
        center=(0.0, 0.0, 0.0), segs=28, mat="mk_armor_hull", bucket="smooth", closed=False,
    )
    # 4 heavy bolted structural hoop tension bands wrapping the cistern barrel!
    for hz in (1.06, 1.42, 1.78, 2.12):
        b.ring((0.0, 0.0, hz), 0.755, 0.715, 0.068, "mk_gunmetal", segs=28, bucket="mech")
        b.chamfer_box((0.75, 0.0, hz), (0.08, 0.12, 0.08), cut=0.014, mat="mk_steel_frame", bucket="fine")
        b.hex_bolt((0.795, 0.0, hz), rot=(0.0, math.pi * 0.5, 0.0), radius=0.016, mat="mk_chrome")

    # 3. Slotted opaque brass water-level float-gauge column + lower brass drip spigot & Tier-3 shutoff valve (ZERO glass!)
    pal = _T3_FRONTIER_PALETTE
    b.cylinder((0.0, -0.78, 1.46), 0.024, 0.76, "mk_emissive_cyan", segs=14, bucket="raw")
    for s_ang in (-0.75, 0.75, math.pi):
        b.tube(
            (math.sin(s_ang) * 0.038, -0.78 - math.cos(s_ang) * 0.038, 1.06),
            (math.sin(s_ang) * 0.038, -0.78 - math.cos(s_ang) * 0.038, 2.08),
            0.008, "mk_chrome", segs=8, bucket="smooth",
        )
    for gz in (1.08, 1.32, 1.56, 1.80, 2.04):
        b.ring((0.0, -0.78, gz), 0.048, 0.034, 0.024, "mkf_brass_copper", segs=14, bucket="fine")
        b.tube((0.0, -0.78, gz), (0.0, -0.71, gz), 0.016, "mkf_brass_copper", segs=8, bucket="smooth")
    # Lower domestic gravity-fed brass drip spigot, Tier-3 rotary handwheel valve & pressure gauge!
    b.tube((0.0, -0.32, 0.74), (0.0, -0.82, 0.74), 0.034, "mkf_brass_copper", segs=12, bucket="smooth")
    b.tube((0.0, -0.82, 0.74), (0.0, -0.88, 0.62), 0.026, "mkf_brass_copper", segs=12, bucket="smooth")
    t3.add_rotary_handwheel_valve(
        b, center=(0.0, -0.68, 0.84), radius=0.095, spokes=5, stem_h=0.08,
        wheel_mat="accent_red", stem_mat="brass", palette=pal,
    )
    b.pressure_gauge((0.28, -0.75, 1.24), rot=(math.pi * 0.5, 0.0, 0.35), radius=0.048, glow_mat="mk_emissive_cyan")

    # 4. Side welded steel maintenance ladder climbing up -X flank + domed inspection hatch!
    for ly in (-0.20, 0.20):
        b.tube((-0.82, ly, 0.04), (-0.82, ly, 2.34), 0.018, "mk_steel_frame", segs=10, bucket="smooth")
    for ri in range(8):
        rz = 0.24 + ri * 0.28
        b.tube((-0.82, -0.20, rz), (-0.82, 0.20, rz), 0.014, "mk_chrome", segs=8, bucket="smooth")
    b.cylinder((-0.24, 0.24, 2.40), 0.20, 0.10, "mk_gunmetal", segs=16, bucket="mech")
    b.bolt_circle((-0.24, 0.24, 2.455), 0.16, 6, bolt_r=0.011, mat="mk_chrome")

    # 5. Compact tilted rooftop solar-powered booster pump, Tier-3 braided intake loom, leg flanges & pump controller!
    b.cylinder((0.24, -0.14, 2.46), 0.11, 0.18, "mk_accent_blue", segs=14, bucket="mech")
    b.cylinder((0.24, -0.14, 2.60), 0.032, 0.14, "mk_gunmetal", segs=10, bucket="smooth")
    b.push_xform(Matrix.Translation(Vector((0.24, -0.14, 2.68))) @ Matrix.Rotation(math.radians(24), 4, "X"))
    b.chamfer_box((0.0, 0.0, 0.0), (0.68, 0.48, 0.038), cut=0.015, mat="mk_armor_hull", bucket="mech")
    b.box((0.0, 0.0, 0.022), (0.60, 0.40, 0.012), "mkf_solar_cell", bucket="fine")
    b.pop_xform()
    t3.add_braided_hose_loom(
        b, p0=(0.24, -0.24, 2.46), p1=(0.48, -0.44, 2.52), p2=(0.70, -0.42, 2.26), p3=(0.66, -0.34, 1.98),
        radius=0.020, strands=2, segs=14, ring_segs=10, n_clamps=2,
        hose_mat="brass", clamp_mat="gunmetal", accent_mat="chrome", palette=pal,
    )
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(a), math.sin(a)
        t3.add_machined_anchor_flange(
            b, center=(ca * 0.78, sa * 0.78, 0.0), outer_r=0.14, inner_r=0.065, height=0.078, bolt_count=4, gusset_count=2, palette=pal,
        )
    t3.add_cable_gland_junction_box(
        b, center=(0.48, -0.58, 1.60), width=0.22, height=0.24, depth=0.070, glands_bottom=2, glands_side=1,
        rot=(0.0, 0.0, 0.68), palette=pal,
    )
    t3.add_recessed_hex_bolt_plate(
        b, center=(0.0, 0.725, 1.60), width=0.36, height=0.28, thick=0.014, cols=2, rows=2,
        rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass", palette=pal,
    )


def build_mkf_holo_bounty_jukebox(b: FrontierMicroBuilder) -> None:
    """Tier-3 AAA retro-futuristic Outer-Rim jukebox/bounty terminal w/ recessed MFD, holo emitter lens, acoustic louver & amplifier heatsink (ZERO glass!)."""
    pal = _T3_FRONTIER_PALETTE

    # 1. Heavy sculpted stepped pedestal base with glowing cyan floor trim & bolted anchor plates (Z=0.0..0.24)
    b.chamfer_box((0.0, 0.0, 0.07), (1.18, 0.80, 0.14), cut=0.08, mat="mk_steel_dark", bucket="heavy")
    b.box((0.0, -0.39, 0.09), (0.98, 0.024, 0.028), "mk_emissive_cyan", bucket="raw")
    b.chamfer_box((0.0, 0.02, 0.18), (1.10, 0.74, 0.10), cut=0.06, mat="mk_chrome", bucket="plate")
    for sx in (-0.48, 0.48):
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx, -0.34, 0.14), width=0.18, height=0.12, thick=0.014, cols=2, rows=1,
            plate_mat="gunmetal", bolt_mat="chrome", palette=pal,
        )

    # 2. Iconic arched retro-futuristic cabinet hull (red sculpted side cheeks + Art-Deco speed fins + rivet trim)!
    arch_pts = [
        (-0.52, 0.22), (0.52, 0.22), (0.56, 0.92), (0.54, 1.56),
        (0.46, 1.84), (0.30, 2.04), (0.0, 2.12), (-0.30, 2.04),
        (-0.46, 1.84), (-0.54, 1.56), (-0.56, 0.92),
    ]
    b.extrude_poly(arch_pts, 0.64, axis="Y", center=(0.0, 0.04, 0.0), mat="mk_gunmetal", bucket="plate")
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 0.54, 0.02, 0.98), (0.14, 0.70, 1.46), cut=0.05, mat="mk_accent_red", bucket="plate")
        for fi in range(3):
            fy = -0.22 + fi * 0.22
            b.box((sx * 0.62, fy, 0.98), (0.028, 0.032, 1.32), "mk_chrome", bucket="mech")
        t3.add_rivet_seam_strip(
            b, (sx * 0.61, 0.02, 0.30), (sx * 0.61, 0.02, 1.66), width=0.048, thick=0.010, pitch=0.13,
            up=(sx, 0.0, 0.0), strip_mat="brass", palette=pal,
        )

    # 3. Glowing curved outer neon arch light-tubes (amber outer arch + magenta inner rib + chrome collar bands!)
    outer_arch = []
    inner_arch = []
    for i in range(25):
        t = i / 24.0
        if t < 0.30:
            u = t / 0.30
            x, z = -0.51, 0.30 + u * 1.24
        elif t <= 0.70:
            u = (t - 0.30) / 0.40
            a = math.pi * (1.0 - u)
            x, z = math.cos(a) * 0.51, 1.54 + math.sin(a) * 0.54
        else:
            u = (t - 0.70) / 0.30
            x, z = +0.51, 1.54 - u * 1.24
        outer_arch.append(Vector((x, -0.31, z)))
        inner_arch.append(Vector((x * 0.87, -0.30, z - 0.04 if z > 1.54 else z)))
    b.sweep_polyline(outer_arch, radius=0.030, ring_segs=14, mat="mk_emissive_amber", bucket="raw")
    b.sweep_polyline(inner_arch, radius=0.018, ring_segs=12, mat="mkf_emissive_magenta", bucket="raw")
    for idx in (3, 7, 12, 17, 21):
        p = outer_arch[idx]
        b.sphere(tuple(p), 0.044, "mk_chrome", u_segs=14, v_segs=10, bucket="mech")

    # 4. Tier-3 recessed MFD display bezel (`subspace_comms`, 100% opaque — ZERO glass!) + holo-emitter & marquee!
    t3.add_recessed_mfd_bezel_screen(
        b, center=(0.0, -0.285, 1.38), width=0.80, height=0.64, depth=0.075,
        tile="subspace_comms", hood_depth=0.048, bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_amber", palette=pal,
    )
    b.atlas_quad((0.0, -0.312, 1.84), 0.54, 0.18, atlas="signage", region="sector_07_transit", facing="-Y")
    # Miniature holographic track-visualizer emitter turret perched on upper arch brow
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, -0.31, 1.71), radius=0.056, height=0.042,
        rot=(math.pi * 0.5, 0.0, 0.0), housing_mat="brass", ring_mat="chrome", emitter_mat="emi_cyan", palette=pal,
    )

    # 5. Tactile slanted selector button deck (Z=0.92..1.04) w/ keypad terminal, backlit track keys & brass credit slot!
    b.chamfer_box((0.0, -0.34, 0.96), (0.84, 0.18, 0.12), cut=0.025, mat="mk_armor_hull", bucket="mech", rot=(math.radians(26.0), 0.0, 0.0))
    for bi in range(6):
        bx = -0.34 + bi * 0.085
        col = "mk_emissive_cyan" if bi % 2 == 0 else "mk_emissive_amber"
        b.box((bx, -0.40, 0.995), (0.052, 0.038, 0.028), col, bucket="raw", rot=(math.radians(26.0), 0.0, 0.0))
    t3.add_keypad_access_terminal(
        b, center=(0.24, -0.39, 0.985), width=0.14, height=0.18, depth=0.036,
        rot=(math.radians(26.0), 0.0, 0.0), housing_mat="brass", scan_mat="emi_amber", palette=pal,
    )

    # 6. Lower sculpted Tier-3 acoustic speaker louver grille (Z=0.28..0.86) + twin bass ports + Art-Deco medallion!
    b.box((0.0, -0.28, 0.56), (0.76, 0.04, 0.54), "mk_steel_dark", bucket="mech")
    b.box((0.0, -0.295, 0.56), (0.68, 0.015, 0.44), "mk_emissive_amber", bucket="raw")
    t3.add_angled_louver_vent_grille(
        b, center=(0.0, -0.312, 0.56), width=0.74, height=0.52, depth=0.054,
        blade_count=9, angle_deg=22.0, frame_mat="gunmetal", blade_mat="chrome", plenum_mat="dark", palette=pal,
    )
    b.chamfer_box((0.0, -0.348, 0.56), (0.095, 0.042, 0.54), cut=0.02, mat="mkf_brass_copper", bucket="mech")
    b.cylinder((0.0, -0.372, 0.56), 0.062, 0.024, "mk_emissive_cyan", segs=18, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    for bx in (-0.24, 0.24):
        b.ring((bx, -0.342, 0.38), 0.064, 0.042, 0.024, "mkf_brass_copper", segs=18, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))

    # 7. Rear audio amplifier cooling-fin heatsink, power junction box & service panel hinges (Y<=0.40)!
    t3.add_cooling_fin_heatsink_block(
        b, center=(0.0, 0.34, 1.24), width=0.62, depth=0.095, height=0.42, fin_count=14,
        rot=(0.0, 0.0, math.pi), palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, center=(0.0, 0.345, 0.56), width=0.30, height=0.24, depth=0.085, glands_bottom=3, glands_side=0,
        rot=(0.0, 0.0, math.pi), palette=pal,
    )
    for hz in (0.64, 1.38):
        t3.add_hinge_knuckle_pin(
            b, center=(-0.48, 0.35, hz), length=0.22, leaf_w=0.065, leaf_t=0.012, knuckle_r=0.016,
            knuckles=5, rot=(0.0, 0.0, math.pi), palette=pal,
        )


# ===========================================================================
# CANONICAL 30-PART FRONTIER / CIVIC / ORGANIC EXPANSION CATALOG
# ===========================================================================
MICRO_KIT_FRONTIER_CATALOG: list[dict[str, Any]] = [
    # 1. Frontier & Salvage Architectural Micro-Parts (10)
    {"id": "mkf_adobe_arch_rib_4m",       "category": "1_frontier_salvage", "builder": build_mkf_adobe_arch_rib_4m,       "dims": (4.00, 1.10, 3.60), "pivot": "base_center", "desc": "SubD sculpted hand-plastered adobe arch w/ salvaged titanium ribs & wall lantern"},
    {"id": "mkf_salvage_nacelle_shell_4m","category": "1_frontier_salvage", "builder": build_mkf_salvage_nacelle_shell_4m,"dims": (4.00, 2.56, 2.25), "pivot": "base_center", "desc": "Curved weathered starship engine cowling & heat-shield vault on timber cradle"},
    {"id": "mkf_catenary_awning_4m",      "category": "1_frontier_salvage", "builder": build_mkf_catenary_awning_4m,      "dims": (4.10, 2.75, 2.86), "pivot": "base_center", "desc": "Hyperbolic catenary draped woven canvas canopy w/ grommets, lashed spars & lights"},
    {"id": "mkf_corrugated_patch_4m",     "category": "1_frontier_salvage", "builder": build_mkf_corrugated_patch_4m,     "dims": (4.00, 0.34, 3.20), "pivot": "base_center", "desc": "3D sinusoidal dented rusted corrugated iron shanty wall w/ frame & junction box"},
    {"id": "mkf_shutter_window_4m",       "category": "1_frontier_salvage", "builder": build_mkf_shutter_window_4m,       "dims": (4.00, 0.88, 2.40), "pivot": "base_center", "desc": "Deep recessed louvered metal storm-shutter window w/ exterior AC condenser & hose"},
    {"id": "mkf_stone_step_riser_4m",     "category": "1_frontier_salvage", "builder": build_mkf_stone_step_riser_4m,     "dims": (4.00, 2.12, 2.18), "pivot": "base_center", "desc": "Sculpted chipped cyclopean sandstone steps w/ rusted-pipe rails & step lanterns"},
    {"id": "mkf_skywalk_timber_steel_4m", "category": "1_frontier_salvage", "builder": build_mkf_skywalk_timber_steel_4m, "dims": (4.00, 1.82, 1.52), "pivot": "base_center", "desc": "Hybrid elevated walkway w/ steel trusses, bevelled timber slats & cable railings"},
    {"id": "mkf_atmo_condenser_fin_unit", "category": "1_frontier_salvage", "builder": build_mkf_atmo_condenser_fin_unit, "dims": (1.56, 1.56, 3.26), "pivot": "base_center", "desc": "Atmospheric moisture-vaporator cooling-fin stack w/ copper coils, gauges & tripod"},
    {"id": "mkf_solar_wing_panel_4m",     "category": "1_frontier_salvage", "builder": build_mkf_solar_wing_panel_4m,     "dims": (4.00, 1.94, 2.48), "pivot": "base_center", "desc": "Articulated cantilevered photovoltaic wing on hydraulic tilt yoke w/ DC leads"},
    {"id": "mkf_biodome_hex_rib_4m",      "category": "1_frontier_salvage", "builder": build_mkf_biodome_hex_rib_4m,      "dims": (4.00, 2.08, 3.68), "pivot": "base_center", "desc": "Curved geodesic hexagonal titanium-and-glass bio-dome arch w/ misters & grow-LED"},

    # 2. Sleek Core-Civic & Urban Streetscape Micro-Parts (10)
    {"id": "mkf_ceramic_aero_fin_4m",     "category": "2_core_civic",       "builder": build_mkf_ceramic_aero_fin_4m,     "dims": (0.76, 1.62, 4.00), "pivot": "base_center", "desc": "Swept sculpted pearl-ceramic & brushed-titanium facade fin w/ recessed cyan edge"},
    {"id": "mkf_curved_glass_bay_4m",     "category": "2_core_civic",       "builder": build_mkf_curved_glass_bay_4m,     "dims": (4.00, 1.38, 3.38), "pivot": "base_center", "desc": "Sweeping curved panoramic civic storefront glazing bay w/ mullions & bench sill"},
    {"id": "mkf_neon_blade_sign_unit",    "category": "2_core_civic",       "builder": build_mkf_neon_blade_sign_unit,    "dims": (0.50, 1.92, 2.44), "pivot": "wall_mount",  "desc": "Double-sided cantilevered street blade sign with raised copper lettering w/ neon tubes"},
    {"id": "mkf_street_kiosk_counter_4m", "category": "2_core_civic",       "builder": build_mkf_street_kiosk_counter_4m, "dims": (4.14, 2.18, 2.86), "pivot": "base_center", "desc": "Urban/bazaar street vendor kiosk w/ canopy, UI menu screens, stools & steam vent"},
    {"id": "mkf_civic_planter_bench_4m",  "category": "2_core_civic",       "builder": build_mkf_civic_planter_bench_4m,  "dims": (4.00, 1.72, 1.18), "pivot": "base_center", "desc": "Sculpted curved stone-and-titanium plaza bench w/ botanical planter & warm LED"},
    {"id": "mkf_transit_totem_holo",      "category": "2_core_civic",       "builder": build_mkf_transit_totem_holo,      "dims": (1.24, 0.62, 3.26), "pivot": "base_center", "desc": "Sleek urban wayfinding transit monolith w/ departures UI atlas & beacon crown"},
    {"id": "mkf_street_lamp_arch_4m",     "category": "2_core_civic",       "builder": build_mkf_street_lamp_arch_4m,     "dims": (0.86, 2.24, 4.18), "pivot": "base_center", "desc": "Curved cantilevered civic streetlamp mast w/ dual LED lens pods & dome camera"},
    {"id": "mkf_storm_drain_curb_4m",     "category": "2_core_civic",       "builder": build_mkf_storm_drain_curb_4m,     "dims": (4.00, 1.46, 0.96), "pivot": "base_center", "desc": "Urban sidewalk curb w/ 3D cast-iron storm-drain grate, tactile tiles & bollards"},
    {"id": "mkf_glass_balustrade_4m",     "category": "2_core_civic",       "builder": build_mkf_glass_balustrade_4m,     "dims": (4.02, 0.22, 1.18), "pivot": "base_center", "desc": "Frameless tempered architectural glass railing in titanium shoes w/ handrail LED"},
    {"id": "mkf_awning_membrane_civic_4m","category": "2_core_civic",       "builder": build_mkf_awning_membrane_civic_4m,"dims": (4.14, 2.28, 3.36), "pivot": "base_center", "desc": "Sleek tensioned curved white PTFE hyperbolic shade-sail wing on titanium masts"},

    # 3. Lived-In Clutter, Furniture & Sculpted Organic Foliage Micro-Parts (10)
    {"id": "mkf_sculpted_planter_tree",   "category": "3_lived_in_organic", "builder": build_mkf_sculpted_planter_tree,   "dims": (1.96, 1.96, 3.16), "pivot": "base_center", "desc": "High-poly multi-branch ornamental bonsai plaza tree w/ ~265 curved 3D leaves"},
    {"id": "mkf_aeroponic_foliage_cluster","category":"3_lived_in_organic", "builder": build_mkf_aeroponic_foliage_cluster,"dims": (1.50, 1.50, 1.46), "pivot": "base_center", "desc": "Lush tiered curved-leaf hydroponic crop cluster inside stainless misting halo"},
    {"id": "mkf_cantina_bar_module_4m",   "category": "3_lived_in_organic", "builder": build_mkf_cantina_bar_module_4m,   "dims": (4.08, 1.72, 1.72), "pivot": "base_center", "desc": "Weathered cantina bar counter w/ brass footrail, twin tap towers, bottles & stools"},
    {"id": "mkf_padded_booth_table_4m",   "category": "3_lived_in_organic", "builder": build_mkf_padded_booth_table_4m,   "dims": (3.10, 1.92, 1.42), "pivot": "base_center", "desc": "Cozy curved upholstered dining booth w/ table, lantern, UI datapad & wall sconce"},
    {"id": "mkf_crew_bunk_pod_4m",        "category": "3_lived_in_organic", "builder": build_mkf_crew_bunk_pod_4m,        "dims": (2.52, 1.34, 2.20), "pivot": "base_center", "desc": "Built-in sci-fi frontier sleeping pod w/ mattress, blanket, drawers & louver"},
    {"id": "mkf_strapped_cargo_cluster",  "category": "3_lived_in_organic", "builder": build_mkf_strapped_cargo_cluster,  "dims": (1.98, 1.62, 1.36), "pivot": "base_center", "desc": "Palletized composite cargo crates & pressurized gas cylinders w/ 3D ratchet straps"},
    {"id": "mkf_tool_workbench_4m",       "category": "3_lived_in_organic", "builder": build_mkf_tool_workbench_4m,       "dims": (3.18, 1.12, 2.08), "pivot": "base_center", "desc": "Mechanic workbench w/ pegboard tools, UI diagnostic monitor, vice & thruster part"},
    {"id": "mkf_cable_reel_and_hoses",    "category": "3_lived_in_organic", "builder": build_mkf_cable_reel_and_hoses,    "dims": (1.72, 1.42, 1.28), "pivot": "base_center", "desc": "Industrial steel power-cable drum w/ 3D helical coils + fuel hose & brass nozzle"},
    {"id": "mkf_water_cistern_pod",       "category": "3_lived_in_organic", "builder": build_mkf_water_cistern_pod,       "dims": (1.84, 1.84, 2.78), "pivot": "base_center", "desc": "Banded domestic water cistern on braced steel legs w/ sight-glass & solar pump"},
    {"id": "mkf_holo_bounty_jukebox",     "category": "3_lived_in_organic", "builder": build_mkf_holo_bounty_jukebox,     "dims": (1.28, 0.86, 2.14), "pivot": "base_center", "desc": "Retro-futuristic Outer-Rim illuminated jukebox terminal w/ UI atlas & neon ribs"},
]

MICRO_KIT_FRONTIER_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in MICRO_KIT_FRONTIER_CATALOG}


# ===========================================================================
# REUSABLE CACHE, GLB EXPORT & UNIFIED 80-PART `MicroAssembler` API
# ===========================================================================
# Re-export stamping helpers directly so callers can use `mkf.stamp` / `mkf.MicroAssembler` identically!
MicroBuilder = FrontierMicroBuilder
MicroAssembler = mk.MicroAssembler
stamp = mk.stamp
stamp_line = mk.stamp_line
stamp_grid = mk.stamp_grid
_mesh_tri_count = mk._mesh_tri_count
_mesh_bounds = mk._mesh_bounds


def build_micro_kit_frontier_cache(
    theme_mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> dict[str, bpy.types.Mesh]:
    """Builds and caches all 30 (or selected) Tier-1 Frontier/Civic/Organic micro-subcomponent Meshes.

    If `export_dir` is provided, exports every part as `<export_dir>/<part_id>.glb` and writes
    `<export_dir>/micro_kit_frontier_manifest.json` with exact tri counts, bounds, and slots.
    """
    mats = theme_mats if theme_mats is not None else build_theme_materials("studio")
    targets = MICRO_KIT_FRONTIER_CATALOG if part_ids is None else [MICRO_KIT_FRONTIER_BY_ID[pid] for pid in part_ids]

    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    for idx, spec in enumerate(targets, 1):
        pid = spec["id"]
        builder_fn: Callable[[FrontierMicroBuilder], None] = spec["builder"]
        mb = FrontierMicroBuilder(pid)
        builder_fn(mb)
        mesh = mb.finish(mats)
        cache[pid] = mesh

        tris = _mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = _mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 4) for i in range(3)]
        slot_keys = json.loads(mesh.get("mk_slot_keys", "[]"))
        total_tris += tris

        if export_dir:
            tmp_obj = bpy.data.objects.new(pid, mesh)
            bpy.context.scene.collection.objects.link(tmp_obj)
            glb_path = os.path.join(export_dir, f"{pid}.glb")
            export_glb(tmp_obj, glb_path)
            bpy.data.objects.remove(tmp_obj, do_unlink=True)

        manifest_parts.append({
            "index": idx,
            "id": pid,
            "category": spec["category"],
            "description": spec["desc"],
            "pivot": spec["pivot"],
            "tris": tris,
            "verts": verts,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "materials": slot_keys,
            "glb": f"{pid}.glb" if export_dir else None,
        })
        if verbose:
            print(f"[micro_kit_frontier] ({idx:02d}/{len(targets):02d}) {pid:30s} | {tris:6,d} tris | {size[0]:.2f}x{size[1]:.2f}x{size[2]:.2f}m", flush=True)

    if export_dir:
        manifest = {
            "library": "SpaceGame_Tier1_MicroKit_Frontier",
            "version": "1.0",
            "part_count": len(manifest_parts),
            "total_unique_tris": total_tris,
            "avg_tris_per_part": round(total_tris / max(1, len(manifest_parts)), 1),
            "categories": sorted({p["category"] for p in manifest_parts}),
            "parts": manifest_parts,
        }
        mpath = os.path.join(export_dir, "micro_kit_frontier_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(f"[micro_kit_frontier] Manifest written: {mpath} ({len(manifest_parts)} parts, {total_tris:,d} total unique tris)", flush=True)

    return cache


def build_combined_80_cache(
    theme: str = "studio",
    *,
    theme_mats: dict[str, bpy.types.Material] | None = None,
    export_frontier_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, bpy.types.Material]]:
    """Builds the complete unified 80-part SpaceGame Tier-1 Micro-Kit cache (50 base + 30 frontier/civic/organic)."""
    mats = theme_mats if theme_mats is not None else build_theme_materials(theme)
    base_cache = mk.build_micro_kit_cache(mats, export_dir=None, verbose=False)
    frontier_cache = build_micro_kit_frontier_cache(mats, export_dir=export_frontier_dir, verbose=verbose)
    combined: dict[str, bpy.types.Mesh] = {}
    combined.update(base_cache)
    combined.update(frontier_cache)
    if verbose:
        tot = sum(_mesh_tri_count(m) for m in combined.values())
        print(f"[micro_kit_frontier] Unified 80-part cache ready: {len(combined)} parts | {tot:,d} total unique tris", flush=True)
    return combined, mats
