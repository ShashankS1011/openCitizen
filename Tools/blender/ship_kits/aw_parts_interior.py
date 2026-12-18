"""Aurelian Works & Concord Naval Yards — Category 1: Wide Multi-Deck Naval Interior Architecture (8 Parts).

Tier-3 AAA Nanite Architecture (`tier3_detail_lib.py` + Aurelian Luxury-Naval Palette):
  - 100% Opaque Nanite-Safe Geometry (ZERO translucent glass slots!)
  - Exact 4.00m snap grid, grounded floor contact (`Z = 0.00 m`), and ±3% bounding-box parity

Canonical Naval Capital / Corvette Metric Snap Grid:
  - Longitudinal bay pitch : 4.00 m along X (x in [-2.00, +2.00])
  - Wide naval corridor    : 4.00 m clear width along Y (y in [-2.00, +2.00])
  - Wall datum plane       : local Y = 0.00 m facing -Y (structure extends into +Y to +0.46 m)
  - Walkable deck plane    : Z = 0.00 m (sub-floor conduit trench extends down to Z = -0.28 m)
  - Clear deck height      : Z = 3.20 m (coffered vaulted ceiling crown arches cleanly above walls)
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


def _aw_wall_skeleton_4m(b: AurelianBuilder, height: float = 3.20, include_center_rib: bool = True) -> None:
    """Shared 4.0m Aurelian Works sculptural curved-arch wall rib & recessed architectural cove skeleton."""
    ad = _aw_ad(b)
    # Rear pressure-hull structural backing plate
    b.box((0.0, 0.39, height * 0.5), (4.0, 0.14, height), "aw_armor_carbon", bucket="heavy")
    # Sculpted curved-profile deep naval-slate armored baseboard kickplate w/ recessed shadow toe-kick
    kick_pts = [(0.08, 0.0), (0.42, 0.0), (0.42, 0.42), (0.14, 0.42), (0.04, 0.24), (0.04, 0.06)]
    b.extrude_poly(kick_pts, 4.0, axis="X", center=(0.0, 0.0, 0.0), mat="aw_int_slate_frame", bucket="heavy")
    b.box((0.0, 0.045, 0.235), (3.84, 0.022, 0.038), "aw_accent_champagne_bronze", bucket="fine")
    t3.add_rivet_seam_strip(
        ad, p0=(-1.88, 0.042, 0.12), p1=(+1.88, 0.042, 0.12),
        width=0.042, thick=0.008, pitch=0.18, rivet_r=0.005, up=(0.0, -1.0, 0.0),
        strip_mat="gunmetal", rivet_mat="brass",
    )

    # Upper sculptural overhanging curved cornice arch + architectural coping trim at Z = 2.60..3.20
    haunch_pts = [(0.12, 2.62), (0.42, 2.62), (0.42, height), (-0.06, height), (-0.04, 2.86), (0.04, 2.68)]
    b.extrude_poly(haunch_pts, 4.0, axis="X", center=(0.0, 0.0, 0.0), mat="aw_int_slate_frame", bucket="heavy")
    b.box((0.0, 0.145, 2.610), (3.72, 0.055, 0.026), "aw_emi_warm_cove", bucket="raw")
    b.box((0.0, 0.064, 2.645), (3.84, 0.046, 0.048), "aw_accent_champagne_bronze", bucket="mech")
    t3.add_architectural_coping_drip_trim(
        ad, center=(0.0, 0.08, 2.74), length=3.86, width=0.20, height=0.085, joints=3,
        coping_mat="frame", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
    )

    # Sweeping curved sculpted structural arch-ribs at X = -1.90, (0.0), +1.90!
    rib_prof = [
        (-0.02, 0.00), (0.40, 0.00), (0.40, height), (-0.08, height),
        (-0.09, 2.74), (-0.02, 2.46), (0.04, 2.12), (0.06, 1.50), (0.04, 0.82), (-0.02, 0.38),
    ]
    rib_xs = (-1.90, 0.0, 1.90) if include_center_rib else (-1.90, 1.90)
    for rx in rib_xs:
        w_rib = 0.22 if abs(rx) > 1.0 else 0.26
        b.extrude_poly(rib_prof, w_rib, axis="X", center=(rx, 0.0, 0.0), mat="aw_int_slate_frame", bucket="heavy")
        b.chamfer_box((rx, 0.048, 1.48), (w_rib * 0.42, 0.032, 1.96), cut=0.012, mat="aw_accent_champagne_bronze", bucket="mech", axis="Y")
        b.box((rx, 0.030, 1.48), (w_rib * 0.16, 0.014, 1.80), "aw_int_charcoal_trim", bucket="fine")
        t3.add_rivet_seam_strip(
            ad, p0=(rx, 0.028, 0.48), p1=(rx, 0.028, 2.42),
            width=w_rib * 0.34, thick=0.008, pitch=0.18, rivet_r=0.005, up=(0.0, -1.0, 0.0),
            strip_mat="brass", rivet_mat="chrome",
        )


def build_aw_int_naval_corridor_wall_4m(b: AurelianBuilder) -> None:
    """1. Grand 4.0m Aurelian Works sculpted pearl-titanium & naval-slate corridor wall bay w/ champagne-bronze trim."""
    ad = _aw_ad(b)
    _aw_wall_skeleton_4m(b, height=3.20, include_center_rib=True)

    # Twin sweeping 1.66m architectural bays (Left X=-0.95, Right X=+0.95)
    for bay_i, bx in enumerate((-0.95, +0.95)):
        # Sculpted Warm Pearl-Titanium upper & lower architectural cladding panels!
        b.chamfer_box((bx, 0.20, 2.08), (1.56, 0.12, 0.78), cut=0.042, mat="aw_int_pearl_panel", bucket="plate", axis="Y")
        b.chamfer_box((bx, 0.22, 1.02), (1.56, 0.12, 1.12), cut=0.042, mat="aw_int_pearl_panel", bucket="plate", axis="Y")
        # Deep Naval Teal acoustic mid-belt accent strip framed by champagne-bronze horizontal fillets!
        b.box((bx, 0.145, 1.63), (1.58, 0.045, 0.105), "aw_accent_deep_teal", bucket="mech")
        for dz in (-0.058, +0.058):
            b.box((bx, 0.125, 1.63 + dz), (1.56, 0.022, 0.018), "aw_accent_champagne_bronze", bucket="fine")

        # Tier-3 Recessed armored maintenance hatch w/ hex bolt plate, heavy knuckle hinges & compression paddle latch!
        b.box((bx, 0.185, 0.96), (1.06, 0.08, 0.76), "aw_int_charcoal_trim", bucket="mech")
        t3.add_recessed_hex_bolt_plate(
            ad, center=(bx, 0.155, 0.96), width=0.98, height=0.68, thick=0.022,
            cols=3, rows=2, bolt_r=0.010, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="brass",
        )
        for hz in (0.76, 1.16):
            t3.add_hinge_knuckle_pin(
                ad, center=(bx - 0.50, 0.140, hz), length=0.18, leaf_w=0.055, leaf_t=0.012,
                knuckle_r=0.014, knuckles=5, mat="gunmetal", pin_mat="chrome",
            )
        t3.add_compression_latch_handle(
            ad, center=(bx + 0.36, 0.130, 0.96), width=0.14, height=0.20, depth=0.036,
            housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
        )
        # Compact utility cable gland junction box beside hatch
        t3.add_cable_gland_junction_box(
            ad, center=(bx - 0.62, 0.125, 0.96), width=0.18, height=0.24, depth=0.068,
            glands_bottom=2, glands_side=1, box_mat="frame", lid_mat="gunmetal",
            gland_mat="brass", led_mat="emi_green" if bay_i == 0 else "emi_cyan",
        )

        # Status placard & micro-telemetry LED bar
        reg = "aurelian_fleet" if bay_i == 0 else "deck_01_cic"
        b.stencil_quad((bx - 0.06, 0.124, 0.76), 0.52, 0.15, region=reg, facing="-Y")
        b.status_bar_leds((bx - 0.06, 0.126, 1.18), width=0.30, height=0.032, segments=6, lit_count=6, glow_mat="aw_emi_emerald")

        # Upper bay: Tier-3 angled louver vent grilles flanking a hooded recessed corridor diagnostic MFD!
        for sx in (-0.50, 0.50):
            t3.add_angled_louver_vent_grille(
                ad, center=(bx + sx, 0.145, 2.08), width=0.46, height=0.40, depth=0.052,
                blade_count=8, angle_deg=30.0, frame_mat="dark", blade_mat="frame", bolt_mat="brass",
            )
        t3.add_recessed_mfd_bezel_screen(
            ad, center=(bx, 0.140, 2.08), width=0.38, height=0.40, depth=0.056,
            tile="officers_console" if bay_i == 0 else "life_support", hood_depth=0.034,
            bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_cyan",
        )

        # Brushed champagne-bronze zero-G corridor safety handrail along waist height!
        b.grab_handle((bx, 0.110, 1.44), length=1.22, standoff=0.075, radius=0.016,
                      mat="aw_accent_champagne_bronze", base_mat="aw_int_slate_frame", rot=(-math.pi * 0.5, 0.0, 0.0))

    # Concealed upper distribution trunks + overhead braided conduit looms tucked inside service channel (Z = 2.84..3.02)
    b.tube((-1.98, 0.22, 2.86), (1.98, 0.22, 2.86), 0.034, "aw_pipe_power_amber", segs=14)
    b.tube((-1.98, 0.28, 2.98), (1.98, 0.28, 2.98), 0.030, "aw_pipe_coolant_cyan", segs=14)
    t3.add_braided_hose_loom(
        ad, p0=(-1.92, 0.18, 2.94), p1=(-0.64, 0.14, 2.86),
        p2=(+0.64, 0.14, 2.86), p3=(+1.92, 0.18, 2.94),
        radius=0.018, strands=2, segs=22, ring_segs=10, n_clamps=4,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )

    b.add_socket("wall_left", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    b.add_socket("wall_right", (+2.0, 0.0, 0.0), (+1.0, 0.0, 0.0))


def build_aw_int_armored_blast_bulkhead_4m(b: AurelianBuilder) -> None:
    """2. Heavy twin-leaf hydraulic armored capital pressure bulkhead door w/ DECK 01 // CIC placard & override crank."""
    ad = _aw_ad(b)

    # Spans wide 4.0m naval corridor along Y (Y in [-2.28, +2.28]), passage through X (X in [-0.29, +0.29]), Z in [0, 3.30]
    outer = [(-2.28, 0.0), (2.28, 0.0), (2.28, 2.66), (1.58, 3.30), (-1.58, 3.30), (-2.28, 2.66)]
    inner = [(-1.18, 0.05), (1.18, 0.05), (1.18, 2.12), (0.78, 2.54), (-0.78, 2.54), (-1.18, 2.12)]
    b.hollow_frame_extrude(outer, inner, 0.54, axis="X", center=(0.0, 0.0, 0.0), mat="aw_int_slate_frame", bucket="heavy")

    jamb_out = [(-1.32, 0.05), (1.32, 0.05), (1.32, 2.20), (0.86, 2.66), (-0.86, 2.66), (-1.32, 2.20)]
    b.hollow_frame_extrude(jamb_out, inner, 0.60, axis="X", center=(0.0, 0.0, 0.0), mat="aw_hull_battleship_grey", bucket="mech")

    # Warm pearl-titanium flanking bulkhead armor cheek facings + Tier-3 recessed bolt plates & gussets
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.chamfer_box((sx * 0.27, sy * 1.74, 1.38), (0.06, 0.72, 2.18), cut=0.03, mat="aw_int_pearl_panel", bucket="plate", axis="X")
            b.box((sx * 0.305, sy * 1.40, 1.38), (0.018, 0.042, 2.02), "aw_accent_champagne_bronze", bucket="fine")
            t3.add_recessed_hex_bolt_plate(
                ad, center=(sx * 0.302, sy * 1.78, 0.52), width=0.44, height=0.34, thick=0.018,
                cols=2, rows=2, bolt_r=0.010, rot=(0.0, sx * math.pi * 0.5, 0.0),
                plate_mat="gunmetal", bolt_mat="brass",
            )
            t3.add_recessed_hex_bolt_plate(
                ad, center=(sx * 0.302, sy * 1.78, 2.08), width=0.44, height=0.34, thick=0.018,
                cols=2, rows=2, bolt_r=0.010, rot=(0.0, sx * math.pi * 0.5, 0.0),
                plate_mat="gunmetal", bolt_mat="brass",
            )

    # Heavy threshold deck sill + Tier-3 overhead & threshold sliding door tracks with pressure seals!
    b.box((0.0, 0.0, 0.025), (0.62, 2.44, 0.050), "aw_int_charcoal_trim", bucket="mech")
    b.stencil_quad((0.0, 0.0, 0.052), 2.24, 0.18, region="hazard_chevrons", facing="+Z", yaw_z=math.pi * 0.5)
    t3.add_sliding_door_track_and_seal(
        ad, center=(0.0, 0.0, 2.52), length=2.36, track_w=0.22, track_h=0.085, is_overhead=True,
        rot=(0.0, 0.0, math.pi * 0.5), track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="brass",
    )

    # Twin heavy partially retracted hydraulic armored blast leaves protruding cleanly into opening!
    for sy in (-1.0, 1.0):
        ly = sy * 1.06
        b.chamfer_box((0.0, ly, 1.28), (0.24, 0.54, 2.38), cut=0.032, mat="aw_hull_battleship_grey", bucket="heavy")
        b.box((0.0, ly - sy * 0.16, 1.28), (0.265, 0.095, 2.14), "aw_int_charcoal_trim", bucket="mech")
        for dz in (0.48, 0.96, 1.44, 1.92):
            b.chamfer_box((0.0, ly - sy * 0.28, dz), (0.14, 0.11, 0.22), cut=0.018, mat="aw_titanium_bare", bucket="mech")
            b.box((0.0, ly - sy * 0.335, dz), (0.15, 0.018, 0.045), "aw_accent_warning_ochre", bucket="fine")
        for sx in (-1.0, 1.0):
            b.box((sx * 0.126, ly - sy * 0.08, 1.28), (0.016, 0.065, 2.02), "aw_accent_warning_ochre", bucket="fine")
            b.box((sx * 0.126, ly - sy * 0.01, 1.28), (0.016, 0.022, 2.02), "aw_accent_champagne_bronze", bucket="fine")
            t3.add_rivet_seam_strip(
                ad, p0=(sx * 0.126, ly + sy * 0.06, 0.24), p1=(sx * 0.126, ly + sy * 0.06, 2.32),
                width=0.044, thick=0.008, pitch=0.14, rivet_r=0.005, up=(sx, 0.0, 0.0),
                strip_mat="gunmetal", rivet_mat="chrome",
            )
        # Overhead exposed Tier-3 telescoping chrome hydraulic door-drive pistons tucked into upper header!
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(0.0, sy * 1.88, 2.78), p1=(0.0, sy * 0.92, 2.78), barrel_r=0.044,
            extend_frac=0.48, stages=2, barrel_mat="frame", collar_mat="brass", rod_mat="chrome",
        )

    # BOTH FACES (-X and +X): DECK 01 // CIC placard, Fresnel beacons, hooded MFD, keypad & rotary override wheel!
    for sx in (-1.0, 1.0):
        face_str = "+X" if sx > 0 else "-X"
        yaw_face = math.pi * 0.5 if sx > 0 else -math.pi * 0.5
        b.chamfer_box((sx * 0.31, 0.0, 2.94), (0.12, 1.46, 0.38), cut=0.028, mat="aw_int_charcoal_trim", bucket="mech", axis="X")
        b.box((sx * 0.355, 0.0, 2.94), (0.024, 1.38, 0.32), "aw_accent_champagne_bronze", bucket="fine")
        b.stencil_quad((sx * 0.372, 0.0, 2.94), 1.24, 0.28, region="deck_01_cic", facing=face_str)
        # Dual opaque Fresnel pressure-seal status beacons flanking placard
        for sy in (-0.86, 0.86):
            t3.add_fresnel_strobe_beacon(
                ad, center=(sx * 0.30, sy, 2.94), radius=0.056, height=0.12, guard_posts=4,
                rot=(0.0, sx * math.pi * 0.5, 0.0), base_mat="gunmetal", cage_mat="dark",
                reflector_mat="chrome", emitter_mat="emi_green",
            )
        # Left pier: Recessed MFD bezel screen + biometric keypad access terminal!
        t3.add_recessed_mfd_bezel_screen(
            ad, center=(sx * 0.32, -1.58, 1.48), width=0.34, height=0.28, depth=0.060,
            tile="officers_console", hood_depth=0.032, rot=(0.0, 0.0, yaw_face),
            bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_green",
        )
        t3.add_keypad_access_terminal(
            ad, center=(sx * 0.33, -1.58, 1.12), width=0.18, height=0.28, depth=0.052,
            rot=(0.0, 0.0, yaw_face), housing_mat="gunmetal", recess_mat="dark",
            key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_green",
        )
        # Right pier: Heavy Tier-3 rotary manual hydraulic pressure override handwheel + analog pressure dial + breaker box!
        b.chamfer_box((sx * 0.30, +1.56, 1.24), (0.10, 0.42, 0.62), cut=0.02, mat="aw_int_charcoal_trim", bucket="mech", axis="X")
        t3.add_rotary_handwheel_valve(
            ad, center=(sx * 0.33, +1.56, 1.14), radius=0.145, spokes=5, stem_h=0.12,
            rot=(0.0, sx * math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal",
            stem_mat="chrome", nut_mat="brass",
        )
        b.pressure_gauge((sx * 0.355, +1.56, 1.44), radius=0.055, glow_mat="aw_emi_cyan_holo", rot=(0.0, sx * math.pi * 0.5, 0.0))

    b.add_socket("door_fore", (+0.29, 0.0, 0.0), (+1.0, 0.0, 0.0))
    b.add_socket("door_aft", (-0.29, 0.0, 0.0), (-1.0, 0.0, 0.0))


def build_aw_int_naval_deck_grate_4m(b: AurelianBuilder) -> None:
    """3. Heavy 4.0m x 4.0m machined titanium naval deck plating w/ recessed central capital cable trench & grating."""
    ad = _aw_ad(b)

    # Sub-floor dark armored hull keel pan (Z in [-0.28, -0.22])
    b.box((0.0, 0.0, -0.25), (4.0, 4.0, 0.06), "aw_armor_carbon", bucket="heavy")

    # Outer Port & Starboard heavy machined titanium walkways (|Y| in [0.76, 2.00], top flush at Z = 0.00!)
    for sy in (-1.0, 1.0):
        for tx in (-1.0, +1.0):
            b.chamfer_box((tx, sy * 1.38, -0.055), (1.96, 1.20, 0.11), cut=0.022, mat="aw_deck_titanium_plate", bucket="plate")
            b.chamfer_box((tx, sy * 1.42, -0.006), (1.58, 0.64, 0.016), cut=0.025, mat="aw_hull_battleship_grey", bucket="fine")
            b.box((tx, sy * 0.80, -0.006), (1.94, 0.068, 0.022), "aw_accent_champagne_bronze", bucket="fine")
            b.box((tx, sy * 0.745, -0.024), (1.76, 0.022, 0.020), "aw_int_charcoal_trim", bucket="fine")
            # Flush Tier-3 deck tie-down D-ring recesses + flush bolted deck service plates!
            for fx in (tx - 0.68, tx + 0.68):
                t3.add_tie_down_d_ring_recess(
                    ad, center=(fx, sy * 1.06, -0.002), size=0.20, depth=0.036, ring_r=0.052,
                    pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
                )
            t3.add_recessed_hex_bolt_plate(
                ad, center=(tx, sy * 1.72, -0.012), width=0.52, height=0.28, thick=0.014,
                cols=3, rows=2, bolt_r=0.009, plate_mat="gunmetal", bolt_mat="brass",
            )
        # Trench retaining steel side wall stringers + riveted brass curb strips
        b.box((0.0, sy * 0.75, -0.14), (4.0, 0.06, 0.22), "aw_int_slate_frame", bucket="heavy")
        t3.add_rivet_seam_strip(
            ad, p0=(-1.94, sy * 0.80, -0.008), p1=(+1.94, sy * 0.80, -0.008),
            width=0.044, thick=0.007, pitch=0.18, rivet_r=0.005, up=(0.0, 0.0, 1.0),
            strip_mat="brass", rivet_mat="chrome",
        )

    # Structural steel trench cross-joists every 0.80m
    for jx in (-1.60, -0.80, 0.0, 0.80, 1.60):
        b.box((jx, 0.0, -0.21), (0.08, 1.46, 0.06), "aw_int_charcoal_trim", bucket="mech")

    # RECESSED CENTRAL CAPITAL CONDUIT TRENCH (|Y| < 0.72, Z in [-0.21, -0.05]):
    for sy in (-1.0, 1.0):
        b.tube((-2.0, sy * 0.50, -0.12), (2.0, sy * 0.50, -0.12), 0.056, "aw_pipe_power_amber", segs=18)
        b.box((0.0, sy * 0.50, -0.064), (3.88, 0.016, 0.010), "aw_emi_amber_warn", bucket="raw")
        b.tube((-2.0, sy * 0.24, -0.125), (2.0, sy * 0.24, -0.125), 0.048, "aw_pipe_coolant_cyan", segs=18)
        b.box((0.0, sy * 0.24, -0.075), (3.88, 0.014, 0.010), "aw_emi_cyan_holo", bucket="raw")
        # Tier-3 braided telemetry cable looms snaking along the sub-floor conduit trench!
        t3.add_braided_hose_loom(
            ad, p0=(-1.96, sy * 0.37, -0.15), p1=(-0.66, sy * 0.33, -0.13),
            p2=(+0.66, sy * 0.41, -0.13), p3=(+1.96, sy * 0.37, -0.15),
            radius=0.018, strands=2, segs=20, ring_segs=10, n_clamps=4,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
    b.tube((-2.0, 0.0, -0.13), (2.0, 0.0, -0.13), 0.062, "aw_pipe_fuel_red", segs=20)
    b.box((0.0, 0.0, -0.066), (3.88, 0.018, 0.010), "aw_emi_reactor_gold", bucket="raw")
    for cx in (-1.35, -0.45, 0.45, 1.35):
        b.box((cx, 0.0, -0.12), (0.075, 1.32, 0.045), "aw_titanium_bare", bucket="fine")

    # TRUE 3D HEAVY OPEN-BAR TIER-3 DECK CABLE TRENCH GRATE FRAMES flush at Z = 0.00 m!
    for gx in (-1.0, +1.0):
        t3.add_grated_trench_frame(
            ad, center=(gx, 0.0, -0.036), length=1.96, width=1.44, depth=0.068, bar_pitch=0.085,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="brass",
        )


def build_aw_int_vaulted_ceiling_bay_4m(b: AurelianBuilder) -> None:
    """4. Coffered 4.0m multi-rib naval ceiling vault w/ warm luminaire bars, overhead braided conduits & fire nozzles."""
    ad = _aw_ad(b)

    # Outer upper structural hull deck-above slab
    b.box((0.0, 0.0, 3.44), (4.0, 4.44, 0.12), "aw_armor_carbon", bucket="heavy")

    # Side angled ceiling haunch coffers transitioning down to meet corridor walls at Y = +/-2.00, Z = 2.62
    for sy in (-1.0, 1.0):
        haunch = [(sy * 2.24, 2.62), (sy * 2.00, 2.62), (sy * 1.38, 3.20), (sy * 2.24, 3.38)]
        b.extrude_poly(haunch, 4.0, axis="X", center=(0.0, 0.0, 0.0), mat="aw_int_slate_frame", bucket="heavy")
        for cx in (-0.95, +0.95):
            b.box((cx, sy * 1.72, 2.93), (1.58, 0.78, 0.055), "aw_int_pearl_panel", bucket="plate", rot=(-sy * 0.75, 0.0, 0.0))
            # Tier-3 overhead inspection plates & architectural drip coping along haunch cornice
            t3.add_recessed_hex_bolt_plate(
                ad, center=(cx, sy * 1.70, 2.91), width=0.52, height=0.28, thick=0.016,
                cols=3, rows=2, bolt_r=0.008, rot=(math.pi - sy * 0.75, 0.0, 0.0),
                plate_mat="gunmetal", bolt_mat="brass",
            )
        # Exposed twin insulated overhead cryo-coolant & power headers + Tier-3 braided ceiling conduit looms!
        b.tube((-2.0, sy * 1.48, 3.04), (2.0, sy * 1.48, 3.04), 0.052, "aw_pipe_coolant_cyan" if sy > 0 else "aw_pipe_power_amber", segs=16)
        b.tube((-2.0, sy * 1.26, 3.16), (2.0, sy * 1.26, 3.16), 0.040, "aw_hull_pearl_titanium", segs=16)
        t3.add_braided_hose_loom(
            ad, p0=(-1.96, sy * 1.36, 3.10), p1=(-0.66, sy * 1.30, 3.06),
            p2=(+0.66, sy * 1.30, 3.06), p3=(+1.96, sy * 1.36, 3.10),
            radius=0.018, strands=2, segs=22, ring_segs=10, n_clamps=4,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
        # Continuous recessed linear warm-white luminaire trough bars + coping trim!
        b.box((0.0, sy * 0.88, 3.24), (3.76, 0.16, 0.036), "aw_int_charcoal_trim", bucket="mech")
        b.box((0.0, sy * 0.88, 3.218), (3.66, 0.105, 0.018), "aw_emi_warm_cove", bucket="raw")
        b.box((0.0, sy * 0.99, 3.222), (3.74, 0.024, 0.028), "aw_accent_champagne_bronze", bucket="fine")
        t3.add_architectural_coping_drip_trim(
            ad, center=(0.0, sy * 1.12, 3.22), length=3.80, width=0.16, height=0.068, joints=3,
            rot=(math.pi, 0.0, 0.0), coping_mat="frame", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
        )

    # Central sculpted coffered pearl-titanium ceiling spine + Tier-3 recessed HVAC louver grilles!
    for cx in (-0.95, +0.95):
        b.chamfer_box((cx, 0.0, 3.30), (1.60, 1.32, 0.10), cut=0.035, mat="aw_int_pearl_panel", bucket="plate")
        b.chamfer_box((cx, 0.0, 3.245), (1.36, 0.92, 0.035), cut=0.025, mat="aw_hull_battleship_grey", bucket="mech")
        t3.add_angled_louver_vent_grille(
            ad, center=(cx, 0.0, 3.235), width=1.18, height=0.60, depth=0.048,
            blade_count=9, angle_deg=26.0, rot=(math.pi * 0.5, 0.0, 0.0),
            frame_mat="dark", blade_mat="gunmetal", bolt_mat="brass",
        )

    # 3 Heavy Sculptural Curved Elliptical Vaulted Naval Ceiling Arches + gusset brackets & rivet strips!
    arch_outer = [
        (-2.26, 2.62), (-1.92, 3.04), (-1.38, 3.36), (0.0, 3.44), (+1.38, 3.36), (+1.92, 3.04), (+2.26, 2.62),
        (+1.96, 2.62), (+1.68, 2.94), (+1.24, 3.14), (0.0, 3.20), (-1.24, 3.14), (-1.68, 2.94), (-1.96, 2.62),
    ]
    for rx in (-1.90, 0.0, +1.90):
        thick = 0.22 if abs(rx) > 1.0 else 0.26
        b.extrude_poly(arch_outer, thick, axis="X", center=(rx, 0.0, 0.0), mat="aw_int_slate_frame", bucket="heavy")
        b.box((rx, 0.0, 3.185), (thick * 0.42, 2.38, 0.032), "aw_accent_champagne_bronze", bucket="fine")
        t3.add_rivet_seam_strip(
            ad, p0=(rx, -1.16, 3.18), p1=(rx, +1.16, 3.18),
            width=thick * 0.36, thick=0.008, pitch=0.18, rivet_r=0.005, up=(0.0, 0.0, -1.0),
            strip_mat="brass", rivet_mat="chrome",
        )
        for sy in (-1.0, 1.0):
            t3.add_gusset_bracket_rib(
                ad, center=(rx, sy * 1.88, 2.66), length=0.28, height=0.28, thick=0.024,
                flange_w=0.064, lightening_holes=1, rot=(0.0, 0.0, -sy * math.pi * 0.5),
                mat="frame", flange_mat="gunmetal", bolt_mat="brass",
            )

    # 4 Machined Brass Fire-Suppression Sprinkler Nozzles + 2 ceiling Fresnel emergency alert beacons!
    for nx in (-1.30, -0.55, +0.55, +1.30):
        b.cylinder((nx, 0.0, 3.20), 0.048, 0.055, "aw_int_charcoal_trim", segs=16, bucket="fine")
        b.cylinder((nx, 0.0, 3.155), 0.026, 0.045, "aw_brass_fitting", segs=14, bucket="fine")
        b.ring((nx, 0.0, 3.128), 0.036, 0.020, 0.012, "aw_accent_crimson", segs=14, bucket="fine")
    for sx in (-0.95, +0.95):
        t3.add_fresnel_strobe_beacon(
            ad, center=(sx, 0.0, 3.21), radius=0.056, height=0.11, guard_posts=4,
            rot=(math.pi, 0.0, 0.0), base_mat="chrome", cage_mat="dark",
            reflector_mat="chrome", emitter_mat="emi_green",
        )


def build_aw_int_double_deck_stairwell_4m(b: AurelianBuilder) -> None:
    """5. Grand 4.0m armored twin-deck naval companionway staircase w/ bronze handrails, lit risers & balustrade."""
    ad = _aw_ad(b)

    n_steps = 16
    x_start, x_top = -1.85, 1.35
    z_top = 3.20
    run_total = x_top - x_start
    step_dx = run_total / n_steps
    step_dz = z_top / n_steps
    width_y = 2.24

    # 1. Twin massive inclined armored naval-slate stringer box beams + champagne-bronze rivet straps & gussets!
    for sy in (-1.0, 1.0):
        sy_pos = sy * 1.14
        str_pts = [
            (x_start - 0.14, 0.0), (x_start + 0.18, 0.0),
            (x_top + 0.18, z_top - 0.34), (2.00, z_top - 0.34),
            (2.00, z_top), (x_top - 0.04, z_top), (x_start - 0.14, 0.24),
        ]
        b.extrude_poly(str_pts, 0.14, axis="Y", center=(0.0, sy_pos, 0.0), mat="aw_int_slate_frame", bucket="heavy")
        b.beam((x_start + 0.04, sy * 1.215, 0.14), (x_top + 0.06, sy * 1.215, z_top - 0.16), 0.022, 0.065,
               "aw_accent_champagne_bronze", bucket="fine")
        t3.add_rivet_seam_strip(
            ad, p0=(x_start + 0.04, sy * 1.215, 0.22), p1=(x_top + 0.06, sy * 1.215, z_top - 0.08),
            width=0.048, thick=0.009, pitch=0.16, rivet_r=0.005, up=(0.0, sy, 0.0),
            strip_mat="brass", rivet_mat="chrome",
        )
        # Bolted floor mounting anchor flanges & vertical rear support columns w/ gussets
        b.chamfer_box((x_start, sy_pos, 0.03), (0.44, 0.26, 0.06), cut=0.02, mat="aw_hull_battleship_grey", bucket="mech")
        t3.add_machined_anchor_flange(
            ad, center=(x_start, sy_pos, 0.002), outer_r=0.115, inner_r=0.060, height=0.065,
            bolt_count=6, gusset_count=4, mat="gunmetal", bolt_mat="brass",
        )
        b.chamfer_box((1.84, sy_pos, z_top * 0.45), (0.24, 0.22, z_top * 0.90), cut=0.03, mat="aw_int_slate_frame", bucket="heavy")
        b.box((1.84, sy * 1.255, z_top * 0.45), (0.10, 0.018, z_top * 0.80), "aw_accent_champagne_bronze", bucket="fine")
        t3.add_machined_anchor_flange(
            ad, center=(1.84, sy_pos, 0.002), outer_r=0.120, inner_r=0.065, height=0.080,
            bolt_count=8, gusset_count=4, mat="gunmetal", bolt_mat="brass",
        )
        t3.add_gusset_bracket_rib(
            ad, center=(1.74, sy_pos, z_top - 0.56), length=0.38, height=0.36, thick=0.028,
            flange_w=0.076, lightening_holes=2, rot=(0.0, 0.0, math.pi),
            mat="frame", flange_mat="gunmetal", bolt_mat="brass",
        )
        # Under-stair braided power conduit looms & lighting junction box
        t3.add_braided_hose_loom(
            ad, p0=(x_start + 0.30, sy * 1.04, 0.24), p1=(-0.40, sy * 1.04, 1.32),
            p2=(+0.55, sy * 1.04, 2.26), p3=(1.72, sy * 1.04, z_top - 0.26),
            radius=0.016, strands=2, segs=22, ring_segs=10, n_clamps=4,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )

    b.beam((1.84, -1.14, 1.60), (1.84, +1.14, 1.60), 0.14, 0.14, "aw_int_charcoal_trim", bucket="heavy")
    b.beam((0.40, -1.14, 1.20), (0.40, +1.14, 1.20), 0.12, 0.12, "aw_int_charcoal_trim", bucket="mech")
    t3.add_cable_gland_junction_box(
        ad, center=(1.84, 0.0, 1.60), width=0.32, height=0.24, depth=0.10,
        glands_bottom=3, glands_side=2, rot=(0.0, 0.0, -math.pi * 0.5),
        box_mat="frame", lid_mat="gunmetal", gland_mat="brass", led_mat="emi_amber",
    )

    # 2. 16 Wide Anti-Slip Titanium Treads w/ Recessed Grate Strips & Warm-Amber Illuminated Step Risers!
    for i in range(n_steps):
        sx = x_start + (i + 0.5) * step_dx
        sz = (i + 1) * step_dz
        b.chamfer_box((sx, 0.0, sz - 0.028), (step_dx + 0.045, width_y, 0.056), cut=0.008, mat="aw_deck_titanium_plate", bucket="plate")
        b.box((sx, 0.0, sz + 0.001), (step_dx * 0.62, width_y - 0.26, 0.012), "aw_deck_grate", bucket="fine")
        b.box((sx - step_dx * 0.48, 0.0, sz - step_dz * 0.52), (0.028, width_y - 0.04, step_dz - 0.03), "aw_int_charcoal_trim", bucket="mech")
        b.box((sx - step_dx * 0.51, 0.0, sz - 0.038), (0.014, width_y - 0.18, 0.018), "aw_emi_amber_warn", bucket="raw")
        # Precision corner tread hold-down hex bolts on every second step
        if i % 2 == 0:
            for sy in (-0.98, +0.98):
                ad.hex_bolt_raw((sx, sy, sz + 0.002), radius=0.009, height=0.007, mat="brass", washer_mat="dark")

    # 3. Upper Mezzanine Landing Platform (X in [1.35, 2.00], top flush at Z = 3.20!)
    b.chamfer_box((1.675, 0.0, z_top - 0.08), (0.68, 2.40, 0.16), cut=0.025, mat="aw_deck_titanium_plate", bucket="heavy")
    t3.add_grated_trench_frame(
        ad, center=(1.675, 0.0, z_top - 0.018), length=0.52, width=1.96, depth=0.036, bar_pitch=0.085,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="brass",
    )
    b.box((1.35, 0.0, z_top - 0.012), (0.045, 2.30, 0.030), "aw_accent_warning_ochre", bucket="fine")

    # 4. Sweeping Brushed Champagne-Bronze Handrails, Canted Stanchions & Mezzanine Balustrade!
    for sy in (-1.0, 1.0):
        ry = sy * 1.15
        for k in range(5):
            t = k / 4.0
            px = x_start + t * run_total
            pz = t * z_top + 0.10
            b.beam((px, ry, pz), (px, ry, pz + 0.98), 0.056, 0.048, "aw_hull_battleship_grey", bucket="mech")
            b.box((px, ry, pz + 0.50), (0.064, 0.056, 0.06), "aw_accent_champagne_bronze", bucket="fine")
            t3.add_gusset_bracket_rib(
                ad, center=(px, ry, pz + 0.02), length=0.10, height=0.14, thick=0.016,
                flange_w=0.040, lightening_holes=0, rot=(0.0, 0.0, 0.0),
                mat="frame", flange_mat="gunmetal", bolt_mat="brass",
            )
        b.tube((x_start - 0.04, ry, 1.06), (x_top + 0.02, ry, z_top + 1.04), 0.026, "aw_accent_champagne_bronze", segs=16)
        b.tube((x_start - 0.02, ry, 0.64), (x_top + 0.02, ry, z_top + 0.62), 0.015, "aw_titanium_bare", segs=12)
        b.beam((x_start + 0.05, ry, 0.38), (x_top - 0.05, ry, z_top + 0.34), 0.028, 0.24, "aw_int_pearl_panel", bucket="plate")
        b.beam((1.96, ry, z_top), (1.96, ry, z_top + 1.04), 0.062, 0.052, "aw_hull_battleship_grey", bucket="mech")
        b.tube((x_top, ry, z_top + 1.04), (1.98, ry, z_top + 1.04), 0.026, "aw_accent_champagne_bronze", segs=16)
        b.tube((x_top, ry, z_top + 0.62), (1.98, ry, z_top + 0.62), 0.015, "aw_titanium_bare", segs=12)
        b.box((1.67, ry, z_top + 0.28), (0.60, 0.032, 0.26), "aw_int_pearl_panel", bucket="plate")
        b.sphere((x_top, ry, z_top + 1.04), 0.032, "aw_accent_champagne_bronze", u_segs=14, v_segs=10)
        b.sphere((x_start - 0.04, ry, 1.06), 0.030, "aw_accent_champagne_bronze", u_segs=14, v_segs=10)


def build_aw_int_officers_mess_lounge_4m(b: AurelianBuilder) -> None:
    """6. Sleek Aurelian Works corvette Officers' Mess & Observation Bay w/ tufted banquette, brass table & galley (ZERO glass)."""
    ad = _aw_ad(b)

    # Flush luxury deck plinth (4.0m x 2.60m, Y in [-1.25, +1.35], Z=0 walkable)
    b.chamfer_box((0.0, 0.05, 0.035), (4.0, 2.58, 0.07), cut=0.03, mat="aw_deck_titanium_plate", bucket="plate")
    b.box((0.0, -1.24, 0.042), (3.88, 0.024, 0.036), "aw_accent_champagne_bronze", bucket="fine")
    b.box((0.0, -1.255, 0.020), (3.76, 0.014, 0.016), "aw_emi_warm_cove", bucket="raw")
    t3.add_rivet_seam_strip(
        ad, p0=(-1.92, -1.23, 0.072), p1=(+1.92, -1.23, 0.072),
        width=0.044, thick=0.007, pitch=0.18, rivet_r=0.005, up=(0.0, 0.0, 1.0),
        strip_mat="brass", rivet_mat="chrome",
    )

    # 1. REAR ARCHITECTURAL OBSERVATION VIEWPORT BULKHEAD (Y in [+0.95, +1.35], Z in [0.07, 3.20])
    b.box((0.0, 1.15, 0.48), (4.0, 0.36, 0.86), "aw_int_pearl_panel", bucket="plate")
    b.box((0.0, 1.14, 2.90), (4.0, 0.40, 0.60), "aw_int_slate_frame", bucket="heavy")
    b.box((0.0, 0.94, 2.62), (3.88, 0.06, 0.032), "aw_emi_warm_cove", bucket="raw")
    b.box((0.0, 0.91, 2.65), (3.94, 0.042, 0.044), "aw_accent_champagne_bronze", bucket="fine")
    t3.add_architectural_coping_drip_trim(
        ad, center=(0.0, 0.98, 2.74), length=3.92, width=0.20, height=0.085, joints=3,
        coping_mat="frame", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
    )
    for rx in (-1.90, +0.66, +1.90):
        b.chamfer_box((rx, 1.12, 1.62), (0.20, 0.42, 3.12), cut=0.025, mat="aw_int_slate_frame", bucket="heavy")
        b.box((rx, 0.905, 1.62), (0.068, 0.024, 2.48), "aw_accent_champagne_bronze", bucket="fine")
        t3.add_rivet_seam_strip(
            ad, p0=(rx, 0.895, 0.36), p1=(rx, 0.895, 2.54),
            width=0.042, thick=0.008, pitch=0.20, rivet_r=0.005, up=(0.0, -1.0, 0.0),
            strip_mat="brass", rivet_mat="chrome",
        )

    # GRAND FRAMED PANORAMIC CORVETTE OBSERVATION VIEWPORT (OPEN NANITE FRAME — ZERO TRANSLUCENT GLASS!)
    vx, vz = -0.62, 1.72
    ow, oh, oc = 1.18, 0.78, 0.22
    iw, ih, ic = 1.02, 0.62, 0.16
    v_out = [(-ow + oc, -oh), (ow - oc, -oh), (ow, -oh + oc), (ow, oh - oc),
             (ow - oc, oh), (-ow + oc, oh), (-ow, oh - oc), (-ow, -oh + oc)]
    v_in  = [(-iw + ic, -ih), (iw - ic, -ih), (iw, -ih + ic), (iw, ih - ic),
             (iw - ic, ih), (-iw + ic, ih), (-iw, ih - ic), (-iw, -ih + ic)]
    b.hollow_frame_extrude(v_out, v_in, 0.36, axis="Y", center=(vx, 1.15, vz), mat="aw_int_slate_frame", bucket="heavy")
    v_in2 = [(x * 0.95, z * 0.94) for x, z in v_in]
    b.hollow_frame_extrude(v_in, v_in2, 0.28, axis="Y", center=(vx, 1.14, vz), mat="aw_accent_champagne_bronze", bucket="mech")
    # Retractable motorized top louver sun-shade valance + twin vertical bronze-trimmed mullions (ZERO glass pane!)
    t3.add_sliding_door_track_and_seal(
        ad, center=(vx, 1.14, vz + 0.56), length=1.82, track_w=0.14, track_h=0.065, is_overhead=True,
        track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="brass",
    )
    for mx in (-0.34, +0.34):
        b.box((vx + mx, 1.16, vz), (0.044, 0.14, 1.24), "aw_int_slate_frame", bucket="mech")
        b.box((vx + mx, 1.088, vz), (0.018, 0.018, 1.22), "aw_accent_champagne_bronze", bucket="fine")
    # Viewport sill trim ledge + HVAC defogger vents
    b.chamfer_box((vx, 0.96, 0.92), (2.28, 0.18, 0.055), cut=0.015, mat="aw_accent_champagne_bronze", bucket="mech")
    for lx in (-0.64, +0.64):
        t3.add_angled_louver_vent_grille(
            ad, center=(vx + lx, 1.02, 0.950), width=0.52, height=0.11, depth=0.026,
            blade_count=5, angle_deg=30.0, rot=(-math.pi * 0.5, 0.0, 0.0),
            frame_mat="dark", blade_mat="gunmetal", bolt_mat="brass",
        )

    # 2. BUILT-IN EXECUTIVE GALLEY & ESPRESSO DISPENSER STATION (Right Bay X in [+0.76, +1.80])!
    gx = 1.28
    b.box((gx, 1.18, 1.62), (1.08, 0.34, 3.04), "aw_int_pearl_panel", bucket="plate")
    b.chamfer_box((gx, 0.78, 0.48), (1.04, 0.68, 0.84), cut=0.025, mat="aw_int_slate_frame", bucket="heavy")
    b.chamfer_box((gx, 0.76, 0.93), (1.08, 0.74, 0.065), cut=0.015, mat="aw_titanium_bare", bucket="plate")
    b.chamfer_box((gx, 0.88, 2.18), (1.04, 0.44, 0.66), cut=0.025, mat="aw_int_pearl_panel", bucket="plate")
    b.box((gx, 0.84, 1.84), (0.94, 0.06, 0.024), "aw_emi_warm_cove", bucket="raw")
    # Tier-3 Galley Hooded Menu MFD, Espresso Machine, Opaque Chiller Door w/ Compression Latch & Recessed Drawers!
    b.chamfer_box((gx - 0.24, 0.88, 1.30), (0.44, 0.32, 0.66), cut=0.02, mat="aw_int_charcoal_trim", bucket="mech")
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(gx - 0.24, 0.730, 1.44), width=0.38, height=0.25, depth=0.044,
        tile="officers_console", hood_depth=0.022,
        bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_warm",
    )
    for nx in (-0.32, -0.16):
        b.cylinder((gx + nx, 0.77, 1.14), 0.016, 0.07, "aw_chrome_rod", segs=12, bucket="smooth")
        b.cylinder((gx + nx, 0.77, 1.01), 0.038, 0.095, "aw_hull_pearl_titanium", segs=16, bucket="smooth")
    b.chamfer_box((gx + 0.26, 0.88, 1.24), (0.42, 0.30, 0.52), cut=0.02, mat="aw_hull_battleship_grey", bucket="mech")
    # Opaque composite galley chiller door w/ brass latch & hinge (replaces translucent glass!)
    b.chamfer_box((gx + 0.26, 0.728, 1.26), (0.34, 0.028, 0.36), cut=0.010, mat="aw_table_composite", bucket="plate", axis="Y")
    t3.add_compression_latch_handle(
        ad, center=(gx + 0.14, 0.710, 1.26), width=0.085, height=0.13, depth=0.026,
        housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
    )
    t3.add_hinge_knuckle_pin(
        ad, center=(gx + 0.43, 0.725, 1.26), length=0.26, leaf_w=0.042, leaf_t=0.010,
        knuckle_r=0.011, knuckles=5, mat="gunmetal", pin_mat="chrome",
    )
    b.stencil_quad((gx, 0.654, 2.22), 0.68, 0.19, region="aurelian_fleet", facing="-Y")
    # Galley lower recessed drawer fronts w/ machined brass pulls
    for dz in (0.30, 0.62):
        t3.add_recessed_drawer_pull_front(
            ad, center=(gx, 0.435, dz), width=0.92, height=0.26, thick=0.028,
            front_mat="hull", recess_mat="dark", pull_mat="brass", trim_mat="gunmetal",
        )

    # 3. CURVED LUXURY TUFTED CHARCOAL-NAVY LEATHER BANQUETTE SEATING (wrapping observation table!)
    b.chamfer_box((-0.62, 0.56, 0.24), (1.98, 0.66, 0.34), cut=0.035, mat="aw_int_pearl_panel", bucket="plate")
    b.box((-0.62, 0.24, 0.11), (1.88, 0.025, 0.026), "aw_accent_champagne_bronze", bucket="fine")
    # Split twin luxury tufted seat & backrest cushions along rear banquette
    for ox in (-0.46, +0.46):
        t3.add_tufted_bolster_cushion(
            ad, center=(-0.62 + ox, 0.54, 0.455), width=0.90, depth=0.58, thick=0.11, bolster_h=0.026,
            tufts_x=3, tufts_y=2, cushion_mat="fabric", welt_mat="brass", button_mat="dark",
        )
        t3.add_tufted_bolster_cushion(
            ad, center=(-0.62 + ox, 0.82, 0.74), width=0.90, depth=0.46, thick=0.10, bolster_h=0.024,
            tufts_x=3, tufts_y=2, rot=(math.pi * 0.5 + 0.14, 0.0, 0.0),
            cushion_mat="fabric", welt_mat="brass", button_mat="dark",
        )
    # Left & Right curved angled side banquette wings w/ tufted cushions & brass armrest caps!
    for sx in (-1.0, 1.0):
        wx = -0.62 + sx * 0.96
        b.push_tr((wx, -0.06, 0.0), (0.0, 0.0, sx * 0.18))
        b.chamfer_box((0.0, 0.0, 0.24), (0.58, 1.12, 0.34), cut=0.035, mat="aw_int_pearl_panel", bucket="plate")
        t3.add_tufted_bolster_cushion(
            ad, center=(0.0, 0.0, 0.455), width=0.52, depth=1.04, thick=0.11, bolster_h=0.022,
            tufts_x=2, tufts_y=3, cushion_mat="fabric", welt_mat="brass", button_mat="dark",
        )
        t3.add_tufted_bolster_cushion(
            ad, center=(sx * 0.22, 0.0, 0.74), width=0.98, depth=0.44, thick=0.095, bolster_h=0.020,
            tufts_x=3, tufts_y=2, rot=(math.pi * 0.5 + 0.14, 0.0, sx * -math.pi * 0.5),
            cushion_mat="fabric", welt_mat="brass", button_mat="dark",
        )
        b.chamfer_box((sx * 0.26, -0.52, 0.62), (0.08, 0.18, 0.42), cut=0.015, mat="aw_accent_champagne_bronze", bucket="mech")
        b.pop_xform()

    # 4. BOLTED COMPOSITE & CHAMPAGNE-BRONZE OFFICERS' DINING TABLE (centered at X = -0.62, Y = -0.22)
    tx, ty = -0.62, -0.22
    t3.add_machined_anchor_flange(
        ad, center=(tx, ty, 0.070), outer_r=0.32, inner_r=0.16, height=0.075,
        bolt_count=8, gusset_count=4, mat="frame", bolt_mat="brass",
    )
    b.chamfer_box((tx, ty, 0.42), (0.34, 0.28, 0.58), cut=0.04, mat="aw_int_slate_frame", bucket="heavy")
    b.box((tx, ty, 0.42), (0.365, 0.05, 0.50), "aw_accent_champagne_bronze", bucket="fine")
    for sx in (-0.28, +0.28):
        t3.add_cantilever_desk_leg_frame(
            ad, center=(tx + sx, ty, 0.070), depth=0.58, height=0.65, width=0.048, foot_len=0.48,
            leg_mat="frame", gusset_mat="gunmetal", pad_mat="rubber", bolt_mat="brass",
        )
    # Chamfered octagonal honed dark composite tabletop + brushed champagne-bronze perimeter bezel!
    b.chamfer_box((tx, ty, 0.745), (1.28, 0.88, 0.058), cut=0.14, mat="aw_table_composite", bucket="plate")
    b.chamfer_box((tx, ty, 0.722), (1.32, 0.92, 0.026), cut=0.15, mat="aw_accent_champagne_bronze", bucket="mech")
    # Recessed miniature centerpiece table holo-emitter + stainless drink tumblers & dining trays!
    t3.add_holo_projector_emitter_lens(
        ad, center=(tx, ty, 0.750), radius=0.088, height=0.044,
        housing_mat="gunmetal", baffle_mat="dark", ring_mat="brass", emitter_mat="emi_cyan",
    )
    for ox, oy in ((-0.38, -0.22), (+0.36, -0.20), (-0.34, +0.24), (+0.38, +0.22)):
        b.chamfer_box((tx + ox, ty + oy, 0.782), (0.28, 0.20, 0.014), cut=0.02, mat="aw_titanium_bare", bucket="fine")
        b.cylinder((tx + ox + 0.10, ty + oy + 0.04, 0.835), 0.034, 0.095, "aw_accent_champagne_bronze", segs=16, bucket="smooth")


def build_aw_int_captains_ready_room_4m(b: AurelianBuilder) -> None:
    """7. Compact Aurelian Works luxury-industrial Captain's Ready Room & Officer Quarters (bunk pod, desk, locker)."""
    ad = _aw_ad(b)

    # Flush luxury deck base (4.0m x 2.40m, Y in [-1.10, +1.30], Z = 0 walkable)
    b.chamfer_box((0.0, 0.10, 0.035), (4.0, 2.38, 0.07), cut=0.03, mat="aw_deck_titanium_plate", bucket="plate")
    b.box((0.0, -1.08, 0.042), (3.88, 0.024, 0.036), "aw_accent_champagne_bronze", bucket="fine")

    # Rear architectural pearl-titanium & naval-slate bulkhead + warm upper cove soffit + coping trim
    b.box((0.0, 1.18, 1.62), (4.0, 0.24, 3.14), "aw_int_pearl_panel", bucket="plate")
    b.box((0.0, 1.06, 2.94), (4.0, 0.48, 0.52), "aw_int_slate_frame", bucket="heavy")
    b.box((0.0, 0.82, 2.68), (3.86, 0.06, 0.028), "aw_emi_warm_cove", bucket="raw")
    b.box((0.0, 0.79, 2.71), (3.92, 0.038, 0.042), "aw_accent_champagne_bronze", bucket="fine")
    t3.add_architectural_coping_drip_trim(
        ad, center=(0.0, 0.86, 2.80), length=3.92, width=0.22, height=0.085, joints=3,
        coping_mat="frame", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
    )
    for rx in (-1.92, +0.16, +1.24, +1.92):
        b.chamfer_box((rx, 1.04, 1.62), (0.16, 0.48, 3.12), cut=0.022, mat="aw_int_slate_frame", bucket="heavy")
        b.box((rx, 0.80, 1.62), (0.052, 0.020, 2.50), "aw_accent_champagne_bronze", bucket="fine")

    # 1. RECESSED SCULPTED CAPTAIN'S BUNK POD ALCOVE w/ SLIDING PRIVACY LOUVER TRACKS & BEDSIDE MFD!
    bx = -0.88
    b.chamfer_box((bx, 0.56, 2.16), (1.92, 1.06, 0.22), cut=0.03, mat="aw_int_slate_frame", bucket="heavy")
    b.box((bx, 0.14, 2.04), (1.76, 0.06, 0.024), "aw_emi_warm_cove", bucket="raw")
    # Tier-3 Sliding Privacy Louver Track Overhead & Partial Retracted Brass Louver Screen!
    t3.add_sliding_door_track_and_seal(
        ad, center=(bx, 0.06, 2.04), length=1.84, track_w=0.11, track_h=0.065, is_overhead=True,
        track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="brass",
    )
    t3.add_angled_louver_vent_grille(
        ad, center=(bx + 0.66, 0.06, 1.32), width=0.46, height=1.34, depth=0.044,
        blade_count=16, angle_deg=28.0, frame_mat="frame", blade_mat="brass", bolt_mat="chrome",
    )
    # Lower berth plinth w/ 3 Tier-3 recessed storage drawer fronts & machined brass bar pulls!
    b.chamfer_box((bx, 0.54, 0.26), (1.90, 1.02, 0.40), cut=0.025, mat="aw_int_slate_frame", bucket="heavy")
    for dx in (-0.58, 0.0, +0.58):
        t3.add_recessed_drawer_pull_front(
            ad, center=(bx + dx, 0.026, 0.26), width=0.54, height=0.30, thick=0.028,
            front_mat="hull", recess_mat="dark", pull_mat="brass", trim_mat="gunmetal",
        )
    # Plush quilted pearl-ivory mattress + tufted navy-leather throw blanket & headboard + 2 sculpted pillows!
    t3.add_tufted_bolster_cushion(
        ad, center=(bx, 0.56, 0.54), width=1.80, depth=0.92, thick=0.18, bolster_h=0.014,
        tufts_x=5, tufts_y=2, cushion_mat="aw_fabric_bedding", welt_mat="brass", button_mat="dark",
    )
    t3.add_tufted_bolster_cushion(
        ad, center=(bx + 0.28, 0.56, 0.64), width=1.18, depth=0.90, thick=0.065, bolster_h=0.012,
        tufts_x=3, tufts_y=2, cushion_mat="fabric", welt_mat="brass", button_mat="dark",
    )
    for py in (0.34, 0.78):
        b.contoured_cushion((bx - 0.66, py, 0.69), width=0.38, depth=0.36, thick=0.14, bolster_h=0.018,
                            mat="aw_fabric_bedding", rot=(0.0, 0.24, 0.0))
    t3.add_tufted_bolster_cushion(
        ad, center=(bx - 0.86, 0.56, 1.04), width=0.88, depth=0.58, thick=0.08, bolster_h=0.016,
        tufts_x=3, tufts_y=2, rot=(math.pi * 0.5, 0.0, math.pi * 0.5),
        cushion_mat="fabric", welt_mat="brass", button_mat="dark",
    )
    for sy in (0.28, 0.84):
        b.box((bx - 0.84, sy, 1.44), (0.08, 0.09, 0.24), "aw_accent_champagne_bronze", bucket="fine")
        b.box((bx - 0.80, sy, 1.44), (0.02, 0.06, 0.18), "aw_emi_warm_cove", bucket="raw")
    # Recessed Tier-3 bedside MFD + climate toggle controls on rear berth alcove wall
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(bx + 0.12, 1.03, 1.32), width=0.56, height=0.38, depth=0.064,
        tile="officers_console", hood_depth=0.030,
        bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_warm",
    )
    t3.add_industrial_toggle_breaker_panel(
        ad, center=(bx - 0.54, 1.03, 1.32), width=0.22, height=0.18, depth=0.036,
        cols=3, rows=2, panel_mat="dark", frame_mat="brass", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_warm",
    )
    b.box((bx - 0.34, 1.05, 1.32), (0.14, 0.04, 1.08), "aw_accent_deep_teal", bucket="mech")

    # 2. BUILT-IN EXECUTIVE TACTICAL READY DESK & TUFTED OFFICER CHAIR (Center-Right X in [+0.24, +1.16])
    dx = 0.70
    b.chamfer_box((dx, 0.66, 0.76), (0.92, 0.74, 0.06), cut=0.02, mat="aw_table_composite", bucket="plate")
    b.box((dx, 0.295, 0.76), (0.90, 0.022, 0.040), "aw_accent_champagne_bronze", bucket="fine")
    for sx in (-0.41, +0.41):
        t3.add_cantilever_desk_leg_frame(
            ad, center=(dx + sx, 0.64, 0.070), depth=0.66, height=0.68, width=0.054, foot_len=0.58,
            leg_mat="frame", gusset_mat="gunmetal", pad_mat="rubber", bolt_mat="brass",
        )
    # Tier-3 Recessed Tactical Command MFD Monitor + Desk Keypad + Brass Lamp!
    b.push_tr((dx, 0.86, 1.10), (-0.14, 0.0, 0.0))
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(0.0, 0.02, 0.0), width=0.64, height=0.42, depth=0.068,
        tile="fleet_tactical", hood_depth=0.036,
        bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_cyan",
    )
    b.pop_xform()
    b.cylinder((dx, 0.88, 0.86), 0.036, 0.18, "aw_accent_champagne_bronze", segs=14, bucket="mech")
    b.box((dx - 0.08, 0.54, 0.798), (0.36, 0.18, 0.016), "aw_int_charcoal_trim", bucket="fine")
    t3.add_keypad_access_terminal(
        ad, center=(dx + 0.24, 0.54, 0.804), width=0.14, height=0.18, depth=0.028,
        rot=(-math.pi * 0.5, 0.0, 0.0), housing_mat="gunmetal", recess_mat="dark",
        key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_green",
    )
    b.cylinder((dx + 0.34, 0.78, 0.81), 0.058, 0.035, "aw_accent_champagne_bronze", segs=16, bucket="fine")
    b.tube((dx + 0.34, 0.78, 0.82), (dx + 0.34, 0.82, 1.16), 0.014, "aw_accent_champagne_bronze", segs=12)
    b.chamfer_box((dx + 0.30, 0.74, 1.18), (0.16, 0.24, 0.042), cut=0.01, mat="aw_accent_champagne_bronze", bucket="fine")
    b.box((dx + 0.30, 0.74, 1.156), (0.12, 0.18, 0.012), "aw_emi_warm_cove", bucket="raw")
    # Compact tufted charcoal-navy executive swivel task chair tucked cleanly in front of desk!
    b.push_tr((dx, -0.06, 0.07), (0.0, 0.0, math.radians(-16.0)))
    for i in range(5):
        a = 2.0 * math.pi * i / 5
        b.tube((0.0, 0.0, 0.06), (math.cos(a) * 0.28, math.sin(a) * 0.28, 0.03), 0.018, "aw_titanium_bare", segs=10)
        b.cylinder((math.cos(a) * 0.28, math.sin(a) * 0.28, 0.018), 0.020, 0.030, "aw_hose_rubber", segs=10, bucket="smooth")
    b.cylinder((0.0, 0.0, 0.24), 0.038, 0.38, "aw_chrome_rod", segs=14, bucket="smooth")
    t3.add_tufted_bolster_cushion(
        ad, center=(0.0, 0.0, 0.46), width=0.48, depth=0.46, thick=0.09, bolster_h=0.025,
        tufts_x=2, tufts_y=2, cushion_mat="fabric", welt_mat="brass", button_mat="dark",
    )
    t3.add_tufted_bolster_cushion(
        ad, center=(0.0, -0.22, 0.78), width=0.46, depth=0.52, thick=0.085, bolster_h=0.030,
        tufts_x=2, tufts_y=2, rot=(math.pi * 0.5 + 0.14, 0.0, 0.0),
        cushion_mat="fabric", welt_mat="brass", button_mat="dark",
    )
    for sx in (-0.25, 0.25):
        b.beam((sx, -0.10, 0.45), (sx, 0.02, 0.64), 0.032, 0.036, "aw_accent_champagne_bronze", bucket="mech")
        b.box((sx, 0.04, 0.65), (0.056, 0.26, 0.032), "aw_int_charcoal_trim", bucket="fine")
    b.pop_xform()

    # 3. RECESSED WALL UNIFORM & EVA-SUIT WARDROBE LOCKER w/ DRAWER PULLS, HINGES, LATCH & VENTS (X in [+1.32, +1.88])
    wx = 1.60
    b.chamfer_box((wx, 0.68, 1.38), (0.60, 0.78, 2.58), cut=0.03, mat="aw_int_slate_frame", bucket="heavy")
    for sx in (-0.145, +0.145):
        b.chamfer_box((wx + sx, 0.28, 1.56), (0.27, 0.048, 1.64), cut=0.016, mat="aw_int_pearl_panel", bucket="plate", axis="Y")
        # Knuckle hinges on outer edges of wardrobe doors
        for hz in (1.02, 1.56, 2.10):
            t3.add_hinge_knuckle_pin(
                ad, center=(wx + sx * 1.95, 0.265, hz), length=0.14, leaf_w=0.036, leaf_t=0.010,
                knuckle_r=0.010, knuckles=5, mat="gunmetal", pin_mat="chrome",
            )
    # Recessed compression latch & breather louvers on upper wardrobe doors + 2 lower recessed drawers!
    t3.add_compression_latch_handle(
        ad, center=(wx - 0.06, 0.254, 1.44), width=0.095, height=0.16, depth=0.030,
        housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
    )
    t3.add_angled_louver_vent_grille(
        ad, center=(wx, 0.264, 1.92), width=0.46, height=0.22, depth=0.032,
        blade_count=6, angle_deg=30.0, frame_mat="dark", blade_mat="gunmetal", bolt_mat="brass",
    )
    for dz in (0.28, 0.56):
        t3.add_recessed_drawer_pull_front(
            ad, center=(wx, 0.268, dz), width=0.52, height=0.23, thick=0.026,
            front_mat="hull", recess_mat="dark", pull_mat="brass", trim_mat="gunmetal",
        )
    b.stencil_quad((wx, 0.252, 2.32), 0.48, 0.15, region="aurelian_fleet", facing="-Y")
    b.status_bar_leds((wx, 0.254, 2.12), width=0.28, height=0.026, segments=5, lit_count=5, glow_mat="aw_emi_emerald")


