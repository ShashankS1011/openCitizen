"""SpaceGame Orbital Station True-360° Zero-G Modular Kit v5 (`orbital_v5_kit.py`).

10 Iconic Star Citizen-inspired (Everus Harbor / Port Tressler / Baijini Point) true 360°
zero-G orbital station exterior modules (`orb5_*`) sculpted with finished dorsal, ventral,
port, starboard, fore, and aft architecture — ZERO flat-bottomed ground-base slabs, ZERO
translucent glass, 100% opaque weathered aerospace PBR shaders, and exact canonical socket
origins for seamless full-station assembly!

Modules exported into `SourceAssets/generated/loc_kit/orbital_v5_kit/`:
  1. `orb5_ring_arc_heavy_90deg`          — 90° armored orbital ring sector (R=72..116m, H=24m, dorsal+ventral)
  2. `orb5_ring_endcap_bulkhead`          — Armored C-ring open-mouth bulkhead & docking bay cap
  3. `orb5_ring_thruster_nacelle_pod`     — Outer-rim radial stabilizer / docking nacelle pod (Image 2 fan array)
  4. `orb5_central_axle_hub_core`         — Cylindrical central station hub & 4-way spoke / axial spire axle
  5. `orb5_radial_spoke_truss_72m`        — Open space-frame + pressurized transit spoke (hub -> ring inner wall)
  6. `orb5_twin_blade_spire_180m`         — Twin monolithic vertical blade pylons with orange crown livery (Image 1 & 3)
  7. `orb5_ventral_keel_tank_spire_210m`  — Ventral spire + secondary lower ring + 8 cryo spheres + needle tip (Image 1)
  8. `orb5_axial_cargo_rack_boom_180m`    — Long cantilevered axial boom + twin copper/ochre rack bays (Image 2)
  9. `orb5_parallel_hangar_dock_wings_130m` — Twin parallel armored zero-G hangar wings + approach prongs (Image 2 & 3)
 10. `orb5_outrigger_dock_arm_120m`       — Needle-thin radial outrigger boom + octagonal dock pod + needle tip (Images 1-3)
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
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

ORB5_KIT_DIR = "orbital_v5_kit"
ORB5_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", ORB5_KIT_DIR)

# ===========================================================================
# 1. Canonical V5 Aerospace Material Slots (100% Opaque — ZERO Glass!)
# ===========================================================================
ORB5_SLOTS: list[str] = [
    "orb5_teal_slate_hull",   # Primary Everus/Tressler cool oxidized blue-teal slate armor
    "orb5_slate_armor",       # Secondary dark tactical blue-grey armor plates
    "orb5_gunmetal_dark",     # Forged dark gunmetal pylons, trusses, mechanical jaws
    "orb5_titanium_silver",   # Brushed cool aerospace titanium ribs, rings, cryo tanks
    "orb5_ceramic_interior",  # Clean light cool-grey aerospace interior wall/ceiling ribs
    "orb5_obsidian_shutter",  # 100% opaque high-gloss dark obsidian viewport glazing
    "orb5_dark_recess",       # Deep matte shadow recess cavities, blast door pockets
    "orb5_slate_deck",        # Dark slate hangar & concourse deck plates
    "orb5_grate_catwalk",     # Industrial steel service grating
    "orb5_copper_bronze",     # Weathered copper-bronze industrial cargo/radiator rack panels
    "orb5_ochre_livery",      # Industrial ochre-yellow cargo rack bays & ring trim bands
    "orb5_accent_orange",     # Signature burnt-orange blade-tip & ring livery stripes
    "orb5_gold_foil",         # Crinkled gold MLI thermal blankets & manifolds
    "orb5_hazard_yellow",     # Crisp safety yellow docking stripes & rails
    "orb5_pad_deck",          # Sci-fi octagonal landing pad deck (ZERO 'H')
    "orb5_emi_cyan",          # Crisp ice-cyan docking alignment strips & telemetry
    "orb5_emi_amber",         # Warm amber hangar lights & lower ring rim glow
    "orb5_emi_warm",          # 3200K warm interior window strips & concourse lighting
    "orb5_emi_magenta",       # Subtle signature Everus/Baijini outer-rim docking beacons
    "orb5_emi_red",           # Deep aviation red anti-collision nav strobes at tips
    "orb5_ui_screen",         # 2K sci-fi OLED flight/status monitors
    "orb5_signage_plate",     # 2K sci-fi illuminated bay signage
]
ORB5_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(ORB5_SLOTS)}

# Hard-Surface Bevel Buckets: (bevel_width_m, segments, sharp_angle_deg)
ORB5_BUCKETS: dict[str, tuple[float, int, float]] = {
    "mega":   (0.24,  2, 26.0),  # Primary hull blocks, blade monoliths, ring shells
    "shell":  (0.11,  2, 26.0),  # Secondary armor plates, hangar housings, pods
    "frame":  (0.045, 1, 28.0),  # Structural ribs, frames, bulkheads, brackets
    "detail": (0.018, 1, 30.0),  # Greebles, louvers, clamps, sensor boxes
    "smooth": (0.0,   0, 56.0),  # Curved rings, spheres, cylinders, tubes, lofts
    "raw":    (0.0,   0, 32.0),  # Emissive strips, obsidian panes, flat pads, UV quads
}


# ===========================================================================
# 2. Star Citizen Everus / Tressler / Baijini PBR Material Library
# ===========================================================================
def _add_panel_seams(
    mat: bpy.types.Material,
    *,
    panel_scale: float = 0.16,
    seam_width: float = 0.025,
    seam_darken: float = 0.42,
    panel_var: float = 0.11,
    seam_bump: float = 0.55,
    rough_var: float = 0.10,
) -> bpy.types.Material:
    """Adds crisp triplanar aerospace hull panel seams + subtle tonal/roughness variation."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return mat

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-360, -1260)

    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-140, -1380)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    abs_z = nt.nodes.new("ShaderNodeMath")
    abs_z.operation = "ABSOLUTE"
    abs_z.location = (40, -1380)
    nt.links.new(sep_n.outputs["Z"], abs_z.inputs[0])

    abs_x = nt.nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    abs_x.location = (40, -1520)
    nt.links.new(sep_n.outputs["X"], abs_x.inputs[0])

    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-140, -1100)
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    def _plate_brick(sx, sy, loc):
        comb = nt.nodes.new("ShaderNodeCombineXYZ")
        comb.location = (loc[0] - 180, loc[1])
        nt.links.new(sx, comb.inputs["X"])
        nt.links.new(sy, comb.inputs["Y"])
        brk = nt.nodes.new("ShaderNodeTexBrick")
        brk.location = loc
        brk.offset = 0.0
        brk.offset_frequency = 1
        brk.squash = 1.0
        brk.inputs["Scale"].default_value = panel_scale * 0.58
        brk.inputs["Mortar Size"].default_value = min(seam_width, 0.010)
        brk.inputs["Mortar Smooth"].default_value = 0.24
        brk.inputs["Bias"].default_value = 0.0
        brk.inputs["Brick Width"].default_value = 1.85
        brk.inputs["Row Height"].default_value = 1.25
        lo = max(0.84, 1.0 - panel_var * 0.65)
        hi = min(1.08, 1.0 + panel_var * 0.55)
        sd = max(seam_darken, 0.70)
        brk.inputs["Color1"].default_value = (lo, lo, lo, 1.0)
        brk.inputs["Color2"].default_value = (hi, hi, hi, 1.0)
        brk.inputs["Mortar"].default_value = (sd, sd, sd, 1.0)
        nt.links.new(comb.outputs["Vector"], brk.inputs["Vector"])
        return brk

    b_xy = _plate_brick(sep_p.outputs["X"], sep_p.outputs["Y"], (440, -960))
    b_yz = _plate_brick(sep_p.outputs["Y"], sep_p.outputs["Z"], (440, -1180))
    b_xz = _plate_brick(sep_p.outputs["X"], sep_p.outputs["Z"], (440, -1400))

    w_x = nt.nodes.new("ShaderNodeMapRange")
    w_x.location = (220, -1520)
    w_x.inputs["From Min"].default_value = 0.42
    w_x.inputs["From Max"].default_value = 0.65
    nt.links.new(abs_x.outputs["Value"], w_x.inputs["Value"])

    w_z = nt.nodes.new("ShaderNodeMapRange")
    w_z.location = (220, -1380)
    w_z.inputs["From Min"].default_value = 0.42
    w_z.inputs["From Max"].default_value = 0.65
    nt.links.new(abs_z.outputs["Value"], w_z.inputs["Value"])

    m_col1 = nt.nodes.new("ShaderNodeMix")
    m_col1.data_type = "RGBA"
    nt.links.new(w_x.outputs["Result"], m_col1.inputs["Factor"])
    nt.links.new(b_xz.outputs["Color"], m_col1.inputs["A"])
    nt.links.new(b_yz.outputs["Color"], m_col1.inputs["B"])

    m_col = nt.nodes.new("ShaderNodeMix")
    m_col.data_type = "RGBA"
    nt.links.new(w_z.outputs["Result"], m_col.inputs["Factor"])
    nt.links.new(m_col1.outputs["Result"], m_col.inputs["A"])
    nt.links.new(b_xy.outputs["Color"], m_col.inputs["B"])

    m_fac1 = nt.nodes.new("ShaderNodeMix")
    m_fac1.data_type = "FLOAT"
    nt.links.new(w_x.outputs["Result"], m_fac1.inputs["Factor"])
    nt.links.new(b_xz.outputs["Fac"], m_fac1.inputs["A"])
    nt.links.new(b_yz.outputs["Fac"], m_fac1.inputs["B"])

    m_fac = nt.nodes.new("ShaderNodeMix")
    m_fac.data_type = "FLOAT"
    nt.links.new(w_z.outputs["Result"], m_fac.inputs["Factor"])
    nt.links.new(m_fac1.outputs["Result"], m_fac.inputs["A"])
    nt.links.new(b_xy.outputs["Fac"], m_fac.inputs["B"])

    bc_in = bsdf.inputs["Base Color"]
    if bc_in.is_linked:
        orig_bc = bc_in.links[0].from_socket
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        nt.links.new(orig_bc, mul.inputs["A"])
        nt.links.new(m_col.outputs["Result"], mul.inputs["B"])
        nt.links.new(mul.outputs["Result"], bc_in)

    r_in = bsdf.inputs["Roughness"]
    if r_in.is_linked:
        orig_r = r_in.links[0].from_socket
        rm = nt.nodes.new("ShaderNodeMapRange")
        rm.inputs["From Min"].default_value = 0.0
        rm.inputs["From Max"].default_value = 1.0
        rm.inputs["To Min"].default_value = -rough_var
        rm.inputs["To Max"].default_value = rough_var * 1.4
        nt.links.new(m_fac.outputs["Result"], rm.inputs["Value"])
        radd = nt.nodes.new("ShaderNodeMath")
        radd.operation = "ADD"
        radd.use_clamp = True
        nt.links.new(orig_r, radd.inputs[0])
        nt.links.new(rm.outputs["Result"], radd.inputs[1])
        nt.links.new(radd.outputs["Value"], r_in)

    n_in = bsdf.inputs["Normal"]
    inv_seam = nt.nodes.new("ShaderNodeMath")
    inv_seam.operation = "SUBTRACT"
    inv_seam.inputs[0].default_value = 1.0
    nt.links.new(m_fac.outputs["Result"], inv_seam.inputs[1])
    sb = nt.nodes.new("ShaderNodeBump")
    sb.inputs["Strength"].default_value = min(seam_bump, 0.28)
    sb.inputs["Distance"].default_value = 0.018
    nt.links.new(inv_seam.outputs["Value"], sb.inputs["Height"])
    if n_in.is_linked:
        orig_n = n_in.links[0].from_socket
        nt.links.new(orig_n, sb.inputs["Normal"])
    nt.links.new(sb.outputs["Normal"], n_in)
    return mat


def _make_obsidian_mat(name: str, tint: tuple[float, float, float] = (0.018, 0.038, 0.068)) -> bpy.types.Material:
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
    bsdf.inputs["Metallic"].default_value = 0.88
    bsdf.inputs["Roughness"].default_value = 0.07
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.80)
    pbr._set_input_if_exists(bsdf, "Coat Roughness", 0.03)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (*tint, 1.0)
    mat.metallic = 0.88
    mat.roughness = 0.07
    mat.use_fake_user = True
    return mat


def _make_dark_recess_mat(name: str) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.018, 0.022, 0.028, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.20
    bsdf.inputs["Roughness"].default_value = 0.90
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.12)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (0.018, 0.022, 0.028, 1.0)
    mat.metallic = 0.20
    mat.roughness = 0.90
    mat.use_fake_user = True
    return mat


