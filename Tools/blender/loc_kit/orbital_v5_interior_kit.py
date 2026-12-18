"""SpaceGame Orbital Station Interconnected Walkable Interior Kit v5 (`orbital_v5_interior_kit.py`).

9 Bespoke Star Citizen-style modular enterable orbital station interior rooms (`orb5_int_*`) +
paired walkable `_c.glb` collision shells built on an exact standardized portal grid:
  - Structural base `z_min == 0.0000`, walkable finished deck top = `Z = +0.400m` across ALL 9 modules!
  - Standardized clear doorway portal = `6.0m wide x 4.2m tall` (`Z = 0.40..4.60m`), centered cleanly on
    designated cardinal outer faces so every room/corridor snaps flush with 0.000m gap & 0 blocked doors!
  - 100% opaque weathered aerospace PBR shaders (`orb5_*`, ZERO translucent glass!).

Modules exported into `SourceAssets/generated/loc_kit/orbital_v5_interior_kit/`:
  1. `orb5_int_hangar_bay_48m`         (48x36x18m, Portal: N + Space Flight-Deck Gate S)
  2. `orb5_int_airlock_vestibule_12m`  (12x12x5.4m, Portals: N, S)
  3. `orb5_int_transit_corridor_16m`   (10x16x5.2m, Portals: N, S)
  4. `orb5_int_elevator_hub_16m`       (16x16x11m, Portals: N, S, W + Twin Elevator Shafts E)
  5. `orb5_int_central_concourse_36m`  (36x36x14m, Portals: N, S, E, W)
  6. `orb5_int_observation_deck_28m`   (28x22x9.5m, Portal: S)
  7. `orb5_int_ops_control_bridge_24m` (24x20x8.2m, Portal: W)
  8. `orb5_int_cantina_shops_28m`      (28x20x7.8m, Portal: E)
  9. `orb5_int_crew_quarters_24m`      (24x18x5.6m, Portal: E)
"""

from __future__ import annotations

import json
import math
import os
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

ORB5_INT_KIT_DIR = "orbital_v5_interior_kit"
ORB5_INT_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", ORB5_INT_KIT_DIR)

FLOOR_H = 0.40       # Walkable deck top surface Z across EVERY interior module!
PORTAL_W = 6.0       # Clear walkable doorway width (m)
PORTAL_H = 4.2       # Clear walkable doorway height above FLOOR_H (Z = 0.40..4.60m)
WALL_T = 0.60        # Outer sealed bulkhead wall thickness (m)


# ===========================================================================
# 1. Shared Sealed Interior Shell & Portal Helpers (Visual + Paired Collider!)
# ===========================================================================
def _add_wall_with_optional_portal(
    b: orb5.OrbitalV5Builder,
    *,
    face: str,          # "N" (+Y), "S" (-Y), "E" (+X), "W" (-X)
    sx: float,
    sy: float,
    sz: float,
    has_portal: bool,
    portal_w: float = PORTAL_W,
    portal_h: float = PORTAL_H,
    wall_mat: str = "orb5_ceramic_interior",
    trim_mat: str = "orb5_slate_armor",
    sign_region: str | None = None,
) -> None:
    """Builds a 100% sealed outer wall + paired walkable collider on one cardinal side,
    leaving an exact unobstructed doorway opening if `has_portal=True`."""
    hx, hy = sx * 0.5, sy * 0.5
    inner_h = sz - FLOOR_H
    zc = FLOOR_H + inner_h * 0.5

    def _add_seg(center, size, mat=wall_mat, bucket="shell", collide=True):
        b.box(center, size, mat, bucket=bucket)
        if collide:
            b.collider.box(center, size)

    if face in ("N", "S"):
        sgn = +1.0 if face == "N" else -1.0
        wy = sgn * (hy - WALL_T * 0.5)
        span = sx
        if not has_portal:
            _add_seg((0.0, wy, zc), (span, WALL_T, inner_h))
            # Architectural dado wainscot & ceiling cornice trim
            b.box((0.0, wy - sgn * 0.34, FLOOR_H + 0.55), (span - 1.2, 0.14, 1.1), trim_mat, bucket="frame")
            b.box((0.0, wy - sgn * 0.34, sz - 0.55), (span - 1.2, 0.18, 0.55), "orb5_gunmetal_dark", bucket="frame")
        else:
            side_w = (span - portal_w) * 0.5
            if side_w > 0.05:
                for side_s in (-1.0, +1.0):
                    cx = side_s * (portal_w * 0.5 + side_w * 0.5)
                    _add_seg((cx, wy, zc), (side_w, WALL_T, inner_h))
                    b.box((cx, wy - sgn * 0.34, FLOOR_H + 0.55), (max(0.2, side_w - 0.6), 0.14, 1.1), trim_mat, bucket="frame")
            lintel_h = sz - (FLOOR_H + portal_h)
            if lintel_h > 0.05:
                _add_seg((0.0, wy, FLOOR_H + portal_h + lintel_h * 0.5), (portal_w, WALL_T, lintel_h))
            # Chamfered armored bulkhead doorway frame + glowing threshold strips
            for side_s in (-1.0, +1.0):
                b.chamfer_box((side_s * (portal_w * 0.5 + 0.28), wy, FLOOR_H + portal_h * 0.5), (0.56, WALL_T + 0.36, portal_h + 0.3), cut=0.10, mat="orb5_gunmetal_dark", bucket="frame")
                b.box((side_s * (portal_w * 0.5 + 0.04), wy, FLOOR_H + portal_h * 0.5), (0.08, WALL_T + 0.42, portal_h - 0.5), "orb5_emi_cyan", bucket="raw")
            b.chamfer_box((0.0, wy, FLOOR_H + portal_h + 0.28), (portal_w + 1.1, WALL_T + 0.38, 0.56), cut=0.10, mat="orb5_gunmetal_dark", bucket="frame")
            b.box((0.0, wy - sgn * 0.52, FLOOR_H + portal_h + 0.28), (portal_w * 0.72, 0.08, 0.14), "orb5_emi_amber", bucket="raw")
            # Floor hazard threshold strip
            b.box((0.0, wy, FLOOR_H + 0.015), (portal_w, WALL_T + 0.18, 0.03), "orb5_accent_orange", bucket="raw")
            if sign_region:
                b.atlas_quad((0.0, wy - sgn * 0.54, FLOOR_H + portal_h + 0.92), 3.6, 0.62, atlas="signage", region=sign_region, facing="-Y" if sgn > 0 else "+Y")
    else:
        sgn = +1.0 if face == "E" else -1.0
        wx = sgn * (hx - WALL_T * 0.5)
        span = sy
        if not has_portal:
            _add_seg((wx, 0.0, zc), (WALL_T, span, inner_h))
            b.box((wx - sgn * 0.34, 0.0, FLOOR_H + 0.55), (0.14, span - 1.2, 1.1), trim_mat, bucket="frame")
            b.box((wx - sgn * 0.34, 0.0, sz - 0.55), (0.18, span - 1.2, 0.55), "orb5_gunmetal_dark", bucket="frame")
        else:
            side_w = (span - portal_w) * 0.5
            if side_w > 0.05:
                for side_s in (-1.0, +1.0):
                    cy = side_s * (portal_w * 0.5 + side_w * 0.5)
                    _add_seg((wx, cy, zc), (WALL_T, side_w, inner_h))
                    b.box((wx - sgn * 0.34, cy, FLOOR_H + 0.55), (0.14, max(0.2, side_w - 0.6), 1.1), trim_mat, bucket="frame")
            lintel_h = sz - (FLOOR_H + portal_h)
            if lintel_h > 0.05:
                _add_seg((wx, 0.0, FLOOR_H + portal_h + lintel_h * 0.5), (WALL_T, portal_w, lintel_h))
            for side_s in (-1.0, +1.0):
                b.chamfer_box((wx, side_s * (portal_w * 0.5 + 0.28), FLOOR_H + portal_h * 0.5), (WALL_T + 0.36, 0.56, portal_h + 0.3), cut=0.10, mat="orb5_gunmetal_dark", bucket="frame")
                b.box((wx, side_s * (portal_w * 0.5 + 0.04), FLOOR_H + portal_h * 0.5), (WALL_T + 0.42, 0.08, portal_h - 0.5), "orb5_emi_cyan", bucket="raw")
            b.chamfer_box((wx, 0.0, FLOOR_H + portal_h + 0.28), (WALL_T + 0.38, portal_w + 1.1, 0.56), cut=0.10, mat="orb5_gunmetal_dark", bucket="frame")
            b.box((wx - sgn * 0.52, 0.0, FLOOR_H + portal_h + 0.28), (0.08, portal_w * 0.72, 0.14), "orb5_emi_amber", bucket="raw")
            b.box((wx, 0.0, FLOOR_H + 0.015), (WALL_T + 0.18, portal_w, 0.03), "orb5_accent_orange", bucket="raw")
            if sign_region:
                b.atlas_quad((wx - sgn * 0.54, 0.0, FLOOR_H + portal_h + 0.92), 3.6, 0.62, atlas="signage", region=sign_region, facing="-X" if sgn > 0 else "+X")


