#!/usr/bin/env python3
"""Halcyon V5.5 — Bold Creative Curved-Upper / Tucked-Underbelly Heavy Exploration Corvette Builder.

Manufacturer: Tessel Yards (Mk-IV Deep-Range Corvette Series — HALCYON // KF-207)
Design Soul: Original Iconic Halcyon Funky Curved-Upper / Overhanging-Bridge / Smaller-Underbelly
             Silhouette elevated to AAA Star-Citizen x Andor x Firefly Serenity Nanite Quality!
Dimensions: ~56.0 m L x 22.8 m W x 12.1 m H (2 Walkable Decks, 100% Physicalized ty_* Interior)

Exports:
  - SourceAssets/generated/ships_v5/halcyon_v5/halcyon_v5.glb
  - SourceAssets/generated/ships_v5/halcyon_v5/halcyon_v5_report.json

Zero collision guarantee: ONLY writes inside SourceAssets/generated/ships_v5/halcyon_v5/.
"""

from __future__ import annotations

import json
import math
import os
import sys
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

from loc_kit.geom import PROJECT, export_objs_glb  # noqa: E402
from ship_kits.ship_geom import ShipKitBuilder  # noqa: E402
from ship_kits.ship_materials_lib import (  # noqa: E402
    TY_SLOTS,
    _draw_text,
    _fill_rect,
    _make_atlas_material,
    _save_png_u8,
    _stroke_rect,
    build_tessel_yards_materials,
)
from ship_kits.tessel_yards_kit import build_part, inspect_glb_materials  # noqa: E402

HALCYON_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v5", "halcyon_v5")
HALCYON_GLB_PATH = os.path.join(HALCYON_OUT_DIR, "halcyon_v5.glb")
HALCYON_REPORT_PATH = os.path.join(HALCYON_OUT_DIR, "halcyon_v5_report.json")
HALCYON_DECAL_PATH = os.path.join(HALCYON_OUT_DIR, "halcyon_v5_registry_decal.png")


# ---------------------------------------------------------------------------
# Subtle Weathered Matte Hull Registry Stencil ("HALCYON // KF-207" — ZERO orange!)
# ---------------------------------------------------------------------------
def build_halcyon_registry_material(mats: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Material]:
    os.makedirs(HALCYON_OUT_DIR, exist_ok=True)
    w, h = 1024, 256
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    # Matte weathered bone-chalk aerospace plate matching hull ceramic with muted military olive stripe
    arr[:, :] = (182, 180, 173)
    _stroke_rect(arr, 8, 8, w - 8, h - 8, (46, 50, 54), t=6)
    _fill_rect(arr, 18, 18, 72, h - 18, (82, 92, 76))      # Weathered sage-olive squadron bar
    _fill_rect(arr, 80, 18, 96, h - 18, (42, 46, 50))
    _draw_text(arr, "HALCYON // KF-207", 118, 52, scale=8, col=(34, 38, 42))
    _fill_rect(arr, 118, 134, w - 36, 140, (82, 92, 76))
    _draw_text(arr, "TESSEL YARDS DEEP-RANGE CORVETTE", 118, 164, scale=4, col=(64, 68, 72))

    # Subtle weathered surface dust & micro-chipping so registry looks authentically stenciled on metal
    rng = np.random.default_rng(2070)
    arr = np.clip(arr.astype(np.float32) + rng.normal(0.0, 7.0, size=(h, w, 1)), 0, 255).astype(np.uint8)
    _save_png_u8(HALCYON_DECAL_PATH, arr)

    ext_mats = dict(mats)
    ext_mats["ty_ship_registry"] = _make_atlas_material(
        "TY_halcyon_v5_registry",
        HALCYON_DECAL_PATH,
        emission_strength=0.0,
        roughness=0.68,
        base_mult=0.92,
    )
    return ext_mats


def _spawn_kit(
    scene: bpy.types.Scene,
    kit_cache: dict[str, bpy.types.Mesh],
    mats: dict[str, bpy.types.Material],
    part_id: str,
    pos: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float | tuple[float, float, float] = 1.0,
    name: str | None = None,
    out_list: list[bpy.types.Object] | None = None,
) -> bpy.types.Object:
    mesh = kit_cache.get(part_id)
    if mesh is None:
        tmp_obj, _ = build_part(part_id, mats=mats)
        mesh = tmp_obj.data
        mesh.use_fake_user = True
        bpy.data.objects.remove(tmp_obj, do_unlink=True)
        kit_cache[part_id] = mesh
    obj = bpy.data.objects.new(name or part_id, mesh)
    scene.collection.objects.link(obj)
    obj.location = Vector(pos)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    if isinstance(scale, (int, float)):
        obj.scale = (float(scale), float(scale), float(scale))
    else:
        obj.scale = tuple(float(s) for s in scale)
    if out_list is not None:
        out_list.append(obj)
    return obj


