"""Military Citadel v4.5 Polish Composer (`military_v4_5_composer.py`).

Directly implements Military v4.5 upgrades on top of SpaceGame's Tier-1 `micro_kit.py`,
`micro_kit_variants.py` (`military_heavy` ERA / Blast-Lock / Searchlight / Phased-ECM /
Gunner Deck variants), and real sculpted 171k-tri Wyvern V4.5 gunships:

  1. Unified Single Double-Wide Central Carrier Runway (`m45_double_wide_carrier_arm_144m`):
     - Purpose-adapted 44m-wide x 144m-long seamless central carrier deck built with the
       EXACT same design language as the 22m flanking wing arms (`m45_single_wide_carrier_arm_144m`).
     - Zero split seam, zero doubled inner curbs, zero V-notch prow: continuous 44m deck with
       twin landing lanes, octagonal sci-fi reticles (ZERO helicopter 'H'), recessed angled 3D
       jet-blast deflectors, flush central spine gutter, integrated under-deck wide box-truss
       keel, unified twin-pier portal bents, outer perimeter catwalks & floodlights, and ONE
       crisp pair of outer red/cyan laser approach rails!
  2. 100% World-Aligned Dual-Scale Scanned PBR + 3D Architectural Relief on ALL Monoliths:
     - True World-Space (`Geometry.Position`) dual-scale box-projected CC0 scanned PBR maps
       (`concrete_brutalist`, `painted_steel`, `asphalt_pad`, `brushed_titanium`, `cliff_rock`)
       at crisp architectural tile scale (0.06-0.12 macro + 0.24-0.30 detail), layered with
       vertical meltwater/rain grime streaks, architectural AO crevice darkening, edge wear,
       alpine snow/frost accumulation on upward slopes, and high-definition normal+bump relief!
     - Real 3D concrete formwork reveals, expansion-joint channels, chamfered buttress ribs,
       recessed intake louvers, armored blast doors, and `scifi_signage_atlas` hull markings
       across the 320m Bastion, 220m Upper Plinth, 64m Piers, Hangar Hoods, and Command Towers!
  3. Upgraded Hand-Crafted Small-Scale (~65m) Frontier Recon Outpost (`m45_outpost_command_bunker`):
     - Purpose-sculpted overhanging armored Recon Command Bunker with multi-tiered beveled
       roof armor plates, deep recessed ballistic visor bays with thick armored brow hoods,
       `military_heavy` ERA panels, Blast-Lock Portal, Armored Gunner Deck, Armored Searchlights,
       Armored Phased-ECM dish, bolted cryo-fuel manifolds, and richly textured rock-anchored
       concrete retaining plinth!
  4. NEW Mid-Scale (~180m) Mountain-Ridge Tactical Garrison Airbase (`m45_garrison_hangar_monolith`):
     - Completes the 3-tier military scale spectrum (65m Outpost -> 180m Garrison -> 550m Citadel).
     - Unified double-deck armored barracks + enclosed hangar monolith, ONE adapted single-wide
       cantilevered carrier deck (`22m x 84m`), 2 Wyvern V4.5s on deployed gear, compact 32m
       tactical control tower, dual railgun emplacements, and textured rock-retaining bastion wall!

Does NOT modify `military_v4_composer.py`, `micro_kit.py`, or `micro_kit_variants.py`.
Compatible with Blender 4.2+ and Blender 5.2.1 (Cycles OptiX GPU + OpenImageDenoise).
"""

from __future__ import annotations

import json
import math
import os
import sys
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import greeble_detail_lib as gdl  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import military_v4_composer as m4  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

MIL45_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "military_v4_5")

# Pure ARD35_MIL45-canonical material slot mapping for greeble_detail_lib (zero stray material slots!)
_MIL45_PAL: dict[str, str] = {
    "concrete": "mk_concrete",
    "armor": "mk_armor_hull",
    "gunmetal": "mk_gunmetal",
    "frame": "mk_steel_frame",
    "dark": "mk_steel_dark",
    "chrome": "mk_steel_frame",
    "grate": "mk_grate",
    "accent": "mk_accent_paint",
    "hazard": "mk_accent_paint",
    "pipe_a": "mk_steel_frame",
    "pipe_b": "mk_gunmetal",
    "valve": "mk_accent_paint",
    "emi_cyan": "mk_emissive_cyan",
    "emi_amber": "mk_emissive_amber",
    "emi_warm": "mk_emissive_warm",
    "emi_red": "mk_emissive_red",
}

# Wave 6J AAA Tier-3 Palette (100% ARD35_MIL45 / MIL45_vesper canonical `mk_*` slots — ZERO translucent `mk_glass`!)
MIL45_TIER3_PALETTE: dict[str, str] = {
    "hull": "mk_armor_hull",
    "gunmetal": "mk_gunmetal",
    "frame": "mk_steel_frame",
    "dark": "mk_steel_dark",
    "chrome": "mk_steel_frame",
    "brass": "mk_accent_paint",
    "copper": "mk_accent_paint",
    "rubber": "mk_steel_dark",
    "fabric": "mk_steel_dark",
    "wood": "mk_gunmetal",
    "concrete": "mk_concrete",
    "grate": "mk_grate",
    "ceramic": "mk_ceramic_tile",
    "accent": "mk_accent_paint",
    "accent_red": "mk_emissive_red",
    "accent_blue": "mk_armor_hull",
    "hazard": "mk_accent_paint",
    "emi_cyan": "mk_emissive_cyan",
    "emi_amber": "mk_emissive_amber",
    "emi_warm": "mk_emissive_warm",
    "emi_red": "mk_emissive_red",
    "emi_green": "mk_emissive_cyan",
    "ui_screen": "mk_ui_screen",
    "signage": "mk_signage_plate",
}


# ==============================================================================================
# Wave 6J AAA Tier-3 Hero Tactical Garrison Upgrades (18/18 `military_v4_5` Hero Compositions)
# Strictly preserves EVERY carved Track M3/M4 interior room, open blast portal, elevator shaft,
# hangar mouth, flat carrier deck, and outer bounding footprint (<= 3% drift, ZERO `mk_glass`!)
# ==============================================================================================

def _t3_single_carrier_arm(b: mk.MicroBuilder, length: float) -> None:
    y_taper = -(length - 20.0)
    y_tip = -length
    # Flush carrier deck tie-down D-rings along flanks (center touchdown lane & deck 100% walkable!)
    for ty in (-18.0, -44.0, -64.0 if length < 100.0 else -96.0):
        for sx in (-9.6, 9.6):
            t3.add_tie_down_d_ring_recess(b, center=(sx, ty, 0.025), size=0.38, palette=MIL45_TIER3_PALETTE)
    # Prow cheek reactive armor skirts & Fresnel approach beacons
    for sx in (-1.0, 1.0):
        t3.add_ballistic_reactive_armor_tile(b, center=(sx * 11.15, -26.0, -0.78), width=2.4, height=1.10, thick=0.14, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5), palette=MIL45_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 6.8, y_tip + 0.4, 0.14), radius=0.18, height=0.36, emitter_mat="emi_amber", palette=MIL45_TIER3_PALETTE)
    # Under-deck flanged fuel/coolant elbow manifold + service junction box
    t3.add_flanged_pipe_elbow_manifold(b, center=(-5.8, y_taper * 0.5, -3.55), pipe_r=0.30, bend_r=0.62, bolt_count=8, palette=MIL45_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(10.45, -14.0, 0.42), width=0.58, height=0.52, depth=0.22, palette=MIL45_TIER3_PALETTE)


def _t3_m45_single_wide_carrier_arm_144m(b: mk.MicroBuilder) -> None:
    _t3_single_carrier_arm(b, 144.0)


def _t3_m45_single_wide_carrier_arm_84m(b: mk.MicroBuilder) -> None:
    _t3_single_carrier_arm(b, 84.0)


def _t3_m45_double_wide_carrier_arm_144m(b: mk.MicroBuilder) -> None:
    # Flush outer-lane tie-down D-rings & Fresnel approach beacons (twin landing lanes 100% flat & walkable!)
    for ty in (-24.0, -64.0, -104.0):
        for sx in (-19.6, 19.6):
            t3.add_tie_down_d_ring_recess(b, center=(sx, ty, 0.025), size=0.42, palette=MIL45_TIER3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_fresnel_strobe_beacon(b, center=(sx * 14.4, -143.6, 0.16), radius=0.22, height=0.42, emitter_mat="emi_amber", palette=MIL45_TIER3_PALETTE)
        t3.add_ballistic_reactive_armor_tile(b, center=(sx * 22.30, -36.0, -0.88), width=3.0, height=1.25, thick=0.16, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5), palette=MIL45_TIER3_PALETTE)
        t3.add_cable_gland_junction_box(b, center=(sx * 20.6, -16.0, 0.55), width=0.68, height=0.62, depth=0.24, palette=MIL45_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(-11.2, -62.0, -4.35), pipe_r=0.38, bend_r=0.72, bolt_count=8, palette=MIL45_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-11.2, -14.0, -3.75), radius=0.24, spokes=5, stem_h=0.22, wheel_mat="accent", palette=MIL45_TIER3_PALETTE)


def _t3_m45_viaduct_pier_64m(b: mk.MicroBuilder) -> None:
    # Pier collar reactive armor skirts, upper catwalk junction cabinets & Fresnel obstruction beacons (-68m foundation preserved!)
    for ang in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
        ca, sa = math.cos(ang), math.sin(ang)
        t3.add_fresnel_strobe_beacon(b, center=(ca * 9.5, sa * 9.5, -9.85), radius=0.20, height=0.40, emitter_mat="emi_red", palette=MIL45_TIER3_PALETTE)
    for sy in (-1.0, 1.0):
        t3.add_ballistic_reactive_armor_tile(b, center=(0.0, sy * 8.15, -11.0), width=2.8, height=1.65, thick=0.16, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi), palette=MIL45_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(4.4, -7.8, -9.4), width=0.88, height=1.05, depth=0.28, palette=MIL45_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-4.4, -7.8, -9.8), radius=0.20, spokes=5, stem_h=0.18, wheel_mat="accent", palette=MIL45_TIER3_PALETTE)


def _t3_m45_pier_bent_tie_32m(b: mk.MicroBuilder) -> None:
    # Bent cross-beam reactive armor plates, flanged hydraulic manifold, valve shutoffs & Fresnel beacons
    for sy in (-1.0, 1.0):
        t3.add_ballistic_reactive_armor_tile(b, center=(0.0, sy * 3.22, -10.5), width=3.2, height=1.55, thick=0.16, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi), palette=MIL45_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(0.0, -3.45, -11.7), pipe_r=0.22, bend_r=0.48, bolt_count=8, palette=MIL45_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-5.5, -3.55, -11.7), radius=0.20, spokes=5, stem_h=0.18, wheel_mat="accent", palette=MIL45_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(-12.5, -3.3, -8.0), radius=0.18, height=0.36, emitter_mat="emi_amber", palette=MIL45_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(+12.5, -3.3, -8.0), radius=0.18, height=0.36, emitter_mat="emi_amber", palette=MIL45_TIER3_PALETTE)


def _t3_m45_grand_bastion_monolith_320m(b: mk.MicroBuilder) -> None:
    # Strictly OUTSIDE all carved Track M3 cavities & portals:
    # Portal 1 is X in [-2.45, +2.45], Y in [20.2, 23.8]; Portal 2 is X in [11.4, 20.6], Y in [20.2, 23.8];
    # Portal 3 (2F) is X in [-5.6, +5.6], Z in [4.45, 7.8].
    # 1. Keypad access terminals & hydraulic blast-shutter rams flanking open Portal 1 & Portal 2 jambs!
    for kx in (-3.25, +3.25, +10.55, +21.45):
        t3.add_keypad_access_terminal(b, center=(kx, 21.15, 1.58), width=0.26, height=0.38, depth=0.075, palette=MIL45_TIER3_PALETTE)
    for hx in (-3.65, +3.65):
        t3.add_telescoping_hydraulic_piston(b, p0=(hx, 21.10, 0.35), p1=(hx, 21.10, 3.45), barrel_r=0.14, palette=MIL45_TIER3_PALETTE)
    # 2. Front wing glacis reactive armor skirts + overhanging hangar brow Fresnel aviation beacons!
    for sx in (-1.0, 1.0):
        t3.add_ballistic_reactive_armor_tile(b, center=(sx * 46.0, -29.2, 2.6), width=3.8, height=2.6, thick=0.20, palette=MIL45_TIER3_PALETTE)
        t3.add_cable_gland_junction_box(b, center=(sx * 23.2, -5.0, 22.8), width=1.25, height=1.45, depth=0.36, palette=MIL45_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 24.0, -4.6, 32.8), radius=0.28, height=0.56, emitter_mat="emi_red", palette=MIL45_TIER3_PALETTE)
        t3.add_flanged_pipe_elbow_manifold(b, center=(sx * 82.0, 38.0, 33.4), pipe_r=0.28, bend_r=0.58, bolt_count=8, palette=MIL45_TIER3_PALETTE)


def _t3_m45_grand_upper_citadel_220m(b: mk.MicroBuilder) -> None:
    # Strictly clear of carved High-Command vault `((-20,-33,-0.3), (+20,+4,9.2))`!
    for sx in (-1.0, 1.0):
        t3.add_ballistic_reactive_armor_tile(b, center=(sx * 24.0, -47.4, 4.4), width=3.8, height=2.6, thick=0.20, palette=MIL45_TIER3_PALETTE)
        t3.add_cable_gland_junction_box(b, center=(sx * 38.0, -42.6, 2.2), width=1.18, height=1.35, depth=0.34, palette=MIL45_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 92.0, -32.0, 25.1), radius=0.28, height=0.56, emitter_mat="emi_red", palette=MIL45_TIER3_PALETTE)
        t3.add_flanged_pipe_elbow_manifold(b, center=(sx * 64.0, 4.0, 25.4), pipe_r=0.28, bend_r=0.58, bolt_count=8, palette=MIL45_TIER3_PALETTE)
    t3.add_keypad_access_terminal(b, center=(-34.2, -48.2, 1.65), width=0.26, height=0.38, depth=0.075, palette=MIL45_TIER3_PALETTE)


def _t3_command_tower(b: mk.MicroBuilder, hs: float, xy_scale: float) -> None:
    # Strictly clear of South blast portal `((-2.35,-14.2,-0.05),(+2.35,-5.8,3.65))`,
    # vertical elevator core `((-2.15,-0.15,-0.1),(+2.15,+4.15,z_hq+0.3))`, and 360-deg bridge windows!
    y_portal = -12.0 * xy_scale
    for sx in (-1.0, 1.0):
        t3.add_keypad_access_terminal(b, center=(sx * 3.15, y_portal - 0.85, 1.55), width=0.24, height=0.34, depth=0.068, palette=MIL45_TIER3_PALETTE)
        t3.add_ballistic_reactive_armor_tile(
            b,
            center=(sx * 13.65 * xy_scale, 0.0, 3.4 * hs),
            width=2.8 * xy_scale,
            height=2.2 * hs,
            thick=0.18,
            rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            palette=MIL45_TIER3_PALETTE,
        )
        t3.add_fresnel_strobe_beacon(b, center=(sx * 8.2 * xy_scale, -7.2 * xy_scale, 56.1 * hs), radius=0.22 * xy_scale, height=0.44 * xy_scale, emitter_mat="emi_red", palette=MIL45_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 8.2 * xy_scale, +7.2 * xy_scale, 56.1 * hs), radius=0.22 * xy_scale, height=0.44 * xy_scale, emitter_mat="emi_red", palette=MIL45_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(-4.8 * xy_scale, y_portal - 0.55, 2.0), width=0.92 * xy_scale, height=1.05, depth=0.28, palette=MIL45_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(-4.6 * xy_scale, 9.6 * xy_scale, 12.0 * hs), pipe_r=0.20 * xy_scale, bend_r=0.44 * xy_scale, bolt_count=6, palette=MIL45_TIER3_PALETTE)


def _t3_m45_command_monolith_56m(b: mk.MicroBuilder) -> None:
    _t3_command_tower(b, hs=1.0, xy_scale=1.0)


def _t3_m45_garrison_control_tower_32m(b: mk.MicroBuilder) -> None:
    _t3_command_tower(b, hs=0.58, xy_scale=0.66)


def _t3_m45_squadron_hangar_34m(b: mk.MicroBuilder) -> None:
    # Open 22m hangar bay (`X in [-11, +11], Y in [-18, +14], Z in [0, 11.4]`) 100% unobstructed!
    for sx in (-1.0, 1.0):
        t3.add_keypad_access_terminal(b, center=(sx * 11.95, -18.12, 1.55), width=0.24, height=0.36, depth=0.070, palette=MIL45_TIER3_PALETTE)
        t3.add_telescoping_hydraulic_piston(b, p0=(sx * 12.8, -18.2, 0.4), p1=(sx * 12.8, -18.2, 4.4), barrel_r=0.16, palette=MIL45_TIER3_PALETTE)
        t3.add_ballistic_reactive_armor_tile(b, center=(sx * 14.2, -18.15, 2.6), width=2.4, height=2.0, thick=0.16, palette=MIL45_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 12.8, -21.2, 16.9), radius=0.22, height=0.44, emitter_mat="emi_amber", palette=MIL45_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(-14.0, -18.18, 6.2), width=0.98, height=1.10, depth=0.28, palette=MIL45_TIER3_PALETTE)


def _t3_m45_outpost_command_bunker(b: mk.MicroBuilder) -> None:
    # Strictly clear of carved 1F/2F interiors, Front Porch Doorway `((-2.35,-9.8,-0.05),(+2.35,-7.0,3.65))`,
    # and 2F Panoramic Visor `((-5.4,-9.5,5.85),(+5.4,-7.3,7.85))`!
    for sx in (-1.0, 1.0):
        t3.add_keypad_access_terminal(b, center=(sx * 3.45, -9.65, 1.55), width=0.22, height=0.32, depth=0.064, palette=MIL45_TIER3_PALETTE)
        t3.add_ballistic_reactive_armor_tile(b, center=(sx * 6.4, -8.35, 1.25), width=2.4, height=1.35, thick=0.14, palette=MIL45_TIER3_PALETTE)
        t3.add_telescoping_hydraulic_piston(b, p0=(sx * 3.9, -9.68, 0.35), p1=(sx * 3.9, -9.68, 3.85), barrel_r=0.11, palette=MIL45_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 5.2, 1.8, 10.65), radius=0.16, height=0.32, emitter_mat="emi_red", palette=MIL45_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(0.0, 8.28, 1.6), pipe_r=0.14, bend_r=0.32, bolt_count=6, palette=MIL45_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(0.0, 8.42, 1.6), radius=0.15, spokes=5, stem_h=0.15, wheel_mat="accent", palette=MIL45_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(-6.2, -8.25, 3.6), width=0.72, height=0.74, depth=0.22, palette=MIL45_TIER3_PALETTE)


def _t3_m45_garrison_hangar_monolith(b: mk.MicroBuilder) -> None:
    # Strictly clear of ALL carved Track M3+M4 cavities & portals:
    # Door A `((-27.85,-17.2,-0.05),(-23.15,-14.0,3.65))`, Door B `((-5.8,-5.65,-0.05),(+3.8,+0.65,3.65))`,
    # Hangar Bay `X in [+2.5, +29.5], Y in [-20, +18]`, Elevator Shaft `((-19.7,+9.3,7.9),(-15.3,+13.7,21.5))`!
    # 1. Keypad access terminals & hydraulic rams flanking Door A on outer jamb piers!
    for kx in (-28.65, -22.35):
        t3.add_keypad_access_terminal(b, center=(kx, -16.95, 1.55), width=0.24, height=0.34, depth=0.068, palette=MIL45_TIER3_PALETTE)
        t3.add_telescoping_hydraulic_piston(b, p0=(kx + (-0.45 if kx < -25.0 else 0.45), -16.95, 0.35), p1=(kx + (-0.45 if kx < -25.0 else 0.45), -16.95, 3.65), barrel_r=0.12, palette=MIL45_TIER3_PALETTE)
    # 2. Hangar mouth outer cheek keypad terminals, reactive armor skirts & flush interior hangar tie-down D-rings!
    for hx in (1.45, 30.55):
        t3.add_keypad_access_terminal(b, center=(hx, -20.15, 1.55), width=0.24, height=0.36, depth=0.070, palette=MIL45_TIER3_PALETTE)
    for rx in (-36.5, -14.5):
        t3.add_ballistic_reactive_armor_tile(b, center=(rx, -16.12, 2.2), width=3.2, height=1.9, thick=0.16, palette=MIL45_TIER3_PALETTE)
    for tx in (8.0, 24.0):
        for ty in (-12.0, +6.0):
            t3.add_tie_down_d_ring_recess(b, center=(tx, ty, 0.03), size=0.38, palette=MIL45_TIER3_PALETTE)
    # 3. Roof parapet Fresnel aviation beacons & barracks-to-hangar flanged coolant valve
    for fx, fy, fz in ((-41.0, -13.0, 20.0), (16.0 - 15.5, -24.5, 19.6), (16.0 + 15.5, -24.5, 19.6)):
        t3.add_fresnel_strobe_beacon(b, center=(fx, fy, fz), radius=0.22, height=0.44, emitter_mat="emi_red" if fx < 0 else "emi_amber", palette=MIL45_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-4.0, -5.2, 21.6), radius=0.22, spokes=5, stem_h=0.20, wheel_mat="accent", palette=MIL45_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(-14.5, -16.15, 4.4), width=0.92, height=0.98, depth=0.28, palette=MIL45_TIER3_PALETTE)


def _t3_m45_outpost_barricade_16m(b: mk.MicroBuilder) -> None:
    for bx in (-4.25, 0.0, +4.25):
        t3.add_ballistic_reactive_armor_tile(b, center=(bx, -1.16, 2.25), width=2.2, height=0.88, thick=0.10, palette=MIL45_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(0.0, 1.24, 1.05), pipe_r=0.11, bend_r=0.24, bolt_count=6, palette=MIL45_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(0.0, 1.38, 1.05), radius=0.14, spokes=5, stem_h=0.14, wheel_mat="accent", palette=MIL45_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(-4.25, 1.22, 1.65), width=0.62, height=0.58, depth=0.18, rot=(0.0, 0.0, math.pi), palette=MIL45_TIER3_PALETTE)
    for sx in (-7.6, +7.6):
        t3.add_fresnel_strobe_beacon(b, center=(sx, 0.0, 3.62), radius=0.12, height=0.24, emitter_mat="emi_amber", palette=MIL45_TIER3_PALETTE)


def _t3_m4_hangar_trench_cowl_64m(b: mk.MicroBuilder) -> None:
    for ry in (-20.0, 0.0, +20.0):
        t3.add_ballistic_reactive_armor_tile(b, center=(18.65, ry, 2.4), width=3.4, height=2.0, thick=0.18, rot=(0.0, 0.0, math.pi * 0.5), palette=MIL45_TIER3_PALETTE)
    t3.add_keypad_access_terminal(b, center=(0.48, -26.0, 1.55), width=0.24, height=0.36, depth=0.070, rot=(0.0, 0.0, -math.pi * 0.5), palette=MIL45_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(0.48, +26.0, 1.85), width=0.92, height=1.02, depth=0.28, rot=(0.0, 0.0, -math.pi * 0.5), palette=MIL45_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(0.25, 0.0, 5.0), radius=0.22, spokes=5, stem_h=0.20, wheel_mat="accent", palette=MIL45_TIER3_PALETTE)
    for ry in (-28.0, +28.0):
        t3.add_fresnel_strobe_beacon(b, center=(13.8, ry, 18.65), radius=0.24, height=0.48, emitter_mat="emi_red", palette=MIL45_TIER3_PALETTE)


def _t3_m4_carrier_deck_32m(b: mk.MicroBuilder) -> None:
    # Flush deck tie-down D-rings & deck-edge Fresnel markers (top deck Z=0.015 100% flat & walkable!)
    for tx in (-10.0, +10.0):
        for ty in (-10.0, +10.0):
            t3.add_tie_down_d_ring_recess(b, center=(tx, ty, 0.020), size=0.40, palette=MIL45_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(tx * 1.54, -15.4, 0.06), radius=0.14, height=0.28, emitter_mat="emi_amber", palette=MIL45_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(tx * 1.54, +15.4, 0.06), radius=0.14, height=0.28, emitter_mat="emi_cyan", palette=MIL45_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(0.0, -8.2, -2.15), pipe_r=0.30, bend_r=0.60, bolt_count=8, palette=MIL45_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(0.0, -16.10, -1.05), width=0.98, height=0.84, depth=0.28, palette=MIL45_TIER3_PALETTE)


def _t3_m4_carrier_prow_32m(b: mk.MicroBuilder) -> None:
    for sx in (-1.0, 1.0):
        t3.add_tie_down_d_ring_recess(b, center=(sx * 8.5, -5.5, 0.020), size=0.38, palette=MIL45_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 9.8, -18.4, 0.24), radius=0.18, height=0.36, emitter_mat="emi_amber", palette=MIL45_TIER3_PALETTE)
        t3.add_ballistic_reactive_armor_tile(b, center=(sx * 14.9, -5.2, -0.95), width=2.8, height=1.20, thick=0.16, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5), palette=MIL45_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(-5.8, -7.8, -2.65), pipe_r=0.28, bend_r=0.55, bolt_count=8, palette=MIL45_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(0.0, -18.0, -1.25), width=1.02, height=0.76, depth=0.26, palette=MIL45_TIER3_PALETTE)


def _t3_m4_skyvault_bridge_48m(b: mk.MicroBuilder) -> None:
    for sy in (-1.0, 1.0):
        t3.add_ballistic_reactive_armor_tile(b, center=(0.0, sy * 6.72, 1.25), width=3.6, height=1.25, thick=0.16, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi), palette=MIL45_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(0.0, -3.2, -0.75), pipe_r=0.30, bend_r=0.60, bolt_count=8, palette=MIL45_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(-18.0, -6.78, 5.4), width=0.98, height=0.98, depth=0.28, palette=MIL45_TIER3_PALETTE)
    for sx in (-22.0, +22.0):
        t3.add_fresnel_strobe_beacon(b, center=(sx, 0.0, 11.25), radius=0.22, height=0.44, emitter_mat="emi_red", palette=MIL45_TIER3_PALETTE)


def _t3_m4_orbital_railgun_barbette(b: mk.MicroBuilder) -> None:
    for sx in (-1.0, 1.0):
        t3.add_ballistic_reactive_armor_tile(b, center=(sx * 5.45, -1.6, 9.0), width=2.8, height=2.0, thick=0.16, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5), palette=MIL45_TIER3_PALETTE)
        t3.add_cooling_fin_heatsink_block(b, center=(sx * 3.4, 5.2, 12.25), width=1.9, depth=1.5, height=0.26, fin_count=8, palette=MIL45_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 4.2, 5.4, 12.35), radius=0.20, height=0.40, emitter_mat="emi_red", palette=MIL45_TIER3_PALETTE)
    t3.add_keypad_access_terminal(b, center=(-2.8, 8.65, 1.55), width=0.24, height=0.36, depth=0.070, rot=(0.0, 0.0, math.pi), palette=MIL45_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+2.8, 8.65, 1.85), width=0.92, height=1.02, depth=0.28, rot=(0.0, 0.0, math.pi), palette=MIL45_TIER3_PALETTE)


MIL45_TIER3_UPGRADERS: dict[str, Any] = {
    "m45_single_wide_carrier_arm_144m": _t3_m45_single_wide_carrier_arm_144m,
    "m45_single_wide_carrier_arm_84m":  _t3_m45_single_wide_carrier_arm_84m,
    "m45_double_wide_carrier_arm_144m": _t3_m45_double_wide_carrier_arm_144m,
    "m45_viaduct_pier_64m":             _t3_m45_viaduct_pier_64m,
    "m45_pier_bent_tie_32m":            _t3_m45_pier_bent_tie_32m,
    "m45_grand_bastion_monolith_320m":  _t3_m45_grand_bastion_monolith_320m,
    "m45_grand_upper_citadel_220m":     _t3_m45_grand_upper_citadel_220m,
    "m45_command_monolith_56m":         _t3_m45_command_monolith_56m,
    "m45_garrison_control_tower_32m":   _t3_m45_garrison_control_tower_32m,
    "m45_squadron_hangar_34m":          _t3_m45_squadron_hangar_34m,
    "m45_outpost_command_bunker":       _t3_m45_outpost_command_bunker,
    "m45_garrison_hangar_monolith":     _t3_m45_garrison_hangar_monolith,
    "m45_outpost_barricade_16m":        _t3_m45_outpost_barricade_16m,
    "m4_hangar_trench_cowl_64m":        _t3_m4_hangar_trench_cowl_64m,
    "m4_carrier_deck_32m":              _t3_m4_carrier_deck_32m,
    "m4_carrier_prow_32m":              _t3_m4_carrier_prow_32m,
    "m4_skyvault_bridge_48m":           _t3_m4_skyvault_bridge_48m,
    "m4_orbital_railgun_barbette":      _t3_m4_orbital_railgun_barbette,
}


def apply_mil45_tier3(part_id: str, b: mk.MicroBuilder) -> None:
    """Applies the Wave 6J AAA Tier-3 tactical hardware upgrade for any of the 18 `military_v4_5` heroes."""
    fn = MIL45_TIER3_UPGRADERS.get(part_id)
    if fn is not None:
        fn(b)


