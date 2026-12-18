"""Tessel Yards Star-Citizen Aerospace PBR Material Library & 2K Custom Ship UI/Stencil Generator.

Built directly on SpaceGame's CC0 real scanned PBR library (`SourceAssets/pbr_library/` via
`loc_kit.pbr_materials`), upgraded specifically for AAA Star-Citizen-grade spacecraft:
  - Crisp satin-matte ceramic-white & gunmetal-titanium composite armor (ZERO plastic clay,
    ZERO diamond-plate/corrugated artifacts on smooth hull or interior cladding!)
  - Heat-blued iridescent titanium exhaust liners, mirror chrome hydraulic rods, wound copper
    induction coils, brushed brass valves & quilted ballistic upholstery
  - Color-coded physicalized ship conduit jackets (Amber Power, Cyan Cryo-Coolant, Red Fuel)
  - Gold-cyan dichroic fighter canopy glass & crystal optical sensor glass
  - Procedurally rendered 2048x2048 custom Tessel Yards MFD Screen Atlas (`ty_mfd_screens_atlas.png`)
    and Hull/Interior Aerospace Stencil Atlas (`ty_hull_stencils_atlas.png`)
"""

from __future__ import annotations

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

from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

TY_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ship_kits", "tessel_yards")
TY_TEX_DIR = os.path.join(TY_OUT_DIR, "textures")
TY_SHIP_TEX_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ship_textures")
TY_MFD_ATLAS_PATH = os.path.join(TY_TEX_DIR, "ty_mfd_screens_atlas.png")
TY_STENCIL_ATLAS_PATH = os.path.join(TY_TEX_DIR, "ty_hull_stencils_atlas.png")


# ---------------------------------------------------------------------------
# 34 Canonical Tessel Yards Material Slots (Unique Datablock Per Slot!)
# ---------------------------------------------------------------------------
TY_SLOTS: list[str] = [
    # Exterior aerospace hull & armor
    "ty_hull_ceramic_white",
    "ty_hull_gunmetal",
    "ty_hull_slate",
    "ty_hull_accent_amber",
    "ty_hull_accent_crimson",
    "ty_armor_carbon",
    # Precision aerospace metals
    "ty_titanium_bare",
    "ty_titanium_heatblued",
    "ty_chrome_rod",
    "ty_copper_coil",
    "ty_brass_fitting",
    # Interior architecture & floors
    "ty_int_wall_light",
    "ty_int_wall_mid",
    "ty_int_frame_dark",
    "ty_floor_deck_tile",
    "ty_floor_grate",
    # Physicalized conduits & soft materials
    "ty_pipe_power_amber",
    "ty_pipe_coolant_cyan",
    "ty_pipe_fuel_red",
    "ty_hose_rubber",
    "ty_fabric_seat",
    "ty_fabric_bunk",
    "ty_hazard_yellow",
    # Glass & optics
    "ty_canopy_glass",
    "ty_glass_clear",
    # Emissive lighting, cores & status bars
    "ty_emi_cyan",
    "ty_emi_amber",
    "ty_emi_warm",
    "ty_emi_red",
    "ty_emi_green",
    "ty_emi_ion_blue",
    "ty_emi_radiator_cherry",
    # Custom 2K UV-mapped screens & stencils
    "ty_ui_mfd",
    "ty_decal_stencil",
]
TY_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(TY_SLOTS)}


# ---------------------------------------------------------------------------
# UV Region Maps for the Custom 2048x2048 Tessel Yards Atlases
# ---------------------------------------------------------------------------
# 4x4 grid of 512x512 crisp aerospace displays in ty_mfd_screens_atlas.png (Blender V=0 bottom)
TY_MFD_TILES: dict[str, tuple[int, int]] = {
    "flight_horizon":   (0, 0),
    "shield_hull":      (1, 0),
    "power_triangle":   (2, 0),
    "tactical_radar":   (3, 0),
    "engine_manifold":  (0, 1),
    "reactor_core":     (1, 1),
    "cryo_thermal":     (2, 1),
    "jump_spool":       (3, 1),
    "avionics_diag":    (0, 2),
    "life_support":     (1, 2),
    "airlock_cycle":    (2, 2),
    "cargo_maglock":    (3, 2),
    "bunk_crew":        (0, 3),
    "turret_fire":      (1, 3),
    "conduit_grid":     (2, 3),
    "master_caution":   (3, 3),
}

# Exact px rects [x0, y0, x1, y1] (top-down in 2048x2048) in ty_hull_stencils_atlas.png
_TY_STENCIL_PX_RECTS: dict[str, tuple[int, int, int, int]] = {
    "tessel_badge":     (24,   20, 1008,  340),
    "no_step":          (1040, 20, 2024,  340),
    "rescue_canopy":    (24,  372, 1008,  692),
    "danger_exhaust":   (1040,372, 2024,  692),
    "high_voltage":     (24,  724, 1008, 1044),
    "cryo_coolant":     (1040,724, 2024, 1044),
    "airlock_sign":     (24, 1076, 1008, 1396),
    "engine_room":      (1040,1076,2024, 1396),
    "mag_lock":         (24, 1428, 1008, 1748),
    "tessel_stripe":    (1040,1428,2024, 1748),
    "hazard_chevrons":  (0,  1784, 2048, 2024),
}


def get_mfd_uv(tile_key: str) -> tuple[float, float, float, float]:
    """Returns (u0, v0, u1, v1) in Blender UV space for a 4x4 tile in ty_mfd_screens_atlas.png."""
    tx, ty = TY_MFD_TILES.get(tile_key, (0, 0))
    pad = 0.005
    u0 = tx * 0.25 + pad
    u1 = (tx + 1) * 0.25 - pad
    v0 = 1.0 - (ty + 1) * 0.25 + pad
    v1 = 1.0 - ty * 0.25 - pad
    return (u0, v0, u1, v1)


def get_stencil_uv(region_key: str) -> tuple[float, float, float, float]:
    """Returns (u0, v0, u1, v1) in Blender UV space for a plate in ty_hull_stencils_atlas.png."""
    x0, y0, x1, y1 = _TY_STENCIL_PX_RECTS.get(region_key, _TY_STENCIL_PX_RECTS["tessel_badge"])
    s = 2048.0
    return (x0 / s, 1.0 - y1 / s, x1 / s, 1.0 - y0 / s)


