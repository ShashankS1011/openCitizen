#!/usr/bin/env python3
"""Shrike V5.5 — Exotic Split-Mandible & Forward-Swept Cranked-Gull Stealth Interceptor Builder.

Completely re-sculpted hyper-creative predator silhouette (Esperia Blade x Aegis Sabre Raven x
Anvil Hawk x YF-23) with film-grade dead-matte radar-absorbent stealth PBR (ZERO glossy plastic
clearcoat, ZERO bright toy orange!):

  - Dimensions: ~18.7 m L x 15.2 m W x 3.85 m H (ground Z = -1.18 m, cockpit floor Z = 0.00 m)
  - Bold Creative Exterior Silhouette:
      * Iconic Split-Prong Twin Armored Forward Mandibles flanking a deeply recessed open
        centerline nose weapon & sensor channel housing a heavy twin-barrel rotary cannon cluster
        and recessed stealth EO/IR targeting eye (`va_ext_chin_eoir_sensor_pod`)
      * Aggressive Forward-Swept Cranked-Gull Blade Wings (inner strake sweeps UP +10 deg to an
        armored gull knuckle housing rapid plasma cannons, then outer scythe blades crank sharply
        DOWNWARD -14 deg AND sweep boldly FORWARD into negative-dihedral downturned wingtip talons!)
      * Tucked overhanging cantilevered supersonic cheek S-duct intakes (`va_ext_s_duct_intake_cowl`)
        and recessed underwing stealth missile bays
      * Curved low-slung organic-stealth dorsal split-spine + flush smoked faceted stealth canopy
        housing Varda fighter cockpit (`va_cockpit_ejection_seat`, `va_cockpit_sidestick_hotas`,
        `va_cockpit_holo_hud_dash`) + port telescoping boarding ladder (NO walkable interior!)
      * Hinged armored external maintenance hatch raised +52 deg on twin chrome hydraulic struts
        revealing all 5 weathered Varda S1 quick-swap components (`Avionics`, `Capacitor`,
        `Shield`, `Power Plant`, `Cooler`) + oxidized copper/steel-teal conduits + open fuse panel
      * Recessed twin 2D flat-chevron stealth vectoring exhausts (`va_ext_2d_vector_nozzle`)
        with scorched heat-blued metal throats & matte carbon exhaust soot, framed between
        outward-canted dorsal + compact ventral stealth stabilizer fins!
      * Folding stealth tri-gear struts w/ twin low-pressure tires (`va_ext_stealth_landing_gear`)
        seated 100% flush on concrete tarmac at Z = -1.180 m
  - Photorealistic Stealth Livery (ZERO toy orange!):
      * Dead-matte radar-absorbent carbon-graphite stealth skin (#23272E) + dull weathered
        brushed-titanium leading chines (#6F7782) + restrained low-vis muted gunship steel-blue
        squadron stripe (#395064) + subtle faded chalk stencils (`SHRIKE // VX-4`)
  - Exports:
      * `SourceAssets/generated/ships_v5/shrike_v5/shrike_v5.glb`
      * `SourceAssets/generated/ships_v5/shrike_v5/shrike_v5_report.json` (`SpaceShipSystems.cpp` compatible)
"""

from __future__ import annotations

import json
import math
import os
import sys
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit.geom import PROJECT, export_objs_glb  # noqa: E402
from ship_kits.build_wyvern_v5 import apply_photoreal_matte_pbr  # noqa: E402
from ship_kits.ship_geom import ShipKitBuilder  # noqa: E402
from ship_kits.ship_materials_lib import (  # noqa: E402
    TY_SLOTS,
    build_tessel_yards_materials,
)
from ship_kits.tessel_yards_kit import inspect_glb_materials  # noqa: E402
from ship_kits.va_materials_lib import build_varda_aerospace_materials  # noqa: E402
from ship_kits.varda_aerospace_kit import build_part as build_va_part  # noqa: E402

SHRIKE_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v5", "shrike_v5")

GEAR_M = 1.18
BELLY_M = 0.44


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _add_thick_ribbon(
    b: ShipKitBuilder,
    outer_rows: list[list[tuple[float, float, float]]],
    inner_rows: list[list[tuple[float, float, float]]],
    mat: str,
    bucket: str = "heavy",
    cap_start: bool = True,
    cap_end: bool = True,
) -> None:
    if len(outer_rows) < 2 or len(outer_rows) != len(inner_rows):
        return
    closed_secs = [list(o_row) + list(reversed(i_row)) for o_row, i_row in zip(outer_rows, inner_rows)]
    b.loft_sections(closed_secs, mat=mat, bucket=bucket, cap_start=cap_start, cap_end=cap_end, closed_ring=True)


# ---------------------------------------------------------------------------
# Dead-Matte Radar-Absorbent Shrike V5.5 PBR Material Suite (TY + Mapped VA!)
# ---------------------------------------------------------------------------

def build_shrike_varda_materials(wear: float = 0.14) -> dict[str, bpy.types.Material]:
    """Builds Shrike V5.5's dead-matte radar-absorbent carbon-graphite + brushed-titanium + low-vis
    gunship steel-blue PBR suite (ZERO glossy plastic clearcoat, ZERO bright toy orange!)."""
    raw = build_tessel_yards_materials(livery="standard", wear=wear)
    os.makedirs(SHRIKE_OUT_DIR, exist_ok=True)
    return apply_photoreal_matte_pbr(
        raw,
        ship_palette="shrike",
        stencil_atlas_path=os.path.join(SHRIKE_OUT_DIR, "shrike_v5_stencils_atlas.png"),
    )


def _build_shrike_va_mapped_materials(shk_ty_mats: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Material]:
    """Maps every Varda Aerospace (`va_*`) material slot seamlessly onto Shrike V5.5's exact matte-satin
    stealth shaders while preserving Varda's crisp MFD screens & low-vis stencils (ZERO orange/shiny gold!)."""
    va_base = dict(build_varda_aerospace_materials(livery="stealth"))
    remap = {
        "va_hull_stealth_carbon":  "ty_hull_gunmetal",
        "va_hull_titanium_silver": "ty_hull_ceramic_white",
        "va_hull_obsidian_slate":  "ty_hull_slate",
        "va_accent_cobalt":        "ty_hull_accent_amber",    # muted gunship steel-blue (#395064)!
        "va_accent_gold":          "ty_hull_accent_amber",    # muted gunship steel-blue (ZERO bright gold/orange!)
        "va_accent_crimson":       "ty_hull_accent_crimson",  # muted dark charcoal-steel
        "va_armor_ram_dark":       "ty_armor_carbon",
        "va_titanium_bare":        "ty_titanium_bare",
        "va_titanium_heatblued":   "ty_titanium_heatblued",
        "va_chrome_rod":           "ty_chrome_rod",
        "va_gold_busbar":          "ty_brass_fitting",
        "va_copper_coil":          "ty_copper_coil",
        "va_int_wall_slate":       "ty_int_wall_mid",
        "va_int_wall_silver":      "ty_hull_ceramic_white",
        "va_int_frame_carbon":     "ty_int_frame_dark",
        "va_floor_titanium_deck":  "ty_floor_deck_tile",
        "va_floor_grate":          "ty_floor_grate",
        "va_pipe_power_gold":      "ty_pipe_power_amber",     # oxidized dull copper-ochre
        "va_pipe_coolant_cyan":    "ty_pipe_coolant_cyan",    # muted weathered steel-teal
        "va_pipe_fuel_cobalt":     "ty_pipe_fuel_red",        # dark oxide-red
        "va_hose_rubber":          "ty_hose_rubber",
        "va_alcantara_dark":       "ty_fabric_seat",
        "va_alcantara_stitch":     "ty_hull_slate",
        "va_hazard_gold":          "ty_hazard_yellow",        # faded ochre
        "va_canopy_gold_glass":    "ty_canopy_glass",
        "va_glass_smoked":         "ty_canopy_glass",
        "va_glass_sapphire":       "ty_glass_clear",
        "va_emi_ice_cyan":         "ty_emi_cyan",
        "va_emi_cobalt":           "ty_emi_ion_blue",
        "va_emi_gold":             "ty_emi_amber",
        "va_emi_hud_green":        "ty_emi_green",
        "va_emi_red":              "ty_emi_red",
        "va_emi_white":            "ty_emi_warm",
        "va_emi_thermal_amber":    "ty_emi_radiator_cherry",
    }
    out: dict[str, bpy.types.Material] = {}
    for va_slot, orig_mat in va_base.items():
        if va_slot in remap and remap[va_slot] in shk_ty_mats:
            out[va_slot] = shk_ty_mats[remap[va_slot]]
        else:
            # Keep crisp Varda MFD atlas & matte low-vis stencils cleanly isolated with zero clearcoat!
            cp_name = f"SHK55_{va_slot}"
            old = bpy.data.materials.get(cp_name)
            if old is not None:
                try:
                    bpy.data.materials.remove(old)
                except Exception:
                    pass
            m = orig_mat.copy()
            m.name = cp_name
            if m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        if n.inputs.get("Coat Weight") is not None:
                            n.inputs["Coat Weight"].default_value = 0.0
                        if va_slot == "va_decal_stencil":
                            n.inputs["Roughness"].default_value = 0.70
                            if n.inputs.get("Emission Strength") is not None:
                                n.inputs["Emission Strength"].default_value = 0.0
            out[va_slot] = m
    return out


