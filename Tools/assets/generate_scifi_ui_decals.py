#!/usr/bin/env python3
"""Generates SpaceGame's shared high-resolution (2048x2048 RGBA) Sci-Fi UI & Signage Atlases.

Pure Python (Pillow + NumPy — runs locally in ~2 seconds, zero Blender dependency).

Outputs under SourceAssets/pbr_library/decals/:
  1. ui_screens_atlas.png    (2048x2048 RGBA, 4x4 grid of 16 bespoke 512x512 aerospace displays)
  2. scifi_signage_atlas.png (2048x2048 RGBA, weathered holographic & stenciled architectural signage
                              + tileable directional chevron band & industrial hazard trim)

Usage:
  python3 Tools/assets/generate_scifi_ui_decals.py
  python3 Tools/assets/generate_scifi_ui_decals.py --out-dir SourceAssets/pbr_library/decals
"""

from __future__ import annotations

import argparse
import math
import time
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

PROJECT = Path(__file__).resolve().parents[2]
DEFAULT_OUT_DIR = PROJECT / "SourceAssets" / "pbr_library" / "decals"


# ---------------------------------------------------------------------------
# Atlas Metadata (consumed by UE5 tiered_materials.py & import_modular_kits.py)
# ---------------------------------------------------------------------------

UI_SCREEN_TILES: list[dict[str, Any]] = [
    {"index": 0,  "tile_x": 0, "tile_y": 0, "id": "orbital_star_chart",   "code": "NAV-01", "title": "ORBITAL STAR-CHART"},
    {"index": 1,  "tile_x": 1, "tile_y": 0, "id": "ship_hull_diag",       "code": "ENG-02", "title": "SHIP HULL DIAGNOSTICS"},
    {"index": 2,  "tile_x": 2, "tile_y": 0, "id": "flight_departures",    "code": "PRT-03", "title": "FLIGHT DEPARTURES"},
    {"index": 3,  "tile_x": 3, "tile_y": 0, "id": "geological_bore",      "code": "MIN-04", "title": "GEOLOGICAL BORE TELEMETRY"},
    {"index": 4,  "tile_x": 0, "tile_y": 1, "id": "hydroponic_lifesup",   "code": "BIO-05", "title": "HYDROPONIC LIFE-SUPPORT"},
    {"index": 5,  "tile_x": 1, "tile_y": 1, "id": "military_radar",       "code": "TAC-06", "title": "MILITARY RADAR // DEFCON"},
    {"index": 6,  "tile_x": 2, "tile_y": 1, "id": "reactor_core",         "code": "PWR-07", "title": "REACTOR CORE OUTPUT"},
    {"index": 7,  "tile_x": 3, "tile_y": 1, "id": "airlock_pressure",     "code": "LCK-08", "title": "AIRLOCK PRESSURE STATUS"},
    {"index": 8,  "tile_x": 0, "tile_y": 2, "id": "cargo_manifest",       "code": "LOG-09", "title": "CARGO MANIFEST & MASS"},
    {"index": 9,  "tile_x": 1, "tile_y": 2, "id": "weather_atmosphere",   "code": "MET-10", "title": "WEATHER & ATMOSPHERE"},
    {"index": 10, "tile_x": 2, "tile_y": 2, "id": "comms_waveform",       "code": "COM-11", "title": "COMMS WAVEFORM RELAY"},
    {"index": 11, "tile_x": 3, "tile_y": 2, "id": "security_camera",      "code": "SEC-12", "title": "SECURITY CAMERA FEED"},
    {"index": 12, "tile_x": 0, "tile_y": 3, "id": "power_grid",           "code": "GRD-13", "title": "SETTLEMENT POWER GRID"},
    {"index": 13, "tile_x": 1, "tile_y": 3, "id": "medbay_biometrics",    "code": "MED-14", "title": "MEDBAY BIOMETRICS"},
    {"index": 14, "tile_x": 2, "tile_y": 3, "id": "refinery_smelter",     "code": "REF-15", "title": "ORE REFINERY SMELTER"},
    {"index": 15, "tile_x": 3, "tile_y": 3, "id": "flight_hud_nav",       "code": "FLT-16", "title": "FLIGHT NAV // ATTITUDE"},
]

SIGNAGE_REGIONS: list[dict[str, Any]] = [
    {"id": "hangar_bay_01",       "label": "HANGAR BAY 01",         "px_rect": [24,   20,  1008,  388]},
    {"id": "airlock_pressurized", "label": "AIRLOCK // PRESSURIZED","px_rect": [1040, 20,  2024,  388]},
    {"id": "danger_high_voltage", "label": "DANGER HIGH VOLTAGE",   "px_rect": [24,   412, 1008,  780]},
    {"id": "mag_lock_deck",       "label": "MAG-LOCK DECK",         "px_rect": [1040, 412, 2024,  780]},
    {"id": "restricted_access",   "label": "RESTRICTED ACCESS",     "px_rect": [24,   804, 1008,  1172]},
    {"id": "sector_07_transit",   "label": "SECTOR 07 TRANSIT",     "px_rect": [1040, 804, 2024,  1172]},
    {"id": "hydro_dome_a",        "label": "HYDRO-DOME A",          "px_rect": [24,   1196, 1008, 1564]},
    {"id": "deep_core_bore",      "label": "DEEP-CORE BORE",        "px_rect": [1040, 1196, 2024, 1564]},
    {"id": "chevron_band",        "label": "DIRECTIONAL CHEVRONS",  "px_rect": [0,    1604, 2048, 1796]},
    {"id": "hazard_trim",         "label": "HAZARD TRIM",           "px_rect": [0,    1832, 2048, 2024]},
]


# ---------------------------------------------------------------------------
# Palette & Typography Helpers
# ---------------------------------------------------------------------------

BG_DEEP   = (6, 12, 18, 255)
BG_PANEL  = (10, 21, 32, 255)
BG_BOX    = (14, 29, 44, 255)
GRID_DIM  = (18, 38, 56, 255)
BORDER    = (36, 98, 132, 255)

CYAN      = (44, 218, 248, 255)
CYAN_DIM  = (26, 128, 156, 255)
AMBER     = (248, 168, 38, 255)
AMBER_DIM = (156, 102, 22, 255)
GREEN     = (56, 232, 128, 255)
GREEN_DIM = (26, 122, 68, 255)
RED       = (245, 68, 54, 255)
RED_DIM   = (145, 36, 30, 255)
WHITE     = (228, 240, 248, 255)
MUTED     = (124, 158, 182, 255)
PURPLE    = (176, 118, 252, 255)

_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}