def _make_atlas_mat(mat_name: str, atlas_path: str, emission_strength: float = 1.1, roughness: float = 0.18) -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.08
    pbr._set_input_if_exists(bsdf, "Emission Strength", emission_strength)
    if os.path.exists(atlas_path):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.extension = "CLIP"
        img_key = f"orb5_atlas_{os.path.basename(atlas_path)}"
        img = bpy.data.images.get(img_key)
        if img is None:
            img = bpy.data.images.load(atlas_path, check_existing=True)
            img.name = img_key
        try:
            img.colorspace_settings.name = "sRGB"
        except Exception:
            pass
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if bsdf.inputs.get("Emission Color") is not None:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.10, 0.24, 0.36, 1.0)
        if bsdf.inputs.get("Emission Color") is not None:
            bsdf.inputs["Emission Color"].default_value = (0.10, 0.45, 0.65, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.use_fake_user = True
    return mat


def build_orb5_materials(livery: str = "default") -> dict[str, bpy.types.Material]:
    """Builds the 22-slot V5/V6 Star Citizen aerospace PBR palette with optional corporate/faction livery."""
    livery_presets: dict[str, dict[str, Any]] = {
        "default": {
            "hull": (0.28, 0.34, 0.38), "slate": (0.14, 0.17, 0.22), "gunmetal": (0.068, 0.078, 0.096),
            "titanium": (0.44, 0.48, 0.52), "orange": (0.72, 0.28, 0.09), "ochre": (0.68, 0.48, 0.18),
            "copper": (0.52, 0.30, 0.20), "warm_s": 7.5, "cyan_s": 8.5, "amber_s": 8.0,
        },
        # Arden Highport (Concord Prestige — crisp satin ivory-pearl/slate/champagne gold!)
        "everus_concord": {
            "hull": (0.38, 0.42, 0.46), "slate": (0.14, 0.18, 0.24), "gunmetal": (0.068, 0.080, 0.100),
            "titanium": (0.54, 0.53, 0.48), "orange": (0.76, 0.50, 0.14), "ochre": (0.74, 0.56, 0.22),
            "copper": (0.58, 0.42, 0.20), "warm_s": 9.5, "cyan_s": 9.0, "amber_s": 8.5,
        },
        # Vesper / Tressler Freightport (Concord Logistics — orbital navy/teal/copper cargo!)
        "tressler_logistics": {
            "hull": (0.24, 0.32, 0.39), "slate": (0.11, 0.16, 0.24), "gunmetal": (0.060, 0.072, 0.092),
            "titanium": (0.42, 0.47, 0.54), "orange": (0.74, 0.30, 0.08), "ochre": (0.70, 0.50, 0.16),
            "copper": (0.58, 0.32, 0.18), "warm_s": 8.0, "cyan_s": 10.5, "amber_s": 8.5,
        },
        # Baijini Twin-Spire (High-Traffic Hub — sleek obsidian-titanium & crimson-orange blades!)
        "baijini_spire": {
            "hull": (0.22, 0.25, 0.30), "slate": (0.10, 0.12, 0.16), "gunmetal": (0.052, 0.060, 0.076),
            "titanium": (0.50, 0.53, 0.58), "orange": (0.80, 0.22, 0.08), "ochre": (0.64, 0.36, 0.14),
            "copper": (0.46, 0.24, 0.18), "warm_s": 9.0, "cyan_s": 9.5, "amber_s": 9.0,
        },
        # Kharis Refinery Hybrid (Ringers' Guild Heavy Industrial — weathered gunmetal/rust-ochre/molten amber!)
        "kharis_refinery": {
            "hull": (0.24, 0.22, 0.20), "slate": (0.13, 0.12, 0.12), "gunmetal": (0.065, 0.060, 0.058),
            "titanium": (0.36, 0.33, 0.30), "orange": (0.72, 0.26, 0.07), "ochre": (0.72, 0.46, 0.12),
            "copper": (0.62, 0.28, 0.12), "warm_s": 8.5, "cyan_s": 6.5, "amber_s": 11.0,
        },
    }
    lp = livery_presets.get(livery, livery_presets["default"])
    sfx = "" if livery == "default" else f"__{livery}"
    return {
        # Primary orbital ring & hull plating
        "orb5_teal_slate_hull": _add_panel_seams(
            pbr.get_layered_material(
                f"orb5_teal_slate_hull{sfx}", "brushed_titanium",
                tint=lp["hull"], climate="none", climate_amount=0.0,
                wealth=0.74, wear=0.34, uv_scale=0.22, triplanar=True,
                rough_bias=0.02, metallic_override=0.68, bump_strength=0.30,
            ),
            panel_scale=0.14, seam_width=0.010, seam_darken=0.72, panel_var=0.09, seam_bump=0.28,
        ),
        # Secondary armored under-plating & bulkheads
        "orb5_slate_armor": _add_panel_seams(
            pbr.get_layered_material(
                f"orb5_slate_armor{sfx}", "brushed_titanium",
                tint=lp["slate"], climate="none", climate_amount=0.0,
                wealth=0.70, wear=0.38, uv_scale=0.26, triplanar=True,
                rough_bias=0.04, metallic_override=0.78, bump_strength=0.32,
            ),
            panel_scale=0.18, seam_width=0.010, seam_darken=0.70, panel_var=0.09, seam_bump=0.28,
        ),
        # Deep forged gunmetal for twin blade spires, trusses, structural ribs
        "orb5_gunmetal_dark": _add_panel_seams(
            pbr.get_layered_material(
                f"orb5_gunmetal_dark{sfx}", "brushed_titanium",
                tint=lp["gunmetal"], climate="none", climate_amount=0.0,
                wealth=0.68, wear=0.40, uv_scale=0.32, triplanar=True,
                rough_bias=0.03, metallic_override=0.88, bump_strength=0.32,
            ),
            panel_scale=0.20, seam_width=0.010, seam_darken=0.68, panel_var=0.08, seam_bump=0.26,
        ),
        # Brushed aerospace titanium for spokes, spherical cryo tanks, docking collars
        "orb5_titanium_silver": _add_panel_seams(
            pbr.get_layered_material(
                f"orb5_titanium_silver{sfx}", "brushed_titanium",
                tint=lp["titanium"], climate="none", climate_amount=0.0,
                wealth=0.78, wear=0.28, uv_scale=0.30, triplanar=True,
                rough_bias=-0.04, metallic_override=0.88, bump_strength=0.26,
            ),
            panel_scale=0.24, seam_width=0.010, seam_darken=0.74, panel_var=0.08, seam_bump=0.24,
        ),
        # Clean light cool-grey interior architectural cladding
        "orb5_ceramic_interior": _add_panel_seams(
            pbr.get_layered_material(
                f"orb5_ceramic_interior{sfx}", "interior_plaster",
                tint=(0.64, 0.66, 0.68), climate="none", climate_amount=0.0,
                wealth=0.82, wear=0.20, uv_scale=0.44, triplanar=True,
                rough_bias=-0.08, metallic_override=0.18, bump_strength=0.18,
            ),
            panel_scale=0.38, seam_width=0.009, seam_darken=0.78, panel_var=0.06, seam_bump=0.18,
        ),
        "orb5_obsidian_shutter": _make_obsidian_mat(f"orb5_obsidian_shutter{sfx}"),
        "orb5_dark_recess": _make_dark_recess_mat(f"orb5_dark_recess{sfx}"),
        "orb5_slate_deck": _add_panel_seams(
            pbr.get_layered_material(
                f"orb5_slate_deck{sfx}", "brushed_titanium",
                tint=(0.12, 0.14, 0.18), climate="none", climate_amount=0.0,
                wealth=0.72, wear=0.36, uv_scale=0.42, triplanar=True,
                rough_bias=0.04, metallic_override=0.58, bump_strength=0.28,
            ),
            panel_scale=0.36, seam_width=0.010, seam_darken=0.72, panel_var=0.07, seam_bump=0.22,
        ),
        "orb5_grate_catwalk": pbr.get_layered_material(
            f"orb5_grate_catwalk{sfx}", "rusty_grate",
            tint=(0.24, 0.27, 0.30), climate="none", climate_amount=0.0,
            wealth=0.60, wear=0.46, uv_scale=0.90, triplanar=True,
            rough_bias=0.06, metallic_override=0.82, bump_strength=0.52,
        ),
        # Weathered copper-bronze cargo/radiator rack panels
        "orb5_copper_bronze": _add_panel_seams(
            pbr.get_layered_material(
                f"orb5_copper_bronze{sfx}", "painted_steel",
                tint=lp["copper"], climate="none", climate_amount=0.0,
                wealth=0.64, wear=0.44, uv_scale=0.36, triplanar=True,
                rough_bias=0.02, metallic_override=0.66, bump_strength=0.30,
            ),
            panel_scale=0.32, seam_width=0.010, seam_darken=0.72, panel_var=0.10, seam_bump=0.24,
        ),
        # Industrial ochre-yellow cargo rack bays & outer ring trim
        "orb5_ochre_livery": _add_panel_seams(
            pbr.get_layered_material(
                f"orb5_ochre_livery{sfx}", "painted_steel",
                tint=lp["ochre"], climate="none", climate_amount=0.0,
                wealth=0.66, wear=0.40, uv_scale=0.36, triplanar=True,
                rough_bias=0.03, metallic_override=0.42, bump_strength=0.28,
            ),
            panel_scale=0.30, seam_width=0.010, seam_darken=0.72, panel_var=0.09, seam_bump=0.24,
        ),
        # Signature blade-pylon crown & hull accent stripes
        "orb5_accent_orange": _add_panel_seams(
            pbr.get_layered_material(
                f"orb5_accent_orange{sfx}", "painted_steel",
                tint=lp["orange"], climate="none", climate_amount=0.0,
                wealth=0.68, wear=0.36, uv_scale=0.40, triplanar=True,
                rough_bias=0.02, metallic_override=0.38, bump_strength=0.26,
            ),
            panel_scale=0.34, seam_width=0.010, seam_darken=0.72, panel_var=0.08, seam_bump=0.22,
        ),
        "orb5_gold_foil": pbr.get_layered_material(
            f"orb5_gold_foil{sfx}", "brushed_titanium",
            tint=(0.72, 0.52, 0.18), climate="none", climate_amount=0.0,
            wealth=0.78, wear=0.28, uv_scale=0.78, triplanar=True,
            rough_bias=-0.14, metallic_override=0.94, bump_strength=0.48,
        ),
        "orb5_hazard_yellow": pbr.get_layered_material(
            f"orb5_hazard_yellow{sfx}", "painted_steel",
            tint=(0.78, 0.58, 0.10), climate="none", climate_amount=0.0,
            wealth=0.64, wear=0.40, uv_scale=0.50, triplanar=True,
            rough_bias=0.04, metallic_override=0.30, bump_strength=0.30,
        ),
        "orb5_pad_deck": pbr.make_scifi_pad_material(f"orb5_pad_deck{sfx}", climate="none", wealth=0.72),
        "orb5_emi_cyan": pbr.get_emissive_material(f"orb5_emi_cyan{sfx}", (0.20, 0.86, 1.00), strength=lp["cyan_s"]),
        "orb5_emi_amber": pbr.get_emissive_material(f"orb5_emi_amber{sfx}", (1.00, 0.56, 0.14), strength=lp["amber_s"]),
        "orb5_emi_warm": pbr.get_emissive_material(f"orb5_emi_warm{sfx}", (1.00, 0.84, 0.58), strength=lp["warm_s"]),
        "orb5_emi_magenta": pbr.get_emissive_material(f"orb5_emi_magenta{sfx}", (0.94, 0.24, 0.86), strength=8.5),
        "orb5_emi_red": pbr.get_emissive_material(f"orb5_emi_red{sfx}", (1.00, 0.08, 0.04), strength=12.0),
        "orb5_ui_screen": _make_atlas_mat(f"orb5_ui_screen{sfx}", mk.UI_ATLAS_PATH, emission_strength=1.6, roughness=0.14),
        "orb5_signage_plate": _make_atlas_mat(f"orb5_signage_plate{sfx}", mk.SIGNAGE_ATLAS_PATH, emission_strength=0.85, roughness=0.22),
    }


# ===========================================================================
# 3. Walkable Collider & True-360° Aerospace CAD Builder (`OrbitalV5Builder`)
# ===========================================================================
def _rot_mat(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


def chamfer_rect_pts(sx: float, sy: float, cut: float) -> list[tuple[float, float]]:
    hx, hy = sx * 0.5, sy * 0.5
    c = min(cut, hx * 0.88, hy * 0.88)
    return [
        (-hx + c, -hy), (hx - c, -hy),
        (hx, -hy + c), (hx, hy - c),
        (hx - c, hy), (-hx + c, hy),
        (-hx, hy - c), (-hx, -hy + c),
    ]


class ColliderBuilder:
    def __init__(self, name: str):
        self.name = f"{name}_c"
        self.boxes: list[tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]] = []

    def box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        sx, sy, sz = float(size[0]), float(size[1]), float(size[2])
        if sx <= 1e-4 or sy <= 1e-4 or sz <= 1e-4:
            return
        self.boxes.append(((float(center[0]), float(center[1]), float(center[2])), (sx, sy, sz), rot))

    def to_mesh(self) -> bpy.types.Mesh:
        bm = bmesh.new()
        for center, size, rot in self.boxes:
            m = (
                Matrix.Translation(Vector(center))
                @ (_rot_mat(rot) if rot != (0.0, 0.0, 0.0) else Matrix.Identity(4))
                @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
            )
            bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(self.name)
        bm.to_mesh(mesh)
        bm.free()
        return mesh


class OrbitalV5Builder:
    """True-360° zero-G hard-surface orbital station CAD builder with socket-origin precision."""

    def __init__(self, name: str):
        self.name = name
        self.buckets: dict[str, bmesh.types.BMesh] = {}
        self.uv_quads: list[tuple[list[tuple[float, float, float]], str, tuple[float, float, float, float]]] = []
        self._xform_stack: list[Matrix] = [Matrix.Identity(4)]
        self.collider = ColliderBuilder(name)

    @property
    def xform(self) -> Matrix:
        return self._xform_stack[-1]

    def push_xform(self, mat4: Matrix) -> None:
        self._xform_stack.append(self._xform_stack[-1] @ mat4)

    def pop_xform(self) -> None:
        if len(self._xform_stack) > 1:
            self._xform_stack.pop()

    def _bm(self, bucket: str) -> bmesh.types.BMesh:
        eff = bucket if bucket in ORB5_BUCKETS else "detail"
        bm = self.buckets.get(eff)
        if bm is None:
            bm = bmesh.new()
            self.buckets[eff] = bm
        return bm

    def _tag(self, faces, mat: str) -> None:
        idx = ORB5_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def _xf(self, m: Matrix) -> Matrix:
        return self.xform @ m

    # -- Core Primitives --

    def box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str = "orb5_teal_slate_hull",
        bucket: str = "shell",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        sx, sy, sz = float(size[0]), float(size[1]), float(size[2])
        if sx <= 1e-4 or sy <= 1e-4 or sz <= 1e-4:
            return
        bm = self._bm(bucket)
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def chamfer_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        cut: float = 0.6,
        mat: str = "orb5_teal_slate_hull",
        bucket: str = "shell",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        axis: str = "Z",
    ) -> None:
        sx, sy, sz = size
        if axis == "Z":
            self.extrude_poly(chamfer_rect_pts(sx, sy, cut), sz, axis="Z", center=center, mat=mat, bucket=bucket, rot=rot)
        elif axis == "Y":
            self.extrude_poly(chamfer_rect_pts(sx, sz, cut), sy, axis="Y", center=center, mat=mat, bucket=bucket, rot=rot)
        else:
            self.extrude_poly(chamfer_rect_pts(sy, sz, cut), sx, axis="X", center=center, mat=mat, bucket=bucket, rot=rot)

    def extrude_poly(
        self,
        pts_2d: list[tuple[float, float]],
        depth: float,
        axis: str = "Z",
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "orb5_teal_slate_hull",
        bucket: str = "shell",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        n = len(pts_2d)
        if n < 3 or depth <= 1e-4:
            return
        area = sum(pts_2d[i][0] * pts_2d[(i + 1) % n][1] - pts_2d[(i + 1) % n][0] * pts_2d[i][1] for i in range(n))
        pts = list(pts_2d) if area >= 0.0 else list(reversed(pts_2d))
        hd = depth * 0.5
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)

        def _p3(a: float, b: float, d: float) -> Vector:
            if axis == "Z":
                return m @ Vector((a, b, d))
            if axis == "Y":
                return m @ Vector((a, d, b))
            return m @ Vector((d, a, b))

        v0 = [bm.verts.new(_p3(a, b, -hd)) for a, b in pts]
        v1 = [bm.verts.new(_p3(a, b, +hd)) for a, b in pts]
        faces = []
        try:
            faces.append(bm.faces.new(list(reversed(v0)) if axis != "Y" else v0))
        except ValueError:
            pass
        try:
            faces.append(bm.faces.new(v1 if axis != "Y" else list(reversed(v1))))
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                if axis != "Y":
                    faces.append(bm.faces.new([v0[i], v0[j], v1[j], v1[i]]))
                else:
                    faces.append(bm.faces.new([v0[i], v1[i], v1[j], v0[j]]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def loft_sections(
        self,
        rings: list[list[tuple[float, float, float]]],
        mat: str = "orb5_teal_slate_hull",
        bucket: str = "smooth",
        cap_bottom: bool = True,
        cap_top: bool = True,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        if len(rings) < 2 or len(rings[0]) < 3:
            return
        n = len(rings[0])
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)
        vrings = [[bm.verts.new(m @ Vector(p)) for p in ring] for ring in rings]
        faces = []
        for k in range(len(vrings) - 1):
            r0, r1 = vrings[k], vrings[k + 1]
            for i in range(n):
                j = (i + 1) % n
                try:
                    faces.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
                except ValueError:
                    pass
        if cap_bottom:
            try:
                faces.append(bm.faces.new(list(reversed(vrings[0]))))
            except ValueError:
                pass
        if cap_top:
            try:
                faces.append(bm.faces.new(vrings[-1]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def sweep_arc_profile(
        self,
        profile_rz: list[tuple[float, float]],
        a_start_deg: float,
        a_end_deg: float,
        segs: int = 36,
        mat: str = "orb5_teal_slate_hull",
        bucket: str = "smooth",
        cap_ends: bool = True,
    ) -> None:
        """Sweeps a closed 2D (radius, z) cross-section along an arc around the Z axis."""
        rings: list[list[tuple[float, float, float]]] = []
        for i in range(segs + 1):
            t = i / segs
            ang = math.radians(a_start_deg + (a_end_deg - a_start_deg) * t)
            ca, sa = math.cos(ang), math.sin(ang)
            rings.append([(r * ca, r * sa, z) for (r, z) in profile_rz])
        self.loft_sections(rings, mat=mat, bucket=bucket, cap_bottom=cap_ends, cap_top=cap_ends)

    def cylinder(
        self,
        center: tuple[float, float, float],
        radius: float,
        height: float,
        mat: str = "orb5_titanium_silver",
        segs: int = 24,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        r_top: float | None = None,
        cap_ends: bool = True,
    ) -> None:
        if radius <= 1e-4 or height <= 1e-4:
            return
        bm = self._bm(bucket)
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        res = bmesh.ops.create_cone(
            bm, cap_ends=cap_ends, cap_tris=False, segments=segs,
            radius1=radius, radius2=(radius if r_top is None else max(1e-4, r_top)),
            depth=height, matrix=m,
        )
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def ring(
        self,
        center: tuple[float, float, float],
        r_out: float,
        r_in: float,
        height: float,
        mat: str = "orb5_titanium_silver",
        segs: int = 36,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        if r_out <= r_in + 1e-4 or height <= 1e-4:
            return
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)
        hz = height * 0.5
        ob, ot, ib, it = [], [], [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            ob.append(bm.verts.new(m @ Vector((ca * r_out, sa * r_out, -hz))))
            ot.append(bm.verts.new(m @ Vector((ca * r_out, sa * r_out, +hz))))
            ib.append(bm.verts.new(m @ Vector((ca * r_in, sa * r_in, -hz))))
            it.append(bm.verts.new(m @ Vector((ca * r_in, sa * r_in, +hz))))
        faces = []
        for i in range(segs):
            j = (i + 1) % segs
            for quad in (
                (ob[i], ob[j], ot[j], ot[i]),
                (ib[j], ib[i], it[i], it[j]),
                (ot[i], ot[j], it[j], it[i]),
                (ib[i], ib[j], ob[j], ob[i]),
            ):
                try:
                    faces.append(bm.faces.new(quad))
                except ValueError:
                    pass
        self._tag(faces, mat)

    def tube(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        mat: str = "orb5_gunmetal_dark",
        segs: int = 10,
        bucket: str = "smooth",
        r1: float | None = None,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        mid = (v0 + v1) * 0.5
        q = d.normalized().to_track_quat("Z", "Y")
        m = self._xf(Matrix.Translation(mid) @ q.to_matrix().to_4x4())
        bm = self._bm(bucket)
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=radius, radius2=(radius if r1 is None else max(1e-4, r1)),
            depth=length, matrix=m,
        )
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def sphere(
        self,
        center: tuple[float, float, float],
        radius: float | tuple[float, float, float],
        mat: str = "orb5_titanium_silver",
        u_segs: int = 24,
        v_segs: int = 16,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        bm = self._bm(bucket)
        rx, ry, rz = (radius, radius, radius) if isinstance(radius, (int, float)) else radius
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot) @ Matrix.Diagonal((rx, ry, rz, 1.0)))
        res = bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=1.0, matrix=m)
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def space_truss(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        height: float,
        n_bays: int = 8,
        chord_r: float = 0.28,
        mat: str = "orb5_gunmetal_dark",
    ) -> None:
        """Crisp 4-chord zero-G orbital space-frame truss girder with X-bracing on all 4 sides."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        ln = d.length
        if ln < 0.2:
            return
        u = d.normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(u.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        side = u.cross(ref).normalized()
        up = side.cross(u).normalized()
        hw, hh = width * 0.5, height * 0.5
        corners = [(-hw, -hh), (+hw, -hh), (+hw, +hh), (-hw, +hh)]
        for sx, sz in corners:
            off = side * sx + up * sz
            self.tube(tuple(v0 + off), tuple(v1 + off), chord_r, mat, segs=8)
        brace_r = chord_r * 0.58
        for i in range(n_bays):
            t0, t1 = i / n_bays, (i + 1) / n_bays
            c0 = v0.lerp(v1, t0)
            c1 = v0.lerp(v1, t1)
            pts0 = [c0 + side * sx + up * sz for (sx, sz) in corners]
            pts1 = [c1 + side * sx + up * sz for (sx, sz) in corners]
            for k in range(4):
                kn = (k + 1) % 4
                self.tube(tuple(pts0[k]), tuple(pts0[kn]), brace_r, mat, segs=6)
                if i % 2 == 0:
                    self.tube(tuple(pts0[k]), tuple(pts1[kn]), brace_r, mat, segs=6)
                else:
                    self.tube(tuple(pts0[kn]), tuple(pts1[k]), brace_r, mat, segs=6)
        # End frame ring
        pts_end = [v1 + side * sx + up * sz for (sx, sz) in corners]
        for k in range(4):
            self.tube(tuple(pts_end[k]), tuple(pts_end[(k + 1) % 4]), brace_r * 1.15, mat, segs=6)

    def antenna_mast(
        self,
        base: tuple[float, float, float],
        tip: tuple[float, float, float],
        r_base: float = 0.55,
        r_tip: float = 0.07,
        n_rings: int = 3,
        add_strobe: bool = True,
    ) -> None:
        """Tapered aerospace telemetry needle spire with cross-dipole fins & red nav strobe."""
        v0, v1 = Vector(base), Vector(tip)
        d = v1 - v0
        ln = d.length
        if ln < 0.5:
            return
        self.tube(tuple(v0), tuple(v1), r_base, "orb5_titanium_silver", segs=10, r1=r_tip)
        u = d.normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(u.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        s1 = u.cross(ref).normalized()
        s2 = u.cross(s1).normalized()
        for k in range(n_rings):
            t = 0.22 + 0.56 * (k / max(1, n_rings - 1))
            pt = v0.lerp(v1, t)
            span = (r_base * (1.0 - t) + r_tip * t) * 6.5
            self.tube(tuple(pt - s1 * span), tuple(pt + s1 * span), max(0.05, r_base * 0.14), "orb5_gunmetal_dark", segs=6)
            self.tube(tuple(pt - s2 * span), tuple(pt + s2 * span), max(0.05, r_base * 0.14), "orb5_gunmetal_dark", segs=6)
        if add_strobe:
            self.sphere(tuple(v1), max(0.24, r_tip * 3.8), "orb5_emi_red", u_segs=10, v_segs=8, bucket="raw")

    def atlas_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        *,
        atlas: str = "ui",
        region: str = "flight_departures",
        facing: str = "-Y",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
    ) -> None:
        hw, hh = width * 0.5, height * 0.5
        base_pts = [Vector((-hw, 0.0, -hh)), Vector((+hw, 0.0, -hh)), Vector((+hw, 0.0, +hh)), Vector((-hw, 0.0, +hh))]
        face_yaw = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}.get(facing, 0.0)
        rot_m = Matrix.Rotation(face_yaw + yaw_z, 4, "Z") @ Matrix.Rotation(tilt_x, 4, "X")
        m = self.xform @ Matrix.Translation(Vector(center)) @ rot_m
        pts = [tuple(m @ p) for p in base_pts]
        if atlas == "ui":
            uv_rect = mk.get_ui_tile_uv(region)
            mat = "orb5_ui_screen"
        else:
            uv_rect = mk.get_signage_uv(region)
            mat = "orb5_signage_plate"
        self.uv_quads.append((pts, mat, uv_rect))

    def pad_deck_quad(self, center: tuple[float, float, float], size_xy: float, rot_z: float = 0.0) -> None:
        h = size_xy * 0.5
        m = self._xf(Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot_z, 4, "Z"))
        pts = [
            tuple(m @ Vector((-h, -h, 0.0))),
            tuple(m @ Vector((+h, -h, 0.0))),
            tuple(m @ Vector((+h, +h, 0.0))),
            tuple(m @ Vector((-h, +h, 0.0))),
        ]
        self.uv_quads.append((pts, "orb5_pad_deck", (0.0, 0.0, 1.0, 1.0)))

    # -- Finalize into Clean Blender Object (Preserving Exact Socket Origin!) --

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()
        for sk in ORB5_SLOTS:
            mesh.materials.append(mats[sk])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = ORB5_BUCKETS[bucket]
        if b_width > 0.0 and b_segs > 0:
            bev = obj.modifiers.new("Bevel", "BEVEL")
            bev.width = b_width
            bev.segments = b_segs
            bev.limit_method = "ANGLE"
            bev.angle_limit = math.radians(angle_deg)
            bev.harden_normals = False
            bev.use_clamp_overlap = True

        dg = bpy.context.evaluated_depsgraph_get()
        eval_mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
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
                    lp[uv_layer].uv = (co.x * 0.08, co.y * 0.08)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 0.08, co.z * 0.08)
                else:
                    lp[uv_layer].uv = (co.x * 0.08, co.z * 0.08)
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

    def _build_uv_quads_obj(self, mats: dict[str, bpy.types.Material]) -> bpy.types.Object | None:
        if not self.uv_quads:
            return None
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.verify()
        for pts, mat, (u0, v0, u1, v1) in self.uv_quads:
            vs = [bm.verts.new(Vector(p)) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = ORB5_SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_uvquads")
        bm.to_mesh(mesh)
        bm.free()
        for sk in ORB5_SLOTS:
            mesh.materials.append(mats[sk])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finalize(self, mats: dict[str, bpy.types.Material], *, ground_snap: bool = False) -> tuple[bpy.types.Object, dict[str, Any]]:
        objs = [self._build_bucket_obj(b, bm, mats) for b, bm in self.buckets.items() if len(bm.verts) > 0]
        uvq = self._build_uv_quads_obj(mats)
        if uvq is not None:
            objs.append(uvq)

        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1:
            bpy.ops.object.join()
        merged = bpy.context.active_object
        merged.name = self.name
        merged.data.name = self.name

        # SAFE Blender 5.2.1 material slot compaction (read -> clear -> rebuild -> write AFTER clear!)
        mesh = merged.data
        orig_idx = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_idx)
        used_idx = sorted(set(orig_idx))
        remap = {old: new for new, old in enumerate(used_idx)}
        slot_keys = [ORB5_SLOTS[i] for i in used_idx]
        mesh.materials.clear()
        for sk in slot_keys:
            mesh.materials.append(mats[sk])
        mesh.polygons.foreach_set("material_index", [remap[i] for i in orig_idx])
        mesh.update()

        # Optional ground snap ONLY for walkable interior rooms; zero-G exterior keeps exact socket origin!
        if ground_snap:
            z_min = min(v.co.z for v in merged.data.vertices)
            if abs(z_min) > 1e-6:
                for v in merged.data.vertices:
                    v.co.z -= z_min
                merged.data.update()

        verts = merged.data.vertices
        xs = [v.co.x for v in verts]
        ys = [v.co.y for v in verts]
        zs = [v.co.z for v in verts]
        bmin = [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)]
        bmax = [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)]
        size = [round(bmax[i] - bmin[i], 3) for i in range(3)]
        tris = sum(len(p.vertices) - 2 for p in merged.data.polygons)
        meta = {
            "tris": tris,
            "verts": len(verts),
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "materials": [m.name for m in merged.data.materials],
        }
        return merged, meta


# ===========================================================================
# 4. THE 10 TRUE-360° ZERO-G ORBITAL V5 EXTERIOR MODULES
# ===========================================================================

def build_orb5_ring_arc_heavy_90deg() -> OrbitalV5Builder:
    """1. Iconic Star Citizen 90° Wide Beveled Armored Orbital Ring Sector (R=72..116m, H=24m).
    True 360° symmetrical dorsal & ventral hull plating, stepped concentric armor terraces,
    radial rib bulkheads, recessed ship hangar apertures, burnt-orange livery stripes,
    warm edge viewport strips & subtle magenta/cyan/amber perimeter docking light pods!
    """
    b = OrbitalV5Builder("orb5_ring_arc_heavy_90deg")
    a0, a1 = -45.0, 45.0
    segs = 36

    # Primary armored octagonal/beveled ring cross-section (100% symmetrical dorsal +Z & ventral -Z!)
    main_prof = [
        (72.0, -7.2), (76.0, -10.8), (94.0, -11.4), (110.0, -9.4), (116.0, -4.6),
        (116.0, +4.6), (110.0, +9.4), (94.0, +11.4), (76.0, +10.8), (72.0, +7.2),
    ]
    b.sweep_arc_profile(main_prof, a0, a1, segs=segs, mat="orb5_teal_slate_hull", bucket="smooth", cap_ends=True)

    # Concentric stepped dorsal & ventral raised armored spine-terraces (exact Image 2 & 3 layered disk look!)
    for sz in (-1.0, +1.0):
        # Inner raised ring collar
        p_in = [(75.0, sz * 10.2), (83.0, sz * 10.6), (84.5, sz * 12.6), (76.8, sz * 12.4)]
        b.sweep_arc_profile(p_in, a0, a1, segs=segs, mat="orb5_slate_armor", bucket="smooth", cap_ends=True)
        # Mid concentric armor band (recessed groove + outer terrace)
        p_mid = [(87.0, sz * 11.1), (103.5, sz * 10.2), (105.0, sz * 12.2), (88.5, sz * 13.0)]
        b.sweep_arc_profile(p_mid, a0, a1, segs=segs, mat="orb5_teal_slate_hull", bucket="smooth", cap_ends=True)
        # Outer rim dark gunmetal bevel trim rail
        p_out = [(108.5, sz * 9.0), (114.2, sz * 5.8), (115.2, sz * 6.9), (109.8, sz * 10.2)]
        b.sweep_arc_profile(p_out, a0, a1, segs=segs, mat="orb5_gunmetal_dark", bucket="smooth", cap_ends=True)
        # Signature burnt-orange / ochre industrial livery stripe rings (Images 1 & 2!)
        p_liv = [(104.5, sz * 10.3), (108.2, sz * 9.5), (108.4, sz * 10.4), (104.8, sz * 11.2)]
        b.sweep_arc_profile(p_liv, -36.0, -12.0, segs=12, mat="orb5_accent_orange", bucket="smooth", cap_ends=True)
        b.sweep_arc_profile(p_liv, +14.0, +38.0, segs=12, mat="orb5_ochre_livery", bucket="smooth", cap_ends=True)
        # Inner bright titanium trim ring
        p_tit = [(72.2, sz * 7.4), (75.2, sz * 10.4), (74.6, sz * 11.0), (71.5, sz * 7.8)]
        b.sweep_arc_profile(p_tit, a0, a1, segs=segs, mat="orb5_titanium_silver", bucket="smooth", cap_ends=True)

    # Inner & outer recessed dark-obsidian viewport ribbon bands + warm deck illumination strips
    for r_band, z_off, h_band in ((71.75, 0.0, 2.2), (71.75, +4.2, 1.2), (71.75, -4.2, 1.2), (116.2, 0.0, 2.6)):
        p_win = [(r_band - 0.35, z_off - h_band * 0.5), (r_band + 0.35, z_off - h_band * 0.5),
                 (r_band + 0.35, z_off + h_band * 0.5), (r_band - 0.35, z_off + h_band * 0.5)]
        b.sweep_arc_profile(p_win, a0 + 1.0, a1 - 1.0, segs=32, mat="orb5_obsidian_shutter", bucket="raw", cap_ends=True)

    # Radial heavy structural bulkhead ribs every 15 degrees (fully wrapping dorsal + ventral + outer!)
    for deg in (-42.0, -30.0, -15.0, 0.0, 15.0, 30.0, 42.0):
        ar = math.radians(deg)
        b.push_xform(Matrix.Rotation(ar, 4, "Z"))
        # Dorsal & ventral radial spine ribs
        for sz in (-1.0, +1.0):
            b.chamfer_box((93.5, 0.0, sz * 12.1), (36.0, 2.8, 2.6), cut=0.45, mat="orb5_gunmetal_dark", bucket="shell")
            b.box((93.5, 0.0, sz * 13.5), (30.0, 1.2, 0.8), "orb5_titanium_silver", bucket="frame")
        # Outer rim buttress fin + glowing vertical alignment beacon
        b.chamfer_box((115.6, 0.0, 0.0), (4.6, 3.4, 12.4), cut=0.55, mat="orb5_slate_armor", bucket="shell")
        b.box((117.9, 0.0, 0.0), (0.6, 1.2, 8.0), "orb5_emi_cyan" if int(abs(deg)) % 30 == 0 else "orb5_emi_amber", bucket="raw")
        # Inner wall buttress collar
        b.chamfer_box((72.2, 0.0, 0.0), (3.8, 3.0, 14.5), cut=0.45, mat="orb5_gunmetal_dark", bucket="frame")
        b.pop_xform()

    # Two recessed armored Ship Hangar Bay Door Apertures carved visually into dorsal & ventral faces (Image 3!)
    for deg in (-22.5, +22.5):
        ar = math.radians(deg)
        b.push_xform(Matrix.Rotation(ar, 4, "Z"))
        for sz in (-1.0, +1.0):
            # Heavy chamfered hangar bay door surround frame
            b.chamfer_box((95.0, 0.0, sz * 12.6), (14.5, 18.0, 2.4), cut=1.2, mat="orb5_gunmetal_dark", bucket="shell")
            # Recessed dark hangar bay pocket + glowing amber bay interior strip
            b.box((95.0, 0.0, sz * 13.45), (10.2, 13.6, 1.1), "orb5_dark_recess", bucket="raw")
            # Split armored iris-blast door seam + orange warning edge stripes
            b.box((95.0, 0.0, sz * 13.95), (10.0, 0.45, 0.35), "orb5_titanium_silver", bucket="detail")
            for sy in (-7.4, +7.4):
                b.box((95.0, sy, sz * 13.85), (11.0, 0.9, 0.45), "orb5_accent_orange", bucket="detail")
                b.box((95.0, sy * 0.92, sz * 14.08), (8.0, 0.25, 0.22), "orb5_emi_amber", bucket="raw")
            # Glowing approach beacons at hangar corners
            for sx in (-5.6, +5.6):
                for sy in (-7.8, +7.8):
                    b.box((95.0 + sx, sy, sz * 14.1), (0.65, 0.65, 0.55), "orb5_emi_cyan", bucket="raw")
        # Outer-rim recessed freight/ship docking mouth + signature magenta/amber beacons (Image 1 & 3!)
        b.chamfer_box((115.4, 0.0, 0.0), (4.8, 16.5, 9.6), cut=0.9, mat="orb5_gunmetal_dark", bucket="shell")
        b.box((117.1, 0.0, 0.0), (2.2, 12.8, 5.8), "orb5_dark_recess", bucket="raw")
        for sz in (-3.6, +3.6):
            b.box((117.8, 0.0, sz), (0.8, 13.4, 0.5), "orb5_emi_magenta", bucket="raw")
        for sy in (-7.4, +7.4):
            b.box((117.6, sy, 0.0), (1.0, 0.8, 7.6), "orb5_accent_orange", bucket="detail")
            b.box((118.1, sy, 0.0), (0.35, 0.35, 5.8), "orb5_emi_amber", bucket="raw")
        b.pop_xform()

    # Warm tiny viewport window strip clusters + dorsal/ventral surface greeble boxes & coolant pipes
    for i in range(18):
        deg = -42.5 + i * 5.0
        ar = math.radians(deg)
        b.push_xform(Matrix.Rotation(ar, 4, "Z"))
        # Warm glowing cabin window slots along inner & outer rim
        if i % 2 == 0:
            b.box((71.45, 0.0, 0.0), (0.35, 4.2, 0.85), "orb5_emi_warm", bucket="raw")
            b.box((116.45, 0.0, +2.0), (0.35, 3.6, 0.65), "orb5_emi_warm", bucket="raw")
            b.box((116.45, 0.0, -2.0), (0.35, 3.6, 0.65), "orb5_emi_warm", bucket="raw")
        # Subtle outer-rim magenta & cyan docking lights
        if i in (2, 8, 15):
            for sz in (-6.8, +6.8):
                b.box((114.6, 0.0, sz), (1.4, 2.8, 0.65), "orb5_emi_magenta", bucket="raw")
        # Dorsal & ventral radiator/sensor housing blisters
        if i % 3 == 1:
            for sz in (-1.0, +1.0):
                b.chamfer_box((85.2, 0.0, sz * 12.8), (4.6, 3.2, 1.8), cut=0.35, mat="orb5_titanium_silver", bucket="frame")
                b.box((106.5, 0.0, sz * 11.4), (3.4, 2.4, 1.5), "orb5_slate_armor", bucket="detail")
        b.pop_xform()

    # Radial hub spoke docking pad on inner face at angle 0°
    b.chamfer_box((72.0, 0.0, 0.0), (5.5, 14.0, 14.0), cut=1.4, mat="orb5_slate_armor", bucket="shell")
    b.ring((69.4, 0.0, 0.0), 5.8, 4.0, 2.8, "orb5_titanium_silver", segs=24, rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((68.2, 0.0, 0.0), 4.6, 3.8, 0.8, "orb5_accent_orange", segs=24, rot=(0.0, math.pi * 0.5, 0.0))
    return b


def build_orb5_ring_endcap_bulkhead() -> OrbitalV5Builder:
    """2. Armored C-Ring Open-Mouth Endcap Bulkhead (seals 270° crescent ring ends cleanly).
    Mounts at exact ring arc end angle (radius 72..116m along +X, sealing face facing +Y).
    100% symmetrical dorsal + ventral!
    """
    b = OrbitalV5Builder("orb5_ring_endcap_bulkhead")

    # Tapered armored cap nose sealing the full cross-section (R=72..116m, Z=-12..+12m)
    sec0 = [
        (72.0, -1.0, -7.2), (76.0, -1.0, -10.8), (94.0, -1.0, -11.4), (110.0, -1.0, -9.4), (116.0, -1.0, -4.6),
        (116.0, -1.0, +4.6), (110.0, -1.0, +9.4), (94.0, -1.0, +11.4), (76.0, -1.0, +10.8), (72.0, -1.0, +7.2),
    ]
    sec1 = [
        (74.5, 8.5, -5.6), (78.5, 8.5, -8.8), (94.0, 10.5, -9.4), (107.5, 8.5, -7.6), (112.5, 7.0, -3.6),
        (112.5, 7.0, +3.6), (107.5, 8.5, +7.6), (94.0, 10.5, +9.4), (78.5, 8.5, +8.8), (74.5, 8.5, +5.6),
    ]
    b.loft_sections([sec0, sec1], mat="orb5_slate_armor", bucket="smooth", cap_bottom=True, cap_top=True)

    # Heavy vertical armor rib frames across the nose
    for rx in (78.0, 86.0, 94.0, 102.0, 109.0):
        b.chamfer_box((rx, 5.5, 0.0), (2.4, 11.0, 18.0 if 84 <= rx <= 104 else 14.0), cut=0.45, mat="orb5_gunmetal_dark", bucket="shell")

    # Recessed central heavy armored airlock/hangar end-portal
    b.chamfer_box((94.0, 10.4, 0.0), (18.0, 4.2, 12.2), cut=1.2, mat="orb5_gunmetal_dark", bucket="shell")
    b.box((94.0, 11.8, 0.0), (13.6, 2.2, 7.8), "orb5_dark_recess", bucket="raw")
    # Glowing cyan/amber entry frame & hazard trim
    for sz in (-4.4, +4.4):
        b.box((94.0, 12.5, sz), (14.4, 0.7, 0.55), "orb5_accent_orange", bucket="detail")
        b.box((94.0, 12.85, sz * 0.92), (12.0, 0.25, 0.28), "orb5_emi_cyan", bucket="raw")
    for sx in (-7.4, +7.4):
        b.box((94.0 + sx, 12.5, 0.0), (0.8, 0.9, 9.2), "orb5_titanium_silver", bucket="frame")
        b.box((94.0 + sx, 12.9, 0.0), (0.32, 0.28, 7.2), "orb5_emi_amber", bucket="raw")

    # Twin forward guide prongs (dorsal & ventral symmetric!) + red nav strobes + RCS clusters
    for rx in (79.0, 108.5):
        b.space_truss((rx, 8.0, 0.0), (rx, 20.0, 0.0), 2.4, 2.4, n_bays=5, chord_r=0.18, mat="orb5_gunmetal_dark")
        b.antenna_mast((rx, 20.0, 0.0), (rx, 29.0, 0.0), r_base=0.36, r_tip=0.08, n_rings=3, add_strobe=True)
        for sz in (-6.5, +6.5):
            b.chamfer_box((rx, 9.0, sz), (3.4, 5.5, 1.4), cut=0.25, mat="orb5_accent_orange", bucket="frame")
            b.cylinder((rx, 11.4, sz), 0.72, 1.4, "orb5_titanium_silver", segs=12, rot=(math.pi * 0.5, 0.0, 0.0))
    # Armored blast-door rib slats, docking guide bollards & coolant manifolds on dorsal+ventral caps
    for k in range(10):
        rx = 87.6 + k * 1.42
        b.box((rx, 12.15, 0.0), (0.32, 0.55, 7.2), "orb5_gunmetal_dark", bucket="detail")
    for sz in (-1.0, +1.0):
        for k in range(10):
            rx = 76.0 + k * 4.0
            b.chamfer_box((rx, 3.8, sz * 10.6), (2.0, 5.4, 1.4), cut=0.25, mat="orb5_titanium_silver", bucket="frame")
            b.tube((rx, 0.2, sz * 11.5), (rx, 7.6, sz * 9.8), 0.22, "orb5_gold_foil", segs=10)
            b.cylinder((rx, 7.8, sz * 9.6), 0.36, 0.65, "orb5_gunmetal_dark", segs=10)
    for sy_b in (-1.0, +1.0):
        b.ring((94.0 + sy_b * 12.5, 10.6, 0.0), 2.4, 1.7, 1.6, "orb5_titanium_silver", segs=24, rot=(math.pi * 0.5, 0.0, 0.0))
        for ib in range(12):
            ba = 2.0 * math.pi * ib / 12
            b.cylinder((94.0 + sy_b * 12.5 + math.cos(ba) * 2.05, 11.2, math.sin(ba) * 2.05), 0.16, 0.45, "orb5_gunmetal_dark", segs=8, rot=(math.pi * 0.5, 0.0, 0.0))
    return b


def build_orb5_ring_thruster_nacelle_pod() -> OrbitalV5Builder:
    """3. Outer-Rim Protruding Thruster / Docking Nacelle Pod (exact Image 2 5-pod fan motif!).
    Origin at root collar `(0, 0, 0)`, projects radially along `+X` to `X=+28m`. True 360° dorsal+ventral!
    """
    b = OrbitalV5Builder("orb5_ring_thruster_nacelle_pod")

    # Root armored mounting collar flange
    b.chamfer_box((2.2, 0.0, 0.0), (5.5, 17.0, 14.0), cut=1.6, mat="orb5_gunmetal_dark", bucket="shell")
    b.chamfer_box((5.2, 0.0, 0.0), (2.4, 15.6, 12.4), cut=1.2, mat="orb5_accent_orange", bucket="frame")

    # Tapered aerospace nacelle cowling (symmetrical dorsal & ventral bevels)
    r0 = [(-7.5, -5.8), (+7.5, -5.8), (+8.6, -2.8), (+8.6, +2.8), (+7.5, +5.8), (-7.5, +5.8), (-8.6, +2.8), (-8.6, -2.8)]
    r1 = [(-6.2, -4.6), (+6.2, -4.6), (+7.2, -2.2), (+7.2, +2.2), (+6.2, +4.6), (-6.2, +4.6), (-7.2, +2.2), (-7.2, -2.2)]
    r2 = [(-4.2, -3.2), (+4.2, -3.2), (+4.8, -1.5), (+4.8, +1.5), (+4.2, +3.2), (-4.2, +3.2), (-4.8, +1.5), (-4.8, -1.5)]
    b.loft_sections(
        [[(5.0, y, z) for (y, z) in r0], [(17.5, y, z) for (y, z) in r1], [(24.5, y, z) for (y, z) in r2]],
        mat="orb5_teal_slate_hull", bucket="smooth", cap_bottom=True, cap_top=True,
    )

    # Dorsal & ventral spine armor fins + ochre livery bands
    for sz in (-1.0, +1.0):
        b.chamfer_box((13.5, 0.0, sz * 5.6), (14.0, 6.2, 1.8), cut=0.45, mat="orb5_slate_armor", bucket="shell")
        b.box((12.0, 0.0, sz * 6.6), (9.0, 3.6, 0.55), "orb5_ochre_livery", bucket="detail")
        b.box((20.5, 0.0, sz * 4.4), (4.5, 2.2, 0.55), "orb5_emi_amber", bucket="raw")

    # Side radiator louver pods, cooling fins & docking guide strips
    for sy in (-1.0, +1.0):
        b.chamfer_box((13.0, sy * 7.8, 0.0), (12.0, 2.4, 5.2), cut=0.35, mat="orb5_gunmetal_dark", bucket="frame")
        b.box((13.0, sy * 9.05, 0.0), (8.5, 0.3, 0.65), "orb5_emi_warm", bucket="raw")
        for k in range(10):
            lx = 7.8 + k * 1.15
            b.box((lx, sy * 8.6, 0.0), (0.32, 0.95, 4.4), "orb5_titanium_silver", bucket="detail")
        for sz_p in (-2.2, +2.2):
            b.tube((6.2, sy * 7.2, sz_p), (22.0, sy * 5.2, sz_p * 0.72), 0.28, "orb5_gold_foil", segs=8)
            for k in range(5):
                t = (k + 0.5) / 5.0
                b.ring((6.2 + t * 15.8, sy * (7.2 - t * 2.0), sz_p * (1.0 - t * 0.28)), 0.44, 0.28, 0.35, "orb5_gunmetal_dark", segs=10, rot=(0.0, math.pi * 0.5, 0.0))

    # Twin distal armored maneuvering thruster / umbilical docking bells with multi-ring nozzle vanes
    for sy in (-2.4, +2.4):
        b.cylinder((25.2, sy, 0.0), 2.1, 3.2, "orb5_gunmetal_dark", segs=24, rot=(0.0, math.pi * 0.5, 0.0), r_top=1.55)
        b.cylinder((26.9, sy, 0.0), 1.45, 0.4, "orb5_dark_recess", segs=20, rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((26.8, sy, 0.0), 1.65, 1.38, 0.5, "orb5_emi_cyan", segs=24, rot=(0.0, math.pi * 0.5, 0.0), bucket="raw")
        for iv in range(12):
            va = 2.0 * math.pi * iv / 12
            b.box((25.6, sy + math.cos(va) * 1.92, math.sin(va) * 1.92), (2.4, 0.24, 0.24), "orb5_titanium_silver", bucket="detail")

    # Dorsal & ventral radiator ribs + RCS thruster quads + twin forward sensor prongs
    for sz in (-1.0, +1.0):
        for k in range(7):
            rx = 7.5 + k * 2.2
            b.box((rx, 0.0, sz * 6.0), (0.45, 5.4, 0.75), "orb5_gunmetal_dark", bucket="detail")
        for sy in (-4.4, +4.4):
            b.chamfer_box((16.5, sy, sz * 4.4), (3.4, 2.2, 1.6), cut=0.25, mat="orb5_slate_armor", bucket="frame")
            b.cylinder((16.5, sy, sz * 5.35), 0.48, 0.7, "orb5_titanium_silver", segs=10)
    for sy in (-5.2, +5.2):
        b.space_truss((16.0, sy, 0.0), (24.0, sy * 0.92, 0.0), 1.4, 1.4, n_bays=4, chord_r=0.12, mat="orb5_gunmetal_dark")
        b.antenna_mast((24.0, sy * 0.92, 0.0), (31.5, sy * 0.85, 0.0), r_base=0.28, r_tip=0.07, n_rings=3, add_strobe=True)
    return b


def build_orb5_central_axle_hub_core() -> OrbitalV5Builder:
    """4. Central Cylindrical Station Hub & Radial Spoke / Axial Spire Receiver Axle.
    Origin `(0, 0, 0)`:
      - 4 radial spoke collars at `R=23m, Z=0` (`±X, ±Y`)
      - Dorsal spire mount flange at `Z=+34m`
      - Ventral keel mount flange at `Z=-34m`
    """
    b = OrbitalV5Builder("orb5_central_axle_hub_core")

    # Central multi-tiered cylindrical core drum (100% symmetrical dorsal & ventral!)
    b.cylinder((0.0, 0.0, 0.0), 18.5, 42.0, "orb5_slate_armor", segs=32)
    b.cylinder((0.0, 0.0, 0.0), 22.8, 20.0, "orb5_teal_slate_hull", segs=32)

    # Upper & lower tapered octagonal/cylindrical armored collars leading to Z=±34m spire sockets
    for sz in (-1.0, +1.0):
        b.cylinder((0.0, 0.0, sz * 23.0), 19.5 if sz > 0 else 15.0, 10.0, "orb5_gunmetal_dark", segs=24,
                   r_top=15.0 if sz > 0 else 19.5)
        b.cylinder((0.0, 0.0, sz * 30.5), 14.8, 7.2, "orb5_titanium_silver", segs=24)
        b.ring((0.0, 0.0, sz * 33.8), 15.8, 11.2, 2.2, "orb5_gunmetal_dark", segs=24)
        b.ring((0.0, 0.0, sz * 32.2), 16.2, 14.8, 1.4, "orb5_accent_orange", segs=24)
        # Stepped circumferential armor ring decks
        b.ring((0.0, 0.0, sz * 11.5), 24.4, 21.0, 3.2, "orb5_gunmetal_dark", segs=32)
        b.ring((0.0, 0.0, sz * 15.5), 21.2, 18.0, 2.4, "orb5_titanium_silver", segs=32)
        # Warm 360° observation gallery viewport strips
        b.ring((0.0, 0.0, sz * 8.2), 23.1, 22.5, 1.3, "orb5_obsidian_shutter", segs=32, bucket="raw")
        b.ring((0.0, 0.0, sz * 8.2), 23.18, 22.95, 0.45, "orb5_emi_warm", segs=32, bucket="raw")

    # 8 vertical armored structural buttress ribs wrapping the core drum
    for i in range(8):
        ang = math.radians(22.5 + i * 45.0)
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        b.chamfer_box((21.6, 0.0, 0.0), (4.6, 3.2, 34.0), cut=0.55, mat="orb5_gunmetal_dark", bucket="shell")
        b.box((24.0, 0.0, 0.0), (0.45, 0.85, 22.0), "orb5_titanium_silver", bucket="frame")
        for sz in (-13.0, +13.0):
            b.box((23.9, 0.0, sz), (0.65, 1.4, 1.8), "orb5_emi_cyan", bucket="raw")
        b.pop_xform()

    # 4 heavy cardinal radial spoke receiver collars at Z=0 (`0°, 90°, 180°, 270°`)
    for deg in (0.0, 90.0, 180.0, 270.0):
        b.push_xform(Matrix.Rotation(math.radians(deg), 4, "Z"))
        b.chamfer_box((22.5, 0.0, 0.0), (6.4, 12.6, 12.6), cut=1.4, mat="orb5_gunmetal_dark", bucket="shell")
        b.ring((25.2, 0.0, 0.0), 5.6, 4.0, 2.2, "orb5_titanium_silver", segs=24, rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((25.8, 0.0, 0.0), 4.8, 4.2, 0.6, "orb5_emi_amber", segs=24, rot=(0.0, math.pi * 0.5, 0.0), bucket="raw")
        # Dorsal & ventral gusset struts bracing the radial socket
        for sz in (-1.0, +1.0):
            b.tube((18.5, 0.0, sz * 18.0), (24.0, 0.0, sz * 5.8), 0.72, "orb5_titanium_silver", segs=10)
        b.pop_xform()

    return b


def build_orb5_radial_spoke_truss_72m() -> OrbitalV5Builder:
    """5. Sleek Open-Frame Radial Spoke Truss + Pressurized Central Transit Tube.
    Spans along `+X` from `X=0` (mounts flush onto hub collar at R=23m) to `X=+50m` (meets ring inner wall R=73m).
    Zero-G symmetrical top/bottom/port/starboard!
    """
    b = OrbitalV5Builder("orb5_radial_spoke_truss_72m")
    L = 50.0

    # End mounting flange collars at X=0 and X=L
    for rx in (1.2, L - 1.2):
        b.ring((rx, 0.0, 0.0), 5.4, 3.6, 2.6, "orb5_gunmetal_dark", segs=20, rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((rx, 0.0, 0.0), 4.9, 4.2, 0.7, "orb5_accent_orange", segs=20, rot=(0.0, math.pi * 0.5, 0.0))

    # Central pressurized personnel & tram transit cylinder
    b.cylinder((L * 0.5, 0.0, 0.0), 2.85, L - 1.5, "orb5_teal_slate_hull", segs=20, rot=(0.0, math.pi * 0.5, 0.0))

    # Surrounding open space-frame structural truss box (8.6m x 8.6m, crisp dense bays + bolted saddles)
    b.space_truss((1.5, 0.0, 0.0), (L - 1.5, 0.0, 0.0), 8.2, 8.2, n_bays=18, chord_r=0.38, mat="orb5_gunmetal_dark")

    # Multi-pipe coolant & power bundles on all 4 quadrants + bolted clamp rings
    for sy in (-3.6, +3.6):
        b.tube((2.0, sy, 0.0), (L - 2.0, sy, 0.0), 0.52, "orb5_titanium_silver", segs=14)
        b.tube((2.0, sy, +1.1), (L - 2.0, sy, +1.1), 0.24, "orb5_copper_bronze", segs=10)
        b.tube((2.0, sy, -1.1), (L - 2.0, sy, -1.1), 0.24, "orb5_copper_bronze", segs=10)
    for sz in (-3.6, +3.6):
        b.tube((2.0, 0.0, sz), (L - 2.0, 0.0, sz), 0.44, "orb5_gold_foil", segs=14)
        b.tube((2.0, +1.1, sz), (L - 2.0, +1.1, sz), 0.22, "orb5_titanium_silver", segs=10)
        b.tube((2.0, -1.1, sz), (L - 2.0, -1.1, sz), 0.22, "orb5_titanium_silver", segs=10)

    # Periodic ring bulkhead clamp collars + glowing window portals + pressurized ribs along the transit tube
    for i in range(1, 16):
        rx = L * (i / 16.0)
        b.ring((rx, 0.0, 0.0), 3.35, 2.85, 0.85, "orb5_gunmetal_dark", segs=22, rot=(0.0, math.pi * 0.5, 0.0))
        if i % 3 == 0:
            b.chamfer_box((rx, 0.0, 0.0), (2.4, 9.6, 9.6), cut=1.2, mat="orb5_slate_armor", bucket="frame")
            for sy in (-1.0, +1.0):
                b.box((rx, sy * 4.9, 0.0), (1.4, 0.25, 1.4), "orb5_emi_cyan", bucket="raw")
            for sz in (-1.0, +1.0):
                b.box((rx, 0.0, sz * 4.9), (1.4, 1.4, 0.25), "orb5_emi_amber", bucket="raw")

    # Mid-span pressurized maintenance airlock blister (symmetrical dorsal & ventral!)
    b.chamfer_box((L * 0.5, 0.0, 0.0), (7.5, 11.4, 11.4), cut=1.6, mat="orb5_slate_armor", bucket="shell")
    for sy in (-5.8, +5.8):
        b.box((L * 0.5, sy, 0.0), (4.5, 0.25, 1.1), "orb5_emi_warm", bucket="raw")
    for sz in (-5.8, +5.8):
        b.ring((L * 0.5, 0.0, sz), 2.4, 1.7, 0.8, "orb5_titanium_silver", segs=20)
        for ib in range(8):
            ba = 2.0 * math.pi * ib / 8
            b.cylinder((L * 0.5 + math.cos(ba) * 2.05, math.sin(ba) * 2.05, sz + (0.35 if sz > 0 else -0.35)), 0.14, 0.38, "orb5_gunmetal_dark", segs=6)
    return b


def build_orb5_twin_blade_spire_180m() -> OrbitalV5Builder:
    """6. Iconic Twin Monolithic Vertical Blade Pylons (exact Image 1 dorsal & Image 3 ventral tuning-fork!).
    Mount collar at `Z=0`, extends vertically to `Z=+184m` (can be flipped 180° for ventral mount!).
    Dark gunmetal twin chamfered armor monoliths, narrow center slot with cross-trusses,
    signature burnt-orange crown livery bands, glowing telemetry ribs & twin needle spires!
    """
    b = OrbitalV5Builder("orb5_twin_blade_spire_180m")

    # Heavy octagonal root coupler collar at Z=0..16m
    b.cylinder((0.0, 0.0, 6.0), 15.0, 12.0, "orb5_gunmetal_dark", segs=16, r_top=13.5)
    b.ring((0.0, 0.0, 2.0), 16.4, 12.0, 3.2, "orb5_titanium_silver", segs=16)
    b.ring((0.0, 0.0, 12.5), 14.6, 12.6, 2.2, "orb5_accent_orange", segs=16)

    # Base saddle bridge joining the two monolith blades
    b.chamfer_box((0.0, 0.0, 16.5), (30.0, 16.0, 10.0), cut=2.2, mat="orb5_slate_armor", bucket="mega")

    # TWIN MONOLITHIC ARMORED VERTICAL BLADE PYLONS (Port -X and Starboard +X, crisp slot between!)
    for sx in (-1.0, +1.0):
        # Tapered sweeping blade monolith loft from Z=16m to Z=176m
        cx_bot = sx * 9.8
        cx_top = sx * 8.4
        prof_levels = [
            (16.0,  cx_bot, 4.4, 11.2),
            (60.0,  cx_bot * 0.96, 4.1, 10.6),
            (118.0, cx_bot * 0.91, 3.7, 9.6),
            (158.0, cx_top * 1.02, 3.3, 8.6),
            (175.0, cx_top, 2.8, 7.2),
            (179.0, cx_top, 1.9, 5.2),
        ]
        rings = []
        for z, cx, hx, hy in prof_levels:
            c = min(hx * 0.36, hy * 0.22)
            pts = [
                (cx - hx + c, -hy, z), (cx + hx - c, -hy, z),
                (cx + hx, -hy + c, z), (cx + hx, +hy - c, z),
                (cx + hx - c, +hy, z), (cx - hx + c, +hy, z),
                (cx - hx, +hy - c, z), (cx - hx, -hy + c, z),
            ]
            rings.append(pts)
        b.loft_sections(rings, mat="orb5_gunmetal_dark", bucket="smooth", cap_bottom=True, cap_top=True)

        # Outer layered slate armor flank plates along the blade height
        for z_seg in (38.0, 74.0, 110.0, 142.0):
            t = z_seg / 176.0
            cx = cx_bot * (1.0 - t) + cx_top * t
            w_y = 19.6 - t * 4.5
            b.chamfer_box((cx + sx * 3.8, 0.0, z_seg), (1.8, w_y * 0.86, 26.0), cut=0.55, mat="orb5_slate_armor", bucket="shell")
            # Horizontal recessed structural seam ribs
            b.chamfer_box((cx, 0.0, z_seg + 14.0), (8.6 - t * 1.8, w_y * 1.02, 1.8), cut=0.35, mat="orb5_titanium_silver", bucket="frame")

        # SIGNATURE BURNT-ORANGE CROWN LIVERY BANDS NEAR THE BLADE TOP (exact Image 1!)
        b.chamfer_box((cx_top * 1.01, 0.0, 163.0), (6.9, 17.6, 13.5), cut=0.85, mat="orb5_accent_orange", bucket="shell")
        b.chamfer_box((cx_top * 1.00, 0.0, 171.5), (6.1, 15.6, 2.2), cut=0.55, mat="orb5_ochre_livery", bucket="frame")

        # Vertical edge lighting strips (warm/amber telemetry spine along leading & trailing edges)
        for sy in (-1.0, +1.0):
            b.tube((cx_bot, sy * 11.1, 22.0), (cx_top, sy * 8.4, 156.0), 0.24, "orb5_titanium_silver", segs=8)
            for z_lt in (42.0, 86.0, 130.0, 162.0):
                t = z_lt / 176.0
                cx = cx_bot * (1.0 - t) + cx_top * t
                yy = sy * (11.2 - t * 2.8)
                b.box((cx, yy, z_lt), (1.2, 0.35, 8.5), "orb5_emi_amber" if z_lt > 150 else "orb5_emi_warm", bucket="raw")

        # Subtle glowing cyan slit along inner facing slot wall
        b.box((cx_top - sx * 3.4, 0.0, 96.0), (0.35, 1.4, 118.0), "orb5_emi_cyan", bucket="raw")

        # Summit comm antenna needle + red aviation beacon
        b.antenna_mast((cx_top, 0.0, 178.5), (cx_top, 0.0, 198.0), r_base=0.52, r_tip=0.08, n_rings=3, add_strobe=True)

    # Cross-truss structural bridges spanning the narrow slot between the twin blades
    for z_br in (34.0, 68.0, 102.0, 136.0, 160.0):
        b.space_truss((-5.4, 0.0, z_br), (+5.4, 0.0, z_br), 4.2, 3.6, n_bays=3, chord_r=0.22, mat="orb5_titanium_silver")
        b.box((0.0, 0.0, z_br), (10.2, 2.0, 1.2), "orb5_gunmetal_dark", bucket="frame")

    return b


def build_orb5_ventral_keel_tank_spire_210m() -> OrbitalV5Builder:
    """7. Iconic Image 1 Ventral Keel + Lower Centrifuge Ring + 8 Spherical Cryo Tanks + Needle Mast.
    Mounts at `Z=0` (connects cleanly to bottom of `orb5_central_axle_hub_core` at `Z=-34m`),
    extends downward to `Z=-215m`!
    """
    b = OrbitalV5Builder("orb5_ventral_keel_tank_spire_210m")

    # Root coupler collar at Z=0..-10m
    b.cylinder((0.0, 0.0, -5.0), 13.8, 10.0, "orb5_gunmetal_dark", segs=24, r_top=14.8)
    b.ring((0.0, 0.0, -1.8), 15.6, 12.2, 2.4, "orb5_titanium_silver", segs=24)

    # Main vertical armored keel shaft (Z=-10m down to Z=-168m)
    b.cylinder((0.0, 0.0, -48.0), 5.2, 78.0, "orb5_slate_armor", segs=20)
    b.space_truss((0.0, 0.0, -10.0), (0.0, 0.0, -166.0), 9.2, 9.2, n_bays=20, chord_r=0.38, mat="orb5_gunmetal_dark")
    b.cylinder((0.0, 0.0, -126.0), 3.6, 82.0, "orb5_titanium_silver", segs=18)

    # SECONDARY SLEEK LOWER CENTRIFUGE / GYRO RING AT Z=-46m (EXACT IMAGE 1 MOTIF!)
    z_ring = -46.0
    r_in, r_out = 30.0, 38.5
    ring_prof = [
        (r_in, z_ring - 3.0), (r_in + 1.8, z_ring - 4.4), (r_out - 1.8, z_ring - 4.4), (r_out, z_ring - 2.6),
        (r_out, z_ring + 2.6), (r_out - 1.8, z_ring + 4.4), (r_in + 1.8, z_ring + 4.4), (r_in, z_ring + 3.0),
    ]
    b.sweep_arc_profile(ring_prof, 0.0, 360.0, segs=48, mat="orb5_slate_armor", bucket="smooth", cap_ends=False)
    # Glowing amber accent ring collar on inner & dorsal face (exact warm orange band seen in Image 1!)
    b.ring((0.0, 0.0, z_ring + 4.5), r_out - 2.2, r_in + 2.2, 0.7, "orb5_accent_orange", segs=48)
    b.ring((0.0, 0.0, z_ring), r_in + 0.25, r_in - 0.15, 1.4, "orb5_emi_amber", segs=48, bucket="raw")
    b.ring((0.0, 0.0, z_ring), r_out + 0.25, r_out - 0.15, 0.9, "orb5_emi_warm", segs=48, bucket="raw")

    # 4 crisp radial spoke arms linking central keel shaft to the lower ring
    for deg in (0.0, 90.0, 180.0, 270.0):
        b.push_xform(Matrix.Rotation(math.radians(deg), 4, "Z"))
        b.space_truss((4.8, 0.0, z_ring), (r_in + 0.5, 0.0, z_ring), 3.4, 3.2, n_bays=5, chord_r=0.20, mat="orb5_titanium_silver")
        b.cylinder((17.5, 0.0, z_ring), 1.25, 25.0, "orb5_teal_slate_hull", segs=12, rot=(0.0, math.pi * 0.5, 0.0))
        b.pop_xform()

    # TWIN SYMMETRICAL BANKS OF 8 METALLIC SPHERICAL CRYO PROPELLANT TANKS (EXACT IMAGE 1!)
    tank_zs = (-92.0, -110.0, -128.0, -146.0)
    tank_r = 7.4
    for iz, tz in enumerate(tank_zs):
        # Central armored manifold hub ring at each tank tier
        b.chamfer_box((0.0, 0.0, tz), (12.8, 12.8, 7.6), cut=1.6, mat="orb5_gunmetal_dark", bucket="shell")
        b.ring((0.0, 0.0, tz), 6.8, 5.2, 2.2, "orb5_accent_orange" if iz % 2 == 0 else "orb5_titanium_silver", segs=20)
        for sx in (-1.0, +1.0):
            cx = sx * 12.8
            # Primary brushed-titanium spherical cryo vessel
            b.sphere((cx, 0.0, tz), tank_r, "orb5_titanium_silver", u_segs=24, v_segs=16, bucket="smooth")
            # Equatorial geodesic armor clamp belt + gold MLI thermal cap
            b.ring((cx, 0.0, tz), tank_r + 0.45, tank_r - 0.25, 1.3, "orb5_gunmetal_dark", segs=24)
            b.ring((cx, 0.0, tz), tank_r + 0.45, tank_r - 0.25, 1.3, "orb5_gunmetal_dark", segs=24, rot=(math.pi * 0.5, 0.0, 0.0))
            b.cylinder((cx, 0.0, tz + tank_r * 0.92), 2.1, 1.2, "orb5_gold_foil", segs=14)
            b.cylinder((cx, 0.0, tz - tank_r * 0.92), 2.1, 1.2, "orb5_gold_foil", segs=14)
            # Feeder pipe + clamp strut from keel manifold into tank
            b.tube((sx * 5.2, 0.0, tz), (cx - sx * tank_r * 0.85, 0.0, tz), 1.45, "orb5_slate_armor", segs=12)
            for sz_b in (-3.2, +3.2):
                b.tube((sx * 4.8, 0.0, tz + sz_b * 1.4), (cx - sx * 2.5, 0.0, tz + sz_b * 1.8), 0.35, "orb5_gunmetal_dark", segs=8)
            # Subtle cyan pressure status beacon on outward equator
            b.box((cx + sx * (tank_r + 0.55), 0.0, tz), (0.35, 1.4, 0.55), "orb5_emi_cyan", bucket="raw")

    # Lower reactor/telemetry pod + razor-thin multi-needle deep-space antenna tip down to Z=-216m
    b.chamfer_box((0.0, 0.0, -166.0), (11.0, 11.0, 14.0), cut=1.8, mat="orb5_slate_armor", bucket="shell")
    b.ring((0.0, 0.0, -166.0), 6.2, 5.4, 1.6, "orb5_emi_amber", segs=20, bucket="raw")
    # Central main needle + 4 slender flanking dipole spires
    b.antenna_mast((0.0, 0.0, -173.0), (0.0, 0.0, -216.0), r_base=1.15, r_tip=0.10, n_rings=4, add_strobe=True)
    for deg in (45.0, 135.0, 225.0, 315.0):
        ar = math.radians(deg)
        ox, oy = math.cos(ar) * 3.8, math.sin(ar) * 3.8
        b.antenna_mast((ox, oy, -172.0), (ox * 0.55, oy * 0.55, -198.0), r_base=0.35, r_tip=0.06, n_rings=2, add_strobe=False)

    return b


def build_orb5_axial_cargo_rack_boom_180m() -> OrbitalV5Builder:
    """8. Iconic Image 2 Long Cantilevered Axial Spine Boom + Twin Open-Frame Industrial Cargo/Solar Rack Bays.
    Mounts at `X=0` on outer ring rim, extends radially along `+X` to `X=+184m`!
    Bay 1 (`X=34..92m`): weathered copper-bronze modular rack array.
    Bay 2 (`X=102..164m`): industrial ochre-yellow modular cargo/radiator rack array.
    True 360° zero-G open space-frame suspension — ZERO flat ground slab!
    """
    b = OrbitalV5Builder("orb5_axial_cargo_rack_boom_180m")
    L = 184.0

    # Heavy root ring-attachment collar bulkhead at X=0..14m
    b.chamfer_box((5.0, 0.0, 0.0), (12.0, 16.0, 14.0), cut=1.8, mat="orb5_gunmetal_dark", bucket="shell")
    b.chamfer_box((12.0, 0.0, 0.0), (4.5, 13.0, 11.5), cut=1.2, mat="orb5_accent_orange", bucket="frame")

    # Continuous sleek central armored spine truss + pressurized transit tube (X=10..184m)
    b.space_truss((12.0, 0.0, 0.0), (L - 2.0, 0.0, 0.0), 7.4, 7.4, n_bays=24, chord_r=0.36, mat="orb5_gunmetal_dark")
    b.cylinder((L * 0.5 + 4.0, 0.0, 0.0), 2.2, L - 12.0, "orb5_teal_slate_hull", segs=16, rot=(0.0, math.pi * 0.5, 0.0))

    # Periodic pressurized junction collars along the spine
    for rx in (28.0, 96.0, 170.0):
        b.chamfer_box((rx, 0.0, 0.0), (6.5, 11.4, 11.4), cut=1.4, mat="orb5_slate_armor", bucket="shell")
        for sy in (-5.8, +5.8):
            b.box((rx, sy, 0.0), (3.8, 0.3, 1.0), "orb5_emi_cyan", bucket="raw")
        for sz in (-5.8, +5.8):
            b.box((rx, 0.0, sz), (3.8, 1.0, 0.3), "orb5_emi_amber", bucket="raw")

    # TWIN MASSIVE SUSPENDED OPEN-FRAME CARGO / RADIATOR RACK BAYS (exact Image 2 copper & ochre blocks!)
    bays = [
        (34.0, 91.0,  "orb5_ochre_livery",  "orb5_gold_foil"),
        (102.0, 164.0, "orb5_copper_bronze", "orb5_slate_armor"),
    ]
    for x0, x1, panel_mat, trim_mat in bays:
        xc = 0.5 * (x0 + x1)
        blen = x1 - x0
        # Open tubular outrigger cradle hanging symmetrically to one lateral-ventral flank (-Z = -18m)
        # while maintaining full 360° open-truss back & front detailing (exact Image 2 hanging silhouette!)
        z_rack = -15.5
        # Structural space-frame gantry spine supporting the rack bay
        b.space_truss((x0, 0.0, z_rack + 7.2), (x1, 0.0, z_rack + 7.2), 6.4, 3.6, n_bays=8, chord_r=0.26, mat="orb5_titanium_silver")
        b.space_truss((x0, 0.0, z_rack - 7.8), (x1, 0.0, z_rack - 7.8), 6.4, 2.4, n_bays=8, chord_r=0.22, mat="orb5_gunmetal_dark")
        # Vertical truss pylons suspending the bay cleanly from the main axial spine
        n_pyl = 6
        for k in range(n_pyl):
            px = x0 + 2.0 + (blen - 4.0) * (k / (n_pyl - 1))
            for sy in (-3.2, +3.2):
                b.tube((px, sy, -3.4), (px, sy, z_rack - 8.2), 0.34, "orb5_gunmetal_dark", segs=8)
            b.tube((px, -3.2, -3.4), (px, +3.2, z_rack + 7.2), 0.22, "orb5_titanium_silver", segs=6)
            b.tube((px, +3.2, -3.4), (px, -3.2, z_rack + 7.2), 0.22, "orb5_titanium_silver", segs=6)

        # Modular recessed container / thermal-panel cells arrayed along the suspended rack (both sides detailed!)
        n_cells = 7
        cell_w = (blen - 5.0) / n_cells
        for ic in range(n_cells):
            cx = x0 + 2.5 + (ic + 0.5) * cell_w
            # Outer modular armored cargo/collector cassette (3D ribbed box finished on ALL 6 faces!)
            b.chamfer_box((cx, 0.0, z_rack - 0.5), (cell_w * 0.86, 5.4, 12.2), cut=0.38, mat=panel_mat, bucket="shell")
            # Cross-rib clamping bands on both +Y and -Y sides
            for sz_r in (-3.5, 0.0, +3.5):
                b.box((cx, 0.0, z_rack - 0.5 + sz_r), (cell_w * 0.90, 5.9, 0.55), trim_mat, bucket="detail")
            # Glowing status strip on lower edge
            if ic % 2 == 0:
                b.box((cx, 0.0, z_rack - 7.2), (cell_w * 0.55, 5.8, 0.35), "orb5_emi_amber", bucket="raw")

        # Dorsal counterbalance truss radiator rib above spine so silhouette reads sleekly from EVERY angle
        b.space_truss((x0 + 4.0, 0.0, +6.2), (x1 - 4.0, 0.0, +6.2), 4.2, 2.6, n_bays=6, chord_r=0.18, mat="orb5_gunmetal_dark")
        for k in range(4):
            px = x0 + 6.0 + (blen - 12.0) * (k / 3.0)
            b.box((px, 0.0, +6.4), (7.5, 3.2, 1.4), "orb5_slate_armor", bucket="frame")

    # Distal mounting socket collar at X=184m (receives `orb5_parallel_hangar_dock_wings_130m`!)
    b.ring((L - 1.2, 0.0, 0.0), 5.6, 3.6, 2.8, "orb5_titanium_silver", segs=20, rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((L - 0.2, 0.0, 0.0), 4.8, 4.0, 0.8, "orb5_emi_cyan", segs=20, rot=(0.0, math.pi * 0.5, 0.0), bucket="raw")
    return b


def build_orb5_parallel_hangar_dock_wings_130m() -> OrbitalV5Builder:
    """9. Iconic Twin Parallel Armored Zero-G Hangar-Dock Wings + Forward Landing Prongs (Images 2 & 3!).
    Mounts at `X=0` onto spine/boom tip, extends along `+X` to `X=+132m` (`Y ∈ [-36, +36]`, `Z ∈ [-15, +15]`).
    True 360° tapered aerospace hulls top AND bottom — ZERO flat ground slabs!
    """
    b = OrbitalV5Builder("orb5_parallel_hangar_dock_wings_130m")

    # Root coupler + central armored spine girder running cleanly between the twin wings
    b.chamfer_box((4.0, 0.0, 0.0), (10.0, 14.0, 12.0), cut=1.6, mat="orb5_gunmetal_dark", bucket="shell")
    b.space_truss((8.0, 0.0, 0.0), (112.0, 0.0, 0.0), 7.6, 7.6, n_bays=14, chord_r=0.38, mat="orb5_gunmetal_dark")
    b.cylinder((58.0, 0.0, 0.0), 2.6, 102.0, "orb5_teal_slate_hull", segs=18, rot=(0.0, math.pi * 0.5, 0.0))

    # Heavy lateral cross-bridge trusses linking central spine to Port (-Y) & Starboard (+Y) hangar wings
    for rx in (32.0, 62.0, 88.0):
        b.space_truss((rx, -25.0, 0.0), (rx, +25.0, 0.0), 5.6, 5.6, n_bays=8, chord_r=0.32, mat="orb5_titanium_silver")
        b.chamfer_box((rx, 0.0, 0.0), (6.4, 52.0, 4.6), cut=0.75, mat="orb5_slate_armor", bucket="frame")

    # TWIN MASSIVE PARALLEL CHAMFERED ZERO-G HANGAR-DOCK WINGS (Port -Y & Starboard +Y!)
    for sy in (-1.0, +1.0):
        wy = sy * 27.5
        # Sculpted tapered hull loft (finished identically dorsal +Z AND ventral -Z!)
        hull_secs = [
            (18.0,  7.2, 6.2),
            (28.0, 11.4, 10.6),
            (54.0, 12.2, 11.8),
            (84.0, 11.6, 10.8),
            (102.0, 8.6, 7.6),
            (110.0, 5.2, 4.4),
        ]
        rings = []
        for rx, hy, hz in hull_secs:
            c = min(hy * 0.34, hz * 0.34)
            rings.append([
                (rx, wy - hy + c, -hz), (rx, wy + hy - c, -hz),
                (rx, wy + hy, -hz + c), (rx, wy + hy, +hz - c),
                (rx, wy + hy - c, +hz), (rx, wy - hy + c, +hz),
                (rx, wy - hy, +hz - c), (rx, wy - hy, -hz + c),
            ])
        b.loft_sections(rings, mat="orb5_teal_slate_hull", bucket="smooth", cap_bottom=True, cap_top=True)

        # Dorsal & ventral raised armored hangar roof-spines + burnt-orange livery stripes
        for sz in (-1.0, +1.0):
            b.chamfer_box((58.0, wy, sz * 11.4), (54.0, 13.5, 2.8), cut=0.75, mat="orb5_slate_armor", bucket="shell")
            b.chamfer_box((58.0, wy, sz * 13.1), (42.0, 7.4, 1.4), cut=0.45, mat="orb5_gunmetal_dark", bucket="frame")
            b.box((42.0, wy, sz * 12.9), (14.0, 14.0, 0.55), "orb5_accent_orange", bucket="detail")
            b.box((76.0, wy, sz * 12.9), (10.0, 14.0, 0.55), "orb5_ochre_livery", bucket="detail")
            # Approach guidance chase beacons on dorsal & ventral hull edges
            for k in range(5):
                bx = 34.0 + k * 14.0
                b.box((bx, wy + sy * 8.2, sz * 10.2), (2.2, 0.8, 0.6), "orb5_emi_cyan", bucket="raw")

        # Recessed Ship Hangar Bay Entry Mouth on the outer lateral flank (`wy + sy * 11.8`)
        b.chamfer_box((58.0, wy + sy * 11.2, 0.0), (42.0, 3.6, 12.2), cut=1.2, mat="orb5_gunmetal_dark", bucket="shell")
        b.box((58.0, wy + sy * 12.4, 0.0), (34.0, 2.2, 7.8), "orb5_dark_recess", bucket="raw")
        # Illuminated amber landing deck threshold + cyan ceiling guidance strip inside the mouth
        b.box((58.0, wy + sy * 12.9, -4.1), (35.0, 1.2, 0.55), "orb5_emi_amber", bucket="raw")
        b.box((58.0, wy + sy * 12.9, +4.1), (35.0, 1.2, 0.55), "orb5_emi_cyan", bucket="raw")
        # Warm control-tower observation window slit above & below the hangar mouth
        for sz in (-6.8, +6.8):
            b.box((58.0, wy + sy * 12.1, sz), (24.0, 0.4, 1.1), "orb5_obsidian_shutter", bucket="raw")
            b.box((58.0, wy + sy * 12.32, sz), (18.0, 0.18, 0.36), "orb5_emi_warm", bucket="raw")

        # Sweeping forward landing-approach guide prongs extending ahead to X=+132m (exact Image 3!)
        for sz_p in (-3.2, +3.2):
            b.chamfer_box((116.0, wy, sz_p), (18.0, 4.2, 2.2), cut=0.35, mat="orb5_gunmetal_dark", bucket="frame")
            b.box((122.0, wy, sz_p), (7.5, 0.65, 0.45), "orb5_emi_amber", bucket="raw")
        b.antenna_mast((124.0, wy, 0.0), (138.0, wy, 0.0), r_base=0.45, r_tip=0.08, n_rings=2, add_strobe=True)

    # Distal central command sensor needle projecting ahead of central spine
    b.chamfer_box((114.0, 0.0, 0.0), (10.0, 8.8, 8.8), cut=1.2, mat="orb5_slate_armor", bucket="shell")
    b.antenna_mast((119.0, 0.0, 0.0), (144.0, 0.0, 0.0), r_base=0.62, r_tip=0.09, n_rings=3, add_strobe=True)
    return b


def build_orb5_outrigger_dock_arm_120m() -> OrbitalV5Builder:
    """10. Iconic Needle-Thin Radial Outrigger Boom + Mid-Arm Octagonal Docking Pod + Needle Spire!
    Seen radiating symmetrically/cardinally from the outer ring in ALL 3 reference images!
    Mounts at `X=0` on outer ring rim, extends radially along `+X` to `X=+124m`.
    """
    b = OrbitalV5Builder("orb5_outrigger_dock_arm_120m")

    # Root armored mounting socket collar at X=0..8m
    b.chamfer_box((3.2, 0.0, 0.0), (7.0, 10.5, 9.5), cut=1.2, mat="orb5_gunmetal_dark", bucket="shell")
    b.chamfer_box((7.2, 0.0, 0.0), (2.4, 8.8, 8.2), cut=0.9, mat="orb5_accent_orange", bucket="frame")

    # Sleek slender space-frame outrigger boom (X=8..62m) with dual coolant pipes
    b.space_truss((8.0, 0.0, 0.0), (62.0, 0.0, 0.0), 4.4, 4.4, n_bays=15, chord_r=0.22, mat="orb5_gunmetal_dark")
    b.cylinder((35.0, 0.0, 0.0), 1.35, 54.0, "orb5_titanium_silver", segs=16, rot=(0.0, math.pi * 0.5, 0.0))
    for sy in (-2.2, +2.2):
        b.tube((8.5, sy, 0.0), (61.0, sy, 0.0), 0.22, "orb5_gold_foil", segs=8)

    # Periodic beacon ring collars along the slim boom
    for rx in (16.0, 26.0, 36.0, 46.0, 56.0):
        b.ring((rx, 0.0, 0.0), 3.1, 2.2, 1.4, "orb5_slate_armor", segs=18, rot=(0.0, math.pi * 0.5, 0.0))
        b.box((rx, 0.0, +3.2), (1.0, 1.0, 0.35), "orb5_emi_cyan", bucket="raw")
        b.box((rx, 0.0, -3.2), (1.0, 1.0, 0.35), "orb5_emi_cyan", bucket="raw")

    # MID-ARM COMPACT OCTAGONAL OUTPOST / DOCKING POD AT X=70m (finished 360° dorsal+ventral!)
    px = 70.0
    b.chamfer_box((px, 0.0, 0.0), (19.0, 21.0, 11.2), cut=4.2, mat="orb5_teal_slate_hull", bucket="shell")
    b.chamfer_box((px, 0.0, 0.0), (15.5, 17.5, 14.8), cut=3.4, mat="orb5_slate_armor", bucket="shell")

    # Dorsal & ventral octagonal docking collar hatches + comms cupolas + bolt rings + sensor blisters
    for sz in (-1.0, +1.0):
        b.cylinder((px, 0.0, sz * 8.2), 5.6, 2.2, "orb5_gunmetal_dark", segs=20, r_top=4.6 if sz > 0 else 5.6)
        b.ring((px, 0.0, sz * 9.3), 4.8, 3.6, 0.8, "orb5_accent_orange", segs=20)
        b.ring((px, 0.0, sz * 9.8), 4.0, 3.4, 0.45, "orb5_emi_amber", segs=20, bucket="raw")
        for ib in range(12):
            ba = 2.0 * math.pi * ib / 12
            b.cylinder((px + math.cos(ba) * 6.8, math.sin(ba) * 6.8, sz * 7.6), 0.32, 0.8, "orb5_titanium_silver", segs=8)
        for sx_r in (-6.8, +6.8):
            b.chamfer_box((px + sx_r, 0.0, sz * 6.4), (2.4, 8.2, 1.8), cut=0.25, mat="orb5_gunmetal_dark", bucket="frame")

    # Port & starboard compact ship docking arms / umbilical collars on the pod
    for sy in (-1.0, +1.0):
        b.chamfer_box((px, sy * 11.4, 0.0), (8.4, 3.2, 6.4), cut=0.8, mat="orb5_gunmetal_dark", bucket="frame")
        b.ring((px, sy * 13.0, 0.0), 2.8, 2.0, 1.4, "orb5_titanium_silver", segs=20, rot=(math.pi * 0.5, 0.0, 0.0))
        b.box((px, sy * 13.7, 0.0), (3.8, 0.25, 0.55), "orb5_emi_magenta", bucket="raw")
        # Warm viewport window slits
        b.box((px, sy * 10.6, +3.6), (9.0, 0.28, 0.8), "orb5_emi_warm", bucket="raw")
        b.box((px, sy * 10.6, -3.6), (9.0, 0.28, 0.8), "orb5_emi_warm", bucket="raw")

    # Distal slender outrigger truss + razor-thin telemetry needle extending out to X=+128m
    b.space_truss((79.0, 0.0, 0.0), (102.0, 0.0, 0.0), 3.0, 3.0, n_bays=8, chord_r=0.16, mat="orb5_gunmetal_dark")
    b.antenna_mast((102.0, 0.0, 0.0), (128.0, 0.0, 0.0), r_base=0.46, r_tip=0.06, n_rings=4, add_strobe=True)
    # Cross-wing sensor fins near the distal truss collar
    for sy in (-1.0, +1.0):
        b.tube((94.0, 0.0, 0.0), (94.0, sy * 9.5, 0.0), 0.16, "orb5_titanium_silver", segs=8)
        b.sphere((94.0, sy * 9.6, 0.0), 0.36, "orb5_emi_red", u_segs=8, v_segs=6, bucket="raw")
    return b


# ===========================================================================
# 5. Canonical V5 Exterior Module Registry & Export Driver
# ===========================================================================
ORB5_MODULES: list[dict[str, Any]] = [
    {
        "id": "orb5_ring_arc_heavy_90deg",
        "category": "Armored Ring Sector",
        "builder": build_orb5_ring_arc_heavy_90deg,
        "socket_origin": "ring_center_z0",
        "description": "90-degree wide beveled true-360° armored orbital ring sector (R=72..116m, H=24m) with terraced dorsal+ventral hull armor, recessed ship hangar apertures, burnt-orange livery & perimeter docking beacons",
    },
    {
        "id": "orb5_ring_endcap_bulkhead",
        "category": "C-Ring Bulkhead Cap",
        "builder": build_orb5_ring_endcap_bulkhead,
        "socket_origin": "ring_arc_end_z0",
        "description": "Armored true-360° C-ring open-mouth endcap bulkhead sealing 270-degree crescent rings with recessed airlock portal & twin forward guide prongs",
    },
    {
        "id": "orb5_ring_thruster_nacelle_pod",
        "category": "Outer-Rim Nacelle Pod",
        "builder": build_orb5_ring_thruster_nacelle_pod,
        "socket_origin": "outer_rim_root_x0",
        "description": "Protruding radial outer-rim thruster & docking nacelle pod for Image 2 multi-pod arc arrays, finished symmetrically top & bottom",
    },
    {
        "id": "orb5_central_axle_hub_core",
        "category": "Central Hub Axle",
        "builder": build_orb5_central_axle_hub_core,
        "socket_origin": "hub_center_z0",
        "description": "Cylindrical central orbital hub & 4-way radial spoke receiver axle with dorsal & ventral spire couplers at Z=±34m",
    },
    {
        "id": "orb5_radial_spoke_truss_72m",
        "category": "Radial Spoke Truss",
        "builder": build_orb5_radial_spoke_truss_72m,
        "socket_origin": "hub_collar_x0",
        "description": "Sleek open space-frame radial spoke truss + pressurized central transit tube spanning cleanly from central hub to ring inner wall",
    },
    {
        "id": "orb5_twin_blade_spire_180m",
        "category": "Twin Blade Pylons",
        "builder": build_orb5_twin_blade_spire_180m,
        "socket_origin": "spire_base_z0",
        "description": "Iconic 180m twin monolithic vertical blade pylons separated by cross-trussed slot with burnt-orange crown livery & twin summit comm needles (dorsal or ventral mount)",
    },
    {
        "id": "orb5_ventral_keel_tank_spire_210m",
        "category": "Ventral Keel & Tank Spire",
        "builder": build_orb5_ventral_keel_tank_spire_210m,
        "socket_origin": "keel_top_z0",
        "description": "215m ventral keel shaft with secondary lower centrifuge ring, 8 spherical titanium cryogenic propellant tanks in truss cages & deep-space telemetry needle",
    },
    {
        "id": "orb5_axial_cargo_rack_boom_180m",
        "category": "Axial Cargo Rack Boom",
        "builder": build_orb5_axial_cargo_rack_boom_180m,
        "socket_origin": "boom_root_x0",
        "description": "184m cantilevered axial spine boom with twin open-frame zero-G copper-bronze & ochre-yellow modular industrial cargo/radiator rack bays",
    },
    {
        "id": "orb5_parallel_hangar_dock_wings_130m",
        "category": "Parallel Hangar Wings",
        "builder": build_orb5_parallel_hangar_dock_wings_130m,
        "socket_origin": "spine_root_x0",
        "description": "132m twin parallel chamfered true-360° zero-G armored hangar-dock wings flanking a central spine with illuminated ship hangar mouths & forward landing prongs",
    },
    {
        "id": "orb5_outrigger_dock_arm_120m",
        "category": "Outrigger Dock Arm",
        "builder": build_orb5_outrigger_dock_arm_120m,
        "socket_origin": "arm_root_x0",
        "description": "128m needle-thin radial outrigger truss boom with mid-arm compact octagonal docking/sensor pod & tapering deep-space telemetry needle tip",
    },
]


def export_all_orb5(out_dir: str = ORB5_OUT_DIR, only_ids: set[str] | None = None) -> dict[str, Any]:
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    records: list[dict[str, Any]] = []
    total_tris = 0

    for idx, entry in enumerate(ORB5_MODULES, 1):
        mid = entry["id"]
        if only_ids is not None and mid not in only_ids:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mats = build_orb5_materials()
        b = entry["builder"]()
        obj, meta = b.finalize(mats, ground_snap=False)
        glb_path = os.path.join(out_dir, f"{mid}.glb")
        export_glb(obj, glb_path)
        total_tris += meta["tris"]
        rec = {
            "index": idx,
            "id": mid,
            "category": entry["category"],
            "tier_band": "hero",
            "zero_g_360": True,
            "socket_origin": entry["socket_origin"],
            "description": entry["description"],
            "glb": f"{mid}.glb",
            **meta,
        }
        records.append(rec)
        print(
            f"[orb5] {idx:02d}/{len(ORB5_MODULES)} {mid:38s} | "
            f"{meta['tris']:7,d} tris | size={meta['size_m']} | mats={len(meta['materials'])}"
        )

    manifest = {
        "library": "SpaceGame_Orbital_Station_True360_ZeroG_Kit_v5",
        "version": "5.0",
        "module_count": len(records),
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(records)), 1),
        "build_time_s": round(time.time() - t0, 2),
        "excluded_groundbase_v4_ids": [
            "orb4_intermodal_container_gantry_60m",
            "orb4_pressurized_galleria_concourse_48m",
            "orb4_capital_hangar_bay_64m",
        ],
        "modules": records,
    }
    mf_path = os.path.join(out_dir, "orbital_v5_kit_manifest.json")
    with open(mf_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[orb5] Exported {len(records)} true-360° modules ({total_tris:,d} tris) in {manifest['build_time_s']}s -> {mf_path}")
    return manifest


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    only = set(argv) if argv else None
    export_all_orb5(only_ids=only)
