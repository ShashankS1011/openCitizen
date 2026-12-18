"""SpaceGame Wave 1A-2 Tier-3 AAA Kharis, Bazaar, Retail, Kitchen, Server & Industrial
`arch_*` Interior Furniture Library (`arch_interior_furniture_kharis.py`).

Replaces the 12-triangle `AddBoxPiece` fallback cubes in `SpaceSite.cpp` for all 12
Kharis, bazaar, retail, kitchen, server, pallet-rack, and industrial `arch_*` interior
ensembles defined in `Tools/sites/city_gen/interior_floorplan_grammar.py` (`PROP_CATALOG`):

  Kharis / Bazaar (4):
    1. arch_kharis_low_table_cushions   (1.75 x 1.35 x 0.65 m) [Smart Object: 4 floor seats]
    2. arch_kharis_spice_rack           (1.90 x 0.62 x 1.95 m)
    3. arch_kharis_water_basin          (4.60 x 3.40 x 0.55 m) [Hero Tier >= 35k tris]
    4. arch_kharis_amphora_cluster      (1.10 x 0.95 x 1.15 m)

  Retail & Kitchen (4):
    5. arch_checkout_pos_counter        (2.40 x 0.88 x 1.05 m) [Smart Object: vendor + 2 customers]
    6. arch_kitchen_counter_compact     (2.10 x 0.68 x 2.10 m) [Smart Object: kitchen prep station]
    7. arch_retail_shelf_aisle          (2.60 x 0.78 x 2.05 m)
    8. arch_window_display_plinth       (1.80 x 0.75 x 1.15 m)

  Server, Stockroom, Terminal & Industrial (5):
    9. arch_stockroom_pallet_rack       (2.60 x 0.92 x 2.40 m)
   10. arch_server_rack_bay             (0.95 x 0.85 x 2.25 m)
   11. arch_wall_terminal_screen        (1.15 x 0.28 x 1.65 m) [Smart Object: kiosk browse]
   12. arch_industrial_parts_rack       (2.80 x 0.88 x 2.45 m)
   13. arch_industrial_gantry_workbench (2.60 x 1.05 x 1.05 m)

Design Guarantees:
  - Uses `MicroBuilder` (and `FrontierMicroBuilder` superset slots when available) +
    `tier3_detail_lib as t3`.
  - Pure-Python importable outside Blender (offline mock-builder CI tests require zero `bpy`).
  - Strict base-centered XY (`x in [-W/2, +W/2]`, `y in [-D/2, +D/2]`), `z_min = 0.000 m`,
    `z_max = H` within ±3% of `PROP_CATALOG` and `prop_interaction_registry.json`.
  - Wall-hugged & counter props orient their interactive front toward `-Y` and wall-back
    toward `+Y` (matching `interior_floorplan_grammar.place_wall_hugged` and Smart Objects).
  - 100% opaque Nanite-safe PBR material slots — ZERO translucent glass or water_basin slots.
"""

from __future__ import annotations

import math
from typing import Any, Callable

try:
    from loc_kit import tier3_detail_lib as t3
except ImportError:
    import tier3_detail_lib as t3  # type: ignore[no-redef]

Vector = t3.Vector


# ===========================================================================
# Exact Canonical Dimensions (Mirrored from interior_floorplan_grammar.PROP_CATALOG)
# ===========================================================================
# Maps part_id -> (width_x_m, depth_y_m, height_z_m, category)
ARCH_KHARIS_SPECS: dict[str, tuple[float, float, float, str]] = {
    "arch_kharis_low_table_cushions":   (1.75, 1.35, 0.65, "seating"),
    "arch_kharis_spice_rack":           (1.90, 0.62, 1.95, "retail"),
    "arch_kharis_water_basin":          (4.60, 3.40, 0.55, "cistern"),
    "arch_kharis_amphora_cluster":      (1.10, 0.95, 1.15, "decor"),
    "arch_checkout_pos_counter":        (2.40, 0.88, 1.05, "counter"),
    "arch_kitchen_counter_compact":     (2.10, 0.68, 2.10, "kitchen"),
    "arch_retail_shelf_aisle":          (2.60, 0.78, 2.05, "retail"),
    "arch_window_display_plinth":       (1.80, 0.75, 1.15, "retail"),
    "arch_stockroom_pallet_rack":       (2.60, 0.92, 2.40, "storage"),
    "arch_server_rack_bay":             (0.95, 0.85, 2.25, "server"),
    "arch_wall_terminal_screen":        (1.15, 0.28, 1.65, "screen"),
    "arch_industrial_parts_rack":       (2.80, 0.88, 2.45, "storage"),
    "arch_industrial_gantry_workbench": (2.60, 1.05, 1.05, "workbench"),
}


# ===========================================================================
# Material Resolution Helpers (Frontier Superset + Base MicroBuilder Fallback)
# ===========================================================================

def _supports_frontier_slots(b: Any) -> bool:
    """Returns True when `b` supports the 38-slot FrontierMicroBuilder superset."""
    valid = getattr(b, "valid_slots", None)
    if valid is not None:
        return "mkf_sandstone" in valid
    cls_name = type(b).__name__.lower()
    if "frontier" in cls_name or "archfurniture" in cls_name:
        return True
    slots = getattr(b, "slots", None)
    if slots and "mkf_sandstone" in slots:
        return True
    return False


def _mat(b: Any, mkf_slot: str, mk_fallback: str) -> str:
    """Selects rich Frontier sandstone/wood/brass/adobe slot when available, else canonical `mk_*`."""
    return mkf_slot if _supports_frontier_slots(b) else mk_fallback


def _kharis_palette(b: Any) -> dict[str, str]:
    """Kharis desert bazaar semantic palette for `tier3_detail_lib` sub-assemblies."""
    return {
        "hull": _mat(b, "mkf_adobe_plaster", "mk_interior_wall"),
        "gunmetal": _mat(b, "mkf_brass_copper", "mk_accent_paint"),
        "frame": _mat(b, "mkf_weathered_wood", "mk_steel_frame"),
        "dark": "mk_steel_dark",
        "chrome": _mat(b, "mkf_brass_copper", "mk_chrome"),
        "brass": _mat(b, "mkf_brass_copper", "mk_accent_paint"),
        "copper": _mat(b, "mkf_brass_copper", "mk_accent_paint"),
        "rubber": _mat(b, "mkf_canvas_tarp", "mk_upholstery"),
        "fabric": _mat(b, "mkf_canvas_tarp", "mk_upholstery"),
        "wood": _mat(b, "mkf_weathered_wood", "mk_interior_wall"),
        "concrete": _mat(b, "mkf_sandstone", "mk_concrete"),
        "grate": "mk_grate",
        "ceramic": _mat(b, "mkf_ceramic_white", "mk_ceramic_tile"),
        "accent": "mk_accent_paint",
        "accent_red": "mk_accent_red",
        "accent_blue": "mk_accent_blue",
        "hazard": "mk_hazard_yellow",
        "emi_cyan": "mk_emissive_cyan",
        "emi_amber": "mk_emissive_amber",
        "emi_warm": "mk_emissive_warm",
        "emi_red": "mk_emissive_red",
        "emi_green": "mk_emissive_cyan",
        "ui_screen": "mk_ui_screen",
        "signage": "mk_signage_plate",
    }


def _retail_palette(b: Any) -> dict[str, str]:
    """Warm wood, ceramic stone, brushed titanium & brass retail/kitchen palette."""
    return {
        "hull": _mat(b, "mkf_ceramic_white", "mk_interior_wall"),
        "gunmetal": "mk_gunmetal",
        "frame": "mk_steel_frame",
        "dark": "mk_steel_dark",
        "chrome": "mk_chrome",
        "brass": _mat(b, "mkf_brass_copper", "mk_accent_paint"),
        "copper": _mat(b, "mkf_brass_copper", "mk_accent_paint"),
        "rubber": "mk_upholstery",
        "fabric": _mat(b, "mkf_canvas_cream", "mk_upholstery"),
        "wood": _mat(b, "mkf_weathered_wood", "mk_interior_wall"),
        "concrete": "mk_concrete",
        "grate": "mk_grate",
        "ceramic": "mk_ceramic_tile",
        "accent": "mk_accent_paint",
        "accent_red": "mk_accent_red",
        "accent_blue": "mk_accent_blue",
        "hazard": "mk_hazard_yellow",
        "emi_cyan": "mk_emissive_cyan",
        "emi_amber": "mk_emissive_amber",
        "emi_warm": "mk_emissive_warm",
        "emi_red": "mk_emissive_red",
        "emi_green": "mk_emissive_cyan",
        "ui_screen": "mk_ui_screen",
        "signage": "mk_signage_plate",
    }


def _industrial_palette(b: Any) -> dict[str, str]:
    """Heavy industrial gunmetal, forged steel, amber/hazard safety & chrome palette."""
    return {
        "hull": "mk_armor_hull",
        "gunmetal": "mk_gunmetal",
        "frame": "mk_steel_frame",
        "dark": "mk_steel_dark",
        "chrome": "mk_chrome",
        "brass": _mat(b, "mkf_brass_copper", "mk_accent_paint"),
        "copper": _mat(b, "mkf_brass_copper", "mk_accent_paint"),
        "rubber": "mk_upholstery",
        "fabric": "mk_upholstery",
        "wood": _mat(b, "mkf_weathered_wood", "mk_interior_wall"),
        "concrete": "mk_concrete",
        "grate": "mk_grate",
        "ceramic": "mk_ceramic_tile",
        "accent": "mk_accent_paint",
        "accent_red": "mk_accent_red",
        "accent_blue": "mk_accent_blue",
        "hazard": "mk_hazard_yellow",
        "emi_cyan": "mk_emissive_cyan",
        "emi_amber": "mk_emissive_amber",
        "emi_warm": "mk_emissive_warm",
        "emi_red": "mk_emissive_red",
        "emi_green": "mk_emissive_cyan",
        "ui_screen": "mk_ui_screen",
        "signage": "mk_signage_plate",
    }


# ===========================================================================
# Reusable Sculpted Craft Sub-Assemblies (Kharis, Retail & Industrial)
# ===========================================================================

def _add_sculpted_amphora(
    b: Any,
    base_pos: tuple[float, float, float],
    height: float,
    belly_r: float,
    *,
    body_mat: str,
    band_mat: str,
    handle_mat: str,
    stopper_mat: str | None = None,
    yaw: float = 0.0,
    tilt_x: float = 0.0,
    segs: int = 28,
    add_handles: bool = True,
    add_stand: bool = False,
) -> None:
    """Classical hand-thrown Kharis terracotta/glazed amphora with cordoning bands & swept handles."""
    bx, by, bz = base_pos
    stand_h = height * 0.14 if add_stand else 0.0
    h = height - stand_h
    r = belly_r

    if add_stand:
        # Forged bronze tripod ring stand
        stand_r = r * 0.68
        b.ring((bx, by, bz + stand_h * 0.85), stand_r, stand_r * 0.82, 0.022, mat=handle_mat, segs=24, bucket="mech")
        for i in range(3):
            a = yaw + i * (2.0 * math.pi / 3.0)
            ca, sa = math.cos(a), math.sin(a)
            p_top = (bx + ca * stand_r * 0.90, by + sa * stand_r * 0.90, bz + stand_h * 0.86)
            p_bot = (bx + ca * stand_r * 1.12, by + sa * stand_r * 1.12, bz + 0.008)
            b.tube(p_bot, p_top, 0.012, mat=handle_mat, segs=10, bucket="smooth")
            b.cylinder((p_bot[0], p_bot[1], bz + 0.010), 0.022, 0.020, mat=handle_mat, segs=12, bucket="mech")

    z0 = bz + stand_h * 0.65 if add_stand else bz
    # 15-point classical turned terracotta profile
    prof = [
        (r * 0.36, 0.000),
        (r * 0.44, h * 0.04),
        (r * 0.40, h * 0.08),
        (r * 0.62, h * 0.20),
        (r * 0.86, h * 0.36),
        (r * 1.00, h * 0.52),
        (r * 0.96, h * 0.64),
        (r * 0.78, h * 0.74),
        (r * 0.42, h * 0.81),
        (r * 0.34, h * 0.87),
        (r * 0.38, h * 0.93),
        (r * 0.52, h * 0.97),
        (r * 0.54, h * 1.00),
        (r * 0.40, h * 1.00),
        (r * 0.28, h * 0.93),
    ]
    b.lathe(prof, center=(bx, by, z0), segs=segs, mat=body_mat, bucket="smooth", rot=(tilt_x, 0.0, yaw), closed=False)

    # Decorative raised cordoning rings around shoulder & waist
    for frac, r_mult, band_h in ((0.50, 1.025, 0.018), (0.67, 0.91, 0.016), (0.86, 0.39, 0.014)):
        br_out = r * r_mult
        b.ring(
            (bx, by, z0 + h * frac),
            br_out,
            max(0.012, br_out - 0.014),
            band_h,
            mat=band_mat,
            segs=segs,
            bucket="smooth",
            rot=(tilt_x, 0.0, yaw),
        )

    # Twin swept curved ear handles
    if add_handles:
        cy, sy = math.cos(yaw), math.sin(yaw)
        for side in (-1.0, 1.0):
            pts = []
            anchors = [
                (side * r * 0.36, h * 0.91),
                (side * r * 0.74, h * 0.92),
                (side * r * 0.96, h * 0.78),
                (side * r * 0.90, h * 0.64),
                (side * r * 0.72, h * 0.60),
            ]
            for lx, lz in anchors:
                px = bx + lx * cy
                py = by + lx * sy
                pts.append(Vector((px, py, z0 + lz)))
            b.sweep_polyline(pts, radius=max(0.010, r * 0.085), ring_segs=10, mat=handle_mat, bucket="smooth")

    # Optional carved cedar/wax bung stopper
    if stopper_mat:
        b.cylinder((bx, by, z0 + h * 0.995), r * 0.26, h * 0.08, mat=stopper_mat, segs=16, bucket="smooth", r_top=r * 0.31)
        b.cylinder((bx, by, z0 + h * 1.045), r * 0.10, h * 0.035, mat=handle_mat, segs=12, bucket="smooth")


def _add_spice_bowl_mound(
    b: Any,
    center: tuple[float, float, float],
    radius: float,
    bowl_h: float,
    *,
    bowl_mat: str,
    spice_mat: str,
    scoop_mat: str,
    add_scoop: bool = True,
    yaw: float = 0.0,
) -> None:
    """Hammered brass/terracotta bazaar spice bowl with heaped conical spice mound & scoop."""
    cx, cy, cz = center
    r = radius
    prof = [
        (r * 0.52, 0.000),
        (r * 0.78, bowl_h * 0.22),
        (r * 0.98, bowl_h * 0.62),
        (r * 1.04, bowl_h * 0.92),
        (r * 0.96, bowl_h * 1.00),
        (r * 0.84, bowl_h * 0.88),
        (r * 0.68, bowl_h * 0.48),
    ]
    b.lathe(prof, center=(cx, cy, cz), segs=22, mat=bowl_mat, bucket="smooth", closed=False)
    # Heaped conical spice mound inside bowl
    mound_h = bowl_h * 0.78
    mound_prof = [
        (r * 0.84, bowl_h * 0.74),
        (r * 0.66, bowl_h * 0.74 + mound_h * 0.38),
        (r * 0.42, bowl_h * 0.74 + mound_h * 0.72),
        (r * 0.18, bowl_h * 0.74 + mound_h * 0.94),
        (r * 0.03, bowl_h * 0.74 + mound_h),
    ]
    b.lathe(mound_prof, center=(cx, cy, cz), segs=20, mat=spice_mat, bucket="smooth", closed=False)
    if add_scoop:
        ca, sa = math.cos(yaw), math.sin(yaw)
        p0 = (cx + ca * r * 0.12, cy + sa * r * 0.12, cz + bowl_h * 0.95)
        p1 = (cx + ca * r * 1.05, cy + sa * r * 1.05, cz + bowl_h * 1.52)
        b.tube(p0, p1, max(0.005, r * 0.045), mat=scoop_mat, segs=8, bucket="smooth")
        b.sphere(p1, max(0.009, r * 0.075), mat=scoop_mat, u_segs=10, v_segs=6, bucket="smooth")


def _add_kharis_brass_lantern(
    b: Any,
    base_center: tuple[float, float, float],
    radius: float,
    height: float,
    *,
    brass_mat: str,
    dark_mat: str,
    glow_mat: str = "mk_emissive_warm",
) -> None:
    """Pierced Moorish/Kharis hammered brass brazier lantern with warm opaque glowing core."""
    cx, cy, cz = base_center
    r = radius
    h = height
    # Stepped octagonal base
    b.cylinder((cx, cy, cz + h * 0.07), r * 0.92, h * 0.14, mat=brass_mat, segs=8, bucket="mech", r_top=r * 0.74)
    # Warm opaque luminous inner core (ZERO glass!)
    b.cylinder((cx, cy, cz + h * 0.42), r * 0.50, h * 0.52, mat=glow_mat, segs=12, bucket="raw")
    # 6 slim vertical brass cage mullions
    for i in range(6):
        a = 2.0 * math.pi * i / 6.0
        px = cx + math.cos(a) * r * 0.68
        py = cy + math.sin(a) * r * 0.68
        b.tube((px, py, cz + h * 0.13), (px, py, cz + h * 0.68), max(0.006, r * 0.08), mat=brass_mat, segs=8, bucket="smooth")
    # Upper pierced crown ring + onion dome finial
    b.ring((cx, cy, cz + h * 0.68), r * 0.84, r * 0.56, h * 0.08, mat=dark_mat, segs=12, bucket="mech")
    dome_prof = [
        (r * 0.82, h * 0.70),
        (r * 0.88, h * 0.77),
        (r * 0.64, h * 0.86),
        (r * 0.24, h * 0.93),
        (r * 0.05, h * 1.00),
    ]
    b.lathe(dome_prof, center=(cx, cy, cz), segs=18, mat=brass_mat, bucket="smooth", closed=False)


