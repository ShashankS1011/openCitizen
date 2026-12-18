"""AAA Hard-Sci-Fi Character PBR Material & Texture Engine (Blender 5.2+ Cycles OptiX + glTF Export).

Pass 2 Cinematic Upgrade:
  - Eliminates diamond treadplate (`dark_metal`) from all armor/clothing, using clean `brushed_titanium`
    and `painted_steel` for crisp hard-sci-fi aerospace/marine surfaces.
  - Deepens & enriches physical albedo values under AgX Medium High Contrast (true charcoal titanium,
    rich mahogany waxed leather, deep crimson-rust woven scarf, warm ivory & indigo-slate tailored wool).
  - Removes washout brightness multiplier on scanned maps and adds rich Random Walk SSS skin,
    high-contrast painted iris/pupil glossy eyes, and crisp anisotropic hair sheen.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
PBR_LIB_DIR = PROJECT / "SourceAssets" / "pbr_library"
SHIP_TEX_DIR = PROJECT / "SourceAssets" / "generated" / "ship_textures"

_IMG_CACHE: dict[tuple[str, str], Any] = {}


def _load_image(path: Path, colorspace: str = "sRGB"):
    if not path.exists():
        return None
    abs_str = str(path.resolve())
    key = (abs_str, colorspace)
    cached = _IMG_CACHE.get(key)
    if cached is not None:
        try:
            _ = cached.name
            return cached
        except ReferenceError:
            _IMG_CACHE.pop(key, None)
    img = bpy.data.images.load(abs_str, check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        if colorspace == "Non-Color":
            for alt in ("Raw", "Linear", "Linear Rec.709"):
                try:
                    img.colorspace_settings.name = alt
                    break
                except Exception:
                    continue
    _IMG_CACHE[key] = img
    return img


def _set_sock(node, name: str, val):
    sock = node.inputs.get(name)
    if sock is not None:
        sock.default_value = val


def _mix_rgba(nt, blend_type: str, factor, a, b, loc=(0, 0), clamp: bool = True):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = blend_type
    m.clamp_factor = True
    m.clamp_result = clamp
    m.location = loc
    if isinstance(factor, (int, float)):
        m.inputs[0].default_value = float(factor)
    else:
        nt.links.new(factor, m.inputs[0])
    if isinstance(a, (tuple, list)):
        m.inputs[6].default_value = (a[0], a[1], a[2], 1.0) if len(a) == 3 else tuple(a)
    else:
        nt.links.new(a, m.inputs[6])
    if isinstance(b, (tuple, list)):
        m.inputs[7].default_value = (b[0], b[1], b[2], 1.0) if len(b) == 3 else tuple(b)
    else:
        nt.links.new(b, m.inputs[7])
    return m.outputs[2]


def _mix_float(nt, factor, a, b, loc=(0, 0), clamp: bool = True):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "FLOAT"
    m.clamp_factor = True
    m.clamp_result = clamp
    m.location = loc
    if isinstance(factor, (int, float)):
        m.inputs[0].default_value = float(factor)
    else:
        nt.links.new(factor, m.inputs[0])
    if isinstance(a, (int, float)):
        m.inputs[2].default_value = float(a)
    else:
        nt.links.new(a, m.inputs[2])
    if isinstance(b, (int, float)):
        m.inputs[3].default_value = float(b)
    else:
        nt.links.new(b, m.inputs[3])
    return m.outputs[0]


def _tex_paths(scan_id: str) -> dict[str, Path | None]:
    if scan_id == "ship_fabric":
        return {
            "col": SHIP_TEX_DIR / "ship_fabric_col.png",
            "nor": SHIP_TEX_DIR / "ship_fabric_nor.png",
            "orm": SHIP_TEX_DIR / "ship_fabric_orm.png",
            "rough": None,
            "ao": None,
        }
    if scan_id == "ship_hull":
        return {
            "col": SHIP_TEX_DIR / "ship_hull_composite_col.png",
            "nor": SHIP_TEX_DIR / "ship_hull_composite_nor.png",
            "orm": SHIP_TEX_DIR / "ship_hull_composite_orm.png",
            "rough": None,
            "ao": None,
        }
    folder = PBR_LIB_DIR / scan_id
    return {
        "col": folder / "col.jpg",
        "nor": folder / "nor_gl.jpg",
        "rough": folder / "rough.jpg",
        "ao": folder / "ao.jpg",
        "orm": None,
    }


# ---------------------------------------------------------------------------
# Pass 2 Deep AgX-Calibrated Hard-Sci-Fi Character Wardrobe Palette
# (Zero diamond-plate `dark_metal` on armor or cloth!)
# ---------------------------------------------------------------------------
MATERIAL_SPECS: dict[str, dict[str, Any]] = {
    # --- Concord Flightsuit Pilot ---
    "pilot_suit_slate": {
        "kind": "tech_fabric", "scan": "ship_fabric", "uv_scale": 5.5,
        "base": (0.068, 0.095, 0.140), "rough": 0.74, "metal": 0.0, "sheen": 0.48,
        "bump": 0.40, "weave_scale": 220.0, "weave_bump": 0.16, "grime": 0.22,
    },
    "pilot_suit_panel": {
        "kind": "tech_fabric", "scan": "ship_fabric", "uv_scale": 6.5,
        "base": (0.026, 0.032, 0.042), "rough": 0.78, "metal": 0.0, "sheen": 0.32,
        "bump": 0.45, "weave_scale": 260.0, "weave_bump": 0.18, "grime": 0.18,
    },
    "pilot_armor_white": {
        "kind": "painted_armor", "scan": "brushed_titanium", "uv_scale": 2.8,
        "base": (0.56, 0.58, 0.60), "rough": 0.36, "metal": 0.22, "bump": 0.20,
        "wear": 0.48, "chip_color": (0.48, 0.52, 0.56),
    },
    "pilot_accent_orange": {
        "kind": "painted_armor", "scan": "painted_steel", "uv_scale": 2.8,
        "base": (0.68, 0.15, 0.012), "rough": 0.40, "metal": 0.12, "bump": 0.22,
        "wear": 0.45, "chip_color": (0.45, 0.48, 0.50),
    },
    "pilot_visor_gold": {
        "kind": "visor", "base": (0.88, 0.48, 0.06), "rough": 0.048, "metal": 0.92,
        "coat": 1.0, "hud_color": (1.0, 0.60, 0.10), "hud_strength": 0.22,
    },

    # --- Arden Marine Tactical Carapace (Deep Charcoal-Titanium matching MI_MilitaryArmor!) ---
    "marine_carapace_charcoal": {
        "kind": "painted_armor", "scan": "brushed_titanium", "uv_scale": 2.6,
        "base": (0.052, 0.062, 0.074), "rough": 0.40, "metal": 0.54, "bump": 0.24,
        "wear": 0.72, "chip_color": (0.48, 0.52, 0.58),
    },
    "marine_carapace_gunmetal": {
        "kind": "painted_armor", "scan": "brushed_titanium", "uv_scale": 3.2,
        "base": (0.025, 0.029, 0.036), "rough": 0.42, "metal": 0.68, "bump": 0.24,
        "wear": 0.62, "chip_color": (0.40, 0.44, 0.50),
    },
    "marine_stripe_orange": {
        "kind": "painted_armor", "scan": "painted_steel", "uv_scale": 2.8,
        "base": (0.64, 0.13, 0.012), "rough": 0.44, "metal": 0.14, "bump": 0.26,
        "wear": 0.58, "chip_color": (0.42, 0.45, 0.48),
    },
    "marine_undersuit": {
        "kind": "ribbed_rubber", "scan": "ship_fabric", "uv_scale": 7.5,
        "base": (0.016, 0.018, 0.022), "rough": 0.70, "metal": 0.0, "sheen": 0.22,
        "bump": 0.52, "weave_scale": 300.0, "weave_bump": 0.24,
    },
    "marine_visor_blue": {
        "kind": "visor", "base": (0.05, 0.26, 0.58), "rough": 0.042, "metal": 0.94,
        "coat": 1.0, "hud_color": (0.08, 0.76, 1.0), "hud_strength": 0.36,
    },

    # --- Industrial Rig Jumpsuit ---
    "ind_canvas_coverall": {
        "kind": "canvas", "scan": "canvas_tarp", "uv_scale": 4.4,
        "base": (0.082, 0.086, 0.074), "rough": 0.86, "metal": 0.0, "sheen": 0.42,
        "bump": 0.54, "weave_scale": 190.0, "weave_bump": 0.22, "grime": 0.52,
    },
    "ind_canvas_ochre": {
        "kind": "canvas", "scan": "canvas_tarp", "uv_scale": 4.4,
        "base": (0.20, 0.13, 0.055), "rough": 0.84, "metal": 0.0, "sheen": 0.40,
        "bump": 0.52, "weave_scale": 185.0, "weave_bump": 0.20, "grime": 0.48,
    },
    "ind_safety_amber": {
        "kind": "painted_armor", "scan": "painted_steel", "uv_scale": 2.4,
        "base": (0.72, 0.27, 0.010), "rough": 0.46, "metal": 0.24, "bump": 0.34,
        "wear": 0.78, "chip_color": (0.42, 0.44, 0.46),
    },
    "ind_hydraulic_steel": {
        "kind": "bare_metal", "scan": "brushed_titanium", "uv_scale": 3.5,
        "base": (0.58, 0.60, 0.63), "rough": 0.24, "metal": 0.96, "bump": 0.18,
    },
    "ind_hazard_hose": {
        "kind": "ribbed_rubber", "scan": "ship_fabric", "uv_scale": 9.0,
        "base": (0.024, 0.025, 0.028), "rough": 0.54, "metal": 0.05, "bump": 0.58,
        "weave_scale": 240.0, "weave_bump": 0.24,
    },

    # --- Meridian Concord Civic Coat (Andor Coruscant/Meridian tailored wool & composite) ---
    "civic_wool_cream": {
        "kind": "tailored_wool", "scan": "canvas_tarp", "uv_scale": 7.8,
        "base": (0.62, 0.57, 0.48), "rough": 0.78, "metal": 0.0, "sheen": 0.72,
        "bump": 0.22, "weave_scale": 340.0, "weave_bump": 0.14, "grime": 0.14,
    },
    "civic_wool_slate": {
        "kind": "tailored_wool", "scan": "canvas_tarp", "uv_scale": 7.8,
        "base": (0.044, 0.055, 0.076), "rough": 0.74, "metal": 0.0, "sheen": 0.68,
        "bump": 0.20, "weave_scale": 360.0, "weave_bump": 0.12, "grime": 0.12,
    },
    "civic_silk_lining": {
        "kind": "tailored_wool", "scan": "ship_fabric", "uv_scale": 8.0,
        "base": (0.14, 0.026, 0.028), "rough": 0.46, "metal": 0.0, "sheen": 0.85,
        "bump": 0.12, "weave_scale": 420.0, "weave_bump": 0.08, "grime": 0.06,
    },
    "civic_gold_clasp": {
        "kind": "bare_metal", "scan": "brushed_titanium", "uv_scale": 5.0,
        "base": (0.76, 0.58, 0.28), "rough": 0.22, "metal": 0.96, "bump": 0.12,
    },
    "civic_dress_leather": {
        "kind": "leather", "scan": "weathered_wood", "uv_scale": 5.5,
        "base": (0.020, 0.017, 0.016), "rough": 0.30, "metal": 0.0, "bump": 0.16,
        "pore_scale": 360.0, "wear": 0.10,
    },

    # --- Frontier Spacer Jacket (Rich Deep Waxed Mahogany Leather + Burnt-Crimson Scarf!) ---
    "frontier_waxed_leather": {
        "kind": "leather", "scan": "weathered_wood", "uv_scale": 4.2,
        "base": (0.118, 0.046, 0.020), "rough": 0.44, "metal": 0.0, "bump": 0.32,
        "pore_scale": 250.0, "wear": 0.62,
    },
    "frontier_leather_dark": {
        "kind": "leather", "scan": "weathered_wood", "uv_scale": 4.5,
        "base": (0.044, 0.021, 0.011), "rough": 0.48, "metal": 0.0, "bump": 0.30,
        "pore_scale": 270.0, "wear": 0.50,
    },
    "frontier_canvas_olive": {
        "kind": "canvas", "scan": "canvas_tarp", "uv_scale": 4.8,
        "base": (0.088, 0.092, 0.064), "rough": 0.86, "metal": 0.0, "sheen": 0.46,
        "bump": 0.50, "weave_scale": 200.0, "weave_bump": 0.20, "grime": 0.44,
    },
    "frontier_scarf_rust": {
        "kind": "canvas", "scan": "canvas_tarp", "uv_scale": 5.6,
        "base": (0.24, 0.046, 0.022), "rough": 0.90, "metal": 0.0, "sheen": 0.65,
        "bump": 0.58, "weave_scale": 175.0, "weave_bump": 0.24, "grime": 0.36,
    },
    "frontier_henley": {
        "kind": "canvas", "scan": "ship_fabric", "uv_scale": 6.2,
        "base": (0.22, 0.19, 0.15), "rough": 0.86, "metal": 0.0, "sheen": 0.46,
        "bump": 0.32, "weave_scale": 240.0, "weave_bump": 0.16, "grime": 0.30,
    },
    "frontier_pants_brown": {
        "kind": "canvas", "scan": "canvas_tarp", "uv_scale": 4.8,
        "base": (0.064, 0.056, 0.044), "rough": 0.86, "metal": 0.0, "sheen": 0.40,
        "bump": 0.52, "weave_scale": 195.0, "weave_bump": 0.22, "grime": 0.48,
    },
    "frontier_brass": {
        "kind": "bare_metal", "scan": "brushed_titanium", "uv_scale": 4.5,
        "base": (0.62, 0.42, 0.14), "rough": 0.30, "metal": 0.95, "bump": 0.18,
    },

    # --- Dockworker Vest Rig ---
    "dock_vest_charcoal": {
        "kind": "tech_fabric", "scan": "ship_fabric", "uv_scale": 5.0,
        "base": (0.044, 0.050, 0.058), "rough": 0.74, "metal": 0.0, "sheen": 0.42,
        "bump": 0.46, "weave_scale": 210.0, "weave_bump": 0.20, "grime": 0.28,
    },
    "dock_vest_amber": {
        "kind": "tech_fabric", "scan": "canvas_tarp", "uv_scale": 5.4,
        "base": (0.72, 0.30, 0.012), "rough": 0.68, "metal": 0.0, "sheen": 0.48,
        "bump": 0.38, "weave_scale": 220.0, "weave_bump": 0.18, "grime": 0.30,
    },
    "dock_tunic_ribbed": {
        "kind": "tech_fabric", "scan": "ship_fabric", "uv_scale": 7.0,
        "base": (0.060, 0.076, 0.092), "rough": 0.84, "metal": 0.0, "sheen": 0.48,
        "bump": 0.50, "weave_scale": 260.0, "weave_bump": 0.24, "grime": 0.22,
    },
    "dock_cargo_slate": {
        "kind": "canvas", "scan": "canvas_tarp", "uv_scale": 4.6,
        "base": (0.055, 0.062, 0.070), "rough": 0.84, "metal": 0.0, "sheen": 0.40,
        "bump": 0.48, "weave_scale": 195.0, "weave_bump": 0.20, "grime": 0.42,
    },

    # --- Shared Hardware (brushed_titanium ONLY — zero diamond treadplate!) ---
    "titanium_brushed": {
        "kind": "bare_metal", "scan": "brushed_titanium", "uv_scale": 4.0,
        "base": (0.56, 0.59, 0.64), "rough": 0.26, "metal": 0.95, "bump": 0.18,
    },
    "gunmetal_dark": {
        "kind": "bare_metal", "scan": "brushed_titanium", "uv_scale": 4.4,
        "base": (0.082, 0.090, 0.104), "rough": 0.36, "metal": 0.88, "bump": 0.22,
    },
    "webbing_dark": {
        "kind": "canvas", "scan": "canvas_tarp", "uv_scale": 8.0,
        "base": (0.032, 0.034, 0.032), "rough": 0.88, "metal": 0.0, "sheen": 0.32,
        "bump": 0.60, "weave_scale": 280.0, "weave_bump": 0.24, "grime": 0.25,
    },
    "webbing_tan": {
        "kind": "canvas", "scan": "canvas_tarp", "uv_scale": 8.0,
        "base": (0.22, 0.17, 0.11), "rough": 0.88, "metal": 0.0, "sheen": 0.36,
        "bump": 0.58, "weave_scale": 280.0, "weave_bump": 0.22, "grime": 0.30,
    },
    "rubber_seal": {
        "kind": "ribbed_rubber", "scan": "ship_fabric", "uv_scale": 7.5,
        "base": (0.016, 0.017, 0.020), "rough": 0.58, "metal": 0.0, "bump": 0.42,
        "weave_scale": 280.0, "weave_bump": 0.18,
    },
    "boot_leather": {
        "kind": "leather", "scan": "weathered_wood", "uv_scale": 4.5,
        "base": (0.032, 0.025, 0.020), "rough": 0.42, "metal": 0.0, "bump": 0.30,
        "pore_scale": 260.0, "wear": 0.42,
    },
    "boot_sole_rubber": {
        "kind": "ribbed_rubber", "scan": "ship_fabric", "uv_scale": 6.0,
        "base": (0.014, 0.015, 0.016), "rough": 0.80, "metal": 0.0, "bump": 0.48,
        "weave_scale": 200.0, "weave_bump": 0.20,
    },
    "emissive_cyan_hud": {
        "kind": "emissive_hud", "base": (0.02, 0.10, 0.16), "emit": (0.08, 0.80, 1.00), "strength": 6.5,
    },
    "emissive_amber_hud": {
        "kind": "emissive_hud", "base": (0.14, 0.07, 0.01), "emit": (1.00, 0.50, 0.06), "strength": 6.0,
    },
    "emissive_green_led": {
        "kind": "emissive_hud", "base": (0.02, 0.12, 0.04), "emit": (0.12, 1.00, 0.32), "strength": 7.5,
    },
    "emissive_white_lamp": {
        "kind": "emissive_hud", "base": (0.80, 0.82, 0.84), "emit": (1.00, 0.92, 0.78), "strength": 7.0,
    },
}


# ---------------------------------------------------------------------------
# glTF-Clean Export Material Builder
# ---------------------------------------------------------------------------

def build_export_material(slot_name: str, extra_spec: dict[str, Any] | None = None):
    mat = bpy.data.materials.get(slot_name)
    if mat is None:
        mat = bpy.data.materials.new(slot_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (200, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    spec = dict(MATERIAL_SPECS.get(slot_name, {}))
    if extra_spec:
        spec.update(extra_spec)

    base = spec.get("base", (0.35, 0.35, 0.35))
    rough = float(spec.get("rough", 0.55))
    metal = float(spec.get("metal", 0.0))
    kind = spec.get("kind", "canvas")

    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = ""
    vc.location = (-320, 180)
    base_col = _mix_rgba(nt, "MULTIPLY", 0.85, base, vc.outputs["Color"], loc=(-40, 180))
    nt.links.new(base_col, bsdf.inputs["Base Color"])

    _set_sock(bsdf, "Metallic", metal)
    _set_sock(bsdf, "Roughness", rough)

    if kind == "emissive_hud":
        emit = spec.get("emit", (0.15, 0.85, 1.0))
        _set_sock(bsdf, "Emission Color", (emit[0], emit[1], emit[2], 1.0))
        _set_sock(bsdf, "Emission Strength", float(spec.get("strength", 5.5)))
        _set_sock(bsdf, "Roughness", 0.14)
    elif kind == "visor":
        _set_sock(bsdf, "Coat Weight", float(spec.get("coat", 0.95)))
        _set_sock(bsdf, "Coat Roughness", 0.03)
        _set_sock(bsdf, "IOR", 1.54)
    elif kind in ("canvas", "tech_fabric", "tailored_wool"):
        _set_sock(bsdf, "Sheen Weight", float(spec.get("sheen", 0.45)))
        _set_sock(bsdf, "Sheen Roughness", 0.48)
    elif kind == "skin":
        _set_sock(bsdf, "Subsurface Weight", 0.24)
        _set_sock(bsdf, "Subsurface Scale", 0.008)

    return mat


# ---------------------------------------------------------------------------
# Full Dual-Scale Cycles OptiX Material Upgrader
# ---------------------------------------------------------------------------

def build_cycles_material(
    slot_name: str,
    *,
    extra_spec: dict[str, Any] | None = None,
    mat_override=None,
):
    mat = mat_override if mat_override is not None else (bpy.data.materials.get(slot_name) or bpy.data.materials.new(slot_name))
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1150, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (820, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    clean_name = slot_name.split(".")[0]
    spec = dict(MATERIAL_SPECS.get(clean_name, {}))
    if extra_spec:
        spec.update(extra_spec)

    kind = spec.get("kind", "canvas")
    base = spec.get("base", (0.35, 0.35, 0.35))
    rough = float(spec.get("rough", 0.58))
    metal = float(spec.get("metal", 0.0))

    # --- Showcase Stand-In Skin (Rich Natural Random Walk SSS — ZERO Chalky Blowout!) ---
    if kind == "skin":
        # Slightly deepen linear skin base so AgX renders natural warm human skin tones
        warm_base = (base[0] * 0.72, base[1] * 0.68, base[2] * 0.64)
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = ""
        vc.location = (-360, 220)
        col = _mix_rgba(nt, "MULTIPLY", 1.0, warm_base, vc.outputs["Color"], loc=(60, 220))
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.07
        ao.location = (-160, 40)
        col_ao = _mix_rgba(nt, "MULTIPLY", 0.34, col, ao.outputs["AO"], loc=(280, 180))
        nt.links.new(col_ao, bsdf.inputs["Base Color"])

        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-780, -240)
        pores = nt.nodes.new("ShaderNodeTexNoise")
        pores.inputs["Scale"].default_value = 240.0
        pores.inputs["Detail"].default_value = 8.0
        pores.inputs["Roughness"].default_value = 0.62
        pores.location = (-520, -240)
        nt.links.new(tc.outputs["Object"], pores.inputs["Vector"])

        r_map = nt.nodes.new("ShaderNodeMapRange")
        r_map.inputs["From Min"].default_value = 0.25
        r_map.inputs["From Max"].default_value = 0.75
        r_map.inputs["To Min"].default_value = max(0.34, rough - 0.10)
        r_map.inputs["To Max"].default_value = min(0.68, rough + 0.10)
        r_map.location = (180, -60)
        nt.links.new(pores.outputs["Fac"], r_map.inputs["Value"])
        nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.06
        bump.inputs["Distance"].default_value = 0.0012
        bump.location = (480, -260)
        nt.links.new(pores.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        _set_sock(bsdf, "Subsurface Weight", 0.28)
        _set_sock(bsdf, "Subsurface Scale", 0.008)
        _set_sock(bsdf, "Subsurface Radius", (1.0, 0.34, 0.18))
        _set_sock(bsdf, "Specular IOR Level", 0.42)
        _set_sock(bsdf, "Coat Weight", 0.06)
        _set_sock(bsdf, "Coat Roughness", 0.40)
        return mat

    # --- Showcase Stand-In Eyes (High-Contrast Dark Pupil + Rich Iris + Wet Cornea Catchlight!) ---
    if kind == "eye":
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = ""
        vc.location = (-440, 160)
        # Boost iris/pupil contrast slightly so eyes read crisp and alive (not washed-out white!)
        gam = nt.nodes.new("ShaderNodeGamma")
        gam.inputs["Gamma"].default_value = 1.65
        gam.location = (-180, 160)
        nt.links.new(vc.outputs["Color"], gam.inputs["Color"])
        col = _mix_rgba(nt, "MULTIPLY", 1.0, (0.76, 0.75, 0.73), gam.outputs["Color"], loc=(120, 160))
        nt.links.new(col, bsdf.inputs["Base Color"])
        _set_sock(bsdf, "Roughness", 0.035)
        _set_sock(bsdf, "IOR", 1.44)
        _set_sock(bsdf, "Coat Weight", 1.0)
        _set_sock(bsdf, "Coat Roughness", 0.015)
        _set_sock(bsdf, "Specular IOR Level", 0.65)
        return mat

    if kind == "hair":
        deep_hair = (base[0] * 0.72, base[1] * 0.70, base[2] * 0.68)
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = ""
        vc.location = (-360, 180)
        col = _mix_rgba(nt, "MULTIPLY", 1.0, deep_hair, vc.outputs["Color"], loc=(80, 180))
        nt.links.new(col, bsdf.inputs["Base Color"])
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-640, -180)
        strands = nt.nodes.new("ShaderNodeTexNoise")
        strands.inputs["Scale"].default_value = 160.0
        strands.inputs["Detail"].default_value = 10.0
        strands.location = (-400, -180)
        nt.links.new(tc.outputs["Object"], strands.inputs["Vector"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.24
        bump.inputs["Distance"].default_value = 0.002
        bump.location = (420, -200)
        nt.links.new(strands.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        _set_sock(bsdf, "Roughness", float(spec.get("rough", 0.40)))
        _set_sock(bsdf, "Sheen Weight", 0.45)
        _set_sock(bsdf, "Sheen Roughness", 0.35)
        _set_sock(bsdf, "Specular IOR Level", 0.52)
        return mat

    if kind == "visor":
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.32
        lw.location = (-420, 220)
        dark_core = (base[0] * 0.16, base[1] * 0.20, base[2] * 0.26)
        fres_col = _mix_rgba(nt, "MIX", lw.outputs["Facing"], dark_core, base, loc=(120, 220))
        nt.links.new(fres_col, bsdf.inputs["Base Color"])
        _set_sock(bsdf, "Metallic", float(spec.get("metal", 0.92)))
        _set_sock(bsdf, "Roughness", float(spec.get("rough", 0.045)))
        _set_sock(bsdf, "IOR", 1.56)
        _set_sock(bsdf, "Coat Weight", float(spec.get("coat", 1.0)))
        _set_sock(bsdf, "Coat Roughness", 0.025)
        hud_c = spec.get("hud_color", (0.12, 0.78, 1.0))
        _set_sock(bsdf, "Emission Color", (hud_c[0], hud_c[1], hud_c[2], 1.0))
        _set_sock(bsdf, "Emission Strength", float(spec.get("hud_strength", 0.28)))
        return mat

    if kind == "emissive_hud":
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-840, 0)
        wave_x = nt.nodes.new("ShaderNodeTexWave")
        wave_x.wave_type = "BANDS"
        wave_x.bands_direction = "X"
        wave_x.inputs["Scale"].default_value = 34.0
        wave_x.inputs["Distortion"].default_value = 0.0
        wave_x.location = (-560, 80)
        nt.links.new(tc.outputs["Object"], wave_x.inputs["Vector"])

        wave_z = nt.nodes.new("ShaderNodeTexWave")
        wave_z.wave_type = "BANDS"
        wave_z.bands_direction = "Z"
        wave_z.inputs["Scale"].default_value = 54.0
        wave_z.location = (-560, -120)
        nt.links.new(tc.outputs["Object"], wave_z.inputs["Vector"])

        grid = _mix_float(nt, 0.5, wave_x.outputs["Fac"], wave_z.outputs["Fac"], loc=(-260, 0))
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.location = (-40, 0)
        ramp.color_ramp.elements[0].position = 0.22
        ramp.color_ramp.elements[0].color = (0.30, 0.30, 0.30, 1.0)
        ramp.color_ramp.elements[1].position = 0.65
        ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(grid, ramp.inputs["Fac"])

        emit = spec.get("emit", (0.12, 0.85, 1.0))
        emit_col = _mix_rgba(nt, "MULTIPLY", 1.0, emit, ramp.outputs["Color"], loc=(280, -80))
        nt.links.new(emit_col, bsdf.inputs["Emission Color"])
        _set_sock(bsdf, "Base Color", (base[0], base[1], base[2], 1.0))
        _set_sock(bsdf, "Roughness", 0.12)
        _set_sock(bsdf, "Coat Weight", 0.90)
        _set_sock(bsdf, "Coat Roughness", 0.04)
        _set_sock(bsdf, "Emission Strength", float(spec.get("strength", 6.0)))
        return mat

    # --- General Dual-Scale Scanned PBR + Procedural Micro-Detail Graph ---
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1250, 0)

    mapping = nt.nodes.new("ShaderNodeMapping")
    uv_scale = float(spec.get("uv_scale", 4.0))
    mapping.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    mapping.location = (-1040, 0)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    scan_id = spec.get("scan", "canvas_tarp")
    paths = _tex_paths(scan_id)
    col_img = _load_image(paths["col"], "sRGB") if paths.get("col") else None
    nor_img = _load_image(paths["nor"], "Non-Color") if paths.get("nor") else None
    rough_img = _load_image(paths["rough"], "Non-Color") if paths.get("rough") else None
    ao_img = _load_image(paths["ao"], "Non-Color") if paths.get("ao") else None
    orm_img = _load_image(paths["orm"], "Non-Color") if paths.get("orm") else None

    if col_img is not None:
        tex_col = nt.nodes.new("ShaderNodeTexImage")
        tex_col.image = col_img
        tex_col.projection = "BOX"
        tex_col.projection_blend = 0.25
        tex_col.location = (-760, 320)
        nt.links.new(mapping.outputs["Vector"], tex_col.inputs["Vector"])

        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = 0.16
        hsv.inputs["Value"].default_value = 0.96
        hsv.location = (-460, 320)
        nt.links.new(tex_col.outputs["Color"], hsv.inputs["Color"])
        col_sock = _mix_rgba(nt, "MULTIPLY", 0.42, base, hsv.outputs["Color"], loc=(-220, 320))
    else:
        col_sock = base

    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = ""
    vc.location = (-460, 120)
    col_sock = _mix_rgba(nt, "MULTIPLY", 0.65, col_sock, vc.outputs["Color"], loc=(0, 260))

    macro_noise = nt.nodes.new("ShaderNodeTexNoise")
    macro_noise.inputs["Scale"].default_value = 8.5
    macro_noise.inputs["Detail"].default_value = 5.0
    macro_noise.inputs["Roughness"].default_value = 0.65
    macro_noise.location = (-760, -340)
    nt.links.new(tc.outputs["Object"], macro_noise.inputs["Vector"])

    macro_ramp = nt.nodes.new("ShaderNodeMapRange")
    macro_ramp.inputs["From Min"].default_value = 0.25
    macro_ramp.inputs["From Max"].default_value = 0.75
    macro_ramp.inputs["To Min"].default_value = 0.80
    macro_ramp.inputs["To Max"].default_value = 1.08
    macro_ramp.location = (-480, -340)
    nt.links.new(macro_noise.outputs["Fac"], macro_ramp.inputs["Value"])
    col_sock = _mix_rgba(nt, "MULTIPLY", 0.40, col_sock, macro_ramp.outputs["Result"], loc=(180, 260))

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.16
    ao.location = (-200, 40)
    grime_amt = float(spec.get("grime", 0.38 if kind in ("canvas", "leather") else 0.28))
    ao_pow = nt.nodes.new("ShaderNodeMath")
    ao_pow.operation = "POWER"
    ao_pow.inputs[1].default_value = 1.75
    ao_pow.location = (20, 40)
    nt.links.new(ao.outputs["AO"], ao_pow.inputs[0])
    col_sock = _mix_rgba(nt, "MULTIPLY", grime_amt, col_sock, ao_pow.outputs["Value"], loc=(360, 240))

    rough_sock: Any = rough
    if rough_img is not None:
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = rough_img
        tex_r.projection = "BOX"
        tex_r.projection_blend = 0.25
        tex_r.location = (-760, -40)
        nt.links.new(mapping.outputs["Vector"], tex_r.inputs["Vector"])
        rmap = nt.nodes.new("ShaderNodeMapRange")
        rmap.inputs["From Min"].default_value = 0.15
        rmap.inputs["From Max"].default_value = 0.85
        rmap.inputs["To Min"].default_value = max(0.12, rough - 0.14)
        rmap.inputs["To Max"].default_value = min(0.96, rough + 0.14)
        rmap.location = (-340, -40)
        nt.links.new(tex_r.outputs["Color"], rmap.inputs["Value"])
        rough_sock = rmap.outputs["Result"]
    elif orm_img is not None:
        tex_orm = nt.nodes.new("ShaderNodeTexImage")
        tex_orm.image = orm_img
        tex_orm.projection = "BOX"
        tex_orm.projection_blend = 0.25
        tex_orm.location = (-760, -40)
        nt.links.new(mapping.outputs["Vector"], tex_orm.inputs["Vector"])
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.location = (-500, -40)
        nt.links.new(tex_orm.outputs["Color"], sep.inputs["Color"])
        rmap = nt.nodes.new("ShaderNodeMapRange")
        rmap.inputs["From Min"].default_value = 0.15
        rmap.inputs["From Max"].default_value = 0.85
        rmap.inputs["To Min"].default_value = max(0.14, rough - 0.12)
        rmap.inputs["To Max"].default_value = min(0.96, rough + 0.12)
        rmap.location = (-280, -40)
        nt.links.new(sep.outputs["Green"], rmap.inputs["Value"])
        rough_sock = rmap.outputs["Result"]

    metal_sock: Any = metal

    if kind == "painted_armor":
        wear = float(spec.get("wear", 0.55))
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-480, 540)
        pt_ramp = nt.nodes.new("ShaderNodeMapRange")
        pt_ramp.clamp = True
        pt_ramp.inputs["From Min"].default_value = 0.508
        pt_ramp.inputs["From Max"].default_value = 0.565
        pt_ramp.inputs["To Min"].default_value = 0.0
        pt_ramp.inputs["To Max"].default_value = 1.0
        pt_ramp.location = (-240, 540)
        nt.links.new(geom.outputs["Pointiness"], pt_ramp.inputs["Value"])

        edge_mask = nt.nodes.new("ShaderNodeMath")
        edge_mask.operation = "MULTIPLY"
        edge_mask.use_clamp = True
        edge_mask.location = (0, 520)
        nt.links.new(pt_ramp.outputs["Result"], edge_mask.inputs[0])
        nt.links.new(macro_noise.outputs["Fac"], edge_mask.inputs[1])

        wear_scaled = nt.nodes.new("ShaderNodeMath")
        wear_scaled.operation = "MULTIPLY"
        wear_scaled.use_clamp = True
        wear_scaled.inputs[1].default_value = wear * 1.45
        wear_scaled.location = (180, 520)
        nt.links.new(edge_mask.outputs["Value"], wear_scaled.inputs[0])

        chip_c = spec.get("chip_color", (0.50, 0.54, 0.58))
        col_sock = _mix_rgba(nt, "MIX", wear_scaled.outputs["Value"], col_sock, chip_c, loc=(540, 260))
        metal_sock = _mix_float(nt, wear_scaled.outputs["Value"], metal, 0.92, loc=(540, 60))
        rough_sock = _mix_float(nt, wear_scaled.outputs["Value"], rough_sock, 0.25, loc=(540, -100))

    elif kind == "leather":
        wear = float(spec.get("wear", 0.48))
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-480, 520)
        pt_ramp = nt.nodes.new("ShaderNodeMapRange")
        pt_ramp.clamp = True
        pt_ramp.inputs["From Min"].default_value = 0.505
        pt_ramp.inputs["From Max"].default_value = 0.555
        pt_ramp.inputs["To Min"].default_value = 0.0
        pt_ramp.inputs["To Max"].default_value = wear * 0.65
        pt_ramp.location = (-220, 520)
        nt.links.new(geom.outputs["Pointiness"], pt_ramp.inputs["Value"])
        scuff_col = (min(1.0, base[0] * 1.65 + 0.03), min(1.0, base[1] * 1.50 + 0.015), min(1.0, base[2] * 1.35 + 0.008))
        col_sock = _mix_rgba(nt, "MIX", pt_ramp.outputs["Result"], col_sock, scuff_col, loc=(540, 260))
        rough_sock = _mix_float(nt, pt_ramp.outputs["Result"], rough_sock, max(0.24, rough - 0.14), loc=(540, -100))

    if isinstance(col_sock, (tuple, list)):
        _set_sock(bsdf, "Base Color", (col_sock[0], col_sock[1], col_sock[2], 1.0))
    else:
        nt.links.new(col_sock, bsdf.inputs["Base Color"])

    if isinstance(metal_sock, (int, float)):
        _set_sock(bsdf, "Metallic", float(metal_sock))
    else:
        nt.links.new(metal_sock, bsdf.inputs["Metallic"])

    if isinstance(rough_sock, (int, float)):
        _set_sock(bsdf, "Roughness", float(rough_sock))
    else:
        nt.links.new(rough_sock, bsdf.inputs["Roughness"])

    if kind in ("canvas", "tech_fabric", "tailored_wool"):
        _set_sock(bsdf, "Sheen Weight", float(spec.get("sheen", 0.45)))
        _set_sock(bsdf, "Sheen Roughness", 0.45)
        _set_sock(bsdf, "Specular IOR Level", 0.36)
    elif kind == "leather":
        _set_sock(bsdf, "Coat Weight", 0.16)
        _set_sock(bsdf, "Coat Roughness", 0.34)
        _set_sock(bsdf, "Specular IOR Level", 0.48)
    elif kind == "bare_metal":
        _set_sock(bsdf, "Anisotropic", 0.25)

    normal_chain = None
    if nor_img is not None:
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = nor_img
        tex_n.projection = "BOX"
        tex_n.projection_blend = 0.25
        tex_n.location = (-760, -640)
        nt.links.new(mapping.outputs["Vector"], tex_n.inputs["Vector"])
        scan_src = tex_n.outputs["Color"]
        if ao_img is not None:
            tex_ao = nt.nodes.new("ShaderNodeTexImage")
            tex_ao.image = ao_img
            tex_ao.projection = "BOX"
            tex_ao.projection_blend = 0.25
            tex_ao.location = (-760, -860)
            nt.links.new(mapping.outputs["Vector"], tex_ao.inputs["Vector"])
            scan_src = tex_ao.outputs["Color"]
        bump_scan = nt.nodes.new("ShaderNodeBump")
        bump_scan.inputs["Strength"].default_value = float(spec.get("bump", 0.34))
        bump_scan.inputs["Distance"].default_value = 0.0028
        bump_scan.location = (220, -620)
        nt.links.new(scan_src, bump_scan.inputs["Height"])
        normal_chain = bump_scan.outputs["Normal"]

    if kind in ("canvas", "tech_fabric", "tailored_wool", "ribbed_rubber"):
        w_scale = float(spec.get("weave_scale", 220.0))
        w1 = nt.nodes.new("ShaderNodeTexWave")
        w1.wave_type = "BANDS"
        w1.bands_direction = "DIAGONAL" if kind == "tailored_wool" else "X"
        w1.inputs["Scale"].default_value = w_scale
        w1.inputs["Distortion"].default_value = 0.32
        w1.location = (-440, -840)
        nt.links.new(tc.outputs["Object"], w1.inputs["Vector"])

        w2 = nt.nodes.new("ShaderNodeTexWave")
        w2.wave_type = "BANDS"
        w2.bands_direction = "Z"
        w2.inputs["Scale"].default_value = w_scale * 0.92
        w2.inputs["Distortion"].default_value = 0.24
        w2.location = (-440, -1040)
        nt.links.new(tc.outputs["Object"], w2.inputs["Vector"])

        weave = _mix_float(nt, 0.5, w1.outputs["Fac"], w2.outputs["Fac"], loc=(-160, -920))
        bump_micro = nt.nodes.new("ShaderNodeBump")
        bump_micro.inputs["Strength"].default_value = float(spec.get("weave_bump", 0.16))
        bump_micro.inputs["Distance"].default_value = 0.0012
        bump_micro.location = (520, -620)
        nt.links.new(weave, bump_micro.inputs["Height"])
        if normal_chain is not None:
            nt.links.new(normal_chain, bump_micro.inputs["Normal"])
        normal_chain = bump_micro.outputs["Normal"]

    elif kind == "leather":
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "F1"
        vor.inputs["Scale"].default_value = float(spec.get("pore_scale", 250.0))
        vor.location = (-360, -860)
        nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
        bump_pore = nt.nodes.new("ShaderNodeBump")
        bump_pore.inputs["Strength"].default_value = 0.24
        bump_pore.inputs["Distance"].default_value = 0.0014
        bump_pore.location = (520, -620)
        nt.links.new(vor.outputs["Distance"], bump_pore.inputs["Height"])
        if normal_chain is not None:
            nt.links.new(normal_chain, bump_pore.inputs["Normal"])
        normal_chain = bump_pore.outputs["Normal"]

    if normal_chain is not None:
        nt.links.new(normal_chain, bsdf.inputs["Normal"])

    return mat


def upgrade_object_materials_to_cycles(obj, skin_overrides: dict[str, dict[str, Any]] | None = None):
    if obj.type != "MESH":
        return
    for slot in obj.material_slots:
        if slot.material is None:
            continue
        raw = slot.material.name
        clean = raw.split(".")[0]
        extra = (skin_overrides or {}).get(clean)
        if clean in MATERIAL_SPECS or extra is not None:
            build_cycles_material(clean, extra_spec=extra, mat_override=slot.material)
