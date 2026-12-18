#!/usr/bin/env python3
"""Sovereign V5 — Aurelian Works (~48 m) Asymmetric Deep-Space Exploration & Salvage Frigate.

Ship #6 — Brand-New Signature Showcase for Company #3 (`Aurelian Works` `aw_*` 36-part kit):
  - Bold Creative Asymmetric Silhouette (*Homeworld* x *Star Citizen* Anvil Carrack / Argo Mole /
    Origin 400i x *Nostromo* — ZERO generic jet or flat box!):
      * Broad Sweeping Curved Vaulted Upper Saucer-Arch Carapace (~23.2 m wide) in weathered matte
        warm chalk-bone ceramic (`#B8B5AC`) & matte battleship slate-grey (`#444B54`) with deep
        recessed armor ribs, overhanging dramatically over a distinctly slimmer recessed deep
        mechanical salvage & cargo keel (~10.2 m wide)!
      * Slimmer Recessed Mechanical Salvage Keel: dark gunship-iron & brushed titanium space-frame
        truss galleries, recessed thermal radiator trenches (`aw_ext_capital_radiator_trench`),
        lowered aft hydraulic cargo/salvage loading ramp grounded flush on concrete tarmac, and
        TWIN underslung articulated hydraulic salvage grappler & plasma-cutter manipulator arms!
      * Offset Cantilevered Starboard Panoramic Command Bridge Wing (Y_bl = -5.60 m / r = +5.6 m Stbd)
        jutting boldly forward to X = +23.2 m with 4 curved-arc armored mullion window bays
        (`aw_bridge_panoramic_mullion_bay`) revealing the warmly lit Aurelian Bridge inside,
        balanced on the Port bow by a recessed armored gravimetric sensor prow, CIWS turret
        (`aw_ext_ciws_point_defense_turret`), prow chevron approach arch & curved-brow 4-pod flank
        escape-pod launch bank (`aw_ext_escape_pod_launch_bank`)!
      * Twin Sculpted Outrigger Parabolic-Hood Frigate Engine Nacelles (`aw_ext_capital_ion_drive_block`
        scaled cleanly to frigate size!) mounted on swept curved stern pylons flanking the central
        engineering spine, plus a dorsal heavy S5 twin railgun turret (`aw_ext_heavy_naval_turret_s5`),
        offset cantilevered naval sensor/radar mast (`aw_ext_conning_tower_radar_mast`), VLS survey
        probe silo (`aw_ext_vls_torpedo_silo_bay`), flank docking umbilical (`aw_ext_naval_docking_umbilical`),
        and 4 colossal articulated landing struts (`aw_ext_capital_landing_strut`) planted 100% flush
        on concrete tarmac at Z = -3.400 m!
      * Rich Walkable Multi-Room Aurelian Frigate Interior (100% built from `aw_int_*`, `aw_sys_*`,
        `aw_bridge_*`): wide chalk-bone/naval-teal/oxidized-bronze corridor with illuminated grated
        conduit trench -> Officers' Mess Lounge & Captain's Ready Room -> 2-Story Reactor Cathedral
        & Engineering Bay (parabolic S3 Fusion Core + Gravimetric Jump Spool + Engine Control Console +
        S3 Shield/Cryo/Capacitor banks + Double-Deck Stairwell & Mezzanine) -> Offset Starboard
        Panoramic Command Bridge (Captain's Throne, Fleet Holo Table, Helm & CIC Weapons Consoles)!
  - Dead-Serious Photorealistic Weathered Matte-Satin Aurelian Livery (ZERO glossy plastic, ZERO orange!):
      * Warm chalk-bone ceramic (`#B8B5AC`) + matte battleship slate-grey (`#444B54`) + dull oxidized
        aged bronze (`#8C7450`) + muted deep naval teal + faded weathered stencil `SOVEREIGN // AW-03`.
  - Exports:
      * `SourceAssets/generated/ships_v5/sovereign_v5/sovereign_v5.glb`
      * `SourceAssets/generated/ships_v5/sovereign_v5/sovereign_v5_report.json` (`SpaceShipSystems.cpp` compatible)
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
from ship_kits.ship_materials_lib import (  # noqa: E402
    _draw_text,
    _fill_rect,
    _make_atlas_material,
    _save_png_u8,
    _stroke_rect,
)

SOVEREIGN_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v5", "sovereign_v5")
SOVEREIGN_GLB_PATH = os.path.join(SOVEREIGN_OUT_DIR, "sovereign_v5.glb")
SOVEREIGN_REPORT_PATH = os.path.join(SOVEREIGN_OUT_DIR, "sovereign_v5_report.json")
SOVEREIGN_DECAL_PATH = os.path.join(SOVEREIGN_OUT_DIR, "sovereign_v5_registry_decal.png")

# Ground & Coordinate Constants (Blender: +X Forward, +Y Port/Left, -Y Starboard/Right, +Z Up)
GROUND_Z = -3.40
LOWER_DECK_Z = 0.00
UPPER_DECK_Z = 3.30
BRIDGE_CY = -5.60   # Starboard Offset Panoramic Bridge centerline (r = +5.60 m Starboard in Unreal ship-space!)

SOVEREIGN_SLOTS: list[str] = list(AW_SLOTS) + ["aw_sovereign_registry"]


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


class SovereignBuilder(AurelianBuilder):
    """AurelianBuilder extended with Sovereign V5's weathered matte hull registry stencil slot."""

    def __init__(self, name: str):
        super().__init__(name, slots=SOVEREIGN_SLOTS)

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
# Dead-Matte Weathered Aurelian Frigate Material Suite + Custom Stencil Plate
# ---------------------------------------------------------------------------

def _build_sovereign_materials(base_mats: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Material]:
    """Clones Aurelian Works matte-satin PBR shaders with strictly Coat Weight = 0.0 and
    generates Sovereign V5's weathered matte registry plate `SOVEREIGN // AW-03` (ZERO orange!)."""
    os.makedirs(SOVEREIGN_OUT_DIR, exist_ok=True)

    # 1. Generate faded matte weathered chalk-bone stencil plate: SOVEREIGN // AW-03
    w, h = 1024, 256
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    arr[:, :] = (182, 179, 170)  # Weathered warm chalk-bone ceramic (#B8B5AC)
    _stroke_rect(arr, 10, 10, w - 10, h - 10, (54, 62, 72), t=6)
    _fill_rect(arr, 22, 22, 74, h - 22, (43, 75, 86))     # Muted deep naval teal bar (#2B4B56)
    _fill_rect(arr, 84, 22, 102, h - 22, (136, 114, 78))  # Dull oxidized aged bronze pinstripe (#8C7450)
    _draw_text(arr, "SOVEREIGN // AW-03", 122, 50, scale=7, col=(42, 48, 56))
    _fill_rect(arr, 122, 134, w - 34, 140, (136, 114, 78))
    _draw_text(arr, "AURELIAN WORKS // DEEP SALVAGE FRIGATE", 122, 166, scale=4, col=(56, 72, 80))
    rng = np.random.default_rng(3052)
    arr = np.clip(arr.astype(np.float32) + rng.normal(0.0, 7.0, size=(h, w, 1)), 0, 255).astype(np.uint8)
    _save_png_u8(SOVEREIGN_DECAL_PATH, arr)

    out: dict[str, bpy.types.Material] = {}
    for slot, orig in base_mats.items():
        mname = f"SOV5_{slot}"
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
                    if n.inputs.get("Coat Weight") is not None:
                        n.inputs["Coat Weight"].default_value = 0.0
                    if not is_glass and not is_emi:
                        if n.inputs.get("Specular IOR Level") is not None:
                            n.inputs["Specular IOR Level"].default_value = min(
                                float(n.inputs["Specular IOR Level"].default_value), 0.36
                            )
                    if slot == "aw_decal_stencil":
                        n.inputs["Roughness"].default_value = 0.74
                        if n.inputs.get("Emission Strength") is not None:
                            n.inputs["Emission Strength"].default_value = 0.0
        out[slot] = m

    reg_mat = _make_atlas_material(
        "SOV5_aw_sovereign_registry",
        SOVEREIGN_DECAL_PATH,
        emission_strength=0.0,
        roughness=0.74,
        base_mult=0.92,
    )
    if reg_mat.use_nodes:
        for n in reg_mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                if n.inputs.get("Coat Weight") is not None:
                    n.inputs["Coat Weight"].default_value = 0.0
                if n.inputs.get("Specular IOR Level") is not None:
                    n.inputs["Specular IOR Level"].default_value = 0.24
    out["aw_sovereign_registry"] = reg_mat
    return out


