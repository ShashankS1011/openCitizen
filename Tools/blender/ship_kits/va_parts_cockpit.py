"""Varda Aerospace Group 3 — Predatory Fighter & Stealth Courier Cockpit (6 Nanite Modular Parts).

Tier-3 AAA Nanite Architecture (`tier3_detail_lib.py` + Varda Stealth-Tactical Palette):
  - Matte Radar-Absorbent Charcoal-Carbon + Dark Obsidian Slate + Brushed Titanium Silver + Anodized Gold Busbar + Ice-Cyan Optics
  - 100% Opaque Nanite-Safe Geometry (ZERO translucent glass slots!)
  - Strict pilot sightline clearance (`va_cockpit_holo_hud_dash` Z_max <= 1.26 m, open titanium HUD hoop!)
  - Exact outer bounding boxes (`±3%`) and grounded `z_min = 0.00 m`

Canonical Cockpit Snap Contract (Shot 1 POV snaps together with 0.000 m precision!):
  - Pilot sits facing +Y (forward toward HUD & nose), Right = +X, Up = +Z, Floor = Z = 0.00 m
  - `va_cockpit_ejection_seat`     snaps at (0.0, -0.14, 0.0)
  - `va_cockpit_sidestick_hotas`   snaps at (0.0, +0.14, 0.0)
  - `va_cockpit_holo_hud_dash`     snaps at (0.0, +0.76, 0.0)
  - `va_cockpit_flush_canopy_arch` snaps at (0.0, +0.36, 0.64)
  - `va_cockpit_avionics_firewall` snaps at (0.0, -0.78, 0.0)
  - `va_cockpit_wso_rear_station`  snaps behind front seat in tandem twin-seat fighters!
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


def build_va_cockpit_ejection_seat(b: VardaKitBuilder) -> None:
    """19. Reclined 30-deg zero-G stealth fighter ejection seat w/ tufted alcantara, harness hardware & rail actuators."""
    ad = _va_ad(b)

    # Heavy bolted floor catapult anchor base + Tier-3 recessed hex-bolt floor tie-down plates!
    b.chamfer_box((0.0, -0.12, 0.032), (0.56, 0.72, 0.064), cut=0.035, mat="va_int_frame_carbon", bucket="heavy")
    t3.add_recessed_hex_bolt_plate(
        ad, center=(0.0, -0.12, 0.064), width=0.46, height=0.58, thick=0.014,
        cols=2, rows=3, bolt_r=0.009, plate_mat="gunmetal", bolt_mat="brass",
    )
    for sx in (-1.0, 1.0):
        t3.add_gusset_bracket_rib(
            ad, center=(sx * 0.22, -0.10, 0.064), length=0.16, height=0.18, thick=0.018,
            flange_w=0.044, lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5),
            mat="gunmetal", flange_mat="dark", bolt_mat="brass",
        )

    # Sculpted zero-G shock-absorbing seat pan base cradle (low-slung fighter tub!)
    b.chamfer_box((0.0, 0.04, 0.25), (0.54, 0.56, 0.14), cut=0.04, mat="va_hull_stealth_carbon", bucket="heavy")
    b.chamfer_box((0.0, 0.08, 0.34), (0.56, 0.56, 0.065), cut=0.045, mat="va_hull_obsidian_slate", bucket="plate")
    # Tier-3 Tufted dark alcantara thigh/seat pan cushion tilted slightly back (+8 deg) for high-G support!
    t3.add_tufted_bolster_cushion(
        ad, center=(0.0, 0.09, 0.405), width=0.48, depth=0.48, thick=0.088, bolster_h=0.044,
        tufts_x=3, tufts_y=2, rot=(math.radians(+8.0), 0.0, 0.0),
        cushion_mat="fabric", welt_mat="accent_blue", button_mat="frame",
    )
    t3.add_tufted_bolster_cushion(
        ad, center=(0.0, 0.31, 0.37), width=0.44, depth=0.14, thick=0.065, bolster_h=0.018,
        tufts_x=3, tufts_y=1, cushion_mat="va_alcantara_stitch", welt_mat="dark", button_mat="brass",
    )
    # Secondary lower center-knee yellow-gold & black fighter ejection pull loop!
    b.torus((0.0, 0.36, 0.34), 0.046, 0.011, "va_hazard_gold", major_segs=18, minor_segs=10, rot=(0.50, 0.0, 0.0))
    b.torus((0.0, 0.36, 0.34), 0.046, 0.012, "va_armor_ram_dark", major_segs=8, minor_segs=8, rot=(0.50, 0.0, 0.20))

    # === 30-DEGREE RECLINED ZERO-G STEALTH FIGHTER BACKREST, RAILS & HEADREST ===
    recline = math.radians(+30.0)
    b.push_tr((0.0, -0.18, 0.36), (recline, 0.0, 0.0))

    # Twin forged titanium rocket-catapult side guide rails + Tier-3 telescoping chrome actuators & rivet strips!
    for sx in (-0.25, 0.25):
        b.chamfer_box((sx, -0.075, 0.48), (0.056, 0.085, 1.06), cut=0.012, mat="va_hull_titanium_silver", bucket="mech")
        b.box((sx, -0.075, 0.48), (0.022, 0.095, 0.98), "va_int_frame_carbon", bucket="fine")
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(sx * 1.12, -0.06, 0.02), p1=(sx * 1.12, -0.04, 0.56), barrel_r=0.020,
            extend_frac=0.48, stages=2, barrel_mat="hull", collar_mat="accent", rod_mat="chrome",
        )
        t3.add_rivet_seam_strip(
            ad, p0=(sx, -0.118, 0.06), p1=(sx, -0.118, 0.92),
            width=0.036, thick=0.007, pitch=0.10, rivet_r=0.004, up=(0.0, -1.0, 0.0),
            strip_mat="frame", rivet_mat="brass",
        )
    # Solid stealth rocket-motor pack canister w/ machined anchor nozzle collar + rear braided OBOGS umbilical loom!
    b.cylinder((0.0, -0.10, 0.36), 0.088, 0.62, "va_hull_obsidian_slate", segs=20, bucket="smooth")
    t3.add_machined_anchor_flange(
        ad, center=(0.0, -0.10, 0.06), outer_r=0.105, inner_r=0.062, height=0.058,
        bolt_count=8, gusset_count=4, mat="va_titanium_heatblued", bolt_mat="chrome",
    )
    b.ring((0.0, -0.10, 0.52), 0.094, 0.086, 0.036, "va_accent_crimson", segs=20, bucket="fine")
    t3.add_braided_hose_loom(
        ad, p0=(-0.18, -0.08, 0.14), p1=(-0.22, -0.14, 0.36),
        p2=(-0.20, -0.14, 0.58), p3=(-0.16, -0.04, 0.72),
        radius=0.011, strands=2, segs=16, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )

    # Tapered sculptural stealth carbon backrest shell
    back_secs = [
        [(-0.22, -0.045, 0.00), (0.22, -0.045, 0.00), (0.25, 0.035, 0.00), (-0.25, 0.035, 0.00)],
        [(-0.20, -0.050, 0.24), (0.20, -0.050, 0.24), (0.24, 0.035, 0.24), (-0.24, 0.035, 0.24)],
        [(-0.27, -0.050, 0.56), (0.27, -0.050, 0.56), (0.30, 0.045, 0.56), (-0.30, 0.045, 0.56)],
        [(-0.21, -0.040, 0.74), (0.21, -0.040, 0.74), (0.23, 0.035, 0.74), (-0.23, 0.035, 0.74)],
    ]
    b.loft_sections(back_secs, mat="va_hull_stealth_carbon", bucket="plate")

    # Multi-zone TUFTED dark alcantara lumbar, spine & sculpted lateral G-bolsters!
    t3.add_tufted_bolster_cushion(
        ad, center=(0.0, 0.065, 0.20), width=0.38, depth=0.28, thick=0.076, bolster_h=0.032,
        tufts_x=2, tufts_y=2, rot=(math.pi * 0.5, 0.0, 0.0),
        cushion_mat="fabric", welt_mat="accent_blue", button_mat="frame",
    )
    t3.add_tufted_bolster_cushion(
        ad, center=(0.0, 0.068, 0.48), width=0.44, depth=0.32, thick=0.082, bolster_h=0.044,
        tufts_x=3, tufts_y=2, rot=(math.pi * 0.5, 0.0, 0.0),
        cushion_mat="va_alcantara_stitch", welt_mat="accent_blue", button_mat="brass",
    )
    for sx in (-1.0, 1.0):
        b.contoured_cushion((sx * 0.24, 0.095, 0.38), width=0.10, depth=0.52, thick=0.068, bolster_h=0.012,
                            mat="va_alcantara_dark", rot=(math.pi * 0.5, 0.0, sx * -0.48))
        b.box((sx * 0.285, 0.045, 0.46), (0.016, 0.042, 0.34), "va_accent_cobalt", bucket="fine", rot=(0.0, 0.0, sx * -0.35))

    # SCULPTED AERODYNAMIC ARMORED TITANIUM HEADREST + EJECTION DECALS + TWIN OVERHEAD PULL HANDLES!
    head_secs = [
        [(-0.12, -0.035, 0.74), (0.12, -0.035, 0.74), (0.15, 0.055, 0.74), (-0.15, 0.055, 0.74)],
        [(-0.16, -0.025, 0.87), (0.16, -0.025, 0.87), (0.19, 0.075, 0.87), (-0.19, 0.075, 0.87)],
        [(-0.11, -0.010, 1.01), (0.11, -0.010, 1.01), (0.13, 0.065, 1.01), (-0.13, 0.065, 1.01)],
    ]
    b.loft_sections(head_secs, mat="va_hull_titanium_silver", bucket="plate")
    t3.add_tufted_bolster_cushion(
        ad, center=(0.0, 0.078, 0.88), width=0.22, depth=0.19, thick=0.055, bolster_h=0.024,
        tufts_x=2, tufts_y=1, rot=(math.pi * 0.5, 0.0, 0.0),
        cushion_mat="fabric", welt_mat="dark", button_mat="frame",
    )
    for sx in (-1.0, 1.0):
        b.push_tr((sx * 0.168, 0.095, 0.89), (0.0, 0.0, sx * -0.32))
        b.chamfer_box((0.0, 0.0, 0.0), (0.036, 0.13, 0.18), cut=0.012, mat="va_hull_stealth_carbon", bucket="mech")
        b.box((sx * 0.019, 0.0, 0.062), (0.006, 0.105, 0.018), "va_accent_gold", bucket="fine")
        b.stencil_quad((sx * 0.021, 0.0, 0.004), 0.100, 0.056, region="ejection_seat", facing="+X" if sx > 0 else "-X")
        b.pop_xform()

    # TWIN ICONIC OVERHEAD HIGH-VIS GOLD & BLACK EJECTION PULL HANDLES ABOVE HEADREST!
    for sx in (-0.078, +0.078):
        b.cylinder((sx, 0.045, 1.01), 0.022, 0.045, "va_hull_obsidian_slate", segs=12, bucket="fine")
        b.torus((sx, 0.068, 1.075), 0.046, 0.012, "va_hazard_gold", major_segs=20, minor_segs=10, rot=(math.pi * 0.42, 0.0, 0.0))
        b.box((sx, 0.092, 1.115), (0.022, 0.026, 0.024), "va_armor_ram_dark", bucket="fine")
        b.box((sx, 0.048, 1.115), (0.022, 0.026, 0.024), "va_accent_crimson", bucket="fine")

    # 5-point cobalt & gold flight harness straps + machined quick-release titanium chest buckle & D-ring adjusters!
    for sx in (-1.0, 1.0):
        b.box((sx * 0.11, 0.102, 0.68), (0.052, 0.016, 0.028), "va_titanium_bare", bucket="fine")
        b.beam((sx * 0.11, 0.112, 0.68), (sx * 0.058, 0.142, 0.28), 0.044, 0.012, "va_accent_cobalt", bucket="fine")
        b.box((sx * 0.090, 0.126, 0.50), (0.048, 0.016, 0.036), "va_accent_gold", bucket="fine")
        b.ring((sx * 0.102, 0.120, 0.61), 0.024, 0.015, 0.010, "va_titanium_bare", segs=14, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        ad.hex_bolt_raw((sx * 0.11, 0.110, 0.68), rot=(-math.pi * 0.5, 0.0, 0.0), radius=0.006, height=0.006, mat="chrome", washer_mat="dark")
    b.cylinder((0.0, 0.152, 0.27), 0.040, 0.024, "va_titanium_bare", segs=16, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, 0.158, 0.27), 0.044, 0.034, 0.014, "va_gold_busbar", segs=16, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((0.0, 0.165, 0.27), 0.022, 0.012, "va_accent_crimson", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.pop_xform()

    # Side armored pelvic/hip cockpit bolster fins + survival pack compression latches!
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 0.29, 0.06, 0.45), (0.048, 0.44, 0.15), cut=0.018, mat="va_hull_stealth_carbon", bucket="mech")
        b.box((sx * 0.316, 0.06, 0.46), (0.008, 0.36, 0.020), "va_accent_gold", bucket="fine")
        t3.add_compression_latch_handle(
            ad, center=(sx * 0.305, 0.10, 0.25), width=0.095, height=0.11, depth=0.026,
            rot=(0.0, 0.0, sx * math.pi * 0.5), housing_mat="dark", paddle_mat="hazard", pin_mat="chrome",
        )


def build_va_cockpit_sidestick_hotas(b: VardaKitBuilder) -> None:
    """20. Ergonomic F-22/F-35 side-mounted force-sensing flight stick + left split stealth throttle on titanium armrests."""
    ad = _va_ad(b)

    # Twin angled ergonomic titanium side-console armrest pods (Left X=-0.38 throttle, Right X=+0.38 sidestick!)
    for sx in (-1.0, 1.0):
        px = sx * 0.38
        b.push_tr((px, 0.0, 0.0), (0.0, sx * math.radians(6.0), sx * math.radians(-5.0)))
        b.chamfer_box((0.0, -0.04, 0.30), (0.20, 0.54, 0.56), cut=0.030, mat="va_int_frame_carbon", bucket="heavy")
        b.chamfer_box((0.0, -0.04, 0.59), (0.19, 0.52, 0.036), cut=0.016, mat="va_hull_titanium_silver", bucket="plate")
        t3.add_tufted_bolster_cushion(
            ad, center=(0.0, -0.18, 0.625), width=0.14, depth=0.22, thick=0.044, bolster_h=0.010,
            tufts_x=1, tufts_y=2, cushion_mat="fabric", welt_mat="accent_blue", button_mat="frame",
        )
        # Tier-3 Side-Console Avionics Louvers, Bolted Service Plates & Fly-by-Wire Looms!
        t3.add_angled_louver_vent_grille(
            ad, center=(sx * 0.098, -0.04, 0.28), width=0.34, height=0.18, depth=0.026,
            blade_count=6, angle_deg=30.0, rot=(0.0, 0.0, sx * math.pi * 0.5),
            frame_mat="dark", blade_mat="gunmetal", bolt_mat="brass",
        )
        t3.add_recessed_hex_bolt_plate(
            ad, center=(-sx * 0.098, -0.04, 0.28), width=0.34, height=0.24, thick=0.014,
            cols=2, rows=2, bolt_r=0.007, rot=(0.0, -sx * math.pi * 0.5, 0.0),
            plate_mat="gunmetal", bolt_mat="brass",
        )
        t3.add_braided_hose_loom(
            ad, p0=(0.0, +0.16, 0.44), p1=(sx * 0.05, +0.20, 0.30),
            p2=(sx * 0.05, +0.19, 0.16), p3=(0.0, +0.15, 0.08),
            radius=0.011, strands=2, segs=14, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
        b.box((-sx * 0.096, 0.0, 0.58), (0.010, 0.44, 0.012), "va_emi_ice_cyan", bucket="raw")
        b.pop_xform()

    # === RIGHT SIDE (X=+0.38): F-22/F-35 FORCE-SENSING ERGONOMIC SIDESTICK ===
    sx = 0.38
    t3.add_machined_anchor_flange(
        ad, center=(sx, 0.08, 0.608), outer_r=0.072, inner_r=0.046, height=0.026,
        bolt_count=6, gusset_count=0, mat="brass", bolt_mat="chrome",
    )
    boot_prof = [(0.050, 0.0), (0.044, 0.016), (0.052, 0.032), (0.040, 0.048), (0.046, 0.062), (0.032, 0.076), (0.020, 0.088)]
    b.lathe(boot_prof, center=(sx, 0.08, 0.62), segs=22, mat="va_hose_rubber", bucket="smooth", closed=False)
    b.push_tr((sx, 0.08, 0.705), (math.radians(12.0), math.radians(-10.0), math.radians(-12.0)))
    def _grip_ring(z: float, rx: float, ry_b: float, ry_f: float) -> list[tuple[float, float, float]]:
        return [
            (-rx * 0.65, -ry_b, z), (0.0, -ry_b * 1.12, z), (+rx * 0.65, -ry_b, z), (+rx, 0.0, z),
            (+rx * 0.72, +ry_f, z), (0.0, +ry_f * 1.10, z), (-rx * 0.72, +ry_f, z), (-rx, 0.0, z),
        ]
    grip_secs = [
        _grip_ring(0.000, 0.017, 0.019, 0.021),
        _grip_ring(0.042, 0.021, 0.025, 0.027),
        _grip_ring(0.090, 0.018, 0.021, 0.024),
        _grip_ring(0.140, 0.023, 0.027, 0.031),
        _grip_ring(0.180, 0.025, 0.029, 0.033),
        _grip_ring(0.208, 0.020, 0.022, 0.025),
    ]
    b.loft_sections(grip_secs, mat="va_hose_rubber", bucket="smooth")
    b.chamfer_box((0.022, -0.008, 0.032), (0.034, 0.056, 0.016), cut=0.006, mat="va_hull_titanium_silver", bucket="fine")
    b.chamfer_box((0.0, 0.004, 0.206), (0.044, 0.052, 0.024), cut=0.008, mat="va_hull_stealth_carbon", bucket="fine")
    b.box((0.0, 0.036, 0.130), (0.013, 0.028, 0.036), "va_accent_crimson", bucket="fine", rot=(-0.35, 0.0, 0.0))
    b.box((0.0, 0.030, 0.046), (0.011, 0.024, 0.036), "va_titanium_bare", bucket="fine")
    b.cylinder((-0.012, -0.008, 0.224), 0.012, 0.016, "va_titanium_bare", segs=12, bucket="fine")
    b.cylinder((-0.012, -0.008, 0.234), 0.015, 0.006, "va_accent_gold", segs=8, bucket="fine")
    b.cylinder((0.014, 0.008, 0.224), 0.009, 0.014, "va_emi_red", segs=12, bucket="raw")
    b.cylinder((-0.024, 0.006, 0.168), 0.010, 0.014, "va_emi_ice_cyan", segs=12, bucket="raw", rot=(0.0, -math.pi * 0.5, 0.0))
    b.pop_xform()
    # Compact tactical weapons/IFF keypad & breaker bank right behind sidestick
    t3.add_keypad_access_terminal(
        ad, center=(sx, -0.03, 0.616), width=0.12, height=0.14, depth=0.024,
        rot=(-math.pi * 0.5, 0.0, 0.0), housing_mat="gunmetal", recess_mat="dark",
        key_mat="frame", scan_mat="emi_cyan", status_mat="emi_green",
    )

    # === LEFT SIDE (X=-0.38): SPLIT TWIN-ENGINE STEALTH THROTTLE QUADRANT ===
    tx = -0.38
    for ox in (-0.058, 0.058):
        b.box((tx + ox, 0.06, 0.635), (0.018, 0.28, 0.062), "va_hull_stealth_carbon", bucket="mech")
    b.box((tx + 0.072, 0.04, 0.630), (0.010, 0.14, 0.010), "va_emi_ice_cyan", bucket="raw")
    b.box((tx + 0.072, 0.13, 0.630), (0.010, 0.05, 0.010), "va_emi_gold", bucket="raw")
    b.box((tx + 0.072, 0.17, 0.630), (0.010, 0.036, 0.012), "va_emi_red", bucket="raw")
    for side_i, (ox, ang_d) in enumerate(((-0.026, 20.0), (+0.026, 24.0))):
        b.push_tr((tx + ox, 0.04, 0.63), (math.radians(-ang_d), 0.0, 0.0))
        b.box((0.0, 0.0, 0.082), (0.018, 0.036, 0.16), "va_hull_titanium_silver", bucket="mech")
        b.chamfer_box((0.0, 0.016, 0.168), (0.045, 0.084, 0.044), cut=0.012, mat="va_armor_ram_dark", bucket="plate")
        b.box((0.0, 0.056, 0.168), (0.034, 0.012, 0.020), "va_accent_gold" if side_i == 0 else "va_emi_ice_cyan", bucket="fine")
        b.cylinder(((-0.022 if side_i == 0 else 0.022), 0.016, 0.172), 0.008, 0.014, "va_titanium_bare", segs=10, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        b.pop_xform()
    b.cylinder((tx - 0.105, 0.04, 0.63), 0.026, 0.024, "va_gold_busbar", segs=16, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    # Tier-3 Guarded EMCON / Stealth-Bay arming toggle breaker panel
    t3.add_industrial_toggle_breaker_panel(
        ad, center=(tx, -0.04, 0.616), width=0.14, height=0.12, depth=0.026,
        cols=3, rows=1, rot=(-math.pi * 0.5, 0.0, 0.0),
        panel_mat="dark", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_cyan",
    )


def build_va_cockpit_holo_hud_dash(b: VardaKitBuilder) -> None:
    """21. Sleek wraparound 3-screen curved panoramic fighter MFD dash + open titanium holo HUD hoop (ZERO glass!)."""
    ad = _va_ad(b)

    # Tight aerodynamic stealth fighter nose bulkhead & sculpted lower coaming (pilot faces +Y; dash faces -Y!)
    b.chamfer_box((0.0, 0.22, 0.40), (1.02, 0.44, 0.80), cut=0.055, mat="va_int_frame_carbon", bucket="heavy")

    # Ultra-low-drag faceted matte-carbon anti-glare top dash brow (Z <= 0.965 m -> ZERO sightline block!)
    glare_secs = [
        [(-0.68, -0.08, 0.90), (0.68, -0.08, 0.90), (0.64, -0.08, 0.945), (-0.64, -0.08, 0.945)],
        [(-0.74,  0.14, 0.91), (0.74,  0.14, 0.91), (0.68,  0.14, 0.965), (-0.68,  0.14, 0.965)],
        [(-0.60,  0.44, 0.84), (0.60,  0.44, 0.84), (0.54,  0.44, 0.905), (-0.54,  0.44, 0.905)],
    ]
    b.loft_sections(glare_secs, mat="va_armor_ram_dark", bucket="plate")
    # Recessed Tier-3 aerodynamic windscreen defrost louver vents & thin gold brow trim
    for vx in (-0.38, 0.38):
        t3.add_angled_louver_vent_grille(
            ad, center=(vx, 0.22, 0.952), width=0.26, height=0.10, depth=0.022,
            blade_count=5, angle_deg=34.0, rot=(-math.pi * 0.5, 0.0, 0.0),
            frame_mat="dark", blade_mat="frame", bolt_mat="brass",
        )
    b.box((0.0, -0.082, 0.922), (1.12, 0.008, 0.010), "va_accent_gold", bucket="fine")

    # === OPEN TITANIUM HOLOGRAPHIC HUD HOOP + TIER-3 OPAQUE PROJECTOR EMITTER LENS (ZERO GLASS!) ===
    b.chamfer_box((0.0, 0.06, 0.975), (0.28, 0.22, 0.052), cut=0.016, mat="va_hull_stealth_carbon", bucket="mech")
    t3.add_holo_projector_emitter_lens(
        ad, center=(0.0, 0.03, 0.985), radius=0.072, height=0.042,
        housing_mat="gunmetal", baffle_mat="dark", ring_mat="frame", emitter_mat="emi_green",
    )
    # Twin razor-swept titanium HUD combiner support arms tilted aft at -30 deg (OPEN aperture — ZERO opaque/glass pane!)
    for sx in (-1.0, 1.0):
        b.beam((sx * 0.145, 0.02, 0.995), (sx * 0.155, 0.15, 1.255), 0.011, 0.014, "va_hull_titanium_silver", bucket="fine")
    b.beam((-0.155, 0.15, 1.255), (+0.155, 0.15, 1.255), 0.009, 0.010, "va_hull_titanium_silver", bucket="fine")
    # Crisp glowing emerald-green/cyan holographic fighter HUD targeting reticle projected cleanly inside open hoop!
    b.push_tr((0.0, 0.088, 1.130), (math.radians(-28.0), 0.0, 0.0))
    b.ring((0.0, -0.004, 0.00), 0.026, 0.022, 0.003, "va_emi_hud_green", segs=24, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    for sx in (-1.0, 1.0):
        b.box((sx * 0.044, -0.004, 0.00), (0.032, 0.003, 0.004), "va_emi_hud_green", bucket="raw")
    b.box((0.0, -0.004, 0.034), (0.004, 0.003, 0.018), "va_emi_hud_green", bucket="raw")
    for sx in (-1.0, 1.0):
        b.box((sx * 0.082, -0.004, 0.00), (0.034, 0.003, 0.003), "va_emi_ice_cyan", bucket="raw")
        b.box((sx * 0.068, -0.004, +0.046), (0.028, 0.003, 0.003), "va_emi_hud_green", bucket="raw")
        b.box((sx * 0.068, -0.004, -0.046), (0.028, 0.003, 0.003), "va_emi_gold", bucket="raw")
    b.box((0.0, -0.004, +0.092), (0.175, 0.003, 0.003), "va_emi_hud_green", bucket="raw")
    for hx in (-0.072, -0.036, 0.0, 0.036, 0.072):
        b.box((hx, -0.004, +0.086), (0.003, 0.003, 0.012), "va_emi_hud_green", bucket="raw")
    b.ring((0.045, -0.004, 0.042), 0.016, 0.013, 0.003, "va_emi_red", segs=4, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    for sx in (-1.0, 1.0):
        b.box((sx * 0.118, -0.004, 0.0), (0.003, 0.003, 0.145), "va_emi_ice_cyan", bucket="raw")
    b.pop_xform()

    # === WRAPAROUND 3-SCREEN RECESSED ANGULAR HOODED PANORAMIC FIGHTER MFD DASH ===
    mfd_specs = [
        (-0.46, -0.10, 0.74, 0.36, 0.24, "stealth_sig", +0.34, -0.24),
        ( 0.00, -0.03, 0.76, 0.48, 0.25, "fighter_hud",  0.00, -0.24),
        (+0.46, -0.10, 0.74, 0.36, 0.24, "ewar_radar",  -0.34, -0.24),
    ]
    for mx, my, mz, mw, mh, tile, yaw, tilt in mfd_specs:
        b.push_tr((mx, my, mz), (tilt, 0.0, yaw))
        t3.add_recessed_mfd_bezel_screen(
            ad, center=(0.0, 0.012, 0.0), width=mw + 0.044, height=mh + 0.052, depth=0.050,
            tile=tile, hood_depth=0.024,
            bezel_mat="hull", recess_mat="dark", key_mat="frame", led_mat="emi_cyan",
        )
        b.pop_xform()

    # Lower central compact weapons/EMCON UFCP recessed MFD + keypad!
    b.push_tr((0.0, -0.10, 0.56), (-0.30, 0.0, 0.0))
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(0.0, 0.010, 0.0), width=0.44, height=0.15, depth=0.048,
        tile="master_caution", hood_depth=0.018,
        bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_amber",
    )
    b.pop_xform()

    # Compact angled stealth knee consoles w/ guarded breaker banks, tactile keypad, rudder dampers & avionics looms!
    for sx in (-1.0, 1.0):
        b.push_tr((sx * 0.56, -0.28, 0.44), (0.0, 0.0, sx * -0.44))
        b.chamfer_box((0.0, 0.0, 0.0), (0.30, 0.40, 0.48), cut=0.026, mat="va_int_frame_carbon", bucket="heavy")
        b.box((0.0, 0.0, 0.25), (0.26, 0.36, 0.026), "va_hull_obsidian_slate", bucket="plate")
        t3.add_industrial_toggle_breaker_panel(
            ad, center=(0.0, -0.02, 0.268), width=0.22, height=0.16, depth=0.030,
            cols=4, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0),
            panel_mat="dark", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_cyan",
        )
        t3.add_keypad_access_terminal(
            ad, center=(0.0, +0.10, 0.268), width=0.14, height=0.12, depth=0.024,
            rot=(-math.pi * 0.5, 0.0, 0.0), housing_mat="gunmetal", recess_mat="dark",
            key_mat="frame", scan_mat="emi_cyan", status_mat="emi_green",
        )
        t3.add_angled_louver_vent_grille(
            ad, center=(-sx * 0.148, 0.0, -0.04), width=0.28, height=0.20, depth=0.026,
            blade_count=5, angle_deg=30.0, rot=(0.0, 0.0, -sx * math.pi * 0.5),
            frame_mat="dark", blade_mat="gunmetal", bolt_mat="brass",
        )
        b.pop_xform()
    b.tube((-0.28, -0.06, 0.48), (-0.28, -0.16, 0.51), 0.008, "va_chrome_rod", segs=10)
    b.cylinder((-0.28, -0.17, 0.51), 0.022, 0.014, "va_hazard_gold", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    # Machined fighter rudder pedals w/ telescoping hydraulic yaw dampers + under-dash cable looms!
    for rx in (-0.19, 0.19):
        b.box((rx, 0.08, 0.16), (0.10, 0.024, 0.18), "va_hull_titanium_silver", bucket="mech", rot=(0.35, 0.0, 0.0))
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(rx, 0.28, 0.26), p1=(rx, 0.09, 0.17), barrel_r=0.014,
            extend_frac=0.45, stages=1, barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome",
        )
        t3.add_braided_hose_loom(
            ad, p0=(rx * 1.4, 0.18, 0.44), p1=(rx * 1.7, 0.12, 0.28),
            p2=(rx * 1.6, 0.16, 0.14), p3=(rx * 1.2, 0.24, 0.08),
            radius=0.012, strands=2, segs=14, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )


def build_va_cockpit_flush_canopy_arch(b: VardaKitBuilder) -> None:
    """22. Ultra-low-drag faceted stealth canopy structural arch frame w/ jettison latches & actuators (ZERO glass!)."""
    ad = _va_ad(b)

    sill_l = [(-0.82, -0.96, 0.00), (-0.78, -0.06, 0.00), (-0.64, 0.98, 0.02)]
    sill_r = [(+0.82, -0.96, 0.00), (+0.78, -0.06, 0.00), (+0.64, 0.98, 0.02)]
    chine_l = [(-0.68, -0.96, 0.50), (-0.62, -0.02, 0.54), (-0.44, 1.02, 0.12)]
    chine_r = [(+0.68, -0.96, 0.50), (+0.62, -0.02, 0.54), (+0.44, 1.02, 0.12)]
    crown_l = [(-0.34, -0.96, 0.86), (-0.30, -0.04, 0.96), (-0.18, 1.06, 0.18)]
    crown_r = [(+0.34, -0.96, 0.86), (+0.30, -0.04, 0.96), (+0.18, 1.06, 0.18)]

    rear_arch = [(-0.82, -0.96, 0.00), (-0.68, -0.96, 0.50), (-0.34, -0.96, 0.86),
                 (+0.34, -0.96, 0.86), (+0.68, -0.96, 0.50), (+0.82, -0.96, 0.00)]
    for i in range(len(rear_arch) - 1):
        b.beam(rear_arch[i], rear_arch[i + 1], 0.092, 0.12, "va_hull_stealth_carbon", bucket="heavy")
        b.beam(rear_arch[i], rear_arch[i + 1], 0.044, 0.132, "va_hull_titanium_silver", bucket="fine")

    for rail, w_r in ((sill_l, 0.068), (sill_r, 0.068), (chine_l, 0.036), (chine_r, 0.036), (crown_l, 0.032), (crown_r, 0.032)):
        for i in range(len(rail) - 1):
            b.beam(rail[i], rail[i + 1], w_r, w_r * 0.90, "va_hull_stealth_carbon", bucket="heavy")
            b.beam(rail[i], rail[i + 1], w_r * 0.42, w_r * 1.05, "va_hull_titanium_silver", bucket="fine")
    for p0, p1 in ((sill_l[-1], chine_l[-1]), (chine_l[-1], crown_l[-1]), (crown_l[-1], crown_r[-1]),
                   (crown_r[-1], chine_r[-1]), (chine_r[-1], sill_r[-1])):
        b.beam(p0, p1, 0.052, 0.056, "va_hull_stealth_carbon", bucket="heavy")

    # Sleek rear aerodynamic stealth dorsal spine blend + electric-cobalt & gold squadron stripe + rivet seam!
    b.loft_sections([
        [(-0.36, -1.04, 0.86), (0.36, -1.04, 0.86), (0.28, -1.04, 0.94), (-0.28, -1.04, 0.94)],
        [(-0.32, -0.06, 0.96), (0.32, -0.06, 0.96), (0.24, -0.06, 1.03), (-0.24, -0.06, 1.03)],
    ], mat="va_hull_obsidian_slate", bucket="plate")
    b.box((0.0, -0.55, 0.99), (0.095, 0.92, 0.020), "va_accent_gold", bucket="fine", rot=(0.10, 0.0, 0.0))
    for sx in (-0.12, 0.12):
        b.box((sx, -0.55, 0.985), (0.035, 0.92, 0.016), "va_accent_cobalt", bucket="fine", rot=(0.10, 0.0, 0.0))
        t3.add_rivet_seam_strip(
            ad, p0=(sx * 2.0, -0.98, 0.90), p1=(sx * 1.8, -0.10, 0.99),
            width=0.034, thick=0.007, pitch=0.11, rivet_r=0.004, up=(0.0, 0.0, 1.0),
            strip_mat="frame", rivet_mat="brass",
        )

    # Solid lower armored cockpit sill cheeks, Tier-3 canopy jettison compression latches, hinges, pistons & looms!
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 0.79, -0.34, 0.065), (0.075, 1.12, 0.13), cut=0.016, mat="va_hull_stealth_carbon", bucket="mech")
        b.box((sx * 0.83, -0.34, 0.065), (0.008, 1.00, 0.022), "va_accent_gold", bucket="fine")
        t3.add_rivet_seam_strip(
            ad, p0=(sx * 0.81, -0.86, 0.128), p1=(sx * 0.76, +0.18, 0.128),
            width=0.038, thick=0.007, pitch=0.11, rivet_r=0.004, up=(0.0, 0.0, 1.0),
            strip_mat="frame", rivet_mat="brass",
        )
        t3.add_compression_latch_handle(
            ad, center=(sx * 0.75, -0.14, 0.10), width=0.11, height=0.09, depth=0.028,
            rot=(0.0, 0.0, sx * math.pi * 0.5), housing_mat="dark", paddle_mat="accent_red", pin_mat="chrome",
        )
        t3.add_hinge_knuckle_pin(
            ad, center=(sx * 0.74, -0.94, 0.14), length=0.18, leaf_w=0.048, leaf_t=0.010,
            knuckle_r=0.013, knuckles=5, rot=(0.0, math.pi * 0.5, 0.0), mat="gunmetal", pin_mat="chrome",
        )
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(sx * 0.72, -0.92, 0.08), p1=(sx * 0.62, -0.88, 0.54), barrel_r=0.018,
            extend_frac=0.45, stages=2, barrel_mat="hull", collar_mat="accent", rod_mat="chrome",
        )
        t3.add_braided_hose_loom(
            ad, p0=(sx * 0.68, -0.90, 0.14), p1=(sx * 0.60, -0.90, 0.44),
            p2=(sx * 0.46, -0.90, 0.68), p3=(sx * 0.28, -0.90, 0.84),
            radius=0.012, strands=2, segs=16, ring_segs=8, n_clamps=3,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
        b.grab_handle((sx * 0.62, -0.74, 0.44), length=0.22, standoff=0.032, radius=0.009, mat="va_hull_obsidian_slate", base_mat="va_int_frame_carbon",
                      rot=(0.0, sx * -0.68, math.pi * 0.5))
        b.stencil_quad((sx * 0.834, -0.36, 0.078), 0.34, 0.090, region="rescue_canopy", facing="+X" if sx > 0 else "-X")


def build_va_cockpit_avionics_firewall(b: VardaKitBuilder) -> None:
    """23. Detailed sculpted rear cockpit pressure bulkhead behind ejection seat w/ breakers, O2 manifold & MFD."""
    ad = _va_ad(b)

    fw_pts = [(-0.74, 0.0), (0.74, 0.0), (0.78, 0.68), (0.64, 1.16), (0.34, 1.48), (-0.34, 1.48), (-0.64, 1.16), (-0.78, 0.68)]
    b.extrude_poly(fw_pts, 0.24, axis="Y", center=(0.0, 0.0, 0.0), mat="va_int_frame_carbon", bucket="heavy")
    for sx in (-0.23, 0.23):
        b.chamfer_box((sx, 0.14, 0.74), (0.085, 0.09, 1.24), cut=0.018, mat="va_hull_titanium_silver", bucket="mech")
        b.box((sx, 0.188, 0.74), (0.022, 0.018, 1.12), "va_accent_gold", bucket="fine")
        t3.add_rivet_seam_strip(
            ad, p0=(sx, 0.185, 0.18), p1=(sx, 0.185, 1.28),
            width=0.038, thick=0.007, pitch=0.12, rivet_r=0.004, up=(0.0, 1.0, 0.0),
            strip_mat="frame", rivet_mat="brass",
        )
    # Recessed center cockpit avionics MFD (`engine_diag`), heatsink & VARDA serial plaque!
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(0.0, 0.150, 1.08), width=0.34, height=0.24, depth=0.052,
        tile="engine_diag", hood_depth=0.024, rot=(0.0, 0.0, math.pi),
        bezel_mat="gunmetal", recess_mat="dark", key_mat="frame", led_mat="emi_cyan",
    )
    b.status_bar_leds((0.0, 0.164, 0.91), width=0.26, height=0.026, segments=6, lit_count=6, glow_mat="va_emi_ice_cyan", rot=(0.0, 0.0, math.pi))
    b.stencil_quad((0.0, 0.164, 0.76), 0.30, 0.095, region="varda_badge", facing="+Y")
    t3.add_cooling_fin_heatsink_block(
        ad, center=(0.0, 0.145, 0.44), width=0.34, depth=0.075, height=0.36, fin_count=12,
        rot=(0.0, 0.0, math.pi), fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
    )

    # Left flank (X=-0.48): Tier-3 guarded circuit-breaker bank + IFF crypto keypad + cable gland junction!
    t3.add_industrial_toggle_breaker_panel(
        ad, center=(-0.48, 0.155, 0.96), width=0.32, height=0.24, depth=0.044,
        cols=5, rows=2, rot=(0.0, 0.0, math.pi),
        panel_mat="dark", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_green",
    )
    t3.add_keypad_access_terminal(
        ad, center=(-0.48, 0.155, 0.68), width=0.16, height=0.22, depth=0.042,
        rot=(0.0, 0.0, math.pi), housing_mat="gunmetal", recess_mat="dark",
        key_mat="frame", scan_mat="emi_cyan", status_mat="emi_green",
    )
    t3.add_cable_gland_junction_box(
        ad, center=(-0.48, 0.155, 0.34), width=0.24, height=0.18, depth=0.075,
        glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi),
        box_mat="hull", lid_mat="gunmetal", gland_mat="brass", led_mat="emi_amber",
    )

    # Right flank (X=+0.48): Coiled pilot OBOGS Oxygen Hose Reel + flanged elbow, shutoff handwheel & braided loom!
    b.chamfer_box((0.48, 0.135, 0.86), (0.34, 0.065, 0.44), cut=0.020, mat="va_hull_stealth_carbon", bucket="mech", axis="Y")
    b.cylinder((0.48, 0.18, 0.84), 0.115, 0.075, "va_hull_obsidian_slate", segs=22, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
    b.helical_coil((0.48, 0.185, 0.84), coil_r=0.095, height=0.055, turns=3.2, tube_r=0.013, mat="va_hose_rubber", rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_rotary_handwheel_valve(
        ad, center=(0.48, 0.172, 0.84), radius=0.064, spokes=5, stem_h=0.048,
        rot=(-math.pi * 0.5, 0.0, 0.0), wheel_mat="accent", body_mat="gunmetal",
        stem_mat="chrome", nut_mat="brass",
    )
    t3.add_braided_hose_loom(
        ad, p0=(0.48, 0.19, 0.74), p1=(0.56, 0.24, 0.62),
        p2=(0.44, 0.26, 0.50), p3=(0.32, 0.20, 0.54),
        radius=0.012, strands=2, segs=18, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )
    t3.add_flanged_pipe_elbow_manifold(
        ad, center=(0.48, 0.16, 0.34), pipe_r=0.028, bend_r=0.09, angle_deg=90.0, bolt_count=6,
        rot=(0.0, 0.0, math.pi), pipe_mat="va_pipe_coolant_cyan", flange_mat="gunmetal", bolt_mat="brass",
    )
    b.pressure_gauge((0.48, 0.175, 1.02), radius=0.044, glow_mat="va_emi_hud_green", rot=(-math.pi * 0.5, 0.0, 0.0))

    # Overhead indirect stealth cockpit dome light strip + armored dorsal cable pass-throughs
    b.box((0.0, 0.13, 1.38), (0.54, 0.032, 0.022), "va_emi_ice_cyan", bucket="raw")
    for sx, pmat in ((-0.46, "va_pipe_power_gold"), (0.46, "va_pipe_coolant_cyan")):
        b.tube((sx, 0.14, 0.14), (sx, 0.14, 0.58), 0.024, pmat, segs=14)


def build_va_cockpit_wso_rear_station(b: VardaKitBuilder) -> None:
    """24. Tandem twin-seat Weapons Systems Officer / Recon tactical wraparound console w/ hooded MFDs & holo emitter."""
    ad = _va_ad(b)

    # Curved wraparound stealth carbon WSO tactical console housing (1.26W x 0.72D x 0.98H, faces -Y toward rear WSO seat!)
    b.chamfer_box((0.0, 0.12, 0.36), (1.10, 0.44, 0.72), cut=0.05, mat="va_int_frame_carbon", bucket="heavy")
    # Under-console radar processor cooling heatsinks, vents & braided avionics looms
    t3.add_cooling_fin_heatsink_block(
        ad, center=(0.0, 0.32, 0.36), width=0.56, depth=0.08, height=0.40, fin_count=16,
        rot=(0.0, 0.0, math.pi), fin_mat="frame", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
    )
    for sx in (-1.0, 1.0):
        t3.add_angled_louver_vent_grille(
            ad, center=(sx * 0.54, 0.12, 0.34), width=0.34, height=0.34, depth=0.032,
            blade_count=7, angle_deg=30.0, rot=(0.0, 0.0, sx * math.pi * 0.5),
            frame_mat="dark", blade_mat="gunmetal", bolt_mat="brass",
        )
        t3.add_braided_hose_loom(
            ad, p0=(sx * 0.36, -0.06, 0.46), p1=(sx * 0.44, -0.10, 0.30),
            p2=(sx * 0.42, -0.04, 0.16), p3=(sx * 0.30, +0.06, 0.10),
            radius=0.013, strands=2, segs=16, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )

    # Faceted wide stealth anti-glare radar hood framing panoramic recon displays!
    hood_secs = [
        [(-0.62, -0.14, 0.90), (0.62, -0.14, 0.90), (0.56, -0.14, 0.96), (-0.56, -0.14, 0.96)],
        [(-0.64,  0.14, 0.92), (0.64,  0.14, 0.92), (0.58,  0.14, 0.98), (-0.58,  0.14, 0.98)],
        [(-0.54,  0.36, 0.84), (0.54,  0.36, 0.84), (0.48,  0.36, 0.90), (-0.48,  0.36, 0.90)],
    ]
    b.loft_sections(hood_secs, mat="va_armor_ram_dark", bucket="plate")
    b.box((0.0, -0.144, 0.93), (1.04, 0.010, 0.012), "va_accent_cobalt", bucket="fine")

    # EXTRA-WIDE CENTER RECESSED TACTICAL RADAR MFD + FLANKING ANGLED RECON OPTICS & ORDNANCE SCREENS!
    wso_mfds = [
        (-0.42, -0.12, 0.74, 0.28, 0.22, "recon_optics", +0.34, -0.22),
        ( 0.00, -0.05, 0.76, 0.50, 0.26, "wso_tactical",  0.00, -0.22),
        (+0.42, -0.12, 0.74, 0.28, 0.22, "weapons_bay",  -0.34, -0.22),
    ]
    for mx, my, mz, mw, mh, tile, yaw, tilt in wso_mfds:
        b.push_tr((mx, my, mz), (tilt, 0.0, yaw))
        t3.add_recessed_mfd_bezel_screen(
            ad, center=(0.0, 0.012, 0.0), width=mw + 0.044, height=mh + 0.050, depth=0.050,
            tile=tile, hood_depth=0.024,
            bezel_mat="hull", recess_mat="dark", key_mat="frame", led_mat="emi_cyan",
        )
        b.pop_xform()

    # ERGONOMIC WRAPAROUND LOWER WSO WORKDECK W/ DUAL ANODIZED TRACKBALLS, KEYPADS & HOLO EMITTER LENS!
    b.chamfer_box((0.0, -0.22, 0.54), (1.16, 0.36, 0.075), cut=0.032, mat="va_hull_obsidian_slate", bucket="plate")
    for sx in (-0.36, +0.36):
        t3.add_tufted_bolster_cushion(
            ad, center=(sx, -0.34, 0.592), width=0.16, depth=0.12, thick=0.032, bolster_h=0.008,
            tufts_x=2, tufts_y=1, cushion_mat="fabric", welt_mat="accent_blue", button_mat="frame",
        )
        b.ring((sx, -0.21, 0.59), 0.054, 0.038, 0.026, "va_hull_titanium_silver", segs=22, bucket="mech")
        b.ring((sx, -0.21, 0.602), 0.046, 0.040, 0.008, "va_emi_ice_cyan", segs=22, bucket="raw")
        b.sphere((sx, -0.21, 0.605), 0.036, "va_titanium_bare", u_segs=20, v_segs=14)
        for bx in (-0.072, 0.072):
            b.box((sx + bx, -0.21, 0.588), (0.024, 0.056, 0.016), "va_accent_gold" if bx > 0 else "va_accent_crimson", bucket="fine")
        t3.add_keypad_access_terminal(
            ad, center=(sx * 1.46, -0.22, 0.584), width=0.12, height=0.16, depth=0.024,
            rot=(-math.pi * 0.5, 0.0, 0.0), housing_mat="gunmetal", recess_mat="dark",
            key_mat="frame", scan_mat="emi_cyan", status_mat="emi_green",
        )

    # Central Tier-3 opaque tactical holographic target-projection emitter lens between dual trackballs!
    t3.add_holo_projector_emitter_lens(
        ad, center=(0.0, -0.22, 0.578), radius=0.095, height=0.055,
        housing_mat="hull", baffle_mat="dark", ring_mat="frame", emitter_mat="emi_cyan",
    )
    b.torus((0.0, -0.22, 0.665), 0.058, 0.004, "va_emi_ice_cyan", major_segs=24, minor_segs=8, bucket="raw", rot=(0.25, 0.15, 0.0))
    b.sphere((0.0, -0.22, 0.665), 0.015, "va_emi_red", u_segs=14, v_segs=10, bucket="raw")

    # Guarded master-armament & ECM power toggle breaker bank along center top brow
    t3.add_industrial_toggle_breaker_panel(
        ad, center=(0.0, -0.10, 0.962), width=0.34, height=0.12, depth=0.028,
        cols=5, rows=1, rot=(-math.pi * 0.5, 0.0, 0.0),
        panel_mat="dark", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_cyan",
    )


COCKPIT_BUILDERS: dict[str, tuple[Callable[[VardaKitBuilder], None], dict]] = {
    "va_cockpit_ejection_seat": (build_va_cockpit_ejection_seat, {"category": "3_cockpit", "size_m": [0.74, 0.96, 1.46], "role": "ejection_seat"}),
    "va_cockpit_sidestick_hotas": (build_va_cockpit_sidestick_hotas, {"category": "3_cockpit", "size_m": [0.98, 0.56, 0.96], "role": "sidestick_hotas"}),
    "va_cockpit_holo_hud_dash": (build_va_cockpit_holo_hud_dash, {"category": "3_cockpit", "size_m": [1.56, 0.88, 1.28], "role": "holo_hud_dash"}),
    "va_cockpit_flush_canopy_arch": (build_va_cockpit_flush_canopy_arch, {"category": "3_cockpit", "size_m": [1.68, 2.12, 1.06], "role": "stealth_canopy"}),
    "va_cockpit_avionics_firewall": (build_va_cockpit_avionics_firewall, {"category": "3_cockpit", "size_m": [1.56, 0.36, 1.48], "role": "cockpit_firewall"}),
    "va_cockpit_wso_rear_station": (build_va_cockpit_wso_rear_station, {"category": "3_cockpit", "size_m": [1.28, 0.74, 1.00], "role": "wso_station"}),
}