# ==============================================================================================
# 1. World-Aligned Dual-Scale Scanned PBR Material System (Zero Flat/Bare Concrete Slabs!)
# ==============================================================================================
def _make_world_triplanar_pbr(
    name: str,
    base_id: str,
    *,
    tint: tuple[float, float, float] = (1.0, 1.0, 1.0),
    macro_scale: float = 0.08,
    detail_scale: float = 0.26,
    detail_blend: float = 0.45,
    metallic: float = 0.0,
    rough_lo: float = 0.62,
    rough_hi: float = 0.94,
    rough_bias: float = 0.0,
    normal_strength: float = 1.25,
    bump_strength: float = 0.80,
    bump_distance: float = 0.08,
    streak_amount: float = 0.35,
    snow_amount: float = 0.32,
    ao_distance: float = 2.8,
    ao_strength: float = 0.68,
    edge_wear: float = 0.35,
    is_metal: bool = False,
) -> bpy.types.Material:
    """Builds a photorealistic World-Aligned Dual-Scale Box-Projected CC0 Scanned PBR shader.

    Uses `Geometry.Position` (true world meters!) so EVERY monumental slab (20m..320m) and
    reused scaled component displays razor-sharp, consistent real-world scanned concrete/armor
    grain at BOTH 500m wide vistas and 25m architectural close-ups — with zero UV stretching,
    zero smooth CG surfaces, vertical rain/meltwater grime streaks, AO cavity shadow depth,
    edge wear, and alpine snow/frost accumulation on upward slopes!
    """
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mats_meta = pbr.list_available_materials()
    spec = mats_meta[base_id]
    maps = spec.get("maps", {})

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (*tint, 1.0)
    mat.metallic = metallic
    mat.roughness = 0.5 * (rough_lo + rough_hi)

    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1600, 120)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1280, 120)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.44)
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1600, 0)

    # Dual-scale world-aligned mapping (macro eliminates tiling at 300m; detail stays crisp at 20m!)
    mp_macro = nt.nodes.new("ShaderNodeMapping")
    mp_macro.location = (-1320, 320)
    mp_macro.inputs["Scale"].default_value = (macro_scale, macro_scale, macro_scale)
    nt.links.new(geom.outputs["Position"], mp_macro.inputs["Vector"])

    mp_detail = nt.nodes.new("ShaderNodeMapping")
    mp_detail.location = (-1320, -40)
    mp_detail.inputs["Scale"].default_value = (detail_scale, detail_scale, detail_scale)
    nt.links.new(geom.outputs["Position"], mp_detail.inputs["Vector"])

    def _box_tex(slot_key: str, cs: str, vec_out, loc):
        rel = maps.get(slot_key)
        if not rel:
            return None
        path = pbr.PBR_LIB_DIR / rel
        if not path.exists():
            return None
        n = nt.nodes.new("ShaderNodeTexImage")
        n.location = loc
        n.image = pbr._load_image_cached(path, colorspace=cs)
        n.projection = "BOX"
        n.projection_blend = 0.22
        nt.links.new(vec_out, n.inputs["Vector"])
        return n

    # Macro & detail scanned texture taps
    col_m = _box_tex("col", "sRGB", mp_macro.outputs["Vector"], (-1020, 560))
    col_d = _box_tex("col", "sRGB", mp_detail.outputs["Vector"], (-1020, 260))
    ao_m = _box_tex("ao", "Non-Color", mp_macro.outputs["Vector"], (-1020, -20))
    rough_m = _box_tex("rough", "Non-Color", mp_macro.outputs["Vector"], (-1020, -280))
    rough_d = _box_tex("rough", "Non-Color", mp_detail.outputs["Vector"], (-1020, -540))
    disp_m = _box_tex("disp", "Non-Color", mp_macro.outputs["Vector"], (-1020, -800))
    disp_d = _box_tex("disp", "Non-Color", mp_detail.outputs["Vector"], (-1020, -1060))
    nor_d = _box_tex("nor_gl", "Non-Color", mp_detail.outputs["Vector"], (-1020, -1320))

    # 1. Dual-scale Albedo + Contrast Enhancement + Palette Tint
    if col_m is not None and col_d is not None:
        col_sock = pbr._mix_rgba(nt, "MIX", detail_blend, col_m.outputs["Color"], col_d.outputs["Color"], loc=(-720, 460))
    elif col_m is not None:
        col_sock = col_m.outputs["Color"]
    else:
        col_sock = tint

    # Boost scanned concrete/metal surface texture micro-contrast so aggregate/seams pop cleanly!
    bc = nt.nodes.new("ShaderNodeBrightContrast")
    bc.location = (-560, 460)
    bc.inputs["Bright"].default_value = 0.01 if not is_metal else 0.03
    bc.inputs["Contrast"].default_value = 0.36 if base_id == "concrete_brutalist" else 0.22
    nt.links.new(col_sock, bc.inputs["Color"])
    col_sock = bc.outputs["Color"]

    if base_id == "concrete_brutalist":
        # Desaturate warm clay cast of raw concrete_wall_007 into authentic cool brutalist poured concrete!
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.location = (-400, 460)
        hsv.inputs["Saturation"].default_value = 0.32
        hsv.inputs["Value"].default_value = 1.18
        nt.links.new(col_sock, hsv.inputs["Color"])
        col_sock = hsv.outputs["Color"]
    elif base_id == "painted_steel":
        # Desaturate heavy brown rust slightly so naval/alpine military steel reads cool & tactical
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.location = (-400, 460)
        hsv.inputs["Saturation"].default_value = 0.28
        hsv.inputs["Value"].default_value = 1.48
        nt.links.new(col_sock, hsv.inputs["Color"])
        col_sock = hsv.outputs["Color"]
    elif base_id == "brushed_titanium":
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.location = (-400, 460)
        hsv.inputs["Saturation"].default_value = 0.22
        hsv.inputs["Value"].default_value = 2.05
        nt.links.new(col_sock, hsv.inputs["Color"])
        col_sock = hsv.outputs["Color"]

    col_sock = pbr._mix_rgba(nt, "MULTIPLY", 1.0, col_sock, tint, loc=(-240, 460))
    if ao_m is not None:
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.68, col_sock, ao_m.outputs["Color"], loc=(-80, 460))

    # 2. Architectural Macro Breakup (breaks up any 300m facade repetition with realistic weathering blotches)
    n_blotch = nt.nodes.new("ShaderNodeTexNoise")
    n_blotch.location = (-720, 740)
    n_blotch.inputs["Scale"].default_value = 0.038
    n_blotch.inputs["Detail"].default_value = 6.0
    n_blotch.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], n_blotch.inputs["Vector"])
    blotch_col = pbr._mix_rgba(
        nt, "MIX", n_blotch.outputs["Fac"],
        (0.72, 0.75, 0.80), (1.18, 1.16, 1.14),
        loc=(-480, 740), clamp_result=False,
    )
    col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.88, col_sock, blotch_col, loc=(80, 460))

    # 3. Subtle Organic Rain / Meltwater Grime Staining (wide natural weathering — ZERO barcode striping!)
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-720, -140)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    if streak_amount > 1e-3:
        mp_str = nt.nodes.new("ShaderNodeMapping")
        mp_str.location = (-720, 940)
        mp_str.inputs["Scale"].default_value = (0.065, 0.065, 0.020)
        nt.links.new(geom.outputs["Position"], mp_str.inputs["Vector"])

        n_str = nt.nodes.new("ShaderNodeTexNoise")
        n_str.location = (-500, 940)
        n_str.inputs["Scale"].default_value = 1.0
        n_str.inputs["Detail"].default_value = 7.0
        n_str.inputs["Roughness"].default_value = 0.70
        nt.links.new(mp_str.outputs["Vector"], n_str.inputs["Vector"])

        str_raw = pbr._map_range(nt, n_str.outputs["Fac"], 0.50, 0.86, 0.0, 1.0, loc=(-320, 940), interp="SMOOTHSTEP")
        wall_w = pbr._map_range(nt, sep_n.outputs["Z"], 0.90, 0.35, 0.0, 1.0, loc=(-320, 1100))
        str_mask = pbr._math(
            nt, "MULTIPLY",
            pbr._math(nt, "MULTIPLY", str_raw, wall_w, loc=(-140, 980)),
            streak_amount, loc=(20, 980), use_clamp=True,
        )
        col_sock = pbr._mix_rgba(nt, "MIX", str_mask, col_sock, (0.055, 0.064, 0.076), loc=(240, 460))

    # 4. Roughness (Dual-Scale Scanned Roughness + Architectural Weathering)
    if rough_m is not None and rough_d is not None:
        r_tex = pbr._mix_float(nt, detail_blend, rough_m.outputs["Color"], rough_d.outputs["Color"], loc=(-640, -360))
    elif rough_m is not None:
        r_tex = rough_m.outputs["Color"]
    else:
        r_tex = 0.5 * (rough_lo + rough_hi)
    r_shifted = pbr._math(nt, "ADD", r_tex, rough_bias, loc=(-440, -360))
    # Modulate roughness slightly by macro weathering blotches so specular sheen breaks up naturally!
    r_var = pbr._map_range(nt, n_blotch.outputs["Fac"], 0.0, 1.0, -0.10, +0.10, loc=(-440, -520))
    r_mod = pbr._math(nt, "ADD", r_shifted, r_var, loc=(-260, -360))
    rough_sock = pbr._map_range(nt, r_mod, rough_lo, rough_hi, rough_lo, rough_hi, loc=(-100, -360), clamp=True)

    metal_sock = pbr._math(nt, "ADD", metallic, 0.0, loc=(-100, -560), use_clamp=True)

    # 5. Architectural Ambient Occlusion Cavity Darkening (recesses, seams, buttress joints!)
    ao_node = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_node.samples = 8
    ao_node.only_local = False
    ao_node.location = (80, 180)
    ao_node.inputs["Distance"].default_value = ao_distance
    ao_inv = pbr._math(nt, "SUBTRACT", 1.0, ao_node.outputs["AO"], loc=(260, 180), use_clamp=True)
    ao_cav = pbr._map_range(nt, ao_inv, 0.06, 0.62, 0.0, 1.0, loc=(420, 180), interp="SMOOTHSTEP")
    ao_fac = pbr._math(nt, "MULTIPLY", ao_cav, ao_strength, loc=(580, 180), use_clamp=True)
    col_sock = pbr._mix_rgba(nt, "MIX", ao_fac, col_sock, (0.025, 0.030, 0.038), loc=(460, 460))
    rough_sock = pbr._mix_float(nt, ao_fac, rough_sock, 0.94, loc=(460, -360))

    # 6. Crisp Edge Wear (Pointiness + Fine Scuff)
    if edge_wear > 1e-3:
        n_sc = nt.nodes.new("ShaderNodeTexNoise")
        n_sc.location = (220, -680)
        n_sc.inputs["Scale"].default_value = 3.5
        n_sc.inputs["Detail"].default_value = 6.0
        nt.links.new(geom.outputs["Position"], n_sc.inputs["Vector"])
        pt_e = pbr._map_range(nt, geom.outputs["Pointiness"], 0.512, 0.585, 0.0, 1.0, loc=(400, -680), interp="SMOOTHSTEP")
        ew_fac = pbr._math(
            nt, "MULTIPLY",
            pbr._math(nt, "MULTIPLY", pt_e, n_sc.outputs["Fac"], loc=(560, -680)),
            edge_wear, loc=(700, -680), use_clamp=True,
        )
        edge_rgb = (0.56, 0.60, 0.66) if is_metal else (0.50, 0.53, 0.58)
        col_sock = pbr._mix_rgba(nt, "MIX", ew_fac, col_sock, edge_rgb, loc=(660, 460))
        if is_metal:
            rough_sock = pbr._mix_float(nt, ew_fac, rough_sock, 0.34, loc=(660, -360))
            metal_sock = pbr._mix_float(nt, ew_fac, metal_sock, 0.92, loc=(660, -560))

    # 7. High-Definition Dual-Scale World-Space Bump Relief!
    #    Using pure 3D world-space Bump driven by dual-scale scanned `disp` guarantees
    #    zero UV-tangent artifacts on BOX-projected monumental concrete & armor slabs!
    normal_sock = None

    # Macro height bump (big concrete pour lines, armor plate seams & weather pitting!)
    if disp_m is not None and bump_strength > 1e-3:
        bm_macro = nt.nodes.new("ShaderNodeBump")
        bm_macro.location = (-220, -960)
        bm_macro.inputs["Strength"].default_value = min(1.0, bump_strength * 0.92)
        bm_macro.inputs["Distance"].default_value = bump_distance * 2.2
        nt.links.new(disp_m.outputs["Color"], bm_macro.inputs["Height"])
        normal_sock = bm_macro.outputs["Normal"]

    # Detail height bump (crisp close-up aggregate/scratches!)
    if disp_d is not None and bump_strength > 1e-3:
        bm_det = nt.nodes.new("ShaderNodeBump")
        bm_det.location = (60, -960)
        bm_det.inputs["Strength"].default_value = min(1.0, bump_strength * 0.72)
        bm_det.inputs["Distance"].default_value = bump_distance
        nt.links.new(disp_d.outputs["Color"], bm_det.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, bm_det.inputs["Normal"])
        normal_sock = bm_det.outputs["Normal"]

    # 8. Alpine Snow & Frost Accumulation on Horizontal Ledges & Sloped Upper Glacis!
    subsurf_sock = None
    if snow_amount > 1e-3:
        n_sn1 = nt.nodes.new("ShaderNodeTexNoise")
        n_sn1.location = (420, -1040)
        n_sn1.inputs["Scale"].default_value = 0.085
        n_sn1.inputs["Detail"].default_value = 7.0
        n_sn1.inputs["Roughness"].default_value = 0.66
        nt.links.new(geom.outputs["Position"], n_sn1.inputs["Vector"])

        n_sn2 = nt.nodes.new("ShaderNodeTexNoise")
        n_sn2.location = (420, -1240)
        n_sn2.inputs["Scale"].default_value = 0.72
        n_sn2.inputs["Detail"].default_value = 6.0
        nt.links.new(geom.outputs["Position"], n_sn2.inputs["Vector"])

        sn_drift = pbr._mix_float(nt, 0.35, n_sn1.outputs["Fac"], n_sn2.outputs["Fac"], loc=(620, -1100))
        sn_off = pbr._math(nt, "MULTIPLY", pbr._math(nt, "SUBTRACT", sn_drift, 0.5, loc=(760, -1100)), 0.42, loc=(880, -1100))
        up_mod = pbr._math(nt, "ADD", sep_n.outputs["Z"], sn_off, loc=(880, -920))
        # Snow clings to upward ledges & catches frosted streaks on sloped concrete glacis!
        t_lo = 0.84 - snow_amount * 0.52
        t_hi = min(0.98, t_lo + 0.22)
        sn_mask = pbr._math(
            nt, "MULTIPLY",
            pbr._map_range(nt, up_mod, t_lo, t_hi, 0.0, 1.0, loc=(1020, -920), interp="SMOOTHSTEP"),
            min(1.0, snow_amount * 1.55),
            loc=(1120, -920), use_clamp=True,
        )
        snow_col = pbr._mix_rgba(nt, "MIX", n_sn2.outputs["Fac"], (0.76, 0.84, 0.94), (0.91, 0.94, 0.98), loc=(880, 620))
        col_sock = pbr._mix_rgba(nt, "MIX", sn_mask, col_sock, snow_col, loc=(960, 460))
        rough_sock = pbr._mix_float(nt, sn_mask, rough_sock, 0.64, loc=(960, -360))
        metal_sock = pbr._mix_float(nt, sn_mask, metal_sock, 0.0, loc=(960, -560))
        subsurf_sock = pbr._math(nt, "MULTIPLY", sn_mask, 0.10, loc=(1080, -560), use_clamp=True)

    nt.links.new(col_sock, bsdf.inputs["Base Color"])
    nt.links.new(rough_sock, bsdf.inputs["Roughness"])
    nt.links.new(metal_sock, bsdf.inputs["Metallic"])
    if normal_sock is not None:
        nt.links.new(normal_sock, bsdf.inputs["Normal"])
    if subsurf_sock is not None and bsdf.inputs.get("Subsurface Weight") is not None:
        nt.links.new(subsurf_sock, bsdf.inputs["Subsurface Weight"])
    return mat


def build_mil45_palette() -> dict[str, bpy.types.Material]:
    """Builds the unified v4.5 Vesper Military PBR palette covering all `mk_*`, `mkv_*` & `m4_*` slots.

    ZERO diamond-plate (`dark_metal`) on concrete/armor/trim; `rusty_grate` strictly on `mk_grate`!
    """
    mats = mk.build_theme_materials(
        "military_sherman", climate="arctic", climate_amount=0.22, wealth=0.72, wear=0.42,
    )
    # Include base variant materials first, then override military slots so everything harmonizes!
    vmats = mkv.build_variant_materials("military_heavy")
    for k, v in vmats.items():
        if k not in mats:
            mats[k] = v

    pfx = "MIL45_vesper"

    # 1. MONUMENTAL POURED CONCRETE (Real CC0 `concrete_brutalist` dual-scale world-aligned!)
    mats["mk_concrete"] = _make_world_triplanar_pbr(
        f"{pfx}_concrete_brutalist", "concrete_brutalist",
        tint=(0.36, 0.42, 0.50),
        macro_scale=0.105, detail_scale=0.34, detail_blend=0.54,
        metallic=0.0, rough_lo=0.64, rough_hi=0.95, rough_bias=0.02,
        normal_strength=1.40, bump_strength=1.00, bump_distance=0.14,
        streak_amount=0.16, snow_amount=0.22, ao_distance=3.4, ao_strength=0.76,
        edge_wear=0.38, is_metal=False,
    )

    # 2. NAVAL / CITADEL ARMOR HULL (Real CC0 `brushed_titanium` — staggered welded battleship armor plating!)
    mats["mk_armor_hull"] = _make_world_triplanar_pbr(
        f"{pfx}_armor_hull", "brushed_titanium",
        tint=(0.34, 0.40, 0.48),
        macro_scale=0.14, detail_scale=0.38, detail_blend=0.22,
        metallic=0.66, rough_lo=0.32, rough_hi=0.72, rough_bias=-0.06,
        normal_strength=1.20, bump_strength=0.82, bump_distance=0.065,
        streak_amount=0.06, snow_amount=0.14, ao_distance=2.4, ao_strength=0.68,
        edge_wear=0.45, is_metal=True,
    )

    # 3. FORGED GUNMETAL (Dark weathered staggered titanium/gunmetal structural armor, piers & brow hoods!)
    mats["mk_gunmetal"] = _make_world_triplanar_pbr(
        f"{pfx}_forged_gunmetal", "brushed_titanium",
        tint=(0.20, 0.25, 0.31),
        macro_scale=0.16, detail_scale=0.44, detail_blend=0.24,
        metallic=0.84, rough_lo=0.26, rough_hi=0.64, rough_bias=-0.08,
        normal_strength=1.12, bump_strength=0.76, bump_distance=0.055,
        streak_amount=0.05, snow_amount=0.10, ao_distance=2.0, ao_strength=0.65,
        edge_wear=0.50, is_metal=True,
    )

    # 4. STRUCTURAL STEEL FRAME (Buttress ribs, collars, Warren trusses!)
    mats["mk_steel_frame"] = _make_world_triplanar_pbr(
        f"{pfx}_steel_frame", "brushed_titanium",
        tint=(0.27, 0.33, 0.41),
        macro_scale=0.18, detail_scale=0.46, detail_blend=0.24,
        metallic=0.78, rough_lo=0.30, rough_hi=0.68, rough_bias=-0.04,
        normal_strength=1.15, bump_strength=0.74, bump_distance=0.05,
        streak_amount=0.05, snow_amount=0.08, ao_distance=1.6, ao_strength=0.62,
        edge_wear=0.48, is_metal=True,
    )

    # 5. DEEP MATTE RECESSED DARK STEEL (Expansion seams, louver cavities, blast shutters!)
    mats["mk_steel_dark"] = _make_world_triplanar_pbr(
        f"{pfx}_steel_dark", "brushed_titanium",
        tint=(0.085, 0.102, 0.130),
        macro_scale=0.20, detail_scale=0.50, detail_blend=0.25,
        metallic=0.74, rough_lo=0.36, rough_hi=0.74, rough_bias=0.04,
        normal_strength=0.95, bump_strength=0.56, bump_distance=0.04,
        streak_amount=0.04, snow_amount=0.0, ao_distance=1.4, ao_strength=0.60,
        edge_wear=0.32, is_metal=True,
    )

    # 6. WET-SLATE CARRIER FLIGHT DECK TARMAC (Real CC0 `asphalt_pad` — heated cleared dark slate, ZERO snow washout!)
    mats["mk_ceramic_tile"] = _make_world_triplanar_pbr(
        f"{pfx}_flight_deck_asphalt", "asphalt_pad",
        tint=(0.105, 0.125, 0.160),
        macro_scale=0.11, detail_scale=0.36, detail_blend=0.54,
        metallic=0.10, rough_lo=0.32, rough_hi=0.78, rough_bias=-0.08,
        normal_strength=1.30, bump_strength=0.88, bump_distance=0.065,
        streak_amount=0.06, snow_amount=0.0, ao_distance=2.0, ao_strength=0.65,
        edge_wear=0.22, is_metal=False,
    )

    # 7. TACTICAL ACCENT PAINT (Runway lanes, chevrons, military trim!)
    mats["mk_accent_paint"] = _make_world_triplanar_pbr(
        f"{pfx}_accent_paint", "brushed_titanium",
        tint=(0.92, 0.52, 0.13),
        macro_scale=0.22, detail_scale=0.52, detail_blend=0.25,
        metallic=0.24, rough_lo=0.36, rough_hi=0.72, rough_bias=-0.04,
        normal_strength=0.85, bump_strength=0.45, bump_distance=0.03,
        streak_amount=0.04, snow_amount=0.0, ao_distance=1.2, ao_strength=0.45,
        edge_wear=0.32, is_metal=False,
    )

    # 8. FLOOR/CATWALK GRATE ONLY (`rusty_grate` strictly isolated to `mk_grate`!)
    mats["mk_grate"] = pbr.get_layered_material(
        f"{pfx}_grate", "rusty_grate",
        tint=(0.34, 0.38, 0.44), climate="arctic", climate_amount=0.10,
        wealth=0.72, wear=0.42, uv_scale=0.85, triplanar=True,
        rough_bias=-0.04, metallic_override=0.82, bump_strength=0.90,
    )

    # 9. MILITARY_HEAVY VARIANT OVERRIDES (Harmonized Vesper Tactical Olive-Slate ERA & Blast Steel!)
    mats["mkv_olive_armor"] = _make_world_triplanar_pbr(
        f"{pfx}_mkv_olive_era", "brushed_titanium",
        tint=(0.28, 0.39, 0.32),
        macro_scale=0.22, detail_scale=0.55, detail_blend=0.25,
        metallic=0.48, rough_lo=0.38, rough_hi=0.78, rough_bias=0.02,
        normal_strength=1.15, bump_strength=0.78, bump_distance=0.045,
        streak_amount=0.05, snow_amount=0.10, ao_distance=1.4, ao_strength=0.64,
        edge_wear=0.48, is_metal=True,
    )
    mats["mkv_blast_steel"] = _make_world_triplanar_pbr(
        f"{pfx}_mkv_blast_steel", "brushed_titanium",
        tint=(0.17, 0.21, 0.26),
        macro_scale=0.22, detail_scale=0.55, detail_blend=0.25,
        metallic=0.86, rough_lo=0.28, rough_hi=0.66, rough_bias=-0.06,
        normal_strength=1.08, bump_strength=0.68, bump_distance=0.04,
        streak_amount=0.04, snow_amount=0.06, ao_distance=1.2, ao_strength=0.62,
        edge_wear=0.52, is_metal=True,
    )
    mats["mkv_emissive_strobe"] = pbr.get_emissive_material(f"{pfx}_mkv_strobe", (1.00, 0.12, 0.06), strength=14.0)

    # 10. GLASS, EMISSIVES, SIGNAGE & MACRO VISOR/LASER/SKYBEAM SLOTS
    mats["mk_glass"] = m4._make_clear_arch_glass(f"{pfx}_glass", tint=(0.64, 0.80, 0.90), fresnel_blend=0.14)
    mats["mk_emissive_cyan"] = pbr.get_emissive_material(f"{pfx}_cyan", (0.12, 0.88, 1.00), strength=9.2)
    mats["mk_emissive_amber"] = pbr.get_emissive_material(f"{pfx}_amber", (1.00, 0.58, 0.12), strength=9.5)
    mats["mk_emissive_warm"] = pbr.get_emissive_material(f"{pfx}_warm", (1.00, 0.88, 0.66), strength=9.2)
    mats["mk_emissive_red"] = pbr.get_emissive_material(f"{pfx}_red", (1.00, 0.12, 0.07), strength=14.0)
    mats["mk_signage_plate"] = mk._make_atlas_material(
        f"{pfx}_signage", mk.SIGNAGE_ATLAS_PATH, emission_strength=2.6, roughness=0.30, base_mult=0.28,
    )
    mats["mk_ui_screen"] = mk._make_atlas_material(
        f"{pfx}_ui", mk.UI_ATLAS_PATH, emission_strength=3.6, roughness=0.14, base_mult=0.20,
    )
    mats["m4_visor_glass"] = m4._make_reflective_visor_glass(
        f"{pfx}_visor", tint=(0.04, 0.09, 0.15), emit_rgb=(0.38, 0.80, 1.00), emit_str=3.2,
    )
    mats["m4_visor_amber"] = m4._make_reflective_visor_glass(
        f"{pfx}_visor_amber", tint=(0.08, 0.07, 0.06), emit_rgb=(1.00, 0.66, 0.24), emit_str=3.4,
    )
    mats["m4_skybeam"] = m4._make_skybeam_mat(f"{pfx}_skybeam", rgb=(0.30, 0.88, 1.00), strength=14.0)
    mats["m4_laser_red"] = pbr.get_emissive_material(f"{pfx}_laser_red", (1.00, 0.14, 0.06), strength=22.0)
    mats["m4_laser_cyan"] = pbr.get_emissive_material(f"{pfx}_laser_cyan", (0.12, 0.92, 1.00), strength=18.0)

    return mats


def _make_craggy_alpine_material_v45(name: str = "MIL45_Env_AlpineRock") -> bpy.types.Material:
    """High-definition scanned `cliff_rock` granite + wind-carved alpine snow ridges!"""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mats_meta = pbr.list_available_materials()
    maps = mats_meta["cliff_rock"]["maps"]

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    # World-aligned scanned `cliff_rock` (dual scale: 0.022 macro crags + 0.095 close-up rock fractures!)
    mp1 = nt.nodes.new("ShaderNodeMapping")
    mp1.inputs["Scale"].default_value = (0.022, 0.022, 0.022)
    nt.links.new(geom.outputs["Position"], mp1.inputs["Vector"])

    mp2 = nt.nodes.new("ShaderNodeMapping")
    mp2.inputs["Scale"].default_value = (0.095, 0.095, 0.095)
    nt.links.new(geom.outputs["Position"], mp2.inputs["Vector"])

    def _rtex(key: str, cs: str, vec):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = pbr._load_image_cached(pbr.PBR_LIB_DIR / maps[key], colorspace=cs)
        n.projection = "BOX"
        n.projection_blend = 0.28
        nt.links.new(vec, n.inputs["Vector"])
        return n

    rc1 = _rtex("col", "sRGB", mp1.outputs["Vector"])
    rc2 = _rtex("col", "sRGB", mp2.outputs["Vector"])
    rd1 = _rtex("disp", "Non-Color", mp1.outputs["Vector"])
    rd2 = _rtex("disp", "Non-Color", mp2.outputs["Vector"])

    rock_col = pbr._mix_rgba(nt, "MIX", 0.48, rc1.outputs["Color"], rc2.outputs["Color"])
    rock_col = pbr._mix_rgba(nt, "MULTIPLY", 1.0, rock_col, (0.36, 0.43, 0.52))

    # Multi-scale alpine snow mask (dark craggy rock on foreground ridges; crisp snow on high peaks & ledges!)
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.014
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    alt_mr = pbr._map_range(nt, sep_p.outputs["Z"], 18.0, 130.0, 0.0, 1.0)
    n_bias = pbr._map_range(nt, n_macro.outputs["Fac"], 0.0, 1.0, -0.18, +0.16)
    slope_add = pbr._math(nt, "ADD", sep_n.outputs["Z"], n_bias)
    slope_mr = pbr._map_range(nt, slope_add, 0.58, 0.78, 0.0, 1.0, interp="SMOOTHSTEP")
    snow_mask = pbr._math(nt, "MULTIPLY", alt_mr, slope_mr, use_clamp=True)

    col_final = pbr._mix_rgba(nt, "MIX", snow_mask, rock_col, (0.76, 0.84, 0.93))
    nt.links.new(col_final, bsdf.inputs["Base Color"])
    nt.links.new(pbr._mix_float(nt, snow_mask, 0.88, 0.56), bsdf.inputs["Roughness"])

    # Layered scanned rock crag bump
    b1 = nt.nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 1.0
    b1.inputs["Distance"].default_value = 1.4
    nt.links.new(rd1.outputs["Color"], b1.inputs["Height"])

    b2 = nt.nodes.new("ShaderNodeBump")
    b2.inputs["Strength"].default_value = 0.72
    b2.inputs["Distance"].default_value = 0.38
    nt.links.new(rd2.outputs["Color"], b2.inputs["Height"])
    nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    nt.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ==============================================================================================
# 2. Geometric Helpers for Recessed Architectural Relief & Jet-Blast Deflectors
# ==============================================================================================
def _add_jet_blast_deflector(
    b: mk.MicroBuilder,
    center_x: float,
    center_y: float,
    width: float = 9.5,
    z_deck: float = 0.0,
) -> None:
    """Adds a crisp recessed angled louvered 3D carrier jet-blast deflector plate (ZERO H!)."""
    # Recessed dark steel pit rim flush in deck
    b.box((center_x, center_y, z_deck + 0.015), (width + 0.9, 4.4, 0.04), "mk_steel_dark", bucket="raw")
    # 4 segmented canted armored deflector panels pitched at 28 deg toward -Y (deflecting thruster wash!)
    seg_w = (width - 0.6) / 4.0
    for si in range(4):
        sx = center_x - width * 0.5 + 0.3 + (si + 0.5) * seg_w
        b.push_xform(Matrix.Translation(Vector((sx, center_y + 0.4, z_deck + 0.42))) @ Matrix.Rotation(math.radians(-24.0), 4, "X"))
        b.chamfer_box((0.0, 0.0, 0.0), (seg_w - 0.14, 2.2, 0.22), cut=0.04, mat="mk_gunmetal", bucket="plate")
        # Raised heat-dissipation ribs across deflector face
        for rx in (-seg_w * 0.28, 0.0, seg_w * 0.28):
            b.box((rx, 0.0, 0.13), (0.09, 1.85, 0.06), "mk_steel_frame", bucket="mech")
        b.pop_xform()
        # Rear hydraulic support struts under each deflector panel
        b.beam((sx, center_y + 1.35, z_deck + 0.02), (sx, center_y + 0.85, z_deck + 0.72), 0.14, 0.14, "mk_steel_frame", bucket="mech")
    # Crisp amber caution hazard border bar along front edge
    b.box((center_x, center_y - 2.05, z_deck + 0.022), (width + 0.5, 0.28, 0.022), "mk_accent_paint", bucket="raw")


def _add_scifi_reticle(
    b: mk.MicroBuilder,
    center_x: float,
    center_y: float,
    radius: float = 6.2,
    z_deck: float = 0.02,
) -> None:
    """Adds a clean octagonal sci-fi landing pad reticle (ZERO helicopter 'H'!)."""
    b.ring((center_x, center_y, z_deck), radius, radius - 0.36, 0.02, "mk_accent_paint", segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8.0))
    b.ring((center_x, center_y, z_deck), radius * 0.56, radius * 0.56 - 0.26, 0.02, "mk_armor_hull", segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8.0))
    # 4 cardinal alignment ticks (N/S/E/W outside ring)
    for ang in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(ang)
        tx = center_x + math.cos(rad) * (radius + 0.95)
        ty = center_y + math.sin(rad) * (radius + 0.95)
        b.box((tx, ty, z_deck), (1.35, 0.34, 0.02), "mk_accent_paint", bucket="raw", rot=(0.0, 0.0, rad))


def _add_recessed_intake_louver_panel(
    b: mk.MicroBuilder,
    center: tuple[float, float, float],
    width: float,
    height: float,
    depth: float = 1.2,
    rot_z: float = 0.0,
    slats: int = 5,
) -> None:
    """Builds a deep shadowed armored intake louver chamber directly onto a monolith wall."""
    b.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot_z, 4, "Z"))
    # Outer heavy chamfered steel louver housing frame
    b.chamfer_box((0.0, 0.0, 0.0), (width + 0.9, depth, height + 0.9), cut=0.22, mat="mk_gunmetal", bucket="heavy")
    # Deep dark plenum recess
    b.box((0.0, -depth * 0.22, 0.0), (width, depth * 0.65, height), "mk_steel_dark", bucket="heavy")
    # Sloped horizontal intake blast louvers
    for i in range(slats):
        t = (i + 0.5) / slats - 0.5
        lz = t * (height - 0.45)
        b.box((0.0, -depth * 0.44, lz), (width - 0.25, 0.55, 0.16), "mk_steel_frame", bucket="mech", rot=(math.radians(22.0), 0.0, 0.0))
    # Central vertical mullion divider
    b.box((0.0, -depth * 0.48, 0.0), (0.36, 0.45, height), "mk_gunmetal", bucket="mech")
    b.pop_xform()


def _add_armored_blast_door_bay(
    b: mk.MicroBuilder,
    center: tuple[float, float, float],
    width: float = 6.2,
    height: float = 7.4,
    rot_z: float = 0.0,
) -> None:
    """Adds a deeply recessed monolithic armored blast door bay into a concrete bastion wall."""
    b.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot_z, 4, "Z"))
    # Massive chamfered outer armored portal frame + overhanging blast lintel
    b.chamfer_box((0.0, 0.0, height * 0.5), (width + 2.2, 2.2, height + 1.4), cut=0.45, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, -0.65, height + 0.45), (width + 2.6, 2.4, 1.35), cut=0.35, mat="mk_armor_hull", bucket="heavy")
    # Deep dark recessed blast door leaves with vertical split seam & heavy locking bars
    b.box((0.0, -0.78, height * 0.48), (width, 0.65, height - 0.35), "mk_steel_dark", bucket="heavy")
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * (width * 0.24), -1.06, height * 0.48), (width * 0.44, 0.32, height - 0.9), cut=0.14, mat="mk_steel_frame", bucket="plate")
    b.box((0.0, -1.24, height * 0.50), (0.28, 0.14, height - 0.9), "mk_steel_dark", bucket="raw")
    # Subtle warm amber portal beacon bar under overhang
    b.box((0.0, -1.30, height - 0.12), (width * 0.82, 0.16, 0.22), "mk_emissive_amber", bucket="raw")
    b.pop_xform()