def _add_wooden_pallet(
    b: Any,
    base_center: tuple[float, float, float],
    width: float,
    depth: float,
    height: float = 0.13,
    *,
    wood_mat: str,
    nail_mat: str = "mk_steel_dark",
) -> None:
    """Slatted 3-stringer heavy warehouse pallet with beveled deck boards & corner cleats."""
    cx, cy, cz = base_center
    slat_t = height * 0.20
    stringer_h = height - slat_t * 2.0
    # 3 heavy longitudinal stringers (along Y)
    for sx in (-1.0, 0.0, 1.0):
        b.chamfer_box(
            (cx + sx * (width * 0.43), cy, cz + slat_t + stringer_h * 0.5),
            (width * 0.095, depth * 0.96, stringer_h),
            cut=0.006,
            mat=wood_mat,
            bucket="mech",
        )
    # 3 bottom runner slats + 6 top deck slats
    for sy in (-0.42, 0.0, 0.42):
        b.box((cx, cy + sy * depth, cz + slat_t * 0.5), (width, depth * 0.14, slat_t), mat=wood_mat, bucket="fine")
    n_top = 6
    slat_d = (depth * 0.84) / n_top
    for i in range(n_top):
        ly = cy - depth * 0.44 + (depth * 0.88) * (i / max(1, n_top - 1))
        b.chamfer_box((cx, ly, cz + height - slat_t * 0.5), (width, slat_d, slat_t), cut=0.004, mat=wood_mat, bucket="fine")
    # Corner steel reinforcement brackets
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.box(
                (cx + sx * (width * 0.48), cy + sy * (depth * 0.46), cz + height * 0.5),
                (0.024, 0.024, height * 0.88),
                mat=nail_mat,
                bucket="fine",
            )


def _add_cargo_crate(
    b: Any,
    base_center: tuple[float, float, float],
    size: tuple[float, float, float],
    *,
    body_mat: str,
    frame_mat: str,
    strap_mat: str,
    latch_mat: str = "mk_chrome",
    add_latches: bool = True,
) -> None:
    """Ribbed heavy sci-fi / warehouse cargo crate with bumper corners, tie straps & latches."""
    cx, cy, cz = base_center
    sx, sy, sz = size
    mid_z = cz + sz * 0.5
    # Core chamfered hull
    b.chamfer_box((cx, cy, mid_z), (sx * 0.94, sy * 0.94, sz * 0.92), cut=0.022, mat=body_mat, bucket="plate")
    # Top & bottom interlocking bumper frames
    for z_off in (cz + sz * 0.06, cz + sz * 0.94):
        b.chamfer_box((cx, cy, z_off), (sx, sy, sz * 0.11), cut=0.012, mat=frame_mat, bucket="mech")
    # Side vertical reinforcing ribs
    for rx in (-0.32, 0.0, 0.32):
        b.box((cx + rx * sx, cy, mid_z), (0.032, sy * 0.985, sz * 0.78), mat=frame_mat, bucket="fine")
    # Twin tension ratchet straps over crate
    for rx in (-0.26, 0.26):
        b.box((cx + rx * sx, cy, mid_z + 0.002), (0.026, sy * 1.01, sz * 1.005), mat=strap_mat, bucket="fine")
    if add_latches:
        for rx in (-0.26, 0.26):
            b.chamfer_box((cx + rx * sx, cy - sy * 0.495, cz + sz * 0.72), (0.044, 0.022, 0.064), cut=0.004, mat=latch_mat, bucket="fine")


def _add_drum_canister(
    b: Any,
    base_center: tuple[float, float, float],
    radius: float,
    height: float,
    *,
    body_mat: str,
    rib_mat: str,
    cap_mat: str = "mk_chrome",
) -> None:
    """Ribbed 200L industrial chemical/fuel barrel with rolling chimes & bung caps."""
    cx, cy, cz = base_center
    r, h = radius, height
    prof = [
        (r * 0.94, 0.000),
        (r * 1.00, h * 0.04),
        (r * 0.96, h * 0.08),
        (r * 0.96, h * 0.31),
        (r * 1.03, h * 0.34),
        (r * 0.96, h * 0.37),
        (r * 0.96, h * 0.63),
        (r * 1.03, h * 0.66),
        (r * 0.96, h * 0.69),
        (r * 0.96, h * 0.92),
        (r * 1.01, h * 0.96),
        (r * 1.00, h * 1.00),
        (r * 0.88, h * 1.00),
        (r * 0.88, h * 0.96),
    ]
    b.lathe(prof, center=(cx, cy, cz), segs=22, mat=body_mat, bucket="smooth", closed=False)
    for zf in (0.34, 0.66):
        b.ring((cx, cy, cz + h * zf), r * 1.035, r * 0.97, h * 0.032, mat=rib_mat, segs=22, bucket="smooth")
    b.cylinder((cx - r * 0.35, cy, cz + h * 0.98), r * 0.14, 0.024, mat=cap_mat, segs=12, bucket="fine")
    b.cylinder((cx + r * 0.35, cy, cz + h * 0.98), r * 0.08, 0.022, mat=cap_mat, segs=10, bucket="fine")


# ===========================================================================
# 1. arch_kharis_low_table_cushions (1.75 x 1.35 x 0.65 m) [SMART OBJECT]
# ===========================================================================

def build_arch_kharis_low_table_cushions(b: Any) -> None:
    """Kharis woven carpet, 4 tufted floor cushions & carved cedar/brass tea table with samovar.

    Smart-Object alignment (`ergonomic_standards.json` seated_floor_cushion):
      - Bounds: [-0.875..+0.875] x [-0.675..+0.675] x [0.000..0.650]
      - 4 seated cushions: west (-0.76, 0, 0.18), east (+0.76, 0, 0.18),
        south (0, -0.62, 0.18), north (0, +0.62, 0.18) (trimmed cushion base -> hip Z=0.18 m)
      - Hand IK targets on tabletop: z = 0.48 m (lengthened baluster legs +6 cm -> 0.30 m clearance)
    """
    pal = _kharis_palette(b)
    wood = _mat(b, "mkf_weathered_wood", "mk_interior_wall")
    brass = _mat(b, "mkf_brass_copper", "mk_accent_paint")
    rug_main = _mat(b, "mkf_canvas_tarp", "mk_upholstery")
    rug_cream = _mat(b, "mkf_canvas_cream", "mk_interior_wall")
    ceramic = _mat(b, "mkf_ceramic_white", "mk_ceramic_tile")
    sandstone = _mat(b, "mkf_sandstone", "mk_concrete")

    # 1. Woven fringed Kharis kilim carpet resting flat at z = 0.000..0.020
    #    Total X span with fringe tassels = 1.750 m, Y span = 1.350 m
    rug_h = 0.016
    b.chamfer_box((0.0, 0.0, rug_h * 0.5), (1.65, 1.35, rug_h), cut=0.012, mat=rug_main, bucket="plate")
    # Layered crimson outer border + cream inner border + diamond medallion weave inlays
    b.box((0.0, 0.0, rug_h + 0.002), (1.50, 1.19, 0.004), mat="mk_accent_red", bucket="fine")
    b.box((0.0, 0.0, rug_h + 0.004), (1.32, 1.01, 0.004), mat=rug_cream, bucket="fine")
    b.box((0.0, 0.0, rug_h + 0.006), (1.18, 0.87, 0.003), mat=rug_main, bucket="fine")
    # Decorative corner geometric motifs on rug
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.chamfer_box(
                (sx * 0.62, sy * 0.47, rug_h + 0.006),
                (0.14, 0.12, 0.004),
                cut=0.028,
                mat="mk_accent_blue",
                bucket="fine",
            )
    # 20 braided wool fringe tassels along both +/-X edges reaching exact x = +/-0.875
    n_fringe = 16
    for sx in (-1.0, 1.0):
        for fi in range(n_fringe):
            fy = -0.60 + 1.20 * (fi / (n_fringe - 1))
            b.cylinder(
                (sx * 0.850, fy, 0.006),
                0.0055,
                0.050,
                mat=rug_cream,
                segs=8,
                bucket="smooth",
                rot=(0.0, math.pi * 0.5, 0.0),
            )
            b.sphere((sx * 0.870, fy, 0.006), 0.005, mat=brass, u_segs=6, v_segs=4, bucket="smooth")

    z_rug = rug_h + 0.006

    # 2. Four sculpted tufted floor bolster cushions aligned with the 4 Smart-Object seats
    #    Trimmed base thickness -> canonical floor cushion seat hip Z = 0.180 m!
    #    West & East cushions (rotated 90 deg around Z to face inward along +/-X)
    cushion_t = 0.115
    c_z = z_rug + cushion_t * 0.5
    for sx, c_mat in ((-1.0, "mk_accent_red"), (1.0, "mk_accent_blue")):
        t3.add_tufted_bolster_cushion(
            b,
            center=(sx * 0.63, 0.0, c_z),
            width=0.58,
            depth=0.44,
            thick=cushion_t,
            bolster_h=0.022,
            tufts_x=3,
            tufts_y=2,
            rot=(0.0, 0.0, math.pi * 0.5),
            cushion_mat=c_mat,
            welt_mat=brass,
            button_mat=rug_cream,
            palette=pal,
        )
        # Sculpted cylindrical lumbar bolster roll along outer cushion edge
        b.cylinder(
            (sx * 0.77, 0.0, z_rug + 0.130),
            0.056,
            0.48,
            mat=rug_main,
            segs=18,
            bucket="smooth",
            rot=(math.pi * 0.5, 0.0, 0.0),
        )
        for sy in (-0.24, 0.24):
            b.ring((sx * 0.77, sy, z_rug + 0.130), 0.058, 0.038, 0.016, mat=brass, segs=16, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))

    #    South & North cushions (facing inward along +/-Y)
    for sy, c_mat in ((-1.0, "mk_accent_paint"), (1.0, "mk_accent_red")):
        t3.add_tufted_bolster_cushion(
            b,
            center=(0.0, sy * 0.47, c_z),
            width=0.60,
            depth=0.40,
            thick=cushion_t,
            bolster_h=0.020,
            tufts_x=3,
            tufts_y=2,
            rot=(0.0, 0.0, 0.0),
            cushion_mat=c_mat,
            welt_mat=brass,
            button_mat=rug_cream,
            palette=pal,
        )
        b.cylinder(
            (0.0, sy * 0.59, z_rug + 0.128),
            0.054,
            0.48,
            mat=rug_main,
            segs=18,
            bucket="smooth",
            rot=(0.0, math.pi * 0.5, 0.0),
        )
        for sx in (-0.24, 0.24):
            b.ring((sx, sy * 0.59, z_rug + 0.128), 0.056, 0.036, 0.016, mat=brass, segs=16, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))

    # 3. Carved low Kharis octagonal-chamfered cedar & hammered brass tea table (canonical top z = 0.480 m!)
    tbl_w, tbl_d, tbl_top_z = 0.80, 0.58, 0.480
    top_t = 0.042
    leg_top_z = tbl_top_z - top_t

    # 4 turned baluster cedar legs with brass foot ferrules (cleanly lengthened +6 cm for z=0.480 m tabletop)
    leg_h = leg_top_z - z_rug
    leg_prof = [
        (0.024, 0.000),
        (0.032, leg_h * 0.10),
        (0.022, leg_h * 0.22),
        (0.040, leg_h * 0.45),
        (0.042, leg_h * 0.62),
        (0.026, leg_h * 0.80),
        (0.034, leg_h * 0.94),
        (0.030, leg_h),
    ]
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            lx, ly = sx * (tbl_w * 0.40), sy * (tbl_d * 0.38)
            b.lathe(leg_prof, center=(lx, ly, z_rug), segs=20, mat=wood, bucket="smooth", closed=False)
            b.ring((lx, ly, z_rug + 0.020), 0.034, 0.024, 0.026, mat=brass, segs=18, bucket="mech")

    # Arched Moorish apron skirt panels & lower cross-stretcher shelf
    apron_z = leg_top_z - 0.048
    for sy in (-1.0, 1.0):
        b.chamfer_box((0.0, sy * (tbl_d * 0.38), apron_z), (tbl_w * 0.78, 0.028, 0.072), cut=0.006, mat=wood, bucket="mech")
        # Decorative brass filigree arch studs along apron
        for ai in range(5):
            ax = -0.24 + 0.12 * ai
            b.ring((ax, sy * (tbl_d * 0.40), apron_z), 0.022, 0.013, 0.010, mat=brass, segs=14, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * (tbl_w * 0.40), 0.0, apron_z), (0.028, tbl_d * 0.74, 0.072), cut=0.006, mat=wood, bucket="mech")

    # Lower slatted tea-shelf between legs
    t3.add_bullnose_slat_bench_deck(
        b,
        center=(0.0, 0.0, z_rug + 0.115),
        length=tbl_w * 0.74,
        depth=tbl_d * 0.64,
        thick=0.024,
        slat_count=4,
        slat_mat=wood,
        rail_mat=brass,
        bolt_mat=brass,
        spacer_mat="dark",
        palette=pal,
    )

    # Tabletop slab with inlaid hammered brass edge molding & recessed mosaic border (canonical top exactly z = 0.480)
    b.chamfer_box((0.0, 0.0, tbl_top_z - top_t * 0.5), (tbl_w, tbl_d, top_t), cut=0.055, mat=wood, bucket="plate")
    b.chamfer_box((0.0, 0.0, tbl_top_z - 0.006), (tbl_w - 0.06, tbl_d - 0.06, 0.012), cut=0.045, mat=brass, bucket="mech")
    b.chamfer_box((0.0, 0.0, tbl_top_z - 0.004), (tbl_w - 0.11, tbl_d - 0.11, 0.010), cut=0.040, mat=sandstone, bucket="plate")

    # 4. Ornate hammered brass tea tray + lathed Kharis samovar teapot (reaching exact z = 0.650!)
    tray_r = 0.21
    b.cylinder((0.0, 0.0, tbl_top_z + 0.006), tray_r, 0.012, mat=brass, segs=28, bucket="smooth")
    b.ring((0.0, 0.0, tbl_top_z + 0.015), tray_r, tray_r - 0.014, 0.014, mat=brass, segs=28, bucket="mech")

    # Sculpted Kharis brass teapot/samovar (base z=0.492 -> finial top z=0.650 exact!)
    pot_z0 = tbl_top_z + 0.012
    pot_h = 0.650 - pot_z0  # 0.158 m
    pot_prof = [
        (0.046, 0.000),
        (0.056, pot_h * 0.08),
        (0.044, pot_h * 0.16),
        (0.086, pot_h * 0.36),
        (0.092, pot_h * 0.50),
        (0.072, pot_h * 0.66),
        (0.046, pot_h * 0.74),
        (0.054, pot_h * 0.80),
        (0.040, pot_h * 0.88),
        (0.018, pot_h * 0.94),
        (0.008, pot_h * 1.00),
    ]
    b.lathe(pot_prof, center=(0.0, 0.0, pot_z0), segs=26, mat=brass, bucket="smooth", closed=False)
    # Swept S-curve pouring spout & ornate handle
    spout_pts = [
        Vector((0.074, 0.0, pot_z0 + pot_h * 0.42)),
        Vector((0.125, 0.0, pot_z0 + pot_h * 0.56)),
        Vector((0.145, 0.0, pot_z0 + pot_h * 0.78)),
        Vector((0.168, 0.0, pot_z0 + pot_h * 0.84)),
    ]
    b.sweep_polyline(spout_pts, radius=0.011, ring_segs=10, mat=brass, bucket="smooth")
    handle_pts = [
        Vector((-0.052, 0.0, pot_z0 + pot_h * 0.72)),
        Vector((-0.118, 0.0, pot_z0 + pot_h * 0.74)),
        Vector((-0.132, 0.0, pot_z0 + pot_h * 0.54)),
        Vector((-0.086, 0.0, pot_z0 + pot_h * 0.34)),
    ]
    b.sweep_polyline(handle_pts, radius=0.009, ring_segs=10, mat=wood, bucket="smooth")

    # 4 fluted tea cups + saucers positioned near each seat's hand IK reach + 2 date/spice bowls
    cup_prof = [(0.020, 0.0), (0.026, 0.025), (0.032, 0.058), (0.028, 0.062), (0.022, 0.030)]
    for cx, cy in ((-0.26, -0.10), (0.26, 0.10), (-0.12, -0.20), (0.12, 0.20)):
        b.cylinder((cx, cy, tbl_top_z + 0.005), 0.044, 0.009, mat=brass, segs=18, bucket="smooth")
        b.lathe(cup_prof, center=(cx, cy, tbl_top_z + 0.009), segs=18, mat=ceramic, bucket="smooth", closed=False)
    _add_spice_bowl_mound(b, (-0.26, 0.14, tbl_top_z), 0.068, 0.042, bowl_mat=brass, spice_mat="mk_accent_paint", scoop_mat=wood, add_scoop=False)
    _add_spice_bowl_mound(b, (0.26, -0.14, tbl_top_z), 0.068, 0.042, bowl_mat=brass, spice_mat="mk_accent_red", scoop_mat=wood, add_scoop=False)


