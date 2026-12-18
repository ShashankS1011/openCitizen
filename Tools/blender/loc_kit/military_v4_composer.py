"""Ultimate Sherman-Scale Military Citadel v4 Composer (`military_v4_composer.py`).

Combines SpaceGame's 50-part hyper-detailed Tier-1 `micro_kit.py` (`MicroAssembler`,
`build_micro_kit_cache`, `build_theme_materials`, `MicroBuilder` — imported directly
without modifying `micro_kit.py`) WITH sweeping continuous multi-floor (`18-56 m`)
battered stealth-faceted macro military monolith architecture and real sculpted
`171k`-tri Wyvern V4.5 gunships (`SourceAssets/generated/ship_v4/ship.glb`):

  1. `compose_sherman_citadel_v4(..., biome="vesper"|"pelagos"|"cinder")`
     - True ~550 m x 420 m Vesper Cloud-Gorge / Pelagos Storm Ocean / Cinder Volcanic
       Obsidian Fleet Citadel!
     - 3 sweeping 140 m-long cantilevered carrier flight-deck arms jutting over drifting
       clouds / storm swells / molten obsidian caldera on colossal 64 m battered piers,
       underpinned by 1,500+ stamped `micro_kit` parts (`mk_warren_truss_4m`,
       `mk_diag_blast_brace_4m`, `mk_gusset_node_cluster`, `mk_pipe_bundle_4m`,
       `mk_deck_curb_edge_4m`, `mk_maglock_deck_pit`, `mk_floodlight_bank`,
       `mk_deck_strobe_bollard`, `mk_taxiway_guide_strip`, `mk_holo_sign_housing`,
       `mk_laser_beacon_arm` projecting razor-thin red/cyan approach lasers!).
     - Colossal 44 m-wide x 18 m-tall Illuminated Central Hangar Trench carved into a
       sweeping continuous battered multi-floor Citadel Bastion, with overhead
       `mk_warren_truss_4m` + `mk_gantry_trolley_hoist` cranes & `HANGAR BAY 01` signs.
     - Twin sweeping 56 m flared stealth-faceted Fleet Command Monoliths (continuous
       12-storey sloped taper, NOT stacked floor boxes!) bridged by a double-deck
       armored glass skyvault + crowned with `mk_phased_radar_panel`,
       `mk_comms_dish_assembly`, `mk_sensor_mast_tall` & slender piercing skybeams.
     - Sprawling rear terraced fleet apron with sweeping angled squadron hangar wings,
       6 heavy orbital railgun barbettes, `mk_cryo_sphere_cluster` fuel farms, and
       4 real sculpted `171k`-tri Wyvern V4.5 gunships!
  2. `compose_cantilever_scale_v4(...)`
     - Ultimate Ref-#2 profile scale shot: framed beneath a colossal `micro_kit`-built
       overhead Warren-truss hangar roof & bridge crane looking across a real sculpted
       Wyvern V4.5 on the dark wet-slate cantilevered flight deck, exposing dense
       2-tier diagonal under-deck blast trusses, bolted pipe manifolds & caged
       floodlights on the adjacent arm against misty craggy snowy alpine cliffs!
  3. `compose_navigable_hangar_interior_v4(...)`
     - Soaring 22 m x 16 m x 56 m 100% `micro_kit`-dressed Capital Hangar Bay with
       vaulted `mk_arch_rib_knee_4m` + `mk_warren_truss_4m` + `mk_gantry_trolley_hoist`
       crane, elevated `mk_catwalk_grate_4m` & `mk_stair_flight_4m` galleries, bolted
       walls/louvers/pipe-chases, `HANGAR BAY 01` signage, `mk_int_tactical_console`
       + `mk_int_ergo_chair`, and a real sculpted Wyvern V4.5 docked cleanly inside
       facing the bright illuminated misty hangar mouth!
  4. `compose_warroom_interior_v4(...)`
     - Soaring Two-Tier Fleet Command War Room Overlook with sweeping 20 m canted
       panoramic anti-reflective armored glass looking straight onto the misty 550 m
       flight decks & red/cyan laser lanes outside, anchored by `mk_int_holo_pedestal`
       with a translucent 3D holographic orbital/canyon tactical projection, 4 crisp
       tactical consoles (`DEFCON 2`, `ENG-02`, `PRT-03`, `NAV-01`) + sculpted
       `mk_int_ergo_chair`s, `mk_int_seam_rib_pillar`, `mk_int_ceiling_cassette`, and
       an elevated command mezzanine!
"""

from __future__ import annotations

import json
import math
import os
import sys
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

MIL4_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "military_v4")


# ==============================================================================================
# 1. Anti-Reflective Glass, Translucent Hologram, & Multi-Biome Military v4 Material Palettes
# ==============================================================================================
def _make_clear_arch_glass(
    name: str,
    tint: tuple[float, float, float] = (0.82, 0.92, 0.98),
    fresnel_blend: float = 0.06,
) -> bpy.types.Material:
    """Thin anti-reflective ballistic glass: crystal-clear view outside & zero shadow blocking."""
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
    glossy.inputs["Color"].default_value = (*tint, 1.0)
    glossy.inputs["Roughness"].default_value = 0.035
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = fresnel_blend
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


def _make_reflective_visor_glass(
    name: str,
    tint: tuple[float, float, float] = (0.06, 0.14, 0.22),
    emit_rgb: tuple[float, float, float] = (0.28, 0.62, 0.88),
    emit_str: float = 1.6,
) -> bpy.types.Material:
    """Exterior armored command-monolith visor glass with subtle warm/cyan interior glow."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*tint, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.35
    bsdf.inputs["Roughness"].default_value = 0.08
    if bsdf.inputs.get("Emission Color") is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_holo_translucent_mat(
    name: str,
    rgb: tuple[float, float, float],
    strength: float = 5.5,
    opacity: float = 0.42,
) -> bpy.types.Material:
    """Delicate additive-style translucent Cycles holographic shader (zero shadow casting!)."""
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
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    emi = nt.nodes.new("ShaderNodeEmission")
    emi.inputs["Color"].default_value = (*rgb, 1.0)
    emi.inputs["Strength"].default_value = strength
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = opacity * 0.55
    mr.inputs["To Max"].default_value = min(0.95, opacity * 1.45)
    nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])
    mix_h = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mr.outputs["Result"], mix_h.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_h.inputs[1])
    nt.links.new(emi.outputs["Emission"], mix_h.inputs[2])
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_h.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_skybeam_mat(
    name: str,
    rgb: tuple[float, float, float] = (0.34, 0.88, 1.00),
    strength: float = 16.0,
) -> bpy.types.Material:
    """Slender piercing atmospheric skybeam fading cleanly with altitude (shadowless!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    # Fade softly near top of beam (Z=0.5..1.0) so it dissolves naturally into upper twilight sky
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.62
    mr.inputs["To Max"].default_value = 0.04
    mr.clamp = True
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    emi = nt.nodes.new("ShaderNodeEmission")
    emi.inputs["Color"].default_value = (*rgb, 1.0)
    emi.inputs["Strength"].default_value = strength
    mix_b = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mr.outputs["Result"], mix_b.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_b.inputs[1])
    nt.links.new(emi.outputs["Emission"], mix_b.inputs[2])
    mix_s = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_s.inputs["Fac"])
    nt.links.new(mix_b.outputs["Shader"], mix_s.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[2])
    nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_mil4_palettes() -> dict[str, dict[str, bpy.types.Material]]:
    """Builds rich aerospace PBR palettes for Vesper, Pelagos, Cinder, and Citadel Interiors."""
    palettes: dict[str, dict[str, bpy.types.Material]] = {}

    def _build_one(
        key: str,
        *,
        climate: str,
        climate_amount: float,
        wealth: float,
        wear: float,
        armor_hull: tuple[float, float, float],
        gunmetal: tuple[float, float, float],
        steel_frame: tuple[float, float, float],
        steel_dark: tuple[float, float, float],
        concrete: tuple[float, float, float],
        deck_slate: tuple[float, float, float],
        accent_paint: tuple[float, float, float],
        cyan: tuple[float, float, float],
        amber: tuple[float, float, float],
        warm: tuple[float, float, float],
        red: tuple[float, float, float],
        wet_bias: float = 0.0,
        cyan_str: float = 8.5,
        amber_str: float = 9.0,
        warm_str: float = 9.0,
        red_str: float = 14.0,
        visor_emit: tuple[float, float, float] = (0.34, 0.72, 0.96),
        visor_str: float = 2.2,
        interior: bool = False,
    ) -> dict[str, bpy.types.Material]:
        mats = mk.build_theme_materials(
            "interior_clean" if interior else "military_sherman",
            climate=climate,
            climate_amount=climate_amount,
            wealth=wealth,
            wear=wear,
        )
        pfx = f"MIL4_{key}"
        mats["mk_armor_hull"] = pbr.get_layered_material(
            f"{pfx}_armor", "brushed_titanium",
            tint=armor_hull, climate=climate, climate_amount=climate_amount * 0.40,
            wealth=wealth, wear=wear * 0.85, uv_scale=0.52, triplanar=True,
            rough_bias=-0.04 + wet_bias, metallic_override=0.68, bump_strength=0.42,
        )
        mats["mk_gunmetal"] = pbr.get_layered_material(
            f"{pfx}_gunmetal", "brushed_titanium",
            tint=gunmetal, climate=climate, climate_amount=climate_amount * 0.35,
            wealth=wealth, wear=wear * 0.95, uv_scale=0.65, triplanar=True,
            rough_bias=-0.02 + wet_bias, metallic_override=0.84, bump_strength=0.45,
        )
        mats["mk_steel_frame"] = pbr.get_layered_material(
            f"{pfx}_frame", "painted_steel",
            tint=steel_frame, climate=climate, climate_amount=climate_amount * 0.45,
            wealth=wealth * 0.90, wear=wear, uv_scale=0.58, triplanar=True,
            rough_bias=0.02 + wet_bias, metallic_override=0.76, bump_strength=0.52,
        )
        mats["mk_steel_dark"] = pbr.get_layered_material(
            f"{pfx}_dark", "brushed_titanium",
            tint=steel_dark, climate=climate, climate_amount=climate_amount * 0.25,
            wealth=wealth * 0.85, wear=wear * 0.90, uv_scale=0.70, triplanar=True,
            rough_bias=0.06 + wet_bias, metallic_override=0.82, bump_strength=0.44,
        )
        mats["mk_concrete"] = pbr.get_layered_material(
            f"{pfx}_concrete", "brushed_titanium" if key != "cinder" else "concrete_brutalist",
            tint=concrete, climate=climate, climate_amount=climate_amount * 0.28,
            wealth=wealth * 0.88, wear=wear * 0.90, uv_scale=0.18, triplanar=True,
            rough_bias=0.12 + wet_bias, metallic_override=0.26 if key != "cinder" else 0.10, bump_strength=0.68,
        )
        mats["mk_ceramic_tile"] = pbr.get_layered_material(
            f"{pfx}_deck_slate", "brushed_titanium" if interior else "asphalt_pad",
            tint=deck_slate, climate=climate, climate_amount=climate_amount * 0.22,
            wealth=wealth, wear=wear * 0.80, uv_scale=0.28 if not interior else 0.55, triplanar=True,
            rough_bias=-0.04 + wet_bias, metallic_override=0.32 if interior else 0.18, bump_strength=0.45,
        )
        mats["mk_accent_paint"] = pbr.get_layered_material(
            f"{pfx}_accent", "painted_steel",
            tint=accent_paint, climate=climate, climate_amount=climate_amount * 0.28,
            wealth=wealth, wear=wear * 0.88, uv_scale=0.68, triplanar=True,
            rough_bias=-0.04 + wet_bias, metallic_override=0.32, bump_strength=0.42,
        )
        mats["mk_glass"] = _make_clear_arch_glass(
            f"{pfx}_glass",
            tint=(0.86, 0.93, 0.98) if interior else (0.64, 0.80, 0.90),
            fresnel_blend=0.045 if interior else 0.14,
        )
        mats["mk_emissive_cyan"] = pbr.get_emissive_material(f"{pfx}_cyan", cyan, strength=cyan_str)
        mats["mk_emissive_amber"] = pbr.get_emissive_material(f"{pfx}_amber", amber, strength=amber_str)
        mats["mk_emissive_warm"] = pbr.get_emissive_material(f"{pfx}_warm", warm, strength=warm_str)
        mats["mk_emissive_red"] = pbr.get_emissive_material(f"{pfx}_red", red, strength=red_str)
        mats["mk_signage_plate"] = mk._make_atlas_material(
            f"{pfx}_signage", mk.SIGNAGE_ATLAS_PATH, emission_strength=2.8, roughness=0.28, base_mult=0.26,
        )
        mats["mk_ui_screen"] = mk._make_atlas_material(
            f"{pfx}_ui", mk.UI_ATLAS_PATH, emission_strength=4.6 if interior else 3.4, roughness=0.12, base_mult=0.18,
        )
        # Extra macro slots (stored alongside the 21 canonical mk_* slots!)
        mats["m4_visor_glass"] = _make_reflective_visor_glass(
            f"{pfx}_visor", tint=(0.04, 0.09, 0.15), emit_rgb=visor_emit, emit_str=visor_str,
        )
        mats["m4_skybeam"] = _make_skybeam_mat(
            f"{pfx}_skybeam",
            rgb=amber if key == "cinder" else (0.30, 0.88, 1.00),
            strength=14.0,
        )
        mats["m4_laser_red"] = pbr.get_emissive_material(
            f"{pfx}_laser_red",
            (1.00, 0.14, 0.06) if key != "pelagos" else (0.12, 0.92, 1.00),
            strength=22.0,
        )
        mats["m4_laser_cyan"] = pbr.get_emissive_material(
            f"{pfx}_laser_cyan",
            (0.12, 0.92, 1.00) if key != "cinder" else (1.00, 0.56, 0.10),
            strength=18.0,
        )
        return mats

    # 1. VESPER CLOUD-GORGE ALPINE CITADEL (Star Citizen Sherman dark-slate & tactical steel!)
    palettes["vesper"] = _build_one(
        "vesper",
        climate="arctic", climate_amount=0.18, wealth=0.78, wear=0.36,
        armor_hull=(0.24, 0.28, 0.34),
        gunmetal=(0.14, 0.17, 0.22),
        steel_frame=(0.20, 0.24, 0.30),
        steel_dark=(0.065, 0.08, 0.105),
        concrete=(0.15, 0.18, 0.23),
        deck_slate=(0.070, 0.082, 0.105),
        accent_paint=(0.82, 0.46, 0.12),
        cyan=(0.12, 0.88, 1.00),
        amber=(1.00, 0.58, 0.12),
        warm=(1.00, 0.88, 0.66),
        red=(1.00, 0.12, 0.07),
        wet_bias=-0.04,
        visor_emit=(0.36, 0.76, 1.00),
        visor_str=2.6,
    )

    # 2. PELAGOS STORMY OCEAN NAVAL CITADEL (Wet dark naval steel + electric-cyan marine floods!)
    palettes["pelagos"] = _build_one(
        "pelagos",
        climate="temperate", climate_amount=0.24, wealth=0.76, wear=0.40,
        armor_hull=(0.18, 0.24, 0.31),
        gunmetal=(0.11, 0.15, 0.21),
        steel_frame=(0.16, 0.21, 0.27),
        steel_dark=(0.055, 0.075, 0.105),
        concrete=(0.12, 0.16, 0.22),
        deck_slate=(0.065, 0.085, 0.12),
        accent_paint=(0.12, 0.56, 0.72),
        cyan=(0.08, 0.94, 1.00),
        amber=(0.94, 0.68, 0.18),
        warm=(0.76, 0.94, 1.00),
        red=(1.00, 0.16, 0.10),
        wet_bias=-0.16,
        cyan_str=11.5,
        amber_str=9.5,
        warm_str=10.5,
        visor_emit=(0.12, 0.92, 1.00),
        visor_str=3.4,
    )

    # 3. CINDER VOLCANIC OBSIDIAN FLEET FORTRESS (Charred obsidian basalt + molten amber beacons!)
    palettes["cinder"] = _build_one(
        "cinder",
        climate="volcanic", climate_amount=0.34, wealth=0.66, wear=0.52,
        armor_hull=(0.16, 0.15, 0.16),
        gunmetal=(0.10, 0.095, 0.105),
        steel_frame=(0.14, 0.13, 0.13),
        steel_dark=(0.05, 0.048, 0.052),
        concrete=(0.11, 0.10, 0.108),
        deck_slate=(0.065, 0.060, 0.065),
        accent_paint=(0.88, 0.34, 0.08),
        cyan=(1.00, 0.54, 0.10),   # Volcanic fortress swaps cyan strips for blazing ember-amber!
        amber=(1.00, 0.48, 0.08),
        warm=(1.00, 0.78, 0.42),
        red=(1.00, 0.14, 0.05),
        wet_bias=-0.04,
        cyan_str=11.0,
        amber_str=12.5,
        warm_str=11.0,
        visor_emit=(1.00, 0.52, 0.14),
        visor_str=3.4,
    )

    # 4. CITADEL NAVIGABLE INTERIORS (High-contrast Star Citizen tactical gunmetal + crisp screens!)
    palettes["vesper_interior"] = _build_one(
        "vesper_int",
        climate="none", climate_amount=0.0, wealth=0.88, wear=0.22,
        armor_hull=(0.28, 0.32, 0.38),
        gunmetal=(0.14, 0.17, 0.22),
        steel_frame=(0.20, 0.24, 0.30),
        steel_dark=(0.065, 0.08, 0.105),
        concrete=(0.16, 0.19, 0.24),
        deck_slate=(0.072, 0.086, 0.112),
        accent_paint=(0.84, 0.46, 0.12),
        cyan=(0.12, 0.90, 1.00),
        amber=(1.00, 0.60, 0.14),
        warm=(1.00, 0.90, 0.74),
        red=(1.00, 0.14, 0.08),
        wet_bias=-0.06,
        cyan_str=8.2,
        amber_str=8.6,
        warm_str=6.8,
        interior=True,
    )
    return palettes


# ==============================================================================================
# 2. Custom `micro_kit`-Compatible Add-On Parts + Sweeping Multi-Floor Macro Citadel Hulls
#    (Built cleanly via `mk.MicroBuilder` — ZERO edits to `micro_kit.py`!)
# ==============================================================================================
def _finish_macro_with_extra_slots(
    mb: mk.MicroBuilder,
    mats: dict[str, bpy.types.Material],
    extra_objs: list[tuple[bmesh.types.BMesh, str]] | None = None,
) -> bpy.types.Mesh:
    """Finishes a MicroBuilder mesh and optionally appends un-beveled extra-slot geometry."""
    mesh = mb.finish(mats)
    if not extra_objs:
        return mesh
    slot_keys: list[str] = json.loads(mesh.get("mk_slot_keys", "[]"))
    bm_all = bmesh.new()
    bm_all.from_mesh(mesh)
    for bm_add, slot_name in extra_objs:
        if slot_name not in slot_keys:
            slot_keys.append(slot_name)
            mesh.materials.append(mats[slot_name])
        sidx = slot_keys.index(slot_name)
        vmap = {}
        for v in bm_add.verts:
            vmap[v] = bm_all.verts.new(v.co)
        for f in bm_add.faces:
            try:
                nf = bm_all.faces.new([vmap[v] for v in f.verts])
                nf.material_index = sidx
                nf.smooth = f.smooth
            except ValueError:
                pass
        bm_add.free()
    bm_all.normal_update()
    bm_all.to_mesh(mesh)
    bm_all.free()
    mesh["mk_slot_keys"] = json.dumps(slot_keys)
    return mesh


def _add_prism_to_bm(
    bm: bmesh.types.BMesh,
    pts_bot: list[tuple[float, float]],
    pts_top: list[tuple[float, float]],
    z0: float,
    z1: float,
    smooth: bool = False,
) -> None:
    n = len(pts_bot)
    vb = [bm.verts.new((x, y, z0)) for x, y in pts_bot]
    vt = [bm.verts.new((x, y, z1)) for x, y in pts_top]
    for face_vs in [list(reversed(vb)), vt] + [[vb[i], vb[(i + 1) % n], vt[(i + 1) % n], vt[i]] for i in range(n)]:
        try:
            f = bm.faces.new(face_vs)
            f.smooth = smooth
        except ValueError:
            pass


def _chamfer_rect_pts(hw: float, hd: float, cut: float) -> list[tuple[float, float]]:
    c = min(cut, hw * 0.45, hd * 0.45)
    return [
        (-hw + c, -hd), (hw - c, -hd),
        (hw, -hd + c), (hw, hd - c),
        (hw - c, hd), (-hw + c, hd),
        (-hw, hd - c), (-hw, -hd + c),
    ]


