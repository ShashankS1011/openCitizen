#!/usr/bin/env python3
"""Bastion V5.5 — Bold Creative Overhanging-Carapace / Deep-Ventral-Keel / Asymmetric-Island Fleet Carrier Builder.

Manufacturer: Tessel Yards Naval Capital Division (BASTION // CVN-01 — serves bastion & citadel classes)
Design Soul: Monumental Architectural Naval Warship (Homeworld Hiigaran x Star Citizen Idris/Kraken x
             Andor Imperial Cruiser x The Expanse Donnager) in Dead-Serious Weathered Naval Metal!
Dimensions: ~156.5 m L x 74.5 m W x 40.5 m H (Through-Deck Hangar, Towering Starboard Conning Island,
            Deep Trussed Ventral Keel, 4-Upper + 2-Keel Stacked Capital Drives, Walkable Reactor Cathedral)

Exports:
  - SourceAssets/generated/ships_v5/bastion_v5/bastion_v5.glb
  - SourceAssets/generated/ships_v5/bastion_v5/bastion_v5_report.json

Zero collision guarantee: ONLY writes inside SourceAssets/generated/ships_v5/bastion_v5/.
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

BASTION_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ships_v5", "bastion_v5")
BASTION_GLB_PATH = os.path.join(BASTION_OUT_DIR, "bastion_v5.glb")
BASTION_REPORT_PATH = os.path.join(BASTION_OUT_DIR, "bastion_v5_report.json")
BASTION_DECAL_PATH = os.path.join(BASTION_OUT_DIR, "bastion_v5_registry_decal.png")


# ---------------------------------------------------------------------------
# Matte Weathered Naval Capital Registry Stencil ("BASTION // CVN-01" — ZERO orange!)
# ---------------------------------------------------------------------------
def build_bastion_registry_material(mats: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Material]:
    os.makedirs(BASTION_OUT_DIR, exist_ok=True)
    w, h = 1024, 256
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    arr[:, :] = (176, 175, 169)
    _stroke_rect(arr, 8, 8, w - 8, h - 8, (42, 46, 50), t=6)
    _fill_rect(arr, 18, 18, 76, h - 18, (80, 90, 74))      # Weathered naval sage-olive band
    _fill_rect(arr, 84, 18, 102, h - 18, (38, 42, 46))
    _draw_text(arr, "BASTION // CVN-01", 122, 50, scale=8, col=(30, 34, 38))
    _fill_rect(arr, 122, 132, w - 34, 138, (80, 90, 74))
    _draw_text(arr, "TESSEL YARDS FLEET CARRIER", 122, 164, scale=4, col=(58, 62, 68))

    rng = np.random.default_rng(1010)
    arr = np.clip(arr.astype(np.float32) + rng.normal(0.0, 7.5, size=(h, w, 1)), 0, 255).astype(np.uint8)
    _save_png_u8(BASTION_DECAL_PATH, arr)

    ext_mats = dict(mats)
    ext_mats["ty_ship_registry"] = _make_atlas_material(
        "TY_bastion_v5_registry",
        BASTION_DECAL_PATH,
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
# Monumental Capital Carrier Exterior: Stepped Overhanging Upper Flight Carapace,
# Slimmer Deeply-Trussed Ventral Reactor Keel, Towering Starboard Command Island
# & Hanging Aft Sensor Boom + Stacked 6-Drive Capital Propulsion!
# ---------------------------------------------------------------------------
def _build_bastion_exterior_hull(mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Sculpts Bastion V5.5's breathtaking architectural fleet carrier hull.

    Leaves all 3 cavernous walkable interiors 100% open & unobstructed:
      1. Through-Deck Cathedral Fighter Hangar: X in [-54, +48], Y in [-9.5, +9.5], Z in [0.0, +9.5]
      2. Capital Reactor Drive Cathedral:       X in [-48.5, -24.0], Y in [-8.8, +8.8], Z in [+10.4, +16.6]
         (+ Recessed Open Grated Sub-Floor Conduit Trench at Y in [-1.75, +1.75], Z in [+9.82, +10.40]!)
      3. Towering Starboard Conning Bridge:     X in [+1.5, +16.5], Y in [-18.5, -6.3], Z in [+16.2, +20.0]
    """
    slots = list(TY_SLOTS) + ["ty_ship_registry"]
    b = ShipKitBuilder("bastion_v5_hull_exterior", slots=slots)

    # ==================================================================
    # 1. SLIMMER, DEEPLY-TRUSSED VENTRAL REACTOR & ENGINEERING KEEL
    #    (Z = -11.4 .. -0.20 m, Width ~21 m tucked dramatically beneath the 74 m upper deck!)
    # ==================================================================
    # Upper hangar belly sub-deck spine (directly under hangar floor Z = -0.20 .. -2.60)
    subdeck_secs = [
        [(62.0,  -9.6, -1.65), (62.0,  +9.6, -1.65), (62.0,  +11.2, -0.20), (62.0,  -11.2, -0.20)],
        [(44.0, -11.2, -2.85), (44.0, +11.2, -2.85), (44.0,  +15.6, -0.20), (44.0,  -15.6, -0.20)],
        [(16.0, -12.0, -3.20), (16.0, +12.0, -3.20), (16.0,  +17.2, -0.20), (16.0,  -17.2, -0.20)],
        [(-28.0, -12.2, -3.20), (-28.0, +12.2, -3.20), (-28.0, +17.5, -0.20), (-28.0, -17.5, -0.20)],
        [(-56.0, -11.4, -2.80), (-56.0, +11.4, -2.80), (-56.0, +14.8, -0.20), (-56.0, -14.8, -0.20)],
        [(-63.5,  -9.8, -1.80), (-63.5,  +9.8, -1.80), (-63.5, +12.2, -0.20), (-63.5, -12.2, -0.20)],
    ]
    b.loft_sections(subdeck_secs, mat="ty_hull_gunmetal", bucket="heavy")

    # DEEP DRAMATIC STEPPED VENTRAL REACTOR KEEL FIN (X = -59 .. +46 m, drops steeply to Z = -11.4 m!)
    deep_keel = [
        [(46.0,  -6.2, -3.10), (46.0,  +6.2, -3.10), (46.0,  +9.8, -2.40), (46.0,  -9.8, -2.40)],
        [(32.0,  -7.8, -8.80), (32.0,  +7.8, -8.80), (32.0, +11.6, -2.60), (32.0, -11.6, -2.60)],
        [(14.0,  -8.6, -11.20), (14.0, +8.6, -11.20), (14.0, +12.2, -2.90), (14.0, -12.2, -2.90)],
        [(-24.0, -8.8, -11.40), (-24.0, +8.8, -11.40), (-24.0, +12.4, -2.90), (-24.0, -12.4, -2.90)],
        [(-48.0, -9.4, -10.80), (-48.0, +9.4, -10.80), (-48.0, +12.0, -2.80), (-48.0, -12.0, -2.80)],
        [(-59.5, -9.8, -9.80), (-59.5, +9.8, -9.80), (-59.5, +11.6, -2.60), (-59.5, -11.6, -2.60)],
    ]
    b.loft_sections(deep_keel, mat="ty_hull_gunmetal", bucket="heavy", cap_start=True, cap_end=True)

    # Heavy Armored Vertical Keel Armor Ribs, Ventral Spine Armor Slabs & Underslung Heavy Hardware!
    for kx in (28.0, 14.0, 0.0, -14.0, -28.0, -42.0):
        b.chamfer_box((kx, 0.0, -11.25 if kx < 20 else -9.05), (8.2, 13.5, 0.95), cut=0.55,
                      mat="ty_hull_slate", bucket="heavy")
        b.chamfer_box((kx, 0.0, -11.75 if kx < 20 else -9.55), (5.4, 7.2, 0.45), cut=0.35,
                      mat="ty_hull_ceramic_white", bucket="plate")
    for side in (-1.0, 1.0):
        # Armored ventral keel flank ribs + recessed glowing thermal exhaust/radiator slots along deep keel!
        for rx in (24.0, 10.0, -4.0, -18.0, -32.0, -46.0):
            b.beam((rx, side * 11.8, -2.8), (rx, side * 8.9, -10.8), 1.15, 0.85, "ty_int_frame_dark", bucket="heavy")
        for vx in (17.0, 3.0, -11.0, -25.0, -39.0):
            # Recessed dark carbon thermal radiator trough along ventral reactor keel flank!
            b.chamfer_box((vx, side * 10.6, -6.8), (9.5, 0.95, 2.65), cut=0.20, mat="ty_armor_carbon", bucket="heavy",
                          rot=(side * math.radians(17.0), 0.0, 0.0))
            b.box((vx, side * 10.95, -6.8), (7.6, 0.14, 0.72), "ty_emi_radiator_cherry", bucket="raw",
                  rot=(side * math.radians(17.0), 0.0, 0.0))
            for slat in (-3.2, -1.6, 0.0, 1.6, 3.2):
                b.box((vx + slat, side * 11.12, -6.8), (0.38, 0.35, 2.35), "ty_hull_slate", bucket="mech",
                      rot=(side * math.radians(17.0), 0.0, 0.0))

        # MASSIVE EXPOSED STRUCTURAL DIAGONAL FLYING-BUTTRESS TRUSSES supporting overhanging upper flight deck!
        # Bridges dramatically across open shadow space from slimmer ventral keel (|Y|=11) to broad wing sponsons (|Y|=28)!
        for tx in (26.0, 12.0, -2.0, -16.0, -30.0, -44.0):
            y_out = 26.8 if tx > 18 else (31.5 if tx > -36 else 28.0)
            z_out = 1.65 if tx > 18 else 1.25
            b.beam((tx, side * 10.2, -8.8), (tx, side * y_out, z_out), 1.25, 1.10, "ty_int_frame_dark", bucket="heavy")
            b.beam((tx + 2.8, side * 11.0, -4.6), (tx + 2.8, side * (y_out - 2.5), z_out + 0.2), 0.75, 0.70, "ty_hull_slate", bucket="mech")
            b.beam((tx, side * 10.6, -5.8), (tx + 2.8, side * (y_out * 0.65), -1.8), 0.55, 0.55, "ty_titanium_bare", bucket="mech")

        # Underslung Heavy Orbital Drop-Pod / Torpedo Magazine Silos hanging below the forward-mid keel shoulders!
        for px in (18.0, 6.0, -6.0, -18.0):
            b.cylinder((px, side * 13.8, -4.4), 1.65, 5.2, "ty_hull_slate", segs=12, bucket="heavy",
                       rot=(0.0, 0.0, 0.0), r_top=1.42)
            b.cylinder((px, side * 13.8, -7.15), 1.55, 0.45, "ty_armor_carbon", segs=12, bucket="mech")
            b.ring((px, side * 13.8, -3.2), 1.78, 1.48, 0.48, "ty_hull_gunmetal", segs=12, bucket="mech")

        # Ventral super-firing railgun turret barbettes under forward keel + stowed landing stanchion pods
        b.ring((20.0, side * 6.4, -10.95), 3.2, 2.1, 0.75, "ty_int_frame_dark", segs=8, bucket="heavy")
        for gx in (30.0, -8.0, -40.0):
            b.chamfer_box((gx, side * 8.6, -10.8), (6.5, 3.6, 1.45), cut=0.35, mat="ty_armor_carbon", bucket="heavy")

    # ==================================================================
    # 2. BROAD, SWEPT, STEPPED OVERHANGING UPPER FLIGHT-DECK CARAPACE &
    #    CANTILEVERED TWIN-PROW LAUNCH JAWS (Strictly outside |Y| >= 9.65 m!)
    # ==================================================================
    for side in (-1.0, 1.0):
        def _upper_hull_sec(x: float, y_in: float, y_bot_out: float, y_chine: float, y_top_out: float,
                            z_bot: float, z_mid: float, z_top: float):
            pts = [
                (x, side * y_in,      z_bot),
                (x, side * y_bot_out, z_bot + 1.4),
                (x, side * y_chine,   z_mid),
                (x, side * y_top_out, z_top),
                (x, side * y_in,      z_top),
            ]
            return pts if side > 0 else list(reversed(pts))

        # Sculpted overhanging upper prow jaws & swept carrier flanks (notice high undercut z_bot = +0.8..+2.8 at bow!)
        carrier_flank = [
            _upper_hull_sec(81.0, 10.6, 12.2, 14.6, 13.0,  2.8, 4.4,  6.2),
            _upper_hull_sec(72.0, 10.0, 15.8, 19.6, 16.8,  1.4, 4.6,  8.6),
            _upper_hull_sec(56.0,  9.8, 19.2, 24.4, 20.6,  0.2, 4.8, 10.6),
            _upper_hull_sec(38.0,  9.8, 21.8, 27.6, 22.8, -0.4, 4.8, 11.2),
            _upper_hull_sec(14.0,  9.8, 23.4, 30.2, 24.8, -0.6, 4.8, 11.4),
            _upper_hull_sec(-18.0, 9.8, 24.2, 31.6, 25.8, -0.6, 4.8, 11.4),
            _upper_hull_sec(-46.0, 9.8, 23.0, 30.2, 24.2, -0.4, 4.8, 11.0),
            _upper_hull_sec(-60.0, 9.8, 19.6, 25.2, 20.4,  0.2, 4.6, 10.0),
        ]
        b.loft_sections(carrier_flank, mat="ty_hull_gunmetal", bucket="heavy")

        # SEGMENTED STEPPED WEATHERED BONE-CHALK & BATTLESHIP-SLATE DORSAL ARMOR CARAPACE BAYS
        # Split into 4 distinct armored glacis plates with dark recessed transverse expansion trenches (ZERO flat wallpaper!)
        prow_slabs = [
            (78.5, 60.0, "ty_hull_ceramic_white"),
            (58.5, 34.0, "ty_hull_ceramic_white"),
            (32.5,  2.0, "ty_hull_slate"),
            ( 0.5, -28.0, "ty_hull_ceramic_white"),
            (-29.5, -52.0, "ty_hull_slate"),
        ]

        def _flank_top_y(xx: float) -> tuple[float, float, float]:
            # Interpolate (y_outer, z_in, z_out) smoothly along carrier flank
            if xx >= 56.0:
                t = (81.0 - xx) / 25.0
                return (14.2 + t * 6.8, 6.2 + t * 4.4, 5.2 + t * 3.8)
            if xx >= 14.0:
                t = (56.0 - xx) / 42.0
                return (21.0 + t * 4.0, 10.6 + t * 0.8, 9.0 + t * 0.6)
            if xx >= -46.0:
                t = (14.0 - xx) / 60.0
                return (25.0 + math.sin(t * math.pi) * 1.2, 11.4 - t * 0.4, 9.6 - t * 0.4)
            t = (-46.0 - xx) / 14.0
            return (24.6 - t * 4.2, 11.0 - t * 1.0, 9.2 - t * 0.9)

        for x_hi, x_lo, smat in prow_slabs:
            secs = []
            for xx in (x_hi, (x_hi + x_lo) * 0.5, x_lo):
                yo, zi, zo = _flank_top_y(xx)
                ring = [
                    (xx, side * 10.6, zi + 0.02),
                    (xx, side * yo,   zo + 0.02),
                    (xx, side * (yo + 0.35), zo + 0.62),
                    (xx, side * 10.95, zi + 0.65),
                ]
                secs.append(ring if side > 0 else list(reversed(ring)))
            b.loft_sections(secs, mat=smat, bucket="plate")

        # Subtle Restrained Military Sage-Olive Squadron Band hugging the stepped prow chine (ZERO bright orange!)
        olive_band = [
            [(76.0, side * 14.4, 5.45), (76.0, side * 15.8, 4.95), (76.0, side * 16.0, 5.28), (76.0, side * 14.6, 5.78)],
            [(50.0, side * 21.8, 8.95), (50.0, side * 23.6, 8.35), (50.0, side * 23.8, 8.70), (50.0, side * 22.0, 9.30)],
            [(12.0, side * 24.8, 9.65), (12.0, side * 26.8, 9.05), (12.0, side * 27.0, 9.40), (12.0, side * 25.0, 10.00)],
        ]
        if side < 0:
            olive_band = [list(reversed(s)) for s in olive_band]
        b.loft_sections(olive_band, mat="ty_hull_accent_amber", bucket="fine")

        # STEPPED OUTER PROW CHEEK ARMOR BREAKUP PLATES, STRUCTURAL RIBS & SCALE DECK VIEWPORT SLITS!
        # Breaks up the huge forward prow flank into museum-grade layered naval armor with unmistakable 155m scale!
        cheek_plates = [
            (66.0, 52.0, 20.8, 24.6, 4.5, 7.6, "ty_hull_slate"),
            (50.0, 32.0, 24.4, 27.8, 4.8, 8.2, "ty_hull_ceramic_white"),
            (30.0, 14.0, 27.2, 29.8, 5.0, 8.4, "ty_hull_slate"),
        ]
        for x0, x1, y0, y1, z0, z1, pmat in cheek_plates:
            xm = (x0 + x1) * 0.5
            ym = (y0 + y1) * 0.5
            zm = (z0 + z1) * 0.5
            yaw = side * math.atan2(y0 - y1, x0 - x1)
            b.push_tr((xm, side * (ym - 0.55), zm), (side * math.radians(-26.0), 0.0, yaw))
            b.chamfer_box((0.0, 0.0, 0.0), ((x0 - x1) - 1.2, 0.72, (z1 - z0) - 0.5), cut=0.22, mat=pmat, bucket="plate")
            # Row of tiny illuminated armored deck viewport slits along upper cheek for 155m warship scale!
            for sx in (-4.8, -2.4, 0.0, +2.4, +4.8):
                if abs(sx) < (x0 - x1) * 0.38:
                    b.box((sx, side * 0.39, 0.48), (0.85, 0.08, 0.24), "ty_armor_carbon", bucket="fine")
                    b.box((sx, side * 0.42, 0.48), (0.58, 0.04, 0.14), "ty_emi_warm", bucket="raw")
            b.pop_xform()

        # Hull Registry Stencil Plate "BASTION // CVN-01" flush on both forward dorsal glacis slabs!
        b._atlas_quad(
            center=(46.5, side * 16.2, 11.15),
            width=12.4,
            height=3.10,
            mat="ty_ship_registry",
            uv_rect=(0.0, 0.0, 1.0, 1.0),
            facing="+Z",
            tilt_x=side * math.radians(-10.0),
            yaw_z=0.0,
            roll_y=0.0,
        )

        # BROAD CANTILEVERED SWEPT WING SPONSONS (Y = ±23 .. ±37.2, X = -58 .. +30!)
        # Elevated cleanly above Z = +1.0..+9.4 so the massive diagonal ventral trusses show underneath!
        sponson_secs = [
            [(-56.0, side * 23.2, 1.6), (+28.0, side * 23.2, 2.0), (+30.0, side * 23.2, 5.2), (+16.0, side * 23.2, 9.6), (-52.0, side * 23.2, 9.5)],
            [(-59.5, side * 30.8, 1.2), (+8.0,  side * 30.8, 1.8), (+10.5, side * 30.8, 4.6), (-2.0,  side * 30.8, 8.2), (-56.5, side * 30.8, 8.1)],
            [(-61.5, side * 36.8, 1.0), (-16.0, side * 36.8, 1.6), (-13.0, side * 36.8, 3.8), (-20.0, side * 36.8, 6.2), (-58.8, side * 36.8, 6.1)],
        ]
        if side < 0:
            sponson_secs = [list(reversed(s)) for s in sponson_secs]
        b.loft_sections(sponson_secs, mat="ty_hull_slate", bucket="heavy")

        # Stepped Bone-Chalk Wing Sponson Upper Deck Slabs + Heavy Wingtip Armor Bulwarks
        wcap = [
            [(-50.0, side * 24.4, 9.55), (+13.0, side * 24.4, 9.62), (+11.5, side * 24.4, 10.05), (-49.0, side * 24.4, 9.98)],
            [(-54.0, side * 31.4, 8.12), (-3.0,  side * 31.4, 8.20), (-4.2,  side * 31.4, 8.58),  (-53.0, side * 31.4, 8.50)],
            [(-56.5, side * 36.0, 6.22), (-20.5, side * 36.0, 6.28), (-21.5, side * 36.0, 6.60),  (-55.5, side * 36.0, 6.54)],
        ]
        if side < 0:
            wcap = [list(reversed(s)) for s in wcap]
        b.loft_sections(wcap, mat="ty_hull_ceramic_white", bucket="plate")

        # Heavy Armored Wingtip Vertical Bulwark Pod + Strobe Navigation Lights
        tip_poly = [(-62.5, 0.4), (-15.5, 1.2), (-12.0, 3.8), (-21.5, 8.0), (-61.5, 7.2)]
        b.extrude_poly(tip_poly, 1.55, axis="Y", center=(0.0, side * 36.9, 0.0), mat="ty_hull_gunmetal", bucket="heavy")
        b.box((-14.0, side * 37.75, 3.6), (2.4, 0.35, 0.55), "ty_emi_red" if side > 0 else "ty_emi_green", bucket="raw")
        b.box((-38.0, side * 37.72, 4.8), (18.0, 0.22, 0.65), "ty_hull_accent_amber", bucket="fine")

        # RECESSED BROADSIDE AUXILIARY LAUNCH / SHUTTLE ALCOVES carved into outer forward wing cheek!
        # (X = +6 .. +24, Y = ±26..29, Z = +2.4 .. +7.4) — architectural depth & dramatic shadow bays!
        b.push_tr((14.5, side * 27.6, 5.15), (0.0, 0.0, side * math.radians(-14.0)))
        b.chamfer_box((0.0, 0.0, 0.0), (16.5, 3.2, 4.8), cut=0.45, mat="ty_hull_gunmetal", bucket="heavy")
        b.box((0.0, side * 1.15, 0.0), (13.4, 1.65, 3.4), "ty_armor_carbon", bucket="mech")
        b.box((0.0, side * 1.40, 1.45), (11.5, 0.35, 0.22), "ty_emi_warm", bucket="raw")
        for gx in (-5.5, -1.8, +1.8, +5.5):
            b.box((gx, side * 1.65, -1.55), (1.8, 0.28, 0.24), "ty_hazard_yellow", bucket="fine")
        b.pop_xform()

        # OPEN RECESSED FLANK RADIATOR TRENCH COAMING (matching wing slope -side*13 deg!)
        b.chamfer_box((-27.0, side * 28.4, 8.95), (36.5, 5.2, 0.72), cut=0.28, mat="ty_armor_carbon", bucket="heavy",
                      rot=(-side * math.radians(13.0), 0.0, 0.0))

        # SCULPTED WEATHERED SCORCHED UPPER ENGINE COWLING SHROUDS + CANTED TWIN STABILIZER FINS!
        eng_wing_top = [
            [(-51.0, side * 11.4, 11.0), (-51.0, side * 29.8, 7.8), (-51.0, side * 28.5, 9.6), (-51.0, side * 12.4, 12.2)],
            [(-62.5, side * 11.8, 11.6), (-62.5, side * 31.0, 8.4), (-62.5, side * 29.5, 10.0), (-62.5, side * 13.0, 12.6)],
            [(-71.5, side * 12.8, 11.4), (-71.5, side * 28.6, 8.8), (-71.5, side * 27.0, 10.0), (-71.5, side * 13.8, 12.2)],
        ]
        if side < 0:
            eng_wing_top = [list(reversed(s)) for s in eng_wing_top]
        b.loft_sections(eng_wing_top, mat="ty_hull_gunmetal", bucket="heavy")
        # Scorched dark-carbon rear exhaust lip shrouds wrapping aft ends of upper drives!
        b.chamfer_box((-68.8, side * 17.2, 10.65), (5.8, 7.2, 0.85), cut=0.28, mat="ty_armor_carbon", bucket="heavy")
        b.chamfer_box((-65.8, side * 26.8,  7.75), (5.8, 6.8, 0.85), cut=0.28, mat="ty_armor_carbon", bucket="heavy")
        # Weathered Bone-Chalk Top Engine Shroud Armor Slabs
        eng_cap_top = [
            [(-53.0, side * 13.4, 12.25), (-53.0, side * 26.8, 9.85), (-53.0, side * 26.4, 10.30), (-53.0, side * 13.8, 12.70)],
            [(-63.5, side * 13.8, 12.55), (-63.5, side * 27.6, 10.25), (-63.5, side * 27.2, 10.70), (-63.5, side * 14.2, 13.00)],
            [(-69.5, side * 14.6, 12.15), (-69.5, side * 25.8, 10.15), (-69.5, side * 25.4, 10.50), (-69.5, side * 15.0, 12.50)],
        ]
        if side < 0:
            eng_cap_top = [list(reversed(s)) for s in eng_cap_top]
        b.loft_sections(eng_cap_top, mat="ty_hull_ceramic_white", bucket="plate")

        # Canted Twin Capital Stabilizer Fins (sleek weathered battleship slate + bone-chalk + olive band — ZERO orange!)
        b.push_tr((-60.5, side * 20.5, 11.8), (side * math.radians(22.0), 0.0, 0.0))
        tfin = [(-11.5, 0.0), (+9.0, 0.0), (+3.6, 8.8), (-9.0, 8.2)]
        b.extrude_poly(tfin, 1.25, axis="Y", center=(0.0, 0.0, 0.0), mat="ty_hull_gunmetal", bucket="heavy")
        b.extrude_poly([(-9.4, 1.0), (+6.4, 1.0), (+2.2, 7.4), (-7.4, 7.0)], 1.45, axis="Y",
                       center=(0.0, 0.0, 0.0), mat="ty_hull_slate", bucket="plate")
        b.box((-2.5, side * 0.76, 5.4), (9.6, 0.14, 0.72), "ty_hull_accent_amber", bucket="fine")
        b.box((-8.2, 0.0, 8.25), (1.1, 0.35, 0.35), "ty_emi_warm", bucket="raw")
        b.pop_xform()

        # HEAVY STEPPED OCTAGONAL NAVAL TURRET BARBETTES ON PROW, MID-WING & AFT SPONSONS!
        b.ring((56.0, side * 15.4, 10.75), 4.2, 2.8, 1.10, "ty_hull_gunmetal", segs=8, bucket="heavy")
        b.ring((56.0, side * 15.4, 11.32), 3.8, 2.9, 0.28, "ty_titanium_bare", segs=16, bucket="mech")
        b.ring((12.0, side * 26.8,  9.75), 4.1, 2.7, 1.10, "ty_hull_gunmetal", segs=8, bucket="heavy")
        b.ring((-26.0, side * 29.8, 8.85), 3.9, 2.6, 1.10, "ty_hull_gunmetal", segs=8, bucket="heavy")

        # ILLUMINATED SPLIT-BOW HANGAR LAUNCH APPROACH CHEVRONS ON INNER PROW CANYON WALLS (Y = ±9.65)!
        for ax in (54.0, 60.0, 66.0, 72.0):
            b.box((ax, side * 9.72, 4.0), (1.35, 0.18, 2.40), "ty_hull_gunmetal", bucket="mech")
            b.box((ax + 0.15, side * 9.60, 4.6), (0.36, 0.12, 1.65), "ty_emi_amber", bucket="raw", rot=(0.0, math.radians(-28.0), 0.0))
            b.box((ax + 0.15, side * 9.60, 3.2), (0.36, 0.12, 1.65), "ty_emi_amber", bucket="raw", rot=(0.0, math.radians(+28.0), 0.0))
        # Forward overhanging jaw spotlights & heavy spinal railgun cannon nacelles slung underneath bow jaw tips!
        b.box((80.2, side * 12.6, 4.2), (0.55, 1.35, 0.45), "ty_emi_warm", bucket="raw")
        b.chamfer_box((69.5, side * 14.5, 1.8), (11.5, 3.4, 2.6), cut=0.45, mat="ty_hull_gunmetal", bucket="heavy")

    # ASYMMETRIC PORT-SIDE AUXILIARY FLIGHT-CONTROL GALLERY & BROADSIDE RAILGUN SPONSON!
    # Balances the towering Starboard Conning Tower with authentic naval carrier asymmetry!
    b.chamfer_box((-4.0, +21.5, 11.8), (28.0, 6.2, 2.8), cut=0.55, mat="ty_hull_gunmetal", bucket="heavy")
    b.chamfer_box((-4.0, +21.5, 13.4), (22.0, 4.4, 0.65), cut=0.40, mat="ty_hull_ceramic_white", bucket="plate")
    b.chamfer_box((+7.5, +20.0, 12.2), (6.5, 3.8, 1.45), cut=0.25, mat="ty_hull_slate", bucket="mech")
    b.box((+10.8, +20.0, 12.3), (0.18, 2.8, 0.72), "ty_canopy_glass", bucket="raw")
    b.ring((-11.0, +21.5, 13.85), 3.3, 2.2, 0.72, "ty_hull_gunmetal", segs=8, bucket="heavy")

    # SCORCHED DARK-CARBON VENTRAL DEEP-KEEL ENGINE SHROUD COWLS (wrapping the 2 deep keel drives at Z=-9.4!)
    for side in (-1.0, 1.0):
        b.chamfer_box((-60.5, side * 7.2, -3.4), (13.5, 6.8, 1.15), cut=0.35, mat="ty_armor_carbon", bucket="heavy")
        b.chamfer_box((-60.5, side * 7.2, -9.8), (13.0, 6.4, 0.95), cut=0.35, mat="ty_hull_gunmetal", bucket="heavy")
        b.chamfer_box((-60.5, side * 11.0, -6.5), (12.0, 1.10, 6.4), cut=0.30, mat="ty_hull_slate", bucket="heavy")

    # ==================================================================
    # 3. THROUGH-DECK CATHEDRAL HANGAR ROOF, FLOOR DECK & RETRACTED BLAST PORTALS
    #    Roof slab strictly Z = +9.40 .. +10.20; Floor strictly Z = -0.22 .. 0.00!
    # ==================================================================
    b.chamfer_box((-3.0, 0.0, 9.80), (102.0, 22.8, 0.64), cut=0.35, mat="ty_hull_gunmetal", bucket="heavy")
    # Terraced Stepped Flight-Deck Roof Armor Slabs (sun-beaten bone-chalk & slate — ZERO bright orange!)
    for dx in (-16.0, +4.0, +24.0, +40.0):
        for side in (-1.0, 1.0):
            b.chamfer_box((dx, side * 4.8, 10.42), (16.2, 7.2, 0.48), cut=0.45, mat="ty_hull_ceramic_white", bucket="plate")
            b.box((dx, side * 8.65, 10.48), (14.5, 0.55, 0.24), "ty_hull_slate", bucket="mech")
        b.box((dx, 0.0, 10.38), (16.5, 1.85, 0.28), "ty_armor_carbon", bucket="mech")
        b.box((dx, 0.0, 10.56), (11.5, 0.55, 0.08), "ty_hull_accent_amber", bucket="fine")
        b.box((dx, 0.0, 10.60), (3.8,  0.16, 0.06), "ty_emi_warm", bucket="raw")
    # Sunken Dorsal VLS Capital Torpedo / Missile Launch Silo Hatch Array on Forward Flight Deck (X = +20..+36)!
    for vx in (22.0, 26.0, 30.0, 34.0):
        for vy in (-4.8, +4.8):
            b.chamfer_box((vx, vy, 10.74), (2.8, 2.8, 0.24), cut=0.22, mat="ty_hull_gunmetal", bucket="mech")
            b.chamfer_box((vx, vy, 10.86), (2.1, 2.1, 0.12), cut=0.14, mat="ty_hull_slate", bucket="fine")
            b.box((vx + 0.9, vy, 10.92), (0.22, 1.4, 0.04), "ty_hull_accent_amber", bucket="fine")

    # Heavy cathedral interior hangar ceiling truss ribs & industrial lighting troughs (Z = 8.70..9.45)
    for rx in range(-48, 49, 12):
        b.box((float(rx), 0.0, 9.20), (1.15, 19.2, 0.60), "ty_int_frame_dark", bucket="heavy")
        b.box((float(rx), 0.0, 8.88), (0.45, 14.5, 0.12), "ty_emi_warm", bucket="raw")
        for side in (-1.0, 1.0):
            b.beam((float(rx), side * 9.5, 6.2), (float(rx), side * 7.2, 9.25), 0.95, 0.75, "ty_int_frame_dark", bucket="heavy")
            b.box((float(rx), side * 9.5, 4.6), (0.95, 0.60, 9.2), "ty_hull_gunmetal", bucket="heavy")

    # Overhead Weathered Industrial Ochre/Gunmetal Hangar Gantry Crane Bridge (X = +14.0, Z = +8.15)
    b.chamfer_box((14.0, 0.0, 8.15), (2.2, 18.6, 0.85), cut=0.18, mat="ty_hazard_yellow", bucket="heavy")
    b.chamfer_box((14.0, 2.2, 7.55), (2.6, 3.2, 0.95), cut=0.16, mat="ty_hull_gunmetal", bucket="heavy")
    b.box((14.0, 2.2, 7.05), (0.95, 1.20, 0.25), "ty_emi_warm", bucket="raw")

    # Continuous Armored Hangar Deck Floor (X = -62.5 .. +63.5, Y in [-9.8, +9.8], top Z = 0.00!)
    b.box((0.5, 0.0, -0.14), (126.0, 19.8, 0.28), "ty_floor_deck_tile", bucket="heavy")
    for lx in range(-58, 63, 6):
        b.box((float(lx), 0.0, 0.015), (3.4, 0.34, 0.03), "ty_emi_amber" if lx > 44 else "ty_emi_cyan", bucket="raw")
        for side in (-1.0, 1.0):
            b.box((float(lx), side * 8.45, 0.015), (3.8, 0.24, 0.03), "ty_hazard_yellow", bucket="fine")
            b.box((float(lx), side * 7.80, 0.018), (1.8, 0.14, 0.03), "ty_emi_warm", bucket="raw")
    for side in (-1.0, 1.0):
        b.box((-2.0, side * 8.65, 4.52), (92.0, 1.95, 0.22), "ty_floor_deck_tile", bucket="heavy")
        b.box((-2.0, side * 7.66, 4.54), (92.0, 0.16, 0.26), "ty_hull_slate", bucket="mech")

    # Massive Retracted Octagonal Atmospheric Blast Door Portals at BOTH Bow (+48) & Stern (-54) Mouths!
    inner_portal = [(-9.4, 0.0), (9.4, 0.0), (9.4, 7.4), (6.6, 9.4), (-6.6, 9.4), (-9.4, 7.4)]
    for mx in (48.0, -54.0):
        outer8 = [(-11.0, 0.0), (11.0, 0.0), (11.0, 8.2), (7.6, 10.2), (-7.6, 10.2), (-11.0, 8.2)]
        b.hollow_frame_extrude(outer8, inner_portal, 2.4, axis="X", center=(mx, 0.0, 0.0), mat="ty_hull_gunmetal", bucket="heavy")
        f_out = [(-9.35, 0.04), (9.35, 0.04), (9.35, 7.35), (6.55, 9.35), (-6.55, 9.35), (-9.35, 7.35)]
        f_in  = [(-9.12, 0.04), (9.12, 0.04), (9.12, 7.22), (6.42, 9.14), (-6.42, 9.14), (-9.12, 7.22)]
        b.hollow_frame_extrude(f_out, f_in, 0.42, axis="X", center=(mx, 0.0, 0.0), mat="ty_emi_cyan", bucket="raw")
        for side in (-1.0, 1.0):
            b.chamfer_box((mx, side * 9.0, 4.4), (0.85, 1.65, 7.4), cut=0.20, mat="ty_hull_slate", bucket="heavy")
            b.box((mx, side * 8.15, 4.4), (0.90, 0.16, 6.2), "ty_hazard_yellow", bucket="fine")

    # ==================================================================
    # 4. TOWERING ASYMMETRIC CANTILEVERED STARBOARD CONNING TOWER ISLAND
    #    & HANGING AFT SENSOR BOOM (Y < 0 -> STARBOARD SIDE!)
    #    Island Pedestal: X = -24 .. +18, Y = -23.5 .. -10.0, Z = +10.2 .. +16.15
    #    Cantilevered Bridge: X = +1.5 .. +16.6, Y = -18.5 .. -6.3 (centered Y=-12.4), Z = +16.20 .. +20.00!
    #    Stepped Radar Lattice Mast & Hanging Aft Sensor Boom rising to Z = +29.5 m!
    # ==================================================================
    # Tier 1: Monumental Sloped Armored Starboard Island Bastion Pedestal (Z = +10.2 .. +16.15)
    island_base = [
        [(16.8, -10.0, 10.2), (16.8, -9.2, 16.15), (16.8, -19.6, 16.15), (16.8, -22.2, 10.2)],
        [(2.0,  -10.2, 10.2), (2.0,  -9.6, 16.15), (2.0,  -21.0, 16.15), (2.0,  -24.2, 10.2)],
        [(-14.5, -10.4, 10.2), (-14.5, -10.6, 16.15), (-14.5, -20.6, 16.15), (-14.5, -23.8, 10.2)],
        [(-24.0, -11.4, 10.2), (-24.0, -11.8, 16.15), (-24.0, -18.8, 16.15), (-24.0, -21.2, 10.2)],
    ]
    b.loft_sections(island_base, mat="ty_hull_gunmetal", bucket="heavy")
    # Overlapping Bone-Chalk Island Outer Armor Cladding + Crisp Matte "BASTION // CVN-01" Hull Stencil!
    b.chamfer_box((-6.5, -22.0, 13.4), (24.5, 1.35, 4.40), cut=0.35, mat="ty_hull_ceramic_white", bucket="plate",
                  rot=(math.radians(16.0), 0.0, 0.0))
    b.box((-6.5, -22.88, 12.0), (21.5, 0.16, 0.55), "ty_hull_accent_amber", bucket="fine",
          rot=(math.radians(16.0), 0.0, 0.0))
    b._atlas_quad(
        center=(-8.0, -22.86, 13.95),
        width=12.4,
        height=3.10,
        mat="ty_ship_registry",
        uv_rect=(0.0, 0.0, 1.0, 1.0),
        facing="-Y",
        tilt_x=math.radians(16.0),
        yaw_z=0.0,
        roll_y=0.0,
    )
    # Flanking Starboard Conning Island CIWS / Defense Turret Outrigger Sponson Balcony (X = +4, Y = -22.5, Z = +15.8)
    b.chamfer_box((+3.0, -22.2, 15.6), (7.6, 4.8, 1.25), cut=0.45, mat="ty_hull_slate", bucket="heavy")
    b.ring((+3.0, -23.0, 16.35), 2.4, 1.6, 0.55, "ty_hull_gunmetal", segs=8, bucket="heavy")

    # Tier 2: Aft Island CIC & Fire-Control Deckhouse behind Bridge (X = -23.0 .. +1.6, Y = -20.4 .. -10.6, Z = +16.15 .. +22.4)
    aft_island = [
        [(1.6,   -10.6, 16.15), (1.6,   -11.0, 22.2), (1.6,   -18.8, 22.2), (1.6,   -20.2, 16.15)],
        [(-12.5, -10.8, 16.15), (-12.5, -11.4, 22.6), (-12.5, -18.4, 22.6), (-12.5, -20.0, 16.15)],
        [(-23.0, -11.8, 16.15), (-23.0, -12.4, 21.0), (-23.0, -17.4, 21.0), (-23.0, -18.8, 16.15)],
    ]
    b.loft_sections(aft_island, mat="ty_hull_slate", bucket="heavy")
    b.chamfer_box((-8.5, -14.8, 22.75), (18.5, 6.8, 0.72), cut=0.38, mat="ty_hull_ceramic_white", bucket="plate")
    # Recessed armored island ventilation louvers, structural ribs & tiny scale CIC observation slits!
    for rx in (-18.0, -12.0, -6.0, 0.0):
        b.box((rx, -19.5, 19.2), (0.55, 0.45, 5.2), "ty_int_frame_dark", bucket="mech")
    for wx in (-15.0, -9.0, -3.0):
        b.box((wx, -19.45, 18.8), (3.4, 0.20, 0.48), "ty_armor_carbon", bucket="fine")
        b.box((wx, -19.56, 18.8), (2.6, 0.06, 0.24), "ty_emi_warm", bucket="raw")

    # CANTILEVERED CAPITAL BRIDGE DECK & ARMORED ROOF (HOLLOW OPEN 210 DEG VIEWPORT BAND!)
    # Interior space: X in [+1.8, +16.4], Y in [-18.5, -6.3] (centered Y = -12.4), Z in [+16.20, +20.00]!
    b.chamfer_box((9.2, -12.4, 15.85), (15.4, 13.0, 0.72), cut=0.65, mat="ty_hull_gunmetal", bucket="heavy")
    b.chamfer_box((9.2, -12.4, 16.14), (14.6, 12.2, 0.16), cut=0.55, mat="ty_floor_deck_tile", bucket="plate")
    # Massive Cantilevered Diagonal Steel Flying-Buttress Struts under inboard bridge wing overhanging flight deck!
    for bx in (4.0, 9.2, 14.2):
        b.beam((bx, -10.4, 10.6), (bx, -6.4, 15.7), 0.92, 0.85, "ty_int_frame_dark", bucket="heavy")
        b.beam((bx, -10.2, 13.4), (bx, -6.8, 15.7), 0.50, 0.50, "ty_titanium_bare", bucket="mech")

    # Armored Capital Bridge Roof Hood with Dramatic Forward Brow Overhang (strictly Z >= +19.95 m!)
    b_roof = [
        [(1.6,  -18.8, 19.95), (1.6,  -17.4, 21.35), (1.6,  -7.2, 21.35), (1.6,  -5.8, 19.95)],
        [(10.5, -18.6, 19.92), (10.5, -17.0, 21.25), (10.5, -7.4, 21.25), (10.5, -6.0, 19.92)],
        [(17.4, -16.6, 19.60), (17.4, -15.4, 20.65), (17.4, -9.2, 20.65), (17.4, -7.8, 19.60)],
    ]
    b.loft_sections(b_roof, mat="ty_hull_gunmetal", bucket="heavy")
    b.chamfer_box((9.2, -12.4, 21.32), (13.2, 8.6, 0.48), cut=0.45, mat="ty_hull_ceramic_white", bucket="plate")
    b.box((17.0, -12.4, 20.15), (0.48, 7.4, 0.18), "ty_hull_accent_amber", bucket="fine")

    # Tier 3 & 4: TOWERING STEPPED NAVAL RADAR LATTICE MAST & HANGING AFT SENSOR BOOM (Z = +22.8 .. +29.6 m!)
    b.chamfer_box((-6.0, -14.8, 24.1), (9.2, 4.8, 2.45), cut=0.45, mat="ty_hull_gunmetal", bucket="heavy")
    b.chamfer_box((-5.2, -14.8, 26.0), (5.8, 3.2, 1.55), cut=0.30, mat="ty_hull_ceramic_white", bucket="plate")
    # Open steel naval lattice tower framing rising up to primary phased-array combat radar bar at Z = +28.8 m!
    for lx in (-7.2, -3.4):
        for ly in (-16.0, -13.6):
            b.beam((lx, ly, 26.6), (lx + (0.6 if lx < -5 else -0.6), ly + (0.4 if ly < -14.8 else -0.4), 28.9),
                   0.34, 0.34, "ty_int_frame_dark", bucket="mech")
    b.beam((-7.2, -16.0, 26.7), (-3.4, -13.6, 28.8), 0.22, 0.22, "ty_titanium_bare", bucket="fine")
    b.beam((-3.4, -16.0, 26.7), (-7.2, -13.6, 28.8), 0.22, 0.22, "ty_titanium_bare", bucket="fine")
    # Wide Swept Combat Phased-Array Radar Blade & Aviation Mast Strobe (Z = +28.8 .. +29.8 m!)
    b.chamfer_box((-5.2, -14.8, 28.95), (1.8, 8.6, 0.56), cut=0.20, mat="ty_hull_slate", bucket="mech")
    b.box((-4.25, -14.8, 28.95), (0.18, 7.2, 0.20), "ty_emi_cyan", bucket="raw")
    b.box((-5.2, -14.8, 29.65), (0.45, 0.45, 0.28), "ty_emi_red", bucket="raw")

    # BOLD HANGING AFT SENSOR / TELEMETRY BOOM cantilevered 18m cleanly aft into open air (X = -10.5 .. -36.5, Z = +24.0 m!)
    boom_secs = [
        [(-10.5, -16.6, 23.0), (-10.5, -13.0, 23.0), (-10.5, -13.4, 24.8), (-10.5, -16.2, 24.8)],
        [(-24.0, -15.8, 23.3), (-24.0, -13.8, 23.3), (-24.0, -14.0, 24.5), (-24.0, -15.6, 24.5)],
        [(-36.5, -15.3, 23.5), (-36.5, -14.3, 23.5), (-36.5, -14.4, 24.2), (-36.5, -15.2, 24.2)],
    ]
    b.loft_sections(boom_secs, mat="ty_hull_gunmetal", bucket="heavy")
    b.chamfer_box((-23.5, -14.8, 24.65), (21.0, 1.45, 0.28), cut=0.14, mat="ty_hull_ceramic_white", bucket="plate")
    # Diagonal steel tension truss braces anchoring the hanging aft boom back to the deckhouse!
    for sy in (-15.8, -13.8):
        b.beam((-18.5, sy, 20.6), (-29.5, sy, 23.5), 0.34, 0.34, "ty_int_frame_dark", bucket="mech")
        b.beam((-23.5, sy, 22.0), (-23.5, sy, 23.6), 0.28, 0.28, "ty_titanium_bare", bucket="fine")
    # Underslung Long-Range Sensor Dish & Aft Telemetry Fin at tip of hanging boom (X = -35.8)!
    b.lathe([(0.12, 0.0), (0.95, 0.22), (1.75, 0.58), (1.85, 0.65), (1.60, 0.65), (0.80, 0.30)],
            center=(-35.2, -14.8, 22.8), segs=24, mat="ty_hull_slate", bucket="smooth",
            rot=(0.0, math.radians(-115.0), 0.0), closed=False)
    b.box((-36.8, -14.8, 23.85), (0.55, 0.55, 0.35), "ty_emi_red", bucket="raw")

    # PANORAMIC STARBOARD CAPITAL COMMAND BRIDGE WINDOWS (210 deg wrap overlooking entire bow & flight deck!)
    c_sill = [
        (2.0,  -6.30, 16.92), (11.5, -6.35, 16.88), (15.2, -7.80, 16.82), (16.75, -9.80, 16.76),
        (16.75, -15.00, 16.76), (15.2, -17.00, 16.82), (11.5, -18.45, 16.88), (2.0, -18.50, 16.92),
    ]
    c_brow = [
        (2.0,  -6.45, 19.85), (11.5, -6.55, 19.82), (15.0, -8.10, 19.72), (16.45, -10.05, 19.58),
        (16.45, -14.75, 19.58), (15.0, -16.70, 19.72), (11.5, -18.25, 19.82), (2.0, -18.35, 19.85),
    ]
    for i in range(len(c_sill) - 1):
        p0, p1 = c_sill[i], c_sill[i + 1]
        q0, q1 = c_brow[i], c_brow[i + 1]
        sm = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5)
        qm = ((q0[0] + q1[0]) * 0.5, (q0[1] + q1[1]) * 0.5)
        zs = (p0[2] + p1[2]) * 0.5
        zb = (q0[2] + q1[2]) * 0.5
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        slen = math.hypot(dx, dy)
        sang = math.atan2(dy, dx)

        ph = zs - 16.16
        b.chamfer_box((sm[0], sm[1], 16.16 + ph * 0.5), (slen + 0.24, 0.42, ph), cut=0.06,
                      mat="ty_int_frame_dark", bucket="heavy", rot=(0.0, 0.0, sang))
        b.box((sm[0], sm[1], zs), (slen + 0.26, 0.52, 0.16), "ty_hull_gunmetal", bucket="mech", rot=(0.0, 0.0, sang))
        b.box((qm[0], qm[1], zb + 0.08), (slen + 0.26, 0.46, 0.26), "ty_hull_gunmetal", bucket="mech", rot=(0.0, 0.0, sang))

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

    for p, q in zip(c_sill, c_brow):
        b.beam((p[0], p[1], p[2] - 0.06), (q[0], q[1], q[2] + 0.10), 0.28, 0.36, "ty_int_frame_dark", bucket="heavy")
        b.beam((p[0], p[1], p[2] - 0.02), (q[0], q[1], q[2] + 0.06), 0.12, 0.40, "ty_titanium_bare", bucket="mech")

    # Bridge interior architectural ceiling ribs + warm lighting troughs + Captain's Dais!
    for rx in (4.0, 7.2, 10.4, 13.6):
        b.box((rx, -12.4, 19.85), (0.36, 11.4, 0.24), "ty_int_frame_dark", bucket="heavy")
        b.box((rx + 0.24, -12.4, 19.78), (0.10, 8.8, 0.06), "ty_emi_warm", bucket="raw")
    for sy_off, fw in ((+3.65, 4.8), (-3.65, 4.8)):
        b.box((1.85, -12.4 + sy_off, 18.08), (0.36, fw, 3.80), "ty_int_frame_dark", bucket="heavy")
    b.box((1.85, -12.4, 19.30), (0.36, 2.60, 1.35), "ty_int_frame_dark", bucket="heavy")
    b.chamfer_box((5.6, -12.4, 16.37), (2.4, 2.8, 0.34), cut=0.28, mat="ty_hull_gunmetal", bucket="heavy")
    b.chamfer_box((9.5, -12.4, 16.24), (4.2, 4.2, 0.09), cut=0.65, mat="ty_hull_gunmetal", bucket="mech")
    b.ring((9.5, -12.4, 16.29), 1.98, 1.88, 0.024, "ty_emi_cyan", segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8))

    # ==================================================================
    # 5. AFT ARMORED REACTOR DECKHOUSE + OPEN GRATED SUB-FLOOR CONDUIT TRENCH!
    #    Interior cavity: X in [-48.5, -24.0], Y in [-8.8, +8.8], Z in [+10.40, +16.60]
    #    Open Recessed Floor Conduit Trench: Y in [-1.75, +1.75], Z in [+9.82, +10.40]!
    # ==================================================================
    for side in (-1.0, 1.0):
        r_wall = [
            [(-23.5, side * 9.0, 10.4), (-23.5, side * 12.2, 10.4), (-23.5, side * 10.2, 16.8), (-23.5, side * 9.0, 16.8)],
            [(-49.5, side * 9.0, 10.4), (-49.5, side * 12.0, 10.4), (-49.5, side * 10.0, 16.6), (-49.5, side * 9.0, 16.6)],
        ]
        if side < 0:
            r_wall = [list(reversed(s)) for s in r_wall]
        b.loft_sections(r_wall, mat="ty_hull_gunmetal", bucket="heavy")
        b.chamfer_box((-36.5, side * 11.1, 13.6), (22.0, 0.55, 4.2), cut=0.25, mat="ty_hull_ceramic_white", bucket="plate",
                      rot=(side * math.radians(-16.0), 0.0, 0.0))
        b.box((-36.5, side * 11.55, 12.4), (18.0, 0.14, 0.45), "ty_hull_accent_amber", bucket="fine",
              rot=(side * math.radians(-16.0), 0.0, 0.0))
        # Upper Reactor Mezzanine Catwalk Slabs (Z = +13.52 .. +13.66 — weathered slate trim, ZERO toy orange!)
        b.box((-36.5, side * 6.95, 13.54), (23.8, 3.70, 0.20), "ty_floor_deck_tile", bucket="heavy")
        b.box((-36.5, side * 5.12, 13.56), (23.8, 0.16, 0.24), "ty_hull_slate", bucket="mech")
        for px in (-45.0, -39.0, -33.0, -27.0):
            b.tube((px, side * 8.65, 10.55), (px, side * 8.65, 16.45), 0.12, "ty_pipe_power_amber", segs=14)
            b.tube((px + 0.42, side * 8.65, 10.55), (px + 0.42, side * 8.65, 16.45), 0.11, "ty_pipe_coolant_cyan", segs=14)

    # Sculpted Tapered Faceted Reactor Cathedral Roof Carapace (Z = +16.65 .. +18.25)
    react_roof = [
        [(-23.2, -10.2, 16.65), (-23.2, +10.2, 16.65), (-23.2, +7.6, 18.10), (-23.2, -7.6, 18.10)],
        [(-36.5, -10.2, 16.65), (-36.5, +10.2, 16.65), (-36.5, +7.8, 18.20), (-36.5, -7.8, 18.20)],
        [(-49.8, -10.0, 16.55), (-49.8, +10.0, 16.55), (-49.8, +7.2, 17.80), (-49.8, -7.2, 17.80)],
    ]
    b.loft_sections(react_roof, mat="ty_hull_gunmetal", bucket="heavy")
    for side in (-1.0, 1.0):
        b.chamfer_box((-36.5, side * 4.2, 18.26), (21.0, 5.2, 0.36), cut=0.38, mat="ty_hull_ceramic_white", bucket="plate")
        b.box((-36.5, side * 7.1, 18.16), (18.5, 0.45, 0.16), "ty_hull_accent_amber", bucket="fine")
    b.ring((-38.5, 0.0, 18.42), 4.0, 2.7, 0.72, "ty_hull_gunmetal", segs=8, bucket="heavy")

    # Reactor Cathedral Fore & Aft Bulkheads + Forward Cross-Catwalk
    b.box((-49.0, 0.0, 13.55), (0.85, 18.8, 6.40), "ty_int_frame_dark", bucket="heavy")
    for side in (-1.0, 1.0):
        b.box((-23.8, side * 5.2, 13.55), (0.65, 7.6, 6.40), "ty_int_frame_dark", bucket="heavy")
    b.box((-23.8, 0.0, 15.00), (0.65, 3.0, 3.50), "ty_int_frame_dark", bucket="heavy")
    b.box((-25.6, 0.0, 13.54), (3.2, 10.6, 0.20), "ty_floor_deck_tile", bucket="heavy")
    for rx in (-46.0, -41.0, -36.0, -31.0, -26.0):
        b.box((rx, 0.0, 16.42), (0.55, 17.8, 0.42), "ty_hull_gunmetal", bucket="heavy")
        b.box((rx, 0.0, 16.18), (0.22, 13.2, 0.08), "ty_emi_warm", bucket="raw")

    # OPEN GRATED CENTRAL SUB-FLOOR CONDUIT TRENCH DOWN THE ENTIRE REACTOR CATHEDRAL FLOOR!
    # Split main deck slabs (|Y| >= 1.75 m, top Z = +10.40 m) framing a deep physicalized open conduit trough!
    for side in (-1.0, 1.0):
        b.box((-36.5, side * 5.38, 10.30), (25.2, 7.25, 0.20), "ty_floor_deck_tile", bucket="heavy")
        # Beveled steel trench curb rails + subtle weathered industrial ochre edge strip
        b.box((-36.5, side * 1.78, 10.38), (24.4, 0.16, 0.10), "ty_hull_slate", bucket="mech")
        b.box((-36.5, side * 1.94, 10.41), (24.0, 0.10, 0.03), "ty_hazard_yellow", bucket="fine")
        # Heavy recessed trench side walls dropping down to Z = +9.82 m!
        b.box((-36.5, side * 1.74, 10.08), (24.8, 0.10, 0.56), "ty_int_frame_dark", bucket="heavy")
        # Physicalized glowing power & cryo-coolant main bus pipes running along the sunken trench floor!
        b.tube((-47.5, side * 0.95, 10.04), (-25.0, side * 0.95, 10.04), 0.14, "ty_pipe_power_amber", segs=14)
        b.tube((-47.5, side * 0.45, 10.02), (-25.0, side * 0.45, 10.02), 0.12, "ty_pipe_coolant_cyan", segs=14)
        # Subtle recessed conduit trench maintenance light rails shining cleanly up through the open grates!
        b.box((-36.5, side * 1.48, 10.16), (22.5, 0.08, 0.06), "ty_emi_amber" if side > 0 else "ty_emi_cyan", bucket="raw")
    # Dark carbon recessed trench floor plate (Z = +9.82 m — strictly above hangar ceiling Z = 9.50!)
    b.box((-36.5, 0.0, 9.82), (25.2, 3.60, 0.10), "ty_armor_carbon", bucket="heavy")
    # Heavy transverse structural steel grating support joists & open perforated floor grate bars at Z = +10.39 m!
    for jx in range(-47, -24, 2):
        b.box((float(jx), 0.0, 10.28), (0.14, 3.45, 0.16), "ty_int_frame_dark", bucket="mech")
    # Crisp physical open-slot deck grating bars spanning the central trench so glowing conduits shine right through!
    for gy_i in range(-7, 8):
        gy = gy_i * 0.22
        b.box((-36.5, gy, 10.385), (23.6, 0.055, 0.03), "ty_floor_grate", bucket="fine")
    for gx_i in range(48):
        gx = -47.6 + gx_i * 0.48
        b.box((gx, 0.0, 10.375), (0.045, 3.36, 0.028), "ty_hull_gunmetal", bucket="fine")

    return b.finish(mats)


