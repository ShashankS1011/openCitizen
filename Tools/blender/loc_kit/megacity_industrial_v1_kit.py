"""SpaceGame Corporate Foundry Megacity v1 — Lorville / Hurston x Blade Runner Brutalist Metropolis (`megacity_industrial_v1_kit.py`).

Our SECOND cohesive megacity architectural civilization (complementing New Babbage `megacity_v6`),
enforcing ALL FIVE Permanent Manmade Design Laws (`Docs/MODULAR_GRAMMAR.md`):
  1. ZERO Bare / Flat Slabs — 100% Full Scanned PBR Texturing Everywhere:
     World-space dual-scale triplanar CC0 scanned PBR maps (`concrete_brutalist`, `brushed_titanium`,
     `painted_steel`, `corrugated_rust`, `asphalt_pad`) with high-frequency normal/height bump
     (`0.68-1.05`), world-aligned architectural panel seam grids, AO crevice grime, subtle downward
     acid-smog weathering streaks, and industrial foundry soot/ochre dust on upward ledges (ZERO snow,
     ZERO `dark_metal` diamond-plate tread!).
  2. ONE Cohesive Corporate-Foundry Civilization Language:
     Heavy battered charcoal concrete, forged obsidian gunmetal, oxidized bronze-titanium carapaces,
     weathered corrugated rust ducting, dark bronze-smoked curtain glazing, and warm molten-amber /
     burnt-orange architectural light canyons across every scale.
  3. Unified Purpose-Scaled Megastructures (ZERO Awkward Duplicates or Side-by-Side Stitching):
     - ONE iconic 460 m battered Obsidian & Bronze Corporate Mega-Pyramid (`indc_cbd_megapyramid_460m`)
     - 5 distinct corporate/foundry skyline & civic monoliths (split foundry tower, twin-cowl exhaust
       spire, canted bronze-hood wing, unified 110 m double-wide customs hall, stepped workers' block)
     - Heavy chamfered-portal freight/maglev viaduct & colossal slag-harbor perimeter seawall
     - ONE unified 180 m multi-pad Heavy Spaceport Trench Deck (`indc_unified_spaceport_trench_180m`)
       with 3 integrated octagonal `PAD 01` freighter decks (ZERO helicopter 'H'!)
     - ONE soaring 44 m x 24 m x 22 m navigable Brutalist Corporate Transit Hall Interior
       (`indc_brutalist_transit_hall_interior_44m`) with inclined concrete/bronze mega-ribs, steel
       mezzanines, `PRT-03`/`LOG-09`/`REF-15` monoliths, and crystal-clear slanted panoramic glazing!

Exports 10 purpose-sculpted `.glb` modules + `megacity_industrial_v1_manifest.json` into
`SourceAssets/generated/loc_kit/megacity_industrial_v1/`.

NEVER run locally on Mac — execute via `Tools/cloud_gpu.py blender` on live NVIDIA L4 GPU!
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
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import tier3_detail_lib as t3  # noqa: E402

try:
    import bmesh  # noqa: E402
    import bpy  # noqa: E402
    from mathutils import Euler, Matrix, Vector  # noqa: E402

    from loc_kit import micro_kit as mk  # noqa: E402
    from loc_kit import pbr_materials as pbr  # noqa: E402
    from loc_kit.geom import PROJECT, export_glb  # noqa: E402
    _HAS_BPY = True
except ImportError:
    bmesh = None  # type: ignore[assignment]
    bpy = None  # type: ignore[assignment]
    Euler = t3.Euler  # type: ignore[assignment]
    Matrix = t3.Matrix  # type: ignore[assignment]
    Vector = t3.Vector  # type: ignore[assignment]
    mk = None  # type: ignore[assignment]
    pbr = None  # type: ignore[assignment]
    PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(_THIS_DIR)))
    export_glb = None  # type: ignore[assignment]
    _HAS_BPY = False

INDC_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "megacity_industrial_v1")

# ---------------------------------------------------------------------------
# Monumental Bevel Buckets & Canonical Material Slots
# (Distinct datablocks per slot so Blender 5.2.1 join() never shifts indices!)
# ---------------------------------------------------------------------------
INDC_BUCKETS: dict[str, tuple[float, int, float]] = {
    "mega":   (0.42, 3, 26.0),  # Colossal battered monoliths, mega-pyramid flanks, seawalls, piers
    "heavy":  (0.14, 3, 26.0),  # Tier-3 heavy industrial chassis, manifolds, blast collars
    "shell":  (0.18, 3, 25.0),  # Corporate armor carapaces, blast hoods, rib portals, bulkheads
    "plate":  (0.055, 2, 26.0), # Tier-3 bolted armor plates, door leaves, patch plates
    "frame":  (0.065, 2, 26.0), # Recessed seam channels, mullions, mezzanine beams, blast collars
    "mech":   (0.028, 2, 30.0), # Tier-3 valves, brackets, hinges, gussets, hydraulic collars
    "detail": (0.024, 2, 30.0), # Fine louvers, heat-sink fins, catwalk handrails, gantry hardware
    "fine":   (0.010, 1, 32.0), # Tier-3 keypads, bolt heads, small grates, trim fasteners
    "smooth": (0.0,  0, 58.0),  # Cylindrical pipes, silos, scrubbers, cables, turbine cowls
    "raw":    (0.0,  0, 32.0),  # Opaque recessed windows, emissive canyons, pad decks
}

INDC_SLOTS: list[str] = [
    "indc_concrete_charcoal",   # Heavy dark charcoal board-formed brutalist concrete (mega monoliths)
    "indc_concrete_weathered",  # Mid-charcoal weathered industrial concrete (colonnades, viaducts, terraces)
    "indc_concrete_dark",       # Deep soot-stained slag-harbor concrete (foundations, seawalls, trenches)
    "indc_obsidian_armor",      # Forged dark obsidian-gunmetal corporate carapace (pyramids, blast hoods)
    "indc_bronze_titanium",     # Signature Hurston oxidized dark bronze-titanium ribs, crowns & frames
    "indc_ochre_steel",         # Weathered burnt-ochre / copper-bronze industrial trim & crane gantries
    "indc_gunmetal_mech",       # Heavy structural steel trusses, louvers, mullions & exhaust ducts
    "indc_corrugated_rust",     # Real scanned corrugated rusted iron (baffles, shutters, flue shrouds)
    "indc_dark_basalt_floor",   # Honed dark basalt terrazzo concourse floor (transit hall reflections!)
    "indc_glass_curtain",       # Legacy slot name (remapped to opaque `indc_curtain_window_dark` on export!)
    "indc_glass_panoramic",     # Legacy slot name (never emitted; remapped to opaque dark recess!)
    "indc_curtain_window_dark", # Opaque Nanite-safe smoked-bronze recessed window bay (`MI_PBR_DarkRecess`)
    "indc_dark_recess",         # Deep soot-black structural shadow cavity (`MI_PBR_DarkRecess`)
    "indc_hazard_yellow",       # Industrial foundry safety-hazard striping (`MI_PBR_HazardYellow`)
    "indc_pad_deck",            # Real asphalt + sci-fi octagonal PAD 01 reticle (ZERO helicopter 'H'!)
    "indc_emi_amber",           # Signature Lorville molten-amber architectural light canyon glow
    "indc_emi_molten",          # Deep furnace-orange foundry exhaust / incinerator core glow
    "indc_emi_sodium",          # Warm sodium-gold interior transit / promenade architectural lighting
    "indc_emi_beacon",          # Crisp aviation crimson spire beacon
    "indc_ui_screen",           # Real 2K ui_screens_atlas.png (PRT-03, LOG-09, REF-15, GRD-13)
    "indc_signage_plate",       # Real 2K scifi_signage_atlas.png (HANGAR BAY 01, SECTOR 07, etc.)
]
INDC_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(INDC_SLOTS)}

# Legacy translucent slot -> opaque Nanite-safe slot guard
INDC_OPAQUE_SLOT_REMAP: dict[str, str] = {
    "indc_glass_curtain": "indc_curtain_window_dark",
    "indc_glass_panoramic": "indc_dark_recess",
}

# Gritty Corporate-Foundry Tier-3 Hardware Palettes (100% opaque UE 5.8 mapped slots!)
INDC_T3_PALETTE: dict[str, str] = {
    "hull": "indc_concrete_charcoal",
    "shell": "indc_concrete_charcoal",
    "shell_alt": "indc_concrete_weathered",
    "concrete": "indc_concrete_weathered",
    "frame": "indc_obsidian_armor",
    "gunmetal": "indc_gunmetal_mech",
    "chrome": "indc_bronze_titanium",
    "brass": "indc_ochre_steel",
    "copper": "indc_ochre_steel",
    "trim": "indc_bronze_titanium",
    "mech": "indc_gunmetal_mech",
    "grate": "indc_gunmetal_mech",
    "ceramic": "indc_concrete_weathered",
    "wood": "indc_concrete_weathered",
    "fabric": "indc_concrete_weathered",
    "accent": "indc_ochre_steel",
    "accent_red": "indc_corrugated_rust",
    "dark": "indc_dark_recess",
    "recess": "indc_dark_recess",
    "rust": "indc_corrugated_rust",
    "corrugated": "indc_corrugated_rust",
    "hazard": "indc_hazard_yellow",
    "rubber": "indc_concrete_dark",
    "cushion": "indc_concrete_weathered",
    "emissive": "indc_emi_amber",
    "emi_amber": "indc_emi_amber",
    "emi_cyan": "indc_emi_sodium",
    "emi_green": "indc_emi_amber",
    "emi_red": "indc_emi_beacon",
    "emissive_amber": "indc_emi_amber",
    "emissive_warm": "indc_emi_sodium",
    "emissive_red": "indc_emi_beacon",
    "emissive_molten": "indc_emi_molten",
    "ui": "indc_ui_screen",
    "signage": "indc_signage_plate",
}

INDC_T3_WORKING_PALETTE: dict[str, str] = {
    **INDC_T3_PALETTE,
    "hull": "indc_concrete_dark",
    "shell": "indc_concrete_dark",
    "frame": "indc_gunmetal_mech",
    "trim": "indc_ochre_steel",
    "chrome": "indc_ochre_steel",
    "accent": "indc_corrugated_rust",
    "emissive": "indc_emi_sodium",
    "emi_amber": "indc_emi_sodium",
}


# ---------------------------------------------------------------------------
# World-Aligned Dual-Scale Scanned PBR Corporate-Foundry Shaders
# ZERO bare smooth slabs! ZERO `dark_metal` (diamond-plate)!
# ---------------------------------------------------------------------------
def _make_foundry_pbr_material(
    name: str,
    base_id: str,
    *,
    tint: tuple[float, float, float],
    metallic: float = 0.08,
    rough_lo: float = 0.36,
    rough_hi: float = 0.86,
    rough_bias: float = 0.0,
    macro_scale: float = 0.085,
    detail_scale: float = 0.30,
    detail_blend: float = 0.44,
    bump_strength: float = 0.82,
    panel_scale: float = 0.13,
    panel_seam_strength: float = 0.58,
    panel_var: float = 0.085,
    streak_amount: float = 0.34,
    dust_amount: float = 0.24,
    grime_amount: float = 0.42,
    edge_wear: float = 0.30,
    wet_bias: float = 0.0,
    is_metal: bool = False,
) -> bpy.types.Material:
    """World-space dual-scale box-projected CC0 scanned PBR corporate-foundry material:
      1. Dual-scale scanned albedo + AO + roughness + height bump (0.68-1.05 crisp relief).
      2. World-aligned architectural cladding/formwork panel seam grid + per-panel tonal breakup.
      3. Acid-smog vertical rain/soot weathering streaks + AO crevice grime + subtle edge wear.
      4. Warm industrial foundry ochre/soot dust settling organically on upward ledges.
    """
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mats = pbr.list_available_materials()
    spec = mats[base_id]
    maps = spec.get("maps", {})

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (*tint, 1.0)
    mat.metallic = metallic
    mat.roughness = 0.5 * (rough_lo + rough_hi)

    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1860, 120)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1540, 120)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.48 if is_metal else 0.42)
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1660, -120)

    # Dual-scale world-aligned mapping (macro breaks up 460m faces; detail stays crisp at 3m!)
    mp_macro = nt.nodes.new("ShaderNodeMapping")
    mp_macro.location = (-1360, 320)
    mp_macro.inputs["Scale"].default_value = (macro_scale, macro_scale, macro_scale)
    nt.links.new(geom.outputs["Position"], mp_macro.inputs["Vector"])

    mp_detail = nt.nodes.new("ShaderNodeMapping")
    mp_detail.location = (-1360, -20)
    mp_detail.inputs["Scale"].default_value = (detail_scale, detail_scale, detail_scale)
    nt.links.new(geom.outputs["Position"], mp_detail.inputs["Vector"])

    def _box_tex(slot_key: str, cs: str, vec_out, loc):
        rel = maps.get(slot_key)
        if not rel:
            return None
        path = pbr.PBR_LIB_DIR / rel
        if not path.exists():
            return None
        n = nt.nodes.new("ShaderNodeTexImage")
        n.location = loc
        n.image = pbr._load_image_cached(path, colorspace=cs)
        n.projection = "BOX"
        n.projection_blend = 0.22
        nt.links.new(vec_out, n.inputs["Vector"])
        return n

    col_m = _box_tex("col", "sRGB", mp_macro.outputs["Vector"], (-1060, 560))
    col_d = _box_tex("col", "sRGB", mp_detail.outputs["Vector"], (-1060, 260))
    ao_m = _box_tex("ao", "Non-Color", mp_macro.outputs["Vector"], (-1060, -20))
    rough_m = _box_tex("rough", "Non-Color", mp_macro.outputs["Vector"], (-1060, -280))
    rough_d = _box_tex("rough", "Non-Color", mp_detail.outputs["Vector"], (-1060, -540))
    disp_m = _box_tex("disp", "Non-Color", mp_macro.outputs["Vector"], (-1060, -800))
    disp_d = _box_tex("disp", "Non-Color", mp_detail.outputs["Vector"], (-1060, -1060))

    # --- 1. Dual-Scale Albedo + Contrast Boost + Tint + AO ---
    if col_m is not None and col_d is not None:
        col_sock = pbr._mix_rgba(nt, "MIX", detail_blend, col_m.outputs["Color"], col_d.outputs["Color"], loc=(-760, 480))
    elif col_m is not None:
        col_sock = col_m.outputs["Color"]
    else:
        col_sock = tint

    bc = nt.nodes.new("ShaderNodeBrightContrast")
    bc.location = (-580, 480)
    bc.inputs["Bright"].default_value = 0.01 if not is_metal else 0.02
    bc.inputs["Contrast"].default_value = 0.34 if base_id == "concrete_brutalist" else 0.24
    nt.links.new(col_sock, bc.inputs["Color"])
    col_sock = bc.outputs["Color"]

    if base_id == "concrete_brutalist":
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.location = (-420, 480)
        hsv.inputs["Saturation"].default_value = 0.36
        hsv.inputs["Value"].default_value = 1.15
        nt.links.new(col_sock, hsv.inputs["Color"])
        col_sock = hsv.outputs["Color"]
    elif base_id == "brushed_titanium":
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.location = (-420, 480)
        hsv.inputs["Saturation"].default_value = 0.28
        hsv.inputs["Value"].default_value = 2.20
        nt.links.new(col_sock, hsv.inputs["Color"])
        col_sock = hsv.outputs["Color"]
    elif base_id == "painted_steel":
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.location = (-420, 480)
        hsv.inputs["Saturation"].default_value = 0.42
        hsv.inputs["Value"].default_value = 1.55
        nt.links.new(col_sock, hsv.inputs["Color"])
        col_sock = hsv.outputs["Color"]

    col_sock = pbr._mix_rgba(nt, "MULTIPLY", 1.0, col_sock, tint, loc=(-240, 480))
    if ao_m is not None:
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.65, col_sock, ao_m.outputs["Color"], loc=(-80, 480))

    # Macro world weathering blotches (breaks up 460m brutalist monolith faces!)
    n_blotch = nt.nodes.new("ShaderNodeTexNoise")
    n_blotch.location = (-740, 780)
    n_blotch.inputs["Scale"].default_value = 0.032
    n_blotch.inputs["Detail"].default_value = 6.0
    n_blotch.inputs["Roughness"].default_value = 0.66
    nt.links.new(geom.outputs["Position"], n_blotch.inputs["Vector"])

    blotch_col = pbr._mix_rgba(
        nt, "MIX", n_blotch.outputs["Fac"],
        (0.72, 0.70, 0.68), (1.18, 1.14, 1.10),
        loc=(-480, 780), clamp_result=False,
    )
    col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.86, col_sock, blotch_col, loc=(80, 480))

    # --- 2. World-Aligned Architectural Cladding / Concrete Formwork Panel Seam Grid ---
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-1320, -1340)
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-1320, -1560)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    comb_xz = nt.nodes.new("ShaderNodeCombineXYZ")
    comb_xz.location = (-1080, -1260)
    nt.links.new(sep_p.outputs["X"], comb_xz.inputs["X"])
    nt.links.new(sep_p.outputs["Z"], comb_xz.inputs["Y"])

    comb_yz = nt.nodes.new("ShaderNodeCombineXYZ")
    comb_yz.location = (-1080, -1420)
    nt.links.new(sep_p.outputs["Y"], comb_yz.inputs["X"])
    nt.links.new(sep_p.outputs["Z"], comb_yz.inputs["Y"])

    comb_xy = nt.nodes.new("ShaderNodeCombineXYZ")
    comb_xy.location = (-1080, -1580)
    nt.links.new(sep_p.outputs["X"], comb_xy.inputs["X"])
    nt.links.new(sep_p.outputs["Y"], comb_xy.inputs["Y"])

    def _make_panel_brick(vec_sock, loc):
        br = nt.nodes.new("ShaderNodeTexBrick")
        br.location = loc
        br.offset = 0.5
        br.offset_frequency = 2
        br.squash = 1.0
        br.inputs["Scale"].default_value = panel_scale
        br.inputs["Brick Width"].default_value = 1.75
        br.inputs["Row Height"].default_value = 0.82
        br.inputs["Mortar Size"].default_value = 0.011
        br.inputs["Mortar Smooth"].default_value = 0.14
        br.inputs["Color1"].default_value = (1.0 - panel_var, 1.0 - panel_var * 0.95, 1.0 - panel_var * 0.85, 1.0)
        br.inputs["Color2"].default_value = (1.0 + panel_var * 0.72, 1.0 + panel_var * 0.68, 1.0 + panel_var * 0.62, 1.0)
        br.inputs["Mortar"].default_value = (0.34, 0.33, 0.32, 1.0)
        nt.links.new(vec_sock, br.inputs["Vector"])
        return br

    br_xz = _make_panel_brick(comb_xz.outputs["Vector"], (-840, -1260))
    br_yz = _make_panel_brick(comb_yz.outputs["Vector"], (-840, -1480))
    br_xy = _make_panel_brick(comb_xy.outputs["Vector"], (-840, -1700))

    abs_nx = pbr._math(nt, "ABSOLUTE", sep_n.outputs["X"], loc=(-1060, -1760))
    abs_ny = pbr._math(nt, "ABSOLUTE", sep_n.outputs["Y"], loc=(-1060, -1880))
    abs_nz = pbr._math(nt, "ABSOLUTE", sep_n.outputs["Z"], loc=(-1060, -2000))

    w_x_vs_y = pbr._map_range(nt, pbr._math(nt, "SUBTRACT", abs_nx, abs_ny, loc=(-880, -1820)), -0.18, 0.18, 0.0, 1.0, loc=(-700, -1820), interp="SMOOTHSTEP")
    w_top = pbr._map_range(nt, abs_nz, 0.52, 0.78, 0.0, 1.0, loc=(-700, -1980), interp="SMOOTHSTEP")

    wall_col = pbr._mix_rgba(nt, "MIX", w_x_vs_y, br_xz.outputs["Color"], br_yz.outputs["Color"], loc=(-500, -1340), clamp_result=False)
    panel_col = pbr._mix_rgba(nt, "MIX", w_top, wall_col, br_xy.outputs["Color"], loc=(-320, -1440), clamp_result=False)

    wall_seam = pbr._mix_float(nt, w_x_vs_y, br_xz.outputs["Fac"], br_yz.outputs["Fac"], loc=(-500, -1560))
    panel_seam = pbr._mix_float(nt, w_top, wall_seam, br_xy.outputs["Fac"], loc=(-320, -1640))

    if panel_seam_strength > 1e-3:
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", min(1.0, panel_seam_strength * 1.18), col_sock, panel_col, loc=(240, 480))

    # --- 3. Acid-Smog Rain / Soot Weathering Streaks on Vertical & Battered Walls ---
    if streak_amount > 1e-3:
        mp_str = nt.nodes.new("ShaderNodeMapping")
        mp_str.location = (-740, 1000)
        mp_str.inputs["Scale"].default_value = (0.070, 0.070, 0.018)
        nt.links.new(geom.outputs["Position"], mp_str.inputs["Vector"])

        n_str = nt.nodes.new("ShaderNodeTexNoise")
        n_str.location = (-520, 1000)
        n_str.inputs["Scale"].default_value = 1.0
        n_str.inputs["Detail"].default_value = 7.0
        n_str.inputs["Roughness"].default_value = 0.70
        nt.links.new(mp_str.outputs["Vector"], n_str.inputs["Vector"])

        str_raw = pbr._map_range(nt, n_str.outputs["Fac"], 0.48, 0.84, 0.0, 1.0, loc=(-320, 1000), interp="SMOOTHSTEP")
        wall_w = pbr._map_range(nt, sep_n.outputs["Z"], 0.88, 0.30, 0.0, 1.0, loc=(-320, 1160))
        str_mask = pbr._math(
            nt, "MULTIPLY",
            pbr._math(nt, "MULTIPLY", str_raw, wall_w, loc=(-140, 1040)),
            streak_amount, loc=(40, 1040), use_clamp=True,
        )
        col_sock = pbr._mix_rgba(nt, "MIX", str_mask, col_sock, (0.032, 0.028, 0.026), loc=(420, 480))

    # --- 4. Dual-Scale Roughness + Panel Seam Matte Sealant + Wetness ---
    if rough_m is not None and rough_d is not None:
        r_tex = pbr._mix_float(nt, detail_blend, rough_m.outputs["Color"], rough_d.outputs["Color"], loc=(-640, -340))
    elif rough_m is not None:
        r_tex = rough_m.outputs["Color"]
    else:
        r_tex = 0.5 * (rough_lo + rough_hi)
    r_shifted = pbr._math(nt, "ADD", r_tex, rough_bias + wet_bias, loc=(-420, -340))
    r_var = pbr._map_range(nt, n_blotch.outputs["Fac"], 0.0, 1.0, -0.10, +0.10, loc=(-420, -500))
    r_mod = pbr._math(nt, "ADD", r_shifted, r_var, loc=(-240, -340))
    r_seam = pbr._mix_float(nt, pbr._math(nt, "MULTIPLY", panel_seam, panel_seam_strength, loc=(-60, -440), use_clamp=True), r_mod, 0.90, loc=(100, -340))
    rough_sock = pbr._map_range(nt, r_seam, rough_lo, rough_hi, rough_lo, rough_hi, loc=(280, -340), clamp=True)
    metal_sock = pbr._math(nt, "ADD", float(metallic), 0.0, loc=(280, -540), use_clamp=True)

    # --- 5. AO Cavity Darkening & Edge Scuff Wear ---
    ao_node = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_node.samples = 8
    ao_node.only_local = True
    ao_node.location = (400, 220)
    ao_node.inputs["Distance"].default_value = 2.2
    ao_inv = pbr._math(nt, "SUBTRACT", 1.0, ao_node.outputs["AO"], loc=(560, 220), use_clamp=True)
    ao_cav = pbr._map_range(nt, ao_inv, 0.05, 0.60, 0.0, 1.0, loc=(720, 220), interp="SMOOTHSTEP")
    grime_m = pbr._math(nt, "MULTIPLY", ao_cav, grime_amount, loc=(880, 220), use_clamp=True)
    col_sock = pbr._mix_rgba(nt, "MIX", grime_m, col_sock, (0.022, 0.020, 0.020), loc=(640, 480))
    rough_sock = pbr._mix_float(nt, grime_m, rough_sock, 0.94, loc=(640, -340))

    if edge_wear > 1e-3:
        n_sc = nt.nodes.new("ShaderNodeTexNoise")
        n_sc.location = (440, -680)
        n_sc.inputs["Scale"].default_value = 3.2
        n_sc.inputs["Detail"].default_value = 6.0
        nt.links.new(geom.outputs["Position"], n_sc.inputs["Vector"])
        pt_e = pbr._map_range(nt, geom.outputs["Pointiness"], 0.514, 0.588, 0.0, 1.0, loc=(620, -680), interp="SMOOTHSTEP")
        ew_fac = pbr._math(
            nt, "MULTIPLY",
            pbr._math(nt, "MULTIPLY", pt_e, n_sc.outputs["Fac"], loc=(780, -680)),
            edge_wear, loc=(920, -680), use_clamp=True,
        )
        edge_rgb = (0.58, 0.46, 0.32) if is_metal else (0.36, 0.34, 0.32)
        col_sock = pbr._mix_rgba(nt, "MIX", ew_fac, col_sock, edge_rgb, loc=(900, 480))
        if is_metal:
            rough_sock = pbr._mix_float(nt, ew_fac, rough_sock, 0.30, loc=(900, -340))
            metal_sock = pbr._mix_float(nt, ew_fac, metal_sock, 0.92, loc=(900, -540))

    # --- 6. Warm Industrial Ochre / Foundry Smog Dust Settling on Upward Ledges (ZERO snow!) ---
    if dust_amount > 1e-3:
        n_dust = nt.nodes.new("ShaderNodeTexNoise")
        n_dust.location = (740, -960)
        n_dust.inputs["Scale"].default_value = 0.09
        n_dust.inputs["Detail"].default_value = 6.0
        n_dust.inputs["Roughness"].default_value = 0.68
        nt.links.new(geom.outputs["Position"], n_dust.inputs["Vector"])
        up_mod = pbr._math(nt, "ADD", sep_n.outputs["Z"], pbr._math(nt, "MULTIPLY", pbr._math(nt, "SUBTRACT", n_dust.outputs["Fac"], 0.5, loc=(920, -960)), 0.45, loc=(1060, -960)), loc=(1060, -820))
        d_mask = pbr._math(
            nt, "MULTIPLY",
            pbr._map_range(nt, up_mod, 0.68, 0.92, 0.0, 1.0, loc=(1200, -820), interp="SMOOTHSTEP"),
            dust_amount, loc=(1340, -820), use_clamp=True,
        )
        dust_col = pbr._mix_rgba(nt, "MIX", n_dust.outputs["Fac"], (0.19, 0.14, 0.10), (0.30, 0.22, 0.15), loc=(1140, 620))
        col_sock = pbr._mix_rgba(nt, "MIX", d_mask, col_sock, dust_col, loc=(1260, 480))
        rough_sock = pbr._mix_float(nt, d_mask, rough_sock, 0.88, loc=(1260, -340))
        metal_sock = pbr._mix_float(nt, d_mask, metal_sock, 0.0, loc=(1260, -540))

    # --- 7. Pure World-Space Dual-Scale Scanned Height Bump + Panel Seam Groove Bump ---
    normal_sock = None
    if disp_m is not None and bump_strength > 1e-3:
        bm_m = nt.nodes.new("ShaderNodeBump")
        bm_m.location = (-220, -960)
        bm_m.inputs["Strength"].default_value = min(1.0, bump_strength * 0.90)
        bm_m.inputs["Distance"].default_value = 0.075
        nt.links.new(disp_m.outputs["Color"], bm_m.inputs["Height"])
        normal_sock = bm_m.outputs["Normal"]

    if disp_d is not None and bump_strength > 1e-3:
        bm_d = nt.nodes.new("ShaderNodeBump")
        bm_d.location = (40, -960)
        bm_d.inputs["Strength"].default_value = min(1.0, bump_strength * 0.72)
        bm_d.inputs["Distance"].default_value = 0.032
        nt.links.new(disp_d.outputs["Color"], bm_d.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, bm_d.inputs["Normal"])
        normal_sock = bm_d.outputs["Normal"]

    if panel_seam_strength > 1e-3:
        seam_inv = pbr._math(nt, "SUBTRACT", 1.0, panel_seam, loc=(40, -1200), use_clamp=True)
        bm_s = nt.nodes.new("ShaderNodeBump")
        bm_s.location = (300, -1040)
        bm_s.inputs["Strength"].default_value = min(0.95, panel_seam_strength * 0.88)
        bm_s.inputs["Distance"].default_value = 0.055
        nt.links.new(seam_inv, bm_s.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, bm_s.inputs["Normal"])
        normal_sock = bm_s.outputs["Normal"]

    nt.links.new(col_sock, bsdf.inputs["Base Color"])
    nt.links.new(rough_sock, bsdf.inputs["Roughness"])
    nt.links.new(metal_sock, bsdf.inputs["Metallic"])
    if normal_sock is not None:
        nt.links.new(normal_sock, bsdf.inputs["Normal"])

    return mat


def _make_foundry_curtain_glass(name: str, *, night: bool = False) -> bpy.types.Material:
    """Dark smoked-bronze corporate curtain glazing with horizontal spandrel bands & warm amber office interiors."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1080, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (700, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-960, 0)

    wave_z = nt.nodes.new("ShaderNodeTexWave")
    wave_z.location = (-560, 260)
    wave_z.wave_type = "BANDS"
    wave_z.bands_direction = "Z"
    wave_z.inputs["Scale"].default_value = 0.048
    nt.links.new(geom.outputs["Position"], wave_z.inputs["Vector"])

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-560, -220)
    n_macro.inputs["Scale"].default_value = 0.056
    n_macro.inputs["Detail"].default_value = 4.0
    n_macro.inputs["Roughness"].default_value = 0.52
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    base_dark = (0.026, 0.022, 0.018, 1.0) if not night else (0.012, 0.010, 0.009, 1.0)
    base_mid = (0.075, 0.058, 0.040, 1.0) if not night else (0.036, 0.026, 0.018, 1.0)
    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.location = (120, 240)
    nt.links.new(n_macro.outputs["Fac"], mix_col.inputs[0])
    mix_col.inputs[6].default_value = base_dark
    mix_col.inputs[7].default_value = base_mid
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    mr_rough = pbr._map_range(nt, wave_z.outputs["Fac"], 0.0, 1.0, 0.14, 0.28, loc=(120, 40))
    nt.links.new(mr_rough, bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.52
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.72)
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)
    pbr._set_input_if_exists(bsdf, "Transmission Weight", 0.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (260, -280)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.03
    nt.links.new(wave_z.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Warm molten-amber & sodium interior office bands (strong in night Blade Runner shot, subtle glow at dusk!)
    if bsdf.inputs.get("Emission Color") is not None:
        band_lit = pbr._map_range(nt, wave_z.outputs["Fac"], 0.36, 0.72, 0.0, 1.0, loc=(-180, -100), interp="SMOOTHSTEP")
        occ_lit = pbr._map_range(nt, n_macro.outputs["Fac"], 0.42 if night else 0.58, 0.76, 0.0, 1.0, loc=(-180, -320), interp="SMOOTHSTEP")
        lit_mask = pbr._math(nt, "MULTIPLY", band_lit, occ_lit, loc=(40, -160), use_clamp=True)
        lit_str = pbr._math(nt, "MULTIPLY", lit_mask, 4.4 if night else 0.72, loc=(240, -160))

        emi_col = nt.nodes.new("ShaderNodeMix")
        emi_col.data_type = "RGBA"
        emi_col.location = (380, -60)
        nt.links.new(n_macro.outputs["Fac"], emi_col.inputs[0])
        emi_col.inputs[6].default_value = (1.00, 0.48, 0.10, 1.0)
        emi_col.inputs[7].default_value = (1.00, 0.76, 0.36, 1.0)
        nt.links.new(emi_col.outputs[2], bsdf.inputs["Emission Color"])
        nt.links.new(lit_str, bsdf.inputs["Emission Strength"])

    return mat


def _make_panoramic_clear_glass(name: str, tint: tuple[float, float, float] = (0.04, 0.036, 0.032)) -> bpy.types.Material:
    """Legacy slot fallback — 100% OPAQUE Nanite-safe dark smoked bronze recess (ZERO translucent shaders!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*tint, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.45
    bsdf.inputs["Roughness"].default_value = 0.24
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)
    pbr._set_input_if_exists(bsdf, "Transmission Weight", 0.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_indc_materials(theme: str = "smog_dusk") -> dict[str, bpy.types.Material]:
    """Builds and caches all 18 Corporate Foundry Megacity v1 scanned PBR materials."""
    night = (theme == "foundry_night")
    wet = -0.14 if night else 0.0
    emi = 2.6 if night else 1.25
    pfx = f"INDC_{theme}"

    return {
        "indc_concrete_charcoal": _make_foundry_pbr_material(
            f"{pfx}_concrete_charcoal", "concrete_brutalist",
            tint=(0.17, 0.165, 0.16) if not night else (0.11, 0.11, 0.115),
            metallic=0.04, rough_lo=0.46, rough_hi=0.88, rough_bias=0.02,
            macro_scale=0.075, detail_scale=0.28, bump_strength=0.92,
            panel_scale=0.12, panel_seam_strength=0.64, panel_var=0.09,
            streak_amount=0.38, dust_amount=0.26, grime_amount=0.46, edge_wear=0.30, wet_bias=wet,
        ),
        "indc_concrete_weathered": _make_foundry_pbr_material(
            f"{pfx}_concrete_weathered", "concrete_brutalist",
            tint=(0.27, 0.255, 0.24) if not night else (0.17, 0.165, 0.16),
            metallic=0.03, rough_lo=0.48, rough_hi=0.90, rough_bias=0.03,
            macro_scale=0.085, detail_scale=0.32, bump_strength=0.88,
            panel_scale=0.14, panel_seam_strength=0.62, panel_var=0.085,
            streak_amount=0.36, dust_amount=0.28, grime_amount=0.42, edge_wear=0.32, wet_bias=wet,
        ),
        "indc_concrete_dark": _make_foundry_pbr_material(
            f"{pfx}_concrete_dark", "concrete_brutalist",
            tint=(0.11, 0.11, 0.115) if not night else (0.075, 0.078, 0.085),
            metallic=0.04, rough_lo=0.44, rough_hi=0.88, rough_bias=0.0,
            macro_scale=0.070, detail_scale=0.26, bump_strength=0.96,
            panel_scale=0.11, panel_seam_strength=0.58, panel_var=0.08,
            streak_amount=0.42, dust_amount=0.22, grime_amount=0.52, edge_wear=0.26, wet_bias=wet * 1.2,
        ),
        "indc_obsidian_armor": _make_foundry_pbr_material(
            f"{pfx}_obsidian_armor", "brushed_titanium",
            tint=(0.095, 0.10, 0.112) if not night else (0.068, 0.072, 0.082),
            metallic=0.80, rough_lo=0.24, rough_hi=0.58, rough_bias=-0.04,
            macro_scale=0.095, detail_scale=0.34, bump_strength=0.78,
            panel_scale=0.15, panel_seam_strength=0.60, panel_var=0.075,
            streak_amount=0.28, dust_amount=0.18, grime_amount=0.36, edge_wear=0.36,
            wet_bias=wet, is_metal=True,
        ),
        "indc_bronze_titanium": _make_foundry_pbr_material(
            f"{pfx}_bronze_titanium", "brushed_titanium",
            tint=(0.44, 0.31, 0.19) if not night else (0.34, 0.23, 0.14),
            metallic=0.86, rough_lo=0.22, rough_hi=0.52, rough_bias=-0.08,
            macro_scale=0.10, detail_scale=0.36, bump_strength=0.72,
            panel_scale=0.18, panel_seam_strength=0.50, panel_var=0.065,
            streak_amount=0.22, dust_amount=0.14, grime_amount=0.32, edge_wear=0.40,
            wet_bias=wet, is_metal=True,
        ),
        "indc_ochre_steel": _make_foundry_pbr_material(
            f"{pfx}_ochre_steel", "painted_steel",
            tint=(0.56, 0.34, 0.14) if not night else (0.44, 0.25, 0.10),
            metallic=0.52, rough_lo=0.32, rough_hi=0.68, rough_bias=0.0,
            macro_scale=0.11, detail_scale=0.38, bump_strength=0.76,
            panel_scale=0.22, panel_seam_strength=0.44, panel_var=0.07,
            streak_amount=0.30, dust_amount=0.18, grime_amount=0.38, edge_wear=0.38,
            wet_bias=wet, is_metal=True,
        ),
        "indc_gunmetal_mech": _make_foundry_pbr_material(
            f"{pfx}_gunmetal_mech", "brushed_titanium",
            tint=(0.16, 0.165, 0.178) if not night else (0.11, 0.118, 0.132),
            metallic=0.84, rough_lo=0.28, rough_hi=0.62, rough_bias=0.02,
            macro_scale=0.12, detail_scale=0.42, bump_strength=0.82,
            panel_scale=0.26, panel_seam_strength=0.38, panel_var=0.06,
            streak_amount=0.26, dust_amount=0.16, grime_amount=0.40, edge_wear=0.36,
            wet_bias=wet, is_metal=True,
        ),
        "indc_corrugated_rust": _make_foundry_pbr_material(
            f"{pfx}_corrugated_rust", "corrugated_rust",
            tint=(0.48, 0.30, 0.20) if not night else (0.34, 0.20, 0.13),
            metallic=0.58, rough_lo=0.42, rough_hi=0.88, rough_bias=0.04,
            macro_scale=0.18, detail_scale=0.55, bump_strength=1.02,
            panel_scale=0.24, panel_seam_strength=0.30, panel_var=0.08,
            streak_amount=0.34, dust_amount=0.22, grime_amount=0.48, edge_wear=0.32,
            wet_bias=wet, is_metal=True,
        ),
        "indc_dark_basalt_floor": _make_foundry_pbr_material(
            f"{pfx}_dark_basalt_floor", "concrete_brutalist",
            tint=(0.11, 0.105, 0.102),
            metallic=0.08, rough_lo=0.18, rough_hi=0.44, rough_bias=-0.24,
            macro_scale=0.14, detail_scale=0.48, bump_strength=0.42,
            panel_scale=0.22, panel_seam_strength=0.52, panel_var=0.05,
            streak_amount=0.0, dust_amount=0.08, grime_amount=0.24, edge_wear=0.14,
            wet_bias=-0.06,
        ),
        "indc_glass_curtain": _make_foundry_curtain_glass(f"{pfx}_glass_curtain", night=night),
        "indc_glass_panoramic": _make_panoramic_clear_glass(f"{pfx}_glass_panoramic"),
        "indc_curtain_window_dark": _make_foundry_curtain_glass(f"{pfx}_curtain_window_dark", night=night),
        "indc_dark_recess": _make_foundry_pbr_material(
            f"{pfx}_dark_recess", "concrete_brutalist",
            tint=(0.032, 0.030, 0.030),
            metallic=0.14, rough_lo=0.58, rough_hi=0.92, rough_bias=0.08,
            macro_scale=0.12, detail_scale=0.38, bump_strength=0.62,
            panel_scale=0.22, panel_seam_strength=0.28, panel_var=0.04,
            streak_amount=0.14, dust_amount=0.08, grime_amount=0.65, edge_wear=0.08,
            wet_bias=0.0,
        ),
        "indc_hazard_yellow": _make_foundry_pbr_material(
            f"{pfx}_hazard_yellow", "painted_steel",
            tint=(0.82, 0.56, 0.06) if not night else (0.64, 0.42, 0.04),
            metallic=0.22, rough_lo=0.38, rough_hi=0.76, rough_bias=0.02,
            macro_scale=0.16, detail_scale=0.46, bump_strength=0.66,
            panel_scale=0.28, panel_seam_strength=0.32, panel_var=0.06,
            streak_amount=0.24, dust_amount=0.18, grime_amount=0.36, edge_wear=0.34,
            wet_bias=wet, is_metal=True,
        ),
        "indc_pad_deck": pbr.make_scifi_pad_material(
            f"{pfx}_pad_deck", climate="volcanic", wealth=0.56 if not night else 0.48,
        ),
        # Deep fiery Lorville molten-amber & burnt-orange emissives tuned for AgX (rich saturated orange-gold, NEVER washed-out white!)
        "indc_emi_amber": pbr.get_emissive_material(f"{pfx}_emi_amber", (1.00, 0.34, 0.03), strength=4.6 if not night else 8.8),
        "indc_emi_molten": pbr.get_emissive_material(f"{pfx}_emi_molten", (1.00, 0.16, 0.015), strength=6.8 if not night else 12.5),
        "indc_emi_sodium": pbr.get_emissive_material(f"{pfx}_emi_sodium", (1.00, 0.52, 0.12), strength=3.6 if not night else 6.8),
        "indc_emi_beacon": pbr.get_emissive_material(f"{pfx}_emi_beacon", (1.00, 0.06, 0.02), strength=14.0 if not night else 22.0),
        "indc_ui_screen": mk._make_atlas_material(
            f"{pfx}_ui_screen", mk.UI_ATLAS_PATH, emission_strength=3.8 * (1.35 if night else 1.0),
            roughness=0.12, base_mult=0.20,
        ),
        "indc_signage_plate": mk._make_atlas_material(
            f"{pfx}_signage_plate", mk.SIGNAGE_ATLAS_PATH, emission_strength=2.4 * (1.45 if night else 0.92),
            roughness=0.22, base_mult=0.48,
        ),
    }


# ---------------------------------------------------------------------------
# Sculptural Brutalist CAD Builder (`FoundryBuilder`)
# ---------------------------------------------------------------------------
def _rot_mat(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


def chamfer_rect_pts(wx: float, wy: float, c: float) -> list[tuple[float, float]]:
    hx, hy = wx * 0.5, wy * 0.5
    cc = min(c, hx * 0.85, hy * 0.85)
    return [
        (-hx + cc, -hy), (hx - cc, -hy), (hx, -hy + cc), (hx, hy - cc),
        (hx - cc, hy), (-hx + cc, hy), (-hx, hy - cc), (-hx, -hy + cc),
    ]


class FoundryBuilder:
    """Monumental brutalist corporate-foundry hard-surface & architectural builder."""

    def __init__(self, name: str):
        self.name = name
        self.buckets: dict[str, bmesh.types.BMesh] = {}
        self.uv_quads: list[tuple[list[tuple[float, float, float]], str, tuple[float, float, float, float]]] = []
        self._xform_stack: list[Matrix] = [Matrix.Identity(4)]

    @property
    def xform(self) -> Matrix:
        return self._xform_stack[-1]

    def push_xform(self, mat4: Matrix) -> None:
        self._xform_stack.append(self._xform_stack[-1] @ mat4)

    def pop_xform(self) -> None:
        if len(self._xform_stack) > 1:
            self._xform_stack.pop()

    def _bm(self, bucket: str) -> bmesh.types.BMesh:
        bm = self.buckets.get(bucket)
        if bm is None:
            bm = bmesh.new()
            self.buckets[bucket] = bm
        return bm

    def _tag(self, faces, mat: str) -> None:
        safe_mat = INDC_OPAQUE_SLOT_REMAP.get(mat, mat)
        idx = INDC_SLOT_IDX[safe_mat]
        for f in faces:
            f.material_index = idx

    def _xf(self, m: Matrix) -> Matrix:
        return self.xform @ m

    # -- Core Primitives --

    def box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str = "indc_concrete_charcoal",
        bucket: str = "shell",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        sx, sy, sz = size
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
        cut: float = 0.8,
        mat: str = "indc_concrete_charcoal",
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
        mat: str = "indc_concrete_charcoal",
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
        mat: str = "indc_concrete_charcoal",
        bucket: str = "mega",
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

    def loft_xy_layers(
        self,
        layers: list[tuple[float, list[tuple[float, float]]]],
        mat: str = "indc_concrete_charcoal",
        bucket: str = "mega",
        cap_bottom: bool = True,
        cap_top: bool = True,
        closed: bool | None = None,
    ) -> None:
        if closed is not None and not closed:
            cap_bottom = False
            cap_top = False
        rings = [[(x, y, z) for (x, y) in pts] for (z, pts) in layers]
        self.loft_sections(rings, mat=mat, bucket=bucket, cap_bottom=cap_bottom, cap_top=cap_top)

    def tapered_box(
        self,
        z0: float,
        z1: float,
        w0: tuple[float, float],
        w1: tuple[float, float],
        cut0: float = 0.0,
        cut1: float = 0.0,
        off0: tuple[float, float] = (0.0, 0.0),
        off1: tuple[float, float] = (0.0, 0.0),
        mat: str = "indc_concrete_charcoal",
        bucket: str = "mega",
    ) -> None:
        if cut0 > 1e-4 or cut1 > 1e-4:
            p0 = [(x + off0[0], y + off0[1]) for x, y in chamfer_rect_pts(w0[0], w0[1], max(0.05, cut0))]
            p1 = [(x + off1[0], y + off1[1]) for x, y in chamfer_rect_pts(w1[0], w1[1], max(0.05, cut1))]
        else:
            hx0, hy0 = w0[0] * 0.5, w0[1] * 0.5
            hx1, hy1 = w1[0] * 0.5, w1[1] * 0.5
            p0 = [(-hx0 + off0[0], -hy0 + off0[1]), (hx0 + off0[0], -hy0 + off0[1]),
                  (hx0 + off0[0],  hy0 + off0[1]), (-hx0 + off0[0],  hy0 + off0[1])]
            p1 = [(-hx1 + off1[0], -hy1 + off1[1]), (hx1 + off1[0], -hy1 + off1[1]),
                  (hx1 + off1[0],  hy1 + off1[1]), (-hx1 + off1[0],  hy1 + off1[1])]
        self.loft_xy_layers([(z0, p0), (z1, p1)], mat=mat, bucket=bucket)

    def cylinder(
        self,
        center: tuple[float, float, float],
        radius: float,
        height: float,
        mat: str = "indc_gunmetal_mech",
        segs: int = 24,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        r_top: float | None = None,
        cap_ends: bool = True,
    ) -> None:
        if radius <= 1e-4 or height <= 1e-4:
            return
        bm = self._bm(bucket)
        rt = radius if r_top is None else max(1e-4, r_top)
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        res = bmesh.ops.create_cone(
            bm, cap_ends=cap_ends, cap_tris=False, segments=segs,
            radius1=radius, radius2=rt, depth=height, matrix=m,
        )
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def ring(
        self,
        center: tuple[float, float, float],
        r_out: float,
        r_in: float,
        height: float,
        mat: str = "indc_bronze_titanium",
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
            ib.append(bm.verts.new(m @ Vector((ca * r_in,  sa * r_in,  -hz))))
            it.append(bm.verts.new(m @ Vector((ca * r_in,  sa * r_in,  +hz))))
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

    def beam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        depth: float,
        mat: str = "indc_gunmetal_mech",
        bucket: str = "frame",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        mid = (v0 + v1) * 0.5
        q = d.normalized().to_track_quat("Z", "Y")
        m = self._xf(Matrix.Translation(mid) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((width, depth, length, 1.0)))
        bm = self._bm(bucket)
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def tube(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        mat: str = "indc_gunmetal_mech",
        segs: int = 14,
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
            radius1=radius, radius2=(radius if r1 is None else r1),
            depth=length, matrix=m,
        )
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def sphere(
        self,
        center: tuple[float, float, float],
        radius: float | tuple[float, float, float],
        mat: str = "indc_emi_beacon",
        u_segs: int = 16,
        v_segs: int = 10,
        bucket: str = "raw",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        bm = self._bm(bucket)
        rx, ry, rz = (radius, radius, radius) if isinstance(radius, (int, float)) else radius
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot) @ Matrix.Diagonal((rx, ry, rz, 1.0)))
        res = bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=1.0, matrix=m)
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def lathe(
        self,
        profile_rz: list[tuple[float, float]],
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "indc_gunmetal_mech",
        segs: int = 20,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        cap_bottom: bool = True,
        cap_top: bool = True,
        closed: bool | None = None,
    ) -> None:
        if closed is not None and not closed:
            cap_bottom = False
            cap_top = False
        """Revolves a (radius, z) profile around local Z for Tier-3 valves, elbows, strobes & collars."""
        if len(profile_rz) < 2 or segs < 3:
            return
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)
        rings = []
        for r, z in profile_rz:
            rr = max(1e-4, float(r))
            ring = []
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                ring.append(bm.verts.new(m @ Vector((math.cos(a) * rr, math.sin(a) * rr, float(z)))))
            rings.append(ring)
        faces = []
        for k in range(len(rings) - 1):
            r0, r1 = rings[k], rings[k + 1]
            for i in range(segs):
                j = (i + 1) % segs
                try:
                    faces.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
                except ValueError:
                    pass
        if cap_bottom and profile_rz[0][0] > 1e-3:
            try:
                faces.append(bm.faces.new(list(reversed(rings[0]))))
            except ValueError:
                pass
        if cap_top and profile_rz[-1][0] > 1e-3:
            try:
                faces.append(bm.faces.new(rings[-1]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def sweep_polyline(
        self,
        points: list[tuple[float, float, float]],
        radius: float,
        mat: str = "indc_gunmetal_mech",
        segs: int = 10,
        bucket: str = "smooth",
        cap_ends: bool = True,
        ring_segs: int | None = None,
    ) -> None:
        """Sweeps a smooth industrial pipe/hose along a 3D polyline with mitered frames."""
        if ring_segs is not None:
            segs = int(ring_segs)
        if len(points) < 2 or radius <= 1e-4:
            return
        pts = [Vector(p) for p in points]
        rings: list[list[tuple[float, float, float]]] = []
        for i, p in enumerate(pts):
            if i == 0:
                tang = pts[1] - pts[0]
            elif i == len(pts) - 1:
                tang = pts[-1] - pts[-2]
            else:
                t0 = (pts[i] - pts[i - 1])
                t1 = (pts[i + 1] - pts[i])
                tang = (t0.normalized() if t0.length > 1e-6 else Vector((0, 0, 1))) + (t1.normalized() if t1.length > 1e-6 else Vector((0, 0, 1)))
            if tang.length < 1e-6:
                tang = Vector((0.0, 0.0, 1.0))
            tang = tang.normalized()
            ref = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.92 else Vector((1.0, 0.0, 0.0))
            u = tang.cross(ref).normalized()
            v = tang.cross(u).normalized()
            ring = []
            for k in range(segs):
                a = 2.0 * math.pi * k / segs
                pt = p + (u * math.cos(a) + v * math.sin(a)) * radius
                ring.append((pt.x, pt.y, pt.z))
            rings.append(ring)
        self.loft_sections(rings, mat=mat, bucket=bucket, cap_bottom=cap_ends, cap_top=cap_ends)

    def contoured_cushion(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str = "indc_concrete_weathered",
        crown: float = 0.015,
        bucket: str = "detail",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Bullnose chamfered bench/seat slab compatible with Tier-3 seating assemblies."""
        sx, sy, sz = size
        cut = min(sx, sy) * 0.14
        self.chamfer_box(center, (sx, sy, sz + crown * 0.5), cut=cut, mat=mat, bucket=bucket, rot=rot, axis="Z")

    # -- Brutalist Architectural Detail Assemblies (Panel Seams, Heat-Sink Fins, Louvers, Trusses) --

    def panel_seam_grid(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        facing: str = "-Y",
        n_cols: int = 4,
        n_rows: int = 5,
        seam_w: float = 0.28,
        seam_d: float = 0.26,
        mat: str = "indc_obsidian_armor",
        trim_mat: str = "indc_bronze_titanium",
    ) -> None:
        """Crisp 3D recessed architectural expansion-seam channels & bronze reveals."""
        cx, cy, cz = center
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        self.push_xform(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(rot_z, 4, "Z"))
        for r in range(1, n_rows):
            rz = -height * 0.5 + height * (r / n_rows)
            self.box((0.0, -seam_d * 0.4, rz), (width, seam_d, seam_w), mat, bucket="detail")
            self.box((0.0, -seam_d * 0.25, rz + seam_w * 0.72), (width, seam_d * 0.65, seam_w * 0.42), trim_mat, bucket="detail")
        for c in range(1, n_cols):
            rx = -width * 0.5 + width * (c / n_cols)
            self.box((rx, -seam_d * 0.35, 0.0), (seam_w * 0.85, seam_d, height), mat, bucket="detail")
        self.pop_xform()

    def louver_bank(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float = 1.0,
        n_blades: int = 7,
        facing: str = "-Y",
        mat: str = "indc_gunmetal_mech",
        frame_mat: str = "indc_obsidian_armor",
        back_glow: str | None = None,
    ) -> None:
        """Heavy industrial thermal exhaust louver bay with optional recessed molten-amber core glow."""
        cx, cy, cz = center
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        self.push_xform(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(rot_z, 4, "Z"))
        self.box((0.0, depth * 0.30, 0.0), (width, depth * 0.45, height), back_glow or frame_mat,
                 bucket="raw" if back_glow else "frame")
        for sx in (-width * 0.48, width * 0.48):
            self.box((sx, 0.0, 0.0), (max(0.22, width * 0.055), depth, height), frame_mat, bucket="detail")
        for sz in (-height * 0.48, height * 0.48):
            self.box((0.0, 0.0, sz), (width, depth, max(0.22, height * 0.06)), frame_mat, bucket="detail")
        for i in range(n_blades):
            t = (i + 0.5) / n_blades - 0.5
            bz = t * height * 0.86
            self.box((0.0, -depth * 0.16, bz), (width * 0.90, depth * 0.64, max(0.10, height / (n_blades * 2.8))),
                     mat, bucket="detail", rot=(math.radians(28.0), 0.0, 0.0))
        self.pop_xform()

    def heat_sink_fin_bank(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        fin_depth: float = 1.8,
        n_fins: int = 9,
        facing: str = "-Y",
        mat: str = "indc_obsidian_armor",
        edge_mat: str = "indc_bronze_titanium",
    ) -> None:
        """Massive vertical industrial radiator / heat-sink fin array along monolith flanks."""
        cx, cy, cz = center
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        self.push_xform(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(rot_z, 4, "Z"))
        self.box((0.0, fin_depth * 0.35, 0.0), (width, fin_depth * 0.35, height), "indc_gunmetal_mech", bucket="frame")
        for i in range(n_fins):
            t = (i / max(1, n_fins - 1)) - 0.5
            fx = t * width * 0.92
            fw = max(0.28, (width / n_fins) * 0.34)
            self.box((fx, -fin_depth * 0.15, 0.0), (fw, fin_depth, height), mat, bucket="frame")
            self.box((fx, -fin_depth * 0.62, 0.0), (fw * 0.72, 0.24, height * 0.96), edge_mat, bucket="detail")
        self.pop_xform()

    def safety_rail_run(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        height: float = 1.15,
        post_step: float = 3.2,
        mat_post: str = "indc_gunmetal_mech",
        mat_rail: str = "indc_ochre_steel",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        L = (v1 - v0).length
        if L < 0.5:
            return
        n_posts = max(2, int(round(L / post_step)) + 1)
        for i in range(n_posts):
            p = v0 + (v1 - v0) * (i / (n_posts - 1))
            self.box((p.x, p.y, p.z + height * 0.5), (0.12, 0.12, height), mat_post, bucket="detail")
        self.tube((v0.x, v0.y, v0.z + height), (v1.x, v1.y, v1.z + height), 0.048, mat_rail, segs=8, bucket="smooth")
        self.tube((v0.x, v0.y, v0.z + height * 0.52), (v1.x, v1.y, v1.z + height * 0.52), 0.034, mat_post, segs=8, bucket="smooth")

    def truss_span(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        height: float,
        width: float,
        n_bays: int = 8,
        chord_r: float = 0.30,
        mat: str = "indc_gunmetal_mech",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        L = axis.length
        if L < 1e-3:
            return
        u = axis.normalized()
        side = u.cross(Vector((0.0, 0.0, 1.0)))
        if side.length < 1e-3:
            side = Vector((1.0, 0.0, 0.0))
        side = side.normalized()
        up = side.cross(u).normalized()

        hw, hh = width * 0.5, height * 0.5
        for sy in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                off = side * (sy * hw) + up * (sz * hh)
                self.tube(tuple(v0 + off), tuple(v1 + off), chord_r, mat, segs=10, bucket="smooth")
        for i in range(n_bays):
            t0 = i / n_bays
            t1 = (i + 1) / n_bays
            c0 = v0 + (v1 - v0) * t0
            c1 = v0 + (v1 - v0) * t1
            for sy in (-1.0, 1.0):
                s_off = side * (sy * hw)
                p_b0 = c0 + s_off - up * hh
                p_t0 = c0 + s_off + up * hh
                p_b1 = c1 + s_off - up * hh
                p_t1 = c1 + s_off + up * hh
                self.tube(tuple(p_b0), tuple(p_t0), chord_r * 0.68, mat, segs=8, bucket="smooth")
                if i % 2 == 0:
                    self.tube(tuple(p_b0), tuple(p_t1), chord_r * 0.72, mat, segs=8, bucket="smooth")
                else:
                    self.tube(tuple(p_t0), tuple(p_b1), chord_r * 0.72, mat, segs=8, bucket="smooth")
            self.tube(tuple(c0 - side * hw - up * hh), tuple(c0 + side * hw - up * hh), chord_r * 0.65, mat, segs=8, bucket="smooth")

    def rooftop_scrubber_yard(
        self,
        center: tuple[float, float, float],
        wx: float,
        wy: float,
        z_floor: float,
        *,
        n_stacks: int = 3,
        rails: bool = True,
    ) -> None:
        """Gritty industrial rooftop thermal scrubber yard: filter stacks, heat exchangers, flanged pipes & rails."""
        cx, cy, _ = center
        self.push_xform(Matrix.Translation(Vector((cx, cy, z_floor))))
        self.box((0.0, 0.0, 0.14), (wx, wy, 0.28), "indc_concrete_dark", bucket="frame")
        # Cylindrical atmospheric scrubber stacks with bronze rings & amber thermal glow
        for i in range(n_stacks):
            fx = -wx * 0.32 + (wx * 0.64) * (i / max(1, n_stacks - 1))
            fy = wy * 0.16
            rad = min(wx * 0.11, wy * 0.22, 2.8)
            sh = min(11.5, rad * 4.0)
            self.cylinder((fx, fy, sh * 0.5 + 0.25), rad, sh, "indc_obsidian_armor", segs=20, bucket="smooth", r_top=rad * 0.86)
            for rz in (sh * 0.28, sh * 0.62, sh * 0.92):
                self.ring((fx, fy, rz + 0.25), rad * 1.14, rad * 0.88, 0.42, "indc_bronze_titanium", segs=20, bucket="detail")
            self.cylinder((fx, fy, sh + 0.35), rad * 0.62, 0.45, "indc_emi_molten", segs=16, bucket="raw")
        # Heavy corrugated condenser housings
        for i in range(2):
            bx = -wx * 0.24 + i * wx * 0.48
            cw, cd, ch = min(wx * 0.30, 8.2), min(wy * 0.32, 6.0), 3.6
            self.chamfer_box((bx, -wy * 0.20, ch * 0.5 + 0.2), (cw, cd, ch), cut=0.35, mat="indc_corrugated_rust", bucket="frame")
            self.louver_bank((bx, -wy * 0.20 - cd * 0.51, ch * 0.55), cw * 0.72, ch * 0.60, depth=0.55, n_blades=5, facing="-Y")
        # Flanged manifold pipe run
        self.tube((-wx * 0.40, 0.0, 1.6), (wx * 0.40, 0.0, 1.6), 0.45, "indc_ochre_steel", segs=14, bucket="smooth")
        for fi in range(6):
            fx = -wx * 0.36 + (wx * 0.72) * (fi / 5.0)
            self.ring((fx, 0.0, 1.6), 0.68, 0.42, 0.26, "indc_gunmetal_mech", segs=14, bucket="detail", rot=(0.0, math.pi * 0.5, 0.0))
        if rails and wx >= 14.0 and wy >= 10.0:
            hx, hy = wx * 0.46, wy * 0.46
            self.safety_rail_run((-hx, -hy, 0.28), (hx, -hy, 0.28))
            self.safety_rail_run((hx, -hy, 0.28), (hx, hy, 0.28))
            self.safety_rail_run((hx, hy, 0.28), (-hx, hy, 0.28))
            self.safety_rail_run((-hx, hy, 0.28), (-hx, -hy, 0.28))
        self.pop_xform()

    def comms_spire(
        self,
        base: tuple[float, float, float],
        height: float,
        r_base: float = 1.0,
        mat: str = "indc_obsidian_armor",
        beacon: bool = True,
    ) -> None:
        bx, by, bz = base
        self.cylinder((bx, by, bz + height * 0.16), r_base, height * 0.32, mat, segs=18, bucket="smooth", r_top=r_base * 0.62)
        self.cylinder((bx, by, bz + height * 0.50), r_base * 0.56, height * 0.40, "indc_bronze_titanium", segs=16, bucket="smooth", r_top=r_base * 0.26)
        self.cylinder((bx, by, bz + height * 0.85), r_base * 0.22, height * 0.32, "indc_gunmetal_mech", segs=12, bucket="smooth", r_top=r_base * 0.06)
        for frac, rad in ((0.28, r_base * 1.05), (0.50, r_base * 0.76), (0.70, r_base * 0.52), (0.84, r_base * 0.34)):
            self.ring((bx, by, bz + height * frac), rad, rad * 0.60, max(0.35, height * 0.018), "indc_bronze_titanium", segs=16, bucket="detail")
        for frac, span in ((0.40, r_base * 3.6), (0.62, r_base * 2.6)):
            z = bz + height * frac
            self.box((bx, by, z), (span, r_base * 0.24, r_base * 0.24), "indc_gunmetal_mech", bucket="detail")
            self.box((bx, by, z), (r_base * 0.24, span * 0.75, r_base * 0.24), "indc_gunmetal_mech", bucket="detail")
        if beacon:
            self.sphere((bx, by, bz + height + r_base * 0.36), max(0.42, r_base * 0.45), "indc_emi_beacon", u_segs=14, v_segs=10, bucket="raw")

    def pad_deck_quad(self, center: tuple[float, float, float], size: float, mat: str = "indc_pad_deck") -> None:
        cx, cy, cz = center
        hs = size * 0.5
        pts = [
            tuple(self.xform @ Vector((cx - hs, cy - hs, cz))),
            tuple(self.xform @ Vector((cx + hs, cy - hs, cz))),
            tuple(self.xform @ Vector((cx + hs, cy + hs, cz))),
            tuple(self.xform @ Vector((cx - hs, cy + hs, cz))),
        ]
        self.uv_quads.append((pts, mat, (0.0, 0.0, 1.0, 1.0)))

    def atlas_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        *,
        atlas: str = "signage",
        region: str = "hangar_bay_01",
        facing: str = "-Y",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
        roll_y: float = 0.0,
    ) -> None:
        cx, cy, cz = center
        hw, hh = width * 0.5, height * 0.5
        if facing == "-Y":
            local_pts = [(-hw, 0.0, -hh), (hw, 0.0, -hh), (hw, 0.0, hh), (-hw, 0.0, hh)]
        elif facing == "+Y":
            local_pts = [(hw, 0.0, -hh), (-hw, 0.0, -hh), (-hw, 0.0, hh), (hw, 0.0, hh)]
        elif facing == "+X":
            local_pts = [(0.0, -hw, -hh), (0.0, hw, -hh), (0.0, hw, hh), (0.0, -hw, hh)]
        else:
            local_pts = [(0.0, hw, -hh), (0.0, -hw, -hh), (0.0, -hw, hh), (0.0, hw, hh)]
        m_loc = Matrix.Translation(Vector((cx, cy, cz))) @ _rot_mat((tilt_x, roll_y, yaw_z))
        pts = [tuple(self.xform @ (m_loc @ Vector(p))) for p in local_pts]
        if atlas == "ui":
            uv_rect = mk.get_ui_tile_uv(region) if mk is not None else (0.0, 0.0, 0.5, 0.5)
            mat = "indc_ui_screen"
        else:
            uv_rect = mk.get_signage_uv(region) if mk is not None else (0.0, 0.0, 0.5, 0.5)
            mat = "indc_signage_plate"
        self.uv_quads.append((pts, mat, uv_rect))

    # -- Safe Blender 5.2.1 Finalization (Save -> Clear -> Rebuild -> Remap!) --

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for sk in INDC_SLOTS:
            mesh.materials.append(mats[sk])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = INDC_BUCKETS.get(bucket, INDC_BUCKETS["plate"])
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
                    lp[uv_layer].uv = (co.x * 0.12, co.y * 0.12)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 0.12, co.z * 0.12)
                else:
                    lp[uv_layer].uv = (co.x * 0.12, co.z * 0.12)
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
                safe_mat = INDC_OPAQUE_SLOT_REMAP.get(mat, mat)
                f.material_index = INDC_SLOT_IDX[safe_mat]
                for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_uvquads")
        bm.to_mesh(mesh)
        bm.free()
        for sk in INDC_SLOTS:
            mesh.materials.append(mats[sk])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finish(self, mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        objs: list[bpy.types.Object] = []
        for bucket in sorted(self.buckets.keys()):
            bm = self.buckets[bucket]
            if len(bm.verts) == 0:
                bm.free()
                continue
            objs.append(self._build_bucket_obj(bucket, bm, mats))
        self.buckets.clear()

        uv_obj = self._build_uv_quads_obj(mats)
        if uv_obj is not None:
            objs.append(uv_obj)
        self.uv_quads.clear()

        if not objs:
            raise RuntimeError(f"FoundryBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        orig_idx = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_idx)
        # Hard Nanite safety guard: remap any legacy translucent glass index to opaque dark window recess
        remapped_orig = [
            INDC_SLOT_IDX[INDC_OPAQUE_SLOT_REMAP.get(INDC_SLOTS[i], INDC_SLOTS[i])]
            for i in orig_idx
        ]
        used = sorted(set(remapped_orig))
        remap = {old_i: new_i for new_i, old_i in enumerate(used)}
        slot_keys = [INDC_SLOTS[i] for i in used]

        mesh.materials.clear()
        for sk in slot_keys:
            mesh.materials.append(mats[sk])
        mesh.polygons.foreach_set("material_index", [remap[i] for i in remapped_orig])
        mesh["indc_slot_keys"] = json.dumps(slot_keys)

        old = bpy.data.meshes.get(self.name)
        if old is not None and old != mesh:
            old.name = f"{self.name}_old"
        mesh.name = self.name
        mesh.use_fake_user = True
        mesh.calc_loop_triangles()

        bpy.data.objects.remove(joined, do_unlink=True)
        return mesh


# ===========================================================================
# TIER-3 FOUNDRY ARCHITECTURAL HARDWARE HELPERS (PURE PYTHON, OFFLINE-SAFE!)
# ===========================================================================
def _indc_adapter(b: FoundryBuilder, *, working: bool = False) -> t3.Tier3Adapter:
    return t3.Tier3Adapter(b, INDC_T3_WORKING_PALETTE if working else INDC_T3_PALETTE)


def _indc_dress_foundry_portal_bay(
    b: FoundryBuilder,
    center: tuple[float, float, float],
    *,
    facing: str = "-Y",
    width: float = 5.4,
    height: float = 4.6,
    working: bool = True,
    include_door_leaf: bool = True,
    mfd_tile: str = "cargo_manifest",
) -> None:
    """Grounded 0-8 m gritty foundry portal & utility bay:
    corrugated/armored service door (or open frame), heavy hinges & compression latch,
    overhead sliding track, keypad access panel, recessed MFD bezel, breaker box,
    flanged steam pipe elbow + rotary handwheel valve, grated floor trench & Fresnel strobe."""
    cx, cy, cz = center
    rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
    b.push_xform(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(rot_z, 4, "Z"))
    ad = _indc_adapter(b, working=working)
    pal = INDC_T3_WORKING_PALETTE if working else INDC_T3_PALETTE

    # Overhead heavy sliding blast-door track & rubber pressure seal
    t3.add_sliding_door_track_and_seal(
        ad, center=(0.0, -0.10, height + 0.14), length=width * 0.96,
        track_w=0.22, track_h=0.12, is_overhead=True, palette=pal,
    )
    # Flanking structural knee gusset brackets bracing the portal header
    for sx in (-1.0, 1.0):
        t3.add_gusset_bracket_rib(
            ad, center=(sx * (width * 0.44), -0.18, height - 0.25),
            length=0.52, height=0.46, thick=0.05, flange_w=0.12,
            rot=(0.0, 0.0, 0.0 if sx < 0 else math.pi), palette=pal,
        )
    if include_door_leaf:
        # Gritty corrugated blast-service leaf with twin knuckle hinges + compression latch handle
        t3.add_corrugated_ribbed_sheet_panel(
            ad, center=(0.0, -0.04, height * 0.46), width=width * 0.62, height=height * 0.86,
            depth=0.09, ribs=9, sheet_mat="corrugated" if working else "frame", palette=pal,
        )
        for hz in (height * 0.24, height * 0.68):
            t3.add_hinge_knuckle_pin(
                ad, center=(-width * 0.30, -0.09, hz), length=0.38, leaf_w=0.14,
                knuckle_r=0.032, knuckles=5, palette=pal,
            )
        t3.add_compression_latch_handle(
            ad, center=(width * 0.24, -0.10, height * 0.36), width=0.22, height=0.32,
            depth=0.06, palette=pal,
        )
    # Side security keypad + recessed MFD status monitor + industrial toggle breaker box
    t3.add_keypad_access_terminal(
        ad, center=(width * 0.44, -0.08, 1.45), width=0.24, height=0.34,
        depth=0.065, palette=pal,
    )
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(-width * 0.46, -0.10, 1.75), width=0.62, height=0.44,
        depth=0.09, tile=mfd_tile, hood_depth=0.075, palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        ad, center=(width * 0.46, -0.09, 2.35), width=0.48, height=0.36,
        depth=0.07, cols=5, rows=2, palette=pal,
    )
    # Exposed flanged steam/coolant pipe elbow + rotary handwheel shutoff valve + cable gland box
    t3.add_flanged_pipe_elbow_manifold(
        ad, center=(-width * 0.46, -0.16, 0.85), pipe_r=0.095, bend_r=0.26,
        angle_deg=90.0, bolt_count=8, rot=(0.0, 0.0, 0.0), palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        ad, center=(-width * 0.46, -0.26, 1.12), radius=0.18, spokes=5,
        stem_h=0.18, rot=(math.pi * 0.5, 0.0, 0.0), palette=pal,
    )
    t3.add_cable_gland_junction_box(
        ad, center=(width * 0.46, -0.09, 0.88), width=0.36, height=0.28,
        depth=0.13, glands_bottom=3, glands_side=1, palette=pal,
    )
    # Flush grated floor trench drain & overhead safety strobe beacon
    t3.add_grated_trench_frame(
        ad, center=(0.0, -0.42, 0.04), length=width * 0.72, width=0.52,
        depth=0.08, bar_pitch=0.09, palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        ad, center=(0.0, -0.18, height + 0.36), radius=0.14, height=0.32,
        guard_posts=4, palette=pal,
    )
    b.pop_xform()


def _indc_dress_foundry_manifold_wall(
    b: FoundryBuilder,
    center: tuple[float, float, float],
    *,
    facing: str = "-Y",
    span: float = 10.0,
    working: bool = True,
) -> None:
    """Gritty exterior industrial wall cluster: flanged pipe elbows, rotary handwheels,
    braided hose loom, angled louver exhaust grille, cooling-fin heatsink & riveted patch plates."""
    cx, cy, cz = center
    rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
    b.push_xform(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(rot_z, 4, "Z"))
    ad = _indc_adapter(b, working=working)
    pal = INDC_T3_WORKING_PALETTE if working else INDC_T3_PALETTE

    hs = span * 0.36
    # Twin flanged steam/slurry manifold elbows & shutoff handwheel valves
    for sx in (-1.0, 1.0):
        t3.add_flanged_pipe_elbow_manifold(
            ad, center=(sx * hs, -0.18, 0.0), pipe_r=0.12, bend_r=0.34,
            angle_deg=90.0, bolt_count=8, rot=(0.0, 0.0, 0.0 if sx < 0 else math.pi), palette=pal,
        )
        t3.add_rotary_handwheel_valve(
            ad, center=(sx * hs, -0.32, 0.42), radius=0.22, spokes=5,
            stem_h=0.22, rot=(math.pi * 0.5, 0.0, 0.0), palette=pal,
        )
    # Braided pressure-hose loom bridging across the manifold face
    t3.add_braided_hose_loom(
        ad,
        p0=(-hs * 0.72, -0.12, -0.25),
        p1=(-hs * 0.26, -0.32, -0.62),
        p2=(hs * 0.26, -0.32, -0.62),
        p3=(hs * 0.72, -0.12, -0.25),
        radius=0.045, strands=2, segs=18, ring_segs=10, n_clamps=4, palette=pal,
    )
    # Central louvered vent + cooling-fin heatsink + bolted armor patch plate
    t3.add_angled_louver_vent_grille(
        ad, center=(0.0, -0.10, 0.45), width=min(2.6, span * 0.34), height=1.25,
        depth=0.16, blade_count=8, angle_deg=32.0, palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        ad, center=(-hs * 0.45, -0.14, 1.45), width=1.15, depth=0.26, height=0.68,
        fin_count=14, palette=pal,
    )
    t3.add_recessed_hex_bolt_plate(
        ad, center=(hs * 0.45, -0.06, 1.45), width=1.10, height=0.72,
        thick=0.045, cols=3, rows=2, bolt_r=0.025, palette=pal,
    )
    t3.add_cable_gland_junction_box(
        ad, center=(0.0, -0.12, -0.95), width=0.56, height=0.42, depth=0.18,
        glands_bottom=4, glands_side=2, palette=pal,
    )
    b.pop_xform()


# ===========================================================================
# THE 10 PURPOSE-SCULPTED CORPORATE FOUNDRY MEGACITY MODULES
# ===========================================================================

# 1. `indc_cbd_megapyramid_460m` — THE Iconic Lorville-CBD Obsidian & Bronze Mega-Pyramid!
def build_indc_cbd_megapyramid_460m(b: FoundryBuilder) -> None:
    """210 m x 210 m x 460 m Battered Charcoal-Concrete & Oxidized Bronze Corporate Mega-Pyramid.
    Features massive beveled flying corner buttresses, glowing molten-amber vertical architectural
    light canyons, recessed ventral hangar cleft, horizontal exhaust trenches & crowned executive spire!"""
    # Grounded monumental armored foundation bastion (Z = -28..26 m)
    b.tapered_box(-28.0, 26.0, (226.0, 226.0), (210.0, 210.0), cut0=28.0, cut1=24.0,
                  mat="indc_concrete_dark", bucket="mega")
    # Recessed ventral grand arrival / freighter hangar cleft facing South (-Y) & North (+Y)
    for rot_z in (0.0, math.pi):
        b.push_xform(Matrix.Rotation(rot_z, 4, "Z"))
        # Flanking colossal beveled bronze-clad hangar portal pylons
        for sx in (-1.0, 1.0):
            b.tapered_box(-8.0, 62.0, (28.0, 42.0), (19.0, 30.0), cut0=5.0, cut1=3.5,
                          off0=(sx * 36.0, -104.0), off1=(sx * 32.0, -96.0),
                          mat="indc_concrete_charcoal", bucket="mega")
            b.tapered_box(4.0, 58.0, (6.5, 44.0), (5.0, 32.0), cut0=1.2, cut1=0.9,
                          off0=(sx * 24.0, -104.0), off1=(sx * 22.0, -96.0),
                          mat="indc_bronze_titanium", bucket="shell")
        # Deep shadowed ventral hangar throat & glowing amber approach guides
        b.box((0.0, -96.0, 19.0), (42.0, 28.0, 36.0), "indc_obsidian_armor", bucket="frame")
        b.louver_bank((0.0, -108.5, 29.0), 36.0, 11.0, depth=2.8, n_blades=6, facing="-Y", back_glow="indc_emi_molten")
        b.chamfer_box((0.0, -108.0, 42.0), (58.0, 16.0, 10.0), cut=2.4, mat="indc_obsidian_armor", bucket="mega", axis="X")
        b.box((0.0, -116.2, 39.2), (48.0, 0.8, 1.1), "indc_emi_amber", bucket="raw")
        b.atlas_quad((0.0, -116.3, 44.0), 26.0, 6.2, atlas="signage", region="sector_07_transit", facing="-Y")
        for gx in (-15.0, 15.0):
            b.box((gx, -108.0, 0.8), (1.4, 24.0, 0.7), "indc_emi_amber", bucket="raw")
        # Tier-3 ventral hangar throat flanks (X = ±34 m, keeping central hangar bay 100% unobstructed!)
        ad_p = _indc_adapter(b, working=True)
        for sx in (-1.0, 1.0):
            _indc_dress_foundry_portal_bay(
                b, (sx * 36.0, -114.2, 0.0), facing="-Y", width=5.6, height=4.8,
                working=True, include_door_leaf=True, mfd_tile="cargo_manifest",
            )
            t3.add_telescoping_hydraulic_piston(
                ad_p, p0=(sx * 22.8, -112.0, 1.5), p1=(sx * 21.6, -110.2, 16.0),
                barrel_r=0.45, extend_frac=0.48, stages=2, palette=INDC_T3_PALETTE,
            )
            t3.add_machined_anchor_flange(
                ad_p, center=(sx * 24.0, -112.0, 0.35), outer_r=1.6, inner_r=0.85,
                height=0.55, bolt_count=10, gusset_count=6, palette=INDC_T3_PALETTE,
            )
        b.pop_xform()

    # FOUR COLOSSAL STEPPED TRAPEZOIDAL PYRAMID TIERS (Z = 26..396 m)
    tiers = [
        ( 26.0, 158.0, 206.0, 154.0, 24.0, 18.0, "indc_concrete_charcoal"),
        (170.0, 286.0, 144.0, 102.0, 17.0, 12.5, "indc_obsidian_armor"),
        (296.0, 386.0,  94.0,  62.0, 11.5,  8.0, "indc_concrete_charcoal"),
    ]
    for tidx, (z0, z1, w0, w1, c0, c1, main_mat) in enumerate(tiers):
        # Deep recessed horizontal thermal exhaust shadow collar between tiers
        if tidx > 0:
            z_bot = z0 - 12.0
            b.tapered_box(z_bot, z0 + 1.5, (w0 * 0.90, w0 * 0.90), (w0 * 0.93, w0 * 0.93),
                          cut0=c0 * 0.85, cut1=c0 * 0.85, mat="indc_obsidian_armor", bucket="shell")
            b.tapered_box(z0 - 2.6, z0 + 0.8, (w0 * 1.02, w0 * 1.02), (w0 * 1.01, w0 * 1.01),
                          cut0=c0, cut1=c0, mat="indc_bronze_titanium", bucket="frame")
            b.tapered_box(z_bot + 4.4, z_bot + 6.4, (w0 * 0.945, w0 * 0.945), (w0 * 0.945, w0 * 0.945),
                          cut0=c0 * 0.88, cut1=c0 * 0.88, mat="indc_emi_amber", bucket="raw")
            for rot_i in range(4):
                b.push_xform(Matrix.Rotation(rot_i * math.pi * 0.5, 4, "Z"))
                for lx in (-w0 * 0.24, 0.0, w0 * 0.24):
                    b.louver_bank((lx, -w0 * 0.455, z_bot + 5.8), w0 * 0.20, 7.6, depth=2.2,
                                  n_blades=6, facing="-Y", back_glow="indc_emi_molten")
                b.pop_xform()

        # Primary monolithic battered pyramid core
        b.tapered_box(z0, z1, (w0, w0), (w1, w1), cut0=c0, cut1=c1, mat=main_mat, bucket="mega")

        # All 4 monumental trapezoidal flanks: flanking armor bastions, glowing vertical light canyons,
        # bronze structural ribs, heat-sink fins & 3D panel expansion seams!
        for rot_i in range(4):
            b.push_xform(Matrix.Rotation(rot_i * math.pi * 0.5, 4, "Z"))
            # Twin monumental beveled outer flank armor carapaces framing the recessed central canyon
            for sx in (-1.0, 1.0):
                b.tapered_box(
                    z0 + 3.0, z1 - 3.0,
                    (w0 * 0.31, 9.5), (w1 * 0.31, 7.5),
                    cut0=2.6, cut1=2.0,
                    off0=(sx * w0 * 0.255, -w0 * 0.49), off1=(sx * w1 * 0.255, -w1 * 0.49),
                    mat="indc_obsidian_armor" if tidx != 1 else "indc_concrete_charcoal", bucket="mega",
                )
                # Bold oxidized bronze-titanium vertical spine rib along the inner canyon edge
                b.tapered_box(
                    z0 + 1.5, z1 - 1.5,
                    (w0 * 0.042, 11.5), (w1 * 0.042, 9.0),
                    cut0=0.8, cut1=0.6,
                    off0=(sx * w0 * 0.095, -w0 * 0.495), off1=(sx * w1 * 0.095, -w1 * 0.495),
                    mat="indc_bronze_titanium", bucket="shell",
                )
                # Diagonal/vertical recessed secondary amber slit light carving the outer armor flank!
                b.tapered_box(
                    z0 + 8.0, z1 - 8.0,
                    (1.35, 2.2), (1.05, 1.8),
                    off0=(sx * w0 * 0.255, -w0 * 0.520), off1=(sx * w1 * 0.255, -w1 * 0.520),
                    mat="indc_emi_amber", bucket="raw",
                )

            # Deeply recessed central vertical architectural canyon (bronze curtain glass + horizontal fins + twin molten-amber light channels!)
            b.tapered_box(z0 + 2.0, z1 - 2.0, (w0 * 0.16, 6.2), (w1 * 0.16, 5.2),
                          off0=(0.0, -w0 * 0.488), off1=(0.0, -w1 * 0.488),
                          mat="indc_gunmetal_mech", bucket="shell")
            b.tapered_box(z0 + 4.0, z1 - 4.0, (w0 * 0.105, 2.6), (w1 * 0.105, 2.2),
                          off0=(0.0, -w0 * 0.506), off1=(0.0, -w1 * 0.506),
                          mat="indc_curtain_window_dark", bucket="raw")
            # Signature Lorville glowing molten-amber vertical architectural light canyon edges!
            for lx in (-1.0, 1.0):
                b.tapered_box(z0 + 5.0, z1 - 5.0, (1.55, 1.9), (1.20, 1.6),
                              off0=(lx * w0 * 0.062, -w0 * 0.514), off1=(lx * w1 * 0.062, -w1 * 0.514),
                              mat="indc_emi_amber", bucket="raw")
            # Horizontal structural blast cross-bridges & radiator louver bays inside the central canyon
            n_cross = 4 if tidx == 0 else 3
            for k in range(n_cross):
                tk = (k + 0.5) / n_cross
                cz = z0 + (z1 - z0) * tk
                cw = w0 + (w1 - w0) * tk
                b.chamfer_box((0.0, -cw * 0.518, cz), (cw * 0.17, 3.6, 2.2), cut=0.45,
                              mat="indc_bronze_titanium", bucket="frame")
                b.louver_bank((0.0, -cw * 0.516, cz + 4.4), cw * 0.095, 5.2, depth=1.6, n_blades=5,
                              facing="-Y", back_glow="indc_emi_molten" if k % 2 == 0 else None)
                # Horizontal 3D concrete expansion-seam shadow bands wrapping the flank bastions
                for sx in (-1.0, 1.0):
                    b.box((sx * cw * 0.255, -cw * 0.518, cz), (cw * 0.29, 0.85, 0.72), "indc_gunmetal_mech", bucket="detail")
                    b.box((sx * cw * 0.255, -cw * 0.519, cz + 0.65), (cw * 0.29, 0.75, 0.35), "indc_bronze_titanium", bucket="detail")
            # Mid-height heat-sink fin banks on lower flank shoulders
            if tidx == 0:
                for sx in (-1.0, 1.0):
                    b.heat_sink_fin_bank((sx * w0 * 0.34, -w0 * 0.495, z0 + 28.0), w0 * 0.13, 34.0,
                                         fin_depth=3.2, n_fins=7, facing="-Y")
            b.pop_xform()

    # FOUR COLOSSAL CHAMFERED FLYING CORNER BUTTRESSES (Sweeping Z = -18..372 m!)
    for ci in range(4):
        ang = ci * math.pi * 0.5 + math.pi * 0.25
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        # Lower massive battered concrete-and-obsidian buttress leg
        b.tapered_box(-18.0, 186.0, (28.0, 44.0), (19.0, 28.0), cut0=5.5, cut1=3.8,
                      off0=(0.0, -124.0), off1=(0.0, -86.0), mat="indc_concrete_charcoal", bucket="mega")
        # Oxidized bronze spine crest riding the outer flying buttress edge
        b.tapered_box(-8.0, 182.0, (8.5, 46.5), (6.0, 30.0), cut0=1.6, cut1=1.2,
                      off0=(0.0, -124.5), off1=(0.0, -86.5), mat="indc_bronze_titanium", bucket="shell")
        # Upper tapering armored buttress fin
        b.tapered_box(186.0, 370.0, (17.5, 25.0), (8.0, 12.0), cut0=3.2, cut1=1.6,
                      off0=(0.0, -84.0), off1=(0.0, -45.0), mat="indc_obsidian_armor", bucket="mega")
        # Glowing molten-amber chamfer beacon strip slicing up each flying buttress!
        b.tapered_box(22.0, 355.0, (1.6, 2.2), (1.1, 1.6),
                      off0=(0.0, -138.0), off1=(0.0, -52.5), mat="indc_emi_amber", bucket="raw")
        # Heavy steel space-truss tie-bridges anchoring the flying buttresses to the pyramid core
        for tz, dy_out, dy_in in ((96.0, -104.0, -82.0), (182.0, -84.0, -64.0), (272.0, -64.0, -48.0)):
            b.truss_span((0.0, dy_out, tz), (0.0, dy_in, tz + 8.0), height=5.2, width=6.0, n_bays=4, chord_r=0.44)
        b.pop_xform()

    # CROWNED EXECUTIVE CITADEL & NEEDLE SPIRES (Z = 386..460 m!)
    b.tapered_box(386.0, 396.0, (66.0, 66.0), (72.0, 72.0), cut0=9.5, cut1=11.0,
                  mat="indc_bronze_titanium", bucket="mega")
    b.tapered_box(396.0, 418.0, (56.0, 56.0), (50.0, 50.0), cut0=8.0, cut1=7.2,
                  mat="indc_curtain_window_dark", bucket="raw")
    # Heavy vertical bronze executive window mullions around the 400m penthouse
    ad_top = _indc_adapter(b, working=False)
    for rot_i in range(4):
        b.push_xform(Matrix.Rotation(rot_i * math.pi * 0.5, 4, "Z"))
        for mx in (-16.0, -8.0, 0.0, 8.0, 16.0):
            b.beam((mx, -28.0, 395.0), (mx * 0.88, -25.0, 419.0), 1.4, 2.6, "indc_obsidian_armor", bucket="frame")
        b.atlas_quad((0.0, -35.8, 391.2), 20.0, 4.6, atlas="signage", region="restricted_access", facing="-Y")
        t3.add_cooling_fin_heatsink_block(
            ad_top, center=(-16.0, -34.2, 391.5), width=4.2, depth=0.65, height=2.6,
            fin_count=12, palette=INDC_T3_PALETTE,
        )
        t3.add_recessed_hex_bolt_plate(
            ad_top, center=(16.0, -34.4, 391.5), width=4.0, height=2.6,
            thick=0.14, cols=3, rows=2, bolt_r=0.09, palette=INDC_T3_PALETTE,
        )
        b.pop_xform()
    # Dramatic beveled obsidian executive overhang crown hood (Z = 418..436 m)
    b.tapered_box(418.0, 434.0, (58.0, 58.0), (38.0, 38.0), cut0=8.5, cut1=6.0,
                  mat="indc_obsidian_armor", bucket="mega")
    b.tapered_box(417.0, 419.5, (60.0, 60.0), (60.0, 60.0), cut0=9.0, cut1=9.0,
                  mat="indc_emi_amber", bucket="raw")
    # Central executive spire + 4 flanking lightning masts peaking cleanly at 460 m!
    b.tapered_box(434.0, 444.0, (24.0, 24.0), (14.0, 14.0), cut0=3.5, cut1=2.2,
                  mat="indc_bronze_titanium", bucket="shell")
    b.comms_spire((0.0, 0.0, 444.0), height=16.0, r_base=2.2, mat="indc_obsidian_armor", beacon=True)
    for sx in (-13.0, 13.0):
        for sy in (-13.0, 13.0):
            b.comms_spire((sx, sy, 434.0), height=18.0, r_base=0.95, mat="indc_gunmetal_mech", beacon=True)


# 2. `indc_split_foundry_tower_310m` — Monumental 310 m Asymmetrical Split-Monolith Corporate Tower!
def build_indc_split_foundry_tower_310m(b: FoundryBuilder) -> None:
    """310 m asymmetrical split-monolith corporate foundry tower joined by heavy armored cross-bridges,
    clad in dark board-formed concrete + weathered gunmetal heat-sink ribs + glowing warm slit windows."""
    # Heavy grounded industrial podium (Z = -24..34 m)
    b.tapered_box(-24.0, 34.0, (86.0, 72.0), (78.0, 66.0), cut0=9.0, cut1=7.5,
                  mat="indc_concrete_dark", bucket="mega")
    b.panel_seam_grid((0.0, -33.2, 16.0), 62.0, 26.0, facing="-Y", n_cols=6, n_rows=3)
    b.louver_bank((0.0, -33.6, 12.0), 34.0, 10.0, depth=2.0, n_blades=6, facing="-Y", back_glow="indc_emi_molten")
    # Tier-3 grounded podium portals & coolant valve manifolds (kept flush within podium footprint!)
    for sx in (-22.0, 22.0):
        _indc_dress_foundry_portal_bay(
            b, (sx, -33.4, 0.0), facing="-Y", width=5.2, height=4.4,
            working=True, include_door_leaf=True, mfd_tile="ore_refinery",
        )
    _indc_dress_foundry_manifold_wall(b, (0.0, 33.4, 4.2), facing="+Y", span=14.0, working=True)
    for sx in (-1.0, 1.0):
        _indc_dress_foundry_manifold_wall(b, (sx * 39.2, 0.0, 4.5), facing="+X" if sx > 0 else "-X", span=12.0, working=True)

    # WEST FOUNDRY CORE MONOLITH (taller 310 m shaft at X = -20 m)
    b.tapered_box(34.0, 210.0, (34.0, 56.0), (30.0, 48.0), cut0=4.5, cut1=4.0,
                  off0=(-21.0, 0.0), off1=(-20.0, 0.0), mat="indc_concrete_charcoal", bucket="mega")
    b.tapered_box(210.0, 282.0, (30.0, 48.0), (24.0, 36.0), cut0=4.0, cut1=3.2,
                  off0=(-20.0, 0.0), off1=(-19.0, 2.0), mat="indc_obsidian_armor", bucket="mega")
    # Dramatic slanted blast-hood crown on West core (Z = 282..302 m)
    b.tapered_box(282.0, 298.0, (27.0, 40.0), (16.0, 24.0), cut0=3.5, cut1=2.2,
                  off0=(-19.0, 1.0), off1=(-19.0, 5.0), mat="indc_bronze_titanium", bucket="mega")
    b.comms_spire((-19.0, 5.0, 298.0), height=14.0, r_base=1.35, mat="indc_obsidian_armor", beacon=True)

    # EAST ADMINISTRATIVE BASTION (broader 246 m shaft at X = +20 m)
    b.tapered_box(34.0, 178.0, (34.0, 52.0), (32.0, 46.0), cut0=4.5, cut1=4.2,
                  off0=(21.0, -2.0), off1=(20.0, -2.0), mat="indc_concrete_weathered", bucket="mega")
    b.tapered_box(178.0, 232.0, (34.0, 48.0), (28.0, 38.0), cut0=4.2, cut1=3.5,
                  off0=(20.0, -2.0), off1=(20.0, -4.0), mat="indc_obsidian_armor", bucket="mega")
    b.rooftop_scrubber_yard((20.0, -4.0, 0.0), 22.0, 28.0, 232.0, n_stacks=3, rails=True)
    b.comms_spire((24.0, -8.0, 232.0), height=22.0, r_base=1.05, mat="indc_gunmetal_mech", beacon=True)

    # Deep recessed vertical bronze curtain-glass canyons & weathered gunmetal heat-sink ribs on BOTH shafts
    for cx, z_top, w_y in ((-20.5, 274.0, 50.0), (20.5, 224.0, 46.0)):
        for fy_sign in (-1.0, 1.0):
            # Recessed smoked-bronze opaque window ribbon
            b.box((cx, fy_sign * (w_y * 0.46), 34.0 + (z_top - 34.0) * 0.5),
                  (15.0, 2.2, z_top - 42.0), "indc_curtain_window_dark", bucket="raw")
            # Vertical bronze structural pilasters framing the glazing
            for px in (-9.0, -3.0, 3.0, 9.0):
                b.box((cx + px, fy_sign * (w_y * 0.48), 34.0 + (z_top - 34.0) * 0.5),
                      (1.6, 2.6, z_top - 38.0), "indc_bronze_titanium", bucket="frame")
            # Glowing molten-amber vertical architectural edge slits!
            b.box((cx - 10.2, fy_sign * (w_y * 0.49), 34.0 + (z_top - 34.0) * 0.5),
                  (0.75, 0.95, z_top - 44.0), "indc_emi_amber", bucket="raw")
            # Periodic horizontal armor shadow ledges & heat-sink bands
            for lz in range(62, int(z_top) - 10, 36):
                b.chamfer_box((cx, fy_sign * (w_y * 0.495), float(lz)), (24.0, 3.2, 2.8), cut=0.5,
                              mat="indc_obsidian_armor", bucket="shell")
                b.box((cx, fy_sign * (w_y * 0.515), float(lz) - 1.5), (22.0, 0.65, 0.55), "indc_emi_amber", bucket="raw")
        # Outer flank heat-sink radiator fins + 3D concrete formwork reveal bands
        side_x = cx - 16.5 if cx < 0 else cx + 16.5
        face_s = "-X" if cx < 0 else "+X"
        for rz in (96.0, 168.0):
            if rz + 28.0 < z_top:
                b.heat_sink_fin_bank((side_x, 0.0, rz), 28.0, 44.0, fin_depth=2.4, n_fins=8, facing=face_s)
        for fz in range(52, int(z_top) - 8, 22):
            b.box((side_x - (0.3 if cx < 0 else -0.3), 0.0, float(fz)), (1.1, w_y * 0.86, 0.95), "indc_obsidian_armor", bucket="detail")
            b.box((side_x - (0.5 if cx < 0 else -0.5), 0.0, float(fz) + 0.72), (0.8, w_y * 0.82, 0.40), "indc_bronze_titanium", bucket="detail")

    # FOUR HEAVY ARMORED CROSS-BRIDGES spanning the dramatic central split canyon!
    for bz in (68.0, 126.0, 182.0, 224.0):
        b.chamfer_box((0.0, -2.0, bz), (18.0, 22.0, 9.5), cut=1.6, mat="indc_obsidian_armor", bucket="shell", axis="X")
        b.box((0.0, -13.2, bz), (14.0, 0.8, 4.2), "indc_curtain_window_dark", bucket="raw")
        b.box((0.0,  9.2, bz), (14.0, 0.8, 4.2), "indc_curtain_window_dark", bucket="raw")
        b.truss_span((-9.0, -2.0, bz - 6.8), (9.0, -2.0, bz - 6.8), height=3.2, width=12.0, n_bays=5, chord_r=0.30)
        b.box((0.0, -13.3, bz - 3.6), (14.0, 0.55, 0.55), "indc_emi_amber", bucket="raw")
        b.box((0.0, -13.3, bz + 3.6), (14.0, 0.55, 0.55), "indc_emi_amber", bucket="raw")
    # Vertical external industrial coolant risers inside the split canyon
    for py in (-14.0, 10.0):
        b.tube((-4.5, py, 34.0), (-4.5, py, 226.0), 1.15, "indc_ochre_steel", segs=14, bucket="smooth")
        b.tube(( 4.5, py, 34.0), ( 4.5, py, 226.0), 0.90, "indc_gunmetal_mech", segs=12, bucket="smooth")


# 3. `indc_exhaust_spire_tower_240m` — Brutalist 240 m Thermal Exhaust & Refinery Corporate Tower!
def build_indc_exhaust_spire_tower_240m(b: FoundryBuilder) -> None:
    """240 m brutalist industrial corporate tower crowned with twin armored thermal vent cowls,
    recessed amber furnace vents, external flue pipes & crisp corporate fascia signage."""
    # Massive battered foundation base (Z = -24..44 m)
    b.tapered_box(-24.0, 44.0, (74.0, 66.0), (64.0, 58.0), cut0=8.0, cut1=6.5,
                  mat="indc_concrete_dark", bucket="mega")
    b.atlas_quad((0.0, -30.5, 34.0), 22.0, 5.2, atlas="signage", region="deep_core_bore", facing="-Y")
    b.louver_bank((0.0, -31.8, 16.0), 32.0, 12.0, depth=2.2, n_blades=7, facing="-Y", back_glow="indc_emi_molten")
    # Tier-3 grounded refinery utility bays & flue-gas valve manifolds
    for sx in (-18.0, 18.0):
        _indc_dress_foundry_portal_bay(
            b, (sx, -30.8, 0.0), facing="-Y", width=5.0, height=4.4,
            working=True, include_door_leaf=True, mfd_tile="ore_refinery",
        )
    for sx in (-1.0, 1.0):
        _indc_dress_foundry_manifold_wall(
            b, (sx * 33.8, 0.0, 4.5), facing="+X" if sx > 0 else "-X", span=14.0, working=True,
        )
    _indc_dress_foundry_manifold_wall(b, (0.0, 30.8, 4.5), facing="+Y", span=14.0, working=True)

    # Main tapered brutalist refinery monolith shaft (Z = 44..194 m)
    b.tapered_box(44.0, 134.0, (60.0, 54.0), (52.0, 46.0), cut0=6.5, cut1=5.5,
                  mat="indc_concrete_charcoal", bucket="mega")
    b.tapered_box(134.0, 196.0, (52.0, 46.0), (44.0, 40.0), cut0=5.5, cut1=4.8,
                  mat="indc_obsidian_armor", bucket="mega")

    # Heavy vertical battered buttress pilasters & recessed furnace vent canyons on all 4 sides
    for rot_i in range(4):
        b.push_xform(Matrix.Rotation(rot_i * math.pi * 0.5, 4, "Z"))
        d0 = 27.0 if rot_i % 2 == 0 else 30.0
        d1 = 20.0 if rot_i % 2 == 0 else 22.0
        for sx in (-1.0, 1.0):
            b.tapered_box(42.0, 194.0, (9.5, 7.2), (6.5, 5.5), cut0=1.6, cut1=1.2,
                          off0=(sx * 16.0, -d0), off1=(sx * 12.5, -d1),
                          mat="indc_concrete_weathered", bucket="mega")
            b.tapered_box(44.0, 192.0, (2.2, 8.2), (1.8, 6.2),
                          off0=(sx * 16.0, -d0 - 0.5), off1=(sx * 12.5, -d1 - 0.5),
                          mat="indc_bronze_titanium", bucket="frame")
        # Recessed vertical furnace vent slit + opaque dark window bays
        b.tapered_box(48.0, 188.0, (14.0, 2.6), (11.0, 2.2),
                      off0=(0.0, -d0 + 0.5), off1=(0.0, -d1 + 0.5),
                      mat="indc_curtain_window_dark", bucket="raw")
        for vz in (76.0, 118.0, 160.0):
            t = (vz - 44.0) / 152.0
            dy = -(d0 + (d1 - d0) * t)
            b.louver_bank((0.0, dy - 0.8, vz), 13.0, 9.5, depth=2.0, n_blades=6,
                          facing="-Y", back_glow="indc_emi_molten")
            b.box((0.0, dy - 1.6, vz - 5.5), (15.5, 0.75, 0.65), "indc_emi_amber", bucket="raw")
        b.pop_xform()

    # External heavy flanged industrial flue-gas manifold stacks climbing East & West flanks
    for sx in (-1.0, 1.0):
        for py in (-9.0, 9.0):
            b.tube((sx * 29.0, py, 36.0), (sx * 23.0, py, 192.0), 1.85, "indc_corrugated_rust", segs=16, bucket="smooth")
            for rz in range(56, 188, 22):
                t = (rz - 36.0) / 156.0
                rx = sx * (29.0 - 6.0 * t)
                b.ring((rx, py, float(rz)), 2.35, 1.75, 0.85, "indc_bronze_titanium", segs=16, bucket="detail")

    # TWIN ARMORED THERMAL VENT COWLS CROWNING THE TOWER (Z = 196..240 m!)
    b.chamfer_box((0.0, 0.0, 196.0), (48.0, 44.0, 6.5), cut=5.0, mat="indc_bronze_titanium", bucket="mega")
    b.atlas_quad((0.0, -22.2, 196.2), 18.0, 4.2, atlas="signage", region="danger_high_voltage", facing="-Y")
    for sx in (-12.5, 12.5):
        # Sweeping beveled exhaust stack casing
        b.tapered_box(198.0, 232.0, (19.0, 28.0), (16.0, 22.0), cut0=2.8, cut1=2.2,
                      off0=(sx, 0.0), off1=(sx, 2.0), mat="indc_obsidian_armor", bucket="mega")
        # Angled overhanging armored blast cowl hood shielding the glowing incinerator throat!
        b.chamfer_box((sx, 2.5, 234.5), (18.5, 25.0, 7.5), cut=2.6, mat="indc_bronze_titanium",
                      bucket="mega", rot=(math.radians(16.0), 0.0, 0.0))
        # Recessed molten-orange thermal furnace glow + heavy exhaust louvers
        b.louver_bank((sx, -10.5, 218.0), 12.5, 16.0, depth=2.6, n_blades=7, facing="-Y", back_glow="indc_emi_molten")
        b.cylinder((sx, 1.5, 231.0), 5.6, 2.2, "indc_emi_molten", segs=22, bucket="raw")
        b.ring((sx, 1.5, 232.5), 6.8, 5.2, 1.8, "indc_gunmetal_mech", segs=22, bucket="detail")
    b.comms_spire((0.0, 6.0, 199.0), height=41.0, r_base=1.4, mat="indc_obsidian_armor", beacon=True)


# 4. `indc_battered_wing_monolith_150m` — Sweeping 150 m Canted Dark-Slate & Bronze Corporate HQ!
def build_indc_battered_wing_monolith_150m(b: FoundryBuilder) -> None:
    """150 m canted dark-slate & oxidized-bronze corporate headquarters with dramatic beveled overhang hood,
    deep recessed bronze-tinted curtain glazing, 3D panel expansion seams & industrial rooftop deck."""
    # Grounded heavy concrete arrival plinth (Z = -22..18 m)
    b.tapered_box(-22.0, 18.0, (98.0, 64.0), (92.0, 58.0), cut0=9.0, cut1=7.5,
                  mat="indc_concrete_dark", bucket="mega")
    b.panel_seam_grid((0.0, -29.2, 9.0), 74.0, 15.0, facing="-Y", n_cols=7, n_rows=2)
    # Tier-3 armored corporate security portals & rear coolant valve wall on arrival plinth
    for sx in (-22.0, 22.0):
        _indc_dress_foundry_portal_bay(
            b, (sx, -29.6, 0.0), facing="-Y", width=5.6, height=4.6,
            working=False, include_door_leaf=True, mfd_tile="flight_departures",
        )
    _indc_dress_foundry_manifold_wall(b, (0.0, 29.6, 4.2), facing="+Y", span=16.0, working=True)

    # Sweeping canted main corporate body leaning forward toward -Y (Z = 18..106 m)
    b.tapered_box(18.0, 106.0, (86.0, 52.0), (88.0, 56.0), cut0=8.0, cut1=8.5,
                  off0=(0.0, 0.0), off1=(0.0, -6.0), mat="indc_concrete_charcoal", bucket="mega")

    # Deep recessed opaque bronze-smoked window facade with vertical oxidized-bronze exoskeleton fins
    b.tapered_box(22.0, 102.0, (62.0, 4.0), (64.0, 4.0),
                  off0=(0.0, -25.0), off1=(0.0, -32.2), mat="indc_curtain_window_dark", bucket="raw")
    for mx in (-26.0, -17.3, -8.7, 0.0, 8.7, 17.3, 26.0):
        b.beam((mx, -26.2, 20.0), (mx, -33.6, 104.0), 1.65, 3.4, "indc_bronze_titanium", bucket="frame")
    # Horizontal sun-breaker blast louvers across the curtain glass
    for fz in range(30, 100, 10):
        t = (fz - 18.0) / 88.0
        dy = -26.5 - 6.8 * t
        b.box((0.0, dy, float(fz)), (64.0, 2.2, 0.65), "indc_obsidian_armor", bucket="detail")
    # Flanking monumental beveled bronze-clad armor wing cheeks + vertical amber chamfer lights!
    for sx in (-1.0, 1.0):
        b.tapered_box(16.0, 112.0, (16.0, 56.0), (15.0, 62.0), cut0=3.0, cut1=3.0,
                      off0=(sx * 39.0, 0.0), off1=(sx * 40.0, -6.5), mat="indc_obsidian_armor", bucket="mega")
        b.beam((sx * 32.2, -26.8, 22.0), (sx * 33.2, -34.2, 104.0), 0.72, 1.0, "indc_emi_amber", bucket="raw")
        b.heat_sink_fin_bank((sx * 47.2, -2.0, 60.0), 34.0, 58.0, fin_depth=2.2, n_fins=8,
                             facing="+X" if sx > 0 else "-X")

    # DRAMATIC BEVELED OVERHANG BLAST HOOD CROWNING THE UPPER THIRD (Z = 104..148 m!)
    b.tapered_box(104.0, 128.0, (94.0, 66.0), (96.0, 72.0), cut0=10.0, cut1=11.0,
                  off0=(0.0, -8.0), off1=(0.0, -12.0), mat="indc_obsidian_armor", bucket="mega")
    b.tapered_box(128.0, 148.0, (96.0, 72.0), (72.0, 50.0), cut0=11.0, cut1=7.5,
                  off0=(0.0, -12.0), off1=(0.0, -4.0), mat="indc_bronze_titanium", bucket="mega")
    # Glowing molten-amber chamfer underside soffit light & executive brow visor
    b.box((0.0, -46.5, 118.0), (66.0, 2.4, 11.0), "indc_curtain_window_dark", bucket="raw")
    b.box((0.0, -41.5, 104.5), (78.0, 1.1, 1.0), "indc_emi_amber", bucket="raw")
    b.atlas_quad((0.0, -47.8, 127.5), 24.0, 5.2, atlas="signage", region="sector_07_transit", facing="-Y")
    b.rooftop_scrubber_yard((0.0, -4.0, 0.0), 54.0, 34.0, 148.0, n_stacks=3, rails=True)
    for sx in (-26.0, 26.0):
        b.comms_spire((sx, -14.0, 148.0), height=18.0, r_base=0.9, mat="indc_gunmetal_mech", beacon=True)


# 5. `indc_double_wide_customs_hall_80m` — Unified Double-Wide 110 m x 68 m x 80 m Trade & Freight Ministry Hall!
def build_indc_double_wide_customs_hall_80m(b: FoundryBuilder) -> None:
    """Unified double-wide 110 m x 68 m x 80 m brutalist Trade & Freight Ministry Hall (ZERO side-by-side seam!)
    with colossal battered stone-concrete colonnade piers & recessed amber-lit entry canyon."""
    # ONE continuous grounded terraced plinth (Z = -20..8 m)
    b.tapered_box(-20.0, 8.0, (118.0, 76.0), (112.0, 70.0), cut0=9.0, cut1=8.0,
                  mat="indc_concrete_dark", bucket="mega")
    # Stepped grand civic concrete entrance stair terrace facing -Y
    for si in range(5):
        b.box((0.0, -34.0 - si * 1.8, 7.2 - si * 1.4), (54.0 + si * 4.0, 2.2, 1.4),
              "indc_concrete_weathered", bucket="frame")

    # ONE unified monumental hall core (Z = 8..68 m)
    b.tapered_box(8.0, 68.0, (106.0, 62.0), (98.0, 56.0), cut0=8.0, cut1=7.0,
                  mat="indc_concrete_charcoal", bucket="mega")
    # Deeply recessed amber-lit central grand entry canyon
    b.box((0.0, -29.5, 28.0), (46.0, 10.0, 38.0), "indc_obsidian_armor", bucket="shell")
    b.box((0.0, -26.0, 28.0), (40.0, 2.0, 34.0), "indc_curtain_window_dark", bucket="raw")
    for gx in (-19.0, 19.0):
        b.box((gx, -30.0, 28.0), (1.1, 1.2, 34.0), "indc_emi_amber", bucket="raw")
    b.box((0.0, -30.5, 46.2), (42.0, 1.4, 1.1), "indc_emi_amber", bucket="raw")
    # Tier-3 customs freight portals flanking central entrance terrace (steps X = -27..+27 m stay 100% clear!)
    ad_c = _indc_adapter(b, working=False)
    for sx in (-1.0, 1.0):
        _indc_dress_foundry_portal_bay(
            b, (sx * 38.0, -31.2, 8.0), facing="-Y", width=5.2, height=4.4,
            working=False, include_door_leaf=True, mfd_tile="cargo_manifest",
        )
        _indc_dress_foundry_manifold_wall(
            b, (sx * 52.4, 0.0, 12.5), facing="+X" if sx > 0 else "-X", span=14.0, working=True,
        )
        for px_f in (20.0, 32.0, 44.0):
            t3.add_machined_anchor_flange(
                ad_c, center=(sx * px_f, -31.5, 8.2), outer_r=2.2, inner_r=1.1,
                height=0.52, bolt_count=10, gusset_count=6, palette=INDC_T3_PALETTE,
            )

    # TEN COLOSSAL BATTERED STONE-CONCRETE COLONNADE PIERS framing front (-Y) & rear (+Y)!
    for fy_sign in (-1.0, 1.0):
        for px in (-44.0, -32.0, -20.0, 20.0, 32.0, 44.0):
            b.tapered_box(6.0, 64.0, (6.4, 10.5), (4.6, 7.2), cut0=1.2, cut1=0.9,
                          off0=(px, fy_sign * 31.5), off1=(px, fy_sign * 29.0),
                          mat="indc_concrete_weathered", bucket="mega")
            b.tapered_box(8.0, 62.0, (1.8, 11.2), (1.4, 7.8),
                          off0=(px, fy_sign * 31.8), off1=(px, fy_sign * 29.3),
                          mat="indc_bronze_titanium", bucket="frame")
        # Recessed louver bays between flanking colonnade piers
        for lx in (-38.0, -26.0, 26.0, 38.0):
            b.louver_bank((lx, fy_sign * 29.2, 36.0), 6.2, 32.0, depth=1.8, n_blades=10,
                          facing="-Y" if fy_sign < 0 else "+Y")

    # Monumental cantilevered oxidized-bronze & obsidian entablature cornice hood (Z = 64..80 m)
    b.tapered_box(64.0, 74.0, (110.0, 68.0), (114.0, 72.0), cut0=9.5, cut1=10.5,
                  mat="indc_obsidian_armor", bucket="mega")
    b.tapered_box(74.0, 80.0, (114.0, 72.0), (104.0, 62.0), cut0=10.5, cut1=8.5,
                  mat="indc_bronze_titanium", bucket="mega")
    b.box((0.0, -36.2, 69.5), (96.0, 0.85, 0.85), "indc_emi_amber", bucket="raw")
    b.atlas_quad((0.0, -35.8, 56.0), 26.0, 5.8, atlas="signage", region="hangar_bay_01", facing="-Y")
    b.rooftop_scrubber_yard((0.0, 0.0, 0.0), 82.0, 44.0, 80.0, n_stacks=4, rails=True)


# 6. `indc_stepped_workers_block_96m` — Gritty Terraced Industrial-Residential Workers' Block!
def build_indc_stepped_workers_block_96m(b: FoundryBuilder) -> None:
    """96 m gritty terraced mid-rise industrial-residential block with heavy recessed shutter galleries,
    bolted external mechanical risers, warm sodium corridor slits & rooftop scrubber stacks."""
    b.tapered_box(-20.0, 8.0, (82.0, 62.0), (76.0, 56.0), cut0=6.5, cut1=5.5,
                  mat="indc_concrete_dark", bucket="mega")

    # Three stepped brutalist concrete residential ziggurat tiers
    tiers = [
        ( 8.0, 38.0, 74.0, 54.0, "indc_concrete_charcoal"),
        (38.0, 66.0, 62.0, 46.0, "indc_concrete_weathered"),
        (66.0, 92.0, 50.0, 38.0, "indc_concrete_charcoal"),
    ]
    for tidx, (z0, z1, wx, wy, mat_t) in enumerate(tiers):
        b.tapered_box(z0, z1, (wx, wy), (wx - 2.5, wy - 2.0), cut0=4.5, cut1=4.0,
                      mat=mat_t, bucket="mega")
        # Heavy recessed shutter galleries & warm sodium corridor slits on front (-Y) & back (+Y)
        n_floors = 3
        for fi in range(n_floors):
            fz = z0 + 5.0 + fi * ((z1 - z0 - 8.0) / max(1, n_floors - 1))
            for fy_s in (-1.0, 1.0):
                b.box((0.0, fy_s * (wy * 0.48), fz), (wx * 0.78, 2.2, 3.8), "indc_obsidian_armor", bucket="frame")
                b.box((0.0, fy_s * (wy * 0.49), fz), (wx * 0.72, 1.0, 2.4), "indc_curtain_window_dark", bucket="raw")
                # Angled corrugated-rust weather hood baffles over the workers' gallery windows
                b.box((0.0, fy_s * (wy * 0.505), fz + 1.8), (wx * 0.76, 2.0, 0.55),
                      "indc_corrugated_rust", bucket="detail", rot=(math.radians(fy_s * 18.0), 0.0, 0.0))
                if fi == 1:
                    b.box((0.0, fy_s * (wy * 0.502), fz - 1.5), (wx * 0.70, 0.45, 0.40), "indc_emi_sodium", bucket="raw")
        # Heavy perimeter terrace safety railings & parapet cap
        b.chamfer_box((0.0, 0.0, z1 + 0.6), (wx - 1.2, wy - 1.0, 1.4), cut=4.0, mat="indc_obsidian_armor", bucket="frame")
        # Bolted external vertical mechanical ventilation & waste risers along East & West flanks
        for sx in (-1.0, 1.0):
            rx = sx * (wx * 0.50 + 0.8)
            for py in (-wy * 0.24, 0.0, wy * 0.24):
                b.tube((rx, py, z0), (rx, py, z1 + 1.5), 0.85, "indc_corrugated_rust", segs=12, bucket="smooth")
                b.box((rx - sx * 0.6, py, 0.5 * (z0 + z1)), (1.4, 2.2, 1.1), "indc_gunmetal_mech", bucket="detail")
    # Rooftop atmospheric scrubber stacks & industrial filter silos (peaking ~102 m)
    b.rooftop_scrubber_yard((0.0, 0.0, 0.0), 40.0, 28.0, 92.0, n_stacks=4, rails=True)
    b.atlas_quad((0.0, -27.2, 35.5), 16.0, 3.8, atlas="signage", region="restricted_access", facing="-Y")
    # Tier-3 gritty working-class ground service portals, corroded patch plates & waste-riser manifolds!
    for sx in (-16.0, 16.0):
        _indc_dress_foundry_portal_bay(
            b, (sx, -28.0, 0.0), facing="-Y", width=4.8, height=4.0,
            working=True, include_door_leaf=True, mfd_tile="ore_refinery",
        )
    _indc_dress_foundry_manifold_wall(b, (0.0, 28.0, 3.8), facing="+Y", span=14.0, working=True)
    ad_w = _indc_adapter(b, working=True)
    for sx in (-1.0, 1.0):
        _indc_dress_foundry_manifold_wall(
            b, (sx * 37.6, 0.0, 4.0), facing="+X" if sx > 0 else "-X", span=12.0, working=True,
        )
        t3.add_corrugated_ribbed_sheet_panel(
            ad_w, center=(sx * 24.0, -27.1, 14.0), width=4.6, height=3.2, depth=0.14,
            ribs=10, sheet_mat="corrugated", palette=INDC_T3_WORKING_PALETTE,
        )


# 7. `indc_heavy_transit_viaduct_64m` — Heavy Battered Concrete & Steel Freight-and-Commuter Maglev Viaduct!
def build_indc_heavy_transit_viaduct_64m(b: FoundryBuilder) -> None:
    """64 m battered concrete & gunmetal elevated heavy freight-and-commuter maglev viaduct on heavy
    chamfered portal piers with warm amber underside track lighting & overhead catenary gantries."""
    deck_z = 22.0
    # Heavy brutalist trapezoidal concrete box-girder deck
    girder_yz = [
        (-6.8, deck_z - 4.4), (-11.2, deck_z - 1.4), (-11.8, deck_z + 2.2), (-10.2, deck_z + 2.2),
        (-9.6, deck_z + 0.0), (  9.6, deck_z + 0.0), ( 10.2, deck_z + 2.2), ( 11.8, deck_z + 2.2),
        (11.2, deck_z - 1.4), (  6.8, deck_z - 4.4),
    ]
    b.extrude_poly(girder_yz, 64.2, axis="X", center=(0.0, 0.0, 0.0), mat="indc_concrete_weathered", bucket="mega")
    # Bolted oxidized-bronze expansion-joint collar ribs every 16 m
    for sx in (-24.0, -8.0, 8.0, 24.0):
        b.extrude_poly(girder_yz, 0.72, axis="X", center=(sx, 0.0, 0.0), mat="indc_bronze_titanium", bucket="frame")
    # Heavy underslung Warren steel space-truss keel + warm amber underside track lighting!
    b.truss_span((-31.0, 0.0, deck_z - 5.8), (31.0, 0.0, deck_z - 5.8), height=2.8, width=9.6, n_bays=12, chord_r=0.30)
    for sy in (-5.6, 5.6):
        b.box((0.0, sy, deck_z - 4.55), (62.0, 0.52, 0.42), "indc_emi_amber", bucket="raw")

    # Twin heavy freight & commuter maglev guideway beds + glowing amber rail filaments
    b.box((0.0, 0.0, deck_z + 0.14), (64.2, 18.8, 0.30), "indc_obsidian_armor", bucket="frame")
    b.chamfer_box((0.0, 0.0, deck_z + 0.85), (64.2, 2.0, 1.4), cut=0.32, mat="indc_bronze_titanium", bucket="frame", axis="X")
    for cx_i in range(-30, 32, 3):
        for ty in (-5.4, 5.4):
            b.chamfer_box((float(cx_i), ty, deck_z + 0.40), (1.2, 3.2, 0.26), cut=0.06, mat="indc_gunmetal_mech", bucket="detail")
    for ry in (-6.4, -4.4, 4.4, 6.4):
        b.box((0.0, ry, deck_z + 0.44), (64.2, 0.38, 0.26), "indc_emi_amber", bucket="raw")
    for sy in (-11.4, 11.4):
        b.box((0.0, sy, deck_z + 0.2), (64.0, 0.36, 0.48), "indc_emi_amber", bucket="raw")

    # Overhead heavy industrial signal/catenary portal arches along the track
    ad_v = _indc_adapter(b, working=True)
    for gx in (-16.0, 16.0):
        for sy in (-10.8, 10.8):
            b.beam((gx, sy, deck_z + 1.8), (gx, sy * 0.90, deck_z + 8.2), 0.72, 0.85, "indc_obsidian_armor", bucket="frame")
            t3.add_cable_gland_junction_box(
                ad_v, center=(gx, sy - (0.55 if sy > 0 else -0.55), deck_z + 3.2),
                width=0.52, height=0.40, depth=0.18, glands_bottom=3, glands_side=1,
                rot=(0.0, 0.0, 0.0 if sy > 0 else math.pi), palette=INDC_T3_WORKING_PALETTE,
            )
            t3.add_gusset_bracket_rib(
                ad_v, center=(gx, sy - (0.65 if sy > 0 else -0.65), deck_z + 7.4),
                length=0.72, height=0.62, thick=0.07, flange_w=0.18,
                rot=(0.0, 0.0, math.pi * 0.5 if sy > 0 else -math.pi * 0.5), palette=INDC_T3_PALETTE,
            )
        b.chamfer_box((gx, 0.0, deck_z + 8.4), (1.2, 20.6, 1.1), cut=0.22, mat="indc_bronze_titanium", bucket="frame")
        b.box((gx, 0.0, deck_z + 7.7), (0.55, 16.0, 0.35), "indc_emi_sodium", bucket="raw")
        # Trackside warning strobe beacons & braided overhead signal cable loom
        for sy_s in (-7.2, 7.2):
            t3.add_fresnel_strobe_beacon(
                ad_v, center=(gx, sy_s, deck_z + 9.05), radius=0.18, height=0.38,
                guard_posts=4, palette=INDC_T3_PALETTE,
            )
    t3.add_braided_hose_loom(
        ad_v,
        p0=(-16.0, 0.0, deck_z + 7.9),
        p1=(-6.0, 0.0, deck_z + 6.9),
        p2=(6.0, 0.0, deck_z + 6.9),
        p3=(16.0, 0.0, deck_z + 7.9),
        radius=0.09, strands=2, segs=20, ring_segs=10, n_clamps=5, palette=INDC_T3_PALETTE,
    )

    # HEAVY CHAMFERED PORTAL PIERS (massive battered concrete A-frame bents descending to Z = -24 m!)
    for px in (-18.0, 18.0):
        for sy in (-1.0, 1.0):
            b.tapered_box(-24.0, deck_z - 3.6, (8.2, 7.6), (5.8, 5.4), cut0=1.6, cut1=1.2,
                          off0=(px, sy * 9.5), off1=(px, sy * 6.4), mat="indc_concrete_charcoal", bucket="mega")
            b.box((px, sy * 9.2, 4.0), (6.4, 1.2, 14.0), "indc_bronze_titanium", bucket="frame")
            # Tier-3 pier anchor collar, cooling-fin transformer & breaker cabinet (kept inside pier X/Y/Z bounds!)
            t3.add_machined_anchor_flange(
                ad_v, center=(px, sy * 8.4, 0.25), outer_r=2.1, inner_r=1.1,
                height=0.48, bolt_count=10, gusset_count=6, palette=INDC_T3_PALETTE,
            )
            t3.add_industrial_toggle_breaker_panel(
                ad_v, center=(px, sy * 9.85, 2.2), width=0.68, height=0.52, depth=0.10,
                cols=5, rows=2, rot=(0.0, 0.0, math.pi if sy > 0 else 0.0), palette=INDC_T3_WORKING_PALETTE,
            )
        # Heavy battered crosshead beam uniting the twin portal legs
        b.chamfer_box((px, 0.0, deck_z - 5.2), (7.6, 18.5, 4.2), cut=1.1, mat="indc_obsidian_armor", bucket="mega")
        t3.add_cooling_fin_heatsink_block(
            ad_v, center=(px, -9.35, deck_z - 5.2), width=3.4, depth=0.45, height=2.2,
            fin_count=14, palette=INDC_T3_PALETTE,
        )


# 8. `indc_unified_spaceport_trench_180m` — ONE Unified 180 m x 96 m Teasa-Style Heavy Landing Trench!
def build_indc_unified_spaceport_trench_180m(b: FoundryBuilder) -> None:
    """ONE unified 188 m x 98 m sunken/armored Heavy Industrial Spaceport Landing Trench (ZERO stitched narrow slabs!)
    with 3 integrated octagonal PAD 01 freighter decks (ZERO helicopter 'H'!), towering 25 m flanking armored
    blast-deflector walls, 2 overhead heavy cargo gantry bridges, recessed exhaust louvers & docking collars."""
    # ONE massive continuous armored spaceport trench foundation slab (188m wide x 98m deep!)
    b.tapered_box(-7.5, -0.05, (180.0, 88.0), (192.0, 100.0), cut0=12.0, cut1=14.0,
                  off0=(0.0, -8.0), off1=(0.0, -8.0), mat="indc_concrete_dark", bucket="mega")
    # Dark industrial basalt/concrete tarmac apron inset cleanly across the full wide deck
    b.chamfer_box((0.0, -10.0, -0.02), (180.0, 86.0, 0.22), cut=11.0, mat="indc_concrete_charcoal", bucket="frame")

    # Sweeping armored waterfront prow coping (-Y = -58 m) with recessed exhaust culverts & amber guide edge!
    b.chamfer_box((0.0, -57.8, -1.6), (168.0, 4.6, 3.8), cut=0.95, mat="indc_obsidian_armor", bucket="mega", axis="X")
    b.box((0.0, -60.2, -0.75), (162.0, 0.55, 0.55), "indc_emi_amber", bucket="raw")
    for lx in (-64.0, -32.0, 0.0, 32.0, 64.0):
        b.louver_bank((lx, -58.8, -4.0), 22.0, 3.2, depth=1.4, n_blades=5, facing="-Y", back_glow="indc_emi_molten")

    # Under-deck heavy steel Warren trusses & 4 colossal battered harbor piers descending to Z = -34 m!
    b.truss_span((-86.0, -40.0, -9.8), (86.0, -40.0, -9.8), height=4.8, width=10.5, n_bays=18, chord_r=0.40)
    b.truss_span((-86.0,   2.0, -9.8), (86.0,   2.0, -9.8), height=4.8, width=10.5, n_bays=18, chord_r=0.40)
    for px in (-68.0, -22.0, 22.0, 68.0):
        b.tapered_box(-34.0, -7.2, (16.0, 24.0), (12.0, 17.0), cut0=3.2, cut1=2.4,
                      off0=(px, -36.0), off1=(px, -40.0), mat="indc_concrete_dark", bucket="mega")
        b.beam((px, -22.0, -24.0), (px, -52.0, -6.4), 5.6, 5.6, "indc_bronze_titanium", bucket="mega")
        b.tapered_box(-34.0, -7.2, (17.0, 22.0), (13.0, 17.0), cut0=3.2, cut1=2.4,
                      off0=(px, 14.0), off1=(px, 14.0), mat="indc_concrete_dark", bucket="mega")

    # 3 INTEGRATED OCTAGONAL HEAVY FREIGHTER PAD DECKS (ZERO helicopter 'H'!)
    ad_sp = _indc_adapter(b, working=True)
    for idx, (px, py, pad_sz) in enumerate((
        (-56.0, -12.0, 32.0),  # PAD 01 West (Hero window vista for Shot 3!)
        (  0.0, -14.0, 36.0),  # PAD 02 Center
        ( 56.0, -12.0, 32.0),  # PAD 03 East (Hero low-angle scale proof for Shot 2!)
    )):
        # Heavy octagonal gunmetal blast bezel flush with the trench deck
        b.chamfer_box((px, py, 0.04), (pad_sz + 4.2, pad_sz + 4.2, 0.28), cut=(pad_sz + 4.2) * 0.24,
                      mat="indc_gunmetal_mech", bucket="frame")
        # Real UV-mapped Sci-Fi Octagonal Pad Deck (`make_scifi_pad_material`, ZERO 'H'!)
        b.pad_deck_quad((px, py, 0.18), pad_sz - 0.8, mat="indc_pad_deck")
        # Angled armored corner blast curbs & recessed molten-amber guidance strips
        for rot_i in range(4):
            a = rot_i * math.pi * 0.5 + math.pi * 0.25
            b.push_xform(Matrix.Translation(Vector((px, py, 0.0))) @ Matrix.Rotation(a, 4, "Z"))
            b.chamfer_box((0.0, -(pad_sz * 0.5 + 2.5), 0.44), (pad_sz * 0.34, 1.7, 0.78), cut=0.22,
                          mat="indc_obsidian_armor", bucket="detail", axis="X")
            b.box((0.0, -(pad_sz * 0.5 + 1.6), 0.46), (pad_sz * 0.26, 0.30, 0.26),
                  "indc_emi_molten" if idx == 1 else "indc_emi_amber", bucket="raw")
            # Flush tie-down D-ring recess outside pad clear zone (Z = 0.08 m, pad deck stays 100% clear!)
            t3.add_tie_down_d_ring_recess(
                ad_sp, center=(0.0, -(pad_sz * 0.5 + 3.9), 0.08), size=0.68, depth=0.10,
                ring_r=0.19, palette=INDC_T3_WORKING_PALETTE,
            )
            b.pop_xform()
        # Angled hydraulic jet-blast deflector shield along the rear (+Y) lip of each pad
        b.chamfer_box((px, py + pad_sz * 0.5 + 4.5, 1.8), (18.0, 2.2, 3.8), cut=0.32,
                      mat="indc_ochre_steel", bucket="frame", rot=(math.radians(-32.0), 0.0, 0.0))
        # Twin Tier-3 telescoping hydraulic shock pistons bracing the rear of the jet-blast deflector!
        for hx_off in (-5.8, 5.8):
            t3.add_telescoping_hydraulic_piston(
                ad_sp,
                p0=(px + hx_off, py + pad_sz * 0.5 + 7.2, 0.16),
                p1=(px + hx_off, py + pad_sz * 0.5 + 4.9, 2.55),
                barrel_r=0.22, extend_frac=0.48, stages=2, palette=INDC_T3_PALETTE,
            )
        b.box((px, py + pad_sz * 0.5 + 12.0, 0.14), (5.2, 16.0, 0.08), "indc_concrete_weathered", bucket="detail")
        b.box((px, py + pad_sz * 0.5 + 12.0, 0.20), (0.42, 14.5, 0.06), "indc_emi_amber", bucket="raw")
        # Flush grated tarmac trench drain beside the rear taxi lane (off pad deck!)
        t3.add_grated_trench_frame(
            ad_sp, center=(px + 5.2, py + pad_sz * 0.5 + 12.0, 0.06), length=8.0, width=0.68,
            depth=0.09, bar_pitch=0.14, rot=(0.0, 0.0, math.pi * 0.5), palette=INDC_T3_WORKING_PALETTE,
        )

    # TOWERING FLANKING ARMORED BLAST-DEFLECTOR TRENCH WALLS (X = ±92 m, H = 25 m!)
    for sx in (-1.0, 1.0):
        wx = sx * 92.0
        face_in = "-X" if sx > 0 else "+X"
        # Colossal battered charcoal-concrete blast wall running full depth of trench (Y = -44..+36 m)
        b.tapered_box(0.0, 25.0, (11.5, 82.0), (7.6, 78.0), cut0=1.8, cut1=1.4,
                      off0=(wx, -4.0), off1=(wx + sx * 1.4, -4.0), mat="indc_concrete_charcoal", bucket="mega")
        # Heavy bronze overhanging blast parapet cap
        b.chamfer_box((wx + sx * 1.2, -4.0, 25.8), (9.2, 80.0, 2.4), cut=0.65,
                      mat="indc_bronze_titanium", bucket="shell", axis="Y")
        # 5 colossal inclined interior concrete & bronze buttress ribs + recessed molten exhaust louvers!
        for ry in (-36.0, -18.0, 0.0, 18.0, 32.0):
            b.tapered_box(0.0, 25.2, (5.5, 4.2), (3.4, 3.2), cut0=0.8, cut1=0.6,
                          off0=(wx - sx * 5.2, ry), off1=(wx - sx * 3.0, ry),
                          mat="indc_obsidian_armor", bucket="shell")
            b.beam((wx - sx * 7.6, ry, 0.4), (wx - sx * 4.4, ry, 24.8), 1.0, 1.8, "indc_bronze_titanium", bucket="frame")
        for ly in (-27.0, -9.0, 9.0):
            b.louver_bank((wx - sx * 5.0, ly, 12.5), 11.5, 8.5, depth=1.6, n_blades=6,
                          facing=face_in, back_glow="indc_emi_molten")
            b.box((wx - sx * 5.2, ly, 18.2), (0.65, 11.0, 0.60), "indc_emi_amber", bucket="raw")
        # Elevated inspection catwalk gallery cantilevered along the inside of the blast wall (Z = 8.2 m)
        b.box((wx - sx * 7.2, -6.0, 8.2), (3.6, 70.0, 0.42), "indc_gunmetal_mech", bucket="frame")
        b.safety_rail_run((wx - sx * 8.8, -40.0, 8.4), (wx - sx * 8.8, 28.0, 8.4))
        # High-visibility `HANGAR BAY 01` & `MAG-LOCK DECK` illuminated signage plates on the blast walls!
        b.atlas_quad((wx - sx * 5.4, -22.0, 17.8), 13.5, 3.3, atlas="signage",
                     region="hangar_bay_01" if sx > 0 else "mag_lock_deck", facing=face_in)
        # Flanged pressurized fuel & exhaust pipes hugging the trench wall
        for pz in (3.2, 5.0):
            b.tube((wx - sx * 6.2, -40.0, pz), (wx - sx * 6.2, 30.0, pz), 0.48, "indc_ochre_steel", segs=12, bucket="smooth")

    # REAR NORTH ARMORED FLIGHT-OPS CONCOURSE TERRACE (Y = +34 m, low 9 m height so Mega-Pyramid looms unobstructed!)
    b.tapered_box(0.0, 9.2, (186.0, 16.0), (182.0, 13.0), cut0=2.2, cut1=1.8,
                  off0=(0.0, 34.0), off1=(0.0, 34.5), mat="indc_concrete_weathered", bucket="mega")
    b.box((0.0, 26.8, 8.8), (168.0, 0.65, 0.65), "indc_emi_amber", bucket="raw")
    for dx, reg in ((-56.0, "hangar_bay_01"), (0.0, "sector_07_transit"), (56.0, "mag_lock_deck")):
        # Armored freight docking collar alcoves behind each pad
        b.chamfer_box((dx, 26.5, 4.6), (18.0, 4.2, 8.2), cut=0.8, mat="indc_obsidian_armor", bucket="shell", axis="Y")
        b.louver_bank((dx, 24.4, 4.0), 12.0, 4.8, depth=1.2, n_blades=5, facing="-Y")
        b.atlas_quad((dx, 24.2, 7.6), 11.0, 2.6, atlas="signage", region=reg, facing="-Y")
        # Tier-3 fuel manifold elbows, handwheel shutoff valves, braided refueling hoses & strobes!
        _indc_dress_foundry_manifold_wall(b, (dx, 24.2, 2.2), facing="-Y", span=14.0, working=True)
        t3.add_fresnel_strobe_beacon(
            ad_sp, center=(dx, 24.4, 8.95), radius=0.22, height=0.45,
            guard_posts=4, palette=INDC_T3_PALETTE,
        )
    # Twin compact flight-ops control pylons at the rear corners (X = ±84 m, Y = +32 m)
    for sx, reg_u in ((-84.0, "flight_departures"), (84.0, "cargo_manifest")):
        b.tapered_box(9.0, 28.0, (12.0, 14.0), (9.0, 11.0), cut0=2.0, cut1=1.5,
                      off0=(sx, 33.0), off1=(sx, 33.0), mat="indc_obsidian_armor", bucket="shell")
        b.box((sx, 27.2, 20.5), (7.0, 1.8, 4.6), "indc_curtain_window_dark", bucket="raw")
        b.comms_spire((sx, 33.0, 28.0), height=18.0, r_base=0.72, mat="indc_gunmetal_mech", beacon=True)
        # Freestanding Departure/Cargo UI Monolith near pad concourse
        mx = sx * 0.34
        b.chamfer_box((mx, 18.0, 3.8), (5.0, 1.1, 7.6), cut=0.35, mat="indc_obsidian_armor", bucket="shell", axis="Y")
        b.atlas_quad((mx, 17.4, 4.4), 4.0, 4.4, atlas="ui", region=reg_u, facing="-Y")
        b.atlas_quad((mx, 17.4, 1.4), 3.8, 1.0, atlas="signage", region="sector_07_transit", facing="-Y")

    # TWO OVERHEAD HEAVY INDUSTRIAL CARGO GANTRY BRIDGES spanning the East & West Bays (Z = 21.5 m!)
    for gx_c, span_w in ((-56.0, 68.0), (56.0, 68.0)):
        gy = -10.0
        # Massive double-girder ochre-steel & gunmetal gantry bridge
        b.truss_span((gx_c - span_w * 0.5, gy - 2.4, 22.0), (gx_c + span_w * 0.5, gy - 2.4, 22.0),
                     height=3.4, width=2.6, n_bays=12, chord_r=0.26, mat="indc_ochre_steel")
        b.truss_span((gx_c - span_w * 0.5, gy + 2.4, 22.0), (gx_c + span_w * 0.5, gy + 2.4, 22.0),
                     height=3.4, width=2.6, n_bays=12, chord_r=0.26, mat="indc_gunmetal_mech")
        # Inner gantry support A-frame tower standing cleanly between pads (`X = ±22 m`)
        ix = gx_c - (span_w * 0.5) if gx_c > 0 else gx_c + (span_w * 0.5)
        b.tapered_box(0.0, 23.8, (5.2, 11.0), (3.8, 7.2), cut0=0.8, cut1=0.6,
                      off0=(ix, gy), off1=(ix, gy), mat="indc_obsidian_armor", bucket="shell")
        b.box((ix, gy - 4.4, 14.0), (2.2, 0.7, 16.0), "indc_ochre_steel", bucket="detail")
        # Wheeled overhead cargo hoist trolley carriage + armored slatted floodlight bank (ZERO flat white box!)
        tx = gx_c + (12.0 if gx_c > 0 else -18.0)
        b.chamfer_box((tx, gy, 20.6), (6.4, 6.2, 3.2), cut=0.45, mat="indc_ochre_steel", bucket="frame")
        b.chamfer_box((tx, gy, 18.85), (5.4, 4.4, 0.85), cut=0.22, mat="indc_obsidian_armor", bucket="frame")
        for fi in (-1.6, -0.55, 0.55, 1.6):
            b.box((tx + fi, gy, 18.38), (0.42, 3.4, 0.18), "indc_emi_sodium", bucket="raw")
            b.box((tx + fi + 0.52, gy, 18.32), (0.16, 3.6, 0.34), "indc_gunmetal_mech", bucket="detail")
        # Suspended cable drum & heavy gantry crane hook block
        b.cylinder((tx, gy, 19.6), 1.0, 3.4, "indc_gunmetal_mech", segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        for cx_off in (-0.8, 0.8):
            b.tube((tx + cx_off, gy, 18.4), (tx + cx_off, gy, 14.8), 0.09, "indc_gunmetal_mech", segs=8, bucket="smooth")
        b.chamfer_box((tx, gy, 14.3), (2.4, 1.2, 1.2), cut=0.18, mat="indc_ochre_steel", bucket="detail")
        b.box((gx_c, gy - 3.8, 20.2), (span_w * 0.55, 0.42, 0.34), "indc_emi_amber", bucket="raw")

    # Crisp waterfront safety rails along open South deck edges
    b.safety_rail_run((-80.0, -55.5, 0.12), (-34.0, -55.5, 0.12))
    b.safety_rail_run((-24.0, -55.5, 0.12), ( 24.0, -55.5, 0.12))
    b.safety_rail_run(( 34.0, -55.5, 0.12), ( 80.0, -55.5, 0.12))


# 9. `indc_perimeter_blast_seawall_64m` — Colossal 64 m Battered Industrial Slag-Harbor Seawall & Floodgate Barrier!
def build_indc_perimeter_blast_seawall_64m(b: FoundryBuilder) -> None:
    """64 m battered industrial slag-harbor seawall & floodgate barrier with recessed exhaust culverts,
    heavy concrete buttresses, flanged discharge pipes & amber hazard beacons."""
    wall_yz = [(-18.0, -24.0), (-11.5, -1.5), (-13.2, 2.8), (-10.8, 4.2), (24.0, 4.2), (24.0, 0.0), (24.0, -24.0)]
    b.extrude_poly(wall_yz, 64.0, axis="X", center=(0.0, 0.0, 0.0), mat="indc_concrete_dark", bucket="mega")
    b.box((0.0, 6.5, 0.14), (64.0, 35.0, 0.28), "indc_concrete_charcoal", bucket="shell")
    b.chamfer_box((0.0, -11.6, 3.6), (64.0, 2.8, 1.5), cut=0.45, mat="indc_bronze_titanium", bucket="frame", axis="X")
    b.box((0.0, -13.1, 2.4), (62.0, 0.45, 0.48), "indc_emi_amber", bucket="raw")

    # 3 colossal tapered counterfort buttresses + mooring bollards & hazard beacons
    ad_sw = _indc_adapter(b, working=True)
    for px in (-24.0, 0.0, 24.0):
        b.tapered_box(-24.0, 4.5, (10.5, 14.0), (6.8, 8.2), cut0=1.8, cut1=1.2,
                      off0=(px, -15.5), off1=(px, -12.0), mat="indc_concrete_weathered", bucket="mega")
        b.cylinder((px, -12.2, 5.2), 0.78, 1.35, "indc_obsidian_armor", segs=16, bucket="smooth", r_top=0.92)
        b.cylinder((px, -12.2, 6.0), 1.02, 0.30, "indc_ochre_steel", segs=16, bucket="detail")
        b.sphere((px, -12.2, 6.45), 0.36, "indc_emi_amber", u_segs=12, v_segs=8, bucket="raw")
        # Tier-3 mooring bollard anchor flange, Fresnel strobe & recessed quay tie-down D-ring!
        t3.add_machined_anchor_flange(
            ad_sw, center=(px, -12.2, 4.52), outer_r=1.28, inner_r=0.72,
            height=0.28, bolt_count=10, gusset_count=6, palette=INDC_T3_PALETTE,
        )
        t3.add_fresnel_strobe_beacon(
            ad_sw, center=(px + 1.4, -10.8, 4.25), radius=0.16, height=0.36,
            guard_posts=4, palette=INDC_T3_PALETTE,
        )
        t3.add_tie_down_d_ring_recess(
            ad_sw, center=(px, -4.5, 4.22), size=0.62, depth=0.10, ring_r=0.18,
            palette=INDC_T3_WORKING_PALETTE,
        )
        for fz in (-3.0, -7.5, -12.0):
            b.cylinder((px, -13.5 - (-fz * 0.18), fz), 0.62, 5.2, "indc_gunmetal_mech", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))

    # Twin deeply recessed armored slag/exhaust culvert floodgates!
    for ax in (-12.0, 12.0):
        b.box((ax, -13.5, -9.8), (15.0, 5.0, 11.5), "indc_obsidian_armor", bucket="shell")
        b.louver_bank((ax, -15.2, -9.2), 11.6, 6.8, depth=1.6, n_blades=6, facing="-Y", back_glow="indc_emi_molten")
        b.box((ax, -14.8, -4.6), (12.8, 0.65, 0.60), "indc_emi_amber", bucket="raw")
        for pz in (-13.0, -14.8):
            b.tube((ax - 7.5, -15.4, pz), (ax + 7.5, -15.4, pz), 0.45, "indc_corrugated_rust", segs=12, bucket="smooth")
        # Tier-3 sluice discharge pipe elbow, handwheel valve, breaker cabinet & flush quay grate!
        t3.add_flanged_pipe_elbow_manifold(
            ad_sw, center=(ax - 5.2, -11.4, 4.8), pipe_r=0.16, bend_r=0.42,
            angle_deg=90.0, bolt_count=8, palette=INDC_T3_WORKING_PALETTE,
        )
        t3.add_rotary_handwheel_valve(
            ad_sw, center=(ax - 5.2, -11.4, 5.32), radius=0.28, spokes=5,
            stem_h=0.24, palette=INDC_T3_WORKING_PALETTE,
        )
        t3.add_industrial_toggle_breaker_panel(
            ad_sw, center=(ax + 4.8, -11.4, 4.95), width=0.58, height=0.44, depth=0.10,
            cols=5, rows=2, palette=INDC_T3_WORKING_PALETTE,
        )
        t3.add_grated_trench_frame(
            ad_sw, center=(ax, -6.5, 4.22), length=7.2, width=0.68, depth=0.09,
            bar_pitch=0.14, palette=INDC_T3_WORKING_PALETTE,
        )
    b.safety_rail_run((-30.0, -9.8, 4.2), (30.0, -9.8, 4.2), height=1.2, post_step=4.0)


# 10. `indc_brutalist_transit_hall_interior_44m` — Soaring 44 m x 24 m x 22 m Navigable Corporate Transit Hall!
def build_indc_brutalist_transit_hall_interior_44m(b: FoundryBuilder) -> None:
    """Soaring 44 m x 24 m x 22 m navigable Monumental Corporate Foundry Spaceport Hall Interior:
      - Colossal inclined dark board-formed concrete & bronze-trimmed mega-ribs rising 22 m overhead
      - Giant slanted panoramic observation window wall (+Y) with crystal-clear anti-reflective glass
      - Elevated steel catwalk mezzanines (Z = 6.8 m) + grand monumental stair flight
      - Real 2K `PRT-03` / `LOG-09` / `REF-15` departure & customs monoliths + `HANGAR BAY 01` signage
      - Deep coffered concrete vault ceiling with angled clerestory light-shaft slots!
    """
    # Grounded foundation & terminal pier skirt extending down to Z = -24 m so exterior reads solid in harbor water!
    b.tapered_box(-24.0, -0.35, (48.0, 28.0), (46.0, 26.0), cut0=3.5, cut1=3.0,
                  mat="indc_concrete_dark", bucket="mega")
    # Polished dark basalt terrazzo concourse floor slab (Z = 0.0 m walkable!)
    b.box((0.0, 0.0, -0.18), (44.0, 24.0, 0.36), "indc_dark_basalt_floor", bucket="frame")
    # Recessed linear floor drainage/cable grate channels & warm molten-amber passenger guide strips
    ad_int = _indc_adapter(b, working=False)
    for gy in (-4.5, 4.5):
        b.box((0.0, gy, 0.015), (40.0, 0.95, 0.04), "indc_gunmetal_mech", bucket="detail")
        b.box((0.0, gy + (0.62 if gy > 0 else -0.62), 0.02), (38.0, 0.14, 0.03), "indc_emi_amber", bucket="raw")
        for gx_t in (-16.0, -8.0, 8.0, 16.0):
            t3.add_grated_trench_frame(
                ad_int, center=(gx_t, gy, 0.015), length=4.6, width=0.72, depth=0.04,
                bar_pitch=0.14, palette=INDC_T3_PALETTE,
            )
    for gx in (-13.0, 0.0, 13.0):
        b.box((gx, 0.0, 0.015), (0.85, 20.0, 0.04), "indc_gunmetal_mech", bucket="detail")

    # SEVEN COLOSSAL INCLINED CONCRETE & BRONZE MEGA-RIB PORTALS (X = -19.5..+19.5 m, sweeping 22 m overhead!)
    rib_xs = [-19.5, -13.0, -6.5, 0.0, 6.5, 13.0, 19.5]
    for rx in rib_xs:
        # South (-Y) inclined mega-rib leg rising from (Y=-12.0, Z=0) inward to (Y=-8.8, Z=21.2)
        b.beam((rx, -11.6, 0.0), (rx, -8.8, 21.4), 1.65, 2.4, "indc_concrete_charcoal", bucket="shell")
        # Oxidized bronze-titanium chamfered inner structural flange + vertical warm amber uplight cove!
        b.beam((rx, -10.35, 0.4), (rx, -7.65, 20.6), 0.72, 0.65, "indc_bronze_titanium", bucket="frame")
        b.beam((rx, -10.02, 1.2), (rx, -7.40, 19.6), 0.16, 0.18, "indc_emi_amber", bucket="raw")
        # Tier-3 machined anchor flange at mega-rib base & heavy haunch knee-gusset
        t3.add_machined_anchor_flange(
            ad_int, center=(rx, -11.0, 0.14), outer_r=0.98, inner_r=0.52,
            height=0.22, bolt_count=8, gusset_count=4, palette=INDC_T3_PALETTE,
        )
        t3.add_machined_anchor_flange(
            ad_int, center=(rx, 11.2, 0.14), outer_r=0.92, inner_r=0.48,
            height=0.22, bolt_count=8, gusset_count=4, palette=INDC_T3_PALETTE,
        )
        t3.add_gusset_bracket_rib(
            ad_int, center=(rx, -8.6, 19.8), length=1.25, height=1.10, thick=0.09,
            flange_w=0.26, rot=(0.0, 0.0, math.pi * 0.5), palette=INDC_T3_PALETTE,
        )

        # North (+Y) slanted panoramic mega-rib leg rising from (Y=+12.0, Z=0) leaning outward/inward to (Y=+9.6, Z=21.4)
        b.beam((rx, 11.8, 0.0), (rx, 9.6, 21.4), 1.50, 2.1, "indc_concrete_charcoal", bucket="shell")
        b.beam((rx, 10.65, 0.4), (rx, 8.55, 20.6), 0.68, 0.58, "indc_bronze_titanium", bucket="frame")
        b.beam((rx, 10.34, 1.4), (rx, 8.35, 19.4), 0.14, 0.16, "indc_emi_amber", bucket="raw")

        # Colossal horizontal coffered ceiling mega-beam spanning the 22 m vault!
        b.chamfer_box((rx, 0.4, 21.4), (1.75, 19.8, 2.0), cut=0.28, mat="indc_concrete_charcoal", bucket="shell", axis="Y")
        b.box((rx, 0.4, 20.32), (0.68, 17.8, 0.34), "indc_bronze_titanium", bucket="frame")
        b.box((rx, 0.4, 20.12), (0.22, 15.6, 0.14), "indc_emi_sodium", bucket="raw")

        # Heavy diagonal brutalist haunch knee-braces locking ribs to ceiling vault
        b.beam((rx, -9.4, 15.8), (rx, -5.2, 20.6), 1.25, 1.35, "indc_obsidian_armor", bucket="frame")
        b.beam((rx,  9.8, 16.2), (rx,  5.6, 20.6), 1.20, 1.30, "indc_obsidian_armor", bucket="frame")

    # COFFERED CONCRETE VAULT CEILING WITH ANGLED CLERESTORY LIGHT-SHAFT SLOTS (Z = 22.0..23.6 m)
    # Leave crisp open skylight baffles between ribs at Y = +4.2..+7.6 m so dramatic golden sun shafts slice in!
    b.box((0.0, -4.6, 22.8), (44.4, 12.6, 1.4), "indc_concrete_charcoal", bucket="mega")
    b.box((0.0,  9.4, 22.8), (44.4,  3.8, 1.4), "indc_concrete_charcoal", bucket="mega")
    # Angled bronze louver baffles across the clerestory light-shaft trench (Y = +1.7..+7.5 m)
    for by in (2.6, 4.4, 6.2):
        b.box((0.0, by, 22.7), (43.2, 0.55, 1.25), "indc_bronze_titanium", bucket="frame", rot=(math.radians(-26.0), 0.0, 0.0))
    # Longitudinal heavy steel spine purlins along the ceiling vault
    for py in (-7.2, -1.8, 1.8, 7.6):
        b.box((0.0, py, 21.8), (43.6, 0.65, 1.05), "indc_gunmetal_mech", bucket="frame")
    # Exterior armored concrete cornice shroud crowning the roof so exterior aerial shots read monumental!
    b.chamfer_box((0.0, 0.0, 23.8), (46.0, 24.4, 1.8), cut=1.2, mat="indc_obsidian_armor", bucket="mega")

    # SOUTH WALL (-Y = -12.0 m): MONUMENTAL BRUTALIST ARRIVAL & CUSTOMS CONCOURSE WALL (INTERIOR + EXTERIOR SCULPTED!)
    b.tapered_box(0.0, 22.2, (44.4, 1.4), (44.4, 1.4),
                  off0=(0.0, -12.2), off1=(0.0, -9.4), mat="indc_concrete_charcoal", bucket="mega")
    # Sculpted EXTERIOR waterfront facade facing -Y (visible in Shots 1 & 4 — ZERO bare slab!)
    for rx in rib_xs:
        b.tapered_box(-24.0, 22.4, (2.4, 4.8), (1.8, 3.0), cut0=0.45, cut1=0.35,
                      off0=(rx, -14.2), off1=(rx, -11.0), mat="indc_concrete_weathered", bucket="mega")
        b.beam((rx, -15.8, -4.0), (rx, -11.8, 22.0), 0.72, 1.1, "indc_bronze_titanium", bucket="frame")
    for ex in (-16.25, -3.25, 9.75):
        b.louver_bank((ex, -13.2, 9.5), 4.6, 8.2, depth=1.2, n_blades=6, facing="-Y", back_glow="indc_emi_molten")
        b.louver_bank((ex, -14.4, -9.0), 5.2, 7.2, depth=1.4, n_blades=5, facing="-Y", back_glow="indc_emi_molten")
    b.box((0.0, -12.0, 21.2), (42.8, 0.75, 0.65), "indc_emi_amber", bucket="raw")
    b.box((0.0, -14.0, 0.2), (44.8, 1.8, 1.2), "indc_bronze_titanium", bucket="frame")
    b.box((0.0, -14.95, 0.2), (42.8, 0.40, 0.36), "indc_emi_amber", bucket="raw")
    b.atlas_quad((0.0, -11.8, 17.6), 16.0, 3.8, atlas="signage", region="sector_07_transit", facing="-Y")
    # Deeply recessed bronze-framed interior concourse bays, open navigable blast portals & 2K signage!
    for bay_x in (-16.25, -9.75, -3.25, 3.25, 9.75, 16.25):
        b.box((bay_x, -11.3, 3.4), (4.6, 0.65, 6.4), "indc_obsidian_armor", bucket="frame")
        b.box((bay_x, -10.4, 11.4), (4.6, 0.65, 5.2), "indc_obsidian_armor", bucket="frame")
        b.louver_bank((bay_x, -9.6, 17.0), 4.4, 3.4, depth=0.8, n_blades=5, facing="+Y")
    # Real open recessed concourse arrival blast portals (center & flanks on ground floor)
    # 100% OPEN doorway clearance preserved: hardware strictly flanks X = px ± 2.05 or sits overhead Z >= 4.78!
    for px in (-9.75, 9.75):
        b.chamfer_box((px, -11.0, 2.3), (3.8, 1.2, 4.6), cut=0.45, mat="indc_bronze_titanium", bucket="frame", axis="Y")
        b.box((px, -11.4, 2.2), (2.8, 0.4, 3.8), "indc_concrete_dark", bucket="frame")
        b.box((px, -10.4, 4.65), (3.4, 0.35, 0.28), "indc_emi_amber", bucket="raw")
        t3.add_sliding_door_track_and_seal(
            ad_int, center=(px, -10.32, 4.86), length=4.2, track_w=0.18, track_h=0.10,
            is_overhead=True, rot=(0.0, 0.0, math.pi), palette=INDC_T3_PALETTE,
        )
        t3.add_keypad_access_terminal(
            ad_int, center=(px + 2.05, -10.36, 1.45), width=0.22, height=0.32,
            depth=0.06, rot=(0.0, 0.0, math.pi), palette=INDC_T3_PALETTE,
        )
        t3.add_recessed_mfd_bezel_screen(
            ad_int, center=(px - 2.15, -10.36, 1.75), width=0.58, height=0.42,
            depth=0.085, tile="flight_departures", hood_depth=0.07,
            rot=(0.0, 0.0, math.pi), palette=INDC_T3_PALETTE,
        )
        t3.add_fresnel_strobe_beacon(
            ad_int, center=(px, -10.32, 5.12), radius=0.13, height=0.28,
            guard_posts=4, palette=INDC_T3_PALETTE,
        )

    # WEST (-X = -22.0 m) & EAST (+X = +22.0 m) END MONOLITH WALLS (with recessed high louvers & exterior ribs!)
    for sx in (-1.0, 1.0):
        wx = sx * 22.0
        face_in = "-X" if sx > 0 else "+X"
        face_out = "+X" if sx > 0 else "-X"
        b.box((wx, 0.0, 11.2), (1.6, 24.4, 22.8), "indc_concrete_charcoal", bucket="mega")
        # Exterior battered structural pilasters & recessed louvers on East/West harbor facades
        for py in (-8.0, 0.0, 8.0):
            b.tapered_box(-24.0, 22.4, (3.4, 2.8), (2.2, 2.2), cut0=0.4, cut1=0.3,
                          off0=(wx + sx * 1.4, py), off1=(wx + sx * 1.1, py), mat="indc_concrete_weathered", bucket="mega")
            b.box((wx + sx * 2.1, py, 10.5), (0.65, 0.85, 20.5), "indc_bronze_titanium", bucket="frame")
        b.louver_bank((wx + sx * 1.1, 0.0, 12.0), 11.0, 7.2, depth=1.1, n_blades=6, facing=face_out, back_glow="indc_emi_molten")
        # Interior architectural relief pilasters + illuminated signage header
        for py in (-7.2, 0.0, 7.2):
            b.box((wx - sx * 0.9, py, 11.0), (0.85, 1.4, 21.6), "indc_bronze_titanium", bucket="frame")
        b.louver_bank((wx - sx * 0.9, 0.0, 15.8), 11.0, 5.4, depth=1.0, n_blades=6, facing=face_in)
        b.box((wx - sx * 0.95, 0.0, 12.6), (0.28, 13.0, 0.32), "indc_emi_amber", bucket="raw")
        b.atlas_quad((wx - sx * 0.95, 0.0, 10.6), 10.5, 2.6, atlas="signage",
                     region="hangar_bay_01" if sx > 0 else "sector_07_transit", facing=face_in)
        # Tier-3 wall-mounted transit utility hardware on East/West walls (flush to wall, zero floor obstruction!)
        wall_rot = -math.pi * 0.5 if sx > 0 else math.pi * 0.5
        t3.add_industrial_toggle_breaker_panel(
            ad_int, center=(wx - sx * 0.92, -3.6, 2.15), width=0.58, height=0.44,
            depth=0.08, cols=5, rows=2, rot=(0.0, 0.0, wall_rot), palette=INDC_T3_WORKING_PALETTE,
        )
        t3.add_cable_gland_junction_box(
            ad_int, center=(wx - sx * 0.94, 3.6, 2.15), width=0.46, height=0.34,
            depth=0.14, glands_bottom=4, glands_side=1, rot=(0.0, 0.0, wall_rot), palette=INDC_T3_WORKING_PALETTE,
        )
        t3.add_flanged_pipe_elbow_manifold(
            ad_int, center=(wx - sx * 1.05, 3.6, 3.55), pipe_r=0.11, bend_r=0.30,
            angle_deg=90.0, bolt_count=8, rot=(0.0, 0.0, wall_rot), palette=INDC_T3_WORKING_PALETTE,
        )
        t3.add_rotary_handwheel_valve(
            ad_int, center=(wx - sx * 1.18, 3.6, 3.92), radius=0.20, spokes=5,
            stem_h=0.18, rot=(math.pi * 0.5, 0.0, wall_rot), palette=INDC_T3_WORKING_PALETTE,
        )

    # NORTH WALL (+Y = +12.0 m -> +9.6 m): GIANT OPEN SLANTED PANORAMIC OBSERVATION FRAME (ZERO translucent glass!)
    # Low armored brutalist concrete window sill (Z = 0..1.35 m) so Wyvern landing gear reads 100% unobstructed!
    b.chamfer_box((0.0, 11.6, 0.68), (43.2, 1.6, 1.35), cut=0.24, mat="indc_concrete_weathered", bucket="shell", axis="X")
    b.box((0.0, 10.72, 1.12), (41.6, 0.24, 0.16), "indc_emi_amber", bucket="raw")
    # Slanted horizontal structural steel transom bars framing the giant open panoramic bays
    for tz in (6.8, 13.4, 19.6):
        ty = 11.8 - (tz / 21.4) * 2.2
        b.box((0.0, ty, tz), (42.8, 0.72, 0.56), "indc_obsidian_armor", bucket="frame")
        b.box((0.0, ty - 0.38, tz), (42.4, 0.18, 0.24), "indc_bronze_titanium", bucket="detail")
    # Slanted intermediate slender steel mullions (centered between the 7 mega-ribs) + top louver baffles
    for mx in (-16.25, -9.75, -3.25, 3.25, 9.75, 16.25):
        b.beam((mx, 11.8, 1.3), (mx, 9.7, 20.0), 0.26, 0.52, "indc_gunmetal_mech", bucket="detail")
        t3.add_angled_louver_vent_grille(
            ad_int, center=(mx, 9.85, 19.65), width=2.8, height=0.68, depth=0.18,
            blade_count=5, angle_deg=32.0, rot=(0.0, 0.0, math.pi), palette=INDC_T3_PALETTE,
        )

    # ELEVATED STEEL CATWALK MEZZANINES (Z = 6.8 m) wrapping South, West & East flanks!
    # South Mezzanine Deck (`Y = -11.0..-6.6 m`)
    b.box((0.0, -8.8, 6.72), (42.4, 4.4, 0.42), "indc_gunmetal_mech", bucket="frame")
    b.box((0.0, -6.6, 6.72), (42.4, 0.36, 0.54), "indc_bronze_titanium", bucket="frame")
    b.box((0.0, -6.5, 6.38), (41.2, 0.18, 0.14), "indc_emi_sodium", bucket="raw")
    b.safety_rail_run((-17.6, -6.72, 6.95), (-4.0, -6.72, 6.95), height=1.15, post_step=2.6)
    b.safety_rail_run((  4.0, -6.72, 6.95), (17.6, -6.72, 6.95), height=1.15, post_step=2.6)
    # West & East Catwalk Mezzanine Wings (`X = ±19.2 m`, projecting toward the panoramic glass!)
    for sx in (-1.0, 1.0):
        mx = sx * 19.4
        b.box((mx, 0.6, 6.72), (3.8, 16.0, 0.40), "indc_gunmetal_mech", bucket="frame")
        b.box((mx - sx * 1.9, 0.6, 6.72), (0.34, 16.0, 0.52), "indc_bronze_titanium", bucket="frame")
        b.box((mx - sx * 1.85, 0.6, 6.38), (0.16, 15.2, 0.14), "indc_emi_amber", bucket="raw")
        b.safety_rail_run((mx - sx * 1.8, -6.6, 6.95), (mx - sx * 1.8, 8.2, 6.95), height=1.15, post_step=2.6)
        b.safety_rail_run((mx - sx * 1.8, 8.2, 6.95), (mx + sx * 1.7, 8.2, 6.95), height=1.15, post_step=2.2)
        # Heavy angled cantilevered steel knee-struts supporting the mezzanine deck
        for ky in (-4.5, 1.5, 7.0):
            b.beam((sx * 21.2, ky, 3.4), (mx - sx * 1.6, ky, 6.55), 0.38, 0.45, "indc_obsidian_armor", bucket="frame")

    # GRAND MONUMENTAL BRUTALIST CENTRAL STAIR FLIGHT descending from South Mezzanine (`Z=6.8 -> 0.0`)
    n_treads = 22
    for ti in range(n_treads):
        frac = ti / (n_treads - 1)
        ty = -6.6 + frac * 7.8
        tz = 6.70 * (1.0 - frac)
        b.box((0.0, ty, tz), (6.4, 0.42, 0.24), "indc_concrete_weathered", bucket="detail")
    for sx in (-3.4, 3.4):
        b.beam((sx, -6.6, 6.55), (sx, 1.2, 0.15), 0.45, 0.95, "indc_bronze_titanium", bucket="frame")
        b.tube((sx, -6.6, 7.85), (sx, 1.2, 1.25), 0.055, "indc_ochre_steel", segs=10, bucket="smooth")

    # MONUMENTAL DEPARTURE & LOGISTICS HOLO-TOTEM MONOLITHS (`PRT-03`, `LOG-09`, `REF-15`) ON THE CONCOURSE FLOOR!
    # Angled cleanly toward the wide interior Shot 3 camera while framing the panoramic glass vista unobstructed!
    for mx, my, yaw, ui_reg, sig_reg in (
        (-13.2,  3.6,  math.radians(-38.0), "flight_departures", "hangar_bay_01"),
        (  3.8,  4.2,  math.radians(-48.0), "cargo_manifest",    "sector_07_transit"),
        ( 12.6,  0.2,  math.radians(-58.0), "ore_refinery",      "restricted_access"),
    ):
        b.push_xform(Matrix.Translation(Vector((mx, my, 0.0))) @ Matrix.Rotation(yaw, 4, "Z"))
        b.tapered_box(0.0, 0.65, (3.6, 1.4), (3.2, 1.15), cut0=0.25, cut1=0.20, mat="indc_concrete_dark", bucket="frame")
        b.chamfer_box((0.0, 0.0, 3.2), (2.9, 0.72, 5.2), cut=0.22, mat="indc_obsidian_armor", bucket="shell", axis="Y")
        b.box((0.0, 0.0, 5.95), (3.1, 0.88, 0.35), "indc_bronze_titanium", bucket="detail")
        b.box((0.0, -0.38, 5.75), (2.7, 0.10, 0.10), "indc_emi_amber", bucket="raw")
        # Dual-sided crisp 2K UI & Signage atlas displays (ZERO blank white screens!)
        for fdir, fy in (("-Y", -0.375), ("+Y", 0.375)):
            b.atlas_quad((0.0, fy, 3.75), 2.35, 2.55, atlas="ui", region=ui_reg, facing=fdir)
            b.atlas_quad((0.0, fy, 1.65), 2.30, 0.62, atlas="signage", region=sig_reg, facing=fdir)
        b.pop_xform()

    # Heavy Brutalist Concrete & Bronze Seating Benches with Tier-3 bullnose slat decks along concourse edges
    for bx in (-14.5, -6.5, 6.5, 14.5):
        b.chamfer_box((bx, 7.6, 0.36), (3.6, 1.05, 0.42), cut=0.12, mat="indc_concrete_weathered", bucket="detail")
        t3.add_bullnose_slat_bench_deck(
            ad_int, center=(bx, 7.6, 0.62), length=3.45, depth=0.92, thick=0.075,
            slat_count=5, slat_mat="trim", rail_mat="gunmetal", palette=INDC_T3_PALETTE,
        )


# ===========================================================================
# COMPLETE 10-MODULE REGISTRY, CACHE & INSTANCING API
# ===========================================================================
INDC_CATALOG: list[dict[str, Any]] = [
    {"id": "indc_cbd_megapyramid_460m",                "tier": "A_hero_landmark",   "builder": build_indc_cbd_megapyramid_460m},
    {"id": "indc_split_foundry_tower_310m",            "tier": "A_hero_landmark",   "builder": build_indc_split_foundry_tower_310m},
    {"id": "indc_exhaust_spire_tower_240m",            "tier": "A_hero_landmark",   "builder": build_indc_exhaust_spire_tower_240m},
    {"id": "indc_battered_wing_monolith_150m",         "tier": "B_corporate_hq",    "builder": build_indc_battered_wing_monolith_150m},
    {"id": "indc_double_wide_customs_hall_80m",        "tier": "B_civic_ministry",  "builder": build_indc_double_wide_customs_hall_80m},
    {"id": "indc_stepped_workers_block_96m",           "tier": "B_industrial_res",  "builder": build_indc_stepped_workers_block_96m},
    {"id": "indc_heavy_transit_viaduct_64m",           "tier": "B_infrastructure",  "builder": build_indc_heavy_transit_viaduct_64m},
    {"id": "indc_unified_spaceport_trench_180m",       "tier": "B_spaceport_hub",   "builder": build_indc_unified_spaceport_trench_180m},
    {"id": "indc_perimeter_blast_seawall_64m",         "tier": "B_infrastructure",  "builder": build_indc_perimeter_blast_seawall_64m},
    {"id": "indc_brutalist_transit_hall_interior_44m", "tier": "C_nav_interior",    "builder": build_indc_brutalist_transit_hall_interior_44m},
]


def _mesh_tri_count(mesh: bpy.types.Mesh) -> int:
    mesh.calc_loop_triangles()
    return len(mesh.loop_triangles)


def _mesh_bounds(mesh: bpy.types.Mesh) -> tuple[list[float], list[float]]:
    if not mesh.vertices:
        return [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    return [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)], [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)]


def build_indc_kit_cache(
    theme: str = "smog_dusk",
    *,
    export_dir: str | None = None,
    module_ids: list[str] | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, bpy.types.Material], dict[str, Any]]:
    """Builds all 10 Corporate Foundry Megacity v1 modules, optionally exporting GLBs + manifest JSON."""
    mats = build_indc_materials(theme)
    targets = [s for s in INDC_CATALOG if (module_ids is None or s["id"] in module_ids)]
    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    cache: dict[str, bpy.types.Mesh] = {}
    manifest_mods: list[dict[str, Any]] = []
    total_tris = 0

    for idx, spec in enumerate(targets, 1):
        mid = spec["id"]
        t0 = time.time()
        b = FoundryBuilder(mid)
        spec["builder"](b)
        mesh = b.finish(mats)
        cache[mid] = mesh

        tris = _mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = _mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 2) for i in range(3)]
        slot_keys = json.loads(mesh.get("indc_slot_keys", "[]"))
        total_tris += tris

        if export_dir:
            tmp = bpy.data.objects.new(mid, mesh)
            bpy.context.scene.collection.objects.link(tmp)
            export_glb(tmp, os.path.join(export_dir, f"{mid}.glb"))
            bpy.data.objects.remove(tmp, do_unlink=True)

        manifest_mods.append({
            "index": idx,
            "id": mid,
            "tier": spec["tier"],
            "tris": tris,
            "verts": verts,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "materials": slot_keys,
            "glb": f"{mid}.glb" if export_dir else None,
        })
        if verbose:
            print(
                f"[megacity_industrial_v1_kit] ({idx:02d}/{len(targets):02d}) {mid:42s} | "
                f"{tris:7,d} tris | {size[0]:6.1f}x{size[1]:6.1f}x{size[2]:6.1f}m | {time.time() - t0:.2f}s",
                flush=True,
            )

    manifest = {
        "library": "SpaceGame_Megacity_Industrial_v1_CorporateFoundry",
        "version": "1.0",
        "theme": theme,
        "module_count": len(manifest_mods),
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_mods)), 1),
        "modules": manifest_mods,
    }
    if export_dir:
        mpath = os.path.join(export_dir, "megacity_industrial_v1_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[megacity_industrial_v1_kit] Manifest written: {mpath} "
                f"({len(manifest_mods)} modules, {total_tris:,d} total unique tris)",
                flush=True,
            )
    return cache, mats, manifest


