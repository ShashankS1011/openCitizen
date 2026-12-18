"""Tier 1 High-Detail Snappable Atomic Architectural Kit (28 Original Sci-Fi Components).

Design Language: Grounded Frontier Aerospace / Concord Industrial & Civic Architecture
  - Snap grid: GRID_M = 4.0 m horizontal, GRID_H = 3.6 m floor-to-floor, WALL_T = 0.28 m
  - Deep multi-layered silhouettes (3-4 planes of physical relief, chamfered structural ribs,
    recessed shadow gaps, bolted gussets, true louver blades, deep retaining skirts)
  - Every part carries crisp bevels, weighted normals, box+trim UVs, 'Wear' vertex colors,
    simple convex collision solids (<id>_c.glb), and explicit snap sockets.

Categories (28 parts total):
  A. Wall Bays (6)               : wall_industrial_ribbed, wall_civic_cladding, wall_window_bay,
                                   wall_airlock_door, wall_lobby_entrance, wall_corner_buttress
  B. Exterior Wall Flair (7)     : flair_pipe_manifold, flair_hvac_chiller, flair_exhaust_louver,
                                   flair_wall_lightbox, flair_service_ladder, flair_angled_canopy,
                                   flair_catwalk_balcony
  C. Roof Assemblies (5)         : roof_parapet_coping, roof_skylight_atrium, roof_exhaust_turbine,
                                   roof_radar_mast, roof_solar_radiator
  D. Foundations & Aprons (4)    : found_retaining_plinth, found_hazard_ramp,
                                   found_landing_pad_tile, found_plaza_curb_edge
  E. Interior Room Elements (6)  : int_concourse_floor, int_ceiling_truss, int_glass_partition,
                                   int_modular_stairs, int_elevator_frame, int_ops_console_bank

Usage (headless Blender):
  blender -b --factory-startup --python-exit-code 1 -P Tools/blender/loc_kit/atomic.py
"""

import json
import math
import os
import sys
import time

# Support running directly via `blender -b -P Tools/blender/loc_kit/atomic.py`
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

from loc_kit.geom import (  # noqa: E402
    ATOMIC_OUT_DIR,
    GRID_H,
    GRID_M,
    MATERIAL_SPECS,
    WALL_T,
    KitBuilder,
    clear_scene,
    export_glb,
)

M = GRID_M
H = GRID_H
T = WALL_T

ATOMIC_PARTS = {}


def atomic_part(category, label, description):
    """Registers a Tier-1 atomic architectural builder."""
    def deco(fn):
        ATOMIC_PARTS[fn.__name__] = {
            "name": fn.__name__,
            "category": category,
            "label": label,
            "description": description,
            "build": fn,
        }
        return fn
    return deco


def _wall_sockets(kb):
    """Standard snap sockets for a 4.0m x 3.6m wall bay centered at Y=0, exterior +Y."""
    kb.add_socket("wall_left",   (-M * 0.5, 0.0, 0.0), (-1, 0, 0), "wall_edge")
    kb.add_socket("wall_right",  ( M * 0.5, 0.0, 0.0), ( 1, 0, 0), "wall_edge")
    kb.add_socket("wall_bottom", (0.0, 0.0, 0.0),      (0, 0, -1), "storey")
    kb.add_socket("wall_top",    (0.0, 0.0, H),        (0, 0,  1), "storey")
    kb.add_socket("ext_mount",   (0.0, T * 0.5, H * 0.55), (0, 1, 0), "greeble")


# ==============================================================================================
# CATEGORY A: WALL BAYS (4.0m x 3.6m)
# ==============================================================================================

@atomic_part("Wall Bays", "Industrial Ribbed Wall", "Heavy steel frame, recessed corrugated bay, horizontal girder & gussets")
def wall_industrial_ribbed(kb: KitBuilder):
    hw = M * 0.5
    ht = T * 0.5

    # Core structural backing slab (recessed slightly so framing ribs sit proud)
    kb.box(-hw, -ht, 0.0, hw, ht - 0.04, H, "loc_industrial_steel", bucket="plate")
    # Clean interior liner face on -Y side
    kb.box(-hw + 0.04, -ht - 0.015, 0.16, hw - 0.04, -ht + 0.02, H - 0.14, "loc_interior_finish", bucket="plate")

    # Heavy concrete/dark-steel lower kick plinth with chamfered shoulder
    kb.prism_yz([(ht - 0.04, 0.0), (ht + 0.11, 0.0), (ht + 0.11, 0.36), (ht + 0.04, 0.48), (ht - 0.04, 0.48)],
                -hw, hw, "loc_concrete_deck", bucket="chunky")
    # Hazard kick trim inset near base
    kb.box(-hw + 0.22, ht + 0.095, 0.12, hw - 0.22, ht + 0.125, 0.26, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))

    # Left and right vertical exoskeleton I-columns
    for sx in (-1.0, 1.0):
        x_in = sx * (hw - 0.26)
        x_out = sx * hw
        x0, x1 = min(x_in, x_out), max(x_in, x_out)
        kb.box(x0, -ht - 0.02, 0.0, x1, ht + 0.09, H, "loc_dark_metal", bucket="chunky")
        # Chamfered knee gussets top & bottom
        kb.prism_yz([(ht + 0.05, 0.45), (ht + 0.22, 0.45), (ht + 0.09, 1.05), (ht + 0.05, 1.05)],
                    x0 + 0.03, x1 - 0.03, "loc_industrial_steel", bucket="frame")
        kb.prism_yz([(ht + 0.05, H - 0.65), (ht + 0.20, H - 0.18), (ht + 0.20, H), (ht + 0.05, H)],
                    x0 + 0.03, x1 - 0.03, "loc_industrial_steel", bucket="frame")

    # Top structural header girder + mid horizontal tie beam (trim band 2: girder)
    kb.box(-hw, -ht - 0.02, H - 0.28, hw, ht + 0.09, H, "loc_dark_metal", bucket="chunky")
    kb.box(-hw + 0.24, ht + 0.01, 1.72, hw - 0.24, ht + 0.12, 2.02, "loc_trim_arch", bucket="frame", trim_band=2)

    # Recessed upper & lower industrial ribbed/louvered armor plates
    for zb, zt in ((0.54, 1.66), (2.08, H - 0.34)):
        # 5 raised horizontal steel corrugation ribs across the bay
        for i in range(5):
            rz = zb + (zt - zb) * (i + 0.5) / 5.0
            kb.box(-hw + 0.30, ht - 0.04, rz - 0.055, hw - 0.30, ht + 0.035, rz + 0.055, "loc_industrial_steel", bucket="frame")
        # Twin vertical tension stiffeners
        for rx in (-0.65, 0.65):
            kb.box(rx - 0.05, ht - 0.02, zb - 0.02, rx + 0.05, ht + 0.075, zt + 0.02, "loc_dark_metal", bucket="frame")

    # Bolted stencil ID plate on upper-left quadrant (trim band 8: "01")
    kb.box(-1.58, ht + 0.035, 2.55, -0.78, ht + 0.085, 3.05, "loc_trim_arch", bucket="fine", trim_band=8, trim_u=(0.01, 0.16))

    kb.add_collider_box(-hw, -ht, 0.0, hw, ht + 0.10, H)
    _wall_sockets(kb)


@atomic_part("Wall Bays", "Civic Angled Cladding", "Sculpted aerospace white composite facade with shadow gaps & accent light")
def wall_civic_cladding(kb: KitBuilder):
    hw = M * 0.5
    ht = T * 0.5

    # Dark gunmetal structural shadow-gap sub-chassis
    kb.box(-hw, -ht, 0.0, hw, ht - 0.04, H, "loc_dark_metal", bucket="frame")
    # Clean interior composite finish
    kb.box(-hw + 0.03, -ht - 0.015, 0.14, hw - 0.03, -ht + 0.02, H - 0.12, "loc_interior_finish", bucket="plate")

    # Lower battered concrete/gunmetal architectural base band
    kb.prism_yz([(ht - 0.04, 0.0), (ht + 0.10, 0.0), (ht + 0.06, 0.42), (ht - 0.04, 0.42)],
                -hw, hw, "loc_dark_metal", bucket="chunky")

    # Sculpted chamfered aerospace white cladding plates (asymmetric crisp panel rhythm)
    # Upper wide hero angled cowl panel (projects outward slightly toward top like a sleek sci-fi facade)
    kb.prism_yz([
        (ht - 0.03, 1.98), (ht + 0.07, 2.02), (ht + 0.14, 3.12),
        (ht + 0.08, 3.38), (ht - 0.03, 3.38),
    ], -hw + 0.07, 0.78, "loc_white_cladding", bucket="plate")

    # Upper-right vertical service monolith panel
    kb.prism_yz([
        (ht - 0.03, 1.98), (ht + 0.09, 2.04), (ht + 0.13, 3.32), (ht - 0.03, 3.38),
    ], 0.86, hw - 0.07, "loc_white_cladding", bucket="plate")

    # Lower twin chamfered composite cladding plates
    for xa, xb in ((-hw + 0.07, -0.05), (0.05, hw - 0.07)):
        kb.prism_yz([
            (ht - 0.03, 0.48), (ht + 0.09, 0.52), (ht + 0.09, 1.72), (ht + 0.03, 1.80), (ht - 0.03, 1.80),
        ], xa, xb, "loc_white_cladding", bucket="plate")

    # Recessed technical louver intake in upper-right panel
    kb.box(1.06, ht + 0.08, 2.35, 1.72, ht + 0.135, 2.95, "loc_trim_arch", bucket="frame", trim_band=1)

    # Flush dark anodized horizontal reveal bar + slim cyan telemetry light strip
    kb.box(-hw + 0.04, ht - 0.01, 1.82, hw - 0.04, ht + 0.05, 1.96, "loc_dark_metal", bucket="frame")
    kb.box(-hw + 0.16, ht + 0.035, 1.865, hw - 0.16, ht + 0.062, 1.915, "loc_emissive_cyan", bucket="raw")

    # Crisp overhanging cornice fascia along top edge
    kb.prism_yz([
        (ht - 0.04, 3.42), (ht + 0.16, 3.44), (ht + 0.18, H), (ht - 0.04, H),
    ], -hw, hw, "loc_white_cladding", bucket="plate")

    kb.add_collider_box(-hw, -ht, 0.0, hw, ht + 0.14, H)
    _wall_sockets(kb)