# ===========================================================================
# 2. arch_kharis_spice_rack (1.90 x 0.62 x 1.95 m)
# ===========================================================================

def build_arch_kharis_spice_rack(b: Any) -> None:
    """Carved sandstone & cedar Kharis bazaar spice dresser with Moorish arch canopy,
    woven burlap spice sacks, heaped brass spice bowls, ceramic apothecary jars & lantern.
    Front faces `-Y`, wall-back `+Y`. Exact bounds: 1.90 x 0.62 x 1.95 m, z_min = 0.000.
    """
    pal = _kharis_palette(b)
    sandstone = _mat(b, "mkf_sandstone", "mk_concrete")
    adobe = _mat(b, "mkf_adobe_plaster", "mk_interior_wall")
    wood = _mat(b, "mkf_weathered_wood", "mk_interior_wall")
    brass = _mat(b, "mkf_brass_copper", "mk_accent_paint")
    tarp = _mat(b, "mkf_canvas_tarp", "mk_upholstery")
    cream = _mat(b, "mkf_canvas_cream", "mk_interior_wall")
    ceramic = _mat(b, "mkf_ceramic_white", "mk_ceramic_tile")

    W, D, H = 1.90, 0.62, 1.95
    hw, hd = W * 0.5, D * 0.5

    # 1. Carved sandstone plinth base (z = 0.000..0.14) + coping drip trim
    b.chamfer_box((0.0, 0.0, 0.065), (W, D, 0.130), cut=0.016, mat=sandstone, bucket="heavy")
    t3.add_architectural_coping_drip_trim(
        b,
        center=(0.0, 0.0, 0.145),
        length=W - 0.02,
        width=D - 0.02,
        height=0.048,
        joints=2,
        coping_mat=sandstone,
        trim_mat=brass,
        drip_mat="dark",
        cleat_mat=brass,
        palette=pal,
    )

    # 2. Lower timber storage drawer chest (z = 0.16..0.44) with 3 recessed brass drawer fronts
    b.chamfer_box((0.0, 0.02, 0.30), (W - 0.08, D - 0.06, 0.28), cut=0.012, mat=wood, bucket="plate")
    for di in range(3):
        dx = -0.57 + 0.57 * di
        t3.add_recessed_drawer_pull_front(
            b,
            center=(dx, -hd + 0.032, 0.30),
            width=0.52,
            height=0.22,
            thick=0.026,
            front_mat=wood,
            recess_mat="dark",
            pull_mat=brass,
            trim_mat=brass,
            palette=pal,
        )

    # 3. Four heavy carved cedar corner posts + back woven/slatted backboard (y = +hd - 0.04)
    post_h = H - 0.16
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px = sx * (hw - 0.055)
            py = sy * (hd - 0.055)
            b.chamfer_box((px, py, 0.16 + post_h * 0.5), (0.078, 0.078, post_h), cut=0.010, mat=wood, bucket="mech")
            # Brass collar bands along posts
            for bz in (0.46, 0.92, 1.38, 1.72):
                b.chamfer_box((px, py, bz), (0.090, 0.090, 0.026), cut=0.005, mat=brass, bucket="fine")
        # Side slatted timber end panels with diagonal brace
        for sz in (0.64, 1.02, 1.40):
            b.box((sx * (hw - 0.055), 0.0, sz), (0.028, D - 0.16, 0.044), mat=wood, bucket="fine")
        b.beam((sx * (hw - 0.055), -hd + 0.09, 0.48), (sx * (hw - 0.055), hd - 0.09, 1.66), 0.024, 0.036, mat=brass, bucket="mech")

    # Rear slatted backdrop + cream woven backing panel
    b.box((0.0, hd - 0.035, 1.06), (W - 0.12, 0.024, 1.32), mat=cream, bucket="plate")
    for si in range(9):
        sx_pos = -0.76 + 0.19 * si
        b.box((sx_pos, hd - 0.050, 1.06), (0.026, 0.018, 1.30), mat=wood, bucket="fine")

    # 4. Three tiered angled spice display shelves (z = 0.48, 0.90, 1.32) with raised lip rails & brass label plates
    shelf_zs = (0.48, 0.90, 1.32)
    for idx, sz in enumerate(shelf_zs):
        tilt = math.radians(10.0) if idx > 0 else 0.0
        sd = D - 0.12 - idx * 0.04
        b.chamfer_box((0.0, 0.02 + idx * 0.015, sz), (W - 0.14, sd, 0.032), cut=0.006, mat=wood, bucket="plate", rot=(tilt, 0.0, 0.0))
        # Front brass containment rail & 4 price-tag placards
        b.chamfer_box((0.0, -hd + 0.075 + idx * 0.035, sz + 0.022), (W - 0.16, 0.020, 0.036), cut=0.004, mat=brass, bucket="fine")
        for li in range(4):
            lx = -0.60 + 0.40 * li
            b.box((lx, -hd + 0.062 + idx * 0.035, sz + 0.022), (0.11, 0.008, 0.026), mat=sandstone, bucket="fine")

    # 5. Rich Bazaar Spice Inventory across all 3 shelves:
    #    Tier 1 (z = 0.50): 4 rolled open burlap spice sacks with vibrant heaped spice mounds
    sack_mats = ("mk_hazard_yellow", "mk_accent_red", "mk_accent_paint", "mk_accent_blue")
    for si, smat in enumerate(sack_mats):
        sx_pos = -0.63 + 0.42 * si
        sack_prof = [
            (0.11, 0.00), (0.145, 0.06), (0.155, 0.14),
            (0.140, 0.22), (0.120, 0.27), (0.138, 0.29), (0.115, 0.26),
        ]
        b.lathe(sack_prof, center=(sx_pos, -0.02, 0.496), segs=22, mat=cream if si % 2 == 0 else tarp, bucket="smooth", closed=False)
        # Rope tie band around burlap sack waist
        b.ring((sx_pos, -0.02, 0.65), 0.156, 0.135, 0.018, mat=brass, segs=20, bucket="smooth")
        # Conical heaped spice mound rising out of open burlap mouth
        mound_prof = [(0.115, 0.0), (0.088, 0.045), (0.050, 0.082), (0.010, 0.105)]
        b.lathe(mound_prof, center=(sx_pos, -0.02, 0.745), segs=18, mat=smat, bucket="smooth", closed=False)

    #    Tier 2 (z = 0.92): 5 hammered brass & terracotta spice bowls with ladles
    bowl_spices = ("mk_accent_paint", "mk_hazard_yellow", "mk_accent_red", "mk_accent_blue", "mk_accent_paint")
    for bi, bmat in enumerate(bowl_spices):
        bx_pos = -0.68 + 0.34 * bi
        _add_spice_bowl_mound(
            b,
            center=(bx_pos, 0.01, 0.916),
            radius=0.125,
            bowl_h=0.095,
            bowl_mat=brass if bi % 2 == 0 else adobe,
            spice_mat=bmat,
            scoop_mat=wood,
            add_scoop=True,
            yaw=math.radians(-45 + bi * 22),
        )

    #    Tier 3 (z = 1.34): 6 lidded ceramic & terracotta apothecary spice jars
    jar_mats = (ceramic, adobe, "mk_accent_blue", ceramic, "mk_accent_red", adobe)
    for ji, jmat in enumerate(jar_mats):
        jx = -0.70 + 0.28 * ji
        _add_sculpted_amphora(
            b,
            base_pos=(jx, 0.04, 1.336),
            height=0.255,
            belly_r=0.092,
            body_mat=jmat,
            band_mat=brass,
            handle_mat=brass,
            stopper_mat=wood,
            segs=18,
            add_handles=(ji % 2 == 0),
        )

    # 6. Carved Moorish awning canopy crown (z = 1.66..1.950 exact!) + brass hanging lantern
    #    Sloped woven bazaar awning hood over top
    awning_pts = [
        (-hd, 1.72),
        (hd, 1.950),
        (hd, 1.880),
        (-hd, 1.665),
    ]
    b.extrude_poly(awning_pts, W, axis="X", center=(0.0, 0.0, 0.0), mat=tarp, bucket="plate")
    # Scalloped fabric valance flaps along front edge (-Y)
    for vi in range(10):
        vx = -0.82 + 0.182 * vi
        b.chamfer_box((vx, -hd + 0.012, 1.635), (0.16, 0.016, 0.085), cut=0.018, mat="mk_accent_red" if vi % 2 == 0 else cream, bucket="fine")
    # Twin tension awning struts on ends + ornate brass fascia cornice
    for sx in (-1.0, 1.0):
        t3.add_awning_tension_strut_and_grommet(
            b,
            p_wall=(sx * (hw - 0.055), hd - 0.055, 1.86),
            p_edge=(sx * (hw - 0.055), -hd + 0.04, 1.68),
            strut_r=0.012,
            wire_r=0.005,
            mat=brass,
            hardware_mat=brass,
            grommet_mat="dark",
            bracket_mat=wood,
            palette=pal,
        )
    # Central pierced brass hanging bazaar lantern under canopy
    b.tube((0.0, -0.06, 1.79), (0.0, -0.06, 1.66), 0.008, mat=brass, segs=8, bucket="smooth")
    _add_kharis_brass_lantern(b, (0.0, -0.06, 1.48), radius=0.072, height=0.185, brass_mat=brass, dark_mat="mk_steel_dark")


# ===========================================================================
# 3. arch_kharis_water_basin (4.60 x 3.40 x 0.55 m) [HERO TIER >= 35k TRIS]
# ===========================================================================

