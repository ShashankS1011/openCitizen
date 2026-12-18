"""Tessel Yards Group B — Physicalized Ship Systems, Piping & Engine Room (12 AAA Tier-3 Nanite Parts).

Maps 1:1 to SpaceGame's `ESpaceBay` & `FSpaceConduitSpec` (`SpaceShipSystems.h`):
  - Every component sits cleanly at Z = 0.00 m with operational front face facing -Y
  - Standardized rear/side conduit coupler ports at Z = 0.22 m (Power) & Z = 1.72 m (Coolant)
  - Designed for real in-game interaction: pull-out drawers, manual valve handwheels,
    breaker levers, hinged fuse/relay boxes & Chief Engineer engine-room controls!

Tier-3 Nanite Engineering Guarantees:
  - Powered by `loc_kit/tier3_detail_lib.py` (`Tier3Adapter` -> `TESSEL_SHIP_PALETTE`)
  - 100% opaque Nanite-safe geometry (ZERO `ty_glass_clear` / `ty_canopy_glass` on Nanite parts)
  - Exact cabinet footprints, sockets, and room-assembly clearances preserved (`<= 3%` drift)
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
    radius: float = 0.054,
    glow_mat: str = "ty_emi_cyan",
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> None:
    """100% opaque Nanite-safe analog aerospace pressure dial (machined brass rim, ticks & needle, ZERO glass!)."""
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


def _component_cabinet_shell(
    b: ShipKitBuilder,
    w: float = 1.12,
    d: float = 0.68,
    h: float = 1.88,
    accent: str = "ty_hull_accent_amber",
    status_glow: str = "ty_emi_green",
) -> None:
    """Standardized Tessel Yards physicalized S1/S2 component rack housing w/ Tier-3 rivet seams & bolted port collars."""
    hw, hd = w * 0.5, d * 0.5
    # Heavy bolted base skid plinth + pull-out slide-rail carriage
    b.chamfer_box((0.0, 0.0, 0.075), (w, d, 0.15), cut=0.025, mat="ty_int_frame_dark", bucket="heavy")
    b.box((0.0, -hd + 0.015, 0.075), (w - 0.14, 0.032, 0.085), "ty_hull_slate", bucket="mech")
    b.grab_handle((0.0, -hd, 0.075), length=0.34, standoff=0.048, radius=0.011, mat="ty_hazard_yellow", rot=(-math.pi * 0.5, 0.0, 0.0))
    # Backplate, top header hood, and twin chamfered structural side armor cheeks
    b.box((0.0, hd - 0.045, h * 0.5), (w, 0.09, h), "ty_armor_carbon", bucket="heavy")
    b.chamfer_box((0.0, 0.0, h - 0.095), (w, d, 0.19), cut=0.03, mat="ty_hull_gunmetal", bucket="heavy")
    for sx in (-1.0, 1.0):
        b.box((sx * (hw - 0.055), 0.0, h * 0.5), (0.11, d, h - 0.16), "ty_int_frame_dark", bucket="heavy")
        b.box((sx * (hw - 0.055), -hd + 0.022, h * 0.5), (0.068, 0.044, h - 0.34), "ty_hull_slate", bucket="mech")
        b.box((sx * (hw - 0.020), -hd + 0.008, h * 0.5), (0.018, 0.016, h - 0.44), accent, bucket="fine")
        # Tier-3 vertical aerospace rivet seam strips running along front side armor cheeks
        t3.add_rivet_seam_strip(
            b,
            p0=(sx * (hw - 0.062), -hd - 0.002, 0.24),
            p1=(sx * (hw - 0.062), -hd - 0.002, h - 0.24),
            width=0.038,
            thick=0.006,
            pitch=0.18,
            rivet_r=0.0045,
            up=(0.0, -1.0, 0.0),
        )
        # Standardized side conduit manifold couplers w/ bolted flange collars (Z=0.22 power, Z=1.72 coolant)
        b.cylinder((sx * (hw + 0.02), 0.06, 0.22), 0.048, 0.08, "ty_pipe_power_amber", segs=16, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((sx * (hw + 0.004), 0.06, 0.22), 0.072, 0.046, 0.022, "ty_hull_gunmetal", segs=16, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((sx * (hw + 0.02), 0.06, 1.72), 0.044, 0.08, "ty_pipe_coolant_cyan", segs=16, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((sx * (hw + 0.004), 0.06, 1.72), 0.068, 0.042, 0.022, "ty_titanium_bare", segs=16, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # Top header recessed status bar LEDs + accent badge
    b.status_bar_leds((-0.24, -hd - 0.002, h - 0.095), width=0.34, height=0.036, segments=8, lit_count=7, glow_mat=status_glow)
    b.box((0.26, -hd - 0.002, h - 0.095), (0.28, 0.016, 0.055), accent, bucket="fine")
    b.add_socket("power_port_l", (-hw, 0.06, 0.22), (-1.0, 0.0, 0.0), "conduit_power")
    b.add_socket("power_port_r", (+hw, 0.06, 0.22), (+1.0, 0.0, 0.0), "conduit_power")
    b.add_socket("coolant_port_l", (-hw, 0.06, 1.72), (-1.0, 0.0, 0.0), "conduit_coolant")
    b.add_socket("coolant_port_r", (+hw, 0.06, 1.72), (+1.0, 0.0, 0.0), "conduit_coolant")


def build_ty_sys_power_plant_bay(b: ShipKitBuilder) -> None:
    """11. Physicalized Fusion Power Plant Bay w/ opaque containment cage, flanged elbows, hydraulic dampers & Tier-3 MFD."""
    _component_cabinet_shell(b, 1.12, 0.68, 1.88, accent="ty_hull_accent_amber", status_glow="ty_emi_amber")
    # Armored lower & upper reactor containment caps w/ machined anchor bolt rings
    b.cylinder((0.0, 0.04, 0.25), 0.27, 0.15, "ty_hull_gunmetal", segs=24, bucket="mech")
    b.cylinder((0.0, 0.04, 1.38), 0.27, 0.14, "ty_hull_gunmetal", segs=24, bucket="mech")
    # Glowing amber fusion core reaction column inside 100% OPAQUE machined titanium containment cage (ZERO glass!)
    b.cylinder((0.0, 0.04, 0.82), 0.145, 0.98, "ty_emi_amber", segs=28, bucket="raw")
    for ci in range(8):
        ang = 2.0 * math.pi * ci / 8.0
        b.tube(
            (math.cos(ang) * 0.178, 0.04 + math.sin(ang) * 0.178, 0.34),
            (math.cos(ang) * 0.178, 0.04 + math.sin(ang) * 0.178, 1.30),
            0.0085,
            "ty_chrome_rod",
            segs=10,
        )
    # 5 heavy wound copper electromagnetic containment toroidal coils + helical bus windings
    for cz in (0.42, 0.62, 0.82, 1.02, 1.22):
        b.torus((0.0, 0.04, cz), 0.225, 0.034, "ty_copper_coil", major_segs=32, minor_segs=14)
        b.ring((0.0, 0.04, cz), 0.280, 0.235, 0.030, "ty_titanium_bare", segs=24, bucket="fine")
    b.helical_coil((0.0, 0.04, 0.82), coil_r=0.200, height=0.84, turns=6.5, tube_r=0.014, mat="ty_copper_coil")

    # 3 vertical titanium containment cage ribs + rear radiator heatsink block flanking reactor core
    for ang_deg in (-52, 52, 180):
        a = math.radians(ang_deg - 90)
        rx, ry = math.cos(a) * 0.285, 0.04 + math.sin(a) * 0.285
        b.box((rx, ry, 0.82), (0.044, 0.044, 1.12), "ty_hull_gunmetal", bucket="mech", rot=(0.0, 0.0, a))
    t3.add_cooling_fin_heatsink_block(
        b,
        center=(0.0, 0.22, 0.82),
        width=0.64,
        depth=0.10,
        height=0.86,
        fin_count=16,
    )
    # Twin lateral Tier-3 telescoping hydraulic core stabilizer dampers + flanged coolant elbows
    for sx in (-1.0, 1.0):
        t3.add_telescoping_hydraulic_piston(
            b,
            p0=(sx * 0.36, 0.12, 0.20),
            p1=(sx * 0.30, 0.08, 1.36),
            barrel_r=0.026,
            extend_frac=0.42,
            stages=2,
        )
        t3.add_braided_hose_loom(
            b,
            p0=(sx * 0.28, -0.02, 0.34),
            p1=(sx * 0.42, -0.14, 0.50),
            p2=(sx * 0.44, 0.04, 1.24),
            p3=(sx * 0.28, 0.02, 1.38),
            radius=0.018,
            strands=2,
            segs=18,
            ring_segs=10,
            n_clamps=2,
        )

    # Heavy front protective blast-cage bars + manual scram valve wheel + opaque output dial + Tier-3 hooded reactor MFD
    for gz in (0.52, 0.82, 1.12):
        b.tube((-0.36, -0.26, gz), (0.36, -0.26, gz), 0.011, "ty_titanium_bare", segs=12)
    b.box((0.36, -0.22, 0.62), (0.14, 0.14, 0.28), "ty_int_frame_dark", bucket="mech")
    b.tube((0.36, -0.28, 0.60), (0.36, -0.35, 0.72), 0.014, "ty_chrome_rod", segs=12)
    b.cylinder((0.36, -0.35, 0.72), 0.022, 0.10, "ty_hull_accent_crimson", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    _opaque_pressure_gauge(b, (-0.36, -0.27, 0.56), radius=0.056, glow_mat="ty_emi_amber", rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_rotary_handwheel_valve(
        b,
        center=(-0.34, -0.22, 0.94),
        radius=0.088,
        spokes=4,
        stem_h=0.10,
        rot=(math.pi * 0.5, 0.0, 0.0),
    )
    t3.add_recessed_mfd_bezel_screen(
        b,
        center=(0.0, -0.275, 1.56),
        width=0.52,
        height=0.22,
        depth=0.058,
        tile="reactor_core",
        hood_depth=0.032,
    )


def build_ty_sys_shield_generator_bay(b: ShipKitBuilder) -> None:
    """12. Physicalized Shield Generator Bay w/ dual toroidal emitters, heatsink blocks, hinged grille & Tier-3 MFD."""
    _component_cabinet_shell(b, 1.12, 0.68, 1.88, accent="ty_pipe_coolant_cyan", status_glow="ty_emi_cyan")
    # Central vertical titanium emitter core shaft
    b.cylinder((0.0, 0.04, 0.90), 0.095, 1.40, "ty_titanium_bare", segs=24, bucket="smooth")
    b.cylinder((0.0, 0.04, 0.90), 0.115, 0.18, "ty_emi_cyan", segs=24, bucket="raw")
    # Dual massive stacked toroidal shield emitter assemblies (upper & lower)
    for tz in (0.58, 1.14):
        b.torus((0.0, 0.04, tz), 0.26, 0.072, "ty_hull_gunmetal", major_segs=32, minor_segs=16)
        b.torus((0.0, 0.04, tz), 0.26, 0.042, "ty_emi_cyan", major_segs=32, minor_segs=12, bucket="raw")
        for ci in range(8):
            a = 2.0 * math.pi * ci / 8
            b.box((math.cos(a) * 0.26, 0.04 + math.sin(a) * 0.26, tz), (0.048, 0.16, 0.17), "ty_copper_coil", bucket="fine", rot=(0.0, 0.0, a))

    # 4 flanking high-energy cyan plasma capacitor tubes + rear heatsink block + braided feed looms
    for sx in (-0.36, 0.36):
        b.cylinder((sx, 0.14, 0.86), 0.064, 1.18, "ty_hull_ceramic_white", segs=20, bucket="smooth")
        b.cylinder((sx, 0.14, 0.86), 0.068, 0.36, "ty_emi_cyan", segs=20, bucket="raw")
        for rz in (0.42, 1.30):
            b.ring((sx, 0.14, rz), 0.078, 0.062, 0.055, "ty_titanium_bare", segs=20, bucket="fine")
        t3.add_braided_hose_loom(
            b,
            p0=(sx, 0.14, 0.26),
            p1=(sx * 1.08, -0.04, 0.56),
            p2=(sx * 1.04, -0.02, 1.16),
            p3=(sx, 0.14, 1.44),
            radius=0.015,
            strands=2,
            segs=18,
            ring_segs=10,
            n_clamps=2,
        )
    t3.add_cooling_fin_heatsink_block(
        b,
        center=(0.0, 0.22, 0.86),
        width=0.56,
        depth=0.095,
        height=0.90,
        fin_count=14,
    )

    # Hinged protective wire-mesh front guard grille w/ Tier-3 knuckle hinges & flush compression latch!
    b.perforated_grate((0.0, -0.28, 0.86), sx=0.86, sy=1.10, thick=0.022, cell_x=0.14, cell_y=0.14, bar_t=0.011,
                       mat="ty_titanium_bare", frame_mat="ty_hull_gunmetal", rot=(math.pi * 0.5, 0.0, 0.0))
    for hz in (0.50, 1.22):
        t3.add_hinge_knuckle_pin(
            b,
            center=(-0.44, -0.28, hz),
            length=0.16,
            leaf_w=0.050,
            leaf_t=0.010,
            knuckle_r=0.013,
            knuckles=3,
        )
    t3.add_compression_latch_handle(
        b,
        center=(0.32, -0.295, 0.86),
        width=0.13,
        height=0.18,
        depth=0.028,
    )
    # Upper Tier-3 hooded shield quadrant telemetry MFD + HV relay junction box
    t3.add_recessed_mfd_bezel_screen(
        b,
        center=(0.0, -0.26, 1.56),
        width=0.52,
        height=0.22,
        depth=0.058,
        tile="shield_hull",
        hood_depth=0.032,
    )
    t3.add_cable_gland_junction_box(
        b,
        center=(-0.34, -0.26, 1.56),
        width=0.18,
        height=0.18,
        depth=0.070,
        glands_bottom=2,
        glands_side=1,
    )


def build_ty_sys_cooler_unit_bay(b: ShipKitBuilder) -> None:
    """13. Physicalized Cryo Cooler Unit Bay w/ Tier-3 heatsink blocks, flanged elbows, rotary valve & braided cryo looms."""
    _component_cabinet_shell(b, 1.12, 0.68, 1.88, accent="ty_pipe_coolant_cyan", status_glow="ty_emi_cyan")
    # Twin Tier-3 densely finned cryogenic heat-exchanger radiator heatsink blocks w/ transverse copper heat-pipes!
    for sx in (-0.21, 0.21):
        t3.add_cooling_fin_heatsink_block(
            b,
            center=(sx, -0.02, 1.24),
            width=0.39,
            depth=0.34,
            height=0.52,
            fin_count=16,
        )
    # Frosted ceramic-white cryo manifold headers top & bottom of heat exchanger
    b.chamfer_box((0.0, 0.02, 1.56), (0.88, 0.42, 0.11), cut=0.025, mat="ty_hull_ceramic_white", bucket="plate")
    b.chamfer_box((0.0, 0.02, 0.90), (0.88, 0.42, 0.11), cut=0.025, mat="ty_hull_ceramic_white", bucket="plate")
    # Glowing cyan frosted coolant sight-tube running across manifold w/ brass guard rings
    b.tube((-0.36, -0.22, 0.90), (0.36, -0.22, 0.90), 0.022, "ty_emi_cyan", segs=16, bucket="raw")
    for rx in (-0.24, 0.0, 0.24):
        b.ring((rx, -0.22, 0.90), 0.030, 0.023, 0.016, "ty_brass_fitting", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # Twin Tier-3 flanged cryogenic return pipe elbows + braided cryo transfer hoses flanking cooler core
    for sx in (-1.0, 1.0):
        t3.add_flanged_pipe_elbow_manifold(
            b,
            center=(sx * 0.44, 0.08, 0.90),
            pipe_r=0.034,
            bend_r=0.11,
            angle_deg=90.0,
            bolt_count=6,
            rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
        )
        t3.add_braided_hose_loom(
            b,
            p0=(sx * 0.40, 0.12, 0.24),
            p1=(sx * 0.44, -0.06, 0.50),
            p2=(sx * 0.44, -0.04, 0.72),
            p3=(sx * 0.36, 0.04, 0.88),
            radius=0.016,
            strands=2,
            segs=16,
            ring_segs=10,
            n_clamps=2,
        )

    # Twin lower ducted axial cryo-blower fans with real pitched titanium rotors!
    for sx in (-0.24, 0.24):
        b.ring((sx, -0.14, 0.50), 0.21, 0.175, 0.28, "ty_hull_gunmetal", segs=24, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
        b.compressor_rotor((sx, -0.14, 0.50), radius=0.17, n_blades=12, rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((sx, -0.28, 0.50), 0.19, 0.175, 0.014, "ty_titanium_bare", segs=22, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((sx, -0.28, 0.50), 0.11, 0.098, 0.014, "ty_titanium_bare", segs=18, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.box((sx, -0.285, 0.50), (0.36, 0.014, 0.016), "ty_hull_gunmetal", bucket="fine")
        b.box((sx, -0.285, 0.50), (0.016, 0.014, 0.36), "ty_hull_gunmetal", bucket="fine")

    # Tier-3 manual cryo-coolant shutoff valve handwheel + opaque pressure dial + hooded cryo MFD
    t3.add_rotary_handwheel_valve(
        b,
        center=(0.34, -0.22, 0.92),
        radius=0.105,
        spokes=5,
        stem_h=0.12,
        wheel_mat="accent_blue",
        rot=(math.pi * 0.5, 0.0, 0.0),
    )
    _opaque_pressure_gauge(b, (-0.34, -0.26, 0.92), radius=0.056, glow_mat="ty_emi_cyan", rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_recessed_mfd_bezel_screen(
        b,
        center=(0.0, -0.235, 1.56),
        width=0.44,
        height=0.16,
        depth=0.050,
        tile="cryo_thermal",
        hood_depth=0.024,
    )


def build_ty_sys_jump_drive_core(b: ShipKitBuilder) -> None:
    """14. High-detail spinning-ring gravimetric/jump drive spool w/ Tier-3 stabilizer pistons, flanges, elbows & MFD."""
    # Heavy octagonal armored drive base plinth (1.30m x 1.15m x 1.98m)
    b.chamfer_box((0.0, 0.0, 0.14), (1.30, 1.15, 0.28), cut=0.14, mat="ty_int_frame_dark", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 1.84), (1.22, 1.06, 0.24), cut=0.14, mat="ty_hull_gunmetal", bucket="heavy")
    b.stencil_quad((0.0, -0.58, 0.14), 0.88, 0.12, region="hazard_chevrons", facing="-Y")
    # 4 heavy angled corner structural stabilizer columns + Tier-3 telescoping hydraulic shock stabilizer pistons!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.beam((sx * 0.52, sy * 0.44, 0.24), (sx * 0.46, sy * 0.38, 1.76), 0.088, 0.088, "ty_int_frame_dark", bucket="heavy")
            b.tube((sx * 0.45, sy * 0.38, 0.26), (sx * 0.40, sy * 0.32, 1.74), 0.024, "ty_copper_coil", segs=14)
            t3.add_telescoping_hydraulic_piston(
                b,
                p0=(sx * 0.50, sy * 0.42, 0.26),
                p1=(sx * 0.36, sy * 0.28, 0.82),
                barrel_r=0.026,
                extend_frac=0.45,
                stages=2,
            )

    # Central spinning gravimetric quantum spool core + 3 tilted concentric magnetic gimbal rings!
    cx, cy, cz = 0.0, 0.0, 1.02
    b.sphere((cx, cy, cz), 0.18, "ty_emi_ion_blue", u_segs=28, v_segs=18, bucket="raw")
    b.torus((cx, cy, cz), 0.29, 0.032, "ty_copper_coil", major_segs=32, minor_segs=14, rot=(0.55, 0.35, 0.0))
    b.torus((cx, cy, cz), 0.38, 0.044, "ty_titanium_bare", major_segs=36, minor_segs=16, rot=(-0.42, 0.62, 0.30))
    b.torus((cx, cy, cz), 0.38, 0.018, "ty_emi_cyan", major_segs=36, minor_segs=10, bucket="raw", rot=(-0.42, 0.62, 0.30))
    b.torus((cx, cy, cz), 0.47, 0.052, "ty_hull_gunmetal", major_segs=36, minor_segs=16, rot=(0.24, -0.28, 0.15))
    for i in range(8):
        a = 2.0 * math.pi * i / 8
        b.push_tr((cx, cy, cz), (0.24, -0.28, 0.15))
        b.chamfer_box((math.cos(a) * 0.47, math.sin(a) * 0.47, 0.0), (0.095, 0.095, 0.13), cut=0.012,
                      mat="ty_hull_accent_amber" if i % 2 == 0 else "ty_hull_slate", bucket="mech", rot=(0.0, 0.0, a))
        b.pop_xform()

    # Upper/lower axial gravimetric emitter cones w/ Tier-3 machined anchor flanges + twin cooling-fin heatsink blocks
    t3.add_machined_anchor_flange(b, center=(0.0, 0.0, 0.28), outer_r=0.36, inner_r=0.22, height=0.085, bolt_count=8, gusset_count=4)
    t3.add_machined_anchor_flange(b, center=(0.0, 0.0, 1.72), outer_r=0.36, inner_r=0.22, height=0.085, bolt_count=8, gusset_count=4, rot=(math.pi, 0.0, 0.0))
    b.lathe([(0.34, 0.0), (0.20, 0.22), (0.12, 0.32)], center=(0.0, 0.0, 0.28), segs=24, mat="ty_hull_gunmetal", bucket="mech", closed=False)
    b.lathe([(0.12, 0.0), (0.20, 0.10), (0.34, 0.32)], center=(0.0, 0.0, 1.42), segs=24, mat="ty_hull_gunmetal", bucket="mech", closed=False)
    for sx in (-1.0, 1.0):
        t3.add_cooling_fin_heatsink_block(
            b,
            center=(sx * 0.56, 0.0, 1.02),
            width=0.38,
            depth=0.10,
            height=0.46,
            fin_count=12,
            rot=(0.0, 0.0, sx * math.pi * 0.5),
        )
        t3.add_flanged_pipe_elbow_manifold(
            b,
            center=(sx * 0.42, 0.36, 0.28),
            pipe_r=0.038,
            bend_r=0.12,
            angle_deg=90.0,
            bolt_count=6,
            rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
        )
        t3.add_braided_hose_loom(
            b,
            p0=(sx * 0.48, -0.34, 0.26),
            p1=(sx * 0.58, -0.30, 0.72),
            p2=(sx * 0.56, -0.24, 1.38),
            p3=(sx * 0.42, -0.28, 1.72),
            radius=0.020,
            strands=2,
            segs=20,
            ring_segs=10,
            n_clamps=3,
        )
    # Front Tier-3 recessed hooded jump spool calibration MFD + base bolt plates
    t3.add_recessed_mfd_bezel_screen(
        b,
        center=(0.0, -0.52, 1.76),
        width=0.60,
        height=0.25,
        depth=0.085,
        tile="jump_spool",
        hood_depth=0.042,
    )
    t3.add_recessed_hex_bolt_plate(
        b,
        center=(0.0, 0.575, 0.14),
        width=0.42,
        height=0.18,
        thick=0.016,
        cols=3,
        rows=2,
        bolt_r=0.009,
        rot=(-math.pi * 0.5, 0.0, 0.0),
    )


def build_ty_sys_avionics_blade_rack(b: ShipKitBuilder) -> None:
    """15. Open optical flight-computer blade rack w/ Tier-3 hooded MFD, louver vents, braided looms & junction box."""
    _component_cabinet_shell(b, 1.12, 0.68, 1.88, accent="ty_hull_slate", status_glow="ty_emi_green")
    # Top Tier-3 hooded recessed diagnostic MFD bay
    t3.add_recessed_mfd_bezel_screen(
        b,
        center=(0.0, -0.26, 1.44),
        width=0.84,
        height=0.36,
        depth=0.095,
        tile="avionics_diag",
        hood_depth=0.045,
    )

    # Top bank: 4 horizontal blade drawers (with 1 slightly pulled out for physicalized realism!)
    for i in range(4):
        bz = 1.12 - i * 0.115
        pull_out = -0.055 if i == 1 else 0.0
        b.chamfer_box((0.0, -0.04 + pull_out, bz), (0.84, 0.52, 0.092), cut=0.012, mat="ty_hull_slate", bucket="plate")
        b.box((0.0, -0.305 + pull_out, bz), (0.82, 0.018, 0.080), "ty_hull_gunmetal", bucket="fine")
        for sx in (-0.36, 0.36):
            b.chamfer_box((sx, -0.322 + pull_out, bz), (0.044, 0.026, 0.052), cut=0.005, mat="ty_titanium_bare", bucket="fine")
        b.status_bar_leds((-0.14, -0.318 + pull_out, bz), width=0.22, height=0.018, segments=6, lit_count=6 if i != 2 else 4,
                          glow_mat="ty_emi_green" if i != 2 else "ty_emi_amber")
        b.box((0.18, -0.318 + pull_out, bz), (0.16, 0.012, 0.026), "ty_emi_cyan", bucket="raw")

    # Lower bank: 6 vertical hot-swap compute blades + Tier-3 braided optical jumper looms + cable-gland bus box!
    for j in range(6):
        bx = -0.35 + j * 0.14
        pull_out = -0.045 if j == 4 else 0.0
        b.chamfer_box((bx, -0.02 + pull_out, 0.44), (0.115, 0.52, 0.46), cut=0.012, mat="ty_hull_gunmetal", bucket="plate")
        b.box((bx, -0.285 + pull_out, 0.44), (0.096, 0.018, 0.42), "ty_hull_slate", bucket="fine")
        b.box((bx, -0.298 + pull_out, 0.60), (0.056, 0.014, 0.024), "ty_emi_cyan" if j % 2 == 0 else "ty_emi_green", bucket="raw")
        b.grab_handle((bx, -0.296 + pull_out, 0.30), length=0.068, standoff=0.028, radius=0.006, mat="ty_chrome_rod", rot=(-math.pi * 0.5, 0.0, 0.0))

    # Tier-3 multi-strand optical patch harnesses + cooling intake vent grilles on cabinet flanks
    t3.add_braided_hose_loom(
        b,
        p0=(-0.35, -0.30, 0.52),
        p1=(-0.26, -0.37, 0.46),
        p2=(-0.14, -0.37, 0.44),
        p3=(-0.07, -0.30, 0.52),
        radius=0.009,
        strands=2,
        segs=16,
        ring_segs=10,
        n_clamps=1,
    )
    t3.add_braided_hose_loom(
        b,
        p0=(0.07, -0.30, 0.50),
        p1=(0.16, -0.37, 0.44),
        p2=(0.28, -0.37, 0.44),
        p3=(0.35, -0.30, 0.50),
        radius=0.009,
        strands=2,
        segs=16,
        ring_segs=10,
        n_clamps=1,
    )
    for sx in (-1.0, 1.0):
        t3.add_angled_louver_vent_grille(
            b,
            center=(sx * 0.555, 0.04, 0.96),
            width=0.38,
            height=0.52,
            depth=0.036,
            blade_count=8,
            angle_deg=28.0,
            rot=(0.0, 0.0, sx * math.pi * 0.5),
        )


def build_ty_sys_capacitor_bank_bay(b: ShipKitBuilder) -> None:
    """16. High-voltage weapons/thruster capacitor cells w/ Tier-3 discharge switchbank, heatsinks & HV bus looms."""
    _component_cabinet_shell(b, 1.12, 0.68, 1.88, accent="ty_hazard_yellow", status_glow="ty_emi_amber")
    # 6 tall ribbed ceramic-insulated high-voltage capacitor cylinders (2 tiers of 3 cells!)
    for tier_z in (0.56, 1.24):
        b.box((0.0, 0.02, tier_z - 0.28), (0.90, 0.52, 0.055), "ty_int_frame_dark", bucket="mech")
        for cx in (-0.28, 0.0, 0.28):
            b.cylinder((cx, 0.04, tier_z), 0.105, 0.46, "ty_hull_ceramic_white", segs=24, bucket="smooth")
            for rz in (-0.14, 0.0, 0.14):
                b.ring((cx, 0.04, tier_z + rz), 0.122, 0.102, 0.032, "ty_hull_gunmetal", segs=24, bucket="fine")
            b.box((cx, -0.068, tier_z), (0.026, 0.016, 0.36), "ty_emi_amber" if tier_z < 1.0 else "ty_emi_cyan", bucket="raw")
            b.cylinder((cx, 0.04, tier_z + 0.26), 0.036, 0.08, "ty_copper_coil", segs=16, bucket="mech")
        # Heavy machined copper high-current cross-busbar linking all 3 cells!
        b.chamfer_box((0.0, 0.04, tier_z + 0.29), (0.72, 0.065, 0.034), cut=0.006, mat="ty_copper_coil", bucket="mech")
        for cx in (-0.28, 0.0, 0.28):
            b.fastener_bolt((cx, 0.04, tier_z + 0.308), radius=0.016, height=0.014, mat="ty_brass_fitting")

    # Rear Tier-3 thermal heatsink blocks + flanking HV braided discharge cable looms + relay junction box
    t3.add_cooling_fin_heatsink_block(
        b,
        center=(0.0, 0.22, 0.90),
        width=0.72,
        depth=0.09,
        height=1.12,
        fin_count=16,
    )
    for sx in (-1.0, 1.0):
        t3.add_braided_hose_loom(
            b,
            p0=(sx * 0.42, 0.04, 0.32),
            p1=(sx * 0.45, -0.14, 0.72),
            p2=(sx * 0.45, -0.14, 1.18),
            p3=(sx * 0.38, 0.04, 1.54),
            radius=0.017,
            strands=2,
            segs=18,
            ring_segs=10,
            n_clamps=2,
        )

    # Front safety caution bar + HIGH VOLTAGE stencil + Tier-3 guarded emergency discharge breaker panel!
    b.box((0.0, -0.28, 0.92), (0.88, 0.042, 0.14), "ty_int_frame_dark", bucket="mech")
    b.stencil_quad((-0.18, -0.304, 0.92), 0.44, 0.10, region="high_voltage", facing="-Y")
    t3.add_industrial_toggle_breaker_panel(
        b,
        center=(0.24, -0.304, 0.92),
        width=0.26,
        height=0.14,
        depth=0.036,
        cols=3,
        rows=1,
    )


def build_ty_sys_life_support_unit(b: ShipKitBuilder) -> None:
    """17. Atmospheric O2 scrubber cylinders, filter cartridges, Tier-3 rotary valve, elbows, opaque gauges & hooded MFD."""
    _component_cabinet_shell(b, 1.12, 0.68, 1.88, accent="ty_emi_green", status_glow="ty_emi_green")
    # Twin tall pressurized O2/N2 reserve tanks on left side in bolted titanium cradle bands
    for tx in (-0.28, -0.04):
        b.cylinder((tx, 0.06, 0.86), 0.105, 1.04, "ty_hull_ceramic_white", segs=24, bucket="smooth")
        b.sphere((tx, 0.06, 1.38), 0.105, "ty_hull_ceramic_white", u_segs=20, v_segs=12)
        b.sphere((tx, 0.06, 0.34), 0.105, "ty_hull_ceramic_white", u_segs=20, v_segs=12)
        b.cylinder((tx, 0.06, 1.50), 0.036, 0.10, "ty_brass_fitting", segs=14, bucket="fine")
        for sz in (0.56, 1.14):
            b.ring((tx, 0.06, sz), 0.118, 0.104, 0.048, "ty_hull_gunmetal", segs=24, bucket="mech")
        b.ring((tx, 0.06, 1.24), 0.109, 0.103, 0.065, "ty_emi_green", segs=24, bucket="raw")

    # Right side: 3 pull-out replaceable pleated CO2 scrubber filter cartridges + Tier-3 flanged manifold elbow
    for fz in (0.46, 0.78, 1.10):
        b.cylinder((0.28, -0.02, fz), 0.115, 0.24, "ty_hull_slate", segs=22, bucket="mech")
        b.cooling_fin_array((0.28, -0.08, fz), width=0.18, depth=0.14, height=0.18, count=8, mat="ty_titanium_bare", tie_mat="ty_brass_fitting")
        b.grab_handle((0.28, -0.22, fz), length=0.14, standoff=0.035, radius=0.008, mat="ty_hazard_yellow", rot=(-math.pi * 0.5, 0.0, 0.0))

    # Tier-3 hooded atmospheric telemetry MFD + dual opaque pressure dials + rotary O2 regulator valve + braided O2 loom
    t3.add_recessed_mfd_bezel_screen(
        b,
        center=(0.18, -0.24, 1.50),
        width=0.46,
        height=0.26,
        depth=0.065,
        tile="life_support",
        hood_depth=0.032,
    )
    _opaque_pressure_gauge(b, (-0.28, -0.25, 1.50), radius=0.052, glow_mat="ty_emi_green", rot=(math.pi * 0.5, 0.0, 0.0))
    _opaque_pressure_gauge(b, (-0.10, -0.25, 1.50), radius=0.052, glow_mat="ty_emi_cyan", rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_rotary_handwheel_valve(
        b,
        center=(0.28, -0.21, 1.28),
        radius=0.085,
        spokes=5,
        stem_h=0.11,
        wheel_mat="emi_green",
        rot=(math.pi * 0.5, 0.0, 0.0),
    )
    t3.add_flanged_pipe_elbow_manifold(
        b,
        center=(-0.40, 0.06, 1.46),
        pipe_r=0.030,
        bend_r=0.10,
        angle_deg=90.0,
        bolt_count=6,
    )
    t3.add_braided_hose_loom(
        b,
        p0=(-0.28, 0.06, 1.54),
        p1=(-0.18, -0.14, 1.62),
        p2=(0.08, -0.14, 1.58),
        p3=(0.28, 0.02, 1.24),
        radius=0.016,
        strands=2,
        segs=18,
        ring_segs=10,
        n_clamps=2,
    )


def build_ty_sys_engine_room_manifold(b: ShipKitBuilder) -> None:
    """18. HERO Interactive Engine Room Core (2.8m x 1.85m x 2.52m) w/ opaque plasma cage, Tier-3 valves, elbows, pistons & MFDs."""
    # Heavy bolted engineering deck pedestal + overhead structural gantry bridge
    b.chamfer_box((0.0, 0.10, 0.13), (2.80, 1.72, 0.26), cut=0.12, mat="ty_int_frame_dark", bucket="heavy")
    b.chamfer_box((0.0, 0.22, 2.38), (2.76, 1.48, 0.26), cut=0.12, mat="ty_hull_gunmetal", bucket="heavy")
    b.stencil_quad((0.0, -0.525, 2.38), 1.06, 0.18, region="engine_room", facing="-Y")

    # Twin massive flanking aerospace drive turbines (Port X=-0.94, Starboard X=+0.94)
    for sx in (-1.0, 1.0):
        tx = sx * 0.94
        b.cylinder((tx, 0.18, 1.28), 0.44, 1.26, "ty_hull_gunmetal", segs=28, bucket="heavy", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((tx, -0.44, 1.28), 0.48, 0.36, 0.14, "ty_titanium_bare", segs=28, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((tx, -0.34, 1.28), 0.47, 0.42, 0.06, "ty_hull_accent_amber", segs=28, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.compressor_rotor((tx, -0.40, 1.28), radius=0.35, n_blades=16, rot=(math.pi * 0.5, 0.0, 0.0))
        b.cylinder((tx, 0.68, 1.28), 0.46, 0.34, "ty_titanium_heatblued", segs=28, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        for my in (-0.10, 0.14, 0.38):
            b.torus((tx, my, 1.28), 0.45, 0.028, "ty_copper_coil", major_segs=32, minor_segs=14, rot=(math.pi * 0.5, 0.0, 0.0))
        b.chamfer_box((tx, 0.18, 0.54), (0.58, 0.88, 0.62), cut=0.06, mat="ty_hull_slate", bucket="heavy")
        b.beam((tx + sx * 0.36, 0.18, 0.26), (tx + sx * 0.26, 0.18, 2.28), 0.095, 0.12, "ty_int_frame_dark", bucket="heavy")
        b.ring((tx, -0.22, 1.28), 0.455, 0.435, 0.024, "ty_emi_ion_blue", segs=28, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
        # Tier-3 hydraulic turbine shock-stabilizer piston + flanged high-pressure coolant/fuel elbow + flank heatsink
        t3.add_telescoping_hydraulic_piston(
            b,
            p0=(tx + sx * 0.32, -0.22, 0.26),
            p1=(tx + sx * 0.24, -0.18, 0.96),
            barrel_r=0.036,
            extend_frac=0.44,
            stages=2,
        )
        t3.add_flanged_pipe_elbow_manifold(
            b,
            center=(tx + sx * 0.26, 0.52, 0.60),
            pipe_r=0.054,
            bend_r=0.16,
            angle_deg=90.0,
            bolt_count=8,
            rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
        )
        t3.add_cooling_fin_heatsink_block(
            b,
            center=(tx, 0.18, 1.82),
            width=0.46,
            depth=0.12,
            height=0.22,
            fin_count=12,
        )

    # CENTRAL SCULPTED PLASMA INJECTOR CHAMBER (100% OPAQUE containment bar cage — ZERO translucent glass!)
    b.cylinder((0.0, 0.18, 1.32), 0.18, 1.54, "ty_emi_ion_blue", segs=28, bucket="raw")
    b.helical_coil((0.0, 0.18, 1.32), coil_r=0.255, height=1.34, turns=5.5, tube_r=0.024, mat="ty_copper_coil")
    for ci in range(12):
        ca = 2.0 * math.pi * ci / 12.0
        b.tube(
            (math.cos(ca) * 0.34, 0.18 + math.sin(ca) * 0.34, 0.56),
            (math.cos(ca) * 0.34, 0.18 + math.sin(ca) * 0.34, 2.08),
            0.011,
            "ty_chrome_rod",
            segs=10,
        )
    for rz in (0.62, 0.97, 1.32, 1.67, 2.02):
        b.ring((0.0, 0.18, rz), 0.45, 0.35, 0.088, "ty_hull_gunmetal", segs=28, bucket="mech")
        b.torus((0.0, 0.18, rz), 0.41, 0.022, "ty_copper_coil", major_segs=32, minor_segs=14)
        b.ring((0.0, 0.18, rz), 0.455, 0.440, 0.018, "ty_emi_cyan", segs=28, bucket="raw")
    for ri in range(6):
        ra = 2.0 * math.pi * ri / 6 + math.pi / 6
        b.box((math.cos(ra) * 0.40, 0.18 + math.sin(ra) * 0.40, 1.32), (0.048, 0.056, 1.56), "ty_int_frame_dark", bucket="mech", rot=(0.0, 0.0, ra))
    for sx in (-1.0, 1.0):
        b.tube((sx * 0.36, 0.18, 1.28), (sx * 0.66, 0.18, 1.28), 0.14, "ty_titanium_heatblued", segs=22)
        b.ring((sx * 0.50, 0.18, 1.28), 0.175, 0.135, 0.055, "ty_brass_fitting", segs=20, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # FRONT INTERACTIVE CHIEF ENGINEER CONSOLE + TIER-3 HOODED MFDS, ROTARY VALVES, GUARDED BREAKERS & OPAQUE DIALS!
    b.chamfer_box((0.0, -0.46, 0.62), (1.36, 0.56, 0.78), cut=0.05, mat="ty_int_frame_dark", bucket="heavy")
    deck_pts = [(-0.32, 0.88), (0.28, 0.88), (0.28, 1.14), (-0.28, 1.02)]
    b.extrude_poly(deck_pts, 1.32, axis="X", center=(0.0, -0.46, 0.0), mat="ty_hull_gunmetal", bucket="plate")
    # 3 Tier-3 hooded Chief Engineer diagnostic MFDs angled toward standing engineer!
    t3.add_recessed_mfd_bezel_screen(b, center=(-0.41, -0.56, 1.18), width=0.36, height=0.25, depth=0.062, tile="reactor_core", hood_depth=0.032, rot=(0.22, 0.0, 0.16))
    t3.add_recessed_mfd_bezel_screen(b, center=(0.00, -0.58, 1.19), width=0.42, height=0.27, depth=0.062, tile="engine_manifold", hood_depth=0.032, rot=(0.22, 0.0, 0.0))
    t3.add_recessed_mfd_bezel_screen(b, center=(+0.41, -0.56, 1.18), width=0.36, height=0.25, depth=0.062, tile="cryo_thermal", hood_depth=0.032, rot=(0.22, 0.0, -0.16))

    # Dual Tier-3 MANUAL OVERRIDE VALVE HANDWHEELS on flanking manifold columns (Fuel Crimson + Coolant Cyan)
    t3.add_rotary_handwheel_valve(b, center=(-0.82, -0.44, 0.86), radius=0.155, spokes=5, stem_h=0.14, wheel_mat="accent_red", rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_rotary_handwheel_valve(b, center=(+0.82, -0.44, 0.86), radius=0.155, spokes=5, stem_h=0.14, wheel_mat="accent_blue", rot=(math.pi * 0.5, 0.0, 0.0))
    # Central mechanical split manual throttle override levers + Tier-3 guarded scram toggle banks + 4 opaque dials
    for sx in (-0.06, 0.06):
        b.box((sx, -0.62, 0.99), (0.032, 0.18, 0.035), "ty_armor_carbon", bucket="fine")
        b.tube((sx, -0.62, 0.99), (sx, -0.68, 1.11), 0.011, "ty_chrome_rod", segs=12)
        b.cylinder((sx, -0.68, 1.11), 0.018, 0.065, "ty_hull_accent_amber", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    t3.add_industrial_toggle_breaker_panel(b, center=(-0.34, -0.68, 0.96), width=0.24, height=0.14, depth=0.034, cols=4, rows=2, rot=(-0.45, 0.0, 0.0))
    t3.add_industrial_toggle_breaker_panel(b, center=(+0.34, -0.68, 0.96), width=0.24, height=0.14, depth=0.034, cols=4, rows=2, rot=(-0.45, 0.0, 0.0))
    for gx, gmat in ((-0.52, "ty_emi_amber"), (-0.36, "ty_emi_cyan"), (0.36, "ty_emi_cyan"), (0.52, "ty_emi_amber")):
        _opaque_pressure_gauge(b, (gx, -0.75, 0.72), radius=0.052, glow_mat=gmat, rot=(math.pi * 0.5, 0.0, 0.0))

    # Tier-3 braided feeder hose looms routing power, coolant & fuel right into the drive core!
    for sx, pmat in ((-1.0, "ty_pipe_power_amber"), (1.0, "ty_pipe_coolant_cyan")):
        t3.add_braided_hose_loom(
            b,
            p0=(sx * 1.30, 0.05, 0.30),
            p1=(sx * 1.36, -0.22, 0.76),
            p2=(sx * 1.24, -0.28, 1.62),
            p3=(sx * 0.96, 0.02, 2.26),
            radius=0.028,
            strands=2,
            segs=22,
            ring_segs=12,
            n_clamps=3,
            hose_mat=pmat,
        )
        t3.add_braided_hose_loom(
            b,
            p0=(sx * 0.82, -0.44, 0.84),
            p1=(sx * 0.78, -0.20, 0.62),
            p2=(sx * 0.48, -0.18, 0.68),
            p3=(sx * 0.34, 0.04, 0.88),
            radius=0.020,
            strands=2,
            segs=18,
            ring_segs=10,
            n_clamps=2,
            hose_mat="ty_pipe_fuel_red" if sx < 0 else "ty_pipe_coolant_cyan",
        )


def build_ty_sys_conduit_power_run_2m(b: ShipKitBuilder) -> None:
    """19. Wall-mounted 2.0m amber high-voltage armored power trunk pipes + Tier-3 braided looms, junction box & clamp plates."""
    b.box((0.0, -0.02, 0.0), (2.0, 0.04, 0.44), "ty_int_frame_dark", bucket="mech")
    # Rivet seam strips along top & bottom of wall rail
    for sz in (-0.19, 0.19):
        t3.add_rivet_seam_strip(
            b,
            p0=(-0.96, -0.042, sz),
            p1=(+0.96, -0.042, sz),
            width=0.032,
            thick=0.006,
            pitch=0.18,
            rivet_r=0.0045,
            up=(0.0, -1.0, 0.0),
        )
    # 3 parallel insulated amber high-voltage power bus pipes + Tier-3 multi-strand braided sensor harness
    pipe_specs = [(0.13, 0.036, "ty_pipe_power_amber"), (0.01, 0.044, "ty_pipe_power_amber"), (-0.12, 0.030, "ty_hose_rubber")]
    for pz, pr, pmat in pipe_specs:
        b.tube((-1.0, -0.095, pz), (1.0, -0.095, pz), pr, pmat, segs=18)
    t3.add_braided_hose_loom(
        b,
        p0=(-0.98, -0.085, -0.18),
        p1=(-0.35, -0.115, -0.16),
        p2=(+0.35, -0.075, -0.19),
        p3=(+0.98, -0.085, -0.18),
        radius=0.014,
        strands=2,
        segs=22,
        ring_segs=10,
        n_clamps=3,
    )

    # 4 heavy sculpted bolted titanium clamp saddle brackets w/ Tier-3 recessed hex bolt anchor plates
    for bx in (-0.82, -0.28, 0.28, 0.82):
        b.chamfer_box((bx, -0.08, 0.0), (0.072, 0.16, 0.46), cut=0.015, mat="ty_hull_gunmetal", bucket="mech")
        b.box((bx, -0.155, 0.0), (0.046, 0.022, 0.42), "ty_titanium_bare", bucket="fine")
        t3.add_recessed_hex_bolt_plate(
            b,
            center=(bx, -0.162, 0.0),
            width=0.064,
            height=0.38,
            thick=0.010,
            cols=1,
            rows=2,
            bolt_r=0.007,
            rot=(math.pi * 0.5, 0.0, 0.0),
        )
    # Inline splice collars + Tier-3 compact HV relay tap junction box + caution stencil tag
    for sx in (-0.54, 0.54):
        b.cylinder((sx, -0.095, 0.01), 0.056, 0.09, "ty_hull_gunmetal", segs=18, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((sx, -0.095, 0.01), 0.058, 0.022, "ty_emi_amber", segs=18, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    t3.add_cable_gland_junction_box(
        b,
        center=(-0.54, -0.115, 0.13),
        width=0.18,
        height=0.14,
        depth=0.075,
        glands_bottom=2,
        glands_side=1,
    )
    b.box((0.0, -0.145, 0.01), (0.42, 0.028, 0.15), "ty_int_frame_dark", bucket="fine")
    b.stencil_quad((0.0, -0.162, 0.01), 0.38, 0.12, region="high_voltage", facing="-Y")


def build_ty_sys_conduit_coolant_run_2m(b: ShipKitBuilder) -> None:
    """20. Wall-mounted 2.0m cryogenic cyan coolant twin-pipes w/ opaque sight-cage, Tier-3 valve, heatsink & braided loom."""
    b.box((0.0, -0.02, 0.0), (2.0, 0.04, 0.44), "ty_int_frame_dark", bucket="mech")
    for pz in (-0.11, 0.11):
        b.tube((-1.0, -0.095, pz), (1.0, -0.095, pz), 0.040, "ty_pipe_coolant_cyan", segs=18)
        for sx in (-0.66, 0.66):
            b.cylinder((sx, -0.095, pz), 0.050, 0.16, "ty_hull_ceramic_white", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((sx, -0.095, pz), 0.053, 0.022, "ty_titanium_bare", segs=20, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # Inline 100% OPAQUE slotted brass/titanium cryo flow sight-cage around glowing cyan fluid column (ZERO glass!)
    b.cylinder((-0.18, -0.095, 0.11), 0.034, 0.34, "ty_emi_cyan", segs=18, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    for ci in range(6):
        ang = 2.0 * math.pi * ci / 6.0
        b.tube(
            (-0.34, -0.095 + math.cos(ang) * 0.052, 0.11 + math.sin(ang) * 0.052),
            (-0.02, -0.095 + math.cos(ang) * 0.052, 0.11 + math.sin(ang) * 0.052),
            0.0065,
            "ty_brass_fitting",
            segs=8,
        )
    for fx in (-0.35, -0.18, -0.01):
        b.cylinder((fx, -0.095, 0.11), 0.062, 0.036, "ty_brass_fitting", segs=18, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))

    # Tier-3 inline cryo radiator heatsink collar + braided bypass bleed hose + manual shutoff valve + opaque dial!
    t3.add_cooling_fin_heatsink_block(
        b,
        center=(0.66, -0.095, 0.0),
        width=0.26,
        depth=0.11,
        height=0.34,
        fin_count=10,
    )
    t3.add_braided_hose_loom(
        b,
        p0=(-0.82, -0.11, -0.11),
        p1=(-0.42, -0.15, -0.16),
        p2=(+0.02, -0.14, -0.15),
        p3=(+0.26, -0.11, -0.11),
        radius=0.013,
        strands=2,
        segs=18,
        ring_segs=10,
        n_clamps=2,
    )
    b.chamfer_box((0.26, -0.095, -0.11), (0.18, 0.14, 0.16), cut=0.02, mat="ty_hull_gunmetal", bucket="mech")
    t3.add_rotary_handwheel_valve(
        b,
        center=(0.26, -0.14, -0.11),
        radius=0.095,
        spokes=5,
        stem_h=0.11,
        wheel_mat="accent_red",
        rot=(math.pi * 0.5, 0.0, 0.0),
    )
    _opaque_pressure_gauge(b, (0.26, -0.14, 0.11), radius=0.048, glow_mat="ty_emi_cyan", rot=(math.pi * 0.5, 0.0, 0.0))

    # Bolted clamp brackets + CRYO COOLANT stencil tag
    for bx in (-0.86, 0.86):
        b.chamfer_box((bx, -0.08, 0.0), (0.070, 0.16, 0.44), cut=0.015, mat="ty_hull_gunmetal", bucket="mech")
        t3.add_recessed_hex_bolt_plate(
            b,
            center=(bx, -0.162, 0.0),
            width=0.062,
            height=0.36,
            thick=0.010,
            cols=1,
            rows=2,
            bolt_r=0.007,
            rot=(math.pi * 0.5, 0.0, 0.0),
        )
    b.box((-0.18, -0.145, -0.11), (0.38, 0.026, 0.12), "ty_int_frame_dark", bucket="fine")
    b.stencil_quad((-0.18, -0.162, -0.11), 0.34, 0.095, region="cryo_coolant", facing="-Y")


def build_ty_sys_conduit_junction_box(b: ShipKitBuilder) -> None:
    """21. Interactive wall fuse/relay junction box w/ opaque fuse cages, Tier-3 knuckle hinges, compression latch & looms."""
    b.chamfer_box((0.0, -0.09, 0.36), (0.56, 0.18, 0.66), cut=0.028, mat="ty_hull_gunmetal", bucket="heavy")
    b.box((0.0, -0.135, 0.36), (0.46, 0.10, 0.54), "ty_armor_carbon", bucket="mech")
    for bz in (0.22, 0.50):
        b.box((0.0, -0.125, bz), (0.40, 0.028, 0.036), "ty_copper_coil", bucket="mech")

    # 4 pull-out physicalized OPAQUE slotted ceramic/brass FUSE CARTRIDGES (3 cyan nominal, 1 amber pullable — ZERO glass!)
    for idx, fx in enumerate((-0.144, -0.048, 0.048, 0.144)):
        pull = -0.026 if idx == 2 else 0.0
        glow = "ty_emi_amber" if idx == 2 else "ty_emi_cyan"
        b.cylinder((fx, -0.145 + pull, 0.36), 0.016, 0.21, glow, segs=16, bucket="raw")
        for r_off in (-0.05, 0.0, 0.05):
            b.ring((fx, -0.145 + pull, 0.36 + r_off), 0.025, 0.017, 0.012, "ty_hull_ceramic_white", segs=14, bucket="fine")
        for cap_z in (0.24, 0.48):
            b.cylinder((fx, -0.145 + pull, cap_z), 0.028, 0.044, "ty_brass_fitting", segs=16, bucket="fine")
        b.grab_handle((fx, -0.172 + pull, 0.36), length=0.042, standoff=0.022, radius=0.0045, mat="ty_hazard_yellow",
                      rot=(-math.pi * 0.5, 0.0, math.pi * 0.5))
        b.box((fx, -0.165, 0.56), (0.036, 0.014, 0.020), "ty_emi_amber" if idx == 2 else "ty_emi_green", bucket="raw")

    # Hinged armored access cover swung cleanly open 148 degrees w/ Tier-3 flush compression latch & bolt plate!
    b.push_tr((-0.275, -0.18, 0.36), (0.0, 0.0, math.radians(-148.0)))
    b.chamfer_box((0.265, -0.018, 0.0), (0.53, 0.036, 0.62), cut=0.024, mat="ty_hull_slate", bucket="plate", axis="Y")
    t3.add_compression_latch_handle(
        b,
        center=(0.44, -0.022, 0.0),
        width=0.11,
        height=0.16,
        depth=0.024,
    )
    t3.add_recessed_hex_bolt_plate(
        b,
        center=(0.14, -0.036, -0.06),
        width=0.16,
        height=0.12,
        thick=0.010,
        cols=2,
        rows=1,
        bolt_r=0.006,
        rot=(math.pi * 0.5, 0.0, 0.0),
    )
    b.stencil_quad((0.265, -0.038, 0.14), 0.40, 0.125, region="high_voltage", facing="-Y")
    b.stencil_quad((0.265, -0.038, -0.20), 0.42, 0.068, region="hazard_chevrons", facing="-Y")
    b.pop_xform()

    # Twin Tier-3 heavy knuckle hinges on left jamb + braided internal jumper loom + top/bottom hex conduit glands!
    for hz in (0.16, 0.56):
        t3.add_hinge_knuckle_pin(
            b,
            center=(-0.280, -0.18, hz),
            length=0.14,
            leaf_w=0.048,
            leaf_t=0.010,
            knuckle_r=0.014,
            knuckles=3,
            open_angle_deg=-32.0,
        )
    t3.add_braided_hose_loom(
        b,
        p0=(-0.18, -0.14, 0.14),
        p1=(-0.08, -0.19, 0.08),
        p2=(+0.08, -0.19, 0.08),
        p3=(+0.18, -0.14, 0.14),
        radius=0.010,
        strands=2,
        segs=16,
        ring_segs=10,
        n_clamps=1,
    )
    for gx, gmat in ((-0.14, "ty_pipe_power_amber"), (0.0, "ty_pipe_power_amber"), (0.14, "ty_pipe_coolant_cyan")):
        b.cylinder((gx, -0.085, 0.72), 0.028, 0.10, gmat, segs=16, bucket="smooth")
        b.cylinder((gx, -0.085, 0.68), 0.036, 0.034, "ty_brass_fitting", segs=6, bucket="fine")
        b.cylinder((gx, -0.085, -0.01), 0.028, 0.08, gmat, segs=16, bucket="smooth")
        b.cylinder((gx, -0.085, 0.03), 0.034, 0.030, "ty_brass_fitting", segs=6, bucket="fine")


def build_ty_sys_cargo_mag_grid_2m(b: ShipKitBuilder) -> None:
    """22. Recessed floor magnetic cargo lock plate (2.0m x 2.0m) w/ Tier-3 D-rings, machined emitter flanges & rivets."""
    b.chamfer_box((0.0, 0.0, -0.075), (2.00, 2.00, 0.13), cut=0.05, mat="ty_floor_deck_tile", bucket="heavy")
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * 0.94, -0.004), (1.84, 0.10, 0.020), "ty_hull_gunmetal", bucket="mech")
        b.box((0.0, sy * 0.86, 0.002), (1.42, 0.024, 0.008), "ty_emi_green", bucket="raw")
        t3.add_rivet_seam_strip(
            b,
            p0=(-0.74, sy * 0.95, 0.005),
            p1=(+0.74, sy * 0.95, 0.005),
            width=0.038,
            thick=0.005,
            pitch=0.18,
            rivet_r=0.0045,
            up=(0.0, 0.0, 1.0),
        )
    for sx in (-1.0, 1.0):
        b.box((sx * 0.94, 0.0, -0.004), (0.10, 1.84, 0.020), "ty_hull_gunmetal", bucket="mech")
        b.box((sx * 0.86, 0.0, 0.002), (0.024, 1.42, 0.008), "ty_emi_green", bucket="raw")

    # 4 recessed electromagnetic mag-lock coil emitters w/ Tier-3 low-profile machined deck anchor collars!
    for cx in (-0.44, 0.44):
        for cy in (-0.44, 0.44):
            b.chamfer_box((cx, cy, -0.012), (0.72, 0.72, 0.028), cut=0.05, mat="ty_hull_slate", bucket="plate")
            t3.add_machined_anchor_flange(
                b,
                center=(cx, cy, -0.010),
                outer_r=0.25,
                inner_r=0.16,
                height=0.022,
                bolt_count=8,
                gusset_count=0,
            )
            b.torus((cx, cy, 0.004), 0.20, 0.016, "ty_copper_coil", major_segs=32, minor_segs=14)
            b.ring((cx, cy, 0.005), 0.14, 0.115, 0.008, "ty_emi_cyan", segs=22, bucket="raw")
            b.cylinder((cx, cy, 0.001), 0.095, 0.012, "ty_titanium_bare", segs=18, bucket="fine")

    # 4 Tier-3 flush cargo strap tie-down D-ring anchor pans at cardinal deck midpoints!
    for tx, ty in ((0.0, 0.62), (0.0, -0.62), (0.62, 0.0), (-0.62, 0.0)):
        t3.add_tie_down_d_ring_recess(
            b,
            center=(tx, ty, 0.0),
            size=0.18,
            depth=0.036,
            ring_r=0.048,
        )

    # 4 retractable corner cargo guide bollards w/ amber-yellow bumpers & lock status lights
    for sx in (-0.88, 0.88):
        for sy in (-0.88, 0.88):
            b.chamfer_box((sx, sy, 0.055), (0.16, 0.16, 0.11), cut=0.03, mat="ty_hull_gunmetal", bucket="mech")
            b.chamfer_box((sx, sy, 0.125), (0.12, 0.12, 0.045), cut=0.02, mat="ty_hazard_yellow", bucket="fine")
            b.box((sx, sy, 0.152), (0.055, 0.055, 0.012), "ty_emi_green", bucket="raw")
    b.stencil_quad((0.0, -0.78, 0.005), 0.56, 0.12, region="mag_lock", facing="+Z")


SYSTEMS_BUILDERS: dict[str, tuple[Callable[[ShipKitBuilder], None], dict]] = {
    "ty_sys_power_plant_bay": (build_ty_sys_power_plant_bay, {"category": "2_systems", "size_m": [1.12, 0.68, 1.88], "espace_bay": "PowerPlant"}),
    "ty_sys_shield_generator_bay": (build_ty_sys_shield_generator_bay, {"category": "2_systems", "size_m": [1.12, 0.68, 1.88], "espace_bay": "Shield"}),
    "ty_sys_cooler_unit_bay": (build_ty_sys_cooler_unit_bay, {"category": "2_systems", "size_m": [1.12, 0.68, 1.88], "espace_bay": "Cooler"}),
    "ty_sys_jump_drive_core": (build_ty_sys_jump_drive_core, {"category": "2_systems", "size_m": [1.30, 1.15, 1.98], "espace_bay": "JumpDrive"}),
    "ty_sys_avionics_blade_rack": (build_ty_sys_avionics_blade_rack, {"category": "2_systems", "size_m": [1.12, 0.68, 1.88], "espace_bay": "Avionics"}),
    "ty_sys_capacitor_bank_bay": (build_ty_sys_capacitor_bank_bay, {"category": "2_systems", "size_m": [1.12, 0.68, 1.88], "espace_bay": "Capacitor"}),
    "ty_sys_life_support_unit": (build_ty_sys_life_support_unit, {"category": "2_systems", "size_m": [1.12, 0.68, 1.88], "espace_bay": "LifeSupport"}),
    "ty_sys_engine_room_manifold": (build_ty_sys_engine_room_manifold, {"category": "2_systems", "size_m": [2.80, 1.85, 2.52], "espace_bay": "Engine"}),
    "ty_sys_conduit_power_run_2m": (build_ty_sys_conduit_power_run_2m, {"category": "2_systems", "size_m": [2.00, 0.20, 0.46], "conduit_kind": "Power"}),
    "ty_sys_conduit_coolant_run_2m": (build_ty_sys_conduit_coolant_run_2m, {"category": "2_systems", "size_m": [2.00, 0.24, 0.44], "conduit_kind": "Coolant"}),
    "ty_sys_conduit_junction_box": (build_ty_sys_conduit_junction_box, {"category": "2_systems", "size_m": [0.78, 0.28, 0.92], "conduit_kind": "Junction"}),
    "ty_sys_cargo_mag_grid_2m": (build_ty_sys_cargo_mag_grid_2m, {"category": "2_systems", "size_m": [2.00, 2.00, 0.15], "espace_bay": "CargoRack"}),
}