def stamp_indc(
    cache: dict[str, bpy.types.Mesh],
    module_id: str,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
    collection: bpy.types.Collection | None = None,
    mat_overrides: dict[str, bpy.types.Material] | None = None,
    name: str | None = None,
) -> bpy.types.Object:
    mesh = cache[module_id]
    obj = bpy.data.objects.new(name or module_id, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    if isinstance(scale, (int, float)):
        obj.scale = Vector((float(scale), float(scale), float(scale)))
    else:
        obj.scale = Vector(scale)

    target_col = collection if collection is not None else bpy.context.scene.collection
    target_col.objects.link(obj)

    if mat_overrides:
        slot_keys = json.loads(mesh.get("indc_slot_keys", "[]"))
        for idx, sk in enumerate(slot_keys):
            if sk in mat_overrides and idx < len(obj.material_slots):
                obj.material_slots[idx].link = "OBJECT"
                obj.material_slots[idx].material = mat_overrides[sk]
    return obj


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build & export Corporate Foundry Megacity v1 kit GLBs.")
    parser.add_argument("--out-dir", default=INDC_OUT_DIR)
    parser.add_argument("--theme", default="smog_dusk")
    args = parser.parse_args(argv)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    t0 = time.time()
    _, _, manifest = build_indc_kit_cache(theme=args.theme, export_dir=args.out_dir, verbose=True)
    print(
        f"[megacity_industrial_v1_kit] DONE: {manifest['module_count']} modules, "
        f"{manifest['total_unique_tris']:,d} unique tris in {time.time() - t0:.1f}s",
        flush=True,
    )


if __name__ == "__main__":
    main()