def _carve_boxes_from_bmesh(
    bm: bmesh.types.BMesh,
    boxes: list[tuple[tuple[float, float, float], tuple[float, float, float]]],
    cut_mat_idx: int,
) -> None:
    """Track M3: Surgically carves hollow interior cavities & open blast-doorway portals out of a
    structural BMesh via Blender's Exact Boolean solver, preserving 100% of exterior faces, slopes,
    and material indices while lining newly cut cavity walls & doorway jambs with `cut_mat_idx`."""
    if not boxes or len(bm.verts) == 0:
        return
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    m_tgt = bpy.data.meshes.new("_tmp_m3_carve_tgt")
    bm.to_mesh(m_tgt)
    o_tgt = bpy.data.objects.new("_tmp_m3_carve_tgt", m_tgt)
    bpy.context.scene.collection.objects.link(o_tgt)

    max_mi = max([int(cut_mat_idx)] + [int(p.material_index) for p in m_tgt.polygons] + [0])
    dummy_mats = [bpy.data.materials.new(f"_tmp_m3_mat_{i}") for i in range(max_mi + 1)]
    for dm in dummy_mats:
        m_tgt.materials.append(dm)

    bm_cut = bmesh.new()
    for (x0, y0, z0), (x1, y1, z1) in boxes:
        cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
        sx, sy, sz = max(0.05, abs(x1 - x0)), max(0.05, abs(y1 - y0)), max(0.05, abs(z1 - z0))
        mat_m = Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.create_cube(bm_cut, size=1.0, matrix=mat_m)
    bmesh.ops.recalc_face_normals(bm_cut, faces=list(bm_cut.faces))
    for f in bm_cut.faces:
        f.material_index = int(cut_mat_idx)

    m_cut = bpy.data.meshes.new("_tmp_m3_carve_cut")
    bm_cut.to_mesh(m_cut)
    bm_cut.free()
    for dm in dummy_mats:
        m_cut.materials.append(dm)
    o_cut = bpy.data.objects.new("_tmp_m3_carve_cut", m_cut)
    bpy.context.scene.collection.objects.link(o_cut)

    mod = o_tgt.modifiers.new("M3CarveHollow", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.use_self = True
    mod.use_hole_tolerant = True
    mod.object = o_cut

    dg = bpy.context.evaluated_depsgraph_get()
    eval_obj = o_tgt.evaluated_get(dg)
    eval_mesh = bpy.data.meshes.new_from_object(eval_obj)

    bm.clear()
    bm.from_mesh(eval_mesh)

    bpy.data.objects.remove(o_tgt, do_unlink=True)
    bpy.data.objects.remove(o_cut, do_unlink=True)
    bpy.data.meshes.remove(m_tgt)
    bpy.data.meshes.remove(m_cut)
    bpy.data.meshes.remove(eval_mesh)
    for dm in dummy_mats:
        bpy.data.materials.remove(dm)


def _add_open_blast_portal_frame(
    b: mk.MicroBuilder,
    center: tuple[float, float, float],
    width: float = 4.6,
    height: float = 3.6,
    depth: float = 1.8,
    rot_z: float = 0.0,
    beacon_mat: str = "mk_emissive_amber",
) -> None:
    """Adds a crisp chamfered armored doorway surround & overhead beacon framing an OPEN carved portal."""
    b.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot_z, 4, "Z"))
    # Left & right thick armored doorway jamb piers (NEVER blocking the clear opening!)
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * (width * 0.5 + 0.52), 0.0, height * 0.5), (1.04, depth, height + 0.2), cut=0.18, mat="mk_gunmetal", bucket="plate")
        b.box((sx * (width * 0.5 + 0.06), -depth * 0.48, height * 0.48), (0.12, 0.14, height * 0.72), beacon_mat, bucket="raw")
    # Overhanging chamfered armored blast lintel brow + glowing header strip
    b.chamfer_box((0.0, -0.22, height + 0.48), (width + 2.4, depth + 0.75, 0.96), cut=0.22, mat="mk_armor_hull", bucket="plate")
    b.box((0.0, -depth * 0.52 - 0.15, height + 0.08), (width * 0.88, 0.14, 0.18), beacon_mat, bucket="raw")
    b.pop_xform()


