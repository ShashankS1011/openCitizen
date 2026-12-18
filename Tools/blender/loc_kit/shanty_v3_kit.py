"""Frontier Shanty & Salvage Bazaar v3 Macro Multi-Floor Architectural Kit (`shanty_v3_kit.py`).

Builds and exports 12 flagship Star Wars (Tatooine / Ferrix / Kijimi) x Star Citizen
(Grim HEX / Pyro) grand-scale multi-floor salvaged-architecture macro modules
(GLB + `shanty_v3_manifest.json`) into `SourceAssets/generated/loc_kit/shanty_v3/`.

Designed to fuse seamlessly with ALL 80 unified Tier-1 micro-subcomponents from
`loc_kit/micro_kit.py` (50 parts) + `loc_kit/micro_kit_frontier.py` (30 parts)
on our 4 m modular grid — ZERO boring stacked-pancake floor boxes!

12 Macro Salvaged-Architecture Modules:
  1.  sh3_hull_rib_arch_24m          (24m span x 18m tall curved salvaged capital-ship hull rib arch)
  2.  sh3_cantilever_salvage_pad_24m (24m x 24m cliff-anchored octagonal cantilevered starship pad, ZERO 'H'!)
  3.  sh3_windcatcher_adobe_tower_16m(16m tall continuous tapered battered adobe + steel exo-rib wind-catcher tower)
  4.  sh3_salvage_derrick_crane_38m  (38m towering angled lattice salvage jib crane w/ hoist cables & hook)
  5.  sh3_cliff_terrace_bazaar_16m   (16m stepped 2-storey cliffside market arcade w/ cantilevered balcony & canopy)
  6.  sh3_canyon_suspension_bridge_24m(24m suspended truss skybridge w/ catenary cables, grate deck & festoons)
  7.  sh3_crashed_nacelle_hab_16m    (16m tilted salvaged engine nacelle embedded in rock as 2-storey guildhall)
  8.  sh3_cantina_vault_shell_16m    (16m x 12m x 7.5m navigable double-height curved-ribbed cantina shell)
  9.  sh3_gantry_repair_arch_16m     (16m x 12m starship repair gantry arch w/ articulated arms & fuel hoses)
  10. sh3_water_cistern_silo_14m     (14m weathered moisture-cistern silo on tripod legs w/ spiral ladder cage)
  11. sh3_bazaar_canopy_vault_12m    (12m x 12m tensioned multi-bay catenary sun-sail shade frame)
  12. sh3_cliff_retaining_bastion_16m(16m x 12m battered canyon-rock retaining anchor wall w/ alcoves & tie-backs)

Usage on live NVIDIA L4 GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/shanty_v3_kit.py \
      --sync-out SourceAssets/generated/loc_kit/shanty_v3
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from typing import Any, Callable

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

SH3_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "shanty_v3")

# ---------------------------------------------------------------------------
# Extended Material Slots (38 unified micro_kit + frontier + 5 shanty_v3 macro)
# ---------------------------------------------------------------------------
SH3_EXTRA_SLOTS: list[str] = [
    "sh3_pad_surface",       # make_scifi_pad_material (octagonal reticle + PAD 01, ZERO 'H'!)
    "sh3_window_lit_warm",   # Warm amber inhabited frontier interior window backing
    "sh3_window_lit_cyan",   # Cool teal workshop/market interior window backing
    "sh3_panoramic_glass",   # Legacy slot kept for index stability (NEVER emitted on Tier-3 Nanite!)
    "sh3_dark_recess",       # Opaque matte shadowed louver/shutter/alcove backing (MI_PBR_DarkRecess)
]
SH3_SLOTS: list[str] = list(mkf.FRONTIER_SLOTS) + SH3_EXTRA_SLOTS
SH3_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(SH3_SLOTS)}

# Gritty Mos Eisley / Tatooine / Ferrix Frontier Tier-3 Palette (100% Opaque — ZERO glass, ZERO luxury chrome!)
SH3_TIER3_PALETTE: dict[str, str] = {
    "hull": "mkf_corrugated_rust",
    "gunmetal": "mk_gunmetal",
    "frame": "mk_steel_frame",
    "dark": "mk_steel_dark",
    "chrome": "mkf_brass_copper",
    "brass": "mkf_brass_copper",
    "copper": "mkf_brass_copper",
    "rubber": "mk_upholstery",
    "fabric": "mkf_canvas_tarp",
    "wood": "mkf_weathered_wood",
    "concrete": "mkf_sandstone",
    "grate": "mk_grate",
    "ceramic": "mkf_adobe_plaster",
    "accent": "mk_accent_paint",
    "accent_red": "mk_accent_red",
    "accent_blue": "mk_accent_blue",
    "hazard": "mk_hazard_yellow",
    "emi_cyan": "mk_emissive_cyan",
    "emi_amber": "mk_emissive_amber",
    "emi_warm": "mk_emissive_warm",
    "emi_red": "mk_emissive_red",
    "emi_green": "mkf_emissive_green",
    "ui_screen": "mk_ui_screen",
    "signage": "mk_signage_plate",
}

SH3_BUCKETS: dict[str, tuple[float, int, float, int]] = {
    **mkf.FRONTIER_BUCKETS,
    "macro_heavy": (0.048, 2, 26.0, 0),  # Massive structural piers, abutments, retaining walls
    "macro_sweep": (0.026, 2, 26.0, 0),  # Curved hull ribs, cantilevered frames, cantina vault ribs
}


# ---------------------------------------------------------------------------
# Shanty v3 Real Scanned PBR & Atmospheric Material System
# ---------------------------------------------------------------------------
def _make_clear_panoramic_glass(name: str, tint=(0.90, 0.95, 0.98)) -> bpy.types.Material:
    """Ultra-clear architectural anti-reflective glass (zero dark refraction or shadow blocking!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (*tint, 1.0)
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (1.0, 0.94, 0.86, 1.0)
    glossy.inputs["Roughness"].default_value = 0.04
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.07
    mix_cam = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mix_cam.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_cam.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_cam.inputs[2])
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_cam.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_inhabited_window_mat(
    name: str,
    col_a: tuple[float, float, float],
    col_b: tuple[float, float, float],
    strength: float = 4.6,
) -> bpy.types.Material:
    """Non-uniform inhabited window emission (warm curtains/depth breakup, NEVER flat white!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.14
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.45
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.55
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.inputs[6].default_value = (*col_a, 1.0)
    mix_c.inputs[7].default_value = (*col_b, 1.0)
    nt.links.new(noise.outputs["Fac"], mix_c.inputs[0])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.20
    mr.inputs["From Max"].default_value = 0.80
    mr.inputs["To Min"].default_value = strength * 0.45
    mr.inputs["To Max"].default_value = strength * 1.25
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])

    nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])
    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(mix_c.outputs[2], bsdf.inputs["Emission Color"])
    if bsdf.inputs.get("Emission Strength") is not None:
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_sh3_materials(
    theme: str = "frontier_arid",
    *,
    twilight: bool = False,
) -> dict[str, bpy.types.Material]:
    """Builds all 42 unified PBR materials for shanty_v3 + micro_kit + micro_kit_frontier.

    Strictly follows SpaceGame material rules:
      - ZERO `dark_metal` on smooth armor/trim/frames/seats (uses dark-tinted `brushed_titanium`).
      - `canvas_tarp` for matte upholstery/booths/sun-sails.
      - `rusty_grate` strictly for floor/catwalk grates (`mk_grate`).
      - Real `ui_screens_atlas.png` & `scifi_signage_atlas.png` decals.
      - `make_scifi_pad_material()` octagonal reticle landing pad (ZERO helicopter 'H'!).
    """
    mats = mkf.build_theme_materials(theme, climate="arid", climate_amount=0.34, wealth=0.42, wear=0.58)
    pfx = f"SH3_{theme}_{'twi' if twilight else 'day'}"

    # Rich Star Wars (Ferrix/Tatooine) x Star Citizen (Pyro/Grim HEX) weathered overrides
    mats["mk_armor_hull"] = pbr.get_layered_material(
        f"{pfx}_salvage_hull", "brushed_titanium",
        tint=(0.48, 0.44, 0.39), climate="arid", climate_amount=0.30,
        wealth=0.46, wear=0.60, uv_scale=0.45, triplanar=True,
        rough_bias=0.04, metallic_override=0.68, bump_strength=0.55,
    )
    mats["mk_gunmetal"] = pbr.get_layered_material(
        f"{pfx}_forged_gunmetal", "brushed_titanium",
        tint=(0.20, 0.21, 0.24), climate="arid", climate_amount=0.22,
        wealth=0.48, wear=0.56, uv_scale=0.55, triplanar=True,
        rough_bias=0.04, metallic_override=0.84, bump_strength=0.48,
    )
    mats["mk_steel_dark"] = pbr.get_layered_material(
        f"{pfx}_dark_gunmetal", "brushed_titanium",
        tint=(0.09, 0.10, 0.12), climate="arid", climate_amount=0.18,
        wealth=0.46, wear=0.52, uv_scale=0.60, triplanar=True,
        rough_bias=0.12, metallic_override=0.78, bump_strength=0.42,
    )
    mats["mk_steel_frame"] = pbr.get_layered_material(
        f"{pfx}_steel_frame", "painted_steel",
        tint=(0.34, 0.31, 0.28), climate="arid", climate_amount=0.32,
        wealth=0.38, wear=0.68, uv_scale=0.48, triplanar=True,
        rough_bias=0.06, metallic_override=0.70, bump_strength=0.68,
    )
    mats["mk_concrete"] = pbr.get_layered_material(
        f"{pfx}_concrete", "concrete_brutalist",
        tint=(0.56, 0.45, 0.34), climate="arid", climate_amount=0.45,
        wealth=0.40, wear=0.66, uv_scale=0.30, triplanar=True,
        rough_bias=0.06, metallic_override=0.0, bump_strength=1.05,
    )
    mats["mk_ceramic_tile"] = pbr.get_layered_material(
        f"{pfx}_cantina_floor_slate", "concrete_brutalist",
        tint=(0.16, 0.14, 0.13), climate="none", climate_amount=0.0,
        wealth=0.62, wear=0.48, uv_scale=0.65, triplanar=True,
        rough_bias=-0.14, metallic_override=0.10, bump_strength=0.62,
    )
    mats["mk_accent_paint"] = pbr.get_layered_material(
        f"{pfx}_accent_ochre", "painted_steel",
        tint=(0.82, 0.36, 0.12), climate="arid", climate_amount=0.26,
        wealth=0.44, wear=0.64, uv_scale=0.55, triplanar=True,
        rough_bias=0.02, metallic_override=0.32, bump_strength=0.52,
    )
    mats["mk_accent_blue"] = pbr.get_layered_material(
        f"{pfx}_accent_teal", "painted_steel",
        tint=(0.14, 0.44, 0.50), climate="arid", climate_amount=0.24,
        wealth=0.48, wear=0.58, uv_scale=0.55, triplanar=True,
        rough_bias=0.02, metallic_override=0.34, bump_strength=0.48,
    )
    mats["mk_upholstery"] = pbr.get_layered_material(
        f"{pfx}_booth_tarp", "canvas_tarp",
        tint=(0.28, 0.15, 0.10), climate="none", climate_amount=0.0,
        wealth=0.55, wear=0.45, uv_scale=1.60, triplanar=True,
        rough_bias=0.16, metallic_override=0.0, bump_strength=0.62,
    )
    mats["mkf_adobe_plaster"] = pbr.get_layered_material(
        f"{pfx}_adobe", "adobe_plaster",
        tint=(0.86, 0.65, 0.44), climate="arid", climate_amount=0.32,
        wealth=0.44, wear=0.56, uv_scale=0.38, triplanar=True,
        rough_bias=0.04, metallic_override=0.0, bump_strength=0.98,
    )
    mats["mkf_sandstone"] = pbr.get_layered_material(
        f"{pfx}_sandstone", "sandstone_block",
        tint=(0.76, 0.52, 0.34), climate="arid", climate_amount=0.38,
        wealth=0.42, wear=0.62, uv_scale=0.32, triplanar=True,
        rough_bias=0.05, metallic_override=0.0, bump_strength=1.12,
    )
    mats["mkf_corrugated_rust"] = pbr.get_layered_material(
        f"{pfx}_corrugated", "corrugated_rust",
        tint=(0.68, 0.36, 0.20), climate="arid", climate_amount=0.28,
        wealth=0.34, wear=0.76, uv_scale=0.50, triplanar=True,
        rough_bias=0.05, metallic_override=0.58, bump_strength=1.0,
    )
    mats["mkf_canvas_tarp"] = pbr.get_layered_material(
        f"{pfx}_sun_sail_rust", "canvas_tarp",
        tint=(0.68, 0.22, 0.10), climate="arid", climate_amount=0.22,
        wealth=0.42, wear=0.58, uv_scale=2.6, triplanar=True,
        rough_bias=0.18, metallic_override=0.0, bump_strength=1.15,
    )
    mats["mkf_canvas_cream"] = pbr.get_layered_material(
        f"{pfx}_sun_sail_cream", "canvas_tarp",
        tint=(0.76, 0.62, 0.44), climate="arid", climate_amount=0.18,
        wealth=0.48, wear=0.52, uv_scale=2.6, triplanar=True,
        rough_bias=0.18, metallic_override=0.0, bump_strength=1.05,
    )

    em_mult = 2.15 if twilight else 1.0
    mats["mk_emissive_amber"] = pbr.get_emissive_material(f"{pfx}_amber", (1.00, 0.54, 0.12), strength=8.0 * em_mult)
    mats["mk_emissive_warm"] = pbr.get_emissive_material(f"{pfx}_warm", (1.00, 0.80, 0.48), strength=7.5 * em_mult)
    mats["mk_emissive_cyan"] = pbr.get_emissive_material(f"{pfx}_cyan", (0.10, 0.90, 1.00), strength=8.5 * em_mult)
    mats["mk_emissive_red"] = pbr.get_emissive_material(f"{pfx}_red", (1.00, 0.12, 0.06), strength=9.5 * em_mult)
    mats["mkf_emissive_magenta"] = pbr.get_emissive_material(f"{pfx}_magenta", (1.00, 0.16, 0.54), strength=9.5 * em_mult)
    mats["mkf_emissive_green"] = pbr.get_emissive_material(f"{pfx}_green", (0.18, 0.96, 0.46), strength=8.0 * em_mult)

    mats["mk_ui_screen"] = mk._make_atlas_material(
        f"{pfx}_ui_atlas", mk.UI_ATLAS_PATH,
        emission_strength=4.6 if not twilight else 6.8, roughness=0.14, base_mult=0.22,
    )
    mats["mk_signage_plate"] = mk._make_atlas_material(
        f"{pfx}_sign_atlas", mk.SIGNAGE_ATLAS_PATH,
        emission_strength=3.0 if not twilight else 6.5, roughness=0.26, base_mult=0.35,
    )

    # 5 Macro Shanty v3 Extra Slots (100% Opaque Nanite-Native — ZERO translucent glass!)
    mats["sh3_pad_surface"] = pbr.make_scifi_pad_material(f"{pfx}_pad_deck", climate="arid", wealth=0.45)
    mats["sh3_window_lit_warm"] = _make_inhabited_window_mat(
        f"{pfx}_win_warm", (0.95, 0.46, 0.10), (1.00, 0.80, 0.42),
        strength=3.2 if not twilight else 9.5,
    )
    mats["sh3_window_lit_cyan"] = _make_inhabited_window_mat(
        f"{pfx}_win_cyan", (0.08, 0.56, 0.72), (0.28, 0.92, 1.00),
        strength=2.8 if not twilight else 8.2,
    )
    dark_rec = bpy.data.materials.get(f"{pfx}_dark_recess")
    if dark_rec is None:
        dark_rec = bpy.data.materials.new(f"{pfx}_dark_recess")
        dark_rec.use_nodes = True
        bsdf_dr = dark_rec.node_tree.nodes.get("Principled BSDF")
        if bsdf_dr is not None:
            bsdf_dr.inputs["Base Color"].default_value = (0.055, 0.048, 0.042, 1.0)
            bsdf_dr.inputs["Roughness"].default_value = 0.92
            pbr._set_input_if_exists(bsdf_dr, "Specular IOR Level", 0.12)
    mats["sh3_dark_recess"] = dark_rec
    # Legacy index slot kept opaque to prevent accidental translucent glass emission on Nanite meshes
    mats["sh3_panoramic_glass"] = dark_rec

    return mats


# ---------------------------------------------------------------------------
# ShantyV3Builder (Extends FrontierMicroBuilder with 42 Slots + UV-Exact Pad Polygons)
# ---------------------------------------------------------------------------
class ShantyV3Builder(mkf.FrontierMicroBuilder):
    """High-craft macro multi-floor CAD builder supporting all 42 unified material slots,
    custom bevel/SubD buckets, exact atlas quads, and exact 0..1 planar UV landing pad decks.
    """

    def __init__(self, name: str):
        super().__init__(name)
        self.uv_polys: list[tuple[list[tuple[float, float, float]], str, list[tuple[float, float]]]] = []

    def _tag(self, faces, mat: str) -> None:
        idx = SH3_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def pad_octagon_deck(
        self,
        center: tuple[float, float, float],
        radius: float,
        mat: str = "sh3_pad_surface",
        uv_span: float | None = None,
    ) -> None:
        """Emits an 8-sided octagonal landing pad top deck with exact 0..1 planar UVs for scifi_pad_markings.png."""
        cx, cy, cz = center
        span = (radius * 2.0) if uv_span is None else float(uv_span)
        pts: list[tuple[float, float, float]] = []
        uvs: list[tuple[float, float]] = []
        for i in range(8):
            a = math.radians(22.5 + i * 45.0)
            lx = math.cos(a) * radius
            ly = math.sin(a) * radius
            p_world = self.xform @ Vector((cx + lx, cy + ly, cz))
            pts.append(tuple(p_world))
            u = 0.5 + lx / span
            v = 0.5 + ly / span
            uvs.append((u, v))
        self.uv_polys.append((pts, mat, uvs))

    def warren_truss_span(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        height: float = 1.2,
        width: float = 0.9,
        bays: int = 6,
        chord_r: float = 0.085,
        diag_r: float = 0.055,
        mat: str = "mk_steel_frame",
        gusset_mat: str = "mk_gunmetal",
    ) -> None:
        """True 3D 4-chord triangulated steel Warren box truss spanning p0 -> p1."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 1e-3:
            return
        fwd = d.normalized()
        up_ref = Vector((0.0, 0.0, 1.0)) if abs(fwd.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        side = fwd.cross(up_ref).normalized()
        up = side.cross(fwd).normalized()

        hh = height * 0.5
        hw = width * 0.5
        # 4 longitudinal chords
        for sy in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                off = side * (sy * hw) + up * (sz * hh)
                self.beam(tuple(v0 + off), tuple(v1 + off), chord_r * 2.0, chord_r * 2.0, mat, bucket="mech")

        # Vertical posts, cross ties & alternating Warren diagonals on both sides + top/bottom X-bracing
        for i in range(bays + 1):
            t = i / bays
            c = v0.lerp(v1, t)
            # Transverse frame ring at each station
            for sy in (-1.0, 1.0):
                pb = c + side * (sy * hw) - up * hh
                pt = c + side * (sy * hw) + up * hh
                self.beam(tuple(pb), tuple(pt), diag_r * 1.8, diag_r * 1.8, gusset_mat, bucket="mech")
                # Riveted gusset collars at chord joints
                self.box(tuple(pb), (chord_r * 2.8, chord_r * 2.8, chord_r * 2.8), gusset_mat, bucket="fine")
                self.box(tuple(pt), (chord_r * 2.8, chord_r * 2.8, chord_r * 2.8), gusset_mat, bucket="fine")
            for sz in (-1.0, 1.0):
                pl = c - side * hw + up * (sz * hh)
                pr = c + side * hw + up * (sz * hh)
                self.beam(tuple(pl), tuple(pr), diag_r * 1.6, diag_r * 1.6, gusset_mat, bucket="mech")

            if i < bays:
                cn = v0.lerp(v1, (i + 1) / bays)
                for sy in (-1.0, 1.0):
                    if i % 2 == 0:
                        a = c + side * (sy * hw) - up * hh
                        b = cn + side * (sy * hw) + up * hh
                    else:
                        a = c + side * (sy * hw) + up * hh
                        b = cn + side * (sy * hw) - up * hh
                    self.beam(tuple(a), tuple(b), diag_r * 1.7, diag_r * 1.7, mat, bucket="mech")
                # Top & bottom diagonal wind-bracing
                for sz in (-1.0, 1.0):
                    a = c - side * hw + up * (sz * hh)
                    b = cn + side * hw + up * (sz * hh)
                    self.tube(tuple(a), tuple(b), diag_r * 0.65, gusset_mat, segs=8, bucket="smooth")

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

        for slot_name in SH3_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg, subd_lvl = SH3_BUCKETS[bucket]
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
        if not self.atlas_quads and not self.uv_polys:
            return None
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.verify()
        for pts, mat, (u0, v0, u1, v1) in self.atlas_quads:
            vs = [bm.verts.new(Vector(p)) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = SH3_SLOT_IDX[mat]
                for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        for pts, mat, uvs in self.uv_polys:
            vs = [bm.verts.new(Vector(p)) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = SH3_SLOT_IDX[mat]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_uvexact")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in SH3_SLOTS:
            mesh.materials.append(theme_mats[slot_name])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finish(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        """Joins all bevel/SubD buckets & exact-UV quads/pads into one clean cached Mesh datablock."""
        bucket_objs: list[bpy.types.Object] = []
        for bucket in sorted(self.buckets.keys()):
            bm = self.buckets[bucket]
            if len(bm.verts) == 0:
                bm.free()
                continue
            bucket_objs.append(self._build_bucket_obj(bucket, bm, theme_mats))
        self.buckets.clear()

        uv_obj = self._build_atlas_obj(theme_mats)
        if uv_obj is not None:
            bucket_objs.append(uv_obj)

        if not bucket_objs:
            raise RuntimeError(f"ShantyV3Builder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        # Blender 5.2.1 rule: ALWAYS save & remap polygon material_index before materials.clear()!
        orig_mat_indices = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_mat_indices)
        used_indices = sorted(set(orig_mat_indices))
        remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
        slot_keys = [SH3_SLOTS[i] for i in used_indices]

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
# MODULE 1: `sh3_hull_rib_arch_24m`
# Sweeping 24m span x 18m tall curved salvaged capital-ship hull rib arch
# ===========================================================================
def build_sh3_hull_rib_arch_24m(b: ShantyV3Builder) -> None:
    """24m span x 18.5m tall sweeping curved salvaged capital-ship hull rib arch spanning a canyon street."""
    span_half = 12.2
    crown_z = 17.6
    rib_ys = (-1.65, +1.65)
    n_seg = 22

    # Compute smooth parabolic-catenary arch centerline points from X = -span_half -> +span_half
    pts_in: list[tuple[float, float]] = []
    pts_out: list[tuple[float, float]] = []
    pts_mid: list[tuple[float, float]] = []
    for i in range(n_seg + 1):
        t = i / n_seg
        ang = math.pi * (1.0 - t)  # pi (left) -> 0 (right)
        # Slightly pointed Gothic-aerospace capital-ship rib arch silhouette
        ca = math.cos(ang)
        sa = math.sin(ang)
        x_c = ca * span_half
        z_c = (sa ** 0.84) * crown_z
        # Rib depth tapers gracefully from heavy 2.1m haunches to 1.35m crown
        rib_d = 1.35 + 0.75 * (1.0 - sa) ** 1.4
        # Outward radial unit normal in XZ
        nx = ca
        nz = max(0.15, sa)
        nlen = math.hypot(nx, nz)
        nx, nz = nx / nlen, nz / nlen
        pts_mid.append((x_c, z_c))
        pts_in.append((x_c - nx * rib_d * 0.5, max(-1.5, z_c - nz * rib_d * 0.5)))
        pts_out.append((x_c + nx * rib_d * 0.5, z_c + nz * rib_d * 0.5))

    # 1. Massive battered concrete/sandstone cliff-abutment anchor piers at X = +-12.2m (Z = -3.0..+3.8m)
    for sx in (-1.0, 1.0):
        ax = sx * (span_half + 0.35)
        b.tapered_prism(
            [(-1.7, -2.8), (1.7, -2.8), (1.7, 2.8), (-1.7, 2.8)],
            [(-1.25, -2.35), (1.25, -2.35), (1.25, 2.35), (-1.25, 2.35)],
            -3.0, 3.2, mat="mkf_sandstone", bucket="macro_heavy", center=(ax, 0.0, 0.0),
        )
        # Bolted steel thrust saddle plate anchoring the hull rib into the rock pier
        b.chamfer_box((ax - sx * 0.35, 0.0, 2.6), (2.2, 4.4, 1.1), cut=0.12, mat="mk_gunmetal", bucket="heavy")
        for ry in rib_ys:
            b.bolt_row((ax - sx * 1.48, ry - 0.55, 2.2), (ax - sx * 1.48, ry + 0.55, 2.2), 5,
                       rot=(0.0, math.pi * 0.5, 0.0), radius=0.055, height=0.04, mat="mk_chrome")

    # 2. Twin Sweeping Curved Double-Flange Capital-Ship Hull Ribs (Y = -1.65, +1.65)
    for ry in rib_ys:
        for i in range(n_seg):
            p0_in = Vector((pts_in[i][0], ry, pts_in[i][1]))
            p1_in = Vector((pts_in[i + 1][0], ry, pts_in[i + 1][1]))
            p0_out = Vector((pts_out[i][0], ry, pts_out[i][1]))
            p1_out = Vector((pts_out[i + 1][0], ry, pts_out[i + 1][1]))
            p0_m = Vector((pts_mid[i][0], ry, pts_mid[i][1]))
            p1_m = Vector((pts_mid[i + 1][0], ry, pts_mid[i + 1][1]))

            # Inner & outer heavy box flanges
            b.beam(tuple(p0_in), tuple(p1_in), 0.72, 0.24, "mk_gunmetal", bucket="macro_sweep")
            b.beam(tuple(p0_out), tuple(p1_out), 0.84, 0.28, "mk_armor_hull", bucket="macro_sweep")
            # Recessed structural web plate + bolted stiffener bulkheads every station
            b.beam(tuple(p0_m), tuple(p1_m), 0.22, (p0_out - p0_in).length * 0.88, "mk_steel_frame", bucket="plate")
            b.beam(tuple(p0_in), tuple(p0_out), 0.68, 0.14, "mk_gunmetal", bucket="mech")

            # Circular aerospace lightening-hole reinforcement rings recessed into the web!
            mid_seg = (p0_m + p1_m) * 0.5
            b.ring((mid_seg.x, ry, mid_seg.z), 0.34, 0.22, 0.30, "mk_gunmetal", segs=16, bucket="mech",
                   rot=(math.pi * 0.5, 0.0, 0.0))

            # Riveted overlapping salvaged starship hull armor cowling plates draping over the upper arch!
            if 3 <= i <= n_seg - 4:
                seg_dir = (p1_out - p0_out).normalized()
                seg_len = (p1_out - p0_out).length
                plate_c = (p0_out + p1_out) * 0.5 + Vector((0.0, 0.0, 0.16))
                q = seg_dir.to_track_quat("X", "Z").to_euler()
                pmat = "mkf_corrugated_rust" if (i % 4 == 1) else ("mk_accent_paint" if i in (9, 10, 12) else "mk_armor_hull")
                b.chamfer_box(tuple(plate_c), (seg_len + 0.18, 1.35, 0.16), cut=0.04, mat=pmat, bucket="plate", rot=tuple(q))
                # Exterior fastener studs along plate edge
                for sx_b in (-0.32, 0.32):
                    bp = plate_c + seg_dir * (seg_len * sx_b) + Vector((0.0, 0.42 if ry > 0 else -0.42, 0.10))
                    b.hex_bolt(tuple(bp), radius=0.042, height=0.03, mat="mk_chrome")

    # 3. Cross-Braced Overhead Warren Girder Spine & Riveted Hull Crown Deck connecting the twin ribs!
    for i in range(1, n_seg):
        pi_l = Vector((pts_in[i][0], rib_ys[0], pts_in[i][1]))
        pi_r = Vector((pts_in[i][0], rib_ys[1], pts_in[i][1]))
        po_l = Vector((pts_out[i][0], rib_ys[0], pts_out[i][1]))
        po_r = Vector((pts_out[i][0], rib_ys[1], pts_out[i][1]))
        b.ibeam(tuple(pi_l), tuple(pi_r), depth=0.34, flange_w=0.26, mat="mk_steel_frame", bucket="mech")
        b.ibeam(tuple(po_l), tuple(po_r), depth=0.38, flange_w=0.28, mat="mk_gunmetal", bucket="mech")
        if i < n_seg - 1:
            pi_rn = Vector((pts_in[i + 1][0], rib_ys[1], pts_in[i + 1][1]))
            po_rn = Vector((pts_out[i + 1][0], rib_ys[1], pts_out[i + 1][1]))
            b.tube(tuple(pi_l), tuple(pi_rn), 0.065, "mk_steel_frame", segs=10, bucket="smooth")
            b.tube(tuple(po_l), tuple(po_rn), 0.070, "mk_gunmetal", segs=10, bucket="smooth")
        # Salvaged upper roof armor ribs spanning across the crown (i = 6..16)
        if 6 <= i <= 15:
            p_c = (po_l + po_r) * 0.5 + Vector((0.0, 0.0, 0.14))
            tang = Vector((pts_out[i + 1][0] - pts_out[i - 1][0], 0.0, pts_out[i + 1][1] - pts_out[i - 1][1])).normalized()
            q = tang.to_track_quat("X", "Z").to_euler()
            b.chamfer_box(tuple(p_c), (1.75, 3.6, 0.14), cut=0.04,
                          mat="mk_armor_hull" if i % 2 == 0 else "mkf_corrugated_rust", bucket="plate", rot=tuple(q))

    # 4. Sweeping Curved Underside Pipe Runs (3 flanged coolant/water conduits hugging the arch intrados!)
    pipe_specs = [(-0.85, 0.14, "mkf_brass_copper"), (0.0, 0.18, "mk_accent_paint"), (+0.85, 0.13, "mk_armor_hull")]
    for py, pr, pmat in pipe_specs:
        curve_pts = [Vector((x, py, z - 0.36)) for (x, z) in pts_in[2:-2]]
        b.sweep_polyline(curve_pts, radius=pr, ring_segs=14, mat=pmat, bucket="smooth")
        for idx in range(1, len(curve_pts) - 1, 3):
            p = curve_pts[idx]
            tang = (curve_pts[idx + 1] - curve_pts[idx - 1]).normalized()
            q = tang.to_track_quat("Z", "Y").to_euler()
            b.flange_joint(tuple(p), tuple(q), pr, mat="mk_gunmetal", bolt_count=6)

    # 5. Underside Catwalk Hanger Yokes, Caged Amber Floodlights, Dangling Cables & Stenciled Arch Signage!
    for hi in (5, 9, 13, 17):
        hx, hz = pts_in[hi]
        # Twin vertical steel hanger rods + suspended steel catwalk yoke bracket
        for hy in (-1.15, 1.15):
            b.tube((hx, hy, hz), (hx, hy, hz - 1.55), 0.042, "mk_steel_frame", segs=10, bucket="smooth")
        b.beam((hx, -1.35, hz - 1.55), (hx, 1.35, hz - 1.55), 0.24, 0.22, "mk_gunmetal", bucket="mech")
        # Hanging industrial caged amber work-lamp under the yoke!
        b.cylinder((hx, 0.0, hz - 1.72), 0.30, 0.14, "mk_gunmetal", segs=16, bucket="mech")
        b.cylinder((hx, 0.0, hz - 1.88), 0.20, 0.24, "mk_emissive_amber", segs=14, bucket="raw")
        b.ring((hx, 0.0, hz - 1.96), 0.28, 0.24, 0.04, "mk_steel_frame", segs=14, bucket="fine")
        for ci in range(6):
            ca = ci * math.pi / 3.0
            b.tube((hx + math.cos(ca) * 0.26, math.sin(ca) * 0.26, hz - 1.72),
                   (hx + math.cos(ca) * 0.26, math.sin(ca) * 0.26, hz - 2.02), 0.014, "mk_gunmetal", segs=6, bucket="fine")

    # Dangling catenary power festoon cables curving beneath the crown
    for cy_off in (-1.3, 1.3):
        b.bezier_hose(
            (pts_in[4][0], cy_off, pts_in[4][1] - 0.3),
            (pts_in[8][0], cy_off, pts_in[8][1] - 2.4),
            (pts_in[14][0], cy_off, pts_in[14][1] - 2.4),
            (pts_in[18][0], cy_off, pts_in[18][1] - 0.3),
            radius=0.055, segs=20, ring_segs=10, mat="mk_upholstery", clamp_mat="mk_gunmetal", n_clamps=3,
        )

    # Bold illuminated stenciled arch keystone signage plates facing BOTH -Y and +Y canyon approaches!
    kx, kz = pts_mid[n_seg // 2]
    for fy, rot_f, reg in ((-2.15, "-Y", "sector_07_transit"), (+2.15, "+Y", "hangar_bay_01")):
        b.chamfer_box((kx, fy, kz - 0.35), (4.6, 0.28, 1.65), cut=0.10, mat="mk_gunmetal", bucket="plate", axis="Y")
        b.box((kx - 2.42, fy, kz - 0.35), (0.08, 0.16, 1.25), "mk_emissive_cyan", bucket="raw")
        b.box((kx + 2.42, fy, kz - 0.35), (0.08, 0.16, 1.25), "mk_emissive_amber", bucket="raw")
        quad_y = fy - 0.15 if rot_f == "-Y" else fy + 0.15
        b.atlas_quad((kx, quad_y, kz - 0.35), 4.10, 1.28, atlas="signage", region=reg, facing=rot_f)

    # 6. Wave 6A Tier-3 Mos Eisley / Salvage Arch Detail Pass (strictly on abutment piers & overhead haunches!)
    #    Preserves central street archway (X in [-10.5, +10.5], Z in [0, 14.0]) 100% unobstructed.
    pal = SH3_TIER3_PALETTE
    for sx in (-1.0, 1.0):
        ax = sx * (span_half + 0.35)
        inner_x = ax - sx * 1.44
        # Bolted steel thrust-anchor splice plates & structural knee gussets on rock piers
        for sy in (-1.15, 1.15):
            t3.add_recessed_hex_bolt_plate(
                b, (inner_x, sy, 1.55), width=0.95, height=0.72, thick=0.045, cols=3, rows=2,
                bolt_r=0.022, rot=(0.0, sx * (-math.pi * 0.5), 0.0),
                plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=pal,
            )
            t3.add_gusset_bracket_rib(
                b, (ax - sx * 0.85, sy, 3.25), length=0.95, height=0.82, thick=0.06, flange_w=0.18,
                rot=(0.0, 0.0, 0.0 if sx < 0 else math.pi), mat="frame", flange_mat="gunmetal",
                bolt_mat="brass", palette=pal,
            )
        # Riveted scrap-iron patch plates & rivet seam strips along pier flank faces (Y = +-2.25m)
        t3.add_corrugated_ribbed_sheet_panel(
            b, (ax, -2.28, 1.35), width=2.05, height=1.55, depth=0.07, ribs=8,
            rot=(0.0, 0.0, 0.0), sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
        )
        t3.add_rivet_seam_strip(
            b, (ax - 1.15, -2.28, 2.55), (ax + 1.15, -2.28, 2.55), width=0.14, thick=0.032, pitch=0.28,
            rivet_r=0.018, up=(0.0, -1.0, 0.0), strip_mat="frame", groove_mat="dark", rivet_mat="brass", palette=pal,
        )
        # External rusting moisture-vaporator standpipe manifolds, shutoff valves & breaker junction boxes
        t3.add_flanged_pipe_elbow_manifold(
            b, (ax, 2.30, 1.85), pipe_r=0.11, bend_r=0.28, angle_deg=90.0, bolt_count=6,
            rot=(0.0, 0.0, math.pi * 0.5), pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark",
            bolt_mat="brass", palette=pal,
        )
        t3.add_rotary_handwheel_valve(
            b, (ax + sx * 0.45, 2.38, 1.35), radius=0.20, spokes=4, stem_h=0.16,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal",
            stem_mat="brass", nut_mat="dark", palette=pal,
        )
        t3.add_cable_gland_junction_box(
            b, (inner_x, 0.0, 1.35), width=0.48, height=0.62, depth=0.18, glands_bottom=3, glands_side=2,
            rot=(0.0, 0.0, math.pi * 0.5 if sx < 0 else -math.pi * 0.5),
            box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_amber", palette=pal,
        )
        t3.add_industrial_toggle_breaker_panel(
            b, (ax, 2.28, 0.95), width=0.56, height=0.68, depth=0.14, cols=3, rows=2,
            rot=(0.0, 0.0, math.pi), panel_mat="gunmetal", frame_mat="frame", lever_mat="brass",
            guard_mat="accent", led_mat="emi_amber", palette=pal,
        )
        # Recessed caravan tie-down D-rings on pier apron ledges (Z = 3.18m)
        t3.add_tie_down_d_ring_recess(
            b, (ax - sx * 0.35, -1.65, 3.18), size=0.38, depth=0.06, ring_r=0.11,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="brass", hazard_mat="hazard", palette=pal,
        )
        # Caged amber street-clearance beacons perched on inner pier shoulders (Z = 3.25m)
        t3.add_fresnel_strobe_beacon(
            b, (ax - sx * 0.95, -1.75, 3.25), radius=0.16, height=0.34, guard_posts=4,
            base_mat="gunmetal", cage_mat="frame", reflector_mat="brass", emitter_mat="emi_amber", palette=pal,
        )
    # Overhead salvaged corrugated repair patches & braided conduit looms high under the arch crown
    for ci in (7, 11, 15):
        cx_p, cz_p = pts_out[ci]
        t3.add_corrugated_ribbed_sheet_panel(
            b, (cx_p, 0.0, cz_p + 0.14), width=1.65, height=2.95, depth=0.06, ribs=7,
            rot=(math.pi * 0.5, 0.0, 0.0), sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
        )
    t3.add_braided_hose_loom(
        b, (pts_in[5][0], -1.05, pts_in[5][1] - 0.35), (pts_in[8][0], -1.05, pts_in[8][1] - 1.65),
        (pts_in[14][0], -1.05, pts_in[14][1] - 1.65), (pts_in[17][0], -1.05, pts_in[17][1] - 0.35),
        radius=0.038, strands=3, segs=18, ring_segs=8, n_clamps=4,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )


# ===========================================================================
# MODULE 2: `sh3_cantilever_salvage_pad_24m`
# 24m x 24m cliff-anchored octagonal cantilevered starship pad (ZERO 'H'!)
# ===========================================================================
def build_sh3_cantilever_salvage_pad_24m(b: ShantyV3Builder) -> None:
    """24m x 24m cliff-anchored octagonal cantilevered salvage deck w/ Warren truss struts & scifi pad reticle."""
    R_out = 13.4   # Outer armored octagonal curb radius (~24.8m across flats)
    R_deck = 12.1  # Landing surface inner octagonal radius (~22.4m across flats)

    oct_out = [(math.cos(math.radians(22.5 + i * 45.0)) * R_out,
                math.sin(math.radians(22.5 + i * 45.0)) * R_out) for i in range(8)]
    oct_bot = [(x * 0.90, y * 0.90) for x, y in oct_out]
    oct_sub = [(x * 0.80, y * 0.80) for x, y in oct_out]

    # 1. Heavy Chamfered Octagonal Steel Deck Chassis (Z = -1.35..0.0)
    b.tapered_prism(oct_bot, oct_out, -1.35, -0.02, mat="mk_gunmetal", bucket="macro_heavy")
    b.tapered_prism(oct_sub, oct_bot, -2.55, -1.35, mat="mk_steel_frame", bucket="heavy")

    # Crisp 0..1 planar-UV octagonal landing deck surface bound to `sh3_pad_surface` (octagonal reticle, PAD 01, ZERO 'H'!)
    b.pad_octagon_deck((0.0, 0.0, 0.012), R_deck, mat="sh3_pad_surface", uv_span=R_deck * 2.02)

    # Central recessed octagonal thruster exhaust grate pit (subtle flush ring & grate bars)
    b.ring((0.0, 0.0, 0.025), 2.55, 2.25, 0.05, "mk_gunmetal", segs=8, bucket="mech", rot=(0.0, 0.0, math.pi / 8.0))
    b.perforated_grate((0.0, 0.0, 0.022), 3.1, 3.1, thick=0.04, cell_x=0.28, cell_y=0.28, bar_t=0.025, mat="mk_grate")

    # 2. Octagonal Perimeter Armored Bumpers, Angled Hydraulic Blast Deflectors & Crimson/Amber Safety Bollards!
    for i in range(8):
        a = math.radians(i * 45.0)
        ca, sa = math.cos(a), math.sin(a)
        edge_r = R_out * math.cos(math.radians(22.5))
        ex, ey = ca * (edge_r - 0.35), sa * (edge_r - 0.35)
        yaw = a - math.pi * 0.5

        b.push_xform(Matrix.Translation(Vector((ex, ey, 0.0))) @ Matrix.Rotation(yaw, 4, "Z"))
        # Armored perimeter deck bumper curb with hazard stripe & bolts
        b.chamfer_box((0.0, 0.18, 0.16), (8.4, 0.92, 0.34), cut=0.08, mat="mk_steel_frame", bucket="heavy")
        b.box((0.0, -0.29, 0.16), (6.4, 0.06, 0.14), "mk_hazard_yellow", bucket="mech")
        b.bolt_row((-3.6, 0.18, 0.34), (3.6, 0.18, 0.34), 8, radius=0.04, height=0.028, mat="mk_chrome")

        # Keep rear cliff access edge (i==2) & SW/W mechanic overlook & canyon-drop edges (i==6, 7) open!
        if i not in (2, 6, 7):
            # Angled riveted starship exhaust blast-deflector shield + twin chrome hydraulic strut jacks!
            b.chamfer_box((0.0, 0.55, 0.92), (5.6, 0.22, 1.48), cut=0.06,
                          mat="mk_armor_hull" if i % 2 == 0 else "mkf_corrugated_rust",
                          bucket="plate", rot=(math.radians(-26), 0.0, 0.0))
            b.louver_slats((0.0, 0.44, 0.92), width=4.8, height=1.05, depth=0.14, count=6, angle_deg=32.0,
                           mat="mk_gunmetal", rot=(math.radians(-26), 0.0, 0.0))
            for sx in (-2.0, 0.0, 2.0):
                b.tube((sx, 0.35, 0.24), (sx, 0.85, 1.42), 0.075, "mk_gunmetal", segs=12, bucket="smooth")
                b.tube((sx, 0.58, 0.22), (sx, 0.95, 1.05), 0.045, "mk_chrome", segs=12, bucket="smooth")
                b.clevis_yoke((sx, 0.58, 0.20), width=0.22, depth=0.22, pin_r=0.036, mat="mk_steel_frame")

        # Twin perimeter approach-strobe safety bollards on every octagonal edge!
        for bx in (-3.6, 3.6):
            b.chamfer_box((bx, 0.35, 0.48), (0.44, 0.44, 0.92), cut=0.06, mat="mk_gunmetal", bucket="mech")
            b.cylinder((bx, 0.35, 1.06), 0.14, 0.22, "mk_emissive_red" if i % 2 == 0 else "mk_emissive_amber",
                       segs=14, bucket="raw")
            b.ring((bx, 0.35, 1.18), 0.18, 0.10, 0.06, "mk_chrome", segs=14, bucket="fine")
        b.pop_xform()

    # 3. Deep Under-Deck Cantilevered Warren Truss Subframe + 4 Monumental Diagonal Cliff-Anchor Knee Struts!
    # Rear cliff-anchor abutment bulkhead wall at Y = +12.2m descending to Z = -11.5m
    b.chamfer_box((0.0, 12.2, -5.8), (22.5, 2.8, 11.6), cut=0.25, mat="mkf_sandstone", bucket="macro_heavy")
    b.chamfer_box((0.0, 10.6, -5.6), (20.4, 0.85, 10.8), cut=0.14, mat="mk_concrete", bucket="heavy")

    # Longitudinal under-deck Warren truss box girders running front-to-back (Y = -10.5 -> +11.0 at Z = -2.8m)
    for gx in (-7.2, -2.4, +2.4, +7.2):
        b.warren_truss_span((gx, -9.8, -2.8), (gx, 10.8, -2.8), height=1.8, width=1.1, bays=8,
                            chord_r=0.11, diag_r=0.065, mat="mk_steel_frame", gusset_mat="mk_gunmetal")
    # Transverse under-deck cross Warren girders
    for gy in (-6.5, 0.0, 6.5):
        b.warren_truss_span((-9.6, gy, -2.8), (9.6, gy, -2.8), height=1.7, width=1.0, bays=7,
                            chord_r=0.10, diag_r=0.06, mat="mk_gunmetal", gusset_mat="mk_steel_frame")

    # 4 Monumental Raked Diagonal Box-Girder Knee Struts plunging from forward deck (-Y) back to cliff abutment (+Y, Z=-10.6)!
    for kx in (-7.2, -2.4, +2.4, +7.2):
        p_deck = (kx, -7.8, -2.9)
        p_cliff = (kx, 10.5, -10.6)
        b.warren_truss_span(p_deck, p_cliff, height=1.35, width=0.95, bays=7,
                            chord_r=0.13, diag_r=0.072, mat="mk_steel_frame", gusset_mat="mk_gunmetal")
        # Heavy forged bolted steel anchor shoes at cliff base & deck soffit
        b.chamfer_box((kx, 10.4, -10.6), (1.8, 2.2, 2.0), cut=0.14, mat="mk_gunmetal", bucket="heavy")
        b.bolt_row((kx - 0.65, 9.25, -11.3), (kx - 0.65, 9.25, -9.9), 4,
                   rot=(math.pi * 0.5, 0.0, 0.0), radius=0.055, mat="mk_chrome")
        b.bolt_row((kx + 0.65, 9.25, -11.3), (kx + 0.65, 9.25, -9.9), 4,
                   rot=(math.pi * 0.5, 0.0, 0.0), radius=0.055, mat="mk_chrome")
        # Secondary mid-span knee strut
        b.ibeam((kx, 1.5, -2.9), (kx, 10.4, -7.4), depth=0.65, flange_w=0.48, web_t=0.09, flange_t=0.09,
                mat="mk_gunmetal", bucket="mech")

    # 4. Underslung Pressurized Salvage Fuel Tanks, Flanged Pipe Manifolds & Under-Deck Floodlights!
    for tx in (-4.8, 4.8):
        b.cylinder((tx, 3.5, -4.4), 1.15, 7.6, "mk_armor_hull", segs=22, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        b.sphere((tx, -0.3, -4.4), 1.15, "mk_accent_paint", u_segs=20, v_segs=12, bucket="smooth")
        b.sphere((tx, 7.3, -4.4), 1.15, "mk_accent_paint", u_segs=20, v_segs=12, bucket="smooth")
        for ry in (0.6, 2.5, 4.5, 6.4):
            b.ring((tx, ry, -4.4), 1.22, 1.14, 0.16, "mk_gunmetal", segs=22, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
        b.tube((tx, -1.6, -4.4), (tx, -8.5, -3.5), 0.16, "mkf_brass_copper", segs=12, bucket="smooth")
        b.flange_joint((tx, -4.8, -3.98), (math.pi * 0.5, 0.0, 0.0), 0.16, mat="mk_gunmetal", bolt_count=6)

    # Under-deck warm navigation beacon strips along the cantilevered prow
    b.box((0.0, -12.3, -0.75), (7.6, 0.16, 0.18), "mk_emissive_amber", bucket="raw")
    b.atlas_quad((0.0, -12.42, -0.68), 3.6, 1.05, atlas="signage", region="mag_lock_deck", facing="-Y")

    # 5. Wave 6A Tier-3 Frontier Salvage Pad Detailing (Landing surface R <= 11.5m stays 100% clear & flush!)
    pal = SH3_TIER3_PALETTE
    # Recessed ship mooring tie-down D-rings & caged beacons along outer octagonal curb
    for i in range(8):
        a = math.radians(i * 45.0)
        ca, sa = math.cos(a), math.sin(a)
        edge_r = R_out * math.cos(math.radians(22.5))
        ex, ey = ca * (edge_r - 0.55), sa * (edge_r - 0.55)
        yaw = a - math.pi * 0.5
        t3.add_tie_down_d_ring_recess(
            b, (ex, ey, 0.33), size=0.44, depth=0.06, ring_r=0.13, rot=(0.0, 0.0, yaw),
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="brass", hazard_mat="hazard", palette=pal,
        )
        if i not in (2, 6, 7):
            # Telescoping hydraulic blast-deflector rams & louvered exhaust vent baffles
            b.push_xform(Matrix.Translation(Vector((ca * (edge_r - 0.35), sa * (edge_r - 0.35), 0.0))) @ Matrix.Rotation(yaw, 4, "Z"))
            t3.add_telescoping_hydraulic_piston(
                b, (-1.15, 0.42, 0.24), (-1.15, 0.84, 1.28), barrel_r=0.075, extend_frac=0.58, stages=2,
                barrel_mat="gunmetal", collar_mat="accent", rod_mat="brass", seal_mat="dark", palette=pal,
            )
            t3.add_telescoping_hydraulic_piston(
                b, (1.15, 0.42, 0.24), (1.15, 0.84, 1.28), barrel_r=0.075, extend_frac=0.58, stages=2,
                barrel_mat="gunmetal", collar_mat="accent", rod_mat="brass", seal_mat="dark", palette=pal,
            )
            t3.add_angled_louver_vent_grille(
                b, (0.0, 0.34, 0.92), width=2.4, height=0.68, depth=0.10, blade_count=5, angle_deg=28.0,
                rot=(math.radians(-26.0), 0.0, 0.0), frame_mat="gunmetal", blade_mat="hull",
                plenum_mat="dark", bolt_mat="brass", palette=pal,
            )
            t3.add_fresnel_strobe_beacon(
                b, (-3.6, 0.35, 1.05), radius=0.14, height=0.30, guard_posts=4,
                base_mat="gunmetal", cage_mat="frame", reflector_mat="brass",
                emitter_mat="emi_red" if i % 2 == 0 else "emi_amber", palette=pal,
            )
            b.pop_xform()
    # Flush grated exhaust trench collar around center pad sump (Z = 0.015m)
    t3.add_grated_trench_frame(
        b, (0.0, 0.0, 0.015), length=3.2, width=1.15, depth=0.06, bar_pitch=0.16,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="brass", palette=pal,
    )
    # Under-deck fuel tank flanged manifolds, rotary shutoff valves, braided hoses & cliff anchor flanges
    for tx in (-4.8, 4.8):
        t3.add_flanged_pipe_elbow_manifold(
            b, (tx, -1.55, -4.40), pipe_r=0.15, bend_r=0.36, angle_deg=90.0, bolt_count=6,
            pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
        )
        t3.add_rotary_handwheel_valve(
            b, (tx, -3.4, -4.10), radius=0.26, spokes=4, stem_h=0.22,
            wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
        )
        t3.add_braided_hose_loom(
            b, (tx, -0.5, -5.5), (tx * 0.75, -3.5, -5.8), (tx * 0.65, -6.5, -5.0), (tx, -8.2, -3.6),
            radius=0.048, strands=3, segs=16, ring_segs=8, n_clamps=3,
            hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
        )
    for kx in (-7.2, 7.2):
        t3.add_machined_anchor_flange(
            b, (kx, 9.28, -10.6), outer_r=0.68, inner_r=0.28, height=0.26, bolt_count=8, gusset_count=4,
            rot=(math.pi * 0.5, 0.0, 0.0), mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
        )
        t3.add_cable_gland_junction_box(
            b, (kx, 9.95, -5.2), width=0.62, height=0.78, depth=0.22, glands_bottom=3, glands_side=2,
            box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_amber", palette=pal,
        )


# ===========================================================================
# MODULE 3: `sh3_windcatcher_adobe_tower_16m`
# Continuous 16m tall tapered 3-storey battered adobe + steel exo-rib wind-catcher tower
# ===========================================================================
def build_sh3_windcatcher_adobe_tower_16m(b: ShantyV3Builder) -> None:
    """Continuous sweeping 16.8m tall battered desert-adobe + riveted steel exo-ribbed wind-catcher tower."""
    # 1. Continuous Organic Battered Adobe Shaft via Smooth Loft (Z = -2.0m foundation -> Z = 14.2m cowl!)
    # ZERO stacked pancake boxes — one graceful sweeping tapered silhouette!
    z_levels = [
        (-2.0, 4.65), (0.0, 4.35), (2.2, 4.02), (4.6, 3.68),
        (7.2, 3.36), (9.8, 3.04), (12.2, 2.74), (13.6, 2.66), (14.4, 2.95),
    ]
    n_sides = 8
    rings: list[list[Vector]] = []
    for zi, (z, r) in enumerate(z_levels):
        ring: list[Vector] = []
        for s in range(n_sides):
            a = math.radians(22.5 + s * 45.0)
            wob = 0.04 * math.sin(zi * 1.3 + s * 1.1)
            rr = r + wob
            ring.append(Vector((math.cos(a) * rr, math.sin(a) * rr, z)))
        rings.append(ring)
    b.loft_rings(rings, mat="mkf_adobe_plaster", bucket="subd1", cap_start=True, cap_end=True)

    # Cyclopean hand-dressed sandstone battered foundation plinth (Z = -2.2..+1.35m)
    oct_p0 = [(math.cos(math.radians(22.5 + i * 45.0)) * 5.05,
               math.sin(math.radians(22.5 + i * 45.0)) * 5.05) for i in range(8)]
    oct_p1 = [(math.cos(math.radians(22.5 + i * 45.0)) * 4.45,
               math.sin(math.radians(22.5 + i * 45.0)) * 4.45) for i in range(8)]
    b.tapered_prism(oct_p0, oct_p1, -2.2, 1.35, mat="mkf_sandstone", bucket="macro_heavy")

    # 2. Four Continuous Sweeping Tapered Salvaged-Steel Exo-Rib Buttresses Climbing Full 14.5m!
    for ci in range(4):
        ang = math.radians(45.0 + ci * 90.0)
        ca, sa = math.cos(ang), math.sin(ang)
        p_bot = (ca * 4.55, sa * 4.55, 0.2)
        p_mid = (ca * 3.55, sa * 3.55, 7.2)
        p_top = (ca * 2.86, sa * 2.86, 14.3)
        b.ibeam(p_bot, p_mid, depth=0.62, flange_w=0.46, web_t=0.08, flange_t=0.08, mat="mk_gunmetal", bucket="macro_sweep", roll_deg=math.degrees(ang))
        b.ibeam(p_mid, p_top, depth=0.52, flange_w=0.40, web_t=0.07, flange_t=0.07, mat="mk_steel_frame", bucket="macro_sweep", roll_deg=math.degrees(ang))
        # Bolted foot shoe & diagonal ankle brace
        b.chamfer_box((ca * 4.75, sa * 4.75, 0.65), (0.85, 0.85, 1.3), cut=0.10, mat="mk_gunmetal", bucket="heavy", rot=(0.0, 0.0, ang))
        b.tube((ca * 4.95, sa * 4.95, 0.5), (ca * 3.95, sa * 3.95, 3.8), 0.09, "mk_steel_frame", segs=10, bucket="smooth")

    # 3 Heavy Riveted Steel Tension Collar Rings cinching the tapered adobe body at Z = 4.4, 8.6, 12.6m!
    for cz, cr in ((4.4, 3.74), (8.6, 3.22), (12.6, 2.76)):
        b.ring((0.0, 0.0, cz), cr + 0.24, cr - 0.14, 0.42, "mk_gunmetal", segs=8, bucket="mech", rot=(0.0, 0.0, math.pi / 8.0))
        b.ring((0.0, 0.0, cz), cr + 0.28, cr + 0.20, 0.16, "mk_accent_paint", segs=8, bucket="fine", rot=(0.0, 0.0, math.pi / 8.0))
        for bi in range(8):
            ba = math.radians(bi * 45.0)
            b.hex_bolt((math.cos(ba) * (cr + 0.26), math.sin(ba) * (cr + 0.26), cz),
                       rot=(math.pi * 0.5, 0.0, ba + math.pi * 0.5), radius=0.045, height=0.035, mat="mk_chrome")

    # 3. Recessed Shuttered Warm-Lit Adobe Windows & Cantilevered Salvaged Juliet Balconies!
    for fi in range(4):
        yaw = fi * math.pi * 0.5
        b.push_xform(Matrix.Rotation(yaw, 4, "Z"))
        # Storey 1 (Z = 2.6), Storey 2 (Z = 6.6), Storey 3 (Z = 10.6) recessed arched-hood windows
        for wz, r_wall, w_w, w_h in ((2.6, 3.68, 1.75, 1.85), (6.6, 3.16, 1.55, 1.65), (10.6, 2.68, 1.35, 1.45)):
            # Deep chamfered metal window surround & sloped desert sun-hood
            b.chamfer_box((0.0, -r_wall, wz), (w_w + 0.42, 0.54, w_h + 0.36), cut=0.08, mat="mk_gunmetal", bucket="plate", axis="Y")
            b.chamfer_box((0.0, -r_wall - 0.32, wz + w_h * 0.5 + 0.18), (w_w + 0.62, 0.72, 0.14), cut=0.03,
                          mat="mkf_corrugated_rust", bucket="mech", rot=(math.radians(18), 0.0, 0.0))
            # Inhabited warm amber glowing window glass pane + mullion crossbars proud of recessed frame!
            wmat = "sh3_window_lit_warm" if (fi + int(wz)) % 3 != 0 else "sh3_window_lit_cyan"
            b.box((0.0, -r_wall - 0.28, wz), (w_w - 0.08, 0.06, w_h - 0.08), wmat, bucket="raw")
            b.box((0.0, -r_wall - 0.32, wz), (0.09, 0.08, w_h), "mk_gunmetal", bucket="fine")
            b.box((0.0, -r_wall - 0.32, wz + 0.15), (w_w, 0.08, 0.09), "mk_gunmetal", bucket="fine")
            # Exterior angled louvered storm shutters flanking each window
            for sx in (-1.0, 1.0):
                b.box((sx * (w_w * 0.5 + 0.26), -r_wall - 0.22, wz), (0.36, 0.08, w_h), "mk_accent_blue" if fi % 2 else "mk_accent_paint",
                      bucket="mech", rot=(0.0, 0.0, sx * 0.25))

        # Cantilevered Salvaged Steel-and-Timber Juliet Balcony on alternate storeys (Z = 5.4 or 9.4)!
        if fi in (0, 2):
            bz, br = (5.45, 3.40) if fi == 0 else (9.45, 2.90)
            b.chamfer_box((0.0, -br - 0.65, bz), (3.4, 1.35, 0.16), cut=0.04, mat="mk_steel_frame", bucket="mech")
            b.perforated_grate((0.0, -br - 0.65, bz + 0.10), 3.1, 1.12, thick=0.04, cell_x=0.22, cell_y=0.22, mat="mk_grate")
            # Knee brackets + stanchion cable rail
            for sx in (-1.35, 0.0, 1.35):
                b.beam((sx, -br + 0.1, bz - 1.15), (sx, -br - 1.18, bz - 0.06), 0.12, 0.16, "mk_gunmetal", bucket="mech")
                b.tube((sx, -br - 1.24, bz + 0.08), (sx, -br - 1.24, bz + 1.05), 0.032, "mk_steel_frame", segs=10, bucket="smooth")
            for rz in (0.42, 0.74, 1.04):
                b.tube((-1.55, -br - 1.24, bz + rz), (1.55, -br - 1.24, bz + rz), 0.022 if rz < 1.0 else 0.036,
                       "mk_chrome" if rz < 1.0 else "mk_gunmetal", segs=8, bucket="smooth")
        b.pop_xform()

    # 4. External Copper Moisture-Condenser Pipe Riser & Helical Cooling Coil along +X flank!
    b.tube((3.95, 0.55, 0.0), (2.92, 0.55, 13.8), 0.14, "mkf_brass_copper", segs=14, bucket="smooth")
    b.tube((3.95, -0.55, 0.0), (2.92, -0.55, 13.8), 0.11, "mk_armor_hull", segs=14, bucket="smooth")
    for fz in (3.0, 6.2, 9.4, 12.2):
        r_at = 3.95 - (fz / 13.8) * 1.03
        b.flange_joint((r_at, 0.55, fz), (0.0, 0.0, 0.0), 0.14, mat="mk_gunmetal", bolt_count=6)
    b.helical_coil((3.62, 0.0, 4.2), 0.42, 3.6, 8.0, 0.036, steps_per_turn=16, ring_segs=8, mat="mkf_brass_copper")

    # 5. Sculpted Persian/Tatooine Hooded Multi-Vane Wind-Catcher Crown & Aviation Strobe (Z = 14.0..17.2m)!
    # Flared octagonal masonry cornice collar
    b.ring((0.0, 0.0, 14.35), 3.18, 2.15, 0.65, "mkf_adobe_plaster", segs=8, bucket="macro_heavy", rot=(0.0, 0.0, math.pi / 8.0))
    # 4 directional wind-scoop intake hoods with vertical aerodynamic guide vanes!
    for fi in range(4):
        b.push_xform(Matrix.Rotation(fi * math.pi * 0.5, 4, "Z"))
        b.chamfer_box((0.0, -2.05, 15.65), (2.35, 1.25, 2.15), cut=0.08, mat="mk_gunmetal", bucket="plate")
        b.louver_slats((0.0, -2.62, 15.60), width=1.95, height=1.65, depth=0.22, count=7, angle_deg=26.0, mat="mk_armor_hull")
        b.chamfer_box((0.0, -2.25, 16.78), (2.65, 1.75, 0.20), cut=0.05, mat="mkf_corrugated_rust", bucket="plate",
                      rot=(math.radians(-14), 0.0, 0.0))
        b.pop_xform()
    # Central moisture-condenser turbine dome + glowing warm wind-vane lantern + tall red aviation beacon mast!
    b.lathe(
        [(2.1, 14.6), (2.05, 16.2), (1.45, 16.9), (0.65, 17.25), (0.08, 17.35)],
        center=(0.0, 0.0, 0.0), segs=20, mat="mk_armor_hull", bucket="smooth", closed=False,
    )
    b.cylinder((0.0, 0.0, 17.4), 0.14, 2.2, "mk_steel_frame", segs=12, bucket="smooth", r_top=0.06)
    b.sphere((0.0, 0.0, 18.6), 0.18, "mk_emissive_red", u_segs=14, v_segs=10, bucket="raw")

    # 6. Wave 6A Tier-3 Mos Eisley / Tatooine Weathered Adobe & Vaporator Detail Pass
    pal = SH3_TIER3_PALETTE
    # Patched corrugated scrap-metal wall repairs, bolted splice plates & eroded shutter hardware on all 4 faces
    for fi in range(4):
        yaw = fi * math.pi * 0.5
        b.push_xform(Matrix.Rotation(yaw, 4, "Z"))
        # Patched corrugated sheet-metal plaster repair plate on lower battered shaft
        t3.add_corrugated_ribbed_sheet_panel(
            b, (1.45 if fi % 2 == 0 else -1.45, -3.88, 3.05), width=1.45, height=1.25, depth=0.06, ribs=6,
            rot=(math.radians(7.0), 0.0, 0.0), sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
        )
        # Battered AC/ventilation louver cages + shutter hinges & latches on ground & mid-storey windows
        t3.add_angled_louver_vent_grille(
            b, (0.0, -3.96, 2.60), width=1.62, height=0.58, depth=0.14, blade_count=5, angle_deg=30.0,
            frame_mat="gunmetal", blade_mat="hull", plenum_mat="dark", bolt_mat="brass", palette=pal,
        )
        t3.add_hinge_knuckle_pin(
            b, (-0.98, -3.92, 2.60), length=0.42, leaf_w=0.08, leaf_t=0.018, knuckle_r=0.022, knuckles=5,
            rot=(0.0, 0.0, 0.0), mat="gunmetal", pin_mat="brass", dark_mat="dark", palette=pal,
        )
        t3.add_compression_latch_handle(
            b, (0.98, -3.92, 2.60), width=0.14, height=0.22, depth=0.05,
            housing_mat="gunmetal", paddle_mat="accent", pin_mat="brass", palette=pal,
        )
        # Bolted tension-collar splice plates & parapet coping drip trim
        t3.add_recessed_hex_bolt_plate(
            b, (0.0, -3.46, 8.60), width=0.72, height=0.38, thick=0.036, cols=3, rows=2, bolt_r=0.018,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=pal,
        )
        t3.add_architectural_coping_drip_trim(
            b, (0.0, -2.85, 14.62), length=2.45, width=0.38, height=0.16, joints=3,
            coping_mat="concrete", trim_mat="ceramic", drip_mat="gunmetal", cleat_mat="brass", palette=pal,
        )
        if fi in (0, 2):
            bz, br = (5.45, 3.40) if fi == 0 else (9.45, 2.90)
            for sx in (-1.25, 1.25):
                t3.add_gusset_bracket_rib(
                    b, (sx, -br - 0.55, bz - 0.52), length=0.72, height=0.68, thick=0.045, flange_w=0.14,
                    rot=(0.0, 0.0, -math.pi * 0.5), mat="frame", flange_mat="gunmetal", bolt_mat="brass", palette=pal,
                )
            t3.add_awning_tension_strut_and_grommet(
                b, (-1.4, -br, bz + 2.35), (-1.4, -br - 1.05, bz + 1.85), strut_r=0.028, wire_r=0.012,
                mat="frame", hardware_mat="gunmetal", grommet_mat="brass", bracket_mat="dark", palette=pal,
            )
            t3.add_awning_tension_strut_and_grommet(
                b, (1.4, -br, bz + 2.35), (1.4, -br - 1.05, bz + 1.85), strut_r=0.028, wire_r=0.012,
                mat="frame", hardware_mat="gunmetal", grommet_mat="brass", bracket_mat="dark", palette=pal,
            )
        b.pop_xform()
    # External moisture-vaporator coolant manifolds, heatsink fin packs, valves, hoses & breaker box (+X flank)
    t3.add_cooling_fin_heatsink_block(
        b, (3.85, 0.0, 2.35), width=0.58, depth=0.92, height=1.15, fin_count=9,
        fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="frame", palette=pal,
    )
    t3.add_flanged_pipe_elbow_manifold(
        b, (3.92, 0.55, 1.45), pipe_r=0.13, bend_r=0.28, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (4.05, -0.55, 1.85), radius=0.20, spokes=4, stem_h=0.18, rot=(0.0, math.pi * 0.5, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (3.82, 0.55, 4.2), (4.15, 0.15, 5.8), (4.05, -0.25, 7.2), (3.55, -0.55, 8.6),
        radius=0.036, strands=3, segs=16, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (3.95, -1.25, 2.10), width=0.46, height=0.58, depth=0.18, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, math.pi * 0.5), box_mat="frame", lid_mat="gunmetal", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_amber", palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, (3.95, 1.35, 2.10), width=0.52, height=0.62, depth=0.14, cols=3, rows=2,
        rot=(0.0, 0.0, math.pi * 0.5), panel_mat="gunmetal", frame_mat="frame", lever_mat="brass",
        guard_mat="accent", led_mat="emi_amber", palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, (0.0, 0.0, 17.32), radius=0.24, height=0.44, guard_posts=4,
        base_mat="gunmetal", cage_mat="frame", reflector_mat="brass", emitter_mat="emi_red", palette=pal,
    )


# ===========================================================================
# MODULE 4: `sh3_salvage_derrick_crane_38m`
# Towering 38m angled lattice salvage jib crane w/ counterweight, cables & hook
# ===========================================================================
def build_sh3_salvage_derrick_crane_38m(b: ShantyV3Builder) -> None:
    """38.5m towering angled lattice salvage derrick crane with slewing cab, jib boom, cables & hook block."""
    # 1. Heavy Octagonal Concrete & Salvaged-Steel Base Pedestal Bastion (Z = -2.5..+4.8m)
    oct_b0 = [(math.cos(math.radians(22.5 + i * 45.0)) * 5.2, math.sin(math.radians(22.5 + i * 45.0)) * 5.2) for i in range(8)]
    oct_b1 = [(math.cos(math.radians(22.5 + i * 45.0)) * 3.8, math.sin(math.radians(22.5 + i * 45.0)) * 3.8) for i in range(8)]
    b.tapered_prism(oct_b0, oct_b1, -2.5, 4.4, mat="mk_concrete", bucket="macro_heavy")
    # 4 splayed steel outrigger anchor legs bolting the base into the canyon cliff!
    for i in range(4):
        a = math.radians(45.0 + i * 90.0)
        ca, sa = math.cos(a), math.sin(a)
        b.ibeam((ca * 5.6, sa * 5.6, -1.8), (ca * 3.4, sa * 3.4, 4.6), depth=0.68, flange_w=0.52,
                mat="mk_steel_frame", bucket="heavy", roll_deg=math.degrees(a))
        b.chamfer_box((ca * 5.7, sa * 5.7, -1.2), (1.5, 1.5, 1.6), cut=0.14, mat="mk_gunmetal", bucket="heavy", rot=(0.0, 0.0, a))

    # Machined Slewing Ring Turntable Gear & Hydraulic Drive Motors (Z = 4.4..5.4m)
    b.ring((0.0, 0.0, 4.75), 3.35, 2.35, 0.65, "mk_gunmetal", segs=32, bucket="mech")
    b.ring((0.0, 0.0, 5.15), 3.55, 3.10, 0.24, "mk_chrome", segs=32, bucket="fine")
    for gi in range(24):
        ga = gi * 2.0 * math.pi / 24
        b.box((math.cos(ga) * 3.45, math.sin(ga) * 3.45, 4.75), (0.18, 0.18, 0.56), "mk_steel_dark", bucket="fine", rot=(0.0, 0.0, ga))
    for mi in range(4):
        ma = mi * math.pi * 0.5
        b.cylinder((math.cos(ma) * 2.8, math.sin(ma) * 2.8, 5.45), 0.36, 0.85, "mk_accent_paint", segs=14, bucket="mech")

    # 2. Towering 24m Vertical 4-Chord Triangulated Lattice Mast (Z = 5.2..28.8m)!
    mast_z0, mast_z1 = 5.2, 28.8
    n_tiers = 10
    for iz in range(n_tiers):
        t0, t1 = iz / n_tiers, (iz + 1) / n_tiers
        z0 = mast_z0 + (mast_z1 - mast_z0) * t0
        z1 = mast_z0 + (mast_z1 - mast_z0) * t1
        w0 = 2.35 - 0.75 * t0
        w1 = 2.35 - 0.75 * t1
        c0 = [(-w0, -w0, z0), (w0, -w0, z0), (w0, w0, z0), (-w0, w0, z0)]
        c1 = [(-w1, -w1, z1), (w1, -w1, z1), (w1, w1, z1), (-w1, w1, z1)]
        for k in range(4):
            kn = (k + 1) % 4
            # Main corner chords (weathered industrial orange-ochre & gunmetal!)
            b.beam(c0[k], c1[k], 0.28, 0.28, "mk_accent_paint" if iz % 3 != 2 else "mk_steel_frame", bucket="mech")
            # Horizontal ledger & X-bracing diagonals on all 4 faces
            b.beam(c1[k], c1[kn], 0.16, 0.16, "mk_gunmetal", bucket="mech")
            b.tube(c0[k], c1[kn], 0.068, "mk_steel_frame", segs=8, bucket="smooth")
            b.tube(c0[kn], c1[k], 0.068, "mk_steel_frame", segs=8, bucket="smooth")
        # Internal service rest platform every 3 tiers
        if iz % 3 == 1:
            b.perforated_grate((0.0, 0.0, z1), w1 * 1.8, w1 * 1.8, thick=0.05, cell_x=0.32, cell_y=0.32, mat="mk_grate")

    # Vertical steel access ladder + safety hoops climbing inside the lattice mast!
    for lx in (-0.28, 0.28):
        b.tube((lx, 0.85, mast_z0), (lx, 0.85, mast_z1 - 1.0), 0.032, "mk_gunmetal", segs=8, bucket="smooth")
    for rz in range(int(mast_z0) + 1, int(mast_z1), 1):
        b.tube((-0.28, 0.85, float(rz)), (0.28, 0.85, float(rz)), 0.022, "mk_chrome", segs=8, bucket="smooth")
        if rz % 2 == 0:
            b.ring((0.0, 0.45, float(rz)), 0.52, 0.47, 0.05, "mk_steel_frame", segs=14, bucket="fine")

    # 3. Armored Operator Control Cab Cantilevered on Side of Mast (Z = 16.0..19.5m, facing -Y!)
    cab_c = (2.75, -1.15, 17.6)
    b.chamfer_box(cab_c, (2.6, 3.2, 2.9), cut=0.18, mat="mk_armor_hull", bucket="plate")
    b.chamfer_box((cab_c[0], cab_c[1] - 1.55, cab_c[2] + 0.1), (2.2, 0.25, 1.75), cut=0.08, mat="mk_gunmetal", bucket="mech")
    b.box((cab_c[0], cab_c[1] - 1.66, cab_c[2] + 0.1), (1.95, 0.06, 1.48), "sh3_window_lit_warm", bucket="raw")
    b.box((cab_c[0] + 1.32, cab_c[1] - 0.1, cab_c[2] + 0.1), (0.06, 2.0, 1.40), "sh3_window_lit_warm", bucket="raw")
    # Support truss bracket under cab + exterior cab floodlights
    b.beam((1.6, -0.8, 14.5), (3.4, -1.2, 16.2), 0.22, 0.22, "mk_gunmetal", bucket="mech")
    b.beam((1.6, 0.8, 14.5), (3.4, 0.2, 16.2), 0.22, 0.22, "mk_gunmetal", bucket="mech")
    b.box((cab_c[0], cab_c[1] - 1.65, cab_c[2] + 1.35), (1.8, 0.25, 0.22), "mk_emissive_warm", bucket="raw")

    # 4. Towering A-Frame Apex Crown (Z = 28.8..34.2m) + 32m Angled Lattice Salvage Jib Boom reaching to (-Y 24m, Z = 38.5m)!
    apex_pt = Vector((0.0, 0.5, 34.4))
    for sx in (-1.55, 1.55):
        for sy in (-1.55, 1.55):
            b.beam((sx, sy, mast_z1), (sx * 0.28, apex_pt.y, apex_pt.z), 0.26, 0.26, "mk_gunmetal", bucket="mech")
    b.cylinder(tuple(apex_pt), 0.42, 1.4, "mk_accent_paint", segs=16, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.sphere((0.0, apex_pt.y, apex_pt.z + 1.15), 0.24, "mk_emissive_red", u_segs=14, v_segs=10, bucket="raw")

    # Forward Angled Lattice Jib Boom: heel at (0, -1.6, 27.6) -> tip at (0, -24.5, 38.2)!
    jib_heel = Vector((0.0, -1.6, 27.6))
    jib_tip = Vector((0.0, -24.5, 38.2))
    b.warren_truss_span(tuple(jib_heel), tuple(jib_tip), height=2.1, width=1.9, bays=11,
                        chord_r=0.14, diag_r=0.075, mat="mk_accent_paint", gusset_mat="mk_gunmetal")
    # Twin jib-tip spoked crown sheaves + warning strobe!
    for sx in (-0.52, 0.52):
        b.ring((sx, jib_tip.y, jib_tip.z - 0.55), 0.72, 0.22, 0.18, "mk_gunmetal", segs=22, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((sx, jib_tip.y, jib_tip.z - 0.55), 0.78, 0.68, 0.24, "mk_chrome", segs=22, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    b.sphere((0.0, jib_tip.y - 0.6, jib_tip.z + 1.25), 0.22, "mk_emissive_red", u_segs=14, v_segs=10, bucket="raw")

    # 5. Rear Counterweight Truss Arm (+Y 12.5m) w/ Concrete Ballast Slabs & Twin Winch Drums!
    cw_end = Vector((0.0, 12.6, 27.6))
    b.warren_truss_span((0.0, 1.5, 27.6), tuple(cw_end), height=1.95, width=2.2, bays=5,
                        chord_r=0.13, diag_r=0.07, mat="mk_steel_frame", gusset_mat="mk_gunmetal")
    # Concrete counterweight ballast block stack
    for bi in range(4):
        b.chamfer_box((0.0, 9.2 + bi * 0.95, 27.4), (3.4, 0.82, 2.8), cut=0.09, mat="mk_concrete", bucket="heavy")
    # Machinery housing + twin winch drums wound with helical steel cable!
    b.chamfer_box((0.0, 4.6, 28.8), (2.8, 3.6, 2.2), cut=0.14, mat="mk_armor_hull", bucket="plate")
    b.cylinder((0.0, 4.4, 29.0), 0.72, 2.0, "mk_gunmetal", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.helical_coil((0.0, 4.4, 29.0), 0.76, 1.85, 11.0, 0.042, steps_per_turn=16, ring_segs=6, mat="mk_chrome",
                   rot=(0.0, math.pi * 0.5, 0.0))

    # Taut guy-wire pendant cables from apex -> jib tip & apex -> counterweight end!
    for sx in (-0.65, 0.65):
        b.tube((sx * 0.5, apex_pt.y, apex_pt.z), (sx, jib_tip.y + 0.6, jib_tip.z + 0.7), 0.045, "mk_chrome", segs=8, bucket="smooth")
        b.tube((sx * 0.5, apex_pt.y, apex_pt.z), (sx, cw_end.y - 0.5, cw_end.z + 0.8), 0.048, "mk_chrome", segs=8, bucket="smooth")

    # 6. Twin Vertical Steel Hoist Cables & Heavy Forged Double-Sheave Salvage Hook Assembly (hanging at Z = 19.0m)!
    hook_z = 19.2
    for sx in (-0.52, 0.52):
        b.tube((sx, jib_tip.y, jib_tip.z - 0.55), (sx, jib_tip.y, hook_z + 1.25), 0.036, "mk_chrome", segs=8, bucket="smooth")
        b.tube((sx * 0.65, jib_tip.y, jib_tip.z - 0.55), (sx * 0.65, jib_tip.y, hook_z + 1.25), 0.036, "mk_chrome", segs=8, bucket="smooth")
    # Heavy hazard-yellow armored hook block housing + twin sheave cheeks + forged curved crane hook!
    b.chamfer_box((0.0, jib_tip.y, hook_z + 0.75), (1.45, 0.68, 1.48), cut=0.12, mat="mk_hazard_yellow", bucket="heavy")
    b.box((0.0, jib_tip.y - 0.36, hook_z + 0.75), (1.15, 0.06, 0.28), "mk_steel_dark", bucket="mech")
    b.cylinder((0.0, jib_tip.y, hook_z - 0.25), 0.16, 0.65, "mk_gunmetal", segs=14, bucket="smooth")
    # Forged curved steel hook sweep
    hook_pts = [
        Vector((0.0, jib_tip.y, hook_z - 0.55)),
        Vector((0.0, jib_tip.y - 0.12, hook_z - 0.95)),
        Vector((0.0, jib_tip.y - 0.52, hook_z - 1.25)),
        Vector((0.0, jib_tip.y - 0.92, hook_z - 1.08)),
        Vector((0.0, jib_tip.y - 0.98, hook_z - 0.68)),
    ]
    b.sweep_polyline(hook_pts, radius=0.13, ring_segs=12, mat="mk_gunmetal", bucket="smooth")
    # Under-boom high-power salvage floodlight pods illuminating the landing deck below
    for ty in (0.32, 0.66):
        lp = jib_heel.lerp(jib_tip, ty)
        b.chamfer_box((0.0, lp.y, lp.z - 1.22), (1.5, 0.52, 0.34), cut=0.05, mat="mk_gunmetal", bucket="mech")
        b.box((0.0, lp.y, lp.z - 1.40), (1.28, 0.36, 0.06), "mk_emissive_warm", bucket="raw")

    # 7. Wave 6A Tier-3 Industrial Salvage Derrick Mechanical & Fastener Detail Pass
    pal = SH3_TIER3_PALETTE
    # Outrigger anchor flanges, gussets & pedestal switchgear
    for i in range(4):
        a = math.radians(45.0 + i * 90.0)
        ca, sa = math.cos(a), math.sin(a)
        t3.add_machined_anchor_flange(
            b, (ca * 4.35, sa * 4.35, 0.15), outer_r=0.58, inner_r=0.24, height=0.24, bolt_count=8, gusset_count=4,
            mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
        )
        t3.add_gusset_bracket_rib(
            b, (ca * 3.45, sa * 3.45, 3.85), length=0.82, height=0.75, thick=0.055, flange_w=0.16,
            rot=(0.0, 0.0, a), mat="frame", flange_mat="gunmetal", bolt_mat="brass", palette=pal,
        )
    t3.add_industrial_toggle_breaker_panel(
        b, (0.0, -4.15, 2.15), width=0.72, height=0.85, depth=0.18, cols=4, rows=2,
        panel_mat="gunmetal", frame_mat="frame", lever_mat="brass", guard_mat="accent", led_mat="emi_amber", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (1.15, -4.05, 2.15), width=0.54, height=0.66, depth=0.20, glands_bottom=4, glands_side=2,
        box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_amber", palette=pal,
    )
    # Slewing hydraulic luffing rams & braided hydraulic cable looms up to cab and winch housing
    for sx in (-1.35, 1.35):
        t3.add_telescoping_hydraulic_piston(
            b, (sx, -1.65, 23.2), (sx * 0.72, -6.4, 29.8), barrel_r=0.14, extend_frac=0.55, stages=2,
            barrel_mat="gunmetal", collar_mat="accent", rod_mat="brass", seal_mat="dark", palette=pal,
        )
    t3.add_braided_hose_loom(
        b, (1.6, -0.5, 16.4), (2.4, -0.8, 17.2), (2.2, 0.2, 22.0), (1.3, 3.2, 28.2),
        radius=0.048, strands=3, segs=18, ring_segs=8, n_clamps=4,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    # Machinery housing radiator heatsink, exhaust louvers, bolted splice plates & rivet strips
    t3.add_cooling_fin_heatsink_block(
        b, (1.42, 4.6, 28.8), width=0.45, depth=1.65, height=1.25, fin_count=10,
        fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="frame", palette=pal,
    )
    t3.add_angled_louver_vent_grille(
        b, (-1.42, 4.6, 28.8), width=1.85, height=1.15, depth=0.14, blade_count=6, angle_deg=26.0,
        rot=(0.0, 0.0, -math.pi * 0.5), frame_mat="gunmetal", blade_mat="hull", plenum_mat="dark",
        bolt_mat="brass", palette=pal,
    )
    t3.add_recessed_hex_bolt_plate(
        b, (cab_c[0], cab_c[1] + 1.62, cab_c[2]), width=1.15, height=0.88, thick=0.045, cols=3, rows=2, bolt_r=0.022,
        rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=pal,
    )
    t3.add_rivet_seam_strip(
        b, (cab_c[0] - 1.25, cab_c[1] - 1.58, cab_c[2] - 1.25), (cab_c[0] + 1.25, cab_c[1] - 1.58, cab_c[2] - 1.25),
        width=0.14, thick=0.03, pitch=0.26, rivet_r=0.016, up=(0.0, -1.0, 0.0),
        strip_mat="frame", groove_mat="dark", rivet_mat="brass", palette=pal,
    )
    # Caged Fresnel aviation warning beacons at mast apex and jib crown
    t3.add_fresnel_strobe_beacon(
        b, (0.0, apex_pt.y, apex_pt.z + 0.68), radius=0.22, height=0.46, guard_posts=4,
        base_mat="gunmetal", cage_mat="frame", reflector_mat="brass", emitter_mat="emi_red", palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, (0.0, jib_tip.y - 0.35, jib_tip.z + 0.85), radius=0.20, height=0.42, guard_posts=4,
        base_mat="gunmetal", cage_mat="frame", reflector_mat="brass", emitter_mat="emi_red", palette=pal,
    )


# ===========================================================================
# MODULE 5: `sh3_cliff_terrace_bazaar_16m`
# Stepped 2-storey cliffside market arcade w/ battered adobe piers, balcony & canopy
# ===========================================================================
def build_sh3_cliff_terrace_bazaar_16m(b: ShantyV3Builder) -> None:
    """16m wide x 10m deep x 9.6m tall stepped 2-storey cliffside adobe-steel market arcade (faces -Y)."""
    # 1. Deep Cyclopean Sandstone Cliff Foundation Skirt (Z = -2.6..0.0m) + Ground Promenade Deck
    b.tapered_prism(
        [(-8.6, -5.6), (8.6, -5.6), (8.6, 5.4), (-8.6, 5.4)],
        [(-8.1, -5.1), (8.1, -5.1), (8.1, 5.1), (-8.1, 5.1)],
        -2.6, 0.06, mat="mkf_sandstone", bucket="macro_heavy",
    )

    # 2. Ground Storey (Z = 0.0..4.2m): 4 Tapered Battered Adobe Buttress Piers framing 3 Shaded Shop Bays!
    # Rear solid battered adobe & masonry building mass (Y = -2.2..+4.8)
    b.tapered_prism(
        [(-7.9, -2.2), (7.9, -2.2), (7.9, 4.9), (-7.9, 4.9)],
        [(-7.5, -1.6), (7.5, -1.6), (7.5, 4.6), (-7.5, 4.6)],
        0.0, 4.25, mat="mkf_adobe_plaster", bucket="macro_heavy",
    )
    for px in (-7.4, -2.5, 2.5, 7.4):
        # Tapered adobe arcade pier projecting out to Y = -4.65m
        b.tapered_prism(
            [(px - 0.72, -4.65), (px + 0.72, -4.65), (px + 0.78, -2.0), (px - 0.78, -2.0)],
            [(px - 0.50, -4.15), (px + 0.50, -4.15), (px + 0.60, -1.8), (px - 0.60, -1.8)],
            0.0, 4.25, mat="mkf_adobe_plaster", bucket="subd1",
        )
        # Riveted salvaged steel corner armor plates & wall lantern on each pier!
        b.chamfer_box((px, -4.42, 1.35), (0.92, 0.24, 2.2), cut=0.05, mat="mk_gunmetal", bucket="plate")
        b.bolt_row((px - 0.36, -4.55, 0.55), (px - 0.36, -4.55, 2.15), 4, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.025, mat="mk_chrome")
        b.bolt_row((px + 0.36, -4.55, 0.55), (px + 0.36, -4.55, 2.15), 4, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.025, mat="mk_chrome")
        # Hanging brass warm bazaar lantern on pier face
        b.tube((px, -4.25, 3.15), (px, -4.85, 3.15), 0.03, "mk_gunmetal", segs=8, bucket="smooth")
        b.cylinder((px, -4.85, 2.86), 0.13, 0.34, "mk_emissive_amber", segs=12, bucket="raw")
        b.lathe([(0.03, 0.10), (0.22, 0.0)], center=(px, -4.85, 3.04), segs=14, mat="mkf_brass_copper", bucket="smooth", closed=False)

    # Heavy riveted steel I-beam arcade lintel spanning all 3 ground bays + recessed shop counters & glowing shop interiors!
    b.ibeam((-7.8, -4.1, 4.05), (7.8, -4.1, 4.05), depth=0.42, flange_w=0.38, mat="mk_steel_frame", bucket="mech")
    for bi, bx in enumerate((-4.95, 0.0, 4.95)):
        # Recessed shop shutter frame & warm-lit shop interior window
        b.chamfer_box((bx, -2.18, 2.05), (3.85, 0.38, 3.45), cut=0.08, mat="mk_gunmetal", bucket="plate", axis="Y")
        b.box((bx, -2.35, 1.95), (3.45, 0.08, 2.95), "sh3_window_lit_warm" if bi != 1 else "sh3_window_lit_cyan", bucket="raw")
        # Partially rolled-up corrugated security shutter hood at top of shop opening
        b.corrugated_sheet(3.48, 0.95, wave_amp=0.024, wave_pitch=0.14, center=(bx, -2.42, 3.05),
                           mat="mkf_corrugated_rust" if bi % 2 == 0 else "mk_armor_hull")
        # Weathered timber & riveted steel shop vendor counter projecting into shaded arcade
        b.chamfer_box((bx, -3.15, 0.52), (3.45, 0.82, 1.04), cut=0.04, mat="mkf_weathered_wood", bucket="plate")
        b.chamfer_box((bx, -3.22, 1.06), (3.62, 0.98, 0.09), cut=0.025, mat="mk_armor_hull", bucket="mech")
        # Crisp shopfront signage header above each bay!
        reg = ("sector_07_transit", "hangar_bay_01", "hydro_dome_a")[bi]
        b.chamfer_box((bx, -4.32, 3.68), (2.65, 0.18, 0.78), cut=0.05, mat="mk_gunmetal", bucket="mech", axis="Y")
        b.atlas_quad((bx, -4.43, 3.68), 2.38, 0.60, atlas="signage", region=reg, facing="-Y")

    # 3. Stepped-Back Upper Terrace (Z = 4.2..8.6m, recessed Y = -0.2..+4.7m) + Cantilevered Steel-Timber Balcony!
    b.tapered_prism(
        [(-7.2, -0.3), (7.2, -0.3), (7.2, 4.7), (-7.2, 4.7)],
        [(-6.6, 0.35), (6.6, 0.35), (6.6, 4.4), (-6.6, 4.4)],
        4.2, 8.65, mat="mkf_adobe_plaster", bucket="subd1",
    )
    # Upper terrace cantilevered walkway deck projecting to Y = -4.25m on diagonal steel knee braces!
    b.chamfer_box((0.0, -2.25, 4.25), (15.8, 4.2, 0.28), cut=0.06, mat="mk_steel_frame", bucket="heavy")
    for gx in (-5.6, -1.85, 1.85, 5.6):
        b.perforated_grate((gx, -2.85, 4.41), 3.55, 2.35, thick=0.05, cell_x=0.26, cell_y=0.22, mat="mk_grate")
    # Balcony stanchion railing & cable guardrails
    for rx in (-7.6, -5.0, -2.5, 0.0, 2.5, 5.0, 7.6):
        b.tube((rx, -4.25, 4.35), (rx, -4.25, 5.45), 0.038, "mk_gunmetal", segs=10, bucket="smooth")
        b.beam((rx, -2.2, 3.05), (rx, -4.18, 4.18), 0.14, 0.18, "mk_steel_frame", bucket="mech")
    for rz in (4.72, 5.08, 5.44):
        b.tube((-7.6, -4.25, rz), (7.6, -4.25, rz), 0.025 if rz < 5.4 else 0.044,
               "mk_chrome" if rz < 5.4 else "mk_gunmetal", segs=10, bucket="smooth")

    # Upper storey recessed warm-lit hab windows, exterior AC louvers & patched corrugated metal shanty wing!
    for ux in (-4.4, 0.0, 4.4):
        b.chamfer_box((ux, -0.05, 6.25), (2.35, 0.44, 1.95), cut=0.07, mat="mk_gunmetal", bucket="plate", axis="Y")
        b.box((ux, -0.24, 6.25), (1.98, 0.08, 1.58), "sh3_window_lit_warm", bucket="raw")
        b.louver_slats((ux + 1.65, -0.05, 5.85), width=0.85, height=0.85, depth=0.32, count=5, mat="mk_armor_hull")
    # Corrugated salvage sheet lean-to roof & catenary canvas sun-canopy shading the upper balcony!
    for ix, cx in enumerate((-4.8, 0.0, 4.8)):
        # Sweeping curved steel canopy ribs projecting out over upper balcony (Y = 0.2 -> -4.5m, Z = 8.4 -> 7.1m)
        rib_pts = [Vector((cx - 2.2, 0.2 - i * 1.15, 8.45 - (i ** 1.45) * 0.24)) for i in range(5)]
        b.sweep_polyline(rib_pts, radius=0.07, ring_segs=10, mat="mk_steel_frame", bucket="smooth")
        if ix != 1:
            b.corrugated_sheet(4.65, 4.55, wave_amp=0.032, wave_pitch=0.18, center=(cx, -2.05, 7.82),
                               rot=(math.radians(74), 0.0, 0.0), mat="mkf_corrugated_rust")
        else:
            b.catenary_cloth(4.75, 4.25, sag_x=0.22, sag_y=0.18, slope_z=-0.85, thick=0.022,
                             nx=18, ny=12, center=(cx, -2.15, 7.72), mat="mkf_canvas_tarp")
    # Horizontal roof pipe manifold + rooftop solar/condenser clutter
    b.tube((-7.2, 2.2, 8.95), (7.2, 2.2, 8.95), 0.14, "mkf_brass_copper", segs=12, bucket="smooth")
    b.cylinder((-4.2, 2.4, 9.65), 0.92, 1.85, "mk_armor_hull", segs=18, bucket="smooth")
    b.ring((-4.2, 2.4, 9.25), 0.96, 0.91, 0.12, "mk_gunmetal", segs=18, bucket="mech")
    b.ring((-4.2, 2.4, 10.05), 0.96, 0.91, 0.12, "mk_gunmetal", segs=18, bucket="mech")

    # 4. Wave 6A Tier-3 Mos Eisley Cliffside Bazaar Detailing (Ground arcade & upper balcony stay 100% walkable!)
    pal = SH3_TIER3_PALETTE
    # Ground-storey shop counters: weathered timber bullnose decks, recessed drawer pulls, shutter hardware & vents
    for bi, bx in enumerate((-4.95, 0.0, 4.95)):
        t3.add_bullnose_slat_bench_deck(
            b, (bx, -3.22, 1.12), length=3.40, depth=0.88, thick=0.07, slat_count=5,
            slat_mat="wood", rail_mat="gunmetal", bolt_mat="brass", spacer_mat="dark", palette=pal,
        )
        for dx in (-0.95, 0.95):
            t3.add_recessed_drawer_pull_front(
                b, (bx + dx, -3.58, 0.68), width=0.82, height=0.38, thick=0.04,
                front_mat="wood", recess_mat="dark", pull_mat="brass", trim_mat="gunmetal", palette=pal,
            )
        t3.add_angled_louver_vent_grille(
            b, (bx + 1.25, -2.35, 3.25), width=0.92, height=0.46, depth=0.12, blade_count=5, angle_deg=28.0,
            frame_mat="gunmetal", blade_mat="hull", plenum_mat="dark", bolt_mat="brass", palette=pal,
        )
        t3.add_sliding_door_track_and_seal(
            b, (bx, -2.40, 3.55), length=3.55, track_w=0.14, track_h=0.12, is_overhead=True,
            track_mat="gunmetal", rail_mat="frame", seal_mat="rubber", carriage_mat="brass", palette=pal,
        )
    # Battered arcade piers: hex bolt splice plates, gussets, junction boxes & frayed canopy tension struts
    for px in (-7.4, -2.5, 2.5, 7.4):
        t3.add_recessed_hex_bolt_plate(
            b, (px, -4.54, 1.35), width=0.78, height=0.62, thick=0.04, cols=3, rows=2, bolt_r=0.018,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=pal,
        )
        t3.add_gusset_bracket_rib(
            b, (px, -3.35, 3.55), length=0.82, height=0.72, thick=0.05, flange_w=0.14,
            rot=(0.0, 0.0, -math.pi * 0.5), mat="frame", flange_mat="gunmetal", bolt_mat="brass", palette=pal,
        )
    # Upper terrace balcony awning tension struts, parapet coping, patched scrap panels & moisture plumbing
    for ax in (-6.2, -2.2, 2.2, 6.2):
        t3.add_awning_tension_strut_and_grommet(
            b, (ax, 0.15, 8.35), (ax, -4.05, 7.22), strut_r=0.036, wire_r=0.014,
            mat="frame", hardware_mat="gunmetal", grommet_mat="brass", bracket_mat="dark", palette=pal,
        )
    t3.add_architectural_coping_drip_trim(
        b, (0.0, 0.35, 8.70), length=12.8, width=0.44, height=0.18, joints=5,
        coping_mat="concrete", trim_mat="ceramic", drip_mat="gunmetal", cleat_mat="brass", palette=pal,
    )
    t3.add_corrugated_ribbed_sheet_panel(
        b, (-6.85, 1.85, 6.25), width=2.45, height=1.85, depth=0.07, ribs=8,
        rot=(0.0, 0.0, -math.pi * 0.5), sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
    )
    t3.add_flanged_pipe_elbow_manifold(
        b, (6.45, 2.20, 8.95), pipe_r=0.14, bend_r=0.30, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (4.85, 2.20, 8.95), radius=0.22, spokes=4, stem_h=0.18,
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, (2.25, 2.45, 9.15), width=0.95, depth=0.68, height=0.82, fin_count=8,
        fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="frame", palette=pal,
    )
    t3.add_machined_anchor_flange(
        b, (-4.2, 2.4, 8.75), outer_r=1.08, inner_r=0.88, height=0.20, bolt_count=10, gusset_count=6,
        mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (-7.35, -3.15, 2.25), width=0.42, height=0.54, depth=0.16, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, math.pi * 0.5), box_mat="frame", lid_mat="gunmetal", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_amber", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-7.15, 0.25, 5.2), (-7.25, 0.85, 6.8), (-6.85, 1.55, 7.9), (-5.1, 2.25, 8.95),
        radius=0.036, strands=3, segs=16, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )


# ===========================================================================
# MODULE 6: `sh3_canyon_suspension_bridge_24m`
# 24m suspended pedestrian/cargo truss skybridge w/ twin catenary cables & festoons
# ===========================================================================
def build_sh3_canyon_suspension_bridge_24m(b: ShantyV3Builder) -> None:
    """24m suspended canyon skybridge with A-frame steel pylons, twin catenary cables, grated deck & hanging lamps."""
    span = 24.0
    half_s = span * 0.5
    deck_w = 3.4
    hw = deck_w * 0.5
    n_bays = 12

    def _deck_z(x: float) -> float:
        # Graceful 0.62m cambered arch at mid-span
        u = x / half_s
        return 0.62 * (1.0 - u * u)

    def _cable_z(x: float) -> float:
        # True catenary cable sweeping from pylon tops (Z = 6.2m at x=+-11.4m) down to Z = 1.95m at x=0
        u = x / (half_s - 0.6)
        return 1.95 + 4.25 * (u * u)

    # 1. Twin Steel A-Frame Suspension Pylon Portal Towers at X = +-11.4m (Z = -1.8..+6.4m)
    for sx in (-1.0, 1.0):
        px = sx * (half_s - 0.6)
        for sy in (-1.0, 1.0):
            # A-frame twin battered legs converging at cable saddle top
            b.ibeam((px - 0.55, sy * (hw + 0.35), -1.8), (px, sy * (hw + 0.12), 6.35),
                    depth=0.34, flange_w=0.28, mat="mk_steel_frame", bucket="mech")
            b.ibeam((px + 0.55, sy * (hw + 0.35), -1.8), (px, sy * (hw + 0.12), 6.35),
                    depth=0.34, flange_w=0.28, mat="mk_steel_frame", bucket="mech")
            # Heavy saddle block & red beacon atop pylon
            b.chamfer_box((px, sy * (hw + 0.12), 6.35), (0.72, 0.56, 0.44), cut=0.06, mat="mk_gunmetal", bucket="heavy")
            b.sphere((px, sy * (hw + 0.12), 6.72), 0.14, "mk_emissive_red", u_segs=12, v_segs=8, bucket="raw")
        # Overhead portal header truss & X-brace spanning across the walkway at Z = 4.6..6.1m
        b.ibeam((px, -hw - 0.25, 5.85), (px, hw + 0.25, 5.85), depth=0.36, flange_w=0.30, mat="mk_gunmetal", bucket="mech")
        b.ibeam((px, -hw - 0.25, 4.55), (px, hw + 0.25, 4.55), depth=0.28, flange_w=0.24, mat="mk_steel_frame", bucket="mech")
        b.tube((px, -hw, 4.55), (px, hw, 5.85), 0.05, "mk_steel_frame", segs=8, bucket="smooth")
        b.tube((px, hw, 4.55), (px, -hw, 5.85), 0.05, "mk_steel_frame", segs=8, bucket="smooth")
        # Heavy concrete/steel landing abutment pad at each end
        b.chamfer_box((px + sx * 0.4, 0.0, -0.75), (2.2, deck_w + 1.2, 1.5), cut=0.14, mat="mk_concrete", bucket="heavy")

    # 2. Twin Catenary Main Suspension Cables + 11 Vertical Steel Hanger Rods w/ Turnbuckle Clamps!
    for sy in (-1.0, 1.0):
        cy = sy * (hw + 0.12)
        c_pts = [Vector((-half_s + 0.6 + (span - 1.2) * (i / 28), cy, _cable_z(-half_s + 0.6 + (span - 1.2) * (i / 28)))) for i in range(29)]
        b.sweep_polyline(c_pts, radius=0.072, ring_segs=12, mat="mk_chrome", bucket="smooth")
        # Back-stay anchor cables plunging from pylon tops into cliff decks
        for sx in (-1.0, 1.0):
            b.tube((sx * (half_s - 0.6), cy, 6.30), (sx * (half_s + 2.2), cy, 0.10), 0.062, "mk_chrome", segs=10, bucket="smooth")

    # 3. Cambered Walkable Truss Bridge Deck, Side Warren Truss Railings & 3D Grate + Timber Planks!
    for i in range(n_bays):
        x0 = -half_s + span * (i / n_bays)
        x1 = -half_s + span * ((i + 1) / n_bays)
        xm = 0.5 * (x0 + x1)
        z0, z1, zm = _deck_z(x0), _deck_z(x1), _deck_z(xm)

        # Twin longitudinal deck stringer I-beams + side truss railing panels
        for sy in (-1.0, 1.0):
            ry = sy * hw
            b.ibeam((x0, ry, z0 - 0.22), (x1, ry, z1 - 0.22), depth=0.34, flange_w=0.22, mat="mk_gunmetal", bucket="mech")
            # Top handrail & mid-rail
            b.beam((x0, ry, z0 + 1.18), (x1, ry, z1 + 1.18), 0.10, 0.09, "mk_steel_frame", bucket="mech")
            b.tube((x0, ry, z0 + 0.62), (x1, ry, z1 + 0.62), 0.028, "mk_chrome", segs=8, bucket="smooth")
            # Vertical post & diagonal truss brace
            b.beam((x0, ry, z0 - 0.22), (x0, ry, z0 + 1.20), 0.10, 0.10, "mk_gunmetal", bucket="mech")
            if i % 2 == 0:
                b.beam((x0, ry, z0 + 0.02), (x1, ry, z1 + 1.16), 0.07, 0.07, "mk_steel_frame", bucket="mech")
            else:
                b.beam((x0, ry, z0 + 1.16), (x1, ry, z1 + 0.02), 0.07, 0.07, "mk_steel_frame", bucket="mech")
            # Vertical suspension hanger rod + turnbuckle sleeve from catenary cable down to deck!
            if 1 <= i < n_bays:
                cz = _cable_z(x0)
                b.tube((x0, ry + sy * 0.12, z0 + 1.18), (x0, ry + sy * 0.12, cz), 0.028, "mk_chrome", segs=8, bucket="smooth")
                b.cylinder((x0, ry + sy * 0.12, z0 + 1.48), 0.055, 0.26, "mkf_brass_copper", segs=10, bucket="fine")
                b.chamfer_box((x0, ry + sy * 0.12, cz), (0.20, 0.20, 0.22), cut=0.03, mat="mk_gunmetal", bucket="fine")

        # Transverse deck floor beams + alternating perforated steel grate & weathered timber slat planks!
        b.ibeam((x0, -hw, z0 - 0.22), (x0, hw, z0 - 0.22), depth=0.26, flange_w=0.18, mat="mk_steel_frame", bucket="mech")
        tilt_y = -math.atan2(z1 - z0, x1 - x0)
        if i % 3 != 1:
            b.perforated_grate((xm, 0.0, zm), (x1 - x0) - 0.06, deck_w - 0.24, thick=0.05,
                               cell_x=0.22, cell_y=0.22, mat="mk_grate", rot=(0.0, tilt_y, 0.0))
        else:
            for pi in range(5):
                py = -hw + 0.36 + pi * 0.67
                b.chamfer_box((xm, py, zm + 0.01), ((x1 - x0) - 0.08, 0.56, 0.07), cut=0.015,
                              mat="mkf_weathered_wood", bucket="mech", rot=(0.0, tilt_y, 0.0))

    # 4. Underside Slung Pipe Bundle, Dangling Cable Festoons, Hanging Cage Lamps & Bridge Signage!
    for py, pr, pmat in ((-0.75, 0.12, "mkf_brass_copper"), (0.0, 0.15, "mk_accent_paint"), (0.75, 0.11, "mk_armor_hull")):
        p_pts = [Vector((-half_s + span * (i / 16), py, _deck_z(-half_s + span * (i / 16)) - 0.62)) for i in range(17)]
        b.sweep_polyline(p_pts, radius=pr, ring_segs=12, mat=pmat, bucket="smooth")
    # Dangling conduit festoons swinging beneath the skybridge (iconic Ferrix/Pyro alley look!)
    for x0, x1, sag, y_off in ((-10.0, -3.5, 2.2, -1.45), (-3.5, 4.0, 2.6, 1.45), (3.5, 10.5, 2.0, -1.45), (-8.0, 8.0, 3.1, 0.0)):
        b.bezier_hose(
            (x0, y_off, _deck_z(x0) - 0.45),
            (x0 * 0.6 + x1 * 0.4, y_off, _deck_z(0.5 * (x0 + x1)) - sag),
            (x0 * 0.4 + x1 * 0.6, y_off, _deck_z(0.5 * (x0 + x1)) - sag),
            (x1, y_off, _deck_z(x1) - 0.45),
            radius=0.042, segs=18, ring_segs=8, mat="mk_upholstery", clamp_mat="mk_gunmetal", n_clamps=2,
        )
    # 4 Suspended Industrial Cage Lamps hanging below the bridge deck lighting the canyon alley!
    for lx in (-7.2, -2.4, 2.4, 7.2):
        lz = _deck_z(lx) - 0.45
        b.tube((lx, 0.0, lz), (lx, 0.0, lz - 0.72), 0.024, "mk_gunmetal", segs=8, bucket="smooth")
        b.lathe([(0.04, 0.12), (0.34, 0.0)], center=(lx, 0.0, lz - 0.74), segs=16, mat="mk_gunmetal", bucket="smooth", closed=False)
        b.cylinder((lx, 0.0, lz - 0.90), 0.15, 0.24, "mk_emissive_amber", segs=14, bucket="raw")
    # Illuminated mid-span bridge signage banners on BOTH sides (-Y and +Y)
    for fy, facing, reg in ((-hw - 0.26, "-Y", "sector_07_transit"), (hw + 0.26, "+Y", "hangar_bay_01")):
        b.chamfer_box((0.0, fy, 0.72), (3.8, 0.18, 1.15), cut=0.06, mat="mk_gunmetal", bucket="plate", axis="Y")
        b.atlas_quad((0.0, fy - 0.10 if facing == "-Y" else fy + 0.10, 0.72), 3.45, 0.90,
                     atlas="signage", region=reg, facing=facing)

    # 5. Wave 6A Tier-3 Canyon Suspension Bridge Detailing (Walkway Y in [-1.5, +1.5] stays 100% clear!)
    pal = SH3_TIER3_PALETTE
    for sx in (-1.0, 1.0):
        px = sx * (half_s - 0.6)
        for sy in (-1.0, 1.0):
            # Pylon base anchor flanges, gussets, splice plates & caged warning beacons
            t3.add_machined_anchor_flange(
                b, (px, sy * (hw + 0.22), 0.04), outer_r=0.38, inner_r=0.16, height=0.16, bolt_count=6, gusset_count=4,
                mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
            )
            t3.add_gusset_bracket_rib(
                b, (px, sy * (hw + 0.14), 5.25), length=0.58, height=0.52, thick=0.04, flange_w=0.12,
                rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi), mat="frame", flange_mat="gunmetal",
                bolt_mat="brass", palette=pal,
            )
            t3.add_fresnel_strobe_beacon(
                b, (px, sy * (hw + 0.12), 6.56), radius=0.13, height=0.26, guard_posts=4,
                base_mat="gunmetal", cage_mat="frame", reflector_mat="brass", emitter_mat="emi_red", palette=pal,
            )
        t3.add_recessed_hex_bolt_plate(
            b, (px + sx * 0.45, -(hw + 0.35), -0.35), width=0.82, height=0.56, thick=0.04, cols=3, rows=2,
            bolt_r=0.018, rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass",
            recess_mat="dark", palette=pal,
        )
        t3.add_tie_down_d_ring_recess(
            b, (px + sx * 0.45, -1.95, 0.01), size=0.36, depth=0.05, ring_r=0.10,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="brass", hazard_mat="hazard", palette=pal,
        )
        t3.add_cable_gland_junction_box(
            b, (px, hw + 0.24, 1.45), width=0.38, height=0.48, depth=0.16, glands_bottom=3, glands_side=2,
            rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", gasket_mat="dark",
            gland_mat="brass", led_mat="emi_amber", palette=pal,
        )
    # Longitudinal rivet seam strips along outer stringers + under-deck pipe manifolds, valves & braided cable looms
    for sy in (-1.0, 1.0):
        t3.add_rivet_seam_strip(
            b, (-8.5, sy * (hw + 0.12), _deck_z(-8.5) - 0.18), (8.5, sy * (hw + 0.12), _deck_z(8.5) - 0.18),
            width=0.12, thick=0.028, pitch=0.45, rivet_r=0.016, up=(0.0, sy, 0.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="brass", palette=pal,
        )
    for px_v in (-5.0, 5.0):
        z_p = _deck_z(px_v) - 0.62
        t3.add_flanged_pipe_elbow_manifold(
            b, (px_v, -0.75, z_p), pipe_r=0.11, bend_r=0.22, angle_deg=90.0, bolt_count=6,
            pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
        )
        t3.add_rotary_handwheel_valve(
            b, (px_v, 0.0, z_p - 0.16), radius=0.18, spokes=4, stem_h=0.14, rot=(math.pi, 0.0, 0.0),
            wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
        )
    t3.add_braided_hose_loom(
        b, (-9.0, 1.35, _deck_z(-9.0) - 0.42), (-3.0, 1.35, _deck_z(-3.0) - 1.45),
        (3.0, 1.35, _deck_z(3.0) - 1.45), (9.0, 1.35, _deck_z(9.0) - 0.42),
        radius=0.036, strands=3, segs=18, ring_segs=8, n_clamps=4,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )


# ===========================================================================
# MODULE 7: `sh3_crashed_nacelle_hab_16m`
# Re-purposed 16m tilted turbine/engine nacelle embedded in rock as 2-storey guildhall
# ===========================================================================
def build_sh3_crashed_nacelle_hab_16m(b: ShantyV3Builder) -> None:
    """16m tilted salvaged capital-ship engine nacelle converted into a 2-storey salvage guildhall."""
    # 1. Heavy Concrete & Sandstone Rock-Cradle Foundation Base (Z = -2.6..+1.8m)
    b.tapered_prism(
        [(-8.4, -4.8), (8.4, -4.8), (8.4, 4.8), (-8.4, 4.8)],
        [(-7.6, -4.2), (7.6, -4.2), (7.6, 4.2), (-7.6, 4.2)],
        -2.6, 1.35, mat="mkf_sandstone", bucket="macro_heavy",
    )
    # 3 Heavy bolted steel cradle saddles supporting the tilted cylindrical engine nacelle!
    for cx in (-4.8, 0.0, 4.8):
        b.chamfer_box((cx, 0.0, 1.75), (1.35, 7.6, 1.65), cut=0.14, mat="mk_concrete", bucket="heavy")
        b.ibeam((cx, -3.6, 1.0), (cx, -3.2, 4.1), depth=0.42, flange_w=0.34, mat="mk_gunmetal", bucket="mech")
        b.ibeam((cx, 3.6, 1.0), (cx, 3.2, 4.1), depth=0.42, flange_w=0.34, mat="mk_gunmetal", bucket="mech")

    # 2. Tilted 16m Ribbed Salvaged Starship Turbine Nacelle Cowling (pitched 13 deg nose-up toward +X!)
    b.push_xform(Matrix.Translation(Vector((0.0, 0.0, 4.35))) @ Matrix.Rotation(math.radians(-13.0), 4, "Y"))
    # Main conical-cylindrical engine hull barrel via lathe rotated along X
    nacelle_prof = [
        (3.45, -7.8), (3.65, -7.4), (3.82, -5.2), (3.85, -1.0),
        (3.62, 3.2), (3.24, 6.2), (2.78, 7.6), (2.52, 8.0),
    ]
    b.lathe(nacelle_prof, center=(0.0, 0.0, 0.0), segs=32, mat="mk_armor_hull", bucket="smooth",
            rot=(0.0, math.pi * 0.5, 0.0), closed=False)

    # 7 Massive Exterior Ribbed Structural Hoop Rings & Weathered Accent Stripes wrapping the nacelle!
    for rx, rr, rmat in (
        (-6.6, 3.88, "mk_gunmetal"), (-4.4, 3.96, "mk_accent_paint"), (-2.0, 3.98, "mk_gunmetal"),
        ( 0.4, 3.90, "mkf_corrugated_rust"), (2.8, 3.74, "mk_gunmetal"), (5.0, 3.48, "mk_accent_paint"),
        ( 6.8, 3.05, "mk_gunmetal"),
    ):
        b.ring((rx, 0.0, 0.0), rr + 0.16, rr - 0.10, 0.42, rmat, segs=28, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        for bi in range(12):
            ba = bi * math.pi / 6.0
            b.hex_bolt((rx, math.cos(ba) * (rr + 0.17), math.sin(ba) * (rr + 0.17)),
                       rot=(ba, 0.0, 0.0), radius=0.055, height=0.038, mat="mk_chrome")

    # Front Turbine Intake Shroud & 16 Radial Compressor Stator Vanes at X = -7.8m!
    b.ring((-7.8, 0.0, 0.0), 3.68, 2.72, 0.85, "mk_gunmetal", segs=28, bucket="heavy", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((-7.5, 0.0, 0.0), 1.05, 1.45, "mk_steel_dark", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0), r_top=0.32)
    for vi in range(16):
        va = vi * 2.0 * math.pi / 16
        b.box((-7.55, math.cos(va) * 1.92, math.sin(va) * 1.92), (0.58, 1.65, 0.10), "mk_steel_frame",
              bucket="mech", rot=(va + 0.35, 0.0, 0.0))

    # Rear Scorched Thruster Vectoring Nozzle Petals at X = +7.8m (converted into warm backlit guildhall stern!)
    b.ring((7.85, 0.0, 0.0), 2.85, 2.10, 0.72, "mk_steel_dark", segs=24, bucket="heavy", rot=(0.0, math.pi * 0.5, 0.0))
    for pi in range(14):
        pa = pi * 2.0 * math.pi / 14
        b.chamfer_box((8.35, math.cos(pa) * 2.35, math.sin(pa) * 2.35), (1.35, 0.16, 0.62), cut=0.03,
                      mat="mk_gunmetal", bucket="plate", rot=(pa, math.radians(12), 0.0))
    b.cylinder((7.65, 0.0, 0.0), 2.02, 0.18, "sh3_window_lit_warm", segs=24, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    b.pop_xform()

    # 3. Bolted Level 2-Storey Guildhall Airlock Vestibule & Curved Panoramic Observation Dome cut into -Y flank!
    # Lower Bulkhead Airlock Entrance (X = -2.2, Y = -4.2, Z = 0.0..3.4m)
    b.chamfer_box((-2.2, -3.95, 2.2), (3.8, 2.4, 3.6), cut=0.14, mat="mk_armor_hull", bucket="plate")
    # Octagonal bolted pressure airlock doorway surround
    b.chamfer_box((-2.2, -5.12, 1.95), (2.45, 0.42, 2.85), cut=0.38, mat="mk_gunmetal", bucket="heavy", axis="Y")
    b.box((-2.2, -5.28, 1.90), (1.72, 0.12, 2.38), "mk_steel_dark", bucket="mech")
    b.box((-2.2, -5.36, 3.25), (1.8, 0.08, 0.10), "mk_emissive_amber", bucket="raw")
    b.atlas_quad((-2.2, -5.38, 3.62), 2.15, 0.58, atlas="signage", region="airlock_pressurized", facing="-Y")
    # Entry sandstone steps leading to airlock
    for si in range(4):
        b.chamfer_box((-2.2, -5.65 - si * 0.48, 0.72 - si * 0.22), (2.7, 0.52, 0.24), cut=0.03, mat="mkf_sandstone", bucket="mech")

    # Upper Curved Panoramic Guildhall Observation Dome Bay projecting out of the tilted hull (X = +2.6, Y = -3.2, Z = 4.6..7.8m)!
    b.chamfer_box((2.4, -3.15, 5.25), (5.2, 2.6, 2.95), cut=0.22, mat="mk_gunmetal", bucket="plate")
    b.curved_shell(2.34, 2.22, 4.5, -72.0, 72.0, segs_arc=16, segs_len=4,
                   center=(2.4, -3.55, 5.45), rot=(0.0, 0.0, math.pi), mat="sh3_window_lit_warm", bucket="smooth")
    # Opaque slatted storm-shutter visor hood & structural mullion hoops (ZERO translucent mk_glass on Nanite!)
    b.curved_shell(2.50, 2.42, 4.6, 28.0, 72.0, segs_arc=8, segs_len=4,
                   center=(2.4, -3.55, 5.45), rot=(0.0, 0.0, math.pi), mat="mkf_corrugated_rust", bucket="plate")
    for mx in (0.3, 1.35, 2.4, 3.45, 4.5):
        b.ring((mx, -3.55, 5.45), 2.56, 2.42, 0.16, "mk_gunmetal", segs=20, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))

    # Side Exterior Salvage Catwalk, Comms Dish & Rooftop Condenser Fin Array!
    b.perforated_grate((2.2, -5.0, 3.85), 5.6, 1.35, thick=0.05, cell_x=0.24, cell_y=0.24, mat="mk_grate")
    for rx in (-0.4, 2.2, 4.8):
        b.beam((rx, -3.6, 1.4), (rx, -5.5, 3.82), 0.14, 0.16, "mk_steel_frame", bucket="mech")
        b.tube((rx, -5.6, 3.85), (rx, -5.6, 4.95), 0.034, "mk_gunmetal", segs=8, bucket="smooth")
    b.tube((-0.4, -5.6, 4.92), (4.8, -5.6, 4.92), 0.038, "mk_gunmetal", segs=10, bucket="smooth")
    # Rooftop parabolic relay dish & mast atop nacelle spine (aimed gracefully skyward!)
    b.cylinder((-3.2, 0.0, 7.6), 0.16, 2.6, "mk_steel_frame", segs=12, bucket="smooth")
    b.lathe([(0.05, 0.0), (0.48, 0.08), (1.02, 0.34), (1.28, 0.58)],
            center=(-3.2, -0.25, 8.85), segs=22, mat="mk_armor_hull", bucket="smooth",
            rot=(math.radians(32), math.radians(-18), math.radians(35)), closed=False)
    b.sphere((-3.2, 0.0, 9.15), 0.14, "mk_emissive_cyan", u_segs=12, v_segs=8, bucket="raw")

    # 4. Wave 6A Tier-3 Salvaged Nacelle Guildhall Detailing (Airlock hardware, hull patches & salvage plumbing)
    pal = SH3_TIER3_PALETTE
    # Bulkhead airlock overhead slide track, keypad lock, latch handle, hinges & caged beacon
    t3.add_sliding_door_track_and_seal(
        b, (-2.2, -5.32, 3.22), length=2.35, track_w=0.14, track_h=0.12, is_overhead=True,
        track_mat="gunmetal", rail_mat="frame", seal_mat="rubber", carriage_mat="brass", palette=pal,
    )
    t3.add_keypad_access_terminal(
        b, (-1.12, -5.34, 1.55), width=0.22, height=0.34, depth=0.07,
        housing_mat="gunmetal", recess_mat="dark", key_mat="brass", scan_mat="emi_amber", status_mat="emi_amber", palette=pal,
    )
    t3.add_compression_latch_handle(
        b, (-2.92, -5.34, 1.55), width=0.14, height=0.22, depth=0.06,
        housing_mat="gunmetal", paddle_mat="accent", pin_mat="brass", palette=pal,
    )
    t3.add_hinge_knuckle_pin(
        b, (-3.10, -5.32, 2.25), length=0.45, leaf_w=0.09, leaf_t=0.02, knuckle_r=0.024, knuckles=5,
        mat="gunmetal", pin_mat="brass", dark_mat="dark", palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, (-2.2, -5.22, 3.92), radius=0.14, height=0.28, guard_posts=4,
        base_mat="gunmetal", cage_mat="frame", reflector_mat="brass", emitter_mat="emi_amber", palette=pal,
    )
    # Bolted corrugated hull repair plates, splice plates, louver vent cages & cooling fin heatsink banks
    for px_c in (-4.8, 0.0, 4.8):
        t3.add_recessed_hex_bolt_plate(
            b, (px_c, -3.82, 1.75), width=0.88, height=0.68, thick=0.04, cols=3, rows=2, bolt_r=0.018,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=pal,
        )
    t3.add_corrugated_ribbed_sheet_panel(
        b, (-4.2, 3.85, 3.65), width=2.85, height=1.95, depth=0.07, ribs=10,
        rot=(0.0, 0.0, math.pi), sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
    )
    t3.add_angled_louver_vent_grille(
        b, (2.4, -4.45, 5.25), width=1.65, height=0.72, depth=0.14, blade_count=6, angle_deg=26.0,
        frame_mat="gunmetal", blade_mat="hull", plenum_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, (4.8, 3.85, 4.25), width=1.45, depth=0.52, height=1.15, fin_count=10,
        fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="frame", palette=pal,
    )
    t3.add_flanged_pipe_elbow_manifold(
        b, (4.8, -3.55, 2.35), pipe_r=0.14, bend_r=0.30, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (3.85, -3.65, 2.35), radius=0.22, spokes=4, stem_h=0.18, rot=(math.pi * 0.5, 0.0, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (4.8, -3.65, 2.55), (3.8, -4.35, 3.15), (1.8, -4.45, 3.55), (0.2, -3.85, 3.85),
        radius=0.040, strands=3, segs=16, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    for rx in (-0.4, 2.2, 4.8):
        t3.add_gusset_bracket_rib(
            b, (rx, -4.65, 3.45), length=0.68, height=0.62, thick=0.045, flange_w=0.14,
            rot=(0.0, 0.0, -math.pi * 0.5), mat="frame", flange_mat="gunmetal", bolt_mat="brass", palette=pal,
        )
    t3.add_cable_gland_junction_box(
        b, (-0.25, -4.15, 2.15), width=0.46, height=0.58, depth=0.18, glands_bottom=3, glands_side=2,
        box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_amber", palette=pal,
    )
    t3.add_rivet_seam_strip(
        b, (-6.2, -3.85, 4.15), (6.2, -3.55, 6.85), width=0.14, thick=0.032, pitch=0.38, rivet_r=0.018,
        up=(0.0, -1.0, 0.0), strip_mat="frame", groove_mat="dark", rivet_mat="brass", palette=pal,
    )


# ===========================================================================
# MODULE 8: `sh3_cantina_vault_shell_16m`
# Navigable double-height 16m x 12m x 7.6m curved-ribbed cantina shell
# (Panoramic sloped viewport at +Y looking right out at docked Wyvern & cliffs!)
# ===========================================================================
def build_sh3_cantina_vault_shell_16m(b: ShantyV3Builder) -> None:
    """Navigable double-height 16m x 12m x 7.6m curved-ribbed Outer-Rim Cantina interior & exterior shell."""
    W, D, H = 16.0, 12.0, 7.6
    hx, hy = W * 0.5, D * 0.5  # 8.0, 6.0

    # 1. Heavy Cliff Foundation Skirt (Z = -2.8..-0.15m) + Weathered Sandstone/Concrete Navigable Floor (Z = 0.0)!
    b.tapered_prism(
        [(-hx - 0.8, -hy - 0.8), (hx + 0.8, -hy - 0.8), (hx + 0.8, hy + 0.8), (-hx - 0.8, hy + 0.8)],
        [(-hx - 0.3, -hy - 0.3), (hx + 0.3, -hy - 0.3), (hx + 0.3, hy + 0.3), (-hx - 0.3, hy + 0.3)],
        -2.8, -0.18, mat="mkf_sandstone", bucket="macro_heavy",
    )
    # Main floor deck slab with recessed central drainage grate trenches (dark ceramic-stone contrast!)
    b.box((0.0, 0.0, -0.10), (W + 0.4, D + 0.4, 0.20), "mk_ceramic_tile", bucket="plate")
    for tx in (-2.6, 2.6):
        b.perforated_grate((tx, 0.4, 0.015), 0.92, 9.6, thick=0.036, cell_x=0.18, cell_y=0.22, mat="mk_grate")
        b.box((tx, 0.4, -0.015), (0.28, 9.2, 0.015), "mk_emissive_amber", bucket="raw")
    # Warm perimeter floor toe-kick guide strips
    b.box((-hx + 0.35, 0.0, 0.06), (0.06, D - 1.2, 0.06), "mk_emissive_amber", bucket="raw")

    # 2. Five Monumental Curved Salvaged-Hull Vault Ribs Arching Across the 16m Span (Y = -5.6, -2.8, 0.0, +2.8, +5.6)!
    n_arch = 16
    arch_pts: list[tuple[float, float]] = []
    for i in range(n_arch + 1):
        t = i / n_arch
        a = math.pi * (1.0 - t)  # pi (left X=-8) -> 0 (right X=+8)
        # Vertical lower walls Z = 0..3.6, then graceful flattened barrel-vault curve up to Z = 7.55m!
        if i <= 2:
            x = -hx
            z = (i / 2.0) * 3.4
        elif i >= n_arch - 2:
            x = hx
            z = ((n_arch - i) / 2.0) * 3.4
        else:
            u = (i - 2) / (n_arch - 4)  # 0..1
            au = math.pi * (1.0 - u)
            x = math.cos(au) * hx
            z = 3.4 + (math.sin(au) ** 0.82) * (H - 3.4)
        arch_pts.append((x, z))

    for yi, ry in enumerate((-5.7, -2.85, 0.0, 2.85, 5.7)):
        for i in range(len(arch_pts) - 1):
            p0 = Vector((arch_pts[i][0], ry, arch_pts[i][1]))
            p1 = Vector((arch_pts[i + 1][0], ry, arch_pts[i + 1][1]))
            # Deep structural curved I-beam vault rib!
            b.beam(tuple(p0), tuple(p1), 0.44, 0.56, "mk_gunmetal", bucket="macro_sweep")
            # Warm recessed rib cove light strip along interior soffit of the 3 middle ribs!
            if yi in (1, 2, 3) and 3 <= i <= len(arch_pts) - 5:
                inward = Vector((-p0.x, 0.0, 3.4 - p0.z)).normalized() * 0.28
                b.beam(tuple(p0 + inward), tuple(p1 + inward), 0.09, 0.07, "mk_emissive_amber", bucket="raw")

    # Continuous Curved Barrel-Vault Ceiling Shell Plates + Exterior Corrugated Hull Cladding + Exposed Overhead Ducting!
    for i in range(2, len(arch_pts) - 3):
        x0, z0 = arch_pts[i]
        x1, z1 = arch_pts[i + 1]
        xm, zm = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        seg_len = math.hypot(x1 - x0, z1 - z0) + 0.12
        ang_y = -math.atan2(z1 - z0, x1 - x0)
        # Outer weathered hull shell + inner dark ribbed acoustic roof panels (watertight — ZERO sky leaks!)
        b.box((xm, 0.0, zm + 0.24), (seg_len, D + 0.6, 0.24), "mk_armor_hull" if i % 2 == 0 else "mkf_corrugated_rust",
              bucket="plate", rot=(0.0, ang_y, 0.0))
        b.box((xm, 0.0, zm + 0.08), (seg_len, D + 0.2, 0.14), "mk_steel_dark",
              bucket="plate", rot=(0.0, ang_y, 0.0))
    # Longitudinal steel purlins + exposed overhead riveted HVAC ducting & flanged copper/orange pipes!
    for px, pz, pr, pmat in (
        (-3.2, 6.72, 0.28, "mk_armor_hull"),
        (-2.2, 6.86, 0.14, "mkf_brass_copper"),
        ( 0.0, 7.05, 0.36, "mk_gunmetal"),
        ( 2.4, 6.82, 0.16, "mk_accent_paint"),
        ( 3.3, 6.68, 0.24, "mk_steel_frame"),
    ):
        b.tube((px, -hy + 0.2, pz), (px, hy - 0.3, pz), pr, pmat, segs=16, bucket="smooth")
        for fy in (-4.2, -1.4, 1.4, 4.2):
            b.flange_joint((px, fy, pz), (math.pi * 0.5, 0.0, 0.0), pr, mat="mk_gunmetal", bolt_count=6)

    # 3. FRONT PANORAMIC SLOPED VIEWPORT (+Y = +6.0m) Looking Straight Out at Docked Wyvern V4.5 & Canyon Cliffs!
    # Lower canted sill knee-wall (Z = 0..0.95m) + overhead transom header (Z = 5.45..7.55m)
    b.chamfer_box((0.0, hy, 0.48), (W, 0.68, 0.96), cut=0.06, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, hy - 0.22, 0.96), (W - 0.8, 0.55, 0.10), cut=0.02, mat="mkf_weathered_wood", bucket="mech")
    # Sloped upper spandrel closing the barrel arch crown above Z = 5.5m
    b.extrude_poly(
        [(-hx, 5.45), (hx, 5.45), (6.5, 6.35), (3.8, 7.25), (0.0, 7.62), (-3.8, 7.25), (-6.5, 6.35)],
        0.52, axis="Y", center=(0.0, hy, 0.0), mat="mk_armor_hull", bucket="plate",
    )
    # 5 Heavy Sloped Canted Gunmetal Mullion Fins (sloped 11 deg outward +Y for Star Wars/Star Citizen cantina silhouette!)
    for mx in (-7.2, -3.6, 0.0, 3.6, 7.2):
        b.ibeam((mx, hy - 0.15, 0.92), (mx, hy + 0.72, 5.55), depth=0.44, flange_w=0.28,
                mat="mk_gunmetal", bucket="mech", roll_deg=90.0)
        b.bolt_row((mx, hy - 0.34, 1.4), (mx, hy + 0.36, 5.0), 5, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.025, mat="mk_chrome")
    # Horizontal mid-transom bar at Z = 3.85m (high enough so seated/eye-level view of docked Wyvern is 100% UNOBSTRUCTED!)
    b.beam((-7.4, hy + 0.42, 3.92), (7.4, hy + 0.42, 3.92), 0.22, 0.24, "mk_gunmetal", bucket="mech")
    # Open desert cantina panoramic terrace bay with overhead storm-shutter tracks & top louver transom
    # (100% unobstructed view out + ZERO translucent glass shaders on Nanite geometry!)
    b.box((0.0, hy + 0.56, 5.18), (14.4, 0.22, 0.28), "sh3_dark_recess", bucket="mech")
    # Exterior armored sun-visor eyebrow overhang above the panoramic viewport
    b.chamfer_box((0.0, hy + 1.35, 5.65), (15.4, 1.65, 0.26), cut=0.06, mat="mkf_corrugated_rust", bucket="plate",
                  rot=(math.radians(14.0), 0.0, 0.0))

    # 4. LEFT WALL (X = -8.0m): 3 Deeply Recessed Backlit Curved Booth Alcoves (Warm Adobe Plaster + Amber Backlight)!
    # Outer watertight adobe wall behind alcoves (X = -8.55m)
    b.box((-8.45, 0.0, 2.2), (0.65, D + 0.4, 4.4), "mkf_adobe_plaster", bucket="macro_heavy")
    # 4 Sculpted Battered Alcove Divider Piers creating 3 deep cozy booths at Y = -3.6, 0.0, +3.6!
    for py in (-5.5, -1.85, 1.85, 5.5):
        b.chamfer_box((-7.55, py, 1.85), (1.35, 0.56, 3.7), cut=0.08, mat="mkf_adobe_plaster", bucket="subd1")
        b.chamfer_box((-6.92, py, 1.85), (0.16, 0.44, 3.5), cut=0.03, mat="mk_gunmetal", bucket="mech")
    for ay in (-3.65, 0.0, 3.65):
        # Curved backlit booth arch soffit & warm amber recessed cove light!
        b.chamfer_box((-7.62, ay, 3.35), (1.22, 3.15, 0.42), cut=0.08, mat="mk_gunmetal", bucket="plate")
        b.box((-8.08, ay, 2.98), (0.06, 2.75, 0.14), "mk_emissive_amber", bucket="raw")
        # Built-in matte upholstered booth bench seats (`mk_upholstery` = matte canvas_tarp, ZERO diamond plate!)
        b.chamfer_box((-7.65, ay, 0.26), (0.85, 2.85, 0.46), cut=0.05, mat="mk_gunmetal", bucket="mech")
        b.contoured_cushion((-7.58, ay, 0.54), 0.72, 2.72, 0.16, bolster_h=0.03, mat="mk_upholstery")
        b.contoured_cushion((-7.98, ay, 1.05), 0.18, 2.70, 0.76, bolster_h=0.025, mat="mk_upholstery", rot=(0.0, math.radians(82), 0.0))
        # Cantina booth wall sconce lantern + crisp bounty/menu screen inset!
        b.cylinder((-8.06, ay - 1.1, 2.15), 0.09, 0.28, "mk_emissive_warm", segs=12, bucket="raw")
        b.cylinder((-8.06, ay + 1.1, 2.15), 0.09, 0.28, "mk_emissive_warm", segs=12, bucket="raw")
        b.atlas_quad((-8.08, ay, 2.15), 1.05, 0.72, atlas="ui",
                     region=("flight_departures", "nav_starchart", "cargo_manifest")[int((ay + 4) // 3) % 3], facing="+X")

    # 5. RIGHT WALL (X = +8.0m): Navigable Open Airlock Entrance (Y = -2.2m), Recessed Utility Chase & Bounty Board!
    # Solid wall sections flanking the open entrance doorway (Y in [-6..-3.7] and [+0.3..+6])
    b.box((8.25, -4.85, 2.0), (0.58, 2.4, 4.0), "mkf_adobe_plaster", bucket="macro_heavy")
    b.box((8.25, 3.15, 2.0), (0.58, 5.7, 4.0), "mkf_adobe_plaster", bucket="macro_heavy")
    b.box((8.25, -1.7, 3.45), (0.58, 4.0, 1.1), "mk_gunmetal", bucket="heavy")
    # Open octagonal pressurized cantina doorway frame (walkable straight from the canyon terrace!)
    for dy_s in (-3.55, 0.15):
        b.chamfer_box((8.05, dy_s, 1.55), (0.72, 0.42, 3.1), cut=0.06, mat="mk_gunmetal", bucket="plate")
    b.box((7.78, -1.7, 3.02), (0.14, 3.2, 0.12), "mk_emissive_cyan", bucket="raw")
    # Crisp glowing Outer-Rim Bounty / Departure Wall Screen on Right Wall (X = +7.82, Y = +2.6, Z = 2.1m)!
    b.chamfer_box((7.90, 2.6, 2.15), (0.24, 3.2, 1.75), cut=0.08, mat="mk_gunmetal", bucket="plate", axis="X")
    b.atlas_quad((7.76, 1.82, 2.15), 1.38, 1.28, atlas="ui", region="flight_departures", facing="-X")
    b.atlas_quad((7.76, 3.38, 2.15), 1.38, 1.28, atlas="ui", region="subspace_comms", facing="-X")

    # 6. REAR WALL (Y = -6.0m, Watertight Sealed So Zero Sky Leaks!) + Curved Rear/Right Mezzanine Gallery (Z = 3.85m)!
    b.extrude_poly(
        [(-hx - 0.3, 0.0), (hx + 0.3, 0.0), (hx + 0.3, 3.5), (6.4, 5.9), (3.6, 7.15), (0.0, 7.62), (-3.6, 7.15), (-6.4, 5.9), (-hx - 0.3, 3.5)],
        0.56, axis="Y", center=(0.0, -hy - 0.12, 0.0), mat="mkf_adobe_plaster", bucket="macro_heavy",
    )
    # Sweeping Cantilevered Rear Mezzanine Deck (Y = -5.7..-2.2m, Z = 3.85m) with curved railing & underside trusses!
    b.chamfer_box((0.0, -4.05, 3.82), (W - 0.5, 3.45, 0.26), cut=0.06, mat="mk_steel_frame", bucket="heavy")
    b.perforated_grate((0.0, -3.75, 3.97), W - 1.2, 2.65, thick=0.045, cell_x=0.26, cell_y=0.24, mat="mk_grate")
    for mx in (-6.0, -2.0, 2.0, 6.0):
        b.ibeam((mx, -5.7, 2.65), (mx, -2.4, 3.72), depth=0.26, flange_w=0.22, mat="mk_gunmetal", bucket="mech")
        b.tube((mx, -2.35, 3.95), (mx, -2.35, 5.05), 0.036, "mk_gunmetal", segs=10, bucket="smooth")
    for rz in (4.30, 4.66, 5.04):
        b.tube((-7.6, -2.35, rz), (7.6, -2.35, rz), 0.024 if rz < 5.0 else 0.045,
               "mk_chrome" if rz < 5.0 else "mkf_brass_copper", segs=10, bucket="smooth")
    b.box((0.0, -2.30, 3.82), (14.2, 0.06, 0.08), "mk_emissive_amber", bucket="raw")

    # 7. Wave 6A Tier-3 Walkable Cantina Interior & Exterior Detailing
    #    Preserves open right-wall doorway (X=+8.0, Y in [-3.55, +0.15]), walkable floor & mezzanine 100% clear!
    pal = SH3_TIER3_PALETTE
    # Booth alcoves (-X wall): tufted weathered tarp cushions, timber sill slats & conduit boxes
    for ay in (-3.65, 0.0, 3.65):
        t3.add_tufted_bolster_cushion(
            b, (-7.56, ay, 0.62), width=0.68, depth=2.55, thick=0.10, bolster_h=0.03, tufts_x=2, tufts_y=5,
            cushion_mat="rubber", welt_mat="fabric", button_mat="brass", palette=pal,
        )
        t3.add_cable_gland_junction_box(
            b, (-8.08, ay + 1.15, 2.75), width=0.28, height=0.34, depth=0.10, glands_bottom=2, glands_side=1,
            rot=(0.0, 0.0, math.pi * 0.5), box_mat="frame", lid_mat="gunmetal", gasket_mat="dark",
            gland_mat="brass", led_mat="emi_amber", palette=pal,
        )
    # Recessed floor drain trench frames flush at Z = 0.015m (zero trip lip!)
    for tx in (-2.6, 2.6):
        t3.add_grated_trench_frame(
            b, (tx, 0.4, 0.015), length=4.2, width=0.88, depth=0.05, bar_pitch=0.18,
            rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark",
            bolt_mat="brass", palette=pal,
        )
    # Panoramic viewport overhead storm-shutter tracks, awning visor struts & louvered top transoms
    for bx_v in (-5.4, -1.8, 1.8, 5.4):
        t3.add_sliding_door_track_and_seal(
            b, (bx_v, hy + 0.58, 5.38), length=3.25, track_w=0.14, track_h=0.12, is_overhead=True,
            track_mat="gunmetal", rail_mat="frame", seal_mat="rubber", carriage_mat="brass", palette=pal,
        )
        t3.add_angled_louver_vent_grille(
            b, (bx_v, hy + 0.52, 4.55), width=2.85, height=0.62, depth=0.14, blade_count=5, angle_deg=26.0,
            rot=(0.0, 0.0, math.pi), frame_mat="gunmetal", blade_mat="hull", plenum_mat="dark",
            bolt_mat="brass", palette=pal,
        )
    # Right-wall open entrance doorway overhead blast-track, keypad chime, jamb bolt plates & caged beacon (ZERO doorway shrink!)
    t3.add_sliding_door_track_and_seal(
        b, (7.78, -1.70, 3.18), length=3.45, track_w=0.14, track_h=0.12, is_overhead=True,
        rot=(0.0, 0.0, math.pi * 0.5), track_mat="gunmetal", rail_mat="frame", seal_mat="rubber",
        carriage_mat="brass", palette=pal,
    )
    t3.add_keypad_access_terminal(
        b, (7.86, 0.58, 1.48), width=0.22, height=0.34, depth=0.07, rot=(0.0, 0.0, -math.pi * 0.5),
        housing_mat="gunmetal", recess_mat="dark", key_mat="brass", scan_mat="emi_cyan", status_mat="emi_amber", palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, (7.92, 4.85, 1.85), width=0.52, height=0.64, depth=0.14, cols=3, rows=2, rot=(0.0, 0.0, -math.pi * 0.5),
        panel_mat="gunmetal", frame_mat="frame", lever_mat="brass", guard_mat="accent", led_mat="emi_amber", palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, (8.32, -1.70, 3.45), radius=0.14, height=0.28, guard_posts=4,
        base_mat="gunmetal", cage_mat="frame", reflector_mat="brass", emitter_mat="emi_amber", palette=pal,
    )
    # Mezzanine fascia gussets, overhead HVAC manifolds, valves, heatsink & exterior corrugated roof patch
    for mx in (-6.0, -2.0, 2.0, 6.0):
        t3.add_gusset_bracket_rib(
            b, (mx, -2.65, 3.35), length=0.62, height=0.58, thick=0.045, flange_w=0.14,
            rot=(0.0, 0.0, math.pi * 0.5), mat="frame", flange_mat="gunmetal", bolt_mat="brass", palette=pal,
        )
    t3.add_flanged_pipe_elbow_manifold(
        b, (-2.2, -5.2, 6.86), pipe_r=0.14, bend_r=0.28, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (2.4, -5.2, 6.62), radius=0.20, spokes=4, stem_h=0.16, rot=(math.pi, 0.0, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, (0.0, -5.45, 6.25), width=1.45, depth=0.42, height=0.82, fin_count=9,
        fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="frame", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-7.75, -5.25, 3.6), (-7.75, -5.35, 4.8), (-6.8, -5.45, 5.9), (-4.2, -5.35, 6.72),
        radius=0.036, strands=3, segs=16, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_corrugated_ribbed_sheet_panel(
        b, (0.0, -6.42, 2.25), width=3.8, height=2.2, depth=0.07, ribs=12,
        rot=(0.0, 0.0, 0.0), sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
    )


# ===========================================================================
# MODULE 9: `sh3_gantry_repair_arch_16m`
# 16m wide x 12.5m tall starship repair gantry arch w/ articulated service arms & hoses
# ===========================================================================
def build_sh3_gantry_repair_arch_16m(b: ShantyV3Builder) -> None:
    """16m wide x 12.5m tall starship repair gantry arch spanning over a docking bay w/ service arms & floodlights."""
    hx = 7.8
    top_z = 11.4

    # 1. Twin Battered Bolted Steel A-Frame Lattice Leg Towers (X = +-7.8m, Z = 0.0..11.6m)
    for sx in (-1.0, 1.0):
        lx = sx * hx
        # Heavy concrete/steel bumper footpad with hazard stripes & hydraulic outriggers
        b.chamfer_box((lx, 0.0, 0.42), (2.6, 5.4, 0.84), cut=0.14, mat="mk_gunmetal", bucket="macro_heavy")
        b.box((lx - sx * 1.32, 0.0, 0.42), (0.08, 4.6, 0.34), "mk_hazard_yellow", bucket="mech")
        for sy in (-1.0, 1.0):
            # Front/back battered tower chords converging slightly toward overhead bridge
            b.ibeam((lx + sx * 0.45, sy * 2.15, 0.7), (lx, sy * 1.45, top_z),
                    depth=0.42, flange_w=0.34, mat="mk_steel_frame", bucket="mech")
            b.ibeam((lx - sx * 0.45, sy * 2.15, 0.7), (lx - sx * 0.35, sy * 1.45, top_z),
                    depth=0.36, flange_w=0.30, mat="mk_gunmetal", bucket="mech")
        # Horizontal tower cross-girders & X-bracing diagonals (5 tiers)
        for ti in range(5):
            z0 = 0.9 + ti * 2.1
            z1 = z0 + 2.1
            y0 = 2.15 - (ti / 5.0) * 0.70
            y1 = 2.15 - ((ti + 1) / 5.0) * 0.70
            b.beam((lx, -y1, z1), (lx, y1, z1), 0.22, 0.22, "mk_gunmetal", bucket="mech")
            b.tube((lx, -y0, z0), (lx, y1, z1), 0.072, "mk_steel_frame", segs=8, bucket="smooth")
            b.tube((lx, y0, z0), (lx, -y1, z1), 0.072, "mk_steel_frame", segs=8, bucket="smooth")
        # Built-in base electrical switchgear & welding tank rack tucked inside tower foot
        b.chamfer_box((lx + sx * 0.2, 0.0, 1.95), (1.1, 2.2, 2.2), cut=0.06, mat="mk_armor_hull", bucket="plate")
        b.box((lx - sx * 0.38, 0.0, 2.55), (0.06, 0.95, 0.10), "mk_emissive_cyan", bucket="raw")
        # Elevated catwalk service deck at Z = 5.4m inside leg tower
        b.perforated_grate((lx - sx * 0.55, 0.0, 5.4), 1.35, 3.4, thick=0.05, cell_x=0.22, cell_y=0.22, mat="mk_grate")

    # 2. Monumental 16m Overhead Twin-Box Warren Truss Bridge Girder (Z = 10.6..12.6m)!
    for sy in (-1.35, 1.35):
        b.warren_truss_span((-hx - 0.6, sy, top_z), (hx + 0.6, sy, top_z), height=1.85, width=0.95, bays=8,
                            chord_r=0.12, diag_r=0.068, mat="mk_accent_paint", gusset_mat="mk_gunmetal")
    # Overhead bridge catwalk grate, safety railings & rolling bridge-crane bogie trolley!
    b.perforated_grate((0.0, 0.0, top_z + 0.98), 16.0, 1.85, thick=0.05, cell_x=0.26, cell_y=0.24, mat="mk_grate")
    for gx in (-6.4, -3.2, 0.0, 3.2, 6.4):
        b.ibeam((gx, -1.45, top_z - 0.85), (gx, 1.45, top_z - 0.85), depth=0.30, flange_w=0.24, mat="mk_gunmetal", bucket="mech")
        for sy in (-1.0, 1.0):
            b.tube((gx, sy * 1.1, top_z + 1.0), (gx, sy * 1.1, top_z + 2.05), 0.032, "mk_gunmetal", segs=8, bucket="smooth")
    for sy in (-1.0, 1.0):
        b.tube((-7.6, sy * 1.1, top_z + 2.05), (7.6, sy * 1.1, top_z + 2.05), 0.038, "mk_gunmetal", segs=10, bucket="smooth")
    # Central Rolling Bridge-Crane Hoist Trolley Car at X = +1.8m!
    b.chamfer_box((1.8, 0.0, top_z - 0.95), (2.6, 2.2, 1.15), cut=0.10, mat="mk_hazard_yellow", bucket="heavy")
    b.cylinder((1.8, 0.0, top_z - 1.55), 0.36, 1.4, "mk_gunmetal", segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    for sy in (-0.42, 0.42):
        b.tube((1.8, sy, top_z - 1.55), (1.8, sy, top_z - 3.65), 0.030, "mk_chrome", segs=8, bucket="smooth")
    b.chamfer_box((1.8, 0.0, top_z - 3.85), (0.85, 1.15, 0.55), cut=0.06, mat="mk_gunmetal", bucket="mech")

    # 3. Twin Articulated Multi-Jointed Hydraulic Starship Repair / Welding Service Arms!
    for sx in (-1.0, 1.0):
        sh_x = sx * 5.2
        sh_z = top_z - 0.95
        # Slewing shoulder turret
        b.cylinder((sh_x, -0.5, sh_z), 0.58, 0.85, "mk_gunmetal", segs=18, bucket="mech")
        # Upper boom arm angling inward & down
        elb = Vector((sh_x - sx * 1.85, -1.65, sh_z - 2.35))
        b.beam((sh_x, -0.5, sh_z - 0.25), tuple(elb), 0.34, 0.38, "mk_accent_paint", bucket="mech")
        # Chrome hydraulic actuator cylinder bracing upper arm
        b.tube((sh_x + sx * 0.35, -0.15, sh_z - 0.55), (elb.x + sx * 0.35, elb.y + 0.35, elb.z + 0.45),
               0.075, "mk_chrome", segs=12, bucket="smooth")
        b.cylinder(tuple(elb), 0.34, 0.62, "mk_gunmetal", segs=16, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
        # Forearm angling down to welding/diagnostic head at Z = 6.8m (safely clear above Wyvern hull!)
        wrist = Vector((elb.x - sx * 0.85, elb.y - 1.25, elb.z - 1.65))
        b.beam(tuple(elb), tuple(wrist), 0.24, 0.26, "mk_armor_hull", bucket="mech")
        # Articulated floodlight & laser-welding sensor pod at wrist!
        b.chamfer_box(tuple(wrist), (0.78, 0.92, 0.56), cut=0.06, mat="mk_gunmetal", bucket="mech")
        b.box((wrist.x, wrist.y - 0.48, wrist.z - 0.08), (0.62, 0.08, 0.28), "mk_emissive_warm", bucket="raw")
        b.cylinder((wrist.x - sx * 0.22, wrist.y - 0.52, wrist.z - 0.25), 0.075, 0.32, "mk_emissive_cyan", segs=12, bucket="raw",
                   rot=(math.pi * 0.4, 0.0, 0.0))

    # 4. Hanging Curved Bezier Fuel & Plasma Umbilical Hoses + High-Power Welding Floodlight Banks + Signage!
    for hx_s in (-6.2, 6.2):
        b.bezier_hose(
            (hx_s, 0.55, top_z - 0.85), (hx_s * 0.92, -0.85, 7.6),
            (hx_s * 0.98, 0.45, 5.2), (hx_s * 1.06, -0.25, 2.8),
            radius=0.075, segs=22, ring_segs=10, mat="mk_upholstery", clamp_mat="mkf_brass_copper", n_clamps=3,
        )
        b.bezier_hose(
            (hx_s * 0.94, -0.55, top_z - 0.85), (hx_s * 0.84, -1.35, 7.2),
            (hx_s * 0.90, -0.15, 4.9), (hx_s * 1.02, -0.65, 3.1),
            radius=0.055, segs=20, ring_segs=10, mat="mk_accent_red", clamp_mat="mk_chrome", n_clamps=2,
        )
    # 4 Overhead Quad-LED Gantry Floodlight Rigs + Crisp Bay Signage!
    for fx in (-4.8, -1.6, 1.6, 4.8):
        b.chamfer_box((fx, -1.78, top_z - 0.72), (1.45, 0.42, 0.52), cut=0.05, mat="mk_gunmetal", bucket="mech",
                      rot=(math.radians(32), 0.0, 0.0))
        b.box((fx, -1.96, top_z - 0.84), (1.22, 0.08, 0.32), "mk_emissive_warm", bucket="raw", rot=(math.radians(32), 0.0, 0.0))
    for fy, facing, reg in ((-1.92, "-Y", "hangar_bay_01"), (1.92, "+Y", "mag_lock_deck")):
        b.chamfer_box((0.0, fy, top_z + 0.15), (4.4, 0.24, 1.42), cut=0.08, mat="mk_gunmetal", bucket="plate", axis="Y")
        b.atlas_quad((0.0, fy - 0.14 if facing == "-Y" else fy + 0.14, top_z + 0.15), 3.95, 1.12,
                     atlas="signage", region=reg, facing=facing)

    # 5. Wave 6A Tier-3 Repair Gantry Mechanical & Fastener Detailing
    #    Preserves central docking bay arch (X in [-6.5, +6.5], Z in [0, 7.0]) AND z_min == 0.000!
    pal = SH3_TIER3_PALETTE
    for sx in (-1.0, 1.0):
        lx = sx * hx
        # Base switchgear, bolted anchor plates, gussets, tie-down D-rings & cooling packs (strictly Z >= 0.05m!)
        t3.add_recessed_hex_bolt_plate(
            b, (lx, -2.72, 0.45), width=1.15, height=0.58, thick=0.04, cols=3, rows=2, bolt_r=0.018,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=pal,
        )
        t3.add_gusset_bracket_rib(
            b, (lx - sx * 0.65, -1.85, 1.25), length=0.72, height=0.68, thick=0.05, flange_w=0.14,
            rot=(0.0, 0.0, 0.0 if sx < 0 else math.pi), mat="frame", flange_mat="gunmetal",
            bolt_mat="brass", palette=pal,
        )
        t3.add_tie_down_d_ring_recess(
            b, (lx - sx * 0.55, 1.85, 0.85), size=0.42, depth=0.06, ring_r=0.12,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="brass", hazard_mat="hazard", palette=pal,
        )
        t3.add_industrial_toggle_breaker_panel(
            b, (lx - sx * 0.36, 0.65, 1.85), width=0.54, height=0.66, depth=0.14, cols=3, rows=2,
            rot=(0.0, 0.0, math.pi * 0.5 if sx < 0 else -math.pi * 0.5),
            panel_mat="gunmetal", frame_mat="frame", lever_mat="brass", guard_mat="accent", led_mat="emi_cyan", palette=pal,
        )
        t3.add_cable_gland_junction_box(
            b, (lx - sx * 0.36, -0.65, 1.85), width=0.44, height=0.54, depth=0.16, glands_bottom=3, glands_side=2,
            rot=(0.0, 0.0, math.pi * 0.5 if sx < 0 else -math.pi * 0.5),
            box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_amber", palette=pal,
        )
        t3.add_flanged_pipe_elbow_manifold(
            b, (lx + sx * 0.55, 1.45, 2.35), pipe_r=0.12, bend_r=0.26, angle_deg=90.0, bolt_count=6,
            pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
        )
        t3.add_rotary_handwheel_valve(
            b, (lx + sx * 0.55, 1.95, 1.85), radius=0.20, spokes=4, stem_h=0.16, rot=(math.pi * 0.5, 0.0, 0.0),
            wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
        )
        t3.add_cooling_fin_heatsink_block(
            b, (lx + sx * 0.32, 0.0, 3.45), width=0.52, depth=1.15, height=0.88, fin_count=8,
            fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="frame", palette=pal,
        )
        # Telescoping hydraulic actuator cylinders & braided umbilical looms on articulated service arms
        sh_x, sh_z = sx * 5.2, top_z - 0.95
        elb = (sh_x - sx * 1.85, -1.65, sh_z - 2.35)
        t3.add_telescoping_hydraulic_piston(
            b, (sh_x + sx * 0.52, -0.25, sh_z - 0.35), (elb[0] + sx * 0.25, elb[1] + 0.25, elb[2] + 0.25),
            barrel_r=0.09, extend_frac=0.55, stages=2,
            barrel_mat="gunmetal", collar_mat="accent", rod_mat="brass", seal_mat="dark", palette=pal,
        )
        t3.add_braided_hose_loom(
            b, (lx - sx * 0.2, 0.8, 5.6), (lx - sx * 0.8, 0.2, 7.6), (lx - sx * 1.4, -0.4, 9.2), (sh_x, -0.5, sh_z),
            radius=0.040, strands=3, segs=16, ring_segs=8, n_clamps=3,
            hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
        )
        t3.add_fresnel_strobe_beacon(
            b, (lx, -1.45, top_z + 1.15), radius=0.16, height=0.34, guard_posts=4,
            base_mat="gunmetal", cage_mat="frame", reflector_mat="brass", emitter_mat="emi_amber", palette=pal,
        )
    # Bridge trolley rivet seam & louvered cooling unit
    t3.add_rivet_seam_strip(
        b, (-6.8, -1.85, top_z - 0.85), (6.8, -1.85, top_z - 0.85), width=0.14, thick=0.03, pitch=0.45, rivet_r=0.016,
        up=(0.0, -1.0, 0.0), strip_mat="frame", groove_mat="dark", rivet_mat="brass", palette=pal,
    )
    t3.add_angled_louver_vent_grille(
        b, (1.8, -1.12, top_z - 0.95), width=1.65, height=0.68, depth=0.12, blade_count=5, angle_deg=26.0,
        frame_mat="gunmetal", blade_mat="hull", plenum_mat="dark", bolt_mat="brass", palette=pal,
    )


# ===========================================================================
# MODULE 10: `sh3_water_cistern_silo_14m`
# 14.5m tall weathered pressurized moisture-cistern & pipe manifold tower on tripod legs
# ===========================================================================
def build_sh3_water_cistern_silo_14m(b: ShantyV3Builder) -> None:
    """14.5m tall weathered pressurized water-cistern silo on angled tripod legs w/ spiral ladder cage & manifold."""
    # 1. Ground Concrete Pump Pad & 3 Massive Angled Tripod H-Beam Steel Legs (Z = -1.8..+7.4m)
    b.cylinder((0.0, 0.0, -0.75), 4.25, 1.65, "mk_concrete", segs=12, bucket="macro_heavy")
    leg_angles = [math.radians(30 + i * 120) for i in range(3)]
    for a in leg_angles:
        ca, sa = math.cos(a), math.sin(a)
        b.chamfer_box((ca * 3.55, sa * 3.55, 0.35), (1.35, 1.35, 0.95), cut=0.12, mat="mk_gunmetal", bucket="heavy", rot=(0.0, 0.0, a))
        b.bolt_circle((ca * 3.55, sa * 3.55, 0.85), 0.45, 6, bolt_r=0.04, mat="mk_chrome")
        b.ibeam((ca * 3.50, sa * 3.50, 0.65), (ca * 2.48, sa * 2.48, 7.6),
                depth=0.44, flange_w=0.38, mat="mk_steel_frame", bucket="mech", roll_deg=math.degrees(a))
    # 3 Tiers of Horizontal Tension Rings & Diagonal X-Tie Bracing connecting the 3 tripod legs!
    for z_lo, r_lo, z_hi, r_hi in ((1.2, 3.42, 3.6, 3.06), (3.6, 3.06, 6.2, 2.68)):
        b.ring((0.0, 0.0, z_hi), r_hi + 0.18, r_hi - 0.14, 0.28, "mk_gunmetal", segs=18, bucket="mech")
        for i in range(3):
            a0, a1 = leg_angles[i], leg_angles[(i + 1) % 3]
            p00 = (math.cos(a0) * r_lo, math.sin(a0) * r_lo, z_lo)
            p10 = (math.cos(a1) * r_lo, math.sin(a1) * r_lo, z_lo)
            p01 = (math.cos(a0) * r_hi, math.sin(a0) * r_hi, z_hi)
            p11 = (math.cos(a1) * r_hi, math.sin(a1) * r_hi, z_hi)
            b.tube(p00, p11, 0.068, "mk_steel_frame", segs=10, bucket="smooth")
            b.tube(p10, p01, 0.068, "mk_steel_frame", segs=10, bucket="smooth")

    # 2. Giant Weathered Pressurized Water Cistern Silo Tank (Z = 5.4..12.8m, R = 2.65m)!
    silo_prof = [
        (0.10, 5.25), (1.35, 5.50), (2.35, 6.15), (2.68, 6.95),
        (2.68, 11.15), (2.42, 11.95), (1.55, 12.55), (0.55, 12.80), (0.08, 12.88),
    ]
    b.lathe(silo_prof, center=(0.0, 0.0, 0.0), segs=32, mat="mk_armor_hull", bucket="smooth", closed=False)
    # 5 Bolted Steel Structural Hoop Bands + Accent Rust/Ochre Banding around the cistern barrel!
    for hz, hmat in ((7.05, "mk_gunmetal"), (8.10, "mk_accent_paint"), (9.15, "mk_gunmetal"),
                     (10.20, "mk_accent_blue"), (11.10, "mk_gunmetal")):
        b.ring((0.0, 0.0, hz), 2.78, 2.66, 0.24, hmat, segs=32, bucket="mech")
        for bi in range(12):
            ba = bi * math.pi / 6.0
            b.hex_bolt((math.cos(ba) * 2.80, math.sin(ba) * 2.80, hz),
                       rot=(math.pi * 0.5, 0.0, ba + math.pi * 0.5), radius=0.042, height=0.03, mat="mk_chrome")

    # Twin Caged Opaque Glowing Water-Level Sight Gauges + Brass Collar Rings on front (-Y) (ZERO translucent mk_glass!)
    for sx in (-0.42, 0.42):
        b.cylinder((sx, -2.88, 8.85), 0.075, 3.15, "mk_emissive_cyan", segs=14, bucket="raw")
        b.cylinder((sx, -2.80, 9.10), 0.095, 3.55, "sh3_dark_recess", segs=12, bucket="mech")
        for g_ang in (-0.55, 0.55):
            gx_bar = sx + math.sin(g_ang) * 0.115
            gy_bar = -2.88 - math.cos(g_ang) * 0.115
            b.tube((gx_bar, gy_bar, 7.35), (gx_bar, gy_bar, 10.85), 0.016, "mk_gunmetal", segs=8, bucket="fine")
        for gz in (7.4, 8.25, 9.1, 9.95, 10.8):
            b.ring((sx, -2.88, gz), 0.14, 0.105, 0.06, "mkf_brass_copper", segs=12, bucket="fine")
            b.tube((sx, -2.88, gz), (sx, -2.65, gz), 0.04, "mkf_brass_copper", segs=8, bucket="smooth")

    # 3. Ground-Level Pressurized Pipe Manifold Skid, Central Riser Column & Red Shutoff Handwheels!
    b.tube((0.0, 0.0, 0.0), (0.0, 0.0, 5.45), 0.42, "mk_gunmetal", segs=20, bucket="smooth")
    b.flange_joint((0.0, 0.0, 2.2), (0.0, 0.0, 0.0), 0.42, mat="mk_steel_frame", bolt_count=10)
    b.flange_joint((0.0, 0.0, 4.2), (0.0, 0.0, 0.0), 0.42, mat="mk_steel_frame", bolt_count=10)
    for pa, pr, pmat in ((math.radians(-65), 0.18, "mkf_brass_copper"), (math.radians(-115), 0.16, "mk_accent_paint")):
        ca, sa = math.cos(pa), math.sin(pa)
        b.tube((ca * 0.85, sa * 0.85, 0.15), (ca * 1.45, sa * 1.45, 6.1), pr, pmat, segs=14, bucket="smooth")
        b.tube((ca * 0.85, sa * 0.85, 1.35), (ca * 2.65, sa * 2.65, 1.35), pr, pmat, segs=12, bucket="smooth")
        b.handwheel_valve((ca * 2.1, sa * 2.1, 1.65), radius=0.28, mat="mk_accent_red")
        b.pressure_gauge((ca * 1.65, sa * 1.65 - 0.18, 1.95), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.14, glow_mat="mk_emissive_cyan")

    # 4. External Steel Service Ladder + Circular Safety Cage + Cantilevered Crown Catwalk & Condenser Fin Spire!
    b.tube((2.98, -0.35, 0.1), (2.98, -0.35, 11.8), 0.042, "mk_steel_frame", segs=10, bucket="smooth")
    b.tube((2.98,  0.35, 0.1), (2.98,  0.35, 11.8), 0.042, "mk_steel_frame", segs=10, bucket="smooth")
    for rz in range(1, 30):
        z = rz * 0.39
        b.tube((2.98, -0.35, z), (2.98, 0.35, z), 0.025, "mk_chrome", segs=8, bucket="smooth")
        if rz >= 6 and rz % 3 == 0:
            b.ring((3.45, 0.0, z), 0.58, 0.52, 0.06, "mk_gunmetal", segs=16, bucket="fine")
    # Circular Crown Service Catwalk Deck at Z = 11.4m with stanchions & twin guardrails!
    b.ring((0.0, 0.0, 11.4), 3.65, 2.55, 0.14, "mk_grate", segs=24, bucket="mech")
    for ci in range(12):
        ca = ci * math.pi / 6.0
        b.beam((math.cos(ca) * 2.65, math.sin(ca) * 2.65, 10.4), (math.cos(ca) * 3.58, math.sin(ca) * 3.58, 11.35),
               0.10, 0.12, "mk_gunmetal", bucket="mech")
        b.tube((math.cos(ca) * 3.58, math.sin(ca) * 3.58, 11.4), (math.cos(ca) * 3.58, math.sin(ca) * 3.58, 12.52),
               0.032, "mk_steel_frame", segs=8, bucket="smooth")
    b.ring((0.0, 0.0, 12.52), 3.62, 3.54, 0.06, "mk_gunmetal", segs=24, bucket="mech")
    b.ring((0.0, 0.0, 11.98), 3.60, 3.55, 0.04, "mk_chrome", segs=24, bucket="fine")

    # Atmospheric Moisture-Condenser Fin Crown Spire (Z = 12.8..14.8m) w/ amber beacon!
    b.cylinder((0.0, 0.0, 13.7), 0.38, 1.8, "mk_gunmetal", segs=16, bucket="smooth")
    for fi in range(8):
        fa = fi * math.pi * 0.25
        b.chamfer_box((math.cos(fa) * 0.85, math.sin(fa) * 0.85, 13.7), (1.05, 0.07, 1.45), cut=0.02,
                      mat="mkf_brass_copper" if fi % 2 == 0 else "mk_armor_hull", bucket="mech", rot=(0.0, 0.0, fa))
    b.sphere((0.0, 0.0, 14.85), 0.18, "mk_emissive_amber", u_segs=14, v_segs=10, bucket="raw")

    # 5. Wave 6A Tier-3 Desert Moisture-Cistern Mechanical, Valve & Patched Tank Detailing
    pal = SH3_TIER3_PALETTE
    # Tripod base machined anchor flanges, ground sump grate, flanged pump manifolds, valves & control cabinet
    for a in leg_angles:
        ca, sa = math.cos(a), math.sin(a)
        t3.add_machined_anchor_flange(
            b, (ca * 3.50, sa * 3.50, 0.82), outer_r=0.52, inner_r=0.22, height=0.20, bolt_count=8, gusset_count=4,
            mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
        )
    t3.add_machined_anchor_flange(
        b, (0.0, 0.0, 0.10), outer_r=0.72, inner_r=0.42, height=0.22, bolt_count=8, gusset_count=4,
        mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_grated_trench_frame(
        b, (0.0, -2.15, 0.09), length=2.45, width=0.85, depth=0.06, bar_pitch=0.16,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="brass", palette=pal,
    )
    for pa in (math.radians(-65), math.radians(-115)):
        ca, sa = math.cos(pa), math.sin(pa)
        t3.add_flanged_pipe_elbow_manifold(
            b, (ca * 1.15, sa * 1.15, 1.35), pipe_r=0.16, bend_r=0.32, angle_deg=90.0, bolt_count=6,
            rot=(0.0, 0.0, pa), pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
        )
        t3.add_rotary_handwheel_valve(
            b, (ca * 2.55, sa * 2.55, 1.35), radius=0.24, spokes=4, stem_h=0.18,
            wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
        )
    t3.add_braided_hose_loom(
        b, (-0.75, -1.55, 1.35), (-1.45, -2.15, 2.65), (-1.25, -2.35, 4.35), (-0.42, -2.65, 6.45),
        radius=0.040, strands=3, segs=16, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, (0.0, 1.15, 1.65), width=0.58, height=0.72, depth=0.18, cols=3, rows=2, rot=(0.0, 0.0, math.pi),
        panel_mat="gunmetal", frame_mat="frame", lever_mat="brass", guard_mat="accent", led_mat="emi_cyan", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (0.85, 1.15, 1.65), width=0.44, height=0.56, depth=0.16, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass",
        led_mat="emi_amber", palette=pal,
    )
    # Bolted scrap repair patches, inspection hatch plate, vertical rivet seams & condenser cooling heatsink on tank belly
    for ang_p in (math.radians(40), math.radians(160), math.radians(240)):
        ca, sa = math.cos(ang_p), math.sin(ang_p)
        t3.add_corrugated_ribbed_sheet_panel(
            b, (ca * 2.72, sa * 2.72, 9.15), width=1.45, height=1.35, depth=0.06, ribs=6,
            rot=(0.0, 0.0, ang_p + math.pi * 0.5), sheet_mat="hull", frame_mat="gunmetal",
            rivet_mat="brass", palette=pal,
        )
    t3.add_recessed_hex_bolt_plate(
        b, (0.0, 2.74, 8.65), width=0.92, height=0.72, thick=0.04, cols=3, rows=2, bolt_r=0.020,
        rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=pal,
    )
    t3.add_rivet_seam_strip(
        b, (-2.72, 0.0, 7.1), (-2.72, 0.0, 11.1), width=0.14, thick=0.03, pitch=0.32, rivet_r=0.016,
        up=(-1.0, 0.0, 0.0), strip_mat="frame", groove_mat="dark", rivet_mat="brass", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, (0.0, -2.85, 12.15), width=1.15, depth=0.45, height=0.72, fin_count=8,
        fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="frame", palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, (0.0, 0.0, 14.55), radius=0.18, height=0.38, guard_posts=4,
        base_mat="gunmetal", cage_mat="frame", reflector_mat="brass", emitter_mat="emi_amber", palette=pal,
    )


# ===========================================================================
# MODULE 11: `sh3_bazaar_canopy_vault_12m`
# Sweeping tensioned multi-bay catenary sun-sail frame (12m x 12m) casting dappled desert light
# ===========================================================================
def build_sh3_bazaar_canopy_vault_12m(b: ShantyV3Builder) -> None:
    """12m x 12m sweeping tensioned multi-bay catenary sun-sail pavilion casting dramatic dappled desert sunlight."""
    # 1. Four Raked Forged Steel Corner Mast Poles (X = +-5.6m, Y = +-5.6m, Z = -0.8..+6.6m)
    mast_corners = [(-5.6, -5.6), (5.6, -5.6), (5.6, 5.6), (-5.6, 5.6)]
    mast_tops: list[Vector] = []
    for mx, my in mast_corners:
        sx = 1.0 if mx > 0 else -1.0
        sy = 1.0 if my > 0 else -1.0
        top = Vector((mx + sx * 0.65, my + sy * 0.65, 6.55))
        mast_tops.append(top)
        # Heavy bolted concrete/steel tripod mast foot
        b.chamfer_box((mx, my, 0.22), (0.92, 0.92, 0.56), cut=0.10, mat="mkf_sandstone", bucket="heavy")
        b.chamfer_box((mx, my, 0.55), (0.62, 0.62, 0.24), cut=0.06, mat="mk_gunmetal", bucket="mech")
        b.bolt_circle((mx, my, 0.68), 0.24, 4, bolt_r=0.024, mat="mk_chrome")
        # Tapered forged steel mast tube + forged spreader collar + crown finial
        b.tube((mx, my, 0.55), tuple(top), 0.14, "mk_steel_frame", segs=16, bucket="smooth", r1=0.085)
        for rz in (2.2, 4.2, 5.85):
            pt = Vector((mx, my, 0.55)).lerp(top, (rz - 0.55) / 6.0)
            b.ring(tuple(pt), 0.18, 0.11, 0.14, "mkf_brass_copper", segs=14, bucket="mech")
        # Tensioned guy-wire anchor cable plunging outward to rock anchor pin
        b.tube(tuple(top - Vector((0, 0, 0.25))), (mx + sx * 1.45, my + sy * 1.45, 0.05), 0.025, "mk_chrome", segs=8, bucket="smooth")
        b.chamfer_box((mx + sx * 1.45, my + sy * 1.45, 0.12), (0.32, 0.32, 0.26), cut=0.04, mat="mk_gunmetal", bucket="mech")
        # Hanging warm amber market lantern dangling from each mast spreader arm!
        arm_end = Vector((mx - sx * 0.72, my - sy * 0.72, 4.35))
        b.tube((mx + sx * 0.22, my + sy * 0.22, 4.55), tuple(arm_end), 0.034, "mk_gunmetal", segs=8, bucket="smooth")
        b.cylinder((arm_end.x, arm_end.y, arm_end.z - 0.24), 0.14, 0.34, "mk_emissive_amber", segs=14, bucket="raw")
        b.lathe([(0.03, 0.12), (0.26, 0.0)], center=(arm_end.x, arm_end.y, arm_end.z - 0.05),
                segs=14, mat="mkf_brass_copper", bucket="smooth", closed=False)

    # 2. Central Elevated Timber-and-Steel Ridge Spar Arch + Diagonal Crossing Tension Cables!
    b.tube(tuple(mast_tops[0]), tuple(mast_tops[2]), 0.035, "mk_chrome", segs=10, bucket="smooth")
    b.tube(tuple(mast_tops[1]), tuple(mast_tops[3]), 0.035, "mk_chrome", segs=10, bucket="smooth")
    # Perimeter tension cables & turnbuckles
    for i in range(4):
        p0, p1 = mast_tops[i], mast_tops[(i + 1) % 4]
        b.tube(tuple(p0), tuple(p1), 0.032, "mk_chrome", segs=10, bucket="smooth")
        mid = p0.lerp(p1, 0.14)
        b.cylinder(tuple(mid), 0.068, 0.36, "mkf_brass_copper", segs=10, bucket="fine",
                   rot=tuple((p1 - p0).normalized().to_track_quat("Z", "Y").to_euler()))
    # Twin curved timber ridge spreader poles across the vault
    for ry in (-2.75, 2.75):
        b.tube((-5.5, ry, 5.55), (5.5, ry, 5.55), 0.085, "mkf_weathered_wood", segs=12, bucket="smooth")
        b.ring((-5.5, ry, 5.55), 0.12, 0.08, 0.18, "mk_gunmetal", segs=12, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring(( 5.5, ry, 5.55), 0.12, 0.08, 0.18, "mk_gunmetal", segs=12, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))

    # 3. Four Overlapping Hyperbolic-Paraboloid Catenary Woven Sun-Sails (with Intentional Desert Sunlight Slits!)
    sail_specs = [
        ((-2.85, -2.75, 5.42), 5.35, 5.15, "mkf_canvas_tarp",  +0.36, -0.35),
        ((+2.85, -2.75, 5.56), 5.35, 5.15, "mkf_canvas_cream", -0.36, -0.25),
        ((-2.85, +2.75, 5.56), 5.35, 5.15, "mkf_canvas_cream", -0.36, +0.25),
        ((+2.85, +2.75, 5.42), 5.35, 5.15, "mkf_canvas_tarp",  +0.36, +0.35),
    ]
    for sc, sw, sd, smat, twist, slope in sail_specs:
        b.catenary_cloth(
            width=sw, depth=sd, sag_x=0.34, sag_y=0.24, slope_z=slope,
            ripple_amp=0.042, thick=0.024, nx=20, ny=16, center=sc,
            mat=smat, scallop_x=0.22, saddle_twist=twist,
        )
        # Brass grommet rings & tension lashing lines at each sail corner
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                gx = sc[0] + sx * (sw * 0.48)
                gy = sc[1] + sy * (sd * 0.48)
                gz = sc[2] + twist * sx * sy * 0.7
                b.ring((gx, gy, gz), 0.11, 0.06, 0.04, "mkf_brass_copper", segs=12, bucket="fine")

    # Central Suspended Bazaar String-Light Festoon Ring hanging under the sun-sail junction!
    b.ring((0.0, 0.0, 4.45), 1.45, 1.36, 0.08, "mk_gunmetal", segs=20, bucket="mech")
    for li in range(8):
        la = li * math.pi * 0.25
        lx, ly = math.cos(la) * 1.40, math.sin(la) * 1.40
        b.tube((lx, ly, 4.45), (lx, ly, 4.10), 0.014, "mk_gunmetal", segs=6, bucket="fine")
        b.sphere((lx, ly, 4.00), 0.095, "mk_emissive_warm" if li % 2 == 0 else "mk_emissive_amber",
                 u_segs=10, v_segs=8, bucket="raw")

    # 4. Wave 6A Tier-3 Mos Eisley Bazaar Canopy Rigging, Mast Hardware & Weather-Shield Detailing
    #    Preserves entire open market floor beneath canopy (X,Y in [-5.0, +5.0], Z in [0, 3.8]) 100% clear!
    pal = SH3_TIER3_PALETTE
    for ci, (mx, my) in enumerate(mast_corners):
        sx = 1.0 if mx > 0 else -1.0
        sy = 1.0 if my > 0 else -1.0
        top = mast_tops[ci]
        # Heavy bolted mast anchor flange, gusset brackets, splice plates & guy-wire tie-down D-rings
        t3.add_machined_anchor_flange(
            b, (mx, my, 0.66), outer_r=0.38, inner_r=0.14, height=0.18, bolt_count=8, gusset_count=4,
            mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
        )
        t3.add_tie_down_d_ring_recess(
            b, (mx + sx * 1.45, my + sy * 1.45, 0.24), size=0.34, depth=0.05, ring_r=0.10,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="brass", hazard_mat="hazard", palette=pal,
        )
        t3.add_gusset_bracket_rib(
            b, (mx - sx * 0.25, my - sy * 0.25, 4.35), length=0.62, height=0.58, thick=0.04, flange_w=0.12,
            rot=(0.0, 0.0, math.atan2(-sy, -sx)), mat="frame", flange_mat="gunmetal", bolt_mat="brass", palette=pal,
        )
        t3.add_recessed_hex_bolt_plate(
            b, (mx + sx * 0.14, my, 2.25), width=0.32, height=0.46, thick=0.032, cols=2, rows=3, bolt_r=0.014,
            rot=(0.0, sx * math.pi * 0.5, 0.0), plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=pal,
        )
        # Caged bazaar mast lantern & weathered power junction box + braided cable climbing mast
        arm_end = (mx - sx * 0.72, my - sy * 0.72, 4.05)
        t3.add_fresnel_strobe_beacon(
            b, arm_end, radius=0.14, height=0.30, guard_posts=4, rot=(math.pi, 0.0, 0.0),
            base_mat="gunmetal", cage_mat="brass", reflector_mat="brass", emitter_mat="emi_amber", palette=pal,
        )
        t3.add_cable_gland_junction_box(
            b, (mx, my - sy * 0.22, 1.55), width=0.34, height=0.44, depth=0.14, glands_bottom=3, glands_side=2,
            rot=(0.0, 0.0, 0.0 if sy > 0 else math.pi), box_mat="frame", lid_mat="gunmetal",
            gasket_mat="dark", gland_mat="brass", led_mat="emi_amber", palette=pal,
        )
        t3.add_braided_hose_loom(
            b, (mx, my - sy * 0.18, 1.80), (mx + sx * 0.12, my + sy * 0.02, 3.15),
            (mx + sx * 0.30, my + sy * 0.25, 4.65), (top.x - sx * 0.25, top.y - sy * 0.25, 5.75),
            radius=0.028, strands=3, segs=14, ring_segs=8, n_clamps=3,
            hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
        )
        # Patched corrugated scrap-metal corner rain-deflector plates tucked under mast caps (horizontal canopy!)
        t3.add_corrugated_ribbed_sheet_panel(
            b, (mx - sx * 0.85, my - sy * 0.85, 5.88), width=1.45, height=1.25, depth=0.05, ribs=6,
            rot=(math.pi * 0.5 + sy * 0.14, -sx * 0.14, 0.0), sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
        )
        # Twin frayed awning tension struts & brass grommets rigging corner masts to outer sail edges!
        t3.add_awning_tension_strut_and_grommet(
            b, (top.x, top.y, 6.20), (mx - sx * 0.45, my - sy * 0.45, 5.45), strut_r=0.032, wire_r=0.014,
            mat="frame", hardware_mat="gunmetal", grommet_mat="brass", bracket_mat="dark", palette=pal,
        )
        t3.add_awning_tension_strut_and_grommet(
            b, (mx + sx * 0.22, my + sy * 0.22, 4.95), (mx - sx * 1.45, my - sy * 0.35, 5.42), strut_r=0.028, wire_r=0.012,
            mat="wood", hardware_mat="gunmetal", grommet_mat="brass", bracket_mat="dark", palette=pal,
        )
        t3.add_awning_tension_strut_and_grommet(
            b, (mx + sx * 0.22, my + sy * 0.22, 4.95), (mx - sx * 0.35, my - sy * 1.45, 5.42), strut_r=0.028, wire_r=0.012,
            mat="wood", hardware_mat="gunmetal", grommet_mat="brass", bracket_mat="dark", palette=pal,
        )
    # Central overhead lantern festoon collar gussets & rivet strips along timber ridge spars
    for ry in (-2.75, 2.75):
        t3.add_rivet_seam_strip(
            b, (-4.8, ry, 5.64), (4.8, ry, 5.64), width=0.10, thick=0.024, pitch=0.45, rivet_r=0.014,
            up=(0.0, 0.0, 1.0), strip_mat="frame", groove_mat="dark", rivet_mat="brass", palette=pal,
        )
    t3.add_industrial_toggle_breaker_panel(
        b, (-5.6, -5.22, 1.55), width=0.42, height=0.52, depth=0.14, cols=2, rows=2, rot=(0.0, 0.0, math.pi),
        panel_mat="gunmetal", frame_mat="frame", lever_mat="brass", guard_mat="accent", led_mat="emi_amber", palette=pal,
    )


# ===========================================================================
# MODULE 12: `sh3_cliff_retaining_bastion_16m`
# Heavy 16m wide x 12m tall battered canyon-rock retaining anchor wall (Z = -12.0..0.0)
# ===========================================================================
def build_sh3_cliff_retaining_bastion_16m(b: ShantyV3Builder) -> None:
    """16m wide x 12m tall battered canyon-rock anchor retaining wall w/ stepped piers, alcoves & bolted tie-backs."""
    # Pivot at TOP CENTER (Z = 0.0), descending solidly to Z = -12.2m so every cliff building anchors naturally!
    # 1. Main Battered Cyclopean Sandstone & Brutalist Concrete Retaining Wall Mass
    b.tapered_prism(
        [(-8.2, -4.6), (8.2, -4.6), (8.2, 3.6), (-8.2, 3.6)],
        [(-8.0, -2.2), (8.0, -2.2), (8.0, 3.6), (-8.0, 3.6)],
        -12.2, 0.0, mat="mkf_sandstone", bucket="macro_heavy",
    )
    # Stepped concrete upper coping terrace & safety curb lip at Z = -0.5..+0.35m
    b.chamfer_box((0.0, 0.65, -0.25), (16.4, 6.2, 0.72), cut=0.10, mat="mk_concrete", bucket="heavy")
    b.chamfer_box((0.0, -2.35, 0.24), (16.2, 0.68, 0.56), cut=0.08, mat="mk_gunmetal", bucket="plate")

    # 2. Five Monumental Sloped Buttress Counterfort Piers w/ Bolted Steel Rock Tie-Back Anchor Plates!
    for bx in (-7.2, -3.6, 0.0, 3.6, 7.2):
        b.tapered_prism(
            [(bx - 0.78, -5.6), (bx + 0.78, -5.6), (bx + 0.85, -3.8), (bx - 0.85, -3.8)],
            [(bx - 0.52, -2.6), (bx + 0.52, -2.6), (bx + 0.62, -1.6), (bx - 0.62, -1.6)],
            -12.2, -0.35, mat="mk_concrete", bucket="macro_heavy",
        )
        # Bolted steel structural strapping & tension tie-back anchor medallions at Z = -3.2, -6.8, -10.0m!
        for tz in (-3.2, -6.8, -9.8):
            frac = (-tz) / 12.2
            ty = -2.6 - frac * 3.0
            b.chamfer_box((bx, ty, tz), (1.15, 0.28, 0.92), cut=0.08, mat="mk_gunmetal", bucket="plate",
                          rot=(math.radians(-14), 0.0, 0.0))
            b.bolt_circle((bx, ty - 0.16, tz), 0.34, 6, rot=(math.pi * 0.5 - math.radians(14), 0.0, 0.0),
                          bolt_r=0.042, mat="mk_chrome")
            b.cylinder((bx, ty - 0.20, tz), 0.14, 0.26, "mk_steel_frame", segs=12, bucket="mech",
                       rot=(math.pi * 0.5 - math.radians(14), 0.0, 0.0))
        # Vertical steel drainage scupper pipe tucked beside each pier
        b.tube((bx + 0.72, -2.4, -0.4), (bx + 0.72, -4.6, -11.6), 0.11, "mk_steel_frame", segs=12, bucket="smooth")

    # 3. Four Deeply Recessed Utility / Storage Alcoves w/ Grated Security Gates & Glowing Service Lamps!
    for ax in (-5.4, -1.8, 1.8, 5.4):
        # Upper utility alcove (Z = -4.2..-1.2m) w/ louvered exhaust grill
        b.chamfer_box((ax, -2.85, -2.65), (2.35, 0.68, 2.35), cut=0.12, mat="mk_gunmetal", bucket="plate", axis="Y")
        b.box((ax, -2.75, -2.65), (1.92, 0.18, 1.92), "mk_steel_dark", bucket="mech")
        b.louver_slats((ax, -3.12, -2.65), width=1.82, height=1.78, depth=0.22, count=7, mat="mk_armor_hull")
        b.box((ax, -3.22, -1.55), (1.45, 0.08, 0.10), "mk_emissive_amber", bucket="raw")

        # Lower salvage storage alcove (Z = -11.4..-7.8m) w/ security grate bars & warm service lamp!
        b.chamfer_box((ax, -4.25, -9.6), (2.55, 0.92, 3.35), cut=0.14, mat="mk_gunmetal", bucket="heavy", axis="Y")
        b.box((ax, -3.95, -9.6), (2.05, 0.22, 2.85), "mk_steel_dark", bucket="mech")
        for gx in (-0.75, -0.38, 0.0, 0.38, 0.75):
            b.tube((ax + gx, -4.52, -11.0), (ax + gx, -4.52, -8.15), 0.032, "mk_steel_frame", segs=8, bucket="smooth")
        b.cylinder((ax, -4.42, -8.35), 0.14, 0.22, "mk_emissive_warm", segs=12, bucket="raw")

    # 4. Horizontal Bolted Canyon Utility Pipe Manifold spanning the bastion face at Z = -5.8m!
    for pz, pr, pmat in ((-5.45, 0.18, "mk_accent_paint"), (-6.05, 0.15, "mkf_brass_copper")):
        b.tube((-8.1, -3.85, pz), (8.1, -3.85, pz), pr, pmat, segs=14, bucket="smooth")
        for fx in (-5.4, -1.8, 1.8, 5.4):
            b.flange_joint((fx, -3.85, pz), (0.0, math.pi * 0.5, 0.0), pr, mat="mk_gunmetal", bolt_count=6)

    # 5. Wave 6A Tier-3 Cliff Retaining Bastion Detailing (Eroded coping, rock tie-backs, vent cages & alcoves)
    pal = SH3_TIER3_PALETTE
    # Architectural parapet coping drip trim along upper cliff lip (Z = +0.46m, stays inside baseline Z_max=+0.52m)
    t3.add_architectural_coping_drip_trim(
        b, (0.0, -2.35, 0.44), length=15.8, width=0.62, height=0.14, joints=6,
        coping_mat="concrete", trim_mat="ceramic", drip_mat="gunmetal", cleat_mat="brass", palette=pal,
    )
    # Pier tie-back machined anchor flanges, hex bolt splice plates & gussets
    for bx in (-7.2, -3.6, 0.0, 3.6, 7.2):
        t3.add_machined_anchor_flange(
            b, (bx, -3.45, -3.2), outer_r=0.46, inner_r=0.18, height=0.18, bolt_count=6, gusset_count=4,
            rot=(math.pi * 0.5 - math.radians(14), 0.0, 0.0), mat="gunmetal", gasket_mat="dark",
            bolt_mat="brass", palette=pal,
        )
        t3.add_recessed_hex_bolt_plate(
            b, (bx, -4.32, -6.8), width=0.92, height=0.72, thick=0.04, cols=3, rows=2, bolt_r=0.018,
            rot=(math.pi * 0.5 - math.radians(14), 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass",
            recess_mat="dark", palette=pal,
        )
        t3.add_gusset_bracket_rib(
            b, (bx, -2.45, -0.82), length=0.68, height=0.64, thick=0.05, flange_w=0.14,
            rot=(0.0, 0.0, -math.pi * 0.5), mat="frame", flange_mat="gunmetal", bolt_mat="brass", palette=pal,
        )
    # Recessed utility alcoves: heavy angled exhaust louvers, lower storage gate tracks/hinges/latches & caged lamps
    for ax in (-5.4, -1.8, 1.8, 5.4):
        t3.add_angled_louver_vent_grille(
            b, (ax, -3.14, -2.65), width=1.82, height=1.68, depth=0.16, blade_count=7, angle_deg=28.0,
            frame_mat="gunmetal", blade_mat="hull", plenum_mat="dark", bolt_mat="brass", palette=pal,
        )
        t3.add_sliding_door_track_and_seal(
            b, (ax, -4.55, -8.02), length=2.25, track_w=0.14, track_h=0.12, is_overhead=True,
            track_mat="gunmetal", rail_mat="frame", seal_mat="rubber", carriage_mat="brass", palette=pal,
        )
        t3.add_hinge_knuckle_pin(
            b, (ax - 1.05, -4.56, -9.45), length=0.45, leaf_w=0.08, leaf_t=0.02, knuckle_r=0.022, knuckles=5,
            mat="gunmetal", pin_mat="brass", dark_mat="dark", palette=pal,
        )
        t3.add_compression_latch_handle(
            b, (ax + 0.98, -4.56, -9.45), width=0.14, height=0.22, depth=0.06,
            housing_mat="gunmetal", paddle_mat="accent", pin_mat="brass", palette=pal,
        )
        t3.add_fresnel_strobe_beacon(
            b, (ax, -4.48, -8.35), radius=0.14, height=0.26, guard_posts=4, rot=(math.pi, 0.0, 0.0),
            base_mat="gunmetal", cage_mat="frame", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
        )
    # Horizontal canyon pipe manifold elbows, shutoff valves, braided hoses, breaker & corrugated patches
    for fx in (-5.4, 5.4):
        t3.add_flanged_pipe_elbow_manifold(
            b, (fx, -3.85, -5.45), pipe_r=0.16, bend_r=0.32, angle_deg=90.0, bolt_count=6,
            pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
        )
        t3.add_rotary_handwheel_valve(
            b, (fx + 0.95, -4.05, -6.05), radius=0.22, spokes=4, stem_h=0.18, rot=(math.pi * 0.5, 0.0, 0.0),
            wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
        )
    t3.add_corrugated_ribbed_sheet_panel(
        b, (0.0, -3.95, -5.75), width=2.65, height=1.65, depth=0.07, ribs=9,
        rot=(math.radians(-14), 0.0, 0.0), sheet_mat="hull", frame_mat="gunmetal",
        rivet_mat="brass", palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, (-3.6, -4.52, -9.25), width=0.54, height=0.66, depth=0.16, cols=3, rows=2,
        panel_mat="gunmetal", frame_mat="frame", lever_mat="brass", guard_mat="accent", led_mat="emi_amber", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (3.6, -4.52, -9.25), width=0.46, height=0.58, depth=0.16, glands_bottom=3, glands_side=2,
        box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_amber", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-3.6, -4.48, -8.8), (-2.2, -4.25, -7.4), (-0.8, -4.05, -6.6), (0.8, -4.05, -6.1),
        radius=0.040, strands=3, segs=16, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )


# ===========================================================================
# CANONICAL 12-MODULE SHANTY V3 MACRO CATALOG
# ===========================================================================
SHANTY_V3_CATALOG: list[dict[str, Any]] = [
    {"id": "sh3_hull_rib_arch_24m",           "builder": build_sh3_hull_rib_arch_24m,           "pivot": "base_center", "desc": "24m span x 18.5m tall curved salvaged capital-ship hull rib arch w/ pipes, catwalk hangers & signage"},
    {"id": "sh3_cantilever_salvage_pad_24m",  "builder": build_sh3_cantilever_salvage_pad_24m,  "pivot": "deck_center", "desc": "24m cliff-anchored octagonal cantilevered salvage deck w/ Warren truss struts & reticle markings (ZERO H)"},
    {"id": "sh3_windcatcher_adobe_tower_16m", "builder": build_sh3_windcatcher_adobe_tower_16m, "pivot": "base_center", "desc": "16.8m continuous tapered battered adobe + steel exo-rib wind-catcher & moisture-condenser tower"},
    {"id": "sh3_salvage_derrick_crane_38m",   "builder": build_sh3_salvage_derrick_crane_38m,   "pivot": "base_center", "desc": "38.5m towering angled lattice salvage derrick jib crane w/ cab, counterweight, hoist cables & hook"},
    {"id": "sh3_cliff_terrace_bazaar_16m",    "builder": build_sh3_cliff_terrace_bazaar_16m,    "pivot": "base_center", "desc": "16m stepped 2-storey cliffside market arcade w/ battered adobe piers, balcony catwalk & canopy ribs"},
    {"id": "sh3_canyon_suspension_bridge_24m","builder": build_sh3_canyon_suspension_bridge_24m,"pivot": "deck_center", "desc": "24m suspended truss skybridge w/ A-frame pylons, catenary cables, grated deck & conduit festoons"},
    {"id": "sh3_crashed_nacelle_hab_16m",     "builder": build_sh3_crashed_nacelle_hab_16m,     "pivot": "base_center", "desc": "16m tilted salvaged engine nacelle guildhall w/ bolted bulkhead airlock & curved observation dome"},
    {"id": "sh3_cantina_vault_shell_16m",     "builder": build_sh3_cantina_vault_shell_16m,     "pivot": "floor_center","desc": "16m x 12m x 7.6m navigable double-height curved-ribbed cantina shell w/ backlit booths & viewport"},
    {"id": "sh3_gantry_repair_arch_16m",      "builder": build_sh3_gantry_repair_arch_16m,      "pivot": "base_center", "desc": "16m x 12.5m starship repair gantry arch w/ articulated hydraulic service arms, floods & fuel hoses"},
    {"id": "sh3_water_cistern_silo_14m",      "builder": build_sh3_water_cistern_silo_14m,      "pivot": "base_center", "desc": "14.5m weathered pressurized moisture-cistern silo on braced tripod legs w/ ladder cage & gauges"},
    {"id": "sh3_bazaar_canopy_vault_12m",     "builder": build_sh3_bazaar_canopy_vault_12m,     "pivot": "base_center", "desc": "12m x 12m tensioned multi-bay catenary sun-sail frame w/ forged masts, turnbuckles & bazaar lamps"},
    {"id": "sh3_cliff_retaining_bastion_16m", "builder": build_sh3_cliff_retaining_bastion_16m, "pivot": "top_center",  "desc": "16m x 12m battered canyon-rock retaining anchor wall w/ stepped piers, utility alcoves & tie-backs"},
]
SHANTY_V3_BY_ID: dict[str, dict[str, Any]] = {s["id"]: s for s in SHANTY_V3_CATALOG}


def build_shanty_v3_cache(
    theme_mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    """Builds Shanty v3 macro multi-floor meshes (all 12 or a requested subset), optionally exporting GLBs + manifest."""
    mats = theme_mats if theme_mats is not None else build_sh3_materials("frontier_arid", twilight=False)
    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    wanted = set(part_ids) if part_ids else None
    specs = [s for s in SHANTY_V3_CATALOG if wanted is None or s["id"] in wanted]
    t0 = time.time()
    for idx, spec in enumerate(specs, 1):
        pid = spec["id"]
        fn: Callable[[ShantyV3Builder], None] = spec["builder"]
        sb = ShantyV3Builder(pid)
        fn(sb)
        mesh = sb.finish(mats)
        cache[pid] = mesh

        tris = mk._mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = mk._mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 3) for i in range(3)]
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
            "pivot": spec["pivot"],
            "description": spec["desc"],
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
                f"[shanty_v3_kit] ({idx:02d}/{len(SHANTY_V3_CATALOG):02d}) {pid:32s} | "
                f"{tris:7,d} tris | {size[0]:.1f}x{size[1]:.1f}x{size[2]:.1f}m",
                flush=True,
            )

    manifest = {
        "library": "SpaceGame_Frontier_Shanty_Salvage_Bazaar_v3",
        "version": "3.0",
        "module_count": len(manifest_parts),
        "total_unique_macro_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_parts)), 1),
        "build_time_s": round(time.time() - t0, 2),
        "modules": manifest_parts,
    }
    if export_dir:
        mpath = os.path.join(export_dir, "shanty_v3_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[shanty_v3_kit] Exported {len(manifest_parts)} GLBs + manifest: {mpath} "
                f"({total_tris:,d} unique macro tris in {manifest['build_time_s']}s)",
                flush=True,
            )
    return cache, manifest


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_sh3_materials("frontier_arid", twilight=False)
    build_shanty_v3_cache(mats, export_dir=SH3_OUT_DIR, verbose=True)


if __name__ == "__main__":
    main()
