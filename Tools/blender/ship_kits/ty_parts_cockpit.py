"""Tessel Yards Group C — Cockpit & Bridge Elements (6 Star-Citizen AAA Tier-3 Nanite Modular Parts).

Coordinate convention for Cockpit Assembly (Shot 3 POV snaps together with 0.000m precision!):
  - Pilot sits facing +Y (forward toward windshield/nose)
  - Right = +X, Up = +Z, Cockpit floor = Z = 0.00 m
  - `ty_cockpit_pilot_seat` center at (0, 0, 0)
  - `ty_cockpit_hotas_and_throttle` snaps at (0, +0.22, 0.0)
  - `ty_cockpit_mfd_console_wrap` snaps at (0, +0.76, 0.0)
  - `ty_cockpit_overhead_breakers` snaps at (0, +0.44, 1.56)
  - `ty_cockpit_canopy_rib_arch` encloses (0, +0.40, 0.62)

Tier-3 Nanite Engineering Guarantees:
  - Powered by `loc_kit/tier3_detail_lib.py` (`Tier3Adapter` -> `TESSEL_SHIP_PALETTE`)
  - 100% opaque Nanite-safe geometry (ZERO `ty_glass_clear` / `ty_canopy_glass` on Nanite parts)
  - Exact pilot sightlines, console silhouette envelope, and seat anchor height preserved (`<= 3%` drift)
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
from ship_kits.ship_geom import ShipKitBuilder  # noqa: E402


def _opaque_pressure_gauge(
    b: ShipKitBuilder,
    center: tuple[float, float, float],
    radius: float = 0.044,
    glow_mat: str = "ty_emi_cyan",
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> None:
    """100% opaque Nanite-safe analog aerospace pressure dial (machined bezel, glowing ticks & needle, ZERO glass!)."""
    b.push_tr(center, rot)
    b.cylinder((0.0, 0.0, 0.0), radius, radius * 0.58, "ty_hull_gunmetal", segs=22, bucket="mech")
    b.ring((0.0, 0.0, radius * 0.30), radius * 1.10, radius * 0.84, radius * 0.22, "ty_brass_fitting", segs=22, bucket="fine")
    b.ring((0.0, 0.0, radius * 0.42), radius * 1.02, radius * 0.88, radius * 0.08, "ty_titanium_bare", segs=22, bucket="fine")
    b.cylinder((0.0, 0.0, radius * 0.22), radius * 0.86, 0.006, "ty_armor_carbon", segs=20, bucket="raw")
    for ti in range(9):
        ang = math.radians(-135 + ti * 33.75)
        tx, ty = math.sin(ang) * radius * 0.68, math.cos(ang) * radius * 0.68
        tmat = "ty_emi_red" if ti >= 7 else glow_mat
        b.box((tx, ty, radius * 0.26), (radius * 0.08, radius * 0.18, 0.004), tmat, bucket="raw", rot=(0.0, 0.0, -ang))
    b.box((radius * 0.14, radius * 0.18, radius * 0.30), (radius * 0.07, radius * 0.56, 0.005), "ty_emi_amber", bucket="raw", rot=(0.0, 0.0, -0.62))
    b.cylinder((0.0, 0.0, radius * 0.31), radius * 0.13, 0.010, "ty_chrome_rod", segs=12, bucket="fine")
    b.cylinder((0.0, -radius * 1.14, 0.0), radius * 0.22, radius * 0.56, "ty_brass_fitting", segs=8, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.pop_xform()


def build_ty_cockpit_pilot_seat(b: ShipKitBuilder) -> None:
    """23. Sculpted zero-G aerospace flight chair w/ tufted bolsters, hydraulic dampers, harness buckle & headrest rails."""
    # Heavy machined twin floor slide rails + toothed locking rack + bolted deck stops (exact Z=0.0 base!)
    for sx in (-0.22, 0.22):
        b.chamfer_box((sx, 0.0, 0.025), (0.075, 0.86, 0.050), cut=0.012, mat="ty_hull_gunmetal", bucket="mech")
        b.box((sx, 0.0, 0.052), (0.036, 0.80, 0.012), "ty_chrome_rod", bucket="fine")
        # Machined locking detent teeth along inner slide rail
        for di in range(9):
            dy = -0.32 + di * 0.08
            b.box((sx - math.copysign(0.026, sx), dy, 0.048), (0.012, 0.026, 0.012), "ty_titanium_bare", bucket="fine")
        for fy in (-0.38, 0.38):
            b.fastener_bolt((sx, fy, 0.052), radius=0.011, height=0.010, mat="ty_titanium_bare")
    # Recessed floor rail anchor plate between rails
    t3.add_recessed_hex_bolt_plate(
        b,
        center=(0.0, 0.24, 0.004),
        width=0.30,
        height=0.22,
        thick=0.016,
        cols=2,
        rows=2,
        bolt_r=0.009,
    )

    # Articulating zero-G hydraulic shock pedestal + twin telescoping hydraulic tilt dampers + gussets
    b.chamfer_box((0.0, -0.04, 0.14), (0.42, 0.36, 0.18), cut=0.035, mat="ty_int_frame_dark", bucket="heavy")
    b.cylinder((0.0, -0.02, 0.28), 0.14, 0.16, "ty_hull_gunmetal", segs=22, bucket="mech")
    for sx in (-0.15, 0.15):
        t3.add_telescoping_hydraulic_piston(
            b,
            p0=(sx, -0.18, 0.12),
            p1=(sx, -0.22, 0.42),
            barrel_r=0.024,
            extend_frac=0.45,
            stages=2,
        )
        t3.add_gusset_bracket_rib(
            b,
            center=(sx * 1.15, 0.10, 0.05),
            length=0.14,
            height=0.18,
            thick=0.016,
            flange_w=0.046,
            lightening_holes=1,
            rot=(0.0, 0.0, math.pi * 0.5),
        )

    # Sculpted armored bucket seat pan cradle + Tier-3 tufted bolster cushion (exact seat pan height Z=0.455!)
    b.chamfer_box((0.0, 0.02, 0.38), (0.58, 0.56, 0.075), cut=0.045, mat="ty_hull_gunmetal", bucket="plate")
    t3.add_tufted_bolster_cushion(
        b,
        center=(0.0, 0.04, 0.455),
        width=0.50,
        depth=0.48,
        thick=0.095,
        bolster_h=0.040,
        tufts_x=3,
        tufts_y=2,
    )
    # High-vis yellow/black twin ejection pull-loop + machined safety bezel between pilot's knees
    b.chamfer_box((0.0, 0.27, 0.385), (0.14, 0.06, 0.045), cut=0.008, mat="ty_int_frame_dark", bucket="mech")
    b.torus((0.0, 0.31, 0.39), 0.048, 0.011, "ty_hazard_yellow", major_segs=20, minor_segs=10, rot=(0.45, 0.0, 0.0))

    # Reclined ergonomic composite backrest shell (+16 deg backward recline toward -Y!) with sculpted spine exo-truss
    recline = math.radians(+16.0)
    b.push_tr((0.0, -0.20, 0.44), (recline, 0.0, 0.0))
    back_sections = [
        [(-0.24, -0.04, 0.00), (0.24, -0.04, 0.00), (0.26, 0.03, 0.00), (-0.26, 0.03, 0.00)],
        [(-0.23, -0.05, 0.24), (0.23, -0.05, 0.24), (0.25, 0.03, 0.24), (-0.25, 0.03, 0.24)],
        [(-0.29, -0.05, 0.56), (0.29, -0.05, 0.56), (0.31, 0.04, 0.56), (-0.31, 0.04, 0.56)],
        [(-0.22, -0.04, 0.72), (0.22, -0.04, 0.72), (0.24, 0.03, 0.72), (-0.24, 0.03, 0.72)],
    ]
    b.loft_sections(back_sections, mat="ty_hull_gunmetal", bucket="plate")
    # Sculpted exterior titanium spine exo-frame truss + recessed hex bolt spine plate on back of seat
    b.chamfer_box((0.0, -0.075, 0.36), (0.14, 0.065, 0.68), cut=0.022, mat="ty_hull_slate", bucket="mech")
    for sz in (0.16, 0.36, 0.56):
        b.box((0.0, -0.082, sz), (0.36, 0.038, 0.042), "ty_titanium_bare", bucket="mech")
    b.box((0.0, -0.108, 0.42), (0.036, 0.016, 0.34), "ty_hull_accent_amber", bucket="fine")
    t3.add_recessed_hex_bolt_plate(
        b,
        center=(-0.12, -0.056, 0.36),
        width=0.14,
        height=0.22,
        thick=0.012,
        cols=2,
        rows=2,
        bolt_r=0.007,
        rot=(math.pi * 0.5, 0.0, 0.0),
    )
    # Recessed back oxygen bottle, brass manifold regulator & Tier-3 braided umbilical loom
    b.cylinder((0.14, -0.095, 0.24), 0.042, 0.28, "ty_hull_ceramic_white", segs=18, bucket="smooth")
    b.cylinder((0.14, -0.095, 0.39), 0.020, 0.04, "ty_brass_fitting", segs=10, bucket="fine")
    t3.add_braided_hose_loom(
        b,
        p0=(0.14, -0.095, 0.40),
        p1=(0.19, -0.085, 0.52),
        p2=(0.20, 0.03, 0.64),
        p3=(0.15, 0.07, 0.69),
        radius=0.011,
        strands=2,
        segs=18,
        ring_segs=10,
        n_clamps=2,
    )

    # Segmented Tier-3 tufted quilted lumbar & thoracic cushions + ergonomic side ribcage bolsters
    t3.add_tufted_bolster_cushion(
        b,
        center=(0.0, 0.065, 0.20),
        width=0.40,
        depth=0.28,
        thick=0.078,
        bolster_h=0.030,
        tufts_x=2,
        tufts_y=1,
        rot=(math.pi * 0.5, 0.0, 0.0),
    )
    t3.add_tufted_bolster_cushion(
        b,
        center=(0.0, 0.065, 0.50),
        width=0.46,
        depth=0.30,
        thick=0.082,
        bolster_h=0.042,
        tufts_x=3,
        tufts_y=2,
        rot=(math.pi * 0.5, 0.0, 0.0),
    )
    for sx in (-1.0, 1.0):
        b.contoured_cushion((sx * 0.25, 0.09, 0.36), width=0.11, depth=0.54, thick=0.075, bolster_h=0.014, mat="ty_fabric_seat",
                            rot=(math.pi * 0.5, 0.0, sx * -0.45))
        # Machined bolster retention trim rails along outer thoracic edges
        b.tube((sx * 0.29, 0.04, 0.14), (sx * 0.30, 0.04, 0.58), 0.010, "ty_titanium_bare", segs=10)

    # SLEEK AEROSPACE CONTOURED WRAP-AROUND HEADREST w/ Twin Machined Telescoping Adjustment Posts & Locking Collars
    for sx in (-0.055, 0.055):
        b.cylinder((sx, 0.010, 0.76), 0.013, 0.14, "ty_chrome_rod", segs=12, bucket="smooth")
        b.cylinder((sx, 0.010, 0.725), 0.020, 0.026, "ty_hull_gunmetal", segs=12, bucket="fine")
    b.chamfer_box((0.0, 0.015, 0.78), (0.145, 0.052, 0.08), cut=0.012, mat="ty_titanium_bare", bucket="mech")
    head_sections = [
        [(-0.11, -0.025, 0.76), (0.11, -0.025, 0.76), (0.14, 0.045, 0.76), (-0.14, 0.045, 0.76)],
        [(-0.14, -0.015, 0.87), (0.14, -0.015, 0.87), (0.17, 0.065, 0.87), (-0.17, 0.065, 0.87)],
        [(-0.09, -0.005, 0.99), (0.09, -0.005, 0.99), (0.11, 0.055, 0.99), (-0.11, 0.055, 0.99)],
    ]
    b.loft_sections(head_sections, mat="ty_hull_gunmetal", bucket="plate")
    t3.add_tufted_bolster_cushion(
        b,
        center=(0.0, 0.068, 0.88),
        width=0.22,
        depth=0.18,
        thick=0.056,
        bolster_h=0.022,
        tufts_x=2,
        tufts_y=1,
        rot=(math.pi * 0.5, 0.0, 0.0),
    )
    # Swept forward G-cradle helmet side bolsters + acoustic intercom baffles & amber pinstripe
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 0.155, 0.085, 0.88), (0.038, 0.12, 0.16), cut=0.012, mat="ty_hull_slate", bucket="mech", rot=(0.0, 0.0, sx * -0.34))
        b.box((sx * 0.175, 0.085, 0.88), (0.008, 0.095, 0.020), "ty_hull_accent_amber", bucket="fine", rot=(0.0, 0.0, sx * -0.34))
        b.ring((sx * 0.136, 0.085, 0.88), 0.026, 0.016, 0.010, "ty_titanium_bare", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, sx * -0.34))

    # 5-point burnt-amber pilot harness webbing + forged shoulder D-rings, tension adjusters & rotary cam-lock chest buckle!
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 0.11, 0.106, 0.65), (0.062, 0.022, 0.036), cut=0.006, mat="ty_titanium_bare", bucket="mech")
        b.ring((sx * 0.11, 0.118, 0.62), 0.024, 0.016, 0.010, "ty_chrome_rod", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.beam((sx * 0.11, 0.115, 0.64), (sx * 0.065, 0.145, 0.28), 0.048, 0.012, "ty_hull_accent_amber", bucket="fine")
        # Machined harness tension cam adjuster mid-chest
        b.chamfer_box((sx * 0.088, 0.134, 0.46), (0.056, 0.018, 0.034), cut=0.004, mat="ty_hull_gunmetal", bucket="fine")
        b.cylinder((sx * 0.088, 0.140, 0.46), 0.006, 0.058, "ty_chrome_rod", segs=8, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        # Lap belt latch tongues entering central cam buckle
        b.beam((sx * 0.20, 0.125, 0.14), (sx * 0.042, 0.155, 0.26), 0.044, 0.012, "ty_hull_accent_amber", bucket="fine")
    # Rotary machined titanium quick-release cam-lock harness buckle assembly
    b.cylinder((0.0, 0.155, 0.27), 0.046, 0.026, "ty_titanium_bare", segs=18, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, 0.168, 0.27), 0.044, 0.032, 0.010, "ty_hull_gunmetal", segs=18, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((0.0, 0.171, 0.27), 0.026, 0.014, "ty_hull_accent_crimson", segs=14, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    for ang_deg in (45, 135, 225, 315):
        ang = math.radians(ang_deg)
        b.box((math.cos(ang) * 0.044, 0.158, 0.27 + math.sin(ang) * 0.044), (0.022, 0.014, 0.014), "ty_chrome_rod", bucket="fine", rot=(0.0, ang, 0.0))
    b.pop_xform()

    # Twin cantilevered ergonomic armrests w/ structural gussets, mini trim switches & forearm cushions
    for sx in (-1.0, 1.0):
        b.beam((sx * 0.26, -0.14, 0.39), (sx * 0.34, -0.06, 0.61), 0.055, 0.048, "ty_int_frame_dark", bucket="mech")
        b.chamfer_box((sx * 0.34, 0.08, 0.63), (0.11, 0.42, 0.052), cut=0.018, mat="ty_hull_gunmetal", bucket="plate")
        b.contoured_cushion((sx * 0.34, 0.04, 0.665), width=0.095, depth=0.30, thick=0.038, bolster_h=0.008, mat="ty_fabric_seat")
        # Armrest forward flight-trim micro switch pod + thumbwheel + status LEDs
        b.chamfer_box((sx * 0.34, 0.24, 0.66), (0.092, 0.092, 0.022), cut=0.005, mat="ty_armor_carbon", bucket="fine")
        b.cylinder((sx * 0.365, 0.23, 0.672), 0.012, 0.014, "ty_brass_fitting", segs=12, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        for ki in range(3):
            b.box((sx * 0.32, 0.215 + ki * 0.024, 0.674), (0.022, 0.014, 0.008),
                  "ty_emi_cyan" if (sx > 0 and ki == 1) else ("ty_emi_amber" if (sx < 0 and ki == 1) else "ty_titanium_bare"),
                  bucket="raw" if ki == 1 else "fine")


def build_ty_cockpit_hotas_and_throttle(b: ShipKitBuilder) -> None:
    """24. Multi-layered HOTAS flight stick + dual throttles w/ hat switches, guard triggers & braided cable looms."""
    # Compact curved floor/armrest bridge pedestal placing throttle at X=-0.34 (left) & stick at X=+0.34 (right)!
    for sx in (-0.34, 0.34):
        b.chamfer_box((sx, 0.0, 0.31), (0.20, 0.36, 0.62), cut=0.028, mat="ty_int_frame_dark", bucket="heavy")
        b.chamfer_box((sx, 0.0, 0.625), (0.185, 0.345, 0.030), cut=0.012, mat="ty_hull_gunmetal", bucket="plate")
        # Outboard recessed inspection bolt plate & floor anchor flange on each pedestal
        t3.add_recessed_hex_bolt_plate(
            b,
            center=(sx + math.copysign(0.102, sx), 0.0, 0.30),
            width=0.22,
            height=0.20,
            thick=0.012,
            cols=2,
            rows=2,
            bolt_r=0.0075,
            rot=(0.0, math.copysign(math.pi * 0.5, sx), 0.0),
        )
        # Forward pedestal braided avionics data/power cable looms plunging neatly into deck
        t3.add_braided_hose_loom(
            b,
            p0=(sx, 0.15, 0.56),
            p1=(sx - math.copysign(0.03, sx), 0.175, 0.38),
            p2=(sx - math.copysign(0.02, sx), 0.170, 0.18),
            p3=(sx, 0.12, 0.03),
            radius=0.011,
            strands=2,
            segs=18,
            ring_segs=10,
            n_clamps=2,
        )

    # === RIGHT SIDE (X=+0.34): MULTI-LAYERED FIGHTER-JET HOTAS FLIGHT STICK ===
    sx = 0.34
    # Machined bolted gimbal anchor collar + pleated accordion rubber dust boot!
    t3.add_machined_anchor_flange(
        b,
        center=(sx, 0.02, 0.638),
        outer_r=0.082,
        inner_r=0.054,
        height=0.024,
        bolt_count=8,
        gusset_count=4,
    )
    boot_prof = [(0.054, 0.0), (0.048, 0.018), (0.056, 0.034), (0.044, 0.050), (0.050, 0.066), (0.036, 0.082), (0.022, 0.095)]
    b.lathe(boot_prof, center=(sx, 0.02, 0.65), segs=24, mat="ty_hose_rubber", bucket="smooth", closed=False)

    # Forward-canted sculpted ergonomic fighter pistol-grip flight stick
    b.push_tr((sx, 0.02, 0.74), (math.radians(10.0), 0.0, math.radians(-8.0)))
    def _grip_ring(z: float, rx: float, ry_b: float, ry_f: float) -> list[tuple[float, float, float]]:
        return [
            (-rx * 0.65, -ry_b, z), (0.0, -ry_b * 1.12, z), (+rx * 0.65, -ry_b, z), (+rx, 0.0, z),
            (+rx * 0.72, +ry_f, z), (0.0, +ry_f * 1.10, z), (-rx * 0.72, +ry_f, z), (-rx, 0.0, z),
        ]
    grip_secs = [
        _grip_ring(0.00, 0.018, 0.020, 0.022),
        _grip_ring(0.045, 0.022, 0.026, 0.028),
        _grip_ring(0.095, 0.019, 0.022, 0.025),
        _grip_ring(0.145, 0.024, 0.028, 0.032),
        _grip_ring(0.185, 0.026, 0.030, 0.034),
        _grip_ring(0.215, 0.021, 0.022, 0.026),
    ]
    b.loft_sections(grip_secs, mat="ty_hose_rubber", bucket="smooth")
    # Ergonomic adjustable palm rest shelf + thumb-screw wheel + machined metallic crown head
    b.chamfer_box((0.022, -0.010, 0.034), (0.036, 0.058, 0.018), cut=0.006, mat="ty_hull_gunmetal", bucket="mech")
    b.cylinder((0.038, -0.010, 0.034), 0.010, 0.012, "ty_brass_fitting", segs=12, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    b.chamfer_box((0.0, 0.004, 0.214), (0.048, 0.056, 0.026), cut=0.008, mat="ty_hull_gunmetal", bucket="mech")
    # Dual-stage crimson trigger + hinged flip-up chrome safety trigger guard + pinky brake paddle!
    b.box((0.0, 0.038, 0.135), (0.014, 0.030, 0.036), "ty_hull_accent_crimson", bucket="fine", rot=(-0.35, 0.0, 0.0))
    # Hinged flip-up trigger safety guard bow above trigger
    b.tube((0.0, 0.026, 0.175), (0.0, 0.056, 0.162), 0.0045, "ty_hazard_yellow", segs=8)
    b.tube((0.0, 0.056, 0.162), (0.0, 0.048, 0.118), 0.0045, "ty_hazard_yellow", segs=8)
    b.chamfer_box((0.0, 0.032, 0.048), (0.014, 0.026, 0.042), cut=0.003, mat="ty_titanium_bare", bucket="fine")
    # Multi-hat fighter stick crown: 4-way castle hat, 8-way trim hat, guarded weapon pickle & side thumb slew hat!
    b.cylinder((-0.013, -0.008, 0.232), 0.013, 0.016, "ty_titanium_bare", segs=12, bucket="fine")
    b.cylinder((-0.013, -0.008, 0.243), 0.016, 0.007, "ty_hull_accent_amber", segs=8, bucket="fine")
    for hx in (-0.010, 0.010):
        b.box((-0.013 + hx, -0.008, 0.247), (0.004, 0.014, 0.005), "ty_hull_gunmetal", bucket="fine")
    # Guarded crimson weapon-release pickle button + flanking guard ears
    b.cylinder((0.015, 0.008, 0.232), 0.009, 0.014, "ty_emi_red", segs=12, bucket="raw")
    for gx in (-0.011, 0.011):
        b.box((0.015 + gx, 0.008, 0.234), (0.003, 0.018, 0.016), "ty_titanium_bare", bucket="fine")
    # Secondary 8-way POV trim hat + left-side thumb slew ministick
    b.cylinder((0.002, -0.020, 0.230), 0.010, 0.012, "ty_chrome_rod", segs=10, bucket="fine")
    b.cylinder((0.002, -0.020, 0.238), 0.012, 0.006, "ty_armor_carbon", segs=8, bucket="fine")
    b.cylinder((-0.026, 0.006, 0.175), 0.011, 0.016, "ty_emi_cyan", segs=12, bucket="raw", rot=(0.0, -math.pi * 0.5, 0.0))
    b.ring((-0.024, 0.006, 0.175), 0.014, 0.010, 0.008, "ty_titanium_bare", segs=12, bucket="fine", rot=(0.0, -math.pi * 0.5, 0.0))
    b.pop_xform()

    # Stick base backlit mode indicators + compact guarded weapon-arm switch strip
    b.status_bar_leds((sx, -0.14, 0.642), width=0.14, height=0.018, segments=5, lit_count=4, glow_mat="ty_emi_cyan", rot=(-math.pi * 0.5, 0.0, 0.0))
    t3.add_industrial_toggle_breaker_panel(
        b,
        center=(sx, 0.125, 0.646),
        width=0.15,
        height=0.075,
        depth=0.024,
        cols=3,
        rows=1,
        rot=(-math.pi * 0.5, 0.0, 0.0),
    )

    # === LEFT SIDE (X=-0.34): SPLIT TWIN-ENGINE AEROSPACE THROTTLE QUADRANT ===
    tx = -0.34
    # Curved machined titanium detent quadrant track (IDLE -> MIL -> AFTERBURNER) + engraved detent gates
    for ox in (-0.058, 0.058):
        b.chamfer_box((tx + ox, 0.0, 0.67), (0.020, 0.28, 0.068), cut=0.005, mat="ty_hull_gunmetal", bucket="mech")
        for di, dy in enumerate((-0.09, -0.02, 0.05, 0.11)):
            b.box((tx + ox, dy, 0.706), (0.022, 0.008, 0.010), "ty_titanium_bare" if di < 3 else "ty_hull_accent_crimson", bucket="fine")
    # Illuminated thrust arc bar along inner throttle track
    b.box((tx + 0.074, 0.01, 0.665), (0.012, 0.22, 0.012), "ty_emi_amber", bucket="raw")
    b.box((tx + 0.074, 0.10, 0.665), (0.012, 0.045, 0.014), "ty_emi_red", bucket="raw")
    # Split Port & Starboard twin throttle levers + sculpted ergonomic dual-grip bar + thumb hat & finger-lift detents!
    for side_i, (ox, ang_d) in enumerate(((-0.026, 22.0), (+0.026, 26.0))):
        b.push_tr((tx + ox, -0.02, 0.66), (math.radians(-ang_d), 0.0, 0.0))
        b.chamfer_box((0.0, 0.0, 0.085), (0.020, 0.040, 0.17), cut=0.004, mat="ty_titanium_bare", bucket="mech")
        # Physical afterburner finger-lift release trigger on front of lever
        b.box((0.0, 0.026, 0.125), (0.014, 0.018, 0.036), "ty_hazard_yellow", bucket="fine")
        # Sculpted ergonomic horizontal throttle handle half + rubber finger grip + thumb hat & boat switch
        b.chamfer_box((0.0, 0.018, 0.175), (0.048, 0.084, 0.048), cut=0.012, mat="ty_armor_carbon", bucket="plate")
        b.box((0.0, 0.058, 0.175), (0.036, 0.012, 0.022), "ty_hull_accent_amber" if side_i == 0 else "ty_emi_cyan", bucket="fine")
        # Side thumb slew hat & comms switch on outer throttle cheek
        cheek_x = -0.028 if side_i == 0 else 0.028
        b.cylinder((cheek_x, 0.016, 0.178), 0.011, 0.014, "ty_titanium_bare", segs=10, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((cheek_x + math.copysign(0.008, cheek_x), 0.016, 0.178), 0.008, 0.006, "ty_emi_amber" if side_i == 0 else "ty_emi_cyan", segs=10, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
        b.pop_xform()
    # Friction adjustment wheel + compact hydraulic damper strut + Tier-3 guarded engine/VTOL toggle bank
    b.cylinder((tx - 0.105, -0.02, 0.66), 0.028, 0.026, "ty_brass_fitting", segs=18, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    t3.add_industrial_toggle_breaker_panel(
        b,
        center=(tx, -0.135, 0.646),
        width=0.165,
        height=0.082,
        depth=0.026,
        cols=4,
        rows=1,
        rot=(-math.pi * 0.5, 0.0, 0.0),
    )


def build_ty_cockpit_mfd_console_wrap(b: ShipKitBuilder) -> None:
    """25. Curved wrap-around aerospace dash w/ 4 hooded Tier-3 MFDs, HUD combiner, 3D holo radar & guarded knee panels."""
    # Central forward structural console bulkhead (exact envelope & sightline clearances!)
    b.chamfer_box((0.0, 0.22, 0.42), (1.08, 0.46, 0.84), cut=0.05, mat="ty_int_frame_dark", bucket="heavy")
    # Sleek low-profile matte-carbon anti-glare top dash brow (strictly Z <= 1.01 — ZERO sightline obstruction!)
    glare_sections = [
        [(-0.74, -0.06, 0.94), (0.74, -0.06, 0.94), (0.70, -0.06, 0.99), (-0.70, -0.06, 0.99)],
        [(-0.80,  0.14, 0.94), (0.80,  0.14, 0.94), (0.74,  0.14, 1.01), (-0.74,  0.14, 1.01)],
        [(-0.68,  0.46, 0.86), (0.68,  0.46, 0.86), (0.62,  0.46, 0.93), (-0.62,  0.46, 0.93)],
    ]
    b.loft_sections(glare_sections, mat="ty_armor_carbon", bucket="plate")
    # Tier-3 recessed top windscreen defrost louver grilles along glare shield
    for vx in (-0.42, 0.42):
        t3.add_angled_louver_vent_grille(
            b,
            center=(vx, 0.24, 0.988),
            width=0.28,
            height=0.12,
            depth=0.026,
            blade_count=6,
            angle_deg=32.0,
            rot=(-math.pi * 0.5, 0.0, 0.0),
        )

    # FIGHTER-JET HOLOGRAPHIC HUD COMBINER (100% open frame, exact height Z <= 1.245, ZERO translucent glass!)
    b.chamfer_box((0.0, 0.06, 1.005), (0.28, 0.20, 0.055), cut=0.015, mat="ty_hull_gunmetal", bucket="mech")
    b.cylinder((0.0, 0.04, 1.036), 0.062, 0.012, "ty_emi_cyan", segs=24, bucket="raw")
    b.ring((0.0, 0.04, 1.038), 0.072, 0.060, 0.014, "ty_titanium_bare", segs=24, bucket="fine")
    for sx in (-1.0, 1.0):
        b.beam((sx * 0.125, 0.02, 1.03), (sx * 0.135, 0.13, 1.24), 0.012, 0.014, "ty_titanium_bare", bucket="fine")
        b.cylinder((sx * 0.125, 0.02, 1.035), 0.010, 0.018, "ty_brass_fitting", segs=10, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    b.beam((-0.135, 0.13, 1.24), (+0.135, 0.13, 1.24), 0.010, 0.010, "ty_titanium_bare", bucket="fine")
    # Glowing cyan fighter HUD reticle (center pipper, horizon wings, heading ticks & pitch ladder!)
    b.ring((0.0, 0.088, 1.150), 0.032, 0.027, 0.004, "ty_emi_cyan", segs=24, bucket="raw", rot=(math.pi * 0.5 - 0.36, 0.0, 0.0))
    for sx in (-1.0, 1.0):
        b.box((sx * 0.068, 0.088, 1.150), (0.044, 0.004, 0.004), "ty_emi_cyan", bucket="raw", rot=(-0.36, 0.0, 0.0))
        b.box((sx * 0.056, 0.104, 1.192), (0.026, 0.003, 0.003), "ty_emi_green", bucket="raw", rot=(-0.36, 0.0, 0.0))
        b.box((sx * 0.056, 0.072, 1.108), (0.026, 0.003, 0.003), "ty_emi_amber", bucket="raw", rot=(-0.36, 0.0, 0.0))
    b.box((0.0, 0.118, 1.222), (0.14, 0.003, 0.003), "ty_emi_cyan", bucket="raw", rot=(-0.36, 0.0, 0.0))

    # 4 ERGONOMICALLY UPWARD-TILTED TIER-3 RECESSED HOODED MFD SCREENS IN WRAP-AROUND FIGHTER ARC!
    # Preserves EXACT positions, yaws & upward tilts (-0.22 rad) for 100% pilot sightline compliance!
    mfd_specs = [
        (-0.56, -0.13, 0.78, 0.34, 0.26, "shield_hull",    +0.34, -0.22),
        (-0.19, -0.05, 0.80, 0.36, 0.27, "flight_horizon", +0.08, -0.22),
        (+0.19, -0.05, 0.80, 0.36, 0.27, "power_triangle", -0.08, -0.22),
        (+0.56, -0.13, 0.78, 0.34, 0.26, "tactical_radar", -0.34, -0.22),
    ]
    for mx, my, mz, mw, mh, tile, yaw, tilt in mfd_specs:
        t3.add_recessed_mfd_bezel_screen(
            b,
            center=(mx, my + 0.012, mz),
            width=mw,
            height=mh,
            depth=0.056,
            tile=tile,
            hood_depth=0.028,
            rot=(tilt, 0.0, yaw),
        )

    # CENTRAL HOLOGRAPHIC 3D RADAR GLOBE PROJECTION BOWL w/ Tier-3 Optical Emitter Lens (100% opaque!)
    t3.add_holo_projector_emitter_lens(
        b,
        center=(0.0, -0.17, 0.525),
        radius=0.135,
        height=0.082,
        rot=(-0.28, 0.0, 0.0),
    )
    b.torus((0.0, -0.20, 0.665), 0.088, 0.005, "ty_emi_cyan", major_segs=32, minor_segs=8, bucket="raw", rot=(-0.28, 0.0, 0.0))
    b.torus((0.0, -0.20, 0.665), 0.056, 0.004, "ty_emi_cyan", major_segs=28, minor_segs=8, bucket="raw", rot=(0.95, 0.40, 0.0))
    b.sphere((0.0, -0.20, 0.665), 0.018, "ty_emi_amber", u_segs=14, v_segs=10, bucket="raw")

    # Master Caution Annunciator strip on center dash brow (tilted UP toward pilot!) + flanking knee consoles!
    b.mfd_quad((0.0, -0.068, 0.962), 0.36, 0.056, tile="master_caution", facing="-Y", tilt_x=-0.20)
    for sx in (-1.0, 1.0):
        b.push_tr((sx * 0.68, -0.34, 0.48), (0.0, 0.0, sx * -0.42))
        b.chamfer_box((0.0, 0.0, 0.0), (0.36, 0.46, 0.56), cut=0.03, mat="ty_int_frame_dark", bucket="heavy")
        b.chamfer_box((0.0, 0.0, 0.29), (0.32, 0.42, 0.032), cut=0.010, mat="ty_hull_gunmetal", bucket="plate")
        t3.add_industrial_toggle_breaker_panel(
            b,
            center=(0.0, -0.04, 0.312),
            width=0.26,
            height=0.16,
            depth=0.032,
            cols=4,
            rows=2,
            rot=(-math.pi * 0.5, 0.0, 0.0),
        )
        _opaque_pressure_gauge(b, (sx * -0.08, 0.14, 0.312), radius=0.038, glow_mat="ty_emi_amber" if sx < 0 else "ty_emi_cyan")
        # Side knee-console recessed hex bolt service plate
        t3.add_recessed_hex_bolt_plate(
            b,
            center=(sx * 0.18, 0.0, -0.04),
            width=0.22,
            height=0.24,
            thick=0.012,
            cols=2,
            rows=2,
            bolt_r=0.008,
            rot=(0.0, sx * math.pi * 0.5, 0.0),
        )
        b.pop_xform()

    # Physical landing-gear handle on left lower dash (wheel-shaped knob!) + under-dash braided avionics looms
    b.chamfer_box((-0.34, -0.04, 0.52), (0.09, 0.10, 0.12), cut=0.010, mat="ty_int_frame_dark", bucket="mech")
    b.tube((-0.34, -0.10, 0.52), (-0.34, -0.20, 0.56), 0.009, "ty_chrome_rod", segs=12)
    b.cylinder((-0.34, -0.21, 0.56), 0.024, 0.016, "ty_hazard_yellow", segs=16, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    for sx in (-1.0, 1.0):
        t3.add_braided_hose_loom(
            b,
            p0=(sx * 0.44, 0.02, 0.58),
            p1=(sx * 0.52, -0.02, 0.36),
            p2=(sx * 0.48, 0.10, 0.16),
            p3=(sx * 0.36, 0.22, 0.04),
            radius=0.012,
            strands=2,
            segs=16,
            ring_segs=10,
            n_clamps=2,
        )

    # Heavy aerospace rudder pedals in footwell w/ toe-brake hydraulic master cylinders & non-slip heel stirrups
    for rx in (-0.22, 0.22):
        b.chamfer_box((rx, 0.06, 0.16), (0.12, 0.032, 0.20), cut=0.008, mat="ty_floor_grate", bucket="mech", rot=(0.35, 0.0, 0.0))
        b.box((rx, 0.02, 0.075), (0.12, 0.055, 0.016), "ty_hull_gunmetal", bucket="fine")
        b.tube((rx, 0.08, 0.18), (rx, 0.24, 0.26), 0.014, "ty_titanium_bare", segs=12)
        t3.add_telescoping_hydraulic_piston(
            b,
            p0=(rx, 0.09, 0.21),
            p1=(rx, 0.25, 0.14),
            barrel_r=0.016,
            extend_frac=0.45,
            stages=1,
        )


def build_ty_cockpit_overhead_breakers(b: ShipKitBuilder) -> None:
    """26. Angled overhead switchbank panel w/ Tier-3 guarded toggle breaker panels, thermal pins & warning annunciators."""
    # POSITIVE +X rotation (+52 deg) tilts -Y panel face DOWN AND BACK directly toward pilot's eyes!
    b.push_tr((0.0, 0.0, 0.0), (math.radians(+52.0), 0.0, 0.0))
    b.chamfer_box((0.0, 0.08, 0.0), (1.28, 0.16, 0.54), cut=0.038, mat="ty_int_frame_dark", bucket="heavy", axis="Y")
    b.chamfer_box((0.0, 0.015, 0.0), (1.18, 0.035, 0.46), cut=0.026, mat="ty_hull_gunmetal", bucket="plate", axis="Y")
    # Burnt-amber framing divider strips + top/bottom aerospace rivet seam strips across overhead panel
    for sx in (-0.34, 0.34):
        b.box((sx, -0.004, 0.0), (0.014, 0.016, 0.42), "ty_hull_accent_amber", bucket="fine")
    t3.add_rivet_seam_strip(
        b,
        p0=(-0.56, -0.002, 0.215),
        p1=(+0.56, -0.002, 0.215),
        width=0.030,
        thick=0.006,
        pitch=0.14,
        rivet_r=0.0045,
        up=(0.0, -1.0, 0.0),
    )

    # Twin dense Tier-3 guarded overhead toggle/circuit-breaker switch banks (left & right wings!)
    for sx in (-0.48, 0.48):
        t3.add_industrial_toggle_breaker_panel(
            b,
            center=(sx, -0.006, 0.06),
            width=0.24,
            height=0.22,
            depth=0.036,
            cols=4,
            rows=2,
        )

    # Center: Recessed hooded Master Caution annunciator display + 2 rows of 10 collared thermal circuit breaker pins!
    b.chamfer_box((0.0, 0.002, 0.10), (0.60, 0.030, 0.19), cut=0.010, mat="ty_int_frame_dark", bucket="mech", axis="Y")
    b.mfd_quad((0.0, -0.014, 0.10), 0.54, 0.15, tile="master_caution", facing="-Y")
    # Recessed dark breaker backplate + 20 pull-out thermal breaker plungers w/ brass hex nuts & status rings
    b.box((0.0, -0.004, -0.10), (0.62, 0.016, 0.15), "ty_armor_carbon", bucket="fine")
    for row_z in (-0.06, -0.14):
        for ci in range(10):
            cx = -0.27 + ci * 0.060
            pulled = -0.016 if (ci == 7 and row_z < -0.10) else 0.0
            b.cylinder((cx, -0.010, row_z), 0.013, 0.010, "ty_brass_fitting", segs=6, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
            b.cylinder((cx, -0.018 + pulled, row_z), 0.010, 0.028, "ty_armor_carbon", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
            b.ring((cx, -0.026 + pulled, row_z), 0.012, 0.008, 0.008, "ty_emi_red" if pulled < 0 else "ty_hull_ceramic_white",
                   segs=12, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))

    # Flanking machined gimbal overhead map-reading warm spotlights (100% opaque emissive lenses) + recessed corner bolt plates
    for sx in (-0.56, 0.56):
        b.cylinder((sx, -0.026, -0.17), 0.030, 0.044, "ty_hull_gunmetal", segs=16, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((sx, -0.046, -0.17), 0.028, 0.020, 0.010, "ty_titanium_bare", segs=16, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.cylinder((sx, -0.046, -0.17), 0.019, 0.008, "ty_emi_warm", segs=16, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    # Overhead braided power/comms harness trunk neatly tucked inside top-rear housing recess
    t3.add_braided_hose_loom(
        b,
        p0=(-0.54, 0.14, 0.18),
        p1=(-0.20, 0.16, 0.22),
        p2=(+0.20, 0.16, 0.22),
        p3=(+0.54, 0.14, 0.18),
        radius=0.013,
        strands=2,
        segs=18,
        ring_segs=10,
        n_clamps=3,
    )
    b.stencil_quad((-0.48, -0.006, -0.14), 0.24, 0.072, region="tessel_badge", facing="-Y")
    b.stencil_quad((+0.48, -0.006, -0.14), 0.24, 0.072, region="rescue_canopy", facing="-Y")
    b.pop_xform()


def build_ty_cockpit_canopy_rib_arch(b: ShipKitBuilder) -> None:
    """27. Razor-sleek canted composite fighter canopy frame arch (100% opaque Nanite-safe, ZERO translucent glass!)."""
    # Rear & mid TRUE OPEN U-ARCH canopy ribs (exact envelope, ZERO bottom crossbar cutting through cockpit!)
    rear_arch = [(-0.92, 0.0), (-0.82, 0.60), (-0.47, 1.09), (+0.47, 1.09), (+0.82, 0.60), (+0.92, 0.0)]
    for i in range(len(rear_arch) - 1):
        p0 = (rear_arch[i][0], -0.88, rear_arch[i][1])
        p1 = (rear_arch[i + 1][0], -0.88, rear_arch[i + 1][1])
        b.beam(p0, p1, 0.11, 0.15, "ty_hull_gunmetal", bucket="heavy")
    mid_arch = [(-0.87, 0.02, 0.0), (-0.75, 0.14, 0.51), (-0.42, 0.24, 0.90), (+0.42, 0.24, 0.90), (+0.75, 0.14, 0.51), (+0.87, 0.02, 0.0)]
    for i in range(len(mid_arch) - 1):
        b.beam(mid_arch[i], mid_arch[i + 1], 0.074, 0.088, "ty_hull_gunmetal", bucket="heavy")

    # Sleek compound longitudinal canopy sill & upper chine mullions sweeping smoothly down to razor windscreen bow
    sill_l = [(-0.96, -0.92, 0.0), (-0.90, 0.02, 0.0), (-0.72, 0.92, 0.04)]
    sill_r = [(+0.96, -0.92, 0.0), (+0.90, 0.02, 0.0), (+0.72, 0.92, 0.04)]
    chine_l = [(-0.86, -0.88, 0.62), (-0.78, 0.14, 0.52), (-0.54, 0.96, 0.14)]
    chine_r = [(+0.86, -0.88, 0.62), (+0.78, 0.14, 0.52), (+0.54, 0.96, 0.14)]
    crown_l = [(-0.50, -0.88, 1.14), (-0.44, 0.24, 0.92), (-0.28, 1.02, 0.22)]
    crown_r = [(+0.50, -0.88, 1.14), (+0.44, 0.24, 0.92), (+0.28, 1.02, 0.22)]

    for rail in (sill_l, sill_r, chine_l, chine_r, crown_l, crown_r):
        for i in range(len(rail) - 1):
            b.beam(rail[i], rail[i + 1], 0.072, 0.068, "ty_hull_gunmetal", bucket="heavy")
            b.beam(rail[i], rail[i + 1], 0.084, 0.022, "ty_armor_carbon", bucket="fine")
            # Machined neoprene canopy glazing seal channel along inner mullion groove (100% opaque!)
            b.beam(rail[i], rail[i + 1], 0.032, 0.076, "ty_hose_rubber", bucket="fine")

    # Forward tapered nose windscreen bow bar + exterior ceramic-white dorsal spine cap fairing
    b.beam(sill_l[-1], chine_l[-1], 0.068, 0.068, "ty_hull_gunmetal", bucket="heavy")
    b.beam(chine_l[-1], crown_l[-1], 0.064, 0.064, "ty_hull_gunmetal", bucket="heavy")
    b.beam(crown_l[-1], crown_r[-1], 0.068, 0.072, "ty_hull_gunmetal", bucket="heavy")
    b.beam(crown_r[-1], chine_r[-1], 0.064, 0.064, "ty_hull_gunmetal", bucket="heavy")
    b.beam(chine_r[-1], sill_r[-1], 0.068, 0.068, "ty_hull_gunmetal", bucket="heavy")
    # Exterior ceramic-white dorsal spine fairing + burnt-amber stripe + Tier-3 aerospace rivet seam strips!
    b.loft_sections([
        [(-0.52, -0.96, 1.14), (0.52, -0.96, 1.14), (0.44, -0.96, 1.22), (-0.44, -0.96, 1.22)],
        [(-0.46, 0.22, 0.93), (0.46, 0.22, 0.93), (0.38, 0.22, 1.00), (-0.38, 0.22, 1.00)],
    ], mat="ty_hull_ceramic_white", bucket="plate")
    b.box((0.0, -0.40, 1.11), (0.14, 1.06, 0.025), "ty_hull_accent_amber", bucket="fine", rot=(-0.18, 0.0, 0.0))
    for sx in (-0.34, 0.34):
        t3.add_rivet_seam_strip(
            b,
            p0=(sx, -0.92, 1.20),
            p1=(sx * 0.92, 0.18, 0.99),
            width=0.042,
            thick=0.008,
            pitch=0.14,
            rivet_r=0.005,
            up=(0.0, 0.0, 1.0),
        )

    # Interior Tier-3 pilot grab handles, armored sill coaming, compression canopy latches, lift pistons & defrost ducts!
    for sx in (-1.0, 1.0):
        b.grab_handle((sx * 0.56, -0.34, 0.72), length=0.32, standoff=0.050, radius=0.011, mat="ty_titanium_bare",
                      rot=(0.0, sx * -0.75, math.pi * 0.5))
        # Solid lower armored cockpit sill cheek plate backing exterior rescue decal
        b.chamfer_box((sx * 0.91, -0.38, 0.075), (0.08, 1.08, 0.15), cut=0.018, mat="ty_hull_gunmetal", bucket="mech")
        # Tier-3 flush compression canopy-lock latch mechanism on interior sill
        t3.add_compression_latch_handle(
            b,
            center=(sx * 0.87, -0.18, 0.085),
            width=0.12,
            height=0.13,
            depth=0.026,
            rot=(0.0, 0.0, -sx * math.pi * 0.5),
        )
        # Rear canopy hydraulic lift actuator piston & structural knee gusset inside rear arch
        t3.add_telescoping_hydraulic_piston(
            b,
            p0=(sx * 0.85, -0.84, 0.06),
            p1=(sx * 0.76, -0.82, 0.56),
            barrel_r=0.022,
            extend_frac=0.42,
            stages=2,
        )
        t3.add_gusset_bracket_rib(
            b,
            center=(sx * 0.86, -0.84, 0.04),
            length=0.16,
            height=0.16,
            thick=0.018,
            flange_w=0.052,
            lightening_holes=1,
            rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
        )
        # Interior sill defrost vent grille + braided canopy defog conduit loom
        t3.add_angled_louver_vent_grille(
            b,
            center=(sx * 0.85, 0.34, 0.06),
            width=0.28,
            height=0.08,
            depth=0.028,
            blade_count=5,
            angle_deg=28.0,
            rot=(0.0, 0.0, -sx * math.pi * 0.5),
        )
        t3.add_braided_hose_loom(
            b,
            p0=(sx * 0.84, -0.80, 0.18),
            p1=(sx * 0.80, -0.45, 0.44),
            p2=(sx * 0.74, -0.05, 0.50),
            p3=(sx * 0.70, 0.24, 0.44),
            radius=0.011,
            strands=2,
            segs=16,
            ring_segs=10,
            n_clamps=2,
        )
        b.stencil_quad((sx * 0.955, -0.42, 0.085), 0.34, 0.095, region="rescue_canopy", facing="+X" if sx > 0 else "-X")


def build_ty_bridge_holo_nav_table(b: ShipKitBuilder) -> None:
    """28. Octagonal command-bridge tactical holographic star-chart table w/ Tier-3 emitter optics & 4 hooded consoles."""
    # Heavy chamfered octagonal armored pedestal + glowing amber deck accent skirt (exact R <= 0.94, Z <= 1.48)
    b.chamfer_box((0.0, 0.0, 0.09), (1.42, 1.42, 0.18), cut=0.40, mat="ty_int_frame_dark", bucket="heavy")
    b.ring((0.0, 0.0, 0.025), 0.73, 0.69, 0.026, "ty_emi_amber", segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8))
    b.chamfer_box((0.0, 0.0, 0.44), (1.06, 1.06, 0.56), cut=0.30, mat="ty_hull_gunmetal", bucket="heavy")

    # 4 diagonal pedestal structural gusset ribs, service bolt plates & cooling exhaust louver vents
    for i in range(4):
        ang = i * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        t3.add_gusset_bracket_rib(
            b,
            center=(ca * 0.52, sa * 0.52, 0.18),
            length=0.22,
            height=0.30,
            thick=0.024,
            flange_w=0.064,
            lightening_holes=1,
            rot=(0.0, 0.0, ang),
        )
        # Cardinal pedestal louver vents & bolt access plates
        c_ang = i * math.pi * 0.5
        t3.add_angled_louver_vent_grille(
            b,
            center=(math.sin(c_ang) * 0.535, -math.cos(c_ang) * 0.535, 0.38),
            width=0.34,
            height=0.22,
            depth=0.045,
            blade_count=6,
            angle_deg=30.0,
            rot=(0.0, 0.0, c_ang),
        )

    # Sloped octagonal upper tactical table surround ring (radius ~0.92m, height Z=0.92m)
    outer_oct = [(math.cos(math.pi / 8 + i * math.pi / 4) * 0.92, math.sin(math.pi / 8 + i * math.pi / 4) * 0.92) for i in range(8)]
    inner_oct = [(math.cos(math.pi / 8 + i * math.pi / 4) * 0.56, math.sin(math.pi / 8 + i * math.pi / 4) * 0.56) for i in range(8)]
    b.hollow_frame_extrude(outer_oct, inner_oct, 0.24, axis="Z", center=(0.0, 0.0, 0.84), mat="ty_hull_slate", bucket="heavy")
    b.ring((0.0, 0.0, 0.72), 0.58, 0.02, 0.06, "ty_armor_carbon", segs=28, bucket="mech")

    # Central Tier-3 Machined Holographic Emitter Lens Turret + 8 radial optical projectors (100% opaque!)
    b.ring((0.0, 0.0, 0.94), 0.56, 0.52, 0.032, "ty_emi_cyan", segs=32, bucket="raw")
    t3.add_holo_projector_emitter_lens(
        b,
        center=(0.0, 0.0, 0.75),
        radius=0.21,
        height=0.11,
    )
    for i in range(8):
        a = i * math.pi * 0.25
        px, py = math.cos(a) * 0.44, math.sin(a) * 0.44
        b.push_tr((px, py, 0.82), (0.0, 0.0, a))
        b.cylinder((0.0, 0.0, 0.0), 0.048, 0.095, "ty_brass_fitting", segs=16, bucket="fine", rot=(0.0, -0.75, 0.0))
        b.cylinder((-0.036, 0.0, 0.034), 0.032, 0.016, "ty_emi_cyan", segs=16, bucket="raw", rot=(0.0, -0.75, 0.0))
        b.pop_xform()

    # 4 tactical crew operator stations around the octagonal perimeter (N/S/E/W) w/ Tier-3 recessed MFDs & grab rails!
    for i, tile in enumerate(("tactical_radar", "flight_horizon", "shield_hull", "power_triangle")):
        a = i * math.pi * 0.5
        b.push_tr((0.0, 0.0, 0.0), (0.0, 0.0, a))
        t3.add_recessed_mfd_bezel_screen(
            b,
            center=(0.0, -0.74, 0.985),
            width=0.46,
            height=0.22,
            depth=0.055,
            tile=tile,
            hood_depth=0.018,
            rot=(-(math.pi * 0.5 - 0.28), 0.0, 0.0),
        )
        b.grab_handle((0.0, -0.92, 0.88), length=0.52, standoff=0.052, radius=0.014, mat="ty_titanium_bare", rot=(-math.pi * 0.5, 0.0, 0.0))
        b.pop_xform()

    # FLOATING 3D GLOWING CYAN & AMBER STAR-SYSTEM HOLOGRAM HOVERING ABOVE TABLE (Z = 1.05..1.48)!
    b.sphere((0.0, 0.0, 1.24), 0.088, "ty_emi_amber", u_segs=24, v_segs=16, bucket="raw")
    b.torus((0.0, 0.0, 1.24), 0.19, 0.006, "ty_emi_cyan", major_segs=36, minor_segs=8, bucket="raw", rot=(0.14, 0.08, 0.0))
    b.torus((0.0, 0.0, 1.24), 0.32, 0.007, "ty_emi_cyan", major_segs=42, minor_segs=8, bucket="raw", rot=(-0.18, 0.12, 0.0))
    b.torus((0.0, 0.0, 1.24), 0.45, 0.006, "ty_emi_cyan", major_segs=48, minor_segs=8, bucket="raw", rot=(0.10, -0.15, 0.0))
    b.sphere((0.18, 0.06, 1.26), 0.026, "ty_emi_cyan", u_segs=16, v_segs=12, bucket="raw")
    b.sphere((-0.26, 0.18, 1.20), 0.040, "ty_emi_cyan", u_segs=18, v_segs=12, bucket="raw")
    b.torus((-0.26, 0.18, 1.20), 0.064, 0.004, "ty_emi_amber", major_segs=22, minor_segs=6, bucket="raw", rot=(0.45, 0.30, 0.0))
    b.sphere((0.36, -0.26, 1.29), 0.032, "ty_emi_green", u_segs=16, v_segs=12, bucket="raw")
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        b.tube((math.cos(a) * 0.32, math.sin(a) * 0.32, 0.84), (math.cos(a) * 0.44, math.sin(a) * 0.44, 1.24), 0.004, "ty_emi_cyan", segs=8, bucket="raw")


COCKPIT_BUILDERS: dict[str, tuple[Callable[[ShipKitBuilder], None], dict]] = {
    "ty_cockpit_pilot_seat": (build_ty_cockpit_pilot_seat, {"category": "3_cockpit", "size_m": [0.80, 0.90, 1.48], "role": "pilot_seat"}),
    "ty_cockpit_hotas_and_throttle": (build_ty_cockpit_hotas_and_throttle, {"category": "3_cockpit", "size_m": [0.90, 0.42, 0.98], "role": "flight_controls"}),
    "ty_cockpit_mfd_console_wrap": (build_ty_cockpit_mfd_console_wrap, {"category": "3_cockpit", "size_m": [1.66, 0.96, 1.06], "role": "mfd_console"}),
    "ty_cockpit_overhead_breakers": (build_ty_cockpit_overhead_breakers, {"category": "3_cockpit", "size_m": [1.28, 0.54, 0.32], "role": "overhead_panel"}),
    "ty_cockpit_canopy_rib_arch": (build_ty_cockpit_canopy_rib_arch, {"category": "3_cockpit", "size_m": [1.94, 2.02, 1.22], "role": "canopy_arch"}),
    "ty_bridge_holo_nav_table": (build_ty_bridge_holo_nav_table, {"category": "3_cockpit", "size_m": [1.92, 1.92, 1.48], "role": "holo_nav_table"}),
}