FONT_CANDIDATES = {
    "din_cond": [
        "/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf",
        "/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/Library/Fonts/DejaVuSansMono-Bold.ttf",
    ],
    "din_bold": [
        "/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf",
        "/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf",
        "/System/Library/Fonts/HelveticaNeue.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ],
    "mono_bold": [
        "/Library/Fonts/DejaVuSansMono-Bold.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/SFNSMono.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    ],
    "mono": [
        "/System/Library/Fonts/SFNSMono.ttf",
        "/Library/Fonts/DejaVuSansMono.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    ],
}


def get_font(family: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    key = (family, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    for path in FONT_CANDIDATES.get(family, []):
        if Path(path).exists():
            try:
                f = ImageFont.truetype(path, size=size)
                _FONT_CACHE[key] = f
                return f
            except Exception:
                continue
    f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


def _fbm_2d(h: int, w: int, seed: int = 42, octaves: int = 4, base_grid: int = 10) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    for o in range(octaves):
        g = max(2, base_grid * (2 ** o))
        low = rng.random((g, g), dtype=np.float32)
        pil = Image.fromarray((low * 255.0).astype(np.uint8), mode="L").resize((w, h), Image.Resampling.BILINEAR)
        acc += (np.asarray(pil, dtype=np.float32) / 255.0) * amp
        norm += amp
        amp *= 0.5
    return acc / max(norm, 1e-6)


def _draw_centered(draw: ImageDraw.ImageDraw, cx: float, cy: float, text: str, font, fill):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text((cx - tw * 0.5 - bbox[0], cy - th * 0.5 - bbox[1]), text, font=font, fill=fill)


def _draw_segmented_bar(
    draw: ImageDraw.ImageDraw,
    x0: int, y0: int, x1: int, y1: int,
    frac: float,
    color,
    segments: int = 12,
    vertical: bool = False,
):
    draw.rectangle([x0, y0, x1, y1], fill=(10, 22, 34, 255), outline=BORDER, width=1)
    pad = 3
    filled = int(round(max(0.0, min(1.0, frac)) * segments))
    if vertical:
        total = max(1, (y1 - y0) - pad * 2)
        seg_h = total / segments
        for i in range(segments):
            sy1 = int(y1 - pad - i * seg_h)
            sy0 = int(y1 - pad - (i + 1) * seg_h) + 2
            c = color if i < filled else (18, 34, 48, 255)
            draw.rectangle([x0 + pad, sy0, x1 - pad, sy1], fill=c)
    else:
        total = max(1, (x1 - x0) - pad * 2)
        seg_w = total / segments
        for i in range(segments):
            sx0 = int(x0 + pad + i * seg_w)
            sx1 = int(x0 + pad + (i + 1) * seg_w) - 2
            c = color if i < filled else (18, 34, 48, 255)
            draw.rectangle([sx0, y0 + pad, sx1, y1 - pad], fill=c)


def _draw_panel_shell(
    draw: ImageDraw.ImageDraw,
    ox: int, oy: int,
    w: int, h: int,
    title: str,
    status: str = "NOM",
    accent=CYAN,
    status_col=GREEN,
):
    """Draws the crisp outer bezel, subtle grid, header bar, status pill, and corner ticks."""
    m = 8
    draw.rectangle([ox, oy, ox + w - 1, oy + h - 1], fill=BG_DEEP)
    draw.rectangle([ox + m, oy + m, ox + w - m, oy + h - m], fill=BG_PANEL, outline=accent, width=2)

    # Subtle 24px telemetry grid inside panel body
    for gx in range(ox + m + 24, ox + w - m, 24):
        draw.line([(gx, oy + m + 42), (gx, oy + h - m - 2)], fill=GRID_DIM, width=1)
    for gy in range(oy + m + 44, oy + h - m, 24):
        draw.line([(ox + m + 2, gy), (ox + w - m - 2, gy)], fill=GRID_DIM, width=1)

    # Header bar
    draw.rectangle([ox + m + 2, oy + m + 2, ox + w - m - 2, oy + m + 40], fill=(12, 26, 40, 255))
    draw.rectangle([ox + m + 6, oy + m + 8, ox + m + 14, oy + m + 34], fill=accent)
    draw.line([(ox + m, oy + m + 40), (ox + w - m, oy + m + 40)], fill=accent, width=2)
    draw.text((ox + m + 22, oy + m + 10), title, font=get_font("din_bold", 20), fill=accent)

    # Status pill
    pill_w = 78
    px0 = ox + w - m - pill_w - 8
    py0 = oy + m + 8
    px1 = ox + w - m - 8
    py1 = oy + m + 34
    draw.rectangle([px0, py0, px1, py1], fill=(8, 22, 28, 255), outline=status_col, width=2)
    _draw_centered(draw, (px0 + px1) * 0.5, (py0 + py1) * 0.5, status, get_font("mono_bold", 14), status_col)

    # Corner L-brackets
    cl = 14
    for sx, sy in [(ox + m, oy + m), (ox + w - m, oy + m), (ox + m, oy + h - m), (ox + w - m, oy + h - m)]:
        dx = cl if sx == ox + m else -cl
        dy = cl if sy == oy + m else -cl
        draw.line([(sx, sy), (sx + dx, sy)], fill=WHITE, width=2)
        draw.line([(sx, sy), (sx, sy + dy)], fill=WHITE, width=2)


# ---------------------------------------------------------------------------
# 16 Bespoke Sci-Fi Display Panels (4x4 grid of 512x512 -> 2048x2048)
# ---------------------------------------------------------------------------

def _panel_00_starchart(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: int):
    _draw_panel_shell(draw, ox, oy, s, s, "NAV-01 // ORBITAL STAR-CHART", "LIVE", CYAN, GREEN)
    cx, cy = ox + 218, oy + 250
    # Concentric elliptical orbits
    orbits = [(58, 36), (98, 62), (138, 88), (178, 114)]
    for rx, ry in orbits:
        draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=CYAN_DIM, width=2)
    # Crosshair axes
    draw.line([(cx - 190, cy), (cx + 190, cy)], fill=(24, 62, 84, 255), width=1)
    draw.line([(cx, cy - 135), (cx, cy + 135)], fill=(24, 62, 84, 255), width=1)
    # Central star
    draw.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=(255, 198, 72, 255), outline=WHITE, width=2)
    draw.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], outline=AMBER_DIM, width=1)
    # Planets along orbits
    planets = [
        (58, 36, 35,  "CINDER",   RED,   7),
        (98, 62, 148, "KHARIS",   AMBER, 9),
        (138, 88, 305, "ARDEN",   GREEN, 10),
        (178, 114, 212, "VESPER", CYAN,  9),
    ]
    pts = []
    f_sm = get_font("mono_bold", 12)
    for rx, ry, deg, name, col, r in planets:
        rad = math.radians(deg)
        px = cx + rx * math.cos(rad)
        py = cy + ry * math.sin(rad)
        pts.append((px, py))
        draw.ellipse([px - r, py - r, px + r, py + r], fill=col, outline=WHITE, width=1)
        draw.text((px + r + 4, py - 8), name, font=f_sm, fill=col)
    # Jump trajectory curve from Kharis to Vesper
    p1, p2 = pts[1], pts[3]
    for i in range(16):
        t0, t1 = i / 16.0, (i + 0.55) / 16.0
        x0 = p1[0] + (p2[0] - p1[0]) * t0
        y0 = p1[1] + (p2[1] - p1[1]) * t0 - math.sin(t0 * math.pi) * 34
        x1 = p1[0] + (p2[0] - p1[0]) * t1
        y1 = p1[1] + (p2[1] - p1[1]) * t1 - math.sin(t1 * math.pi) * 34
        draw.line([(x0, y0), (x1, y1)], fill=AMBER, width=2)
    # Right telemetry column & footer
    draw.rectangle([ox + 365, oy + 62, ox + s - 18, oy + 422], fill=BG_BOX, outline=BORDER, width=1)
    f_t = get_font("mono", 12)
    f_b = get_font("mono_bold", 13)
    rows = [
        ("SYSTEM", "SOL-V", CYAN),
        ("DEST", "VESPER", AMBER),
        ("DIST", "1.42 AU", WHITE),
        ("DELTA-V", "4.8 KM/S", GREEN),
        ("TRANSIT", "04H 18M", WHITE),
        ("GATES", "3 ONLINE", GREEN),
        ("BEACON", "LOCKED", CYAN),
    ]
    ry = oy + 76
    for k, v, col in rows:
        draw.text((ox + 374, ry), k, font=f_t, fill=MUTED)
        draw.text((ox + 374, ry + 15), v, font=f_b, fill=col)
        ry += 46
    draw.rectangle([ox + 18, oy + 434, ox + s - 18, oy + s - 18], fill=BG_BOX, outline=CYAN_DIM, width=1)
    draw.text((ox + 28, oy + 448), "VECTOR LOCK: KHARIS -> VESPER  //  JUMP DRIVE 100%", font=f_b, fill=CYAN)


def _panel_01_hull_diag(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: int):
    _draw_panel_shell(draw, ox, oy, s, s, "ENG-02 // SHIP HULL DIAGNOSTICS", "96%", CYAN, GREEN)
    cx, cy = ox + 158, oy + 266
    # Shield ovals
    draw.ellipse([cx - 114, cy - 160, cx + 114, cy + 160], outline=CYAN_DIM, width=2)
    draw.arc([cx - 122, cy - 168, cx + 122, cy + 168], 210, 330, fill=CYAN, width=4)
    draw.arc([cx - 122, cy - 168, cx + 122, cy + 168], 30, 150, fill=GREEN, width=4)
    # Spacecraft silhouette (Wyvern/Vanguard aerospace wedge + nacelles)
    hull = [
        (cx, cy - 132), (cx + 26, cy - 72), (cx + 38, cy - 16),
        (cx + 92, cy + 48), (cx + 88, cy + 92), (cx + 42, cy + 78),
        (cx + 34, cy + 114), (cx - 34, cy + 114), (cx - 42, cy + 78),
        (cx - 88, cy + 92), (cx - 92, cy + 48), (cx - 38, cy - 16),
        (cx - 26, cy - 72),
    ]
    draw.polygon(hull, fill=(14, 48, 62, 255), outline=GREEN, width=3)
    # Cockpit & core detail
    draw.polygon([(cx, cy - 96), (cx + 14, cy - 52), (cx - 14, cy - 52)], fill=CYAN_DIM, outline=CYAN, width=2)
    draw.rectangle([cx - 20, cy - 10, cx + 20, cy + 56], fill=(12, 34, 46, 255), outline=CYAN, width=2)
    # Thruster ports
    for ex in (-22, 0, 22):
        draw.rectangle([cx + ex - 7, cy + 106, cx + ex + 7, cy + 124], fill=AMBER, outline=WHITE, width=1)
    # Right subsystem integrity bars
    draw.rectangle([ox + 292, oy + 62, ox + s - 18, oy + 486], fill=BG_BOX, outline=BORDER, width=1)
    f_h = get_font("din_bold", 16)
    f_m = get_font("mono_bold", 13)
    draw.text((ox + 304, oy + 74), "SUBSYSTEM INTEGRITY", font=f_h, fill=AMBER)
    subs = [
        ("FWD ARMOR",   0.98, GREEN),
        ("PORT WING",   0.94, GREEN),
        ("STBD WING",   0.96, GREEN),
        ("AFT THRUST",  0.89, CYAN),
        ("SHIELD GEN",  0.92, CYAN),
        ("LANDING GEAR",1.00, GREEN),
        ("THERMAL SINK",0.68, AMBER),
    ]
    ry = oy + 106
    for label, val, col in subs:
        draw.text((ox + 304, ry), f"{label:<12s} {int(val*100):3d}%", font=f_m, fill=WHITE)
        _draw_segmented_bar(draw, ox + 304, ry + 18, ox + s - 30, ry + 36, val, col, segments=10)
        ry += 52


def _panel_02_departures(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: int):
    _draw_panel_shell(draw, ox, oy, s, s, "PRT-03 // FLIGHT DEPARTURES", "OPS", AMBER, GREEN)
    f_hdr = get_font("mono_bold", 13)
    f_row = get_font("mono_bold", 14)
    # Table header
    draw.rectangle([ox + 18, oy + 62, ox + s - 18, oy + 92], fill=(24, 44, 62, 255), outline=AMBER_DIM, width=1)
    draw.text((ox + 26, oy + 70), "PAD   VESSEL        DEST      STATUS", font=f_hdr, fill=AMBER)
    flights = [
        ("P-01", "WYVERN-04",   "ARDEN",   "BOARDING", GREEN),
        ("P-02", "IRONCLAD-07", "TAMBER",  "LOADING",  CYAN),
        ("P-03", "VANGUARD-01", "VESPER",  "CLEARED",  GREEN),
        ("P-04", "MERIDIAN-X",  "KHARIS",  "HOLDING",  AMBER),
        ("P-05", "HALCYON-02",  "ORBITAL", "ON TIME",  CYAN),
        ("P-06", "KESTREL-09",  "CINDER",  "DELAYED",  RED),
        ("P-07", "NOMAD-14",    "PELAGOS", "FINAL",    AMBER),
    ]
    ry = oy + 102
    for idx, (pad, ship, dest, st, col) in enumerate(flights):
        bg = (12, 26, 40, 255) if idx % 2 == 0 else (16, 33, 48, 255)
        draw.rectangle([ox + 18, ry, ox + s - 18, ry + 42], fill=bg, outline=(24, 52, 72, 255), width=1)
        draw.text((ox + 26, ry + 13), f"{pad}  {ship:<12s}  {dest:<7s}", font=f_row, fill=WHITE)
        draw.rectangle([ox + 378, ry + 7, ox + s - 26, ry + 35], fill=(8, 18, 26, 255), outline=col, width=2)
        _draw_centered(draw, (ox + 378 + ox + s - 26) * 0.5, ry + 21, st, get_font("mono_bold", 12), col)
        ry += 48
    draw.rectangle([ox + 18, oy + 446, ox + s - 18, oy + s - 18], fill=BG_BOX, outline=AMBER_DIM, width=1)
    draw.text((ox + 28, oy + 458), "ATMO TRAFFIC CONTROL // ALL MAG-LOCK PADS NOMINAL", font=get_font("mono_bold", 12), fill=AMBER)


def _panel_03_geo_bore(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: int):
    _draw_panel_shell(draw, ox, oy, s, s, "MIN-04 // DEEP-CORE BORE", "DRILL", AMBER, AMBER)
    # Stratified geological cross-section on left
    sx0, sy0, sx1, sy1 = ox + 20, oy + 64, ox + 266, oy + 430
    draw.rectangle([sx0, sy0, sx1, sy1], fill=(14, 16, 20, 255), outline=AMBER_DIM, width=2)
    strata = [
        (0.00, 0.18, (64, 52, 42, 255),  "REGOLITH 0-300M"),
        (0.18, 0.42, (52, 44, 48, 255),  "BASALT 300-800M"),
        (0.42, 0.66, (38, 56, 68, 255),  "TI-VEIN 800-1400M"),
        (0.66, 0.85, (68, 42, 28, 255),  "MAGMA CAP 1400M"),
        (0.85, 1.00, (108, 44, 24, 255), "THERMAL CORE"),
    ]
    h_span = sy1 - sy0
    f_st = get_font("mono_bold", 11)
    for f0, f1, col, lbl in strata:
        y_a = int(sy0 + f0 * h_span)
        y_b = int(sy0 + f1 * h_span)
        draw.rectangle([sx0 + 2, y_a, sx1 - 2, y_b], fill=col)
        draw.line([(sx0 + 2, y_a), (sx1 - 2, y_a)], fill=AMBER_DIM, width=1)
        draw.text((sx0 + 8, y_a + 6), lbl, font=f_st, fill=WHITE)
    # Central bore drill shaft & glowing cutter head
    bx = (sx0 + sx1) // 2 + 44
    draw.rectangle([bx - 12, sy0 + 2, bx + 12, sy0 + int(h_span * 0.72)], fill=(36, 44, 52, 255), outline=CYAN, width=2)
    for dy in range(sy0 + 18, sy0 + int(h_span * 0.70), 22):
        draw.line([(bx - 10, dy), (bx + 10, dy + 10)], fill=AMBER, width=2)
    head_y = sy0 + int(h_span * 0.72)
    draw.polygon([(bx - 18, head_y), (bx + 18, head_y), (bx, head_y + 28)], fill=AMBER, outline=WHITE, width=2)
    # Right telemetry metrics
    draw.rectangle([ox + 280, oy + 64, ox + s - 18, oy + 430], fill=BG_BOX, outline=BORDER, width=1)
    f_b = get_font("mono_bold", 14)
    f_big = get_font("din_bold", 28)
    draw.text((ox + 292, oy + 76), "BORE DEPTH", font=f_st, fill=MUTED)
    draw.text((ox + 292, oy + 92), "1,842.6 M", font=f_big, fill=AMBER)
    metrics = [
        ("TORQUE",   0.82, AMBER),
        ("RPM",      0.74, CYAN),
        ("TEMP",     0.88, RED),
        ("TI-YIELD", 0.66, GREEN),
        ("PRESSURE", 0.54, CYAN),
    ]
    my = oy + 142
    for lbl, val, col in metrics:
        draw.text((ox + 292, my), f"{lbl:<9s} {int(val*100):3d}%", font=f_b, fill=WHITE)
        _draw_segmented_bar(draw, ox + 292, my + 18, ox + s - 30, my + 36, val, col, segments=9)
        my += 54
    draw.rectangle([ox + 20, oy + 442, ox + s - 18, oy + s - 18], fill=BG_BOX, outline=AMBER, width=1)
    draw.text((ox + 30, oy + 456), "SEISMIC STABLE // CORE COOLANT FLOW 412 L/S", font=f_b, fill=AMBER)


def _panel_04_hydroponic(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: int):
    _draw_panel_shell(draw, ox, oy, s, s, "BIO-05 // HYDROPONIC LIFE-SUP", "O2 OK", GREEN, GREEN)
    cx, cy = ox + 150, oy + 205
    # Circular atmosphere donut gauge
    r = 96
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(24, 52, 48, 255), width=18)
    draw.arc([cx - r, cy - r, cx + r, cy + r], -90, 185, fill=CYAN, width=18)   # N2 77%
    draw.arc([cx - r, cy - r, cx + r, cy + r], 185, 262, fill=GREEN, width=18) # O2 21.4%
    draw.arc([cx - r, cy - r, cx + r, cy + r], 262, 270, fill=AMBER, width=18) # CO2
    _draw_centered(draw, cx, cy - 12, "21.4%", get_font("din_bold", 34), GREEN)
    _draw_centered(draw, cx, cy + 20, "OXYGEN", get_font("mono_bold", 14), WHITE)
    # Right biodome readouts
    draw.rectangle([ox + 276, oy + 64, ox + s - 18, oy + 324], fill=BG_BOX, outline=GREEN_DIM, width=1)
    f_m = get_font("mono_bold", 14)
    stats = [
        ("ATMO PRESS", "101.3 KPA", CYAN),
        ("HUMIDITY",   "64.2 %",    GREEN),
        ("TEMP DOME",  "22.1 C",    WHITE),
        ("CO2 SCRUB",  "0.04 %",    GREEN),
        ("UV CANOPY",  "840 LUM",   AMBER),
        ("WATER REC",  "98.7 %",    CYAN),
    ]
    ry = oy + 78
    for k, v, col in stats:
        draw.text((ox + 288, ry), k, font=get_font("mono", 12), fill=MUTED)
        draw.text((ox + 288, ry + 15), v, font=f_m, fill=col)
        ry += 40
    # Bottom 4 hydro crop bay bars
    draw.rectangle([ox + 20, oy + 338, ox + s - 18, oy + s - 18], fill=BG_BOX, outline=BORDER, width=1)
    draw.text((ox + 30, oy + 348), "HYDRO-BAY NUTRIENT & BIOMASS YIELD", font=get_font("din_bold", 16), fill=GREEN)
    bays = [("BAY-A", 0.91), ("BAY-B", 0.84), ("BAY-C", 0.95), ("BAY-D", 0.78)]
    bx = ox + 30
    for lbl, val in bays:
        draw.text((bx, oy + 374), f"{lbl} {int(val*100)}%", font=get_font("mono_bold", 13), fill=WHITE)
        _draw_segmented_bar(draw, bx, oy + 394, bx + 102, oy + 476, val, GREEN, segments=8, vertical=True)
        bx += 116