def _build_sealed_box_shell(
    b: orb5.OrbitalV5Builder,
    sx: float,
    sy: float,
    sz: float,
    portals: set[str],
    *,
    wall_mat: str = "orb5_ceramic_interior",
    floor_mat: str = "orb5_slate_deck",
    ceil_mat: str = "orb5_slate_armor",
    signs: dict[str, str] | None = None,
) -> None:
    """Creates a 100% sealed pressurized interior floor, ceiling, outer hull skin, 4 walls, and exact `_c.glb` collider!"""
    # Floor deck slab: Z = 0.0 .. FLOOR_H (0.40m)
    b.box((0.0, 0.0, FLOOR_H * 0.5), (sx, sy, FLOOR_H), floor_mat, bucket="mega")
    b.collider.box((0.0, 0.0, FLOOR_H * 0.5), (sx, sy, FLOOR_H))

    # Ceiling pressure bulkhead slab: Z = sz - 0.50 .. sz
    ceil_t = 0.50
    b.box((0.0, 0.0, sz - ceil_t * 0.5), (sx, sy, ceil_t), ceil_mat, bucket="mega")
    b.collider.box((0.0, 0.0, sz - ceil_t * 0.5), (sx, sy, ceil_t))

    signs = signs or {}
    for face in ("N", "S", "E", "W"):
        _add_wall_with_optional_portal(
            b, face=face, sx=sx, sy=sy, sz=sz - ceil_t,
            has_portal=(face in portals),
            wall_mat=wall_mat,
            sign_region=signs.get(face),
        )


def _add_console_desk(b: orb5.OrbitalV5Builder, pos: tuple[float, float, float], rot_z: float = 0.0, width: float = 2.8, ui_region: str = "flight_hud") -> None:
    b.push_xform(Matrix.Translation((pos[0], pos[1], pos[2])) @ Matrix.Rotation(rot_z, 4, "Z"))
    b.chamfer_box((0.0, 0.0, 0.48), (width, 0.88, 0.96), cut=0.12, mat="orb5_slate_armor", bucket="frame")
    b.box((0.0, -0.18, 0.98), (width * 0.92, 0.52, 0.12), "orb5_gunmetal_dark", bucket="detail", rot=(math.radians(14.0), 0.0, 0.0))
    b.chamfer_box((0.0, 0.22, 1.38), (width * 0.94, 0.30, 0.82), cut=0.10, mat="orb5_titanium_silver", bucket="frame", rot=(math.radians(-18.0), 0.0, 0.0))
    b.atlas_quad((0.0, 0.04, 1.38), width * 0.82, 0.62, atlas="ui", region=ui_region, facing="-Y", tilt_x=math.radians(-18.0))
    b.box((0.0, -0.45, 0.88), (width * 0.70, 0.05, 0.05), "orb5_emi_cyan", bucket="raw")
    b.pop_xform()


def _add_bench(b: orb5.OrbitalV5Builder, pos: tuple[float, float, float], rot_z: float = 0.0, length: float = 3.2) -> None:
    b.push_xform(Matrix.Translation((pos[0], pos[1], pos[2])) @ Matrix.Rotation(rot_z, 4, "Z"))
    b.chamfer_box((0.0, 0.0, 0.46), (length, 0.72, 0.16), cut=0.05, mat="orb5_copper_bronze", bucket="frame")
    b.chamfer_box((0.0, 0.28, 0.76), (length * 0.96, 0.14, 0.48), cut=0.04, mat="orb5_slate_armor", bucket="frame")
    for sx in (-length * 0.36, +length * 0.36):
        b.box((sx, 0.0, 0.20), (0.18, 0.58, 0.40), "orb5_titanium_silver", bucket="detail")
    b.box((0.0, -0.34, 0.36), (length * 0.84, 0.04, 0.05), "orb5_emi_warm", bucket="raw")
    b.pop_xform()


# ===========================================================================
# 2. ALL 9 INTERCONNECTED WALKABLE ORBITAL V5 INTERIOR MODULES
# ===========================================================================