def build_arch_kharis_water_basin(b: Any) -> None:
    """Grand Kharis carved sandstone courtyard/subterranean cistern basin (4.60 x 3.40 x 0.55 m).

    ZERO translucent water/glass slots: uses opaque glazed ceramic-teal tile deck with
    concentric sculpted ripple rings, submerged perimeter bronze drain grates, carved coping
    drip trims, blind-arcade exterior pilasters, 4 corner bronze water-spout lantern piers
    with flanged manifolds & handwheel valves, and a central lotus water distributor plinth!
    Engineered to clear the 35,000-tri HERO tier band in `tier3_qa_gate.py`.
    """
    pal = _kharis_palette(b)
    sandstone = _mat(b, "mkf_sandstone", "mk_concrete")
    adobe = _mat(b, "mkf_adobe_plaster", "mk_interior_wall")
    brass = _mat(b, "mkf_brass_copper", "mk_accent_paint")
    ceramic = _mat(b, "mkf_ceramic_white", "mk_ceramic_tile")

    W, D, H = 4.60, 3.40, 0.55
    hw, hd = W * 0.5, D * 0.5
    curb_w = 0.34
    curb_h = 0.44

    # 1. Stepped carved sandstone plinth foundation (z = 0.000..0.11, full 4.60 x 3.40 footprint)
    b.chamfer_box((0.0, 0.0, 0.045), (W, D, 0.090), cut=0.08, mat=sandstone, bucket="heavy")
    # Recessed tiled cistern bottom slab + glazed opaque water surface (z = 0.09..0.28)
    in_w = W - curb_w * 2.0
    in_d = D - curb_w * 2.0
    b.box((0.0, 0.0, 0.14), (in_w + 0.08, in_d + 0.08, 0.10), mat="mk_ceramic_tile", bucket="plate")
    # Opaque deep-teal glazed basin water plane (100% OPAQUE — zero translucent material!)
    water_z = 0.265
    b.chamfer_box((0.0, 0.0, water_z - 0.025), (in_w + 0.04, in_d + 0.04, 0.050), cut=0.04, mat="mk_accent_blue", bucket="plate")
    # Inner mosaic cream-ceramic waterline border band inside all 4 curb walls
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * (in_d * 0.5 - 0.02), water_z + 0.015), (in_w, 0.04, 0.09), mat=ceramic, bucket="fine")
    for sx in (-1.0, 1.0):
        b.box((sx * (in_w * 0.5 - 0.02), 0.0, water_z + 0.015), (0.04, in_d, 0.09), mat=ceramic, bucket="fine")

    # 2. Four perimeter carved sandstone curb walls + profiled coping drip trims (z = 0.09..0.44)
    for sy in (-1.0, 1.0):
        cy = sy * (hd - curb_w * 0.5)
        b.chamfer_box((0.0, cy, 0.24), (W - 0.26, curb_w, 0.30), cut=0.02, mat=adobe, bucket="heavy")
        t3.add_architectural_coping_drip_trim(
            b,
            center=(0.0, cy, curb_h - 0.045),
            length=W - 0.44,
            width=curb_w + 0.04,
            height=0.095,
            joints=5,
            coping_mat=sandstone,
            trim_mat=brass,
            drip_mat="dark",
            cleat_mat=brass,
            palette=pal,
        )
        # Exterior blind-arcade Moorish carved pilasters + bronze mooring D-rings along long sides
        for pi in range(7):
            px = -1.62 + 0.54 * pi
            b.chamfer_box((px, sy * (hd - 0.025), 0.22), (0.14, 0.065, 0.28), cut=0.010, mat=sandstone, bucket="mech")
            b.ring((px, sy * (hd - 0.002), 0.24), 0.042, 0.026, 0.016, mat=brass, segs=16, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        for rx in (-1.08, 1.08):
            t3.add_tie_down_d_ring_recess(
                b,
                center=(rx, sy * (hd - 0.018), 0.24),
                size=0.14,
                depth=0.036,
                ring_r=0.042,
                rot=(math.pi * 0.5 if sy < 0 else -math.pi * 0.5, 0.0, 0.0),
                pan_mat="dark",
                bezel_mat=brass,
                ring_mat=brass,
                hazard_mat=sandstone,
                palette=pal,
            )

    for sx in (-1.0, 1.0):
        cx = sx * (hw - curb_w * 0.5)
        b.chamfer_box((cx, 0.0, 0.24), (curb_w, D - 0.26, 0.30), cut=0.02, mat=adobe, bucket="heavy")
        t3.add_architectural_coping_drip_trim(
            b,
            center=(cx, 0.0, curb_h - 0.045),
            length=D - 0.44,
            width=curb_w + 0.04,
            height=0.095,
            joints=3,
            rot=(0.0, 0.0, math.pi * 0.5),
            coping_mat=sandstone,
            trim_mat=brass,
            drip_mat="dark",
            cleat_mat=brass,
            palette=pal,
        )
        for pi in range(5):
            py = -1.04 + 0.52 * pi
            b.chamfer_box((sx * (hw - 0.025), py, 0.22), (0.065, 0.14, 0.28), cut=0.010, mat=sandstone, bucket="mech")
            b.ring((sx * (hw - 0.002), py, 0.24), 0.042, 0.026, 0.016, mat=brass, segs=16, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # 3. Four corner carved sandstone piers (rising to z = 0.550 exact!) with brass spout manifolds,
    #    rotary bronze shutoff handwheel valves & pierced corner brazier lanterns
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px = sx * (hw - 0.22)
            py = sy * (hd - 0.22)
            b.chamfer_box((px, py, 0.225), (0.44, 0.44, 0.450), cut=0.045, mat=sandstone, bucket="heavy")
            b.chamfer_box((px, py, 0.468), (0.48, 0.48, 0.044), cut=0.050, mat=brass, bucket="mech")
            # Low carved octagonal capstone finial + recessed brazier lantern reaching exact z = 0.550
            b.cylinder((px, py, 0.520), 0.145, 0.060, mat=sandstone, segs=8, bucket="mech", r_top=0.115)
            b.ring((px, py, 0.538), 0.112, 0.072, 0.024, mat=brass, segs=16, bucket="mech")
            b.cylinder((px, py, 0.536), 0.068, 0.018, mat="mk_emissive_warm", segs=16, bucket="raw")
            # Inward-pointing flanged bronze water-inlet spout manifold + rotary shutoff handwheel valve
            yaw_in = math.atan2(-sy, -sx)
            t3.add_flanged_pipe_elbow_manifold(
                b,
                center=(px - sx * 0.24, py - sy * 0.24, 0.34),
                pipe_r=0.036,
                bend_r=0.095,
                angle_deg=90.0,
                bolt_count=6,
                rot=(0.0, math.pi * 0.5, yaw_in),
                pipe_mat=brass,
                flange_mat="gunmetal",
                gasket_mat="dark",
                bolt_mat=brass,
                palette=pal,
            )
            t3.add_rotary_handwheel_valve(
                b,
                center=(px, py - sy * 0.14, 0.49),
                radius=0.078,
                spokes=5,
                stem_h=0.045,
                wheel_mat="mk_accent_red",
                body_mat=brass,
                stem_mat="chrome",
                nut_mat="dark",
                palette=pal,
            )

    # 4. Submerged perimeter overflow drain grates (4 grated trench frames along inner cistern floor)
    for sy in (-1.0, 1.0):
        t3.add_grated_trench_frame(
            b,
            center=(0.0, sy * (in_d * 0.5 - 0.19), water_z - 0.015),
            length=in_w * 0.72,
            width=0.22,
            depth=0.055,
            bar_pitch=0.075,
            frame_mat=brass,
            grate_mat="grate",
            trough_mat="dark",
            bolt_mat=brass,
            palette=pal,
        )
    for sx in (-1.0, 1.0):
        t3.add_grated_trench_frame(
            b,
            center=(sx * (in_w * 0.5 - 0.19), 0.0, water_z - 0.015),
            length=in_d * 0.62,
            width=0.22,
            depth=0.055,
            bar_pitch=0.075,
            rot=(0.0, 0.0, math.pi * 0.5),
            frame_mat=brass,
            grate_mat="grate",
            trough_mat="dark",
            bolt_mat=brass,
            palette=pal,
        )

    # 5. Central carved sandstone & hammered-copper lotus water distributor plinth (z = 0.09..0.545)
    #    + sculpted concentric ripple rings on the glazed water surface
    plinth_prof = [
        (0.56, 0.00), (0.52, 0.07), (0.44, 0.14), (0.36, 0.22),
        (0.42, 0.29), (0.46, 0.34), (0.32, 0.39), (0.20, 0.44),
        (0.14, 0.455),
    ]
    b.lathe(plinth_prof, center=(0.0, 0.0, 0.090), segs=32, mat=sandstone, bucket="smooth", closed=False)
    b.ring((0.0, 0.0, 0.445), 0.44, 0.34, 0.036, mat=brass, segs=32, bucket="mech")
    # Recessed opaque underwater luminous diffuser ring around central plinth
    b.ring((0.0, 0.0, water_z + 0.004), 0.58, 0.50, 0.010, mat="mk_emissive_cyan", segs=36, bucket="raw")
    # 4 ornate bronze water spouts radiating from central lotus bowl
    for i in range(4):
        a = i * math.pi * 0.5
        ca, sa = math.cos(a), math.sin(a)
        b.tube((ca * 0.22, sa * 0.22, 0.43), (ca * 0.52, sa * 0.52, 0.40), 0.022, mat=brass, segs=12, bucket="smooth")
        b.ring((ca * 0.52, sa * 0.52, 0.40), 0.034, 0.020, 0.020, mat=brass, segs=14, bucket="mech", rot=(0.0, math.pi * 0.5, a))

    # Sculpted concentric ripple wave rings radiating across the glazed basin surface
    for r_rip in (0.76, 1.04, 1.32):
        b.ring((0.0, 0.0, water_z + 0.005), r_rip, r_rip - 0.022, 0.010, mat=ceramic, segs=40, bucket="smooth")
    for sx in (-1.22, 1.22):
        for r_rip in (0.26, 0.44, 0.62):
            b.ring((sx, 0.0, water_z + 0.005), r_rip, r_rip - 0.016, 0.008, mat=ceramic, segs=28, bucket="smooth")

    # Machined bronze inspection hatches along side coping ledges
    for sx in (-1.35, 0.0, 1.35):
        for sy in (-1.0, 1.0):
            t3.add_recessed_hex_bolt_plate(
                b,
                center=(sx, sy * (hd - 0.17), curb_h + 0.005),
                width=0.22,
                height=0.14,
                thick=0.016,
                cols=2,
                rows=2,
                bolt_r=0.008,
                rot=(math.pi * 0.5, 0.0, 0.0),
                plate_mat=brass,
                bolt_mat="chrome",
                recess_mat="dark",
                palette=pal,
            )


# ===========================================================================
# 4. arch_kharis_amphora_cluster (1.10 x 0.95 x 1.15 m)
# ===========================================================================

def build_arch_kharis_amphora_cluster(b: Any) -> None:
    """Artisan Kharis hand-thrown terracotta & glazed ceramic amphora cluster on carved stone plinth.

    Exact bounds: 1.10 x 0.95 x 1.15 m, z_min = 0.000 m, base-centered XY.
    """
    pal = _kharis_palette(b)
    sandstone = _mat(b, "mkf_sandstone", "mk_concrete")
    adobe = _mat(b, "mkf_adobe_plaster", "mk_interior_wall")
    wood = _mat(b, "mkf_weathered_wood", "mk_interior_wall")
    brass = _mat(b, "mkf_brass_copper", "mk_accent_paint")
    tarp = _mat(b, "mkf_canvas_tarp", "mk_upholstery")
    cream = _mat(b, "mkf_canvas_cream", "mk_interior_wall")
    ceramic = _mat(b, "mkf_ceramic_white", "mk_ceramic_tile")

    W, D, H = 1.10, 0.95, 1.15
    plinth_h = 0.080

    # 1. Carved low octagonal-chamfered sandstone display plinth + reed mat inlay (z = 0.000..0.080)
    b.chamfer_box((0.0, 0.0, plinth_h * 0.5), (W, D, plinth_h), cut=0.075, mat=sandstone, bucket="heavy")
    b.chamfer_box((0.0, 0.0, plinth_h + 0.008), (W - 0.09, D - 0.09, 0.016), cut=0.060, mat=cream, bucket="plate")
    # 4 corner bronze tie-down plates & anchor studs
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.chamfer_box((sx * 0.44, sy * 0.36, plinth_h * 0.5), (0.085, 0.085, plinth_h * 0.92), cut=0.012, mat=brass, bucket="mech")
    t3.add_architectural_coping_drip_trim(
        b,
        center=(0.0, -D * 0.5 + 0.055, plinth_h * 0.5),
        length=W - 0.22,
        width=0.11,
        height=plinth_h * 0.96,
        joints=2,
        coping_mat=sandstone,
        trim_mat=brass,
        drip_mat="dark",
        cleat_mat=brass,
        palette=pal,
    )

    z_base = plinth_h + 0.014

    # 2. Hero Tall Wine/Water Amphora on forged bronze tripod stand (reaches exact z = 1.150 m!)
    hero_h = H - z_base  # ~1.056 m
    _add_sculpted_amphora(
        b,
        base_pos=(-0.10, 0.08, z_base),
        height=hero_h,
        belly_r=0.225,
        body_mat=adobe,
        band_mat=sandstone,
        handle_mat=brass,
        stopper_mat=wood,
        yaw=math.radians(22.0),
        segs=32,
        add_handles=True,
        add_stand=True,
    )
    # Braided rope carrying harness draped around hero amphora shoulder
    t3.add_braided_hose_loom(
        b,
        p0=(-0.29, 0.08, z_base + hero_h * 0.58),
        p1=(-0.26, -0.14, z_base + hero_h * 0.42),
        p2=(0.08, -0.15, z_base + hero_h * 0.44),
        p3=(0.10, 0.08, z_base + hero_h * 0.58),
        radius=0.012,
        strands=3,
        segs=18,
        ring_segs=10,
        n_clamps=2,
        hose_mat=tarp,
        braid_mat=cream,
        clamp_mat=brass,
        accent_mat=wood,
        palette=pal,
    )

    # 3. Medium Wide-Bellied Terracotta Oil Storage Jar (offset +X/+Y)
    _add_sculpted_amphora(
        b,
        base_pos=(0.27, 0.14, z_base),
        height=0.72,
        belly_r=0.210,
        body_mat="mk_accent_paint",
        band_mat=brass,
        handle_mat=adobe,
        stopper_mat=wood,
        yaw=math.radians(-38.0),
        segs=28,
        add_handles=True,
        add_stand=False,
    )

    # 4. Glazed Indigo/Teal Spice Amphora (offset -X/-Y)
    _add_sculpted_amphora(
        b,
        base_pos=(-0.31, -0.20, z_base),
        height=0.58,
        belly_r=0.158,
        body_mat="mk_accent_blue",
        band_mat=brass,
        handle_mat=brass,
        stopper_mat=ceramic,
        yaw=math.radians(65.0),
        segs=26,
        add_handles=True,
        add_stand=False,
    )

    # 5. Small Crimson Ceramic Pitcher + Woven Reed Basket with Rolled Cloth + Spice Bowl (front +X/-Y)
    _add_sculpted_amphora(
        b,
        base_pos=(0.08, -0.26, z_base),
        height=0.40,
        belly_r=0.120,
        body_mat="mk_accent_red",
        band_mat=cream,
        handle_mat=brass,
        stopper_mat=None,
        yaw=math.radians(-15.0),
        segs=22,
        add_handles=True,
        add_stand=False,
    )
    # Woven reed basket with spice bowl nestled inside
    basket_prof = [
        (0.11, 0.00), (0.14, 0.05), (0.165, 0.14), (0.175, 0.21), (0.155, 0.22), (0.14, 0.12),
    ]
    b.lathe(basket_prof, center=(0.33, -0.22, z_base), segs=24, mat=tarp, bucket="smooth", closed=False)
    for bz_ring in (0.06, 0.12, 0.18):
        b.ring((0.33, -0.22, z_base + bz_ring), 0.176, 0.158, 0.014, mat=cream, segs=24, bucket="smooth")
    _add_spice_bowl_mound(
        b,
        center=(0.33, -0.22, z_base + 0.15),
        radius=0.13,
        bowl_h=0.085,
        bowl_mat=brass,
        spice_mat="mk_hazard_yellow",
        scoop_mat=wood,
        add_scoop=True,
        yaw=math.radians(40.0),
    )


# ===========================================================================
# 5. arch_checkout_pos_counter (2.40 x 0.88 x 1.05 m) [SMART OBJECT]
# ===========================================================================

def build_arch_checkout_pos_counter(b: Any) -> None:
    """Modern colonial retail POS & checkout counter (2.40 x 0.88 x 1.05 m).

    Smart-Object alignment (`prop_interaction_registry.json`):
      - Bounds: [-1.20..+1.20] x [-0.44..+0.44] x [0.000..1.050]
      - Vendor stands at `+Y` (`y = +1.02`, facing `-Y`, `hand_ik.z = 0.96`)
      - Customers stand at `-Y` (`x = +/-0.576, y = -1.02`, facing `+Y`, `hand_ik.z = 0.96`)
    """
    pal = _retail_palette(b)
    wood = _mat(b, "mkf_weathered_wood", "mk_interior_wall")
    stone = _mat(b, "mkf_ceramic_white", "mk_ceramic_tile")
    brass = _mat(b, "mkf_brass_copper", "mk_accent_paint")

    W, D, H = 2.40, 0.88, 1.05
    hw, hd = W * 0.5, D * 0.5
    deck_z = 0.940  # Countertop top surface = 0.960 m (exact hand_ik_target.z!)
    deck_t = 0.044

    # 1. Recessed dark steel toe-kick plinth + floor leveling shoes (z = 0.000..0.10)
    b.chamfer_box((0.0, 0.0, 0.045), (W - 0.12, D - 0.14, 0.090), cut=0.010, mat="mk_steel_dark", bucket="heavy")
    for sx in (-1.04, -0.35, 0.35, 1.04):
        for sy in (-0.34, 0.34):
            b.cylinder((sx, sy, 0.012), 0.028, 0.024, mat="mk_gunmetal", segs=14, bucket="mech")

    # 2. Main structural counter carcase (z = 0.09..0.916)
    carcase_h = deck_z - deck_t * 0.5 - 0.09
    carcase_zc = 0.09 + carcase_h * 0.5
    b.chamfer_box((0.0, 0.04, carcase_zc), (W - 0.06, D - 0.18, carcase_h), cut=0.012, mat="mk_gunmetal", bucket="plate")

    # 3. Customer-facing architectural fluted slat facade (-Y) + glowing under-lip cove + impulse cubbies
    #    16 vertical fluted timber slats over dark shadow-gap backing
    for si in range(16):
        fx = -1.06 + 2.12 * (si / 15.0)
        # Skip center impulse alcoves? Keep continuous slats on center, open alcoves on ends
        if abs(fx) < 0.42:
            b.chamfer_box((fx, -hd + 0.065, carcase_zc), (0.042, 0.036, carcase_h - 0.04), cut=0.005, mat=wood, bucket="mech")
    # Recessed warm under-counter LED cove strip along full customer front
    b.box((0.0, -hd + 0.055, deck_z - deck_t * 0.5 - 0.018), (W - 0.12, 0.016, 0.016), mat="mk_emissive_warm", bucket="raw")
    # Twin side impulse-buy recessed merchandise display cubbies at x = +/-0.78 on customer side (-Y)
    for sx in (-1.0, 1.0):
        cx = sx * 0.78
        b.chamfer_box((cx, -hd + 0.14, carcase_zc), (0.64, 0.22, carcase_h - 0.08), cut=0.010, mat="mk_steel_dark", bucket="mech")
        for sz in (0.28, 0.54):
            b.box((cx, -hd + 0.13, sz), (0.58, 0.19, 0.020), mat=wood, bucket="fine")
            b.box((cx, -hd + 0.042, sz + 0.018), (0.58, 0.010, 0.022), mat=brass, bucket="fine")
            # Mini impulse goods stocked on shelves (canisters & retail packs)
            for mi, m_mat in enumerate(("mk_accent_blue", "mk_accent_paint", "mk_accent_red")):
                mx = cx - 0.18 + 0.18 * mi
                b.chamfer_box((mx, -hd + 0.12, sz + 0.082), (0.11, 0.09, 0.135), cut=0.008, mat=m_mat, bucket="fine")
    # Customer brushed chrome bag/handbag rail along front (-Y)
    b.cylinder((0.0, -hd + 0.018, 0.78), 0.014, W - 0.24, mat="mk_chrome", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for rx in (-1.02, -0.34, 0.34, 1.02):
        b.tube((rx, -hd + 0.065, 0.78), (rx, -hd + 0.018, 0.78), 0.010, mat=brass, segs=10, bucket="smooth")
    # Front illuminated brand signage plate
    b.atlas_quad((0.0, -hd + 0.045, 0.62), 0.66, 0.18, atlas="signage", region="sector_07_transit", facing="-Y")

    # 4. Chamfered stone/ceramic countertop transaction deck (top at z = 0.962 m, full 2.40 x 0.88)
    b.chamfer_box((0.0, 0.0, deck_z), (W, D, deck_t), cut=0.022, mat=stone, bucket="plate")
    b.chamfer_box((0.0, 0.0, deck_z - deck_t * 0.5 - 0.008), (W - 0.02, D - 0.02, 0.016), cut=0.014, mat=brass, bucket="mech")
    # Flush embedded optical barcode scanner window plate (100% opaque cyan emitter slit!)
    b.chamfer_box((-0.44, -0.06, deck_z + deck_t * 0.5 + 0.003), (0.28, 0.22, 0.010), cut=0.005, mat="mk_steel_dark", bucket="fine")
    b.box((-0.44, -0.06, deck_z + deck_t * 0.5 + 0.008), (0.20, 0.024, 0.004), mat="mk_emissive_cyan", bucket="raw")

    # 5. Low-profile POS register MFD terminal + customer keypad + receipt printer (strictly <= z = 1.050!)
    #    Low wedge-angled recessed MFD screen (vendor facing +Y, top capped at z = 1.050)
    top_z = deck_z + deck_t * 0.5  # 0.962 m
    b.chamfer_box((0.06, 0.04, top_z + 0.028), (0.42, 0.24, 0.056), cut=0.010, mat="mk_gunmetal", bucket="mech")
    t3.add_recessed_mfd_bezel_screen(
        b,
        center=(0.06, 0.08, top_z + 0.046),
        width=0.34,
        height=0.072,
        depth=0.052,
        tile="cargo_manifest",
        hood_depth=0.018,
        rot=(math.radians(-42.0), 0.0, math.pi),
        bezel_mat="gunmetal",
        recess_mat="dark",
        key_mat="ceramic",
        led_mat="emi_cyan",
        palette=pal,
    )
    # Customer-facing compact contactless cred-stick keypad facing -Y (capped at z = 1.045)
    t3.add_keypad_access_terminal(
        b,
        center=(0.56, -0.18, top_z + 0.040),
        width=0.14,
        height=0.11,
        depth=0.042,
        rot=(math.radians(-52.0), 0.0, 0.0),
        housing_mat="gunmetal",
        recess_mat="dark",
        key_mat="ceramic",
        scan_mat="emi_cyan",
        status_mat="emi_green",
        palette=pal,
    )
    # Compact thermal receipt printer + brass cash-tray organizer on right/left
    b.chamfer_box((-0.86, 0.10, top_z + 0.042), (0.22, 0.22, 0.084), cut=0.010, mat="mk_armor_hull", bucket="mech")
    b.box((-0.86, 0.04, top_z + 0.084), (0.14, 0.018, 0.008), mat=stone, bucket="fine")
    b.chamfer_box((0.92, 0.08, top_z + 0.032), (0.30, 0.24, 0.064), cut=0.008, mat=wood, bucket="mech")

    # 6. Vendor-facing rear (+Y): lockable cash drawers, louver vents, cable junction box & braided looms
    for dx in (-0.76, 0.76):
        for dz in (0.68, 0.44):
            t3.add_recessed_drawer_pull_front(
                b,
                center=(dx, hd - 0.06, dz),
                width=0.62,
                height=0.20,
                thick=0.026,
                rot=(0.0, 0.0, math.pi),
                front_mat="hull",
                recess_mat="dark",
                pull_mat="chrome",
                trim_mat="gunmetal",
                palette=pal,
            )
    # Rear equipment cooling louver grille + lock latch + under-counter cable junction box & looms
    t3.add_angled_louver_vent_grille(
        b,
        center=(-0.76, hd - 0.055, 0.21),
        width=0.56,
        height=0.18,
        depth=0.052,
        blade_count=5,
        rot=(0.0, 0.0, math.pi),
        palette=pal,
    )
    t3.add_compression_latch_handle(
        b,
        center=(0.76, hd - 0.055, 0.22),
        width=0.12,
        height=0.08,
        depth=0.032,
        rot=(0.0, 0.0, math.pi),
        palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b,
        center=(0.0, hd - 0.09, 0.34),
        width=0.24,
        height=0.20,
        depth=0.075,
        glands_bottom=3,
        glands_side=1,
        rot=(0.0, 0.0, math.pi),
        palette=pal,
    )
    for sx in (-0.08, 0.08):
        t3.add_braided_hose_loom(
            b,
            p0=(sx, hd - 0.12, 0.44),
            p1=(sx * 2.2, hd - 0.18, 0.62),
            p2=(sx * 1.4, hd - 0.18, 0.78),
            p3=(sx, 0.12, 0.89),
            radius=0.011,
            strands=3,
            segs=14,
            ring_segs=8,
            n_clamps=2,
            palette=pal,
        )


# ===========================================================================
# 6. arch_kitchen_counter_compact (2.10 x 0.68 x 2.10 m) [SMART OBJECT]
# ===========================================================================

def build_arch_kitchen_counter_compact(b: Any) -> None:
    """Compact full-height apartment/galley kitchenette ensemble (2.10 x 0.68 x 2.10 m).

    Smart-Object alignment (`prop_interaction_registry.json`):
      - Bounds: [-1.05..+1.05] x [-0.34..+0.34] x [0.000..2.100]
      - User stands at `-Y` (`y = -0.92`, facing `+Y`), `hand_ik_target = [0, -0.374, 0.92]`
      - Countertop surface at exact `z = 0.920 m`; overhead cabinets recessed toward `+Y` wall.
    """
    pal = _retail_palette(b)
    wood = _mat(b, "mkf_weathered_wood", "mk_interior_wall")
    ceramic = _mat(b, "mkf_ceramic_white", "mk_ceramic_tile")
    brass = _mat(b, "mkf_brass_copper", "mk_accent_paint")

    W, D, H = 2.10, 0.68, 2.10
    hw, hd = W * 0.5, D * 0.5
    top_z = 0.920
    top_t = 0.042

    # 1. Recessed toe-kick plinth (z = 0.000..0.10) + under-fridge louver vent
    b.chamfer_box((0.0, 0.03, 0.048), (W - 0.04, D - 0.08, 0.096), cut=0.008, mat="mk_steel_dark", bucket="heavy")
    t3.add_angled_louver_vent_grille(
        b,
        center=(-0.66, -hd + 0.055, 0.050),
        width=0.56,
        height=0.072,
        depth=0.042,
        blade_count=3,
        palette=pal,
    )

    # 2. Lower base cabinetry (z = 0.096..0.878):
    #    Left bay: stainless compact chill-fridge; Center: sink base; Right: smart convection oven
    base_h = top_z - top_t - 0.096  # 0.782 m
    base_zc = 0.096 + base_h * 0.5
    b.chamfer_box((0.0, 0.025, base_zc), (W - 0.02, D - 0.06, base_h), cut=0.010, mat=wood, bucket="plate")

    # Left bay (-0.68): compact brushed-steel fridge door + vertical chrome handle + temp status strip
    b.chamfer_box((-0.68, -hd + 0.044, base_zc), (0.64, 0.032, base_h - 0.02), cut=0.008, mat="mk_armor_hull", bucket="plate")
    b.cylinder((-0.42, -hd + 0.014, base_zc + 0.04), 0.010, 0.52, mat="mk_chrome", segs=14, bucket="smooth")
    for sz in (-0.22, 0.22):
        b.tube((-0.42, -hd + 0.036, base_zc + 0.04 + sz), (-0.42, -hd + 0.014, base_zc + 0.04 + sz), 0.008, mat="mk_gunmetal", segs=8, bucket="smooth")
    b.box((-0.68, -hd + 0.024, base_zc + 0.30), (0.14, 0.008, 0.028), mat="mk_steel_dark", bucket="fine")
    b.box((-0.68, -hd + 0.020, base_zc + 0.30), (0.09, 0.004, 0.012), mat="mk_emissive_cyan", bucket="raw")

    # Center bay (0.0): sink cabinet with 3 stacked recessed drawer fronts
    for dz, dh in ((0.74, 0.18), (0.50, 0.24), (0.23, 0.24)):
        t3.add_recessed_drawer_pull_front(
            b,
            center=(0.0, -hd + 0.038, dz),
            width=0.64,
            height=dh,
            thick=0.026,
            front_mat="hull",
            recess_mat="dark",
            pull_mat="chrome",
            trim_mat="gunmetal",
            palette=pal,
        )

    # Right bay (+0.68): built-in induction oven with dark opaque ceramic viewing bezel (ZERO glass!),
    # horizontal chrome handle, rotary dials & MFD timer
    b.chamfer_box((0.68, -hd + 0.044, base_zc), (0.64, 0.032, base_h - 0.02), cut=0.008, mat="mk_gunmetal", bucket="plate")
    # Dark opaque ceramic oven door window recess + warm interior filament bar
    b.chamfer_box((0.68, -hd + 0.026, base_zc - 0.04), (0.48, 0.018, 0.36), cut=0.010, mat="mk_ceramic_tile", bucket="mech")
    b.box((0.68, -hd + 0.030, base_zc + 0.06), (0.36, 0.008, 0.010), mat="mk_emissive_amber", bucket="raw")
    # Horizontal brushed-chrome oven pull bar
    b.cylinder((0.68, -hd + 0.014, base_zc + 0.20), 0.011, 0.48, mat="mk_chrome", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for sx in (0.48, 0.88):
        b.tube((sx, -hd + 0.034, base_zc + 0.20), (sx, -hd + 0.014, base_zc + 0.20), 0.009, mat="mk_gunmetal", segs=8, bucket="smooth")
    # 4 knurled rotary temperature dials + compact digital timer MFD above oven door
    for di in range(4):
        dx = 0.44 + 0.16 * di
        if abs(dx - 0.68) < 0.10:
            continue
        b.cylinder((dx, -hd + 0.016, base_zc + 0.31), 0.020, 0.024, mat="mk_chrome", segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_recessed_mfd_bezel_screen(
        b,
        center=(0.68, -hd + 0.038, base_zc + 0.31),
        width=0.22,
        height=0.095,
        depth=0.040,
        tile="reactor_core",
        hood_depth=0.010,
        palette=pal,
    )

    # 3. Chamfered stone prep countertop (exact z = 0.920 m!) + sink, faucet, induction hob & kettle
    b.chamfer_box((0.0, 0.0, top_z - top_t * 0.5), (W, D, top_t), cut=0.014, mat=ceramic, bucket="plate")
    # Recessed stainless steel sink basin (center x = 0.0)
    b.chamfer_box((0.0, -0.02, top_z + 0.002), (0.56, 0.44, 0.012), cut=0.012, mat="mk_chrome", bucket="mech")
    b.box((0.0, -0.02, top_z + 0.001), (0.48, 0.36, 0.014), mat="mk_steel_dark", bucket="fine")
    b.ring((0.0, -0.02, top_z + 0.008), 0.044, 0.018, 0.006, mat="mk_chrome", segs=18, bucket="smooth")
    # Swept swan-neck chrome gooseneck faucet + mixer valve lever
    faucet_pts = [
        Vector((0.0, 0.21, top_z)),
        Vector((0.0, 0.21, top_z + 0.18)),
        Vector((0.0, 0.16, top_z + 0.28)),
        Vector((0.0, 0.06, top_z + 0.27)),
        Vector((0.0, 0.02, top_z + 0.20)),
    ]
    b.sweep_polyline(faucet_pts, radius=0.012, ring_segs=12, mat="mk_chrome", bucket="smooth")
    b.cylinder((0.0, 0.21, top_z + 0.025), 0.026, 0.050, mat="mk_chrome", segs=16, bucket="smooth")
    b.tube((0.0, 0.21, top_z + 0.042), (0.075, 0.19, top_z + 0.065), 0.007, mat="mk_chrome", segs=8, bucket="smooth")

    # Right induction cooktop with twin cast-iron burner rings & subtle amber heat halos
    b.chamfer_box((0.68, -0.02, top_z + 0.005), (0.58, 0.46, 0.010), cut=0.010, mat="mk_ceramic_tile", bucket="mech")
    for bx, by, br in ((0.54, -0.08, 0.10), (0.81, 0.06, 0.115)):
        b.ring((bx, by, top_z + 0.013), br, br - 0.018, 0.008, mat="mk_steel_dark", segs=22, bucket="mech")
        b.ring((bx, by, top_z + 0.011), br * 0.68, br * 0.56, 0.004, mat="mk_emissive_amber", segs=20, bucket="raw")

    # Left prep zone: butcher-block cutting board + lathed kettle + 2 ceramic mugs
    b.chamfer_box((-0.62, -0.06, top_z + 0.014), (0.38, 0.28, 0.028), cut=0.010, mat=wood, bucket="mech")
    kettle_prof = [(0.075, 0.0), (0.088, 0.04), (0.076, 0.14), (0.058, 0.20), (0.042, 0.22)]
    b.lathe(kettle_prof, center=(-0.86, 0.10, top_z), segs=22, mat="mk_chrome", bucket="smooth", closed=False)
    for mx in (-0.42, -0.33):
        b.cylinder((mx, 0.16, top_z + 0.048), 0.036, 0.096, mat=ceramic, segs=16, bucket="smooth")

    # 4. Tiled backsplash wall (z = 0.92..1.48, y = +hd - 0.04) + utensil rail + task light strip
    b.box((0.0, hd - 0.025, 1.20), (W - 0.02, 0.048, 0.56), mat=ceramic, bucket="plate")
    # Horizontal brushed brass utensil bar + 4 hanging kitchen utensils
    b.cylinder((-0.34, hd - 0.072, 1.32), 0.008, 0.96, mat=brass, segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for ux in (-0.72, -0.48, -0.22, 0.02):
        b.tube((ux, hd - 0.072, 1.32), (ux, hd - 0.072, 1.12), 0.006, mat="mk_chrome", segs=8, bucket="smooth")
        b.cylinder((ux, hd - 0.072, 1.09), 0.030, 0.010, mat="mk_gunmetal", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    # Wall power outlet junction box
    t3.add_cable_gland_junction_box(
        b,
        center=(-0.86, hd - 0.062, 1.12),
        width=0.14,
        height=0.10,
        depth=0.042,
        glands_bottom=1,
        glands_side=0,
        palette=pal,
    )
    # Warm under-cabinet LED task strip
    b.box((0.0, hd - 0.16, 1.472), (W - 0.14, 0.026, 0.014), mat="mk_emissive_warm", bucket="raw")

    # 5. Overhead recessed wall cabinets + stainless extractor range hood (z = 1.48..2.100 exact!)
    #    Depth = 0.34 m against rear wall (`y in [0.00, +0.34]`) so front `-Y` stays open for cooking!
    upper_h = 0.54
    upper_zc = 1.48 + upper_h * 0.5
    upper_y = hd - 0.17
    for sx in (-0.68, 0.0):
        b.chamfer_box((sx, upper_y, upper_zc), (0.68, 0.34, upper_h), cut=0.010, mat=wood, bucket="plate")
        for sub in (-0.165, 0.165):
            b.chamfer_box((sx + sub, upper_y - 0.176, upper_zc), (0.31, 0.022, upper_h - 0.04), cut=0.006, mat=ceramic, bucket="plate")
            b.cylinder((sx + sub - (0.11 if sub > 0 else -0.11), upper_y - 0.20, upper_zc - 0.12), 0.008, 0.16, mat="mk_chrome", segs=10, bucket="smooth")

    # Sloped stainless range extractor hood above right cooktop (x = +0.68)
    hood_prof = [
        (-0.19, 0.00), (0.17, 0.00), (0.17, 0.54),
        (0.02, 0.54), (-0.19, 0.14),
    ]
    b.extrude_poly(hood_prof, 0.68, axis="X", center=(0.68, upper_y, 1.48), mat="mk_armor_hull", bucket="mech")
    # Angled grease-filter louver grille underneath hood
    t3.add_angled_louver_vent_grille(
        b,
        center=(0.68, upper_y - 0.02, 1.49),
        width=0.56,
        height=0.24,
        depth=0.044,
        blade_count=6,
        rot=(math.pi * 0.5, 0.0, 0.0),
        palette=pal,
    )
    # Top architectural crown trim capping cleanly at exact z = 2.100 m (recessed within y <= +0.340)
    t3.add_architectural_coping_drip_trim(
        b,
        center=(0.0, upper_y - 0.015, H - 0.040),
        length=W,
        width=0.31,
        height=0.080,
        joints=2,
        coping_mat="hull",
        trim_mat="gunmetal",
        drip_mat="dark",
        cleat_mat="chrome",
        palette=pal,
    )


# ===========================================================================
# 7. arch_retail_shelf_aisle (2.60 x 0.78 x 2.05 m)
# ===========================================================================

def build_arch_retail_shelf_aisle(b: Any) -> None:
    """Double-sided commercial retail gondola shelving aisle stocked with merchandise (2.60 x 0.78 x 2.05 m)."""
    pal = _retail_palette(b)
    wood = _mat(b, "mkf_weathered_wood", "mk_interior_wall")
    ceramic = _mat(b, "mkf_ceramic_white", "mk_ceramic_tile")
    brass = _mat(b, "mkf_brass_copper", "mk_accent_paint")

    W, D, H = 2.60, 0.78, 2.05
    hw, hd = W * 0.5, D * 0.5

    # 1. Heavy steel base deck plinth + rubber bumper kick-rails (z = 0.000..0.14)
    b.chamfer_box((0.0, 0.0, 0.070), (W, D, 0.140), cut=0.016, mat="mk_gunmetal", bucket="heavy")
    for sy in (-1.0, 1.0):
        b.chamfer_box((0.0, sy * (hd - 0.012), 0.045), (W - 0.04, 0.024, 0.052), cut=0.005, mat="mk_upholstery", bucket="mech")

    # 2. Three heavy vertical spine stanchions + central ribbed pegboard divider wall
    for ux in (-1.18, 0.0, 1.18):
        b.chamfer_box((ux, 0.0, 1.04), (0.085, 0.11, 1.80), cut=0.008, mat="mk_steel_frame", bucket="mech")
        for sy in (-1.0, 1.0):
            t3.add_gusset_bracket_rib(
                b,
                center=(ux, sy * 0.17, 0.24),
                length=0.22,
                height=0.20,
                thick=0.022,
                flange_w=0.044,
                rot=(0.0, 0.0, math.pi * 0.5 if sy > 0 else -math.pi * 0.5),
                palette=pal,
            )
    # Corrugated slotted pegboard center divider panels between uprights
    for bx in (-0.59, 0.59):
        t3.add_corrugated_ribbed_sheet_panel(
            b,
            center=(bx, 0.0, 1.02),
            width=1.10,
            height=1.70,
            depth=0.045,
            ribs=9,
            sheet_mat="hull",
            frame_mat="gunmetal",
            rivet_mat="chrome",
            palette=pal,
        )

    # 3. Four tiered dual-sided cantilevered display shelves + illuminated price strips + stocked goods
    shelf_zs = (0.48, 0.88, 1.28, 1.66)
    prod_mats = ("mk_accent_blue", "mk_accent_paint", "mk_accent_red", ceramic, "mk_hazard_yellow", brass)
    for si, sz in enumerate(shelf_zs):
        shelf_d = 0.30 - si * 0.018
        for sy in (-1.0, 1.0):
            cy = sy * (0.045 + shelf_d * 0.5)
            # Cantilevered metal shelf deck + angled price-channel extrusion + warm LED under-glow
            b.chamfer_box((0.0, cy, sz), (W - 0.10, shelf_d, 0.026), cut=0.005, mat="mk_armor_hull", bucket="plate")
            b.chamfer_box((0.0, sy * (0.045 + shelf_d), sz - 0.004), (W - 0.08, 0.018, 0.036), cut=0.004, mat="mk_steel_dark", bucket="fine")
            b.box((0.0, sy * (0.045 + shelf_d - 0.024), sz - 0.018), (W - 0.16, 0.014, 0.008), mat="mk_emissive_warm", bucket="raw")
            # Wire shelf dividers
            for dx in (-0.84, -0.32, 0.32, 0.84):
                b.tube((dx, sy * 0.055, sz + 0.045), (dx, sy * (0.045 + shelf_d - 0.01), sz + 0.045), 0.005, mat="mk_chrome", segs=8, bucket="smooth")

            # Diverse stocked merchandise boxes, cylindrical canisters & retail totes on every shelf
            for pi in range(7):
                px = -1.04 + 0.345 * pi
                m_col = prod_mats[(pi + si * 2 + (0 if sy < 0 else 1)) % len(prod_mats)]
                pz0 = sz + 0.014
                kind = (pi + si) % 3
                if kind == 0:
                    # Pair of chamfered consumer electronics/ration boxes
                    b.chamfer_box((px - 0.055, cy, pz0 + 0.115), (0.11, shelf_d * 0.72, 0.23), cut=0.008, mat=m_col, bucket="fine")
                    b.chamfer_box((px + 0.065, cy, pz0 + 0.095), (0.11, shelf_d * 0.68, 0.19), cut=0.008, mat=ceramic, bucket="fine")
                elif kind == 1:
                    # 3 cylindrical beverage / canister packs
                    for ci in (-0.075, 0.0, 0.075):
                        b.cylinder((px + ci, cy, pz0 + 0.105), 0.036, 0.21, mat=m_col, segs=14, bucket="smooth")
                        b.cylinder((px + ci, cy, pz0 + 0.214), 0.026, 0.012, mat="mk_chrome", segs=12, bucket="fine")
                else:
                    # Ribbed retail storage tote with front label
                    b.chamfer_box((px, cy, pz0 + 0.095), (0.24, shelf_d * 0.78, 0.19), cut=0.012, mat=wood if si == 0 else m_col, bucket="mech")
                    b.box((px, sy * (0.045 + shelf_d * 0.90), pz0 + 0.11), (0.11, 0.010, 0.044), mat=ceramic, bucket="fine")

    # 4. Top illuminated aisle header canopy & signage beam (capping cleanly at z = 2.050 m)
    b.chamfer_box((0.0, 0.0, H - 0.085), (W, 0.36, 0.170), cut=0.016, mat="mk_gunmetal", bucket="heavy")
    for sy, face in ((-1.0, "-Y"), (1.0, "+Y")):
        b.box((0.0, sy * 0.184, H - 0.022), (W - 0.18, 0.010, 0.016), mat="mk_emissive_cyan", bucket="raw")
        b.atlas_quad((0.0, sy * 0.185, H - 0.095), 0.95, 0.12, atlas="signage", region="sector_07_transit", facing=face)
    # End-cap protective steel bumper hoops at +/-X
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * (hw - 0.032), 0.0, 1.02), (0.058, D - 0.08, 1.76), cut=0.012, mat="mk_steel_frame", bucket="mech")


# ===========================================================================
# 8. arch_window_display_plinth (1.80 x 0.75 x 1.15 m)
# ===========================================================================

def build_arch_window_display_plinth(b: Any) -> None:
    """Boutique storefront window display plinth & hero merchandise showcase (1.80 x 0.75 x 1.15 m).

    ZERO translucent glass domes or panels — open museum-grade stepped ceramic/walnut
    podium with holographic spec projector emitter, sculpted brass astrolabe centerpiece,
    boutique helmet bust, folded textiles & angled MFD spec plaque.
    """
    pal = _retail_palette(b)
    wood = _mat(b, "mkf_weathered_wood", "mk_interior_wall")
    stone = _mat(b, "mkf_ceramic_white", "mk_ceramic_tile")
    brass = _mat(b, "mkf_brass_copper", "mk_accent_paint")
    cloth = _mat(b, "mkf_canvas_cream", "mk_upholstery")

    W, D, H = 1.80, 0.75, 1.15
    hw, hd = W * 0.5, D * 0.5

    # 1. Recessed shadow-gap brass plinth base + warm floor-wash LED cove (z = 0.000..0.09)
    b.chamfer_box((0.0, 0.0, 0.042), (W - 0.10, D - 0.10, 0.084), cut=0.014, mat="mk_steel_dark", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.092), (W - 0.04, D - 0.04, 0.018), cut=0.012, mat=brass, bucket="mech")
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * (hd - 0.052), 0.082), (W - 0.16, 0.010, 0.010), mat="mk_emissive_warm", bucket="raw")

    # 2. Main architectural two-tone stone & walnut showcase podium (z = 0.10..0.68)
    pod_h = 0.56
    pod_zc = 0.10 + pod_h * 0.5
    b.chamfer_box((0.0, 0.0, pod_zc), (W, D, pod_h), cut=0.032, mat=stone, bucket="plate")
    # Recessed walnut architectural fluting inlay along front (-Y) and sides (+/-X)
    for fi in range(11):
        fx = -0.72 + 0.144 * fi
        b.chamfer_box((fx, -hd + 0.008, pod_zc), (0.046, 0.022, pod_h - 0.14), cut=0.005, mat=wood, bucket="mech")
    # Top architectural brass coping trim framing display deck
    t3.add_architectural_coping_drip_trim(
        b,
        center=(0.0, 0.0, 0.68),
        length=W - 0.02,
        width=D - 0.02,
        height=0.048,
        joints=2,
        coping_mat=stone,
        trim_mat=brass,
        drip_mat="dark",
        cleat_mat=brass,
        palette=pal,
    )
    # Front illuminated brand nameplate & rear service access latch
    b.atlas_quad((0.0, -hd - 0.002, 0.38), 0.54, 0.14, atlas="signage", region="hydro_dome_a", facing="-Y")
    t3.add_compression_latch_handle(
        b,
        center=(0.0, hd - 0.014, 0.38),
        width=0.14,
        height=0.09,
        depth=0.032,
        rot=(0.0, 0.0, math.pi),
        palette=pal,
    )

    deck_z = 0.704

    # 3. Center hero riser + opaque holo emitter lens + sculpted brass/chrome astrolabe centerpiece (z = 1.150 exact!)
    b.chamfer_box((0.0, 0.02, deck_z + 0.055), (0.56, 0.46, 0.110), cut=0.028, mat=wood, bucket="plate")
    t3.add_holo_projector_emitter_lens(
        b,
        center=(0.0, 0.02, deck_z + 0.110),
        radius=0.145,
        height=0.072,
        housing_mat=brass,
        baffle_mat="dark",
        ring_mat="chrome",
        emitter_mat="emi_cyan",
        palette=pal,
    )
    # Sculpted triple-gimbal gilded astrolabe / chronometer sculpture above emitter (top at z = 1.150)
    astro_zc = deck_z + 0.305  # ~1.009 m -> outer ring radius 0.141 -> z_max = 1.150 m exact!
    b.cylinder((0.0, 0.02, deck_z + 0.185), 0.018, 0.10, mat=brass, segs=16, bucket="smooth")
    b.ring((0.0, 0.02, astro_zc), 0.141, 0.122, 0.018, mat=brass, segs=32, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, 0.02, astro_zc), 0.114, 0.098, 0.016, mat="mk_chrome", segs=28, bucket="smooth", rot=(math.radians(55), math.radians(35), 0.0))
    b.ring((0.0, 0.02, astro_zc), 0.086, 0.072, 0.014, mat=brass, segs=24, bucket="smooth", rot=(math.radians(-40), math.radians(70), 0.0))
    b.sphere((0.0, 0.02, astro_zc), 0.036, mat="mk_emissive_warm", u_segs=20, v_segs=14, bucket="smooth")

    # 4. Left boutique riser (-0.58): sculpted ceramic/titanium flight-helmet bust on chrome pedestal
    b.chamfer_box((-0.58, 0.04, deck_z + 0.038), (0.42, 0.38, 0.076), cut=0.022, mat=stone, bucket="plate")
    b.cylinder((-0.58, 0.04, deck_z + 0.145), 0.022, 0.14, mat="mk_chrome", segs=16, bucket="smooth")
    b.cylinder((-0.58, 0.04, deck_z + 0.084), 0.085, 0.016, mat=brass, segs=20, bucket="mech")
    # Sculpted opaque flight helmet (shell + opaque gold/chrome visor + ear pods — zero glass!)
    b.sphere((-0.58, 0.04, deck_z + 0.285), (0.125, 0.145, 0.135), mat="mk_accent_blue", u_segs=24, v_segs=16, bucket="smooth")
    b.sphere((-0.58, -0.045, deck_z + 0.285), (0.098, 0.075, 0.072), mat=brass, u_segs=20, v_segs=12, bucket="smooth")
    for sx in (-0.125, 0.125):
        b.cylinder((-0.58 + sx, 0.04, deck_z + 0.275), 0.038, 0.024, mat="mk_gunmetal", segs=16, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))

    # 5. Right boutique riser (+0.58): folded luxury textiles + gilded urn + angled MFD spec plaque
    b.chamfer_box((0.58, 0.04, deck_z + 0.038), (0.42, 0.38, 0.076), cut=0.022, mat=stone, bucket="plate")
    for fi, fm in enumerate(("mk_accent_red", cloth, "mk_accent_blue")):
        b.chamfer_box((0.49, 0.09, deck_z + 0.096 + fi * 0.042), (0.20, 0.22, 0.038), cut=0.010, mat=fm, bucket="plate")
    _add_sculpted_amphora(
        b,
        base_pos=(0.69, 0.08, deck_z + 0.076),
        height=0.28,
        belly_r=0.082,
        body_mat=brass,
        band_mat="mk_chrome",
        handle_mat=brass,
        segs=20,
        add_handles=True,
    )
    t3.add_recessed_mfd_bezel_screen(
        b,
        center=(0.58, -0.15, deck_z + 0.105),
        width=0.24,
        height=0.14,
        depth=0.042,
        tile="flight_departures",
        hood_depth=0.012,
        rot=(math.radians(-42.0), 0.0, 0.0),
        palette=pal,
    )

    # 6. Twin slim rear brass directional gallery spot-stanchions framing showcase cleanly within bounds
    for sx in (-1.0, 1.0):
        px = sx * (hw - 0.12)
        py = hd - 0.09
        b.cylinder((px, py, deck_z + 0.19), 0.012, 0.38, mat=brass, segs=12, bucket="smooth")
        b.cylinder((px - sx * 0.05, py - 0.06, deck_z + 0.39), 0.026, 0.072, mat="mk_gunmetal", segs=14, bucket="mech", rot=(math.radians(48), 0.0, sx * 0.4))
        b.cylinder((px - sx * 0.07, py - 0.08, deck_z + 0.365), 0.019, 0.010, mat="mk_emissive_warm", segs=12, bucket="raw", rot=(math.radians(48), 0.0, sx * 0.4))