# ==============================================================================================
# 3. Build All `military_v4_5` Meshes + `military_heavy` Variants + Export Key GLBs
# ==============================================================================================
def build_mil45_cache(
    mats: dict[str, bpy.types.Material],
    *,
    export_dir: str | None = None,
) -> dict[str, bpy.types.Mesh]:
    """Builds all 50 `micro_kit` parts + 6 `military_heavy` variants + all `m45_*` macro meshes."""
    mk_cache = mk.build_micro_kit_cache(mats, export_dir=None, verbose=False)
    # Also register base v4 helper meshes we reuse (lasers, skybeams, railgun, trench cowl, etc.)
    m4.build_mil4_macro_and_addon_cache(mk_cache, mats)

    # ------------------------------------------------------------------
    # A. Build the 6 `military_heavy` Variants from `micro_kit_variants.py`!
    # ------------------------------------------------------------------
    mil_heavy_ids = [
        "mk_armor_panel_4m__military_heavy",
        "mk_ballistic_window_4m__military_heavy",
        "mk_int_bulkhead_frame__military_heavy",
        "mk_maint_balcony_4m__military_heavy",
        "mk_floodlight_bank__military_heavy",
        "mk_comms_dish_assembly__military_heavy",
    ]
    for vid in mil_heavy_ids:
        spec = mkv.VARIANT_BY_ID[vid]
        vb = mkv.VariantBuilder(vid)
        spec["builder"](vb)
        mk_cache[vid] = vb.finish(mats)

    # ------------------------------------------------------------------
    # B. SINGLE-WIDE CARRIER ARM (`m45_single_wide_carrier_arm_144m`, 22m x 144m)
    #    & ADAPTED GARRISON LENGTH (`m45_single_wide_carrier_arm_84m`, 22m x 84m)
    # ------------------------------------------------------------------
    def _build_single_carrier_arm(name: str, length: float) -> bpy.types.Mesh:
        b = mk.MicroBuilder(name)
        hw = 11.0  # 22m wide!
        y_taper = -(length - 20.0)
        y_mid = -(length - 9.0)
        y_tip = -length
        top_poly = [
            (-hw, 0.0), (hw, 0.0), (hw, y_taper), (9.4, y_mid), (6.6, y_tip),
            (-6.6, y_tip), (-9.4, y_mid), (-hw, y_taper),
        ]
        bot_poly = [
            (-9.2, 0.0), (9.2, 0.0), (9.2, y_taper + 2.0), (7.6, y_mid + 2.0), (5.0, y_tip + 3.2),
            (-5.0, y_tip + 3.2), (-7.6, y_mid + 2.0), (-9.2, y_taper + 2.0),
        ]
        b.tapered_prism(bot_poly, top_poly, -3.2, -0.14, mat="mk_gunmetal", bucket="heavy")
        b.tapered_prism(
            [(x * 0.94, y) for x, y in top_poly],
            [(x * 0.94, y) for x, y in top_poly],
            -0.14, 0.015, mat="mk_ceramic_tile", bucket="heavy",
        )
        # Recessed transverse thermal expansion channels every 32m
        ey = -32.0
        while ey > y_taper + 6.0:
            b.box((0.0, ey, 0.018), (20.2, 0.34, 0.028), "mk_steel_dark", bucket="raw")
            ey -= 32.0
        # Crisp amber flank tactical boundary stripes + dashed centerline + prow chevrons (ZERO H!)
        for sx in (-8.4, 8.4):
            b.box((sx, y_taper * 0.5, 0.020), (0.44, abs(y_taper) - 2.0, 0.018), "mk_accent_paint", bucket="raw")
        cy = -14.0
        while cy > y_taper + 8.0:
            b.box((0.0, cy, 0.020), (0.34, 6.8, 0.018), "mk_armor_hull", bucket="raw")
            cy -= 18.0
        for ty in (y_taper - 4.0, y_taper - 7.5, y_taper - 11.0):
            b.box((-2.8, ty, 0.022), (4.2, 0.54, 0.018), "mk_accent_paint", bucket="raw", rot=(0.0, 0.0, math.radians(-26)))
            b.box((+2.8, ty, 0.022), (4.2, 0.54, 0.018), "mk_accent_paint", bucket="raw", rot=(0.0, 0.0, math.radians(+26)))
        # Octagonal sci-fi touchdown reticle & recessed 3D jet-blast deflector
        ret_y = -length * 0.62
        _add_scifi_reticle(b, 0.0, ret_y, radius=5.6, z_deck=0.022)
        _add_jet_blast_deflector(b, 0.0, ret_y + 13.5, width=8.6, z_deck=0.0)
        # Continuous chamfered armored side fascia cheeks + prow cheek sponsons with amber threshold bars
        for sx in (-1.0, 1.0):
            b.chamfer_box((sx * (hw - 0.35), y_taper * 0.5, -0.78), (1.25, abs(y_taper), 1.55), cut=0.30, mat="mk_armor_hull", bucket="heavy")
            b.chamfer_box((sx * 6.8, y_tip + 2.0, -0.65), (2.8, 4.6, 1.50), cut=0.40, mat="mk_armor_hull", bucket="heavy")
            b.box((sx * 6.8, y_tip - 0.32, -0.40), (1.6, 0.16, 0.36), "mk_emissive_amber", bucket="raw")
            # Under-deck longitudinal armored box-keel spine
            b.box((sx * 7.6, y_taper * 0.5, -3.55), (1.35, abs(y_taper) - 4.0, 0.95), "mk_steel_frame", bucket="heavy")
        # Flush edge warning glow bars along fascia cheek every 20m + Track M1 Overhaul:
        # Full under-deck 3D Warren keel truss, outer maintenance catwalk ledges, side cheek stiffener ribs,
        # recessed fascia louvers & underside fuel/power pipe manifolds!
        ly = -16.0
        while ly > y_taper + 6.0:
            for sx in (-1.0, 1.0):
                b.box((sx * (hw + 0.30), ly, -0.68), (0.14, 4.2, 0.22), "mk_emissive_cyan", bucket="raw")
                # Vertical fascia armor cheek ribs & recessed vent pockets
                b.chamfer_box((sx * (hw + 0.24), ly - 6.0, -0.92), (0.52, 0.72, 1.85), cut=0.10, mat="mk_gunmetal", bucket="mech")
                b.chamfer_box((sx * (hw + 0.24), ly + 6.0, -0.92), (0.52, 0.72, 1.85), cut=0.10, mat="mk_gunmetal", bucket="mech")
                # Armored deck edge tie-down bollard pod
                b.chamfer_box((sx * (hw - 0.55), ly, 0.28), (0.72, 0.95, 0.56), cut=0.10, mat="mk_gunmetal", bucket="mech")
            ly -= 22.0
        # Outer cantilevered maintenance catwalks & handrails along both sides of single carrier arm
        for sx in (-1.0, 1.0):
            cat_l = abs(y_taper) - 8.0
            b.box((sx * (hw + 0.85), y_taper * 0.5, -0.58), (1.05, cat_l, 0.12), "mk_grate", bucket="mech")
            b.tube((sx * (hw + 1.34), -4.0, 0.42), (sx * (hw + 1.34), y_taper + 4.0, 0.42), 0.048, "mk_accent_paint", segs=8, bucket="smooth")
            b.tube((sx * (hw + 1.34), -4.0, -0.05), (sx * (hw + 1.34), y_taper + 4.0, -0.05), 0.036, "mk_steel_frame", segs=8, bucket="smooth")
            # Under-deck pressurized fuel/power utility pipe manifold running full arm length!
            b.tube((sx * 5.8, -3.0, -3.55), (sx * 5.8, y_taper + 4.0, -3.55), 0.34, "mk_steel_frame", segs=10, bucket="smooth")
            b.tube((sx * 4.9, -3.0, -3.55), (sx * 4.9, y_taper + 4.0, -3.55), 0.24, "mk_gunmetal", segs=10, bucket="smooth")
        # Full under-deck transverse box-truss cross-frames & diagonal X-braces every 14m!
        ty_u = -12.0
        while ty_u > y_taper + 4.0:
            b.box((0.0, ty_u, -3.85), (15.6, 0.85, 0.85), "mk_steel_frame", bucket="heavy")
            b.beam((-7.4, ty_u, -3.1), (0.0, ty_u, -3.95), 0.32, 0.32, "mk_steel_frame", bucket="mech")
            b.beam((+7.4, ty_u, -3.1), (0.0, ty_u, -3.95), 0.32, 0.32, "mk_steel_frame", bucket="mech")
            for sx in (-1.0, 1.0):
                b.beam((sx * (hw - 0.8), ty_u, -2.0), (sx * (hw + 1.3), ty_u, -0.62), 0.18, 0.20, "mk_gunmetal", bucket="mech")
                b.tube((sx * (hw + 1.34), ty_u, -0.58), (sx * (hw + 1.34), ty_u, 0.44), 0.045, "mk_gunmetal", segs=8, bucket="smooth")
                b.flange_joint((sx * 5.8, ty_u, -3.55), (math.pi * 0.5, 0.0, 0.0), 0.34, mat="mk_gunmetal", bolt_count=6)
            ty_u -= 14.0
        apply_mil45_tier3(name, b)
        return b.finish(mats)

    mk_cache["m45_single_wide_carrier_arm_144m"] = _build_single_carrier_arm("m45_single_wide_carrier_arm_144m", 144.0)
    mk_cache["m45_single_wide_carrier_arm_84m"] = _build_single_carrier_arm("m45_single_wide_carrier_arm_84m", 84.0)

    # ------------------------------------------------------------------
    # C. UNIFIED SINGLE DOUBLE-WIDE CENTRAL CARRIER RUNWAY (`m45_double_wide_carrier_arm_144m`)
    #    44m wide x 144m long — SAME design language as 22m wing arms, ONE seamless slab!
    #    ZERO middle seam, ZERO split prow V-notch, ZERO doubled inner curbs!
    # ------------------------------------------------------------------
    b = mk.MicroBuilder("m45_double_wide_carrier_arm_144m")
    hw = 22.0  # 44m wide unified fleet runway!
    top_poly = [
        (-hw, 0.0), (hw, 0.0), (hw, -120.0), (19.0, -133.0), (14.2, -144.0),
        (-14.2, -144.0), (-19.0, -133.0), (-hw, -120.0),
    ]
    bot_poly = [
        (-19.2, 0.0), (19.2, 0.0), (19.2, -118.0), (16.4, -130.0), (11.6, -140.5),
        (-11.6, -140.5), (-16.4, -130.0), (-19.2, -118.0),
    ]
    # Single continuous monumental stealth-battered armored hull underside!
    b.tapered_prism(bot_poly, top_poly, -3.8, -0.15, mat="mk_gunmetal", bucket="heavy")
    # Single seamless 42.2m-wide dark wet-slate asphalt flight deck!
    b.tapered_prism(
        [(x * 0.96, y) for x, y in top_poly],
        [(x * 0.96, y) for x, y in top_poly],
        -0.15, 0.015, mat="mk_ceramic_tile", bucket="heavy",
    )
    # Transverse armored expansion channels spanning full 42m cleanly every 36m
    for ey in (-36.0, -72.0, -108.0, -122.0):
        b.box((0.0, ey, 0.018), (41.4, 0.42, 0.028), "mk_steel_dark", bucket="raw")

    # Flush dark-steel central tactical drainage/cable gutter (FLUSH at Z=0.018 — NOT a raised curb or seam!)
    b.box((0.0, -64.0, 0.016), (1.35, 126.0, 0.022), "mk_steel_dark", bucket="raw")
    for sy in (-16.0, -32.0, -48.0, -64.0, -80.0, -96.0, -112.0, -126.0):
        b.box((0.0, sy, 0.024), (0.28, 2.2, 0.018), "mk_emissive_cyan", bucket="raw")

    # Outer runway flank tactical stripes (ONLY on the outer perimeter X = +-18.8m!)
    for sx in (-18.8, +18.8):
        b.box((sx, -61.0, 0.020), (0.64, 120.0, 0.018), "mk_accent_paint", bucket="raw")

    # Twin unified landing lanes (Port lane X=-10.2m, Starboard lane X=+10.2m) inside ONE seamless deck!
    for lane_x in (-10.2, +10.2):
        # Dashed tactical centerline guide bars
        for cy in (-16.0, -34.0, -52.0, -70.0, -88.0, -106.0):
            b.box((lane_x, cy, 0.020), (0.38, 7.6, 0.018), "mk_armor_hull", bucket="raw")
        # Twin lane prow threshold chevrons (ZERO helicopter H!)
        for ty in (-124.5, -128.5, -132.5):
            b.box((lane_x - 3.0, ty, 0.022), (4.4, 0.60, 0.018), "mk_accent_paint", bucket="raw", rot=(0.0, 0.0, math.radians(-26)))
            b.box((lane_x + 3.0, ty, 0.022), (4.4, 0.60, 0.018), "mk_accent_paint", bucket="raw", rot=(0.0, 0.0, math.radians(+26)))
        # Crisp octagonal sci-fi touchdown reticles + recessed 3D angled jet-blast deflectors!
        _add_scifi_reticle(b, lane_x, -62.0 if lane_x < 0 else -92.0, radius=6.4, z_deck=0.022)
        _add_jet_blast_deflector(b, lane_x, -46.5 if lane_x < 0 else -76.5, width=9.4, z_deck=0.0)

    # Outer chamfered armored fascia cheeks + integrated outer edge catwalks + unified prow threshold!
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 21.55, -60.0, -0.88), (1.45, 120.0, 1.75), cut=0.35, mat="mk_armor_hull", bucket="heavy")
        # Outer cantilevered maintenance catwalk ledge running along X = +-22.8m
        b.box((sx * 22.75, -60.0, -0.58), (1.25, 114.0, 0.14), "mk_grate", bucket="mech")
        b.box((sx * 23.36, -60.0, -0.08), (0.10, 114.0, 0.96), "mk_steel_frame", bucket="fine")
        # Unified outer prow approach-emitter cheek sponsons (ONLY 1 outer pair!)
        b.chamfer_box((sx * 14.4, -142.0, -0.78), (3.8, 5.4, 1.75), cut=0.48, mat="mk_armor_hull", bucket="heavy")
        b.box((sx * 14.4, -144.75, -0.45), (2.2, 0.18, 0.42), "mk_emissive_amber", bucket="raw")
        # Hull flank signage plates & nav lights + Track M1 cheek stiffener ribs, catwalk braces & deck bollards!
        for ly in (-22.0, -48.0, -74.0, -100.0):
            b.box((sx * 22.30, ly, -0.78), (0.16, 4.8, 0.24), "mk_emissive_cyan", bucket="raw")
            b.chamfer_box((sx * 21.85, ly - 8.0, -1.05), (0.72, 0.95, 2.15), cut=0.14, mat="mk_gunmetal", bucket="mech")
            b.chamfer_box((sx * 21.85, ly + 8.0, -1.05), (0.72, 0.95, 2.15), cut=0.14, mat="mk_gunmetal", bucket="mech")
            # Recessed side cheek exhaust louver pocket
            b.push_xform(gdl.wall_frame_from_axis((sx * 22.25, ly + 13.0, -0.95), facing="+X" if sx > 0 else "-X"))
            gdl.add_recessed_louver_bay(b, 5.2, 1.25, center=(0.0, 0.0, 0.0), depth=0.45, slats=3, pal=_MIL45_PAL)
            b.pop_xform()
            # Deck edge tie-down bollard housing
            b.chamfer_box((sx * 20.6, ly, 0.34), (0.88, 1.15, 0.68), cut=0.12, mat="mk_gunmetal", bucket="mech")
        # Continuous pressurized fuel/coolant under-deck manifold pipes running full 116m length!
        b.tube((sx * 11.2, -4.0, -4.35), (sx * 11.2, -118.0, -4.35), 0.44, "mk_steel_frame", segs=10, bucket="smooth")
        b.tube((sx * 12.4, -4.0, -4.35), (sx * 12.4, -118.0, -4.35), 0.32, "mk_gunmetal", segs=10, bucket="smooth")
        for py_c in range(-10, -118, -14):
            b.beam((sx * 20.6, float(py_c), -2.4), (sx * 23.2, float(py_c), -0.62), 0.22, 0.24, "mk_gunmetal", bucket="mech")
            b.flange_joint((sx * 11.2, float(py_c), -4.35), (math.pi * 0.5, 0.0, 0.0), 0.44, mat="mk_gunmetal", bolt_count=6)
    # Center prow illuminated docking bar (emphasizes single unbroken double-wide prow!)
    b.box((0.0, -144.15, -0.62), (22.0, 0.24, 0.42), "mk_emissive_cyan", bucket="raw")
    # Integrated scifi_signage_atlas runway markings on outer prow fascia
    b.atlas_quad((-14.4, -144.78, -1.15), 2.8, 0.72, atlas="signage", region="mag_lock_deck", facing="-Y")
    b.atlas_quad((+14.4, -144.78, -1.15), 2.8, 0.72, atlas="signage", region="hangar_bay_01", facing="-Y")

    # Single continuous wide under-deck 3D box-truss belly keel spanning the full 38m width!
    for gx in (-16.5, -5.5, +5.5, +16.5):
        b.box((gx, -60.0, -4.55), (1.25, 118.0, 1.65), "mk_gunmetal", bucket="heavy")
    for ty in range(-116, -4, 14):
        # Transverse full-width bottom truss chord + diagonal X-bracing across all 38m!
        b.box((0.0, float(ty), -5.35), (34.0, 1.05, 1.05), "mk_steel_frame", bucket="heavy")
        for bx0, bx1 in ((-16.5, -5.5), (-5.5, 5.5), (5.5, 16.5)):
            b.beam((bx0, float(ty), -3.8), (bx1, float(ty), -5.4), 0.42, 0.42, "mk_steel_frame", bucket="mech")
            b.beam((bx1, float(ty), -3.8), (bx0, float(ty), -5.4), 0.42, 0.42, "mk_steel_frame", bucket="mech")

    apply_mil45_tier3("m45_double_wide_carrier_arm_144m", b)
    mk_cache["m45_double_wide_carrier_arm_144m"] = b.finish(mats)

    # ------------------------------------------------------------------
    # D. UPGRADED 64m BATTERED CONCRETE PIERS + UNIFIED DOUBLE-WIDE PORTAL BENT!
    # ------------------------------------------------------------------
    def _build_pier_64m(name: str) -> bpy.types.Mesh:
        b = mk.MicroBuilder(name)
        p_bot = m4._chamfer_rect_pts(10.6, 10.6, 3.3)
        p_mid = m4._chamfer_rect_pts(8.2, 8.2, 2.6)
        p_top = m4._chamfer_rect_pts(6.6, 6.6, 2.1)
        p_cap = m4._chamfer_rect_pts(9.4, 9.4, 2.8)
        b.tapered_prism(p_bot, p_mid, -68.0, -34.0, mat="mk_concrete", bucket="heavy")
        b.tapered_prism(p_mid, p_top, -34.0, -7.2, mat="mk_concrete", bucket="heavy")
        b.tapered_prism(p_top, p_cap, -7.2, -2.0, mat="mk_gunmetal", bucket="heavy")
        # Crisp horizontal concrete pour-lift shadow reveals every 7.5m + bolted steel collar bands!
        for cz in (-11.0, -18.5, -26.0, -33.5, -41.0, -48.5, -56.0):
            t = (-cz - 7.2) / 60.8
            r = 6.75 + t * 3.8
            # Recessed dark shadow seam band
            c_in = m4._chamfer_rect_pts(r + 0.28, r + 0.28, r * 0.30)
            b.tapered_prism(c_in, c_in, cz - 0.32, cz + 0.32, mat="mk_steel_dark", bucket="heavy")
            if cz in (-11.0, -26.0, -41.0, -56.0):
                c_out = m4._chamfer_rect_pts(r + 0.68, r + 0.68, r * 0.31)
                b.tapered_prism(c_out, c_out, cz - 0.95, cz + 0.95, mat="mk_steel_frame", bucket="heavy")
        # 4 heavy sweeping continuous chamfered armor buttress ribs climbing full height
        for ang in (0.0, 90.0, 180.0, 270.0):
            b.push_xform(Matrix.Rotation(math.radians(ang), 4, "Z"))
            sp_bot = [(-1.75, -12.6), (1.75, -12.6), (1.35, -9.2), (-1.35, -9.2)]
            sp_top = [(-1.40, -8.1), (1.40, -8.1), (1.05, -5.6), (-1.05, -5.6)]
            b.tapered_prism(sp_bot, sp_top, -66.0, -6.4, mat="mk_armor_hull", bucket="heavy")
            for az in (-14.5, -29.5, -44.5):
                b.box((0.0, -8.9 - (-az - 14.5) * 0.075, az), (0.38, 0.35, 3.6), "mk_emissive_cyan", bucket="raw")
            # Track M1 Overhaul: Bolted armor tie-collars & downward floodlight pod on each main pier rib!
            for cz_r in (-11.0, -26.0, -41.0, -56.0):
                tr = (-cz_r - 6.4) / 59.6
                yr = -8.1 - 4.5 * tr
                b.chamfer_box((0.0, yr - 0.15, cz_r), (3.85, 1.35, 1.85), cut=0.22, mat="mk_gunmetal", bucket="mech")
            b.push_xform(gdl.wall_frame_from_axis((0.0, -8.4, -7.2), facing="-Y"))
            gdl.add_wall_floodlight_pod(b, center=(0.0, -0.3, 0.0), scale=1.25, glow_key="emi_warm", pal=_MIL45_PAL)
            b.pop_xform()
            b.pop_xform()
        # Track M1 Overhaul: Diagonal Steel X-Brace Truss Bays, Vertical Pressurized Utility Pipe Risers,
        # Recessed Inspection Hatches, Wrap-Around Catwalk Collars & Caged Ladder on ALL 4 Diagonal Faces!
        for idx_d, ang in enumerate((45.0, 135.0, 225.0, 315.0)):
            b.push_xform(Matrix.Rotation(math.radians(ang), 4, "Z"))
            M_diag, dw, dh = gdl.wall_frame_from_quad(
                (-3.0, -10.8, -56.0), (+3.0, -10.8, -56.0),
                (+2.1, -7.2,  -11.0), (-2.1, -7.2,  -11.0),
                outward_hint=(0.0, -1.0, 0.0),
            )
            b.push_xform(M_diag)
            gdl.add_x_brace_truss_bay(b, dw * 0.92, dh * 0.94, y_off=-0.42, chord_w=0.36, brace_w=0.22,
                                      bays_z=4, gussets=True, pal=_MIL45_PAL)
            gdl.add_pipe_manifold_run(b, dh * 0.96, vertical=True, center=(dw * 0.34, -0.48, 0.0),
                                      n_pipes=2, pipe_r=0.26, spacing=0.68, add_valves=(idx_d == 0), pal=_MIL45_PAL)
            if idx_d == 0:
                gdl.add_caged_ladder_run(b, dh * 0.94, center=(-dw * 0.32, -0.52, 0.0), width=0.62, cage=True, pal=_MIL45_PAL)
            else:
                gdl.add_recessed_louver_bay(b, dw * 0.56, 3.2, center=(-0.3, -0.22, dh * 0.18), depth=0.68, slats=4, pal=_MIL45_PAL)
                gdl.add_armored_service_hatch(b, center=(-0.3, -0.22, -dh * 0.16), width=2.2, height=2.8, pal=_MIL45_PAL)
            b.pop_xform()
            b.pop_xform()
        # Two cantilevered grated inspection catwalk ring decks w/ guardrails around pier at Z=-11m and Z=-26m!
        for cz_k, rk_in, rk_out in ((-10.2, 7.6, 9.6), (-25.2, 8.6, 10.6)):
            b.ring((0.0, 0.0, cz_k), rk_out, rk_in, 0.28, "mk_gunmetal", segs=8, bucket="plate", rot=(0.0, 0.0, math.pi / 8.0))
            b.ring((0.0, 0.0, cz_k + 0.16), rk_out - 0.15, rk_in + 0.15, 0.08, "mk_grate", segs=8, bucket="fine", rot=(0.0, 0.0, math.pi / 8.0))
            for ki in range(8):
                a0 = ki * math.pi / 4.0 + math.pi / 8.0
                a1 = (ki + 1) * math.pi / 4.0 + math.pi / 8.0
                p0 = (math.cos(a0) * (rk_out - 0.12), math.sin(a0) * (rk_out - 0.12))
                p1 = (math.cos(a1) * (rk_out - 0.12), math.sin(a1) * (rk_out - 0.12))
                b.tube((p0[0], p0[1], cz_k + 0.14), (p0[0], p0[1], cz_k + 1.25), 0.052, "mk_gunmetal", segs=8, bucket="smooth")
                b.tube((p0[0], p0[1], cz_k + 1.25), (p1[0], p1[1], cz_k + 1.25), 0.048, "mk_accent_paint", segs=8, bucket="smooth")
        apply_mil45_tier3(name, b)
        return b.finish(mats)

    mk_cache["m45_viaduct_pier_64m"] = _build_pier_64m("m45_viaduct_pier_64m")

    # Unified Double-Wide Pier Portal Cross-Beam Tie (unites twin piers at X=+-13.5m into ONE bent!)
    b = mk.MicroBuilder("m45_pier_bent_tie_32m")
    b.chamfer_box((0.0, 0.0, -10.5), (27.0, 6.2, 4.4), cut=0.75, mat="mk_concrete", bucket="heavy")
    b.chamfer_box((0.0, 0.0, -8.2), (28.0, 6.8, 1.3), cut=0.30, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, 0.0, -12.8), (28.0, 6.8, 1.2), cut=0.30, mat="mk_gunmetal", bucket="heavy")
    # Heavy diagonal steel K-braces locking cross-beam into the wide carrier belly truss!
    for sx in (-1.0, 1.0):
        b.beam((sx * 11.5, 0.0, -12.0), (sx * 4.0, 0.0, -4.8), 1.45, 1.65, "mk_steel_frame", bucket="heavy")
        b.beam((sx * 11.5, 0.0, -12.5), (sx * 13.2, 0.0, -24.0), 1.55, 1.75, "mk_gunmetal", bucket="heavy")
        gdl.dress_structural_beam_leg(b, (sx * 11.5, 0.0, -12.0), (sx * 4.0, 0.0, -4.8), 1.45, 1.65,
                                      n_collars=3, add_pipe=False, add_flange_ribs=True, pal=_MIL45_PAL)
        gdl.dress_structural_beam_leg(b, (sx * 11.5, 0.0, -12.5), (sx * 13.2, 0.0, -24.0), 1.55, 1.75,
                                      n_collars=4, add_pipe=True, add_flange_ribs=True, pal=_MIL45_PAL)
    # Track M1 Overhaul: Front & Rear X-brace stiffening frame, horizontal coolant pipe manifold & floodlights!
    for sy in (-1.0, 1.0):
        b.push_xform(gdl.wall_frame_from_axis((0.0, sy * 3.15, -10.5), facing="-Y" if sy < 0 else "+Y"))
        gdl.add_armor_panel_relief_grid(b, 22.0, 3.2, center=(0.0, -0.08, 0.0), cols=5, rows=1, plate_depth=0.28, pilasters=True, pal=_MIL45_PAL)
        gdl.add_pipe_manifold_run(b, 22.0, vertical=False, center=(0.0, -0.42, -1.2), n_pipes=2, pipe_r=0.24, spacing=0.58, add_valves=False, pal=_MIL45_PAL)
        for fx in (-8.0, +8.0):
            gdl.add_wall_floodlight_pod(b, center=(fx, -0.35, 1.2), scale=1.1, glow_key="emi_warm", pal=_MIL45_PAL)
        b.pop_xform()
    b.box((0.0, -3.22, -10.5), (16.0, 0.20, 0.34), "mk_emissive_amber", bucket="raw")
    apply_mil45_tier3("m45_pier_bent_tie_32m", b)
    mk_cache["m45_pier_bent_tie_32m"] = b.finish(mats)

    # ------------------------------------------------------------------
    # E. UPGRADED 320m CITADEL BASTION MONOLITH (`m45_grand_bastion_monolith_320m`)
    #    100% textured concrete & armor + REAL 3D architectural relief (channels, ribs, louvers,
    #    blast doors, snow ledges & scifi_signage_atlas markings) preserving bold 80/20 silhouette!
    # ------------------------------------------------------------------
    b = mk.MicroBuilder("m45_grand_bastion_monolith_320m")
    extra_visor = bmesh.new()
    for sx in (-1.0, 1.0):
        w0 = [
            (sx * 23.0, -32.0), (sx * 168.0, -4.0), (sx * 176.0, 46.0),
            (sx * 144.0, 74.0), (sx * 23.0, 74.0),
        ]
        w1 = [
            (sx * 24.5, -24.0), (sx * 156.0, 2.0), (sx * 162.0, 44.0),
            (sx * 136.0, 68.0), (sx * 24.5, 68.0),
        ]
        w2 = [
            (sx * 26.0, -18.0), (sx * 146.0, 8.0), (sx * 150.0, 42.0),
            (sx * 128.0, 62.0), (sx * 26.0, 62.0),
        ]
        if sx < 0:
            w0, w1, w2 = list(reversed(w0)), list(reversed(w1)), list(reversed(w2))

        # Concrete lower glacis in 3 stepped formwork lift courses with crisp horizontal shadow channels!
        def _lerp_poly(pa, pb, t):
            return [(a[0] + (b_pt[0] - a[0]) * t, a[1] + (b_pt[1] - a[1]) * t) for a, b_pt in zip(pa, pb)]

        def _scale_poly_around(poly, factor):
            cx = sum(p[0] for p in poly) / len(poly)
            cy = sum(p[1] for p in poly) / len(poly)
            return [(cx + (p[0] - cx) * factor, cy + (p[1] - cy) * factor) for p in poly]

        # Lower battered concrete courses (Z = 0..6.2, 6.7..13.2, 13.7..19.6) separated by recessed dark channels!
        for z_a, z_b in ((0.0, 6.2), (6.7, 13.2), (13.7, 19.6)):
            pa = _lerp_poly(w0, w1, z_a / 20.0)
            pb = _lerp_poly(w0, w1, z_b / 20.0)
            b.tapered_prism(pa, pb, z_a, z_b, mat="mk_concrete", bucket="heavy")
        # Deep recessed horizontal steel expansion-joint channels between poured concrete courses!
        for z_ch in (6.2, 13.2):
            pc = _scale_poly_around(_lerp_poly(w0, w1, z_ch / 20.0), 0.990)
            b.tapered_prism(pc, pc, z_ch - 0.10, z_ch + 0.60, mat="mk_steel_dark", bucket="heavy")

        # Horizontal snow-catching armored cornice & perimeter maintenance gallery ledge at Z = 19.6..20.6m!
        p_ledge = _scale_poly_around(w1, 1.018)
        b.tapered_prism(w1, p_ledge, 19.5, 20.6, mat="mk_gunmetal", bucket="heavy")

        # Upper weathered armor superstructure in 2 horizontal courses (Z=20.6..26.0, 26.4..31.6)
        b.tapered_prism(w1, _lerp_poly(w1, w2, 0.48), 20.6, 26.0, mat="mk_armor_hull", bucket="heavy")
        pc_up = _scale_poly_around(_lerp_poly(w1, w2, 0.50), 0.992)
        b.tapered_prism(pc_up, pc_up, 25.9, 26.45, mat="mk_steel_dark", bucket="heavy")
        b.tapered_prism(_lerp_poly(w1, w2, 0.52), w2, 26.4, 31.6, mat="mk_armor_hull", bucket="heavy")

        # Bold overhanging beveled cornice cap & rooftop armored parapet skirt!
        brow_t = _scale_poly_around(w2, 1.022)
        b.tapered_prism(w2, brow_t, 30.8, 32.8, mat="mk_gunmetal", bucket="heavy")

        # Front oblique wing glacis angle & vectors (from X=sx*23,Y=-32 to X=sx*168,Y=-4)
        ang_front = math.atan2(28.0, 145.0) * sx  # rotation around Z aligning local X along wing face!

        # 6 heavy chamfered battered structural buttress ribs dividing the 145m wing into rhythmic monumental bays!
        for t in (0.14, 0.30, 0.46, 0.62, 0.78, 0.92):
            rx0 = sx * (23.0 + t * 145.0)
            ry0 = -32.0 + t * 28.0
            rx1 = sx * (26.0 + t * 120.0)
            ry1 = -18.0 + t * 26.0
            # Heavy battered concrete/steel rib spine + bolted gunmetal armored cap
            b.beam((rx0, ry0 - 1.6, 0.0), (rx1, ry1 - 0.8, 32.2), 3.4, 4.0, "mk_gunmetal", bucket="heavy")
            b.beam((rx0, ry0 - 2.6, 0.0), (rx0 + (rx1 - rx0) * 0.58, ry0 + (ry1 - ry0) * 0.58 - 1.8, 19.6), 2.2, 2.8, "mk_steel_frame", bucket="heavy")
            # Heavy base anchor plinth shoe
            b.chamfer_box((rx0, ry0 - 2.2, 2.2), (4.6, 4.4, 4.4), cut=0.65, mat="mk_concrete", bucket="heavy", rot=(0.0, 0.0, ang_front))

        # Deep recessed dark armored intake louver bays & armored blast doors flush on the sloped glacis!
        for idx_b, t in enumerate((0.22, 0.38, 0.54, 0.70, 0.85)):
            bx_lo = sx * (23.8 + t * 138.0)
            by_lo = -27.8 + t * 27.0
            bx_hi = sx * (25.0 + t * 127.0)
            by_hi = -21.6 + t * 26.0
            if idx_b in (0, 2, 4):
                _add_recessed_intake_louver_panel(b, (bx_lo, by_lo, 10.2), width=11.0, height=5.0, depth=2.6, rot_z=ang_front, slats=5)
                _add_recessed_intake_louver_panel(b, (bx_hi, by_hi, 24.4), width=9.2, height=3.4, depth=2.2, rot_z=ang_front, slats=4)
            else:
                bx_door = sx * (23.2 + t * 143.0)
                by_door = -30.8 + t * 28.0
                _add_armored_blast_door_bay(b, (bx_door, by_door, 0.0), width=6.4, height=7.2, rot_z=ang_front)

        # Crisp `scifi_signage_atlas` hull identification markings mounted flush onto armored plates on the upper glacis!
        for t, reg in ((0.22, "hangar_bay_01"), (0.54, "restricted_access"), (0.82, "sector_07_transit")):
            sx_p = sx * (25.5 + t * 123.0)
            sy_p = -19.9 + t * 26.0
            b.push_xform(Matrix.Translation(Vector((sx_p, sy_p, 28.4))) @ Matrix.Rotation(ang_front, 4, "Z"))
            b.chamfer_box((0.0, 0.45, 0.0), (10.6, 1.1, 3.2), cut=0.22, mat="mk_steel_dark", bucket="heavy")
            b.atlas_quad((0.0, -0.14, 0.0), 9.6, 2.4, atlas="signage", region=reg, facing="-Y")
            b.pop_xform()

        # Sweeping deeply recessed panoramic command-slit visor ribbon with armored vertical mullions!
        vx0, vy0 = sx * 36.0, -24.0
        vx1, vy1 = sx * 128.0, -6.2
        vmid = ((vx0 + vx1) * 0.5, (vy0 + vy1) * 0.5)
        vlen = math.hypot(vx1 - vx0, vy1 - vy0)
        vang = math.atan2(vy1 - vy0, vx1 - vx0) if sx > 0 else math.atan2(vy0 - vy1, vx0 - vx1)
        b.box((vmid[0], vmid[1], 21.4), (vlen + 2.4, 2.4, 3.2), "mk_steel_dark", bucket="heavy", rot=(0.0, 0.0, vang))
        # Overhanging armored visor brow lip
        b.box((vmid[0], vmid[1] - 1.1, 23.2), (vlen + 3.0, 2.2, 0.9), "mk_gunmetal", bucket="heavy", rot=(0.0, 0.0, vang))
        b.box((vmid[0], vmid[1] - 0.95, 19.8), (vlen, 0.24, 0.26), "mk_emissive_cyan", bucket="raw", rot=(0.0, 0.0, vang))
        # Vertical armored window mullions breaking up the long visor slit!
        for mi in range(-6, 7):
            frac = mi / 6.5
            mx = vmid[0] + math.cos(vang) * (frac * vlen * 0.48)
            my = vmid[1] + math.sin(vang) * (frac * vlen * 0.48)
            b.box((mx, my - 0.9, 21.4), (0.65, 1.4, 3.0), "mk_gunmetal", bucket="mech", rot=(0.0, 0.0, vang))
        vm = Matrix.Translation(Vector((vmid[0], vmid[1] - 0.72, 21.4))) @ Matrix.Rotation(vang, 4, "Z") @ Matrix.Diagonal((vlen, 0.5, 1.75, 1.0))
        bmesh.ops.create_cube(extra_visor, size=1.0, matrix=vm)

        # Track M1 Overhaul: ELIMINATE ALL BLANK OUTER FLANKS, REAR WALLS & FLAT ROOFTOP OF 320m BASTION!
        # 1. Outer Wing Sloped Flank (`(sx*168,-4)->(sx*176,46)` bottom, `(sx*146,8)->(sx*150,42)` top) — ~50m x 32m!
        gdl.dress_blank_wall_quad(
            b,
            (sx * 168.0, -4.0, 0.4), (sx * 176.0, 46.0, 0.4),
            (sx * 150.0, 42.0, 31.2), (sx * 146.0,  8.0, 31.2),
            outward_hint=(sx, -0.15, 0.0), pal=_MIL45_PAL,
            add_buttresses=True, add_louvers=True, add_pipes=True,
            add_catwalk=True, add_ladder=True, add_hatch=True, add_floods=True,
            glow_louvers=False, bay_width_target=12.5,
        )
        # 2. Rear-Outer Oblique Chamfer Flank (`(sx*176,46)->(sx*144,74)` bottom, `(sx*150,42)->(sx*128,62)` top) — ~42m x 32m!
        gdl.dress_blank_wall_quad(
            b,
            (sx * 176.0, 46.0, 0.4), (sx * 144.0, 74.0, 0.4),
            (sx * 128.0, 62.0, 31.2), (sx * 150.0, 42.0, 31.2),
            outward_hint=(sx * 0.7, 0.7, 0.0), pal=_MIL45_PAL,
            add_buttresses=True, add_louvers=True, add_pipes=True,
            add_catwalk=True, add_ladder=False, add_hatch=False, add_floods=True,
            bay_width_target=12.0,
        )
        # 3. Massive Rear Wing Wall (`(sx*144,74)->(sx*23,74)` bottom, `(sx*128,62)->(sx*26,62)` top) — ~120m x 32m!
        gdl.dress_blank_wall_quad(
            b,
            (sx * 144.0, 74.0, 0.4), (sx * 23.0, 74.0, 0.4),
            (sx * 26.0,  62.0, 31.2), (sx * 128.0, 62.0, 31.2),
            outward_hint=(0.0, 1.0, 0.0), pal=_MIL45_PAL,
            add_buttresses=True, add_louvers=True, add_pipes=True,
            add_catwalk=True, add_ladder=True, add_hatch=True, add_floods=True,
            bay_width_target=16.0,
        )
        # 4. Front Glacis Bay Enrichment: vertical pressurized pipe chases, maintenance balconies & floodlight pods!
        for t_p in (0.18, 0.50, 0.80):
            px_b = sx * (23.0 + t_p * 145.0)
            py_b = -32.0 + t_p * 28.0
            px_t = sx * (26.0 + t_p * 120.0)
            py_t = -18.0 + t_p * 26.0
            M_fg, _, _ = gdl.wall_frame_from_quad(
                (px_b - sx * 3.0, py_b - 0.3, 0.6), (px_b + sx * 3.0, py_b - 0.3, 0.6),
                (px_t + sx * 3.0, py_t - 0.3, 19.2), (px_t - sx * 3.0, py_t - 0.3, 19.2),
                outward_hint=(0.0, -1.0, 0.0),
            )
            b.push_xform(M_fg)
            gdl.add_pipe_manifold_run(b, 17.5, vertical=True, center=(0.0, -0.55, 0.0), n_pipes=2, pipe_r=0.32,
                                      spacing=0.88, add_valves=(t_p < 0.25), pal=_MIL45_PAL)
            gdl.add_wall_floodlight_pod(b, center=(0.0, -0.50, 8.2), scale=1.35, glow_key="emi_warm", pal=_MIL45_PAL)
            b.pop_xform()
        # 5. Rooftop Armored Mechanical Radiator & Exhaust Clusters on Z=32.8m Wing Decks!
        for rcx, rcy in ((sx * 72.0, 38.0), (sx * 116.0, 36.0)):
            gdl.add_rooftop_mechanical_cluster(
                b, center=(rcx, rcy, 32.8), width=18.0, depth=12.0, height=3.8,
                rot_z_deg=0.0, pal=_MIL45_PAL,
            )

    # Massive rear closing bridge monolith behind the 46m Hangar Trench (Y=26..74)
    cb0 = [(-26.0, 22.0), (26.0, 22.0), (26.0, 74.0), (-26.0, 74.0)]
    cb1 = [(-26.0, 28.0), (26.0, 28.0), (26.0, 68.0), (-26.0, 68.0)]
    b.tapered_prism(cb0, cb1, 0.0, 32.4, mat="mk_concrete", bucket="heavy")
    # Track M3: Hollow the 3-floor Bastion interior vault + vertical Upper-Citadel lift shaft + open
    # Hangar Trench rear blast portals (preserving 100% of Track M1's outer flanks, rear & roof greebles!)
    _carve_boxes_from_bmesh(
        b.buckets["heavy"],
        [
            # Main 3-floor Bastion interior cavity (`X:-46.6..+36.6, Y:+22.0..+59.0, Z:0..12.6`)
            ((-46.6, +22.0, -0.05), (+36.6, +59.0, 12.6)),
            # Rear Bridge 2-story Tactical Ops chamber (`X:-9.4..+9.4, Y:+53.0..+70.6, Z:0..8.8`)
            ((-9.4, +53.0, -0.05), (+9.4, +70.6, 8.8)),
            # Vertical Express Lift Column rising Z=12..33m into `m45_grand_upper_citadel_220m`!
            ((+11.6, +38.6, 12.0), (+18.4, +45.4, 33.2)),
            # Open Portal 1: Main Blast Airlock doorway into Rear Trench Wall (`(0, +22, 0)`)
            ((-2.45, +20.2, -0.05), (+2.45, +23.8, 3.65)),
            # Open Portal 2: Wide Hangar Mech Maintenance Bay doorway (`(+16, +22, 0)`)
            ((+11.4, +20.2, -0.05), (+20.6, +23.8, 3.75)),
            # Open Portal 3: 2F Hangar Control Gallery panoramic window overlooking Hangar Trench!
            ((-5.6, +20.2, 4.45), (+5.6, +23.8, 7.80)),
        ],
        mk.MICRO_SLOT_IDX["mk_gunmetal"],
    )
    # Crisp armored blast-door frames around the open Rear Trench portals!
    _add_open_blast_portal_frame(b, (0.0, 22.0, 0.0), width=4.6, height=3.6, depth=1.6, rot_z=0.0, beacon_mat="mk_emissive_cyan")
    _add_open_blast_portal_frame(b, (16.0, 22.0, 0.0), width=8.8, height=3.7, depth=1.6, rot_z=0.0, beacon_mat="mk_emissive_amber")
    gdl.dress_blank_wall_quad(
        b,
        (-25.0, 74.0, 0.4), (+25.0, 74.0, 0.4),
        (+25.0, 68.0, 31.8), (-25.0, 68.0, 31.8),
        outward_hint=(0.0, 1.0, 0.0), pal=_MIL45_PAL,
        add_buttresses=True, add_louvers=True, add_pipes=True,
        add_catwalk=True, add_ladder=False, add_hatch=True, add_floods=True,
        bay_width_target=14.0,
    )
    # Armored radiator/exhaust pods atop the 48m overhead hangar brow (Z=32.5m)
    for bx_r in (-16.0, +16.0):
        gdl.add_rooftop_mechanical_cluster(
            b, center=(bx_r, 12.0, 32.5), width=12.0, depth=9.0, height=3.0, pal=_MIL45_PAL,
        )

    # Colossal 48m-wide overhead armored hangar brow spanning the Hangar Trench entrance (Z=20..32.6m)
    b.chamfer_box((0.0, 12.0, 26.2), (52.0, 32.0, 12.6), cut=2.2, mat="mk_armor_hull", bucket="heavy")
    # Heavy bolted brow armor ribs (clear center so `HANGAR BAY 01` reads 100% unobstructed!)
    for rx in (-20.0, -11.0, +11.0, +20.0):
        b.chamfer_box((rx, -4.3, 26.2), (2.2, 1.8, 12.2), cut=0.35, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, -4.6, 26.4), (18.4, 1.1, 4.4), cut=0.25, mat="mk_steel_dark", bucket="heavy")
    b.atlas_quad((0.0, -5.22, 26.4), 16.8, 3.6, atlas="signage", region="hangar_bay_01", facing="-Y")
    b.box((0.0, -4.4, 20.5), (45.0, 0.42, 0.44), "mk_emissive_cyan", bucket="raw")
    apply_mil45_tier3("m45_grand_bastion_monolith_320m", b)
    mk_cache["m45_grand_bastion_monolith_320m"] = m4._finish_macro_with_extra_slots(b, mats, [(extra_visor, "m4_visor_glass")])

    # ------------------------------------------------------------------
    # F. UPGRADED 220m UPPER CITADEL PLINTH (`m45_grand_upper_citadel_220m`)
    #    Stepped concrete formwork courses, battered buttress pilasters, louvers, blast doors & signage!
    # ------------------------------------------------------------------
    b = mk.MicroBuilder("m45_grand_upper_citadel_220m")
    extra_u_v = bmesh.new()
    u0 = m4._chamfer_rect_pts(112.0, 42.0, 18.0)
    u1 = m4._chamfer_rect_pts(98.0, 35.0, 16.0)
    u2 = m4._chamfer_rect_pts(94.0, 33.0, 15.0)
    # 3 stepped poured-concrete lift courses (Z=0..6, 6.5..12.2, 12.7..18.0) with shadow channels!
    def _lerp_p(pa, pb, t):
        return [(a[0] + (b_pt[0] - a[0]) * t, a[1] + (b_pt[1] - a[1]) * t) for a, b_pt in zip(pa, pb)]
    for za, zb in ((0.0, 6.0), (6.5, 12.2), (12.7, 18.0)):
        b.tapered_prism(_lerp_p(u0, u1, za / 18.0), _lerp_p(u0, u1, zb / 18.0), za, zb, mat="mk_concrete", bucket="heavy")
    for zc in (6.0, 12.2):
        pc = [(x * 0.992, y * 0.992) for x, y in _lerp_p(u0, u1, zc / 18.0)]
        b.tapered_prism(pc, pc, zc - 0.08, zc + 0.58, mat="mk_steel_dark", bucket="heavy")
    # Overhanging armored belt cornice + upper weathered steel superstructure + parapet crown
    b.tapered_prism(u1, [(x * 1.018, y * 1.018) for x, y in u1], 17.8, 19.0, mat="mk_gunmetal", bucket="heavy")
    b.tapered_prism(u1, u2, 19.0, 24.5, mat="mk_armor_hull", bucket="heavy")
    b.tapered_prism(u2, [(x * 1.018, y * 1.018) for x, y in u2], 23.6, 25.0, mat="mk_gunmetal", bucket="heavy")

    # 8 heavy battered vertical buttress pilasters along the 220m front face + recessed louver bays!
    for rx in (-88.0, -68.0, -48.0, +48.0, +68.0, +88.0):
        b.beam((rx, -42.5, 0.0), (rx * 0.92, -35.2, 24.6), 3.2, 3.6, "mk_gunmetal", bucket="heavy")
        b.chamfer_box((rx, -43.0, 2.0), (4.2, 3.6, 4.0), cut=0.55, mat="mk_concrete", bucket="heavy")
    for lx in (-78.0, -58.0, +58.0, +78.0):
        _add_recessed_intake_louver_panel(b, (lx, -38.8, 9.4), width=11.0, height=4.6, depth=2.4, slats=5)
        b.box((lx, -34.8, 21.4), (12.0, 1.4, 2.2), "mk_steel_dark", bucket="heavy")
        bmesh.ops.create_cube(extra_u_v, size=1.0, matrix=Matrix.Translation(Vector((lx, -35.4, 21.4))) @ Matrix.Diagonal((10.8, 0.4, 1.35, 1.0)))

    # Monumental central stepped armored glacis prow (heavily articulated — NEVER a blank grey wedge!)
    p0 = [(-44.0, -48.0), (44.0, -48.0), (54.0, -34.0), (-54.0, -34.0)]
    p1 = [(-38.0, -40.0), (38.0, -40.0), (46.0, -30.0), (-46.0, -30.0)]
    for za, zb in ((0.0, 7.6), (8.2, 16.0), (16.6, 24.2)):
        b.tapered_prism(_lerp_p(p0, p1, za / 24.2), _lerp_p(p0, p1, zb / 24.2), za, zb, mat="mk_armor_hull" if za > 12 else "mk_concrete", bucket="heavy")
    for zc in (7.6, 16.0):
        pc = [(x * 0.992, y * 0.992) for x, y in _lerp_p(p0, p1, zc / 24.2)]
        b.tapered_prism(pc, pc, zc - 0.08, zc + 0.68, mat="mk_steel_dark", bucket="heavy")
    # 4 heavy vertical armored prow buttress ribs (clear center framing `SECTOR 07` plate!)
    for rx in (-32.0, -15.0, +15.0, +32.0):
        b.beam((rx, -48.6, 0.0), (rx * 0.88, -40.6, 24.4), 3.0, 3.6, "mk_gunmetal", bucket="heavy")
    for lx in (-24.0, +24.0):
        _add_recessed_intake_louver_panel(b, (lx, -45.2, 11.8), width=9.4, height=4.4, depth=2.6, slats=5)
    for lx in (-8.0, +8.0):
        _add_recessed_intake_louver_panel(b, (lx, -46.8, 4.4), width=8.6, height=4.2, depth=2.6, slats=4)
    # Recessed armored prow command visor ribbon + glowing amber horizon bar + `SECTOR 07` plate!
    b.box((0.0, -41.4, 20.0), (62.0, 2.2, 2.8), "mk_steel_dark", bucket="heavy")
    bmesh.ops.create_cube(extra_u_v, size=1.0, matrix=Matrix.Translation(Vector((0.0, -42.3, 20.0))) @ Matrix.Diagonal((58.0, 0.45, 1.6, 1.0)))
    b.box((0.0, -40.6, 23.0), (72.0, 0.38, 0.38), "mk_emissive_amber", bucket="raw")
    b.chamfer_box((0.0, -44.2, 12.2), (14.4, 1.2, 3.8), cut=0.25, mat="mk_steel_dark", bucket="heavy")
    b.atlas_quad((0.0, -44.88, 12.2), 13.0, 3.0, atlas="signage", region="sector_07_transit", facing="-Y")
    # Track M3: Hollow the Upper Citadel High-Command Tactical Ops vault (`Z_local = 0..9.2m` ->
    # `Z_world = 32..41.2m`) directly above the Bastion Express Lift Shaft at `(+15, -20)` while
    # preserving 100% of Track M1's exterior prow, flanks, chamfers, rear wall & roof greebles!
    _carve_boxes_from_bmesh(
        b.buckets["heavy"],
        [
            ((-20.0, -33.0, -0.30), (+20.0, +4.0, 9.20)),
        ],
        mk.MICRO_SLOT_IDX["mk_gunmetal"],
    )
    # Track M1 Overhaul: ELIMINATE ALL BLANK SIDE FLANKS (+/-X), 45-DEG CHAMFERS, 188m REAR WALL & ROOFTOP
    # OF `m45_grand_upper_citadel_220m` (was 0.23 tris/m^2 — worst blank walls in the entire project!)
    # 1. Both +/-X Side Flanks (`Y = -24..+24`, `X = +-112 -> +-94`, `Z = 0..24.5m`)
    for sx in (-1.0, 1.0):
        gdl.dress_blank_wall_quad(
            b,
            (sx * 112.0, -24.0, 0.4), (sx * 112.0, +24.0, 0.4),
            (sx * 94.0,  +18.0, 24.0), (sx * 94.0,  -18.0, 24.0),
            outward_hint=(sx, 0.0, 0.0), pal=_MIL45_PAL,
            add_buttresses=True, add_louvers=True, add_pipes=True,
            add_catwalk=True, add_ladder=True, add_hatch=True, add_floods=True,
            bay_width_target=11.0,
        )
        # Front & Rear 45-deg beveled corner chamfer faces (`25m x 25m` each!)
        for sy in (-1.0, 1.0):
            gdl.dress_blank_wall_quad(
                b,
                (sx * 94.0, sy * 42.0, 0.4), (sx * 112.0, sy * 24.0, 0.4),
                (sx * 94.0, sy * 18.0, 24.0), (sx * 79.0, sy * 33.0, 24.0),
                outward_hint=(sx * 0.7, sy * 0.7, 0.0), pal=_MIL45_PAL,
                add_buttresses=True, add_louvers=True, add_pipes=True,
                add_catwalk=False, add_ladder=False, add_hatch=False, add_floods=True,
                bay_width_target=10.5,
            )
        # Front flanking pipe chases tucked cleanly between the rx=68 buttress and lx=78 louver (plumb vertical in X!)
        M_flank_p, _, _ = gdl.wall_frame_from_quad(
            (sx * 70.2, -42.0, 0.5), (sx * 71.8, -42.0, 0.5),
            (sx * 71.8, -35.0, 17.5), (sx * 70.2, -35.0, 17.5),
            outward_hint=(0.0, -1.0, 0.0),
        )
        b.push_xform(M_flank_p)
        gdl.add_pipe_manifold_run(b, 15.8, vertical=True, center=(0.0, -0.55, 0.0), n_pipes=2, pipe_r=0.26, spacing=0.72, add_valves=False, pal=_MIL45_PAL)
        b.pop_xform()
        # Rooftop armored radiator/exhaust superstructure clusters flanking the upper citadel crown (Z=24.6m)
        for rx_u in (sx * 54.0, sx * 80.0):
            gdl.add_rooftop_mechanical_cluster(
                b, center=(rx_u, 4.0, 24.6), width=16.0, depth=14.0, height=3.6, pal=_MIL45_PAL,
            )
    # 2. Entire 188m Rear Wall (`Y = +42 -> +33, X = -94..+94, Z = 0..24.5m`)
    gdl.dress_blank_wall_quad(
        b,
        (-92.0, +42.0, 0.4), (+92.0, +42.0, 0.4),
        (+78.0, +33.0, 24.0), (-78.0, +33.0, 24.0),
        outward_hint=(0.0, 1.0, 0.0), pal=_MIL45_PAL,
        add_buttresses=True, add_louvers=True, add_pipes=True,
        add_catwalk=True, add_ladder=True, add_hatch=True, add_floods=True,
        bay_width_target=22.0,
    )
    apply_mil45_tier3("m45_grand_upper_citadel_220m", b)
    mk_cache["m45_grand_upper_citadel_220m"] = m4._finish_macro_with_extra_slots(b, mats, [(extra_u_v, "m4_visor_glass")])

    # ------------------------------------------------------------------
    # G. UPGRADED 56m COMMAND MONOLITH & NEW 32m GARRISON CONTROL TOWER!
    # ------------------------------------------------------------------
    def _build_command_tower(name: str, height_scale: float = 1.0, xy_scale: float = 1.0) -> bpy.types.Mesh:
        b = mk.MicroBuilder(name)
        s0 = m4._chamfer_rect_pts(13.5 * xy_scale, 12.0 * xy_scale, 3.6 * xy_scale)
        s1 = m4._chamfer_rect_pts(9.6 * xy_scale, 8.8 * xy_scale, 2.6 * xy_scale)
        s2 = m4._chamfer_rect_pts(8.2 * xy_scale, 7.8 * xy_scale, 2.2 * xy_scale)
        s3 = m4._chamfer_rect_pts(12.2 * xy_scale, 10.6 * xy_scale, 3.2 * xy_scale)
        s4 = m4._chamfer_rect_pts(11.6 * xy_scale, 10.0 * xy_scale, 3.0 * xy_scale)
        s5 = m4._chamfer_rect_pts(8.6 * xy_scale, 7.6 * xy_scale, 2.2 * xy_scale)
        hs = height_scale
        # Stepped poured concrete lower shaft with horizontal formwork channels!
        for za, zb in ((0.0, 7.6), (8.2, 15.8), (16.4, 24.0)):
            pa = [(a[0] + (b_pt[0] - a[0]) * (za / 24.0), a[1] + (b_pt[1] - a[1]) * (za / 24.0)) for a, b_pt in zip(s0, s1)]
            pb = [(a[0] + (b_pt[0] - a[0]) * (zb / 24.0), a[1] + (b_pt[1] - a[1]) * (zb / 24.0)) for a, b_pt in zip(s0, s1)]
            b.tapered_prism(pa, pb, za * hs, zb * hs, mat="mk_concrete", bucket="heavy")
        for zc in (7.6, 15.8):
            pc = [(a[0] + (b_pt[0] - a[0]) * (zc / 24.0), a[1] + (b_pt[1] - a[1]) * (zc / 24.0)) for a, b_pt in zip(s0, s1)]
            pc = [(x * 0.985, y * 0.985) for x, y in pc]
            b.tapered_prism(pc, pc, (zc - 0.1) * hs, (zc + 0.65) * hs, mat="mk_steel_dark", bucket="heavy")
        b.tapered_prism(s1, s2, 24.0 * hs, 35.0 * hs, mat="mk_gunmetal", bucket="heavy")
        b.tapered_prism(s2, s3, 35.0 * hs, 42.0 * hs, mat="mk_armor_hull", bucket="heavy")
        b.tapered_prism(s3, s4, 42.0 * hs, 52.0 * hs, mat="mk_armor_hull", bucket="heavy")
        b.tapered_prism(s4, s5, 52.0 * hs, 56.0 * hs, mat="mk_gunmetal", bucket="heavy")
        # 4 corner exoskeleton armor spines
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                b.beam((sx * 11.4 * xy_scale, sy * 10.0 * xy_scale, 0.0), (sx * 7.8 * xy_scale, sy * 7.4 * xy_scale, 35.0 * hs), 1.8 * xy_scale, 1.8 * xy_scale, "mk_gunmetal", bucket="heavy")
                b.beam((sx * 7.8 * xy_scale, sy * 7.4 * xy_scale, 35.0 * hs), (sx * 11.6 * xy_scale, sy * 10.2 * xy_scale, 42.5 * hs), 1.9 * xy_scale, 1.9 * xy_scale, "mk_gunmetal", bucket="heavy")
                b.beam((sx * 11.6 * xy_scale, sy * 10.2 * xy_scale, 42.5 * hs), (sx * 11.0 * xy_scale, sy * 9.6 * xy_scale, 52.5 * hs), 1.7 * xy_scale, 1.7 * xy_scale, "mk_gunmetal", bucket="heavy")
        # Recessed neck intake louvers on front & back + Track M1 Overhaul of ALL 4 shaft flanks,
        # lower plinth walls, cantilevered mid-tower maintenance catwalk ring, under-cab knee gussets & rooftop cluster!
        for sy in (-1.0, 1.0):
            _add_recessed_intake_louver_panel(
                b, (0.0, sy * 8.4 * xy_scale, 29.5 * hs),
                width=9.0 * xy_scale, height=4.8 * hs, depth=1.6 * xy_scale,
                rot_z=0.0 if sy < 0 else math.pi, slats=4,
            )
            # Lower plinth front/rear armor relief, vertical pipe chases & rear service blast door
            # Keep front (-Y) lower Z=0..4.2m clear for the open ground-floor elevator lobby blast portal!
            z_lo_q = 4.2 if sy < 0 else 0.4 * hs
            t_lo = min(0.95, z_lo_q / max(24.0 * hs, 1.0))
            w_lo = (9.2 + (6.8 - 9.2) * t_lo) * xy_scale
            y_lo = sy * (12.0 + (8.8 - 12.0) * t_lo) * xy_scale
            gdl.dress_blank_wall_quad(
                b,
                (-w_lo, y_lo, z_lo_q), (+w_lo, y_lo, z_lo_q),
                (+6.8 * xy_scale, sy * 8.8 * xy_scale, 23.6 * hs), (-6.8 * xy_scale, sy * 8.8 * xy_scale, 23.6 * hs),
                outward_hint=(0.0, sy, 0.0), pal=_MIL45_PAL,
                add_buttresses=False, add_louvers=True, add_pipes=True,
                add_catwalk=False, add_ladder=(sy > 0), add_hatch=(sy > 0), add_floods=True,
                bay_width_target=14.0 * xy_scale,
            )
        # Side (+/-X) lower concrete shaft AND upper neck flanks (previously 100% blank!)
        for sx in (-1.0, 1.0):
            gdl.dress_blank_wall_quad(
                b,
                (sx * 13.5 * xy_scale, -8.2 * xy_scale, 0.4 * hs), (sx * 13.5 * xy_scale, +8.2 * xy_scale, 0.4 * hs),
                (sx * 9.6 * xy_scale,  +6.0 * xy_scale, 23.6 * hs), (sx * 9.6 * xy_scale,  -6.0 * xy_scale, 23.6 * hs),
                outward_hint=(sx, 0.0, 0.0), pal=_MIL45_PAL,
                add_buttresses=True, add_louvers=True, add_pipes=True,
                add_catwalk=False, add_ladder=False, add_hatch=False, add_floods=True,
                bay_width_target=9.0 * xy_scale,
            )
            M_neck, _, _ = gdl.wall_frame_from_quad(
                (sx * 9.6 * xy_scale, -5.8 * xy_scale, 24.4 * hs), (sx * 9.6 * xy_scale, +5.8 * xy_scale, 24.4 * hs),
                (sx * 8.2 * xy_scale, +5.2 * xy_scale, 34.6 * hs), (sx * 8.2 * xy_scale, -5.2 * xy_scale, 34.6 * hs),
                outward_hint=(sx, 0.0, 0.0),
            )
            b.push_xform(M_neck)
            gdl.add_recessed_louver_bay(b, 6.2 * xy_scale, 4.2 * hs, center=(0.0, -0.25, 0.0), depth=0.95 * xy_scale, slats=4, pal=_MIL45_PAL)
            gdl.add_pipe_manifold_run(b, 8.8 * hs, vertical=True, center=(3.6 * xy_scale, -0.42, 0.0), n_pipes=2, pipe_r=0.22 * xy_scale, spacing=0.58 * xy_scale, add_valves=False, pal=_MIL45_PAL)
            b.pop_xform()
            # Diagonal structural knee-brace gussets under flared command bridge overhang (Z=34..42m)
            for by_k in (-4.2, 0.0, +4.2):
                b.beam((sx * 8.1 * xy_scale, by_k * xy_scale, 33.8 * hs),
                       (sx * 11.8 * xy_scale, by_k * xy_scale, 42.2 * hs),
                       0.62 * xy_scale, 0.85 * xy_scale, "mk_gunmetal", bucket="heavy")
        # Wrap-around grated maintenance catwalk collar at Z=24m neck junction
        b.ring((0.0, 0.0, 24.0 * hs), 11.6 * xy_scale, 9.4 * xy_scale, 0.28 * hs, "mk_gunmetal", segs=8, bucket="plate", rot=(0.0, 0.0, math.pi / 8.0))
        b.ring((0.0, 0.0, 24.16 * hs), 11.4 * xy_scale, 9.6 * xy_scale, 0.08 * hs, "mk_grate", segs=8, bucket="fine", rot=(0.0, 0.0, math.pi / 8.0))
        for ki in range(8):
            a0 = ki * math.pi / 4.0 + math.pi / 8.0
            a1 = (ki + 1) * math.pi / 4.0 + math.pi / 8.0
            p0 = (math.cos(a0) * 11.35 * xy_scale, math.sin(a0) * 11.35 * xy_scale)
            p1 = (math.cos(a1) * 11.35 * xy_scale, math.sin(a1) * 11.35 * xy_scale)
            b.tube((p0[0], p0[1], 24.1 * hs), (p0[0], p0[1], 25.3 * hs), 0.05 * xy_scale, "mk_gunmetal", segs=8, bucket="smooth")
            b.tube((p0[0], p0[1], 25.3 * hs), (p1[0], p1[1], 25.3 * hs), 0.048 * xy_scale, "mk_accent_paint", segs=8, bucket="smooth")
        # Rooftop armored radiator & sensor exhaust assembly on crown cap (Z=56m)
        gdl.add_rooftop_mechanical_cluster(
            b, center=(0.0, 0.8 * xy_scale, 56.0 * hs), width=10.2 * xy_scale, depth=8.2 * xy_scale,
            height=2.4 * hs, pal=_MIL45_PAL,
        )
        # Track M4: Surgically hollow Control Tower vertical elevator shaft + ground lobby + top panoramic
        # HQ Command Bridge cavern (`Z = z_hq .. z_hq + 4.7m`) & 360-degree window bands so
        # `oim_control_tower_hq_bridge_16m` looks straight out over the entire military base!
        z_hq = 24.0 if hs < 0.75 else 44.0
        hq_hx = max(7.30, 10.6 * xy_scale)
        hq_hy = max(6.30, 9.0 * xy_scale)
        win_wx = 5.25 if hs < 0.75 else 8.00
        win_wy = 4.35 if hs < 0.75 else 6.60
        _carve_boxes_from_bmesh(
            b.buckets["heavy"],
            [
                # Continuous vertical elevator shaft core from Z=0 straight up into Bridge HQ floor!
                ((-2.15, -0.15, -0.10), (+2.15, +4.15, z_hq + 0.30)),
                # Ground-floor entry lobby + open South (-Y) exterior blast doorway (for standalone towers!)
                ((-4.20, -8.80, -0.05), (+4.20, +0.20, 4.15)),
                ((-2.35, -14.20, -0.05), (+2.35, -5.80, 3.65)),
                # Top-floor panoramic Command Bridge HQ interior cavern (`Z = z_hq .. z_hq + 4.70 m`)
                ((-hq_hx, -hq_hy, z_hq - 0.05), (+hq_hx, +hq_hy, z_hq + 4.70)),
                # Open 360-degree Panoramic Bridge Window Belts (front/rear + sides, preserving all 4 corner armor piers!)
                ((-win_wx, -13.2 * xy_scale, z_hq + 0.96), (+win_wx, +13.2 * xy_scale, z_hq + 3.96)),
                ((-14.2 * xy_scale, -win_wy, z_hq + 0.96), (+14.2 * xy_scale, +win_wy, z_hq + 3.96)),
            ],
            mk.MICRO_SLOT_IDX["mk_gunmetal"],
        )
        # Framed open ground-floor blast portal surround on South (-Y) base face!
        _add_open_blast_portal_frame(
            b, (0.0, -12.0 * xy_scale, 0.0), width=4.4, height=3.6, depth=1.6, rot_z=0.0, beacon_mat="mk_emissive_cyan",
        )
        # External dark armored bridge mullions framing the open panoramic windows + overhanging brow!
        # (Clear transparent glass comes from `oim_control_tower_hq_bridge_16m` — ZERO opaque visor wall blocking view!)
        extra_v = bmesh.new()
        for mx in (-7.2, -3.8, 3.8, 7.2):
            b.beam((mx * xy_scale, -10.8 * xy_scale, z_hq + 0.85), (mx * xy_scale, -10.5 * xy_scale, z_hq + 4.15), 0.48 * xy_scale, 0.62 * xy_scale, "mk_steel_dark", bucket="heavy")
            b.beam((mx * xy_scale, +10.8 * xy_scale, z_hq + 0.85), (mx * xy_scale, +10.5 * xy_scale, z_hq + 4.15), 0.48 * xy_scale, 0.62 * xy_scale, "mk_steel_dark", bucket="heavy")
        for my in (-3.6, 3.6):
            b.beam((-12.2 * xy_scale, my * xy_scale, z_hq + 0.85), (-11.9 * xy_scale, my * xy_scale, z_hq + 4.15), 0.62 * xy_scale, 0.48 * xy_scale, "mk_steel_dark", bucket="heavy")
            b.beam((+12.2 * xy_scale, my * xy_scale, z_hq + 0.85), (+11.9 * xy_scale, my * xy_scale, z_hq + 4.15), 0.62 * xy_scale, 0.48 * xy_scale, "mk_steel_dark", bucket="heavy")
        b.tapered_prism(
            m4._chamfer_rect_pts(13.0 * xy_scale, 11.4 * xy_scale, 3.4 * xy_scale),
            m4._chamfer_rect_pts(12.3 * xy_scale, 10.7 * xy_scale, 3.2 * xy_scale),
            49.4 * hs, 51.4 * hs, mat="mk_steel_dark", bucket="heavy",
        )
        for sx in (-3.6, 3.6):
            b.beam((sx * xy_scale, -11.9 * xy_scale, max(4.2, 4.0 * hs)), (sx * 0.85 * xy_scale, -8.5 * xy_scale, 32.0 * hs), 0.34 * xy_scale, 0.28 * xy_scale, "mk_emissive_cyan", bucket="raw")
        b.ring((0.0, 0.0, 51.6 * hs), 12.2 * xy_scale, 11.8 * xy_scale, 0.34 * hs, "mk_emissive_cyan", segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8.0))
        b.ring((0.0, 0.0, 43.3 * hs), 12.2 * xy_scale, 11.8 * xy_scale, 0.28 * hs, "mk_emissive_amber", segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8.0))
        apply_mil45_tier3(name, b)
        return m4._finish_macro_with_extra_slots(b, mats, [(extra_v, "m4_visor_glass")])

    mk_cache["m45_command_monolith_56m"] = _build_command_tower("m45_command_monolith_56m", height_scale=1.0, xy_scale=1.0)
    mk_cache["m45_garrison_control_tower_32m"] = _build_command_tower("m45_garrison_control_tower_32m", height_scale=0.58, xy_scale=0.66)

    # ------------------------------------------------------------------
    # H. UPGRADED SQUADRON HANGAR WING (`m45_squadron_hangar_34m`)
    # ------------------------------------------------------------------
    b = mk.MicroBuilder("m45_squadron_hangar_34m")
    for sx in (-1.0, 1.0):
        cheek = [
            (sx * 11.0, 0.0), (sx * 17.4, 0.0), (sx * 14.2, 18.0), (sx * 10.6, 18.0),
            (sx * 10.6, 11.8), (sx * 11.0, 11.2),
        ]
        b.extrude_poly(cheek, 36.0, axis="Y", center=(0.0, 0.0, 0.0), mat="mk_concrete", bucket="heavy")
        # 4 heavy external chamfered armored buttress ribs along each hangar flank!
        for ry in (-13.5, -4.5, +4.5, +13.5):
            b.beam((sx * 17.2, ry, 0.0), (sx * 14.2, ry, 18.2), 1.8, 2.2, "mk_gunmetal", bucket="heavy")
        # Recessed horizontal expansion channels along hangar cheeks
        for cz in (5.8, 11.6):
            b.box((sx * 15.8, 0.0, cz), (2.2, 36.2, 0.48), "mk_steel_dark", bucket="heavy")
        # Track M1 Overhaul: Dress ALL 3 flank bays between the 4 ribs + Front Cheek faces!
        for by_i, by_c in enumerate((-9.0, 0.0, +9.0)):
            M_sh, sw_b, sh_b = gdl.wall_frame_from_quad(
                (sx * 17.3, by_c - 3.6, 0.4), (sx * 17.3, by_c + 3.6, 0.4),
                (sx * 14.3, by_c + 3.6, 17.6), (sx * 14.3, by_c - 3.6, 17.6),
                outward_hint=(sx, 0.0, 0.0),
            )
            b.push_xform(M_sh)
            gdl.add_armor_panel_relief_grid(b, sw_b * 0.86, sh_b * 0.84, center=(0.0, -0.06, 0.0), cols=2, rows=3, plate_depth=0.26, pilasters=False, pal=_MIL45_PAL)
            gdl.add_recessed_louver_bay(b, sw_b * 0.68, 3.0, center=(0.0, -0.24, sh_b * 0.20), depth=0.72, slats=4, pal=_MIL45_PAL)
            if by_i == 1:
                gdl.add_armored_service_hatch(b, center=(0.0, -0.18, -sh_b * 0.5 + 2.0), width=2.4, height=3.2, pal=_MIL45_PAL)
                gdl.add_wall_catwalk_balcony(b, sw_b * 0.96, depth=1.45, center=(0.0, -0.25, -0.05 * sh_b), rail_h=1.12, pal=_MIL45_PAL)
            else:
                gdl.add_pipe_manifold_run(b, sh_b * 0.86, vertical=True, center=(sw_b * 0.24, -0.40, 0.0), n_pipes=2, pipe_r=0.22, spacing=0.58, add_valves=(by_i == 0), pal=_MIL45_PAL)
                gdl.add_wall_floodlight_pod(b, center=(-sw_b * 0.16, -0.28, sh_b * 0.36), scale=1.05, glow_key="emi_warm", pal=_MIL45_PAL)
            b.pop_xform()
        # Front cheek face vents & vertical conduit beside hangar mouth (-Y = -18.0m)
        b.push_xform(gdl.wall_frame_from_axis((sx * 14.0, -18.0, 6.2), facing="-Y"))
        gdl.add_recessed_louver_bay(b, 3.2, 2.8, center=(0.0, -0.16, 2.2), depth=0.55, slats=4, pal=_MIL45_PAL)
        gdl.add_pipe_manifold_run(b, 10.0, vertical=True, center=(sx * 1.4, -0.32, 0.0), n_pipes=2, pipe_r=0.16, spacing=0.42, add_valves=False, pal=_MIL45_PAL)
        b.pop_xform()
    roof = [(-14.4, 11.4), (14.4, 11.4), (11.2, 18.6), (-11.2, 18.6)]
    b.extrude_poly(roof, 36.4, axis="Y", center=(0.0, 0.0, 0.0), mat="mk_armor_hull", bucket="heavy")
    # Stepped transverse armored roof blast ribs & rooftop exhaust louvers!
    for ry in (-12.0, -4.0, +4.0, +12.0):
        b.chamfer_box((0.0, ry, 18.7), (22.0, 1.6, 1.2), cut=0.25, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 19.3), (12.0, 14.0, 1.1), cut=0.25, mat="mk_steel_dark", bucket="heavy")
    # Track M1 Overhaul: Rear Wall (+Y = +18.0m) full articulation (tucked cleanly inside roof bevel) + Rooftop mechanical clusters!
    gdl.dress_blank_wall_quad(
        b,
        (-13.6, +18.0, 0.4), (+13.6, +18.0, 0.4),
        (+11.2, +18.0, 17.2), (-11.2, +18.0, 17.2),
        outward_hint=(0.0, 1.0, 0.0), pal=_MIL45_PAL,
        add_buttresses=True, add_louvers=True, add_pipes=True,
        add_catwalk=True, add_ladder=True, add_hatch=True, add_floods=True,
        bay_width_target=9.5,
    )
    gdl.add_rooftop_mechanical_cluster(b, center=(0.0, -8.0, 19.2), width=11.0, depth=6.5, height=2.2, pal=_MIL45_PAL)
    gdl.add_rooftop_mechanical_cluster(b, center=(0.0, +8.0, 19.2), width=11.0, depth=6.5, height=2.2, rot_z_deg=180.0, pal=_MIL45_PAL)
    # Protruding bolted front blast-cowl hood + `HANGAR BAY 01` fascia!
    b.chamfer_box((0.0, -19.0, 14.8), (26.4, 4.8, 4.0), cut=0.80, mat="mk_gunmetal", bucket="heavy")
    b.atlas_quad((0.0, -21.45, 14.8), 9.2, 2.1, atlas="signage", region="hangar_bay_01", facing="-Y")
    b.box((0.0, 14.8, 6.2), (22.4, 3.0, 12.4), "mk_steel_dark", bucket="heavy")
    b.box((0.0, -17.6, 11.5), (21.6, 0.45, 0.42), "mk_emissive_cyan", bucket="raw")
    b.box((0.0, 13.1, 10.4), (19.6, 0.40, 0.65), "mk_emissive_warm", bucket="raw")
    for sx in (-10.8, 10.8):
        b.box((sx, -17.8, 5.8), (0.35, 0.45, 10.2), "mk_emissive_amber", bucket="raw")
    apply_mil45_tier3("m45_squadron_hangar_34m", b)
    mk_cache["m45_squadron_hangar_34m"] = b.finish(mats)

    # ------------------------------------------------------------------
    # I. PURPOSE-SCULPTED OVERHANGING ARMORED RECON COMMAND BUNKER (`m45_outpost_command_bunker`)
    #    Replaces mil4_6's plain trapezoid with a multi-tiered overhanging stealth bunker!
    #    Exported as `m45_outpost_command_bunker.glb`!
    # ------------------------------------------------------------------
    b = mk.MicroBuilder("m45_outpost_command_bunker")
    extra_ob_v = bmesh.new()
    extra_ob_a = bmesh.new()

    # 1. Heavy battered poured-concrete lower fortification bunker (Z = 0..4.8m, ~23m x 16.5m)
    b0 = m4._chamfer_rect_pts(11.6, 8.2, 2.8)
    b1 = m4._chamfer_rect_pts(10.5, 7.3, 2.4)
    # 2 concrete formwork lift courses with crisp horizontal shadow channel
    bm_mid = [(a[0] * 0.5 + b_pt[0] * 0.5, a[1] * 0.5 + b_pt[1] * 0.5) for a, b_pt in zip(b0, b1)]
    b.tapered_prism(b0, bm_mid, 0.0, 2.25, mat="mk_concrete", bucket="heavy")
    b.tapered_prism([(x * 0.985, y * 0.985) for x, y in bm_mid], [(x * 0.985, y * 0.985) for x, y in bm_mid], 2.20, 2.48, mat="mk_steel_dark", bucket="heavy")
    b.tapered_prism(bm_mid, b1, 2.45, 4.75, mat="mk_concrete", bucket="heavy")

    # 6 heavy battered corner & flank armored concrete/gunmetal buttress piers bracing the lower bunker!
    for bx, by, ang in (
        (-10.8, -6.4, 38.0), (+10.8, -6.4, -38.0),
        (-10.8, +6.4, -38.0), (+10.8, +6.4, 38.0),
        (-11.4,  0.0, 90.0), (+11.4,  0.0, -90.0),
    ):
        b.push_xform(Matrix.Translation(Vector((bx, by, 0.0))) @ Matrix.Rotation(math.radians(ang), 4, "Z"))
        b.tapered_prism([(-0.9, -1.2), (0.9, -1.2), (0.7, 0.8), (-0.7, 0.8)],
                        [(-0.75, -0.5), (0.75, -0.5), (0.6, 0.6), (-0.6, 0.6)], 0.0, 4.9, mat="mk_gunmetal", bucket="heavy")
        b.pop_xform()

    # Armored ground-floor entrance porch flanking cheeks (frames the Blast-Lock Portal at Y=-8.0!)
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 3.4, -8.0, 2.3), (1.8, 3.2, 4.6), cut=0.35, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, -8.3, 4.65), (8.8, 3.6, 0.95), cut=0.25, mat="mk_armor_hull", bucket="heavy")
    b.box((0.0, -10.12, 4.45), (7.4, 0.14, 0.16), "mk_emissive_amber", bucket="raw")

    # 2. OVERHANGING BEVELED ARMORED COMMAND SUPERSTRUCTURE (Z = 4.6..8.9m)
    #    Juts aggressively forward toward -Y over the entrance & firing deck like a Star Citizen / Halo recon fort!
    ov_bot = [
        (-10.8, -7.8), (10.8, -7.8), (11.6, -5.6), (11.6, 5.2),
        (9.2, 7.6), (-9.2, 7.6), (-11.6, 5.2), (-11.6, -5.6),
    ]
    ov_mid = [
        (-11.4, -9.2), (11.4, -9.2), (12.2, -6.6), (12.2, 5.0),
        (9.8, 7.4), (-9.8, 7.4), (-12.2, 5.0), (-12.2, -6.6),
    ]
    ov_top = [
        (-10.0, -8.0), (10.0, -8.0), (10.8, -5.8), (10.8, 4.6),
        (8.6, 6.8), (-8.6, 6.8), (-10.8, 4.6), (-10.8, -5.8),
    ]
    # Angled cantilevered armored lower belly cheek (flaring outward!) + upper sloped command armor hull!
    b.tapered_prism(ov_bot, ov_mid, 4.65, 6.15, mat="mk_gunmetal", bucket="heavy")
    b.tapered_prism(ov_mid, ov_top, 6.15, 8.75, mat="mk_armor_hull", bucket="heavy")
    # Track M3: Hollow the 2-floor Command Bunker interior + open the real front Blast-Lock Porch doorway
    # (`(0, -7.6, 0)`) and panoramic 2F command visor opening (preserving 100% of Track M1 rear/flank/roof greebles!)
    _carve_boxes_from_bmesh(
        b.buckets["heavy"],
        [
            # 1F Entry Airlock + Lift Core Cavity (`X:-4.4..+4.4, Y:-7.7..+6.6, Z:0..4.2`)
            ((-4.4, -7.70, -0.05), (+4.4, +6.60, 4.20)),
            # 2F Overhanging Command Gallery + Lift Cavity (`X:-7.5..+7.5, Y:-7.7..+6.6, Z:4.0..8.3`)
            ((-7.5, -7.70, 4.00), (+7.5, +6.60, 8.30)),
            # Open Front Porch Blast Doorway between existing porch cheeks (`X:-2.35..+2.35, Y:-9.8..-7.0, Z:0..3.65`)
            ((-2.35, -9.80, -0.05), (+2.35, -7.00, 3.65)),
            # Open 2F Front Panoramic Command Visor Cutout (`X:-5.4..+5.4, Y:-9.5..-7.3, Z:5.85..7.85`)
            ((-5.40, -9.50, 5.85), (+5.40, -7.30, 7.85)),
        ],
        mk.MICRO_SLOT_IDX["mk_gunmetal"],
    )

    # Heavy overhanging angled ballistic brow hoods framing deep recessed panoramic & side visor bays!
    # Front panoramic visor bay (X = -8.4..+8.4, Z = 6.0..7.8m)
    b.chamfer_box((0.0, -9.25, 8.22), (18.8, 2.6, 1.05), cut=0.28, mat="mk_gunmetal", bucket="heavy")  # Brow hood!
    b.chamfer_box((0.0, -9.05, 5.75), (18.4, 2.0, 0.72), cut=0.22, mat="mk_steel_frame", bucket="heavy")  # Armored sill!
    # Keep dark recessed backing ONLY on the solid outer sensor wings (`|X| > 5.4`) so center visor opens to 2F ops!
    for sx in (-1.0, 1.0):
        b.box((sx * 7.0, -8.55, 6.95), (3.2, 1.2, 2.05), "mk_steel_dark", bucket="heavy")
    # Canted recessed ballistic glass panes (outer wings only; center clear glass comes from `oim_hangar_control_gallery_12m`!)
    for sx in (-1.0, 1.0):
        m4._add_prism_to_bm(
            extra_ob_v,
            [(sx * 5.4, -8.96), (sx * 8.3, -8.96), (sx * 8.3, -8.55), (sx * 5.4, -8.55)] if sx > 0 else [(sx * 8.3, -8.96), (sx * 5.4, -8.96), (sx * 5.4, -8.55), (sx * 8.3, -8.55)],
            [(sx * 5.4, -8.70), (sx * 8.3, -8.70), (sx * 8.3, -8.35), (sx * 5.4, -8.35)] if sx > 0 else [(sx * 8.3, -8.70), (sx * 5.4, -8.70), (sx * 5.4, -8.35), (sx * 8.3, -8.35)],
            6.15, 7.62,
        )
    # Heavy vertical chamfered armored blast-mullions slicing cleanly across the front visor!
    for mx in (-8.4, -4.8, -1.8, +1.8, +4.8, +8.4):
        b.beam((mx, -9.28, 5.85), (mx, -9.05, 8.10), 0.44, 0.72, "mk_gunmetal", bucket="plate")
    b.box((0.0, -9.85, 7.82), (17.6, 0.14, 0.14), "mk_emissive_cyan", bucket="raw")

    # Side flank recessed visor slits + armored brow hoods (West & East walls!)
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 11.9, -1.2, 8.15), (1.8, 9.6, 0.85), cut=0.22, mat="mk_gunmetal", bucket="heavy")
        b.box((sx * 11.4, -1.2, 6.95), (1.2, 8.8, 1.85), "mk_steel_dark", bucket="heavy")
        m4._add_prism_to_bm(
            extra_ob_v,
            [(sx * 11.65, -5.2), (sx * 11.65, 2.8), (sx * 11.15, 2.8), (sx * 11.15, -5.2)] if sx > 0 else [(sx * 11.15, -5.2), (sx * 11.15, 2.8), (sx * 11.65, 2.8), (sx * 11.65, -5.2)],
            [(sx * 11.45, -5.2), (sx * 11.45, 2.8), (sx * 10.95, 2.8), (sx * 10.95, -5.2)] if sx > 0 else [(sx * 10.95, -5.2), (sx * 10.95, 2.8), (sx * 11.45, 2.8), (sx * 11.45, -5.2)],
            6.25, 7.55,
        )
        for my in (-3.2, -1.2, +0.8):
            b.box((sx * 11.8, my, 6.95), (0.55, 0.36, 1.85), "mk_gunmetal", bucket="mech")

    # 3. MULTI-TIERED BEVELED ROOF ARMOR PLATES + STEPPED COMMAND CAP + PARAPET SKIRTS!
    # Lower armored roof perimeter collar + snow-catching recessed deck
    b.tapered_prism(
        [(-10.4, -8.4), (10.4, -8.4), (11.2, -6.0), (11.2, 4.8), (8.8, 7.2), (-8.8, 7.2), (-11.2, 4.8), (-11.2, -6.0)],
        [(-10.0, -8.0), (10.0, -8.0), (10.8, -5.8), (10.8, 4.6), (8.6, 6.8), (-8.6, 6.8), (-10.8, 4.6), (-10.8, -5.8)],
        8.65, 9.25, mat="mk_gunmetal", bucket="heavy",
    )
    # Multi-tiered beveled interlocking roof armor plates with raised structural rib seams!
    for rx in (-6.0, 0.0, +6.0):
        b.chamfer_box((rx, -1.0, 9.22), (5.5, 11.4, 0.56), cut=0.20, mat="mk_armor_hull", bucket="plate")
    # Raised armored tactical sensor penthouse / comms plinth on rear-center roof (Z=9.2..10.35m)
    b.tapered_prism(m4._chamfer_rect_pts(6.6, 4.4, 1.4), m4._chamfer_rect_pts(5.8, 3.8, 1.2), 9.25, 10.35, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, 1.8, 10.35), (10.4, 6.4, 0.32), cut=0.14, mat="mk_armor_hull", bucket="plate")
    # Rooftop armored intake louver vents & front signage plate (`RESTRICTED ACCESS` + `AIRLOCK PRESSURIZED`)
    _add_recessed_intake_louver_panel(b, (-6.2, -7.8, 2.3), width=3.2, height=2.2, depth=1.1, slats=4)
    _add_recessed_intake_louver_panel(b, (+6.2, -7.8, 2.3), width=3.2, height=2.2, depth=1.1, slats=4)
    b.atlas_quad((-6.2, -8.42, 4.05), 2.8, 0.72, atlas="signage", region="restricted_access", facing="-Y")
    b.atlas_quad((+6.2, -8.42, 4.05), 2.8, 0.72, atlas="signage", region="airlock_pressurized", facing="-Y")
    # Track M1 Overhaul: Dress 100% blank Rear Wall (+Y) + Lower Side Flanks (+/-X) + Rooftop Mechanical Cluster!
    gdl.dress_blank_wall_quad(
        b,
        (-8.6, +8.1, 0.2), (+8.6, +8.1, 0.2),
        (+7.8, +7.2, 8.6), (-7.8, +7.2, 8.6),
        outward_hint=(0.0, 1.0, 0.0), pal=_MIL45_PAL,
        add_buttresses=True, add_louvers=True, add_pipes=True,
        add_catwalk=False, add_ladder=True, add_hatch=True, add_floods=True,
        bay_width_target=5.6,
    )
    for sx in (-1.0, 1.0):
        b.push_xform(gdl.wall_frame_from_axis((sx * 11.0, 0.0, 2.4), facing="+X" if sx > 0 else "-X", slope_deg=10.0))
        gdl.add_recessed_louver_bay(b, 4.2, 2.2, center=(0.0, -0.22, 0.0), depth=0.58, slats=4, pal=_MIL45_PAL)
        gdl.add_pipe_manifold_run(b, 8.0, vertical=False, center=(0.0, -0.38, -1.2), n_pipes=2, pipe_r=0.16, spacing=0.40, add_valves=False, pal=_MIL45_PAL)
        b.pop_xform()
    gdl.add_rooftop_mechanical_cluster(b, center=(0.0, 1.8, 10.5), width=8.4, depth=5.0, height=1.85, pal=_MIL45_PAL)

    apply_mil45_tier3("m45_outpost_command_bunker", b)
    mk_cache["m45_outpost_command_bunker"] = m4._finish_macro_with_extra_slots(
        b, mats, [(extra_ob_v, "m4_visor_glass"), (extra_ob_a, "m4_visor_amber")],
    )

    # ------------------------------------------------------------------
    # J. UNIFIED DOUBLE-DECK GARRISON BARRACKS & HANGAR MONOLITH (`m45_garrison_hangar_monolith`)
    #    84m wide x 42m deep x 22m tall — Hand-crafted centerpiece of the 180m Mid-Scale Garrison!
    #    Exported as `m45_garrison_hangar_monolith.glb`!
    # ------------------------------------------------------------------
    b = mk.MicroBuilder("m45_garrison_hangar_monolith")
    extra_g_v = bmesh.new()
    extra_g_a = bmesh.new()

    # 1. RIGHT/CENTER WING (X = -6..+38, Y = -20..+22): ENCLOSED CAPITAL HANGAR BAY (28m wide x 13m tall!)
    #    Center of hangar bay mouth is at X = +16.0m so it aligns 100% seamlessly with the 22m cantilevered deck!
    hangar_cx = 16.0
    for sx in (-1.0, 1.0):
        # Massive battered concrete/armor hangar bay flanking cheeks (leaving X=2..30 open, 28m wide!)
        cheek = [
            (hangar_cx + sx * 13.5, 0.0), (hangar_cx + sx * 22.0, 0.0),
            (hangar_cx + sx * 19.2, 20.5), (hangar_cx + sx * 13.0, 20.5),
            (hangar_cx + sx * 13.0, 13.2), (hangar_cx + sx * 13.5, 12.6),
        ]
        b.extrude_poly(cheek, 42.0, axis="Y", center=(0.0, 1.0, 0.0), mat="mk_concrete", bucket="heavy")
        # 5 heavy battered external buttress ribs along hangar flank + horizontal formwork channels
        for ry in (-16.0, -7.5, +1.0, +9.5, +18.0):
            b.beam((hangar_cx + sx * 21.8, ry, 0.0), (hangar_cx + sx * 19.2, ry, 20.6), 2.0, 2.4, "mk_gunmetal", bucket="heavy")
        for cz in (6.4, 13.2):
            b.box((hangar_cx + sx * 20.2, 1.0, cz), (2.4, 42.2, 0.55), "mk_steel_dark", bucket="heavy")
        # Track M1 Overhaul (USER CALLOUT #2 — MEDIUM MILITARY FORTRESS BLANK SIDES!):
        # Dress ALL 4 East (+X) outer hangar flank bays between the 5 buttresses (ry=-16,-7.5,+1,+9.5,+18)!
        if sx > 0:
            for bi, by_c in enumerate((-11.75, -3.25, +5.25, +13.75)):
                M_ef, ew_b, eh_b = gdl.wall_frame_from_quad(
                    (hangar_cx + 21.8, by_c - 3.6, 0.4), (hangar_cx + 21.8, by_c + 3.6, 0.4),
                    (hangar_cx + 19.2, by_c + 3.6, 20.0), (hangar_cx + 19.2, by_c - 3.6, 20.0),
                    outward_hint=(1.0, 0.0, 0.0),
                )
                b.push_xform(M_ef)
                gdl.add_armor_panel_relief_grid(b, ew_b * 0.88, eh_b * 0.86, center=(0.0, -0.06, 0.0), cols=2, rows=3, plate_depth=0.30, pilasters=False, pal=_MIL45_PAL)
                gdl.add_recessed_louver_bay(b, ew_b * 0.72, 3.6, center=(0.0, -0.26, eh_b * 0.22), depth=0.82, slats=5, pal=_MIL45_PAL)
                if bi in (0, 2):
                    gdl.add_pipe_manifold_run(b, eh_b * 0.88, vertical=True, center=(ew_b * 0.26, -0.45, 0.0), n_pipes=3, pipe_r=0.22, spacing=0.58, add_valves=(bi == 0), pal=_MIL45_PAL)
                    gdl.add_wall_floodlight_pod(b, center=(-ew_b * 0.20, -0.32, eh_b * 0.38), scale=1.15, glow_key="emi_warm", pal=_MIL45_PAL)
                else:
                    gdl.add_armored_service_hatch(b, center=(0.0, -0.20, -eh_b * 0.5 + 2.2), width=2.8, height=3.6, pal=_MIL45_PAL)
                b.pop_xform()
            # Continuous cantilevered perimeter maintenance catwalk & caged ladder along East Hangar Flank!
            M_ecat, _, _ = gdl.wall_frame_from_quad(
                (hangar_cx + 21.8, -16.0, 0.0), (hangar_cx + 21.8, +18.0, 0.0),
                (hangar_cx + 19.2, +18.0, 20.5), (hangar_cx + 19.2, -16.0, 20.5),
                outward_hint=(1.0, 0.0, 0.0),
            )
            b.push_xform(M_ecat)
            gdl.add_wall_catwalk_balcony(b, 26.0, depth=1.65, center=(0.0, -0.30, -0.8), rail_h=1.15, pal=_MIL45_PAL)
            gdl.add_caged_ladder_run(b, 17.5, center=(-11.2, -0.42, -0.5), width=0.62, cage=True, pal=_MIL45_PAL)
            b.pop_xform()
        # Dress Front Hangar Cheek slabs (`-Y = -20m`) flanking the 28m hangar door mouth!
        b.push_xform(gdl.wall_frame_from_axis((hangar_cx + sx * 17.4, -20.0, 7.0), facing="-Y"))
        gdl.add_armor_panel_relief_grid(b, 5.4, 12.0, center=(0.0, -0.08, 0.0), cols=2, rows=3, plate_depth=0.26, pilasters=False, pal=_MIL45_PAL)
        gdl.add_recessed_louver_bay(b, 4.2, 3.2, center=(0.0, -0.24, 2.8), depth=0.68, slats=4, pal=_MIL45_PAL)
        gdl.add_pipe_manifold_run(b, 11.5, vertical=True, center=(sx * 2.0, -0.38, 0.0), n_pipes=2, pipe_r=0.18, spacing=0.46, add_valves=False, pal=_MIL45_PAL)
        gdl.add_wall_floodlight_pod(b, center=(0.0, -0.30, 5.2), scale=1.15, glow_key="emi_warm", pal=_MIL45_PAL)
        b.pop_xform()

    # Massive angled armored hangar roof vault spanning X = -4..+36, Z = 13.0..21.2m!
    roof_p = [(hangar_cx - 19.5, 13.0), (hangar_cx + 19.5, 13.0), (hangar_cx + 16.0, 21.2), (hangar_cx - 16.0, 21.2)]
    b.extrude_poly(roof_p, 42.4, axis="Y", center=(0.0, 1.0, 0.0), mat="mk_armor_hull", bucket="heavy")
    for ry in (-14.0, -5.0, +4.0, +13.0):
        b.chamfer_box((hangar_cx, ry, 21.3), (31.0, 1.8, 1.35), cut=0.28, mat="mk_gunmetal", bucket="heavy")

    # Protruding cantilevered armored blast-cowl hood over hangar mouth (-Y = -20..-25.5m) + `HANGAR BAY 01`!
    b.chamfer_box((hangar_cx, -22.4, 16.8), (34.0, 5.6, 5.4), cut=0.95, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((hangar_cx, -25.1, 16.8), (15.4, 0.85, 3.6), cut=0.22, mat="mk_steel_dark", bucket="heavy")
    b.atlas_quad((hangar_cx, -25.60, 16.8), 14.0, 3.0, atlas="signage", region="hangar_bay_01", facing="-Y")
    # Sealed armored rear hangar bulkhead + glowing interior warm/cyan bay strip lights!
    b.box((hangar_cx, 19.6, 6.8), (27.6, 3.2, 13.6), "mk_steel_dark", bucket="heavy")
    b.box((hangar_cx, -19.6, 13.1), (26.6, 0.45, 0.44), "mk_emissive_cyan", bucket="raw")
    b.box((hangar_cx, 17.8, 11.4), (24.0, 0.42, 0.72), "mk_emissive_warm", bucket="raw")
    for sx in (-13.2, +13.2):
        b.box((hangar_cx + sx, -19.8, 6.4), (0.38, 0.48, 11.4), "mk_emissive_amber", bucket="raw")
    # Dark wet-slate interior hangar floor slab
    b.box((hangar_cx, 1.0, -0.05), (27.4, 42.0, 0.14), "mk_ceramic_tile", bucket="heavy")

    # 2. LEFT WING (X = -46..-4, Y = -18..+22): DOUBLE-DECK ARMORED GARRISON BARRACKS & OPS BLOCK!
    #    Joined seamlessly into the west cheek of the hangar so it reads as ONE unified fortress monolith!
    #    Lower battered poured-concrete fortification tier (Z = 0..10.2m) in 2 formwork courses!
    bar_b0 = [(-46.0, -16.0), (-4.0, -16.0), (-4.0, 22.0), (-42.0, 22.0), (-46.0, 17.0)]
    bar_b1 = [(-44.0, -13.5), (-4.0, -13.5), (-4.0, 20.5), (-40.5, 20.5), (-44.0, 16.0)]
    bar_bm = [(a[0] * 0.5 + b_pt[0] * 0.5, a[1] * 0.5 + b_pt[1] * 0.5) for a, b_pt in zip(bar_b0, bar_b1)]
    b.tapered_prism(bar_b0, bar_bm, 0.0, 4.85, mat="mk_concrete", bucket="heavy")
    b.tapered_prism([(x * 0.992, y * 0.992) for x, y in bar_bm], [(x * 0.992, y * 0.992) for x, y in bar_bm], 4.80, 5.25, mat="mk_steel_dark", bucket="heavy")
    b.tapered_prism(bar_bm, bar_b1, 5.20, 10.2, mat="mk_concrete", bucket="heavy")

    # Heavy overhanging beveled upper armored command/barracks deck (Z = 10.0..19.2m)
    bar_u0 = [(-45.2, -15.4), (-4.0, -15.4), (-4.0, 20.8), (-41.2, 20.8), (-45.2, 16.2)]
    bar_u1 = [(-42.5, -13.2), (-4.0, -13.2), (-4.0, 19.2), (-39.0, 19.2), (-42.5, 14.8)]
    b.tapered_prism(bar_b1, bar_u0, 9.9, 11.5, mat="mk_gunmetal", bucket="heavy")
    b.tapered_prism(bar_u0, bar_u1, 11.5, 18.8, mat="mk_armor_hull", bucket="heavy")
    # Overhanging roof parapet cornice + stepped interlocking roof armor plates!
    b.tapered_prism(bar_u1, [(x * 1.016, y * 1.016) for x, y in bar_u1], 18.2, 19.8, mat="mk_gunmetal", bucket="heavy")
    for rx in (-35.0, -24.0, -13.0):
        b.chamfer_box((rx, 3.0, 19.8), (9.6, 28.0, 0.85), cut=0.28, mat="mk_armor_hull", bucket="heavy")
    # Track M3+M4: Hollow the 2-floor Left Garrison Barracks Wing + open BOTH real exterior doorways
    # (Door A front blast portal at `(-25.5, -14.5, 0)` & Door B wide 6m Hangar-side airlock at `(+2.5, -2.5, 0)`)
    # PLUS the 2F Hangar Control Observation Gallery overlooking the 28m Hangar Bay AND the vertical
    # Control Tower Elevator Shaft passage climbing straight through the barracks roof at `(-17.5, +11.5)`!
    # Preserves 100% of Track M1's East/West/Rear flanks, buttresses, louvers, visors & roof clusters!
    _carve_boxes_from_bmesh(
        b.buckets["heavy"],
        [
            # 1F Main Garrison Barracks Wing Cavity (`X:-38.2..-3.2, Y:-14.65..+18.0, Z:0..4.25`)
            ((-38.2, -14.65, -0.05), (-3.2, +18.0, 4.25)),
            # 2F Upper Garrison Ops Wing Cavity (`X:-38.2..-3.2, Y:-12.4..+14.2, Z:4.10..8.60`)
            ((-38.2, -12.40, 4.10), (-3.2, +14.2, 8.60)),
            # Door A: Front Exterior Armored Blast Doorway (`X:-27.85..-23.15, Y:-17.2..-14.0, Z:0..3.65`)
            ((-27.85, -17.20, -0.05), (-23.15, -14.00, 3.65)),
            # 1F West Hangar Cheek Airlock Chamber (`oim_hangar_access_airlock_12m`: X:-5.8..+2.6, Y:-8.7..+3.7, Z:0..4.15)
            ((-5.80, -8.70, -0.05), (+2.60, +3.70, 4.15)),
            # Door B: Wide 6.0m Hangar-Bay Side Access Portal (`X:-5.8..+3.8, Y:-5.65..+0.65, Z:0..3.65`)
            ((-5.80, -5.65, -0.05), (+3.80, +0.65, 3.65)),
            # Flanking 1F Hangar Airlock Observation Windows (`X:-5.8..+3.8, Y:-8.2..+3.2, Z:1.00..3.05`)
            ((-5.80, -8.20, 1.00), (+3.80, +3.20, 3.05)),
            # 2F Hangar Control Gallery Observation Recess directly above Hangar Access Airlock!
            ((-5.80, -9.40, 4.00), (+3.80, +4.40, 8.20)),
            # Vertical Control Tower Elevator Shaft rising cleanly through upper barracks roof (`Z=7.9..21.5 m`)!
            ((-19.70, +9.30, 7.90), (-15.30, +13.70, 21.50)),
        ],
        mk.MICRO_SLOT_IDX["mk_gunmetal"],
    )
    # Crisp chamfered armored blast-door portal frames on BOTH Door A (Front) & Door B (Wide Hangar Airlock)!
    _add_open_blast_portal_frame(b, (-25.5, -16.0, 0.0), width=4.6, height=3.6, depth=1.9, rot_z=0.0, beacon_mat="mk_emissive_amber")
    _add_open_blast_portal_frame(b, (+2.5, -2.5, 0.0), width=6.0, height=3.6, depth=1.4, rot_z=math.pi * 0.5, beacon_mat="mk_emissive_cyan")

    # 5 heavy battered vertical buttress piers along the barracks front (-Y) & west (-X) flanks!
    for bx in (-42.0, -31.0, -20.0, -9.0):
        b.beam((bx, -16.4, 0.0), (bx, -14.2, 19.4), 2.2, 2.8, "mk_gunmetal", bucket="heavy")
        b.chamfer_box((bx, -16.8, 1.8), (3.0, 2.8, 3.6), cut=0.45, mat="mk_concrete", bucket="heavy")
    for by in (-10.0, +2.0, +14.0):
        b.beam((-46.2, by, 0.0), (-43.2, by, 19.2), 2.2, 2.6, "mk_gunmetal", bucket="heavy")

    # Deep recessed double-deck panoramic armored visor bays with overhanging blast brow hoods!
    b.chamfer_box((-25.0, -15.6, 16.8), (34.0, 2.6, 1.15), cut=0.30, mat="mk_gunmetal", bucket="heavy")
    b.box((-25.0, -14.8, 14.6), (32.4, 1.8, 3.2), "mk_steel_dark", bucket="heavy")
    m4._add_prism_to_bm(
        extra_g_v,
        [(-40.2, -15.75), (-9.8, -15.75), (-9.8, -15.1), (-40.2, -15.1)],
        [(-40.2, -15.45), (-9.8, -15.45), (-9.8, -14.8), (-40.2, -14.8)],
        13.2, 16.0,
    )
    for mx in (-37.0, -31.0, -25.0, -19.0, -13.0):
        b.box((mx, -15.85, 14.6), (0.62, 1.35, 3.3), "mk_gunmetal", bucket="mech")
    b.box((-25.0, -16.3, 12.6), (33.0, 0.22, 0.24), "mk_emissive_cyan", bucket="raw")

    # Lower-deck recessed warm barracks visor slits + intake louver vents + `SECTOR 07` plate!
    _add_recessed_intake_louver_panel(b, (-36.5, -15.2, 6.2), width=6.8, height=3.4, depth=1.6, slats=4)
    _add_recessed_intake_louver_panel(b, (-14.5, -15.2, 6.2), width=6.8, height=3.4, depth=1.6, slats=4)
    b.box((-25.5, -15.0, 7.6), (8.6, 1.4, 2.0), "mk_steel_dark", bucket="heavy")
    m4._add_prism_to_bm(
        extra_g_a,
        [(-29.2, -15.62), (-21.8, -15.62), (-21.8, -15.1), (-29.2, -15.1)],
        [(-29.2, -15.45), (-21.8, -15.45), (-21.8, -14.9), (-29.2, -14.9)],
        6.8, 8.3,
    )
    b.atlas_quad((-25.5, -16.2, 10.7), 7.8, 1.85, atlas="signage", region="sector_07_transit", facing="-Y")

    # Track M1 Overhaul (USER CALLOUT #2 — MEDIUM MILITARY FORTRESS BLANK WEST FLANK, REAR WALL & ROOFTOP!):
    # 1. West Barracks Flank (`X = -46 -> -42.5, Y = -14..+16, Z = 0..19m` — completely blank in Fort Dust-7 & Garrison!)
    gdl.dress_blank_wall_quad(
        b,
        (-46.0, -14.0, 0.4), (-46.0, +16.0, 0.4),
        (-42.5, +14.8, 18.6), (-42.5, -13.2, 18.6),
        outward_hint=(-1.0, 0.0, 0.0), pal=_MIL45_PAL,
        add_buttresses=False, add_louvers=True, add_pipes=True,
        add_catwalk=True, add_ladder=True, add_hatch=True, add_floods=True,
        bay_width_target=9.5,
    )
    # Recessed armored tactical observation slit window along upper West Barracks flank (Z = 14.6m)
    b.box((-43.8, 2.0, 14.6), (1.8, 16.0, 2.4), "mk_steel_dark", bucket="heavy")
    m4._add_prism_to_bm(
        extra_g_v,
        [(-44.65, -5.6), (-44.65, 9.6), (-44.0, 9.6), (-44.0, -5.6)],
        [(-44.35, -5.6), (-44.35, 9.6), (-43.7, 9.6), (-43.7, -5.6)],
        13.6, 15.6,
    )
    for my_w in (-3.6, 0.0, +3.6, +7.2):
        b.box((-44.65, my_w, 14.6), (0.65, 0.48, 2.5), "mk_gunmetal", bucket="mech")

    # 2. Entire 84m-Wide Rear Wall (`Y = +22 -> +19.2`, Barracks + Hangar Rear Bulkhead — previously 100% BLANK!)
    gdl.dress_blank_wall_quad(
        b,
        (-41.5, +22.0, 0.4), (-4.5, +22.0, 0.4),
        (-4.5,  +19.2, 18.6), (-39.0, +19.2, 18.6),
        outward_hint=(0.0, 1.0, 0.0), pal=_MIL45_PAL,
        add_buttresses=True, add_louvers=True, add_pipes=True,
        add_catwalk=True, add_ladder=True, add_hatch=True, add_floods=True,
        bay_width_target=9.5,
    )
    gdl.dress_blank_wall_quad(
        b,
        (-1.5, +22.0, 0.4), (+33.5, +22.0, 0.4),
        (+31.8, +22.0, 19.2), (+0.2, +22.0, 19.2),
        outward_hint=(0.0, 1.0, 0.0), pal=_MIL45_PAL,
        add_buttresses=True, add_louvers=True, add_pipes=True,
        add_catwalk=True, add_ladder=False, add_hatch=True, add_floods=True,
        bay_width_target=9.5,
    )

    # 3. Monumental 84m x 42m Rooftop Mechanical Superstructure (Radiators, Exhaust Cowls & Cross-Pipes!)
    #    Barracks HVAC cluster placed cleanly SW of the Control Tower island mount at (-17.5, +9.5)!
    gdl.add_rooftop_mechanical_cluster(b, center=(hangar_cx, -8.5, 21.3), width=14.0, depth=7.2, height=2.6, pal=_MIL45_PAL)
    gdl.add_rooftop_mechanical_cluster(b, center=(hangar_cx, +8.5, 21.3), width=14.0, depth=7.2, height=2.6, rot_z_deg=180.0, pal=_MIL45_PAL)
    gdl.add_rooftop_mechanical_cluster(b, center=(-32.5, -3.5, 20.2), width=11.0, depth=7.2, height=2.4, pal=_MIL45_PAL)
    # Transverse pressurized coolant pipe manifold linking Barracks rooftop to Hangar vault ridge (south of tower!)
    for py_r in (-5.2, -1.2):
        b.tube((-10.5, py_r, 21.6), (+8.5, py_r, 21.6), 0.36, "mk_steel_frame", segs=10, bucket="smooth")
        for fx_r in (-8.0, -2.0, +4.0):
            b.flange_joint((fx_r, py_r, 21.6), (0.0, math.pi * 0.5, 0.0), 0.36, mat="mk_gunmetal", bolt_count=6)

    apply_mil45_tier3("m45_garrison_hangar_monolith", b)
    mk_cache["m45_garrison_hangar_monolith"] = m4._finish_macro_with_extra_slots(
        b, mats, [(extra_g_v, "m4_visor_glass"), (extra_g_a, "m4_visor_amber")],
    )

    # ------------------------------------------------------------------
    # K. UPGRADED OUTPOST PERIMETER BLAST BARRICADE (`m45_outpost_barricade_16m`)
    # ------------------------------------------------------------------
    b = mk.MicroBuilder("m45_outpost_barricade_16m")
    prof = [(-1.35, 0.0), (1.35, 0.0), (0.78, 3.35), (-0.78, 3.35)]
    b.extrude_poly(prof, 16.0, axis="X", center=(0.0, 0.0, 0.0), mat="mk_concrete", bucket="heavy")
    # Recessed horizontal formwork groove + top armored blast coping cap!
    b.box((0.0, 0.0, 1.65), (16.1, 2.18, 0.22), "mk_steel_dark", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 3.38), (16.2, 1.75, 0.42), cut=0.14, mat="mk_gunmetal", bucket="heavy")
    for rx in (-6.4, -2.1, +2.1, +6.4):
        b.chamfer_box((rx, -0.58, 1.55), (0.95, 1.55, 3.15), cut=0.18, mat="mk_gunmetal", bucket="heavy")
        b.chamfer_box((rx, +0.58, 1.55), (0.95, 1.55, 3.15), cut=0.18, mat="mk_steel_frame", bucket="heavy")
    # Track M1 Overhaul: Armored firing/sensor embrasure plates & rear pressurized conduit chase on barricade!
    for bx_p in (-4.25, 0.0, +4.25):
        b.chamfer_box((bx_p, -1.06, 2.25), (2.8, 0.28, 1.05), cut=0.06, mat="mk_armor_hull", bucket="plate")
        b.chamfer_box((bx_p, +1.06, 2.25), (2.8, 0.28, 1.05), cut=0.06, mat="mk_armor_hull", bucket="plate")
    b.tube((-7.6, +1.18, 1.05), (+7.6, +1.18, 1.05), 0.14, "mk_steel_frame", segs=10, bucket="smooth")
    b.box((0.0, -0.88, 3.05), (14.6, 0.14, 0.16), "mk_emissive_amber", bucket="raw")
    apply_mil45_tier3("m45_outpost_barricade_16m", b)
    mk_cache["m45_outpost_barricade_16m"] = b.finish(mats)

    # ------------------------------------------------------------------
    # L. TRACK M1 OVERHAUL OF THE 5 `m4_*` MACRO MODULES USED IN `military_v4_5`
    #    (Overrides mk_cache entries cleanly WITHOUT modifying `military_v4_composer.py`!)
    # ------------------------------------------------------------------
    # L1. `m4_hangar_trench_cowl_64m` (was 1,856 tris / 0.31 t/m^2 — huge blank blocks flanking hangar mouth!)
    b = mk.MicroBuilder("m4_hangar_trench_cowl_64m")
    prof = [
        (0.0, 0.0), (18.5, 0.0), (14.5, 18.5), (1.2, 18.5),
        (-2.4, 15.2), (-2.4, 13.4), (0.6, 12.2), (0.6, 3.2), (0.0, 2.4),
    ]
    b.extrude_poly(prof, 64.0, axis="Y", center=(0.0, 0.0, 0.0), mat="mk_armor_hull", bucket="heavy")
    brow_p = [(-3.2, 14.8), (2.2, 18.8), (6.5, 18.8), (1.8, 14.0)]
    b.extrude_poly(brow_p, 64.6, axis="Y", center=(0.0, 0.0, 0.0), mat="mk_gunmetal", bucket="heavy")
    for ry in (-28.0, -21.0, -14.0, -7.0, 0.0, 7.0, 14.0, 21.0, 28.0):
        rib_p = [(-0.8, 0.0), (2.4, 0.0), (2.4, 13.8), (-3.0, 14.8), (-3.0, 13.2), (-0.4, 11.8)]
        b.extrude_poly(rib_p, 1.35, axis="Y", center=(0.0, ry, 0.0), mat="mk_steel_frame", bucket="heavy")
    b.box((-2.25, 0.0, 13.55), (0.24, 62.0, 0.34), "mk_emissive_cyan", bucket="raw")
    b.box((0.12, 0.0, 2.65), (0.22, 62.0, 0.28), "mk_emissive_amber", bucket="raw")
    # Front (-Y = -32m) & Rear (+Y = +32m) massive blank end walls (18.5m x 18.5m)!
    for sy in (-1.0, 1.0):
        gdl.dress_blank_wall_quad(
            b,
            (1.0, sy * 32.0, 0.4), (18.2, sy * 32.0, 0.4),
            (14.2, sy * 32.0, 18.0), (1.4, sy * 32.0, 18.0),
            outward_hint=(0.0, sy, 0.0), pal=_MIL45_PAL,
            add_buttresses=True, add_louvers=True, add_pipes=True,
            add_catwalk=True, add_ladder=(sy < 0), add_hatch=True, add_floods=True,
            bay_width_target=7.5,
        )
    # Outer sloped flank wall (`X = 18.5 -> 14.5, Y = -32..+32, Z = 0..18.5m`)!
    gdl.dress_blank_wall_quad(
        b,
        (18.5, -31.0, 0.4), (18.5, +31.0, 0.4),
        (14.5, +31.0, 18.0), (14.5, -31.0, 18.0),
        outward_hint=(1.0, 0.0, 0.0), pal=_MIL45_PAL,
        add_buttresses=True, add_louvers=True, add_pipes=True,
        add_catwalk=True, add_ladder=True, add_hatch=True, add_floods=True,
        bay_width_target=12.0,
    )
    # Inner trench hangar wall (`X = 0.6`, facing `-X`): pressurized triple fuel/coolant pipes, louvers & catwalk!
    b.push_xform(gdl.wall_frame_from_axis((0.55, 0.0, 7.6), facing="-X"))
    gdl.add_pipe_manifold_run(b, 58.0, vertical=False, center=(0.0, -0.38, -2.6), n_pipes=3, pipe_r=0.26, spacing=0.68, add_valves=True, pal=_MIL45_PAL)
    gdl.add_wall_catwalk_balcony(b, 52.0, depth=1.45, center=(0.0, -0.18, 0.2), rail_h=1.12, pal=_MIL45_PAL)
    for ly_i in (-22.0, -8.0, +8.0, +22.0):
        gdl.add_recessed_louver_bay(b, 5.2, 3.0, center=(ly_i, -0.22, 2.8), depth=0.68, slats=4, pal=_MIL45_PAL)
        gdl.add_wall_floodlight_pod(b, center=(ly_i, -0.35, 4.8), scale=1.15, glow_key="emi_warm", pal=_MIL45_PAL)
    b.pop_xform()
    # Rooftop mechanical radiator & exhaust clusters along Z = 18.5m crown!
    for ry_c in (-18.0, 0.0, +18.0):
        gdl.add_rooftop_mechanical_cluster(b, center=(8.2, ry_c, 18.5), width=9.0, depth=11.0, height=2.4, rot_z_deg=90.0, pal=_MIL45_PAL)
    apply_mil45_tier3("m4_hangar_trench_cowl_64m", b)
    mk_cache["m4_hangar_trench_cowl_64m"] = b.finish(mats)

    # L2. `m4_carrier_deck_32m` (was 1,036 tris — bare slab edges & underside!)
    b = mk.MicroBuilder("m4_carrier_deck_32m")
    b.box((0.0, 0.0, -1.05), (32.0, 32.0, 1.85), "mk_steel_dark", bucket="heavy")
    b.chamfer_box((0.0, 0.0, -0.07), (31.8, 31.8, 0.16), cut=0.22, mat="mk_ceramic_tile", bucket="heavy", axis="Z")
    b.box((0.0, 0.0, 0.012), (31.4, 0.24, 0.020), "mk_steel_dark", bucket="raw")
    for sx in (-13.6, 13.6):
        b.box((sx, 0.0, 0.014), (0.52, 31.6, 0.018), "mk_accent_paint", bucket="raw")
    for cy in (-9.0, 9.0):
        b.box((0.0, cy, 0.014), (0.38, 7.2, 0.018), "mk_armor_hull", bucket="raw")
    for sx in (-14.8, 0.0, 14.8):
        b.box((sx, 0.0, -2.25), (1.45, 32.0, 1.05), "mk_gunmetal", bucket="heavy")
    for sy in (-14.8, 0.0, 14.8):
        b.box((0.0, sy, -2.25), (31.4, 1.25, 0.90), "mk_gunmetal", bucket="heavy")
    # Track M1 Overhaul: Under-deck diagonal steel X-truss bracing, perimeter fascia ribs & fuel/power utility pipes!
    for qx in (-7.4, +7.4):
        for qy in (-7.4, +7.4):
            b.beam((qx - 6.8, qy - 6.8, -2.35), (qx + 6.8, qy + 6.8, -2.35), 0.42, 0.42, "mk_steel_frame", bucket="mech")
            b.beam((qx - 6.8, qy + 6.8, -2.35), (qx + 6.8, qy - 6.8, -2.35), 0.42, 0.42, "mk_steel_frame", bucket="mech")
    for sgn in (-1.0, 1.0):
        b.tube((-15.6, sgn * 8.2, -2.15), (+15.6, sgn * 8.2, -2.15), 0.34, "mk_steel_frame", segs=10, bucket="smooth")
        b.tube((sgn * 8.2, -15.6, -2.15), (sgn * 8.2, +15.6, -2.15), 0.34, "mk_gunmetal", segs=10, bucket="smooth")
        for r_off in (-11.0, -4.0, +4.0, +11.0):
            b.chamfer_box((r_off, sgn * 16.05, -1.0), (0.85, 0.42, 1.85), cut=0.10, mat="mk_gunmetal", bucket="mech")
            b.chamfer_box((sgn * 16.05, r_off, -1.0), (0.42, 0.85, 1.85), cut=0.10, mat="mk_gunmetal", bucket="mech")
            b.flange_joint((r_off, sgn * 8.2, -2.15), (0.0, math.pi * 0.5, 0.0), 0.34, mat="mk_gunmetal", bolt_count=6)
    apply_mil45_tier3("m4_carrier_deck_32m", b)
    mk_cache["m4_carrier_deck_32m"] = b.finish(mats)

    # L3. `m4_carrier_prow_32m` (was 800 tris — bare prow cheeks & underside!)
    b = mk.MicroBuilder("m4_carrier_prow_32m")
    top_poly = [(-16.0, 0.0), (16.0, 0.0), (14.5, -10.0), (10.5, -18.0), (-10.5, -18.0), (-14.5, -10.0)]
    bot_poly = [(-14.6, 0.0), (14.6, 0.0), (12.6, -9.2), (8.6, -15.6), (-8.6, -15.6), (-12.6, -9.2)]
    b.tapered_prism(bot_poly, top_poly, -2.6, -0.08, mat="mk_gunmetal", bucket="heavy")
    b.tapered_prism([(x * 0.97, y * 0.97) for x, y in top_poly], [(x * 0.97, y * 0.97) for x, y in top_poly], -0.08, 0.01, mat="mk_ceramic_tile", bucket="heavy")
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 9.8, -16.2, -0.55), (3.4, 5.2, 1.45), cut=0.45, mat="mk_armor_hull", bucket="heavy")
        b.box((sx * 9.8, -18.85, -0.35), (1.8, 0.14, 0.36), "mk_emissive_amber", bucket="raw")
        # Track M1 Overhaul: Under-prow keel ribs, cheek armor stiffeners, approach beacon bollards & fuel pipes!
        b.beam((sx * 12.2, 0.0, -2.5), (sx * 8.0, -15.2, -2.2), 0.95, 1.15, "mk_steel_frame", bucket="heavy")
        b.chamfer_box((sx * 14.8, -5.2, -0.95), (0.92, 1.25, 1.95), cut=0.14, mat="mk_armor_hull", bucket="mech")
        b.chamfer_box((sx * 12.6, -13.6, -0.95), (0.92, 1.25, 1.95), cut=0.14, mat="mk_armor_hull", bucket="mech")
        b.chamfer_box((sx * 13.8, -4.5, 0.35), (0.82, 1.05, 0.68), cut=0.10, mat="mk_gunmetal", bucket="mech")
        b.tube((sx * 6.5, -0.4, -2.75), (sx * 5.2, -14.8, -2.55), 0.32, "mk_steel_frame", segs=10, bucket="smooth")
    b.box((0.0, -18.12, -0.68), (15.5, 0.24, 0.38), "mk_emissive_cyan", bucket="raw")
    b.box((0.0, -7.8, -2.85), (21.0, 0.95, 0.85), "mk_gunmetal", bucket="heavy")
    for ty in (-3.2, -6.2, -9.2):
        b.box((-3.8, ty, 0.018), (5.2, 0.62, 0.018), "mk_accent_paint", bucket="raw", rot=(0.0, 0.0, math.radians(-26)))
        b.box((+3.8, ty, 0.018), (5.2, 0.62, 0.018), "mk_accent_paint", bucket="raw", rot=(0.0, 0.0, math.radians(+26)))
    apply_mil45_tier3("m4_carrier_prow_32m", b)
    mk_cache["m4_carrier_prow_32m"] = b.finish(mats)

    # L4. `m4_skyvault_bridge_48m` (was 1,620 tris — plain extruded prism!)
    b = mk.MicroBuilder("m4_skyvault_bridge_48m")
    prof_sv = [(-5.4, 0.0), (5.4, 0.0), (6.6, 2.2), (6.6, 8.6), (5.2, 10.8), (-5.2, 10.8), (-6.6, 8.6), (-6.6, 2.2)]
    b.extrude_poly(prof_sv, 48.0, axis="X", center=(0.0, 0.0, 0.0), mat="mk_armor_hull", bucket="heavy")
    b.box((0.0, 0.0, 0.7), (48.4, 9.6, 1.6), "mk_gunmetal", bucket="heavy")
    b.box((0.0, 0.0, 10.1), (48.4, 9.6, 1.5), "mk_gunmetal", bucket="heavy")
    extra_sv = bmesh.new()
    for dz in (3.4, 7.2):
        m4._add_prism_to_bm(extra_sv, [(-22.5, -6.75), (22.5, -6.75), (22.5, 6.75), (-22.5, 6.75)],
                            [(-22.5, -6.75), (22.5, -6.75), (22.5, 6.75), (-22.5, 6.75)], dz - 1.05, dz + 1.05)
    for rx in (-18.0, -12.0, -6.0, 0.0, 6.0, 12.0, 18.0):
        b.extrude_poly([(-6.9, 1.8), (6.9, 1.8), (6.9, 9.0), (5.6, 11.1), (-5.6, 11.1), (-6.9, 9.0)],
                       1.1, axis="X", center=(rx, 0.0, 0.0), mat="mk_steel_frame", bucket="heavy")
    # Track M1 Overhaul: Deep Under-Bridge 3D Warren Belly Truss, Longitudinal Pipe Manifolds & Rooftop Cooling Clusters!
    for sy in (-4.4, +4.4):
        b.box((0.0, sy, -1.85), (46.0, 0.65, 0.65), "mk_gunmetal", bucket="heavy")
        b.tube((-23.0, sy * 0.72, -0.75), (+23.0, sy * 0.72, -0.75), 0.34, "mk_steel_frame", segs=10, bucket="smooth")
        for bi in range(8):
            xa = -22.0 + bi * 5.5
            xb = xa + 5.5
            b.beam((xa, sy, 0.0), (xb, sy, -1.85), 0.28, 0.28, "mk_steel_frame", bucket="mech")
            b.beam((xb, sy, 0.0), (xa, sy, -1.85), 0.28, 0.28, "mk_steel_frame", bucket="mech")
            b.beam((xa, sy, 0.0), (xa, sy, -1.85), 0.32, 0.32, "mk_gunmetal", bucket="mech")
            b.flange_joint((xa + 2.75, sy * 0.72, -0.75), (0.0, math.pi * 0.5, 0.0), 0.34, mat="mk_gunmetal", bolt_count=6)
    for rx_t in (-22.0, -11.0, 0.0, +11.0, +22.0):
        b.beam((rx_t, -4.4, -1.85), (rx_t, +4.4, -1.85), 0.42, 0.42, "mk_gunmetal", bucket="mech")
    for rx_r in (-11.0, +11.0):
        gdl.add_rooftop_mechanical_cluster(b, center=(rx_r, 0.0, 10.9), width=11.0, depth=6.2, height=1.9, pal=_MIL45_PAL)
    b.box((0.0, -6.82, 5.35), (46.0, 0.20, 0.24), "mk_emissive_cyan", bucket="raw")
    apply_mil45_tier3("m4_skyvault_bridge_48m", b)
    mk_cache["m4_skyvault_bridge_48m"] = m4._finish_macro_with_extra_slots(b, mats, [(extra_sv, "m4_visor_glass")])

    # L5. `m4_orbital_railgun_barbette` (was 3,920 tris / 1.36 t/m^2 — smooth truncated pyramid & turret box!)
    b = mk.MicroBuilder("m4_orbital_railgun_barbette")
    rb0 = m4._chamfer_rect_pts(9.2, 9.2, 3.6)
    rb1 = m4._chamfer_rect_pts(7.2, 7.2, 2.8)
    b.tapered_prism(rb0, rb1, 0.0, 5.2, mat="mk_concrete", bucket="heavy")
    b.ring((0.0, 0.0, 5.45), 6.4, 5.2, 0.9, "mk_gunmetal", segs=16, bucket="heavy")
    # Track M1 Overhaul: 8 radial armor buttresses, recessed capacitor cooling louvers, wrap-around gun-deck catwalk,
    # caged access ladder, twin hydraulic recoil cylinders & rear turret targeting radar/cooling manifold!
    for i in range(8):
        ang = i * math.pi / 4.0
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        b.beam((0.0, -9.4, 0.0), (0.0, -7.3, 5.2), 1.25, 1.45, "mk_gunmetal", bucket="heavy")
        b.chamfer_box((0.0, -9.6, 0.8), (1.75, 1.65, 1.6), cut=0.22, mat="mk_steel_frame", bucket="heavy")
        if i % 2 == 1:
            b.push_xform(gdl.wall_frame_from_axis((0.0, -8.3, 2.6), facing="-Y", slope_deg=21.0))
            gdl.add_recessed_louver_bay(b, 3.2, 2.2, center=(0.0, -0.22, 0.0), depth=0.62, slats=4, glow_mat="mk_emissive_cyan", pal=_MIL45_PAL)
            b.pop_xform()
        b.pop_xform()
    # Wrap-around grated gun-deck service catwalk & safety railing at Z = 5.25m + rear caged ladder!
    b.ring((0.0, 0.0, 5.25), 8.2, 6.4, 0.24, "mk_gunmetal", segs=8, bucket="plate", rot=(0.0, 0.0, math.pi / 8.0))
    b.ring((0.0, 0.0, 5.38), 8.0, 6.5, 0.08, "mk_grate", segs=8, bucket="fine", rot=(0.0, 0.0, math.pi / 8.0))
    for i in range(8):
        a0 = i * math.pi / 4.0 + math.pi / 8.0
        a1 = (i + 1) * math.pi / 4.0 + math.pi / 8.0
        p0 = (math.cos(a0) * 7.95, math.sin(a0) * 7.95)
        p1 = (math.cos(a1) * 7.95, math.sin(a1) * 7.95)
        b.tube((p0[0], p0[1], 5.36), (p0[0], p0[1], 6.45), 0.048, "mk_gunmetal", segs=8, bucket="smooth")
        b.tube((p0[0], p0[1], 6.45), (p1[0], p1[1], 6.45), 0.045, "mk_accent_paint", segs=8, bucket="smooth")
    b.push_xform(gdl.wall_frame_from_axis((0.0, +8.4, 2.7), facing="+Y", slope_deg=21.0))
    gdl.add_caged_ladder_run(b, 5.2, center=(0.0, -0.45, 0.0), width=0.58, cage=False, pal=_MIL45_PAL)
    b.pop_xform()
    th0 = m4._chamfer_rect_pts(5.8, 7.6, 2.0)
    th1 = m4._chamfer_rect_pts(4.4, 5.8, 1.5)
    b.tapered_prism(th0, th1, 5.8, 12.2, mat="mk_armor_hull", bucket="heavy")
    # Turret side armor relief ribs, cooling louver vents, rear capacitor rack & rooftop target radar!
    for sx in (-1.0, 1.0):
        b.push_xform(gdl.wall_frame_from_axis((sx * 5.2, 0.6, 9.0), facing="+X" if sx > 0 else "-X", slope_deg=12.0))
        gdl.add_armor_panel_relief_grid(b, 8.8, 4.4, center=(0.0, -0.08, 0.0), cols=2, rows=2, plate_depth=0.26, pilasters=True, pal=_MIL45_PAL)
        gdl.add_recessed_louver_bay(b, 4.2, 2.0, center=(0.0, -0.24, 0.4), depth=0.55, slats=4, pal=_MIL45_PAL)
        b.pop_xform()
        # Heavy hydraulic elevation & recoil stabilizer cylinders flanking the gun breech!
        gdl.add_hydraulic_stabilizer(b, (sx * 3.8, -5.4, 6.2), (sx * 2.6, -8.2, 11.4), barrel_r=0.34, pal=_MIL45_PAL)
    gdl.add_rooftop_mechanical_cluster(b, center=(0.0, 1.8, 12.2), width=6.4, depth=5.2, height=1.6, pal=_MIL45_PAL)
    b.push_xform(Matrix.Translation(Vector((0.0, -1.6, 9.6))) @ Matrix.Rotation(math.radians(34.0), 4, "X"))
    for sx in (-2.05, +2.05):
        b.chamfer_box((sx, -3.5, 0.0), (1.85, 7.8, 2.15), cut=0.32, mat="mk_gunmetal", bucket="heavy")
        b.box((sx, -14.2, +0.62), (1.10, 21.0, 0.56), "mk_armor_hull", bucket="heavy")
        b.box((sx, -14.2, -0.62), (1.10, 21.0, 0.56), "mk_armor_hull", bucket="heavy")
        b.box((sx, -14.0, 0.0), (0.34, 19.6, 0.36), "mk_emissive_cyan", bucket="raw")
        for by in (-8.5, -12.5, -16.5, -20.5, -23.8):
            b.chamfer_box((sx, by, 0.0), (1.52, 0.72, 1.98), cut=0.22, mat="mk_steel_frame", bucket="mech")
        # External barrel cooling manifold conduits along each railgun barrel
        b.tube((sx + (0.78 if sx > 0 else -0.78), -2.5, 0.0), (sx + (0.78 if sx > 0 else -0.78), -22.5, 0.0),
               0.14, "mk_steel_frame", segs=8, bucket="smooth")
    b.pop_xform()
    apply_mil45_tier3("m4_orbital_railgun_barbette", b)
    mk_cache["m4_orbital_railgun_barbette"] = b.finish(mats)

    for m in mk_cache.values():
        m.use_fake_user = True

    # Export the 3 required hero GLBs if export_dir is specified!
    if export_dir:
        os.makedirs(export_dir, exist_ok=True)
        for glb_id in (
            "m45_double_wide_carrier_arm_144m",
            "m45_outpost_command_bunker",
            "m45_garrison_hangar_monolith",
        ):
            mesh = mk_cache[glb_id]
            tmp_obj = bpy.data.objects.new(glb_id, mesh)
            bpy.context.scene.collection.objects.link(tmp_obj)
            out_glb = os.path.join(export_dir, f"{glb_id}.glb")
            export_glb(tmp_obj, out_glb)
            bpy.data.objects.remove(tmp_obj, do_unlink=True)
            print(f"[military_v4_5] Exported {out_glb} ({mk._mesh_tri_count(mesh):,d} tris)", flush=True)

    return mk_cache