def build_orb5_int_hangar_bay_48m() -> orb5.OrbitalV5Builder:
    """1. Internal Pressurized Orbital Ship Hangar Bay (48x36x18m, Portal: N + Space Gate S)."""
    b = orb5.OrbitalV5Builder("orb5_int_hangar_bay_48m")
    sx, sy, sz = 48.0, 36.0, 18.0
    _build_sealed_box_shell(
        b, sx, sy, sz, portals={"N"},
        wall_mat="orb5_slate_armor", floor_mat="orb5_slate_deck", ceil_mat="orb5_gunmetal_dark",
        signs={"N": "docking_bay"},
    )

    # Central sci-fi octagonal landing pad deck (clears V7 fighters & medium haulers cleanly!)
    b.pad_deck_quad((0.0, -2.0, FLOOR_H + 0.015), 26.0)
    # Recessed glowing amber/cyan approach & landing guidance floor strips
    for side in (-1.0, +1.0):
        b.box((side * 15.2, -2.0, FLOOR_H + 0.025), (0.38, 24.0, 0.04), "orb5_emi_amber", bucket="raw")
        b.box((side * 16.4, -2.0, FLOOR_H + 0.025), (0.24, 24.0, 0.04), "orb5_hazard_yellow", bucket="raw")
    b.box((0.0, 12.6, FLOOR_H + 0.025), (24.0, 0.35, 0.04), "orb5_emi_cyan", bucket="raw")

    # Massive South Space-Facing Armored Hangar Flight-Deck Blast Gate (32m x 12m recess on South wall!)
    b.chamfer_box((0.0, -sy * 0.5 + 0.85, FLOOR_H + 6.4), (34.0, 1.4, 12.8), cut=1.2, mat="orb5_gunmetal_dark", bucket="shell")
    b.box((0.0, -sy * 0.5 + 0.55, FLOOR_H + 6.2), (30.0, 0.65, 11.2), "orb5_dark_recess", bucket="raw")
    for k in range(7):
        rx = -12.0 + k * 4.0
        b.box((rx, -sy * 0.5 + 0.92, FLOOR_H + 6.2), (0.42, 0.35, 10.8), "orb5_slate_armor", bucket="frame")
    b.box((0.0, -sy * 0.5 + 1.15, FLOOR_H + 12.2), (31.0, 0.45, 0.42), "orb5_emi_amber", bucket="raw")
    b.box((0.0, -sy * 0.5 + 1.15, FLOOR_H + 0.45), (31.0, 0.45, 0.38), "orb5_emi_cyan", bucket="raw")

    # 5 Sweeping Heavy Overhead Structural Arch Ribs + Gantry Crane Rail
    for iy in range(5):
        ry = -12.5 + iy * 6.25
        for side in (-1.0, +1.0):
            b.chamfer_box((side * 22.6, ry, FLOOR_H + 8.4), (1.8, 1.6, 16.8), cut=0.25, mat="orb5_gunmetal_dark", bucket="shell")
            b.box((side * 21.5, ry, FLOOR_H + 8.4), (0.28, 0.6, 14.0), "orb5_emi_warm", bucket="raw")
        b.chamfer_box((0.0, ry, sz - 1.35), (44.0, 1.8, 1.6), cut=0.30, mat="orb5_gunmetal_dark", bucket="shell")
        b.box((0.0, ry, sz - 2.25), (36.0, 0.55, 0.25), "orb5_emi_warm", bucket="raw")

    # Overhead Yellow Industrial Bridge Crane spanning East-West
    b.chamfer_box((0.0, -4.0, sz - 3.6), (42.0, 2.2, 1.3), cut=0.20, mat="orb5_ochre_livery", bucket="shell")
    b.chamfer_box((8.0, -4.0, sz - 4.8), (4.2, 3.2, 1.6), cut=0.25, mat="orb5_gunmetal_dark", bucket="frame")

    # Elevated East & West Service Catwalks + Fuel Umbilical Towers + ATC Control Overlook (North-East)
    for side in (-1.0, +1.0):
        wx = side * 20.6
        b.box((wx, 0.0, FLOOR_H + 4.8), (4.4, 30.0, 0.32), "orb5_grate_catwalk", bucket="frame")
        b.box((wx - side * 2.1, 0.0, FLOOR_H + 5.45), (0.14, 30.0, 1.05), "orb5_hazard_yellow", bucket="detail")
        # 3 Fuel/Cryo Umbilical Pylons per side
        for uy in (-9.0, 0.0, +9.0):
            b.chamfer_box((side * 21.0, uy, FLOOR_H + 2.2), (2.2, 2.4, 4.4), cut=0.25, mat="orb5_teal_slate_hull", bucket="frame")
            b.cylinder((side * 19.6, uy, FLOOR_H + 2.0), 0.42, 3.6, "orb5_gold_foil", segs=12)
            b.box((side * 19.8, uy, FLOOR_H + 3.6), (0.28, 1.4, 0.25), "orb5_emi_cyan", bucket="raw")

    # Flight Control Overlook Mezzanine Window above North Airlock Portal
    b.chamfer_box((0.0, sy * 0.5 - 2.2, FLOOR_H + 7.2), (16.0, 3.4, 3.6), cut=0.45, mat="orb5_slate_armor", bucket="shell")
    b.box((0.0, sy * 0.5 - 3.92, FLOOR_H + 7.2), (13.4, 0.22, 1.8), "orb5_obsidian_shutter", bucket="raw")
    b.box((0.0, sy * 0.5 - 3.85, FLOOR_H + 8.4), (12.0, 0.18, 0.22), "orb5_emi_amber", bucket="raw")
    # Walkable guidance bollards leading cleanly to the North Airlock Portal (clear 6m lane!)
    for sx_b in (-4.4, +4.4):
        b.chamfer_box((sx_b, 14.5, FLOOR_H + 0.65), (0.65, 0.65, 1.3), cut=0.10, mat="orb5_accent_orange", bucket="detail")
        b.box((sx_b, 14.5, FLOOR_H + 1.32), (0.50, 0.50, 0.18), "orb5_emi_cyan", bucket="raw")
    return b


def build_orb5_int_airlock_vestibule_12m() -> orb5.OrbitalV5Builder:
    """2. Pressurized Decon & Customs Airlock Vestibule (12x12x5.4m, Portals: N, S)."""
    b = orb5.OrbitalV5Builder("orb5_int_airlock_vestibule_12m")
    sx, sy, sz = 12.0, 12.0, 5.4
    _build_sealed_box_shell(
        b, sx, sy, sz, portals={"N", "S"},
        wall_mat="orb5_slate_armor", floor_mat="orb5_slate_deck", ceil_mat="orb5_gunmetal_dark",
        signs={"N": "security", "S": "docking_bay"},
    )

    # Central heavy pressurized bulkhead decon arch (clears 6.2m wide x 4.0m tall walking path!)
    for side in (-1.0, +1.0):
        b.chamfer_box((side * 4.4, 0.0, FLOOR_H + 2.2), (1.8, 2.2, 4.4), cut=0.25, mat="orb5_gunmetal_dark", bucket="shell")
        b.box((side * 3.45, 0.0, FLOOR_H + 2.2), (0.12, 0.9, 3.6), "orb5_emi_amber", bucket="raw")
        # Armored EVA suit & customs locker bays along East/West walls
        for ly in (-3.2, +3.2):
            b.chamfer_box((side * 4.8, ly, FLOOR_H + 1.35), (1.0, 2.8, 2.7), cut=0.12, mat="orb5_teal_slate_hull", bucket="frame")
            b.box((side * 4.28, ly, FLOOR_H + 2.2), (0.08, 2.2, 0.14), "orb5_emi_cyan", bucket="raw")
    # Overhead decon air-curtain diffuser manifold + warm ceiling cove strips
    b.chamfer_box((0.0, 0.0, sz - 0.85), (10.6, 2.2, 0.72), cut=0.14, mat="orb5_titanium_silver", bucket="frame")
    for sy_l in (-3.4, 0.0, +3.4):
        b.box((0.0, sy_l, sz - 0.56), (7.2, 0.45, 0.14), "orb5_emi_warm", bucket="raw")
    # Floor drainage grate running down center corridor axis
    b.box((0.0, 0.0, FLOOR_H + 0.015), (2.4, 10.2, 0.03), "orb5_grate_catwalk", bucket="raw")
    # Customs security check console on West flank (well clear of central 6m lane!)
    _add_console_desk(b, (-4.3, 0.0, FLOOR_H), rot_z=-math.pi * 0.5, width=2.0, ui_region="security_scan")
    return b