# ===========================================================================
# 9. arch_stockroom_pallet_rack (2.60 x 0.92 x 2.40 m)
# ===========================================================================

def build_arch_stockroom_pallet_rack(b: Any) -> None:
    """Heavy 3-tier slatted steel warehouse pallet rack with loaded pallets, cargo crates & drums (2.60 x 0.92 x 2.40 m)."""
    pal = _industrial_palette(b)
    wood = _mat(b, "mkf_weathered_wood", "mk_interior_wall")

    W, D, H = 2.60, 0.92, 2.40
    hw, hd = W * 0.5, D * 0.5

    # 1. Four perforated steel C-channel uprights + floor anchor plates + yellow forklift corner guards
    ux_off = hw - 0.085
    uy_off = hd - 0.110
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px, py = sx * ux_off, sy * uy_off
            b.chamfer_box((px, py, H * 0.5), (0.082, 0.082, H), cut=0.008, mat="mk_accent_blue", bucket="mech")
            t3.add_machined_anchor_flange(
                b,
                center=(px, py, 0.000),
                outer_r=0.074,
                inner_r=0.036,
                height=0.028,
                bolt_count=4,
                gusset_count=2,
                mat="gunmetal",
                gasket_mat="dark",
                bolt_mat="chrome",
                palette=pal,
            )
        # Yellow hazard forklift bumper guards on front columns (-Y), flush within [-hw..hw, -hd..hd]
        b.chamfer_box((sx * ux_off, -uy_off - 0.008, 0.16), (0.110, 0.105, 0.30), cut=0.012, mat="mk_hazard_yellow", bucket="mech")
        # End-frame steel K-bracing diagonal struts between front & rear columns
        for zb, zt in ((0.18, 0.92), (0.92, 1.66), (1.66, 2.34)):
            b.beam((sx * ux_off, -uy_off, zb), (sx * ux_off, uy_off, zt), 0.036, 0.036, mat="mk_steel_frame", bucket="mech")
            b.beam((sx * ux_off, -uy_off, zt), (sx * ux_off, uy_off, zt), 0.042, 0.042, mat="mk_steel_frame", bucket="mech")

    # 2. Three heavy safety-orange stepped load-beam tiers (z = 0.06, 0.88, 1.66) + grated steel decks
    tier_zs = (0.06, 0.88, 1.66)
    for ti, tz in enumerate(tier_zs):
        for sy in (-1.0, 1.0):
            b.chamfer_box((0.0, sy * uy_off, tz), (W - 0.10, 0.064, 0.110), cut=0.008, mat="mk_accent_paint", bucket="heavy")
            # Riveted beam-end connector gusset plates (strictly inside +/-hd)
            for sx in (-1.0, 1.0):
                t3.add_recessed_hex_bolt_plate(
                    b,
                    center=(sx * (ux_off - 0.05), sy * (uy_off + 0.030), tz),
                    width=0.11,
                    height=0.16,
                    thick=0.016,
                    cols=2,
                    rows=2,
                    bolt_r=0.007,
                    rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi),
                    plate_mat="gunmetal",
                    bolt_mat="chrome",
                    recess_mat="dark",
                    palette=pal,
                )
        # Wire-mesh grated decking resting between front & rear load beams
        t3.add_grated_trench_frame(
            b,
            center=(0.0, 0.0, tz + 0.048),
            length=W - 0.24,
            width=D - 0.22,
            depth=0.034,
            bar_pitch=0.18,
            frame_mat="frame",
            grate_mat="grate",
            trough_mat="dark",
            bolt_mat="chrome",
            palette=pal,
        )

    # Top front & rear structural tie-beams capping cleanly at z = 2.400 m + load-limit signage
    for sy in (-1.0, 1.0):
        b.chamfer_box((0.0, sy * uy_off, H - 0.036), (W - 0.04, 0.064, 0.072), cut=0.006, mat="mk_steel_frame", bucket="mech")
    b.atlas_quad((0.0, -uy_off - 0.036, 1.66), 0.44, 0.10, atlas="signage", region="mag_lock_deck", facing="-Y")

    # 3. Loaded wooden pallets + strapped cargo crates & ribbed industrial drums across all 3 tiers
    #    Tier 0 (z_deck = 0.125): Left pallet with 2 ribbed cargo crates; Right pallet with 3 industrial drums
    z0 = 0.125
    _add_wooden_pallet(b, (-0.60, 0.0, z0), 1.12, 0.78, 0.12, wood_mat=wood)
    _add_cargo_crate(b, (-0.86, 0.0, z0 + 0.12), (0.50, 0.68, 0.56), body_mat="mk_armor_hull", frame_mat="mk_gunmetal", strap_mat="mk_hazard_yellow")
    _add_cargo_crate(b, (-0.32, 0.0, z0 + 0.12), (0.50, 0.66, 0.48), body_mat="mk_accent_paint", frame_mat="mk_steel_dark", strap_mat="mk_chrome")

    _add_wooden_pallet(b, (0.60, 0.0, z0), 1.12, 0.78, 0.12, wood_mat=wood)
    for dx, dmat in ((0.28, "mk_accent_blue"), (0.62, "mk_accent_red"), (0.94, "mk_gunmetal")):
        _add_drum_canister(b, (dx, 0.02, z0 + 0.12), 0.155, 0.56, body_mat=dmat, rib_mat="mk_steel_dark")

    #    Tier 1 (z_deck = 0.945): Left pallet with double-stacked alloy crates; Right pallet with strapped industrial cargo
    z1 = 0.945
    _add_wooden_pallet(b, (-0.60, 0.0, z1), 1.12, 0.78, 0.12, wood_mat=wood)
    _add_cargo_crate(b, (-0.60, 0.0, z1 + 0.12), (1.02, 0.70, 0.50), body_mat="mk_concrete", frame_mat="mk_gunmetal", strap_mat="mk_accent_red")

    _add_wooden_pallet(b, (0.60, 0.0, z1), 1.12, 0.78, 0.12, wood_mat=wood)
    _add_cargo_crate(b, (0.34, 0.0, z1 + 0.12), (0.48, 0.68, 0.44), body_mat="mk_accent_blue", frame_mat="mk_steel_frame", strap_mat="mk_hazard_yellow")
    _add_cargo_crate(b, (0.86, 0.0, z1 + 0.12), (0.48, 0.68, 0.52), body_mat="mk_armor_hull", frame_mat="mk_gunmetal", strap_mat="mk_chrome")

    #    Tier 2 (z_deck = 1.725): Top pallets with heavy sealed crates cleanly below z = 2.38
    z2 = 1.725
    _add_wooden_pallet(b, (-0.60, 0.0, z2), 1.12, 0.78, 0.11, wood_mat=wood)
    _add_cargo_crate(b, (-0.60, 0.0, z2 + 0.11), (0.98, 0.68, 0.50), body_mat="mk_gunmetal", frame_mat="mk_steel_frame", strap_mat="mk_hazard_yellow")

    _add_wooden_pallet(b, (0.60, 0.0, z2), 1.12, 0.78, 0.11, wood_mat=wood)
    _add_cargo_crate(b, (0.36, 0.0, z2 + 0.11), (0.46, 0.64, 0.46), body_mat="mk_accent_paint", frame_mat="mk_steel_dark", strap_mat="mk_chrome")
    _add_cargo_crate(b, (0.86, 0.0, z2 + 0.11), (0.46, 0.64, 0.42), body_mat="mk_armor_hull", frame_mat="mk_gunmetal", strap_mat="mk_accent_blue")