# ---------------------------------------------------------------------------
# Curved Organic-Stealth Arched Fuselage Profile (X in [-8.70, +4.10])
# ---------------------------------------------------------------------------

def _shrike_half_profile(x: float) -> list[tuple[float, float]]:
    """6-point compound-curved organic-stealth half-profile (y >= 0, z) along fuselage X in [-8.70, +4.10].

    Note: Forward of X = +4.10 the fuselage SPLITS into Twin Curved Forward Mandibles flanking the
    open centerline rotary cannon & sensor channel!

      0: belly_cl   (0,    z_bel)
      1: belly_edge (y_b,  z_bel)
      2: chine_edge (y_ch, z_ch)   <-- sharp compound stealth chine
      3: upper_sill (y_s,  z_s)
      4: spine_edge (y_sp, z_sp)
      5: spine_cl   (0,    z_top)
    """
    stations = [
        # x,     y_b,   z_bel,  y_ch,  z_ch,   y_s,   z_s,    y_sp,  z_sp,   z_top
        (-7.95,  0.48, -0.04,   0.78,  0.18,   0.64,  0.48,   0.32,  0.64,   0.68),
        (-7.10,  1.22, -0.26,   1.82,  0.14,   1.50,  0.58,   0.64,  0.86,   0.94),
        (-5.60,  1.32, -0.36,   1.92,  0.14,   1.54,  0.68,   0.74,  1.06,   1.16),
        (-3.20,  1.22, -0.40,   1.88,  0.16,   1.48,  0.76,   0.76,  1.20,   1.30),
        (-0.85,  1.06, -0.42,   1.66,  0.20,   1.18,  0.80,   0.66,  1.22,   1.30),
        (+0.50,  0.88, -0.42,   1.38,  0.22,   0.94,  0.80,   0.54,  1.10,   1.18),
        (+2.40,  0.72, -0.38,   1.18,  0.24,   0.82,  0.72,   0.46,  0.94,   0.98),
        (+3.65,  0.62, -0.32,   1.12,  0.22,   0.74,  0.62,   0.42,  0.68,   0.72),
        (+4.15,  0.46, -0.24,   0.96,  0.20,   0.64,  0.54,   0.34,  0.58,   0.62),
    ]
    if x <= stations[0][0]:
        st = stations[0]
    elif x >= stations[-1][0]:
        st = stations[-1]
    else:
        st = stations[0]
        for i in range(len(stations) - 1):
            x0, x1 = stations[i][0], stations[i + 1][0]
            if x0 <= x <= x1:
                t = (x - x0) / max(1e-6, x1 - x0)
                st = tuple(_lerp(stations[i][k], stations[i + 1][k], t) for k in range(len(stations[0])))
                break
    _, y_b, z_bel, y_ch, z_ch, y_s, z_s, y_sp, z_sp, z_top = st
    return [
        (0.0,  z_bel),
        (y_b,  z_bel),
        (y_ch, z_ch),
        (y_s,  z_s),
        (y_sp, z_sp),
        (0.0,  z_top),
    ]


# ---------------------------------------------------------------------------
# 1. SPLIT-MANDIBLE NOSE, CENTER ROTARY CANNON CHANNEL, FLUSH CANOPY & ARCHED SPINE
# ---------------------------------------------------------------------------

