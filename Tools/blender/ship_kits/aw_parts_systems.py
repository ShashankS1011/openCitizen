"""Aurelian Works & Concord Naval Yards — Category 2: Heavy S2/S3 Physicalized Capital & Refinery Systems (10 Parts).

Tier-3 AAA Nanite Engineering (`tier3_detail_lib.py` + Aurelian Luxury-Naval / Concord Heavy-Industrial Palette):
  - Flanged pipe manifolds, rotary handwheel valves, cooling-fin heatsink blocks, telescoping hydraulic
    stabilizer pistons, multi-strand braided looms & recessed diagnostic MFD consoles!
  - 100% Opaque Nanite-Safe Geometry (ZERO translucent glass slots!)
  - Exact outer bounding boxes (`±3%`) and grounded `Z = 0.00 m` base plinths

Maps 1:1 to SpaceGame's `ESpaceBay` & `FSpaceConduitSpec` (`SpaceShipSystems.h`).
"""

from __future__ import annotations

import math
from typing import Callable

from ship_kits.aw_materials_lib import AurelianBuilder

try:
    from loc_kit import tier3_detail_lib as t3
except ImportError:
    import tier3_detail_lib as t3  # type: ignore[no-redef]


_AW_T3_PALETTE: dict[str, str] = {
    "hull": "aw_int_pearl_panel",
    "gunmetal": "aw_hull_battleship_grey",
    "frame": "aw_int_slate_frame",
    "dark": "aw_int_charcoal_trim",
    "chrome": "aw_titanium_bare",
    "brass": "aw_accent_champagne_bronze",
    "copper": "aw_copper_coil",
    "rubber": "aw_hose_rubber",
    "fabric": "aw_leather_navy",
    "wood": "aw_table_composite",
    "concrete": "aw_deck_titanium_plate",
    "grate": "aw_deck_grate",
    "ceramic": "aw_hull_pearl_titanium",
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


def _s3_cabinet_chassis(
    b: AurelianBuilder,
    w: float = 2.10,
    d: float = 1.20,
    h: float = 2.72,
    accent: str = "aw_accent_champagne_bronze",
    status_glow: str = "aw_emi_emerald",
) -> None:
    """Heavy standardized Aurelian/Concord S3 capital system bay cabinet chassis (Z=0 base, -Y front)."""
    ad = _aw_ad(b)
    hw, hd = w * 0.5, d * 0.5
    # Massive bolted armored deck plinth skid + warning-ochre forklift/deck toe-kick
    b.chamfer_box((0.0, 0.0, 0.11), (w, d, 0.22), cut=0.04, mat="aw_int_charcoal_trim", bucket="heavy")
    b.box((0.0, -hd + 0.02, 0.11), (w - 0.24, 0.04, 0.12), "aw_hull_battleship_grey", bucket="mech")
    b.stencil_quad((0.0, -hd - 0.004, 0.11), w * 0.62, 0.095, region="hazard_chevrons", facing="-Y")
    # Heavy rear armor backplate + stepped upper capital hood cornice
    b.box((0.0, hd - 0.06, h * 0.5), (w, 0.12, h), "aw_armor_carbon", bucket="heavy")
    b.chamfer_box((0.0, 0.0, h - 0.13), (w, d, 0.26), cut=0.045, mat="aw_hull_naval_slate", bucket="heavy")
    # Rear cooling louver grilles & bolted maintenance hatch
    for sx in (-w * 0.24, +w * 0.24):
        t3.add_angled_louver_vent_grille(
            ad, center=(sx, hd - 0.01, h * 0.54), width=w * 0.36, height=h * 0.42, depth=0.045,
            blade_count=9, angle_deg=30.0, rot=(0.0, 0.0, math.pi),
            frame_mat="dark", blade_mat="gunmetal", bolt_mat="brass",
        )
    # Flanking sculpted armor cheek piers w/ brushed champagne-bronze inlays, gussets, bolt plates & S3 conduit couplers!
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * (hw - 0.09), 0.0, h * 0.5), (0.18, d, h - 0.22), cut=0.03, mat="aw_int_slate_frame", bucket="heavy")
        b.box((sx * (hw - 0.09), -hd + 0.025, h * 0.5), (0.10, 0.05, h - 0.50), "aw_hull_battleship_grey", bucket="mech")
        b.box((sx * (hw - 0.03), -hd + 0.008, h * 0.5), (0.026, 0.018, h - 0.60), accent, bucket="fine")
        t3.add_rivet_seam_strip(
            ad, p0=(sx * (hw - 0.09), -hd - 0.002, 0.36), p1=(sx * (hw - 0.09), -hd - 0.002, h - 0.34),
            width=0.048, thick=0.008, pitch=0.22, rivet_r=0.006, up=(0.0, -1.0, 0.0),
            strip_mat="gunmetal", rivet_mat="brass",
        )
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx * (hw - 0.005), 0.0, h * 0.50), width=d * 0.56, height=0.52, thick=0.018,
            cols=3, rows=2, bolt_r=0.009, rot=(0.0, sx * math.pi * 0.5, 0.0),
            plate_mat="gunmetal", bolt_mat="brass",
        )
        t3.add_gusset_bracket_rib(
            ad, center=(sx * (hw - 0.18), -hd + 0.16, 0.22), length=0.18, height=0.24, thick=0.022,
            flange_w=0.056, lightening_holes=1, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
            mat="frame", flange_mat="gunmetal", bolt_mat="brass",
        )
        # Standardized S3 flank conduit ports (Z = 0.42 Power, Z = 2.34 Coolant) w/ bolted anchor flanges
        b.cylinder((sx * (hw + 0.035), 0.08, 0.42), 0.072, 0.12, "aw_pipe_power_amber", segs=16, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((sx * (hw + 0.035), 0.08, 2.34), 0.066, 0.12, "aw_pipe_coolant_cyan", segs=16, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        t3.add_machined_anchor_flange(
            ad, center=(sx * hw, 0.08, 0.42), outer_r=0.115, inner_r=0.070, height=0.036,
            bolt_count=6, gusset_count=0, rot=(0.0, sx * math.pi * 0.5, 0.0), mat="gunmetal", bolt_mat="brass",
        )
        t3.add_machined_anchor_flange(
            ad, center=(sx * hw, 0.08, 2.34), outer_r=0.108, inner_r=0.064, height=0.036,
            bolt_count=6, gusset_count=0, rot=(0.0, sx * math.pi * 0.5, 0.0), mat="gunmetal", bolt_mat="brass",
        )

    # Header telemetry status bar + champagne-bronze nameplate bezel
    b.status_bar_leds((-w * 0.24, -hd - 0.003, h - 0.13), width=0.52, height=0.048, segments=10, lit_count=9, glow_mat=status_glow)
    b.box((w * 0.24, -hd - 0.003, h - 0.13), (0.48, 0.020, 0.072), accent, bucket="fine")
    b.add_socket("power_port_l", (-hw, 0.08, 0.42), (-1.0, 0.0, 0.0), "conduit_power")
    b.add_socket("power_port_r", (+hw, 0.08, 0.42), (+1.0, 0.0, 0.0), "conduit_power")
    b.add_socket("coolant_port_l", (-hw, 0.08, 2.34), (-1.0, 0.0, 0.0), "conduit_coolant")
    b.add_socket("coolant_port_r", (+hw, 0.08, 2.34), (+1.0, 0.0, 0.0), "conduit_coolant")


def build_aw_sys_reactor_cathedral_s3(b: AurelianBuilder) -> None:
    """9. MONUMENTAL 2-story capital fusion reactor & refinery core (3.6m x 3.6m x 6.2m, 100% Opaque Nanite)."""
    ad = _aw_ad(b)

    # 1. MASSIVE OCTAGONAL ARMORED BASE PEDESTAL (Z = 0.0..0.78 m) & UPPER CEILING CROWN (Z = 5.48..6.20 m)
    b.chamfer_box((0.0, 0.0, 0.18), (3.60, 3.60, 0.36), cut=0.92, mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.54), (3.16, 3.16, 0.44), cut=0.78, mat="aw_hull_naval_slate", bucket="heavy")
    b.ring((0.0, 0.0, 0.05), 1.84, 1.76, 0.045, "aw_accent_champagne_bronze", segs=8, bucket="mech", rot=(0.0, 0.0, math.pi / 8))
    b.chamfer_box((0.0, 0.0, 5.76), (3.30, 3.30, 0.54), cut=0.84, mat="aw_hull_naval_slate", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 6.08), (3.56, 3.56, 0.24), cut=0.90, mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 3.16), (3.34, 3.34, 0.24), cut=0.86, mat="aw_hull_battleship_grey", bucket="heavy")
    b.ring((0.0, 0.0, 3.16), 1.74, 1.66, 0.08, "aw_accent_champagne_bronze", segs=8, bucket="mech", rot=(0.0, 0.0, math.pi / 8))

    # 4 MONUMENTAL SCULPTURAL CURVED PARABOLIC CATHEDRAL BUTTRESS ARCHES sweeping floor-to-crown!
    buttress_pts = [
        (1.06, 0.52), (1.36, 0.52), (1.68, 1.80), (1.76, 3.16), (1.68, 4.52), (1.36, 5.72), (1.06, 5.72),
        (1.26, 4.46), (1.42, 3.16), (1.26, 1.86),
    ]
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        b.push_tr((0.0, 0.0, 0.0), (0.0, 0.0, a))
        b.extrude_poly(buttress_pts, 0.22, axis="Y", center=(0.0, 0.0, 0.0), mat="aw_hull_battleship_grey", bucket="heavy")
        b.pop_xform()

    # 2. TOWERING 2-STORY GLOWING AMBER-GOLD FUSION PLASMA COLUMN + OPAQUE MAGNETIC BAFFLE CAGE (ZERO GLASS!)
    b.cylinder((0.0, 0.0, 3.12), 0.38, 4.76, "aw_emi_reactor_gold", segs=32, bucket="raw")
    # Open machined titanium/brass magnetic containment baffle cage around plasma column (replaces translucent glass!)
    for cz in (1.05, 1.56, 2.08, 2.60, 3.12, 3.64, 4.16, 4.68, 5.18):
        b.ring((0.0, 0.0, cz), 0.58, 0.46, 0.044, "aw_titanium_bare", segs=24, bucket="mech")
    for ci in range(8):
        ang = 2.0 * math.pi * ci / 8.0
        b.tube((math.cos(ang) * 0.54, math.sin(ang) * 0.54, 0.88),
               (math.cos(ang) * 0.54, math.sin(ang) * 0.54, 5.32), 0.018, "aw_chrome_rod", segs=12)
    b.lathe([(0.92, 0.0), (0.68, 0.36), (0.44, 0.56)], center=(0.0, 0.0, 0.72), segs=28, mat="aw_titanium_heatblued", bucket="mech", closed=False)
    b.lathe([(0.44, 0.0), (0.68, 0.20), (0.92, 0.56)], center=(0.0, 0.0, 4.96), segs=28, mat="aw_titanium_heatblued", bucket="mech", closed=False)
    b.helical_coil((0.0, 0.0, 3.12), coil_r=0.66, height=4.20, turns=9.0, tube_r=0.048, mat="aw_copper_coil")
    b.helical_coil((0.0, 0.0, 3.12), coil_r=0.76, height=4.20, turns=6.0, tube_r=0.036, mat="aw_accent_champagne_bronze", rot=(0.0, 0.0, math.pi))

    # 3. FIVE MONUMENTAL STACKED OCTAGONAL ARMORED CONTAINMENT RINGS!
    for idx, rz in enumerate((1.38, 2.24, 3.16, 4.08, 4.94)):
        r_out = 1.18 if idx == 2 else 1.06
        r_in = 0.74
        outer_o = [(math.cos(math.pi / 8 + i * math.pi / 4) * r_out, math.sin(math.pi / 8 + i * math.pi / 4) * r_out) for i in range(8)]
        inner_o = [(math.cos(math.pi / 8 + i * math.pi / 4) * r_in, math.sin(math.pi / 8 + i * math.pi / 4) * r_in) for i in range(8)]
        b.hollow_frame_extrude(outer_o, inner_o, 0.24, axis="Z", center=(0.0, 0.0, rz), mat="aw_hull_battleship_grey", bucket="heavy")
        b.ring((0.0, 0.0, rz + 0.13), r_out * 0.96, r_out * 0.88, 0.036, "aw_accent_champagne_bronze", segs=8, bucket="fine", rot=(0.0, 0.0, math.pi / 8))
        b.ring((0.0, 0.0, rz), r_out * 0.985, r_out * 0.96, 0.034, "aw_emi_cyan_holo" if idx % 2 == 1 else "aw_emi_reactor_gold",
               segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8))
        b.torus((0.0, 0.0, rz), 0.72, 0.055, "aw_copper_coil", major_segs=32, minor_segs=14)

    # 4. FOUR HEAVY VERTICAL COPPER BUSBAR & ARMORED CONTAINMENT PILLARS + TIER-3 HYDRAULICS, MANIFOLDS & HEATSINKS!
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(a), math.sin(a)
        px, py = ca * 1.24, sa * 1.24
        b.chamfer_box((px, py, 3.12), (0.34, 0.34, 4.92), cut=0.06, mat="aw_int_slate_frame", bucket="heavy", rot=(0.0, 0.0, a))
        b.cylinder((ca * 0.96, sa * 0.96, 3.12), 0.082, 4.86, "aw_copper_coil", segs=18, bucket="smooth")
        b.cylinder((ca * 1.46, sa * 1.46, 3.12), 0.058, 4.82, "aw_pipe_coolant_cyan" if i % 2 == 0 else "aw_pipe_power_amber", segs=16, bucket="smooth")
        for bz in (1.38, 2.24, 4.08, 4.94):
            b.box((ca * 1.38, sa * 1.38, bz), (0.14, 0.38, 0.14), "aw_accent_champagne_bronze", bucket="mech", rot=(0.0, 0.0, a))
        # Tier-3 Multi-Stage Telescoping Hydraulic Stabilizer Pistons at base & crown!
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(ca * 1.56, sa * 1.56, 0.58), p1=(ca * 1.28, sa * 1.28, 1.44), barrel_r=0.054,
            extend_frac=0.46, stages=2, barrel_mat="gunmetal", collar_mat="hazard", rod_mat="chrome",
        )
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(ca * 1.56, sa * 1.56, 5.66), p1=(ca * 1.28, sa * 1.28, 4.84), barrel_r=0.054,
            extend_frac=0.46, stages=2, barrel_mat="gunmetal", collar_mat="hazard", rod_mat="chrome",
        )
        # Flanged cryo/fuel pipe elbow manifolds + cooling-fin heatsinks + braided reactor sensor looms!
        t3.add_flanged_pipe_elbow_manifold(
            ad, center=(ca * 1.46, sa * 1.46, 0.72), pipe_r=0.062, bend_r=0.20, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, a + math.pi), pipe_mat="aw_pipe_coolant_cyan" if i % 2 == 0 else "aw_pipe_power_amber",
            flange_mat="gunmetal", bolt_mat="brass",
        )
        t3.add_cooling_fin_heatsink_block(
            ad, center=(ca * 1.42, sa * 1.42, 2.70), width=0.40, depth=0.14, height=0.58, fin_count=14,
            rot=(0.0, 0.0, a - math.pi * 0.5), fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
        )
        t3.add_braided_hose_loom(
            ad,
            p0=(ca * 1.38, sa * 1.38, 1.44),
            p1=(ca * 1.62, sa * 1.62, 2.30),
            p2=(ca * 1.60, sa * 1.60, 3.85),
            p3=(ca * 1.38, sa * 1.38, 4.78),
            radius=0.024, strands=2, segs=22, ring_segs=10, n_clamps=4,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
        # Base deck anchor flanges & mid-deck Fresnel reactor safety beacons
        t3.add_machined_anchor_flange(
            ad, center=(ca * 1.34, sa * 1.34, 0.76), outer_r=0.24, inner_r=0.13, height=0.08,
            bolt_count=8, gusset_count=4, mat="gunmetal", bolt_mat="brass",
        )
        t3.add_fresnel_strobe_beacon(
            ad, center=(ca * 1.48, sa * 1.48, 3.28), radius=0.068, height=0.16, guard_posts=4,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )

    # 5. TWO WALK-UP LOWER DIAGNOSTIC CONTROL PEDESTALS (Front -Y & Starboard +X) w/ HOODED MFDs, VALVES & BREAKERS!
    for ang_deg, tile_k in ((0.0, "reactor_cathedral"), (90.0, "engine_telemetry")):
        b.push_tr((0.0, 0.0, 0.0), (0.0, 0.0, math.radians(ang_deg)))
        b.chamfer_box((0.0, -1.62, 0.58), (1.06, 0.48, 0.92), cut=0.04, mat="aw_int_charcoal_trim", bucket="heavy")
        t3.add_recessed_mfd_bezel_screen(
            ad, center=(0.0, -1.78, 1.14), width=0.92, height=0.38, depth=0.075,
            tile=tile_k, hood_depth=0.045, rot=(-0.28, 0.0, 0.0),
            bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_amber",
        )
        t3.add_industrial_toggle_breaker_panel(
            ad, center=(-0.32, -1.86, 0.82), width=0.30, height=0.20, depth=0.042,
            cols=4, rows=2, panel_mat="dark", frame_mat="brass", lever_mat="chrome",
            guard_mat="accent_red", led_mat="emi_amber",
        )
        t3.add_rotary_handwheel_valve(
            ad, center=(+0.40, -1.86, 0.84), radius=0.115, spokes=5, stem_h=0.12,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal",
            stem_mat="chrome", nut_mat="brass",
        )
        b.stencil_quad((0.0, -1.865, 0.48), 0.84, 0.22, region="reactor_access", facing="-Y")
        b.pressure_gauge((-0.02, -1.86, 0.84), radius=0.056, glow_mat="aw_emi_reactor_gold", rot=(math.pi * 0.5, 0.0, 0.0))
        b.pop_xform()


def build_aw_sys_shield_array_s3(b: AurelianBuilder) -> None:
    """10. Heavy S3 naval multi-emitter toroidal shield generator bank w/ bronze-trimmed retractable blast shutters."""
    ad = _aw_ad(b)
    _s3_cabinet_chassis(b, 2.10, 1.24, 2.75, accent="aw_accent_deep_teal", status_glow="aw_emi_cyan_holo")

    b.cylinder((0.0, 0.08, 1.32), 0.16, 2.16, "aw_titanium_bare", segs=26, bucket="smooth")
    b.cylinder((0.0, 0.08, 1.32), 0.19, 1.72, "aw_emi_cyan_holo", segs=26, bucket="raw")

    # 3 STACKED MASSIVE TOROIDAL SHIELD EMITTER RINGS w/ 8 copper field-focusing yokes each!
    for tz in (0.68, 1.32, 1.96):
        b.torus((0.0, 0.08, tz), 0.44, 0.105, "aw_hull_naval_slate", major_segs=36, minor_segs=18)
        b.torus((0.0, 0.08, tz), 0.44, 0.064, "aw_emi_cyan_holo", major_segs=36, minor_segs=14, bucket="raw")
        for ci in range(8):
            a = 2.0 * math.pi * ci / 8
            b.box((math.cos(a) * 0.44, 0.08 + math.sin(a) * 0.44, tz), (0.075, 0.24, 0.24),
                  "aw_copper_coil", bucket="mech", rot=(0.0, 0.0, a))
            b.box((math.cos(a) * 0.54, 0.08 + math.sin(a) * 0.54, tz), (0.032, 0.06, 0.14),
                  "aw_accent_champagne_bronze", bucket="fine", rot=(0.0, 0.0, a))

    # 4 flanking tall pearl-titanium high-energy cyan plasma capacitor tubes + emitter cooling heatsinks & looms
    for sx in (-0.68, +0.68):
        for sy in (-0.08, +0.28):
            b.cylinder((sx, sy, 1.32), 0.095, 1.88, "aw_hull_pearl_titanium", segs=20, bucket="smooth")
            b.cylinder((sx, sy, 1.32), 0.100, 0.54, "aw_emi_cyan_holo", segs=20, bucket="raw")
            for rz in (0.56, 1.32, 2.08):
                b.ring((sx, sy, rz), 0.115, 0.094, 0.065, "aw_accent_champagne_bronze", segs=20, bucket="fine")
        t3.add_cooling_fin_heatsink_block(
            ad, center=(sx * 1.18, 0.16, 1.32), width=0.46, depth=0.12, height=0.72, fin_count=14,
            rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
        )
        t3.add_braided_hose_loom(
            ad, p0=(sx * 0.78, -0.18, 0.42), p1=(sx * 0.88, -0.34, 0.96),
            p2=(sx * 0.86, -0.34, 1.66), p3=(sx * 0.72, -0.18, 2.18),
            radius=0.022, strands=2, segs=20, ring_segs=10, n_clamps=3,
            hose_mat="rubber", braid_mat="aw_pipe_coolant_cyan", clamp_mat="chrome", accent_mat="brass",
        )

    # TWIN RETRACTABLE CHAMPAGNE-BRONZE-TRIMMED ARMORED BLAST SHUTTERS w/ TIER-3 SLIDING TRACKS, LOUVERS & LATCHES!
    t3.add_sliding_door_track_and_seal(
        ad, center=(0.0, -0.52, 2.24), length=1.82, track_w=0.11, track_h=0.065, is_overhead=True,
        track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="brass",
    )
    t3.add_sliding_door_track_and_seal(
        ad, center=(0.0, -0.52, 0.34), length=1.82, track_w=0.11, track_h=0.060, is_overhead=False,
        track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="brass",
    )
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 0.66, -0.52, 1.30), (0.42, 0.068, 1.86), cut=0.022, mat="aw_hull_battleship_grey", bucket="plate", axis="Y")
        b.box((sx * 0.46, -0.525, 1.30), (0.042, 0.078, 1.82), "aw_accent_champagne_bronze", bucket="mech")
        t3.add_angled_louver_vent_grille(
            ad, center=(sx * 0.68, -0.545, 1.30), width=0.28, height=1.22, depth=0.044,
            blade_count=12, angle_deg=32.0, frame_mat="dark", blade_mat="frame", bolt_mat="brass",
        )
        t3.add_compression_latch_handle(
            ad, center=(sx * 0.52, -0.556, 1.30), width=0.10, height=0.18, depth=0.032,
            housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
        )

    # Upper recessed shield quadrant diagnostic MFD + manual field bleed valve
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(0.0, -0.52, 2.40), width=0.84, height=0.32, depth=0.068,
        tile="shield_matrix", hood_depth=0.038,
        bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_cyan",
    )
    t3.add_rotary_handwheel_valve(
        ad, center=(-0.64, -0.56, 2.38), radius=0.088, spokes=5, stem_h=0.095,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_blue", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass",
    )
    t3.add_industrial_toggle_breaker_panel(
        ad, center=(+0.64, -0.56, 2.38), width=0.28, height=0.20, depth=0.040,
        cols=4, rows=2, panel_mat="dark", frame_mat="brass", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_cyan",
    )