@atomic_part("Wall Bays", "Recessed Glazed Window Bay", "Deep chamfered structural frame, sunshade brow, mullions & reflective glass")
def wall_window_bay(kb: KitBuilder):
    hw = M * 0.5
    ht = T * 0.5
    win_l, win_r = -1.48, 1.48
    win_b, win_t = 0.96, 2.96

    # Outer structural perimeter piers, spandrel below, and header above
    kb.box(-hw, -ht, 0.0, win_l, ht + 0.08, H, "loc_white_cladding", bucket="plate")
    kb.box(win_r, -ht, 0.0, hw, ht + 0.08, H, "loc_white_cladding", bucket="plate")
    kb.box(win_l, -ht, 0.0, win_r, ht + 0.05, win_b, "loc_white_cladding", bucket="plate")
    kb.box(win_l, -ht, win_t, win_r, ht + 0.08, H, "loc_white_cladding", bucket="plate")

    # Deep chamfered dark anodized outer window casing (trim band 4: window gasket)
    kb.box(win_l - 0.08, -ht + 0.02, win_b - 0.06, win_r + 0.08, ht + 0.12, win_b + 0.04, "loc_dark_metal", bucket="frame")
    kb.box(win_l - 0.08, -ht + 0.02, win_t - 0.04, win_r + 0.08, ht + 0.12, win_t + 0.06, "loc_dark_metal", bucket="frame")
    kb.box(win_l - 0.06, -ht + 0.02, win_b, win_l + 0.06, ht + 0.12, win_t, "loc_dark_metal", bucket="frame")
    kb.box(win_r - 0.06, -ht + 0.02, win_b, win_r + 0.06, ht + 0.12, win_t, "loc_dark_metal", bucket="frame")

    # Protruding aerodynamic sunshade brow above window + angled concrete/metal sill below
    kb.prism_yz([
        (ht + 0.04, win_t + 0.02), (ht + 0.42, win_t + 0.08),
        (ht + 0.42, win_t + 0.16), (ht + 0.04, win_t + 0.22),
    ], win_l - 0.16, win_r + 0.16, "loc_dark_metal", bucket="plate")
    kb.prism_yz([
        (ht + 0.02, win_b - 0.12), (ht + 0.22, win_b - 0.08),
        (ht + 0.22, win_b - 0.01), (ht + 0.02, win_b + 0.01),
    ], win_l - 0.10, win_r + 0.10, "loc_concrete_deck", bucket="chunky")

    # Recessed dark vertical mullions (3-pane rhythm) & upper transom bar
    for mx in (-0.48, 0.48):
        kb.box(mx - 0.04, -0.04, win_b + 0.02, mx + 0.04, ht + 0.03, win_t - 0.02, "loc_dark_metal", bucket="frame")
    kb.box(win_l + 0.04, -0.04, 2.42, win_r - 0.04, ht + 0.03, 2.50, "loc_dark_metal", bucket="frame")

    # Reflective curtain-wall glazing inset deep inside the reveal
    kb.box(win_l + 0.04, -0.02, win_b + 0.03, win_r - 0.04, 0.02, win_t - 0.03, "loc_curtain_glass", bucket="raw")

    # Subtle recessed lower spandrel cooling louver & interior sill bench
    kb.box(-1.10, ht + 0.02, 0.22, 1.10, ht + 0.075, 0.64, "loc_trim_arch", bucket="frame", trim_band=1)
    kb.box(win_l, -ht - 0.10, win_b - 0.04, win_r, -ht + 0.04, win_b + 0.03, "loc_interior_finish", bucket="frame")

    kb.add_collider_box(-hw, -ht, 0.0, hw, ht + 0.12, H)
    _wall_sockets(kb)


@atomic_part("Wall Bays", "Heavy Airlock Blast Door", "Octagonal pressure bulkhead frame, recessed sliding leaves & keycard panel")
def wall_airlock_door(kb: KitBuilder):
    hw = M * 0.5
    ht = T * 0.5
    dw = 0.92   # 1.84m clear doorway width
    dh = 2.42   # 2.42m clear doorway height

    # Heavy outer industrial steel jamb piers & overhead bulkhead header
    kb.box(-hw, -ht, 0.0, -dw - 0.16, ht + 0.06, H, "loc_industrial_steel", bucket="plate")
    kb.box(dw + 0.16, -ht, 0.0, hw, ht + 0.06, H, "loc_industrial_steel", bucket="plate")
    kb.box(-dw - 0.16, -ht, dh + 0.14, dw + 0.16, ht + 0.08, H, "loc_industrial_steel", bucket="plate")

    # Chamfered octagonal protruding pressure-bulkhead door collar (both +Y exterior and -Y interior)
    for y0, y1 in ((ht - 0.02, ht + 0.22), (-ht - 0.16, -ht + 0.02)):
        # Left jamb + angled top-left corner knee
        kb.prism_xz([
            (-dw - 0.26, 0.0), (-dw, 0.0), (-dw, dh - 0.34), (-dw + 0.32, dh),
            (-dw + 0.32, dh + 0.24), (-dw - 0.26, dh + 0.24),
        ], y0, y1, "loc_dark_metal", bucket="chunky")
        # Right jamb + angled top-right corner knee
        kb.prism_xz([
            (dw, 0.0), (dw + 0.26, 0.0), (dw + 0.26, dh + 0.24), (dw - 0.32, dh + 0.24),
            (dw - 0.32, dh), (dw, dh - 0.34),
        ], y0, y1, "loc_dark_metal", bucket="chunky")
        # Top lintel bridge
        kb.box(-dw + 0.30, y0, dh, dw - 0.30, y1, dh + 0.24, "loc_dark_metal", bucket="chunky")

    # Hazard striped threshold ramp & lintel warning bar (trim band 0: yellow/black)
    kb.box(-dw - 0.12, -ht - 0.18, 0.0, dw + 0.12, ht + 0.24, 0.05, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))
    kb.box(-dw + 0.10, ht + 0.18, dh + 0.04, dw - 0.10, ht + 0.245, dh + 0.20, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))

    # Dual recessed interlocking pneumatic blast door leaves (slightly cracked open 0.38m for unmistakable doorway readability, or walk-clear edges)
    for sx in (-1.0, 1.0):
        # Recessed leaf pocket visible in doorway jambs (leaves parked mostly open so players walk straight through!)
        x_edge = sx * (dw - 0.22)
        x_deep = sx * (dw + 0.06)
        xa, xb = min(x_edge, x_deep), max(x_edge, x_deep)
        kb.box(xa, -0.07, 0.05, xb, 0.07, dh - 0.04, "loc_white_cladding", bucket="plate")
        # Interlocking titanium teeth along door edge
        for iz in (0.45, 1.15, 1.85):
            kb.box(x_edge - sx * 0.04, -0.04, iz, x_edge + sx * 0.02, 0.04, iz + 0.24, "loc_dark_metal", bucket="fine")

    # Overhead hydraulic actuator housing + status beacon bar
    kb.chamfer_box(-1.05, ht + 0.04, dh + 0.28, 1.05, ht + 0.24, dh + 0.68, 0.08, "loc_white_cladding", bucket="plate")
    kb.box(-0.68, ht + 0.22, dh + 0.42, 0.68, ht + 0.265, dh + 0.54, "loc_emissive_amber", bucket="raw")
    # Twin pneumatic pistons
    for sx in (-0.82, 0.82):
        kb.cylinder((sx, ht + 0.16, dh + 0.20), (sx, ht + 0.16, dh + 0.72), 0.045, 0.045, 10, "loc_dark_metal", bucket="fine")

    # Keycard / biometric access panel mounted on right pier
    kb.box(dw + 0.34, ht + 0.05, 1.12, dw + 0.62, ht + 0.14, 1.56, "loc_dark_metal", bucket="fine")
    kb.box(dw + 0.38, ht + 0.13, 1.32, dw + 0.58, ht + 0.155, 1.50, "loc_emissive_cyan", bucket="raw")

    # Walkable collision leaves clear doorway opening!
    kb.add_collider_box(-hw, -ht, 0.0, -dw, ht + 0.22, H)
    kb.add_collider_box(dw, -ht, 0.0, hw, ht + 0.22, H)
    kb.add_collider_box(-dw, -ht, dh, dw, ht + 0.22, H)
    _wall_sockets(kb)
    kb.add_socket("door_pass", (0.0, 0.0, 0.0), (0, 1, 0), "doorway")


@atomic_part("Wall Bays", "Shopfront Lobby Entrance", "Sleek angled architectural portal, glazed entrance transom & glowing fascia")
def wall_lobby_entrance(kb: KitBuilder):
    hw = M * 0.5
    ht = T * 0.5
    ow = 1.24  # 2.48m wide grand entrance
    oh = 2.62  # 2.62m tall entrance

    # Sculpted angled white-cladding side pylons tapering outward at top
    for sx in (-1.0, 1.0):
        x0 = sx * ow
        x1 = sx * hw
        xa, xb = min(x0, x1), max(x0, x1)
        kb.prism_yz([
            (-ht, 0.0), (ht + 0.18, 0.0), (ht + 0.36, H), (-ht, H),
        ], xa, xb, "loc_white_cladding", bucket="plate")
        # Dark anodized inner reveal column
        rx = sx * (ow - 0.06)
        kb.box(min(rx, sx * ow), -ht - 0.02, 0.0, max(rx, sx * ow), ht + 0.24, H - 0.20, "loc_dark_metal", bucket="frame")

    # Cantilevered aerodynamic entrance canopy fascia across top
    kb.prism_yz([
        (-ht, oh), (ht + 0.56, oh + 0.08), (ht + 0.62, H), (-ht, H),
    ], -hw, hw, "loc_white_cladding", bucket="plate")
    # Glowing cyan architectural lobby signage strip embedded into fascia
    kb.box(-ow - 0.20, ht + 0.54, oh + 0.30, ow + 0.20, ht + 0.61, oh + 0.56, "loc_emissive_cyan", bucket="raw")
    # Dark framing bezel around sign
    kb.box(-ow - 0.26, ht + 0.50, oh + 0.24, ow + 0.26, ht + 0.58, oh + 0.30, "loc_dark_metal", bucket="frame")
    kb.box(-ow - 0.26, ht + 0.50, oh + 0.56, ow + 0.26, ht + 0.58, oh + 0.62, "loc_dark_metal", bucket="frame")
    # Warm soffit downlight strip under overhang
    kb.box(-ow + 0.10, ht + 0.16, oh + 0.01, ow - 0.10, ht + 0.38, oh + 0.04, "loc_emissive_warm", bucket="raw")

    # Side glass sidelights & recessed automatic sliding glass doors (open in center for clear walkthrough)
    for sx in (-1.0, 1.0):
        xa = sx * (ow - 0.06)
        xb = sx * (ow - 0.44)
        lo, hi = min(xa, xb), max(xa, xb)
        kb.box(lo, -0.02, 0.06, hi, 0.02, oh - 0.04, "loc_glass_clear", bucket="raw")
        kb.box(lo, -0.05, 0.02, hi, 0.05, 0.12, "loc_dark_metal", bucket="fine")
        kb.box(lo, -0.05, oh - 0.08, hi, 0.05, oh, "loc_dark_metal", bucket="fine")
        # Vertical stainless handle bar
        hx = sx * (ow - 0.38)
        kb.cylinder((hx, 0.06, 0.85), (hx, 0.06, 1.48), 0.018, 0.018, 8, "loc_trim_arch", bucket="fine", trim_band=5)

    # Flush stainless entrance threshold floor track
    kb.box(-ow, -ht - 0.06, 0.0, ow, ht + 0.18, 0.025, "loc_trim_arch", bucket="fine", trim_band=5)

    # Clear walkable doorway collision
    kb.add_collider_box(-hw, -ht, 0.0, -ow, ht + 0.30, H)
    kb.add_collider_box(ow, -ht, 0.0, hw, ht + 0.30, H)
    kb.add_collider_box(-ow, -ht, oh, ow, ht + 0.56, H)
    _wall_sockets(kb)
    kb.add_socket("door_pass", (0.0, 0.0, 0.0), (0, 1, 0), "doorway")