# ===========================================================================
# 10. arch_server_rack_bay (0.95 x 0.85 x 2.25 m)
# ===========================================================================

def build_arch_server_rack_bay(b: Any) -> None:
    """42U aerospace/corporate data-center server rack cabinet (0.95 x 0.85 x 2.25 m) with
    hot-swap blade sleds, angled intake louvers, KVM MFD terminal, breaker panel, braided
    fiber-optic cable looms, cooling-fin exhaust heatsinks & top fan shrouds.
    Front faces `-Y`, rear `+Y`. Exact bounds: 0.95 x 0.85 x 2.25 m, z_min = 0.000.
    """
    pal = _industrial_palette(b)
    W, D, H = 0.95, 0.85, 2.25
    hw, hd = W * 0.5, D * 0.5

    # 1. Heavy welded steel seismic plinth + 4 leveling feet (z = 0.000..0.11)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.cylinder((sx * (hw - 0.08), sy * (hd - 0.08), 0.018), 0.040, 0.036, mat="mk_upholstery", segs=16, bucket="smooth")
            b.cylinder((sx * (hw - 0.08), sy * (hd - 0.08), 0.044), 0.020, 0.022, mat="mk_chrome", segs=12, bucket="fine")
    b.chamfer_box((0.0, 0.0, 0.075), (W, D, 0.078), cut=0.014, mat="mk_steel_dark", bucket="heavy")

    # 2. Structural rack cage: 4 corner steel posts + corrugated side armor panels + hinges/latches
    cage_h = H - 0.21
    cage_zc = 0.11 + cage_h * 0.5
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.chamfer_box((sx * (hw - 0.042), sy * (hd - 0.042), cage_zc), (0.078, 0.078, cage_h), cut=0.008, mat="mk_gunmetal", bucket="mech")
        # Side ribbed aluminum cladding panels
        t3.add_corrugated_ribbed_sheet_panel(
            b,
            center=(sx * (hw - 0.022), 0.0, cage_zc),
            width=D - 0.16,
            height=cage_h - 0.10,
            depth=0.034,
            ribs=7,
            rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            sheet_mat="hull",
            frame_mat="gunmetal",
            rivet_mat="chrome",
            palette=pal,
        )
        # Side compression latch & door hinge knuckles (recessed cleanly within +/-hw)
        t3.add_compression_latch_handle(
            b,
            center=(sx * (hw - 0.022), -0.18, 1.18),
            width=0.10,
            height=0.065,
            depth=0.022,
            rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            palette=pal,
        )
    for hz in (0.48, 1.18, 1.88):
        t3.add_hinge_knuckle_pin(
            b,
            center=(-hw + 0.042, -hd + 0.042, hz),
            length=0.12,
            leaf_w=0.030,
            leaf_t=0.008,
            knuckle_r=0.010,
            knuckles=3,
            rot=(0.0, 0.0, 0.0),
            palette=pal,
        )

    # Interior dark chassis core recessed behind front 19-inch rack rails
    b.box((0.0, 0.03, cage_zc), (W - 0.15, D - 0.18, cage_h - 0.06), mat="mk_steel_dark", bucket="plate")

    # 3. Front 42U stack (-Y):
    #    Lower bay (z = 0.16..0.52): dual high-airflow intake louver grilles + UPS breaker bank
    t3.add_angled_louver_vent_grille(
        b,
        center=(0.0, -hd + 0.045, 0.28),
        width=0.72,
        height=0.22,
        depth=0.060,
        blade_count=6,
        palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        b,
        center=(0.0, -hd + 0.038, 0.52),
        width=0.70,
        height=0.18,
        depth=0.044,
        cols=6,
        rows=2,
        palette=pal,
    )

    #    Mid bay (z = 0.66..1.38): 8 hot-swap 2U server blade sleds with cam handles & status LEDs
    led_mats = ("mk_emissive_cyan", "mk_emissive_amber", "mk_emissive_cyan", "mk_emissive_red")
    for bi in range(8):
        bz = 0.68 + 0.092 * bi
        b.chamfer_box((0.0, -hd + 0.055, bz), (0.72, 0.062, 0.078), cut=0.006, mat="mk_armor_hull" if bi % 2 == 0 else "mk_gunmetal", bucket="mech")
        # 4 hot-swap drive caddies per 2U blade
        for ci in range(4):
            cx = -0.22 + 0.145 * ci
            b.box((cx, -hd + 0.022, bz), (0.125, 0.016, 0.052), mat="mk_ceramic_tile", bucket="fine")
            b.box((cx + 0.046, -hd + 0.012, bz), (0.012, 0.006, 0.014), mat=led_mats[(bi + ci) % len(led_mats)], bucket="raw")
        # Twin brushed-chrome rack pull ears on left & right of each blade
        for sx in (-0.33, 0.33):
            b.cylinder((sx, -hd + 0.008, bz), 0.006, 0.054, mat="mk_chrome", segs=10, bucket="smooth")

    #    Eye-level bay (z = 1.44..1.76): recessed KVM diagnostic MFD screen + security keypad
    t3.add_recessed_mfd_bezel_screen(
        b,
        center=(-0.10, -hd + 0.048, 1.59),
        width=0.46,
        height=0.28,
        depth=0.062,
        tile="power_grid",
        hood_depth=0.032,
        palette=pal,
    )
    t3.add_keypad_access_terminal(
        b,
        center=(0.26, -hd + 0.042, 1.59),
        width=0.16,
        height=0.24,
        depth=0.048,
        palette=pal,
    )

    #    Upper patch bay (z = 1.80..2.06): braided fiber-optic cable looms sweeping into vertical managers
    b.chamfer_box((0.0, -hd + 0.068, 1.92), (0.72, 0.056, 0.18), cut=0.006, mat="mk_gunmetal", bucket="mech")
    for ci, sx in enumerate((-0.24, -0.08, 0.08, 0.24)):
        side = -1.0 if sx < 0 else 1.0
        t3.add_braided_hose_loom(
            b,
            p0=(sx, -hd + 0.044, 1.96 - (ci % 2) * 0.04),
            p1=(sx + side * 0.12, -hd + 0.016, 1.90),
            p2=(side * 0.35, -hd + 0.020, 1.62 - ci * 0.08),
            p3=(side * 0.35, -hd + 0.064, 1.24 - ci * 0.12),
            radius=0.010,
            strands=3,
            segs=16,
            ring_segs=8,
            n_clamps=2,
            hose_mat="accent_blue" if ci % 2 == 0 else "accent",
            braid_mat="dark",
            clamp_mat="chrome",
            accent_mat="hazard",
            palette=pal,
        )

    # 4. Rear face (+Y): cooling fin heatsink exhaust blocks + louver exhaust + cable junction box
    t3.add_angled_louver_vent_grille(
        b,
        center=(0.0, hd - 0.048, 1.65),
        width=0.68,
        height=0.52,
        depth=0.052,
        blade_count=8,
        rot=(0.0, 0.0, math.pi),
        palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b,
        center=(0.0, hd - 0.082, 1.02),
        width=0.64,
        depth=0.10,
        height=0.42,
        fin_count=10,
        rot=(0.0, 0.0, math.pi),
        palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b,
        center=(0.0, hd - 0.068, 0.42),
        width=0.36,
        height=0.26,
        depth=0.064,
        glands_bottom=4,
        glands_side=2,
        rot=(0.0, 0.0, math.pi),
        palette=pal,
    )

    # 5. Top exhaust fan shroud & overhead cable tray hood capping cleanly at z = 2.250 m!
    b.chamfer_box((0.0, 0.0, H - 0.080), (W, D, 0.080), cut=0.014, mat="mk_gunmetal", bucket="heavy")
    for sx in (-0.21, 0.21):
        b.ring((sx, 0.0, H - 0.020), 0.165, 0.128, 0.040, mat="mk_steel_frame", segs=24, bucket="mech")
        b.cylinder((sx, 0.0, H - 0.024), 0.046, 0.032, mat="mk_chrome", segs=14, bucket="smooth")
        for bi in range(6):
            ba = bi * math.pi / 3.0
            b.box((sx + math.cos(ba) * 0.082, math.sin(ba) * 0.082, H - 0.024), (0.072, 0.022, 0.008), mat="mk_steel_dark", bucket="fine", rot=(0.35, 0.0, ba))
    b.box((0.0, -hd + 0.020, H - 0.080), (0.48, 0.010, 0.014), mat="mk_emissive_cyan", bucket="raw")