def build_orb5_int_transit_corridor_16m() -> orb5.OrbitalV5Builder:
    """3. Sleek Ribbed Star Citizen Orbital Transit Corridor (10x16x5.2m, Portals: N, S)."""
    b = orb5.OrbitalV5Builder("orb5_int_transit_corridor_16m")
    sx, sy, sz = 10.0, 16.0, 5.2
    _build_sealed_box_shell(
        b, sx, sy, sz, portals={"N", "S"},
        wall_mat="orb5_ceramic_interior", floor_mat="orb5_slate_deck", ceil_mat="orb5_slate_armor",
    )

    # 5 Signature Cantilevered Octagonal Bulkhead Rib Arches every 3.2m
    for i in range(5):
        ry = -6.4 + i * 3.2
        for side in (-1.0, +1.0):
            b.chamfer_box((side * 4.1, ry, FLOOR_H + 2.15), (0.75, 0.65, 4.3), cut=0.12, mat="orb5_gunmetal_dark", bucket="frame")
            b.box((side * 3.70, ry, FLOOR_H + 2.4), (0.08, 0.16, 2.8), "orb5_emi_cyan", bucket="raw")
        b.chamfer_box((0.0, ry, sz - 0.78), (8.6, 0.68, 0.58), cut=0.10, mat="orb5_gunmetal_dark", bucket="frame")

    # Recessed Obsidian Space-Viewport Windows between ribs on both East & West walls!
    for i in range(4):
        ry = -4.8 + i * 3.2
        for side in (-1.0, +1.0):
            b.chamfer_box((side * 4.42, ry, FLOOR_H + 2.2), (0.28, 2.3, 1.9), cut=0.08, mat="orb5_titanium_silver", bucket="frame")
            b.box((side * 4.30, ry, FLOOR_H + 2.2), (0.14, 1.9, 1.5), "orb5_obsidian_shutter", bucket="raw")
            b.box((side * 4.32, ry, FLOOR_H + 1.25), (0.14, 1.8, 0.12), "orb5_emi_warm", bucket="raw")

    # Continuous recessed ceiling light trough + center floor guide carpet/strip
    b.box((0.0, 0.0, sz - 0.56), (1.8, 14.4, 0.12), "orb5_emi_warm", bucket="raw")
    for side in (-1.0, +1.0):
        b.box((side * 2.2, 0.0, FLOOR_H + 0.015), (0.16, 14.8, 0.03), "orb5_emi_cyan", bucket="raw")
        b.box((side * 3.9, 0.0, FLOOR_H + 0.88), (0.12, 14.0, 0.08), "orb5_accent_orange", bucket="detail")
    b.box((0.0, 0.0, FLOOR_H + 0.012), (2.8, 14.8, 0.025), "orb5_grate_catwalk", bucket="raw")
    return b


def build_orb5_int_elevator_hub_16m() -> orb5.OrbitalV5Builder:
    """4. 4-Way Transit Junction & Twin Vertical Turbolift/Elevator Lobby (16x16x11m, Portals: N, S, W + Elevators E)."""
    b = orb5.OrbitalV5Builder("orb5_int_elevator_hub_16m")
    sx, sy, sz = 16.0, 16.0, 11.0
    _build_sealed_box_shell(
        b, sx, sy, sz, portals={"N", "S", "W"},
        wall_mat="orb5_ceramic_interior", floor_mat="orb5_slate_deck", ceil_mat="orb5_slate_armor",
        signs={"N": "concourse", "S": "docking_bay", "W": "quarters"},
    )

    # TWIN RECESSED ARMORED VERTICAL TURBOLIFT / ELEVATOR BAYS ALONG EAST WALL (`X = +7.2m`)
    for ey in (-3.2, +3.2):
        b.chamfer_box((7.1, ey, FLOOR_H + 2.4), (0.95, 4.2, 4.8), cut=0.16, mat="orb5_gunmetal_dark", bucket="shell")
        b.box((7.35, ey, FLOOR_H + 2.0), (0.35, 3.0, 3.8), "orb5_titanium_silver", bucket="frame")
        b.box((7.16, ey, FLOOR_H + 2.0), (0.12, 0.10, 3.7), "orb5_dark_recess", bucket="raw")
        # Illuminated floor-level indicator display & call panel
        b.box((7.02, ey, FLOOR_H + 4.35), (0.18, 2.8, 0.36), "orb5_emi_cyan", bucket="raw")
        b.atlas_quad((6.60, ey, FLOOR_H + 4.35), 2.4, 0.44, atlas="ui", region="flight_departures", facing="-X")
        b.box((6.95, ey - 2.35, FLOOR_H + 1.35), (0.28, 0.36, 0.65), "orb5_slate_armor", bucket="detail")
        b.box((6.78, ey - 2.35, FLOOR_H + 1.45), (0.06, 0.16, 0.22), "orb5_emi_amber", bucket="raw")
        # Vertical elevator shaft glass/obsidian tower rising to ceiling
        b.chamfer_box((7.1, ey, FLOOR_H + 7.4), (1.0, 3.8, 5.2), cut=0.18, mat="orb5_slate_armor", bucket="frame")
        b.box((6.58, ey, FLOOR_H + 7.4), (0.14, 2.4, 4.4), "orb5_obsidian_shutter", bucket="raw")

    # Sculptural octagonal upper gallery ring + glowing circular ceiling skylight halo
    b.ring((0.0, 0.0, sz - 1.2), 6.2, 4.8, 1.1, "orb5_gunmetal_dark", segs=24)
    b.ring((0.0, 0.0, sz - 1.6), 5.6, 5.1, 0.28, "orb5_emi_warm", segs=24, bucket="raw")
    for deg in (45.0, 135.0, 225.0, 315.0):
        ar = math.radians(deg)
        cx, cy = math.cos(ar) * 6.8, math.sin(ar) * 6.8
        b.chamfer_box((cx, cy, FLOOR_H + 5.0), (1.4, 1.4, 10.0), cut=0.22, mat="orb5_slate_armor", bucket="shell")
        b.box((cx * 0.88, cy * 0.88, FLOOR_H + 5.0), (0.22, 0.22, 8.2), "orb5_emi_cyan", bucket="raw")

    # Floor directional inlaid metal ring + benches tucked neatly in NW & SW corners (clear 6m crossing!)
    b.ring((0.0, 0.0, FLOOR_H + 0.015), 4.2, 3.8, 0.03, "orb5_accent_orange", segs=28, bucket="raw")
    _add_bench(b, (-5.2, +5.4, FLOOR_H), rot_z=math.radians(-45.0), length=2.8)
    _add_bench(b, (-5.2, -5.4, FLOOR_H), rot_z=math.radians(45.0), length=2.8)
    return b