def build_aw_sys_cryo_chiller_bank_s3(b: AurelianBuilder) -> None:
    """11. Dual-stack industrial cryogenic heat exchanger w/ fin banks, flanged elbows, 4 turbine fans & shutoff wheels."""
    ad = _aw_ad(b)
    _s3_cabinet_chassis(b, 2.10, 1.24, 2.75, accent="aw_pipe_coolant_cyan", status_glow="aw_emi_cyan_holo")

    # DUAL-STACK UPPER TIER-3 COOLING FIN HEATSINK BLOCKS (Left X=-0.46, Right X=+0.46, Z in [1.34, 2.26])!
    for sx in (-0.46, +0.46):
        t3.add_cooling_fin_heatsink_block(
            ad, center=(sx, 0.04, 1.82), width=0.78, depth=0.66, height=0.84, fin_count=22,
            fin_mat="chrome", base_mat="dark", pipe_mat="aw_pipe_coolant_cyan", clamp_mat="brass",
        )
    # Frosted Pearl-Titanium cryo manifold headers top & mid + OPAQUE SLOTTED FLOW SIGHT CAGE (ZERO GLASS!)
    b.chamfer_box((0.0, 0.04, 2.32), (1.72, 0.76, 0.16), cut=0.032, mat="aw_hull_pearl_titanium", bucket="plate")
    b.chamfer_box((0.0, 0.04, 1.30), (1.72, 0.76, 0.16), cut=0.032, mat="aw_hull_pearl_titanium", bucket="plate")
    b.tube((-0.78, -0.36, 1.30), (+0.78, -0.36, 1.30), 0.032, "aw_emi_cyan_holo", segs=16, bucket="raw")
    # Protective machined brass/chrome sight-guard cage around glowing cryo flow pipe
    for rx in (-0.60, -0.36, -0.12, +0.12, +0.36, +0.60):
        b.ring((rx, -0.36, 1.30), 0.062, 0.046, 0.022, "aw_titanium_bare", segs=18, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    for ai in range(4):
        ang = ai * math.pi * 0.5 + math.pi * 0.25
        b.tube((-0.74, -0.36 + math.cos(ang) * 0.054, 1.30 + math.sin(ang) * 0.054),
               (+0.74, -0.36 + math.cos(ang) * 0.054, 1.30 + math.sin(ang) * 0.054), 0.006, "aw_chrome_rod", segs=8)
    for fx in (-0.76, 0.0, +0.76):
        b.cylinder((fx, -0.36, 1.30), 0.068, 0.065, "aw_brass_fitting", segs=14, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))

    # 4 HEAVY LOWER DUCTED AXIAL CRYO-TURBINE BLOWER FANS (2 columns x 2 rows) w/ pitched titanium rotors!
    for fx in (-0.46, +0.46):
        for fz in (0.56, 0.98):
            b.ring((fx, -0.26, fz), 0.20, 0.165, 0.42, "aw_hull_naval_slate", segs=26, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
            b.ring((fx, -0.34, fz), 0.164, 0.150, 0.024, "aw_emi_cyan_holo", segs=24, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
            b.compressor_rotor((fx, -0.24, fz), radius=0.16, n_blades=12, rot=(math.pi * 0.5, 0.0, 0.0))
            b.ring((fx, -0.47, fz), 0.19, 0.174, 0.018, "aw_accent_champagne_bronze", segs=22, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
            b.box((fx, -0.48, fz), (0.36, 0.016, 0.018), "aw_hull_tactical_charcoal", bucket="fine")
            b.box((fx, -0.48, fz), (0.018, 0.016, 0.36), "aw_hull_tactical_charcoal", bucket="fine")

    # Tier-3 Twin Manual Shutoff Rotary Handwheels, Flanged Pipe Elbow Manifolds, Hooded MFD & Braided Cryo Looms!
    t3.add_rotary_handwheel_valve(
        ad, center=(-0.74, -0.44, 1.30), radius=0.135, spokes=5, stem_h=0.14,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="aw_pipe_coolant_cyan", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass",
    )
    t3.add_rotary_handwheel_valve(
        ad, center=(+0.74, -0.44, 1.30), radius=0.135, spokes=5, stem_h=0.14,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass",
    )
    for gx in (-0.28, +0.28):
        b.pressure_gauge((gx, -0.44, 1.30), radius=0.058, glow_mat="aw_emi_cyan_holo", rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(0.0, -0.48, 2.34), width=0.76, height=0.25, depth=0.062,
        tile="cryo_thermal", hood_depth=0.034,
        bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_cyan",
    )
    for sx in (-1.0, 1.0):
        t3.add_flanged_pipe_elbow_manifold(
            ad, center=(sx * 0.82, -0.22, 2.28), pipe_r=0.052, bend_r=0.16, angle_deg=90.0, bolt_count=8,
            rot=(math.pi, 0.0, 0.0 if sx > 0 else math.pi),
            pipe_mat="aw_pipe_coolant_cyan", flange_mat="gunmetal", bolt_mat="brass",
        )
        t3.add_braided_hose_loom(
            ad, p0=(sx * 0.84, -0.18, 2.26), p1=(sx * 0.94, -0.44, 1.76),
            p2=(sx * 0.94, -0.42, 1.05), p3=(sx * 0.78, -0.18, 0.56),
            radius=0.026, strands=2, segs=22, ring_segs=10, n_clamps=4,
            hose_mat="aw_pipe_coolant_cyan", braid_mat="rubber", clamp_mat="chrome", accent_mat="brass",
        )


def build_aw_sys_jump_drive_cathedral_s3(b: AurelianBuilder) -> None:
    """12. Tall twin-ring capital gravimetric jump spool (2.5m x 2.3m x 4.4m) w/ gimballed titanium rings & violet core."""
    ad = _aw_ad(b)

    # 1. HEAVY FLOOR MOUNTING SHOES & OCTAGONAL BASE PLINTH (Z = 0.0..0.48 m) + UPPER CROWN (Z = 3.92..4.40 m)
    b.chamfer_box((0.0, 0.0, 0.20), (2.42, 2.24, 0.40), cut=0.52, mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.44), (1.96, 1.84, 0.18), cut=0.42, mat="aw_hull_battleship_grey", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 4.16), (2.20, 2.04, 0.42), cut=0.48, mat="aw_hull_naval_slate", bucket="heavy")
    b.stencil_quad((0.0, -1.125, 0.20), 1.32, 0.18, region="hazard_chevrons", facing="-Y")
    # 4 heavy forged diagonal floor anchor flanges, hydraulic dampers, cooling heatsinks & stabilizer pylons!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.chamfer_box((sx * 1.08, sy * 0.98, 0.14), (0.36, 0.36, 0.28), cut=0.06, mat="aw_hull_battleship_grey", bucket="heavy")
            t3.add_machined_anchor_flange(
                ad, center=(sx * 1.04, sy * 0.94, 0.28), outer_r=0.18, inner_r=0.095, height=0.075,
                bolt_count=8, gusset_count=4, mat="gunmetal", bolt_mat="brass",
            )
            b.beam((sx * 0.96, sy * 0.86, 0.36), (sx * 0.82, sy * 0.74, 4.02), 0.16, 0.18, "aw_int_slate_frame", bucket="heavy")
            b.tube((sx * 0.84, sy * 0.74, 0.40), (sx * 0.72, sy * 0.62, 3.98), 0.044, "aw_copper_coil", segs=16)
            b.box((sx * 0.90, sy * 0.80, 2.20), (0.20, 0.22, 0.18), "aw_accent_champagne_bronze", bucket="mech")
            t3.add_telescoping_hydraulic_piston(
                ad, p0=(sx * 1.04, sy * 0.92, 0.36), p1=(sx * 0.86, sy * 0.76, 1.24), barrel_r=0.036,
                extend_frac=0.45, stages=2, barrel_mat="gunmetal", collar_mat="brass", rod_mat="chrome",
            )
            t3.add_flanged_pipe_elbow_manifold(
                ad, center=(sx * 0.84, sy * 0.74, 0.56), pipe_r=0.044, bend_r=0.14, angle_deg=90.0, bolt_count=6,
                rot=(0.0, 0.0, math.atan2(-sy, -sx)), pipe_mat="aw_pipe_power_amber", flange_mat="gunmetal", bolt_mat="brass",
            )
            t3.add_cooling_fin_heatsink_block(
                ad, center=(sx * 0.96, sy * 0.86, 2.20), width=0.28, depth=0.11, height=0.46, fin_count=12,
                rot=(0.0, 0.0, math.atan2(sy, sx) - math.pi * 0.5),
                fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
            )

    # 2. OPPOSING PRECISION GRAVIMETRIC EMITTER CONES + OPAQUE HOLO FOCUSING LENSES!
    b.lathe([(0.68, 0.0), (0.44, 0.46), (0.24, 0.76)], center=(0.0, 0.0, 0.52), segs=28, mat="aw_hull_battleship_grey", bucket="mech", closed=False)
    b.lathe([(0.24, 0.0), (0.44, 0.30), (0.68, 0.76)], center=(0.0, 0.0, 3.16), segs=28, mat="aw_hull_battleship_grey", bucket="mech", closed=False)
    t3.add_holo_projector_emitter_lens(
        ad, center=(0.0, 0.0, 1.24), radius=0.24, height=0.12,
        housing_mat="gunmetal", baffle_mat="dark", ring_mat="brass", emitter_mat="emi_cyan",
    )
    t3.add_holo_projector_emitter_lens(
        ad, center=(0.0, 0.0, 3.18), radius=0.24, height=0.12, rot=(math.pi, 0.0, 0.0),
        housing_mat="gunmetal", baffle_mat="dark", ring_mat="brass", emitter_mat="emi_cyan",
    )

    # 3. TWIN MONUMENTAL PRECISION GIMBALLED FIELD RINGS AROUND RADIANT CYAN-VIOLET QUANTUM CORE (Z = 2.20 m)!
    cz = 2.20
    b.sphere((0.0, 0.0, cz), 0.32, "aw_emi_jump_violet", u_segs=32, v_segs=22, bucket="raw")
    b.torus((0.0, 0.0, cz), 0.46, 0.022, "aw_emi_cyan_holo", major_segs=36, minor_segs=10, bucket="raw", rot=(0.65, 0.40, 0.0))
    b.push_tr((0.0, 0.0, cz), (0.48, -0.56, 0.25))
    b.torus((0.0, 0.0, 0.0), 0.68, 0.072, "aw_titanium_bare", major_segs=42, minor_segs=18)
    b.torus((0.0, 0.0, 0.0), 0.61, 0.026, "aw_emi_jump_violet", major_segs=42, minor_segs=12, bucket="raw")
    for i in range(8):
        a = 2.0 * math.pi * i / 8
        b.box((math.cos(a) * 0.68, math.sin(a) * 0.68, 0.0), (0.14, 0.12, 0.18), "aw_accent_champagne_bronze", bucket="mech", rot=(0.0, 0.0, a))
    b.pop_xform()
    b.push_tr((0.0, 0.0, cz), (-0.34, 0.38, -0.20))
    b.torus((0.0, 0.0, 0.0), 0.94, 0.088, "aw_hull_naval_slate", major_segs=48, minor_segs=18)
    b.torus((0.0, 0.0, 0.0), 0.85, 0.032, "aw_copper_coil", major_segs=44, minor_segs=12)
    b.torus((0.0, 0.0, 0.0), 0.98, 0.020, "aw_emi_cyan_holo", major_segs=48, minor_segs=10, bucket="raw")
    for i in range(12):
        a = 2.0 * math.pi * i / 12
        b.box((math.cos(a) * 0.94, math.sin(a) * 0.94, 0.0), (0.15, 0.15, 0.22),
              "aw_accent_champagne_bronze" if i % 3 == 0 else "aw_hull_battleship_grey", bucket="mech", rot=(0.0, 0.0, a))
    b.pop_xform()

    # 4. Front-mounted Recessed Gravimetric Calibration MFD Hood, Fresnel Beacons, Valves & Braided Feeder Looms!
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(0.0, -1.06, 3.92), width=0.94, height=0.40, depth=0.080,
        tile="jump_gravimetric", hood_depth=0.045,
        bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_cyan",
    )
    for sx in (-1.0, 1.0):
        t3.add_fresnel_strobe_beacon(
            ad, center=(sx * 0.72, -0.96, 4.18), radius=0.068, height=0.16, guard_posts=4,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_cyan",
        )
        t3.add_braided_hose_loom(
            ad, p0=(sx * 0.88, -0.78, 0.48), p1=(sx * 1.10, -0.68, 1.56),
            p2=(sx * 1.06, -0.62, 2.94), p3=(sx * 0.78, -0.66, 3.92),
            radius=0.028, strands=2, segs=22, ring_segs=10, n_clamps=5,
            hose_mat="aw_pipe_power_amber", braid_mat="rubber", clamp_mat="chrome", accent_mat="brass",
        )
    t3.add_rotary_handwheel_valve(
        ad, center=(-0.62, -1.04, 0.44), radius=0.115, spokes=5, stem_h=0.12,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_blue", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass",
    )
    t3.add_industrial_toggle_breaker_panel(
        ad, center=(+0.62, -1.04, 0.44), width=0.34, height=0.22, depth=0.044,
        cols=5, rows=2, panel_mat="dark", frame_mat="brass", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_cyan",
    )