# ---------------------------------------------------------------------------
# Exterior Hull Architecture: Sculpted Vaulted Curved Upper Carapace +
# Cantilevered Overhanging Greenhouse Bridge + Smaller Tucked Underbelly Keel!
# ---------------------------------------------------------------------------
def _build_halcyon_exterior_hull(mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Sculpts Halcyon V5.5's unmistakable creative curved-upper / tucked-underbelly silhouette.

    Strictly engineered around 100% open walkable 2-deck interior cavities:
      - Lower Deck cavity (inside smaller tucked underbelly):
          X in [-16.5, +8.4], Y in [-5.1, +5.1], Z in [-0.10, +2.92]
      - Upper Deck cavity (inside broad vaulted upper carapace + neck + overhanging bridge):
          Engine Atrium & Mezzanine: X in [-10.5, -0.5], Y in [-5.1, +5.1], Z in [0.0, +6.05]
          Upper Spine & Neck:        X in [-0.5, +14.8], Y in [-2.5, +2.5], Z in [+3.10, +5.95]
          Overhanging Bridge Prow:   X in [+14.8, +26.4], Y in [-4.1, +4.1], Z in [+3.10, +6.05]
    """
    slots = list(TY_SLOTS) + ["ty_ship_registry"]
    b = ShipKitBuilder("halcyon_v5_hull_exterior", slots=slots)

    # ==================================================================
    # 1. BROAD COMPOUND-CURVED VAULTED UPPER HULL CARAPACE (X = -21.8 .. +11.2)
    #    Gracefully arched dome crown + wide overhanging curved flanks (~21.4 m W)
    #    sweeping INWARD underneath to meet the narrower tucked underbelly (~10.6 m W)!
    # ==================================================================
    # Each station: (x, y_max, z_crown, z_bel, y_tuck_in, z_inner_ceil, y_inner)
    upper_stations = [
        (-21.8,  9.20, 6.50, 2.55, 5.20, 6.20, 5.45),
        (-18.5, 10.25, 7.05, 2.40, 5.45, 6.22, 5.45),
        (-14.0, 10.70, 7.42, 2.35, 5.45, 6.25, 5.45),
        (-8.5,  10.85, 7.62, 2.35, 5.45, 6.25, 5.45),
        (-2.0,  10.75, 7.65, 2.35, 5.45, 6.25, 5.45),
        (+3.5,  10.05, 7.45, 2.38, 5.30, 6.20, 5.30),
        (+7.8,   8.35, 7.02, 2.45, 4.75, 6.12, 4.75),
        (+10.8,  5.65, 6.48, 2.58, 3.65, 6.08, 3.55),
    ]

    def _upper_c_arch_ring(st: tuple[float, ...]) -> list[tuple[float, float, float]]:
        """Closed thick C-arch cross-section wrapping outside & over the interior cavity."""
        x, ym, zc, zb, y_tuck, z_ic, y_in = st
        # Outer 13-point compound-curved vaulted carapace contour (Stbd bottom -> Stbd curve -> Crown -> Port curve -> Port bottom)
        outer = [
            (x, -y_tuck,        zb),
            (x, -ym * 0.86,     zb + 0.32),
            (x, -ym * 1.00,     zb + 1.38),
            (x, -ym * 0.96,     zb + 2.65),
            (x, -ym * 0.78,     zc - 1.10),
            (x, -ym * 0.44,     zc - 0.24),
            (x,  0.0,           zc + 0.14),
            (x, +ym * 0.44,     zc - 0.24),
            (x, +ym * 0.78,     zc - 1.10),
            (x, +ym * 0.96,     zb + 2.65),
            (x, +ym * 1.00,     zb + 1.38),
            (x, +ym * 0.86,     zb + 0.32),
            (x, +y_tuck,        zb),
        ]
        # Inner cavity boundary strictly outside interior rooms
        inner = [
            (x, +y_in,          zb + 0.15),
            (x, +y_in,          z_ic),
            (x,  0.0,           z_ic + 0.08),
            (x, -y_in,          z_ic),
            (x, -y_in,          zb + 0.15),
        ]
        return outer + inner

    b.loft_sections([_upper_c_arch_ring(st) for st in upper_stations], mat="ty_hull_gunmetal", bucket="heavy",
                    cap_start=True, cap_end=True)

    # OVERLAPPING SCULPTED SMOOTH-CURVED BONE-CHALK ARMOR CARAPACE BAYS (4 distinct segmented curved hull shells!)
    # Uses 9-point smooth super-elliptical compound arch so upper hull flows smoothly like real formed aerospace skin!
    def _curved_shoulder_shell(
        x_list: list[tuple[float, float, float, float]],
        side: float,
        t_off: float = 0.14,
        thick: float = 0.24,
        mat: str = "ty_hull_ceramic_white",
    ) -> None:
        secs = []
        n_arc = 9
        for x, ym, zc, zb in x_list:
            z0 = zb + 1.62
            zh = (zc + 0.08) - z0
            y_outer_base = ym * 0.995 + t_off
            y_crown = ym * 0.18 + t_off * 0.5
            pts_out = []
            pts_in = []
            for k in range(n_arc):
                u = k / (n_arc - 1)  # 0 at lower shoulder chine -> 1 at upper dorsal spine
                ang = u * (math.pi * 0.48)
                cy = math.pow(max(0.0, math.cos(ang)), 0.86)
                sz = math.pow(max(0.0, math.sin(ang)), 0.88)
                yy = y_crown + (y_outer_base - y_crown) * cy
                zz = z0 + zh * sz
                # Outward normal approximation for clean constant plate thickness
                ny = max(0.15, cy)
                nz = max(0.15, sz)
                nlen = math.hypot(ny, nz)
                ny, nz = ny / nlen, nz / nlen
                pts_out.append((x, side * yy, zz))
                pts_in.append((x, side * (yy - ny * thick), zz - nz * thick))
            ring = pts_out + list(reversed(pts_in))
            secs.append(ring if side > 0 else list(reversed(ring)))
        b.loft_sections(secs, mat=mat, bucket="smooth", cap_start=True, cap_end=True)

    def _interp_upper(x_val: float) -> tuple[float, float, float, float]:
        for i in range(len(upper_stations) - 1):
            a, c = upper_stations[i], upper_stations[i + 1]
            if a[0] <= x_val <= c[0]:
                t = (x_val - a[0]) / max(1e-5, c[0] - a[0])
                return (
                    x_val,
                    a[1] + (c[1] - a[1]) * t,
                    a[2] + (c[2] - a[2]) * t,
                    a[3] + (c[3] - a[3]) * t,
                )
        s = upper_stations[0] if x_val < upper_stations[0][0] else upper_stations[-1]
        return (x_val, s[1], s[2], s[3])

    bay_spans = [
        (-20.8, -13.6, "ty_hull_slate"),
        (-13.1, -5.2,  "ty_hull_ceramic_white"),
        (-4.7,  +3.2,  "ty_hull_ceramic_white"),
        (+3.7,  +9.8,  "ty_hull_ceramic_white"),
    ]
    for side in (-1.0, 1.0):
        for x0, x1, bmat in bay_spans:
            xs = [x0 + (x1 - x0) * k / 4.0 for k in range(5)]
            _curved_shoulder_shell([_interp_upper(xx) for xx in xs], side, t_off=0.14, thick=0.24, mat=bmat)

        # Sweeping Lower Overhang Curved Chine Skirt (Weathered Battleship Slate hugging the dramatic undercut!)
        skirt_xs = [-21.0, -16.0, -10.0, -3.5, +2.5, +7.2, +10.2]
        skirt_secs = []
        for xx in skirt_xs:
            _, ym, zc, zb = _interp_upper(xx)
            ring = [
                (xx, side * (ym * 0.85), zb + 0.16),
                (xx, side * (ym * 1.03), zb + 1.38),
                (xx, side * (ym * 1.01), zb + 1.72),
                (xx, side * (ym * 0.84), zb + 0.50),
            ]
            skirt_secs.append(ring if side > 0 else list(reversed(ring)))
        b.loft_sections(skirt_secs, mat="ty_hull_slate", bucket="heavy")

        # Subtle Restrained Military Sage-Olive Squadron Band hugging the recessed flank beltline (ZERO toy orange!)
        olive_secs = []
        for xx in [-18.5, -11.0, -3.0, +4.0, +9.4]:
            _, ym, _, zb = _interp_upper(xx)
            ring = [
                (xx, side * (ym * 1.015), zb + 1.56),
                (xx, side * (ym * 1.038), zb + 1.62),
                (xx, side * (ym * 1.024), zb + 1.94),
                (xx, side * (ym * 0.996), zb + 1.90),
            ]
            olive_secs.append(ring if side > 0 else list(reversed(ring)))
        b.loft_sections(olive_secs, mat="ty_hull_accent_amber", bucket="fine")

        # Raised Sculpted Upper-Shoulder Armor Hatches & Recessed Panel Seams along curved roof!
        for hx in (-9.2, -0.8, +6.6):
            _, ym, zc, zb = _interp_upper(hx)
            b.push_tr((hx, side * (ym * 0.56), zc - 0.34), (side * math.radians(-26.0), 0.0, 0.0))
            b.chamfer_box((0.0, 0.0, 0.0), (2.8, 1.55, 0.22), cut=0.14, mat="ty_hull_slate", bucket="plate")
            b.box((0.0, 0.0, 0.12), (1.8, 0.72, 0.06), "ty_hull_gunmetal", bucket="mech")
            b.pop_xform()

        # ICONIC ROW OF 6 RECESSED ARMORED UPPER-DECK PORTHOLE WINDOWS ALONG CURVED FLANK!
        for wx in (-7.2, -4.6, -2.0, +0.6, +3.2, +5.8):
            _, ym, zc, zb = _interp_upper(wx)
            _, ym_f, _, _ = _interp_upper(wx + 0.5)
            _, ym_b, _, _ = _interp_upper(wx - 0.5)
            yaw = side * math.atan2(ym_f - ym_b, 1.0)
            wy = side * (ym * 0.962 + 0.18)
            wz = zb + 2.48
            b.push_tr((wx, wy, wz), (side * math.radians(-18.0), 0.0, yaw))
            b.chamfer_box((0.0, 0.0, 0.0), (1.32, 0.24, 0.78), cut=0.08, mat="ty_int_frame_dark", bucket="mech")
            b.box((0.0, side * 0.06, 0.0), (1.06, 0.16, 0.54), "ty_armor_carbon", bucket="fine")
            b.box((0.0, side * 0.09, 0.0), (0.96, 0.04, 0.44), "ty_emi_warm", bucket="raw")
            b.box((0.0, side * 0.13, 0.0), (1.02, 0.02, 0.50), "ty_canopy_glass", bucket="raw")
            b.box((0.0, side * 0.14, 0.0), (0.06, 0.05, 0.52), "ty_titanium_bare", bucket="fine")
            b.pop_xform()

        # Subtle Matte Weathered Hull Registry Stencil ("HALCYON // KF-207") cleanly proud & parallel to curved flank!
        b._atlas_quad(
            center=(-1.0, side * 10.90, 4.24),
            width=4.6,
            height=1.15,
            mat="ty_ship_registry",
            uv_rect=(0.0, 0.0, 1.0, 1.0),
            facing="+Y" if side > 0 else "-Y",
            tilt_x=side * math.radians(-18.5),
            yaw_z=0.0,
            roll_y=0.0,
        )

        # Exposed Structural Armored Rib Collars bridging across curved dorsal bays (breaks up smooth surfaces!)
        for rx in (-13.35, -4.95, +3.45):
            _, ym, zc, zb = _interp_upper(rx)
            rib_pts = [
                (rx, side * (ym * 0.99), zb + 1.55),
                (rx, side * (ym * 0.95), zb + 2.75),
                (rx, side * (ym * 0.77), zc - 1.04),
                (rx, side * (ym * 0.43), zc - 0.18),
                (rx, side * (ym * 0.18), zc + 0.06),
            ]
            for k in range(len(rib_pts) - 1):
                b.beam(rib_pts[k], rib_pts[k + 1], 0.34, 0.24, "ty_hull_gunmetal", bucket="mech")

    # ==================================================================
    # 2. SCULPTED CURVED DORSAL SPINE FAIRING & RECESSED RADIATOR DECK
    #    Gracefully arched spine running from bridge neck aft to stern (Z = +7.3 .. +8.45 m)
    # ==================================================================
    spine_stations = [
        (-20.4, 2.35, 6.72, 7.42),
        (-14.5, 2.85, 7.28, 8.08),
        (-7.5,  2.95, 7.50, 8.32),
        (-1.2,  2.85, 7.52, 8.36),
        (+4.8,  2.40, 7.24, 8.02),
        (+9.5,  1.85, 6.72, 7.36),
        (+12.8, 1.25, 6.26, 6.70),
    ]
    spine_secs = [
        [(x, -hw, zb), (x, +hw, zb), (x, +hw * 0.66, zt), (x, 0.0, zt + 0.14), (x, -hw * 0.66, zt)]
        for x, hw, zb, zt in spine_stations
    ]
    b.loft_sections(spine_secs, mat="ty_hull_gunmetal", bucket="heavy")
    # Overlapping matte bone-chalk curved dorsal spine crown slabs
    for dx, dl, dz in ((-10.8, 5.2, 8.28), (+3.6, 5.4, 8.02)):
        b.chamfer_box((dx, 0.0, dz), (dl, 3.10, 0.26), cut=0.28, mat="ty_hull_ceramic_white", bucket="plate",
                      rot=(0.0, math.radians(4.5 if dx > 0 else -1.8), 0.0))
    # Dorsal Super-Firing Turret Sunken Octagonal Barbette Collar (X = -2.2, Z = +8.36 m)
    b.ring((-2.2, 0.0, 8.38), 2.55, 1.72, 0.46, "ty_hull_gunmetal", segs=8, bucket="heavy")
    b.ring((-2.2, 0.0, 8.62), 2.25, 1.78, 0.14, "ty_titanium_bare", segs=16, bucket="mech")

    # Twin Recessed Aft Dorsal Heat-Sink Thermal Radiator Louver Channels (X = -13.5 .. -19.5, Y = ±4.2)
    for side in (-1.0, 1.0):
        b.chamfer_box((-16.5, side * 4.35, 7.22), (7.6, 2.55, 0.42), cut=0.18, mat="ty_armor_carbon", bucket="heavy",
                      rot=(side * math.radians(10.0), math.radians(-5.5), 0.0))
        b.box((-16.5, side * 3.05, 7.45), (7.4, 0.24, 0.34), "ty_hull_slate", bucket="plate",
              rot=(0.0, math.radians(-5.5), 0.0))
        b.box((-16.5, side * 5.65, 7.05), (7.4, 0.24, 0.34), "ty_hull_slate", bucket="plate",
              rot=(0.0, math.radians(-5.5), 0.0))

    # Forward Neck-Mounted Angled Radar Dish & Whip Comms Mast (honoring original Halcyon's iconic dish!)
    b.chamfer_box((12.4, 0.0, 6.72), (1.95, 1.45, 0.55), cut=0.16, mat="ty_hull_gunmetal", bucket="heavy")
    b.cylinder((12.7, -0.55, 7.35), 0.12, 0.95, "ty_hull_slate", segs=14, bucket="mech")
    # Parabolic directional comms dish facing forward-upward
    b.lathe([(0.06, 0.0), (0.38, 0.08), (0.68, 0.24), (0.72, 0.28), (0.62, 0.28), (0.32, 0.14)],
            center=(12.85, -0.55, 7.92), segs=24, mat="ty_hull_ceramic_white", bucket="smooth",
            rot=(0.0, math.radians(74.0), math.radians(-14.0)), closed=False)
    b.tube((12.85, -0.55, 7.92), (13.38, -0.68, 8.05), 0.032, "ty_titanium_bare", segs=10)
    # Tall swept titanium whip antenna beside dish
    b.tube((12.15, +0.42, 6.95), (11.75, +0.46, 9.65), 0.042, "ty_titanium_bare", segs=12, r1=0.012)
    b.cylinder((11.75, +0.46, 9.68), 0.055, 0.09, "ty_emi_red", segs=12, bucket="raw")

    # ==================================================================
    # 3. SCULPTED PINCHED ARMORED NECK (X = +10.6 .. +15.4 m, Z = +2.45 .. +6.48 m)
    #    Creates the dramatic vertical step & horizontal waist separating the broad curved
    #    upper body from the cantilevered overhanging panoramic bridge prow!
    # ==================================================================
    neck_stations = [
        (10.6, 5.20, 6.45, 2.55, 2.75, 6.04),
        (12.2, 4.10, 6.32, 2.65, 2.65, 6.02),
        (13.8, 3.85, 6.30, 2.65, 2.65, 6.02),
        (15.2, 4.35, 6.46, 2.48, 2.95, 6.06),
    ]
    neck_rings = []
    for x, hw, zt, zb, y_in, z_ic in neck_stations:
        outer = [
            (x, -hw * 0.78, zb),
            (x, -hw,        zb + 0.72),
            (x, -hw * 0.96, zt - 0.85),
            (x, -hw * 0.62, zt),
            (x,  0.0,       zt + 0.14),
            (x, +hw * 0.62, zt),
            (x, +hw * 0.96, zt - 0.85),
            (x, +hw,        zb + 0.72),
            (x, +hw * 0.78, zb),
        ]
        inner = [
            (x, +y_in,      3.06),
            (x, +y_in,      z_ic),
            (x,  0.0,       z_ic + 0.04),
            (x, -y_in,      z_ic),
            (x, -y_in,      3.06),
        ]
        neck_rings.append(outer + inner)
    b.loft_sections(neck_rings, mat="ty_hull_slate", bucket="heavy", cap_start=True, cap_end=True)

    # Heavy structural neck armor ribs + external armored umbilical conduits bridging neck to bridge!
    for nx in (11.6, 13.0, 14.4):
        b.chamfer_box((nx, 0.0, 2.75), (0.48, 7.6, 0.56), cut=0.08, mat="ty_hull_gunmetal", bucket="heavy")
        for side in (-1.0, 1.0):
            b.box((nx, side * 3.92, 4.45), (0.36, 0.28, 2.80), "ty_hull_gunmetal", bucket="mech")
    for side in (-1.0, 1.0):
        b.tube((10.4, side * 4.10, 3.45), (15.4, side * 4.10, 3.45), 0.13, "ty_hull_gunmetal", segs=12)
        b.tube((10.4, side * 4.16, 3.74), (15.4, side * 4.16, 3.74), 0.075, "ty_titanium_bare", segs=10)
        # Neck armored utility maintenance hatches + subtle side viewport
        b.chamfer_box((13.0, side * 3.95, 4.55), (1.75, 0.16, 0.92), cut=0.08, mat="ty_hull_ceramic_white", bucket="plate")
        b.box((13.0, side * 4.04, 4.55), (0.75, 0.08, 0.42), "ty_armor_carbon", bucket="fine")

    # ==================================================================
    # 4. ICONIC CANTILEVERED OVERHANGING CURVED GREENHOUSE BRIDGE PROW
    #    (X = +14.8 .. +27.5 m, Z = +1.95 .. +6.85 m — FLOATING IN OPEN AIR!)
    #    Direct 10x AAA evolution of Halcyon's signature curved panoramic nose!
    # ==================================================================
    # 4A. Sculpted Rounded Lower Bridge Chin Bowl (strictly below bridge floor Z = 3.12 m, curving up at nose!)
    chin_stations = [
        (14.8, 4.25, 3.20, 2.42, 4.05),
        (16.8, 4.65, 3.55, 2.15, 4.10),
        (19.6, 4.72, 3.65, 1.98, 4.12),
        (22.4, 4.42, 3.60, 2.02, 4.10),
        (24.8, 3.65, 3.45, 2.24, 4.05),
        (26.4, 2.48, 3.30, 2.65, 3.98),
        (27.35, 1.15, 3.38, 3.15, 3.84),
    ]
    chin_rings = []
    for x, hw, y_bot, z_bot, z_sill in chin_stations:
        # Solid rounded U-chin shell below bridge floor (Z_bot .. Z_floor=3.06)
        chin_rings.append([
            (x, -y_bot * 0.55, z_bot),
            (x, +y_bot * 0.55, z_bot),
            (x, +hw * 0.94,    z_bot + (z_sill - z_bot) * 0.34),
            (x, +hw,           z_sill - 0.14),
            (x, +hw * 0.92,    3.08),
            (x, -hw * 0.92,    3.08),
            (x, -hw,           z_sill - 0.14),
            (x, -hw * 0.94,    z_bot + (z_sill - z_bot) * 0.34),
        ])
    b.loft_sections(chin_rings, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

    # Curved Matte Bone-Chalk Armored Nose Bumper Collar wrapping smoothly around the bridge sill!
    nose_collar_pts = [
        (15.2, +4.46, 3.62), (18.2, +4.76, 3.62), (21.5, +4.60, 3.62), (24.4, +3.85, 3.62),
        (26.3, +2.62, 3.62), (27.35, +1.18, 3.62), (27.35, -1.18, 3.62),
        (26.3, -2.62, 3.62), (24.4, -3.85, 3.62), (21.5, -4.60, 3.62), (18.2, -4.76, 3.62), (15.2, -4.46, 3.62),
    ]
    for i in range(len(nose_collar_pts) - 1):
        p0, p1 = nose_collar_pts[i], nose_collar_pts[i + 1]
        b.beam(p0, p1, 0.36, 0.56, "ty_hull_ceramic_white", bucket="plate")
        b.beam((p0[0], p0[1] * 1.012, 3.30), (p1[0], p1[1] * 1.012, 3.30), 0.14, 0.14, "ty_hull_accent_amber", bucket="fine")
        b.beam((p0[0], p0[1] * 1.008, 3.92), (p1[0], p1[1] * 1.008, 3.92), 0.18, 0.12, "ty_hull_slate", bucket="mech")

    # Under-Chin Dark Carbon Heat-Shield Armor Ribs + Forward Docking Floodlights
    for cx, cw in ((18.2, 5.2), (21.4, 4.8), (24.2, 3.4)):
        b.chamfer_box((cx, 0.0, 2.02 if cx < 23 else 2.26), (2.4, cw, 0.24), cut=0.22, mat="ty_armor_carbon", bucket="plate")
    for sy in (-1.0, 1.0):
        b.box((27.05, sy * 1.65, 3.56), (0.28, 0.52, 0.20), "ty_emi_warm", bucket="raw", rot=(0.0, 0.0, sy * -0.45))

    # 4B. Sculpted Domed Overhanging Bridge Roof Carapace (Z >= +6.06 m arching smoothly down to curved visor brow!)
    broof_stations = [
        (14.8, 4.25, 3.15, 6.08, 6.82),
        (17.5, 4.55, 3.45, 6.08, 6.92),
        (20.6, 4.35, 3.25, 6.04, 6.82),
        (23.2, 3.65, 2.75, 5.92, 6.55),
        (25.0, 2.55, 1.95, 5.72, 6.18),
        (25.85, 1.55, 1.15, 5.56, 5.88),
    ]
    broof_secs = [
        [
            (x, -hw, z_bot), (x, +hw, z_bot), (x, +hw * 0.86, z_top - 0.34),
            (x, +tw * 0.55, z_top), (x, 0.0, z_top + 0.14),
            (x, -tw * 0.55, z_top), (x, -hw * 0.86, z_top - 0.34),
        ]
        for x, hw, tw, z_bot, z_top in broof_stations
    ]
    b.loft_sections(broof_secs, mat="ty_hull_gunmetal", bucket="heavy")
    # Overlapping Matte Bone-Chalk Curved Bridge Roof Crown Armor Cap
    bcap_secs = [
        [(x, -tw * 0.62, z_top - 0.04), (x, +tw * 0.62, z_top - 0.04),
         (x, +tw * 0.45, z_top + 0.22), (x, 0.0, z_top + 0.30), (x, -tw * 0.45, z_top + 0.22)]
        for x, _, tw, _, z_top in broof_stations[:-1]
    ]
    b.loft_sections(bcap_secs, mat="ty_hull_ceramic_white", bucket="plate")

    # 4C. WRAP-AROUND 9-SEGMENT CURVED PANORAMIC GREENHOUSE BRIDGE WINDOWS!
    # Huge open armored viewport panes sweeping 210 deg around the overhanging curved nose!
    sill_pts = [
        (15.6,  +4.32, 4.14), (18.4,  +4.58, 4.14), (21.6,  +4.42, 4.12), (24.5,  +3.62, 4.08),
        (26.55, +2.15, 4.02), (27.15, +0.92, 3.98), (27.15, -0.92, 3.98), (26.55, -2.15, 4.02),
        (24.5,  -3.62, 4.08), (21.6,  -4.42, 4.12), (18.4,  -4.58, 4.14), (15.6,  -4.32, 4.14),
    ]
    brow_pts = [
        (15.6,  +4.18, 6.04), (18.4,  +4.36, 6.02), (21.3,  +4.12, 5.95), (23.6,  +3.28, 5.82),
        (25.15, +1.96, 5.66), (25.75, +0.82, 5.56), (25.75, -0.82, 5.56), (25.15, -1.96, 5.66),
        (23.6,  -3.28, 5.82), (21.3,  -4.12, 5.95), (18.4,  -4.36, 6.02), (15.6,  -4.18, 6.04),
    ]

    for i in range(len(sill_pts) - 1):
        p0, p1 = sill_pts[i], sill_pts[i + 1]
        q0, q1 = brow_pts[i], brow_pts[i + 1]
        seg_mid = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5)
        q_mid = ((q0[0] + q1[0]) * 0.5, (q0[1] + q1[1]) * 0.5)
        z_s = (p0[2] + p1[2]) * 0.5
        z_b = (q0[2] + q1[2]) * 0.5
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        seg_len = math.hypot(dx, dy)
        seg_ang = math.atan2(dy, dx)

        # Solid armored parapet wall below sill (Z = 3.08 .. z_s)
        ph = z_s - 3.08
        b.chamfer_box((seg_mid[0], seg_mid[1], 3.08 + ph * 0.5), (seg_len + 0.16, 0.34, ph), cut=0.05,
                      mat="ty_int_frame_dark", bucket="heavy", rot=(0.0, 0.0, seg_ang))
        b.box((seg_mid[0], seg_mid[1], z_s), (seg_len + 0.20, 0.42, 0.14), "ty_hull_gunmetal",
              bucket="mech", rot=(0.0, 0.0, seg_ang))
        b.box((q_mid[0], q_mid[1], z_b + 0.06), (seg_len + 0.20, 0.36, 0.20), "ty_hull_gunmetal",
              bucket="mech", rot=(0.0, 0.0, seg_ang))

        # Single-sheet crystal-clear armored optical bridge glass pane (interiors visible from outside!)
        g_bm = b._bm("raw")
        v0 = g_bm.verts.new(Vector(p0))
        v1 = g_bm.verts.new(Vector(p1))
        v2 = g_bm.verts.new(Vector(q1))
        v3 = g_bm.verts.new(Vector(q0))
        try:
            f = g_bm.faces.new([v0, v1, v2, v3])
            f.material_index = b.slot_idx["ty_canopy_glass"]
        except ValueError:
            pass

    # Heavy canted armored window mullions wrapping the curved nose!
    for idx, (p, q) in enumerate(zip(sill_pts, brow_pts)):
        # Slimmer front mullions so panoramic forward sightline stays wide open!
        w_m = 0.16 if 4 <= idx <= 7 else 0.22
        b.beam((p[0], p[1], p[2] - 0.05), (q[0], q[1], q[2] + 0.08), w_m, 0.26, "ty_int_frame_dark", bucket="heavy")
        b.beam((p[0], p[1], p[2] - 0.02), (q[0], q[1], q[2] + 0.04), w_m * 0.45, 0.30, "ty_titanium_bare", bucket="mech")

    # Bridge interior deck floor slab (Z = 3.04 .. 3.16) & curved interior vaulted ceiling ribs!
    b.chamfer_box((20.4, 0.0, 3.08), (11.6, 8.6, 0.18), cut=0.80, mat="ty_floor_deck_tile", bucket="heavy")
    for rx, rw in ((16.6, 8.0), (19.0, 8.4), (21.4, 7.6), (23.6, 5.8)):
        b.box((rx, 0.0, 5.96), (0.26, rw, 0.16), "ty_int_frame_dark", bucket="mech")
        b.box((rx + 0.18, 0.0, 5.92), (0.07, rw * 0.72, 0.04), "ty_emi_warm", bucket="raw")

    # ==================================================================
    # 5. DISTINCTLY SMALLER, TUCKED-IN INDUSTRIAL UNDERBELLY KEEL
    #    (X = -18.2 .. +13.6 m, Width ~10.6 m vs 21.6 m upper hull -> 2:1 OVERHANG!)
    #    Features curved upward lower chin prow, exposed structural ribs, twin chin
    #    casemate cannons & recessed ventral landing-skid sponsons!
    # ==================================================================
    # 5A. Hollow Underbelly Lower Hull Box Flanks (strictly outside |Y| >= 5.25 m -> Lower Deck 100% OPEN!)
    for side in (-1.0, 1.0):
        # Main tucked underbelly armored flank wall (X = -16.8 .. +9.2, Z = -1.45 .. +2.55)
        u_flank = [
            (-16.8, 4.30, 4.95, 4.65, -0.35, 0.65, 2.55),
            (-13.8, 4.85, 5.55, 5.35, -1.35, 0.45, 2.55),
            (-6.0,  5.18, 5.68, 5.48, -1.55, 0.45, 2.55),
            (+3.0,  5.18, 5.65, 5.45, -1.55, 0.45, 2.55),
            (+8.5,  3.85, 5.25, 5.00, -1.35, 0.55, 2.55),
        ]
        uf_secs = []
        for x, y_in, y_out, y_top, zb, zm, zt in u_flank:
            pts = [
                (x, side * y_in,  zb),
                (x, side * y_out, zm),
                (x, side * y_top, zt),
                (x, side * y_in,  zt),
            ]
            uf_secs.append(pts if side > 0 else list(reversed(pts)))
        b.loft_sections(uf_secs, mat="ty_hull_gunmetal", bucket="heavy")

        # Recessed exposed external vertical bulkhead frame ribs + armored longitudinal utility conduits on underbelly!
        for rx in (-12.5, -9.8, -7.1, -4.4, -1.7, +1.0, +3.7, +6.4):
            b.chamfer_box((rx, side * 5.62, 0.65), (0.34, 0.32, 3.35), cut=0.06, mat="ty_int_frame_dark", bucket="mech")
        b.tube((-12.5, side * 5.66, 1.95), (+7.5, side * 5.45, 1.95), 0.14, "ty_hull_slate", segs=12)
        b.tube((-12.5, side * 5.68, 1.55), (+7.5, side * 5.48, 1.55), 0.08, "ty_titanium_bare", segs=10)
        b.tube((-12.5, side * 5.66, 1.22), (+7.5, side * 5.46, 1.22), 0.065, "ty_pipe_power_amber", segs=10)

        # Exposed mechanical overhang diagonal structural bracing trusses tucked right UNDER the wide curved upper hull!
        for tx in (-11.0, -6.5, -2.0, +2.5):
            b.beam((tx, side * 5.50, 1.20), (tx, side * 8.65, 2.48), 0.28, 0.24, "ty_int_frame_dark", bucket="mech")
            b.beam((tx + 0.55, side * 5.50, 2.38), (tx + 0.55, side * 8.10, 2.52), 0.18, 0.18, "ty_titanium_bare", bucket="fine")

        # SCULPTED LOW-SLUNG RECESSED VENTRAL LANDING-SKID SPONSONS (direct AAA evolution of original Halcyon!)
        # Hugs the tucked aft underbelly (X = -14.2 .. -2.8, Y = ±5.4 .. ±8.2, Z = -1.50 .. -0.05 m)
        spon_secs = [
            [(-14.2, side * 5.2, -1.25), (-14.2, side * 7.6, -1.20), (-14.2, side * 7.2, -0.25), (-14.2, side * 5.2, -0.15)],
            [(-12.2, side * 5.3, -1.48), (-12.2, side * 8.3, -1.36), (-12.2, side * 7.9, -0.18), (-12.2, side * 5.3, -0.04)],
            [(-4.5,  side * 5.3, -1.48), (-4.5,  side * 8.3, -1.36), (-4.5,  side * 7.9, -0.18), (-4.5,  side * 5.3, -0.04)],
            [(-2.2,  side * 5.2, -1.25), (-2.2,  side * 7.2, -1.18), (-2.2,  side * 6.8, -0.30), (-2.2,  side * 5.2, -0.18)],
        ]
        if side < 0:
            spon_secs = [list(reversed(s)) for s in spon_secs]
        b.loft_sections(spon_secs, mat="ty_hull_slate", bucket="heavy")
        # Layered matte bone-chalk sponson top armor cap + compact recessed armored running light bezel & strut wells!
        b.chamfer_box((-8.3, side * 6.85, -0.08), (8.6, 2.15, 0.18), cut=0.18, mat="ty_hull_ceramic_white", bucket="plate")
        b.chamfer_box((-8.3, side * 8.20, -0.78), (0.95, 0.18, 0.26), cut=0.05, mat="ty_int_frame_dark", bucket="mech")
        b.box((-8.3, side * 8.29, -0.78), (0.64, 0.04, 0.11), "ty_emi_red" if side > 0 else "ty_emi_green", bucket="raw")
        for gx in (-11.6, -4.8):
            b.chamfer_box((gx, side * 7.10, -1.28), (2.4, 1.85, 0.56), cut=0.14, mat="ty_armor_carbon", bucket="heavy")

    # 5B. SOLID VENTRAL BELLY KEEL FLOOR (Z = -1.62 .. -0.16, strictly below Lower Deck floor Z = 0.0!)
    belly_floor = [
        [(-16.8, -3.8, -0.35), (-16.8, +3.8, -0.35), (-16.8, +4.4, -0.16), (-16.8, -4.4, -0.16)],
        [(-13.6, -4.4, -1.48), (-13.6, +4.4, -1.48), (-13.6, +5.4, -0.16), (-13.6, -5.4, -0.16)],
        [(-5.0,  -4.6, -1.62), (-5.0,  +4.6, -1.62), (-5.0,  +5.5, -0.16), (-5.0,  -5.5, -0.16)],
        [(+5.5,  -4.5, -1.60), (+5.5,  +4.5, -1.60), (+5.5,  +5.4, -0.16), (+5.5,  -5.4, -0.16)],
        [(+8.8,  -3.9, -1.35), (+8.8,  +3.9, -1.35), (+8.8,  +4.9, -0.16), (+8.8,  -4.9, -0.16)],
    ]
    b.loft_sections(belly_floor, mat="ty_hull_gunmetal", bucket="heavy")
    # Heavy ribbed ventral keel armor spine & ventral turret barbette collar (X = +2.8, Z = -1.62 m)
    for kx in (-10.0, -4.0, +2.0, +6.5):
        b.chamfer_box((kx, 0.0, -1.62), (3.2, 5.8, 0.22), cut=0.20, mat="ty_hull_slate", bucket="plate")
    b.ring((2.8, 0.0, -1.64), 1.95, 1.28, 0.34, "ty_int_frame_dark", segs=8, bucket="heavy")
    # Forward landing gear wells tucked into lower chin keel (X = +7.8, Y = ±2.8)
    for side in (-1.0, 1.0):
        b.chamfer_box((7.8, side * 2.85, -1.20), (2.5, 1.75, 0.62), cut=0.14, mat="ty_armor_carbon", bucket="heavy")

    # 5C. ICONIC SWEEPING CURVED UPWARD LOWER CHIN PROW + TWIN FLANKING CASEMATE CANNON PODS!
    # Strictly ahead of lower crew bulkhead (X = +8.6 .. +13.8 m), curving boldly UP into the neck underside!
    chin_curve = [
        [(8.6,  -3.95, -1.36), (8.6,  +3.95, -1.36), (8.6,  +4.95, +0.55), (8.6,  +4.80, +2.55), (8.6,  -4.80, +2.55), (8.6,  -4.95, +0.55)],
        [(10.6, -3.55, -0.92), (10.6, +3.55, -0.92), (10.6, +4.45, +0.75), (10.6, +4.25, +2.58), (10.6, -4.25, +2.58), (10.6, -4.45, +0.75)],
        [(12.2, -2.85, -0.10), (12.2, +2.85, -0.10), (12.2, +3.65, +1.05), (12.2, +3.60, +2.62), (12.2, -3.60, +2.62), (12.2, -3.65, +1.05)],
        [(13.3, -2.05, +0.98), (13.3, +2.05, +0.98), (13.3, +2.90, +1.68), (13.3, +3.05, +2.64), (13.3, -3.05, +2.64), (13.3, -2.90, +1.68)],
        [(13.9, -1.35, +2.10), (13.9, +1.35, +2.10), (13.9, +2.45, +2.45), (13.9, +2.65, +2.65), (13.9, -2.65, +2.65), (13.9, -2.45, +2.45)],
    ]
    b.loft_sections(chin_curve, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

    # Mature weathered military sage-olive cheek fairing plates curving around the undercut chin step + TWIN CASEMATE CANNON PODS!
    for side in (-1.0, 1.0):
        # Weathered military olive cheek armor band hugging the curved chin step (ZERO toy orange!)
        olive_cheek = [
            [(8.7,  side * 4.55, -0.65), (8.7,  side * 5.10, +0.65), (8.7,  side * 4.95, +2.15), (8.7,  side * 4.45, +2.15)],
            [(10.8, side * 4.10, -0.25), (10.8, side * 4.62, +0.80), (10.8, side * 4.42, +2.15), (10.8, side * 3.95, +2.15)],
            [(12.5, side * 3.30, +0.55), (12.5, side * 3.78, +1.25), (12.5, side * 3.68, +2.20), (12.5, side * 3.22, +2.20)],
        ]
        if side < 0:
            olive_cheek = [list(reversed(s)) for s in olive_cheek]
        b.loft_sections(olive_cheek, mat="ty_hull_accent_amber", bucket="plate")

        # SCULPTED FLANKING CASEMATE CANNON NACELLE BLISTER tucked into the iconic undercut step!
        b.push_tr((11.6, side * 4.55, 0.85), (0.0, 0.0, side * -0.06))
        # Tapered cylindrical-chamfered armored gun housing pod
        b.cylinder((-0.6, 0.0, 0.0), 0.92, 3.6, "ty_hull_slate", segs=12, bucket="heavy",
                   rot=(0.0, math.pi * 0.5, 0.0), r_top=0.72)
        b.cylinder((-2.5, 0.0, 0.0), 0.72, 1.2, "ty_hull_gunmetal", segs=12, bucket="heavy",
                   rot=(0.0, math.pi * 0.5, 0.0), r_top=0.35)
        b.ring((+1.22, 0.0, 0.0), 0.74, 0.52, 0.28, "ty_titanium_bare", segs=16, bucket="mech",
               rot=(0.0, math.pi * 0.5, 0.0))
        b.chamfer_box((-0.5, side * 0.45, 0.65), (3.2, 0.68, 0.42), cut=0.10, mat="ty_hull_ceramic_white", bucket="plate")
        b.pop_xform()

    # ==================================================================
    # 6. BROAD OVERHANGING CURVED STERN QUAD-ENGINE COWLING BLOCK
    #    (X = -18.0 .. -26.5 m, Z = +2.1 .. +6.8 m — overhangs the open cargo ramp!)
    # ==================================================================
    # Solid broad curved stern transom deck bridging all 4 engine nacelles (strictly above Z = +2.35 m -> cargo ramp 100% OPEN below!)
    transom_secs = [
        [(-18.8, -9.8, 2.50), (-18.8, +9.8, 2.50), (-18.8, +10.2, 4.40), (-18.8, +8.4, 6.25), (-18.8, 0.0, 6.95), (-18.8, -8.4, 6.25), (-18.8, -10.2, 4.40)],
        [(-21.8, -9.4, 2.55), (-21.8, +9.4, 2.55), (-21.8, +9.8,  4.25), (-21.8, +8.0, 5.95), (-21.8, 0.0, 6.45), (-21.8, -8.0, 5.95), (-21.8, -9.8,  4.25)],
        [(-24.2, -7.8, 2.68), (-24.2, +7.8, 2.68), (-24.2, +8.2,  4.10), (-24.2, +6.6, 5.55), (-24.2, 0.0, 5.90), (-24.2, -6.6, 5.55), (-24.2, -8.2,  4.10)],
    ]
    b.loft_sections(transom_secs, mat="ty_hull_gunmetal", bucket="heavy")

    # Sculpted Curved Twin-Pair Engine Cowling Hoods + Scorched Carbon Exhaust Shroud Collars!
    for side in (-1.0, 1.0):
        # Outboard arched engine pod cowling hood (hugging outer thruster at X=-22.2, Y=±8.45, Z=+2.65)
        out_hood = [
            [(-17.8, side * 6.5, 5.10), (-17.8, side * 10.6, 4.45), (-17.8, side * 10.2, 5.85), (-17.8, side * 6.8, 6.28)],
            [(-22.2, side * 6.4, 5.05), (-22.2, side * 10.7, 4.40), (-22.2, side * 10.2, 5.65), (-22.2, side * 6.7, 6.10)],
            [(-25.4, side * 6.8, 4.85), (-25.4, side * 10.2, 4.35), (-25.4, side * 9.8,  5.35), (-25.4, side * 7.0, 5.72)],
        ]
        if side < 0:
            out_hood = [list(reversed(s)) for s in out_hood]
        b.loft_sections(out_hood, mat="ty_hull_slate", bucket="heavy")
        b.chamfer_box((-21.6, side * 8.45, 5.92), (5.8, 2.65, 0.24), cut=0.24, mat="ty_hull_ceramic_white", bucket="plate",
                      rot=(side * math.radians(-9.0), math.radians(-5.0), 0.0))

        # Inboard arched engine dorsal hood (hugging inner thruster at X=-24.0, Y=±3.85, Z=+3.20)
        in_hood = [
            [(-20.6, side * 2.1, 5.75), (-20.6, side * 5.6, 5.55), (-20.6, side * 5.2, 6.32), (-20.6, side * 2.4, 6.48)],
            [(-25.6, side * 2.2, 5.45), (-25.6, side * 5.5, 5.30), (-25.6, side * 5.1, 5.95), (-25.6, side * 2.5, 6.08)],
        ]
        if side < 0:
            in_hood = [list(reversed(s)) for s in in_hood]
        b.loft_sections(in_hood, mat="ty_hull_gunmetal", bucket="heavy")
        b.chamfer_box((-23.2, side * 3.85, 6.18), (4.2, 2.25, 0.20), cut=0.20, mat="ty_hull_ceramic_white", bucket="plate",
                      rot=(0.0, math.radians(-5.5), 0.0))

        # Subtle curved outboard ventral engine keel strake (no goofy jet wings!)
        b.chamfer_box((-21.8, side * 8.45, 1.98), (5.2, 2.20, 0.34), cut=0.16, mat="ty_armor_carbon", bucket="heavy")

    # ==================================================================
    # 7. INTERNAL ARCHITECTURAL ENCLOSURE LINERS & WIDE STERN CARGO RAMP
    #    (Drops cleanly from X=-16.5, Z=0.0 down to tarmac X=-22.5, Z=-2.85 m!)
    # ==================================================================
    # 2-Story Engine Room Architectural Ceiling Vault & Mezzanine Catwalk Decks (X = -10.5 .. -0.5)
    b.box((-5.5, 0.0, 6.06), (10.4, 10.8, 0.16), "ty_int_frame_dark", bucket="heavy")
    for rx in (-9.5, -7.5, -5.5, -3.5, -1.5):
        b.box((rx, 0.0, 5.92), (0.34, 10.4, 0.26), "ty_hull_gunmetal", bucket="heavy")
        b.box((rx, 0.0, 5.78), (0.14, 7.6, 0.05), "ty_emi_warm", bucket="raw")
    # Mezzanine side walkway slabs (Z = 3.08 .. 3.22) & forward cross-bridge catwalk (X = -1.35)
    for side in (-1.0, 1.0):
        b.box((-5.5, side * 4.20, 3.12), (10.0, 2.30, 0.16), "ty_floor_deck_tile", bucket="heavy")
        b.box((-5.5, side * 3.06, 3.14), (10.0, 0.14, 0.18), "ty_hull_slate", bucket="mech")
    b.box((-1.35, 0.0, 3.12), (2.05, 6.20, 0.16), "ty_floor_deck_tile", bucket="heavy")
    b.box((-2.34, 0.0, 3.14), (0.14, 6.10, 0.18), "ty_hull_slate", bucket="mech")

    # Wide Stern Hydraulic Boarding & Cargo Ramp (hinge X=-16.5, Z=0.0 -> ground tarmac X=-22.5, Z=-2.85!)
    ramp_dx = 6.05
    ramp_dz = 2.85
    ramp_len = math.hypot(ramp_dx, ramp_dz)
    ramp_ang = math.atan2(-ramp_dz, ramp_dx)
    b.push_tr((-16.5 - ramp_dx * 0.5, 0.0, -ramp_dz * 0.5), (0.0, ramp_ang, 0.0))
    b.chamfer_box((0.0, 0.0, -0.12), (ramp_len, 4.40, 0.24), cut=0.06, mat="ty_hull_gunmetal", bucket="heavy")
    for rx in (-2.2, -0.75, 0.75, 2.2):
        b.box((rx, 0.0, 0.01), (1.28, 3.80, 0.03), "ty_floor_deck_tile", bucket="plate")
    for side in (-1.0, 1.0):
        b.box((0.0, side * 2.08, 0.08), (ramp_len, 0.24, 0.20), "ty_int_frame_dark", bucket="mech")
        b.box((0.0, side * 1.92, 0.02), (ramp_len - 0.3, 0.14, 0.03), "ty_hazard_yellow", bucket="fine")
        b.box((0.0, side * 1.96, 0.16), (ramp_len - 0.6, 0.05, 0.05), "ty_emi_warm", bucket="raw")
    b.pop_xform()
    # Twin heavy hydraulic pistons lowering the stern cargo ramp
    for side in (-1.0, 1.0):
        b.hydraulic_piston((-16.4, side * 2.25, 2.35), (-20.4, side * 2.15, -1.45), barrel_r=0.14, barrel_frac=0.55)

    # Stern cargo bay roof & side portal framing (tucked cleanly underneath overhanging stern engines!)
    b.chamfer_box((-17.8, 0.0, 2.95), (3.4, 5.8, 0.55), cut=0.16, mat="ty_hull_gunmetal", bucket="heavy")
    for side in (-1.0, 1.0):
        b.chamfer_box((-17.6, side * 2.95, 1.35), (3.2, 0.62, 3.05), cut=0.14, mat="ty_int_frame_dark", bucket="heavy")

    return b.finish(mats)


def _build_halcyon_interior_bulkheads(mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Clean hollow-framed interior compartment partitions & bridge aft bulkhead (ZERO doorway blocking!)."""
    b = ShipKitBuilder("halcyon_v5_interior_shell", slots=TY_SLOTS)

    def _partition_with_door(x: float, half_w: float, z0: float, z1: float, door_hw: float = 1.15, door_h: float = 2.45):
        thick = 0.28
        flank_w = max(0.2, half_w - door_hw)
        for side in (-1.0, 1.0):
            b.box((x, side * (door_hw + flank_w * 0.5), (z0 + z1) * 0.5),
                  (thick, flank_w, z1 - z0), "ty_int_frame_dark", bucket="heavy")
            b.box((x + 0.15, side * (door_hw + flank_w * 0.5), (z0 + z1) * 0.5),
                  (0.06, flank_w - 0.16, (z1 - z0) - 0.24), "ty_int_wall_mid", bucket="plate")
            b.box((x - 0.15, side * (door_hw + flank_w * 0.5), (z0 + z1) * 0.5),
                  (0.06, flank_w - 0.16, (z1 - z0) - 0.24), "ty_int_wall_mid", bucket="plate")
        if z1 > z0 + door_h + 0.05:
            lh = z1 - (z0 + door_h)
            b.box((x, 0.0, z0 + door_h + lh * 0.5), (thick, door_hw * 2.04, lh), "ty_int_frame_dark", bucket="heavy")

    # Engine Room Aft Partition (X = -10.55: opens to Rear Cargo Hold on Lower Deck; closed upper wall above)
    _partition_with_door(-10.55, 5.25, 0.0, 6.06, door_hw=1.25, door_h=2.50)
    # Engine Room Fore Partition (X = -0.45: doors on BOTH Lower Deck Z=0 AND Upper Deck Z=3.15!)
    _partition_with_door(-0.45, 5.25, 0.0, 3.08, door_hw=1.18, door_h=2.48)
    _partition_with_door(-0.45, 5.25, 3.14, 6.06, door_hw=1.18, door_h=2.48)
    # Bridge Aft Bulkhead (X = +14.95: opens from Armored Neck Spine straight onto the Overhanging Bridge!)
    _partition_with_door(14.95, 4.25, 3.12, 6.08, door_hw=1.18, door_h=2.48)
    # Forward Lower Deck Crew Quarters End Cap (X = +8.45)
    b.box((8.45, 0.0, 1.45), (0.30, 7.2, 2.95), "ty_int_frame_dark", bucket="heavy")

    # Engine Room Outer Side Enclosure Backing Walls (Y = ±5.28, Z = 0..6.08) + Vertical Conduit Risers!
    for side in (-1.0, 1.0):
        b.box((-5.5, side * 5.30, 3.04), (10.3, 0.22, 6.12), "ty_int_frame_dark", bucket="heavy")
        for rx in (-8.6, -5.5, -2.4):
            b.tube((rx, side * 5.08, 0.15), (rx, side * 5.08, 5.88), 0.075, "ty_pipe_power_amber", segs=14)
            b.tube((rx + 0.26, side * 5.08, 0.15), (rx + 0.26, side * 5.08, 5.88), 0.068, "ty_pipe_coolant_cyan", segs=14)
            b.box((rx + 0.13, side * 5.00, 3.16), (0.62, 0.24, 0.24), "ty_hull_gunmetal", bucket="mech")

    # Rear Cargo Hold Outer Side Enclosure Walls & Ceiling (X = -16.5 .. -10.55, Y = ±4.25, Z = 0..2.98)
    b.box((-13.55, 0.0, 2.98), (6.1, 8.8, 0.18), "ty_int_frame_dark", bucket="heavy")
    for side in (-1.0, 1.0):
        b.box((-13.55, side * 4.30, 1.48), (6.1, 0.22, 3.00), "ty_int_frame_dark", bucket="heavy")

    # Bridge Command Dais Step + Subtle Tactical Deck Perimeter Guide Ring
    b.chamfer_box((19.6, 0.0, 3.21), (3.4, 3.4, 0.08), cut=0.55, mat="ty_hull_gunmetal", bucket="mech")
    b.ring((19.6, 0.0, 3.255), 1.62, 1.54, 0.02, "ty_emi_cyan", segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8))

    return b.finish(mats)