def _panel_05_military_radar(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: int):
    _draw_panel_shell(draw, ox, oy, s, s, "TAC-06 // DEFCON 2 RADAR", "WARN", RED, RED)
    cx, cy = ox + 178, oy + 252
    # Polar radar rings
    for r in (42, 84, 126, 152):
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(34, 96, 68, 255), width=2)
    draw.line([(cx - 154, cy), (cx + 154, cy)], fill=(24, 68, 48, 255), width=1)
    draw.line([(cx, cy - 154), (cx, cy + 154)], fill=(24, 68, 48, 255), width=1)
    # Radar sweep wedge
    draw.pieslice([cx - 152, cy - 152, cx + 152, cy + 152], -55, -18, fill=(28, 124, 72, 110))
    rad = math.radians(-18)
    draw.line([(cx, cy), (cx + 152 * math.cos(rad), cy + 152 * math.sin(rad))], fill=GREEN, width=3)
    # Tracked contacts
    contacts = [
        (cx + 76, cy - 58, "HOSTILE-01", RED,   "diamond"),
        (cx - 88, cy - 42, "ESCORT-02",  AMBER, "square"),
        (cx + 42, cy + 88, "PATROL-04",  GREEN, "circle"),
        (cx - 56, cy + 68, "BEACON-09",  CYAN,  "circle"),
    ]
    f_c = get_font("mono_bold", 11)
    for px, py, lbl, col, shape in contacts:
        if shape == "diamond":
            draw.polygon([(px, py - 9), (px + 9, py), (px, py + 9), (px - 9, py)], outline=col, width=2)
        elif shape == "square":
            draw.rectangle([px - 7, py - 7, px + 7, py + 7], outline=col, width=2)
        else:
            draw.ellipse([px - 7, py - 7, px + 7, py + 7], outline=col, width=2)
        draw.text((px + 10, py - 6), lbl, font=f_c, fill=col)
    # Right tactical panel
    draw.rectangle([ox + 344, oy + 62, ox + s - 18, oy + 420], fill=BG_BOX, outline=RED_DIM, width=2)
    draw.rectangle([ox + 352, oy + 72, ox + s - 26, oy + 110], fill=(86, 18, 18, 255), outline=RED, width=2)
    _draw_centered(draw, (ox + 352 + ox + s - 26) * 0.5, oy + 91, "DEFCON 2", get_font("din_bold", 22), RED)
    trows = [
        ("THREAT", "ELEVATED", RED),
        ("TRACKS", "04 LOCK",  AMBER),
        ("AA GRID","ARMED",    GREEN),
        ("RAIL-A", "96% CHG",  CYAN),
        ("IFF",    "MIL-VGD",  WHITE),
        ("COMSEC", "ACTIVE",   GREEN),
    ]
    ry = oy + 124
    for k, v, col in trows:
        draw.text((ox + 354, ry), k, font=get_font("mono", 11), fill=MUTED)
        draw.text((ox + 354, ry + 14), v, font=get_font("mono_bold", 13), fill=col)
        ry += 48
    draw.rectangle([ox + 18, oy + 434, ox + s - 18, oy + s - 18], fill=(42, 12, 14, 255), outline=RED, width=1)
    draw.text((ox + 28, oy + 448), "PERIMETER TURRETS ONLINE // INTERCEPTOR STANDBY", font=get_font("mono_bold", 12), fill=RED)