@atomic_part("Wall Bays", "Corner Structural Buttress", "Heavy battered chamfered corner pier with cable chase & tie plates")
def wall_corner_buttress(kb: KitBuilder):
    # Centered on corner grid node (0,0), spanning +/-0.48m in X,Y, height H = 3.6m
    # Stepped battered concrete/steel lower retaining boot
    kb.chamfer_box(-0.56, -0.56, 0.0, 0.56, 0.56, 0.62, 0.16, "loc_concrete_deck", bucket="chunky")
    kb.chamfer_box(-0.50, -0.50, 0.58, 0.50, 0.50, 0.92, 0.14, "loc_dark_metal", bucket="chunky")

    # Main chamfered structural core shaft
    kb.chamfer_box(-0.42, -0.42, 0.88, 0.42, 0.42, H - 0.36, 0.14, "loc_white_cladding", bucket="plate")

    # Heavy dark exoskeleton diagonal corner ribs on all 4 chamfer faces
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx, cy = sx * 0.34, sy * 0.34
            kb.box(cx - 0.09, cy - 0.09, 0.58, cx + 0.09, cy + 0.09, H - 0.24, "loc_dark_metal", bucket="frame")

    # Horizontal bolted titanium structural collar bands at z = 1.45m and 2.55m
    for bz in (1.42, 2.52):
        kb.chamfer_box(-0.46, -0.46, bz, 0.46, 0.46, bz + 0.20, 0.15, "loc_trim_arch", bucket="frame", trim_band=5)

    # Recessed vertical utility conduit on +Y face + slim vertical amber/cyan marker bar
    kb.cylinder((0.0, 0.44, 0.62), (0.0, 0.44, H - 0.34), 0.045, 0.045, 10, "loc_industrial_steel", bucket="fine")
    kb.box(-0.04, 0.42, 1.72, 0.04, 0.46, 2.42, "loc_emissive_cyan", bucket="raw")

    # Corbelled capital cap at top of storey
    kb.chamfer_box(-0.52, -0.52, H - 0.36, 0.52, 0.52, H, 0.16, "loc_dark_metal", bucket="chunky")

    kb.add_collider_box(-0.54, -0.54, 0.0, 0.54, 0.54, H)
    kb.add_socket("bottom", (0.0, 0.0, 0.0), (0, 0, -1), "storey")
    kb.add_socket("top",    (0.0, 0.0, H),   (0, 0,  1), "storey")
    kb.add_socket("wall_x", (0.42, 0.0, 0.0), (1, 0, 0), "wall_edge")
    kb.add_socket("wall_y", (0.0, 0.42, 0.0), (0, 1, 0), "wall_edge")


# ==============================================================================================
# CATEGORY B: EXTERIOR WALL FLAIR / GREEBLES (mount onto +Y wall face at Y = 0)
# ==============================================================================================

@atomic_part("Exterior Flair", "Pipe Manifold Wall-Rack", "Triple bundled pressure pipes, titanium collars, brackets & handwheel valve")
def flair_pipe_manifold(kb: KitBuilder):
    # Wall backing rail plate at Y = 0..0.06
    kb.box(-1.68, 0.0, 0.18, 1.68, 0.06, 1.32, "loc_dark_metal", bucket="frame")

    # 3 steel mounting stanchion rack brackets projecting outward to Y = 0.42
    for bx in (-1.25, 0.0, 1.25):
        kb.prism_yz([(0.04, 0.18), (0.42, 0.24), (0.42, 1.26), (0.04, 1.32)],
                    bx - 0.055, bx + 0.055, "loc_dark_metal", bucket="frame")

    # Triple parallel pressure pipes (varying radii) with 90-deg returns into wall sockets
    specs = [
        (0.38, 0.105, "loc_white_cladding"),
        (0.75, 0.085, "loc_industrial_steel"),
        (1.08, 0.065, "loc_industrial_steel"),
    ]
    for pz, rad, pmat in specs:
        pts = [(-1.58, 0.0, pz), (-1.58, 0.32, pz), (1.58, 0.32, pz), (1.58, 0.0, pz)]
        kb.pipe_run(pts, rad, segs=12, mat=pmat, bucket="frame", collars=True)
        # Wall flange escutcheon rings at both ends
        for ex in (-1.58, 1.58):
            kb.cylinder((ex, 0.0, pz), (ex, 0.08, pz), rad * 1.55, rad * 1.55, 12, "loc_dark_metal", bucket="fine")

    # Mid-span pressure regulator manifold block + rotary handwheel valve + amber pressure gauge
    kb.chamfer_box(-0.22, 0.16, 0.56, 0.22, 0.46, 0.94, 0.05, "loc_dark_metal", bucket="frame")
    kb.cylinder((0.0, 0.44, 0.75), (0.0, 0.56, 0.75), 0.03, 0.03, 10, "loc_trim_arch", bucket="fine", trim_band=5)
    # Valve wheel rim + spokes
    kb.hollow_tube((0.0, 0.54, 0.75), (0.0, 0.59, 0.75), 0.14, 0.10, 14, "loc_emissive_amber", bucket="fine")
    kb.box(-0.12, 0.55, 0.735, 0.12, 0.58, 0.765, "loc_dark_metal", bucket="fine")
    kb.box(-0.015, 0.55, 0.63, 0.015, 0.58, 0.87, "loc_dark_metal", bucket="fine")

    kb.add_collider_box(-1.68, 0.0, 0.18, 1.68, 0.58, 1.32)
    kb.add_socket("wall_mount", (0.0, 0.0, 0.75), (0, -1, 0), "greeble")


@atomic_part("Exterior Flair", "HVAC Cryo Chiller Pod", "Chamfered chiller housing, dual pitched fans, side louvers & coolant lines")
def flair_hvac_chiller(kb: KitBuilder):
    # Heavy wall-mounted L-brackets underneath
    for bx in (-0.86, 0.86):
        kb.prism_yz([(0.0, -0.35), (0.08, -0.35), (0.92, 0.0), (0.92, 0.12), (0.0, 0.12)],
                    bx - 0.07, bx + 0.07, "loc_dark_metal", bucket="chunky")

    # Main chamfered white-and-gunmetal aerospace chiller chassis
    kb.chamfer_box(-1.05, 0.06, 0.10, 1.05, 0.96, 1.44, 0.12, "loc_white_cladding", bucket="plate")
    # Dark recessed front intake face & top protective hood
    kb.box(-0.92, 0.88, 0.22, 0.92, 0.97, 1.30, "loc_dark_metal", bucket="frame")
    kb.prism_yz([(0.04, 1.42), (0.98, 1.42), (0.88, 1.56), (0.04, 1.56)], -0.98, 0.98, "loc_dark_metal", bucket="plate")

    # Dual circular fan shrouds with hubs and 6 pitched metallic impeller blades each
    for fx in (-0.44, 0.44):
        kb.hollow_tube((fx, 0.86, 0.76), (fx, 1.03, 0.76), 0.36, 0.30, 18, "loc_industrial_steel", bucket="frame")
        kb.cylinder((fx, 0.88, 0.76), (fx, 1.01, 0.76), 0.085, 0.072, 12, "loc_dark_metal", bucket="fine")
        for bi in range(6):
            ang = bi * math.pi / 3.0
            kb.push_xform(
                Matrix.Translation((fx, 0.94, 0.76))
                @ Matrix.Rotation(ang, 4, "Y")
                @ Matrix.Rotation(math.radians(24.0), 4, "X")
            )
            kb.box(0.07, -0.022, -0.048, 0.29, 0.022, 0.048, "loc_white_cladding", bucket="fine")
            kb.pop_xform()

    # Side cooling louver strips (trim band 1)
    for sx in (-1.0, 1.0):
        x0, x1 = (sx * 1.03, sx * 1.075)
        kb.box(min(x0, x1), 0.22, 0.30, max(x0, x1), 0.80, 1.24, "loc_trim_arch", bucket="frame", trim_band=1)

    # Twin insulated cryo feeder pipes exiting right side into wall
    for pz in (0.38, 0.62):
        kb.pipe_run([(1.02, 0.45, pz), (1.32, 0.45, pz), (1.32, 0.0, pz)], 0.055, 10, "loc_industrial_steel", bucket="frame")

    # Small amber operational indicator LED + warning strip
    kb.box(-0.92, 0.95, 1.32, -0.58, 0.99, 1.39, "loc_emissive_amber", bucket="raw")

    kb.add_collider_box(-1.08, 0.0, -0.35, 1.36, 1.04, 1.56)
    kb.add_socket("wall_mount", (0.0, 0.0, 0.75), (0, -1, 0), "greeble")


@atomic_part("Exterior Flair", "Recessed Exhaust Louver", "Heavy flanged steel exhaust hood with 8 angled physical louver blades")
def flair_exhaust_louver(kb: KitBuilder):
    w = 1.20  # 2.4m total width
    h = 1.20  # 1.2m height

    # Outer flanged dark steel frame
    kb.box(-w, 0.0, 0.0, w, 0.24, 0.10, "loc_dark_metal", bucket="frame")
    kb.box(-w, 0.0, h - 0.10, w, 0.24, h, "loc_dark_metal", bucket="frame")
    kb.box(-w, 0.0, 0.10, -w + 0.12, 0.24, h - 0.10, "loc_dark_metal", bucket="frame")
    kb.box(w - 0.12, 0.0, 0.10, w, 0.24, h - 0.10, "loc_dark_metal", bucket="frame")

    # Deep dark plenum backplate
    kb.box(-w + 0.10, 0.0, 0.08, w - 0.10, 0.05, h - 0.08, "loc_dark_metal", bucket="raw")

    # Angled protective rain hood cowling on top
    kb.prism_yz([(0.0, h - 0.02), (0.48, h - 0.14), (0.48, h - 0.05), (0.0, h + 0.10)],
                -w - 0.04, w + 0.04, "loc_industrial_steel", bucket="plate")

    # 8 individually modelled angled physical steel louver blades!
    for i in range(8):
        bz = 0.14 + i * 0.115
        kb.prism_yz([(0.05, bz + 0.065), (0.24, bz), (0.24, bz + 0.026), (0.05, bz + 0.092)],
                    -w + 0.12, w - 0.12, "loc_industrial_steel", bucket="fine")

    # Twin vertical safety divider mullions + perimeter hex bolts
    for vx in (-0.38, 0.38):
        kb.box(vx - 0.025, 0.04, 0.10, vx + 0.025, 0.25, h - 0.10, "loc_dark_metal", bucket="fine")
    for bx in (-w + 0.06, w - 0.06):
        for bz in (0.05, 0.42, 0.78, h - 0.05):
            kb.cylinder((bx, 0.23, bz), (bx, 0.27, bz), 0.022, 0.022, 6, "loc_trim_arch", bucket="fine", trim_band=5)

    kb.add_collider_box(-w - 0.04, 0.0, 0.0, w + 0.04, 0.48, h + 0.10)
    kb.add_socket("wall_mount", (0.0, 0.0, h * 0.5), (0, -1, 0), "greeble")


@atomic_part("Exterior Flair", "Wall Sconce & Lightbox Sign", "Cantilevered bevelled illuminated lightbox sign & architectural wash sconce")
def flair_wall_lightbox(kb: KitBuilder):
    w = 1.30  # 2.6m wide

    # Twin angled wall cantilever mounting arms
    for sx in (-0.92, 0.92):
        kb.prism_yz([(0.0, 0.06), (0.34, 0.14), (0.34, 0.62), (0.0, 0.70)],
                    sx - 0.06, sx + 0.06, "loc_dark_metal", bucket="frame")

    # Main chamfered dark anodized lightbox housing
    kb.chamfer_box(-w, 0.20, 0.08, w, 0.46, 0.70, 0.07, "loc_dark_metal", bucket="plate")
    # Crisp white aerospace trim cap along top and bottom rails
    kb.box(-w + 0.06, 0.24, 0.66, w - 0.06, 0.50, 0.74, "loc_white_cladding", bucket="frame")
    kb.box(-w + 0.06, 0.24, 0.04, w - 0.06, 0.50, 0.12, "loc_white_cladding", bucket="frame")

    # Backlit glowing cyan architectural display panel on +Y front face
    kb.box(-w + 0.12, 0.44, 0.16, w - 0.12, 0.48, 0.62, "loc_emissive_cyan", bucket="raw")
    # Vertical dark architectural frame ribs dividing the sign into 3 graphic zones
    for dx in (-0.52, 0.52):
        kb.box(dx - 0.025, 0.44, 0.14, dx + 0.025, 0.50, 0.64, "loc_dark_metal", bucket="fine")

    # Downward warm-white architectural wall-wash sconce strip on underside
    kb.box(-w + 0.22, 0.28, 0.02, w - 0.22, 0.42, 0.05, "loc_emissive_warm", bucket="raw")

    kb.add_collider_box(-w, 0.0, 0.02, w, 0.50, 0.74)
    kb.add_socket("wall_mount", (0.0, 0.0, 0.39), (0, -1, 0), "greeble")