def build_mil4_macro_and_addon_cache(
    mk_cache: dict[str, bpy.types.Mesh],
    base_mats: dict[str, bpy.types.Material],
) -> None:
    """Builds and registers all sweeping multi-floor macro hulls + War Room UI/holo parts into `mk_cache`."""

    # ------------------------------------------------------------------
    # A. Add-on micro-parts for War Room (`PRT-03` + `DEFCON 2` + `ENG-02` wall/desk displays!)
    # ------------------------------------------------------------------
    if "m4_prt03_console" not in mk_cache:
        b = mk.MicroBuilder("m4_prt03_console")
        # Identical ergonomic sculpted desk silhouette as mk_int_tactical_console, displaying PRT-03 + TAC-06 + ENG-02!
        leg_prof = [(-0.34, 0.0), (0.44, 0.0), (0.44, 0.82), (0.18, 0.84), (0.18, 0.24), (-0.16, 0.14), (-0.34, 0.08)]
        for sx in (-0.96, 0.96):
            b.extrude_poly(leg_prof, 0.18, axis="X", center=(sx, 0.0, 0.0), mat="mk_gunmetal", bucket="plate")
            b.chamfer_box((sx + (0.095 if sx > 0 else -0.095), 0.10, 0.44), (0.04, 0.56, 0.62), cut=0.06, mat="mk_armor_hull", bucket="mech", axis="X")
            b.box((sx - (0.095 if sx > 0 else -0.095), -0.08, 0.12), (0.018, 0.36, 0.026), "mk_emissive_cyan", bucket="raw")
        b.chamfer_box((0.0, 0.32, 0.42), (1.76, 0.24, 0.72), cut=0.04, mat="mk_steel_dark", bucket="plate")
        b.chamfer_box((0.0, 0.02, 0.79), (2.22, 0.92, 0.09), cut=0.10, mat="mk_armor_hull", bucket="plate")
        b.chamfer_box((0.0, -0.42, 0.815), (1.76, 0.12, 0.045), cut=0.02, mat="mk_upholstery", bucket="mech", axis="X")
        b.chamfer_box((0.0, -0.14, 0.86), (1.68, 0.38, 0.055), cut=0.04, mat="mk_gunmetal", bucket="mech", rot=(math.radians(10), 0.0, 0.0))
        b.chamfer_box((0.0, 0.28, 1.00), (1.92, 0.14, 0.34), cut=0.04, mat="mk_gunmetal", bucket="plate")
        for sx, sy, sz, sw, sh, yaw, tile in (
            (-0.68, 0.16, 1.18, 0.62, 0.44, math.radians(-18), "hull_diag"),
            ( 0.00, 0.22, 1.20, 0.70, 0.48, 0.0,               "flight_departures"),
            (+0.68, 0.16, 1.18, 0.62, 0.44, math.radians(+18), "military_radar"),
        ):
            b.push_xform(Matrix.Translation(Vector((sx, sy, sz))) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(math.radians(-10), 4, "X"))
            b.chamfer_box((0.0, 0.04, 0.0), (sw + 0.08, 0.075, sh + 0.08), cut=0.025, mat="mk_gunmetal", bucket="mech", axis="Y")
            b.box((0.0, -0.025, sh * 0.5 + 0.035), (sw + 0.08, 0.10, 0.022), "mk_armor_hull", bucket="fine")
            b.atlas_quad((0.0, -0.002, 0.0), sw, sh, atlas="ui", region=tile, facing="-Y")
            b.tube((0.0, 0.08, -0.04), (0.0, 0.18, -0.18), 0.032, "mk_steel_frame", segs=10, bucket="smooth")
            b.pop_xform()
        mk_cache["m4_prt03_console"] = b.finish(base_mats)

    if "m4_warroom_status_board" not in mk_cache:
        b = mk.MicroBuilder("m4_warroom_status_board")
        W, H = 3.60, 1.56
        b.chamfer_box((0.0, 0.06, 0.0), (W, 0.18, H), cut=0.10, mat="mk_gunmetal", bucket="plate", axis="Y")
        b.chamfer_box((0.0, -0.04, H * 0.5 - 0.03), (W + 0.08, 0.22, 0.07), cut=0.025, mat="mk_armor_hull", bucket="mech", axis="X")
        b.chamfer_box((0.0, -0.04, -H * 0.5 + 0.03), (W + 0.08, 0.22, 0.07), cut=0.025, mat="mk_armor_hull", bucket="mech", axis="X")
        for sx in (-1.0, 1.0):
            b.box((sx * (W * 0.5 + 0.02), -0.03, 0.0), (0.026, 0.06, H * 0.72), "mk_emissive_cyan", bucket="raw")
        b.atlas_quad((-1.04, -0.038, 0.0), 1.24, 1.26, atlas="ui", region="military_radar", facing="-Y")
        b.atlas_quad((+0.12, -0.038, 0.0), 0.96, 1.26, atlas="ui", region="flight_departures", facing="-Y")
        b.atlas_quad((+1.16, -0.038, 0.0), 0.96, 1.26, atlas="ui", region="hull_diag", facing="-Y")
        mk_cache["m4_warroom_status_board"] = b.finish(base_mats)

    # ------------------------------------------------------------------
    # B. Monumental Unbroken 36m x 144m Grand Carrier Flight-Deck Arm (Single Sweeping Hull!)
    #    80% huge unbroken wet-slate & stealth-battered armor planes + 20% concentrated micro_kit!
    # ------------------------------------------------------------------
    if "m4_grand_carrier_arm_144m" not in mk_cache:
        b = mk.MicroBuilder("m4_grand_carrier_arm_144m")
        # Local Y = -144..0 (prow tip at Y=-144, root junction at Y=0), Width = 36m (X=-18..+18), Z = -3.4..0.0!
        # Sweeping battered stealth-faceted armored hull underside tapering cleanly to a sharp carrier prow!
        top_poly = [
            (-18.0, 0.0), (18.0, 0.0), (18.0, -122.0), (15.4, -134.0), (10.8, -144.0),
            (-10.8, -144.0), (-15.4, -134.0), (-18.0, -122.0),
        ]
        bot_poly = [
            (-15.2, 0.0), (15.2, 0.0), (15.2, -120.0), (12.8, -131.0), (8.4, -140.5),
            (-8.4, -140.5), (-12.8, -131.0), (-15.2, -120.0),
        ]
        b.tapered_prism(bot_poly, top_poly, -3.2, -0.14, mat="mk_gunmetal", bucket="heavy")
        # Giant unbroken dark wet-slate flight-deck surface (3 colossal 44m slabs — crisp rest areas!)
        b.tapered_prism(
            [(x * 0.96, y) for x, y in top_poly],
            [(x * 0.96, y) for x, y in top_poly],
            -0.14, 0.01, mat="mk_ceramic_tile", bucket="heavy",
        )
        # Subtle recessed transverse thermal expansion grooves only every 44m (gigantic visual scale!)
        for ey in (-44.0, -88.0, -122.0):
            b.box((0.0, ey, 0.012), (33.0, 0.36, 0.025), "mk_steel_dark", bucket="raw")
        # Crisp continuous amber-ochre tactical runway flank stripes + sleek prow chevrons (ZERO H!)
        for sx in (-14.2, 14.2):
            b.box((sx, -62.0, 0.016), (0.58, 120.0, 0.018), "mk_accent_paint", bucket="raw")
        for cy in (-18.0, -40.0, -62.0, -84.0, -106.0):
            b.box((0.0, cy, 0.016), (0.42, 9.5, 0.018), "mk_armor_hull", bucket="raw")
        for ty in (-125.0, -129.0, -133.0):
            b.box((-4.2, ty, 0.018), (6.0, 0.70, 0.018), "mk_accent_paint", bucket="raw", rot=(0.0, 0.0, math.radians(-26)))
            b.box((+4.2, ty, 0.018), (6.0, 0.70, 0.018), "mk_accent_paint", bucket="raw", rot=(0.0, 0.0, math.radians(+26)))
        # Continuous chamfered stealth-angled side armor fascia cheeks along the upper edge!
        for sx in (-1.0, 1.0):
            b.chamfer_box((sx * 17.6, -61.0, -0.75), (1.35, 122.0, 1.45), cut=0.32, mat="mk_armor_hull", bucket="heavy")
            b.chamfer_box((sx * 10.6, -142.2, -0.65), (3.4, 5.2, 1.55), cut=0.45, mat="mk_armor_hull", bucket="heavy")
            b.box((sx * 10.6, -144.85, -0.40), (1.9, 0.16, 0.38), "mk_emissive_amber", bucket="raw")
        mk_cache["m4_grand_carrier_arm_144m"] = b.finish(base_mats)

    # ------------------------------------------------------------------
    # B2. Sweeping 32m Dark Wet-Slate Modular Carrier Deck Slab (used for aprons & close-up scale shot!)
    # ------------------------------------------------------------------
    if "m4_carrier_deck_32m" not in mk_cache:
        b = mk.MicroBuilder("m4_carrier_deck_32m")
        # Bold monolithic 32m x 32m unbroken dark wet-slate slab (ZERO tiny busy grid cutouts!)
        b.box((0.0, 0.0, -1.05), (32.0, 32.0, 1.85), "mk_steel_dark", bucket="heavy")
        b.chamfer_box((0.0, 0.0, -0.07), (31.8, 31.8, 0.16), cut=0.22, mat="mk_ceramic_tile", bucket="heavy", axis="Z")
        # Single clean transverse expansion seam + subtle tactical lane boundaries (ZERO helicopter H!)
        b.box((0.0, 0.0, 0.012), (31.4, 0.24, 0.020), "mk_steel_dark", bucket="raw")
        for sx in (-13.6, 13.6):
            b.box((sx, 0.0, 0.014), (0.52, 31.6, 0.018), "mk_accent_paint", bucket="raw")
        for cy in (-9.0, 9.0):
            b.box((0.0, cy, 0.014), (0.38, 7.2, 0.018), "mk_armor_hull", bucket="raw")
        for sx in (-14.8, 0.0, 14.8):
            b.box((sx, 0.0, -2.25), (1.45, 32.0, 1.05), "mk_gunmetal", bucket="heavy")
        for sy in (-14.8, 0.0, 14.8):
            b.box((0.0, sy, -2.25), (31.4, 1.25, 0.90), "mk_gunmetal", bucket="heavy")
        mk_cache["m4_carrier_deck_32m"] = b.finish(base_mats)

    # ------------------------------------------------------------------
    # C. Sweeping 32m Tapered Stealth-Faceted Cantilevered Carrier Prow (Y = -20..+4)
    # ------------------------------------------------------------------
    if "m4_carrier_prow_32m" not in mk_cache:
        b = mk.MicroBuilder("m4_carrier_prow_32m")
        # Sweeping chamfered armored carrier nose prow tapering from 32m at Y=0 to 22m at Y=-18
        top_poly = [(-16.0, 0.0), (16.0, 0.0), (14.5, -10.0), (10.5, -18.0), (-10.5, -18.0), (-14.5, -10.0)]
        bot_poly = [(-14.6, 0.0), (14.6, 0.0), (12.6, -9.2), (8.6, -15.6), (-8.6, -15.6), (-12.6, -9.2)]
        b.tapered_prism(bot_poly, top_poly, -2.6, -0.08, mat="mk_gunmetal", bucket="heavy")
        b.tapered_prism(
            [(x * 0.97, y * 0.97) for x, y in top_poly],
            [(x * 0.97, y * 0.97) for x, y in top_poly],
            -0.08, 0.01, mat="mk_ceramic_tile", bucket="heavy",
        )
        # Forward twin armored approach-emitter cheek sponsons + glowing runway threshold bars!
        for sx in (-1.0, 1.0):
            b.chamfer_box((sx * 9.8, -16.2, -0.55), (3.4, 5.2, 1.45), cut=0.45, mat="mk_armor_hull", bucket="heavy")
            b.box((sx * 9.8, -18.85, -0.35), (1.8, 0.14, 0.36), "mk_emissive_amber", bucket="raw")
        # Angled tactical chevron runway threshold stripes on the prow surface (ZERO H!)
        for ty in (-3.2, -6.2, -9.2):
            b.box((-3.8, ty, 0.018), (5.2, 0.62, 0.018), "mk_accent_paint", bucket="raw", rot=(0.0, 0.0, math.radians(-26)))
            b.box((+3.8, ty, 0.018), (5.2, 0.62, 0.018), "mk_accent_paint", bucket="raw", rot=(0.0, 0.0, math.radians(+26)))
        mk_cache["m4_carrier_prow_32m"] = b.finish(base_mats)

    # ------------------------------------------------------------------
    # D. Colossal 64m Continuous Battered Stealth-Faceted Viaduct Pier (Z = -68..-1.5)
    # ------------------------------------------------------------------
    if "m4_viaduct_pier_64m" not in mk_cache:
        b = mk.MicroBuilder("m4_viaduct_pier_64m")
        # Continuous monolithic battered octagonal armored shaft widening smoothly from top to abyss!
        p_bot = _chamfer_rect_pts(10.8, 10.8, 3.4)
        p_mid = _chamfer_rect_pts(8.2, 8.2, 2.6)
        p_top = _chamfer_rect_pts(6.6, 6.6, 2.1)
        p_cap = _chamfer_rect_pts(9.6, 9.6, 2.8)
        b.tapered_prism(p_bot, p_mid, -68.0, -34.0, mat="mk_concrete", bucket="heavy")
        b.tapered_prism(p_mid, p_top, -34.0, -7.2, mat="mk_concrete", bucket="heavy")
        b.tapered_prism(p_top, p_cap, -7.2, -2.0, mat="mk_gunmetal", bucket="heavy")
        # 4 sweeping continuous sloped armored buttress spines climbing the full 64m height!
        for ang in (0.0, 90.0, 180.0, 270.0):
            b.push_xform(Matrix.Rotation(math.radians(ang), 4, "Z"))
            sp_bot = [(-1.6, -12.6), (1.6, -12.6), (1.2, -9.2), (-1.2, -9.2)]
            sp_top = [(-1.3, -8.0), (1.3, -8.0), (1.0, -5.6), (-1.0, -5.6)]
            b.tapered_prism(sp_bot, sp_top, -66.0, -6.5, mat="mk_armor_hull", bucket="heavy")
            # Vertical recessed cyan/amber navigational altitude light channels
            for az in (-14.0, -28.0, -42.0):
                b.box((0.0, -8.8 - (-az - 14.0) * 0.075, az), (0.36, 0.35, 3.6), "mk_emissive_cyan", bucket="raw")
            b.pop_xform()
        # 3 heavy beveled structural armor banding collars along the shaft
        for cz, r in ((-12.0, 7.6), (-28.0, 8.8), (-46.0, 10.0)):
            c_pts = _chamfer_rect_pts(r, r, r * 0.30)
            b.tapered_prism(c_pts, c_pts, cz - 1.1, cz + 1.1, mat="mk_steel_frame", bucket="heavy")
        mk_cache["m4_viaduct_pier_64m"] = b.finish(base_mats)

    # ------------------------------------------------------------------
    # E. COLOSSAL UNBROKEN 320m x 110m x 34m Sweeping Battered Citadel Bastion Monolith!
    #    Grand Star Citizen Sherman / Perseus scale: HUGE unbroken 100m+ sloped armor glacis
    #    planes carved cleanly around the central 46m Hangar Trench (ZERO stitched small boxes!)
    # ------------------------------------------------------------------
    if "m4_grand_bastion_monolith_320m" not in mk_cache:
        b = mk.MicroBuilder("m4_grand_bastion_monolith_320m")
        # Left & Right monumental sweeping stealth-winged fortress wings (each 138m wide x 96m deep x 32m tall!)
        # Centered around X = +-92m so a colossal 46m-wide central hangar gorge stays carved straight into the heart!
        extra_visor = bmesh.new()
        for sx in (-1.0, 1.0):
            # Massive angled stealth-swept trapezoidal ground footprint (unbroken monolithic wing!)
            w0 = [
                (sx * 23.0, -32.0), (sx * 168.0, -4.0), (sx * 176.0, 46.0),
                (sx * 144.0, 74.0), (sx * 23.0, 74.0),
            ]
            w1 = [
                (sx * 24.5, -24.0), (sx * 156.0, 2.0), (sx * 162.0, 44.0),
                (sx * 136.0, 68.0), (sx * 24.5, 68.0),
            ]
            w2 = [
                (sx * 26.0, -18.0), (sx * 146.0, 8.0), (sx * 150.0, 42.0),
                (sx * 128.0, 62.0), (sx * 26.0, 62.0),
            ]
            if sx < 0:
                w0, w1, w2 = list(reversed(w0)), list(reversed(w1)), list(reversed(w2))
            b.tapered_prism(w0, w1, 0.0, 20.0, mat="mk_concrete", bucket="heavy")
            b.tapered_prism(w1, w2, 20.0, 32.0, mat="mk_armor_hull", bucket="heavy")
            # Bold overhanging beveled cornice cap along the sweeping 130m oblique wing brow!
            brow_t = [(x * 1.015, y * 1.015) for x, y in w2]
            b.tapered_prism(w2, brow_t, 29.8, 32.8, mat="mk_gunmetal", bucket="heavy")
            # 3 colossal spaced armored glacis ribs (every ~42m — grand monumental rhythm, NOT busy clutter!)
            for t in (0.24, 0.56, 0.84):
                rx = sx * (23.0 + t * 136.0)
                ry_f = -32.0 + t * 28.0
                b.beam((rx, ry_f - 1.5, 0.0), (rx - sx * 5.0, ry_f + 12.0, 32.0), 3.6, 4.2, "mk_gunmetal", bucket="heavy")
            # Single sleek continuous deeply recessed command-slit visor ribbon sweeping 85m across the huge armor face!
            vx0, vy0 = sx * 36.0, -24.5
            vx1, vy1 = sx * 124.0, -7.2
            vmid = ((vx0 + vx1) * 0.5, (vy0 + vy1) * 0.5)
            vlen = math.hypot(vx1 - vx0, vy1 - vy0)
            vang = math.atan2(vy1 - vy0, vx1 - vx0) if sx > 0 else math.atan2(vy0 - vy1, vx0 - vx1)
            b.box((vmid[0], vmid[1], 19.2), (vlen + 2.0, 2.2, 2.8), "mk_steel_dark", bucket="heavy", rot=(0.0, 0.0, vang))
            b.box((vmid[0], vmid[1] - 0.9, 17.6), (vlen, 0.22, 0.22), "mk_emissive_cyan", bucket="raw", rot=(0.0, 0.0, vang))
            # Add visor glass strip
            vm = Matrix.Translation(Vector((vmid[0], vmid[1] - 0.65, 19.2))) @ Matrix.Rotation(vang, 4, "Z") @ Matrix.Diagonal((vlen, 0.5, 1.5, 1.0))
            bmesh.ops.create_cube(extra_visor, size=1.0, matrix=vm)

        # Massive rear closing bridge monolith uniting left & right fortress wings behind the 46m Hangar Trench (Y=26..74)!
        cb0 = [(-26.0, 22.0), (26.0, 22.0), (26.0, 74.0), (-26.0, 74.0)]
        cb1 = [(-26.0, 28.0), (26.0, 28.0), (26.0, 68.0), (-26.0, 68.0)]
        b.tapered_prism(cb0, cb1, 0.0, 32.4, mat="mk_concrete", bucket="heavy")
        # Colossal 48m-wide overhead monolithic armored brow spanning the Hangar Trench entrance at Z=20..32.6m!
        b.chamfer_box((0.0, 12.0, 26.2), (52.0, 32.0, 12.6), cut=2.4, mat="mk_armor_hull", bucket="heavy")
        b.box((0.0, -4.2, 20.6), (44.0, 0.40, 0.42), "mk_emissive_cyan", bucket="raw")
        mk_cache["m4_grand_bastion_monolith_320m"] = _finish_macro_with_extra_slots(b, base_mats, [(extra_visor, "m4_visor_glass")])

    # ------------------------------------------------------------------
    # E2. COLOSSAL UNBROKEN 220m Upper Citadel Fortress Plinth (Z = 0..24m sitting at Z=+32m!)
    # ------------------------------------------------------------------
    if "m4_grand_upper_citadel_220m" not in mk_cache:
        b = mk.MicroBuilder("m4_grand_upper_citadel_220m")
        u0 = _chamfer_rect_pts(112.0, 42.0, 18.0)
        u1 = _chamfer_rect_pts(98.0, 35.0, 16.0)
        u2 = _chamfer_rect_pts(94.0, 33.0, 15.0)
        b.tapered_prism(u0, u1, 0.0, 18.0, mat="mk_concrete", bucket="heavy")
        b.tapered_prism(u1, u2, 18.0, 24.5, mat="mk_armor_hull", bucket="heavy")
        # Monumental unbroken central stepped glacis prow jutting smoothly forward!
        p0 = [(-44.0, -48.0), (44.0, -48.0), (54.0, -34.0), (-54.0, -34.0)]
        p1 = [(-38.0, -40.0), (38.0, -40.0), (46.0, -30.0), (-46.0, -30.0)]
        b.tapered_prism(p0, p1, 0.0, 24.0, mat="mk_gunmetal", bucket="heavy")
        # Single clean glowing horizon accent strip across the 76m prow
        b.box((0.0, -40.2, 22.8), (72.0, 0.35, 0.35), "mk_emissive_amber", bucket="raw")
        mk_cache["m4_grand_upper_citadel_220m"] = b.finish(base_mats)

    # ------------------------------------------------------------------
    # E3. SMALL-SCALE FRONTIER FORWARD OUTPOST MODULES (65m Outpost from Same Military Grammar!)
    # ------------------------------------------------------------------
    if "m4_outpost_bunker_22m" not in mk_cache:
        b = mk.MicroBuilder("m4_outpost_bunker_22m")
        # Compact gritty 22m x 16m x 8.6m battered stealth-armored forward command & comms bunker!
        b0 = _chamfer_rect_pts(11.0, 8.0, 2.4)
        b1 = _chamfer_rect_pts(9.6, 6.8, 2.0)
        b2 = _chamfer_rect_pts(9.0, 6.2, 1.8)
        b.tapered_prism(b0, b1, 0.0, 5.4, mat="mk_concrete", bucket="heavy")
        b.tapered_prism(b1, b2, 5.4, 8.4, mat="mk_armor_hull", bucket="heavy")
        # Overhanging armored blast roof cap + armored parapet skirt
        b.tapered_prism(_chamfer_rect_pts(9.4, 6.6, 1.9), _chamfer_rect_pts(9.8, 7.0, 2.0), 7.8, 8.8, mat="mk_gunmetal", bucket="heavy")
        # Sloped armored entrance blast porch on -Y flank
        b.chamfer_box((0.0, -7.8, 2.2), (6.4, 2.6, 4.4), cut=0.55, mat="mk_gunmetal", bucket="heavy")
        b.box((0.0, -9.12, 4.1), (5.2, 0.14, 0.16), "mk_emissive_amber", bucket="raw")
        # Recessed forward observation slit on upper command deck
        extra_v = bmesh.new()
        _add_prism_to_bm(extra_v, [(-5.4, -7.05), (5.4, -7.05), (5.4, -6.5), (-5.4, -6.5)], [(-5.4, -7.05), (5.4, -7.05), (5.4, -6.5), (-5.4, -6.5)], 5.7, 7.1)
        mk_cache["m4_outpost_bunker_22m"] = _finish_macro_with_extra_slots(b, base_mats, [(extra_v, "m4_visor_glass")])

    if "m4_outpost_pad_28m" not in mk_cache:
        b = mk.MicroBuilder("m4_outpost_pad_28m")
        # Compact octagonal 28m x 28m cantilevered forward landing pad slab with bold wet-slate top!
        p0 = _chamfer_rect_pts(14.0, 14.0, 4.4)
        p1 = _chamfer_rect_pts(12.2, 12.2, 3.8)
        b.tapered_prism(p1, p0, -2.2, -0.10, mat="mk_gunmetal", bucket="heavy")
        b.tapered_prism(
            [(x * 0.96, y * 0.96) for x, y in p0],
            [(x * 0.96, y * 0.96) for x, y in p0],
            -0.10, 0.02, mat="mk_ceramic_tile", bucket="heavy",
        )
        # Subtle painted octagonal landing perimeter border (NO helicopter H!)
        b.ring((0.0, 0.0, 0.025), 10.6, 10.1, 0.02, "mk_accent_paint", segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8.0))
        b.ring((0.0, 0.0, 0.025), 5.6, 5.25, 0.02, "mk_armor_hull", segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8.0))
        # 4 sloped corner deck-edge anchor foundation struts plunging into rocky ridge
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                b.beam((sx * 9.2, sy * 9.2, -16.0), (sx * 8.2, sy * 8.2, -1.8), 2.2, 2.2, "mk_concrete", bucket="heavy")
        mk_cache["m4_outpost_pad_28m"] = b.finish(base_mats)

    if "m4_outpost_barricade_16m" not in mk_cache:
        b = mk.MicroBuilder("m4_outpost_barricade_16m")
        # Heavy sloped concrete Jersey/bastion perimeter blast wall (16m x 2.2m x 3.2m)
        prof = [(-1.1, 0.0), (1.1, 0.0), (0.62, 3.1), (-0.62, 3.1)]
        b.extrude_poly(prof, 16.0, axis="X", center=(0.0, 0.0, 0.0), mat="mk_concrete", bucket="heavy")
        for rx in (-6.0, 0.0, 6.0):
            b.chamfer_box((rx, -0.45, 1.45), (0.95, 1.35, 2.85), cut=0.18, mat="mk_gunmetal", bucket="heavy")
        b.box((0.0, -0.68, 2.85), (14.6, 0.14, 0.14), "mk_emissive_amber", bucket="raw")
        mk_cache["m4_outpost_barricade_16m"] = b.finish(base_mats)

    # ------------------------------------------------------------------
    # F. Sweeping 64m-Long x 18m-Tall Sloped Hangar-Trench Cowl Flank (Continuous!)
    #    Framed on left (-X) and right (+X) of the 44m-wide Illuminated Central Hangar Trench!
    # ------------------------------------------------------------------
    if "m4_hangar_trench_cowl_64m" not in mk_cache:
        b = mk.MicroBuilder("m4_hangar_trench_cowl_64m")
        # Local X=0..18m (inner trench face at X=0, outer slope at X=18m), Y=-32..+32m (64m continuous!), Z=0..18.5m
        prof = [
            (0.0, 0.0), (18.5, 0.0), (14.5, 18.5), (1.2, 18.5),
            (-2.4, 15.2), (-2.4, 13.4), (0.6, 12.2), (0.6, 3.2), (0.0, 2.4),
        ]
        b.extrude_poly(prof, 64.0, axis="Y", center=(0.0, 0.0, 0.0), mat="mk_armor_hull", bucket="heavy")
        # Sweeping armored chamfered bevelled brow lip along the entire 64m trench upper edge!
        brow_p = [(-3.2, 14.8), (2.2, 18.8), (6.5, 18.8), (1.8, 14.0)]
        b.extrude_poly(brow_p, 64.6, axis="Y", center=(0.0, 0.0, 0.0), mat="mk_gunmetal", bucket="heavy")
        # 9 massive angled structural blast buttress ribs along the trench wall every 7.5m!
        for ry in (-28.0, -21.0, -14.0, -7.0, 0.0, 7.0, 14.0, 21.0, 28.0):
            rib_p = [(-0.8, 0.0), (2.4, 0.0), (2.4, 13.8), (-3.0, 14.8), (-3.0, 13.2), (-0.4, 11.8)]
            b.extrude_poly(rib_p, 1.35, axis="Y", center=(0.0, ry, 0.0), mat="mk_steel_frame", bucket="heavy")
        # Continuous illuminated cyan/amber trench guide strip running all 64m beneath the angled overhang!
        b.box((-2.25, 0.0, 13.55), (0.24, 62.0, 0.34), "mk_emissive_cyan", bucket="raw")
        b.box((0.12, 0.0, 2.65), (0.22, 62.0, 0.28), "mk_emissive_amber", bucket="raw")
        mk_cache["m4_hangar_trench_cowl_64m"] = b.finish(base_mats)

    # ------------------------------------------------------------------
    # G. Sweeping 56m Flared Stealth-Faceted Fleet Command Monolith!
    #    Continuous 12-storey sloped taper -> armored waist -> flared command crown!
    # ------------------------------------------------------------------
    if "m4_command_monolith_56m" not in mk_cache:
        b = mk.MicroBuilder("m4_command_monolith_56m")
        # Continuous monumental multi-stage lofted stealth monolith (Z = 0..56m — ZERO stacked floor boxes!)
        s0 = _chamfer_rect_pts(13.5, 12.0, 3.6)   # Heavy battered armored root (27m x 24m)
        s1 = _chamfer_rect_pts(9.6, 8.8, 2.6)     # Sweeping continuous inward-sloped mid-shaft (Z=24m)
        s2 = _chamfer_rect_pts(8.2, 7.8, 2.2)     # Armored neck waist (Z=35m)
        s3 = _chamfer_rect_pts(12.2, 10.6, 3.2)   # Aggressive outward-flared armored command head (Z=42m)
        s4 = _chamfer_rect_pts(11.6, 10.0, 3.0)   # Command bridge deck crown (Z=52m)
        s5 = _chamfer_rect_pts(8.6, 7.6, 2.2)     # Tapered radar & sensor turret penthouse (Z=56m)
        b.tapered_prism(s0, s1, 0.0, 24.0, mat="mk_concrete", bucket="heavy")
        b.tapered_prism(s1, s2, 24.0, 35.0, mat="mk_gunmetal", bucket="heavy")
        b.tapered_prism(s2, s3, 35.0, 42.0, mat="mk_armor_hull", bucket="heavy")
        b.tapered_prism(s3, s4, 42.0, 52.0, mat="mk_armor_hull", bucket="heavy")
        b.tapered_prism(s4, s5, 52.0, 56.0, mat="mk_gunmetal", bucket="heavy")

        # 4 soaring continuous vertical stealth-armor exoskeleton spines sweeping up all 4 corners!
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                b.beam((sx * 11.4, sy * 10.0, 0.0), (sx * 7.8, sy * 7.4, 35.0), 1.8, 1.8, "mk_gunmetal", bucket="heavy")
                b.beam((sx * 7.8, sy * 7.4, 35.0), (sx * 11.6, sy * 10.2, 42.5), 1.9, 1.9, "mk_gunmetal", bucket="heavy")
                b.beam((sx * 11.6, sy * 10.2, 42.5), (sx * 11.0, sy * 9.6, 52.5), 1.7, 1.7, "mk_gunmetal", bucket="heavy")

        # Deep-recessed sweeping panoramic wrap-around armored bridge visors at Z=44..49.5m!
        extra_v = bmesh.new()
        v_bot = _chamfer_rect_pts(12.35, 10.75, 3.25)
        v_top = _chamfer_rect_pts(12.05, 10.45, 3.15)
        _add_prism_to_bm(extra_v, v_bot, v_top, 43.8, 49.4)
        # Vertical armored bridge window mullions + overhanging stealth eyebrow + subtle cyan trim!
        for mx in (-7.2, -3.6, 0.0, 3.6, 7.2):
            b.beam((mx, -10.8, 43.4), (mx, -10.5, 49.8), 0.55, 0.65, "mk_steel_dark", bucket="heavy")
            b.beam((mx, +10.8, 43.4), (mx, +10.5, 49.8), 0.55, 0.65, "mk_steel_dark", bucket="heavy")
        b.tapered_prism(_chamfer_rect_pts(12.9, 11.3, 3.4), _chamfer_rect_pts(12.3, 10.7, 3.2), 49.4, 51.2, mat="mk_steel_dark", bucket="heavy")
        # Vertical glowing telemetry slits up the battered monolith front/back faces
        for sx in (-3.6, 3.6):
            b.beam((sx, -11.9, 4.0), (sx * 0.85, -8.5, 32.0), 0.34, 0.28, "mk_emissive_cyan", bucket="raw")
        # Glowing horizontal bridge crown collar strip
        b.ring((0.0, 0.0, 51.4), 12.1, 11.7, 0.32, "mk_emissive_cyan", segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8.0))
        b.ring((0.0, 0.0, 43.3), 12.2, 11.8, 0.28, "mk_emissive_amber", segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8.0))
        mk_cache["m4_command_monolith_56m"] = _finish_macro_with_extra_slots(b, base_mats, [(extra_v, "m4_visor_glass")])

    # ------------------------------------------------------------------
    # H. Double-Deck Armored Glass Skyvault Bridge (Spanning Twin 56m Monoliths!)
    # ------------------------------------------------------------------
    if "m4_skyvault_bridge_48m" not in mk_cache:
        b = mk.MicroBuilder("m4_skyvault_bridge_48m")
        # 48m wide (X=-24..+24) x 13m deep x 10.8m tall (Z=0..10.8) beveled double-deck command bridge
        prof = [
            (-5.4, 0.0), (5.4, 0.0), (6.6, 2.2), (6.6, 8.6), (5.2, 10.8),
            (-5.2, 10.8), (-6.6, 8.6), (-6.6, 2.2),
        ]
        b.extrude_poly(prof, 48.0, axis="X", center=(0.0, 0.0, 0.0), mat="mk_armor_hull", bucket="heavy")
        # Heavy lower box-keel + upper armored roof spine
        b.box((0.0, 0.0, 0.7), (48.4, 9.6, 1.6), "mk_gunmetal", bucket="heavy")
        b.box((0.0, 0.0, 10.1), (48.4, 9.6, 1.5), "mk_gunmetal", bucket="heavy")
        # Double-deck panoramic armored glass along front (-Y) and back (+Y)
        extra_v = bmesh.new()
        for dz in (3.4, 7.2):
            _add_prism_to_bm(
                extra_v,
                [(-22.5, -6.75), (22.5, -6.75), (22.5, 6.75), (-22.5, 6.75)],
                [(-22.5, -6.75), (22.5, -6.75), (22.5, 6.75), (-22.5, 6.75)],
                dz - 1.05, dz + 1.05,
            )
        # External vertical armored exoskeleton structural ribs every 6m
        for rx in (-18.0, -12.0, -6.0, 0.0, 6.0, 12.0, 18.0):
            b.extrude_poly(
                [(-6.9, 1.8), (6.9, 1.8), (6.9, 9.0), (5.6, 11.1), (-5.6, 11.1), (-6.9, 9.0)],
                1.1, axis="X", center=(rx, 0.0, 0.0), mat="mk_steel_frame", bucket="heavy",
            )
        b.box((0.0, -6.82, 5.35), (46.0, 0.20, 0.24), "mk_emissive_cyan", bucket="raw")
        mk_cache["m4_skyvault_bridge_48m"] = _finish_macro_with_extra_slots(b, base_mats, [(extra_v, "m4_visor_glass")])

    # ------------------------------------------------------------------
    # I. Sweeping Angled Squadron Hangar Wing (34m wide x 36m deep x 18m tall!)
    # ------------------------------------------------------------------
    if "m4_squadron_hangar_34m" not in mk_cache:
        b = mk.MicroBuilder("m4_squadron_hangar_34m")
        # Massive battered trapezoidal stealth-faceted squadron hangar shell with deep glowing hangar maw!
        # Left & right thick sloped armored wing cheeks (leaving a 22m-wide x 11.5m-tall open bay in the center!)
        for sx in (-1.0, 1.0):
            cheek = [
                (sx * 11.0, 0.0), (sx * 17.2, 0.0), (sx * 14.0, 18.0), (sx * 10.6, 18.0),
                (sx * 10.6, 11.8), (sx * 11.0, 11.2),
            ]
            b.extrude_poly(cheek, 36.0, axis="Y", center=(0.0, 0.0, 0.0), mat="mk_armor_hull", bucket="heavy")
        # Heavy sloped overhead armored hangar lintel roof spanning X=-14..+14, Z=11.4..18.2m
        roof = [(-14.2, 11.4), (14.2, 11.4), (11.2, 18.4), (-11.2, 18.4)]
        b.extrude_poly(roof, 36.4, axis="Y", center=(0.0, 0.0, 0.0), mat="mk_gunmetal", bucket="heavy")
        # Sweeping protruding front blast-cowl hood overhanging -Y by 3.2m
        b.chamfer_box((0.0, -18.8, 14.6), (26.0, 4.4, 3.8), cut=0.85, mat="mk_steel_frame", bucket="heavy")
        # Recessed dark armored rear interior bulkhead + glowing warm/cyan hangar bay illumination strip!
        b.box((0.0, 14.8, 6.2), (22.4, 3.0, 12.4), "mk_steel_dark", bucket="heavy")
        b.box((0.0, -17.6, 11.5), (21.6, 0.45, 0.42), "mk_emissive_cyan", bucket="raw")
        b.box((0.0, 13.1, 10.4), (19.6, 0.40, 0.65), "mk_emissive_warm", bucket="raw")
        for sx in (-10.8, 10.8):
            b.box((sx, -17.8, 5.8), (0.35, 0.45, 10.2), "mk_emissive_amber", bucket="raw")
        mk_cache["m4_squadron_hangar_34m"] = b.finish(base_mats)

    # ------------------------------------------------------------------
    # J. Heavy Sculpted Orbital Railgun Barbette (24m Twin EM Barrels!)
    # ------------------------------------------------------------------
    if "m4_orbital_railgun_barbette" not in mk_cache:
        b = mk.MicroBuilder("m4_orbital_railgun_barbette")
        # Massive sloped octagonal armored barbette base (18m diameter, Z=0..5.2m)
        rb0 = _chamfer_rect_pts(9.2, 9.2, 3.6)
        rb1 = _chamfer_rect_pts(7.2, 7.2, 2.8)
        b.tapered_prism(rb0, rb1, 0.0, 5.2, mat="mk_concrete", bucket="heavy")
        b.ring((0.0, 0.0, 5.45), 6.4, 5.2, 0.9, "mk_gunmetal", segs=16, bucket="heavy")
        # Sleek stealth-faceted angled turret head (Z=5.8..12.4m)
        th0 = _chamfer_rect_pts(5.8, 7.6, 2.0)
        th1 = _chamfer_rect_pts(4.4, 5.8, 1.5)
        b.tapered_prism(th0, th1, 5.8, 12.2, mat="mk_armor_hull", bucket="heavy")
        # Twin 24m-long elevated (34 deg) rifled electromagnetic railgun barrels pointing -Y & upward!
        b.push_xform(Matrix.Translation(Vector((0.0, -1.6, 9.6))) @ Matrix.Rotation(math.radians(34.0), 4, "X"))
        for sx in (-2.05, +2.05):
            # Armored breech cradle + twin parallel upper/lower magnetic accelerator rails!
            b.chamfer_box((sx, -3.5, 0.0), (1.85, 7.8, 2.15), cut=0.32, mat="mk_gunmetal", bucket="heavy")
            b.box((sx, -14.2, +0.62), (1.10, 21.0, 0.56), "mk_armor_hull", bucket="heavy")
            b.box((sx, -14.2, -0.62), (1.10, 21.0, 0.56), "mk_armor_hull", bucket="heavy")
            # Glowing cyan electromagnetic rail core running between the twin rails!
            b.box((sx, -14.0, 0.0), (0.34, 19.6, 0.36), "mk_emissive_cyan", bucket="raw")
            # Heavy muzzle magnetic brake rings every 3.6m along barrel
            for by in (-8.5, -12.5, -16.5, -20.5, -23.8):
                b.chamfer_box((sx, by, 0.0), (1.52, 0.72, 1.98), cut=0.22, mat="mk_steel_frame", bucket="mech")
        b.pop_xform()
        mk_cache["m4_orbital_railgun_barbette"] = b.finish(base_mats)

    # ------------------------------------------------------------------
    # K. Slender Piercing Atmospheric Skybeam Emitter Monolith (Razor-thin 340m beam!)
    # ------------------------------------------------------------------
    if "m4_skybeam_monolith" not in mk_cache:
        b = mk.MicroBuilder("m4_skybeam_monolith")
        # Battered 18m armored emitter spire base
        p0 = _chamfer_rect_pts(4.6, 4.6, 1.5)
        p1 = _chamfer_rect_pts(2.4, 2.4, 0.8)
        b.tapered_prism(p0, p1, 0.0, 18.0, mat="mk_gunmetal", bucket="heavy")
        for ang in (0.0, 90.0, 180.0, 270.0):
            b.push_xform(Matrix.Rotation(math.radians(ang), 4, "Z"))
            b.beam((0.0, -4.4, 0.0), (0.0, -2.0, 19.5), 0.75, 0.95, "mk_armor_hull", bucket="heavy")
            b.pop_xform()
        b.ring((0.0, 0.0, 18.4), 2.1, 1.2, 0.95, "mk_steel_frame", segs=12, bucket="mech")
        b.cylinder((0.0, 0.0, 18.8), 0.85, 0.45, "mk_emissive_cyan", segs=16, bucket="raw")
        # Ultra-slender tapered piercing skybeam (r_bot=0.42m -> r_top=0.14m, height 340m!)
        extra_sb = bmesh.new()
        bmesh.ops.create_cone(
            extra_sb, cap_ends=False, segments=16, radius1=0.42, radius2=0.14, depth=340.0,
            matrix=Matrix.Translation(Vector((0.0, 0.0, 18.8 + 170.0))),
        )
        for f in extra_sb.faces:
            f.smooth = True
        mk_cache["m4_skybeam_monolith"] = _finish_macro_with_extra_slots(b, base_mats, [(extra_sb, "m4_skybeam")])

    # ------------------------------------------------------------------
    # L. Razor-Thin 96m Glowing Approach Laser Corridor Beam Pair (extends -Y!)
    # ------------------------------------------------------------------
    if "m4_laser_corridor_96m" not in mk_cache:
        b = mk.MicroBuilder("m4_laser_corridor_96m")
        # Armored twin-lens deck emitter housing at Y=0 projecting razor-thin red upper + cyan lower rails 96m!
        b.chamfer_box((0.0, 0.0, 0.55), (0.72, 1.45, 1.10), cut=0.12, mat="mk_gunmetal", bucket="mech")
        extra_r = bmesh.new()
        extra_c = bmesh.new()
        rot_y = Matrix.Rotation(math.pi * 0.5, 4, "X")
        # Razor-thin 0.095m glowing red upper approach laser + 0.075m cyan lower guide filament
        bmesh.ops.create_cone(
            extra_r, cap_ends=True, segments=10, radius1=0.095, radius2=0.065, depth=96.0,
            matrix=Matrix.Translation(Vector((0.0, -48.6, 0.92))) @ rot_y,
        )
        bmesh.ops.create_cone(
            extra_c, cap_ends=True, segments=10, radius1=0.072, radius2=0.050, depth=96.0,
            matrix=Matrix.Translation(Vector((0.0, -48.6, 0.34))) @ rot_y,
        )
        # Subtle delicate holographic distance tick bars every 16m along the laser lane (NOT clunky hoops!)
        for dy in (-16.0, -32.0, -48.0, -64.0, -80.0):
            bmesh.ops.create_cube(
                extra_r, size=1.0,
                matrix=Matrix.Translation(Vector((0.0, dy, 0.63))) @ Matrix.Diagonal((0.07, 0.16, 0.60, 1.0)),
            )
        mk_cache["m4_laser_corridor_96m"] = _finish_macro_with_extra_slots(
            b, base_mats, [(extra_r, "m4_laser_red"), (extra_c, "m4_laser_cyan")],
        )

    # ------------------------------------------------------------------
    # M. Translucent 3D Holographic Orbital / Canyon Tactical Projection (War Room!)
    # ------------------------------------------------------------------
    if "m4_holo_canyon_projection" not in mk_cache:
        # Built cleanly with delicate translucent cyan & amber holographic geometry floating above mk_int_holo_pedestal!
        holo_cyan = _make_holo_translucent_mat("MIL4_HoloCyan", (0.12, 0.92, 1.00), strength=6.2, opacity=0.46)
        holo_amber = _make_holo_translucent_mat("MIL4_HoloAmber", (1.00, 0.58, 0.12), strength=7.5, opacity=0.62)
        holo_red = _make_holo_translucent_mat("MIL4_HoloRed", (1.00, 0.18, 0.10), strength=8.5, opacity=0.70)

        mesh = bpy.data.meshes.new("m4_holo_canyon_projection")
        mesh.materials.append(holo_cyan)
        mesh.materials.append(holo_amber)
        mesh.materials.append(holo_red)
        bm = bmesh.new()

        def _add_box_h(c, sz, midx, rot=(0.0, 0.0, 0.0)):
            m = Matrix.Translation(Vector(c)) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*sz, 1.0))
            r = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
            vs = set(r["verts"])
            for f in bm.faces:
                if all(v in vs for v in f.verts):
                    f.material_index = midx

        def _add_ring_h(c, r_out, r_in, h, midx, segs=36, rot=(0.0, 0.0, 0.0)):
            m = Matrix.Translation(Vector(c)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
            hz = h * 0.5
            ob, ot, ib, it = [], [], [], []
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                ca, sa = math.cos(a), math.sin(a)
                ob.append(bm.verts.new(m @ Vector((ca * r_out, sa * r_out, -hz))))
                ot.append(bm.verts.new(m @ Vector((ca * r_out, sa * r_out, +hz))))
                ib.append(bm.verts.new(m @ Vector((ca * r_in, sa * r_in, -hz))))
                it.append(bm.verts.new(m @ Vector((ca * r_in, sa * r_in, +hz))))
            for i in range(segs):
                j = (i + 1) % segs
                for q in ((ob[i], ob[j], ot[j], ot[i]), (ib[j], ib[i], it[i], it[j]), (ot[i], ot[j], it[j], it[i]), (ib[i], ib[j], ob[j], ob[i])):
                    try:
                        f = bm.faces.new(q)
                        f.material_index = midx
                    except ValueError:
                        pass

        # 1. Translucent miniature 3D canyon topographic mesh (15x15 smooth glowing terrain grid, R=0.76m!)
        gn = 17
        gverts = []
        for iy in range(gn):
            row = []
            for ix in range(gn):
                u = (ix / (gn - 1) - 0.5) * 1.48
                v = (iy / (gn - 1) - 0.5) * 1.48
                rad = math.hypot(u, v)
                # Gorge carved in front (-Y), alpine peaks rising at rear (+Y) & flanks!
                h = 0.05 + max(0.0, (v + 0.10)) * 0.24 * (0.65 + 0.35 * math.cos(u * 5.2) * math.cos(v * 4.5))
                h += max(0.0, abs(u) - 0.34) * 0.26 * (0.7 + 0.3 * math.sin(v * 6.0))
                if rad > 0.78:
                    h *= max(0.0, 1.0 - (rad - 0.78) * 3.5)
                row.append(bm.verts.new((u, v, h)))
            gverts.append(row)
        for iy in range(gn - 1):
            for ix in range(gn - 1):
                if math.hypot((ix / (gn - 1) - 0.5) * 1.48, (iy / (gn - 1) - 0.5) * 1.48) < 0.74:
                    f = bm.faces.new([gverts[iy][ix], gverts[iy][ix + 1], gverts[iy + 1][ix + 1], gverts[iy + 1][ix]])
                    f.material_index = 0
                    f.smooth = True

        # 2. Delicate glowing miniature 3-arm Sherman Citadel tactical blueprint floating at Z=0.16..0.34m!
        for ax in (-0.22, 0.0, 0.22):
            _add_box_h((ax, -0.14, 0.18), (0.075, 0.34, 0.022), 0)
            # Mini crimson/amber approach laser vectors extending forward!
            _add_box_h((ax - 0.028, -0.42, 0.185), (0.008, 0.26, 0.008), 2)
            _add_box_h((ax + 0.028, -0.42, 0.185), (0.008, 0.26, 0.008), 2)
        # Mini rear bastion + twin command monolith spires!
        _add_box_h((0.0, 0.14, 0.22), (0.58, 0.22, 0.08), 0)
        _add_box_h((-0.11, 0.18, 0.31), (0.065, 0.065, 0.18), 1)
        _add_box_h((+0.11, 0.18, 0.31), (0.065, 0.065, 0.18), 1)
        _add_box_h((0.0, 0.18, 0.34), (0.20, 0.036, 0.028), 1)

        # 3. Delicate concentric holographic orbital radar & defense rings + tactical fleet markers!
        _add_ring_h((0.0, 0.0, 0.04), 0.78, 0.762, 0.012, 0, segs=48)
        _add_ring_h((0.0, 0.0, 0.24), 0.62, 0.608, 0.010, 0, segs=48)
        _add_ring_h((0.0, 0.0, 0.44), 0.44, 0.428, 0.012, 1, segs=40, rot=(math.radians(14), math.radians(-8), 0.0))
        _add_ring_h((0.0, 0.0, 0.56), 0.28, 0.270, 0.010, 0, segs=36, rot=(math.radians(-12), math.radians(10), 0.0))
        # Subtle glowing vertical sensor ticks & amber tactical patrol markers
        for ang, rr, zz, mi in (
            (25, 0.48, 0.38, 1), (118, 0.52, 0.42, 2), (215, 0.44, 0.35, 1), (310, 0.56, 0.48, 2),
        ):
            rad = math.radians(ang)
            px, py = math.cos(rad) * rr, math.sin(rad) * rr
            _add_box_h((px, py, zz), (0.032, 0.032, 0.032), mi, rot=(0.4, 0.4, rad))
            _add_box_h((px, py, zz * 0.5), (0.006, 0.006, zz), mi)

        bm.normal_update()
        bm.to_mesh(mesh)
        bm.free()
        mesh["mk_slot_keys"] = json.dumps(["_holo_c", "_holo_a", "_holo_r"])
        mk_cache["m4_holo_canyon_projection"] = mesh


# ==============================================================================================
# 3. Real Sculpted 171k-Tri Wyvern V4.5 Gunship Loader & PBR Dresser (ZERO Blocky Ships!)
# ==============================================================================================
class WyvernFleetCache:
    """Imports `SourceAssets/generated/ship_v4/ship.glb` once, applies crisp aerospace PBR, and grounds at Z=0."""

    def __init__(self) -> None:
        self._parts: list[tuple[bpy.types.Mesh, Matrix]] | None = None
        self.tris: int = 0

    def _get_wyvern_mat(self, slot_name: str) -> bpy.types.Material:
        key = f"MIL4_Wyvern_{slot_name}"
        existing = bpy.data.materials.get(key)
        if existing is not None:
            return existing
        s = slot_name.lower().split(".")[0]
        if s == "hull_primary":
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.68, 0.72, 0.78), climate="arctic", climate_amount=0.04,
                wealth=0.92, wear=0.16, uv_scale=0.65, triplanar=True, rough_bias=-0.10, metallic_override=0.42, bump_strength=0.22,
            )
        if s in ("hull_secondary", "interior_panel"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.28, 0.33, 0.40), climate="arctic", climate_amount=0.04,
                wealth=0.90, wear=0.20, uv_scale=0.70, triplanar=True, rough_bias=-0.06, metallic_override=0.70, bump_strength=0.28,
            )
        if s == "hull_accent":
            return pbr.get_layered_material(
                key, "painted_steel", tint=(0.88, 0.30, 0.08), climate="none", climate_amount=0.0,
                wealth=0.92, wear=0.18, uv_scale=0.80, triplanar=True, rough_bias=-0.05, metallic_override=0.24, bump_strength=0.26,
            )
        if s in ("armor_dark", "hull_trim", "hull_trim_sheet", "decal_dark", "interior_dark", "machinery"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.13, 0.16, 0.20), climate="none", climate_amount=0.0,
                wealth=0.88, wear=0.22, uv_scale=0.85, triplanar=True, rough_bias=0.0, metallic_override=0.84, bump_strength=0.30,
            )
        if s == "metal_bare":
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.66, 0.70, 0.76), climate="none", climate_amount=0.0,
                wealth=0.96, wear=0.10, uv_scale=1.10, triplanar=True, rough_bias=-0.22, metallic_override=0.94, bump_strength=0.18,
            )
        if s in ("metal_dark", "floor_grate"):
            return pbr.get_layered_material(
                key, "brushed_titanium", tint=(0.16, 0.18, 0.22), climate="none", climate_amount=0.0,
                wealth=0.88, wear=0.24, uv_scale=1.0, triplanar=True, rough_bias=-0.06, metallic_override=0.88, bump_strength=0.32,
            )
        if s == "glass":
            return _make_reflective_visor_glass(key, tint=(0.05, 0.11, 0.17), emit_rgb=(0.14, 0.32, 0.44), emit_str=0.35)
        if s in ("seat_fabric", "rubber"):
            return pbr.get_layered_material(
                key, "canvas_tarp", tint=(0.08, 0.09, 0.11), climate="none", climate_amount=0.0,
                wealth=0.90, wear=0.16, uv_scale=2.2, triplanar=True, rough_bias=0.24, metallic_override=0.0, bump_strength=0.28,
            )
        if s == "hazard":
            return pbr.get_layered_material(
                key, "painted_steel", tint=(0.94, 0.56, 0.08), climate="none", climate_amount=0.0,
                wealth=0.92, wear=0.18, uv_scale=1.0, triplanar=True, rough_bias=0.04, metallic_override=0.16, bump_strength=0.28,
            )
        if s == "engine_glow":
            return pbr.get_emissive_material(key, (0.14, 0.88, 1.00), strength=15.0)
        if s == "light_white":
            return pbr.get_emissive_material(key, (0.95, 0.98, 1.00), strength=12.0)
        if s == "light_red":
            return pbr.get_emissive_material(key, (1.00, 0.12, 0.06), strength=12.0)
        if s == "light_green":
            return pbr.get_emissive_material(key, (0.14, 0.98, 0.36), strength=12.0)
        return pbr.get_layered_material(
            key, "brushed_titanium", tint=(0.38, 0.42, 0.48), climate="none", climate_amount=0.0,
            wealth=0.90, wear=0.18, uv_scale=0.80, triplanar=True, metallic_override=0.72, bump_strength=0.26,
        )

    def _load(self) -> list[tuple[bpy.types.Mesh, Matrix]]:
        if self._parts is not None:
            return self._parts
        ship_dir = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4")
        primary = None
        for cand in ("ship.glb", "wyvern_v4.glb"):
            p = os.path.join(ship_dir, cand)
            if os.path.isfile(p):
                primary = p
                break
        if primary is None:
            print("[military_v4_composer] WARNING: ship_v4/ship.glb not found!", flush=True)
            self._parts = []
            return self._parts

        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=primary)
        imported = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()
        mesh_objs = [o for o in imported if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0]

        # Also import separate deployed landing gear GLBs if present (gives full 171k-tri grounded stance!)
        gear_files = [
            os.path.join(ship_dir, gname)
            for gname in (
                "part_gear_main_l.glb",
                "part_gear_main_r.glb",
                "part_gear_nose.glb",
                "part_gear_nose_foot.glb",
                "part_gear_nose_brace.glb",
            )
            if os.path.isfile(os.path.join(ship_dir, gname))
        ]
        if gear_files:
            for gp in gear_files:
                b_g = set(bpy.data.objects)
                bpy.ops.import_scene.gltf(filepath=gp)
                g_objs = [o for o in bpy.data.objects if o not in b_g]
                bpy.context.view_layer.update()
                imported.extend(g_objs)
                mesh_objs.extend([o for o in g_objs if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0])

        lo_x = lo_y = lo_z = 1e9
        hi_x = hi_y = hi_z = -1e9
        total_tris = 0
        parts: list[tuple[bpy.types.Mesh, Matrix]] = []
        for o in mesh_objs:
            mw = o.matrix_world.copy()
            m = o.data
            for i, mat in enumerate(m.materials):
                if mat is not None:
                    m.materials[i] = self._get_wyvern_mat(mat.name)
            m.calc_loop_triangles()
            total_tris += len(m.loop_triangles)
            for v in m.vertices:
                wp = mw @ v.co
                lo_x, hi_x = min(lo_x, wp.x), max(hi_x, wp.x)
                lo_y, hi_y = min(lo_y, wp.y), max(hi_y, wp.y)
                lo_z, hi_z = min(lo_z, wp.z), max(hi_z, wp.z)
            m.use_fake_user = True
            for mat in m.materials:
                if mat is not None:
                    mat.use_fake_user = True
            parts.append((m, mw))

        cx = (lo_x + hi_x) * 0.5
        cy = (lo_y + hi_y) * 0.5
        shift = Matrix.Translation(Vector((-cx, -cy, -lo_z)))
        self._parts = [(m, shift @ mw) for (m, mw) in parts]
        self.tris = total_tris
        for o in imported:
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)
        print(
            f"[military_v4_composer] Loaded Wyvern V4.5 ({os.path.basename(primary)}): "
            f"{len(self._parts)} parts, {total_tris:,d} tris, "
            f"{hi_x - lo_x:.2f}m x {hi_y - lo_y:.2f}m x {hi_z - lo_z:.2f}m",
            flush=True,
        )
        return self._parts

    def place(
        self,
        collection: bpy.types.Collection,
        loc: tuple[float, float, float],
        yaw_deg: float = 0.0,
        scale: float = 1.0,
        tag: str = "WyvernV45",
    ) -> int:
        parts = self._load()
        if not parts:
            return 0
        root_m = (
            Matrix.Translation(Vector(loc))
            @ Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
            @ Matrix.Scale(scale, 4)
        )
        for idx, (mesh, local_m) in enumerate(parts):
            obj = bpy.data.objects.new(f"{tag}_{idx:02d}", mesh)
            obj.matrix_world = root_m @ local_m
            collection.objects.link(obj)
        return self.tris