def _panel_06_reactor(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: int):
    _draw_panel_shell(draw, ox, oy, s, s, "PWR-07 // REACTOR CORE", "4.8GW", CYAN, GREEN)
    cx, cy = ox + 132, oy + 186
    # Magnetic containment plasma ring
    draw.ellipse([cx - 88, cy - 88, cx + 88, cy + 88], outline=(24, 52, 72, 255), width=14)
    draw.arc([cx - 88, cy - 88, cx + 88, cy + 88], -140, 125, fill=CYAN, width=14)
    draw.arc([cx - 68, cy - 68, cx + 68, cy + 68], -120, 95, fill=AMBER, width=10)
    _draw_centered(draw, cx, cy - 10, "98.4%", get_font("din_bold", 30), WHITE)
    _draw_centered(draw, cx, cy + 18, "STABLE", get_font("mono_bold", 13), GREEN)
    # Harmonic waveform box
    wx0, wy0, wx1, wy1 = ox + 244, oy + 64, ox + s - 18, oy + 240
    draw.rectangle([wx0, wy0, wx1, wy1], fill=BG_BOX, outline=BORDER, width=1)
    draw.text((wx0 + 10, wy0 + 8), "MAGNETIC HARMONICS", font=get_font("mono_bold", 12), fill=CYAN)
    mid_y = (wy0 + wy1) // 2 + 12
    draw.line([(wx0 + 8, mid_y), (wx1 - 8, mid_y)], fill=GRID_DIM, width=1)
    pts1, pts2 = [], []
    for i in range(60):
        t = i / 59.0
        px = wx0 + 10 + t * (wx1 - wx0 - 20)
        pts1.append((px, mid_y + math.sin(t * math.pi * 6.0) * 34))
        pts2.append((px, mid_y + math.cos(t * math.pi * 4.5) * 26))
    draw.line(pts1, fill=CYAN, width=3)
    draw.line(pts2, fill=AMBER, width=2)
    # Bottom 6 reactor coolant / rod columns
    draw.rectangle([ox + 18, oy + 298, ox + s - 18, oy + s - 18], fill=BG_BOX, outline=BORDER, width=1)
    draw.text((ox + 28, oy + 308), "CORE CELL OUTPUT & COOLANT PRESSURE", font=get_font("din_bold", 16), fill=AMBER)
    bars = [("C-1", 0.92, CYAN), ("C-2", 0.89, CYAN), ("C-3", 0.94, GREEN), ("C-4", 0.86, CYAN), ("AUX", 0.72, AMBER), ("CAP", 0.96, GREEN)]
    bx = ox + 32
    for lbl, val, col in bars:
        _draw_segmented_bar(draw, bx, oy + 334, bx + 56, oy + 452, val, col, segments=10, vertical=True)
        _draw_centered(draw, bx + 28, oy + 468, f"{lbl} {int(val*100)}%", get_font("mono_bold", 11), col)
        bx += 74


def _panel_07_airlock(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: int):
    _draw_panel_shell(draw, ox, oy, s, s, "LCK-08 // AIRLOCK STATUS", "SEALED", GREEN, GREEN)
    # Top bold pressure banner
    draw.rectangle([ox + 20, oy + 64, ox + s - 20, oy + 132], fill=(12, 48, 32, 255), outline=GREEN, width=3)
    _draw_centered(draw, ox + s * 0.5, oy + 88, "PRESSURIZED // SEALED", get_font("din_bold", 30), GREEN)
    _draw_centered(draw, ox + s * 0.5, oy + 116, "CHAMBER B-04 EQUALIZED AT 101.3 KPA", get_font("mono_bold", 13), WHITE)
    # 3-zone airlock schematic
    zones = [
        (ox + 24,  "INTERIOR", "101 KPA", GREEN, "OPEN"),
        (ox + 184, "AIRLOCK",  "101 KPA", CYAN,  "EQUAL"),
        (ox + 344, "EXTERIOR", "0.0 KPA", RED,   "LOCKED"),
    ]
    for zx, title, kpa, col, state in zones:
        draw.rectangle([zx, oy + 154, zx + 144, oy + 338], fill=BG_BOX, outline=col, width=2)
        _draw_centered(draw, zx + 72, oy + 178, title, get_font("din_bold", 18), col)
        _draw_centered(draw, zx + 72, oy + 236, kpa, get_font("din_bold", 28), WHITE)
        draw.rectangle([zx + 18, oy + 284, zx + 126, oy + 320], fill=(8, 18, 24, 255), outline=col, width=2)
        _draw_centered(draw, zx + 72, oy + 302, state, get_font("mono_bold", 14), col)
    # Bulkhead doors between zones
    draw.rectangle([ox + 170, oy + 184, ox + 182, oy + 308], fill=GREEN)
    draw.rectangle([ox + 330, oy + 184, ox + 342, oy + 308], fill=RED)
    # Cycle progress & safety interlocks
    draw.rectangle([ox + 20, oy + 358, ox + s - 20, oy + s - 18], fill=BG_BOX, outline=BORDER, width=1)
    draw.text((ox + 32, oy + 370), "PRESSURE EQUALIZATION CYCLE", font=get_font("mono_bold", 13), fill=CYAN)
    _draw_segmented_bar(draw, ox + 32, oy + 394, ox + s - 32, oy + 428, 1.0, GREEN, segments=16)
    draw.text((ox + 32, oy + 444), "INNER BULKHEAD: UNLOCKED   |   OUTER MAG-SEAL: ENGAGED", font=get_font("mono_bold", 12), fill=WHITE)