@atomic_part("Exterior Flair", "Service Ladder & Safety Cage", "Full 3.6m vertical steel ladder with wall standoffs & protective safety hoops")
def flair_service_ladder(kb: KitBuilder):
    rail_x = 0.24
    rail_y = 0.18

    # Twin vertical side rails extending slightly past top landing (3.95m)
    for sx in (-rail_x, rail_x):
        kb.cylinder((sx, rail_y, 0.0), (sx, rail_y, H + 0.35), 0.026, 0.026, 10, "loc_dark_metal", bucket="fine")
        # Curved top grab return arms into roof edge
        kb.cylinder((sx, rail_y, H + 0.35), (sx, 0.0, H + 0.35), 0.026, 0.026, 10, "loc_dark_metal", bucket="fine")

    # 12 non-slip horizontal rungs
    for i in range(12):
        rz = 0.28 + i * 0.295
        kb.cylinder((-rail_x, rail_y, rz), (rail_x, rail_y, rz), 0.017, 0.017, 8, "loc_trim_arch", bucket="fine", trim_band=5)

    # Wall standoff mounting brackets (4 levels)
    for bz in (0.35, 1.40, 2.45, 3.45):
        for sx in (-rail_x, rail_x):
            kb.box(sx - 0.03, 0.0, bz - 0.04, sx + 0.03, rail_y + 0.02, bz + 0.04, "loc_dark_metal", bucket="fine")
            kb.box(sx - 0.06, 0.0, bz - 0.07, sx + 0.06, 0.03, bz + 0.07, "loc_industrial_steel", bucket="fine")

    # Protective safety cage wrapping upper 2.2m (starts at Z=1.55m so player walks underneath freely)
    cage_r = 0.42
    cage_cy = rail_y + 0.32
    ring_zs = (1.55, 2.25, 2.95, 3.62)
    segs = 10
    for rz in ring_zs:
        pts = []
        for k in range(segs + 1):
            ang = math.radians(-10.0 + 200.0 * k / segs)
            pts.append((math.cos(ang) * cage_r, cage_cy + math.sin(ang) * cage_r, rz))
        for k in range(segs):
            kb.cylinder(pts[k], pts[k + 1], 0.016, 0.016, 6, "loc_industrial_steel", bucket="fine")

    # 5 vertical flat cage guard straps connecting the hoops
    for deg in (10.0, 50.0, 90.0, 130.0, 170.0):
        ang = math.radians(deg)
        gx = math.cos(ang) * cage_r
        gy = cage_cy + math.sin(ang) * cage_r
        kb.cylinder((gx, gy, ring_zs[0]), (gx, gy, ring_zs[-1]), 0.014, 0.014, 6, "loc_dark_metal", bucket="fine")

    kb.add_collider_box(-cage_r, 0.0, 0.0, cage_r, cage_cy + cage_r, H + 0.36)
    kb.add_socket("wall_mount", (0.0, 0.0, H * 0.5), (0, -1, 0), "greeble")


@atomic_part("Exterior Flair", "Angled Structural Canopy", "4m wide sloped aerospace awning with steel gussets & warm LED soffit")
def flair_angled_canopy(kb: KitBuilder):
    hw = M * 0.5
    depth = 1.62

    # Wall mounting ledger channel
    kb.box(-hw, 0.0, 0.0, hw, 0.14, 0.54, "loc_dark_metal", bucket="frame")

    # 3 heavy cantilevered triangular steel gusset brackets
    for bx in (-hw + 0.24, 0.0, hw - 0.24):
        kb.prism_yz([(0.06, -0.44), (0.18, -0.44), (depth - 0.18, 0.06), (depth - 0.18, 0.20), (0.06, 0.44)],
                    bx - 0.065, bx + 0.065, "loc_dark_metal", bucket="chunky")

    # Sloped chamfered white composite roof deck
    kb.prism_yz([(0.06, 0.36), (depth, 0.06), (depth, 0.24), (depth - 0.12, 0.32), (0.06, 0.58)],
                -hw, hw, "loc_white_cladding", bucket="plate")

    # Front anodized aluminum rain gutter fascia & raised side weather curbs
    kb.box(-hw, depth - 0.08, 0.04, hw, depth + 0.04, 0.26, "loc_dark_metal", bucket="frame")
    for sx in (-hw, hw - 0.12):
        kb.prism_yz([(0.06, 0.52), (depth, 0.20), (depth, 0.30), (0.06, 0.64)], sx, sx + 0.12, "loc_dark_metal", bucket="frame")

    # Ribbed dark steel soffit underside + recessed warm LED wash light strips
    for rx in (-1.35, -0.68, 0.68, 1.35):
        kb.prism_yz([(0.14, 0.30), (depth - 0.12, 0.03), (depth - 0.12, 0.08), (0.14, 0.35)],
                    rx - 0.03, rx + 0.03, "loc_industrial_steel", bucket="fine")
    kb.box(-hw + 0.32, 0.55, 0.18, hw - 0.32, 0.78, 0.22, "loc_emissive_warm", bucket="raw")
    kb.box(-hw + 0.32, 1.05, 0.08, hw - 0.32, 1.24, 0.12, "loc_emissive_warm", bucket="raw")

    kb.add_collider_box(-hw, 0.0, 0.02, hw, depth + 0.04, 0.64)
    kb.add_socket("wall_mount", (0.0, 0.0, 0.28), (0, -1, 0), "greeble")


@atomic_part("Exterior Flair", "Cantilevered Catwalk Balcony", "4m x 1.5m perforated steel catwalk with diagonal struts & safety railing")
def flair_catwalk_balcony(kb: KitBuilder):
    hw = M * 0.5
    depth = 1.52

    # Heavy diagonal under-deck I-beam support struts (Z from -1.05 up to 0.0)
    for bx in (-hw + 0.26, 0.0, hw - 0.26):
        kb.prism_yz([(0.0, -1.05), (0.16, -1.05), (depth - 0.12, -0.18), (depth - 0.12, -0.04), (0.0, -0.04)],
                    bx - 0.06, bx + 0.06, "loc_dark_metal", bucket="chunky")

    # Structural steel deck perimeter frame (trim band 2: girder)
    kb.box(-hw, 0.0, -0.18, hw, 0.12, 0.0, "loc_dark_metal", bucket="frame")
    kb.box(-hw, depth - 0.12, -0.18, hw, depth, 0.0, "loc_trim_arch", bucket="frame", trim_band=2)
    kb.box(-hw, 0.0, -0.18, -hw + 0.12, depth, 0.0, "loc_dark_metal", bucket="frame")
    kb.box(hw - 0.12, 0.0, -0.18, hw, depth, 0.0, "loc_dark_metal", bucket="frame")

    # Perforated steel grating walkway deck at Z = 0.0 (trim band 6: catwalk grating)
    kb.box(-hw + 0.08, 0.08, -0.06, hw - 0.08, depth - 0.08, 0.0, "loc_trim_arch", bucket="plate", trim_band=6)

    # Yellow/black hazard toe-kick curb along front edge (trim band 0)
    kb.box(-hw, depth - 0.05, 0.0, hw, depth + 0.02, 0.16, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))

    # Tubular steel safety railing stanchions + top & mid handrails (1.10m height)
    rail_h = 1.10
    post_xs = (-hw + 0.08, -0.68, 0.68, hw - 0.08)
    for px in post_xs:
        kb.cylinder((px, depth - 0.05, 0.0), (px, depth - 0.05, rail_h), 0.028, 0.028, 10, "loc_dark_metal", bucket="fine")
        # Stanchion base flange
        kb.box(px - 0.06, depth - 0.11, 0.0, px + 0.06, depth + 0.01, 0.04, "loc_industrial_steel", bucket="fine")
    # Horizontal rails
    for rz, rad in ((rail_h, 0.028), (0.62, 0.020)):
        kb.cylinder((-hw + 0.06, depth - 0.05, rz), (hw - 0.06, depth - 0.05, rz), rad, rad, 10, "loc_trim_arch", bucket="fine", trim_band=5)
        # Side return handrails back to wall
        for sx in (-hw + 0.08, hw - 0.08):
            kb.cylinder((sx, 0.04, rz), (sx, depth - 0.05, rz), rad, rad, 10, "loc_trim_arch", bucket="fine", trim_band=5)

    # Walkable deck + railing collider
    kb.add_collider_box(-hw, 0.0, -0.18, hw, depth, 0.0)
    kb.add_collider_box(-hw, depth - 0.08, 0.0, hw, depth + 0.02, rail_h)
    kb.add_socket("wall_mount", (0.0, 0.0, 0.0), (0, -1, 0), "greeble")
    kb.add_socket("catwalk_left", (-hw, depth * 0.5, 0.0), (-1, 0, 0), "walkway")
    kb.add_socket("catwalk_right", (hw, depth * 0.5, 0.0), (1, 0, 0), "walkway")


# ==============================================================================================
# CATEGORY C: ROOF ASSEMBLIES (4.0m module, seated at Z = 0 on roof deck)
# ==============================================================================================

@atomic_part("Roof Assemblies", "Chamfered Parapet Coping", "Battered architectural parapet edge with overhanging coping & light reveal")
def roof_parapet_coping(kb: KitBuilder):
    hw = M * 0.5

    # Battered architectural parapet wall (exterior +Y angled cleanly, interior -Y stepped walkway curb)
    kb.prism_yz([
        (-0.28, 0.0), (0.28, 0.0), (0.34, 0.86), (0.20, 0.96), (-0.22, 0.96), (-0.28, 0.24),
    ], -hw, hw, "loc_white_cladding", bucket="chunky")

    # Recessed drainage scupper notch at bottom center
    kb.box(-0.32, -0.30, 0.0, 0.32, 0.32, 0.16, "loc_dark_metal", bucket="frame")

    # Heavy overhanging dark metal weather coping cap
    kb.prism_yz([
        (-0.30, 0.94), (0.40, 0.90), (0.42, 1.06), (-0.28, 1.10),
    ], -hw, hw, "loc_dark_metal", bucket="plate")

    # Protruding structural counterfort ribs at ends
    for sx in (-hw + 0.16, hw - 0.16):
        kb.prism_yz([(-0.44, 0.0), (-0.24, 0.0), (-0.24, 0.94), (-0.34, 0.94)],
                    sx - 0.10, sx + 0.10, "loc_concrete_deck", bucket="chunky")

    # Recessed cyan architectural skyline accent light channel under outer coping overhang
    kb.box(-hw + 0.08, 0.31, 0.84, hw - 0.08, 0.36, 0.90, "loc_emissive_cyan", bucket="raw")

    kb.add_collider_box(-hw, -0.30, 0.0, hw, 0.42, 1.10)
    kb.add_socket("edge_left",  (-hw, 0.0, 0.0), (-1, 0, 0), "roof_edge")
    kb.add_socket("edge_right", ( hw, 0.0, 0.0), ( 1, 0, 0), "roof_edge")


