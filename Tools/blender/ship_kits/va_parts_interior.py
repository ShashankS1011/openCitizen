"""Varda Aerospace Group 1 — Sleek Stealth Interior & Drop-Bay Boarding Architecture (8 Nanite Modular Parts).

Tier-3 AAA Nanite Architecture (`tier3_detail_lib.py` + Varda Stealth-Tactical Palette):
  - Matte Radar-Absorbent Charcoal-Carbon + Obsidian Slate + Brushed Titanium + Reactive-Ceramic Bulkheads + Ice-Cyan Holo Optics
  - 100% Opaque Nanite-Safe Geometry (ZERO translucent glass slots!)
  - Exact 2.00m metric snap grid, grounded `Z = 0.00 m` walkable decks, and ±3% bounding-box parity

Canonical Metric Snap Grid:
  - Longitudinal pitch : 2.00 m along X (x in [-1.00, +1.00])
  - Corridor clear width: 2.40 m along Y (y in [-1.20, +1.20])
  - Wall datum face    : local Y = 0.00 facing -Y (structure extends into +Y to +0.36 m)
  - Deck walkable plane: Z = 0.00 m (sub-floor conduit trench extends cleanly down to Z = -0.24 m)
  - Deck clear height  : Z = 2.60 m (faceted inverted-V stealth ceiling spine snaps cleanly at Z = 2.08..2.66 m)
"""

from __future__ import annotations

import math
from typing import Callable

from ship_kits.va_materials_lib import VardaKitBuilder

try:
    from loc_kit import tier3_detail_lib as t3
except ImportError:
    import tier3_detail_lib as t3  # type: ignore[no-redef]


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