def _panel_08_cargo_manifest(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: int):
    _draw_panel_shell(draw, ox, oy, s, s, "LOG-09 // CARGO MANIFEST", "66.2T", AMBER, GREEN)
    # Left top-down cargo bay map
    bx0, by0, bx1, by1 = ox + 20, oy + 64, ox + 236, oy + 412
    draw.rectangle([bx0, by0, bx1, by1], fill=(10, 20, 30, 255), outline=CYAN, width=2)
    draw.line([((bx0 + bx1) // 2, by0 + 10), ((bx0 + bx1) // 2, by1 - 36)], fill=AMBER_DIM, width=2)
    pods = [
        (bx0 + 14,  by0 + 22,  bx0 + 96,  by0 + 150, "ISO-01", "18.4T", GREEN),
        (bx0 + 118, by0 + 22,  bx0 + 200, by0 + 150, "ISO-02", "22.1T", GREEN),
        (bx0 + 14,  by0 + 168, bx0 + 96,  by0 + 286, "ISO-03", "11.5T", AMBER),
        (bx0 + 118, by0 + 168, bx0 + 200, by0 + 286, "ISO-04", "14.2T", CYAN),
    ]
    for x0, y0, x1, y1, cid, wt, col in pods:
        draw.rectangle([x0, y0, x1, y1], fill=(16, 40, 48, 255), outline=col, width=2)
        _draw_centered(draw, (x0 + x1) * 0.5, (y0 + y1) * 0.5 - 12, cid, get_font("din_bold", 18), col)
        _draw_centered(draw, (x0 + x1) * 0.5, (y0 + y1) * 0.5 + 14, wt, get_font("mono_bold", 14), WHITE)
    draw.rectangle([bx0 + 28, by1 - 24, bx1 - 28, by1 - 6], fill=AMBER)
    _draw_centered(draw, (bx0 + bx1) * 0.5, by1 - 36, "RAMP LOCKED", get_font("mono_bold", 11), AMBER)
    # Right manifest table
    draw.rectangle([ox + 250, oy + 64, ox + s - 18, oy + 412], fill=BG_BOX, outline=BORDER, width=1)
    items = [
        ("BAY LOCKS", "MAG-SEALED", CYAN),
        ("GANTRY",    "STOWED FWD", CYAN),
        ("ISO-01",    "REFINED TI", GREEN),
        ("ISO-02",    "IND PARTS",  GREEN),
        ("ISO-03",    "HE-3 CELLS", AMBER),
        ("ISO-04",    "MED-CRATES", WHITE),
        ("TOTAL",     "66.2 / 90T", AMBER),
    ]
    ry = oy + 76
    for k, v, col in items:
        draw.rectangle([ox + 260, ry, ox + s - 28, ry + 38], fill=(12, 24, 36, 255), outline=(22, 46, 66, 255), width=1)
        draw.text((ox + 268, ry + 11), k, font=get_font("mono", 12), fill=MUTED)
        draw.text((ox + 356, ry + 10), v, font=get_font("mono_bold", 13), fill=col)
        ry += 46
    # Bottom CG balance bar
    draw.text((ox + 20, oy + 424), "MASS DISTRIBUTION // CG BALANCE NOMINAL", font=get_font("mono_bold", 12), fill=GREEN)
    _draw_segmented_bar(draw, ox + 20, oy + 444, ox + s - 20, oy + s - 18, 0.74, GREEN, segments=18)


def _panel_09_weather(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: int):
    _draw_panel_shell(draw, ox, oy, s, s, "MET-10 // WEATHER & ATMO", "WIND", CYAN, AMBER)
    # Left wind compass rose
    cx, cy = ox + 132, oy + 190
    r = 84
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=CYAN_DIM, width=2)
    draw.ellipse([cx - r // 2, cy - r // 2, cx + r // 2, cy + r // 2], outline=GRID_DIM, width=1)
    for deg, lbl in [(0, "E"), (90, "S"), (180, "W"), (270, "N")]:
        rad = math.radians(deg)
        _draw_centered(draw, cx + (r + 14) * math.cos(rad), cy + (r + 14) * math.sin(rad), lbl, get_font("mono_bold", 13), WHITE)
    # Wind arrow pointing NW (225 deg)
    rad = math.radians(225)
    draw.line([(cx, cy), (cx + 70 * math.cos(rad), cy + 70 * math.sin(rad))], fill=AMBER, width=4)
    draw.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=CYAN)
    _draw_centered(draw, cx, cy + 114, "WIND NW 42 KT", get_font("mono_bold", 14), AMBER)
    # Right metrics
    draw.rectangle([ox + 252, oy + 64, ox + s - 18, oy + 312], fill=BG_BOX, outline=BORDER, width=1)
    rows = [
        ("PRESSURE",  "0.94 BAR",   CYAN),
        ("EXT TEMP",  "-14.8 C",    WHITE),
        ("RADIATION", "0.12 mSv/H", GREEN),
        ("VISIBILITY","4.2 KM",     AMBER),
        ("DUST FRONT","ETA 02:14",  RED),
    ]
    ry = oy + 78
    for k, v, col in rows:
        draw.text((ox + 264, ry), k, font=get_font("mono", 12), fill=MUTED)
        draw.text((ox + 264, ry + 15), v, font=get_font("mono_bold", 15), fill=col)
        ry += 46
    # Bottom pressure/wind trend chart
    gx0, gy0, gx1, gy1 = ox + 20, oy + 332, ox + s - 18, oy + s - 18
    draw.rectangle([gx0, gy0, gx1, gy1], fill=BG_BOX, outline=CYAN_DIM, width=1)
    draw.text((gx0 + 10, gy0 + 8), "BAROMETRIC & THERMAL TREND (12H)", font=get_font("mono_bold", 12), fill=CYAN)
    pts_p, pts_w = [], []
    for i in range(40):
        t = i / 39.0
        px = gx0 + 14 + t * (gx1 - gx0 - 28)
        pts_p.append((px, gy0 + 84 + math.sin(t * 4.2) * 26 - t * 14))
        pts_w.append((px, gy0 + 106 - math.cos(t * 5.8) * 24 - t * 18))
    draw.line(pts_p, fill=CYAN, width=3)
    draw.line(pts_w, fill=AMBER, width=2)


def _panel_10_comms(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: int):
    _draw_panel_shell(draw, ox, oy, s, s, "COM-11 // SUBSPACE COMMS", "SYNC", CYAN, GREEN)
    # Top oscilloscope waveform
    wx0, wy0, wx1, wy1 = ox + 20, oy + 64, ox + s - 20, oy + 224
    draw.rectangle([wx0, wy0, wx1, wy1], fill=BG_BOX, outline=CYAN_DIM, width=2)
    mid_y = (wy0 + wy1) // 2
    draw.line([(wx0 + 4, mid_y), (wx1 - 4, mid_y)], fill=GRID_DIM, width=1)
    pts = []
    for i in range(120):
        t = i / 119.0
        env = math.sin(t * math.pi) ** 0.7
        y = mid_y + (math.sin(t * 48.0) * 0.6 + math.sin(t * 17.0) * 0.4) * 58 * env
        pts.append((wx0 + 10 + t * (wx1 - wx0 - 20), y))
    draw.line(pts, fill=CYAN, width=3)
    draw.text((wx0 + 10, wy0 + 8), "CARRIER 142.80 GHz // Q-ENCRYPTED", font=get_font("mono_bold", 13), fill=GREEN)
    # Middle FFT spectrum bars
    fx0, fy0, fx1, fy1 = ox + 20, oy + 238, ox + s - 20, oy + 388
    draw.rectangle([fx0, fy0, fx1, fy1], fill=BG_BOX, outline=BORDER, width=1)
    rng = np.random.default_rng(11)
    nbars = 28
    bw = (fx1 - fx0 - 24) / nbars
    for i in range(nbars):
        v = float(0.18 + 0.75 * math.exp(-((i - 12) ** 2) / 36.0) * rng.uniform(0.65, 1.15))
        v = min(0.96, v)
        x0 = int(fx0 + 12 + i * bw)
        x1 = int(x0 + bw - 4)
        bh = int(v * (fy1 - fy0 - 34))
        col = RED if v > 0.82 else (AMBER if v > 0.62 else CYAN)
        draw.rectangle([x0, fy1 - 12 - bh, x1, fy1 - 12], fill=col)
    # Bottom link status
    draw.rectangle([ox + 20, oy + 402, ox + s - 20, oy + s - 18], fill=BG_BOX, outline=GREEN_DIM, width=1)
    draw.text((ox + 32, oy + 414), "RELAY: ORBITAL SAT-04   |   SNR: +28.4 dB", font=get_font("mono_bold", 14), fill=WHITE)
    draw.text((ox + 32, oy + 446), "LATENCY: 14 MS          |   PKT LOSS: 0.00%", font=get_font("mono_bold", 14), fill=GREEN)


def _panel_11_security_cam(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: int):
    _draw_panel_shell(draw, ox, oy, s, s, "SEC-12 // CAM-07 CORRIDOR", "REC", GREEN, RED)
    vx0, vy0, vx1, vy1 = ox + 20, oy + 64, ox + s - 20, oy + 418
    draw.rectangle([vx0, vy0, vx1, vy1], fill=(8, 18, 14, 255), outline=GREEN_DIM, width=2)
    cx, cy = (vx0 + vx1) // 2, (vy0 + vy1) // 2 - 10
    # Wireframe perspective corridor
    for scale in (1.0, 0.72, 0.48, 0.28):
        rw = int((vx1 - vx0) * 0.46 * scale)
        rh = int((vy1 - vy0) * 0.44 * scale)
        draw.rectangle([cx - rw, cy - rh, cx + rw, cy + rh], outline=(34, 108, 72, 255), width=2)
    # Perspective rays from corners to vanishing frame
    draw.line([(vx0, vy0), (cx - 60, cy - 42)], fill=(28, 86, 58, 255), width=2)
    draw.line([(vx1, vy0), (cx + 60, cy - 42)], fill=(28, 86, 58, 255), width=2)
    draw.line([(vx0, vy1), (cx - 60, cy + 42)], fill=(28, 86, 58, 255), width=2)
    draw.line([(vx1, vy1), (cx + 60, cy + 42)], fill=(28, 86, 58, 255), width=2)
    # Motion tracking bounding box around silhouette
    tx0, ty0, tx1, ty1 = cx - 44, cy - 12, cx + 36, cy + 124
    draw.rectangle([tx0, ty0, tx1, ty1], outline=AMBER, width=2)
    # Stylized human silhouette inside tracking box
    draw.ellipse([cx - 14, ty0 + 12, cx + 6, ty0 + 34], fill=(42, 160, 96, 180))
    draw.polygon([(cx - 20, ty0 + 38), (cx + 12, ty0 + 38), (cx + 18, ty1 - 12), (cx - 26, ty1 - 12)], fill=(34, 132, 78, 150))
    draw.text((tx0, ty0 - 18), "TRK-02 // CREW ID OK", font=get_font("mono_bold", 12), fill=AMBER)
    # REC indicator & timestamp
    draw.ellipse([vx0 + 14, vy0 + 14, vx0 + 28, vy0 + 28], fill=RED)
    draw.text((vx0 + 36, vy0 + 13), "REC  IR-NIGHT  SECTOR 07", font=get_font("mono_bold", 13), fill=WHITE)
    draw.text((vx0 + 14, vy1 - 24), "2389.12.04  18:42:09 UTC  //  30 FPS", font=get_font("mono_bold", 13), fill=GREEN)
    # Bottom camera selector bar
    draw.rectangle([ox + 20, oy + 432, ox + s - 20, oy + s - 18], fill=BG_BOX, outline=BORDER, width=1)
    draw.text((ox + 30, oy + 448), "CAM-01  CAM-04  [CAM-07]  CAM-09  AIRLOCK-B", font=get_font("mono_bold", 13), fill=GREEN)


def _panel_12_power_grid(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: int):
    _draw_panel_shell(draw, ox, oy, s, s, "GRD-13 // POWER GRID", "78%", AMBER, GREEN)
    # Node-link electrical topology schematic
    rx, ry = ox + 122, oy + 190
    subs = [
        (ox + 368, oy + 96,  "SUB-A HAB",   "82%", GREEN),
        (ox + 368, oy + 178, "SUB-B PORT",  "91%", AMBER),
        (ox + 368, oy + 260, "SUB-C HYDRO", "64%", CYAN),
        (ox + 368, oy + 342, "SUB-D DEF",   "76%", RED),
    ]
    for sx, sy, lbl, pct, col in subs:
        draw.line([(rx + 56, ry), (rx + 112, ry), (rx + 112, sy), (sx - 78, sy)], fill=col, width=3)
        draw.rectangle([sx - 78, sy - 26, sx + 96, sy + 26], fill=BG_BOX, outline=col, width=2)
        draw.text((sx - 68, sy - 16), lbl, font=get_font("mono_bold", 12), fill=WHITE)
        draw.text((sx - 68, sy + 2),  f"LOAD {pct}", font=get_font("mono_bold", 13), fill=col)
    # Main reactor hub box
    draw.rectangle([rx - 78, ry - 54, rx + 56, ry + 54], fill=(24, 38, 22, 255), outline=AMBER, width=3)
    _draw_centered(draw, rx - 11, ry - 18, "MAIN", get_font("din_bold", 20), AMBER)
    _draw_centered(draw, rx - 11, ry + 8,  "REACTOR", get_font("din_bold", 20), WHITE)
    _draw_centered(draw, rx - 11, ry + 34, "14.2 MW", get_font("mono_bold", 13), GREEN)
    # Reserve battery & total load bar
    draw.rectangle([ox + 20, oy + 394, ox + s - 20, oy + s - 18], fill=BG_BOX, outline=BORDER, width=1)
    draw.text((ox + 32, oy + 404), "GRID LOAD 78%   //   CAPACITOR RESERVE 96%", font=get_font("mono_bold", 13), fill=AMBER)
    _draw_segmented_bar(draw, ox + 32, oy + 430, ox + s - 32, oy + 474, 0.78, AMBER, segments=18)


def _panel_13_medbay(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: int):
    _draw_panel_shell(draw, ox, oy, s, s, "MED-14 // BIOMETRICS", "STABLE", GREEN, GREEN)
    # ECG waveform box
    ex0, ey0, ex1, ey1 = ox + 20, oy + 64, ox + s - 20, oy + 224
    draw.rectangle([ex0, ey0, ex1, ey1], fill=(6, 20, 18, 255), outline=GREEN_DIM, width=2)
    mid_y = (ey0 + ey1) // 2 + 12
    ecg = []
    for i in range(140):
        t = (i / 139.0) * 3.0
        phase = t % 1.0
        dy = 0.0
        if 0.15 < phase < 0.22:
            dy = -14 * math.sin((phase - 0.15) / 0.07 * math.pi)
        elif 0.30 < phase < 0.34:
            dy = 16
        elif 0.34 <= phase < 0.39:
            dy = -68 * math.sin((phase - 0.34) / 0.05 * math.pi)
        elif 0.39 <= phase < 0.44:
            dy = 26 * math.sin((phase - 0.39) / 0.05 * math.pi)
        elif 0.56 < phase < 0.70:
            dy = -18 * math.sin((phase - 0.56) / 0.14 * math.pi)
        ecg.append((ex0 + 10 + (i / 139.0) * (ex1 - ex0 - 20), mid_y + dy))
    draw.line(ecg, fill=GREEN, width=3)
    draw.text((ex0 + 12, ey0 + 10), "SINUS RHYTHM // LEAD-II", font=get_font("mono_bold", 12), fill=GREEN)
    # Vital readout tiles
    vitals = [
        (ox + 20,  oy + 240, "HEART RATE", "68 BPM",  GREEN),
        (ox + 266, oy + 240, "OXYGEN SAT", "99 %",    CYAN),
        (ox + 20,  oy + 344, "CORE TEMP",  "36.8 C",  WHITE),
        (ox + 266, oy + 344, "CRYO POD 02","NOMINAL", AMBER),
    ]
    for vx, vy, lbl, val, col in vitals:
        draw.rectangle([vx, vy, vx + 226, vy + 90], fill=BG_BOX, outline=col, width=2)
        draw.text((vx + 12, vy + 10), lbl, font=get_font("mono", 12), fill=MUTED)
        draw.text((vx + 12, vy + 36), val, font=get_font("din_bold", 34), fill=col)
    draw.rectangle([ox + 20, oy + 448, ox + s - 20, oy + s - 18], fill=BG_BOX, outline=GREEN_DIM, width=1)
    draw.text((ox + 30, oy + 460), "MEDBAY AUTODOC READY // RADIATION CLEAR", font=get_font("mono_bold", 12), fill=GREEN)


def _panel_14_refinery(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: int):
    _draw_panel_shell(draw, ox, oy, s, s, "REF-15 // ORE REFINERY", "48T/H", AMBER, AMBER)
    # 4 vertical ore silo gauges
    silos = [
        ("TI-ORE", 0.88, CYAN),
        ("FE-SLAG",0.64, AMBER),
        ("SI-MIX", 0.78, WHITE),
        ("HE-3",   0.92, GREEN),
    ]
    sx = ox + 28
    for lbl, val, col in silos:
        draw.text((sx + 4, oy + 70), lbl, font=get_font("mono_bold", 13), fill=col)
        _draw_segmented_bar(draw, sx, oy + 94, sx + 94, oy + 312, val, col, segments=12, vertical=True)
        _draw_centered(draw, sx + 47, oy + 332, f"{int(val*100)}%", get_font("din_bold", 20), WHITE)
        sx += 116
    # Bottom furnace readout
    draw.rectangle([ox + 20, oy + 356, ox + s - 20, oy + s - 18], fill=BG_BOX, outline=AMBER_DIM, width=2)
    draw.text((ox + 32, oy + 368), "SMELTER FURNACE TEMP: 1,420 K", font=get_font("din_bold", 22), fill=AMBER)
    _draw_segmented_bar(draw, ox + 32, oy + 402, ox + s - 32, oy + 436, 0.86, RED, segments=16)
    draw.text((ox + 32, oy + 450), "CONVEYOR-A: ACTIVE   |   SLAG VENT: OPEN   |   PURITY: 99.1%", font=get_font("mono_bold", 11), fill=WHITE)


def _panel_15_flight_hud(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: int):
    _draw_panel_shell(draw, ox, oy, s, s, "FLT-16 // FLIGHT HUD", "PAD-01", CYAN, GREEN)
    # Top heading tape
    draw.rectangle([ox + 96, oy + 66, ox + s - 96, oy + 104], fill=BG_BOX, outline=CYAN_DIM, width=2)
    _draw_centered(draw, ox + s * 0.5, oy + 85, "270   300   [330]   000   030", get_font("mono_bold", 15), AMBER)
    # Left SPD tape, right ALT tape
    draw.rectangle([ox + 20, oy + 124, ox + 102, oy + 404], fill=BG_BOX, outline=CYAN_DIM, width=2)
    draw.text((ox + 32, oy + 136), "SPD", font=get_font("mono_bold", 14), fill=CYAN)
    _draw_centered(draw, ox + 61, oy + 264, "000", get_font("din_bold", 34), GREEN)
    draw.text((ox + 34, oy + 374), "M/S", font=get_font("mono", 12), fill=MUTED)

    draw.rectangle([ox + s - 102, oy + 124, ox + s - 20, oy + 404], fill=BG_BOX, outline=CYAN_DIM, width=2)
    draw.text((ox + s - 88, oy + 136), "ALT", font=get_font("mono_bold", 14), fill=CYAN)
    _draw_centered(draw, ox + s - 61, oy + 264, "0.0", get_font("din_bold", 34), AMBER)
    draw.text((ox + s - 92, oy + 374), "GEAR DN", font=get_font("mono", 11), fill=GREEN)

    # Center artificial horizon & pitch ladder
    cx, cy = ox + s // 2, oy + 264
    draw.line([(cx - 122, cy), (cx - 24, cy)], fill=CYAN, width=3)
    draw.line([(cx + 24, cy), (cx + 122, cy)], fill=CYAN, width=3)
    draw.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], outline=GREEN, width=3)
    draw.line([(cx, cy - 20), (cx, cy - 36)], fill=GREEN, width=3)
    for dy, col in [(-72, CYAN), (-36, CYAN), (36, AMBER), (72, AMBER)]:
        draw.line([(cx - 72, cy + dy), (cx - 26, cy + dy)], fill=col, width=2)
        draw.line([(cx + 26, cy + dy), (cx + 72, cy + dy)], fill=col, width=2)
    # Bottom status banner
    draw.rectangle([ox + 20, oy + 422, ox + s - 20, oy + s - 18], fill=BG_BOX, outline=GREEN, width=2)
    _draw_centered(draw, ox + s * 0.5, oy + 458, "VTOL LOCKED // MAG-LOCK PAD 01 ALIGNED", get_font("mono_bold", 14), AMBER)


def generate_ui_screens_atlas(out_path: Path, size: int = 2048) -> Path:
    """Generates the 2048x2048 RGBA 4x4 grid of 16 bespoke high-detail sci-fi display panels."""
    img = Image.new("RGBA", (size, size), BG_DEEP)
    draw = ImageDraw.Draw(img, "RGBA")
    tile = size // 4

    painters = [
        _panel_00_starchart,
        _panel_01_hull_diag,
        _panel_02_departures,
        _panel_03_geo_bore,
        _panel_04_hydroponic,
        _panel_05_military_radar,
        _panel_06_reactor,
        _panel_07_airlock,
        _panel_08_cargo_manifest,
        _panel_09_weather,
        _panel_10_comms,
        _panel_11_security_cam,
        _panel_12_power_grid,
        _panel_13_medbay,
        _panel_14_refinery,
        _panel_15_flight_hud,
    ]
    for idx, fn in enumerate(painters):
        tx = (idx % 4) * tile
        ty = (idx // 4) * tile
        fn(draw, tx, ty, tile)

    # Apply subtle CRT/OLED scanlines + soft vignette per tile for authentic aerospace display feel
    arr = np.asarray(img, dtype=np.float32)
    ys = np.arange(size, dtype=np.float32)
    scan = 0.93 + 0.07 * np.sin(ys * math.pi * 0.5)
    arr[:, :, :3] *= scan[:, None, None]

    # Subtle per-tile glass vignette
    t_coord = (np.arange(tile, dtype=np.float32) / tile) * 2.0 - 1.0
    vx, vy = np.meshgrid(t_coord, t_coord)
    vig_tile = np.clip(1.0 - 0.14 * (vx * vx + vy * vy), 0.80, 1.0)
    vig = np.tile(vig_tile, (4, 4))
    arr[:, :, :3] *= vig[:, :, None]

    out_img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGBA")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_img.save(out_path, "PNG")
    return out_path


# ---------------------------------------------------------------------------
# Atlas 2: Crisp Weathered Holographic & Stenciled Architectural Signage
# ---------------------------------------------------------------------------

def _draw_sign_plate(
    draw: ImageDraw.ImageDraw,
    rect: list[int],
    main_text: str,
    sub_text: str,
    code_text: str,
    primary_col: tuple[int, int, int, int],
    accent_col: tuple[int, int, int, int],
    bg_col: tuple[int, int, int, int],
    style: str = "stencil",
    icon: str = "chevrons",
):
    x0, y0, x1, y1 = rect
    w = x1 - x0
    h = y1 - y0
    chamfer = 24

    # Chamfered industrial plate silhouette
    poly = [
        (x0 + chamfer, y0), (x1 - chamfer, y0),
        (x1, y0 + chamfer), (x1, y1 - chamfer),
        (x1 - chamfer, y1), (x0 + chamfer, y1),
        (x0, y1 - chamfer), (x0, y0 + chamfer),
    ]
    draw.polygon(poly, fill=bg_col, outline=accent_col, width=5)

    # Inner technical border
    pad = 14
    draw.rectangle([x0 + pad, y0 + pad, x1 - pad, y1 - pad], outline=(accent_col[0], accent_col[1], accent_col[2], 140), width=2)

    # Top/bottom accent bars or hazard strip
    if style == "hazard":
        # Crisp diagonal caution bar along top edge
        hy0, hy1 = y0 + pad + 2, y0 + pad + 30
        draw.rectangle([x0 + pad + 2, hy0, x1 - pad - 2, hy1], fill=(22, 24, 28, 245))
        step = 34
        for sx in range(x0 + pad - 40, x1 - pad + 40, step * 2):
            pts = [(sx, hy1), (sx + step, hy1), (sx + step + 28, hy0), (sx + 28, hy0)]
            # Clamp x to interior bar
            clamped = [(max(x0 + pad + 2, min(x1 - pad - 2, px)), py) for px, py in pts]
            draw.polygon(clamped, fill=accent_col)
    else:
        draw.rectangle([x0 + pad + 10, y0 + pad + 8, x1 - pad - 10, y0 + pad + 20], fill=accent_col)

    draw.rectangle([x0 + pad + 10, y1 - pad - 20, x1 - pad - 10, y1 - pad - 10], fill=accent_col)

    # Left icon badge area
    icx, icy = x0 + 116, (y0 + y1) // 2 + 4
    if icon == "voltage":
        # Warning triangle + lightning bolt
        tri = [(icx, icy - 64), (icx + 64, icy + 52), (icx - 64, icy + 52)]
        draw.polygon(tri, fill=(44, 14, 14, 235), outline=accent_col, width=6)
        bolt = [(icx + 8, icy - 34), (icx - 18, icy + 6), (icx + 2, icy + 6), (icx - 10, icy + 40), (icx + 22, icy - 4), (icx + 2, icy - 4)]
        draw.polygon(bolt, fill=accent_col)
    elif icon == "airlock":
        # Dual pressurized bulkhead ring
        draw.ellipse([icx - 56, icy - 56, icx + 56, icy + 56], outline=accent_col, width=6)
        draw.ellipse([icx - 36, icy - 36, icx + 36, icy + 36], outline=primary_col, width=4)
        draw.line([(icx, icy - 48), (icx, icy + 48)], fill=accent_col, width=5)
        draw.polygon([(icx - 26, icy), (icx - 8, icy - 14), (icx - 8, icy + 14)], fill=primary_col)
        draw.polygon([(icx + 26, icy), (icx + 8, icy - 14), (icx + 8, icy + 14)], fill=primary_col)
    elif icon == "maglock":
        # Octagonal spacecraft landing reticle (ZERO helicopter H!)
        pts = []
        for k in range(8):
            a = math.radians(22.5 + k * 45.0)
            pts.append((icx + 56 * math.cos(a), icy + 56 * math.sin(a)))
        draw.polygon(pts, outline=accent_col, width=6)
        pts_in = []
        for k in range(8):
            a = math.radians(22.5 + k * 45.0)
            pts_in.append((icx + 28 * math.cos(a), icy + 28 * math.sin(a)))
        draw.polygon(pts_in, fill=(24, 30, 36, 235), outline=primary_col, width=4)
        for deg in (0, 90, 180, 270):
            a = math.radians(deg)
            draw.line([(icx + 34 * math.cos(a), icy + 34 * math.sin(a)), (icx + 64 * math.cos(a), icy + 64 * math.sin(a))], fill=accent_col, width=6)
    elif icon == "restricted":
        # Octagonal security shield + bar
        pts = [(icx + 56 * math.cos(math.radians(22.5 + k * 45)), icy + 56 * math.sin(math.radians(22.5 + k * 45))) for k in range(8)]
        draw.polygon(pts, fill=(56, 14, 14, 235), outline=accent_col, width=6)
        draw.rectangle([icx - 38, icy - 10, icx + 38, icy + 10], fill=primary_col)
    elif icon == "hydro":
        # Bio-dome leaf + water ring
        draw.ellipse([icx - 54, icy - 54, icx + 54, icy + 54], outline=accent_col, width=5)
        draw.polygon([(icx, icy - 42), (icx + 30, icy + 8), (icx, icy + 40), (icx - 30, icy + 8)], fill=(22, 118, 64, 235), outline=primary_col, width=4)
        draw.line([(icx, icy - 28), (icx, icy + 34)], fill=primary_col, width=3)
    elif icon == "bore":
        # Downward industrial drill chevron
        for off in (-32, 0, 32):
            draw.polygon([(icx - 42, icy + off - 14), (icx, icy + off + 18), (icx + 42, icy + off - 14), (icx + 42, icy + off - 2), (icx, icy + off + 30), (icx - 42, icy + off - 2)], fill=accent_col)
    else:
        # Aerospace directional chevrons (>>>)
        for off in (-32, 0, 32):
            draw.polygon([(icx + off - 18, icy - 44), (icx + off + 12, icy), (icx + off - 18, icy + 44), (icx + off - 2, icy + 44), (icx + off + 28, icy), (icx + off - 2, icy - 44)], fill=accent_col)

    # Vertical divider between icon & typography
    div_x = x0 + 206
    draw.line([(div_x, y0 + 52), (div_x, y1 - 44)], fill=(accent_col[0], accent_col[1], accent_col[2], 160), width=3)

    # Main bold aerospace title + subtitle + code stamp
    tx_center = (div_x + x1 - pad - 14) * 0.5
    title_size = 94 if len(main_text) <= 14 else 76
    _draw_centered(draw, tx_center, y0 + h * 0.48, main_text, get_font("din_cond", title_size), primary_col)
    _draw_centered(draw, tx_center, y0 + h * 0.76, sub_text, get_font("mono_bold", 26), accent_col)
    code_y = y0 + pad + (40 if style == "hazard" else 28)
    draw.text((x1 - 126, code_y), code_text, font=get_font("mono_bold", 18), fill=(primary_col[0], primary_col[1], primary_col[2], 210))


def generate_scifi_signage_atlas(out_path: Path, size: int = 2048) -> Path:
    """Generates a 2048x2048 RGBA weathered holographic & stenciled architectural signage atlas."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    plates = [
        (SIGNAGE_REGIONS[0]["px_rect"], "HANGAR BAY 01",          "FLIGHT DECK // MAG-LOCK",      "SEC-01", (236, 240, 242, 245), (242, 168, 34, 245),  (22, 26, 32, 224),  "stencil", "chevrons"),
        (SIGNAGE_REGIONS[1]["px_rect"], "AIRLOCK // PRESSURIZED", "CHECK ATMOSPHERE SEAL",        "LCK-04", (232, 248, 255, 245), (44, 218, 248, 245),  (10, 28, 38, 218),  "holo",    "airlock"),
        (SIGNAGE_REGIONS[2]["px_rect"], "DANGER HIGH VOLTAGE",    "4800V CONDUIT // STAND CLEAR", "HV-09",  (255, 238, 218, 245), (244, 168, 32, 245),  (38, 16, 16, 232),  "hazard",  "voltage"),
        (SIGNAGE_REGIONS[3]["px_rect"], "MAG-LOCK DECK",          "CLEAR EXHAUST BLAST TRENCH",   "PAD-01", (242, 174, 38, 245),  (224, 230, 234, 240), (24, 28, 34, 228),  "hazard",  "maglock"),
        (SIGNAGE_REGIONS[4]["px_rect"], "RESTRICTED ACCESS",      "CLEARANCE LVL-4 REQUIRED",     "MIL-04", (252, 82, 66, 245),   (238, 236, 228, 240), (32, 16, 18, 232),  "hazard",  "restricted"),
        (SIGNAGE_REGIONS[5]["px_rect"], "SECTOR 07 TRANSIT",      "CONCOURSE // SHUTTLE BAY",     "TRN-07", (234, 248, 255, 245), (48, 214, 246, 245),  (12, 26, 38, 218),  "holo",    "chevrons"),
        (SIGNAGE_REGIONS[6]["px_rect"], "HYDRO-DOME A",           "O2 GENERATION // AGRI-LVL 2",  "BIO-A1", (234, 252, 240, 245), (56, 226, 128, 245),  (12, 32, 24, 222),  "holo",    "hydro"),
        (SIGNAGE_REGIONS[7]["px_rect"], "DEEP-CORE BORE",         "SHAFT 04 // BLAST ZONE",       "MIN-04", (246, 174, 36, 245),  (228, 230, 226, 240), (28, 24, 20, 232),  "hazard",  "bore"),
    ]
    for rect, title, sub, code, pcol, acol, bg, style, icon in plates:
        _draw_sign_plate(draw, rect, title, sub, code, pcol, acol, bg, style=style, icon=icon)

    # Bottom Strip A: Tileable Directional Chevron Band (y: 1604..1796)
    cx0, cy0, cx1, cy1 = SIGNAGE_REGIONS[8]["px_rect"]
    draw.rectangle([cx0, cy0, cx1, cy1], fill=(14, 24, 34, 222))
    draw.rectangle([cx0, cy0, cx1, cy0 + 12], fill=(44, 218, 248, 245))
    draw.rectangle([cx0, cy1 - 12, cx1, cy1], fill=(44, 218, 248, 245))
    mid_c = (cy0 + cy1) // 2
    for x in range(32, size, 128):
        col = (244, 170, 34, 242) if (x // 128) % 4 != 3 else (44, 218, 248, 242)
        draw.polygon([
            (x, cy0 + 28), (x + 48, cy0 + 28), (x + 92, mid_c),
            (x + 48, cy1 - 28), (x, cy1 - 28), (x + 44, mid_c),
        ], fill=col)

    # Bottom Strip B: Tileable Industrial Hazard Trim (y: 1832..2024)
    hx0, hy0, hx1, hy1 = SIGNAGE_REGIONS[9]["px_rect"]
    stripe_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(stripe_layer, "RGBA")
    sdraw.rectangle([hx0, hy0, hx1, hy1], fill=(20, 22, 26, 242))
    step = 76
    for sx in range(-size, size * 2, step * 2):
        sdraw.polygon([
            (sx, hy1), (sx + step, hy1),
            (sx + step + (hy1 - hy0), hy0), (sx + (hy1 - hy0), hy0),
        ], fill=(238, 166, 28, 245))
    # Clip strictly to hazard strip rect
    s_arr = np.asarray(stripe_layer).copy()
    s_arr[:hy0, :, 3] = 0
    s_arr[hy1:, :, 3] = 0
    img.alpha_composite(Image.fromarray(s_arr, mode="RGBA"))
    # Crisp white edge rails on hazard strip
    draw.rectangle([hx0, hy0, hx1, hy0 + 8], fill=(230, 232, 226, 235))
    draw.rectangle([hx0, hy1 - 8, hx1, hy1], fill=(230, 232, 226, 235))

    # Apply realistic chipped-paint & dust weathering while preserving high legibility
    arr = np.asarray(img, dtype=np.float32)
    n_macro = _fbm_2d(size, size, seed=707, octaves=4, base_grid=14)
    n_fine  = _fbm_2d(size, size, seed=777, octaves=3, base_grid=72)
    wear = np.clip((n_macro * 0.62 + n_fine * 0.38 - 0.56) * 2.6, 0.0, 1.0)
    # Only lightly chip alpha (~24% max) so text stays razor sharp
    arr[:, :, 3] = np.clip(arr[:, :, 3] * (1.0 - wear * 0.24), 0.0, 255.0)
    # Subtle micro-grit luminance modulation on RGB
    grit = (n_fine - 0.5) * 16.0
    arr[:, :, 0] = np.clip(arr[:, :, 0] + grit, 0.0, 255.0)
    arr[:, :, 1] = np.clip(arr[:, :, 1] + grit * 0.92, 0.0, 255.0)
    arr[:, :, 2] = np.clip(arr[:, :, 2] + grit * 0.84, 0.0, 255.0)

    out_img = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_img.save(out_path, "PNG")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate SpaceGame 2048x2048 Sci-Fi UI & Signage Atlases.")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output decals directory.")
    parser.add_argument("--size", type=int, default=2048, help="Atlas pixel resolution (default: 2048).")
    args = parser.parse_args()

    t0 = time.time()
    ui_path = generate_ui_screens_atlas(args.out_dir / "ui_screens_atlas.png", size=args.size)
    t1 = time.time()
    sign_path = generate_scifi_signage_atlas(args.out_dir / "scifi_signage_atlas.png", size=args.size)
    t2 = time.time()

    print(f"[generate_scifi_ui_decals] Generated {ui_path} ({ui_path.stat().st_size:,} bytes) in {t1 - t0:.2f}s")
    print(f"[generate_scifi_ui_decals] Generated {sign_path} ({sign_path.stat().st_size:,} bytes) in {t2 - t1:.2f}s")


if __name__ == "__main__":
    main()
