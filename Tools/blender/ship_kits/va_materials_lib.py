"""Varda Aerospace Star-Citizen Photorealistic Stealth PBR Material Library, 2K Atlases & VardaKitBuilder.

Company #2 (`Varda Aerospace`) Visual DNA — Dead-Serious Photorealistic Stealth Aerospace:
  - Aegis Gladius / Sabre x Sukhoi Su-57 / Lockheed YF-23 / F-22 Have-Glass V RAM stealth precision
  - ZERO shiny/plastic clearcoat (`Coat Weight = 0.0` on ALL hull, composite & interior surfaces!)
  - ZERO flashy toy orange/bright gold! Pure weathered military stealth palette:
      * Matte Radar-Absorbent Charcoal-Graphite (`#23272E`, Roughness 0.60-0.78)
      * Weathered Dark Gunship Titanium (`#383E48`, Roughness 0.54-0.72)
      * Raw Dull Brushed Titanium Leading Edges (`#7A828C`, Roughness 0.42-0.58)
      * Low-Vis Tactical Steel-Blue (`#3D5B70`), Desaturated Slate-Teal & Faded Dark-Ochre/Chalk Markings
  - Multi-scale weathered grime/oil-streak roughness breakup (0.16-0.28 variation), panel tonal shift,
    micro-grain sandblasted bump & deep crevice Ambient Occlusion
  - 2048x2048 custom Varda Tactical MFD Atlas (`va_mfd_screens_atlas.png`) & Low-Vis Military Stealth
    Stencil Atlas (`va_hull_stencils_atlas.png`)
"""

from __future__ import annotations

import math
import os
import sys

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy  # noqa: E402
import numpy as np  # noqa: E402

from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402
from ship_kits.ship_geom import ShipKitBuilder  # noqa: E402
from ship_kits.ship_materials_lib import (  # noqa: E402
    TY_SHIP_TEX_DIR,
    _draw_circle,
    _draw_line,
    _draw_text,
    _fill_rect,
    _save_png_u8,
    _stroke_rect,
)

VA_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ship_kits", "varda_aerospace")
VA_TEX_DIR = os.path.join(VA_OUT_DIR, "textures")
VA_MFD_ATLAS_PATH = os.path.join(VA_TEX_DIR, "va_mfd_screens_atlas.png")
VA_STENCIL_ATLAS_PATH = os.path.join(VA_TEX_DIR, "va_hull_stencils_atlas.png")


# ---------------------------------------------------------------------------
# 36 Canonical Varda Aerospace Material Slots (Unique Datablock Per Slot!)
# ---------------------------------------------------------------------------
VA_SLOTS: list[str] = [
    # Stealth exterior hull & RAM composite armor
    "va_hull_stealth_carbon",
    "va_hull_titanium_silver",
    "va_hull_obsidian_slate",
    "va_accent_cobalt",
    "va_accent_gold",
    "va_accent_crimson",
    "va_armor_ram_dark",
    # Precision aerospace metals
    "va_titanium_bare",
    "va_titanium_heatblued",
    "va_chrome_rod",
    "va_gold_busbar",
    "va_copper_coil",
    # Sleek stealth interior & deck architecture
    "va_int_wall_slate",
    "va_int_wall_silver",
    "va_int_frame_carbon",
    "va_floor_titanium_deck",
    "va_floor_grate",
    # Physicalized stealth conduits, tires & flight alcantara
    "va_pipe_power_gold",
    "va_pipe_coolant_cyan",
    "va_pipe_fuel_cobalt",
    "va_hose_rubber",
    "va_alcantara_dark",
    "va_alcantara_stitch",
    "va_hazard_gold",
    # Dichroic canopy, smoked trench & sapphire EO/IR optics
    "va_canopy_gold_glass",
    "va_glass_smoked",
    "va_glass_sapphire",
    # Emissive lighting, afterburners, HUD & telemetry
    "va_emi_ice_cyan",
    "va_emi_cobalt",
    "va_emi_gold",
    "va_emi_hud_green",
    "va_emi_red",
    "va_emi_white",
    "va_emi_thermal_amber",
    # Custom 2K UV-mapped fighter MFDs & stealth stencils
    "va_ui_mfd",
    "va_decal_stencil",
]
VA_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(VA_SLOTS)}

# Automatic remap so inherited ShipKitBuilder helpers emit pure `va_*` slots with ZERO `ty_*` leakage!
_TY_TO_VA_MAP: dict[str, str] = {
    "ty_hull_ceramic_white": "va_hull_titanium_silver",
    "ty_hull_gunmetal": "va_hull_obsidian_slate",
    "ty_hull_slate": "va_int_wall_slate",
    "ty_hull_accent_amber": "va_accent_gold",
    "ty_hull_accent_crimson": "va_accent_crimson",
    "ty_armor_carbon": "va_armor_ram_dark",
    "ty_titanium_bare": "va_titanium_bare",
    "ty_titanium_heatblued": "va_titanium_heatblued",
    "ty_chrome_rod": "va_chrome_rod",
    "ty_copper_coil": "va_copper_coil",
    "ty_brass_fitting": "va_gold_busbar",
    "ty_int_wall_light": "va_int_wall_silver",
    "ty_int_wall_mid": "va_int_wall_slate",
    "ty_int_frame_dark": "va_int_frame_carbon",
    "ty_floor_deck_tile": "va_floor_titanium_deck",
    "ty_floor_grate": "va_floor_grate",
    "ty_pipe_power_amber": "va_pipe_power_gold",
    "ty_pipe_coolant_cyan": "va_pipe_coolant_cyan",
    "ty_pipe_fuel_red": "va_pipe_fuel_cobalt",
    "ty_hose_rubber": "va_hose_rubber",
    "ty_fabric_seat": "va_alcantara_dark",
    "ty_fabric_bunk": "va_alcantara_stitch",
    "ty_hazard_yellow": "va_hazard_gold",
    "ty_canopy_glass": "va_canopy_gold_glass",
    "ty_glass_clear": "va_glass_sapphire",
    "ty_emi_cyan": "va_emi_ice_cyan",
    "ty_emi_amber": "va_emi_gold",
    "ty_emi_warm": "va_emi_white",
    "ty_emi_red": "va_emi_red",
    "ty_emi_green": "va_emi_hud_green",
    "ty_emi_ion_blue": "va_emi_cobalt",
    "ty_emi_radiator_cherry": "va_emi_thermal_amber",
    "ty_ui_mfd": "va_ui_mfd",
    "ty_decal_stencil": "va_decal_stencil",
}


# ---------------------------------------------------------------------------
# UV Region Maps for Varda Aerospace 2048x2048 Tactical Atlases
# ---------------------------------------------------------------------------
VA_MFD_TILES: dict[str, tuple[int, int]] = {
    "fighter_hud":      (0, 0),
    "stealth_sig":      (1, 0),
    "weapons_bay":      (2, 0),
    "ewar_radar":       (3, 0),
    "thrust_vector":    (0, 1),
    "micro_reactor":    (1, 1),
    "cryo_stealth":     (2, 1),
    "jump_spool":       (3, 1),
    "recon_optics":     (0, 2),
    "wso_tactical":     (1, 2),
    "life_support":     (2, 2),
    "capacitor_boost":  (3, 2),
    "hatch_lock":       (0, 3),
    "conduit_bus":      (1, 3),
    "engine_diag":      (2, 3),
    "master_caution":   (3, 3),
}

_VA_STENCIL_PX_RECTS: dict[str, tuple[int, int, int, int]] = {
    "varda_badge":      (24,   20, 1008,  340),
    "danger_intake":    (1040, 20, 2024,  340),
    "ejection_seat":    (24,  372, 1008,  692),
    "no_step":          (1040,372, 2024,  692),
    "rescue_canopy":    (24,  724, 1008, 1044),
    "danger_exhaust":   (1040,724, 2024, 1044),
    "weapon_bay":       (24, 1076, 1008, 1396),
    "high_voltage":     (1040,1076,2024, 1396),
    "stealth_access":   (24, 1428, 1008, 1748),
    "squadron_stripe":  (1040,1428,2024, 1748),
    "hazard_chevrons":  (0,  1784, 2048, 2024),
}


def get_va_mfd_uv(tile_key: str) -> tuple[float, float, float, float]:
    tx, ty = VA_MFD_TILES.get(tile_key, (0, 0))
    pad = 0.005
    u0 = tx * 0.25 + pad
    u1 = (tx + 1) * 0.25 - pad
    v0 = 1.0 - (ty + 1) * 0.25 + pad
    v1 = 1.0 - ty * 0.25 - pad
    return (u0, v0, u1, v1)