def build_va_int_corridor_stealth_rib_2m(b: VardaKitBuilder) -> None:
    """1. Sharp faceted trapezoidal carbon-titanium corridor wall w/ reactive-ceramic panels & hooded conduit MFD."""
    ad = _va_ad(b)
    hw, height = 1.0, 2.60
    b.box((0.0, 0.30, height * 0.5), (2.0, 0.10, height), "va_armor_ram_dark", bucket="heavy")

    kick_pts = [(0.00, 0.0), (0.34, 0.0), (0.34, 0.36), (0.12, 0.36), (0.04, 0.24)]
    b.extrude_poly(kick_pts, 2.0, axis="X", center=(0.0, 0.0, 0.0), mat="va_int_frame_carbon", bucket="heavy")
    b.box((0.0, 0.042, 0.075), (1.84, 0.016, 0.020), "va_emi_ice_cyan", bucket="raw")
    b.box((0.0, 0.064, 0.155), (1.86, 0.016, 0.026), "va_accent_gold", bucket="fine")

    val_pts = [(0.10, 2.08), (0.34, 2.08), (0.34, height), (0.00, height), (-0.02, 2.24)]
    b.extrude_poly(val_pts, 2.0, axis="X", center=(0.0, 0.0, 0.0), mat="va_int_frame_carbon", bucket="heavy")
    b.box((0.0, 0.095, 2.07), (1.76, 0.046, 0.024), "va_emi_ice_cyan", bucket="raw")
    b.box((0.0, 0.048, 2.095), (1.80, 0.030, 0.032), "va_hull_titanium_silver", bucket="mech")
    t3.add_architectural_coping_drip_trim(
        ad, center=(0.0, 0.08, 2.18), length=1.84, width=0.16, height=0.072, joints=2,
        coping_mat="hull", trim_mat="frame", drip_mat="dark", cleat_mat="brass",
    )

    # Twin razor-faceted trapezoidal carbon-titanium structural wall ribs + riveted seam strips!
    rib_prof = [
        (-0.02, 0.0), (0.32, 0.0), (0.32, height), (-0.02, height),
        (-0.05, 2.12), (0.03, 1.94), (0.08, 1.24), (0.03, 0.44), (-0.02, 0.26),
    ]
    for sx in (-1.0, 1.0):
        rx = sx * (hw - 0.075)
        b.extrude_poly(rib_prof, 0.145, axis="X", center=(rx, 0.0, 0.0), mat="va_int_frame_carbon", bucket="heavy")
        b.box((rx, 0.045, 1.22), (0.048, 0.034, 1.54), "va_hull_titanium_silver", bucket="mech")
        b.box((rx, 0.026, 1.22), (0.014, 0.012, 1.38), "va_accent_cobalt", bucket="fine")
        t3.add_rivet_seam_strip(
            ad, p0=(rx, 0.022, 0.44), p1=(rx, 0.022, 1.96),
            width=0.038, thick=0.007, pitch=0.14, rivet_r=0.004, up=(0.0, -1.0, 0.0),
            strip_mat="frame", rivet_mat="brass",
        )

    # Upper stealth bay: Twin ballistic reactive-ceramic bulkhead panels flanking an aerodynamic louver vent grille!
    b.chamfer_box((0.0, 0.175, 1.62), (1.64, 0.10, 0.68), cut=0.055, mat="va_int_wall_slate", bucket="plate", axis="Y")
    b.chamfer_box((0.0, 0.185, 0.80), (1.64, 0.10, 0.78), cut=0.055, mat="va_hull_stealth_carbon", bucket="plate", axis="Y")
    for sx in (-0.54, +0.54):
        t3.add_ballistic_reactive_armor_tile(
            ad, center=(sx, 0.115, 1.62), width=0.46, height=0.52, thick=0.052,
            tile_mat="hull", frame_mat="gunmetal", backing_mat="dark", bolt_mat="brass", stripe_mat="accent_blue",
        )
    t3.add_angled_louver_vent_grille(
        ad, center=(0.0, 0.120, 1.62), width=0.50, height=0.48, depth=0.050,
        blade_count=8, angle_deg=30.0, frame_mat="dark", blade_mat="frame", bolt_mat="brass",
    )

    # Brushed silver horizontal stealth waist band with cobalt & gold squadron pinstripes
    b.chamfer_box((0.0, 0.112, 1.23), (1.66, 0.052, 0.11), cut=0.022, mat="va_int_wall_silver", bucket="mech", axis="Y")
    b.box((0.0, 0.084, 1.255), (1.62, 0.012, 0.020), "va_accent_cobalt", bucket="fine")
    b.box((0.0, 0.084, 1.205), (1.62, 0.012, 0.014), "va_accent_gold", bucket="fine")

    # Lower wall: Tier-3 bolted service hatch, knuckle hinges, compression latch, cable junction & hooded conduit MFD!
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.20, 0.130, 0.78), width=0.68, height=0.50, thick=0.020,
        cols=3, rows=2, bolt_r=0.008, rot=(math.pi * 0.5, 0.0, 0.0),
        plate_mat="gunmetal", bolt_mat="brass",
    )
    t3.add_hinge_knuckle_pin(
        ad, center=(-0.56, 0.120, 0.78), length=0.28, leaf_w=0.048, leaf_t=0.010,
        knuckle_r=0.012, knuckles=5, mat="gunmetal", pin_mat="chrome",
    )
    t3.add_compression_latch_handle(
        ad, center=(+0.04, 0.112, 0.78), width=0.11, height=0.16, depth=0.030,
        housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )
    b.sawtooth_edge((0.0, 0.106, 1.04), 0.72, tooth_w=0.14, tooth_d=0.035, thick=0.012, mat="va_hull_titanium_silver", rot=(math.pi * 0.5, 0.0, 0.0))
    b.stencil_quad((-0.24, 0.105, 0.64), 0.42, 0.12, region="stealth_access", facing="-Y")
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(+0.36, 0.122, 0.80), width=0.34, height=0.26, depth=0.052,
        tile="conduit_bus", hood_depth=0.026,
        bezel_mat="hull", recess_mat="dark", key_mat="frame", led_mat="emi_cyan",
    )
    t3.add_cable_gland_junction_box(
        ad, center=(+0.68, 0.125, 0.78), width=0.20, height=0.24, depth=0.068,
        glands_bottom=2, glands_side=1, box_mat="hull", lid_mat="gunmetal", gland_mat="brass", led_mat="emi_cyan",
    )
    b.status_bar_leds((-0.24, 0.106, 0.88), width=0.28, height=0.026, segments=6, lit_count=5, glow_mat="va_emi_ice_cyan", warn_mat="va_emi_gold")

    for sx in (-0.56, 0.56):
        b.box((sx, 0.125, 1.10), (0.44, 0.048, 0.095), "va_armor_ram_dark", bucket="fine")
        b.grab_handle((sx, 0.108, 1.10), length=0.34, standoff=0.052, radius=0.012, mat="va_titanium_bare", base_mat="va_int_frame_carbon", rot=(-math.pi * 0.5, 0.0, 0.0))

    # Concealed upper bus pipes + braided stealth conduit loom inside wall header channel
    b.tube((-0.98, 0.20, 2.28), (0.98, 0.20, 2.28), 0.024, "va_pipe_power_gold", segs=14)
    b.tube((-0.98, 0.25, 2.35), (0.98, 0.25, 2.35), 0.022, "va_pipe_coolant_cyan", segs=14)
    t3.add_braided_hose_loom(
        ad, p0=(-0.94, 0.16, 2.32), p1=(-0.32, 0.13, 2.26),
        p2=(+0.32, 0.13, 2.26), p3=(+0.94, 0.16, 2.32),
        radius=0.015, strands=2, segs=18, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )
    b.add_socket("wall_left", (-1.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    b.add_socket("wall_right", (1.0, 0.0, 0.0), (1.0, 0.0, 0.0))


def build_va_int_bulkhead_chevron_door_2m(b: VardaKitBuilder) -> None:
    """2. Razor-chamfered hexagonal stealth pressure bulkhead w/ split chevron pocket door, tracks & biometric keypads."""
    ad = _va_ad(b)

    outer = [(-1.42, 0.0), (1.42, 0.0), (1.42, 2.04), (0.76, 2.66), (-0.76, 2.66), (-1.42, 2.04)]
    inner = [(-0.76, 0.04), (0.76, 0.04), (0.86, 1.08), (0.52, 2.12), (-0.52, 2.12), (-0.86, 1.08)]
    b.hollow_frame_extrude(outer, inner, 0.42, axis="X", center=(0.0, 0.0, 0.0), mat="va_int_frame_carbon", bucket="heavy")

    jamb_out = [(-0.86, 0.04), (0.86, 0.04), (0.96, 1.08), (0.58, 2.20), (-0.58, 2.20), (-0.96, 1.08)]
    b.hollow_frame_extrude(jamb_out, inner, 0.46, axis="X", center=(0.0, 0.0, 0.0), mat="va_hull_obsidian_slate", bucket="mech")

    b.box((0.0, 0.0, 0.022), (0.48, 1.54, 0.044), "va_hull_stealth_carbon", bucket="mech")
    b.stencil_quad((0.0, 0.0, 0.046), 1.38, 0.14, region="hazard_chevrons", facing="+Z", yaw_z=math.pi * 0.5)
    b.box((0.0, 0.0, 0.046), (0.022, 1.34, 0.008), "va_emi_ice_cyan", bucket="raw")

    # Tier-3 Overhead Sliding Door Track & Twin Hydraulic Pocket-Door Actuators!
    t3.add_sliding_door_track_and_seal(
        ad, center=(0.0, 0.0, 2.10), length=1.42, track_w=0.16, track_h=0.072, is_overhead=True,
        rot=(0.0, 0.0, math.pi * 0.5), track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="frame",
    )

    for sy in (-1.0, 1.0):
        y_outer = sy * 0.96
        y_top = sy * 0.58
        y_mid = sy * 0.44
        y_bot = sy * 0.60
        leaf_pts = [(y_outer, 0.05), (y_bot, 0.05), (y_mid, 1.08), (y_top, 2.08), (y_outer, 2.08)]
        b.extrude_poly(leaf_pts, 0.11, axis="X", center=(0.0, 0.0, 0.0), mat="va_hull_obsidian_slate", bucket="plate")
        b.beam((0.0, y_bot, 0.08), (0.0, y_mid, 1.08), 0.125, 0.044, "va_hull_titanium_silver", bucket="mech")
        b.beam((0.0, y_mid, 1.08), (0.0, y_top, 2.05), 0.125, 0.044, "va_hull_titanium_silver", bucket="mech")
        b.beam((0.0, y_bot - sy * 0.022, 0.12), (0.0, y_mid - sy * 0.022, 1.08), 0.022, 0.016, "va_emi_ice_cyan", bucket="raw")
        b.beam((0.0, y_mid - sy * 0.022, 1.08), (0.0, y_top - sy * 0.022, 2.00), 0.022, 0.016, "va_emi_ice_cyan", bucket="raw")
        for lz in (0.62, 1.08, 1.54):
            ly = y_mid if abs(lz - 1.08) < 0.1 else (y_mid + y_top) * 0.5
            b.cylinder((0.0, ly - sy * 0.03, lz), 0.022, 0.075, "va_gold_busbar", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        for sx in (-1.0, 1.0):
            b.box((sx * 0.060, sy * 0.74, 1.08), (0.010, 0.34, 0.075), "va_accent_cobalt", bucket="fine")
            b.box((sx * 0.062, sy * 0.74, 1.02), (0.010, 0.34, 0.018), "va_accent_gold", bucket="fine")
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(0.0, sy * 1.18, 2.26), p1=(0.0, sy * 0.58, 2.26), barrel_r=0.030,
            extend_frac=0.48, stages=2, barrel_mat="hull", collar_mat="accent", rod_mat="chrome",
        )

    # Fore & Aft bulkhead architectural dressing: Fresnel status beacons, reactive armor tiles, hooded MFD & keypad!
    for sx in (-1.0, 1.0):
        face_str = "+X" if sx > 0 else "-X"
        yaw_face = math.pi * 0.5 if sx > 0 else -math.pi * 0.5
        b.chamfer_box((sx * 0.23, 0.0, 2.23), (0.065, 1.02, 0.20), cut=0.025, mat="va_hull_stealth_carbon", bucket="mech", axis="X")
        b.stencil_quad((sx * 0.266, 0.0, 2.24), 0.78, 0.145, region="varda_badge", facing=face_str)
        b.box((sx * 0.258, 0.0, 2.125), (0.032, 0.48, 0.022), "va_emi_ice_cyan", bucket="raw")
        for sy in (-0.64, +0.64):
            t3.add_fresnel_strobe_beacon(
                ad, center=(sx * 0.22, sy, 2.23), radius=0.044, height=0.095, guard_posts=4,
                rot=(0.0, sx * math.pi * 0.5, 0.0), base_mat="gunmetal", cage_mat="dark",
                reflector_mat="chrome", emitter_mat="emi_cyan",
            )
        # Side sculpted reactive-ceramic armor cheek tiles!
        for sy in (-1.0, 1.0):
            t3.add_ballistic_reactive_armor_tile(
                ad, center=(sx * 0.23, sy * 1.16, 0.62), width=0.36, height=0.44, thick=0.046,
                rot=(0.0, 0.0, yaw_face), tile_mat="hull", frame_mat="gunmetal",
                backing_mat="dark", bolt_mat="brass", stripe_mat="accent",
            )
            t3.add_ballistic_reactive_armor_tile(
                ad, center=(sx * 0.23, sy * 1.16, 1.76), width=0.36, height=0.40, thick=0.046,
                rot=(0.0, 0.0, yaw_face), tile_mat="hull", frame_mat="gunmetal",
                backing_mat="dark", bolt_mat="brass", stripe_mat="accent_blue",
            )
        # Interactive stealth biometric keypad + recessed hatch-lock MFD on right jamb!
        ky = 1.08 * sx
        t3.add_recessed_mfd_bezel_screen(
            ad, center=(sx * 0.25, ky, 1.40), width=0.24, height=0.20, depth=0.048,
            tile="hatch_lock", hood_depth=0.022, rot=(0.0, 0.0, yaw_face),
            bezel_mat="hull", recess_mat="dark", key_mat="frame", led_mat="emi_cyan",
        )
        t3.add_keypad_access_terminal(
            ad, center=(sx * 0.26, ky, 1.14), width=0.17, height=0.24, depth=0.046,
            rot=(0.0, 0.0, yaw_face), housing_mat="gunmetal", recess_mat="dark",
            key_mat="frame", scan_mat="emi_cyan", status_mat="emi_green",
        )
        # Manual emergency pressure release compression latch + grab bar on opposite jamb!
        t3.add_compression_latch_handle(
            ad, center=(sx * 0.24, -ky, 1.18), width=0.14, height=0.22, depth=0.038,
            rot=(0.0, 0.0, yaw_face), housing_mat="dark", paddle_mat="hazard", pin_mat="chrome",
        )


def build_va_int_floor_grate_spine_2m(b: VardaKitBuilder) -> None:
    """3. Flush machined dark-titanium deck w/ full open-bar grated center conduit trench (ZERO translucent glass!)."""
    ad = _va_ad(b)

    b.box((0.0, 0.0, -0.22), (2.0, 2.40, 0.04), "va_armor_ram_dark", bucket="heavy")

    # Solid flush machined dark-titanium side walkways (|Y| in [0.46, 1.20], walkable plane Z = 0.00!)
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * 0.83, -0.10), (2.0, 0.74, 0.20), "va_floor_titanium_deck", bucket="plate")
        for tx in (-0.50, 0.50):
            b.chamfer_box((tx, sy * 0.84, -0.008), (0.94, 0.62, 0.018), cut=0.036, mat="va_hull_obsidian_slate", bucket="mech")
            t3.add_tie_down_d_ring_recess(
                ad, center=(tx, sy * 0.94, -0.012), size=0.19, depth=0.036, ring_r=0.048,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )
            t3.add_recessed_hex_bolt_plate(
                ad, center=(tx, sy * 0.64, -0.018), width=0.38, height=0.20, thick=0.010,
                cols=2, rows=2, bolt_r=0.007, plate_mat="hull", bolt_mat="brass",
            )
        b.box((0.0, sy * 0.465, -0.022), (2.0, 0.058, 0.048), "va_hull_titanium_silver", bucket="mech")
        b.box((0.0, sy * 0.515, -0.001), (1.96, 0.020, 0.006), "va_accent_gold", bucket="fine")
        b.box((0.0, sy * 0.432, -0.048), (1.94, 0.014, 0.016), "va_emi_ice_cyan" if sy > 0 else "va_emi_gold", bucket="raw")
        t3.add_rivet_seam_strip(
            ad, p0=(-0.96, sy * 0.465, -0.006), p1=(+0.96, sy * 0.465, -0.006),
            width=0.036, thick=0.006, pitch=0.14, rivet_r=0.004, up=(0.0, 0.0, 1.0),
            strip_mat="frame", rivet_mat="brass",
        )

    for jx in (-0.88, -0.30, 0.30, 0.88):
        b.box((jx, 0.0, -0.18), (0.055, 0.90, 0.050), "va_int_frame_carbon", bucket="mech")

    # LIVE GLOWING CYAN & GOLD POWER-COOLANT BUS TRUNKS + BRAIDED TELEMETRY LOOMS INSIDE CENTER SPINE TRENCH!
    for py in (-0.30, -0.18):
        b.tube((-1.0, py, -0.108), (1.0, py, -0.108), 0.036, "va_pipe_power_gold", segs=16)
        for cx in (-0.66, 0.0, 0.66):
            b.cylinder((cx, py, -0.108), 0.046, 0.052, "va_int_frame_carbon", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((cx, py, -0.108), 0.048, 0.016, "va_emi_gold", segs=14, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    for cy in (0.18, 0.30):
        b.tube((-1.0, cy, -0.108), (1.0, cy, -0.108), 0.036, "va_pipe_coolant_cyan", segs=16)
        for cx in (-0.66, 0.0, 0.66):
            b.cylinder((cx, cy, -0.108), 0.046, 0.052, "va_titanium_bare", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((cx, cy, -0.108), 0.048, 0.016, "va_emi_ice_cyan", segs=14, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    b.tube((-1.0, 0.0, -0.118), (1.0, 0.0, -0.118), 0.022, "va_emi_cobalt", segs=14, bucket="raw")
    for sy in (-0.08, +0.08):
        t3.add_braided_hose_loom(
            ad, p0=(-0.98, sy, -0.145), p1=(-0.34, sy * 1.3, -0.135),
            p2=(+0.34, sy * 0.8, -0.150), p3=(+0.98, sy, -0.145),
            radius=0.013, strands=2, segs=18, ring_segs=8, n_clamps=3,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )

    # FULL-WIDTH 3D OPEN-BAR TIER-3 GRATED CONDUIT TRENCH FRAMES FLUSH AT Z = 0.0 (replaces smoked glass!)
    for gx in (-0.495, +0.495):
        t3.add_grated_trench_frame(
            ad, center=(gx, 0.0, -0.034), length=0.96, width=0.86, depth=0.052, bar_pitch=0.072,
            frame_mat="hull", grate_mat="grate", trough_mat="dark", bolt_mat="brass",
        )


def build_va_int_ceiling_stealth_spine_2m(b: VardaKitBuilder) -> None:
    """4. Faceted inverted-V stealth overhead spine w/ recessed ice-cyan light strips, coping & braided ducts."""
    ad = _va_ad(b)

    shell_pts = [
        (-1.42, 2.08), (-1.42, 2.20), (-0.70, 2.74), (0.0, 2.58), (0.70, 2.74), (1.42, 2.20), (1.42, 2.08),
        (1.22, 2.08), (0.64, 2.60), (0.0, 2.44), (-0.64, 2.60), (-1.22, 2.08),
    ]
    b.extrude_poly(shell_pts, 2.0, axis="X", center=(0.0, 0.0, 0.0), mat="va_armor_ram_dark", bucket="heavy")

    rib_pts = [
        (-1.38, 2.06), (-1.38, 2.18), (-0.68, 2.70), (0.0, 2.54), (0.68, 2.70), (1.38, 2.18), (1.38, 2.06),
        (1.16, 2.06), (0.62, 2.52), (0.0, 2.36), (-0.62, 2.52), (-1.16, 2.06),
    ]
    for sx in (-1.0, 1.0):
        b.extrude_poly(rib_pts, 0.15, axis="X", center=(sx * 0.92, 0.0, 0.0), mat="va_int_frame_carbon", bucket="heavy")
        for sy in (-1.0, 1.0):
            t3.add_gusset_bracket_rib(
                ad, center=(sx * 0.92, sy * 1.16, 2.08), length=0.22, height=0.22, thick=0.020,
                flange_w=0.056, lightening_holes=1, rot=(0.0, 0.0, -sy * math.pi * 0.5),
                mat="gunmetal", flange_mat="frame", bolt_mat="brass",
            )
    b.extrude_poly(rib_pts, 0.08, axis="X", center=(0.0, 0.0, 0.0), mat="va_hull_obsidian_slate", bucket="mech")

    # Central inverted-V brushed titanium dorsal keel spine beam + riveted seam strip!
    keel_pts = [(-0.26, 2.50), (0.26, 2.50), (0.16, 2.35), (0.0, 2.29), (-0.16, 2.35)]
    b.extrude_poly(keel_pts, 1.96, axis="X", center=(0.0, 0.0, 0.0), mat="va_hull_titanium_silver", bucket="plate")
    b.box((0.0, 0.0, 2.295), (1.84, 0.036, 0.018), "va_accent_gold", bucket="fine")
    t3.add_rivet_seam_strip(
        ad, p0=(-0.92, 0.0, 2.29), p1=(+0.92, 0.0, 2.29),
        width=0.044, thick=0.007, pitch=0.14, rivet_r=0.004, up=(0.0, 0.0, -1.0),
        strip_mat="gunmetal", rivet_mat="brass",
    )

    # Twin recessed angled ice-cyan & cool-white architectural edge light strips + Tier-3 louver diffusers!
    for sy in (-1.0, 1.0):
        b.push_tr((0.0, sy * 0.66, 2.48), (sy * 0.40, 0.0, 0.0))
        b.box((0.0, 0.0, 0.038), (1.72, 0.28, 0.052), "va_int_frame_carbon", bucket="mech")
        b.box((0.0, 0.0, 0.012), (1.64, 0.11, 0.018), "va_emi_white", bucket="raw")
        b.box((0.0, -sy * 0.09, 0.012), (1.64, 0.028, 0.018), "va_emi_ice_cyan", bucket="raw")
        t3.add_angled_louver_vent_grille(
            ad, center=(0.0, 0.0, 0.006), width=1.58, height=0.22, depth=0.032,
            blade_count=10, angle_deg=25.0, rot=(math.pi * 0.5, 0.0, 0.0),
            frame_mat="dark", blade_mat="hull", bolt_mat="brass",
        )
        b.pop_xform()

    # Slim parallel brushed-titanium air/coolant overhead ducts + Tier-3 braided stealth cable looms!
    for sy in (-1.0, 1.0):
        b.tube((-1.0, sy * 0.32, 2.54), (1.0, sy * 0.32, 2.54), 0.048, "va_titanium_bare", segs=16)
        b.tube((-1.0, sy * 0.44, 2.56), (1.0, sy * 0.44, 2.56), 0.028, "va_pipe_coolant_cyan" if sy > 0 else "va_pipe_power_gold", segs=14)
        t3.add_braided_hose_loom(
            ad, p0=(-0.96, sy * 0.38, 2.50), p1=(-0.32, sy * 0.36, 2.48),
            p2=(+0.32, sy * 0.36, 2.48), p3=(+0.96, sy * 0.38, 2.50),
            radius=0.014, strands=2, segs=18, ring_segs=8, n_clamps=3,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )

    # Recessed stealth cabin Fresnel status strobes along center keel spine
    for nx in (-0.52, 0.52):
        t3.add_fresnel_strobe_beacon(
            ad, center=(nx, 0.0, 2.28), radius=0.044, height=0.095, guard_posts=4,
            rot=(math.pi, 0.0, 0.0), base_mat="hull", cage_mat="dark",
            reflector_mat="chrome", emitter_mat="emi_cyan" if nx > 0 else "emi_amber",
        )


def build_va_int_boarding_ladder_retractable(b: VardaKitBuilder) -> None:
    """5. Sleek fighter/courier telescoping fuselage boarding ladder w/ illuminated treads, pistons & recessed pocket."""
    ad = _va_ad(b)

    outer = [(-0.36, 0.96), (0.36, 0.96), (0.42, 1.44), (0.34, 1.92), (-0.34, 1.92), (-0.42, 1.44)]
    inner = [(-0.27, 1.04), (0.27, 1.04), (0.32, 1.44), (0.25, 1.84), (-0.25, 1.84), (-0.32, 1.44)]
    b.hollow_frame_extrude(outer, inner, 0.24, axis="Y", center=(0.0, 0.10, 0.0), mat="va_hull_stealth_carbon", bucket="heavy")
    b.box((0.0, 0.21, 1.44), (0.64, 0.06, 0.84), "va_armor_ram_dark", bucket="mech")
    t3.add_recessed_hex_bolt_plate(
        ad, center=(0.0, 0.175, 1.44), width=0.52, height=0.58, thick=0.016,
        cols=2, rows=3, bolt_r=0.008, rot=(math.pi * 0.5, 0.0, 0.0),
        plate_mat="gunmetal", bolt_mat="brass",
    )
    b.sawtooth_edge((0.0, -0.02, 1.91), 0.62, tooth_w=0.12, tooth_d=0.04, thick=0.018, mat="va_hull_titanium_silver", rot=(math.pi * 0.5, 0.0, 0.0))
    b.stencil_quad((0.0, -0.024, 1.86), 0.44, 0.075, region="rescue_canopy", facing="-Y")
    # External pocket access release latch & micro security keypad!
    t3.add_compression_latch_handle(
        ad, center=(+0.34, -0.020, 1.44), width=0.09, height=0.14, depth=0.026,
        housing_mat="dark", paddle_mat="hazard", pin_mat="chrome",
    )
    t3.add_keypad_access_terminal(
        ad, center=(-0.34, -0.020, 1.44), width=0.11, height=0.18, depth=0.028,
        housing_mat="gunmetal", recess_mat="dark", key_mat="frame", scan_mat="emi_cyan", status_mat="emi_green",
    )

    # Hinged lower pocket cover panel swung open cleanly underneath + knuckle hinge!
    t3.add_hinge_knuckle_pin(
        ad, center=(0.0, -0.018, 0.98), length=0.38, leaf_w=0.042, leaf_t=0.010,
        knuckle_r=0.011, knuckles=5, rot=(0.0, math.pi * 0.5, 0.0), mat="gunmetal", pin_mat="chrome",
    )
    b.push_tr((0.0, -0.02, 0.98), (math.radians(-68.0), 0.0, 0.0))
    b.chamfer_box((0.0, 0.0, -0.22), (0.58, 0.036, 0.44), cut=0.024, mat="va_hull_obsidian_slate", bucket="plate", axis="Y")
    b.box((0.0, -0.020, -0.22), (0.48, 0.010, 0.032), "va_accent_gold", bucket="fine")
    b.pop_xform()

    # Twin telescoping brushed-titanium + mirror-chrome fighter ladder stringers + Tier-3 pneumatic retract pistons!
    p_top_y, p_top_z = 0.06, 1.62
    p_bot_y, p_bot_z = -0.68, 0.04
    for sx in (-0.20, 0.20):
        mid_y = (p_top_y + p_bot_y) * 0.52
        mid_z = (p_top_z + p_bot_z) * 0.52
        b.tube((sx, p_top_y, p_top_z), (sx, mid_y, mid_z), 0.024, "va_hull_titanium_silver", segs=16)
        b.tube((sx, mid_y, mid_z), (sx, p_bot_y, p_bot_z), 0.017, "va_chrome_rod", segs=16)
        b.sphere((sx, mid_y, mid_z), 0.028, "va_accent_gold", u_segs=14, v_segs=10)
        b.chamfer_box((sx, p_bot_y, 0.022), (0.068, 0.11, 0.044), cut=0.012, mat="va_hose_rubber", bucket="fine")
        b.clevis_yoke((sx, p_top_y + 0.04, p_top_z), rot=(math.pi * 0.5, 0.0, 0.0), width=0.075, depth=0.085, pin_r=0.014, mat="va_hull_obsidian_slate")
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(sx * 1.15, 0.14, 1.24), p1=(sx, (p_top_y + mid_y) * 0.5, (p_top_z + mid_z) * 0.5),
            barrel_r=0.016, extend_frac=0.48, stages=2, barrel_mat="hull", collar_mat="accent", rod_mat="chrome",
        )
    t3.add_braided_hose_loom(
        ad, p0=(-0.22, 0.15, 1.56), p1=(-0.26, 0.06, 1.38),
        p2=(-0.24, 0.04, 1.18), p3=(-0.20, 0.12, 1.08),
        radius=0.010, strands=2, segs=14, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )

    n_steps = 6
    for i in range(n_steps):
        t = (i + 0.65) / (n_steps + 0.3)
        sy = p_bot_y + (p_top_y - p_bot_y) * t
        sz = p_bot_z + (p_top_z - p_bot_z) * t
        b.chamfer_box((0.0, sy, sz), (0.39, 0.095, 0.026), cut=0.008, mat="va_hull_obsidian_slate", bucket="mech")
        for gx in (-0.12, -0.06, 0.0, 0.06, 0.12):
            b.box((gx, sy, sz + 0.014), (0.014, 0.068, 0.006), "va_titanium_bare", bucket="fine")
        b.box((0.0, sy - 0.048, sz), (0.34, 0.008, 0.012), "va_emi_ice_cyan" if i % 2 == 0 else "va_emi_white", bucket="raw")

    b.bezier_hose((0.20, 0.08, 1.62), (0.24, -0.18, 1.88), (0.24, -0.34, 1.62), (0.20, -0.24, 1.26),
                  radius=0.013, segs=18, ring_segs=10, mat="va_titanium_bare", clamp_mat="va_accent_gold", n_clamps=1)
    b.box((0.0, 0.16, 1.76), (0.38, 0.022, 0.022), "va_emi_ice_cyan", bucket="raw")


def build_va_int_crew_jumpseat_pod_2m(b: VardaKitBuilder) -> None:
    """6. Tactical drop-bay jump seat w/ tufted pads, reactive bulkhead & armored weapon/suit locker (ZERO glass!)."""
    ad = _va_ad(b)

    # Outer faceted stealth alcove shell (2.00m W x 0.88m D x 2.35m H, open face toward -Y)
    b.box((0.0, 0.40, 1.175), (2.00, 0.08, 2.35), "va_int_wall_slate", bucket="plate")
    for sx in (-1.0, 1.0):
        b.box((sx * 0.96, 0.0, 1.175), (0.08, 0.88, 2.35), "va_int_frame_carbon", bucket="heavy")
    b.box((0.0, 0.0, 2.28), (2.00, 0.88, 0.14), "va_int_frame_carbon", bucket="heavy")
    b.box((0.0, 0.0, 0.05), (2.00, 0.88, 0.10), "va_floor_titanium_deck", bucket="heavy")
    b.box((0.02, 0.06, 1.18), (0.06, 0.72, 2.16), "va_hull_stealth_carbon", bucket="mech")
    b.box((0.02, -0.30, 1.18), (0.044, 0.024, 2.08), "va_hull_titanium_silver", bucket="fine")
    b.box((0.0, -0.42, 2.24), (1.88, 0.045, 0.085), "va_hull_obsidian_slate", bucket="mech")
    b.box((0.0, -0.445, 2.24), (1.60, 0.012, 0.022), "va_accent_gold", bucket="fine")
    b.box((0.0, -0.26, 2.19), (1.76, 0.032, 0.020), "va_emi_ice_cyan", bucket="raw")
    b.stencil_quad((-0.46, -0.446, 2.28), 0.48, 0.10, region="squadron_stripe", facing="-Y")

    # === LEFT BAY (X = -0.46): TACTICAL DROP-BAY JUMP SEAT w/ TUFTED PADS, HARNESS LATCHES & REACTIVE BULKHEAD ===
    jx = -0.46
    # Reactive-ceramic armored bulkhead backing panel behind drop-seat!
    for rz in (0.78, 1.38, 1.88):
        t3.add_ballistic_reactive_armor_tile(
            ad, center=(jx, 0.34, rz), width=0.76, height=0.42, thick=0.052,
            tile_mat="hull", frame_mat="gunmetal", backing_mat="dark", bolt_mat="brass", stripe_mat="accent_blue",
        )
    b.chamfer_box((jx, 0.28, 0.98), (0.58, 0.12, 1.24), cut=0.04, mat="va_hull_stealth_carbon", bucket="heavy")
    for sx in (-0.22, 0.22):
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(jx + sx, 0.30, 0.16), p1=(jx + sx, 0.06, 0.44), barrel_r=0.022,
            extend_frac=0.48, stages=2, barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome",
        )
        t3.add_gusset_bracket_rib(
            ad, center=(jx + sx, 0.28, 0.42), length=0.22, height=0.20, thick=0.018,
            flange_w=0.048, lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="gunmetal", flange_mat="dark", bolt_mat="brass",
        )
    # Folding seat pan & tufted dark alcantara ergonomic cushion (facing -Y!)
    b.chamfer_box((jx, 0.02, 0.45), (0.56, 0.50, 0.065), cut=0.04, mat="va_hull_obsidian_slate", bucket="plate")
    t3.add_tufted_bolster_cushion(
        ad, center=(jx, 0.00, 0.51), width=0.50, depth=0.44, thick=0.082, bolster_h=0.034,
        tufts_x=3, tufts_y=2, cushion_mat="fabric", welt_mat="accent_blue", button_mat="frame",
    )
    b.push_tr((jx, 0.22, 0.52), (math.radians(-12.0), 0.0, 0.0))
    t3.add_tufted_bolster_cushion(
        ad, center=(0.0, -0.06, 0.24), width=0.44, depth=0.30, thick=0.072, bolster_h=0.030,
        tufts_x=2, tufts_y=2, rot=(math.pi * 0.5, 0.0, 0.0),
        cushion_mat="fabric", welt_mat="accent_blue", button_mat="frame",
    )
    t3.add_tufted_bolster_cushion(
        ad, center=(0.0, -0.06, 0.56), width=0.48, depth=0.28, thick=0.076, bolster_h=0.038,
        tufts_x=3, tufts_y=2, rot=(math.pi * 0.5, 0.0, 0.0),
        cushion_mat="va_alcantara_stitch", welt_mat="accent_blue", button_mat="brass",
    )
    b.chamfer_box((0.0, -0.02, 0.86), (0.30, 0.10, 0.22), cut=0.045, mat="va_hull_titanium_silver", bucket="plate")
    t3.add_tufted_bolster_cushion(
        ad, center=(0.0, -0.075, 0.86), width=0.22, depth=0.17, thick=0.052, bolster_h=0.018,
        tufts_x=2, tufts_y=1, rot=(math.pi * 0.5, 0.0, 0.0),
        cushion_mat="fabric", welt_mat="dark", button_mat="frame",
    )
    # 4-point cobalt & gold crash harness straps + rotary quick-release titanium buckle & latches
    for sx in (-0.11, 0.11):
        b.beam((sx, -0.10, 0.72), (sx * 0.55, -0.13, 0.28), 0.044, 0.012, "va_accent_cobalt", bucket="fine")
        b.box((sx, -0.11, 0.54), (0.048, 0.016, 0.024), "va_accent_gold", bucket="fine")
        b.ring((sx * 0.92, -0.105, 0.65), 0.020, 0.012, 0.008, "va_titanium_bare", segs=14, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((0.0, -0.14, 0.28), 0.038, 0.022, "va_titanium_bare", segs=16, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, -0.146, 0.28), 0.042, 0.032, 0.012, "va_gold_busbar", segs=16, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.pop_xform()
    b.grab_handle((jx, -0.18, 2.04), length=0.52, standoff=0.068, radius=0.013, mat="va_hazard_gold", base_mat="va_int_frame_carbon", rot=(math.pi, 0.0, 0.0))
    t3.add_grated_trench_frame(
        ad, center=(jx, -0.14, 0.115), length=0.52, width=0.22, depth=0.032, bar_pitch=0.046,
        frame_mat="hull", grate_mat="grate", trough_mat="dark", bolt_mat="brass",
    )

    # === RIGHT BAY (X = +0.49): ARMORED WEAPON & FLIGHT-SUIT LOCKER w/ LOUVER VENTS, LATCHES & SUIT MFD ===
    lx = 0.49
    b.box((lx, 0.12, 1.18), (0.78, 0.52, 1.96), "va_armor_ram_dark", bucket="mech")
    # Upper louver vent header + stealth helmet on illuminated titanium cradle (OPAQUE gold metallic visor — ZERO glass!)
    t3.add_angled_louver_vent_grille(
        ad, center=(lx, 0.16, 2.05), width=0.68, height=0.16, depth=0.040,
        blade_count=5, angle_deg=30.0, frame_mat="dark", blade_mat="frame", bolt_mat="brass",
    )
    b.chamfer_box((lx, 0.08, 1.62), (0.72, 0.44, 0.038), cut=0.018, mat="va_hull_obsidian_slate", bucket="mech")
    b.sphere((lx - 0.14, 0.04, 1.80), (0.145, 0.16, 0.155), "va_hull_stealth_carbon", u_segs=24, v_segs=16)
    b.sphere((lx - 0.14, -0.05, 1.80), (0.125, 0.095, 0.10), "va_gold_busbar", u_segs=20, v_segs=12)
    b.box((lx - 0.14, 0.04, 1.95), (0.034, 0.22, 0.020), "va_accent_gold", bucket="fine")
    # Tactical G-suit armored flight chest rig + O2 bailout bottle + braided umbilical + hooded suit diagnostics MFD!
    b.chamfer_box((lx - 0.10, 0.10, 1.12), (0.42, 0.18, 0.52), cut=0.05, mat="va_hull_obsidian_slate", bucket="plate")
    b.chamfer_box((lx - 0.10, -0.005, 1.18), (0.28, 0.045, 0.24), cut=0.025, mat="va_hull_titanium_silver", bucket="fine")
    b.box((lx - 0.10, -0.030, 1.24), (0.16, 0.012, 0.028), "va_accent_cobalt", bucket="fine")
    b.box((lx - 0.10, -0.030, 1.12), (0.08, 0.012, 0.020), "va_emi_hud_green", bucket="raw")
    b.cylinder((lx + 0.24, 0.10, 1.12), 0.056, 0.48, "va_hull_titanium_silver", segs=18, bucket="smooth")
    b.ring((lx + 0.24, 0.10, 1.28), 0.060, 0.054, 0.045, "va_emi_hud_green", segs=18, bucket="raw")
    t3.add_braided_hose_loom(
        ad, p0=(lx + 0.24, 0.10, 1.38), p1=(lx + 0.22, -0.06, 1.50),
        p2=(lx + 0.05, -0.06, 1.46), p3=(lx - 0.04, 0.02, 1.34),
        radius=0.012, strands=2, segs=16, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(lx + 0.18, -0.04, 1.80), width=0.28, height=0.22, depth=0.048,
        tile="life_support", hood_depth=0.020,
        bezel_mat="hull", recess_mat="dark", key_mat="frame", led_mat="emi_green",
    )
    # Recessed tactical briefing holo-emitter puck on locker shelf + compression lock latch on lower survival drawer!
    t3.add_holo_projector_emitter_lens(
        ad, center=(lx + 0.16, -0.02, 1.635), radius=0.055, height=0.034,
        housing_mat="hull", baffle_mat="dark", ring_mat="frame", emitter_mat="emi_cyan",
    )
    b.chamfer_box((lx, 0.02, 0.34), (0.74, 0.56, 0.46), cut=0.025, mat="va_hull_obsidian_slate", bucket="plate")
    t3.add_recessed_drawer_pull_front(
        ad, center=(lx, -0.26, 0.42), width=0.66, height=0.19, thick=0.026,
        front_mat="gunmetal", recess_mat="dark", pull_mat="frame", trim_mat="hull",
    )
    t3.add_compression_latch_handle(
        ad, center=(lx + 0.22, -0.264, 0.22), width=0.11, height=0.14, depth=0.028,
        housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )
    t3.add_keypad_access_terminal(
        ad, center=(lx - 0.22, -0.264, 0.22), width=0.13, height=0.16, depth=0.028,
        housing_mat="hull", recess_mat="dark", key_mat="frame", scan_mat="emi_cyan", status_mat="emi_green",
    )


def build_va_int_external_hatch_bay_frame(b: VardaKitBuilder) -> None:
    """7. Flush faceted exterior fuselage maintenance access bay frame w/ hinged pneumatic strut door & blind-mate bay."""
    ad = _va_ad(b)

    outer = [(-0.72, 0.0), (0.72, 0.0), (0.72, 1.24), (0.58, 1.36), (-0.58, 1.36), (-0.72, 1.24)]
    inner = [(-0.52, 0.14), (0.52, 0.14), (0.52, 1.06), (0.42, 1.16), (-0.42, 1.16), (-0.52, 1.06)]
    b.hollow_frame_extrude(outer, inner, 0.22, axis="Y", center=(0.0, 0.11, 0.0), mat="va_hull_stealth_carbon", bucket="heavy")

    b.box((0.0, 0.70, 0.66), (1.16, 0.08, 1.18), "va_armor_ram_dark", bucket="heavy")
    for sx in (-1.0, 1.0):
        b.box((sx * 0.56, 0.42, 0.66), (0.08, 0.58, 1.18), "va_int_frame_carbon", bucket="heavy")
        t3.add_braided_hose_loom(
            ad, p0=(sx * 0.48, 0.62, 0.26), p1=(sx * 0.49, 0.48, 0.54),
            p2=(sx * 0.49, 0.48, 0.84), p3=(sx * 0.48, 0.62, 1.04),
            radius=0.012, strands=2, segs=16, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
    b.box((0.0, 0.42, 0.10), (1.16, 0.58, 0.10), "va_floor_titanium_deck", bucket="heavy")
    b.box((0.0, 0.42, 1.20), (1.16, 0.58, 0.10), "va_int_frame_carbon", bucket="heavy")

    b.sawtooth_edge((0.0, -0.005, 1.16), 0.84, tooth_w=0.14, tooth_d=0.042, thick=0.016, mat="va_hull_titanium_silver", rot=(math.pi * 0.5, 0.0, 0.0))
    b.sawtooth_edge((0.0, -0.005, 0.14), 0.96, tooth_w=0.16, tooth_d=0.042, thick=0.016, mat="va_hull_titanium_silver", rot=(-math.pi * 0.5, 0.0, 0.0))
    for sx in (-0.62, 0.62):
        b.box((sx, -0.006, 0.65), (0.042, 0.016, 0.94), "va_accent_cobalt", bucket="fine")
        t3.add_rivet_seam_strip(
            ad, p0=(sx, -0.006, 0.22), p1=(sx, -0.006, 1.08),
            width=0.040, thick=0.007, pitch=0.12, rivet_r=0.004, up=(0.0, -1.0, 0.0),
            strip_mat="gunmetal", rivet_mat="brass",
        )
        t3.add_compression_latch_handle(
            ad, center=(sx, -0.008, 0.65), width=0.09, height=0.15, depth=0.026,
            housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
        )

    for sx in (-0.44, 0.44):
        b.chamfer_box((sx, 0.36, 0.18), (0.055, 0.62, 0.048), cut=0.010, mat="va_titanium_bare", bucket="mech")
        b.box((sx, 0.36, 0.21), (0.022, 0.60, 0.012), "va_chrome_rod", bucket="fine")
    # Rear blind-mate quick-disconnect manifold anchor flanges (gold power, cyan coolant, optical data!)
    for px, pmat, emi in ((-0.26, "va_pipe_power_gold", "va_emi_gold"), (0.0, "va_pipe_coolant_cyan", "va_emi_ice_cyan"), (0.26, "va_pipe_fuel_cobalt", "va_emi_cobalt")):
        t3.add_machined_anchor_flange(
            ad, center=(px, 0.65, 0.58), outer_r=0.075, inner_r=0.040, height=0.048,
            bolt_count=6, gusset_count=0, rot=(math.pi * 0.5, 0.0, 0.0), mat="gunmetal", bolt_mat="brass",
        )
        b.cylinder((px, 0.60, 0.58), 0.040, 0.06, pmat, segs=16, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((px, 0.58, 0.58), 0.050, 0.042, 0.012, emi, segs=16, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    b.box((0.0, 0.22, 1.14), (0.76, 0.036, 0.018), "va_emi_white", bucket="raw")
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(-0.60, -0.004, 1.22), width=0.22, height=0.16, depth=0.036,
        tile="hatch_lock", hood_depth=0.016,
        bezel_mat="hull", recess_mat="dark", key_mat="frame", led_mat="emi_cyan",
    )

    # HINGED FACETED EXTERIOR STEALTH ACCESS DOOR SWUNG OPEN UPWARD + KNUCKLE HINGES & TELESCOPING STRUTS!
    hinge_z = 1.18
    b.push_tr((0.0, 0.0, hinge_z), (math.radians(-108.0), 0.0, 0.0))
    door_pts = [(-0.50, 0.0), (0.50, 0.0), (0.50, -0.92), (0.40, -1.02), (-0.40, -1.02), (-0.50, -0.92)]
    b.extrude_poly(door_pts, 0.042, axis="Y", center=(0.0, -0.022, 0.0), mat="va_hull_stealth_carbon", bucket="plate")
    b.chamfer_box((0.0, 0.012, -0.50), (0.86, 0.028, 0.84), cut=0.04, mat="va_hull_obsidian_slate", bucket="mech", axis="Y")
    for rz in (-0.28, -0.74):
        b.box((0.0, 0.028, rz), (0.78, 0.022, 0.042), "va_hull_titanium_silver", bucket="fine")
    t3.add_recessed_hex_bolt_plate(
        ad, center=(0.0, -0.036, -0.22), width=0.64, height=0.24, thick=0.014,
        cols=3, rows=2, bolt_r=0.007, rot=(math.pi * 0.5, 0.0, 0.0),
        plate_mat="gunmetal", bolt_mat="brass",
    )
    b.stencil_quad((0.0, 0.030, -0.50), 0.56, 0.18, region="stealth_access", facing="+Y")
    b.stencil_quad((0.0, -0.046, -0.50), 0.56, 0.18, region="varda_badge", facing="-Y")
    b.box((0.0, -0.045, -0.84), (0.76, 0.012, 0.036), "va_accent_gold", bucket="fine")
    b.pop_xform()

    for sx in (-0.44, 0.44):
        t3.add_hinge_knuckle_pin(
            ad, center=(sx, -0.01, hinge_z), length=0.14, leaf_w=0.042, leaf_t=0.010,
            knuckle_r=0.013, knuckles=5, rot=(0.0, math.pi * 0.5, 0.0), mat="gunmetal", pin_mat="chrome",
        )
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(sx * 1.06, 0.16, 0.88), p1=(sx * 1.04, -0.46, 1.32), barrel_r=0.016,
            extend_frac=0.46, stages=2, barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome",
        )
    b.add_socket("s1_module_bay", (0.0, 0.36, 0.21), (0.0, -1.0, 0.0), "component_s1")


def build_va_int_airlock_ventral_collar(b: VardaKitBuilder) -> None:
    """8. Low-profile faceted ventral entry airlock / docking collar w/ grated airlock deck, keypad & Fresnel lights."""
    ad = _va_ad(b)

    outer_oct = [(math.cos(math.pi / 8 + i * math.pi / 4) * 1.05, math.sin(math.pi / 8 + i * math.pi / 4) * 1.05) for i in range(8)]
    mid_oct   = [(math.cos(math.pi / 8 + i * math.pi / 4) * 0.90, math.sin(math.pi / 8 + i * math.pi / 4) * 0.90) for i in range(8)]
    inner_oct = [(math.cos(math.pi / 8 + i * math.pi / 4) * 0.68, math.sin(math.pi / 8 + i * math.pi / 4) * 0.68) for i in range(8)]

    b.hollow_frame_extrude(outer_oct, inner_oct, 0.28, axis="Z", center=(0.0, 0.0, 0.14), mat="va_hull_stealth_carbon", bucket="heavy")
    b.hollow_frame_extrude(mid_oct, inner_oct, 0.10, axis="Z", center=(0.0, 0.0, 0.33), mat="va_hull_titanium_silver", bucket="mech")

    b.torus((0.0, 0.0, 0.39), 0.79, 0.042, "va_hose_rubber", major_segs=36, minor_segs=14)
    b.ring((0.0, 0.0, 0.382), 0.73, 0.70, 0.016, "va_emi_ice_cyan", segs=32, bucket="raw")

    # Recessed faceted inner pressure iris hatch lid w/ grated airlock deck pads, rotary wheel & holo docking beacon!
    b.cylinder((0.0, 0.0, 0.12), 0.69, 0.08, "va_hull_obsidian_slate", segs=8, bucket="plate", rot=(0.0, 0.0, math.pi / 8))
    for i in range(6):
        a = 2.0 * math.pi * i / 6
        b.push_tr((0.0, 0.0, 0.165), (0.0, 0.0, a))
        b.chamfer_box((0.32, 0.0, 0.0), (0.38, 0.18, 0.026), cut=0.022, mat="va_int_wall_slate", bucket="mech")
        b.box((0.46, 0.0, 0.015), (0.08, 0.024, 0.010), "va_accent_gold", bucket="fine")
        t3.add_grated_trench_frame(
            ad, center=(0.36, 0.0, 0.010), length=0.26, width=0.14, depth=0.020, bar_pitch=0.044,
            frame_mat="hull", grate_mat="grate", trough_mat="dark", bolt_mat="brass",
        )
        b.pop_xform()
    t3.add_rotary_handwheel_valve(
        ad, center=(0.0, 0.0, 0.165), radius=0.16, spokes=6, stem_h=0.11,
        wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome", nut_mat="brass",
    )
    b.stencil_quad((0.0, -0.38, 0.175), 0.46, 0.11, region="varda_badge", facing="+Z")

    # 6 angled stealth alignment locking jaws w/ gussets + 4 opaque Fresnel docking guide beacons!
    for i in range(6):
        a = i * math.pi / 3.0 + math.pi / 6.0
        b.push_tr((0.0, 0.0, 0.34), (0.0, 0.0, a))
        b.push_tr((0.88, 0.0, 0.09), (0.0, math.radians(-28.0), 0.0))
        b.chamfer_box((0.0, 0.0, 0.0), (0.08, 0.34, 0.24), cut=0.024, mat="va_hull_obsidian_slate", bucket="heavy")
        b.box((-0.028, 0.0, 0.09), (0.036, 0.28, 0.048), "va_accent_cobalt", bucket="fine")
        b.pop_xform()
        t3.add_gusset_bracket_rib(
            ad, center=(0.76, 0.0, -0.04), length=0.16, height=0.16, thick=0.018,
            flange_w=0.048, lightening_holes=1, mat="hull", flange_mat="gunmetal", bolt_mat="brass",
        )
        b.pop_xform()
    for i in range(4):
        a = i * math.pi * 0.5
        b.push_tr((math.cos(a) * 0.86, math.sin(a) * 0.86, 0.35), (0.0, 0.0, a))
        b.chamfer_box((0.08, 0.0, 0.0), (0.12, 0.18, 0.065), cut=0.018, mat="va_int_frame_carbon", bucket="mech")
        t3.add_fresnel_strobe_beacon(
            ad, center=(0.08, 0.0, 0.032), radius=0.038, height=0.082, guard_posts=4,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_warm",
        )
        b.pop_xform()

    # Recessed interior airlock keypad, hooded MFD & optical alignment emitter on collar rim shoulders!
    b.push_tr((0.0, -0.84, 0.36), (math.radians(-32.0), 0.0, 0.0))
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(-0.09, 0.0, 0.016), width=0.22, height=0.15, depth=0.040,
        tile="hatch_lock", hood_depth=0.016, rot=(-math.pi * 0.5, 0.0, 0.0),
        bezel_mat="hull", recess_mat="dark", key_mat="frame", led_mat="emi_cyan",
    )
    t3.add_keypad_access_terminal(
        ad, center=(+0.11, 0.0, 0.016), width=0.12, height=0.15, depth=0.032,
        rot=(-math.pi * 0.5, 0.0, 0.0), housing_mat="gunmetal", recess_mat="dark",
        key_mat="frame", scan_mat="emi_cyan", status_mat="emi_green",
    )
    b.pop_xform()
    t3.add_holo_projector_emitter_lens(
        ad, center=(0.0, +0.84, 0.36), radius=0.072, height=0.048,
        housing_mat="hull", baffle_mat="dark", ring_mat="frame", emitter_mat="emi_cyan",
    )


INTERIOR_BUILDERS: dict[str, tuple[Callable[[VardaKitBuilder], None], dict]] = {
    "va_int_corridor_stealth_rib_2m": (build_va_int_corridor_stealth_rib_2m, {"category": "1_interior", "size_m": [2.00, 0.36, 2.60], "role": "corridor_wall"}),
    "va_int_bulkhead_chevron_door_2m": (build_va_int_bulkhead_chevron_door_2m, {"category": "1_interior", "size_m": [0.46, 2.84, 2.68], "role": "bulkhead_door"}),
    "va_int_floor_grate_spine_2m": (build_va_int_floor_grate_spine_2m, {"category": "1_interior", "size_m": [2.00, 2.40, 0.24], "role": "conduit_deck_spine"}),
    "va_int_ceiling_stealth_spine_2m": (build_va_int_ceiling_stealth_spine_2m, {"category": "1_interior", "size_m": [2.00, 2.84, 0.72], "role": "ceiling_stealth_spine"}),
    "va_int_boarding_ladder_retractable": (build_va_int_boarding_ladder_retractable, {"category": "1_interior", "size_m": [0.84, 0.96, 1.92], "role": "boarding_ladder"}),
    "va_int_crew_jumpseat_pod_2m": (build_va_int_crew_jumpseat_pod_2m, {"category": "1_interior", "size_m": [2.00, 0.88, 2.35], "role": "crew_jumpseat_locker"}),
    "va_int_external_hatch_bay_frame": (build_va_int_external_hatch_bay_frame, {"category": "1_interior", "size_m": [1.44, 0.82, 1.38], "role": "external_service_hatch"}),
    "va_int_airlock_ventral_collar": (build_va_int_airlock_ventral_collar, {"category": "1_interior", "size_m": [2.10, 2.10, 0.56], "role": "ventral_airlock"}),
}