@atomic_part("Roof Assemblies", "Skylight Atrium Panel", "4m x 4m raised structural curb with pitched glazed skylight ridge & mullions")
def roof_skylight_atrium(kb: KitBuilder):
    hw = M * 0.5
    inner = 1.56

    # Walkable concrete/steel roof perimeter curb (4 sides around skylight opening)
    kb.box(-hw, -hw, 0.0, hw, -inner, 0.38, "loc_concrete_deck", bucket="chunky")
    kb.box(-hw, inner, 0.0, hw, hw, 0.38, "loc_concrete_deck", bucket="chunky")
    kb.box(-hw, -inner, 0.0, -inner, inner, 0.38, "loc_concrete_deck", bucket="chunky")
    kb.box(inner, -inner, 0.0, hw, inner, 0.38, "loc_concrete_deck", bucket="chunky")

    # Raised chamfered dark anodized skylight flashing collar
    kb.box(-inner - 0.12, -inner - 0.12, 0.36, inner + 0.12, -inner + 0.06, 0.54, "loc_dark_metal", bucket="frame")
    kb.box(-inner - 0.12, inner - 0.06, 0.36, inner + 0.12, inner + 0.12, 0.54, "loc_dark_metal", bucket="frame")
    kb.box(-inner - 0.12, -inner, 0.36, -inner + 0.06, inner, 0.54, "loc_dark_metal", bucket="frame")
    kb.box(inner - 0.06, -inner, 0.36, inner + 0.12, inner, 0.54, "loc_dark_metal", bucket="frame")

    # Pitched glass atrium ridge (peaks along X at Z = 1.38m)
    ridge_z = 1.38
    base_z = 0.52
    # Sloped tinted architectural atrium skylight glazing (clean transparent sky-glass, non-emissive)
    kb.prism_yz([(-inner, base_z), (0.0, ridge_z), (0.0, ridge_z - 0.045), (-inner, base_z - 0.045)],
                -inner + 0.04, inner - 0.04, "loc_glass_clear", bucket="raw")
    kb.prism_yz([(inner, base_z - 0.045), (0.0, ridge_z - 0.045), (0.0, ridge_z), (inner, base_z)],
                -inner + 0.04, inner - 0.04, "loc_glass_clear", bucket="raw")
    # Interior warm skylight coffer rim visible cleanly through glass
    kb.box(-inner + 0.08, -inner + 0.08, 0.16, inner - 0.08, -inner + 0.14, 0.34, "loc_emissive_warm", bucket="raw")
    kb.box(-inner + 0.08, inner - 0.14, 0.16, inner - 0.08, inner - 0.08, 0.34, "loc_emissive_warm", bucket="raw")

    # Gable glazed end triangles + dark aluminum structural gable frames
    for gx in (-inner, inner - 0.08):
        kb.prism_yz([(-inner, base_z), (inner, base_z), (0.0, ridge_z)], gx, gx + 0.08, "loc_dark_metal", bucket="frame")

    # Central ridge structural spine beam + 4 sloped transverse rafter mullions
    kb.box(-inner - 0.04, -0.07, ridge_z - 0.06, inner + 0.04, 0.07, ridge_z + 0.09, "loc_white_cladding", bucket="plate")
    for rx in (-1.04, -0.35, 0.35, 1.04):
        kb.prism_yz([(-inner, base_z - 0.02), (0.0, ridge_z + 0.04), (0.0, ridge_z - 0.08), (-inner, base_z - 0.12)],
                    rx - 0.045, rx + 0.045, "loc_dark_metal", bucket="frame")
        kb.prism_yz([(inner, base_z - 0.12), (0.0, ridge_z - 0.08), (0.0, ridge_z + 0.04), (inner, base_z - 0.02)],
                    rx - 0.045, rx + 0.045, "loc_dark_metal", bucket="frame")

    kb.add_collider_box(-hw, -hw, 0.0, hw, hw, 0.54)
    kb.add_collider_prism_yz([(-inner, base_z), (inner, base_z), (0.0, ridge_z)], -inner, inner)
    kb.add_socket("roof_center", (0.0, 0.0, 0.0), (0, 0, -1), "roof_tile")


@atomic_part("Roof Assemblies", "Roof Exhaust Turbine Unit", "Octagonal bolted steel plenum, shrouded 8-blade turbine & dual exhaust cowls")
def roof_exhaust_turbine(kb: KitBuilder):
    # Heavy octagonal concrete & dark steel mounting curb
    kb.chamfer_box(-1.38, -1.38, 0.0, 1.38, 1.38, 0.32, 0.36, "loc_concrete_deck", bucket="chunky")
    kb.chamfer_box(-1.24, -1.24, 0.30, 1.24, 1.24, 1.18, 0.32, "loc_industrial_steel", bucket="plate")

    # Recessed intake cooling louver banks on all 4 cardinal faces (trim band 1)
    kb.box(-0.78, 1.21, 0.44, 0.78, 1.27, 1.04, "loc_trim_arch", bucket="frame", trim_band=1)
    kb.box(-0.78, -1.27, 0.44, 0.78, -1.21, 1.04, "loc_trim_arch", bucket="frame", trim_band=1)
    kb.box(1.21, -0.78, 0.44, 1.27, 0.78, 1.04, "loc_trim_arch", bucket="frame", trim_band=1)
    kb.box(-1.27, -0.78, 0.44, -1.21, 0.78, 1.04, "loc_trim_arch", bucket="frame", trim_band=1)

    # Central heavy cylindrical turbine fan shroud with bolted titanium collar
    kb.hollow_tube((0.0, 0.0, 1.16), (0.0, 0.0, 1.98), 0.94, 0.80, 20, "loc_white_cladding", bucket="plate")
    kb.cylinder((0.0, 0.0, 1.14), (0.0, 0.0, 1.30), 0.99, 0.99, 20, "loc_trim_arch", bucket="frame", trim_band=5)
    kb.hollow_tube((0.0, 0.0, 1.94), (0.0, 0.0, 2.08), 0.98, 0.82, 20, "loc_dark_metal", bucket="frame")

    # Central turbine hub + 8 pitched steel impeller blades + protective top cross-grate
    kb.cylinder((0.0, 0.0, 1.20), (0.0, 0.0, 1.88), 0.22, 0.16, 14, "loc_dark_metal", bucket="frame")
    for i in range(8):
        ang = i * math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        kb.push_xform(Matrix.Translation((0.0, 0.0, 1.56)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(math.radians(26.0), 4, "X"))
        kb.box(0.18, -0.075, -0.025, 0.78, 0.075, 0.025, "loc_industrial_steel", bucket="fine")
        kb.pop_xform()
    # Cross safety guard bars over exhaust
    kb.box(-0.90, -0.03, 1.98, 0.90, 0.03, 2.04, "loc_dark_metal", bucket="fine")
    kb.box(-0.03, -0.90, 1.98, 0.03, 0.90, 2.04, "loc_dark_metal", bucket="fine")

    # Twin angled side exhaust bypass stacks with glowing amber heat vents inside
    for sx in (-1.0, 1.0):
        kb.prism_xz([
            (sx * 0.92, 1.05), (sx * 1.26, 1.05), (sx * 1.46, 2.28), (sx * 1.12, 2.36),
        ], -0.24, 0.24, "loc_dark_metal", bucket="frame")
        kb.box(min(sx * 1.16, sx * 1.42), -0.18, 2.24, max(sx * 1.16, sx * 1.42), 0.18, 2.34, "loc_emissive_amber", bucket="raw")

    kb.add_collider_box(-1.44, -1.38, 0.0, 1.44, 1.38, 2.36)
    kb.add_socket("roof_mount", (0.0, 0.0, 0.0), (0, 0, -1), "roof_prop")


@atomic_part("Roof Assemblies", "Comms Radar & Antenna Mast", "Avionics cabinet base, gimballed parabolic radar dish & twin beacon spires")
def roof_radar_mast(kb: KitBuilder):
    # Heavy equipment base cabinet on bolted concrete pad
    kb.chamfer_box(-0.95, -0.95, 0.0, 0.95, 0.95, 0.22, 0.20, "loc_concrete_deck", bucket="chunky")
    kb.chamfer_box(-0.74, -0.68, 0.20, 0.74, 0.68, 1.22, 0.12, "loc_white_cladding", bucket="plate")
    kb.box(-0.52, 0.66, 0.38, 0.52, 0.72, 1.02, "loc_trim_arch", bucket="frame", trim_band=1)

    # Articulated dark steel radar pedestal & U-yoke gimbal
    kb.cylinder((0.0, 0.0, 1.20), (0.0, 0.0, 1.72), 0.22, 0.16, 14, "loc_dark_metal", bucket="frame")
    kb.box(-0.34, -0.10, 1.66, 0.34, 0.10, 1.80, "loc_dark_metal", bucket="frame")
    kb.box(-0.34, -0.09, 1.78, -0.22, 0.09, 2.22, "loc_dark_metal", bucket="frame")
    kb.box(0.22, -0.09, 1.78, 0.34, 0.09, 2.22, "loc_dark_metal", bucket="frame")

    # Faceted parabolic radar dish aimed upward-forward (+Y, +Z)
    dish_c = Vector((0.0, 0.06, 2.18))
    aim = Vector((0.0, 0.82, 0.57)).normalized()
    kb.parabolic_dish(dish_c, aim, radius=0.92, depth=0.34, thick=0.06, segs=18, rings=4, mat="loc_white_cladding")
    # Central feed-horn & 3 tripod receiver struts
    horn_tip = dish_c + aim * 0.78
    kb.cylinder(dish_c + aim * 0.62, horn_tip, 0.075, 0.055, 10, "loc_dark_metal", bucket="fine")
    ref = Vector((1, 0, 0))
    e1 = aim.cross(ref).normalized()
    e2 = aim.cross(e1).normalized()
    for i in range(3):
        ang = i * 2.0 * math.pi / 3.0 + 0.5
        rim_p = dish_c + (e1 * math.cos(ang) + e2 * math.sin(ang)) * 0.80 + aim * 0.28
        kb.cylinder(rim_p, dish_c + aim * 0.68, 0.018, 0.018, 6, "loc_industrial_steel", bucket="fine")

    # Twin stepped vertical communications spires rising to Z = 3.85m and 3.35m with red aircraft beacons!
    for mx, my, mh in ((-0.54, -0.44, 3.85), (0.54, -0.44, 3.35)):
        kb.cylinder((mx, my, 1.20), (mx, my, 2.25), 0.065, 0.045, 10, "loc_industrial_steel", bucket="frame")
        kb.cylinder((mx, my, 2.25), (mx, my, mh - 0.14), 0.040, 0.018, 8, "loc_dark_metal", bucket="fine")
        # Dipole cross-array fins
        for dz in (2.35, 2.85):
            if dz < mh - 0.30:
                kb.box(mx - 0.28, my - 0.015, dz - 0.015, mx + 0.28, my + 0.015, dz + 0.015, "loc_dark_metal", bucket="fine")
        # Red aviation warning beacon cap
        kb.cylinder((mx, my, mh - 0.14), (mx, my, mh), 0.042, 0.032, 10, "loc_emissive_beacon", bucket="raw")

    kb.add_collider_box(-0.96, -0.96, 0.0, 0.96, 0.96, 3.85)
    kb.add_socket("roof_mount", (0.0, 0.0, 0.0), (0, 0, -1), "roof_prop")


@atomic_part("Roof Assemblies", "Solar & Thermal Radiator Rack", "Tilted structural truss rack with 3 radiator/solar array frames & amber core headers")
def roof_solar_radiator(kb: KitBuilder):
    # Grounded steel skid rails sitting on roof deck
    for sx in (-1.52, 0.0, 1.52):
        kb.box(sx - 0.08, -1.36, 0.0, sx + 0.08, 1.36, 0.14, "loc_dark_metal", bucket="frame")
        # Angled A-frame support truss legs
        kb.cylinder((sx, -1.12, 0.12), (sx, -0.95, 1.56), 0.05, 0.05, 8, "loc_industrial_steel", bucket="frame")
        kb.cylinder((sx, 1.08, 0.12), (sx, 0.95, 0.62), 0.05, 0.05, 8, "loc_industrial_steel", bucket="frame")
        kb.cylinder((sx, 0.0, 0.12), (sx, -0.95, 1.50), 0.038, 0.038, 8, "loc_dark_metal", bucket="fine")

    # Tilted radiator / solar array assembly (pitched 26 degrees toward +Y)
    kb.push_xform(Matrix.Translation((0.0, 0.0, 1.12)) @ Matrix.Rotation(math.radians(-26.0), 4, "X"))
    # Main horizontal spine manifold tube
    kb.cylinder((-1.78, 0.0, -0.12), (1.78, 0.0, -0.12), 0.085, 0.085, 12, "loc_white_cladding", bucket="frame")
    # 3 distinct bevelled array panels with dark photovoltaic cell grid + glowing amber thermal headers
    for px in (-1.16, 0.0, 1.16):
        kb.chamfer_box(px - 0.52, -1.24, -0.05, px + 0.52, 1.24, 0.05, 0.06, "loc_dark_metal", bucket="frame")
        # Deep dark photovoltaic collector backing + glossy clear glass cover over cell grid
        kb.box(px - 0.45, -1.14, 0.02, px + 0.45, 1.14, 0.055, "loc_dark_metal", bucket="plate")
        kb.box(px - 0.44, -1.13, 0.056, px + 0.44, 1.13, 0.068, "loc_glass_clear", bucket="raw")
        # Crisp metallic collector busbars (horizontal & vertical solar cell grid)
        for by in (-0.76, -0.38, 0.0, 0.38, 0.76):
            kb.box(px - 0.46, by - 0.018, 0.055, px + 0.46, by + 0.018, 0.078, "loc_trim_arch", bucket="fine", trim_band=5)
        kb.box(px - 0.018, -1.14, 0.055, px + 0.018, 1.14, 0.078, "loc_dark_metal", bucket="fine")
        # Glowing thermal heat-rejection louver header along rear top edge (trim band 9: thermal radiator!)
        kb.box(px - 0.44, -1.27, -0.04, px + 0.44, -1.14, 0.10, "loc_trim_arch", bucket="frame", trim_band=9)
    kb.pop_xform()

    kb.add_collider_box(-1.78, -1.36, 0.0, 1.78, 1.36, 1.78)
    kb.add_socket("roof_mount", (0.0, 0.0, 0.0), (0, 0, -1), "roof_prop")


# ==============================================================================================
# CATEGORY D: FOUNDATIONS & SITE APRONS (Deep skirts so buildings NEVER float on sloped hills!)
# ==============================================================================================

@atomic_part("Foundations & Aprons", "Battered Retaining Plinth", "4m x 4m walkable deck with deep -4.0m battered concrete skirt & buttresses")
def found_retaining_plinth(kb: KitBuilder):
    hw = M * 0.5
    skirt_z = -4.0

    # Walkable bevelled concrete top deck slab (top at exact Z = 0.0)
    kb.box(-hw, -hw, -0.26, hw, hw, 0.0, "loc_concrete_deck", bucket="chunky")

    # Deep battered concrete retaining skirt widening slightly from +/-2.0m at Z=-0.24 down to +/-2.38m at Z=-4.0m!
    ring_top = [(-hw, -hw, -0.24), (hw, -hw, -0.24), (hw, hw, -0.24), (-hw, hw, -0.24)]
    ring_bot = [(-hw - 0.38, -hw - 0.38, skirt_z), (hw + 0.38, -hw - 0.38, skirt_z),
                (hw + 0.38, hw + 0.38, skirt_z), (-hw - 0.38, hw + 0.38, skirt_z)]
    kb.loft_rings([ring_bot, ring_top], mat="loc_concrete_deck", bucket="chunky")

    # Dark heavy steel top bumper curb trim around perimeter
    kb.box(-hw - 0.04, hw - 0.14, -0.24, hw + 0.04, hw + 0.04, -0.02, "loc_dark_metal", bucket="frame")
    kb.box(-hw - 0.04, -hw - 0.04, -0.24, hw + 0.04, -hw + 0.14, -0.02, "loc_dark_metal", bucket="frame")

    # Heavy battered structural concrete buttress fins on all 4 sides (breaks up flat retaining walls on steep slopes!)
    for pos in (-1.15, 1.15):
        # +Y and -Y sides
        kb.prism_yz([(hw - 0.05, -0.26), (hw + 0.22, -0.36), (hw + 0.62, skirt_z), (hw - 0.05, skirt_z)],
                    pos - 0.22, pos + 0.22, "loc_concrete_deck", bucket="chunky")
        kb.prism_yz([(-hw + 0.05, skirt_z), (-hw - 0.62, skirt_z), (-hw - 0.22, -0.36), (-hw + 0.05, -0.26)],
                    pos - 0.22, pos + 0.22, "loc_concrete_deck", bucket="chunky")

    # Recessed drainage weep grilles along upper skirt
    for wx in (-0.45, 0.45):
        kb.box(wx - 0.22, hw - 0.02, -0.95, wx + 0.22, hw + 0.16, -0.58, "loc_trim_arch", bucket="frame", trim_band=1)

    kb.add_collider_box(-hw, -hw, skirt_z, hw, hw, 0.0)
    kb.add_socket("top_center", (0.0, 0.0, 0.0), (0, 0, 1), "floor")
    kb.add_socket("side_n", (0.0,  hw, 0.0), (0,  1, 0), "plinth_edge")
    kb.add_socket("side_s", (0.0, -hw, 0.0), (0, -1, 0), "plinth_edge")
    kb.add_socket("side_e", ( hw, 0.0, 0.0), ( 1, 0, 0), "plinth_edge")
    kb.add_socket("side_w", (-hw, 0.0, 0.0), (-1, 0, 0), "plinth_edge")


@atomic_part("Foundations & Aprons", "Hazard Vehicle & Walk Ramp", "4m sloped apron ramp rising 0->1.2m with yellow/black hazard curbs & skirt")
def found_hazard_ramp(kb: KitBuilder):
    hw = M * 0.5
    rise = 1.20
    skirt_z = -1.50

    # Main sloped concrete ramp body (Y=-2.0 is top landing Z=rise, Y=+2.0 is ground approach Z=0.0)
    kb.prism_yz([
        (-hw, skirt_z), (hw, skirt_z), (hw, 0.0), (-hw, rise),
    ], -hw + 0.28, hw - 0.28, "loc_concrete_deck", bucket="chunky")

    # Non-slip horizontal traction ribs embedded along ramp surface
    for i in range(9):
        t = (i + 0.5) / 9.0
        ry = -hw + t * M
        rz = rise * (1.0 - t)
        kb.box(-hw + 0.42, ry - 0.04, rz - 0.02, hw - 0.42, ry + 0.04, rz + 0.025, "loc_dark_metal", bucket="fine")

    # Crisp diagonal yellow/black hazard apron strips at top & bottom thresholds (trim band 0)
    kb.box(-hw + 0.30, hw - 0.46, 0.0, hw - 0.30, hw, 0.06, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))
    kb.box(-hw + 0.30, -hw, rise - 0.06, hw - 0.30, -hw + 0.46, rise + 0.02, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.0, 0.48))

    # Heavy bevelled concrete cheek walls on left & right sides with sloped hazard edge trim & guide beacons
    for sx in (-1.0, 1.0):
        x0 = sx * (hw - 0.30)
        x1 = sx * hw
        xa, xb = min(x0, x1), max(x0, x1)
        kb.prism_yz([
            (-hw, skirt_z), (hw, skirt_z), (hw, 0.24), (-hw, rise + 0.28),
        ], xa, xb, "loc_industrial_steel", bucket="chunky")
        # Glowing amber recessed ramp guide markers on inner curb face
        for mt in (0.25, 0.75):
            my = -hw + mt * M
            mz = rise * (1.0 - mt) + 0.14
            ix = sx * (hw - 0.31)
            kb.box(ix - 0.02, my - 0.18, mz - 0.04, ix + 0.02, my + 0.18, mz + 0.04, "loc_emissive_amber", bucket="raw")

    # Smooth walkable ramp collider
    kb.add_collider_prism_yz([(-hw, skirt_z), (hw, skirt_z), (hw, 0.0), (-hw, rise)], -hw, hw, tag="ramp")
    kb.add_socket("ramp_bottom", (0.0,  hw, 0.0),  (0,  1, 0), "walkway")
    kb.add_socket("ramp_top",    (0.0, -hw, rise), (0, -1, 0), "walkway")


