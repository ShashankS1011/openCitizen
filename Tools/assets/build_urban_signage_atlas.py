#!/usr/bin/env python3
"""Generates SpaceGame's dedicated 2048x2048 Urban, Civic, Retail & Transit Signage Atlas.

Pure Python (Pillow + NumPy — runs locally in ~2 seconds, zero Blender dependency).

Output:
  SourceAssets/pbr_library/ui_decals/urban_storefront_signage_atlas.png

Layout (2048x2048 RGBA, 20 bespoke high-contrast urban signs with zero industrial bleed):
  - Top 8 rows x 2 columns (16 wide 1000x190 storefront/civic/transit fascia signs)
  - Bottom row (4 specialty signs: 2 compact neon alley blades + 2 large wayfinding/menu boards)

Usage:
  python3 Tools/assets/build_urban_signage_atlas.py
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
DEFAULT_OUT_PATH = (
    PROJECT / "SourceAssets" / "pbr_library" / "ui_decals" / "urban_storefront_signage_atlas.png"
)


# ---------------------------------------------------------------------------
# Exact Pixel-Accurate Region Registry (2048x2048 top-down pixel rects)
# ---------------------------------------------------------------------------
def _grid_rect(col: int, row: int) -> tuple[int, int, int, int]:
    """2 columns x 8 rows of crisp 1000x190 horizontal fascia plates."""
    x0 = 16 if col == 0 else 1032
    y0 = 12 + row * 206
    return (x0, y0, x0 + 1000, y0 + 190)


URBAN_SIGNAGE_PX_RECTS: dict[str, tuple[int, int, int, int]] = {
    # Row 0
    "noodle_ramen":        _grid_rect(0, 0),
    "meridian_cafe":       _grid_rect(1, 0),
    # Row 1
    "grand_bazaar":        _grid_rect(0, 1),
    "concord_security":    _grid_rect(1, 1),
    # Row 2
    "civic_archive":       _grid_rect(0, 2),
    "maglev_line_02":      _grid_rect(1, 2),
    # Row 3
    "tram_concourse":      _grid_rect(0, 3),
    "starport_lounge":     _grid_rect(1, 3),
    # Row 4
    "blackmarket_salvage": _grid_rect(0, 4),
    "emerald_terrace":     _grid_rect(1, 4),
    # Row 5
    "harbor_guild":        _grid_rect(0, 5),
    "embassy_pavilion":    _grid_rect(1, 5),
    # Row 6
    "apartments_01_24":    _grid_rect(0, 6),
    "med_clinic":          _grid_rect(1, 6),
    # Row 7
    "optics_cybernetics":  _grid_rect(0, 7),
    "skybridge_galleria":  _grid_rect(1, 7),
    # Row 8 (Bottom specialty row: Y = 1676..2034, height = 358px)
    "blade_ramen_24h":      (16,   1676, 356,  2034),
    "blade_salvage_mods":   (372,  1676, 712,  2034),
    "express_transit_lvl2": (728,  1676, 1372, 2034),
    "cafe_menu_pastry":     (1388, 1676, 2032, 2034),
}


def get_urban_signage_uv(region_key: str) -> tuple[float, float, float, float]:
    """Returns (u0, v0, u1, v1) in Blender UV space (V=0 bottom) for urban_storefront_signage_atlas.png."""
    x0, y0, x1, y1 = URBAN_SIGNAGE_PX_RECTS.get(region_key, URBAN_SIGNAGE_PX_RECTS["skybridge_galleria"])
    s = 2048.0
    pad = 2.0
    return ((x0 + pad) / s, 1.0 - (y1 - pad) / s, (x1 - pad) / s, 1.0 - (y0 + pad) / s)


# ---------------------------------------------------------------------------
# Typography & Weathering Helpers
# ---------------------------------------------------------------------------
_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}

FONT_CANDIDATES: dict[str, list[str]] = {
    "din_cond": [
        "/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf",
        "/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ],
    "din_bold": [
        "/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf",
        "/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf",
        "/System/Library/Fonts/HelveticaNeue.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ],
    "serif_bold": [
        "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
        "/System/Library/Fonts/Supplemental/Baskerville.ttc",
        "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    ],
    "mono_bold": [
        "/Library/Fonts/DejaVuSansMono-Bold.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/SFNSMono.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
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


def _fit_font(
    draw: ImageDraw.ImageDraw,
    text: str,
    family: str,
    max_size: int,
    max_w: float,
    min_size: int = 18,
):
    for sz in range(max_size, min_size - 1, -2):
        f = get_font(family, sz)
        bb = draw.textbbox((0, 0), text, font=f)
        if (bb[2] - bb[0]) <= max_w:
            return f
    return get_font(family, min_size)


def _draw_centered(draw: ImageDraw.ImageDraw, cx: float, cy: float, text: str, font, fill) -> None:
    bb = draw.textbbox((0, 0), text, font=font)
    tw = bb[2] - bb[0]
    th = bb[3] - bb[1]
    draw.text((cx - tw * 0.5 - bb[0], cy - th * 0.5 - bb[1]), text, font=font, fill=fill)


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


# ---------------------------------------------------------------------------
# Bespoke Neighborhood Icon Badges (16 Urban/Civic/Retail/Transit Emblems)
# ---------------------------------------------------------------------------
def _draw_badge(
    draw: ImageDraw.ImageDraw,
    icon: str,
    cx: int,
    cy: int,
    primary: tuple[int, int, int, int],
    accent: tuple[int, int, int, int],
    bg: tuple[int, int, int, int],
) -> None:
    if icon == "ramen":
        # Glowing steaming noodle bowl + chopsticks
        draw.chord([cx - 46, cy - 12, cx + 46, cy + 52], 0, 180, fill=accent, outline=primary, width=4)
        draw.rectangle([cx - 24, cy + 44, cx + 24, cy + 54], fill=primary)
        draw.line([(cx - 46, cy + 16), (cx + 46, cy + 16)], fill=primary, width=4)
        # Chopsticks
        draw.line([(cx - 8, cy - 6), (cx + 46, cy - 38)], fill=primary, width=5)
        draw.line([(cx + 6, cy + 2), (cx + 50, cy - 22)], fill=primary, width=5)
        # 3 rising steam waves
        for sx in (-22, -4, 14):
            draw.arc([cx + sx - 8, cy - 48, cx + sx + 8, cy - 16], 250, 110, fill=accent, width=4)
    elif icon == "coffee":
        # Artisan espresso cup & saucer + rising aroma curls
        draw.rectangle([cx - 32, cy - 8, cx + 22, cy + 36], fill=accent, outline=primary, width=4)
        draw.arc([cx + 12, cy - 2, cx + 40, cy + 26], 270, 90, fill=primary, width=5)
        draw.rectangle([cx - 44, cy + 38, cx + 38, cy + 46], fill=primary)
        for sx in (-16, -2, 12):
            draw.line([(cx + sx, cy - 18), (cx + sx + 5, cy - 32), (cx + sx - 2, cy - 46)], fill=primary, width=4)
    elif icon == "bazaar":
        # Scalloped market arch & spice dome
        draw.polygon([(cx, cy - 48), (cx + 42, cy - 12), (cx - 42, cy - 12)], fill=accent, outline=primary, width=4)
        draw.rectangle([cx - 40, cy - 12, cx + 40, cy + 44], fill=bg, outline=accent, width=4)
        draw.chord([cx - 22, cy + 4, cx + 22, cy + 48], 180, 360, fill=primary)
        draw.rectangle([cx - 22, cy + 24, cx + 22, cy + 44], fill=primary)
    elif icon == "shield":
        # Concord Security hex badge & 5-point star crest
        pts = [
            (cx, cy - 50), (cx + 42, cy - 28), (cx + 38, cy + 16),
            (cx, cy + 50), (cx - 38, cy + 16), (cx - 42, cy - 28),
        ]
        draw.polygon(pts, fill=(14, 42, 82, 255), outline=accent, width=5)
        star = []
        for k in range(10):
            r = 24 if k % 2 == 0 else 10
            a = math.radians(-90 + k * 36)
            star.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        draw.polygon(star, fill=primary)
    elif icon == "archive":
        # Holographic optical data-crystal monolith & concentric archive rings
        draw.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], outline=(accent[0], accent[1], accent[2], 160), width=3)
        draw.polygon([(cx, cy - 46), (cx + 28, cy - 10), (cx, cy + 36), (cx - 28, cy - 10)], fill=accent, outline=primary, width=4)
        draw.line([(cx, cy - 42), (cx, cy + 32)], fill=bg, width=3)
        draw.rectangle([cx - 34, cy + 36, cx + 34, cy + 46], fill=primary)
    elif icon == "maglev":
        # Sleek bullet-nose maglev silhouette + cyan guideway rail
        nose = [(cx - 46, cy + 14), (cx - 46, cy - 24), (cx + 12, cy - 24), (cx + 48, cy + 2), (cx + 42, cy + 14)]
        draw.polygon(nose, fill=primary, outline=accent, width=4)
        draw.polygon([(cx + 2, cy - 16), (cx + 28, cy - 2), (cx + 2, cy - 2)], fill=bg)
        draw.rectangle([cx - 38, cy - 14, cx - 8, cy - 2], fill=bg)
        draw.rectangle([cx - 48, cy + 24, cx + 48, cy + 34], fill=accent)
        draw.rectangle([cx - 36, cy + 40, cx + 36, cy + 46], fill=primary)
    elif icon == "tram":
        # Streamlined front-view articulated street tram + pantograph diamond
        draw.rounded_rectangle([cx - 34, cy - 24, cx + 34, cy + 36], radius=12, fill=accent, outline=primary, width=4)
        draw.rectangle([cx - 24, cy - 14, cx + 24, cy + 8], fill=bg, outline=primary, width=3)
        draw.ellipse([cx - 26, cy + 16, cx - 14, cy + 28], fill=primary)
        draw.ellipse([cx + 14, cy + 16, cx + 26, cy + 28], fill=primary)
        # Overhead power pantograph + tracks
        draw.line([(cx - 18, cy - 46), (cx + 18, cy - 46)], fill=primary, width=4)
        draw.line([(cx, cy - 24), (cx - 12, cy - 36), (cx, cy - 46), (cx + 12, cy - 36), (cx, cy - 24)], fill=primary, width=3)
        draw.line([(cx - 24, cy + 38), (cx - 34, cy + 52)], fill=primary, width=4)
        draw.line([(cx + 24, cy + 38), (cx + 34, cy + 52)], fill=primary, width=4)
    elif icon == "starport":
        # Orbital crescent + sweeping departure wing
        draw.arc([cx - 44, cy - 44, cx + 44, cy + 44], 150, 35, fill=accent, width=5)
        draw.polygon([(cx - 38, cy + 20), (cx + 42, cy - 30), (cx + 12, cy + 12), (cx + 22, cy + 28), (cx - 4, cy + 14)], fill=primary)
        draw.ellipse([cx - 36, cy - 32, cx - 22, cy - 18], fill=accent)
    elif icon == "salvage":
        # Crossed heavy spanner & lightning bolt inside broken stencil frame
        draw.rectangle([cx - 44, cy - 44, cx + 44, cy + 44], outline=accent, width=5)
        draw.line([(cx - 32, cy + 32), (cx + 32, cy - 32)], fill=primary, width=10)
        draw.ellipse([cx - 40, cy + 20, cx - 18, cy + 42], fill=bg, outline=primary, width=5)
        draw.ellipse([cx + 18, cy - 42, cx + 40, cy - 20], fill=bg, outline=primary, width=5)
        bolt = [(cx - 4, cy - 34), (cx - 24, cy + 4), (cx - 4, cy + 4), (cx - 12, cy + 36), (cx + 22, cy - 4), (cx + 4, cy - 4)]
        draw.polygon(bolt, fill=accent)
    elif icon == "terrace":
        # Futuristic cantilevered hillside terrace habitats + alpine spire
        draw.polygon([(cx - 42, cy + 40), (cx - 22, cy - 38), (cx - 2, cy + 40)], fill=accent)
        draw.polygon([(cx - 2, cy + 40), (cx - 2, cy + 12), (cx + 44, cy + 12), (cx + 38, cy + 40)], fill=primary)
        draw.polygon([(cx + 6, cy + 8), (cx + 6, cy - 14), (cx + 46, cy - 14), (cx + 40, cy + 8)], fill=primary)
        draw.polygon([(cx + 14, cy - 18), (cx + 14, cy - 38), (cx + 46, cy - 38), (cx + 42, cy - 18)], fill=accent)
    elif icon == "harbor":
        # Sci-Fi hydro-port crane gantry & sleek hydrofoil hull crest
        draw.polygon([(cx - 44, cy + 16), (cx + 44, cy + 16), (cx + 30, cy + 36), (cx - 34, cy + 36)], fill=primary)
        draw.line([(cx - 46, cy + 44), (cx + 46, cy + 44)], fill=accent, width=4)
        # Cantilevered hydro-gantry crane arm
        draw.polygon([(cx - 28, cy + 16), (cx - 16, cy - 40), (cx - 6, cy - 40), (cx - 12, cy + 16)], fill=accent)
        draw.polygon([(cx - 34, cy - 36), (cx + 42, cy - 36), (cx + 34, cy - 24), (cx - 34, cy - 24)], fill=primary)
        draw.line([(cx + 20, cy - 24), (cx + 20, cy + 2)], fill=accent, width=4)
        draw.rectangle([cx + 8, cy + 2, cx + 32, cy + 12], fill=accent)
    elif icon == "embassy":
        # High-society Concord gilded armillary astrolabe crest
        draw.ellipse([cx - 44, cy - 44, cx + 44, cy + 44], outline=accent, width=5)
        draw.ellipse([cx - 44, cy - 18, cx + 44, cy + 18], outline=primary, width=4)
        draw.ellipse([cx - 18, cy - 44, cx + 18, cy + 44], outline=primary, width=4)
        draw.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=accent)
    elif icon == "apartments":
        # Clean modernist residential tower grid + warm lit window dots
        draw.rectangle([cx - 34, cy - 44, cx + 34, cy + 44], fill=bg, outline=primary, width=5)
        for ry in (-30, -8, 14):
            for rx in (-20, 4):
                col = accent if (rx + ry) % 3 == 0 else primary
                draw.rectangle([cx + rx, cy + ry, cx + rx + 16, cy + ry + 14], fill=col)
    elif icon == "medical":
        # High-contrast biomedical emblem cross inside clean circle
        draw.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], fill=(10, 52, 54, 255), outline=accent, width=5)
        draw.rectangle([cx - 13, cy - 32, cx + 13, cy + 32], fill=accent)
        draw.rectangle([cx - 32, cy - 13, cx + 32, cy + 13], fill=accent)
        draw.rectangle([cx - 6, cy - 22, cx + 6, cy + 22], fill=primary)
        draw.rectangle([cx - 22, cy - 6, cx + 22, cy + 6], fill=primary)
    elif icon == "optics":
        # Cybernetic iris + targeting reticle
        draw.polygon([(cx - 46, cy), (cx - 18, cy - 26), (cx + 18, cy - 26), (cx + 46, cy), (cx + 18, cy + 26), (cx - 18, cy + 26)], outline=accent, width=5, fill=bg)
        draw.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], outline=primary, width=5)
        draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=accent)
        for deg in (0, 90, 180, 270):
            a = math.radians(deg)
            draw.line([(cx + 26 * math.cos(a), cy + 26 * math.sin(a)), (cx + 42 * math.cos(a), cy + 42 * math.sin(a))], fill=primary, width=3)
    else:  # skybridge
        # Sweeping arched skybridge span & piers
        draw.rectangle([cx - 46, cy - 10, cx + 46, cy + 2], fill=primary)
        draw.arc([cx - 42, cy - 38, cx + 42, cy + 18], 180, 360, fill=accent, width=6)
        draw.rectangle([cx - 42, cy + 2, cx - 28, cy + 42], fill=accent)
        draw.rectangle([cx + 28, cy + 2, cx + 42, cy + 42], fill=accent)
        draw.arc([cx - 26, cy + 4, cx + 26, cy + 42], 180, 360, fill=primary, width=4)


# ---------------------------------------------------------------------------
# Wide Horizontal Fascia Plate Renderer (1000 x 190 px)
# ---------------------------------------------------------------------------
def _draw_urban_fascia(
    draw: ImageDraw.ImageDraw,
    rect: tuple[int, int, int, int],
    *,
    title: str,
    subtitle: str,
    code: str,
    primary: tuple[int, int, int, int],
    accent: tuple[int, int, int, int],
    bg: tuple[int, int, int, int],
    icon: str,
    style: str = "modern",
    font_family: str = "din_cond",
) -> None:
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    pad = 10

    if style == "neon":
        # Rounded dark neon-lit metal housing with vivid double glowing border
        draw.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=bg, outline=accent, width=6)
        draw.rounded_rectangle([x0 + pad, y0 + pad, x1 - pad, y1 - pad], radius=12, outline=primary, width=2)
    elif style == "luxury":
        # Opulent chamfered architectural marble/brass plaque with gilded corner medallions
        ch = 16
        poly = [
            (x0 + ch, y0), (x1 - ch, y0), (x1, y0 + ch), (x1, y1 - ch),
            (x1 - ch, y1), (x0 + ch, y1), (x0, y1 - ch), (x0, y0 + ch),
        ]
        draw.polygon(poly, fill=bg, outline=accent, width=5)
        draw.rectangle([x0 + 14, y0 + 14, x1 - 14, y1 - 14], outline=accent, width=2)
        draw.rectangle([x0 + 20, y0 + 20, x1 - 20, y1 - 20], outline=(accent[0], accent[1], accent[2], 130), width=1)
    elif style == "transit":
        # Clean aerospace directional header bar + crisp left color tab
        draw.rectangle([x0, y0, x1, y1], fill=bg, outline=accent, width=5)
        draw.rectangle([x0, y0, x0 + 22, y1], fill=accent)
        draw.rectangle([x0 + 22, y0 + 8, x1 - 8, y0 + 18], fill=accent)
        draw.rectangle([x0 + 22, y1 - 18, x1 - 8, y1 - 8], fill=accent)
    elif style == "warm_craft":
        # Artisanal cafe / neighborhood timber-and-brass framed fascia
        draw.rounded_rectangle([x0, y0, x1, y1], radius=14, fill=bg, outline=accent, width=5)
        draw.rounded_rectangle([x0 + 12, y0 + 12, x1 - 12, y1 - 12], radius=8, outline=accent, width=2)
    else:  # modern civic / retail
        ch = 14
        poly = [
            (x0 + ch, y0), (x1 - ch, y0), (x1, y0 + ch), (x1, y1 - ch),
            (x1 - ch, y1), (x0 + ch, y1), (x0, y1 - ch), (x0, y0 + ch),
        ]
        draw.polygon(poly, fill=bg, outline=accent, width=5)
        draw.rectangle([x0 + 16, y0 + 14, x1 - 16, y0 + 22], fill=accent)
        draw.rectangle([x0 + 16, y1 - 22, x1 - 16, y1 - 14], fill=accent)

    # Left icon badge + crisp divider
    icx = x0 + 96
    icy = (y0 + y1) // 2
    _draw_badge(draw, icon, icx, icy, primary, accent, bg)
    div_x = x0 + 164
    draw.line([(div_x, y0 + 26), (div_x, y1 - 26)], fill=(accent[0], accent[1], accent[2], 185), width=3)

    # Right district code pill
    code_w = 104
    cx0 = x1 - code_w - 20
    cy0 = y0 + 28
    cx1 = x1 - 20
    cy1 = y0 + 62
    draw.rounded_rectangle([cx0, cy0, cx1, cy1], radius=6, fill=bg, outline=accent, width=2)
    _draw_centered(draw, (cx0 + cx1) * 0.5, (cy0 + cy1) * 0.5, code, get_font("mono_bold", 17), accent)

    # Auto-fitted bold main title + crisp subtitle (NEVER clips or overflows!)
    text_left = div_x + 22
    text_right = cx0 - 16
    tx_mid = (text_left + text_right) * 0.5
    avail_w = text_right - text_left

    max_title_sz = 82 if font_family == "din_cond" else 62
    f_title = _fit_font(draw, title, font_family, max_title_sz, avail_w, min_size=34)
    _draw_centered(draw, tx_mid, y0 + h * 0.42, title, f_title, primary)

    f_sub = _fit_font(draw, subtitle, "mono_bold", 23, avail_w + 80, min_size=14)
    _draw_centered(draw, (div_x + x1 - 24) * 0.5, y0 + h * 0.77, subtitle, f_sub, accent)


# ---------------------------------------------------------------------------
# Bottom Specialty Row (2 Stacked Neon Blades + 2 Wide Wayfinding/Menu Boards)
# ---------------------------------------------------------------------------
def _draw_neon_blade(
    draw: ImageDraw.ImageDraw,
    rect: tuple[int, int, int, int],
    *,
    lines: list[str],
    tag: str,
    primary: tuple[int, int, int, int],
    accent: tuple[int, int, int, int],
    bg: tuple[int, int, int, int],
) -> None:
    x0, y0, x1, y1 = rect
    cx = (x0 + x1) * 0.5
    w, h = x1 - x0, y1 - y0
    draw.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=bg, outline=accent, width=8)
    draw.rounded_rectangle([x0 + 14, y0 + 14, x1 - 14, y1 - 14], radius=14, outline=primary, width=3)

    # Top glowing status bar pill
    draw.rounded_rectangle([x0 + 34, y0 + 28, x1 - 34, y0 + 74], radius=8, fill=accent)
    _draw_centered(draw, cx, y0 + 51, tag, get_font("din_bold", 30), bg)

    # Stacked giant legible neon words
    y_start = y0 + 126
    step = (y1 - 44 - y_start) / max(1, len(lines))
    for i, ln in enumerate(lines):
        col = primary if i % 2 == 0 else accent
        f = _fit_font(draw, ln, "din_cond", 86, w - 56, min_size=36)
        _draw_centered(draw, cx, y_start + (i + 0.42) * step, ln, f, col)

    # Bottom neon corner tubes
    draw.rectangle([x0 + 34, y1 - 34, x1 - 34, y1 - 24], fill=accent)


def _draw_express_transit_board(draw: ImageDraw.ImageDraw, rect: tuple[int, int, int, int]) -> None:
    x0, y0, x1, y1 = rect
    cx = (x0 + x1) * 0.5
    bg = (10, 22, 34, 255)
    cyan = (48, 226, 252, 255)
    amber = (252, 180, 44, 255)
    white = (242, 248, 254, 255)

    draw.rectangle([x0, y0, x1, y1], fill=bg, outline=cyan, width=6)
    draw.rectangle([x0 + 14, y0 + 14, x1 - 14, y0 + 78], fill=(16, 48, 72, 255))
    draw.rectangle([x0 + 14, y0 + 14, x0 + 34, y0 + 78], fill=cyan)
    _draw_centered(draw, cx + 10, y0 + 46, "EXPRESS TRANSIT // LEVEL 2", get_font("din_cond", 56), white)

    # Line 02 Maglev Row
    r1y = y0 + 104
    draw.rounded_rectangle([x0 + 26, r1y, x0 + 132, r1y + 82], radius=10, fill=cyan)
    _draw_centered(draw, x0 + 79, r1y + 41, "M-02", get_font("din_bold", 42), bg)
    draw.text((x0 + 152, r1y + 6), "MAGLEV EXPRESS", font=get_font("din_cond", 48), fill=white)
    draw.text((x0 + 152, r1y + 54), "PLATFORM B  //  EVERY 3 MIN", font=get_font("mono_bold", 20), fill=cyan)

    # Tram Line Row
    r2y = y0 + 204
    draw.rounded_rectangle([x0 + 26, r2y, x0 + 132, r2y + 82], radius=10, fill=amber)
    _draw_centered(draw, x0 + 79, r2y + 41, "T-01", get_font("din_bold", 42), bg)
    draw.text((x0 + 152, r2y + 6), "STREET TRAM CONCOURSE", font=get_font("din_cond", 46), fill=white)
    draw.text((x0 + 152, r2y + 54), "LOWER LEVEL Z=0  //  BOARDING", font=get_font("mono_bold", 20), fill=amber)

    # Bottom glowing chevron guide strip
    by0, by1 = y1 - 56, y1 - 16
    draw.rectangle([x0 + 16, by0, x1 - 16, by1], fill=(14, 34, 52, 255))
    mid_y = (by0 + by1) // 2
    for sx in range(x0 + 34, x1 - 64, 56):
        col = cyan if ((sx - x0) // 56) % 2 == 0 else amber
        draw.polygon([(sx, by0 + 6), (sx + 20, by0 + 6), (sx + 34, mid_y), (sx + 20, by1 - 6), (sx, by1 - 6), (sx + 14, mid_y)], fill=col)


def _draw_cafe_menu_board(draw: ImageDraw.ImageDraw, rect: tuple[int, int, int, int]) -> None:
    x0, y0, x1, y1 = rect
    cx = (x0 + x1) * 0.5
    bg = (16, 20, 26, 255)
    cream = (248, 240, 224, 255)
    gold = (240, 186, 86, 255)
    cyan = (84, 222, 240, 255)

    draw.rectangle([x0, y0, x1, y1], fill=bg, outline=gold, width=6)
    draw.rectangle([x0 + 14, y0 + 14, x1 - 14, y1 - 14], outline=(gold[0], gold[1], gold[2], 150), width=2)
    draw.rectangle([x0 + 16, y0 + 16, x1 - 16, y0 + 82], fill=(28, 32, 40, 255))
    draw.rectangle([x0 + 16, y0 + 16, x0 + 32, y0 + 82], fill=gold)

    _draw_centered(draw, cx + 6, y0 + 50, "MERIDIAN CAFE // MENU", get_font("din_cond", 54), gold)
    draw.line([(x0 + 36, y0 + 84), (x1 - 36, y0 + 84)], fill=gold, width=2)

    items = [
        ("ARDEN SYNTH-ESPRESSO", "4 CR"),
        ("CHANDRILA SPICE LATTE","6 CR"),
        ("WARM GLAZED PASTRY",   "5 CR"),
        ("SOLAR HONEY BRIOCHE",  "7 CR"),
        ("VESPER GREEN TEA",     "5 CR"),
    ]
    f_item = get_font("mono_bold", 25)
    ry = y0 + 104
    for name, price in items:
        draw.text((x0 + 40, ry), name, font=f_item, fill=cream)
        bb = draw.textbbox((0, 0), price, font=f_item)
        pw = bb[2] - bb[0]
        draw.text((x1 - 40 - pw, ry), price, font=f_item, fill=gold)
        ry += 40

    draw.line([(x0 + 36, y1 - 54), (x1 - 36, y1 - 54)], fill=cyan, width=2)
    _draw_centered(draw, cx, y1 - 32, "STASIS-WARM PASTRIES // LEVEL 2 READING LOFT", get_font("mono_bold", 19), cyan)


# ---------------------------------------------------------------------------
# Master 2048x2048 Atlas Generator
# ---------------------------------------------------------------------------
def generate_urban_signage_atlas(out_path: Path = DEFAULT_OUT_PATH, size: int = 2048) -> Path:
    img = Image.new("RGBA", (size, size), (10, 12, 16, 255))
    draw = ImageDraw.Draw(img, "RGBA")

    fascia_specs: list[dict[str, Any]] = [
        # Row 0
        {
            "id": "noodle_ramen", "title": "NOODLE & RAMEN", "sub": "HOT BROTH // LATE NIGHT ALLEY BAR",
            "code": "RAM-24", "primary": (255, 244, 212, 255), "accent": (255, 72, 68, 255),
            "bg": (32, 10, 18, 255), "icon": "ramen", "style": "neon", "font": "din_cond",
        },
        {
            "id": "meridian_cafe", "title": "MERIDIAN CAFE & BAKERY", "sub": "SYNTH-ESPRESSO // WARM PATISSERIE",
            "code": "CAF-08", "primary": (252, 244, 226, 255), "accent": (238, 182, 82, 255),
            "bg": (24, 20, 22, 255), "icon": "coffee", "style": "modern", "font": "din_cond",
        },
        # Row 1
        {
            "id": "grand_bazaar", "title": "GRAND BAZAAR", "sub": "EXOTIC SPICES // TEXTILES // TRADE",
            "code": "MKT-01", "primary": (255, 242, 214, 255), "accent": (244, 158, 38, 255),
            "bg": (54, 20, 16, 255), "icon": "bazaar", "style": "modern", "font": "din_cond",
        },
        {
            "id": "concord_security", "title": "CONCORD SECURITY PRECINCT", "sub": "LAW ENFORCEMENT // SECTOR 04 HQ",
            "code": "SEC-04", "primary": (238, 248, 255, 255), "accent": (54, 206, 250, 255),
            "bg": (12, 26, 52, 255), "icon": "shield", "style": "modern", "font": "din_cond",
        },
        # Row 2
        {
            "id": "civic_archive", "title": "CIVIC DATA ARCHIVE", "sub": "OPTICAL MEMORY // HOLO-CRYSTAL VAULT",
            "code": "ARC-01", "primary": (248, 244, 228, 255), "accent": (224, 184, 102, 255),
            "bg": (14, 30, 42, 255), "icon": "archive", "style": "luxury", "font": "din_cond",
        },
        {
            "id": "maglev_line_02", "title": "MAGLEV LINE 02", "sub": "ELEVATED RAPID RAIL // EXPRESS DECK",
            "code": "MLV-02", "primary": (244, 252, 255, 255), "accent": (36, 222, 248, 255),
            "bg": (10, 34, 50, 255), "icon": "maglev", "style": "transit", "font": "din_cond",
        },
        # Row 3
        {
            "id": "tram_concourse", "title": "TRAM CONCOURSE", "sub": "STREET-LEVEL RAIL // PORT MERIDIAN",
            "code": "TRM-01", "primary": (252, 248, 238, 255), "accent": (250, 174, 34, 255),
            "bg": (22, 26, 32, 255), "icon": "tram", "style": "transit", "font": "din_cond",
        },
        {
            "id": "starport_lounge", "title": "STARPORT OBSERVATION LOUNGE", "sub": "DEPARTURES BAR // SKY BALCONY",
            "code": "PRT-09", "primary": (250, 244, 226, 255), "accent": (232, 188, 96, 255),
            "bg": (14, 24, 46, 255), "icon": "starport", "style": "luxury", "font": "din_cond",
        },
        # Row 4
        {
            "id": "blackmarket_salvage", "title": "BLACKMARKET SALVAGE", "sub": "ILLEGAL SHIP MODS // PARTS & LEDGER",
            "code": "BLK-99", "primary": (255, 234, 246, 255), "accent": (252, 54, 168, 255),
            "bg": (28, 12, 26, 255), "icon": "salvage", "style": "neon", "font": "din_cond",
        },
        {
            "id": "emerald_terrace", "title": "EMERALD TERRACE FLATS", "sub": "HILLSIDE HABITATS // ARDEN SECTOR",
            "code": "HAB-12", "primary": (244, 248, 236, 255), "accent": (118, 218, 148, 255),
            "bg": (16, 36, 30, 255), "icon": "terrace", "style": "modern", "font": "din_cond",
        },
        # Row 5
        {
            "id": "harbor_guild", "title": "HARBOR GUILD", "sub": "HYDRO-PORT OPS // CARGO & DRYDOCK",
            "code": "HRB-03", "primary": (242, 246, 248, 255), "accent": (238, 152, 54, 255),
            "bg": (16, 28, 40, 255), "icon": "harbor", "style": "modern", "font": "din_cond",
        },
        {
            "id": "embassy_pavilion", "title": "EMBASSY PAVILION", "sub": "CONCORD DIPLOMATIC COURT // OPERA",
            "code": "EMB-01", "primary": (252, 244, 222, 255), "accent": (236, 192, 92, 255),
            "bg": (16, 16, 20, 255), "icon": "embassy", "style": "luxury", "font": "din_cond",
        },
        # Row 6
        {
            "id": "apartments_01_24", "title": "APARTMENTS 01-24", "sub": "RESIDENT LOBBY // SUITES & BALCONIES",
            "code": "APT-24", "primary": (248, 244, 236, 255), "accent": (226, 178, 94, 255),
            "bg": (32, 36, 44, 255), "icon": "apartments", "style": "modern", "font": "din_cond",
        },
        {
            "id": "med_clinic", "title": "MED-CLINIC", "sub": "24H URGENT CARE // BIOMED TRIAGE",
            "code": "MED-02", "primary": (244, 255, 252, 255), "accent": (54, 238, 172, 255),
            "bg": (12, 40, 44, 255), "icon": "medical", "style": "modern", "font": "din_cond",
        },
        # Row 7
        {
            "id": "optics_cybernetics", "title": "OPTICS & CYBERNETICS", "sub": "AUGMENTS // SENSOR CALIBRATION LAB",
            "code": "CYB-07", "primary": (234, 250, 255, 255), "accent": (176, 108, 255, 255),
            "bg": (18, 14, 38, 255), "icon": "optics", "style": "neon", "font": "din_cond",
        },
        {
            "id": "skybridge_galleria", "title": "SKYBRIDGE GALLERIA", "sub": "TERRACED ARCADE // WALKWAY +8.5M",
            "code": "GAL-05", "primary": (252, 248, 238, 255), "accent": (62, 218, 244, 255),
            "bg": (28, 34, 44, 255), "icon": "skybridge", "style": "luxury", "font": "din_cond",
        },
    ]

    for spec in fascia_specs:
        _draw_urban_fascia(
            draw,
            URBAN_SIGNAGE_PX_RECTS[spec["id"]],
            title=spec["title"],
            subtitle=spec["sub"],
            code=spec["code"],
            primary=spec["primary"],
            accent=spec["accent"],
            bg=spec["bg"],
            icon=spec["icon"],
            style=spec["style"],
            font_family=spec["font"],
        )

    # Bottom Specialty Row (4 distinct vertical/wayfinding/menu plates)
    _draw_neon_blade(
        draw, URBAN_SIGNAGE_PX_RECTS["blade_ramen_24h"],
        lines=["RAMEN", "NOODLE", "BAR"], tag="OPEN 24H",
        primary=(255, 242, 198, 255), accent=(255, 62, 66, 255), bg=(32, 10, 16, 255),
    )
    _draw_neon_blade(
        draw, URBAN_SIGNAGE_PX_RECTS["blade_salvage_mods"],
        lines=["SALVAGE", "& SHIP", "MODS"], tag="CYBER",
        primary=(62, 238, 255, 255), accent=(255, 58, 174, 255), bg=(20, 10, 28, 255),
    )
    _draw_express_transit_board(draw, URBAN_SIGNAGE_PX_RECTS["express_transit_lvl2"])
    _draw_cafe_menu_board(draw, URBAN_SIGNAGE_PX_RECTS["cafe_menu_pastry"])

    # Subtle authentic brushed-plate grain + light edge patina (keeps typography razor-sharp!)
    arr = np.asarray(img, dtype=np.float32)
    n_fine = _fbm_2d(size, size, seed=303, octaves=3, base_grid=80)
    ys = np.arange(size, dtype=np.float32)
    scan = 0.96 + 0.04 * np.sin(ys * math.pi * 0.5)
    arr[:, :, :3] *= scan[:, None, None]
    grit = (n_fine - 0.5) * 10.0
    arr[:, :, 0] = np.clip(arr[:, :, 0] + grit, 0.0, 255.0)
    arr[:, :, 1] = np.clip(arr[:, :, 1] + grit * 0.95, 0.0, 255.0)
    arr[:, :, 2] = np.clip(arr[:, :, 2] + grit * 0.90, 0.0, 255.0)

    out_img = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_img.save(out_path, "PNG")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate SpaceGame 2048x2048 Urban Storefront Signage Atlas.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_PATH, help="Output PNG path.")
    args = parser.parse_args()
    t0 = time.time()
    p = generate_urban_signage_atlas(args.out)
    print(
        f"[build_urban_signage_atlas] Generated {p} ({p.stat().st_size:,} bytes, "
        f"{len(URBAN_SIGNAGE_PX_RECTS)} signs) in {time.time() - t0:.2f}s"
    )


if __name__ == "__main__":
    main()