# ==============================================================================================
# 4. High-Detail Planetary Environments (Craggy Snowy Alpine Cliffs, Storm Ocean, Obsidian Lava)
# ==============================================================================================
def _make_craggy_alpine_material(name: str = "MIL4_Env_AlpineCrag") -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    # Multi-scale rocky crag noise for crisp dark wet granite strata + wind-scoured snow ridges!
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.012
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.66
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    n_crag = nt.nodes.new("ShaderNodeTexNoise")
    n_crag.inputs["Scale"].default_value = 0.068
    n_crag.inputs["Detail"].default_value = 10.0
    n_crag.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], n_crag.inputs["Vector"])

    # Snow clings tightly to flatter upper ledges (Normal.Z > 0.66) + noisy wind-streaks!
    alt_mr = nt.nodes.new("ShaderNodeMapRange")
    alt_mr.inputs["From Min"].default_value = 15.0
    alt_mr.inputs["From Max"].default_value = 145.0
    alt_mr.clamp = True
    nt.links.new(sep_p.outputs["Z"], alt_mr.inputs["Value"])

    slope_add = nt.nodes.new("ShaderNodeMath")
    slope_add.operation = "ADD"
    nt.links.new(sep_n.outputs["Z"], slope_add.inputs[0])
    n_bias = nt.nodes.new("ShaderNodeMapRange")
    n_bias.inputs["From Min"].default_value = 0.0
    n_bias.inputs["From Max"].default_value = 1.0
    n_bias.inputs["To Min"].default_value = -0.18
    n_bias.inputs["To Max"].default_value = +0.16
    nt.links.new(n_macro.outputs["Fac"], n_bias.inputs["Value"])
    nt.links.new(n_bias.outputs["Result"], slope_add.inputs[1])

    slope_mr = nt.nodes.new("ShaderNodeMapRange")
    slope_mr.inputs["From Min"].default_value = 0.64
    slope_mr.inputs["From Max"].default_value = 0.80
    slope_mr.clamp = True
    nt.links.new(slope_add.outputs["Value"], slope_mr.inputs["Value"])

    snow_mul = nt.nodes.new("ShaderNodeMath")
    snow_mul.operation = "MULTIPLY"
    nt.links.new(alt_mr.outputs["Result"], snow_mul.inputs[0])
    nt.links.new(slope_mr.outputs["Result"], snow_mul.inputs[1])

    # Deep dark slate-granite rock faces contrasting strongly with crisp cool alpine snow!
    rock_mix = nt.nodes.new("ShaderNodeMix")
    rock_mix.data_type = "RGBA"
    rock_mix.inputs[6].default_value = (0.025, 0.032, 0.045, 1.0)
    rock_mix.inputs[7].default_value = (0.095, 0.115, 0.145, 1.0)
    nt.links.new(n_crag.outputs["Fac"], rock_mix.inputs[0])

    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    col_mix.inputs[7].default_value = (0.76, 0.83, 0.92, 1.0)
    nt.links.new(snow_mul.outputs["Value"], col_mix.inputs[0])
    nt.links.new(rock_mix.outputs[2], col_mix.inputs[6])
    nt.links.new(col_mix.outputs[2], bsdf.inputs["Base Color"])

    r_mix = nt.nodes.new("ShaderNodeMix")
    r_mix.data_type = "FLOAT"
    r_mix.inputs[2].default_value = 0.86
    r_mix.inputs[3].default_value = 0.56
    nt.links.new(snow_mul.outputs["Value"], r_mix.inputs[0])
    nt.links.new(r_mix.outputs[0], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = 2.6
    nt.links.new(n_crag.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_cloud_layer_mat(
    name: str,
    rgb: tuple[float, float, float] = (0.64, 0.74, 0.86),
    alpha: float = 0.34,
    emit_rgb: tuple[float, float, float] | None = None,
    emit_str: float = 0.24,
) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 0.0068
    n1.inputs["Detail"].default_value = 8.0
    n1.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.36
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (alpha, alpha, alpha, 1.0)
    nt.links.new(n1.outputs["Fac"], ramp.inputs["Fac"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.96
    er = emit_rgb if emit_rgb is not None else (rgb[0] * 0.45, rgb[1] * 0.52, rgb[2] * 0.62)
    if bsdf.inputs.get("Emission Color") is not None:
        bsdf.inputs["Emission Color"].default_value = (*er, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ramp.outputs["Color"], mix_sh.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])

    mix_s = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_s.inputs["Fac"])
    nt.links.new(mix_sh.outputs["Shader"], mix_s.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[2])
    nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_stormy_ocean_mat(name: str = "MIL4_Env_PelagosOcean") -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Metallic"].default_value = 0.08

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    n_big = nt.nodes.new("ShaderNodeTexNoise")
    n_big.inputs["Scale"].default_value = 0.030
    n_big.inputs["Detail"].default_value = 8.0
    n_big.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_big.inputs["Vector"])

    n_rip = nt.nodes.new("ShaderNodeTexNoise")
    n_rip.inputs["Scale"].default_value = 0.22
    n_rip.inputs["Detail"].default_value = 7.0
    nt.links.new(geom.outputs["Position"], n_rip.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -50.2
    mr.inputs["From Max"].default_value = -45.4
    mr.clamp = True
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    foam_mul = nt.nodes.new("ShaderNodeMath")
    foam_mul.operation = "MULTIPLY"
    nt.links.new(mr.outputs["Result"], foam_mul.inputs[0])
    nt.links.new(n_big.outputs["Fac"], foam_mul.inputs[1])

    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    col_mix.inputs[6].default_value = (0.012, 0.042, 0.072, 1.0)
    col_mix.inputs[7].default_value = (0.64, 0.80, 0.88, 1.0)
    nt.links.new(foam_mul.outputs["Value"], col_mix.inputs[0])
    nt.links.new(col_mix.outputs[2], bsdf.inputs["Base Color"])

    r_mix = nt.nodes.new("ShaderNodeMix")
    r_mix.data_type = "FLOAT"
    r_mix.inputs[2].default_value = 0.055
    r_mix.inputs[3].default_value = 0.38
    nt.links.new(foam_mul.outputs["Value"], r_mix.inputs[0])
    nt.links.new(r_mix.outputs[0], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.54
    bump.inputs["Distance"].default_value = 0.90
    nt.links.new(n_rip.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_obsidian_magma_mat(name: str = "MIL4_Env_CinderMagma") -> bpy.types.Material:
    """Refined volcanic obsidian crust with sharp glowing molten river veins (15-20% molten — never blown out!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.018, 0.015, 0.018, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.62

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_warp = nt.nodes.new("ShaderNodeTexNoise")
    n_warp.inputs["Scale"].default_value = 0.011
    n_warp.inputs["Detail"].default_value = 8.0
    n_warp.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_warp.inputs["Vector"])

    w_scale = nt.nodes.new("ShaderNodeVectorMath")
    w_scale.operation = "SCALE"
    w_scale.inputs["Scale"].default_value = 62.0
    nt.links.new(n_warp.outputs["Color"], w_scale.inputs[0])

    w_add = nt.nodes.new("ShaderNodeVectorMath")
    w_add.operation = "ADD"
    nt.links.new(geom.outputs["Position"], w_add.inputs[0])
    nt.links.new(w_scale.outputs["Vector"], w_add.inputs[1])

    n_vein = nt.nodes.new("ShaderNodeTexNoise")
    n_vein.inputs["Scale"].default_value = 0.0072
    n_vein.inputs["Detail"].default_value = 9.0
    n_vein.inputs["Roughness"].default_value = 0.68
    nt.links.new(w_add.outputs["Vector"], n_vein.inputs["Vector"])

    sub = nt.nodes.new("ShaderNodeMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = 0.50
    nt.links.new(n_vein.outputs["Fac"], sub.inputs[0])

    absv = nt.nodes.new("ShaderNodeMath")
    absv.operation = "ABSOLUTE"
    nt.links.new(sub.outputs["Value"], absv.inputs[0])

    # Crisp narrow molten veins (0..0.022) meandering across dark cracked obsidian crust (~15% molten!)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.000
    ramp.color_ramp.elements[0].color = (1.00, 0.66, 0.16, 1.0)
    e1 = ramp.color_ramp.elements.new(0.009)
    e1.color = (0.90, 0.16, 0.02, 1.0)
    ramp.color_ramp.elements[2].position = 0.022
    ramp.color_ramp.elements[2].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(absv.outputs["Value"], ramp.inputs["Fac"])

    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 11.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = 1.6
    nt.links.new(n_vein.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_mil4_environment(collection: bpy.types.Collection, biome: str = "vesper") -> None:
    """High-res jagged ridged alpine/volcanic cliff gorge + drifting cloud deck / storm ocean / magma caldera."""
    nx, ny = 220, 220
    span_x, span_y = 2200.0, 2200.0
    xs = np.linspace(-span_x * 0.5, span_x * 0.5, nx)
    ys = np.linspace(-span_y * 0.5 + 180.0, span_y * 0.5 + 180.0, ny)
    xx, yy = np.meshgrid(xs, ys)

    # Sharp 6-octave ridged multifractal elevation (crisp alpine peaks & gullies, ZERO smooth blobs!)
    h = np.zeros_like(xx)
    weight = np.ones_like(xx)
    freqs = (
        (0.0034, 1.00, 0.5),
        (0.0072, 0.54, 1.8),
        (0.0155, 0.29, 3.2),
        (0.0320, 0.15, 4.9),
        (0.0640, 0.075, 6.4),
        (0.1250, 0.035, 8.1),
    )
    for freq, amp, ph in freqs:
        n1 = np.sin(xx * freq + ph) * np.cos(yy * freq * 1.17 - ph * 0.65)
        n2 = np.cos((xx * 0.74 + yy * 0.67) * freq * 1.29 + ph * 1.3) * np.sin((xx * 0.62 - yy * 0.78) * freq * 0.94)
        ridge = 1.0 - np.abs(n1 * 0.54 + n2 * 0.46)
        ridge = np.clip(ridge, 0.0, 1.0) ** 2.15
        h += amp * ridge * weight
        weight = np.clip(0.45 + 0.95 * ridge, 0.35, 1.25)

    if biome == "vesper":
        rear_wall = np.clip((yy - 280.0) / 560.0, 0.0, 1.0) ** 1.25
        flank_wall = np.clip((np.abs(xx) - 310.0) / 500.0, 0.0, 1.0) ** 1.35
        valley_clear = np.clip((yy + 160.0) / 340.0, 0.0, 1.0)
        m_mask = np.clip(np.maximum(rear_wall, flank_wall * valley_clear * 0.80), 0.0, 1.0)
        zz = -72.0 + m_mask * (230.0 * h + 72.0)
        carve = np.exp(-((xx / 240.0) ** 4)) * np.exp(-(((yy - 20.0) / 230.0) ** 4))
        zz = zz * (1.0 - 0.90 * carve) - 66.0 * (0.90 * carve)
        mat = _make_craggy_alpine_material()
    elif biome == "cinder":
        rear_wall = np.clip((yy - 180.0) / 380.0, 0.0, 1.0) ** 1.25
        flank_wall = np.clip((np.abs(xx) - 220.0) / 380.0, 0.0, 1.0) ** 1.35
        m_mask = np.clip(np.maximum(rear_wall, flank_wall * 0.85), 0.0, 1.0)
        zz = -66.0 + m_mask * (225.0 * h + 85.0)
        carve = np.exp(-((xx / 215.0) ** 4)) * np.exp(-(((yy - 10.0) / 195.0) ** 4))
        zz = zz * (1.0 - 0.92 * carve) - 64.0 * (0.92 * carve)
        mat = pbr.get_layered_material(
            "MIL4_Env_CinderBasalt", "cliff_rock",
            tint=(0.08, 0.065, 0.07), climate="volcanic", climate_amount=0.55,
            wealth=0.20, wear=0.82, uv_scale=0.025, triplanar=True,
            rough_bias=0.08, bump_strength=1.5,
        )
    else:
        ring = np.clip((np.hypot(xx, yy - 160.0) - 360.0) / 380.0, 0.0, 1.0)
        rear_bias = np.clip((yy - 180.0) / 380.0, 0.0, 1.0)
        zz = -68.0 + (ring * rear_bias) * (175.0 * h + 48.0)
        mat = pbr.get_layered_material(
            "MIL4_Env_PelagosRock", "cliff_rock",
            tint=(0.09, 0.13, 0.17), climate="temperate", climate_amount=0.42,
            wealth=0.30, wear=0.78, uv_scale=0.028, triplanar=True,
            rough_bias=-0.12, bump_strength=1.4,
        )

    bm = bmesh.new()
    verts = [[bm.verts.new((float(xx[j, i]), float(yy[j, i]), float(zz[j, i]))) for i in range(nx)] for j in range(ny)]
    for j in range(ny - 1):
        for i in range(nx - 1):
            bm.faces.new([verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]])
    mesh = bpy.data.meshes.new(f"MIL4_Terrain_{biome}")
    bm.to_mesh(mesh)
    bm.free()
    # Flat-ish craggy facets on cliffs look much sharper than mushy smooth shading!
    mesh.shade_smooth()
    mesh.materials.append(mat)
    collection.objects.link(bpy.data.objects.new(f"MIL4_Terrain_{biome}", mesh))

    if biome == "vesper":
        # Multi-layered drifting alpine cloud gorge decks wrapping around the 64m piers!
        for idx, (cz, alpha, rgb) in enumerate((
            (-58.0, 0.94, (0.56, 0.66, 0.78)),
            (-44.0, 0.46, (0.68, 0.78, 0.88)),
            (-32.0, 0.26, (0.76, 0.84, 0.92)),
            (-21.0, 0.13, (0.82, 0.88, 0.94)),
        )):
            bm_c = bmesh.new()
            bmesh.ops.create_grid(bm_c, x_segments=44, y_segments=44, size=1100.0)
            for v in bm_c.verts:
                v.co.z = cz + 3.6 * math.sin(v.co.x * 0.014 + idx * 1.1) * math.cos(v.co.y * 0.012 - idx)
            mc = bpy.data.meshes.new(f"MIL4_Cloud_{idx}")
            bm_c.to_mesh(mc)
            bm_c.free()
            mc.shade_smooth()
            mc.materials.append(_make_cloud_layer_mat(f"MIL4_CloudMat_{idx}", rgb=rgb, alpha=alpha))
            collection.objects.link(bpy.data.objects.new(f"MIL4_Cloud_{idx}", mc))
    elif biome == "pelagos":
        bm_o = bmesh.new()
        bmesh.ops.create_grid(bm_o, x_segments=160, y_segments=160, size=1150.0)
        for v in bm_o.verts:
            x, y = v.co.x, v.co.y
            v.co.z = (
                -50.0
                + 2.10 * math.sin(x * 0.042 + y * 0.030)
                + 1.35 * math.cos(x * 0.086 - y * 0.060)
                + 0.68 * math.sin(x * 0.165 + y * 0.135)
            )
        mo = bpy.data.meshes.new("MIL4_PelagosOcean")
        bm_o.to_mesh(mo)
        bm_o.free()
        mo.shade_smooth()
        mo.materials.append(_make_stormy_ocean_mat())
        collection.objects.link(bpy.data.objects.new("MIL4_PelagosOcean", mo))
        bm_m = bmesh.new()
        bmesh.ops.create_grid(bm_m, x_segments=28, y_segments=28, size=1000.0)
        for v in bm_m.verts:
            v.co.z = -38.0 + 1.8 * math.sin(v.co.x * 0.02)
        mm = bpy.data.meshes.new("MIL4_PelagosMist")
        bm_m.to_mesh(mm)
        bm_m.free()
        mm.materials.append(_make_cloud_layer_mat("MIL4_PelagosMistMat", rgb=(0.24, 0.52, 0.68), alpha=0.18))
        collection.objects.link(bpy.data.objects.new("MIL4_PelagosMist", mm))
    elif biome == "cinder":
        bm_l = bmesh.new()
        bmesh.ops.create_grid(bm_l, x_segments=72, y_segments=72, size=1100.0)
        for v in bm_l.verts:
            v.co.z = -58.0 + 1.8 * math.sin(v.co.x * 0.026) * math.cos(v.co.y * 0.028)
        ml = bpy.data.meshes.new("MIL4_CinderMagma")
        bm_l.to_mesh(ml)
        bm_l.free()
        ml.shade_smooth()
        ml.materials.append(_make_obsidian_magma_mat())
        collection.objects.link(bpy.data.objects.new("MIL4_CinderMagma", ml))
        bm_a = bmesh.new()
        bmesh.ops.create_grid(bm_a, x_segments=28, y_segments=28, size=1000.0)
        for v in bm_a.verts:
            v.co.z = -37.0 + 2.4 * math.cos(v.co.y * 0.02)
        ma = bpy.data.meshes.new("MIL4_CinderAsh")
        bm_a.to_mesh(ma)
        bm_a.free()
        ma.materials.append(_make_cloud_layer_mat(
            "MIL4_CinderAshMat", rgb=(0.54, 0.24, 0.12), alpha=0.20, emit_rgb=(0.42, 0.14, 0.04), emit_str=0.28,
        ))
        collection.objects.link(bpy.data.objects.new("MIL4_CinderAsh", ma))


# ==============================================================================================
# 5. Helper: Dress a Sweeping Cantilevered Carrier Flight-Deck Arm with Dense `micro_kit` Parts!
# ==============================================================================================
def _build_carrier_arm_v4(
    asm: mk.MicroAssembler,
    center_x: float,
    y_start: float,
    n_slabs: int,
    *,
    z_deck: float = 0.0,
    with_prow: bool = True,
    with_lasers: bool = True,
    with_piers: bool = True,
    pier_ys: tuple[float, ...] = (),
    dense_hero: bool = False,
) -> None:
    """Assembles a sweeping cantilevered carrier arm (32m wide x n_slabs*32m long) from
    dark wet-slate deck slabs underpinned by dense stamped `micro_kit.py` Warren trusses,
    diagonal blast braces, gusset nodes, pipe manifolds, curbs, floodlights, bollards & lasers!"""
    # 1. Deck slabs + prow
    for i in range(n_slabs):
        cy = y_start + i * 32.0
        asm.stamp("m4_carrier_deck_32m", loc=(center_x, cy, z_deck))
        # Dense recessed mag-lock deck pits & runway alignment strips on top of every 32m slab!
        asm.stamp("mk_maglock_deck_pit", loc=(center_x, cy, z_deck + 0.03), scale=1.55)
        for ty in (cy - 10.0, cy + 10.0):
            asm.stamp("mk_taxiway_guide_strip", loc=(center_x, ty, z_deck + 0.01), rot_deg=(0.0, 0.0, 90.0), scale=1.35)

    prow_y = y_start - 16.0
    if with_prow:
        asm.stamp("m4_carrier_prow_32m", loc=(center_x, prow_y, z_deck))

    # 2. Continuous dense `micro_kit` under-deck Warren trusses + gusset nodes + pipe bundles + deck curbs!
    y_min = prow_y + 2.0
    y_max = y_start + (n_slabs - 1) * 32.0 + 16.0
    truss_scale = 2.0 if not dense_hero else 1.5
    truss_step = 8.0 if not dense_hero else 6.0
    z_truss = z_deck - (2.75 if not dense_hero else 2.40)

    n_truss = max(2, int(round((y_max - y_min) / truss_step)))
    for side in (-1.0, 1.0):
        ex = center_x + side * 15.6
        curb_x = center_x + side * 15.85
        # Continuous line of 3D triangulated `mk_warren_truss_4m` girders along both arm undersides!
        for ti in range(n_truss):
            ty = y_min + (ti + 0.5) * ((y_max - y_min) / n_truss)
            asm.stamp(
                "mk_warren_truss_4m",
                loc=(ex, ty, z_truss),
                rot_deg=(0.0, 0.0, 90.0),
                scale=(truss_scale, 1.45, 1.65),
            )
            if dense_hero:
                # Second lower truss chord tier for jaw-dropping Star Citizen Ref-#2 profile depth!
                asm.stamp(
                    "mk_warren_truss_4m",
                    loc=(ex, ty, z_truss - 2.15),
                    rot_deg=(0.0, 0.0, 90.0),
                    scale=(truss_scale, 1.35, 1.55),
                )
            if ti % 2 == 0:
                asm.stamp("mk_gusset_node_cluster", loc=(ex, ty, z_truss), scale=1.55)
            if ti % 2 == 1:
                asm.stamp(
                    "mk_pipe_bundle_4m",
                    loc=(center_x + side * 13.6, ty, z_truss - (1.25 if not dense_hero else 0.95)),
                    rot_deg=(0.0, 0.0, 90.0),
                    scale=1.65,
                )

        # Continuous armored deck edge curbs + guidance bollards + quad floodlights along top edge!
        curb_step = 8.0 if not dense_hero else 4.0
        n_curbs = max(2, int(round((y_max - y_min) / curb_step)))
        for ci in range(n_curbs):
            cy = y_min + (ci + 0.5) * ((y_max - y_min) / n_curbs)
            asm.stamp(
                "mk_deck_curb_edge_4m",
                loc=(curb_x, cy, z_deck),
                rot_deg=(0.0, 0.0, 90.0 if side > 0 else -90.0),
                scale=(curb_step / 4.0, 1.25, 1.25),
            )
            if ci % 2 == 0:
                asm.stamp("mk_deck_strobe_bollard", loc=(center_x + side * 15.1, cy, z_deck), scale=1.25)
            if ci % (3 if not dense_hero else 2) == 1:
                asm.stamp(
                    "mk_floodlight_bank",
                    loc=(center_x + side * 15.3, cy, z_deck + 0.45),
                    rot_deg=(0.0, 0.0, -90.0 if side > 0 else 90.0),
                    scale=1.55 if not dense_hero else 1.25,
                )

        # Crisp `HANGAR BAY 01` fascia signage mounted along carrier flank!
        asm.stamp(
            "mk_holo_sign_housing",
            loc=(center_x + side * 16.35, y_min + 18.0, z_deck - 1.35),
            rot_deg=(0.0, 0.0, 90.0 if side > 0 else -90.0),
            scale=2.2 if not dense_hero else 1.65,
        )

    # 3. Colossal 64m battered viaduct piers + angled `mk_diag_blast_brace_4m` haunch knees!
    if with_piers:
        for py in pier_ys:
            asm.stamp("m4_viaduct_pier_64m", loc=(center_x, py, z_deck - 0.5))
            # 4 colossal `mk_diag_blast_brace_4m` haunch braces fanning from pier crown into deck underside!
            for ang in (0.0, 90.0, 180.0, 270.0):
                rad = math.radians(ang)
                bx = center_x + math.sin(rad) * 7.8
                by = py - math.cos(rad) * 7.8
                asm.stamp(
                    "mk_diag_blast_brace_4m",
                    loc=(bx, by, z_deck - 10.6),
                    rot_deg=(0.0, 0.0, ang + 180.0),
                    scale=2.65,
                )
            # Vertical armored utility conduit risers climbing pier flanks
            for sx in (-1.0, 1.0):
                asm.stamp("mk_conduit_riser_4m", loc=(center_x + sx * 8.4, py, z_deck - 18.0), rot_deg=(0.0, 0.0, 90.0 * sx), scale=(1.5, 1.5, 3.2))

    # 4. `mk_laser_beacon_arm` + Razor-thin glowing red/cyan approach lasers at prow!
    if with_lasers:
        ly = prow_y - 16.6 if with_prow else y_min
        for side in (-1.0, 1.0):
            lx = center_x + side * 10.2
            asm.stamp("mk_laser_beacon_arm", loc=(lx, ly + 0.6, z_deck - 0.25), rot_deg=(0.0, 0.0, 0.0), scale=1.5)
            asm.stamp("m4_laser_corridor_96m", loc=(lx, ly, z_deck - 0.15), rot_deg=(0.0, 0.0, 0.0))


def _build_grand_carrier_arm_144m(
    asm: mk.MicroAssembler,
    center_x: float,
    root_y: float = 16.0,
    *,
    z_deck: float = 0.0,
    with_lasers: bool = True,
    pier_ys: tuple[float, ...] = (-112.0, -56.0, 0.0),
) -> None:
    """Places ONE monumental unbroken 36m x 144m cantilevered carrier arm with concentrated
    `micro_kit` engineering detail along its underside trusses, pier haunches, prow lip & edges!"""
    # 1. Single sweeping unbroken 36m x 144m stealth-battered armored carrier causeway hull!
    asm.stamp("m4_grand_carrier_arm_144m", loc=(center_x, root_y, z_deck))

    # 2. Concentrated `micro_kit` under-structure trusses, pipe manifolds & prow hardware (20% detail focus!)
    y_min = root_y - 120.0
    y_max = root_y - 4.0
    for side in (-1.0, 1.0):
        ex = center_x + side * 16.4
        curb_x = center_x + side * 17.6
        # Dense continuous `mk_warren_truss_4m` girders strictly tucked under the overhanging deck lip!
        n_truss = 14
        for ti in range(n_truss):
            ty = y_min + (ti + 0.5) * ((y_max - y_min) / n_truss)
            asm.stamp("mk_warren_truss_4m", loc=(ex, ty, z_deck - 3.65), rot_deg=(0.0, 0.0, 90.0), scale=(2.1, 1.5, 1.7))
            if ti % 3 == 0:
                asm.stamp("mk_gusset_node_cluster", loc=(ex, ty, z_deck - 3.65), scale=1.6)
            if ti % 2 == 1:
                asm.stamp("mk_pipe_bundle_4m", loc=(center_x + side * 14.2, ty, z_deck - 4.75), rot_deg=(0.0, 0.0, 90.0), scale=1.7)
        # Edge curbs & concentrated landing-zone guidance bollards / floodlights!
        for ci in range(8):
            cy = y_min + (ci + 0.5) * ((y_max - y_min) / 8.0)
            asm.stamp("mk_deck_curb_edge_4m", loc=(curb_x, cy, z_deck), rot_deg=(0.0, 0.0, 90.0 if side > 0 else -90.0), scale=(3.5, 1.25, 1.25))
            if ci % 2 == 0:
                asm.stamp("mk_deck_strobe_bollard", loc=(center_x + side * 16.5, cy, z_deck), scale=1.35)
        for fy in (root_y - 34.0, root_y - 78.0, root_y - 114.0):
            asm.stamp("mk_floodlight_bank", loc=(center_x + side * 16.8, fy, z_deck + 0.45), rot_deg=(0.0, 0.0, -90.0 if side > 0 else 90.0), scale=1.65)
        # Crisp `HANGAR BAY 01` fascia plate near prow cheek
        asm.stamp("mk_holo_sign_housing", loc=(center_x + side * 18.2, root_y - 108.0, z_deck - 1.35), rot_deg=(0.0, 0.0, 90.0 if side > 0 else -90.0), scale=2.4)

    # Focused deck docking pits (2 recessed mag-lock pits per 144m carrier arm — bold unbroken deck rest areas!)
    for dy in (root_y - 48.0, root_y - 98.0):
        asm.stamp("mk_maglock_deck_pit", loc=(center_x, dy, z_deck + 0.03), scale=1.75)
        asm.stamp("mk_taxiway_guide_strip", loc=(center_x, dy - 16.0, z_deck + 0.01), rot_deg=(0.0, 0.0, 90.0), scale=1.45)

    # 3. Colossal 64m battered piers + `mk_diag_blast_brace_4m` haunch knees!
    for py in pier_ys:
        asm.stamp("m4_viaduct_pier_64m", loc=(center_x, py, z_deck - 0.8))
        for ang in (0.0, 90.0, 180.0, 270.0):
            rad = math.radians(ang)
            asm.stamp(
                "mk_diag_blast_brace_4m",
                loc=(center_x + math.sin(rad) * 8.0, py - math.cos(rad) * 8.0, z_deck - 11.0),
                rot_deg=(0.0, 0.0, ang + 180.0),
                scale=2.7,
            )
        for sx in (-1.0, 1.0):
            asm.stamp("mk_conduit_riser_4m", loc=(center_x + sx * 8.6, py, z_deck - 18.5), rot_deg=(0.0, 0.0, 90.0 * sx), scale=(1.5, 1.5, 3.3))

    # 4. `mk_laser_beacon_arm` + Razor-thin glowing red/cyan approach lasers at prow!
    if with_lasers:
        ly = root_y - 144.2
        for side in (-1.0, 1.0):
            lx = center_x + side * 10.6
            asm.stamp("mk_laser_beacon_arm", loc=(lx, ly + 0.6, z_deck - 0.25), scale=1.6)
            asm.stamp("m4_laser_corridor_96m", loc=(lx, ly, z_deck - 0.15))


# ==============================================================================================
# 6. SCENE 1 & 5: Colossal 550m x 420m Bastion Sherman v4 (`compose_sherman_citadel_v4`)
# ==============================================================================================
def compose_sherman_citadel_v4(
    scene: bpy.types.Scene,
    mk_cache: dict[str, bpy.types.Mesh],
    palettes: dict[str, dict[str, bpy.types.Material]],
    wyverns: WyvernFleetCache,
    biome: str = "vesper",
    include_environment: bool = True,
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    """Composes the colossal 550m x 420m Bastion Sherman v4 (Vesper / Pelagos / Cinder)
    combining HUGE unbroken 100-320m monolithic surfaces (80%) with concentrated razor-sharp
    `micro_kit` engineering detail (20%) along deck lips, under-trusses, trenches & gantries!"""
    col = bpy.data.collections.new(f"BastionShermanV4_{biome}")
    scene.collection.children.link(col)
    mats = palettes[biome]
    asm = mk.MicroAssembler(mk_cache, collection=col, mat_overrides=mats)

    # ------------------------------------------------------------------------------------------
    # A. 3 SWEEPING 144M UNBROKEN CANTILEVERED CARRIER FLIGHT-DECK ARMS + OUTER PAD BASTIONS!
    # ------------------------------------------------------------------------------------------
    # 1. West Grand Cantilevered Carrier Arm (X = -102, sweeping 144m from Y=+30 to prow Y=-114!)
    _build_grand_carrier_arm_144m(
        asm, center_x=-102.0, root_y=28.0, z_deck=0.0,
        with_lasers=True, pier_ys=(-96.0, -40.0, 14.0),
    )
    # 2. Central Capital Flight Runway & Hangar Approach Causeway (64m wide, sweeping to prow Y=-116!)
    _build_grand_carrier_arm_144m(
        asm, center_x=-18.0, root_y=28.0, z_deck=0.0,
        with_lasers=False, pier_ys=(-92.0, -32.0, 24.0),
    )
    _build_grand_carrier_arm_144m(
        asm, center_x=+18.0, root_y=28.0, z_deck=0.0,
        with_lasers=False, pier_ys=(-92.0, -32.0, 24.0),
    )
    # Central Trench razor-thin glowing red/cyan laser approach corridor streaking 190m cleanly!
    for sx in (-20.0, +20.0):
        asm.stamp("mk_laser_beacon_arm", loc=(sx, -115.5, -0.25), scale=1.65)
        asm.stamp("m4_laser_corridor_96m", loc=(sx, -116.5, -0.15))
        asm.stamp("m4_laser_corridor_96m", loc=(sx, -20.5, -0.15))

    # 3. East Grand Cantilevered Carrier Arm (X = +102, sweeping 144m from Y=+28 to prow Y=-116!)
    _build_grand_carrier_arm_144m(
        asm, center_x=+102.0, root_y=28.0, z_deck=0.0,
        with_lasers=True, pier_ys=(-96.0, -40.0, 14.0),
    )

    # 4. Broad Unbroken Apron Causeways & Outer Flank Heavy Landing Bastions (Full span ~370m+!)
    for sx in (-1.0, 1.0):
        for cx in (56.0, 102.0, 144.0, 174.0):
            asm.stamp("m4_carrier_deck_32m", loc=(sx * cx, 24.0, 0.0))
            asm.stamp("m4_carrier_deck_32m", loc=(sx * cx, 54.0, 0.0))
        asm.stamp("m4_carrier_deck_32m", loc=(sx * 168.0, -8.0, 0.0))
        asm.stamp("m4_carrier_prow_32m", loc=(sx * 168.0, -24.0, 0.0))
        asm.stamp("m4_viaduct_pier_64m", loc=(sx * 168.0, -8.0, -0.6))
        asm.stamp("m4_viaduct_pier_64m", loc=(sx * 168.0, 48.0, -0.6))
        asm.stamp("m4_viaduct_pier_64m", loc=(sx * 60.0, 22.0, -0.6))
        asm.stamp("mk_maglock_deck_pit", loc=(sx * 168.0, -8.0, 0.03), scale=2.2)
        for tx in (sx * 54.0, sx * 66.0, sx * 138.0):
            asm.stamp("mk_warren_truss_4m", loc=(tx, 8.0, -3.45), scale=(4.2, 1.5, 1.7))
        for rx in (32.0, 64.0, 96.0, 128.0, 160.0):
            asm.stamp("m4_carrier_deck_32m", loc=(sx * rx, 82.0, 0.0))
    asm.stamp("m4_carrier_deck_32m", loc=(0.0, 82.0, 0.0))

    # ------------------------------------------------------------------------------------------
    # B. COLOSSAL UNBROKEN 320M BATTERED CITADEL BASTION MONOLITH + 46M ILLUMINATED HANGAR TRENCH!
    # ------------------------------------------------------------------------------------------
    # ONE sweeping 320m-wide continuous stealth-angled fortress monolith (Y = 38..144m, Z = 0..32.6m)!
    asm.stamp("m4_grand_bastion_monolith_320m", loc=(0.0, 72.0, 0.0))
    # ONE massive unbroken 220m-wide Upper Citadel Plinth rising continuously behind (Z = 32..56.5m)!
    asm.stamp("m4_grand_upper_citadel_220m", loc=(0.0, 134.0, 32.0))

    # Sweeping 64m continuous diagonal chamfered Hangar-Trench cowls lining the 46m carved mouth!
    asm.stamp("m4_hangar_trench_cowl_64m", loc=(-23.0, 46.0, 0.0), rot_deg=(0.0, 0.0, 180.0))
    asm.stamp("m4_hangar_trench_cowl_64m", loc=(+23.0, 46.0, 0.0), rot_deg=(0.0, 0.0, 0.0))
    # Concentrated `micro_kit` overhead Warren-truss gantry cranes & `HANGAR BAY 01` across the trench!
    for ty in (18.0, 34.0, 50.0, 66.0):
        for tx in (-16.0, -8.0, 0.0, 8.0, 16.0):
            asm.stamp("mk_warren_truss_4m", loc=(tx, ty, 18.2), scale=(2.0, 1.8, 2.0))
        asm.stamp("mk_gusset_node_cluster", loc=(-22.0, ty, 18.2), scale=2.0)
        asm.stamp("mk_gusset_node_cluster", loc=(+22.0, ty, 18.2), scale=2.0)
        if ty in (26.0, 50.0):
            asm.stamp("mk_gantry_trolley_hoist", loc=(0.0, ty, 16.8), scale=2.15)
    asm.stamp("mk_gantry_trolley_hoist", loc=(-8.5, 28.0, 16.8), scale=2.0)
    asm.stamp("mk_holo_sign_housing", loc=(0.0, 15.2, 18.2), scale=4.0)
    for sx in (-1.0, 1.0):
        for ty in (20.0, 36.0, 52.0, 68.0):
            asm.stamp("mk_hvac_louver_bay_4m", loc=(sx * 22.8, ty, 4.4), rot_deg=(0.0, 0.0, -90.0 * sx), scale=2.0)
            asm.stamp("mk_pipe_bundle_4m", loc=(sx * 22.6, ty, 11.2), rot_deg=(0.0, 0.0, 90.0), scale=2.2)
            asm.stamp("mk_floodlight_bank", loc=(sx * 22.4, ty, 15.4), rot_deg=(0.0, 0.0, -90.0 * sx), scale=1.9)

    # 4 Grand Angled Squadron Hangar Bays carved cleanly into the outer apron flanks!
    for sx in (-1.0, 1.0):
        asm.stamp("m4_squadron_hangar_34m", loc=(sx * 68.0, 38.0, 0.0), rot_deg=(0.0, 0.0, -sx * 12.0))
        asm.stamp("m4_squadron_hangar_34m", loc=(sx * 124.0, 54.0, 0.0), rot_deg=(0.0, 0.0, -sx * 22.0))
        asm.stamp("mk_holo_sign_housing", loc=(sx * 68.0, 19.0, 14.0), rot_deg=(0.0, 0.0, -sx * 12.0), scale=2.4)

    # ------------------------------------------------------------------------------------------
    # C. TWIN SWEEPING 56M FLARED STEALTH-FACETED FLEET COMMAND MONOLITHS + SKYVAULT BRIDGE!
    # ------------------------------------------------------------------------------------------
    # Perched majestically atop the 32m Bastion & 56m Upper Citadel Crest -> peak Z = 122m!
    asm.stamp("m4_command_monolith_56m", loc=(-38.0, 108.0, 32.0))
    asm.stamp("m4_command_monolith_56m", loc=(+38.0, 108.0, 32.0))
    # Double-deck armored glass Skyvault Bridge spanning between the twin monoliths at Z = 68m!
    asm.stamp("m4_skyvault_bridge_48m", loc=(0.0, 108.0, 68.0), scale=(1.22, 1.05, 1.05))
    for tx in (-18.0, -9.0, 0.0, 9.0, 18.0):
        asm.stamp("mk_warren_truss_4m", loc=(tx, 104.5, 66.8), scale=(2.2, 1.6, 1.8))
    # Flagship Central Command Monolith rising behind at Z = +56m (total height 124m!)
    asm.stamp("m4_command_monolith_56m", loc=(0.0, 152.0, 56.0), scale=1.22)

    # Crown ALL 3 Command Monoliths with concentrated `micro_kit` phased-array radars, dishes & masts!
    for mx, my, mz in ((-38.0, 108.0, 88.0), (+38.0, 108.0, 88.0), (0.0, 152.0, 124.3)):
        asm.stamp("mk_phased_radar_panel", loc=(mx - 4.4, my - 3.0, mz), rot_deg=(0.0, 0.0, 18.0), scale=2.4)
        asm.stamp("mk_comms_dish_assembly", loc=(mx + 4.6, my - 2.6, mz), rot_deg=(0.0, 0.0, -24.0), scale=2.3)
        asm.stamp("mk_sensor_mast_tall", loc=(mx, my + 2.6, mz), scale=2.8)
        asm.stamp("mk_sensor_mast_tall", loc=(mx - 5.8, my + 3.4, mz), scale=2.0)

    # ------------------------------------------------------------------------------------------
    # D. HEAVY ORBITAL RAILGUN BARBETTES (6), CRYO FUEL FARMS & SLENDER PIERCING SKYBEAMS (4)!
    # ------------------------------------------------------------------------------------------
    for rx, ry, rz, ryaw in (
        (-162.0,  38.0,  0.0,  22.0),
        (+162.0,  38.0,  0.0, -22.0),
        (-118.0, 104.0, 32.0,  14.0),
        (+118.0, 104.0, 32.0, -14.0),
        ( -76.0, 146.0, 56.0,   8.0),
        ( +76.0, 146.0, 56.0,  -8.0),
    ):
        asm.stamp("m4_orbital_railgun_barbette", loc=(rx, ry, rz), rot_deg=(0.0, 0.0, ryaw))
        asm.stamp("mk_radiator_fin_bank", loc=(rx - 10.6, ry - 4.0, rz), scale=2.0)
        asm.stamp("mk_hydraulic_actuator", loc=(rx + 9.6, ry - 5.0, rz + 1.5), rot_deg=(0.0, -22.0, 90.0), scale=2.0)

    for fx, fy, fz in (
        (-144.0, 12.0, 0.0), (-144.0, 22.0, 0.0),
        (+144.0, 12.0, 0.0), (+144.0, 22.0, 0.0),
        (-86.0, 106.0, 32.0), (+86.0, 106.0, 32.0),
    ):
        asm.stamp("mk_cryo_sphere_cluster", loc=(fx, fy, fz), scale=2.9)
        asm.stamp("mk_pipe_bundle_4m", loc=(fx, fy - 6.2, fz + 2.3), scale=2.2)

    # 4 Slender Piercing Skybeams cleanly anchored on solid outer pad decks & solid 32m bastion crest!
    for sx, sy, sz in (
        (-170.0, -18.0,  0.0),
        (+170.0, -18.0,  0.0),
        (-118.0, 122.0, 32.0),
        (+118.0, 122.0, 32.0),
    ):
        asm.stamp("m4_skybeam_monolith", loc=(sx, sy, sz))

    # ------------------------------------------------------------------------------------------
    # E. 4 REAL SCULPTED 171K-TRI WYVERN V4.5 GUNSHIPS PARKED AT TRUE 22.4M SCALE!
    #    (ship.glb nose points along local -Y -> yaw=0 points straight forward toward carrier prow!)
    # ------------------------------------------------------------------------------------------
    w_tris = 0
    w_tris += wyverns.place(col, (-102.0, -76.0, 0.02), yaw_deg=0.0, scale=1.0, tag="Wyvern_WestArm")
    w_tris += wyverns.place(col, (+102.0, -72.0, 0.02), yaw_deg=-8.0, scale=1.0, tag="Wyvern_EastArm")
    w_tris += wyverns.place(col, (  -6.0, -44.0, 0.02), yaw_deg=+6.0, scale=1.0, tag="Wyvern_CentralRunway")
    w_tris += wyverns.place(col, (   0.0,  36.0, 0.02), yaw_deg=0.0, scale=1.0, tag="Wyvern_TrenchDocked")

    if include_environment:
        build_mil4_environment(col, biome=biome)

    st = asm.stats()
    st["biome"] = biome
    st["wyvern_ships"] = 4
    st["wyvern_tris_total"] = w_tris
    return col, st


# ==============================================================================================
# 7. SCENE 2: Ultimate Ref-#2 Profile Scale Shot (`compose_cantilever_scale_v4`)
# ==============================================================================================
def compose_cantilever_scale_v4(
    scene: bpy.types.Scene,
    mk_cache: dict[str, bpy.types.Mesh],
    palettes: dict[str, dict[str, bpy.types.Material]],
    wyverns: WyvernFleetCache,
    biome: str = "vesper",
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    """Framed beneath a 100% `micro_kit`-built colossal overhead Warren-truss hangar roof &
    bridge crane hoist looking across a real sculpted Wyvern V4.5 on the dark wet-slate
    cantilevered flight deck, showcasing dense 2-tier exposed diagonal under-deck blast
    trusses, bolted pipe manifolds & caged floodlights on the adjacent arm against misty
    craggy alpine peaks!"""
    col = bpy.data.collections.new("CantileverScaleV4")
    scene.collection.children.link(col)
    mats = palettes[biome]
    asm = mk.MicroAssembler(mk_cache, collection=col, mat_overrides=mats)

    # 1. Foreground Hero Cantilevered Wet-Slate Flight Deck (X = -16..+16, Y = -32..+64, Z = 0.0)
    _build_carrier_arm_v4(
        asm, center_x=0.0, y_start=-16.0, n_slabs=3, z_deck=0.0,
        with_prow=True, with_lasers=True, with_piers=True, pier_ys=(-16.0, 32.0),
        dense_hero=True,
    )
    # Extra foreground catwalk & safety rail framing the bottom-left human scale!
    for fy in (-18.0, -14.0, -10.0, -6.0):
        asm.stamp("mk_catwalk_grate_4m", loc=(-14.2, fy, 0.08), rot_deg=(0.0, 0.0, 90.0))
        asm.stamp("mk_safety_rail_4m", loc=(-15.0, fy, 0.08), rot_deg=(0.0, 0.0, 90.0))
    asm.stamp("mk_int_grate_trench_4m", loc=(0.0, -10.0, 0.04), rot_deg=(0.0, 0.0, 90.0), scale=1.4)
    asm.stamp("mk_int_grate_trench_4m", loc=(0.0, -4.0, 0.04), rot_deg=(0.0, 0.0, 90.0), scale=1.4)

    # 2. COLOSSAL 100% `micro_kit` OVERHEAD WARREN-TRUSS HANGAR ROOF & CRANE HOIST (Z = 10.5..13.5m!)
    # Massive I-beam & arch haunch portals supporting the overhanging hangar roof canopy on left (-X) & rear (+Y)
    for py in (-14.0, -2.0, 10.0, 22.0):
        asm.stamp("mk_ibeam_column_4m", loc=(-14.8, py, 0.0), scale=(1.8, 1.8, 2.8))
        asm.stamp("mk_column_collar_band", loc=(-14.8, py, 5.2), scale=1.9)
        asm.stamp("mk_arch_rib_knee_4m", loc=(-14.4, py, 6.2), rot_deg=(0.0, 0.0, 0.0), scale=1.6)
        asm.stamp("mk_gusset_node_cluster", loc=(-14.8, py, 11.4), scale=1.8)
        # Spanning cantilevered overhead Warren trusses reaching across the flight deck to X = +16m!
        for tx in (-10.0, -4.0, 2.0, 8.0, 14.0):
            asm.stamp("mk_warren_truss_4m", loc=(tx, py, 11.6), scale=(1.5, 1.35, 1.55))
            if tx in (-4.0, 8.0):
                asm.stamp("mk_gusset_node_cluster", loc=(tx, py, 11.6), scale=1.45)
        asm.stamp("mk_light_cove_4m", loc=(2.0, py, 10.65), scale=(2.2, 1.4, 1.3))
        asm.stamp("mk_pendant_cage_lamp", loc=(10.0, py, 10.75), scale=1.35)
    # Longitudinal longitudinal roof truss chords & bolted overhead coolant pipe manifolds!
    for tx in (-10.0, 2.0, 14.0):
        for ty in (-8.0, 4.0, 16.0):
            asm.stamp("mk_warren_truss_4m", loc=(tx, ty, 11.6), rot_deg=(0.0, 0.0, 90.0), scale=(2.0, 1.25, 1.45))
    for ty in (-8.0, 4.0):
        asm.stamp("mk_pipe_bundle_4m", loc=(-8.0, ty, 10.4), rot_deg=(0.0, 0.0, 90.0), scale=1.7)
        asm.stamp("mk_pipe_bundle_4m", loc=(+8.0, ty, 10.4), rot_deg=(0.0, 0.0, 90.0), scale=1.7)
    # Suspended traveling overhead bridge-crane hoist hanging cleanly above the Wyvern's spine!
    asm.stamp("mk_gantry_trolley_hoist", loc=(5.5, -2.0, 10.6), rot_deg=(0.0, 0.0, 12.0), scale=1.75)
    # Solid dark armored overhanging hangar roof cap directly atop the overhead Warren trusses (Z=12.9m)!
    _add_shell_box(col, "ScaleCanopyRoofCap", (0.0, 4.0, 13.05), (34.0, 40.0, 1.35), mats["mk_gunmetal"])
    # Hero overhead `HANGAR BAY 01` fascia sign + floodlights!
    asm.stamp("mk_holo_sign_housing", loc=(-2.0, -14.8, 10.4), scale=1.85)
    asm.stamp("mk_floodlight_bank", loc=(12.5, -14.2, 10.1), rot_deg=(0.0, 180.0, 18.0), scale=1.45)

    # Rear hangar trench cowl wall framing the far end of the foreground deck (Y = 34m)
    asm.stamp("m4_squadron_hangar_34m", loc=(-2.0, 46.0, 0.0))

    # 3. ADJACENT ELEVATED CANTILEVERED CARRIER ARM (X = +54m, Z = +7.4m!)
    #    Showcases 2-TIER EXPOSED DIAGONAL UNDER-DECK BLAST TRUSSES, BOLTED GUSSETS, PIPE
    #    MANIFOLDS, CAGED FLOODLIGHTS & 64M PIERS IN GLORIOUS SIDE-LIT PROFILE!
    _build_carrier_arm_v4(
        asm, center_x=54.0, y_start=-22.0, n_slabs=3, z_deck=7.4,
        with_prow=True, with_lasers=True, with_piers=True, pier_ys=(-14.0, 34.0),
        dense_hero=True,
    )
    # Extra exposed diagonal blast braces & hydraulic actuators along the chasm-facing edge (X = 38.4m)!
    for by in (-22.0, -10.0, 2.0, 14.0, 26.0):
        asm.stamp("mk_diag_blast_brace_4m", loc=(39.2, by, 0.2), rot_deg=(0.0, 0.0, -90.0), scale=2.15)
        asm.stamp("mk_hydraulic_actuator", loc=(39.8, by + 4.5, 4.2), rot_deg=(0.0, -24.0, 0.0), scale=1.7)
        asm.stamp("mk_pipe_bundle_4m", loc=(38.6, by, 3.0), rot_deg=(0.0, 0.0, 90.0), scale=1.75)

    # Towering sweeping background Citadel silhouettes across the gorge!
    asm.stamp("m4_squadron_hangar_34m", loc=(56.0, 62.0, 7.4), rot_deg=(0.0, 0.0, -12.0))
    asm.stamp("m4_command_monolith_56m", loc=(90.0, 56.0, 7.4), rot_deg=(0.0, 0.0, -22.0))
    asm.stamp("mk_phased_radar_panel", loc=(86.0, 52.0, 63.4), scale=2.2)
    asm.stamp("mk_comms_dish_assembly", loc=(94.0, 54.0, 63.4), scale=2.0)
    asm.stamp("m4_orbital_railgun_barbette", loc=(44.0, 76.0, 25.4), rot_deg=(0.0, 0.0, 18.0))
    asm.stamp("m4_skybeam_monolith", loc=(114.0, 18.0, 7.4))

    # 4. REAL SCULPTED 171K-TRI WYVERN V4.5 GUNSHIPS!
    # Hero Wyvern in crisp 3/4 nose-to-canopy profile on the foreground dark wet-slate deck!
    w_tris = wyverns.place(col, (3.2, 2.5, 0.02), yaw_deg=-132.0, scale=1.0, tag="Wyvern_HeroProfile")
    # Second Wyvern perched high on the adjacent cantilevered carrier arm for mind-blowing scale!
    w_tris += wyverns.place(col, (50.0, 0.0, 7.42), yaw_deg=-68.0, scale=1.0, tag="Wyvern_AdjacentArm")

    build_mil4_environment(col, biome=biome)
    st = asm.stats()
    st["wyvern_tris"] = w_tris
    return col, st


# ==============================================================================================
# 8. SCENE 3: Soaring 16m-Tall 100% `micro_kit` Capital Hangar Interior
# ==============================================================================================
def _add_shell_box(
    col: bpy.types.Collection,
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat: bpy.types.Material,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.scale = Vector(size)
    col.objects.link(obj)
    return obj


def compose_navigable_hangar_interior_v4(
    scene: bpy.types.Scene,
    mk_cache: dict[str, bpy.types.Mesh],
    palettes: dict[str, dict[str, bpy.types.Material]],
    wyverns: WyvernFleetCache,
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    """Soaring 22m-wide x 16m-tall x 54m-deep watertight Capital Hangar Bay assembled 100%
    from `micro_kit.py` structural arches, Warren trusses, gantry trolley hoist, bolted walls,
    HVAC louvers, pipe chases, catwalks & stairs, `HANGAR BAY 01` signage, tactical console,
    and our real sculpted Wyvern V4.5 docked cleanly inside facing the bright misty hangar mouth!"""
    col = bpy.data.collections.new("NavigableHangarInteriorV4")
    scene.collection.children.link(col)
    imats = palettes["vesper_interior"]
    emats = palettes["vesper"]
    asm = mk.MicroAssembler(mk_cache, collection=col, mat_overrides=imats)
    easm = mk.MicroAssembler(mk_cache, collection=col, mat_overrides=emats)

    # 1. Sealed Watertight Structural Hangar Envelope (X=-11.6..+11.6, Y=-14..+40, Z=0..16.2m)
    _add_shell_box(col, "HangarFloorSlab", (0.0, 13.0, -0.45), (24.0, 56.0, 0.90), imats["mk_ceramic_tile"])
    _add_shell_box(col, "HangarRoofSlab",  (0.0, 13.0, 16.45), (25.0, 56.0, 0.90), imats["mk_steel_dark"])
    _add_shell_box(col, "HangarLeftBack",  (-11.85, 13.0, 8.0), (0.80, 56.0, 16.4), imats["mk_steel_dark"])
    _add_shell_box(col, "HangarRightBack", (+11.85, 13.0, 8.0), (0.80, 56.0, 16.4), imats["mk_steel_dark"])
    _add_shell_box(col, "HangarRearBack",  (0.0, -14.2, 8.0), (24.0, 0.80, 16.4), imats["mk_steel_dark"])
    # Upper hangar mouth lintel bulkhead above the 11.4m-tall open flight mouth at Y = +40m!
    _add_shell_box(col, "HangarMouthLintel", (0.0, 40.0, 13.8), (24.0, 1.4, 5.0), imats["mk_gunmetal"])
    for sx in (-1.0, 1.0):
        _add_shell_box(col, f"HangarMouthJamb_{int(sx)}", (sx * 9.8, 40.0, 5.7), (4.2, 1.4, 11.4), imats["mk_gunmetal"])

    # 2. Dark Wet-Slate Hangar Deck Detail: 3D Grate Trenches, Mag-Lock Pit & Runway Alignment Bars!
    for gy in (-8.0, -4.0, 0.0, 4.0, 8.0, 12.0, 16.0, 20.0, 24.0, 28.0, 32.0, 36.0):
        asm.stamp("mk_int_grate_trench_4m", loc=(-4.4, gy, 0.02), rot_deg=(0.0, 0.0, 90.0))
        asm.stamp("mk_int_grate_trench_4m", loc=(+4.4, gy, 0.02), rot_deg=(0.0, 0.0, 90.0))
        if int(gy) % 8 == 0:
            asm.stamp("mk_taxiway_guide_strip", loc=(0.0, gy, 0.01), rot_deg=(0.0, 0.0, 90.0), scale=1.25)
    asm.stamp("mk_maglock_deck_pit", loc=(0.0, 18.0, 0.03), scale=1.65)
    asm.stamp("mk_maglock_deck_pit", loc=(0.0, 4.0, 0.03), scale=1.35)
    for by in (0.0, 10.0, 20.0, 30.0, 38.0):
        asm.stamp("mk_deck_strobe_bollard", loc=(-6.2, by, 0.0))
        asm.stamp("mk_deck_strobe_bollard", loc=(+6.2, by, 0.0))

    # 3. Vaulted `mk_arch_rib_knee_4m` + Spanning `mk_warren_truss_4m` + `mk_gantry_trolley_hoist`!
    for ry in (-8.0, 0.0, 8.0, 16.0, 24.0, 32.0, 39.0):
        # Colossal bolted I-beam piers + vaulted arch knee haunches rising cleanly to the 16m ceiling!
        for sx in (-1.0, 1.0):
            asm.stamp("mk_ibeam_column_4m", loc=(sx * 10.9, ry, 0.0), scale=(1.45, 1.45, 2.55))
            asm.stamp("mk_column_collar_band", loc=(sx * 10.9, ry, 4.2), scale=1.55)
            asm.stamp(
                "mk_arch_rib_knee_4m",
                loc=(sx * 11.0, ry, 9.6),
                rot_deg=(0.0, 0.0, 0.0 if sx < 0 else 180.0),
                scale=1.60,
            )
            asm.stamp("mk_gusset_node_cluster", loc=(sx * 7.6, ry, 14.8), scale=1.45)
        # Spanning overhead 3D Warren box-trusses connecting left & right vaulted knees!
        for tx in (-6.0, -2.0, 2.0, 6.0):
            asm.stamp("mk_warren_truss_4m", loc=(tx, ry, 14.8), scale=(1.0, 1.25, 1.45))
        # High-bay illuminated ceiling coves & caged pendant lamps!
        asm.stamp("mk_light_cove_4m", loc=(-3.8, ry, 14.0), scale=(1.6, 1.2, 1.1))
        asm.stamp("mk_light_cove_4m", loc=(+3.8, ry, 14.0), scale=(1.6, 1.2, 1.1))
        if ry in (0.0, 16.0, 32.0):
            asm.stamp("mk_pendant_cage_lamp", loc=(-6.4, ry, 14.1), scale=1.25)
            asm.stamp("mk_pendant_cage_lamp", loc=(+6.4, ry, 14.1), scale=1.25)

    # Longitudinal bridge-crane runway trusses & traveling `mk_gantry_trolley_hoist` right above the Wyvern!
    for cx in (-7.2, +7.2):
        for cy in (-4.0, 4.0, 12.0, 20.0, 28.0, 36.0):
            asm.stamp("mk_warren_truss_4m", loc=(cx, cy, 13.3), rot_deg=(0.0, 0.0, 90.0), scale=(2.0, 1.1, 1.15))
            asm.stamp("mk_pipe_bundle_4m", loc=(cx + (1.4 if cx > 0 else -1.4), cy, 12.2), rot_deg=(0.0, 0.0, 90.0), scale=1.5)
    # Cross-traveling gantry crane bridge at Y = 11.0m carrying our detailed `mk_gantry_trolley_hoist`!
    for tx in (-5.0, -1.0, 3.0, 6.2):
        asm.stamp("mk_warren_truss_4m", loc=(tx, 11.0, 12.4), scale=(1.0, 1.15, 1.2))
    asm.stamp("mk_gantry_trolley_hoist", loc=(1.4, 11.0, 11.75), scale=1.55)

    # 4. 100% `micro_kit` Multi-Tier Side Walls (Armor Panels, HVAC Louvers, Pipe Chases, Cabinets!)
    #    Note: micro_kit wall fronts face -Y -> rot +90 faces +X (into room from Left wall), rot -90 faces -X (from Right wall)!
    for sy in (-10.0, -6.0, -2.0, 2.0, 6.0, 10.0, 14.0, 18.0, 22.0, 26.0, 30.0, 34.0):
        idx = int((sy + 10.0) / 4.0)
        for sx in (-1.0, 1.0):
            wx = sx * 11.2
            wrot = 90.0 if sx < 0 else -90.0
            # Ground tier (Z=0..3.6m): alternating armor bays, recessed pipe chases, tool cabinets & hatches!
            if idx % 3 == 0:
                asm.stamp("mk_armor_panel_4m", loc=(wx, sy, 0.0), rot_deg=(0.0, 0.0, wrot))
                asm.stamp("mk_int_wall_cabinet", loc=(wx - sx * 0.34, sy, 0.0), rot_deg=(0.0, 0.0, wrot))
            elif idx % 3 == 1:
                asm.stamp("mk_ribbed_bulkhead_4m", loc=(wx, sy, 0.0), rot_deg=(0.0, 0.0, wrot))
                asm.stamp("mk_int_pipe_chase_bay", loc=(wx - sx * 0.32, sy, 0.0), rot_deg=(0.0, 0.0, wrot))
            else:
                asm.stamp("mk_armor_panel_4m", loc=(wx, sy, 0.0), rot_deg=(0.0, 0.0, wrot))
                asm.stamp("mk_switchgear_box", loc=(wx - sx * 0.36, sy - 0.9, 0.0), rot_deg=(0.0, 0.0, wrot))
                asm.stamp("mk_int_access_hatch", loc=(wx - sx * 0.24, sy + 1.0, 0.25), rot_deg=(0.0, 0.0, wrot))
            # Mid gallery tier (Z=3.8..7.4m): layered armor panels + recessed multi-vane HVAC louvers!
            asm.stamp("mk_armor_panel_4m", loc=(wx, sy, 3.8), rot_deg=(0.0, 0.0, wrot))
            if idx % 2 == 0:
                asm.stamp("mk_hvac_louver_bay_4m", loc=(wx - sx * 0.20, sy, 4.4), rot_deg=(0.0, 0.0, wrot))
            # Upper vault tier (Z=7.6..11.2m): industrial ribbed bulkheads + overhead HVAC louvers + conduits!
            asm.stamp("mk_ribbed_bulkhead_4m", loc=(wx, sy, 7.6), rot_deg=(0.0, 0.0, wrot))
            if idx % 2 == 1:
                asm.stamp("mk_hvac_louver_bay_4m", loc=(wx - sx * 0.20, sy, 8.2), rot_deg=(0.0, 0.0, wrot))
            # Epic-guide seam rib pillars covering every 4m vertical joint!
            asm.stamp("mk_int_seam_rib_pillar", loc=(wx - sx * 0.20, sy - 2.0, 0.0), rot_deg=(0.0, 0.0, wrot))
            asm.stamp("mk_int_seam_rib_pillar", loc=(wx - sx * 0.20, sy - 2.0, 3.8), rot_deg=(0.0, 0.0, wrot))

    # 5. Elevated `mk_catwalk_grate_4m` & `mk_stair_flight_4m` Observation Galleries (Z = 3.8m)
    for gy in (-6.0, -2.0, 2.0, 6.0, 10.0, 14.0, 18.0, 22.0, 26.0, 30.0):
        # Right-hand continuous elevated flight-crew catwalk gallery (+X = 9.4m)
        asm.stamp("mk_catwalk_grate_4m", loc=(9.4, gy, 3.80), rot_deg=(0.0, 0.0, 90.0))
        if gy not in (2.0, 6.0):
            asm.stamp("mk_safety_rail_4m", loc=(8.72, gy, 3.80), rot_deg=(0.0, 0.0, 90.0))
        # Left-hand mid-hangar technical gallery (-X = -9.4m)
        if gy >= 8.0:
            asm.stamp("mk_catwalk_grate_4m", loc=(-9.4, gy, 3.80), rot_deg=(0.0, 0.0, -90.0))
            asm.stamp("mk_safety_rail_4m", loc=(-8.72, gy, 3.80), rot_deg=(0.0, 0.0, -90.0))
    # Navigable aerospace open-riser staircase climbing from deck to right catwalk gallery!
    asm.stamp("mk_stair_flight_4m", loc=(7.9, 1.2, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=(1.0, 1.05, 1.06))
    asm.stamp("mk_int_tactical_console", loc=(9.3, 12.0, 3.82), rot_deg=(0.0, 0.0, 90.0), scale=0.88)
    asm.stamp("mk_int_ergo_chair", loc=(8.6, 12.0, 3.82), rot_deg=(0.0, 0.0, -78.0), scale=0.92)

    # 6. Foreground Deck Flight-Ops Tactical Console + Sculpted Ergo Chair + `HANGAR BAY 01` Signage!
    asm.stamp("mk_int_tactical_console", loc=(-7.2, 2.2, 0.0), rot_deg=(0.0, 0.0, -48.0), scale=1.0)
    asm.stamp("mk_int_ergo_chair", loc=(-6.45, 1.35, 0.0), rot_deg=(0.0, 0.0, 138.0), scale=1.0)
    # Hero `HANGAR BAY 01` signage crowning the wide illuminated hangar mouth AND above the left control bay!
    asm.stamp("mk_holo_sign_housing", loc=(0.0, 38.9, 12.6), scale=2.55)
    asm.stamp("mk_holo_sign_housing", loc=(-10.2, 5.5, 6.2), rot_deg=(0.0, 0.0, 90.0), scale=1.45)
    asm.stamp("mk_floodlight_bank", loc=(-7.4, 39.0, 11.6), rot_deg=(0.0, 180.0, 0.0), scale=1.35)
    asm.stamp("mk_floodlight_bank", loc=(+7.4, 39.0, 11.6), rot_deg=(0.0, 180.0, 0.0), scale=1.35)

    # 7. BRIGHT ILLUMINATED MISTY EXTERIOR APPROACH CORRIDOR BEYOND THE HANGAR MOUTH (Y = +40..+160m)!
    # Carrier flight deck extending cleanly out of the hangar into the misty alpine canyon!
    easm.stamp("m4_carrier_deck_32m", loc=(0.0, 56.0, 0.0))
    easm.stamp("m4_carrier_deck_32m", loc=(0.0, 88.0, 0.0))
    easm.stamp("m4_carrier_prow_32m", loc=(0.0, 104.0, 0.0), rot_deg=(0.0, 0.0, 180.0))
    for sx in (-8.5, +8.5):
        easm.stamp("m4_laser_corridor_96m", loc=(sx, 44.0, 0.0), rot_deg=(0.0, 0.0, 180.0))
        easm.stamp("mk_deck_strobe_bollard", loc=(sx, 50.0, 0.0), scale=1.35)
        easm.stamp("mk_deck_strobe_bollard", loc=(sx, 68.0, 0.0), scale=1.35)
        easm.stamp("mk_floodlight_bank", loc=(sx * 1.5, 60.0, 0.35), rot_deg=(0.0, 0.0, -90.0 * (1 if sx > 0 else -1)), scale=1.6)
    # Sweeping distant 56m Command Monolith & snowy alpine peaks framed right through the hangar mouth!
    easm.stamp("m4_command_monolith_56m", loc=(-28.0, 128.0, -10.0), rot_deg=(0.0, 0.0, 155.0))
    easm.stamp("m4_skybeam_monolith", loc=(30.0, 124.0, -6.0))

    # 8. HERO DOCKED SHIP: Real Sculpted 171k-tri Wyvern V4.5 Docked Cleanly Facing the Illuminated Hangar Mouth!
    # In ship_v4, nose points along local -Y -> yaw=180 points straight out +Y through the hangar mouth!
    # yaw=158 deg angles the Wyvern cleanly facing the open hangar mouth in heroic 3/4 profile!
    w_tris = wyverns.place(col, (0.4, 18.8, 0.02), yaw_deg=158.0, scale=0.88, tag="Wyvern_HangarV4")

    build_mil4_environment(col, biome="vesper")
    st = asm.stats()
    st["wyvern_tris"] = w_tris
    return col, st


# ==============================================================================================
# 9. SCENE 4: Two-Tier Fleet Command War Room Overlook (`compose_warroom_interior_v4`)
# ==============================================================================================
def compose_warroom_interior_v4(
    scene: bpy.types.Scene,
    mk_cache: dict[str, bpy.types.Mesh],
    palettes: dict[str, dict[str, bpy.types.Material]],
    wyverns: WyvernFleetCache,
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    """Soaring Two-Tier Fleet Command War Room (20m wide x 16m deep x 7.6m tall) looking past
    crisp `DEFCON 2`, `ENG-02`, `PRT-03` tactical consoles, sculpted ergonomic chairs, and our
    `mk_int_holo_pedestal` + translucent 3D holographic canyon/orbital projection straight
    through sweeping 20m canted panoramic armored glass onto the misty 550m flight decks &
    glowing red/cyan laser approach corridors outside!"""
    col = bpy.data.collections.new("WarRoomInteriorV4")
    scene.collection.children.link(col)
    imats = palettes["vesper_interior"]
    emats = palettes["vesper"]
    asm = mk.MicroAssembler(mk_cache, collection=col, mat_overrides=imats)
    easm = mk.MicroAssembler(mk_cache, collection=col, mat_overrides=emats)

    # 1. Sealed Watertight War Room Structural Shell (X=-10..+10, Y=-8..+8, Z=0..7.6m)
    _add_shell_box(col, "WR_Floor",    (0.0, 0.0, -0.45), (21.0, 17.0, 0.90), imats["mk_ceramic_tile"])
    _add_shell_box(col, "WR_Ceiling",  (0.0, 0.0, 7.95),  (21.0, 17.0, 0.90), imats["mk_steel_dark"])
    _add_shell_box(col, "WR_LeftWall", (-10.4, 0.0, 3.8), (0.80, 17.0, 8.2),  imats["mk_steel_dark"])
    _add_shell_box(col, "WR_RightWall",(+10.4, 0.0, 3.8), (0.80, 17.0, 8.2),  imats["mk_steel_dark"])
    _add_shell_box(col, "WR_RearWall", (0.0, -8.4, 3.8),  (21.0, 0.80, 8.2),  imats["mk_steel_dark"])

    # 2. SWEEPING 20M CANTED (12 deg) PANORAMIC ARMORED GLASS VIEWPORT WALL AT Y = +8.0m!
    # Low armored sill parapet (Z=0..0.92m) + canted overhead brow (Z=6.85..7.7m) + slender chamfered mullions!
    mb_win = mk.MicroBuilder("WR_PanoramicWindowWall")
    mb_win.chamfer_box((0.0, 7.85, 0.46), (20.4, 0.85, 0.92), cut=0.10, mat="mk_gunmetal", bucket="plate")
    mb_win.box((0.0, 7.42, 0.90), (19.6, 0.14, 0.06), "mk_emissive_cyan", bucket="raw")
    mb_win.chamfer_box((0.0, 8.95, 7.25), (20.4, 1.05, 0.95), cut=0.12, mat="mk_gunmetal", bucket="plate")
    mb_win.box((0.0, 8.42, 6.82), (19.6, 0.12, 0.06), "mk_emissive_cyan", bucket="raw")
    # 5 sleek 12-deg canted vertical structural window mullions framing massive unobstructed panoramic glass!
    for mx in (-9.6, -4.8, 0.0, 4.8, 9.6):
        mb_win.beam((mx, 7.85, 0.88), (mx, 9.10, 6.95), 0.34, 0.44, "mk_gunmetal", bucket="heavy")
        mb_win.beam((mx, 7.62, 1.00), (mx, 8.87, 6.85), 0.14, 0.14, "mk_armor_hull", bucket="mech")
    # Single subtle horizontal wind-load transom bar at Z=5.35m (well above horizon view!)
    mb_win.beam((-9.8, 8.76, 5.35), (9.8, 8.76, 5.35), 0.20, 0.24, "mk_gunmetal", bucket="mech")
    # Ultra-clear anti-reflective panoramic ballistic glass sheet tilted at 12 deg!
    mb_win.box((0.0, 8.48, 3.92), (19.4, 0.04, 6.18), "mk_glass", bucket="raw", rot=(math.radians(-11.6), 0.0, 0.0))
    win_mesh = mb_win.finish(imats)
    col.objects.link(bpy.data.objects.new("WR_PanoramicWindowWall", win_mesh))

    # 3. 100% `micro_kit` Coffered Ceiling Cassettes, Grate Floor Trenches & Bolted Side Walls!
    for cx in (-8.0, -4.0, 0.0, 4.0, 8.0):
        for cy in (-6.0, -2.0, 2.0, 6.0):
            asm.stamp("mk_int_ceiling_cassette", loc=(cx, cy, 7.35))
    # Walkable 3D steel-grate floor trenches framing the central holo-dais!
    for tx in (-4.8, +4.8):
        for ty in (-4.0, 0.0, 4.0):
            asm.stamp("mk_int_grate_trench_4m", loc=(tx, ty, 0.02), rot_deg=(0.0, 0.0, 90.0))

    # Left (-X=-9.85m) & Right (+X=+9.85m) 2-storey `micro_kit` interior walls (fronts facing INTO room!)
    for sy in (-5.5, -1.5, 2.5, 6.0):
        for sx in (-1.0, 1.0):
            wx = sx * 9.85
            wrot = 90.0 if sx < 0 else -90.0
            asm.stamp("mk_armor_panel_4m", loc=(wx, sy, 0.0), rot_deg=(0.0, 0.0, wrot))
            asm.stamp("mk_armor_panel_4m", loc=(wx, sy, 3.8), rot_deg=(0.0, 0.0, wrot))
            asm.stamp("mk_int_seam_rib_pillar", loc=(wx - sx * 0.22, sy - 2.0, 0.0), rot_deg=(0.0, 0.0, wrot))
            asm.stamp("mk_int_seam_rib_pillar", loc=(wx - sx * 0.22, sy - 2.0, 3.8), rot_deg=(0.0, 0.0, wrot))
            asm.stamp("mk_light_cove_4m", loc=(wx - sx * 0.26, sy, 3.62), rot_deg=(0.0, 0.0, wrot))
    # Left wall detailed hardware: recessed cabinets, pipe chase bay & tactical status wall board!
    asm.stamp("mk_int_wall_cabinet", loc=(-9.45, -1.5, 0.0), rot_deg=(0.0, 0.0, 90.0))
    asm.stamp("mk_int_pipe_chase_bay", loc=(-9.45, 5.2, 0.0), rot_deg=(0.0, 0.0, 90.0))
    asm.stamp("m4_warroom_status_board", loc=(-9.40, 2.2, 2.15), rot_deg=(0.0, 0.0, 90.0), scale=1.08)
    asm.stamp("mk_holo_sign_housing", loc=(-9.40, 2.2, 5.45), rot_deg=(0.0, 0.0, 90.0), scale=1.05)

    # 4. SECOND-TIER COMMAND MEZZANINE GALLERY & STAIRCASE ALONG RIGHT WALL (+X)!
    for gy in (2.4, 5.8):
        asm.stamp("mk_catwalk_grate_4m", loc=(8.2, gy, 3.65), rot_deg=(0.0, 0.0, 90.0), scale=(1.0, 1.35, 1.0))
        asm.stamp("mk_safety_rail_4m", loc=(7.22, gy, 3.65), rot_deg=(0.0, 0.0, 90.0))
    # Pull open-riser mezzanine staircase clearly into right-mid frame (Y=-1.2..+2.4)!
    asm.stamp("mk_stair_flight_4m", loc=(7.55, -1.35, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=(1.0, 1.05, 1.02))
    # Elevated Mezzanine Command Console + Sculpted Ergo Chair!
    asm.stamp("m4_prt03_console", loc=(8.35, 4.4, 3.67), rot_deg=(0.0, 0.0, 90.0), scale=0.88)
    asm.stamp("mk_int_ergo_chair", loc=(7.65, 4.4, 3.67), rot_deg=(0.0, 0.0, -82.0), scale=0.92)

    # 5. HERO CENTERPIECE: Recessed Command Dais + `mk_int_holo_pedestal` + Translucent 3D Holographic Projection!
    mb_dais = mk.MicroBuilder("WR_HoloDais")
    d0 = [(math.cos(math.pi / 4 * i + math.pi / 8) * 2.55, math.sin(math.pi / 4 * i + math.pi / 8) * 2.55) for i in range(8)]
    d1 = [(x * 0.90, y * 0.90) for x, y in d0]
    mb_dais.tapered_prism(d0, d1, 0.0, 0.22, mat="mk_gunmetal", bucket="plate")
    mb_dais.ring((0.0, 0.0, 0.06), 2.56, 2.48, 0.04, "mk_emissive_cyan", segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8.0))
    dais_obj = bpy.data.objects.new("WR_HoloDais", mb_dais.finish(imats))
    dais_obj.location = Vector((0.35, 1.55, 0.0))
    col.objects.link(dais_obj)

    asm.stamp("mk_int_holo_pedestal", loc=(0.35, 1.55, 0.22), rot_deg=(0.0, 0.0, 14.0), scale=1.32)
    asm.stamp("m4_holo_canyon_projection", loc=(0.35, 1.55, 1.56), rot_deg=(0.0, 0.0, 18.0), scale=1.55)

    # 6. FOUR CRISP TACTICAL CONSOLES (`DEFCON 2`, `ENG-02`, `PRT-03`, `NAV-01`) + SCULPTED ERGO CHAIRS!
    # Foreground Left (angled cleanly toward camera so DEFCON 2 / ENG-02 / NAV-01 screens read razor-sharp!)
    asm.stamp("mk_int_tactical_console", loc=(-4.6, 4.2, 0.0), rot_deg=(0.0, 0.0, -24.0), scale=1.02)
    asm.stamp("mk_int_ergo_chair", loc=(-4.15, 3.15, 0.0), rot_deg=(0.0, 0.0, 162.0), scale=1.02)
    # Mid-Left Side Ops Console (`PRT-03` + `DEFCON 2` + `ENG-02`!)
    asm.stamp("m4_prt03_console", loc=(-6.2, -0.35, 0.0), rot_deg=(0.0, 0.0, -64.0), scale=0.98)
    asm.stamp("mk_int_ergo_chair", loc=(-5.20, -0.78, 0.0), rot_deg=(0.0, 0.0, 124.0), scale=1.0)
    # Right Forward Window-Side Flight-Control Console (`PRT-03` + `DEFCON 2`!)
    asm.stamp("m4_prt03_console", loc=(4.6, 4.6, 0.0), rot_deg=(0.0, 0.0, +28.0), scale=1.00)
    asm.stamp("mk_int_ergo_chair", loc=(4.15, 3.60, 0.0), rot_deg=(0.0, 0.0, -148.0), scale=1.0)
    # Rear-Right Tactical Support Console
    asm.stamp("mk_int_tactical_console", loc=(3.8, -2.0, 0.0), rot_deg=(0.0, 0.0, +42.0), scale=0.96)
    asm.stamp("mk_int_ergo_chair", loc=(3.0, -2.8, 0.0), rot_deg=(0.0, 0.0, -135.0), scale=0.98)

    # 7. BREATHTAKING EXTERIOR 550M SHERMAN FLIGHT DECKS & LASER CORRIDORS VISIBLE OUTSIDE THE GLASS!
    # Perched cleanly above the active cantilevered carrier decks (ext_z = -11.0m) so runways, Wyverns & lasers fill the view!
    ext_z = -11.0
    _build_carrier_arm_v4(
        easm, center_x=0.0, y_start=42.0, n_slabs=3, z_deck=ext_z,
        with_prow=False, with_lasers=False, with_piers=True, pier_ys=(54.0, 102.0),
    )
    easm.stamp("m4_carrier_prow_32m", loc=(0.0, 122.0, ext_z), rot_deg=(0.0, 0.0, 180.0))
    for sx in (-12.5, +12.5):
        easm.stamp("m4_laser_corridor_96m", loc=(sx, 40.0, ext_z - 0.15), rot_deg=(0.0, 0.0, 180.0))
        easm.stamp("m4_laser_corridor_96m", loc=(sx, 128.0, ext_z - 0.15), rot_deg=(0.0, 0.0, 180.0))
    _build_carrier_arm_v4(
        easm, center_x=-74.0, y_start=48.0, n_slabs=3, z_deck=ext_z + 1.5,
        with_prow=False, with_lasers=False, with_piers=True, pier_ys=(64.0, 112.0),
    )
    _build_carrier_arm_v4(
        easm, center_x=+74.0, y_start=48.0, n_slabs=3, z_deck=ext_z + 1.5,
        with_prow=False, with_lasers=False, with_piers=True, pier_ys=(64.0, 112.0),
    )
    for arm_x in (-74.0, +74.0):
        easm.stamp("m4_carrier_prow_32m", loc=(arm_x, 128.0, ext_z + 1.5), rot_deg=(0.0, 0.0, 180.0))
        easm.stamp("m4_laser_corridor_96m", loc=(arm_x - 10.0, 126.0, ext_z + 1.35), rot_deg=(0.0, 0.0, 180.0))
        easm.stamp("m4_laser_corridor_96m", loc=(arm_x + 10.0, 126.0, ext_z + 1.35), rot_deg=(0.0, 0.0, 180.0))
    easm.stamp("m4_command_monolith_56m", loc=(-54.0, 116.0, ext_z - 10.0), rot_deg=(0.0, 0.0, 160.0))
    easm.stamp("m4_orbital_railgun_barbette", loc=(+48.0, 102.0, ext_z + 4.0), rot_deg=(0.0, 0.0, -155.0))
    easm.stamp("m4_skybeam_monolith", loc=(+62.0, 126.0, ext_z))
    # Real sculpted Wyvern V4.5 gunships parked prominently right outside the panoramic glass!
    w_tris = wyverns.place(col, (2.5, 58.0, ext_z + 0.02), yaw_deg=155.0, scale=1.0, tag="Wyvern_WarRoomViewA")
    w_tris += wyverns.place(col, (-72.0, 74.0, ext_z + 1.52), yaw_deg=180.0, scale=1.0, tag="Wyvern_WarRoomViewB")

    build_mil4_environment(col, biome="vesper")
    st = asm.stats()
    st["wyvern_tris"] = w_tris
    return col, st


# ==============================================================================================
# 10. SCENE 6: Small-Scale (~65m) Frontier Recon / Forward Operating Outpost (`compose_frontier_forward_outpost_v4`)
#     Proves multi-scale military installation hierarchy using the EXACT SAME modular grammar!
# ==============================================================================================
def compose_frontier_forward_outpost_v4(
    scene: bpy.types.Scene,
    mk_cache: dict[str, bpy.types.Mesh],
    palettes: dict[str, dict[str, bpy.types.Material]],
    wyverns: WyvernFleetCache,
    biome: str = "vesper",
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    """Composes a gritty, compact ~65m Frontier Forward Operating Outpost perched on a
    craggy snowy alpine promontory: single reinforced cantilevered landing pad with parked
    Wyvern V4.5, compact battered prefab command/comms bunker heavily dressed in `micro_kit`
    embrasures, roof radar/dish/mast, perimeter blast barricades, compact point-defense
    turret emplacement, and tight cryo-fuel/generator yard!"""
    col = bpy.data.collections.new("FrontierForwardOutpostV4")
    scene.collection.children.link(col)
    mats = palettes[biome]
    asm = mk.MicroAssembler(mk_cache, collection=col, mat_overrides=mats)

    # 1. Craggy Alpine Ridge Promontory Platform (custom terraced rocky outcrop at Z = -28..0m!)
    nx, ny = 140, 140
    xs = np.linspace(-720.0, 720.0, nx)
    ys = np.linspace(-520.0, 920.0, ny)
    xx, yy = np.meshgrid(xs, ys)
    h = np.zeros_like(xx)
    for freq, amp, ph in ((0.005, 1.0, 0.8), (0.011, 0.52, 2.1), (0.024, 0.28, 3.6), (0.052, 0.14, 5.2)):
        n1 = np.sin(xx * freq + ph) * np.cos(yy * freq * 1.15 - ph * 0.6)
        n2 = np.cos((xx * 0.72 + yy * 0.69) * freq * 1.3 + ph) * np.sin((xx * 0.65 - yy * 0.76) * freq * 0.9)
        h += amp * (np.clip(1.0 - np.abs(n1 * 0.55 + n2 * 0.45), 0.0, 1.0) ** 2.0)

    # Flat rocky outpost plateau centered at (0, +16, Z=-0.6m) dropping steeply off in front (-Y < -10m)!
    # Distant jagged alpine peaks set cleanly back at Y=260..750 so deep cobalt twilight sky breathes above!
    plat_mask = np.exp(-(((xx + 2.0) / 42.0) ** 4)) * np.exp(-(((yy - 18.0) / 36.0) ** 4))
    rear_peaks = np.clip((yy - 240.0) / 420.0, 0.0, 1.0) ** 1.25
    flank_peaks = np.clip((np.abs(xx) - 220.0) / 360.0, 0.0, 1.0) ** 1.35
    valley_drop = np.clip((-yy - 4.0) / 72.0, 0.0, 1.0)
    zz = -22.0 - 44.0 * valley_drop + np.maximum(rear_peaks, flank_peaks * 0.72) * (155.0 * h + 52.0)
    # Lift the outpost ridge shelf cleanly to Z = -0.3m
    zz = zz * (1.0 - plat_mask) + (-0.30 + 0.4 * (h - 0.5)) * plat_mask

    bm_t = bmesh.new()
    tverts = [[bm_t.verts.new((float(xx[j, i]), float(yy[j, i]), float(zz[j, i]))) for i in range(nx)] for j in range(ny)]
    for j in range(ny - 1):
        for i in range(nx - 1):
            bm_t.faces.new([tverts[j][i], tverts[j][i + 1], tverts[j + 1][i + 1], tverts[j + 1][i]])
    tmesh = bpy.data.meshes.new("MIL4_OutpostRidge")
    bm_t.to_mesh(tmesh)
    bm_t.free()
    tmesh.shade_smooth()
    tmesh.materials.append(_make_craggy_alpine_material())
    col.objects.link(bpy.data.objects.new("MIL4_OutpostRidge", tmesh))

    # Drifting lower gorge clouds far below the promontory cliff (Z = -34m, -48m)
    for idx, (cz, alpha) in enumerate(((-48.0, 0.88), (-34.0, 0.36), (-22.0, 0.14))):
        bm_c = bmesh.new()
        bmesh.ops.create_grid(bm_c, x_segments=36, y_segments=36, size=900.0)
        for v in bm_c.verts:
            v.co.z = cz + 2.8 * math.sin(v.co.x * 0.016 + idx) * math.cos(v.co.y * 0.015)
        mc = bpy.data.meshes.new(f"MIL4_OutpostCloud_{idx}")
        bm_c.to_mesh(mc)
        bm_c.free()
        mc.shade_smooth()
        mc.materials.append(_make_cloud_layer_mat(f"MIL4_OutpostCloudMat_{idx}", rgb=(0.66, 0.76, 0.88), alpha=alpha))
        col.objects.link(bpy.data.objects.new(f"MIL4_OutpostCloud_{idx}", mc))

    # Heavy battered 16m-deep chamfered concrete retaining bastion plinth plunging cleanly INTO the mountain rock!
    # ZERO thin floating slab corners!
    mb_plinth = mk.MicroBuilder("OutpostRetainingPlinth")
    pb_bot = _chamfer_rect_pts(32.0, 24.0, 8.0)
    pb_top = _chamfer_rect_pts(28.0, 20.5, 6.8)
    mb_plinth.tapered_prism(pb_bot, pb_top, -16.0, 0.15, mat="mk_concrete", bucket="heavy")
    mb_plinth.tapered_prism(
        [(x * 0.97, y * 0.97) for x, y in pb_top],
        [(x * 0.97, y * 0.97) for x, y in pb_top],
        0.10, 0.20, mat="mk_ceramic_tile", bucket="heavy",
    )
    plinth_obj = bpy.data.objects.new("OutpostRetainingPlinth", mb_plinth.finish(mats))
    plinth_obj.location = Vector((2.0, 14.0, 0.0))
    col.objects.link(plinth_obj)

    # 2. SINGLE CANTILEVERED REINFORCED LANDING PAD (28m x 28m jutting over the cliff at X=-14, Y=-8!)
    asm.stamp("m4_outpost_pad_28m", loc=(-14.0, -8.0, 0.15))
    # Exposed `micro_kit` Warren trusses, diagonal blast braces, curbs, bollards, floodlights & laser arms!
    for tx in (-22.0, -14.0, -6.0):
        asm.stamp("mk_warren_truss_4m", loc=(tx, -21.2, -2.05), scale=(1.5, 1.25, 1.35))
        asm.stamp("mk_deck_curb_edge_4m", loc=(tx, -21.7, 0.15), scale=(1.5, 1.1, 1.1))
        asm.stamp("mk_diag_blast_brace_4m", loc=(tx, -17.0, -7.8), rot_deg=(0.0, 0.0, 180.0), scale=1.9)
    for ty in (-16.0, -8.0, 0.0):
        asm.stamp("mk_warren_truss_4m", loc=(-27.2, ty, -2.05), rot_deg=(0.0, 0.0, 90.0), scale=(1.5, 1.25, 1.35))
        asm.stamp("mk_deck_curb_edge_4m", loc=(-27.7, ty, 0.15), rot_deg=(0.0, 0.0, -90.0), scale=(1.5, 1.1, 1.1))
    asm.stamp("mk_maglock_deck_pit", loc=(-14.0, -8.0, 0.18), scale=1.45)
    for bx, by in ((-25.5, -19.5), (-2.5, -19.5), (-25.5, 3.5), (-2.5, 3.5)):
        asm.stamp("mk_deck_strobe_bollard", loc=(bx, by, 0.15), scale=1.15)
    for lx in (-22.0, -6.0):
        asm.stamp("mk_laser_beacon_arm", loc=(lx, -22.2, -0.35), scale=1.35)
        asm.stamp("m4_laser_corridor_96m", loc=(lx, -22.4, -0.30), scale=(0.8, 0.45, 0.8))
    asm.stamp("mk_holo_sign_housing", loc=(-14.0, -22.2, -1.0), scale=1.65)
    asm.stamp("mk_floodlight_bank", loc=(-2.2, 2.5, 0.45), rot_deg=(0.0, 0.0, 42.0), scale=1.35)
    asm.stamp("mk_floodlight_bank", loc=(-25.2, 2.5, 0.45), rot_deg=(0.0, 0.0, -42.0), scale=1.35)

    # 3. COMPACT BATTERED PREFAB COMMAND & COMMS BUNKER (22m x 16m x 8.6m at X=+8, Y=+16!)
    asm.stamp("m4_outpost_bunker_22m", loc=(8.0, 16.0, 0.15), rot_deg=(0.0, 0.0, -12.0))
    # Tight `micro_kit` architectural dressing concentrated on front embrasures, roof & flanks!
    asm.stamp("mk_blast_shutter_4m", loc=(6.4, 8.6, 0.35), rot_deg=(0.0, 0.0, -12.0), scale=1.1)
    asm.stamp("mk_ballistic_window_4m", loc=(7.6, 9.2, 5.2), rot_deg=(0.0, 0.0, -12.0), scale=1.1)
    asm.stamp("mk_holo_sign_housing", loc=(6.2, 7.6, 4.35), rot_deg=(0.0, 0.0, -12.0), scale=1.15)
    asm.stamp("mk_hvac_louver_bay_4m", loc=(-2.2, 13.8, 1.4), rot_deg=(0.0, 0.0, -102.0), scale=1.15)
    asm.stamp("mk_pipe_bundle_4m", loc=(-2.4, 17.8, 1.8), rot_deg=(0.0, 0.0, -102.0), scale=1.2)
    asm.stamp("mk_maint_balcony_4m", loc=(17.6, 14.0, 3.9), rot_deg=(0.0, 0.0, 78.0), scale=1.05)
    asm.stamp("mk_stair_flight_4m", loc=(-1.2, 8.6, 0.15), rot_deg=(0.0, 0.0, -12.0), scale=1.05)
    asm.stamp("mk_catwalk_grate_4m", loc=(1.5, 9.6, 3.85), rot_deg=(0.0, 0.0, -12.0))
    asm.stamp("mk_safety_rail_4m", loc=(1.5, 8.95, 3.85), rot_deg=(0.0, 0.0, -12.0))
    # Roof comms & tactical recon suite: phased radar, parabolic relay dish, tall telemetry mast & floodlights!
    asm.stamp("mk_phased_radar_panel", loc=(3.2, 14.5, 8.95), rot_deg=(0.0, 0.0, 16.0), scale=1.35)
    asm.stamp("mk_comms_dish_assembly", loc=(12.2, 15.2, 8.95), rot_deg=(0.0, 0.0, -28.0), scale=1.45)
    asm.stamp("mk_sensor_mast_tall", loc=(8.6, 19.4, 8.95), scale=2.15)
    asm.stamp("mk_sensor_mast_tall", loc=(14.4, 18.8, 8.95), scale=1.45)
    asm.stamp("mk_floodlight_bank", loc=(7.2, 9.8, 8.95), rot_deg=(0.0, 0.0, -12.0), scale=1.25)

    # 4. PERIMETER ARMORED BARRICADES + COMPACT POINT-DEFENSE RAILGUN TURRET EMPLACEMENT!
    asm.stamp("m4_outpost_barricade_16m", loc=(12.0, -5.0, 0.15), rot_deg=(0.0, 0.0, -18.0))
    asm.stamp("m4_outpost_barricade_16m", loc=(25.5, 4.0, 0.15), rot_deg=(0.0, 0.0, -56.0))
    asm.stamp("m4_outpost_barricade_16m", loc=(-26.0, 14.0, 0.15), rot_deg=(0.0, 0.0, 62.0))
    for cx, cy in ((3.8, -7.2), (20.4, -2.5), (29.2, 11.2)):
        asm.stamp("mk_corner_bumper_4m", loc=(cx, cy, 0.15), scale=0.9)
        asm.stamp("mk_deck_strobe_bollard", loc=(cx, cy - 1.2, 0.15))
    # Compact scaled Point-Defense Twin-Railgun Emplacement guarding the eastern ridge flank!
    asm.stamp("m4_orbital_railgun_barbette", loc=(22.0, 16.5, 0.15), rot_deg=(0.0, 0.0, -28.0), scale=0.46)

    # 5. TIGHT MECHANICAL CRYO-FUEL & REACTOR GENERATOR YARD (between bunker & landing pad!)
    asm.stamp("mk_cryo_sphere_cluster", loc=(-13.5, 16.5, 0.15), rot_deg=(0.0, 0.0, 15.0), scale=1.35)
    asm.stamp("mk_cryo_sphere_cluster", loc=(-13.5, 22.0, 0.15), rot_deg=(0.0, 0.0, 15.0), scale=1.35)
    asm.stamp("mk_radiator_fin_bank", loc=(-5.8, 22.8, 0.15), rot_deg=(0.0, 0.0, 0.0), scale=1.25)
    asm.stamp("mk_pipe_bundle_4m", loc=(-9.8, 12.6, 0.95), rot_deg=(0.0, 0.0, 18.0), scale=1.25)
    asm.stamp("mk_pipe_elbow_manifold", loc=(-6.5, 11.8, 0.95), scale=1.25)
    asm.stamp("mk_switchgear_box", loc=(-4.0, 10.6, 0.15), rot_deg=(0.0, 0.0, -12.0), scale=1.15)
    asm.stamp("mk_turbine_exhaust_unit", loc=(-18.2, 18.0, 1.45), rot_deg=(0.0, 0.0, 90.0), scale=1.2)
    asm.stamp("mk_floodlight_bank", loc=(-8.0, 26.0, 0.15), scale=1.3)

    # 6. HERO REAL SCULPTED 171K-TRI WYVERN V4.5 PARKED ON THE FORWARD LANDING PAD!
    w_tris = wyverns.place(col, (-14.2, -7.8, 0.18), yaw_deg=-128.0, scale=1.0, tag="Wyvern_ForwardOutpost")

    st = asm.stats()
    st["wyvern_tris"] = w_tris
    return col, st
