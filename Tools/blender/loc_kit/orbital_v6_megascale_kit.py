"""SpaceGame Grand Megascale Orbital Station True-360° Zero-G Kit v6 (`orbital_v6_megascale_kit.py`).

Kilometer-class Star Citizen capital orbital station modular kit (`orb6_mega_*`) designed to
deliver true Everus Harbor / Port Tressler / Baijini Point megastructure scale & diffuse
architectural complexity (while preserving compact `orbital_v5_kit` for Small Orbital Stations!):

Key Megascale Design Principles:
  - WIDE, FLAT, RAZOR-SHARP 530m-DIAMETER SAUCER RINGS (`R_in = 155m .. R_out = 265m`, `18m` thin
    tapering to `7.5m` at outer rim -> ~30:1 diameter-to-thickness ratio!).
  - DIFFUSE, HIGH-DENSITY SURFACE MICRO-COMPLEXITY: gentle concentric multi-tier hull terraces,
    fine 3° radial plate seams, recessed utility trenches, 180+ micro-greeble armor blisters,
    radiator bays, sensor arrays & pinpoint warm window rows — ZERO bulky toy-like ribs!
  - TINY SHIP-SCALE HANGARS & DOCKING PORTS inset along the outer rim edge AND flat dorsal/ventral
    ring terraces so the 530m+ megastructure scale hits immediately!
  - 100% TRUE-360° ZERO-G ARCHITECTURE: fully sculpted dorsal, ventral, port, starboard, fore, aft;
    ZERO flat-bottomed ground-base slabs; ZERO translucent glass!

Exports 10 modules into `SourceAssets/generated/loc_kit/orbital_v6_megascale_kit/`.
"""

from __future__ import annotations

import json
import math
import os
import random
import sys
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

from loc_kit import orbital_v5_kit as orb5  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

ORB6_KIT_DIR = "orbital_v6_megascale_kit"
ORB6_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", ORB6_KIT_DIR)

# Canonical Megascale Ring Dimensions (530m full outer diameter, ultra-sleek 18m max thickness!)
RING_R_IN = 155.0
RING_R_OUT = 265.0


# ===========================================================================
# 1. GRAND MEGASCALE MODULE BUILDERS (`orb6_mega_*`)
# ===========================================================================

