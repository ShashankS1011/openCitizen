"""SpaceGame Real Scanned PBR & Tiered Layered Material System (Blender Cycles GPU).

Replaces synthetic PIL/plastic textures with real CC0 scanned PBR maps from
SourceAssets/pbr_library/ combined with a 3-layer Cycles procedural weathering graph:
  - Layer 1: Base real scanned PBR (Albedo + Palette Tint + AO + Normal + Roughness + Metal)
             with Object-space Box/Triplanar projection (zero UV stretching on domes/cliffs!)
             and macro world-space breakup (zero tiling repetition).
  - Layer 2: Wealth / Condition Cavity Grime (ShaderNodeAmbientOcclusion) & Edge Wear
             (ShaderNodeNewGeometry.Pointiness + 3D noise).
  - Layer 3: Climate Accumulation driven by World Normal.Z + 3D drift noise:
             arctic (snow/frost), arid (desert sand/dust), volcanic (basalt ash/soot),
             temperate (damp moss & rain staining).

Public API:
  - enable_gpu_cycles(scene, samples=96, width=1600, height=900)
  - get_layered_material(name, base_id, *, tint=(1.0, 1.0, 1.0), climate="arid",
                         climate_amount=0.35, wealth=0.5, wear=0.4, uv_scale=1.0,
                         triplanar=True, emissive_color=None, emissive_strength=0.0,
                         rough_bias=0.0, metallic_override=None, bump_strength=1.0,
                         disp_strength=0.0)
  - get_emissive_material(name, color, strength=6.0)
  - get_glass_material(name, tint=(0.75, 0.88, 0.95), roughness=0.08, ior=1.45)
  - make_scifi_pad_material(name, climate="arid", wealth=0.5)
  - list_available_materials()

Compatible with Blender 4.2+ and Blender 5.x (Cycles OptiX / CUDA / CPU fallback).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import bpy

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
PBR_LIB_DIR = PROJECT / "SourceAssets" / "pbr_library"
MANIFEST_PATH = PBR_LIB_DIR / "manifest.json"

_MANIFEST_CACHE: dict[str, Any] | None = None


# ---------------------------------------------------------------------------
# Manifest & Image Cache Helpers
# ---------------------------------------------------------------------------

def _load_manifest() -> dict[str, Any]:
    global _MANIFEST_CACHE
    if _MANIFEST_CACHE is None:
        if not MANIFEST_PATH.exists():
            raise FileNotFoundError(
                f"Missing PBR library manifest at {MANIFEST_PATH}. "
                "Run `python3 Tools/assets/fetch_pbr_library.py` first."
            )
        _MANIFEST_CACHE = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return _MANIFEST_CACHE


def list_available_materials() -> dict[str, dict[str, Any]]:
    """Returns the canonical material dictionary from SourceAssets/pbr_library/manifest.json."""
    return dict(_load_manifest().get("materials", {}))


def _load_image_cached(filepath: Path, colorspace: str = "sRGB", pack: bool = False):
    """Loads an image into bpy.data.images once and reuses it across materials."""
    abs_str = str(filepath.resolve())
    # Stable, unique image datablock name derived from relative path under pbr_library
    try:
        rel = filepath.resolve().relative_to(PBR_LIB_DIR.resolve())
        key = f"pbr_{str(rel).replace(os.sep, '_')}"
    except ValueError:
        key = f"pbr_{filepath.name}"

    img = bpy.data.images.get(key)
    if img is None:
        img = bpy.data.images.load(abs_str, check_existing=True)
        img.name = key
    elif img.filepath != abs_str and not img.packed_file:
        img.filepath = abs_str

    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        # Fallback for alternate OCIO configs
        if colorspace == "Non-Color":
            for alt in ("Raw", "Linear", "Linear Rec.709"):
                try:
                    img.colorspace_settings.name = alt
                    break
                except Exception:
                    continue
    if pack:
        try:
            img.pack()
        except Exception:
            pass
    return img


def _set_input_if_exists(node, name: str, value) -> None:
    sock = node.inputs.get(name)
    if sock is not None:
        sock.default_value = value


def _mix_rgba(nt, blend_type: str, factor, col_a, col_b, loc=(0, 0), clamp_result: bool = True):
    """Blender 4+/5+ ShaderNodeMix in RGBA mode (sockets: 0=Factor, 6=A, 7=B -> 2=Result)."""
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = blend_type
    m.clamp_factor = True
    m.clamp_result = clamp_result
    m.location = loc

    if isinstance(factor, (int, float)):
        m.inputs[0].default_value = float(factor)
    else:
        nt.links.new(factor, m.inputs[0])

    if isinstance(col_a, (tuple, list)):
        a4 = (col_a[0], col_a[1], col_a[2], 1.0) if len(col_a) == 3 else tuple(col_a)
        m.inputs[6].default_value = a4
    else:
        nt.links.new(col_a, m.inputs[6])

    if isinstance(col_b, (tuple, list)):
        b4 = (col_b[0], col_b[1], col_b[2], 1.0) if len(col_b) == 3 else tuple(col_b)
        m.inputs[7].default_value = b4
    else:
        nt.links.new(col_b, m.inputs[7])

    return m.outputs[2]


def _mix_float(nt, factor, val_a, val_b, loc=(0, 0), clamp_result: bool = True):
    """Blender 4+/5+ ShaderNodeMix in FLOAT mode (sockets: 0=Factor, 2=A, 3=B -> 0=Result)."""
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "FLOAT"
    m.clamp_factor = True
    m.clamp_result = clamp_result
    m.location = loc

    if isinstance(factor, (int, float)):
        m.inputs[0].default_value = float(factor)
    else:
        nt.links.new(factor, m.inputs[0])

    if isinstance(val_a, (int, float)):
        m.inputs[2].default_value = float(val_a)
    else:
        nt.links.new(val_a, m.inputs[2])

    if isinstance(val_b, (int, float)):
        m.inputs[3].default_value = float(val_b)
    else:
        nt.links.new(val_b, m.inputs[3])

    return m.outputs[0]


def _math(nt, op: str, a, b=None, loc=(0, 0), use_clamp: bool = False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = use_clamp
    n.location = loc
    if isinstance(a, (int, float)):
        n.inputs[0].default_value = float(a)
    else:
        nt.links.new(a, n.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)):
            n.inputs[1].default_value = float(b)
        else:
            nt.links.new(b, n.inputs[1])
    return n.outputs[0]


def _map_range(nt, value, fmin, fmax, tmin=0.0, tmax=1.0, loc=(0, 0), clamp: bool = True, interp: str = "LINEAR"):
    n = nt.nodes.new("ShaderNodeMapRange")
    n.clamp = clamp
    n.interpolation_type = interp
    n.location = loc
    if isinstance(value, (int, float)):
        n.inputs["Value"].default_value = float(value)
    else:
        nt.links.new(value, n.inputs["Value"])
    n.inputs["From Min"].default_value = float(fmin)
    n.inputs["From Max"].default_value = float(fmax)
    n.inputs["To Min"].default_value = float(tmin)
    n.inputs["To Max"].default_value = float(tmax)
    return n.outputs["Result"]


def _clamp_val(val: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, float(val)))


# ---------------------------------------------------------------------------
# 1. GPU Cycles Configuration (OptiX -> CUDA -> CPU Fallback)
# ---------------------------------------------------------------------------

def enable_gpu_cycles(scene, samples: int = 96, width: int = 1600, height: int = 900) -> dict[str, Any]:
    """Configures Cycles for NVIDIA OptiX/CUDA GPU rendering with AgX & denoising.

    Falls back gracefully to CPU + OpenImageDenoise when no NVIDIA GPU is available.
    """
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = int(width)
    scene.render.resolution_y = int(height)
    scene.render.resolution_percentage = 100

    cycles = scene.cycles
    cycles.samples = int(samples)
    cycles.use_adaptive_sampling = True
    cycles.adaptive_threshold = 0.015
    cycles.max_bounces = 8
    cycles.diffuse_bounces = 4
    cycles.glossy_bounces = 4
    cycles.transparent_max_bounces = 8
    cycles.transmission_bounces = 6
    cycles.volume_bounces = 0
    cycles.caustics_reflective = False
    cycles.caustics_refractive = False

    # Enable NVIDIA GPU via OPTIX first, then CUDA
    selected_backend = "CPU"
    enabled_gpus: list[str] = []

    try:
        cprefs = bpy.context.preferences.addons["cycles"].preferences
        for backend in ("OPTIX", "CUDA"):
            try:
                cprefs.compute_device_type = backend
                # Blender 4+/5+ refreshes device list via get_devices() or refresh_devices()
                if hasattr(cprefs, "refresh_devices"):
                    cprefs.refresh_devices()
                cprefs.get_devices()
                gpu_devs = [d for d in cprefs.devices if d.type == backend]
                if gpu_devs:
                    for d in cprefs.devices:
                        d.use = (d.type == backend)
                    selected_backend = backend
                    enabled_gpus = [d.name for d in gpu_devs]
                    break
            except Exception:
                continue
    except Exception:
        pass

    if enabled_gpus:
        cycles.device = "GPU"
        cycles.adaptive_threshold = 0.015
    else:
        cycles.device = "CPU"
        cycles.adaptive_threshold = 0.02

    # Denoising: OpenImageDenoise (sharper detail & avoids NVIDIA 620+ OptiX denoiser weights error
    # while keeping full hardware OPTIX RT-core raytracing!)
    cycles.use_denoising = True
    chosen_denoiser = "OPENIMAGEDENOISE"
    try:
        cycles.denoiser = "OPENIMAGEDENOISE"
        if enabled_gpus and hasattr(cycles, "denoising_use_gpu"):
            cycles.denoising_use_gpu = True
    except Exception:
        pass

    try:
        cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    except Exception:
        pass

    # AgX Color Management with Medium High Contrast look
    vs = scene.view_settings
    for vt in ("AgX", "Filmic", "Standard"):
        try:
            vs.view_transform = vt
            break
        except Exception:
            continue
    for look in ("AgX - Medium High Contrast", "AgX - Punchy", "Medium High Contrast", "None"):
        try:
            vs.look = look
            break
        except Exception:
            continue
    vs.exposure = 0.0
    vs.gamma = 1.0

    info = {
        "engine": scene.render.engine,
        "device": cycles.device,
        "backend": selected_backend,
        "gpus": enabled_gpus,
        "denoiser": chosen_denoiser,
        "samples": int(samples),
        "resolution": (int(width), int(height)),
        "view_transform": vs.view_transform,
        "look": vs.look,
    }
    print(
        f"[pbr_materials] Cycles configured: device={info['device']} ({info['backend']}), "
        f"gpus={enabled_gpus or ['none']}, denoiser={chosen_denoiser}, "
        f"samples={samples}, {width}x{height}, {vs.view_transform}/{vs.look}",
        flush=True,
    )
    return info


# ---------------------------------------------------------------------------
# Internal Weathering Layer Builders (Layer 2: Wealth/Wear, Layer 3: Climate)
# ---------------------------------------------------------------------------

def _wire_climate_layer(
    nt,
    geom_node,
    tex_coord_node,
    col_sock,
    rough_sock,
    metal_sock,
    normal_sock,
    ao_cavity_sock,
    climate: str | None,
    climate_amount: float,
    x_base: int = 240,
):
    """Applies Layer 3 (Climate Accumulation) driven by World Normal.Z + 3D drift noise."""
    amt = _clamp_val(climate_amount, 0.0, 1.0)
    clim = (climate or "none").strip().lower()
    if amt <= 1e-4 or clim in ("none", "", "off"):
        return col_sock, rough_sock, metal_sock, normal_sock, None

    # World Normal.Z
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (x_base - 320, -480)
    nt.links.new(geom_node.outputs["Normal"], sep_n.inputs["Vector"])

    # 3D world-space drift noise (macro + fine)
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (x_base - 320, -680)
    n_macro.inputs["Scale"].default_value = 0.85
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.62
    nt.links.new(geom_node.outputs["Position"], n_macro.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.location = (x_base - 320, -900)
    n_fine.inputs["Scale"].default_value = 5.5
    n_fine.inputs["Detail"].default_value = 5.0
    n_fine.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom_node.outputs["Position"], n_fine.inputs["Vector"])

    drift = _mix_float(nt, 0.35, n_macro.outputs["Fac"], n_fine.outputs["Fac"], loc=(x_base - 120, -760))
    drift_signed = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", drift, 0.5, loc=(x_base, -760)), 0.48, loc=(x_base + 120, -760))

    # Upward slope mask modulated by drift noise
    up_mod = _math(nt, "ADD", sep_n.outputs["Z"], drift_signed, loc=(x_base + 240, -560))
    # Higher climate_amount lowers threshold so snow/sand drapes further down slopes
    thresh_lo = 0.86 - amt * 0.58
    thresh_hi = min(0.99, thresh_lo + 0.24)
    slope_mask = _map_range(nt, up_mod, thresh_lo, thresh_hi, 0.0, 1.0, loc=(x_base + 380, -560), interp="SMOOTHSTEP")
    # Scale gently by smoothstep(0..0.2) of amt so very low climate_amount fades naturally
    amt_gain = min(1.0, amt * 1.45)
    clim_mask = _math(nt, "MULTIPLY", slope_mask, amt_gain, loc=(x_base + 540, -560), use_clamp=True)

    subsurf_sock = None

    if clim == "arctic":
        # Bright crystalline snow/frost with slight blue-shadow bounce & soft normal pillowing
        snow_bright = _mix_rgba(nt, "MIX", n_fine.outputs["Fac"], (0.80, 0.86, 0.94), (0.93, 0.95, 0.98), loc=(x_base + 540, -340))
        col_sock = _mix_rgba(nt, "MIX", clim_mask, col_sock, snow_bright, loc=(x_base + 720, 200))
        snow_rough = _map_range(nt, n_fine.outputs["Fac"], 0.0, 1.0, 0.58, 0.72, loc=(x_base + 540, -180))
        rough_sock = _mix_float(nt, clim_mask, rough_sock, snow_rough, loc=(x_base + 720, 0))
        metal_sock = _mix_float(nt, clim_mask, metal_sock, 0.0, loc=(x_base + 720, -140))
        # Subtle subsurface scattering on snow pack
        subsurf_sock = _math(nt, "MULTIPLY", clim_mask, 0.14, loc=(x_base + 720, -280), use_clamp=True)
        # Soften sharp underlying bump under snow blanket
        if normal_sock is not None:
            snow_bump = nt.nodes.new("ShaderNodeBump")
            snow_bump.location = (x_base + 720, -440)
            snow_bump.inputs["Strength"].default_value = 0.12
            snow_bump.inputs["Distance"].default_value = 0.015
            nt.links.new(n_fine.outputs["Fac"], snow_bump.inputs["Height"])
            # Blend from original normal to soft snow normal
            mix_n = nt.nodes.new("ShaderNodeMix")
            mix_n.data_type = "VECTOR"
            mix_n.clamp_factor = True
            mix_n.location = (x_base + 900, -440)
            nt.links.new(_math(nt, "MULTIPLY", clim_mask, 0.78, loc=(x_base + 820, -560), use_clamp=True), mix_n.inputs[0])
            nt.links.new(normal_sock, mix_n.inputs[4])
            nt.links.new(snow_bump.outputs["Normal"], mix_n.inputs[5])
            normal_sock = mix_n.outputs[1]

    elif clim == "arid":
        # Warm pale desert sand/dust settled in horizontal ledges & AO crevices
        crev_sand = _math(nt, "MULTIPLY", ao_cavity_sock, amt * 0.65, loc=(x_base + 400, -760), use_clamp=True)
        sand_mask = _math(nt, "MAXIMUM", clim_mask, crev_sand, loc=(x_base + 560, -680), use_clamp=True)
        sand_col = _mix_rgba(nt, "MIX", n_macro.outputs["Fac"], (0.56, 0.43, 0.29), (0.72, 0.58, 0.42), loc=(x_base + 540, -340))
        col_sock = _mix_rgba(nt, "MIX", _math(nt, "MULTIPLY", sand_mask, 0.88, loc=(x_base + 620, -620), use_clamp=True), col_sock, sand_col, loc=(x_base + 720, 200))
        rough_sock = _mix_float(nt, sand_mask, rough_sock, 0.89, loc=(x_base + 720, 0))
        metal_sock = _mix_float(nt, sand_mask, metal_sock, 0.0, loc=(x_base + 720, -140))

    elif clim == "volcanic":
        # Dark charcoal basalt ash & matte soot accumulation
        crev_ash = _math(nt, "MULTIPLY", ao_cavity_sock, amt * 0.55, loc=(x_base + 400, -760), use_clamp=True)
        ash_mask = _math(nt, "MAXIMUM", clim_mask, crev_ash, loc=(x_base + 560, -680), use_clamp=True)
        ash_col = _mix_rgba(nt, "MIX", n_fine.outputs["Fac"], (0.045, 0.043, 0.042), (0.11, 0.105, 0.10), loc=(x_base + 540, -340))
        col_sock = _mix_rgba(nt, "MIX", _math(nt, "MULTIPLY", ash_mask, 0.90, loc=(x_base + 620, -620), use_clamp=True), col_sock, ash_col, loc=(x_base + 720, 200))
        rough_sock = _mix_float(nt, ash_mask, rough_sock, 0.91, loc=(x_base + 720, 0))
        metal_sock = _mix_float(nt, ash_mask, metal_sock, 0.0, loc=(x_base + 720, -140))

    elif clim == "temperate":
        # Muted olive damp moss on upward ledges + dark rain-dampened staining in crevices
        moss_col = _mix_rgba(nt, "MIX", n_fine.outputs["Fac"], (0.08, 0.14, 0.055), (0.19, 0.25, 0.10), loc=(x_base + 540, -340))
        # Damp darkening along crevices / lower slopes
        damp_mask = _math(nt, "MULTIPLY", ao_cavity_sock, amt * 0.55, loc=(x_base + 400, -760), use_clamp=True)
        col_damp = _mix_rgba(nt, "MULTIPLY", damp_mask, col_sock, (0.58, 0.60, 0.54), loc=(x_base + 600, 200))
        col_sock = _mix_rgba(nt, "MIX", _math(nt, "MULTIPLY", clim_mask, 0.86, loc=(x_base + 620, -620), use_clamp=True), col_damp, moss_col, loc=(x_base + 760, 200))
        rough_damp = _mix_float(nt, damp_mask, rough_sock, 0.52, loc=(x_base + 600, 0))
        rough_sock = _mix_float(nt, clim_mask, rough_damp, 0.72, loc=(x_base + 760, 0))
        metal_sock = _mix_float(nt, clim_mask, metal_sock, 0.0, loc=(x_base + 760, -140))

    else:
        # Unknown climate fallback -> subtle neutral dust
        dust_col = (0.42, 0.40, 0.37)
        col_sock = _mix_rgba(nt, "MIX", _math(nt, "MULTIPLY", clim_mask, 0.65, loc=(x_base + 620, -620), use_clamp=True), col_sock, dust_col, loc=(x_base + 720, 200))
        rough_sock = _mix_float(nt, clim_mask, rough_sock, 0.86, loc=(x_base + 720, 0))

    return col_sock, rough_sock, metal_sock, normal_sock, subsurf_sock


# ---------------------------------------------------------------------------
# 2. Tiered Layered Material Builder
# ---------------------------------------------------------------------------

def get_layered_material(
    name: str,
    base_id: str,
    *,
    tint: tuple[float, float, float] = (1.0, 1.0, 1.0),
    climate: str = "arid",
    climate_amount: float = 0.35,
    wealth: float = 0.5,
    wear: float = 0.4,
    uv_scale: float = 1.0,
    triplanar: bool = True,
    emissive_color: tuple[float, float, float] | None = None,
    emissive_strength: float = 0.0,
    rough_bias: float = 0.0,
    metallic_override: float | None = None,
    bump_strength: float = 1.0,
    disp_strength: float = 0.0,
):
    """Creates (or retrieves cached) 3-layer Cycles PBR material backed by real CC0 scans."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mats = list_available_materials()
    if base_id not in mats:
        raise KeyError(
            f"Unknown PBR material base_id={base_id!r}. "
            f"Available canonical IDs: {sorted(mats.keys())}"
        )
    spec = mats[base_id]
    maps = spec.get("maps", {})

    wealth = _clamp_val(wealth, 0.0, 1.0)
    wear = _clamp_val(wear, 0.0, 1.0)
    climate_amount = _clamp_val(climate_amount, 0.0, 1.0)

    default_tint = spec.get("default_tint", [1.0, 1.0, 1.0])
    eff_tint = (
        float(tint[0]) * float(default_tint[0]),
        float(tint[1]) * float(default_tint[1]),
        float(tint[2]) * float(default_tint[2]),
    )
    is_metal = bool(spec.get("is_metal", False))
    rough_lo, rough_hi = spec.get("rough_clamp", [0.35, 0.95])
    if not is_metal:
        rough_lo = max(0.35, float(rough_lo))
    rough_hi = min(0.98, float(rough_hi))

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (
        _clamp_val(eff_tint[0], 0.0, 1.0),
        _clamp_val(eff_tint[1], 0.0, 1.0),
        _clamp_val(eff_tint[2], 0.0, 1.0),
        1.0,
    )
    mat.metallic = float(metallic_override) if metallic_override is not None else float(spec.get("default_metallic", 0.0))
    mat.roughness = 0.5 * (rough_lo + rough_hi)

    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1400, 100)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1080, 100)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Anti-plastic physically based defaults
    _set_input_if_exists(bsdf, "Specular IOR Level", 0.42)
    _set_input_if_exists(bsdf, "Coat Weight", 0.0)
    _set_input_if_exists(bsdf, "Coat Roughness", 0.5)

    # Coordinate setup: Object-space Box/Triplanar OR UV
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1380, 120)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-1180, 120)
    phys_m = float(spec.get("physical_size_m", 2.0))
    if triplanar:
        s = float(uv_scale) / max(phys_m, 0.05)
        mapping.inputs["Scale"].default_value = (s, s, s)
        nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])
    else:
        s = float(uv_scale)
        mapping.inputs["Scale"].default_value = (s, s, 1.0)
        nt.links.new(tc.outputs["UV"], mapping.inputs["Vector"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-680, -680)

    def _add_tex(slot_key: str, colorspace: str, loc: tuple[int, int]):
        rel = maps.get(slot_key)
        if not rel:
            return None
        path = PBR_LIB_DIR / rel
        if not path.exists():
            return None
        node = nt.nodes.new("ShaderNodeTexImage")
        node.location = loc
        node.image = _load_image_cached(path, colorspace=colorspace)
        if triplanar:
            node.projection = "BOX"
            node.projection_blend = 0.25
        else:
            node.projection = "FLAT"
        nt.links.new(mapping.outputs["Vector"], node.inputs["Vector"])
        return node

    # -----------------------------------------------------------------------
    # LAYER 1: Real Scanned PBR Base + Palette Tint + AO + Macro Breakup
    # -----------------------------------------------------------------------
    n_col = _add_tex("col", "sRGB", (-900, 420))
    n_ao = _add_tex("ao", "Non-Color", (-900, 140))
    n_rough = _add_tex("rough", "Non-Color", (-900, -140))
    n_metal = _add_tex("metal", "Non-Color", (-900, -420))
    n_nor = _add_tex("nor_gl", "Non-Color", (-900, -720))
    n_disp = _add_tex("disp", "Non-Color", (-900, -1000))

    # Base Albedo + Tint
    if n_col is not None:
        col_sock = n_col.outputs["Color"]
        # Brushed titanium: lift dark oxidized scan into clean satin architectural titanium metal
        if base_id == "brushed_titanium":
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.location = (-700, 460)
            hsv.inputs["Saturation"].default_value = 0.20
            hsv.inputs["Value"].default_value = 2.65
            nt.links.new(col_sock, hsv.inputs["Color"])
            col_sock = _mix_rgba(nt, "MIX", 0.38, hsv.outputs["Color"], (0.68, 0.72, 0.77), loc=(-600, 460))
        # Painted steel: high wealth blends freshly painted satin coat over raw rust scan
        elif base_id == "painted_steel" and wealth > 0.55:
            paint_cov = _clamp_val((wealth - 0.55) * 1.95, 0.0, 0.82)
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.location = (-700, 460)
            hsv.inputs["Saturation"].default_value = 0.25
            hsv.inputs["Value"].default_value = 1.45
            nt.links.new(col_sock, hsv.inputs["Color"])
            col_sock = _mix_rgba(nt, "MIX", paint_cov, col_sock, hsv.outputs["Color"], loc=(-600, 460))

        if any(abs(c - 1.0) > 1e-3 for c in eff_tint):
            col_sock = _mix_rgba(nt, "MULTIPLY", 1.0, col_sock, eff_tint, loc=(-500, 420))
    else:
        col_sock = eff_tint

    # Multiply scanned AO gently into Base Color for physical micro-cavity richness
    if n_ao is not None:
        col_sock = _mix_rgba(nt, "MULTIPLY", 0.48, col_sock, n_ao.outputs["Color"], loc=(-380, 420))

    # Macro world-space breakup (eliminates visible tiling on large facades/terrain)
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-680, 620)
    n_macro.inputs["Scale"].default_value = 0.22
    n_macro.inputs["Detail"].default_value = 4.0
    n_macro.inputs["Roughness"].default_value = 0.55
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    # Slightly stronger macro variation when wealth is low (weathered patchy walls)
    var_amp = 0.08 + (1.0 - wealth) * 0.14
    macro_col = _mix_rgba(
        nt,
        "MIX",
        n_macro.outputs["Fac"],
        (1.0 - var_amp, 1.0 - var_amp * 1.05, 1.0 - var_amp * 1.12),
        (1.0 + var_amp * 0.55, 1.0 + var_amp * 0.50, 1.0 + var_amp * 0.45),
        loc=(-460, 620),
        clamp_result=False,
    )
    col_sock = _mix_rgba(nt, "MULTIPLY", 0.85, col_sock, macro_col, loc=(-200, 420))

    # Roughness + rough_bias + realistic clamp
    # Low wealth slightly dulls & roughens surfaces; high wealth keeps them crisper
    wealth_rough_shift = (0.5 - wealth) * 0.14 + float(rough_bias)
    if base_id == "brushed_titanium":
        wealth_rough_shift -= 0.16
    if n_rough is not None:
        r_raw = _math(nt, "ADD", n_rough.outputs["Color"], wealth_rough_shift, loc=(-540, -140))
    else:
        r_raw = _math(nt, "ADD", 0.5 * (rough_lo + rough_hi), wealth_rough_shift, loc=(-540, -140))
    rough_sock = _map_range(nt, r_raw, rough_lo, rough_hi, rough_lo, rough_hi, loc=(-360, -140), clamp=True)

    # Metallic
    if metallic_override is not None:
        metal_sock = _math(nt, "ADD", float(metallic_override), 0.0, loc=(-420, -400), use_clamp=True)
    elif is_metal and n_metal is not None:
        # For brushed_titanium, keep high metallic response; for rusted metals, let metal.jpg drive bare vs rust
        if base_id == "brushed_titanium":
            metal_sock = _map_range(nt, n_metal.outputs["Color"], 0.0, 1.0, 0.72, 0.94, loc=(-420, -400), clamp=True)
        else:
            metal_sock = n_metal.outputs["Color"]
    else:
        metal_sock = _math(nt, "ADD", float(spec.get("default_metallic", 0.0)), 0.0, loc=(-420, -400), use_clamp=True)

    # Normal & Micro-Relief Bump
    eff_bump = float(bump_strength) * float(spec.get("bump_default", 1.0))
    normal_sock = None
    if n_nor is not None and eff_bump > 1e-4:
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (-480, -720)
        nmap.inputs["Strength"].default_value = eff_bump * (0.72 if triplanar else 1.0)
        nt.links.new(n_nor.outputs["Color"], nmap.inputs["Color"])
        normal_sock = nmap.outputs["Normal"]

    if n_disp is not None and eff_bump > 1e-4:
        # Chaining gentle height bump guarantees crisp 3D relief even on zero-UV box-projected meshes
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (-260, -820)
        bump.inputs["Strength"].default_value = _clamp_val(eff_bump * (0.48 if triplanar else 0.25), 0.0, 1.0)
        bump.inputs["Distance"].default_value = 0.022
        nt.links.new(n_disp.outputs["Color"], bump.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, bump.inputs["Normal"])
        normal_sock = bump.outputs["Normal"]

    # Optional true Cycles Displacement output
    if n_disp is not None and float(disp_strength) > 1e-5:
        disp_node = nt.nodes.new("ShaderNodeDisplacement")
        disp_node.location = (1080, -340)
        disp_node.inputs["Midlevel"].default_value = 0.5
        disp_node.inputs["Scale"].default_value = float(disp_strength)
        nt.links.new(n_disp.outputs["Color"], disp_node.inputs["Height"])
        nt.links.new(disp_node.outputs["Displacement"], out.inputs["Displacement"])

    # -----------------------------------------------------------------------
    # LAYER 2: Wealth / Condition Cavity Grime (AO) & Edge Wear (Pointiness)
    # -----------------------------------------------------------------------
    grime_intensity = _clamp_val((1.0 - wealth) * 0.65 + wear * 0.35, 0.0, 1.0)
    edge_intensity = _clamp_val(wear * 0.70 + (1.0 - wealth) * 0.35, 0.0, 1.0)

    ao_node = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_node.samples = 8
    ao_node.only_local = True
    ao_node.location = (-360, 120)
    ao_node.inputs["Distance"].default_value = 0.60

    n_grime = nt.nodes.new("ShaderNodeTexNoise")
    n_grime.location = (-360, -40)
    n_grime.inputs["Scale"].default_value = 3.8
    n_grime.inputs["Detail"].default_value = 6.0
    n_grime.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], n_grime.inputs["Vector"])

    # Cavity mask = (1 - AO) mapped smoothly and broken up by 3D grime noise
    ao_inv = _math(nt, "SUBTRACT", 1.0, ao_node.outputs["AO"], loc=(-180, 140), use_clamp=True)
    ao_cavity = _map_range(nt, ao_inv, 0.04, 0.58, 0.0, 1.0, loc=(-20, 140), interp="SMOOTHSTEP")
    grime_noise_mod = _map_range(nt, n_grime.outputs["Fac"], 0.22, 0.80, 0.38, 1.15, loc=(-20, -40))
    grime_mask = _math(
        nt,
        "MULTIPLY",
        _math(nt, "MULTIPLY", ao_cavity, grime_noise_mod, loc=(130, 80)),
        grime_intensity,
        loc=(260, 80),
        use_clamp=True,
    )

    # Low-wealth derelict surface staining (visible across open panels too, not only corners)
    derelict_amt = _clamp_val((0.55 - wealth) * 1.65, 0.0, 1.0)
    if derelict_amt > 1e-3:
        n_stain = nt.nodes.new("ShaderNodeTexNoise")
        n_stain.location = (-360, 280)
        n_stain.inputs["Scale"].default_value = 1.65
        n_stain.inputs["Detail"].default_value = 7.0
        n_stain.inputs["Roughness"].default_value = 0.72
        nt.links.new(geom.outputs["Position"], n_stain.inputs["Vector"])
        stain_mask = _math(
            nt,
            "MULTIPLY",
            _map_range(nt, n_stain.outputs["Fac"], 0.36, 0.72, 0.0, 1.0, loc=(-120, 280), interp="SMOOTHSTEP"),
            derelict_amt * 0.72,
            loc=(60, 280),
            use_clamp=True,
        )
        stain_col = (0.13, 0.068, 0.036) if is_metal else (0.085, 0.072, 0.058)
        col_sock = _mix_rgba(nt, "MIX", stain_mask, col_sock, stain_col, loc=(180, 420))
        rough_sock = _mix_float(nt, stain_mask, rough_sock, 0.92, loc=(180, -140))
        if is_metal:
            metal_sock = _mix_float(nt, stain_mask, metal_sock, 0.06, loc=(180, -400))

    # Apply dark crevice grime/soot
    grime_col = (0.042, 0.036, 0.030)
    col_sock = _mix_rgba(nt, "MIX", _math(nt, "MULTIPLY", grime_mask, 0.82, loc=(320, 260), use_clamp=True), col_sock, grime_col, loc=(440, 420))
    rough_sock = _mix_float(nt, grime_mask, rough_sock, 0.93, loc=(440, -140))
    metal_sock = _mix_float(nt, grime_mask, metal_sock, 0.04, loc=(440, -400))

    # Edge wear via Pointiness + fine procedural scuff breakup
    n_scuff = nt.nodes.new("ShaderNodeTexNoise")
    n_scuff.location = (-20, -240)
    n_scuff.inputs["Scale"].default_value = 11.0
    n_scuff.inputs["Detail"].default_value = 6.0
    n_scuff.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_scuff.inputs["Vector"])

    pt_edge = _map_range(nt, geom.outputs["Pointiness"], 0.515, 0.595, 0.0, 1.0, loc=(150, -240), interp="SMOOTHSTEP")
    scuff_mod = _map_range(nt, n_scuff.outputs["Fac"], 0.25, 0.78, 0.25, 1.25, loc=(150, -420))
    edge_mask = _math(
        nt,
        "MULTIPLY",
        _math(nt, "MULTIPLY", pt_edge, scuff_mod, loc=(300, -260)),
        edge_intensity * 0.72,
        loc=(420, -260),
        use_clamp=True,
    )

    if is_metal:
        # Scratched bare metallic edge highlight
        edge_col = (0.58, 0.60, 0.63)
        col_sock = _mix_rgba(nt, "MIX", edge_mask, col_sock, edge_col, loc=(580, 420))
        rough_sock = _mix_float(nt, edge_mask, rough_sock, 0.36, loc=(580, -140))
        metal_sock = _mix_float(nt, edge_mask, metal_sock, 0.90, loc=(580, -400))
    else:
        # Chipped pale dusty masonry/plaster/wood edge
        edge_col = (
            _clamp_val(eff_tint[0] * 0.72 + 0.14, 0.0, 0.92),
            _clamp_val(eff_tint[1] * 0.68 + 0.13, 0.0, 0.90),
            _clamp_val(eff_tint[2] * 0.62 + 0.11, 0.0, 0.86),
        )
        col_sock = _mix_rgba(nt, "MIX", _math(nt, "MULTIPLY", edge_mask, 0.55, loc=(500, 320), use_clamp=True), col_sock, edge_col, loc=(580, 420))
        rough_sock = _mix_float(nt, edge_mask, rough_sock, 0.88, loc=(580, -140))

    # -----------------------------------------------------------------------
    # LAYER 3: Climate Accumulation (arctic / arid / volcanic / temperate)
    # -----------------------------------------------------------------------
    col_sock, rough_sock, metal_sock, normal_sock, subsurf_sock = _wire_climate_layer(
        nt,
        geom_node=geom,
        tex_coord_node=tc,
        col_sock=col_sock,
        rough_sock=rough_sock,
        metal_sock=metal_sock,
        normal_sock=normal_sock,
        ao_cavity_sock=ao_cavity,
        climate=climate,
        climate_amount=climate_amount,
        x_base=320,
    )

    # Connect final layered outputs to Principled BSDF
    nt.links.new(col_sock, bsdf.inputs["Base Color"])
    nt.links.new(rough_sock, bsdf.inputs["Roughness"])
    nt.links.new(metal_sock, bsdf.inputs["Metallic"])
    if normal_sock is not None:
        nt.links.new(normal_sock, bsdf.inputs["Normal"])
    if subsurf_sock is not None and bsdf.inputs.get("Subsurface Weight") is not None:
        nt.links.new(subsurf_sock, bsdf.inputs["Subsurface Weight"])

    # Optional Emissive
    if emissive_color is not None and float(emissive_strength) > 0.0:
        ec = (float(emissive_color[0]), float(emissive_color[1]), float(emissive_color[2]), 1.0)
        _set_input_if_exists(bsdf, "Emission Color", ec)
        _set_input_if_exists(bsdf, "Emission Strength", float(emissive_strength))

    return mat


