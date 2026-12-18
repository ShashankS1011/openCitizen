"""Varda Aerospace Group 4 — Stealth-Fighter & Fast-Courier Exterior Hardware (12 Tier-3 AAA Nanite Parts).

Embodies Varda Aerospace's unmistakable predatory stealth DNA (Aegis Gladius/Sabre x Origin Jumpworks x F-22/YF-23/Su-57):
  - ICONIC 2D flat-chevron thrust-vectoring stealth nozzles (TRUE HOLLOW OPEN THROAT + glowing cobalt/cyan flameholder)
  - Diverterless caret S-duct stealth intakes with sawtooth radar-baffle lips & flush IR-suppressing louvers
  - Razor-swept LERX chine strakes, swept wingtip micro-RCS pods, canted 26-deg V-tail stabilizers
  - Open serrated ventral stealth weapon bays carrying 4 tucked AIM-90 air-to-space missiles
  - Diamond-faceted F-35-style opaque EO/IR chin targeting pod & sleek wheeled folding tri-gear
  - Powered by `loc_kit/tier3_detail_lib.py` (`Tier3Adapter` -> `_VA_T3_PALETTE`)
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
from ship_kits.va_materials_lib import VardaKitBuilder  # noqa: E402


_VA_T3_PALETTE: dict[str, str] = {
    "hull": "va_hull_stealth_carbon",
    "gunmetal": "va_hull_obsidian_slate",
    "frame": "va_hull_titanium_silver",
    "dark": "va_int_frame_carbon",
    "chrome": "va_titanium_bare",
    "brass": "va_gold_busbar",
    "copper": "va_copper_coil",
    "rubber": "va_hose_rubber",
    "fabric": "va_alcantara_dark",
    "wood": "va_int_wall_slate",
    "concrete": "va_floor_titanium_deck",
    "grate": "va_floor_grate",
    "ceramic": "va_armor_ram_dark",
    "accent": "va_accent_gold",
    "accent_red": "va_accent_crimson",
    "accent_blue": "va_accent_cobalt",
    "hazard": "va_hazard_gold",
    "emi_cyan": "va_emi_ice_cyan",
    "emi_amber": "va_emi_gold",
    "emi_warm": "va_emi_white",
    "emi_red": "va_emi_red",
    "emi_green": "va_emi_hud_green",
    "ui_screen": "va_ui_mfd",
    "signage": "va_decal_stencil",
}


def _va_ad(b: VardaKitBuilder) -> t3.Tier3Adapter:
    return t3.Tier3Adapter(b, palette=_VA_T3_PALETTE)


def _va_stealth_missile_opaque(
    b: VardaKitBuilder,
    ad: t3.Tier3Adapter,
    center: tuple[float, float, float],
    length: float = 1.96,
    radius: float = 0.066,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> None:
    """100% opaque Nanite-safe AIM-90 stealth air-to-space missile (ZERO translucent glass!)."""
    b.push_tr(center, rot)
    hl = length * 0.5
    b.cylinder((-0.08, 0.0, 0.0), radius, length * 0.80, "va_hull_obsidian_slate", segs=22,
               bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    nose_prof = [
        (0.002, 0.28), (radius * 0.38, 0.24), (radius * 0.72, 0.16),
        (radius * 0.94, 0.06), (radius, 0.0),
    ]
    b.lathe(nose_prof, center=(hl - 0.28, 0.0, 0.0), segs=22, mat="va_hull_stealth_carbon",
            bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0), closed=False)
    # Opaque baffled IR/AESA nose seeker aperture (chrome collar + carbon baffle + glowing ice-cyan focal ring)
    b.ring((hl - 0.05, 0.0, 0.0), radius * 0.56, radius * 0.36, 0.024, "va_titanium_bare", segs=18,
           bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    b.sphere((hl - 0.04, 0.0, 0.0), (0.044, radius * 0.36, radius * 0.36), "va_armor_ram_dark", u_segs=16, v_segs=10)
    b.ring((hl - 0.03, 0.0, 0.0), radius * 0.32, radius * 0.18, 0.014, "va_emi_ice_cyan", segs=16,
           bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    # Authentic muted military ordnance identification bands & umbilical lug collar
    b.ring((hl - 0.38, 0.0, 0.0), radius * 1.03, radius * 0.96, 0.055, "va_accent_gold", segs=22,
           bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((hl - 0.58, 0.0, 0.0), radius * 1.03, radius * 0.96, 0.042, "va_accent_crimson", segs=22,
           bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((0.0, 0.0, 0.0), radius * 1.05, radius * 0.96, 0.048, "va_titanium_bare", segs=22,
           bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    for i in range(4):
        ang = math.pi * 0.25 + i * math.pi * 0.5
        b.push_tr((0.0, 0.0, 0.0), (ang, 0.0, 0.0))
        f_fin = [(+0.32, radius * 0.9), (+0.12, radius * 2.15), (-0.12, radius * 2.15), (-0.18, radius * 0.9)]
        b.extrude_poly(f_fin, 0.012, axis="Y", center=(0.0, 0.0, 0.0), mat="va_hull_titanium_silver", bucket="fine")
        r_fin = [(-hl + 0.42, radius * 0.9), (-hl + 0.14, radius * 2.55), (-hl + 0.04, radius * 2.55), (-hl + 0.04, radius * 0.9)]
        b.extrude_poly(r_fin, 0.014, axis="Y", center=(0.0, 0.0, 0.0), mat="va_hull_stealth_carbon", bucket="fine")
        b.pop_xform()
    b.ring((-hl + 0.02, 0.0, 0.0), radius * 0.88, radius * 0.56, 0.10, "va_titanium_heatblued",
           segs=20, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((-hl + 0.05, 0.0, 0.0), radius * 0.52, 0.03, "va_armor_ram_dark",
               segs=18, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    b.pop_xform()


def build_va_ext_2d_vector_nozzle(b: VardaKitBuilder) -> None:
    """25. ICONIC F-22/YF-23 2D flat-chevron stealth vectoring nozzle w/ HOLLOW throat, Tier-3 IR louvers & actuators."""
    ad = _va_ad(b)
    cz = 0.42

    for sz in (-1.0, 1.0):
        z0_in, z0_out = cz + sz * 0.25, cz + sz * 0.34
        z1_in, z1_out = cz + sz * 0.19, cz + sz * 0.27
        wall_secs = [
            [(+1.16, -0.54, z0_in), (+1.16, +0.54, z0_in), (+1.16, +0.44, z0_out), (+1.16, -0.44, z0_out)],
            [(+0.32, -0.58, z0_in), (+0.32, +0.58, z0_in), (+0.32, +0.48, z0_out), (+0.32, -0.48, z0_out)],
            [(-0.52, -0.52, z1_in), (-0.52, +0.52, z1_in), (-0.52, +0.44, z1_out), (-0.52, -0.44, z1_out)],
        ]
        b.loft_sections(wall_secs, mat="va_hull_stealth_carbon", bucket="heavy")
        b.sawtooth_edge((-0.52, 0.0, cz + sz * 0.265), 0.86, tooth_w=0.17, tooth_d=0.095, thick=0.022,
                        mat="va_hull_titanium_silver", rot=(0.0, 0.0, math.pi * 0.5))
        # Conformal flush RAM fastener inspection bay + IR-suppressing bleed louver on top & bottom cowls!
        t3.add_recessed_hex_bolt_plate(
            ad, center=(+0.68, 0.0, cz + sz * 0.332), width=0.46, height=0.44, thick=0.014,
            cols=3, rows=2, bolt_r=0.007, rot=(0.0 if sz > 0 else math.pi, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="brass",
        )
        t3.add_angled_louver_vent_grille(
            ad, center=(-0.08, 0.0, cz + sz * 0.298), width=0.48, height=0.52, depth=0.036,
            blade_count=7, angle_deg=32.0, rot=(-sz * math.pi * 0.5, 0.0, 0.0),
            frame_mat="dark", blade_mat="frame", plenum_mat="ceramic", bolt_mat="brass",
        )

    for sy in (-1.0, 1.0):
        rot_y = (0.0, 0.0, 0.0 if sy < 0 else math.pi)
        side_pts = [
            (+1.16, cz - 0.30), (+1.16, cz + 0.30), (-0.52, cz + 0.24),
            (-1.14, cz + 0.10), (-1.14, cz - 0.10), (-0.52, cz - 0.24),
        ]
        b.extrude_poly(side_pts, 0.13, axis="Y", center=(0.0, sy * 0.51, 0.0), mat="va_hull_obsidian_slate", bucket="heavy")
        inner_pts = [
            (+0.96, cz - 0.22), (+0.96, cz + 0.22), (-0.52, cz + 0.18),
            (-1.08, cz + 0.08), (-1.08, cz - 0.08), (-0.52, cz - 0.18),
        ]
        b.extrude_poly(inner_pts, 0.036, axis="Y", center=(0.0, sy * 0.435, 0.0), mat="va_titanium_heatblued", bucket="mech")
        b.box((-0.14, sy * 0.58, cz), (0.86, 0.04, 0.26), "va_armor_ram_dark", bucket="mech")
        for sz in (-0.09, +0.09):
            t3.add_telescoping_hydraulic_piston(
                ad, p0=(+0.26, sy * 0.575, cz + sz), p1=(-0.72, sy * 0.535, cz + sz * 1.45),
                barrel_r=0.022, extend_frac=0.45, stages=2,
                barrel_mat="frame", collar_mat="accent", rod_mat="chrome", seal_mat="rubber",
            )
        t3.add_cooling_fin_heatsink_block(
            ad, center=(+0.68, sy * 0.545, cz - 0.10), width=0.44, depth=0.056, height=0.14,
            fin_count=10, rot=rot_y, fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        )
        t3.add_braided_hose_loom(
            ad,
            p0=(+0.96, sy * 0.54, cz - 0.18),
            p1=(+0.52, sy * 0.58, cz - 0.16),
            p2=(+0.08, sy * 0.58, cz - 0.14),
            p3=(-0.36, sy * 0.55, cz - 0.10),
            radius=0.013, strands=2, segs=14, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
        t3.add_rivet_seam_strip(
            ad, p0=(+1.06, sy * 0.44, cz + 0.335), p1=(-0.44, sy * 0.42, cz + 0.275),
            width=0.036, thick=0.006, pitch=0.13, rivet_r=0.004, up=(0.0, 0.0, 1.0),
            strip_mat="frame", rivet_mat="brass",
        )
        b.box((+0.68, sy * 0.578, cz + 0.08), (0.68, 0.016, 0.036), "va_accent_gold", bucket="fine")
        b.stencil_quad((+0.68, sy * 0.582, cz - 0.08), 0.52, 0.14, region="danger_exhaust", facing="+Y" if sy > 0 else "-Y")

    # Forward machined anchor bulkhead flange (+X = +1.16)
    b.ring((+1.16, 0.0, cz), 0.44, 0.34, 0.10, "va_titanium_bare", segs=28, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    t3.add_machined_anchor_flange(
        ad, center=(+1.14, 0.0, cz), outer_r=0.43, inner_r=0.33, height=0.060,
        bolt_count=8, gusset_count=0, rot=(0.0, -math.pi * 0.5, 0.0),
        mat="gunmetal", gasket_mat="dark", bolt_mat="brass",
    )
    b.chamfer_box((+0.32, 0.0, cz + 0.34), (1.36, 0.20, 0.055), cut=0.024, mat="va_hull_titanium_silver", bucket="plate")
    b.box((+0.32, 0.0, cz + 0.372), (1.16, 0.055, 0.014), "va_accent_cobalt", bucket="fine")

    # ARTICULATED UPPER & LOWER 2D FLAT-CHEVRON THRUST-VECTORING PADDLES
    for sz, pitch_deg in ((+1.0, +4.0), (-1.0, -4.0)):
        b.push_tr((-0.50, 0.0, cz + sz * 0.225), (0.0, math.radians(pitch_deg), 0.0))
        pad_pts = [(0.0, -0.43), (0.0, +0.43), (-0.52, +0.42), (-0.74, 0.0), (-0.52, -0.42)]
        b.extrude_poly(pad_pts, 0.048, axis="Z", center=(0.0, 0.0, sz * 0.020), mat="va_hull_stealth_carbon", bucket="plate")
        tile_pts = [(-0.04, -0.40), (-0.04, +0.40), (-0.48, +0.39), (-0.68, 0.0), (-0.48, -0.39)]
        b.extrude_poly(tile_pts, 0.022, axis="Z", center=(0.0, 0.0, -sz * 0.016), mat="va_titanium_heatblued", bucket="mech")
        soot_pts = [(-0.46, -0.38), (-0.46, +0.38), (-0.68, 0.0)]
        b.extrude_poly(soot_pts, 0.014, axis="Z", center=(0.0, 0.0, -sz * 0.028), mat="va_armor_ram_dark", bucket="fine")
        b.cylinder((0.0, 0.0, 0.0), 0.028, 0.88, "va_titanium_bare", segs=16, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
        for ry in (-0.26, 0.0, 0.26):
            b.box((-0.26, ry, sz * 0.048), (0.44, 0.036, 0.024), "va_hull_titanium_silver", bucket="fine")
        for sy in (-1.0, 1.0):
            b.clevis_yoke((-0.34, sy * 0.42, sz * 0.042), rot=(sy * math.pi * 0.5, 0.0, 0.0),
                          width=0.075, depth=0.085, pin_r=0.014, mat="va_titanium_bare")
        b.pop_xform()

    for sy in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            b.beam((-0.56, sy * 0.56, cz + sz * 0.14), (-0.82, sy * 0.44, cz + sz * 0.29), 0.030, 0.026, "va_hull_titanium_silver", bucket="mech")
            b.sphere((-0.56, sy * 0.56, cz + sz * 0.14), 0.032, "va_gold_busbar", u_segs=12, v_segs=10)
        b.chamfer_box((+0.78, sy * 0.57, cz + 0.18), (0.52, 0.095, 0.11), cut=0.026, mat="va_hull_obsidian_slate", bucket="mech")
        b.box((+1.04, sy * 0.57, cz + 0.18), (0.04, 0.068, 0.072), "va_armor_ram_dark", bucket="fine")

    # DEEP OPEN HOLLOW THROAT + GLOWING COBALT & ICE-CYAN AFTERBURNER FLAMEHOLDER
    for sz in (-1.0, 1.0):
        b.box((+0.20, 0.0, cz + sz * 0.222), (1.36, 0.84, 0.024), "va_titanium_heatblued", bucket="mech")
    b.box((+0.68, 0.0, cz), (0.06, 0.82, 0.40), "va_emi_cobalt", bucket="raw")
    flame_out = [(-0.38, -0.17), (+0.38, -0.17), (+0.42, 0.0), (+0.38, +0.17), (-0.38, +0.17), (-0.42, 0.0)]
    flame_in  = [(-0.29, -0.11), (+0.29, -0.11), (+0.32, 0.0), (+0.29, +0.11), (-0.29, +0.11), (-0.32, 0.0)]
    b.hollow_frame_extrude(flame_out, flame_in, 0.14, axis="X", center=(-0.10, 0.0, cz), mat="va_emi_cobalt", bucket="raw")
    b.hollow_frame_extrude(flame_out, flame_in, 0.12, axis="X", center=(-0.44, 0.0, cz), mat="va_emi_ice_cyan", bucket="raw")
    b.box((-0.26, 0.0, cz), (0.32, 0.56, 0.14), "va_emi_cobalt", bucket="raw")
    b.lathe([(0.12, 0.0), (0.090, 0.24), (0.022, 0.54)], center=(+0.24, 0.0, cz), segs=18,
            mat="va_titanium_heatblued", bucket="smooth", rot=(0.0, -math.pi * 0.5, 0.0), closed=False)
    for sy in (-0.22, +0.22):
        b.box((-0.34, sy, cz), (0.12, 0.022, 0.36), "va_hull_stealth_carbon", bucket="fine")
    b.box((-0.34, 0.0, cz), (0.12, 0.78, 0.022), "va_hull_stealth_carbon", bucket="fine")


def build_va_ext_s_duct_intake_cowl(b: VardaKitBuilder) -> None:
    """26. Cantilevered supersonic S-duct stealth cheek intake w/ Tier-3 flush louvers, conformal hatches & intercoolers."""
    ad = _va_ad(b)
    outer_secs = [
        [(+1.00, -0.50, 0.06), (+0.96, +0.46, 0.02), (+1.34, +0.52, 0.68), (+1.28, -0.34, 0.72)],
        [(+0.48, -0.54, 0.00), (+0.48, +0.52, 0.00), (+0.52, +0.54, 0.78), (+0.52, -0.38, 0.78)],
        [(-0.34, -0.48, 0.00), (-0.34, +0.48, 0.00), (-0.34, +0.44, 0.66), (-0.34, -0.34, 0.66)],
        [(-1.14, -0.36, 0.00), (-1.14, +0.36, 0.00), (-1.14, +0.24, 0.24), (-1.14, -0.24, 0.24)],
    ]
    b.loft_sections(outer_secs, mat="va_hull_stealth_carbon", bucket="heavy", cap_start=False)

    b.beam((+1.00, -0.50, 0.06), (+1.28, -0.34, 0.72), 0.056, 0.062, "va_hull_titanium_silver", bucket="heavy")
    b.beam((+1.28, -0.34, 0.72), (+1.34, +0.52, 0.68), 0.056, 0.064, "va_hull_titanium_silver", bucket="heavy")
    b.beam((+1.34, +0.52, 0.68), (+0.96, +0.46, 0.02), 0.056, 0.062, "va_hull_titanium_silver", bucket="heavy")
    b.beam((+0.96, +0.46, 0.02), (+1.00, -0.50, 0.06), 0.052, 0.056, "va_hull_titanium_silver", bucket="heavy")
    b.sawtooth_edge((+1.31, 0.09, 0.70), 0.80, tooth_w=0.14, tooth_d=0.075, thick=0.022, mat="va_hull_titanium_silver", rot=(0.0, 0.0, math.pi * 0.5))

    strake_secs = [
        [(+0.78, +0.50, 0.14), (+0.78, +0.68, 0.04), (+0.78, +0.52, 0.24)],
        [(-0.08, +0.50, 0.14), (-0.08, +0.72, 0.02), (-0.08, +0.50, 0.28)],
        [(-0.96, +0.38, 0.08), (-0.96, +0.56, 0.02), (-0.96, +0.38, 0.18)],
    ]
    b.loft_sections(strake_secs, mat="va_hull_obsidian_slate", bucket="plate")
    b.box((+0.12, -0.52, 0.36), (1.18, 0.045, 0.14), "va_armor_ram_dark", bucket="mech")

    b.box((+0.42, 0.04, 0.37), (0.94, 0.72, 0.48), "va_armor_ram_dark", bucket="mech")
    ramp_pts = [(+0.44, -0.34), (+1.06, -0.34), (+0.78, -0.18), (+0.44, -0.22)]
    b.extrude_poly(ramp_pts, 0.44, axis="Z", center=(0.0, 0.0, 0.37), mat="va_hull_obsidian_slate", bucket="mech")
    for sy in (-0.18, -0.02, +0.14, +0.28):
        b.box((+0.72, sy, 0.37), (0.44, 0.018, 0.46), "va_hull_obsidian_slate", bucket="fine", rot=(0.0, 0.0, 0.24))
        b.box((+0.93, sy - 0.04, 0.37), (0.022, 0.020, 0.46), "va_hull_titanium_silver", bucket="fine", rot=(0.0, 0.0, 0.24))
    b.compressor_rotor((+0.36, 0.08, 0.37), radius=0.25, n_blades=16, rot=(0.0, math.pi * 0.5, 0.0))

    # Tier-3 Dorsal flush auxiliary blow-in hatch w/ hex bolts, knuckle hinge, latch & recessed IR bypass louvers!
    b.chamfer_box((+0.26, 0.06, 0.76), (0.58, 0.56, 0.036), cut=0.032, mat="va_hull_obsidian_slate", bucket="plate")
    t3.add_recessed_hex_bolt_plate(
        ad, center=(+0.26, 0.06, 0.774), width=0.46, height=0.44, thick=0.014,
        cols=3, rows=2, bolt_r=0.007, plate_mat="gunmetal", bolt_mat="brass",
    )
    t3.add_hinge_knuckle_pin(
        ad, center=(+0.26, +0.30, 0.778), length=0.26, leaf_w=0.040, leaf_t=0.008,
        knuckle_r=0.009, knuckles=5, rot=(math.pi * 0.5, 0.0, math.pi * 0.5),
        mat="gunmetal", pin_mat="chrome",
    )
    t3.add_compression_latch_handle(
        ad, center=(+0.26, -0.14, 0.770), width=0.11, height=0.13, depth=0.020,
        rot=(math.pi * 0.5, 0.0, 0.0), housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )
    t3.add_angled_louver_vent_grille(
        ad, center=(-0.26, 0.06, 0.65), width=0.58, height=0.44, depth=0.044,
        blade_count=7, angle_deg=32.0, rot=(-math.pi * 0.5, 0.0, 0.0),
        frame_mat="dark", blade_mat="frame", plenum_mat="ceramic", bolt_mat="brass",
    )
    # Flank conformal RAM hatches, boundary-layer louvers, intercooler heatsinks, bleed looms & rivet seams!
    for sy in (-1.0, 1.0):
        rot_y = (0.0, 0.0, 0.0 if sy < 0 else math.pi)
        t3.add_angled_louver_vent_grille(
            ad, center=(-0.44, sy * 0.45, 0.34), width=0.44, height=0.22, depth=0.042,
            blade_count=6, angle_deg=32.0, rot=rot_y,
            frame_mat="dark", blade_mat="frame", plenum_mat="ceramic", bolt_mat="brass",
        )
        t3.add_recessed_hex_bolt_plate(
            ad, center=(+0.02, sy * 0.495, 0.36), width=0.38, height=0.22, thick=0.014,
            cols=3, rows=2, bolt_r=0.007, rot=(sy * -math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="brass",
        )
        t3.add_cooling_fin_heatsink_block(
            ad, center=(+0.44, sy * 0.485, 0.14), width=0.36, depth=0.056, height=0.14,
            fin_count=10, rot=rot_y, fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        )
        t3.add_rivet_seam_strip(
            ad, p0=(+0.88, sy * 0.38, 0.72), p1=(-0.34, sy * 0.34, 0.65),
            width=0.038, thick=0.007, pitch=0.12, rivet_r=0.004, up=(0.0, 0.0, 1.0),
            strip_mat="frame", rivet_mat="brass",
        )
        t3.add_braided_hose_loom(
            ad,
            p0=(+0.52, sy * 0.46, 0.14),
            p1=(+0.10, sy * 0.49, 0.16),
            p2=(-0.30, sy * 0.45, 0.16),
            p3=(-0.72, sy * 0.38, 0.12),
            radius=0.013, strands=2, segs=14, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
    b.box((+0.02, +0.52, 0.52), (1.28, 0.020, 0.046), "va_accent_cobalt", bucket="fine")
    b.box((+0.02, +0.525, 0.46), (1.28, 0.016, 0.014), "va_accent_gold", bucket="fine")
    b.stencil_quad((+0.38, +0.535, 0.28), 0.54, 0.16, region="danger_intake", facing="+Y")
    b.stencil_quad((+0.38, -0.535, 0.28), 0.54, 0.16, region="danger_intake", facing="-Y")


def build_va_ext_lerx_chine_strake(b: VardaKitBuilder) -> None:
    """27. Knife-edge LERX blended fuselage chine fairing w/ Tier-3 conformal RAM bays, flush louvers & seam rivets."""
    ad = _va_ad(b)
    # Strictly inside Z in [0.00, 0.276]!
    lerx_4 = [
        [(+1.30, +0.46, 0.00), (+1.30, +0.18, 0.03), (+1.30, +0.32, 0.09), (+1.30, +0.46, 0.11)],
        [(+0.72, +0.48, 0.00), (+0.72, -0.14, 0.04), (+0.72, +0.14, 0.17), (+0.72, +0.48, 0.21)],
        [( 0.00, +0.52, 0.00), ( 0.00, -0.46, 0.04), ( 0.00, -0.04, 0.23), ( 0.00, +0.52, 0.27)],
        [(-0.82, +0.54, 0.00), (-0.82, -0.60, 0.03), (-0.82, -0.10, 0.24), (-0.82, +0.54, 0.27)],
        [(-1.30, +0.52, 0.00), (-1.30, -0.56, 0.02), (-1.30, -0.08, 0.16), (-1.30, +0.52, 0.20)],
    ]
    b.loft_sections(lerx_4, mat="va_hull_stealth_carbon", bucket="heavy")

    b.beam((+1.30, +0.18, 0.035), (+0.72, -0.14, 0.045), 0.046, 0.036, "va_hull_titanium_silver", bucket="mech")
    b.beam((+0.72, -0.14, 0.045), ( 0.00, -0.46, 0.045), 0.052, 0.040, "va_hull_titanium_silver", bucket="mech")
    b.beam(( 0.00, -0.46, 0.045), (-0.82, -0.60, 0.035), 0.052, 0.040, "va_hull_titanium_silver", bucket="mech")

    b.chamfer_box((-0.34, +0.16, 0.242), (1.16, 0.44, 0.034), cut=0.045, mat="va_hull_obsidian_slate", bucket="plate")
    b.sawtooth_edge((-0.34, -0.06, 0.246), 0.92, tooth_w=0.16, tooth_d=0.055, thick=0.016, mat="va_hull_titanium_silver", rot=(0.0, 0.0, math.pi))
    b.beam((+0.88, +0.26, 0.185), (-1.12, +0.02, 0.256), 0.036, 0.014, "va_accent_gold", bucket="fine")
    b.beam((+0.88, +0.34, 0.195), (-1.12, +0.12, 0.260), 0.064, 0.014, "va_accent_cobalt", bucket="fine")

    # Tier-3 flush boundary-layer suction louver + 3 conformal RAM fastener bays + hinges, latches, D-rings & rivet seams!
    t3.add_angled_louver_vent_grille(
        ad, center=(+0.26, +0.28, 0.248), width=0.46, height=0.20, depth=0.030,
        blade_count=7, angle_deg=34.0, rot=(-math.pi * 0.5, 0.0, 0.0),
        frame_mat="dark", blade_mat="frame", plenum_mat="ceramic", bolt_mat="brass",
    )
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.48, +0.20, 0.244), width=0.58, height=0.30, thick=0.014,
        cols=4, rows=2, bolt_r=0.007, plate_mat="gunmetal", bolt_mat="brass",
    )
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.10, -0.14, 0.212), width=0.42, height=0.22, thick=0.014,
        cols=3, rows=2, bolt_r=0.0065, plate_mat="hull", bolt_mat="brass",
    )
    t3.add_recessed_hex_bolt_plate(
        ad, center=(+0.52, +0.30, 0.192), width=0.36, height=0.20, thick=0.012,
        cols=3, rows=2, bolt_r=0.006, plate_mat="gunmetal", bolt_mat="brass",
    )
    for hx in (-0.66, -0.30):
        t3.add_hinge_knuckle_pin(
            ad, center=(hx, +0.36, 0.250), length=0.14, leaf_w=0.034, leaf_t=0.007,
            knuckle_r=0.008, knuckles=5, rot=(math.pi * 0.5, 0.0, math.pi * 0.5),
            mat="gunmetal", pin_mat="chrome",
        )
    t3.add_compression_latch_handle(
        ad, center=(-0.48, +0.06, 0.246), width=0.10, height=0.12, depth=0.018,
        rot=(math.pi * 0.5, 0.0, 0.0), housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )
    for dx in (-0.96, +0.02):
        t3.add_tie_down_d_ring_recess(
            ad, center=(dx, +0.38, 0.244), size=0.16, depth=0.030, ring_r=0.042,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
        )
    t3.add_rivet_seam_strip(
        ad, p0=(+0.78, +0.44, 0.198), p1=(-1.04, +0.46, 0.256),
        width=0.040, thick=0.006, pitch=0.10, rivet_r=0.0045, up=(0.0, 0.0, 1.0),
        strip_mat="frame", rivet_mat="brass",
    )
    t3.add_rivet_seam_strip(
        ad, p0=(+0.64, +0.08, 0.155), p1=(-0.82, -0.14, 0.226),
        width=0.038, thick=0.006, pitch=0.10, rivet_r=0.0045, up=(0.0, 0.0, 1.0),
        strip_mat="gunmetal", rivet_mat="chrome",
    )
    b.stencil_quad((-0.54, +0.22, 0.266), 0.54, 0.14, region="no_step", facing="+Z")
    b.stencil_quad((+0.26, +0.14, 0.236), 0.48, 0.12, region="squadron_stripe", facing="+Z")


def build_va_ext_swept_wingtip_rcs(b: VardaKitBuilder) -> None:
    """28. Razor-thin swept stealth wingtip w/ Tier-3 conformal RAM hatches, RCS propellant looms, IR vents & seams."""
    ad = _va_ad(b)
    # Strictly inside Z in [0.00, 0.224]!
    wing_secs = [
        [(+0.88, -0.46, 0.06), (+0.12, -0.46, 0.16), (-0.86, -0.46, 0.07), (+0.12, -0.46, 0.00)],
        [(+0.44,  0.02, 0.06), (-0.08,  0.02, 0.13), (-0.82,  0.02, 0.06), (-0.08,  0.02, 0.01)],
        [(+0.02,  0.42, 0.07), (-0.30,  0.42, 0.12), (-0.78,  0.42, 0.07), (-0.30,  0.42, 0.03)],
        [(-0.20,  0.52, 0.19), (-0.42,  0.52, 0.22), (-0.74,  0.52, 0.17), (-0.42,  0.52, 0.15)],
    ]
    b.loft_sections(wing_secs, mat="va_hull_stealth_carbon", bucket="heavy")

    b.beam((+0.88, -0.46, 0.065), (+0.02, +0.42, 0.075), 0.044, 0.036, "va_hull_titanium_silver", bucket="mech")
    b.beam((+0.02, +0.42, 0.075), (-0.20, +0.52, 0.19), 0.036, 0.032, "va_hull_titanium_silver", bucket="mech")
    b.chamfer_box((-0.44, -0.14, 0.105), (0.48, 0.56, 0.028), cut=0.030, mat="va_hull_obsidian_slate", bucket="plate")
    b.beam((+0.34, -0.36, 0.142), (-0.24, +0.36, 0.118), 0.064, 0.014, "va_accent_gold", bucket="fine")
    b.beam((+0.24, -0.38, 0.144), (-0.34, +0.34, 0.118), 0.036, 0.012, "va_accent_cobalt", bucket="fine")

    # Tier-3 Conformal flush actuator access plates, IR bleed louvers, compression latch & sawtooth rivet seams!
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.44, -0.14, 0.114), width=0.40, height=0.44, thick=0.012,
        cols=3, rows=3, bolt_r=0.0065, plate_mat="gunmetal", bolt_mat="brass",
    )
    t3.add_recessed_hex_bolt_plate(
        ad, center=(+0.14, -0.26, 0.132), width=0.34, height=0.22, thick=0.012,
        cols=3, rows=2, bolt_r=0.006, plate_mat="hull", bolt_mat="brass",
    )
    t3.add_angled_louver_vent_grille(
        ad, center=(-0.54, +0.22, 0.098), width=0.28, height=0.20, depth=0.026,
        blade_count=6, angle_deg=32.0, rot=(-math.pi * 0.5, 0.0, 0.0),
        frame_mat="dark", blade_mat="frame", plenum_mat="ceramic", bolt_mat="brass",
    )
    t3.add_compression_latch_handle(
        ad, center=(-0.22, -0.26, 0.122), width=0.095, height=0.11, depth=0.018,
        rot=(math.pi * 0.5, 0.0, 0.0), housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )
    t3.add_rivet_seam_strip(
        ad, p0=(+0.70, -0.38, 0.098), p1=(-0.02, +0.36, 0.096),
        width=0.034, thick=0.006, pitch=0.095, rivet_r=0.004, up=(0.0, 0.0, 1.0),
        strip_mat="frame", rivet_mat="brass",
    )
    t3.add_rivet_seam_strip(
        ad, p0=(-0.24, -0.42, 0.116), p1=(-0.64, +0.36, 0.092),
        width=0.034, thick=0.006, pitch=0.095, rivet_r=0.004, up=(0.0, 0.0, 1.0),
        strip_mat="gunmetal", rivet_mat="chrome",
    )

    # INTEGRATED RECESSED MULTI-AXIS MICRO-RCS THRUSTER POCKETS + braided vernier propellant looms!
    rcs_nozzle = [(0.014, 0.0), (0.026, 0.028), (0.036, 0.068), (0.028, 0.068), (0.018, 0.022)]
    for rx, ry, rz, rrot in (
        (-0.10, +0.08, 0.10, (0.0, 0.0, 0.0)),
        (-0.24, +0.26, 0.10, (0.0, -0.35, 0.0)),
        (-0.34, +0.44, 0.10, (-math.pi * 0.45, 0.0, 0.0)),
    ):
        b.chamfer_box((rx, ry, rz), (0.14, 0.12, 0.042), cut=0.022, mat="va_armor_ram_dark", bucket="fine", rot=rrot)
        b.lathe(rcs_nozzle, center=(rx, ry, rz - 0.01), segs=18, mat="va_titanium_heatblued", bucket="smooth", rot=rrot, closed=True)
        b.push_tr((rx, ry, rz), rrot)
        b.cylinder((0.0, 0.0, 0.015), 0.016, 0.014, "va_emi_ice_cyan", segs=14, bucket="raw")
        b.pop_xform()
    # Braided micro-propellant feed loom snaking from wing root to RCS thruster pockets
    t3.add_braided_hose_loom(
        ad,
        p0=(+0.02, -0.40, 0.11),
        p1=(-0.06, -0.14, 0.11),
        p2=(-0.18, +0.12, 0.105),
        p3=(-0.26, +0.34, 0.105),
        radius=0.009, strands=2, segs=16, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="copper", clamp_mat="chrome", accent_mat="brass",
    )

    # Recessed aerodynamic navigation strobe fairing + opaque emitter optic!
    b.chamfer_box((-0.18, +0.46, 0.11), (0.28, 0.06, 0.055), cut=0.014, mat="va_hull_obsidian_slate", bucket="mech", rot=(0.45, 0.0, 0.0))
    b.box((-0.08, +0.48, 0.115), (0.12, 0.028, 0.030), "va_emi_hud_green", bucket="raw", rot=(0.45, 0.0, 0.0))
    b.box((-0.26, +0.48, 0.125), (0.10, 0.026, 0.028), "va_emi_white", bucket="raw", rot=(0.45, 0.0, 0.0))
    b.box((-0.56, +0.46, 0.130), (0.08, 0.024, 0.024), "va_emi_red", bucket="raw", rot=(0.45, 0.0, 0.0))
    t3.add_holo_projector_emitter_lens(
        ad, center=(-0.02, +0.42, 0.10), radius=0.028, height=0.036,
        rot=(0.0, math.pi * 0.5, 0.0),
        housing_mat="dark", baffle_mat="ceramic", ring_mat="chrome", emitter_mat="emi_warm",
    )
    for wy in (-0.18, +0.18):
        b.tube((-0.80, wy, 0.065), (-1.02, wy, 0.065), 0.005, "va_chrome_rod", segs=8, r1=0.002)
    b.stencil_quad((-0.24, -0.20, 0.145), 0.44, 0.11, region="no_step", facing="+Z")


def build_va_ext_internal_weapon_bay(b: VardaKitBuilder) -> None:
    """29. Recessed ventral stealth ordnance bay w/ serrated doors, 4 OPAQUE AIM-90 missiles (ZERO glass!) & Tier-3 rams."""
    ad = _va_ad(b)
    b.chamfer_box((0.0, 0.0, 0.05), (2.46, 1.12, 0.10), cut=0.06, mat="va_int_frame_carbon", bucket="heavy")
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 1.18, 0.0, 0.18), (0.10, 1.12, 0.26), cut=0.03, mat="va_hull_stealth_carbon", bucket="heavy")
    for sy in (-1.0, 1.0):
        b.chamfer_box((0.0, sy * 0.52, 0.18), (2.36, 0.08, 0.26), cut=0.024, mat="va_hull_stealth_carbon", bucket="heavy")
        b.sawtooth_edge((0.0, sy * 0.56, 0.30), 2.16, tooth_w=0.18, tooth_d=0.055, thick=0.018,
                        mat="va_hull_titanium_silver", rot=(0.0, 0.0, 0.0 if sy > 0 else math.pi))

    for rx in (-0.82, -0.28, +0.28, +0.82):
        b.box((rx, 0.0, 0.11), (0.048, 0.96, 0.065), "va_hull_obsidian_slate", bucket="mech")
    for sy in (-0.45, +0.45):
        b.box((0.0, sy, 0.25), (2.06, 0.016, 0.016), "va_emi_gold", bucket="raw")
        # Braided ordnance-bus umbilical loom lining bay sidewalls
        t3.add_braided_hose_loom(
            ad,
            p0=(-1.04, sy * 0.96, 0.16),
            p1=(-0.36, sy * 0.98, 0.19),
            p2=(+0.36, sy * 0.98, 0.19),
            p3=(+1.04, sy * 0.96, 0.16),
            radius=0.014, strands=2, segs=16, ring_segs=8, n_clamps=3,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
    # Forward & aft bulkhead stores-management junction box + bolted service plate
    t3.add_cable_gland_junction_box(
        ad, center=(-1.10, 0.0, 0.18), width=0.28, height=0.16, depth=0.072,
        glands_bottom=0, glands_side=2, rot=(0.0, 0.0, math.pi * 0.5),
        box_mat="gunmetal", lid_mat="frame", gland_mat="brass", led_mat="emi_cyan",
    )
    t3.add_recessed_hex_bolt_plate(
        ad, center=(+1.10, 0.0, 0.18), width=0.38, height=0.16, thick=0.016,
        cols=3, rows=2, bolt_r=0.007, rot=(0.0, -math.pi * 0.5, 0.0),
        plate_mat="gunmetal", bolt_mat="brass",
    )

    # CENTRAL MACHINED ROTARY ORDNANCE EJECTOR RACK + 4 OPAQUE AIM-90 STEALTH MISSILES (ZERO glass!)
    b.cylinder((0.0, 0.0, 0.28), 0.066, 2.04, "va_hull_titanium_silver", segs=22, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    for rx in (-0.64, 0.0, +0.64):
        b.ring((rx, 0.0, 0.28), 0.115, 0.066, 0.065, "va_hull_obsidian_slate", segs=20, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((rx, 0.0, 0.28), 0.120, 0.110, 0.020, "va_accent_gold", segs=20, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    missile_slots = [
        (-0.32, 0.29),
        (-0.12, 0.44),
        (+0.12, 0.44),
        (+0.32, 0.29),
    ]
    for my, mz in missile_slots:
        _va_stealth_missile_opaque(b, ad, (0.04, my, mz), length=1.96, radius=0.066)
        for sx in (-0.46, +0.46):
            b.beam((sx, 0.0, 0.28), (sx, my, mz), 0.030, 0.026, "va_titanium_bare", bucket="mech")
            b.box((sx, my, mz - 0.068), (0.08, 0.05, 0.024), "va_accent_gold", bucket="fine")
            b.box((sx + 0.06, my, mz + 0.068), (0.026, 0.018, 0.014), "va_emi_red", bucket="raw")

    # TWIN SERRATED STEALTH FOLDING BAY DOORS + Tier-3 knuckle hinges & telescoping actuation pistons!
    for sy in (-1.0, 1.0):
        b.push_tr((0.0, sy * 0.56, 0.30), (sy * math.radians(-138.0), 0.0, 0.0))
        b.chamfer_box((0.0, -sy * 0.27, 0.020), (2.28, 0.52, 0.036), cut=0.028, mat="va_hull_stealth_carbon", bucket="plate")
        b.sawtooth_edge((0.0, -sy * 0.53, 0.020), 2.12, tooth_w=0.22, tooth_d=0.062, thick=0.028,
                        mat="va_hull_titanium_silver", rot=(0.0, 0.0, math.pi if sy > 0 else 0.0))
        for rx in (-0.84, -0.42, 0.0, +0.42, +0.84):
            b.box((rx, -sy * 0.26, -0.008), (0.034, 0.44, 0.020), "va_hull_titanium_silver", bucket="fine")
        b.box((0.0, -sy * 0.26, -0.008), (2.10, 0.032, 0.020), "va_hull_titanium_silver", bucket="fine")
        b.stencil_quad((0.0, -sy * 0.26, -0.020), 0.72, 0.18, region="weapon_bay", facing="-Z")
        b.stencil_quad((0.0, -sy * 0.26, +0.042), 0.72, 0.18, region="varda_badge", facing="+Z")
        b.box((0.0, -sy * 0.14, +0.042), (1.96, 0.034, 0.010), "va_accent_gold", bucket="fine")
        b.pop_xform()
        for hx in (-0.62, +0.62):
            t3.add_hinge_knuckle_pin(
                ad, center=(hx, sy * 0.55, 0.295), length=0.22, leaf_w=0.044, leaf_t=0.009,
                knuckle_r=0.012, knuckles=5, rot=(math.pi * 0.5, 0.0, math.pi * 0.5),
                mat="gunmetal", pin_mat="chrome",
            )
        for hx in (-0.96, +0.96):
            t3.add_telescoping_hydraulic_piston(
                ad, p0=(hx, sy * 0.44, 0.12), p1=(hx, sy * 0.74, 0.44),
                barrel_r=0.018, extend_frac=0.45, stages=2,
                barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome", seal_mat="rubber",
            )


def build_va_ext_recessed_plasma_cannon(b: VardaKitBuilder) -> None:
    """30. Low-observable twin-barrel rapid plasma/autocannon pod w/ Tier-3 recoil rams, fin sinks, louvers & loom."""
    ad = _va_ad(b)
    cz = 0.22
    cowl_secs = [
        [(-1.08, -0.16, 0.04), (-1.08, +0.16, 0.04), (-1.08, +0.24, cz), (-1.08, +0.14, 0.36), (-1.08, -0.14, 0.36), (-1.08, -0.24, cz)],
        [(-0.34, -0.22, 0.02), (-0.34, +0.22, 0.02), (-0.34, +0.29, cz), (-0.34, +0.18, 0.39), (-0.34, -0.18, 0.39), (-0.34, -0.29, cz)],
        [(+0.38, -0.18, 0.05), (+0.38, +0.18, 0.05), (+0.38, +0.24, cz), (+0.38, +0.14, 0.34), (+0.38, -0.14, 0.34), (+0.38, -0.24, cz)],
        [(+0.78, -0.14, 0.09), (+0.78, +0.14, 0.09), (+0.78, +0.18, cz), (+0.78, +0.11, 0.30), (+0.78, -0.11, 0.30), (+0.78, -0.18, cz)],
    ]
    b.loft_sections(cowl_secs, mat="va_hull_stealth_carbon", bucket="heavy")

    # Recessed skeleton cooling ribs + conformal breech bolt hatch + compression latch!
    b.chamfer_box((-0.42, 0.0, 0.38), (0.86, 0.24, 0.040), cut=0.028, mat="va_hull_obsidian_slate", bucket="plate")
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.44, 0.0, 0.390), width=0.52, height=0.18, thick=0.012,
        cols=4, rows=2, bolt_r=0.006, plate_mat="gunmetal", bolt_mat="brass",
    )
    t3.add_compression_latch_handle(
        ad, center=(-0.10, 0.0, 0.388), width=0.085, height=0.10, depth=0.016,
        rot=(math.pi * 0.5, 0.0, math.pi * 0.5), housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )
    b.box((+0.26, 0.0, 0.355), (0.48, 0.16, 0.036), "va_armor_ram_dark", bucket="mech")
    for rx in (+0.08, +0.18, +0.28, +0.38, +0.48):
        b.box((rx, 0.0, 0.368), (0.026, 0.22, 0.036), "va_hull_titanium_silver", bucket="fine")
    b.sawtooth_edge((+0.02, 0.0, 0.392), 0.22, tooth_w=0.075, tooth_d=0.042, thick=0.016, mat="va_hull_titanium_silver", rot=(0.0, 0.0, -math.pi * 0.5))

    # Asymmetric starboard capacitor magazine drum + flanged manifold elbow + port braided plasma feed loom!
    b.cylinder((-0.36, +0.29, 0.16), 0.082, 0.54, "va_hull_obsidian_slate", segs=20, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    for cx in (-0.54, -0.36, -0.18):
        b.ring((cx, +0.29, 0.16), 0.092, 0.080, 0.028, "va_titanium_bare", segs=18, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    b.box((-0.36, +0.372, 0.16), (0.44, 0.012, 0.022), "va_emi_ice_cyan", bucket="raw")
    t3.add_flanged_pipe_elbow_manifold(
        ad, center=(-0.06, +0.24, 0.16), pipe_r=0.024, bend_r=0.068, angle_deg=90.0,
        bolt_count=6, rot=(math.pi * 0.5, 0.0, 0.0),
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_braided_hose_loom(
        ad,
        p0=(-0.78, -0.22, 0.18),
        p1=(-0.42, -0.31, 0.15),
        p2=(-0.08, -0.29, 0.16),
        p3=(+0.26, -0.21, 0.20),
        radius=0.015, strands=2, segs=16, ring_segs=8, n_clamps=2,
        hose_mat="accent", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )

    for sy in (-1.0, 1.0):
        rot_y = (0.0, 0.0, 0.0 if sy < 0 else math.pi)
        b.box((-0.24, sy * 0.278, cz + 0.06), (0.86, 0.016, 0.034), "va_accent_cobalt", bucket="fine")
        t3.add_angled_louver_vent_grille(
            ad, center=(+0.14, sy * 0.232, cz + 0.04), width=0.42, height=0.11, depth=0.032,
            blade_count=5, angle_deg=32.0, rot=rot_y,
            frame_mat="dark", blade_mat="frame", plenum_mat="ceramic", bolt_mat="brass",
        )
        t3.add_cooling_fin_heatsink_block(
            ad, center=(+0.52, sy * 0.182, cz), width=0.32, depth=0.046, height=0.12,
            fin_count=10, rot=rot_y, fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        )
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(-0.92, sy * 0.22, cz - 0.07), p1=(-0.14, sy * 0.24, cz - 0.07),
            barrel_r=0.018, extend_frac=0.45, stages=2,
            barrel_mat="gunmetal", collar_mat="brass", rod_mat="chrome", seal_mat="rubber",
        )
        t3.add_rivet_seam_strip(
            ad, p0=(-0.88, sy * 0.14, cz + 0.145), p1=(+0.44, sy * 0.12, cz + 0.115),
            width=0.030, thick=0.005, pitch=0.12, rivet_r=0.004, up=(0.0, 0.0, 1.0),
            strip_mat="frame", rivet_mat="brass",
        )

    for sy in (-0.072, +0.072):
        b.cylinder((+0.68, sy, cz), 0.036, 0.96, "va_hull_obsidian_slate", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((+0.92, sy, cz), 0.029, 0.58, "va_titanium_heatblued", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        for bx in (0.68, 0.80, 0.92, 1.04):
            b.ring((bx, sy, cz), 0.048, 0.035, 0.034, "va_titanium_bare", segs=18, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        b.chamfer_box((+1.18, sy, cz), (0.16, 0.078, 0.078), cut=0.018, mat="va_hull_stealth_carbon", bucket="mech", axis="X")
        b.cylinder((+1.26, sy, cz), 0.024, 0.032, "va_armor_ram_dark", segs=16, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))

    b.box((+0.66, 0.0, cz), (0.86, 0.020, 0.022), "va_emi_ice_cyan", bucket="raw")
    b.box((+0.66, 0.0, cz + 0.038), (0.76, 0.024, 0.016), "va_gold_busbar", bucket="fine")
    b.box((+0.66, 0.0, cz - 0.038), (0.76, 0.024, 0.016), "va_emi_cobalt", bucket="raw")


def build_va_ext_chin_eoir_sensor_pod(b: VardaKitBuilder) -> None:
    """31. Asymmetric multi-aperture stealth EO/IR chin pod w/ 100% OPAQUE baffled optics (ZERO glass!), louvers & sinks."""
    ad = _va_ad(b)
    base_secs = [
        [(-0.68, -0.14, 0.00), (-0.68, +0.14, 0.00), (-0.68, +0.10, 0.14), (-0.68, -0.10, 0.14)],
        [(-0.20, -0.34, 0.00), (-0.20, +0.34, 0.00), (-0.20, +0.26, 0.42), (-0.20, -0.26, 0.42)],
        [(+0.14, -0.28, 0.02), (+0.14, +0.28, 0.02), (+0.14, +0.20, 0.40), (+0.14, -0.20, 0.40)],
    ]
    b.loft_sections(base_secs, mat="va_hull_stealth_carbon", bucket="heavy")
    b.chamfer_box((-0.24, 0.0, 0.43), (0.64, 0.22, 0.055), cut=0.026, mat="va_hull_obsidian_slate", bucket="mech")
    b.sawtooth_edge((-0.56, 0.0, 0.14), 0.36, tooth_w=0.09, tooth_d=0.045, thick=0.018, mat="va_hull_titanium_silver", rot=(0.0, 0.0, math.pi * 0.5))

    # Tier-3 Conformal dorsal/flank RAM access plates, cryo heatsink, braided sensor looms, rivet seams & avionics box!
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.24, 0.0, 0.444), width=0.46, height=0.16, thick=0.012,
        cols=3, rows=2, bolt_r=0.006, plate_mat="gunmetal", bolt_mat="brass",
    )
    t3.add_cable_gland_junction_box(
        ad, center=(-0.48, 0.0, 0.24), width=0.22, height=0.14, depth=0.068,
        glands_bottom=0, glands_side=2, rot=(0.0, 0.0, -math.pi * 0.5),
        box_mat="gunmetal", lid_mat="frame", gland_mat="brass", led_mat="emi_cyan",
    )
    for sy in (-1.0, 1.0):
        t3.add_rivet_seam_strip(
            ad, p0=(+0.10, sy * 0.22, 0.395), p1=(-0.46, sy * 0.18, 0.285),
            width=0.032, thick=0.006, pitch=0.095, rivet_r=0.004, up=(0.0, 0.0, 1.0),
            strip_mat="frame", rivet_mat="brass",
        )
        t3.add_braided_hose_loom(
            ad,
            p0=(-0.56, sy * 0.14, 0.12),
            p1=(-0.34, sy * 0.28, 0.10),
            p2=(-0.10, sy * 0.30, 0.12),
            p3=(+0.12, sy * 0.22, 0.14),
            radius=0.011, strands=2, segs=14, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="copper", clamp_mat="chrome", accent_mat="brass",
        )

    # ASYMMETRIC STARBOARD (+Y) LASER DESIGNATOR CHEEK BLISTER (100% opaque baffled laser lens!)
    b.chamfer_box((-0.02, +0.34, 0.20), (0.58, 0.14, 0.16), cut=0.032, mat="va_hull_obsidian_slate", bucket="plate")
    t3.add_holo_projector_emitter_lens(
        ad, center=(+0.25, +0.34, 0.20), radius=0.048, height=0.055,
        rot=(0.0, math.pi * 0.5, 0.0),
        housing_mat="frame", baffle_mat="ceramic", ring_mat="brass", emitter_mat="emi_red",
    )
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.06, +0.405, 0.20), width=0.32, height=0.11, thick=0.012,
        cols=3, rows=2, bolt_r=0.0055, rot=(-math.pi * 0.5, 0.0, 0.0),
        plate_mat="gunmetal", bolt_mat="brass",
    )

    # PORT (-Y): RAM-AIR CRYOGENIC COOLING SCOOP + Tier-3 louvers & heatsink!
    scoop_secs = [
        [(+0.16, -0.30, 0.10), (+0.16, -0.44, 0.12), (+0.16, -0.42, 0.26), (+0.16, -0.28, 0.28)],
        [(-0.44, -0.22, 0.08), (-0.44, -0.34, 0.10), (-0.44, -0.32, 0.22), (-0.44, -0.20, 0.24)],
    ]
    b.loft_sections(scoop_secs, mat="va_hull_obsidian_slate", bucket="mech", cap_start=False)
    b.box((+0.14, -0.36, 0.19), (0.06, 0.11, 0.11), "va_armor_ram_dark", bucket="fine")
    t3.add_angled_louver_vent_grille(
        ad, center=(-0.24, -0.365, 0.18), width=0.28, height=0.11, depth=0.032,
        blade_count=5, angle_deg=32.0, frame_mat="dark", blade_mat="frame", plenum_mat="ceramic", bolt_mat="brass",
    )
    t3.add_cooling_fin_heatsink_block(
        ad, center=(-0.10, -0.28, 0.30), width=0.34, depth=0.048, height=0.10,
        fin_count=10, fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
    )

    # DIAMOND-FACETED MULTI-APERTURE STEALTH OPTICAL PRISM CAGE — 100% OPAQUE NANITE-SAFE (ZERO glass!)
    prism_base = [(+0.14, -0.24, 0.10), (+0.14, +0.24, 0.10), (+0.14, +0.17, 0.38), (+0.14, -0.17, 0.38)]
    prism_mid  = [(+0.46, -0.14, 0.14), (+0.46, +0.14, 0.14), (+0.46, +0.10, 0.32), (+0.46, -0.10, 0.32)]
    prism_tip  = [(+0.62, -0.02, 0.19), (+0.62, +0.02, 0.19), (+0.62, +0.02, 0.25), (+0.62, -0.02, 0.25)]
    # Armored matte RAM-carbon dorsal & ventral stealth aperture baffles framing open machined optical turret!
    b.loft_sections(
        [[prism_base[2], prism_base[3], prism_mid[3], prism_mid[2]]],
        mat="va_hull_stealth_carbon", bucket="plate",
    ) if False else None
    for i in range(4):
        j = (i + 1) % 4
        b.beam(prism_base[i], prism_mid[i], 0.022, 0.022, "va_hull_titanium_silver", bucket="fine")
        b.beam(prism_mid[i], prism_tip[i], 0.018, 0.018, "va_hull_titanium_silver", bucket="fine")
        b.beam(prism_mid[i], prism_mid[j], 0.018, 0.018, "va_hull_titanium_silver", bucket="fine")
        b.beam(prism_base[i], prism_base[j], 0.026, 0.026, "va_hull_stealth_carbon", bucket="mech")
    # Opaque chiseled optical nose tip cap
    b.chamfer_box((+0.55, 0.0, 0.22), (0.14, 0.10, 0.10), cut=0.032, mat="va_armor_ram_dark", bucket="mech", axis="X")

    # INTERNAL MULTI-SPECTRUM OPTICAL GIMBAL TURRET w/ Tier-3 opaque baffled emitter lenses!
    b.sphere((+0.25, 0.0, 0.24), 0.135, "va_hull_stealth_carbon", u_segs=24, v_segs=16)
    t3.add_holo_projector_emitter_lens(
        ad, center=(+0.34, 0.0, 0.24), radius=0.095, height=0.088,
        rot=(0.0, math.pi * 0.5, 0.0),
        housing_mat="dark", baffle_mat="ceramic", ring_mat="brass", emitter_mat="emi_cyan",
    )
    t3.add_holo_projector_emitter_lens(
        ad, center=(+0.33, -0.092, 0.20), radius=0.038, height=0.052,
        rot=(0.0, math.pi * 0.5, 0.0),
        housing_mat="gunmetal", baffle_mat="ceramic", ring_mat="chrome", emitter_mat="emi_green",
    )

    b.tube((+0.02, -0.34, 0.12), (+0.56, -0.36, 0.12), 0.009, "va_chrome_rod", segs=10, r1=0.003)
    b.box((-0.24, +0.34, 0.285), (0.42, 0.020, 0.018), "va_accent_cobalt", bucket="fine")


def build_va_ext_stealth_landing_gear(b: VardaKitBuilder) -> None:
    """32. Sleek folding stealth tri-gear strut w/ twin tires, Tier-3 telescoping drag ram, braided looms, hinges & lights."""
    ad = _va_ad(b)
    axle_z = 0.21
    for sx in (-0.19, +0.19):
        b.aircraft_tire((sx, 0.0, axle_z), outer_r=0.21, width=0.135, rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((0.0, 0.0, axle_z), 0.038, 0.50, "va_chrome_rod", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.chamfer_box((0.0, 0.0, 0.36), (0.24, 0.14, 0.16), cut=0.028, mat="va_hull_titanium_silver", bucket="heavy")
    for sx in (-0.095, +0.095):
        b.beam((sx, 0.0, axle_z), (sx, 0.0, 0.36), 0.048, 0.088, "va_hull_titanium_silver", bucket="mech")

    b.cylinder((0.0, 0.0, 0.64), 0.058, 0.54, "va_chrome_rod", segs=22, bucket="smooth")
    b.cylinder((0.0, 0.0, 1.12), 0.092, 0.64, "va_hull_stealth_carbon", segs=22, bucket="heavy")
    b.ring((0.0, 0.0, 0.82), 0.108, 0.064, 0.070, "va_accent_gold", segs=22, bucket="mech")
    b.ring((0.0, 0.0, 1.24), 0.104, 0.090, 0.045, "va_hull_titanium_silver", segs=22, bucket="fine")
    t3.add_machined_anchor_flange(
        ad, center=(0.0, 0.0, 1.34), outer_r=0.135, inner_r=0.088, height=0.055,
        bolt_count=8, gusset_count=4, rot=(math.pi, 0.0, 0.0),
        mat="gunmetal", gasket_mat="dark", bolt_mat="brass",
    )

    b.beam((0.0, -0.08, 0.86), (0.0, -0.27, 0.64), 0.054, 0.034, "va_hull_titanium_silver", bucket="mech")
    b.beam((0.0, -0.27, 0.64), (0.0, -0.08, 0.42), 0.054, 0.034, "va_hull_titanium_silver", bucket="mech")
    b.cylinder((0.0, -0.27, 0.64), 0.026, 0.095, "va_chrome_rod", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))

    b.chamfer_box((0.0, 0.0, 1.44), (0.40, 0.36, 0.16), cut=0.035, mat="va_int_frame_carbon", bucket="heavy")
    b.cylinder((0.0, 0.0, 1.44), 0.046, 0.48, "va_chrome_rod", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    t3.add_telescoping_hydraulic_piston(
        ad, p0=(0.0, 0.38, 1.42), p1=(0.0, 0.08, 0.82), barrel_r=0.034, extend_frac=0.45, stages=2,
        barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome", seal_mat="rubber",
    )
    b.chamfer_box((0.0, 0.38, 1.44), (0.20, 0.20, 0.14), cut=0.026, mat="va_hull_obsidian_slate", bucket="mech")
    for sx in (-1.0, 1.0):
        t3.add_braided_hose_loom(
            ad,
            p0=(sx * 0.09, 0.06, 1.34),
            p1=(sx * 0.16, 0.14, 0.96),
            p2=(sx * 0.14, 0.10, 0.56),
            p3=(sx * 0.11, 0.03, 0.26),
            radius=0.012, strands=2, segs=16, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
    # WOW telemetry junction box + opaque baffled LED taxi spotlights!
    t3.add_cable_gland_junction_box(
        ad, center=(0.0, 0.11, 1.12), width=0.14, height=0.16, depth=0.062,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi),
        box_mat="gunmetal", lid_mat="frame", gland_mat="brass", led_mat="emi_cyan",
    )
    b.chamfer_box((0.0, -0.12, 1.06), (0.22, 0.09, 0.095), cut=0.018, mat="va_hull_obsidian_slate", bucket="mech")
    for lx in (-0.056, +0.056):
        t3.add_holo_projector_emitter_lens(
            ad, center=(lx, -0.155, 1.06), radius=0.034, height=0.038,
            rot=(math.pi * 0.5, 0.0, 0.0),
            housing_mat="dark", baffle_mat="ceramic", ring_mat="chrome", emitter_mat="emi_warm",
        )

    # SERRATED SAWTOOTH STEALTH FOLDING GEAR-WELL DOOR + Tier-3 hinges, conformal access hatch & linkage!
    b.push_tr((+0.34, 0.06, 0.96), (0.0, math.radians(-10.0), 0.0))
    b.chamfer_box((0.0, 0.0, 0.0), (0.038, 0.56, 0.96), cut=0.022, mat="va_hull_stealth_carbon", bucket="plate", axis="X")
    b.sawtooth_edge((0.0, -0.28, 0.0), 0.88, tooth_w=0.18, tooth_d=0.055, thick=0.032, mat="va_hull_stealth_carbon",
                    rot=(0.0, math.pi * 0.5, -math.pi * 0.5))
    b.box((-0.024, 0.0, 0.0), (0.016, 0.44, 0.82), "va_hull_titanium_silver", bucket="fine")
    b.box((+0.022, 0.0, 0.14), (0.010, 0.46, 0.032), "va_accent_cobalt", bucket="fine")
    b.box((+0.022, 0.0, 0.08), (0.010, 0.46, 0.014), "va_accent_gold", bucket="fine")
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.024, 0.0, -0.12), width=0.34, height=0.40, thick=0.012,
        cols=2, rows=3, bolt_r=0.006, rot=(0.0, -math.pi * 0.5, 0.0),
        plate_mat="gunmetal", bolt_mat="brass",
    )
    for hz in (-0.28, +0.28):
        t3.add_hinge_knuckle_pin(
            ad, center=(-0.020, +0.26, hz), length=0.14, leaf_w=0.036, leaf_t=0.008,
            knuckle_r=0.009, knuckles=5, mat="gunmetal", pin_mat="chrome",
        )
    b.pop_xform()
    b.tube((+0.08, 0.06, 1.16), (+0.32, 0.06, 1.12), 0.014, "va_chrome_rod", segs=10)
    b.tube((+0.08, 0.06, 0.78), (+0.35, 0.06, 0.74), 0.014, "va_chrome_rod", segs=10)


def build_va_ext_serrated_radiator_louver(b: VardaKitBuilder) -> None:
    """33. Flush recessed stealth dorsal thermal louver bank w/ Tier-3 fin matrices, flanged manifolds, looms & seams."""
    ad = _va_ad(b)
    # Strictly inside Z in [0.00, 0.246]!
    outer = [(-0.96, -0.51), (+0.96, -0.51), (+0.96, +0.51), (-0.96, +0.51)]
    inner = [(-0.82, -0.38), (+0.82, -0.38), (+0.82, +0.38), (-0.82, +0.38)]
    b.hollow_frame_extrude(outer, inner, 0.18, axis="Z", center=(0.0, 0.0, 0.09), mat="va_hull_stealth_carbon", bucket="heavy")
    b.box((0.0, 0.0, 0.025), (1.84, 0.96, 0.05), "va_armor_ram_dark", bucket="heavy")

    b.sawtooth_edge((0.0, +0.51, 0.175), 1.76, tooth_w=0.22, tooth_d=0.055, thick=0.022, mat="va_hull_titanium_silver", rot=(0.0, 0.0, math.pi))
    b.sawtooth_edge((0.0, -0.51, 0.175), 1.76, tooth_w=0.22, tooth_d=0.055, thick=0.022, mat="va_hull_titanium_silver", rot=(0.0, 0.0, 0.0))

    b.box((0.0, 0.0, 0.064), (1.54, 0.52, 0.022), "va_emi_thermal_amber", bucket="raw")
    for my in (-0.31, +0.31):
        b.tube((-0.78, my, 0.095), (+0.78, my, 0.095), 0.024, "va_pipe_coolant_cyan", segs=14)
        b.box((0.0, my, 0.072), (1.50, 0.024, 0.014), "va_emi_ice_cyan", bucket="raw")

    # 3 Tier-3 dense internal heatsink fin matrices tucked cleanly inside the thermal bay!
    for hx in (-0.50, 0.0, +0.50):
        t3.add_cooling_fin_heatsink_block(
            ad, center=(hx, 0.0, 0.112), width=0.44, depth=0.078, height=0.58,
            fin_count=12, rot=(math.pi * 0.5, 0.0, 0.0),
            fin_mat="gunmetal", base_mat="ceramic", pipe_mat="copper", clamp_mat="chrome",
        )

    # Flanged cryo-coolant manifold elbows + braided jumper looms + flush perimeter RAM access hatches & rivet seams!
    for sx in (-1.0, 1.0):
        t3.add_flanged_pipe_elbow_manifold(
            ad, center=(sx * 0.72, -0.26, 0.095), pipe_r=0.024, bend_r=0.072, angle_deg=90.0,
            bolt_count=6, rot=(0.0, sx * math.pi * 0.5, 0.0),
            pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass",
        )
        t3.add_braided_hose_loom(
            ad,
            p0=(sx * 0.74, -0.26, 0.105),
            p1=(sx * 0.76, -0.08, 0.125),
            p2=(sx * 0.76, +0.08, 0.125),
            p3=(sx * 0.74, +0.26, 0.105),
            radius=0.013, strands=2, segs=12, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="copper", clamp_mat="chrome", accent_mat="brass",
        )
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx * 0.89, 0.0, 0.178), width=0.11, height=0.72, thick=0.012,
            cols=2, rows=4, bolt_r=0.006, plate_mat="gunmetal", bolt_mat="brass",
        )
    for sy in (-0.44, +0.44):
        t3.add_rivet_seam_strip(
            ad, p0=(-0.82, sy, 0.178), p1=(+0.82, sy, 0.178),
            width=0.044, thick=0.006, pitch=0.12, rivet_r=0.0045, up=(0.0, 0.0, 1.0),
            strip_mat="frame", rivet_mat="brass",
        )

    # 6 ARTICULATED SAWTOOTH CARBON-TITANIUM STEALTH LOUVER COVERS CRACKED OPEN 18 DEG!
    for i in range(6):
        lx = -0.66 + i * 0.264
        b.push_tr((lx, 0.0, 0.185), (0.0, math.radians(-18.0), 0.0))
        b.chamfer_box((0.0, 0.0, 0.0), (0.22, 0.74, 0.024), cut=0.012, mat="va_hull_stealth_carbon", bucket="plate")
        b.sawtooth_edge((+0.11, 0.0, 0.0), 0.68, tooth_w=0.17, tooth_d=0.044, thick=0.018, mat="va_hull_obsidian_slate", rot=(0.0, 0.0, -math.pi * 0.5))
        b.box((0.0, 0.0, 0.014), (0.032, 0.64, 0.008), "va_hull_titanium_silver", bucket="fine")
        b.pop_xform()

    b.box((0.0, -0.44, 0.184), (1.64, 0.024, 0.010), "va_accent_gold", bucket="fine")
    b.stencil_quad((0.0, +0.44, 0.184), 0.56, 0.095, region="danger_exhaust", facing="+Z")


def build_va_ext_stealth_armor_chevron(b: VardaKitBuilder) -> None:
    """34. Layered compound-chamfered RAM stealth hull armor tile w/ Tier-3 flush hatches, IR louvers, D-rings & seams."""
    ad = _va_ad(b)
    # Strictly inside Z in [0.00, 0.180]!
    b.chamfer_box((0.0, 0.0, 0.042), (2.20, 1.44, 0.084), cut=0.08, mat="va_armor_ram_dark", bucket="heavy")

    left_chev = [(-1.06, -0.66), (+0.12, -0.66), (+0.36, 0.0), (+0.12, +0.66), (-1.06, +0.66)]
    right_chev = [(+0.18, -0.66), (+1.06, -0.66), (+1.06, +0.66), (+0.18, +0.66), (+0.42, 0.0)]
    b.extrude_poly(left_chev, 0.056, axis="Z", center=(0.0, 0.0, 0.112), mat="va_hull_stealth_carbon", bucket="plate")
    b.extrude_poly(right_chev, 0.056, axis="Z", center=(0.0, 0.0, 0.112), mat="va_hull_obsidian_slate", bucket="plate")

    b.sawtooth_edge((-1.04, 0.0, 0.140), 1.16, tooth_w=0.19, tooth_d=0.065, thick=0.018, mat="va_hull_titanium_silver", rot=(0.0, 0.0, -math.pi * 0.5))
    b.chamfer_box((+0.64, +0.26, 0.152), (0.64, 0.52, 0.028), cut=0.05, mat="va_hull_titanium_silver", bucket="mech")

    b.beam((+0.02, -0.60, 0.145), (+0.24, 0.0, 0.145), 0.075, 0.014, "va_accent_cobalt", bucket="fine")
    b.beam((+0.24, 0.0, 0.145), (+0.02, +0.60, 0.145), 0.075, 0.014, "va_accent_cobalt", bucket="fine")
    b.beam((-0.07, -0.60, 0.145), (+0.15, 0.0, 0.145), 0.032, 0.014, "va_accent_gold", bucket="fine")
    b.beam((+0.15, 0.0, 0.145), (-0.07, +0.60, 0.145), 0.032, 0.014, "va_accent_gold", bucket="fine")

    # Conformal flush hex-bolted maintenance panel w/ knuckle hinges & flush compression paddle latches!
    b.chamfer_box((-0.52, +0.24, 0.132), (0.62, 0.48, 0.024), cut=0.06, mat="va_hull_obsidian_slate", bucket="mech")
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.52, +0.24, 0.138), width=0.52, height=0.38, thick=0.014,
        cols=4, rows=3, bolt_r=0.007, plate_mat="gunmetal", bolt_mat="brass",
    )
    for hx in (-0.66, -0.38):
        t3.add_hinge_knuckle_pin(
            ad, center=(hx, +0.44, 0.146), length=0.14, leaf_w=0.034, leaf_t=0.007,
            knuckle_r=0.008, knuckles=5, rot=(math.pi * 0.5, 0.0, math.pi * 0.5),
            mat="gunmetal", pin_mat="chrome",
        )
    for lx in (-0.68, -0.36):
        t3.add_compression_latch_handle(
            ad, center=(lx, +0.12, 0.140), width=0.10, height=0.12, depth=0.018,
            rot=(math.pi * 0.5, 0.0, 0.0), housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
        )

    # Flush IR bleed louver inset on right applique shield + 2 lower conformal RAM splice bays!
    t3.add_angled_louver_vent_grille(
        ad, center=(+0.64, +0.26, 0.160), width=0.40, height=0.28, depth=0.028,
        blade_count=7, angle_deg=30.0, rot=(-math.pi * 0.5, 0.0, 0.0),
        frame_mat="dark", blade_mat="frame", plenum_mat="ceramic", bolt_mat="brass",
    )
    for sx in (-0.52, +0.64):
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx, -0.46, 0.136), width=0.52, height=0.20, thick=0.012,
            cols=4, rows=2, bolt_r=0.0065, plate_mat="hull", bolt_mat="brass",
        )
    # 4 Flush ground-crew hoist D-ring pans + perimeter & chevron sawtooth rivet seam strips!
    for dx in (-0.90, +0.90):
        for dy in (-0.50, +0.50):
            t3.add_tie_down_d_ring_recess(
                ad, center=(dx, dy, 0.140), size=0.18, depth=0.032, ring_r=0.046,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )
    for sy in (-0.60, +0.60):
        t3.add_rivet_seam_strip(
            ad, p0=(-0.96, sy, 0.138), p1=(+0.96, sy, 0.138),
            width=0.042, thick=0.006, pitch=0.12, rivet_r=0.0045, up=(0.0, 0.0, 1.0),
            strip_mat="frame", rivet_mat="brass",
        )
    t3.add_rivet_seam_strip(
        ad, p0=(+0.16, -0.58, 0.138), p1=(+0.39, 0.0, 0.138),
        width=0.038, thick=0.006, pitch=0.095, rivet_r=0.0045, up=(0.0, 0.0, 1.0),
        strip_mat="gunmetal", rivet_mat="brass",
    )
    t3.add_rivet_seam_strip(
        ad, p0=(+0.39, 0.0, 0.138), p1=(+0.16, +0.58, 0.138),
        width=0.038, thick=0.006, pitch=0.095, rivet_r=0.0045, up=(0.0, 0.0, 1.0),
        strip_mat="gunmetal", rivet_mat="brass",
    )
    b.stencil_quad((-0.52, -0.26, 0.144), 0.58, 0.16, region="no_step", facing="+Z")
    b.stencil_quad((+0.64, -0.26, 0.144), 0.62, 0.17, region="varda_badge", facing="+Z")


def build_va_ext_cantilever_v_tail_fin(b: VardaKitBuilder) -> None:
    """35. Razor-swept canted V-tail stealth stabilizer w/ Tier-3 ruddervator rams, conformal hatches, vents & ECM pod."""
    ad = _va_ad(b)
    b.chamfer_box((-0.02, 0.0, 0.045), (2.28, 0.38, 0.090), cut=0.06, mat="va_int_frame_carbon", bucket="heavy")
    b.sawtooth_edge((0.0, +0.19, 0.085), 1.80, tooth_w=0.22, tooth_d=0.055, thick=0.018, mat="va_hull_titanium_silver", rot=(0.0, 0.0, 0.0))
    dorsal_strake = [
        [(+1.38, -0.04, 0.04), (+1.38, +0.04, 0.04), (+1.38, 0.0, 0.08)],
        [(+0.88, -0.14, 0.06), (+0.88, +0.14, 0.06), (+0.88, 0.0, 0.34)],
    ]
    b.loft_sections(dorsal_strake, mat="va_hull_obsidian_slate", bucket="plate")

    # Root Tier-3 mounting gussets, avionics bleed louver & hydraulic bus loom!
    for sy in (-1.0, 1.0):
        t3.add_gusset_bracket_rib(
            ad, center=(+0.20, sy * 0.08, 0.09), length=0.14, height=0.14, thick=0.018,
            flange_w=0.046, lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5 if sy > 0 else -math.pi * 0.5),
            mat="gunmetal", flange_mat="dark", bolt_mat="brass",
        )
        t3.add_recessed_hex_bolt_plate(
            ad, center=(-0.44, sy * 0.14, 0.088), width=0.58, height=0.11, thick=0.012,
            cols=4, rows=2, bolt_r=0.006, plate_mat="gunmetal", bolt_mat="brass",
        )
    t3.add_angled_louver_vent_grille(
        ad, center=(+0.56, -0.13, 0.088), width=0.38, height=0.11, depth=0.028,
        blade_count=6, angle_deg=32.0, rot=(-math.pi * 0.5, 0.0, 0.0),
        frame_mat="dark", blade_mat="frame", plenum_mat="ceramic", bolt_mat="brass",
    )
    t3.add_braided_hose_loom(
        ad,
        p0=(+0.78, -0.10, 0.10),
        p1=(+0.20, -0.14, 0.12),
        p2=(-0.38, -0.14, 0.12),
        p3=(-0.86, -0.10, 0.10),
        radius=0.012, strands=2, segs=16, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )

    # CANTED 26-DEGREE OUTWARD YF-23 / F-22 STEALTH V-TAIL STABILIZER FIN!
    b.push_tr((0.0, 0.0, 0.07), (math.radians(-26.0), 0.0, 0.0))
    fin_secs = [
        [(+0.96, 0.0, 0.00), (+0.18, +0.105, 0.00), (-0.98, 0.0, 0.00), (+0.18, -0.105, 0.00)],
        [(+0.44, 0.0, 0.68), (-0.10, +0.082, 0.68), (-1.04, 0.0, 0.68), (-0.10, -0.082, 0.68)],
        [(-0.08, 0.0, 1.32), (-0.42, +0.056, 1.32), (-1.08, 0.0, 1.32), (-0.42, -0.056, 1.32)],
        [(-0.42, 0.0, 1.72), (-0.64, +0.036, 1.72), (-1.04, 0.0, 1.72), (-0.64, -0.036, 1.72)],
    ]
    b.loft_sections(fin_secs, mat="va_hull_stealth_carbon", bucket="heavy")

    b.beam((+0.96, 0.0, 0.02), (-0.42, 0.0, 1.71), 0.058, 0.068, "va_hull_titanium_silver", bucket="mech")
    b.beam((-0.44, 0.0, 0.04), (-0.76, 0.0, 1.66), 0.024, 0.092, "va_hull_obsidian_slate", bucket="fine")
    for hz in (0.38, 1.02):
        hx = -0.50 - hz * 0.16
        b.chamfer_box((hx + 0.08, 0.0, hz), (0.36, 0.15, 0.092), cut=0.028, mat="va_hull_obsidian_slate", bucket="mech")
        # Tier-3 precision ruddervator hydraulic actuator linkage inside control-surface fairing!
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(hx + 0.12, 0.0, hz), p1=(hx - 0.24, 0.0, hz),
            barrel_r=0.018, extend_frac=0.46, stages=2,
            barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome", seal_mat="rubber",
        )
        b.box((hx - 0.24, 0.0, hz), (0.06, 0.06, 0.045), "va_titanium_bare", bucket="fine")

    for sy in (-1.0, 1.0):
        b.box((-0.48, sy * 0.058, 1.36), (0.76, 0.012, 0.095), "va_accent_cobalt", bucket="fine", rot=(0.0, 0.12, 0.0))
        b.box((-0.42, sy * 0.064, 1.24), (0.82, 0.012, 0.036), "va_accent_gold", bucket="fine", rot=(0.0, 0.12, 0.0))
        b.stencil_quad((-0.34, sy * 0.082, 0.76), 0.56, 0.17, region="squadron_stripe", facing="+Y" if sy > 0 else "-Y")
        # Conformal flush ruddervator servo access plates + leading-edge & hinge rivet seam strips!
        t3.add_recessed_hex_bolt_plate(
            ad, center=(+0.02, sy * 0.084, 0.42), width=0.42, height=0.24, thick=0.012,
            cols=3, rows=2, bolt_r=0.006, rot=(sy * -math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="brass",
        )
        t3.add_recessed_hex_bolt_plate(
            ad, center=(-0.26, sy * 0.064, 1.04), width=0.34, height=0.20, thick=0.010,
            cols=3, rows=2, bolt_r=0.0055, rot=(sy * -math.pi * 0.5, 0.0, 0.0),
            plate_mat="hull", bolt_mat="brass",
        )
        t3.add_rivet_seam_strip(
            ad, p0=(+0.68, sy * 0.068, 0.12), p1=(-0.38, sy * 0.038, 1.54),
            width=0.032, thick=0.005, pitch=0.14, rivet_r=0.004, up=(0.0, sy, 0.0),
            strip_mat="frame", rivet_mat="brass",
        )

    # ASYMMETRIC FIGHTER FIN-TIP BULLET RWR/ECM ANTENNA POD + opaque tail-warning optic + heatsink!
    ecm_secs = [
        [(-0.08, -0.018, 1.72), (-0.08, +0.018, 1.72), (-0.08, +0.014, 1.78), (-0.08, -0.014, 1.78)],
        [(-0.36, -0.046, 1.70), (-0.36, +0.046, 1.70), (-0.36, +0.038, 1.81), (-0.36, -0.038, 1.81)],
        [(-1.12, -0.038, 1.71), (-1.12, +0.038, 1.71), (-1.12, +0.030, 1.79), (-1.12, -0.030, 1.79)],
    ]
    b.loft_sections(ecm_secs, mat="va_hull_obsidian_slate", bucket="plate")
    b.box((-0.46, 0.0, 1.755), (0.16, 0.094, 0.038), "va_hull_titanium_silver", bucket="fine")
    t3.add_cooling_fin_heatsink_block(
        ad, center=(-0.74, 0.0, 1.75), width=0.28, depth=0.066, height=0.056,
        fin_count=9, fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
    )
    t3.add_holo_projector_emitter_lens(
        ad, center=(-1.08, 0.0, 1.75), radius=0.036, height=0.048,
        rot=(0.0, -math.pi * 0.5, 0.0),
        housing_mat="dark", baffle_mat="ceramic", ring_mat="chrome", emitter_mat="emi_red",
    )
    b.box((-0.72, 0.0, 1.812), (0.28, 0.020, 0.012), "va_emi_ice_cyan", bucket="raw")
    b.pop_xform()


def build_va_ext_external_service_pod(b: VardaKitBuilder) -> None:
    """36. Modular dorsal/ventral recon/fuel drop-pod w/ 100% OPAQUE chin optics (ZERO glass!), Tier-3 hatches & vents."""
    ad = _va_ad(b)
    cz = 0.29
    def _pod_ring(x: float, ry: float, rz: float, zc: float = cz) -> list[tuple[float, float, float]]:
        return [
            (x, -ry, zc),
            (x, -ry * 0.52, zc - rz),
            (x, +ry * 0.52, zc - rz),
            (x, +ry, zc),
            (x, +ry * 0.52, zc + rz),
            (x, -ry * 0.52, zc + rz),
        ]
    pod_secs = [
        _pod_ring(+1.28, 0.032, 0.026, cz - 0.03),
        _pod_ring(+0.82, 0.24,  0.18,  cz - 0.01),
        _pod_ring(+0.22, 0.35,  0.26,  cz),
        _pod_ring(-0.56, 0.34,  0.25,  cz),
        _pod_ring(-1.02, 0.20,  0.16,  cz + 0.01),
        _pod_ring(-1.26, 0.048, 0.040, cz + 0.02),
    ]
    b.loft_sections(pod_secs, mat="va_hull_stealth_carbon", bucket="heavy")

    # Sculpted cantilevered pylon saddle rail + forged clevis shackles + gussets + braided umbilical loom!
    b.chamfer_box((-0.14, 0.0, 0.57), (1.36, 0.20, 0.075), cut=0.03, mat="va_hull_obsidian_slate", bucket="mech")
    for lx in (-0.54, +0.26):
        b.clevis_yoke((lx, 0.0, 0.59), width=0.14, depth=0.10, pin_r=0.018, mat="va_hull_titanium_silver")
        for sy in (-1.0, 1.0):
            b.beam((lx, sy * 0.09, 0.58), (lx, sy * 0.24, 0.44), 0.024, 0.022, "va_titanium_bare", bucket="fine")
            t3.add_gusset_bracket_rib(
                ad, center=(lx, sy * 0.09, 0.55), length=0.11, height=0.09, thick=0.016,
                flange_w=0.038, lightening_holes=1, rot=(math.pi, 0.0, math.pi * 0.5 if sy > 0 else -math.pi * 0.5),
                mat="gunmetal", flange_mat="dark", bolt_mat="brass",
            )
    t3.add_braided_hose_loom(
        ad,
        p0=(-0.16, +0.10, 0.58),
        p1=(-0.18, +0.24, 0.50),
        p2=(-0.18, +0.26, 0.38),
        p3=(-0.16, +0.24, 0.34),
        radius=0.014, strands=2, segs=14, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )
    t3.add_cable_gland_junction_box(
        ad, center=(-0.14, -0.14, 0.52), width=0.18, height=0.11, depth=0.062,
        glands_bottom=2, glands_side=1, box_mat="gunmetal", lid_mat="frame", gland_mat="brass", led_mat="emi_cyan",
    )

    # Asymmetric forward chin recon optical turret blister — 100% OPAQUE baffled lenses (ZERO glass!)
    b.chamfer_box((+0.78, +0.04, cz - 0.11), (0.38, 0.30, 0.14), cut=0.035, mat="va_hull_obsidian_slate", bucket="mech")
    for sy_o, emat in ((-0.055, "emi_cyan"), (+0.075, "emi_green")):
        t3.add_holo_projector_emitter_lens(
            ad, center=(+0.80, +0.04 + sy_o, cz - 0.12), radius=0.048, height=0.062,
            rot=(math.pi, 0.0, 0.0),
            housing_mat="dark", baffle_mat="ceramic", ring_mat="brass", emitter_mat=emat,
        )
    b.sphere((+1.28, 0.0, cz - 0.03), 0.032, "va_hull_titanium_silver", u_segs=14, v_segs=10)

    # Flanks: Tier-3 quick-access hinged S1 doors, compression latches, louver trenches, heatsinks & chine rivet seams!
    for sy in (-1.0, 1.0):
        rot_y = (0.0, 0.0, 0.0 if sy < 0 else math.pi)
        b.chamfer_box((-0.18, sy * 0.34, cz), (0.86, 0.036, 0.20), cut=0.028, mat="va_hull_obsidian_slate", bucket="plate", axis="Y")
        t3.add_recessed_hex_bolt_plate(
            ad, center=(-0.18, sy * 0.352, cz), width=0.66, height=0.16, thick=0.012,
            cols=4, rows=2, bolt_r=0.006, rot=(sy * -math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="brass",
        )
        t3.add_hinge_knuckle_pin(
            ad, center=(-0.54, sy * 0.352, cz), length=0.14, leaf_w=0.032, leaf_t=0.007,
            knuckle_r=0.008, knuckles=5, mat="gunmetal", pin_mat="chrome",
        )
        t3.add_compression_latch_handle(
            ad, center=(+0.14, sy * 0.352, cz), width=0.085, height=0.11, depth=0.020,
            rot=rot_y, housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
        )
        b.box((-0.16, sy * 0.352, cz + 0.11), (1.16, 0.014, 0.034), "va_accent_cobalt", bucket="fine")
        b.box((-0.16, sy * 0.354, cz + 0.07), (1.16, 0.012, 0.012), "va_accent_gold", bucket="fine")
        # Recessed thermal louver vent trench + electronics cooling heatsink aft
        b.box((-0.78, sy * 0.25, cz + 0.02), (0.36, 0.06, 0.14), "va_armor_ram_dark", bucket="fine")
        t3.add_angled_louver_vent_grille(
            ad, center=(-0.78, sy * 0.270, cz + 0.02), width=0.34, height=0.12, depth=0.032,
            blade_count=6, angle_deg=32.0, rot=rot_y,
            frame_mat="dark", blade_mat="frame", plenum_mat="ceramic", bolt_mat="brass",
        )
        t3.add_cooling_fin_heatsink_block(
            ad, center=(+0.48, sy * 0.275, cz + 0.01), width=0.32, depth=0.048, height=0.12,
            fin_count=10, rot=rot_y, fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        )
        t3.add_rivet_seam_strip(
            ad, p0=(+0.62, sy * 0.19, cz + 0.232), p1=(-0.74, sy * 0.18, cz + 0.232),
            width=0.034, thick=0.006, pitch=0.13, rivet_r=0.004, up=(0.0, 0.0, 1.0),
            strip_mat="frame", rivet_mat="brass",
        )
        b.stencil_quad((-0.18, sy * 0.364, cz - 0.02), 0.50, 0.13, region="stealth_access", facing="+Y" if sy > 0 else "-Y")

    for sy in (-1.0, 1.0):
        fin = [(-0.82, 0.0), (-1.18, 0.22), (-1.26, 0.22), (-1.18, 0.0)]
        b.extrude_poly(fin, 0.018, axis="Y", center=(0.0, sy * 0.14, cz + 0.06), mat="va_hull_obsidian_slate", bucket="fine",
                       rot=(sy * math.radians(38.0), 0.0, 0.0))
        b.extrude_poly(fin, 0.016, axis="Y", center=(0.0, sy * 0.13, cz - 0.08), mat="va_hull_stealth_carbon", bucket="fine",
                       rot=(sy * math.radians(142.0), 0.0, 0.0))


EXTERIOR_BUILDERS: dict[str, tuple[Callable[[VardaKitBuilder], None], dict]] = {
    "va_ext_2d_vector_nozzle": (build_va_ext_2d_vector_nozzle, {"category": "4_exterior", "size_m": [2.46, 1.24, 0.80], "espace_bay": "Engine"}),
    "va_ext_s_duct_intake_cowl": (build_va_ext_s_duct_intake_cowl, {"category": "4_exterior", "size_m": [2.24, 1.12, 0.78], "role": "s_duct_intake"}),
    "va_ext_lerx_chine_strake": (build_va_ext_lerx_chine_strake, {"category": "4_exterior", "size_m": [2.60, 1.16, 0.28], "role": "lerx_strake"}),
    "va_ext_swept_wingtip_rcs": (build_va_ext_swept_wingtip_rcs, {"category": "4_exterior", "size_m": [1.92, 1.02, 0.26], "role": "wingtip_rcs"}),
    "va_ext_internal_weapon_bay": (build_va_ext_internal_weapon_bay, {"category": "4_exterior", "size_m": [2.48, 1.38, 0.94], "espace_bay": "Gun"}),
    "va_ext_recessed_plasma_cannon": (build_va_ext_recessed_plasma_cannon, {"category": "4_exterior", "size_m": [2.30, 0.58, 0.38], "espace_bay": "Gun"}),
    "va_ext_chin_eoir_sensor_pod": (build_va_ext_chin_eoir_sensor_pod, {"category": "4_exterior", "size_m": [1.18, 0.66, 0.44], "espace_bay": "Utility"}),
    "va_ext_stealth_landing_gear": (build_va_ext_stealth_landing_gear, {"category": "4_exterior", "size_m": [0.92, 0.86, 1.54], "role": "landing_gear"}),
    "va_ext_serrated_radiator_louver": (build_va_ext_serrated_radiator_louver, {"category": "4_exterior", "size_m": [1.94, 1.08, 0.26], "role": "thermal_louver"}),
    "va_ext_stealth_armor_chevron": (build_va_ext_stealth_armor_chevron, {"category": "4_exterior", "size_m": [2.22, 1.46, 0.18], "role": "hull_armor"}),
    "va_ext_cantilever_v_tail_fin": (build_va_ext_cantilever_v_tail_fin, {"category": "4_exterior", "size_m": [2.18, 1.04, 1.72], "role": "v_tail_fin"}),
    "va_ext_external_service_pod": (build_va_ext_external_service_pod, {"category": "4_exterior", "size_m": [2.56, 0.76, 0.64], "role": "service_pod"}),
}