def get_va_stencil_uv(region_key: str) -> tuple[float, float, float, float]:
    x0, y0, x1, y1 = _VA_STENCIL_PX_RECTS.get(region_key, _VA_STENCIL_PX_RECTS["varda_badge"])
    s = 2048.0
    return (x0 / s, 1.0 - y1 / s, x1 / s, 1.0 - y0 / s)


def _draw_triangle(arr: np.ndarray, p0: tuple[float, float], p1: tuple[float, float], p2: tuple[float, float], col, thick: int = 5) -> None:
    _draw_line(arr, p0[0], p0[1], p1[0], p1[1], col, thick=thick)
    _draw_line(arr, p1[0], p1[1], p2[0], p2[1], col, thick=thick)
    _draw_line(arr, p2[0], p2[1], p0[0], p0[1], col, thick=thick)


def generate_varda_aerospace_atlases(force: bool = True) -> tuple[str, str]:
    """Generates crisp 2048x2048 Varda Fighter MFD Atlas & Low-Visibility Military Stealth Stencil Atlas."""
    os.makedirs(VA_TEX_DIR, exist_ok=True)
    if not force and os.path.exists(VA_MFD_ATLAS_PATH) and os.path.exists(VA_STENCIL_ATLAS_PATH):
        return VA_MFD_ATLAS_PATH, VA_STENCIL_ATLAS_PATH

    # ------------------------------------------------------------------
    # 1. Varda Aerospace 2048x2048 Tactical Fighter MFD Atlas (4x4)
    # ------------------------------------------------------------------
    mfd = np.zeros((2048, 2048, 3), dtype=np.uint8)
    mfd[:, :] = (5, 10, 15)

    ICE = (72, 198, 224)
    STEEL_B = (66, 134, 184)
    DIM_B = (18, 46, 66)
    OCHRE = (196, 162, 82)
    CRIMSON = (206, 62, 54)
    EMERALD = (62, 214, 132)
    WHITE = (212, 224, 232)
    CARD = (9, 16, 24)

    def _frame(tx: int, ty: int, title: str, accent=ICE) -> tuple[int, int]:
        ox, oy = tx * 512, ty * 512
        _fill_rect(mfd, ox + 6, oy + 6, ox + 506, oy + 506, (7, 13, 20))
        for g in range(32, 512, 32):
            _fill_rect(mfd, ox + g, oy + 54, ox + g + 1, oy + 498, (13, 24, 34))
            _fill_rect(mfd, ox + 12, oy + g, ox + 500, oy + g + 1, (13, 24, 34))
        _stroke_rect(mfd, ox + 10, oy + 10, ox + 502, oy + 502, accent, t=4)
        _fill_rect(mfd, ox + 14, oy + 14, ox + 498, oy + 54, (12, 22, 34))
        _fill_rect(mfd, ox + 14, oy + 52, ox + 498, oy + 56, accent)
        _fill_rect(mfd, ox + 18, oy + 20, ox + 26, oy + 46, OCHRE)
        _draw_text(mfd, title, ox + 36, oy + 24, scale=3, col=WHITE)
        return ox, oy

    def _bar(ox: int, oy: int, x: int, y: int, w: int, h: int, frac: float, col, label: str = "") -> None:
        if label:
            _draw_text(mfd, label, ox + x, oy + y - 20, scale=2, col=ICE)
        _fill_rect(mfd, ox + x, oy + y, ox + x + w, oy + y + h, (12, 24, 34))
        _stroke_rect(mfd, ox + x, oy + y, ox + x + w, oy + y + h, DIM_B, t=2)
        fw = int((w - 6) * max(0.0, min(1.0, frac)))
        if fw > 0:
            _fill_rect(mfd, ox + x + 3, oy + y + 3, ox + x + 3 + fw, oy + y + h - 3, col)

    def _draw_shrike_icon(cx: float, cy: float, col=ICE, scale: float = 1.0) -> None:
        pts = [
            (cx, cy - 92 * scale),
            (cx + 22 * scale, cy - 34 * scale),
            (cx + 96 * scale, cy + 38 * scale),
            (cx + 90 * scale, cy + 56 * scale),
            (cx + 32 * scale, cy + 44 * scale),
            (cx + 38 * scale, cy + 82 * scale),
            (cx + 16 * scale, cy + 82 * scale),
            (cx + 12 * scale, cy + 68 * scale),
            (cx - 12 * scale, cy + 68 * scale),
            (cx - 16 * scale, cy + 82 * scale),
            (cx - 38 * scale, cy + 82 * scale),
            (cx - 32 * scale, cy + 44 * scale),
            (cx - 90 * scale, cy + 56 * scale),
            (cx - 96 * scale, cy + 38 * scale),
            (cx - 22 * scale, cy - 34 * scale),
        ]
        for i in range(len(pts)):
            p0, p1 = pts[i], pts[(i + 1) % len(pts)]
            _draw_line(mfd, p0[0], p0[1], p1[0], p1[1], col, thick=3)

    # (0,0) fighter_hud
    ox, oy = _frame(0, 0, "VA-HUD // INTERCEPT", EMERALD)
    cx, cy = ox + 256, oy + 280
    _draw_circle(mfd, cx, cy, 128, DIM_B, thick=2)
    _draw_circle(mfd, cx, cy, 20, EMERALD, thick=3)
    _draw_line(mfd, cx - 156, cy, cx - 30, cy, EMERALD, thick=3)
    _draw_line(mfd, cx + 30, cy, cx + 156, cy, EMERALD, thick=3)
    _draw_line(mfd, cx, cy - 36, cx, cy - 20, EMERALD, thick=3)
    for dy in (-92, -46, 46, 92):
        c_p = EMERALD if dy < 0 else OCHRE
        _draw_line(mfd, cx - 78, cy + dy, cx - 28, cy + dy, c_p, thick=2)
        _draw_line(mfd, cx + 28, cy + dy, cx + 78, cy + dy, c_p, thick=2)
    _draw_line(mfd, cx + 48, cy - 68, cx + 68, cy - 48, CRIMSON, thick=3)
    _draw_line(mfd, cx + 68, cy - 48, cx + 48, cy - 28, CRIMSON, thick=3)
    _draw_line(mfd, cx + 48, cy - 28, cx + 28, cy - 48, CRIMSON, thick=3)
    _draw_line(mfd, cx + 28, cy - 48, cx + 48, cy - 68, CRIMSON, thick=3)
    _stroke_rect(mfd, ox + 22, oy + 108, ox + 96, oy + 422, DIM_B, t=2)
    _stroke_rect(mfd, ox + 416, oy + 108, ox + 490, oy + 422, DIM_B, t=2)
    _draw_text(mfd, "M 2.4", ox + 26, oy + 80, scale=2, col=OCHRE)
    _draw_text(mfd, "418", ox + 28, oy + 262, scale=3, col=WHITE)
    _draw_text(mfd, "ALT", ox + 426, oy + 80, scale=2, col=OCHRE)
    _draw_text(mfd, "14.2K", ox + 418, oy + 262, scale=2, col=WHITE)
    _draw_text(mfd, "EMCON STEALTH // MASTER ARM", ox + 52, oy + 458, scale=2, col=EMERALD)

    # (1,0) stealth_sig
    ox, oy = _frame(1, 0, "STEALTH // EMCON", ICE)
    cx, cy = ox + 178, oy + 286
    _draw_circle(mfd, cx, cy, 128, STEEL_B, thick=4)
    _draw_circle(mfd, cx, cy, 108, ICE, thick=2)
    _draw_shrike_icon(cx, cy, col=EMERALD, scale=0.92)
    _bar(ox, oy, 330, 124, 152, 22, 0.14, ICE, "IR SIG 14%")
    _bar(ox, oy, 330, 194, 152, 22, 0.18, STEEL_B, "EM SIG 18%")
    _bar(ox, oy, 330, 264, 152, 22, 0.98, EMERALD, "SHIELD 98%")
    _bar(ox, oy, 330, 334, 152, 22, 1.00, EMERALD, "RAM SKIN OK")
    _bar(ox, oy, 330, 404, 152, 22, 0.86, OCHRE, "CAP BOOST")

    # (2,0) weapons_bay
    ox, oy = _frame(2, 0, "INTERNAL BAY // ORD", OCHRE)
    _stroke_rect(mfd, ox + 36, oy + 92, ox + 476, oy + 320, OCHRE, t=3)
    for mi in range(4):
        mx = ox + 82 + mi * 108
        _fill_rect(mfd, mx - 16, oy + 124, mx + 16, oy + 284, CARD)
        _stroke_rect(mfd, mx - 16, oy + 124, mx + 16, oy + 284, ICE if mi < 3 else OCHRE, t=3)
        _fill_rect(mfd, mx - 12, oy + 132, mx + 12, oy + 158, CRIMSON)
        _draw_text(mfd, f"M0{mi + 1}", mx - 18, oy + 292, scale=2, col=WHITE)
    _bar(ox, oy, 36, 370, 440, 24, 0.94, ICE, "PLASMA CANNON CHARGE 94%")
    _draw_text(mfd, "BAY DOORS: ARMED // 4x AIM-90", ox + 46, oy + 436, scale=2, col=OCHRE)

    # (3,0) ewar_radar
    ox, oy = _frame(3, 0, "AESA E-WAR RADAR", ICE)
    cx, cy = ox + 256, oy + 390
    for rad in (76, 152, 228, 300):
        for s in range(28):
            a0 = math.radians(-150 + s * (120.0 / 28))
            a1 = math.radians(-150 + (s + 1) * (120.0 / 28))
            _draw_line(mfd, cx + math.cos(a0) * rad, cy + math.sin(a0) * rad,
                       cx + math.cos(a1) * rad, cy + math.sin(a1) * rad, DIM_B, thick=2)
    _draw_line(mfd, cx, cy, cx - 260, cy - 150, ICE, thick=2)
    _draw_line(mfd, cx, cy, cx + 260, cy - 150, ICE, thick=2)
    _draw_line(mfd, cx, cy, cx + 96, cy - 268, EMERALD, thick=3)
    for bx, by, bc in ((cx - 64, cy - 172, CRIMSON), (cx + 88, cy - 210, CRIMSON), (cx - 12, cy - 110, OCHRE)):
        _fill_rect(mfd, bx - 7, by - 7, bx + 7, by + 7, bc)
        _stroke_rect(mfd, bx - 15, by - 15, bx + 15, by + 15, bc, t=2)
    _draw_text(mfd, "LPI TRACK: 03 BANDITS // LOCK", ox + 48, oy + 458, scale=2, col=CRIMSON)

    # (0,1) thrust_vector
    ox, oy = _frame(0, 1, "2D VECTOR NOZZLES", STEEL_B)
    for nx, lbl, val in ((140, "PORT 2D", 0.92), (372, "STBD 2D", 0.94)):
        _stroke_rect(mfd, ox + nx - 82, oy + 104, ox + nx + 82, oy + 268, ICE, t=3)
        _fill_rect(mfd, ox + nx - 64, oy + 156, ox + nx + 64, oy + 218, STEEL_B)
        _fill_rect(mfd, ox + nx - 46, oy + 170, ox + nx + 46, oy + 204, ICE)
        _draw_text(mfd, lbl, ox + nx - 46, oy + 282, scale=2, col=WHITE)
        _bar(ox, oy, nx - 82, 344, 164, 24, val, OCHRE, f"AB {int(val * 100)}%")
    _draw_text(mfd, "PITCH VECT: +4.0 DEG // SYNC", ox + 46, oy + 432, scale=2, col=EMERALD)

    # (1,1) micro_reactor
    ox, oy = _frame(1, 1, "S1 FUSION CORE", OCHRE)
    cx, cy = ox + 256, oy + 236
    for rad, c in ((110, OCHRE), (82, ICE), (48, WHITE)):
        _draw_circle(mfd, cx, cy, rad, c, thick=4)
    _bar(ox, oy, 40, 386, 432, 24, 0.96, OCHRE, "OUTPUT 32.8 MW // LOW-EM")
    _bar(ox, oy, 40, 446, 432, 24, 0.34, ICE, "HEATSINK TEMP 318K")

    # (2,1) cryo_stealth
    ox, oy = _frame(2, 1, "CRYO IR-SUPPRESS", ICE)
    for i in range(8):
        bx = ox + 42 + i * 54
        bh = int(110 + 96 * (0.45 + 0.55 * math.cos(i * 0.85)))
        _fill_rect(mfd, bx, oy + 324 - bh, bx + 36, oy + 324, ICE if i < 6 else OCHRE)
    _bar(ox, oy, 42, 374, 428, 24, 0.98, ICE, "THERMAL SINK 64K // ZERO PLUME")
    _draw_text(mfd, "PURGE VALVE: SEALED", ox + 52, oy + 442, scale=3, col=EMERALD)

    # (3,1) jump_spool
    ox, oy = _frame(3, 1, "GRAV JUMP SPOOL", STEEL_B)
    cx, cy = ox + 256, oy + 240
    for rad, col_r in ((36, WHITE), (74, ICE), (112, STEEL_B), (146, OCHRE)):
        _draw_circle(mfd, cx, cy, rad, col_r, thick=3)
    _bar(ox, oy, 42, 426, 428, 28, 1.00, EMERALD, "MICRO-JUMP SPOOL // 100% LOCK")

    # (0,2) recon_optics
    ox, oy = _frame(0, 2, "EO/IR CHIN OPTICS", EMERALD)
    cx, cy = ox + 256, oy + 256
    _stroke_rect(mfd, ox + 56, oy + 96, ox + 456, oy + 382, EMERALD, t=2)
    _draw_circle(mfd, cx, cy, 74, EMERALD, thick=3)
    _draw_line(mfd, cx - 140, cy, cx - 24, cy, EMERALD, thick=2)
    _draw_line(mfd, cx + 24, cy, cx + 140, cy, EMERALD, thick=2)
    _draw_line(mfd, cx, cy - 110, cx, cy - 24, EMERALD, thick=2)
    _draw_line(mfd, cx, cy + 24, cx, cy + 110, EMERALD, thick=2)
    _draw_text(mfd, "FLIR 24X // LASER DESIG ON", ox + 58, oy + 432, scale=2, col=OCHRE)

    # (1,2) wso_tactical
    ox, oy = _frame(1, 2, "WSO // RECON TACTICAL", ICE)
    cx, cy = ox + 256, oy + 276
    for rad in (52, 104, 156, 196):
        _draw_circle(mfd, cx, cy, rad, DIM_B, thick=2)
    _draw_line(mfd, cx - 196, cy, cx + 196, cy, DIM_B, thick=1)
    _draw_line(mfd, cx, cy - 196, cx, cy + 196, DIM_B, thick=1)
    _draw_shrike_icon(cx, cy, col=ICE, scale=0.35)
    for bx, by, bc in ((cx + 88, cy - 92, CRIMSON), (cx - 112, cy - 64, OCHRE), (cx + 122, cy + 52, EMERALD)):
        _stroke_rect(mfd, bx - 14, by - 14, bx + 14, by + 14, bc, t=3)
        _draw_line(mfd, bx, by, bx - 22, by + 26, bc, thick=2)
    _draw_text(mfd, "ECM JAMMING ACTIVE // 3 TRACKS", ox + 42, oy + 462, scale=2, col=ICE)

    # (2,2) life_support
    ox, oy = _frame(2, 2, "OBOGS // LIFE SUPP", EMERALD)
    _bar(ox, oy, 42, 128, 428, 32, 0.99, EMERALD, "O2 ENRICHMENT 99.2%")
    _bar(ox, oy, 42, 218, 428, 32, 0.96, ICE, "COCKPIT PSI 14.7 NOM")
    _bar(ox, oy, 42, 308, 428, 32, 0.12, EMERALD, "CO2 SCRUBBER 12%")
    _draw_text(mfd, "G-SUIT PRESSURE: ARMED", ox + 58, oy + 412, scale=2, col=OCHRE)

    # (3,2) capacitor_boost
    ox, oy = _frame(3, 2, "S1 BOOST CAPACITOR", OCHRE)
    for ci in range(4):
        x0 = ox + 46 + ci * 108
        _fill_rect(mfd, x0, oy + 112, x0 + 82, oy + 324, CARD)
        _stroke_rect(mfd, x0, oy + 112, x0 + 82, oy + 324, OCHRE, t=3)
        _fill_rect(mfd, x0 + 10, oy + 132, x0 + 72, oy + 314, OCHRE if ci < 3 else ICE)
    _bar(ox, oy, 42, 376, 428, 28, 0.95, OCHRE, "DISCHARGE READY // 95% FULL")
    _draw_text(mfd, "WEP + AFTERBURNER BUS", ox + 78, oy + 448, scale=2, col=WHITE)

    # (0,3) hatch_lock
    ox, oy = _frame(0, 3, "PRESSURE BULKHEAD", ICE)
    _stroke_rect(mfd, ox + 48, oy + 96, ox + 464, oy + 308, ICE, t=4)
    _fill_rect(mfd, ox + 66, oy + 114, ox + 246, oy + 290, (14, 44, 56))
    _fill_rect(mfd, ox + 266, oy + 114, ox + 446, oy + 290, (36, 30, 18))
    _draw_text(mfd, "SEALED", ox + 86, oy + 190, scale=3, col=EMERALD)
    _draw_text(mfd, "1.0 ATM", ox + 282, oy + 190, scale=3, col=OCHRE)
    _draw_text(mfd, "CHEVRON LOCK ENGAGED", ox + 66, oy + 380, scale=2, col=EMERALD)

    # (1,3) conduit_bus
    ox, oy = _frame(1, 3, "S1 BUS CONDUITS", OCHRE)
    _draw_line(mfd, ox + 56, oy + 178, ox + 456, oy + 178, OCHRE, thick=8)
    _draw_line(mfd, ox + 56, oy + 312, ox + 456, oy + 312, ICE, thick=8)
    for rx in (136, 256, 376):
        _fill_rect(mfd, ox + rx - 22, oy + 154, ox + rx + 22, oy + 202, EMERALD)
        _fill_rect(mfd, ox + rx - 22, oy + 288, ox + rx + 22, oy + 336, ICE)
    _draw_text(mfd, "FUSE 01-03 // NOMINAL", ox + 68, oy + 422, scale=2, col=EMERALD)

    # (2,3) engine_diag
    ox, oy = _frame(2, 3, "INTERCEPTOR DRIVE", STEEL_B)
    _bar(ox, oy, 36, 118, 200, 26, 0.90, ICE, "PORT CORE 90%")
    _bar(ox, oy, 276, 118, 200, 26, 0.92, ICE, "STBD CORE 92%")
    _bar(ox, oy, 36, 198, 440, 26, 0.96, OCHRE, "PLASMA VECTOR PRESSURE 96%")
    _stroke_rect(mfd, ox + 36, oy + 256, ox + 476, oy + 394, DIM_B, t=2)
    for i in range(430):
        y_w = int(oy + 325 + math.sin(i * 0.065) * 40 * math.cos(i * 0.016))
        _fill_rect(mfd, ox + 40 + i, y_w - 2, ox + 43 + i, y_w + 2, ICE)
    _draw_text(mfd, "STEALTH CRUISE // VECTOR SYNC", ox + 46, oy + 436, scale=2, col=EMERALD)

    # (3,3) master_caution
    ox, oy = _frame(3, 3, "EMCON ANNUNCIATOR", OCHRE)
    cells = [
        ("PWR", OCHRE), ("SHD", ICE), ("ENG", STEEL_B), ("JMP", ICE),
        ("CLR", ICE), ("O2", EMERALD), ("EWR", EMERALD), ("CAP", OCHRE),
        ("GEAR", EMERALD), ("BAY", OCHRE), ("LOCK", ICE), ("ARM", CRIMSON),
    ]
    for idx, (lbl, c) in enumerate(cells):
        gx, gy = idx % 4, idx // 4
        x0, y0 = ox + 28 + gx * 116, oy + 96 + gy * 118
        _fill_rect(mfd, x0, y0, x0 + 104, y0 + 96, (12, 20, 28))
        _stroke_rect(mfd, x0, y0, x0 + 104, y0 + 96, c, t=4)
        _fill_rect(mfd, x0 + 8, y0 + 8, x0 + 96, y0 + 24, c)
        _draw_text(mfd, lbl, x0 + 16, y0 + 48, scale=3, col=c)

    _save_png_u8(VA_MFD_ATLAS_PATH, mfd)

    # ------------------------------------------------------------------
    # 2. Varda Aerospace 2048x2048 LOW-VISIBILITY MILITARY STEALTH STENCILS
    #    (Faded chalk-grey, steel-blue & weathered ochre — ZERO neon or toy orange!)
    # ------------------------------------------------------------------
    st = np.zeros((2048, 2048, 3), dtype=np.uint8)
    st[:, :] = (32, 36, 42)

    CHALK = (176, 184, 194)
    SUB_CHALK = (138, 146, 156)
    LV_BLUE = (76, 114, 142)
    LV_OCHRE = (158, 134, 78)
    LV_RED = (146, 56, 50)
    RAM_BG = (30, 34, 40)
    SLATE_BG = (42, 47, 55)

    def _plate(key: str, bg, border, accent, headline: str, sub: str, stripe_col=None, icon: str = "") -> None:
        x0, y0, x1, y1 = _VA_STENCIL_PX_RECTS[key]
        _fill_rect(st, x0, y0, x1, y1, bg)
        _stroke_rect(st, x0 + 8, y0 + 8, x1 - 8, y1 - 8, border, t=6)
        if stripe_col is not None:
            _fill_rect(st, x0 + 20, y0 + 20, x0 + 58, y1 - 20, stripe_col)
            tx = x0 + 86
        else:
            tx = x0 + 42
        if icon == "tri":
            _draw_triangle(st, (tx + 54, y0 + 54), (tx + 108, y0 + 248), (tx, y0 + 248), border, thick=8)
            _draw_text(st, "!", tx + 38, y0 + 128, scale=10, col=accent)
            tx += 136
        elif icon == "chev":
            _draw_line(st, tx, y0 + 82, tx + 42, y0 + 238, border, thick=10)
            _draw_line(st, tx + 42, y0 + 238, tx + 84, y0 + 82, border, thick=10)
            _draw_line(st, tx + 22, y0 + 82, tx + 42, y0 + 158, CHALK, thick=6)
            _draw_line(st, tx + 42, y0 + 158, tx + 62, y0 + 82, CHALK, thick=6)
            tx += 112
        _draw_text(st, headline, tx, y0 + 66, scale=7, col=accent)
        _fill_rect(st, tx, y0 + 156, x1 - 42, y0 + 163, border)
        _draw_text(st, sub, tx, y0 + 194, scale=5, col=SUB_CHALK)

    _plate("varda_badge", RAM_BG, LV_BLUE, CHALK,
           "VARDA AEROSPACE", "MK-V STEALTH DIVISION", stripe_col=LV_BLUE, icon="chev")
    _plate("danger_intake", RAM_BG, LV_RED, CHALK,
           "DANGER", "JET INTAKE SUCTION", stripe_col=LV_RED, icon="tri")
    _plate("ejection_seat", RAM_BG, LV_OCHRE, CHALK,
           "EJECTION SEAT", "DANGER // ROCKET CATAPULT", stripe_col=LV_RED, icon="tri")
    _plate("no_step", SLATE_BG, (112, 120, 132), CHALK,
           "VARDA // NO STEP", "RAM STEALTH COMPOSITE", stripe_col=(92, 100, 112))
    _plate("rescue_canopy", (134, 114, 64), (28, 32, 38), (24, 28, 34),
           "RESCUE >>", "CANOPY JETTISON RELEASE", stripe_col=LV_RED)
    _plate("danger_exhaust", RAM_BG, LV_OCHRE, CHALK,
           "CAUTION // 2D", "VECTOR EXHAUST PLUME", stripe_col=LV_OCHRE)
    _plate("weapon_bay", RAM_BG, LV_RED, CHALK,
           "ORDNANCE BAY", "LIVE STEALTH MUNITIONS", stripe_col=LV_RED)
    _plate("high_voltage", RAM_BG, LV_OCHRE, CHALK,
           "HIGH DISCHARGE", "S1 POWER BUS MODULE", stripe_col=LV_OCHRE)
    _plate("stealth_access", SLATE_BG, LV_BLUE, CHALK,
           "S1 SERVICE BAY", "QUICK-RELEASE MODULE", stripe_col=LV_BLUE)
    _plate("squadron_stripe", RAM_BG, LV_BLUE, CHALK,
           "VA-07 // SHRIKE", "LOW-OBS INTERCEPTOR", stripe_col=LV_OCHRE, icon="chev")

    # Weathered muted dark-ochre & matte charcoal stealth caution chevrons (ZERO toy yellow/orange!)
    hx0, hy0, hx1, hy1 = _VA_STENCIL_PX_RECTS["hazard_chevrons"]
    yy, xx = np.mgrid[hy0:hy1, hx0:hx1]
    band = ((xx + yy) // 64) % 2
    st[hy0:hy1, hx0:hx1] = np.where(
        band[:, :, None] == 0,
        np.array([148, 126, 72], dtype=np.uint8),
        np.array([28, 32, 38], dtype=np.uint8),
    )

    _save_png_u8(VA_STENCIL_ATLAS_PATH, st)
    return VA_MFD_ATLAS_PATH, VA_STENCIL_ATLAS_PATH


# ---------------------------------------------------------------------------
# Specialized Photorealistic Aerospace Shaders (ZERO Plastic Clearcoat!)
# ---------------------------------------------------------------------------
def _make_va_atlas_material(
    mat_name: str,
    atlas_path: str,
    emission_strength: float = 3.2,
    roughness: float = 0.56,
    base_mult: float = 0.88,
    specular: float = 0.28,
) -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.roughness = roughness
    mat.metallic = 0.04
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)
    bsdf.inputs["Roughness"].default_value = roughness
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = specular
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
        img_key = f"va_atlas_{os.path.basename(atlas_path)}"
        img = bpy.data.images.get(img_key)
        if img is not None:
            try:
                img.reload()
            except Exception:
                pass
        else:
            img = bpy.data.images.load(atlas_path, check_existing=True)
            img.name = img_key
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
        bsdf.inputs["Base Color"].default_value = (0.04, 0.10, 0.16, 1.0)
        if bsdf.inputs.get("Emission Color") is not None:
            bsdf.inputs["Emission Color"].default_value = (0.14, 0.72, 0.88, 1.0)

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_va_heatblued_titanium(mat_name: str) -> bpy.types.Material:
    """Photorealistic heat-tempered exhaust titanium with matte carbon soot streaks & weathered roughness (0.38-0.60)."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.diffuse_color = (0.18, 0.21, 0.28, 1.0)
    mat.metallic = 0.88
    mat.roughness = 0.46
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 0)
    bsdf.inputs["Metallic"].default_value = 0.88
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-620, 0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-360, 180)
    lw.inputs["Blend"].default_value = 0.36

    noise_soot = nt.nodes.new("ShaderNodeTexNoise")
    noise_soot.location = (-360, -40)
    noise_soot.inputs["Scale"].default_value = 5.5
    noise_soot.inputs["Detail"].default_value = 8.0
    noise_soot.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], noise_soot.inputs["Vector"])

    mix_f = nt.nodes.new("ShaderNodeMix")
    mix_f.data_type = "FLOAT"
    mix_f.location = (-140, 120)
    mix_f.inputs[0].default_value = 0.48
    nt.links.new(lw.outputs["Facing"], mix_f.inputs[2])
    nt.links.new(noise_soot.outputs["Fac"], mix_f.inputs[3])

    # Grounded jet-exhaust heat temper: matte charcoal soot -> smoked steel-indigo -> dull bronze-titanium!
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (40, 160)
    cr = ramp.color_ramp
    cr.elements[0].position = 0.16
    cr.elements[0].color = (0.055, 0.060, 0.072, 1.0)  # Matte carbon exhaust soot
    e1 = cr.elements.new(0.46)
    e1.color = (0.14, 0.18, 0.28, 1.0)                 # Smoked heat-blued steel
    e2 = cr.elements.new(0.72)
    e2.color = (0.28, 0.24, 0.22, 1.0)                 # Burnished exhaust violet-grey
    cr.elements[1].position = 0.92
    cr.elements[1].color = (0.42, 0.34, 0.22, 1.0)     # Heat-tempered titanium straw
    nt.links.new(mix_f.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    # Weathered roughness variation (sooty matte 0.62 -> heat-burnished satin 0.36)
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.location = (40, -60)
    r_map.inputs["From Min"].default_value = 0.25
    r_map.inputs["From Max"].default_value = 0.78
    r_map.inputs["To Min"].default_value = 0.36
    r_map.inputs["To Max"].default_value = 0.62
    nt.links.new(noise_soot.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (100, -240)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(noise_soot.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_va_glass(
    mat_name: str,
    transp_col: tuple[float, float, float],
    glossy_col: tuple[float, float, float],
    fresnel_blend: float = 0.18,
    roughness: float = 0.04,
) -> bpy.types.Material:
    """Thin-sheet stealth dichroic / smoked / sapphire optical glass (zero cloudy Cycles refraction!)."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.diffuse_color = (*glossy_col, 0.34)
    mat.metallic = 0.12
    mat.roughness = roughness
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (320, 0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-80, 200)
    lw.inputs["Blend"].default_value = fresnel_blend

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (40, 40)
    transp.inputs["Color"].default_value = (*transp_col, 1.0)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.location = (40, -140)
    glossy.inputs["Color"].default_value = (*glossy_col, 1.0)
    glossy.inputs["Roughness"].default_value = roughness

    nt.links.new(lw.outputs["Fresnel"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_va_ship_tex_material(
    mat_name: str,
    stem: str = "ship_hull_composite",
    tint: tuple[float, float, float] = (0.145, 0.160, 0.185),
    uv_scale: float = 0.72,
    metallic: float = 0.35,
    rough_min: float = 0.56,
    rough_max: float = 0.76,
    specular: float = 0.30,
    normal_strength: float = 0.42,
    ao_strength: float = 0.46,
    grain_strength: float = 0.08,
    grime_amount: float = 0.22,
) -> bpy.types.Material:
    """Photorealistic weathered matte-satin military stealth aerospace PBR shader.

    Features:
      - STRICTLY ZERO clearcoat (`Coat Weight = 0.0`) & grounded `Specular IOR Level` (0.24-0.38)
      - Realistic matte-satin weathered roughness range (`rough_min..rough_max`) with multi-scale
        oil-streak / RAM coating weathering breakup (0.18-0.26 variation across panels!)
      - Subtle macro panel tonal shift + micro-grain sandblasted bump + deep Cycles crevice AO!
    """
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    col_path = os.path.join(TY_SHIP_TEX_DIR, f"{stem}_col.png")
    nor_path = os.path.join(TY_SHIP_TEX_DIR, f"{stem}_nor.png")
    orm_path = os.path.join(TY_SHIP_TEX_DIR, f"{stem}_orm.png")
    if not os.path.exists(col_path):
        return pbr.get_layered_material(
            mat_name, "brushed_titanium", tint=tint, climate="none", climate_amount=0.0,
            wealth=0.80, wear=0.14, uv_scale=uv_scale, triplanar=True,
            rough_bias=0.18, metallic_override=metallic, bump_strength=0.12,
        )

    def _load_tex(fpath: str, cs: str) -> bpy.types.Image:
        key = f"va_shiptex_{os.path.basename(fpath)}"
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
    mat.roughness = (rough_min + rough_max) * 0.5
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1120, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (780, 0)
    bsdf.inputs["Metallic"].default_value = metallic
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1040, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-840, 120)
    mp.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    # Multi-scale object-space weathering noise (broad oil/RAM grime + fine surface grain!)
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-680, -340)
    n_macro.inputs["Scale"].default_value = 2.4
    n_macro.inputs["Detail"].default_value = 7.0
    n_macro.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    n_grain = nt.nodes.new("ShaderNodeTexNoise")
    n_grain.location = (-680, -560)
    n_grain.inputs["Scale"].default_value = 42.0
    n_grain.inputs["Detail"].default_value = 5.0
    n_grain.inputs["Roughness"].default_value = 0.70
    nt.links.new(tc.outputs["Object"], n_grain.inputs["Vector"])

    # 1. Albedo: 2K aerospace panel base x tint x subtle weathered tonal breakup x deep crevice AO!
    tex_col = nt.nodes.new("ShaderNodeTexImage")
    tex_col.location = (-520, 320)
    tex_col.image = _load_tex(col_path, "sRGB")
    nt.links.new(mp.outputs["Vector"], tex_col.inputs["Vector"])

    bc = nt.nodes.new("ShaderNodeBrightContrast")
    bc.location = (-240, 320)
    bc.inputs["Bright"].default_value = 0.22
    bc.inputs["Contrast"].default_value = 0.10
    nt.links.new(tex_col.outputs["Color"], bc.inputs["Color"])

    mix_tint = nt.nodes.new("ShaderNodeMix")
    mix_tint.data_type = "RGBA"
    mix_tint.blend_type = "MULTIPLY"
    mix_tint.clamp_result = True
    mix_tint.location = (-20, 320)
    mix_tint.inputs[0].default_value = 1.0
    mix_tint.inputs[7].default_value = (*tint, 1.0)
    nt.links.new(bc.outputs["Color"], mix_tint.inputs[6])

    # Subtle weathered tonal patina variation across matte panels (+/- 12%)
    patina_ramp = nt.nodes.new("ShaderNodeValToRGB")
    patina_ramp.location = (-240, 80)
    patina_ramp.color_ramp.elements[0].position = 0.28
    patina_ramp.color_ramp.elements[0].color = (0.82, 0.83, 0.85, 1.0)
    patina_ramp.color_ramp.elements[1].position = 0.74
    patina_ramp.color_ramp.elements[1].color = (1.06, 1.06, 1.05, 1.0)
    nt.links.new(n_macro.outputs["Fac"], patina_ramp.inputs["Fac"])

    mix_patina = nt.nodes.new("ShaderNodeMix")
    mix_patina.data_type = "RGBA"
    mix_patina.blend_type = "MULTIPLY"
    mix_patina.clamp_result = True
    mix_patina.location = (220, 300)
    mix_patina.inputs[0].default_value = grime_amount
    nt.links.new(mix_tint.outputs[2], mix_patina.inputs[6])
    nt.links.new(patina_ramp.outputs["Color"], mix_patina.inputs[7])

    # Deep Cycles crevice Ambient Occlusion for crisp hard-surface seam grounding
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.location = (220, 480)
    ao.inputs["Distance"].default_value = 0.34
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.clamp_result = True
    mix_ao.location = (480, 300)
    mix_ao.inputs[0].default_value = ao_strength
    nt.links.new(mix_patina.outputs[2], mix_ao.inputs[6])
    nt.links.new(ao.outputs["Color"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    # 2. Weathered Roughness: ORM green blended 50/50 with macro grime streaks mapped cleanly into [rough_min, rough_max]!
    if os.path.exists(orm_path):
        tex_orm = nt.nodes.new("ShaderNodeTexImage")
        tex_orm.location = (-520, -40)
        tex_orm.image = _load_tex(orm_path, "Non-Color")
        nt.links.new(mp.outputs["Vector"], tex_orm.inputs["Vector"])
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.location = (-240, -40)
        nt.links.new(tex_orm.outputs["Color"], sep.inputs["Color"])

        r_blend = nt.nodes.new("ShaderNodeMix")
        r_blend.data_type = "FLOAT"
        r_blend.location = (60, -80)
        r_blend.inputs[0].default_value = 0.55
        nt.links.new(sep.outputs["Green"], r_blend.inputs[2])
        nt.links.new(n_macro.outputs["Fac"], r_blend.inputs[3])

        r_rng = nt.nodes.new("ShaderNodeMapRange")
        r_rng.clamp = True
        r_rng.location = (340, -80)
        r_rng.inputs["From Min"].default_value = 0.20
        r_rng.inputs["From Max"].default_value = 0.80
        r_rng.inputs["To Min"].default_value = rough_min
        r_rng.inputs["To Max"].default_value = rough_max
        nt.links.new(r_blend.outputs[0], r_rng.inputs["Value"])
        nt.links.new(r_rng.outputs["Result"], bsdf.inputs["Roughness"])
    else:
        r_rng = nt.nodes.new("ShaderNodeMapRange")
        r_rng.clamp = True
        r_rng.location = (340, -80)
        r_rng.inputs["From Min"].default_value = 0.25
        r_rng.inputs["From Max"].default_value = 0.78
        r_rng.inputs["To Min"].default_value = rough_min
        r_rng.inputs["To Max"].default_value = rough_max
        nt.links.new(n_macro.outputs["Fac"], r_rng.inputs["Value"])
        nt.links.new(r_rng.outputs["Result"], bsdf.inputs["Roughness"])

    # 3. Panel-Seam Normal Map + subtle sandblasted RAM micro-grain Bump!
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (480, -340)
    bump.inputs["Strength"].default_value = grain_strength
    bump.inputs["Distance"].default_value = 0.0018
    nt.links.new(n_grain.outputs["Fac"], bump.inputs["Height"])

    if os.path.exists(nor_path) and normal_strength > 0.01:
        tex_nor = nt.nodes.new("ShaderNodeTexImage")
        tex_nor.location = (-520, -320)
        tex_nor.image = _load_tex(nor_path, "Non-Color")
        nt.links.new(mp.outputs["Vector"], tex_nor.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (180, -320)
        nmap.space = "TANGENT"
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(tex_nor.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bump.inputs["Normal"])

    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# Build Complete 36-Slot Photorealistic Matte-Satin Varda Aerospace Material Library
# ---------------------------------------------------------------------------
def build_varda_aerospace_materials(
    livery: str = "stealth",
    wear: float = 0.14,
) -> dict[str, bpy.types.Material]:
    """Builds and caches all 36 Varda Aerospace photorealistic weathered matte-satin PBR materials."""
    mfd_path, stencil_path = generate_varda_aerospace_atlases(force=True)
    pfx = f"VA_{livery}_{int(round(wear * 100))}"

    # Dead-serious photorealistic low-vis stealth palette (ZERO shiny toy clearcoat, ZERO bright orange/gold!)
    steel_blue_rgb = (0.21, 0.32, 0.41) if livery == "stealth" else (0.25, 0.38, 0.48)
    ochre_tact_rgb = (0.48, 0.41, 0.25)  # Muted faded tactical ochre / weathered military brass-khaki

    mats: dict[str, bpy.types.Material] = {
        # --- Matte RAM Stealth Exterior Hull & Gunship Titanium Armor (Coat=0.0, Roughness 0.56-0.78!) ---
        "va_hull_stealth_carbon": _make_va_ship_tex_material(
            f"{pfx}_hull_stealth_carbon", "ship_hull_composite",
            tint=(0.148, 0.162, 0.188), uv_scale=0.72, metallic=0.34,
            rough_min=0.58, rough_max=0.78, specular=0.28,
            normal_strength=0.46, ao_strength=0.48, grain_strength=0.10, grime_amount=0.28,
        ),
        "va_hull_titanium_silver": _make_va_ship_tex_material(
            f"{pfx}_hull_titanium_silver", "ship_hull_composite",
            tint=(0.50, 0.54, 0.59), uv_scale=0.95, metallic=0.82,
            rough_min=0.42, rough_max=0.58, specular=0.36,
            normal_strength=0.26, ao_strength=0.38, grain_strength=0.08, grime_amount=0.24,
        ),
        "va_hull_obsidian_slate": _make_va_ship_tex_material(
            f"{pfx}_hull_obsidian_slate", "ship_hull_composite",
            tint=(0.24, 0.27, 0.32), uv_scale=0.78, metallic=0.46,
            rough_min=0.56, rough_max=0.74, specular=0.30,
            normal_strength=0.46, ao_strength=0.46, grain_strength=0.09, grime_amount=0.26,
        ),
        "va_accent_cobalt": _make_va_ship_tex_material(
            f"{pfx}_accent_cobalt", "ship_hull_composite",
            tint=steel_blue_rgb, uv_scale=0.84, metallic=0.24,
            rough_min=0.58, rough_max=0.74, specular=0.26,
            normal_strength=0.30, ao_strength=0.38, grain_strength=0.08, grime_amount=0.24,
        ),
        "va_accent_gold": _make_va_ship_tex_material(
            f"{pfx}_accent_gold", "ship_hull_composite",
            tint=ochre_tact_rgb, uv_scale=1.00, metallic=0.32,
            rough_min=0.58, rough_max=0.74, specular=0.28,
            normal_strength=0.24, ao_strength=0.38, grain_strength=0.08, grime_amount=0.24,
        ),
        "va_accent_crimson": _make_va_ship_tex_material(
            f"{pfx}_accent_crimson", "ship_hull_composite",
            tint=(0.44, 0.14, 0.12), uv_scale=0.86, metallic=0.18,
            rough_min=0.58, rough_max=0.74, specular=0.26,
            normal_strength=0.28, ao_strength=0.40, grain_strength=0.08, grime_amount=0.24,
        ),
        "va_armor_ram_dark": _make_va_ship_tex_material(
            f"{pfx}_armor_ram_dark", "ship_hull_composite",
            tint=(0.082, 0.092, 0.112), uv_scale=1.10, metallic=0.24,
            rough_min=0.68, rough_max=0.84, specular=0.22,
            normal_strength=0.44, ao_strength=0.50, grain_strength=0.12, grime_amount=0.26,
        ),
        # --- Precision Aerospace Raw Metals (Brushed Dull Titanium, Heat-Tempered Soot Exhaust, Satin Chrome) ---
        "va_titanium_bare": _make_va_ship_tex_material(
            f"{pfx}_titanium_bare", "ship_hull_composite",
            tint=(0.60, 0.64, 0.69), uv_scale=1.20, metallic=0.88,
            rough_min=0.40, rough_max=0.56, specular=0.38,
            normal_strength=0.20, ao_strength=0.34, grain_strength=0.07, grime_amount=0.22,
        ),
        "va_titanium_heatblued": _make_va_heatblued_titanium(f"{pfx}_titanium_heatblued"),
        "va_chrome_rod": _make_va_ship_tex_material(
            f"{pfx}_chrome_rod", "ship_hull_composite",
            tint=(0.82, 0.85, 0.88), uv_scale=1.25, metallic=0.96,
            rough_min=0.18, rough_max=0.30, specular=0.45,
            normal_strength=0.05, ao_strength=0.18, grain_strength=0.02, grime_amount=0.10,
        ),
        "va_gold_busbar": _make_va_ship_tex_material(
            f"{pfx}_gold_busbar", "ship_hull_composite",
            tint=(0.58, 0.47, 0.26), uv_scale=1.20, metallic=0.86,
            rough_min=0.42, rough_max=0.56, specular=0.36,
            normal_strength=0.18, ao_strength=0.32, grain_strength=0.06, grime_amount=0.20,
        ),
        "va_copper_coil": _make_va_ship_tex_material(
            f"{pfx}_copper_coil", "ship_hull_composite",
            tint=(0.66, 0.36, 0.18), uv_scale=1.20, metallic=0.88,
            rough_min=0.40, rough_max=0.56, specular=0.36,
            normal_strength=0.20, ao_strength=0.34, grain_strength=0.06, grime_amount=0.20,
        ),
        # --- Matte-Satin Stealth Interior Architecture & Worn Deck Plating (Roughness 0.50-0.72) ---
        "va_int_wall_slate": _make_va_ship_tex_material(
            f"{pfx}_int_wall_slate", "ship_hull_composite",
            tint=(0.24, 0.27, 0.32), uv_scale=0.68, metallic=0.32,
            rough_min=0.52, rough_max=0.68, specular=0.30,
            normal_strength=0.38, ao_strength=0.44, grain_strength=0.08, grime_amount=0.22,
        ),
        "va_int_wall_silver": _make_va_ship_tex_material(
            f"{pfx}_int_wall_silver", "ship_hull_composite",
            tint=(0.54, 0.58, 0.63), uv_scale=0.66, metallic=0.58,
            rough_min=0.48, rough_max=0.64, specular=0.34,
            normal_strength=0.32, ao_strength=0.38, grain_strength=0.07, grime_amount=0.20,
        ),
        "va_int_frame_carbon": _make_va_ship_tex_material(
            f"{pfx}_int_frame_carbon", "ship_hull_composite",
            tint=(0.135, 0.152, 0.180), uv_scale=0.80, metallic=0.44,
            rough_min=0.54, rough_max=0.70, specular=0.30,
            normal_strength=0.44, ao_strength=0.48, grain_strength=0.09, grime_amount=0.24,
        ),
        "va_floor_titanium_deck": _make_va_ship_tex_material(
            f"{pfx}_floor_titanium_deck", "ship_hull_composite",
            tint=(0.20, 0.23, 0.27), uv_scale=0.84, metallic=0.52,
            rough_min=0.56, rough_max=0.74, specular=0.30,
            normal_strength=0.56, ao_strength=0.48, grain_strength=0.11, grime_amount=0.28,
        ),
        "va_floor_grate": _make_va_ship_tex_material(
            f"{pfx}_floor_grate", "ship_deck_grate",
            tint=(0.38, 0.42, 0.48), uv_scale=1.10, metallic=0.78,
            rough_min=0.48, rough_max=0.66, specular=0.34,
            normal_strength=0.68, ao_strength=0.46, grain_strength=0.10, grime_amount=0.26,
        ),
        # --- Physicalized Conduits, Aircraft Rubber Tires & Matte Ballistic Alcantara ---
        "va_pipe_power_gold": _make_va_ship_tex_material(
            f"{pfx}_pipe_power_gold", "ship_hull_composite",
            tint=(0.54, 0.43, 0.22), uv_scale=1.20, metallic=0.48,
            rough_min=0.52, rough_max=0.68, specular=0.32,
            normal_strength=0.22, ao_strength=0.36, grain_strength=0.06, grime_amount=0.20,
        ),
        "va_pipe_coolant_cyan": _make_va_ship_tex_material(
            f"{pfx}_pipe_coolant_cyan", "ship_hull_composite",
            tint=(0.20, 0.42, 0.50), uv_scale=1.20, metallic=0.38,
            rough_min=0.54, rough_max=0.70, specular=0.30,
            normal_strength=0.22, ao_strength=0.36, grain_strength=0.06, grime_amount=0.20,
        ),
        "va_pipe_fuel_cobalt": _make_va_ship_tex_material(
            f"{pfx}_pipe_fuel_cobalt", "ship_hull_composite",
            tint=(0.20, 0.30, 0.46), uv_scale=1.20, metallic=0.38,
            rough_min=0.54, rough_max=0.70, specular=0.30,
            normal_strength=0.22, ao_strength=0.36, grain_strength=0.06, grime_amount=0.20,
        ),
        "va_hose_rubber": pbr.get_layered_material(
            f"{pfx}_hose_rubber", "canvas_tarp",
            tint=(0.075, 0.080, 0.090), climate="none", climate_amount=0.0,
            wealth=0.78, wear=wear * 0.45, uv_scale=2.50, triplanar=True,
            rough_bias=0.34, metallic_override=0.0, bump_strength=0.46,
        ),
        "va_alcantara_dark": _make_va_ship_tex_material(
            f"{pfx}_alcantara_dark", "ship_fabric",
            tint=(0.14, 0.155, 0.18), uv_scale=1.75, metallic=0.0,
            rough_min=0.76, rough_max=0.90, specular=0.18,
            normal_strength=0.74, ao_strength=0.44, grain_strength=0.14, grime_amount=0.18,
        ),
        "va_alcantara_stitch": _make_va_ship_tex_material(
            f"{pfx}_alcantara_stitch", "ship_fabric",
            tint=(0.24, 0.28, 0.34), uv_scale=1.65, metallic=0.0,
            rough_min=0.74, rough_max=0.88, specular=0.18,
            normal_strength=0.70, ao_strength=0.42, grain_strength=0.12, grime_amount=0.18,
        ),
        "va_hazard_gold": _make_va_ship_tex_material(
            f"{pfx}_hazard_gold", "ship_hull_composite",
            tint=(0.56, 0.47, 0.24), uv_scale=1.00, metallic=0.10,
            rough_min=0.62, rough_max=0.78, specular=0.24,
            normal_strength=0.26, ao_strength=0.38, grain_strength=0.09, grime_amount=0.26,
        ),
        # --- Dichroic Gold-Tinted Stealth Canopy, Smoked Trench & Sapphire EO/IR Optics ---
        "va_canopy_gold_glass": _make_va_glass(
            f"{pfx}_canopy_gold_glass",
            transp_col=(0.88, 0.84, 0.74),
            glossy_col=(0.86, 0.72, 0.40),
            fresnel_blend=0.16, roughness=0.04,
        ),
        "va_glass_smoked": _make_va_glass(
            f"{pfx}_glass_smoked",
            transp_col=(0.48, 0.56, 0.64),
            glossy_col=(0.68, 0.76, 0.84),
            fresnel_blend=0.20, roughness=0.06,
        ),
        "va_glass_sapphire": _make_va_glass(
            f"{pfx}_glass_sapphire",
            transp_col=(0.76, 0.90, 0.88),
            glossy_col=(0.36, 0.78, 0.74),
            fresnel_blend=0.20, roughness=0.03,
        ),
        # --- Grounded Aerospace Emissives (Restrained, Crisp, ZERO Neon Arcade!) ---
        "va_emi_ice_cyan": pbr.get_emissive_material(f"{pfx}_emi_ice_cyan", (0.20, 0.74, 0.92), strength=4.2),
        "va_emi_cobalt": pbr.get_emissive_material(f"{pfx}_emi_cobalt", (0.14, 0.46, 0.96), strength=6.8),
        "va_emi_gold": pbr.get_emissive_material(f"{pfx}_emi_gold", (0.88, 0.64, 0.24), strength=4.0),
        "va_emi_hud_green": pbr.get_emissive_material(f"{pfx}_emi_hud_green", (0.18, 0.92, 0.52), strength=5.6),
        "va_emi_red": pbr.get_emissive_material(f"{pfx}_emi_red", (0.90, 0.16, 0.10), strength=6.2),
        "va_emi_white": pbr.get_emissive_material(f"{pfx}_emi_white", (0.88, 0.93, 0.98), strength=5.2),
        "va_emi_thermal_amber": pbr.get_emissive_material(f"{pfx}_emi_thermal_amber", (0.86, 0.36, 0.08), strength=4.0),
        # --- Custom 2K UV-mapped Fighter Screens & Matte Low-Vis Military Stencils ---
        "va_ui_mfd": _make_va_atlas_material(
            f"{pfx}_ui_mfd", mfd_path, emission_strength=3.8, roughness=0.14, base_mult=0.20, specular=0.38,
        ),
        "va_decal_stencil": _make_va_atlas_material(
            f"{pfx}_decal_stencil", stencil_path, emission_strength=0.0, roughness=0.68, base_mult=0.92, specular=0.22,
        ),
    }
    return mats


# ---------------------------------------------------------------------------
# VardaKitBuilder — Subclasses ShipKitBuilder cleanly (ZERO edits to ship_geom.py!)
# ---------------------------------------------------------------------------
class VardaKitBuilder(ShipKitBuilder):
    """Varda Aerospace hard-surface stealth CAD builder inheriting ShipKitBuilder's proven Nanite core."""

    def __init__(self, name: str):
        super().__init__(name, slots=VA_SLOTS)

    def _tag(self, faces, mat: str) -> None:
        mapped = _TY_TO_VA_MAP.get(mat, mat)
        idx = self.slot_idx[mapped]
        for f in faces:
            f.material_index = idx

    def mfd_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        tile: str = "fighter_hud",
        facing: str = "-Y",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
        roll_y: float = 0.0,
    ) -> None:
        self._atlas_quad(center, width, height, "va_ui_mfd", get_va_mfd_uv(tile), facing, tilt_x, yaw_z, roll_y)

    def stencil_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        region: str = "varda_badge",
        facing: str = "-Y",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
        roll_y: float = 0.0,
    ) -> None:
        self._atlas_quad(center, width, height, "va_decal_stencil", get_va_stencil_uv(region), facing, tilt_x, yaw_z, roll_y)

    # --- Varda-Specific Stealth Aerospace Primitives ---

    def sawtooth_edge(
        self,
        center: tuple[float, float, float],
        length: float,
        tooth_w: float = 0.14,
        tooth_d: float = 0.065,
        thick: float = 0.024,
        mat: str = "va_hull_titanium_silver",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Radar-deflecting stealth sawtooth panel seam strip (extends along local X, teeth point +Y)."""
        n = max(2, int(round(length / tooth_w)))
        step = length / n
        self.push_tr(center, rot)
        for i in range(n):
            x0 = -length * 0.5 + i * step
            xm = x0 + step * 0.5
            x1 = x0 + step
            pts = [(x0, 0.0), (x1, 0.0), (xm, tooth_d)]
            self.extrude_poly(pts, thick, axis="Z", center=(0.0, 0.0, 0.0), mat=mat, bucket="fine")
        self.pop_xform()

    def aircraft_tire(
        self,
        center: tuple[float, float, float],
        outer_r: float = 0.21,
        width: float = 0.135,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Low-pressure fighter landing gear wheel: rubber tire torus, tread bands, forged titanium hub & brake caliper."""
        self.push_tr(center, rot)
        minor_r = width * 0.48
        major_r = max(0.04, outer_r - minor_r)
        self.torus((0.0, 0.0, 0.0), major_r, minor_r, "va_hose_rubber", major_segs=36, minor_segs=18)
        self.cylinder((0.0, 0.0, 0.0), major_r + minor_r * 0.65, width * 0.58, "va_hose_rubber", segs=32, bucket="smooth")
        for gz in (-width * 0.18, 0.0, +width * 0.18):
            self.ring((0.0, 0.0, gz), outer_r + 0.002, outer_r - 0.008, 0.012, "va_armor_ram_dark", segs=32, bucket="fine")
        hub_r = major_r * 0.88
        self.cylinder((0.0, 0.0, 0.0), hub_r, width * 0.74, "va_hull_titanium_silver", segs=24, bucket="mech")
        self.ring((0.0, 0.0, width * 0.36), hub_r * 0.96, hub_r * 0.66, 0.022, "va_titanium_bare", segs=24, bucket="fine")
        self.ring((0.0, 0.0, -width * 0.36), hub_r * 0.96, hub_r * 0.66, 0.022, "va_titanium_bare", segs=24, bucket="fine")
        for i in range(6):
            a = 2.0 * math.pi * i / 6
            self.fastener_bolt((math.cos(a) * hub_r * 0.56, math.sin(a) * hub_r * 0.56, width * 0.38),
                               radius=0.009, height=0.010, mat="va_titanium_bare")
        self.cylinder((0.0, 0.0, 0.0), hub_r * 0.34, width * 0.96, "va_hull_obsidian_slate", segs=18, bucket="mech")
        self.ring((0.0, 0.0, -width * 0.42), hub_r * 0.92, hub_r * 0.42, 0.018, "va_titanium_heatblued", segs=24, bucket="fine")
        self.chamfer_box((hub_r * 0.62, 0.0, -width * 0.44), (hub_r * 0.52, hub_r * 0.64, 0.044),
                         cut=0.012, mat="va_gold_busbar", bucket="fine")
        self.pop_xform()

    def stealth_missile(
        self,
        center: tuple[float, float, float],
        length: float = 1.92,
        radius: float = 0.068,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Varda AIM-90 low-vis matte stealth air-to-space missile (+X nose seeker to -X rocket nozzle)."""
        self.push_tr(center, rot)
        hl = length * 0.5
        self.cylinder((-0.08, 0.0, 0.0), radius, length * 0.80, "va_hull_obsidian_slate", segs=22,
                      bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        nose_prof = [
            (0.002, 0.28), (radius * 0.38, 0.24), (radius * 0.72, 0.16),
            (radius * 0.94, 0.06), (radius, 0.0),
        ]
        self.lathe(nose_prof, center=(hl - 0.28, 0.0, 0.0), segs=22, mat="va_hull_stealth_carbon",
                   bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0), closed=False)
        self.sphere((hl - 0.04, 0.0, 0.0), (0.055, radius * 0.54, radius * 0.54), "va_glass_sapphire", u_segs=18, v_segs=12)
        self.sphere((hl - 0.06, 0.0, 0.0), (0.025, radius * 0.30, radius * 0.30), "va_emi_ice_cyan", u_segs=12, v_segs=8, bucket="raw")
        # Authentic muted military live-ordnance identification bands (weathered ochre warhead + oxide-red motor band)
        self.ring((hl - 0.38, 0.0, 0.0), radius * 1.03, radius * 0.96, 0.055, "va_accent_gold", segs=22,
                  bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        self.ring((hl - 0.58, 0.0, 0.0), radius * 1.03, radius * 0.96, 0.042, "va_accent_crimson", segs=22,
                  bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        self.ring((0.0, 0.0, 0.0), radius * 1.05, radius * 0.96, 0.048, "va_titanium_bare", segs=22,
                  bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        for i in range(4):
            ang = math.pi * 0.25 + i * math.pi * 0.5
            self.push_tr((0.0, 0.0, 0.0), (ang, 0.0, 0.0))
            f_fin = [(+0.32, radius * 0.9), (+0.12, radius * 2.15), (-0.12, radius * 2.15), (-0.18, radius * 0.9)]
            self.extrude_poly(f_fin, 0.012, axis="Y", center=(0.0, 0.0, 0.0), mat="va_hull_titanium_silver", bucket="fine")
            r_fin = [(-hl + 0.42, radius * 0.9), (-hl + 0.14, radius * 2.55), (-hl + 0.04, radius * 2.55), (-hl + 0.04, radius * 0.9)]
            self.extrude_poly(r_fin, 0.014, axis="Y", center=(0.0, 0.0, 0.0), mat="va_hull_stealth_carbon", bucket="fine")
            self.pop_xform()
        self.ring((-hl + 0.02, 0.0, 0.0), radius * 0.88, radius * 0.56, 0.10, "va_titanium_heatblued",
                  segs=20, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        self.cylinder((-hl + 0.05, 0.0, 0.0), radius * 0.52, 0.03, "va_armor_ram_dark",
                      segs=18, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
        self.pop_xform()
