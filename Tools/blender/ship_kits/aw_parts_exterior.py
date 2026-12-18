"""Aurelian Works & Concord Naval Yards — Category 4: Heavy Naval Exterior Hardware (12 Tier-3 AAA Parts).

Embodies the dual Star-Citizen naval identity:
  - Aurelian Works (Corvette / Exploration Cruisers): Warm Pearl-Titanium + Deep Naval Slate +
    Brushed Champagne-Bronze compound-chamfered armor.
  - Concord Naval Yards (Capital Fleet Carriers / Warships): Heavy Battleship Titanium-Grey +
    Dark Tactical Charcoal + Naval Warning Ochre flight-deck markings, sunken turret barbettes,
    open-throat hexagonal ion drives, glowing thermal radiator trenches & VLS torpedo bays.
  - Powered by `loc_kit/tier3_detail_lib.py` (`Tier3Adapter` -> `_AW_T3_PALETTE`)
  - 100% opaque Nanite-safe geometry (ZERO translucent glass slots!)
  - Exact outer bounding boxes (<= +-3% drift) & mounting origins preserved for all V7 ships
"""

from __future__ import annotations

import math
import os
import sys
from typing import Callable

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
_LOC_KIT_DIR = os.path.join(_BLENDER_DIR, "loc_kit")
for _p in (_BLENDER_DIR, _LOC_KIT_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import tier3_detail_lib as t3  # noqa: E402
from ship_kits.aw_materials_lib import AurelianBuilder  # noqa: E402


_AW_T3_PALETTE: dict[str, str] = {
    "hull": "aw_hull_pearl_titanium",
    "gunmetal": "aw_hull_battleship_grey",
    "frame": "aw_hull_naval_slate",
    "dark": "aw_hull_tactical_charcoal",
    "chrome": "aw_titanium_bare",
    "brass": "aw_accent_champagne_bronze",
    "copper": "aw_copper_coil",
    "rubber": "aw_hose_rubber",
    "fabric": "aw_leather_navy",
    "wood": "aw_table_composite",
    "concrete": "aw_deck_titanium_plate",
    "grate": "aw_deck_grate",
    "ceramic": "aw_armor_carbon",
    "accent": "aw_accent_champagne_bronze",
    "accent_red": "aw_accent_crimson",
    "accent_blue": "aw_accent_deep_teal",
    "hazard": "aw_accent_warning_ochre",
    "emi_cyan": "aw_emi_cyan_holo",
    "emi_amber": "aw_emi_amber_warn",
    "emi_warm": "aw_emi_warm_cove",
    "emi_red": "aw_emi_crimson",
    "emi_green": "aw_emi_emerald",
    "ui_screen": "aw_ui_mfd",
    "signage": "aw_decal_stencil",
}


def _aw_ad(b: AurelianBuilder) -> t3.Tier3Adapter:
    return t3.Tier3Adapter(b, palette=_AW_T3_PALETTE)


def _hex_yz_ring(x: float, ry: float, rz: float, cz: float = 0.0) -> list[tuple[float, float, float]]:
    """Monumental 8-point chamfered hexagonal/octagonal capital nacelle profile in YZ plane at X."""
    return [
        (x, -ry * 0.58, cz - rz),
        (x, +ry * 0.58, cz - rz),
        (x, +ry,        cz - rz * 0.42),
        (x, +ry,        cz + rz * 0.42),
        (x, +ry * 0.58, cz + rz),
        (x, -ry * 0.58, cz + rz),
        (x, -ry,        cz + rz * 0.42),
        (x, -ry,        cz - rz * 0.42),
    ]


def build_aw_ext_capital_ion_drive_block(b: AurelianBuilder) -> None:
    """25. Sculptural curved-arch capital ion drive pod w/ HOLLOW throat, Tier-3 radiator banks, manifolds & actuators."""
    ad = _aw_ad(b)
    cz = 1.48
    core_secs = [
        _hex_yz_ring(+2.22, 1.06, 0.94, cz),
        _hex_yz_ring(+1.40, 1.28, 1.12, cz + 0.02),
        _hex_yz_ring(+0.05, 1.32, 1.16, cz + 0.03),
        _hex_yz_ring(-1.12, 1.24, 1.08, cz + 0.01),
        _hex_yz_ring(-1.55, 1.12, 0.98, cz),
    ]
    b.loft_sections(core_secs, mat="aw_hull_tactical_charcoal", bucket="heavy", cap_start=True, cap_end=False)

    for rx in (+1.45, +0.92, +0.38, -0.16, -0.70, -1.16):
        b.ring((rx, 0.0, cz + 0.02), 1.38, 1.24, 0.10, "aw_hull_battleship_grey", segs=24, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    for sy in (-1.0, 1.0):
        b.tube((+1.80, sy * 1.35, cz + 0.22), (-1.22, sy * 1.26, cz + 0.16), 0.055, "aw_copper_coil", segs=14)
        b.tube((+1.80, sy * 1.36, cz - 0.16), (-1.22, sy * 1.26, cz - 0.14), 0.048, "aw_pipe_coolant_cyan", segs=14)

    def _curved_cowl_ring(x: float, w_half: float, h_top: float, h_drop: float, thick: float = 0.12) -> list[tuple[float, float, float]]:
        pts_out: list[tuple[float, float, float]] = []
        pts_in: list[tuple[float, float, float]] = []
        n_arc = 7
        for i in range(n_arc):
            ang = math.radians(-18.0 + i * (216.0 / (n_arc - 1)))
            cy = math.cos(ang) * w_half
            sz = math.sin(ang) * h_top if math.sin(ang) >= 0 else math.sin(ang) * h_drop
            pts_out.append((x, cy, cz + sz))
            pts_in.append((x, cy * (1.0 - thick / w_half), cz + sz - thick))
        return pts_out + list(reversed(pts_in))

    cowl_secs = [
        _curved_cowl_ring(+2.05, 1.34, 1.24, 0.42, 0.09),
        _curved_cowl_ring(+1.35, 1.62, 1.48, 0.52, 0.12),
        _curved_cowl_ring(+0.10, 1.68, 1.54, 0.54, 0.13),
        _curved_cowl_ring(-0.98, 1.54, 1.40, 0.48, 0.11),
        _curved_cowl_ring(-1.42, 1.38, 1.26, 0.40, 0.09),
    ]
    b.loft_sections(cowl_secs, mat="aw_hull_pearl_titanium", bucket="plate", cap_start=True, cap_end=True)

    # Lower battleship-grey belly fairing + structural web gussets + dorsal spine crest w/ Tier-3 rivet seams & hatches!
    b.chamfer_box((+0.25, 0.0, 0.18), (2.86, 1.56, 0.36), cut=0.10, mat="aw_hull_tactical_charcoal", bucket="heavy")
    spine_pts = [(+1.95, cz + 1.18), (+1.25, cz + 1.66), (-0.90, cz + 1.60), (-1.45, cz + 1.24)]
    b.extrude_poly(spine_pts, 0.44, axis="Y", center=(0.0, 0.0, 0.0), mat="aw_hull_naval_slate", bucket="heavy")
    b.box((+0.20, 0.0, cz + 1.64), (2.10, 0.14, 0.045), "aw_accent_champagne_bronze", bucket="fine")
    for sy in (-0.18, +0.18):
        t3.add_rivet_seam_strip(
            ad, p0=(+1.16, sy, cz + 1.63), p1=(-0.84, sy, cz + 1.58),
            width=0.056, thick=0.010, pitch=0.22, rivet_r=0.007, up=(0.0, 0.0, 1.0),
            strip_mat="gunmetal", rivet_mat="brass",
        )
    for rx in (+0.78, -0.34):
        t3.add_recessed_hex_bolt_plate(
            ad, center=(rx, 0.0, cz + 1.615), width=0.52, height=0.34, thick=0.020,
            cols=3, rows=2, bolt_r=0.010, plate_mat="frame", bolt_mat="brass",
        )

    # Side cheek fairings: Tier-3 louver banks, multi-fin radiator banks, flanged coolant manifolds & braided looms!
    for sy in (-1.0, 1.0):
        rot_y = (0.0, 0.0, 0.0 if sy < 0 else math.pi)
        cheek_secs = [
            [(+1.75, sy * 1.26, cz - 0.58), (+1.75, sy * 1.52, cz - 0.52), (+1.75, sy * 1.58, cz + 0.06), (+1.75, sy * 1.26, cz + 0.10)],
            [(+0.20, sy * 1.32, cz - 0.68), (+0.20, sy * 1.66, cz - 0.58), (+0.20, sy * 1.72, cz + 0.10), (+0.20, sy * 1.32, cz + 0.14)],
            [(-1.18, sy * 1.22, cz - 0.58), (-1.18, sy * 1.52, cz - 0.48), (-1.18, sy * 1.56, cz + 0.06), (-1.18, sy * 1.22, cz + 0.10)],
        ]
        b.loft_sections(cheek_secs, mat="aw_hull_battleship_grey", bucket="heavy")
        b.box((+0.20, sy * 1.69, cz - 0.10), (2.06, 0.032, 0.085), "aw_accent_champagne_bronze", bucket="fine")
        t3.add_angled_louver_vent_grille(
            ad, center=(+0.80, sy * 1.64, cz - 0.34), width=0.92, height=0.36, depth=0.075,
            blade_count=7, angle_deg=32.0, rot=rot_y,
            frame_mat="dark", blade_mat="chrome", plenum_mat="ceramic", bolt_mat="brass",
        )
        t3.add_cooling_fin_heatsink_block(
            ad, center=(-0.44, sy * 1.56, cz + 0.18), width=0.86, depth=0.11, height=0.32,
            fin_count=12, rot=rot_y, fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        )
        t3.add_braided_hose_loom(
            ad,
            p0=(+1.65, sy * 1.38, cz - 0.56),
            p1=(+0.68, sy * 1.48, cz - 0.68),
            p2=(-0.38, sy * 1.46, cz - 0.66),
            p3=(-1.24, sy * 1.32, cz - 0.48),
            radius=0.034, strands=2, segs=16, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
        t3.add_gusset_bracket_rib(
            ad, center=(+0.25, sy * 0.78, 0.32), length=0.36, height=0.30, thick=0.036,
            flange_w=0.095, lightening_holes=2, rot=(0.0, 0.0, math.pi * 0.5 if sy > 0 else -math.pi * 0.5),
            mat="frame", flange_mat="dark", bolt_mat="brass",
        )
        b.stencil_quad((-0.44, sy * 1.665, cz - 0.34), 0.86, 0.24, region="concord_cvn", facing="+Y" if sy > 0 else "-Y")

    # Forward armored reactor-feed bulkhead manifold plate + flanged coolant elbow manifolds!
    b.chamfer_box((+2.26, 0.0, cz), (0.20, 1.88, 1.54), cut=0.22, mat="aw_hull_tactical_charcoal", bucket="heavy", axis="X")
    for sy in (-0.52, +0.52):
        b.cylinder((+2.36, sy, cz), 0.24, 0.24, "aw_copper_coil", segs=18, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        t3.add_flanged_pipe_elbow_manifold(
            ad, center=(+2.24, sy * 1.10, cz - 0.36), pipe_r=0.075, bend_r=0.20, angle_deg=90.0,
            bolt_count=6, rot=(0.0, -math.pi * 0.5, 0.0),
            pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass",
        )

    # AFT COLOSSAL HOLLOW OPEN ION EXHAUST THROAT (-X)
    b.ring((-1.52, 0.0, cz), 1.26, 0.98, 0.42, "aw_titanium_bare", segs=36, bucket="heavy", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((-1.86, 0.0, cz), 1.02, 0.88, 1.08, "aw_titanium_heatblued", segs=36, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((-1.26, 0.0, cz), 0.89, 0.14, "aw_emi_ion_cobalt", segs=36, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((-1.56, 0.0, cz), 0.84, 0.72, 0.14, "aw_emi_ion_cobalt", segs=36, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((-1.88, 0.0, cz), 0.78, 0.68, 0.12, "aw_emi_cyan_holo", segs=36, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((-2.16, 0.0, cz), 0.72, 0.64, 0.08, "aw_emi_ion_cobalt", segs=36, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    b.lathe([(0.34, 0.0), (0.26, 0.36), (0.09, 0.78)], center=(-1.32, 0.0, cz), segs=28,
            mat="aw_titanium_heatblued", bucket="smooth", rot=(0.0, -math.pi * 0.5, 0.0), closed=False)
    b.sphere((-2.10, 0.0, cz), 0.095, "aw_emi_cyan_holo", u_segs=20, v_segs=14, bucket="raw")
    for fi in range(8):
        fa = 2.0 * math.pi * fi / 8
        b.push_tr((-1.72, 0.0, cz), (fa, 0.0, 0.0))
        b.box((0.0, 0.54, 0.0), (0.38, 0.58, 0.044), "aw_hull_tactical_charcoal", bucket="mech")
        b.box((-0.18, 0.54, 0.0), (0.04, 0.50, 0.022), "aw_emi_cyan_holo", bucket="raw")
        b.pop_xform()

    n_petals = 12
    for i in range(n_petals):
        a = 2.0 * math.pi * i / n_petals + math.pi / n_petals
        b.push_tr((-1.54, 0.0, cz), (a, 0.0, 0.0))
        b.push_tr((0.0, 1.08, 0.0), (0.0, 0.0, -0.15))
        b.chamfer_box((-0.52, 0.03, 0.0), (1.08, 0.11, 0.48), cut=0.028, mat="aw_hull_naval_slate", bucket="heavy")
        b.box((-0.50, -0.042, 0.0), (1.00, 0.042, 0.40), "aw_titanium_heatblued", bucket="plate")
        b.box((-0.48, +0.092, 0.0), (0.90, 0.036, 0.085), "aw_accent_champagne_bronze" if i % 2 == 0 else "aw_titanium_bare", bucket="mech")
        b.pop_xform()
        if i % 2 == 0:
            t3.add_telescoping_hydraulic_piston(
                ad, p0=(+0.22, 1.24, 0.0), p1=(-0.82, 1.06, 0.0), barrel_r=0.052, extend_frac=0.46, stages=1,
                barrel_mat="dark", collar_mat="brass", rod_mat="chrome", seal_mat="rubber",
            )
        else:
            b.hydraulic_piston((+0.22, 1.24, 0.0), (-0.82, 1.06, 0.0), barrel_r=0.056, barrel_frac=0.52,
                               barrel_mat="aw_hull_tactical_charcoal", collar_mat="aw_accent_champagne_bronze")
        b.pop_xform()


def build_aw_ext_heavy_naval_turret_s5(b: AurelianBuilder) -> None:
    """26. Super-firing heavy S5 twin-barrel railgun turret w/ Tier-3 ERA tiles, recoil pistons, optics (ZERO glass!) & hatches."""
    ad = _aw_ad(b)
    b.chamfer_box((0.0, 0.0, 0.22), (3.16, 3.16, 0.44), cut=0.84, mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.ring((0.0, 0.0, 0.48), 1.46, 1.20, 0.12, "aw_titanium_bare", segs=32, bucket="mech")
    b.ring((0.0, 0.0, 0.44), 1.54, 1.44, 0.04, "aw_accent_warning_ochre", segs=8, bucket="fine", rot=(0.0, 0.0, math.pi / 8))
    for i in range(16):
        a = 2.0 * math.pi * i / 16
        b.fastener_bolt((math.cos(a) * 1.40, math.sin(a) * 1.40, 0.542), radius=0.024, height=0.018, mat="aw_chrome_rod")

    house_secs = [
        [(-1.46, -1.16, 0.50), (+1.02, -1.04, 0.50), (+1.32, 0.0, 0.50), (+1.02, +1.04, 0.50), (-1.46, +1.16, 0.50), (-1.72, 0.0, 0.50)],
        [(-1.28, -1.02, 1.18), (+0.82, -0.86, 1.18), (+1.06, 0.0, 1.18), (+0.82, +0.86, 1.18), (-1.28, +1.02, 1.18), (-1.48, 0.0, 1.18)],
        [(-0.92, -0.72, 1.66), (+0.48, -0.58, 1.66), (+0.68, 0.0, 1.66), (+0.48, +0.58, 1.66), (-0.92, +0.72, 1.66), (-1.08, 0.0, 1.66)],
    ]
    b.loft_sections(house_secs, mat="aw_hull_battleship_grey", bucket="heavy")
    b.chamfer_box((-0.26, 0.0, 1.68), (1.42, 1.16, 0.12), cut=0.14, mat="aw_hull_pearl_titanium", bucket="plate")
    b.box((-0.26, 0.0, 1.745), (1.16, 0.16, 0.03), "aw_accent_champagne_bronze", bucket="fine")
    # Tier-3 Armored commander roof hatch w/ hex bolt plate, knuckle hinge & flush paddle latch
    t3.add_recessed_hex_bolt_plate(
        ad, center=(+0.20, -0.30, 1.732), width=0.44, height=0.38, thick=0.020,
        cols=3, rows=2, bolt_r=0.009, plate_mat="frame", bolt_mat="brass",
    )
    t3.add_hinge_knuckle_pin(
        ad, center=(-0.02, -0.30, 1.740), length=0.26, leaf_w=0.050, leaf_t=0.010,
        knuckle_r=0.012, knuckles=5, rot=(math.pi * 0.5, 0.0, 0.0),
        mat="gunmetal", pin_mat="chrome",
    )
    t3.add_compression_latch_handle(
        ad, center=(+0.36, -0.30, 1.742), width=0.12, height=0.14, depth=0.026,
        rot=(math.pi * 0.5, 0.0, math.pi * 0.5), housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
    )

    # Rear armored bustle counterweight + exhaust louvers + Tier-3 flank reactive armor, cooling sinks & power looms!
    b.chamfer_box((-1.52, 0.0, 1.02), (0.66, 1.68, 0.86), cut=0.10, mat="aw_hull_naval_slate", bucket="heavy")
    b.stencil_quad((-1.86, 0.0, 1.02), 0.96, 0.28, region="concord_cvn", facing="-X")
    t3.add_angled_louver_vent_grille(
        ad, center=(-1.82, 0.0, 1.24), width=0.92, height=0.28, depth=0.065,
        blade_count=6, angle_deg=32.0, rot=(0.0, 0.0, -math.pi * 0.5),
        frame_mat="dark", blade_mat="chrome", plenum_mat="ceramic", bolt_mat="brass",
    )
    for sy in (-1.0, 1.0):
        rot_y = (0.0, 0.0, 0.0 if sy < 0 else math.pi)
        b.chamfer_box((-0.44, sy * 1.14, 0.96), (1.44, 0.42, 0.68), cut=0.08, mat="aw_hull_naval_slate", bucket="plate")
        b.box((-0.44, sy * 1.36, 0.98), (1.18, 0.032, 0.11), "aw_accent_warning_ochre", bucket="fine")
        t3.add_ballistic_reactive_armor_tile(
            ad, center=(-0.62, sy * 1.34, 0.96), width=0.68, height=0.46, thick=0.062,
            rot=rot_y, tile_mat="hull", frame_mat="gunmetal", backing_mat="dark", bolt_mat="brass", stripe_mat="hazard",
        )
        t3.add_cooling_fin_heatsink_block(
            ad, center=(+0.02, sy * 1.31, 0.96), width=0.48, depth=0.095, height=0.40,
            fin_count=10, rot=rot_y, fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        )
        t3.add_braided_hose_loom(
            ad,
            p0=(-1.32, sy * 1.08, 0.88),
            p1=(-0.92, sy * 1.44, 0.98),
            p2=(-0.18, sy * 1.40, 1.08),
            p3=(+0.34, sy * 0.88, 1.08),
            radius=0.052, strands=2, segs=18, ring_segs=10, n_clamps=3,
            hose_mat="hazard", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )

    # DORSAL PHASED-ARRAY FIRE-CONTROL RADAR HOOD & 100% OPAQUE OPTICAL TARGETING BLISTER (ZERO glass!)
    b.chamfer_box((-0.42, 0.0, 1.88), (0.76, 0.88, 0.32), cut=0.08, mat="aw_hull_naval_slate", bucket="heavy")
    b.box((-0.02, 0.0, 1.90), (0.04, 0.66, 0.20), "aw_accent_champagne_bronze", bucket="fine")
    b.chamfer_box((+0.26, +0.34, 1.76), (0.44, 0.34, 0.22), cut=0.04, mat="aw_hull_tactical_charcoal", bucket="mech")
    t3.add_holo_projector_emitter_lens(
        ad, center=(+0.44, +0.34, 1.77), radius=0.082, height=0.080,
        rot=(0.0, math.pi * 0.5, 0.0),
        housing_mat="dark", baffle_mat="ceramic", ring_mat="brass", emitter_mat="emi_cyan",
    )

    # ARMORED ELEVATION MANTLET + TWIN COLOSSAL S5 RAILGUN BARRELS (+10 deg elevation!)
    b.push_tr((+0.78, 0.0, 1.08), (0.0, math.radians(-10.0), 0.0))
    b.chamfer_box((0.0, 0.0, 0.0), (0.86, 1.38, 0.68), cut=0.10, mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.box((0.0, 0.0, +0.345), (0.68, 1.18, 0.04), "aw_accent_champagne_bronze", bucket="fine")
    for sy in (-0.40, +0.40):
        b.chamfer_box((+0.54, sy, 0.0), (1.06, 0.36, 0.38), cut=0.05, mat="aw_hull_battleship_grey", bucket="heavy", axis="X")
        for rz in (-0.115, +0.115):
            b.chamfer_box((+1.84, sy, rz), (2.42, 0.22, 0.095), cut=0.018, mat="aw_hull_naval_slate", bucket="plate", axis="X")
            b.box((+2.10, sy, rz), (1.76, 0.24, 0.026), "aw_titanium_heatblued", bucket="fine")
        b.box((+1.72, sy, 0.0), (2.34, 0.085, 0.078), "aw_emi_cyan_holo", bucket="raw")
        for bx in (1.18, 1.54, 1.90, 2.26, 2.62):
            b.chamfer_box((bx, sy, 0.0), (0.12, 0.30, 0.32), cut=0.035, mat="aw_titanium_bare", bucket="mech", axis="X")
            b.box((bx, sy, 0.0), (0.045, 0.32, 0.14), "aw_copper_coil", bucket="fine")
        b.chamfer_box((+2.98, sy, 0.0), (0.34, 0.34, 0.34), cut=0.05, mat="aw_titanium_bare", bucket="heavy", axis="X")
        b.cylinder((+3.16, sy, 0.0), 0.088, 0.06, "aw_armor_carbon", segs=18, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
        for ry_off in (-0.21, +0.21):
            t3.add_telescoping_hydraulic_piston(
                ad, p0=(-0.10, sy + ry_off, -0.14), p1=(+1.18, sy + ry_off, -0.14),
                barrel_r=0.042, extend_frac=0.44, stages=1,
                barrel_mat="dark", collar_mat="brass", rod_mat="chrome", seal_mat="rubber",
            )
    b.pop_xform()


def build_aw_ext_ciws_point_defense_turret(b: AurelianBuilder) -> None:
    """27. Compact 6-barrel rotary point-defense CIWS turret w/ Tier-3 anchor flange, heatsink, optical tracker & looms."""
    ad = _aw_ad(b)
    b.bolted_flange_ring((0.0, 0.0, 0.10), 0.72, 0.52, thick=0.20, n_bolts=10,
                         mat="aw_hull_tactical_charcoal", bolt_mat="aw_titanium_bare")
    t3.add_machined_anchor_flange(
        ad, center=(0.0, 0.0, 0.002), outer_r=0.71, inner_r=0.52, height=0.14,
        bolt_count=10, gusset_count=4, mat="dark", gasket_mat="ceramic", bolt_mat="brass",
    )
    b.ring((0.0, 0.0, 0.21), 0.62, 0.54, 0.04, "aw_accent_warning_ochre", segs=28, bucket="fine")

    b.chamfer_box((-0.06, 0.0, 0.52), (0.98, 0.88, 0.56), cut=0.14, mat="aw_hull_battleship_grey", bucket="heavy")
    b.chamfer_box((-0.10, 0.0, 0.82), (0.74, 0.64, 0.12), cut=0.08, mat="aw_hull_pearl_titanium", bucket="plate")
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.10, 0.0, 0.875), width=0.48, height=0.42, thick=0.018,
        cols=3, rows=2, bolt_r=0.009, plate_mat="frame", bolt_mat="brass",
    )
    # Rear cooling fin heatsink + fire-control junction box + braided looms
    t3.add_cooling_fin_heatsink_block(
        ad, center=(-0.52, 0.0, 0.52), width=0.54, depth=0.095, height=0.34,
        fin_count=12, rot=(0.0, 0.0, -math.pi * 0.5),
        fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        ad, center=(-0.48, +0.34, 0.52), width=0.20, height=0.24, depth=0.078,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, -math.pi * 0.5),
        box_mat="frame", lid_mat="gunmetal", gland_mat="brass", led_mat="emi_cyan",
    )
    # Right side: Phased-array missile tracking radar pod + opaque laser targeting lens
    b.chamfer_box((-0.04, +0.58, 0.58), (0.56, 0.28, 0.42), cut=0.06, mat="aw_hull_naval_slate", bucket="mech")
    t3.add_holo_projector_emitter_lens(
        ad, center=(+0.22, +0.58, 0.60), radius=0.115, height=0.088,
        rot=(0.0, math.pi * 0.5, 0.0),
        housing_mat="dark", baffle_mat="ceramic", ring_mat="brass", emitter_mat="emi_red",
    )
    t3.add_angled_louver_vent_grille(
        ad, center=(-0.04, +0.71, 0.58), width=0.40, height=0.26, depth=0.044,
        blade_count=6, angle_deg=30.0, rot=(0.0, 0.0, math.pi),
        frame_mat="dark", blade_mat="chrome", plenum_mat="ceramic", bolt_mat="brass",
    )
    # Left side: Armored cylindrical rotary ammo drum magazine + braided feeder loom + compression latch
    b.cylinder((-0.06, -0.58, 0.54), 0.24, 0.48, "aw_hull_tactical_charcoal", segs=22, bucket="heavy", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((-0.06, -0.58, 0.54), 0.255, 0.238, 0.09, "aw_accent_warning_ochre", segs=22, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    t3.add_braided_hose_loom(
        ad,
        p0=(-0.20, -0.58, 0.72),
        p1=(+0.04, -0.52, 0.78),
        p2=(+0.24, -0.36, 0.70),
        p3=(+0.34, -0.18, 0.58),
        radius=0.022, strands=2, segs=16, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )
    t3.add_braided_hose_loom(
        ad,
        p0=(-0.22, +0.56, 0.38),
        p1=(-0.02, +0.60, 0.30),
        p2=(+0.18, +0.44, 0.34),
        p3=(+0.26, +0.20, 0.44),
        radius=0.018, strands=2, segs=14, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="copper", clamp_mat="chrome", accent_mat="brass",
    )
    # Twin elevation telescoping actuators flanking the gatling cluster
    for sy in (-0.28, +0.28):
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(+0.08, sy, 0.28), p1=(+0.38, sy * 0.78, 0.56),
            barrel_r=0.024, extend_frac=0.44, stages=2,
            barrel_mat="dark", collar_mat="brass", rod_mat="chrome", seal_mat="rubber",
        )

    # 6-BARREL ROTARY GATLING AUTOCANNON CLUSTER (+14 deg elevation!)
    b.push_tr((+0.36, 0.0, 0.58), (0.0, math.radians(-14.0), 0.0))
    b.chamfer_box((0.0, 0.0, 0.0), (0.42, 0.40, 0.36), cut=0.06, mat="aw_hull_naval_slate", bucket="heavy")
    b.cylinder((+0.24, 0.0, 0.0), 0.12, 0.26, "aw_hull_tactical_charcoal", segs=18, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    for bi in range(6):
        ba = 2.0 * math.pi * bi / 6
        by, bz = math.cos(ba) * 0.068, math.sin(ba) * 0.068
        b.cylinder((+0.78, by, bz), 0.020, 1.06, "aw_titanium_heatblued", segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for cx in (0.56, 0.90, 1.24):
        b.cylinder((cx, 0.0, 0.0), 0.105, 0.048, "aw_titanium_bare", segs=20, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((+1.30, 0.0, 0.0), 0.115, 0.088, 0.08, "aw_hull_tactical_charcoal", segs=20, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    b.pop_xform()


def build_aw_ext_vls_torpedo_silo_bay(b: AurelianBuilder) -> None:
    """28. Flush recessed 8-cell dorsal VLS torpedo bay w/ Tier-3 hinged hatches, louver plenums, D-rings & strobes."""
    ad = _aw_ad(b)
    b.chamfer_box((0.0, 0.0, 0.20), (3.40, 2.20, 0.40), cut=0.10, mat="aw_hull_battleship_grey", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.41), (3.24, 2.04, 0.06), cut=0.08, mat="aw_hull_tactical_charcoal", bucket="plate")
    # Twin Tier-3 armored blast-exhaust plenum louver banks along center spine
    for lx in (-0.72, +0.72):
        t3.add_angled_louver_vent_grille(
            ad, center=(lx, 0.0, 0.425), width=1.32, height=0.26, depth=0.055,
            blade_count=7, angle_deg=32.0, rot=(-math.pi * 0.5, 0.0, 0.0),
            frame_mat="dark", blade_mat="chrome", plenum_mat="ceramic", bolt_mat="brass",
        )
    for sy in (-0.98, +0.98):
        b.box((0.0, sy, 0.445), (3.00, 0.042, 0.016), "aw_emi_amber_warn", bucket="raw")
        t3.add_rivet_seam_strip(
            ad, p0=(-1.48, sy * 0.94, 0.438), p1=(+1.48, sy * 0.94, 0.438),
            width=0.052, thick=0.008, pitch=0.20, rivet_r=0.006, up=(0.0, 0.0, 1.0),
            strip_mat="frame", rivet_mat="brass",
        )
    # 4 corner hoist D-ring pans + compact launch-warning Fresnel strobes (strictly <= Z 0.65m!)
    for sx in (-1.52, +1.52):
        for sy in (-0.88, +0.88):
            t3.add_tie_down_d_ring_recess(
                ad, center=(sx, sy, 0.440), size=0.18, depth=0.036, ring_r=0.048,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )
    for sx in (-1.54, +1.54):
        t3.add_fresnel_strobe_beacon(
            ad, center=(sx, 0.0, 0.440), radius=0.065, height=0.18, guard_posts=4,
            base_mat="dark", cage_mat="ceramic", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    b.stencil_quad((-0.82, -1.04, 0.445), 0.84, 0.14, region="vls_silo", facing="+Z")
    b.stencil_quad((+0.82, +1.04, 0.445), 0.84, 0.14, region="hazard_chevrons", facing="+Z")

    open_cells = {(0, 1), (1, 2)}
    for r_i, cy in enumerate((-0.52, +0.52)):
        for c_i, cx in enumerate((-1.14, -0.38, +0.38, +1.14)):
            is_open = (r_i, c_i) in open_cells
            b.hollow_frame_extrude(
                [(-0.34, -0.34), (0.34, -0.34), (0.34, 0.34), (-0.34, 0.34)],
                [(-0.26, -0.26), (0.26, -0.26), (0.26, 0.26), (-0.26, 0.26)],
                0.08, axis="Z", center=(cx, cy, 0.44), mat="aw_hull_naval_slate", bucket="mech",
            )
            b.hollow_frame_extrude(
                [(-0.35, -0.35), (0.35, -0.35), (0.35, 0.35), (-0.35, 0.35)],
                [(-0.31, -0.31), (0.31, -0.31), (0.31, 0.31), (-0.31, 0.31)],
                0.025, axis="Z", center=(cx, cy, 0.482), mat="aw_accent_warning_ochre", bucket="fine",
            )
            hy = cy + (0.33 if r_i == 1 else -0.33)
            if is_open:
                t3.add_hinge_knuckle_pin(
                    ad, center=(cx, hy, 0.475), length=0.38, leaf_w=0.055, leaf_t=0.012,
                    knuckle_r=0.018, knuckles=5, rot=(math.pi * 0.5, 0.0, math.pi * 0.5),
                    mat="frame", pin_mat="chrome",
                )
                b.ring((cx, cy, 0.30), 0.24, 0.19, 0.28, "aw_armor_carbon", segs=24, bucket="mech")
                b.ring((cx, cy, 0.43), 0.24, 0.20, 0.032, "aw_emi_crimson", segs=24, bucket="raw")
                torp_prof = [(0.145, 0.0), (0.145, 0.16), (0.115, 0.28), (0.055, 0.38), (0.014, 0.42)]
                b.lathe(torp_prof, center=(cx, cy, 0.18), segs=24, mat="aw_hull_pearl_titanium", bucket="smooth", closed=False)
                b.ring((cx, cy, 0.36), 0.150, 0.140, 0.055, "aw_accent_crimson", segs=22, bucket="fine")
                b.ring((cx, cy, 0.42), 0.136, 0.128, 0.030, "aw_accent_warning_ochre", segs=22, bucket="fine")
                sgn = 1.0 if r_i == 1 else -1.0
                b.push_tr((cx, hy, 0.475), (sgn * math.radians(-74.0), 0.0, 0.0))
                b.chamfer_box((0.0, -sgn * 0.30, 0.0), (0.54, 0.54, 0.065), cut=0.03, mat="aw_hull_pearl_titanium", bucket="plate")
                b.box((0.0, -sgn * 0.30, -0.036), (0.44, 0.44, 0.018), "aw_titanium_heatblued", bucket="fine")
                b.pop_xform()
                t3.add_telescoping_hydraulic_piston(
                    ad, p0=(cx + 0.24, cy, 0.34), p1=(cx + 0.24, cy + sgn * 0.22, 0.70),
                    barrel_r=0.020, extend_frac=0.45, stages=2,
                    barrel_mat="dark", collar_mat="hazard", rod_mat="chrome", seal_mat="rubber",
                )
            else:
                for hx_off in (-0.16, +0.16):
                    b.cylinder((cx + hx_off, hy, 0.475), 0.028, 0.09, "aw_titanium_bare", segs=12, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
                b.chamfer_box((cx, cy, 0.465), (0.54, 0.54, 0.065), cut=0.035, mat="aw_hull_pearl_titanium", bucket="plate")
                t3.add_recessed_hex_bolt_plate(
                    ad, center=(cx, cy, 0.495), width=0.40, height=0.38, thick=0.014,
                    cols=2, rows=2, bolt_r=0.008, plate_mat="frame", bolt_mat="brass",
                )
                b.box((cx, cy, 0.512), (0.14, 0.024, 0.010), "aw_emi_emerald", bucket="raw")


def build_aw_ext_capital_radiator_trench(b: AurelianBuilder) -> None:
    """29. Massive sunken armored hull thermal radiator trench w/ Tier-3 fin matrices, flanged manifolds, valves & seams."""
    ad = _aw_ad(b)
    outer = [(-2.10, -1.05), (+2.10, -1.05), (+2.10, +1.05), (-2.10, +1.05)]
    inner = [(-1.82, -0.78), (+1.82, -0.78), (+1.82, +0.78), (-1.82, +0.78)]
    b.hollow_frame_extrude(outer, inner, 0.42, axis="Z", center=(0.0, 0.0, 0.21), mat="aw_hull_battleship_grey", bucket="heavy")
    b.box((0.0, 0.0, 0.05), (4.10, 2.00, 0.10), "aw_armor_carbon", bucket="heavy")
    b.hollow_frame_extrude(
        [(-2.06, -1.02), (+2.06, -1.02), (+2.06, +1.02), (-2.06, +1.02)],
        [(-1.84, -0.80), (+1.84, -0.80), (+1.84, +0.80), (-1.84, +0.80)],
        0.08, axis="Z", center=(0.0, 0.0, 0.44), mat="aw_hull_naval_slate", bucket="plate",
    )
    b.box((0.0, 0.0, 0.13), (3.54, 1.48, 0.04), "aw_emi_radiator_cherry", bucket="raw")
    for my in (-0.50, 0.0, +0.50):
        b.tube((-1.80, my, 0.22), (+1.80, my, 0.22), 0.044, "aw_copper_coil", segs=16)

    # 4 Dense Tier-3 cooling fin heatsink matrices recessed inside the glowing trench!
    for hx in (-1.26, -0.42, +0.42, +1.26):
        t3.add_cooling_fin_heatsink_block(
            ad, center=(hx, 0.0, 0.28), width=0.72, depth=0.22, height=1.36,
            fin_count=12, rot=(math.pi * 0.5, 0.0, 0.0),
            fin_mat="dark", base_mat="ceramic", pipe_mat="copper", clamp_mat="chrome",
        )
        b.box((hx, 0.0, 0.175), (0.64, 1.32, 0.018), "aw_emi_radiator_cherry", bucket="raw")

    # Flanged coolant header manifolds + braided thermal jumper looms + recessed shutoff valves at both trench ends!
    for sx in (-1.0, 1.0):
        for my in (-0.48, +0.48):
            t3.add_flanged_pipe_elbow_manifold(
                ad, center=(sx * 1.66, my, 0.22), pipe_r=0.046, bend_r=0.12, angle_deg=90.0,
                bolt_count=6, rot=(0.0, sx * math.pi * 0.5, 0.0),
                pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass",
            )
        t3.add_rotary_handwheel_valve(
            ad, center=(sx * 1.72, 0.0, 0.20), radius=0.11, spokes=5, stem_h=0.13,
            wheel_mat="accent_red", body_mat="dark", stem_mat="chrome", nut_mat="brass",
        )
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx * 1.95, 0.0, 0.478), width=0.20, height=1.24, thick=0.016,
            cols=2, rows=4, bolt_r=0.009, plate_mat="gunmetal", bolt_mat="brass",
        )
        t3.add_braided_hose_loom(
            ad,
            p0=(sx * 1.70, -0.50, 0.30),
            p1=(sx * 1.74, -0.18, 0.34),
            p2=(sx * 1.74, +0.18, 0.34),
            p3=(sx * 1.70, +0.50, 0.30),
            radius=0.024, strands=2, segs=14, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="copper", clamp_mat="chrome", accent_mat="brass",
        )

    # 5 HEAVY PROTECTIVE DIAGONAL COMPOSITE ARMOR BRIDGE RIBS spanning across trench!
    for rx in (-1.28, -0.64, 0.0, +0.64, +1.28):
        b.chamfer_box((rx, 0.0, 0.45), (0.20, 1.94, 0.12), cut=0.032, mat="aw_hull_pearl_titanium",
                      bucket="heavy", rot=(0.0, 0.0, math.radians(18.0)))
        b.box((rx, 0.0, 0.515), (0.055, 1.66, 0.020), "aw_accent_champagne_bronze",
              bucket="fine", rot=(0.0, 0.0, math.radians(18.0)))
    # Perimeter rivet seams & corner hoist tie-downs
    for sy in (-0.91, +0.91):
        t3.add_rivet_seam_strip(
            ad, p0=(-1.84, sy, 0.478), p1=(+1.84, sy, 0.478),
            width=0.056, thick=0.008, pitch=0.20, rivet_r=0.006, up=(0.0, 0.0, 1.0),
            strip_mat="gunmetal", rivet_mat="brass",
        )
    for sx in (-1.94, +1.94):
        for sy in (-0.88, +0.88):
            t3.add_tie_down_d_ring_recess(
                ad, center=(sx, sy, 0.480), size=0.18, depth=0.038, ring_r=0.048,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )
    b.stencil_quad((-0.90, -0.92, 0.484), 0.88, 0.16, region="danger_thermal", facing="+Z")
    b.stencil_quad((+0.90, +0.92, 0.484), 0.88, 0.16, region="hazard_chevrons", facing="+Z")


def build_aw_ext_conning_tower_radar_mast(b: AurelianBuilder) -> None:
    """30. Cantilevered naval capital sensor island & radar mast w/ Tier-3 louvers, ECM sinks, gussets, looms & strobes."""
    ad = _aw_ad(b)
    b.chamfer_box((0.0, 0.0, 0.18), (2.36, 1.92, 0.36), cut=0.44, mat="aw_hull_tactical_charcoal", bucket="heavy")
    stalk_secs = [
        [(-0.88, -0.74, 0.34), (+0.92, -0.74, 0.34), (+0.92, +0.74, 0.34), (-0.88, +0.74, 0.34)],
        [(-0.76, -0.66, 1.38), (+1.02, -0.62, 1.38), (+1.02, +0.66, 1.38), (-0.76, +0.62, 1.38)],
    ]
    b.loft_sections(stalk_secs, mat="aw_hull_battleship_grey", bucket="heavy")
    b.stencil_quad((+0.08, -0.70, 0.86), 0.90, 0.24, region="concord_cvn", facing="-Y")
    for rz in (0.64, 1.04):
        b.box((-0.82, 0.0, rz), (0.14, 1.24, 0.10), "aw_hull_tactical_charcoal", bucket="mech")

    # Tier-3 forward technical louver bay + flank ECM transmitter heatsinks + hinged armored access hatch + junction boxes!
    t3.add_angled_louver_vent_grille(
        ad, center=(+0.96, 0.0, 0.86), width=0.84, height=0.56, depth=0.072,
        blade_count=8, angle_deg=32.0, rot=(0.0, 0.0, math.pi * 0.5),
        frame_mat="dark", blade_mat="chrome", plenum_mat="ceramic", bolt_mat="brass",
    )
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.18, +0.69, 0.86), width=0.72, height=0.62, thick=0.024,
        cols=3, rows=2, bolt_r=0.011, rot=(-math.pi * 0.5, 0.0, 0.0),
        plate_mat="frame", bolt_mat="brass",
    )
    t3.add_hinge_knuckle_pin(
        ad, center=(-0.56, +0.69, 0.86), length=0.38, leaf_w=0.060, leaf_t=0.012,
        knuckle_r=0.015, knuckles=5, mat="gunmetal", pin_mat="chrome",
    )
    t3.add_compression_latch_handle(
        ad, center=(+0.12, +0.70, 0.86), width=0.14, height=0.20, depth=0.036,
        rot=(0.0, 0.0, math.pi), housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
    )
    for sy in (-1.0, 1.0):
        rot_y = (0.0, 0.0, 0.0 if sy < 0 else math.pi)
        t3.add_cooling_fin_heatsink_block(
            ad, center=(+0.48, sy * 0.68, 0.86), width=0.48, depth=0.088, height=0.46,
            fin_count=10, rot=rot_y, fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        )
        t3.add_gusset_bracket_rib(
            ad, center=(+0.32, sy * 0.64, 1.38), length=0.34, height=0.30, thick=0.032,
            flange_w=0.088, lightening_holes=2, rot=(math.pi, 0.0, math.pi * 0.5 if sy > 0 else -math.pi * 0.5),
            mat="frame", flange_mat="dark", bolt_mat="brass",
        )
        t3.add_braided_hose_loom(
            ad,
            p0=(-0.74, sy * 0.42, 0.44),
            p1=(-0.82, sy * 0.46, 1.04),
            p2=(-0.72, sy * 0.48, 1.72),
            p3=(-0.58, sy * 0.36, 2.34),
            radius=0.026, strands=2, segs=16, ring_segs=8, n_clamps=3,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
    t3.add_cable_gland_junction_box(
        ad, center=(-0.78, 0.0, 0.86), width=0.34, height=0.28, depth=0.10,
        glands_bottom=3, glands_side=1, rot=(0.0, 0.0, -math.pi * 0.5),
        box_mat="frame", lid_mat="gunmetal", gland_mat="brass", led_mat="emi_cyan",
    )

    # CANTILEVERED FORWARD-OVERHANGING ARMORED SENSOR BRIDGEHEAD
    cant_secs = [
        [(-0.74, -0.72, 1.38), (+1.08, -0.68, 1.38), (+1.08, +0.68, 1.38), (-0.74, +0.72, 1.38)],
        [(-0.66, -0.96, 1.88), (+1.28, -0.82, 1.88), (+1.28, +0.74, 1.88), (-0.66, +0.86, 1.88)],
        [(-0.56, -0.84, 2.34), (+1.06, -0.70, 2.34), (+1.06, +0.66, 2.34), (-0.56, +0.76, 2.34)],
    ]
    b.loft_sections(cant_secs, mat="aw_hull_naval_slate", bucket="heavy")
    b.curved_arch_shell(
        span_x=1.68,
        arch_pts_yz=[(-0.88, 2.18), (-0.68, 2.44), (0.0, 2.54), (+0.66, 2.44), (+0.82, 2.18)],
        thick=0.11, center=(+0.24, 0.0, 0.0), mat="aw_hull_pearl_titanium", bucket="plate",
    )
    for px, py, yaw_r in ((+0.24, -0.90, -math.pi * 0.5), (+0.24, +0.78, +math.pi * 0.5), (+1.22, -0.04, 0.0), (-0.68, 0.0, math.pi)):
        b.push_tr((px, py, 1.88), (0.0, 0.0, yaw_r))
        b.chamfer_box((0.02, 0.0, 0.0), (0.10, 0.68, 0.58), cut=0.10, mat="aw_hull_tactical_charcoal", bucket="mech", axis="X")
        b.chamfer_box((0.075, 0.0, 0.0), (0.032, 0.56, 0.46), cut=0.08, mat="aw_accent_champagne_bronze", bucket="fine", axis="X")
        b.box((0.094, 0.0, +0.18), (0.012, 0.28, 0.022), "aw_emi_cyan_holo", bucket="raw")
        b.pop_xform()

    # ASYMMETRIC SWEPT COMMS FIN SPIRE + ROTATING NAVAL RADAR CROSSBAR + ANCHOR PEDESTAL + FRESNEL STROBES!
    b.push_tr((-0.18, +0.12, 2.44), (0.0, 0.0, 0.0))
    fin_secs = [
        [(-0.46, -0.34, 0.00), (+0.52, -0.34, 0.00), (+0.52, +0.34, 0.00), (-0.46, +0.34, 0.00)],
        [(-0.34, -0.22, 0.72), (+0.26, -0.22, 0.72), (+0.26, +0.22, 0.72), (-0.34, +0.22, 0.72)],
        [(-0.24, -0.14, 1.12), (+0.08, -0.14, 1.12), (+0.08, +0.14, 1.12), (-0.24, +0.14, 1.12)],
    ]
    b.loft_sections(fin_secs, mat="aw_hull_battleship_grey", bucket="heavy")
    b.pop_xform()

    t3.add_machined_anchor_flange(
        ad, center=(+0.46, -0.06, 2.52), outer_r=0.30, inner_r=0.19, height=0.12,
        bolt_count=8, gusset_count=4, mat="dark", gasket_mat="ceramic", bolt_mat="brass",
    )
    b.push_tr((+0.46, -0.06, 2.94), (0.0, 0.0, math.radians(22.0)))
    b.cylinder((0.0, 0.0, -0.18), 0.20, 0.36, "aw_titanium_bare", segs=20, bucket="mech")
    b.chamfer_box((0.0, 0.0, +0.04), (2.28, 0.28, 0.22), cut=0.05, mat="aw_hull_pearl_titanium", bucket="plate")
    b.box((0.0, -0.145, +0.04), (2.02, 0.025, 0.12), "aw_accent_champagne_bronze", bucket="fine")
    b.box((0.0, +0.145, +0.04), (2.02, 0.025, 0.12), "aw_hull_naval_slate", bucket="fine")
    t3.add_rivet_seam_strip(
        ad, p0=(-0.98, 0.0, +0.155), p1=(+0.98, 0.0, +0.155),
        width=0.065, thick=0.009, pitch=0.22, rivet_r=0.006, up=(0.0, 0.0, 1.0),
        strip_mat="frame", rivet_mat="brass",
    )
    b.pop_xform()

    for sy in (-0.30, +0.44):
        blade_pts = [(-0.28, 0.0), (+0.18, 0.0), (-0.06, 0.82), (-0.42, 0.82)]
        b.extrude_poly(blade_pts, 0.044, axis="Y", center=(-0.22, sy, 2.48), mat="aw_hull_naval_slate", bucket="mech")
    b.cylinder((-0.26, +0.12, 3.68), 0.038, 0.42, "aw_titanium_bare", segs=16, bucket="smooth")
    b.sphere((-0.26, +0.12, 3.90), 0.058, "aw_emi_warm_cove", u_segs=18, v_segs=12, bucket="raw")
    b.beam((-0.78, +0.12, 3.38), (+0.34, +0.12, 3.38), 0.052, 0.052, "aw_hull_tactical_charcoal", bucket="mech")
    t3.add_fresnel_strobe_beacon(
        ad, center=(-0.78, +0.12, 3.40), radius=0.064, height=0.18, guard_posts=4,
        base_mat="dark", cage_mat="ceramic", reflector_mat="chrome", emitter_mat="emi_red",
    )
    t3.add_fresnel_strobe_beacon(
        ad, center=(+0.34, +0.12, 3.40), radius=0.064, height=0.18, guard_posts=4,
        base_mat="dark", cage_mat="ceramic", reflector_mat="chrome", emitter_mat="emi_green",
    )


def build_aw_ext_hangar_blast_door_frame(b: AurelianBuilder) -> None:
    """31. Monumental flight-deck hangar mouth frame w/ Tier-3 telescoping rams, ERA pier armor, deck trenches & strobes."""
    ad = _aw_ad(b)
    outer = [(-3.10, 0.0), (+3.10, 0.0), (+3.10, 3.15), (+2.10, 4.20), (-2.10, 4.20), (-3.10, 3.15)]
    inner = [(-2.18, 0.08), (+2.18, 0.08), (+2.18, 2.68), (+1.48, 3.38), (-1.48, 3.38), (-2.18, 2.68)]
    b.hollow_frame_extrude(outer, inner, 1.38, axis="X", center=(0.0, 0.0, 0.0), mat="aw_hull_battleship_grey", bucket="heavy")

    jaw_out = [(-2.46, 0.08), (+2.46, 0.08), (+2.46, 2.86), (+1.68, 3.62), (-1.68, 3.62), (-2.46, 2.86)]
    b.hollow_frame_extrude(jaw_out, inner, 1.48, axis="X", center=(0.0, 0.0, 0.0), mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.box((0.0, 0.0, 0.04), (1.56, 4.60, 0.08), "aw_deck_titanium_plate", bucket="heavy")
    b.stencil_quad((0.0, 0.0, 0.084), 4.20, 0.36, region="hazard_chevrons", facing="+Z", yaw_z=math.pi * 0.5)

    # Tier-3 Recessed flight-deck conduit/drainage trenches + 4 aircraft tie-down D-ring pans on sill apron!
    for sx in (-0.48, +0.48):
        t3.add_grated_trench_frame(
            ad, center=(sx, 0.0, 0.044), length=3.40, width=0.28, depth=0.068, bar_pitch=0.14,
            rot=(0.0, 0.0, math.pi * 0.5), frame_mat="dark", grate_mat="grate", trough_mat="ceramic", bolt_mat="chrome",
        )
    for sx in (-0.52, +0.52):
        for sy in (-1.92, +1.92):
            t3.add_tie_down_d_ring_recess(
                ad, center=(sx, sy, 0.080), size=0.22, depth=0.040, ring_r=0.058,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )

    rim_in = [(-2.12, 0.12), (+2.12, 0.12), (+2.12, 2.64), (+1.44, 3.32), (-1.44, 3.32), (-2.12, 2.64)]
    b.hollow_frame_extrude(inner, rim_in, 0.18, axis="X", center=(0.0, 0.0, 0.0), mat="aw_emi_cyan_holo", bucket="raw")
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * 2.13, 1.40), (0.36, 0.04, 2.24), "aw_emi_cyan_holo", bucket="raw")

    # RETRACTED HEAVY BLAST DOOR LEAVES + Tier-3 colossal telescoping hydraulic rams + braided power looms + gussets!
    for sy in (-1.0, 1.0):
        ly = sy * 1.98
        b.chamfer_box((0.0, ly, 1.68), (0.48, 0.72, 3.04), cut=0.055, mat="aw_hull_naval_slate", bucket="heavy")
        for dz in (0.64, 1.34, 2.04, 2.74):
            b.chamfer_box((0.0, ly - sy * 0.38, dz), (0.28, 0.18, 0.34), cut=0.03, mat="aw_titanium_bare", bucket="mech")
            b.box((0.0, ly - sy * 0.47, dz), (0.30, 0.025, 0.08), "aw_accent_warning_ochre", bucket="fine")
        for sx in (-1.0, 1.0):
            b.box((sx * 0.25, ly - sy * 0.12, 1.68), (0.022, 0.14, 2.68), "aw_accent_warning_ochre", bucket="fine")
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(0.0, sy * 2.86, 3.58), p1=(0.0, sy * 1.68, 3.58),
            barrel_r=0.072, extend_frac=0.46, stages=2,
            barrel_mat="dark", collar_mat="hazard", rod_mat="chrome", seal_mat="rubber",
        )
        t3.add_gusset_bracket_rib(
            ad, center=(0.0, sy * 2.20, 3.30), length=0.52, height=0.46, thick=0.048,
            flange_w=0.14, lightening_holes=2, rot=(math.pi, 0.0, math.pi * 0.5 if sy > 0 else -math.pi * 0.5),
            mat="frame", flange_mat="dark", bolt_mat="brass",
        )

    # BOTH FACES (-X and +X): header plaques, ERA pier armor, approach Fresnel strobes, keypads & rivet seams!
    for sx in (-1.0, 1.0):
        f_str = "+X" if sx > 0 else "-X"
        rot_x = (0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5)
        b.chamfer_box((sx * 0.74, 0.0, 3.84), (0.16, 2.84, 0.48), cut=0.04, mat="aw_hull_tactical_charcoal", bucket="heavy", axis="X")
        b.stencil_quad((sx * 0.825, -0.70, 3.84), 1.24, 0.34, region="flight_deck", facing=f_str)
        b.stencil_quad((sx * 0.825, +0.70, 3.84), 1.24, 0.34, region="concord_cvn", facing=f_str)
        t3.add_rivet_seam_strip(
            ad, p0=(sx * 0.72, -1.96, 3.58), p1=(sx * 0.72, +1.96, 3.58),
            width=0.068, thick=0.010, pitch=0.26, rivet_r=0.007, up=(sx, 0.0, 0.0),
            strip_mat="frame", rivet_mat="brass",
        )
        for sy in (-1.0, 1.0):
            t3.add_ballistic_reactive_armor_tile(
                ad, center=(sx * 0.68, sy * 2.74, 1.72), width=0.52, height=0.62, thick=0.068,
                rot=rot_x, tile_mat="hull", frame_mat="gunmetal", backing_mat="dark", bolt_mat="brass", stripe_mat="hazard",
            )
            t3.add_fresnel_strobe_beacon(
                ad, center=(sx * 0.66, sy * 2.74, 2.78), radius=0.068, height=0.20, guard_posts=4,
                base_mat="dark", cage_mat="ceramic", reflector_mat="chrome", emitter_mat="emi_amber",
            )
            for gz in (0.68, 1.38, 2.08):
                b.chamfer_box((sx * 0.72, sy * 2.74, gz), (0.12, 0.26, 0.18), cut=0.02, mat="aw_hull_tactical_charcoal", bucket="fine", axis="X")
                b.box((sx * 0.785, sy * 2.74, gz), (0.02, 0.18, 0.10), "aw_emi_amber_warn" if gz < 2.0 else "aw_emi_emerald", bucket="raw")
        t3.add_keypad_access_terminal(
            ad, center=(sx * 0.70, -2.74, 1.04), width=0.22, height=0.30, depth=0.056,
            rot=rot_x, housing_mat="dark", recess_mat="ceramic", key_mat="hull", scan_mat="emi_cyan", status_mat="emi_green",
        )


def build_aw_ext_belt_armor_plate_4m(b: AurelianBuilder) -> None:
    """32. Thick 4.0m compound-chamfered composite naval belt armor w/ Tier-3 recessed hatch, louvers, D-rings & seams."""
    ad = _aw_ad(b)
    # Strictly inside Z in [0.00, 0.324]!
    b.chamfer_box((0.0, 0.0, 0.07), (4.00, 2.40, 0.14), cut=0.10, mat="aw_armor_carbon", bucket="heavy")
    b.chamfer_box((-0.98, +0.34, 0.195), (1.92, 1.56, 0.115), cut=0.08, mat="aw_hull_pearl_titanium", bucket="plate")
    b.chamfer_box((+0.98, +0.34, 0.195), (1.92, 1.56, 0.115), cut=0.08, mat="aw_hull_battleship_grey", bucket="plate")
    b.chamfer_box((0.0, -0.78, 0.185), (3.86, 0.62, 0.105), cut=0.06, mat="aw_hull_naval_slate", bucket="heavy")

    b.chamfer_box((+0.98, +0.52, 0.275), (1.36, 0.84, 0.056), cut=0.06, mat="aw_hull_naval_slate", bucket="mech")
    b.box((0.0, -0.54, 0.244), (3.76, 0.12, 0.022), "aw_accent_warning_ochre", bucket="fine")
    b.box((0.0, -0.68, 0.244), (3.76, 0.048, 0.018), "aw_accent_champagne_bronze", bucket="fine")

    # Tier-3 Recessed armored maintenance hatch on left plate w/ hex bolt plate, knuckle hinges & compression latches!
    b.chamfer_box((-0.98, +0.48, 0.245), (1.06, 0.78, 0.048), cut=0.05, mat="aw_hull_tactical_charcoal", bucket="mech")
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.98, +0.48, 0.260), width=0.94, height=0.66, thick=0.018,
        cols=4, rows=3, bolt_r=0.010, plate_mat="gunmetal", bolt_mat="brass",
    )
    for hx in (-1.24, -0.72):
        t3.add_hinge_knuckle_pin(
            ad, center=(hx, +0.84, 0.272), length=0.22, leaf_w=0.052, leaf_t=0.010,
            knuckle_r=0.012, knuckles=5, rot=(math.pi * 0.5, 0.0, math.pi * 0.5),
            mat="gunmetal", pin_mat="chrome",
        )
    for lx in (-1.28, -0.68):
        t3.add_compression_latch_handle(
            ad, center=(lx, +0.26, 0.268), width=0.14, height=0.18, depth=0.024,
            rot=(math.pi * 0.5, 0.0, 0.0), housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
        )

    # Tier-3 Recessed thermal louver bank on right applique plate + lower belt inspection plates!
    t3.add_angled_louver_vent_grille(
        ad, center=(+0.98, +0.52, 0.300), width=0.82, height=0.48, depth=0.040,
        blade_count=8, angle_deg=32.0, rot=(-math.pi * 0.5, 0.0, 0.0),
        frame_mat="dark", blade_mat="chrome", plenum_mat="ceramic", bolt_mat="brass",
    )
    for sx in (-1.04, +1.04):
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx, -0.84, 0.236), width=0.96, height=0.26, thick=0.018,
            cols=4, rows=2, bolt_r=0.010, plate_mat="frame", bolt_mat="brass",
        )

    # 4 Flush capital armor hoist D-ring pans + full perimeter & central splice Tier-3 rivet seam strips!
    for dx in (-1.70, +1.70):
        for dy in (-0.82, +0.86):
            t3.add_tie_down_d_ring_recess(
                ad, center=(dx, dy, 0.252), size=0.22, depth=0.042, ring_r=0.058,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )
    t3.add_rivet_seam_strip(
        ad, p0=(0.0, -0.42, 0.252), p1=(0.0, +1.04, 0.252),
        width=0.068, thick=0.010, pitch=0.14, rivet_r=0.007, up=(0.0, 0.0, 1.0),
        strip_mat="frame", rivet_mat="brass",
    )
    for sy in (-0.40, +1.04):
        t3.add_rivet_seam_strip(
            ad, p0=(-1.84, sy, 0.252), p1=(+1.84, sy, 0.252),
            width=0.064, thick=0.010, pitch=0.18, rivet_r=0.007, up=(0.0, 0.0, 1.0),
            strip_mat="gunmetal", rivet_mat="brass",
        )
    b.stencil_quad((-0.98, -0.18, 0.258), 1.04, 0.28, region="no_step", facing="+Z")
    b.stencil_quad((+0.98, -0.18, 0.258), 1.04, 0.28, region="concord_cvn", facing="+Z")


def build_aw_ext_naval_docking_umbilical(b: AurelianBuilder) -> None:
    """33. Heavy armored flank docking collar w/ Tier-3 telescoping rams, gussets, Fresnel strobes, valve & keypads."""
    ad = _aw_ad(b)
    b.chamfer_box((0.0, 0.0, 0.14), (2.76, 2.76, 0.28), cut=0.72, mat="aw_hull_naval_slate", bucket="heavy")
    b.bolted_flange_ring((0.0, 0.0, 0.30), 1.24, 0.96, thick=0.08, n_bolts=16,
                         mat="aw_hull_battleship_grey", bolt_mat="aw_accent_champagne_bronze")

    b.ring((0.0, 0.0, 0.58), 1.04, 0.86, 0.56, "aw_titanium_bare", segs=32, bucket="heavy")
    for rz in (0.44, 0.58, 0.72):
        b.torus((0.0, 0.0, rz), 1.05, 0.036, "aw_hull_tactical_charcoal", major_segs=32, minor_segs=12)
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(a), math.sin(a)
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(ca * 1.22, sa * 1.22, 0.26), p1=(ca * 1.16, sa * 1.16, 0.90),
            barrel_r=0.050, extend_frac=0.46, stages=2,
            barrel_mat="dark", collar_mat="hazard", rod_mat="chrome", seal_mat="rubber",
        )
        t3.add_gusset_bracket_rib(
            ad, center=(ca * 1.02, sa * 1.02, 0.28), length=0.30, height=0.28, thick=0.030,
            flange_w=0.082, lightening_holes=1, rot=(0.0, 0.0, a),
            mat="frame", flange_mat="dark", bolt_mat="brass",
        )
        # Quadrant pneumatic/power braided umbilical jumper along sleeve
        a_next = a + math.pi * 0.5
        t3.add_braided_hose_loom(
            ad,
            p0=(math.cos(a + 0.16) * 1.12, math.sin(a + 0.16) * 1.12, 0.36),
            p1=(math.cos(a + 0.48) * 1.16, math.sin(a + 0.48) * 1.16, 0.58),
            p2=(math.cos(a_next - 0.48) * 1.16, math.sin(a_next - 0.48) * 1.16, 0.58),
            p3=(math.cos(a_next - 0.16) * 1.12, math.sin(a_next - 0.16) * 1.12, 0.36),
            radius=0.022, strands=2, segs=14, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )

    b.ring((0.0, 0.0, 0.92), 1.18, 0.88, 0.16, "aw_hull_battleship_grey", segs=32, bucket="heavy")
    b.torus((0.0, 0.0, 1.01), 1.02, 0.055, "aw_hose_rubber", major_segs=36, minor_segs=14)
    for i in range(4):
        a = i * math.pi * 0.5
        b.push_tr((0.0, 0.0, 0.96), (0.0, 0.0, a))
        b.chamfer_box((+1.16, 0.0, +0.12), (0.14, 0.46, 0.34), cut=0.03, mat="aw_hull_pearl_titanium",
                      bucket="mech", rot=(0.0, math.radians(+22.0), 0.0))
        b.box((+1.09, 0.0, +0.16), (0.03, 0.32, 0.065), "aw_accent_warning_ochre", bucket="fine", rot=(0.0, math.radians(+22.0), 0.0))
        b.box((+1.21, 0.0, -0.02), (0.08, 0.18, 0.08), "aw_emi_cyan_holo" if i % 2 == 0 else "aw_emi_amber_warn", bucket="raw")
        t3.add_fresnel_strobe_beacon(
            ad, center=(+1.06, +0.34, 0.02), radius=0.054, height=0.16, guard_posts=4,
            base_mat="dark", cage_mat="ceramic", reflector_mat="chrome",
            emitter_mat="emi_cyan" if i % 2 == 0 else "emi_amber",
        )
        b.pop_xform()
    for i in range(8):
        a = i * math.pi * 0.25 + math.pi / 8.0
        b.chamfer_box((math.cos(a) * 1.14, math.sin(a) * 1.14, 0.96), (0.14, 0.10, 0.16),
                      cut=0.02, mat="aw_accent_champagne_bronze", bucket="fine", rot=(0.0, 0.0, a))

    # Recessed inner pressure hatch w/ Tier-3 rotary handwheel valve + bolted service plates + exterior keypad!
    b.cylinder((0.0, 0.0, 0.42), 0.87, 0.12, "aw_hull_naval_slate", segs=32, bucket="heavy")
    b.ring((0.0, 0.0, 0.49), 0.72, 0.62, 0.04, "aw_accent_champagne_bronze", segs=28, bucket="fine")
    t3.add_rotary_handwheel_valve(
        ad, center=(0.0, 0.0, 0.48), radius=0.22, spokes=5, stem_h=0.18,
        wheel_mat="hazard", body_mat="dark", stem_mat="chrome", nut_mat="brass",
    )
    for sx in (-0.44, +0.44):
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx, 0.0, 0.48), width=0.24, height=0.34, thick=0.016,
            cols=2, rows=3, bolt_r=0.008, plate_mat="gunmetal", bolt_mat="brass",
        )
    b.chamfer_box((0.0, -1.28, 0.38), (0.44, 0.18, 0.42), cut=0.025, mat="aw_hull_tactical_charcoal", bucket="mech", rot=(-0.24, 0.0, 0.0))
    b.mfd_quad((0.0, -1.375, 0.39), 0.34, 0.26, tile="officers_console", facing="-Y", tilt_x=-0.24)
    t3.add_keypad_access_terminal(
        ad, center=(0.0, +1.28, 0.34), width=0.24, height=0.32, depth=0.068,
        rot=(0.0, 0.0, math.pi), housing_mat="dark", recess_mat="ceramic", key_mat="hull", scan_mat="emi_cyan", status_mat="emi_green",
    )


def build_aw_ext_capital_landing_strut(b: AurelianBuilder) -> None:
    """34. Colossal articulated capital landing strut w/ Tier-3 telescoping drag rams, gussets, looms, D-rings & optics."""
    ad = _aw_ad(b)
    def _hex_pad(rx: float, ry: float) -> list[tuple[float, float]]:
        return [(-rx * 0.56, -ry), (+rx * 0.56, -ry), (+rx, 0.0), (+rx * 0.56, +ry), (-rx * 0.56, +ry), (-rx, 0.0)]

    b.extrude_poly(_hex_pad(1.12, 0.96), 0.14, axis="Z", center=(0.0, 0.0, 0.07), mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.extrude_poly(_hex_pad(0.98, 0.84), 0.16, axis="Z", center=(0.0, 0.0, 0.22), mat="aw_hull_battleship_grey", bucket="heavy")
    for sx in (-0.48, 0.0, +0.48):
        b.box((sx, 0.0, 0.02), (0.30, 1.56, 0.04), "aw_hose_rubber", bucket="fine")
    b.ring((0.0, 0.0, 0.16), 1.06, 0.98, 0.065, "aw_accent_warning_ochre", segs=6, bucket="fine")
    for sx in (-0.36, +0.36):
        b.clevis_yoke((sx, 0.0, 0.28), width=0.40, depth=0.38, pin_r=0.064, mat="aw_hull_naval_slate")
    b.chamfer_box((0.0, 0.0, 0.42), (0.98, 0.44, 0.18), cut=0.04, mat="aw_hull_tactical_charcoal", bucket="heavy")
    # Tier-3 Footpad hoist D-rings + heavy structural web gussets
    for sy in (-0.54, +0.54):
        t3.add_tie_down_d_ring_recess(
            ad, center=(0.0, sy, 0.300), size=0.26, depth=0.048, ring_r=0.068,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
        )
    for sx in (-1.0, 1.0):
        t3.add_gusset_bracket_rib(
            ad, center=(sx * 0.48, 0.0, 0.30), length=0.32, height=0.26, thick=0.036,
            flange_w=0.095, lightening_holes=2, rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            mat="frame", flange_mat="dark", bolt_mat="brass",
        )

    # DUAL PARALLEL MASSIVE OLEO-PNEUMATIC SHOCK PISTONS + Tier-3 machined anchor collars!
    for sx in (-0.36, +0.36):
        b.cylinder((sx, 0.0, 1.18), 0.135, 1.38, "aw_chrome_rod", segs=24, bucket="smooth")
        b.cylinder((sx, 0.0, 2.38), 0.205, 1.48, "aw_hull_battleship_grey", segs=24, bucket="heavy")
        b.ring((sx, 0.0, 1.66), 0.235, 0.145, 0.14, "aw_accent_warning_ochre", segs=24, bucket="mech")
        b.helical_coil((sx, 0.0, 1.24), coil_r=0.205, height=0.82, turns=5.5, tube_r=0.034, mat="aw_hull_naval_slate")
        b.beam((sx, -0.18, 1.76), (sx, -0.58, 1.26), 0.11, 0.068, "aw_titanium_bare", bucket="mech")
        b.beam((sx, -0.58, 1.26), (sx, -0.18, 0.72), 0.11, 0.068, "aw_titanium_bare", bucket="mech")
        b.cylinder((sx, -0.58, 1.26), 0.052, 0.18, "aw_chrome_rod", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        t3.add_machined_anchor_flange(
            ad, center=(sx, 0.0, 3.04), outer_r=0.27, inner_r=0.19, height=0.10,
            bolt_count=8, gusset_count=4, rot=(math.pi, 0.0, 0.0),
            mat="dark", gasket_mat="ceramic", bolt_mat="brass",
        )

    b.chamfer_box((0.0, 0.0, 2.34), (1.16, 0.56, 1.18), cut=0.08, mat="aw_hull_naval_slate", bucket="heavy")
    b.chamfer_box((0.0, -0.28, 2.40), (0.86, 0.12, 0.88), cut=0.05, mat="aw_hull_pearl_titanium", bucket="plate")
    t3.add_recessed_hex_bolt_plate(
        ad, center=(0.0, -0.34, 2.58), width=0.64, height=0.32, thick=0.020,
        cols=3, rows=2, bolt_r=0.010, rot=(math.pi * 0.5, 0.0, 0.0),
        plate_mat="frame", bolt_mat="brass",
    )
    b.stencil_quad((0.0, -0.358, 2.58), 0.56, 0.16, region="concord_cvn", facing="-Y")
    t3.add_cable_gland_junction_box(
        ad, center=(0.0, +0.30, 2.42), width=0.30, height=0.34, depth=0.11,
        glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi),
        box_mat="frame", lid_mat="gunmetal", gland_mat="brass", led_mat="emi_amber",
    )
    # Dual high-intensity opaque Tier-3 baffled landing spotlights!
    b.chamfer_box((0.0, -0.34, 2.12), (0.56, 0.16, 0.22), cut=0.03, mat="aw_hull_tactical_charcoal", bucket="mech")
    for lx in (-0.15, +0.15):
        t3.add_holo_projector_emitter_lens(
            ad, center=(lx, -0.41, 2.12), radius=0.075, height=0.072,
            rot=(math.pi * 0.5, 0.0, 0.0),
            housing_mat="dark", baffle_mat="ceramic", ring_mat="brass", emitter_mat="emi_warm",
        )

    # UPPER FUSELAGE TRUNNION BAY + TWIN TIER-3 TELESCOPING DRAG-BRACE RAMS + BRAIDED HYDRAULIC LOOMS!
    b.chamfer_box((0.0, 0.0, 3.22), (1.56, 0.88, 0.36), cut=0.08, mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.cylinder((0.0, 0.0, 3.22), 0.11, 1.78, "aw_chrome_rod", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for sx in (-0.42, +0.42):
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(sx, +0.96, 3.16), p1=(sx, +0.20, 1.78), barrel_r=0.072, extend_frac=0.45, stages=2,
            barrel_mat="gunmetal", collar_mat="hazard", rod_mat="chrome", seal_mat="rubber",
        )
        b.chamfer_box((sx, +0.96, 3.22), (0.38, 0.42, 0.32), cut=0.05, mat="aw_hull_naval_slate", bucket="heavy")
        t3.add_braided_hose_loom(
            ad,
            p0=(sx * 1.45, +0.14, 3.04),
            p1=(sx * 1.85, +0.34, 2.10),
            p2=(sx * 1.65, +0.24, 1.18),
            p3=(sx * 1.20, +0.12, 0.52),
            radius=0.028, strands=2, segs=18, ring_segs=10, n_clamps=3,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )


def build_aw_ext_escape_pod_launch_bank(b: AurelianBuilder) -> None:
    """35. Sculptural curved-brow recessed 4-pod escape-pod bay w/ Tier-3 latches, strobes, keypads, vents & looms."""
    ad = _aw_ad(b)
    b.chamfer_box((0.0, +0.62, 0.84), (3.56, 0.88, 1.54), cut=0.10, mat="aw_hull_battleship_grey", bucket="heavy")
    b.curved_arch_shell(
        span_x=3.64,
        arch_pts_yz=[(-0.18, 1.48), (+0.02, 1.66), (+0.48, 1.72), (+1.04, 1.60)],
        thick=0.12, center=(0.0, 0.0, 0.0), mat="aw_hull_pearl_titanium", bucket="plate",
    )
    b.curved_arch_shell(
        span_x=3.64,
        arch_pts_yz=[(-0.16, 0.16), (+0.06, 0.02), (+0.56, 0.00), (+1.04, 0.08)],
        thick=0.10, center=(0.0, 0.0, 0.0), mat="aw_hull_naval_slate", bucket="heavy",
    )
    for rx in (-1.74, -0.80, 0.0, +0.80, +1.74):
        rib_pts = [(-0.14, 0.14), (+0.26, 0.14), (+0.26, 1.54), (-0.14, 1.54), (-0.06, 1.32), (-0.06, 0.36)]
        b.extrude_poly(rib_pts, 0.12 if abs(rx) > 1.5 else 0.085, axis="X", center=(rx, 0.0, 0.0), mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.stencil_quad((0.0, -0.02, 0.12), 3.16, 0.11, region="hazard_chevrons", facing="-Y")

    # Tier-3 brow & sill rivet seam strips + braided life-support umbilical bus + end rescue override keypads & flank louvers!
    t3.add_rivet_seam_strip(
        ad, p0=(-1.68, -0.06, 1.54), p1=(+1.68, -0.06, 1.54),
        width=0.056, thick=0.008, pitch=0.22, rivet_r=0.006, up=(0.0, -1.0, 0.0),
        strip_mat="frame", rivet_mat="brass",
    )
    t3.add_braided_hose_loom(
        ad,
        p0=(-1.64, +0.16, 1.46),
        p1=(-0.56, +0.12, 1.50),
        p2=(+0.56, +0.12, 1.50),
        p3=(+1.64, +0.16, 1.46),
        radius=0.024, strands=2, segs=18, ring_segs=8, n_clamps=4,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )
    for sx in (-1.0, 1.0):
        t3.add_angled_louver_vent_grille(
            ad, center=(sx * 1.78, +0.58, 0.84), width=0.56, height=0.68, depth=0.058,
            blade_count=8, angle_deg=32.0, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            frame_mat="dark", blade_mat="chrome", plenum_mat="ceramic", bolt_mat="brass",
        )
        t3.add_keypad_access_terminal(
            ad, center=(sx * 1.72, -0.08, 0.86), width=0.14, height=0.22, depth=0.048,
            housing_mat="dark", recess_mat="ceramic", key_mat="hull", scan_mat="emi_cyan", status_mat="emi_green",
        )

    # FOUR RECESSED ARCHED ARMORED LIFEBOAT ESCAPE-POD LAUNCH HATCHES w/ Tier-3 latches, bolt plates & Fresnel strobes!
    for idx, px in enumerate((-1.26, -0.42, +0.42, +1.26)):
        b.chamfer_box((px, +0.20, 0.84), (0.68, 0.32, 1.06), cut=0.18, mat="aw_armor_carbon", bucket="mech", axis="Y")
        b.hollow_frame_extrude(
            [(-0.31, -0.46), (+0.31, -0.46), (+0.31, +0.46), (-0.31, +0.46)],
            [(-0.25, -0.40), (+0.25, -0.40), (+0.25, +0.40), (-0.25, +0.40)],
            0.08, axis="Y", center=(px, +0.06, 0.84), mat="aw_accent_warning_ochre", bucket="mech",
        )
        b.chamfer_box((px, +0.10, 0.84), (0.48, 0.16, 0.78), cut=0.14, mat="aw_hull_naval_slate", bucket="plate", axis="Y")
        b.chamfer_box((px, +0.02, 0.84), (0.38, 0.06, 0.62), cut=0.10, mat="aw_hull_pearl_titanium", bucket="plate", axis="Y")
        t3.add_recessed_hex_bolt_plate(
            ad, center=(px, +0.005, 0.62), width=0.26, height=0.18, thick=0.016,
            cols=2, rows=2, bolt_r=0.007, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="brass",
        )
        t3.add_compression_latch_handle(
            ad, center=(px, -0.010, 0.80), width=0.13, height=0.16, depth=0.028,
            housing_mat="dark", paddle_mat="accent_red", pin_mat="chrome",
        )
        t3.add_fresnel_strobe_beacon(
            ad, center=(px, +0.02, 1.38), radius=0.038, height=0.11, guard_posts=4,
            rot=(math.pi * 0.5, 0.0, 0.0),
            base_mat="dark", cage_mat="ceramic", reflector_mat="chrome",
            emitter_mat="emi_green" if idx != 2 else "emi_amber",
        )
        b.stencil_quad((px, -0.014, 1.00), 0.34, 0.11, region="rescue_eject", facing="-Y")
        for sx_t in (-0.11, +0.11):
            b.cylinder((px + sx_t, -0.010, 1.14), 0.030, 0.03, "aw_titanium_heatblued", segs=14, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))


def build_aw_ext_prow_approach_chevron_block(b: AurelianBuilder) -> None:
    """36. Sculptural curved overhanging flight-deck prow jaw arch w/ Tier-3 anchor bollards, trenches, gussets & strobes."""
    ad = _aw_ad(b)
    b.chamfer_box((0.0, +0.08, 0.07), (4.00, 1.62, 0.14), cut=0.04, mat="aw_deck_titanium_plate", bucket="heavy")
    b.box((0.0, -0.68, 0.09), (3.96, 0.10, 0.11), "aw_accent_warning_ochre", bucket="mech")
    b.stencil_quad((0.0, -0.735, 0.09), 3.60, 0.095, region="hazard_chevrons", facing="-Y")

    wall_pts = [(-0.18, 0.14), (+0.88, 0.14), (+0.88, 2.38), (+0.32, 2.38), (+0.10, 1.72), (-0.18, 0.72)]
    b.extrude_poly(wall_pts, 3.96, axis="X", center=(0.0, 0.0, 0.0), mat="aw_hull_battleship_grey", bucket="heavy")
    b.curved_arch_shell(
        span_x=4.00,
        arch_pts_yz=[(-0.34, 2.32), (-0.08, 2.52), (+0.42, 2.54), (+0.90, 2.40)],
        thick=0.14, center=(0.0, 0.0, 0.0), mat="aw_hull_naval_slate", bucket="heavy",
    )
    rib_pts = [(-0.30, 0.14), (+0.90, 0.14), (+0.90, 2.44), (-0.28, 2.36), (-0.14, 1.76), (-0.30, 0.72)]
    for rx in (-1.88, -0.62, +0.62, +1.88):
        b.extrude_poly(rib_pts, 0.20 if abs(rx) > 1.5 else 0.14, axis="X", center=(rx, 0.0, 0.0), mat="aw_hull_tactical_charcoal", bucket="heavy")
        b.box((rx, -0.26, 0.56), (0.08, 0.06, 0.48), "aw_accent_champagne_bronze", bucket="fine")
        t3.add_gusset_bracket_rib(
            ad, center=(rx, -0.22, 0.14), length=0.34, height=0.28, thick=0.032,
            flange_w=0.088, lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="dark", bolt_mat="brass",
        )
    b.stencil_quad((0.0, -0.26, 2.38), 1.44, 0.14, region="flight_deck", facing="-Y")
    t3.add_rivet_seam_strip(
        ad, p0=(-1.84, -0.26, 2.26), p1=(+1.84, -0.26, 2.26),
        width=0.056, thick=0.009, pitch=0.22, rivet_r=0.006, up=(0.0, -1.0, 0.0),
        strip_mat="frame", rivet_mat="brass",
    )

    # THREE RECESSED ILLUMINATED AMBER APPROACH CHEVRONS + Tier-3 approach Fresnel strobes + recessed louvers!
    slope_ang = -math.atan2(0.46, 1.60)
    for cx in (-1.25, 0.0, +1.25):
        b.push_tr((cx, +0.03, 1.48), (slope_ang, 0.0, 0.0))
        b.chamfer_box((0.0, +0.02, 0.0), (0.86, 0.12, 0.86), cut=0.04, mat="aw_hull_tactical_charcoal", bucket="mech", axis="Y")
        b.beam((-0.22, -0.042, +0.28), (+0.26, -0.042, 0.00), 0.10, 0.034, "aw_emi_amber_warn", bucket="raw")
        b.beam((-0.22, -0.042, -0.28), (+0.26, -0.042, 0.00), 0.10, 0.034, "aw_emi_amber_warn", bucket="raw")
        b.beam((-0.26, -0.040, +0.15), (+0.02, -0.040, 0.00), 0.028, 0.024, "aw_emi_cyan_holo", bucket="raw")
        b.beam((-0.26, -0.040, -0.15), (+0.02, -0.040, 0.00), 0.028, 0.024, "aw_emi_cyan_holo", bucket="raw")
        b.pop_xform()
        t3.add_fresnel_strobe_beacon(
            ad, center=(cx, -0.16, 2.22), radius=0.062, height=0.18, guard_posts=4,
            rot=(math.pi * 0.5, 0.0, 0.0),
            base_mat="dark", cage_mat="ceramic", reflector_mat="chrome", emitter_mat="emi_amber",
        )
        t3.add_angled_louver_vent_grille(
            ad, center=(cx, -0.14, 0.56), width=0.72, height=0.32, depth=0.055,
            blade_count=6, angle_deg=30.0, frame_mat="dark", blade_mat="chrome", plenum_mat="ceramic", bolt_mat="brass",
        )

    # Flight-deck recessed drainage trenches + tie-down D-ring pans + comms junction boxes!
    for tx in (-0.62, +0.62):
        t3.add_grated_trench_frame(
            ad, center=(tx, -0.44, 0.112), length=0.72, width=0.28, depth=0.064, bar_pitch=0.10,
            frame_mat="dark", grate_mat="grate", trough_mat="ceramic", bolt_mat="chrome",
        )
        t3.add_tie_down_d_ring_recess(
            ad, center=(tx, -0.18, 0.142), size=0.22, depth=0.040, ring_r=0.056,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
        )
    for sx in (-1.66, +1.66):
        t3.add_cable_gland_junction_box(
            ad, center=(sx, -0.18, 1.38), width=0.24, height=0.30, depth=0.088,
            glands_bottom=2, glands_side=1, box_mat="frame", lid_mat="gunmetal", gland_mat="brass", led_mat="emi_cyan",
        )

    # THREE MASSIVE FORGED TITANIUM FLIGHT-DECK TIE-DOWN BOLLARDS w/ Tier-3 machined anchor flanges!
    for bx in (-1.25, 0.0, +1.25):
        t3.add_machined_anchor_flange(
            ad, center=(bx, -0.44, 0.14), outer_r=0.19, inner_r=0.095, height=0.095,
            bolt_count=8, gusset_count=4, mat="dark", gasket_mat="ceramic", bolt_mat="brass",
        )
        b.cylinder((bx, -0.44, 0.34), 0.088, 0.28, "aw_titanium_bare", segs=18, bucket="heavy")
        b.cylinder((bx, -0.44, 0.48), 0.122, 0.075, "aw_accent_champagne_bronze", segs=18, bucket="mech")
        b.cylinder((bx, -0.44, 0.34), 0.042, 0.32, "aw_chrome_rod", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))


EXTERIOR_BUILDERS: dict[str, tuple[Callable[[AurelianBuilder], None], dict]] = {
    "aw_ext_capital_ion_drive_block":    (build_aw_ext_capital_ion_drive_block,    {"category": "4_exterior", "size_m": [4.90, 3.30, 3.12], "role": "capital_drive"}),
    "aw_ext_heavy_naval_turret_s5":      (build_aw_ext_heavy_naval_turret_s5,      {"category": "4_exterior", "size_m": [5.80, 3.16, 2.24], "role": "s5_rail_turret"}),
    "aw_ext_ciws_point_defense_turret":  (build_aw_ext_ciws_point_defense_turret,  {"category": "4_exterior", "size_m": [2.25, 1.66, 1.18], "role": "ciws_pd"}),
    "aw_ext_vls_torpedo_silo_bay":       (build_aw_ext_vls_torpedo_silo_bay,       {"category": "4_exterior", "size_m": [3.40, 2.20, 0.96], "role": "vls_torpedoes"}),
    "aw_ext_capital_radiator_trench":    (build_aw_ext_capital_radiator_trench,    {"category": "4_exterior", "size_m": [4.20, 2.10, 0.54], "role": "radiator_trench"}),
    "aw_ext_conning_tower_radar_mast":   (build_aw_ext_conning_tower_radar_mast,   {"category": "4_exterior", "size_m": [2.46, 2.10, 3.80], "role": "radar_mast"}),
    "aw_ext_hangar_blast_door_frame":    (build_aw_ext_hangar_blast_door_frame,    {"category": "4_exterior", "size_m": [1.66, 6.20, 4.20], "role": "hangar_mouth"}),
    "aw_ext_belt_armor_plate_4m":        (build_aw_ext_belt_armor_plate_4m,        {"category": "4_exterior", "size_m": [4.00, 2.40, 0.34], "role": "belt_armor"}),
    "aw_ext_naval_docking_umbilical":    (build_aw_ext_naval_docking_umbilical,    {"category": "4_exterior", "size_m": [2.80, 2.86, 1.24], "role": "docking_collar"}),
    "aw_ext_capital_landing_strut":      (build_aw_ext_capital_landing_strut,      {"category": "4_exterior", "size_m": [2.26, 2.42, 3.40], "role": "capital_gear"}),
    "aw_ext_escape_pod_launch_bank":     (build_aw_ext_escape_pod_launch_bank,     {"category": "4_exterior", "size_m": [3.60, 1.10, 1.65], "role": "escape_pods"}),
    "aw_ext_prow_approach_chevron_block":(build_aw_ext_prow_approach_chevron_block,{"category": "4_exterior", "size_m": [4.00, 1.64, 2.46], "role": "prow_chevrons"}),
}