@atomic_part("Foundations & Aprons", "Landing Pad Deck Plate", "Bevelled 4m x 4m pad plate with recessed tie-down pocket & caged edge beacon")
def found_landing_pad_tile(kb: KitBuilder):
    hw = M * 0.5

    # Deep chamfered structural foundation skirt plunging to Z=-0.85m
    kb.box(-hw, -hw, -0.85, hw, hw, -0.08, "loc_concrete_deck", bucket="chunky")

    # Heavy bolted industrial steel landing deck plate (Z=-0.08 to 0.0)
    kb.chamfer_box(-hw + 0.04, -hw + 0.04, -0.09, hw - 0.04, hw - 0.04, 0.0, 0.16, "loc_industrial_steel", bucket="plate")

    # Crisp diagonal white/black hazard apron border along +Y landing edge (trim band 0 right half!)
    kb.box(-hw + 0.24, hw - 0.42, -0.02, hw - 0.24, hw - 0.06, 0.012, "loc_trim_arch", bucket="frame", trim_band=0, trim_u=(0.52, 0.98))

    # Central recessed tie-down anchor pocket with heavy steel tie-down bar
    kb.box(-0.46, -0.46, -0.04, 0.46, 0.46, 0.012, "loc_dark_metal", bucket="frame")
    kb.box(-0.34, -0.34, -0.08, 0.34, 0.34, -0.01, "loc_concrete_deck", bucket="raw")
    kb.cylinder((-0.34, 0.0, -0.015), (0.34, 0.0, -0.015), 0.036, 0.036, 10, "loc_trim_arch", bucket="fine", trim_band=5)

    # Flush stencil decal plate ("PAD A" from trim band 8!)
    kb.box(-0.78, -1.42, -0.01, 0.78, -0.86, 0.010, "loc_trim_arch", bucket="fine", trim_band=8, trim_u=(0.34, 0.49))

    # Armored protective edge beacon housing at (+1.55, +1.55) with glowing amber/red beacon lens
    bx, by = 1.55, 1.55
    kb.chamfer_box(bx - 0.24, by - 0.24, 0.0, bx + 0.24, by + 0.24, 0.14, 0.07, "loc_dark_metal", bucket="frame")
    kb.cylinder((bx, by, 0.12), (bx, by, 0.24), 0.11, 0.09, 12, "loc_emissive_amber", bucket="raw")
    # Protective steel roll-cage hoops over beacon
    kb.box(bx - 0.20, by - 0.025, 0.23, bx + 0.20, by + 0.025, 0.27, "loc_dark_metal", bucket="fine")
    kb.box(bx - 0.025, by - 0.20, 0.23, bx + 0.025, by + 0.20, 0.27, "loc_dark_metal", bucket="fine")

    kb.add_collider_box(-hw, -hw, -0.85, hw, hw, 0.0)
    kb.add_socket("pad_center", (0.0, 0.0, 0.0), (0, 0, 1), "pad")


@atomic_part("Foundations & Aprons", "Civic Plaza Curb & Bollards", "Stepped terrace deck, white cladding fascia, cyan light strip & 3 bollards")
def found_plaza_curb_edge(kb: KitBuilder):
    hw = M * 0.5
    skirt_z = -2.0

    # Deep concrete plaza foundation skirt
    kb.box(-hw, -hw, skirt_z, hw, hw, -0.18, "loc_concrete_deck", bucket="chunky")
    # Crisp bevelled architectural terrazzo/concrete top deck
    kb.box(-hw, -hw, -0.18, hw, hw - 0.12, 0.0, "loc_interior_finish", bucket="plate")

    # Overhanging chamfered aerospace white cladding terrace fascia along +Y edge
    kb.prism_yz([
        (hw - 0.16, -0.48), (hw + 0.12, -0.38), (hw + 0.16, 0.02), (hw - 0.16, 0.02),
    ], -hw, hw, "loc_white_cladding", bucket="plate")
    # Recessed cyan architectural under-lip wash strip
    kb.box(-hw + 0.08, hw + 0.04, -0.26, hw - 0.08, hw + 0.13, -0.18, "loc_emissive_cyan", bucket="raw")

    # 3 stout chamfered sci-fi safety bollards with warm glowing top collars along +Y plaza edge
    for bx in (-1.30, 0.0, 1.30):
        kb.chamfer_box(bx - 0.12, hw - 0.44, 0.0, bx + 0.12, hw - 0.20, 0.86, 0.04, "loc_dark_metal", bucket="frame")
        kb.chamfer_box(bx - 0.10, hw - 0.42, 0.72, bx + 0.10, hw - 0.22, 0.80, 0.03, "loc_emissive_warm", bucket="raw")
        kb.chamfer_box(bx - 0.13, hw - 0.45, 0.82, bx + 0.13, hw - 0.19, 0.90, 0.04, "loc_white_cladding", bucket="fine")

    kb.add_collider_box(-hw, -hw, skirt_z, hw, hw + 0.14, 0.0)
    for bx in (-1.30, 0.0, 1.30):
        kb.add_collider_box(bx - 0.13, hw - 0.45, 0.0, bx + 0.13, hw - 0.19, 0.90)
    kb.add_socket("top_center", (0.0, 0.0, 0.0), (0, 0, 1), "floor")