# ==============================================================================================
# 4. Shared Environment Builder (High-Res Jagged Snowy Alpine Canyon w/ Scanned Rock PBR!)
# ==============================================================================================
def build_mil45_alpine_environment(
    collection: bpy.types.Collection,
    *,
    mode: str = "citadel",
) -> None:
    """High-res ridged alpine canyon / mountain promontory textured with real `cliff_rock` + snow!"""
    if mode == "citadel":
        nx, ny = 220, 220
        xs = np.linspace(-1100.0, 1100.0, nx)
        ys = np.linspace(-920.0, 1280.0, ny)
        xx, yy = np.meshgrid(xs, ys)
        h = np.zeros_like(xx)
        for freq, amp, ph in (
            (0.0028, 1.00, 0.4), (0.0062, 0.56, 1.7),
            (0.0135, 0.30, 3.1), (0.0290, 0.15, 4.6), (0.0620, 0.07, 6.2),
        ):
            n1 = np.sin(xx * freq + ph) * np.cos(yy * freq * 1.12 - ph * 0.7)
            n2 = np.cos((xx * 0.76 + yy * 0.65) * freq * 1.35 + ph) * np.sin((xx * 0.61 - yy * 0.79) * freq * 0.95)
            h += amp * (np.clip(1.0 - np.abs(n1 * 0.55 + n2 * 0.45), 0.0, 1.0) ** 2.1)
        rear_wall = np.clip((yy - 250.0) / 480.0, 0.0, 1.0) ** 1.35
        flank_wall = np.clip((np.abs(xx) - 270.0) / 460.0, 0.0, 1.0) ** 1.40
        gorge_floor = -74.0 - 24.0 * np.clip((-yy - 40.0) / 280.0, 0.0, 1.0)
        zz = gorge_floor + np.maximum(rear_wall, flank_wall * 0.72) * (175.0 * h + 65.0)
        # Carve clean footprint under Citadel
        clear = np.exp(-((xx / 215.0) ** 4)) * np.exp(-(((yy - 20.0) / 185.0) ** 4))
        zz = zz * (1.0 - 0.85 * clear) + (-72.0) * (0.85 * clear)
        clouds = ((-58.0, 0.94, (0.56, 0.66, 0.78)), (-44.0, 0.46, (0.68, 0.78, 0.88)), (-31.0, 0.24, (0.76, 0.84, 0.92)), (-20.0, 0.12, (0.82, 0.88, 0.94)))
        cloud_size = 1150.0
    elif mode == "outpost":
        nx, ny = 160, 160
        xs = np.linspace(-720.0, 720.0, nx)
        ys = np.linspace(-520.0, 920.0, ny)
        xx, yy = np.meshgrid(xs, ys)
        h = np.zeros_like(xx)
        for freq, amp, ph in ((0.005, 1.0, 0.8), (0.011, 0.52, 2.1), (0.024, 0.28, 3.6), (0.052, 0.14, 5.2)):
            n1 = np.sin(xx * freq + ph) * np.cos(yy * freq * 1.15 - ph * 0.6)
            n2 = np.cos((xx * 0.72 + yy * 0.69) * freq * 1.3 + ph) * np.sin((xx * 0.65 - yy * 0.76) * freq * 0.9)
            h += amp * (np.clip(1.0 - np.abs(n1 * 0.55 + n2 * 0.45), 0.0, 1.0) ** 2.0)
        plat_mask = np.exp(-(((xx + 2.0) / 42.0) ** 4)) * np.exp(-(((yy - 18.0) / 36.0) ** 4))
        rear_peaks = np.clip((yy - 230.0) / 410.0, 0.0, 1.0) ** 1.25
        flank_peaks = np.clip((np.abs(xx) - 210.0) / 350.0, 0.0, 1.0) ** 1.35
        valley_drop = np.clip((-yy - 4.0) / 72.0, 0.0, 1.0)
        zz = -22.0 - 44.0 * valley_drop + np.maximum(rear_peaks, flank_peaks * 0.74) * (162.0 * h + 54.0)
        zz = zz * (1.0 - plat_mask) + (-0.30 + 0.35 * (h - 0.5)) * plat_mask
        clouds = ((-48.0, 0.88, (0.62, 0.72, 0.84)), (-34.0, 0.36, (0.72, 0.80, 0.90)), (-22.0, 0.14, (0.80, 0.86, 0.94)))
        cloud_size = 900.0
    else:  # "garrison" (~180m mid-scale mountain-ridge terrace!)
        nx, ny = 180, 180
        xs = np.linspace(-920.0, 920.0, nx)
        ys = np.linspace(-720.0, 1080.0, ny)
        xx, yy = np.meshgrid(xs, ys)
        h = np.zeros_like(xx)
        for freq, amp, ph in ((0.0038, 1.0, 1.1), (0.0085, 0.54, 2.5), (0.019, 0.28, 4.0), (0.042, 0.14, 5.5)):
            n1 = np.sin(xx * freq + ph) * np.cos(yy * freq * 1.12 - ph * 0.65)
            n2 = np.cos((xx * 0.74 + yy * 0.67) * freq * 1.32 + ph) * np.sin((xx * 0.63 - yy * 0.78) * freq * 0.92)
            h += amp * (np.clip(1.0 - np.abs(n1 * 0.55 + n2 * 0.45), 0.0, 1.0) ** 2.0)
        # Sculpted mountain ridge plateau for the 180m Garrison (X=-88..+88, Y=-24..+74), sharp dropoff to -Y!
        plat_mask = np.exp(-((xx / 92.0) ** 4)) * np.exp(-(((yy - 26.0) / 58.0) ** 4))
        rear_peaks = np.clip((yy - 240.0) / 460.0, 0.0, 1.0) ** 1.32
        flank_peaks = np.clip((np.abs(xx) - 240.0) / 440.0, 0.0, 1.0) ** 1.38
        cliff_drop = np.clip((-yy - 14.0) / 68.0, 0.0, 1.0)
        zz = -28.0 - 48.0 * cliff_drop + np.maximum(rear_peaks, flank_peaks * 0.74) * (160.0 * h + 55.0)
        zz = zz * (1.0 - plat_mask) + (-0.45 + 0.4 * (h - 0.5)) * plat_mask
        # Carve clean precipice directly beneath the cantilevered runway arm (X=-6..+38, Y=-110..-24)!
        runway_gorge = np.exp(-(((xx - 16.0) / 36.0) ** 4)) * np.clip((-yy - 18.0) / 28.0, 0.0, 1.0)
        zz = zz * (1.0 - 0.8 * runway_gorge) + (-66.0) * (0.8 * runway_gorge)
        clouds = ((-54.0, 0.92, (0.58, 0.68, 0.80)), (-38.0, 0.40, (0.70, 0.79, 0.89)), (-25.0, 0.16, (0.78, 0.85, 0.93)))
        cloud_size = 1050.0

    bm = bmesh.new()
    verts = [[bm.verts.new((float(xx[j, i]), float(yy[j, i]), float(zz[j, i]))) for i in range(nx)] for j in range(ny)]
    for j in range(ny - 1):
        for i in range(nx - 1):
            bm.faces.new([verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]])
    tmesh = bpy.data.meshes.new(f"MIL45_Terrain_{mode}")
    bm.to_mesh(tmesh)
    bm.free()
    tmesh.shade_smooth()
    tmesh.materials.append(_make_craggy_alpine_material_v45())
    collection.objects.link(bpy.data.objects.new(f"MIL45_Terrain_{mode}", tmesh))

    for idx, (cz, alpha, rgb) in enumerate(clouds):
        bm_c = bmesh.new()
        bmesh.ops.create_grid(bm_c, x_segments=42, y_segments=42, size=cloud_size)
        for v in bm_c.verts:
            v.co.z = cz + 3.4 * math.sin(v.co.x * 0.014 + idx * 1.1) * math.cos(v.co.y * 0.012 - idx)
        mc = bpy.data.meshes.new(f"MIL45_Cloud_{mode}_{idx}")
        bm_c.to_mesh(mc)
        bm_c.free()
        mc.shade_smooth()
        mc.materials.append(m4._make_cloud_layer_mat(f"MIL45_CloudMat_{mode}_{idx}", rgb=rgb, alpha=alpha))
        collection.objects.link(bpy.data.objects.new(f"MIL45_Cloud_{mode}_{idx}", mc))