def build_orb5_int_central_concourse_36m() -> orb5.OrbitalV5Builder:
    """5. Grand Two-Tier Star Citizen Orbital Central Concourse & Atrium (36x36x14m, Portals: N, S, E, W)."""
    b = orb5.OrbitalV5Builder("orb5_int_central_concourse_36m")
    sx, sy, sz = 36.0, 36.0, 14.0
    _build_sealed_box_shell(
        b, sx, sy, sz, portals={"N", "S", "E", "W"},
        wall_mat="orb5_ceramic_interior", floor_mat="orb5_slate_deck", ceil_mat="orb5_slate_armor",
        signs={"N": "observation", "S": "docking_bay", "E": "command", "W": "cantina"},
    )

    # Central Iconic Holographic Orbital Station Traffic & Planet Projection Plinth (R=4.2m — clears 6m cross-walkways!)
    b.cylinder((0.0, 0.0, FLOOR_H + 0.55), 3.6, 1.1, "orb5_gunmetal_dark", segs=24, r_top=3.0)
    b.ring((0.0, 0.0, FLOOR_H + 1.15), 3.1, 2.5, 0.24, "orb5_emi_cyan", segs=24, bucket="raw")
    # Floating holographic orbital ring + planet centerpiece (pure glowing emissive sculpture!)
    b.sphere((0.0, 0.0, FLOOR_H + 3.4), 1.35, "orb5_emi_cyan", u_segs=20, v_segs=14, bucket="raw")
    b.ring((0.0, 0.0, FLOOR_H + 3.4), 2.5, 2.25, 0.16, "orb5_emi_amber", segs=28, rot=(math.radians(24.0), math.radians(-18.0), 0.0), bucket="raw")
    b.collider.box((0.0, 0.0, FLOOR_H + 1.2), (6.4, 6.4, 2.4))

    # 8 Monumental Structural Titanium Atrium Columns + Sweeping Overhead Ceiling Arch Ribs!
    for i in range(8):
        ang = math.radians(22.5 + i * 45.0)
        ca, sa = math.cos(ang), math.sin(ang)
        px, py = ca * 13.5, sa * 13.5
        b.push_xform(Matrix.Translation((px, py, 0.0)) @ Matrix.Rotation(ang, 4, "Z"))
        b.chamfer_box((0.0, 0.0, FLOOR_H + 6.5), (1.8, 1.8, 13.0), cut=0.28, mat="orb5_slate_armor", bucket="shell")
        b.box((-0.95, 0.0, FLOOR_H + 6.5), (0.16, 0.45, 10.5), "orb5_emi_warm", bucket="raw")
        b.box((0.0, 0.0, FLOOR_H + 1.6), (2.1, 2.1, 0.45), "orb5_accent_orange", bucket="frame")
        b.pop_xform()
        # Overhead radial arch girder linking column to central atrium ceiling skylight ring
        b.tube((px, py, sz - 1.8), (ca * 6.5, sa * 6.5, sz - 1.1), 0.48, "orb5_titanium_silver", segs=10)

    # Grand Circular Atrium Ceiling Skylight Ring + Mezzanine Balcony Ring (Z = 6.2m)
    b.ring((0.0, 0.0, sz - 1.0), 14.5, 11.8, 1.2, "orb5_gunmetal_dark", segs=36)
    b.ring((0.0, 0.0, sz - 1.2), 7.2, 5.4, 1.1, "orb5_gunmetal_dark", segs=32)
    b.ring((0.0, 0.0, sz - 1.5), 6.5, 5.9, 0.25, "orb5_emi_warm", segs=32, bucket="raw")
    b.ring((0.0, 0.0, sz - 1.5), 12.6, 12.1, 0.25, "orb5_emi_cyan", segs=36, bucket="raw")

    # Second-floor perimeter mezzanine overlook balcony (Z = 5.8m) wrapping all 4 corner quadrants!
    for sx_q in (-1.0, +1.0):
        for sy_q in (-1.0, +1.0):
            b.chamfer_box((sx_q * 13.2, sy_q * 13.2, FLOOR_H + 5.6), (8.6, 8.6, 0.45), cut=2.2, mat="orb5_slate_armor", bucket="shell")
            b.box((sx_q * 9.2, sy_q * 13.2, FLOOR_H + 6.35), (0.16, 7.6, 1.05), "orb5_titanium_silver", bucket="frame")
            b.box((sx_q * 13.2, sy_q * 9.2, FLOOR_H + 6.35), (7.6, 0.16, 1.05), "orb5_titanium_silver", bucket="frame")
            b.box((sx_q * 9.1, sy_q * 13.2, FLOOR_H + 5.72), (0.14, 7.2, 0.14), "orb5_emi_amber", bucket="raw")
            # Ground-floor curved lounge benches + illuminated directory kiosks in each corner quadrant
            _add_bench(b, (sx_q * 9.8, sy_q * 9.8, FLOOR_H), rot_z=math.atan2(-sy_q, -sx_q) - math.pi * 0.5, length=3.6)
            _add_console_desk(b, (sx_q * 14.5, sy_q * 11.2, FLOOR_H), rot_z=math.pi * 0.5 if sx_q > 0 else -math.pi * 0.5, width=2.4, ui_region="flight_departures")

    # Floor concentric inlaid transit walkways guiding players visually toward all 4 portals!
    b.ring((0.0, 0.0, FLOOR_H + 0.015), 8.4, 7.8, 0.03, "orb5_ochre_livery", segs=36, bucket="raw")
    b.box((0.0, 0.0, FLOOR_H + 0.012), (4.4, 34.4, 0.024), "orb5_grate_catwalk", bucket="raw")
    b.box((0.0, 0.0, FLOOR_H + 0.012), (34.4, 4.4, 0.024), "orb5_grate_catwalk", bucket="raw")
    return b


def build_orb5_int_observation_deck_28m() -> orb5.OrbitalV5Builder:
    """6. Panoramic Cantilevered Orbital Observation Lounge (28x22x9.5m, Portal: S)."""
    b = orb5.OrbitalV5Builder("orb5_int_observation_deck_28m")
    sx, sy, sz = 28.0, 22.0, 9.5
    _build_sealed_box_shell(
        b, sx, sy, sz, portals={"S"},
        wall_mat="orb5_ceramic_interior", floor_mat="orb5_slate_deck", ceil_mat="orb5_slate_armor",
        signs={"S": "concourse"},
    )

    # Massive Panoramic North Wall Star-Viewport Gallery (6 tall dark-obsidian viewport bays + titanium ribs!)
    for i in range(6):
        vx = -10.5 + i * 4.2
        b.chamfer_box((vx, sy * 0.5 - 0.72, FLOOR_H + 4.4), (3.9, 0.52, 7.2), cut=0.18, mat="orb5_gunmetal_dark", bucket="shell")
        # Proud recessed obsidian glazing pane clearly visible inside the North gallery frame!
        b.box((vx, sy * 0.5 - 1.02, FLOOR_H + 4.4), (3.15, 0.14, 6.1), "orb5_obsidian_shutter", bucket="raw")
        b.box((vx, sy * 0.5 - 1.12, FLOOR_H + 1.18), (3.25, 0.14, 0.14), "orb5_emi_amber", bucket="raw")
        b.box((vx, sy * 0.5 - 1.12, FLOOR_H + 7.55), (3.25, 0.14, 0.12), "orb5_emi_cyan", bucket="raw")
        # Angled overhead structural arch rib sweeping back across ceiling
        b.tube((vx, sy * 0.5 - 0.9, sz - 1.0), (vx * 0.85, -sy * 0.5 + 1.2, sz - 0.9), 0.32, "orb5_titanium_silver", segs=8)

    # Side panoramic obsidian viewports along East & West walls (cleanly proud of inner wall face!)
    for side in (-1.0, +1.0):
        for vy in (-3.2, +3.2):
            b.chamfer_box((side * (sx * 0.5 - 0.72), vy, FLOOR_H + 4.0), (0.50, 5.2, 5.8), cut=0.16, mat="orb5_gunmetal_dark", bucket="frame")
            b.box((side * (sx * 0.5 - 1.00), vy, FLOOR_H + 4.0), (0.14, 4.4, 4.8), "orb5_obsidian_shutter", bucket="raw")
            b.box((side * (sx * 0.5 - 1.08), vy, FLOOR_H + 1.45), (0.12, 4.2, 0.12), "orb5_emi_amber", bucket="raw")

    # Central Illuminated Star-Chart Holographic Display Table + Terraced Lounge Seating
    b.cylinder((0.0, 2.0, FLOOR_H + 0.52), 2.8, 1.04, "orb5_slate_armor", segs=24, r_top=2.4)
    b.ring((0.0, 2.0, FLOOR_H + 1.08), 2.3, 1.9, 0.18, "orb5_emi_cyan", segs=24, bucket="raw")
    b.sphere((0.0, 2.0, FLOOR_H + 2.2), 0.82, "orb5_emi_amber", u_segs=18, v_segs=12, bucket="raw")
    b.collider.box((0.0, 2.0, FLOOR_H + 0.8), (5.2, 5.2, 1.6))

    # Facing lounge benches looking out the North panoramic viewport windows
    for lx in (-7.2, 0.0, +7.2):
        _add_bench(b, (lx, 7.6, FLOOR_H), rot_z=math.pi, length=4.2)
    for side in (-1.0, +1.0):
        _add_bench(b, (side * 8.6, -2.2, FLOOR_H), rot_z=side * math.pi * 0.5, length=3.8)

    # Warm architectural ceiling light baffles
    for ly in (-5.5, 0.0, +5.5):
        b.box((0.0, ly, sz - 0.68), (20.0, 0.52, 0.14), "orb5_emi_warm", bucket="raw")
    return b