# ---------------------------------------------------------------------------
# 3. Emissive & Architectural Glass Helpers
# ---------------------------------------------------------------------------

def get_emissive_material(name: str, color: tuple[float, float, float], strength: float = 6.0):
    """Creates or returns a clean emissive light/signage/beacon material."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    c4 = (float(color[0]), float(color[1]), float(color[2]), 1.0)
    mat.diffuse_color = c4

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (380, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (80, 0)
    bsdf.inputs["Base Color"].default_value = c4
    bsdf.inputs["Roughness"].default_value = 0.25
    _set_input_if_exists(bsdf, "Specular IOR Level", 0.35)
    _set_input_if_exists(bsdf, "Emission Color", c4)
    _set_input_if_exists(bsdf, "Emission Strength", float(strength))
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def get_glass_material(
    name: str,
    tint: tuple[float, float, float] = (0.75, 0.88, 0.95),
    roughness: float = 0.08,
    ior: float = 1.45,
):
    """Creates or returns a physically based Cycles architectural glass material.

    Uses a Shadow Ray Transparent bypass so sunlit glass lets daylight cleanly
    into navigable interiors without Cycles caustic noise.
    """
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    c4 = (float(tint[0]), float(tint[1]), float(tint[2]), 0.45)
    mat.diffuse_color = c4

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (-40, 120)
    bsdf.inputs["Base Color"].default_value = (float(tint[0]), float(tint[1]), float(tint[2]), 1.0)
    bsdf.inputs["Roughness"].default_value = _clamp_val(roughness, 0.02, 0.45)
    bsdf.inputs["IOR"].default_value = float(ior)
    _set_input_if_exists(bsdf, "Transmission Weight", 0.88)
    _set_input_if_exists(bsdf, "Specular IOR Level", 0.55)
    _set_input_if_exists(bsdf, "Coat Weight", 0.0)

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (-40, -180)
    transp.inputs["Color"].default_value = (
        min(1.0, float(tint[0]) * 0.92 + 0.08),
        min(1.0, float(tint[1]) * 0.92 + 0.08),
        min(1.0, float(tint[2]) * 0.92 + 0.08),
        1.0,
    )

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-40, 320)

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (300, 40)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    return mat


# ---------------------------------------------------------------------------
# 4. Sci-Fi Starport Landing Pad Material (Real Asphalt + Sci-Fi Markings)
# ---------------------------------------------------------------------------

def make_scifi_pad_material(name: str, climate: str = "arid", wealth: float = 0.5):
    """Blends real scanned `asphalt_pad` with `decals/scifi_pad_markings.png`
    (octagonal reticle, chevrons, PAD 01, exhaust grate — ZERO helicopter 'H'!)
    plus wealth wear & climate weathering.
    """
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    manifest = _load_manifest()
    asphalt = manifest["materials"]["asphalt_pad"]
    maps = asphalt["maps"]
    pad_decal_rel = manifest.get("decals", {}).get("scifi_pad_markings", {}).get("path", "decals/scifi_pad_markings.png")
    pad_decal_path = PBR_LIB_DIR / pad_decal_rel

    wealth = _clamp_val(wealth, 0.0, 1.0)
    climate_amount = 0.38 if (climate or "none").lower() != "none" else 0.0

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (0.24, 0.24, 0.25, 1.0)

    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1380, 100)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1060, 100)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _set_input_if_exists(bsdf, "Specular IOR Level", 0.42)
    _set_input_if_exists(bsdf, "Coat Weight", 0.0)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1320, 120)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-680, -680)

    # Tiled UV mapping for crisp up-close tarmac detail (4x4 repeats across pad deck)
    mp_tarmac = nt.nodes.new("ShaderNodeMapping")
    mp_tarmac.location = (-1100, 260)
    mp_tarmac.inputs["Scale"].default_value = (4.0, 4.0, 1.0)
    nt.links.new(tc.outputs["UV"], mp_tarmac.inputs["Vector"])

    def _tarmac_tex(key: str, cs: str, loc):
        rel = maps.get(key)
        if not rel or not (PBR_LIB_DIR / rel).exists():
            return None
        n = nt.nodes.new("ShaderNodeTexImage")
        n.location = loc
        n.image = _load_image_cached(PBR_LIB_DIR / rel, colorspace=cs)
        nt.links.new(mp_tarmac.outputs["Vector"], n.inputs["Vector"])
        return n

    n_col = _tarmac_tex("col", "sRGB", (-840, 420))
    n_ao = _tarmac_tex("ao", "Non-Color", (-840, 160))
    n_rough = _tarmac_tex("rough", "Non-Color", (-840, -100))
    n_nor = _tarmac_tex("nor_gl", "Non-Color", (-840, -380))
    n_disp = _tarmac_tex("disp", "Non-Color", (-840, -640))

    col_sock = n_col.outputs["Color"] if n_col else (0.18, 0.18, 0.19)
    if n_ao:
        col_sock = _mix_rgba(nt, "MULTIPLY", 0.50, col_sock, n_ao.outputs["Color"], loc=(-540, 380))

    # Darken slightly for realistic aerospace landing pad tarmac contrast
    col_sock = _mix_rgba(nt, "MULTIPLY", 1.0, col_sock, (0.76, 0.77, 0.78), loc=(-360, 380))

    rough_sock = _map_range(nt, n_rough.outputs["Color"], 0.0, 1.0, 0.70, 0.96, loc=(-540, -100)) if n_rough else _math(nt, "ADD", 0.84, 0.0, loc=(-540, -100))
    metal_sock = _math(nt, "ADD", 0.0, 0.0, loc=(-540, -260))

    normal_sock = None
    if n_nor:
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (-540, -400)
        nmap.inputs["Strength"].default_value = 0.95
        nt.links.new(n_nor.outputs["Color"], nmap.inputs["Color"])
        normal_sock = nmap.outputs["Normal"]
    if n_disp:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (-340, -520)
        bump.inputs["Strength"].default_value = 0.30
        bump.inputs["Distance"].default_value = 0.018
        nt.links.new(n_disp.outputs["Color"], bump.inputs["Height"])
        if normal_sock:
            nt.links.new(normal_sock, bump.inputs["Normal"])
        normal_sock = bump.outputs["Normal"]

    # Overlay crisp 2048x2048 RGBA sci-fi pad markings on 0..1 UV (ZERO helicopter 'H'!)
    if pad_decal_path.exists():
        n_decal = nt.nodes.new("ShaderNodeTexImage")
        n_decal.location = (-840, 720)
        n_decal.extension = "CLIP"
        n_decal.image = _load_image_cached(pad_decal_path, colorspace="sRGB")
        nt.links.new(tc.outputs["UV"], n_decal.inputs["Vector"])

        # Wear reduces decal paint opacity slightly on derelict pads
        n_chip = nt.nodes.new("ShaderNodeTexNoise")
        n_chip.location = (-840, 960)
        n_chip.inputs["Scale"].default_value = 9.0
        n_chip.inputs["Detail"].default_value = 6.0
        n_chip.inputs["Roughness"].default_value = 0.72
        nt.links.new(tc.outputs["UV"], n_chip.inputs["Vector"])

        paint_keep = 0.58 + wealth * 0.42
        chip_mod = _map_range(nt, n_chip.outputs["Fac"], 0.25, 0.78, 0.45 + wealth * 0.45, 1.0, loc=(-560, 940))
        decal_fac = _math(
            nt,
            "MULTIPLY",
            n_decal.outputs["Alpha"],
            _math(nt, "MULTIPLY", chip_mod, paint_keep, loc=(-380, 940)),
            loc=(-220, 780),
            use_clamp=True,
        )

        col_sock = _mix_rgba(nt, "MIX", decal_fac, col_sock, n_decal.outputs["Color"], loc=(-40, 440))
        # Painted markings are slightly smoother matte-satin (0.56) than rough aggregate tarmac
        rough_sock = _mix_float(nt, decal_fac, rough_sock, 0.58 + (1.0 - wealth) * 0.18, loc=(-40, -80))

    # Layer 2: Central thruster exhaust scorch & AO crevice grime
    ao_node = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_node.samples = 8
    ao_node.only_local = True
    ao_node.location = (-20, 140)
    ao_node.inputs["Distance"].default_value = 0.65
    ao_cavity = _map_range(nt, _math(nt, "SUBTRACT", 1.0, ao_node.outputs["AO"], loc=(120, 140)), 0.05, 0.60, 0.0, 1.0, loc=(260, 140))

    grime_fac = _math(nt, "MULTIPLY", ao_cavity, (1.0 - wealth) * 0.65 + 0.25, loc=(420, 140), use_clamp=True)
    col_sock = _mix_rgba(nt, "MIX", grime_fac, col_sock, (0.04, 0.038, 0.035), loc=(540, 420))
    rough_sock = _mix_float(nt, grime_fac, rough_sock, 0.92, loc=(540, -80))

    # Layer 3: Climate accumulation drifting across pad tarmac and markings
    col_sock, rough_sock, metal_sock, normal_sock, subsurf_sock = _wire_climate_layer(
        nt,
        geom_node=geom,
        tex_coord_node=tc,
        col_sock=col_sock,
        rough_sock=rough_sock,
        metal_sock=metal_sock,
        normal_sock=normal_sock,
        ao_cavity_sock=ao_cavity,
        climate=climate,
        climate_amount=climate_amount,
        x_base=340,
    )

    nt.links.new(col_sock, bsdf.inputs["Base Color"])
    nt.links.new(rough_sock, bsdf.inputs["Roughness"])
    nt.links.new(metal_sock, bsdf.inputs["Metallic"])
    if normal_sock is not None:
        nt.links.new(normal_sock, bsdf.inputs["Normal"])
    if subsurf_sock is not None and bsdf.inputs.get("Subsurface Weight") is not None:
        nt.links.new(subsurf_sock, bsdf.inputs["Subsurface Weight"])

    return mat
