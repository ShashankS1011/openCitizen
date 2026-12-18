"""Aurelian Works & Concord Naval Yards — Film-Grade Weathered Matte-Satin Aerospace PBR Library.

Engineered to photorealistic cinema standards (*Andor* x *The Expanse* x *Star Citizen* Crusader/Aegis/MISC):
  - ZERO shiny clearcoated plastic! `Coat Weight = 0.0` on ALL painted/composite hulls & interiors.
  - Authentic weathered matte-satin roughness (`0.58-0.78` on matte chalk-bone ceramic & battleship
    slate-grey armor; `0.46-0.62` on weathered naval steel & dull oxidized aged bronze; `0.54-0.72`
    on interior bulkheads) with `Specular IOR Level = 0.25-0.38`.
  - Multi-scale roughness breakup (0.18-0.30 variation), subtle micro-bump oil-canning, panel-to-panel
    tonal variation, crevice Ambient Occlusion grime, and soot/heat patina near drives & turrets!
  - ZERO bright toy-ish orange! Restrained military/industrial palette:
      * Weathered Warm Chalk-Bone Ceramic (#B8B5AC)
      * Matte Battleship Slate-Grey (#444B54)
      * Dark Gunship Iron (#282D34)
      * Dull Oxidized Aged Bronze (#8C7450, low saturation, rough 0.50-0.62)
      * Muted Deep Naval Slate-Blue / Teal (#2B4B56)
      * Dusty Weathered Military Ochre-Sand (#8E7442) — subtle stenciling & restrained markings only!
  - Dedicated 2048x2048 Capital CIC/Bridge Screen Atlas (incl. 8:1 wide bridge status ribbon) &
    100% matte weathered 2048x2048 Naval Stencil Atlas (`emission_strength = 0.0`, `roughness = 0.74`).
  - Provides `AurelianBuilder(ShipKitBuilder)` mapping every slot cleanly to `aw_*` plus sculptural
    curved-arch & cantilevered form helpers.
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
from ship_kits.ship_geom import ShipKitBuilder  # noqa: E402
from ship_kits.ship_materials_lib import (  # noqa: E402
    TY_SHIP_TEX_DIR,
    _draw_circle,
    _draw_line,
    _draw_text,
    _fill_rect,
    _make_atlas_material,
    _save_png_u8,
    _stroke_rect,
)

AW_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "ship_kits", "aurelian_concord")
AW_TEX_DIR = os.path.join(AW_OUT_DIR, "textures")
AW_MFD_ATLAS_PATH = os.path.join(AW_TEX_DIR, "aw_mfd_screens_atlas.png")
AW_STENCIL_ATLAS_PATH = os.path.join(AW_TEX_DIR, "aw_naval_stencils_atlas.png")


# ---------------------------------------------------------------------------
# 39 Canonical Aurelian Works & Concord Naval Yards Material Slots
# ---------------------------------------------------------------------------
AW_SLOTS: list[str] = [
    # Primary Aurelian Works & Concord Naval Yards weathered matte-satin hull armor
    "aw_hull_pearl_titanium",     # Weathered warm chalk-bone ceramic (#B8B5AC)
    "aw_hull_naval_slate",        # Muted deep naval slate-blue (#2D3946)
    "aw_hull_battleship_grey",    # Matte battleship slate-grey (#444B54)
    "aw_hull_tactical_charcoal",  # Dark gunship iron (#282D34)
    "aw_armor_carbon",            # Matte soot-dark structural sub-hull iron-carbon
    # Restrained military/industrial accents (ZERO toy orange!)
    "aw_accent_champagne_bronze", # Dull oxidized aged bronze (#8C7450, rough 0.50-0.62)
    "aw_accent_deep_teal",        # Muted deep naval slate-teal (#2B4B56)
    "aw_accent_warning_ochre",    # Dusty weathered military ochre-sand (#8E7442)
    "aw_accent_crimson",          # Muted weathered industrial oxide-red (#6E2B26)
    # Weathered aerospace & naval metals
    "aw_titanium_bare",           # Brushed weathered naval steel / titanium
    "aw_titanium_heatblued",      # Soot-patinated heat-tempered exhaust alloy
    "aw_chrome_rod",              # Weathered hydraulic steel piston rod
    "aw_copper_coil",             # Oxidized wound industrial copper
    "aw_brass_fitting",           # Dull aged naval brass fitting
    # Interior architectural surfaces & worn naval decks
    "aw_int_pearl_panel",         # Matte warm chalk-bone interior composite cladding
    "aw_int_slate_frame",         # Matte deep naval slate architectural ribs
    "aw_int_charcoal_trim",       # Matte dark gunship-iron recessed framing
    "aw_deck_titanium_plate",     # Worn matte steel naval deck plating
    "aw_deck_grate",              # Matte dark gunmetal open bar grating
    "aw_table_composite",         # Honed matte basalt-slate executive composite
    # Physicalized conduits & weathered luxury-naval soft surfaces
    "aw_pipe_power_amber",        # Muted weathered industrial ochre-copper power conduit
    "aw_pipe_coolant_cyan",       # Muted deep cryo slate-teal coolant conduit
    "aw_pipe_fuel_red",           # Muted industrial oxide-red fuel conduit
    "aw_hose_rubber",             # Matte weathered braided black hose
    "aw_leather_navy",            # Matte-satin worn charcoal-navy quilted leather
    "aw_fabric_bedding",          # Matte woven warm linen-bone officer bedding
    # Glass & optics
    "aw_bridge_glass_smoked",     # Smoked armored naval bridge glass
    "aw_glass_clear",             # Crystal pressure-containment glass
    # Motivated practical emissives (restrained, realistic film exposure — zero neon!)
    "aw_emi_warm_cove",           # Soft warm tungsten architectural indirect cove
    "aw_emi_reactor_gold",        # Deep amber-gold fusion plasma core
    "aw_emi_cyan_holo",           # Crisp tactical hologram / shield cyan
    "aw_emi_ion_cobalt",          # Deep capital ion thruster cobalt plasma
    "aw_emi_jump_violet",         # Gravimetric jump core cyan-indigo
    "aw_emi_amber_warn",          # Muted warm amber flight-deck / indicator lamp
    "aw_emi_emerald",             # Subdued nominal status green
    "aw_emi_crimson",             # Restrained alert / beacon red
    "aw_emi_radiator_cherry",     # Deep cherry-red thermal radiator glow
    # Custom 2K UV-mapped screens & 100% matte weathered naval stencils
    "aw_ui_mfd",
    "aw_decal_stencil",
]
AW_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(AW_SLOTS)}


# Seamless automatic mapping for internal `ty_*` keys used inside ShipKitBuilder helpers
TY_TO_AW_MAP: dict[str, str] = {
    "ty_hull_ceramic_white":   "aw_hull_pearl_titanium",
    "ty_hull_gunmetal":        "aw_hull_naval_slate",
    "ty_hull_slate":           "aw_hull_battleship_grey",
    "ty_hull_accent_amber":    "aw_accent_warning_ochre",
    "ty_hull_accent_crimson":  "aw_accent_crimson",
    "ty_armor_carbon":         "aw_armor_carbon",
    "ty_titanium_bare":        "aw_titanium_bare",
    "ty_titanium_heatblued":   "aw_titanium_heatblued",
    "ty_chrome_rod":           "aw_chrome_rod",
    "ty_copper_coil":          "aw_copper_coil",
    "ty_brass_fitting":        "aw_accent_champagne_bronze",
    "ty_int_wall_light":       "aw_int_pearl_panel",
    "ty_int_wall_mid":         "aw_hull_battleship_grey",
    "ty_int_frame_dark":       "aw_int_charcoal_trim",
    "ty_floor_deck_tile":      "aw_deck_titanium_plate",
    "ty_floor_grate":          "aw_deck_grate",
    "ty_pipe_power_amber":     "aw_pipe_power_amber",
    "ty_pipe_coolant_cyan":    "aw_pipe_coolant_cyan",
    "ty_pipe_fuel_red":        "aw_pipe_fuel_red",
    "ty_hose_rubber":          "aw_hose_rubber",
    "ty_fabric_seat":          "aw_leather_navy",
    "ty_fabric_bunk":          "aw_fabric_bedding",
    "ty_hazard_yellow":        "aw_accent_warning_ochre",
    "ty_canopy_glass":         "aw_bridge_glass_smoked",
    "ty_glass_clear":          "aw_glass_clear",
    "ty_emi_cyan":             "aw_emi_cyan_holo",
    "ty_emi_amber":            "aw_emi_amber_warn",
    "ty_emi_warm":             "aw_emi_warm_cove",
    "ty_emi_red":              "aw_emi_crimson",
    "ty_emi_green":            "aw_emi_emerald",
    "ty_emi_ion_blue":         "aw_emi_ion_cobalt",
    "ty_emi_radiator_cherry":  "aw_emi_radiator_cherry",
    "ty_ui_mfd":               "aw_ui_mfd",
    "ty_decal_stencil":        "aw_decal_stencil",
}


# ---------------------------------------------------------------------------
# UV Region Maps for Custom 2048x2048 Atlases
# ---------------------------------------------------------------------------
_AW_MFD_PX_RECTS: dict[str, tuple[int, int, int, int]] = {
    "helm_nav":             (10,   10,  502,  502),
    "shield_matrix":        (522,  10, 1014,  502),
    "fleet_tactical":       (1034, 10, 1526,  502),
    "power_grid":           (1546, 10, 2038,  502),
    "reactor_cathedral":    (10,   522,  502, 1014),
    "engine_telemetry":     (522,  522, 1014, 1014),
    "cryo_thermal":         (1034, 522, 1526, 1014),
    "jump_gravimetric":     (1546, 522, 2038, 1014),
    "cic_weapons":          (10,   1034,  502, 1526),
    "cic_mainframe":        (522,  1034, 1014, 1526),
    "life_support":         (1034, 1034, 1526, 1526),
    "officers_console":     (1546, 1034, 2038, 1526),
    "bridge_status_ribbon": (12,   1548, 2036, 1780),
    "cic_alert_ribbon":     (12,   1804, 2036, 2036),
}

_AW_STENCIL_PX_RECTS: dict[str, tuple[int, int, int, int]] = {
    "aurelian_fleet":   (24,   20, 1008,  340),
    "concord_cvn":      (1040, 20, 2024,  340),
    "deck_01_cic":      (24,  372, 1008,  692),
    "reactor_access":   (1040,372, 2024,  692),
    "flight_deck":      (24,  724, 1008, 1044),
    "rescue_eject":     (1040,724, 2024, 1044),
    "no_step":          (24,  1076,1008, 1396),
    "high_voltage":     (1040,1076,2024, 1396),
    "danger_thermal":   (24,  1428,1008, 1748),
    "vls_silo":         (1040,1428,2024, 1748),
    "hazard_chevrons":  (0,   1784,2048, 2024),
}


def get_aw_mfd_uv(tile_key: str) -> tuple[float, float, float, float]:
    x0, y0, x1, y1 = _AW_MFD_PX_RECTS.get(tile_key, _AW_MFD_PX_RECTS["helm_nav"])
    s = 2048.0
    return (x0 / s, 1.0 - y1 / s, x1 / s, 1.0 - y0 / s)


def get_aw_stencil_uv(region_key: str) -> tuple[float, float, float, float]:
    x0, y0, x1, y1 = _AW_STENCIL_PX_RECTS.get(region_key, _AW_STENCIL_PX_RECTS["aurelian_fleet"])
    s = 2048.0
    return (x0 / s, 1.0 - y1 / s, x1 / s, 1.0 - y0 / s)


# ---------------------------------------------------------------------------
# 2K Custom Aurelian/Concord MFD & Weathered Military Naval Stencil Generator
# ---------------------------------------------------------------------------
def generate_aurelian_concord_atlases(force: bool = True) -> tuple[str, str]:
    """Generates crisp 2048x2048 Capital CIC Screen Atlas & weathered matte Naval Stencil Atlas."""
    os.makedirs(AW_TEX_DIR, exist_ok=True)
    if not force and os.path.exists(AW_MFD_ATLAS_PATH) and os.path.exists(AW_STENCIL_ATLAS_PATH):
        return AW_MFD_ATLAS_PATH, AW_STENCIL_ATLAS_PATH

    # ------------------------------------------------------------------
    # 1. Capital CIC, Command Bridge & S3 Engineering 2K Screen Atlas
    #    (Restrained tactical slate-teal, pale gold, phosphor green — ZERO loud neon!)
    # ------------------------------------------------------------------
    mfd = np.zeros((2048, 2048, 3), dtype=np.uint8)
    mfd[:, :] = (6, 11, 16)

    GOLD   = (196, 164, 96)
    TEAL   = (58, 178, 190)
    CYAN   = (84, 198, 218)
    DIM_B  = (20, 44, 60)
    OCHRE  = (186, 134, 62)
    CRIM   = (198, 68, 56)
    GREEN  = (72, 198, 128)
    VIOLET = (128, 122, 212)
    WHITE  = (216, 222, 224)
    CARD   = (10, 19, 28)

    def _frame_tile(tx: int, ty: int, title: str, accent=TEAL) -> tuple[int, int]:
        ox, oy = tx * 512, ty * 512
        _fill_rect(mfd, ox + 6, oy + 6, ox + 506, oy + 506, (8, 15, 22))
        for g in range(32, 512, 32):
            _fill_rect(mfd, ox + g, oy + 58, ox + g + 1, oy + 498, (12, 24, 34))
            _fill_rect(mfd, ox + 12, oy + g, ox + 500, oy + g + 1, (12, 24, 34))
        _stroke_rect(mfd, ox + 10, oy + 10, ox + 502, oy + 502, accent, t=4)
        _fill_rect(mfd, ox + 14, oy + 14, ox + 498, oy + 56, (14, 26, 38))
        _fill_rect(mfd, ox + 14, oy + 54, ox + 498, oy + 58, accent)
        _draw_text(mfd, title, ox + 26, oy + 25, scale=3, col=WHITE)
        return ox, oy

    def _bar(ox: int, oy: int, x: int, y: int, w: int, h: int, frac: float, col, label: str = "") -> None:
        if label:
            _draw_text(mfd, label, ox + x, oy + y - 20, scale=2, col=GOLD)
        _fill_rect(mfd, ox + x, oy + y, ox + x + w, oy + y + h, (13, 25, 36))
        _stroke_rect(mfd, ox + x, oy + y, ox + x + w, oy + y + h, DIM_B, t=2)
        fw = int((w - 6) * max(0.0, min(1.0, frac)))
        if fw > 0:
            _fill_rect(mfd, ox + x + 3, oy + y + 3, ox + x + 3 + fw, oy + y + h - 3, col)

    # (0,0) helm_nav
    ox, oy = _frame_tile(0, 0, "HELM // NAV PLOT", GOLD)
    cx, cy = ox + 256, oy + 282
    _draw_circle(mfd, cx, cy, 136, DIM_B, thick=2)
    _draw_circle(mfd, cx, cy, 88, TEAL, thick=2)
    _draw_circle(mfd, cx, cy, 20, GOLD, thick=3)
    _draw_line(mfd, cx - 156, cy, cx - 32, cy, CYAN, thick=3)
    _draw_line(mfd, cx + 32, cy, cx + 156, cy, CYAN, thick=3)
    for dy in (-92, -46, 46, 92):
        _draw_line(mfd, cx - 76, cy + dy, cx - 28, cy + dy, GREEN if dy < 0 else OCHRE, thick=2)
        _draw_line(mfd, cx + 28, cy + dy, cx + 76, cy + dy, GREEN if dy < 0 else OCHRE, thick=2)
    _draw_text(mfd, "HDG 284.5", ox + 30, oy + 82, scale=2, col=GOLD)
    _draw_text(mfd, "VEL 142M/S", ox + 332, oy + 82, scale=2, col=CYAN)
    _draw_text(mfd, "ORBITAL CRUISE // COUPLED", ox + 66, oy + 462, scale=2, col=GREEN)

    # (1,0) shield_matrix
    ox, oy = _frame_tile(1, 0, "SHIELD MATRIX", TEAL)
    cx, cy = ox + 172, oy + 282
    _draw_circle(mfd, cx, cy, 132, CYAN, thick=4)
    _draw_circle(mfd, cx, cy, 114, DIM_B, thick=2)
    wedge = [(cx, cy - 96), (cx + 46, cy - 34), (cx + 68, cy + 56), (cx + 38, cy + 84),
             (cx - 38, cy + 84), (cx - 68, cy + 56), (cx - 46, cy - 34)]
    for i in range(len(wedge)):
        p0, p1 = wedge[i], wedge[(i + 1) % len(wedge)]
        _draw_line(mfd, p0[0], p0[1], p1[0], p1[1], GOLD, thick=3)
    _draw_line(mfd, cx, cy - 96, cx, cy + 84, TEAL, thick=2)
    _bar(ox, oy, 330, 124, 154, 24, 0.98, CYAN, "BOW SHD 98%")
    _bar(ox, oy, 330, 196, 154, 24, 0.94, CYAN, "PORT/STBD 94%")
    _bar(ox, oy, 330, 268, 154, 24, 0.96, CYAN, "AFT SHD 96%")
    _bar(ox, oy, 330, 340, 154, 24, 1.00, GREEN, "ARMOR 100%")
    _bar(ox, oy, 330, 412, 154, 24, 0.82, GOLD, "EMITTERS 3/3")

    # (2,0) fleet_tactical
    ox, oy = _frame_tile(2, 0, "CIC FLEET RADAR", TEAL)
    cx, cy = ox + 256, oy + 280
    for rad in (46, 94, 142, 184):
        _draw_circle(mfd, cx, cy, rad, DIM_B, thick=2)
    _draw_line(mfd, cx - 188, cy, cx + 188, cy, DIM_B, thick=1)
    _draw_line(mfd, cx, cy - 188, cx, cy + 188, DIM_B, thick=1)
    _draw_line(mfd, cx, cy, cx + 136, cy - 120, TEAL, thick=3)
    for bx, by, bc in ((cx, cy - 28, GOLD), (cx - 54, cy + 32, CYAN), (cx + 54, cy + 32, CYAN),
                       (cx + 106, cy - 78, CRIM), (cx - 108, cy - 64, OCHRE)):
        _fill_rect(mfd, bx - 7, by - 7, bx + 7, by + 7, bc)
        _stroke_rect(mfd, bx - 14, by - 14, bx + 14, by + 14, bc, t=2)
    _draw_text(mfd, "BG-04 // 3 FRIENDLY // 2 TRACK", ox + 40, oy + 466, scale=2, col=GOLD)

    # (3,0) power_grid
    ox, oy = _frame_tile(3, 0, "POWER BUS S3", GOLD)
    _bar(ox, oy, 38, 122, 436, 30, 0.96, GOLD,  "REACTOR CORE // 240.0 MW")
    _bar(ox, oy, 38, 200, 436, 28, 0.88, CYAN,  "PROPULSION ION BLOCKS 88%")
    _bar(ox, oy, 38, 274, 436, 28, 0.92, TEAL,  "TOROIDAL SHIELD ARRAY 92%")
    _bar(ox, oy, 38, 348, 436, 28, 0.78, OCHRE, "S5 TURRET CAPACITORS 78%")
    _bar(ox, oy, 38, 422, 436, 28, 0.99, GREEN, "CIC + LIFE SUPPORT 99%")

    # (0,1) reactor_cathedral
    ox, oy = _frame_tile(0, 1, "S3 FUSION CORE", GOLD)
    cx, cy = ox + 256, oy + 234
    for rad, c in ((116, OCHRE), (86, GOLD), (56, WHITE), (28, TEAL)):
        _draw_circle(mfd, cx, cy, rad, c, thick=4)
    _bar(ox, oy, 40, 392, 432, 24, 0.96, GOLD, "PLASMA CONTAINMENT 96%")
    _bar(ox, oy, 40, 448, 432, 24, 0.38, GREEN, "CORE TEMP 440K // NOMINAL")

    # (1,1) engine_telemetry
    ox, oy = _frame_tile(1, 1, "ION DRIVE CTRL", CYAN)
    _bar(ox, oy, 34, 118, 202, 28, 0.91, CYAN, "PORT HEX DRIVE 91%")
    _bar(ox, oy, 276, 118, 202, 28, 0.91, CYAN, "STBD HEX DRIVE 91%")
    _bar(ox, oy, 34, 198, 444, 28, 0.84, GOLD, "THRUST VECTOR PETALS 84%")
    _stroke_rect(mfd, ox + 34, oy + 254, ox + 478, oy + 392, DIM_B, t=2)
    for i in range(436):
        yw = int(oy + 324 + math.sin(i * 0.048) * 44 * math.cos(i * 0.015))
        _fill_rect(mfd, ox + 38 + i, yw - 2, ox + 41 + i, yw + 2, CYAN)
    _draw_text(mfd, "SCRAM GUARD: ARMED // OK", ox + 66, oy + 436, scale=2, col=GREEN)

    # (2,1) cryo_thermal
    ox, oy = _frame_tile(2, 1, "CRYO CHILLER S3", TEAL)
    for i in range(8):
        bx = ox + 42 + i * 54
        bh = int(115 + 98 * (0.45 + 0.55 * math.sin(i * 0.85 + 0.3)))
        _fill_rect(mfd, bx, oy + 324 - bh, bx + 36, oy + 324, CYAN if i < 6 else GOLD)
    _bar(ox, oy, 42, 376, 428, 24, 0.97, TEAL, "CRYO FLOW 97% // 68 KELVIN")
    _draw_text(mfd, "RADIATOR TRENCH: NOMINAL", ox + 50, oy + 444, scale=2, col=GREEN)

    # (3,1) jump_gravimetric
    ox, oy = _frame_tile(3, 1, "JUMP SPOOL S3", VIOLET)
    cx, cy = ox + 256, oy + 240
    for rad, c in ((38, WHITE), (74, CYAN), (112, VIOLET), (146, GOLD)):
        _draw_circle(mfd, cx, cy, rad, c, thick=3)
    _bar(ox, oy, 42, 428, 428, 28, 1.00, VIOLET, "GRAVIMETRIC LOCK // 100%")

    # (0,2) cic_weapons
    ox, oy = _frame_tile(0, 2, "GUNNERY // S5", CRIM)
    cx, cy = ox + 178, oy + 266
    _draw_circle(mfd, cx, cy, 112, CRIM, thick=3)
    _draw_circle(mfd, cx, cy, 52, GOLD, thick=2)
    _draw_line(mfd, cx - 134, cy, cx + 134, cy, CRIM, thick=2)
    _draw_line(mfd, cx, cy - 134, cx, cy + 134, CRIM, thick=2)
    _bar(ox, oy, 326, 134, 156, 24, 1.00, GOLD, "S5 RAIL 100%")
    _bar(ox, oy, 326, 212, 156, 24, 0.92, CYAN, "CIWS AUTO")
    _bar(ox, oy, 326, 290, 156, 24, 0.75, OCHRE, "VLS 6/8 RDY")
    _bar(ox, oy, 42, 428, 428, 26, 0.88, GOLD, "FIRE SOLUTION // LOCKED")

    # (1,2) cic_mainframe
    ox, oy = _frame_tile(1, 2, "CIC MAINFRAME", TEAL)
    for idx in range(8):
        ry = oy + 80 + idx * 48
        cb = GREEN if idx != 5 else GOLD
        _fill_rect(mfd, ox + 34, ry, ox + 478, ry + 34, CARD)
        _stroke_rect(mfd, ox + 34, ry, ox + 478, ry + 34, cb, t=2)
        _draw_text(mfd, f"OPT-BLADE {idx + 1:02d} // SYNC OK", ox + 50, ry + 10, scale=2, col=cb)

    # (2,2) life_support
    ox, oy = _frame_tile(2, 2, "ATMO + H2O S3", GREEN)
    _bar(ox, oy, 42, 128, 428, 34, 0.99, GREEN, "O2 PARTIAL 21.0 KPA")
    _bar(ox, oy, 42, 218, 428, 34, 0.97, TEAL,  "WATER RECLAMATION 97%")
    _bar(ox, oy, 42, 308, 428, 34, 0.12, GREEN, "CO2 SCRUBBER LOAD 12%")
    _draw_text(mfd, "ALL 4 DECKS PRESSURIZED", ox + 52, oy + 412, scale=2, col=GREEN)

    # (3,2) officers_console
    ox, oy = _frame_tile(3, 2, "AURELIAN DECK", GOLD)
    _draw_text(mfd, "SHIP TIME 18:40 UTC", ox + 44, oy + 114, scale=3, col=WHITE)
    _draw_text(mfd, "DECK 01 // READY RM", ox + 44, oy + 184, scale=3, col=GOLD)
    _bar(ox, oy, 44, 282, 424, 28, 0.84, GOLD, "AMBIENT LIGHTING 84%")
    _bar(ox, oy, 44, 366, 424, 28, 0.96, GREEN, "CLIMATE 21.2 C // OK")

    # Row 3A: Wide 8:1 Overhead Bridge Status Ribbon
    rx0, ry0, rx1, ry1 = _AW_MFD_PX_RECTS["bridge_status_ribbon"]
    _fill_rect(mfd, rx0, ry0, rx1, ry1, (8, 16, 24))
    _stroke_rect(mfd, rx0 + 4, ry0 + 4, rx1 - 4, ry1 - 4, GOLD, t=6)
    _fill_rect(mfd, rx0 + 18, ry0 + 18, rx0 + 104, ry1 - 18, GREEN)
    _fill_rect(mfd, rx1 - 104, ry0 + 18, rx1 - 18, ry1 - 18, GREEN)
    _draw_text(mfd, "CONDITION GREEN // FLEET LINK ACTIVE", rx0 + 148, ry0 + 56, scale=8, col=GREEN)
    _fill_rect(mfd, rx0 + 148, ry0 + 128, rx1 - 148, ry0 + 136, GOLD)
    _draw_text(mfd, "CIC COMMAND NET 100%  |  REACTOR 240MW  |  ALL SHIELDS NOMINAL", rx0 + 178, ry0 + 156, scale=4, col=WHITE)

    # Row 3B: Wide 8:1 Engineering / CIC Alert Strip
    ax0, ay0, ax1, ay1 = _AW_MFD_PX_RECTS["cic_alert_ribbon"]
    _fill_rect(mfd, ax0, ay0, ax1, ay1, (9, 16, 24))
    _stroke_rect(mfd, ax0 + 4, ay0 + 4, ax1 - 4, ay1 - 4, TEAL, t=6)
    _fill_rect(mfd, ax0 + 18, ay0 + 18, ax0 + 92, ay1 - 18, GOLD)
    _fill_rect(mfd, ax1 - 92, ay0 + 18, ax1 - 18, ay1 - 18, TEAL)
    _draw_text(mfd, "AURELIAN WORKS // CONCORD FLEET CIC", ax0 + 148, ay0 + 56, scale=8, col=GOLD)
    _fill_rect(mfd, ax0 + 148, ay0 + 128, ax1 - 148, ay0 + 136, TEAL)
    _draw_text(mfd, "DECK 01 BRIDGE  |  DECK 02 ENGINEERING  |  FLIGHT DECK STANDBY", ax0 + 184, ay0 + 156, scale=4, col=CYAN)

    _save_png_u8(AW_MFD_ATLAS_PATH, mfd)

    # ------------------------------------------------------------------
    # 2. Restrained, Weathered Matte Military/Naval Stencils Atlas
    #    (ZERO bright toy orange! Muted chalk-bone, dusty bronze-sand, gunship iron!)
    # ------------------------------------------------------------------
    st = np.zeros((2048, 2048, 3), dtype=np.uint8)
    st[:, :] = (46, 51, 58)

    CHALK   = (184, 180, 170)
    SLATE   = (44, 52, 62)
    IRON    = (34, 38, 44)
    AGED_BZ = (146, 122, 82)
    KHAKI   = (156, 134, 86)
    ST_TEAL = (48, 92, 102)
    OXIDE   = (138, 62, 54)
    MUTED_W = (176, 178, 174)

    def _stencil_plate(key: str, bg, border, accent, headline: str, sub: str, sub_col=MUTED_W, stripe_col=None) -> None:
        x0, y0, x1, y1 = _AW_STENCIL_PX_RECTS[key]
        _fill_rect(st, x0, y0, x1, y1, bg)
        _stroke_rect(st, x0 + 6, y0 + 6, x1 - 6, y1 - 6, border, t=6)
        if stripe_col is not None:
            _fill_rect(st, x0 + 18, y0 + 18, x0 + 62, y1 - 18, stripe_col)
            tx = x0 + 88
        else:
            tx = x0 + 42
        _draw_text(st, headline, tx, y0 + 64, scale=8, col=accent)
        _fill_rect(st, tx, y0 + 154, x1 - 42, y0 + 162, border)
        _draw_text(st, sub, tx, y0 + 194, scale=5, col=sub_col)

    _stencil_plate("aurelian_fleet", SLATE, AGED_BZ, CHALK,
                   "AURELIAN WORKS", "FLEET CORVETTE DIVISION", sub_col=AGED_BZ, stripe_col=AGED_BZ)
    _stencil_plate("concord_cvn", IRON, KHAKI, CHALK,
                   "CONCORD NAVAL", "CAPITAL YARDS // CVN", sub_col=KHAKI, stripe_col=KHAKI)
    _stencil_plate("deck_01_cic", SLATE, AGED_BZ, CHALK,
                   "DECK 01 // CIC", "COMMAND BRIDGE ACCESS", sub_col=AGED_BZ, stripe_col=ST_TEAL)
    _stencil_plate("reactor_access", IRON, KHAKI, CHALK,
                   "REACTOR ACCESS", "S3 FUSION CATHEDRAL", sub_col=KHAKI, stripe_col=KHAKI)
    _stencil_plate("flight_deck", IRON, KHAKI, CHALK,
                   "FLIGHT DECK", "HANGAR APPROACH CLEAR", sub_col=KHAKI, stripe_col=KHAKI)
    _stencil_plate("rescue_eject", KHAKI, IRON, IRON,
                   "RESCUE // EJECT", "LIFEBOAT LAUNCH HATCH", sub_col=IRON, stripe_col=OXIDE)
    _stencil_plate("no_step", CHALK, SLATE, IRON,
                   "CONCORD // NO STEP", "COMPOSITE BELT ARMOR", sub_col=SLATE, stripe_col=AGED_BZ)
    _stencil_plate("high_voltage", IRON, KHAKI, CHALK,
                   "HIGH VOLTAGE", "CAPITAL RELAY TRUNK S3", sub_col=KHAKI, stripe_col=KHAKI)
    _stencil_plate("danger_thermal", IRON, OXIDE, CHALK,
                   "DANGER THERMAL", "RADIATOR EXHAUST TRENCH", sub_col=KHAKI, stripe_col=OXIDE)
    _stencil_plate("vls_silo", SLATE, KHAKI, CHALK,
                   "VLS TORPEDO BAY", "ORDNANCE LAUNCH CELLS", sub_col=KHAKI, stripe_col=OXIDE)

    # Restrained weathered military dark-iron & dusty khaki-sand diagonal warning chevrons (ZERO neon orange!)
    hx0, hy0, hx1, hy1 = _AW_STENCIL_PX_RECTS["hazard_chevrons"]
    yy, xx = np.mgrid[hy0:hy1, hx0:hx1]
    band = ((xx + yy) // 68) % 2
    st[hy0:hy1, hx0:hx1] = np.where(
        band[:, :, None] == 0,
        np.array([144, 122, 74], dtype=np.uint8),
        np.array([34, 38, 44], dtype=np.uint8),
    )

    # Subtle micro-weathering / paint abrasion speckle across entire stencil atlas for authentic film patina!
    rng = np.random.default_rng(42)
    speck = rng.normal(0.0, 5.5, size=st.shape)
    st_f = np.clip(st.astype(np.float32) + speck, 0, 255).astype(np.uint8)
    _save_png_u8(AW_STENCIL_ATLAS_PATH, st_f)
    return AW_MFD_ATLAS_PATH, AW_STENCIL_ATLAS_PATH


# ---------------------------------------------------------------------------
# Film-Grade Weathered Matte-Satin Aerospace PBR Shader Builder (ZERO Plastic!)
# ---------------------------------------------------------------------------
def _load_shiptex(fpath: str, cs: str) -> bpy.types.Image:
    key = f"aw_shiptex_{os.path.basename(fpath)}"
    im = bpy.data.images.get(key)
    if im is None:
        im = bpy.data.images.load(fpath, check_existing=True)
        im.name = key
    try:
        im.colorspace_settings.name = cs
    except Exception:
        pass
    return im


def _make_weathered_aerospace_material(
    mat_name: str,
    stem: str = "ship_hull_composite",
    tint: tuple[float, float, float] = (0.72, 0.70, 0.66),
    uv_scale: float = 0.62,
    metallic: float = 0.14,
    rough_min: float = 0.56,
    rough_max: float = 0.78,
    spec_ior: float = 0.30,
    normal_strength: float = 0.42,
    oil_can_strength: float = 0.06,
    ao_grime: float = 0.44,
    tonal_var: float = 0.09,
    soot_patina: float = 0.12,
) -> bpy.types.Material:
    """Photorealistic weathered matte-satin aerospace shader:
      - Coat Weight = 0.0 (ZERO shiny clearcoat plastic!)
      - Specular IOR Level = 0.25-0.38 on painted/composite plates
      - Multi-scale roughness breakup (0.18-0.30 span across panel + grime + scuff noise)
      - Subtle micro-bump oil-canning combined with scanned 2K panel normal map
      - Panel-to-panel tonal variation + crevice Ambient Occlusion grime & soot patina!
    """
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    col_path = os.path.join(TY_SHIP_TEX_DIR, f"{stem}_col.png")
    nor_path = os.path.join(TY_SHIP_TEX_DIR, f"{stem}_nor.png")
    orm_path = os.path.join(TY_SHIP_TEX_DIR, f"{stem}_orm.png")

    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.diffuse_color = (*tint, 1.0)
    mat.metallic = metallic
    mat.roughness = (rough_min + rough_max) * 0.5
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1280, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (940, 0)
    bsdf.inputs["Metallic"].default_value = metallic
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = spec_ior
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0  # STRICT ZERO PLASTIC CLEARCOAT!

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1180, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-960, 120)
    mp.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    # Multi-scale object-space weathering noises (broad grime + panel-to-panel tonal breakup + oil-canning)
    noise_macro = nt.nodes.new("ShaderNodeTexNoise")
    noise_macro.location = (-860, -240)
    noise_macro.inputs["Scale"].default_value = 1.65
    noise_macro.inputs["Detail"].default_value = 6.0
    noise_macro.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], noise_macro.inputs["Vector"])

    noise_fine = nt.nodes.new("ShaderNodeTexNoise")
    noise_fine.location = (-860, -480)
    noise_fine.inputs["Scale"].default_value = 9.5
    noise_fine.inputs["Detail"].default_value = 7.0
    noise_fine.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], noise_fine.inputs["Vector"])

    # Voronoï panel-to-panel subtle tonal variation (makes adjacent armor tiles read distinct & real!)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-860, 440)
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 1.45
    vor.inputs["Randomness"].default_value = 0.08  # Geometric panel cells
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    vor_rng = nt.nodes.new("ShaderNodeMapRange")
    vor_rng.location = (-600, 440)
    vor_rng.inputs["From Min"].default_value = 0.0
    vor_rng.inputs["From Max"].default_value = 1.0
    vor_rng.inputs["To Min"].default_value = 1.0 - tonal_var
    vor_rng.inputs["To Max"].default_value = 1.0 + tonal_var * 0.75
    nt.links.new(vor.outputs["Color"], vor_rng.inputs["Value"])

    # 1. ALBEDO: Scanned 2K composite map * Tint * Panel Tonal Variation * Soot Patina * Crevice AO Grime!
    if os.path.exists(col_path):
        tex_col = nt.nodes.new("ShaderNodeTexImage")
        tex_col.location = (-660, 220)
        tex_col.image = _load_shiptex(col_path, "sRGB")
        nt.links.new(mp.outputs["Vector"], tex_col.inputs["Vector"])

        bc = nt.nodes.new("ShaderNodeBrightContrast")
        bc.location = (-380, 220)
        bc.inputs["Bright"].default_value = 0.14
        bc.inputs["Contrast"].default_value = 0.08
        nt.links.new(tex_col.outputs["Color"], bc.inputs["Color"])
        col_src = bc.outputs["Color"]
    else:
        rgb_n = nt.nodes.new("ShaderNodeRGB")
        rgb_n.location = (-380, 220)
        rgb_n.outputs[0].default_value = (0.85, 0.85, 0.85, 1.0)
        col_src = rgb_n.outputs[0]

    mix_tint = nt.nodes.new("ShaderNodeMix")
    mix_tint.data_type = "RGBA"
    mix_tint.blend_type = "MULTIPLY"
    mix_tint.clamp_result = True
    mix_tint.location = (-160, 260)
    mix_tint.inputs[0].default_value = 1.0
    mix_tint.inputs[7].default_value = (*tint, 1.0)
    nt.links.new(col_src, mix_tint.inputs[6])

    # Apply subtle panel-to-panel tonal shift
    mix_panel = nt.nodes.new("ShaderNodeMix")
    mix_panel.data_type = "RGBA"
    mix_panel.blend_type = "MULTIPLY"
    mix_panel.clamp_result = True
    mix_panel.location = (60, 300)
    mix_panel.inputs[0].default_value = 1.0
    nt.links.new(mix_tint.outputs[2], mix_panel.inputs[6])
    nt.links.new(vor_rng.outputs["Result"], mix_panel.inputs[7])

    # Subtle weathered soot/streak patina darkening
    mix_soot = nt.nodes.new("ShaderNodeMix")
    mix_soot.data_type = "RGBA"
    mix_soot.blend_type = "MULTIPLY"
    mix_soot.clamp_result = True
    mix_soot.location = (280, 280)
    mix_soot.inputs[0].default_value = soot_patina
    nt.links.new(mix_panel.outputs[2], mix_soot.inputs[6])
    nt.links.new(noise_macro.outputs["Fac"], mix_soot.inputs[7])

    # Crevice Ambient Occlusion grime (darkens recessed seams, ribs & mechanical corners!)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.location = (280, 480)
    ao.inputs["Distance"].default_value = 0.42

    ao_pow = nt.nodes.new("ShaderNodeMath")
    ao_pow.operation = "POWER"
    ao_pow.location = (470, 480)
    ao_pow.inputs[1].default_value = 1.6
    nt.links.new(ao.outputs["AO"], ao_pow.inputs[0])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.clamp_result = True
    mix_ao.location = (620, 280)
    mix_ao.inputs[0].default_value = ao_grime
    nt.links.new(mix_soot.outputs[2], mix_ao.inputs[6])
    nt.links.new(ao_pow.outputs[0], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    # 2. MULTI-SCALE ROUGHNESS BREAKUP (0.18-0.30 authentic matte-satin weathering + dirty crevices!)
    mix_noise_r = nt.nodes.new("ShaderNodeMix")
    mix_noise_r.data_type = "FLOAT"
    mix_noise_r.location = (-460, -280)
    mix_noise_r.inputs[0].default_value = 0.42
    nt.links.new(noise_macro.outputs["Fac"], mix_noise_r.inputs[2])
    nt.links.new(noise_fine.outputs["Fac"], mix_noise_r.inputs[3])

    if os.path.exists(orm_path):
        tex_orm = nt.nodes.new("ShaderNodeTexImage")
        tex_orm.location = (-660, -20)
        tex_orm.image = _load_shiptex(orm_path, "Non-Color")
        nt.links.new(mp.outputs["Vector"], tex_orm.inputs["Vector"])
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.location = (-420, -20)
        nt.links.new(tex_orm.outputs["Color"], sep.inputs["Color"])

        mix_orm_r = nt.nodes.new("ShaderNodeMix")
        mix_orm_r.data_type = "FLOAT"
        mix_orm_r.location = (-180, -80)
        mix_orm_r.inputs[0].default_value = 0.55  # Rich blend of scanned ORM roughness + multi-scale weathering!
        nt.links.new(sep.outputs["Green"], mix_orm_r.inputs[2])
        nt.links.new(mix_noise_r.outputs[0], mix_orm_r.inputs[3])
        r_fac = mix_orm_r.outputs[0]
    else:
        r_fac = mix_noise_r.outputs[0]

    # Map cleanly into weathered matte-satin bounds [rough_min, rough_max], plus rougher grime inside AO crevices!
    r_rng = nt.nodes.new("ShaderNodeMapRange")
    r_rng.clamp = True
    r_rng.location = (180, -80)
    r_rng.inputs["From Min"].default_value = 0.18
    r_rng.inputs["From Max"].default_value = 0.82
    r_rng.inputs["To Min"].default_value = rough_min
    r_rng.inputs["To Max"].default_value = rough_max
    nt.links.new(r_fac, r_rng.inputs["Value"])

    # Push crevice AO areas rougher (+0.12 grime roughness in deep corners)
    inv_ao = nt.nodes.new("ShaderNodeMath")
    inv_ao.operation = "SUBTRACT"
    inv_ao.location = (400, -220)
    inv_ao.inputs[0].default_value = 1.0
    nt.links.new(ao_pow.outputs[0], inv_ao.inputs[1])

    ao_r_mul = nt.nodes.new("ShaderNodeMath")
    ao_r_mul.operation = "MULTIPLY"
    ao_r_mul.location = (560, -220)
    ao_r_mul.inputs[1].default_value = 0.14
    nt.links.new(inv_ao.outputs[0], ao_r_mul.inputs[0])

    r_final = nt.nodes.new("ShaderNodeMath")
    r_final.operation = "ADD"
    r_final.use_clamp = True
    r_final.location = (730, -80)
    nt.links.new(r_rng.outputs["Result"], r_final.inputs[0])
    nt.links.new(ao_r_mul.outputs[0], r_final.inputs[1])
    nt.links.new(r_final.outputs[0], bsdf.inputs["Roughness"])

    # 3. CRISP PANEL NORMAL MAP + SUBTLE MICRO-BUMP OIL-CANNING!
    base_normal_out = None
    if os.path.exists(nor_path) and normal_strength > 0.01:
        tex_nor = nt.nodes.new("ShaderNodeTexImage")
        tex_nor.location = (-540, -560)
        tex_nor.image = _load_shiptex(nor_path, "Non-Color")
        nt.links.new(mp.outputs["Vector"], tex_nor.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (140, -560)
        nmap.space = "TANGENT"
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(tex_nor.outputs["Color"], nmap.inputs["Color"])
        base_normal_out = nmap.outputs["Normal"]

    if oil_can_strength > 0.005:
        oil_noise = nt.nodes.new("ShaderNodeTexNoise")
        oil_noise.location = (-220, -760)
        oil_noise.inputs["Scale"].default_value = 1.15
        oil_noise.inputs["Detail"].default_value = 2.0
        oil_noise.inputs["Roughness"].default_value = 0.35
        nt.links.new(tc.outputs["Object"], oil_noise.inputs["Vector"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (560, -560)
        bump.inputs["Strength"].default_value = oil_can_strength
        bump.inputs["Distance"].default_value = 0.008
        nt.links.new(oil_noise.outputs["Fac"], bump.inputs["Height"])
        if base_normal_out is not None:
            nt.links.new(base_normal_out, bump.inputs["Normal"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    elif base_normal_out is not None:
        nt.links.new(base_normal_out, bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_weathered_metal_material(
    mat_name: str,
    tint: tuple[float, float, float],
    rough_min: float = 0.45,
    rough_max: float = 0.64,
    metallic: float = 0.90,
    uv_scale: float = 1.25,
    bump_strength: float = 0.12,
    ao_grime: float = 0.42,
) -> bpy.types.Material:
    """Weathered dull-brushed naval steel, aged oxidized bronze, tarnished copper or hydraulic rod (ZERO mirror toy metal!)."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    return _make_weathered_aerospace_material(
        mat_name=mat_name,
        stem="ship_hull_composite",
        tint=tint,
        uv_scale=uv_scale,
        metallic=metallic,
        rough_min=rough_min,
        rough_max=rough_max,
        spec_ior=0.45,
        normal_strength=bump_strength,
        oil_can_strength=0.04,
        ao_grime=ao_grime,
        tonal_var=0.07,
        soot_patina=0.18,
    )