def build_aw_sys_cic_server_bank_s3(b: AurelianBuilder) -> None:
    """13. Tall armored fleet CIC optical blade mainframe w/ 12 pullable glowing cartridges & tactical diagnostic display."""
    ad = _aw_ad(b)
    _s3_cabinet_chassis(b, 1.85, 0.96, 2.72, accent="aw_accent_champagne_bronze", status_glow="aw_emi_cyan_holo")

    # Central recessed wide fleet tactical diagnostic MFD bay (Z = 1.94..2.42) + breaker strip!
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(0.0, -0.42, 2.16), width=1.38, height=0.46, depth=0.078,
        tile="cic_mainframe", hood_depth=0.042,
        bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_cyan",
    )

    # 12 INDIVIDUALLY MODELED PULLABLE OPTICAL BLADE CARTRIDGES w/ RECESSED DRAWER PULLS (2 cols x 6 rows)!
    for col_i, cx in enumerate((-0.38, +0.38)):
        for row_i in range(6):
            bz = 1.66 - row_i * 0.225
            pull = -0.095 if (col_i == 0 and row_i == 1) or (col_i == 1 and row_i == 4) else 0.0
            b.chamfer_box((cx, -0.06 + pull, bz), (0.70, 0.74, 0.185), cut=0.018, mat="aw_hull_naval_slate", bucket="plate")
            t3.add_recessed_drawer_pull_front(
                ad, center=(cx, -0.435 + pull, bz), width=0.66, height=0.165, thick=0.024,
                front_mat="gunmetal", recess_mat="dark", pull_mat="brass", trim_mat="frame",
            )
            is_warn = (col_i == 1 and row_i == 4)
            b.status_bar_leds((cx - 0.10, -0.452 + pull, bz + 0.032), width=0.28, height=0.022, segments=6,
                              lit_count=5 if is_warn else 6, glow_mat="aw_emi_amber_warn" if is_warn else "aw_emi_emerald")
            b.box((cx + 0.14, -0.452 + pull, bz - 0.028), (0.18, 0.014, 0.030),
                  "aw_emi_amber_warn" if is_warn else "aw_emi_cyan_holo", bucket="raw")

    # Side mainframe heatsinks, lower intake breaker panel & optical braided patch looms!
    for sx in (-1.0, 1.0):
        t3.add_cooling_fin_heatsink_block(
            ad, center=(sx * 0.89, 0.08, 1.32), width=0.46, depth=0.075, height=0.72, fin_count=14,
            rot=(0.0, 0.0, sx * math.pi * 0.5), fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
        )
    t3.add_braided_hose_loom(
        ad, p0=(-0.18, -0.46, 1.44), p1=(-0.05, -0.56, 1.32),
        p2=(+0.05, -0.56, 1.28), p3=(+0.18, -0.46, 1.22),
        radius=0.010, strands=2, segs=16, ring_segs=8, n_clamps=2,
        hose_mat="aw_pipe_coolant_cyan", braid_mat="rubber", clamp_mat="chrome", accent_mat="brass",
    )
    t3.add_braided_hose_loom(
        ad, p0=(-0.18, -0.46, 0.98), p1=(-0.05, -0.56, 0.88),
        p2=(+0.05, -0.56, 0.84), p3=(+0.18, -0.46, 0.76),
        radius=0.010, strands=2, segs=16, ring_segs=8, n_clamps=2,
        hose_mat="aw_pipe_power_amber", braid_mat="rubber", clamp_mat="chrome", accent_mat="brass",
    )
    t3.add_industrial_toggle_breaker_panel(
        ad, center=(-0.46, -0.46, 0.30), width=0.38, height=0.14, depth=0.036,
        cols=5, rows=1, panel_mat="dark", frame_mat="brass", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_cyan",
    )
    t3.add_keypad_access_terminal(
        ad, center=(+0.46, -0.46, 0.30), width=0.16, height=0.18, depth=0.036,
        housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_green",
    )