# ---------------------------------------------------------------------------
# 1. BROAD SWEEPING CURVED VAULTED UPPER SAUCER-ARCH CARAPACE
# ---------------------------------------------------------------------------

def _build_curved_saucer_upper_carapace(b: SovereignBuilder) -> None:
    """Sculpts Sovereign V5's signature broad sweeping crescent-oval / horseshoe curved upper hull carapace.

    Strictly hollow OUTSIDE the walkable Upper Deck & 2-Story Reactor Atrium cavities:
      - Engineering Atrium: X in [-14.8, -2.0], Y in [-4.95, +4.95], Z in [0.0, +6.62]
      - Main Corridor / Mess / Ready Room: X in [-2.0, +10.4], Y in [-4.65, +4.65], Z in [+3.30, +6.62]
    Overhangs dramatically (+6.5 m per flank!) over the slimmer recessed mechanical salvage keel (Y in [-5.1, +5.1])!
    """
    # Stations: (x, y_max_port, y_max_stbd, z_crown, z_lip, z_tuck, y_tuck_in, z_ic, y_in)
    # Note subtle starboard flare around X = +4..+11 feeding smoothly into the Offset Starboard Bridge Wing!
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
        # Outer 13-point smooth arched crescent-oval saucer contour sweeping cleanly inward under overhanging lip!
        outer = [
            (x, -y_tk,      zt),
            (x, -ys * 0.84, zt + 0.34),
            (x, -ys * 1.00, zl),
            (x, -ys * 0.96, zl + 1.38),
            (x, -ys * 0.78, zc - 1.15),
            (x, -ys * 0.44, zc - 0.24),
            (x,  0.00,      zc + 0.16),
            (x, +yp * 0.44, zc - 0.24),
            (x, +yp * 0.78, zc - 1.15),
            (x, +yp * 0.96, zl + 1.38),
            (x, +yp * 1.00, zl),
            (x, +yp * 0.84, zt + 0.34),
            (x, +y_tk,      zt),
        ]
        # Inner cavity boundary strictly outside interior rooms!
        inner = [
            (x, +y_in,      zt + 0.15),
            (x, +y_in,      z_ic),
            (x,  0.00,      z_ic + 0.08),
            (x, -y_in,      z_ic),
            (x, -y_in,      zt + 0.15),
        ]
        return outer + inner

    b.loft_sections(
        [_saucer_c_arch_ring(st) for st in saucer_stations],
        mat="aw_hull_battleship_grey",
        bucket="heavy",
        cap_start=True,
        cap_end=True,
    )

    # SCULPTED LAYERED WARM CHALK-BONE CERAMIC OVERHANGING SAUCER CARAPACE SHELLS (4 terraced arched segments!)
    # Smooth 9-point super-elliptical formed aerospace plates separated by deep battleship-slate structural rib valleys!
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

    def _chalk_curved_bay(x0: float, x1: float, side: float, t_off: float = 0.18, thick: float = 0.28,
                          mat: str = "aw_hull_pearl_titanium") -> None:
        xs = [x0 + (x1 - x0) * (k / 4.0) for k in range(5)]
        secs = []
        n_arc = 9
        for xv in xs:
            yp, ys, zc, zl, _zt = _interp_saucer(xv)
            ym = yp if side > 0 else ys
            z0 = zl + 0.12
            zh = (zc + 0.14) - z0
            y_base = ym * 1.005 + t_off
            y_top = ym * 0.16 + t_off * 0.4
            pts_o, pts_i = [], []
            for k in range(n_arc):
                u = k / (n_arc - 1)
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

    # 4 terraced sweeping chalk-bone ceramic carapace armor shells separated by recessed dark-slate rib seams!
    for side in (-1.0, +1.0):
        _chalk_curved_bay(-18.6, -13.6, side, t_off=0.16, mat="aw_hull_pearl_titanium")
        _chalk_curved_bay(-12.6,  -5.6, side, t_off=0.22, mat="aw_hull_pearl_titanium")
        _chalk_curved_bay( -4.6,  +3.2, side, t_off=0.22, mat="aw_hull_pearl_titanium")
        _chalk_curved_bay( +4.2, +10.8, side, t_off=0.18, mat="aw_hull_pearl_titanium")

        # Deep overhanging muted naval-teal & oxidized aged-bronze equator rub-rail belt along curved saucer lip!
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

        # Dull oxidized aged-bronze curved pinstripe & muted deep naval-teal tactical band along mid-carapace!
        for k in range(len(belt_xs) - 1):
            x0, x1 = belt_xs[k], belt_xs[k + 1]
            p0 = _interp_saucer(x0)
            p1 = _interp_saucer(x1)
            ym0 = (p0[0] if side > 0 else p0[1]) + 0.34
            ym1 = (p1[0] if side > 0 else p1[1]) + 0.34
            b.beam((x0, side * ym0, p0[3] + 0.10), (x1, side * ym1, p1[3] + 0.10), 0.08, 0.12,
                   "aw_accent_champagne_bronze", bucket="mech")

        # Muted deep naval-teal curved squadron shoulder stripe on bay #3!
        _chalk_curved_bay(-4.4, -2.5, side, t_off=0.25, thick=0.06, mat="aw_accent_deep_teal")

    # Recessed central dorsal armor spine channel running between port & starboard curved chalk-bone shells!
    b.chamfer_box((-4.2, 0.0, +8.42), (24.5, 3.60, 0.56), cut=0.34, mat="aw_hull_battleship_grey", bucket="heavy")
    b.chamfer_box((-4.2, 0.0, +8.74), (21.0, 2.15, 0.20), cut=0.18, mat="aw_hull_naval_slate", bucket="plate")
    for rx in (-15.0, -10.5, -1.5, +3.5, +8.0):
        b.chamfer_box((rx, 0.0, +8.72), (0.62, 3.90, 0.34), cut=0.08, mat="aw_hull_tactical_charcoal", bucket="mech")
        b.box((rx, 0.0, +8.90), (0.24, 3.50, 0.04), "aw_accent_champagne_bronze", bucket="fine")

    # Elevated octagonal turret barbette pedestal at X = -5.8, Y = +0.55 supporting dorsal S5 railgun turret!
    b.chamfer_box((-5.80, +0.55, +8.68), (4.20, 4.20, 0.72), cut=0.92, mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.chamfer_box((-5.80, +0.55, +9.02), (3.65, 3.65, 0.16), cut=0.78, mat="aw_accent_champagne_bronze", bucket="mech")

    # Offset Aft Starboard Sensor Terrace Plinth at X = -10.4, Y = -4.8 supporting Conning Tower Radar Mast!
    b.chamfer_box((-10.40, -4.85, +7.65), (4.10, 3.40, 0.85), cut=0.45, mat="aw_hull_battleship_grey", bucket="heavy")
    b.box((-10.40, -4.85, +8.09), (3.50, 2.80, 0.06), "aw_accent_deep_teal", bucket="fine")

    # Primary Starboard registry stencil sits cleanly on the flat Starboard Bridge Cheek (see below);
    # place matching faded weathered matte registry stencil (`SOVEREIGN // AW-03`) cleanly on flat Port Prow Flank!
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
# 2. OFFSET STARBOARD PANORAMIC BRIDGE WING + BALANCING PORT SENSOR/POD PROW
# ---------------------------------------------------------------------------

def _build_asymmetric_bow_bridge_and_prow(b: SovereignBuilder) -> None:
    """Sculpts Sovereign V5's unmistakable asymmetric horseshoe bow:
      - STARBOARD (`Y_bl = -5.60 m`, X = +10.2 .. +23.0 m): Boldly cantilevered Panoramic Command Bridge Wing
        projecting +5.5 m further forward than the Port bow, framing 4 curved-arc `aw_bridge_panoramic_mullion_bay`
        windows so the lit Aurelian Bridge inside shines visibly from exterior hero shots!
      - PORT (`Y_bl = +5.60 m`, X = +10.2 .. +18.2 m): Armored Gravimetric Survey Sensor Prow, CIWS Terrace,
        Recessed Forward Salvage Bay Prow Jaw & Flank 4-Pod Escape-Pod Launch Bank!
    """
    by = BRIDGE_CY  # -5.60 m (Starboard!)

    # ------------------------------------------------------------------
    # A. OFFSET CANTILEVERED STARBOARD PANORAMIC COMMAND BRIDGE WING
    # ------------------------------------------------------------------
    # 1. Sweeping cantilevered Bridge Lower Deck Hull & Armored Chin Cheek (Z = +1.95 .. +3.30, strictly BELOW Z = +3.30!)
    # Arches cleanly forward from main carapace (X = +10.0) out to curved nose prow under windows (X = +23.0)!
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

    # Smooth warm chalk-bone ceramic lower outer bridge skirt + aged-bronze prow lip!
    b.chamfer_box((+16.6, by, +3.24), (12.6, 10.2, 0.14), cut=1.95, mat="aw_deck_titanium_plate", bucket="plate")
    # Heavy curved cantilevered steel support knees bracing Bridge Wing underside back into Salvage Keel!
    for dy_k in (-1.4, +1.4):
        b.beam((+11.2, by + dy_k, +0.45), (+18.6, by + dy_k, +2.28), 0.42, 0.56,
               "aw_hull_tactical_charcoal", bucket="heavy")
        b.beam((+12.2, by + dy_k, +1.35), (+20.4, by + dy_k, +2.62), 0.24, 0.30,
               "aw_titanium_bare", bucket="mech")

    # 2. SCULPTED SMOOTH-ROUNDED OVERHANGING CHALK-BONE BRIDGE BROW ROOF CAP (strictly ABOVE Z = +6.52!)
    bridge_roof_secs = [
        [
            (+10.0, by - 5.10, +6.52), (+10.0, by - 4.65, +7.35), (+10.0, by, +7.68),
            (+10.0, by + 4.15, +7.35), (+10.0, by + 4.45, +6.52),
        ],
        [
            (+14.8, by - 5.95, +6.52), (+14.8, by - 5.35, +7.28), (+14.8, by, +7.56),
            (+14.8, by + 4.45, +7.22), (+14.8, by + 4.75, +6.52),
        ],
        [
            (+18.4, by - 5.88, +6.52), (+18.4, by - 5.20, +7.18), (+18.4, by, +7.44),
            (+18.4, by + 4.35, +7.14), (+18.4, by + 4.65, +6.52),
        ],
        [
            (+20.8, by - 4.95, +6.52), (+20.8, by - 4.30, +7.10), (+20.8, by, +7.30),
            (+20.8, by + 3.65, +7.06), (+20.8, by + 3.95, +6.52),
        ],
        [
            (+22.4, by - 3.60, +6.52), (+22.4, by - 3.05, +7.00), (+22.4, by, +7.16),
            (+22.4, by + 2.75, +6.98), (+22.4, by + 3.15, +6.52),
        ],
        [
            (+23.3, by - 2.25, +6.52), (+23.3, by - 1.85, +6.92), (+23.3, by, +7.04),
            (+23.3, by + 1.80, +6.90), (+23.3, by + 2.15, +6.52),
        ],
    ]
    b.loft_sections(bridge_roof_secs, mat="aw_hull_pearl_titanium", bucket="smooth", cap_start=True, cap_end=True)
    # Recessed dull oxidized aged-bronze brow trim + roof nav sensor blister + muted naval teal accent bar
    b.chamfer_box((+16.6, by, +7.54), (6.4, 3.8, 0.22), cut=0.42, mat="aw_hull_battleship_grey", bucket="plate")
    b.box((+16.6, by, +7.66), (4.8, 0.44, 0.04), "aw_accent_deep_teal", bucket="fine")
    b.box((+22.9, by, +6.58), (0.30, 3.95, 0.08), "aw_accent_champagne_bronze", bucket="mech")

    # Side & Aft Armored Bridge Enclosure Cheek Walls (100% pressurized & watertight — ZERO side gap!)
    # Aft Bridge bulkhead at X = +11.35 leaves clean corridor access portal on inner port side (Y in [-3.2, -1.6])!
    b.chamfer_box((+11.35, by - 2.35, +4.92), (0.36, 5.50, 3.30), cut=0.05, mat="aw_hull_battleship_grey", bucket="heavy")
    # Outer Starboard Bridge armored cheek wall extending cleanly to X = +17.85 (seals flush into -72 deg mullion bay!)
    b.chamfer_box((+13.95, by - 5.38, +4.92), (7.80, 0.56, 3.30), cut=0.08, mat="aw_hull_pearl_titanium", bucket="heavy")
    b.box((+13.95, by - 5.68, +6.02), (6.80, 0.04, 0.22), "aw_accent_champagne_bronze", bucket="fine")
    b.box((+13.95, by - 5.68, +3.65), (6.80, 0.04, 0.34), "aw_accent_deep_teal", bucket="fine")
    # Crisp weathered matte registry stencil (`SOVEREIGN // AW-03`) prominently mounted on Starboard Bridge Cheek!
    b.registry_quad((+13.85, by - 5.70, +4.98), 3.30, 0.82, facing="-Y")
    # Inner Port Bridge cheek wall extending forward to X = +19.2 (seals cleanly to +36 deg mullion bay!)
    b.chamfer_box((+14.80, by + 4.18, +4.92), (8.60, 0.48, 3.30), cut=0.08, mat="aw_hull_battleship_grey", bucket="heavy")
    # Angled bridge entry foyer corridor linking Main Spine (X=+10.1, Y=0) smoothly into Bridge (X=+12.0, Y=-2.6)!
    b.chamfer_box((+11.20, -1.15, +3.18), (3.80, 4.80, 0.26), cut=0.20, mat="aw_deck_titanium_plate", bucket="plate")
    b.chamfer_box((+11.20, -1.15, +6.66), (3.80, 4.80, 0.28), cut=0.20, mat="aw_hull_battleship_grey", bucket="heavy")

    # ------------------------------------------------------------------
    # B. BALANCING PORT BOW — ARMORED GRAVIMETRIC SENSOR PROW & ESCAPE POD CHEEK!
    #    Staggered cleanly aft of the Starboard Bridge (X = +10.4 .. +18.2, Y = +1.8 .. +9.4)!
    # ------------------------------------------------------------------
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

    # Sculpted curved warm chalk-bone ceramic hood capping Port Sensor Prow + aged-bronze prow bumper!
    b.chamfer_box((+14.8, +5.10, +6.25), (6.40, 4.95, 0.42), cut=0.65, mat="aw_hull_pearl_titanium", bucket="plate",
                  rot=(0.0, 0.14, 0.0))
    b.box((+14.8, +5.10, +6.48), (4.60, 0.48, 0.04), "aw_accent_deep_teal", bucket="fine", rot=(0.0, 0.14, 0.0))
    # Forward armored gravimetric survey scanner aperture & telemetry antenna cluster on Port Prow nose (X = +19.2)
    b.chamfer_box((+19.35, +4.55, +4.18), (0.65, 2.25, 0.88), cut=0.14, mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.cylinder((+19.72, +4.10, +4.20), 0.24, 0.22, "aw_accent_champagne_bronze", segs=22, bucket="mech",
               rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((+19.82, +4.10, +4.20), 0.16, 0.08, "aw_emi_cyan_holo", segs=20, bucket="raw",
               rot=(0.0, math.pi * 0.5, 0.0))
    for az in (+3.95, +4.42):
        b.cylinder((+20.25, +5.15, az), 0.036, 1.85, "aw_titanium_bare", segs=12, bucket="smooth",
                   rot=(0.0, math.pi * 0.5, 0.0))


# ---------------------------------------------------------------------------
# 3. SLIMMER RECESSED DEEP MECHANICAL SALVAGE & CARGO KEEL + ARTICULATED ARMS!
# ---------------------------------------------------------------------------

def _build_recessed_salvage_keel_and_arms(b: SovereignBuilder) -> None:
    """Sculpts Sovereign V5's distinctly slimmer tucked mechanical salvage keel (Y in [-5.1, +5.1], Z in [-1.65, +3.10]):
      - Strictly hollow around Lower Engineering & Cargo Bay cavity: X in [-15.0, +4.0], Y in [-4.85, +4.85], Z in [0.0, +3.15]
      - Exposed heavy Nostromo / Argo Mole triangulated steel space-frame trusses & cryo tanks along both flanks!
      - TWIN Underslung Articulated Hydraulic Salvage Grappler & Plasma-Cutter Manipulator Arms reaching forward!
      - Lowered Aft Hydraulic Cargo & Salvage Loading Ramp planted flush on concrete tarmac at Z = -3.40 m!
    """
    # 1. HOLLOW DEEP MECHANICAL KEEL HULL SHELL (X = -15.6 .. +12.8, Y = ±5.05, Z = -1.62 .. +3.18)
    # Floor belly slab (Z = -1.55 .. -0.26 — strictly BELOW Lower Deck walkable floor Z = 0.00!)
    keel_belly_secs = [
        [(-15.6, -3.95, -1.25), (-15.6, +3.95, -1.25), (-15.6, +5.05, -0.26), (-15.6, -5.05, -0.26)],
        [(-9.0,  -4.25, -1.58), (-9.0,  +4.25, -1.58), (-9.0,  +5.12, -0.26), (-9.0,  -5.12, -0.26)],
        [(+2.0,  -4.20, -1.58), (+2.0,  +4.20, -1.58), (+2.0,  +5.08, -0.26), (+2.0,  -5.08, -0.26)],
        [(+9.8,  -3.65, -1.32), (+9.8,  +3.65, -1.32), (+9.8,  +4.65, -0.24), (+9.8,  -4.65, -0.24)],
        [(+13.8, -2.55, -0.78), (+13.8, +2.55, -0.78), (+13.8, +3.45, +0.25), (+13.8, -3.45, +0.25)],
    ]
    b.loft_sections(keel_belly_secs, mat="aw_hull_tactical_charcoal", bucket="heavy", cap_start=True, cap_end=True)

    # Solid Forward Mechanical Keel Nose Bay (X = +4.2 .. +13.6, Z = -0.28 .. +3.05) anchoring the twin salvage arms!
    fwd_keel_secs = [
        [(+4.2,  -4.95, -0.26), (+4.2,  +4.95, -0.26), (+4.2,  +4.95, +3.08), (+4.2,  -4.95, +3.08)],
        [(+9.8,  -4.55, -0.24), (+9.8,  +4.55, -0.24), (+9.8,  +4.65, +3.02), (+9.8,  -4.65, +3.02)],
        [(+13.8, -3.40, +0.24), (+13.8, +3.40, +0.24), (+13.8, +3.55, +2.78), (+13.8, -3.55, +2.78)],
    ]
    b.loft_sections(fwd_keel_secs, mat="aw_hull_naval_slate", bucket="heavy", cap_start=True, cap_end=True)

    # Lower Keel Outer Side Bulkhead Walls enclosing the 2-Story Engineering Bay (X = -15.6 .. +4.4, Y = ±5.02)
    for side in (-1.0, +1.0):
        b.chamfer_box((-5.6, side * 5.00, +1.42), (20.0, 0.36, 3.36), cut=0.06, mat="aw_hull_tactical_charcoal", bucket="heavy")

        # EXPOSED HEAVY STRUCTURAL TRUSSES, VERTICAL BULKHEAD RIBS & PRESSURIZED SALVAGE TANKS ON KEEL FLANKS!
        # Creates unmistakable Nostromo / Homeworld / Argo Mole industrial mechanical density tucked under chalk-bone saucer!
        for tx in (-14.0, -10.5, -7.0, -3.5, 0.0, +3.5, +7.0, +10.5):
            y_out = 5.18 if tx < 9.0 else 4.72
            b.chamfer_box((tx, side * y_out, +1.25), (0.34, 0.42, 3.10), cut=0.05, mat="aw_hull_battleship_grey", bucket="heavy")
            # Diagonal structural space-frame X-truss braces between vertical keel ribs!
            if tx < +9.0:
                tx_next = tx + 3.5
                y_n = 5.18 if tx_next < 9.0 else 4.72
                b.beam((tx, side * (y_out + 0.14), -0.15), (tx_next, side * (y_n + 0.14), +2.55), 0.14, 0.16,
                       "aw_titanium_bare", bucket="mech")
                b.beam((tx, side * (y_out + 0.14), +2.55), (tx_next, side * (y_n + 0.14), -0.15), 0.12, 0.14,
                       "aw_hull_battleship_grey", bucket="mech")

        # Exposed cylindrical pressurized cryo/salvage storage drums & heavy oxidized copper manifolds tucked in keel galleries!
        for dx in (-8.75, -1.75, +5.25):
            b.cylinder((dx, side * 5.38, +0.55), 0.44, 2.65, "aw_hull_battleship_grey", segs=22, bucket="smooth",
                       rot=(0.0, math.pi * 0.5, 0.0))
            for bx in (dx - 0.85, dx + 0.85):
                b.ring((bx, side * 5.38, +0.55), 0.49, 0.42, 0.14, "aw_accent_champagne_bronze", segs=22, bucket="mech",
                       rot=(0.0, math.pi * 0.5, 0.0))
            b.tube((dx - 1.35, side * 5.26, +1.55), (dx + 1.35, side * 5.26, +1.55), 0.075, "aw_pipe_coolant_cyan", segs=12)
            b.tube((dx - 1.35, side * 5.26, +1.85), (dx + 1.35, side * 5.26, +1.85), 0.075, "aw_pipe_power_amber", segs=12)

    # Solid sub-floor separator slab between Lower Deck (Z=0..+3.05) and Upper Corridor Deck (Z=+3.30) forward of Engineering (X = -2.0 .. +10.8)!
    b.chamfer_box((+4.4, 0.0, +3.08), (12.8, 10.2, 0.38), cut=0.06, mat="aw_hull_tactical_charcoal", bucket="heavy")
    # Solid lower keel aft bulkhead framing open cargo ramp mouth (X = -15.5, open Y in [-2.4, +2.4], Z in [0.0, +2.95])
    for side in (-1.0, +1.0):
        b.chamfer_box((-15.50, side * 3.72, +1.50), (0.48, 2.55, 3.25), cut=0.06, mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.chamfer_box((-15.50, 0.0, +3.18), (0.56, 9.80, 0.52), cut=0.08, mat="aw_hull_battleship_grey", bucket="heavy")
    b.stencil_quad((-15.80, 0.0, +3.18), 3.60, 0.22, region="hazard_chevrons", facing="-X")

    # 2. TWIN UNDERSLUNG ARTICULATED HYDRAULIC SALVAGE GRAPPLER & PLASMA-CUTTER ARMS!
    # Anchored cleanly on heavy armored shoulder turrets under forward salvage keel (X = +10.8, Y = ±2.85, Z = -1.25)
    # extending dramatically forward & slightly splayed outward to X = +18.4 m (unmistakable salvage frigate DNA!)
    for side in (-1.0, +1.0):
        sy = side * 2.85
        # Armored cylindrical shoulder turret housing & oxidized bronze slewing ring under keel chin!
        b.cylinder((+10.80, sy, -1.18), 0.78, 0.72, "aw_hull_battleship_grey", segs=22, bucket="heavy")
        b.ring((+10.80, sy, -1.52), 0.84, 0.62, 0.14, "aw_accent_champagne_bronze", segs=22, bucket="mech")

        # Heavy upper boom arm extending forward & downward: (+10.8, sy, -1.48) -> (+14.8, sy + side*0.65, -2.05)
        p_sh = (+10.80, sy, -1.48)
        p_el = (+14.85, sy + side * 0.72, -1.96)
        p_wr = (+17.75, sy + side * 0.25, -1.35)
        b.beam(p_sh, p_el, 0.42, 0.50, "aw_hull_battleship_grey", bucket="heavy")
        # Chrome hydraulic lift cylinder driving upper boom!
        b.beam((+11.20, sy, -0.96), (+13.95, sy + side * 0.56, -1.54), 0.16, 0.16, "aw_hull_tactical_charcoal", bucket="mech")
        b.cylinder((+13.20, sy + side * 0.42, -1.38), 0.068, 2.20, "aw_chrome_rod", segs=14, bucket="smooth",
                   rot=(0.0, math.pi * 0.5 + 0.18, side * 0.16))
        # Forged elbow pivot knuckle & oxidized bronze bolt cap
        b.cylinder(p_el, 0.34, 0.68, "aw_hull_tactical_charcoal", segs=18, bucket="heavy", rot=(math.pi * 0.5, 0.0, 0.0))
        b.cylinder(p_el, 0.18, 0.78, "aw_accent_champagne_bronze", segs=16, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))

        # Forearm truss extending forward & slightly upward toward salvage target zone!
        b.beam(p_el, p_wr, 0.34, 0.38, "aw_hull_pearl_titanium", bucket="heavy")
        b.beam((+15.20, sy + side * 0.68, -2.28), (+17.20, sy + side * 0.36, -1.78), 0.11, 0.11, "aw_chrome_rod", bucket="mech")
        # Wrist rotator turret
        b.cylinder(p_wr, 0.28, 0.52, "aw_hull_tactical_charcoal", segs=18, bucket="heavy", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((p_wr[0] + 0.24, p_wr[1], p_wr[2]), 0.32, 0.20, 0.10, "aw_accent_champagne_bronze", segs=18, bucket="mech",
               rot=(0.0, math.pi * 0.5, 0.0))

        if side > 0:
            # PORT ARM: Heavy 3-Jaw Articulated Industrial Salvage Grappler Claw!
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
            # STARBOARD ARM: Heavy Focused Plasma Salvage Cutter & Tractor Beam Emitter Head!
            b.chamfer_box((p_wr[0] + 0.58, p_wr[1], p_wr[2]), (0.95, 0.56, 0.52), cut=0.10,
                          mat="aw_hull_battleship_grey", bucket="heavy")
            b.cylinder((p_wr[0] + 1.18, p_wr[1], p_wr[2]), 0.16, 0.55, "aw_titanium_heatblued", segs=18, bucket="mech",
                       rot=(0.0, math.pi * 0.5, 0.0))
            b.ring((p_wr[0] + 1.46, p_wr[1], p_wr[2]), 0.20, 0.11, 0.10, "aw_accent_champagne_bronze", segs=18, bucket="fine",
                   rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((p_wr[0] + 1.44, p_wr[1], p_wr[2]), 0.10, 0.05, "aw_emi_cyan_holo", segs=16, bucket="raw",
                       rot=(0.0, math.pi * 0.5, 0.0))

    # 3. LOWERED AFT VENTRAL CARGO & SALVAGE LOADING RAMP (Hinged at X = -15.5, Z = 0.00 -> Tarmac Z = -3.40!)
    p_hinge = Vector((-15.50, 0.0, -0.06))
    p_tip = Vector((-21.65, 0.0, GROUND_Z + 0.08))
    d_ramp = p_tip - p_hinge
    ramp_len = d_ramp.length
    ramp_pitch = math.atan2(d_ramp.z, -d_ramp.x)  # slopes down toward -X!
    ramp_mid = (p_hinge + p_tip) * 0.5
    b.push_tr((ramp_mid.x, ramp_mid.y, ramp_mid.z), (0.0, ramp_pitch, 0.0))
    b.chamfer_box((0.0, 0.0, 0.0), (ramp_len, 4.45, 0.18), cut=0.04, mat="aw_deck_titanium_plate", bucket="heavy")
    # Heavy traction cleats across cargo ramp surface + faded muted ochre curb borders
    n_cleats = 12
    for ci in range(n_cleats):
        cx = -ramp_len * 0.44 + ci * (ramp_len * 0.88 / max(1, n_cleats - 1))
        b.box((cx, 0.0, +0.105), (0.14, 3.85, 0.032), "aw_hull_tactical_charcoal", bucket="fine")
    for sy_curb in (-2.12, +2.12):
        b.chamfer_box((0.0, sy_curb, +0.14), (ramp_len * 0.96, 0.22, 0.26), cut=0.04,
                      mat="aw_hull_battleship_grey", bucket="mech")
        b.box((0.0, sy_curb * 0.95, +0.28), (ramp_len * 0.90, 0.05, 0.025), "aw_accent_champagne_bronze", bucket="fine")
    b.pop_xform()
    # Twin forged hydraulic ramp actuator pistons bracing cargo ramp flanks
    for sy_p in (-2.28, +2.28):
        b.beam((-15.55, sy_p, +2.35), (-18.60, sy_p, -1.65), 0.11, 0.11, "aw_chrome_rod", bucket="mech")
        b.beam((-15.55, sy_p, +2.35), (-16.85, sy_p, +0.62), 0.19, 0.19, "aw_hull_tactical_charcoal", bucket="mech")

    # 4. REINFORCED QUAD LANDING GEAR SPONSON HOUSINGS (anchoring all 4 capital landing struts cleanly!)
    for gx, gy in ((+7.8, +5.8), (+7.8, -5.8), (-11.2, +6.3), (-11.2, -6.3)):
        b.chamfer_box((gx, gy, +1.05), (3.65, 2.55, 2.35), cut=0.28, mat="aw_hull_battleship_grey", bucket="heavy")
        b.chamfer_box((gx, gy, -0.18), (3.10, 2.25, 0.42), cut=0.24, mat="aw_hull_tactical_charcoal", bucket="heavy")
        b.beam((gx, gy * 0.72, +0.35), (gx, gy, +0.35), 0.55, 0.55, "aw_titanium_bare", bucket="heavy")


# ---------------------------------------------------------------------------
# 4. TWIN SWEPT OUTRIGGER PARABOLIC-HOOD FRIGATE ENGINE PYLONS & STERN SPINE!
# ---------------------------------------------------------------------------

def _build_outrigger_nacelle_pylons_and_stern(b: SovereignBuilder) -> None:
    """Sculpts Sovereign V5's dramatic swept curved outrigger stern pylons carrying the Twin Frigate
    Parabolic-Hood Ion Drive Nacelles at Y = ±11.6 m, X = -16.5 .. -24.5 m, Z = +4.45 m!"""
    # 1. Central Aft Engineering Tail & Auxiliary RCS Thruster Spine (X = -19.2 .. -22.6 m)
    tail_secs = [
        [(-19.2, -5.6, +3.05), (-19.2, -7.8, +4.45), (-19.2, -4.8, +6.85), (-19.2, 0.0, +7.25),
         (-19.2, +4.8, +6.85), (-19.2, +7.8, +4.45), (-19.2, +5.6, +3.05)],
        [(-22.2, -3.4, +3.65), (-22.2, -4.6, +4.65), (-22.2, -2.9, +6.15), (-22.2, 0.0, +6.45),
         (-22.2, +2.9, +6.15), (-22.2, +4.6, +4.65), (-22.2, +3.4, +3.65)],
    ]
    b.loft_sections(tail_secs, mat="aw_hull_battleship_grey", bucket="heavy", cap_start=True, cap_end=True)
    # Recessed twin central stern maneuvering vernier thrusters
    for sy_v in (-1.65, +1.65):
        b.ring((-22.35, sy_v, +4.85), 0.92, 0.62, 0.48, "aw_titanium_heatblued", segs=24, bucket="heavy",
               rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((-22.20, sy_v, +4.85), 0.56, 0.14, "aw_emi_ion_cobalt", segs=22, bucket="raw",
                   rot=(0.0, math.pi * 0.5, 0.0))

    # 2. TWIN SWEPT CURVED OUTRIGGER GULL-ARCH ENGINE PYLONS & PARABOLIC FAIRING COLLARS!
    for side in (-1.0, +1.0):
        # Swept heavy armored aerodynamic wing-pylon bridging Carapace (Y=±6.2) -> Outrigger Nacelle (Y=±11.6)!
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
        # Heavy battleship-slate structural under-pylon torque brace + oxidized bronze leading edge cuff!
        b.beam((-12.2, side * 6.00, +4.60), (-15.6, side * 11.40, +5.05), 0.24, 0.28,
               "aw_accent_champagne_bronze", bucket="heavy")
        b.beam((-15.0, side * 5.20, +2.65), (-17.8, side * 11.40, +4.05), 0.42, 0.52,
               "aw_hull_tactical_charcoal", bucket="heavy")
        # Streamlined forward intake nosecone cowling capping the front of each outrigger ion drive nacelle (X = -13.2 .. -17.6)!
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
        # Forward scoop ring & muted naval-teal nacelle stripe
        b.ring((-12.55, nc_y, nc_z + 0.10), 0.92, 0.56, 0.34, "aw_hull_tactical_charcoal", segs=22, bucket="heavy",
               rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((-12.38, nc_y, nc_z + 0.10), 0.98, 0.88, 0.14, "aw_accent_champagne_bronze", segs=22, bucket="mech",
               rot=(0.0, math.pi * 0.5, 0.0))
        b.box((-15.4, nc_y + side * 2.08, nc_z + 0.35), (2.40, 0.08, 0.52), "aw_accent_deep_teal", bucket="fine")


# ---------------------------------------------------------------------------
# 5. INTERIOR ARCHITECTURAL ALCOVE CHEEKS & SEALED BULKHEADS
# ---------------------------------------------------------------------------

def _build_interior_architectural_seals(b: SovereignBuilder) -> None:
    """Seals Officers' Mess, Captain's Ready Room & 2-Story Reactor Engineering Bay alcoves cleanly (ZERO dark void leaks!)."""
    # Architectural return cheeks sealing Officers' Mess alcove (Port Y > +2.0, X in [+2.0, +6.0], Z = +3.30..+6.55)
    for rx in (+2.02, +5.98):
        b.chamfer_box((rx, +3.35, UPPER_DECK_Z + 1.64), (0.22, 2.75, 3.30), cut=0.03,
                      mat="aw_int_slate_frame", bucket="heavy")
    b.chamfer_box((+4.00, +3.35, UPPER_DECK_Z + 3.24), (4.20, 2.75, 0.22), cut=0.03,
                  mat="aw_int_slate_frame", bucket="heavy")

    # Architectural return cheeks sealing Captain's Ready Room alcove (Stbd Y < -2.0, X in [+2.0, +6.0], Z = +3.30..+6.55)
    for rx in (+2.02, +5.98):
        b.chamfer_box((rx, -3.35, UPPER_DECK_Z + 1.64), (0.22, 2.75, 3.30), cut=0.03,
                      mat="aw_int_slate_frame", bucket="heavy")
    b.chamfer_box((+4.00, -3.35, UPPER_DECK_Z + 3.24), (4.20, 2.75, 0.22), cut=0.03,
                  mat="aw_int_slate_frame", bucket="heavy")
    # Backing bulkheads behind Life Support & Switchboard bays on Starboard corridor wall
    b.chamfer_box((+0.30, -3.22, UPPER_DECK_Z + 1.64), (3.40, 0.24, 3.30), cut=0.03,
                  mat="aw_int_slate_frame", bucket="heavy")
    b.chamfer_box((+8.00, -2.85, UPPER_DECK_Z + 1.64), (3.80, 0.24, 3.30), cut=0.03,
                  mat="aw_int_slate_frame", bucket="heavy")

    # 2-Story Reactor Cathedral Deck Flanking Floors (solid matte steel plating outside central 4m grate trench!)
    for side in (-1.0, +1.0):
        b.chamfer_box((-8.5, side * 3.45, -0.09), (13.0, 2.95, 0.18), cut=0.03,
                      mat="aw_deck_titanium_plate", bucket="plate")
    # Upper Mezzanine side catwalk platforms flanking the 2-Story Reactor Atrium (Z = +3.30)
    for side in (-1.0, +1.0):
        b.chamfer_box((-8.5, side * 4.35, UPPER_DECK_Z - 0.10), (12.8, 1.35, 0.20), cut=0.03,
                      mat="aw_deck_titanium_plate", bucket="plate")
    # Forward Engineering lower bulkhead wall separating Lower Engineering (X = -2.05) from solid forward keel machinery!
    b.chamfer_box((-2.05, 0.0, +1.62), (0.32, 9.80, 3.30), cut=0.05, mat="aw_int_slate_frame", bucket="heavy")


# ---------------------------------------------------------------------------
# Aurelian Works Modular Kit Mesh Cache & Spawner
# ---------------------------------------------------------------------------

def _get_aw_mesh(
    part_id: str,
    aw_mats: dict[str, bpy.types.Material],
    cache: dict[str, bpy.types.Mesh],
) -> bpy.types.Mesh:
    key = f"sov5_aw__{part_id}"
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
# Master Assembly: Sovereign V5 GLB + `SpaceShipSystems.cpp` Compatible Report
# ---------------------------------------------------------------------------

def build_sovereign_v5_scene(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material] | None = None,
    kit_cache: dict[str, bpy.types.Mesh] | None = None,
    export_glb: bool = True,
    out_dir: str = SOVEREIGN_OUT_DIR,
) -> tuple[list[bpy.types.Object], dict[str, Any]]:
    """Assembles Sovereign V5 (`Aurelian Works` ~48 m Asymmetric Deep-Space Exploration & Salvage Frigate)."""
    os.makedirs(out_dir, exist_ok=True)
    base_mats = build_aurelian_concord_materials(livery="standard", wear=0.18) if mats is None else mats
    aw_mats = _build_sovereign_materials(base_mats)
    if kit_cache is None:
        kit_cache = {}

    objs: list[bpy.types.Object] = []
    used_parts: set[str] = set()

    # 1. Sculpted Broad Curved Saucer Carapace + Recessed Trussed Salvage Keel + Offset Bridge Wing + Outrigger Pylons
    b = SovereignBuilder("sovereign_v5_hull_exterior")
    _build_curved_saucer_upper_carapace(b)
    _build_asymmetric_bow_bridge_and_prow(b)
    _build_recessed_salvage_keel_and_arms(b)
    _build_outrigger_nacelle_pylons_and_stern(b)
    _build_interior_architectural_seals(b)
    hull_obj = b.finish(aw_mats)
    objs.append(hull_obj)

    def place_aw(
        pid: str,
        name: str,
        pos: tuple[float, float, float],
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = 1.0,
    ) -> bpy.types.Object:
        used_parts.add(pid)
        mesh = _get_aw_mesh(pid, aw_mats, kit_cache)
        ob = _spawn(scene, mesh, f"sov_{name}", pos, rot_deg, scale)
        objs.append(ob)
        return ob

    # ==================================================================
    # 2. AURELIAN WORKS EXTERIOR NAVAL HARDWARE (`aw_ext_*`)
    # ==================================================================
    # Twin Sculpted Outrigger Parabolic-Hood Frigate Engine Nacelles (`aw_ext_capital_ion_drive_block`, scaled 1.38x!)
    # Local bbox: X in [-2.59, +2.48], Z in [0.0, 3.14] (center Z ~ 1.48) -> placed at Z = +3.18 so core centers at +5.22!
    place_aw("aw_ext_capital_ion_drive_block", "engine_nacelle_port", (-20.40, +11.65, +3.15), (0, 0, 0), 1.38)
    place_aw("aw_ext_capital_ion_drive_block", "engine_nacelle_stbd", (-20.40, -11.65, +3.15), (0, 0, 0), 1.38)

    # Dorsal Heavy Twin Railgun Turret (`aw_ext_heavy_naval_turret_s5`, scaled 0.84x) on elevated spine barbette!
    place_aw("aw_ext_heavy_naval_turret_s5", "dorsal_railgun_turret", (-5.80, +0.55, +9.06), (0, 0, -14), 0.84)

    # Offset Cantilevered Naval Radar / Sensor Mast on Aft Starboard Terrace!
    place_aw("aw_ext_conning_tower_radar_mast", "aft_sensor_mast", (-10.40, -4.85, +8.08), (0, 0, 0), 0.88)

    # Balancing Port Bow Hardware: Escape-Pod Launch Bank + CIWS Point-Defense Turret + Prow Chevron Arch!
    place_aw("aw_ext_escape_pod_launch_bank",      "port_escape_pods",  (+11.80, +8.45, +4.05), (0, 0, 166), 0.96)
    place_aw("aw_ext_ciws_point_defense_turret",   "port_bow_ciws",     (+15.40, +5.10, +6.38), (0, 0, -12), 0.94)
    place_aw("aw_ext_prow_approach_chevron_block", "prow_chevron_arch", (+12.40, +0.45, +2.85), (0, 0, -90), 0.92)

    # Dorsal Survey Probe VLS Silo Bay + Recessed Thermal Radiator Trenches + Port Docking Umbilical!
    place_aw("aw_ext_vls_torpedo_silo_bay",    "dorsal_vls_probes", (+4.20,  0.00, +8.48), (0, 0, 0),   0.82)
    place_aw("aw_ext_capital_radiator_trench", "dorsal_rad_port",   (-14.20, +2.45, +8.05), (0, 0, 0),  0.80)
    place_aw("aw_ext_capital_radiator_trench", "dorsal_rad_stbd",   (-14.20, -2.45, +8.05), (0, 0, 0),  0.80)
    # Recessed thermal louver trenches tucked neatly inside recessed ventral keel bays (subtle dark industrial glow!)
    place_aw("aw_ext_capital_radiator_trench", "keel_rad_port",     (-5.20, +5.04, +1.55), (-90, 0, 0), 0.64)
    place_aw("aw_ext_capital_radiator_trench", "keel_rad_stbd",     (-5.20, -5.04, +1.55), (+90, 0, 0), 0.64)
    # Port Flank Heavy Ship-to-Station Docking Collar Umbilical!
    place_aw("aw_ext_naval_docking_umbilical", "port_docking_ring", (-1.00, +11.95, +4.85), (-90, 0, 0), 0.86)
    # Flush Naval Belt Armor Plates seated cleanly along the flat recessed dark-slate keel flanks!
    place_aw("aw_ext_belt_armor_plate_4m", "belt_armor_stbd", (+1.80, -5.12, +1.55), (+90, 0, 0), 0.78)
    place_aw("aw_ext_belt_armor_plate_4m", "belt_armor_port", (+1.80, +5.12, +1.55), (-90, 0, 0), 0.78)

    # Heavy Articulated Quad Landing Struts (`aw_ext_capital_landing_strut`) seated 100% FLUSH on Concrete Tarmac!
    for lname, lx, ly, lrot in (
        ("gear_fore_port",  +7.80, +5.80,  (0, 0, 0)),
        ("gear_fore_stbd",  +7.80, -5.80,  (0, 0, 180)),
        ("gear_aft_port",  -11.20, +6.30,  (0, 0, 0)),
        ("gear_aft_stbd",  -11.20, -6.30,  (0, 0, 180)),
    ):
        lg = place_aw("aw_ext_capital_landing_strut", lname, (lx, ly, GROUND_Z), lrot, 0.98)
        _ground_object_z(lg, GROUND_Z)

    # ==================================================================
    # 3. OFFSET STARBOARD PANORAMIC COMMAND BRIDGE (`aw_bridge_*`, Z = +3.30 m!)
    # ==================================================================
    # Sweeping 4-Bay Curved Panoramic Armored Mullion Window Arc around (X = +16.4, Y = -5.60), R = 5.52 m!
    arc_cx, arc_cy, arc_r = +16.40, BRIDGE_CY, 5.52
    for idx_w, ang_d in enumerate((-72.0, -36.0, 0.0, +36.0)):
        ar = math.radians(ang_d)
        # Forward +X at ang_d=0, sweeping Starboard (-Y) for negative ang_d & Port (+Y) for positive ang_d
        wx = arc_cx + math.cos(ar) * arc_r
        wy = arc_cy + math.sin(ar) * arc_r
        place_aw("aw_bridge_panoramic_mullion_bay", f"bridge_win_{idx_w}", (wx, wy, UPPER_DECK_Z),
                 (0.0, 0.0, -90.0 + ang_d), 1.0)

    # Bridge Deck Grate Spine + Vaulted Coffered Ceiling
    place_aw("aw_int_naval_deck_grate_4m",    "bridge_deck_aft", (+14.8, BRIDGE_CY, UPPER_DECK_Z))
    place_aw("aw_int_naval_deck_grate_4m",    "bridge_deck_fwd", (+18.8, BRIDGE_CY, UPPER_DECK_Z))
    place_aw("aw_int_vaulted_ceiling_bay_4m", "bridge_ceil_aft", (+14.8, BRIDGE_CY, UPPER_DECK_Z))
    place_aw("aw_int_vaulted_ceiling_bay_4m", "bridge_ceil_fwd", (+18.8, BRIDGE_CY, UPPER_DECK_Z))

    # Hero Aurelian Bridge Stations (100% unobstructed panoramic sightlines out the offset bow!)
    place_aw("aw_bridge_fleet_holo_table",    "bridge_holo_table",   (+16.85, BRIDGE_CY,        UPPER_DECK_Z), (0, 0, -72))
    place_aw("aw_bridge_captains_throne",     "bridge_capt_throne",  (+14.25, BRIDGE_CY - 1.10, UPPER_DECK_Z), (0, 0, -72))
    place_aw("aw_bridge_helm_station_wrap",   "bridge_helm_wrap",    (+19.55, BRIDGE_CY,        UPPER_DECK_Z), (0, 0, -90))
    place_aw("aw_bridge_cic_weapons_console", "bridge_cic_port",     (+18.20, BRIDGE_CY + 2.45, UPPER_DECK_Z), (0, 0, -122))
    place_aw("aw_bridge_cic_weapons_console", "bridge_cic_stbd",     (+18.20, BRIDGE_CY - 2.45, UPPER_DECK_Z), (0, 0, -58))
    place_aw("aw_bridge_overhead_status_bar", "bridge_status_bar",   (+19.50, BRIDGE_CY,        UPPER_DECK_Z + 2.74), (0, 0, -90))
    # CIC Optical Mainframe recessed flush against aft-starboard corner wall (100% clear of bridge camera!)
    place_aw("aw_sys_cic_server_bank_s3",     "bridge_cic_servers",  (+12.15, BRIDGE_CY - 3.85, UPPER_DECK_Z), (0, 0, -90))

    # ==================================================================
    # 4. MAIN UPPER DECK CORRIDOR, OFFICERS' MESS & CAPTAIN'S READY ROOM (Z = +3.30 m!)
    # ==================================================================
    for cx in (+0.0, +4.0, +8.0):
        place_aw("aw_int_naval_deck_grate_4m",    f"spine_floor_{cx:+.0f}", (cx, 0.0, UPPER_DECK_Z))
        place_aw("aw_int_vaulted_ceiling_bay_4m", f"spine_ceil_{cx:+.0f}",  (cx, 0.0, UPPER_DECK_Z))

    # Port Side (Y = +2.00): Grand Aurelian Pearl/Bronze Corridor Walls + Open Officers' Mess Lounge!
    place_aw("aw_int_naval_corridor_wall_4m", "corr_wall_port_aft", (+0.0, +2.00, UPPER_DECK_Z))
    place_aw("aw_int_officers_mess_lounge_4m", "officers_mess",     (+4.0, +3.18, UPPER_DECK_Z))
    place_aw("aw_int_naval_corridor_wall_4m", "corr_wall_port_fwd", (+8.0, +2.00, UPPER_DECK_Z))

    # Starboard Side (Y = -2.00, rot=180): Physicalized Life Support + Captain's Ready Room + Switchboard!
    place_aw("aw_sys_life_support_plant_s3",    "bay_life_support",    (+0.45, -2.42, UPPER_DECK_Z), (0, 0, 180))
    place_aw("aw_int_captains_ready_room_4m",   "captains_ready_room", (+4.00, -3.12, UPPER_DECK_Z), (0, 0, 180))
    place_aw("aw_sys_breaker_switchboard_s3",   "bay_switchboard",     (+7.85, -2.04, UPPER_DECK_Z), (0, 0, 180))
    place_aw("aw_sys_capital_conduit_trunk_4m", "corr_trunk_aft",      (+0.00, -2.05, UPPER_DECK_Z + 2.66), (0, 0, 180))
    place_aw("aw_sys_capital_conduit_trunk_4m", "corr_trunk_fwd",      (+8.00, -2.05, UPPER_DECK_Z + 2.66), (0, 0, 180))

    # Monumental Armored Twin-Leaf Pressure Blast Bulkhead Doors Fore & Aft!
    place_aw("aw_int_armored_blast_bulkhead_4m", "bulkhead_eng_mezz",  (-2.05, 0.0, UPPER_DECK_Z))
    place_aw("aw_int_armored_blast_bulkhead_4m", "bulkhead_bridge_fwd", (+10.10, 0.0, UPPER_DECK_Z))

    # ==================================================================
    # 5. 2-STORY ENGINEERING & PARABOLIC REACTOR CATHEDRAL (Z = 0.00 .. +6.60 m!)
    # ==================================================================
    for ex in (-4.5, -8.5, -12.5):
        place_aw("aw_int_naval_deck_grate_4m", f"eng_floor_{ex:+.0f}", (ex, 0.0, LOWER_DECK_Z))

    # Hero Centerpiece: Monumental 6.2 m Parabolic S3 Fusion Reactor Core spanning BOTH decks!
    place_aw("aw_sys_reactor_cathedral_s3",    "reactor_cathedral_s3", (-10.65, +0.35, LOWER_DECK_Z), (0, 0, 18))
    # Capital Twin-Ring Gravimetric Jump Spool flanking Reactor Starboard-Aft!
    place_aw("aw_sys_jump_drive_cathedral_s3", "jump_drive_s3",        (-11.40, -3.15, LOWER_DECK_Z), (0, 0, +62))
    # Interactive Dedicated Engine Room Control Console facing the Fusion Reactor Core!
    place_aw("aw_sys_engine_control_console",  "engine_ctrl_console",  (-6.60, +1.35, LOWER_DECK_Z),  (0, 0, +114))

    # Port Engineering S3 Physicalized System Bays (Y = +4.42 facing -Y into Reactor Hall!)
    place_aw("aw_sys_shield_array_s3",         "bay_shield_s3",      (-5.20, +4.42, LOWER_DECK_Z), (0, 0, 0))
    place_aw("aw_sys_cryo_chiller_bank_s3",    "bay_cryo_s3",        (-8.00, +4.42, LOWER_DECK_Z), (0, 0, 0))
    place_aw("aw_sys_turret_capacitor_s3",     "bay_capacitor_s3",   (-10.80, +4.42, LOWER_DECK_Z), (0, 0, 0))
    # Overhead Heavy Triple-Pipe Capital Conduit Trunks above S3 wall bays!
    place_aw("aw_sys_capital_conduit_trunk_4m", "eng_trunk_port_1",  (-6.00, +4.78, +3.12), (0, 0, 0))
    place_aw("aw_sys_capital_conduit_trunk_4m", "eng_trunk_port_2",  (-10.00, +4.78, +3.12), (0, 0, 0))

    # Upper Mezzanine Architectural Wall Bays + Hangar Gantry Catwalks + Double-Deck Stairwell!
    for mx in (-5.5, -9.5, -13.0):
        place_aw("aw_int_naval_corridor_wall_4m", f"eng_up_wall_p_{mx:+.0f}", (mx, +4.82, UPPER_DECK_Z), (0, 0, 0))
        place_aw("aw_int_naval_corridor_wall_4m", f"eng_up_wall_s_{mx:+.0f}", (mx, -4.82, UPPER_DECK_Z), (0, 0, 180))
    place_aw("aw_int_hangar_gantry_catwalk_4m", "mezz_catwalk_port",  (-9.60, +3.85, UPPER_DECK_Z), (0, 0, 0))
    place_aw("aw_int_hangar_gantry_catwalk_4m", "mezz_catwalk_stbd",  (-10.40, -3.85, UPPER_DECK_Z), (0, 0, 180))
    # Grand Twin-Deck Companionway Stairwell climbing from Lower Engineering (X=-7.6) up to Upper Mezzanine (X=-4.0, Z=+3.30)!
    place_aw("aw_int_double_deck_stairwell_4m", "eng_stairwell",      (-5.65, -3.50, LOWER_DECK_Z), (0, 0, 0),
             (1.0, 1.0, UPPER_DECK_Z / 3.20))

    # ==================================================================
    # 6. COMPUTE BOUNDS, EXPORT MULTI-MATERIAL GLB & GAMEPLAY REPORT JSON
    # ==================================================================
    bpy.context.view_layer.update()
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

    glb_path = os.path.join(out_dir, "sovereign_v5.glb")
    glb_info: dict[str, Any] = {}
    if export_glb:
        export_objs_glb(objs, glb_path)
        glb_info = inspect_glb_materials(glb_path)

    report: dict[str, Any] = {
        "name": "sovereign_v5",
        "display_name": "Sovereign V5",
        "version": "v5_aurelian_asymmetric_salvage_frigate",
        "manufacturer": "Aurelian Works",
        "hull_registry": "SOVEREIGN // AW-03",
        "class": "frigate",
        "role": "Asymmetric Deep-Space Exploration & Salvage Frigate",
        "seats": 5,
        "triangles": total_tris,
        "object_count": len(objs),
        "kit_parts_used": sorted(used_parts),
        "kit_part_type_count": len(used_parts),
        "materials": sorted(all_mat_names),
        "glb": os.path.basename(glb_path),
        "glb_verification": glb_info,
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
        "seat": {"f": 19.25, "r": -BRIDGE_CY, "u": UPPER_DECK_Z},
        "pilot_eye": {"f": 19.35, "r": -BRIDGE_CY, "u": UPPER_DECK_Z + 1.38},
        "stand_by_seat": {"f": 18.10, "r": -BRIDGE_CY, "u": UPPER_DECK_Z},
        "boarding_point": {"f": -22.20, "r": 0.0, "u": GROUND_Z},
        "ramp": {"hinge_f": -15.50, "hinge_r": 0.0, "hinge_u": LOWER_DECK_Z, "width": 4.45},
        "rooms": [
            {"name": "engineering_reactor", "label": "2-STORY REACTOR CATHEDRAL", "box": {"f": [-14.8, -2.1], "r": [-4.8, 4.8], "u": [0.0, 6.5]}},
            {"name": "spine_corridor",      "label": "MAIN NAVAL CORRIDOR",       "box": {"f": [-2.0, 10.1], "r": [-2.0, 2.0], "u": [3.3, 6.5]}},
            {"name": "officers_mess",       "label": "OFFICERS' MESS LOUNGE",     "box": {"f": [2.0, 6.0], "r": [-4.5, -2.0], "u": [3.3, 6.5]}},
            {"name": "captains_ready_room", "label": "CAPTAIN'S READY ROOM",      "box": {"f": [2.0, 6.0], "r": [2.0, 4.4], "u": [3.3, 6.5]}},
            {"name": "command_bridge",      "label": "STARBOARD PANORAMIC BRIDGE", "box": {"f": [11.4, 22.3], "r": [1.8, 9.6], "u": [3.3, 6.5]}},
        ],
        "stations": [
            {"name": "helm_pilot",     "role": "pilot",     "seat": {"f": 19.25, "r": -BRIDGE_CY,        "u": UPPER_DECK_Z}, "stand": {"f": 18.1, "r": -BRIDGE_CY, "u": UPPER_DECK_Z}, "faces": [1.0, 0.0, 0.0]},
            {"name": "captain_throne", "role": "captain",   "seat": {"f": 14.20, "r": -(BRIDGE_CY - 0.85), "u": UPPER_DECK_Z}, "stand": {"f": 15.2, "r": -BRIDGE_CY, "u": UPPER_DECK_Z}, "faces": [1.0, 0.0, 0.0]},
            {"name": "cic_gunner_p",   "role": "gunner",    "seat": {"f": 18.20, "r": -(BRIDGE_CY + 2.45), "u": UPPER_DECK_Z}, "stand": {"f": 17.5, "r": -(BRIDGE_CY + 1.8), "u": UPPER_DECK_Z}, "faces": [0.85, -0.52, 0.0]},
            {"name": "cic_salvage_s",  "role": "navigator", "seat": {"f": 18.20, "r": -(BRIDGE_CY - 2.45), "u": UPPER_DECK_Z}, "stand": {"f": 17.5, "r": -(BRIDGE_CY - 1.8), "u": UPPER_DECK_Z}, "faces": [0.85, 0.52, 0.0]},
            {"name": "chief_engineer", "role": "engineer",  "seat": {"f": -6.60, "r": -1.35,             "u": LOWER_DECK_Z}, "stand": {"f": -5.6, "r": -1.0, "u": LOWER_DECK_Z}, "faces": [-0.92, 0.39, 0.0]},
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
            {"name": "port_bow_ciws",     "mount": pt_s(+15.40, +5.10, +6.38), "up": [0.0, 0.0, 1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "cic_salvage_s"},
        ],
        "salvage_arms": [
            {"name": "port_grappler_claw",  "tip": pt_s(+19.25, +3.10, -1.35), "kind": "grappler"},
            {"name": "stbd_plasma_cutter",  "tip": pt_s(+19.20, -3.10, -1.35), "kind": "cutter"},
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
    }

    if export_glb:
        rep_path = os.path.join(out_dir, "sovereign_v5_report.json")
        with open(rep_path, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
        print(
            f"[build_sovereign_v5] COMPLETE: {length}m L x {width}m W x {height}m H | "
            f"{total_tris:,d} tris | {len(used_parts)} aw_* kit types | "
            f"{glb_info.get('material_count', 0)} mats | {glb_info.get('file_bytes', 0) // 1024:,d} KB -> {glb_path}",
            flush=True,
        )

    return objs, report


def main() -> int:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_sovereign_v5_scene(bpy.context.scene, export_glb=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