# ==============================================================================================
# 5. Carrier Arm Dressing Helpers (Single-Wide & Unified Double-Wide!)
# ==============================================================================================
def _place_single_wide_carrier_arm(
    asm: mk.MicroAssembler,
    center_x: float,
    root_y: float = 28.0,
    *,
    length: float = 144.0,
    z_deck: float = 0.0,
    with_lasers: bool = True,
    pier_ys: tuple[float, ...] = (-96.0, -40.0, 14.0),
) -> None:
    """Places ONE single-wide (22m) cantilevered carrier arm with concentrated `micro_kit` truss & edge detail."""
    mesh_id = "m45_single_wide_carrier_arm_144m" if length > 100.0 else "m45_single_wide_carrier_arm_84m"
    asm.stamp(mesh_id, loc=(center_x, root_y, z_deck))

    y_min = root_y - (length - 22.0)
    y_max = root_y - 4.0
    n_truss = 13 if length > 100.0 else 8
    n_curb = 8 if length > 100.0 else 5

    for side in (-1.0, 1.0):
        ex = center_x + side * 9.8
        curb_x = center_x + side * 10.75
        for ti in range(n_truss):
            ty = y_min + (ti + 0.5) * ((y_max - y_min) / n_truss)
            asm.stamp("mk_warren_truss_4m", loc=(ex, ty, z_deck - 3.65), rot_deg=(0.0, 0.0, 90.0), scale=(2.0, 1.4, 1.65))
            if ti % 3 == 0:
                asm.stamp("mk_gusset_node_cluster", loc=(ex, ty, z_deck - 3.65), scale=1.55)
            if ti % 2 == 1:
                asm.stamp("mk_pipe_bundle_4m", loc=(center_x + side * 8.2, ty, z_deck - 4.70), rot_deg=(0.0, 0.0, 90.0), scale=1.55)
        for ci in range(n_curb):
            cy = y_min + (ci + 0.5) * ((y_max - y_min) / n_curb)
            asm.stamp("mk_deck_curb_edge_4m", loc=(curb_x, cy, z_deck), rot_deg=(0.0, 0.0, 90.0 if side > 0 else -90.0), scale=(3.4 if length > 100.0 else 2.8, 1.2, 1.2))
            if ci % 2 == 0:
                asm.stamp("mk_deck_strobe_bollard", loc=(center_x + side * 9.9, cy, z_deck), scale=1.25)
        flood_ys = (root_y - 32.0, root_y - 76.0, root_y - 114.0) if length > 100.0 else (root_y - 22.0, root_y - 54.0)
        for fy in flood_ys:
            asm.stamp("mk_floodlight_bank__military_heavy", loc=(center_x + side * 10.1, fy, z_deck + 0.45), rot_deg=(0.0, 0.0, -90.0 if side > 0 else 90.0), scale=1.45)
        asm.stamp("mk_holo_sign_housing", loc=(center_x + side * 11.2, root_y - (length - 32.0), z_deck - 1.35), rot_deg=(0.0, 0.0, 90.0 if side > 0 else -90.0), scale=2.1)

    asm.stamp("mk_maglock_deck_pit", loc=(center_x, root_y - length * 0.62, z_deck + 0.03), scale=1.55)

    # Upgraded 64m battered concrete piers with horizontal formwork reveals & diagonal blast braces!
    for py in pier_ys:
        asm.stamp("m45_viaduct_pier_64m", loc=(center_x, py, z_deck - 0.8), scale=(0.82, 0.82, 1.0))
        for ang in (0.0, 90.0, 180.0, 270.0):
            rad = math.radians(ang)
            asm.stamp(
                "mk_diag_blast_brace_4m",
                loc=(center_x + math.sin(rad) * 6.8, py - math.cos(rad) * 6.8, z_deck - 10.6),
                rot_deg=(0.0, 0.0, ang + 180.0),
                scale=2.4,
            )

    if with_lasers:
        ly = root_y - length - 0.2
        for side in (-1.0, 1.0):
            lx = center_x + side * 6.8
            asm.stamp("mk_laser_beacon_arm", loc=(lx, ly + 0.6, z_deck - 0.25), scale=1.5)
            asm.stamp("m4_laser_corridor_96m", loc=(lx, ly, z_deck - 0.15), scale=(1.0, 0.85 if length < 100.0 else 1.0, 1.0))