def _build_shrike_fuselage_and_canopy(b: ShipKitBuilder) -> None:
    """Sculpts the iconic split-mandible nose, recessed rotary cannon channel, flush canopy & open service bay."""
    # ------------------------------------------------------------------
    # A. ICONIC SPLIT-PRONG TWIN ARMORED FORWARD MANDIBLES (X = +3.55 -> +9.48)
    #    Flanking a deeply recessed OPEN centerline nose weapon & sensor channel!
    # ------------------------------------------------------------------
    # Recessed dark-carbon forward nose bulkhead & armored weapon channel bridge (X = +3.75 -> +4.85)
    b.chamfer_box((+4.32, 0.0, +0.06), (1.15, 0.96, 0.44), cut=0.06, mat="ty_armor_carbon", bucket="heavy")
    b.chamfer_box((+4.22, 0.0, +0.40), (0.64, 0.72, 0.24), cut=0.05, mat="ty_hull_gunmetal", bucket="plate")
    # Recessed stealth EO/IR faceted nose optical sensor eye right under windscreen brow!
    b.chamfer_box((+4.56, 0.0, +0.36), (0.34, 0.36, 0.18), cut=0.04, mat="ty_hull_slate", bucket="mech")
    b.cylinder((+4.73, 0.0, +0.36), 0.072, 0.05, "ty_glass_clear", segs=20, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((+4.71, 0.0, +0.36), 0.056, 0.042, 0.02, "ty_emi_cyan", segs=20, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))

    # HEAVY BESPOKE UNDERSLUNG TWIN-BARREL ROTARY CANNON CLUSTER nested inside open centerline channel!
    b.chamfer_box((+5.12, 0.0, +0.06), (1.36, 0.48, 0.28), cut=0.05, mat="ty_hull_slate", bucket="heavy")
    b.chamfer_box((+5.30, 0.0, +0.20), (1.02, 0.36, 0.09), cut=0.03, mat="ty_titanium_bare", bucket="plate")
    # Twin rotary gatling 4-barrel clusters (Y = +/-0.13, extending cleanly forward inside mandible gap to X=+7.88!)
    for sy_g in (-0.13, +0.13):
        b.cylinder((+6.72, sy_g, +0.06), 0.026, 2.15, "ty_titanium_bare", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        for bi in range(4):
            ba = bi * math.pi * 0.5 + math.pi * 0.25
            by = sy_g + math.cos(ba) * 0.044
            bz = +0.06 + math.sin(ba) * 0.044
            b.cylinder((+6.76, by, bz), 0.018, 2.24, "ty_titanium_bare" if bi % 2 == 0 else "ty_titanium_heatblued",
                       segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        for cx in (+6.05, +6.68, +7.30, +7.76):
            b.ring((cx, sy_g, +0.06), 0.076, 0.032, 0.062, "ty_titanium_bare", segs=18, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))

    # TWIN SCULPTED COMPOUND-CURVED ARMORED FORWARD MANDIBLE PRONGS (X = +3.45 -> +9.48, sy = +/-1.0!)
    for sy in (-1.0, 1.0):
        # 6-point faceted blade cross-section at each X station:
        # (x, y_in, y_out, z_bot, z_mid_o, z_top_o, z_top_i)
        mand_stations = [
            (+3.45, 0.38, 1.24, -0.26, +0.14, +0.58, +0.56),
            (+4.65, 0.44, 1.22, -0.20, +0.18, +0.58, +0.54),
            (+6.05, 0.45, 1.08, -0.10, +0.22, +0.52, +0.48),
            (+7.55, 0.38, 0.84, +0.02, +0.24, +0.44, +0.40),
            (+8.75, 0.29, 0.56, +0.12, +0.24, +0.34, +0.31),
            (+9.48, 0.22, 0.34, +0.18, +0.22, +0.25, +0.24),
        ]
        mand_secs = []
        for x, yi, yo, zb, zmo, zto, zti in mand_stations:
            ym_o = _lerp(yi, yo, 0.72)
            pts = [
                (x, sy * yi,   zb + 0.04),
                (x, sy * ym_o, zb),
                (x, sy * yo,   zmo),
                (x, sy * ym_o, zto),
                (x, sy * yi,   zti),
                (x, sy * (yi + 0.03), _lerp(zb + 0.04, zti, 0.5)),
            ]
            mand_secs.append(pts if sy > 0 else list(reversed(pts)))
        b.loft_sections(mand_secs, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

        # Dull Weathered Brushed-Titanium Upper Outer Armor Blade & Inner Channel Chine Liner!
        blade_o, blade_i = [], []
        for x, yi, yo, zb, zmo, zto, zti in mand_stations[:-1]:
            ym_o = _lerp(yi, yo, 0.68)
            ri = [(x, sy * (yi + 0.02), zti + 0.008), (x, sy * ym_o, zto + 0.008), (x, sy * (yo - 0.02), zmo + 0.04)]
            ro = [(x, sy * (yi + 0.03), zti + 0.042), (x, sy * ym_o, zto + 0.048), (x, sy * (yo + 0.02), zmo + 0.05)]
            if sy < 0:
                ri.reverse()
                ro.reverse()
            blade_i.append(ri)
            blade_o.append(ro)
        _add_thick_ribbon(b, blade_o, blade_i, mat="ty_hull_ceramic_white", bucket="plate")

        # Brushed-titanium razor outer leading chine & inner weapon-channel blast rail!
        b.beam((+3.60, sy * 1.24, +0.16), (+6.05, sy * 1.09, +0.22), 0.055, 0.068, "ty_titanium_bare", bucket="mech")
        b.beam((+6.05, sy * 1.09, +0.22), (+9.42, sy * 0.34, +0.22), 0.045, 0.058, "ty_titanium_bare", bucket="mech")
        b.beam((+4.40, sy * 0.42, +0.26), (+8.95, sy * 0.27, +0.25), 0.042, 0.055, "ty_armor_carbon", bucket="mech")

        # Restrained Low-Vis Muted Gunship Steel-Blue Squadron Stripe along outer mandible cheek (ZERO orange!)
        b.loft_sections([
            [(+4.35, sy * 1.02, +0.52), (+4.35, sy * 1.18, +0.36), (+4.35, sy * 1.20, +0.39), (+4.35, sy * 1.04, +0.55)],
            [(+7.20, sy * 0.72, +0.42), (+7.20, sy * 0.85, +0.31), (+7.20, sy * 0.87, +0.34), (+7.20, sy * 0.74, +0.45)],
            [(+8.75, sy * 0.45, +0.33), (+8.75, sy * 0.54, +0.26), (+8.75, sy * 0.56, +0.28), (+8.75, sy * 0.47, +0.35)],
        ], mat="ty_hull_accent_amber", bucket="fine")
        # Faded chalk SHRIKE // VX-4 stencil on outer mandible flank
        b.stencil_quad((+5.75, sy * 1.13, +0.24), 0.82, 0.20, region="tessel_badge",
                       facing="+Y" if sy > 0 else "-Y", yaw_z=sy * -0.14)

    # ------------------------------------------------------------------
    # B. OPEN FIGHTER COCKPIT TUB LOWER HULL (X = -0.60 -> +4.15, OPEN ABOVE SILL!)
    # ------------------------------------------------------------------
    ck_xs = [-0.60, 0.25, 1.25, 2.35, 3.35, 4.15]
    ck_o, ck_i = [], []
    for x in ck_xs:
        p = _shrike_half_profile(x)
        o_r = [(x, -p[3][0], p[3][1]), (x, -p[2][0], p[2][1]), (x, -p[1][0], p[1][1]),
               (x, p[0][0], p[0][1]),
               (x, p[1][0], p[1][1]), (x, p[2][0], p[2][1]), (x, p[3][0], p[3][1])]
        i_r = [(x, -p[3][0] + 0.12, p[3][1] - 0.02), (x, -p[2][0] + 0.24, p[2][1] + 0.04), (x, -p[1][0] + 0.14, p[1][1] + 0.12),
               (x, 0.0, p[0][1] + 0.14),
               (x, p[1][0] - 0.14, p[1][1] + 0.12), (x, p[2][0] - 0.24, p[2][1] + 0.04), (x, p[3][0] - 0.12, p[3][1] - 0.02)]
        ck_o.append(o_r)
        ck_i.append(i_r)
    _add_thick_ribbon(b, ck_o, ck_i, mat="ty_hull_gunmetal", bucket="heavy")

    b.box((+1.55, 0.0, -0.04), (3.85, 1.38, 0.08), "ty_floor_deck_tile", bucket="heavy")
    b.chamfer_box((-0.36, 0.0, 0.62), (0.18, 1.56, 1.18), cut=0.06, mat="ty_int_frame_dark", bucket="heavy")
    for sy in (-1.0, 1.0):
        b.box((+1.45, sy * 0.64, 0.42), (2.75, 0.22, 0.46), "ty_int_frame_dark", bucket="mech")
        b.box((+1.45, sy * 0.62, 0.66), (2.55, 0.16, 0.03), "ty_hull_slate", bucket="fine")
        b.box((+1.45, sy * 0.56, 0.675), (1.80, 0.02, 0.012), "ty_emi_cyan", bucket="raw")
        b.stencil_quad((+2.20, sy * 1.06, 0.50), 0.56, 0.14, region="rescue_canopy",
                       facing="+Y" if sy > 0 else "-Y", yaw_z=sy * -0.12)
        b.beam((-0.55, sy * 1.18, 0.78), (+4.10, sy * 0.68, 0.56), 0.062, 0.088, "ty_hull_ceramic_white", bucket="plate")
        b.beam((-0.55, sy * 1.24, 0.72), (+4.10, sy * 0.72, 0.51), 0.028, 0.042, "ty_hull_accent_amber", bucket="fine")

    # ------------------------------------------------------------------
    # C. ULTRA-SLEEK FLUSH SMOKED FACETED STEALTH CANOPY (X = +4.12 -> -0.60, MAX Z = +1.42!)
    #    Zero raised eyebrow step! Flows smoothly tangent into the arched organic-stealth dorsal spine!
    # ------------------------------------------------------------------
    sill_p = [(4.12, 0.62, 0.56), (3.05, 0.74, 0.66), (1.80, 0.84, 0.74), (0.60, 0.92, 0.79), (-0.60, 1.14, 0.80)]
    mid_p  = [(4.08, 0.36, 0.64), (3.00, 0.48, 0.98), (1.78, 0.56, 1.22), (0.60, 0.58, 1.24), (-0.60, 0.70, 1.16)]
    top_p  = [(4.06, 0.10, 0.68), (2.96, 0.18, 1.12), (1.76, 0.24, 1.40), (0.60, 0.28, 1.38), (-0.60, 0.34, 1.28)]

    def _mir(pts):
        return [(x, -y, z) for x, y, z in pts]

    sill_s, mid_s, top_s = _mir(sill_p), _mir(mid_p), _mir(top_p)

    for rail, r_w in ((sill_p, 0.064), (sill_s, 0.064), (mid_p, 0.036), (mid_s, 0.036)):
        for i in range(len(rail) - 1):
            b.beam(rail[i], rail[i + 1], r_w, r_w, "ty_hull_gunmetal", bucket="mech")
    for idx, thick in ((0, 0.048), (3, 0.066), (4, 0.098)):
        hoop = [sill_s[idx], mid_s[idx], top_s[idx], top_p[idx], mid_p[idx], sill_p[idx]]
        for k in range(len(hoop) - 1):
            b.beam(hoop[k], hoop[k + 1], thick, thick, "ty_hull_gunmetal", bucket="heavy")

    # Seamless airtight matte graphite-slate turtle-deck blending canopy directly into arched dorsal spine!
    td_o, td_i = [], []
    for idx in (3, 4):
        row_o = [sill_s[idx], mid_s[idx], top_s[idx], (top_p[idx][0], 0.0, top_p[idx][2] + 0.015), top_p[idx], mid_p[idx], sill_p[idx]]
        row_i = [(p[0], p[1] * 0.86, p[2] - 0.04) for p in row_o]
        td_o.append(row_o)
        td_i.append(row_i)
    _add_thick_ribbon(b, td_o, td_i, mat="ty_hull_slate", bucket="plate")

    # Flush smoked optical stealth canopy glass panes (idx 0..3 -> zero raised brow!)
    for i in range(3):
        b.loft_sections([
            [top_s[i], top_p[i], (top_p[i][0], top_p[i][1], top_p[i][2] - 0.012), (top_s[i][0], top_s[i][1], top_s[i][2] - 0.012)],
            [top_s[i + 1], top_p[i + 1], (top_p[i + 1][0], top_p[i + 1][1], top_p[i + 1][2] - 0.012), (top_s[i + 1][0], top_s[i + 1][1], top_s[i + 1][2] - 0.012)],
        ], mat="ty_canopy_glass", bucket="raw")
        for sr, mr, tr, sgn in ((sill_p, mid_p, top_p, 1.0), (sill_s, mid_s, top_s, -1.0)):
            b.loft_sections([
                [mr[i], tr[i], (tr[i][0], tr[i][1] - sgn * 0.010, tr[i][2] - 0.010), (mr[i][0], mr[i][1] - sgn * 0.010, mr[i][2] - 0.010)],
                [mr[i + 1], tr[i + 1], (tr[i + 1][0], tr[i + 1][1] - sgn * 0.010, tr[i + 1][2] - 0.010), (mr[i + 1][0], mr[i + 1][1] - sgn * 0.010, mr[i + 1][2] - 0.010)],
            ], mat="ty_canopy_glass", bucket="raw")
            b.loft_sections([
                [sr[i], mr[i], (mr[i][0], mr[i][1] - sgn * 0.010, mr[i][2]), (sr[i][0], sr[i][1] - sgn * 0.010, sr[i][2])],
                [sr[i + 1], mr[i + 1], (mr[i + 1][0], mr[i + 1][1] - sgn * 0.010, mr[i + 1][2]), (sr[i + 1][0], sr[i + 1][1] - sgn * 0.010, sr[i + 1][2])],
            ], mat="ty_canopy_glass", bucket="raw")

    # ------------------------------------------------------------------
    # D. CURVED ARCHED SPLIT-SPINE AFT FUSELAGE + OPEN PORT EXTERNAL SERVICE HATCH!
    #    (NO walkable interior! Authentic fighter open maintenance hatch revealing 5 S1 modules!)
    # ------------------------------------------------------------------
    rear_secs = []
    for x in [-7.95, -7.10, -6.20, -5.40, -4.55]:
        p = _shrike_half_profile(x)
        ring = [(x, y, z) for y, z in p] + [(x, -y, z) for y, z in reversed(p[1:-1])]
        rear_secs.append(ring)
    b.loft_sections(rear_secs, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

    col_secs = []
    for x in [-1.20, -0.60]:
        p = _shrike_half_profile(x)
        ring = [(x, y, z) for y, z in p] + [(x, -y, z) for y, z in reversed(p[1:-1])]
        col_secs.append(ring)
    b.loft_sections(col_secs, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

    # Mid-Aft Section (-4.55 -> -1.20): Carved open Port External Component Bay pocket!
    mid_aft_secs = []
    for x in [-4.55, -2.90, -1.20]:
        p = _shrike_half_profile(x)
        ring = [
            (x, p[0][0],  p[0][1]),
            (x, p[1][0],  p[1][1]),
            (x, p[2][0],  p[2][1]),
            (x, 1.42,     0.44),
            (x, 0.38,     0.24),
            (x, 0.36,     1.04),
            (x, p[5][0],  p[5][1]),
            (x, -p[4][0], p[4][1]),
            (x, -p[3][0], p[3][1]),
            (x, -p[2][0], p[2][1]),
            (x, -p[1][0], p[1][1]),
        ]
        mid_aft_secs.append(ring)
    b.loft_sections(mid_aft_secs, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

    # Matte carbon bay pocket liner + oxidized copper-ochre power & muted steel-teal coolant lines!
    b.box((-2.88, +0.88, 0.28), (3.24, 0.98, 0.06), "ty_armor_carbon", bucket="mech")
    b.box((-2.88, +0.42, 0.66), (3.24, 0.06, 0.72), "ty_armor_carbon", bucket="mech")
    b.box((-2.88, +0.46, 0.96), (3.10, 0.025, 0.020), "ty_emi_warm", bucket="raw")
    b.tube((-4.52, +0.52, 0.90), (-1.22, +0.52, 0.90), 0.030, "ty_pipe_power_amber", segs=14)
    b.tube((-4.52, +0.52, 0.82), (-1.22, +0.52, 0.82), 0.026, "ty_pipe_coolant_cyan", segs=14)
    b.tube((-4.52, +1.30, 0.46), (-1.22, +1.30, 0.46), 0.024, "ty_pipe_power_amber", segs=12)
    b.tube((-4.52, +1.34, 0.40), (-1.22, +1.34, 0.40), 0.022, "ty_pipe_coolant_cyan", segs=12)

    # OPEN HINGED ARMORED EXTERNAL MAINTENANCE HATCH raised +52 deg on twin chrome hydraulic struts!
    b.push_tr((-2.88, +0.44, 1.12), (math.radians(+52.0), 0.0, 0.0))
    b.chamfer_box((0.0, +0.54, 0.035), (3.30, 1.06, 0.068), cut=0.03, mat="ty_hull_slate", bucket="plate")
    b.box((0.0, +0.54, -0.008), (3.10, 0.90, 0.024), "ty_int_frame_dark", bucket="mech")
    for rx in (-1.10, -0.36, +0.36, +1.10):
        b.box((rx, +0.54, -0.022), (0.045, 0.86, 0.032), "ty_hull_gunmetal", bucket="fine")
    # Low-vis gunship steel-blue hatch edge trim (ZERO orange!) + faded matte NO STEP stencil
    b.box((0.0, +1.00, 0.045), (3.14, 0.075, 0.020), "ty_hull_accent_amber", bucket="fine")
    b.stencil_quad((0.0, +0.54, 0.074), 1.35, 0.34, region="no_step", facing="+Z")
    b.pop_xform()
    for sx in (-4.28, -1.48):
        b.hydraulic_piston((sx, +1.26, 0.44), (sx, +0.98, 1.80), barrel_r=0.024, barrel_frac=0.54,
                           barrel_mat="ty_hull_gunmetal", collar_mat="ty_titanium_bare")

    # Starboard Closed Stealth Brushed-Titanium & Graphite Spine Armor + Curved Split-Ridge Dorsal Spine!
    stbd_o, stbd_i = [], []
    for x in [-6.80, -4.55, -2.50, -0.80]:
        p = _shrike_half_profile(x)
        r_i = [(x, -p[4][0] * 0.96, p[4][1] + 0.012), (x, -p[3][0] * 0.99, p[3][1] + 0.012)]
        r_o = [(x, -p[4][0] * 0.99, p[4][1] + 0.052), (x, -p[3][0] * 1.02, p[3][1] + 0.045)]
        stbd_i.append(list(reversed(r_i)))
        stbd_o.append(list(reversed(r_o)))
    _add_thick_ribbon(b, stbd_o, stbd_i, mat="ty_hull_slate", bucket="plate")

    # Sculpted Curved Twin-Ridge Organic-Stealth Dorsal Split-Spine (flanking central thermal trough!)
    for sy_sp in (-1.0, 1.0):
        sp_o, sp_i = [], []
        for x in [-7.60, -5.80, -3.50, -1.60, -0.60]:
            p = _shrike_half_profile(x)
            y_in = sy_sp * max(0.06, p[4][0] * 0.16)
            y_out = sy_sp * max(0.16, p[4][0] * 0.56)
            zt = p[5][1]
            ri = [(x, y_in, zt - 0.01), (x, y_out, zt - 0.03)]
            ro = [(x, y_in, zt + 0.062), (x, y_out, zt + 0.038)]
            if sy_sp < 0:
                ri.reverse()
                ro.reverse()
            sp_i.append(ri)
            sp_o.append(ro)
        _add_thick_ribbon(b, sp_o, sp_i, mat="ty_hull_ceramic_white", bucket="plate")
    b.box((-2.85, 0.0, 1.32), (3.10, 0.12, 0.024), "ty_hull_accent_amber", bucket="fine")
    b.stencil_quad((-2.85, -1.08, 0.98), 1.15, 0.28, region="tessel_badge", facing="+Z", roll_y=-0.38)

    # Aft Twin 2D Stealth Exhaust Deck Shrouds (matte carbon soot upper & lower chevron shrouds!)
    for sy in (-1.0, 1.0):
        b.chamfer_box((-7.65, sy * 1.02, +0.58), (1.95, 1.08, 0.09), cut=0.08, mat="ty_armor_carbon", bucket="plate")
        b.chamfer_box((-7.65, sy * 1.02, -0.14), (1.75, 1.02, 0.08), cut=0.06, mat="ty_armor_carbon", bucket="plate")


# ---------------------------------------------------------------------------
# 2. DRAMATIC FORWARD-SWEPT CRANKED-GULL BLADE WINGS, CANTED X-TAILS & LADDER
# ---------------------------------------------------------------------------

def _build_shrike_wings_tails_and_ladder(b: ShipKitBuilder) -> None:
    """Sculpts Esperia Blade x Sabre Raven x X-29 forward-swept cranked-gull blade wings & stealth fins!"""
    for sy in (-1.0, 1.0):
        def _wsec(y_abs: float, x_le: float, x_te: float, z_mid: float, thick: float) -> list[tuple[float, float, float]]:
            y = sy * y_abs
            ch = x_le - x_te
            x1 = x_le - ch * 0.22
            x2 = x_le - ch * 0.68
            ht = thick * 0.5
            pts = [
                (x_le, y, z_mid),
                (x1,   y, z_mid + ht * 0.94),
                (x2,   y, z_mid + ht * 1.00),
                (x_te, y, z_mid + ht * 0.08),
                (x_te, y, z_mid - ht * 0.12),
                (x2,   y, z_mid - ht * 0.84),
                (x1,   y, z_mid - ht * 0.78),
            ]
            return pts if sy > 0 else list(reversed(pts))

        # ------------------------------------------------------------------
        # A. SCULPTED FORWARD-STRAKE WING ROOTS (UPWARD +10 DEG DIHEDRAL TO GULL KNUCKLE!)
        # ------------------------------------------------------------------
        root_secs = [
            _wsec(1.06, +3.65, -5.65, +0.20, 0.46),
            _wsec(2.05, +1.70, -5.30, +0.38, 0.38),
            _wsec(3.10, +0.05, -4.55, +0.58, 0.30),
        ]
        b.loft_sections(root_secs, mat="ty_hull_gunmetal", bucket="heavy")

        # Armored Gull-Wing Forward-Sweep Knuckle Housing (Y = +/-3.10, Z = +0.58)
        b.chamfer_box((-2.15, sy * 3.12, +0.60), (4.20, 0.48, 0.38), cut=0.06, mat="ty_hull_slate", bucket="heavy")
        b.box((-2.15, sy * 3.12, +0.80), (3.40, 0.22, 0.036), "ty_hull_accent_amber", bucket="fine")

        # ------------------------------------------------------------------
        # B. AGGRESSIVE FORWARD-SWEPT CRANKED-GULL OUTER BLADE WINGS (Y = 3.10 -> 7.45!)
        #    Cranks DOWNWARD (-14 deg negative dihedral) AND sweeps BOLDLY FORWARD into scythe blades!
        # ------------------------------------------------------------------
        outer_blade = [
            _wsec(3.06, +0.05, -4.55, +0.58, 0.29),
            _wsec(4.65, +0.98, -3.15, +0.20, 0.22),
            _wsec(6.35, +2.05, -1.65, -0.18, 0.14),
            _wsec(7.46, +1.35, -2.08, -0.34, 0.08),
        ]
        b.loft_sections(outer_blade, mat="ty_hull_gunmetal", bucket="heavy")

        # Dull Weathered Brushed-Titanium Forward-Swept Leading Chine Blades & Stepped Stealth Skins!
        b.beam((+3.62, sy * 1.08, +0.20), (+0.05, sy * 3.10, +0.58), 0.085, 0.095, "ty_hull_ceramic_white", bucket="mech")
        b.beam((+0.05, sy * 3.10, +0.58), (+2.05, sy * 6.35, -0.18), 0.072, 0.082, "ty_hull_ceramic_white", bucket="mech")
        b.beam((+2.05, sy * 6.35, -0.18), (+1.35, sy * 7.46, -0.34), 0.052, 0.058, "ty_titanium_bare", bucket="mech")

        def _wskin(y0, y1, xle0, xte0, z0, th0, xle1, xte1, z1, th1, mat_s):
            po, pi = [], []
            for ya, xle, xte, zm, th in ((y0, xle0, xte0, z0, th0), (y1, xle1, xte1, z1, th1)):
                ch = xle - xte
                xa, xb = xle - ch * 0.22, xle - ch * 0.74
                zt = zm + th * 0.49
                ri = [(xa, sy * ya, zt + 0.006), (xb, sy * ya, zt + 0.006)]
                ro = [(xa, sy * ya, zt + 0.036), (xb, sy * ya, zt + 0.034)]
                if sy < 0:
                    ri.reverse()
                    ro.reverse()
                pi.append(ri)
                po.append(ro)
            _add_thick_ribbon(b, po, pi, mat=mat_s, bucket="plate")

        _wskin(1.60, 2.90, +2.55, -5.45, +0.30, 0.41, +0.35, -4.68, +0.54, 0.32, "ty_hull_slate")
        _wskin(3.38, 6.18, +0.24, -4.28, +0.50, 0.27, +1.94, -1.80, -0.14, 0.15, "ty_hull_slate")

        # Restrained Low-Vis Muted Gunship Steel-Blue Forward-Swept Squadron Stripe (ZERO orange!)
        b.loft_sections([
            [(-0.75, sy * 3.35, +0.66), (-1.28, sy * 3.35, +0.66), (-1.28, sy * 3.35, +0.688), (-0.75, sy * 3.35, +0.688)],
            [(+0.78, sy * 6.20, -0.05), (+0.32, sy * 6.20, -0.05), (+0.32, sy * 6.20, -0.026), (+0.78, sy * 6.20, -0.026)],
        ], mat="ty_hull_accent_amber", bucket="fine")
        # Flush horizontal weathered NO STEP stencil on flat raised gull-knuckle top (ZERO slope clipping!)
        b.stencil_quad((-2.15, sy * 3.12, +0.822), 0.74, 0.18, region="no_step", facing="+Z")

        # NEGATIVE-DIHEDRAL DOWNTURNED WINGTIP STABILIZER BLADE (Raptor Scythe Talon -> clears tarmac -1.18!)
        tip_dn = [
            _wsec(7.42, +1.36, -2.06, -0.34, 0.085),
            _wsec(7.62, +0.96, -2.28, -0.44, 0.062),
            _wsec(7.72, +0.35, -2.55, -0.82, 0.038),
        ]
        b.loft_sections(tip_dn, mat="ty_hull_ceramic_white", bucket="plate")
        b.box((+1.06, sy * 7.56, -0.40), (0.28, 0.06, 0.048), "ty_emi_red" if sy > 0 else "ty_emi_green", bucket="raw")

        # RECESSED UNDER-WING STEALTH MISSILE BAY (Tucked seamlessly into inner gull root Y = +/-2.45!)
        b.chamfer_box((-2.25, sy * 2.45, +0.18), (2.35, 0.62, 0.16), cut=0.05, mat="ty_armor_carbon", bucket="mech")
        # Serrated slightly cracked stealth bay cheek fairing + tucked low-vis matte grey missile (ZERO orange!)
        b.chamfer_box((-2.25, sy * 2.78, +0.02), (2.15, 0.045, 0.26), cut=0.02, mat="ty_hull_slate", bucket="plate",
                      rot=(sy * math.radians(18.0), 0.0, 0.0))
        mx, my, mz = -2.20, sy * 2.45, +0.02
        b.cylinder((mx, my, mz), 0.066, 1.88, "ty_hull_ceramic_white", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.lathe([(0.004, 0.28), (0.036, 0.16), (0.066, 0.0)], center=(mx + 0.94, my, mz), segs=18,
                mat="ty_armor_carbon", bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0), closed=False)
        b.ring((mx + 0.58, my, mz), 0.070, 0.064, 0.12, "ty_hull_accent_amber", segs=18, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

        # ------------------------------------------------------------------
        # C. CANTED 38-DEG DORSAL STEALTH TAIL FINS + COMPACT VENTRAL STABILIZER FINS!
        #    Cleanly frame the recessed twin 2D flat-chevron stealth vectoring exhausts!
        # ------------------------------------------------------------------
        def _fin_sec(u: float) -> list[tuple[float, float, float]]:
            z = _lerp(0.58, 2.58, u)
            yc = sy * _lerp(1.46, 2.86, u)
            xle = _lerp(-4.65, -7.85, u)
            xte = _lerp(-8.05, -9.28, u)
            ht = _lerp(0.11, 0.036, u)
            pts = [
                (xle, yc, z),
                (_lerp(xle, xte, 0.28), yc + sy * ht, z),
                (_lerp(xle, xte, 0.78), yc + sy * ht * 0.82, z),
                (xte, yc, z),
                (_lerp(xle, xte, 0.78), yc - sy * ht * 0.82, z),
                (_lerp(xle, xte, 0.28), yc - sy * ht, z),
            ]
            return pts if sy > 0 else list(reversed(pts))

        b.loft_sections([_fin_sec(0.0), _fin_sec(0.62), _fin_sec(0.84)], mat="ty_hull_gunmetal", bucket="plate")
        b.loft_sections([_fin_sec(0.82), _fin_sec(1.00)], mat="ty_hull_accent_amber", bucket="plate")
        b.beam((-4.68, sy * 1.46, 0.60), (-7.85, sy * 2.86, 2.56), 0.082, 0.11, "ty_hull_ceramic_white", bucket="mech")
        b.beam((-6.75, sy * 2.18, 1.58), (-7.55, sy * 2.52, 2.08), 0.022, 0.034, "ty_emi_warm", bucket="raw")

        # Outward-canted compact VENTRAL stealth stabilizer fins under aft engine deck (clean ground clearance!)
        def _vfin_sec(u: float) -> list[tuple[float, float, float]]:
            z = _lerp(-0.14, -0.60, u)
            yc = sy * _lerp(1.54, 2.18, u)
            xle = _lerp(-5.80, -7.10, u)
            xte = _lerp(-8.00, -8.55, u)
            ht = _lerp(0.075, 0.028, u)
            pts = [
                (xle, yc, z),
                (_lerp(xle, xte, 0.30), yc + sy * ht, z),
                (_lerp(xle, xte, 0.78), yc + sy * ht * 0.82, z),
                (xte, yc, z),
                (_lerp(xle, xte, 0.78), yc - sy * ht * 0.82, z),
                (_lerp(xle, xte, 0.30), yc - sy * ht, z),
            ]
            return pts if sy > 0 else list(reversed(pts))

        b.loft_sections([_vfin_sec(0.0), _vfin_sec(1.0)], mat="ty_hull_slate", bucket="plate")

    # ------------------------------------------------------------------
    # D. RECESSED LANDING GEAR WHEEL WELLS & SERRATED BAY DOORS
    # ------------------------------------------------------------------
    b.chamfer_box((+3.75, 0.0, -0.26), (1.12, 0.72, 0.14), cut=0.025, mat="ty_armor_carbon", bucket="mech")
    for sy in (-1.0, 1.0):
        b.chamfer_box((+3.75, sy * 0.44, -0.44), (1.02, 0.042, 0.28), cut=0.012, mat="ty_hull_gunmetal", bucket="plate",
                      rot=(sy * math.radians(34.0), 0.0, 0.0))
        b.chamfer_box((-3.05, sy * 1.76, -0.28), (1.30, 0.84, 0.18), cut=0.03, mat="ty_armor_carbon", bucket="mech")
        for sd in (-1.0, 1.0):
            b.chamfer_box((-3.05, sy * 1.76 + sd * 0.46, -0.46), (1.18, 0.045, 0.34), cut=0.015, mat="ty_hull_slate", bucket="plate",
                          rot=(sd * math.radians(-28.0), 0.0, 0.0))

    # ------------------------------------------------------------------
    # E. DEPLOYED PORT TELESCOPING BOARDING LADDER (X = +1.78, flush on tarmac Z = -1.18!)
    # ------------------------------------------------------------------
    top_y, bot_y = +0.90, +1.38
    top_z, bot_z = +0.68, -GEAR_M
    for ox in (-0.21, +0.21):
        b.beam((+1.78 + ox, top_y, top_z), (+1.78 + ox, bot_y, bot_z + 0.04), 0.036, 0.044, "ty_titanium_bare", bucket="mech")
        b.box((+1.78 + ox, bot_y, bot_z + 0.022), (0.075, 0.12, 0.044), "ty_hose_rubber", bucket="fine")
        b.box((+1.78 + ox, top_y - 0.04, top_z), (0.065, 0.12, 0.075), "ty_hull_gunmetal", bucket="fine")
    for ri in range(6):
        t = (ri + 0.5) / 6.0
        ry = _lerp(bot_y, top_y, t)
        rz = _lerp(bot_z + 0.14, top_z - 0.12, t)
        b.chamfer_box((+1.78, ry, rz), (0.40, 0.075, 0.024), cut=0.006, mat="ty_hull_gunmetal", bucket="fine")
        b.box((+1.78, ry + 0.034, rz + 0.004), (0.34, 0.014, 0.010), "ty_hazard_yellow", bucket="fine")
    b.box((+1.78, +0.98, +0.54), (0.28, 0.022, 0.020), "ty_emi_amber", bucket="raw")


# ---------------------------------------------------------------------------
# Varda Aerospace Kit Mesh Cache & Spawner
# ---------------------------------------------------------------------------

def _get_va_mesh(part_id: str, va_mats: dict[str, bpy.types.Material], cache: dict[str, bpy.types.Mesh]) -> bpy.types.Mesh:
    key = f"shk55_va__{part_id}"
    m = cache.get(key)
    if m is not None:
        return m
    obj, _sockets = build_va_part(part_id, mats=va_mats, livery="stealth")
    mesh = obj.data
    mesh.name = key
    mesh.use_fake_user = True
    bpy.data.objects.remove(obj, do_unlink=True)
    cache[key] = mesh
    return mesh


def _spawn(
    scene: bpy.types.Scene,
    mesh: bpy.types.Mesh,
    name: str,
    pos: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float | tuple[float, float, float] = 1.0,
) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = Vector(pos)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    obj.scale = (scale, scale, scale) if isinstance(scale, (int, float)) else scale
    return obj


# ---------------------------------------------------------------------------
# Assemble Complete Shrike V5.5 & Export `SpaceShipSystems.cpp` Report
# ---------------------------------------------------------------------------

def build_shrike_v5(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material] | None = None,
    kit_cache: dict[str, bpy.types.Mesh] | None = None,
    export: bool = True,
    out_dir: str = SHRIKE_OUT_DIR,
) -> tuple[list[bpy.types.Object], dict[str, Any]]:
    """Assembles Shrike V5.5 (split-mandible forward-swept stealth interceptor + Varda 2D nozzles & S1 bay)."""
    os.makedirs(out_dir, exist_ok=True)
    shk_mats = build_shrike_varda_materials(wear=0.14) if mats is None else apply_photoreal_matte_pbr(
        mats,
        ship_palette="shrike",
        stencil_atlas_path=os.path.join(out_dir, "shrike_v5_stencils_atlas.png"),
    )
    va_mats = _build_shrike_va_mapped_materials(shk_mats)
    if kit_cache is None:
        kit_cache = {}

    objs: list[bpy.types.Object] = []

    # 1. Sculpted Split-Mandible Forward-Swept Cranked-Gull Stealth Airframe + Open Service Hatch + Ladder
    b = ShipKitBuilder("shrike_v5_airframe", slots=TY_SLOTS)
    _build_shrike_fuselage_and_canopy(b)
    _build_shrike_wings_tails_and_ladder(b)
    airframe_obj = b.finish(shk_mats)
    objs.append(airframe_obj)

    def place_va(pid: str, name: str, pos, rot_deg=(0.0, 0.0, 0.0), scale=1.0):
        mesh = _get_va_mesh(pid, va_mats, kit_cache)
        ob = _spawn(scene, mesh, f"shk_{name}", pos, rot_deg, scale)
        objs.append(ob)
        return ob

    # ==================================================================
    # 2. VARDA AEROSPACE MATTE STEALTH EXTERIOR HARDWARE (ZERO orange!)
    # ==================================================================
    # Twin Recessed 2D Flat-Chevron Stealth Vectoring Exhaust Nozzles (scorched heat-blued open throats!)
    place_va("va_ext_2d_vector_nozzle", "nozzle_2d_port", (-7.62, +1.02, -0.14), (0, 0, 0), 0.82)
    place_va("va_ext_2d_vector_nozzle", "nozzle_2d_stbd", (-7.62, -1.02, -0.14), (0, 0, 0), 0.82)

    # Twin Cantilevered Supersonic Cheek S-Duct Intakes tucked cleanly under forward wing-root carapace!
    place_va("va_ext_s_duct_intake_cowl", "sduct_port", (+1.38, +1.48, -0.28), (0, 0, -6), 0.66)
    place_va("va_ext_s_duct_intake_cowl", "sduct_stbd", (+1.38, -1.48, -0.28), (0, 0, +6), 0.66)

    # Multi-Aperture Stealth Chin EO/IR Sensor Pod nestled under centerline weapon channel!
    place_va("va_ext_chin_eoir_sensor_pod", "chin_eoir", (+4.85, 0.0, -0.34), (0, 0, 0), 0.72)

    # Twin Low-Observable Gull-Knuckle Rapid Plasma Cannons cleanly blended into raised wing-knuckles!
    place_va("va_ext_recessed_plasma_cannon", "wing_gun_port", (-0.55, +3.12, +0.30), (0, 0, 0), 0.76)
    place_va("va_ext_recessed_plasma_cannon", "wing_gun_stbd", (-0.55, -3.12, +0.30), (0, 0, 0), 0.76)

    # Flush Recessed Sawtooth Stealth Dorsal Thermal Louver Bank nestled in aft spine valley!
    place_va("va_ext_serrated_radiator_louver", "dorsal_rad", (-5.75, 0.0, +0.94), (0, 0, 0), 0.62)

    # Retractable Stealth Tri-Gear Struts w/ Twin Low-Pressure Tires seated 100% FLUSH at Z = -1.180 m!
    place_va("va_ext_stealth_landing_gear", "gear_nose", (+3.75,  0.0,   -GEAR_M), (0, 0, 90), 0.66)
    place_va("va_ext_stealth_landing_gear", "gear_port", (-3.05, +1.76,  -GEAR_M), (0, 0, 90), 0.70)
    place_va("va_ext_stealth_landing_gear", "gear_stbd", (-3.05, -1.76,  -GEAR_M), (0, 0, 90), 0.70)

    # ==================================================================
    # 3. VARDA STEALTH FIGHTER COCKPIT INTERIOR (NO walkable interior!)
    # ==================================================================
    place_va("va_cockpit_ejection_seat",   "pilot_seat",  (+1.15, 0.0, +0.02), (0, +8, -90), 0.80)
    place_va("va_cockpit_sidestick_hotas", "pilot_hotas", (+1.56, 0.0, +0.02), (0, 0, -90),  0.78)
    place_va("va_cockpit_holo_hud_dash",   "pilot_mfds",  (+2.18, 0.0, +0.02), (0, 0, -90),  0.68)

    # ==================================================================
    # 4. OPEN EXTERNAL PORT MAINTENANCE BAY (5 Weathered S1 Pull-Out Modules + Fuse Panel!)
    # ==================================================================
    place_va("va_sys_recon_avionics_pack", "ext_bay_avionics",    (-1.58, +1.04, +0.44), (-38, 0, 180), 0.68)
    place_va("va_sys_capacitor_cell_s1",   "ext_bay_capacitor",   (-2.22, +1.04, +0.44), (-38, 0, 180), 0.68)
    place_va("va_sys_shield_emitter_s1",   "ext_bay_shield",      (-2.86, +1.04, +0.44), (-38, 0, 180), 0.68)
    place_va("va_sys_power_core_s1",       "ext_bay_power_plant", (-3.50, +1.04, +0.44), (-38, 0, 180), 0.68)
    place_va("va_sys_cryo_cooler_s1",      "ext_bay_cooler",      (-4.14, +1.04, +0.44), (-38, 0, 180), 0.68)
    place_va("va_sys_relay_fuse_panel",    "ext_fuse_box",        (-1.26, +0.86, +0.34), (0, 0, -90),   0.62)

    # ==================================================================
    # 5. COMPUTE BOUNDS & EXPORT `SpaceShipSystems.cpp` COMPATIBLE REPORT
    # ==================================================================
    bpy.context.view_layer.update()
    all_pts = []
    total_tris = 0
    for ob in objs:
        if ob.type == "MESH":
            ob.data.calc_loop_triangles()
            total_tris += len(ob.data.loop_triangles)
            for c in ob.bound_box:
                all_pts.append(ob.matrix_world @ Vector(c))
    xs = [p.x for p in all_pts]
    ys = [p.y for p in all_pts]
    zs = [p.z for p in all_pts]
    bmin = (min(xs), min(ys), min(zs))
    bmax = (max(xs), max(ys), max(zs))

    def pt_s(x: float, y_bl: float, z: float) -> list[float]:
        return [round(x, 3), round(-y_bl, 3), round(z, 3)]

    board_pt = pt_s(1.78, +1.65, -GEAR_M)
    service_stand = pt_s(-2.85, +1.85, -GEAR_M)

    report: dict[str, Any] = {
        "name": "ship_shrike",
        "version": "v5.5_varda_mandible_matte",
        "manufacturer": "Varda Aerospace",
        "class": "fighter",
        "seats": 1,
        "triangles": total_tris,
        "comment": "Ship space, metres: f forward (+X), r right/starboard (-Y_bl), u up (+Z). Floor u=0, ground u=-gear_m.",
        "gear_m": GEAR_M,
        "belly_m": BELLY_M,
        "length": round(bmax[0] - bmin[0], 2),
        "width": round(bmax[1] - bmin[1], 2),
        "height": round(bmax[2] - bmin[2], 2),
        "bounds": {
            "f": [round(bmin[0], 3), round(bmax[0], 3)],
            "r": [round(-bmax[1], 3), round(-bmin[1], 3)],
            "u": [round(bmin[2], 3), round(bmax[2], 3)],
        },
        "hull_box": {
            "middle": [round((bmin[0] + bmax[0]) * 0.5, 3), 0.0, round((bmin[2] + bmax[2]) * 0.5, 3)],
            "half": [round((bmax[0] - bmin[0]) * 0.5, 3), round((bmax[1] - bmin[1]) * 0.5, 3), round((bmax[2] - bmin[2]) * 0.5, 3)],
        },
        "seat": {"f": 1.15, "r": 0.0, "u": 0.02},
        "pilot_eye": {"f": 1.10, "r": 0.0, "u": 1.06},
        "boarding_point": {"f": 1.78, "r": -1.65, "u": -GEAR_M},
        "boarding_faces": [0.0, 1.0, 0.0],
        "cockpit": {"f": [-0.35, 3.60], "r": [-0.68, 0.68], "u": [0.0, 1.44]},
        "components": [
            {"name": "power_plant",      "kind": "power_plant",       "point": pt_s(-3.50, +1.04, 0.58), "stand": service_stand, "size": [0.58, 0.42, 0.62]},
            {"name": "shield_generator", "kind": "shield_generator",  "point": pt_s(-2.86, +1.04, 0.58), "stand": service_stand, "size": [0.58, 0.42, 0.62]},
            {"name": "cooler",           "kind": "cooler",            "point": pt_s(-4.14, +1.04, 0.58), "stand": service_stand, "size": [0.58, 0.42, 0.62]},
            {"name": "avionics",         "kind": "avionics",          "point": pt_s(-1.58, +1.04, 0.58), "stand": service_stand, "size": [0.58, 0.42, 0.62]},
            {"name": "weapons_capacitor","kind": "weapons_capacitor", "point": pt_s(-2.22, +1.04, 0.58), "stand": service_stand, "size": [0.58, 0.42, 0.62]},
            {"name": "port_engine",      "kind": "engine",            "point": pt_s(-7.62, +1.02, 0.20), "stand": service_stand, "size": [2.20, 1.04, 0.72]},
            {"name": "stbd_engine",      "kind": "engine",            "point": pt_s(-7.62, -1.02, 0.20), "stand": service_stand, "size": [2.20, 1.04, 0.72]},
            {"name": "jump_drive",       "kind": "jump_drive",        "point": pt_s(-5.00, 0.0, 0.45),   "stand": service_stand, "size": [0.90, 0.80, 0.70]},
            {"name": "life_support",     "kind": "life_support",      "point": pt_s(-0.60, +0.50, 0.40), "stand": board_pt,      "size": [0.50, 0.40, 0.55]},
            {"name": "fuel_tank",        "kind": "fuel_tank",         "point": pt_s(-3.40, -0.75, 0.42), "stand": service_stand, "size": [1.80, 0.65, 0.55]},
        ],
        "conduits": [
            {"from": "power_plant", "to": "port_engine",       "kind": "power",   "junction": {"point": pt_s(-1.26, +0.86, 0.44), "stand": service_stand}},
            {"from": "power_plant", "to": "stbd_engine",       "kind": "power",   "junction": {"point": pt_s(-1.26, +0.86, 0.44), "stand": service_stand}},
            {"from": "cooler",      "to": "weapons_capacitor", "kind": "coolant", "junction": {"point": pt_s(-1.26, +0.86, 0.44), "stand": service_stand}},
        ],
        "guns": [
            {"name": "nose_rotary_port", "point": pt_s(7.78, +0.125, +0.04), "direction": [1.0, 0.0, 0.0]},
            {"name": "nose_rotary_stbd", "point": pt_s(7.78, -0.125, +0.04), "direction": [1.0, 0.0, 0.0]},
            {"name": "wing_port",        "point": pt_s(0.65, +3.12,  +0.48), "direction": [1.0, 0.0, 0.0]},
            {"name": "wing_stbd",        "point": pt_s(0.65, -3.12,  +0.48), "direction": [1.0, 0.0, 0.0]},
        ],
        "engine_nozzles": [
            {"name": "engine_port", "point": pt_s(-8.62, +1.02, +0.20), "direction": [-1.0, 0.0, 0.0], "radius": 0.40},
            {"name": "engine_stbd", "point": pt_s(-8.62, -1.02, +0.20), "direction": [-1.0, 0.0, 0.0], "radius": 0.40},
        ],
        "lights": [
            {"kind": "cockpit", "point": pt_s(+1.45, 0.0, +1.10)},
            {"kind": "landing", "point": pt_s(+3.75, 0.0, -0.46)},
            {"kind": "landing", "point": pt_s(-3.05, +1.76, -0.42)},
            {"kind": "landing", "point": pt_s(-3.05, -1.76, -0.42)},
        ],
        "parts": [
            {"name": "gear_nose", "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 0.85]},
            {"name": "gear_port", "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 0.88]},
            {"name": "gear_stbd", "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 0.88]},
            {"name": "ladder",    "drive": "ramp", "window": [0.0, 1.0],  "slide": [0.0, -0.55, 0.85]},
            {"name": "service_hatch_port", "drive": "service", "window": [0.0, 1.0],
             "turns": [{"pivot": [-2.88, -0.44, 1.12], "axis": [1.0, 0.0, 0.0], "deg": 58.0}]},
        ],
    }

    if export:
        os.makedirs(out_dir, exist_ok=True)
        glb_path = os.path.join(out_dir, "shrike_v5.glb")
        export_objs_glb(objs, glb_path)
        glb_info = inspect_glb_materials(glb_path)
        report["glb"] = {
            "file": "shrike_v5.glb",
            **glb_info,
        }
        rep_path = os.path.join(out_dir, "shrike_v5_report.json")
        with open(rep_path, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
        print(
            f"[build_shrike_v5] EXPORTED {glb_path} | {total_tris:,d} tris | "
            f"{glb_info['material_count']} mats | {glb_info['file_bytes'] // 1024:,d} KB | "
            f"L={report['length']}m W={report['width']}m H={report['height']}m",
            flush=True,
        )

    return objs, report


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_shrike_v5(bpy.context.scene, export=True)