# ---------------------------------------------------------------------------
# Assemble Complete Halcyon V5.5 Ship (Sculpted Curved Hull + Instanced Kit!)
# ---------------------------------------------------------------------------
def build_halcyon_v5_scene(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material] | None = None,
    kit_cache: dict[str, bpy.types.Mesh] | None = None,
    export_glb: bool = True,
) -> tuple[list[bpy.types.Object], dict[str, Any]]:
    """Assembles the complete Halcyon V5.5 Corvette inside `scene`, optionally exporting GLB + report."""
    if mats is None:
        mats = build_tessel_yards_materials(livery="standard", wear=0.14)
    mats = build_halcyon_registry_material(mats)
    if kit_cache is None:
        kit_cache = {}

    objs: list[bpy.types.Object] = []

    # 1. Bespoke Sculpted Curved-Upper / Tucked-Underbelly Hull & Interior Partition Shell
    hull_obj = _build_halcyon_exterior_hull(mats)
    objs.append(hull_obj)
    int_shell_obj = _build_halcyon_interior_bulkheads(mats)
    objs.append(int_shell_obj)

    def place(pid: str, pos, rot_deg=(0.0, 0.0, 0.0), scale=1.0, name=None):
        return _spawn_kit(scene, kit_cache, mats, pid, pos, rot_deg, scale, name=name, out_list=objs)

    # ==================================================================
    # 2. EXTERIOR HARDWARE FROM TESSEL YARDS 40-PART KIT
    # ==================================================================
    for side, tag in ((+1.0, "port"), (-1.0, "stbd")):
        # QUAD-BANK VECTORING MAIN ENGINE NACELLES mounted HIGH on the overhanging curved stern!
        place("ty_ext_main_thruster_pod", (-23.8, side * 3.85, 3.18), (0, 0, 0), scale=2.30, name=f"halcyon_eng_in_{tag}")
        place("ty_ext_main_thruster_pod", (-22.2, side * 8.45, 2.65), (0, 0, 0), scale=2.45, name=f"halcyon_eng_out_{tag}")

        # Supersonic Curved-Shoulder Intake Cowls feeding outboard engine pods
        place("ty_ext_intake_scoop_cowl", (-12.5, side * 8.65, 5.95), (side * -22.0, 0, 0), scale=1.85, name=f"halcyon_intake_{tag}")

        # Recessed Aft Dorsal Thermal Radiator Louver Banks
        place("ty_ext_radiator_fin_bank", (-14.8, side * 4.35, 7.36), (side * 10.0, -5.5, 0), scale=1.35, name=f"halcyon_rad_fwd_{tag}")
        place("ty_ext_radiator_fin_bank", (-18.2, side * 4.35, 7.04), (side * 10.0, -5.5, 0), scale=1.35, name=f"halcyon_rad_aft_{tag}")

        # Lateral Ship-to-Ship Airlock Docking Collars tucked cleanly into the underbelly flank!
        place("ty_ext_airlock_docking_collar", (-1.8, side * 5.58, 0.85), (-90.0 if side > 0 else 90.0, 0, 0),
              scale=1.05, name=f"halcyon_dock_{tag}")

        # ICONIC TWIN FLANKING CHIN CASEMATE HEAVY AUTOCANNONS tucked under cantilevered bridge neck!
        place("ty_ext_gimbal_autocannon", (14.4, side * 4.48, 0.44), (0, 0, 0), scale=1.62, name=f"halcyon_chin_gun_{tag}")

        # Flush RCS Maneuvering Thruster Quads on bridge cheeks & stern outrigger pods
        place("ty_ext_rcs_thruster_quad", (22.6, side * 3.85, 2.75), (side * -68.0, 0.0, 0), scale=1.25, name=f"halcyon_rcs_fwd_{tag}")
        place("ty_ext_rcs_thruster_quad", (-18.5, side * 9.85, 4.90), (side * -24.0, 0.0, 0), scale=1.35, name=f"halcyon_rcs_aft_{tag}")

        # Aft Dorsal Strobe/Antenna Blade Fairings flanking radiator deck
        place("ty_ext_nav_strobe_and_antenna", (-19.2, side * 6.85, 6.25), (side * -14.0, 0, 0), scale=1.25, name=f"halcyon_aft_ant_{tag}")

    # Super-Firing Dorsal Defense Turret on Arched Spine + Ventral Belly Turret!
    place("ty_ext_dorsal_turret_housing", (-2.2, 0.0, 8.48), (0, 0, 0), scale=1.95, name="halcyon_turret_dorsal")
    place("ty_ext_dorsal_turret_housing", (2.8,  0.0, -1.66), (180, 0, 0), scale=1.58, name="halcyon_turret_ventral")

    # Slung Under-Chin Optical Sensor Turret Pod beneath the Cantilevered Overhanging Bridge Prow!
    place("ty_ext_sensor_nose_array", (22.8, 0.0, 2.08), (180, 0, 0), scale=1.42, name="halcyon_bridge_chin_sensor")

    # 6 HEAVY ARTICULATING LANDING GEAR STRUTS (ALL 6 SOLES PLANTED FLUSH ON TARMAC Z = -2.85 m!)
    # 4 aft struts nested under the sculpted low-slung ventral landing-skid sponsons + 2 forward chin struts!
    for tag, gx, gy, sc in (
        ("aft_port_1", -11.6, +7.10, 1.45),
        ("aft_stbd_1", -11.6, -7.10, 1.45),
        ("aft_port_2",  -4.8, +7.10, 1.45),
        ("aft_stbd_2",  -4.8, -7.10, 1.45),
        ("fwd_port",    +7.8, +2.85, 1.40),
        ("fwd_stbd",    +7.8, -2.85, 1.40),
    ):
        place("ty_ext_landing_gear_strut", (gx, gy, -2.85), (0, 0, 90), scale=sc, name=f"halcyon_gear_{tag}")

    # ==================================================================
    # 3. LOWER DECK WALKABLE INTERIOR (Z = 0.00 m) — 100% TESSEL YARDS KIT!
    # ==================================================================
    # 3A. Rear Cargo & Rover Hold (X = -16.5 .. -10.6)
    place("ty_int_airlock_ramp_bay_4m", (-15.9, 0.0, 0.0), (0, 0, 180), scale=1.12, name="halcyon_stern_airlock_bay")
    for cx in (-14.4, -12.4):
        for cy in (-2.0, 0.0, 2.0):
            place("ty_sys_cargo_mag_grid_2m", (cx, cy, 0.0), (0, 0, 0), scale=1.0, name=f"halcyon_cargo_grid_{cx}_{cy}")
    for wx in (-14.6, -12.6):
        place("ty_int_wall_ribbed_2m", (wx,  3.95, 0.0), (0, 0, 0))
        place("ty_int_wall_ribbed_2m", (wx, -3.95, 0.0), (0, 0, 180))
    place("ty_int_bulkhead_door_frame_2m", (-10.55, 0.0, 0.0), (0, 0, 0), name="halcyon_door_cargo_eng")

    # 3B. HERO 2-STORY ENGINE ROOM & PHYSICALIZED ENGINEERING HALL (X = -10.5 .. -0.5, Z = 0.0..6.05)
    for ex in (-9.5, -7.5, -5.5, -3.5, -1.5):
        place("ty_int_floor_grate_conduit_2m", (ex, 0.0, 0.0))
        place("ty_int_floor_corridor_solid_2m", (ex, +2.40, 0.0))
        place("ty_int_floor_corridor_solid_2m", (ex, -2.40, 0.0))
        place("ty_int_floor_corridor_solid_2m", (ex, +4.30, 0.0))
        place("ty_int_floor_corridor_solid_2m", (ex, -4.30, 0.0))

    # TWIN HERO ENGINE ROOM MANIFOLD CORES + SPINNING JUMP DRIVE CORE!
    place("ty_sys_engine_room_manifold", (-7.3, +3.70, 0.0), (0, 0, 0), scale=1.12, name="halcyon_eng_manifold_port")
    place("ty_sys_engine_room_manifold", (-7.3, -3.70, 0.0), (0, 0, 180), scale=1.12, name="halcyon_eng_manifold_stbd")
    place("ty_sys_jump_drive_core", (-9.1, 0.0, 0.0), (0, 0, 90), scale=1.35, name="halcyon_jump_drive_core")

    # Aft Engine Bulkhead Architectural Dressing
    for ay in (-3.2, +3.2):
        place("ty_int_wall_ribbed_2m", (-10.32, ay, 0.0),  (0, 0, 90), scale=(1.15, 1.0, 1.15))
        place("ty_int_wall_ribbed_2m", (-10.32, ay, 3.20), (0, 0, 90), scale=(1.15, 1.0, 1.05))
    place("ty_sys_conduit_power_run_2m",   (-10.35, -1.6, 3.85), (0, 0, 90), scale=(1.6, 1.1, 1.1))
    place("ty_sys_conduit_coolant_run_2m", (-10.35, +1.6, 3.85), (0, 0, 90), scale=(1.6, 1.1, 1.1))
    place("ty_sys_conduit_power_run_2m",   (-10.35,  0.0, 4.75), (0, 0, 90), scale=(2.8, 1.1, 1.1))
    place("ty_sys_conduit_junction_box",   (-10.32, -2.0, 1.15), (0, 0, 90), name="halcyon_jbox_aft_bulkhead")

    # Full Physicalized ESpaceBay Engineering Wall Alcoves
    place("ty_sys_power_plant_bay",      (-4.65, +4.55, 0.0), (0, 0, 0),   scale=1.08, name="halcyon_bay_power_port")
    place("ty_sys_power_plant_bay",      (-3.20, +4.55, 0.0), (0, 0, 0),   scale=1.08, name="halcyon_bay_power_aux")
    place("ty_sys_cooler_unit_bay",      (-1.75, +4.55, 0.0), (0, 0, 0),   scale=1.08, name="halcyon_bay_cooler_port")
    place("ty_sys_shield_generator_bay", (-4.65, -4.55, 0.0), (0, 0, 180), scale=1.08, name="halcyon_bay_shield")
    place("ty_sys_capacitor_bank_bay",   (-3.20, -4.55, 0.0), (0, 0, 180), scale=1.08, name="halcyon_bay_capacitor")
    place("ty_sys_life_support_unit",    (-1.75, -4.55, 0.0), (0, 0, 180), scale=1.08, name="halcyon_bay_life_support")

    # Continuous Wall Power & Coolant Conduit Runs + Open Interactive Relay Junction Boxes
    for cx in (-8.6, -6.6, -4.6, -2.6):
        place("ty_sys_conduit_power_run_2m",   (cx, +5.05, 2.38), (0, 0, 0))
        place("ty_sys_conduit_coolant_run_2m", (cx, +5.05, 2.74), (0, 0, 0))
        place("ty_sys_conduit_power_run_2m",   (cx, -5.05, 2.38), (0, 0, 180))
        place("ty_sys_conduit_coolant_run_2m", (cx, -5.05, 2.74), (0, 0, 180))
    place("ty_sys_conduit_junction_box", (-5.65, +5.00, 1.08), (0, 0, 0),   name="halcyon_jbox_eng_port")
    place("ty_sys_conduit_junction_box", (-5.65, -5.00, 1.08), (0, 0, 180), name="halcyon_jbox_eng_stbd")

    # Multi-Deck Staircase climbing from Lower Engine Room floor (Z=0.0) cleanly flush to Upper Mezzanine (Z=3.20)!
    place("ty_int_stairs_deck_flight_3m", (-3.85, +2.05, 0.0), (0, 0, 0), scale=(1.0, 1.0, 3.20 / 2.60), name="halcyon_eng_stairs")
    place("ty_int_bulkhead_door_frame_2m", (-0.45, 0.0, 0.0), (0, 0, 0), name="halcyon_door_eng_crew")

    # 3C. Forward Lower Spine & 6-Berth Crew Quarters (X = -0.2 .. +8.2, Z = 0.0 m)
    for qx in (0.8, 2.8, 4.8, 6.8):
        place("ty_int_floor_grate_conduit_2m", (qx, 0.0, 0.0))
        place("ty_int_ceiling_rib_duct_2m",    (qx, 0.0, 0.0))
    for bx in (1.2, 3.8, 6.4):
        place("ty_int_bunk_module_2m", (bx, +1.85, 0.0), (0, 0, 0),   name=f"halcyon_bunk_port_{bx}")
        place("ty_int_bunk_module_2m", (bx, -1.85, 0.0), (0, 0, 180), name=f"halcyon_bunk_stbd_{bx}")
    place("ty_sys_conduit_junction_box", (7.4, +1.25, 1.05), (0, 0, 0), name="halcyon_jbox_crew")

    # ==================================================================
    # 4. UPPER DECK WALKABLE INTERIOR (Z = +3.20 m) — MEZZANINE + NECK + OVERHANGING BRIDGE!
    # ==================================================================
    # 4A. Elevated Engineering Mezzanine Catwalk Overlooking 2-Story Engine Core
    for mx in (-9.2, -7.2, -5.2, -3.2):
        place("ty_int_railing_safety_2m", (mx, +3.12, 3.20), (0, 0, 0))
        place("ty_int_railing_safety_2m", (mx, -3.12, 3.20), (0, 0, 180))
        place("ty_int_wall_ribbed_2m",    (mx, +4.95, 3.20), (0, 0, 0))
        place("ty_int_wall_ribbed_2m",    (mx, -4.95, 3.20), (0, 0, 180))
        place("ty_sys_conduit_power_run_2m",   (mx, +4.85, 5.22), (0, 0, 0))
        place("ty_sys_conduit_coolant_run_2m", (mx, -4.85, 5.22), (0, 0, 180))
    place("ty_int_railing_safety_2m", (-2.30, -2.05, 3.20), (0, 0, -90))
    place("ty_int_railing_safety_2m", (-2.30,  0.00, 3.20), (0, 0, -90))

    # 4B. Upper Crew Spine & Armored Neck Corridor (X = -0.45 .. +14.95, Z = +3.20 m)
    place("ty_int_bulkhead_door_frame_2m", (-0.45, 0.0, 3.20), (0, 0, 0), name="halcyon_door_mezz_spine")
    for sx in (0.8, 2.8, 4.8, 6.8, 8.8, 10.8, 12.8, 14.0):
        place("ty_int_floor_grate_conduit_2m", (sx, 0.0, 3.20))
        place("ty_int_ceiling_rib_duct_2m",    (sx, 0.0, 3.20))
        use_win = sx in (2.8, 6.8, 10.8)
        place("ty_int_wall_window_2m" if use_win else "ty_int_wall_ribbed_2m", (sx, +1.35, 3.20), (0, 0, 0))
        place("ty_int_wall_window_2m" if use_win else "ty_int_wall_ribbed_2m", (sx, -1.35, 3.20), (0, 0, 180))
    place("ty_sys_avionics_blade_rack",  (8.4, +1.55, 3.20), (0, 0, 0),   name="halcyon_bay_avionics_spine")
    place("ty_sys_conduit_junction_box", (4.2, -1.32, 4.25), (0, 0, 180), name="halcyon_jbox_upper_spine")

    # 4C. ICONIC OVERHANGING PANORAMIC COMMAND BRIDGE (X = +14.95 .. +26.8, Z = +3.20 m)
    place("ty_int_bulkhead_door_frame_2m", (14.95, 0.0, 3.20), (0, 0, 0), name="halcyon_door_bridge")
    for bx in (16.4, 22.4):
        place("ty_int_floor_grate_conduit_2m", (bx, 0.0, 3.20))

    # HERO CENTERPIECE: Glowing Holographic Star-Chart Nav Table!
    place("ty_bridge_holo_nav_table", (19.60, 0.0, 3.26), (0, 0, 0), scale=1.18, name="halcyon_bridge_holo_table")

    # Primary Center-Forward Pilot / Helm Station (unobstructed 210 deg panoramic view out curved nose!)
    place("ty_cockpit_pilot_seat",         (23.55, 0.0, 3.18), (0, 0, -90), scale=1.05, name="halcyon_helm_seat")
    place("ty_cockpit_hotas_and_throttle", (23.78, 0.0, 3.18), (0, 0, -90), scale=1.05, name="halcyon_helm_hotas")
    place("ty_cockpit_mfd_console_wrap",   (24.35, 0.0, 3.18), (0, 0, -90), scale=1.08, name="halcyon_helm_mfd")
    place("ty_cockpit_overhead_breakers",  (23.95, 0.0, 5.15), (0, 0, -90), scale=1.02, name="halcyon_helm_overhead")

    # Port Co-Pilot / Tactical Weapons Station
    place("ty_cockpit_pilot_seat",         (21.95, +2.40, 3.18), (0, 0, -106), scale=1.0, name="halcyon_tact_seat_port")
    place("ty_cockpit_hotas_and_throttle", (22.15, +2.33, 3.18), (0, 0, -106), scale=1.0, name="halcyon_tact_hotas_port")
    place("ty_cockpit_mfd_console_wrap",   (22.72, +2.16, 3.18), (0, 0, -106), scale=1.0, name="halcyon_tact_mfd_port")

    # Starboard Navigator / Engineering Officer Station
    place("ty_cockpit_pilot_seat",         (21.95, -2.40, 3.18), (0, 0, -74), scale=1.0, name="halcyon_nav_seat_stbd")
    place("ty_cockpit_hotas_and_throttle", (22.15, -2.33, 3.18), (0, 0, -74), scale=1.0, name="halcyon_nav_hotas_stbd")
    place("ty_cockpit_mfd_console_wrap",   (22.72, -2.16, 3.18), (0, 0, -74), scale=1.0, name="halcyon_nav_mfd_stbd")

    # Aft Bridge Flanking Avionics Racks, Conduits & Interactive Relay Box
    place("ty_sys_avionics_blade_rack",    (15.48, +2.45, 3.18), (0, 0, 90),  name="halcyon_bridge_avionics_port")
    place("ty_sys_avionics_blade_rack",    (15.48, -2.45, 3.18), (0, 0, 90),  name="halcyon_bridge_avionics_stbd")
    place("ty_sys_conduit_power_run_2m",   (16.6,  +3.95, 5.42), (0, 0, 0))
    place("ty_sys_conduit_coolant_run_2m", (16.6,  -3.95, 5.42), (0, 0, 180))
    place("ty_sys_conduit_junction_box",   (15.40, +3.65, 4.25), (0, 0, 90),  name="halcyon_jbox_bridge")

    # ==================================================================
    # 5. COMPUTE BOUNDS, EXPORT GLB & WRITE GAMEPLAY REPORT JSON
    # ==================================================================
    bpy.context.view_layer.update()
    total_tris = 0
    bmin = [1e9, 1e9, 1e9]
    bmax = [-1e9, -1e9, -1e9]
    all_mat_names: set[str] = set()
    for ob in objs:
        if ob.type == "MESH" and ob.data is not None:
            ob.data.calc_loop_triangles()
            total_tris += len(ob.data.loop_triangles)
            for m in ob.data.materials:
                if m is not None:
                    all_mat_names.add(m.name)
            for c in ob.bound_box:
                wc = ob.matrix_world @ Vector(c)
                for i in range(3):
                    bmin[i] = min(bmin[i], float(wc[i]))
                    bmax[i] = max(bmax[i], float(wc[i]))

    length = round(bmax[0] - bmin[0], 2)
    width = round(bmax[1] - bmin[1], 2)
    height = round(bmax[2] - bmin[2], 2)

    glb_info: dict[str, Any] = {}
    if export_glb:
        os.makedirs(HALCYON_OUT_DIR, exist_ok=True)
        export_objs_glb(objs, HALCYON_GLB_PATH)
        glb_info = inspect_glb_materials(HALCYON_GLB_PATH)

    report = {
        "name": "halcyon_v5",
        "display_name": "Halcyon V5.5",
        "manufacturer": "Tessel Yards",
        "hull_registry": "HALCYON // KF-207",
        "class": "corvette",
        "role": "Heavy Multi-Deck Exploration / Gunship Corvette",
        "triangles": total_tris,
        "object_count": len(objs),
        "kit_parts_used": sorted(kit_cache.keys()),
        "materials": sorted(all_mat_names),
        "glb": os.path.basename(HALCYON_GLB_PATH),
        "glb_verification": glb_info,
        "length": length,
        "width": width,
        "height": height,
        "gear_m": 2.85,
        "bounds": {
            "f": [round(bmin[0], 2), round(bmax[0], 2)],
            "r": [round(bmin[1], 2), round(bmax[1], 2)],
            "u": [round(bmin[2], 2), round(bmax[2], 2)],
        },
        "hull_box": {
            "middle": [round((bmin[0] + bmax[0]) * 0.5, 2), 0.0, round((bmin[2] + bmax[2]) * 0.5, 2)],
            "half": [round(length * 0.5, 2), round(width * 0.5, 2), round(height * 0.5, 2)],
        },
        "decks": {"lower": 0.0, "upper": 3.20},
        "seat": {"f": 23.55, "r": 0.0, "u": 3.18},
        "pilot_eye": {"f": 23.45, "r": 0.0, "u": 4.54},
        "stand_by_seat": {"f": 22.40, "r": 0.0, "u": 3.18},
        "boarding_point": {"f": -22.6, "r": 0.0, "u": -2.85},
        "ramp": {"hinge_f": -16.5, "hinge_r": 0.0, "hinge_u": 0.0, "width": 4.4},
        "rooms": [
            {"name": "cargo", "label": "CARGO & ROVER HOLD", "box": {"f": [-16.5, -10.6], "r": [-4.1, 4.1], "u": [0.0, 2.9]}},
            {"name": "engineering", "label": "2-STORY ENGINE ROOM", "box": {"f": [-10.5, -0.5], "r": [-5.0, 5.0], "u": [0.0, 6.0]}},
            {"name": "quarters", "label": "CREW QUARTERS (6 BERTHS)", "box": {"f": [-0.3, 8.2], "r": [-2.4, 2.4], "u": [0.0, 2.7]}},
            {"name": "mezzanine", "label": "ENGINEERING MEZZANINE", "box": {"f": [-10.3, -0.5], "r": [-4.9, 4.9], "u": [3.2, 6.0]}},
            {"name": "tactical_spine", "label": "TACTICAL & NECK SPINE", "box": {"f": [-0.4, 14.9], "r": [-1.4, 1.4], "u": [3.2, 5.8]}},
            {"name": "bridge", "label": "OVERHANGING PANORAMIC BRIDGE", "box": {"f": [15.0, 26.5], "r": [-4.1, 4.1], "u": [3.18, 6.0]}},
        ],
        "stations": [
            {"name": "pilot", "role": "pilot", "seat": {"f": 23.55, "r": 0.0, "u": 3.18}, "stand": {"f": 22.40, "r": 0.0, "u": 3.18}, "faces": [1.0, 0.0, 0.0]},
            {"name": "tactical_weapons", "role": "gunner", "seat": {"f": 21.95, "r": 2.40, "u": 3.18}, "stand": {"f": 21.10, "r": 1.85, "u": 3.18}, "faces": [0.96, -0.28, 0.0]},
            {"name": "navigator", "role": "navigator", "seat": {"f": 21.95, "r": -2.40, "u": 3.18}, "stand": {"f": 21.10, "r": -1.85, "u": 3.18}, "faces": [0.96, 0.28, 0.0]},
            {"name": "command_holo", "role": "captain", "seat": {"f": 18.20, "r": 0.0, "u": 3.18}, "stand": {"f": 18.20, "r": 0.0, "u": 3.18}, "faces": [1.0, 0.0, 0.0]},
            {"name": "engineer_port", "role": "engineer", "seat": {"f": -7.30, "r": 2.60, "u": 0.0}, "stand": {"f": -7.30, "r": 2.60, "u": 0.0}, "faces": [0.0, 1.0, 0.0]},
            {"name": "engineer_stbd", "role": "engineer", "seat": {"f": -7.30, "r": -2.60, "u": 0.0}, "stand": {"f": -7.30, "r": -2.60, "u": 0.0}, "faces": [0.0, -1.0, 0.0]},
        ],
        "components": [
            {"name": "power_plant", "kind": "power_plant", "point": [-4.65, 4.55, 0.95], "stand": {"f": -4.65, "r": 3.55, "u": 0.0}, "size": [1.24, 0.74, 1.88]},
            {"name": "power_plant_aux", "kind": "power_plant", "point": [-3.20, 4.55, 0.95], "stand": {"f": -3.20, "r": 3.55, "u": 0.0}, "size": [1.24, 0.74, 1.88]},
            {"name": "cooler", "kind": "cooler", "point": [-1.75, 4.55, 0.95], "stand": {"f": -1.75, "r": 3.55, "u": 0.0}, "size": [1.24, 0.72, 1.88]},
            {"name": "shield_generator", "kind": "shield", "point": [-4.65, -4.55, 0.95], "stand": {"f": -4.65, "r": -3.55, "u": 0.0}, "size": [1.24, 0.72, 1.88]},
            {"name": "capacitor", "kind": "capacitor", "point": [-3.20, -4.55, 0.95], "stand": {"f": -3.20, "r": -3.55, "u": 0.0}, "size": [1.24, 0.70, 1.88]},
            {"name": "life_support", "kind": "life_support", "point": [-1.75, -4.55, 0.95], "stand": {"f": -1.75, "r": -3.55, "u": 0.0}, "size": [1.24, 0.70, 1.88]},
            {"name": "engine_port", "kind": "engine", "point": [-7.30, 3.70, 1.25], "stand": {"f": -7.30, "r": 2.40, "u": 0.0}, "size": [3.18, 1.94, 2.80]},
            {"name": "engine_stbd", "kind": "engine", "point": [-7.30, -3.70, 1.25], "stand": {"f": -7.30, "r": -2.40, "u": 0.0}, "size": [3.18, 1.94, 2.80]},
            {"name": "jump_drive", "kind": "jump_drive", "point": [-9.10, 0.0, 1.25], "stand": {"f": -7.80, "r": 0.0, "u": 0.0}, "size": [1.75, 1.56, 2.64]},
            {"name": "avionics", "kind": "avionics", "point": [15.48, 2.45, 4.15], "stand": {"f": 16.40, "r": 2.45, "u": 3.18}, "size": [1.24, 0.73, 1.88]},
            {"name": "fuel_tank", "kind": "fuel_tank", "point": [-9.2, 3.55, 1.10], "stand": {"f": -8.4, "r": 2.45, "u": 0.0}, "size": [1.4, 1.0, 2.0]},
        ],
        "conduits": [
            {"from": "power_plant", "to": "engine_port", "junction": {"point": [-5.65, 5.00, 1.08], "stand": {"f": -5.65, "r": 4.10, "u": 0.0}}},
            {"from": "power_plant", "to": "shield_generator", "junction": {"point": [-5.65, -5.00, 1.08], "stand": {"f": -5.65, "r": -4.10, "u": 0.0}}},
            {"from": "power_plant", "to": "avionics", "junction": {"point": [4.20, -1.32, 4.25], "stand": {"f": 4.20, "r": -0.45, "u": 3.20}}},
            {"from": "power_plant", "to": "life_support", "junction": {"point": [7.40, 1.25, 1.05], "stand": {"f": 7.40, "r": 0.45, "u": 0.0}}},
            {"from": "power_plant_aux", "to": "avionics", "junction": {"point": [15.40, 3.65, 4.25], "stand": {"f": 16.20, "r": 3.30, "u": 3.18}}},
        ],
        "turrets": [
            {"name": "dorsal_spine", "mount": [-2.2, 0.0, 8.48], "up": [0.0, 0.0, 1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "tactical_weapons"},
            {"name": "ventral_belly", "mount": [2.8, 0.0, -1.66], "up": [0.0, 0.0, -1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "navigator"},
        ],
        "guns": [
            {"name": "chin_casemate_port", "point": [16.8, 4.48, 0.88], "direction": [1.0, 0.0, 0.0]},
            {"name": "chin_casemate_stbd", "point": [16.8, -4.48, 0.88], "direction": [1.0, 0.0, 0.0]},
        ],
        "engine_nozzles": [
            {"name": "main_port_inner", "point": [-27.6, 3.85, 4.60], "direction": [-1.0, 0.0, 0.0], "radius": 1.42},
            {"name": "main_stbd_inner", "point": [-27.6, -3.85, 4.60], "direction": [-1.0, 0.0, 0.0], "radius": 1.42},
            {"name": "main_port_outer", "point": [-26.2, 8.45, 4.16], "direction": [-1.0, 0.0, 0.0], "radius": 1.54},
            {"name": "main_stbd_outer", "point": [-26.2, -8.45, 4.16], "direction": [-1.0, 0.0, 0.0], "radius": 1.54},
        ],
    }

    if export_glb:
        with open(HALCYON_REPORT_PATH, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
        print(
            f"[build_halcyon_v5] COMPLETE: {length}m L x {width}m W x {height}m H | "
            f"{total_tris:,d} tris | {glb_info.get('material_count', 0)} mats | "
            f"{glb_info.get('file_bytes', 0) // 1024:,d} KB -> {HALCYON_GLB_PATH}",
            flush=True,
        )

    return objs, report


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    build_halcyon_v5_scene(scene, export_glb=True)


if __name__ == "__main__":
    main()
