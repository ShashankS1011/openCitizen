"""Tier-1 Modular Civic & Skyscraper Atomic Component Library (30 Snappable Parts).

Architectural Snap System:
  - BAY_W   = 8.0 m  (2 x GRID_M horizontal facade / podium / colonnade module)
  - PIER_W  = 4.0 m  (1 x GRID_M corner pier / structural exoskeleton module)
  - STORY_H = 3.6 m  (1 x GRID_H single floor / mechanical belt height)
  - TIER_H  = 7.2 m  (2 x GRID_H double-height skyscraper / lobby module)

ZERO monolithic buildings exist in this file. Every building, spire, dome, skywalk,
hangar, and walkable concourse is assembled in `city_composer.py` purely by instancing
these 30 Tier-1 components alongside Pillar 2A `atomic.py` parts.

Categories (30 components):
  1. Street & Podium Kit (7):
       cc_plaza_plinth_8m, cc_lobby_arch_bay, cc_colonnade_bay, cc_civic_stair_wide,
       cc_skywalk_span, cc_viaduct_pylon, cc_viaduct_deck
  2. Tower Structural & Facade Kit (11):
       cc_pier_fin_white, cc_pier_buttress_dark, cc_pier_glass_lift,
       cc_facade_curtain_fin, cc_facade_louver_horiz, cc_facade_armored_bay,
       cc_facade_balcony_bay, cc_mech_collar_belt, cc_setback_ledge,
       cc_hangar_portal_bay, cc_hangar_wall_bay
  3. Tower Crowns, Roofs & Dome Kit (7):
       cc_crown_sovereign_fin, cc_crown_blade_slope, cc_crown_obs_ring,
       cc_crown_spire_mast, cc_crown_helipad_deck, cc_dome_rib_sector,
       cc_dome_apex_oculus
  4. Walkable Civic Interior Kit (5):
       cc_int_lobby_vault_rib, cc_int_holo_monolith, cc_int_mezzanine_balcony,
       cc_int_planter_bench, cc_int_atrium_column
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from typing import Callable, Dict, Tuple

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
_PROJECT_ROOT = os.path.dirname(os.path.dirname(_PARENT_DIR))
for _p in (_THIS_DIR, _PARENT_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

from loc_kit.geom import (  # noqa: E402
    GRID_H,
    GRID_M,
    MATERIAL_SPECS,
    KitBuilder,
    clear_scene,
    export_glb,
)

CITY_MOD_OUT_DIR = os.path.join(_PROJECT_ROOT, "SourceAssets", "generated", "loc_kit", "city_modular")

BAY_W = 8.0        # Standard horizontal facade / colonnade module (2 * GRID_M)
PIER_W = 4.0       # Corner exoskeleton pier module (1 * GRID_M)
STORY_H = GRID_H   # 3.6 m single storey / mechanical collar height
TIER_H = 7.2       # 7.2 m double-height tower & civic podium tier
HANGAR_H = 10.8    # 10.8 m triple-height spaceport hangar bay
DOME_R = 18.0      # 18.0 m radius -> 36.0 m diameter modular geodesic dome
DOME_H = 14.5      # 14.5 m dome crown height

CITY_COMPONENTS: Dict[str, dict] = {}


def city_component(category: str, label: str, description: str) -> Callable:
    """Registers a Tier-1 modular city component builder."""
    def deco(fn: Callable) -> Callable:
        CITY_COMPONENTS[fn.__name__] = {
            "name": fn.__name__,
            "category": category,
            "label": label,
            "description": description,
            "build": fn,
        }
        return fn
    return deco


def _facade_sockets(kb: KitBuilder, width: float = BAY_W, height: float = TIER_H) -> None:
    hw = width * 0.5
    kb.add_socket("bay_left",   (-hw, 0.0, 0.0),         (-1, 0, 0), "bay_edge")
    kb.add_socket("bay_right",  ( hw, 0.0, 0.0),         ( 1, 0, 0), "bay_edge")
    kb.add_socket("bay_bottom", (0.0, 0.0, 0.0),         (0, 0, -1), "tier")
    kb.add_socket("bay_top",    (0.0, 0.0, height),      (0, 0,  1), "tier")
    kb.add_socket("bay_front",  (0.0, 0.9, height * 0.5), (0, 1, 0), "exterior")


# ==============================================================================================
# CATEGORY 1: STREET & PODIUM KIT (7 PARTS)
# ==============================================================================================

@city_component(
    "Street & Podium",
    "Plaza Foundation Plinth",
    "8x8m battered terraced civic plinth with -4m retaining skirt, curb & drain grates",
)
def cc_plaza_plinth_8m(kb: KitBuilder) -> None:
    hw = BAY_W * 0.5  # 4.0 m
    skirt_z = -4.0

    # Deep battered concrete retaining skirt (-4.0 to -0.45 m) for uneven planetary terrain
    r_bot = [
        (-hw - 0.35, -hw - 0.35, skirt_z),
        ( hw + 0.35, -hw - 0.35, skirt_z),
        ( hw + 0.35,  hw + 0.35, skirt_z),
        (-hw - 0.35,  hw + 0.35, skirt_z),
    ]
    r_top = [
        (-hw, -hw, -0.42),
        ( hw, -hw, -0.42),
        ( hw,  hw, -0.42),
        (-hw,  hw, -0.42),
    ]
    kb.loft_rings([r_bot, r_top], mat="loc_concrete_deck", bucket="chunky")

    # Recessed dark-metal architectural shadow reveal collar around upper perimeter
    kb.box(-hw + 0.06, -hw + 0.06, -0.44, hw - 0.06, hw - 0.06, -0.22, "loc_dark_metal", bucket="frame")

    # Crisp overhanging chamfered aerospace white coping collar (top Z = -0.02)
    kb.box(-hw - 0.04, -hw - 0.04, -0.24, hw + 0.04, hw + 0.04, -0.04, "loc_white_cladding", bucket="plate")

    # 2x2 bevelled large-format civic terrazzo/concrete paving slabs (walkable top Z = 0.0)
    gap = 0.06
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            x0, x1 = (gap, hw - 0.28) if sx > 0 else (-hw + 0.28, -gap)
            y0, y1 = (gap, hw - 0.28) if sy > 0 else (-hw + 0.28, -gap)
            kb.box(x0, y0, -0.06, x1, y1, 0.0, "loc_concrete_deck", bucket="plate")

    # Recessed perimeter stormwater drainage curb channels (trim band 6: grating)
    for sy in (-1.0, 1.0):
        yc = sy * (hw - 0.16)
        kb.box(-hw + 0.24, yc - 0.10, -0.055, hw - 0.24, yc + 0.10, -0.008, "loc_trim_arch", bucket="fine", trim_band=6)
    for sx in (-1.0, 1.0):
        xc = sx * (hw - 0.16)
        kb.box(xc - 0.10, -hw + 0.24, -0.055, xc + 0.10, hw - 0.24, -0.008, "loc_trim_arch", bucket="fine", trim_band=6)

    # Flush recessed metallic cross expansion strips & subtle under-lip cyan wash
    kb.box(-hw + 0.28, -gap, -0.04, hw - 0.28, gap, -0.005, "loc_dark_metal", bucket="fine")
    kb.box(-gap, -hw + 0.28, -0.04, gap, hw - 0.28, -0.005, "loc_dark_metal", bucket="fine")
    for sy in (-1.0, 1.0):
        kb.box(-hw + 0.35, sy * (hw + 0.025) - 0.02, -0.34, hw - 0.35, sy * (hw + 0.025) + 0.02, -0.27, "loc_emissive_cyan", bucket="raw")

    # Sculpted vertical retaining buttress ribs on lower skirt
    for rx in (-2.4, 0.0, 2.4):
        for sy in (-1.0, 1.0):
            y_in = sy * (hw - 0.05)
            y_out = sy * (hw + 0.34)
            ya, yb = min(y_in, y_out), max(y_in, y_out)
            kb.box(rx - 0.22, ya, skirt_z, rx + 0.22, yb, -0.44, "loc_concrete_deck", bucket="chunky")

    kb.add_collider_box(-hw, -hw, skirt_z, hw, hw, 0.0)
    kb.add_socket("top_center", (0.0, 0.0, 0.0), (0, 0, 1), "plaza")
    for sname, pos, nrm in (
        ("edge_n", (0,  hw, 0), (0,  1, 0)),
        ("edge_s", (0, -hw, 0), (0, -1, 0)),
        ("edge_e", ( hw, 0, 0), ( 1, 0, 0)),
        ("edge_w", (-hw, 0, 0), (-1, 0, 0)),
    ):
        kb.add_socket(sname, pos, nrm, "plinth_edge")


@city_component(
    "Street & Podium",
    "Grand Lobby Arch Bay",
    "8x7.2m double-height vaulted glazed entrance arch with chamfered exoskeleton & canopy",
)
def cc_lobby_arch_bay(kb: KitBuilder) -> None:
    hw = BAY_W * 0.5   # 4.0 m
    H = TIER_H         # 7.2 m
    arch_w = 2.65      # 5.3 m grand open arch width
    door_w = 1.60      # 3.2 m clear automatic walkable entry
    door_h = 3.05

    # Heavy chamfered outer exoskeleton portal piers (left & right, full 7.2 m height)
    for sx in (-1.0, 1.0):
        xa = sx * arch_w
        xb = sx * hw
        x0, x1 = min(xa, xb), max(xa, xb)
        kb.box(x0, -0.85, 0.0, x1, 0.72, H, "loc_white_cladding", bucket="plate")
        # Battered dark-titanium base plinth kick
        kb.box(x0 - 0.04, -0.88, 0.0, x1 + 0.04, 0.88, 0.65, "loc_dark_metal", bucket="chunky")
        # Projecting angled sculptural outer fin on each pier
        f0 = sx * (hw - 0.56)
        f1 = sx * (hw - 0.08)
        fx0, fx1 = min(f0, f1), max(f0, f1)
        kb.prism_yz([
            (0.60, 0.65), (1.28, 0.90), (1.36, H - 0.55), (0.72, H), (0.60, H),
        ], fx0, fx1, "loc_white_cladding", bucket="plate")
        # Vertical cyan welcome accent strip inlaid in inner pier jamb
        j_x = sx * (arch_w + 0.14)
        kb.box(j_x - 0.045, 0.66, 0.85, j_x + 0.045, 0.78, H - 1.10, "loc_emissive_cyan", bucket="raw")

    # Sweeping faceted vault arch header spanning between the two piers (Z = 5.4 to 7.2 m)
    kb.prism_xz([
        (-arch_w - 0.08, 4.95), (-arch_w + 0.85, 6.08), (arch_w - 0.85, 6.08), (arch_w + 0.08, 4.95),
        (arch_w + 0.08, H), (-arch_w - 0.08, H),
    ], -0.85, 0.92, "loc_white_cladding", bucket="plate")
    # Dark structural inner vault soffit & ribs
    kb.prism_xz([
        (-arch_w - 0.02, 4.78), (-arch_w + 0.85, 5.90), (arch_w - 0.85, 5.90), (arch_w + 0.02, 4.78),
        (arch_w + 0.02, 5.05), (arch_w - 0.80, 6.12), (-arch_w + 0.80, 6.12), (-arch_w - 0.02, 5.05),
    ], -0.82, 0.96, "loc_dark_metal", bucket="frame")

    # Grand cantilevered aerodynamic entrance rain canopy at Z = 3.35 m (projects out to Y = +2.35 m!)
    kb.prism_yz([
        (-0.35, 3.25), (2.35, 3.42), (2.35, 3.68), (1.90, 3.92), (-0.35, 3.92),
    ], -arch_w - 0.55, arch_w + 0.55, "loc_white_cladding", bucket="plate")
    kb.box(-arch_w - 0.45, 0.35, 3.22, arch_w + 0.45, 2.25, 3.32, "loc_dark_metal", bucket="frame")
    # Twin warm LED soffit light troughs under canopy + glowing front directory fascia
    for ly in (0.95, 1.75):
        kb.box(-arch_w + 0.25, ly - 0.10, 3.19, arch_w - 0.25, ly + 0.10, 3.24, "loc_emissive_warm", bucket="raw")
    kb.box(-2.25, 2.33, 3.48, 2.25, 2.40, 3.64, "loc_emissive_cyan", bucket="raw")
    # Angled tension tie-rods suspending canopy from upper piers
    for sx in (-1.0, 1.0):
        kb.cylinder((sx * (arch_w + 0.22), 0.78, 5.65), (sx * (arch_w + 0.22), 2.02, 3.82), 0.045, 0.045, 10, "loc_industrial_steel", bucket="fine")

    # Recessed upper glazed arch transom with vertical structural mullions (Z = 3.92 to 6.08)
    kb.box(-arch_w + 0.04, -0.22, 3.90, arch_w - 0.04, -0.14, 6.02, "loc_glass_clear", bucket="raw")
    for mx in (-1.75, -0.88, 0.0, 0.88, 1.75):
        kb.box(mx - 0.055, -0.30, 3.90, mx + 0.055, -0.04, 6.04, "loc_dark_metal", bucket="frame")
    kb.box(-arch_w, -0.32, 4.92, arch_w, -0.02, 5.04, "loc_dark_metal", bucket="frame")

    # Ground-level glass vestibule side sidelights + open automatic glass sliding door frames
    for sx in (-1.0, 1.0):
        xa = sx * door_w
        xb = sx * arch_w
        x0, x1 = min(xa, xb), max(xa, xb)
        kb.box(x0, -0.22, 0.14, x1, -0.15, 3.22, "loc_glass_clear", bucket="raw")
        kb.box(x0, -0.28, 0.0, x1, -0.08, 0.16, "loc_dark_metal", bucket="frame")
        # Door jamb post + retracted glass door leaf
        kb.box(xa - 0.08, -0.34, 0.0, xa + 0.08, 0.04, 3.25, "loc_dark_metal", bucket="frame")
        leaf_x0 = xa - sx * 0.28
        lx0, lx1 = min(xa, leaf_x0), max(xa, leaf_x0)
        kb.box(lx0, -0.16, 0.04, lx1, -0.10, door_h, "loc_glass_clear", bucket="raw")
        kb.box(lx0, -0.18, 0.04, lx1, -0.08, 0.14, "loc_trim_arch", bucket="fine", trim_band=5)
    # Brushed titanium entry threshold mat
    kb.box(-door_w - 0.15, -0.65, 0.0, door_w + 0.15, 0.55, 0.04, "loc_trim_arch", bucket="fine", trim_band=6)

    # Walkable collision leaves clear central doorway!
    kb.add_collider_box(-hw, -0.85, 0.0, -door_w, 0.85, H)
    kb.add_collider_box(door_w, -0.85, 0.0, hw, 0.85, H)
    kb.add_collider_box(-door_w, -0.85, door_h, door_w, 0.85, H)
    _facade_sockets(kb, BAY_W, H)
    kb.add_socket("lobby_entry", (0.0, 0.0, 0.0), (0, 1, 0), "doorway")


@city_component(
    "Street & Podium",
    "Civic Colonnade Arcade",
    "8x7.2m sculpted civic colonnade arcade with recessed glass storefront & lit soffit",
)
def cc_colonnade_bay(kb: KitBuilder) -> None:
    hw = BAY_W * 0.5  # 4.0 m
    H = TIER_H        # 7.2 m

    # Deep recessed ground + mezzanine glass storefront backing wall (Y = -0.85 m)
    kb.box(-hw, -0.92, 0.0, hw, -0.62, 0.52, "loc_concrete_deck", bucket="chunky")
    kb.box(-hw, -0.84, 0.52, hw, -0.74, 3.45, "loc_curtain_glass", bucket="raw")
    kb.box(-hw, -0.84, 3.85, hw, -0.74, H - 0.35, "loc_curtain_glass", bucket="raw")
    kb.box(-hw, -0.92, 3.42, hw, -0.58, 3.88, "loc_dark_metal", bucket="frame")
    kb.box(-hw, -0.92, H - 0.38, hw, -0.55, H, "loc_dark_metal", bucket="frame")
    for mx in (-3.0, -1.5, 0.0, 1.5, 3.0):
        kb.box(mx - 0.06, -0.88, 0.50, mx + 0.06, -0.64, H - 0.35, "loc_dark_metal", bucket="frame")

    # Walkable recessed arcade floor slab (Z = 0.0 to -0.12)
    kb.box(-hw, -0.90, -0.14, hw, 1.45, 0.0, "loc_interior_finish", bucket="plate")

    # Twin sculpted cantilevered colonnade exoskeleton columns at X = +/- 3.55 m
    for sx in (-1.0, 1.0):
        xc = sx * 3.55
        # Flared concrete/titanium column base
        kb.chamfer_box(xc - 0.44, 0.65, 0.0, xc + 0.44, 1.52, 0.72, 0.10, "loc_dark_metal", bucket="chunky")
        # Sculpted tapered aerospace white column shaft rising to arcade entablature
        kb.prism_yz([
            (0.76, 0.70), (1.42, 0.70), (1.62, 5.45), (0.68, 5.45),
        ], xc - 0.38, xc + 0.38, "loc_white_cladding", bucket="plate")
        # Dark recessed inner structural spine & vertical warm light inlay
        kb.box(xc - 0.14, 0.60, 0.72, xc + 0.14, 0.80, 5.55, "loc_dark_metal", bucket="frame")
        kb.box(xc - 0.04, 0.56, 1.15, xc + 0.04, 0.64, 5.10, "loc_emissive_warm", bucket="raw")

    # Sculpted overhanging arcade fascia & chamfered arch soffit (Z = 5.45 to 7.2 m)
    kb.prism_xz([
        (-hw, 5.20), (-3.15, 5.20), (-2.35, 5.88), (2.35, 5.88), (3.15, 5.20), (hw, 5.20),
        (hw, H), (-hw, H),
    ], 0.62, 1.64, "loc_white_cladding", bucket="plate")
    # Deep coffered arcade ceiling spanning from storefront (-0.85) to outer beam (+1.50)
    kb.box(-hw, -0.88, 5.88, hw, 1.56, H - 0.12, "loc_dark_metal", bucket="frame")
    kb.box(-hw, -0.88, H - 0.16, hw, 1.68, H, "loc_white_cladding", bucket="plate")

    # Illuminated warm soffit ceiling coffers + cyan exterior signage strip
    for cx in (-2.2, 0.0, 2.2):
        kb.box(cx - 0.72, -0.15, 5.84, cx + 0.72, 0.65, 5.92, "loc_emissive_warm", bucket="raw")
    kb.box(-3.10, 1.62, 6.28, 3.10, 1.70, 6.46, "loc_emissive_cyan", bucket="raw")
    # Upper spandrel louver panel on fascia
    kb.box(-2.85, 1.58, 6.62, 2.85, 1.68, 6.96, "loc_trim_arch", bucket="frame", trim_band=1)

    kb.add_collider_box(-hw, -0.92, 0.0, hw, -0.58, H)
    for sx in (-1.0, 1.0):
        xc = sx * 3.55
        kb.add_collider_box(xc - 0.44, 0.65, 0.0, xc + 0.44, 1.56, H)
    _facade_sockets(kb, BAY_W, H)


@city_component(
    "Street & Podium",
    "Grand Civic Plaza Staircase",
    "8x6.4m grand stepped civic staircase (3.6m rise) with glass balustrades & lit risers",
)
def cc_civic_stair_wide(kb: KitBuilder) -> None:
    hw = BAY_W * 0.5  # 4.0 m
    rise = STORY_H    # 3.6 m
    y_bot = -3.20     # Bottom of stairs at +Y? Let's climb from +Y (street, Z=0) up to -Y (plaza, Z=3.6)!
    # Climb from y = +3.2 (Z=0) up to y = -3.2 (Z=3.6) so exterior approach is from +Y
    n_steps = 16
    run_total = 5.40
    y_start = 3.00    # First step nose
    y_end = y_start - run_total  # -2.40 (top landing extends -2.40 to -3.20)
    step_run = run_total / n_steps
    step_rise = rise / n_steps

    # Solid sloped concrete stair carriage beneath treads
    kb.prism_yz([
        (-3.20, 0.0), (3.20, 0.0), (3.20, 0.16), (y_start, 0.24),
        (y_end, rise - 0.12), (-3.20, rise - 0.12), (-3.20, rise),
    ], -hw + 0.42, hw - 0.42, "loc_concrete_deck", bucket="chunky")

    # 16 individual bevelled architectural stone treads with inset warm LED riser strips
    for i in range(n_steps):
        yf = y_start - i * step_run
        yb = yf - step_run - 0.04
        zt = (i + 1) * step_rise
        kb.box(-hw + 0.44, yb, zt - 0.08, hw - 0.44, yf, zt, "loc_interior_finish", bucket="plate")
        if i % 2 == 0:
            kb.box(-hw + 0.62, yf - 0.02, zt - 0.075, hw - 0.62, yf + 0.015, zt - 0.035, "loc_emissive_warm", bucket="raw")

    # Top landing terrace slab (-3.20 to -2.40, Z = 3.60)
    kb.box(-hw + 0.42, -3.20, rise - 0.24, hw - 0.42, y_end + 0.04, rise, "loc_concrete_deck", bucket="plate")

    # Heavy chamfered architectural stepped side cheek walls (left & right)
    for sx in (-1.0, 1.0):
        x_in = sx * (hw - 0.44)
        x_out = sx * hw
        x0, x1 = min(x_in, x_out), max(x_in, x_out)
        kb.prism_yz([
            (-3.20, 0.0), (3.20, 0.0), (3.20, 0.72), (y_end, rise + 0.48), (-3.20, rise + 0.48),
        ], x0, x1, "loc_white_cladding", bucket="chunky")
        # Dark anodized top cap on cheek wall + glass wind-screen balustrade
        kb.prism_yz([
            (3.16, 0.70), (y_end, rise + 0.46), (-3.16, rise + 0.46),
            (-3.16, rise + 0.56), (y_end, rise + 0.56), (3.16, 0.80),
        ], x0 - 0.02, x1 + 0.02, "loc_dark_metal", bucket="frame")
        gx = sx * (hw - 0.22)
        kb.prism_yz([
            (3.05, 0.80), (y_end, rise + 0.56), (-3.05, rise + 0.56),
            (-3.05, rise + 1.18), (y_end, rise + 1.18), (3.05, 1.42),
        ], gx - 0.018, gx + 0.018, "loc_glass_clear", bucket="raw")
        kb.cylinder((gx, 3.05, 1.42), (gx, y_end, rise + 1.18), 0.032, 0.032, 10, "loc_trim_arch", bucket="fine", trim_band=5)
        kb.cylinder((gx, y_end, rise + 1.18), (gx, -3.05, rise + 1.18), 0.032, 0.032, 10, "loc_trim_arch", bucket="fine", trim_band=5)

    # Central brushed titanium divider handrail
    for py, pz in ((2.90, 0.15), (0.30, 1.80), (y_end, rise)):
        kb.cylinder((0.0, py, pz), (0.0, py, pz + 1.02), 0.032, 0.032, 10, "loc_dark_metal", bucket="fine")
    kb.cylinder((0.0, 2.90, 1.17), (0.0, y_end, rise + 1.02), 0.036, 0.036, 10, "loc_trim_arch", bucket="fine", trim_band=5)

    kb.add_collider_prism_yz([
        (-3.20, 0.0), (3.20, 0.0), (y_end, rise), (-3.20, rise),
    ], -hw, hw, tag="stairs")
    kb.add_socket("stair_bottom", (0.0,  3.20, 0.0),  (0,  1, 0), "plaza")
    kb.add_socket("stair_top",    (0.0, -3.20, rise), (0, -1, 0), "plaza")


@city_component(
    "Street & Podium",
    "Glazed Skywalk Bridge Span",
    "16m enclosed panoramic glazed pedestrian skybridge truss connecting towers mid-air",
)
def cc_skywalk_span(kb: KitBuilder) -> None:
    hl = 8.0   # 16.0 m span along X [-8, +8]
    hw = 2.35  # 4.7 m wide enclosed bridge
    h_ceil = 3.85

    # Underslung tapered structural box-truss belly (Z = -1.45 at center, tapering to -0.65 at ends)
    kb.prism_xz([
        (-hl, -0.65), (-hl + 2.4, -1.38), (hl - 2.4, -1.38), (hl, -0.65),
        (hl, -0.18), (-hl, -0.18),
    ], -hw + 0.35, hw - 0.35, "loc_dark_metal", bucket="chunky")

    # Side Warren truss diagonal web struts visible along lower belly
    for sy in (-1.0, 1.0):
        yc = sy * (hw - 0.16)
        kb.box(-hl, yc - 0.10, -0.32, hl, yc + 0.10, -0.04, "loc_industrial_steel", bucket="frame")
        kb.box(-hl + 2.2, yc - 0.08, -1.36, hl - 2.2, yc + 0.08, -1.20, "loc_industrial_steel", bucket="frame")
        for i in range(8):
            xa = -hl + 1.6 + i * 1.6
            xb = xa + 1.6
            za = -1.26 if (i % 2 == 0) else -0.22
            zb = -0.22 if (i % 2 == 0) else -1.26
            kb.cylinder((xa, yc, za), (xb, yc, zb), 0.065, 0.065, 8, "loc_dark_metal", bucket="frame")
        # Illuminated cyan navigation guide strip along lower deck fascia
        kb.box(-hl + 0.3, sy * (hw + 0.04) - 0.02, -0.20, hl - 0.3, sy * (hw + 0.04) + 0.02, -0.09, "loc_emissive_cyan", bucket="raw")

    # Walkable interior concourse deck (Z = 0.0) & sculpted exterior deck apron
    kb.box(-hl, -hw - 0.04, -0.22, hl, hw + 0.04, 0.0, "loc_white_cladding", bucket="plate")
    kb.box(-hl, -hw + 0.30, -0.03, hl, hw - 0.30, 0.015, "loc_interior_finish", bucket="plate")
    # Inset warm pedestrian walkway guide strips on floor
    for sy in (-1.0, 1.0):
        kb.box(-hl + 0.2, sy * 1.45 - 0.05, 0.005, hl - 0.2, sy * 1.45 + 0.05, 0.022, "loc_emissive_warm", bucket="raw")

    # 7 sweeping chamfered aerospace white exoskeleton arch ribs along the 16 m span
    for i in range(7):
        rx = -hl + 0.35 + i * ((2.0 * hl - 0.70) / 6.0)
        # Left & right sloped side rib legs
        for sy in (-1.0, 1.0):
            kb.prism_yz([
                (sy * (hw + 0.08), -0.22), (sy * (hw + 0.26), 1.65),
                (sy * (hw - 0.05), h_ceil + 0.28), (sy * (hw - 0.42), h_ceil + 0.28),
                (sy * (hw - 0.14), 1.65), (sy * (hw - 0.24), -0.22),
            ], rx - 0.20, rx + 0.20, "loc_white_cladding", bucket="plate")
        # Top arch bridge connecting left & right rib
        kb.box(rx - 0.20, -hw + 0.05, h_ceil - 0.10, rx + 0.20, hw - 0.05, h_ceil + 0.34, "loc_white_cladding", bucket="plate")

    # Continuous roof spine + acoustic ceiling + warm interior ceiling cove LEDs
    kb.box(-hl, -hw + 0.28, h_ceil - 0.04, hl, hw - 0.28, h_ceil + 0.22, "loc_dark_metal", bucket="frame")
    kb.box(-hl, -1.25, h_ceil + 0.18, hl, 1.25, h_ceil + 0.36, "loc_white_cladding", bucket="plate")
    for sy in (-1.0, 1.0):
        kb.box(-hl + 0.25, sy * 1.05 - 0.09, h_ceil - 0.08, hl - 0.25, sy * 1.05 + 0.09, h_ceil - 0.02, "loc_emissive_warm", bucket="raw")

    # Panoramic sloped clear glass side walls + waist-height safety handrail
    for sy in (-1.0, 1.0):
        kb.prism_yz([
            (sy * (hw - 0.04), 0.18), (sy * (hw + 0.08), 1.65), (sy * (hw - 0.18), h_ceil - 0.04),
            (sy * (hw - 0.22), h_ceil - 0.04), (sy * (hw + 0.04), 1.65), (sy * (hw - 0.08), 0.18),
        ], -hl + 0.12, hl - 0.12, "loc_glass_clear", bucket="raw")
        kb.cylinder((-hl, sy * (hw - 0.22), 1.05), (hl, sy * (hw - 0.22), 1.05), 0.032, 0.032, 8, "loc_trim_arch", bucket="fine", trim_band=5)

    # Heavy end docking collars at X = -8 and X = +8 for crisp snap into tower facades
    for sx in (-1.0, 1.0):
        x0 = sx * hl - (0.36 if sx > 0 else 0.0)
        x1 = sx * hl + (0.0 if sx > 0 else 0.36)
        kb.box(x0, -hw - 0.14, -0.30, x1, hw + 0.14, h_ceil + 0.42, "loc_dark_metal", bucket="chunky")

    kb.add_collider_box(-hl, -hw, -0.35, hl, hw, 0.02, tag="floor")
    kb.add_collider_box(-hl, -hw - 0.10, 0.0, hl, -hw + 0.15, h_ceil)
    kb.add_collider_box(-hl, hw - 0.15, 0.0, hl, hw + 0.10, h_ceil)
    kb.add_socket("dock_west", (-hl, 0.0, 0.0), (-1, 0, 0), "skywalk")
    kb.add_socket("dock_east", ( hl, 0.0, 0.0), ( 1, 0, 0), "skywalk")


@city_component(
    "Street & Podium",
    "Maglev Viaduct Y-Pylon",
    "Sculpted cantilevered Y-pylon (-4m footing to 10m deck saddle) for transit guideways",
)
def cc_viaduct_pylon(kb: KitBuilder) -> None:
    # Deep concrete foundation footing (-4.0 to 0.6 m)
    kb.chamfer_box(-1.85, -1.65, -4.0, 1.85, 1.65, 0.65, 0.35, "loc_concrete_deck", bucket="chunky")
    kb.chamfer_box(-1.55, -1.35, 0.65, 1.55, 1.35, 1.45, 0.28, "loc_dark_metal", bucket="chunky")

    # Tapered sculptural central column shaft (Z = 1.45 to 5.8 m)
    r0 = [(-1.25, -1.05, 1.45), (1.25, -1.05, 1.45), (1.25, 1.05, 1.45), (-1.25, 1.05, 1.45)]
    r1 = [(-0.98, -0.92, 5.80), (0.98, -0.92, 5.80), (0.98, 0.92, 5.80), (-0.98, 0.92, 5.80)]
    kb.loft_rings([r0, r1], mat="loc_white_cladding", bucket="plate")

    # Vertical structural rib fins & cyan telemetry slot on +/-X and +/-Y faces
    for sy in (-1.0, 1.0):
        kb.box(-0.26, sy * 0.95 - 0.12, 1.65, 0.26, sy * 0.95 + 0.12, 5.75, "loc_dark_metal", bucket="frame")
        kb.box(-0.07, sy * 1.08 - 0.02, 1.85, 0.07, sy * 1.08 + 0.02, 5.45, "loc_emissive_cyan", bucket="raw")

    # Twin sweeping cantilevered Y-arms cradling the 7.2m-wide guideway deck at Z = 10.0 m
    for sy in (-1.0, 1.0):
        kb.prism_yz([
            (0.0, 5.45), (sy * 0.95, 5.45), (sy * 3.10, 9.45),
            (sy * 3.10, 10.0), (sy * 1.65, 10.0), (0.0, 7.60),
        ], -0.88, 0.88, "loc_white_cladding", bucket="plate")
        # Inner steel web stiffener plate
        kb.prism_yz([
            (sy * 0.55, 6.20), (sy * 2.55, 9.45), (sy * 2.15, 9.55), (sy * 0.25, 6.60),
        ], -0.96, 0.96, "loc_dark_metal", bucket="frame")

    # Top transverse girder saddle & twin bolted elastomeric bearing pads at Z = 10.0 m
    kb.box(-1.05, -3.15, 9.38, 1.05, 3.15, 9.96, "loc_dark_metal", bucket="chunky")
    for sy in (-2.05, 2.05):
        kb.box(-0.85, sy - 0.52, 9.94, 0.85, sy + 0.52, 10.12, "loc_industrial_steel", bucket="frame")

    kb.add_collider_box(-1.85, -1.65, -4.0, 1.85, 1.65, 5.8)
    kb.add_collider_box(-1.05, -3.15, 5.8, 1.05, 3.15, 10.0)
    kb.add_socket("base_ground", (0.0, 0.0, 0.0),  (0, 0, -1), "ground")
    kb.add_socket("deck_saddle", (0.0, 0.0, 10.0), (0, 0,  1), "viaduct_saddle")


@city_component(
    "Street & Podium",
    "Maglev Viaduct Deck Span",
    "16m illuminated elevated maglev transit guideway box-girder deck with induction rails",
)
def cc_viaduct_deck(kb: KitBuilder) -> None:
    hl = 8.0   # 16.0 m span along X [-8, +8]
    hw = 3.60  # 7.2 m total width along Y

    # Sculpted chamfered trapezoidal aerospace-white concrete box-girder spine (Z = 0.0 to 1.48)
    kb.prism_yz([
        (-2.45, 0.0), (2.45, 0.0), (hw, 1.08), (hw, 1.56), (-hw, 1.56), (-hw, 1.08),
    ], -hl, hl, "loc_white_cladding", bucket="plate")

    # Recessed dark-metal under-deck expansion ribs every 4m
    for rx in (-6.0, -2.0, 2.0, 6.0):
        kb.prism_yz([
            (-2.55, -0.06), (2.55, -0.06), (hw + 0.08, 1.08), (hw + 0.08, 1.52),
            (-hw - 0.08, 1.52), (-hw - 0.08, 1.08),
        ], rx - 0.24, rx + 0.24, "loc_dark_metal", bucket="frame")

    # Twin recessed maglev track guideway channels + central maintenance catwalk grate
    kb.box(-hl, -hw + 0.42, 1.48, hl, hw - 0.42, 1.62, "loc_dark_metal", bucket="frame")
    kb.box(-hl, -0.58, 1.58, hl, 0.58, 1.70, "loc_trim_arch", bucket="frame", trim_band=6)
    # Twin bidirectional maglev induction stator rails + continuous glowing cyan linear motor strips
    for ty in (-1.92, 1.92):
        kb.box(-hl, ty - 0.68, 1.58, hl, ty + 0.68, 1.84, "loc_industrial_steel", bucket="frame")
        kb.box(-hl, ty - 0.16, 1.82, hl, ty + 0.16, 1.90, "loc_emissive_cyan", bucket="raw")
        for ry in (ty - 0.56, ty + 0.56):
            kb.box(-hl, ry - 0.07, 1.82, hl, ry + 0.07, 1.94, "loc_trim_arch", bucket="fine", trim_band=5)

    # Sculpted acoustic safety parapets along +Y and -Y edges with angled fins & edge beacons
    for sy in (-1.0, 1.0):
        kb.prism_yz([
            (sy * (hw - 0.42), 1.52), (sy * hw, 1.52),
            (sy * (hw + 0.16), 2.38), (sy * (hw - 0.18), 2.48), (sy * (hw - 0.42), 2.18),
        ], -hl, hl, "loc_white_cladding", bucket="plate")
        # Illuminated exterior running edge strip
        kb.box(-hl + 0.15, sy * (hw + 0.06) - 0.03, 1.24, hl - 0.15, sy * (hw + 0.06) + 0.03, 1.38, "loc_emissive_cyan", bucket="raw")
        for bx in (-6.0, 0.0, 6.0):
            kb.box(bx - 0.22, sy * (hw + 0.12) - 0.05, 2.28, bx + 0.22, sy * (hw + 0.12) + 0.05, 2.46, "loc_emissive_amber", bucket="raw")

    kb.add_collider_box(-hl, -hw, 0.0, hl, hw, 1.90)
    kb.add_socket("span_west",   (-hl, 0.0, 0.0), (-1, 0, 0), "viaduct_span")
    kb.add_socket("span_east",   ( hl, 0.0, 0.0), ( 1, 0, 0), "viaduct_span")
    kb.add_socket("saddle_mount", (0.0, 0.0, 0.0), (0, 0, -1), "viaduct_saddle")


# ==============================================================================================
# CATEGORY 2: TOWER STRUCTURAL & FACADE KIT (11 PARTS)
# ==============================================================================================

@city_component(
    "Tower Structural & Facade",
    "Aerospace Corner Fin Pier",
    "4x4x7.2m chamfered aerospace white composite corner exoskeleton fin with lit accent",
)
def cc_pier_fin_white(kb: KitBuilder) -> None:
    hp = PIER_W * 0.5  # 2.0 m
    H = TIER_H         # 7.2 m

    # Solid dark-metal inner structural core column (ensures airtight corner join with facades!)
    kb.box(-hp, -hp, 0.0, hp, hp, H, "loc_dark_metal", bucket="chunky")

    # Sculpted bevelled aerospace white composite outer L-sheathing wrapping +X and +Y outer faces
    kb.prism_xy([
        (-hp, hp - 0.45), (hp - 0.55, hp - 0.45), (hp + 0.22, hp - 0.55),
        (hp + 0.22, hp - 0.15), (hp - 0.15, hp + 0.22), (-hp, hp + 0.22),
    ], 0.06, H - 0.06, "loc_white_cladding", bucket="plate")
    kb.prism_xy([
        (hp - 0.45, -hp), (hp + 0.22, -hp), (hp + 0.22, hp - 0.15),
        (hp - 0.15, hp + 0.22), (hp - 0.55, hp + 0.22), (hp - 0.45, hp - 0.55),
    ], 0.06, H - 0.06, "loc_white_cladding", bucket="plate")

    # Proud projecting diagonal exoskeleton aerodynamic corner blade fin (+X, +Y corner)
    kb.prism_xy([
        (hp - 0.35, hp - 0.35), (hp + 0.56, hp + 0.12),
        (hp + 0.48, hp + 0.48), (hp + 0.12, hp + 0.56),
    ], 0.0, H, "loc_white_cladding", bucket="plate")

    # Mid-height floor expansion seam collar + upper/lower bolted titanium tie rings
    for rz in (0.0, 3.44, H - 0.28):
        kb.chamfer_box(-hp - 0.04, -hp - 0.04, rz, hp + 0.26, hp + 0.26, rz + 0.28, 0.42, "loc_dark_metal", bucket="frame")

    # Recessed illuminated vertical cyan edge accent bar along the diagonal nose
    kb.prism_xy([
        (hp + 0.38, hp + 0.24), (hp + 0.55, hp + 0.34),
        (hp + 0.34, hp + 0.55), (hp + 0.24, hp + 0.38),
    ], 0.38, H - 0.38, "loc_emissive_cyan", bucket="raw")

    # Recessed mechanical louver vent panels on the flanking faces
    kb.box(-1.35, hp + 0.18, 3.92, 0.85, hp + 0.28, 4.68, "loc_trim_arch", bucket="frame", trim_band=1)
    kb.box(hp + 0.18, -1.35, 3.92, hp + 0.28, 0.85, 4.68, "loc_trim_arch", bucket="frame", trim_band=1)

    kb.add_collider_box(-hp, -hp, 0.0, hp + 0.35, hp + 0.35, H)
    kb.add_socket("pier_bottom", (0, 0, 0.0), (0, 0, -1), "tier")
    kb.add_socket("pier_top",    (0, 0, H),   (0, 0,  1), "tier")


@city_component(
    "Tower Structural & Facade",
    "Armored Dark Buttress Pier",
    "4x4x7.2m angled dark titanium corner structural buttress with bolted gussets & accent strip",
)
def cc_pier_buttress_dark(kb: KitBuilder) -> None:
    hp = PIER_W * 0.5  # 2.0 m
    H = TIER_H         # 7.2 m

    # Heavy chamfered dark-titanium structural core
    kb.chamfer_box(-hp, -hp, 0.0, hp + 0.14, hp + 0.14, H, 0.55, "loc_dark_metal", bucket="chunky")

    # Angled armor rib flanges along +X and +Y faces with bolted gusset collars
    for rz in (0.0, 2.30, 4.70, H - 0.34):
        kb.chamfer_box(-hp - 0.04, -hp - 0.04, rz, hp + 0.32, hp + 0.32, rz + 0.34, 0.62, "loc_industrial_steel", bucket="frame")

    # Proud diagonal armor buttress fin tapering cleanly across the double-storey height
    r_bot = [
        (hp - 0.30, hp - 0.30, 0.0), (hp + 0.68, hp - 0.10, 0.0),
        (hp + 0.62, hp + 0.62, 0.0), (hp - 0.10, hp + 0.68, 0.0),
    ]
    r_top = [
        (hp - 0.30, hp - 0.30, H), (hp + 0.52, hp - 0.06, H),
        (hp + 0.46, hp + 0.46, H), (hp - 0.06, hp + 0.52, H),
    ]
    kb.loft_rings([r_bot, r_top], mat="loc_dark_metal", bucket="chunky")

    # Contrasting white composite armor shoulder plates flanking the dark fin
    kb.box(-1.65, hp + 0.06, 0.42, 0.72, hp + 0.24, 2.18, "loc_white_cladding", bucket="plate")
    kb.box(-1.65, hp + 0.06, 2.72, 0.72, hp + 0.24, 4.58, "loc_white_cladding", bucket="plate")
    kb.box(-1.65, hp + 0.06, 5.12, 0.72, hp + 0.24, 6.76, "loc_white_cladding", bucket="plate")
    kb.box(hp + 0.06, -1.65, 0.42, hp + 0.24, 0.72, 2.18, "loc_white_cladding", bucket="plate")
    kb.box(hp + 0.06, -1.65, 2.72, hp + 0.24, 0.72, 4.58, "loc_white_cladding", bucket="plate")
    kb.box(hp + 0.06, -1.65, 5.12, hp + 0.24, 0.72, 6.76, "loc_white_cladding", bucket="plate")

    # Recessed warm-amber vertical telemetry slot on outer bevel
    kb.prism_xy([
        (hp + 0.38, hp + 0.32), (hp + 0.58, hp + 0.42),
        (hp + 0.42, hp + 0.58), (hp + 0.32, hp + 0.38),
    ], 0.45, H - 0.45, "loc_emissive_amber", bucket="raw")

    kb.add_collider_box(-hp, -hp, 0.0, hp + 0.45, hp + 0.45, H)
    kb.add_socket("pier_bottom", (0, 0, 0.0), (0, 0, -1), "tier")
    kb.add_socket("pier_top",    (0, 0, H),   (0, 0,  1), "tier")


@city_component(
    "Tower Structural & Facade",
    "Panoramic Glass Lift Pier",
    "4x4x7.2m cylindrical exterior panoramic glass elevator shaft corner module",
)
def cc_pier_glass_lift(kb: KitBuilder) -> None:
    hp = PIER_W * 0.5  # 2.0 m
    H = TIER_H         # 7.2 m

    # Inner L-shaped structural docking core attaching to tower facade (-X and -Y sides)
    kb.box(-hp, -hp, 0.0, 0.45, hp, H, "loc_white_cladding", bucket="plate")
    kb.box(-hp, -hp, 0.0, hp, 0.45, H, "loc_white_cladding", bucket="plate")
    kb.box(-hp - 0.02, -hp - 0.02, 0.0, 0.52, 0.52, H, "loc_dark_metal", bucket="chunky")

    # Panoramic glass elevator tube centered at (+0.55, +0.55) so it bulges dramatically from the corner!
    cx, cy = 0.58, 0.58
    r_glass = 1.68
    kb.cylinder((cx, cy, 0.16), (cx, cy, H - 0.16), r_glass, r_glass, segs=20, mat="loc_glass_clear", bucket="raw")

    # Heavy horizontal ring structural floor collars at Z = 0.0, 3.6, 7.2 m
    for rz in (0.0, STORY_H - 0.16, H - 0.28):
        kb.hollow_tube((cx, cy, rz), (cx, cy, rz + 0.28), r_glass + 0.20, r_glass - 0.06, segs=20, mat="loc_dark_metal", bucket="frame")

    # 6 curved vertical exoskeleton guide mullions around outer arc
    for ang_deg in (-35.0, 0.0, 35.0, 70.0, 105.0, 140.0):
        ang = math.radians(ang_deg)
        mx = cx + math.cos(ang) * (r_glass + 0.06)
        my = cy + math.sin(ang) * (r_glass + 0.06)
        kb.cylinder((mx, my, 0.0), (mx, my, H), 0.085, 0.085, 8, "loc_industrial_steel", bucket="frame")

    # Visible illuminated vertical lift rail spine & subtle glowing cab accent inside shaft
    kb.box(cx - 0.18, cy - 0.18, 0.0, cx + 0.18, cy + 0.18, H, "loc_dark_metal", bucket="frame")
    kb.cylinder((cx + 0.22, cy + 0.22, 0.25), (cx + 0.22, cy + 0.22, H - 0.25), 0.055, 0.055, 8, "loc_emissive_cyan", bucket="raw")
    # Stylized interior lift carriage silhouette at mid-level
    kb.cylinder((cx, cy, 2.20), (cx, cy, 2.48), r_glass - 0.32, r_glass - 0.32, segs=16, mat="loc_white_cladding", bucket="plate")
    kb.cylinder((cx, cy, 4.72), (cx, cy, 5.02), r_glass - 0.32, r_glass - 0.32, segs=16, mat="loc_white_cladding", bucket="plate")
    kb.cylinder((cx, cy, 4.58), (cx, cy, 4.74), r_glass - 0.38, r_glass - 0.38, segs=16, mat="loc_emissive_warm", bucket="raw")

    kb.add_collider_box(-hp, -hp, 0.0, hp + 0.30, hp + 0.30, H)
    kb.add_socket("pier_bottom", (0, 0, 0.0), (0, 0, -1), "tier")
    kb.add_socket("pier_top",    (0, 0, H),   (0, 0,  1), "tier")


@city_component(
    "Tower Structural & Facade",
    "Curtain Wall Fin Bay",
    "8x7.2m recessed curtain-wall glass bay with deep vertical aerospace mullion fins & spandrels",
)
def cc_facade_curtain_fin(kb: KitBuilder) -> None:
    hw = BAY_W * 0.5  # 4.0 m
    H = TIER_H        # 7.2 m

    # Solid interior structural slab backing & floor plates (prevents light leak!)
    kb.box(-hw, -0.78, 0.0, hw, -0.44, H, "loc_dark_metal", bucket="frame")
    # Recessed luminous office curtain-wall glass sheets (two storeys: 0.55..3.18 and 4.15..6.78)
    kb.box(-hw + 0.08, -0.42, 0.54, hw - 0.08, -0.26, 3.22, "loc_curtain_glass", bucket="raw")
    kb.box(-hw + 0.08, -0.42, 4.14, hw - 0.08, -0.26, 6.82, "loc_curtain_glass", bucket="raw")

    # Deep chamfered horizontal floor spandrel beams at Z = 0, 3.6, 7.2 m
    for zb, zt in ((0.0, 0.58), (3.18, 4.18), (6.78, H)):
        kb.box(-hw, -0.72, zb, hw, 0.36, zt, "loc_white_cladding", bucket="plate")
        # Recessed dark anodized window-gasket shadow channel & spandrel vent grille
        kb.box(-hw + 0.12, 0.30, zb + 0.12, hw - 0.12, 0.42, zt - 0.12, "loc_dark_metal", bucket="frame")
    kb.box(-3.15, 0.34, 3.42, 3.15, 0.46, 3.92, "loc_trim_arch", bucket="frame", trim_band=1)

    # 5 deep projecting sculpted vertical aerospace white mullion fins (catches dramatic raking sun!)
    for fx in (-3.80, -1.90, 0.0, 1.90, 3.80):
        thick = 0.20 if abs(fx) > 3.0 else 0.14
        depth = 0.92 if abs(fx) > 3.0 else 0.78
        kb.prism_yz([
            (-0.32, 0.0), (depth, 0.10), (depth, H - 0.10), (-0.32, H),
        ], fx - thick, fx + thick, "loc_white_cladding", bucket="plate")
        # Dark titanium leading-edge trim nose on each fin
        kb.box(fx - thick * 0.55, depth - 0.06, 0.14, fx + thick * 0.55, depth + 0.05, H - 0.14, "loc_dark_metal", bucket="fine")

    # Secondary slim dark vertical glass mullions between hero fins
    for mx in (-2.85, -0.95, 0.95, 2.85):
        kb.box(mx - 0.045, -0.34, 0.54, mx + 0.045, -0.04, 6.82, "loc_dark_metal", bucket="fine")

    # Crisp thin horizontal shadow transoms across upper glass
    for tz in (2.52, 6.12):
        kb.box(-hw + 0.12, -0.32, tz - 0.05, hw - 0.12, 0.18, tz + 0.05, "loc_dark_metal", bucket="frame")

    kb.add_collider_box(-hw, -0.78, 0.0, hw, 0.88, H)
    _facade_sockets(kb, BAY_W, H)


@city_component(
    "Tower Structural & Facade",
    "Horizontal Brise-Soleil Bay",
    "8x7.2m horizontal louvered solar sunshade curtain-wall bay for arid & sunlit worlds",
)
def cc_facade_louver_horiz(kb: KitBuilder) -> None:
    hw = BAY_W * 0.5  # 4.0 m
    H = TIER_H        # 7.2 m

    # Deep recessed glazed core backing
    kb.box(-hw, -0.78, 0.0, hw, -0.46, H, "loc_dark_metal", bucket="frame")
    kb.box(-hw + 0.10, -0.44, 0.42, hw - 0.10, -0.30, 3.24, "loc_curtain_glass", bucket="raw")
    kb.box(-hw + 0.10, -0.44, 4.02, hw - 0.10, -0.30, 6.84, "loc_curtain_glass", bucket="raw")

    # Side sculpted architectural composite pilasters framing the louver bay
    for sx in (-1.0, 1.0):
        x0 = sx * (hw - 0.56)
        x1 = sx * hw
        xa, xb = min(x0, x1), max(x0, x1)
        kb.box(xa, -0.74, 0.0, xb, 0.98, H, "loc_white_cladding", bucket="plate")
        kb.box(xa + 0.08, 0.92, 0.35, xb - 0.08, 1.06, H - 0.35, "loc_dark_metal", bucket="frame")

    # Heavy horizontal floor slab headers (Z = 0, 3.6, 7.2 m)
    for zb, zt in ((0.0, 0.46), (3.20, 4.06), (6.80, H)):
        kb.box(-hw + 0.52, -0.74, zb, hw - 0.52, 0.54, zt, "loc_white_cladding", bucket="plate")

    # 3 vertical dark-titanium outrigger blade struts supporting the cantilevered sunshades
    for sx in (-2.15, 0.0, 2.15):
        kb.box(sx - 0.07, -0.36, 0.40, sx + 0.07, 0.96, H - 0.36, "loc_dark_metal", bucket="frame")

    # 8 angled aerodynamic horizontal brise-soleil sunshade louver blades (4 per storey)
    louver_zs = (1.12, 1.72, 2.32, 2.92, 4.72, 5.32, 5.92, 6.52)
    for lz in louver_zs:
        # Angled downward-sloping sunshade airfoil blade projecting to Y = +1.08 m!
        kb.prism_yz([
            (0.08, lz + 0.14), (1.08, lz - 0.10), (1.08, lz - 0.22), (0.08, lz + 0.02),
        ], -hw + 0.54, hw - 0.54, "loc_white_cladding", bucket="plate")
        # Leading dark-metal anti-glare trim edge
        kb.box(-hw + 0.54, 1.02, lz - 0.23, hw - 0.54, 1.12, lz - 0.09, "loc_dark_metal", bucket="fine")

    # Warm recessed architectural soffit strip under mid floor spandrel
    kb.box(-hw + 0.65, 0.20, 3.16, hw - 0.65, 0.44, 3.24, "loc_emissive_warm", bucket="raw")

    kb.add_collider_box(-hw, -0.78, 0.0, hw, 1.08, H)
    _facade_sockets(kb, BAY_W, H)


@city_component(
    "Tower Structural & Facade",
    "Armored Composite Wall Bay",
    "8x7.2m bevelled architectural cladding bay with recessed slit windows & mechanical louvers",
)
def cc_facade_armored_bay(kb: KitBuilder) -> None:
    hw = BAY_W * 0.5  # 4.0 m
    H = TIER_H        # 7.2 m

    # Dark gunmetal structural backing chassis (creates crisp shadow gaps between panels!)
    kb.box(-hw, -0.78, 0.0, hw, 0.18, H, "loc_dark_metal", bucket="frame")

    # Sculpted interlocking bevelled aerospace white cladding armor panels (upper & lower tiers)
    for tier_z in (0.0, STORY_H):
        # Center hero projecting chamfered cowl panel
        kb.prism_yz([
            (0.14, tier_z + 0.18), (0.64, tier_z + 0.30), (0.76, tier_z + 2.85),
            (0.48, tier_z + 3.40), (0.14, tier_z + 3.40),
        ], -2.15, 2.15, "loc_white_cladding", bucket="plate")
        # Left & right flanking angled armor plates with deep recessed slit windows
        for sx in (-1.0, 1.0):
            xa = sx * 2.28
            xb = sx * (hw - 0.10)
            x0, x1 = min(xa, xb), max(xa, xb)
            # Outer side plate
            kb.prism_yz([
                (0.14, tier_z + 0.18), (0.58, tier_z + 0.28), (0.58, tier_z + 3.32), (0.14, tier_z + 3.42),
            ], x0, x1, "loc_white_cladding", bucket="plate")
            # Deep recessed vertical illuminated office slit window cut into side plate
            wx = sx * 3.08
            kb.box(wx - 0.38, 0.16, tier_z + 0.72, wx + 0.38, 0.64, tier_z + 2.82, "loc_dark_metal", bucket="frame")
            kb.box(wx - 0.28, 0.24, tier_z + 0.84, wx + 0.28, 0.42, tier_z + 2.70, "loc_curtain_glass", bucket="raw")
            # Protective horizontal armor bars over slit
            for bz in (tier_z + 1.45, tier_z + 2.10):
                kb.box(wx - 0.36, 0.42, bz - 0.05, wx + 0.36, 0.66, bz + 0.05, "loc_dark_metal", bucket="fine")

    # Horizontal heavy structural girder band dividing the two storeys (trim band 2: girder)
    kb.box(-hw, 0.14, 3.38, hw, 0.68, 3.84, "loc_trim_arch", bucket="frame", trim_band=2)
    # Recessed cooling louver intake bank centered in upper panel
    kb.box(-1.55, 0.64, 4.45, 1.55, 0.80, 5.75, "loc_trim_arch", bucket="frame", trim_band=1)
    # Subtle illuminated cyan horizon accent line across lower panel reveal
    kb.box(-1.95, 0.68, 1.72, 1.95, 0.78, 1.84, "loc_emissive_cyan", bucket="raw")

    kb.add_collider_box(-hw, -0.78, 0.0, hw, 0.78, H)
    _facade_sockets(kb, BAY_W, H)


@city_component(
    "Tower Structural & Facade",
    "Sky-Terrace Balcony Bay",
    "8x7.2m cantilevered glass-balustrade observation balcony & recessed glazed sky-terrace",
)
def cc_facade_balcony_bay(kb: KitBuilder) -> None:
    hw = BAY_W * 0.5  # 4.0 m
    H = TIER_H        # 7.2 m

    # Deep recessed panoramic glass wall set back at Y = -0.58 m
    kb.box(-hw, -0.82, 0.0, hw, -0.58, H, "loc_dark_metal", bucket="frame")
    kb.box(-hw + 0.28, -0.56, 0.16, hw - 0.28, -0.44, 3.16, "loc_curtain_glass", bucket="raw")
    kb.box(-hw + 0.28, -0.56, 3.84, hw - 0.28, -0.44, 6.72, "loc_curtain_glass", bucket="raw")
    for mx in (-2.5, -0.85, 0.85, 2.5):
        kb.box(mx - 0.05, -0.60, 0.12, mx + 0.05, -0.34, 6.76, "loc_dark_metal", bucket="frame")

    # Side structural wing walls framing the sky-terrace pocket
    for sx in (-1.0, 1.0):
        x0 = sx * (hw - 0.42)
        x1 = sx * hw
        xa, xb = min(x0, x1), max(x0, x1)
        kb.prism_yz([
            (-0.78, 0.0), (1.85, 0.0), (1.42, H), (-0.78, H),
        ], xa, xb, "loc_white_cladding", bucket="plate")

    # Cantilevered sculptural lower terrace deck (Z = 0.0..0.44) & upper overhang canopy (Z = 6.72..7.2)
    # Plus mid-storey stepped sky-balcony slab at Z = 3.42..3.84!
    for zb, zt, proj in ((0.0, 0.42, 2.25), (3.40, 3.84, 1.75), (6.72, H, 1.55)):
        kb.prism_yz([
            (-0.76, zb), (proj - 0.35, zb), (proj, zb + 0.18), (proj, zt), (-0.76, zt),
        ], -hw, hw, "loc_white_cladding", bucket="plate")
        # Walkable interior terrace decking surface
        kb.box(-hw + 0.40, -0.54, zt - 0.04, hw - 0.40, proj - 0.14, zt + 0.01, "loc_interior_finish", bucket="plate")
        # Warm recessed under-balcony LED wash strip
        kb.box(-hw + 0.55, proj - 0.72, zb - 0.03, hw - 0.55, proj - 0.52, zb + 0.02, "loc_emissive_warm", bucket="raw")

    # Frameless clear glass safety balustrades + brushed titanium handrails on both terrace levels!
    for z_fl, proj in ((0.42, 2.25), (3.84, 1.75)):
        ry = proj - 0.10
        kb.box(-hw + 0.44, ry - 0.022, z_fl + 0.08, hw - 0.44, ry + 0.022, z_fl + 1.12, "loc_glass_clear", bucket="raw")
        kb.box(-hw + 0.42, ry - 0.055, z_fl, hw - 0.42, ry + 0.055, z_fl + 0.10, "loc_dark_metal", bucket="frame")
        kb.cylinder((-hw + 0.40, ry, z_fl + 1.15), (hw - 0.40, ry, z_fl + 1.15), 0.034, 0.034, 10, "loc_trim_arch", bucket="fine", trim_band=5)
        for px in (-2.4, 0.0, 2.4):
            kb.box(px - 0.045, ry - 0.045, z_fl, px + 0.045, ry + 0.045, z_fl + 1.15, "loc_dark_metal", bucket="fine")

    kb.add_collider_box(-hw, -0.82, 0.0, hw, -0.40, H)
    kb.add_collider_box(-hw, -0.60, 0.0, hw, 2.25, 0.42)
    kb.add_collider_box(-hw, -0.60, 3.40, hw, 1.75, 3.84)
    _facade_sockets(kb, BAY_W, H)


@city_component(
    "Tower Structural & Facade",
    "Mechanical HVAC Collar Belt",
    "8x3.6m deeply recessed louvered mechanical setback floor belt with truss struts & exhaust fans",
)
def cc_mech_collar_belt(kb: KitBuilder) -> None:
    hw = BAY_W * 0.5  # 4.0 m
    H = STORY_H       # 3.6 m

    # Deeply recessed dark mechanical equipment chamber backing (Y = -0.85 to -0.15)
    kb.box(-hw, -0.88, 0.0, hw, -0.15, H, "loc_dark_metal", bucket="frame")

    # Heavy overhanging lower & upper aerospace-white belt girders
    kb.prism_yz([
        (-0.85, 0.0), (0.86, 0.0), (0.72, 0.54), (-0.85, 0.54),
    ], -hw, hw, "loc_white_cladding", bucket="chunky")
    kb.prism_yz([
        (-0.85, H - 0.54), (0.72, H - 0.54), (0.94, H), (-0.85, H),
    ], -hw, hw, "loc_white_cladding", bucket="chunky")

    # Recessed industrial HVAC louver intake grilles spanning between heavy X-truss bays
    kb.box(-hw + 0.25, -0.18, 0.58, hw - 0.25, 0.14, H - 0.58, "loc_trim_arch", bucket="frame", trim_band=1)

    # Twin recessed circular industrial exhaust fan cowlings inside mechanical recess
    for fx in (-2.05, 2.05):
        kb.hollow_tube((fx, -0.14, H * 0.5), (fx, 0.38, H * 0.5), 0.88, 0.72, segs=18, mat="loc_industrial_steel", bucket="frame")
        kb.cylinder((fx, -0.10, H * 0.5), (fx, 0.28, H * 0.5), 0.22, 0.18, 12, "loc_dark_metal", bucket="fine")
        for bi in range(6):
            ang = bi * math.pi / 3.0
            p1 = (fx + math.cos(ang) * 0.70, 0.14, H * 0.5 + math.sin(ang) * 0.70)
            kb.cylinder((fx, 0.14, H * 0.5), p1, 0.05, 0.035, 6, "loc_dark_metal", bucket="fine")

    # Heavy angled steel structural V-struts bridging the recessed mechanical belt
    for sx in (-3.65, 0.0, 3.65):
        kb.box(sx - 0.22, 0.10, 0.45, sx + 0.22, 0.68, H - 0.45, "loc_dark_metal", bucket="chunky")
    for xa, xb in ((-3.55, -0.15), (0.15, 3.55)):
        kb.cylinder((xa, 0.44, 0.54), (0.5 * (xa + xb), 0.44, H - 0.54), 0.09, 0.09, 8, "loc_industrial_steel", bucket="frame")
        kb.cylinder((xb, 0.44, 0.54), (0.5 * (xa + xb), 0.44, H - 0.54), 0.09, 0.09, 8, "loc_industrial_steel", bucket="frame")

    # Crisp illuminated cyan belt-ring accent stripe along upper overhanging girder
    kb.box(-hw + 0.10, 0.82, H - 0.34, hw - 0.10, 0.94, H - 0.18, "loc_emissive_cyan", bucket="raw")

    kb.add_collider_box(-hw, -0.88, 0.0, hw, 0.92, H)
    _facade_sockets(kb, BAY_W, H)


@city_component(
    "Tower Structural & Facade",
    "Setback Terrace Cornice",
    "8x4.4m chamfered horizontal setback terrace roof ledge with lit strip & parapet coping",
)
def cc_setback_ledge(kb: KitBuilder) -> None:
    hw = BAY_W * 0.5  # 4.0 m
    H = 1.20

    # Deep horizontal roof-terrace closure slab (Y = -3.20 inward to +1.15 cantilevered cornice)
    # Completely seals a 4.0m tier setback step while catching world-up snow or desert dust!
    kb.prism_yz([
        (-3.20, 0.0), (0.65, 0.0), (1.18, 0.48), (1.18, 0.88), (-3.20, 0.88),
    ], -hw, hw, "loc_white_cladding", bucket="plate")

    # Dark concrete/slate weathered terrace floor inlay on top surface (Z = 0.88)
    kb.box(-hw + 0.06, -3.16, 0.84, hw - 0.06, 0.58, 0.94, "loc_concrete_deck", bucket="plate")

    # Raised chamfered architectural parapet rim along outer +Y edge (Z = 0.88 to 1.22)
    kb.prism_yz([
        (0.56, 0.86), (1.20, 0.86), (1.14, H), (0.62, H),
    ], -hw, hw, "loc_white_cladding", bucket="chunky")

    # Sculpted structural cornice support brackets underneath overhang
    for bx in (-3.2, -1.6, 0.0, 1.6, 3.2):
        kb.prism_yz([
            (0.25, -0.32), (0.98, 0.36), (0.98, 0.52), (0.25, 0.52),
        ], bx - 0.14, bx + 0.14, "loc_dark_metal", bucket="frame")

    # Continuous recessed cyan LED architectural skyline wash strip under lip
    kb.box(-hw + 0.12, 0.96, 0.48, hw - 0.12, 1.14, 0.62, "loc_emissive_cyan", bucket="raw")
    # Dark anodized expansion divider grooves
    for dx in (-2.0, 2.0):
        kb.box(dx - 0.05, 0.54, 0.88, dx + 0.05, 1.22, H + 0.02, "loc_dark_metal", bucket="fine")

    kb.add_collider_box(-hw, -3.20, 0.0, hw, 1.18, H)
    kb.add_socket("ledge_left",  (-hw, 0.0, 0.0), (-1, 0, 0), "bay_edge")
    kb.add_socket("ledge_right", ( hw, 0.0, 0.0), ( 1, 0, 0), "bay_edge")
    kb.add_socket("ledge_top",   (0.0, -1.2, 0.94), (0, 0, 1), "terrace")


@city_component(
    "Tower Structural & Facade",
    "Spaceport Hangar Portal",
    "16x10.8m monumental chamfered spaceport hangar portal frame with guidance chevrons",
)
def cc_hangar_portal_bay(kb: KitBuilder) -> None:
    hw = 8.0        # 16.0 m total width
    H = HANGAR_H    # 10.8 m height
    ow = 5.75       # 11.5 m clear spacecraft entry width
    oh = 7.65       # 7.65 m clear spacecraft entry height

    # Massive battered structural side piers (left & right of 11.5 m hangar portal)
    for sx in (-1.0, 1.0):
        xa = sx * ow
        xb = sx * hw
        x0, x1 = min(xa, xb), max(xa, xb)
        kb.box(x0, -1.35, 0.0, x1, 1.15, H, "loc_white_cladding", bucket="chunky")
        # Heavy angled exterior concrete/titanium buttress ribs
        for ry in (-0.85, 0.65):
            r_x0 = sx * (ow + 0.35)
            r_x1 = sx * (hw - 0.15)
            rx0, rx1 = min(r_x0, r_x1), max(r_x0, r_x1)
            kb.prism_yz([
                (1.10, 0.0), (1.92, 0.0), (1.56, H - 0.6), (1.10, H),
            ], rx0, rx1, "loc_dark_metal", bucket="chunky")
        # Vertical glowing amber docking alignment chevrons on inner portal jambs
        for cz in (1.4, 2.8, 4.2, 5.6):
            jx = sx * (ow + 0.18)
            kb.box(jx - 0.16, 1.12, cz, jx + 0.16, 1.26, cz + 0.48, "loc_emissive_amber", bucket="raw")

    # Monumental chamfered octagonal hangar lintel header (Z = 7.65 to 10.8 m)
    kb.prism_xz([
        (-hw, 6.25), (-ow, 6.25), (-ow + 1.35, oh), (ow - 1.35, oh),
        (ow, 6.25), (hw, 6.25), (hw, H), (-hw, H),
    ], -1.35, 1.28, "loc_dark_metal", bucket="chunky")
    # Crisp aerospace white overhanging flight-deck fascia brow
    kb.prism_yz([
        (-1.35, oh + 0.65), (1.95, oh + 0.92), (1.95, H), (-1.35, H),
    ], -hw, hw, "loc_white_cladding", bucket="plate")

    # Partially retracted armored blast door leaves tucked into portal pockets
    for sx in (-1.0, 1.0):
        x_in = sx * (ow - 0.95)
        x_out = sx * (ow + 0.15)
        xa, xb = min(x_in, x_out), max(x_in, x_out)
        kb.box(xa, -0.45, 0.06, xb, 0.45, oh - 0.10, "loc_industrial_steel", bucket="plate")
        # Hazard stripe trim on door edges (trim band 0)
        ex = sx * (ow - 0.88)
        kb.box(ex - 0.12, -0.48, 0.15, ex + 0.12, 0.48, oh - 0.25, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))

    # Hazard threshold ramp across floor + illuminated overhead bay-number beacon strip
    kb.box(-ow, -1.25, 0.0, ow, 1.35, 0.08, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))
    kb.box(-4.20, 1.88, oh + 1.15, 4.20, 2.02, oh + 1.72, "loc_dark_metal", bucket="frame")
    kb.box(-3.85, 1.98, oh + 1.26, 3.85, 2.06, oh + 1.62, "loc_emissive_amber", bucket="raw")
    # Twin red/amber aviation clearance strobes on roof corners
    for sx in (-6.8, 6.8):
        kb.cylinder((sx, 1.55, H), (sx, 1.55, H + 0.55), 0.16, 0.14, 10, "loc_dark_metal", bucket="fine")
        kb.cylinder((sx, 1.55, H + 0.55), (sx, 1.55, H + 0.85), 0.14, 0.12, 10, "loc_emissive_beacon", bucket="raw")

    kb.add_collider_box(-hw, -1.35, 0.0, -ow, 1.25, H)
    kb.add_collider_box(ow, -1.35, 0.0, hw, 1.25, H)
    kb.add_collider_box(-ow, -1.35, oh, ow, 1.25, H)
    _facade_sockets(kb, 16.0, H)
    kb.add_socket("hangar_entry", (0.0, 0.0, 0.0), (0, 1, 0), "hangar_portal")


@city_component(
    "Tower Structural & Facade",
    "Spaceport Hangar Wall Bay",
    "8x10.8m heavy ribbed spaceport hangar exterior & interior bay with overhead gantry rail",
)
def cc_hangar_wall_bay(kb: KitBuilder) -> None:
    hw = BAY_W * 0.5  # 4.0 m
    H = HANGAR_H      # 10.8 m

    # Heavy structural composite backing shell
    kb.box(-hw, -0.82, 0.0, hw, 0.35, H, "loc_white_cladding", bucket="plate")
    # Heavy battered concrete lower blast-wall plinth (Z = 0 to 2.4 m)
    kb.prism_yz([
        (-0.85, 0.0), (1.08, 0.0), (0.82, 2.40), (-0.85, 2.40),
    ], -hw, hw, "loc_concrete_deck", bucket="chunky")

    # 3 massive battered exterior exoskeleton buttress ribs (+Y exterior)
    for rx in (-3.62, 0.0, 3.62):
        kb.prism_yz([
            (0.28, 0.0), (1.42, 0.0), (1.12, H - 0.55), (0.28, H),
        ], rx - 0.34, rx + 0.34, "loc_dark_metal", bucket="chunky")

    # Recessed industrial ribbed armor cladding + high clerestory glazing strip + cooling louvers
    for cx in (-1.82, 1.82):
        kb.box(cx - 1.38, 0.32, 2.68, cx + 1.38, 0.56, 6.85, "loc_industrial_steel", bucket="plate")
        for rz in (3.25, 4.10, 4.95, 5.80):
            kb.box(cx - 1.32, 0.52, rz - 0.09, cx + 1.32, 0.68, rz + 0.09, "loc_dark_metal", bucket="frame")
        # High clerestory window strip (Z = 7.4 to 9.2 m)
        kb.box(cx - 1.35, 0.28, 7.45, cx + 1.35, 0.48, 9.15, "loc_curtain_glass", bucket="raw")
        kb.box(cx - 1.42, 0.30, 9.30, cx + 1.42, 0.56, 10.15, "loc_trim_arch", bucket="frame", trim_band=1)

    # Interior (-Y) side: overhead yellow/dark-steel gantry crane rail + structural pilasters + catwalk bracket!
    for rx in (-3.62, 3.62):
        kb.box(rx - 0.32, -1.45, 0.0, rx + 0.32, -0.78, H, "loc_dark_metal", bucket="chunky")
    kb.box(-hw, -1.65, 7.65, hw, -0.82, 8.38, "loc_industrial_steel", bucket="chunky")
    kb.box(-hw, -1.68, 7.82, hw, -1.52, 8.22, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))
    kb.box(-hw, -1.48, 8.38, hw, -1.24, 8.54, "loc_dark_metal", bucket="frame")  # crane rail track
    kb.box(-hw + 0.25, -1.25, 4.25, hw - 0.25, -0.80, 4.48, "loc_emissive_warm", bucket="raw")

    kb.add_collider_box(-hw, -0.85, 0.0, hw, 1.35, H)
    _facade_sockets(kb, BAY_W, H)


# ==============================================================================================
# CATEGORY 3: TOWER CROWNS, ROOFS & DOME KIT (7 PARTS)
# ==============================================================================================

@city_component(
    "Tower Crowns & Domes",
    "Sovereign Hero Crown Fin",
    "Sweeping curved 24m vertical crown blade fin — pair 2 or 4 on a roof to craft an iconic Hero Spire",
)
def cc_crown_sovereign_fin(kb: KitBuilder) -> None:
    # Sweeping aerospace wing-fin rising 24.0 m tall!
    # Local orientation: outer edge faces +Y (extends outward at mid-height, curves gracefully inward toward -Y at apex!)
    # Width along X = 3.2 m (tapering to 1.4 m at tip), depth along Y ~ 6.6 m
    # Build as a smooth multi-station lofted exoskeleton blade + dark recessed inner spine + glowing cyan light channel!
    stations = [
        # (z, y_inner, y_outer, half_x)
        (0.0,  -1.80, 2.40, 1.55),
        (3.6,  -1.60, 2.85, 1.48),
        (8.4,  -1.15, 3.20, 1.38),
        (13.8, -0.45, 2.88, 1.22),
        (18.6,  0.15, 1.98, 0.98),
        (22.2, -0.45, 0.82, 0.72),
        (24.0, -1.35, -0.35, 0.52),
    ]

    # Primary aerospace white composite outer swept blade shell
    outer_rings = []
    for z, yi, yo, hx in stations:
        ch = min(0.32, hx * 0.35)
        outer_rings.append([
            (-hx + ch, yi, z), (hx - ch, yi, z), (hx, yi + ch, z),
            (hx, yo - ch, z), (hx - ch, yo, z), (-hx + ch, yo, z),
            (-hx, yo - ch, z), (-hx, yi + ch, z),
        ])
    kb.loft_rings(outer_rings, mat="loc_white_cladding", bucket="plate")

    # Recessed dark-titanium inner structural rib cage & anchor saddle at base
    inner_rings = []
    for z, yi, yo, hx in stations[:-1]:
        inner_rings.append([
            (-hx - 0.16, yi + 0.45, z), (hx + 0.16, yi + 0.45, z),
            (hx + 0.16, yo - 0.65, z), (-hx - 0.16, yo - 0.65, z),
        ])
    kb.loft_rings(inner_rings, mat="loc_dark_metal", bucket="frame")

    # Heavy structural base anchor saddle & bolted brackets (Z = 0.0 to 2.2 m)
    kb.chamfer_box(-1.95, -2.25, 0.0, 1.95, 2.75, 1.65, 0.32, "loc_dark_metal", bucket="chunky")
    for sx in (-1.0, 1.0):
        kb.box(sx * 1.65 - 0.22, -1.55, 1.65, sx * 1.65 + 0.22, 2.15, 5.40, "loc_industrial_steel", bucket="frame")

    # Continuous sweeping illuminated cyan LED light channels on outer spine & inner throat!
    for side_idx in (0, 1):
        led_rings = []
        for z, yi, yo, hx in stations[:-1]:
            yc = (yo + 0.06) if side_idx == 0 else (yi - 0.06)
            lx = hx * 0.28
            led_rings.append([
                (-lx, yc - 0.06, z), (lx, yc - 0.06, z),
                (lx, yc + 0.06, z), (-lx, yc + 0.06, z),
            ])
        kb.loft_rings(led_rings, mat="loc_emissive_cyan", bucket="raw")

    # Horizontal aerodynamic louver gills cut into side flanks
    for gz in (5.2, 9.6, 14.0):
        kb.box(-1.68, 0.25, gz, 1.68, 1.75, gz + 0.55, "loc_trim_arch", bucket="frame", trim_band=1)

    # Aviation red warning strobe perched at apex
    kb.cylinder((0.0, -0.85, 23.9), (0.0, -0.85, 24.55), 0.14, 0.10, 10, "loc_emissive_beacon", bucket="raw")

    kb.add_collider_box(-1.85, -2.20, 0.0, 1.85, 3.15, 24.0)
    kb.add_socket("fin_base", (0.0, 0.0, 0.0), (0, 0, -1), "roof_crown")


@city_component(
    "Tower Crowns & Domes",
    "Slanted Blade Penthouse Crown",
    "8x8x10.8m slanted architectural penthouse roof blade module with recessed glazing",
)
def cc_crown_blade_slope(kb: KitBuilder) -> None:
    hw = BAY_W * 0.5  # 4.0 m
    H = 10.8

    # Base structural floor deck (Z = 0.0 to 0.45 m)
    kb.box(-hw, -hw, 0.0, hw, hw, 0.48, "loc_dark_metal", bucket="chunky")

    # Sloped triangular/trapezoidal penthouse enclosure walls (tall on +Y = 10.2 m, low on -Y = 2.6 m)
    kb.prism_yz([
        (-hw + 0.25, 0.45), (hw - 0.35, 0.45), (hw - 0.35, H - 1.15), (-hw + 0.25, 2.45),
    ], -hw + 0.22, hw - 0.22, "loc_dark_metal", bucket="frame")

    # High-altitude recessed penthouse curtain-wall glazing on tall +Y face
    kb.box(-hw + 0.48, hw - 0.38, 0.65, hw - 0.48, hw - 0.16, H - 1.45, "loc_curtain_glass", bucket="raw")
    for mx in (-2.4, -0.8, 0.8, 2.4):
        kb.box(mx - 0.08, hw - 0.42, 0.55, mx + 0.08, hw + 0.12, H - 1.25, "loc_white_cladding", bucket="frame")
    for tz in (3.6, 6.8):
        kb.box(-hw + 0.35, hw - 0.42, tz - 0.14, hw - 0.35, hw + 0.10, tz + 0.14, "loc_dark_metal", bucket="frame")

    # Sculpted overhanging aerospace-white slanted roof blade slab + cantilevered crown beak!
    kb.prism_yz([
        (-hw - 0.25, 2.35), (hw + 0.72, H - 1.10), (hw + 0.88, H), (-hw - 0.25, 3.45),
    ], -hw - 0.10, hw + 0.10, "loc_white_cladding", bucket="plate")

    # Sculpted side wing shrouds framing the slanted blade
    for sx in (-1.0, 1.0):
        x0 = sx * (hw - 0.28)
        x1 = sx * (hw + 0.12)
        xa, xb = min(x0, x1), max(x0, x1)
        kb.prism_yz([
            (-hw - 0.15, 0.0), (hw + 0.22, 0.0), (hw + 0.86, H), (-hw - 0.15, 3.45),
        ], xa, xb, "loc_white_cladding", bucket="plate")

    # Heavy dark-steel roof structural ribs along the sloped roof plane (catches snow/dust cleanly!)
    for rx in (-2.8, -1.0, 1.0, 2.8):
        kb.prism_yz([
            (-hw - 0.10, 3.38), (hw + 0.75, H - 0.06), (hw + 0.75, H + 0.26), (-hw - 0.10, 3.70),
        ], rx - 0.14, rx + 0.14, "loc_dark_metal", bucket="frame")

    # Illuminated cyan edge strip under projecting high beak
    kb.box(-hw + 0.15, hw + 0.48, H - 1.12, hw - 0.15, hw + 0.68, H - 0.94, "loc_emissive_cyan", bucket="raw")

    kb.add_collider_box(-hw, -hw, 0.0, hw, hw, H)
    kb.add_socket("crown_base", (0.0, 0.0, 0.0), (0, 0, -1), "roof_crown")


@city_component(
    "Tower Crowns & Domes",
    "Cantilevered Observation Ring",
    "22m diameter circular 360-deg panoramic observation deck collar for needle spires",
)
def cc_crown_obs_ring(kb: KitBuilder) -> None:
    segs = 24
    r_core = 4.6
    r_mid = 9.4
    r_outer = 11.0
    H = TIER_H  # 7.2 m

    # Tapered sculptural conical lower structural hull (Z = 0.0 to 2.55 m)
    kb.cylinder((0, 0, 0.0), (0, 0, 2.55), r_core, r_mid + 0.35, segs=segs, mat="loc_white_cladding", bucket="plate")
    # 12 radiating cantilevered dark-steel structural ribs beneath cone
    for i in range(12):
        ang = 2.0 * math.pi * i / 12.0
        kb.push_xform(Matrix.Rotation(ang, 4, "Z"))
        kb.prism_xz([
            (r_core - 0.3, 0.0), (r_core + 0.35, 0.0),
            (r_outer - 0.2, 2.55), (r_mid - 0.6, 2.55),
        ], -0.22, 0.22, "loc_dark_metal", bucket="frame")
        kb.pop_xform()

    # Main cantilevered observation deck floor apron (Z = 2.45 to 3.10)
    kb.cylinder((0, 0, 2.45), (0, 0, 3.12), r_outer - 0.35, r_outer, segs=segs, mat="loc_white_cladding", bucket="plate")
    # Illuminated warm under-rim soffit ring
    kb.hollow_tube((0, 0, 2.38), (0, 0, 2.50), r_outer - 0.45, r_outer - 0.78, segs=segs, mat="loc_emissive_warm", bucket="raw")

    # 360-degree sloped panoramic observation curtain-wall glazing (Z = 3.10 to 5.95)
    kb.cylinder((0, 0, 3.10), (0, 0, 5.95), r_outer - 0.65, r_outer - 0.18, segs=segs, mat="loc_curtain_glass", bucket="raw")
    # 24 angled dark anodized perimeter mullions around observation glass
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        p0 = (ca * (r_outer - 0.56), sa * (r_outer - 0.56), 3.08)
        p1 = (ca * (r_outer - 0.08), sa * (r_outer - 0.08), 5.98)
        kb.cylinder(p0, p1, 0.11, 0.11, 6, "loc_dark_metal", bucket="frame")

    # Cantilevered upper crown saucer canopy & rooftop promenade parapet (Z = 5.95 to 7.20)
    kb.cylinder((0, 0, 5.95), (0, 0, 6.72), r_outer + 0.15, r_outer - 0.20, segs=segs, mat="loc_white_cladding", bucket="plate")
    kb.hollow_tube((0, 0, 6.70), (0, 0, H), r_outer - 0.22, r_outer - 0.85, segs=segs, mat="loc_white_cladding", bucket="chunky")
    kb.cylinder((0, 0, 6.55), (0, 0, 6.80), r_outer - 0.82, r_outer - 0.82, segs=segs, mat="loc_concrete_deck", bucket="plate")
    # Crisp glowing cyan perimeter halo ring
    kb.hollow_tube((0, 0, 6.26), (0, 0, 6.46), r_outer + 0.22, r_outer + 0.04, segs=segs, mat="loc_emissive_cyan", bucket="raw")

    kb.add_collider_box(-r_outer, -r_outer, 0.0, r_outer, r_outer, H)
    kb.add_socket("ring_bottom", (0, 0, 0.0), (0, 0, -1), "tier")
    kb.add_socket("ring_top",    (0, 0, H),   (0, 0,  1), "tier")


@city_component(
    "Tower Crowns & Domes",
    "Comms Beacon Spire Mast",
    "34m tapered multi-tier communications & aviation beacon spire with dishes & stabilizer fins",
)
def cc_crown_spire_mast(kb: KitBuilder) -> None:
    # Octagonal heavy rooftop equipment pedestal (Z = 0.0 to 4.8 m)
    kb.chamfer_box(-2.8, -2.8, 0.0, 2.8, 2.8, 4.6, 1.05, "loc_white_cladding", bucket="chunky")
    kb.chamfer_box(-3.0, -3.0, 0.0, 3.0, 3.0, 0.72, 1.15, "loc_dark_metal", bucket="chunky")
    kb.chamfer_box(-2.95, -2.95, 4.35, 2.95, 2.95, 4.85, 1.10, "loc_dark_metal", bucket="frame")
    # Recessed louvers on pedestal sides
    for ang in (0, 90, 180, 270):
        kb.push_xform(Matrix.Rotation(math.radians(ang), 4, "Z"))
        kb.box(-1.25, 2.75, 1.35, 1.25, 2.92, 3.45, "loc_trim_arch", bucket="frame", trim_band=1)
        kb.pop_xform()

    # Multi-tier tapered cylindrical & octagonal aerospace mast rising to Z = 34.0 m
    kb.cylinder((0, 0, 4.80), (0, 0, 14.5), 1.48, 0.92, segs=12, mat="loc_white_cladding", bucket="plate")
    kb.cylinder((0, 0, 14.5), (0, 0, 24.5), 0.72, 0.36, segs=12, mat="loc_industrial_steel", bucket="frame")
    kb.cylinder((0, 0, 24.5), (0, 0, 33.4), 0.24, 0.07, segs=10, mat="loc_dark_metal", bucket="fine")

    # 4 sweeping aerodynamic stabilizer fins around lower mast (Z = 4.8 to 14.2 m)
    for i in range(4):
        kb.push_xform(Matrix.Rotation(i * math.pi * 0.5, 4, "Z"))
        kb.prism_xz([
            (0.85, 4.8), (2.75, 4.8), (2.15, 9.8), (0.85, 14.2),
        ], -0.18, 0.18, "loc_white_cladding", bucket="plate")
        kb.box(2.15, -0.08, 5.2, 2.38, 0.08, 9.4, "loc_emissive_cyan", bucket="raw")
        kb.pop_xform()

    # 3 tiered circular telemetry/radar collar platforms along mast
    for cz, rad in ((10.8, 2.15), (17.6, 1.55), (24.4, 1.05)):
        kb.cylinder((0, 0, cz), (0, 0, cz + 0.45), rad, rad * 0.94, segs=16, mat="loc_dark_metal", bucket="frame")
        kb.hollow_tube((0, 0, cz + 0.14), (0, 0, cz + 0.32), rad + 0.06, rad - 0.05, segs=16, mat="loc_emissive_cyan", bucket="raw")

    # Twin angled parabolic high-gain communications dishes mounted on lower telemetry collar
    kb.parabolic_dish((1.95, 0.0, 11.4), (0.90, 0.20, 0.38), radius=1.25, depth=0.38, thick=0.07, segs=16, rings=4, mat="loc_white_cladding")
    kb.parabolic_dish((-1.75, 0.4, 17.9), (-0.85, 0.35, 0.32), radius=0.88, depth=0.28, thick=0.06, segs=14, rings=3, mat="loc_white_cladding")

    # High-visibility glowing aviation beacon globe at Z = 33.4..34.0 m + mid strobes
    kb.cylinder((0, 0, 33.2), (0, 0, 34.0), 0.24, 0.14, 12, "loc_emissive_beacon", bucket="raw")
    kb.hollow_tube((0, 0, 27.6), (0, 0, 28.0), 0.36, 0.18, segs=12, mat="loc_emissive_beacon", bucket="raw")

    kb.add_collider_box(-2.9, -2.9, 0.0, 2.9, 2.9, 14.5)
    kb.add_collider_box(-1.2, -1.2, 14.5, 1.2, 1.2, 34.0)
    kb.add_socket("mast_base", (0.0, 0.0, 0.0), (0, 0, -1), "roof_crown")


@city_component(
    "Tower Crowns & Domes",
    "Rooftop Starship Pad Deck",
    "16x16m cantilevered rooftop shuttle/starship landing pad with octagonal reticle, chevrons & strobes",
)
def cc_crown_helipad_deck(kb: KitBuilder) -> None:
    R = 7.80
    z_deck = 1.85

    # Heavy structural steel truss cradle elevating deck 1.85 m above roof
    kb.chamfer_box(-5.2, -5.2, 0.0, 5.2, 5.2, 1.25, 1.6, "loc_dark_metal", bucket="chunky")
    for i in range(8):
        ang = i * math.pi / 4.0
        kb.push_xform(Matrix.Rotation(ang, 4, "Z"))
        kb.prism_xz([
            (3.6, 0.0), (4.8, 0.0), (R - 0.35, z_deck - 0.38), (R - 1.2, z_deck - 0.38),
        ], -0.28, 0.28, "loc_industrial_steel", bucket="frame")
        kb.pop_xform()

    # Main octagonal aerospace-concrete landing pad slab (walkable top Z = 1.85 m)
    kb.chamfer_box(-R, -R, z_deck - 0.45, R, R, z_deck, 2.85, "loc_concrete_deck", bucket="chunky")
    # Crisp raised perimeter white-cladding deck fascia collar
    kb.chamfer_box(-R - 0.20, -R - 0.20, z_deck - 0.52, R + 0.20, R + 0.20, z_deck - 0.08, 2.95, "loc_white_cladding", bucket="plate")

    # 100% Sci-Fi Starship Touchdown Deck Markings (NO helicopter "H"!)
    # Outer geometric octagonal alignment ring + recessed central thruster blast-deflector grate
    kb.hollow_tube((0, 0, z_deck - 0.02), (0, 0, z_deck + 0.03), 5.35, 5.02, segs=8, mat="loc_emissive_amber", bucket="raw")
    kb.chamfer_box(-2.20, -2.20, z_deck - 0.04, 2.20, 2.20, z_deck + 0.015, 0.55, "loc_dark_metal", bucket="frame")
    kb.chamfer_box(-1.85, -1.85, z_deck - 0.02, 1.85, 1.85, z_deck + 0.024, 0.45, "loc_trim_arch", bucket="fine", trim_band=6)
    # Central glowing cyan crosshair alignment reticle + center touchdown lock ring
    kb.hollow_tube((0, 0, z_deck - 0.01), (0, 0, z_deck + 0.035), 1.05, 0.85, segs=8, mat="loc_emissive_cyan", bucket="raw")
    for ang in (0, 90, 180, 270):
        kb.push_xform(Matrix.Rotation(math.radians(ang), 4, "Z"))
        kb.box(1.18, -0.14, z_deck - 0.01, 2.65, 0.14, z_deck + 0.032, "loc_emissive_cyan", bucket="raw")
        kb.pop_xform()
    # Bold L-shaped corner landing brackets at all 4 quadrants
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx, cy = sx * 3.55, sy * 3.55
            kb.box(min(cx, cx - sx * 1.15), cy - 0.18, z_deck - 0.01, max(cx, cx - sx * 1.15), cy + 0.18, z_deck + 0.03, "loc_emissive_warm", bucket="raw")
            kb.box(cx - 0.18, min(cy, cy - sy * 1.15), z_deck - 0.01, cx + 0.18, max(cy, cy - sy * 1.15), z_deck + 0.03, "loc_emissive_warm", bucket="raw")
    # Directional illuminated approach chevrons (`>>>`) along +Y approach lane
    for cy_off in (3.25, 4.15):
        kb.prism_xy([
            (0.0, cy_off - 0.45), (0.95, cy_off + 0.18), (0.95, cy_off + 0.46),
            (0.0, cy_off - 0.15), (-0.95, cy_off + 0.46), (-0.95, cy_off + 0.18),
        ], z_deck - 0.01, z_deck + 0.032, "loc_emissive_amber", bucket="raw")
    # Stenciled starport pad numeral plate ("01" via trim band 8) on -Y flank
    kb.box(-1.15, -4.35, z_deck - 0.01, 1.15, -3.15, z_deck + 0.025, "loc_trim_arch", bucket="fine", trim_band=8, trim_u=(0.01, 0.16))

    # Angled perimeter safety-net grating frame around all 8 octagonal edges (trim band 6: grating)
    for i in range(8):
        ang = i * math.pi / 4.0
        kb.push_xform(Matrix.Rotation(ang, 4, "Z"))
        # Edge sits at Y = R (for cardinals) or slightly closer for diagonals; use octagon apothem
        ap = R if (i % 2 == 0) else R * 1.01
        ew = 3.15 if (i % 2 == 0) else 2.25
        kb.prism_yz([
            (ap - 0.15, z_deck - 0.16), (ap + 1.05, z_deck - 0.02),
            (ap + 1.05, z_deck + 0.06), (ap - 0.15, z_deck - 0.08),
        ], -ew, ew, "loc_trim_arch", bucket="frame", trim_band=6)
        kb.pop_xform()

    # 4 corner elevated approach strobe beacon stanchions
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            bx, by = sx * 5.65, sy * 5.65
            kb.cylinder((bx, by, z_deck), (bx, by, z_deck + 0.42), 0.16, 0.14, 10, "loc_dark_metal", bucket="fine")
            kb.cylinder((bx, by, z_deck + 0.42), (bx, by, z_deck + 0.65), 0.14, 0.12, 10, "loc_emissive_cyan", bucket="raw")

    kb.add_collider_box(-R, -R, 0.0, R, R, z_deck)
    kb.add_socket("pad_base",   (0, 0, 0.0),    (0, 0, -1), "roof_crown")
    kb.add_socket("pad_center", (0, 0, z_deck), (0, 0,  1), "helipad")


@city_component(
    "Tower Crowns & Domes",
    "Geodesic Dome Rib Sector (30 deg)",
    "30-deg modular geodesic glass dome sector (R=18m) — 12 instances compose a full grand dome",
)
def cc_dome_rib_sector(kb: KitBuilder) -> None:
    # Spans azimuth theta in [-15 deg, +15 deg] around Z axis, radius DOME_R = 18.0 m, height DOME_H = 14.5 m
    # Stops at apex ring radius r_apex = 4.0 m so `cc_dome_apex_oculus` locks all 12 sectors cleanly!
    a0 = math.radians(-15.0)
    a1 = math.radians(15.0)
    am = 0.0
    r_apex = 4.0

    # Parametric oblate dome meridian curve (phi from 0 at base to phi_top where r = r_apex)
    n_tiers = 5
    phi_max = math.acos(r_apex / DOME_R)  # ~1.346 rad

    def dome_pt(phi: float, theta: float, dr: float = 0.0) -> Tuple[float, float, float]:
        r = (DOME_R + dr) * math.cos(phi)
        z = 1.65 + (DOME_H - 1.65 + dr * 0.65) * math.sin(phi)
        return (r * math.cos(theta), r * math.sin(theta), z)

    # Lower battered concrete/white colonnade plinth arc (Z = 0.0 to 1.75 m)
    p_bot = [
        ((DOME_R - 0.85) * math.cos(a0), (DOME_R - 0.85) * math.sin(a0), 0.0),
        ((DOME_R + 0.55) * math.cos(a0), (DOME_R + 0.55) * math.sin(a0), 0.0),
        ((DOME_R + 0.55) * math.cos(a1), (DOME_R + 0.55) * math.sin(a1), 0.0),
        ((DOME_R - 0.85) * math.cos(a1), (DOME_R - 0.85) * math.sin(a1), 0.0),
    ]
    p_top = [
        ((DOME_R - 0.72) * math.cos(a0), (DOME_R - 0.72) * math.sin(a0), 1.72),
        ((DOME_R + 0.25) * math.cos(a0), (DOME_R + 0.25) * math.sin(a0), 1.72),
        ((DOME_R + 0.25) * math.cos(a1), (DOME_R + 0.25) * math.sin(a1), 1.72),
        ((DOME_R - 0.72) * math.cos(a1), (DOME_R - 0.72) * math.sin(a1), 1.72),
    ]
    kb.loft_rings([p_bot, p_top], mat="loc_concrete_deck", bucket="chunky")

    # Primary curved aerospace-white structural arch rib running along theta = a0 (each sector owns its left rib!)
    rib_rings = []
    inner_rib_rings = []
    for k in range(n_tiers + 1):
        phi = phi_max * (k / n_tiers)
        t_w = 0.017 * (1.0 + 0.6 * (k / n_tiers))  # angular half-width roughly constant ~0.30 m
        # Outer white cladding arch flange
        rib_rings.append([
            dome_pt(phi, a0 - t_w, -0.10),
            dome_pt(phi, a0 + t_w, -0.10),
            dome_pt(phi, a0 + t_w * 0.75, 0.58),
            dome_pt(phi, a0 - t_w * 0.75, 0.58),
        ])
        # Inner dark-titanium steel web chord
        inner_rib_rings.append([
            dome_pt(phi, a0 - t_w * 0.55, -0.72),
            dome_pt(phi, a0 + t_w * 0.55, -0.72),
            dome_pt(phi, a0 + t_w * 0.55, -0.08),
            dome_pt(phi, a0 - t_w * 0.55, -0.08),
        ])
    kb.loft_rings(rib_rings, mat="loc_white_cladding", bucket="plate")
    kb.loft_rings(inner_rib_rings, mat="loc_dark_metal", bucket="frame")

    # Secondary center mullion arch rib at theta = 0 (slimmer dark steel)
    for k in range(n_tiers):
        phi0 = phi_max * (k / n_tiers)
        phi1 = phi_max * ((k + 1) / n_tiers)
        kb.cylinder(dome_pt(phi0, am, 0.04), dome_pt(phi1, am, 0.04), 0.11, 0.10, 8, "loc_dark_metal", bucket="frame")

    # Horizontal ring purlins, geodesic diagonal cross-bracing & faceted clear architectural glass panels!
    for k in range(n_tiers):
        phi0 = phi_max * (k / n_tiers)
        phi1 = phi_max * ((k + 1) / n_tiers)

        # Horizontal ring purlin chord at phi1
        kb.cylinder(dome_pt(phi1, a0, 0.08), dome_pt(phi1, am, 0.08), 0.13, 0.13, 8, "loc_industrial_steel", bucket="frame")
        kb.cylinder(dome_pt(phi1, am, 0.08), dome_pt(phi1, a1, 0.08), 0.13, 0.13, 8, "loc_industrial_steel", bucket="frame")

        # Geodesic diagonal steel bracing struts (creates unmistakable iconic dome lattice!)
        kb.cylinder(dome_pt(phi0, a0, -0.05), dome_pt(phi1, am, -0.05), 0.075, 0.075, 6, "loc_dark_metal", bucket="fine")
        kb.cylinder(dome_pt(phi0, a1, -0.05), dome_pt(phi1, am, -0.05), 0.075, 0.075, 6, "loc_dark_metal", bucket="fine")

        # Faceted double-glazed architectural glass panes (2 sub-panels across the 30 deg sector)
        for ta, tb in ((a0, am), (am, a1)):
            g_out = [
                dome_pt(phi0, ta, 0.04), dome_pt(phi0, tb, 0.04),
                dome_pt(phi1, tb, 0.04), dome_pt(phi1, ta, 0.04),
            ]
            g_in = [
                dome_pt(phi0, ta, -0.04), dome_pt(phi0, tb, -0.04),
                dome_pt(phi1, tb, -0.04), dome_pt(phi1, ta, -0.04),
            ]
            kb.loft_rings([g_in, g_out], mat="loc_glass_clear", bucket="raw")

    # Warm architectural uplight fixture & illuminated cyan rib accent at base of sector
    kb.cylinder(dome_pt(0.06, a0, 0.62), dome_pt(phi_max * 0.85, a0, 0.62), 0.055, 0.04, 6, "loc_emissive_cyan", bucket="raw")
    kb.box((DOME_R - 0.92) * math.cos(am) - 0.35, -0.42, 1.72, (DOME_R - 0.92) * math.cos(am) + 0.35, 0.42, 1.96, "loc_emissive_warm", bucket="raw")

    # Simple sector wedge collider
    kb.add_collider_box(r_apex, -DOME_R * 0.27, 0.0, DOME_R + 0.5, DOME_R * 0.27, DOME_H)
    kb.add_socket("dome_origin", (0.0, 0.0, 0.0), (0, 0, 1), "dome_center")
    kb.add_socket("apex_ring",   (0.0, 0.0, DOME_H - 0.25), (0, 0, 1), "dome_apex")


@city_component(
    "Tower Crowns & Domes",
    "Dome Apex Oculus Ring",
    "8.6m diameter circular tension skylight oculus crown locking 12 geodesic dome sectors",
)
def cc_dome_apex_oculus(kb: KitBuilder) -> None:
    segs = 24
    r_outer = 4.35
    r_inner = 2.75

    # Primary sculpted aerospace-white tension compression collar ring
    kb.hollow_tube((0, 0, 0.0), (0, 0, 1.15), r_outer, r_inner, segs=segs, mat="loc_white_cladding", bucket="chunky")
    kb.hollow_tube((0, 0, 1.10), (0, 0, 1.55), r_outer - 0.18, r_inner + 0.18, segs=segs, mat="loc_dark_metal", bucket="frame")

    # Inner glowing cyan oculus halo ring visible from both inside & outside the dome!
    kb.hollow_tube((0, 0, 0.12), (0, 0, 0.42), r_inner + 0.08, r_inner - 0.10, segs=segs, mat="loc_emissive_cyan", bucket="raw")
    kb.hollow_tube((0, 0, 1.25), (0, 0, 1.48), r_outer + 0.06, r_outer - 0.08, segs=segs, mat="loc_emissive_cyan", bucket="raw")

    # Raised central glass skylight lantern cupola & 12 radial steel ribs
    kb.cylinder((0, 0, 1.45), (0, 0, 2.38), r_inner + 0.15, 0.95, segs=segs, mat="loc_glass_clear", bucket="raw")
    for i in range(12):
        ang = 2.0 * math.pi * i / 12.0
        ca, sa = math.cos(ang), math.sin(ang)
        kb.cylinder((ca * (r_outer - 0.10), sa * (r_outer - 0.10), 1.48), (ca * 0.90, sa * 0.90, 2.48), 0.11, 0.09, 8, "loc_white_cladding", bucket="frame")

    # Central atmospheric vent cap & twin slim beacon antennas
    kb.cylinder((0, 0, 2.38), (0, 0, 2.95), 1.18, 0.85, segs=16, mat="loc_dark_metal", bucket="plate")
    kb.cylinder((0, 0, 2.95), (0, 0, 3.25), 0.72, 0.45, segs=16, mat="loc_white_cladding", bucket="plate")
    kb.cylinder((0, 0, 3.25), (0, 0, 5.40), 0.07, 0.03, 8, "loc_industrial_steel", bucket="fine")
    kb.cylinder((0, 0, 5.35), (0, 0, 5.65), 0.09, 0.07, 8, "loc_emissive_beacon", bucket="raw")

    kb.add_collider_box(-r_outer, -r_outer, 0.0, r_outer, r_outer, 3.25)
    kb.add_socket("oculus_mount", (0.0, 0.0, 0.0), (0, 0, -1), "dome_apex")


# ==============================================================================================
# CATEGORY 4: WALKABLE CIVIC INTERIOR KIT (5 PARTS — PAIRS WITH `atomic.py`!)
# ==============================================================================================

@city_component(
    "Walkable Civic Interior",
    "Atrium Vault Arch Rib",
    "16m sweeping structural interior concourse vault rib with acoustic soffit & warm LED cove",
)
def cc_int_lobby_vault_rib(kb: KitBuilder) -> None:
    span_hx = 8.0   # 16.0 m clear grand concourse span (X in [-8, +8])
    H = 10.8        # 10.8 m grand triple-height atrium vault
    rib_hy = 0.85   # 1.7 m rib depth along concourse Y

    # Sweeping parabolic/chamfered arch stations from X = -8.0 (Z=0) up over crown (Z=10.4) to X = +8.0 (Z=0)
    pts_outer = [
        (-span_hx, 0.0), (-span_hx, 5.2), (-7.2, 8.2), (-4.6, 10.3), (0.0, H),
        (4.6, 10.3), (7.2, 8.2), (span_hx, 5.2), (span_hx, 0.0),
    ]
    pts_inner = [
        (-span_hx + 1.05, 0.0), (-span_hx + 1.05, 4.9), (-6.35, 7.55), (-4.15, 9.25), (0.0, 9.75),
        (4.15, 9.25), (6.35, 7.55), (span_hx - 1.05, 4.9), (span_hx - 1.05, 0.0),
    ]

    # Build thick chamfered aerospace-white structural vault arch segments
    for i in range(len(pts_outer) - 1):
        p0, p1 = pts_outer[i], pts_outer[i + 1]
        q0, q1 = pts_inner[i], pts_inner[i + 1]
        kb.prism_xz([p0, p1, q1, q0], -rib_hy, rib_hy, "loc_white_cladding", bucket="plate")
        # Recessed dark structural flange ribs framing front & back edges of vault arch
        kb.prism_xz([p0, p1, q1, q0], -rib_hy - 0.14, -rib_hy + 0.08, "loc_dark_metal", bucket="frame")
        kb.prism_xz([p0, p1, q1, q0], rib_hy - 0.08, rib_hy + 0.14, "loc_dark_metal", bucket="frame")

    # Warm acoustic inner soffit ceiling panels & continuous recessed warm LED cove strips!
    for i in range(1, len(pts_inner) - 2):
        q0, q1 = pts_inner[i], pts_inner[i + 1]
        v0 = Vector((q0[0], 0.0, q0[1]))
        v1 = Vector((q1[0], 0.0, q1[1]))
        d = (v1 - v0).normalized()
        n_in = Vector((d.z, 0.0, -d.x))  # inward normal toward hall center
        if n_in.dot(Vector((-0.5 * (q0[0] + q1[0]), 0.0, 2.0 - 0.5 * (q0[1] + q1[1])))) < 0:
            n_in = -n_in
        r0 = (q0[0] + n_in.x * 0.08, q0[1] + n_in.z * 0.08)
        r1 = (q1[0] + n_in.x * 0.08, q1[1] + n_in.z * 0.08)
        kb.prism_xz([q0, q1, r1, r0], -rib_hy + 0.24, rib_hy - 0.24, "loc_interior_finish", bucket="frame")
        # Twin glowing warm LED cove lines running along arch underside
        for sy in (-rib_hy + 0.16, rib_hy - 0.16):
            kb.prism_xz([q0, q1, r1, r0], sy - 0.055, sy + 0.055, "loc_emissive_warm", bucket="raw")

    # Heavy dark-titanium column base plinths at X = +/- 7.5 m
    for sx in (-1.0, 1.0):
        x0, x1 = (span_hx - 1.18, span_hx + 0.08) if sx > 0 else (-span_hx - 0.08, -span_hx + 1.18)
        kb.box(x0, -rib_hy - 0.22, 0.0, x1, rib_hy + 0.22, 1.15, "loc_dark_metal", bucket="chunky")

    # Longitudinal overhead ceiling tie purlins protruding +/- 3.2 m in Y to connect adjacent vault ribs!
    for px, pz in ((-5.4, 8.75), (-2.6, 9.85), (0.0, 10.15), (2.6, 9.85), (5.4, 8.75)):
        kb.box(px - 0.18, -3.20, pz - 0.20, px + 0.18, 3.20, pz + 0.20, "loc_dark_metal", bucket="frame")
    # Overhead continuous skylight roof deck cap above arch (blocks outdoor sky leaks cleanly!)
    kb.box(-span_hx, -3.20, H - 0.12, span_hx, 3.20, H + 0.18, "loc_dark_metal", bucket="frame")
    kb.box(-2.40, -3.20, H - 0.16, 2.40, 3.20, H - 0.02, "loc_glass_clear", bucket="raw")

    kb.add_collider_box(-span_hx, -rib_hy, 0.0, -span_hx + 1.15, rib_hy, 5.5)
    kb.add_collider_box(span_hx - 1.15, -rib_hy, 0.0, span_hx, rib_hy, 5.5)
    kb.add_socket("rib_center", (0.0, 0.0, 0.0), (0, 0, 1), "concourse")


@city_component(
    "Walkable Civic Interior",
    "Holo Directory Monolith",
    "Central civic lobby info monolith with 4-sided backlit displays, holo crown & concierge plinth",
)
def cc_int_holo_monolith(kb: KitBuilder) -> None:
    # Stepped circular reception plinth (R = 2.4 m, walkable kick reveal)
    kb.cylinder((0, 0, 0.0), (0, 0, 0.18), 2.45, 2.38, segs=24, mat="loc_dark_metal", bucket="chunky")
    kb.hollow_tube((0, 0, 0.16), (0, 0, 0.24), 2.35, 2.15, segs=24, mat="loc_emissive_cyan", bucket="raw")
    kb.cylinder((0, 0, 0.22), (0, 0, 0.42), 2.28, 2.18, segs=24, mat="loc_interior_finish", bucket="plate")

    # Curved ergonomic concierge information counter wrapping around monolith base (Z = 0.42..1.24)
    kb.hollow_tube((0, 0, 0.42), (0, 0, 1.12), 1.98, 1.52, segs=20, mat="loc_white_cladding", bucket="plate")
    kb.hollow_tube((0, 0, 1.12), (0, 0, 1.24), 2.08, 1.46, segs=20, mat="loc_dark_metal", bucket="frame")
    kb.hollow_tube((0, 0, 1.02), (0, 0, 1.10), 2.02, 1.94, segs=20, mat="loc_emissive_warm", bucket="raw")

    # Central sculpted octagonal aerospace directory totem rising to Z = 4.9 m
    kb.chamfer_box(-0.78, -0.78, 0.42, 0.78, 0.78, 4.75, 0.28, "loc_dark_metal", bucket="chunky")
    kb.chamfer_box(-0.88, -0.88, 4.65, 0.88, 0.88, 5.15, 0.32, "loc_white_cladding", bucket="plate")

    # 4-sided recessed high-contrast backlit cyan transit & departure screens
    for ang in (0, 90, 180, 270):
        kb.push_xform(Matrix.Rotation(math.radians(ang), 4, "Z"))
        kb.box(-0.46, 0.76, 1.52, 0.46, 0.84, 4.18, "loc_white_cladding", bucket="frame")
        kb.box(-0.38, 0.82, 1.64, 0.38, 0.87, 4.06, "loc_emissive_cyan", bucket="raw")
        # Horizontal UI header divider bar
        kb.box(-0.40, 0.85, 3.55, 0.40, 0.89, 3.63, "loc_dark_metal", bucket="fine")
        kb.pop_xform()

    # Floating holographic projection ring halo encircling top of monolith (Z = 4.35 m)
    kb.hollow_tube((0, 0, 4.30), (0, 0, 4.52), 1.68, 1.42, segs=24, mat="loc_white_cladding", bucket="frame")
    kb.hollow_tube((0, 0, 4.34), (0, 0, 4.48), 1.44, 1.34, segs=24, mat="loc_emissive_cyan", bucket="raw")
    for i in range(4):
        ang = i * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        kb.cylinder((ca * 0.76, sa * 0.76, 4.42), (ca * 1.48, sa * 1.48, 4.42), 0.045, 0.045, 8, "loc_industrial_steel", bucket="fine")

    kb.add_collider_box(-2.4, -2.4, 0.0, 2.4, 2.4, 5.15)
    kb.add_socket("monolith_base", (0.0, 0.0, 0.0), (0, 0, -1), "prop")


@city_component(
    "Walkable Civic Interior",
    "Interior Mezzanine Balcony",
    "8x4.4m cantilevered interior gallery deck with frameless glass balustrade & lit soffit",
)
def cc_int_mezzanine_balcony(kb: KitBuilder) -> None:
    hw = BAY_W * 0.5  # 4.0 m
    # Gallery floor sits exact at Z = 0.0 (so place at Z = 3.6 m matching `int_modular_stairs`!),
    # depth Y in [-2.2, +2.2], overlooking open atrium on +Y side!
    kb.box(-hw, -2.20, -0.44, hw, 2.15, -0.04, "loc_white_cladding", bucket="plate")
    kb.box(-hw, -2.18, -0.05, hw, 1.98, 0.0, "loc_interior_finish", bucket="plate")

    # Sculpted chamfered front fascia beam along +Y atrium edge + recessed warm under-deck wash
    kb.prism_yz([
        (1.65, -0.52), (2.25, -0.34), (2.28, 0.04), (1.92, 0.04), (1.65, -0.44),
    ], -hw, hw, "loc_dark_metal", bucket="frame")
    kb.box(-hw + 0.16, 1.72, -0.48, hw - 0.16, 1.98, -0.40, "loc_emissive_warm", bucket="raw")
    kb.box(-hw + 0.16, 2.24, -0.24, hw - 0.16, 2.31, -0.14, "loc_emissive_cyan", bucket="raw")

    # 3 heavy cantilevered structural support brackets beneath gallery deck
    for bx in (-3.2, 0.0, 3.2):
        kb.prism_yz([
            (-2.20, -1.25), (1.85, -0.44), (1.85, -0.36), (-2.20, -0.36),
        ], bx - 0.18, bx + 0.18, "loc_dark_metal", bucket="frame")

    # Frameless clear glass safety balustrade (height 1.12 m) + brushed titanium handrail & stanchions
    ry = 2.04
    kb.box(-hw + 0.06, ry - 0.02, 0.06, hw - 0.06, ry + 0.02, 1.10, "loc_glass_clear", bucket="raw")
    kb.box(-hw, ry - 0.06, 0.0, hw, ry + 0.06, 0.09, "loc_dark_metal", bucket="frame")
    kb.cylinder((-hw, ry, 1.13), (hw, ry, 1.13), 0.032, 0.032, 10, "loc_trim_arch", bucket="fine", trim_band=5)
    for px in (-3.85, -1.92, 0.0, 1.92, 3.85):
        kb.box(px - 0.04, ry - 0.055, 0.0, px + 0.04, ry + 0.055, 1.12, "loc_dark_metal", bucket="fine")

    kb.add_collider_box(-hw, -2.20, -0.44, hw, 2.20, 0.0, tag="floor")
    kb.add_collider_box(-hw, ry - 0.08, 0.0, hw, ry + 0.08, 1.15, tag="railing")
    kb.add_socket("mezz_left",  (-hw, 0.0, 0.0), (-1, 0, 0), "bay_edge")
    kb.add_socket("mezz_right", ( hw, 0.0, 0.0), ( 1, 0, 0), "bay_edge")


@city_component(
    "Walkable Civic Interior",
    "Civic Planter & Bench",
    "6m sculpted architectural wrap-around bench with illuminated planter bed & stylized foliage",
)
def cc_int_planter_bench(kb: KitBuilder) -> None:
    # Recessed dark-metal toe-kick base with warm under-bench ambient glow
    kb.chamfer_box(-2.85, -1.15, 0.0, 2.85, 1.15, 0.14, 0.35, "loc_dark_metal", bucket="frame")
    kb.chamfer_box(-2.76, -1.06, 0.04, 2.76, 1.06, 0.11, 0.32, "loc_emissive_warm", bucket="raw")

    # Sculpted bevelled aerospace-white wrap-around bench deck (seat height = 0.48 m)
    kb.chamfer_box(-3.00, -1.30, 0.14, 3.00, 1.30, 0.48, 0.42, "loc_white_cladding", bucket="plate")
    # Slatted warm interior seating cushions along +Y and -Y sides
    for sy in (-1.0, 1.0):
        yc = sy * 0.96
        kb.box(-2.45, yc - 0.28, 0.46, 2.45, yc + 0.28, 0.54, "loc_interior_finish", bucket="frame")
        for ax in (-1.65, 0.0, 1.65):
            kb.box(ax - 0.04, yc - 0.24, 0.52, ax + 0.04, yc + 0.24, 0.68, "loc_dark_metal", bucket="fine")

    # Raised central chamfered dark-titanium planter & architectural light-feature trough (Z = 0.48 to 0.94 m)
    kb.chamfer_box(-2.25, -0.58, 0.48, 2.25, 0.58, 0.94, 0.26, "loc_dark_metal", bucket="chunky")
    kb.chamfer_box(-2.08, -0.42, 0.78, 2.08, 0.42, 0.90, 0.20, "loc_concrete_deck", bucket="frame")

    # Sculpted modern civic interior centerpiece: stepped dark-slate terraced rockery +
    # 3 translucent glass-and-titanium architectural light fins + warm uplight bollards!
    for tx, th in ((-1.32, 1.38), (0.0, 1.68), (1.32, 1.38)):
        # Brushed titanium & dark-metal architectural lantern stanchion frame
        kb.box(tx - 0.14, -0.14, 0.88, tx + 0.14, 0.14, 1.06, "loc_industrial_steel", bucket="frame")
        kb.box(tx - 0.045, -0.22, 1.04, tx + 0.045, 0.22, 0.88 + th, "loc_dark_metal", bucket="frame")
        # Frosted glass light fin blade + warm glowing core filament
        kb.box(tx - 0.02, -0.18, 1.08, tx + 0.02, 0.18, 0.82 + th, "loc_glass_clear", bucket="raw")
        kb.box(tx - 0.03, -0.05, 1.12, tx + 0.03, 0.05, 0.76 + th, "loc_emissive_warm", bucket="raw")
        # Top brushed-steel cap
        kb.box(tx - 0.08, -0.24, 0.84 + th, tx + 0.08, 0.24, 0.90 + th, "loc_white_cladding", bucket="fine")
    # Sculpted geometric dark-slate planter stones & low architectural shrubs flanking the light fins
    for sx, sy, rad, sh in ((-0.68, 0.10, 0.28, 0.26), (0.68, -0.10, 0.28, 0.26), (-1.78, 0.0, 0.22, 0.20), (1.78, 0.0, 0.22, 0.20)):
        kb.chamfer_box(sx - rad, sy - rad * 0.8, 0.88, sx + rad, sy + rad * 0.8, 0.88 + sh, rad * 0.35, "loc_dark_metal", bucket="frame")

    kb.add_collider_box(-3.0, -1.3, 0.0, 3.0, 1.3, 0.95)
    kb.add_socket("bench_base", (0.0, 0.0, 0.0), (0, 0, -1), "prop")


@city_component(
    "Walkable Civic Interior",
    "Grand Atrium Column",
    "2x2x10.8m sculpted fluted triple-height civic interior column with vertical warm light slots",
)
def cc_int_atrium_column(kb: KitBuilder) -> None:
    H = 10.8

    # Heavy chamfered dark-titanium & stone column plinth base (Z = 0 to 1.25 m)
    kb.chamfer_box(-1.02, -1.02, 0.0, 1.02, 1.02, 0.48, 0.32, "loc_dark_metal", bucket="chunky")
    kb.chamfer_box(-0.88, -0.88, 0.48, 0.88, 0.88, 1.28, 0.28, "loc_concrete_deck", bucket="chunky")

    # Fluted chamfered aerospace-white structural shaft (Z = 1.28 to 9.35 m)
    kb.chamfer_box(-0.74, -0.74, 1.28, 0.74, 0.74, 9.35, 0.24, "loc_white_cladding", bucket="plate")

    # Mezzanine structural collar bracket at Z = 3.20..3.85 m (snaps cleanly to mezzanine deck!)
    kb.chamfer_box(-0.92, -0.92, 3.16, 0.92, 0.92, 3.74, 0.28, "loc_dark_metal", bucket="frame")
    kb.chamfer_box(-0.86, -0.86, 6.72, 0.86, 0.86, 7.05, 0.26, "loc_dark_metal", bucket="frame")

    # 4 vertical dark reveal channels + recessed warm-white architectural light strips
    for ang in (0, 90, 180, 270):
        kb.push_xform(Matrix.Rotation(math.radians(ang), 4, "Z"))
        kb.box(-0.18, 0.70, 1.32, 0.18, 0.82, 9.25, "loc_dark_metal", bucket="frame")
        kb.box(-0.06, 0.78, 1.55, 0.06, 0.85, 9.05, "loc_emissive_warm", bucket="raw")
        kb.pop_xform()

    # Flared structural architectural capital head (Z = 9.35 to 10.8 m)
    r0 = [(-0.74, -0.74, 9.35), (0.74, -0.74, 9.35), (0.74, 0.74, 9.35), (-0.74, 0.74, 9.35)]
    r1 = [(-1.18, -1.18, H), (1.18, -1.18, H), (1.18, 1.18, H), (-1.18, 1.18, H)]
    kb.loft_rings([r0, r1], mat="loc_white_cladding", bucket="plate")
    kb.box(-1.22, -1.22, H - 0.24, 1.22, 1.22, H, "loc_dark_metal", bucket="frame")

    kb.add_collider_box(-1.02, -1.02, 0.0, 1.02, 1.02, H)
    kb.add_socket("col_bottom", (0, 0, 0.0), (0, 0, -1), "column")
    kb.add_socket("col_top",    (0, 0, H),   (0, 0,  1), "column")


# ==============================================================================================
# Build & Export Pipeline (GLBs + Collision GLBs + city_components.json)
# ==============================================================================================

def build_city_component(name: str, load_textures: bool = True) -> Tuple[bpy.types.Object, bpy.types.Object, list]:
    """Builds one registered Tier-1 City modular component into the active Blender scene."""
    spec = CITY_COMPONENTS[name]
    kb = KitBuilder(name)
    spec["build"](kb)
    obj, col_obj = kb.finish(load_textures=load_textures)
    return obj, col_obj, kb.sockets


def export_all_city_components(out_dir: str = CITY_MOD_OUT_DIR, load_textures: bool = False) -> dict:
    """Exports every Tier-1 City component as <name>.glb + <name>_c.glb + city_components.json."""
    t0 = time.time()
    os.makedirs(out_dir, exist_ok=True)
    catalogue = {
        "bay_w_m": BAY_W,
        "pier_w_m": PIER_W,
        "story_h_m": STORY_H,
        "tier_h_m": TIER_H,
        "hangar_h_m": HANGAR_H,
        "dome_r_m": DOME_R,
        "component_count": len(CITY_COMPONENTS),
        "materials": {k: v["ue_mi"] for k, v in MATERIAL_SPECS.items()},
        "components": {},
    }

    print(f"[city_components] Building & exporting {len(CITY_COMPONENTS)} Tier-1 city components -> {out_dir}", flush=True)
    for name, spec in CITY_COMPONENTS.items():
        clear_scene()
        obj, col_obj, sockets = build_city_component(name, load_textures=load_textures)

        glb_path = os.path.join(out_dir, f"{name}.glb")
        export_glb(obj, glb_path)

        col_tris = 0
        col_file = None
        if col_obj is not None:
            col_obj.data.calc_loop_triangles()
            col_tris = len(col_obj.data.loop_triangles)
            col_file = f"{name}_c.glb"
            export_glb(col_obj, os.path.join(out_dir, col_file))

        bb = [Vector(c) for c in obj.bound_box]
        bmin = [round(min(v[i] for v in bb), 4) for i in range(3)]
        bmax = [round(max(v[i] for v in bb), 4) for i in range(3)]
        dims = [round(bmax[i] - bmin[i], 3) for i in range(3)]
        tris = len(obj.data.loop_triangles)
        mats = [m.name for m in obj.data.materials if m is not None]

        catalogue["components"][name] = {
            "category": spec["category"],
            "label": spec["label"],
            "description": spec["description"],
            "file": f"{name}.glb",
            "collision_file": col_file,
            "triangles": tris,
            "collision_triangles": col_tris,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "dimensions_m": dims,
            "materials": mats,
            "sockets": sockets,
        }
        print(
            f"  {name:26s} | {tris:5d} tris | col {col_tris:3d} tris | "
            f"dims {dims[0]:4.1f}x{dims[1]:4.1f}x{dims[2]:4.1f}m | {len(sockets)} sockets",
            flush=True,
        )

    cat_path = os.path.join(out_dir, "city_components.json")
    with open(cat_path, "w") as f:
        json.dump(catalogue, f, indent=2)
    print(f"[city_components] Wrote {cat_path} ({len(CITY_COMPONENTS)} components) in {time.time() - t0:.1f}s", flush=True)
    return catalogue


if __name__ == "__main__":
    export_all_city_components(load_textures=False)
