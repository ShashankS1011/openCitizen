"""Aurelian Works & Concord Naval Yards — Category 3: Capital & Corvette Panoramic Command Bridge / CIC (6 Parts).

Tier-3 AAA Nanite Architecture (`tier3_detail_lib.py` + Aurelian Luxury-Naval Palette):
  - Warm Chalk-Bone Ceramic + Deep Naval Slate + Aged Champagne-Bronze + Quilted Charcoal-Navy Leather
  - 100% Opaque Nanite-Safe Geometry (ZERO translucent glass slots!)
  - Exact outer bounding boxes (`±3%`), grounded `z_min = 0.00 m`, and unobstructed pilot/bridge sightlines

Coordinate Convention for Seamless Command Bridge Assembly:
  - Walkable bridge deck plane : Z = 0.00 m
  - Forward sightline          : +Y (toward panoramic armored bridge windows)
  - `aw_bridge_captains_throne`: Captain faces +Y atop elevated octagonal champagne-bronze dais
  - `aw_bridge_fleet_holo_table`: Hexagonal centerpiece CIC fleet hologram table at deck center
  - `aw_bridge_helm_station_wrap` & `aw_bridge_cic_weapons_console`: Operator stands/sits on -Y facing +Y
  - `aw_bridge_panoramic_mullion_bay`: 3.8m curved-compatible armored window arch facing +Y (snaps in 180-210 deg arc!)
  - `aw_bridge_overhead_status_bar`: Wide ceiling-hung ribbon facing -Y tilted downward toward Captain & bridge crew!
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


def build_aw_bridge_captains_throne(b: AurelianBuilder) -> None:
    """19. Commanding elevated executive/naval Captain's Chair on octagonal bronze-trimmed dais w/ armrest touchpads."""
    ad = _aw_ad(b)

    # 1. TWO-TIER OCTAGONAL AGED-BRONZE-TRIMMED COMMAND DAIS (Z = 0.00..0.32 m, ZERO bright neon floor ring!)
    b.chamfer_box((0.0, 0.0, 0.08), (1.72, 1.72, 0.16), cut=0.46, mat="aw_int_slate_frame", bucket="heavy")
    b.ring((0.0, 0.0, 0.025), 0.89, 0.85, 0.030, "aw_hull_tactical_charcoal", segs=8, bucket="mech", rot=(0.0, 0.0, math.pi / 8))
    b.ring((0.0, 0.0, 0.155), 0.88, 0.80, 0.026, "aw_accent_champagne_bronze", segs=8, bucket="fine", rot=(0.0, 0.0, math.pi / 8))
    # Upper dais step platform
    b.chamfer_box((0.0, 0.02, 0.24), (1.36, 1.36, 0.16), cut=0.36, mat="aw_hull_battleship_grey", bucket="heavy")
    b.chamfer_box((0.0, 0.02, 0.325), (1.20, 1.20, 0.022), cut=0.32, mat="aw_deck_titanium_plate", bucket="plate")
    b.ring((0.0, 0.02, 0.322), 0.69, 0.63, 0.028, "aw_accent_champagne_bronze", segs=8, bucket="fine", rot=(0.0, 0.0, math.pi / 8))
    b.ring((0.0, 0.02, 0.18), 0.71, 0.67, 0.022, "aw_int_charcoal_trim", segs=8, bucket="fine", rot=(0.0, 0.0, math.pi / 8))
    # Forward brass deck crest plaque on front dais step (facing -Y rear step)
    b.stencil_quad((0.0, -0.865, 0.08), 0.56, 0.11, region="aurelian_fleet", facing="-Y")

    # Tier-3 Dais Architecture: Recessed hex-bolt deck service hatches, perimeter brass seam straps & cable looms
    for sx in (-1.0, 1.0):
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx * 0.44, -0.34, 0.334), width=0.26, height=0.22, thick=0.014,
            cols=2, rows=2, bolt_r=0.009, plate_mat="gunmetal", bolt_mat="brass",
        )
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx * 0.44, +0.36, 0.334), width=0.26, height=0.22, thick=0.014,
            cols=2, rows=2, bolt_r=0.009, plate_mat="gunmetal", bolt_mat="brass",
        )
        t3.add_rivet_seam_strip(
            ad, p0=(sx * 0.66, -0.32, 0.165), p1=(sx * 0.66, +0.34, 0.165),
            width=0.044, thick=0.008, pitch=0.08, rivet_r=0.005, up=(sx, 0.0, 0.3),
            strip_mat="brass", rivet_mat="chrome",
        )
        t3.add_angled_louver_vent_grille(
            ad, center=(sx * 0.675, 0.02, 0.24), width=0.38, height=0.11, depth=0.032,
            blade_count=5, angle_deg=28.0, rot=(0.0, 0.0, sx * math.pi * 0.5),
            frame_mat="dark", blade_mat="gunmetal",
        )
        t3.add_braided_hose_loom(
            ad, p0=(sx * 0.28, -0.26, 0.34), p1=(sx * 0.32, -0.28, 0.48),
            p2=(sx * 0.28, -0.22, 0.60), p3=(sx * 0.22, -0.14, 0.66),
            radius=0.013, strands=2, segs=16, ring_segs=10, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )

    # 2. HEAVY ARTICULATING SWIVEL COMMAND PEDESTAL (Z = 0.32..0.72 m)
    t3.add_machined_anchor_flange(
        ad, center=(0.0, 0.0, 0.332), outer_r=0.36, inner_r=0.20, height=0.072,
        bolt_count=10, gusset_count=6, mat="dark", bolt_mat="brass",
    )
    b.cylinder((0.0, 0.0, 0.50), 0.20, 0.28, "aw_hull_naval_slate", segs=26, bucket="heavy")
    b.ring((0.0, 0.0, 0.48), 0.22, 0.19, 0.05, "aw_accent_champagne_bronze", segs=26, bucket="fine")
    # Twin multi-stage telescoping hydraulic seat dampers + pedestal structural gussets
    for sx in (-0.22, +0.22):
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(sx, -0.18, 0.36), p1=(sx, -0.22, 0.72), barrel_r=0.028,
            extend_frac=0.46, stages=2, barrel_mat="gunmetal", collar_mat="brass", rod_mat="chrome",
        )
        t3.add_gusset_bracket_rib(
            ad, center=(sx * 0.85, 0.06, 0.36), length=0.18, height=0.24, thick=0.020,
            flange_w=0.054, lightening_holes=1, rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            mat="frame", flange_mat="gunmetal", bolt_mat="brass",
        )
    # Integrated brushed-titanium executive footrest bar protruding forward (+Y)
    b.beam((-0.24, +0.16, 0.42), (-0.24, +0.44, 0.48), 0.042, 0.036, "aw_int_slate_frame", bucket="mech")
    b.beam((+0.24, +0.16, 0.42), (+0.24, +0.44, 0.48), 0.042, 0.036, "aw_int_slate_frame", bucket="mech")
    b.chamfer_box((0.0, +0.44, 0.48), (0.54, 0.12, 0.034), cut=0.015, mat="aw_accent_champagne_bronze", bucket="fine")
    t3.add_grated_trench_frame(
        ad, center=(0.0, +0.44, 0.495), length=0.46, width=0.095, depth=0.018,
        bar_pitch=0.038, frame_mat="dark", grate_mat="grate", bolt_mat="brass",
    )

    # 3. COMMANDING EXECUTIVE CAPTAIN'S BUCKET SHELL & TUFTED QUILTED CHARCOAL-NAVY LEATHER BOLSTERS!
    b.chamfer_box((0.0, 0.04, 0.68), (0.72, 0.68, 0.095), cut=0.06, mat="aw_hull_naval_slate", bucket="heavy")
    b.box((0.0, 0.04, 0.64), (0.74, 0.56, 0.026), "aw_accent_champagne_bronze", bucket="fine")
    t3.add_tufted_bolster_cushion(
        ad, center=(0.0, 0.06, 0.775), width=0.62, depth=0.58, thick=0.115, bolster_h=0.046,
        tufts_x=3, tufts_y=2, cushion_mat="fabric", welt_mat="brass", button_mat="dark",
    )

    # Reclined sculptural armored backrest (+15 deg backward toward -Y!)
    b.push_tr((0.0, -0.24, 0.74), (math.radians(+15.0), 0.0, 0.0))
    back_secs = [
        [(-0.31, -0.06, 0.00), (+0.31, -0.06, 0.00), (+0.34, +0.04, 0.00), (-0.34, +0.04, 0.00)],
        [(-0.29, -0.08, 0.30), (+0.29, -0.08, 0.30), (+0.32, +0.04, 0.30), (-0.32, +0.04, 0.30)],
        [(-0.37, -0.08, 0.64), (+0.37, -0.08, 0.64), (+0.40, +0.05, 0.64), (-0.40, +0.05, 0.64)],
        [(-0.26, -0.06, 0.82), (+0.26, -0.06, 0.82), (+0.28, +0.04, 0.82), (-0.28, +0.04, 0.82)],
    ]
    b.loft_sections(back_secs, mat="aw_hull_pearl_titanium", bucket="plate")
    # Sculpted rear naval-slate & champagne-bronze spine armor rib + rear climate vent & telemetry junction!
    b.chamfer_box((0.0, -0.105, 0.42), (0.20, 0.08, 0.78), cut=0.03, mat="aw_hull_naval_slate", bucket="heavy")
    b.box((0.0, -0.148, 0.44), (0.065, 0.022, 0.64), "aw_accent_champagne_bronze", bucket="fine")
    for sz in (0.20, 0.44, 0.66):
        b.box((0.0, -0.115, sz), (0.48, 0.044, 0.048), "aw_hull_battleship_grey", bucket="mech")
    t3.add_angled_louver_vent_grille(
        ad, center=(0.0, -0.125, 0.34), width=0.38, height=0.18, depth=0.032,
        blade_count=5, angle_deg=30.0, frame_mat="gunmetal", blade_mat="frame", bolt_mat="brass",
    )
    t3.add_recessed_hex_bolt_plate(
        ad, center=(0.0, -0.135, 0.56), width=0.22, height=0.14, thick=0.014,
        cols=2, rows=2, bolt_r=0.007, rot=(math.pi * 0.5, 0.0, 0.0),
        plate_mat="frame", bolt_mat="brass",
    )
    b.box((0.0, -0.152, 0.70), (0.14, 0.014, 0.024), "aw_emi_cyan_holo", bucket="raw")

    # Luxury tufted quilted charcoal-navy leather lumbar, thoracic & wing bolsters
    t3.add_tufted_bolster_cushion(
        ad, center=(0.0, 0.085, 0.24), width=0.50, depth=0.34, thick=0.095, bolster_h=0.036,
        tufts_x=3, tufts_y=2, rot=(math.pi * 0.5, 0.0, 0.0),
        cushion_mat="fabric", welt_mat="brass", button_mat="dark",
    )
    t3.add_tufted_bolster_cushion(
        ad, center=(0.0, 0.085, 0.56), width=0.60, depth=0.34, thick=0.095, bolster_h=0.048,
        tufts_x=3, tufts_y=2, rot=(math.pi * 0.5, 0.0, 0.0),
        cushion_mat="fabric", welt_mat="brass", button_mat="dark",
    )
    for sx in (-1.0, 1.0):
        b.contoured_cushion((sx * 0.31, 0.11, 0.42), width=0.13, depth=0.62, thick=0.085, bolster_h=0.015,
                            mat="aw_leather_navy", rot=(math.pi * 0.5, 0.0, sx * -0.44))
        b.box((sx * 0.36, 0.03, 0.44), (0.024, 0.05, 0.52), "aw_accent_champagne_bronze", bucket="fine")
        t3.add_rivet_seam_strip(
            ad, p0=(sx * 0.31, -0.07, 0.12), p1=(sx * 0.34, -0.07, 0.68),
            width=0.030, thick=0.007, pitch=0.08, rivet_r=0.004, up=(0.0, -1.0, 0.0),
            strip_mat="brass", rivet_mat="chrome",
        )

    # SLEEK ZERO-G EXECUTIVE HEADREST WINGS w/ CHAMPAGNE-BRONZE CREST & TUFTED CUSHION
    b.chamfer_box((0.0, 0.015, 0.86), (0.13, 0.06, 0.12), cut=0.015, mat="aw_accent_champagne_bronze", bucket="mech")
    head_secs = [
        [(-0.14, -0.03, 0.86), (+0.14, -0.03, 0.86), (+0.17, +0.05, 0.86), (-0.17, +0.05, 0.86)],
        [(-0.19, -0.02, 0.99), (+0.19, -0.02, 0.99), (+0.23, +0.075, 0.99), (-0.23, +0.075, 0.99)],
        [(-0.12, -0.01, 1.13), (+0.12, -0.01, 1.13), (+0.15, +0.06, 1.13), (-0.15, +0.06, 1.13)],
    ]
    b.loft_sections(head_secs, mat="aw_hull_naval_slate", bucket="plate")
    t3.add_tufted_bolster_cushion(
        ad, center=(0.0, 0.088, 1.00), width=0.28, depth=0.22, thick=0.068, bolster_h=0.028,
        tufts_x=2, tufts_y=1, rot=(math.pi * 0.5, 0.0, 0.0),
        cushion_mat="fabric", welt_mat="brass", button_mat="dark",
    )
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 0.20, 0.10, 1.00), (0.045, 0.14, 0.18), cut=0.014, mat="aw_hull_pearl_titanium", bucket="mech", rot=(0.0, 0.0, sx * -0.34))
        b.box((sx * 0.222, 0.10, 1.00), (0.010, 0.11, 0.026), "aw_accent_champagne_bronze", bucket="fine", rot=(0.0, 0.0, sx * -0.34))
    b.pop_xform()

    # 4. TWIN WIDE ARMORED ARMRESTS WITH DUAL RECESSED TACTICAL MFDs, TOGGLES & AUTHORIZATION KEYPAD!
    for sx, tile_k in ((-1.0, "fleet_tactical"), (+1.0, "helm_nav")):
        b.beam((sx * 0.34, -0.14, 0.68), (sx * 0.44, -0.04, 0.94), 0.072, 0.062, "aw_int_slate_frame", bucket="heavy")
        t3.add_gusset_bracket_rib(
            ad, center=(sx * 0.36, -0.02, 0.72), length=0.14, height=0.20, thick=0.018,
            flange_w=0.044, lightening_holes=1, rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            mat="frame", flange_mat="gunmetal", bolt_mat="brass",
        )
        b.chamfer_box((sx * 0.44, 0.12, 0.96), (0.18, 0.58, 0.072), cut=0.024, mat="aw_hull_naval_slate", bucket="plate")
        b.box((sx * 0.44, 0.12, 0.922), (0.19, 0.54, 0.018), "aw_accent_champagne_bronze", bucket="fine")
        t3.add_tufted_bolster_cushion(
            ad, center=(sx * 0.44, -0.02, 1.01), width=0.14, depth=0.30, thick=0.042, bolster_h=0.010,
            tufts_x=1, tufts_y=2, cushion_mat="fabric", welt_mat="brass", button_mat="dark",
        )
        # Forward integrated recessed tactical MFD bezel screen + guarded command breaker switches
        b.push_tr((sx * 0.44, +0.28, 1.01), (math.radians(-16.0), 0.0, sx * math.radians(-10.0)))
        t3.add_recessed_mfd_bezel_screen(
            ad, center=(0.0, 0.0, 0.008), width=0.18, height=0.22, depth=0.036,
            tile=tile_k, hood_depth=0.014, rot=(-math.pi * 0.5, 0.0, 0.0),
            bezel_mat="dark", recess_mat="dark", key_mat="brass",
            led_mat="emi_cyan" if sx > 0 else "emi_amber",
        )
        b.pop_xform()
        # Guarded fleet-override toggle panel / command keypad on outer armrest cheek
        if sx < 0:
            t3.add_industrial_toggle_breaker_panel(
                ad, center=(sx * 0.525, 0.12, 0.96), width=0.24, height=0.08, depth=0.024,
                cols=4, rows=1, rot=(0.0, 0.0, -math.pi * 0.5),
                panel_mat="dark", frame_mat="brass", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_green",
            )
        else:
            t3.add_keypad_access_terminal(
                ad, center=(sx * 0.525, 0.14, 0.96), width=0.12, height=0.16, depth=0.024,
                rot=(0.0, 0.0, math.pi * 0.5), housing_mat="gunmetal", recess_mat="dark",
                key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_green",
            )