def build_orb5_int_ops_control_bridge_24m() -> orb5.OrbitalV5Builder:
    """7. Station Flight Traffic Control & Security Ops Bridge (24x20x8.2m, Portal: W)."""
    b = orb5.OrbitalV5Builder("orb5_int_ops_control_bridge_24m")
    sx, sy, sz = 24.0, 20.0, 8.2
    _build_sealed_box_shell(
        b, sx, sy, sz, portals={"W"},
        wall_mat="orb5_slate_armor", floor_mat="orb5_slate_deck", ceil_mat="orb5_gunmetal_dark",
        signs={"W": "concourse"},
    )

    # Central Raised Tactical Holographic Radar Command Pit (R=3.6m)
    b.cylinder((1.5, 0.0, FLOOR_H + 0.45), 3.6, 0.90, "orb5_gunmetal_dark", segs=24)
    b.ring((1.5, 0.0, FLOOR_H + 0.96), 3.1, 2.6, 0.16, "orb5_emi_cyan", segs=24, bucket="raw")
    b.ring((1.5, 0.0, FLOOR_H + 1.85), 2.1, 1.9, 0.10, "orb5_emi_amber", segs=24, bucket="raw")
    b.collider.box((1.5, 0.0, FLOOR_H + 0.8), (6.6, 6.6, 1.6))

    # Wrap-Around Arc of 6 Multi-Screen ATC & Station Security Consoles!
    for deg in (-75.0, -45.0, -15.0, 15.0, 45.0, 75.0):
        ar = math.radians(deg)
        cx = 1.5 + math.cos(ar) * 7.4
        cy = math.sin(ar) * 7.4
        _add_console_desk(b, (cx, cy, FLOOR_H), rot_z=ar - math.pi * 0.5, width=2.6,
                          ui_region="flight_hud" if abs(deg) < 40 else "power_grid")

    # Massive East Wall Master Flight Traffic & Orbital Telemetry Status Screen Wall!
    b.chamfer_box((sx * 0.5 - 0.95, 0.0, FLOOR_H + 4.1), (0.8, 14.5, 5.2), cut=0.22, mat="orb5_gunmetal_dark", bucket="shell")
    b.atlas_quad((sx * 0.5 - 1.38, 0.0, FLOOR_H + 4.1), 12.6, 4.0, atlas="ui", region="flight_departures", facing="-X")
    b.box((sx * 0.5 - 1.35, 0.0, FLOOR_H + 6.5), (0.16, 13.0, 0.22), "orb5_emi_cyan", bucket="raw")

    # Suspended Circular Tactical Ceiling Ring + Lighting Grid
    b.ring((1.5, 0.0, sz - 1.0), 6.2, 5.0, 0.85, "orb5_gunmetal_dark", segs=28)
    b.ring((1.5, 0.0, sz - 1.45), 5.8, 5.3, 0.18, "orb5_emi_cyan", segs=28, bucket="raw")
    for sy_l in (-6.5, +6.5):
        b.box((0.0, sy_l, sz - 0.62), (18.0, 0.42, 0.14), "orb5_emi_warm", bucket="raw")
    return b