# ---------------------------------------------------------------------------
# Crisp Dependency-Free 5x7 Pixel Font & Vector Drawing Helpers for 2K Atlases
# ---------------------------------------------------------------------------
_FONT_5X7: dict[str, list[str]] = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "%": ["11001", "11010", "00100", "00100", "01011", "10011", "00000"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    ",": ["00000", "00000", "00000", "00000", "00110", "00100", "01000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def _fill_rect(arr: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int]) -> None:
    h, w, _ = arr.shape
    cx0, cx1 = max(0, min(w, int(x0))), max(0, min(w, int(x1)))
    cy0, cy1 = max(0, min(h, int(y0))), max(0, min(h, int(y1)))
    if cx1 > cx0 and cy1 > cy0:
        arr[cy0:cy1, cx0:cx1] = col


def _stroke_rect(arr: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int], t: int = 3) -> None:
    _fill_rect(arr, x0, y0, x1, y0 + t, col)
    _fill_rect(arr, x0, y1 - t, x1, y1, col)
    _fill_rect(arr, x0, y0, x0 + t, y1, col)
    _fill_rect(arr, x1 - t, y0, x1, y1, col)


def _draw_line(arr: np.ndarray, x0: float, y0: float, x1: float, y1: float, col: tuple[int, int, int], thick: int = 2) -> None:
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 1.4))
    h, w, _ = arr.shape
    r = max(0, thick // 2)
    for i in range(steps + 1):
        t = i / steps
        px = int(round(x0 + (x1 - x0) * t))
        py = int(round(y0 + (y1 - y0) * t))
        _fill_rect(arr, px - r, py - r, px + r + 1, py + r + 1, col)


def _draw_circle(arr: np.ndarray, cx: float, cy: float, radius: float, col: tuple[int, int, int], thick: int = 2, segs: int = 72) -> None:
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        _draw_line(
            arr,
            cx + math.cos(a0) * radius, cy + math.sin(a0) * radius,
            cx + math.cos(a1) * radius, cy + math.sin(a1) * radius,
            col, thick=thick,
        )


def _draw_text(arr: np.ndarray, text: str, x0: int, y0: int, scale: int = 3, col: tuple[int, int, int] = (230, 246, 255)) -> None:
    cx = int(x0)
    for ch in text.upper():
        glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == "1":
                    _fill_rect(arr, cx + rx * scale, y0 + ry * scale, cx + (rx + 1) * scale, y0 + (ry + 1) * scale, col)
        cx += 6 * scale


def _save_png_u8(path: str, rgb: np.ndarray) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        from PIL import Image
        Image.fromarray(rgb, mode="RGB").save(path, format="PNG")
        return
    except Exception:
        pass
    h, w, _ = rgb.shape
    srgb = rgb[::-1, :, :].astype(np.float32) / 255.0
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = srgb
    img = bpy.data.images.new("_tmp_ty_atlas_save", width=w, height=h, alpha=False)
    img.pixels.foreach_set(rgba.reshape(-1))
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def generate_tessel_yards_atlases(force: bool = False) -> tuple[str, str]:
    """Generates crisp 2048x2048 Tessel Yards MFD Screen Atlas & Hull Stencil Atlas."""
    os.makedirs(TY_TEX_DIR, exist_ok=True)
    if not force and os.path.exists(TY_MFD_ATLAS_PATH) and os.path.exists(TY_STENCIL_ATLAS_PATH):
        return TY_MFD_ATLAS_PATH, TY_STENCIL_ATLAS_PATH

    # ------------------------------------------------------------------
    # 1. Tessel Yards 2048x2048 MFD & Engineering Screens Atlas (4x4)
    # ------------------------------------------------------------------
    mfd = np.zeros((2048, 2048, 3), dtype=np.uint8)
    mfd[:, :] = (6, 14, 22)

    CYAN = (32, 228, 252)
    DIM_C = (16, 92, 118)
    AMBER = (252, 148, 24)
    CRIMSON = (242, 54, 42)
    GREEN = (54, 236, 128)
    WHITE = (230, 242, 248)
    BG_CARD = (10, 24, 36)

    def _frame_tile(tx: int, ty: int, title: str, accent=CYAN) -> tuple[int, int]:
        ox, oy = tx * 512, ty * 512
        _fill_rect(mfd, ox + 6, oy + 6, ox + 506, oy + 506, (8, 18, 28))
        # Fine tactical grid
        for g in range(32, 512, 32):
            _fill_rect(mfd, ox + g, oy + 54, ox + g + 1, oy + 498, (14, 34, 48))
            _fill_rect(mfd, ox + 12, oy + g, ox + 500, oy + g + 1, (14, 34, 48))
        _stroke_rect(mfd, ox + 10, oy + 10, ox + 502, oy + 502, accent, t=4)
        _fill_rect(mfd, ox + 14, oy + 14, ox + 498, oy + 54, (14, 36, 52))
        _fill_rect(mfd, ox + 14, oy + 52, ox + 498, oy + 56, accent)
        _draw_text(mfd, title, ox + 26, oy + 24, scale=3, col=WHITE)
        return ox, oy

    def _bar(ox: int, oy: int, x: int, y: int, w: int, h: int, frac: float, col, label: str = "") -> None:
        if label:
            _draw_text(mfd, label, ox + x, oy + y - 20, scale=2, col=CYAN)
        _fill_rect(mfd, ox + x, oy + y, ox + x + w, oy + y + h, (16, 36, 50))
        _stroke_rect(mfd, ox + x, oy + y, ox + x + w, oy + y + h, DIM_C, t=2)
        fw = int((w - 6) * max(0.0, min(1.0, frac)))
        if fw > 0:
            _fill_rect(mfd, ox + x + 3, oy + y + 3, ox + x + 3 + fw, oy + y + h - 3, col)

    # (0,0) flight_horizon
    ox, oy = _frame_tile(0, 0, "FLIGHT HUD // ATT", CYAN)
    cx, cy = ox + 256, oy + 286
    _draw_circle(mfd, cx, cy, 130, DIM_C, thick=2)
    _draw_circle(mfd, cx, cy, 24, CYAN, thick=3)
    _draw_line(mfd, cx - 150, cy, cx - 34, cy, CYAN, thick=3)
    _draw_line(mfd, cx + 34, cy, cx + 150, cy, CYAN, thick=3)
    for dy in (-90, -45, 45, 90):
        _draw_line(mfd, cx - 72, cy + dy, cx - 28, cy + dy, GREEN if dy < 0 else AMBER, thick=2)
        _draw_line(mfd, cx + 28, cy + dy, cx + 72, cy + dy, GREEN if dy < 0 else AMBER, thick=2)
    _stroke_rect(mfd, ox + 28, oy + 112, ox + 96, oy + 430, DIM_C, t=2)
    _stroke_rect(mfd, ox + 416, oy + 112, ox + 484, oy + 430, DIM_C, t=2)
    _draw_text(mfd, "SPD", ox + 36, oy + 82, scale=2, col=AMBER)
    _draw_text(mfd, "245", ox + 34, oy + 266, scale=3, col=WHITE)
    _draw_text(mfd, "ALT", ox + 424, oy + 82, scale=2, col=AMBER)
    _draw_text(mfd, "1.8K", ox + 418, oy + 266, scale=2, col=WHITE)
    _draw_text(mfd, "SCM COUPLED // GEAR UP", ox + 78, oy + 462, scale=2, col=GREEN)

    # (1,0) shield_hull
    ox, oy = _frame_tile(1, 0, "SHIELD + HULL", CYAN)
    cx, cy = ox + 178, oy + 286
    _draw_circle(mfd, cx, cy, 128, CYAN, thick=5)
    _draw_circle(mfd, cx, cy, 114, DIM_C, thick=2)
    # Sleek twin-chine Wyvern silhouette chevron
    pts_ship = [(cx, cy - 86), (cx + 28, cy - 22), (cx + 84, cy + 44), (cx + 26, cy + 36),
                (cx + 18, cy + 78), (cx - 18, cy + 78), (cx - 26, cy + 36), (cx - 84, cy + 44), (cx - 28, cy - 22)]
    for i in range(len(pts_ship)):
        p0, p1 = pts_ship[i], pts_ship[(i + 1) % len(pts_ship)]
        _draw_line(mfd, p0[0], p0[1], p1[0], p1[1], GREEN, thick=3)
    _bar(ox, oy, 336, 128, 146, 22, 0.96, CYAN, "SHD FWD 96%")
    _bar(ox, oy, 336, 198, 146, 22, 0.92, CYAN, "SHD AFT 92%")
    _bar(ox, oy, 336, 268, 146, 22, 1.00, GREEN, "HULL 100%")
    _bar(ox, oy, 336, 338, 146, 22, 0.84, AMBER, "THRUST 84%")
    _bar(ox, oy, 336, 408, 146, 22, 0.72, GREEN, "TEMP 38%")

    # (2,0) power_triangle
    ox, oy = _frame_tile(2, 0, "POWER TRIANGLE", AMBER)
    tx0, ty0 = ox + 256, oy + 118
    tx1, ty1 = ox + 104, oy + 370
    tx2, ty2 = ox + 408, oy + 370
    _draw_line(mfd, tx0, ty0, tx1, ty1, AMBER, thick=4)
    _draw_line(mfd, tx1, ty1, tx2, ty2, CYAN, thick=4)
    _draw_line(mfd, tx2, ty2, tx0, ty0, CRIMSON, thick=4)
    _draw_circle(mfd, ox + 256, oy + 276, 16, WHITE, thick=4)
    _draw_line(mfd, ox + 256, oy + 276, tx0, ty0, AMBER, thick=2)
    _draw_line(mfd, ox + 256, oy + 276, tx1, ty1, CYAN, thick=2)
    _draw_line(mfd, ox + 256, oy + 276, tx2, ty2, CRIMSON, thick=2)
    _draw_text(mfd, "ENG 38%", ox + 206, oy + 84, scale=2, col=AMBER)
    _draw_text(mfd, "SHD 34%", ox + 56, oy + 388, scale=2, col=CYAN)
    _draw_text(mfd, "WEP 28%", ox + 332, oy + 388, scale=2, col=CRIMSON)
    _bar(ox, oy, 42, 444, 428, 26, 0.88, AMBER, "REACTOR OUTPUT // 104% NOMINAL")

    # (3,0) tactical_radar
    ox, oy = _frame_tile(3, 0, "TACTICAL RADAR", GREEN)
    cx, cy = ox + 256, oy + 286
    for rad in (48, 96, 144, 186):
        _draw_circle(mfd, cx, cy, rad, DIM_C, thick=2)
    _draw_line(mfd, cx - 190, cy, cx + 190, cy, DIM_C, thick=1)
    _draw_line(mfd, cx, cy - 190, cx, cy + 190, DIM_C, thick=1)
    _draw_line(mfd, cx, cy, cx + 128, cy - 132, GREEN, thick=3)
    for bx, by, bc in ((cx + 76, cy - 64, CRIMSON), (cx - 98, cy - 52, AMBER), (cx + 42, cy + 88, CYAN)):
        _fill_rect(mfd, bx - 7, by - 7, bx + 7, by + 7, bc)
        _stroke_rect(mfd, bx - 14, by - 14, bx + 14, by + 14, bc, t=2)
    _draw_text(mfd, "CONTACTS: 03 // LOCK READY", ox + 66, oy + 466, scale=2, col=GREEN)

    # (0,1) engine_manifold
    ox, oy = _frame_tile(0, 1, "DRIVE MANIFOLD", AMBER)
    _bar(ox, oy, 36, 118, 200, 28, 0.86, CYAN, "PORT TURBINE 86%")
    _bar(ox, oy, 276, 118, 200, 28, 0.88, CYAN, "STBD TURBINE 88%")
    _bar(ox, oy, 36, 198, 440, 28, 0.94, AMBER, "PLASMA INJECTOR PRESSURE 94%")
    # Oscilloscope wave
    _stroke_rect(mfd, ox + 36, oy + 256, ox + 476, oy + 394, DIM_C, t=2)
    for i in range(430):
        y_w = int(oy + 325 + math.sin(i * 0.055) * 42 * math.cos(i * 0.014))
        _fill_rect(mfd, ox + 40 + i, y_w - 2, ox + 43 + i, y_w + 2, CYAN)
    _draw_text(mfd, "MANUAL OVERRIDE // DISENGAGED", ox + 46, oy + 436, scale=2, col=GREEN)

    # (1,1) reactor_core
    ox, oy = _frame_tile(1, 1, "PWR PLANT CORE", AMBER)
    cx, cy = ox + 256, oy + 236
    for rad, c in ((110, AMBER), (82, CYAN), (52, WHITE)):
        _draw_circle(mfd, cx, cy, rad, c, thick=4)
    _bar(ox, oy, 42, 392, 428, 24, 0.94, AMBER, "FUSION OUTPUT 48.2 MW")
    _bar(ox, oy, 42, 448, 428, 24, 0.42, GREEN, "CORE TEMP 412K")

    # (2,1) cryo_thermal
    ox, oy = _frame_tile(2, 1, "CRYO COOLER 72K", CYAN)
    for i in range(8):
        bx = ox + 42 + i * 54
        bh = int(120 + 95 * (0.45 + 0.55 * math.sin(i * 0.9 + 0.4)))
        _fill_rect(mfd, bx, oy + 326 - bh, bx + 36, oy + 326, CYAN if i < 6 else AMBER)
    _bar(ox, oy, 42, 376, 428, 24, 0.96, CYAN, "CRYO FLOW 96% // LOOP SEALED")
    _draw_text(mfd, "VALVE STATUS: OPEN", ox + 42, oy + 444, scale=3, col=GREEN)

    # (3,1) jump_spool
    ox, oy = _frame_tile(3, 1, "JUMP DRIVE CORE", CYAN)
    cx, cy = ox + 256, oy + 242
    for rad in (36, 74, 112, 146):
        _draw_circle(mfd, cx, cy, rad, CYAN if rad < 120 else AMBER, thick=3)
    _bar(ox, oy, 42, 428, 428, 30, 1.00, GREEN, "QUANTUM SPOOL // 100% READY")

    # (0,2) avionics_diag
    ox, oy = _frame_tile(0, 2, "AVIONICS BLADES", GREEN)
    for idx in range(8):
        ry = oy + 82 + idx * 48
        col_b = GREEN if idx != 5 else AMBER
        _fill_rect(mfd, ox + 36, ry, ox + 476, ry + 34, BG_CARD)
        _stroke_rect(mfd, ox + 36, ry, ox + 476, ry + 34, col_b, t=2)
        _draw_text(mfd, f"BLADE 0{idx + 1} // OPT-BUS OK", ox + 52, ry + 10, scale=2, col=col_b)

    # (1,2) life_support
    ox, oy = _frame_tile(1, 2, "LIFE SUPPORT O2", GREEN)
    _bar(ox, oy, 42, 128, 428, 34, 0.98, GREEN, "OXYGEN MIX 21.0%")
    _bar(ox, oy, 42, 218, 428, 34, 0.96, CYAN, "PRESSURE 101.3 KPA")
    _bar(ox, oy, 42, 308, 428, 34, 0.14, GREEN, "CO2 SCRUBBER LOAD 14%")
    _draw_text(mfd, "CABIN SEAL: NOMINAL", ox + 64, oy + 412, scale=3, col=GREEN)

    # (2,2) airlock_cycle
    ox, oy = _frame_tile(2, 2, "AIRLOCK CONTROL", AMBER)
    _stroke_rect(mfd, ox + 48, oy + 96, ox + 464, oy + 312, CYAN, t=4)
    _fill_rect(mfd, ox + 68, oy + 116, ox + 244, oy + 292, (14, 58, 66))
    _fill_rect(mfd, ox + 268, oy + 116, ox + 444, oy + 292, (48, 28, 14))
    _draw_text(mfd, "INT 1.0", ox + 96, oy + 194, scale=3, col=GREEN)
    _draw_text(mfd, "EXT VAC", ox + 286, oy + 194, scale=3, col=AMBER)
    _draw_text(mfd, "RAMP LOCKED // PRESSURIZED", ox + 42, oy + 372, scale=2, col=GREEN)

    # (3,2) cargo_maglock
    ox, oy = _frame_tile(3, 2, "CARGO MAG-GRID", AMBER)
    for gx in range(4):
        for gy in range(3):
            x0, y0 = ox + 48 + gx * 106, oy + 100 + gy * 96
            locked = (gx + gy) % 3 != 2
            _fill_rect(mfd, x0, y0, x0 + 92, y0 + 82, (16, 62, 42) if locked else (22, 32, 44))
            _stroke_rect(mfd, x0, y0, x0 + 92, y0 + 82, GREEN if locked else DIM_C, t=3)
    _draw_text(mfd, "MAG-LOCK ENGAGED // 12.4T", ox + 52, oy + 428, scale=2, col=GREEN)

    # (0,3) bunk_crew
    ox, oy = _frame_tile(0, 3, "CREW BERTH 01", CYAN)
    _draw_text(mfd, "SHIP TIME 14:28 UTC", ox + 46, oy + 118, scale=3, col=WHITE)
    _draw_text(mfd, "ATMO: 21.4 C // OK", ox + 46, oy + 188, scale=3, col=GREEN)
    _bar(ox, oy, 46, 284, 420, 28, 0.78, CYAN, "SHUTTER PRIVACY")
    _bar(ox, oy, 46, 368, 420, 28, 0.90, AMBER, "SUIT RECHARGE")

    # (1,3) turret_fire
    ox, oy = _frame_tile(1, 3, "TURRET OPTICS", CRIMSON)
    cx, cy = ox + 256, oy + 266
    _draw_circle(mfd, cx, cy, 118, CRIMSON, thick=3)
    _draw_line(mfd, cx - 140, cy, cx + 140, cy, CRIMSON, thick=2)
    _draw_line(mfd, cx, cy - 140, cx, cy + 140, CRIMSON, thick=2)
    _bar(ox, oy, 46, 426, 420, 26, 0.62, AMBER, "BARREL HEAT // AMMO 940")

    # (2,3) conduit_grid
    ox, oy = _frame_tile(2, 3, "CONDUIT RELAYS", AMBER)
    _draw_line(mfd, ox + 64, oy + 178, ox + 448, oy + 178, AMBER, thick=8)
    _draw_line(mfd, ox + 64, oy + 312, ox + 448, oy + 312, CYAN, thick=8)
    for rx in (128, 256, 384):
        _fill_rect(mfd, ox + rx - 24, oy + 152, ox + rx + 24, oy + 204, GREEN)
        _fill_rect(mfd, ox + rx - 24, oy + 286, ox + rx + 24, oy + 338, GREEN)
    _draw_text(mfd, "BUS R1-R6 // 100% HEALTH", ox + 52, oy + 422, scale=2, col=GREEN)

    # (3,3) master_caution
    ox, oy = _frame_tile(3, 3, "ANNUNCIATOR", AMBER)
    cells = [
        ("PWR", GREEN), ("SHD", CYAN), ("ENG", GREEN), ("JMP", CYAN),
        ("CLR", CYAN), ("O2", GREEN), ("AVN", GREEN), ("CAP", AMBER),
        ("GEAR", GREEN), ("RAMP", AMBER), ("LOCK", GREEN), ("WARN", CRIMSON),
    ]
    for idx, (lbl, c) in enumerate(cells):
        gx, gy = idx % 4, idx // 4
        x0, y0 = ox + 28 + gx * 116, oy + 96 + gy * 118
        _fill_rect(mfd, x0, y0, x0 + 104, y0 + 96, (18, 28, 36))
        _stroke_rect(mfd, x0, y0, x0 + 104, y0 + 96, c, t=4)
        _fill_rect(mfd, x0 + 8, y0 + 8, x0 + 96, y0 + 24, c)
        _draw_text(mfd, lbl, x0 + 16, y0 + 48, scale=3, col=c)

    _save_png_u8(TY_MFD_ATLAS_PATH, mfd)

    # ------------------------------------------------------------------
    # 2. Tessel Yards 2048x2048 Hull & Interior Stencils Atlas
    #    Restrained weathered military aerospace markings (ZERO bright toy orange!)
    # ------------------------------------------------------------------
    st = np.zeros((2048, 2048, 3), dtype=np.uint8)
    st[:, :] = (36, 40, 44)

    OLIVE_TACT = (88, 98, 82)
    OCHRE_MUTED = (158, 130, 58)
    OXIDE_RED = (116, 52, 46)
    STEEL_TEAL = (64, 118, 134)
    CHALK_BONE = (194, 192, 184)
    CHARCOAL = (30, 33, 38)
    SLATE_TXT = (214, 216, 212)

    def _stencil_plate(key: str, bg, border, accent, headline: str, sub: str, stripe_col=None, sub_col=SLATE_TXT) -> None:
        x0, y0, x1, y1 = _TY_STENCIL_PX_RECTS[key]
        _fill_rect(st, x0, y0, x1, y1, bg)
        _stroke_rect(st, x0 + 6, y0 + 6, x1 - 6, y1 - 6, border, t=8)
        if stripe_col is not None:
            _fill_rect(st, x0 + 18, y0 + 18, x0 + 64, y1 - 18, stripe_col)
            tx = x0 + 92
        else:
            tx = x0 + 42
        _draw_text(st, headline, tx, y0 + 68, scale=8, col=accent)
        _fill_rect(st, tx, y0 + 158, x1 - 42, y0 + 166, border)
        _draw_text(st, sub, tx, y0 + 196, scale=5, col=sub_col)

    _stencil_plate("tessel_badge", CHARCOAL, OLIVE_TACT, CHALK_BONE,
                   "TESSEL YARDS", "MK-IV AEROSPACE DIVISION", stripe_col=OLIVE_TACT)
    _stencil_plate("no_step", CHALK_BONE, (48, 52, 56), CHARCOAL,
                   "NO STEP", "COMPOSITE ARMOR SKIN", stripe_col=OLIVE_TACT, sub_col=(58, 62, 66))
    _stencil_plate("rescue_canopy", OCHRE_MUTED, CHARCOAL, (24, 26, 28),
                   "RESCUE >>", "CANOPY JETTISON RELEASE", stripe_col=OXIDE_RED, sub_col=(30, 32, 34))
    _stencil_plate("danger_exhaust", CHARCOAL, OCHRE_MUTED, OCHRE_MUTED,
                   "DANGER", "VECTOR EXHAUST BLAST", stripe_col=OCHRE_MUTED)
    _stencil_plate("high_voltage", (34, 34, 32), OCHRE_MUTED, OCHRE_MUTED,
                   "HIGH VOLTAGE", "MAIN POWER TRUNK BUS", stripe_col=OCHRE_MUTED)
    _stencil_plate("cryo_coolant", (24, 36, 42), STEEL_TEAL, (124, 178, 194),
                   "CRYO COOLANT", "72K PRESSURIZED LINE", stripe_col=STEEL_TEAL)
    _stencil_plate("airlock_sign", CHARCOAL, OLIVE_TACT, CHALK_BONE,
                   "AIRLOCK 01", "PRESSURIZED DECK ACCESS", stripe_col=(72, 128, 92))
    _stencil_plate("engine_room", CHARCOAL, OLIVE_TACT, CHALK_BONE,
                   "ENGINEERING", "DRIVE MANIFOLD + CORE", stripe_col=OLIVE_TACT)
    _stencil_plate("mag_lock", CHARCOAL, OCHRE_MUTED, CHALK_BONE,
                   "MAG-LOCK", "CARGO DECK // SECURED", stripe_col=OLIVE_TACT)
    _stencil_plate("tessel_stripe", CHALK_BONE, (48, 52, 56), CHARCOAL,
                   "TY // 04", "TESSEL YARDS FLEET SPEC", stripe_col=OLIVE_TACT, sub_col=(58, 62, 66))

    # Restrained weathered diagonal charcoal / muted industrial ochre hazard chevrons along bottom band
    hx0, hy0, hx1, hy1 = _TY_STENCIL_PX_RECTS["hazard_chevrons"]
    yy, xx = np.mgrid[hy0:hy1, hx0:hx1]
    band = ((xx + yy) // 64) % 2
    st[hy0:hy1, hx0:hx1] = np.where(band[:, :, None] == 0, np.array([154, 124, 52], dtype=np.uint8), np.array([28, 30, 34], dtype=np.uint8))

    # Subtle weathered surface dust & micro-chipping so stencils look authentically painted on metal
    rng = np.random.default_rng(207)
    grit = rng.normal(0.0, 6.5, size=(2048, 2048, 1))
    st = np.clip(st.astype(np.float32) + grit, 0, 255).astype(np.uint8)

    _save_png_u8(TY_STENCIL_ATLAS_PATH, st)
    return TY_MFD_ATLAS_PATH, TY_STENCIL_ATLAS_PATH


# ---------------------------------------------------------------------------
# Specialized Photorealistic Aerospace Shaders (Scorched Exhaust, Armored Glass, Atlas)
# ---------------------------------------------------------------------------
def _make_atlas_material(
    mat_name: str,
    atlas_path: str,
    emission_strength: float = 3.6,
    roughness: float = 0.14,
    base_mult: float = 0.25,
) -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.roughness = roughness
    mat.metallic = 0.08 if emission_strength <= 0.05 else 0.04
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = mat.metallic
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.28 if emission_strength <= 0.05 else 0.38
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    if bsdf.inputs.get("Emission Strength") is not None:
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-460, 0)

    if os.path.exists(atlas_path):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.location = (-180, 0)
        tex.extension = "CLIP"
        img_key = f"ty_atlas_{os.path.basename(atlas_path)}"
        img = bpy.data.images.get(img_key)
        if img is None:
            img = bpy.data.images.load(atlas_path, check_existing=True)
            img.name = img_key
        else:
            try:
                img.reload()
            except Exception:
                pass
        try:
            img.colorspace_settings.name = "sRGB"
        except Exception:
            pass
        tex.image = img
        nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])

        mix_dark = nt.nodes.new("ShaderNodeMix")
        mix_dark.data_type = "RGBA"
        mix_dark.blend_type = "MULTIPLY"
        mix_dark.location = (90, 120)
        mix_dark.inputs[0].default_value = 1.0
        mix_dark.inputs[7].default_value = (base_mult, base_mult, base_mult, 1.0)
        nt.links.new(tex.outputs["Color"], mix_dark.inputs[6])
        nt.links.new(mix_dark.outputs[2], bsdf.inputs["Base Color"])
        if emission_strength > 0.01 and bsdf.inputs.get("Emission Color") is not None:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.04, 0.14, 0.22, 1.0)
        if bsdf.inputs.get("Emission Color") is not None:
            bsdf.inputs["Emission Color"].default_value = (0.12, 0.78, 0.94, 1.0)

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_heatblued_titanium(mat_name: str) -> bpy.types.Material:
    """Weathered scorched heat-cycled exhaust titanium (matte-satin carbon soot + subtle temper patina)."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.diffuse_color = (0.20, 0.20, 0.24, 1.0)
    mat.metallic = 0.86
    mat.roughness = 0.52
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)
    bsdf.inputs["Base Color"].default_value = (0.20, 0.20, 0.24, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.86
    bsdf.inputs["Roughness"].default_value = 0.52
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.38
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-680, 0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-400, 180)
    lw.inputs["Blend"].default_value = 0.28

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-400, -40)
    noise.inputs["Scale"].default_value = 4.2
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    n_grain = nt.nodes.new("ShaderNodeTexNoise")
    n_grain.location = (-400, -280)
    n_grain.inputs["Scale"].default_value = 36.0
    n_grain.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], n_grain.inputs["Vector"])

    mix_f = nt.nodes.new("ShaderNodeMix")
    mix_f.data_type = "FLOAT"
    mix_f.location = (-160, 100)
    mix_f.inputs[0].default_value = 0.58
    nt.links.new(lw.outputs["Facing"], mix_f.inputs[2])
    nt.links.new(noise.outputs["Fac"], mix_f.inputs[3])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (40, 160)
    cr = ramp.color_ramp
    cr.elements[0].position = 0.16
    cr.elements[0].color = (0.09, 0.09, 0.11, 1.0)  # Deep exhaust carbon soot
    e1 = cr.elements.new(0.45)
    e1.color = (0.19, 0.20, 0.29, 1.0)             # Muted heat-blued slate
    e2 = cr.elements.new(0.72)
    e2.color = (0.29, 0.24, 0.26, 1.0)             # Tempered plum-steel
    cr.elements[1].position = 0.90
    cr.elements[1].color = (0.38, 0.31, 0.22, 1.0)  # Scorched straw-titanium

    r_rng = nt.nodes.new("ShaderNodeMapRange")
    r_rng.clamp = True
    r_rng.location = (120, -60)
    r_rng.inputs["From Min"].default_value = 0.22
    r_rng.inputs["From Max"].default_value = 0.78
    r_rng.inputs["To Min"].default_value = 0.44
    r_rng.inputs["To Max"].default_value = 0.66
    nt.links.new(noise.outputs["Fac"], r_rng.inputs["Value"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (160, -260)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.0025
    nt.links.new(n_grain.outputs["Fac"], bump.inputs["Height"])

    nt.links.new(mix_f.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(r_rng.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_dichroic_canopy_glass(mat_name: str) -> bpy.types.Material:
    """Armored optical aerospace cockpit/bridge glass (clear view into interiors + crisp real anti-glare reflection)."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.diffuse_color = (0.14, 0.22, 0.26, 0.28)
    mat.metallic = 0.08
    mat.roughness = 0.03
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (320, 0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-80, 200)
    lw.inputs["Blend"].default_value = 0.16

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (40, 40)
    transp.inputs["Color"].default_value = (0.78, 0.85, 0.88, 1.0)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.location = (40, -140)
    glossy.inputs["Color"].default_value = (0.74, 0.78, 0.76, 1.0)
    glossy.inputs["Roughness"].default_value = 0.035

    nt.links.new(lw.outputs["Fresnel"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_ship_tex_material(
    mat_name: str,
    stem: str = "ship_hull_composite",
    tint: tuple[float, float, float] = (0.76, 0.75, 0.72),
    uv_scale: float = 0.45,
    metallic: float = 0.14,
    rough_bias: float = 0.0,
    normal_strength: float = 0.36,
    ao_strength: float = 0.50,
    rough_min: float | None = None,
    rough_max: float | None = None,
    specular: float = 0.30,
    grime_amount: float = 0.36,
    edge_wear: float = 0.20,
    grain_strength: float = 0.10,
    tex_mix: float = 0.28,
) -> bpy.types.Material:
    """Photorealistic weathered matte-satin film-grade aerospace PBR shader (Andor / Rogue One / Star Citizen).

    Features:
      - ZERO clearcoat plastic shine (`Coat Weight = 0.0`, restrained `Specular IOR Level = 0.22-0.42`)
      - Matte-satin weathered roughness range (`rough_min..rough_max`) with multi-scale thermal/airflow grime breakup
      - Dampened texture tile contrast + large-scale object-space weathering so huge hull plates NEVER tile like wallpaper
      - Deep geometric crevice AO (`Distance = 0.45`, `ao_strength = 0.48-0.58`) + subtle convex bevel edge-wear
      - Subtle macro oil-canning + fine painted-metal micro-grain bump breaking up highlights realistically!
    """
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    # Backwards-compatible roughness bounds if caller only supplied rough_bias
    if rough_min is None or rough_max is None:
        base_r = max(0.38, min(0.84, (0.50 if metallic > 0.5 else 0.62) + rough_bias))
        r_min = max(0.36, base_r - 0.10) if rough_min is None else rough_min
        r_max = min(0.92, base_r + 0.12) if rough_max is None else rough_max
    else:
        r_min, r_max = rough_min, rough_max

    col_path = os.path.join(TY_SHIP_TEX_DIR, f"{stem}_col.png")
    nor_path = os.path.join(TY_SHIP_TEX_DIR, f"{stem}_nor.png")
    orm_path = os.path.join(TY_SHIP_TEX_DIR, f"{stem}_orm.png")
    if not os.path.exists(col_path):
        return pbr.get_layered_material(
            mat_name, "brushed_titanium", tint=tint, climate="none", climate_amount=0.0,
            wealth=0.78, wear=0.18, uv_scale=uv_scale, triplanar=True,
            rough_bias=max(0.14, rough_bias), metallic_override=metallic, bump_strength=0.14,
        )

    def _load_tex(fpath: str, cs: str) -> bpy.types.Image:
        key = f"ty_shiptex_{os.path.basename(fpath)}"
        im = bpy.data.images.get(key)
        if im is None:
            im = bpy.data.images.load(fpath, check_existing=True)
            im.name = key
        try:
            im.colorspace_settings.name = cs
        except Exception:
            pass
        return im

    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.diffuse_color = (*tint, 1.0)
    mat.metallic = metallic
    mat.roughness = (r_min + r_max) * 0.5
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1320, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (980, 0)
    bsdf.inputs["Base Color"].default_value = (*tint, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = (r_min + r_max) * 0.5
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    # ------------------------------------------------------------------
    # Coordinates & Multi-Scale Aerospace Weathering Noise Bank
    # ------------------------------------------------------------------
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1220, 0)

    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-980, 220)
    mp.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    # Fore-to-aft stretched object-space coordinates for natural airflow grime & re-entry streaks!
    mp_streak = nt.nodes.new("ShaderNodeMapping")
    mp_streak.location = (-980, -280)
    mp_streak.inputs["Scale"].default_value = (0.28, 1.45, 1.45)
    nt.links.new(tc.outputs["Object"], mp_streak.inputs["Vector"])

    n_streak = nt.nodes.new("ShaderNodeTexNoise")
    n_streak.location = (-740, -280)
    n_streak.inputs["Scale"].default_value = 0.55
    n_streak.inputs["Detail"].default_value = 8.0
    n_streak.inputs["Roughness"].default_value = 0.65
    nt.links.new(mp_streak.outputs["Vector"], n_streak.inputs["Vector"])

    n_broad = nt.nodes.new("ShaderNodeTexNoise")
    n_broad.location = (-740, -500)
    n_broad.inputs["Scale"].default_value = 0.16
    n_broad.inputs["Detail"].default_value = 6.0
    n_broad.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Object"], n_broad.inputs["Vector"])

    n_med = nt.nodes.new("ShaderNodeTexNoise")
    n_med.location = (-740, -720)
    n_med.inputs["Scale"].default_value = 1.9
    n_med.inputs["Detail"].default_value = 7.0
    n_med.inputs["Roughness"].default_value = 0.64
    nt.links.new(tc.outputs["Object"], n_med.inputs["Vector"])

    # Subtle macro sheet-metal oil-canning + fine painted-metal micro-grain
    n_oil = nt.nodes.new("ShaderNodeTexNoise")
    n_oil.location = (-740, -940)
    n_oil.inputs["Scale"].default_value = 0.90
    n_oil.inputs["Detail"].default_value = 3.0
    n_oil.inputs["Roughness"].default_value = 0.44
    nt.links.new(tc.outputs["Object"], n_oil.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.location = (-740, -1160)
    n_micro.inputs["Scale"].default_value = 34.0
    n_micro.inputs["Detail"].default_value = 5.0
    n_micro.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    # Combined broad weathering mask (panel mottling + airflow thermal streaks)
    w_macro = nt.nodes.new("ShaderNodeMix")
    w_macro.data_type = "FLOAT"
    w_macro.location = (-460, -340)
    w_macro.inputs[0].default_value = 0.48
    nt.links.new(n_broad.outputs["Fac"], w_macro.inputs[2])
    nt.links.new(n_streak.outputs["Fac"], w_macro.inputs[3])

    # ------------------------------------------------------------------
    # 1. Albedo: Subtle panel map + tint + multi-scale patina + crevice AO + convex edge-wear
    # ------------------------------------------------------------------
    tex_col = nt.nodes.new("ShaderNodeTexImage")
    tex_col.location = (-660, 320)
    tex_col.image = _load_tex(col_path, "sRGB")
    nt.links.new(mp.outputs["Vector"], tex_col.inputs["Vector"])

    # Dampen repeating hatch-grid contrast so huge hull plates read as real weathered skin, not tiled wallpaper!
    damp_col = nt.nodes.new("ShaderNodeMix")
    damp_col.data_type = "RGBA"
    damp_col.blend_type = "MIX"
    damp_col.clamp_result = True
    damp_col.location = (-360, 320)
    damp_col.inputs[0].default_value = tex_mix
    damp_col.inputs[6].default_value = (0.86, 0.86, 0.86, 1.0)
    nt.links.new(tex_col.outputs["Color"], damp_col.inputs[7])

    mix_tint = nt.nodes.new("ShaderNodeMix")
    mix_tint.data_type = "RGBA"
    mix_tint.blend_type = "MULTIPLY"
    mix_tint.clamp_result = True
    mix_tint.location = (-120, 320)
    mix_tint.inputs[0].default_value = 1.0
    mix_tint.inputs[7].default_value = (*tint, 1.0)
    nt.links.new(damp_col.outputs[2], mix_tint.inputs[6])

    # Broad thermal/re-entry patina & grime streak tonal variation + subtle cell panel shift across hull plates
    n_cells = nt.nodes.new("ShaderNodeTexVoronoi")
    n_cells.location = (-740, -1380)
    n_cells.feature = "F1"
    n_cells.inputs["Scale"].default_value = 0.42
    n_cells.inputs["Randomness"].default_value = 0.35
    nt.links.new(tc.outputs["Object"], n_cells.inputs["Vector"])

    cell_ramp = nt.nodes.new("ShaderNodeValToRGB")
    cell_ramp.location = (-440, -1380)
    cell_ramp.color_ramp.elements[0].position = 0.0
    cell_ramp.color_ramp.elements[0].color = (0.88, 0.89, 0.90, 1.0)
    cell_ramp.color_ramp.elements[1].position = 1.0
    cell_ramp.color_ramp.elements[1].color = (1.08, 1.08, 1.06, 1.0)
    nt.links.new(n_cells.outputs["Color"], cell_ramp.inputs["Fac"])

    patina_ramp = nt.nodes.new("ShaderNodeValToRGB")
    patina_ramp.location = (-180, 60)
    patina_ramp.color_ramp.elements[0].position = 0.24
    patina_ramp.color_ramp.elements[0].color = (0.68, 0.69, 0.71, 1.0)
    patina_ramp.color_ramp.elements[1].position = 0.78
    patina_ramp.color_ramp.elements[1].color = (1.10, 1.10, 1.08, 1.0)
    nt.links.new(w_macro.outputs["Fac"] if hasattr(w_macro, "outputs") and "Fac" in w_macro.outputs else w_macro.outputs[0], patina_ramp.inputs["Fac"])

    mix_cells = nt.nodes.new("ShaderNodeMix")
    mix_cells.data_type = "RGBA"
    mix_cells.blend_type = "MULTIPLY"
    mix_cells.clamp_result = True
    mix_cells.location = (20, 300)
    mix_cells.inputs[0].default_value = 0.42
    nt.links.new(mix_tint.outputs[2], mix_cells.inputs[6])
    nt.links.new(cell_ramp.outputs["Color"], mix_cells.inputs[7])

    mix_patina = nt.nodes.new("ShaderNodeMix")
    mix_patina.data_type = "RGBA"
    mix_patina.blend_type = "MULTIPLY"
    mix_patina.clamp_result = True
    mix_patina.location = (200, 300)
    mix_patina.inputs[0].default_value = grime_amount
    nt.links.new(mix_cells.outputs[2], mix_patina.inputs[6])
    nt.links.new(patina_ramp.outputs["Color"], mix_patina.inputs[7])

    # Stronger Cycles geometric crevice AO dirt darkening panel seams, turret wells & ribs!
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.location = (100, 520)
    ao.inputs["Distance"].default_value = 0.45

    ao_ramp = nt.nodes.new("ShaderNodeValToRGB")
    ao_ramp.location = (280, 520)
    ao_ramp.color_ramp.elements[0].position = 0.22
    ao_ramp.color_ramp.elements[0].color = (0.16, 0.17, 0.18, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.94
    ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.clamp_result = True
    mix_ao.location = (460, 320)
    mix_ao.inputs[0].default_value = ao_strength
    nt.links.new(mix_patina.outputs[2], mix_ao.inputs[6])
    nt.links.new(ao_ramp.outputs["Color"], mix_ao.inputs[7])

    # Subtle convex edge-wear (Geometry -> Pointiness modulated by noise) revealing dull worn bare alloy!
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (100, 740)
    pt_rng = nt.nodes.new("ShaderNodeMapRange")
    pt_rng.clamp = True
    pt_rng.location = (300, 740)
    pt_rng.inputs["From Min"].default_value = 0.512
    pt_rng.inputs["From Max"].default_value = 0.575
    pt_rng.inputs["To Min"].default_value = 0.0
    pt_rng.inputs["To Max"].default_value = 1.0
    nt.links.new(geom.outputs["Pointiness"], pt_rng.inputs["Value"])

    edge_mod = nt.nodes.new("ShaderNodeMath")
    edge_mod.operation = "MULTIPLY"
    edge_mod.use_clamp = True
    edge_mod.location = (500, 680)
    nt.links.new(pt_rng.outputs["Result"], edge_mod.inputs[0])
    nt.links.new(n_med.outputs["Fac"], edge_mod.inputs[1])

    edge_scale = nt.nodes.new("ShaderNodeMath")
    edge_scale.operation = "MULTIPLY"
    edge_scale.use_clamp = True
    edge_scale.location = (660, 680)
    edge_scale.inputs[1].default_value = edge_wear
    nt.links.new(edge_mod.outputs["Value"], edge_scale.inputs[0])

    mix_edge = nt.nodes.new("ShaderNodeMix")
    mix_edge.data_type = "RGBA"
    mix_edge.blend_type = "MIX"
    mix_edge.clamp_result = True
    mix_edge.location = (740, 340)
    mix_edge.inputs[7].default_value = (0.56, 0.58, 0.60, 1.0)
    nt.links.new(edge_scale.outputs["Value"], mix_edge.inputs[0])
    nt.links.new(mix_ao.outputs[2], mix_edge.inputs[6])
    nt.links.new(mix_edge.outputs[2], bsdf.inputs["Base Color"])

    # ------------------------------------------------------------------
    # 2. Realistic Weathered Matte-Satin Roughness (+/- 0.14 breakup across plates!)
    # ------------------------------------------------------------------
    if os.path.exists(orm_path):
        tex_orm = nt.nodes.new("ShaderNodeTexImage")
        tex_orm.location = (-660, -40)
        tex_orm.image = _load_tex(orm_path, "Non-Color")
        nt.links.new(mp.outputs["Vector"], tex_orm.inputs["Vector"])
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.location = (-360, -40)
        nt.links.new(tex_orm.outputs["Color"], sep.inputs["Color"])

        r_blend = nt.nodes.new("ShaderNodeMix")
        r_blend.data_type = "FLOAT"
        r_blend.location = (40, -100)
        r_blend.inputs[0].default_value = 0.72
        nt.links.new(sep.outputs["Green"], r_blend.inputs[2])
        nt.links.new(w_macro.outputs[0], r_blend.inputs[3])
        r_src = r_blend.outputs[0]
    else:
        r_src = w_macro.outputs[0]

    r_rng = nt.nodes.new("ShaderNodeMapRange")
    r_rng.clamp = True
    r_rng.location = (380, -100)
    r_rng.inputs["From Min"].default_value = 0.22
    r_rng.inputs["From Max"].default_value = 0.78
    r_rng.inputs["To Min"].default_value = r_min
    r_rng.inputs["To Max"].default_value = r_max
    nt.links.new(r_src, r_rng.inputs["Value"])

    # Slight roughness drop strictly along worn metallic bevels for authentic catchlights
    edge_r_sub = nt.nodes.new("ShaderNodeMath")
    edge_r_sub.operation = "MULTIPLY"
    edge_r_sub.location = (560, -200)
    edge_r_sub.inputs[1].default_value = 0.14
    nt.links.new(edge_scale.outputs["Value"], edge_r_sub.inputs[0])

    r_final = nt.nodes.new("ShaderNodeMath")
    r_final.operation = "SUBTRACT"
    r_final.use_clamp = True
    r_final.location = (740, -100)
    nt.links.new(r_rng.outputs["Result"], r_final.inputs[0])
    nt.links.new(edge_r_sub.outputs["Value"], r_final.inputs[1])
    nt.links.new(r_final.outputs["Value"], bsdf.inputs["Roughness"])

    # ------------------------------------------------------------------
    # 3. Subtle Panel Normal Map + Oil-Canning & Surface Micro-Grain Bump
    # ------------------------------------------------------------------
    bump_mix = nt.nodes.new("ShaderNodeMix")
    bump_mix.data_type = "FLOAT"
    bump_mix.location = (-160, -960)
    bump_mix.inputs[0].default_value = 0.36
    nt.links.new(n_micro.outputs["Fac"], bump_mix.inputs[2])
    nt.links.new(n_oil.outputs["Fac"], bump_mix.inputs[3])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (660, -440)
    bump.inputs["Strength"].default_value = grain_strength
    bump.inputs["Distance"].default_value = 0.0022
    nt.links.new(bump_mix.outputs[0], bump.inputs["Height"])

    if os.path.exists(nor_path) and normal_strength > 0.01:
        tex_nor = nt.nodes.new("ShaderNodeTexImage")
        tex_nor.location = (-660, -640)
        tex_nor.image = _load_tex(nor_path, "Non-Color")
        nt.links.new(mp.outputs["Vector"], tex_nor.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (220, -520)
        nmap.space = "TANGENT"
        nmap.inputs["Strength"].default_value = normal_strength * 0.55
        nt.links.new(tex_nor.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bump.inputs["Normal"])

    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# Build Complete 34-Slot Photorealistic Matte-Satin Tessel Yards Material Library
# ---------------------------------------------------------------------------
def build_tessel_yards_materials(
    livery: str = "standard",
    wear: float = 0.14,
) -> dict[str, bpy.types.Material]:
    """Builds and caches all 34 Tessel Yards photorealistic weathered matte-satin aerospace materials.

    Preserves all 34 canonical `TY_SLOTS` names 100% intact for full compatibility across Wyvern,
    Shrike, Halcyon & Bastion — with ZERO clearcoat plastic shine and ZERO toy bright orange!
    """
    mfd_path, stencil_path = generate_tessel_yards_atlases(force=True)
    pfx = f"TY_{livery}_{int(round(wear * 100))}"

    # Dead-serious photorealistic aerospace military palette (Andor / Rogue One / Star Citizen Aegis & Anvil)
    # ZERO bright safety/Nerf orange! Uses weathered military sage-olive & warm bone-chalk!
    accent_olive_rgb = (0.31, 0.35, 0.29) if livery == "standard" else (0.38, 0.32, 0.23)
    hull_bone_rgb = (0.76, 0.75, 0.72) if livery == "standard" else (0.72, 0.71, 0.68)

    mats: dict[str, bpy.types.Material] = {
        # --- Exterior aerospace hull & armor (Matte-satin weathered metal & composite — Coat=0.0!) ---
        "ty_hull_ceramic_white": _make_ship_tex_material(
            f"{pfx}_hull_ceramic_white", "ship_hull_composite",
            tint=hull_bone_rgb, uv_scale=0.38, metallic=0.12,
            rough_min=0.58, rough_max=0.78, specular=0.28,
            normal_strength=0.40, ao_strength=0.52, grime_amount=0.44, edge_wear=0.10, grain_strength=0.11, tex_mix=0.26,
        ),
        "ty_hull_gunmetal": _make_ship_tex_material(
            f"{pfx}_hull_gunmetal", "ship_hull_composite",
            tint=(0.26, 0.28, 0.31), uv_scale=0.42, metallic=0.68,
            rough_min=0.50, rough_max=0.70, specular=0.34,
            normal_strength=0.48, ao_strength=0.56, grime_amount=0.46, edge_wear=0.34, grain_strength=0.12, tex_mix=0.28,
        ),
        "ty_hull_slate": _make_ship_tex_material(
            f"{pfx}_hull_slate", "ship_hull_composite",
            tint=(0.47, 0.50, 0.53), uv_scale=0.40, metallic=0.62,
            rough_min=0.52, rough_max=0.70, specular=0.32,
            normal_strength=0.44, ao_strength=0.54, grime_amount=0.44, edge_wear=0.28, grain_strength=0.11, tex_mix=0.28,
        ),
        "ty_hull_accent_amber": _make_ship_tex_material(
            f"{pfx}_hull_accent_amber", "ship_hull_composite",
            tint=accent_olive_rgb, uv_scale=0.48, metallic=0.20,
            rough_min=0.58, rough_max=0.76, specular=0.26,
            normal_strength=0.34, ao_strength=0.52, grime_amount=0.42, edge_wear=0.28, grain_strength=0.10, tex_mix=0.24,
        ),
        "ty_hull_accent_crimson": _make_ship_tex_material(
            f"{pfx}_hull_accent_crimson", "ship_hull_composite",
            tint=(0.35, 0.15, 0.13), uv_scale=0.48, metallic=0.18,
            rough_min=0.58, rough_max=0.76, specular=0.26,
            normal_strength=0.32, ao_strength=0.50, grime_amount=0.36, edge_wear=0.24, grain_strength=0.10, tex_mix=0.24,
        ),
        "ty_armor_carbon": _make_ship_tex_material(
            f"{pfx}_armor_carbon", "ship_hull_composite",
            tint=(0.095, 0.100, 0.108), uv_scale=0.65, metallic=0.24,
            rough_min=0.66, rough_max=0.84, specular=0.22,
            normal_strength=0.42, ao_strength=0.58, grime_amount=0.36, edge_wear=0.16, grain_strength=0.12, tex_mix=0.24,
        ),
        # --- Precision aerospace metals (Dull brushed titanium, scorched exhaust, muted industrial copper/brass) ---
        "ty_titanium_bare": _make_ship_tex_material(
            f"{pfx}_titanium_bare", "ship_hull_composite",
            tint=(0.60, 0.62, 0.65), uv_scale=0.85, metallic=0.88,
            rough_min=0.40, rough_max=0.56, specular=0.42,
            normal_strength=0.22, ao_strength=0.44, grime_amount=0.30, edge_wear=0.12, grain_strength=0.08, tex_mix=0.22,
        ),
        "ty_titanium_heatblued": _make_heatblued_titanium(f"{pfx}_titanium_heatblued"),
        "ty_chrome_rod": _make_ship_tex_material(
            f"{pfx}_chrome_rod", "ship_hull_composite",
            tint=(0.82, 0.84, 0.87), uv_scale=1.20, metallic=0.96,
            rough_min=0.18, rough_max=0.28, specular=0.45,
            normal_strength=0.06, ao_strength=0.28, grime_amount=0.14, edge_wear=0.0, grain_strength=0.03, tex_mix=0.12,
        ),
        "ty_copper_coil": _make_ship_tex_material(
            f"{pfx}_copper_coil", "ship_hull_composite",
            tint=(0.64, 0.35, 0.18), uv_scale=0.95, metallic=0.86,
            rough_min=0.42, rough_max=0.58, specular=0.40,
            normal_strength=0.20, ao_strength=0.42, grime_amount=0.28, edge_wear=0.10, grain_strength=0.07, tex_mix=0.20,
        ),
        "ty_brass_fitting": _make_ship_tex_material(
            f"{pfx}_brass_fitting", "ship_hull_composite",
            tint=(0.64, 0.52, 0.26), uv_scale=0.95, metallic=0.84,
            rough_min=0.42, rough_max=0.58, specular=0.40,
            normal_strength=0.18, ao_strength=0.42, grime_amount=0.28, edge_wear=0.10, grain_strength=0.07, tex_mix=0.20,
        ),
        # --- Interior architecture & floors (Grounded utilitarian matte-satin naval steel!) ---
        "ty_int_wall_light": _make_ship_tex_material(
            f"{pfx}_int_wall_light", "ship_hull_composite",
            tint=(0.74, 0.74, 0.72), uv_scale=0.42, metallic=0.15,
            rough_min=0.56, rough_max=0.74, specular=0.28,
            normal_strength=0.30, ao_strength=0.48, grime_amount=0.32, edge_wear=0.08, grain_strength=0.08, tex_mix=0.24,
        ),
        "ty_int_wall_mid": _make_ship_tex_material(
            f"{pfx}_int_wall_mid", "ship_hull_composite",
            tint=(0.38, 0.40, 0.43), uv_scale=0.46, metallic=0.42,
            rough_min=0.54, rough_max=0.72, specular=0.30,
            normal_strength=0.38, ao_strength=0.52, grime_amount=0.34, edge_wear=0.18, grain_strength=0.09, tex_mix=0.24,
        ),
        "ty_int_frame_dark": _make_ship_tex_material(
            f"{pfx}_int_frame_dark", "ship_hull_composite",
            tint=(0.15, 0.17, 0.19), uv_scale=0.52, metallic=0.48,
            rough_min=0.54, rough_max=0.72, specular=0.30,
            normal_strength=0.42, ao_strength=0.56, grime_amount=0.34, edge_wear=0.22, grain_strength=0.10, tex_mix=0.24,
        ),
        "ty_floor_deck_tile": _make_ship_tex_material(
            f"{pfx}_floor_deck_tile", "ship_hull_composite",
            tint=(0.24, 0.26, 0.28), uv_scale=0.50, metallic=0.36,
            rough_min=0.58, rough_max=0.76, specular=0.28,
            normal_strength=0.48, ao_strength=0.54, grime_amount=0.38, edge_wear=0.18, grain_strength=0.12, tex_mix=0.26,
        ),
        "ty_floor_grate": pbr.get_layered_material(
            f"{pfx}_floor_grate", "rusty_grate",
            tint=(0.40, 0.42, 0.45), climate="none", climate_amount=0.0,
            wealth=0.78, wear=max(0.18, wear * 0.85), uv_scale=1.25, triplanar=True,
            rough_bias=0.20, metallic_override=0.68, bump_strength=0.80,
        ),
        # --- Physicalized conduits & soft materials (Muted industrial pipework + worn tactical fabric!) ---
        "ty_pipe_power_amber": _make_ship_tex_material(
            f"{pfx}_pipe_power_amber", "ship_hull_composite",
            tint=(0.48, 0.33, 0.17), uv_scale=0.90, metallic=0.45,
            rough_min=0.48, rough_max=0.66, specular=0.32,
            normal_strength=0.20, ao_strength=0.44, grime_amount=0.30, edge_wear=0.14, grain_strength=0.07, tex_mix=0.20,
        ),
        "ty_pipe_coolant_cyan": _make_ship_tex_material(
            f"{pfx}_pipe_coolant_cyan", "ship_hull_composite",
            tint=(0.19, 0.36, 0.42), uv_scale=0.90, metallic=0.42,
            rough_min=0.48, rough_max=0.66, specular=0.32,
            normal_strength=0.20, ao_strength=0.44, grime_amount=0.30, edge_wear=0.14, grain_strength=0.07, tex_mix=0.20,
        ),
        "ty_pipe_fuel_red": _make_ship_tex_material(
            f"{pfx}_pipe_fuel_red", "ship_hull_composite",
            tint=(0.38, 0.16, 0.14), uv_scale=0.90, metallic=0.38,
            rough_min=0.50, rough_max=0.68, specular=0.30,
            normal_strength=0.20, ao_strength=0.44, grime_amount=0.30, edge_wear=0.14, grain_strength=0.07, tex_mix=0.20,
        ),
        "ty_hose_rubber": pbr.get_layered_material(
            f"{pfx}_hose_rubber", "canvas_tarp",
            tint=(0.08, 0.085, 0.09), climate="none", climate_amount=0.0,
            wealth=0.78, wear=max(0.14, wear * 0.45), uv_scale=2.40, triplanar=True,
            rough_bias=0.30, metallic_override=0.0, bump_strength=0.40,
        ),
        "ty_fabric_seat": _make_ship_tex_material(
            f"{pfx}_fabric_seat", "ship_fabric",
            tint=(0.15, 0.16, 0.18), uv_scale=1.60, metallic=0.0,
            rough_min=0.74, rough_max=0.90, specular=0.20,
            normal_strength=0.72, ao_strength=0.48, grime_amount=0.26, edge_wear=0.0, grain_strength=0.10, tex_mix=0.85,
        ),
        "ty_fabric_bunk": _make_ship_tex_material(
            f"{pfx}_fabric_bunk", "ship_fabric",
            tint=(0.42, 0.41, 0.35), uv_scale=1.40, metallic=0.0,
            rough_min=0.78, rough_max=0.94, specular=0.18,
            normal_strength=0.68, ao_strength=0.46, grime_amount=0.28, edge_wear=0.0, grain_strength=0.10, tex_mix=0.85,
        ),
        "ty_hazard_yellow": _make_ship_tex_material(
            f"{pfx}_hazard_yellow", "ship_hull_composite",
            tint=(0.56, 0.44, 0.17), uv_scale=0.65, metallic=0.10,
            rough_min=0.64, rough_max=0.80, specular=0.24,
            normal_strength=0.26, ao_strength=0.52, grime_amount=0.40, edge_wear=0.25, grain_strength=0.11, tex_mix=0.24,
        ),
        # --- Glass & optics ---
        "ty_canopy_glass": _make_dichroic_canopy_glass(f"{pfx}_canopy_glass"),
        "ty_glass_clear": pbr.get_glass_material(
            f"{pfx}_glass_clear", tint=(0.78, 0.86, 0.90), roughness=0.03, ior=1.48,
        ),
        # --- Emissive lighting, cores & status indicators (Restrained realistic luminance under AgX!) ---
        "ty_emi_cyan": pbr.get_emissive_material(f"{pfx}_emi_cyan", (0.16, 0.78, 0.96), strength=4.2),
        "ty_emi_amber": pbr.get_emissive_material(f"{pfx}_emi_amber", (0.94, 0.64, 0.24), strength=3.8),
        "ty_emi_warm": pbr.get_emissive_material(f"{pfx}_emi_warm", (0.98, 0.93, 0.84), strength=6.8),
        "ty_emi_red": pbr.get_emissive_material(f"{pfx}_emi_red", (0.92, 0.14, 0.09), strength=6.5),
        "ty_emi_green": pbr.get_emissive_material(f"{pfx}_emi_green", (0.18, 0.86, 0.42), strength=5.2),
        "ty_emi_ion_blue": pbr.get_emissive_material(f"{pfx}_emi_ion_blue", (0.22, 0.62, 0.98), strength=5.2),
        "ty_emi_radiator_cherry": pbr.get_emissive_material(f"{pfx}_emi_radiator_cherry", (0.88, 0.22, 0.05), strength=3.8),
        # --- Custom 2K UV-mapped screens & matte painted stencils ---
        "ty_ui_mfd": _make_atlas_material(
            f"{pfx}_ui_mfd", mfd_path, emission_strength=4.2, roughness=0.12, base_mult=0.20,
        ),
        "ty_decal_stencil": _make_atlas_material(
            f"{pfx}_decal_stencil", stencil_path, emission_strength=0.0, roughness=0.66, base_mult=0.92,
        ),
    }
    return mats