def _make_soot_heatblued_alloy(mat_name: str) -> bpy.types.Material:
    """Realistic soot-patinated heat-tempered exhaust titanium alloy (matte-satin heat patina, NOT toy rainbow chrome!)."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.diffuse_color = (0.20, 0.22, 0.28, 1.0)
    mat.metallic = 0.88
    mat.roughness = 0.48
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (740, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)
    bsdf.inputs["Metallic"].default_value = 0.88
    if bsdf.inputs.get("Coat Weight") is not None:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-560, 0)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-360, 140)
    lw.inputs["Blend"].default_value = 0.34

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-360, -100)
    noise.inputs["Scale"].default_value = 5.5
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mix_f = nt.nodes.new("ShaderNodeMix")
    mix_f.data_type = "FLOAT"
    mix_f.location = (-140, 60)
    mix_f.inputs[0].default_value = 0.48
    nt.links.new(lw.outputs["Facing"], mix_f.inputs[2])
    nt.links.new(noise.outputs["Fac"], mix_f.inputs[3])

    # Restrained soot-charcoal -> heat-blued gunmetal -> tarnished straw-bronze patina
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (60, 120)
    cr = ramp.color_ramp
    cr.elements[0].position = 0.15
    cr.elements[0].color = (0.09, 0.10, 0.13, 1.0)
    e1 = cr.elements.new(0.45)
    e1.color = (0.18, 0.20, 0.32, 1.0)
    e2 = cr.elements.new(0.72)
    e2.color = (0.28, 0.22, 0.26, 1.0)
    cr.elements[1].position = 0.90
    cr.elements[1].color = (0.40, 0.32, 0.22, 1.0)

    r_rng = nt.nodes.new("ShaderNodeMapRange")
    r_rng.location = (60, -140)
    r_rng.inputs["From Min"].default_value = 0.2
    r_rng.inputs["From Max"].default_value = 0.8
    r_rng.inputs["To Min"].default_value = 0.40
    r_rng.inputs["To Max"].default_value = 0.68
    nt.links.new(noise.outputs["Fac"], r_rng.inputs["Value"])

    nt.links.new(mix_f.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(r_rng.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_smoked_bridge_glass(mat_name: str) -> bpy.types.Material:
    """Armored naval smoked dichroic bridge glass (realistic subtle glass Fresnel, crystal clear view)."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.diffuse_color = (0.14, 0.18, 0.24, 0.28)
    mat.metallic = 0.08
    mat.roughness = 0.04
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (320, 0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-80, 200)
    lw.inputs["Blend"].default_value = 0.18

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (40, 40)
    transp.inputs["Color"].default_value = (0.76, 0.80, 0.84, 1.0)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.location = (40, -140)
    glossy.inputs["Color"].default_value = (0.74, 0.72, 0.64, 1.0)
    glossy.inputs["Roughness"].default_value = 0.05

    nt.links.new(lw.outputs["Fresnel"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# Build Complete 39-Slot Film-Grade Weathered Matte-Satin Material Library
# ---------------------------------------------------------------------------
def build_aurelian_concord_materials(
    livery: str = "standard",
    wear: float = 0.18,
) -> dict[str, bpy.types.Material]:
    """Builds and caches all 39 photorealistic weathered Aurelian/Concord materials."""
    mfd_path, stencil_path = generate_aurelian_concord_atlases(force=True)
    pfx = f"AW3_{livery}_{int(round(wear * 100))}"

    mats: dict[str, bpy.types.Material] = {
        # --- Primary Weathered Matte-Satin Naval Hull Armor (ZERO plastic clearcoat!) ---
        # Weathered Warm Chalk-Bone Ceramic (#B8B5AC -> matte 0.62-0.78)
        "aw_hull_pearl_titanium": _make_weathered_aerospace_material(
            f"{pfx}_hull_pearl_titanium", "ship_hull_composite",
            tint=(0.73, 0.71, 0.66), uv_scale=0.56, metallic=0.06,
            rough_min=0.60, rough_max=0.78, spec_ior=0.28, normal_strength=0.40,
            oil_can_strength=0.065, ao_grime=0.44, tonal_var=0.09, soot_patina=0.14,
        ),
        # Muted Deep Naval Slate-Blue (#2D3946 -> matte-satin 0.56-0.74)
        "aw_hull_naval_slate": _make_weathered_aerospace_material(
            f"{pfx}_hull_naval_slate", "ship_hull_composite",
            tint=(0.17, 0.21, 0.26), uv_scale=0.66, metallic=0.26,
            rough_min=0.56, rough_max=0.74, spec_ior=0.32, normal_strength=0.48,
            oil_can_strength=0.070, ao_grime=0.48, tonal_var=0.10, soot_patina=0.18,
        ),
        # Matte Battleship Titanium-Grey (#444B54 -> matte 0.58-0.78)
        "aw_hull_battleship_grey": _make_weathered_aerospace_material(
            f"{pfx}_hull_battleship_grey", "ship_hull_composite",
            tint=(0.30, 0.34, 0.39), uv_scale=0.62, metallic=0.32,
            rough_min=0.58, rough_max=0.78, spec_ior=0.32, normal_strength=0.52,
            oil_can_strength=0.075, ao_grime=0.48, tonal_var=0.10, soot_patina=0.18,
        ),
        # Dark Gunship Iron (#282D34 -> weathered 0.50-0.68)
        "aw_hull_tactical_charcoal": _make_weathered_aerospace_material(
            f"{pfx}_hull_tactical_charcoal", "ship_hull_composite",
            tint=(0.13, 0.15, 0.18), uv_scale=0.74, metallic=0.42,
            rough_min=0.50, rough_max=0.68, spec_ior=0.34, normal_strength=0.48,
            oil_can_strength=0.060, ao_grime=0.52, tonal_var=0.08, soot_patina=0.22,
        ),
        # Deep structural soot-dark iron-carbon sub-hull
        "aw_armor_carbon": _make_weathered_aerospace_material(
            f"{pfx}_armor_carbon", "ship_hull_composite",
            tint=(0.08, 0.09, 0.105), uv_scale=1.05, metallic=0.24,
            rough_min=0.66, rough_max=0.84, spec_ior=0.24, normal_strength=0.42,
            oil_can_strength=0.04, ao_grime=0.52, tonal_var=0.06, soot_patina=0.20,
        ),
        # --- Restrained Military/Industrial Accents (ZERO bright toy orange!) ---
        # Dull Oxidized Aged Bronze (low saturation, Roughness 0.50-0.62!)
        "aw_accent_champagne_bronze": _make_weathered_metal_material(
            f"{pfx}_accent_champagne_bronze", tint=(0.56, 0.45, 0.29),
            rough_min=0.48, rough_max=0.64, metallic=0.84, uv_scale=1.25, bump_strength=0.16, ao_grime=0.46,
        ),
        # Muted Deep Naval Slate-Teal (#2B4B56)
        "aw_accent_deep_teal": _make_weathered_aerospace_material(
            f"{pfx}_accent_deep_teal", "ship_hull_composite",
            tint=(0.14, 0.29, 0.34), uv_scale=0.76, metallic=0.14,
            rough_min=0.58, rough_max=0.74, spec_ior=0.28, normal_strength=0.32,
            oil_can_strength=0.04, ao_grime=0.42, tonal_var=0.08, soot_patina=0.14,
        ),
        # Dusty Weathered Military Ochre-Sand (subdued military marking — NEVER bright orange!)
        "aw_accent_warning_ochre": _make_weathered_aerospace_material(
            f"{pfx}_accent_warning_ochre", "ship_hull_composite",
            tint=(0.56, 0.45, 0.23), uv_scale=0.88, metallic=0.08,
            rough_min=0.62, rough_max=0.78, spec_ior=0.26, normal_strength=0.34,
            oil_can_strength=0.04, ao_grime=0.46, tonal_var=0.09, soot_patina=0.18,
        ),
        # Muted Industrial Oxide-Red (emergency valves / SCRAM only)
        "aw_accent_crimson": _make_weathered_aerospace_material(
            f"{pfx}_accent_crimson", "ship_hull_composite",
            tint=(0.48, 0.14, 0.12), uv_scale=0.86, metallic=0.10,
            rough_min=0.58, rough_max=0.74, spec_ior=0.28, normal_strength=0.32,
            oil_can_strength=0.03, ao_grime=0.44, tonal_var=0.07, soot_patina=0.16,
        ),
        # --- Weathered Naval & Aerospace Metals (Roughness 0.45-0.62!) ---
        "aw_titanium_bare": _make_weathered_metal_material(
            f"{pfx}_titanium_bare", tint=(0.56, 0.59, 0.63),
            rough_min=0.44, rough_max=0.62, metallic=0.86, uv_scale=1.30, bump_strength=0.16, ao_grime=0.44,
        ),
        "aw_titanium_heatblued": _make_soot_heatblued_alloy(f"{pfx}_titanium_heatblued"),
        "aw_chrome_rod": _make_weathered_metal_material(
            f"{pfx}_chrome_rod", tint=(0.74, 0.77, 0.80),
            rough_min=0.24, rough_max=0.38, metallic=0.94, uv_scale=1.40, bump_strength=0.06, ao_grime=0.30,
        ),
        "aw_copper_coil": _make_weathered_metal_material(
            f"{pfx}_copper_coil", tint=(0.64, 0.36, 0.19),
            rough_min=0.44, rough_max=0.62, metallic=0.88, uv_scale=1.35, bump_strength=0.18, ao_grime=0.46,
        ),
        "aw_brass_fitting": _make_weathered_metal_material(
            f"{pfx}_brass_fitting", tint=(0.62, 0.49, 0.27),
            rough_min=0.46, rough_max=0.62, metallic=0.86, uv_scale=1.30, bump_strength=0.15, ao_grime=0.44,
        ),
        # --- Interior Architectural Bulkheads & Worn Naval Decks (Roughness 0.54-0.74!) ---
        "aw_int_pearl_panel": _make_weathered_aerospace_material(
            f"{pfx}_int_pearl_panel", "ship_hull_composite",
            tint=(0.74, 0.72, 0.67), uv_scale=0.52, metallic=0.05,
            rough_min=0.56, rough_max=0.72, spec_ior=0.28, normal_strength=0.32,
            oil_can_strength=0.045, ao_grime=0.38, tonal_var=0.07, soot_patina=0.10,
        ),
        "aw_int_slate_frame": _make_weathered_aerospace_material(
            f"{pfx}_int_slate_frame", "ship_hull_composite",
            tint=(0.18, 0.22, 0.27), uv_scale=0.68, metallic=0.28,
            rough_min=0.54, rough_max=0.70, spec_ior=0.32, normal_strength=0.44,
            oil_can_strength=0.05, ao_grime=0.46, tonal_var=0.08, soot_patina=0.14,
        ),
        "aw_int_charcoal_trim": _make_weathered_aerospace_material(
            f"{pfx}_int_charcoal_trim", "ship_hull_composite",
            tint=(0.12, 0.14, 0.17), uv_scale=0.78, metallic=0.38,
            rough_min=0.52, rough_max=0.68, spec_ior=0.32, normal_strength=0.44,
            oil_can_strength=0.04, ao_grime=0.48, tonal_var=0.07, soot_patina=0.16,
        ),
        "aw_deck_titanium_plate": _make_weathered_aerospace_material(
            f"{pfx}_deck_titanium_plate", "ship_hull_composite",
            tint=(0.24, 0.27, 0.31), uv_scale=0.72, metallic=0.36,
            rough_min=0.62, rough_max=0.80, spec_ior=0.30, normal_strength=0.56,
            oil_can_strength=0.06, ao_grime=0.50, tonal_var=0.09, soot_patina=0.20,
        ),
        "aw_deck_grate": pbr.get_layered_material(
            f"{pfx}_deck_grate", "rusty_grate",
            tint=(0.38, 0.42, 0.47), climate="none", climate_amount=0.0,
            wealth=0.82, wear=0.14, uv_scale=1.20, triplanar=True,
            rough_bias=0.18, metallic_override=0.72, bump_strength=0.78,
        ),
        "aw_table_composite": _make_weathered_aerospace_material(
            f"{pfx}_table_composite", "ship_hull_composite",
            tint=(0.15, 0.17, 0.20), uv_scale=0.92, metallic=0.12,
            rough_min=0.46, rough_max=0.60, spec_ior=0.34, normal_strength=0.20,
            oil_can_strength=0.02, ao_grime=0.34, tonal_var=0.05, soot_patina=0.08,
        ),
        # --- Physicalized Conduits & Matte-Worn Luxury-Naval Soft Materials ---
        # Muted weathered industrial ochre-copper power conduit (NOT bright orange!)
        "aw_pipe_power_amber": _make_weathered_aerospace_material(
            f"{pfx}_pipe_power_amber", "ship_hull_composite",
            tint=(0.56, 0.38, 0.18), uv_scale=1.15, metallic=0.32,
            rough_min=0.48, rough_max=0.66, spec_ior=0.32, normal_strength=0.24,
            oil_can_strength=0.03, ao_grime=0.42, tonal_var=0.06, soot_patina=0.16,
        ),
        "aw_pipe_coolant_cyan": _make_weathered_aerospace_material(
            f"{pfx}_pipe_coolant_cyan", "ship_hull_composite",
            tint=(0.14, 0.42, 0.50), uv_scale=1.15, metallic=0.30,
            rough_min=0.48, rough_max=0.66, spec_ior=0.32, normal_strength=0.24,
            oil_can_strength=0.03, ao_grime=0.42, tonal_var=0.06, soot_patina=0.16,
        ),
        "aw_pipe_fuel_red": _make_weathered_aerospace_material(
            f"{pfx}_pipe_fuel_red", "ship_hull_composite",
            tint=(0.50, 0.16, 0.14), uv_scale=1.15, metallic=0.28,
            rough_min=0.50, rough_max=0.68, spec_ior=0.30, normal_strength=0.24,
            oil_can_strength=0.03, ao_grime=0.44, tonal_var=0.06, soot_patina=0.18,
        ),
        "aw_hose_rubber": pbr.get_layered_material(
            f"{pfx}_hose_rubber", "canvas_tarp",
            tint=(0.08, 0.085, 0.095), climate="none", climate_amount=0.0,
            wealth=0.80, wear=0.18, uv_scale=2.40, triplanar=True,
            rough_bias=0.34, metallic_override=0.0, bump_strength=0.42,
        ),
        "aw_leather_navy": _make_weathered_aerospace_material(
            f"{pfx}_leather_navy", "ship_fabric",
            tint=(0.12, 0.16, 0.22), uv_scale=1.55, metallic=0.0,
            rough_min=0.58, rough_max=0.76, spec_ior=0.24, normal_strength=0.68,
            oil_can_strength=0.02, ao_grime=0.40, tonal_var=0.05, soot_patina=0.08,
        ),
        "aw_fabric_bedding": _make_weathered_aerospace_material(
            f"{pfx}_fabric_bedding", "ship_fabric",
            tint=(0.66, 0.64, 0.60), uv_scale=1.35, metallic=0.0,
            rough_min=0.74, rough_max=0.88, spec_ior=0.18, normal_strength=0.62,
            oil_can_strength=0.02, ao_grime=0.34, tonal_var=0.04, soot_patina=0.06,
        ),
        # --- Glass & Optics ---
        "aw_bridge_glass_smoked": _make_smoked_bridge_glass(f"{pfx}_bridge_glass_smoked"),
        "aw_glass_clear": pbr.get_glass_material(
            f"{pfx}_glass_clear", tint=(0.80, 0.88, 0.92), roughness=0.035, ior=1.48,
        ),
        # --- Restrained Film-Motivated Emissives (ZERO blown-out neon strips!) ---
        "aw_emi_warm_cove":       pbr.get_emissive_material(f"{pfx}_emi_warm_cove",       (1.00, 0.86, 0.68), strength=3.8),
        "aw_emi_reactor_gold":    pbr.get_emissive_material(f"{pfx}_emi_reactor_gold",    (1.00, 0.62, 0.20), strength=7.5),
        "aw_emi_cyan_holo":       pbr.get_emissive_material(f"{pfx}_emi_cyan_holo",       (0.14, 0.78, 0.92), strength=4.6),
        "aw_emi_ion_cobalt":      pbr.get_emissive_material(f"{pfx}_emi_ion_cobalt",      (0.12, 0.54, 1.00), strength=7.8),
        "aw_emi_jump_violet":     pbr.get_emissive_material(f"{pfx}_emi_jump_violet",     (0.36, 0.48, 0.96), strength=6.8),
        "aw_emi_amber_warn":      pbr.get_emissive_material(f"{pfx}_emi_amber_warn",      (0.92, 0.60, 0.18), strength=3.4),
        "aw_emi_emerald":         pbr.get_emissive_material(f"{pfx}_emi_emerald",         (0.16, 0.84, 0.46), strength=4.2),
        "aw_emi_crimson":         pbr.get_emissive_material(f"{pfx}_emi_crimson",         (0.92, 0.16, 0.12), strength=5.8),
        "aw_emi_radiator_cherry": pbr.get_emissive_material(f"{pfx}_emi_radiator_cherry", (0.94, 0.24, 0.06), strength=5.4),
        # --- Custom 2K UV-mapped Naval Screens & 100% Matte Weathered Stencils ---
        "aw_ui_mfd": _make_atlas_material(
            f"{pfx}_ui_mfd", mfd_path, emission_strength=3.6, roughness=0.14, base_mult=0.20,
        ),
        "aw_decal_stencil": _make_atlas_material(
            f"{pfx}_decal_stencil", stencil_path, emission_strength=0.0, roughness=0.74, base_mult=0.86,
        ),
    }
    return mats


# ---------------------------------------------------------------------------
# AurelianBuilder: Clean Subclass of ShipKitBuilder with Sculptural Curve Helpers
# ---------------------------------------------------------------------------
class AurelianBuilder(ShipKitBuilder):
    """Hard-surface aerospace CAD builder for Aurelian Works & Concord Naval Yards."""

    def __init__(self, name: str, slots: list[str] | None = None):
        super().__init__(name, slots=list(slots) if slots is not None else list(AW_SLOTS))

    def _tag(self, faces, mat: str) -> None:
        mapped = TY_TO_AW_MAP.get(mat, mat)
        super()._tag(faces, mapped)

    def mfd_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        tile: str = "helm_nav",
        facing: str = "-Y",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
        roll_y: float = 0.0,
    ) -> None:
        self._atlas_quad(center, width, height, "aw_ui_mfd", get_aw_mfd_uv(tile), facing, tilt_x, yaw_z, roll_y)

    def stencil_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        region: str = "aurelian_fleet",
        facing: str = "-Y",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
        roll_y: float = 0.0,
    ) -> None:
        self._atlas_quad(center, width, height, "aw_decal_stencil", get_aw_stencil_uv(region), facing, tilt_x, yaw_z, roll_y)

    def curved_arch_shell(
        self,
        span_x: float,
        arch_pts_yz: list[tuple[float, float]],
        thick: float = 0.08,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "aw_hull_pearl_titanium",
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Sculptural curved architectural arch / overhanging aerospace cowling extruded along X!"""
        if len(arch_pts_yz) < 3:
            return
        # Offset closed ribbon polygon cleanly along outward curve normal
        outer = list(arch_pts_yz)
        inner: list[tuple[float, float]] = []
        n = len(outer)
        for i in range(n):
            p_prev = outer[max(0, i - 1)]
            p_next = outer[min(n - 1, i + 1)]
            ty, tz = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
            L = max(1e-5, math.hypot(ty, tz))
            # Inward offset normal
            ny, nz = tz / L, -ty / L
            inner.append((outer[i][0] + ny * thick, outer[i][1] + nz * thick))
        poly = outer + list(reversed(inner))
        self.extrude_poly(poly, span_x, axis="X", center=center, mat=mat, bucket=bucket, rot=rot)

    def holo_warship_mini(
        self,
        center: tuple[float, float, float],
        length: float = 0.22,
        mat: str = "aw_emi_cyan_holo",
        accent_mat: str = "aw_emi_reactor_gold",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Crisp miniature faceted holographic capital warship silhouette for CIC Fleet Holo Table."""
        self.push_tr(center, rot)
        s = length
        secs = [
            [(+s * 0.50, -s * 0.03, -s * 0.015), (+s * 0.50, +s * 0.03, -s * 0.015),
             (+s * 0.50, +s * 0.02, +s * 0.020), (+s * 0.50, -s * 0.02, +s * 0.020)],
            [(+s * 0.05, -s * 0.16, -s * 0.038), (+s * 0.05, +s * 0.16, -s * 0.038),
             (+s * 0.05, +s * 0.11, +s * 0.052), (+s * 0.05, -s * 0.11, +s * 0.052)],
            [(-s * 0.44, -s * 0.20, -s * 0.042), (-s * 0.44, +s * 0.20, -s * 0.042),
             (-s * 0.44, +s * 0.14, +s * 0.060), (-s * 0.44, -s * 0.14, +s * 0.060)],
        ]
        self.loft_sections(secs, mat=mat, bucket="raw")
        self.box((-s * 0.12, 0.0, s * 0.075), (s * 0.22, s * 0.10, s * 0.055), accent_mat, bucket="raw")
        self.box((-s * 0.46, 0.0, 0.0), (s * 0.04, s * 0.26, s * 0.055), accent_mat, bucket="raw")
        self.pop_xform()

    def bolted_flange_ring(
        self,
        center: tuple[float, float, float],
        r_out: float,
        r_in: float,
        thick: float = 0.06,
        n_bolts: int = 8,
        mat: str = "aw_hull_battleship_grey",
        bolt_mat: str = "aw_accent_champagne_bronze",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Machined circular naval collar flange studded with radial hex fasteners."""
        self.push_tr(center, rot)
        self.ring((0.0, 0.0, 0.0), r_out, r_in, thick, mat, segs=max(24, n_bolts * 2), bucket="mech")
        r_mid = (r_out + r_in) * 0.5
        for i in range(n_bolts):
            a = 2.0 * math.pi * i / n_bolts
            self.fastener_bolt(
                (math.cos(a) * r_mid, math.sin(a) * r_mid, thick * 0.52),
                radius=max(0.010, (r_out - r_in) * 0.18),
                height=max(0.010, thick * 0.22),
                mat=bolt_mat,
            )
        self.pop_xform()