# ==============================================================================================
# CATEGORY E: INTERIOR ROOM ELEMENTS (4.0m grid, 3.6m storey height)
# ==============================================================================================

@atomic_part("Interior Elements", "Concourse Floor Tile", "4m x 4m bevelled interior deck with metallic inlays, LED strips & floor hatch")
def int_concourse_floor(kb: KitBuilder):
    hw = M * 0.5

    # Structural floor sub-deck (-0.24 to -0.03)
    kb.box(-hw, -hw, -0.24, hw, hw, -0.03, "loc_dark_metal", bucket="frame")

    # 2x2 bevelled large-format interior concourse floor panels (top exact Z = 0.0)
    gap = 0.035
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            x0, x1 = (gap, hw - 0.04) if sx > 0 else (-hw + 0.04, -gap)
            y0, y1 = (gap, hw - 0.04) if sy > 0 else (-hw + 0.04, -gap)
            kb.box(x0, y0, -0.04, x1, y1, 0.0, "loc_interior_finish", bucket="plate")

    # Brushed titanium cross expansion inlay strips
    kb.box(-hw, -gap, -0.035, hw, gap, -0.004, "loc_trim_arch", bucket="fine", trim_band=5)
    kb.box(-gap, -hw, -0.035, gap, hw, -0.004, "loc_trim_arch", bucket="fine", trim_band=5)

    # Twin inset warm-white architectural LED floor guide troughs along X edges
    for ly in (-1.52, 1.52):
        kb.box(-hw + 0.12, ly - 0.045, -0.015, hw - 0.12, ly + 0.045, 0.003, "loc_emissive_warm", bucket="raw")

    # Flush recessed floor utility access hatch in center
    kb.chamfer_box(-0.44, -0.44, -0.02, 0.44, 0.44, 0.004, 0.08, "loc_industrial_steel", bucket="fine")
    kb.box(-0.34, -0.34, -0.01, 0.34, 0.34, 0.006, "loc_trim_arch", bucket="fine", trim_band=6)

    kb.add_collider_box(-hw, -hw, -0.24, hw, hw, 0.0)
    kb.add_socket("floor_center", (0.0, 0.0, 0.0), (0, 0, 1), "floor")


@atomic_part("Interior Elements", "Ceiling Truss & LED Bay", "4m x 4m structural ceiling steel truss, air duct, baffles & recessed LED troughs")
def int_ceiling_truss(kb: KitBuilder):
    hw = M * 0.5
    z_bot = 3.16
    z_top = H  # 3.60m

    # Upper structural ceiling closure slab
    kb.box(-hw, -hw, z_top - 0.10, hw, hw, z_top, "loc_dark_metal", bucket="frame")

    # Perimeter structural box-truss beams (underside at z_bot = 3.16m)
    kb.box(-hw, -hw, z_bot, hw, -hw + 0.22, z_top - 0.08, "loc_industrial_steel", bucket="frame")
    kb.box(-hw, hw - 0.22, z_bot, hw, hw, z_top - 0.08, "loc_industrial_steel", bucket="frame")
    kb.box(-hw, -hw + 0.22, z_bot, -hw + 0.22, hw - 0.22, z_top - 0.08, "loc_industrial_steel", bucket="frame")
    kb.box(hw - 0.22, -hw + 0.22, z_bot, hw, hw - 0.22, z_top - 0.08, "loc_industrial_steel", bucket="frame")

    # Twin transverse Warren-style open truss chords + diagonal web struts
    for ty in (-0.72, 0.72):
        kb.box(-hw + 0.20, ty - 0.06, z_bot + 0.02, hw - 0.20, ty + 0.06, z_bot + 0.10, "loc_dark_metal", bucket="fine")
        for i in range(6):
            xa = -hw + 0.28 + i * 0.57
            xb = xa + 0.57
            z_a = z_bot + 0.08 if (i % 2 == 0) else z_top - 0.10
            z_b = z_top - 0.10 if (i % 2 == 0) else z_bot + 0.08
            kb.cylinder((xa, ty, z_a), (xb, ty, z_b), 0.026, 0.026, 8, "loc_dark_metal", bucket="fine")

    # Overhead cylindrical HVAC air-handling duct running down center ceiling void
    kb.cylinder((-hw + 0.18, 0.0, z_bot + 0.24), (hw - 0.18, 0.0, z_bot + 0.24), 0.16, 0.16, 12, "loc_white_cladding", bucket="frame")
    for cx in (-1.2, 0.0, 1.2):
        kb.cylinder((cx - 0.04, 0.0, z_bot + 0.24), (cx + 0.04, 0.0, z_bot + 0.24), 0.19, 0.19, 12, "loc_trim_arch", bucket="fine", trim_band=5)

    # Clean white acoustic ceiling coffer baffles + twin recessed warm-white LED light troughs
    for ly in (-1.26, 1.26):
        kb.box(-hw + 0.30, ly - 0.26, z_bot + 0.04, hw - 0.30, ly + 0.26, z_bot + 0.14, "loc_white_cladding", bucket="plate")
        kb.box(-hw + 0.42, ly - 0.12, z_bot + 0.02, hw - 0.42, ly + 0.12, z_bot + 0.06, "loc_emissive_warm", bucket="raw")

    kb.add_collider_box(-hw, -hw, z_bot, hw, hw, z_top)
    kb.add_socket("ceiling_top", (0.0, 0.0, z_top), (0, 0, 1), "ceiling")


@atomic_part("Interior Elements", "Interior Glass Partition", "4m sleek brushed-metal glazed office wall with frosted band & glass door")
def int_glass_partition(kb: KitBuilder):
    hw = M * 0.5
    ph = 3.16  # Fits cleanly beneath ceiling truss underside!

    # Brushed stainless floor kickplate & ceiling header channel (trim band 7: interior kickplate)
    kb.box(-hw, -0.055, 0.0, 0.42, 0.055, 0.16, "loc_trim_arch", bucket="frame", trim_band=7)
    kb.box(1.52, -0.055, 0.0, hw, 0.055, 0.16, "loc_trim_arch", bucket="frame", trim_band=7)
    kb.box(-hw, -0.06, ph - 0.14, hw, 0.06, ph, "loc_dark_metal", bucket="frame")

    # Slim anodized vertical mullions dividing 3 glazed office panels + 1.1m hinged office doorway
    for mx in (-hw, -0.82, 0.42, 1.52, hw - 0.06):
        kb.box(mx, -0.055, 0.0, mx + 0.06, 0.055, ph, "loc_dark_metal", bucket="frame")

    # Door transom header at Z = 2.30m
    kb.box(0.42, -0.055, 2.30, 1.52, 0.055, 2.38, "loc_dark_metal", bucket="frame")

    # Clear architectural glazed panels + transom above doorway
    for xa, xb in ((-hw + 0.06, -0.82), (-0.76, 0.42), (1.58, hw - 0.06)):
        kb.box(xa, -0.012, 0.16, xb, 0.012, ph - 0.14, "loc_glass_clear", bucket="raw")
        # Mid-height subtle frosted privacy band (white architectural satin strip)
        kb.box(xa + 0.02, -0.016, 1.05, xb - 0.02, 0.016, 1.48, "loc_interior_finish", bucket="raw")
    kb.box(0.48, -0.012, 2.38, 1.52, 0.012, ph - 0.14, "loc_glass_clear", bucket="raw")

    # Swung-ajar frameless office glass door (angled 38 deg open into room for walkable readability)
    kb.push_xform(Matrix.Translation((0.48, 0.0, 0.0)) @ Matrix.Rotation(math.radians(38.0), 4, "Z"))
    kb.box(0.0, -0.014, 0.02, 0.98, 0.014, 2.28, "loc_glass_clear", bucket="raw")
    kb.box(0.0, -0.028, 0.02, 0.98, 0.028, 0.09, "loc_dark_metal", bucket="fine")
    kb.box(0.0, -0.028, 2.22, 0.98, 0.028, 2.28, "loc_dark_metal", bucket="fine")
    # Vertical brushed stainless pull bar
    kb.cylinder((0.84, 0.05, 0.85), (0.84, 0.05, 1.42), 0.016, 0.016, 8, "loc_trim_arch", bucket="fine", trim_band=5)
    kb.cylinder((0.84, -0.05, 0.85), (0.84, -0.05, 1.42), 0.016, 0.016, 8, "loc_trim_arch", bucket="fine", trim_band=5)
    kb.pop_xform()

    # Walkable doorway collider (solid wall sections only)
    kb.add_collider_box(-hw, -0.06, 0.0, 0.45, 0.06, ph)
    kb.add_collider_box(1.52, -0.06, 0.0, hw, 0.06, ph)
    kb.add_socket("wall_left",  (-hw, 0.0, 0.0), (-1, 0, 0), "wall_edge")
    kb.add_socket("wall_right", ( hw, 0.0, 0.0), ( 1, 0, 0), "wall_edge")


@atomic_part("Interior Elements", "Modular Stair Flight", "2.2m wide x 4.0m run half-storey flight (1.8m rise) with glass balustrades")
def int_modular_stairs(kb: KitBuilder):
    # Two stacked flights = exact 3.6m storey! Runs along Y from -2.0 (bottom Z=0) to +2.0 (top landing Z=1.80)
    half_w = 1.10
    rise = H * 0.5  # 1.80m
    n_steps = 10
    run_start = -1.65
    run_end = 1.15
    step_run = (run_end - run_start) / n_steps
    step_rise = rise / n_steps

    # Heavy angled steel stringer beams on left and right
    for sx in (-half_w, half_w - 0.14):
        kb.prism_yz([
            (run_start - 0.10, 0.0), (run_start + 0.25, 0.0),
            (run_end + 0.10, rise - 0.28), (2.0, rise - 0.28),
            (2.0, rise), (run_end - 0.06, rise), (run_start - 0.10, 0.22),
        ], sx, sx + 0.14, "loc_dark_metal", bucket="chunky")

    # 10 individual bevelled non-slip treads with glowing amber safety nosing strip
    for i in range(n_steps):
        y0 = run_start + i * step_run
        y1 = y0 + step_run + 0.03
        z_top = (i + 1) * step_rise
        kb.box(-half_w + 0.12, y0, z_top - 0.065, half_w - 0.12, y1, z_top, "loc_industrial_steel", bucket="plate")
        kb.box(-half_w + 0.16, y0 - 0.005, z_top - 0.02, half_w - 0.16, y0 + 0.025, z_top + 0.004, "loc_emissive_warm", bucket="raw")

    # Top half-landing platform (Y = 1.15 to 2.00, Z = 1.80)
    kb.box(-half_w, run_end, rise - 0.18, half_w, 2.0, rise, "loc_interior_finish", bucket="plate")

    # Twin tubular steel handrails + clear glass balustrade infill panels
    rail_h = 1.02
    for sx in (-half_w + 0.07, half_w - 0.07):
        kb.cylinder((sx, run_start, 0.10), (sx, run_start, rail_h + 0.10), 0.026, 0.026, 8, "loc_dark_metal", bucket="fine")
        kb.cylinder((sx, run_end, rise), (sx, run_end, rise + rail_h), 0.026, 0.026, 8, "loc_dark_metal", bucket="fine")
        kb.cylinder((sx, 1.94, rise), (sx, 1.94, rise + rail_h), 0.026, 0.026, 8, "loc_dark_metal", bucket="fine")
        # Sloped handrail + landing handrail
        kb.cylinder((sx, run_start, rail_h + 0.10), (sx, run_end, rise + rail_h), 0.028, 0.028, 10, "loc_trim_arch", bucket="fine", trim_band=5)
        kb.cylinder((sx, run_end, rise + rail_h), (sx, 1.96, rise + rail_h), 0.028, 0.028, 10, "loc_trim_arch", bucket="fine", trim_band=5)
        # Sloped glass balustrade panel
        kb.prism_yz([
            (run_start + 0.04, 0.24), (run_end - 0.04, rise + 0.06),
            (run_end - 0.04, rise + rail_h - 0.08), (run_start + 0.04, rail_h + 0.02),
        ], sx - 0.01, sx + 0.01, "loc_glass_clear", bucket="raw")

    # Smooth walkable ramp collider along stairs + top landing
    kb.add_collider_prism_yz([
        (run_start, 0.0), (run_end, 0.0), (run_end, rise), (run_start, step_rise),
    ], -half_w, half_w, tag="stairs")
    kb.add_collider_box(-half_w, run_end, rise - 0.18, half_w, 2.0, rise, tag="landing")
    kb.add_socket("stair_bottom", (0.0, run_start, 0.0),  (0, -1, 0), "walkway")
    kb.add_socket("stair_top",    (0.0, 2.0,       rise), (0,  1, 0), "walkway")