# ===========================================================================
# 11. arch_industrial_parts_rack (2.80 x 0.88 x 2.45 m)
# ===========================================================================

def build_arch_industrial_parts_rack(b: Any) -> None:
    """Heavy 3-bay foundry/workshop spare-parts & component crib rack (2.80 x 0.88 x 2.45 m).

    Stocked with Akro hopper bins, spare telescoping hydraulic pistons, cooling-fin heatsink
    blocks, flanged pipe manifolds, rotary handwheel valves, pressure accumulator canisters,
    cable junction boxes & coiled braided hoses. Front faces `-Y`, wall-back `+Y`.
    """
    pal = _industrial_palette(b)
    W, D, H = 2.80, 0.88, 2.45
    hw, hd = W * 0.5, D * 0.5

    # 1. Welded steel base runners + floor anchor plates + hazard kick bumpers (z = 0.000..0.11)
    for sy in (-1.0, 1.0):
        b.chamfer_box((0.0, sy * (hd - 0.055), 0.052), (W, 0.105, 0.104), cut=0.010, mat="mk_steel_dark", bucket="heavy")
    b.chamfer_box((0.0, -hd + 0.014, 0.052), (W - 0.04, 0.026, 0.082), cut=0.006, mat="mk_hazard_yellow", bucket="mech")

    # 2. Four heavy vertical steel I-beam columns (3 bays) + gusset brackets + rear X-bracing
    col_xs = (-1.34, -0.45, 0.45, 1.34)
    uy = hd - 0.055
    for cx in col_xs:
        for sy in (-1.0, 1.0):
            b.chamfer_box((cx, sy * uy, H * 0.5), (0.088, 0.088, H - 0.04), cut=0.008, mat="mk_gunmetal", bucket="mech")
        t3.add_gusset_bracket_rib(
            b,
            center=(cx, -uy + 0.14, 0.19),
            length=0.22,
            height=0.20,
            thick=0.022,
            flange_w=0.044,
            rot=(0.0, 0.0, math.pi * 0.5),
            palette=pal,
        )
    # Rear diagonal X-bracing across all 3 bays
    for bx0, bx1 in ((-1.34, -0.45), (-0.45, 0.45), (0.45, 1.34)):
        b.beam((bx0, uy, 0.16), (bx1, uy, 1.28), 0.030, 0.030, mat="mk_steel_frame", bucket="mech")
        b.beam((bx1, uy, 0.16), (bx0, uy, 1.28), 0.030, 0.030, mat="mk_steel_frame", bucket="mech")
        b.beam((bx0, uy, 1.28), (bx1, uy, 2.34), 0.030, 0.030, mat="mk_steel_frame", bucket="mech")
        b.beam((bx1, uy, 1.28), (bx0, uy, 2.34), 0.030, 0.030, mat="mk_steel_frame", bucket="mech")

    # 3. Four heavy steel grating shelf tiers (z = 0.12, 0.72, 1.32, 1.92) + riveted front fascia rails
    shelf_zs = (0.12, 0.72, 1.32, 1.92)
    for sz in shelf_zs:
        for sy in (-1.0, 1.0):
            b.chamfer_box((0.0, sy * uy, sz), (W - 0.08, 0.064, 0.082), cut=0.007, mat="mk_steel_frame", bucket="mech")
        t3.add_rivet_seam_strip(
            b,
            p0=(-1.28, -hd + 0.018, sz),
            p1=(1.28, -hd + 0.018, sz),
            width=0.062,
            thick=0.012,
            pitch=0.18,
            rivet_r=0.006,
            up=(0.0, -1.0, 0.0),
            palette=pal,
        )
        t3.add_grated_trench_frame(
            b,
            center=(0.0, 0.0, sz + 0.032),
            length=W - 0.18,
            width=D - 0.18,
            depth=0.032,
            bar_pitch=0.14,
            palette=pal,
        )

    # Top tie header beam + compact amber overhead warning beacon capping cleanly at z = 2.450 m
    b.chamfer_box((0.0, -uy, H - 0.045), (W - 0.04, 0.072, 0.088), cut=0.008, mat="mk_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, uy, H - 0.045), (W - 0.04, 0.072, 0.088), cut=0.008, mat="mk_gunmetal", bucket="heavy")
    b.atlas_quad((0.0, -hd + 0.012, H - 0.045), 0.72, 0.075, atlas="signage", region="danger_high_voltage", facing="-Y")

    # 4. Rich Industrial Spare-Parts Inventory across all 3 bays x 4 tiers:
    #    Bay 1 (Left, x = -0.90):
    #      Tier 0 (z=0.17): Heavy industrial cargo tool chest + coiled hose
    _add_cargo_crate(b, (-0.90, 0.0, 0.17), (0.72, 0.64, 0.44), body_mat="mk_accent_red", frame_mat="mk_steel_dark", strap_mat="mk_chrome")
    #      Tier 1 (z=0.77): 4 angled Akro-style ribbed parts hopper bins (blue & red)
    for bi in range(4):
        bx = -1.20 + 0.20 * bi
        bmat = "mk_accent_blue" if bi % 2 == 0 else "mk_accent_red"
        b.chamfer_box((bx, 0.04, 0.90), (0.17, 0.56, 0.24), cut=0.012, mat=bmat, bucket="mech")
        b.box((bx, -0.22, 0.96), (0.13, 0.04, 0.11), mat="mk_steel_dark", bucket="fine")
        b.box((bx, -0.25, 0.84), (0.10, 0.010, 0.038), mat="mk_interior_wall", bucket="fine")
    #      Tier 2 (z=1.37): Twin spare cooling-fin heatsink blocks + telescoping hydraulic piston
    t3.add_cooling_fin_heatsink_block(b, center=(-1.06, 0.02, 1.54), width=0.34, depth=0.42, height=0.28, fin_count=8, palette=pal)
    t3.add_telescoping_hydraulic_piston(b, p0=(-0.82, -0.22, 1.48), p1=(-0.56, 0.22, 1.66), barrel_r=0.042, extend_frac=0.55, palette=pal)
    #      Tier 3 (z=1.97): Sealed spare alloy parts crates
    _add_cargo_crate(b, (-0.90, 0.0, 1.97), (0.74, 0.62, 0.36), body_mat="mk_armor_hull", frame_mat="mk_gunmetal", strap_mat="mk_hazard_yellow")

    #    Bay 2 (Center, x = 0.0):
    #      Tier 0 (z=0.17): Twin ribbed pressurized coolant drums
    _add_drum_canister(b, (-0.20, 0.0, 0.17), 0.16, 0.48, body_mat="mk_accent_paint", rib_mat="mk_steel_dark")
    _add_drum_canister(b, (0.20, 0.0, 0.17), 0.16, 0.48, body_mat="mk_gunmetal", rib_mat="mk_hazard_yellow")
    #      Tier 1 (z=0.77): Flanged pipe elbow manifold + rotary handwheel valve + braided hydraulic hose
    t3.add_flanged_pipe_elbow_manifold(b, center=(-0.18, 0.0, 0.96), pipe_r=0.055, bend_r=0.13, bolt_count=6, palette=pal)
    t3.add_rotary_handwheel_valve(b, center=(0.20, 0.0, 0.92), radius=0.125, spokes=5, stem_h=0.14, palette=pal)
    t3.add_braided_hose_loom(
        b,
        p0=(-0.34, -0.20, 0.84),
        p1=(-0.14, -0.26, 1.06),
        p2=(0.14, 0.20, 1.08),
        p3=(0.34, 0.12, 0.84),
        radius=0.018,
        strands=3,
        segs=16,
        ring_segs=10,
        n_clamps=2,
        palette=pal,
    )
    #      Tier 2 (z=1.37): 4 medium spare-parts bins + industrial breaker spares
    t3.add_industrial_toggle_breaker_panel(b, center=(-0.16, -0.06, 1.54), width=0.34, height=0.26, depth=0.055, cols=4, rows=2, palette=pal)
    t3.add_cable_gland_junction_box(b, center=(0.20, 0.02, 1.54), width=0.26, height=0.24, depth=0.12, glands_bottom=3, glands_side=1, palette=pal)
    #      Tier 3 (z=1.97): Top spare crate + pipe bundle
    _add_cargo_crate(b, (0.0, 0.0, 1.97), (0.76, 0.64, 0.38), body_mat="mk_accent_blue", frame_mat="mk_steel_dark", strap_mat="mk_chrome")

    #    Bay 3 (Right, x = +0.90):
    #      Tier 0 (z=0.17): Heavy armored spare power cell case
    _add_cargo_crate(b, (0.90, 0.0, 0.17), (0.74, 0.66, 0.46), body_mat="mk_gunmetal", frame_mat="mk_hazard_yellow", strap_mat="mk_chrome")
    #      Tier 1 (z=0.77): 3 horizontal pressure accumulator cylinders in steel cradle
    for cy_off in (-0.18, 0.0, 0.18):
        b.cylinder((0.90, cy_off, 0.91), 0.082, 0.68, mat="mk_accent_paint", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        for sx in (0.64, 1.16):
            b.ring((sx, cy_off, 0.91), 0.090, 0.078, 0.024, mat="mk_steel_dark", segs=18, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    #      Tier 2 (z=1.37): 4 Akro hopper parts bins (amber & blue)
    for bi in range(4):
        bx = 0.60 + 0.20 * bi
        bmat = "mk_hazard_yellow" if bi % 2 == 0 else "mk_accent_blue"
        b.chamfer_box((bx, 0.04, 1.50), (0.17, 0.56, 0.24), cut=0.012, mat=bmat, bucket="mech")
        b.box((bx, -0.22, 1.56), (0.13, 0.04, 0.11), mat="mk_steel_dark", bucket="fine")
    #      Tier 3 (z=1.97): Sealed component crate
    _add_cargo_crate(b, (0.90, 0.0, 1.97), (0.74, 0.62, 0.36), body_mat="mk_concrete", frame_mat="mk_gunmetal", strap_mat="mk_accent_red")


# ===========================================================================
# 12. arch_industrial_gantry_workbench (2.60 x 1.05 x 1.05 m)
# ===========================================================================

def build_arch_industrial_gantry_workbench(b: Any) -> None:
    """Heavy-duty industrial assembly & diagnostics workbench (2.60 x 1.05 x 1.05 m).

    Features cantilevered heavy steel leg frames on seismic flanges, grated lower tool
    deck, 4-drawer red mechanic's tool cabinet, riveted steel-edged hardwood worktop,
    cast-iron machinist bench vise, work-in-progress thruster manifold assembly, and a
    low-profile rear diagnostics instrument rail with MFD oscilloscope, compressed-air
    valve, breaker strip & braided power looms — capped cleanly at exact z = 1.050 m!
    """
    pal = _industrial_palette(b)
    wood = _mat(b, "mkf_weathered_wood", "mk_interior_wall")

    W, D, H = 2.60, 1.05, 1.05
    hw, hd = W * 0.5, D * 0.5
    top_z = 0.885
    top_t = 0.068

    # 1. Three heavy cantilevered steel leg frames resting at exact z = 0.000 m + gusset braces
    for lx in (-1.18, 0.0, 1.18):
        t3.add_cantilever_desk_leg_frame(
            b,
            center=(lx, 0.0, 0.0),
            depth=D - 0.08,
            height=top_z - top_t * 0.5,
            width=0.082,
            foot_len=D - 0.12,
            leg_mat="gunmetal",
            gusset_mat="frame",
            pad_mat="rubber",
            bolt_mat="chrome",
            palette=pal,
        )
    # Heavy rear & lower longitudinal steel cross-beams tying the 3 leg frames
    b.chamfer_box((0.0, hd - 0.16, 0.62), (W - 0.24, 0.055, 0.12), cut=0.008, mat="mk_steel_frame", bucket="mech")
    b.chamfer_box((0.0, 0.0, 0.20), (W - 0.24, 0.055, 0.065), cut=0.006, mat="mk_steel_frame", bucket="mech")

    # 2. Lower grated storage deck (left half, z = 0.22) with metal toolbox & oil canister
    t3.add_grated_trench_frame(
        b,
        center=(-0.59, 0.02, 0.22),
        length=1.08,
        width=D - 0.24,
        depth=0.042,
        bar_pitch=0.11,
        palette=pal,
    )
    _add_cargo_crate(b, (-0.78, 0.04, 0.242), (0.48, 0.36, 0.28), body_mat="mk_accent_paint", frame_mat="mk_steel_dark", strap_mat="mk_chrome")
    _add_drum_canister(b, (-0.30, 0.06, 0.242), 0.14, 0.38, body_mat="mk_accent_blue", rib_mat="mk_steel_dark")

    # 3. Right under-bench lockable 4-drawer red mechanic's tool cabinet (x = +0.62, z = 0.22..0.84)
    cab_w, cab_d, cab_h = 0.96, D - 0.18, 0.62
    b.chamfer_box((0.62, 0.02, 0.22 + cab_h * 0.5), (cab_w, cab_d, cab_h), cut=0.012, mat="mk_steel_dark", bucket="plate")
    for di in range(4):
        dz = 0.30 + 0.145 * di
        t3.add_recessed_drawer_pull_front(
            b,
            center=(0.62, -hd + 0.11, dz),
            width=cab_w - 0.08,
            height=0.125,
            thick=0.026,
            front_mat="accent_red",
            recess_mat="dark",
            pull_mat="chrome",
            trim_mat="gunmetal",
            palette=pal,
        )
    # Left under-bench industrial power breaker strip + braided cables
    t3.add_industrial_toggle_breaker_panel(
        b,
        center=(-0.58, -hd + 0.12, 0.72),
        width=0.46,
        height=0.14,
        depth=0.045,
        cols=5,
        rows=1,
        palette=pal,
    )

    # 4. Reinforced laminated hardwood/steel worktop (2.60 x 1.05, z = 0.851..0.919)
    b.chamfer_box((0.0, 0.0, top_z), (W - 0.04, D - 0.04, top_t), cut=0.014, mat=wood, bucket="plate")
    # Heavy perimeter angle-iron steel bumper edging with rivet strips
    for sy in (-1.0, 1.0):
        b.chamfer_box((0.0, sy * (hd - 0.016), top_z), (W, 0.032, top_t + 0.008), cut=0.006, mat="mk_gunmetal", bucket="heavy")
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * (hw - 0.016), 0.0, top_z), (0.032, D, top_t + 0.008), cut=0.006, mat="mk_gunmetal", bucket="heavy")
    t3.add_rivet_seam_strip(
        b,
        p0=(-1.24, -hd - 0.002, top_z),
        p1=(1.24, -hd - 0.002, top_z),
        width=0.048,
        thick=0.010,
        pitch=0.18,
        rivet_r=0.0055,
        up=(0.0, -1.0, 0.0),
        palette=pal,
    )
    # Anti-static dark assembly work-mat + 2 flush tie-down D-rings
    b.chamfer_box((0.0, -0.06, top_z + top_t * 0.5 + 0.004), (1.18, 0.62, 0.008), cut=0.014, mat="mk_upholstery", bucket="fine")
    for sx in (-0.86, 0.86):
        t3.add_tie_down_d_ring_recess(
            b,
            center=(sx, -0.34, top_z + top_t * 0.5 - 0.006),
            size=0.12,
            depth=0.028,
            ring_r=0.036,
            palette=pal,
        )

    deck_z = top_z + top_t * 0.5  # 0.919 m

    # 5. Benchtop equipment (strictly capped at exact z = 1.050 m!):
    #    Left (x = -0.96, y = -0.26): heavy cast-iron machinist's bench vise (z = 0.919..1.048)
    vx, vy = -0.96, -0.26
    b.cylinder((vx, vy, deck_z + 0.014), 0.105, 0.028, mat="mk_gunmetal", segs=18, bucket="mech")
    b.chamfer_box((vx, vy + 0.04, deck_z + 0.078), (0.16, 0.068, 0.100), cut=0.010, mat="mk_accent_blue", bucket="mech")
    b.chamfer_box((vx, vy - 0.075, deck_z + 0.078), (0.16, 0.060, 0.100), cut=0.010, mat="mk_accent_blue", bucket="mech")
    # Machined hardened steel jaw plates + chrome acme leadscrew + sliding T-handle
    b.box((vx, vy + 0.002, deck_z + 0.112), (0.155, 0.014, 0.032), mat="mk_chrome", bucket="fine")
    b.box((vx, vy - 0.042, deck_z + 0.112), (0.155, 0.014, 0.032), mat="mk_chrome", bucket="fine")
    b.cylinder((vx, vy - 0.09, deck_z + 0.062), 0.016, 0.22, mat="mk_chrome", segs=14, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((vx, vy - 0.20, deck_z + 0.062), 0.009, 0.19, mat="mk_chrome", segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))

    #    Center (x = -0.04): work-in-progress thruster manifold assembly (cooling fin block + pipe elbow + braided hose)
    t3.add_cooling_fin_heatsink_block(
        b,
        center=(-0.22, -0.06, deck_z + 0.062),
        width=0.28,
        depth=0.24,
        height=0.118,
        fin_count=9,
        palette=pal,
    )
    t3.add_flanged_pipe_elbow_manifold(
        b,
        center=(0.18, -0.04, deck_z + 0.065),
        pipe_r=0.036,
        bend_r=0.082,
        bolt_count=6,
        rot=(math.pi * 0.5, 0.0, 0.4),
        palette=pal,
    )
    t3.add_braided_hose_loom(
        b,
        p0=(-0.08, -0.06, deck_z + 0.055),
        p1=(0.02, -0.22, deck_z + 0.095),
        p2=(0.10, -0.18, deck_z + 0.092),
        p3=(0.16, -0.06, deck_z + 0.065),
        radius=0.013,
        strands=3,
        segs=14,
        ring_segs=8,
        n_clamps=2,
        palette=pal,
    )

    #    Rear low-profile instrument riser rail (y = +0.34..+0.49, z = 0.919..1.050 exact!)
    rail_h = H - deck_z  # 0.131 m
    b.chamfer_box((0.0, hd - 0.09, deck_z + rail_h * 0.5), (W - 0.06, 0.16, rail_h), cut=0.012, mat="mk_gunmetal", bucket="heavy")
    # Recessed angled diagnostic oscilloscope MFD + junction box + compressed-air rotary valve + work-light bar
    t3.add_recessed_mfd_bezel_screen(
        b,
        center=(0.68, hd - 0.155, deck_z + rail_h * 0.52),
        width=0.38,
        height=0.115,
        depth=0.048,
        tile="hull_diag",
        hood_depth=0.016,
        rot=(math.radians(-18.0), 0.0, 0.0),
        palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b,
        center=(-0.74, hd - 0.155, deck_z + rail_h * 0.50),
        width=0.22,
        height=0.105,
        depth=0.048,
        glands_bottom=2,
        glands_side=1,
        palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b,
        center=(-0.18, hd - 0.175, deck_z + rail_h * 0.52),
        radius=0.056,
        spokes=4,
        stem_h=0.036,
        rot=(math.pi * 0.5, 0.0, 0.0),
        palette=pal,
    )
    b.box((0.0, hd - 0.172, H - 0.018), (0.58, 0.010, 0.014), mat="mk_emissive_warm", bucket="raw")
    b.atlas_quad((-0.20, hd - 0.172, deck_z + 0.032), 0.24, 0.052, atlas="signage", region="danger_high_voltage", facing="-Y")


# ===========================================================================
# 13. arch_wall_terminal_screen (1.15 x 0.28 x 1.65 m) [SMART OBJECT]
# ===========================================================================

def build_arch_wall_terminal_screen(b: Any) -> None:
    """Slim wall-hugging interactive colony telemetry & directory terminal (1.15 x 0.28 x 1.65 m).

    Smart-Object alignment (`prop_interaction_registry.json`):
      - Bounds: [-0.575..+0.575] x [-0.14..+0.14] x [0.000..1.650]
      - User stands at `-Y` (`y = -0.72`, facing `+Y`), `hand_ik_target = [0.0, -0.08, 1.287]`
      - Primary recessed MFD touchscreen centered right at `z = 1.287 m`!
    """
    pal = _industrial_palette(b)
    W, D, H = 1.15, 0.28, 1.65
    hw, hd = W * 0.5, D * 0.5

    # 1. Floor-contact seismic base plinth & twin armored wall-stanchion rails (z = 0.000..1.650)
    b.chamfer_box((0.0, 0.0, 0.042), (W, D, 0.084), cut=0.012, mat="mk_steel_dark", bucket="heavy")
    for sx in (-1.0, 1.0):
        px = sx * (hw - 0.055)
        b.chamfer_box((px, 0.035, H * 0.5), (0.095, 0.18, H - 0.04), cut=0.010, mat="mk_gunmetal", bucket="mech")
        t3.add_recessed_hex_bolt_plate(
            b,
            center=(px, -0.056, 0.22),
            width=0.082,
            height=0.14,
            thick=0.014,
            cols=2,
            rows=2,
            bolt_r=0.006,
            palette=pal,
        )
        t3.add_recessed_hex_bolt_plate(
            b,
            center=(px, -0.056, 1.48),
            width=0.082,
            height=0.14,
            thick=0.014,
            cols=2,
            rows=2,
            bolt_r=0.006,
            palette=pal,
        )

    # Full-height recessed rear spine chassis plate against wall (+Y)
    b.chamfer_box((0.0, 0.065, 0.84), (W - 0.14, 0.135, 1.52), cut=0.012, mat="mk_armor_hull", bucket="plate")

    # 2. Lower equipment service bay (z = 0.08..0.68): intake louver, junction box, access latch & looms
    t3.add_angled_louver_vent_grille(
        b,
        center=(-0.14, -0.012, 0.34),
        width=0.56,
        height=0.34,
        depth=0.052,
        blade_count=7,
        palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b,
        center=(0.30, -0.015, 0.34),
        width=0.22,
        height=0.26,
        depth=0.064,
        glands_bottom=3,
        glands_side=1,
        palette=pal,
    )
    t3.add_compression_latch_handle(
        b,
        center=(0.30, -0.048, 0.56),
        width=0.11,
        height=0.068,
        depth=0.026,
        palette=pal,
    )
    # Twin braided armored power/data conduit looms sweeping up along inner side channels
    for sx in (-1.0, 1.0):
        t3.add_braided_hose_loom(
            b,
            p0=(sx * 0.45, 0.02, 0.12),
            p1=(sx * 0.48, -0.06, 0.48),
            p2=(sx * 0.48, -0.06, 0.96),
            p3=(sx * 0.44, 0.02, 1.38),
            radius=0.012,
            strands=3,
            segs=16,
            ring_segs=8,
            n_clamps=3,
            palette=pal,
        )

    # 3. Waist-height sloped tactile control ledge (z = 0.72..0.95, front reaching y = -0.14)
    ledge_pts = [
        (-hd, 0.76),
        (-hd, 0.85),
        (0.02, 0.94),
        (0.06, 0.94),
        (0.06, 0.72),
        (-0.08, 0.72),
    ]
    b.extrude_poly(ledge_pts, W - 0.16, axis="X", center=(0.0, 0.0, 0.0), mat="mk_gunmetal", bucket="mech")
    # Recessed brushed-chrome wrist rest strip along front edge
    b.cylinder((0.0, -hd + 0.016, 0.83), 0.013, W - 0.24, mat="mk_chrome", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    # Industrial toggle breaker switches + RFID keypad embedded in sloped control console
    t3.add_industrial_toggle_breaker_panel(
        b,
        center=(-0.18, -0.045, 0.865),
        width=0.42,
        height=0.14,
        depth=0.036,
        cols=5,
        rows=1,
        rot=(math.radians(-42.0), 0.0, 0.0),
        palette=pal,
    )
    t3.add_keypad_access_terminal(
        b,
        center=(0.24, -0.045, 0.865),
        width=0.18,
        height=0.15,
        depth=0.038,
        rot=(math.radians(-42.0), 0.0, 0.0),
        palette=pal,
    )

    # 4. Primary wide-aspect eye-level recessed MFD touchscreen centered at z = 1.287 m!
    t3.add_recessed_mfd_bezel_screen(
        b,
        center=(0.0, -0.022, 1.285),
        width=0.86,
        height=0.46,
        depth=0.068,
        tile="flight_departures",
        hood_depth=0.042,
        palette=pal,
    )
    # Flanking vertical cyan/amber telemetry light bars + cooling heatsink fin blocks on rear
    for sx in (-1.0, 1.0):
        b.box((sx * 0.455, -0.052, 1.285), (0.014, 0.010, 0.36), mat="mk_emissive_cyan", bucket="raw")
    t3.add_cooling_fin_heatsink_block(
        b,
        center=(0.0, hd - 0.038, 1.26),
        width=0.62,
        depth=0.062,
        height=0.34,
        fin_count=10,
        rot=(0.0, 0.0, math.pi),
        palette=pal,
    )

    # 5. Overhead armored canopy header & status strip capping cleanly at exact z = 1.650 m
    b.chamfer_box((0.0, -0.015, H - 0.046), (W, D - 0.02, 0.092), cut=0.012, mat="mk_gunmetal", bucket="heavy")
    b.box((0.0, -hd + 0.012, H - 0.022), (0.66, 0.010, 0.014), mat="mk_emissive_amber", bucket="raw")
    b.atlas_quad((0.0, -hd + 0.008, H - 0.056), 0.56, 0.056, atlas="signage", region="sector_07_transit", facing="-Y")


# ===========================================================================
# Public Builder Registry (`ARCH_KHARIS_BUILDERS`)
# ===========================================================================

ARCH_KHARIS_BUILDERS: dict[str, Callable[[Any], None]] = {
    "arch_kharis_low_table_cushions":   build_arch_kharis_low_table_cushions,
    "arch_kharis_spice_rack":           build_arch_kharis_spice_rack,
    "arch_kharis_water_basin":          build_arch_kharis_water_basin,
    "arch_kharis_amphora_cluster":      build_arch_kharis_amphora_cluster,
    "arch_checkout_pos_counter":        build_arch_checkout_pos_counter,
    "arch_kitchen_counter_compact":     build_arch_kitchen_counter_compact,
    "arch_retail_shelf_aisle":          build_arch_retail_shelf_aisle,
    "arch_window_display_plinth":       build_arch_window_display_plinth,
    "arch_stockroom_pallet_rack":       build_arch_stockroom_pallet_rack,
    "arch_server_rack_bay":             build_arch_server_rack_bay,
    "arch_wall_terminal_screen":        build_arch_wall_terminal_screen,
    "arch_industrial_parts_rack":       build_arch_industrial_parts_rack,
    "arch_industrial_gantry_workbench": build_arch_industrial_gantry_workbench,
}