def _place_double_wide_central_runway(
    asm: mk.MicroAssembler,
    center_x: float = 0.0,
    root_y: float = 28.0,
    *,
    z_deck: float = 0.0,
    pier_ys: tuple[float, ...] = (-92.0, -32.0, 18.0),
) -> None:
    """Places ONE seamless, unified 44m-wide x 144m-long double-wide central carrier runway!

    ZERO middle seam, ZERO doubled inner curbs, ONE unified wide under-deck truss + twin-pier
    portal bents, outer perimeter floodlights/catwalks, and ONE crisp pair of outer lasers!
    """
    asm.stamp("m45_double_wide_carrier_arm_144m", loc=(center_x, root_y, z_deck))

    y_min = root_y - 118.0
    y_max = root_y - 4.0
    # Outer edge under-trusses, pipes, curbs, bollards & armored searchlights ONLY on outer perimeter (X = +-21.6m)!
    for side in (-1.0, 1.0):
        ex = center_x + side * 20.2
        curb_x = center_x + side * 21.45
        for ti in range(14):
            ty = y_min + (ti + 0.5) * ((y_max - y_min) / 14.0)
            asm.stamp("mk_warren_truss_4m", loc=(ex, ty, z_deck - 4.25), rot_deg=(0.0, 0.0, 90.0), scale=(2.1, 1.55, 1.85))
            if ti % 3 == 0:
                asm.stamp("mk_gusset_node_cluster", loc=(ex, ty, z_deck - 4.25), scale=1.7)
            if ti % 2 == 1:
                asm.stamp("mk_pipe_bundle_4m", loc=(center_x + side * 18.2, ty, z_deck - 5.35), rot_deg=(0.0, 0.0, 90.0), scale=1.75)
        for ci in range(8):
            cy = y_min + (ci + 0.5) * ((y_max - y_min) / 8.0)
            asm.stamp("mk_deck_curb_edge_4m", loc=(curb_x, cy, z_deck), rot_deg=(0.0, 0.0, 90.0 if side > 0 else -90.0), scale=(3.5, 1.3, 1.3))
            if ci % 2 == 0:
                asm.stamp("mk_deck_strobe_bollard", loc=(center_x + side * 20.4, cy, z_deck), scale=1.4)
        for fy in (root_y - 24.0, root_y - 58.0, root_y - 92.0, root_y - 116.0):
            asm.stamp("mk_floodlight_bank__military_heavy", loc=(center_x + side * 20.6, fy, z_deck + 0.45), rot_deg=(0.0, 0.0, -90.0 if side > 0 else 90.0), scale=1.70)
        asm.stamp("mk_holo_sign_housing", loc=(center_x + side * 22.3, root_y - 104.0, z_deck - 1.55), rot_deg=(0.0, 0.0, 90.0 if side > 0 else -90.0), scale=2.5)

    # Twin lane mag-lock docking pits cleanly aligned inside the twin lanes of the unified deck!
    asm.stamp("mk_maglock_deck_pit", loc=(center_x - 10.2, root_y - 62.0, z_deck + 0.03), scale=1.70)
    asm.stamp("mk_maglock_deck_pit", loc=(center_x + 10.2, root_y - 92.0, z_deck + 0.03), scale=1.70)

    # Twin heavy battered concrete piers joined by a monumental transverse portal cross-beam tie (ONE unified bent!)
    for py in pier_ys:
        for px in (-13.5, +13.5):
            asm.stamp("m45_viaduct_pier_64m", loc=(center_x + px, py, z_deck - 1.2), scale=(0.90, 0.90, 1.0))
            for ang in (0.0, 90.0, 180.0, 270.0):
                rad = math.radians(ang)
                asm.stamp(
                    "mk_diag_blast_brace_4m",
                    loc=(center_x + px + math.sin(rad) * 7.4, py - math.cos(rad) * 7.4, z_deck - 11.2),
                    rot_deg=(0.0, 0.0, ang + 180.0),
                    scale=2.5,
                )
        asm.stamp("m45_pier_bent_tie_32m", loc=(center_x, py, z_deck))

    # ONE single crisp pair of outer red/cyan laser approach rails framing the unified 44m prow!
    ly = root_y - 144.4
    for side in (-1.0, 1.0):
        lx = center_x + side * 14.8
        asm.stamp("mk_laser_beacon_arm", loc=(lx, ly + 0.7, z_deck - 0.25), scale=1.75)
        asm.stamp("m4_laser_corridor_96m", loc=(lx, ly, z_deck - 0.15))
        # Also extend subtle deck-edge laser rail along outer flank toward hangar mouth
        asm.stamp("m4_laser_corridor_96m", loc=(center_x + side * 20.6, root_y - 18.0, z_deck - 0.05), scale=(0.8, 0.95, 0.8))