@atomic_part("Interior Elements", "Elevator Shaft Frame", "Chamfered brushed-steel lift portal, recessed doors, call panel & floor display")
def int_elevator_frame(kb: KitBuilder):
    hw = M * 0.5
    dw = 0.88   # 1.76m door width
    dh = 2.48   # 2.48m door height

    # Outer civic white-cladding lobby wall surround
    kb.box(-hw, -0.32, 0.0, -dw - 0.18, 0.14, H, "loc_white_cladding", bucket="plate")
    kb.box(dw + 0.18, -0.32, 0.0, hw, 0.14, H, "loc_white_cladding", bucket="plate")
    kb.box(-dw - 0.18, -0.32, dh + 0.18, dw + 0.18, 0.14, H, "loc_white_cladding", bucket="plate")

    # Chamfered recessed dark anodized elevator portal reveal
    kb.prism_xz([
        (-dw - 0.22, 0.0), (-dw, 0.0), (-dw, dh - 0.18), (-dw + 0.18, dh),
        (dw - 0.18, dh), (dw, dh - 0.18), (dw, 0.0), (dw + 0.22, 0.0),
        (dw + 0.22, dh + 0.24), (-dw - 0.22, dh + 0.24),
    ], -0.26, 0.20, "loc_dark_metal", bucket="chunky")

    # Twin recessed brushed titanium sliding lift doors with vertical center interlock seam
    kb.box(-dw + 0.01, -0.18, 0.03, -0.015, -0.08, dh - 0.02, "loc_trim_arch", bucket="plate", trim_band=5)
    kb.box(0.015, -0.18, 0.03, dw - 0.01, -0.08, dh - 0.02, "loc_trim_arch", bucket="plate", trim_band=5)
    # Recessed horizontal architectural door reveal stripes
    for rz in (0.92, 1.78):
        kb.box(-dw + 0.04, -0.09, rz, -0.03, -0.065, rz + 0.03, "loc_dark_metal", bucket="fine")
        kb.box(0.03, -0.09, rz, dw - 0.04, -0.065, rz + 0.03, "loc_dark_metal", bucket="fine")

    # Illuminated cyan overhead floor-indicator transom display
    kb.box(-0.62, 0.10, dh + 0.34, 0.62, 0.22, dh + 0.68, "loc_dark_metal", bucket="frame")
    kb.box(-0.54, 0.20, dh + 0.40, 0.54, 0.235, dh + 0.62, "loc_emissive_cyan", bucket="raw")

    # Vertical brushed call-button console on right jamb
    kb.box(dw + 0.32, 0.12, 1.02, dw + 0.52, 0.19, 1.48, "loc_dark_metal", bucket="fine")
    kb.cylinder((dw + 0.42, 0.18, 1.32), (dw + 0.42, 0.21, 1.32), 0.032, 0.032, 10, "loc_emissive_cyan", bucket="raw")
    kb.cylinder((dw + 0.42, 0.18, 1.18), (dw + 0.42, 0.21, 1.18), 0.032, 0.032, 10, "loc_emissive_warm", bucket="raw")

    # Grooved stainless lift sill track
    kb.box(-dw - 0.10, -0.26, 0.0, dw + 0.10, 0.24, 0.03, "loc_trim_arch", bucket="fine", trim_band=5)

    kb.add_collider_box(-hw, -0.32, 0.0, hw, 0.20, H)
    kb.add_socket("wall_left",  (-hw, 0.0, 0.0), (-1, 0, 0), "wall_edge")
    kb.add_socket("wall_right", ( hw, 0.0, 0.0), ( 1, 0, 0), "wall_edge")
    kb.add_socket("lift_front", (0.0, 0.25, 0.0), (0, 1, 0), "interact")


@atomic_part("Interior Elements", "Ops Console & Locker Bank", "Dual-station ergonomic command desk with glowing screens & 3-bay gear lockers")
def int_ops_console_bank(kb: KitBuilder):
    # Left half (X in [-1.75, +0.25]): Dual-station Frontier Ops Terminal Console
    # Heavy chamfered server-pedestal legs with louvered ventilation
    for px in (-1.62, -0.75, 0.12):
        kb.prism_yz([(-0.44, 0.0), (0.36, 0.0), (0.44, 0.78), (-0.44, 0.78)], px - 0.11, px + 0.11, "loc_dark_metal", bucket="frame")
    kb.box(-1.52, -0.40, 0.12, 0.04, 0.24, 0.68, "loc_trim_arch", bucket="frame", trim_band=1)

    # Ergonomic angled white-and-gunmetal console worktop
    kb.prism_yz([
        (-0.46, 0.76), (0.50, 0.76), (0.52, 0.86), (0.18, 0.90), (-0.46, 0.96),
    ], -1.74, 0.24, "loc_white_cladding", bucket="plate")
    # Dark recessed keyboard / trackball input wells
    for kx in (-1.22, -0.30):
        kb.box(kx - 0.34, 0.16, 0.85, kx + 0.34, 0.44, 0.895, "loc_dark_metal", bucket="fine")
        kb.box(kx - 0.26, 0.22, 0.89, kx + 0.14, 0.38, 0.905, "loc_emissive_cyan", bucket="raw")

    # Angled upper monitor hood & dual glowing cyan telemetry displays
    kb.prism_yz([
        (-0.48, 0.94), (-0.16, 0.94), (-0.06, 1.54), (-0.36, 1.62), (-0.48, 1.54),
    ], -1.70, 0.20, "loc_dark_metal", bucket="plate")
    for sx in (-1.22, -0.30):
        kb.prism_yz([(-0.17, 1.00), (-0.07, 1.48), (-0.10, 1.49), (-0.20, 1.01)],
                    sx - 0.38, sx + 0.38, "loc_emissive_cyan", bucket="raw")
    # Overhead status light bar
    kb.box(-1.56, -0.30, 1.58, 0.06, -0.14, 1.64, "loc_emissive_warm", bucket="raw")

    # Right half (X in [+0.45, +1.80]): 3-Bay Chamfered Industrial Gear Locker Bank (height 2.18m)
    kb.chamfer_box(0.45, -0.44, 0.0, 1.80, 0.22, 2.18, 0.06, "loc_industrial_steel", bucket="plate")
    kb.box(0.45, -0.44, 0.0, 1.80, 0.24, 0.12, "loc_dark_metal", bucket="frame")
    kb.box(0.45, -0.44, 2.08, 1.80, 0.26, 2.20, "loc_dark_metal", bucket="frame")
    # 3 individual bevelled locker doors with recessed vent louvers & handles
    for i in range(3):
        lx0 = 0.50 + i * 0.42
        lx1 = lx0 + 0.38
        kb.box(lx0, 0.20, 0.15, lx1, 0.255, 2.05, "loc_white_cladding", bucket="frame")
        # Upper & lower vent slots
        kb.box(lx0 + 0.05, 0.245, 1.72, lx1 - 0.05, 0.268, 1.94, "loc_trim_arch", bucket="fine", trim_band=1)
        kb.box(lx0 + 0.05, 0.245, 0.24, lx1 - 0.05, 0.268, 0.42, "loc_trim_arch", bucket="fine", trim_band=1)
        # Vertical dark latch handle + tiny amber occupied LED
        kb.box(lx1 - 0.07, 0.25, 1.02, lx1 - 0.03, 0.295, 1.24, "loc_dark_metal", bucket="fine")
        kb.box(lx0 + 0.05, 0.25, 1.98, lx0 + 0.12, 0.27, 2.02, "loc_emissive_amber" if i == 1 else "loc_emissive_cyan", bucket="raw")

    kb.add_collider_box(-1.74, -0.48, 0.0, 0.24, 0.52, 1.64)
    kb.add_collider_box(0.45, -0.44, 0.0, 1.80, 0.29, 2.20)
    kb.add_socket("floor_mount", (0.0, 0.0, 0.0), (0, 0, -1), "prop")
    kb.add_socket("use_console", (-0.75, 0.90, 0.0), (0, 1, 0), "interact")


# ==============================================================================================
# Build & Export Pipeline
# ==============================================================================================

def build_part(name, load_textures=True):
    """Builds one registered Tier-1 atomic part into the active Blender scene."""
    spec = ATOMIC_PARTS[name]
    kb = KitBuilder(name)
    spec["build"](kb)
    obj, col_obj = kb.finish(load_textures=load_textures)
    return obj, col_obj, kb.sockets


def export_all(out_dir=ATOMIC_OUT_DIR, load_textures=False):
    """Builds and exports every Tier-1 atomic part (.glb + _c.glb) + atomic_catalogue.json."""
    t0 = time.time()
    os.makedirs(out_dir, exist_ok=True)
    catalogue = {
        "grid_m": GRID_M,
        "grid_h": GRID_H,
        "wall_t": WALL_T,
        "materials": {k: v["ue_mi"] for k, v in MATERIAL_SPECS.items()},
        "parts": {},
    }

    print(f"[atomic] Building & exporting {len(ATOMIC_PARTS)} Tier-1 atomic parts -> {out_dir}")
    for name, spec in ATOMIC_PARTS.items():
        clear_scene()
        obj, col_obj, sockets = build_part(name, load_textures=load_textures)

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
        tris = len(obj.data.loop_triangles)
        mats = [m.name for m in obj.data.materials if m is not None]

        catalogue["parts"][name] = {
            "category": spec["category"],
            "label": spec["label"],
            "description": spec["description"],
            "file": f"{name}.glb",
            "collision_file": col_file,
            "triangles": tris,
            "collision_triangles": col_tris,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "materials": mats,
            "sockets": sockets,
        }
        print(f"  {name:26s} | {tris:5d} tris | col {col_tris:3d} tris | {len(mats)} mats | {len(sockets)} sockets")

    cat_path = os.path.join(out_dir, "atomic_catalogue.json")
    with open(cat_path, "w") as f:
        json.dump(catalogue, f, indent=2)
    print(f"[atomic] Wrote {cat_path} ({len(ATOMIC_PARTS)} parts) in {time.time() - t0:.1f}s")
    return catalogue


if __name__ == "__main__":
    export_all(load_textures=False)