def build_aw_int_hangar_gantry_catwalk_4m(b: AurelianBuilder) -> None:
    """8. Elevated Concord Naval Yards flight-deck observation catwalk w/ warning-ochre nosing, umbilical drop & floodlights."""
    ad = _aw_ad(b)

    # 1. HEAVY BATTLESHIP-GREY & CHARCOAL STRUCTURAL CATWALK DECK FRAME (4.0m x 1.85m, Y in [-0.92, +0.92])
    b.box((0.0, -0.84, -0.14), (4.0, 0.16, 0.28), "aw_hull_battleship_grey", bucket="heavy")
    b.box((0.0, +0.84, -0.14), (4.0, 0.16, 0.28), "aw_hull_battleship_grey", bucket="heavy")
    b.chamfer_box((0.0, -0.925, -0.055), (3.98, 0.055, 0.11), cut=0.016, mat="aw_accent_warning_ochre", bucket="mech")
    b.stencil_quad((0.0, -0.955, -0.18), 3.60, 0.13, region="hazard_chevrons", facing="-Y")
    t3.add_rivet_seam_strip(
        ad, p0=(-1.94, -0.954, -0.055), p1=(+1.94, -0.954, -0.055),
        width=0.044, thick=0.008, pitch=0.18, rivet_r=0.005, up=(0.0, -1.0, 0.0),
        strip_mat="gunmetal", rivet_mat="chrome",
    )
    # Under-deck diagonal cantilevered support truss brackets + heavy Tier-3 structural gusset ribs!
    for bx in (-1.75, -0.60, +0.60, +1.75):
        b.box((bx, 0.0, -0.16), (0.12, 1.72, 0.22), "aw_hull_tactical_charcoal", bucket="heavy")
        b.beam((bx, +0.86, -0.46), (bx, -0.76, -0.24), 0.10, 0.12, "aw_hull_tactical_charcoal", bucket="heavy")
        t3.add_gusset_bracket_rib(
            ad, center=(bx, +0.76, -0.44), length=0.38, height=0.28, thick=0.028,
            flange_w=0.076, lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )

    # True 3D open-bar heavy industrial catwalk grating frames flush at Z = 0.00 m!
    for gx in (-1.0, +1.0):
        t3.add_grated_trench_frame(
            ad, center=(gx, 0.0, -0.028), length=1.94, width=1.52, depth=0.054, bar_pitch=0.090,
            frame_mat="dark", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )

    # 2. HEAVY ANGLED STEEL FLIGHT-DECK SAFETY GUARDRAIL ALONG FRONT (-Y)
    for px in (-1.86, -0.93, 0.0, +0.93, +1.86):
        b.chamfer_box((px, -0.84, 0.04), (0.12, 0.14, 0.08), cut=0.015, mat="aw_hull_tactical_charcoal", bucket="mech")
        b.beam((px, -0.84, 0.05), (px, -0.88, 1.10), 0.058, 0.054, "aw_hull_battleship_grey", bucket="mech")
        t3.add_gusset_bracket_rib(
            ad, center=(px, -0.80, 0.08), length=0.12, height=0.16, thick=0.016,
            flange_w=0.044, lightening_holes=0, rot=(0.0, 0.0, math.pi * 0.5),
            mat="gunmetal", flange_mat="dark", bolt_mat="chrome",
        )
    b.tube((-1.94, -0.88, 1.10), (+1.94, -0.88, 1.10), 0.028, "aw_titanium_bare", segs=14)
    b.box((0.0, -0.88, 1.045), (3.84, 0.026, 0.028), "aw_accent_warning_ochre", bucket="fine")
    b.tube((-1.92, -0.865, 0.62), (+1.92, -0.865, 0.62), 0.018, "aw_hull_battleship_grey", segs=12)
    b.box((0.0, -0.85, 0.12), (3.86, 0.030, 0.18), "aw_hull_tactical_charcoal", bucket="plate")
    b.chamfer_box((-0.93, -0.895, 0.72), (0.86, 0.04, 0.28), cut=0.014, mat="aw_hull_tactical_charcoal", bucket="fine", axis="Y")
    b.stencil_quad((-0.93, -0.918, 0.72), 0.78, 0.22, region="flight_deck", facing="-Y")
    b.chamfer_box((+0.93, -0.895, 0.72), (0.86, 0.04, 0.28), cut=0.014, mat="aw_hull_tactical_charcoal", bucket="fine", axis="Y")
    b.stencil_quad((+0.93, -0.918, 0.72), 0.78, 0.22, region="concord_cvn", facing="-Y")

    # 3. OVERHEAD GANTRY FLOODLIGHT MASTS, ANCHOR FLANGES, FRESNEL STROBES & UMBILICAL REEL!
    for mx in (-1.52, +1.52):
        t3.add_machined_anchor_flange(
            ad, center=(mx, +0.76, 0.002), outer_r=0.17, inner_r=0.085, height=0.078,
            bolt_count=8, gusset_count=4, mat="dark", bolt_mat="chrome",
        )
        b.chamfer_box((mx, +0.76, 1.21), (0.16, 0.18, 2.42), cut=0.022, mat="aw_hull_battleship_grey", bucket="heavy")
        b.box((mx, +0.665, 1.21), (0.045, 0.018, 2.20), "aw_accent_warning_ochre", bucket="fine")
        b.beam((mx, +0.74, 2.34), (mx, -0.48, 2.42), 0.11, 0.11, "aw_hull_tactical_charcoal", bucket="heavy")
        b.beam((mx, +0.74, 1.88), (mx, +0.02, 2.38), 0.07, 0.07, "aw_hull_battleship_grey", bucket="mech")
        t3.add_gusset_bracket_rib(
            ad, center=(mx, +0.66, 2.02), length=0.34, height=0.30, thick=0.024,
            flange_w=0.068, lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="gunmetal", flange_mat="dark", bolt_mat="chrome",
        )
        # Opaque Fresnel flight-deck hazard warning beacon tucked cleanly under gantry boom shoulder
        t3.add_fresnel_strobe_beacon(
            ad, center=(mx, +0.62, 2.34), radius=0.062, height=0.13, guard_posts=4,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
        for ox in (-0.20, +0.20):
            b.push_tr((mx + ox, -0.46, 2.36), (math.radians(-38.0), 0.0, 0.0))
            b.chamfer_box((0.0, 0.0, 0.0), (0.34, 0.18, 0.16), cut=0.02, mat="aw_hull_tactical_charcoal", bucket="mech")
            b.box((0.0, -0.092, 0.0), (0.28, 0.016, 0.11), "aw_emi_warm_cove", bucket="raw")
            b.pop_xform()
    b.beam((-1.58, +0.76, 2.34), (+1.58, +0.76, 2.34), 0.12, 0.12, "aw_hull_tactical_charcoal", bucket="heavy")
    t3.add_braided_hose_loom(
        ad, p0=(-1.46, +0.70, 2.30), p1=(-0.48, +0.64, 2.26),
        p2=(+0.48, +0.64, 2.26), p3=(+1.46, +0.70, 2.30),
        radius=0.020, strands=2, segs=22, ring_segs=10, n_clamps=4,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )

    # Left mast: Flight-deck floodlight & umbilical breaker box + junction box
    t3.add_industrial_toggle_breaker_panel(
        ad, center=(-1.52, +0.63, 1.34), width=0.28, height=0.24, depth=0.048,
        cols=4, rows=2, panel_mat="dark", frame_mat="gunmetal", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_amber",
    )
    t3.add_cable_gland_junction_box(
        ad, center=(-1.52, +0.63, 0.96), width=0.26, height=0.22, depth=0.095,
        glands_bottom=3, glands_side=1, box_mat="frame", lid_mat="gunmetal", gland_mat="brass", led_mat="emi_green",
    )

    # Cantilevered Refueling / Power Umbilical Hose Reel & Drop Nozzle (at X = -0.30)!
    rx = -0.30
    b.beam((rx, +0.74, 2.34), (rx, -0.68, 2.34), 0.11, 0.11, "aw_accent_warning_ochre", bucket="mech")
    b.cylinder((rx, -0.18, 2.10), 0.24, 0.34, "aw_hull_tactical_charcoal", segs=22, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    for sx in (-0.18, +0.18):
        b.ring((rx + sx, -0.18, 2.10), 0.30, 0.06, 0.032, "aw_accent_warning_ochre", segs=22, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    b.helical_coil((rx, -0.18, 2.10), coil_r=0.255, height=0.28, turns=4.5, tube_r=0.024,
                   mat="aw_hose_rubber", rot=(0.0, math.pi * 0.5, 0.0))
    t3.add_braided_hose_loom(
        ad, p0=(rx, -0.44, 2.12), p1=(rx - 0.04, -0.78, 1.56),
        p2=(rx + 0.02, -0.96, 0.88), p3=(rx - 0.04, -1.02, 0.32),
        radius=0.026, strands=2, segs=22, ring_segs=12, n_clamps=4,
        hose_mat="aw_pipe_fuel_red", braid_mat="aw_pipe_power_amber", clamp_mat="chrome", accent_mat="brass",
    )
    b.cylinder((rx - 0.08, -1.02, 0.22), 0.052, 0.18, "aw_brass_fitting", segs=16, bucket="mech")
    b.cylinder((rx - 0.08, -1.02, 0.10), 0.038, 0.08, "aw_accent_crimson", segs=14, bucket="fine")
    # Right mast: Tier-3 rotary fuel shutoff valve handwheel + flanged pipe elbow + gauge!
    t3.add_rotary_handwheel_valve(
        ad, center=(+1.52, +0.66, 1.18), radius=0.13, spokes=5, stem_h=0.14,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass",
    )
    t3.add_flanged_pipe_elbow_manifold(
        ad, center=(+1.52, +0.62, 0.82), pipe_r=0.044, bend_r=0.14, angle_deg=90.0, bolt_count=6,
        rot=(0.0, 0.0, math.pi), pipe_mat="aw_pipe_fuel_red", flange_mat="gunmetal", bolt_mat="brass",
    )
    b.pressure_gauge((+1.52, +0.65, 1.48), radius=0.055, glow_mat="aw_emi_amber_warn", rot=(math.pi * 0.5, 0.0, 0.0))


INTERIOR_BUILDERS: dict[str, tuple[Callable[[AurelianBuilder], None], dict]] = {
    "aw_int_naval_corridor_wall_4m":    (build_aw_int_naval_corridor_wall_4m,    {"category": "1_interior", "size_m": [4.00, 0.46, 3.20], "snap_pitch_m": 4.0}),
    "aw_int_armored_blast_bulkhead_4m": (build_aw_int_armored_blast_bulkhead_4m, {"category": "1_interior", "size_m": [0.62, 4.56, 3.30], "snap_pitch_m": 4.0}),
    "aw_int_naval_deck_grate_4m":       (build_aw_int_naval_deck_grate_4m,       {"category": "1_interior", "size_m": [4.00, 4.00, 0.28], "snap_pitch_m": 4.0}),
    "aw_int_vaulted_ceiling_bay_4m":    (build_aw_int_vaulted_ceiling_bay_4m,    {"category": "1_interior", "size_m": [4.00, 4.48, 0.88], "snap_pitch_m": 4.0}),
    "aw_int_double_deck_stairwell_4m":  (build_aw_int_double_deck_stairwell_4m,  {"category": "1_interior", "size_m": [4.00, 2.40, 4.24], "snap_pitch_m": 4.0}),
    "aw_int_officers_mess_lounge_4m":   (build_aw_int_officers_mess_lounge_4m,   {"category": "1_interior", "size_m": [4.00, 2.60, 3.20], "snap_pitch_m": 4.0}),
    "aw_int_captains_ready_room_4m":    (build_aw_int_captains_ready_room_4m,    {"category": "1_interior", "size_m": [4.00, 2.40, 3.20], "snap_pitch_m": 4.0}),
    "aw_int_hangar_gantry_catwalk_4m":  (build_aw_int_hangar_gantry_catwalk_4m,  {"category": "1_interior", "size_m": [4.00, 2.02, 2.92], "snap_pitch_m": 4.0}),
}