def build_orb5_int_cantina_shops_28m() -> orb5.OrbitalV5Builder:
    """8. Orbital Promenade Spaceport Cantina & Commercial Vendor Hall (28x20x7.8m, Portal: E)."""
    b = orb5.OrbitalV5Builder("orb5_int_cantina_shops_28m")
    sx, sy, sz = 28.0, 20.0, 7.8
    _build_sealed_box_shell(
        b, sx, sy, sz, portals={"E"},
        wall_mat="orb5_ceramic_interior", floor_mat="orb5_slate_deck", ceil_mat="orb5_slate_armor",
        signs={"E": "concourse"},
    )

    # NORTH HALF (`Y = +4..+9m`): ICONIC GLOWING SPACEPORT CANTINA BAR + LOUNGE BOOTHS!
    # Main bar counter & glowing amber backlit service canopy
    b.chamfer_box((-3.0, 5.2, FLOOR_H + 0.58), (11.5, 1.3, 1.16), cut=0.14, mat="orb5_copper_bronze", bucket="shell")
    b.box((-3.0, 4.52, FLOOR_H + 0.96), (10.8, 0.12, 0.14), "orb5_emi_amber", bucket="raw")
    b.collider.box((-3.0, 5.2, FLOOR_H + 0.6), (11.5, 1.3, 1.2))
    # Backbar illuminated shelf rack along North wall
    b.chamfer_box((-3.0, 8.6, FLOOR_H + 1.8), (11.0, 1.1, 3.6), cut=0.14, mat="orb5_gunmetal_dark", bucket="frame")
    for bz in (1.2, 2.0, 2.8):
        b.box((-3.0, 8.02, FLOOR_H + bz), (9.8, 0.10, 0.14), "orb5_emi_warm", bucket="raw")
    # Overhead glowing suspended bar canopy
    b.chamfer_box((-3.0, 5.6, FLOOR_H + 3.9), (12.0, 2.6, 0.55), cut=0.14, mat="orb5_gunmetal_dark", bucket="frame")
    b.box((-3.0, 5.6, FLOOR_H + 3.6), (11.0, 1.8, 0.12), "orb5_emi_amber", bucket="raw")
    # Bar stools arrayed along front of counter
    for k in range(7):
        bx = -7.5 + k * 1.5
        b.cylinder((bx, 3.85, FLOOR_H + 0.36), 0.10, 0.72, "orb5_titanium_silver", segs=10)
        b.cylinder((bx, 3.85, FLOOR_H + 0.74), 0.28, 0.10, "orb5_accent_orange", segs=14)
    # 2 Cozy Cantina Dining Booths on West-North side
    for bx in (-11.2, +6.2):
        b.chamfer_box((bx, 6.2, FLOOR_H + 0.42), (1.8, 1.4, 0.84), cut=0.10, mat="orb5_slate_armor", bucket="frame")
        b.box((bx, 6.2, FLOOR_H + 0.86), (1.4, 1.0, 0.06), "orb5_emi_warm", bucket="raw")
        _add_bench(b, (bx, 4.6, FLOOR_H), rot_z=0.0, length=2.4)
        _add_bench(b, (bx, 7.8, FLOOR_H), rot_z=math.pi, length=2.4)

    # SOUTH HALF (`Y = -9..-4m`): TWO ILLUMINATED MODULAR SUPPLY & GEAR VENDOR STOREFRONTS!
    for idx, (vx, sign_reg) in enumerate(((-7.0, "tech_shop"), (+4.5, "medical"))):
        b.chamfer_box((vx, -8.2, FLOOR_H + 2.2), (9.2, 2.4, 4.4), cut=0.18, mat="orb5_teal_slate_hull", bucket="shell")
        b.box((vx, -6.96, FLOOR_H + 2.1), (7.6, 0.35, 3.2), "orb5_dark_recess", bucket="raw")
        # Illuminated shop header marquee + service counter
        b.box((vx, -6.88, FLOOR_H + 4.1), (8.4, 0.18, 0.24), "orb5_emi_cyan" if idx == 0 else "orb5_emi_magenta", bucket="raw")
        b.atlas_quad((vx, -6.85, FLOOR_H + 4.65), 4.2, 0.72, atlas="signage", region=sign_reg, facing="+Y")
        b.chamfer_box((vx, -5.2, FLOOR_H + 0.55), (6.4, 1.1, 1.1), cut=0.12, mat="orb5_slate_armor", bucket="frame")
        b.box((vx, -4.62, FLOOR_H + 0.85), (5.8, 0.08, 0.12), "orb5_emi_cyan", bucket="raw")
        b.collider.box((vx, -5.2, FLOOR_H + 0.55), (6.4, 1.1, 1.1))

    # Central clear promenade spine + warm ceiling light strips
    b.box((0.0, 0.0, FLOOR_H + 0.015), (26.0, 3.8, 0.03), "orb5_grate_catwalk", bucket="raw")
    for ly in (-2.2, +2.2):
        b.box((0.0, ly, sz - 0.62), (24.0, 0.45, 0.14), "orb5_emi_warm", bucket="raw")
    return b


def build_orb5_int_crew_quarters_24m() -> orb5.OrbitalV5Builder:
    """9. Hab-Ring Pressurized Crew Quarters & Residential Cabins Wing (24x18x5.6m, Portal: E)."""
    b = orb5.OrbitalV5Builder("orb5_int_crew_quarters_24m")
    sx, sy, sz = 24.0, 18.0, 5.6
    _build_sealed_box_shell(
        b, sx, sy, sz, portals={"E"},
        wall_mat="orb5_ceramic_interior", floor_mat="orb5_slate_deck", ceil_mat="orb5_slate_armor",
        signs={"E": "concourse"},
    )

    # Central warm-lit residential spine hallway (`Y ∈ [-2.8, +2.8]`) flanked by 6 Open-Entry Crew Cabin Alcoves!
    b.box((0.0, 0.0, FLOOR_H + 0.015), (22.0, 3.6, 0.03), "orb5_grate_catwalk", bucket="raw")
    b.box((0.0, 0.0, sz - 0.60), (21.0, 1.2, 0.14), "orb5_emi_warm", bucket="raw")

    for side in (-1.0, +1.0):
        # Divider bulkheads separating 3 crew cabin alcoves per side (`X = -7.2, 0.0, +7.2`)
        for dx in (-10.8, -3.6, +3.6, +10.8):
            b.chamfer_box((dx, side * 5.8, FLOOR_H + 2.3), (0.36, 5.8, 4.6), cut=0.06, mat="orb5_slate_armor", bucket="frame")
            b.collider.box((dx, side * 5.8, FLOOR_H + 2.3), (0.36, 5.8, 4.6))
        for cx in (-7.2, 0.0, +7.2):
            # Cabin sleeping bunk pod against outer wall
            b.chamfer_box((cx - 1.4, side * 7.6, FLOOR_H + 0.45), (2.4, 1.4, 0.90), cut=0.10, mat="orb5_teal_slate_hull", bucket="frame")
            b.box((cx - 1.4, side * 7.6, FLOOR_H + 0.94), (2.2, 1.2, 0.16), "orb5_copper_bronze", bucket="detail")
            b.box((cx - 1.4, side * 8.15, FLOOR_H + 1.65), (1.8, 0.12, 0.18), "orb5_emi_warm", bucket="raw")
            # Personal EVA/crew storage locker bank + desk
            b.chamfer_box((cx + 1.8, side * 7.8, FLOOR_H + 1.25), (1.8, 1.0, 2.5), cut=0.08, mat="orb5_gunmetal_dark", bucket="frame")
            b.box((cx + 1.8, side * 7.28, FLOOR_H + 2.15), (1.4, 0.08, 0.12), "orb5_emi_cyan", bucket="raw")
            b.collider.box((cx, side * 7.6, FLOOR_H + 0.8), (5.8, 1.6, 1.6))
            # Cabin threshold archway accent strip
            b.box((cx, side * 3.1, FLOOR_H + 3.6), (4.6, 0.22, 0.18), "orb5_emi_amber", bucket="raw")

    # Rear West-End Crew Hygiene / Med-AutoDoc Alcove
    b.chamfer_box((-10.8, 0.0, FLOOR_H + 1.6), (1.6, 5.0, 3.2), cut=0.14, mat="orb5_titanium_silver", bucket="frame")
    b.atlas_quad((-9.96, 0.0, FLOOR_H + 2.1), 2.8, 1.2, atlas="ui", region="medical_vitals", facing="+X")
    b.box((-9.98, 0.0, FLOOR_H + 3.1), (0.10, 4.2, 0.16), "orb5_emi_cyan", bucket="raw")
    return b


