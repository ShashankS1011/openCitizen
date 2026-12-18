"""Varda Aerospace Group 2 — Physicalized Compact S1/S2 Stealth Systems (10 Nanite Modular Parts).

Tier-3 AAA Nanite Engineering (`tier3_detail_lib.py` + Varda Stealth-Tactical Palette):
  - Compact stealth-shrouded power/cooler/shield/engine modules with angled cooling louvers,
    heatsinks, braided coolant umbilicals, anchor flanges & recessed diagnostic terminals!
  - 100% Opaque Nanite-Safe Geometry (ZERO translucent glass slots!)
  - Exact Dual-Fit S1 cartridge bounds (`0.86W x 0.58D x 0.84H`, ±3%) and grounded `Z = 0.00 m`

Directly mapped 1:1 to `ESpaceBay` & `FSpaceConduitSpec` (`SpaceShipSystems.h`).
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


def _stealth_s1_cartridge_shell(
    b: VardaKitBuilder,
    w: float = 0.86,
    d: float = 0.58,
    h: float = 0.84,
    accent: str = "va_accent_gold",
    status_glow: str = "va_emi_ice_cyan",
) -> None:
    """Razor-faceted Varda S1 quick-swap stealth component cartridge housing w/ louvers, anchor flanges & cam latches."""
    ad = _va_ad(b)
    hw, hd = w * 0.5, d * 0.5
    b.chamfer_box((0.0, 0.0, 0.048), (w, d, 0.096), cut=0.022, mat="va_int_frame_carbon", bucket="heavy")
    b.box((0.0, -hd + 0.012, 0.048), (w - 0.14, 0.024, 0.056), "va_hull_titanium_silver", bucket="mech")
    b.grab_handle((0.0, -hd, 0.048), length=0.30, standoff=0.044, radius=0.010, mat="va_titanium_bare", base_mat="va_accent_gold", rot=(-math.pi * 0.5, 0.0, 0.0))

    b.box((0.0, hd - 0.036, h * 0.5), (w, 0.072, h), "va_armor_ram_dark", bucket="heavy")
    b.chamfer_box((0.0, 0.0, h - 0.058), (w, d, 0.116), cut=0.028, mat="va_hull_stealth_carbon", bucket="heavy")
    # Rear bolted blind-mate service plate & top stealth louver vents!
    t3.add_recessed_hex_bolt_plate(
        ad, center=(0.0, hd - 0.004, h * 0.50), width=w * 0.72, height=h * 0.58, thick=0.014,
        cols=3, rows=2, bolt_r=0.007, rot=(-math.pi * 0.5, 0.0, 0.0),
        plate_mat="gunmetal", bolt_mat="brass",
    )
    t3.add_angled_louver_vent_grille(
        ad, center=(0.0, 0.02, h - 0.008), width=w * 0.68, height=d * 0.52, depth=0.024,
        blade_count=6, angle_deg=32.0, rot=(-math.pi * 0.5, 0.0, 0.0),
        frame_mat="dark", blade_mat="frame", bolt_mat="brass",
    )
    b.box((0.0, -hd + 0.008, h - 0.058), (w - 0.08, 0.022, 0.074), "va_hull_obsidian_slate", bucket="mech")
    b.status_bar_leds((-0.18, -hd - 0.004, h - 0.058), width=0.28, height=0.028, segments=7, lit_count=6,
                      glow_mat=status_glow, warn_mat="va_emi_gold")
    b.box((0.20, -hd - 0.004, h - 0.058), (0.24, 0.012, 0.036), accent, bucket="fine")

    # Twin faceted vertical side armor rails w/ angled stealth cooling louvers, compression latches & anchor flanges!
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * (hw - 0.042), 0.0, h * 0.5), (0.084, d, h - 0.10), cut=0.018, mat="va_int_frame_carbon", bucket="heavy")
        b.box((sx * (hw - 0.014), -hd + 0.010, h * 0.5), (0.020, 0.018, h - 0.24), accent, bucket="fine")
        t3.add_angled_louver_vent_grille(
            ad, center=(sx * (hw - 0.006), -0.02, h * 0.50), width=d * 0.62, height=h * 0.42, depth=0.026,
            blade_count=7, angle_deg=32.0, rot=(0.0, 0.0, sx * math.pi * 0.5),
            frame_mat="dark", blade_mat="gunmetal", bolt_mat="brass",
        )
        t3.add_compression_latch_handle(
            ad, center=(sx * (hw - 0.044), -hd - 0.004, h * 0.50), width=0.068, height=0.14, depth=0.024,
            housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
        )
        # Side conduit couplers w/ machined anchor flanges (Z=0.18 gold power, Z=h-0.18 cyan coolant)
        b.cylinder((sx * (hw + 0.018), 0.08, 0.18), 0.036, 0.06, "va_pipe_power_gold", segs=14, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((sx * (hw + 0.018), 0.08, h - 0.18), 0.034, 0.06, "va_pipe_coolant_cyan", segs=14, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        t3.add_machined_anchor_flange(
            ad, center=(sx * hw, 0.08, 0.18), outer_r=0.056, inner_r=0.034, height=0.022,
            bolt_count=6, gusset_count=0, rot=(0.0, sx * math.pi * 0.5, 0.0), mat="gunmetal", bolt_mat="brass",
        )
        t3.add_machined_anchor_flange(
            ad, center=(sx * hw, 0.08, h - 0.18), outer_r=0.054, inner_r=0.032, height=0.022,
            bolt_count=6, gusset_count=0, rot=(0.0, sx * math.pi * 0.5, 0.0), mat="gunmetal", bolt_mat="brass",
        )

    for px, pmat in ((-0.20, "va_gold_busbar"), (0.0, "va_pipe_coolant_cyan"), (0.20, "va_titanium_bare")):
        b.cylinder((px, hd + 0.025, h * 0.45), 0.034, 0.05, pmat, segs=14, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))

    b.add_socket("power_port_l", (-hw, 0.08, 0.18), (-1.0, 0.0, 0.0), "conduit_power")
    b.add_socket("power_port_r", (+hw, 0.08, 0.18), (+1.0, 0.0, 0.0), "conduit_power")
    b.add_socket("coolant_port_l", (-hw, 0.08, h - 0.18), (-1.0, 0.0, 0.0), "conduit_coolant")
    b.add_socket("coolant_port_r", (+hw, 0.08, h - 0.18), (+1.0, 0.0, 0.0), "conduit_coolant")


def build_va_sys_power_core_s1(b: VardaKitBuilder) -> None:
    """9. Compact high-output stealth micro-fusion reactor S1 w/ gold heatsinks, plasma cage & hooded MFD (ZERO glass!)."""
    ad = _va_ad(b)
    _stealth_s1_cartridge_shell(b, 0.86, 0.58, 0.84, accent="va_accent_gold", status_glow="va_emi_gold")

    b.cylinder((0.0, 0.04, 0.16), 0.175, 0.09, "va_hull_obsidian_slate", segs=24, bucket="mech")
    b.cylinder((0.0, 0.04, 0.66), 0.175, 0.09, "va_hull_obsidian_slate", segs=24, bucket="mech")
    # Radiant gold fusion core inside OPAQUE machined titanium/gold plasma containment cage (ZERO glass!)
    b.cylinder((0.0, 0.04, 0.41), 0.088, 0.44, "va_emi_gold", segs=24, bucket="raw")
    b.helical_coil((0.0, 0.04, 0.41), coil_r=0.145, height=0.38, turns=5.0, tube_r=0.011, mat="va_gold_busbar")
    for cz in (0.24, 0.35, 0.47, 0.58):
        b.ring((0.0, 0.04, cz), 0.192, 0.152, 0.026, "va_titanium_bare", segs=24, bucket="fine")
    for ci in range(6):
        ang = 2.0 * math.pi * ci / 6.0
        b.tube((math.cos(ang) * 0.168, 0.04 + math.sin(ang) * 0.168, 0.20),
               (math.cos(ang) * 0.168, 0.04 + math.sin(ang) * 0.168, 0.62), 0.007, "va_chrome_rod", segs=8)

    # Flanking precision Tier-3 GOLD-BUSBAR heatsink fin blocks + braided gold power umbilicals!
    for sx in (-0.27, 0.27):
        t3.add_cooling_fin_heatsink_block(
            ad, center=(sx, 0.02, 0.40), width=0.15, depth=0.32, height=0.44, fin_count=12,
            fin_mat="brass", base_mat="dark", pipe_mat="frame", clamp_mat="chrome",
        )
        t3.add_braided_hose_loom(
            ad, p0=(sx * 0.72, -0.04, 0.18), p1=(sx * 1.02, -0.18, 0.30),
            p2=(sx * 1.00, -0.14, 0.54), p3=(sx * 0.68, -0.02, 0.64),
            radius=0.012, strands=2, segs=16, ring_segs=8, n_clamps=2,
            hose_mat="va_pipe_power_gold", braid_mat="rubber", clamp_mat="chrome", accent_mat="brass",
        )

    for gz in (0.28, 0.42):
        b.tube((-0.20, -0.22, gz), (0.20, -0.22, gz), 0.008, "va_titanium_bare", segs=10)
    # Recessed hooded micro-reactor diagnostic terminal + guarded micro-scram toggle breaker!
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(0.0, -0.235, 0.61), width=0.36, height=0.16, depth=0.044,
        tile="micro_reactor", hood_depth=0.018,
        bezel_mat="hull", recess_mat="dark", key_mat="brass", led_mat="emi_amber",
    )
    t3.add_industrial_toggle_breaker_panel(
        ad, center=(0.0, -0.235, 0.21), width=0.22, height=0.10, depth=0.028,
        cols=3, rows=1, panel_mat="dark", frame_mat="gunmetal", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_amber",
    )
    b.pressure_gauge((-0.26, -0.22, 0.22), radius=0.042, glow_mat="va_emi_gold", rot=(math.pi * 0.5, 0.0, 0.0))
    b.tube((0.26, -0.20, 0.20), (0.26, -0.28, 0.28), 0.010, "va_chrome_rod", segs=10)
    b.cylinder((0.26, -0.28, 0.28), 0.016, 0.072, "va_accent_crimson", segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))


def build_va_sys_shield_emitter_s1(b: VardaKitBuilder) -> None:
    """10. Low-signature angular toroidal shield emitter S1 w/ ice-cyan plasma rings, heatsinks & diagnostic MFD."""
    ad = _va_ad(b)
    _stealth_s1_cartridge_shell(b, 0.86, 0.58, 0.84, accent="va_accent_cobalt", status_glow="va_emi_ice_cyan")

    b.cylinder((0.0, 0.04, 0.42), 0.068, 0.56, "va_hull_titanium_silver", segs=22, bucket="smooth")
    b.cylinder((0.0, 0.04, 0.42), 0.082, 0.14, "va_emi_cobalt", segs=22, bucket="raw")
    t3.add_holo_projector_emitter_lens(
        ad, center=(0.0, 0.04, 0.62), radius=0.095, height=0.065,
        housing_mat="hull", baffle_mat="dark", ring_mat="frame", emitter_mat="emi_cyan",
    )

    for tz in (0.28, 0.52):
        b.ring((0.0, 0.04, tz), 0.225, 0.150, 0.088, "va_hull_stealth_carbon", segs=8, bucket="mech", rot=(0.0, 0.0, math.pi / 8))
        b.torus((0.0, 0.04, tz), 0.188, 0.028, "va_emi_ice_cyan", major_segs=32, minor_segs=12, bucket="raw")
        for ci in range(6):
            a = 2.0 * math.pi * ci / 6
            b.box((math.cos(a) * 0.19, 0.04 + math.sin(a) * 0.19, tz), (0.036, 0.11, 0.11), "va_gold_busbar", bucket="fine", rot=(0.0, 0.0, a))

    for sx in (-0.28, 0.28):
        b.cylinder((sx, 0.10, 0.40), 0.048, 0.52, "va_hull_obsidian_slate", segs=18, bucket="smooth")
        b.cylinder((sx, 0.10, 0.40), 0.052, 0.20, "va_emi_ice_cyan", segs=18, bucket="raw")
        for rz in (0.22, 0.58):
            b.ring((sx, 0.10, rz), 0.060, 0.046, 0.036, "va_titanium_bare", segs=18, bucket="fine")
        t3.add_braided_hose_loom(
            ad, p0=(sx * 0.92, -0.02, 0.18), p1=(sx * 1.04, -0.16, 0.34),
            p2=(sx * 1.02, -0.14, 0.52), p3=(sx * 0.85, 0.02, 0.64),
            radius=0.011, strands=2, segs=16, ring_segs=8, n_clamps=2,
            hose_mat="va_pipe_coolant_cyan", braid_mat="rubber", clamp_mat="chrome", accent_mat="brass",
        )

    b.perforated_grate((0.0, -0.23, 0.36), sx=0.62, sy=0.38, thick=0.016, cell_x=0.11, cell_y=0.11, bar_t=0.009,
                       mat="va_hull_titanium_silver", frame_mat="va_int_frame_carbon", rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(0.0, -0.235, 0.64), width=0.38, height=0.14, depth=0.044,
        tile="stealth_sig", hood_depth=0.016,
        bezel_mat="hull", recess_mat="dark", key_mat="frame", led_mat="emi_cyan",
    )
    t3.add_industrial_toggle_breaker_panel(
        ad, center=(0.0, -0.238, 0.18), width=0.28, height=0.10, depth=0.026,
        cols=4, rows=1, panel_mat="dark", frame_mat="gunmetal", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_cyan",
    )


def build_va_sys_cryo_cooler_s1(b: VardaKitBuilder) -> None:
    """11. Ultra-dense stealth IR-suppressing thermal sink + twin micro-turbines + flanged elbows & purge valve."""
    ad = _va_ad(b)
    _stealth_s1_cartridge_shell(b, 0.86, 0.58, 0.84, accent="va_pipe_coolant_cyan", status_glow="va_emi_ice_cyan")

    # Upper Tier-3 ultra-dense stealth thermal fin heatsink block + frosted cyan heat-pipes!
    t3.add_cooling_fin_heatsink_block(
        ad, center=(0.0, 0.04, 0.54), width=0.62, depth=0.34, height=0.26, fin_count=18,
        fin_mat="frame", base_mat="dark", pipe_mat="va_pipe_coolant_cyan", clamp_mat="brass",
    )
    b.chamfer_box((0.0, 0.04, 0.69), (0.68, 0.36, 0.068), cut=0.018, mat="va_hull_obsidian_slate", bucket="plate")
    b.chamfer_box((0.0, 0.04, 0.39), (0.68, 0.36, 0.068), cut=0.018, mat="va_hull_obsidian_slate", bucket="plate")
    b.tube((-0.26, -0.17, 0.39), (0.26, -0.17, 0.39), 0.016, "va_emi_ice_cyan", segs=14, bucket="raw")

    for sx in (-0.17, 0.17):
        b.ring((sx, -0.11, 0.22), 0.135, 0.110, 0.22, "va_hull_stealth_carbon", segs=24, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
        b.compressor_rotor((sx, -0.11, 0.22), radius=0.108, n_blades=12, rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((sx, -0.225, 0.22), 0.125, 0.112, 0.012, "va_titanium_bare", segs=20, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.box((sx, -0.230, 0.22), (0.23, 0.010, 0.012), "va_hull_obsidian_slate", bucket="fine")
        b.box((sx, -0.230, 0.22), (0.012, 0.010, 0.23), "va_hull_obsidian_slate", bucket="fine")
    # Side braided coolant bypass umbilicals + flanged return elbows!
    for sx in (-1.0, 1.0):
        t3.add_braided_hose_loom(
            ad, p0=(sx * 0.31, -0.12, 0.66), p1=(sx * 0.35, -0.22, 0.50),
            p2=(sx * 0.35, -0.22, 0.32), p3=(sx * 0.31, -0.12, 0.20),
            radius=0.012, strands=2, segs=16, ring_segs=8, n_clamps=2,
            hose_mat="va_pipe_coolant_cyan", braid_mat="rubber", clamp_mat="chrome", accent_mat="brass",
        )
        t3.add_flanged_pipe_elbow_manifold(
            ad, center=(sx * 0.26, -0.14, 0.64), pipe_r=0.022, bend_r=0.065, angle_deg=90.0, bolt_count=6,
            rot=(math.pi, 0.0, 0.0 if sx > 0 else math.pi),
            pipe_mat="va_pipe_coolant_cyan", flange_mat="gunmetal", bolt_mat="brass",
        )

    # Manual Tier-3 rotary cryo purge valve + pressure dial + hooded IR-suppression telemetry MFD
    t3.add_rotary_handwheel_valve(
        ad, center=(0.26, -0.19, 0.40), radius=0.072, spokes=5, stem_h=0.075,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="va_pipe_coolant_cyan", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass",
    )
    b.pressure_gauge((-0.26, -0.21, 0.40), radius=0.042, glow_mat="va_emi_ice_cyan", rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(0.0, -0.165, 0.68), width=0.34, height=0.10, depth=0.036,
        tile="cryo_stealth", hood_depth=0.014,
        bezel_mat="hull", recess_mat="dark", key_mat="frame", led_mat="emi_cyan",
    )


def build_va_sys_jump_spool_s1(b: VardaKitBuilder) -> None:
    """12. Compact carbon-caged gravimetric jump spool S1 w/ titanium rings, anchor flanges & holo focus lenses."""
    ad = _va_ad(b)

    b.chamfer_box((0.0, 0.0, 0.07), (0.94, 0.68, 0.14), cut=0.08, mat="va_int_frame_carbon", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.91), (0.90, 0.64, 0.14), cut=0.08, mat="va_hull_stealth_carbon", bucket="heavy")
    b.stencil_quad((0.0, -0.344, 0.07), 0.58, 0.075, region="hazard_chevrons", facing="-Y")

    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.beam((sx * 0.38, sy * 0.26, 0.12), (sx * 0.34, sy * 0.22, 0.86), 0.062, 0.062, "va_int_frame_carbon", bucket="heavy")
            b.tube((sx * 0.33, sy * 0.22, 0.14), (sx * 0.29, sy * 0.18, 0.84), 0.016, "va_gold_busbar", segs=12)
            t3.add_machined_anchor_flange(
                ad, center=(sx * 0.38, sy * 0.26, 0.14), outer_r=0.072, inner_r=0.038, height=0.032,
                bolt_count=6, gusset_count=0, mat="gunmetal", bolt_mat="brass",
            )
        t3.add_cooling_fin_heatsink_block(
            ad, center=(sx * 0.40, 0.0, 0.50), width=0.28, depth=0.075, height=0.38, fin_count=12,
            rot=(0.0, 0.0, sx * math.pi * 0.5), fin_mat="frame", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
        t3.add_braided_hose_loom(
            ad, p0=(sx * 0.34, -0.22, 0.16), p1=(sx * 0.42, -0.24, 0.42),
            p2=(sx * 0.40, -0.22, 0.66), p3=(sx * 0.30, -0.20, 0.84),
            radius=0.013, strands=2, segs=16, ring_segs=8, n_clamps=2,
            hose_mat="va_pipe_power_gold", braid_mat="rubber", clamp_mat="chrome", accent_mat="brass",
        )

    cx, cy, cz = 0.0, 0.0, 0.50
    b.sphere((cx, cy, cz), 0.105, "va_emi_cobalt", u_segs=26, v_segs=18, bucket="raw")
    b.torus((cx, cy, cz), 0.175, 0.020, "va_gold_busbar", major_segs=32, minor_segs=14, rot=(0.52, 0.36, 0.0))
    b.torus((cx, cy, cz), 0.235, 0.028, "va_hull_titanium_silver", major_segs=36, minor_segs=16, rot=(-0.44, 0.58, 0.25))
    b.torus((cx, cy, cz), 0.235, 0.012, "va_emi_ice_cyan", major_segs=36, minor_segs=10, bucket="raw", rot=(-0.44, 0.58, 0.25))
    b.torus((cx, cy, cz), 0.295, 0.032, "va_hull_obsidian_slate", major_segs=36, minor_segs=16, rot=(0.22, -0.30, 0.12))
    for i in range(6):
        a = 2.0 * math.pi * i / 6
        b.push_tr((cx, cy, cz), (0.22, -0.30, 0.12))
        b.box((math.cos(a) * 0.295, math.sin(a) * 0.295, 0.0), (0.062, 0.062, 0.088),
              "va_accent_gold" if i % 2 == 0 else "va_accent_cobalt", bucket="fine", rot=(0.0, 0.0, a))
        b.pop_xform()

    # Opposing Tier-3 opaque holo-projector gravimetric focus emitters + hooded calibration MFD!
    t3.add_holo_projector_emitter_lens(
        ad, center=(0.0, 0.0, 0.14), radius=0.14, height=0.11,
        housing_mat="gunmetal", baffle_mat="dark", ring_mat="frame", emitter_mat="emi_cyan",
    )
    t3.add_holo_projector_emitter_lens(
        ad, center=(0.0, 0.0, 0.84), radius=0.14, height=0.11, rot=(math.pi, 0.0, 0.0),
        housing_mat="gunmetal", baffle_mat="dark", ring_mat="frame", emitter_mat="emi_cyan",
    )
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(0.0, -0.32, 0.89), width=0.44, height=0.14, depth=0.048,
        tile="jump_spool", hood_depth=0.018,
        bezel_mat="hull", recess_mat="dark", key_mat="frame", led_mat="emi_cyan",
    )
    b.grab_handle((0.0, -0.34, 0.07), length=0.26, standoff=0.042, radius=0.010, mat="va_titanium_bare", base_mat="va_accent_gold", rot=(-math.pi * 0.5, 0.0, 0.0))


def build_va_sys_recon_avionics_pack(b: VardaKitBuilder) -> None:
    """13. High-speed optical E-WAR / radar computer cartridge bay w/ 6 pullable diagnostic blades & hooded MFD."""
    ad = _va_ad(b)
    _stealth_s1_cartridge_shell(b, 0.86, 0.58, 0.88, accent="va_accent_cobalt", status_glow="va_emi_hud_green")

    # Top sleek recessed hooded E-WAR radar diagnostic terminal!
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(0.0, -0.255, 0.67), width=0.64, height=0.20, depth=0.052,
        tile="ewar_radar", hood_depth=0.022,
        bezel_mat="hull", recess_mat="dark", key_mat="frame", led_mat="emi_green",
    )

    for j in range(6):
        bx = -0.275 + j * 0.110
        pull = -0.055 if j == 4 else (-0.018 if j == 1 else 0.0)
        b.chamfer_box((bx, -0.02 + pull, 0.33), (0.092, 0.44, 0.42), cut=0.010, mat="va_hull_stealth_carbon", bucket="plate")
        b.box((bx, -0.244 + pull, 0.33), (0.078, 0.016, 0.39), "va_hull_obsidian_slate", bucket="fine")
        led_m = "va_emi_gold" if j == 4 else ("va_emi_ice_cyan" if j % 2 == 0 else "va_emi_hud_green")
        b.box((bx, -0.256 + pull, 0.48), (0.048, 0.012, 0.020), led_m, bucket="raw")
        b.box((bx, -0.256 + pull, 0.36), (0.014, 0.010, 0.16), led_m, bucket="raw")
        b.grab_handle((bx, -0.254 + pull, 0.19), length=0.056, standoff=0.026, radius=0.005, mat="va_chrome_rod", base_mat="va_gold_busbar",
                      rot=(-math.pi * 0.5, 0.0, 0.0))

    # Tier-3 optical fiber patch looms + rear processor heatsink block!
    t3.add_braided_hose_loom(
        ad, p0=(-0.275, -0.26, 0.40), p1=(-0.21, -0.34, 0.37),
        p2=(-0.11, -0.34, 0.36), p3=(-0.055, -0.26, 0.40),
        radius=0.007, strands=2, segs=14, ring_segs=8, n_clamps=1,
        hose_mat="va_pipe_coolant_cyan", braid_mat="rubber", clamp_mat="chrome", accent_mat="brass",
    )
    t3.add_braided_hose_loom(
        ad, p0=(0.055, -0.26, 0.39), p1=(0.12, -0.35, 0.34),
        p2=(0.21, -0.35, 0.35), p3=(0.275, -0.26, 0.39),
        radius=0.007, strands=2, segs=14, ring_segs=8, n_clamps=1,
        hose_mat="va_pipe_power_gold", braid_mat="rubber", clamp_mat="chrome", accent_mat="brass",
    )
    t3.add_cooling_fin_heatsink_block(
        ad, center=(0.0, 0.21, 0.42), width=0.58, depth=0.08, height=0.46, fin_count=16,
        rot=(0.0, 0.0, math.pi), fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
    )


def build_va_sys_capacitor_cell_s1(b: VardaKitBuilder) -> None:
    """14. High-discharge weapons/boost stealth capacitor pack w/ braided gold bus leads, breakers & charge MFD."""
    ad = _va_ad(b)
    _stealth_s1_cartridge_shell(b, 0.86, 0.58, 0.84, accent="va_accent_gold", status_glow="va_emi_gold")

    for cx in (-0.24, -0.08, +0.08, +0.24):
        b.cylinder((cx, 0.04, 0.38), 0.064, 0.46, "va_hull_obsidian_slate", segs=20, bucket="smooth")
        for rz in (0.24, 0.38, 0.52):
            b.ring((cx, 0.04, rz), 0.074, 0.062, 0.022, "va_hull_titanium_silver", segs=20, bucket="fine")
        b.box((cx, -0.028, 0.38), (0.018, 0.012, 0.34), "va_emi_gold" if cx < 0.1 else "va_emi_ice_cyan", bucket="raw")
        b.cylinder((cx, 0.04, 0.635), 0.024, 0.055, "va_gold_busbar", segs=14, bucket="fine")

    b.chamfer_box((0.0, 0.04, 0.66), (0.62, 0.068, 0.032), cut=0.008, mat="va_gold_busbar", bucket="mech")
    for sx in (-1.0, 1.0):
        t3.add_braided_hose_loom(
            ad, p0=(sx * 0.24, 0.04, 0.66), p1=(sx * 0.34, -0.14, 0.58),
            p2=(sx * 0.32, -0.18, 0.32), p3=(sx * 0.24, -0.14, 0.18),
            radius=0.014, strands=2, segs=16, ring_segs=8, n_clamps=2,
            hose_mat="va_pipe_power_gold", braid_mat="rubber", clamp_mat="chrome", accent_mat="brass",
        )
    t3.add_cooling_fin_heatsink_block(
        ad, center=(0.0, 0.20, 0.40), width=0.58, depth=0.085, height=0.44, fin_count=16,
        rot=(0.0, 0.0, math.pi), fin_mat="brass", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
    )

    # Recessed hooded boost-capacitor MFD + guarded crimson emergency dump breaker bank!
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(-0.13, -0.232, 0.52), width=0.34, height=0.14, depth=0.044,
        tile="capacitor_boost", hood_depth=0.016,
        bezel_mat="hull", recess_mat="dark", key_mat="brass", led_mat="emi_amber",
    )
    t3.add_industrial_toggle_breaker_panel(
        ad, center=(+0.18, -0.234, 0.52), width=0.20, height=0.13, depth=0.032,
        cols=3, rows=1, panel_mat="dark", frame_mat="gunmetal", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_amber",
    )
    b.stencil_quad((0.0, -0.246, 0.20), 0.42, 0.088, region="high_voltage", facing="-Y")


def build_va_sys_life_support_compact(b: VardaKitBuilder) -> None:
    """15. Slim twin titanium O2/CO2 scrubber cylinders w/ flanged manifolds, heatsink & emerald telemetry MFD."""
    ad = _va_ad(b)
    _stealth_s1_cartridge_shell(b, 0.86, 0.58, 0.88, accent="va_emi_hud_green", status_glow="va_emi_hud_green")

    for tx in (-0.23, -0.05):
        b.cylinder((tx, 0.06, 0.44), 0.072, 0.50, "va_hull_titanium_silver", segs=22, bucket="smooth")
        b.sphere((tx, 0.06, 0.69), 0.072, "va_hull_titanium_silver", u_segs=20, v_segs=12)
        b.sphere((tx, 0.06, 0.19), 0.072, "va_hull_titanium_silver", u_segs=20, v_segs=12)
        b.cylinder((tx, 0.06, 0.77), 0.024, 0.06, "va_gold_busbar", segs=12, bucket="fine")
        for sz in (0.30, 0.58):
            b.ring((tx, 0.06, sz), 0.082, 0.070, 0.032, "va_int_frame_carbon", segs=22, bucket="mech")
        b.ring((tx, 0.06, 0.63), 0.076, 0.071, 0.036, "va_emi_hud_green", segs=22, bucket="raw")
        t3.add_flanged_pipe_elbow_manifold(
            ad, center=(tx, 0.06, 0.76), pipe_r=0.018, bend_r=0.055, angle_deg=90.0, bolt_count=6,
            pipe_mat="frame", flange_mat="gunmetal", bolt_mat="brass",
        )

    for fz in (0.24, 0.44):
        b.cylinder((0.20, 0.00, fz), 0.084, 0.15, "va_hull_obsidian_slate", segs=20, bucket="mech")
        t3.add_cooling_fin_heatsink_block(
            ad, center=(0.20, -0.05, fz), width=0.14, depth=0.10, height=0.12, fin_count=8,
            fin_mat="chrome", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
        b.grab_handle((0.20, -0.17, fz), length=0.10, standoff=0.026, radius=0.006, mat="va_gold_busbar", base_mat="va_int_frame_carbon", rot=(-math.pi * 0.5, 0.0, 0.0))

    t3.add_recessed_mfd_bezel_screen(
        ad, center=(0.16, -0.228, 0.66), width=0.36, height=0.18, depth=0.048,
        tile="life_support", hood_depth=0.018,
        bezel_mat="hull", recess_mat="dark", key_mat="frame", led_mat="emi_green",
    )
    t3.add_rotary_handwheel_valve(
        ad, center=(-0.22, -0.19, 0.34), radius=0.064, spokes=5, stem_h=0.065,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_blue", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass",
    )
    b.pressure_gauge((-0.22, -0.20, 0.66), radius=0.044, glow_mat="va_emi_hud_green", rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_braided_hose_loom(
        ad, p0=(-0.23, 0.06, 0.76), p1=(-0.14, -0.10, 0.78),
        p2=(0.04, -0.10, 0.72), p3=(0.20, 0.00, 0.54),
        radius=0.011, strands=2, segs=16, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )


def build_va_sys_engine_manifold_s2(b: VardaKitBuilder) -> None:
    """16. Compact sleek interceptor/scout aft engineering manifold w/ vector valves, hooded MFDs & plasma cage (ZERO glass!)."""
    ad = _va_ad(b)

    b.chamfer_box((0.0, 0.06, 0.11), (2.36, 1.44, 0.22), cut=0.14, mat="va_int_frame_carbon", bucket="heavy")
    b.chamfer_box((0.0, 0.16, 2.16), (2.30, 1.24, 0.22), cut=0.14, mat="va_hull_stealth_carbon", bucket="heavy")
    b.box((0.0, -0.465, 2.16), (1.84, 0.016, 0.026), "va_accent_gold", bucket="fine")
    b.stencil_quad((0.0, -0.468, 2.18), 0.86, 0.15, region="varda_badge", facing="-Y")

    # Twin sleek faceted interceptor intake turbine drums + Tier-3 heatsinks, vector actuators & anchor flanges!
    for sx in (-1.0, 1.0):
        tx = sx * 0.80
        b.cylinder((tx, 0.14, 1.18), 0.36, 1.08, "va_hull_stealth_carbon", segs=28, bucket="heavy", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((tx, -0.38, 1.18), 0.40, 0.30, 0.12, "va_hull_titanium_silver", segs=28, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((tx, -0.28, 1.18), 0.39, 0.35, 0.045, "va_accent_cobalt", segs=28, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.compressor_rotor((tx, -0.34, 1.18), radius=0.29, n_blades=16, rot=(math.pi * 0.5, 0.0, 0.0))
        b.cylinder((tx, 0.56, 1.18), 0.38, 0.28, "va_titanium_heatblued", segs=28, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        for my in (-0.08, 0.16, 0.38):
            b.torus((tx, my, 1.18), 0.37, 0.022, "va_gold_busbar", major_segs=28, minor_segs=12, rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((tx, -0.18, 1.18), 0.375, 0.360, 0.020, "va_emi_ice_cyan", segs=28, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
        b.chamfer_box((tx, 0.14, 0.48), (0.48, 0.74, 0.54), cut=0.06, mat="va_hull_obsidian_slate", bucket="heavy")
        b.beam((tx + sx * 0.30, 0.14, 0.22), (tx + sx * 0.22, 0.14, 2.08), 0.08, 0.10, "va_int_frame_carbon", bucket="heavy")
        t3.add_machined_anchor_flange(
            ad, center=(tx, 0.14, 0.22), outer_r=0.22, inner_r=0.12, height=0.075,
            bolt_count=8, gusset_count=4, mat="gunmetal", bolt_mat="brass",
        )
        t3.add_cooling_fin_heatsink_block(
            ad, center=(tx + sx * 0.26, 0.14, 0.52), width=0.52, depth=0.11, height=0.38, fin_count=14,
            rot=(0.0, 0.0, sx * math.pi * 0.5), fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
        )
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(tx + sx * 0.28, 0.14, 0.68), p1=(tx + sx * 0.16, 0.14, 1.06), barrel_r=0.032,
            extend_frac=0.45, stages=2, barrel_mat="hull", collar_mat="accent", rod_mat="chrome",
        )

    # CENTRAL HIGH-ENERGY COBALT & ICE-CYAN VECTOR PLASMA INJECTOR CORE (OPAQUE CONTAINMENT CAGE — ZERO GLASS!)
    b.cylinder((0.0, 0.14, 1.22), 0.14, 1.38, "va_emi_cobalt", segs=28, bucket="raw")
    b.helical_coil((0.0, 0.14, 1.22), coil_r=0.21, height=1.18, turns=5.5, tube_r=0.018, mat="va_gold_busbar")
    for rz in (0.60, 0.91, 1.22, 1.53, 1.84):
        b.ring((0.0, 0.14, rz), 0.36, 0.27, 0.072, "va_hull_stealth_carbon", segs=8, bucket="mech", rot=(0.0, 0.0, math.pi / 8))
        b.ring((0.0, 0.14, rz), 0.368, 0.354, 0.016, "va_emi_ice_cyan", segs=28, bucket="raw")
    for ri in range(6):
        ra = 2.0 * math.pi * ri / 6 + math.pi / 6
        b.box((math.cos(ra) * 0.33, 0.14 + math.sin(ra) * 0.33, 1.22), (0.040, 0.046, 1.40), "va_hull_titanium_silver", bucket="mech", rot=(0.0, 0.0, ra))
        b.tube((math.cos(ra) * 0.27, 0.14 + math.sin(ra) * 0.27, 0.58),
               (math.cos(ra) * 0.27, 0.14 + math.sin(ra) * 0.27, 1.86), 0.010, "va_chrome_rod", segs=10)
    # Horizontal heat-blued plasma transfer ducts + flanged pipe elbow junctions linking core to both turbines!
    for sx in (-1.0, 1.0):
        b.tube((sx * 0.28, 0.14, 1.18), (sx * 0.54, 0.14, 1.18), 0.11, "va_titanium_heatblued", segs=20)
        b.ring((sx * 0.41, 0.14, 1.18), 0.145, 0.110, 0.044, "va_gold_busbar", segs=18, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        t3.add_flanged_pipe_elbow_manifold(
            ad, center=(sx * 0.36, 0.14, 1.62), pipe_r=0.042, bend_r=0.13, angle_deg=90.0, bolt_count=6,
            rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            pipe_mat="va_pipe_coolant_cyan" if sx > 0 else "va_pipe_power_gold",
            flange_mat="gunmetal", bolt_mat="brass",
        )

    # FRONT INTERACTIVE VECTOR-CONTROL CONSOLE w/ 3 HOODED MFDs, ROTARY VALVES & GUARDED BREAKER BANKS!
    b.chamfer_box((0.0, -0.40, 0.56), (1.16, 0.48, 0.68), cut=0.05, mat="va_int_frame_carbon", bucket="heavy")
    deck_pts = [(-0.28, 0.80), (0.24, 0.80), (0.24, 1.04), (-0.24, 0.94)]
    b.extrude_poly(deck_pts, 1.12, axis="X", center=(0.0, -0.40, 0.0), mat="va_hull_obsidian_slate", bucket="plate")
    for mx, my, mw, mh, tile, yaw in (
        (-0.34, -0.50, 0.28, 0.20, "thrust_vector", +0.16),
        ( 0.00, -0.52, 0.34, 0.22, "engine_diag",    0.00),
        (+0.34, -0.50, 0.28, 0.20, "cryo_stealth",  -0.16),
    ):
        b.push_tr((mx, my, 1.09), (-0.20, 0.0, yaw))
        t3.add_recessed_mfd_bezel_screen(
            ad, center=(0.0, 0.015, 0.0), width=mw + 0.04, height=mh + 0.04, depth=0.048,
            tile=tile, hood_depth=0.022,
            bezel_mat="hull", recess_mat="dark", key_mat="frame", led_mat="emi_cyan",
        )
        b.pop_xform()

    # Twin Tier-3 rotary vector-control override valves + guarded toggle breaker panels!
    t3.add_rotary_handwheel_valve(
        ad, center=(-0.70, -0.40, 0.78), radius=0.13, spokes=5, stem_h=0.12,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass",
    )
    t3.add_rotary_handwheel_valve(
        ad, center=(+0.70, -0.40, 0.78), radius=0.13, spokes=5, stem_h=0.12,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_blue", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass",
    )
    b.cylinder((0.0, -0.58, 0.92), 0.068, 0.042, "va_hull_titanium_silver", segs=22, bucket="mech", rot=(-0.42, 0.0, 0.0))
    b.ring((0.0, -0.60, 0.94), 0.072, 0.058, 0.016, "va_emi_ice_cyan", segs=22, bucket="raw", rot=(-0.42, 0.0, 0.0))
    b.box((0.0, -0.60, 0.945), (0.016, 0.11, 0.022), "va_accent_gold", bucket="fine", rot=(-0.42, 0.0, 0.35))
    for sx in (-1.0, 1.0):
        t3.add_industrial_toggle_breaker_panel(
            ad, center=(sx * 0.34, -0.56, 0.90), width=0.28, height=0.14, depth=0.030,
            cols=4, rows=1, rot=(-math.pi * 0.5 + 0.24, 0.0, 0.0),
            panel_mat="dark", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_cyan",
        )
    for gx, gmat in ((-0.42, "va_emi_gold"), (0.42, "va_emi_ice_cyan")):
        b.pressure_gauge((gx, -0.64, 0.66), radius=0.048, glow_mat=gmat, rot=(math.pi * 0.5, 0.0, 0.0))

    # Swept Tier-3 multi-strand stealth coolant & power feeder looms!
    for sx, pmat in ((-1.0, "va_pipe_power_gold"), (1.0, "va_pipe_coolant_cyan")):
        t3.add_braided_hose_loom(
            ad, p0=(sx * 1.06, 0.04, 0.26), p1=(sx * 1.12, -0.18, 0.70),
            p2=(sx * 1.02, -0.22, 1.48), p3=(sx * 0.80, 0.02, 2.04),
            radius=0.024, strands=2, segs=22, ring_segs=10, n_clamps=4,
            hose_mat=pmat, braid_mat="rubber", clamp_mat="chrome", accent_mat="brass",
        )


def build_va_sys_conduit_flush_run_2m(b: VardaKitBuilder) -> None:
    """17. Low-profile flush wall-mounted armored power + cryo conduit chase w/ slatted flow bezels (ZERO glass!)."""
    ad = _va_ad(b)

    b.chamfer_box((0.0, -0.045, 0.0), (2.00, 0.09, 0.42), cut=0.022, mat="va_int_frame_carbon", bucket="heavy", axis="Y")
    b.box((0.0, -0.068, 0.0), (1.92, 0.055, 0.30), "va_armor_ram_dark", bucket="mech")
    b.tube((-1.0, -0.088, +0.082), (1.0, -0.088, +0.082), 0.030, "va_pipe_power_gold", segs=18)
    b.tube((-1.0, -0.088, -0.082), (1.0, -0.088, -0.082), 0.030, "va_pipe_coolant_cyan", segs=18)
    t3.add_braided_hose_loom(
        ad, p0=(-0.98, -0.075, 0.0), p1=(-0.34, -0.092, +0.012),
        p2=(+0.34, -0.092, -0.012), p3=(+0.98, -0.075, 0.0),
        radius=0.012, strands=2, segs=20, ring_segs=8, n_clamps=4,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )

    # Flush OPAQUE SLATTED TITANIUM GUARD BEZELS revealing illuminated gold & cyan fluid cores (ZERO glass!)
    for wx in (-0.54, 0.0):
        b.chamfer_box((wx, -0.105, 0.0), (0.44, 0.030, 0.34), cut=0.018, mat="va_hull_obsidian_slate", bucket="mech", axis="Y")
        b.box((wx, -0.106, +0.082), (0.36, 0.012, 0.026), "va_emi_gold", bucket="raw")
        b.box((wx, -0.106, -0.082), (0.36, 0.012, 0.026), "va_emi_ice_cyan", bucket="raw")
        t3.add_angled_louver_vent_grille(
            ad, center=(wx, -0.114, 0.0), width=0.38, height=0.26, depth=0.022,
            blade_count=6, angle_deg=24.0, frame_mat="hull", blade_mat="frame", bolt_mat="brass",
        )

    # Sleek aerospace quarter-turn shutoff lever manifold + inline diagnostic cable junction box!
    b.chamfer_box((0.56, -0.095, 0.0), (0.28, 0.075, 0.34), cut=0.020, mat="va_hull_titanium_silver", bucket="mech", axis="Y")
    b.cylinder((0.56, -0.138, 0.0), 0.036, 0.040, "va_hull_stealth_carbon", segs=16, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.push_tr((0.56, -0.155, 0.0), (0.0, math.radians(-26.0), 0.0))
    b.chamfer_box((0.065, 0.0, 0.0), (0.145, 0.022, 0.032), cut=0.008, mat="va_accent_crimson", bucket="fine")
    b.box((0.12, 0.0, 0.0), (0.042, 0.026, 0.036), "va_accent_gold", bucket="fine")
    b.pop_xform()

    for bx in (-0.88, -0.26, 0.28, 0.88):
        b.chamfer_box((bx, -0.092, 0.0), (0.056, 0.082, 0.40), cut=0.012, mat="va_hull_titanium_silver", bucket="mech")
        for fz in (-0.16, 0.16):
            ad.hex_bolt_raw((bx, -0.136, fz), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.008, height=0.008, mat="brass", washer_mat="dark")
    for sz in (-0.195, +0.195):
        t3.add_rivet_seam_strip(
            ad, p0=(-0.94, -0.088, sz), p1=(+0.94, -0.088, sz),
            width=0.028, thick=0.006, pitch=0.14, rivet_r=0.004, up=(0.0, -1.0, 0.0),
            strip_mat="gunmetal", rivet_mat="brass",
        )
    b.stencil_quad((0.0, -0.122, 0.0), 0.34, 0.088, region="high_voltage", facing="-Y")


def build_va_sys_relay_fuse_panel(b: VardaKitBuilder) -> None:
    """18. Sleek angled stealth circuit-breaker & 3-fuse cartridge junction box (100% Opaque Nanite — ZERO glass!)."""
    ad = _va_ad(b)

    b.chamfer_box((0.0, -0.085, 0.34), (0.54, 0.17, 0.62), cut=0.042, mat="va_hull_stealth_carbon", bucket="heavy", axis="Y")
    b.box((0.0, -0.125, 0.34), (0.42, 0.09, 0.48), "va_armor_ram_dark", bucket="mech")

    for bz in (0.21, 0.45):
        b.box((0.0, -0.118, bz), (0.36, 0.024, 0.032), "va_gold_busbar", bucket="mech")

    # 3 pull-out physicalized glowing stealth SLOTTED TITANIUM/GOLD FUSE CARTRIDGES (ZERO translucent glass!)
    for idx, fx in enumerate((-0.115, 0.0, +0.115)):
        pull = -0.036 if idx == 2 else -0.010
        glow = "va_emi_gold" if idx == 2 else "va_emi_ice_cyan"
        b.cylinder((fx, -0.142 + pull, 0.33), 0.019, 0.19, glow, segs=16, bucket="raw")
        for rz in (0.27, 0.33, 0.39):
            b.ring((fx, -0.142 + pull, rz), 0.030, 0.020, 0.018, "va_hull_titanium_silver", segs=16, bucket="fine")
        for sx_bar in (-0.024, +0.024):
            b.tube((fx + sx_bar, -0.142 + pull, 0.24), (fx + sx_bar, -0.142 + pull, 0.42), 0.004, "va_gold_busbar", segs=8)
        for cap_z in (0.22, 0.44):
            b.cylinder((fx, -0.142 + pull, cap_z), 0.032, 0.040, "va_gold_busbar", segs=14, bucket="fine")
        b.grab_handle((fx, -0.174 + pull, 0.33), length=0.046, standoff=0.024, radius=0.005, mat="va_titanium_bare", base_mat="va_accent_gold",
                      rot=(-math.pi * 0.5, 0.0, math.pi * 0.5))
        b.box((fx, -0.160, 0.51), (0.048, 0.014, 0.022), "va_emi_gold" if idx == 2 else "va_emi_hud_green", bucket="raw")

    # Compact Tier-3 guarded toggle breaker strip below fuses!
    t3.add_industrial_toggle_breaker_panel(
        ad, center=(0.0, -0.150, 0.14), width=0.34, height=0.10, depth=0.024,
        cols=4, rows=1, panel_mat="dark", frame_mat="gunmetal", lever_mat="chrome",
        guard_mat="accent_red", led_mat="emi_cyan",
    )

    # Hinged faceted stealth access door swung cleanly open -146 deg w/ knuckle hinges & compression latch!
    b.push_tr((-0.265, -0.168, 0.34), (0.0, 0.0, math.radians(-146.0)))
    b.chamfer_box((0.255, -0.016, 0.0), (0.51, 0.032, 0.58), cut=0.036, mat="va_hull_obsidian_slate", bucket="plate", axis="Y")
    b.box((0.255, -0.034, 0.22), (0.40, 0.008, 0.022), "va_accent_cobalt", bucket="fine")
    b.stencil_quad((0.255, -0.035, 0.06), 0.38, 0.12, region="high_voltage", facing="-Y")
    b.stencil_quad((0.255, -0.035, -0.16), 0.38, 0.062, region="hazard_chevrons", facing="-Y")
    t3.add_compression_latch_handle(
        ad, center=(0.44, -0.030, 0.0), width=0.085, height=0.13, depth=0.024,
        housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )
    b.pop_xform()

    for hz in (0.16, 0.52):
        t3.add_hinge_knuckle_pin(
            ad, center=(-0.270, -0.168, hz), length=0.12, leaf_w=0.036, leaf_t=0.009,
            knuckle_r=0.011, knuckles=5, mat="gunmetal", pin_mat="chrome",
        )
    for gx, gmat in ((-0.12, "va_pipe_power_gold"), (0.0, "va_pipe_power_gold"), (0.12, "va_pipe_coolant_cyan")):
        b.cylinder((gx, -0.080, 0.68), 0.024, 0.09, gmat, segs=14, bucket="smooth")
        b.cylinder((gx, -0.080, 0.64), 0.032, 0.030, "va_gold_busbar", segs=8, bucket="fine")
        b.cylinder((gx, -0.080, 0.00), 0.024, 0.07, gmat, segs=14, bucket="smooth")
    t3.add_braided_hose_loom(
        ad, p0=(+0.22, -0.10, 0.54), p1=(+0.25, -0.14, 0.40),
        p2=(+0.25, -0.14, 0.26), p3=(+0.22, -0.10, 0.14),
        radius=0.010, strands=2, segs=14, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )


SYSTEMS_BUILDERS: dict[str, tuple[Callable[[VardaKitBuilder], None], dict]] = {
    "va_sys_power_core_s1": (build_va_sys_power_core_s1, {"category": "2_systems", "size_m": [0.86, 0.58, 0.84], "espace_bay": "PowerPlant"}),
    "va_sys_shield_emitter_s1": (build_va_sys_shield_emitter_s1, {"category": "2_systems", "size_m": [0.86, 0.58, 0.84], "espace_bay": "Shield"}),
    "va_sys_cryo_cooler_s1": (build_va_sys_cryo_cooler_s1, {"category": "2_systems", "size_m": [0.86, 0.58, 0.84], "espace_bay": "Cooler"}),
    "va_sys_jump_spool_s1": (build_va_sys_jump_spool_s1, {"category": "2_systems", "size_m": [0.94, 0.68, 0.98], "espace_bay": "JumpDrive"}),
    "va_sys_recon_avionics_pack": (build_va_sys_recon_avionics_pack, {"category": "2_systems", "size_m": [0.86, 0.58, 0.88], "espace_bay": "Avionics"}),
    "va_sys_capacitor_cell_s1": (build_va_sys_capacitor_cell_s1, {"category": "2_systems", "size_m": [0.86, 0.58, 0.84], "espace_bay": "Capacitor"}),
    "va_sys_life_support_compact": (build_va_sys_life_support_compact, {"category": "2_systems", "size_m": [0.86, 0.58, 0.88], "espace_bay": "LifeSupport"}),
    "va_sys_engine_manifold_s2": (build_va_sys_engine_manifold_s2, {"category": "2_systems", "size_m": [2.36, 1.48, 2.28], "espace_bay": "Engine"}),
    "va_sys_conduit_flush_run_2m": (build_va_sys_conduit_flush_run_2m, {"category": "2_systems", "size_m": [2.00, 0.16, 0.42], "conduit_kind": "PowerCoolant"}),
    "va_sys_relay_fuse_panel": (build_va_sys_relay_fuse_panel, {"category": "2_systems", "size_m": [0.56, 0.18, 0.64], "conduit_kind": "Junction"}),
}