def build_aw_sys_turret_capacitor_s3(b: AurelianBuilder) -> None:
    """14. Heavy S3 high-voltage naval weapons capacitor tower w/ 8 ceramic insulator cells, copper busbars & heatsinks."""
    ad = _aw_ad(b)
    _s3_cabinet_chassis(b, 1.90, 1.12, 2.72, accent="aw_accent_warning_ochre", status_glow="aw_emi_amber_warn")

    # 2 HEAVY TIERS x 4 MASSIVE RIBBED PEARL-CERAMIC HIGH-VOLTAGE CAPACITOR CELLS (8 cells!)
    for tier_i, tz in enumerate((0.74, 1.78)):
        b.box((0.0, 0.02, tz - 0.38), (1.56, 0.86, 0.08), "aw_int_charcoal_trim", bucket="heavy")
        for cx in (-0.54, -0.18, +0.18, +0.54):
            b.cylinder((cx, 0.06, tz), 0.142, 0.66, "aw_hull_pearl_titanium", segs=24, bucket="smooth")
            for rz in (-0.22, -0.07, +0.07, +0.22):
                b.ring((cx, 0.06, tz + rz), 0.164, 0.140, 0.036, "aw_hull_battleship_grey", segs=24, bucket="fine")
            b.box((cx, -0.095, tz), (0.042, 0.022, 0.52), "aw_emi_amber_warn" if tier_i == 0 else "aw_emi_reactor_gold", bucket="raw")
            b.cylinder((cx, 0.06, tz + 0.37), 0.048, 0.10, "aw_copper_coil", segs=16, bucket="mech")
        b.chamfer_box((0.0, 0.06, tz + 0.42), (1.36, 0.10, 0.055), cut=0.012, mat="aw_copper_coil", bucket="mech")
        for cx in (-0.54, -0.18, +0.18, +0.54):
            ad.hex_bolt_raw((cx, 0.06, tz + 0.452), radius=0.020, height=0.016, mat="brass", washer_mat="dark")

    # Twin heavy vertical copper inter-tier busbars + Tier-3 braided HV discharge looms & heatsinks!
    for sx in (-0.72, +0.72):
        b.box((sx, 0.06, 1.32), (0.065, 0.10, 1.38), "aw_copper_coil", bucket="mech")
        t3.add_braided_hose_loom(
            ad, p0=(sx, -0.10, 0.52), p1=(sx * 1.12, -0.34, 0.98),
            p2=(sx * 1.12, -0.34, 1.62), p3=(sx, -0.10, 2.18),
            radius=0.022, strands=2, segs=20, ring_segs=10, n_clamps=3,
            hose_mat="aw_pipe_power_amber", braid_mat="rubber", clamp_mat="chrome", accent_mat="brass",
        )
        t3.add_cooling_fin_heatsink_block(
            ad, center=(sx * 1.04, 0.24, 1.32), width=0.42, depth=0.10, height=0.62, fin_count=14,
            rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
        )

    # Front central safety caution crossbar w/ HIGH VOLTAGE stencil, guarded breaker panel, kV dial & throw-lever!
    b.chamfer_box((0.0, -0.48, 1.28), (1.58, 0.12, 0.24), cut=0.02, mat="aw_int_charcoal_trim", bucket="mech", axis="Y")
    b.stencil_quad((-0.44, -0.545, 1.28), 0.56, 0.16, region="high_voltage", facing="-Y")
    t3.add_industrial_toggle_breaker_panel(
        ad, center=(-0.02, -0.542, 1.28), width=0.28, height=0.18, depth=0.036,
        cols=4, rows=2, panel_mat="dark", frame_mat="hazard", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_amber",
    )
    b.pressure_gauge((+0.26, -0.535, 1.28), radius=0.064, glow_mat="aw_emi_amber_warn", rot=(math.pi * 0.5, 0.0, 0.0))
    b.box((+0.54, -0.52, 1.28), (0.18, 0.10, 0.22), "aw_hull_battleship_grey", bucket="mech")
    b.tube((+0.54, -0.56, 1.24), (+0.54, -0.68, 1.40), 0.018, "aw_chrome_rod", segs=12)
    b.cylinder((+0.54, -0.68, 1.40), 0.028, 0.14, "aw_accent_crimson", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    # Top twin opaque Fresnel HV charge-warning strobes
    for sx in (-0.64, +0.64):
        t3.add_fresnel_strobe_beacon(
            ad, center=(sx, -0.42, 2.52), radius=0.056, height=0.13, guard_posts=4,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )


def build_aw_sys_life_support_plant_s3(b: AurelianBuilder) -> None:
    """15. Multi-deck atmospheric scrubber & water reclamation plant w/ 4 tanks, flanged manifolds & separator cage (ZERO glass)."""
    ad = _aw_ad(b)
    _s3_cabinet_chassis(b, 2.10, 1.18, 2.72, accent="aw_emi_emerald", status_glow="aw_emi_emerald")

    # QUADRUPLE TALL PRESSURIZED PEARL-TITANIUM O2 / WATER RECLAMATION TANKS (Left & Right pairs!)
    for tx in (-0.64, -0.34, +0.34, +0.64):
        b.cylinder((tx, 0.12, 1.24), 0.128, 1.56, "aw_hull_pearl_titanium", segs=24, bucket="smooth")
        b.sphere((tx, 0.12, 2.02), 0.128, "aw_hull_pearl_titanium", u_segs=22, v_segs=14)
        b.sphere((tx, 0.12, 0.46), 0.128, "aw_hull_pearl_titanium", u_segs=22, v_segs=14)
        b.cylinder((tx, 0.12, 2.18), 0.044, 0.12, "aw_brass_fitting", segs=12, bucket="fine")
        for sz in (0.74, 1.24, 1.74):
            b.ring((tx, 0.12, sz), 0.144, 0.126, 0.056, "aw_hull_naval_slate", segs=24, bucket="mech")
        b.ring((tx, 0.12, 1.88), 0.134, 0.126, 0.085, "aw_emi_emerald" if abs(tx) < 0.5 else "aw_emi_cyan_holo", segs=24, bucket="raw")
        # Tier-3 Flanged top header elbows connecting tanks into overhead atmospheric bus!
        t3.add_flanged_pipe_elbow_manifold(
            ad, center=(tx, 0.12, 2.22), pipe_r=0.036, bend_r=0.11, angle_deg=90.0, bolt_count=6,
            rot=(0.0, 0.0, math.pi if tx > 0 else 0.0),
            pipe_mat="aw_pipe_coolant_cyan" if abs(tx) > 0.5 else "chrome",
            flange_mat="gunmetal", bolt_mat="brass",
        )

    # Central OPAQUE TITANIUM RIBBED PRESSURE-CAGE ATMOSPHERIC SEPARATOR (ZERO translucent glass!)
    b.cylinder((0.0, -0.10, 1.56), 0.088, 0.68, "aw_emi_emerald", segs=22, bucket="raw")
    for rz in (1.28, 1.42, 1.56, 1.70, 1.84):
        b.ring((0.0, -0.10, rz), 0.152, 0.118, 0.024, "aw_titanium_bare", segs=24, bucket="fine")
    for ci in range(6):
        ang = 2.0 * math.pi * ci / 6.0
        b.tube((math.cos(ang) * 0.142, -0.10 + math.sin(ang) * 0.142, 1.22),
               (math.cos(ang) * 0.142, -0.10 + math.sin(ang) * 0.142, 1.90), 0.008, "aw_chrome_rod", segs=8)
    for ez in (1.20, 1.92):
        t3.add_machined_anchor_flange(
            ad, center=(0.0, -0.10, ez), outer_r=0.195, inner_r=0.115, height=0.062,
            bolt_count=8, gusset_count=4, rot=(math.pi if ez > 1.5 else 0.0, 0.0, 0.0),
            mat="gunmetal", bolt_mat="brass",
        )
    # 4 replaceable pleated CO2 scrubber cartridges in lower center rack
    for cx in (-0.14, +0.14):
        for cz in (0.56, 0.92):
            b.cylinder((cx, -0.18, cz), 0.11, 0.28, "aw_hull_battleship_grey", segs=18, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
            b.grab_handle((cx, -0.34, cz), length=0.14, standoff=0.036, radius=0.008,
                          mat="aw_accent_champagne_bronze", base_mat="aw_int_charcoal_trim", rot=(-math.pi * 0.5, 0.0, 0.0))

    # Top recessed atmospheric telemetry MFD, twin rotary regulator handwheels, gauges & braided scrubber looms!
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(0.0, -0.48, 2.28), width=0.76, height=0.34, depth=0.068,
        tile="life_support", hood_depth=0.036,
        bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_green",
    )
    for gx, gcol in ((-0.54, "aw_emi_emerald"), (0.0, "aw_emi_cyan_holo"), (+0.54, "aw_emi_emerald")):
        b.pressure_gauge((gx, -0.46, 1.96 if gx != 0.0 else 1.12), radius=0.056, glow_mat=gcol, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_rotary_handwheel_valve(
        ad, center=(+0.54, -0.44, 1.24), radius=0.12, spokes=5, stem_h=0.13,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_blue", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass",
    )
    t3.add_rotary_handwheel_valve(
        ad, center=(-0.54, -0.44, 1.24), radius=0.12, spokes=5, stem_h=0.13,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="aw_pipe_coolant_cyan", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass",
    )
    for sx in (-1.0, 1.0):
        t3.add_braided_hose_loom(
            ad, p0=(sx * 0.64, 0.12, 2.24), p1=(sx * 0.42, -0.22, 2.34),
            p2=(sx * 0.22, -0.24, 2.12), p3=(sx * 0.12, -0.10, 1.94),
            radius=0.020, strands=2, segs=18, ring_segs=10, n_clamps=3,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )


def build_aw_sys_engine_control_console(b: AurelianBuilder) -> None:
    """16. Interactive dedicated Engine Room station: triple hooded MFDs, twin throttles, valves & SCRAM (ZERO glass!)."""
    ad = _aw_ad(b)

    # Sweeping naval-slate & battleship-grey angled engineering wrap-around pedestal (2.40m W x 1.18m D x 1.68m H, -Y front!)
    b.chamfer_box((0.0, 0.10, 0.44), (2.28, 0.92, 0.88), cut=0.08, mat="aw_int_slate_frame", bucket="heavy")
    b.chamfer_box((0.0, 0.06, 0.07), (2.40, 1.08, 0.14), cut=0.06, mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.box((0.0, -0.485, 0.07), (2.16, 0.022, 0.032), "aw_accent_champagne_bronze", bucket="fine")
    deck_pts = [(-0.56, 0.82), (+0.48, 0.82), (+0.48, 1.06), (-0.48, 0.94)]
    b.extrude_poly(deck_pts, 2.32, axis="X", center=(0.0, 0.04, 0.0), mat="aw_hull_battleship_grey", bucket="plate")
    b.tube((-1.12, -0.54, 0.88), (+1.12, -0.54, 0.88), 0.020, "aw_accent_champagne_bronze", segs=16)

    # Rear & Flank Tier-3 Details: Vent louvers, cable gland junctions, cooling heatsinks & braided telemetry looms!
    for sx in (-0.56, +0.56):
        t3.add_angled_louver_vent_grille(
            ad, center=(sx, +0.555, 0.46), width=0.82, height=0.52, depth=0.048,
            blade_count=9, angle_deg=30.0, rot=(0.0, 0.0, math.pi),
            frame_mat="dark", blade_mat="gunmetal", bolt_mat="brass",
        )
    for sx in (-1.0, 1.0):
        t3.add_cable_gland_junction_box(
            ad, center=(sx * 1.13, +0.10, 0.54), width=0.34, height=0.28, depth=0.085,
            glands_bottom=3, glands_side=1, rot=(0.0, 0.0, sx * math.pi * 0.5),
            box_mat="frame", lid_mat="gunmetal", gland_mat="brass", led_mat="emi_amber",
        )
        t3.add_braided_hose_loom(
            ad, p0=(sx * 1.14, +0.10, 0.38), p1=(sx * 1.14, +0.22, 0.24),
            p2=(sx * 1.08, +0.34, 0.16), p3=(sx * 0.96, +0.42, 0.12),
            radius=0.018, strands=2, segs=16, ring_segs=10, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )

    # ANGLED TRIPLE-SCREEN RECESSED DIAGNOSTIC WRAP (hooded bezels, soft-keys, rotary encoders & LEDs!)
    scr_specs = [
        (-0.74, -0.02, 1.30, 0.60, 0.40, "reactor_cathedral", +0.26, -0.18),
        (0.00,  +0.08, 1.32, 0.72, 0.44, "engine_telemetry",   0.00, -0.18),
        (+0.74, -0.02, 1.30, 0.60, 0.40, "cryo_thermal",      -0.26, -0.18),
    ]
    for sx, sy, sz, sw, sh, tile, yaw, tilt in scr_specs:
        b.push_tr((sx, sy, sz), (tilt, 0.0, yaw))
        t3.add_recessed_mfd_bezel_screen(
            ad, center=(0.0, 0.025, 0.0), width=sw + 0.08, height=sh + 0.08, depth=0.085,
            tile=tile, hood_depth=0.048,
            bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_cyan",
        )
        b.pop_xform()
    b.chamfer_box((0.0, 0.14, 1.60), (1.72, 0.16, 0.16), cut=0.02, mat="aw_hull_naval_slate", bucket="mech", axis="Y")
    b.mfd_quad((0.0, 0.056, 1.60), 1.56, 0.12, tile="cic_alert_ribbon", facing="-Y")

    # PHYSICAL TWIN HEAVY ENGINE-THROTTLE LEVERS ON ILLUMINATED DETENT QUADRANT!
    b.chamfer_box((0.0, -0.26, 0.96), (0.34, 0.36, 0.08), cut=0.016, mat="aw_int_charcoal_trim", bucket="mech")
    for ox, ang in ((-0.075, -24.0), (+0.075, -28.0)):
        b.box((ox, -0.26, 1.005), (0.026, 0.28, 0.022), "aw_armor_carbon", bucket="fine")
        b.push_tr((ox, -0.26, 0.99), (math.radians(ang), 0.0, 0.0))
        b.box((0.0, 0.0, 0.11), (0.024, 0.044, 0.22), "aw_chrome_rod", bucket="mech")
        b.cylinder((0.0, 0.0, 0.23), 0.026, 0.12, "aw_accent_champagne_bronze", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.pop_xform()
    b.box((-0.14, -0.26, 1.004), (0.018, 0.24, 0.014), "aw_emi_cyan_holo", bucket="raw")
    b.box((+0.14, -0.26, 1.004), (0.018, 0.24, 0.014), "aw_emi_amber_warn", bucket="raw")

    # GUARDED MASTER REACTOR SCRAM SWITCH BOX (OPEN METAL CAGE FLIP-GUARD — ZERO TRANSLUCENT GLASS!)
    b.chamfer_box((+0.44, -0.28, 0.97), (0.24, 0.22, 0.09), cut=0.014, mat="aw_accent_warning_ochre", bucket="mech")
    b.cylinder((+0.44, -0.28, 1.03), 0.056, 0.045, "aw_emi_crimson", segs=20, bucket="raw")
    b.ring((+0.44, -0.28, 1.022), 0.070, 0.056, 0.022, "aw_int_charcoal_trim", segs=20, bucket="fine")
    # Open tubular crimson/chrome hinged safety flip-guard hoop (replaces smoked glass!)
    b.push_tr((+0.44, -0.18, 1.02), (-0.45, 0.0, 0.0))
    for sx in (-0.085, +0.085):
        b.tube((sx, 0.0, 0.0), (sx, 0.0, 0.15), 0.008, "aw_accent_crimson", segs=10)
    b.tube((-0.085, 0.0, 0.15), (+0.085, 0.0, 0.15), 0.008, "aw_accent_crimson", segs=10)
    b.cylinder((0.0, 0.0, 0.0), 0.010, 0.18, "aw_chrome_rod", segs=10, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.pop_xform()

    # Tier-3 Guarded Engineering Breaker Panels & Reactor Auth Keypad on Desk Wings
    t3.add_industrial_toggle_breaker_panel(
        ad, center=(-0.56, -0.30, 0.965), width=0.40, height=0.22, depth=0.038,
        cols=5, rows=2, rot=(-math.pi * 0.5 + 0.22, 0.0, 0.0),
        panel_mat="dark", frame_mat="brass", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )
    t3.add_industrial_toggle_breaker_panel(
        ad, center=(+0.84, -0.28, 0.965), width=0.34, height=0.22, depth=0.038,
        cols=4, rows=2, rot=(-math.pi * 0.5 + 0.22, 0.0, 0.0),
        panel_mat="dark", frame_mat="brass", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_cyan",
    )
    t3.add_keypad_access_terminal(
        ad, center=(-0.94, -0.30, 0.960), width=0.16, height=0.22, depth=0.032,
        rot=(-math.pi * 0.5 + 0.22, 0.0, 0.0), housing_mat="gunmetal", recess_mat="dark",
        key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_green",
    )

    # TWIN PHYSICAL MANUAL COOLANT DUMP (Cyan) & FUEL CUTOFF (Crimson) TIER-3 ROTARY VALVE HANDWHEELS!
    t3.add_rotary_handwheel_valve(
        ad, center=(-0.88, -0.38, 0.56), radius=0.165, spokes=5, stem_h=0.14,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="aw_pipe_coolant_cyan", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass",
    )
    t3.add_rotary_handwheel_valve(
        ad, center=(+0.88, -0.38, 0.56), radius=0.165, spokes=5, stem_h=0.14,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass",
    )
    for gx, gcol in ((-0.46, "aw_emi_amber_warn"), (-0.24, "aw_emi_cyan_holo"), (+0.24, "aw_emi_cyan_holo"), (+0.46, "aw_emi_amber_warn")):
        b.pressure_gauge((gx, -0.44, 0.64), radius=0.058, glow_mat=gcol, rot=(math.pi * 0.5, 0.0, 0.0))
    b.stencil_quad((0.0, -0.445, 0.34), 0.78, 0.22, region="reactor_access", facing="-Y")


def build_aw_sys_capital_conduit_trunk_4m(b: AurelianBuilder) -> None:
    """17. Heavy 4.0m armored wall/ceiling triple-pipe capital Power+Cryo+Plasma trunk w/ meters & shutoff valves (ZERO glass!)."""
    ad = _aw_ad(b)

    b.box((0.0, -0.035, 0.0), (4.0, 0.07, 0.76), "aw_int_charcoal_trim", bucket="heavy")
    b.box((0.0, -0.072, 0.0), (3.92, 0.016, 0.68), "aw_hull_naval_slate", bucket="plate")

    # TRIPLE MASSIVE CAPITAL TRUNK PIPES + TIER-3 MULTI-STRAND BRAIDED DATA HARNESS!
    b.tube((-2.0, -0.17, +0.23), (+2.0, -0.17, +0.23), 0.072, "aw_pipe_power_amber", segs=20)
    b.tube((-2.0, -0.17,  0.00), (+2.0, -0.17,  0.00), 0.068, "aw_pipe_coolant_cyan", segs=20)
    b.tube((-2.0, -0.17, -0.23), (+2.0, -0.17, -0.23), 0.066, "aw_pipe_fuel_red", segs=20)
    t3.add_braided_hose_loom(
        ad, p0=(-1.96, -0.13, -0.34), p1=(-0.70, -0.19, -0.31),
        p2=(+0.70, -0.12, -0.35), p3=(+1.96, -0.13, -0.34),
        radius=0.018, strands=2, segs=24, ring_segs=10, n_clamps=5,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )

    # 5 Heavy Bolted Battleship-Grey Clamp Saddle Brackets w/ Brushed Champagne-Bronze Straps & Bolt Plates!
    for bx in (-1.78, -0.90, 0.0, +0.90, +1.78):
        b.chamfer_box((bx, -0.15, 0.0), (0.11, 0.28, 0.78), cut=0.022, mat="aw_hull_battleship_grey", bucket="heavy")
        b.box((bx, -0.285, 0.0), (0.068, 0.028, 0.72), "aw_accent_champagne_bronze", bucket="fine")
        for fz in (-0.33, +0.33):
            ad.hex_bolt_raw((bx, -0.302, fz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.013, height=0.010, mat="chrome", washer_mat="dark")

    # Inline OPAQUE SLOTTED BRASS/CHROME CRYO FLOW-METER CAGE (replaces translucent glass!)
    b.cylinder((-0.45, -0.17, 0.00), 0.052, 0.54, "aw_emi_cyan_holo", segs=20, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    for rx in (-0.64, -0.51, -0.38, -0.25):
        b.ring((rx, -0.17, 0.00), 0.092, 0.068, 0.024, "aw_titanium_bare", segs=20, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    for ai in range(4):
        ang = ai * math.pi * 0.5 + math.pi * 0.25
        b.tube((-0.72, -0.17 + math.cos(ang) * 0.082, math.sin(ang) * 0.082),
               (-0.18, -0.17 + math.cos(ang) * 0.082, math.sin(ang) * 0.082), 0.008, "aw_chrome_rod", segs=8)
    for fx in (-0.73, -0.17):
        t3.add_machined_anchor_flange(
            ad, center=(fx, -0.17, 0.00), outer_r=0.112, inner_r=0.068, height=0.048,
            bolt_count=6, gusset_count=0, rot=(0.0, math.pi * 0.5, 0.0), mat="brass", bolt_mat="chrome",
        )
    for sx in (-1.34, +1.34):
        b.cylinder((sx, -0.17, +0.23), 0.092, 0.14, "aw_int_charcoal_trim", segs=18, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((sx, -0.17, +0.23), 0.096, 0.036, "aw_emi_amber_warn", segs=18, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
        t3.add_cable_gland_junction_box(
            ad, center=(sx, -0.12, 0.00), width=0.24, height=0.18, depth=0.09,
            glands_bottom=2, glands_side=1, box_mat="frame", lid_mat="gunmetal", gland_mat="brass", led_mat="emi_cyan",
        )

    # Inline Dual Analog Pressure Meters, Flanged Branch Tap & Twin Tier-3 Manual Shutoff Valve Handwheels!
    t3.add_rotary_handwheel_valve(
        ad, center=(+0.46, -0.22, 0.00), radius=0.125, spokes=5, stem_h=0.13,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="aw_pipe_coolant_cyan", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass",
    )
    t3.add_rotary_handwheel_valve(
        ad, center=(+0.46, -0.22, -0.23), radius=0.125, spokes=5, stem_h=0.13,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass",
    )
    b.pressure_gauge((+0.46, -0.25, +0.23), radius=0.062, glow_mat="aw_emi_amber_warn", rot=(math.pi * 0.5, 0.0, 0.0))
    b.pressure_gauge((-0.45, -0.25, +0.23), radius=0.062, glow_mat="aw_emi_cyan_holo", rot=(math.pi * 0.5, 0.0, 0.0))

    b.box((-1.34, -0.255, -0.23), (0.52, 0.036, 0.18), "aw_int_charcoal_trim", bucket="fine")
    b.stencil_quad((-1.34, -0.276, -0.23), 0.46, 0.14, region="high_voltage", facing="-Y")
    b.box((+1.34, -0.255, -0.23), (0.52, 0.036, 0.18), "aw_int_charcoal_trim", bucket="fine")
    b.stencil_quad((+1.34, -0.276, -0.23), 0.46, 0.14, region="reactor_access", facing="-Y")


def build_aw_sys_breaker_switchboard_s3(b: AurelianBuilder) -> None:
    """18. Large walk-up S3 capital relay & circuit-breaker cabinet w/ hinged door, 6 fuses & Fresnel strobes (ZERO glass!)."""
    ad = _aw_ad(b)

    b.chamfer_box((0.0, -0.20, 0.06), (1.30, 0.40, 0.12), cut=0.03, mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.box((0.0, -0.08, 0.84), (1.24, 0.12, 1.54), "aw_armor_carbon", bucket="heavy")
    cab_out = [(-0.62, -0.76), (+0.62, -0.76), (+0.62, +0.76), (-0.62, +0.76)]
    cab_in  = [(-0.52, -0.64), (+0.52, -0.64), (+0.52, +0.64), (-0.52, +0.64)]
    b.hollow_frame_extrude(cab_out, cab_in, 0.30, axis="Y", center=(0.0, -0.23, 0.84),
                           mat="aw_hull_battleship_grey", bucket="heavy")
    cab_bezel = [(-0.55, -0.67), (+0.55, -0.67), (+0.55, +0.67), (-0.55, +0.67)]
    b.hollow_frame_extrude(cab_bezel, cab_in, 0.04, axis="Y", center=(0.0, -0.37, 0.84),
                           mat="aw_accent_champagne_bronze", bucket="fine")

    # Heavy horizontal machined copper main busbar rails top & bottom inside open recessed chamber!
    for bz in (0.60, 1.18):
        b.box((0.0, -0.20, bz), (0.96, 0.052, 0.072), "aw_copper_coil", bucket="mech")
        for bx in (-0.375, -0.225, -0.075, +0.075, +0.225, +0.375):
            ad.hex_bolt_raw((bx, -0.23, bz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.012, height=0.010, mat="brass", washer_mat="dark")

    # 6 PULL-OUT GLOWING HIGH-VOLTAGE CERAMIC/BRASS SLOTTED FUSE CARTRIDGES (ZERO translucent glass!)
    for idx in range(6):
        fx = -0.375 + idx * 0.15
        pull = -0.055 if idx in (3, 4) else 0.0
        glow = "aw_emi_crimson" if idx == 4 else ("aw_emi_amber_warn" if idx == 3 else "aw_emi_cyan_holo")
        led = "aw_emi_crimson" if idx == 4 else ("aw_emi_amber_warn" if idx == 3 else "aw_emi_emerald")
        # Glowing emissive fuse core + ribbed opaque ceramic/brass containment rings!
        b.cylinder((fx, -0.26 + pull, 0.89), 0.028, 0.40, glow, segs=16, bucket="raw")
        for rz in (0.76, 0.89, 1.02):
            b.ring((fx, -0.26 + pull, rz), 0.044, 0.030, 0.032, "aw_hull_pearl_titanium", segs=16, bucket="fine")
        for sx_bar in (-0.036, +0.036):
            b.tube((fx + sx_bar, -0.26 + pull, 0.68), (fx + sx_bar, -0.26 + pull, 1.10), 0.005, "aw_brass_fitting", segs=8)
        for cz in (0.65, 1.13):
            b.cylinder((fx, -0.26 + pull, cz), 0.048, 0.076, "aw_brass_fitting", segs=16, bucket="fine")
        b.grab_handle((fx, -0.305 + pull, 0.89), length=0.085, standoff=0.036, radius=0.008,
                      mat="aw_accent_warning_ochre", base_mat="aw_int_charcoal_trim", rot=(-math.pi * 0.5, 0.0, math.pi * 0.5))
        b.box((fx, -0.22, 1.32), (0.078, 0.024, 0.038), led, bucket="raw")

    # Lower master disconnect throw-bar switch, guarded relay breaker bank & analog bus voltage gauge!
    b.box((0.0, -0.21, 0.38), (0.86, 0.08, 0.16), "aw_int_slate_frame", bucket="mech")
    t3.add_industrial_toggle_breaker_panel(
        ad, center=(-0.24, -0.25, 0.38), width=0.34, height=0.14, depth=0.032,
        cols=5, rows=1, panel_mat="dark", frame_mat="brass", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_green",
    )
    b.tube((+0.02, -0.26, 0.38), (+0.18, -0.26, 0.38), 0.016, "aw_chrome_rod", segs=12)
    b.cylinder((+0.10, -0.33, 0.44), 0.022, 0.18, "aw_accent_crimson", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.pressure_gauge((+0.34, -0.26, 0.38), radius=0.060, glow_mat="aw_emi_amber_warn", rot=(math.pi * 0.5, 0.0, 0.0))

    # HINGED ARMORED CABINET DOOR SWUNG CLEANLY OPEN 142 DEG TO LEFT w/ TIER-3 KNUCKLE HINGES & COMPRESSION LATCH!
    b.push_tr((-0.61, -0.38, 0.84), (0.0, 0.0, math.radians(-142.0)))
    b.chamfer_box((0.58, -0.024, 0.0), (1.16, 0.048, 1.38), cut=0.035, mat="aw_hull_naval_slate", bucket="plate", axis="Y")
    b.box((0.58, -0.050, 0.0), (1.06, 0.014, 1.28), "aw_accent_champagne_bronze", bucket="fine")
    b.chamfer_box((0.58, -0.056, 0.0), (0.98, 0.018, 1.20), cut=0.025, mat="aw_hull_battleship_grey", bucket="plate", axis="Y")
    b.stencil_quad((0.58, -0.070, 0.24), 0.82, 0.25, region="high_voltage", facing="-Y")
    b.stencil_quad((0.58, -0.070, -0.44), 0.86, 0.14, region="hazard_chevrons", facing="-Y")
    t3.add_compression_latch_handle(
        ad, center=(1.00, -0.065, 0.0), width=0.14, height=0.22, depth=0.036,
        housing_mat="dark", paddle_mat="hazard", pin_mat="chrome",
    )
    t3.add_angled_louver_vent_grille(
        ad, center=(0.58, -0.062, -0.14), width=0.68, height=0.24, depth=0.034,
        blade_count=6, angle_deg=30.0, frame_mat="dark", blade_mat="frame", bolt_mat="brass",
    )
    b.pop_xform()
    for hz in (0.36, 0.84, 1.32):
        t3.add_hinge_knuckle_pin(
            ad, center=(-0.615, -0.38, hz), length=0.18, leaf_w=0.055, leaf_t=0.012,
            knuckle_r=0.016, knuckles=5, mat="gunmetal", pin_mat="chrome",
        )

    # TOP DUAL OPAQUE FRESNEL FAULT STROBE BEACONS + HEAVY COLOR-CODED CONDUIT FEED GLANDS & BRAIDED LOOM!
    for sx, smat in ((-0.44, "emi_amber"), (+0.44, "emi_red")):
        t3.add_fresnel_strobe_beacon(
            ad, center=(sx, -0.22, 1.59), radius=0.068, height=0.17, guard_posts=4,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat=smat,
        )
    for gx, gmat in ((-0.20, "aw_pipe_power_amber"), (0.0, "aw_pipe_power_amber"), (+0.20, "aw_pipe_coolant_cyan")):
        b.cylinder((gx, -0.18, 1.68), 0.044, 0.18, gmat, segs=16, bucket="smooth")
        b.cylinder((gx, -0.18, 1.61), 0.056, 0.048, "aw_brass_fitting", segs=8, bucket="fine")
    t3.add_braided_hose_loom(
        ad, p0=(+0.62, -0.20, 1.34), p1=(+0.68, -0.26, 0.96),
        p2=(+0.68, -0.26, 0.56), p3=(+0.62, -0.20, 0.24),
        radius=0.016, strands=2, segs=18, ring_segs=10, n_clamps=3,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )


SYSTEMS_BUILDERS: dict[str, tuple[Callable[[AurelianBuilder], None], dict]] = {
    "aw_sys_reactor_cathedral_s3":    (build_aw_sys_reactor_cathedral_s3,    {"category": "2_systems", "size_m": [3.60, 3.74, 6.20], "bay": "PowerPlant"}),
    "aw_sys_shield_array_s3":         (build_aw_sys_shield_array_s3,         {"category": "2_systems", "size_m": [2.24, 1.24, 2.75], "bay": "Shield"}),
    "aw_sys_cryo_chiller_bank_s3":    (build_aw_sys_cryo_chiller_bank_s3,    {"category": "2_systems", "size_m": [2.24, 1.24, 2.75], "bay": "Cooler"}),
    "aw_sys_jump_drive_cathedral_s3": (build_aw_sys_jump_drive_cathedral_s3, {"category": "2_systems", "size_m": [2.52, 2.34, 4.40], "bay": "JumpDrive"}),
    "aw_sys_cic_server_bank_s3":      (build_aw_sys_cic_server_bank_s3,      {"category": "2_systems", "size_m": [1.99, 1.06, 2.72], "bay": "Avionics"}),
    "aw_sys_turret_capacitor_s3":     (build_aw_sys_turret_capacitor_s3,     {"category": "2_systems", "size_m": [2.04, 1.26, 2.72], "bay": "Capacitor"}),
    "aw_sys_life_support_plant_s3":   (build_aw_sys_life_support_plant_s3,   {"category": "2_systems", "size_m": [2.24, 1.18, 2.72], "bay": "LifeSupport"}),
    "aw_sys_engine_control_console":  (build_aw_sys_engine_control_console,  {"category": "2_systems", "size_m": [2.40, 1.24, 1.68], "bay": "Engine"}),
    "aw_sys_capital_conduit_trunk_4m":(build_aw_sys_capital_conduit_trunk_4m,{"category": "2_systems", "size_m": [4.00, 0.44, 0.78], "bay": "Conduit"}),
    "aw_sys_breaker_switchboard_s3":  (build_aw_sys_breaker_switchboard_s3,  {"category": "2_systems", "size_m": [2.18, 1.04, 1.77], "bay": "Junction"}),
}
