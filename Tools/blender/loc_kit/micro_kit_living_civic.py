"""SpaceGame Shared Tier-1 Interior Living, Medbay, Civic/Starport & Street-Life Micro-Detail Kit
(`micro_kit_living_civic.py`).

Expands SpaceGame's shared Tier-1 micro-library from 112 -> 142+ hyper-detailed
modular parts (`~350,000 - 550,000` total unique tris across 30 parts,
`~10,000 - 25,000` tris/part) organized into 4 high-impact groups:
  - Group A — Medbay & Sci-Fi Clinic (6 parts)
  - Group B — Crew Quarters, Apartments & Hab Living (8 parts)
  - Group C — Starport Concourse & Civic Interiors (8 parts)
  - Group D — Street-Life & Exterior Infrastructure (8 parts)

Fully compatible with `loc_kit.micro_kit`'s `MicroAssembler`, `stamp()`, `stamp_line()`,
`stamp_grid()`, and 38-slot superset PBR material system (21 base `micro_kit` slots +
17 specialized pearl-ceramic, clinical teal, warm architectural timber, matte woven
fabrics, brushed champagne-gold, borosilicate glass, botanical foliage & UV/bio emissives).
NEVER uses `dark_metal` (diamond-plate tread) on smooth medical/civic shells, trim,
furniture, or cushions; strictly reserves `rusty_grate` for floor/storm drain grates.

Compatible with Blender 4.2+ and Blender 5.2+ (Cycles OptiX / GLB export).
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

_T3_LIVING_PALETTE: dict[str, str] = {
    "wood": "mkl_warm_timber",
    "brass": "mkl_brushed_gold",
    "copper": "mkl_brushed_gold",
    "ceramic": "mkl_pearl_ceramic",
    "concrete": "mkl_pearl_ceramic",
    "fabric": "mkl_fabric_slate",
    "emi_green": "mkl_emissive_green",
}

LIVING_CIVIC_OUT_DIR = os.path.join(
    PROJECT, "SourceAssets", "generated", "loc_kit", "micro_kit_living_civic"
)

# ---------------------------------------------------------------------------
# Bevel & SubD Buckets + 38 Canonical Material Slots (21 base + 17 new)
# ---------------------------------------------------------------------------
# (bevel_width_m, bevel_segments, sharp_angle_deg, subd_levels)
LIVING_CIVIC_BUCKETS: dict[str, tuple[float, int, float, int]] = {
    "heavy":  (0.018,  2, 26.0, 0),
    "plate":  (0.010,  2, 25.0, 0),
    "mech":   (0.0050, 2, 28.0, 0),
    "fine":   (0.0020, 1, 32.0, 0),
    "smooth": (0.0,    0, 58.0, 0),
    "raw":    (0.0,    0, 32.0, 0),
    "subd1":  (0.0,    0, 65.0, 1),
    "subd2":  (0.0,    0, 68.0, 2),
}

EXTRA_LIVING_CIVIC_SLOTS: list[str] = [
    "mkl_pearl_ceramic",
    "mkl_med_teal",
    "mkl_warm_timber",
    "mkl_fabric_cream",
    "mkl_fabric_slate",
    "mkl_fabric_rust",
    "mkl_brushed_gold",
    "mkl_dark_glass",
    "mkl_bio_glass",
    "mkl_foliage_lush",
    "mkl_foliage_palm",
    "mkl_bark_palm",
    "mkl_soil_mulch",
    "mkl_ceramic_insulator",
    "mkl_solar_cell",
    "mkl_emissive_green",
    "mkl_emissive_uv",
]

LIVING_CIVIC_SLOTS: list[str] = list(mk.MICRO_SLOTS) + EXTRA_LIVING_CIVIC_SLOTS
LIVING_CIVIC_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(LIVING_CIVIC_SLOTS)}


# ---------------------------------------------------------------------------
# Theme Presets & Real Scanned PBR + Botanical Material Builder
# ---------------------------------------------------------------------------
LIVING_CIVIC_THEMES: dict[str, dict[str, Any]] = {
    "studio": {
        "base_theme": "interior_clean",
        "climate": "none", "climate_amount": 0.0, "wealth": 0.88, "wear": 0.18,
        "pearl_ceramic":     (0.95, 0.96, 0.98),
        "med_teal":          (0.20, 0.62, 0.65),
        "warm_timber":       (0.58, 0.38, 0.22),
        "fabric_cream":      (0.91, 0.89, 0.84),
        "fabric_slate":      (0.24, 0.34, 0.45),
        "fabric_rust":       (0.76, 0.34, 0.20),
        "brushed_gold":      (0.88, 0.72, 0.38),
        "dark_glass":        (0.16, 0.24, 0.30),
        "bio_glass":         (0.72, 0.94, 0.96),
        "foliage_lush":      (0.08, 0.38, 0.14),
        "foliage_palm":      (0.14, 0.48, 0.16),
        "bark_palm":         (0.38, 0.28, 0.19),
        "soil_mulch":        (0.14, 0.10, 0.07),
        "ceramic_insulator": (0.48, 0.20, 0.14),
        "solar_cell":        (0.03, 0.09, 0.28),
        "green":             (0.18, 0.96, 0.52),
        "uv":                (0.56, 0.24, 1.00),
    },
    "starport_clean": {
        "base_theme": "interior_clean",
        "climate": "none", "climate_amount": 0.0, "wealth": 0.92, "wear": 0.12,
        "pearl_ceramic":     (0.96, 0.97, 0.99),
        "med_teal":          (0.18, 0.64, 0.68),
        "warm_timber":       (0.60, 0.40, 0.24),
        "fabric_cream":      (0.93, 0.91, 0.86),
        "fabric_slate":      (0.22, 0.35, 0.48),
        "fabric_rust":       (0.78, 0.36, 0.22),
        "brushed_gold":      (0.90, 0.74, 0.40),
        "dark_glass":        (0.14, 0.22, 0.28),
        "bio_glass":         (0.74, 0.95, 0.97),
        "foliage_lush":      (0.08, 0.40, 0.14),
        "foliage_palm":      (0.14, 0.50, 0.17),
        "bark_palm":         (0.36, 0.27, 0.18),
        "soil_mulch":        (0.13, 0.09, 0.06),
        "ceramic_insulator": (0.46, 0.19, 0.13),
        "solar_cell":        (0.03, 0.10, 0.30),
        "green":             (0.16, 0.98, 0.54),
        "uv":                (0.54, 0.22, 1.00),
    },
    "frontier_lived": {
        "base_theme": "studio",
        "climate": "arid", "climate_amount": 0.18, "wealth": 0.62, "wear": 0.42,
        "pearl_ceramic":     (0.88, 0.87, 0.84),
        "med_teal":          (0.22, 0.54, 0.55),
        "warm_timber":       (0.52, 0.35, 0.21),
        "fabric_cream":      (0.84, 0.80, 0.72),
        "fabric_slate":      (0.26, 0.32, 0.38),
        "fabric_rust":       (0.72, 0.30, 0.16),
        "brushed_gold":      (0.80, 0.62, 0.30),
        "dark_glass":        (0.16, 0.22, 0.25),
        "bio_glass":         (0.68, 0.88, 0.90),
        "foliage_lush":      (0.10, 0.36, 0.14),
        "foliage_palm":      (0.16, 0.44, 0.16),
        "bark_palm":         (0.34, 0.25, 0.17),
        "soil_mulch":        (0.17, 0.12, 0.08),
        "ceramic_insulator": (0.44, 0.18, 0.12),
        "solar_cell":        (0.04, 0.10, 0.26),
        "green":             (0.20, 0.92, 0.46),
        "uv":                (0.56, 0.24, 0.98),
    },
}


def _make_botanical_shader(
    mat_name: str,
    base_rgb: tuple[float, float, float],
    tip_rgb: tuple[float, float, float],
    roughness: float = 0.38,
    subsurf_weight: float = 0.24,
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
        bsdf.inputs["Coat Weight"].default_value = 0.14
    if bsdf.inputs.get("Coat Roughness") is not None:
        bsdf.inputs["Coat Roughness"].default_value = 0.34
    if bsdf.inputs.get("Subsurface Weight") is not None:
        bsdf.inputs["Subsurface Weight"].default_value = subsurf_weight
    if bsdf.inputs.get("Subsurface Scale") is not None:
        bsdf.inputs["Subsurface Scale"].default_value = 0.015

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-560, 120)

    n_col = nt.nodes.new("ShaderNodeTexNoise")
    n_col.location = (-320, 220)
    n_col.inputs["Scale"].default_value = 3.8
    n_col.inputs["Detail"].default_value = 6.0
    n_col.inputs["Roughness"].default_value = 0.60
    nt.links.new(geom.outputs["Position"], n_col.inputs["Vector"])

    n_vein = nt.nodes.new("ShaderNodeTexNoise")
    n_vein.location = (-320, -140)
    n_vein.inputs["Scale"].default_value = 46.0
    n_vein.inputs["Detail"].default_value = 5.0
    n_vein.inputs["Roughness"].default_value = 0.55
    nt.links.new(geom.outputs["Position"], n_vein.inputs["Vector"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-320, 420)
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.30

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
    mix_ao.inputs[0].default_value = 0.42
    nt.links.new(mix_var.outputs[2], mix_ao.inputs[6])
    nt.links.new(ao.outputs["Color"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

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
    bump.inputs["Strength"].default_value = 0.15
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
    """Builds and caches all 38 unified Tier-1 PBR materials (21 base micro_kit + 17 living/medbay/civic).

    Every slot maps to a strictly distinct Material datablock so Blender `join()` never
    merges or shifts material indices. Zero `dark_metal` anywhere!
    """
    cfg = dict(LIVING_CIVIC_THEMES.get(theme, LIVING_CIVIC_THEMES["studio"]))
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
    pfx = f"MKL_{theme}_{clim}_{int(round(wlth * 100))}"

    fl_base = cfg["foliage_lush"]
    fl_tip = (min(1.0, fl_base[0] * 1.65 + 0.06), min(1.0, fl_base[1] * 1.45 + 0.06), min(1.0, fl_base[2] * 1.25))
    fp_base = cfg["foliage_palm"]
    fp_tip = (min(1.0, fp_base[0] * 1.55 + 0.08), min(1.0, fp_base[1] * 1.32 + 0.05), min(1.0, fp_base[2] * 1.20))

    extra: dict[str, bpy.types.Material] = {
        "mkl_pearl_ceramic": pbr.get_layered_material(
            f"{pfx}_pearl_ceramic", "interior_plaster",
            tint=cfg["pearl_ceramic"], climate="none", climate_amount=0.0,
            wealth=max(0.88, wlth), wear=wr * 0.22, uv_scale=0.72, triplanar=True,
            rough_bias=-0.42, metallic_override=0.06, bump_strength=0.12,
        ),
        "mkl_med_teal": pbr.get_layered_material(
            f"{pfx}_med_teal", "interior_plaster",
            tint=cfg["med_teal"], climate="none", climate_amount=0.0,
            wealth=max(0.85, wlth), wear=wr * 0.30, uv_scale=0.75, triplanar=True,
            rough_bias=-0.30, metallic_override=0.10, bump_strength=0.18,
        ),
        "mkl_warm_timber": pbr.get_layered_material(
            f"{pfx}_warm_timber", "weathered_wood",
            tint=cfg["warm_timber"], climate="none", climate_amount=0.0,
            wealth=max(0.82, wlth), wear=wr * 0.45, uv_scale=0.95, triplanar=True,
            rough_bias=-0.08, metallic_override=0.0, bump_strength=0.62,
        ),
        "mkl_fabric_cream": pbr.get_layered_material(
            f"{pfx}_fabric_cream", "canvas_tarp",
            tint=cfg["fabric_cream"], climate="none", climate_amount=0.0,
            wealth=max(0.84, wlth), wear=wr * 0.30, uv_scale=1.65, triplanar=True,
            rough_bias=0.14, metallic_override=0.0, bump_strength=0.45,
        ),
        "mkl_fabric_slate": pbr.get_layered_material(
            f"{pfx}_fabric_slate", "canvas_tarp",
            tint=cfg["fabric_slate"], climate="none", climate_amount=0.0,
            wealth=max(0.82, wlth), wear=wr * 0.35, uv_scale=1.70, triplanar=True,
            rough_bias=0.16, metallic_override=0.0, bump_strength=0.52,
        ),
        "mkl_fabric_rust": pbr.get_layered_material(
            f"{pfx}_fabric_rust", "canvas_tarp",
            tint=cfg["fabric_rust"], climate="none", climate_amount=0.0,
            wealth=max(0.80, wlth), wear=wr * 0.40, uv_scale=1.60, triplanar=True,
            rough_bias=0.15, metallic_override=0.0, bump_strength=0.55,
        ),
        "mkl_brushed_gold": pbr.get_layered_material(
            f"{pfx}_brushed_gold", "brushed_titanium",
            tint=cfg["brushed_gold"], climate="none", climate_amount=0.0,
            wealth=0.94, wear=wr * 0.30, uv_scale=1.0, triplanar=True,
            rough_bias=-0.24, metallic_override=0.95, bump_strength=0.16,
        ),
        "mkl_dark_glass": pbr.get_glass_material(
            f"{pfx}_dark_glass", tint=cfg["dark_glass"], roughness=0.04, ior=1.52,
        ),
        "mkl_bio_glass": pbr.get_glass_material(
            f"{pfx}_bio_glass", tint=cfg["bio_glass"], roughness=0.025, ior=1.47,
        ),
        "mkl_foliage_lush": _make_botanical_shader(
            f"{pfx}_foliage_lush", fl_base, fl_tip, roughness=0.38, subsurf_weight=0.24,
        ),
        "mkl_foliage_palm": _make_botanical_shader(
            f"{pfx}_foliage_palm", fp_base, fp_tip, roughness=0.40, subsurf_weight=0.28,
        ),
        "mkl_bark_palm": pbr.get_layered_material(
            f"{pfx}_bark_palm", "weathered_wood",
            tint=cfg["bark_palm"], climate="none", climate_amount=0.0,
            wealth=0.55, wear=0.68, uv_scale=1.50, triplanar=True,
            rough_bias=0.18, metallic_override=0.0, bump_strength=1.18,
        ),
        "mkl_soil_mulch": pbr.get_layered_material(
            f"{pfx}_soil_mulch", "desert_dirt",
            tint=cfg["soil_mulch"], climate="none", climate_amount=0.0,
            wealth=0.38, wear=0.78, uv_scale=1.65, triplanar=True,
            rough_bias=0.20, metallic_override=0.0, bump_strength=1.12,
        ),
        "mkl_ceramic_insulator": pbr.get_layered_material(
            f"{pfx}_ceramic_insulator", "interior_plaster",
            tint=cfg["ceramic_insulator"], climate=clim, climate_amount=camt * 0.25,
            wealth=0.84, wear=wr * 0.45, uv_scale=1.10, triplanar=True,
            rough_bias=-0.38, metallic_override=0.06, bump_strength=0.16,
        ),
        "mkl_solar_cell": pbr.get_layered_material(
            f"{pfx}_solar_cell", "brushed_titanium",
            tint=cfg["solar_cell"], climate="none", climate_amount=0.0,
            wealth=0.94, wear=0.12, uv_scale=1.20, triplanar=True,
            rough_bias=-0.34, metallic_override=0.46, bump_strength=0.10,
        ),
        "mkl_emissive_green": pbr.get_emissive_material(
            f"{pfx}_emi_green", cfg["green"], strength=7.8,
        ),
        "mkl_emissive_uv": pbr.get_emissive_material(
            f"{pfx}_emi_uv", cfg["uv"], strength=9.4,
        ),
    }
    mats.update(extra)
    if overrides:
        mats.update(overrides)
    return mats


# ---------------------------------------------------------------------------
# High-Craft Living / Medbay / Civic / Street CAD Builder
# ---------------------------------------------------------------------------
def _rot_mat(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


class LivingCivicMicroBuilder(mk.MicroBuilder):
    """Extends `micro_kit.MicroBuilder` with 38 unified material slots, SubD buckets,
    swept curved shells/arcs, helical coils, plush pillows, tapered trunks, sculpted
    botanical leaves, and true 3D pinnate palm fronds.
    """

    def _tag(self, faces, mat: str) -> None:
        idx = LIVING_CIVIC_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def curved_shell(
        self,
        radius_out: float,
        radius_in: float,
        length: float,
        ang_start_deg: float,
        ang_end_deg: float,
        segs_arc: int = 28,
        segs_len: int = 4,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "mkl_pearl_ceramic",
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

    def arc_extrude_profile(
        self,
        profile_rz: list[tuple[float, float]],
        ang_start_deg: float,
        ang_end_deg: float,
        segs_arc: int = 28,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "mkl_pearl_ceramic",
        bucket: str = "smooth",
        cap_ends: bool = True,
    ) -> None:
        """Sweeps a closed 2D (radius, z) cross-section along an XY circular arc around local Z (0 deg = -Y)."""
        n_p = len(profile_rz)
        if n_p < 3:
            return
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)
        a0 = math.radians(ang_start_deg)
        a1 = math.radians(ang_end_deg)
        rings = []
        for ia in range(segs_arc + 1):
            t = ia / segs_arc
            a = a0 + (a1 - a0) * t
            sx, sy = math.sin(a), -math.cos(a)
            ring_v = [bm.verts.new(m @ Vector((sx * r, sy * r, z))) for r, z in profile_rz]
            rings.append(ring_v)
        faces = []
        for ia in range(segs_arc):
            r0, r1 = rings[ia], rings[ia + 1]
            for i in range(n_p):
                j = (i + 1) % n_p
                try:
                    faces.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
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

    def helical_coil(
        self,
        center: tuple[float, float, float],
        coil_r: float,
        height: float,
        turns: float,
        tube_r: float,
        steps_per_turn: int = 18,
        ring_segs: int = 8,
        mat: str = "mk_accent_red",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Smooth 3D helical coil along local Z (coiled hose reels, vending spirals, umbilicals)."""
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

    def tapered_branch_sweep(
        self,
        pts: list[Vector],
        radii: list[float],
        ring_segs: int = 10,
        mat: str = "mkl_bark_palm",
        bucket: str = "smooth",
        gnarl: float = 0.0,
        seed: float = 0.0,
        cap_ends: bool = True,
    ) -> None:
        """Sweeps a smooth organically tapered trunk/stem tube along a 3D spline."""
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
                flute = 1.0 + gnarl * math.sin(a * 4.0 + frac * 18.0 + seed)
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
        length: float = 0.22,
        width: float = 0.095,
        arch: float = 0.05,
        fold_v: float = 0.016,
        roll_rad: float = 0.0,
        mat: str = "mkl_foliage_lush",
        segs_len: int = 4,
    ) -> None:
        """True 3D curved botanical leaf blade with central midrib V-fold, arched spine & pointed tip."""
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
        rows_l, rows_c, rows_r = [], [], []
        for i in range(segs_len + 1):
            t = i / segs_len
            w_prof = math.sin(math.pi * (t ** 0.78)) * width * 0.5
            if i == 0:
                w_prof = width * 0.06
            elif i == segs_len:
                w_prof = width * 0.015
            z_arch = arch * (math.sin(t * math.pi) - 0.45 * (t ** 2.0))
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

    def palm_frond(
        self,
        origin: tuple[float, float, float],
        azimuth_rad: float,
        pitch_deg: float = 42.0,
        length: float = 0.92,
        droop: float = 0.34,
        n_pairs: int = 8,
        leaflet_len: float = 0.28,
        leaflet_w: float = 0.048,
        mat: str = "mkl_foliage_palm",
        stem_mat: str = "mkl_foliage_lush",
    ) -> None:
        """True 3D arching pinnate palm frond: tapered curved central rachis + angled V-folded leaflets."""
        o = Vector(origin)
        horiz = Vector((math.cos(azimuth_rad), math.sin(azimuth_rad), 0.0))
        side = Vector((-math.sin(azimuth_rad), math.cos(azimuth_rad), 0.0))
        up = Vector((0.0, 0.0, 1.0))
        p_rad = math.radians(pitch_deg)
        d0 = horiz * math.cos(p_rad) + up * math.sin(p_rad)

        n_spine = 9
        pts: list[Vector] = []
        rads: list[float] = []
        for i in range(n_spine + 1):
            t = i / n_spine
            pt = o + d0 * (t * length) - up * (droop * (t ** 2.15))
            pts.append(pt)
            rads.append(max(0.0035, 0.013 * (1.0 - 0.72 * t)))
        self.tapered_branch_sweep(pts, rads, ring_segs=6, mat=stem_mat, bucket="smooth")

        for pi in range(n_pairs):
            t = 0.16 + 0.78 * (pi / max(1, n_pairs - 1))
            idx_f = t * n_spine
            i0 = min(n_spine - 1, int(idx_f))
            frac = idx_f - i0
            base_pt = pts[i0].lerp(pts[i0 + 1], frac)
            tang = (pts[min(n_spine, i0 + 1)] - pts[max(0, i0)]).normalized()
            env = math.sin(math.pi * (0.14 + 0.80 * (pi / max(1, n_pairs - 1))))
            ll = leaflet_len * (0.45 + 0.65 * env)
            lw = leaflet_w * (0.68 + 0.38 * env)
            for sgn in (-1.0, 1.0):
                ldir = (tang * 0.52 + side * (sgn * 0.84) + up * (0.18 - 0.25 * t)).normalized()
                self.sculpted_leaf(
                    tuple(base_pt),
                    tuple(ldir),
                    length=ll,
                    width=lw,
                    arch=0.042 * env,
                    fold_v=0.010,
                    roll_rad=sgn * 0.26,
                    mat=mat,
                    segs_len=3,
                )
        # Terminal tip leaflet
        tip_tang = (pts[-1] - pts[-2]).normalized()
        self.sculpted_leaf(
            tuple(pts[-1]), tuple(tip_tang), length=leaflet_len * 0.68, width=leaflet_w * 0.85,
            arch=0.025, fold_v=0.008, mat=mat, segs_len=3,
        )

    def bottle_or_vial(
        self,
        base_pos: tuple[float, float, float],
        height: float = 0.18,
        radius: float = 0.026,
        body_mat: str = "mkl_bio_glass",
        cap_mat: str = "mk_chrome",
        liquid_mat: str | None = "mk_emissive_cyan",
        segs: int = 12,
    ) -> None:
        """Compact lathe-turned glass serum vial / beverage bottle with optional glowing fill."""
        bx, by, bz = base_pos
        prof = [
            (radius * 0.85, 0.0),
            (radius, height * 0.08),
            (radius, height * 0.62),
            (radius * 0.82, height * 0.72),
            (radius * 0.44, height * 0.82),
            (radius * 0.44, height * 0.96),
            (radius * 0.52, height * 1.00),
        ]
        self.lathe(prof, center=(bx, by, bz), segs=segs, mat=body_mat, bucket="smooth", closed=False)
        self.cylinder((bx, by, bz + height * 1.03), radius * 0.48, height * 0.08, cap_mat, segs=max(8, segs - 2), bucket="fine")
        if liquid_mat:
            self.cylinder((bx, by, bz + height * 0.30), radius * 0.76, height * 0.48, liquid_mat, segs=max(8, segs - 2), bucket="raw")

    def pillow(
        self,
        center: tuple[float, float, float],
        width: float = 0.46,
        depth: float = 0.34,
        thick: float = 0.12,
        mat: str = "mkl_fabric_cream",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Plump sculpted pillow with pinched seams and soft organic crown."""
        self.contoured_cushion(
            center=center, width=width, depth=depth, thick=thick,
            bolster_h=-0.015, curve_y=0.028, nx=8, ny=8, mat=mat, rot=rot,
        )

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

        for slot_name in LIVING_CIVIC_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg, subd_lvl = LIVING_CIVIC_BUCKETS[bucket]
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
                f.material_index = LIVING_CIVIC_SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_atlas")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in LIVING_CIVIC_SLOTS:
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
            raise RuntimeError(f"LivingCivicMicroBuilder '{self.name}' produced zero geometry")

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
        slot_keys = [LIVING_CIVIC_SLOTS[i] for i in used_indices]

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
# GROUP A — MEDBAY & SCI-FI CLINIC (Parts 1 - 6)
# ===========================================================================

def build_mkl_medbay_scanner_bed(b: LivingCivicMicroBuilder) -> None:
    """1. Sculpted articulated medical treatment bed w/ padded mattress, safety rails, curved bio-scanner arch & BIO-05 OLED."""
    # 1. Heavy sculpted pearl-ceramic & titanium floor plinth with recessed cyan under-glow & floor bolts (Z=0..0.24)
    b.chamfer_box((0.0, 0.0, 0.045), (1.72, 0.88, 0.09), cut=0.14, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.095), (1.66, 0.82, 0.022), cut=0.12, mat="mk_emissive_cyan", bucket="raw")
    b.chamfer_box((0.0, 0.0, 0.165), (1.58, 0.78, 0.13), cut=0.14, mat="mkl_pearl_ceramic", bucket="plate")
    for sx in (-0.68, 0.68):
        for sy in (-0.34, 0.34):
            b.hex_bolt((sx, sy, 0.092), radius=0.016, height=0.014, mat="mk_chrome")

    # Twin hydraulic lifting columns with chrome telescoping pistons & telemetry bellows
    for sx in (-0.42, 0.42):
        b.cylinder((sx, 0.0, 0.38), 0.12, 0.36, "mk_gunmetal", segs=22, bucket="mech")
        b.ring((sx, 0.0, 0.54), 0.135, 0.095, 0.036, "mk_armor_hull", segs=22, bucket="mech")
        b.cylinder((sx, 0.0, 0.64), 0.082, 0.24, "mk_chrome", segs=20, bucket="smooth")
        b.bolt_circle((sx, 0.0, 0.23), 0.105, 6, bolt_r=0.010, mat="mk_chrome")
    # Central braided diagnostic power umbilical looping between columns
    b.bezier_hose(
        (-0.34, -0.10, 0.30), (-0.18, -0.22, 0.24), (0.18, -0.22, 0.48), (0.34, -0.08, 0.60),
        radius=0.020, segs=18, ring_segs=10, mat="mk_upholstery", clamp_mat="mk_chrome", n_clamps=2,
    )
    b.bezier_hose(
        (-0.34, 0.10, 0.32), (-0.16, 0.22, 0.50), (0.16, 0.22, 0.28), (0.34, 0.10, 0.56),
        radius=0.018, segs=18, ring_segs=10, mat="mkl_med_teal", clamp_mat="mk_gunmetal", n_clamps=2,
    )

    # 2. Articulated titanium & pearl-white bed chassis deck (Z=0.72..0.90)
    b.chamfer_box((0.0, 0.0, 0.78), (2.22, 0.96, 0.13), cut=0.09, mat="mkl_pearl_ceramic", bucket="plate")
    b.chamfer_box((0.0, 0.0, 0.72), (2.06, 0.84, 0.055), cut=0.07, mat="mk_armor_hull", bucket="mech")
    # Side recessed clinical accent rail + telemetry status dots
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * 0.485, 0.78), (1.88, 0.024, 0.042), "mkl_med_teal", bucket="mech")
        for dx in (-0.72, -0.36, 0.0, 0.36, 0.72):
            b.cylinder((dx, sy * 0.498, 0.78), 0.010, 0.012, "mk_emissive_cyan", segs=10, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))

    # 3. Sculpted 3-section padded matte medical mattress (head inclined 14 deg, torso, legs) + contoured pillow!
    # Headrest section (-X end, inclined)
    b.contoured_cushion(
        center=(-0.74, 0.0, 0.965), width=0.68, depth=0.84, thick=0.14,
        bolster_h=0.022, curve_y=0.016, nx=10, ny=10, mat="mkl_fabric_cream",
        rot=(0.0, math.radians(-14.0), 0.0),
    )
    b.pillow((-0.84, 0.0, 1.075), width=0.34, depth=0.56, thick=0.10, mat="mkl_med_teal", rot=(0.0, math.radians(-16.0), 0.0))
    # Torso mattress section
    b.contoured_cushion(
        center=(0.02, 0.0, 0.90), width=0.86, depth=0.84, thick=0.14,
        bolster_h=0.024, curve_y=0.015, nx=10, ny=10, mat="mkl_fabric_cream",
    )
    # Leg/foot mattress section (+X end)
    b.contoured_cushion(
        center=(0.76, 0.0, 0.895), width=0.64, depth=0.82, thick=0.13,
        bolster_h=0.020, curve_y=0.014, nx=10, ny=10, mat="mkl_fabric_cream",
        rot=(0.0, math.radians(4.0), 0.0),
    )
    # Cross-chest restraint strap buckles neatly tucked along sides
    for rx in (-0.18, 0.32):
        b.box((rx, -0.45, 0.86), (0.075, 0.028, 0.045), "mk_gunmetal", bucket="fine")
        b.box((rx, 0.45, 0.86), (0.075, 0.028, 0.045), "mk_gunmetal", bucket="fine")

    # 4. Folding brushed-titanium & chrome side safety guardrails (both flanks, Z=0.84..1.16)
    for sy in (-1.0, 1.0):
        ry = sy * 0.52
        # Top curved grab bar + lower parallel bar + 3 hinged vertical stanchions
        b.tube((-0.56, ry, 1.14), (0.58, ry, 1.14), 0.017, "mk_chrome", segs=12, bucket="smooth")
        b.tube((-0.52, ry, 0.98), (0.54, ry, 0.98), 0.013, "mk_armor_hull", segs=10, bucket="smooth")
        b.tube((-0.56, ry, 1.14), (-0.64, ry, 0.96), 0.016, "mk_chrome", segs=10, bucket="smooth")
        b.tube((0.58, ry, 1.14), (0.64, ry, 0.96), 0.016, "mk_chrome", segs=10, bucket="smooth")
        for px in (-0.52, 0.0, 0.52):
            b.cylinder((px, ry - sy * 0.02, 0.82), 0.026, 0.06, "mk_gunmetal", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
            b.tube((px, ry, 0.82), (px, ry, 1.14), 0.014, "mk_armor_hull", segs=10, bucket="smooth")
            b.sphere((px, ry, 1.14), 0.022, "mk_gunmetal", u_segs=10, v_segs=8, bucket="mech")

    # 5. Sweeping curved overhead holographic bio-scanner gantry arch (sliding on twin rails along +Y side!)
    # Rear gantry carriage housing (+Y side, X=-0.12)
    b.chamfer_box((-0.12, 0.58, 0.96), (0.64, 0.28, 0.92), cut=0.045, mat="mkl_pearl_ceramic", bucket="plate")
    b.chamfer_box((-0.12, 0.72, 0.96), (0.52, 0.08, 0.74), cut=0.025, mat="mk_gunmetal", bucket="mech")
    b.louver_slats((-0.12, 0.76, 0.78), width=0.40, height=0.28, depth=0.04, count=6, angle_deg=-24.0, mat="mk_steel_dark")
    # Sweeping thick curved overhead bio-scanner arch curving over patient from +Y to -Y!
    b.curved_shell(
        radius_out=0.84, radius_in=0.71, length=0.46,
        ang_start_deg=-68.0, ang_end_deg=82.0, segs_arc=32, segs_len=6,
        center=(-0.12, 0.0, 1.24), mat="mkl_pearl_ceramic", bucket="smooth",
    )
    # Brushed-titanium armored outer spine rib & dual beveled trim rings framing the scanner arch
    for dx in (-0.23, 0.23):
        b.curved_shell(
            radius_out=0.855, radius_in=0.70, length=0.042,
            ang_start_deg=-68.0, ang_end_deg=82.0, segs_arc=32, segs_len=2,
            center=(-0.12 + dx, 0.0, 1.24), mat="mk_armor_hull", bucket="mech",
        )
    # Inner glowing cyan holographic scan emitter band + 7 radial optical bio-laser pods!
    b.curved_shell(
        radius_out=0.712, radius_in=0.695, length=0.14,
        ang_start_deg=-60.0, ang_end_deg=68.0, segs_arc=28, segs_len=2,
        center=(-0.12, 0.0, 1.24), mat="mk_emissive_cyan", bucket="raw",
    )
    for ang_deg in (-52, -32, -12, 8, 28, 48):
        a = math.radians(ang_deg)
        py = math.sin(a) * 0.68
        pz = 1.24 + math.cos(a) * 0.68
        b.cylinder((-0.12, py, pz), 0.036, 0.055, "mk_gunmetal", segs=14, bucket="fine", rot=(a, 0.0, 0.0))
        b.cylinder((-0.12, py - math.sin(a) * 0.025, pz - math.cos(a) * 0.025), 0.022, 0.014, "mkl_emissive_green", segs=12, bucket="raw", rot=(a, 0.0, 0.0))
    # Front arched opaque anodized optical visor lip on scanner hood (ZERO translucent glass!)
    b.curved_shell(
        radius_out=0.79, radius_in=0.76, length=0.075,
        ang_start_deg=-64.0, ang_end_deg=64.0, segs_arc=26, segs_len=2,
        center=(-0.38, 0.0, 1.24), mat="mk_chrome", bucket="mech",
    )
    # Wave 6G Tier-3 hydraulic columns, gantry louver, junction box, braided looms & bedside MFD
    pal = _T3_LIVING_PALETTE
    for sx in (-0.42, 0.42):
        t3.add_telescoping_hydraulic_piston(
            b, p0=(sx, 0.0, 0.23), p1=(sx, 0.0, 0.72), barrel_r=0.088, extend_frac=0.42, stages=2,
            barrel_mat="gunmetal", collar_mat="hull", rod_mat="chrome", palette=pal,
        )
    t3.add_angled_louver_vent_grille(
        b, center=(-0.12, 0.74, 0.78), width=0.40, height=0.28, depth=0.045, blade_count=6, angle_deg=24.0,
        rot=(0.0, 0.0, math.pi), palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, center=(0.18, 0.36, 0.24), width=0.22, height=0.16, depth=0.065, glands_bottom=2, glands_side=0,
        rot=(0.0, 0.0, math.pi), palette=pal,
    )
    t3.add_braided_hose_loom(
        b, p0=(-0.34, -0.10, 0.30), p1=(-0.18, -0.22, 0.24), p2=(0.18, -0.22, 0.48), p3=(0.34, -0.08, 0.60),
        radius=0.015, strands=2, segs=16, ring_segs=8, n_clamps=2, palette=pal,
    )

    # 6. Articulated bedside vital-signs OLED monitor arm (BIO-05!) + coiled bio-sensor leads!
    b.cylinder((-0.94, 0.44, 1.18), 0.032, 0.68, "mk_chrome", segs=14, bucket="smooth")
    b.sphere((-0.94, 0.44, 1.52), 0.044, "mk_gunmetal", u_segs=12, v_segs=10, bucket="mech")
    b.tube((-0.94, 0.44, 1.52), (-0.98, 0.14, 1.58), 0.020, "mk_armor_hull", segs=12, bucket="smooth")
    b.push_xform(Matrix.Translation(Vector((-1.02, 0.08, 1.58))) @ Matrix.Rotation(math.radians(-26.0), 4, "Z"))
    t3.add_recessed_mfd_bezel_screen(
        b, center=(0.0, 0.0, 0.0), width=0.62, height=0.42, depth=0.065,
        tile="hydroponic", hood_depth=0.032, rot=(math.radians(-10.0), 0.0, 0.0),
        bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_green", palette=pal,
    )
    b.pop_xform()
    # Secondary compact tablet readout at foot end (+X) mapped to MED-14
    b.push_xform(Matrix.Translation(Vector((1.06, -0.34, 1.08))) @ Matrix.Rotation(math.radians(22.0), 4, "Z"))
    b.tube((0.0, 0.0, -0.24), (0.0, 0.0, 0.0), 0.016, "mk_chrome", segs=10, bucket="smooth")
    b.chamfer_box((0.0, 0.0, 0.0), (0.34, 0.036, 0.24), cut=0.014, mat="mk_gunmetal", bucket="fine", rot=(math.radians(-28.0), 0.0, 0.0))
    b.atlas_quad((0.0, -0.020, 0.0), 0.29, 0.19, atlas="ui", region="medbay_bio", facing="-Y", tilt_x=math.radians(-28.0))
    b.pop_xform()


def build_mkl_cryo_stasis_pod(b: LivingCivicMicroBuilder) -> None:
    """2. Vertical chamfered medical cryo/recovery chamber w/ curved glass door, contoured cradle & twin coolant canisters."""
    # 1. Heavy octagonal chamfered floor base & recessed step lip (Z=0..0.34)
    b.chamfer_box((0.0, 0.0, 0.07), (1.36, 1.24, 0.14), cut=0.20, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.16), (1.28, 1.16, 0.035), cut=0.18, mat="mk_emissive_cyan", bucket="raw")
    b.chamfer_box((0.0, 0.02, 0.25), (1.24, 1.12, 0.16), cut=0.18, mat="mkl_pearl_ceramic", bucket="plate")
    b.chamfer_box((0.0, -0.56, 0.11), (0.76, 0.26, 0.12), cut=0.04, mat="mk_armor_hull", bucket="mech")
    b.perforated_grate((0.0, -0.56, 0.175), 0.64, 0.18, thick=0.016, cell_x=0.07, cell_y=0.06, bar_t=0.010, mat="mk_grate", frame_mat="mk_gunmetal")
    for sx in (-0.54, 0.54):
        for sy in (-0.48, 0.48):
            b.hex_bolt((sx, sy, 0.145), radius=0.016, height=0.014, mat="mk_chrome")

    # 2. Rear curved horseshoe armored clamshell capsule housing (Z=0.32..2.22)
    b.arc_extrude_profile(
        [(0.46, 0.32), (0.56, 0.32), (0.58, 0.54), (0.56, 2.04), (0.54, 2.22), (0.45, 2.22), (0.45, 0.36)],
        ang_start_deg=68.0, ang_end_deg=292.0, segs_arc=32,
        center=(0.0, 0.04, 0.0), mat="mkl_pearl_ceramic", bucket="smooth",
    )
    # External horizontal titanium rib bands & rear vertical cryo cooling spine
    for rz in (0.56, 1.06, 1.56, 2.04):
        b.arc_extrude_profile(
            [(0.555, rz - 0.032), (0.605, rz - 0.022), (0.605, rz + 0.022), (0.555, rz + 0.032)],
            ang_start_deg=72.0, ang_end_deg=288.0, segs_arc=28,
            center=(0.0, 0.04, 0.0), mat="mk_armor_hull", bucket="mech",
        )
    # Left & right vertical beveled door jamb pillars with machined hinge knuckles
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 0.46, -0.14, 1.28), (0.12, 0.16, 1.92), cut=0.024, mat="mk_gunmetal", bucket="plate")
        b.box((sx * 0.43, -0.225, 1.28), (0.022, 0.016, 1.72), "mk_emissive_cyan", bucket="raw")
        for hz in (0.64, 1.28, 1.92):
            b.cylinder((sx * 0.51, -0.16, hz), 0.032, 0.10, "mk_chrome", segs=12, bucket="mech")

    # 3. Detailed interior contoured ergonomic upright recovery cradle (visible through curved glass!)
    b.chamfer_box((0.0, 0.24, 1.26), (0.62, 0.16, 1.66), cut=0.04, mat="mk_armor_hull", bucket="plate")
    b.contoured_cushion((0.0, 0.12, 1.18), 0.52, 0.88, 0.11, bolster_h=0.035, curve_y=0.02, nx=8, ny=10, mat="mkl_fabric_slate", rot=(math.pi * 0.5, 0.0, 0.0))
    b.contoured_cushion((0.0, 0.13, 1.82), 0.36, 0.30, 0.10, bolster_h=0.025, curve_y=0.02, nx=8, ny=8, mat="mkl_fabric_cream", rot=(math.pi * 0.5, 0.0, 0.0))
    # Ergonomic shoulder cradle bolsters + interior footrest deck
    for sx in (-0.24, 0.24):
        b.chamfer_box((sx, 0.05, 1.54), (0.09, 0.18, 0.26), cut=0.025, mat="mkl_med_teal", bucket="mech")
    b.chamfer_box((0.0, 0.04, 0.38), (0.64, 0.52, 0.06), cut=0.05, mat="mk_gunmetal", bucket="mech")
    # Overhead internal cryo misting halo ring & glowing cyan ring light
    b.ring((0.0, 0.02, 2.08), 0.34, 0.28, 0.035, "mk_chrome", segs=24, bucket="mech")
    b.ring((0.0, 0.02, 2.06), 0.31, 0.285, 0.018, "mk_emissive_cyan", segs=24, bucket="raw")

    # 4. Open-view armored cryo containment door frame w/ slim chrome retaining ribs & optical status rim (ZERO glass!)
    for ang_deg in (-42.0, -14.0, 14.0, 42.0):
        a = math.radians(ang_deg)
        rx = math.sin(a) * 0.482
        ry = 0.04 - math.cos(a) * 0.482
        b.cylinder((rx, ry, 1.26), 0.008, 1.78, "mk_chrome", segs=10, bucket="smooth")
    for rz_bar in (0.88, 1.64):
        b.arc_extrude_profile(
            [(0.474, rz_bar - 0.012), (0.494, rz_bar - 0.012), (0.494, rz_bar + 0.012), (0.474, rz_bar + 0.012)],
            ang_start_deg=-64.0, ang_end_deg=64.0, segs_arc=26,
            center=(0.0, 0.04, 0.0), mat="mk_gunmetal", bucket="fine",
        )
    # Upper & lower machined titanium door rim bezels + vertical locking handle on right
    for rz in (0.37, 2.15):
        b.arc_extrude_profile(
            [(0.455, rz - 0.03), (0.515, rz - 0.03), (0.515, rz + 0.03), (0.455, rz + 0.03)],
            ang_start_deg=-66.0, ang_end_deg=66.0, segs_arc=26,
            center=(0.0, 0.04, 0.0), mat="mk_armor_hull", bucket="mech",
        )
    # Heavy vertical chrome latch bar on front-right edge
    b.tube((0.36, -0.34, 1.02), (0.36, -0.34, 1.48), 0.018, "mk_chrome", segs=12, bucket="smooth")
    for hz in (1.06, 1.44):
        b.tube((0.34, -0.28, hz), (0.36, -0.34, hz), 0.015, "mk_gunmetal", segs=10, bucket="smooth")

    # 5. Twin pressurized external cryo coolant canisters flanking left & right w/ gauges & braided hoses!
    for sx in (-1.0, 1.0):
        tx, ty = sx * 0.66, 0.08
        b.lathe(
            [(0.02, 0.34), (0.11, 0.38), (0.145, 0.48), (0.145, 1.48), (0.11, 1.58), (0.045, 1.64), (0.045, 1.72)],
            center=(tx, ty, 0.0), segs=22, mat="mkl_med_teal", bucket="smooth", closed=False,
        )
        for cz in (0.62, 1.02, 1.38):
            b.ring((tx, ty, cz), 0.156, 0.144, 0.042, "mk_gunmetal", segs=20, bucket="mech")
            b.box((sx * 0.54, ty, cz), (0.14, 0.06, 0.045), "mk_armor_hull", bucket="fine")
        b.cylinder((tx, ty, 1.74), 0.036, 0.06, "mk_chrome", segs=12, bucket="fine")
        b.pressure_gauge((tx, ty - 0.15, 1.32), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.042, glow_mat="mk_emissive_cyan")
        b.bezier_hose(
            (tx, ty, 1.76), (tx, ty + 0.04, 1.98), (sx * 0.48, ty + 0.06, 2.08), (sx * 0.42, 0.08, 2.02),
            radius=0.020, segs=14, ring_segs=10, mat="mk_upholstery", clamp_mat="mk_chrome", n_clamps=1,
        )
        b.bezier_hose(
            (tx, ty - 0.06, 0.44), (tx, ty - 0.14, 0.30), (sx * 0.52, -0.10, 0.24), (sx * 0.44, -0.06, 0.24),
            radius=0.022, segs=14, ring_segs=10, mat="mk_chrome", clamp_mat="mk_gunmetal", n_clamps=1,
        )

    # 6. Domed top cryo compressor crown + angled status display bezel (`medbay_bio` + `airlock_pressurized`)!
    b.chamfer_box((0.0, 0.02, 2.34), (1.18, 1.06, 0.24), cut=0.16, mat="mkl_pearl_ceramic", bucket="plate")
    b.chamfer_box((0.0, 0.06, 2.49), (0.86, 0.78, 0.10), cut=0.12, mat="mk_gunmetal", bucket="mech")
    b.ring((0.0, 0.04, 2.55), 0.24, 0.16, 0.05, "mk_armor_hull", segs=20, bucket="mech")
    b.cylinder((0.0, 0.04, 2.55), 0.14, 0.03, "mkl_emissive_green", segs=18, bucket="raw")
    # Front angled OLED status console bezel + Wave 6G Tier-3 hinges, keypad, MFD, hoses & step grate
    pal = _T3_LIVING_PALETTE
    t3.add_recessed_mfd_bezel_screen(
        b, center=(0.0, -0.50, 2.34), width=0.62, height=0.22, depth=0.068,
        tile="medbay_bio", hood_depth=0.032, rot=(math.radians(14.0), 0.0, 0.0),
        bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_cyan", palette=pal,
    )
    t3.add_keypad_access_terminal(
        b, center=(0.54, -0.22, 1.36), width=0.18, height=0.28, depth=0.042,
        rot=(0.0, 0.0, math.pi * 0.5), palette=pal,
    )
    for hz in (0.64, 1.92):
        t3.add_hinge_knuckle_pin(
            b, center=(-0.49, -0.16, hz), length=0.16, leaf_w=0.044, leaf_t=0.010, knuckle_r=0.014,
            knuckles=5, palette=pal,
        )
    t3.add_compression_latch_handle(
        b, center=(0.45, -0.20, 1.24), width=0.10, height=0.18, depth=0.030, paddle_mat="accent", palette=pal,
    )
    t3.add_grated_trench_frame(
        b, center=(0.0, -0.56, 0.172), length=0.68, width=0.20, depth=0.032, bar_pitch=0.055, palette=pal,
    )
    t3.add_braided_hose_loom(
        b, p0=(-0.64, 0.08, 1.72), p1=(-0.64, 0.12, 1.98), p2=(-0.48, 0.12, 2.08), p3=(-0.42, 0.08, 2.02),
        radius=0.016, strands=2, segs=14, ring_segs=8, n_clamps=2, palette=pal,
    )


def build_mkl_med_cabinet_wall_4m(b: LivingCivicMicroBuilder) -> None:
    """3. 4m recessed clinical wall unit w/ backlit glass vial shelves, stainless drawer bank & illuminated medical badge."""
    # 1. Outer 4m chamfered brushed-titanium & pearl-white clinical wall chassis (Z=0..2.58, Y=-0.34..+0.34)
    b.chamfer_box((0.0, 0.28, 1.29), (4.00, 0.14, 2.58), cut=0.03, mat="mkl_pearl_ceramic", bucket="plate")
    # Left & right vertical structural jamb pilasters + top soffit fascia
    for sx in (-1.92, 1.92):
        b.chamfer_box((sx, 0.0, 1.29), (0.16, 0.70, 2.58), cut=0.028, mat="mk_armor_hull", bucket="heavy")
        b.box((sx - math.copysign(0.082, sx), -0.30, 1.29), (0.016, 0.018, 2.28), "mk_emissive_cyan", bucket="raw")
    b.chamfer_box((0.0, -0.02, 2.44), (3.84, 0.72, 0.28), cut=0.032, mat="mkl_pearl_ceramic", bucket="plate")
    b.box((0.0, -0.35, 2.29), (3.62, 0.024, 0.022), "mk_emissive_warm", bucket="raw")

    # 2. Upper illuminated 3D medical cross badge & green clinical status strips on header soffit!
    b.chamfer_box((0.0, -0.37, 2.44), (0.48, 0.04, 0.22), cut=0.015, mat="mk_gunmetal", bucket="mech")
    b.box((0.0, -0.392, 2.44), (0.14, 0.022, 0.044), "mk_accent_red", bucket="fine")
    b.box((0.0, -0.392, 2.44), (0.044, 0.022, 0.14), "mk_accent_red", bucket="fine")
    for sx in (-1.15, 1.15):
        b.box((sx, -0.382, 2.44), (0.72, 0.014, 0.026), "mkl_emissive_green", bucket="raw")

    # 3. Lower stainless & pearl-white drawer bank (Z=0.0..0.90) with 12 chamfered drawers & bar pulls
    b.box((0.0, 0.02, 0.055), (3.68, 0.58, 0.11), "mk_gunmetal", bucket="heavy")
    b.box((0.0, -0.275, 0.08), (3.56, 0.014, 0.018), "mk_emissive_cyan", bucket="raw")
    b.box((0.0, 0.0, 0.50), (3.68, 0.66, 0.78), "mkl_pearl_ceramic", bucket="plate")
    # 4 columns x 3 rows of stainless-trimmed supply drawers
    for ci in range(4):
        cx = -1.36 + ci * 0.905
        for ri, (dz, dh) in enumerate(((0.24, 0.20), (0.48, 0.22), (0.73, 0.22))):
            dmat = "mk_armor_hull" if ri == 2 else "mkl_pearl_ceramic"
            b.chamfer_box((cx, -0.335, dz), (0.84, 0.042, dh - 0.022), cut=0.010, mat=dmat, bucket="mech")
            # Chrome tubular drawer pull + tiny status tag
            b.tube((cx - 0.18, -0.372, dz + 0.03), (cx + 0.18, -0.372, dz + 0.03), 0.009, "mk_chrome", segs=10, bucket="smooth")
            for px in (-0.16, 0.16):
                b.tube((cx + px, -0.345, dz + 0.03), (cx + px, -0.372, dz + 0.03), 0.007, "mk_gunmetal", segs=8, bucket="smooth")
            b.box((cx + 0.30, -0.358, dz + 0.03), (0.09, 0.008, 0.024), "mkl_med_teal", bucket="fine")

    # 4. Clinical prep countertop (Z=0.90..0.96) + recessed stainless sink, gooseneck faucet & backsplash UI screen!
    b.chamfer_box((0.0, -0.02, 0.93), (3.72, 0.72, 0.065), cut=0.016, mat="mk_ceramic_tile", bucket="plate")
    # Recessed stainless wash basin (right side X=+1.18) + curved gooseneck chrome faucet
    b.chamfer_box((1.18, -0.02, 0.955), (0.58, 0.42, 0.035), cut=0.035, mat="mk_chrome", bucket="mech")
    b.box((1.18, -0.02, 0.958), (0.48, 0.32, 0.022), "mk_gunmetal", bucket="fine")
    b.bezier_hose(
        (1.18, 0.18, 0.97), (1.18, 0.18, 1.24), (1.18, -0.04, 1.28), (1.18, -0.04, 1.14),
        radius=0.014, segs=14, ring_segs=10, mat="mk_chrome", clamp_mat="mk_gunmetal", n_clamps=0, add_fittings=False,
    )
    b.cylinder((1.18, 0.18, 0.99), 0.028, 0.04, "mk_chrome", segs=12, bucket="fine")
    # Central wall Tier-3 MFD telemetry screen embedded in clinical backsplash (X=0.0, Z=1.18)
    pal = _T3_LIVING_PALETTE
    t3.add_recessed_mfd_bezel_screen(
        b, center=(0.0, 0.19, 1.18), width=0.82, height=0.34, depth=0.052,
        tile="medbay_bio", hood_depth=0.028, bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_cyan", palette=pal,
    )
    # Countertop bio-analyzer box & sample rack (left side X=-1.24, 100% OPAQUE vials — ZERO glass!)
    b.chamfer_box((-1.26, 0.02, 1.07), (0.42, 0.30, 0.22), cut=0.02, mat="mkl_pearl_ceramic", bucket="mech")
    b.atlas_quad((-1.26, -0.133, 1.09), 0.28, 0.13, atlas="ui", region="hydroponic", facing="-Y")
    for vi in range(5):
        b.bottle_or_vial((-0.82 + vi * 0.062, -0.08, 0.962), height=0.14, radius=0.018, body_mat="mk_chrome", liquid_mat="mk_emissive_cyan" if vi % 2 == 0 else "mkl_emissive_green", segs=10)

    # 5. Upper triple-bay backlit open-cage pharmaceutical cabinets (Z=1.44..2.26, ZERO translucent glass!)
    b.box((0.0, 0.24, 1.85), (3.68, 0.06, 0.84), "mkl_pearl_ceramic", bucket="plate")
    b.box((0.0, 0.05, 1.44), (3.68, 0.44, 0.05), "mkl_pearl_ceramic", bucket="plate")
    b.box((0.0, 0.05, 2.26), (3.68, 0.44, 0.05), "mkl_pearl_ceramic", bucket="plate")
    for dx in (-1.80, -0.60, 0.60, 1.80):
        b.chamfer_box((dx, 0.05, 1.85), (0.09, 0.44, 0.84), cut=0.014, mat="mk_armor_hull", bucket="mech")
    for bay_i, bx in enumerate((-1.20, 0.0, 1.20)):
        # Recessed backlit interior light panel along top & rear upper strip so every vial glows cleanly!
        b.box((bx, 0.05, 2.22), (1.06, 0.24, 0.018), "mk_emissive_warm", bucket="raw")
        b.box((bx, 0.195, 1.85), (1.06, 0.016, 0.72), "mkl_pearl_ceramic", bucket="fine")
        b.box((bx, 0.182, 2.08), (1.02, 0.012, 0.036), "mk_emissive_cyan", bucket="raw")
        b.box((bx, 0.182, 1.76), (1.02, 0.012, 0.036), "mk_emissive_warm", bucket="raw")
        # 2 internal anodized titanium shelves packed with opaque insulated ampoules & color-coded medical supply kits!
        for sz in (1.56, 1.88):
            b.box((bx, 0.02, sz), (1.08, 0.34, 0.018), "mk_armor_hull", bucket="mech")
            b.cylinder((bx, -0.158, sz + 0.06), 0.006, 1.04, "mk_chrome", segs=8, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            if bay_i != 1:
                for vi in range(7):
                    vx = bx - 0.42 + vi * 0.14
                    lmat = ("mk_emissive_cyan", "mkl_emissive_green", "mk_emissive_amber")[((bay_i + vi) % 3)]
                    b.bottle_or_vial((vx, 0.00, sz + 0.012), height=0.20, radius=0.028, body_mat="mk_chrome" if vi % 2 == 0 else "mkl_pearl_ceramic", liquid_mat=lmat, segs=12)
            else:
                # Middle bay: neatly stacked sealed sterile medkit cases & serum packs
                for ci in range(3):
                    cx = bx - 0.34 + ci * 0.34
                    cmat = "mk_accent_red" if ci == 1 else "mkl_med_teal"
                    b.chamfer_box((cx, 0.00, sz + 0.105), (0.26, 0.24, 0.18), cut=0.018, mat=cmat, bucket="mech")
                    b.box((cx, -0.122, sz + 0.105), (0.09, 0.012, 0.026), "mkl_pearl_ceramic", bucket="fine")
                    b.box((cx, -0.122, sz + 0.105), (0.026, 0.012, 0.09), "mkl_pearl_ceramic", bucket="fine")
        # Thin perimeter aluminum frame + open chrome retainer grille + Tier-3 knuckle hinges & pull handle!
        for sy_z in (1.49, 2.21):
            b.box((bx, -0.165, sy_z), (1.10, 0.028, 0.036), "mk_armor_hull", bucket="mech")
        for sx_e in (-0.535, 0.535):
            b.box((bx + sx_e, -0.165, 1.85), (0.036, 0.028, 0.72), "mk_armor_hull", bucket="mech")
        for vx_bar in (-0.28, 0.0, 0.28):
            b.cylinder((bx + vx_bar, -0.165, 1.85), 0.006, 0.68, "mk_chrome", segs=8, bucket="smooth")
        b.tube((bx + 0.44, -0.195, 1.72), (bx + 0.44, -0.195, 1.98), 0.009, "mk_chrome", segs=10, bucket="smooth")
        t3.add_hinge_knuckle_pin(
            b, center=(bx - 0.54, -0.175, 1.85), length=0.18, leaf_w=0.042, leaf_t=0.009, knuckle_r=0.012,
            knuckles=5, palette=pal,
        )
    # Wave 6G Tier-3 recessed drawer pull fronts & clinical power junction box
    for cx in (-1.36, -0.455, 0.45, 1.355):
        t3.add_recessed_drawer_pull_front(
            b, center=(cx, -0.340, 0.73), width=0.80, height=0.18, thick=0.022,
            front_mat="hull", pull_mat="chrome", palette=pal,
        )
    t3.add_cable_gland_junction_box(
        b, center=(1.62, 0.20, 1.18), width=0.22, height=0.18, depth=0.065, glands_bottom=2, glands_side=0, palette=pal,
    )


def build_mkl_surgical_instrument_trolley(b: LivingCivicMicroBuilder) -> None:
    """4. Wheeled stainless-and-ceramic rolling medical cart w/ articulated overhead exam lamp, multi-tier trays & diagnostic screen."""
    # 1. 4 detailed swiveling dual-wheel hospital casters (Z=0..0.14)
    for sx in (-0.42, 0.42):
        for sy in (-0.25, 0.25):
            # Twin rubber caster wheels + chrome fork yoke + foot brake tab
            for wy in (-0.018, 0.018):
                b.cylinder((sx, sy + wy, 0.048), 0.048, 0.018, "mk_upholstery", segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
                b.cylinder((sx, sy + wy, 0.048), 0.024, 0.022, "mk_chrome", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
            b.chamfer_box((sx, sy, 0.092), (0.056, 0.068, 0.056), cut=0.010, mat="mk_chrome", bucket="mech")
            b.cylinder((sx, sy, 0.13), 0.022, 0.04, "mk_gunmetal", segs=12, bucket="fine")

    # 2. Tubular stainless frame legs, curved ergonomic push-handles & 3 chamfered ceramic-and-steel trays!
    for sx in (-0.42, 0.42):
        for sy in (-0.25, 0.25):
            b.tube((sx, sy, 0.14), (sx, sy, 0.96), 0.018, "mk_chrome", segs=12, bucket="smooth")
        # Raised curved ergonomic push-handle on left & right ends
        b.tube((sx, -0.25, 0.96), (sx + math.copysign(0.08, sx), -0.25, 1.04), 0.016, "mk_chrome", segs=10, bucket="smooth")
        b.tube((sx, 0.25, 0.96), (sx + math.copysign(0.08, sx), 0.25, 1.04), 0.016, "mk_chrome", segs=10, bucket="smooth")
        b.tube((sx + math.copysign(0.08, sx), -0.25, 1.04), (sx + math.copysign(0.08, sx), 0.25, 1.04), 0.017, "mkl_med_teal", segs=12, bucket="smooth")

    # 3 stacked chamfered trays (Z=0.22, 0.56, 0.90) with raised spill-lip rims
    for tz in (0.22, 0.56, 0.90):
        b.chamfer_box((0.0, 0.0, tz), (0.94, 0.60, 0.045), cut=0.028, mat="mkl_pearl_ceramic", bucket="plate")
        # Raised stainless perimeter lip rail
        for sy in (-0.285, 0.285):
            b.box((0.0, sy, tz + 0.032), (0.88, 0.022, 0.032), "mk_chrome", bucket="fine")
        for sx in (-0.455, 0.455):
            b.box((sx, 0.0, tz + 0.032), (0.022, 0.54, 0.032), "mk_chrome", bucket="fine")
    # Slide-out central sterile instrument drawer under top tray (Z=0.76..0.86)
    b.chamfer_box((0.0, 0.0, 0.80), (0.84, 0.54, 0.11), cut=0.018, mat="mkl_med_teal", bucket="mech")
    b.tube((-0.14, -0.295, 0.80), (0.14, -0.295, 0.80), 0.008, "mk_chrome", segs=10, bucket="smooth")

    # 3. Richly detailed medical clutter across all 3 trays!
    # Top tray (Z=0.925): sterile surgical tray mat + scalpels/forceps + laser suture wand + kidney dish + 6 serum vials
    b.box((-0.12, -0.02, 0.928), (0.50, 0.38, 0.008), "mkl_fabric_slate", bucket="fine")
    for ii in range(6):
        ix = -0.32 + ii * 0.068
        b.cylinder((ix, -0.02, 0.940), 0.006, 0.22, "mk_chrome", segs=8, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.06))
        b.box((ix, -0.14, 0.940), (0.012, 0.048, 0.005), "mk_armor_hull", bucket="fine")
    # Stainless surgical kidney basin + glowing blue laser-scalpel wand
    b.ring((0.26, -0.10, 0.948), 0.11, 0.075, 0.042, "mk_chrome", segs=20, bucket="mech")
    b.cylinder((0.26, -0.10, 0.930), 0.095, 0.012, "mk_chrome", segs=18, bucket="fine")
    b.cylinder((0.12, 0.14, 0.945), 0.014, 0.22, "mkl_pearl_ceramic", segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.35))
    b.cylinder((0.23, 0.18, 0.945), 0.007, 0.04, "mk_emissive_cyan", segs=10, bucket="raw", rot=(0.0, math.pi * 0.5, 0.35))
    # Rack of 5 glowing opaque anesthetic ampoules at back-right of top tray (ZERO glass!)
    b.chamfer_box((0.28, 0.15, 0.952), (0.24, 0.10, 0.052), cut=0.008, mat="mk_gunmetal", bucket="fine")
    for vi in range(5):
        b.bottle_or_vial((0.19 + vi * 0.045, 0.15, 0.955), height=0.11, radius=0.014, body_mat="mk_chrome", liquid_mat="mk_emissive_cyan" if vi % 2 == 0 else "mkl_emissive_green", segs=8)

    # Mid tray (Z=0.585): bio-med field kit case, coiled clinical IV tubing & pressurized med-foam cylinder
    b.chamfer_box((-0.20, 0.02, 0.655), (0.34, 0.26, 0.14), cut=0.018, mat="mk_accent_red", bucket="mech")
    b.box((-0.20, -0.112, 0.655), (0.09, 0.012, 0.026), "mkl_pearl_ceramic", bucket="fine")
    b.box((-0.20, -0.112, 0.655), (0.026, 0.012, 0.09), "mkl_pearl_ceramic", bucket="fine")
    b.helical_coil((0.20, -0.04, 0.615), 0.085, 0.05, 3.0, 0.009, steps_per_turn=16, ring_segs=6, mat="mk_accent_blue")
    b.cylinder((0.28, 0.14, 0.68), 0.052, 0.18, "mkl_med_teal", segs=16, bucket="smooth")
    b.cylinder((0.28, 0.14, 0.785), 0.018, 0.04, "mk_chrome", segs=10, bucket="fine")

    # Lower tray (Z=0.245): portable medical defibrillator / bio-power pack w/ coiled electrode cable
    b.chamfer_box((-0.14, 0.0, 0.36), (0.44, 0.34, 0.22), cut=0.024, mat="mk_gunmetal", bucket="mech")
    b.box((-0.14, -0.175, 0.40), (0.24, 0.012, 0.032), "mkl_emissive_green", bucket="raw")
    b.helical_coil((0.24, 0.0, 0.30), 0.10, 0.08, 3.2, 0.012, steps_per_turn=16, ring_segs=8, mat="mk_upholstery")
    # Wave 6G Tier-3 recessed drawer front, power junction box, lamp emitter optics & diagnostic MFD tablet
    pal = _T3_LIVING_PALETTE
    t3.add_recessed_drawer_pull_front(
        b, center=(0.0, -0.275, 0.80), width=0.78, height=0.10, thick=0.020,
        front_mat="mkl_med_teal", pull_mat="chrome", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, center=(-0.14, -0.16, 0.34), width=0.20, height=0.14, depth=0.055, glands_bottom=2, glands_side=0, palette=pal,
    )

    # 4. Articulated double-jointed overhead surgical LED exam lamp rising from back-left mast (Z=0.92..1.98)!
    b.cylinder((-0.38, 0.22, 1.30), 0.024, 0.72, "mk_chrome", segs=14, bucket="smooth")
    b.sphere((-0.38, 0.22, 1.66), 0.038, "mk_gunmetal", u_segs=12, v_segs=10, bucket="mech")
    b.tube((-0.38, 0.22, 1.66), (-0.16, 0.04, 1.94), 0.016, "mkl_pearl_ceramic", segs=12, bucket="smooth")
    b.sphere((-0.16, 0.04, 1.94), 0.034, "mk_gunmetal", u_segs=12, v_segs=10, bucket="mech")
    b.tube((-0.16, 0.04, 1.94), (0.04, -0.06, 1.82), 0.015, "mk_chrome", segs=12, bucket="smooth")
    # Sculpted circular petal surgical exam lamp head w/ 6 LED emitter pods & central sterile handle!
    b.push_xform(Matrix.Translation(Vector((0.04, -0.06, 1.78))) @ Euler((math.radians(-14.0), math.radians(10.0), 0.0), "XYZ").to_matrix().to_4x4())
    b.lathe([(0.02, 0.08), (0.14, 0.06), (0.24, 0.015), (0.25, -0.015), (0.22, -0.025), (0.04, -0.015)], segs=26, mat="mkl_pearl_ceramic", bucket="smooth", closed=False)
    b.ring((0.0, 0.0, -0.015), 0.245, 0.215, 0.022, "mkl_med_teal", segs=24, bucket="mech")
    for li in range(6):
        a = li * math.pi / 3.0
        b.cylinder((math.cos(a) * 0.135, math.sin(a) * 0.135, -0.022), 0.044, 0.014, "mk_emissive_warm", segs=14, bucket="raw")
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, 0.0, -0.012), radius=0.075, height=0.042, rot=(math.pi, 0.0, 0.0),
        housing_mat="gunmetal", ring_mat="chrome", emitter_mat="emi_warm", palette=pal,
    )
    b.cylinder((0.0, 0.0, -0.075), 0.016, 0.11, "mk_chrome", segs=12, bucket="smooth")
    b.pop_xform()

    # 5. Compact tilted side diagnostic Tier-3 MFD tablet on articulated arm (mapped to MED-14!)
    b.tube((0.40, 0.22, 0.94), (0.48, 0.14, 1.24), 0.014, "mk_chrome", segs=10, bucket="smooth")
    b.push_xform(Matrix.Translation(Vector((0.50, 0.08, 1.28))) @ Matrix.Rotation(math.radians(24.0), 4, "Z"))
    t3.add_recessed_mfd_bezel_screen(
        b, center=(0.0, 0.0, 0.0), width=0.38, height=0.28, depth=0.044,
        tile="medbay_bio", hood_depth=0.024, rot=(math.radians(-18.0), 0.0, 0.0),
        bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_cyan", palette=pal,
    )
    b.pop_xform()


def build_mkl_decon_airlock_arch(b: LivingCivicMicroBuilder) -> None:
    """5. Walk-through pressurized bio-decontamination portal w/ misting nozzles, UV light bars, ribbed floor drain & status badge."""
    # 1. Beveled walk-through floor sump deck w/ recessed 3D ribbed floor drain grate (`mk_grate`) & entry ramps!
    b.chamfer_box((0.0, 0.0, 0.055), (2.76, 1.44, 0.11), cut=0.06, mat="mk_gunmetal", bucket="heavy")
    # Sloped walk-in entry/exit threshold ramps (-Y and +Y)
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * 0.78, 0.036), (1.96, 0.22, 0.055), "mk_armor_hull", bucket="mech", rot=(sy * math.radians(14.0), 0.0, 0.0))
        b.box((0.0, sy * 0.72, 0.095), (1.84, 0.035, 0.012), "mk_hazard_yellow", bucket="fine")
    # Recessed dark stainless sump under open 3D floor drain grate + glowing cyan decon rinse line
    b.box((0.0, 0.0, 0.075), (1.74, 1.08, 0.025), "mk_steel_dark", bucket="fine")
    b.box((0.0, 0.0, 0.092), (1.62, 0.12, 0.010), "mk_emissive_cyan", bucket="raw")
    b.perforated_grate((0.0, 0.0, 0.105), 1.72, 1.06, thick=0.024, cell_x=0.12, cell_y=0.09, bar_t=0.014, mat="mk_grate", frame_mat="mk_gunmetal")

    # 2. Heavy twin chamfered pearl-ceramic & gunmetal portal piers + octagonal pressurized decon tunnel arch (Z=0.10..2.86)!
    for sx in (-1.0, 1.0):
        px = sx * 1.18
        b.chamfer_box((px, 0.0, 1.44), (0.48, 1.38, 2.68), cut=0.055, mat="mkl_pearl_ceramic", bucket="plate")
        b.chamfer_box((px + sx * 0.22, 0.0, 1.44), (0.09, 1.18, 2.44), cut=0.028, mat="mk_armor_hull", bucket="mech")
        # 3 heavy structural portal rib hoops stepping along Y inside the decon chamber
        for ry in (-0.54, 0.0, 0.54):
            b.chamfer_box((px - sx * 0.22, ry, 1.44), (0.10, 0.14, 2.48), cut=0.018, mat="mk_gunmetal", bucket="mech")
        # Vertical recessed UV bio-sterilization light bars (`mkl_emissive_uv`) behind protective stainless bars!
        for ry in (-0.27, 0.27):
            b.box((px - sx * 0.245, ry, 1.38), (0.032, 0.12, 1.88), "mkl_emissive_uv", bucket="raw")
            for gz in range(8):
                b.box((px - sx * 0.268, ry, 0.54 + gz * 0.24), (0.016, 0.15, 0.018), "mk_chrome", bucket="fine")
        # External vertical disinfectant pressurized reserve tank bolted to outer side pier!
        b.lathe(
            [(0.02, 0.24), (0.11, 0.28), (0.13, 0.36), (0.13, 1.24), (0.10, 1.32), (0.04, 1.38)],
            center=(px + sx * 0.36, 0.0, 0.0), segs=18, mat="mkl_med_teal", bucket="smooth", closed=False,
        )
        for cz in (0.52, 1.02):
            b.ring((px + sx * 0.36, 0.0, cz), 0.142, 0.13, 0.036, "mk_gunmetal", segs=16, bucket="mech")
        b.pressure_gauge((px + sx * 0.36, -0.14, 0.92), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.040, glow_mat="mk_emissive_cyan")
        b.bezier_hose(
            (px + sx * 0.36, 0.0, 1.38), (px + sx * 0.38, 0.0, 2.15), (px + sx * 0.18, 0.0, 2.52), (px - sx * 0.06, 0.0, 2.52),
            radius=0.024, segs=16, ring_segs=10, mat="mk_chrome", clamp_mat="mk_gunmetal", n_clamps=2,
        )

    # 3. Overhead decon header arch lintel, misting nozzle array & crisp `airlock_pressurized` badge!
    b.chamfer_box((0.0, 0.0, 2.62), (2.86, 1.44, 0.44), cut=0.06, mat="mkl_pearl_ceramic", bucket="plate")
    b.chamfer_box((0.0, 0.0, 2.86), (2.42, 1.08, 0.10), cut=0.04, mat="mk_gunmetal", bucket="mech")
    # Corner 45-degree chamfer knee braces inside archway
    for sx in (-1.0, 1.0):
        b.beam((sx * 0.92, -0.54, 2.12), (sx * 0.62, -0.54, 2.42), 0.10, 0.14, "mk_gunmetal", bucket="mech")
        b.beam((sx * 0.92, 0.54, 2.12), (sx * 0.62, 0.54, 2.42), 0.10, 0.14, "mk_gunmetal", bucket="mech")
    # 8 angled overhead stainless misting spray nozzles fed by overhead chrome manifold pipes!
    for ny in (-0.36, 0.36):
        b.tube((-0.86, ny, 2.38), (0.86, ny, 2.38), 0.018, "mk_chrome", segs=12, bucket="smooth")
        for nx in (-0.64, -0.22, 0.22, 0.64):
            b.cylinder((nx, ny, 2.33), 0.024, 0.05, "mk_gunmetal", segs=12, bucket="fine")
            b.cylinder((nx, ny, 2.28), 0.014, 0.045, "mk_chrome", segs=12, bucket="fine", r_top=0.022)
            b.cylinder((nx, ny, 2.252), 0.009, 0.010, "mk_emissive_cyan", segs=10, bucket="raw")
    # Front & back crisp `airlock_pressurized` illuminated signage lintels + green clearance strips
    for sy, face in ((-1.0, "-Y"), (1.0, "+Y")):
        b.chamfer_box((0.0, sy * 0.72, 2.62), (1.36, 0.06, 0.34), cut=0.018, mat="mk_gunmetal", bucket="mech")
        b.atlas_quad((0.0, sy * 0.755, 2.62), 1.24, 0.26, atlas="signage", region="airlock_pressurized", facing=face)
        b.box((-0.92, sy * 0.735, 2.62), (0.34, 0.020, 0.042), "mkl_emissive_green", bucket="raw")
        b.box((0.92, sy * 0.735, 2.62), (0.34, 0.020, 0.042), "mkl_emissive_green", bucket="raw")
    # Front-right biometric decon control panel (`airlock_status`) + Wave 6G Tier-3 trench grate, valves, hoses & seams
    pal = _T3_LIVING_PALETTE
    t3.add_recessed_mfd_bezel_screen(
        b, center=(1.16, -0.71, 1.46), width=0.28, height=0.26, depth=0.055,
        tile="airlock_status", hood_depth=0.028, bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_cyan", palette=pal,
    )
    t3.add_keypad_access_terminal(
        b, center=(1.16, -0.71, 1.12), width=0.18, height=0.26, depth=0.045, palette=pal,
    )
    t3.add_grated_trench_frame(
        b, center=(0.0, 0.0, 0.112), length=1.70, width=1.02, depth=0.042, bar_pitch=0.072, palette=pal,
    )
    for sx in (-1.0, 1.0):
        t3.add_rotary_handwheel_valve(
            b, center=(sx * 1.54, -0.13, 0.72), radius=0.075, spokes=5, stem_h=0.08,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", palette=pal,
        )
        t3.add_rivet_seam_strip(
            b, (sx * 1.18, -0.692, 0.28), (sx * 1.18, -0.692, 2.34), width=0.040, thick=0.008,
            pitch=0.18, up=(0.0, -1.0, 0.0), strip_mat="frame", palette=pal,
        )
    t3.add_braided_hose_loom(
        b, p0=(-1.54, 0.0, 1.38), p1=(-1.56, 0.0, 2.12), p2=(-1.36, 0.0, 2.48), p3=(-1.12, 0.0, 2.48),
        radius=0.018, strands=2, segs=16, ring_segs=8, n_clamps=2, palette=pal,
    )


def build_mkl_bio_specimen_cylinder(b: LivingCivicMicroBuilder) -> None:
    """6. Tall floor-standing illuminated glass xenobotany/medical specimen tank w/ titanium manifold, gauges & organic flora."""
    # 1. Heavy octagonal titanium & gunmetal base manifold pedestal (Z=0..0.68)
    b.chamfer_box((0.0, 0.0, 0.07), (1.20, 1.20, 0.14), cut=0.30, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.155), (1.10, 1.10, 0.026), cut=0.28, mat="mkl_emissive_green", bucket="raw")
    b.cylinder((0.0, 0.0, 0.42), 0.52, 0.50, "mkl_pearl_ceramic", segs=24, bucket="plate", r_top=0.49)
    b.ring((0.0, 0.0, 0.67), 0.54, 0.42, 0.085, "mk_armor_hull", segs=28, bucket="mech")
    b.bolt_circle((0.0, 0.0, 0.715), 0.48, 12, bolt_r=0.012, mat="mk_chrome")

    # 3 radial nutrient manifold loops, analog pressure gauges, red handwheel valve & tilted UI touchpad!
    for i in range(3):
        a = math.radians(120 * i + 30)
        ca, sa = math.cos(a), math.sin(a)
        b.bezier_hose(
            (ca * 0.48, sa * 0.48, 0.22), (ca * 0.66, sa * 0.66, 0.28),
            (ca * 0.66, sa * 0.66, 0.54), (ca * 0.48, sa * 0.48, 0.60),
            radius=0.024, segs=14, ring_segs=10, mat="mk_chrome", clamp_mat="mk_gunmetal", n_clamps=1,
        )
    b.pressure_gauge((-0.44, -0.34, 0.46), rot=(math.pi * 0.5, 0.0, -0.65), radius=0.048, glow_mat="mkl_emissive_green")
    b.pressure_gauge((0.44, -0.34, 0.46), rot=(math.pi * 0.5, 0.0, 0.65), radius=0.048, glow_mat="mk_emissive_cyan")
    b.handwheel_valve((0.54, 0.0, 0.44), rot=(0.0, math.pi * 0.5, 0.0), radius=0.095, mat="mk_accent_red")
    # Front tilted Tier-3 bio-telemetry MFD touchpad (`hydroponic`), rotary valve & braided nutrient loop!
    pal = _T3_LIVING_PALETTE
    t3.add_recessed_mfd_bezel_screen(
        b, center=(0.0, -0.56, 0.52), width=0.38, height=0.26, depth=0.065,
        tile="hydroponic", hood_depth=0.028, rot=(math.radians(-30.0), 0.0, 0.0),
        bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_green", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, center=(0.54, 0.0, 0.44), radius=0.095, spokes=5, stem_h=0.09,
        rot=(0.0, math.pi * 0.5, 0.0), wheel_mat="accent_red", palette=pal,
    )
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 0.64), outer_r=0.54, inner_r=0.42, height=0.072, bolt_count=12, gusset_count=4,
        mat="gunmetal", bolt_mat="chrome", palette=pal,
    )

    # 2. Tall open-cage precision cylindrical containment frame (Z=0.68..2.38, 100% OPAQUE Nanite — ZERO glass!)
    b.ring((0.0, 0.0, 0.72), 0.42, 0.34, 0.032, "mk_emissive_cyan", segs=28, bucket="raw")
    for cz_ring in (1.10, 1.54, 1.98):
        b.ring((0.0, 0.0, cz_ring), 0.452, 0.432, 0.022, "mk_chrome", segs=32, bucket="fine")
    for ri in range(8):
        a_rod = ri * (2.0 * math.pi / 8.0)
        b.cylinder((math.cos(a_rod) * 0.445, math.sin(a_rod) * 0.445, 1.53), 0.008, 1.66, "mk_chrome", segs=10, bucket="smooth")
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(a), math.sin(a)
        b.beam((ca * 0.485, sa * 0.485, 0.68), (ca * 0.485, sa * 0.485, 2.40), 0.052, 0.056, "mk_armor_hull", bucket="mech")
        for cz in (1.10, 1.54, 1.98):
            b.chamfer_box((ca * 0.47, sa * 0.47, cz), (0.075, 0.075, 0.055), cut=0.012, mat="mk_gunmetal", bucket="fine", rot=(0.0, 0.0, a))
            b.hex_bolt((ca * 0.515, sa * 0.515, cz), rot=(0.0, math.pi * 0.5, a), radius=0.011, mat="mk_chrome")

    # 3. Sculpted glowing organic xenobotany specimen suspended inside the tank (Z=0.72..2.22)!
    # Nutrient bed substrate mound at base of cylinder
    b.cylinder((0.0, 0.0, 0.77), 0.38, 0.11, "mkl_soil_mulch", segs=22, bucket="smooth", r_top=0.32)
    # Central spiraling bioluminescent botanical trunk + 3 intertwined side tendrils (`tapered_branch_sweep`)
    stem_pts, stem_r = [], []
    for i in range(18):
        t = i / 17.0
        ang = t * math.pi * 2.4
        rad_off = 0.065 * math.sin(t * math.pi)
        stem_pts.append(Vector((math.cos(ang) * rad_off, math.sin(ang) * rad_off, 0.80 + t * 1.32)))
        stem_r.append(0.058 * (1.0 - 0.58 * t) + 0.014 * math.sin(t * math.pi * 4.0))
    b.tapered_branch_sweep(stem_pts, stem_r, ring_segs=10, mat="mkl_bark_palm", bucket="smooth", gnarl=0.14)
    # 3 secondary organic coiled tendrils with glowing bioluminescent spore bulbs!
    for ti in range(3):
        a0 = ti * 2.0 * math.pi / 3.0
        t_pts, t_r = [], []
        for i in range(12):
            t = i / 11.0
            a = a0 + t * 2.1
            rr = 0.07 + 0.16 * math.sin(t * math.pi * 0.85)
            t_pts.append(Vector((math.cos(a) * rr, math.sin(a) * rr, 0.88 + t * 1.12)))
            t_r.append(max(0.008, 0.026 * (1.0 - 0.65 * t)))
        b.tapered_branch_sweep(t_pts, t_r, ring_segs=8, mat="mkl_foliage_lush", bucket="smooth")
        b.sphere(tuple(t_pts[-1]), 0.044, "mkl_emissive_green" if ti % 2 == 0 else "mk_emissive_cyan", u_segs=12, v_segs=10, bucket="raw")
    # 48 lush 3D curved botanical specimen leaves radiating along the submerged core!
    for li in range(48):
        t = 0.08 + 0.86 * (li / 47.0)
        a = li * 2.39996  # golden angle phyllotaxis
        pz = 0.88 + t * 1.16
        r_start = 0.045 * (1.0 - 0.3 * t)
        ldir = (math.cos(a) * 0.88, math.sin(a) * 0.88, 0.25 + 0.35 * math.sin(t * math.pi))
        lmat = "mkl_foliage_palm" if li % 3 == 0 else "mkl_foliage_lush"
        b.sculpted_leaf(
            (math.cos(a) * r_start, math.sin(a) * r_start, pz), ldir,
            length=0.22 + 0.07 * math.sin(t * math.pi), width=0.075, arch=0.042, fold_v=0.014,
            mat=lmat, segs_len=4,
        )
    # Floating tiny glowing bio-bubbles / nutrient spores suspended inside glass
    for bi in range(10):
        a = bi * 1.92
        rr = 0.14 + 0.18 * ((bi * 37 % 10) / 10.0)
        bz = 1.02 + (bi / 10.0) * 1.15
        b.sphere((math.cos(a) * rr, math.sin(a) * rr, bz), 0.016, "mk_emissive_cyan", u_segs=8, v_segs=6, bucket="raw")

    # 4. Domed illuminated upper cap manifold (Z=2.36..2.74) w/ grow-LED halo & pressure relief valve!
    b.ring((0.0, 0.0, 2.38), 0.54, 0.42, 0.085, "mk_armor_hull", segs=28, bucket="mech")
    b.bolt_circle((0.0, 0.0, 2.425), 0.48, 12, bolt_r=0.012, mat="mk_chrome")
    b.ring((0.0, 0.0, 2.34), 0.36, 0.28, 0.024, "mkl_emissive_green", segs=24, bucket="raw")
    b.lathe(
        [(0.50, 2.42), (0.48, 2.52), (0.36, 2.62), (0.16, 2.66), (0.04, 2.68)],
        segs=24, mat="mkl_pearl_ceramic", bucket="smooth", closed=False,
    )
    b.cylinder((0.0, 0.0, 2.70), 0.12, 0.075, "mk_gunmetal", segs=16, bucket="mech")
    b.cylinder((0.0, 0.0, 2.74), 0.065, 0.032, "mk_emissive_cyan", segs=14, bucket="raw")


# ===========================================================================
# GROUP B — CREW QUARTERS, APARTMENTS & HAB LIVING (Parts 7 - 14)
# ===========================================================================

def build_mkl_sleep_bunk_pod_4m(b: LivingCivicMicroBuilder) -> None:
    """7. Built-in 2-tier sci-fi recessed crew bunk module (4m) w/ privacy alcoves, woven bedding, ladder & reading lamps."""
    # 1. Main 4m architectural pearl-ceramic & warm-timber housing (left 2.86m = 2-tier bunks; right 1.14m = wardrobe tower)
    b.chamfer_box((0.0, 0.56, 1.34), (4.00, 0.14, 2.68), cut=0.03, mat="mkl_pearl_ceramic", bucket="plate")
    b.chamfer_box((0.0, 0.0, 2.58), (4.00, 1.28, 0.20), cut=0.04, mat="mkl_pearl_ceramic", bucket="plate")
    b.chamfer_box((0.0, 0.02, 0.14), (4.00, 1.24, 0.28), cut=0.03, mat="mk_gunmetal", bucket="heavy")
    # Vertical structural bulkhead cheeks (left -1.92, divider +0.94, right +1.92)
    for px in (-1.92, 0.94, 1.92):
        b.chamfer_box((px, 0.0, 1.34), (0.16, 1.28, 2.68), cut=0.032, mat="mkl_pearl_ceramic", bucket="plate")
        b.box((px, -0.642, 1.34), (0.042, 0.018, 2.38), "mkl_warm_timber", bucket="mech")

    # 2. Under-bunk roll-out cargo drawers (X=-1.84..+0.86, Z=0.04..0.34)
    for di in range(3):
        dx = -1.38 + di * 0.88
        b.chamfer_box((dx, -0.60, 0.16), (0.82, 0.07, 0.22), cut=0.014, mat="mk_armor_hull", bucket="mech")
        b.tube((dx - 0.18, -0.66, 0.19), (dx + 0.18, -0.66, 0.19), 0.009, "mk_chrome", segs=10, bucket="smooth")
    b.box((-0.50, -0.60, 0.02), (2.70, 0.02, 0.022), "mk_emissive_warm", bucket="raw")

    # 3. Mid-tier structural deck separating lower & upper berths (Z=1.40) + curved chamfered privacy alcove frames!
    b.chamfer_box((-0.50, 0.0, 1.40), (2.76, 1.26, 0.16), cut=0.03, mat="mkl_pearl_ceramic", bucket="plate")
    b.box((-0.50, -0.635, 1.40), (2.68, 0.022, 0.055), "mkl_warm_timber", bucket="mech")

    # Lower (z_bed=0.30) and Upper (z_bed=1.48) recessed sleeping alcoves with warm timber back lining, bedding & reading lamps!
    for tier_i, (zb, blanket_mat) in enumerate(((0.30, "mkl_fabric_slate"), (1.48, "mkl_fabric_rust"))):
        # Warm architectural walnut acoustic wall slats lining the back of each sleeping alcove
        for si in range(11):
            sx = -1.72 + si * 0.24
            b.box((sx, 0.48, zb + 0.52), (0.14, 0.025, 0.92), "mkl_warm_timber", bucket="mech")
        # Chamfered octagonal privacy arch surround framing each bunk opening (front -Y)
        for sx in (-1.78, 0.80):
            b.chamfer_box((sx, -0.56, zb + 0.52), (0.12, 0.14, 0.98), cut=0.024, mat="mk_armor_hull", bucket="mech")
        # Angled corner chamfers at top of alcove opening for iconic sci-fi capsule silhouette!
        b.beam((-1.78, -0.58, zb + 0.78), (-1.50, -0.58, zb + 1.00), 0.10, 0.14, "mkl_pearl_ceramic", bucket="plate")
        b.beam((0.80, -0.58, zb + 0.78), (0.52, -0.58, zb + 1.00), 0.10, 0.14, "mkl_pearl_ceramic", bucket="plate")
        # Recessed overhead warm cove reading strip + head-end bedside cubby & swivel reading sconce!
        b.box((-0.50, 0.04, zb + 0.99), (2.28, 0.08, 0.022), "mk_emissive_warm", bucket="raw")
        b.chamfer_box((-1.62, 0.34, zb + 0.44), (0.28, 0.22, 0.26), cut=0.018, mat="mk_gunmetal", bucket="mech")
        b.atlas_quad((-1.62, 0.226, zb + 0.48), 0.20, 0.14, atlas="ui", region="subspace_comms", facing="-Y")
        b.cylinder((-1.74, 0.18, zb + 0.68), 0.034, 0.08, "mkl_brushed_gold", segs=14, bucket="fine", rot=(0.4, 0.5, 0.0))
        b.sphere((-1.71, 0.15, zb + 0.65), 0.024, "mk_emissive_warm", u_segs=10, v_segs=8, bucket="raw")

        # Plush contoured matte mattress (`mkl_fabric_cream`), draped blanket & 2 sculpted pillows!
        b.contoured_cushion(
            center=(-0.49, 0.02, zb + 0.12), width=2.42, depth=1.04, thick=0.18,
            bolster_h=0.012, curve_y=0.015, nx=12, ny=8, mat="mkl_fabric_cream",
        )
        # Draped folded woven throw blanket over lower 2/3 of mattress
        b.contoured_cushion(
            center=(-0.12, -0.02, zb + 0.225), width=1.62, depth=1.06, thick=0.055,
            bolster_h=0.008, curve_y=0.018, nx=10, ny=8, mat=blanket_mat,
        )
        # Two plump pillows nestled at head end (-X)
        b.pillow((-1.42, 0.16, zb + 0.26), width=0.44, depth=0.46, thick=0.13, mat="mkl_fabric_cream", rot=(0.0, math.radians(-12.0), 0.08))
        b.pillow((-1.38, -0.22, zb + 0.25), width=0.42, depth=0.42, thick=0.12, mat=blanket_mat, rot=(0.0, math.radians(-10.0), -0.10))

        # Upper tier safety guardrail along front edge
        if tier_i == 1:
            b.tube((-1.58, -0.60, zb + 0.34), (0.04, -0.60, zb + 0.34), 0.016, "mk_chrome", segs=12, bucket="smooth")
            for px in (-1.52, -0.78, -0.02):
                b.tube((px, -0.60, zb + 0.06), (px, -0.60, zb + 0.34), 0.014, "mk_armor_hull", segs=10, bucket="smooth")

    # 4. Angled tubular brushed-titanium climb ladder on front-right of berths (X=+0.28..+0.68)!
    for lx in (0.28, 0.68):
        b.tube((lx, -0.82, 0.02), (lx, -0.64, 1.88), 0.019, "mk_chrome", segs=12, bucket="smooth")
        b.tube((lx, -0.64, 1.88), (lx, -0.52, 1.98), 0.018, "mk_chrome", segs=12, bucket="smooth")
        b.cylinder((lx, -0.82, 0.015), 0.032, 0.03, "mk_gunmetal", segs=12, bucket="fine")
    for ri in range(6):
        t = (ri + 0.7) / 6.2
        ry = -0.82 + t * 0.18
        rz = 0.02 + t * 1.86
        b.chamfer_box((0.48, ry, rz), (0.38, 0.065, 0.024), cut=0.006, mat="mk_armor_hull", bucket="mech")

    # 5. Full-height right-side personal crew wardrobe & gear locker column (X=+1.02..+1.84, Z=0.14..2.48)!
    b.chamfer_box((1.43, -0.58, 1.38), (0.78, 0.06, 2.16), cut=0.018, mat="mk_armor_hull", bucket="plate")
    b.box((1.43, -0.612, 1.96), (0.64, 0.018, 0.24), "mkl_warm_timber", bucket="mech")
    b.louver_slats((1.43, -0.618, 2.26), width=0.58, height=0.22, depth=0.032, count=5, angle_deg=24.0, mat="mk_gunmetal")
    b.tube((1.10, -0.64, 1.18), (1.10, -0.64, 1.56), 0.011, "mk_chrome", segs=10, bucket="smooth")
    b.chamfer_box((1.62, -0.625, 1.44), (0.14, 0.028, 0.22), cut=0.008, mat="mk_gunmetal", bucket="fine")
    b.box((1.62, -0.642, 1.48), (0.09, 0.010, 0.028), "mk_emissive_cyan", bucket="raw")
    # Wave 6G Tier-3 recessed under-bunk drawer fronts, wardrobe louvers, knuckle hinges, latch & keypad!
    pal = _T3_LIVING_PALETTE
    for di in range(3):
        dx = -1.38 + di * 0.88
        t3.add_recessed_drawer_pull_front(
            b, center=(dx, -0.625, 0.16), width=0.80, height=0.20, thick=0.024,
            front_mat="hull", pull_mat="chrome", palette=pal,
        )
    t3.add_angled_louver_vent_grille(
        b, center=(1.43, -0.615, 2.26), width=0.58, height=0.22, depth=0.036, blade_count=5, angle_deg=24.0, palette=pal,
    )
    for hz in (0.68, 1.38, 2.08):
        t3.add_hinge_knuckle_pin(
            b, center=(1.82, -0.605, hz), length=0.14, leaf_w=0.042, leaf_t=0.010, knuckle_r=0.012,
            knuckles=5, palette=pal,
        )
    t3.add_compression_latch_handle(
        b, center=(1.12, -0.615, 1.36), width=0.10, height=0.18, depth=0.030, paddle_mat="brass", palette=pal,
    )
    t3.add_keypad_access_terminal(
        b, center=(1.62, -0.615, 1.12), width=0.15, height=0.24, depth=0.036, palette=pal,
    )


def build_mkl_hab_galley_kitchenette_4m(b: LivingCivicMicroBuilder) -> None:
    """8. Compact futuristic living kitchenette (4m) w/ induction cooktop, glowing ration synthesizer, cabinetry & drawers."""
    # 1. Back architectural wall surround & recessed toe-kick base (4.0m wide, Z=0..2.52)
    b.chamfer_box((0.0, 0.36, 1.26), (4.00, 0.14, 2.52), cut=0.03, mat="mkl_pearl_ceramic", bucket="plate")
    for sx in (-1.92, 1.92):
        b.chamfer_box((sx, 0.0, 1.26), (0.16, 0.84, 2.52), cut=0.028, mat="mkl_warm_timber", bucket="plate")
    b.box((0.0, 0.04, 0.055), (3.68, 0.68, 0.11), "mk_gunmetal", bucket="heavy")
    b.box((0.0, -0.31, 0.085), (3.60, 0.014, 0.018), "mk_emissive_warm", bucket="raw")

    # 2. Lower cabinetry, under-counter cryo-fridge (left), drawers (center), & utility doors (right) (Z=0.11..0.90)
    b.box((0.0, 0.0, 0.50), (3.68, 0.78, 0.78), "mkl_pearl_ceramic", bucket="plate")
    # Left: under-counter brushed-titanium cryo-fridge w/ digital temp strip
    b.chamfer_box((-1.36, -0.395, 0.50), (0.86, 0.055, 0.74), cut=0.014, mat="mk_armor_hull", bucket="mech")
    b.tube((-0.99, -0.445, 0.26), (-0.99, -0.445, 0.74), 0.012, "mk_chrome", segs=12, bucket="smooth")
    b.box((-1.58, -0.425, 0.78), (0.20, 0.010, 0.032), "mk_emissive_cyan", bucket="raw")
    # Center: 2 columns x 3 wide soft-close utensil/cookware drawers
    for ci, cx in enumerate((-0.44, 0.44)):
        for dz, dh in ((0.24, 0.21), (0.49, 0.22), (0.74, 0.21)):
            b.chamfer_box((cx, -0.395, dz), (0.82, 0.045, dh - 0.02), cut=0.010, mat="mkl_pearl_ceramic", bucket="mech")
            b.box((cx, -0.422, dz + 0.05), (0.42, 0.020, 0.018), "mkl_brushed_gold", bucket="fine")
    # Right: twin under-sink cabinet doors
    for sx in (1.14, 1.58):
        b.chamfer_box((sx, -0.395, 0.50), (0.41, 0.045, 0.74), cut=0.010, mat="mkl_pearl_ceramic", bucket="mech")
        b.box((sx - math.copysign(0.14, sx - 1.36), -0.422, 0.72), (0.016, 0.022, 0.16), "mkl_brushed_gold", bucket="fine")

    # 3. Dark ceramic stone countertop (Z=0.90..0.96) + glowing 4-zone induction cooktop + sink + kettle/dishes!
    b.chamfer_box((0.0, -0.02, 0.93), (3.70, 0.84, 0.065), cut=0.016, mat="mk_ceramic_tile", bucket="plate")
    # Center recessed black-glass 4-zone induction cooktop (X=-0.10) with glowing cyan/amber heating rings & brushed pot!
    b.chamfer_box((-0.10, -0.04, 0.964), (0.94, 0.56, 0.018), cut=0.014, mat="mk_steel_dark", bucket="mech")
    for hx, hy, hr, hmat in (
        (-0.34, -0.14, 0.105, "mk_emissive_amber"),
        (-0.34, 0.10, 0.085, "mk_emissive_cyan"),
        (0.14, -0.14, 0.095, "mk_emissive_cyan"),
        (0.14, 0.10, 0.115, "mk_emissive_amber"),
    ):
        b.ring((hx, hy, 0.975), hr, hr - 0.012, 0.006, hmat, segs=22, bucket="raw")
    # Sleek titanium electric kettle & saucepan sitting on induction zones
    b.lathe([(0.085, 0.0), (0.092, 0.04), (0.075, 0.18), (0.062, 0.21), (0.02, 0.22)], center=(0.14, 0.10, 0.974), segs=18, mat="mk_chrome", bucket="smooth", closed=False)
    b.bezier_hose((0.22, 0.10, 1.02), (0.28, 0.10, 1.08), (0.27, 0.10, 1.15), (0.20, 0.10, 1.16), radius=0.010, segs=10, ring_segs=8, mat="mk_gunmetal", n_clamps=0, add_fittings=False)
    b.cylinder((-0.34, -0.14, 1.02), 0.10, 0.095, "mk_gunmetal", segs=20, bucket="smooth")
    b.tube((-0.44, -0.14, 1.05), (-0.60, -0.18, 1.07), 0.012, "mkl_warm_timber", segs=8, bucket="smooth")

    # Right side recessed stainless galley sink + curved gooseneck faucet + dish drying stack!
    b.chamfer_box((1.34, -0.02, 0.958), (0.64, 0.44, 0.032), cut=0.035, mat="mk_chrome", bucket="mech")
    b.box((1.34, -0.02, 0.960), (0.54, 0.34, 0.020), "mk_gunmetal", bucket="fine")
    b.bezier_hose(
        (1.34, 0.20, 0.97), (1.34, 0.20, 1.28), (1.34, -0.04, 1.32), (1.34, -0.04, 1.16),
        radius=0.014, segs=14, ring_segs=10, mat="mk_chrome", n_clamps=0, add_fittings=False,
    )
    # Stacked ceramic bowls & 2 mugs beside sink (X=+0.82)
    for bi in range(3):
        b.cylinder((0.82, 0.06, 0.98 + bi * 0.032), 0.072, 0.028, "mkl_pearl_ceramic", segs=16, bucket="smooth", r_top=0.088)
    for mx, my in ((0.76, -0.16), (0.90, -0.18)):
        b.cylinder((mx, my, 1.015), 0.038, 0.095, "mkl_fabric_rust" if mx < 0.8 else "mkl_med_teal", segs=14, bucket="smooth")

    # 4. Left-side illuminated Beverage & Ration Synthesizer Alcove (X=-1.36, Z=0.96..1.72) w/ opaque insulated carafe & MFD UI!
    pal = _T3_LIVING_PALETTE
    b.chamfer_box((-1.36, 0.04, 1.34), (0.86, 0.56, 0.74), cut=0.028, mat="mk_armor_hull", bucket="plate")
    # Recessed glowing synthesizer chamber + drip grate + brushed-steel thermal coffee carafe inside (ZERO glass!)
    b.box((-1.36, -0.14, 1.24), (0.46, 0.26, 0.40), "mk_steel_dark", bucket="mech")
    b.box((-1.36, -0.02, 1.42), (0.40, 0.16, 0.016), "mk_emissive_warm", bucket="raw")
    b.cylinder((-1.36, -0.16, 1.12), 0.062, 0.16, "mk_chrome", segs=16, bucket="smooth", r_top=0.048)
    b.cylinder((-1.36, -0.16, 1.08), 0.056, 0.09, "mkl_warm_timber", segs=14, bucket="smooth")
    b.cylinder((-1.36, -0.16, 1.38), 0.024, 0.06, "mk_chrome", segs=12, bucket="fine")
    # Synthesizer Tier-3 recessed MFD touchscreen UI (`hydroponic` nutrition menu) on upper-right bezel
    t3.add_recessed_mfd_bezel_screen(
        b, center=(-1.04, -0.24, 1.36), width=0.24, height=0.30, depth=0.042,
        tile="hydroponic", hood_depth=0.020, bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_green", palette=pal,
    )

    # 5. Overhead cantilevered stainless range hood (center) + illuminated warm-timber open-gallery upper cabinets (ZERO glass!)
    # Range hood over cooktop (X=-0.10, Z=1.68..2.48) w/ Tier-3 grease-baffle intake grille
    b.chamfer_box((-0.10, -0.04, 1.74), (1.06, 0.62, 0.12), cut=0.024, mat="mk_armor_hull", bucket="plate")
    b.chamfer_box((-0.10, 0.12, 2.14), (0.46, 0.36, 0.68), cut=0.024, mat="mk_armor_hull", bucket="plate")
    b.box((-0.10, -0.04, 1.675), (0.86, 0.12, 0.014), "mk_emissive_warm", bucket="raw")
    t3.add_angled_louver_vent_grille(
        b, center=(-0.10, -0.05, 1.70), width=0.84, height=0.36, depth=0.042, blade_count=6, angle_deg=26.0,
        rot=(math.pi * 0.5, 0.0, 0.0), palette=pal,
    )
    # Flanking upper wall cabinets (left over synthesizer & right over sink) w/ open illuminated brushed-gold gallery rails!
    for cx, cw in ((-1.36, 0.90), (1.16, 1.34)):
        b.box((cx, 0.26, 2.12), (cw, 0.06, 0.72), "mkl_pearl_ceramic", bucket="plate")
        b.box((cx, 0.08, 1.79), (cw, 0.44, 0.055), "mkl_warm_timber", bucket="plate")
        b.box((cx, 0.08, 2.45), (cw, 0.44, 0.055), "mkl_warm_timber", bucket="plate")
        for sx_e in (-cw * 0.5 + 0.03, cw * 0.5 - 0.03):
            b.box((cx + sx_e, 0.08, 2.12), (0.06, 0.44, 0.72), "mkl_warm_timber", bucket="plate")
        b.box((cx, 0.08, 2.10), (cw - 0.12, 0.34, 0.018), "mkl_warm_timber", bucket="mech")
        b.box((cx, 0.06, 2.41), (cw - 0.16, 0.10, 0.014), "mk_emissive_warm", bucket="raw")
        n_items = 4 if cw < 1.0 else 6
        for ii in range(n_items):
            ix = cx - (cw - 0.28) * 0.5 + ii * ((cw - 0.28) / max(1, n_items - 1))
            b.cylinder((ix, 0.06, 1.88), 0.042, 0.11, "mkl_pearl_ceramic" if ii % 2 == 0 else "mkl_med_teal", segs=12, bucket="smooth")
            b.bottle_or_vial((ix, 0.06, 2.115), height=0.16, radius=0.026, body_mat="mkl_pearl_ceramic" if ii % 2 == 0 else "mk_chrome", cap_mat="mkl_brushed_gold", liquid_mat=None, segs=10)
        # Slim horizontal brushed-gold anti-shift gallery retainer bars (replaces translucent glass cleanly!)
        for gz_bar in (1.88, 2.18):
            b.cylinder((cx, -0.132, gz_bar), 0.006, cw - 0.12, "mkl_brushed_gold", segs=10, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.box((cx, -0.08, 1.755), (cw - 0.10, 0.04, 0.014), "mk_emissive_warm", bucket="raw")
    # Backsplash stainless utensil & opaque ceramic spice canister rail along right wall
    b.tube((0.52, 0.25, 1.38), (1.76, 0.25, 1.38), 0.010, "mk_chrome", segs=10, bucket="smooth")
    for ji in range(5):
        b.bottle_or_vial((0.64 + ji * 0.18, 0.24, 1.18), height=0.14, radius=0.028, body_mat="mkl_pearl_ceramic", cap_mat="mkl_warm_timber", liquid_mat="mk_accent_paint" if ji % 2 == 0 else "mkl_foliage_lush", segs=10)
    # Wave 6G Tier-3 lower recessed drawer fronts & cryo-fridge compression latch
    for cx in (-0.44, 0.44):
        t3.add_recessed_drawer_pull_front(
            b, center=(cx, -0.402, 0.74), width=0.80, height=0.19, thick=0.022,
            front_mat="ceramic", pull_mat="brass", palette=pal,
        )
    t3.add_compression_latch_handle(
        b, center=(-1.04, -0.422, 0.52), width=0.10, height=0.18, depth=0.028, paddle_mat="brass", palette=pal,
    )


def build_mkl_crew_locker_bank_4m(b: LivingCivicMicroBuilder) -> None:
    """9. Heavy chamfered 4-bay tactical/crew gear locker wall (one door ajar revealing interior helmet/pack!) + changing bench."""
    # 1. Outer 4m chamfered heavy armored locker shell (Y=-0.04..+0.56, Z=0.0..2.38)
    b.chamfer_box((0.0, 0.52, 1.19), (4.00, 0.08, 2.38), cut=0.02, mat="mk_gunmetal", bucket="plate")
    b.chamfer_box((0.0, 0.26, 2.30), (4.00, 0.62, 0.16), cut=0.032, mat="mk_armor_hull", bucket="heavy")
    b.chamfer_box((0.0, 0.26, 0.08), (4.00, 0.62, 0.16), cut=0.028, mat="mk_gunmetal", bucket="heavy")
    # 5 vertical divider partitions creating 4 full-depth 0.92m crew gear bays!
    for px in (-1.94, -0.97, 0.0, 0.97, 1.94):
        b.chamfer_box((px, 0.26, 1.19), (0.09, 0.60, 2.22), cut=0.018, mat="mk_gunmetal", bucket="plate")
    # Top continuous illuminated bay status trim bar
    b.box((0.0, -0.052, 2.28), (3.76, 0.016, 0.024), "mk_emissive_cyan", bucket="raw")

    # 2. Build all 4 locker bays — Bay #2 (idx=1, cx=-0.485) has its door SWUNG AJAR 48 deg revealing full interior gear!
    for bi in range(4):
        cx = -1.455 + bi * 0.97
        is_open = (bi == 1)
        if is_open:
            # Detailed recessed locker interior: upper shelf, glowing amber interior light, EVA helmet, folded pack & suit rail!
            b.box((cx, 0.26, 1.68), (0.86, 0.50, 0.032), "mk_armor_hull", bucket="mech")
            b.box((cx, 0.26, 0.64), (0.86, 0.50, 0.032), "mk_armor_hull", bucket="mech")
            b.box((cx, 0.28, 2.18), (0.58, 0.08, 0.018), "mk_emissive_warm", bucket="raw")
            # Sculpted EVA flight helmet sitting on upper shelf (Z=1.70..2.02)!
            hx, hy, hz = cx - 0.12, 0.24, 1.85
            b.sphere((hx, hy, hz), (0.145, 0.165, 0.155), "mkl_pearl_ceramic", u_segs=20, v_segs=14, bucket="smooth")
            b.sphere((hx, hy - 0.045, hz + 0.01), (0.128, 0.135, 0.110), "mkl_brushed_gold", u_segs=18, v_segs=12, bucket="smooth")
            b.ring((hx, hy, hz - 0.11), 0.135, 0.105, 0.042, "mk_gunmetal", segs=18, bucket="mech")
            # Folded tactical EVA chest-rig / kit pack next to helmet
            b.chamfer_box((cx + 0.22, 0.26, 1.80), (0.24, 0.28, 0.20), cut=0.025, mat="mkl_fabric_slate", bucket="mech")
            b.box((cx + 0.22, 0.12, 1.80), (0.06, 0.02, 0.20), "mk_hazard_yellow", bucket="fine")
            # Chrome hanging suit rail + folded flight jacket & tactical rucksack on mid shelf
            b.tube((cx - 0.42, 0.24, 1.56), (cx + 0.42, 0.24, 1.56), 0.013, "mk_chrome", segs=10, bucket="smooth")
            for ji in range(3):
                jx = cx - 0.24 + ji * 0.14
                b.chamfer_box((jx, 0.26, 1.18), (0.09, 0.34, 0.66), cut=0.022, mat=("mkl_fabric_slate", "mkl_fabric_rust", "mk_upholstery")[ji], bucket="mech")
            # Heavy tactical gear duffle / field crate on lower deck
            b.chamfer_box((cx, 0.24, 0.36), (0.62, 0.42, 0.36), cut=0.04, mat="mk_accent_paint", bucket="mech")
            b.box((cx, 0.03, 0.36), (0.44, 0.02, 0.05), "mk_gunmetal", bucket="fine")

        # Locker door geometry (hinged at left edge of bay: lx = cx - 0.43, y = -0.04)
        hinge_x = cx - 0.435
        hinge_y = -0.045
        open_angle = math.radians(-50.0) if is_open else 0.0
        for hz in (0.48, 1.19, 1.90):
            b.cylinder((hinge_x, hinge_y - 0.015, hz), 0.018, 0.09, "mk_chrome", segs=10, bucket="fine")

        b.push_xform(Matrix.Translation(Vector((hinge_x, hinge_y, 0.0))) @ Matrix.Rotation(open_angle, 4, "Z"))
        # Chamfered main locker door slab with recessed accent stripe, ventilation louvers, keypad & latch handle
        b.chamfer_box((0.435, 0.0, 1.19), (0.85, 0.055, 2.02), cut=0.016, mat="mk_armor_hull", bucket="plate")
        b.chamfer_box((0.435, -0.032, 1.19), (0.74, 0.020, 1.84), cut=0.014, mat="mkl_pearl_ceramic" if bi % 2 == 0 else "mk_accent_blue", bucket="mech")
        b.louver_slats((0.435, -0.044, 1.88), width=0.58, height=0.28, depth=0.028, count=6, angle_deg=26.0, mat="mk_gunmetal")
        b.louver_slats((0.435, -0.044, 0.46), width=0.58, height=0.22, depth=0.028, count=5, angle_deg=26.0, mat="mk_gunmetal")
        # Digital locker ID badge + glowing status bar + recessed flush T-latch
        b.chamfer_box((0.435, -0.046, 1.56), (0.34, 0.022, 0.14), cut=0.008, mat="mk_gunmetal", bucket="fine")
        b.box((0.435, -0.059, 1.56), (0.22, 0.008, 0.032), "mkl_emissive_green" if not is_open else "mk_emissive_amber", bucket="raw")
        b.chamfer_box((0.74, -0.052, 1.16), (0.09, 0.032, 0.24), cut=0.010, mat="mk_gunmetal", bucket="fine")
        b.tube((0.74, -0.075, 1.09), (0.74, -0.075, 1.23), 0.011, "mk_chrome", segs=10, bucket="smooth")
        b.pop_xform()

    # 3. Integrated cantilevered changing bench along full 4m front (Y=-0.56..-0.14, Z=0.0..0.46) w/ warm timber slats!
    for sx in (-1.65, -0.55, 0.55, 1.65):
        # Heavy sculpted gunmetal C-frame bench support legs bolted to deck
        b.chamfer_box((sx, -0.44, 0.03), (0.10, 0.42, 0.06), cut=0.015, mat="mk_gunmetal", bucket="mech")
        b.beam((sx, -0.54, 0.04), (sx, -0.54, 0.43), 0.065, 0.075, "mk_gunmetal", bucket="mech")
        b.beam((sx, -0.54, 0.41), (sx, -0.10, 0.41), 0.065, 0.065, "mk_gunmetal", bucket="mech")
        b.beam((sx, -0.42, 0.14), (sx, -0.14, 0.40), 0.045, 0.045, "mk_steel_frame", bucket="mech")
    # 5 beveled warm walnut timber bench slats spanning full 3.92m width!
    for si in range(5):
        sy = -0.58 + si * 0.092
        b.chamfer_box((0.0, sy, 0.455), (3.92, 0.076, 0.040), cut=0.009, mat="mkl_warm_timber", bucket="mech")
    # Lived-in storytelling: pair of crew boots tucked under bench & tactical kit bag resting on right end!
    for bx in (1.28, 1.44):
        b.chamfer_box((bx, -0.44, 0.065), (0.11, 0.28, 0.11), cut=0.022, mat="mk_upholstery", bucket="mech")
        b.cylinder((bx, -0.37, 0.16), 0.055, 0.14, "mk_upholstery", segs=12, bucket="smooth")
    b.contoured_cushion((1.38, -0.39, 0.57), 0.56, 0.30, 0.22, bolster_h=0.01, curve_y=0.02, nx=8, ny=6, mat="mkl_fabric_rust", rot=(0.0, 0.0, 0.14))
    # Wave 6G Tier-3 bullnose bench deck, locker door louvers, knuckle hinges, flush latches & security keypad
    pal = _T3_LIVING_PALETTE
    t3.add_bullnose_slat_bench_deck(
        b, center=(0.0, -0.396, 0.452), length=3.92, depth=0.45, thick=0.044, slat_count=5,
        slat_mat="wood", rail_mat="gunmetal", bolt_mat="chrome", palette=pal,
    )
    for bi in (0, 2, 3):
        cx = -1.455 + bi * 0.97
        t3.add_angled_louver_vent_grille(
            b, center=(cx, -0.088, 1.88), width=0.58, height=0.28, depth=0.036, blade_count=6, angle_deg=26.0, palette=pal,
        )
        t3.add_compression_latch_handle(
            b, center=(cx + 0.305, -0.092, 1.16), width=0.095, height=0.18, depth=0.028, paddle_mat="accent", palette=pal,
        )
        t3.add_hinge_knuckle_pin(
            b, center=(cx - 0.435, -0.062, 1.52), length=0.16, leaf_w=0.042, leaf_t=0.010, knuckle_r=0.012,
            knuckles=5, palette=pal,
        )
    t3.add_keypad_access_terminal(
        b, center=(1.455, -0.088, 1.56), width=0.16, height=0.24, depth=0.036, palette=pal,
    )


def build_mkl_lounge_sofa_curved(b: LivingCivicMicroBuilder) -> None:
    """10. Tier-3 AAA sculpted curved architectural lounge sofa w/ tufted bolster cushions, brushed-gold inlays & architectural plinth."""
    cy = -2.55
    r_mid = 2.68
    pal = _T3_LIVING_PALETTE

    # 1. Floating curved brushed-titanium & dark gunmetal architectural plinth base + warm under-glow + gold foot cleats (Z=0.0)!
    b.arc_extrude_profile(
        [(r_mid - 0.38, 0.0), (r_mid + 0.34, 0.0), (r_mid + 0.38, 0.10), (r_mid - 0.42, 0.10)],
        ang_start_deg=150.0, ang_end_deg=210.0, segs_arc=40,
        center=(0.0, cy, 0.0), mat="mk_gunmetal", bucket="mech",
    )
    b.arc_extrude_profile(
        [(r_mid - 0.43, 0.055), (r_mid - 0.41, 0.055), (r_mid - 0.41, 0.085), (r_mid - 0.43, 0.085)],
        ang_start_deg=151.0, ang_end_deg=209.0, segs_arc=36,
        center=(0.0, cy, 0.0), mat="mk_emissive_warm", bucket="raw",
    )
    # 5 sculpted brushed-gold plinth architectural foot cleats & shadow-gap deck brackets along the arc
    for f_ang_deg in (-26.0, -13.0, 0.0, 13.0, 26.0):
        a = math.radians(f_ang_deg)
        fx, fy = math.sin(a) * (r_mid - 0.40), cy + math.cos(a) * (r_mid - 0.40)
        b.push_xform(Matrix.Translation(Vector((fx, fy, 0.0))) @ Matrix.Rotation(-a, 4, "Z"))
        b.chamfer_box((0.0, 0.0, 0.05), (0.08, 0.12, 0.10), cut=0.012, mat="mkl_brushed_gold", bucket="mech")
        b.hex_bolt((0.0, -0.045, 0.05), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.010, height=0.008, mat="mk_chrome")
        b.pop_xform()

    # Brushed-titanium floating deck cradle & sweeping curved pearl-ceramic outer backrest shell (Z=0.10..0.84)
    b.arc_extrude_profile(
        [(r_mid - 0.48, 0.10), (r_mid + 0.44, 0.10), (r_mid + 0.48, 0.24), (r_mid - 0.50, 0.24)],
        ang_start_deg=147.0, ang_end_deg=213.0, segs_arc=42,
        center=(0.0, cy, 0.0), mat="mk_armor_hull", bucket="smooth",
    )
    b.arc_extrude_profile(
        [(r_mid + 0.34, 0.22), (r_mid + 0.48, 0.22), (r_mid + 0.52, 0.54), (r_mid + 0.46, 0.80), (r_mid + 0.36, 0.82), (r_mid + 0.32, 0.50)],
        ang_start_deg=146.0, ang_end_deg=214.0, segs_arc=44,
        center=(0.0, cy, 0.0), mat="mkl_pearl_ceramic", bucket="smooth",
    )
    b.arc_extrude_profile(
        [(r_mid + 0.505, 0.46), (r_mid + 0.532, 0.46), (r_mid + 0.532, 0.51), (r_mid + 0.505, 0.51)],
        ang_start_deg=146.5, ang_end_deg=213.5, segs_arc=40,
        center=(0.0, cy, 0.0), mat="mkl_brushed_gold", bucket="mech",
    )
    b.arc_extrude_profile(
        [(r_mid + 0.35, 0.80), (r_mid + 0.46, 0.80), (r_mid + 0.45, 0.845), (r_mid + 0.36, 0.845)],
        ang_start_deg=147.0, ang_end_deg=213.0, segs_arc=40,
        center=(0.0, cy, 0.0), mat="mkl_warm_timber", bucket="mech",
    )
    # Rear architectural brushed-gold expansion seam ribs & recessed hex fastener plates along convex rear shell (+Y)
    for r_ang_deg in (-22.0, -7.5, 7.5, 22.0):
        a = math.radians(r_ang_deg)
        rx, ry = math.sin(a) * (r_mid + 0.505), cy + math.cos(a) * (r_mid + 0.505)
        b.push_xform(Matrix.Translation(Vector((rx, ry, 0.0))) @ Matrix.Rotation(-a, 4, "Z"))
        t3.add_rivet_seam_strip(
            b, (0.0, 0.005, 0.24), (0.0, -0.015, 0.78), width=0.042, thick=0.010, pitch=0.11,
            up=(0.0, 1.0, 0.0), strip_mat="brass", groove_mat="dark", rivet_mat="chrome", palette=pal,
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(0.0, -0.010, 0.17), width=0.14, height=0.10, thick=0.012, cols=2, rows=1,
            rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass", palette=pal,
        )
        b.pop_xform()

    # Sculpted curved timber-and-ceramic wing armrests capping both ends (-33.5 deg & +33.5 deg)
    for sgn in (-1.0, 1.0):
        a = math.radians(sgn * 33.5)
        ax, ay = math.sin(a) * r_mid, cy + math.cos(a) * r_mid
        b.push_xform(Matrix.Translation(Vector((ax, ay, 0.0))) @ Matrix.Rotation(-a, 4, "Z"))
        b.chamfer_box((0.0, 0.0, 0.46), (0.18, 0.94, 0.48), cut=0.055, mat="mkl_pearl_ceramic", bucket="plate")
        b.chamfer_box((0.0, -0.02, 0.69), (0.20, 0.84, 0.055), cut=0.018, mat="mkl_warm_timber", bucket="mech")
        b.box((sgn * 0.092, 0.0, 0.46), (0.018, 0.78, 0.036), "mkl_brushed_gold", bucket="fine")
        t3.add_recessed_hex_bolt_plate(
            b, center=(sgn * 0.092, -0.20, 0.32), width=0.22, height=0.14, thick=0.012, cols=2, rows=1,
            rot=(0.0, sgn * math.pi * 0.5, 0.0), plate_mat="gunmetal", bolt_mat="brass", palette=pal,
        )
        t3.add_tufted_bolster_cushion(
            b, center=(sgn * -0.10, -0.02, 0.48), width=0.72, depth=0.28, thick=0.12, bolster_h=0.012,
            tufts_x=2, tufts_y=1, rot=(0.0, sgn * math.pi * 0.5, math.pi * 0.5),
            cushion_mat="fabric", welt_mat="dark", button_mat="brass", palette=pal,
        )
        b.pop_xform()

    # 2. 3 Tier-3 tufted bolster seat cushions (EXACT center Z=0.34 -> seat top Z=0.45 matching hip_z=0.43!) + 3 tufted backrests!
    for seg_ang_deg in (-20.5, 0.0, 20.5):
        a = math.radians(seg_ang_deg)
        sx, sy = math.sin(a) * (r_mid - 0.04), cy + math.cos(a) * (r_mid - 0.04)
        bx, by = math.sin(a) * (r_mid + 0.23), cy + math.cos(a) * (r_mid + 0.23)
        b.push_xform(Matrix.Translation(Vector((sx, sy, 0.34))) @ Matrix.Rotation(-a, 4, "Z"))
        t3.add_tufted_bolster_cushion(
            b, center=(0.0, 0.0, 0.0), width=0.92, depth=0.78, thick=0.22,
            bolster_h=0.020, tufts_x=3, tufts_y=2,
            cushion_mat="fabric", welt_mat="dark", button_mat="brass", palette=pal,
        )
        b.pop_xform()
        b.push_xform(Matrix.Translation(Vector((bx, by, 0.65))) @ Matrix.Rotation(-a, 4, "Z"))
        t3.add_tufted_bolster_cushion(
            b, center=(0.0, 0.0, 0.0), width=0.90, depth=0.46, thick=0.20,
            bolster_h=0.024, tufts_x=3, tufts_y=2, rot=(math.radians(74.0), 0.0, 0.0),
            cushion_mat="fabric", welt_mat="dark", button_mat="brass", palette=pal,
        )
        b.pop_xform()

    # 3. 3 Plump angled decorative throw pillows (`mkl_fabric_rust` & `mkl_fabric_cream`) nestled in corners!
    for p_ang, p_mat, p_yaw in ((-24.0, "mkl_fabric_rust", 0.35), (2.0, "mkl_fabric_cream", -0.15), (24.0, "mkl_fabric_rust", -0.38)):
        a = math.radians(p_ang)
        px, py = math.sin(a) * (r_mid + 0.05), cy + math.cos(a) * (r_mid + 0.05)
        b.push_xform(Matrix.Translation(Vector((px, py, 0.56))) @ Matrix.Rotation(-a + p_yaw, 4, "Z"))
        b.pillow((0.0, 0.0, 0.0), width=0.42, depth=0.38, thick=0.14, mat=p_mat, rot=(math.radians(64.0), 0.0, 0.0))
        b.pop_xform()


def build_mkl_holo_coffee_table(b: LivingCivicMicroBuilder) -> None:
    """11. Low oval brushed-titanium & dark glass lounge table w/ recessed soft glowing edge trim & tabletop datapads/mugs."""
    # Helper to build smooth oval profile vertices (a_x, b_y)
    def _oval_ring(rx: float, ry: float, segs: int = 36) -> list[tuple[float, float]]:
        return [(math.cos(2.0 * math.pi * i / segs) * rx, math.sin(2.0 * math.pi * i / segs) * ry) for i in range(segs)]

    # 1. Sculpted oval brushed-titanium plinth base & twin swept architectural C-pedestal legs (Z=0..0.42)
    b.extrude_poly(_oval_ring(0.72, 0.38, 36), 0.045, axis="Z", center=(0.0, 0.0, 0.0225), mat="mk_gunmetal", bucket="plate")
    b.extrude_poly(_oval_ring(0.68, 0.34, 36), 0.022, axis="Z", center=(0.0, 0.0, 0.056), mat="mkl_brushed_gold", bucket="mech")
    # Twin sculpted swept legs + warm timber lower floating magazine/datapad shelf (Z=0.19)
    for sx in (-0.46, 0.46):
        b.chamfer_box((sx, 0.0, 0.22), (0.14, 0.52, 0.34), cut=0.045, mat="mk_armor_hull", bucket="plate")
        b.box((sx, 0.0, 0.22), (0.152, 0.22, 0.26), "mkl_warm_timber", bucket="mech")
    b.extrude_poly(_oval_ring(0.64, 0.34, 32), 0.028, axis="Z", center=(0.0, 0.0, 0.19), mat="mkl_warm_timber", bucket="plate")

    # 2. Outer chamfered brushed-titanium & champagne-gold oval tabletop rim + recessed soft cyan/warm edge glow!
    b.extrude_poly(_oval_ring(0.90, 0.52, 40), 0.048, axis="Z", center=(0.0, 0.0, 0.42), mat="mk_armor_hull", bucket="plate")
    b.extrude_poly(_oval_ring(0.912, 0.532, 40), 0.014, axis="Z", center=(0.0, 0.0, 0.42), mat="mk_emissive_cyan", bucket="raw")
    # Flush oval opaque obsidian-slate composite tabletop surface (100% OPAQUE Nanite — ZERO translucent glass!)
    pal = _T3_LIVING_PALETTE
    b.extrude_poly(_oval_ring(0.83, 0.45, 40), 0.018, axis="Z", center=(0.0, 0.0, 0.448), mat="mk_steel_dark", bucket="mech")
    b.ring((0.0, 0.0, 0.458), 0.24, 0.215, 0.010, "mk_emissive_cyan", segs=32, bucket="raw")
    b.ring((0.0, 0.0, 0.458), 0.15, 0.135, 0.010, "mkl_brushed_gold", segs=28, bucket="fine")
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, 0.0, 0.425), radius=0.11, height=0.044,
        housing_mat="gunmetal", ring_mat="brass", emitter_mat="emi_cyan", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, center=(0.0, 0.0, 0.34), width=0.28, depth=0.18, height=0.08, fin_count=8,
        fin_mat="gunmetal", pipe_mat="brass", palette=pal,
    )
    for sx in (-0.46, 0.46):
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx, -0.262, 0.22), width=0.12, height=0.22, thick=0.012, cols=2, rows=2,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass", palette=pal,
        )

    # 3. Lived-in tabletop props: 2 glowing sci-fi datapads (`nav_starchart` & `subspace_comms`), ceramic mugs, carafe & tray!
    # Datapad 1 (left-front, tilted on slim stand)
    b.push_xform(Matrix.Translation(Vector((-0.44, -0.14, 0.478))) @ Matrix.Rotation(math.radians(18.0), 4, "Z"))
    b.chamfer_box((0.0, 0.0, 0.0), (0.30, 0.21, 0.014), cut=0.005, mat="mk_gunmetal", bucket="fine", rot=(math.radians(-12.0), 0.0, 0.0))
    b.atlas_quad((0.0, 0.0, 0.010), 0.26, 0.17, atlas="ui", region="nav_starchart", facing="+Z", tilt_x=math.radians(-12.0))
    b.pop_xform()
    # Datapad 2 (lying flat on lower shelf + glossy magazine stack)
    b.push_xform(Matrix.Translation(Vector((-0.18, -0.06, 0.214))) @ Matrix.Rotation(math.radians(-14.0), 4, "Z"))
    b.chamfer_box((0.0, 0.0, 0.0), (0.28, 0.20, 0.012), cut=0.004, mat="mk_gunmetal", bucket="fine")
    b.atlas_quad((0.0, 0.0, 0.008), 0.24, 0.16, atlas="ui", region="subspace_comms", facing="+Z")
    b.pop_xform()
    # Sculpted brushed-gold serving tray on right with sleek thermal carafe + 2 ceramic coffee mugs on coasters!
    b.chamfer_box((0.36, 0.04, 0.468), (0.42, 0.28, 0.016), cut=0.025, mat="mkl_brushed_gold", bucket="mech", rot=(0.0, 0.0, -0.18))
    b.lathe([(0.052, 0.0), (0.058, 0.04), (0.048, 0.16), (0.036, 0.21), (0.042, 0.23), (0.02, 0.24)], center=(0.44, 0.09, 0.476), segs=18, mat="mk_chrome", bucket="smooth", closed=False)
    for mx, my, mmat in ((0.24, -0.02, "mkl_pearl_ceramic"), (0.38, -0.07, "mkl_fabric_rust")):
        b.cylinder((mx, my, 0.478), 0.046, 0.006, "mkl_warm_timber", segs=14, bucket="fine")
        b.cylinder((mx, my, 0.525), 0.036, 0.088, mmat, segs=16, bucket="smooth")
        b.ring((mx + 0.038, my, 0.525), 0.022, 0.013, 0.012, mmat, segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    # Small sculpted tabletop succulent glass bowl near back-left
    b.lathe([(0.05, 0.0), (0.09, 0.03), (0.085, 0.075), (0.07, 0.08)], center=(-0.22, 0.22, 0.456), segs=18, mat="mkl_pearl_ceramic", bucket="smooth", closed=False)
    b.cylinder((-0.22, 0.22, 0.515), 0.072, 0.02, "mkl_soil_mulch", segs=14, bucket="smooth")
    for li in range(10):
        a = li * 2.399
        b.sculpted_leaf((-0.22, 0.22, 0.528), (math.cos(a) * 0.85, math.sin(a) * 0.85, 0.55), length=0.10, width=0.042, arch=0.02, mat="mkl_foliage_palm", segs_len=3)


def build_mkl_personal_workstation_desk(b: LivingCivicMicroBuilder) -> None:
    """12. Tier-3 AAA curved hab/office desk w/ cantilever C-leg, recessed drawers, dual recessed MFD monitors, braided cables & tufted swivel chair."""
    pal = _T3_LIVING_PALETTE

    # 1. Sweeping curved floating hab desk chassis (Z=0.0..0.78, exact Smart-Object IK height!)
    # Left sculpted Tier-3 architectural cantilever C-leg frame (resting cleanly at Z=0.0)
    t3.add_cantilever_desk_leg_frame(
        b, center=(-0.78, 0.02, 0.0), depth=0.70, height=0.735, width=0.068, foot_len=0.66,
        leg_mat="hull", gusset_mat="gunmetal", pad_mat="dark", bolt_mat="chrome", palette=pal,
    )
    # Right under-desk 3-drawer storage pedestal (X=+0.66, Z=0.0..0.72) w/ Tier-3 recessed drawer fronts!
    b.chamfer_box((0.66, 0.04, 0.36), (0.46, 0.66, 0.72), cut=0.024, mat="mkl_pearl_ceramic", bucket="plate")
    for dz, dh in ((0.16, 0.22), (0.40, 0.20), (0.60, 0.16)):
        t3.add_recessed_drawer_pull_front(
            b, center=(0.66, -0.295, dz), width=0.40, height=dh - 0.02, thick=0.026,
            front_mat="hull", pull_mat="brass", trim_mat="gunmetal", palette=pal,
        )
    # Rear structural modesty/cable spine w/ louver vent, braided umbilical & cyan ambient light strip!
    b.chamfer_box((-0.06, 0.32, 0.54), (1.36, 0.08, 0.26), cut=0.018, mat="mk_gunmetal", bucket="mech")
    b.box((-0.06, 0.365, 0.68), (1.28, 0.014, 0.018), "mk_emissive_cyan", bucket="raw")
    t3.add_angled_louver_vent_grille(
        b, center=(-0.10, 0.34, 0.54), width=0.66, height=0.18, depth=0.04, blade_count=4, angle_deg=24.0,
        rot=(0.0, 0.0, math.pi), palette=pal,
    )
    t3.add_braided_hose_loom(
        b, p0=(-0.04, 0.28, 0.74), p1=(0.14, 0.32, 0.54), p2=(0.28, 0.30, 0.28), p3=(0.40, 0.26, 0.08),
        radius=0.012, strands=2, segs=14, ring_segs=8, n_clamps=2, hose_mat="dark", braid_mat="gunmetal", palette=pal,
    )

    # Warm walnut & brushed-titanium curved-front desktop slab (EXACT Z=0.73..0.78!)
    desk_pts = [
        (-0.92, -0.34), (-0.42, -0.26), (0.0, -0.24), (0.42, -0.26), (0.92, -0.34),
        (0.94, 0.38), (-0.94, 0.38),
    ]
    b.extrude_poly(desk_pts, 0.048, axis="Z", center=(0.0, 0.0, 0.755), mat="mkl_warm_timber", bucket="plate")
    b.extrude_poly([(-0.90, 0.32), (0.90, 0.32), (0.90, 0.39), (-0.90, 0.39)], 0.056, axis="Z", center=(0.0, 0.0, 0.755), mat="mk_armor_hull", bucket="mech")
    b.cylinder((0.36, 0.24, 0.782), 0.042, 0.012, "mk_gunmetal", segs=18, bucket="fine")
    # Compact desktop toggle power dock + sleek anodized mini-tower workstation PSU w/ heatsink fins on right rear corner
    t3.add_industrial_toggle_breaker_panel(
        b, center=(0.62, 0.28, 0.805), width=0.22, height=0.11, depth=0.032, cols=3, rows=1,
        rot=(math.radians(-68.0), 0.0, 0.0), panel_mat="ceramic", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, center=(0.76, 0.14, 0.90), width=0.22, depth=0.14, height=0.22, fin_count=10,
        rot=(0.0, 0.0, math.pi * 0.5), palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, center=(0.24, 0.28, 0.54), width=0.22, height=0.18, depth=0.065, glands_bottom=3, glands_side=0,
        palette=pal,
    )
    t3.add_rivet_seam_strip(
        b, (-0.88, 0.388, 0.755), (0.88, 0.388, 0.755), width=0.044, thick=0.008, pitch=0.12,
        up=(0.0, 1.0, 0.0), strip_mat="brass", palette=pal,
    )
    for px_r in (-0.44, 0.16):
        t3.add_recessed_hex_bolt_plate(
            b, center=(px_r, 0.28, 0.54), width=0.24, height=0.18, thick=0.014, cols=2, rows=2,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome", palette=pal,
        )

    # 2. Curved ultrawide dual Tier-3 recessed MFD monitors (`nav_starchart` & `subspace_comms`) on articulated desk arm!
    b.cylinder((-0.04, 0.30, 0.96), 0.028, 0.38, "mk_chrome", segs=16, bucket="smooth")
    b.chamfer_box((-0.04, 0.30, 0.80), (0.14, 0.12, 0.045), cut=0.015, mat="mk_gunmetal", bucket="mech")
    b.tube((-0.04, 0.30, 1.12), (-0.04, 0.18, 1.12), 0.022, "mk_gunmetal", segs=14, bucket="smooth")
    for sgn, reg in ((-1.0, "nav_starchart"), (1.0, "subspace_comms")):
        yaw = math.radians(sgn * -12.0)
        mx = -0.04 + sgn * 0.295
        my = 0.14 - abs(math.sin(yaw)) * 0.14
        b.push_xform(Matrix.Translation(Vector((mx, my, 1.12))) @ Matrix.Rotation(yaw, 4, "Z"))
        t3.add_recessed_mfd_bezel_screen(
            b, center=(0.0, 0.0, 0.0), width=0.58, height=0.38, depth=0.052,
            tile=reg, hood_depth=0.036, bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_cyan", palette=pal,
        )
        b.pop_xform()

    # Slim illuminated keyboard, ergonomic mouse & desktop ceramic coffee mug!
    b.chamfer_box((-0.08, -0.08, 0.788), (0.44, 0.15, 0.018), cut=0.005, mat="mk_gunmetal", bucket="fine", rot=(math.radians(5.0), 0.0, 0.0))
    b.box((-0.08, -0.08, 0.799), (0.40, 0.11, 0.006), "mk_emissive_cyan", bucket="raw", rot=(math.radians(5.0), 0.0, 0.0))
    b.chamfer_box((0.28, -0.09, 0.788), (0.075, 0.115, 0.026), cut=0.012, mat="mkl_pearl_ceramic", bucket="fine")
    b.cylinder((0.58, 0.02, 0.825), 0.038, 0.09, "mkl_fabric_rust", segs=16, bucket="smooth")
    b.ring((0.62, 0.02, 0.825), 0.022, 0.013, 0.012, "mkl_fabric_rust", segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))

    # 3. Articulated swing-arm brushed-gold & matte-white architectural desk lamp (left side X=-0.74, Z<=1.341)
    b.cylinder((-0.74, 0.16, 0.795), 0.085, 0.032, "mkl_brushed_gold", segs=20, bucket="mech")
    b.tube((-0.74, 0.16, 0.81), (-0.82, 0.22, 1.14), 0.011, "mkl_brushed_gold", segs=12, bucket="smooth")
    b.sphere((-0.82, 0.22, 1.14), 0.022, "mk_gunmetal", u_segs=12, v_segs=8, bucket="fine")
    b.tube((-0.82, 0.22, 1.14), (-0.54, 0.06, 1.32), 0.010, "mkl_brushed_gold", segs=12, bucket="smooth")
    b.lathe([(0.015, 0.06), (0.075, 0.02), (0.105, -0.03)], center=(-0.50, 0.04, 1.28), segs=20, mat="mkl_pearl_ceramic", bucket="smooth", closed=False, rot=(0.24, -0.32, 0.0))
    b.sphere((-0.50, 0.04, 1.26), 0.028, "mk_emissive_warm", u_segs=12, v_segs=8, bucket="raw")

    # 4. Tier-3 tufted ergonomic swivel task chair tucked cleanly in front of desk (X=-0.08, Y=-0.62, rot=18 deg, exact hip_z=0.47!)
    b.push_xform(Matrix.Translation(Vector((-0.08, -0.62, 0.0))) @ Matrix.Rotation(math.radians(18.0), 4, "Z"))
    # Pneumatic gas-lift actuator + 5-star brushed-chrome spider caster base (exact Z=0.0 floor contact!)
    t3.add_telescoping_hydraulic_piston(
        b, p0=(0.0, 0.0, 0.09), p1=(0.0, 0.0, 0.43), barrel_r=0.034, extend_frac=0.45, stages=1,
        barrel_mat="gunmetal", collar_mat="brass", rod_mat="chrome", palette=pal,
    )
    for si in range(5):
        a = si * 2.0 * math.pi / 5.0
        ca, sa = math.cos(a), math.sin(a)
        b.beam((ca * 0.04, sa * 0.04, 0.11), (ca * 0.30, sa * 0.30, 0.065), 0.034, 0.028, "mk_chrome", bucket="mech")
        b.cylinder((ca * 0.30, sa * 0.30, 0.052), 0.015, 0.036, "mk_gunmetal", segs=12, bucket="fine")
        for off in (-0.013, 0.013):
            wx, wy = ca * 0.30 - sa * off, sa * 0.30 + ca * off
            b.cylinder((wx, wy, 0.028), 0.028, 0.013, "mk_upholstery", segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, a))
            b.cylinder((wx, wy, 0.028), 0.011, 0.016, "mk_chrome", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, a))
    # Sculpted contoured matte tufted `mkl_fabric_slate` seat cushion, arched spine & tufted lumbar backrest + armrests!
    b.chamfer_box((0.0, 0.0, 0.44), (0.48, 0.46, 0.045), cut=0.04, mat="mkl_pearl_ceramic", bucket="plate")
    t3.add_tufted_bolster_cushion(
        b, center=(0.0, 0.0, 0.49), width=0.48, depth=0.46, thick=0.09, bolster_h=0.022,
        tufts_x=2, tufts_y=2, cushion_mat="fabric", welt_mat="dark", button_mat="brass", palette=pal,
    )
    b.bezier_hose((0.0, 0.08, 0.43), (0.0, -0.24, 0.44), (0.0, -0.28, 0.68), (0.0, -0.22, 0.98), radius=0.024, segs=16, ring_segs=12, mat="mk_armor_hull", n_clamps=0, add_fittings=False)
    t3.add_tufted_bolster_cushion(
        b, center=(0.0, -0.20, 0.80), width=0.45, depth=0.50, thick=0.085, bolster_h=0.028,
        tufts_x=2, tufts_y=2, rot=(math.radians(82.0), 0.0, 0.0),
        cushion_mat="fabric", welt_mat="dark", button_mat="brass", palette=pal,
    )
    b.contoured_cushion((0.0, -0.22, 1.12), 0.28, 0.16, 0.075, bolster_h=0.01, curve_y=0.014, nx=8, ny=8, mat="mkl_fabric_slate", rot=(math.radians(78.0), 0.0, 0.0))
    for sx in (-0.27, 0.27):
        b.tube((sx, -0.02, 0.44), (sx, -0.02, 0.66), 0.016, "mk_chrome", segs=12, bucket="smooth")
        b.chamfer_box((sx, 0.02, 0.675), (0.068, 0.26, 0.028), cut=0.012, mat="mk_upholstery", bucket="mech")
    b.pop_xform()


def build_mkl_hydro_wall_planter_4m(b: LivingCivicMicroBuilder) -> None:
    """13. Vertical 4m architectural living-wall planter frame w/ 3 illuminated tiers of sculpted plants & drip-irrigation manifold."""
    # 1. Architectural 4m living-wall backframe in brushed titanium, pearl ceramic & warm timber side pilasters (Z=0..2.68)
    b.chamfer_box((0.0, 0.24, 1.34), (4.00, 0.12, 2.68), cut=0.028, mat="mk_ceramic_tile", bucket="plate")
    for sx in (-1.92, 1.92):
        b.chamfer_box((sx, 0.0, 1.34), (0.16, 0.58, 2.68), cut=0.028, mat="mkl_warm_timber", bucket="plate")
    b.chamfer_box((0.0, -0.02, 2.58), (4.00, 0.62, 0.20), cut=0.032, mat="mkl_pearl_ceramic", bucket="plate")
    b.chamfer_box((0.0, 0.0, 0.10), (4.00, 0.60, 0.20), cut=0.030, mat="mk_gunmetal", bucket="heavy")

    # 2. Side chrome drip-irrigation manifold, pressure gauge, Tier-3 rotary valve, MFD readout & coping cap!
    pal = _T3_LIVING_PALETTE
    b.tube((-1.78, 0.08, 0.20), (-1.78, 0.08, 2.46), 0.022, "mk_chrome", segs=12, bucket="smooth")
    b.pressure_gauge((-1.78, -0.08, 1.32), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.044, glow_mat="mkl_emissive_green")
    t3.add_rotary_handwheel_valve(
        b, center=(-1.78, -0.10, 0.64), radius=0.078, spokes=5, stem_h=0.085,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="mkl_med_teal", palette=pal,
    )
    t3.add_recessed_mfd_bezel_screen(
        b, center=(1.92, -0.295, 1.44), width=0.15, height=0.26, depth=0.036,
        tile="hydroponic", hood_depth=0.018, bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_green", palette=pal,
    )
    t3.add_architectural_coping_drip_trim(
        b, center=(0.0, -0.02, 2.60), length=3.92, width=0.56, height=0.072, joints=4,
        coping_mat="ceramic", trim_mat="brass", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, center=(1.78, 0.04, 0.64), width=0.18, height=0.20, depth=0.065, glands_bottom=2, glands_side=0, palette=pal,
    )
    for sx in (-1.92, 1.92):
        t3.add_rivet_seam_strip(
            b, (sx, -0.292, 0.28), (sx, -0.292, 2.38), width=0.036, thick=0.007,
            pitch=0.18, up=(0.0, -1.0, 0.0), strip_mat="gunmetal", palette=pal,
        )

    # 3. 3 Stepped horizontal illuminated planter troughs (Z=0.38, 1.12, 1.86) packed with lush 3D sculpted foliage!
    for ti, (tz, depth_y) in enumerate(((0.38, 0.46), (1.12, 0.40), (1.86, 0.34))):
        # Chamfered pearl-ceramic planter trough + brushed-gold front inlay trim + dark substrate soil!
        b.chamfer_box((0.0, 0.20 - depth_y * 0.5, tz), (3.58, depth_y, 0.24), cut=0.028, mat="mkl_pearl_ceramic", bucket="plate")
        b.box((0.0, 0.20 - depth_y - 0.006, tz + 0.05), (3.48, 0.016, 0.026), "mkl_brushed_gold", bucket="fine")
        b.box((0.0, 0.20 - depth_y * 0.5, tz + 0.115), (3.46, depth_y - 0.08, 0.04), "mkl_soil_mulch", bucket="smooth")
        # Horizontal chrome drip-irrigation rail + overhanging full-spectrum warm/cyan grow-LED light bar!
        b.tube((-1.78, 0.12, tz + 0.16), (1.76, 0.12, tz + 0.16), 0.012, "mk_chrome", segs=10, bucket="smooth")
        bar_z = tz + 0.58 if ti < 2 else 2.47
        b.chamfer_box((0.0, -0.14, bar_z), (3.52, 0.075, 0.036), cut=0.010, mat="mk_armor_hull", bucket="mech")
        b.box((0.0, -0.14, bar_z - 0.020), (3.40, 0.042, 0.010), "mk_emissive_warm" if ti != 1 else "mk_emissive_cyan", bucket="raw")

        # 64 sculpted 3D botanical leaves per tier (~192 total leaves across the 4m living wall!)
        for li in range(64):
            u = (li + 0.5) / 64.0
            lx = -1.66 + u * 3.32 + 0.04 * math.sin(li * 3.7 + ti)
            ly = 0.20 - depth_y * (0.28 + 0.55 * ((li * 29 % 11) / 11.0))
            lz = tz + 0.13
            # Mix upright broad lush leaves + graceful forward-draping cascading sprays
            is_trail = (li % 4 == 0)
            yaw = math.sin(li * 2.3 + ti * 1.7) * 0.85
            if is_trail:
                ldir = (math.sin(yaw) * 0.45, -0.88, -0.18 + 0.22 * math.sin(li))
                llen = 0.28 + 0.08 * ((li * 13 % 5) / 5.0)
                lw = 0.085
            else:
                ldir = (math.sin(yaw) * 0.62, -0.58 - 0.25 * math.cos(li * 1.9), 0.58 + 0.35 * ((li * 17 % 7) / 7.0))
                llen = 0.24 + 0.10 * ((li * 11 % 6) / 6.0)
                lw = 0.105
            lmat = "mkl_foliage_palm" if (li + ti) % 3 == 0 else "mkl_foliage_lush"
            b.sculpted_leaf(
                (lx, ly, lz), ldir, length=llen, width=lw,
                arch=0.055, fold_v=0.016, roll_rad=math.sin(li * 1.3) * 0.35,
                mat=lmat, segs_len=3,
            )


def build_mkl_potted_palm_planter(b: LivingCivicMicroBuilder) -> None:
    """14. Tall sculpted multi-frond indoor sci-fi atrium palm/dracaena tree in chamfered illuminated ceramic-titanium planter."""
    # 1. Sculpted chamfered octagonal pearl-ceramic & brushed-titanium floor planter (Z=0..0.76)
    b.chamfer_box((0.0, 0.0, 0.04), (0.86, 0.86, 0.08), cut=0.22, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.095), (0.80, 0.80, 0.022), cut=0.20, mat="mk_emissive_warm", bucket="raw")
    # Tapered octagonal ceramic vessel body
    oct_bot = [(math.cos(i * math.pi / 4.0 + math.pi / 8.0) * 0.42, math.sin(i * math.pi / 4.0 + math.pi / 8.0) * 0.42) for i in range(8)]
    oct_top = [(math.cos(i * math.pi / 4.0 + math.pi / 8.0) * 0.54, math.sin(i * math.pi / 4.0 + math.pi / 8.0) * 0.54) for i in range(8)]
    b.tapered_prism(oct_bot, oct_top, 0.10, 0.72, mat="mkl_pearl_ceramic", bucket="plate")
    # Brushed-gold waist band + titanium upper rim collar + warm uplight ring!
    b.ring((0.0, 0.0, 0.54), 0.51, 0.48, 0.042, "mkl_brushed_gold", segs=8, bucket="mech", rot=(0.0, 0.0, math.pi / 8.0))
    b.ring((0.0, 0.0, 0.73), 0.56, 0.44, 0.055, "mk_armor_hull", segs=8, bucket="mech", rot=(0.0, 0.0, math.pi / 8.0))
    b.ring((0.0, 0.0, 0.71), 0.44, 0.40, 0.016, "mk_emissive_warm", segs=24, bucket="raw")
    # Dark mulched soil bed + 4 smooth river stones
    b.cylinder((0.0, 0.0, 0.68), 0.44, 0.07, "mkl_soil_mulch", segs=22, bucket="smooth", r_top=0.42)
    for si in range(5):
        a = si * 1.28 + 0.3
        b.sphere((math.cos(a) * 0.28, math.sin(a) * 0.28, 0.715), (0.065, 0.048, 0.028), "mk_concrete", u_segs=10, v_segs=8, bucket="smooth")

    # 2. 3 Gracefully diverging curved ringed fibrous palm/dracaena trunks (distinct heights 1.35m, 1.72m, 2.06m!)
    trunk_specs = [
        # (lean_az_deg, lean_rad, top_z, base_r, top_r, n_fronds, frond_len)
        (25.0,  0.22, 2.06, 0.072, 0.036, 9, 0.96),
        (152.0, 0.28, 1.72, 0.062, 0.032, 7, 0.84),
        (278.0, 0.26, 1.38, 0.054, 0.028, 6, 0.74),
    ]
    for tidx, (az_deg, lean, top_z, r0, r1, n_fronds, flen) in enumerate(trunk_specs):
        az = math.radians(az_deg)
        ca, sa = math.cos(az), math.sin(az)
        pts, rads = [], []
        n_st = 14
        for i in range(n_st + 1):
            t = i / n_st
            # Graceful tropical S-curve sweep outward then slightly upright at crown
            off = lean * (math.sin(t * math.pi * 0.72) + 0.20 * t)
            pts.append(Vector((ca * off, sa * off, 0.68 + t * (top_z - 0.68))))
            # Subtle ringed palm trunk nodes along stem
            ring_bump = 1.0 + 0.08 * math.sin(t * math.pi * 16.0)
            rads.append((r0 * (1.0 - t) + r1 * t) * ring_bump)
        b.tapered_branch_sweep(pts, rads, ring_segs=10, mat="mkl_bark_palm", bucket="smooth", gnarl=0.05, seed=tidx * 2.1)

        # Crownshaft sleeve at top of each trunk
        crown_pt = pts[-1]
        b.cylinder(tuple(crown_pt + Vector((0.0, 0.0, 0.06))), r1 * 1.12, 0.16, "mkl_foliage_lush", segs=12, bucket="smooth", r_top=r1 * 0.92)

        # Arching 3D pinnate palm fronds radiating in 2 lush tiered whorls from the crown!
        for fi in range(n_fronds):
            f_az = fi * (2.0 * math.pi / n_fronds) + tidx * 0.75
            is_upper = (fi % 2 == 0)
            pitch = 54.0 if is_upper else 24.0
            droop = 0.26 if is_upper else 0.36
            f_mat = "mkl_foliage_palm" if is_upper else "mkl_foliage_lush"
            b.palm_frond(
                origin=tuple(crown_pt + Vector((0.0, 0.0, 0.09 if is_upper else 0.03))),
                azimuth_rad=f_az,
                pitch_deg=pitch,
                length=flen * (0.94 if is_upper else 1.04),
                droop=droop,
                n_pairs=7 if tidx == 0 else 6,
                leaflet_len=0.25 if tidx == 0 else 0.21,
                leaflet_w=0.044,
                mat=f_mat,
                stem_mat="mkl_foliage_lush",
            )
    # Lush low under-planting fern rosette around trunk bases inside the planter
    for ui in range(14):
        a = ui * (2.0 * math.pi / 14.0)
        b.sculpted_leaf(
            (math.cos(a) * 0.14, math.sin(a) * 0.14, 0.72),
            (math.cos(a) * 0.85, math.sin(a) * 0.85, 0.42),
            length=0.34, width=0.095, arch=0.075, fold_v=0.016,
            mat="mkl_foliage_lush" if ui % 2 == 0 else "mkl_foliage_palm", segs_len=4,
        )


# ===========================================================================
# GROUP C — STARPORT CONCOURSE & CIVIC INTERIORS (Parts 15 - 22)
# ===========================================================================

def build_mkl_security_scanner_arch(b: LivingCivicMicroBuilder) -> None:
    """15. High-tech starport passenger & baggage security portal w/ dual-pillar X-ray arch, conveyor belt & SECTOR 07 header."""
    # 1. Passenger walk-through X-ray / millimeter-wave scanner arch (centered at X=-0.68, Z=0..2.76)
    ax = -0.68
    b.chamfer_box((ax, 0.0, 0.032), (1.76, 1.18, 0.064), cut=0.04, mat="mk_gunmetal", bucket="heavy")
    b.box((ax, 0.0, 0.068), (1.12, 0.92, 0.012), "mk_ceramic_tile", bucket="fine")
    for sy in (-0.48, 0.48):
        b.box((ax, sy, 0.068), (1.06, 0.045, 0.012), "mk_hazard_yellow", bucket="fine")
    # Twin chamfered pearl-ceramic & brushed-titanium scanner pillars with recessed cyan/green status strips!
    for sx in (-1.0, 1.0):
        px = ax + sx * 0.72
        b.chamfer_box((px, 0.0, 1.32), (0.30, 0.98, 2.52), cut=0.048, mat="mkl_pearl_ceramic", bucket="plate")
        b.chamfer_box((px, 0.0, 1.32), (0.33, 0.62, 2.28), cut=0.028, mat="mk_armor_hull", bucket="mech")
        # Inner opaque carbon-slate millimeter-wave scan emitter bay + chrome waveguide ribs (ZERO translucent glass!)
        b.box((px - sx * 0.165, 0.0, 1.28), (0.025, 0.44, 2.04), "mk_steel_dark", bucket="mech")
        for wz in (0.62, 1.06, 1.50, 1.94):
            b.box((px - sx * 0.174, 0.0, wz), (0.012, 0.42, 0.024), "mk_chrome", bucket="fine")
        b.box((px - sx * 0.172, -0.26, 1.28), (0.016, 0.026, 2.08), "mk_emissive_cyan", bucket="raw")
        b.box((px - sx * 0.172, 0.26, 1.28), (0.016, 0.026, 2.08), "mk_emissive_cyan", bucket="raw")
        # Front edge green/amber passenger clearance status vertical light bar
        b.box((px, -0.495, 1.32), (0.055, 0.018, 1.88), "mkl_emissive_green", bucket="raw")
        b.bolt_row((px + sx * 0.16, -0.36, 0.36), (px + sx * 0.16, -0.36, 2.16), 5, rot=(0.0, sx * math.pi * 0.5, 0.0), radius=0.012, mat="mk_chrome")

    # Overhead scanner arch header with crisp `SECTOR 07 TRANSIT` illuminated signage lintel!
    b.chamfer_box((ax, 0.0, 2.52), (1.82, 1.06, 0.44), cut=0.05, mat="mkl_pearl_ceramic", bucket="plate")
    b.chamfer_box((ax, 0.0, 2.75), (1.42, 0.74, 0.08), cut=0.03, mat="mk_gunmetal", bucket="mech")
    for sy, face in ((-1.0, "-Y"), (1.0, "+Y")):
        b.chamfer_box((ax, sy * 0.535, 2.52), (1.36, 0.05, 0.32), cut=0.015, mat="mk_gunmetal", bucket="mech")
        b.atlas_quad((ax, sy * 0.564, 2.52), 1.24, 0.25, atlas="signage", region="sector_07_transit", facing=face)

    # 2. Attached right-hand baggage X-ray conveyor tunnel (X=+0.86, Y=-0.78..+0.78, Z=0..1.62)!
    cx = 0.86
    # Heavy rolling conveyor bed chassis + legs
    for lx in (cx - 0.34, cx + 0.34):
        for ly in (-0.64, 0.64):
            b.cylinder((lx, ly, 0.36), 0.036, 0.72, "mk_gunmetal", segs=12, bucket="mech")
            b.cylinder((lx, ly, 0.03), 0.065, 0.06, "mk_armor_hull", segs=14, bucket="fine")
    b.chamfer_box((cx, 0.0, 0.76), (0.86, 1.62, 0.14), cut=0.024, mat="mk_armor_hull", bucket="plate")
    # Ribbed moving conveyor belt rollers along full 1.56m length + stainless side guide rails
    for ri in range(17):
        ry = -0.72 + ri * 0.09
        b.cylinder((cx, ry, 0.835), 0.022, 0.72, "mk_upholstery" if ri % 2 == 0 else "mk_chrome", segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for sx in (-0.41, 0.41):
        b.box((cx + sx, 0.0, 0.88), (0.042, 1.56, 0.09), "mk_gunmetal", bucket="mech")
    # Armored central X-ray detector tunnel hood (Y=-0.42..+0.42, Z=0.84..1.58) w/ leaded-vinyl entry strip curtains!
    b.chamfer_box((cx, 0.0, 1.24), (0.94, 0.84, 0.72), cut=0.055, mat="mkl_pearl_ceramic", bucket="plate")
    b.chamfer_box((cx, 0.0, 1.60), (0.76, 0.68, 0.08), cut=0.02, mat="mk_accent_blue", bucket="mech")
    b.cylinder((cx, 0.0, 1.68), 0.048, 0.09, "mk_emissive_amber", segs=16, bucket="raw")
    # Hanging segmented dark vinyl radiation-curtain strips at both tunnel mouths!
    for ty in (-0.425, 0.425):
        for si in range(7):
            sx_c = cx - 0.30 + si * 0.10
            b.box((sx_c, ty, 1.18), (0.088, 0.014, 0.54), "mk_upholstery", bucket="fine")
    # Passenger carry-on composite luggage tray entering front of conveyor!
    b.chamfer_box((cx, -0.62, 0.88), (0.48, 0.34, 0.08), cut=0.015, mat="mk_accent_blue", bucket="mech")
    b.chamfer_box((cx - 0.04, -0.62, 0.96), (0.34, 0.24, 0.12), cut=0.02, mat="mkl_fabric_rust", bucket="mech")

    # 3. Security officer inspection podium & tilted Tier-3 `SEC-12` MFD monitor, keypad, strobe & junction box!
    pal = _T3_LIVING_PALETTE
    b.chamfer_box((1.52, -0.18, 0.54), (0.44, 0.48, 1.08), cut=0.028, mat="mk_gunmetal", bucket="plate")
    b.chamfer_box((1.52, -0.18, 1.08), (0.48, 0.52, 0.05), cut=0.015, mat="mkl_pearl_ceramic", bucket="mech")
    b.cylinder((1.52, -0.02, 1.24), 0.024, 0.28, "mk_chrome", segs=12, bucket="smooth")
    b.push_xform(Matrix.Translation(Vector((1.52, -0.08, 1.42))) @ Matrix.Rotation(math.radians(22.0), 4, "Z"))
    t3.add_recessed_mfd_bezel_screen(
        b, center=(0.0, 0.0, 0.0), width=0.52, height=0.36, depth=0.052,
        tile="security_cam", hood_depth=0.028, rot=(math.radians(-14.0), 0.0, 0.0),
        bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_cyan", palette=pal,
    )
    b.pop_xform()
    t3.add_fresnel_strobe_beacon(
        b, center=(cx, 0.0, 1.62), radius=0.058, height=0.14, guard_posts=4, emitter_mat="emi_amber", palette=pal,
    )
    t3.add_keypad_access_terminal(
        b, center=(1.52, -0.425, 0.86), width=0.16, height=0.24, depth=0.038, palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, center=(1.52, 0.06, 0.48), width=0.22, height=0.18, depth=0.065, glands_bottom=2, glands_side=0,
        rot=(0.0, 0.0, math.pi), palette=pal,
    )
    t3.add_rivet_seam_strip(
        b, (ax - 0.72, -0.492, 0.28), (ax - 0.72, -0.492, 2.34), width=0.036, thick=0.007,
        pitch=0.18, up=(0.0, -1.0, 0.0), strip_mat="frame", palette=pal,
    )


def build_mkl_vending_dispenser_unit(b: LivingCivicMicroBuilder) -> None:
    """16. Tier-3 AAA beverage/ration vending kiosk w/ open-cage armored showcase (ZERO glass!), MFD touchscreen, keypad & chiller heatsink."""
    pal = _T3_LIVING_PALETTE

    # 1. Heavy chamfered anti-tip plinth & pearl/titanium outer cabinet body (1.42 x 0.96 x 2.34m, Z=0.0!)
    b.chamfer_box((0.0, 0.0, 0.06), (1.42, 0.90, 0.12), cut=0.05, mat="mk_gunmetal", bucket="heavy")
    b.box((0.0, -0.452, 0.075), (1.26, 0.014, 0.022), "mk_emissive_cyan", bucket="raw")
    b.chamfer_box((0.0, 0.38, 1.22), (1.40, 0.16, 2.22), cut=0.03, mat="mkl_pearl_ceramic", bucket="plate")
    b.chamfer_box((0.0, 0.0, 2.22), (1.42, 0.92, 0.24), cut=0.04, mat="mk_accent_blue", bucket="plate")
    b.chamfer_box((-0.65, 0.0, 1.20), (0.12, 0.90, 2.16), cut=0.028, mat="mkl_pearl_ceramic", bucket="plate")
    b.chamfer_box((0.46, 0.0, 1.20), (0.48, 0.90, 2.16), cut=0.028, mat="mk_armor_hull", bucket="plate")
    b.chamfer_box((-0.20, 0.0, 0.42), (0.94, 0.90, 0.62), cut=0.025, mat="mkl_pearl_ceramic", bucket="plate")
    # Illuminated top marquee header signage + side rivet seam strips + 3 heavy left-door knuckle hinges
    b.chamfer_box((0.0, -0.46, 2.22), (1.24, 0.04, 0.18), cut=0.012, mat="mk_gunmetal", bucket="mech")
    b.atlas_quad((0.0, -0.483, 2.22), 1.16, 0.14, atlas="signage", region="hydro_dome_a", facing="-Y")
    for hz in (0.44, 1.24, 1.96):
        t3.add_hinge_knuckle_pin(
            b, center=(-0.675, -0.42, hz), length=0.18, leaf_w=0.036, leaf_t=0.010, knuckle_r=0.012,
            knuckles=5, rot=(0.0, 0.0, math.pi * 0.5), palette=pal,
        )

    # 2. Backlit refrigerated open-view showcase bay (X=-0.58..+0.20, Z=0.74..2.06) — 100% OPAQUE Nanite-native (ZERO glass!)
    b.box((-0.19, 0.26, 1.40), (0.78, 0.02, 1.32), "mk_steel_dark", bucket="fine")
    for lx in (-0.57, 0.19):
        b.box((lx, -0.34, 1.40), (0.018, 0.024, 1.26), "mk_emissive_warm", bucket="raw")
    can_mats = ("mk_accent_red", "mk_accent_blue", "mk_hazard_yellow", "mkl_med_teal", "mk_accent_paint", "mkl_brushed_gold")
    for si in range(5):
        sz = 0.80 + si * 0.26
        b.box((-0.19, -0.02, sz), (0.76, 0.56, 0.020), "mk_armor_hull", bucket="mech")
        b.box((-0.19, -0.305, sz), (0.76, 0.012, 0.026), "mk_emissive_cyan" if si % 2 == 0 else "mk_emissive_amber", bucket="raw")
        # Slim horizontal stainless anti-theft retainer rail across showcase front (replaces translucent glass cleanly!)
        b.cylinder((-0.19, -0.442, sz + 0.085), 0.006, 0.78, "mk_chrome", segs=10, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        for col_i in range(6):
            px = -0.49 + col_i * 0.12
            pmat = can_mats[(si * 2 + col_i) % len(can_mats)]
            b.helical_coil((px, -0.14, sz + 0.055), 0.036, 0.24, 3.0, 0.0045, steps_per_turn=10, ring_segs=6, mat="mk_chrome", rot=(math.pi * 0.5, 0.0, 0.0))
            if si in (0, 1):
                for dy in (-0.18, -0.06):
                    b.cylinder((px, dy, sz + 0.075), 0.032, 0.125, pmat, segs=12, bucket="smooth")
                    b.cylinder((px, dy, sz + 0.140), 0.029, 0.008, "mk_chrome", segs=12, bucket="fine")
            elif si in (2, 3):
                # Opaque insulated anodized chrome/ceramic energy flasks w/ glowing status collars (ZERO glass!)
                b.bottle_or_vial(
                    (px, -0.14, sz + 0.012), height=0.17, radius=0.028,
                    body_mat="mk_chrome" if col_i % 2 == 0 else "mkl_pearl_ceramic",
                    cap_mat=pmat,
                    liquid_mat="mk_emissive_cyan" if col_i % 2 == 0 else "mk_emissive_amber",
                    segs=12,
                )
            else:
                b.chamfer_box((px, -0.14, sz + 0.095), (0.088, 0.048, 0.155), cut=0.010, mat=pmat, bucket="mech")
                b.box((px, -0.166, sz + 0.115), (0.068, 0.008, 0.042), "mkl_pearl_ceramic", bucket="fine")

    # Recessed dark perimeter showcase bezel + twin vertical chrome security guard rails (ZERO translucent glass!)
    for sx in (-0.585, 0.205):
        b.chamfer_box((sx, -0.452, 1.40), (0.034, 0.036, 1.38), cut=0.008, mat="mk_gunmetal", bucket="mech")
    for gz in (0.74, 2.06):
        b.chamfer_box((-0.19, -0.452, gz), (0.82, 0.036, 0.034), cut=0.008, mat="mk_gunmetal", bucket="mech")
    for vx in (-0.38, 0.00):
        b.cylinder((vx, -0.442, 1.40), 0.006, 1.32, "mk_chrome", segs=10, bucket="smooth")

    # 3. Lower illuminated dispense chute bay (Z=0.22..0.60) w/ recessed stainless push-flap & cyan glow!
    b.chamfer_box((-0.19, -0.36, 0.42), (0.76, 0.24, 0.34), cut=0.022, mat="mk_gunmetal", bucket="mech")
    b.box((-0.19, -0.32, 0.54), (0.64, 0.08, 0.016), "mk_emissive_cyan", bucket="raw")
    b.chamfer_box((-0.19, -0.42, 0.42), (0.64, 0.022, 0.22), cut=0.008, mat="mk_chrome", bucket="mech", rot=(math.radians(10.0), 0.0, 0.0))

    # 4. Right-hand Tier-3 recessed MFD touchscreen (`cargo_manifest`), tactile keypad terminal, NFC lens & service latch!
    t3.add_recessed_mfd_bezel_screen(
        b, center=(0.46, -0.445, 1.60), width=0.38, height=0.46, depth=0.055,
        tile="cargo_manifest", hood_depth=0.034, bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_cyan", palette=pal,
    )
    t3.add_keypad_access_terminal(
        b, center=(0.46, -0.448, 1.14), width=0.22, height=0.30, depth=0.044,
        housing_mat="gunmetal", scan_mat="emi_cyan", status_mat="emi_green", palette=pal,
    )
    t3.add_holo_projector_emitter_lens(
        b, center=(0.46, -0.452, 0.84), radius=0.052, height=0.036,
        rot=(math.pi * 0.5, 0.0, 0.0), housing_mat="gunmetal", ring_mat="brass", emitter_mat="emi_amber", palette=pal,
    )
    t3.add_compression_latch_handle(
        b, center=(0.46, -0.452, 0.46), width=0.14, height=0.20, depth=0.035,
        paddle_mat="accent", palette=pal,
    )

    # 5. Rear refrigeration condenser louver, cooling-fin chiller radiator & NEMA power junction box!
    t3.add_angled_louver_vent_grille(
        b, center=(0.0, 0.452, 0.54), width=1.08, height=0.52, depth=0.045,
        blade_count=8, angle_deg=24.0, rot=(0.0, 0.0, math.pi), palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, center=(-0.22, 0.445, 1.38), width=0.58, depth=0.070, height=0.42, fin_count=14,
        rot=(0.0, 0.0, math.pi), palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, center=(0.36, 0.445, 1.38), width=0.26, height=0.22, depth=0.070, glands_bottom=3, glands_side=0,
        rot=(0.0, 0.0, math.pi), palette=pal,
    )


def build_mkl_curved_reception_counter_4m(b: LivingCivicMicroBuilder) -> None:
    """17. Sleek 4m curved starport/corporate reception desk w/ ribbed white composite front, warm cove glow & dual PRT-03 terminals."""
    # Gentle concave welcome arc centered at (0.0, +4.4, 0.0), sweeping -25 deg to +25 deg (span ~4.0m)!
    cy = 4.40
    r_mid = 4.45

    # 1. Recessed dark gunmetal toe-kick plinth + warm continuous lower cove glow!
    b.arc_extrude_profile(
        [(r_mid - 0.38, 0.0), (r_mid + 0.40, 0.0), (r_mid + 0.40, 0.12), (r_mid - 0.38, 0.12)],
        ang_start_deg=-25.5, ang_end_deg=25.5, segs_arc=36,
        center=(0.0, cy, 0.0), mat="mk_gunmetal", bucket="heavy",
    )
    b.arc_extrude_profile(
        [(r_mid + 0.39, 0.085), (r_mid + 0.42, 0.085), (r_mid + 0.42, 0.115), (r_mid + 0.39, 0.115)],
        ang_start_deg=-25.0, ang_end_deg=25.0, segs_arc=32,
        center=(0.0, cy, 0.0), mat="mk_emissive_warm", bucket="raw",
    )

    # 2. Main sweeping curved pearl-white composite counter body (Z=0.12..1.04) w/ 36 crisp vertical sculptural ribs!
    b.arc_extrude_profile(
        [(r_mid - 0.42, 0.12), (r_mid + 0.46, 0.12), (r_mid + 0.48, 0.96), (r_mid - 0.42, 0.96)],
        ang_start_deg=-26.0, ang_end_deg=26.0, segs_arc=36,
        center=(0.0, cy, 0.0), mat="mkl_pearl_ceramic", bucket="smooth",
    )
    # 35 vertical architectural fluted pearl/gold ribs wrapping the public front (-Y) face!
    for ri in range(35):
        a = math.radians(-24.8 + ri * (49.6 / 34.0))
        rx, ry = math.sin(a) * (r_mid + 0.485), cy - math.cos(a) * (r_mid + 0.485)
        b.chamfer_box((rx, ry, 0.54), (0.042, 0.048, 0.80), cut=0.010, mat="mkl_pearl_ceramic", bucket="mech", rot=(0.0, 0.0, a))
    # Horizontal brushed-gold architectural accent rail & warm under-counter transaction cove light!
    b.arc_extrude_profile(
        [(r_mid + 0.485, 0.24), (r_mid + 0.525, 0.24), (r_mid + 0.525, 0.285), (r_mid + 0.485, 0.285)],
        ang_start_deg=-26.0, ang_end_deg=26.0, segs_arc=36,
        center=(0.0, cy, 0.0), mat="mkl_brushed_gold", bucket="mech",
    )
    b.arc_extrude_profile(
        [(r_mid + 0.47, 0.965), (r_mid + 0.515, 0.965), (r_mid + 0.515, 0.995), (r_mid + 0.47, 0.995)],
        ang_start_deg=-25.5, ang_end_deg=25.5, segs_arc=32,
        center=(0.0, cy, 0.0), mat="mk_emissive_warm", bucket="raw",
    )

    # 3. Floating curved dark-stone & warm-walnut transaction counter ledge (Z=1.00..1.14) + inner lower agent desk (Z=0.76)!
    b.arc_extrude_profile(
        [(r_mid + 0.14, 1.00), (r_mid + 0.56, 1.00), (r_mid + 0.56, 1.08), (r_mid + 0.14, 1.08)],
        ang_start_deg=-26.2, ang_end_deg=26.2, segs_arc=36,
        center=(0.0, cy, 0.0), mat="mk_ceramic_tile", bucket="plate",
    )
    b.arc_extrude_profile(
        [(r_mid + 0.26, 1.08), (r_mid + 0.52, 1.08), (r_mid + 0.52, 1.125), (r_mid + 0.26, 1.125)],
        ang_start_deg=-20.0, ang_end_deg=20.0, segs_arc=30,
        center=(0.0, cy, 0.0), mat="mkl_warm_timber", bucket="mech",
    )
    # Inner agent desk surface + end cheeks + under-desk drawer pedestals
    b.arc_extrude_profile(
        [(r_mid - 0.52, 0.74), (r_mid + 0.16, 0.74), (r_mid + 0.16, 0.80), (r_mid - 0.52, 0.80)],
        ang_start_deg=-25.5, ang_end_deg=25.5, segs_arc=34,
        center=(0.0, cy, 0.0), mat="mkl_warm_timber", bucket="plate",
    )
    # End privacy side wings capping the curved reception desk
    for sgn in (-1.0, 1.0):
        a = math.radians(sgn * 26.2)
        ex, ey = math.sin(a) * r_mid, cy - math.cos(a) * r_mid
        b.push_xform(Matrix.Translation(Vector((ex, ey, 0.0))) @ Matrix.Rotation(a, 4, "Z"))
        b.chamfer_box((0.0, 0.0, 0.54), (0.14, 1.12, 1.08), cut=0.028, mat="mk_armor_hull", bucket="plate")
        b.box((0.0, 0.0, 0.54), (0.155, 0.96, 0.042), "mkl_brushed_gold", bucket="fine")
        b.pop_xform()

    # 4. Dual inlaid angled `PRT-03` (`flight_departures`) agent terminals + desk mics + guest badge scanner!
    for ang_deg in (-11.0, 11.0):
        a = math.radians(ang_deg)
        tx, ty = math.sin(a) * (r_mid - 0.12), cy - math.cos(a) * (r_mid - 0.12)
        b.push_xform(Matrix.Translation(Vector((tx, ty, 0.80))) @ Matrix.Rotation(a, 4, "Z"))
        # Low-profile brushed-titanium monitor pedestal & tilted `PRT-03` screen facing inner agent (+Y) & guest badge pad!
        b.cylinder((0.0, 0.0, 0.12), 0.024, 0.24, "mk_chrome", segs=12, bucket="smooth")
        b.chamfer_box((0.0, 0.0, 0.30), (0.62, 0.045, 0.36), cut=0.014, mat="mk_gunmetal", bucket="mech", rot=(math.radians(16.0), 0.0, 0.0))
        b.atlas_quad((0.0, 0.025, 0.30), 0.56, 0.30, atlas="ui", region="flight_departures", facing="+Y", tilt_x=math.radians(16.0))
        # Guest-facing mini flight status screen inlaid on the front side of the monitor shell!
        b.atlas_quad((0.0, -0.025, 0.30), 0.44, 0.22, atlas="ui", region="flight_departures", facing="-Y", tilt_x=math.radians(16.0))
        # Agent keyboard + sleek gooseneck desk microphone
        b.chamfer_box((0.0, 0.20, 0.016), (0.38, 0.14, 0.018), cut=0.005, mat="mk_gunmetal", bucket="fine")
        b.bezier_hose((0.28, 0.12, 0.01), (0.30, 0.16, 0.18), (0.26, 0.22, 0.26), (0.20, 0.24, 0.24), radius=0.006, segs=10, ring_segs=8, mat="mk_chrome", n_clamps=0, add_fittings=False)
        b.pop_xform()
    # Central front illuminated starport desk badge (`sector_07_transit`) & Tier-3 biometric scanner, drawers & MFDs!
    pal = _T3_LIVING_PALETTE
    b.chamfer_box((0.0, cy - r_mid - 0.515, 0.64), (0.96, 0.05, 0.26), cut=0.015, mat="mk_gunmetal", bucket="mech")
    b.atlas_quad((0.0, cy - r_mid - 0.544, 0.64), 0.86, 0.20, atlas="signage", region="sector_07_transit", facing="-Y")
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, cy - r_mid - 0.38, 1.125), radius=0.085, height=0.042,
        housing_mat="gunmetal", ring_mat="brass", emitter_mat="emi_cyan", palette=pal,
    )
    for ang_deg in (-16.0, 16.0):
        a = math.radians(ang_deg)
        dx_d, dy_d = math.sin(a) * (r_mid - 0.44), cy - math.cos(a) * (r_mid - 0.44)
        b.push_xform(Matrix.Translation(Vector((dx_d, dy_d, 0.48))) @ Matrix.Rotation(a + math.pi, 4, "Z"))
        t3.add_recessed_drawer_pull_front(
            b, center=(0.0, 0.0, 0.0), width=0.56, height=0.20, thick=0.024,
            front_mat="ceramic", pull_mat="brass", palette=pal,
        )
        t3.add_recessed_drawer_pull_front(
            b, center=(0.0, 0.0, -0.22), width=0.56, height=0.20, thick=0.024,
            front_mat="ceramic", pull_mat="brass", palette=pal,
        )
        b.pop_xform()
    t3.add_cable_gland_junction_box(
        b, center=(0.0, cy - r_mid + 0.36, 0.32), width=0.26, height=0.20, depth=0.075, glands_bottom=3, glands_side=0,
        rot=(0.0, 0.0, math.pi), palette=pal,
    )
    t3.add_recessed_mfd_bezel_screen(
        b, center=(0.0, cy - r_mid + 0.14, 0.94), width=0.44, height=0.24, depth=0.045,
        tile="flight_departures", hood_depth=0.022, rot=(math.radians(-22.0), 0.0, math.pi),
        bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_cyan", palette=pal,
    )


def build_mkl_glass_elevator_car_4m(b: LivingCivicMicroBuilder) -> None:
    """18. Panoramic brushed-titanium & glass vertical transit lift cab w/ structural corner rails, backlit louver & call bollard."""
    # 1. Under-floor shock-buffer chassis & tiled floor deck (2.36 x 2.24m cab, Z=0..0.32)
    b.chamfer_box((0.0, 0.0, 0.14), (2.28, 2.16, 0.22), cut=0.08, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.28), (2.36, 2.24, 0.08), cut=0.08, mat="mk_ceramic_tile", bucket="plate")
    b.box((0.0, -1.09, 0.322), (1.38, 0.08, 0.012), "mkl_brushed_gold", bucket="fine")
    # 4 Under-car hydraulic shock buffers & guide-rail roller shoes on left/right flanks
    for sx in (-1.0, 1.0):
        for sy in (-0.82, 0.82):
            b.cylinder((sx * 0.96, sy, 0.04), 0.075, 0.08, "mk_chrome", segs=14, bucket="mech")
        # Vertical structural elevator guide-rail columns on +/-X flanks (Z=0..3.42) w/ external roller shoes!
        gx = sx * 1.24
        b.ibeam((gx, 0.0, 0.0), (gx, 0.0, 3.42), depth=0.18, flange_w=0.14, web_t=0.032, flange_t=0.032, mat="mk_steel_frame", bucket="mech")
        for rz in (0.36, 3.04):
            b.chamfer_box((sx * 1.16, 0.0, rz), (0.18, 0.34, 0.22), cut=0.022, mat="mk_gunmetal", bucket="mech")
            for wy in (-0.11, 0.11):
                b.cylinder((sx * 1.22, wy, rz), 0.055, 0.045, "mk_accent_paint", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))

    # 2. 4 Sculpted brushed-titanium corner structural stanchions + panoramic 3-sided architectural glass walls (Z=0.30..2.98)!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.chamfer_box((sx * 1.10, sy * 1.04, 1.64), (0.16, 0.16, 2.68), cut=0.032, mat="mk_armor_hull", bucket="plate")
            b.box((sx * 1.03, sy * 0.97, 1.64), (0.022, 0.022, 2.48), "mk_emissive_cyan", bucket="raw")
    # Back & side open-panoramic architectural safety balustrades w/ brushed-titanium mullions & gold handrails (ZERO glass!)
    pal = _T3_LIVING_PALETTE
    # Rear lower kick-skirt & slim horizontal panoramic chrome guard rails (open upper sightlines!)
    b.chamfer_box((0.0, 1.06, 0.68), (2.06, 0.045, 0.72), cut=0.012, mat="mkl_pearl_ceramic", bucket="plate")
    b.box((0.0, 1.06, 1.64), (0.05, 0.05, 2.56), "mk_armor_hull", bucket="mech")
    for hz_rail in (1.42, 1.88, 2.34, 2.74):
        b.cylinder((0.0, 1.06, hz_rail), 0.009, 2.04, "mk_chrome", segs=10, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 1.12, 0.0, 0.68), (0.045, 1.94, 0.72), cut=0.012, mat="mkl_pearl_ceramic", bucket="plate")
        b.box((sx * 1.12, 0.0, 1.64), (0.05, 0.05, 2.56), "mk_armor_hull", bucket="mech")
        for hz_rail in (1.42, 1.88, 2.34, 2.74):
            b.cylinder((sx * 1.12, 0.0, hz_rail), 0.009, 1.92, "mk_chrome", segs=10, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        # Brushed-gold interior passenger handrail along each side wall + rear wall
        b.tube((sx * 1.02, -0.82, 1.16), (sx * 1.02, 0.88, 1.16), 0.018, "mkl_brushed_gold", segs=12, bucket="smooth")
        for hy in (-0.64, 0.0, 0.64):
            b.tube((sx * 1.02, hy, 1.16), (sx * 1.10, hy, 1.16), 0.012, "mk_chrome", segs=8, bucket="smooth")
    b.tube((-0.94, 0.96, 1.16), (0.94, 0.96, 1.16), 0.018, "mkl_brushed_gold", segs=12, bucket="smooth")
    # Interior Tier-3 floor-selector MFD touchscreen panel mounted inside front-right pillar (`flight_departures`)
    t3.add_recessed_mfd_bezel_screen(
        b, center=(0.94, -0.96, 1.44), width=0.22, height=0.34, depth=0.044,
        tile="flight_departures", hood_depth=0.020, rot=(0.0, 0.0, math.pi),
        bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_cyan", palette=pal,
    )

    # 3. Partially open twin sliding armored-frame entry doors (-Y front face, open vision bars — ZERO glass!)
    t3.add_sliding_door_track_and_seal(
        b, center=(0.0, -1.04, 2.86), length=2.16, track_w=0.14, track_h=0.075, is_overhead=True, palette=pal,
    )
    for sgn in (-1.0, 1.0):
        # Doors slid open to leave a clean 1.04m navigable center entry gap!
        dx = sgn * 0.74
        b.chamfer_box((dx, -1.04, 0.72), (0.56, 0.055, 0.78), cut=0.012, mat="mk_armor_hull", bucket="mech")
        b.chamfer_box((dx, -1.04, 2.66), (0.56, 0.055, 0.24), cut=0.012, mat="mk_armor_hull", bucket="mech")
        for ex_d in (-0.24, 0.24):
            b.chamfer_box((dx + ex_d, -1.04, 1.56), (0.075, 0.055, 2.44), cut=0.010, mat="mk_armor_hull", bucket="mech")
        for vz_d in (1.36, 1.84, 2.30):
            b.cylinder((dx, -1.04, vz_d), 0.008, 0.44, "mk_chrome", segs=10, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.box((dx - sgn * 0.26, -1.04, 1.56), (0.024, 0.062, 2.42), "mk_gunmetal", bucket="fine")

    # 4. Backlit architectural slatted ceiling louver + top traction hoist sheave crown (Z=2.92..3.42)!
    b.chamfer_box((0.0, 0.0, 3.04), (2.42, 2.30, 0.24), cut=0.06, mat="mkl_pearl_ceramic", bucket="plate")
    b.box((0.0, 0.0, 2.91), (1.92, 1.80, 0.018), "mk_emissive_warm", bucket="raw")
    # Architectural ceiling baffle louvers diffusing the warm overhead light
    for bi in range(9):
        by = -0.80 + bi * 0.20
        b.box((0.0, by, 2.88), (1.88, 0.026, 0.065), "mkl_warm_timber", bucket="mech")
    # Overhead steel crosshead beam, traction sheave pulley & 4 vertical steel hoist ropes!
    b.ibeam((-1.18, 0.0, 3.24), (1.18, 0.0, 3.24), depth=0.16, flange_w=0.14, web_t=0.03, flange_t=0.03, mat="mk_gunmetal", bucket="mech")
    b.cylinder((0.0, 0.0, 3.30), 0.24, 0.16, "mk_armor_hull", segs=24, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    for rx in (-0.05, -0.017, 0.017, 0.05):
        b.cylinder((rx, 0.0, 3.36), 0.008, 0.22, "mk_chrome", segs=8, bucket="smooth")
    # Front lintel floor-number header (`sector_07_transit`)
    b.atlas_quad((0.0, -1.155, 3.04), 0.92, 0.16, atlas="signage", region="sector_07_transit", facing="-Y")

    # 5. Sleek freestanding external call-panel bollard standing beside front-right entry (X=+1.48, Y=-1.24, Z=0..1.38)!
    bx, by = 1.48, -1.24
    b.chamfer_box((bx, by, 0.04), (0.34, 0.28, 0.08), cut=0.04, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((bx, by, 0.68), (0.24, 0.18, 1.24), cut=0.032, mat="mkl_pearl_ceramic", bucket="plate")
    b.chamfer_box((bx, by - 0.085, 0.96), (0.18, 0.03, 0.56), cut=0.010, mat="mk_gunmetal", bucket="mech")
    b.atlas_quad((bx, by - 0.103, 1.08), 0.14, 0.18, atlas="ui", region="flight_departures", facing="-Y")
    # Illuminated UP / DOWN call buttons + Wave 6G Tier-3 call keypad & under-car hydraulic buffers
    b.cylinder((bx, by - 0.104, 0.88), 0.026, 0.014, "mk_emissive_cyan", segs=14, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((bx, by - 0.104, 0.79), 0.026, 0.014, "mk_emissive_amber", segs=14, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_keypad_access_terminal(
        b, center=(bx, by - 0.092, 1.12), width=0.16, height=0.24, depth=0.036, palette=pal,
    )
    for sx in (-0.96, 0.96):
        t3.add_telescoping_hydraulic_piston(
            b, p0=(sx, -0.82, 0.01), p1=(sx, -0.82, 0.24), barrel_r=0.048, extend_frac=0.42, stages=2,
            barrel_mat="gunmetal", collar_mat="brass", rod_mat="chrome", palette=pal,
        )


def build_mkl_atrium_planter_bench_4m(b: LivingCivicMicroBuilder) -> None:
    """19. Tier-3 AAA double-sided lobby planter bench w/ bullnose slat decks, coping drip-trim, gusset brackets & lush 3D botanical trough."""
    pal = _T3_LIVING_PALETTE

    # 1. Central elevated chamfered pearl-ceramic & brushed-gold planter trough (3.86 x 0.82 x 0.74m, Z=0.0!)
    b.chamfer_box((0.0, 0.0, 0.06), (3.62, 0.82, 0.12), cut=0.14, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.135), (3.54, 0.76, 0.024), cut=0.12, mat="mk_emissive_warm", bucket="raw")
    b.chamfer_box((0.0, 0.0, 0.44), (3.76, 0.78, 0.60), cut=0.16, mat="mkl_pearl_ceramic", bucket="plate")
    # Sloped architectural coping drip-trim capping both north & south planter rims + brushed-gold expansion straps!
    for sy in (-1.0, 1.0):
        t3.add_architectural_coping_drip_trim(
            b, center=(0.0, sy * 0.34, 0.70), length=3.74, width=0.16, height=0.072, joints=4,
            rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi),
            coping_mat="ceramic", trim_mat="brass", drip_mat="dark", cleat_mat="chrome", palette=pal,
        )
    # Recessed architectural expansion-joint cleats on planter end caps (-X/+X)
    for sx in (-1.88, 1.88):
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx, 0.0, 0.42), width=0.38, height=0.34, thick=0.016, cols=2, rows=2,
            rot=(0.0, math.copysign(math.pi * 0.5, sx), 0.0), plate_mat="gunmetal", bolt_mat="brass", palette=pal,
        )
    # Rich dark mulched soil bed inside trough + 5 opaque bronze architectural botanical uplights!
    b.chamfer_box((0.0, 0.0, 0.715), (3.52, 0.56, 0.06), cut=0.10, mat="mkl_soil_mulch", bucket="smooth")
    for ux in (-1.40, -0.70, 0.0, 0.70, 1.40):
        b.cylinder((ux, 0.0, 0.75), 0.042, 0.036, "mk_gunmetal", segs=16, bucket="fine")
        b.ring((ux, 0.0, 0.768), 0.045, 0.030, 0.014, "mkl_brushed_gold", segs=16, bucket="fine")
        b.cylinder((ux, 0.0, 0.768), 0.028, 0.010, "mk_emissive_warm", segs=14, bucket="raw")

    # 2. 12 Sculpted Tier-3 cantilevered gusset support brackets cradling BOTH sides (-Y and +Y) of the lobby bench!
    for rx in (-1.58, -0.95, -0.32, 0.32, 0.95, 1.58):
        for sy in (-1.0, 1.0):
            b.beam((rx, sy * 0.36, 0.16), (rx, sy * 0.86, 0.41), 0.068, 0.088, "mk_armor_hull", bucket="mech")
            t3.add_gusset_bracket_rib(
                b, center=(rx, sy * 0.38, 0.42), length=0.42, height=0.26, thick=0.024, flange_w=0.068,
                lightening_holes=2, rot=(math.pi, 0.0, -math.pi * 0.5 if sy < 0 else math.pi * 0.5),
                mat="hull", flange_mat="gunmetal", bolt_mat="chrome", palette=pal,
            )
            # Low reclined backrest rib bracket
            b.beam((rx, sy * 0.41, 0.43), (rx, sy * 0.36, 0.78), 0.052, 0.048, "mk_armor_hull", bucket="mech")
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * 0.68, 0.388), (3.72, 0.026, 0.016), "mk_emissive_warm", bucket="raw")

    # 3. Tier-3 profiled bullnose hardwood bench decks on BOTH sides (EXACT seat top Z=0.49 matching hip_z=0.49!) + backrests!
    for sy in (-1.0, 1.0):
        t3.add_bullnose_slat_bench_deck(
            b, center=(0.0, sy * 0.685, 0.460), length=3.92, depth=0.49, thick=0.058, slat_count=5,
            slat_mat="wood", rail_mat="gunmetal", bolt_mat="chrome", spacer_mat="dark", palette=pal,
        )
        # 3 angled bullnose backrest slats per side w/ brushed-gold end ferrules
        for bi in range(3):
            y_b = sy * (0.415 - bi * 0.022)
            z_b = 0.56 + bi * 0.095
            b.chamfer_box((0.0, y_b, z_b), (3.76, 0.032, 0.072), cut=0.008, mat="mkl_warm_timber", bucket="mech", rot=(sy * math.radians(-14.0), 0.0, 0.0))
            for ex in (-1.88, 1.88):
                b.chamfer_box((ex, y_b, z_b), (0.022, 0.036, 0.076), cut=0.005, mat="mkl_brushed_gold", bucket="fine", rot=(sy * math.radians(-14.0), 0.0, 0.0))

    # 4. Lush central illuminated fern & tropical atrium foliage trough (132 sculpted 3D curved leaves, Z <= 1.087!)
    for li in range(132):
        u = (li + 0.5) / 132.0
        lx = -1.62 + u * 3.24 + 0.05 * math.sin(li * 4.1)
        ly = 0.18 * math.sin(li * 2.7)
        az = li * 2.39996
        ca, sa = math.cos(az), math.sin(az)
        is_tall = (li % 3 == 0)
        pitch_z = 0.76 if is_tall else 0.44
        ldir = (ca * 0.65, sa * 0.85, pitch_z)
        llen = (0.40 if is_tall else 0.29) + 0.07 * ((li * 13 % 5) / 5.0)
        lw = 0.092 if is_tall else 0.070
        lmat = "mkl_foliage_palm" if li % 2 == 0 else "mkl_foliage_lush"
        b.sculpted_leaf(
            (lx, ly, 0.74), ldir, length=llen, width=lw,
            arch=0.085 if is_tall else 0.060, fold_v=0.016,
            roll_rad=math.sin(li * 1.9) * 0.30, mat=lmat, segs_len=5,
        )


def build_mkl_ring_chandelier_4m(b: LivingCivicMicroBuilder) -> None:
    """20. Suspended 4m-diameter concentric brushed-gold & matte-white aerospace light ring w/ radial cables & warm coves."""
    # Pivot = ceiling_top (ceiling canopy hub at Z=0.0, rings hanging gracefully down to Z=-1.56m!)
    # 1. Machined chamfered ceiling canopy hub (Z=-0.10..0.0) w/ anchor bolts & glowing accent trim
    b.cylinder((0.0, 0.0, -0.04), 0.42, 0.08, "mkl_pearl_ceramic", segs=36, bucket="plate")
    b.ring((0.0, 0.0, -0.082), 0.43, 0.36, 0.024, "mkl_brushed_gold", segs=36, bucket="mech")
    b.bolt_circle((0.0, 0.0, -0.088), 0.39, 12, rot=(math.pi, 0.0, 0.0), bolt_r=0.010, mat="mk_chrome")
    b.cylinder((0.0, 0.0, -0.095), 0.14, 0.022, "mk_emissive_warm", segs=24, bucket="raw")

    # 2. Three stepped concentric aerospace airfoil light rings (Outer R=1.96m, Mid R=1.30m, Inner R=0.68m)!
    ring_specs = [
        # (r_mid, z_hang, half_w, height, n_cables, tilt_deg)
        (1.94, -1.16, 0.062, 0.125, 8, 0.0),
        (1.30, -1.38, 0.056, 0.112, 6, 4.5),
        (0.68, -1.56, 0.048, 0.096, 4, -5.0),
    ]
    for ridx, (rm, zh, hw, hh, nc, tilt_deg) in enumerate(ring_specs):
        b.push_xform(Matrix.Translation(Vector((0.0, 0.0, zh))) @ Euler((math.radians(tilt_deg), math.radians(-tilt_deg * 0.6), 0.0), "XYZ").to_matrix().to_4x4())
        # Sculpted aerospace airfoil cross-section ring in matte pearl-white ceramic (upper bevel) + brushed-gold outer belt!
        prof_white = [
            (rm - hw, 0.0),
            (rm - hw * 0.72, hh * 0.55),
            (rm + hw * 0.72, hh * 0.55),
            (rm + hw, 0.0),
            (rm + hw * 0.85, -hh * 0.38),
            (rm - hw * 0.85, -hh * 0.38),
        ]
        b.arc_extrude_profile(prof_white, 0.0, 360.0, segs_arc=64, mat="mkl_pearl_ceramic", bucket="smooth", cap_ends=False)
        # Outer brushed champagne-gold machined trim fascia
        prof_gold = [
            (rm + hw * 0.94, -hh * 0.24),
            (rm + hw * 1.18, -hh * 0.14),
            (rm + hw * 1.18, hh * 0.26),
            (rm + hw * 0.94, hh * 0.34),
        ]
        b.arc_extrude_profile(prof_gold, 0.0, 360.0, segs_arc=64, mat="mkl_brushed_gold", bucket="mech", cap_ends=False)
        # Continuous downward recessed warm architectural LED diffuser cove (`mk_emissive_warm`)!
        prof_glow = [
            (rm - hw * 0.68, -hh * 0.36),
            (rm + hw * 0.68, -hh * 0.36),
            (rm + hw * 0.60, -hh * 0.50),
            (rm - hw * 0.60, -hh * 0.50),
        ]
        b.arc_extrude_profile(prof_glow, 0.0, 360.0, segs_arc=60, mat="mk_emissive_warm", bucket="raw", cap_ends=False)
        # Decorative machined gold suspension anchor bosses around top of ring
        for ci in range(nc):
            a = ci * (2.0 * math.pi / nc) + ridx * 0.38
            bx, by = math.cos(a) * rm, math.sin(a) * rm
            b.cylinder((bx, by, hh * 0.58), 0.022, 0.045, "mkl_brushed_gold", segs=10, bucket="fine")
        b.pop_xform()

        # Taut radial stainless aircraft suspension cables + turnbuckles connecting ring bosses up to ceiling canopy!
        rmat = Euler((math.radians(tilt_deg), math.radians(-tilt_deg * 0.6), 0.0), "XYZ").to_matrix()
        for ci in range(nc):
            a = ci * (2.0 * math.pi / nc) + ridx * 0.38
            p_ring = Vector((0.0, 0.0, zh)) + (rmat @ Vector((math.cos(a) * rm, math.sin(a) * rm, hh * 0.60)))
            p_ceil = Vector((math.cos(a) * (0.18 + ridx * 0.08), math.sin(a) * (0.18 + ridx * 0.08), -0.06))
            b.tube(tuple(p_ceil), tuple(p_ring), 0.0055, "mk_chrome", segs=8, bucket="smooth")
            # Machined turnbuckle tensioner near upper third of each cable
            p_tb = p_ceil.lerp(p_ring, 0.24)
            p_tb2 = p_ceil.lerp(p_ring, 0.32)
            b.tube(tuple(p_tb), tuple(p_tb2), 0.011, "mkl_brushed_gold", segs=8, bucket="fine")
    # Wave 6G Tier-3 ceiling canopy anchor flange, optical down-emitter, LED driver heatsink & junction plates
    pal = _T3_LIVING_PALETTE
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, -0.004), outer_r=0.40, inner_r=0.22, height=0.068, bolt_count=12, gusset_count=4,
        rot=(math.pi, 0.0, 0.0), mat="gunmetal", bolt_mat="brass", palette=pal,
    )
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, 0.0, -0.068), radius=0.14, height=0.055, rot=(math.pi, 0.0, 0.0),
        housing_mat="gunmetal", ring_mat="brass", emitter_mat="emi_warm", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, center=(0.0, 0.0, -0.042), width=0.28, depth=0.28, height=0.055, fin_count=8,
        fin_mat="gunmetal", pipe_mat="brass", palette=pal,
    )


def build_mkl_holo_directory_kiosk(b: LivingCivicMicroBuilder) -> None:
    """21. Tier-3 AAA double-sided starport wayfinding monolith w/ recessed dual MFD displays (ZERO glass!), holo lens, keypad & louvers."""
    pal = _T3_LIVING_PALETTE

    # 1. Heavy chamfered pedestal plinth w/ recessed cyan guide glow & bolted anchor plates (Z=0.0..0.24)
    b.chamfer_box((0.0, 0.0, 0.06), (1.38, 0.84, 0.12), cut=0.12, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.135), (1.30, 0.76, 0.026), cut=0.10, mat="mk_emissive_cyan", bucket="raw")
    b.chamfer_box((0.0, 0.0, 0.20), (1.24, 0.68, 0.11), cut=0.10, mat="mk_armor_hull", bucket="plate")
    for sx in (-0.66, 0.66):
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx, 0.0, 0.12), width=0.16, height=0.40, thick=0.022, cols=1, rows=3,
            plate_mat="gunmetal", bolt_mat="chrome", palette=pal,
        )

    # 2. Swept brushed-titanium & pearl-ceramic twin side wings framing the vertical monolith (Z=0.22..2.42)
    b.chamfer_box((0.0, 0.0, 1.32), (1.06, 0.28, 2.12), cut=0.04, mat="mk_gunmetal", bucket="plate")
    for sx in (-1.0, 1.0):
        wing_pts = [
            (-0.26, 0.22), (0.26, 0.22), (0.30, 0.92), (0.24, 2.28),
            (0.14, 2.42), (-0.14, 2.42), (-0.24, 2.28), (-0.30, 0.92),
        ]
        b.extrude_poly(wing_pts, 0.14, axis="X", center=(sx * 0.59, 0.0, 0.0), mat="mkl_pearl_ceramic", bucket="plate")
        b.box((sx * 0.665, 0.0, 1.34), (0.018, 0.042, 1.92), "mk_emissive_cyan", bucket="raw")
        b.box((sx * 0.62, -0.265, 1.32), (0.04, 0.025, 1.88), "mkl_brushed_gold", bucket="mech")
        # Side cooling louver grilles + aerospace rivet seam strips
        t3.add_angled_louver_vent_grille(
            b, center=(sx * 0.665, 0.0, 0.54), width=0.36, height=0.44, depth=0.040,
            blade_count=8, angle_deg=24.0, rot=(0.0, 0.0, sx * math.pi * 0.5), palette=pal,
        )
        t3.add_rivet_seam_strip(
            b, (sx * 0.662, -0.14, 0.88), (sx * 0.662, -0.14, 2.14), width=0.042, thick=0.010, pitch=0.14,
            up=(sx, 0.0, 0.0), strip_mat="brass", palette=pal,
        )
        t3.add_rivet_seam_strip(
            b, (sx * 0.662, 0.14, 0.88), (sx * 0.662, 0.14, 2.14), width=0.042, thick=0.010, pitch=0.14,
            up=(sx, 0.0, 0.0), strip_mat="gunmetal", palette=pal,
        )
        t3.add_cooling_fin_heatsink_block(
            b, center=(sx * 0.64, 0.0, 1.24), width=0.24, depth=0.065, height=0.38, fin_count=10,
            rot=(0.0, 0.0, sx * math.pi * 0.5), palette=pal,
        )
    t3.add_cable_gland_junction_box(
        b, center=(0.0, 0.30, 0.36), width=0.28, height=0.20, depth=0.075, glands_bottom=3, glands_side=0,
        rot=(0.0, 0.0, math.pi), palette=pal,
    )

    # Overhead illuminated starport header crown (`sector_07_transit` on both faces!)
    b.chamfer_box((0.0, 0.0, 2.32), (1.28, 0.36, 0.22), cut=0.035, mat="mk_armor_hull", bucket="plate")
    for sy, face in ((-1.0, "-Y"), (1.0, "+Y")):
        b.atlas_quad((0.0, sy * 0.184, 2.32), 0.96, 0.16, atlas="signage", region="sector_07_transit", facing=face)

    # 3. Double-sided Tier-3 recessed vertical MFD directory displays (Front PRT-03 + Back NAV-01, 100% OPAQUE — ZERO glass!)
    for sy, rot_z, reg in ((-1.0, 0.0, "flight_departures"), (1.0, math.pi, "nav_starchart")):
        t3.add_recessed_mfd_bezel_screen(
            b, center=(0.0, sy * 0.155, 1.50), width=0.96, height=1.28, depth=0.065,
            tile=reg, hood_depth=0.042, rot=(0.0, 0.0, rot_z),
            bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_cyan", palette=pal,
        )

    # 4. Cantilevered tilted interactive touchscreen console on front (`nav_starchart`) w/ Tier-3 holo emitter lens & keypad!
    b.chamfer_box((0.0, -0.34, 0.82), (0.94, 0.44, 0.16), cut=0.032, mat="mkl_pearl_ceramic", bucket="plate", rot=(math.radians(-30.0), 0.0, 0.0))
    b.chamfer_box((0.0, -0.36, 0.86), (0.82, 0.34, 0.045), cut=0.014, mat="mk_gunmetal", bucket="mech", rot=(math.radians(-30.0), 0.0, 0.0))
    b.atlas_quad((0.0, -0.37, 0.886), 0.50, 0.24, atlas="ui", region="nav_starchart", facing="+Z", tilt_x=math.radians(-30.0))
    t3.add_holo_projector_emitter_lens(
        b, center=(0.33, -0.36, 0.878), radius=0.062, height=0.045,
        rot=(math.radians(-30.0), 0.0, 0.0), housing_mat="gunmetal", ring_mat="brass", emitter_mat="emi_cyan", palette=pal,
    )
    t3.add_keypad_access_terminal(
        b, center=(-0.34, -0.36, 0.885), width=0.14, height=0.20, depth=0.032,
        rot=(math.radians(60.0), 0.0, 0.0), housing_mat="gunmetal", scan_mat="emi_cyan", palette=pal,
    )

    # 5. Overhead starport comms sensor mast & twin compact opaque Fresnel status beacons (Z <= 2.51)!
    t3.add_holo_projector_emitter_lens(
        b, center=(0.0, 0.0, 2.43), radius=0.095, height=0.075,
        housing_mat="gunmetal", ring_mat="brass", emitter_mat="emi_cyan", palette=pal,
    )
    for sx in (-0.42, 0.42):
        t3.add_fresnel_strobe_beacon(
            b, center=(sx, 0.0, 2.43), radius=0.034, height=0.078, guard_posts=4,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_cyan", palette=pal,
        )


def build_mkl_recycling_compactor_bin(b: LivingCivicMicroBuilder) -> None:
    """22. Tier-3 AAA dual-chute civic waste/recycling compactor w/ hydraulic side rams, knuckle hinges, latches, louvers & smart keypad."""
    pal = _T3_LIVING_PALETTE

    # 1. Heavy recessed dark gunmetal toe-kick base & protective corner bumpers (1.44 x 0.76 x 1.25m, Z=0.0!)
    b.chamfer_box((0.0, 0.0, 0.055), (1.28, 0.66, 0.11), cut=0.05, mat="mk_gunmetal", bucket="heavy")
    b.box((0.0, -0.335, 0.075), (1.12, 0.012, 0.018), "mkl_emissive_green", bucket="raw")

    # 2. Chamfered brushed-titanium & pearl-white dual-bay compactor body (Z=0.11..0.98)
    b.chamfer_box((0.0, 0.0, 0.54), (1.32, 0.70, 0.86), cut=0.055, mat="mk_armor_hull", bucket="plate")
    t3.add_rivet_seam_strip(
        b, (0.0, -0.355, 0.16), (0.0, -0.355, 0.92), width=0.044, thick=0.010, pitch=0.11,
        up=(0.0, -1.0, 0.0), strip_mat="gunmetal", palette=pal,
    )
    # Recessed twin front service doors w/ Tier-3 flush compression latches, sorting louvers & barrel hinges!
    for sgn, col_mat, led_mat in ((-1.0, "mk_accent_blue", "mk_emissive_cyan"), (1.0, "mkl_med_teal", "mkl_emissive_green")):
        dx = sgn * 0.31
        b.chamfer_box((dx, -0.345, 0.52), (0.56, 0.045, 0.74), cut=0.018, mat="mkl_pearl_ceramic", bucket="plate")
        b.box((dx, -0.370, 0.78), (0.46, 0.016, 0.085), col_mat, bucket="mech")
        b.box((dx + sgn * 0.18, -0.372, 0.50), (0.022, 0.012, 0.24), led_mat, bucket="raw")
        t3.add_compression_latch_handle(
            b, center=(dx - sgn * 0.16, -0.365, 0.52), width=0.11, height=0.17, depth=0.032,
            paddle_mat="accent_blue" if sgn < 0 else "accent", palette=pal,
        )
        t3.add_angled_louver_vent_grille(
            b, center=(dx, -0.365, 0.26), width=0.42, height=0.18, depth=0.030,
            blade_count=5, angle_deg=24.0, palette=pal,
        )
        for hz in (0.32, 0.72):
            t3.add_hinge_knuckle_pin(
                b, center=(sgn * 0.60, -0.360, hz), length=0.14, leaf_w=0.045, leaf_t=0.010, knuckle_r=0.013,
                knuckles=4, palette=pal,
            )

    # Protective corner elastomer bumper bars + bolted reinforcement plates on flanks
    for sx in (-0.65, 0.65):
        for sy in (-0.34, 0.34):
            b.chamfer_box((sx, sy, 0.26), (0.055, 0.055, 0.24), cut=0.014, mat="mk_upholstery", bucket="mech")

    # 3. Sculpted sloped chamfered titanium hood lid (Z=0.96..1.25) w/ color-coded chutes, push-flaps & smart-sort sensor pad!
    hood_pts = [(-0.35, 0.96), (0.35, 0.96), (0.35, 1.24), (-0.14, 1.24), (-0.35, 1.06)]
    b.extrude_poly(hood_pts, 1.34, axis="X", center=(0.0, 0.0, 0.0), mat="mk_armor_hull", bucket="plate")
    for sgn, col_mat, led_mat in ((-1.0, "mk_accent_blue", "mk_emissive_cyan"), (1.0, "mkl_med_teal", "mkl_emissive_green")):
        dx = sgn * 0.31
        b.chamfer_box((dx, -0.25, 1.135), (0.48, 0.18, 0.16), cut=0.020, mat=col_mat, bucket="mech", rot=(math.radians(-38.0), 0.0, 0.0))
        b.box((dx, -0.275, 1.125), (0.38, 0.06, 0.10), "mk_steel_dark", bucket="fine", rot=(math.radians(-38.0), 0.0, 0.0))
        b.chamfer_box((dx, -0.295, 1.135), (0.35, 0.016, 0.088), cut=0.005, mat="mk_chrome", bucket="fine", rot=(math.radians(-32.0), 0.0, 0.0))
        b.box((dx, -0.14, 1.242), (0.42, 0.024, 0.014), led_mat, bucket="raw")
    t3.add_keypad_access_terminal(
        b, center=(0.0, -0.245, 1.14), width=0.11, height=0.16, depth=0.028,
        rot=(math.radians(-38.0), 0.0, 0.0), housing_mat="gunmetal", scan_mat="emi_green", palette=pal,
    )

    # 4. Side Tier-3 hydraulic compaction rams, bolted guard plates, heavy lid hinges & rear condenser louver + power box!
    for sx in (-0.675, 0.675):
        sgn = 1.0 if sx > 0 else -1.0
        t3.add_telescoping_hydraulic_piston(
            b, p0=(sx + sgn * 0.015, 0.0, 0.22), p1=(sx + sgn * 0.015, 0.0, 0.90),
            barrel_r=0.024, extend_frac=0.40, stages=1, barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome", palette=pal,
        )
        t3.add_hinge_knuckle_pin(
            b, center=(sx, 0.26, 0.96), length=0.14, leaf_w=0.045, leaf_t=0.010, knuckle_r=0.015,
            knuckles=4, rot=(0.0, math.pi * 0.5, 0.0), palette=pal,
        )
        t3.add_recessed_hex_bolt_plate(
            b, center=(sx, -0.18, 0.54), width=0.22, height=0.24, thick=0.014, cols=2, rows=2,
            rot=(0.0, sgn * math.pi * 0.5, 0.0), plate_mat="gunmetal", bolt_mat="chrome", palette=pal,
        )
    t3.add_angled_louver_vent_grille(
        b, center=(-0.16, 0.352, 0.54), width=0.72, height=0.46, depth=0.038,
        blade_count=8, angle_deg=24.0, rot=(0.0, 0.0, math.pi), palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, center=(0.40, 0.345, 0.54), width=0.24, height=0.20, depth=0.055, glands_bottom=2, glands_side=0,
        rot=(0.0, 0.0, math.pi), palette=pal,
    )


# ===========================================================================
# GROUP D — STREET-LIFE & EXTERIOR INFRASTRUCTURE (Parts 23 - 30)
# ===========================================================================

def build_mkl_hologram_ad_pylon_6m(b: LivingCivicMicroBuilder) -> None:
    """23. Towering 6m chamfered street-side holographic commercial/transit pylon w/ double-sided signage & protective bumper."""
    # 1. Heavy bolted concrete & gunmetal street foundation plinth + yellow protective tubular crash bumpers (Z=0..0.92)
    b.chamfer_box((0.0, 0.0, 0.14), (1.76, 1.02, 0.28), cut=0.14, mat="mk_concrete", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.42), (1.46, 0.80, 0.34), cut=0.10, mat="mk_gunmetal", bucket="heavy")
    b.bolt_row((-0.66, -0.44, 0.29), (0.66, -0.44, 0.29), 5, radius=0.018, mat="mk_chrome")
    b.bolt_row((-0.66, 0.44, 0.29), (0.66, 0.44, 0.29), 5, radius=0.018, mat="mk_chrome")
    # Tubular hazard-yellow street crash bumper rails wrapping left & right base corners!
    for sx in (-1.0, 1.0):
        bx = sx * 0.86
        for sy in (-0.42, 0.42):
            b.tube((bx, sy, 0.10), (bx, sy, 0.62), 0.036, "mk_hazard_yellow", segs=12, bucket="smooth")
        b.tube((bx, -0.42, 0.62), (bx, 0.42, 0.62), 0.036, "mk_hazard_yellow", segs=12, bucket="smooth")
        b.tube((bx, -0.42, 0.34), (bx, 0.42, 0.34), 0.026, "mk_gunmetal", segs=10, bucket="smooth")
    # Lower front recessed service panel + louvers
    b.louver_slats((0.0, -0.405, 0.44), width=0.88, height=0.22, depth=0.032, count=5, angle_deg=24.0, mat="mk_steel_dark")

    # 2. Towering twin-fin chamfered brushed-titanium & charcoal spine rising to 6.0m!
    for sx in (-0.72, 0.72):
        b.chamfer_box((sx, 0.0, 3.12), (0.22, 0.56, 5.16), cut=0.045, mat="mk_armor_hull", bucket="plate")
        b.box((sx + math.copysign(0.115, sx), 0.0, 3.12), (0.024, 0.065, 4.72), "mk_emissive_cyan", bucket="raw")
        # 5 horizontal tie-ribs & structural bolts along outer flank
        for rz in (1.20, 2.20, 3.20, 4.20, 5.20):
            b.chamfer_box((sx, 0.0, rz), (0.28, 0.64, 0.12), cut=0.022, mat="mk_gunmetal", bucket="mech")
    # Central dark structural display core + diagonal cross-bracing visible in upper/lower cutouts
    b.chamfer_box((0.0, 0.0, 3.16), (1.28, 0.36, 4.38), cut=0.035, mat="mk_gunmetal", bucket="plate")
    b.beam((-0.62, 0.0, 0.62), (0.62, 0.0, 1.02), 0.065, 0.065, "mk_steel_frame", bucket="mech")
    b.beam((0.62, 0.0, 0.62), (-0.62, 0.0, 1.02), 0.065, 0.065, "mk_steel_frame", bucket="mech")

    # 3. Double-sided towering illuminated commercial & transit displays (`scifi_signage_atlas` + `ui_screens_atlas`)!
    # Front (-Y) and Back (+Y) stacked 3-panel neon ad & wayfinding stack!
    panel_stack = [
        # (z_mid, height, atlas, region_front, region_back)
        (4.56, 0.92, "signage", "sector_07_transit", "hangar_bay_01"),
        (3.16, 1.56, "ui",      "flight_departures", "nav_starchart"),
        (1.66, 0.92, "signage", "hydro_dome_a",      "mag_lock_deck"),
    ]
    for pz, ph, atl, reg_f, reg_b in panel_stack:
        for sy, face, reg in ((-1.0, "-Y", reg_f), (1.0, "+Y", reg_b)):
            b.chamfer_box((0.0, sy * 0.185, pz), (1.18, 0.05, ph + 0.08), cut=0.018, mat="mk_steel_dark", bucket="mech")
            b.atlas_quad((0.0, sy * 0.214, pz), 1.08, ph, atlas=atl, region=reg, facing=face)
            # Horizontal amber neon separator tubes framing each ad tier (100% OPAQUE — ZERO translucent glass!)
            b.tube((-0.64, sy * 0.24, pz + ph * 0.5 + 0.05), (0.64, sy * 0.24, pz + ph * 0.5 + 0.05), 0.016, "mk_emissive_amber", segs=10, bucket="raw")
    # 4 cantilevered Tier-3 holo-projector lens emitter arms framing the main display!
    pal = _T3_LIVING_PALETTE
    for sx in (-0.68, 0.68):
        for sz in (2.36, 3.96):
            b.tube((sx, -0.24, sz), (sx, -0.44, sz), 0.020, "mk_chrome", segs=10, bucket="smooth")
            t3.add_holo_projector_emitter_lens(
                b, center=(sx, -0.45, sz), radius=0.048, height=0.045, rot=(math.pi * 0.5, 0.0, 0.0),
                housing_mat="gunmetal", ring_mat="chrome", emitter_mat="emi_cyan", palette=pal,
            )

    # 4. Sculpted crown cap & 6.0m Tier-3 Fresnel beacon + base louvers & spine rivet seams!
    b.chamfer_box((0.0, 0.0, 5.56), (1.68, 0.62, 0.34), cut=0.06, mat="mkl_pearl_ceramic", bucket="plate")
    b.box((0.0, -0.315, 5.56), (1.42, 0.020, 0.045), "mk_emissive_amber", bucket="raw")
    b.box((0.0, 0.315, 5.56), (1.42, 0.020, 0.045), "mk_emissive_amber", bucket="raw")
    t3.add_fresnel_strobe_beacon(
        b, center=(0.0, 0.0, 5.73), radius=0.075, height=0.26, guard_posts=4, emitter_mat="emi_red", palette=pal,
    )
    t3.add_angled_louver_vent_grille(
        b, center=(0.0, -0.405, 0.44), width=0.88, height=0.24, depth=0.045, blade_count=5, angle_deg=24.0, palette=pal,
    )
    for sx in (-0.72, 0.72):
        t3.add_rivet_seam_strip(
            b, (sx, -0.282, 0.88), (sx, -0.282, 5.28), width=0.040, thick=0.008,
            pitch=0.22, up=(0.0, -1.0, 0.0), strip_mat="frame", palette=pal,
        )


def build_mkl_transformer_substation_4m(b: LivingCivicMicroBuilder) -> None:
    """24. Gritty street-side high-voltage electrical transformer w/ cooling fins, ceramic insulators, stencils & armored cables."""
    # 1. Beveled concrete equipment pad (3.86 x 1.86 x 0.18m) + steel I-beam skid rails & yellow safety bollards!
    b.chamfer_box((0.0, 0.0, 0.09), (3.86, 1.86, 0.18), cut=0.06, mat="mk_concrete", bucket="heavy")
    for sy in (-0.54, 0.54):
        b.ibeam((-1.62, sy, 0.24), (1.62, sy, 0.24), depth=0.12, flange_w=0.12, web_t=0.026, flange_t=0.026, mat="mk_steel_frame", bucket="mech")
    # 4 yellow/black corner protective crash bollards anchored around the concrete pad!
    for sx in (-1.78, 1.78):
        for sy in (-0.78, 0.78):
            b.cylinder((sx, sy, 0.52), 0.062, 0.70, "mk_hazard_yellow", segs=14, bucket="smooth")
            b.cylinder((sx, sy, 0.78), 0.065, 0.12, "mk_steel_dark", segs=14, bucket="fine")
            b.cylinder((sx, sy, 0.88), 0.062, 0.035, "mk_gunmetal", segs=14, bucket="mech")

    # 2. Heavy chamfered industrial painted-steel transformer tank (left/center X=-0.42, Z=0.30..1.72) + 28 cooling fins!
    tx = -0.38
    b.chamfer_box((tx, 0.0, 1.00), (2.06, 1.08, 1.38), cut=0.05, mat="mk_steel_frame", bucket="plate")
    b.chamfer_box((tx, 0.0, 1.72), (2.16, 1.18, 0.09), cut=0.03, mat="mk_gunmetal", bucket="heavy")
    b.bolt_row((tx - 0.98, -0.56, 1.77), (tx + 0.98, -0.56, 1.77), 10, radius=0.015, mat="mk_chrome")
    b.bolt_row((tx - 0.98, 0.56, 1.77), (tx + 0.98, 0.56, 1.77), 10, radius=0.015, mat="mk_chrome")

    # 28 deep vertical oil-radiator cooling fins along front & back of transformer tank (14 front, 14 back)!
    for sy in (-1.0, 1.0):
        # Upper & lower manifold header pipes feeding the cooling fin banks
        b.tube((tx - 0.92, sy * 0.66, 1.48), (tx + 0.92, sy * 0.66, 1.48), 0.036, "mk_gunmetal", segs=12, bucket="smooth")
        b.tube((tx - 0.92, sy * 0.66, 0.52), (tx + 0.92, sy * 0.66, 0.52), 0.036, "mk_gunmetal", segs=12, bucket="smooth")
        for fi in range(14):
            fx = tx - 0.88 + fi * 0.135
            b.chamfer_box((fx, sy * 0.68, 1.00), (0.024, 0.28, 1.06), cut=0.005, mat="mk_armor_hull", bucket="mech")

    # Overhead cylindrical oil conservator expansion drum w/ sight-glass & Buchholz relay pipe!
    b.cylinder((tx - 0.54, 0.34, 2.08), 0.22, 1.12, "mk_armor_hull", segs=22, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for sx in (-0.36, 0.36):
        b.ring((tx - 0.54 + sx, 0.34, 2.08), 0.238, 0.218, 0.042, "mk_gunmetal", segs=20, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.beam((tx - 0.54 + sx, 0.34, 1.74), (tx - 0.54 + sx, 0.34, 1.90), 0.055, 0.055, "mk_gunmetal", bucket="mech")
    b.pressure_gauge((tx - 0.54, 0.11, 2.08), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.052, glow_mat="mk_emissive_amber")
    b.handwheel_valve((tx - 1.44, 0.0, 0.68), rot=(0.0, -math.pi * 0.5, 0.0), radius=0.10, mat="mk_accent_red")

    # 3. 6 Stepped ribbed porcelain high-voltage ceramic insulators (`mkl_ceramic_insulator`) on top turret + copper busbars!
    ins_prof = [
        (0.085, 0.0), (0.085, 0.08), (0.052, 0.11), (0.092, 0.15), (0.052, 0.19),
        (0.088, 0.23), (0.048, 0.27), (0.082, 0.31), (0.046, 0.35), (0.076, 0.39),
        (0.042, 0.43), (0.068, 0.47), (0.036, 0.52), (0.024, 0.58),
    ]
    hv_tips = []
    for row_i, iy in enumerate((-0.24, 0.18)):
        for ci in range(3):
            ix = tx - 0.44 + ci * 0.50 if row_i == 0 else tx + 0.14 + ci * 0.36
            b.cylinder((ix, iy, 1.80), 0.095, 0.10, "mk_gunmetal", segs=14, bucket="mech")
            b.lathe(ins_prof, center=(ix, iy, 1.84), segs=18, mat="mkl_ceramic_insulator", bucket="smooth", closed=False)
            b.cylinder((ix, iy, 2.45), 0.022, 0.08, "mkl_brushed_gold", segs=12, bucket="fine")
            if row_i == 0:
                hv_tips.append((ix, iy, 2.46))

    # 4. Right-hand armored high-voltage switchgear enclosure (`danger_high_voltage` stencil!) + braided Bezier cables!
    sx_cab = 1.18
    b.chamfer_box((sx_cab, 0.0, 1.06), (0.94, 1.12, 1.56), cut=0.04, mat="mk_armor_hull", bucket="plate")
    b.chamfer_box((sx_cab, -0.565, 1.06), (0.80, 0.045, 1.38), cut=0.018, mat="mk_steel_frame", bucket="mech")
    # Crisp `DANGER HIGH VOLTAGE` warning stencil plate + recessed breaker handle & status meter (`power_grid`)!
    b.atlas_quad((sx_cab, -0.592, 1.44), 0.72, 0.28, atlas="signage", region="danger_high_voltage", facing="-Y")
    b.chamfer_box((sx_cab - 0.16, -0.59, 0.96), (0.34, 0.035, 0.28), cut=0.010, mat="mk_gunmetal", bucket="fine")
    b.atlas_quad((sx_cab - 0.16, -0.611, 0.96), 0.28, 0.22, atlas="ui", region="power_grid", facing="-Y")
    b.box((sx_cab + 0.22, -0.60, 0.96), (0.048, 0.06, 0.22), "mk_accent_red", bucket="mech")
    b.cylinder((sx_cab + 0.26, -0.52, 1.88), 0.046, 0.09, "mk_emissive_amber", segs=14, bucket="raw")
    # 3 thick braided armored HV conduit cables arcing from porcelain insulators into the switchgear roof bushings!
    for ci, tip in enumerate(hv_tips):
        tx0, ty0, tz0 = tip
        dst = (sx_cab - 0.22 + ci * 0.22, -0.18 + ci * 0.16, 1.84)
        b.bezier_hose(
            (tx0, ty0, tz0), (tx0 + 0.26, ty0, tz0 + 0.16),
            (dst[0] - 0.15, dst[1], dst[2] + 0.42), dst,
            radius=0.026, segs=18, ring_segs=10, mat="mk_upholstery", clamp_mat="mkl_brushed_gold", n_clamps=2,
        )
        b.cylinder((dst[0], dst[1], 1.86), 0.048, 0.08, "mkl_ceramic_insulator", segs=14, bucket="mech")
    # Ground-exit armored trunk cables looping off right side of cabinet into concrete pad conduit!
    for ci in range(3):
        cy_c = -0.26 + ci * 0.26
        b.bezier_hose(
            (sx_cab + 0.46, cy_c, 0.64), (sx_cab + 0.64, cy_c, 0.56),
            (sx_cab + 0.62, cy_c, 0.26), (sx_cab + 0.46, cy_c, 0.18),
            radius=0.032, segs=14, ring_segs=10, mat="mk_upholstery", clamp_mat="mk_gunmetal", n_clamps=1,
        )
    # Wave 6G Tier-3 oil drain rotary valve, HV breaker panel, MFD meter, Fresnel strobe, heatsinks & junction box
    pal = _T3_LIVING_PALETTE
    t3.add_rotary_handwheel_valve(
        b, center=(tx - 1.44, 0.0, 0.68), radius=0.10, spokes=5, stem_h=0.10,
        rot=(0.0, -math.pi * 0.5, 0.0), wheel_mat="accent_red", palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, center=(sx_cab, -0.585, 0.56), width=0.44, height=0.26, depth=0.042, cols=5, rows=2,
        panel_mat="ceramic", guard_mat="accent_red", led_mat="emi_amber", palette=pal,
    )
    t3.add_recessed_mfd_bezel_screen(
        b, center=(sx_cab - 0.16, -0.585, 0.96), width=0.34, height=0.26, depth=0.045,
        tile="power_grid", hood_depth=0.024, bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_amber", palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, center=(sx_cab + 0.26, -0.46, 1.84), radius=0.056, height=0.15, guard_posts=4, emitter_mat="emi_amber", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, center=(tx, -0.68, 1.00), width=0.92, depth=0.16, height=0.68, fin_count=12,
        fin_mat="gunmetal", pipe_mat="brass", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, center=(sx_cab, 0.56, 0.88), width=0.28, height=0.22, depth=0.075, glands_bottom=3, glands_side=0,
        rot=(0.0, 0.0, math.pi), palette=pal,
    )


def build_mkl_rooftop_hvac_chiller_4m(b: LivingCivicMicroBuilder) -> None:
    """25. Heavy 4m rooftop industrial/civic air-handling & chiller unit w/ twin recessed spinning fan shrouds, louvers & pipes."""
    # 1. Raised vibration-isolating structural I-beam skid rails & rubber isolation mounts (Z=0..0.24)
    for sy in (-0.86, 0.86):
        b.ibeam((-1.96, sy, 0.14), (1.96, sy, 0.14), depth=0.14, flange_w=0.14, web_t=0.028, flange_t=0.028, mat="mk_steel_frame", bucket="mech")
        for sx in (-1.68, -0.56, 0.56, 1.68):
            b.chamfer_box((sx, sy, 0.035), (0.22, 0.20, 0.07), cut=0.015, mat="mk_upholstery", bucket="mech")
            b.hex_bolt((sx, sy - math.copysign(0.06, sy), 0.075), radius=0.014, mat="mk_chrome")

    # 2. Heavy chamfered 4m sheet-metal & brushed-titanium HVAC chiller cabinet (Z=0.22..1.76)
    b.chamfer_box((-0.18, 0.0, 0.99), (3.44, 1.88, 1.54), cut=0.055, mat="mk_armor_hull", bucket="plate")
    b.chamfer_box((-0.18, 0.0, 1.76), (3.52, 1.94, 0.10), cut=0.035, mat="mk_gunmetal", bucket="heavy")
    # Vertical structural corner & bay divider ribs along front & back
    for rx in (-1.86, -0.74, 0.38, 1.50):
        b.chamfer_box((rx, -0.94, 0.99), (0.12, 0.08, 1.50), cut=0.018, mat="mk_gunmetal", bucket="mech")
        b.chamfer_box((rx, 0.94, 0.99), (0.12, 0.08, 1.50), cut=0.018, mat="mk_gunmetal", bucket="mech")

    # Long front & back condenser radiator louver banks (3 bays x 2 sides = 6 dense louver banks!)
    for sy in (-1.0, 1.0):
        for bx in (-1.30, -0.18, 0.94):
            b.chamfer_box((bx, sy * 0.94, 1.02), (0.96, 0.06, 1.12), cut=0.018, mat="mk_steel_dark", bucket="mech")
            b.louver_slats((bx, sy * 0.96, 1.02), width=0.88, height=1.02, depth=0.055, count=11, angle_deg=sy * -28.0, mat="mk_gunmetal")
            # Vertical stainless screen mullions
            b.box((bx, sy * 0.985, 1.02), (0.024, 0.020, 1.04), "mk_armor_hull", bucket="fine")

    # 3. Twin large top circular recessed axial fan shrouds (X=-0.96 & X=+0.58, Z=1.78..2.12) w/ 7-blade impellers & wire grilles!
    for fx in (-0.96, 0.58):
        # Heavy flanged circular shroud barrel + recessed dark plenum + central motor hub
        b.ring((fx, 0.0, 1.94), 0.72, 0.62, 0.32, "mk_gunmetal", segs=32, bucket="plate")
        b.ring((fx, 0.0, 2.09), 0.75, 0.60, 0.055, "mk_armor_hull", segs=32, bucket="mech")
        b.bolt_circle((fx, 0.0, 2.12), 0.68, 12, bolt_r=0.012, mat="mk_chrome")
        b.cylinder((fx, 0.0, 1.84), 0.61, 0.04, "mk_steel_dark", segs=24, bucket="fine")
        b.cylinder((fx, 0.0, 1.94), 0.14, 0.18, "mk_accent_blue", segs=18, bucket="mech")
        # 7 pitched airfoil axial fan blades inside each shroud!
        for bi in range(7):
            a = bi * (2.0 * math.pi / 7.0)
            ca, sa = math.cos(a), math.sin(a)
            b.push_xform(Matrix.Translation(Vector((fx + ca * 0.36, sa * 0.36, 1.94))) @ Matrix.Rotation(a, 4, "Z"))
            b.chamfer_box((0.0, 0.0, 0.0), (0.44, 0.14, 0.022), cut=0.008, mat="mk_armor_hull", bucket="mech", rot=(math.radians(28.0), 0.0, 0.0))
            b.pop_xform()
        # Concentric protective stainless safety wire fan grille & radial spider spokes on top!
        for gr in (0.24, 0.40, 0.56):
            b.ring((fx, 0.0, 2.10), gr + 0.008, gr - 0.008, 0.012, "mk_chrome", segs=28, bucket="fine")
        for si in range(6):
            a = si * math.pi / 3.0
            b.tube((fx, 0.0, 2.10), (fx + math.cos(a) * 0.64, math.sin(a) * 0.64, 2.10), 0.009, "mk_chrome", segs=8, bucket="smooth")

    # 4. Right-end flanged chilled-water pipe manifold, handwheel valves, gauges & weatherproof control box!
    for py, pmat in ((-0.42, "mk_accent_blue"), (0.42, "mkl_med_teal")):
        b.tube((1.52, py, 1.24), (1.92, py, 1.24), 0.082, pmat, segs=18, bucket="smooth")
        b.tube((1.92, py, 1.24), (1.92, py, 0.24), 0.082, pmat, segs=18, bucket="smooth")
        b.sphere((1.92, py, 1.24), 0.095, "mk_gunmetal", u_segs=14, v_segs=10, bucket="smooth")
        b.flange_joint((1.68, py, 1.24), (0.0, math.pi * 0.5, 0.0), 0.082, mat="mk_gunmetal", bolt_count=6)
        b.flange_joint((1.92, py, 0.34), (0.0, 0.0, 0.0), 0.082, mat="mk_gunmetal", bolt_count=6)
        b.handwheel_valve((1.92, py - math.copysign(0.14, py), 0.88), rot=(math.copysign(math.pi * 0.5, py), 0.0, 0.0), radius=0.11, mat="mk_accent_red")
        b.pressure_gauge((1.80, py, 1.38), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.044, glow_mat="mk_emissive_cyan")
    # Weatherproof diagnostic control box on right end (`power_grid`) + Wave 6G Tier-3 louvers, valves, MFD & breakers
    pal = _T3_LIVING_PALETTE
    b.chamfer_box((1.62, 0.0, 1.02), (0.24, 0.52, 0.68), cut=0.020, mat="mk_gunmetal", bucket="mech")
    t3.add_recessed_mfd_bezel_screen(
        b, center=(1.74, 0.0, 1.12), width=0.34, height=0.26, depth=0.048,
        tile="power_grid", hood_depth=0.024, rot=(0.0, 0.0, math.pi * 0.5),
        bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_green", palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, center=(1.74, 0.0, 0.80), width=0.34, height=0.20, depth=0.038, cols=4, rows=2,
        rot=(0.0, 0.0, math.pi * 0.5), panel_mat="ceramic", guard_mat="accent_red", led_mat="emi_green", palette=pal,
    )
    for bx in (-1.30, -0.18, 0.94):
        t3.add_angled_louver_vent_grille(
            b, center=(bx, -0.955, 1.02), width=0.88, height=0.96, depth=0.055, blade_count=9, angle_deg=28.0, palette=pal,
        )
    for py in (-0.42, 0.42):
        t3.add_rotary_handwheel_valve(
            b, center=(1.92, py - math.copysign(0.14, py), 0.88), radius=0.105, spokes=5, stem_h=0.10,
            rot=(math.copysign(math.pi * 0.5, py), 0.0, 0.0), wheel_mat="accent_red", palette=pal,
        )
    t3.add_rivet_seam_strip(
        b, (-1.82, -0.945, 1.72), (1.46, -0.945, 1.72), width=0.044, thick=0.008,
        pitch=0.20, up=(0.0, -1.0, 0.0), strip_mat="frame", palette=pal,
    )


def build_mkl_folding_blast_shutter_4m(b: LivingCivicMicroBuilder) -> None:
    """26. Heavy horizontal-slatted armored roll-up security shutter door (4m wide, partially raised!) w/ tracks & beacon."""
    # 1. Left & right heavy structural C-channel vertical guide tracks + hydraulic locking cylinders (Z=0..3.18)
    for sx in (-1.0, 1.0):
        px = sx * 1.96
        b.chamfer_box((px, 0.0, 1.54), (0.24, 0.44, 3.08), cut=0.032, mat="mk_gunmetal", bucket="heavy")
        b.c_channel((px - sx * 0.09, -0.02, 0.04), (px - sx * 0.09, -0.02, 2.94), depth=0.22, flange_w=0.14, thick=0.032, mat="mk_steel_frame", bucket="mech", roll_deg=0.0 if sx < 0 else 180.0)
        b.bolt_row((px + sx * 0.04, -0.225, 0.24), (px + sx * 0.04, -0.225, 2.84), 8, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.016, mat="mk_chrome")
        # Side hydraulic down-lock actuator cylinders on lower flanks
        b.cylinder((px + sx * 0.14, -0.08, 0.56), 0.052, 0.68, "mk_accent_paint", segs=16, bucket="mech")
        b.cylinder((px + sx * 0.14, -0.08, 1.02), 0.026, 0.36, "mk_chrome", segs=14, bucket="smooth")
        b.chamfer_box((px, 0.0, 0.06), (0.34, 0.54, 0.12), cut=0.024, mat="mk_steel_frame", bucket="heavy")

    # Recessed floor threshold guide sill plate (Z=0..0.04)
    b.chamfer_box((0.0, 0.0, 0.02), (3.76, 0.36, 0.04), cut=0.010, mat="mk_gunmetal", bucket="mech")
    b.box((0.0, -0.14, 0.042), (3.64, 0.055, 0.008), "mk_hazard_yellow", bucket="fine")

    # 2. Overhead heavy cylindrical armored roller drum housing (Z=2.92..3.48) + external electric drive motor & chain hoist!
    b.chamfer_box((0.0, 0.0, 3.20), (4.18, 0.62, 0.54), cut=0.075, mat="mk_armor_hull", bucket="heavy")
    b.cylinder((0.0, 0.0, 3.20), 0.24, 3.74, "mk_gunmetal", segs=24, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    # Ribbed armored hood reinforcing bands & front `hangar_bay_01` lintel signage!
    for rx in (-1.45, -0.72, 0.72, 1.45):
        b.chamfer_box((rx, 0.0, 3.20), (0.10, 0.66, 0.58), cut=0.022, mat="mk_gunmetal", bucket="mech")
    b.chamfer_box((0.0, -0.32, 3.20), (1.28, 0.05, 0.32), cut=0.015, mat="mk_gunmetal", bucket="mech")
    b.atlas_quad((0.0, -0.350, 3.20), 1.18, 0.25, atlas="signage", region="hangar_bay_01", facing="-Y")
    # External drive motor housing & gearbox mounted on right end of roller hood (+X=+2.22)!
    b.cylinder((2.24, 0.0, 3.20), 0.16, 0.34, "mk_accent_blue", segs=18, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    for fi in range(6):
        b.ring((2.16 + fi * 0.038, 0.0, 3.20), 0.185, 0.158, 0.016, "mk_gunmetal", segs=18, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    # Twin flashing amber warning beacons flanking the roller hood!
    for sx in (-1.86, 1.86):
        b.cylinder((sx, -0.26, 3.49), 0.072, 0.06, "mk_gunmetal", segs=16, bucket="mech")
        b.cylinder((sx, -0.26, 3.57), 0.056, 0.11, "mk_emissive_amber", segs=16, bucket="raw")
        b.ring((sx, -0.26, 3.57), 0.072, 0.060, 0.09, "mk_steel_dark", segs=8, bucket="fine")

    # 3. 11 Interlocking horizontal armored shutter slats PARTIALLY RAISED (Z=1.34..2.94 -> 1.34m clear crawl/pass-under gap!)
    for si in range(11):
        sz = 1.44 + si * 0.142
        # Main angled interlocking armor slat + recessed horizontal hinge knuckle bead!
        b.chamfer_box((0.0, -0.02, sz), (3.76, 0.11, 0.125), cut=0.016, mat="mk_armor_hull" if si % 2 == 0 else "mk_steel_frame", bucket="mech")
        b.cylinder((0.0, -0.078, sz - 0.062), 0.016, 3.74, "mk_gunmetal", segs=10, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        # Vertical reinforcement ribs pressed into every slat
        for vx in (-1.35, -0.68, 0.0, 0.68, 1.35):
            b.box((vx, -0.082, sz), (0.048, 0.022, 0.10), "mk_gunmetal", bucket="fine")
    # Heavy reinforced bottom slam-bar beam (Z=1.24..1.38) w/ `hazard_trim` warning band & locking shoot-bolts!
    b.chamfer_box((0.0, -0.02, 1.30), (3.80, 0.16, 0.14), cut=0.020, mat="mk_gunmetal", bucket="heavy")
    b.atlas_quad((0.0, -0.104, 1.30), 3.60, 0.10, atlas="signage", region="hazard_trim", facing="-Y")
    b.box((0.0, -0.02, 1.215), (3.76, 0.09, 0.036), "mk_upholstery", bucket="fine")
    for sx in (-1.52, 1.52):
        b.cylinder((sx, -0.11, 1.30), 0.028, 0.04, "mk_chrome", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))

    # 4. Wall-mounted Tier-3 keypad security control box on right pier, down-lock pistons, Fresnel beacons & motor heatsink!
    pal = _T3_LIVING_PALETTE
    t3.add_recessed_mfd_bezel_screen(
        b, center=(1.96, -0.255, 1.48), width=0.24, height=0.22, depth=0.055,
        tile="airlock_status", hood_depth=0.025, bezel_mat="gunmetal", key_mat="ceramic", led_mat="emi_amber", palette=pal,
    )
    t3.add_keypad_access_terminal(
        b, center=(1.96, -0.255, 1.16), width=0.18, height=0.26, depth=0.045, palette=pal,
    )
    t3.add_braided_hose_loom(
        b, p0=(2.08, -0.18, 1.56), p1=(2.22, -0.16, 2.24), p2=(2.24, -0.14, 2.74), p3=(2.18, -0.08, 3.04),
        radius=0.015, strands=2, segs=16, ring_segs=8, n_clamps=2, palette=pal,
    )
    for sx in (-1.0, 1.0):
        t3.add_telescoping_hydraulic_piston(
            b, p0=(sx * 2.10, -0.08, 0.22), p1=(sx * 2.10, -0.08, 1.20), barrel_r=0.048, extend_frac=0.40,
            stages=2, barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome", palette=pal,
        )
        t3.add_fresnel_strobe_beacon(
            b, center=(sx * 1.86, -0.24, 3.44), radius=0.068, height=0.18, guard_posts=4, emitter_mat="emi_amber", palette=pal,
        )
    t3.add_cooling_fin_heatsink_block(
        b, center=(2.24, -0.16, 3.20), width=0.28, depth=0.085, height=0.22, fin_count=10,
        fin_mat="gunmetal", pipe_mat="brass", palette=pal,
    )


def build_mkl_fire_suppression_cabinet(b: LivingCivicMicroBuilder) -> None:
    """27. Tier-3 AAA emergency fire/foam suppression cabinet w/ open armored inspection grille (ZERO glass!), knuckle hinges, latch & Fresnel strobe."""
    pal = _T3_LIVING_PALETTE

    # 1. Heavy chamfered crimson-red & gunmetal wall-mount cabinet shell (1.14 x 0.46 x 1.58m, Z=0.0!)
    b.chamfer_box((0.0, 0.16, 0.72), (1.04, 0.08, 1.40), cut=0.02, mat="mkl_pearl_ceramic", bucket="plate")
    b.chamfer_box((0.0, 0.0, 1.36), (1.06, 0.40, 0.12), cut=0.025, mat="mk_accent_red", bucket="plate")
    b.chamfer_box((0.0, 0.0, 0.06), (1.06, 0.40, 0.12), cut=0.025, mat="mk_accent_red", bucket="plate")
    for sx in (-0.48, 0.48):
        b.chamfer_box((sx, 0.0, 0.72), (0.10, 0.40, 1.32), cut=0.022, mat="mk_accent_red", bucket="plate")
    # 4 Tier-3 bolted wall-mounting anchor plates on outer flanks
    for sx in (-0.54, 0.54):
        for sz in (0.28, 1.16):
            t3.add_recessed_hex_bolt_plate(
                b, center=(sx, 0.18, sz), width=0.075, height=0.14, thick=0.018, cols=1, rows=2,
                rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome", palette=pal,
            )

    # 2. Richly detailed illuminated interior visible cleanly through the open armored bar grille!
    b.box((0.0, -0.02, 1.285), (0.84, 0.05, 0.020), "mk_emissive_warm", bucket="raw")
    for sx in (-0.42, 0.42):
        b.box((sx, -0.10, 0.71), (0.016, 0.024, 1.02), "mk_emissive_warm", bucket="raw")
    b.box((0.04, 0.04, 0.71), (0.028, 0.28, 1.16), "mk_gunmetal", bucket="mech")

    # LEFT BAY (X=-0.22): Coiled high-pressure red fire hose reel + brass jet nozzle + Tier-3 rotary handwheel valve!
    rx, ry, rz = -0.22, 0.02, 0.78
    b.ring((rx, ry + 0.08, rz), 0.21, 0.06, 0.018, "mk_gunmetal", segs=24, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((rx, ry - 0.08, rz), 0.21, 0.06, 0.018, "mk_gunmetal", segs=24, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((rx, ry, rz), 0.07, 0.18, "mk_chrome", segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.helical_coil((rx, ry, rz), 0.145, 0.13, 5.5, 0.016, steps_per_turn=20, ring_segs=8, mat="mk_accent_red", rot=(math.pi * 0.5, 0.0, 0.0))
    b.helical_coil((rx, ry, rz), 0.180, 0.11, 4.5, 0.016, steps_per_turn=20, ring_segs=8, mat="mk_accent_red", rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_braided_hose_loom(
        b, p0=(rx + 0.14, ry - 0.05, rz - 0.10), p1=(rx + 0.13, ry - 0.06, 0.42),
        p2=(rx - 0.06, ry - 0.06, 0.34), p3=(rx - 0.12, ry - 0.06, 0.44),
        radius=0.015, strands=1, segs=14, ring_segs=8, n_clamps=1,
        hose_mat="accent_red", clamp_mat="brass", accent_mat="brass", palette=pal,
    )
    b.cylinder((rx - 0.12, ry - 0.06, 0.49), 0.024, 0.14, "mkl_brushed_gold", segs=16, bucket="mech", r_top=0.014)
    t3.add_rotary_handwheel_valve(
        b, center=(rx + 0.14, ry + 0.05, 0.32), radius=0.068, spokes=5, stem_h=0.075,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="hazard", body_mat="gunmetal", stem_mat="chrome", nut_mat="brass", palette=pal,
    )

    # RIGHT BAY (X=+0.26): Twin vertical pressurized foam/halon fire-suppression cylinders w/ brass valves, gauges & braided manifold!
    for cx in (0.17, 0.35):
        b.lathe(
            [(0.02, 0.13), (0.062, 0.15), (0.072, 0.22), (0.072, 0.88), (0.058, 0.96), (0.024, 1.01), (0.024, 1.08)],
            center=(cx, 0.02, 0.0), segs=20, mat="mk_accent_red", bucket="smooth", closed=False,
        )
        b.ring((cx, 0.02, 0.44), 0.076, 0.071, 0.036, "mk_hazard_yellow", segs=20, bucket="fine")
        b.ring((cx, 0.02, 0.72), 0.078, 0.070, 0.024, "mk_gunmetal", segs=18, bucket="fine")
        b.cylinder((cx, 0.02, 1.11), 0.022, 0.06, "mkl_brushed_gold", segs=14, bucket="fine")
        b.pressure_gauge((cx, -0.03, 1.11), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.024, glow_mat="mkl_emissive_green")
        b.tube((cx, 0.02, 1.14), (cx - 0.05, -0.04, 1.17), 0.008, "mk_chrome", segs=10, bucket="smooth")
    t3.add_braided_hose_loom(
        b, p0=(0.17, -0.02, 1.12), p1=(0.22, -0.09, 1.20), p2=(0.30, -0.09, 1.20), p3=(0.35, -0.02, 1.12),
        radius=0.011, strands=1, segs=12, ring_segs=8, n_clamps=1, hose_mat="dark", clamp_mat="chrome", accent_mat="brass", palette=pal,
    )

    # 3. Chamfered armored front inspection door frame w/ OPEN chrome security bar grille (ZERO translucent glass!), knuckle hinges & compression latch!
    b.chamfer_box((0.0, -0.195, 1.28), (0.98, 0.045, 0.16), cut=0.012, mat="mk_accent_red", bucket="mech")
    b.chamfer_box((0.0, -0.195, 0.14), (0.98, 0.045, 0.16), cut=0.012, mat="mk_accent_red", bucket="mech")
    for sx in (-0.43, 0.43):
        b.chamfer_box((sx, -0.195, 0.71), (0.12, 0.045, 1.06), cut=0.012, mat="mk_accent_red", bucket="mech")
    # Recessed dark elastomer door-frame gasket + slim open chrome vertical protective inspection bars (100% OPAQUE Nanite!)
    b.box((0.0, -0.190, 1.20), (0.76, 0.020, 0.018), "mk_steel_dark", bucket="fine")
    b.box((0.0, -0.190, 0.22), (0.76, 0.020, 0.018), "mk_steel_dark", bucket="fine")
    b.chamfer_box((0.04, -0.198, 0.71), (0.026, 0.026, 1.00), cut=0.005, mat="mk_gunmetal", bucket="fine")
    for bx in (-0.28, -0.12, 0.20):
        b.cylinder((bx, -0.198, 0.71), 0.006, 0.98, "mk_chrome", segs=10, bucket="smooth")
    b.atlas_quad((0.0, -0.222, 1.28), 0.76, 0.11, atlas="signage", region="restricted_access", facing="-Y")
    b.atlas_quad((0.0, -0.222, 0.14), 0.76, 0.08, atlas="signage", region="hazard_trim", facing="-Y")
    # 3 heavy Tier-3 knuckle barrel hinges on left + flush emergency compression latch on right!
    for hz in (0.32, 0.72, 1.12):
        t3.add_hinge_knuckle_pin(
            b, center=(-0.505, -0.205, hz), length=0.14, leaf_w=0.046, leaf_t=0.011, knuckle_r=0.014,
            knuckles=5, palette=pal,
        )
    t3.add_compression_latch_handle(
        b, center=(0.435, -0.222, 0.72), width=0.10, height=0.18, depth=0.032,
        paddle_mat="hazard", palette=pal,
    )

    # 4. Top Tier-3 opaque caged flashing crimson Fresnel emergency strobe beacon (Z=1.42..1.58, ZERO glass!)
    t3.add_fresnel_strobe_beacon(
        b, center=(0.0, 0.0, 1.42), radius=0.068, height=0.16, guard_posts=4,
        base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_red", palette=pal,
    )


def build_mkl_parking_stanchion_bollard(b: LivingCivicMicroBuilder) -> None:
    """28. Pair of sleek retractable illuminated docking/traffic bollards joined by armored curb rail & glowing guide strip."""
    # 1. Low chamfered armored steel wheel-stop / curb rail bar spanning between bollards (X=-0.92..+0.92, Z=0..0.18)
    b.chamfer_box((0.0, 0.0, 0.065), (2.24, 0.44, 0.13), cut=0.045, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.145), (1.58, 0.28, 0.085), cut=0.032, mat="mk_armor_hull", bucket="plate")
    # Sloped vehicle wheel-deflector ramps along front & back edges of curb rail
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * 0.22, 0.052), (1.56, 0.12, 0.055), "mk_steel_frame", bucket="mech", rot=(sy * math.radians(24.0), 0.0, 0.0))
    # Continuous flush glowing cyan ground guidance light strip recessed into top of curb rail!
    b.box((0.0, 0.0, 0.192), (1.46, 0.065, 0.014), "mk_emissive_cyan", bucket="raw")
    # Protective slotted steel cross-straps straddling the glowing guide strip + anchor bolts
    for rx in (-0.56, -0.18, 0.18, 0.56):
        b.chamfer_box((rx, 0.0, 0.192), (0.055, 0.22, 0.022), cut=0.006, mat="mk_gunmetal", bucket="fine")
        b.hex_bolt((rx, -0.16, 0.132), radius=0.014, mat="mk_chrome")
        b.hex_bolt((rx, 0.16, 0.132), radius=0.014, mat="mk_chrome")

    # 2. Pair of sleek retractable cylindrical brushed-titanium & charcoal docking bollards (X = -0.92 & +0.92, Z=0..1.06)!
    pal = _T3_LIVING_PALETTE
    for sx in (-0.92, 0.92):
        # Bolted heavy octagonal floor receiver collar + Tier-3 machined anchor flange
        b.chamfer_box((sx, 0.0, 0.135), (0.42, 0.42, 0.08), cut=0.10, mat="mk_steel_frame", bucket="mech")
        t3.add_machined_anchor_flange(
            b, center=(sx, 0.0, 0.135), outer_r=0.195, inner_r=0.125, height=0.068, bolt_count=6, gusset_count=4,
            mat="gunmetal", bolt_mat="chrome", palette=pal,
        )
        # Retractable machined cylindrical bollard piston column w/ chamfered flutes, yellow reflective collar & chrome sleeve!
        b.cylinder((sx, 0.0, 0.56), 0.118, 0.72, "mk_armor_hull", segs=28, bucket="smooth")
        b.cylinder((sx, 0.0, 0.34), 0.124, 0.12, "mk_gunmetal", segs=28, bucket="mech")
        b.cylinder((sx, 0.0, 0.70), 0.122, 0.11, "mk_hazard_yellow", segs=28, bucket="mech")
        b.ring((sx, 0.0, 0.78), 0.126, 0.116, 0.022, "mk_chrome", segs=28, bucket="fine")
        # 100% OPAQUE 360-degree Tier-3 Fresnel illuminated status crown (ZERO translucent glass!)
        t3.add_fresnel_strobe_beacon(
            b, center=(sx, 0.0, 0.78), radius=0.108, height=0.22, guard_posts=4,
            emitter_mat="emi_cyan" if sx < 0 else "emi_amber", palette=pal,
        )
        # Domed beveled titanium cap crown
        b.lathe([(0.120, 0.94), (0.122, 0.99), (0.095, 1.03), (0.04, 1.055), (0.01, 1.06)], center=(sx, 0.0, 0.0), segs=24, mat="mkl_pearl_ceramic", bucket="smooth", closed=False)

    # 3. Tier-3 braided armored sensor conduit coupling & curb rail anchor plates!
    t3.add_braided_hose_loom(
        b, p0=(-0.78, 0.18, 0.16), p1=(-0.32, 0.26, 0.12), p2=(0.32, 0.26, 0.12), p3=(0.78, 0.18, 0.16),
        radius=0.016, strands=2, segs=18, ring_segs=8, n_clamps=3, palette=pal,
    )
    for rx in (-0.38, 0.38):
        t3.add_recessed_hex_bolt_plate(
            b, center=(rx, 0.0, 0.185), width=0.20, height=0.22, thick=0.012, cols=2, rows=2,
            plate_mat="gunmetal", bolt_mat="chrome", palette=pal,
        )


def build_mkl_street_drain_curb_4m(b: LivingCivicMicroBuilder) -> None:
    """29. High-detail 4m beveled street curb module w/ recessed 3D cast-iron storm drain grate (rusty_grate) & tactile strip."""
    # 1. Roadway gutter apron slab (-Y front, Z=0..0.06) + recessed storm catch-basin pit in center!
    b.chamfer_box((0.0, -0.46, 0.03), (4.00, 0.56, 0.06), cut=0.012, mat="mk_concrete", bucket="heavy")
    # Left & right sidewalk deck slabs (Y=-0.16..+0.74, Z=0..0.24) with expansion joints & chamfered granite curb stones!
    for sx in (-1.34, 1.34):
        b.chamfer_box((sx, 0.28, 0.12), (1.30, 0.90, 0.24), cut=0.022, mat="mk_concrete", bucket="heavy")
    # Central sidewalk slab behind the storm drain (leaving recessed curb throat + gutter pit!)
    b.chamfer_box((0.0, 0.36, 0.12), (1.36, 0.74, 0.24), cut=0.022, mat="mk_concrete", bucket="heavy")
    # Beveled individual granite/concrete curb coping stones along front sidewalk edge (-Y = -0.14)
    for ci in range(4):
        cx = -1.50 + ci * 1.00
        if abs(cx) < 0.6:
            # Lintelled concrete curb bridge spanning over the recessed storm intake throat!
            b.chamfer_box((cx, -0.06, 0.215), (0.96, 0.18, 0.055), cut=0.012, mat="mk_concrete", bucket="plate")
        else:
            b.chamfer_box((cx, -0.10, 0.135), (0.96, 0.20, 0.25), cut=0.025, mat="mk_concrete", bucket="plate")

    # 2. Central recessed 3D cast-iron storm drain grate (`mk_grate` = rusty_grate!) over dark recessed catch basin!
    # Recessed dark storm sump floor + cast-iron outer frame curb collar
    b.box((0.0, -0.34, 0.032), (1.28, 0.44, 0.020), "mk_steel_dark", bucket="fine")
    b.chamfer_box((0.0, -0.34, 0.065), (1.36, 0.52, 0.045), cut=0.010, mat="mk_gunmetal", bucket="mech")
    # True 3D open-bar cast-iron storm drain grate (`rusty_grate`) revealing dark sump underneath!
    b.perforated_grate((0.0, -0.34, 0.072), 1.24, 0.42, thick=0.036, cell_x=0.11, cell_y=0.065, bar_t=0.016, mat="mk_grate", frame_mat="mk_gunmetal")
    # Cast-iron storm intake throat bars recessed under the curb lip!
    for ti in range(7):
        tx = -0.48 + ti * 0.16
        b.box((tx, -0.10, 0.125), (0.026, 0.04, 0.13), "mk_grate", bucket="fine")
    # Heavy bolted stainless curb-edge armor guards protecting the corners of the drain cutout!
    for sx in (-0.70, 0.70):
        b.chamfer_box((sx, -0.10, 0.242), (0.14, 0.22, 0.036), cut=0.008, mat="mk_armor_hull", bucket="mech")
        b.hex_bolt((sx, -0.10, 0.264), radius=0.014, mat="mk_chrome")

    # 3. Full-length tactile yellow pedestrian warning strip (`mk_hazard_yellow`) w/ 3D raised tactile domes!
    for si in range(4):
        sx = -1.48 + si * 0.985
        b.chamfer_box((sx, 0.14, 0.246), (0.94, 0.34, 0.018), cut=0.005, mat="mk_hazard_yellow", bucket="fine")
        # Raised 3D truncated tactile warning domes across each tile!
        for r_i in range(3):
            for c_i in range(8):
                dx = sx - 0.38 + c_i * 0.108
                dy = 0.04 + r_i * 0.10
                b.cylinder((dx, dy, 0.260), 0.020, 0.012, "mk_hazard_yellow", segs=8, bucket="smooth", r_top=0.013)

    # 4. Sidewalk inspection manhole cover + flush glowing amber curb guidance reflectors + Wave 6G Tier-3 trench & plates!
    pal = _T3_LIVING_PALETTE
    b.chamfer_box((-1.32, 0.48, 0.244), (0.48, 0.38, 0.018), cut=0.012, mat="mk_grate", bucket="mech")
    for sx in (-1.68, -0.82, 0.82, 1.68):
        b.chamfer_box((sx, -0.205, 0.18), (0.16, 0.032, 0.042), cut=0.008, mat="mk_gunmetal", bucket="fine")
        b.box((sx, -0.224, 0.18), (0.11, 0.010, 0.022), "mk_emissive_amber", bucket="raw")
    t3.add_grated_trench_frame(
        b, center=(0.0, -0.34, 0.072), length=1.28, width=0.44, depth=0.048, bar_pitch=0.064, palette=pal,
    )
    t3.add_recessed_hex_bolt_plate(
        b, center=(-1.32, 0.48, 0.244), width=0.46, height=0.36, thick=0.014, cols=2, rows=2,
        plate_mat="grate", bolt_mat="chrome", palette=pal,
    )
    t3.add_recessed_hex_bolt_plate(
        b, center=(1.32, 0.48, 0.244), width=0.38, height=0.30, thick=0.014, cols=2, rows=2,
        plate_mat="gunmetal", bolt_mat="chrome", palette=pal,
    )
    t3.add_rivet_seam_strip(
        b, (-1.86, -0.195, 0.235), (-0.76, -0.195, 0.235), width=0.034, thick=0.007,
        pitch=0.18, up=(0.0, -1.0, 0.0), strip_mat="frame", palette=pal,
    )
    t3.add_rivet_seam_strip(
        b, (0.76, -0.195, 0.235), (1.86, -0.195, 0.235), width=0.034, thick=0.007,
        pitch=0.18, up=(0.0, -1.0, 0.0), strip_mat="frame", palette=pal,
    )


def build_mkl_crosswalk_beacon_post(b: LivingCivicMicroBuilder) -> None:
    """30. Sleek cantilevered 4.5m pedestrian/docking signal mast w/ hooded amber/cyan signal heads, speaker & solar top cap."""
    # 1. Heavy bolted octagonal titanium base flange & fluted tapered vertical mast (Z=0..4.34)
    b.chamfer_box((0.0, 0.0, 0.055), (0.58, 0.58, 0.11), cut=0.14, mat="mk_gunmetal", bucket="heavy")
    b.bolt_circle((0.0, 0.0, 0.115), 0.22, 8, bolt_r=0.015, mat="mk_chrome")
    b.cylinder((0.0, 0.0, 0.32), 0.145, 0.44, "mk_armor_hull", segs=16, bucket="plate", r_top=0.115)
    b.cylinder((0.0, 0.0, 2.38), 0.098, 3.74, "mk_armor_hull", segs=20, bucket="smooth", r_top=0.072)
    # Recessed vertical cyan accent guide spine + banded structural collar rings along mast
    b.box((0.0, -0.092, 2.24), (0.026, 0.022, 2.86), "mk_emissive_cyan", bucket="raw")
    for rz in (0.64, 1.84, 2.94, 3.84):
        b.ring((0.0, 0.0, rz), 0.112, 0.082, 0.055, "mk_gunmetal", segs=20, bucket="mech")

    # 2. Lower pedestrian crossing call-button box w/ glowing palm pad, acoustic speaker grille & tactile indicator (Z=1.08..1.52)!
    b.chamfer_box((0.0, -0.14, 1.28), (0.24, 0.16, 0.44), cut=0.024, mat="mk_hazard_yellow", bucket="mech")
    b.chamfer_box((0.0, -0.225, 1.24), (0.15, 0.032, 0.15), cut=0.014, mat="mk_gunmetal", bucket="fine")
    b.cylinder((0.0, -0.245, 1.24), 0.044, 0.018, "mk_emissive_cyan", segs=16, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    # Perforated acoustic audio-prompt speaker grille above button
    b.louver_slats((0.0, -0.225, 1.40), width=0.15, height=0.11, depth=0.022, count=5, angle_deg=18.0, mat="mk_steel_dark")

    # Mid-height cantilevered street-name & transit blade sign (`sector_07_transit` at Z=2.76)!
    b.chamfer_box((0.54, 0.0, 2.76), (0.94, 0.06, 0.24), cut=0.015, mat="mk_gunmetal", bucket="mech")
    b.atlas_quad((0.54, -0.034, 2.76), 0.84, 0.18, atlas="signage", region="sector_07_transit", facing="-Y")
    b.atlas_quad((0.54, 0.034, 2.76), 0.84, 0.18, atlas="signage", region="sector_07_transit", facing="+Y")

    # 3. Sweeping cantilevered overhead signal arm (extending along +X to X=+1.22, Z=3.84..4.02) w/ dual hooded LED signal heads!
    b.chamfer_box((0.60, 0.0, 3.88), (1.28, 0.11, 0.11), cut=0.018, mat="mk_armor_hull", bucket="mech")
    b.beam((0.06, 0.0, 3.38), (0.64, 0.0, 3.84), 0.055, 0.055, "mk_gunmetal", bucket="mech")
    b.bezier_hose((0.08, 0.04, 3.70), (0.32, 0.08, 3.74), (0.58, 0.08, 3.80), (0.86, 0.04, 3.84), radius=0.014, segs=14, ring_segs=8, mat="mk_upholstery", clamp_mat="mk_gunmetal", n_clamps=2)

    # Dual vertical multi-aspect hooded LED signal heads (Primary traffic/docking head at X=+1.08 + pedestrian head at X=+0.52)!
    for hx, aspects in (
        (1.08, (("mk_emissive_red", 0.24), ("mk_emissive_amber", 0.0), ("mk_emissive_cyan", -0.24))),
        (0.52, (("mk_emissive_amber", 0.14), ("mkl_emissive_green", -0.14))),
    ):
        hh = 0.78 if len(aspects) == 3 else 0.54
        hz_c = 3.44 if len(aspects) == 3 else 3.56
        b.tube((hx, 0.0, 3.88), (hx, 0.0, hz_c + hh * 0.5), 0.028, "mk_gunmetal", segs=12, bucket="smooth")
        b.chamfer_box((hx, 0.0, hz_c), (0.28, 0.24, hh), cut=0.028, mat="mk_gunmetal", bucket="plate")
        b.box((hx, -0.122, hz_c), (0.22, 0.014, hh - 0.06), "mk_steel_dark", bucket="fine")
        for glow_mat, dz in aspects:
            lz = hz_c + dz
            # Glowing recessed circular Fresnel signal lens
            b.cylinder((hx, -0.128, lz), 0.072, 0.018, glow_mat, segs=18, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
            b.ring((hx, -0.132, lz), 0.084, 0.072, 0.022, "mk_chrome", segs=18, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
            # Deep curved sun-glare visor hood shielding top half of each signal lens!
            b.curved_shell(
                radius_out=0.092, radius_in=0.080, length=0.14,
                ang_start_deg=-62.0, ang_end_deg=62.0, segs_arc=16, segs_len=2,
                center=(hx, -0.19, lz), rot=(0.0, 0.0, math.pi * 0.5),
                mat="mk_gunmetal", bucket="mech",
            )

    # 4. Tilted rooftop photovoltaic solar cap panel (`mkl_solar_cell`), battery pod & omni telemetry dome (Z=4.22..4.54)!
    b.chamfer_box((0.0, 0.06, 4.24), (0.26, 0.22, 0.14), cut=0.020, mat="mk_gunmetal", bucket="mech")
    b.cylinder((0.0, 0.0, 4.34), 0.042, 0.14, "mk_chrome", segs=12, bucket="smooth")
    b.push_xform(Matrix.Translation(Vector((0.0, -0.02, 4.44))) @ Matrix.Rotation(math.radians(22.0), 4, "X"))
    b.chamfer_box((0.0, 0.0, 0.0), (0.76, 0.54, 0.036), cut=0.014, mat="mk_armor_hull", bucket="mech")
    b.box((0.0, 0.0, 0.020), (0.68, 0.46, 0.012), "mkl_solar_cell", bucket="fine")
    # Silver solar bus grid lines across photovoltaic panel
    for gx in (-0.22, 0.0, 0.22):
        b.box((gx, 0.0, 0.027), (0.008, 0.45, 0.004), "mk_chrome", bucket="fine")
    b.pop_xform()
    b.sphere((0.0, 0.18, 4.38), 0.052, "mkl_pearl_ceramic", u_segs=14, v_segs=10, bucket="smooth")
    b.cylinder((0.0, 0.18, 4.46), 0.012, 0.10, "mk_emissive_amber", segs=10, bucket="raw")
    # Wave 6G Tier-3 base anchor flange, pedestrian keypad terminal, signal arm gusset, junction box, loom & strobe
    pal = _T3_LIVING_PALETTE
    t3.add_machined_anchor_flange(
        b, center=(0.0, 0.0, 0.095), outer_r=0.25, inner_r=0.145, height=0.072, bolt_count=8, gusset_count=4,
        mat="gunmetal", bolt_mat="chrome", palette=pal,
    )
    t3.add_keypad_access_terminal(
        b, center=(0.0, -0.185, 1.24), width=0.18, height=0.28, depth=0.044,
        housing_mat="hazard", scan_mat="emi_cyan", status_mat="emi_green", palette=pal,
    )
    t3.add_gusset_bracket_rib(
        b, center=(0.08, 0.0, 3.44), length=0.44, height=0.38, thick=0.022, flange_w=0.056,
        lightening_holes=2, mat="frame", flange_mat="gunmetal", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, p0=(0.08, 0.04, 3.70), p1=(0.32, 0.08, 3.74), p2=(0.58, 0.08, 3.80), p3=(0.86, 0.04, 3.84),
        radius=0.012, strands=2, segs=14, ring_segs=8, n_clamps=2, palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, center=(0.0, 0.14, 1.32), width=0.18, height=0.22, depth=0.070, glands_bottom=2, glands_side=0,
        rot=(0.0, 0.0, math.pi), palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, center=(1.08, 0.0, 3.86), radius=0.058, height=0.15, guard_posts=4, emitter_mat="emi_amber", palette=pal,
    )


# ===========================================================================
# CANONICAL 30-PART LIVING, MEDBAY, CIVIC & STREET-LIFE CATALOG
# ===========================================================================
LIVING_CIVIC_CATALOG: list[dict[str, Any]] = [
    # Group A — Medbay & Sci-Fi Clinic (6)
    {"id": "mkl_medbay_scanner_bed",          "category": "A_medbay_clinic", "builder": build_mkl_medbay_scanner_bed,          "dims": (2.36, 1.38, 2.12), "pivot": "base_center", "desc": "Articulated medical bed w/ padded mattress, rails, curved bio-scanner arch & BIO-05 OLED"},
    {"id": "mkl_cryo_stasis_pod",             "category": "A_medbay_clinic", "builder": build_mkl_cryo_stasis_pod,             "dims": (1.62, 1.24, 2.58), "pivot": "base_center", "desc": "Vertical medical cryo chamber w/ curved glass door, body cradle & twin coolant tanks"},
    {"id": "mkl_med_cabinet_wall_4m",         "category": "A_medbay_clinic", "builder": build_mkl_med_cabinet_wall_4m,         "dims": (4.00, 0.78, 2.58), "pivot": "base_center", "desc": "4m clinical wall unit w/ backlit glass vial shelves, stainless drawers & medical badge"},
    {"id": "mkl_surgical_instrument_trolley", "category": "A_medbay_clinic", "builder": build_mkl_surgical_instrument_trolley, "dims": (1.16, 0.72, 1.98), "pivot": "base_center", "desc": "Wheeled rolling surgical cart w/ overhead LED petal exam lamp, trays & MED-14 tablet"},
    {"id": "mkl_decon_airlock_arch",          "category": "A_medbay_clinic", "builder": build_mkl_decon_airlock_arch,          "dims": (3.24, 1.78, 2.91), "pivot": "base_center", "desc": "Walk-through pressurized decon portal w/ misting nozzles, UV bars & ribbed floor drain"},
    {"id": "mkl_bio_specimen_cylinder",       "category": "A_medbay_clinic", "builder": build_mkl_bio_specimen_cylinder,       "dims": (1.36, 1.36, 2.76), "pivot": "base_center", "desc": "Tall illuminated glass xenobotany tank w/ titanium manifold, gauges & sculpted flora"},

    # Group B — Crew Quarters, Apartments & Hab Living (8)
    {"id": "mkl_sleep_bunk_pod_4m",           "category": "B_hab_living",    "builder": build_mkl_sleep_bunk_pod_4m,           "dims": (4.00, 1.48, 2.68), "pivot": "base_center", "desc": "Built-in 2-tier 4m crew bunk module w/ privacy alcoves, woven bedding, ladder & lamps"},
    {"id": "mkl_hab_galley_kitchenette_4m",   "category": "B_hab_living",    "builder": build_mkl_hab_galley_kitchenette_4m,   "dims": (4.00, 0.88, 2.52), "pivot": "base_center", "desc": "4m living kitchenette w/ induction cooktop, glowing ration synthesizer & overhead cabinets"},
    {"id": "mkl_crew_locker_bank_4m",         "category": "B_hab_living",    "builder": build_mkl_crew_locker_bank_4m,         "dims": (4.00, 1.18, 2.38), "pivot": "base_center", "desc": "4-bay chamfered crew locker wall (one ajar showing helmet/pack!) + timber changing bench"},
    {"id": "mkl_lounge_sofa_curved",          "category": "B_hab_living",    "builder": build_mkl_lounge_sofa_curved,          "dims": (3.18, 1.48, 0.92), "pivot": "base_center", "desc": "Sleek 3-seat sculpted curved architectural lounge sofa w/ titanium plinth & plush cushions"},
    {"id": "mkl_holo_coffee_table",           "category": "B_hab_living",    "builder": build_mkl_holo_coffee_table,           "dims": (1.84, 1.08, 0.56), "pivot": "base_center", "desc": "Low oval titanium & smoked-glass lounge table w/ glowing rim, datapads, mugs & carafe"},
    {"id": "mkl_personal_workstation_desk",   "category": "B_hab_living",    "builder": build_mkl_personal_workstation_desk,   "dims": (1.90, 1.34, 1.36), "pivot": "base_center", "desc": "Curved hab desk w/ swivel chair, curved ultrawide OLED (NAV-01/COM-11) & gold desk lamp"},
    {"id": "mkl_hydro_wall_planter_4m",       "category": "B_hab_living",    "builder": build_mkl_hydro_wall_planter_4m,       "dims": (4.00, 0.66, 2.68), "pivot": "base_center", "desc": "4m 3-tier illuminated architectural living-wall planter w/ ~192 3D leaves & drip manifold"},
    {"id": "mkl_potted_palm_planter",         "category": "B_hab_living",    "builder": build_mkl_potted_palm_planter,         "dims": (1.88, 1.88, 2.78), "pivot": "base_center", "desc": "Tall sculpted multi-frond indoor atrium palm tree in illuminated ceramic-titanium planter"},

    # Group C — Starport Concourse & Civic Interiors (8)
    {"id": "mkl_security_scanner_arch",       "category": "C_civic_starport","builder": build_mkl_security_scanner_arch,       "dims": (3.42, 1.62, 2.79), "pivot": "base_center", "desc": "Starport passenger & baggage X-ray security portal w/ conveyor belt, SEC-12 & SECTOR 07"},
    {"id": "mkl_vending_dispenser_unit",      "category": "C_civic_starport","builder": build_mkl_vending_dispenser_unit,      "dims": (1.42, 0.96, 2.34), "pivot": "base_center", "desc": "Sci-fi beverage/ration vending kiosk w/ glass front, cans/bottles, coils, keypad & chute"},
    {"id": "mkl_curved_reception_counter_4m", "category": "C_civic_starport","builder": build_mkl_curved_reception_counter_4m, "dims": (4.00, 1.62, 1.28), "pivot": "base_center", "desc": "4m curved corporate/starport reception desk w/ ribbed white front, cove glow & PRT-03"},
    {"id": "mkl_glass_elevator_car_4m",       "category": "C_civic_starport","builder": build_mkl_glass_elevator_car_4m,       "dims": (3.12, 2.78, 3.46), "pivot": "base_center", "desc": "Panoramic titanium & glass elevator cab w/ corner guide rails, backlit louver & bollard"},
    {"id": "mkl_atrium_planter_bench_4m",     "category": "C_civic_starport","builder": build_mkl_atrium_planter_bench_4m,     "dims": (4.00, 1.94, 1.24), "pivot": "base_center", "desc": "4m double-sided lobby bench w/ warm timber slats, titanium ribs & illuminated fern trough"},
    {"id": "mkl_ring_chandelier_4m",          "category": "C_civic_starport","builder": build_mkl_ring_chandelier_4m,          "dims": (4.04, 4.04, 1.64), "pivot": "ceiling_top", "desc": "Suspended 4m concentric brushed-gold & pearl-white aerospace light ring w/ radial cables"},
    {"id": "mkl_holo_directory_kiosk",        "category": "C_civic_starport","builder": build_mkl_holo_directory_kiosk,        "dims": (1.42, 0.88, 2.43), "pivot": "base_center", "desc": "Double-sided starport wayfinding monolith w/ tilted touchscreen & PRT-03 / NAV-01 maps"},
    {"id": "mkl_recycling_compactor_bin",     "category": "C_civic_starport","builder": build_mkl_recycling_compactor_bin,     "dims": (1.36, 0.74, 1.25), "pivot": "base_center", "desc": "Dual-chute civic waste/recycling compactor w/ titanium lid, color-coded chutes & LEDs"},

    # Group D — Street-Life & Exterior Infrastructure (8)
    {"id": "mkl_hologram_ad_pylon_6m",        "category": "D_street_infra",  "builder": build_mkl_hologram_ad_pylon_6m,        "dims": (1.84, 1.06, 6.02), "pivot": "base_center", "desc": "Towering 6m street holographic commercial/transit pylon w/ double-sided signage & bumper"},
    {"id": "mkl_transformer_substation_4m",   "category": "D_street_infra",  "builder": build_mkl_transformer_substation_4m,   "dims": (3.86, 1.86, 2.52), "pivot": "base_center", "desc": "Street HV transformer enclosure w/ 28 cooling fins, porcelain insulators & armored cables"},
    {"id": "mkl_rooftop_hvac_chiller_4m",     "category": "D_street_infra",  "builder": build_mkl_rooftop_hvac_chiller_4m,     "dims": (4.00, 2.12, 2.14), "pivot": "base_center", "desc": "Heavy 4m rooftop HVAC chiller unit w/ twin recessed axial fan shrouds, louvers & pipes"},
    {"id": "mkl_folding_blast_shutter_4m",    "category": "D_street_infra",  "builder": build_mkl_folding_blast_shutter_4m,    "dims": (4.54, 0.68, 3.62), "pivot": "base_center", "desc": "Heavy slatted armored roll-up security shutter (4m, partially raised!) w/ tracks & beacons"},
    {"id": "mkl_fire_suppression_cabinet",    "category": "D_street_infra",  "builder": build_mkl_fire_suppression_cabinet,    "dims": (1.14, 0.48, 1.58), "pivot": "base_center", "desc": "Wall-mounted red/gunmetal fire suppression cabinet w/ glass window, hose reel & cylinders"},
    {"id": "mkl_parking_stanchion_bollard",   "category": "D_street_infra",  "builder": build_mkl_parking_stanchion_bollard,   "dims": (2.26, 0.56, 1.06), "pivot": "base_center", "desc": "Pair of retractable illuminated docking bollards joined by armored curb rail & light strip"},
    {"id": "mkl_street_drain_curb_4m",        "category": "D_street_infra",  "builder": build_mkl_street_drain_curb_4m,        "dims": (4.00, 1.48, 0.28), "pivot": "base_center", "desc": "4m beveled street curb w/ recessed 3D cast-iron storm drain grate & yellow tactile strip"},
    {"id": "mkl_crosswalk_beacon_post",       "category": "D_street_infra",  "builder": build_mkl_crosswalk_beacon_post,       "dims": (1.64, 0.72, 4.56), "pivot": "base_center", "desc": "Cantilevered 4.5m pedestrian/docking signal mast w/ hooded LED heads, speaker & solar cap"},
]

LIVING_CIVIC_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in LIVING_CIVIC_CATALOG}


# ===========================================================================
# REUSABLE CACHE, GLB EXPORT & UNIFIED `MicroAssembler` API
# ===========================================================================
MicroBuilder = LivingCivicMicroBuilder
MicroAssembler = mk.MicroAssembler
stamp = mk.stamp
stamp_line = mk.stamp_line
stamp_grid = mk.stamp_grid
_mesh_tri_count = mk._mesh_tri_count
_mesh_bounds = mk._mesh_bounds


def build_living_civic_cache(
    theme_mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> dict[str, bpy.types.Mesh]:
    """Builds and caches all 30 (or selected) Tier-1 Living, Medbay, Civic & Street-Life Meshes.

    If `export_dir` is provided, exports every part as `<export_dir>/<part_id>.glb` and writes
    `<export_dir>/micro_kit_living_civic_manifest.json` with exact tri counts, bounds, and slots.
    """
    mats = theme_mats if theme_mats is not None else build_theme_materials("studio")
    targets = LIVING_CIVIC_CATALOG if part_ids is None else [LIVING_CIVIC_BY_ID[pid] for pid in part_ids]

    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    for idx, spec in enumerate(targets, 1):
        pid = spec["id"]
        builder_fn: Callable[[LivingCivicMicroBuilder], None] = spec["builder"]
        mb = LivingCivicMicroBuilder(pid)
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
            print(
                f"[micro_kit_living_civic] ({idx:02d}/{len(targets):02d}) {pid:32s} | "
                f"{tris:6,d} tris | {size[0]:.2f}x{size[1]:.2f}x{size[2]:.2f}m",
                flush=True,
            )

    if export_dir:
        manifest = {
            "library": "SpaceGame_Tier1_MicroKit_LivingCivic",
            "version": "1.0",
            "part_count": len(manifest_parts),
            "total_unique_tris": total_tris,
            "avg_tris_per_part": round(total_tris / max(1, len(manifest_parts)), 1),
            "categories": sorted({p["category"] for p in manifest_parts}),
            "parts": manifest_parts,
        }
        mpath = os.path.join(export_dir, "micro_kit_living_civic_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[micro_kit_living_civic] Manifest written: {mpath} "
                f"({len(manifest_parts)} parts, {total_tris:,d} total unique tris)",
                flush=True,
            )

    return cache


def build_combined_living_civic_cache(
    theme: str = "studio",
    *,
    theme_mats: dict[str, bpy.types.Material] | None = None,
    base_part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, bpy.types.Material]]:
    """Builds a unified cache merging `micro_kit` architectural parts + all 30 `micro_kit_living_civic` parts."""
    mats = theme_mats if theme_mats is not None else build_theme_materials(theme)
    base_cache = mk.build_micro_kit_cache(mats, part_ids=base_part_ids, export_dir=None, verbose=False)
    lc_cache = build_living_civic_cache(mats, export_dir=export_dir, verbose=verbose)
    combined: dict[str, bpy.types.Mesh] = {}
    combined.update(base_cache)
    combined.update(lc_cache)
    if verbose:
        tot = sum(_mesh_tri_count(m) for m in combined.values())
        print(
            f"[micro_kit_living_civic] Combined cache ready: {len(combined)} parts | "
            f"{tot:,d} total unique tris",
            flush=True,
        )
    return combined, mats