def build_orb6_mega_ring_arc_90deg() -> orb5.OrbitalV5Builder:
    """1. 530m-Diameter Flat Terraced Megascale Armored Ring Sector (R=155..265m, H=18m thin!).
    100% symmetrical true-360° dorsal & ventral plating, diffuse fine concentric terraces,
    fine 3° plate dividers, 180+ low-relief micro-greeble armor pads/trenches/radiators,
    5 ship-scale recessed hangar bays + 6 compact outer-rim docking ports!
    """
    b = orb5.OrbitalV5Builder("orb6_mega_ring_arc_90deg")
    a0, a1 = -45.0, 45.0
    segs = 60  # Ultra-smooth 1.5° curve resolution across 110m-wide flat saucer ring!

    # Primary sleek razor-flat beveled saucer-ring cross-section (100% symmetric dorsal +Z & ventral -Z!)
    # Width = 110m (155..265m), Max Thickness = 16.4m tapering to razor-crisp 6.4m outer edge!
    main_prof = [
        (155.0, -5.2), (160.0, -7.8), (186.0, -8.4), (222.0, -7.6), (252.0, -5.6), (265.0, -3.1),
        (265.0, +3.1), (252.0, +5.6), (222.0, +7.6), (186.0, +8.4), (160.0, +7.8), (155.0, +5.2),
    ]
    b.sweep_arc_profile(main_prof, a0, a1, segs=segs, mat="orb5_teal_slate_hull", bucket="smooth", cap_ends=True)

    # 6 DIFFUSE, GENTLE CONCENTRIC STEPPED ARMOR TERRACES on BOTH Dorsal (+Z) AND Ventral (-Z)!
    for sz in (-1.0, +1.0):
        # Inner raised structural ring belt (R=158..174m, subtle +1.1m step)
        b.sweep_arc_profile(
            [(158.0, sz * 7.6), (173.5, sz * 8.1), (174.8, sz * 9.2), (159.5, sz * 8.8)],
            a0, a1, segs=segs, mat="orb5_slate_armor", bucket="smooth", cap_ends=True,
        )
        # Inner dark recessed trench channel (R=174.5..180.5m)
        b.sweep_arc_profile(
            [(174.6, sz * 8.2), (180.4, sz * 8.3), (180.4, sz * 8.7), (174.6, sz * 8.7)],
            a0, a1, segs=segs, mat="orb5_gunmetal_dark", bucket="smooth", cap_ends=True,
        )
        # Mid-inner broad flat armored deck terrace (R=181..210m)
        b.sweep_arc_profile(
            [(181.2, sz * 8.2), (209.5, sz * 7.8), (210.8, sz * 9.1), (182.6, sz * 9.5)],
            a0, a1, segs=segs, mat="orb5_teal_slate_hull", bucket="smooth", cap_ends=True,
        )
        # Mid-outer stepped dark-slate armored deck terrace (R=213..241m)
        b.sweep_arc_profile(
            [(213.0, sz * 7.7), (240.5, sz * 6.5), (241.6, sz * 7.6), (214.2, sz * 8.8)],
            a0, a1, segs=segs, mat="orb5_slate_armor", bucket="smooth", cap_ends=True,
        )
        # Outer flat beveled gunmetal rim flange (R=244..263m)
        b.sweep_arc_profile(
            [(244.0, sz * 6.2), (262.0, sz * 3.8), (263.0, sz * 4.5), (245.2, sz * 6.9)],
            a0, a1, segs=segs, mat="orb5_gunmetal_dark", bucket="smooth", cap_ends=True,
        )
        # Crisp narrow inner titanium bevel rail
        b.sweep_arc_profile(
            [(154.8, sz * 5.2), (159.2, sz * 7.9), (158.6, sz * 8.3), (154.3, sz * 5.5)],
            a0, a1, segs=segs, mat="orb5_titanium_silver", bucket="smooth", cap_ends=True,
        )
        # Subtle, thin Star Citizen muted ochre/orange industrial sector livery bands (NOT chunky!)
        b.sweep_arc_profile(
            [(241.2, sz * 6.7), (244.2, sz * 6.4), (244.4, sz * 6.9), (241.4, sz * 7.2)],
            -38.0, -14.0, segs=16, mat="orb5_accent_orange", bucket="smooth", cap_ends=True,
        )
        b.sweep_arc_profile(
            [(241.2, sz * 6.7), (244.2, sz * 6.4), (244.4, sz * 6.9), (241.4, sz * 7.2)],
            +12.0, +36.0, segs=16, mat="orb5_ochre_livery", bucket="smooth", cap_ends=True,
        )
        b.sweep_arc_profile(
            [(180.5, sz * 8.8), (182.2, sz * 8.8), (182.2, sz * 9.3), (180.5, sz * 9.3)],
            -26.0, +26.0, segs=24, mat="orb5_ochre_livery", bucket="smooth", cap_ends=True,
        )

    # Recessed fine obsidian viewport ribbons along inner & outer beveled rims
    for r_win, z_w, h_w in ((154.75, 0.0, 1.3), (154.75, +2.6, 0.7), (154.75, -2.6, 0.7), (265.15, 0.0, 1.4)):
        b.sweep_arc_profile(
            [(r_win - 0.25, z_w - h_w * 0.5), (r_win + 0.25, z_w - h_w * 0.5),
             (r_win + 0.25, z_w + h_w * 0.5), (r_win - 0.25, z_w + h_w * 0.5)],
            a0 + 0.5, a1 - 0.5, segs=48, mat="orb5_obsidian_shutter", bucket="raw", cap_ends=True,
        )

    # FINE RADIAL HULL SEAM LINES EVERY 3° (30 delicate architectural plate dividers — NOT chunky ribs!)
    for i in range(31):
        deg = -45.0 + i * 3.0
        ar = math.radians(deg)
        is_major = (i % 5 == 0)
        b.push_xform(Matrix.Rotation(ar, 4, "Z"))
        for sz in (-1.0, +1.0):
            if is_major:
                # Subtle chamfered radial expansion bulkhead seam
                b.box((209.0, 0.0, sz * 8.95), (92.0, 1.55, 1.25), "orb5_gunmetal_dark", bucket="frame")
                b.box((209.0, 0.0, sz * 9.62), (84.0, 0.55, 0.35), "orb5_titanium_silver", bucket="detail")
            else:
                # Fine hairline panel rib line
                b.box((209.0, 0.0, sz * 8.55), (86.0, 0.42, 0.55), "orb5_gunmetal_dark", bucket="detail")
        # Fine outer rim vertical armor spline
        if is_major:
            b.chamfer_box((264.6, 0.0, 0.0), (2.6, 2.2, 6.8), cut=0.35, mat="orb5_gunmetal_dark", bucket="frame")
            b.box((266.0, 0.0, 0.0), (0.35, 0.55, 4.4), "orb5_emi_cyan" if i % 10 == 0 else "orb5_emi_amber", bucket="raw")
        b.pop_xform()

    # SHIP-SCALE RECESSED HANGAR BAYS & DOCKING PORTS (TINY RELATIVE TO 110m-WIDE RING = MONUMENTAL SCALE!)
    # 5 Outer-Edge Ship Hangar & Docking Port Apertures arrayed along the 265m outer rim!
    for h_idx, deg in enumerate((-36.0, -18.0, 0.0, +18.0, +36.0)):
        ar = math.radians(deg)
        b.push_xform(Matrix.Rotation(ar, 4, "Z"))
        # Outer-rim ship-scale hangar pocket (`18m wide x 5.2m tall` — tiny ship door on a 530m rim!)
        b.chamfer_box((264.2, 0.0, 0.0), (4.8, 21.0, 7.2), cut=0.75, mat="orb5_gunmetal_dark", bucket="shell")
        b.box((265.6, 0.0, 0.0), (2.4, 16.4, 4.4), "orb5_dark_recess", bucket="raw")
        # Tiny illuminated hangar threshold amber & magenta beacons (exact Image 1 & 3 subtle edge lights!)
        for sz in (-2.55, +2.55):
            b.box((266.6, 0.0, sz), (0.45, 16.8, 0.32), "orb5_emi_magenta" if h_idx % 2 == 0 else "orb5_emi_cyan", bucket="raw")
        for sy in (-8.8, +8.8):
            b.box((266.4, sy, 0.0), (0.65, 0.65, 5.2), "orb5_accent_orange", bucket="detail")
            b.box((266.8, sy, 0.0), (0.22, 0.22, 3.8), "orb5_emi_amber", bucket="raw")
        # Flanking tiny docking-collar umbilical airlock blister beside every outer hangar!
        for sy_d in (-13.5, +13.5):
            b.chamfer_box((264.8, sy_d, 0.0), (3.6, 4.6, 4.4), cut=0.45, mat="orb5_slate_armor", bucket="frame")
            b.ring((266.8, sy_d, 0.0), 1.65, 1.15, 1.2, "orb5_titanium_silver", segs=16, rot=(0.0, math.pi * 0.5, 0.0))
            b.ring((267.4, sy_d, 0.0), 1.35, 1.15, 0.3, "orb5_emi_cyan", segs=16, rot=(0.0, math.pi * 0.5, 0.0), bucket="raw")
        b.pop_xform()

    # 4 Recessed Flat-Deck Vertical Ship Hangar Doors inset on BOTH Dorsal & Ventral mid-terraces (exact Image 3!)
    for deg in (-33.0, -11.0, +11.0, +33.0):
        ar = math.radians(deg)
        b.push_xform(Matrix.Rotation(ar, 4, "Z"))
        for sz in (-1.0, +1.0):
            # Ship-scale 15m x 21m flush armored hangar bay pocket inset cleanly in the 110m-wide deck!
            b.chamfer_box((225.0, 0.0, sz * 8.1), (16.5, 22.0, 1.4), cut=0.85, mat="orb5_gunmetal_dark", bucket="shell")
            b.box((225.0, 0.0, sz * 8.65), (12.8, 17.6, 0.55), "orb5_dark_recess", bucket="raw")
            # Retractable split armored hangar door seam + tiny amber runway threshold lights
            b.box((225.0, 0.0, sz * 8.92), (12.6, 0.32, 0.18), "orb5_titanium_silver", bucket="detail")
            for sy in (-9.2, +9.2):
                b.box((225.0, sy, sz * 8.85), (13.4, 0.65, 0.25), "orb5_ochre_livery", bucket="detail")
                b.box((225.0, sy * 0.92, sz * 8.98), (9.6, 0.18, 0.12), "orb5_emi_amber", bucket="raw")
            # Tiny Flight Control blister beside each deck hangar!
            b.chamfer_box((213.5, 0.0, sz * 9.3), (4.2, 8.5, 2.2), cut=0.35, mat="orb5_slate_armor", bucket="frame")
            b.box((215.7, 0.0, sz * 9.5), (0.18, 6.2, 0.72), "orb5_obsidian_shutter", bucket="raw")
            b.box((215.82, 0.0, sz * 9.5), (0.08, 4.8, 0.24), "orb5_emi_warm", bucket="raw")
        b.pop_xform()

    # DIFFUSE HIGH-DENSITY MICRO-GREEBLE FIELD (180+ fine armor sub-plates, coolant trenches, radiator pads, sensor arrays!)
    rng = random.Random(6001)
    for k in range(36):
        deg = -43.5 + k * 2.48
        ar = math.radians(deg)
        b.push_xform(Matrix.Rotation(ar, 4, "Z"))
        # Dense pinpoint warm illuminated habitat window ribbons along inner, outer & mid terraces
        b.box((154.55, 0.0, 0.0), (0.25, 4.4, 0.56), "orb5_emi_warm", bucket="raw")
        if k % 2 == 0:
            b.box((154.55, 0.0, +2.6), (0.22, 3.6, 0.34), "orb5_emi_warm", bucket="raw")
            b.box((154.55, 0.0, -2.6), (0.22, 3.6, 0.34), "orb5_emi_warm", bucket="raw")
        b.box((265.35, 0.0, +1.15), (0.22, 3.8, 0.42), "orb5_emi_warm", bucket="raw")
        b.box((265.35, 0.0, -1.15), (0.22, 3.8, 0.42), "orb5_emi_warm", bucket="raw")
        if k % 3 != 0:
            for sz_w in (-1.0, +1.0):
                b.box((174.5, 0.0, sz_w * 9.05), (0.55, 3.4, 0.28), "orb5_emi_warm", bucket="raw")
                b.box((211.2, 0.0, sz_w * 8.95), (0.55, 4.2, 0.28), "orb5_emi_warm", bucket="raw")
        # Diffuse micro-plating clusters across 3 radial bands on BOTH dorsal & ventral decks!
        for r_band, z_base in ((167.0, 9.2), (195.0, 9.4), (248.0, 6.4)):
            rr = r_band + rng.uniform(-5.5, 5.5)
            pw = rng.uniform(3.2, 8.4)
            pd = rng.uniform(2.6, 6.8)
            ph = rng.uniform(0.55, 1.55)
            m_pick = rng.choice(["orb5_slate_armor", "orb5_gunmetal_dark", "orb5_titanium_silver", "orb5_teal_slate_hull"])
            for sz in (-1.0, +1.0):
                b.box((rr, 0.0, sz * (z_base + ph * 0.45)), (pw, pd, ph), m_pick, bucket="detail")
                if k % 4 == 0 and r_band == 195.0:
                    # Fine radiator louvre vent pack + tiny golden MLI conduit pipe
                    b.tube((rr - 3.0, -2.5, sz * (z_base + 0.65)), (rr + 3.0, -2.5, sz * (z_base + 0.65)), 0.18, "orb5_gold_foil", segs=6)
                    b.box((rr, +2.0, sz * (z_base + 0.9)), (pw * 0.55, 0.45, 0.32), "orb5_emi_amber" if k % 8 == 0 else "orb5_emi_warm", bucket="raw")
                if k % 6 == 1 and r_band == 167.0:
                    # Compact sensor cupola / comms dish blister
                    b.cylinder((rr, 0.0, sz * (z_base + 1.2)), 1.4, 1.2, "orb5_gunmetal_dark", segs=12)
                    b.ring((rr, 0.0, sz * (z_base + 1.85)), 1.25, 0.95, 0.25, "orb5_emi_cyan", segs=12, bucket="raw")
        b.pop_xform()

    # Radial hub spoke docking collar pad on inner wall at angle 0° (receives `orb6_mega_spoke_truss_125m`!)
    b.chamfer_box((155.2, 0.0, 0.0), (6.5, 16.0, 12.5), cut=1.4, mat="orb5_slate_armor", bucket="shell")
    b.ring((152.2, 0.0, 0.0), 5.6, 3.8, 3.0, "orb5_titanium_silver", segs=24, rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((150.9, 0.0, 0.0), 4.6, 3.8, 0.8, "orb5_accent_orange", segs=24, rot=(0.0, math.pi * 0.5, 0.0))
    return b


def build_orb6_mega_ring_endcap_bulkhead() -> orb5.OrbitalV5Builder:
    """2. Flat-Profile Megascale C-Ring Open-Mouth Bulkhead Cap (R=155..265m, H=18m thin!)."""
    b = orb5.OrbitalV5Builder("orb6_mega_ring_endcap_bulkhead")
    sec0 = [
        (155.0, -1.0, -5.2), (160.0, -1.0, -7.8), (186.0, -1.0, -8.4), (222.0, -1.0, -7.6), (252.0, -1.0, -5.6), (265.0, -1.0, -3.1),
        (265.0, -1.0, +3.1), (252.0, -1.0, +5.6), (222.0, -1.0, +7.6), (186.0, -1.0, +8.4), (160.0, -1.0, +7.8), (155.0, -1.0, +5.2),
    ]
    sec1 = [
        (158.0, 11.0, -4.0), (163.0, 11.0, -6.2), (188.0, 14.0, -6.8), (220.0, 14.0, -6.0), (248.0, 11.0, -4.4), (260.0, 8.5, -2.2),
        (260.0, 8.5, +2.2), (248.0, 11.0, +4.4), (220.0, 14.0, +6.0), (188.0, 14.0, +6.8), (163.0, 11.0, +6.2), (158.0, 11.0, +4.0),
    ]
    b.loft_sections([sec0, sec1], mat="orb5_slate_armor", bucket="smooth", cap_bottom=True, cap_top=True)

    # Fine vertical rib splines & twin ship-scale recessed hangar/airlock mouths across the 110m face
    for rx in range(164, 258, 9):
        hh = 13.6 if 175 <= rx <= 238 else 9.5
        b.chamfer_box((float(rx), 7.5, 0.0), (1.8, 13.0, hh), cut=0.35, mat="orb5_gunmetal_dark", bucket="frame")

    for hx in (188.0, 226.0):
        b.chamfer_box((hx, 13.6, 0.0), (22.0, 3.6, 9.6), cut=0.9, mat="orb5_gunmetal_dark", bucket="shell")
        b.box((hx, 14.8, 0.0), (17.2, 2.0, 6.0), "orb5_dark_recess", bucket="raw")
        for sz in (-3.4, +3.4):
            b.box((hx, 15.6, sz), (17.8, 0.45, 0.36), "orb5_accent_orange", bucket="detail")
            b.box((hx, 15.85, sz * 0.92), (14.5, 0.22, 0.20), "orb5_emi_cyan", bucket="raw")
        for k in range(8):
            b.box((hx - 7.0 + k * 2.0, 15.1, 0.0), (0.28, 0.45, 5.6), "orb5_slate_armor", bucket="detail")

    # 3 Slender Forward Truss Guide Prongs + Needle Telemetry Masts
    for rx in (164.0, 207.0, 252.0):
        b.space_truss((rx, 10.0, 0.0), (rx, 28.0, 0.0), 2.4, 2.4, n_bays=7, chord_r=0.16, mat="orb5_gunmetal_dark")
        b.antenna_mast((rx, 28.0, 0.0), (rx, 46.0, 0.0), r_base=0.34, r_tip=0.06, n_rings=3, add_strobe=True)
    return b


def build_orb6_mega_rim_nacelle_pod() -> orb5.OrbitalV5Builder:
    """3. Megascale Outer-Rim Protruding Thruster / Docking Nacelle Pod (Image 2 5-pod fan!).
    Origin at root collar `X=0`, extends along `+X` to `X=+54m`. Symmetrical dorsal & ventral!
    """
    b = orb5.OrbitalV5Builder("orb6_mega_rim_nacelle_pod")
    b.chamfer_box((3.0, 0.0, 0.0), (7.5, 22.0, 11.5), cut=1.6, mat="orb5_gunmetal_dark", bucket="shell")
    b.chamfer_box((7.4, 0.0, 0.0), (2.8, 20.0, 10.4), cut=1.2, mat="orb5_accent_orange", bucket="frame")

    r0 = [(-9.5, -5.2), (+9.5, -5.2), (+11.0, -2.4), (+11.0, +2.4), (+9.5, +5.2), (-9.5, +5.2), (-11.0, +2.4), (-11.0, -2.4)]
    r1 = [(-7.8, -4.4), (+7.8, -4.4), (+9.2, -2.0), (+9.2, +2.0), (+7.8, +4.4), (-7.8, +4.4), (-9.2, +2.0), (-9.2, -2.0)]
    r2 = [(-5.4, -3.0), (+5.4, -3.0), (+6.2, -1.4), (+6.2, +1.4), (+5.4, +3.0), (-5.4, +3.0), (-6.2, +1.4), (-6.2, -1.4)]
    b.loft_sections(
        [[(7.5, y, z) for (y, z) in r0], [(28.0, y, z) for (y, z) in r1], [(42.0, y, z) for (y, z) in r2]],
        mat="orb5_teal_slate_hull", bucket="smooth", cap_bottom=True, cap_top=True,
    )

    for sz in (-1.0, +1.0):
        b.chamfer_box((22.0, 0.0, sz * 5.1), (24.0, 9.4, 1.8), cut=0.45, mat="orb5_slate_armor", bucket="shell")
        b.box((20.0, 0.0, sz * 6.05), (15.0, 5.2, 0.45), "orb5_ochre_livery", bucket="detail")
        for k in range(10):
            b.box((11.0 + k * 2.6, 0.0, sz * 5.6), (0.45, 8.2, 0.65), "orb5_gunmetal_dark", bucket="detail")

    for sy in (-1.0, +1.0):
        b.chamfer_box((22.0, sy * 9.8, 0.0), (22.0, 2.8, 4.6), cut=0.35, mat="orb5_gunmetal_dark", bucket="frame")
        for k in range(14):
            b.box((12.0 + k * 1.55, sy * 10.9, 0.0), (0.34, 0.85, 3.8), "orb5_titanium_silver", bucket="detail")
        b.box((22.0, sy * 11.3, 0.0), (14.0, 0.25, 0.52), "orb5_emi_warm", bucket="raw")

    for sy in (-2.9, +2.9):
        b.cylinder((43.5, sy, 0.0), 2.5, 4.4, "orb5_gunmetal_dark", segs=24, rot=(0.0, math.pi * 0.5, 0.0), r_top=1.85)
        b.cylinder((45.8, sy, 0.0), 1.75, 0.5, "orb5_dark_recess", segs=20, rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((45.7, sy, 0.0), 1.98, 1.65, 0.55, "orb5_emi_cyan", segs=24, rot=(0.0, math.pi * 0.5, 0.0), bucket="raw")

    for sy in (-6.5, +6.5):
        b.space_truss((28.0, sy, 0.0), (42.0, sy * 0.9, 0.0), 1.6, 1.6, n_bays=5, chord_r=0.14, mat="orb5_gunmetal_dark")
        b.antenna_mast((42.0, sy * 0.9, 0.0), (55.0, sy * 0.82, 0.0), r_base=0.32, r_tip=0.07, n_rings=3, add_strobe=True)
    return b


def build_orb6_mega_central_axle_hub() -> orb5.OrbitalV5Builder:
    """4. Megascale Central Cylindrical Axle Hub Core (R=36m, Z ∈ [-46, +46m])."""
    b = orb5.OrbitalV5Builder("orb6_mega_central_axle_hub")
    b.cylinder((0.0, 0.0, 0.0), 28.0, 56.0, "orb5_slate_armor", segs=40)
    b.cylinder((0.0, 0.0, 0.0), 34.5, 24.0, "orb5_teal_slate_hull", segs=40)

    for sz in (-1.0, +1.0):
        b.cylinder((0.0, 0.0, sz * 32.0), 29.0 if sz > 0 else 21.5, 14.0, "orb5_gunmetal_dark", segs=32,
                   r_top=21.5 if sz > 0 else 29.0)
        b.cylinder((0.0, 0.0, sz * 42.0), 21.2, 8.5, "orb5_titanium_silver", segs=32)
        b.ring((0.0, 0.0, sz * 45.8), 22.8, 16.5, 2.6, "orb5_gunmetal_dark", segs=32)
        b.ring((0.0, 0.0, sz * 43.8), 23.2, 21.4, 1.6, "orb5_accent_orange", segs=32)
        b.ring((0.0, 0.0, sz * 14.0), 36.8, 32.0, 3.6, "orb5_gunmetal_dark", segs=40)
        b.ring((0.0, 0.0, sz * 19.5), 31.8, 27.5, 2.8, "orb5_titanium_silver", segs=40)
        b.ring((0.0, 0.0, sz * 9.2), 34.9, 34.2, 1.4, "orb5_obsidian_shutter", segs=40, bucket="raw")
        b.ring((0.0, 0.0, sz * 9.2), 35.02, 34.8, 0.45, "orb5_emi_warm", segs=40, bucket="raw")

    for i in range(12):
        ang = math.radians(15.0 + i * 30.0)
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        b.chamfer_box((33.2, 0.0, 0.0), (5.2, 3.0, 42.0), cut=0.55, mat="orb5_gunmetal_dark", bucket="shell")
        b.box((36.0, 0.0, 0.0), (0.45, 0.85, 28.0), "orb5_titanium_silver", bucket="frame")
        for sz in (-16.0, +16.0):
            b.box((35.8, 0.0, sz), (0.65, 1.4, 2.0), "orb5_emi_cyan", bucket="raw")
        b.pop_xform()

    for deg in (0.0, 90.0, 180.0, 270.0):
        b.push_xform(Matrix.Rotation(math.radians(deg), 4, "Z"))
        b.chamfer_box((34.0, 0.0, 0.0), (7.5, 14.5, 14.5), cut=1.6, mat="orb5_gunmetal_dark", bucket="shell")
        b.ring((37.4, 0.0, 0.0), 6.2, 4.4, 2.6, "orb5_titanium_silver", segs=24, rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((38.2, 0.0, 0.0), 5.2, 4.5, 0.65, "orb5_emi_amber", segs=24, rot=(0.0, math.pi * 0.5, 0.0), bucket="raw")
        for sz in (-1.0, +1.0):
            b.tube((28.0, 0.0, sz * 25.0), (35.5, 0.0, sz * 7.2), 0.85, "orb5_titanium_silver", segs=10)
        b.pop_xform()
    return b


def build_orb6_mega_spoke_truss_125m() -> orb5.OrbitalV5Builder:
    """5. Razor-Sleek 125m Open Lattice Spoke Truss + Twin Pressurized Transit Tubes.
    Spans cleanly from central hub collar (`R=35m`) to wide inner ring wall (`R=157m`).
    """
    b = orb5.OrbitalV5Builder("orb6_mega_spoke_truss_125m")
    L = 124.0
    for rx in (1.5, L - 1.5):
        b.ring((rx, 0.0, 0.0), 6.2, 4.0, 3.0, "orb5_gunmetal_dark", segs=24, rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((rx, 0.0, 0.0), 5.6, 4.8, 0.8, "orb5_accent_orange", segs=24, rot=(0.0, math.pi * 0.5, 0.0))

    # Slender open space-frame lattice (`9.6m x 9.6m` across 124m = razor-sleek Star Citizen proportions!)
    b.space_truss((1.5, 0.0, 0.0), (L - 1.5, 0.0, 0.0), 9.2, 9.2, n_bays=24, chord_r=0.40, mat="orb5_gunmetal_dark")
    # Twin parallel pressurized transit tubes inside the lattice
    for sy in (-2.2, +2.2):
        b.cylinder((L * 0.5, sy, 0.0), 1.65, L - 2.0, "orb5_teal_slate_hull", segs=16, rot=(0.0, math.pi * 0.5, 0.0))
    for sz in (-3.8, +3.8):
        b.tube((2.5, 0.0, sz), (L - 2.5, 0.0, sz), 0.44, "orb5_gold_foil", segs=10)

    # Periodic bulkhead collars + mid-span pressurized transit junction pod
    for i in range(1, 8):
        rx = L * (i / 8.0)
        b.chamfer_box((rx, 0.0, 0.0), (2.6, 10.6, 10.6), cut=1.2, mat="orb5_slate_armor", bucket="frame")
        for sy in (-5.4, +5.4):
            b.box((rx, sy, 0.0), (1.4, 0.25, 1.4), "orb5_emi_cyan", bucket="raw")
    for rx in (L * 0.34, L * 0.66):
        b.chamfer_box((rx, 0.0, 0.0), (9.0, 13.6, 12.6), cut=1.8, mat="orb5_slate_armor", bucket="shell")
        for sy in (-6.9, +6.9):
            b.box((rx, sy, 0.0), (5.5, 0.25, 0.9), "orb5_emi_warm", bucket="raw")
    return b


def build_orb6_mega_twin_blade_spire_340m() -> orb5.OrbitalV5Builder:
    """6. MONUMENTAL 340m Twin Monolithic Vertical Blade Pylons (exact Image 1 & 3 megascale ratio!).
    Mount base at `Z=0`, rises cleanly to `Z=+348m`! Sleek dark-gunmetal chamfered blades,
    multi-tiered recessed armor panels, cross-trussed slot, subtle burnt-orange summit livery!
    """
    b = orb5.OrbitalV5Builder("orb6_mega_twin_blade_spire_340m")
    b.cylinder((0.0, 0.0, 9.0), 22.0, 18.0, "orb5_gunmetal_dark", segs=24, r_top=19.5)
    b.ring((0.0, 0.0, 2.5), 24.0, 18.0, 4.2, "orb5_titanium_silver", segs=24)
    b.ring((0.0, 0.0, 18.0), 20.6, 18.2, 2.6, "orb5_accent_orange", segs=24)
    b.chamfer_box((0.0, 0.0, 24.0), (42.0, 22.0, 14.0), cut=2.8, mat="orb5_slate_armor", bucket="mega")

    for sx in (-1.0, +1.0):
        cx_bot, cx_top = sx * 13.8, sx * 11.4
        levels = [
            (24.0,  cx_bot,        5.6, 15.8),
            (105.0, cx_bot * 0.95, 5.2, 14.6),
            (200.0, cx_bot * 0.90, 4.6, 13.2),
            (278.0, cx_top * 1.03, 4.1, 11.6),
            (314.0, cx_top,        3.4, 9.6),
            (322.0, cx_top,        2.2, 6.8),
        ]
        rings = []
        for z, cx, hx, hy in levels:
            c = min(hx * 0.36, hy * 0.22)
            rings.append([
                (cx - hx + c, -hy, z), (cx + hx - c, -hy, z),
                (cx + hx, -hy + c, z), (cx + hx, +hy - c, z),
                (cx + hx - c, +hy, z), (cx - hx + c, +hy, z),
                (cx - hx, +hy - c, z), (cx - hx, -hy + c, z),
            ])
        b.loft_sections(rings, mat="orb5_gunmetal_dark", bucket="smooth", cap_bottom=True, cap_top=True)

        # Layered vertical armor flank sub-plates + horizontal bulkhead ribs (8 tiers!)
        for k in range(8):
            z_seg = 48.0 + k * 31.5
            t = z_seg / 320.0
            cx = cx_bot * (1.0 - t) + cx_top * t
            w_y = 28.0 - t * 8.0
            b.chamfer_box((cx + sx * 4.8, 0.0, z_seg), (2.2, w_y * 0.84, 24.5), cut=0.55, mat="orb5_slate_armor", bucket="shell")
            b.chamfer_box((cx, 0.0, z_seg + 15.5), (10.8 - t * 2.8, w_y * 1.03, 2.0), cut=0.35, mat="orb5_titanium_silver", bucket="frame")
            for sy in (-1.0, +1.0):
                b.box((cx, sy * (w_y * 0.51), z_seg), (1.1, 0.35, 9.0), "orb5_emi_warm" if k < 6 else "orb5_emi_amber", bucket="raw")

        # Signature burnt-orange crown livery bands at top of blades (exact Image 1!)
        b.chamfer_box((cx_top * 1.01, 0.0, 294.0), (8.6, 23.2, 18.0), cut=0.95, mat="orb5_accent_orange", bucket="shell")
        b.chamfer_box((cx_top * 1.00, 0.0, 307.5), (7.6, 20.6, 3.2), cut=0.55, mat="orb5_ochre_livery", bucket="frame")

        # Subtle inner slot cyan telemetry line + summit comm mast
        b.box((cx_top - sx * 4.2, 0.0, 170.0), (0.4, 1.6, 225.0), "orb5_emi_cyan", bucket="raw")
        b.antenna_mast((cx_top, 0.0, 321.5), (cx_top, 0.0, 356.0), r_base=0.68, r_tip=0.09, n_rings=4, add_strobe=True)

    for z_br in (54.0, 106.0, 158.0, 210.0, 262.0, 296.0):
        b.space_truss((-7.8, 0.0, z_br), (+7.8, 0.0, z_br), 5.2, 4.4, n_bays=4, chord_r=0.26, mat="orb5_titanium_silver")
    return b


def build_orb6_mega_ventral_tank_spire_420m() -> orb5.OrbitalV5Builder:
    """7. MONUMENTAL 420m Ventral Keel + Flat Lower Centrifuge Ring (R=76m) + 10 Cryo Spheres + Needle!
    Mounts flush at `Z=0` (bottom of hub at `Z=-45m`), drops to `Z=-425m` (exact Image 1 ratio!).
    """
    b = orb5.OrbitalV5Builder("orb6_mega_ventral_tank_spire_420m")
    b.cylinder((0.0, 0.0, -7.0), 19.5, 14.0, "orb5_gunmetal_dark", segs=24, r_top=21.2)
    b.ring((0.0, 0.0, -2.2), 22.4, 17.6, 3.2, "orb5_titanium_silver", segs=24)

    # Sleek slender 310m central axial space-frame shaft
    b.cylinder((0.0, 0.0, -78.0), 6.2, 138.0, "orb5_slate_armor", segs=24)
    b.space_truss((0.0, 0.0, -14.0), (0.0, 0.0, -320.0), 11.4, 11.4, n_bays=32, chord_r=0.42, mat="orb5_gunmetal_dark")
    b.cylinder((0.0, 0.0, -230.0), 4.4, 175.0, "orb5_titanium_silver", segs=20)

    # SLEEK WIDE FLAT LOWER CENTRIFUGE RING AT Z=-88m (R_in=62m, R_out=78m, only 7.2m thin!)
    z_r = -88.0
    r_prof = [
        (62.0, z_r - 2.4), (65.0, z_r - 3.6), (75.0, z_r - 3.6), (78.0, z_r - 2.2),
        (78.0, z_r + 2.2), (75.0, z_r + 3.6), (65.0, z_r + 3.6), (62.0, z_r + 2.4),
    ]
    b.sweep_arc_profile(r_prof, 0.0, 360.0, segs=64, mat="orb5_slate_armor", bucket="smooth", cap_ends=False)
    b.ring((0.0, 0.0, z_r + 3.75), 74.5, 65.5, 0.75, "orb5_accent_orange", segs=64)
    b.ring((0.0, 0.0, z_r), 62.2, 61.8, 1.4, "orb5_emi_amber", segs=64, bucket="raw")
    b.ring((0.0, 0.0, z_r), 78.25, 77.9, 0.9, "orb5_emi_warm", segs=64, bucket="raw")
    for deg in (0.0, 90.0, 180.0, 270.0):
        b.push_xform(Matrix.Rotation(math.radians(deg), 4, "Z"))
        b.space_truss((6.0, 0.0, z_r), (62.5, 0.0, z_r), 4.2, 3.8, n_bays=10, chord_r=0.22, mat="orb5_titanium_silver")
        b.cylinder((34.0, 0.0, z_r), 1.45, 55.0, "orb5_teal_slate_hull", segs=12, rot=(0.0, math.pi * 0.5, 0.0))
        b.pop_xform()

    # 10 LARGE BRUSHED-TITANIUM SPHERICAL CRYO TANKS IN 5 PAIRED TIERS (`Z=-172..-292m`)!
    tank_r = 12.2
    for iz in range(5):
        tz = -172.0 - iz * 29.0
        b.chamfer_box((0.0, 0.0, tz), (16.5, 16.5, 10.5), cut=2.0, mat="orb5_gunmetal_dark", bucket="shell")
        b.ring((0.0, 0.0, tz), 9.0, 7.2, 2.4, "orb5_accent_orange" if iz % 2 == 0 else "orb5_titanium_silver", segs=24)
        for sx in (-1.0, +1.0):
            cx = sx * 21.0
            b.sphere((cx, 0.0, tz), tank_r, "orb5_titanium_silver", u_segs=26, v_segs=18, bucket="smooth")
            b.ring((cx, 0.0, tz), tank_r + 0.55, tank_r - 0.3, 1.5, "orb5_gunmetal_dark", segs=26)
            b.ring((cx, 0.0, tz), tank_r + 0.55, tank_r - 0.3, 1.5, "orb5_gunmetal_dark", segs=26, rot=(math.pi * 0.5, 0.0, 0.0))
            b.cylinder((cx, 0.0, tz + tank_r * 0.94), 3.0, 1.6, "orb5_gold_foil", segs=16)
            b.cylinder((cx, 0.0, tz - tank_r * 0.94), 3.0, 1.6, "orb5_gold_foil", segs=16)
            b.tube((sx * 7.5, 0.0, tz), (cx - sx * tank_r * 0.85, 0.0, tz), 2.1, "orb5_slate_armor", segs=14)
            b.box((cx + sx * (tank_r + 0.65), 0.0, tz), (0.45, 2.0, 0.75), "orb5_emi_cyan", bucket="raw")

    # Lower reactor/telemetry pod + 100m razor-thin multi-needle mast down to Z=-425m
    b.chamfer_box((0.0, 0.0, -322.0), (14.5, 14.5, 18.0), cut=2.2, mat="orb5_slate_armor", bucket="shell")
    b.ring((0.0, 0.0, -322.0), 8.2, 7.2, 2.0, "orb5_emi_amber", segs=24, bucket="raw")
    b.antenna_mast((0.0, 0.0, -331.0), (0.0, 0.0, -425.0), r_base=1.55, r_tip=0.12, n_rings=6, add_strobe=True)
    for deg in (45.0, 135.0, 225.0, 315.0):
        ar = math.radians(deg)
        ox, oy = math.cos(ar) * 5.2, math.sin(ar) * 5.2
        b.antenna_mast((ox, oy, -330.0), (ox * 0.45, oy * 0.45, -386.0), r_base=0.45, r_tip=0.07, n_rings=3, add_strobe=False)
    return b


def build_orb6_mega_axial_cargo_boom_440m() -> orb5.OrbitalV5Builder:
    """8. MONUMENTAL 440m Cantilevered Axial Spine Boom + Twin Open-Frame Copper & Ochre Rack Bays (Image 2!).
    Mounts at `X=0` on 530m outer ring rim, extends cleanly along `+X` to `X=+440m`!
    """
    b = orb5.OrbitalV5Builder("orb6_mega_axial_cargo_boom_440m")
    L = 440.0
    b.chamfer_box((7.5, 0.0, 0.0), (16.0, 20.0, 14.0), cut=2.0, mat="orb5_gunmetal_dark", bucket="shell")
    b.chamfer_box((17.0, 0.0, 0.0), (5.5, 16.5, 12.0), cut=1.4, mat="orb5_accent_orange", bucket="frame")

    # Razor-slender 440m axial space-frame truss + pressurized central transit core
    b.space_truss((17.0, 0.0, 0.0), (L - 3.0, 0.0, 0.0), 9.6, 9.6, n_bays=44, chord_r=0.42, mat="orb5_gunmetal_dark")
    b.cylinder((L * 0.5 + 8.0, 0.0, 0.0), 2.8, L - 20.0, "orb5_teal_slate_hull", segs=18, rot=(0.0, math.pi * 0.5, 0.0))

    for rx in (52.0, 224.0, 412.0):
        b.chamfer_box((rx, 0.0, 0.0), (9.5, 14.5, 14.5), cut=1.6, mat="orb5_slate_armor", bucket="shell")
        for sy in (-7.4, +7.4):
            b.box((rx, sy, 0.0), (5.0, 0.35, 1.2), "orb5_emi_cyan", bucket="raw")
        for sz in (-7.4, +7.4):
            b.box((rx, 0.0, sz), (5.0, 1.2, 0.35), "orb5_emi_amber", bucket="raw")

    # TWIN MASSIVE SUSPENDED OPEN-FRAME CARGO / SOLAR RACK BAYS (14 modular cells EACH — exact Image 2!)
    bays = [
        (68.0,  212.0, "orb5_ochre_livery",  "orb5_gold_foil"),
        (238.0, 396.0, "orb5_copper_bronze", "orb5_slate_armor"),
    ]
    for x0, x1, panel_mat, trim_mat in bays:
        blen = x1 - x0
        z_rack = -26.0
        b.space_truss((x0, 0.0, z_rack + 12.0), (x1, 0.0, z_rack + 12.0), 8.2, 4.4, n_bays=16, chord_r=0.30, mat="orb5_titanium_silver")
        b.space_truss((x0, 0.0, z_rack - 12.5), (x1, 0.0, z_rack - 12.5), 8.2, 3.2, n_bays=16, chord_r=0.26, mat="orb5_gunmetal_dark")
        n_pyl = 10
        for k in range(n_pyl):
            px = x0 + 3.0 + (blen - 6.0) * (k / (n_pyl - 1))
            for sy in (-4.0, +4.0):
                b.tube((px, sy, -4.4), (px, sy, z_rack - 13.0), 0.38, "orb5_gunmetal_dark", segs=8)
            b.tube((px, -4.0, -4.4), (px, +4.0, z_rack + 12.0), 0.24, "orb5_titanium_silver", segs=6)
        n_cells = 14
        cw = (blen - 8.0) / n_cells
        for ic in range(n_cells):
            cx = x0 + 4.0 + (ic + 0.5) * cw
            b.chamfer_box((cx, 0.0, z_rack - 0.5), (cw * 0.86, 6.8, 20.5), cut=0.45, mat=panel_mat, bucket="shell")
            for sz_r in (-6.0, 0.0, +6.0):
                b.box((cx, 0.0, z_rack - 0.5 + sz_r), (cw * 0.90, 7.4, 0.65), trim_mat, bucket="detail")
            if ic % 3 == 0:
                b.box((cx, 0.0, z_rack - 11.4), (cw * 0.55, 7.2, 0.42), "orb5_emi_amber", bucket="raw")
        # Sleek dorsal counterbalance spine rib
        b.space_truss((x0 + 8.0, 0.0, +8.2), (x1 - 8.0, 0.0, +8.2), 5.0, 3.2, n_bays=12, chord_r=0.22, mat="orb5_gunmetal_dark")

    b.ring((L - 1.5, 0.0, 0.0), 6.4, 4.2, 3.2, "orb5_titanium_silver", segs=24, rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((L - 0.2, 0.0, 0.0), 5.6, 4.6, 0.8, "orb5_emi_cyan", segs=24, rot=(0.0, math.pi * 0.5, 0.0), bucket="raw")
    return b


def build_orb6_mega_parallel_hangar_wings_260m() -> orb5.OrbitalV5Builder:
    """9. MONUMENTAL 260m Twin Parallel Zero-G Armored Hangar-Dock Wings + Forward Approach Prongs (Images 2 & 3!)."""
    b = orb5.OrbitalV5Builder("orb6_mega_parallel_hangar_wings_260m")
    b.chamfer_box((6.0, 0.0, 0.0), (14.0, 18.0, 14.0), cut=1.8, mat="orb5_gunmetal_dark", bucket="shell")
    b.space_truss((12.0, 0.0, 0.0), (220.0, 0.0, 0.0), 9.6, 9.6, n_bays=24, chord_r=0.42, mat="orb5_gunmetal_dark")
    b.cylinder((114.0, 0.0, 0.0), 3.2, 200.0, "orb5_teal_slate_hull", segs=20, rot=(0.0, math.pi * 0.5, 0.0))

    for rx in (52.0, 108.0, 164.0):
        b.space_truss((rx, -46.0, 0.0), (rx, +46.0, 0.0), 6.8, 6.8, n_bays=12, chord_r=0.34, mat="orb5_titanium_silver")
        b.chamfer_box((rx, 0.0, 0.0), (8.2, 92.0, 5.4), cut=0.85, mat="orb5_slate_armor", bucket="frame")

    for sy in (-1.0, +1.0):
        wy = sy * 48.0
        hull_secs = [
            (28.0,  11.0, 7.6),
            (46.0,  18.5, 13.8),
            (98.0,  20.0, 15.2),
            (162.0, 18.8, 14.0),
            (196.0, 13.5, 9.6),
            (212.0, 7.8,  5.6),
        ]
        rings = []
        for rx, hy, hz in hull_secs:
            c = min(hy * 0.34, hz * 0.34)
            rings.append([
                (rx, wy - hy + c, -hz), (rx, wy + hy - c, -hz),
                (rx, wy + hy, -hz + c), (rx, wy + hy, +hz - c),
                (rx, wy + hy - c, +hz), (rx, wy - hy + c, +hz),
                (rx, wy - hy, +hz - c), (rx, wy - hy, -hz + c),
            ])
        b.loft_sections(rings, mat="orb5_slate_armor", bucket="smooth", cap_bottom=True, cap_top=True)

        # Symmetrical dorsal & ventral terraced armor ridges + diffuse rib seams
        for sz in (-1.0, +1.0):
            b.chamfer_box((112.0, wy, sz * 14.8), (108.0, 21.0, 3.2), cut=0.9, mat="orb5_slate_armor", bucket="shell")
            b.chamfer_box((112.0, wy, sz * 16.8), (84.0, 11.5, 1.6), cut=0.5, mat="orb5_gunmetal_dark", bucket="frame")
            b.box((78.0, wy, sz * 16.5), (18.0, 21.6, 0.55), "orb5_accent_orange", bucket="detail")
            b.box((146.0, wy, sz * 16.5), (14.0, 21.6, 0.55), "orb5_ochre_livery", bucket="detail")
            for k in range(9):
                bx = 56.0 + k * 14.5
                b.box((bx, wy, sz * 15.8), (0.65, 22.0, 1.2), "orb5_gunmetal_dark", bucket="detail")
                if k % 2 == 0:
                    b.box((bx, wy + sy * 12.5, sz * 13.6), (2.8, 0.9, 0.65), "orb5_emi_cyan", bucket="raw")

        # 3 Distinct Ship-Scale Recessed Hangar Bay Mouths along the outer lateral flank!
        for hx in (74.0, 114.0, 154.0):
            b.chamfer_box((hx, wy + sy * 18.8, 0.0), (26.0, 4.2, 11.2), cut=1.1, mat="orb5_gunmetal_dark", bucket="shell")
            b.box((hx, wy + sy * 20.4, 0.0), (20.5, 2.2, 6.8), "orb5_dark_recess", bucket="raw")
            b.box((hx, wy + sy * 21.0, -3.7), (21.0, 1.1, 0.45), "orb5_emi_amber", bucket="raw")
            b.box((hx, wy + sy * 21.0, +3.7), (21.0, 1.1, 0.45), "orb5_emi_cyan", bucket="raw")

        # Sweeping forward landing-approach prongs + twin sensor needles out to X=272m
        for sz_p in (-4.4, +4.4):
            b.chamfer_box((226.0, wy, sz_p), (34.0, 5.4, 2.8), cut=0.45, mat="orb5_gunmetal_dark", bucket="frame")
            b.box((236.0, wy, sz_p), (14.0, 0.75, 0.48), "orb5_emi_amber", bucket="raw")
        b.antenna_mast((242.0, wy, 0.0), (274.0, wy, 0.0), r_base=0.58, r_tip=0.09, n_rings=3, add_strobe=True)

    b.chamfer_box((224.0, 0.0, 0.0), (14.0, 11.5, 11.5), cut=1.6, mat="orb5_slate_armor", bucket="shell")
    b.antenna_mast((231.0, 0.0, 0.0), (282.0, 0.0, 0.0), r_base=0.75, r_tip=0.10, n_rings=4, add_strobe=True)
    return b


def build_orb6_mega_outrigger_arm_240m() -> orb5.OrbitalV5Builder:
    """10. MONUMENTAL 240m Razor-Thin Radial Outrigger Boom + Octagonal Docking Outpost + 80m Needle!"""
    b = orb5.OrbitalV5Builder("orb6_mega_outrigger_arm_240m")
    b.chamfer_box((4.5, 0.0, 0.0), (9.5, 13.0, 10.5), cut=1.4, mat="orb5_gunmetal_dark", bucket="shell")
    b.chamfer_box((10.0, 0.0, 0.0), (3.0, 10.8, 9.0), cut=1.0, mat="orb5_accent_orange", bucket="frame")

    # Ultra-slender 120m needle-thin space-frame boom (ratio 24:1!)
    b.space_truss((11.0, 0.0, 0.0), (124.0, 0.0, 0.0), 5.2, 5.2, n_bays=24, chord_r=0.24, mat="orb5_gunmetal_dark")
    b.cylinder((67.5, 0.0, 0.0), 1.55, 112.0, "orb5_titanium_silver", segs=16, rot=(0.0, math.pi * 0.5, 0.0))
    for sy in (-2.5, +2.5):
        b.tube((12.0, sy, 0.0), (123.0, sy, 0.0), 0.24, "orb5_gold_foil", segs=8)
    for rx in (32.0, 60.0, 88.0, 112.0):
        b.ring((rx, 0.0, 0.0), 3.6, 2.6, 1.5, "orb5_slate_armor", segs=18, rot=(0.0, math.pi * 0.5, 0.0))
        b.box((rx, 0.0, +3.7), (1.1, 1.1, 0.35), "orb5_emi_cyan", bucket="raw")
        b.box((rx, 0.0, -3.7), (1.1, 1.1, 0.35), "orb5_emi_cyan", bucket="raw")

    # Compact Sleek Multi-Deck Octagonal Docking Outpost Pod at X=138m (true 360° dorsal+ventral!)
    px = 138.0
    b.chamfer_box((px, 0.0, 0.0), (26.0, 29.0, 12.8), cut=5.6, mat="orb5_teal_slate_hull", bucket="shell")
    b.chamfer_box((px, 0.0, 0.0), (21.0, 23.5, 17.5), cut=4.4, mat="orb5_slate_armor", bucket="shell")
    for sz in (-1.0, +1.0):
        b.cylinder((px, 0.0, sz * 9.8), 6.8, 2.6, "orb5_gunmetal_dark", segs=24, r_top=5.6 if sz > 0 else 6.8)
        b.ring((px, 0.0, sz * 11.2), 5.8, 4.4, 0.9, "orb5_accent_orange", segs=24)
        b.ring((px, 0.0, sz * 11.8), 4.8, 4.1, 0.45, "orb5_emi_amber", segs=24, bucket="raw")
    for sy in (-1.0, +1.0):
        b.chamfer_box((px, sy * 15.6, 0.0), (10.5, 4.0, 7.2), cut=0.9, mat="orb5_gunmetal_dark", bucket="frame")
        b.ring((px, sy * 17.8, 0.0), 3.2, 2.2, 1.6, "orb5_titanium_silver", segs=20, rot=(math.pi * 0.5, 0.0, 0.0))
        b.box((px, sy * 18.7, 0.0), (4.2, 0.25, 0.55), "orb5_emi_magenta", bucket="raw")
        b.box((px, sy * 14.6, +3.8), (11.0, 0.28, 0.72), "orb5_emi_warm", bucket="raw")
        b.box((px, sy * 14.6, -3.8), (11.0, 0.28, 0.72), "orb5_emi_warm", bucket="raw")

    # Long slender distal boom + 65m deep-space needle out to X=248m
    b.space_truss((151.0, 0.0, 0.0), (192.0, 0.0, 0.0), 3.4, 3.4, n_bays=10, chord_r=0.18, mat="orb5_gunmetal_dark")
    b.antenna_mast((192.0, 0.0, 0.0), (250.0, 0.0, 0.0), r_base=0.55, r_tip=0.07, n_rings=5, add_strobe=True)
    for sy in (-1.0, +1.0):
        b.tube((178.0, 0.0, 0.0), (178.0, sy * 14.0, 0.0), 0.18, "orb5_titanium_silver", segs=8)
        b.sphere((178.0, sy * 14.2, 0.0), 0.42, "orb5_emi_red", u_segs=8, v_segs=6, bucket="raw")
    return b


def build_orb6_mega_ring_arc_90deg_hangar_cutout() -> orb5.OrbitalV5Builder:
    """11. Pre-Carved 530m Megascale Ring Sector with Surgical Capital Hangar & Galleria Bay Cutout!
    Cleanly splits the 90° saucer ring into `[-45°, -7.2°]` and `[+7.2°, +45°]` wings around angle 0°,
    leaving a 100% unobstructed, watertight cavity for `orb4_capital_hangar_bay_64m` +
    `orb4_pressurized_galleria_concourse_48m` + `orb6_mega_hangar_rim_collar` with ZERO clipping in UE 5.8!
    """
    b = orb5.OrbitalV5Builder("orb6_mega_ring_arc_90deg_hangar_cutout")
    main_prof = [
        (155.0, -5.2), (160.0, -7.8), (186.0, -8.4), (222.0, -7.6), (252.0, -5.6), (265.0, -3.1),
        (265.0, +3.1), (252.0, +5.6), (222.0, +7.6), (186.0, +8.4), (160.0, +7.8), (155.0, +5.2),
    ]
    cut_deg = 7.4  # Clears Y in [-25..+25m] at R=200..265m!
    for a0, a1 in ((-45.0, -cut_deg), (+cut_deg, +45.0)):
        segs = 26
        b.sweep_arc_profile(main_prof, a0, a1, segs=segs, mat="orb5_teal_slate_hull", bucket="smooth", cap_ends=True)
        for sz in (-1.0, +1.0):
            b.sweep_arc_profile(
                [(158.0, sz * 7.6), (173.5, sz * 8.1), (174.8, sz * 9.2), (159.5, sz * 8.8)],
                a0, a1, segs=segs, mat="orb5_slate_armor", bucket="smooth", cap_ends=True,
            )
            b.sweep_arc_profile(
                [(181.2, sz * 8.2), (209.5, sz * 7.8), (210.8, sz * 9.1), (182.6, sz * 9.5)],
                a0, a1, segs=segs, mat="orb5_teal_slate_hull", bucket="smooth", cap_ends=True,
            )
            b.sweep_arc_profile(
                [(213.0, sz * 7.7), (240.5, sz * 6.5), (241.6, sz * 7.6), (214.2, sz * 8.8)],
                a0, a1, segs=segs, mat="orb5_slate_armor", bucket="smooth", cap_ends=True,
            )
            b.sweep_arc_profile(
                [(244.0, sz * 6.2), (262.0, sz * 3.8), (263.0, sz * 4.5), (245.2, sz * 6.9)],
                a0, a1, segs=segs, mat="orb5_gunmetal_dark", bucket="smooth", cap_ends=True,
            )
            b.sweep_arc_profile(
                [(154.8, sz * 5.2), (159.2, sz * 7.9), (158.6, sz * 8.3), (154.3, sz * 5.5)],
                a0, a1, segs=segs, mat="orb5_titanium_silver", bucket="smooth", cap_ends=True,
            )
            b.sweep_arc_profile(
                [(241.2, sz * 6.7), (244.2, sz * 6.4), (244.4, sz * 6.9), (241.4, sz * 7.2)],
                a0 + 4.0, a1 - 4.0, segs=12, mat="orb5_accent_orange" if a0 < 0 else "orb5_ochre_livery", bucket="smooth", cap_ends=True,
            )
        for r_win, z_w, h_w in ((154.75, 0.0, 1.3), (265.15, 0.0, 1.4)):
            b.sweep_arc_profile(
                [(r_win - 0.25, z_w - h_w * 0.5), (r_win + 0.25, z_w - h_w * 0.5),
                 (r_win + 0.25, z_w + h_w * 0.5), (r_win - 0.25, z_w + h_w * 0.5)],
                a0 + 0.6, a1 - 0.6, segs=22, mat="orb5_obsidian_shutter", bucket="raw", cap_ends=True,
            )

    # Radial ribs, micro-greebles, warm habitat windows, and 4 flanking minor hangars outside the central bay!
    rng = random.Random(6011)
    for i in range(31):
        deg = -45.0 + i * 3.0
        if abs(deg) < cut_deg + 1.0:
            continue
        ar = math.radians(deg)
        is_major = (i % 5 == 0)
        b.push_xform(Matrix.Rotation(ar, 4, "Z"))
        for sz in (-1.0, +1.0):
            if is_major:
                b.box((209.0, 0.0, sz * 8.95), (92.0, 1.55, 1.25), "orb5_gunmetal_dark", bucket="frame")
                b.box((209.0, 0.0, sz * 9.62), (84.0, 0.55, 0.35), "orb5_titanium_silver", bucket="detail")
            else:
                b.box((209.0, 0.0, sz * 8.55), (86.0, 0.42, 0.55), "orb5_gunmetal_dark", bucket="detail")
        b.box((154.55, 0.0, 0.0), (0.25, 4.2, 0.56), "orb5_emi_warm", bucket="raw")
        b.box((265.35, 0.0, +1.15), (0.22, 3.6, 0.40), "orb5_emi_warm", bucket="raw")
        b.box((265.35, 0.0, -1.15), (0.22, 3.6, 0.40), "orb5_emi_warm", bucket="raw")
        for r_band, z_base in ((167.0, 9.2), (195.0, 9.4), (248.0, 6.4)):
            rr = r_band + rng.uniform(-5.0, 5.0)
            pw, pd, ph = rng.uniform(3.2, 8.0), rng.uniform(2.6, 6.2), rng.uniform(0.55, 1.50)
            m_pick = rng.choice(["orb5_slate_armor", "orb5_gunmetal_dark", "orb5_titanium_silver", "orb5_teal_slate_hull"])
            for sz in (-1.0, +1.0):
                b.box((rr, 0.0, sz * (z_base + ph * 0.45)), (pw, pd, ph), m_pick, bucket="detail")
        b.pop_xform()

    for h_idx, deg in enumerate((-36.0, -19.0, +19.0, +36.0)):
        ar = math.radians(deg)
        b.push_xform(Matrix.Rotation(ar, 4, "Z"))
        b.chamfer_box((264.2, 0.0, 0.0), (4.8, 21.0, 7.2), cut=0.75, mat="orb5_gunmetal_dark", bucket="shell")
        b.box((265.6, 0.0, 0.0), (2.4, 16.4, 4.4), "orb5_dark_recess", bucket="raw")
        for sz in (-2.55, +2.55):
            b.box((266.6, 0.0, sz), (0.45, 16.8, 0.32), "orb5_emi_magenta" if h_idx % 2 == 0 else "orb5_emi_cyan", bucket="raw")
        for sy in (-8.8, +8.8):
            b.box((266.4, sy, 0.0), (0.65, 0.65, 5.2), "orb5_accent_orange", bucket="detail")
            b.box((266.8, sy, 0.0), (0.22, 0.22, 3.8), "orb5_emi_amber", bucket="raw")
        b.pop_xform()

    # Armored radial spoke collar on inner rim (at R=154m, clear of Galleria interior!)
    for sy_s in (-1.0, +1.0):
        b.chamfer_box((156.5, sy_s * 14.5, 0.0), (8.0, 12.0, 13.0), cut=1.6, mat="orb5_slate_armor", bucket="shell")
    return b


def build_orb6_mega_hangar_rim_collar() -> orb5.OrbitalV5Builder:
    """12. Sleek True-360° Zero-G Aerospace Hangar Rim Approach Collar & Bulkhead Transition!
    Local origin `(0, 0, 0)` matches `orb4_capital_hangar_bay_64m` placed at `(-248, 0, -9)`:
      - Open space-facing hangar mouth at local `X = -32m` (`-280m` world)
      - East Galleria transition portal at local `X = +32m` (`-216m` world)
    Replaces boxy slab shrouds with swept beveled titanium/slate cheek fairings, aerodynamic flight-control
    visor, cantilevered 28m landing-approach truss rails with sequential cyan/amber runway chevrons,
    and a sculpted zero-G tapered ventral keel belly cowling!
    """
    b = orb5.OrbitalV5Builder("orb6_mega_hangar_rim_collar")

    # 1. Rear Hangar->Galleria Armored Transition Bulkhead (local X=+32.1m, frames Galleria 24x14m cleanly!)
    b.chamfer_box((+32.2, -16.8, 10.5), (1.8, 10.8, 20.6), cut=0.5, mat="orb5_slate_armor", bucket="shell")
    b.chamfer_box((+32.2, +16.8, 10.5), (1.8, 10.8, 20.6), cut=0.5, mat="orb5_slate_armor", bucket="shell")
    b.chamfer_box((+32.2,   0.0, 18.2), (1.8, 44.0,  7.4), cut=0.5, mat="orb5_slate_armor", bucket="shell")

    # 2. Swept Aerodynamic Outer Cheek Fairings blending Hangar into 530m Saucer Ring!
    for sy in (-1.0, +1.0):
        # Tapered swept loft cheek fairing from X=-10m (ring flank) forward to X=-38m (hangar lip)
        cheek_secs = [
            (-8.0,  sy * 28.5, 10.5, 4.2, 10.6),
            (-22.0, sy * 25.8, 10.2, 3.6, 10.8),
            (-32.5, sy * 22.8,  9.8, 3.0, 10.2),
            (-37.8, sy * 20.4,  9.4, 2.0,  8.6),
        ]
        rings = []
        for cx, cy, cz, hy, hz in cheek_secs:
            c = min(hy * 0.42, hz * 0.26)
            rings.append([
                (cx, cy - hy + c, cz - hz), (cx, cy + hy - c, cz - hz),
                (cx, cy + hy, cz - hz + c), (cx, cy + hy, cz + hz - c),
                (cx, cy + hy - c, cz + hz), (cx, cy - hy + c, cz + hz),
                (cx, cy - hy, cz + hz - c), (cx, cy - hy, cz - hz + c),
            ])
        b.loft_sections(rings, mat="orb5_slate_armor", bucket="smooth", cap_bottom=True, cap_top=True)

        # Brushed titanium rib inlays & corporate accent livery stripes on outer cheeks
        b.chamfer_box((-34.5, sy * 21.8, 10.0), (5.5, 1.4, 16.5), cut=0.45, mat="orb5_titanium_silver", bucket="frame")
        b.box((-36.5, sy * 20.5, 14.5), (4.2, 1.2, 1.3), "orb5_accent_orange", bucket="detail")
        b.box((-36.5, sy * 20.5,  5.2), (4.2, 1.2, 1.1), "orb5_ochre_livery", bucket="detail")
        # Crisp vertical ice-cyan & amber mouth alignment strips
        b.box((-38.2, sy * 18.6, 8.8), (0.45, 0.45, 14.2), "orb5_emi_cyan", bucket="raw")
        b.box((-38.4, sy * 19.8, 8.8), (0.35, 0.35, 11.8), "orb5_emi_amber", bucket="raw")

        # Cantilevered 28m Star Citizen Landing-Approach Guidance Truss Booms (`X = -32 -> -60m`)
        b.space_truss((-32.0, sy * 18.4, 1.8),  (-60.0, sy * 20.2, 1.8),  2.2, 2.0, n_bays=7, chord_r=0.17, mat="orb5_gunmetal_dark")
        b.space_truss((-32.0, sy * 18.4, 15.2), (-52.0, sy * 19.6, 15.2), 1.8, 1.8, n_bays=5, chord_r=0.15, mat="orb5_gunmetal_dark")
        # Cross-strut connecting lower & upper approach prongs at X=-48m
        b.space_truss((-48.0, sy * 19.4, 2.6),  (-48.0, sy * 19.4, 14.4), 1.4, 1.4, n_bays=3, chord_r=0.13, mat="orb5_titanium_silver")

        # Sequential illuminated runway lead-in strobe chevrons along the approach rails!
        for k in range(6):
            rx = -36.0 - k * 4.4
            em = "orb5_emi_cyan" if k % 2 == 0 else "orb5_emi_amber"
            b.chamfer_box((rx, sy * 18.6, 3.0), (1.8, 0.85, 0.72), cut=0.12, mat="orb5_titanium_silver", bucket="detail")
            b.box((rx, sy * 18.1, 3.0), (1.35, 0.38, 0.42), em, bucket="raw")
            if k < 4:
                b.box((rx, sy * 18.1, 14.1), (1.25, 0.36, 0.38), em, bucket="raw")
        b.antenna_mast((-60.0, sy * 20.2, 1.8), (-70.0, sy * 20.8, 1.8), r_base=0.28, r_tip=0.06, n_rings=2, add_strobe=True)

    # 3. Sculpted Overhead Aerodynamic Hangar Visor & Illuminated Bay Header (`Z = +16..+22m`)
    b.chamfer_box((-35.0, 0.0, 18.8), (11.5, 44.5, 4.8), cut=1.35, mat="orb5_slate_armor", bucket="shell")
    b.chamfer_box((-36.2, 0.0, 21.8), (8.2,  34.0, 2.2), cut=0.80, mat="orb5_titanium_silver", bucket="frame")
    b.box((-40.8, 0.0, 19.0), (0.45, 30.0, 0.85), "orb5_accent_orange", bucket="detail")
    b.box((-40.9, 0.0, 16.8), (0.35, 34.0, 0.38), "orb5_emi_cyan", bucket="raw")
    # Overhead ATC observation slit windows integrated into visor brow
    b.box((-40.4, 0.0, 21.8), (0.30, 22.0, 0.95), "orb5_obsidian_shutter", bucket="raw")
    b.box((-40.55, 0.0, 21.8), (0.14, 18.0, 0.34), "orb5_emi_warm", bucket="raw")
    # Aviation strobe pods on dorsal visor corners
    for sy_b in (-18.0, 0.0, +18.0):
        b.cylinder((-37.0, sy_b, 23.2), 0.45, 1.2, "orb5_gunmetal_dark", segs=12)
        b.sphere((-37.0, sy_b, 23.95), 0.28, "orb5_emi_red", u_segs=10, v_segs=8, bucket="raw")

    # 4. Crisp Flight-Deck Entry Threshold Lip & Tapered Zero-G Ventral Belly Keel Cowling!
    b.chamfer_box((-35.0, 0.0, -0.7), (9.5, 43.0, 2.2), cut=0.65, mat="orb5_slate_armor", bucket="shell")
    b.box((-39.6, 0.0, +0.35), (0.65, 34.0, 0.28), "orb5_emi_amber", bucket="raw")
    b.chamfer_box((-22.0, 0.0, -3.2), (38.0, 46.0, 4.4), cut=2.2, mat="orb5_teal_slate_hull", bucket="shell")
    b.chamfer_box((-20.0, 0.0, -6.2), (26.0, 34.0, 3.2), cut=1.8, mat="orb5_gunmetal_dark", bucket="shell")
    for sy_k in (-16.0, -8.0, 0.0, +8.0, +16.0):
        b.box((-22.0, sy_k, -5.6), (30.0, 1.35, 2.0), "orb5_titanium_silver", bucket="frame")
    for sy_t in (-12.5, +12.5):
        b.cylinder((-34.0, sy_t, -4.0), 1.55, 2.6, "orb5_gunmetal_dark", segs=18, rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((-35.4, sy_t, -4.0), 1.42, 1.08, 0.45, "orb5_emi_cyan", segs=18, rot=(0.0, math.pi * 0.5, 0.0), bucket="raw")
    return b


ORB6_MODULES: list[dict[str, Any]] = [
    {"id": "orb6_mega_ring_arc_90deg",               "builder": build_orb6_mega_ring_arc_90deg,               "category": "Megascale 530m Flat Ring"},
    {"id": "orb6_mega_ring_endcap_bulkhead",         "builder": build_orb6_mega_ring_endcap_bulkhead,         "category": "Megascale C-Ring Endcap"},
    {"id": "orb6_mega_rim_nacelle_pod",              "builder": build_orb6_mega_rim_nacelle_pod,              "category": "Megascale Rim Nacelle Pod"},
    {"id": "orb6_mega_central_axle_hub",             "builder": build_orb6_mega_central_axle_hub,             "category": "Megascale Central Hub Axle"},
    {"id": "orb6_mega_spoke_truss_125m",             "builder": build_orb6_mega_spoke_truss_125m,             "category": "Megascale 125m Spoke Truss"},
    {"id": "orb6_mega_twin_blade_spire_340m",        "builder": build_orb6_mega_twin_blade_spire_340m,        "category": "Megascale 340m Twin Blades"},
    {"id": "orb6_mega_ventral_tank_spire_420m",      "builder": build_orb6_mega_ventral_tank_spire_420m,      "category": "Megascale 420m Cryo Keel"},
    {"id": "orb6_mega_axial_cargo_boom_440m",        "builder": build_orb6_mega_axial_cargo_boom_440m,        "category": "Megascale 440m Cargo Boom"},
    {"id": "orb6_mega_parallel_hangar_wings_260m",   "builder": build_orb6_mega_parallel_hangar_wings_260m,   "category": "Megascale 260m Hangar Wings"},
    {"id": "orb6_mega_outrigger_arm_240m",           "builder": build_orb6_mega_outrigger_arm_240m,           "category": "Megascale 240m Outrigger"},
    {"id": "orb6_mega_ring_arc_90deg_hangar_cutout", "builder": build_orb6_mega_ring_arc_90deg_hangar_cutout, "category": "Megascale Ring Hangar Cutout"},
    {"id": "orb6_mega_hangar_rim_collar",            "builder": build_orb6_mega_hangar_rim_collar,            "category": "Megascale Hangar Rim Collar"},
]


def export_all_orb6(out_dir: str = ORB6_OUT_DIR) -> dict[str, Any]:
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    records: list[dict[str, Any]] = []
    total_tris = 0

    for idx, entry in enumerate(ORB6_MODULES, 1):
        mid = entry["id"]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mats = orb5.build_orb5_materials()
        b = entry["builder"]()
        obj, meta = b.finalize(mats, ground_snap=False)
        glb_path = os.path.join(out_dir, f"{mid}.glb")
        export_glb(obj, glb_path)
        total_tris += meta["tris"]
        records.append({"index": idx, "id": mid, "category": entry["category"], "zero_g_360": True, "glb": f"{mid}.glb", **meta})
        print(f"[orb6_mega] {idx:02d}/{len(ORB6_MODULES)} {mid:38s} | {meta['tris']:7,d} tris | size={meta['size_m']} | mats={len(meta['materials'])}")

    manifest = {
        "library": "SpaceGame_Orbital_Station_Grand_Megascale_ZeroG_Kit_v6",
        "version": "6.0",
        "ring_diameter_m": RING_R_OUT * 2.0,
        "module_count": len(records),
        "total_unique_tris": total_tris,
        "build_time_s": round(time.time() - t0, 2),
        "modules": records,
    }
    mf_path = os.path.join(out_dir, "orbital_v6_megascale_kit_manifest.json")
    with open(mf_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[orb6_mega] Exported {len(records)} megascale modules ({total_tris:,d} tris) in {manifest['build_time_s']}s")
    return manifest


if __name__ == "__main__":
    export_all_orb6()