# ---------------------------------------------------------------------------
# Assemble Complete Bastion V5.5 Fleet Carrier (Sculpted Hull + Instanced Kit!)
# ---------------------------------------------------------------------------
def build_bastion_v5_scene(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material] | None = None,
    kit_cache: dict[str, bpy.types.Mesh] | None = None,
    export_glb: bool = True,
) -> tuple[list[bpy.types.Object], dict[str, Any]]:
    """Assembles the complete Bastion V5.5 Fleet Carrier inside `scene`, optionally exporting GLB + report."""
    if mats is None:
        mats = build_tessel_yards_materials(livery="standard", wear=0.14)
    mats = build_bastion_registry_material(mats)
    if kit_cache is None:
        kit_cache = {}

    objs: list[bpy.types.Object] = []

    # 1. Monumental Sculpted Capital Carrier Hull
    hull_obj = _build_bastion_exterior_hull(mats)
    objs.append(hull_obj)

    def place(pid: str, pos, rot_deg=(0.0, 0.0, 0.0), scale=1.0, name=None):
        return _spawn_kit(scene, kit_cache, mats, pid, pos, rot_deg, scale, name=name, out_list=objs)

    # ==================================================================
    # 2. MONUMENTAL CAPITAL EXTERIOR HARDWARE FROM TESSEL YARDS KIT
    # ==================================================================
    for side, tag in ((+1.0, "port"), (-1.0, "stbd")):
        # TIERED STACKED 6-DRIVE CAPITAL PROPULSION (4 UPPER FLANK + 2 MASSIVE DEEP VENTRAL KEEL DRIVES!)
        place("ty_ext_main_thruster_pod", (-65.0, side * 17.2,  4.6), (0, 0, 0), scale=4.85, name=f"bastion_eng_up_{tag}")
        place("ty_ext_main_thruster_pod", (-61.5, side * 26.8,  1.6), (0, 0, 0), scale=4.70, name=f"bastion_eng_out_{tag}")
        place("ty_ext_main_thruster_pod", (-60.5, side *  7.2, -9.4), (0, 0, 0), scale=4.95, name=f"bastion_eng_keel_{tag}")

        # Massive Supersonic Flank Intake Cowls seated cleanly proud onto wing shoulder!
        place("ty_ext_intake_scoop_cowl", (-16.0, side * 26.4, 9.95), (-side * 13.0, 0, 0), scale=3.65, name=f"bastion_intake_{tag}")

        # Massive Recessed Flank Thermal Radiator Fin Trenches
        for ri, rx in enumerate((-15.0, -27.0, -39.0)):
            place("ty_ext_radiator_fin_bank", (rx, side * 28.4, 9.25), (-side * 13.0, 0, 0), scale=3.35, name=f"bastion_rad_{ri}_{tag}")

        # Heavy Naval Super-Firing Prow, Broadside & Deep-Keel Twin-Barrel Railgun Turrets!
        place("ty_ext_dorsal_turret_housing", (56.0,  side * 15.4, 11.40), (0, 0, 0),   scale=3.25, name=f"bastion_turret_prow_{tag}")
        place("ty_ext_dorsal_turret_housing", (12.0,  side * 26.8, 10.30), (0, 0, 0),   scale=3.20, name=f"bastion_turret_mid_{tag}")
        place("ty_ext_dorsal_turret_housing", (-26.0, side * 29.8,  9.40), (0, 0, 0),   scale=3.05, name=f"bastion_turret_aft_{tag}")
        place("ty_ext_dorsal_turret_housing", (20.0,  side *  6.4, -11.15), (180, 0, 0), scale=2.95, name=f"bastion_turret_ventral_{tag}")

        # Forward Overhanging Prow Spinal Heavy Railguns & Bow Targeting Sensor Arrays
        place("ty_ext_gimbal_autocannon", (75.0, side * 14.5, 1.05), (0, 0, 0), scale=3.65, name=f"bastion_bow_gun_{tag}")
        place("ty_ext_sensor_nose_array", (79.5, side * 12.6, 3.65), (0, 0, 0), scale=2.70, name=f"bastion_prow_sensor_{tag}")

        # Lateral Capital Docking Collars (facing port +Y / stbd -Y cleanly!)
        place("ty_ext_airlock_docking_collar", (34.0, side * 25.4, 4.4), (-90.0 if side > 0 else 90.0, 0, 0),
              scale=2.25, name=f"bastion_dock_{tag}")

        # Swept Wingtip Antennas & RCS Thruster Quads
        place("ty_ext_nav_strobe_and_antenna", (-36.0, side * 36.8, 7.2), (0, 0, 0), scale=3.10, name=f"bastion_wing_ant_{tag}")
        place("ty_ext_rcs_thruster_quad", (66.0, side * 17.5, 8.6), (side * -14.0, 8.0, 0), scale=2.85, name=f"bastion_rcs_fwd_{tag}")
        place("ty_ext_rcs_thruster_quad", (-46.0, side * 33.4, 7.2), (side * -12.0, 0, 0), scale=2.85, name=f"bastion_rcs_aft_{tag}")

        # Sleek Retracted/Stowed Capital Landing Skid Bays flush against the Deep Reactor Keel!
        for ltag, gx in (("fwd", 30.0), ("mid", -8.0), ("aft", -40.0)):
            place("ty_ext_landing_gear_strut", (gx, side * 8.6, -11.55), (0, 0, 90), scale=1.55, name=f"bastion_gear_{ltag}_{tag}")

    # Central Aft Super-Firing Turret + Port Asymmetric Sponson Turret + Starboard Conning Island CIWS Turrets & Mast!
    place("ty_ext_dorsal_turret_housing", (-38.5,   0.0, 18.55), (0, 0, 0), scale=3.35, name="bastion_turret_stern_spine")
    place("ty_ext_dorsal_turret_housing", (-11.0, +21.5, 14.05), (0, 0, 0), scale=2.65, name="bastion_turret_port_sponson")
    place("ty_ext_dorsal_turret_housing", (-17.5, -14.8, 22.85), (0, 0, 0), scale=2.15, name="bastion_turret_island_aft")
    place("ty_ext_dorsal_turret_housing", ( +3.0, -23.0, 16.50), (0, 0, 0), scale=1.95, name="bastion_turret_island_ciws")
    place("ty_ext_nav_strobe_and_antenna", (-8.5, -14.8, 25.4),  (0, 0, 0), scale=3.40, name="bastion_island_ant")

    # ==================================================================
    # 3. THROUGH-DECK CATHEDRAL FIGHTER HANGAR BAY (Z = 0.00 m, X = -54..+48)
    # ==================================================================
    for bx in (-36.0, -12.0, +12.0, +36.0):
        for cy in (-3.2, +3.2):
            place("ty_sys_cargo_mag_grid_2m", (bx, cy, 0.0), (0, 0, 0), scale=2.25, name=f"bastion_pad_{bx}_{cy}")

    for hx in range(-44, 45, 8):
        place("ty_int_railing_safety_2m", (float(hx), +7.75, 4.62), (0, 0, 0),   scale=(3.9, 1.2, 1.15))
        place("ty_int_railing_safety_2m", (float(hx), -7.75, 4.62), (0, 0, 180), scale=(3.9, 1.2, 1.15))
        place("ty_int_wall_ribbed_2m",    (float(hx), +9.35, 0.0),  (0, 0, 0),   scale=(3.8, 1.2, 1.75))
        place("ty_int_wall_ribbed_2m",    (float(hx), -9.35, 0.0),  (0, 0, 180), scale=(3.8, 1.2, 1.75))
        place("ty_sys_conduit_power_run_2m",   (float(hx), +9.20, 3.65), (0, 0, 0),   scale=(3.8, 1.4, 1.4))
        place("ty_sys_conduit_coolant_run_2m", (float(hx), -9.20, 3.65), (0, 0, 180), scale=(3.8, 1.4, 1.4))

    for jx in (-24.0, 0.0, +24.0):
        place("ty_sys_conduit_junction_box", (jx, +9.15, 1.35), (0, 0, 0),   scale=1.35, name=f"bastion_hangar_jbox_p_{jx}")
        place("ty_sys_conduit_junction_box", (jx, -9.15, 1.35), (0, 0, 180), scale=1.35, name=f"bastion_hangar_jbox_s_{jx}")

    # ==================================================================
    # 4. STARBOARD CONNING TOWER CAPITAL BRIDGE & TACTICAL CIC
    #    (X = +1.8..+16.4, Y = -12.4, Z = +16.20 m!)
    # ==================================================================
    place("ty_int_bulkhead_door_frame_2m", (1.95, -12.4, 16.20), (0, 0, 0), scale=1.18, name="bastion_bridge_door")
    for gx in (3.6, 12.6):
        place("ty_int_floor_grate_conduit_2m", (gx, -12.4, 16.20), (0, 0, 0), scale=(1.15, 1.25, 1.0))

    place("ty_bridge_holo_nav_table", (9.50, -12.4, 16.28), (0, 0, 0), scale=1.35, name="bastion_bridge_holo_table")
    place("ty_cockpit_pilot_seat",    (5.60, -12.4, 16.54), (0, 0, -90), scale=1.10, name="bastion_captain_seat")

    # Primary Forward Helm / Pilot Console (facing +X straight out over the 64m overhanging bow!)
    place("ty_cockpit_pilot_seat",         (13.35, -12.4, 16.20), (0, 0, -90), scale=1.06, name="bastion_helm_seat")
    place("ty_cockpit_hotas_and_throttle", (13.60, -12.4, 16.20), (0, 0, -90), scale=1.06, name="bastion_helm_hotas")
    place("ty_cockpit_mfd_console_wrap",   (14.18, -12.4, 16.20), (0, 0, -90), scale=1.10, name="bastion_helm_mfd")
    place("ty_cockpit_overhead_breakers",  (13.95, -12.4, 18.45), (0, 0, -90), scale=1.15, name="bastion_helm_overhead")

    # Inboard Port Flight Control / Air-Boss Station (overlooking flight deck & bow directly!)
    place("ty_cockpit_pilot_seat",         (11.95, -9.25, 16.20), (0, 0, -106), scale=1.04, name="bastion_atc_seat")
    place("ty_cockpit_hotas_and_throttle", (12.16, -9.32, 16.20), (0, 0, -106), scale=1.04, name="bastion_atc_hotas")
    place("ty_cockpit_mfd_console_wrap",   (12.74, -9.50, 16.20), (0, 0, -106), scale=1.06, name="bastion_atc_mfd")

    # Outboard Starboard Weapons / Gunnery Officer Station
    place("ty_cockpit_pilot_seat",         (11.95, -15.55, 16.20), (0, 0, -74), scale=1.04, name="bastion_weap_seat")
    place("ty_cockpit_hotas_and_throttle", (12.16, -15.48, 16.20), (0, 0, -74), scale=1.04, name="bastion_weap_hotas")
    place("ty_cockpit_mfd_console_wrap",   (12.74, -15.30, 16.20), (0, 0, -74), scale=1.06, name="bastion_weap_mfd")

    # Flanking Rear CIC Tactical Consoles + Aft Avionics Blade Racks + Interactive Relay Junction Box!
    place("ty_cockpit_pilot_seat",         (7.80, -8.35, 16.20),  (0, 0, -110), scale=1.0, name="bastion_cic_seat_p")
    place("ty_cockpit_mfd_console_wrap",   (8.52, -8.62, 16.20),  (0, 0, -110), scale=1.0, name="bastion_cic_mfd_p")
    place("ty_cockpit_pilot_seat",         (7.80, -16.45, 16.20), (0, 0, -70),  scale=1.0, name="bastion_cic_seat_s")
    place("ty_cockpit_mfd_console_wrap",   (8.52, -16.18, 16.20), (0, 0, -70),  scale=1.0, name="bastion_cic_mfd_s")
    place("ty_sys_avionics_blade_rack",    (2.55, -9.35, 16.20),  (0, 0, 90),   scale=1.15, name="bastion_bridge_avionics_p")
    place("ty_sys_avionics_blade_rack",    (2.55, -15.45, 16.20), (0, 0, 90),   scale=1.15, name="bastion_bridge_avionics_s")
    place("ty_sys_conduit_junction_box",   (2.45, -17.20, 17.35), (0, 0, 90),   scale=1.12, name="bastion_jbox_bridge")

    # ==================================================================
    # 5. CAPITAL ENGINEERING & REACTOR DRIVE CATHEDRAL (X = -48.5..-24.0, Z = +10.40..+16.60)
    #    Features the dramatic open grated central sub-floor conduit trench!
    # ==================================================================
    place("ty_int_bulkhead_door_frame_2m", (-23.8, 0.0, 10.40), (0, 0, 0), scale=1.15, name="bastion_reactor_door")

    # MONUMENTAL CAPITAL JUMP DRIVE CORE (scaled 2.15x -> 4.2m tall spinning quantum containment spire!)
    place("ty_sys_jump_drive_core", (-43.2, 0.0, 10.40), (0, 0, 90), scale=2.15, name="bastion_capital_jump_core")
    for ay in (-5.8, -2.0, +2.0, +5.8):
        place("ty_int_wall_ribbed_2m", (-48.45, ay, 10.40), (0, 0, 90), scale=(1.8, 1.0, 1.25))
        place("ty_int_wall_ribbed_2m", (-48.45, ay, 13.62), (0, 0, 90), scale=(1.8, 1.0, 1.12))
    for cy in (-4.0, 0.0, +4.0):
        place("ty_sys_conduit_power_run_2m",   (-48.40, cy, 13.25), (0, 0, 90), scale=(2.0, 1.3, 1.3))
        place("ty_sys_conduit_coolant_run_2m", (-48.40, cy, 15.30), (0, 0, 90), scale=(2.0, 1.3, 1.3))

    # TWIN CAPITAL ENGINE ROOM DRIVE MANIFOLDS (scaled 1.42x facing inward!)
    place("ty_sys_engine_room_manifold", (-38.8, +5.55, 10.40), (0, 0, 0),   scale=1.42, name="bastion_eng_manifold_port")
    place("ty_sys_engine_room_manifold", (-38.8, -5.55, 10.40), (0, 0, 180), scale=1.42, name="bastion_eng_manifold_stbd")

    # FULL PHYSICALIZED CAPITAL COMPONENT BAY GALLERIES
    port_bays = [
        (-34.2, "ty_sys_power_plant_bay", "bastion_pwr_p1"),
        (-32.2, "ty_sys_power_plant_bay", "bastion_pwr_p2"),
        (-30.2, "ty_sys_cooler_unit_bay", "bastion_clr_p"),
        (-28.2, "ty_sys_capacitor_bank_bay", "bastion_cap_p"),
    ]
    stbd_bays = [
        (-34.2, "ty_sys_power_plant_bay", "bastion_pwr_s1"),
        (-32.2, "ty_sys_shield_generator_bay", "bastion_shd_s"),
        (-30.2, "ty_sys_cooler_unit_bay", "bastion_clr_s"),
        (-28.2, "ty_sys_life_support_unit", "bastion_ls_s"),
    ]
    for bx, pid, bname in port_bays:
        place(pid, (bx, +7.65, 10.40), (0, 0, 0),   scale=1.32, name=bname)
    for bx, pid, bname in stbd_bays:
        place(pid, (bx, -7.65, 10.40), (0, 0, 180), scale=1.32, name=bname)

    for cx in (-45.0, -41.0, -37.0, -33.0, -29.0):
        place("ty_sys_conduit_power_run_2m",   (cx, +8.50, 12.95), (0, 0, 0),   scale=(2.0, 1.35, 1.35))
        place("ty_sys_conduit_coolant_run_2m", (cx, +8.50, 15.80), (0, 0, 0),   scale=(2.0, 1.35, 1.35))
        place("ty_sys_conduit_power_run_2m",   (cx, -8.50, 12.95), (0, 0, 180), scale=(2.0, 1.35, 1.35))
        place("ty_sys_conduit_coolant_run_2m", (cx, -8.50, 15.80), (0, 0, 180), scale=(2.0, 1.35, 1.35))
    place("ty_sys_conduit_junction_box", (-35.8, +8.35, 11.65), (0, 0, 0),   scale=1.25, name="bastion_jbox_reactor_p")
    place("ty_sys_conduit_junction_box", (-35.8, -8.35, 11.65), (0, 0, 180), scale=1.25, name="bastion_jbox_reactor_s")

    place("ty_int_stairs_deck_flight_3m", (-28.6, +4.35, 10.40), (0, 0, 0), scale=(1.05, 1.08, 3.22 / 2.60), name="bastion_eng_stairs_p")
    place("ty_int_stairs_deck_flight_3m", (-28.6, -4.35, 10.40), (0, 0, 0), scale=(1.05, 1.08, 3.22 / 2.60), name="bastion_eng_stairs_s")
    for mx in (-46.0, -42.0, -38.0, -34.0, -30.0):
        place("ty_int_railing_safety_2m", (mx, +5.20, 13.64), (0, 0, 0),   scale=(2.0, 1.1, 1.1))
        place("ty_int_railing_safety_2m", (mx, -5.20, 13.64), (0, 0, 180), scale=(2.0, 1.1, 1.1))
        place("ty_int_wall_ribbed_2m",    (mx, +8.55, 13.64), (0, 0, 0),   scale=(2.0, 1.1, 1.12))
        place("ty_int_wall_ribbed_2m",    (mx, -8.55, 13.64), (0, 0, 180), scale=(2.0, 1.1, 1.12))
    place("ty_int_railing_safety_2m", (-27.1, 0.0, 13.64), (0, 0, -90), scale=(2.6, 1.1, 1.1))

    # ==================================================================
    # 6. COMPUTE BOUNDS, EXPORT GLB & WRITE GAMEPLAY REPORT JSON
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
        os.makedirs(BASTION_OUT_DIR, exist_ok=True)
        export_objs_glb(objs, BASTION_GLB_PATH)
        glb_info = inspect_glb_materials(BASTION_GLB_PATH)

    report = {
        "name": "bastion_v5",
        "display_name": "Bastion V5.5",
        "serves_classes": ["bastion", "citadel"],
        "manufacturer": "Tessel Yards",
        "hull_registry": "BASTION // CVN-01",
        "class": "carrier",
        "role": "Heavy Escort / Fleet Capital Carrier",
        "triangles": total_tris,
        "object_count": len(objs),
        "kit_parts_used": sorted(kit_cache.keys()),
        "materials": sorted(all_mat_names),
        "glb": os.path.basename(BASTION_GLB_PATH),
        "glb_verification": glb_info,
        "length": length,
        "width": width,
        "height": height,
        "gear_m": 13.20,
        "bounds": {
            "f": [round(bmin[0], 2), round(bmax[0], 2)],
            "r": [round(bmin[1], 2), round(bmax[1], 2)],
            "u": [round(bmin[2], 2), round(bmax[2], 2)],
        },
        "hull_box": {
            "middle": [round((bmin[0] + bmax[0]) * 0.5, 2), 0.0, round((bmin[2] + bmax[2]) * 0.5, 2)],
            "half": [round(length * 0.5, 2), round(width * 0.5, 2), round(height * 0.5, 2)],
        },
        "decks": {
            "A_hangar": 0.0,
            "M_catwalk": 4.62,
            "B_reactor_hall": 10.40,
            "C_reactor_mezzanine": 13.64,
            "D_bridge": 16.20,
        },
        "seat": {"f": 13.35, "r": -12.40, "u": 16.20},
        "pilot_eye": {"f": 13.25, "r": -12.40, "u": 17.62},
        "stand_by_seat": {"f": 12.10, "r": -12.40, "u": 16.20},
        "rooms": [
            {"name": "hangar", "label": "THROUGH-DECK FIGHTER HANGAR", "box": {"f": [-54.0, 48.0], "r": [-9.5, 9.5], "u": [0.0, 9.5]}},
            {"name": "engineering", "label": "CAPITAL REACTOR & DRIVE CATHEDRAL", "box": {"f": [-48.5, -24.0], "r": [-8.8, 8.8], "u": [10.4, 16.6]}},
            {"name": "bridge", "label": "STARBOARD CONNING TOWER COMMAND BRIDGE", "box": {"f": [1.8, 16.4], "r": [-18.5, -6.3], "u": [16.2, 20.0]}},
        ],
        "deck_openings": [
            {"name": "bow", "use": "launch", "centre": [48.0, 0.0, 4.5], "normal": [1.0, 0.0, 0.0]},
            {"name": "stern", "use": "recovery", "centre": [-54.0, 0.0, 4.5], "normal": [-1.0, 0.0, 0.0]},
        ],
        "fighter_bays": [
            {"name": "bay_1", "point": [-36.0, -3.2, 0.0], "nose": [1.0, 0.0, 0.0], "launch_path": [[-36.0, 0.0, 2.5], [48.0, 0.0, 3.5], [84.0, 0.0, 3.5]]},
            {"name": "bay_2", "point": [-36.0, +3.2, 0.0], "nose": [1.0, 0.0, 0.0], "launch_path": [[-36.0, 0.0, 2.5], [48.0, 0.0, 3.5], [84.0, 0.0, 3.5]]},
            {"name": "bay_3", "point": [-12.0, -3.2, 0.0], "nose": [1.0, 0.0, 0.0], "launch_path": [[-12.0, 0.0, 2.5], [48.0, 0.0, 3.5], [84.0, 0.0, 3.5]]},
            {"name": "bay_4", "point": [-12.0, +3.2, 0.0], "nose": [1.0, 0.0, 0.0], "launch_path": [[-12.0, 0.0, 2.5], [48.0, 0.0, 3.5], [84.0, 0.0, 3.5]]},
            {"name": "bay_5", "point": [+12.0, -3.2, 0.0], "nose": [1.0, 0.0, 0.0], "launch_path": [[+12.0, 0.0, 2.5], [48.0, 0.0, 3.5], [84.0, 0.0, 3.5]]},
            {"name": "bay_6", "point": [+12.0, +3.2, 0.0], "nose": [1.0, 0.0, 0.0], "launch_path": [[+12.0, 0.0, 2.5], [48.0, 0.0, 3.5], [84.0, 0.0, 3.5]]},
            {"name": "bay_7", "point": [+36.0, -3.2, 0.0], "nose": [1.0, 0.0, 0.0], "launch_path": [[+36.0, 0.0, 2.5], [48.0, 0.0, 3.5], [84.0, 0.0, 3.5]]},
            {"name": "bay_8", "point": [+36.0, +3.2, 0.0], "nose": [1.0, 0.0, 0.0], "launch_path": [[+36.0, 0.0, 2.5], [48.0, 0.0, 3.5], [84.0, 0.0, 3.5]]},
        ],
        "stations": [
            {"name": "pilot", "role": "pilot", "seat": {"f": 13.35, "r": -12.40, "u": 16.20}, "stand": {"f": 12.10, "r": -12.40, "u": 16.20}, "faces": [1.0, 0.0, 0.0]},
            {"name": "captain", "role": "captain", "seat": {"f": 5.60, "r": -12.40, "u": 16.54}, "stand": {"f": 6.80, "r": -12.40, "u": 16.20}, "faces": [1.0, 0.0, 0.0]},
            {"name": "flight_control", "role": "engineer", "seat": {"f": 11.95, "r": -9.25, "u": 16.20}, "stand": {"f": 10.90, "r": -9.80, "u": 16.20}, "faces": [0.96, -0.28, 0.0]},
            {"name": "weapons", "role": "gunner", "seat": {"f": 11.95, "r": -15.55, "u": 16.20}, "stand": {"f": 10.90, "r": -15.00, "u": 16.20}, "faces": [0.96, 0.28, 0.0]},
            {"name": "engineer_port", "role": "engineer", "seat": {"f": -38.8, "r": 3.8, "u": 10.40}, "stand": {"f": -38.8, "r": 3.8, "u": 10.40}, "faces": [0.0, 1.0, 0.0]},
            {"name": "engineer_stbd", "role": "engineer", "seat": {"f": -38.8, "r": -3.8, "u": 10.40}, "stand": {"f": -38.8, "r": -3.8, "u": 10.40}, "faces": [0.0, -1.0, 0.0]},
        ],
        "components": [
            {"name": "power_plant", "kind": "power_plant", "point": [-34.2, 7.65, 11.6], "stand": {"f": -34.2, "r": 6.2, "u": 10.40}, "size": [1.64, 0.98, 2.48]},
            {"name": "power_plant_2", "kind": "power_plant", "point": [-32.2, 7.65, 11.6], "stand": {"f": -32.2, "r": 6.2, "u": 10.40}, "size": [1.64, 0.98, 2.48]},
            {"name": "power_plant_3", "kind": "power_plant", "point": [-34.2, -7.65, 11.6], "stand": {"f": -34.2, "r": -6.2, "u": 10.40}, "size": [1.64, 0.98, 2.48]},
            {"name": "shield_generator", "kind": "shield", "point": [-32.2, -7.65, 11.6], "stand": {"f": -32.2, "r": -6.2, "u": 10.40}, "size": [1.64, 0.96, 2.48]},
            {"name": "cooler", "kind": "cooler", "point": [-30.2, 7.65, 11.6], "stand": {"f": -30.2, "r": 6.2, "u": 10.40}, "size": [1.64, 0.95, 2.48]},
            {"name": "capacitor", "kind": "capacitor", "point": [-28.2, 7.65, 11.6], "stand": {"f": -28.2, "r": 6.2, "u": 10.40}, "size": [1.64, 0.92, 2.48]},
            {"name": "life_support", "kind": "life_support", "point": [-28.2, -7.65, 11.6], "stand": {"f": -28.2, "r": -6.2, "u": 10.40}, "size": [1.64, 0.92, 2.48]},
            {"name": "engine_port", "kind": "engine", "point": [-38.8, 5.55, 12.0], "stand": {"f": -38.8, "r": 3.8, "u": 10.40}, "size": [4.0, 2.5, 3.6]},
            {"name": "engine_stbd", "kind": "engine", "point": [-38.8, -5.55, 12.0], "stand": {"f": -38.8, "r": -3.8, "u": 10.40}, "size": [4.0, 2.5, 3.6]},
            {"name": "jump_drive", "kind": "jump_drive", "point": [-43.2, 0.0, 12.4], "stand": {"f": -40.5, "r": 0.0, "u": 10.40}, "size": [2.8, 2.5, 4.2]},
            {"name": "avionics", "kind": "avionics", "point": [2.55, -9.35, 17.3], "stand": {"f": 3.8, "r": -9.35, "u": 16.20}, "size": [1.42, 0.84, 2.16]},
            {"name": "fuel_tank", "kind": "fuel_tank", "point": [-44.5, 6.2, 11.8], "stand": {"f": -43.0, "r": 4.8, "u": 10.40}, "size": [2.0, 1.5, 2.8]},
        ],
        "conduits": [
            {"from": "power_plant", "to": "engine_port", "junction": {"point": [-35.8, 8.35, 11.65], "stand": {"f": -35.8, "r": 6.8, "u": 10.40}}},
            {"from": "power_plant_3", "to": "engine_stbd", "junction": {"point": [-35.8, -8.35, 11.65], "stand": {"f": -35.8, "r": -6.8, "u": 10.40}}},
            {"from": "power_plant", "to": "avionics", "junction": {"point": [2.45, -17.20, 17.35], "stand": {"f": 3.6, "r": -16.2, "u": 16.20}}},
            {"from": "power_plant_2", "to": "capacitor", "junction": {"point": [0.0, 9.15, 1.35], "stand": {"f": 0.0, "r": 7.8, "u": 0.0}}},
            {"from": "power_plant_3", "to": "shield_generator", "junction": {"point": [0.0, -9.15, 1.35], "stand": {"f": 0.0, "r": -7.8, "u": 0.0}}},
        ],
        "turrets": [
            {"name": "prow_port", "mount": [56.0, 15.4, 11.40], "up": [0.0, 0.0, 1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "weapons"},
            {"name": "prow_stbd", "mount": [56.0, -15.4, 11.40], "up": [0.0, 0.0, 1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "weapons"},
            {"name": "mid_port", "mount": [12.0, 26.8, 10.30], "up": [0.0, 0.0, 1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "weapons"},
            {"name": "mid_stbd", "mount": [12.0, -26.8, 10.30], "up": [0.0, 0.0, 1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "weapons"},
            {"name": "aft_port", "mount": [-26.0, 29.8, 9.40], "up": [0.0, 0.0, 1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "weapons"},
            {"name": "aft_stbd", "mount": [-26.0, -29.8, 9.40], "up": [0.0, 0.0, 1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "weapons"},
            {"name": "stern_spine", "mount": [-38.5, 0.0, 18.55], "up": [0.0, 0.0, 1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "weapons"},
            {"name": "port_sponson", "mount": [-11.0, 21.5, 14.05], "up": [0.0, 0.0, 1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "weapons"},
            {"name": "island_pd", "mount": [-17.5, -14.8, 22.85], "up": [0.0, 0.0, 1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "weapons"},
            {"name": "island_ciws", "mount": [3.0, -23.0, 16.50], "up": [0.0, 0.0, 1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "weapons"},
            {"name": "ventral_port", "mount": [20.0, 6.4, -11.15], "up": [0.0, 0.0, -1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "weapons"},
            {"name": "ventral_stbd", "mount": [20.0, -6.4, -11.15], "up": [0.0, 0.0, -1.0], "forward": [1.0, 0.0, 0.0], "gunner_station": "weapons"},
        ],
        "guns": [
            {"name": "bow_spinal_port", "point": [80.2, 14.5, 2.05], "direction": [1.0, 0.0, 0.0]},
            {"name": "bow_spinal_stbd", "point": [80.2, -14.5, 2.05], "direction": [1.0, 0.0, 0.0]},
        ],
        "engine_nozzles": [
            {"name": "main_port_upper", "point": [-72.5, 17.2, 7.6], "direction": [-1.0, 0.0, 0.0], "radius": 3.0},
            {"name": "main_port_outer", "point": [-68.8, 26.8, 4.5], "direction": [-1.0, 0.0, 0.0], "radius": 2.9},
            {"name": "main_port_keel",  "point": [-68.2,  7.2, -6.3], "direction": [-1.0, 0.0, 0.0], "radius": 3.1},
            {"name": "main_stbd_upper", "point": [-72.5, -17.2, 7.6], "direction": [-1.0, 0.0, 0.0], "radius": 3.0},
            {"name": "main_stbd_outer", "point": [-68.8, -26.8, 4.5], "direction": [-1.0, 0.0, 0.0], "radius": 2.9},
            {"name": "main_stbd_keel",  "point": [-68.2,  -7.2, -6.3], "direction": [-1.0, 0.0, 0.0], "radius": 3.1},
        ],
    }

    if export_glb:
        with open(BASTION_REPORT_PATH, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
        print(
            f"[build_bastion_v5] COMPLETE: {length}m L x {width}m W x {height}m H | "
            f"{total_tris:,d} tris | {glb_info.get('material_count', 0)} mats | "
            f"{glb_info.get('file_bytes', 0) // 1024:,d} KB -> {BASTION_GLB_PATH}",
            flush=True,
        )

    return objs, report


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    build_bastion_v5_scene(scene, export_glb=True)


if __name__ == "__main__":
    main()
