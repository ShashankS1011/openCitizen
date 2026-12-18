"""Tessel Yards Group A — Interior Structural Shell (10 Star-Citizen AAA Tier-3 Nanite Modular Parts).

Canonical Metric Snap Grid:
  - Longitudinal pitch : 2.00 m along X (x in [-1.0, +1.0])
  - Corridor clear width: 2.40 m along Y (y in [-1.20, +1.20])
  - Wall datum face    : local Y = 0.00 facing -Y (structure extends into +Y to +0.36 m)
  - Deck walkable plane: Z = 0.00 m (sub-floor conduit trench extends cleanly down to Z = -0.24 m)
  - Deck clear height  : Z = 2.60 m (octagonal ceiling rib crown meets wall top seamlessly)

Tier-3 Nanite Engineering Guarantees:
  - Powered by `loc_kit/tier3_detail_lib.py` (`Tier3Adapter` -> `TESSEL_SHIP_PALETTE`)
  - 100% opaque Nanite-safe geometry (ZERO `ty_glass_clear` / `ty_canopy_glass` on Nanite parts)
  - Exact modular snap bounds, sockets, and corridor walk clearances preserved (`<= 3%` drift)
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
    """100% opaque Nanite-safe analog aerospace pressure dial (ZERO translucent glass!)."""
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


def _add_wall_ribs_and_frame(b: ShipKitBuilder, width: float = 2.0, height: float = 2.60) -> None:
    """Shared Tessel Yards sloped octagonal wall rib skeleton w/ Tier-3 rivet seams & structural rib collars."""
    hw = width * 0.5
    # Heavy structural rear pressure hull backing plate
    b.box((0.0, 0.30, height * 0.5), (width, 0.10, height), "ty_armor_carbon", bucket="heavy")
    # Sloped baseboard kickplate (canted outward toward corridor floor)
    kick_pts = [(0.02, 0.0), (0.34, 0.0), (0.34, 0.34), (0.10, 0.34)]
    b.extrude_poly(kick_pts, width, axis="X", center=(0.0, 0.0, 0.0), mat="ty_int_frame_dark", bucket="heavy")
    # Lower illuminated amber safety kick-strip
    b.box((0.0, 0.052, 0.085), (width - 0.16, 0.016, 0.024), "ty_emi_amber", bucket="raw")
    b.box((0.0, 0.068, 0.17), (width - 0.18, 0.018, 0.040), "ty_hull_accent_amber", bucket="fine")
    # Upper angled ceiling cornice haunch (connects cleanly to ceiling rib arch at Z = 2.08..2.60)
    haunch_pts = [(0.08, 2.12), (0.34, 2.12), (0.34, height), (0.00, height)]
    b.extrude_poly(haunch_pts, width, axis="X", center=(0.0, 0.0, 0.0), mat="ty_int_frame_dark", bucket="heavy")
    # Recessed warm-white architectural LED cove diffuser under upper valance
    b.box((0.0, 0.10, 2.10), (width - 0.24, 0.055, 0.028), "ty_emi_warm", bucket="raw")
    b.box((0.0, 0.06, 2.12), (width - 0.20, 0.036, 0.038), "ty_hull_gunmetal", bucket="mech")

    # Twin primary chamfered structural wall ribs at X = +/-0.92 m + Tier-3 vertical aerospace rivet seam strips!
    rib_prof = [
        (-0.02, 0.0), (0.32, 0.0), (0.32, height), (-0.02, height),
        (-0.04, 2.12), (0.04, 1.98), (0.04, 0.42), (-0.02, 0.30),
    ]
    for sx in (-1.0, 1.0):
        rx = sx * (hw - 0.075)
        b.extrude_poly(rib_prof, 0.15, axis="X", center=(rx, 0.0, 0.0), mat="ty_int_frame_dark", bucket="heavy")
        b.box((rx, 0.030, 1.20), (0.076, 0.024, 1.48), "ty_int_wall_mid", bucket="mech")
        t3.add_rivet_seam_strip(
            b,
            p0=(rx, 0.016, 0.48),
            p1=(rx, 0.016, 1.92),
            width=0.046,
            thick=0.008,
            pitch=0.16,
            rivet_r=0.005,
            up=(0.0, -1.0, 0.0),
        )
        # Compact bolted structural rib-base splice plate at kickplate transition
        t3.add_recessed_hex_bolt_plate(
            b,
            center=(rx, 0.018, 0.24),
            width=0.11,
            height=0.12,
            thick=0.012,
            cols=2,
            rows=1,
            bolt_r=0.0065,
            rot=(math.pi * 0.5, 0.0, 0.0),
        )


def build_ty_int_wall_ribbed_2m(b: ShipKitBuilder) -> None:
    """1. Sculpted sloped aerospace corridor wall panel w/ Tier-3 hinged hatch, louver vents, MFD & braided conduits."""
    _add_wall_ribs_and_frame(b, 2.0, 2.60)
    # Upper & lower chamfered light-composite wall cladding panels
    b.chamfer_box((0.0, 0.16, 1.72), (1.64, 0.12, 0.62), cut=0.035, mat="ty_int_wall_light", bucket="plate", axis="Y")
    b.chamfer_box((0.0, 0.18, 0.88), (1.64, 0.12, 0.98), cut=0.035, mat="ty_int_wall_light", bucket="plate", axis="Y")
    # Horizontal tactical slate accent band & burnt-amber manufacturer pinstripe
    b.box((0.0, 0.115, 1.39), (1.66, 0.042, 0.088), "ty_int_wall_mid", bucket="mech")
    b.box((0.0, 0.095, 1.39), (1.64, 0.014, 0.026), "ty_hull_accent_amber", bucket="fine")

    # Recessed central maintenance service hatch w/ Tier-3 knuckle hinges, flush compression latches & bolt plates!
    b.box((0.0, 0.16, 0.88), (1.06, 0.08, 0.72), "ty_armor_carbon", bucket="mech")
    b.chamfer_box((0.0, 0.118, 0.88), (0.98, 0.046, 0.64), cut=0.030, mat="ty_hull_slate", bucket="plate", axis="Y")
    # Twin Tier-3 heavy knuckle hinges along left hatch jamb
    for hz in (0.70, 1.06):
        t3.add_hinge_knuckle_pin(
            b,
            center=(-0.49, 0.105, hz),
            length=0.14,
            leaf_w=0.048,
            leaf_t=0.010,
            knuckle_r=0.012,
            knuckles=3,
        )
    # Dual Tier-3 flush compression paddle release latches on right/left hatch sides
    for sx in (-0.30, 0.32):
        t3.add_compression_latch_handle(
            b,
            center=(sx, 0.092, 0.88),
            width=0.13,
            height=0.17,
            depth=0.028,
        )
    # Crisp aerospace hatch stencil & micro telemetry LED strip
    b.stencil_quad((0.0, 0.092, 0.68), 0.46, 0.14, region="tessel_badge", facing="-Y")
    b.status_bar_leds((0.0, 0.094, 1.10), width=0.28, height=0.030, segments=6, lit_count=5, glow_mat="ty_emi_cyan")

    # Upper Tier-3 HVAC acoustic louver vent grilles flanking a Tier-3 recessed hooded diagnostic MFD!
    for sx in (-0.48, 0.48):
        t3.add_angled_louver_vent_grille(
            b,
            center=(sx, 0.102, 1.74),
            width=0.54,
            height=0.32,
            depth=0.055,
            blade_count=7,
            angle_deg=32.0,
        )
    t3.add_recessed_mfd_bezel_screen(
        b,
        center=(0.0, 0.100, 1.74),
        width=0.30,
        height=0.28,
        depth=0.048,
        tile="conduit_grid",
        hood_depth=0.026,
    )

    # Brushed-titanium zero-G corridor safety grab rail along mid-height
    b.grab_handle((-0.56, 0.092, 1.24), length=0.42, standoff=0.068, radius=0.014, mat="ty_titanium_bare", rot=(-math.pi * 0.5, 0.0, 0.0))
    b.grab_handle((+0.56, 0.092, 1.24), length=0.42, standoff=0.068, radius=0.014, mat="ty_titanium_bare", rot=(-math.pi * 0.5, 0.0, 0.0))

    # Upper exposed conduit run + Tier-3 braided cable loom & cable-gland tap tucked cleanly inside wall top recess
    b.tube((-0.98, 0.18, 2.26), (0.98, 0.18, 2.26), 0.028, "ty_pipe_power_amber", segs=16)
    b.tube((-0.98, 0.24, 2.34), (0.98, 0.24, 2.34), 0.024, "ty_pipe_coolant_cyan", segs=16)
    t3.add_braided_hose_loom(
        b,
        p0=(-0.92, 0.16, 2.40),
        p1=(-0.30, 0.18, 2.43),
        p2=(+0.30, 0.18, 2.39),
        p3=(+0.92, 0.16, 2.40),
        radius=0.015,
        strands=2,
        segs=20,
        ring_segs=10,
        n_clamps=3,
    )
    b.add_socket("wall_left", (-1.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    b.add_socket("wall_right", (1.0, 0.0, 0.0), (1.0, 0.0, 0.0))


def build_ty_int_wall_window_2m(b: ShipKitBuilder) -> None:
    """2. Layered chamfered armored shuttered viewport wall (100% opaque Nanite-safe, ZERO translucent glass!)."""
    height = 2.60
    # Lower and upper wall plinths
    b.box((0.0, 0.22, 0.44), (2.0, 0.26, 0.88), "ty_int_wall_light", bucket="plate")
    b.box((0.0, 0.24, 2.30), (2.0, 0.24, 0.60), "ty_int_frame_dark", bucket="heavy")
    # Sloped kickplate & amber cove trim matching ty_int_wall_ribbed_2m
    kick_pts = [(0.02, 0.0), (0.34, 0.0), (0.34, 0.34), (0.10, 0.34)]
    b.extrude_poly(kick_pts, 2.0, axis="X", center=(0.0, 0.0, 0.0), mat="ty_int_frame_dark", bucket="heavy")
    b.box((0.0, 0.052, 0.085), (1.84, 0.016, 0.024), "ty_emi_amber", bucket="raw")
    b.box((0.0, 0.10, 2.10), (1.76, 0.055, 0.028), "ty_emi_warm", bucket="raw")

    # Twin side structural pressure ribs w/ Tier-3 vertical rivet seam strips
    rib_prof = [(-0.02, 0.0), (0.36, 0.0), (0.36, height), (-0.02, height), (-0.04, 2.12), (0.04, 1.98), (0.04, 0.42), (-0.02, 0.30)]
    for sx in (-1.0, 1.0):
        rx = sx * 0.91
        b.extrude_poly(rib_prof, 0.18, axis="X", center=(rx, 0.0, 0.0), mat="ty_int_frame_dark", bucket="heavy")
        b.box((rx, 0.028, 1.24), (0.08, 0.024, 1.44), "ty_int_wall_mid", bucket="mech")
        t3.add_rivet_seam_strip(
            b,
            p0=(rx, 0.014, 0.46),
            p1=(rx, 0.014, 1.92),
            width=0.046,
            thick=0.008,
            pitch=0.16,
            rivet_r=0.005,
            up=(0.0, -1.0, 0.0),
        )

    # True hollow chamfered octagonal armored viewport frame (center Z = 1.44)
    ow, oh, oc = 0.82, 0.56, 0.16
    iw, ih, ic = 0.68, 0.43, 0.12
    outer = [(-ow + oc, -oh), (ow - oc, -oh), (ow, -oh + oc), (ow, oh - oc),
             (ow - oc, oh), (-ow + oc, oh), (-ow, oh - oc), (-ow, -oh + oc)]
    inner = [(-iw + ic, -ih), (iw - ic, -ih), (iw, -ih + ic), (iw, ih - ic),
             (iw - ic, ih), (-iw + ic, ih), (-iw, ih - ic), (-iw, -ih + ic)]
    b.hollow_frame_extrude(outer, inner, 0.34, axis="Y", center=(0.0, 0.21, 1.44), mat="ty_hull_gunmetal", bucket="heavy")
    # Inner chamfered titanium pressure bezel + neoprene pressure seal ring
    inner2 = [(x * 0.93, z * 0.91) for x, z in inner]
    b.hollow_frame_extrude(inner, inner2, 0.26, axis="Y", center=(0.0, 0.20, 1.44), mat="ty_titanium_bare", bucket="mech")
    # 100% OPAQUE NANITE-SAFE ARMORED BLAST-SHUTTER VIEWPORT CAVITY (ZERO translucent glass!)
    b.extrude_poly(inner2, 0.036, axis="Y", center=(0.0, 0.29, 1.44), mat="ty_armor_carbon", bucket="mech")
    # Horizontal ribbed armored blast shutter louvers recessed inside viewport aperture
    t3.add_angled_louver_vent_grille(
        b,
        center=(0.0, 0.245, 1.44),
        width=1.18,
        height=0.68,
        depth=0.062,
        blade_count=9,
        angle_deg=24.0,
    )
    # Twin chamfered structural vertical mullion armor ribs + subtle cyan interior optical horizon indicator bar
    for mx in (-0.26, 0.26):
        b.chamfer_box((mx, 0.195, 1.44), (0.044, 0.13, 0.82), cut=0.008, mat="ty_hull_gunmetal", bucket="mech")
        b.box((mx, 0.132, 1.44), (0.012, 0.010, 0.72), "ty_titanium_bare", bucket="fine")
    b.box((0.0, 0.165, 1.81), (1.02, 0.014, 0.014), "ty_emi_cyan", bucket="raw")
    # External recessed armored blast-shutter tracks along upper/lower exterior window edge
    for sx_bar in (-0.46, 0.0, 0.46):
        b.chamfer_box((sx_bar, 0.355, 1.82), (0.40, 0.036, 0.042), cut=0.006, mat="ty_hull_slate", bucket="fine")
        b.chamfer_box((sx_bar, 0.355, 1.06), (0.40, 0.036, 0.042), cut=0.006, mat="ty_hull_slate", bucket="fine")
    # Recessed hex bolt anchor plates flanking viewport collar
    for fx in (-0.54, 0.54):
        t3.add_recessed_hex_bolt_plate(
            b,
            center=(fx, 0.044, 1.94),
            width=0.20,
            height=0.08,
            thick=0.012,
            cols=2,
            rows=1,
            bolt_r=0.008,
            rot=(math.pi * 0.5, 0.0, 0.0),
        )

    # Brushed titanium leaning safety bar below viewport + opaque pressure gauge, shutter override latch & conduit loom
    b.grab_handle((0.0, 0.088, 0.82), length=1.24, standoff=0.085, radius=0.016, mat="ty_titanium_bare", rot=(-math.pi * 0.5, 0.0, 0.0))
    _opaque_pressure_gauge(b, (0.62, 0.085, 0.58), radius=0.054, glow_mat="ty_emi_cyan", rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_compression_latch_handle(
        b,
        center=(-0.62, 0.082, 0.56),
        width=0.14,
        height=0.18,
        depth=0.032,
    )
    t3.add_braided_hose_loom(
        b,
        p0=(-0.88, 0.16, 2.34),
        p1=(-0.28, 0.18, 2.38),
        p2=(+0.28, 0.18, 2.32),
        p3=(+0.88, 0.16, 2.34),
        radius=0.015,
        strands=2,
        segs=18,
        ring_segs=10,
        n_clamps=2,
    )
    b.stencil_quad((-0.14, 0.088, 0.56), 0.56, 0.16, region="tessel_stripe", facing="-Y")


def build_ty_int_bulkhead_door_frame_2m(b: ShipKitBuilder) -> None:
    """3. Chamfered octagonal pressure bulkhead arch w/ Tier-3 sliding track, keypads, override wheel & rivet seams."""
    # Bulkhead spans across corridor along Y (Y in [-1.42, +1.42]), doorway runs through X!
    outer = [(-1.42, 0.0), (1.42, 0.0), (1.42, 2.08), (0.92, 2.66), (-0.92, 2.66), (-1.42, 2.08)]
    inner = [(-0.70, 0.04), (0.70, 0.04), (0.70, 1.72), (0.42, 2.12), (-0.42, 2.12), (-0.70, 1.72)]
    b.hollow_frame_extrude(outer, inner, 0.44, axis="X", center=(0.0, 0.0, 0.0), mat="ty_int_frame_dark", bucket="heavy")

    # Sculpted chamfered titanium inner door-jamb seal collar + rubber pressure gasket
    jamb_out = [(-0.78, 0.04), (0.78, 0.04), (0.78, 1.76), (0.46, 2.20), (-0.46, 2.20), (-0.78, 1.76)]
    b.hollow_frame_extrude(jamb_out, inner, 0.48, axis="X", center=(0.0, 0.0, 0.0), mat="ty_hull_gunmetal", bucket="mech")

    # Heavy threshold sill + Tier-3 overhead sliding door roller track & brush seal running along Y!
    b.box((0.0, 0.0, 0.022), (0.50, 1.48, 0.044), "ty_hull_gunmetal", bucket="mech")
    b.stencil_quad((0.0, 0.0, 0.046), 1.34, 0.14, region="hazard_chevrons", facing="+Z", yaw_z=math.pi * 0.5)
    t3.add_sliding_door_track_and_seal(
        b,
        center=(0.0, 0.0, 2.16),
        length=1.46,
        track_w=0.16,
        track_h=0.075,
        is_overhead=True,
        rot=(0.0, 0.0, math.pi * 0.5),
    )

    # Twin partially retracted armored pocket blast door leaves (protruding 0.22 m into opening for instant readability!)
    for sy in (-1.0, 1.0):
        leaf_y = sy * 0.72
        b.chamfer_box((0.0, leaf_y, 1.06), (0.12, 0.44, 2.02), cut=0.012, mat="ty_hull_slate", bucket="plate")
        b.chamfer_box((0.0, leaf_y - sy * 0.14, 1.06), (0.145, 0.14, 1.96), cut=0.010, mat="ty_hull_gunmetal", bucket="mech")
        for dz in (0.48, 1.06, 1.62):
            b.cylinder((0.0, leaf_y - sy * 0.22, dz), 0.026, 0.08, "ty_chrome_rod", segs=14, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        for sx in (-1.0, 1.0):
            b.box((sx * 0.064, leaf_y, 1.12), (0.010, 0.36, 0.09), "ty_hull_accent_amber", bucket="fine")
            b.box((sx * 0.066, leaf_y - sy * 0.19, 1.06), (0.010, 0.018, 1.80), "ty_emi_cyan", bucket="raw")

    # Both faces (fore & aft): Tier-3 keypad lock console, hooded MFD, rotary equalization valve, rivet seams & bolt plates!
    for sx in (-1.0, 1.0):
        face_str = "+X" if sx > 0 else "-X"
        # Overhead armored header sign & glowing status beacon bar
        b.chamfer_box((sx * 0.24, 0.0, 2.38), (0.055, 1.16, 0.24), cut=0.012, mat="ty_hull_gunmetal", bucket="mech")
        b.stencil_quad((sx * 0.272, 0.0, 2.38), 0.88, 0.18, region="airlock_sign", facing=face_str)
        b.box((sx * 0.26, 0.0, 2.22), (0.036, 0.46, 0.034), "ty_emi_green", bucket="raw")
        # Flanking side accent panels + vertical Tier-3 rivet seam strips + corner bolt plates
        for sy in (-1.0, 1.0):
            b.chamfer_box((sx * 0.23, sy * 1.04, 1.15), (0.05, 0.46, 1.56), cut=0.015, mat="ty_int_wall_light", bucket="plate", axis="X")
            b.box((sx * 0.26, sy * 1.04, 1.40), (0.02, 0.40, 0.07), "ty_hull_accent_amber", bucket="fine")
            t3.add_rivet_seam_strip(
                b,
                p0=(sx * 0.254, sy * 0.84, 0.32),
                p1=(sx * 0.254, sy * 0.84, 1.92),
                width=0.038,
                thick=0.008,
                pitch=0.18,
                rivet_r=0.005,
                up=(sx, 0.0, 0.0),
            )
            t3.add_recessed_hex_bolt_plate(
                b,
                center=(sx * 0.252, sy * 1.04, 0.56),
                width=0.18,
                height=0.22,
                thick=0.014,
                cols=2,
                rows=1,
                bolt_r=0.008,
                rot=(0.0, sx * math.pi * 0.5, 0.0),
            )
        # Interactive Tier-3 biometric keypad & hooded pressure MFD on right jamb
        ky = 1.02 * sx
        t3.add_recessed_mfd_bezel_screen(
            b,
            center=(sx * 0.268, ky, 1.48),
            width=0.24,
            height=0.18,
            depth=0.044,
            tile="airlock_cycle",
            hood_depth=0.022,
            rot=(0.0, 0.0, sx * math.pi * 0.5),
        )
        t3.add_keypad_access_terminal(
            b,
            center=(sx * 0.266, ky, 1.14),
            width=0.16,
            height=0.24,
            depth=0.038,
            rot=(0.0, 0.0, sx * math.pi * 0.5),
        )
        # Manual emergency door equalization wheel & compression override latch on opposite jamb
        t3.add_rotary_handwheel_valve(
            b,
            center=(sx * 0.255, -ky, 1.18),
            radius=0.095,
            spokes=4,
            stem_h=0.068,
            rot=(0.0, sx * math.pi * 0.5, 0.0),
        )
        t3.add_compression_latch_handle(
            b,
            center=(sx * 0.264, -ky, 1.50),
            width=0.14,
            height=0.18,
            depth=0.032,
            rot=(0.0, 0.0, sx * math.pi * 0.5),
        )


def build_ty_int_floor_grate_conduit_2m(b: ShipKitBuilder) -> None:
    """4. Perforated metal deck grate revealing Tier-3 flanged conduits, braided looms & flush D-rings (deck Z=0.0)."""
    # Structural sub-floor trough hull pan (Z = -0.24..-0.20) + longitudinal side box beams
    b.box((0.0, 0.0, -0.22), (2.0, 2.40, 0.04), "ty_armor_carbon", bucket="heavy")
    for sy in (-1.0, 1.0):
        # Solid flanking walkway deck slabs (top flush at Z=0.0)
        b.box((0.0, sy * 0.89, -0.10), (2.0, 0.62, 0.20), "ty_floor_deck_tile", bucket="plate")
        b.box((0.0, sy * 0.58, -0.025), (2.0, 0.06, 0.052), "ty_hull_gunmetal", bucket="mech")
        b.box((0.0, sy * 0.63, -0.002), (1.96, 0.032, 0.008), "ty_hull_accent_amber", bucket="fine")
        b.box((0.0, sy * 0.545, -0.055), (1.92, 0.014, 0.016), "ty_emi_cyan" if sy > 0 else "ty_emi_amber", bucket="raw")
        # Tier-3 recessed deck cargo tie-down D-ring anchor pans flush at Z = 0.00!
        for tx in (-0.62, 0.62):
            t3.add_tie_down_d_ring_recess(
                b,
                center=(tx, sy * 0.90, -0.014),
                size=0.20,
                depth=0.036,
                ring_r=0.052,
            )
        # Aerospace rivet seam strip along outer walkway deck joint
        t3.add_rivet_seam_strip(
            b,
            p0=(-0.96, sy * 1.12, -0.004),
            p1=(+0.96, sy * 1.12, -0.004),
            width=0.044,
            thick=0.006,
            pitch=0.18,
            rivet_r=0.0045,
            up=(0.0, 0.0, 1.0),
        )

    # Transverse structural sub-floor joists inside trench
    for jx in (-0.88, -0.30, 0.30, 0.88):
        b.box((jx, 0.0, -0.18), (0.065, 1.12, 0.055), "ty_int_frame_dark", bucket="mech")

    # LIVE PHYSICALIZED SUB-FLOOR POWER & COOLANT CONDUIT TRUNKS (clearly visible through grate!)
    for py in (-0.36, -0.22):
        b.tube((-1.0, py, -0.105), (1.0, py, -0.105), 0.044, "ty_pipe_power_amber", segs=18)
        for cx in (-0.70, 0.0, 0.70):
            b.cylinder((cx, py, -0.105), 0.054, 0.06, "ty_hull_gunmetal", segs=16, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((cx, py, -0.105), 0.056, 0.018, "ty_emi_amber", segs=16, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    for cy in (0.22, 0.36):
        b.tube((-1.0, cy, -0.105), (1.0, cy, -0.105), 0.042, "ty_pipe_coolant_cyan", segs=18)
        for cx in (-0.70, 0.0, 0.70):
            b.cylinder((cx, cy, -0.105), 0.052, 0.06, "ty_titanium_bare", segs=16, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
            b.cylinder((cx, cy, -0.105), 0.054, 0.018, "ty_emi_cyan", segs=16, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    # Central Red Fuel Feed + Tier-3 Multi-Strand Braided Data/Hydraulic Hose Loom inside trench
    b.tube((-1.0, 0.0, -0.125), (1.0, 0.0, -0.125), 0.032, "ty_pipe_fuel_red", segs=16)
    t3.add_braided_hose_loom(
        b,
        p0=(-0.94, -0.09, -0.14),
        p1=(-0.34, -0.11, -0.13),
        p2=(+0.34, -0.07, -0.15),
        p3=(+0.94, -0.09, -0.14),
        radius=0.016,
        strands=2,
        segs=20,
        ring_segs=10,
        n_clamps=3,
    )
    t3.add_braided_hose_loom(
        b,
        p0=(-0.94, +0.09, -0.14),
        p1=(-0.34, +0.07, -0.15),
        p2=(+0.34, +0.11, -0.13),
        p3=(+0.94, +0.09, -0.14),
        radius=0.016,
        strands=2,
        segs=20,
        ring_segs=10,
        n_clamps=3,
    )

    # Twin Tier-3 3D open-bar grated conduit trench frames flush at Z = 0.00!
    for gx in (-0.495, 0.495):
        t3.add_grated_trench_frame(
            b,
            center=(gx, 0.0, -0.024),
            length=0.96,
            width=1.08,
            depth=0.048,
            bar_pitch=0.072,
        )


def build_ty_int_floor_corridor_solid_2m(b: ShipKitBuilder) -> None:
    """5. Chamfered anti-slip aerospace solid deck tile w/ Tier-3 recessed D-rings, inspection plate & micro drainage grates."""
    b.box((0.0, 0.0, -0.085), (2.0, 2.40, 0.11), "ty_armor_carbon", bucket="heavy")
    # 6 modular chamfered anti-slip composite deck panels with crisp shadow joints
    for ix, tx in enumerate((-0.66, 0.0, 0.66)):
        for iy, ty in enumerate((-0.60, 0.60)):
            b.chamfer_box((tx, ty, -0.018), (0.635, 1.15, 0.036), cut=0.028, mat="ty_floor_deck_tile", bucket="plate")
            if ix == 1:
                for rx in (-0.22, -0.11, 0.0, 0.11, 0.22):
                    b.box((tx + rx, ty, 0.001), (0.022, 0.92, 0.004), "ty_hull_gunmetal", bucket="fine")
    # Recessed floor inspection hatch at center w/ Tier-3 countersunk hex bolt plate (flush Z <= 0.006!)
    b.chamfer_box((0.0, 0.0, -0.010), (0.58, 0.64, 0.024), cut=0.035, mat="ty_hull_slate", bucket="mech")
    t3.add_recessed_hex_bolt_plate(
        b,
        center=(0.0, 0.0, -0.008),
        width=0.46,
        height=0.50,
        thick=0.012,
        cols=3,
        rows=3,
        bolt_r=0.009,
    )
    # 4 Tier-3 recessed stainless cargo tie-down pans w/ hinged D-rings (flush Z <= 0.010!)
    for tx in (-0.72, 0.72):
        for ty in (-0.84, 0.84):
            t3.add_tie_down_d_ring_recess(
                b,
                center=(tx, ty, -0.014),
                size=0.20,
                depth=0.036,
                ring_r=0.052,
            )
    # Transverse aerospace rivet deck splice strips along panel joints + amber safety borders
    for sx in (-0.33, 0.33):
        t3.add_rivet_seam_strip(
            b,
            p0=(sx, -1.04, -0.004),
            p1=(sx, +1.04, -0.004),
            width=0.042,
            thick=0.006,
            pitch=0.18,
            rivet_r=0.0045,
            up=(0.0, 0.0, 1.0),
        )
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * 1.14, -0.004), (1.98, 0.085, 0.012), "ty_hull_gunmetal", bucket="fine")
        b.box((0.0, sy * 1.06, 0.001), (1.94, 0.036, 0.005), "ty_hull_accent_amber", bucket="fine")
        b.box((0.0, sy * 1.175, 0.002), (1.60, 0.014, 0.006), "ty_emi_warm", bucket="raw")


def build_ty_int_ceiling_rib_duct_2m(b: ShipKitBuilder) -> None:
    """6. Sculpted curved pressure ribs, recessed light diffusers, Tier-3 braided overhead looms, vents & gussets."""
    # Upper pressure-hull outer shell cap (Z = 2.66..2.76)
    shell_pts = [(-1.42, 2.08), (-1.42, 2.22), (-0.86, 2.76), (0.86, 2.76), (1.42, 2.22), (1.42, 2.08),
                 (1.20, 2.08), (0.76, 2.64), (-0.76, 2.64), (-1.20, 2.08)]
    b.extrude_poly(shell_pts, 2.0, axis="X", center=(0.0, 0.0, 0.0), mat="ty_armor_carbon", bucket="heavy")

    # Twin sculpted chamfered octagonal ceiling pressure ribs at X = +/-0.92 (aligns 1:1 with wall ribs!)
    rib_pts = [(-1.38, 2.06), (-1.38, 2.20), (-0.84, 2.72), (0.84, 2.72), (1.38, 2.20), (1.38, 2.06),
               (1.16, 2.06), (0.72, 2.52), (-0.72, 2.52), (-1.16, 2.06)]
    for sx in (-1.0, 1.0):
        b.extrude_poly(rib_pts, 0.16, axis="X", center=(sx * 0.92, 0.0, 0.0), mat="ty_int_frame_dark", bucket="heavy")
        # Tier-3 recessed structural splice bolt plates on primary rib crown
        t3.add_recessed_hex_bolt_plate(
            b,
            center=(sx * 0.92, 0.0, 2.52),
            width=0.12,
            height=0.34,
            thick=0.012,
            cols=1,
            rows=3,
            bolt_r=0.007,
            rot=(math.pi, 0.0, 0.0),
        )
    b.extrude_poly(rib_pts, 0.09, axis="X", center=(0.0, 0.0, 0.0), mat="ty_hull_gunmetal", bucket="mech")

    # Twin recessed linear warm-white architectural ceiling light diffusers w/ louver baffles (flanking center duct)
    for sy in (-1.0, 1.0):
        ly = sy * 0.74
        rot_tilt = sy * 0.34
        b.push_tr((0.0, ly, 2.46), (rot_tilt, 0.0, 0.0))
        b.chamfer_box((0.0, 0.0, 0.045), (1.68, 0.30, 0.06), cut=0.010, mat="ty_hull_gunmetal", bucket="mech")
        b.box((0.0, 0.0, 0.015), (1.58, 0.18, 0.022), "ty_emi_warm", bucket="raw")
        for lx in (-0.68, -0.45, -0.22, 0.0, 0.22, 0.45, 0.68):
            b.box((lx, 0.0, 0.002), (0.014, 0.22, 0.032), "ty_int_frame_dark", bucket="fine")
        b.pop_xform()
        # Haunch structural knee gussets linking ceiling rib to upper wall cornice
        for sx in (-0.82, 0.82):
            t3.add_gusset_bracket_rib(
                b,
                center=(sx, sy * 1.18, 2.16),
                length=0.18,
                height=0.18,
                thick=0.020,
                flange_w=0.056,
                lightening_holes=1,
                rot=(0.0, 0.0, math.pi * 0.5 if sy < 0 else -math.pi * 0.5),
            )

    # Exposed central overhead air/coolant ducting + Tier-3 braided power/data cable looms inside ceiling spine
    b.tube((-1.0, -0.24, 2.57), (1.0, -0.24, 2.57), 0.068, "ty_titanium_bare", segs=18)
    b.tube((-1.0, +0.24, 2.57), (1.0, +0.24, 2.57), 0.068, "ty_pipe_coolant_cyan", segs=18)
    b.tube((-1.0, 0.0, 2.59), (1.0, 0.0, 2.59), 0.040, "ty_pipe_power_amber", segs=16)
    for cx in (-0.60, 0.0, 0.60):
        for py in (-0.24, 0.24):
            b.cylinder((cx, py, 2.57), 0.078, 0.042, "ty_hull_gunmetal", segs=18, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    for sy in (-0.12, 0.12):
        t3.add_braided_hose_loom(
            b,
            p0=(-0.94, sy, 2.55),
            p1=(-0.34, sy * 1.25, 2.53),
            p2=(+0.34, sy * 0.85, 2.56),
            p3=(+0.94, sy, 2.55),
            radius=0.015,
            strands=2,
            segs=20,
            ring_segs=10,
            n_clamps=3,
        )
    # Twin Tier-3 ceiling spine HVAC intake louver grilles + overhead junction tap box
    for gx in (-0.46, 0.46):
        t3.add_angled_louver_vent_grille(
            b,
            center=(gx, 0.0, 2.47),
            width=0.76,
            height=0.58,
            depth=0.036,
            blade_count=7,
            angle_deg=26.0,
            rot=(math.pi * 0.5, 0.0, 0.0),
        )
    t3.add_cable_gland_junction_box(
        b,
        center=(0.0, 0.0, 2.52),
        width=0.22,
        height=0.18,
        depth=0.075,
        glands_bottom=2,
        glands_side=1,
        rot=(math.pi * 0.5, 0.0, 0.0),
    )

    # Twin ceiling fire-suppression sprinkler cages + overhead zero-G grab bars
    for nx in (-0.46, 0.46):
        b.cylinder((nx, 0.0, 2.44), 0.042, 0.035, "ty_hull_accent_crimson", segs=16, bucket="fine")
        b.ring((nx, 0.0, 2.42), 0.046, 0.034, 0.012, "ty_titanium_bare", segs=16, bucket="fine")
        b.cylinder((nx, 0.0, 2.41), 0.018, 0.030, "ty_brass_fitting", segs=12, bucket="fine")
    for sy in (-1.0, 1.0):
        b.grab_handle((0.0, sy * 0.42, 2.46), length=0.72, standoff=0.075, radius=0.013, mat="ty_hazard_yellow", rot=(math.pi, 0.0, 0.0))


def build_ty_int_stairs_deck_flight_3m(b: ShipKitBuilder) -> None:
    """7. Compact angled starship deck staircase (3.0m run, 2.6m rise) w/ Tier-3 riveted stringers, gussets & braided cable run."""
    run, rise, width = 3.00, 2.60, 1.32
    x0, x1 = -run * 0.5, +run * 0.5
    z0, z1 = 0.0, rise
    n_steps = 11

    # Twin heavy inclined steel I-beam / boxed stringers with structural side webs & Tier-3 rivet seam strips!
    for sy in (-1.0, 1.0):
        ly = sy * (width * 0.5 - 0.055)
        b.beam((x0, ly, z0 + 0.12), (x1, ly, z1 - 0.06), 0.085, 0.28, "ty_int_frame_dark", bucket="heavy")
        b.beam((x0 + 0.08, ly + sy * 0.046, z0 + 0.16), (x1 - 0.08, ly + sy * 0.046, z1 - 0.02), 0.016, 0.12, "ty_hull_slate", bucket="mech")
        b.beam((x0 + 0.12, ly + sy * 0.054, z0 + 0.18), (x1 - 0.12, ly + sy * 0.054, z1), 0.008, 0.028, "ty_hull_accent_amber", bucket="fine")
        # Aerospace rivet seam strip running up inner stringer web (keeps exact 1.37 m outer Y width!)
        t3.add_rivet_seam_strip(
            b,
            p0=(x0 + 0.22, ly - sy * 0.044, z0 + 0.24),
            p1=(x1 - 0.22, ly - sy * 0.044, z1 - 0.12),
            width=0.046,
            thick=0.008,
            pitch=0.22,
            rivet_r=0.005,
            up=(0.0, -sy, 0.0),
        )
        # Bolted base & top landing anchor shoes w/ Tier-3 recessed hex bolt plates & knee gussets
        b.chamfer_box((x0 + 0.08, ly, 0.025), (0.28, 0.16, 0.05), cut=0.012, mat="ty_hull_gunmetal", bucket="mech")
        t3.add_recessed_hex_bolt_plate(
            b,
            center=(x0 + 0.08, ly, 0.048),
            width=0.22,
            height=0.13,
            thick=0.012,
            cols=2,
            rows=2,
            bolt_r=0.007,
        )
        b.chamfer_box((x1 - 0.06, ly, z1 - 0.05), (0.24, 0.16, 0.10), cut=0.012, mat="ty_hull_gunmetal", bucket="mech")
        # Vertical handrail stanchions + bolted base collars + twin angled brushed-titanium handrails
        for i in range(5):
            t = i / 4.0
            px = x0 + 0.14 + t * (run - 0.28)
            pz = z0 + 0.18 + t * (rise - 0.18)
            b.chamfer_box((px, ly, pz + 0.48), (0.046, 0.046, 0.96), cut=0.008, mat="ty_hull_gunmetal", bucket="mech")
            b.chamfer_box((px, ly, pz + 0.04), (0.09, 0.09, 0.06), cut=0.010, mat="ty_titanium_bare", bucket="fine")
            b.cylinder((px, ly, pz + 0.96), 0.028, 0.028, "ty_hull_accent_amber", segs=12, bucket="fine")
        b.tube((x0 + 0.10, ly, z0 + 1.12), (x1 - 0.10, ly, z1 + 0.96), 0.022, "ty_titanium_bare", segs=18)
        b.tube((x0 + 0.10, ly, z0 + 0.72), (x1 - 0.10, ly, z1 + 0.56), 0.013, "ty_hull_gunmetal", segs=14)
        b.tube((x0 + 0.10, ly, z0 + 0.48), (x1 - 0.10, ly, z1 + 0.32), 0.011, "ty_hull_accent_amber", segs=12)

    # 11 perforated anti-slip metal stair treads with illuminated amber step-nose strips
    tread_w = width - 0.18
    tread_d = (run / n_steps) * 1.06
    for i in range(n_steps):
        t = (i + 0.5) / n_steps
        sx = x0 + t * run
        sz = (i + 1) * (rise / n_steps) - 0.025
        b.perforated_grate((sx, 0.0, sz), sx=tread_d, sy=tread_w, thick=0.036, cell_x=0.075, cell_y=0.11, bar_t=0.012,
                           mat="ty_floor_grate", frame_mat="ty_hull_gunmetal")
        b.box((sx - tread_d * 0.48, 0.0, sz + 0.008), (0.030, tread_w, 0.028), "ty_titanium_bare", bucket="fine")
        b.box((sx - tread_d * 0.50, 0.0, sz + 0.010), (0.008, tread_w - 0.08, 0.012), "ty_emi_amber", bucket="raw")

    # Under-stair structural cross-bracing struts, gussets & braided lighting power loom
    for t in (0.28, 0.68):
        bx = x0 + t * run
        bz = t * rise - 0.06
        b.tube((bx, -0.56, bz), (bx, 0.56, bz), 0.024, "ty_int_frame_dark", segs=14)
        for sy in (-1.0, 1.0):
            t3.add_gusset_bracket_rib(
                b,
                center=(bx, sy * 0.52, bz - 0.04),
                length=0.16,
                height=0.16,
                thick=0.016,
                flange_w=0.048,
                lightening_holes=1,
                rot=(0.0, 0.0, math.pi * 0.5 if sy < 0 else -math.pi * 0.5),
            )
    t3.add_braided_hose_loom(
        b,
        p0=(x0 + 0.24, 0.0, 0.14),
        p1=(-0.35, 0.08, 0.88),
        p2=(+0.45, -0.06, 1.62),
        p3=(x1 - 0.24, 0.0, rise - 0.16),
        radius=0.015,
        strands=2,
        segs=22,
        ring_segs=10,
        n_clamps=3,
    )


def build_ty_int_railing_safety_2m(b: ShipKitBuilder) -> None:
    """8. Sleek canted starship mezzanine guardrail w/ Tier-3 machined anchor flanges, gussets & riveted toe-guard."""
    # 3 canted chamfered stanchion posts with Tier-3 machined deck anchor flanges & knee gussets
    for px in (-0.90, 0.0, 0.90):
        t3.add_machined_anchor_flange(
            b,
            center=(px, 0.0, 0.0),
            outer_r=0.078,
            inner_r=0.036,
            height=0.042,
            bolt_count=6,
            gusset_count=2,
        )
        post_pts = [(-0.04, 0.04), (0.04, 0.04), (0.06, 0.55), (0.02, 1.02), (-0.04, 1.02), (-0.01, 0.55)]
        b.extrude_poly(post_pts, 0.048, axis="X", center=(px, 0.0, 0.0), mat="ty_int_frame_dark", bucket="mech")
        b.box((px, -0.028, 0.54), (0.024, 0.016, 0.36), "ty_hull_accent_amber", bucket="fine")
        # Mid-rail tension clamping collars on every stanchion
        for rz in (0.44, 0.68):
            b.cylinder((px, 0.02, rz), 0.020, 0.064, "ty_titanium_bare", segs=12, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # Lower perforated toe-guard kickplate w/ amber caution stripe & Tier-3 rivet seam strip
    b.box((0.0, 0.0, 0.13), (1.96, 0.024, 0.16), "ty_hull_slate", bucket="plate")
    b.stencil_quad((0.0, -0.015, 0.13), 1.84, 0.065, region="hazard_chevrons", facing="-Y")
    t3.add_rivet_seam_strip(
        b,
        p0=(-0.92, -0.014, 0.195),
        p1=(+0.92, -0.014, 0.195),
        width=0.026,
        thick=0.006,
        pitch=0.16,
        rivet_r=0.004,
        up=(0.0, -1.0, 0.0),
    )
    # Mid twin horizontal brushed tension rails w/ hex turnbuckle collars
    b.tube((-0.98, 0.02, 0.44), (0.98, 0.02, 0.44), 0.012, "ty_titanium_bare", segs=14)
    b.tube((-0.98, 0.02, 0.68), (0.98, 0.02, 0.68), 0.014, "ty_hull_gunmetal", segs=14)
    for sx in (-0.45, 0.45):
        b.cylinder((sx, 0.02, 0.44), 0.017, 0.065, "ty_brass_fitting", segs=6, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((sx, 0.02, 0.68), 0.019, 0.065, "ty_brass_fitting", segs=6, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    # Ergonomic top rounded titanium handrail + end-cap collars + subtle under-rail warm LED
    b.tube((-1.0, -0.01, 1.03), (1.0, -0.01, 1.03), 0.026, "ty_titanium_bare", segs=18)
    for sx in (-1.0, 1.0):
        b.cylinder((sx * 0.99, -0.01, 1.03), 0.030, 0.028, "ty_hull_accent_amber", segs=16, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    b.box((0.0, -0.01, 0.995), (1.70, 0.012, 0.010), "ty_emi_warm", bucket="raw")


def build_ty_int_bunk_module_2m(b: ShipKitBuilder) -> None:
    """9. Star-Citizen recessed crew sleep pod w/ Tier-3 tufted mattress, sliding privacy louver track, bedside MFD & drawer pulls."""
    # Outer recessed armored pod shell (2.10m W x 0.98m D x 2.20m H, open face toward -Y)
    b.box((0.0, 0.45, 1.10), (2.10, 0.08, 2.20), "ty_int_wall_light", bucket="plate")  # back wall
    for sx in (-1.0, 1.0):
        b.box((sx * 1.01, 0.0, 1.10), (0.08, 0.98, 2.20), "ty_int_frame_dark", bucket="heavy")  # side cheeks
    b.box((0.0, 0.0, 2.14), (2.10, 0.98, 0.12), "ty_int_frame_dark", bucket="heavy")  # roof header
    b.box((0.0, 0.0, 0.185), (2.06, 0.96, 0.37), "ty_hull_gunmetal", bucket="plate")  # under-bunk cabinet base (canonical mattress top = 0.52m)

    # Chamfered aerospace outer portal trim surround + burnt-amber crew berth accent + vertical rivet seam strips!
    outer = [(-1.05, 0.36), (1.05, 0.36), (1.05, 2.18), (-1.05, 2.18)]
    inner = [(-0.92, 0.46), (0.92, 0.46), (0.92, 1.92), (-0.92, 1.92)]
    b.hollow_frame_extrude(outer, inner, 0.14, axis="Y", center=(0.0, -0.44, 0.0), mat="ty_int_wall_mid", bucket="heavy")
    b.box((0.0, -0.50, 2.04), (1.84, 0.025, 0.055), "ty_hull_accent_amber", bucket="fine")
    b.stencil_quad((-0.62, -0.515, 2.04), 0.42, 0.11, region="tessel_stripe", facing="-Y")
    for sx in (-1.0, 1.0):
        t3.add_rivet_seam_strip(
            b,
            p0=(sx * 0.985, -0.506, 0.44),
            p1=(sx * 0.985, -0.506, 2.10),
            width=0.042,
            thick=0.007,
            pitch=0.18,
            rivet_r=0.0045,
            up=(0.0, -1.0, 0.0),
        )

    # Under-bunk twin pull-out crew gear stowage drawers w/ Tier-3 recessed drawer pull fronts & index tags!
    for dx in (-0.52, 0.52):
        t3.add_recessed_drawer_pull_front(
            b,
            center=(dx, -0.476, 0.19),
            width=0.90,
            height=0.28,
            thick=0.042,
            front_mat="ty_hull_slate",
            pull_mat="ty_titanium_bare",
        )
        b.box((dx, -0.500, 0.08), (0.76, 0.010, 0.020), "ty_hull_accent_amber", bucket="fine")

    # Tier-3 Tufted Quilted Bunk Mattress (top Z=0.52m) + Bolster Pillow (top Z=0.62m) + Folded Thermal Quilt!
    t3.add_tufted_bolster_cushion(
        b,
        center=(-0.08, 0.04, 0.44),
        width=1.66,
        depth=0.78,
        thick=0.14,
        bolster_h=0.010,
        tufts_x=5,
        tufts_y=2,
        cushion_mat="ty_fabric_bunk",
    )
    t3.add_tufted_bolster_cushion(
        b,
        center=(-0.68, 0.06, 0.565),
        width=0.38,
        depth=0.58,
        thick=0.10,
        bolster_h=0.010,
        tufts_x=2,
        tufts_y=2,
        cushion_mat="ty_fabric_seat",
    )
    b.contoured_cushion((0.32, 0.04, 0.535), width=0.72, depth=0.76, thick=0.040, bolster_h=0.006, mat="ty_hull_accent_amber")

    # Tier-3 Sliding Privacy Louver Track w/ twin chrome roller rods, trolley carriages & chamfered privacy slats!
    t3.add_sliding_door_track_and_seal(
        b,
        center=(0.0, -0.42, 1.90),
        length=1.82,
        track_w=0.085,
        track_h=0.056,
        is_overhead=True,
    )
    for sz in (1.84, 1.78, 1.72):
        b.chamfer_box((0.0, -0.42, sz), (1.82, 0.024, 0.044), cut=0.005, mat="ty_hull_gunmetal", bucket="fine")
    b.chamfer_box((0.0, -0.43, 1.69), (1.82, 0.036, 0.018), cut=0.004, mat="ty_titanium_bare", bucket="fine")

    # Headboard Tier-3 recessed bedside MFD panel, climate/lighting switchbank & warm reading light!
    t3.add_recessed_mfd_bezel_screen(
        b,
        center=(-0.89, 0.14, 1.28),
        width=0.36,
        height=0.26,
        depth=0.055,
        tile="bunk_crew",
        hood_depth=0.026,
        rot=(0.0, 0.0, math.pi * 0.5),
    )
    t3.add_industrial_toggle_breaker_panel(
        b,
        center=(-0.91, -0.18, 1.24),
        width=0.18,
        height=0.14,
        depth=0.032,
        cols=3,
        rows=1,
        rot=(0.0, 0.0, math.pi * 0.5),
    )
    b.chamfer_box((-0.86, -0.14, 1.50), (0.06, 0.26, 0.044), cut=0.008, mat="ty_hull_gunmetal", bucket="mech")
    b.box((-0.84, -0.14, 1.50), (0.028, 0.22, 0.026), "ty_emi_warm", bucket="raw")

    # Foot-end cantilevered personal mess/work desk w/ Tier-3 cantilever frame, bolt plate & cabin HVAC diffuser!
    b.chamfer_box((0.82, 0.06, 1.18), (0.28, 0.68, 0.042), cut=0.010, mat="ty_hull_slate", bucket="mech")
    for dy in (-0.22, 0.22):
        t3.add_gusset_bracket_rib(
            b,
            center=(0.94, 0.06 + dy, 0.96),
            length=0.22,
            height=0.20,
            thick=0.018,
            flange_w=0.052,
            lightening_holes=1,
            rot=(0.0, 0.0, math.pi),
        )
    b.chamfer_box((0.88, 0.12, 1.56), (0.16, 0.56, 0.24), cut=0.014, mat="ty_armor_carbon", bucket="mech")
    t3.add_angled_louver_vent_grille(
        b,
        center=(0.89, 0.12, 1.76),
        width=0.40,
        height=0.12,
        depth=0.034,
        blade_count=5,
        angle_deg=26.0,
        rot=(0.0, 0.0, -math.pi * 0.5),
    )
    # Back-wall padded acoustic headrest ribs + warm indirect alcove light strip
    for rz in (0.98, 1.22, 1.46):
        b.chamfer_box((-0.08, 0.39, rz), (1.56, 0.045, 0.18), cut=0.012, mat="ty_fabric_seat", bucket="plate")
    b.box((0.0, 0.36, 1.94), (1.68, 0.045, 0.024), "ty_emi_warm", bucket="raw")


def build_ty_int_airlock_ramp_bay_4m(b: ShipKitBuilder) -> None:
    """10. Rear hydraulic boarding ramp bay (4.0m x 3.2m x 2.68m) w/ Tier-3 pistons, beacons, keypads & opaque EVA visors."""
    # Bay interior floor (X in [-2.0, 0.0]) + overhead ceiling deck
    b.box((-1.0, 0.0, -0.10), (2.0, 3.20, 0.20), "ty_floor_deck_tile", bucket="heavy")
    b.box((-1.0, 0.0, 2.62), (2.0, 3.20, 0.14), "ty_int_frame_dark", bucket="heavy")
    # 4 recessed deck tie-down D-rings on bay floor (Z = 0.00)
    for tx in (-1.55, -0.45):
        for ty in (-0.82, 0.82):
            t3.add_tie_down_d_ring_recess(
                b,
                center=(tx, ty, 0.0),
                size=0.20,
                depth=0.038,
                ring_r=0.054,
            )

    # Heavy rear airlock portal bulkhead arch at X = 0.0 + Tier-3 rivet seam strips
    outer = [(-1.60, 0.0), (1.60, 0.0), (1.60, 2.15), (1.05, 2.68), (-1.05, 2.68), (-1.60, 2.15)]
    inner = [(-1.12, 0.02), (1.12, 0.02), (1.12, 1.88), (0.76, 2.26), (-0.76, 2.26), (-1.12, 1.88)]
    b.hollow_frame_extrude(outer, inner, 0.36, axis="X", center=(0.0, 0.0, 0.0), mat="ty_int_frame_dark", bucket="heavy")
    b.stencil_quad((0.185, 0.0, 2.42), 1.06, 0.20, region="airlock_sign", facing="+X")
    b.stencil_quad((-0.185, 0.0, 2.42), 1.06, 0.20, region="airlock_sign", facing="-X")
    for sy in (-1.0, 1.0):
        t3.add_rivet_seam_strip(
            b,
            p0=(0.184, sy * 1.32, 0.20),
            p1=(0.184, sy * 1.32, 2.02),
            width=0.048,
            thick=0.008,
            pitch=0.22,
            rivet_r=0.0055,
            up=(1.0, 0.0, 0.0),
        )

    # Side bay structural walls (X in [-2.0, 0.0], Y = +/-1.50) w/ twin recessed EVA pressure-suit lockers!
    for sy in (-1.0, 1.0):
        wy = sy * 1.48
        b.box((-1.0, wy, 1.30), (2.0, 0.24, 2.60), "ty_int_frame_dark", bucket="heavy")
        b.box((-1.10, wy - sy * 0.06, 1.18), (1.24, 0.28, 1.98), "ty_armor_carbon", bucket="mech")
        b.box((-1.10, wy - sy * 0.20, 2.14), (1.32, 0.08, 0.08), "ty_hull_gunmetal", bucket="mech")
        b.box((-1.10, wy - sy * 0.16, 2.08), (1.16, 0.03, 0.02), "ty_emi_cyan", bucket="raw")
        # Sculpted EVA flight helmet (100% OPAQUE gold-brass reflective visor — ZERO translucent glass!) + chest rig
        for ex in (-1.40, -0.80):
            b.sphere((ex, wy - sy * 0.06, 1.72), (0.14, 0.15, 0.15), "ty_hull_ceramic_white", u_segs=20, v_segs=14)
            b.sphere((ex, wy - sy * 0.14, 1.72), (0.11, 0.08, 0.09), "ty_brass_fitting", u_segs=18, v_segs=12)
            b.ring((ex, wy - sy * 0.12, 1.72), 0.118, 0.102, 0.018, "ty_hull_gunmetal", segs=18, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
            b.chamfer_box((ex, wy - sy * 0.06, 1.24), (0.34, 0.18, 0.44), cut=0.04, mat="ty_hull_ceramic_white", bucket="plate")
            b.box((ex, wy - sy * 0.16, 1.28), (0.18, 0.04, 0.14), "ty_hull_accent_amber", bucket="fine")
            b.box((ex, wy - sy * 0.18, 1.28), (0.08, 0.02, 0.03), "ty_emi_green", bucket="raw")
            b.box((ex, wy - sy * 0.08, 0.42), (0.28, 0.22, 0.04), "ty_hull_gunmetal", bucket="fine")
        b.box((-1.10, wy - sy * 0.08, 1.18), (0.04, 0.26, 1.92), "ty_hull_gunmetal", bucket="mech")

        # Tier-3 Airlock Cycle Pressure Terminal beside portal (hooded MFD + biometric keypad!)
        rot_in = (0.0, 0.0, 0.0 if sy > 0 else math.pi)
        t3.add_recessed_mfd_bezel_screen(
            b,
            center=(-0.26, wy - sy * 0.18, 1.44),
            width=0.32,
            height=0.24,
            depth=0.064,
            tile="airlock_cycle",
            hood_depth=0.032,
            rot=rot_in,
        )
        t3.add_keypad_access_terminal(
            b,
            center=(-0.26, wy - sy * 0.18, 1.10),
            width=0.18,
            height=0.24,
            depth=0.044,
            rot=rot_in,
        )

    # Inclined heavy hydraulic boarding ramp (hinged at X=0.0, Z=0.0; extends to X=+2.0, Z=-0.62)
    ramp_len = 2.08
    ramp_ang = math.atan2(-0.62, 1.98)
    b.push_tr((0.99, 0.0, -0.31), (0.0, -ramp_ang, 0.0))
    b.box((0.0, 0.0, -0.055), (ramp_len, 2.16, 0.11), "ty_hull_gunmetal", bucket="heavy")
    for rx in (-0.72, -0.24, 0.24, 0.72):
        b.chamfer_box((rx, 0.0, 0.004), (0.42, 1.92, 0.014), cut=0.008, mat="ty_floor_deck_tile", bucket="plate")
    for sy in (-1.0, 1.0):
        b.chamfer_box((0.0, sy * 1.02, 0.030), (ramp_len, 0.12, 0.075), cut=0.012, mat="ty_int_frame_dark", bucket="mech")
        b.box((0.0, sy * 0.94, 0.006), (ramp_len - 0.12, 0.045, 0.012), "ty_hazard_yellow", bucket="fine")
        b.box((0.0, sy * 0.96, 0.048), (ramp_len - 0.24, 0.018, 0.018), "ty_emi_amber", bucket="raw")
    b.box((ramp_len * 0.5 + 0.10, 0.0, -0.024), (0.22, 2.12, 0.042), "ty_titanium_bare", bucket="mech", rot=(0.0, 0.18, 0.0))
    b.pop_xform()

    # Hazard chevron sill plate + Tier-3 heavy ramp knuckle hinges along threshold + twin telescoping hydraulic rams & beacons!
    b.stencil_quad((-0.06, 0.0, 0.004), 2.10, 0.24, region="hazard_chevrons", facing="+Z", yaw_z=math.pi * 0.5)
    for hy in (-0.74, 0.74):
        t3.add_hinge_knuckle_pin(
            b,
            center=(0.0, hy, -0.02),
            length=0.28,
            leaf_w=0.09,
            leaf_t=0.016,
            knuckle_r=0.024,
            knuckles=5,
            rot=(math.pi * 0.5, 0.0, 0.0),
        )
    for sy in (-1.0, 1.0):
        p_top = (0.02, sy * 1.06, 1.88)
        p_bot = (1.16, sy * 1.04, -0.24)
        t3.add_telescoping_hydraulic_piston(
            b,
            p0=p_top,
            p1=p_bot,
            barrel_r=0.060,
            extend_frac=0.44,
            stages=2,
        )
        t3.add_braided_hose_loom(
            b,
            p0=(-0.08, sy * 1.18, 1.96),
            p1=(0.14, sy * 1.24, 1.72),
            p2=(0.24, sy * 1.18, 1.48),
            p3=(0.16, sy * 1.08, 1.56),
            radius=0.018,
            strands=2,
            segs=18,
            ring_segs=10,
            n_clamps=2,
        )
        # Overhead Tier-3 100% opaque armored Fresnel warning strobe beacon + bay floodlight
        t3.add_fresnel_strobe_beacon(
            b,
            center=(-0.65, sy * 0.92, 2.55),
            radius=0.075,
            height=0.16,
            guard_posts=4,
            rot=(math.pi, 0.0, 0.0),
        )
        b.box((-1.05, sy * 0.58, 2.53), (1.30, 0.16, 0.03), "ty_emi_warm", bucket="raw")


INTERIOR_BUILDERS: dict[str, tuple[Callable[[ShipKitBuilder], None], dict]] = {
    "ty_int_wall_ribbed_2m": (build_ty_int_wall_ribbed_2m, {"category": "1_interior", "size_m": [2.0, 0.36, 2.60], "role": "corridor_wall"}),
    "ty_int_wall_window_2m": (build_ty_int_wall_window_2m, {"category": "1_interior", "size_m": [2.0, 0.40, 2.60], "role": "viewport_wall"}),
    "ty_int_bulkhead_door_frame_2m": (build_ty_int_bulkhead_door_frame_2m, {"category": "1_interior", "size_m": [0.48, 2.84, 2.68], "role": "bulkhead_door"}),
    "ty_int_floor_grate_conduit_2m": (build_ty_int_floor_grate_conduit_2m, {"category": "1_interior", "size_m": [2.0, 2.40, 0.24], "role": "conduit_deck_grate"}),
    "ty_int_floor_corridor_solid_2m": (build_ty_int_floor_corridor_solid_2m, {"category": "1_interior", "size_m": [2.0, 2.40, 0.14], "role": "solid_deck"}),
    "ty_int_ceiling_rib_duct_2m": (build_ty_int_ceiling_rib_duct_2m, {"category": "1_interior", "size_m": [2.0, 2.84, 0.72], "role": "ceiling_vault"}),
    "ty_int_stairs_deck_flight_3m": (build_ty_int_stairs_deck_flight_3m, {"category": "1_interior", "size_m": [3.0, 1.32, 2.60], "role": "deck_stairs"}),
    "ty_int_railing_safety_2m": (build_ty_int_railing_safety_2m, {"category": "1_interior", "size_m": [2.0, 0.16, 1.06], "role": "mezzanine_railing"}),
    "ty_int_bunk_module_2m": (build_ty_int_bunk_module_2m, {"category": "1_interior", "size_m": [2.10, 0.98, 2.20], "role": "crew_bunk"}),
    "ty_int_airlock_ramp_bay_4m": (build_ty_int_airlock_ramp_bay_4m, {"category": "1_interior", "size_m": [4.0, 3.20, 2.68], "role": "airlock_ramp"}),
}
