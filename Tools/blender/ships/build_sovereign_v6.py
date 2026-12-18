#!/usr/bin/env python3
"""Sovereign V6 — Aurelian Works / Concord Naval Yards (~47 m) Star-Citizen Polaris-Grade Salvage Frigate.

Track S6C Upgrade of Company #3 (`Aurelian Works` `aw_*` kit + Track S5 4K Paneling PBR & `sc_ext_*` GLBs):
  - PRESERVES Sovereign V5's bold, creative asymmetric deep-space exploration & salvage frigate silhouette:
      * Broad sweeping curved vaulted upper saucer-arch carapace (~23.8 m wide) overhanging dramatically
        over a distinctly slimmer recessed deep mechanical salvage keel (~10.2 m wide)
      * Exposed Nostromo / Argo Mole triangulated space-frame keel trusses, pressurized cryo/salvage
        drums, lowered aft hydraulic cargo ramp (Z = -3.40 m), and TWIN underslung articulated
        hydraulic salvage grappler & plasma-cutter manipulator arms!
      * Offset cantilevered Starboard Panoramic Command Bridge Wing (Y_bl = -5.60 m, X -> +23.3 m)
        with 4 curved-arc armored mullion window bays (upgraded crystal-clear Backfacing optical glass
        + 100% UNOBSTRUCTED Helm Bridge POV verified via 3D BVH raycast!), balanced on the Port bow by
        the armored gravimetric sensor prow, CIWS turret & 4-pod escape-pod launch bank
      * Twin sculpted outrigger parabolic-hood frigate engine nacelles on swept stern pylons, dorsal
        heavy S5 twin railgun turret, offset conning radar mast, VLS survey probe silo & 4 colossal
        grounded landing struts (Z = -3.400 m)
      * Full walkable multi-deck Aurelian interior: Offset Panoramic Bridge, Main Naval Corridor,
        Officers' Mess Lounge, Captain's Ready Room & 2-Story Parabolic Reactor Cathedral!
  - 4K STAR-CITIZEN POLARIS PANELING PBR (DirectX -> OpenGL Normal G-Flip, STRICT Coat Weight = 0.0!):
      * Aurelian matte warm-chalk / titanium-bone (`#B0B2AD`, `sc_hull_panel_light_4k`)
      * Matte battleship-slate (`#424A54`, `sc_hull_panel_dark_4k`) & deep naval slate (`#313A45`)
      * Dark gunship iron (`#282D35`, `sc_hull_panel_dark_4k`) & recessed keel carbon (`sc_hull_greeble_trim_4k`)
      * Restrained oxidized aged-bronze accents (`#8C7450`, Coat=0.0, ZERO toy orange!) & muted naval teal
      * Dead-matte weathered registry stencil `SOVEREIGN // AW-03`
  - FLUSH & RECESSED 3D SURFACE GRANULARITY (42 `sc_ext_*` GLBs — ZERO chunky raised blocks!):
      * Genuine carved 3D recessed dorsal spine channel, split-carapace curved upper saucer radiator
        & Warren truss cutout bays, recessed bridge roof sensor channel, keel conduit/manifold bays
        and outrigger pylon pipe trenches — dropping trusses, conduits, cooling slits, vents, RCS
        & chaff bays FLUSH (`+/-2-5 cm`) so mechanical internals sit BELOW the surrounding hull skin!
      * Layered rib plates, hatches, AESA panels, chine ribs & nav slits compressed in Z (`0.26-0.44x`)
        and BVH-snapped cleanly to exact curved saucer, bridge, pylon & keel surface normals!
  - Exports strictly inside `SourceAssets/generated/ships_v6/sovereign_v6/`:
      * `sovereign_v6.glb`
      * `sovereign_v6_report.json` (`SpaceShipSystems.cpp` compatible + Clearcoat=0 & Bridge BVH audits)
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
import numpy as np  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit.geom import PROJECT, export_objs_glb  # noqa: E402
from ship_kits.aurelian_concord_kit import (  # noqa: E402
    build_part as build_aw_part,
    inspect_glb_materials,
)
from ship_kits.aw_materials_lib import (  # noqa: E402
    AW_SLOTS,
    AurelianBuilder,
    build_aurelian_concord_materials,
)
from ship_kits.exterior_paneling_kit import (  # noqa: E402
    build_sc_exterior_materials,
    make_sc_4k_panel_material,
)
from ship_kits.ship_materials_lib import (  # noqa: E402
    _draw_text,
    _fill_rect,
    _make_atlas_material,
    _save_png_u8,
    _stroke_rect,
)
from ships.build_kestrel_v6 import (  # noqa: E402
    _tune_ao_distance,
    build_mesh_bvh,
    snap_sc_ext_on_bvh,
)
from ships.build_wyvern_v6 import (  # noqa: E402
    _build_crystal_canopy_shader,
    _zero_all_clearcoat,
    audit_cockpit_sightline,
    audit_scene_clearcoat,
    load_sc_ext_glb_mesh,
    place_sc_greeble_on_surface,
)

SOVEREIGN_V6_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v6", "sovereign_v6")
SOVEREIGN_V6_GLB_PATH = os.path.join(SOVEREIGN_V6_OUT_DIR, "sovereign_v6.glb")
SOVEREIGN_V6_REPORT_PATH = os.path.join(SOVEREIGN_V6_OUT_DIR, "sovereign_v6_report.json")
SOVEREIGN_V6_DECAL_PATH = os.path.join(SOVEREIGN_V6_OUT_DIR, "sovereign_v6_registry_decal.png")

# Ground & Coordinate Constants (Blender: +X Forward, +Y Port/Left, -Y Starboard/Right, +Z Up)
GROUND_Z = -3.40
LOWER_DECK_Z = 0.00
UPPER_DECK_Z = 3.30
BRIDGE_CY = -5.60   # Starboard Offset Panoramic Bridge centerline (r = +5.60 m Starboard in Unreal ship-space!)

SOVEREIGN_V6_SLOTS: list[str] = list(AW_SLOTS) + ["aw_sovereign_registry"]


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


class SovereignV6Builder(AurelianBuilder):
    """AurelianBuilder extended with Sovereign V6's weathered matte hull registry stencil slot."""

    def __init__(self, name: str):
        super().__init__(name, slots=SOVEREIGN_V6_SLOTS)

    def registry_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        facing: str = "-Y",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
        roll_y: float = 0.0,
    ) -> None:
        self._atlas_quad(
            center, width, height, "aw_sovereign_registry",
            (0.01, 0.02, 0.99, 0.98), facing, tilt_x, yaw_z, roll_y,
        )


# ---------------------------------------------------------------------------
# 4K Polaris Aurelian Works Material Suite (STRICT Coat Weight = 0.0!)
# ---------------------------------------------------------------------------

def build_sovereign_v6_materials(out_dir: str = SOVEREIGN_V6_OUT_DIR) -> tuple[dict[str, bpy.types.Material], dict[str, bpy.types.Material]]:
    """Builds Sovereign V6's 4K Star-Citizen Polaris Aurelian matte warm-chalk / battleship-slate /
    gunship-iron / oxidized aged-bronze PBR suite & matched `sc_ext_*` shaders (STRICT Coat = 0.0!)."""
    os.makedirs(out_dir, exist_ok=True)
    decal_path = os.path.join(out_dir, "sovereign_v6_registry_decal.png")

    # 1. Dead-matte weathered warm-chalk stencil plate: SOVEREIGN // AW-03 (ZERO toy orange!)
    w, h = 1024, 256
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    arr[:, :] = (176, 178, 173)  # Aurelian matte warm-chalk / titanium-bone (#B0B2AD)
    _stroke_rect(arr, 10, 10, w - 10, h - 10, (54, 62, 72), t=6)
    _fill_rect(arr, 22, 22, 74, h - 22, (44, 75, 86))     # Muted deep naval teal bar (#2C4B56)
    _fill_rect(arr, 84, 22, 102, h - 22, (136, 114, 78))  # Restrained oxidized aged-bronze bar (#8C7450)
    _draw_text(arr, "SOVEREIGN // AW-03", 122, 50, scale=7, col=(40, 46, 54))
    _fill_rect(arr, 122, 134, w - 34, 140, (136, 114, 78))
    _draw_text(arr, "AURELIAN WORKS // DEEP SALVAGE FRIGATE", 122, 166, scale=4, col=(56, 70, 78))
    rng = np.random.default_rng(63052)
    arr = np.clip(arr.astype(np.float32) + rng.normal(0.0, 6.5, size=(h, w, 1)), 0, 255).astype(np.uint8)
    _save_png_u8(decal_path, arr)

    raw_aw = build_aurelian_concord_materials(livery="standard", wear=0.16)
    out: dict[str, bpy.types.Material] = {}
    for slot, orig in raw_aw.items():
        mname = f"SOV6_{slot}"
        old = bpy.data.materials.get(mname)
        if old is not None:
            try:
                bpy.data.materials.remove(old)
            except Exception:
                pass
        m = orig.copy()
        m.name = mname
        if m.use_nodes and m.node_tree is not None:
            is_glass = "glass" in slot
            is_emi = slot.startswith("aw_emi_") or slot == "aw_ui_mfd"
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    _zero_all_clearcoat(m)
                    if not is_glass and not is_emi and n.inputs.get("Specular IOR Level") is not None:
                        n.inputs["Specular IOR Level"].default_value = min(
                            float(n.inputs["Specular IOR Level"].default_value), 0.34
                        )
                    if slot == "aw_decal_stencil":
                        n.inputs["Roughness"].default_value = 0.74
                        if n.inputs.get("Emission Strength") is not None:
                            n.inputs["Emission Strength"].default_value = 0.0
        out[slot] = m

    # === 2. ALL EXTERIOR HULL PLATING -> TRACK S5 4K PANELING PBR (DirectX -> OpenGL G-Flipped!) ===
    # Primary Aurelian Matte Warm-Chalk / Titanium-Bone (#B0B2AD) — 8.3 m frigate-scale beveled plates!
    out["aw_hull_pearl_titanium"] = make_sc_4k_panel_material(
        "SOV6_aw_hull_pearl_titanium", "sc_hull_panel_light_4k",
        tint=(0.86, 0.855, 0.82), uv_scale=0.24,
        rough_min=0.58, rough_max=0.76, metallic_scale=0.50, metallic_bias=0.04,
        specular=0.26, normal_strength=1.18, ao_strength=0.54, edge_wear=0.16, micro_bump=0.06,
    )
    # Matte Battleship-Slate (#424A54) — structural under-saucer ribs, bridge chin & prow armor!
    out["aw_hull_battleship_grey"] = make_sc_4k_panel_material(
        "SOV6_aw_hull_battleship_grey", "sc_hull_panel_dark_4k",
        tint=(0.62, 0.68, 0.76), uv_scale=0.26,
        rough_min=0.54, rough_max=0.74, metallic_scale=0.88, metallic_bias=0.08,
        specular=0.29, normal_strength=1.20, ao_strength=0.56, edge_wear=0.22, micro_bump=0.06,
    )
    # Deep Naval Slate (#313A45) — equator rub-rail belt, keel nose bay & recessed spine frame!
    out["aw_hull_naval_slate"] = make_sc_4k_panel_material(
        "SOV6_aw_hull_naval_slate", "sc_hull_panel_dark_4k",
        tint=(0.44, 0.50, 0.59), uv_scale=0.28,
        rough_min=0.54, rough_max=0.74, metallic_scale=0.86, metallic_bias=0.08,
        specular=0.28, normal_strength=1.20, ao_strength=0.58, edge_wear=0.22, micro_bump=0.06,
    )
    # Dark Gunship Iron (#282D35) — recessed deep mechanical salvage keel & structural ribs!
    out["aw_hull_tactical_charcoal"] = make_sc_4k_panel_material(
        "SOV6_aw_hull_tactical_charcoal", "sc_hull_panel_dark_4k",
        tint=(0.30, 0.34, 0.40), uv_scale=0.30,
        rough_min=0.58, rough_max=0.76, metallic_scale=0.82, metallic_bias=0.06,
        specular=0.28, normal_strength=1.24, ao_strength=0.60, edge_wear=0.24, micro_bump=0.07,
    )
    # Deep Soot-Dark Mechanical Trench & Cutout Cavity Lining (4K Hard-Surface Greeble Trim!)
    out["aw_armor_carbon"] = make_sc_4k_panel_material(
        "SOV6_aw_armor_carbon", "sc_hull_greeble_trim_4k",
        tint=(0.21, 0.24, 0.29), uv_scale=0.38,
        rough_min=0.64, rough_max=0.82, metallic_scale=0.80, metallic_bias=0.04,
        specular=0.25, normal_strength=1.28, ao_strength=0.64, edge_wear=0.14, micro_bump=0.08,
    )
    # Restrained Oxidized Aged-Bronze Accents (#8C7450, matte-satin 0.48-0.64, ZERO toy orange!)
    out["aw_accent_champagne_bronze"] = make_sc_4k_panel_material(
        "SOV6_aw_accent_champagne_bronze", "sc_hull_panel_light_4k",
        tint=(0.46, 0.36, 0.21), uv_scale=0.34,
        rough_min=0.48, rough_max=0.64, metallic_scale=1.15, metallic_bias=0.26,
        specular=0.32, normal_strength=0.88, ao_strength=0.52, edge_wear=0.18, micro_bump=0.05,
    )
    # Muted Deep Naval Slate-Teal Tactical Band (#2C4B56)
    out["aw_accent_deep_teal"] = make_sc_4k_panel_material(
        "SOV6_aw_accent_deep_teal", "sc_hull_panel_light_4k",
        tint=(0.18, 0.34, 0.40), uv_scale=0.26,
        rough_min=0.58, rough_max=0.76, metallic_scale=0.45, metallic_bias=0.02,
        specular=0.26, normal_strength=1.06, ao_strength=0.54, edge_wear=0.18, micro_bump=0.06,
    )

    for k in (
        "aw_hull_pearl_titanium",
        "aw_hull_battleship_grey",
        "aw_hull_naval_slate",
        "aw_hull_tactical_charcoal",
        "aw_armor_carbon",
        "aw_accent_champagne_bronze",
        "aw_accent_deep_teal",
    ):
        _tune_ao_distance(out[k], 0.78)

    # Crystal-clear smoked armored bridge glass outside + 97% clear reflection-free inside Bridge POV!
    _build_crystal_canopy_shader(out["aw_bridge_glass_smoked"], stealth_tint=False)

    # Matte weathered SOVEREIGN // AW-03 registry stencil
    reg_mat = _make_atlas_material(
        "SOV6_aw_sovereign_registry",
        decal_path,
        emission_strength=0.0,
        roughness=0.74,
        base_mult=0.92,
    )
    if reg_mat.use_nodes:
        for n in reg_mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                if n.inputs.get("Specular IOR Level") is not None:
                    n.inputs["Specular IOR Level"].default_value = 0.22
    _zero_all_clearcoat(reg_mat)
    out["aw_sovereign_registry"] = reg_mat

    # === 3. MATCHED `sc_ext_*` 4K GREEBLE SHADER SUITE (1-to-1 Aurelian Frigate Calibration!) ===
    sc_base = build_sc_exterior_materials()
    sc_mats: dict[str, bpy.types.Material] = dict(sc_base)
    sc_mats["sc_ext_armor_light"] = make_sc_4k_panel_material(
        "SOV6_SC_sc_ext_armor_light", "sc_hull_panel_light_4k",
        tint=(0.86, 0.855, 0.82), uv_scale=0.30,
        rough_min=0.58, rough_max=0.76, metallic_scale=0.50, metallic_bias=0.04,
        specular=0.26, normal_strength=1.16, ao_strength=0.54, edge_wear=0.16, micro_bump=0.06,
    )
    sc_mats["sc_ext_armor_slate"] = make_sc_4k_panel_material(
        "SOV6_SC_sc_ext_armor_slate", "sc_hull_panel_dark_4k",
        tint=(0.62, 0.68, 0.76), uv_scale=0.32,
        rough_min=0.54, rough_max=0.74, metallic_scale=0.88, metallic_bias=0.08,
        specular=0.29, normal_strength=1.18, ao_strength=0.56, edge_wear=0.22, micro_bump=0.06,
    )
    sc_mats["sc_ext_armor_dark"] = make_sc_4k_panel_material(
        "SOV6_SC_sc_ext_armor_dark", "sc_hull_panel_dark_4k",
        tint=(0.30, 0.34, 0.40), uv_scale=0.34,
        rough_min=0.58, rough_max=0.76, metallic_scale=0.82, metallic_bias=0.06,
        specular=0.28, normal_strength=1.22, ao_strength=0.60, edge_wear=0.24, micro_bump=0.07,
    )
    sc_mats["sc_ext_armor_stripe_blue"] = make_sc_4k_panel_material(
        "SOV6_SC_sc_ext_armor_stripe_blue", "sc_hull_panel_light_4k",
        tint=(0.18, 0.34, 0.40), uv_scale=0.36,
        rough_min=0.58, rough_max=0.76, metallic_scale=0.45, metallic_bias=0.02,
        specular=0.26, normal_strength=1.04, ao_strength=0.54, edge_wear=0.18, micro_bump=0.06,
    )
    if "sc_ext_emi_slit_amber" in sc_mats and sc_mats["sc_ext_emi_slit_amber"].use_nodes:
        for n in sc_mats["sc_ext_emi_slit_amber"].node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED" and n.inputs.get("Emission Strength") is not None:
                n.inputs["Emission Strength"].default_value = 9.0

    for m in list(out.values()) + list(sc_mats.values()):
        _zero_all_clearcoat(m)

    return out, sc_mats