# ==============================================================================================
# 6. SCENE 1 & 2: Grand 550m Sherman Fleet Super-Citadel v4.5 (`compose_sherman_citadel_v45`)
# ==============================================================================================
def compose_sherman_citadel_v45(
    scene: bpy.types.Scene,
    mk_cache: dict[str, bpy.types.Mesh],
    mats: dict[str, bpy.types.Material],
    wyverns: m4.WyvernFleetCache,
    include_environment: bool = True,
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    """Grand 550m Sherman Fleet Citadel v4.5:
      - ONE unified 44m-wide central carrier runway (`m45_double_wide_carrier_arm_144m`)
      - TWO adapted 22m-wide flanking wing carrier arms (`m45_single_wide_carrier_arm_144m`)
      - 100% world-aligned dual-scale concrete/armor PBR + 3D architectural relief across ALL slabs
      - `military_heavy` ERA panels, Gunner Decks, Searchlights & Phased-ECM dishes
      - 5 real sculpted 171k-tri Wyvern V4.5s on deployed landing gear!
    """
    col = bpy.data.collections.new("ShermanCitadelV45")
    scene.collection.children.link(col)
    asm = mk.MicroAssembler(mk_cache, collection=col, mat_overrides=mats)

    # A. UNIFIED DOUBLE-WIDE CENTRAL RUNWAY (44m) + TWO SINGLE-WIDE WING ARMS (22m)!
    _place_double_wide_central_runway(asm, center_x=0.0, root_y=28.0, z_deck=0.0, pier_ys=(-92.0, -32.0, 18.0))
    _place_single_wide_carrier_arm(asm, center_x=-96.0, root_y=28.0, length=144.0, z_deck=0.0, with_lasers=True, pier_ys=(-96.0, -40.0, 14.0))
    _place_single_wide_carrier_arm(asm, center_x=+96.0, root_y=28.0, length=144.0, z_deck=0.0, with_lasers=True, pier_ys=(-96.0, -40.0, 14.0))

    # Broad apron causeways & outer flank heavy landing bastions
    for sx in (-1.0, 1.0):
        for cx in (46.0, 78.0, 110.0, 142.0, 172.0):
            asm.stamp("m4_carrier_deck_32m", loc=(sx * cx, 24.0, 0.0))
            asm.stamp("m4_carrier_deck_32m", loc=(sx * cx, 54.0, 0.0))
        asm.stamp("m4_carrier_deck_32m", loc=(sx * 168.0, -8.0, 0.0))
        asm.stamp("m4_carrier_prow_32m", loc=(sx * 168.0, -24.0, 0.0))
        asm.stamp("m45_viaduct_pier_64m", loc=(sx * 168.0, -8.0, -0.6))
        asm.stamp("m45_viaduct_pier_64m", loc=(sx * 168.0, 48.0, -0.6))
        asm.stamp("m45_viaduct_pier_64m", loc=(sx * 54.0, 22.0, -0.6), scale=(0.85, 0.85, 1.0))
        asm.stamp("mk_maglock_deck_pit", loc=(sx * 168.0, -8.0, 0.03), scale=2.2)
        for tx in (sx * 44.0, sx * 64.0, sx * 136.0):
            asm.stamp("mk_warren_truss_4m", loc=(tx, 8.0, -3.45), scale=(4.2, 1.5, 1.7))
        for rx in (32.0, 64.0, 96.0, 128.0, 160.0):
            asm.stamp("m4_carrier_deck_32m", loc=(sx * rx, 82.0, 0.0))
    asm.stamp("m4_carrier_deck_32m", loc=(0.0, 82.0, 0.0))

    # B. UPGRADED 320m BASTION + 220m UPPER PLINTH + 46m ILLUMINATED HANGAR TRENCH!
    asm.stamp("m45_grand_bastion_monolith_320m", loc=(0.0, 72.0, 0.0))
    asm.stamp("m45_grand_upper_citadel_220m", loc=(0.0, 134.0, 32.0))

    # Concentrated `micro_kit` + `military_heavy` relief clusters bolted flush onto the Bastion front flanks!
    for sx in (-1.0, 1.0):
        ang_w = math.degrees(math.atan2(28.0, 145.0)) * sx
        for t in (0.18, 0.36, 0.54, 0.72):
            bx_m = sx * (24.1 + t * 135.0)
            by_m = 72.0 - 26.2 + t * 26.6
            bx_l = sx * (24.5 + t * 131.5)
            by_l = 72.0 - 24.4 + t * 26.0
            bx_f = sx * (23.0 + t * 145.0)
            by_f = 72.0 - 32.6 + t * 28.0
            asm.stamp("mk_hvac_louver_bay_4m", loc=(bx_m, by_m, 14.5), rot_deg=(0.0, 0.0, ang_w), scale=2.2)
            asm.stamp("mk_maint_balcony_4m__military_heavy", loc=(bx_l, by_l, 20.4), rot_deg=(0.0, 0.0, ang_w), scale=1.7)
            asm.stamp("mk_floodlight_bank__military_heavy", loc=(bx_f, by_f, 0.4), rot_deg=(0.0, 0.0, ang_w), scale=1.8)
        # ERA reactive-armor wall batteries along the bastion upper parapet lip!
        for t in (0.28, 0.48, 0.68):
            bx = sx * (26.0 + t * 120.0)
            by = 72.0 - 18.2 + t * 26.0
            asm.stamp("mk_armor_panel_4m__military_heavy", loc=(bx, by, 32.6), rot_deg=(0.0, 0.0, ang_w), scale=2.0)

    # Hangar-Trench cowls & overhead Warren-truss bridge cranes!
    asm.stamp("m4_hangar_trench_cowl_64m", loc=(-23.0, 46.0, 0.0), rot_deg=(0.0, 0.0, 180.0))
    asm.stamp("m4_hangar_trench_cowl_64m", loc=(+23.0, 46.0, 0.0), rot_deg=(0.0, 0.0, 0.0))
    for ty in (18.0, 34.0, 50.0, 66.0):
        for tx in (-16.0, -8.0, 0.0, 8.0, 16.0):
            asm.stamp("mk_warren_truss_4m", loc=(tx, ty, 18.2), scale=(2.0, 1.8, 2.0))
        asm.stamp("mk_gusset_node_cluster", loc=(-22.0, ty, 18.2), scale=2.0)
        asm.stamp("mk_gusset_node_cluster", loc=(+22.0, ty, 18.2), scale=2.0)
        if ty in (26.0, 50.0):
            asm.stamp("mk_gantry_trolley_hoist", loc=(0.0, ty, 16.8), scale=2.15)
    asm.stamp("mk_gantry_trolley_hoist", loc=(-8.5, 28.0, 16.8), scale=2.0)
    asm.stamp("mk_holo_sign_housing", loc=(0.0, 15.2, 18.2), scale=4.0)
    for sx in (-1.0, 1.0):
        for ty in (20.0, 36.0, 52.0, 68.0):
            asm.stamp("mk_hvac_louver_bay_4m", loc=(sx * 22.8, ty, 4.4), rot_deg=(0.0, 0.0, -90.0 * sx), scale=2.0)
            asm.stamp("mk_pipe_bundle_4m", loc=(sx * 22.6, ty, 11.2), rot_deg=(0.0, 0.0, 90.0), scale=2.2)
            asm.stamp("mk_floodlight_bank__military_heavy", loc=(sx * 22.4, ty, 15.4), rot_deg=(0.0, 0.0, -90.0 * sx), scale=1.9)

    # 4 Upgraded Angled Squadron Hangar Bays!
    for sx in (-1.0, 1.0):
        asm.stamp("m45_squadron_hangar_34m", loc=(sx * 64.0, 38.0, 0.0), rot_deg=(0.0, 0.0, -sx * 12.0))
        asm.stamp("m45_squadron_hangar_34m", loc=(sx * 122.0, 54.0, 0.0), rot_deg=(0.0, 0.0, -sx * 22.0))

    # C. TWIN 56m + FLAGSHIP 68m UPGRADED COMMAND MONOLITHS + SKYVAULT BRIDGE!
    asm.stamp("m45_command_monolith_56m", loc=(-38.0, 108.0, 32.0))
    asm.stamp("m45_command_monolith_56m", loc=(+38.0, 108.0, 32.0))
    asm.stamp("m4_skyvault_bridge_48m", loc=(0.0, 108.0, 68.0), scale=(1.22, 1.05, 1.05))
    for tx in (-18.0, -9.0, 0.0, 9.0, 18.0):
        asm.stamp("mk_warren_truss_4m", loc=(tx, 104.5, 66.8), scale=(2.2, 1.6, 1.8))
    asm.stamp("m45_command_monolith_56m", loc=(0.0, 152.0, 56.0), scale=1.22)

    for mx, my, mz in ((-38.0, 108.0, 88.0), (+38.0, 108.0, 88.0), (0.0, 152.0, 124.3)):
        asm.stamp("mk_phased_radar_panel", loc=(mx - 4.4, my - 3.0, mz), rot_deg=(0.0, 0.0, 18.0), scale=2.4)
        asm.stamp("mk_comms_dish_assembly__military_heavy", loc=(mx + 4.6, my - 2.6, mz), rot_deg=(0.0, 0.0, -24.0), scale=2.3)
        asm.stamp("mk_sensor_mast_tall", loc=(mx, my + 2.6, mz), scale=2.8)
        asm.stamp("mk_sensor_mast_tall", loc=(mx - 5.8, my + 3.4, mz), scale=2.0)

    # D. 6 ORBITAL RAILGUN BARBETTES, CRYO FUEL FARMS & 4 SLENDER SKYBEAMS!
    for rx, ry, rz, ryaw in (
        (-162.0,  38.0,  0.0,  22.0), (+162.0,  38.0,  0.0, -22.0),
        (-118.0, 104.0, 32.0,  14.0), (+118.0, 104.0, 32.0, -14.0),
        ( -76.0, 146.0, 56.0,   8.0), ( +76.0, 146.0, 56.0,  -8.0),
    ):
        asm.stamp("m4_orbital_railgun_barbette", loc=(rx, ry, rz), rot_deg=(0.0, 0.0, ryaw))
        asm.stamp("mk_radiator_fin_bank", loc=(rx - 10.6, ry - 4.0, rz), scale=2.0)

    for fx, fy, fz in (
        (-144.0, 12.0, 0.0), (-144.0, 22.0, 0.0),
        (+144.0, 12.0, 0.0), (+144.0, 22.0, 0.0),
        (-86.0, 106.0, 32.0), (+86.0, 106.0, 32.0),
    ):
        asm.stamp("mk_cryo_sphere_cluster", loc=(fx, fy, fz), scale=2.9)
        asm.stamp("mk_pipe_bundle_4m", loc=(fx, fy - 6.2, fz + 2.3), scale=2.2)

    for sx, sy, sz in ((-170.0, -18.0, 0.0), (+170.0, -18.0, 0.0), (-118.0, 122.0, 32.0), (+118.0, 122.0, 32.0)):
        asm.stamp("m4_skybeam_monolith", loc=(sx, sy, sz))

    # E. 5 REAL SCULPTED 171K-TRI WYVERN V4.5 GUNSHIPS ON DEPLOYED LANDING GEAR!
    #    Two Wyverns parked cleanly in twin-lane scramble formation on the unified 44m central runway!
    w_tris = 0
    w_tris += wyverns.place(col, (-96.0, -64.0, 0.02), yaw_deg=0.0, scale=1.0, tag="Wyvern_WestWingArm")
    w_tris += wyverns.place(col, (+96.0, -60.0, 0.02), yaw_deg=-6.0, scale=1.0, tag="Wyvern_EastWingArm")
    w_tris += wyverns.place(col, (-10.2, -34.0, 0.02), yaw_deg=+4.0, scale=1.0, tag="Wyvern_CentralPortLane")
    w_tris += wyverns.place(col, (+10.2, -64.0, 0.02), yaw_deg=-5.0, scale=1.0, tag="Wyvern_CentralStbdLane")
    w_tris += wyverns.place(col, (  0.0,  34.0, 0.02), yaw_deg=0.0, scale=1.0, tag="Wyvern_TrenchDocked")

    if include_environment:
        build_mil45_alpine_environment(col, mode="citadel")

    st = asm.stats()
    st["wyvern_ships"] = 5
    st["wyvern_tris_total"] = w_tris
    return col, st


# ==============================================================================================
# 7. SCENE 3: Upgraded Hand-Crafted ~65m Frontier Recon Outpost (`compose_frontier_forward_outpost_v45`)
# ==============================================================================================
def compose_frontier_forward_outpost_v45(
    scene: bpy.types.Scene,
    mk_cache: dict[str, bpy.types.Mesh],
    mats: dict[str, bpy.types.Material],
    wyverns: m4.WyvernFleetCache,
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    """Upgraded ~65m Frontier Recon Outpost:
      - Purpose-sculpted Overhanging Armored Recon Command Bunker (`m45_outpost_command_bunker`)
      - Directly dressed with `military_heavy` ERA wall panels, Blast-Lock Portal, Pillbox Visor,
        Armored Gunner Deck, Armored Searchlights, and Armored Phased-ECM Dish!
      - Richly textured rock-anchored concrete retaining plinth with 3D buttresses & formwork grooves!
      - Bolted cryo-fuel & coolant manifold yard physically piped into the bunker!
      - Cantilevered 28m truss landing pad + real sculpted Wyvern V4.5 on deployed gear!
    """
    col = bpy.data.collections.new("FrontierForwardOutpostV45")
    scene.collection.children.link(col)
    asm = mk.MicroAssembler(mk_cache, collection=col, mat_overrides=mats)

    build_mil45_alpine_environment(col, mode="outpost")

    # 1. RICHLY TEXTURED ROCK-ANCHORED CONCRETE RETAINING PLINTH WITH 3D BUTTRESS RIBS & FORMWORK!
    mb_p = mk.MicroBuilder("OutpostRetainingPlinthV45")
    pb_bot = m4._chamfer_rect_pts(32.5, 24.5, 8.2)
    pb_top = m4._chamfer_rect_pts(28.0, 20.5, 6.8)
    # 3 concrete formwork lift courses plunging 16m solidly into the alpine rock!
    def _lp(pa, pb, t):
        return [(a[0] + (b_pt[0] - a[0]) * t, a[1] + (b_pt[1] - a[1]) * t) for a, b_pt in zip(pa, pb)]
    for za, zb in ((-16.0, -10.5), (-10.1, -4.8), (-4.4, 0.12)):
        t0, t1 = (za + 16.0) / 16.12, (zb + 16.0) / 16.12
        mb_p.tapered_prism(_lp(pb_bot, pb_top, t0), _lp(pb_bot, pb_top, t1), za, zb, mat="mk_concrete", bucket="heavy")
    for zc in (-10.5, -4.8):
        tc = (zc + 16.0) / 16.12
        pc = [(x * 0.988, y * 0.988) for x, y in _lp(pb_bot, pb_top, tc)]
        mb_p.tapered_prism(pc, pc, zc - 0.08, zc + 0.45, mat="mk_steel_dark", bucket="heavy")
    # Dark wet-slate top apron slab + heavy gunmetal perimeter coping collar!
    mb_p.tapered_prism(pb_top, [(x * 1.012, y * 1.012) for x, y in pb_top], -0.45, 0.16, mat="mk_gunmetal", bucket="heavy")
    mb_p.tapered_prism([(x * 0.96, y * 0.96) for x, y in pb_top], [(x * 0.96, y * 0.96) for x, y in pb_top], 0.10, 0.20, mat="mk_ceramic_tile", bucket="heavy")
    # 10 battered vertical concrete/steel retaining buttress ribs anchoring the plinth into the slope!
    for rx in (-18.0, -6.0, +6.0, +18.0):
        mb_p.beam((rx, -23.8, -15.5), (rx, -20.4, 0.15), 1.85, 2.25, "mk_gunmetal", bucket="heavy")
    for ry in (-10.0, 0.0, +10.0):
        mb_p.beam((-31.6, ry, -15.5), (-27.8, ry, 0.15), 1.85, 2.25, "mk_gunmetal", bucket="heavy")
        mb_p.beam((+31.6, ry, -15.5), (+27.8, ry, 0.15), 1.85, 2.25, "mk_gunmetal", bucket="heavy")
    # Recessed storm drainage louvers along the front retaining wall
    _add_recessed_intake_louver_panel(mb_p, (0.0, -21.2, -3.2), width=6.4, height=2.2, depth=1.6, slats=3)
    _add_recessed_intake_louver_panel(mb_p, (+12.0, -21.2, -3.2), width=5.6, height=2.2, depth=1.6, slats=3)
    plinth_obj = bpy.data.objects.new("OutpostRetainingPlinthV45", mb_p.finish(mats))
    plinth_obj.location = Vector((2.0, 14.0, 0.0))
    col.objects.link(plinth_obj)

    # 2. CANTILEVERED 28m TRUSS LANDING PAD (with octagonal reticle & ZERO helicopter H!)
    asm.stamp("m4_outpost_pad_28m", loc=(-14.0, -8.0, 0.15))
    for tx in (-22.0, -14.0, -6.0):
        asm.stamp("mk_warren_truss_4m", loc=(tx, -21.2, -2.05), scale=(1.5, 1.25, 1.35))
        asm.stamp("mk_deck_curb_edge_4m", loc=(tx, -21.7, 0.15), scale=(1.5, 1.1, 1.1))
        asm.stamp("mk_diag_blast_brace_4m", loc=(tx, -17.0, -7.8), rot_deg=(0.0, 0.0, 180.0), scale=1.9)
    for ty in (-16.0, -8.0, 0.0):
        asm.stamp("mk_warren_truss_4m", loc=(-27.2, ty, -2.05), rot_deg=(0.0, 0.0, 90.0), scale=(1.5, 1.25, 1.35))
        asm.stamp("mk_deck_curb_edge_4m", loc=(-27.7, ty, 0.15), rot_deg=(0.0, 0.0, -90.0), scale=(1.5, 1.1, 1.1))
    asm.stamp("mk_maglock_deck_pit", loc=(-14.0, -8.0, 0.18), scale=1.45)
    for bx, by in ((-25.5, -19.5), (-2.5, -19.5), (-25.5, 3.5), (-2.5, 3.5)):
        asm.stamp("mk_deck_strobe_bollard", loc=(bx, by, 0.15), scale=1.15)
    for lx in (-22.0, -6.0):
        asm.stamp("mk_laser_beacon_arm", loc=(lx, -22.2, -0.35), scale=1.35)
        asm.stamp("m4_laser_corridor_96m", loc=(lx, -22.4, -0.30), scale=(0.8, 0.45, 0.8))
    asm.stamp("mk_holo_sign_housing", loc=(-14.0, -22.2, -1.0), scale=1.65)
    asm.stamp("mk_floodlight_bank__military_heavy", loc=(-2.2, 2.8, 0.35), rot_deg=(0.0, 0.0, 38.0), scale=1.35)
    asm.stamp("mk_floodlight_bank__military_heavy", loc=(-25.2, 2.8, 0.35), rot_deg=(0.0, 0.0, -38.0), scale=1.35)

    # 3. PURPOSE-SCULPTED OVERHANGING ARMORED RECON COMMAND BUNKER + `military_heavy` VARIANTS!
    b_loc = Vector((8.0, 16.0, 0.15))
    b_yaw = -12.0
    b_rot = Matrix.Rotation(math.radians(b_yaw), 4, "Z")

    def _bpos(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        w = b_loc + (b_rot @ Vector((lx, ly, lz)))
        return (w.x, w.y, w.z)

    asm.stamp("m45_outpost_command_bunker", loc=tuple(b_loc), rot_deg=(0.0, 0.0, b_yaw))

    # Ground-floor Heavy Hydraulic Blast-Lock Portal at main entrance (-Y = -8.4m)!
    asm.stamp("mk_int_bulkhead_frame__military_heavy", loc=_bpos(0.0, -8.35, 0.02), rot_deg=(0.0, 0.0, b_yaw), scale=1.15)
    asm.stamp("mk_holo_sign_housing", loc=_bpos(0.0, -9.85, 4.90), rot_deg=(0.0, 0.0, b_yaw), scale=1.35)

    # `military_heavy` ERA Reactive-Armor Wall Panels bolted onto the bunker's lower west & east flanks!
    asm.stamp("mk_armor_panel_4m__military_heavy", loc=_bpos(-11.0, -3.2, 0.05), rot_deg=(0.0, 0.0, b_yaw - 90.0), scale=1.12)
    asm.stamp("mk_armor_panel_4m__military_heavy", loc=_bpos(-11.0, +2.6, 0.05), rot_deg=(0.0, 0.0, b_yaw - 90.0), scale=1.12)
    asm.stamp("mk_armor_panel_4m__military_heavy", loc=_bpos(+11.0, -3.2, 0.05), rot_deg=(0.0, 0.0, b_yaw + 90.0), scale=1.12)
    # `military_heavy` Armored Pillbox Visor & Armored Gunner Deck overlooking the landing pad!
    asm.stamp("mk_ballistic_window_4m__military_heavy", loc=_bpos(-11.6, -1.2, 5.75), rot_deg=(0.0, 0.0, b_yaw - 90.0), scale=1.08)
    asm.stamp("mk_maint_balcony_4m__military_heavy", loc=_bpos(-11.3, -1.2, 4.45), rot_deg=(0.0, 0.0, b_yaw - 90.0), scale=1.12)
    asm.stamp("mk_maint_balcony_4m__military_heavy", loc=_bpos(+11.3, -1.2, 4.45), rot_deg=(0.0, 0.0, b_yaw + 90.0), scale=1.12)
    # Exterior access stairs climbing cleanly to the west armored gunner deck!
    asm.stamp("mk_stair_flight_4m", loc=_bpos(-9.8, -8.0, 0.02), rot_deg=(0.0, 0.0, b_yaw), scale=(1.05, 1.08, 1.15))
    asm.stamp("mk_catwalk_grate_4m", loc=_bpos(-6.8, -8.8, 4.40), rot_deg=(0.0, 0.0, b_yaw))
    asm.stamp("mk_safety_rail_4m", loc=_bpos(-6.8, -9.45, 4.40), rot_deg=(0.0, 0.0, b_yaw))

    # Rooftop Recon Comms, ECM & Searchlight Suite (`military_heavy` Phased-ECM + Armored Searchlights!)
    asm.stamp("mk_comms_dish_assembly__military_heavy", loc=_bpos(+3.6, +1.6, 10.50), rot_deg=(0.0, 0.0, b_yaw - 22.0), scale=1.50)
    asm.stamp("mk_phased_radar_panel", loc=_bpos(-3.8, +1.2, 10.50), rot_deg=(0.0, 0.0, b_yaw + 18.0), scale=1.40)
    asm.stamp("mk_sensor_mast_tall", loc=_bpos(+0.4, +4.4, 10.50), scale=2.25)
    asm.stamp("mk_sensor_mast_tall", loc=_bpos(+6.4, +4.6, 9.45), scale=1.55)
    asm.stamp("mk_floodlight_bank__military_heavy", loc=_bpos(-5.6, -7.2, 9.40), rot_deg=(0.0, 0.0, b_yaw + 16.0), scale=1.35)
    asm.stamp("mk_floodlight_bank__military_heavy", loc=_bpos(+5.6, -7.2, 9.40), rot_deg=(0.0, 0.0, b_yaw - 16.0), scale=1.35)

    # 4. UPGRADED TEXTURED CONCRETE PERIMETER BARRICADES + COMPACT RAILGUN TURRET!
    asm.stamp("m45_outpost_barricade_16m", loc=(12.0, -5.0, 0.15), rot_deg=(0.0, 0.0, -18.0))
    asm.stamp("m45_outpost_barricade_16m", loc=(25.5, 4.0, 0.15), rot_deg=(0.0, 0.0, -56.0))
    asm.stamp("m45_outpost_barricade_16m", loc=(-26.0, 14.0, 0.15), rot_deg=(0.0, 0.0, 62.0))
    for cx, cy in ((3.8, -7.2), (20.4, -2.5), (29.2, 11.2)):
        asm.stamp("mk_corner_bumper_4m", loc=(cx, cy, 0.15), scale=0.95)
        asm.stamp("mk_deck_strobe_bollard", loc=(cx, cy - 1.2, 0.15))
    asm.stamp("m4_orbital_railgun_barbette", loc=(23.0, 16.5, 0.15), rot_deg=(0.0, 0.0, -26.0), scale=0.48)

    # 5. BOLTED CRYO-FUEL & COOLANT MANIFOLD YARD PHYSICALLY PIPED INTO BUNKER WEST WALL!
    asm.stamp("mk_cryo_sphere_cluster", loc=(-13.2, 15.5, 0.15), rot_deg=(0.0, 0.0, 12.0), scale=1.40)
    asm.stamp("mk_cryo_sphere_cluster", loc=(-13.2, 21.5, 0.15), rot_deg=(0.0, 0.0, 12.0), scale=1.40)
    asm.stamp("mk_radiator_fin_bank", loc=(-5.8, 22.8, 0.15), rot_deg=(0.0, 0.0, 0.0), scale=1.30)
    asm.stamp("mk_pipe_bundle_4m", loc=(-9.4, 13.8, 1.05), rot_deg=(0.0, 0.0, 8.0), scale=1.35)
    asm.stamp("mk_pipe_bundle_4m", loc=(-5.6, 14.4, 1.05), rot_deg=(0.0, 0.0, 8.0), scale=1.35)
    asm.stamp("mk_pipe_elbow_manifold", loc=(-4.0, 14.6, 1.05), scale=1.30)
    asm.stamp("mk_switchgear_box", loc=(-4.4, 11.0, 0.15), rot_deg=(0.0, 0.0, -12.0), scale=1.20)
    asm.stamp("mk_turbine_exhaust_unit", loc=(-18.2, 18.0, 1.45), rot_deg=(0.0, 0.0, 90.0), scale=1.25)

    # 6. REAL SCULPTED 171K-TRI WYVERN V4.5 ON DEPLOYED LANDING GEAR!
    w_tris = wyverns.place(col, (-14.2, -7.8, 0.18), yaw_deg=-128.0, scale=1.0, tag="Wyvern_ForwardOutpostV45")

    st = asm.stats()
    st["wyvern_tris"] = w_tris
    return col, st


# ==============================================================================================
# 8. SCENE 4: NEW Mid-Scale (~180m) Mountain-Ridge Tactical Garrison Airbase (`compose_midscale_garrison_v45`)
#    Completes the 3-Tier Military Scale Hierarchy: 65m Outpost -> 180m Garrison -> 550m Citadel!
# ==============================================================================================
def compose_midscale_garrison_v45(
    scene: bpy.types.Scene,
    mk_cache: dict[str, bpy.types.Mesh],
    mats: dict[str, bpy.types.Material],
    wyverns: m4.WyvernFleetCache,
) -> tuple[bpy.types.Collection, dict[str, Any]]:
    """Hand-crafted ~180m Mountain-Ridge Tactical Garrison Forward Airbase:
      - Unified double-deck armored barracks/hangar monolith (`m45_garrison_hangar_monolith`)
      - ONE adapted single-wide cantilevered carrier deck (`22m x 84m`) aligned to enclosed hangar
      - 2 real sculpted Wyvern V4.5s on deployed gear (1 on carrier deck, 1 emerging from hangar!)
      - Compact single 32m Tactical Control Tower (`m45_garrison_control_tower_32m`)
      - Dual heavy railgun emplacements + cryo-fuel depot + `military_heavy` ERA & Gunner Decks
      - Textured battered rock-retaining concrete perimeter bastion wall anchored deep into the ridge!
    """
    col = bpy.data.collections.new("MidscaleGarrisonAirbaseV45")
    scene.collection.children.link(col)
    asm = mk.MicroAssembler(mk_cache, collection=col, mat_overrides=mats)

    build_mil45_alpine_environment(col, mode="garrison")

    # 1. TEXTURED BATTERED ROCK-RETAINING CONCRETE PERIMETER BASTION & TERRACED APRON (~168m x 104m!)
    mb_w = mk.MicroBuilder("GarrisonRetainingBastionV45")
    gw0 = m4._chamfer_rect_pts(84.0, 52.0, 18.0)
    gw1 = m4._chamfer_rect_pts(76.0, 46.0, 16.0)
    def _lg(pa, pb, t):
        return [(a[0] + (b_pt[0] - a[0]) * t, a[1] + (b_pt[1] - a[1]) * t) for a, b_pt in zip(pa, pb)]
    # 4 concrete formwork lift courses plunging 24m solidly into the mountain cliff!
    for za, zb in ((-24.0, -18.0), (-17.6, -11.8), (-11.4, -5.8), (-5.4, 0.10)):
        t0, t1 = (za + 24.0) / 24.10, (zb + 24.0) / 24.10
        mb_w.tapered_prism(_lg(gw0, gw1, t0), _lg(gw0, gw1, t1), za, zb, mat="mk_concrete", bucket="heavy")
    for zc in (-18.0, -11.8, -5.8):
        tc = (zc + 24.0) / 24.10
        pc = [(x * 0.992, y * 0.992) for x, y in _lg(gw0, gw1, tc)]
        mb_w.tapered_prism(pc, pc, zc - 0.10, zc + 0.50, mat="mk_steel_dark", bucket="heavy")
    # Armored gunmetal coping collar + wide wet-slate tarmac apron deck!
    mb_w.tapered_prism(gw1, [(x * 1.010, y * 1.010) for x, y in gw1], -0.65, 0.14, mat="mk_gunmetal", bucket="heavy")
    mb_w.tapered_prism([(x * 0.96, y * 0.96) for x, y in gw1], [(x * 0.96, y * 0.96) for x, y in gw1], 0.08, 0.18, mat="mk_ceramic_tile", bucket="heavy")

    # Heavy battered vertical retaining concrete/steel buttress ribs along front & flank perimeter walls!
    for rx in (-54.0, -36.0, -18.0, 0.0, +42.0, +58.0):
        mb_w.beam((rx, -52.5, -23.5), (rx, -46.2, 0.14), 2.8, 3.2, "mk_gunmetal", bucket="heavy")
    for ry in (-24.0, -6.0, +12.0, +30.0):
        mb_w.beam((-84.5, ry, -23.5), (-76.2, ry, 0.14), 2.8, 3.2, "mk_gunmetal", bucket="heavy")
        mb_w.beam((+84.5, ry, -23.5), (+76.2, ry, 0.14), 2.8, 3.2, "mk_gunmetal", bucket="heavy")
    # Recessed dark drainage & ventilation louver chambers along the retaining cliff face!
    for lx in (-45.0, -27.0, -9.0, +50.0):
        _add_recessed_intake_louver_panel(mb_w, (lx, -47.6, -4.8), width=9.2, height=3.2, depth=2.0, slats=4)
    bast_obj = bpy.data.objects.new("GarrisonRetainingBastionV45", mb_w.finish(mats))
    bast_obj.location = Vector((0.0, 26.0, 0.0))
    col.objects.link(bast_obj)

    # 2. UNIFIED DOUBLE-DECK ARMORED BARRACKS & ENCLOSED HANGAR MONOLITH (`m45_garrison_hangar_monolith`)
    #    Placed cleanly at (0.0, 34.0, 0.16) -> Enclosed Hangar Mouth centered at X=+16.0, Y=+14.0!
    asm.stamp("m45_garrison_hangar_monolith", loc=(0.0, 34.0, 0.16))

    # Dress the unified monolith with `military_heavy` ERA panels, Blast-Lock Portal, Pillbox Visors,
    # Armored Gunner Decks, Searchlights, and overhead hangar trusses + bridge hoist inside the bay!
    # Main ground-floor fortified Barracks entrance Blast-Lock Portal (X=-25.5, Y=17.8)
    asm.stamp("mk_int_bulkhead_frame__military_heavy", loc=(-25.5, 17.8, 0.18), scale=1.35)
    # `military_heavy` ERA Reactive-Armor Wall panels + Armored Gunner Decks across barracks apron facade!
    for ax in (-38.0, -33.0, -18.0, -13.0):
        asm.stamp("mk_armor_panel_4m__military_heavy", loc=(ax, 17.8, 0.18), scale=1.22)
    for gx in (-35.5, -15.5):
        asm.stamp("mk_maint_balcony_4m__military_heavy", loc=(gx, 18.6, 9.8), scale=1.35)
        asm.stamp("mk_floodlight_bank__military_heavy", loc=(gx, 17.2, 19.8), scale=1.55)
    # West flank Pillbox Visor & ERA armor battery
    asm.stamp("mk_ballistic_window_4m__military_heavy", loc=(-45.4, 28.0, 13.4), rot_deg=(0.0, 0.0, -90.0), scale=1.25)
    asm.stamp("mk_armor_panel_4m__military_heavy", loc=(-45.8, 28.0, 0.18), rot_deg=(0.0, 0.0, -90.0), scale=1.35)
    asm.stamp("mk_armor_panel_4m__military_heavy", loc=(-45.8, 36.0, 0.18), rot_deg=(0.0, 0.0, -90.0), scale=1.35)
    # Internal overhead Warren trusses & gantry crane hoist visible inside the glowing enclosed hangar mouth!
    for ty in (16.0, 26.0, 36.0):
        for tx in (8.0, 16.0, 24.0):
            asm.stamp("mk_warren_truss_4m", loc=(tx, ty, 12.2), scale=(1.8, 1.35, 1.45))
    asm.stamp("mk_gantry_trolley_hoist", loc=(16.0, 18.5, 11.2), scale=1.65)
    for sx in (-1.0, 1.0):
        asm.stamp("mk_floodlight_bank__military_heavy", loc=(16.0 + sx * 12.8, 14.8, 11.4), rot_deg=(0.0, 0.0, -90.0 * sx), scale=1.5)
        asm.stamp("mk_pipe_bundle_4m", loc=(16.0 + sx * 13.0, 22.0, 7.6), rot_deg=(0.0, 0.0, 90.0), scale=1.8)

    # 3. ONE ADAPTED SINGLE-WIDE CANTILEVERED CARRIER DECK (`22m x 84m`) ALIGNED DIRECTLY TO HANGAR BAY!
    #    Centered at X = +16.0, root_y = 14.0 -> prow tips over the misty mountain abyss at Y = -70.0!
    _place_single_wide_carrier_arm(
        asm, center_x=16.0, root_y=14.0, length=84.0, z_deck=0.16,
        with_lasers=True, pier_ys=(-52.0, -14.0),
    )

    # 4. COMPACT SINGLE 32m TACTICAL CONTROL TOWER (`m45_garrison_control_tower_32m`) OVERLOOKING RUNWAY!
    #    Perched cleanly atop the rear-west roof deck of the Barracks block (X=-26, Y=46, Z=19.8 -> peak ~52m!)
    asm.stamp("m45_garrison_control_tower_32m", loc=(-26.0, 44.0, 19.6))
    asm.stamp("mk_comms_dish_assembly__military_heavy", loc=(-22.4, 42.5, 52.2), rot_deg=(0.0, 0.0, -24.0), scale=1.75)
    asm.stamp("mk_phased_radar_panel", loc=(-29.4, 42.0, 52.2), rot_deg=(0.0, 0.0, 18.0), scale=1.75)
    asm.stamp("mk_sensor_mast_tall", loc=(-26.0, 46.2, 52.2), scale=2.45)

    # 5. DUAL HEAVY RAILGUN EMPLACEMENTS + PERIMETER ARMORED BARRICADES + CRYO-FUEL YARD!
    asm.stamp("m4_orbital_railgun_barbette", loc=(-60.0, -4.0, 0.16), rot_deg=(0.0, 0.0, 22.0), scale=0.68)
    asm.stamp("m4_orbital_railgun_barbette", loc=(+60.0, 4.0, 0.16), rot_deg=(0.0, 0.0, -20.0), scale=0.68)
    asm.stamp("mk_radiator_fin_bank", loc=(-67.5, -1.0, 0.16), scale=1.5)
    asm.stamp("mk_radiator_fin_bank", loc=(+67.5, 7.0, 0.16), scale=1.5)

    # Textured perimeter blast barricades & tactical searchlight watchposts along front bastion lip!
    for bx in (-44.0, -26.0, -8.0, +46.0):
        asm.stamp("m45_outpost_barricade_16m", loc=(bx, -17.5, 0.16))
        asm.stamp("mk_deck_strobe_bollard", loc=(bx - 7.5, -19.2, 0.16), scale=1.25)
    asm.stamp("m45_outpost_barricade_16m", loc=(-71.5, 16.0, 0.16), rot_deg=(0.0, 0.0, 90.0))
    asm.stamp("m45_outpost_barricade_16m", loc=(-71.5, 36.0, 0.16), rot_deg=(0.0, 0.0, 90.0))
    asm.stamp("m45_outpost_barricade_16m", loc=(+71.5, 22.0, 0.16), rot_deg=(0.0, 0.0, -90.0))
    asm.stamp("mk_floodlight_bank__military_heavy", loc=(-46.0, -16.0, 3.6), rot_deg=(0.0, 0.0, 22.0), scale=1.45)
    asm.stamp("mk_floodlight_bank__military_heavy", loc=(+48.0, -16.0, 3.6), rot_deg=(0.0, 0.0, -24.0), scale=1.45)

    # Cryo-fuel & power depot yard neatly tucked along the East tactical apron!
    for fy in (26.0, 36.0, 46.0):
        asm.stamp("mk_cryo_sphere_cluster", loc=(56.0, fy, 0.16), scale=2.1)
    asm.stamp("mk_pipe_bundle_4m", loc=(47.5, 34.0, 1.5), rot_deg=(0.0, 0.0, 90.0), scale=1.9)
    asm.stamp("mk_pipe_bundle_4m", loc=(47.5, 42.0, 1.5), rot_deg=(0.0, 0.0, 90.0), scale=1.9)
    asm.stamp("mk_turbine_exhaust_unit", loc=(64.0, 36.0, 2.2), rot_deg=(0.0, 0.0, -90.0), scale=1.6)
    # Single compact tactical comms beacon spire on the western cliff bastion
    asm.stamp("m4_skybeam_monolith", loc=(-64.0, 56.0, 0.16), scale=0.72)

    # 6. 2 REAL SCULPTED 171K-TRI WYVERN V4.5 GUNSHIPS ON DEPLOYED GEAR!
    #    One ready for scramble on the cantilevered carrier deck; one parked cleanly inside the glowing hangar maw!
    w_tris = 0
    w_tris += wyverns.place(col, (16.0, -38.0, 0.19), yaw_deg=0.0, scale=1.0, tag="Wyvern_GarrisonRunway")
    w_tris += wyverns.place(col, (16.0,  22.0, 0.19), yaw_deg=+8.0, scale=1.0, tag="Wyvern_GarrisonHangar")

    st = asm.stats()
    st["wyvern_ships"] = 2
    st["wyvern_tris_total"] = w_tris
    return col, st