def build_aw_bridge_fleet_holo_table(b: AurelianBuilder) -> None:
    """20. Centerpiece hexagonal capital CIC holographic fleet-command table w/ 3D star-system & fleet formation holo!"""
    ad = _aw_ad(b)

    # 1. HEAVY HEXAGONAL BATTLESHIP-GREY & NAVAL-SLATE ARMORED PEDESTAL (R ~ 1.24 m, Z = 0.0..0.96 m)
    def _hex_2d(rad: float) -> list[tuple[float, float]]:
        return [(math.cos(i * math.pi / 3.0) * rad, math.sin(i * math.pi / 3.0) * rad) for i in range(6)]

    # Base armored hexagonal deck skirt + recessed aged-bronze floor shadow bevel
    b.extrude_poly(_hex_2d(1.16), 0.18, axis="Z", center=(0.0, 0.0, 0.09), mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.ring((0.0, 0.0, 0.04), 1.18, 1.14, 0.036, "aw_accent_champagne_bronze", segs=6, bucket="mech")
    t3.add_machined_anchor_flange(
        ad, center=(0.0, 0.0, 0.002), outer_r=0.92, inner_r=0.68, height=0.18,
        bolt_count=12, gusset_count=6, mat="dark", bolt_mat="brass",
    )
    # Tapered hexagonal pedestal core + 6 champagne-bronze corner buttress fins + Tier-3 gussets, vents & hatches
    b.extrude_poly(_hex_2d(0.84), 0.58, axis="Z", center=(0.0, 0.0, 0.46), mat="aw_hull_naval_slate", bucket="heavy")
    for i in range(6):
        a = i * math.pi / 3.0
        ca, sa = math.cos(a), math.sin(a)
        b.beam((ca * 1.06, sa * 1.06, 0.14), (ca * 1.18, sa * 1.18, 0.80),
               0.14, 0.16, "aw_hull_battleship_grey", bucket="heavy")
        b.beam((ca * 1.12, sa * 1.12, 0.16), (ca * 1.24, sa * 1.24, 0.80),
               0.048, 0.058, "aw_accent_champagne_bronze", bucket="fine")
        t3.add_gusset_bracket_rib(
            ad, center=(ca * 0.78, sa * 0.78, 0.18), length=0.32, height=0.54, thick=0.026,
            flange_w=0.072, lightening_holes=2, rot=(0.0, 0.0, a),
            mat="frame", flange_mat="gunmetal", bolt_mat="brass",
        )
        # Mid-face cooling intake vents + inspection hatches + power looms
        fa = a + math.pi / 6.0
        fca, fsa = math.cos(fa), math.sin(fa)
        t3.add_angled_louver_vent_grille(
            ad, center=(fca * 0.73, fsa * 0.73, 0.46), width=0.46, height=0.28, depth=0.048,
            blade_count=6, angle_deg=30.0, rot=(0.0, 0.0, fa + math.pi * 0.5),
            frame_mat="gunmetal", blade_mat="frame", bolt_mat="brass",
        )
        if i % 2 == 0:
            t3.add_cable_gland_junction_box(
                ad, center=(fca * 0.76, fsa * 0.76, 0.25), width=0.24, height=0.16, depth=0.075,
                glands_bottom=2, glands_side=1, rot=(0.0, 0.0, fa + math.pi * 0.5),
                box_mat="frame", lid_mat="gunmetal", gland_mat="brass", led_mat="emi_cyan",
            )
            t3.add_braided_hose_loom(
                ad,
                p0=(fca * 0.82, fsa * 0.82, 0.18),
                p1=(fca * 0.96, fsa * 0.96, 0.42),
                p2=(fca * 0.94, fsa * 0.94, 0.64),
                p3=(fca * 0.78, fsa * 0.78, 0.76),
                radius=0.016, strands=2, segs=16, ring_segs=10, n_clamps=2,
                hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
            )

    # Monumental hexagonal upper table surround rim (r_out=1.24m, r_in=0.76m, Z=0.74..0.98)
    b.hollow_frame_extrude(_hex_2d(1.24), _hex_2d(0.76), 0.24, axis="Z", center=(0.0, 0.0, 0.86),
                           mat="aw_hull_battleship_grey", bucket="heavy")
    b.hollow_frame_extrude(_hex_2d(1.26), _hex_2d(1.18), 0.045, axis="Z", center=(0.0, 0.0, 0.96),
                           mat="aw_accent_champagne_bronze", bucket="mech")
    b.extrude_poly(_hex_2d(0.78), 0.06, axis="Z", center=(0.0, 0.0, 0.72), mat="aw_armor_carbon", bucket="mech")

    # 2. SUNKEN MULTI-LENS HOLOGRAPHIC EMITTER PIT (7x Tier-3 Opaque Holo Emitter Lenses — ZERO Glass!)
    b.ring((0.0, 0.0, 0.955), 0.74, 0.69, 0.030, "aw_emi_cyan_holo", segs=36, bucket="raw")
    t3.add_holo_projector_emitter_lens(
        ad, center=(0.0, 0.0, 0.75), radius=0.25, height=0.14,
        housing_mat="gunmetal", baffle_mat="dark", ring_mat="brass", emitter_mat="emi_cyan",
    )
    for i in range(6):
        a = i * math.pi / 3.0 + math.pi / 6.0
        px, py = math.cos(a) * 0.54, math.sin(a) * 0.54
        b.push_tr((px, py, 0.78), (0.0, 0.0, a))
        t3.add_holo_projector_emitter_lens(
            ad, center=(0.0, 0.0, 0.0), radius=0.088, height=0.105, rot=(0.0, -0.58, 0.0),
            housing_mat="frame", baffle_mat="dark", ring_mat="brass", emitter_mat="emi_cyan",
        )
        b.pop_xform()

    # 3. FOUR PERIMETER RECESSED MFD TOUCH-CONSOLE STATIONS (N/S/E/W flanks) + TOGGLES, KEYPADS & BRONZE HANDRAILS!
    station_specs = [
        (0.0,    "fleet_tactical"),
        (90.0,   "helm_nav"),
        (180.0,  "shield_matrix"),
        (270.0,  "cic_weapons"),
    ]
    for ang_d, tile_k in station_specs:
        b.push_tr((0.0, 0.0, 0.0), (0.0, 0.0, math.radians(ang_d)))
        b.chamfer_box((0.0, -0.98, 0.98), (0.68, 0.30, 0.068), cut=0.022, mat="aw_int_charcoal_trim", bucket="mech", rot=(0.28, 0.0, 0.0))
        t3.add_recessed_mfd_bezel_screen(
            ad, center=(0.0, -0.98, 1.018), width=0.52, height=0.24, depth=0.042,
            tile=tile_k, hood_depth=0.016, rot=(-math.pi * 0.5 + 0.28, 0.0, 0.0),
            bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_cyan",
        )
        t3.add_industrial_toggle_breaker_panel(
            ad, center=(-0.44, -0.94, 1.00), width=0.17, height=0.14, depth=0.030,
            cols=3, rows=2, rot=(-math.pi * 0.5 + 0.28, 0.0, 0.20),
            panel_mat="dark", frame_mat="brass", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_green",
        )
        t3.add_keypad_access_terminal(
            ad, center=(+0.44, -0.94, 1.00), width=0.14, height=0.16, depth=0.028,
            rot=(-math.pi * 0.5 + 0.28, 0.0, -0.20),
            housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_green",
        )
        b.grab_handle((0.0, -1.22, 0.92), length=0.72, standoff=0.068, radius=0.016,
                      mat="aw_accent_champagne_bronze", base_mat="aw_int_slate_frame", rot=(-math.pi * 0.5, 0.0, 0.0))
        b.pop_xform()

    # 4. CRISP 3D GLOWING STAR-SYSTEM & NAVAL FLEET-FORMATION HOLOGRAM (Z = 1.06..1.52 m)!
    hz = 1.32
    b.sphere((0.0, 0.0, hz), 0.095, "aw_emi_reactor_gold", u_segs=26, v_segs=18, bucket="raw")
    b.torus((0.0, 0.0, hz), 0.24, 0.007, "aw_emi_cyan_holo", major_segs=40, minor_segs=8, bucket="raw", rot=(0.12, 0.06, 0.0))
    b.torus((0.0, 0.0, hz), 0.42, 0.008, "aw_emi_cyan_holo", major_segs=48, minor_segs=8, bucket="raw", rot=(-0.14, 0.10, 0.0))
    b.torus((0.0, 0.0, hz), 0.62, 0.007, "aw_emi_cyan_holo", major_segs=56, minor_segs=8, bucket="raw", rot=(0.08, -0.12, 0.0))
    b.sphere((-0.34, +0.26, hz - 0.04), 0.052, "aw_emi_cyan_holo", u_segs=20, v_segs=14, bucket="raw")
    b.torus((-0.34, +0.26, hz - 0.04), 0.088, 0.006, "aw_emi_reactor_gold", major_segs=24, minor_segs=6, bucket="raw", rot=(0.45, 0.28, 0.0))
    b.sphere((+0.20, -0.12, hz + 0.05), 0.030, "aw_emi_emerald", u_segs=16, v_segs=12, bucket="raw")

    fleet_ships = [
        ((+0.36, +0.12, hz + 0.14), 0.24, "aw_emi_cyan_holo", "aw_emi_reactor_gold", (0.0, -0.10, math.radians(145))),
        ((+0.22, +0.34, hz + 0.10), 0.15, "aw_emi_cyan_holo", "aw_emi_emerald",      (0.0, -0.08, math.radians(145))),
        ((+0.48, -0.08, hz + 0.10), 0.15, "aw_emi_cyan_holo", "aw_emi_emerald",      (0.0, -0.08, math.radians(145))),
        ((-0.44, -0.34, hz + 0.08), 0.16, "aw_emi_amber_warn", "aw_emi_crimson",     (0.0,  0.06, math.radians(-35))),
        ((-0.26, -0.46, hz + 0.05), 0.12, "aw_emi_amber_warn", "aw_emi_crimson",     (0.0,  0.06, math.radians(-35))),
    ]
    for fpos, flen, fmat, famat, frot in fleet_ships:
        b.holo_warship_mini(fpos, length=flen, mat=fmat, accent_mat=famat, rot=frot)

    for i in range(6):
        a = i * math.pi / 3.0 + math.pi / 6.0
        b.tube((math.cos(a) * 0.52, math.sin(a) * 0.52, 0.86),
               (math.cos(a) * 0.60, math.sin(a) * 0.60, hz), 0.0045, "aw_emi_cyan_holo", segs=8, bucket="raw")


def build_aw_bridge_helm_station_wrap(b: AurelianBuilder) -> None:
    """21. Sweeping wide naval helm & navigation dual-seat console desk w/ 4 hooded MFDs, twin thrust levers & helm yoke."""
    ad = _aw_ad(b)

    # Wide sweeping Aurelian Works luxury-naval helm desk (2.60m W x 1.15m D x 1.16m H, operator on -Y looking +Y!)
    # Sculpted curved lower hull pedestals (left, center, right knee bays leaving clean footwells!)
    b.chamfer_box((0.0, +0.24, 0.40), (1.74, 0.56, 0.80), cut=0.06, mat="aw_int_slate_frame", bucket="heavy")
    b.chamfer_box((0.0, +0.26, 0.06), (1.84, 0.64, 0.12), cut=0.05, mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.box((0.0, -0.055, 0.06), (1.64, 0.022, 0.028), "aw_accent_champagne_bronze", bucket="fine")

    # Tier-3 Under-Console Engineering: Cantilever legs, avionics junction boxes, braided cable looms & access plates
    for sx in (-0.72, 0.0, +0.72):
        t3.add_cantilever_desk_leg_frame(
            ad, center=(sx, +0.02, 0.0), depth=0.58, height=0.78, width=0.058, foot_len=0.52,
            leg_mat="frame", gusset_mat="gunmetal", pad_mat="rubber", bolt_mat="brass",
        )
    for sx in (-0.42, +0.42):
        t3.add_cable_gland_junction_box(
            ad, center=(sx, +0.02, 0.54), width=0.26, height=0.20, depth=0.08,
            glands_bottom=3, glands_side=1, box_mat="frame", lid_mat="gunmetal", gland_mat="brass", led_mat="emi_cyan",
        )
        t3.add_braided_hose_loom(
            ad, p0=(sx, +0.02, 0.42), p1=(sx * 1.12, -0.04, 0.28),
            p2=(sx * 1.18, +0.06, 0.16), p3=(sx * 0.92, +0.16, 0.10),
            radius=0.015, strands=2, segs=16, ring_segs=10, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
    # Forward outer armor side louvers & bolted inspection plates (+Y facing window)
    for sx in (-0.50, +0.50):
        t3.add_angled_louver_vent_grille(
            ad, center=(sx, +0.49, 0.30), width=0.52, height=0.28, depth=0.045,
            blade_count=6, angle_deg=30.0, rot=(0.0, 0.0, math.pi),
            frame_mat="gunmetal", blade_mat="frame", bolt_mat="brass",
        )
    t3.add_recessed_hex_bolt_plate(
        ad, center=(0.0, +0.49, 0.30), width=0.34, height=0.26, thick=0.018,
        cols=3, rows=2, bolt_r=0.009, rot=(-math.pi * 0.5, 0.0, 0.0),
        plate_mat="gunmetal", bolt_mat="brass",
    )

    # Sweeping forward pearl-titanium aerodynamic outer console shell & angled side wing pods!
    for sx in (-1.0, 1.0):
        b.push_tr((sx * 1.02, -0.06, 0.42), (0.0, 0.0, sx * -0.34))
        b.chamfer_box((0.0, 0.0, 0.0), (0.58, 0.68, 0.84), cut=0.05, mat="aw_int_slate_frame", bucket="heavy")
        b.chamfer_box((0.0, +0.34, 0.06), (0.52, 0.06, 0.68), cut=0.02, mat="aw_hull_pearl_titanium", bucket="plate", axis="Y")
        b.box((0.0, 0.0, 0.43), (0.54, 0.62, 0.036), "aw_table_composite", bucket="plate")
        b.box((0.0, -0.31, 0.43), (0.52, 0.024, 0.032), "aw_accent_champagne_bronze", bucket="fine")
        # Tier-3 Guarded toggle breaker panels + waypoint keypad + recessed drawer storage front on each wing!
        t3.add_industrial_toggle_breaker_panel(
            ad, center=(0.0, -0.04, 0.456), width=0.38, height=0.22, depth=0.036,
            cols=5, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0),
            panel_mat="dark", frame_mat="brass", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_green",
        )
        t3.add_keypad_access_terminal(
            ad, center=(sx * 0.14, +0.18, 0.458), width=0.14, height=0.18, depth=0.030,
            rot=(-math.pi * 0.5, 0.0, 0.0), housing_mat="gunmetal", recess_mat="dark",
            key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_green",
        )
        t3.add_recessed_drawer_pull_front(
            ad, center=(0.0, -0.335, 0.14), width=0.44, height=0.20, thick=0.024,
            front_mat="hull", recess_mat="dark", pull_mat="brass", trim_mat="gunmetal",
        )
        t3.add_recessed_drawer_pull_front(
            ad, center=(0.0, -0.335, -0.14), width=0.44, height=0.24, thick=0.024,
            front_mat="hull", recess_mat="dark", pull_mat="brass", trim_mat="gunmetal",
        )
        b.pressure_gauge((sx * -0.14, +0.18, 0.452), radius=0.044, glow_mat="aw_emi_cyan_holo" if sx > 0 else "aw_emi_amber_warn")
        b.pop_xform()

    # Sweeping ergonomic central console tabletop + champagne-bronze curved brow rail!
    b.chamfer_box((0.0, +0.06, 0.82), (1.72, 0.78, 0.075), cut=0.05, mat="aw_table_composite", bucket="plate")
    b.chamfer_box((0.0, +0.44, 0.62), (1.68, 0.08, 0.46), cut=0.03, mat="aw_hull_pearl_titanium", bucket="plate", axis="Y")
    b.box((0.0, -0.33, 0.82), (1.62, 0.030, 0.042), "aw_accent_champagne_bronze", bucket="fine")
    # Sleek low matte glare-shield brow sitting cleanly behind & above MFDs (Z_max <= 1.16m -> ZERO sightline block!)
    b.chamfer_box((0.0, +0.26, 1.12), (1.88, 0.34, 0.065), cut=0.03, mat="aw_armor_carbon", bucket="plate")
    b.box((0.0, +0.092, 1.12), (1.80, 0.018, 0.024), "aw_accent_champagne_bronze", bucket="fine")
    t3.add_rivet_seam_strip(
        ad, p0=(-0.86, +0.26, 1.154), p1=(+0.86, +0.26, 1.154),
        width=0.042, thick=0.008, pitch=0.09, rivet_r=0.005, up=(0.0, 0.0, 1.0),
        strip_mat="brass", rivet_mat="chrome",
    )

    # 4 CRISP UPWARD-ANGLED RECESSED 2K TACTICAL MFDs IN SWEPT WRAP-AROUND ARC!
    mfd_specs = [
        (-0.84, -0.06, 0.96, 0.38, 0.26, "shield_matrix",  +0.30, -0.24),
        (-0.28, +0.06, 0.98, 0.42, 0.27, "helm_nav",       +0.08, -0.24),
        (+0.28, +0.06, 0.98, 0.42, 0.27, "fleet_tactical", -0.08, -0.24),
        (+0.84, -0.06, 0.96, 0.38, 0.26, "engine_telemetry", -0.30, -0.24),
    ]
    for mx, my, mz, mw, mh, tile, yaw, tilt in mfd_specs:
        b.push_tr((mx, my, mz), (tilt, 0.0, yaw))
        t3.add_recessed_mfd_bezel_screen(
            ad, center=(0.0, 0.012, 0.0), width=mw + 0.06, height=mh + 0.06, depth=0.056,
            tile=tile, hood_depth=0.026,
            bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_cyan",
        )
        b.pop_xform()

    # TWIN PHYSICAL BRASS-TRIMMED THRUST LEVERS (Left-Center X = -0.34) & DUAL-GRIP NAVAL HELM YOKE (Right-Center X = +0.34)!
    tx = -0.34
    b.chamfer_box((tx, -0.18, 0.87), (0.26, 0.32, 0.055), cut=0.014, mat="aw_int_charcoal_trim", bucket="mech")
    # Quadrant brass detent gate bezel + illuminated thrust notches
    for det_y in (-0.28, -0.22, -0.16, -0.10, -0.04):
        b.box((tx, det_y, 0.900), (0.22, 0.008, 0.008), "aw_accent_champagne_bronze", bucket="fine")
    for ox, ang in ((-0.052, -22.0), (+0.052, -26.0)):
        b.box((tx + ox, -0.18, 0.898), (0.026, 0.24, 0.016), "aw_armor_carbon", bucket="fine")
        b.push_tr((tx + ox, -0.18, 0.89), (math.radians(ang), 0.0, 0.0))
        b.box((0.0, 0.0, 0.095), (0.020, 0.038, 0.19), "aw_chrome_rod", bucket="mech")
        b.cylinder((0.0, 0.0, 0.195), 0.022, 0.090, "aw_accent_champagne_bronze", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((0.0, 0.0, 0.195), 0.026, 0.020, 0.028, "aw_hose_rubber", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((0.0, 0.024, 0.200), 0.008, 0.014, "aw_emi_cyan_holo", segs=10, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
        b.pop_xform()
    b.cylinder((tx - 0.135, -0.18, 0.88), 0.026, 0.024, "aw_brass_fitting", segs=16, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    b.box((tx + 0.105, -0.18, 0.90), (0.016, 0.22, 0.012), "aw_emi_amber_warn", bucket="raw")

    # Right-center: Sculpted dual-grip Aerospace Naval Helm Yoke on gimbal column + thumb hats & trigger!
    yx = +0.34
    t3.add_machined_anchor_flange(
        ad, center=(yx, -0.18, 0.858), outer_r=0.088, inner_r=0.044, height=0.030,
        bolt_count=6, gusset_count=0, mat="brass", bolt_mat="chrome",
    )
    b.cylinder((yx, -0.18, 0.94), 0.036, 0.14, "aw_hose_rubber", segs=18, bucket="smooth", rot=(-0.22, 0.0, 0.0))
    b.push_tr((yx, -0.21, 1.02), (math.radians(-18.0), 0.0, 0.0))
    b.chamfer_box((0.0, 0.0, 0.0), (0.34, 0.068, 0.055), cut=0.014, mat="aw_hull_naval_slate", bucket="mech")
    b.cylinder((0.0, -0.036, 0.0), 0.024, 0.016, "aw_emi_cyan_holo", segs=16, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    for sx in (-0.16, +0.16):
        b.cylinder((sx, 0.0, 0.075), 0.024, 0.17, "aw_hose_rubber", segs=16, bucket="smooth", rot=(0.0, sx * -0.18, 0.0))
        b.cylinder((sx, 0.0, 0.165), 0.026, 0.024, "aw_accent_champagne_bronze", segs=14, bucket="fine")
        b.cylinder((sx * 0.88, -0.024, 0.155), 0.010, 0.016, "aw_titanium_bare", segs=10, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.box((sx, +0.026, 0.115), (0.014, 0.022, 0.036), "aw_accent_crimson", bucket="fine")
    b.pop_xform()

    # Center recessed Tier-3 opaque holo-compass emitter lens + machined footwell rudder pedals!
    t3.add_holo_projector_emitter_lens(
        ad, center=(0.0, -0.18, 0.858), radius=0.095, height=0.052,
        housing_mat="gunmetal", baffle_mat="dark", ring_mat="brass", emitter_mat="emi_cyan",
    )
    b.sphere((0.0, -0.18, 0.935), 0.022, "aw_emi_reactor_gold", u_segs=16, v_segs=10, bucket="raw")
    for rx in (-0.54, -0.14, +0.14, +0.54):
        b.box((rx, -0.02, 0.16), (0.12, 0.032, 0.18), "aw_deck_grate", bucket="mech", rot=(0.38, 0.0, 0.0))
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(rx, +0.16, 0.24), p1=(rx, -0.01, 0.16), barrel_r=0.014,
            extend_frac=0.45, stages=1, barrel_mat="frame", collar_mat="brass", rod_mat="chrome",
        )


def build_aw_bridge_panoramic_mullion_bay(b: AurelianBuilder) -> None:
    """22. Sculptural curved-ribbed armored panoramic bridge window arch bay (100% Opaque Nanite Frame — ZERO Glass!)."""
    ad = _aw_ad(b)

    # 1. LOWER SCULPTED ARMORED BRIDGE COAMING BULKHEAD (Z = 0.00..0.96 m, ZERO neon baseboard!)
    coam_pts = [(-0.22, 0.0), (+0.52, 0.0), (+0.62, 0.96), (-0.12, 0.96), (-0.18, 0.42)]
    b.extrude_poly(coam_pts, 3.80, axis="X", center=(0.0, 0.0, 0.0), mat="aw_int_slate_frame", bucket="heavy")
    b.chamfer_box((0.0, -0.165, 0.50), (3.18, 0.06, 0.62), cut=0.03, mat="aw_int_pearl_panel", bucket="plate", axis="Y", rot=(0.10, 0.0, 0.0))
    b.box((0.0, -0.215, 0.10), (3.32, 0.024, 0.032), "aw_accent_champagne_bronze", bucket="fine")
    # Tier-3 Lower Coaming Inspection Hatches, Seam Strips & Compression Latches
    for hx in (-1.14, 0.0, +1.14):
        t3.add_recessed_hex_bolt_plate(
            ad, center=(hx, -0.195, 0.50), width=0.58, height=0.42, thick=0.018,
            cols=3, rows=2, bolt_r=0.009, rot=(math.pi * 0.5 + 0.10, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="brass",
        )
        t3.add_compression_latch_handle(
            ad, center=(hx + 0.22, -0.205, 0.50), width=0.11, height=0.15, depth=0.028,
            rot=(0.10, 0.0, 0.0), housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
        )
    # Wide sill shelf w/ 3 Tier-3 aerodynamic windscreen defrost louver vents & dull aged-bronze lean handrail
    b.chamfer_box((0.0, +0.20, 0.96), (3.76, 0.72, 0.09), cut=0.025, mat="aw_hull_battleship_grey", bucket="heavy")
    b.box((0.0, -0.15, 0.96), (3.66, 0.048, 0.052), "aw_accent_champagne_bronze", bucket="mech")
    for vx in (-1.18, 0.0, +1.18):
        t3.add_angled_louver_vent_grille(
            ad, center=(vx, +0.16, 1.004), width=0.84, height=0.26, depth=0.036,
            blade_count=7, angle_deg=32.0, rot=(-math.pi * 0.5, 0.0, 0.0),
            frame_mat="dark", blade_mat="gunmetal", bolt_mat="brass",
        )
    b.grab_handle((0.0, -0.17, 0.96), length=2.90, standoff=0.095, radius=0.018,
                  mat="aw_accent_champagne_bronze", base_mat="aw_int_slate_frame", rot=(-math.pi * 0.5, 0.0, 0.0))

    # 2. CANTILEVERED CURVED UPPER ARMORED BRIDGE BROW CANOPY (Z = 2.62..3.22 m!) + OVERHEAD BREAKER ARRAYS
    brow_pts = [(-0.24, 2.72), (+0.18, 2.64), (+0.86, 2.54), (+1.02, 2.94), (+0.84, 3.22), (-0.30, 3.22)]
    b.extrude_poly(brow_pts, 3.80, axis="X", center=(0.0, 0.0, 0.0), mat="aw_int_slate_frame", bucket="heavy")
    b.box((0.0, -0.14, 2.69), (3.56, 0.055, 0.024), "aw_emi_warm_cove", bucket="raw")
    b.box((0.0, -0.20, 2.72), (3.64, 0.044, 0.048), "aw_accent_champagne_bronze", bucket="fine")
    # Tier-3 Architectural coping drip trim along brow + guarded overhead bridge circuit-breaker banks!
    t3.add_architectural_coping_drip_trim(
        ad, center=(0.0, -0.16, 3.16), length=3.74, width=0.28, height=0.10, joints=3,
        coping_mat="frame", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
    )
    for bx in (-1.16, 0.0, +1.16):
        t3.add_industrial_toggle_breaker_panel(
            ad, center=(bx, -0.19, 2.94), width=0.72, height=0.26, depth=0.042,
            cols=7, rows=2, rot=(0.14, 0.0, 0.0),
            panel_mat="dark", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_green",
        )
    # Graceful curved overhanging exterior warship brow visor fairing!
    b.curved_arch_shell(
        span_x=3.78,
        arch_pts_yz=[(+0.62, 3.22), (+0.96, 3.06), (+1.06, 2.76), (+0.88, 2.52)],
        thick=0.12, center=(0.0, 0.0, 0.0), mat="aw_hull_battleship_grey", bucket="heavy",
    )

    # 3. SCULPTURAL SWEPT CURVED STRUCTURAL WINDOW RIBS + GUSSETS + SEAM STRIPS (OPEN GLAZING APERTURE — ZERO GLASS!)
    curved_rib_outer = [
        (+0.18, 0.92), (+0.52, 0.92), (+0.74, 1.48), (+0.86, 2.08), (+0.88, 2.66),
        (+0.52, 2.68), (+0.48, 2.10), (+0.38, 1.50), (+0.18, 0.96),
    ]
    for mx, mw in ((-1.78, 0.24), (-0.66, 0.13), (+0.66, 0.13), (+1.78, 0.24)):
        b.extrude_poly(curved_rib_outer, mw, axis="X", center=(mx, 0.0, 0.0), mat="aw_int_slate_frame", bucket="heavy")
        b.beam((mx, +0.24, 0.96), (mx, +0.54, 2.66), mw * 0.34, 0.032, "aw_accent_champagne_bronze", bucket="fine")
        b.beam((mx, +0.54, 0.96), (mx, +0.86, 2.64), mw * 0.72, 0.12, "aw_hull_battleship_grey", bucket="mech")
        t3.add_rivet_seam_strip(
            ad, p0=(mx, +0.20, 1.00), p1=(mx, +0.50, 2.60),
            width=mw * 0.44, thick=0.008, pitch=0.14, rivet_r=0.005, up=(0.0, -1.0, 0.2),
            strip_mat="brass", rivet_mat="chrome",
        )
    # Outer pier gusset brackets, junction boxes & braided sensor looms
    for sx in (-1.0, 1.0):
        b.beam((sx * 1.74, +0.58, 2.18), (sx * 1.24, +0.62, 2.66), 0.10, 0.18, "aw_int_slate_frame", bucket="heavy")
        b.beam((sx * 1.74, +0.36, 1.32), (sx * 1.34, +0.34, 0.96), 0.10, 0.18, "aw_int_slate_frame", bucket="heavy")
        t3.add_gusset_bracket_rib(
            ad, center=(sx * 1.66, +0.36, 1.00), length=0.34, height=0.34, thick=0.026,
            flange_w=0.08, lightening_holes=2, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
            mat="frame", flange_mat="gunmetal", bolt_mat="brass",
        )
        t3.add_cable_gland_junction_box(
            ad, center=(sx * 1.74, +0.10, 0.56), width=0.22, height=0.26, depth=0.08,
            glands_bottom=2, glands_side=1, rot=(0.0, 0.0, sx * math.pi * 0.5),
            box_mat="frame", lid_mat="gunmetal", gland_mat="brass", led_mat="emi_cyan",
        )
        t3.add_braided_hose_loom(
            ad, p0=(sx * 1.70, +0.28, 0.98), p1=(sx * 1.66, +0.40, 1.54),
            p2=(sx * 1.66, +0.50, 2.08), p3=(sx * 1.70, +0.52, 2.60),
            radius=0.015, strands=2, segs=18, ring_segs=10, n_clamps=3,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
    # Opaque rubber window gasket perimeter channels along mullion apertures (ZERO translucent glass!)
    for x0, x1 in ((-1.66, -0.72), (-0.60, +0.60), (+0.72, +1.66)):
        mid_x, span_x = (x0 + x1) * 0.5, (x1 - x0)
        b.box((mid_x, +0.37, 0.99), (span_x, 0.036, 0.028), "aw_hose_rubber", bucket="fine")
        b.box((mid_x, +0.69, 2.63), (span_x, 0.036, 0.028), "aw_hose_rubber", bucket="fine")


def build_aw_bridge_cic_weapons_console(b: AurelianBuilder) -> None:
    """23. Upright angled fleet gunnery / flight-control officer console w/ triple hooded MFDs, trackball & breaker bank."""
    ad = _aw_ad(b)

    # Heavy battleship-grey & naval-slate upright CIC console pedestal (1.45m W x 0.92m D x 1.62m H, operator -Y!)
    b.chamfer_box((0.0, +0.08, 0.44), (1.36, 0.72, 0.88), cut=0.06, mat="aw_int_slate_frame", bucket="heavy")
    b.chamfer_box((0.0, +0.06, 0.06), (1.44, 0.82, 0.12), cut=0.05, mat="aw_hull_tactical_charcoal", bucket="heavy")
    b.box((0.0, -0.355, 0.06), (1.24, 0.022, 0.028), "aw_accent_champagne_bronze", bucket="fine")

    # Tier-3 Pedestal Details: Front recessed drawers, flank heatsinks/junctions, rear bolted doors & louvers
    for sx in (-0.36, +0.36):
        t3.add_recessed_drawer_pull_front(
            ad, center=(sx, -0.285, 0.62), width=0.52, height=0.22, thick=0.026,
            front_mat="gunmetal", recess_mat="dark", pull_mat="brass", trim_mat="frame",
        )
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx, -0.285, 0.30), width=0.48, height=0.28, thick=0.018,
            cols=3, rows=2, bolt_r=0.009, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="frame", bolt_mat="brass",
        )
    # Left flank: fire-control processor heatsink; Right flank: cable gland junction box + braided looms
    t3.add_cooling_fin_heatsink_block(
        ad, center=(-0.67, +0.10, 0.48), width=0.44, depth=0.085, height=0.46, fin_count=14,
        rot=(0.0, 0.0, -math.pi * 0.5), fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="brass",
    )
    t3.add_cable_gland_junction_box(
        ad, center=(+0.67, +0.10, 0.54), width=0.30, height=0.26, depth=0.08,
        glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi * 0.5),
        box_mat="frame", lid_mat="gunmetal", gland_mat="brass", led_mat="emi_amber",
    )
    t3.add_braided_hose_loom(
        ad, p0=(+0.68, +0.10, 0.38), p1=(+0.70, +0.18, 0.24),
        p2=(+0.66, +0.26, 0.16), p3=(+0.58, +0.32, 0.12),
        radius=0.015, strands=2, segs=16, ring_segs=10, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )

    # Sloped dark composite operator desk surface w/ brushed champagne-bronze front edge bar
    b.chamfer_box((0.0, -0.04, 0.88), (1.42, 0.78, 0.07), cut=0.03, mat="aw_table_composite", bucket="plate")
    b.box((0.0, -0.432, 0.88), (1.36, 0.028, 0.042), "aw_accent_champagne_bronze", bucket="fine")
    # Rear battleship-grey armored cabinet back w/ Tier-3 louvers, compression latch & CONCORD NAVAL stencil
    b.chamfer_box((0.0, +0.44, 0.82), (1.32, 0.08, 1.38), cut=0.03, mat="aw_hull_battleship_grey", bucket="plate", axis="Y")
    t3.add_angled_louver_vent_grille(
        ad, center=(0.0, +0.475, 0.56), width=0.96, height=0.48, depth=0.048,
        blade_count=9, angle_deg=30.0, rot=(0.0, 0.0, math.pi),
        frame_mat="dark", blade_mat="frame", bolt_mat="brass",
    )
    t3.add_compression_latch_handle(
        ad, center=(+0.52, +0.482, 0.94), width=0.12, height=0.18, depth=0.032,
        rot=(0.0, 0.0, math.pi), housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
    )
    b.stencil_quad((0.0, +0.486, 1.16), 0.76, 0.22, region="concord_cvn", facing="+Y")

    # TRIPLE STACKED ANGLED RECESSED 2K TACTICAL DISPLAYS (Primary wide lower gunnery + Dual angled upper monitors!)
    b.push_tr((0.0, +0.10, 1.07), (math.radians(-18.0), 0.0, 0.0))
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(0.0, 0.020, 0.0), width=1.06, height=0.36, depth=0.072,
        tile="cic_weapons", hood_depth=0.042,
        bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_cyan",
    )
    b.pop_xform()

    for sx, tile_k in ((-1.0, "fleet_tactical"), (+1.0, "shield_matrix")):
        b.push_tr((sx * 0.35, +0.18, 1.38), (math.radians(-6.0), 0.0, sx * math.radians(-14.0)))
        t3.add_recessed_mfd_bezel_screen(
            ad, center=(0.0, 0.020, 0.0), width=0.60, height=0.32, depth=0.068,
            tile=tile_k, hood_depth=0.038,
            bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_cyan",
        )
        b.pop_xform()

    # TOP STATUS ANNUNCIATOR BAR above screens!
    b.chamfer_box((0.0, +0.20, 1.59), (1.28, 0.14, 0.11), cut=0.018, mat="aw_hull_naval_slate", bucket="mech", axis="Y")
    b.mfd_quad((0.0, +0.126, 1.59), 1.14, 0.085, tile="cic_alert_ribbon", facing="-Y")
    for sx in (-0.60, +0.60):
        b.box((sx, +0.126, 1.59), (0.04, 0.016, 0.065), "aw_emi_emerald" if sx < 0 else "aw_emi_amber_warn", bucket="raw")

    # DESK HARDWARE: Machined bronze-ringed targeting trackball, firing grip stick, keypad & guarded weapons-free breakers!
    b.chamfer_box((+0.14, -0.24, 0.925), (0.22, 0.22, 0.036), cut=0.015, mat="aw_int_charcoal_trim", bucket="fine")
    b.ring((+0.14, -0.24, 0.946), 0.064, 0.048, 0.018, "aw_accent_champagne_bronze", segs=22, bucket="fine")
    b.sphere((+0.14, -0.24, 0.955), 0.046, "aw_titanium_bare", u_segs=24, v_segs=16, bucket="smooth")
    # Far-right ergonomic gunnery fire-control stick + ordnance auth keypad
    t3.add_machined_anchor_flange(
        ad, center=(+0.48, -0.22, 0.916), outer_r=0.062, inner_r=0.034, height=0.024,
        bolt_count=6, gusset_count=0, mat="chrome", bolt_mat="brass",
    )
    b.cylinder((+0.48, -0.22, 1.02), 0.024, 0.18, "aw_hose_rubber", segs=16, bucket="smooth", rot=(0.14, 0.0, 0.0))
    b.cylinder((+0.48, -0.20, 1.115), 0.014, 0.018, "aw_emi_crimson", segs=12, bucket="raw")
    b.box((+0.48, -0.19, 1.06), (0.014, 0.024, 0.036), "aw_accent_crimson", bucket="fine")
    t3.add_keypad_access_terminal(
        ad, center=(-0.08, -0.24, 0.928), width=0.14, height=0.20, depth=0.030,
        rot=(-math.pi * 0.5, 0.0, 0.0), housing_mat="gunmetal", recess_mat="dark",
        key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_green",
    )
    # Left desk: Guarded crimson Weapons-Free toggle breaker bank + glowing status LEDs
    t3.add_industrial_toggle_breaker_panel(
        ad, center=(-0.42, -0.24, 0.930), width=0.38, height=0.22, depth=0.038,
        cols=5, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0),
        panel_mat="dark", frame_mat="brass", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_red",
    )
    b.status_bar_leds((-0.42, -0.37, 0.922), width=0.28, height=0.024, segments=6, lit_count=5,
                      glow_mat="aw_emi_crimson", rot=(-math.pi * 0.5, 0.0, 0.0))


def build_aw_bridge_overhead_status_bar(b: AurelianBuilder) -> None:
    """24. Cantilevered ceiling-hung wide bridge fleet-status & alert ribbon display (CONDITION GREEN // FLEET LINK ACTIVE)."""
    ad = _aw_ad(b)

    # Local origin Z = 0.00 at display centerline; ceiling mounting flange at Z = +0.46 m!
    # 1. HEAVY CANTILEVERED CEILING SUSPENSION TRUSSES, ANCHOR FLANGES, GUSSETS & OVERHEAD CONDUIT LOOMS
    for sx in (-1.18, +1.18):
        b.chamfer_box((sx, +0.06, 0.43), (0.36, 0.44, 0.06), cut=0.025, mat="aw_hull_battleship_grey", bucket="heavy")
        t3.add_machined_anchor_flange(
            ad, center=(sx, +0.06, 0.40), outer_r=0.15, inner_r=0.075, height=0.055,
            bolt_count=6, gusset_count=4, rot=(math.pi, 0.0, 0.0), mat="gunmetal", bolt_mat="brass",
        )
        b.beam((sx, +0.06, 0.41), (sx, +0.04, 0.12), 0.12, 0.16, "aw_int_slate_frame", bucket="heavy")
        b.beam((sx, +0.20, 0.41), (sx, +0.08, 0.14), 0.06, 0.06, "aw_accent_champagne_bronze", bucket="mech")
        t3.add_gusset_bracket_rib(
            ad, center=(sx, +0.10, 0.16), length=0.16, height=0.22, thick=0.022,
            flange_w=0.056, lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="brass",
        )
        t3.add_cable_gland_junction_box(
            ad, center=(sx * 0.66, +0.14, 0.24), width=0.22, height=0.16, depth=0.06,
            glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi),
            box_mat="frame", lid_mat="gunmetal", gland_mat="brass", led_mat="emi_cyan",
        )
    # Rear ceiling cable conduit spine + braided multi-strand power/data looms connecting trusses
    b.tube((-1.24, +0.16, 0.30), (+1.24, +0.16, 0.30), 0.032, "aw_pipe_power_amber", segs=14)
    b.tube((-1.24, +0.22, 0.24), (+1.24, +0.22, 0.24), 0.026, "aw_pipe_coolant_cyan", segs=14)
    t3.add_braided_hose_loom(
        ad, p0=(-1.18, +0.16, 0.34), p1=(-0.42, +0.18, 0.26),
        p2=(+0.42, +0.18, 0.26), p3=(+1.18, +0.16, 0.34),
        radius=0.015, strands=2, segs=22, ring_segs=10, n_clamps=4,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )

    # 2. WIDE SCULPTED RIBBON DISPLAY CHASSIS (3.40 m wide, tilted downward +14 deg toward bridge crew!)
    b.push_tr((0.0, 0.0, 0.0), (math.radians(+14.0), 0.0, 0.0))
    b.chamfer_box((0.0, +0.06, 0.0), (3.40, 0.26, 0.40), cut=0.045, mat="aw_int_slate_frame", bucket="heavy", axis="Y")
    b.chamfer_box((0.0, -0.055, 0.0), (3.16, 0.045, 0.34), cut=0.028, mat="aw_accent_champagne_bronze", bucket="mech", axis="Y")
    b.box((0.0, -0.072, 0.0), (2.72, 0.024, 0.30), "aw_int_charcoal_trim", bucket="fine")
    # RAZOR-CRISP 8:1 2K NAVAL RIBBON DISPLAY: "CONDITION GREEN // FLEET LINK ACTIVE"!
    b.mfd_quad((0.0, -0.086, 0.0), 2.58, 0.26, tile="bridge_status_ribbon", facing="-Y")
    # Top & bottom bronze riveted bezel seam strips + rear chassis cooling louvers
    for sz in (-0.185, +0.185):
        t3.add_rivet_seam_strip(
            ad, p0=(-1.56, -0.06, sz), p1=(+1.56, -0.06, sz),
            width=0.036, thick=0.008, pitch=0.14, rivet_r=0.005, up=(0.0, -1.0, 0.0),
            strip_mat="brass", rivet_mat="chrome",
        )
    for rx in (-0.85, 0.0, +0.85):
        t3.add_angled_louver_vent_grille(
            ad, center=(rx, +0.165, 0.0), width=0.68, height=0.22, depth=0.028,
            blade_count=5, angle_deg=28.0, rot=(0.0, 0.0, math.pi),
            frame_mat="dark", blade_mat="gunmetal", bolt_mat="brass",
        )

    # Flanking Armored Alert Condition Opaque Fresnel Strobe Pods & Overhead Guarded Breaker Switches!
    for sx in (-1.50, +1.50):
        b.chamfer_box((sx, -0.04, 0.0), (0.24, 0.14, 0.30), cut=0.02, mat="aw_hull_battleship_grey", bucket="mech", axis="Y")
        t3.add_fresnel_strobe_beacon(
            ad, center=(sx, -0.045, +0.065), radius=0.044, height=0.068, guard_posts=4,
            rot=(math.pi * 0.5, 0.0, 0.0), base_mat="gunmetal", cage_mat="dark",
            reflector_mat="chrome", emitter_mat="emi_green",
        )
        t3.add_fresnel_strobe_beacon(
            ad, center=(sx, -0.045, -0.065), radius=0.040, height=0.064, guard_posts=4,
            rot=(math.pi * 0.5, 0.0, 0.0), base_mat="gunmetal", cage_mat="dark",
            reflector_mat="chrome", emitter_mat="emi_amber",
        )

    # Underside recessed warm bridge task downlight diffusers + guarded overhead status breakers!
    for lx in (-1.05, -0.35, +0.35, +1.05):
        b.box((lx, +0.02, -0.195), (0.46, 0.09, 0.022), "aw_int_charcoal_trim", bucket="fine")
        b.box((lx, +0.02, -0.208), (0.38, 0.055, 0.012), "aw_emi_warm_cove", bucket="raw")
    for bx in (-0.70, +0.70):
        t3.add_industrial_toggle_breaker_panel(
            ad, center=(bx, +0.04, -0.195), width=0.22, height=0.14, depth=0.026,
            cols=4, rows=1, rot=(math.pi * 0.5, 0.0, 0.0),
            panel_mat="dark", frame_mat="brass", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_cyan",
        )
    b.pop_xform()


BRIDGE_BUILDERS: dict[str, tuple[Callable[[AurelianBuilder], None], dict]] = {
    "aw_bridge_captains_throne":      (build_aw_bridge_captains_throne,      {"category": "3_bridge", "size_m": [1.72, 1.72, 1.88], "role": "captains_throne"}),
    "aw_bridge_fleet_holo_table":     (build_aw_bridge_fleet_holo_table,     {"category": "3_bridge", "size_m": [2.56, 2.56, 1.58], "role": "fleet_holo_table"}),
    "aw_bridge_helm_station_wrap":    (build_aw_bridge_helm_station_wrap,    {"category": "3_bridge", "size_m": [2.62, 1.15, 1.18], "role": "helm_station"}),
    "aw_bridge_panoramic_mullion_bay":(build_aw_bridge_panoramic_mullion_bay,{"category": "3_bridge", "size_m": [3.80, 1.24, 3.20], "role": "bridge_windows"}),
    "aw_bridge_cic_weapons_console":  (build_aw_bridge_cic_weapons_console,  {"category": "3_bridge", "size_m": [1.45, 0.94, 1.65], "role": "cic_weapons"}),
    "aw_bridge_overhead_status_bar":  (build_aw_bridge_overhead_status_bar,  {"category": "3_bridge", "size_m": [3.40, 0.62, 0.72], "role": "overhead_status"}),
}