# ===========================================================================
# 3. Canonical Interior Module Registry, Assembly Graph & Exporter
# ===========================================================================
ORB5_INT_MODULES: list[dict[str, Any]] = [
    {"id": "orb5_int_hangar_bay_48m",         "size_m": [48.0, 36.0, 18.0], "portals": ["N"],           "builder": build_orb5_int_hangar_bay_48m,         "role": "hangar"},
    {"id": "orb5_int_airlock_vestibule_12m",  "size_m": [12.0, 12.0, 5.4],  "portals": ["N", "S"],      "builder": build_orb5_int_airlock_vestibule_12m,  "role": "airlock"},
    {"id": "orb5_int_transit_corridor_16m",   "size_m": [10.0, 16.0, 5.2],  "portals": ["N", "S"],      "builder": build_orb5_int_transit_corridor_16m,   "role": "corridor"},
    {"id": "orb5_int_elevator_hub_16m",       "size_m": [16.0, 16.0, 11.0], "portals": ["N", "S", "W"], "builder": build_orb5_int_elevator_hub_16m,       "role": "elevator_hub"},
    {"id": "orb5_int_central_concourse_36m",  "size_m": [36.0, 36.0, 14.0], "portals": ["N", "S", "E", "W"], "builder": build_orb5_int_central_concourse_36m, "role": "concourse"},
    {"id": "orb5_int_observation_deck_28m",   "size_m": [28.0, 22.0, 9.5],  "portals": ["S"],           "builder": build_orb5_int_observation_deck_28m,   "role": "observation"},
    {"id": "orb5_int_ops_control_bridge_24m", "size_m": [24.0, 20.0, 8.2],  "portals": ["W"],           "builder": build_orb5_int_ops_control_bridge_24m, "role": "ops_control"},
    {"id": "orb5_int_cantina_shops_28m",      "size_m": [28.0, 20.0, 7.8],  "portals": ["E"],           "builder": build_orb5_int_cantina_shops_28m,      "role": "cantina_shops"},
    {"id": "orb5_int_crew_quarters_24m",      "size_m": [24.0, 18.0, 5.6],  "portals": ["E"],           "builder": build_orb5_int_crew_quarters_24m,      "role": "crew_quarters"},
]

# Exact 100%-Sealed Interconnected Station Interior Layout Graph (0.000m gaps!)
CANONICAL_INTERIOR_LAYOUT: list[dict[str, Any]] = [
    {"room_id": "int_concourse",     "mesh_id": "orb5_int_central_concourse_36m",  "pos": [0.0,    0.0, 0.0], "rot_z": 0.0},
    {"room_id": "int_corr_south",    "mesh_id": "orb5_int_transit_corridor_16m",   "pos": [0.0,  -26.0, 0.0], "rot_z": 0.0},
    {"room_id": "int_elevator_hub",  "mesh_id": "orb5_int_elevator_hub_16m",       "pos": [0.0,  -42.0, 0.0], "rot_z": 0.0},
    {"room_id": "int_airlock",       "mesh_id": "orb5_int_airlock_vestibule_12m",  "pos": [0.0,  -56.0, 0.0], "rot_z": 0.0},
    {"room_id": "int_hangar_bay",    "mesh_id": "orb5_int_hangar_bay_48m",         "pos": [0.0,  -80.0, 0.0], "rot_z": 0.0},
    {"room_id": "int_corr_north",    "mesh_id": "orb5_int_transit_corridor_16m",   "pos": [0.0,  +26.0, 0.0], "rot_z": 0.0},
    {"room_id": "int_observation",   "mesh_id": "orb5_int_observation_deck_28m",   "pos": [0.0,  +45.0, 0.0], "rot_z": 0.0},
    {"room_id": "int_ops_control",   "mesh_id": "orb5_int_ops_control_bridge_24m", "pos": [+30.0,  0.0, 0.0], "rot_z": 0.0},
    {"room_id": "int_cantina_shops", "mesh_id": "orb5_int_cantina_shops_28m",      "pos": [-32.0,  0.0, 0.0], "rot_z": 0.0},
    {"room_id": "int_crew_quarters", "mesh_id": "orb5_int_crew_quarters_24m",      "pos": [-20.0,-42.0, 0.0], "rot_z": 0.0},
]

CANONICAL_PORTAL_CONNECTIONS: list[tuple[str, str, str, str, list[float]]] = [
    ("int_hangar_bay",   "N", "int_airlock",       "S", [0.0,  -62.0, FLOOR_H]),
    ("int_airlock",      "N", "int_elevator_hub",  "S", [0.0,  -50.0, FLOOR_H]),
    ("int_elevator_hub", "W", "int_crew_quarters", "E", [-8.0, -42.0, FLOOR_H]),
    ("int_elevator_hub", "N", "int_corr_south",    "S", [0.0,  -34.0, FLOOR_H]),
    ("int_corr_south",   "N", "int_concourse",     "S", [0.0,  -18.0, FLOOR_H]),
    ("int_concourse",    "E", "int_ops_control",   "W", [+18.0,  0.0, FLOOR_H]),
    ("int_concourse",    "W", "int_cantina_shops", "E", [-18.0,  0.0, FLOOR_H]),
    ("int_concourse",    "N", "int_corr_north",    "S", [0.0,  +18.0, FLOOR_H]),
    ("int_corr_north",   "N", "int_observation",   "S", [0.0,  +34.0, FLOOR_H]),
]


def export_all_orb5_interiors(out_dir: str = ORB5_INT_OUT_DIR) -> dict[str, Any]:
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    records: list[dict[str, Any]] = []
    total_tris = 0

    for idx, entry in enumerate(ORB5_INT_MODULES, 1):
        mid = entry["id"]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mats = orb5.build_orb5_materials()
        b = entry["builder"]()
        obj, meta = b.finalize(mats, ground_snap=True)
        glb_path = os.path.join(out_dir, f"{mid}.glb")
        export_glb(obj, glb_path)

        # Export paired walkable `_c.glb` collision mesh!
        col_mesh = b.collider.to_mesh()
        col_obj = bpy.data.objects.new(col_mesh.name, col_mesh)
        bpy.context.scene.collection.objects.link(col_obj)
        col_glb = os.path.join(out_dir, f"{mid}_c.glb")
        export_glb(col_obj, col_glb)
        col_tris = sum(len(p.vertices) - 2 for p in col_mesh.polygons)

        total_tris += meta["tris"]
        rec = {
            "index": idx,
            "id": mid,
            "role": entry["role"],
            "enterable": True,
            "has_collider": True,
            "portals": entry["portals"],
            "portal_clear_size_m": [PORTAL_W, PORTAL_H],
            "walkable_floor_z_m": FLOOR_H,
            "glb": f"{mid}.glb",
            "collision_glb": f"{mid}_c.glb",
            "collision_tris": col_tris,
            **meta,
        }
        records.append(rec)
        print(
            f"[orb5_int] {idx:02d}/{len(ORB5_INT_MODULES)} {mid:32s} | "
            f"{meta['tris']:6,d} tris | col={col_tris:3d} tris | size={meta['size_m']} | portals={entry['portals']}"
        )

    manifest = {
        "library": "SpaceGame_Orbital_Station_Interconnected_Interior_Kit_v5",
        "version": "5.0",
        "module_count": len(records),
        "collider_count": len(records),
        "walkable_floor_z_m": FLOOR_H,
        "portal_clear_size_m": [PORTAL_W, PORTAL_H],
        "total_unique_tris": total_tris,
        "build_time_s": round(time.time() - t0, 2),
        "canonical_layout": CANONICAL_INTERIOR_LAYOUT,
        "canonical_connections": [
            {"from_room": a, "from_face": fa, "to_room": c, "to_face": fc, "threshold_xyz": pt}
            for (a, fa, c, fc, pt) in CANONICAL_PORTAL_CONNECTIONS
        ],
        "modules": records,
    }
    mf_path = os.path.join(out_dir, "orbital_v5_interior_kit_manifest.json")
    with open(mf_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[orb5_int] Exported {len(records)} enterable modules + {len(records)} colliders ({total_tris:,d} tris) in {manifest['build_time_s']}s")
    return manifest


if __name__ == "__main__":
    export_all_orb5_interiors()