# ---------------------------------------------------------------------------
# 1. BROAD SWEEPING CURVED VAULTED UPPER SAUCER WITH CARVED RECESSED CUTOUTS!
# ---------------------------------------------------------------------------

def _build_curved_saucer_upper_carapace(b: SovereignV6Builder) -> None:
    """Sculpts Sovereign V6's signature broad sweeping crescent-oval curved upper saucer carapace
    with GENUINE SPLIT-CARAPACE RECESSED RADIATOR/TRUSS POCKETS AND A CARVED DORSAL SPINE CHANNEL!

    Strictly hollow OUTSIDE the walkable Upper Deck & 2-Story Reactor Atrium cavities:
      - Engineering Atrium: X in [-14.8, -2.0], Y in [-4.95, +4.95], Z in [0.0, +6.62]
      - Main Corridor / Mess / Ready Room: X in [-2.0, +10.4], Y in [-4.65, +4.65], Z in [+3.30, +6.62]
    """
    saucer_stations = [
        (-19.50,  8.40,  8.40, 7.20, 4.45, 3.05, 5.05, 6.66, 5.08),
        (-15.80, 10.60, 10.60, 7.82, 4.25, 2.95, 5.15, 6.68, 5.08),
        (-10.50, 11.75, 11.75, 8.32, 4.10, 2.90, 5.20, 6.68, 5.08),
        (-4.00,  11.90, 11.95, 8.52, 4.05, 2.90, 5.20, 6.68, 5.08),
        (+2.50,  11.35, 11.65, 8.40, 4.12, 2.95, 5.15, 6.68, 4.95),
        (+7.80,  10.10, 10.85, 8.05, 4.28, 3.02, 5.00, 6.66, 4.80),
        (+11.20,  8.75,  9.95, 7.58, 4.45, 3.12, 4.85, 6.64, 4.65),
    ]

    def _saucer_c_arch_ring(st: tuple[float, ...]) -> list[tuple[float, float, float]]:
        x, yp, ys, zc, zl, zt, y_tk, z_ic, y_in = st
        outer = [
            (x, -y_tk,      zt),
            (x, -ys * 0.84, zt + 0.34),
            (x, -ys * 1.00, zl),
            (x, -ys * 0.96, zl + 1.38),
            (x, -ys * 0.78, zc - 1.15),
            (x, -ys * 0.44, zc - 0.24),
            (x,  0.00,      zc + 0.14),
            (x, +yp * 0.44, zc - 0.24),
            (x, +yp * 0.78, zc - 1.15),
            (x, +yp * 0.96, zl + 1.38),
            (x, +yp * 1.00, zl),
            (x, +yp * 0.84, zt + 0.34),
            (x, +y_tk,      zt),
        ]
        inner = [
            (x, +y_in, zt + 0.15),
            (x, +y_in, z_ic),
            (x,  0.00, z_ic + 0.08),
            (x, -y_in, z_ic),
            (x, -y_in, zt + 0.15),
        ]
        return outer + inner

    b.loft_sections(
        [_saucer_c_arch_ring(st) for st in saucer_stations],
        mat="aw_hull_battleship_grey",
        bucket="heavy",
        cap_start=True,
        cap_end=True,
    )

    def _interp_saucer(xv: float) -> tuple[float, float, float, float, float]:
        for i in range(len(saucer_stations) - 1):
            a, c = saucer_stations[i], saucer_stations[i + 1]
            if a[0] <= xv <= c[0]:
                t = (xv - a[0]) / max(1e-6, c[0] - a[0])
                return (
                    _lerp(a[1], c[1], t),
                    _lerp(a[2], c[2], t),
                    _lerp(a[3], c[3], t),
                    _lerp(a[4], c[4], t),
                    _lerp(a[5], c[5], t),
                )
        s = saucer_stations[0] if xv < saucer_stations[0][0] else saucer_stations[-1]
        return (s[1], s[2], s[3], s[4], s[5])

    def _chalk_curved_bay(
        x0: float,
        x1: float,
        side: float,
        t_off: float = 0.22,
        thick: float = 0.26,
        mat: str = "aw_hull_pearl_titanium",
        u_min: float = 0.0,
        u_max: float = 1.0,
        n_arc: int = 9,
    ) -> None:
        """Swept super-elliptical curved warm-chalk saucer shell supporting partial `u_min..u_max`
        arcs so we can physically SPLIT the curved carapace around carved recessed truss/radiator bays!"""
        xs = [x0 + (x1 - x0) * (k / 4.0) for k in range(5)]
        secs = []
        for xv in xs:
            yp, ys, zc, zl, _zt = _interp_saucer(xv)
            ym = yp if side > 0 else ys
            z0 = zl + 0.12
            zh = (zc + 0.14) - z0
            y_base = ym * 1.005 + t_off
            y_top = ym * 0.16 + t_off * 0.4
            pts_o, pts_i = [], []
            for k in range(n_arc):
                u = _lerp(u_min, u_max, k / max(1, n_arc - 1))
                ang = u * (math.pi * 0.48)
                cy = math.pow(max(0.0, math.cos(ang)), 0.84)
                sz = math.pow(max(0.0, math.sin(ang)), 0.88)
                yy = y_top + (y_base - y_top) * cy
                zz = z0 + zh * sz
                ny = max(0.14, cy)
                nz = max(0.14, sz)
                nl = math.hypot(ny, nz)
                ny, nz = ny / nl, nz / nl
                pts_o.append((xv, side * yy, zz))
                pts_i.append((xv, side * (yy - ny * thick), zz - nz * thick))
            ring = pts_o + list(reversed(pts_i))
            secs.append(ring if side > 0 else list(reversed(ring)))
        b.loft_sections(secs, mat=mat, bucket="smooth", cap_start=True, cap_end=True)

    # 4 TERRACED SWEEPING CHALK-BONE CERAMIC CARAPACE SHELLS WITH CARVED RECESSED POCKETS!
    # Bays #2 (-12.6..-5.6) & #3 (-4.6..+3.2) physically SPLIT around genuine 0.24m-deep recessed
    # dark-iron mechanical cutout bays on the upper curved saucer shoulders (`u in [0.44, 0.78]`)!
    for side in (-1.0, +1.0):
        # Bay #1 (aft): continuous warm-chalk shell
        _chalk_curved_bay(-18.6, -13.6, side, t_off=0.16, mat="aw_hull_pearl_titanium")

        # Bay #2 (-12.6..-5.6): SPLIT around carved upper-shoulder recessed cutout (-11.6..-6.8, u=0.52..0.72)!
        _chalk_curved_bay(-12.6, -11.6, side, t_off=0.22, mat="aw_hull_pearl_titanium")
        _chalk_curved_bay(-6.8,  -5.6,  side, t_off=0.22, mat="aw_hull_pearl_titanium")
        _chalk_curved_bay(-11.6, -6.8,  side, t_off=0.22, mat="aw_hull_pearl_titanium", u_min=0.00, u_max=0.52, n_arc=6)
        _chalk_curved_bay(-11.6, -6.8,  side, t_off=0.22, mat="aw_hull_pearl_titanium", u_min=0.72, u_max=1.00, n_arc=4)
        # Recessed dark-iron 4K trim bed inside Bay #2 cutout pocket!
        _chalk_curved_bay(-11.55, -6.85, side, t_off=-0.02, thick=0.08, mat="aw_armor_carbon", u_min=0.50, u_max=0.74, n_arc=5)

        # Bay #3 (-4.6..+3.2): Muted naval-teal band (-4.6..-2.6) + SPLIT around carved shoulder pocket (-2.3..+2.3)!
        _chalk_curved_bay(-4.6,  -2.3,  side, t_off=0.22, mat="aw_hull_pearl_titanium")
        _chalk_curved_bay(-4.4,  -2.5,  side, t_off=0.245, thick=0.04, mat="aw_accent_deep_teal")
        _chalk_curved_bay(+2.3,  +3.2,  side, t_off=0.22, mat="aw_hull_pearl_titanium")
        _chalk_curved_bay(-2.3,  +2.3,  side, t_off=0.22, mat="aw_hull_pearl_titanium", u_min=0.00, u_max=0.52, n_arc=6)
        _chalk_curved_bay(-2.3,  +2.3,  side, t_off=0.22, mat="aw_hull_pearl_titanium", u_min=0.72, u_max=1.00, n_arc=4)
        # Recessed dark-iron 4K trim bed inside Bay #3 cutout pocket!
        _chalk_curved_bay(-2.25, +2.25, side, t_off=-0.02, thick=0.08, mat="aw_armor_carbon", u_min=0.50, u_max=0.74, n_arc=5)

        # Bay #4 (fore): continuous warm-chalk shell
        _chalk_curved_bay(+4.2, +10.8, side, t_off=0.18, mat="aw_hull_pearl_titanium")

        # Deep overhanging naval-slate equator rub-rail belt along curved saucer lip!
        belt_xs = [-18.5, -14.5, -9.5, -3.5, +2.5, +7.5, +11.0]
        belt_secs = []
        for xv in belt_xs:
            yp, ys, _zc, zl, _zt = _interp_saucer(xv)
            ym = (yp if side > 0 else ys) + 0.24
            ring = [
                (xv, side * (ym - 0.34), zl - 0.36),
                (xv, side * (ym + 0.08), zl - 0.16),
                (xv, side * (ym + 0.12), zl + 0.32),
                (xv, side * (ym - 0.30), zl + 0.44),
            ]
            belt_secs.append(ring if side > 0 else list(reversed(ring)))
        b.loft_sections(belt_secs, mat="aw_hull_naval_slate", bucket="heavy", cap_start=True, cap_end=True)

        # Restrained oxidized aged-bronze equator pinstripe along curved saucer lip!
        for k in range(len(belt_xs) - 1):
            x0, x1 = belt_xs[k], belt_xs[k + 1]
            p0 = _interp_saucer(x0)
            p1 = _interp_saucer(x1)
            ym0 = (p0[0] if side > 0 else p0[1]) + 0.34
            ym1 = (p1[0] if side > 0 else p1[1]) + 0.34
            b.beam((x0, side * ym0, p0[3] + 0.10), (x1, side * ym1, p1[3] + 0.10), 0.075, 0.11,
                   "aw_accent_champagne_bronze", bucket="mech")

    # CARVED 3D RECESSED CENTRAL DORSAL MACHINERY & RADIATOR SPINE CHANNEL (X = -17.0 .. +9.2)!
    # Conforms organically along the exact curved `_interp_saucer(x)` crown contour (ZERO cantilevered
    # diving-board ends fore/aft!) with twin sleek stepped battleship-slate & warm-chalk coaming rails!
    spine_xs = [-17.0, -14.2, -10.5, -4.0, +2.5, +6.6, +9.4]
    bed_secs = []
    for xv in spine_xs:
        _yp, _ys, zc, _zl, _zt = _interp_saucer(xv)
        bed_secs.append([
            (xv, -1.55, zc - 0.12), (xv, +1.55, zc - 0.12),
            (xv, +1.55, zc + 0.04), (xv, -1.55, zc + 0.04),
        ])
    b.loft_sections(bed_secs, mat="aw_armor_carbon", bucket="heavy", cap_start=True, cap_end=True)

    for sy in (-1.0, +1.0):
        coam_secs, cap_secs = [], []
        for xv in spine_xs:
            _yp, _ys, zc, _zl, _zt = _interp_saucer(xv)
            r1 = [
                (xv, sy * 1.24, zc - 0.08), (xv, sy * 2.12, zc - 0.18),
                (xv, sy * 2.04, zc + 0.28), (xv, sy * 1.28, zc + 0.32),
            ]
            r2 = [
                (xv, sy * 1.56, zc + 0.28), (xv, sy * 2.04, zc + 0.25),
                (xv, sy * 1.98, zc + 0.35), (xv, sy * 1.60, zc + 0.37),
            ]
            coam_secs.append(r1 if sy > 0 else list(reversed(r1)))
            cap_secs.append(r2 if sy > 0 else list(reversed(r2)))
        b.loft_sections(coam_secs, mat="aw_hull_battleship_grey", bucket="heavy", cap_start=True, cap_end=True)
        b.loft_sections(cap_secs, mat="aw_hull_pearl_titanium", bucket="plate", cap_start=True, cap_end=True)
        # Continuous aged-bronze inner trench coaming trim following curved saucer spine!
        for k in range(len(spine_xs) - 1):
            x0, x1 = spine_xs[k], spine_xs[k + 1]
            z0 = _interp_saucer(x0)[2] + 0.33
            z1 = _interp_saucer(x1)[2] + 0.33
            b.beam((x0, sy * 1.26, z0), (x1, sy * 1.26, z1), 0.055, 0.055, "aw_accent_champagne_bronze", bucket="fine")

    # Transverse structural tie-ribs bridging the recessed spine trench at bulkheads (following curved crown!)
    for rx in (-13.6, -8.5, +2.0, +6.2, +9.1):
        zc = _interp_saucer(rx)[2]
        b.chamfer_box((rx, 0.0, zc + 0.18), (0.46, 3.60, 0.24), cut=0.06, mat="aw_hull_tactical_charcoal", bucket="mech")
        b.box((rx, 0.0, zc + 0.32), (0.18, 3.20, 0.03), "aw_accent_champagne_bronze", bucket="fine")

    # Elevated octagonal turret barbette pedestal at X = -5.8, Y = +0.55 supporting dorsal S5 railgun turret!
    b.chamfer_box((-5.80, +0.55, +8.68), (4.20, 4.20, 0.72), cut=0.92, mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.chamfer_box((-5.80, +0.55, +9.02), (3.65, 3.65, 0.16), cut=0.78, mat="aw_accent_champagne_bronze", bucket="mech")

    # Offset Aft Starboard Sensor Terrace Plinth at X = -10.4, Y = -4.85 supporting Conning Tower Radar Mast!
    b.chamfer_box((-10.40, -4.85, +7.65), (4.10, 3.40, 0.85), cut=0.45, mat="aw_hull_battleship_grey", bucket="heavy")
    b.box((-10.40, -4.85, +8.09), (3.50, 2.80, 0.05), "aw_accent_deep_teal", bucket="fine")

    # Faded weathered matte registry stencil (`SOVEREIGN // AW-03`) on flat Port Prow Flank!
    b.registry_quad((+14.8, +7.65, +5.05), 2.80, 0.70, facing="+Y", tilt_x=-0.16, yaw_z=+0.18)

    # Structural curved underside ribs bracing the wide saucer overhang down into the slimmer salvage keel!
    for rib_x in (-15.5, -10.5, -5.5, -0.5, +4.5, +9.0):
        yp, ys, _zc, zl, zt = _interp_saucer(rib_x)
        for side in (-1.0, +1.0):
            ym = yp if side > 0 else ys
            b.beam((rib_x, side * 5.05, +1.55), (rib_x, side * (ym * 0.90), zt + 0.42), 0.34, 0.42,
                   "aw_hull_tactical_charcoal", bucket="heavy")
            b.beam((rib_x, side * 5.15, +2.35), (rib_x, side * (ym * 0.72), zt + 0.12), 0.22, 0.26,
                   "aw_titanium_bare", bucket="mech")


# ---------------------------------------------------------------------------
# 2. OFFSET STARBOARD PANORAMIC BRIDGE WING (CARVED ROOF TRENCH!) + PORT PROW
# ---------------------------------------------------------------------------

def _build_asymmetric_bow_bridge_and_prow(b: SovereignV6Builder) -> None:
    """Sculpts Sovereign V6's signature asymmetric horseshoe bow:
      - STARBOARD (`Y_bl = -5.60 m`, X = +10.0 .. +23.3 m): Cantilevered Panoramic Command Bridge Wing
        now with a carved recessed bridge roof sensor trench (replacing V5's bulky flat slab!).
      - PORT (`Y_bl = +5.60 m`, X = +10.4 .. +19.2 m): Armored Gravimetric Survey Sensor Prow!
    """
    by = BRIDGE_CY  # -5.60 m (Starboard!)

    # A. OFFSET CANTILEVERED STARBOARD PANORAMIC COMMAND BRIDGE WING
    bridge_chin_secs = [
        [
            (+10.0, by - 4.75, +2.85), (+10.0, by - 5.10, +3.30), (+10.0, by + 4.45, +3.30),
            (+10.0, by + 4.10, +2.75), (+10.0, by + 2.40, +1.95), (+10.0, by - 2.80, +1.95),
        ],
        [
            (+14.8, by - 5.55, +2.82), (+14.8, by - 5.95, +3.30), (+14.8, by + 4.55, +3.30),
            (+14.8, by + 4.20, +2.75), (+14.8, by + 2.25, +2.05), (+14.8, by - 3.25, +2.05),
        ],
        [
            (+18.4, by - 5.45, +2.86), (+18.4, by - 5.85, +3.30), (+18.4, by + 4.40, +3.30),
            (+18.4, by + 4.05, +2.80), (+18.4, by + 2.05, +2.18), (+18.4, by - 3.10, +2.18),
        ],
        [
            (+20.8, by - 4.55, +2.92), (+20.8, by - 4.92, +3.30), (+20.8, by + 3.85, +3.30),
            (+20.8, by + 3.55, +2.88), (+20.8, by + 1.75, +2.38), (+20.8, by - 2.45, +2.38),
        ],
        [
            (+22.4, by - 3.25, +2.98), (+22.4, by - 3.58, +3.30), (+22.4, by + 3.05, +3.30),
            (+22.4, by + 2.75, +2.96), (+22.4, by + 1.35, +2.55), (+22.4, by - 1.65, +2.55),
        ],
        [
            (+23.2, by - 1.95, +3.04), (+23.2, by - 2.22, +3.30), (+23.2, by + 2.12, +3.30),
            (+23.2, by + 1.88, +3.02), (+23.2, by + 0.92, +2.68), (+23.2, by - 1.05, +2.68),
        ],
    ]
    b.loft_sections(bridge_chin_secs, mat="aw_hull_battleship_grey", bucket="heavy", cap_start=True, cap_end=True)

    b.chamfer_box((+16.6, by, +3.24), (12.6, 10.2, 0.14), cut=1.95, mat="aw_deck_titanium_plate", bucket="plate")
    for dy_k in (-1.4, +1.4):
        b.beam((+11.2, by + dy_k, +0.45), (+18.6, by + dy_k, +2.28), 0.42, 0.56,
               "aw_hull_tactical_charcoal", bucket="heavy")
        b.beam((+12.2, by + dy_k, +1.35), (+20.4, by + dy_k, +2.62), 0.24, 0.30,
               "aw_titanium_bare", bucket="mech")

    # 2. SCULPTED OVERHANGING CHALK-BONE BRIDGE BROW ROOF CAP WITH RECESSED SENSOR CHANNEL!
    bridge_roof_secs = [
        [
            (+10.0, by - 5.10, +6.52), (+10.0, by - 4.65, +7.34), (+10.0, by - 1.00, +7.50),
            (+10.0, by + 1.00, +7.50), (+10.0, by + 4.15, +7.34), (+10.0, by + 4.45, +6.52),
        ],
        [
            (+14.8, by - 5.95, +6.52), (+14.8, by - 5.35, +7.26), (+14.8, by - 1.00, +7.42),
            (+14.8, by + 1.00, +7.42), (+14.8, by + 4.45, +7.22), (+14.8, by + 4.75, +6.52),
        ],
        [
            (+18.4, by - 5.88, +6.52), (+18.4, by - 5.20, +7.16), (+18.4, by - 0.96, +7.32),
            (+18.4, by + 0.96, +7.32), (+18.4, by + 4.35, +7.14), (+18.4, by + 4.65, +6.52),
        ],
        [
            (+20.8, by - 4.95, +6.52), (+20.8, by - 4.30, +7.08), (+20.8, by - 0.88, +7.22),
            (+20.8, by + 0.88, +7.22), (+20.8, by + 3.65, +7.06), (+20.8, by + 3.95, +6.52),
        ],
        [
            (+22.4, by - 3.60, +6.52), (+22.4, by - 3.05, +6.98), (+22.4, by - 0.72, +7.10),
            (+22.4, by + 0.72, +7.10), (+22.4, by + 2.75, +6.96), (+22.4, by + 3.15, +6.52),
        ],
        [
            (+23.3, by - 2.25, +6.52), (+23.3, by - 1.85, +6.90), (+23.3, by - 0.42, +6.99),
            (+23.3, by + 0.42, +6.99), (+23.3, by + 1.80, +6.88), (+23.3, by + 2.15, +6.52),
        ],
    ]
    b.loft_sections(bridge_roof_secs, mat="aw_hull_pearl_titanium", bucket="smooth", cap_start=True, cap_end=True)

    # CARVED RECESSED BRIDGE ROOF SENSOR & COOLING CHANNEL hugging exact bridge roof slope (X = +11.8 .. +19.8)!
    br_xs = [(+11.8, 7.46), (+14.8, 7.42), (+18.4, 7.32), (+20.4, 7.24)]
    br_bed = [
        [(xv, by - 0.86, zv - 0.04), (xv, by + 0.86, zv - 0.04),
         (xv, by + 0.84, zv + 0.03), (xv, by - 0.84, zv + 0.03)]
        for xv, zv in br_xs
    ]
    b.loft_sections(br_bed, mat="aw_armor_carbon", bucket="mech", cap_start=True, cap_end=True)
    for sy_r in (-1.0, +1.0):
        rail_secs = []
        for xv, zv in br_xs:
            rr = [
                (xv, by + sy_r * 0.80, zv - 0.06), (xv, by + sy_r * 1.62, zv - 0.08),
                (xv, by + sy_r * 1.54, zv + 0.14), (xv, by + sy_r * 0.84, zv + 0.16),
            ]
            rail_secs.append(rr if sy_r > 0 else list(reversed(rr)))
        b.loft_sections(rail_secs, mat="aw_hull_battleship_grey", bucket="plate", cap_start=True, cap_end=True)
        b.beam((+11.9, by + sy_r * 0.84, 7.62), (+20.2, by + sy_r * 0.84, 7.40), 0.045, 0.045,
               "aw_accent_champagne_bronze", bucket="fine")
    b.box((+16.0, by - 1.38, +7.52), (5.0, 0.24, 0.025), "aw_accent_deep_teal", bucket="fine", rot=(0.0, 0.028, 0.0))
    b.box((+22.9, by, +6.58), (0.30, 3.95, 0.08), "aw_accent_champagne_bronze", bucket="mech")

    # Pressurized Side & Aft Armored Bridge Enclosure Cheek Walls
    b.chamfer_box((+11.35, by - 2.35, +4.92), (0.36, 5.50, 3.30), cut=0.05, mat="aw_hull_battleship_grey", bucket="heavy")
    b.chamfer_box((+13.95, by - 5.38, +4.92), (7.80, 0.56, 3.30), cut=0.08, mat="aw_hull_pearl_titanium", bucket="heavy")
    b.box((+13.95, by - 5.68, +6.02), (6.80, 0.035, 0.20), "aw_accent_champagne_bronze", bucket="fine")
    b.box((+13.95, by - 5.68, +3.65), (6.80, 0.035, 0.32), "aw_accent_deep_teal", bucket="fine")
    b.registry_quad((+13.85, by - 5.70, +4.98), 3.30, 0.82, facing="-Y")
    b.chamfer_box((+14.80, by + 4.18, +4.92), (8.60, 0.48, 3.30), cut=0.08, mat="aw_hull_battleship_grey", bucket="heavy")
    b.chamfer_box((+11.20, -1.15, +3.18), (3.80, 4.80, 0.26), cut=0.20, mat="aw_deck_titanium_plate", bucket="plate")
    b.chamfer_box((+11.20, -1.15, +6.66), (3.80, 4.80, 0.28), cut=0.20, mat="aw_hull_battleship_grey", bucket="heavy")

    # B. BALANCING PORT BOW — ARMORED GRAVIMETRIC SENSOR PROW & ESCAPE POD CHEEK
    port_prow_secs = [
        [
            (+10.4, +1.85, +2.75), (+10.4, +1.85, +6.75), (+10.4, +4.80, +7.32),
            (+10.4, +8.45, +6.45), (+10.4, +9.15, +4.55), (+10.4, +7.65, +3.15), (+10.4, +4.80, +2.55),
        ],
        [
            (+14.4, +1.85, +2.85), (+14.4, +1.85, +6.10), (+14.4, +4.65, +6.55),
            (+14.4, +7.65, +5.75), (+14.4, +8.15, +4.40), (+14.4, +6.65, +3.25), (+14.4, +4.45, +2.70),
        ],
        [
            (+17.8, +2.35, +3.25), (+17.8, +2.35, +5.25), (+17.8, +4.65, +5.50),
            (+17.8, +6.55, +4.95), (+17.8, +6.80, +4.25), (+17.8, +5.65, +3.45), (+17.8, +4.10, +3.15),
        ],
        [
            (+19.2, +3.05, +3.65), (+19.2, +3.05, +4.65), (+19.2, +4.65, +4.78),
            (+19.2, +5.65, +4.48), (+19.2, +5.80, +4.15), (+19.2, +5.05, +3.72), (+19.2, +4.05, +3.62),
        ],
    ]
    b.loft_sections(port_prow_secs, mat="aw_hull_battleship_grey", bucket="heavy", cap_start=True, cap_end=True)

    # Flush curved warm-chalk hood capping Port Sensor Prow + muted teal band
    b.chamfer_box((+14.8, +5.10, +6.25), (6.40, 4.95, 0.34), cut=0.65, mat="aw_hull_pearl_titanium", bucket="plate",
                  rot=(0.0, 0.14, 0.0))
    b.box((+14.8, +5.10, +6.44), (4.60, 0.44, 0.03), "aw_accent_deep_teal", bucket="fine", rot=(0.0, 0.14, 0.0))
    b.chamfer_box((+19.35, +4.55, +4.18), (0.65, 2.25, 0.88), cut=0.14, mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.cylinder((+19.72, +4.10, +4.20), 0.24, 0.22, "aw_accent_champagne_bronze", segs=22, bucket="mech",
               rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((+19.82, +4.10, +4.20), 0.16, 0.08, "aw_emi_cyan_holo", segs=20, bucket="raw",
               rot=(0.0, math.pi * 0.5, 0.0))
    for az in (+3.95, +4.42):
        b.cylinder((+20.25, +5.15, az), 0.036, 1.85, "aw_titanium_bare", segs=12, bucket="smooth",
                   rot=(0.0, math.pi * 0.5, 0.0))


# ---------------------------------------------------------------------------
# 3. SLIMMER RECESSED DEEP MECHANICAL SALVAGE KEEL & TWIN ARTICULATED ARMS
# ---------------------------------------------------------------------------

def _build_recessed_salvage_keel_and_arms(b: SovereignV6Builder) -> None:
    """Sculpts Sovereign V6's distinctly slimmer tucked mechanical salvage keel with Nostromo/Mole
    exposed space-frame trusses, cryo/salvage drums, twin articulated salvage arms & aft ramp!"""
    keel_belly_secs = [
        [(-15.6, -3.95, -1.25), (-15.6, +3.95, -1.25), (-15.6, +5.05, -0.26), (-15.6, -5.05, -0.26)],
        [(-9.0,  -4.25, -1.58), (-9.0,  +4.25, -1.58), (-9.0,  +5.12, -0.26), (-9.0,  -5.12, -0.26)],
        [(+2.0,  -4.20, -1.58), (+2.0,  +4.20, -1.58), (+2.0,  +5.08, -0.26), (+2.0,  -5.08, -0.26)],
        [(+9.8,  -3.65, -1.32), (+9.8,  +3.65, -1.32), (+9.8,  +4.65, -0.24), (+9.8,  -4.65, -0.24)],
        [(+13.8, -2.55, -0.78), (+13.8, +2.55, -0.78), (+13.8, +3.45, +0.25), (+13.8, -3.45, +0.25)],
    ]
    b.loft_sections(keel_belly_secs, mat="aw_hull_tactical_charcoal", bucket="heavy", cap_start=True, cap_end=True)

    fwd_keel_secs = [
        [(+4.2,  -4.95, -0.26), (+4.2,  +4.95, -0.26), (+4.2,  +4.95, +3.08), (+4.2,  -4.95, +3.08)],
        [(+9.8,  -4.55, -0.24), (+9.8,  +4.55, -0.24), (+9.8,  +4.65, +3.02), (+9.8,  -4.65, +3.02)],
        [(+13.8, -3.40, +0.24), (+13.8, +3.40, +0.24), (+13.8, +3.55, +2.78), (+13.8, -3.55, +2.78)],
    ]
    b.loft_sections(fwd_keel_secs, mat="aw_hull_naval_slate", bucket="heavy", cap_start=True, cap_end=True)

    # Lower Keel Outer Bulkhead Walls + Exposed Space-Frame Trusses + Pressurized Cryo/Salvage Drums
    for side in (-1.0, +1.0):
        b.chamfer_box((-5.6, side * 5.00, +1.42), (20.0, 0.36, 3.36), cut=0.06, mat="aw_hull_tactical_charcoal", bucket="heavy")

        for tx in (-14.0, -10.5, -7.0, -3.5, 0.0, +3.5, +7.0, +10.5):
            y_out = 5.18 if tx < 9.0 else 4.72
            b.chamfer_box((tx, side * y_out, +1.25), (0.34, 0.40, 3.10), cut=0.05, mat="aw_hull_battleship_grey", bucket="heavy")
            if tx < +9.0:
                tx_next = tx + 3.5
                y_n = 5.18 if tx_next < 9.0 else 4.72
                b.beam((tx, side * (y_out + 0.14), -0.15), (tx_next, side * (y_n + 0.14), +2.55), 0.14, 0.16,
                       "aw_titanium_bare", bucket="mech")
                b.beam((tx, side * (y_out + 0.14), +2.55), (tx_next, side * (y_n + 0.14), -0.15), 0.12, 0.14,
                       "aw_hull_battleship_grey", bucket="mech")

        for dx in (-8.75, -1.75, +5.25):
            b.cylinder((dx, side * 5.38, +0.55), 0.44, 2.65, "aw_hull_battleship_grey", segs=22, bucket="smooth",
                       rot=(0.0, math.pi * 0.5, 0.0))
            for bx in (dx - 0.85, dx + 0.85):
                b.ring((bx, side * 5.38, +0.55), 0.49, 0.42, 0.14, "aw_accent_champagne_bronze", segs=22, bucket="mech",
                       rot=(0.0, math.pi * 0.5, 0.0))
            b.tube((dx - 1.35, side * 5.26, +1.55), (dx + 1.35, side * 5.26, +1.55), 0.075, "aw_pipe_coolant_cyan", segs=12)
            b.tube((dx - 1.35, side * 5.26, +1.85), (dx + 1.35, side * 5.26, +1.85), 0.075, "aw_pipe_power_amber", segs=12)

    b.chamfer_box((+4.4, 0.0, +3.08), (12.8, 10.2, 0.38), cut=0.06, mat="aw_hull_tactical_charcoal", bucket="heavy")
    for side in (-1.0, +1.0):
        b.chamfer_box((-15.50, side * 3.72, +1.50), (0.48, 2.55, 3.25), cut=0.06, mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.chamfer_box((-15.50, 0.0, +3.18), (0.56, 9.80, 0.52), cut=0.08, mat="aw_hull_battleship_grey", bucket="heavy")
    b.stencil_quad((-15.80, 0.0, +3.18), 3.60, 0.22, region="hazard_chevrons", facing="-X")

    # 2. TWIN UNDERSLUNG ARTICULATED HYDRAULIC SALVAGE GRAPPLER & PLASMA-CUTTER ARMS
    for side in (-1.0, +1.0):
        sy = side * 2.85
        b.cylinder((+10.80, sy, -1.18), 0.78, 0.72, "aw_hull_battleship_grey", segs=22, bucket="heavy")
        b.ring((+10.80, sy, -1.52), 0.84, 0.62, 0.14, "aw_accent_champagne_bronze", segs=22, bucket="mech")

        p_sh = (+10.80, sy, -1.48)
        p_el = (+14.85, sy + side * 0.72, -1.96)
        p_wr = (+17.75, sy + side * 0.25, -1.35)
        b.beam(p_sh, p_el, 0.42, 0.50, "aw_hull_battleship_grey", bucket="heavy")
        b.beam((+11.20, sy, -0.96), (+13.95, sy + side * 0.56, -1.54), 0.16, 0.16, "aw_hull_tactical_charcoal", bucket="mech")
        b.cylinder((+13.20, sy + side * 0.42, -1.38), 0.068, 2.20, "aw_chrome_rod", segs=14, bucket="smooth",
                   rot=(0.0, math.pi * 0.5 + 0.18, side * 0.16))
        b.cylinder(p_el, 0.34, 0.68, "aw_hull_tactical_charcoal", segs=18, bucket="heavy", rot=(math.pi * 0.5, 0.0, 0.0))
        b.cylinder(p_el, 0.18, 0.78, "aw_accent_champagne_bronze", segs=16, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))

        b.beam(p_el, p_wr, 0.34, 0.38, "aw_hull_pearl_titanium", bucket="heavy")
        b.beam((+15.20, sy + side * 0.68, -2.28), (+17.20, sy + side * 0.36, -1.78), 0.11, 0.11, "aw_chrome_rod", bucket="mech")
        b.cylinder(p_wr, 0.28, 0.52, "aw_hull_tactical_charcoal", segs=18, bucket="heavy", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((p_wr[0] + 0.24, p_wr[1], p_wr[2]), 0.32, 0.20, 0.10, "aw_accent_champagne_bronze", segs=18, bucket="mech",
               rot=(0.0, math.pi * 0.5, 0.0))

        if side > 0:
            for ang_d in (0.0, 120.0, 240.0):
                ar = math.radians(ang_d)
                cy, cz = math.cos(ar) * 0.24, math.sin(ar) * 0.24
                j0 = (p_wr[0] + 0.28, p_wr[1] + cy, p_wr[2] + cz)
                j1 = (p_wr[0] + 0.92, p_wr[1] + cy * 1.95, p_wr[2] + cz * 1.95)
                j2 = (p_wr[0] + 1.48, p_wr[1] + cy * 0.85, p_wr[2] + cz * 0.85)
                b.beam(j0, j1, 0.11, 0.14, "aw_hull_battleship_grey", bucket="mech")
                b.beam(j1, j2, 0.09, 0.12, "aw_titanium_bare", bucket="mech")
            b.cylinder((p_wr[0] + 0.32, p_wr[1], p_wr[2]), 0.14, 0.08, "aw_emi_warm_cove", segs=16, bucket="raw",
                       rot=(0.0, math.pi * 0.5, 0.0))
        else:
            b.chamfer_box((p_wr[0] + 0.58, p_wr[1], p_wr[2]), (0.95, 0.56, 0.52), cut=0.10,
                          mat="aw_hull_battleship_grey", bucket="heavy")
            b.cylinder((p_wr[0] + 1.18, p_wr[1], p_wr[2]), 0.16, 0.55, "aw_titanium_heatblued", segs=18, bucket="mech",
                       rot=(0.0, math.pi * 0.5, 0.0))
            b.ring((p_wr[0] + 1.46, p_wr[1], p_wr[2]), 0.20, 0.11, 0.10, "aw_accent_champagne_bronze", segs=18, bucket="fine",
                   rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((p_wr[0] + 1.44, p_wr[1], p_wr[2]), 0.10, 0.05, "aw_emi_cyan_holo", segs=16, bucket="raw",
                       rot=(0.0, math.pi * 0.5, 0.0))

    # 3. LOWERED AFT VENTRAL CARGO & SALVAGE LOADING RAMP
    p_hinge = Vector((-15.50, 0.0, -0.06))
    p_tip = Vector((-21.65, 0.0, GROUND_Z + 0.08))
    d_ramp = p_tip - p_hinge
    ramp_len = d_ramp.length
    ramp_pitch = math.atan2(d_ramp.z, -d_ramp.x)
    ramp_mid = (p_hinge + p_tip) * 0.5
    b.push_tr((ramp_mid.x, ramp_mid.y, ramp_mid.z), (0.0, ramp_pitch, 0.0))
    b.chamfer_box((0.0, 0.0, 0.0), (ramp_len, 4.45, 0.18), cut=0.04, mat="aw_deck_titanium_plate", bucket="heavy")
    n_cleats = 12
    for ci in range(n_cleats):
        cx = -ramp_len * 0.44 + ci * (ramp_len * 0.88 / max(1, n_cleats - 1))
        b.box((cx, 0.0, +0.105), (0.14, 3.85, 0.032), "aw_hull_tactical_charcoal", bucket="fine")
    for sy_curb in (-2.12, +2.12):
        b.chamfer_box((0.0, sy_curb, +0.14), (ramp_len * 0.96, 0.22, 0.26), cut=0.04,
                      mat="aw_hull_battleship_grey", bucket="mech")
        b.box((0.0, sy_curb * 0.95, +0.28), (ramp_len * 0.90, 0.05, 0.025), "aw_accent_champagne_bronze", bucket="fine")
    b.pop_xform()
    for sy_p in (-2.28, +2.28):
        b.beam((-15.55, sy_p, +2.35), (-18.60, sy_p, -1.65), 0.11, 0.11, "aw_chrome_rod", bucket="mech")
        b.beam((-15.55, sy_p, +2.35), (-16.85, sy_p, +0.62), 0.19, 0.19, "aw_hull_tactical_charcoal", bucket="mech")

    # 4. REINFORCED QUAD LANDING GEAR SPONSON HOUSINGS
    for gx, gy in ((+7.8, +5.8), (+7.8, -5.8), (-11.2, +6.3), (-11.2, -6.3)):
        b.chamfer_box((gx, gy, +1.05), (3.65, 2.55, 2.35), cut=0.28, mat="aw_hull_battleship_grey", bucket="heavy")
        b.chamfer_box((gx, gy, -0.18), (3.10, 2.25, 0.42), cut=0.24, mat="aw_hull_tactical_charcoal", bucket="heavy")
        b.beam((gx, gy * 0.72, +0.35), (gx, gy, +0.35), 0.55, 0.55, "aw_titanium_bare", bucket="heavy")


# ---------------------------------------------------------------------------
# 4. TWIN SWEPT OUTRIGGER PARABOLIC-HOOD FRIGATE ENGINE PYLONS & STERN SPINE
# ---------------------------------------------------------------------------

def _build_outrigger_nacelle_pylons_and_stern(b: SovereignV6Builder) -> None:
    """Sculpts Sovereign V6's dramatic swept outrigger stern pylons carrying the Twin Parabolic
    Ion Drive Nacelles at Y = +/-11.65 m with recessed conduit collars & heat-blued stern thrusters!"""
    tail_secs = [
        [(-19.2, -5.6, +3.05), (-19.2, -7.8, +4.45), (-19.2, -4.8, +6.85), (-19.2, 0.0, +7.25),
         (-19.2, +4.8, +6.85), (-19.2, +7.8, +4.45), (-19.2, +5.6, +3.05)],
        [(-22.2, -3.4, +3.65), (-22.2, -4.6, +4.65), (-22.2, -2.9, +6.15), (-22.2, 0.0, +6.45),
         (-22.2, +2.9, +6.15), (-22.2, +4.6, +4.65), (-22.2, +3.4, +3.65)],
    ]
    b.loft_sections(tail_secs, mat="aw_hull_battleship_grey", bucket="heavy", cap_start=True, cap_end=True)
    for sy_v in (-1.65, +1.65):
        b.ring((-22.35, sy_v, +4.85), 0.92, 0.62, 0.48, "aw_titanium_heatblued", segs=24, bucket="heavy",
               rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((-22.20, sy_v, +4.85), 0.56, 0.14, "aw_emi_ion_cobalt", segs=22, bucket="raw",
                   rot=(0.0, math.pi * 0.5, 0.0))

    for side in (-1.0, +1.0):
        pylon_secs = [
            [
                (-12.2, side * 6.00, +4.60), (-15.8, side * 6.00, +6.25),
                (-19.8, side * 6.00, +5.15), (-15.8, side * 6.00, +3.75),
            ],
            [
                (-14.0, side * 8.85, +4.95), (-16.8, side * 8.85, +6.20),
                (-20.6, side * 8.85, +5.25), (-16.8, side * 8.85, +4.10),
            ],
            [
                (-15.6, side * 11.40, +5.05), (-17.8, side * 11.40, +6.05),
                (-21.2, side * 11.40, +5.10), (-17.8, side * 11.40, +4.20),
            ],
        ]
        b.loft_sections(
            pylon_secs if side < 0 else [list(reversed(s)) for s in pylon_secs],
            mat="aw_hull_pearl_titanium",
            bucket="heavy",
            cap_start=True,
            cap_end=True,
        )
        b.beam((-12.2, side * 6.00, +4.60), (-15.6, side * 11.40, +5.05), 0.24, 0.28,
               "aw_accent_champagne_bronze", bucket="heavy")
        b.beam((-15.0, side * 5.20, +2.65), (-17.8, side * 11.40, +4.05), 0.42, 0.52,
               "aw_hull_tactical_charcoal", bucket="heavy")
        nc_y = side * 11.65
        nc_z = +5.25
        nose_secs = [
            [
                (-17.4, nc_y - 2.15, nc_z - 1.65), (-17.4, nc_y + 2.15, nc_z - 1.65),
                (-17.4, nc_y + 2.45, nc_z + 0.15), (-17.4, nc_y + 1.85, nc_z + 1.95),
                (-17.4, nc_y - 1.85, nc_z + 1.95), (-17.4, nc_y - 2.45, nc_z + 0.15),
            ],
            [
                (-14.6, nc_y - 1.65, nc_z - 1.25), (-14.6, nc_y + 1.65, nc_z - 1.25),
                (-14.6, nc_y + 1.95, nc_z + 0.15), (-14.6, nc_y + 1.45, nc_z + 1.55),
                (-14.6, nc_y - 1.45, nc_z + 1.55), (-14.6, nc_y - 1.95, nc_z + 0.15),
            ],
            [
                (-12.6, nc_y - 0.85, nc_z - 0.65), (-12.6, nc_y + 0.85, nc_z - 0.65),
                (-12.6, nc_y + 1.05, nc_z + 0.10), (-12.6, nc_y + 0.72, nc_z + 0.82),
                (-12.6, nc_y - 0.72, nc_z + 0.82), (-12.6, nc_y - 1.05, nc_z + 0.10),
            ],
        ]
        b.loft_sections(nose_secs, mat="aw_hull_pearl_titanium", bucket="smooth", cap_start=True, cap_end=True)
        b.ring((-12.55, nc_y, nc_z + 0.10), 0.92, 0.56, 0.34, "aw_hull_tactical_charcoal", segs=22, bucket="heavy",
               rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((-12.38, nc_y, nc_z + 0.10), 0.98, 0.88, 0.14, "aw_accent_champagne_bronze", segs=22, bucket="mech",
               rot=(0.0, math.pi * 0.5, 0.0))
        b.box((-15.4, nc_y + side * 2.08, nc_z + 0.35), (2.40, 0.05, 0.48), "aw_accent_deep_teal", bucket="fine")


# ---------------------------------------------------------------------------
# 5. INTERIOR ARCHITECTURAL ALCOVE CHEEKS & SEALED BULKHEADS
# ---------------------------------------------------------------------------

def _build_interior_architectural_seals(b: SovereignV6Builder) -> None:
    """Seals Officers' Mess, Captain's Ready Room & 2-Story Reactor Engineering Bay alcoves cleanly."""
    for rx in (+2.02, +5.98):
        b.chamfer_box((rx, +3.35, UPPER_DECK_Z + 1.64), (0.22, 2.75, 3.30), cut=0.03,
                      mat="aw_int_slate_frame", bucket="heavy")
    b.chamfer_box((+4.00, +3.35, UPPER_DECK_Z + 3.24), (4.20, 2.75, 0.22), cut=0.03,
                  mat="aw_int_slate_frame", bucket="heavy")

    for rx in (+2.02, +5.98):
        b.chamfer_box((rx, -3.35, UPPER_DECK_Z + 1.64), (0.22, 2.75, 3.30), cut=0.03,
                      mat="aw_int_slate_frame", bucket="heavy")
    b.chamfer_box((+4.00, -3.35, UPPER_DECK_Z + 3.24), (4.20, 2.75, 0.22), cut=0.03,
                  mat="aw_int_slate_frame", bucket="heavy")
    b.chamfer_box((+0.30, -3.22, UPPER_DECK_Z + 1.64), (3.40, 0.24, 3.30), cut=0.03,
                  mat="aw_int_slate_frame", bucket="heavy")
    b.chamfer_box((+8.00, -2.85, UPPER_DECK_Z + 1.64), (3.80, 0.24, 3.30), cut=0.03,
                  mat="aw_int_slate_frame", bucket="heavy")

    for side in (-1.0, +1.0):
        b.chamfer_box((-8.5, side * 3.45, -0.09), (13.0, 2.95, 0.18), cut=0.03,
                      mat="aw_deck_titanium_plate", bucket="plate")
    for side in (-1.0, +1.0):
        b.chamfer_box((-8.5, side * 4.35, UPPER_DECK_Z - 0.10), (12.8, 1.35, 0.20), cut=0.03,
                      mat="aw_deck_titanium_plate", bucket="plate")
    b.chamfer_box((-2.05, 0.0, +1.62), (0.32, 9.80, 3.30), cut=0.05, mat="aw_int_slate_frame", bucket="heavy")


# ---------------------------------------------------------------------------
# Aurelian Works Modular Kit Mesh Cache & Spawner
# ---------------------------------------------------------------------------

def _get_aw_mesh(
    part_id: str,
    aw_mats: dict[str, bpy.types.Material],
    cache: dict[str, bpy.types.Mesh],
) -> bpy.types.Mesh:
    key = f"sov6_aw__{part_id}"
    m = cache.get(key)
    if m is not None:
        return m
    obj, _sockets = build_aw_part(part_id, mats=aw_mats, livery="standard")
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
    obj.scale = (scale, scale, scale) if isinstance(scale, (int, float)) else tuple(float(s) for s in scale)
    return obj


def _ground_object_z(obj: bpy.types.Object, target_z: float) -> None:
    bpy.context.view_layer.update()
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    min_z = min(v.z for v in corners)
    obj.location.z += target_z - min_z


# ---------------------------------------------------------------------------
# Master Assembly: Sovereign V6 GLB + Clearcoat=0 & Bridge BVH Audits + Report
# ---------------------------------------------------------------------------

def build_sovereign_v6_scene(
    scene: bpy.types.Scene,
    kit_cache: dict[str, bpy.types.Mesh] | None = None,
    export_glb: bool = True,
    out_dir: str = SOVEREIGN_V6_OUT_DIR,
) -> tuple[list[bpy.types.Object], dict[str, Any]]:
    """Assembles Sovereign V6 (Polaris-grade 4K Aurelian Asymmetric Salvage Frigate + 42 sc_ext_* GLBs)."""
    os.makedirs(out_dir, exist_ok=True)
    aw_mats, sc_mats = build_sovereign_v6_materials(out_dir)
    if kit_cache is None:
        kit_cache = {}

    objs: list[bpy.types.Object] = []
    used_aw_parts: set[str] = set()
    used_sc_parts: dict[str, int] = {}

    # 1. Sculpted Broad Curved Saucer (w/ Carved Cutout Bays!) + Salvage Keel + Offset Bridge + Pylons
    b = SovereignV6Builder("sovereign_v6_hull_exterior")
    _build_curved_saucer_upper_carapace(b)
    _build_asymmetric_bow_bridge_and_prow(b)
    _build_recessed_salvage_keel_and_arms(b)
    _build_outrigger_nacelle_pylons_and_stern(b)
    _build_interior_architectural_seals(b)
    hull_obj = b.finish(aw_mats)
    objs.append(hull_obj)

    # Build exact BVH of sculpted frigate hull for zero-gap surface-normal snapping!
    hull_bvh = build_mesh_bvh(hull_obj)

    def place_aw(
        pid: str,
        name: str,
        pos: tuple[float, float, float],
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = 1.0,
    ) -> bpy.types.Object:
        used_aw_parts.add(pid)
        mesh = _get_aw_mesh(pid, aw_mats, kit_cache)
        ob = _spawn(scene, mesh, f"sov6_{name}", pos, rot_deg, scale)
        objs.append(ob)
        return ob

    sc_greeble_count = 0

    def place_sc_direct(
        pid: str,
        name: str,
        pos: tuple[float, float, float],
        normal: tuple[float, float, float] = (0.0, 0.0, 1.0),
        fwd: tuple[float, float, float] = (1.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = 1.0,
        sink: float = 0.015,
    ) -> bpy.types.Object:
        nonlocal sc_greeble_count
        mesh = load_sc_ext_glb_mesh(pid, sc_mats, kit_cache, prefix="sov6_sc")
        ob = place_sc_greeble_on_surface(
            scene, mesh, f"sov6_sc_{name}", pos, normal=normal, forward_hint=fwd, scale=scale, sink=sink
        )
        objs.append(ob)
        sc_greeble_count += 1
        used_sc_parts[pid] = used_sc_parts.get(pid, 0) + 1
        return ob

    def snap_sc(
        pid: str,
        name: str,
        ray_origin: tuple[float, float, float],
        ray_dir: tuple[float, float, float],
        scale: float | tuple[float, float, float] = 1.0,
        z_ratio: float = 0.36,
        fwd_hint: tuple[float, float, float] = (1.0, 0.0, 0.0),
        yaw_deg: float = 0.0,
        sink: float = 0.045,
    ) -> bpy.types.Object | None:
        nonlocal sc_greeble_count
        ob = snap_sc_ext_on_bvh(
            scene, hull_bvh, pid, f"sov6_sc_{name}", sc_mats, kit_cache,
            ray_origin=ray_origin, ray_dir=ray_dir, scale=scale, z_ratio=z_ratio,
            fwd_hint=fwd_hint, yaw_deg=yaw_deg, sink=sink, prefix="sov6_sc",
        )
        if ob is not None:
            objs.append(ob)
            sc_greeble_count += 1
            used_sc_parts[pid] = used_sc_parts.get(pid, 0) + 1
        return ob

    # ==================================================================
    # 2. TRACK S5 FLUSH & RECESSED 3D SURFACE GRANULARITY (42 `sc_ext_*` GLBs!)
    #    FLUSH & RECESSED RELIEF LAW:
    #      - Carved recessed spine trench, split-carapace curved saucer cutout pockets,
    #        recessed bridge roof channel, keel conduit trenches & pylon troughs!
    #      - Mechanical trusses/pipes/cooling slits/vents/RCS sit FLUSH (+/-2-5 cm) with
    #        internals BELOW hull skin; armor plates/hatches/AESA compressed Z (0.26-0.44x)!
    # ==================================================================

    # A. CARVED CENTRAL DORSAL MACHINERY & RADIATOR SPINE CHANNEL (4 assemblies — follows curved crown!)
    snap_sc("sc_ext_vent_exhaust_grille_2m", "spine_vent_fwd",    (+7.65, 0.0, +12.5), (0, 0, -1), scale=(1.05, 1.35, 0.56), sink=0.015)
    snap_sc("sc_ext_dorsal_pipe_trench_4m",  "spine_pipe_mid",    (-0.60, 0.0, +12.5), (0, 0, -1), scale=(1.18, 1.48, 0.56), sink=0.015)
    snap_sc("sc_ext_truss_cutout_bay_4m",    "spine_truss_aft",   (-11.05, 0.0, +12.5), (0, 0, -1), scale=(1.12, 1.38, 0.54), sink=0.015)
    snap_sc("sc_ext_cooling_slit_trench_4m", "spine_cool_stern",  (-15.50, 0.0, +12.5), (0, 0, -1), scale=(0.94, 1.55, 0.58), sink=0.018)

    # B. SPLIT-CARAPACE CARVED RECESSED CURVED SAUCER POCKETS (8 assemblies — Port & Starboard!)
    # Dropped dead-center INSIDE our physically split warm-chalk saucer cutout bays (u in [0.52, 0.72])!
    # Raycast lands directly on the recessed `aw_armor_carbon` pocket floor (-0.24 m below chalk rim) so
    # the Warren trusses & warm-amber cooling slits sit FLUSH with the curved chalk carapace & recessed BELOW it!
    for sy, tag in ((+1.0, "port"), (-1.0, "stbd")):
        # Bay #3 forward carved saucer shoulder pocket (X = 0.0, u=0.62 -> Y ~ +/-8.4, Z ~ 7.8): Recessed Warren Truss Cutout!
        snap_sc("sc_ext_truss_cutout_bay_4m",    f"saucer_b3_truss_{tag}",
                (+0.00, sy * 11.5, +11.8), (0.0, -sy * 0.615, -0.788),
                scale=(1.08, 1.56, 0.62), sink=0.015)
        # Bay #2 aft carved saucer shoulder pocket (X = -9.2, u=0.62 -> Y ~ +/-8.4, Z ~ 7.7): Recessed Amber Cooling Slit Trench!
        snap_sc("sc_ext_cooling_slit_trench_4m", f"saucer_b2_cool_{tag}",
                (-9.20, sy * 11.5, +11.8), (0.0, -sy * 0.615, -0.788),
                scale=(1.12, 2.05, 0.66), sink=0.015)
        # Bay #4 forward saucer shoulder: Flush compressed service bay hatch!
        snap_sc("sc_ext_service_bay_hatch_2m",   f"saucer_b4_hatch_{tag}",
                (+7.20, sy * 10.2, +11.8), (0.0, -sy * 0.56, -0.83),
                scale=(1.25, 1.15, 0.34), sink=0.040)
        # Bay #1 aft saucer shoulder: Recessed auxiliary vent exhaust grille!
        snap_sc("sc_ext_vent_exhaust_grille_2m", f"saucer_b1_vent_{tag}",
                (-16.10, sy * 9.5, +11.5), (0.0, -sy * 0.56, -0.83),
                scale=(1.22, 1.25, 0.42), sink=0.056)

    # C. CURVED SAUCER RIB ARMOR, CHINES, CHAFF & NAV SLITS (8 assemblies — razor-flush Z=0.24-0.38x!)
    for sy, tag in ((+1.0, "port"), (-1.0, "stbd")):
        # Low-profile armor notch rib aligned purposefully along the saucer mid-rib valley
        snap_sc("sc_ext_armor_notch_rib_3m",     f"saucer_rib_fore_{tag}",
                (+3.70, sy * 11.2, +12.5), (0.0, -sy * 0.58, -0.81),
                scale=(0.94, 0.80, 0.26), yaw_deg=90.0, sink=0.066)
        # Razor-flush stepped glacis plate aligned cleanly on lower Bay #3 warm-chalk flank (zero lifted corners!)
        snap_sc("sc_ext_stepped_glacis_plate_4m", f"saucer_glacis_{tag}",
                (-0.40, sy * 15.0, +8.4), (0.0, -sy * 0.85, -0.52),
                scale=(0.92, 0.62, 0.24), sink=0.068)
        # Deeply recessed chaff/flare countermeasure pod tucked on aft saucer upper terrace!
        snap_sc("sc_ext_chaff_flare_dispenser_1m", f"saucer_chaff_{tag}",
                (-17.20, sy * 4.2, +13.5), (0.0, -sy * 0.20, -0.98),
                scale=(1.15, 1.15, 0.38), sink=0.056)
        # Flush saucer flank linear RCS maneuvering pocket along forward equator shoulder!
        snap_sc("sc_ext_rcs_linear_bank_2m",     f"saucer_rcs_eq_{tag}",
                (+8.80, sy * 15.5, +4.40), (0.0, -sy, 0.0),
                scale=(1.12, 1.00, 0.42), sink=0.052)

    # D. OFFSET STARBOARD BRIDGE ROOF CHANNEL, BRIDGE SHOULDER & PORT SENSOR PROW (10 assemblies!)
    # Recessed inside carved Bridge Roof channel (snapped directly onto exact sloping roof trench bed!)
    snap_sc("sc_ext_dorsal_pipe_trench_4m",            "bridge_roof_pipe",  (+15.65, BRIDGE_CY, +11.0), (0, 0, -1), scale=(1.16, 1.10, 0.44), sink=0.014)
    snap_sc("sc_ext_phased_radar_plate_2m",            "bridge_roof_aesa",  (+19.25, BRIDGE_CY, +11.0), (0, 0, -1), scale=(1.02, 0.90, 0.24), sink=0.036)
    snap_sc("sc_ext_comms_needle_array_3m",            "bridge_comms_in",   (+13.20, BRIDGE_CY + 1.55, +11.0), (0, 0, -1), scale=(0.88, 0.88, 0.56), sink=0.042)
    # Deeply recessed Bridge Starboard cheek RCS quad pocket + low-profile chine edge rib + amber nav slit
    snap_sc("sc_ext_rcs_quad_cluster_1m",              "bridge_rcs_stbd",   (+16.85, BRIDGE_CY - 9.0, +4.95), (0, +1, 0), scale=(0.95, 0.95, 0.44), sink=0.088)
    snap_sc("sc_ext_chine_edge_rib_4m",                "bridge_chine_stbd", (+14.20, BRIDGE_CY - 9.0, +2.95), (0, +1, +0.25), scale=(1.15, 0.85, 0.34), sink=0.056)
    snap_sc("sc_ext_slit_nav_light_amber_1m",          "bridge_slit_brow",  (+21.20, BRIDGE_CY - 4.4, +10.0), (0, 0, -1), scale=(0.92, 0.92, 0.34), sink=0.036)
    # Tucked chin EO/IR salvage inspection optical blister underneath cantilevered Bridge Wing chin!
    snap_sc("sc_ext_optical_sensor_blister_1m",        "bridge_chin_eoir",  (+19.20, BRIDGE_CY, -0.5), (0, 0, +1), scale=(1.15, 1.15, 0.62), sink=0.045)
    # Balancing Port Gravimetric Sensor Prow: recessed CIWS collar, flush AESA array & deeply sunk RCS pocket!
    snap_sc("sc_ext_hardpoint_recess_collar_2m",       "port_ciws_collar",  (+15.40, +5.10, +10.0), (0, 0, -1), scale=(1.12, 1.12, 0.44), sink=0.048)
    snap_sc("sc_ext_phased_radar_plate_2m",            "port_prow_aesa",    (+12.80, +5.10, +10.5), (0, 0, -1), scale=(1.12, 1.15, 0.26), sink=0.040)
    snap_sc("sc_ext_rcs_quad_cluster_1m",              "port_prow_rcs",     (+17.20, +10.5, +4.45), (0, -1, 0), scale=(0.95, 0.95, 0.44), sink=0.088)

    # E. RECESSED SALVAGE KEEL CONDUIT TRENCHES & OUTRIGGER NACELLE PYLONS (12 assemblies!)
    for sy, tag in ((+1.0, "port"), (-1.0, "stbd")):
        # Keel flank recessed ventral manifold & conduit bay seated directly on recessed keel bulkhead BEHIND X-trusses!
        place_sc_direct("sc_ext_ventral_manifold_bay_3m", f"keel_manifold_{tag}",
                        (-5.25, sy * 5.18, +1.45), normal=(0.0, sy, 0.0), fwd=(1.0, 0.0, 0.0),
                        scale=(0.98, 0.96, 0.36), sink=0.042)
        # Keel forward salvage rigging tie/hoist lug near articulated grappler shoulders!
        snap_sc("sc_ext_cargo_tie_hoist_lug_1m",       f"keel_hoist_{tag}",
                (+11.80, sy * 8.5, +1.40), (0, -sy, 0), scale=(1.05, 1.05, 0.48), sink=0.048)
        # Outrigger Swept Nacelle Pylon: recessed dorsal fuel/power pipe trench running from core to ion drive!
        snap_sc("sc_ext_dorsal_pipe_trench_4m",        f"pylon_pipe_{tag}",
                (-16.80, sy * 8.85, +10.5), (0, 0, -1), scale=(1.05, 0.92, 0.42), yaw_deg=sy * -62.0, sink=0.056)
        # Outrigger Parabolic Engine Nacelle cowl: flush intake louver cheek, recessed aft RCS & wingtip nav slit!
        snap_sc("sc_ext_intake_louver_cheek_3m",       f"nac_louver_{tag}",
                (-15.60, sy * 16.5, +5.40), (0, -sy, 0), scale=(0.92, 0.88, 0.32), sink=0.056)
        snap_sc("sc_ext_rcs_quad_cluster_1m",          f"nac_rcs_{tag}",
                (-17.00, sy * 11.65, +11.0), (0, 0, -1), scale=(0.95, 0.95, 0.42), sink=0.072)
        snap_sc("sc_ext_slit_nav_light_red_green_1m",  f"nac_nav_{tag}",
                (-14.20, sy * 16.5, +5.35), (0, -sy, 0), scale=(0.96, 0.96, 0.34), sink=0.036)

    # ==================================================================
    # 3. AURELIAN WORKS EXTERIOR NAVAL HARDWARE (`aw_ext_*`)
    # ==================================================================
    place_aw("aw_ext_capital_ion_drive_block", "engine_nacelle_port", (-20.40, +11.65, +3.15), (0, 0, 0), 1.38)
    place_aw("aw_ext_capital_ion_drive_block", "engine_nacelle_stbd", (-20.40, -11.65, +3.15), (0, 0, 0), 1.38)

    place_aw("aw_ext_heavy_naval_turret_s5",   "dorsal_railgun_turret", (-5.80, +0.55, +9.06), (0, 0, -14), 0.84)
    place_aw("aw_ext_conning_tower_radar_mast", "aft_sensor_mast",     (-10.40, -4.85, +8.08), (0, 0, 0), 0.88)

    place_aw("aw_ext_escape_pod_launch_bank",      "port_escape_pods",  (+11.80, +8.45, +4.05), (0, 0, 166), 0.96)
    place_aw("aw_ext_ciws_point_defense_turret",   "port_bow_ciws",     (+15.40, +5.10, +6.42), (0, 0, -12), 0.94)
    place_aw("aw_ext_prow_approach_chevron_block", "prow_chevron_arch", (+12.40, +0.45, +2.85), (0, 0, -90), 0.92)

    place_aw("aw_ext_vls_torpedo_silo_bay",    "dorsal_vls_probes", (+4.20,  0.00, +8.48), (0, 0, 0),   0.82)
    place_aw("aw_ext_naval_docking_umbilical", "port_docking_ring", (-1.00, +11.95, +4.85), (-90, 0, 0), 0.86)
    place_aw("aw_ext_belt_armor_plate_4m",     "belt_armor_stbd",   (+1.80, -5.08, +1.55), (+90, 0, 0), 0.78)
    place_aw("aw_ext_belt_armor_plate_4m",     "belt_armor_port",   (+1.80, +5.08, +1.55), (-90, 0, 0), 0.78)

    # Heavy Articulated Quad Landing Struts planted 100% FLUSH on Concrete Tarmac at Z = -3.400 m!
    for lname, lx, ly, lrot in (
        ("gear_fore_port",  +7.80, +5.80,  (0, 0, 0)),
        ("gear_fore_stbd",  +7.80, -5.80,  (0, 0, 180)),
        ("gear_aft_port",  -11.20, +6.30,  (0, 0, 0)),
        ("gear_aft_stbd",  -11.20, -6.30,  (0, 0, 180)),
    ):
        lg = place_aw("aw_ext_capital_landing_strut", lname, (lx, ly, GROUND_Z), lrot, 0.98)
        _ground_object_z(lg, GROUND_Z)

    # ==================================================================
    # 4. OFFSET STARBOARD PANORAMIC COMMAND BRIDGE (`aw_bridge_*`, Z = +3.30 m!)
    # ==================================================================
    arc_cx, arc_cy, arc_r = +16.40, BRIDGE_CY, 5.52
    for idx_w, ang_d in enumerate((-72.0, -36.0, 0.0, +36.0)):
        ar = math.radians(ang_d)
        wx = arc_cx + math.cos(ar) * arc_r
        wy = arc_cy + math.sin(ar) * arc_r
        place_aw("aw_bridge_panoramic_mullion_bay", f"bridge_win_{idx_w}", (wx, wy, UPPER_DECK_Z),
                 (0.0, 0.0, -90.0 + ang_d), 1.0)

    place_aw("aw_int_naval_deck_grate_4m",    "bridge_deck_aft", (+14.8, BRIDGE_CY, UPPER_DECK_Z))
    place_aw("aw_int_naval_deck_grate_4m",    "bridge_deck_fwd", (+18.8, BRIDGE_CY, UPPER_DECK_Z))
    place_aw("aw_int_vaulted_ceiling_bay_4m", "bridge_ceil_aft", (+14.8, BRIDGE_CY, UPPER_DECK_Z))
    place_aw("aw_int_vaulted_ceiling_bay_4m", "bridge_ceil_fwd", (+18.8, BRIDGE_CY, UPPER_DECK_Z))

    place_aw("aw_bridge_fleet_holo_table",    "bridge_holo_table",  (+16.85, BRIDGE_CY,        UPPER_DECK_Z), (0, 0, -72))
    place_aw("aw_bridge_captains_throne",     "bridge_capt_throne", (+14.25, BRIDGE_CY - 1.10, UPPER_DECK_Z), (0, 0, -72))
    place_aw("aw_bridge_helm_station_wrap",   "bridge_helm_wrap",   (+19.55, BRIDGE_CY,        UPPER_DECK_Z), (0, 0, -90))
    place_aw("aw_bridge_cic_weapons_console", "bridge_cic_port",    (+18.20, BRIDGE_CY + 2.45, UPPER_DECK_Z), (0, 0, -122))
    place_aw("aw_bridge_cic_weapons_console", "bridge_cic_stbd",    (+18.20, BRIDGE_CY - 2.45, UPPER_DECK_Z), (0, 0, -58))
    place_aw("aw_bridge_overhead_status_bar", "bridge_status_bar",  (+19.50, BRIDGE_CY,        UPPER_DECK_Z + 2.74), (0, 0, -90))
    place_aw("aw_sys_cic_server_bank_s3",     "bridge_cic_servers", (+12.15, BRIDGE_CY - 3.85, UPPER_DECK_Z), (0, 0, -90))

    # ==================================================================
    # 5. MAIN UPPER DECK CORRIDOR, OFFICERS' MESS & CAPTAIN'S READY ROOM
    # ==================================================================
    for cx in (+0.0, +4.0, +8.0):
        place_aw("aw_int_naval_deck_grate_4m",    f"spine_floor_{cx:+.0f}", (cx, 0.0, UPPER_DECK_Z))
        place_aw("aw_int_vaulted_ceiling_bay_4m", f"spine_ceil_{cx:+.0f}",  (cx, 0.0, UPPER_DECK_Z))

    place_aw("aw_int_naval_corridor_wall_4m",  "corr_wall_port_aft", (+0.0, +2.00, UPPER_DECK_Z))
    place_aw("aw_int_officers_mess_lounge_4m", "officers_mess",      (+4.0, +3.18, UPPER_DECK_Z))
    place_aw("aw_int_naval_corridor_wall_4m",  "corr_wall_port_fwd", (+8.0, +2.00, UPPER_DECK_Z))

    place_aw("aw_sys_life_support_plant_s3",    "bay_life_support",    (+0.45, -2.42, UPPER_DECK_Z), (0, 0, 180))
    place_aw("aw_int_captains_ready_room_4m",   "captains_ready_room", (+4.00, -3.12, UPPER_DECK_Z), (0, 0, 180))
    place_aw("aw_sys_breaker_switchboard_s3",   "bay_switchboard",     (+7.85, -2.04, UPPER_DECK_Z), (0, 0, 180))
    place_aw("aw_sys_capital_conduit_trunk_4m", "corr_trunk_aft",      (+0.00, -2.05, UPPER_DECK_Z + 2.66), (0, 0, 180))
    place_aw("aw_sys_capital_conduit_trunk_4m", "corr_trunk_fwd",      (+8.00, -2.05, UPPER_DECK_Z + 2.66), (0, 0, 180))

    place_aw("aw_int_armored_blast_bulkhead_4m", "bulkhead_eng_mezz",   (-2.05, 0.0, UPPER_DECK_Z))
    place_aw("aw_int_armored_blast_bulkhead_4m", "bulkhead_bridge_fwd", (+10.10, 0.0, UPPER_DECK_Z))

    # ==================================================================
    # 6. 2-STORY ENGINEERING & PARABOLIC REACTOR CATHEDRAL
    # ==================================================================
    for ex in (-4.5, -8.5, -12.5):
        place_aw("aw_int_naval_deck_grate_4m", f"eng_floor_{ex:+.0f}", (ex, 0.0, LOWER_DECK_Z))

    place_aw("aw_sys_reactor_cathedral_s3",    "reactor_cathedral_s3", (-10.65, +0.35, LOWER_DECK_Z), (0, 0, 18))
    place_aw("aw_sys_jump_drive_cathedral_s3", "jump_drive_s3",        (-11.40, -3.15, LOWER_DECK_Z), (0, 0, +62))
    place_aw("aw_sys_engine_control_console",  "engine_ctrl_console",  (-6.60,  +1.35, LOWER_DECK_Z), (0, 0, +114))

    place_aw("aw_sys_shield_array_s3",         "bay_shield_s3",      (-5.20,  +4.42, LOWER_DECK_Z), (0, 0, 0))
    place_aw("aw_sys_cryo_chiller_bank_s3",    "bay_cryo_s3",        (-8.00,  +4.42, LOWER_DECK_Z), (0, 0, 0))
    place_aw("aw_sys_turret_capacitor_s3",     "bay_capacitor_s3",   (-10.80, +4.42, LOWER_DECK_Z), (0, 0, 0))
    place_aw("aw_sys_capital_conduit_trunk_4m", "eng_trunk_port_1",  (-6.00,  +4.78, +3.12), (0, 0, 0))
    place_aw("aw_sys_capital_conduit_trunk_4m", "eng_trunk_port_2",  (-10.00, +4.78, +3.12), (0, 0, 0))

    for mx in (-5.5, -9.5, -13.0):
        place_aw("aw_int_naval_corridor_wall_4m", f"eng_up_wall_p_{mx:+.0f}", (mx, +4.82, UPPER_DECK_Z), (0, 0, 0))
        place_aw("aw_int_naval_corridor_wall_4m", f"eng_up_wall_s_{mx:+.0f}", (mx, -4.82, UPPER_DECK_Z), (0, 0, 180))
    place_aw("aw_int_hangar_gantry_catwalk_4m", "mezz_catwalk_port", (-9.60, +3.85, UPPER_DECK_Z), (0, 0, 0))
    place_aw("aw_int_hangar_gantry_catwalk_4m", "mezz_catwalk_stbd", (-10.40, -3.85, UPPER_DECK_Z), (0, 0, 180))
    place_aw("aw_int_double_deck_stairwell_4m", "eng_stairwell",     (-5.65, -3.50, LOWER_DECK_Z), (0, 0, 0),
             (1.0, 1.0, UPPER_DECK_Z / 3.20))

    # ==================================================================
    # 7. HARD VERIFICATION AUDITS (CLEARCOAT=0 & BRIDGE BVH SIGHTLINE!) + REPORT
    # ==================================================================
    bpy.context.view_layer.update()
    bridge_eye = (+19.30, BRIDGE_CY, UPPER_DECK_Z + 1.50)
    cc_audit = audit_scene_clearcoat(objs)
    sight_audit = audit_cockpit_sightline(
        objs,
        bridge_eye,
        yaw_range_deg=(-24.0, +24.0),
        pitch_range_deg=(-6.0, +14.0),
        ignore_mat_substrings=("bridge_glass", "glass_clear", "canopy", "emi_"),
        max_dist=40.0,
    )

    if not cc_audit["zero_clearcoat_pass"]:
        raise RuntimeError(f"Sovereign V6 clearcoat audit FAILED: {cc_audit['clearcoat_violations']}")

    total_tris = 0
    all_mat_names: set[str] = set()
    bmin = [1e9, 1e9, 1e9]
    bmax = [-1e9, -1e9, -1e9]
    for ob in objs:
        if ob.type == "MESH" and ob.data is not None:
            ob.data.calc_loop_triangles()
            total_tris += len(ob.data.loop_triangles)
            for m in ob.data.materials:
                if m is not None:
                    all_mat_names.add(m.name)
            for c in ob.bound_box:
                wc = ob.matrix_world @ Vector(c)
                for i in range(3):
                    bmin[i] = min(bmin[i], float(wc[i]))
                    bmax[i] = max(bmax[i], float(wc[i]))

    length = round(bmax[0] - bmin[0], 2)
    width = round(bmax[1] - bmin[1], 2)
    height = round(bmax[2] - bmin[2], 2)

    def pt_s(x: float, y_bl: float, z: float) -> list[float]:
        """Converts Blender coords (+X fwd, +Y port, +Z up) -> SpaceShipSystems ship-space (+f, +r stbd, +u)."""
        return [round(x, 3), round(-y_bl, 3), round(z, 3)]

    glb_path = os.path.join(out_dir, "sovereign_v6.glb")
    glb_info: dict[str, Any] = {}
    if export_glb:
        export_objs_glb(objs, glb_path)
        glb_info = inspect_glb_materials(glb_path)

    report: dict[str, Any] = {
        "name": "sovereign_v6",
        "display_name": "Sovereign V6",
        "version": "v6.0_polaris_4k_recessed_salvage_frigate",
        "manufacturer": "Aurelian Works",
        "hull_registry": "SOVEREIGN // AW-03",
        "class": "frigate",
        "role": "Asymmetric Deep-Space Exploration & Salvage Frigate",
        "seats": 5,
        "triangles": total_tris,
        "object_count": len(objs),
        "sc_ext_greeble_instances": sc_greeble_count,
        "sc_ext_parts_used": dict(sorted(used_sc_parts.items())),
        "kit_parts_used": sorted(used_aw_parts),
        "kit_part_type_count": len(used_aw_parts),
        "clearcoat_audit": cc_audit,
        "bridge_sightline_audit": sight_audit,
        "cockpit_sightline_audit": sight_audit,
        "materials": sorted(all_mat_names),
        "glb": {"file": os.path.basename(glb_path), **glb_info},
        "comment": "Ship space, metres: f forward (+X), r right/starboard (-Y_bl), u up (+Z). Lower keel u=0, upper deck u=3.30, ground u=-3.40.",
        "gear_m": round(abs(GROUND_Z), 3),
        "belly_m": 1.58,
        "length": length,
        "width": width,
        "height": height,
        "bounds": {
            "f": [round(bmin[0], 3), round(bmax[0], 3)],
            "r": [round(-bmax[1], 3), round(-bmin[1], 3)],
            "u": [round(bmin[2], 3), round(bmax[2], 3)],
        },
        "hull_box": {
            "middle": [round((bmin[0] + bmax[0]) * 0.5, 3), round(-(bmin[1] + bmax[1]) * 0.5, 3), round((bmin[2] + bmax[2]) * 0.5, 3)],
            "half": [round(length * 0.5, 3), round(width * 0.5, 3), round(height * 0.5, 3)],
        },
        "decks": {"lower": LOWER_DECK_Z, "upper": UPPER_DECK_Z},
        "seat": {"f": 19.30, "r": -BRIDGE_CY, "u": UPPER_DECK_Z},
        "pilot_eye": {"f": 19.30, "r": -BRIDGE_CY, "u": UPPER_DECK_Z + 1.50},
        "stand_by_seat": {"f": 18.10, "r": -BRIDGE_CY, "u": UPPER_DECK_Z},
        "boarding_point": {"f": -22.20, "r": 0.0, "u": GROUND_Z},
        "ramp": {"hinge_f": -15.50, "hinge_r": 0.0, "hinge_u": LOWER_DECK_Z, "half_width": 2.225},
        "rooms": [
            {"name": "engineering_reactor", "label": "2-STORY REACTOR CATHEDRAL",  "box": {"f": [-14.8, -2.1], "r": [-4.8, 4.8],  "u": [0.0, 6.5]}},
            {"name": "spine_corridor",      "label": "MAIN NAVAL CORRIDOR",        "box": {"f": [-2.0, 10.1],  "r": [-2.0, 2.0],  "u": [3.3, 6.5]}},
            {"name": "officers_mess",       "label": "OFFICERS' MESS LOUNGE",      "box": {"f": [2.0, 6.0],    "r": [-4.5, -2.0], "u": [3.3, 6.5]}},
            {"name": "captains_ready_room", "label": "CAPTAIN'S READY ROOM",       "box": {"f": [2.0, 6.0],    "r": [2.0, 4.4],   "u": [3.3, 6.5]}},
            {"name": "command_bridge",      "label": "STARBOARD PANORAMIC BRIDGE", "box": {"f": [11.4, 22.3],  "r": [1.8, 9.6],   "u": [3.3, 6.5]}},
        ],
        "doors": [
            {"name": "ramp_portal",  "between": ["outside", "engineering_reactor"], "at": [-15.50, 0.0, LOWER_DECK_Z]},
            {"name": "eng_bulkhead", "between": ["engineering_reactor", "spine_corridor"], "at": [-2.05, 0.0, UPPER_DECK_Z]},
            {"name": "bridge_door",  "between": ["spine_corridor", "command_bridge"], "at": [+10.10, 0.0, UPPER_DECK_Z]},
        ],
        "stations": [
            {"name": "helm_pilot",     "role": "pilot",     "seat": pt_s(19.15, BRIDGE_CY,        UPPER_DECK_Z), "stand": pt_s(18.1, BRIDGE_CY,        UPPER_DECK_Z), "faces": [1.0, 0.0, 0.0]},
            {"name": "captain_throne", "role": "captain",   "seat": pt_s(14.20, BRIDGE_CY - 0.85, UPPER_DECK_Z), "stand": pt_s(15.2, BRIDGE_CY,        UPPER_DECK_Z), "faces": [1.0, 0.0, 0.0]},
            {"name": "cic_gunner_p",   "role": "gunner",    "seat": pt_s(18.20, BRIDGE_CY + 2.45, UPPER_DECK_Z), "stand": pt_s(17.5, BRIDGE_CY + 1.80, UPPER_DECK_Z), "faces": [0.85, -0.52, 0.0]},
            {"name": "cic_salvage_s",  "role": "navigator", "seat": pt_s(18.20, BRIDGE_CY - 2.45, UPPER_DECK_Z), "stand": pt_s(17.5, BRIDGE_CY - 1.80, UPPER_DECK_Z), "faces": [0.85, 0.52, 0.0]},
            {"name": "chief_engineer", "role": "engineer",  "seat": pt_s(-6.60, +1.35,            LOWER_DECK_Z), "stand": pt_s(-5.6, +1.00,            LOWER_DECK_Z), "faces": [-0.92, 0.39, 0.0]},
        ],
        "components": [
            {"name": "power_plant",       "kind": "power_plant",       "point": pt_s(-10.65, +0.35, 3.10), "stand": pt_s(-7.80, +0.35, 0.0), "size": [3.76, 3.76, 6.20]},
            {"name": "jump_drive",        "kind": "jump_drive",        "point": pt_s(-11.40, -3.15, 2.18), "stand": pt_s(-9.60, -2.10, 0.0), "size": [2.52, 2.32, 4.37]},
            {"name": "shield_generator",  "kind": "shield_generator",  "point": pt_s(-5.20,  +4.42, 1.38), "stand": pt_s(-5.20, +3.10, 0.0), "size": [2.29, 1.35, 2.75]},
            {"name": "cooler",            "kind": "cooler",            "point": pt_s(-8.00,  +4.42, 1.38), "stand": pt_s(-8.00, +3.10, 0.0), "size": [2.29, 1.26, 2.75]},
            {"name": "weapons_capacitor", "kind": "weapons_capacitor", "point": pt_s(-10.80, +4.42, 1.36), "stand": pt_s(-10.80, +3.10, 0.0), "size": [2.09, 1.27, 2.72]},
            {"name": "life_support",      "kind": "life_support",      "point": pt_s(+0.45,  -2.42, UPPER_DECK_Z + 1.36), "stand": pt_s(+0.45, -1.10, UPPER_DECK_Z), "size": [2.29, 1.20, 2.72]},
            {"name": "avionics",          "kind": "avionics",          "point": pt_s(+12.40, BRIDGE_CY - 2.55, UPPER_DECK_Z + 1.36), "stand": pt_s(+13.4, BRIDGE_CY - 2.0, UPPER_DECK_Z), "size": [2.04, 1.05, 2.72]},
            {"name": "engine_port",       "kind": "engine",            "point": pt_s(-20.40, +11.65, 5.20), "stand": pt_s(-10.8, +3.2, 0.0), "size": [6.99, 4.74, 4.34]},
            {"name": "engine_stbd",       "kind": "engine",            "point": pt_s(-20.40, -11.65, 5.20), "stand": pt_s(-10.8, -2.5, 0.0), "size": [6.99, 4.74, 4.34]},
            {"name": "fuel_tank",         "kind": "fuel_tank",         "point": pt_s(-1.75,  +5.38, 0.55), "stand": pt_s(-1.75, +4.2, 0.0), "size": [2.65, 0.88, 0.88]},
        ],
        "conduits": [
            {"from": "power_plant", "to": "engine_port",      "kind": "power",   "junction": {"point": pt_s(+7.85, -2.04, UPPER_DECK_Z + 0.90), "stand": pt_s(+7.85, -1.05, UPPER_DECK_Z)}},
            {"from": "power_plant", "to": "engine_stbd",      "kind": "power",   "junction": {"point": pt_s(+7.85, -2.04, UPPER_DECK_Z + 0.90), "stand": pt_s(+7.85, -1.05, UPPER_DECK_Z)}},
            {"from": "power_plant", "to": "shield_generator", "kind": "power",   "junction": {"point": pt_s(-6.60, +1.35, 0.95), "stand": pt_s(-5.60, +1.00, 0.0)}},
            {"from": "cooler",      "to": "power_plant",      "kind": "coolant", "junction": {"point": pt_s(-6.60, +1.35, 0.95), "stand": pt_s(-5.60, +1.00, 0.0)}},
            {"from": "power_plant", "to": "avionics",         "kind": "power",   "junction": {"point": pt_s(+7.85, -2.04, UPPER_DECK_Z + 0.90), "stand": pt_s(+7.85, -1.05, UPPER_DECK_Z)}},
        ],
        "turrets": [
            {"name": "dorsal_s5_railgun", "mount": pt_s(-5.80, +0.55, +9.06), "up": [0.0, 0.0, 1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "cic_gunner_p"},
            {"name": "port_bow_ciws",     "mount": pt_s(+15.40, +5.10, +6.42), "up": [0.0, 0.0, 1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "cic_salvage_s"},
        ],
        "salvage_arms": [
            {"name": "port_grappler_claw", "tip": pt_s(+19.25, +3.10, -1.35), "kind": "grappler"},
            {"name": "stbd_plasma_cutter", "tip": pt_s(+19.20, -3.10, -1.35), "kind": "cutter"},
        ],
        "engine_nozzles": [
            {"name": "outrigger_ion_port", "point": pt_s(-23.95, +11.65, +5.20), "direction": [-1.0, 0.0, 0.0], "radius": 1.65},
            {"name": "outrigger_ion_stbd", "point": pt_s(-23.95, -11.65, +5.20), "direction": [-1.0, 0.0, 0.0], "radius": 1.65},
            {"name": "stern_aux_port",     "point": pt_s(-22.35, +1.65,  +4.85), "direction": [-1.0, 0.0, 0.0], "radius": 0.60},
            {"name": "stern_aux_stbd",     "point": pt_s(-22.35, -1.65,  +4.85), "direction": [-1.0, 0.0, 0.0], "radius": 0.60},
        ],
        "lights": [
            {"kind": "bridge",      "point": pt_s(+16.80, BRIDGE_CY, UPPER_DECK_Z + 2.40)},
            {"kind": "engineering", "point": pt_s(-8.50,  0.0,       +5.60)},
            {"kind": "corridor",    "point": pt_s(+4.00,  0.0,       UPPER_DECK_Z + 2.60)},
            {"kind": "cargo_ramp",  "point": pt_s(-17.80, 0.0,       +1.80)},
        ],
        "walk_graph": {
            "nodes": [
                {"at": pt_s(-22.20, 0.0,       GROUND_Z)},
                {"at": pt_s(-15.50, 0.0,       LOWER_DECK_Z)},
                {"at": pt_s(-7.80,  0.0,       LOWER_DECK_Z)},
                {"at": pt_s(-5.65, -3.50,      LOWER_DECK_Z)},
                {"at": pt_s(-2.05,  0.0,       UPPER_DECK_Z)},
                {"at": pt_s(+4.00,  0.0,       UPPER_DECK_Z)},
                {"at": pt_s(+10.10, 0.0,       UPPER_DECK_Z)},
                {"at": pt_s(+15.20, BRIDGE_CY, UPPER_DECK_Z)},
                {"at": pt_s(+18.10, BRIDGE_CY, UPPER_DECK_Z)},
            ],
            "edges": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 7], [7, 8]],
        },
        "parts": [
            {"name": "ramp_salvage",   "drive": "ramp", "window": [0.0, 1.0],
             "turns": [{"pivot": [-15.50, 0.0, 0.0], "axis": [0.0, 1.0, 0.0], "deg": 90.0}]},
            {"name": "gear_fore_port", "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 2.20]},
            {"name": "gear_fore_stbd", "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 2.20]},
            {"name": "gear_aft_port",  "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 2.20]},
            {"name": "gear_aft_stbd",  "drive": "gear", "window": [0.25, 1.0], "slide": [0.0, 0.0, 2.20]},
        ],
    }

    if export_glb:
        rep_path = os.path.join(out_dir, "sovereign_v6_report.json")
        with open(rep_path, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
        print(
            f"[build_sovereign_v6] EXPORTED {glb_path} | {total_tris:,d} tris | {sc_greeble_count} sc_ext_* GLBs | "
            f"{glb_info.get('material_count', 0)} mats | {glb_info.get('file_bytes', 0) // 1024:,d} KB | "
            f"L={length}m W={width}m H={height}m | "
            f"clearcoat_pass={cc_audit['zero_clearcoat_pass']} ({cc_audit['checked_bsdf']} BSDFs) | "
            f"bridge_clear={sight_audit['clear_pct']}% (center={sight_audit['center_cone_clear']})",
            flush=True,
        )

    return objs, report


def main() -> int:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_sovereign_v6_scene(bpy.context.scene, export_glb=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
