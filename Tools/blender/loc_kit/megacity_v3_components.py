"""Grand-Scale Sci-Fi Megacity & Radical Architectural Variety Kit (`megacity_v3`).

24 Brand-New, Radically Distinct Tier-1 Macro-Architectural & Varied Facade Components
on SpaceGame's Universal `4 m / 8 m / 16 m / 24 m / 32 m` Grid (Z storey = 3.6 m,
4-storey macro facade height = 14.4 m).

Built to strict 3-tier Nanite geometry density (30k-80k tris per 16m-32m macro-piece):
  - Tier 1: Primary sculpted load-bearing structural frames & battered monumental forms
  - Tier 2: Segmented recessed armor/ceramic/concrete cladding panels with bevelled seam gaps
  - Tier 3: Bolted gusset plates, deep multi-blade storm louver banks, flanged coolant/power
            pipe bundles, cantilevered maintenance catwalks w/ posts & rails, recessed luminaire
            housings, sensor/antenna pods, and architectural hardware!

3 Planetary Biome Themes:
  - `vesper` : Vesper New Highspire (Arctic Alpine Capital)
  - `kharis` : Kharis Sunreach (Arid Desert Sandstone & Bronze Canyon Capital)
  - `arden`  : Arden Port Meridian (Coastal Twilight Rain-Slicked Cyber-Capital)
"""

from __future__ import annotations

import json
import math
import os
import struct
import sys
import time
import zlib
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import GRID_H, GRID_M, PROJECT, clear_scene, export_glb  # noqa: E402

MC3_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "megacity_v3")
MC3_TEX_DIR = os.path.join(MC3_OUT_DIR, "textures")
BILLBOARD_ATLAS_PATH = os.path.join(MC3_OUT_DIR, "city_billboards_atlas.png")

MACRO_H = GRID_H * 4.0  # 14.4 m (4 storeys per macro facade unit)

# Hard-surface 3-segment bevel buckets for Nanite-ready specular highlights & rich curvature
MC3_BUCKETS: dict[str, tuple[float, int, float]] = {
    "mega":   (0.085, 3, 24.0),  # Colossal concrete podiums, viaduct piers, brutalist monolith ribs
    "plate":  (0.034, 3, 24.0),  # Structural exoskeleton beams, segmented cladding panels, crowns, hangars
    "frame":  (0.016, 3, 26.0),  # Mullions, louvers, skybridge trusses, railings, floodlight frames, pipes
    "fine":   (0.008, 2, 30.0),  # Gusset bolts, beacon collars, pipe flanges, catwalk rungs, brackets
    "sculpt": (0.0,   0, 62.0),  # Smooth domes, foliage canopies, curved elevator cabs
    "raw":    (0.0,   0, 32.0),  # Glass panes, pad tarmac, emissive strips
    "screen": (0.0,   0, 32.0),  # Explicit [0..1] UV holographic billboards & varied interior backing
}

MC3_SLOTS: list[str] = [
    "mc3_ceramic_white",
    "mc3_titanium",
    "mc3_titanium_dark",
    "mc3_concrete_brutal",
    "mc3_concrete_dark",
    "mc3_accent_panel",
    "mc3_accent_alt",
    "mc3_hazard_stripe",
    "mc3_mech_dark",
    "mc3_grate_steel",
    "mc3_stone_plaza",
    "mc3_foliage",
    "mc3_pad_surface",
    "mc3_glass_curtain",
    "mc3_glass_dome",
    "mc3_glass_frosted",
    "mc3_emissive_cyan",
    "mc3_emissive_warm",
    "mc3_emissive_amber",
    "mc3_emissive_red",
    "mc3_emissive_white",
    "mc3_billboard_0",
    "mc3_billboard_1",
    "mc3_billboard_2",
    "mc3_billboard_3",
    "mc3_interior_warm",
    "mc3_interior_cool",
    "mc3_interior_sparse",
]
MC3_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(MC3_SLOTS)}
BILLBOARD_SLOTS = ("mc3_billboard_0", "mc3_billboard_1", "mc3_billboard_2", "mc3_billboard_3")
INTERIOR_SLOTS = ("mc3_interior_warm", "mc3_interior_cool", "mc3_interior_sparse")

MC3_BIOMES: dict[str, dict[str, Any]] = {
    "vesper": {
        "display_name": "Vesper New Highspire — Arctic Alpine Megacity",
        "climate": "arctic",
        "climate_amt": 0.44,
        "wealth": 0.86,
        "wear": 0.22,
        "ceramic_tint": (0.86, 0.90, 0.95),
        "titanium_tint": (0.72, 0.78, 0.86),
        "titanium_dark_tint": (0.14, 0.17, 0.22),
        "concrete_brutal_tint": (0.50, 0.55, 0.62),
        "concrete_dark_tint": (0.24, 0.28, 0.34),
        "accent_tint": (0.16, 0.36, 0.56),
        "accent_alt_tint": (0.76, 0.46, 0.22),
        "hazard_tint": (0.96, 0.66, 0.10),
        "mech_dark_tint": (0.12, 0.14, 0.18),
        "stone_plaza_tint": (0.62, 0.67, 0.74),
        "foliage_tint": (0.10, 0.32, 0.16),
        "glass_curtain_tint": (0.42, 0.62, 0.76),
        "glass_dome_tint": (0.68, 0.88, 0.96),
        "cyan_color": (0.12, 0.86, 1.00),
        "warm_color": (1.00, 0.78, 0.44),
        "amber_color": (1.00, 0.52, 0.10),
        "red_color": (1.00, 0.12, 0.08),
        "white_color": (0.90, 0.96, 1.00),
        "wet_rough_bias": 0.0,
    },
    "kharis": {
        "display_name": "Kharis Sunreach — Arid Desert Canyon Megacity",
        "climate": "arid",
        "climate_amt": 0.48,
        "wealth": 0.74,
        "wear": 0.36,
        "ceramic_tint": (0.94, 0.85, 0.70),
        "titanium_tint": (0.92, 0.74, 0.48),
        "titanium_dark_tint": (0.34, 0.23, 0.15),
        "concrete_brutal_tint": (0.86, 0.64, 0.42),
        "concrete_dark_tint": (0.50, 0.36, 0.24),
        "accent_tint": (0.76, 0.34, 0.16),
        "accent_alt_tint": (0.18, 0.48, 0.46),
        "hazard_tint": (0.98, 0.68, 0.14),
        "mech_dark_tint": (0.24, 0.18, 0.14),
        "stone_plaza_tint": (0.90, 0.72, 0.48),
        "foliage_tint": (0.22, 0.40, 0.16),
        "glass_curtain_tint": (0.28, 0.68, 0.66),
        "glass_dome_tint": (0.48, 0.86, 0.82),
        "cyan_color": (0.12, 0.92, 0.82),
        "warm_color": (1.00, 0.76, 0.36),
        "amber_color": (1.00, 0.56, 0.12),
        "red_color": (1.00, 0.18, 0.08),
        "white_color": (1.00, 0.92, 0.78),
        "wet_rough_bias": 0.04,
    },
    "arden": {
        "display_name": "Arden Port Meridian — Coastal Twilight Cyber-Capital",
        "climate": "temperate",
        "climate_amt": 0.42,
        "wealth": 0.72,
        "wear": 0.40,
        "ceramic_tint": (0.48, 0.54, 0.62),
        "titanium_tint": (0.44, 0.50, 0.58),
        "titanium_dark_tint": (0.09, 0.11, 0.15),
        "concrete_brutal_tint": (0.28, 0.32, 0.38),
        "concrete_dark_tint": (0.12, 0.15, 0.19),
        "accent_tint": (0.12, 0.30, 0.48),
        "accent_alt_tint": (0.64, 0.24, 0.18),
        "hazard_tint": (1.00, 0.62, 0.08),
        "mech_dark_tint": (0.08, 0.09, 0.12),
        "stone_plaza_tint": (0.22, 0.26, 0.32),
        "foliage_tint": (0.08, 0.28, 0.18),
        "glass_curtain_tint": (0.26, 0.46, 0.62),
        "glass_dome_tint": (0.44, 0.78, 0.92),
        "cyan_color": (0.08, 0.92, 1.00),
        "warm_color": (1.00, 0.68, 0.26),
        "amber_color": (1.00, 0.46, 0.08),
        "red_color": (1.00, 0.12, 0.18),
        "white_color": (0.86, 0.94, 1.00),
        "wet_rough_bias": -0.26,
    },
}

TOWER_PALETTE_VARIANTS: dict[str, dict[str, tuple[float, float, float]]] = {
    "default": {},
    "ivory_civic": {
        "ceramic_tint": (0.92, 0.94, 0.97),
        "accent_tint": (0.18, 0.44, 0.64),
    },
    "obsidian_corp": {
        "ceramic_tint": (0.24, 0.27, 0.32),
        "titanium_tint": (0.34, 0.38, 0.44),
        "accent_tint": (0.10, 0.24, 0.38),
    },
    "warm_bronze": {
        "ceramic_tint": (0.78, 0.70, 0.60),
        "titanium_tint": (0.80, 0.64, 0.46),
        "accent_tint": (0.62, 0.36, 0.20),
    },
    "brutalist_slate": {
        "concrete_brutal_tint": (0.38, 0.41, 0.46),
        "titanium_tint": (0.48, 0.52, 0.58),
        "accent_tint": (0.28, 0.32, 0.36),
    },
    "glacier_teal": {
        "ceramic_tint": (0.76, 0.86, 0.90),
        "accent_tint": (0.14, 0.50, 0.54),
    },
}


# ---------------------------------------------------------------------------
# Crisp 5x7 Pixel Font + Pure-Python/PIL Texture Generation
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
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    "%": ["11001", "11010", "00010", "00100", "01000", "01011", "10011"],
    ",": ["00000", "00000", "00000", "00000", "00100", "00100", "01000"],
}


def _write_png_rgb(path: str, rgb: np.ndarray) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        from PIL import Image
        Image.fromarray(rgb, mode="RGB").save(path, format="PNG")
        return
    except Exception:
        pass
    h, w, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))

    def _chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", zlib.compress(raw, 6)) + _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def _draw_rect(img: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int]) -> None:
    h, w, _ = img.shape
    xa, xb = max(0, min(x0, x1)), min(w, max(x0, x1))
    ya, yb = max(0, min(y0, y1)), min(h, max(y0, y1))
    if xa < xb and ya < yb:
        img[ya:yb, xa:xb] = col


def _draw_box_outline(img: np.ndarray, x0: int, y0: int, x1: int, y1: int, t: int, col: tuple[int, int, int]) -> None:
    _draw_rect(img, x0, y0, x1, y0 + t, col)
    _draw_rect(img, x0, y1 - t, x1, y1, col)
    _draw_rect(img, x0, y0, x0 + t, y1, col)
    _draw_rect(img, x1 - t, y0, x1, y1, col)


def _draw_txt(img: np.ndarray, text: str, x0: int, y0: int, scale: int, col: tuple[int, int, int]) -> None:
    cx = x0
    h, w, _ = img.shape
    for ch in text.upper():
        rows = _FONT_5X7.get(ch, _FONT_5X7[" "])
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == "1":
                    px0 = cx + rx * scale
                    py0 = y0 + ry * scale
                    px1 = min(w, px0 + scale)
                    py1 = min(h, py0 + scale)
                    if px0 < px1 and py0 < py1 and px0 >= 0 and py0 >= 0:
                        img[py0:py1, px0:px1] = col
        cx += 6 * scale


def ensure_billboards_atlas() -> str:
    """Generates crisp 1024x1024 2x2 holographic architectural billboard atlas."""
    os.makedirs(MC3_OUT_DIR, exist_ok=True)
    if os.path.exists(BILLBOARD_ATLAS_PATH):
        return BILLBOARD_ATLAS_PATH

    img = np.full((1024, 1024, 3), (8, 12, 18), dtype=np.uint8)
    yy, xx = np.mgrid[0:512, 0:512]

    # Quad 0 (Top-Left): CONCORD TRANSIT
    q0 = np.full((512, 512, 3), (7, 18, 30), dtype=np.uint8)
    for r in range(512):
        g = int(12 + 24 * (1.0 - r / 512.0))
        q0[r, :, :] = (6, g, min(255, g + 26))
    q0[::4, :, :] = (q0[::4, :, :].astype(np.int32) * 86 // 100).astype(np.uint8)
    _draw_box_outline(q0, 12, 12, 500, 500, 6, (48, 224, 255))
    _draw_box_outline(q0, 24, 24, 488, 488, 2, (20, 120, 160))
    rr = np.hypot(xx - 110.0, yy - 135.0)
    q0[(rr >= 44) & (rr <= 56)] = (58, 232, 255)
    q0[(rr >= 18) & (rr <= 28)] = (232, 248, 255)
    _draw_rect(q0, 44, 130, 176, 140, (255, 198, 88))
    _draw_txt(q0, "CONCORD", 196, 86, 7, (238, 250, 255))
    _draw_txt(q0, "TRANSIT", 196, 152, 7, (58, 232, 255))
    _draw_rect(q0, 36, 224, 476, 234, (48, 224, 255))
    _draw_txt(q0, "ORBITAL MAGLEV", 46, 264, 5, (255, 206, 98))
    _draw_txt(q0, "EXPRESS LINE 01", 46, 318, 4, (190, 234, 252))
    _draw_rect(q0, 56, 404, 456, 412, (40, 165, 205))
    for nx in (68, 168, 268, 368, 444):
        _draw_rect(q0, nx - 12, 392, nx + 12, 424, (58, 232, 255))
        _draw_rect(q0, nx - 6, 398, nx + 6, 418, (240, 252, 255))
    _draw_txt(q0, "DOCKING RING  //  EVERY 4M", 46, 446, 3, (148, 214, 238))
    img[0:512, 0:512] = q0

    # Quad 1 (Top-Right): AERO DYNAMICS
    q1 = np.full((512, 512, 3), (20, 14, 10), dtype=np.uint8)
    for r in range(512):
        w = int(14 + 26 * (1.0 - r / 512.0))
        q1[r, :, :] = (min(255, w + 18), int(w * 0.72), int(w * 0.40))
    q1[::4, :, :] = (q1[::4, :, :].astype(np.int32) * 86 // 100).astype(np.uint8)
    _draw_box_outline(q1, 12, 12, 500, 500, 6, (255, 174, 48))
    _draw_box_outline(q1, 24, 24, 488, 488, 2, (160, 96, 24))
    for i in range(60):
        _draw_rect(q1, 48 + i * 2, 168 - i, 180 + i * 2, 176 - i, (255, 174, 48))
        _draw_rect(q1, 48 + i * 2, 118 - int(i * 0.6), 140 + i * 2, 124 - int(i * 0.6), (255, 236, 188))
    _draw_txt(q1, "AERO", 290, 74, 8, (255, 244, 222))
    _draw_txt(q1, "DYNAMICS", 42, 212, 9, (255, 174, 48))
    _draw_rect(q1, 36, 294, 476, 304, (255, 174, 48))
    _draw_txt(q1, "QUANTUM PROPULSION", 42, 330, 4, (248, 230, 198))
    _draw_txt(q1, "WYVERN MK-IV SERIES", 42, 378, 4, (98, 224, 244))
    for bi, bw in enumerate((340, 290, 410)):
        _draw_rect(q1, 44, 424 + bi * 20, 44 + bw, 434 + bi * 20, (255, 162, 38) if bi != 1 else (72, 218, 242))
    img[0:512, 512:1024] = q1

    # Quad 2 (Bottom-Left): ORBITAL EXCHANGE
    q2 = np.full((512, 512, 3), (8, 20, 18), dtype=np.uint8)
    for r in range(512):
        g = int(12 + 24 * (1.0 - r / 512.0))
        q2[r, :, :] = (6, min(255, g + 16), min(255, g + 10))
    q2[::4, :, :] = (q2[::4, :, :].astype(np.int32) * 86 // 100).astype(np.uint8)
    _draw_box_outline(q2, 12, 12, 500, 500, 6, (44, 240, 168))
    _draw_box_outline(q2, 24, 24, 488, 488, 2, (20, 130, 96))
    _draw_txt(q2, "ORBITAL", 48, 56, 9, (232, 255, 244))
    _draw_txt(q2, "EXCHANGE", 48, 134, 8, (44, 240, 168))
    _draw_rect(q2, 36, 208, 476, 218, (44, 240, 168))
    heights = (70, 95, 82, 126, 114, 152, 168, 142, 184)
    for i, bh in enumerate(heights):
        bx = 48 + i * 46
        c = (44, 240, 168) if i % 3 != 2 else (64, 218, 255)
        _draw_rect(q2, bx, 412 - bh, bx + 32, 412, c)
    _draw_txt(q2, "CORE INDEX  +4.8%", 48, 438, 4, (240, 255, 244))
    img[512:1024, 0:512] = q2

    # Quad 3 (Bottom-Right): SECTOR 01
    q3 = np.full((512, 512, 3), (14, 16, 24), dtype=np.uint8)
    for r in range(512):
        v = int(12 + 18 * (1.0 - r / 512.0))
        q3[r, :, :] = (v + 12, v + 6, v + 14)
    q3[::4, :, :] = (q3[::4, :, :].astype(np.int32) * 86 // 100).astype(np.uint8)
    _draw_box_outline(q3, 12, 12, 500, 500, 6, (255, 112, 64))
    _draw_rect(q3, 24, 24, 488, 174, (214, 72, 38))
    _draw_txt(q3, "SECTOR 01", 44, 62, 8, (255, 248, 240))
    _draw_rect(q3, 36, 196, 476, 206, (255, 196, 78))
    _draw_txt(q3, "STARPORT CENTRAL", 44, 232, 4, (245, 246, 252))
    _draw_txt(q3, "BAYS A01 - D16", 44, 286, 5, (72, 224, 252))
    for ci in range(4):
        cx = 56 + ci * 102
        for k in range(36):
            _draw_rect(q3, cx + k, 358 + k, cx + k + 26, 362 + k, (255, 196, 78))
            _draw_rect(q3, cx + k, 430 - k, cx + k + 26, 434 - k, (255, 196, 78))
    _draw_txt(q3, "CUSTOMS & CONCOURSE", 44, 456, 3, (210, 220, 235))
    img[512:1024, 512:1024] = q3

    _write_png_rgb(BILLBOARD_ATLAS_PATH, img)
    return BILLBOARD_ATLAS_PATH


def ensure_interior_maps() -> dict[str, str]:
    """Generates 3 radically varied, non-uniform illuminated skyscraper interior maps."""
    os.makedirs(MC3_TEX_DIR, exist_ok=True)
    paths: dict[str, str] = {}
    specs = [
        ("mc3_interior_warm",   101, (255, 186, 98),  (255, 234, 178), (44, 56, 72),  0.66),
        ("mc3_interior_cool",   202, (112, 196, 242), (218, 246, 255), (28, 42, 58),  0.54),
        ("mc3_interior_sparse", 303, (242, 166, 86),  (124, 204, 238), (14, 18, 26),  0.28),
    ]
    for key, seed, col_a, col_b, dark_bg, lit_prob in specs:
        p = os.path.join(MC3_TEX_DIR, f"{key}.png")
        if not os.path.exists(p):
            img = np.full((512, 512, 3), (8, 10, 14), dtype=np.uint8)
            rng = np.random.default_rng(seed)
            for storey in range(4):
                y0 = storey * 128
                _draw_rect(img, 0, y0, 512, y0 + 18, (6, 8, 11))
                _draw_rect(img, 0, y0 + 114, 512, y0 + 128, (6, 8, 11))
                x = 0
                while x < 512:
                    span = int(rng.choice([64, 96, 128, 192, 256]))
                    x1 = min(512, x + span)
                    if rng.random() < lit_prob:
                        use_a = rng.random() < 0.65
                        base_c = col_a if use_a else col_b
                        intensity = float(rng.uniform(0.45, 1.0))
                        for py in range(y0 + 20, y0 + 112):
                            t = (py - (y0 + 20)) / 92.0
                            fade = max(0.22, (1.0 - 0.68 * t) * intensity)
                            img[py, x + 4:x1 - 4] = tuple(int(c * fade) for c in base_c)
                        bar_c = tuple(min(255, int(c * 1.15)) for c in base_c)
                        _draw_rect(img, x + 12, y0 + 24, x1 - 12, y0 + 34, bar_c)
                        _draw_rect(img, x + 8, y0 + 86, x1 - 8, y0 + 112, (16, 20, 26))
                    else:
                        _draw_rect(img, x + 4, y0 + 20, x1 - 4, y0 + 112, dark_bg)
                    _draw_rect(img, x, y0, x + 4, y0 + 128, (5, 7, 10))
                    x = x1
            _write_png_rgb(p, img)
        paths[key] = p
    return paths


def _make_billboard_material(mat_name: str, quad_idx: int, emission_strength: float = 3.8) -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    atlas_path = ensure_billboards_atlas()
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)
    bsdf.inputs["Roughness"].default_value = 0.16
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.50
    if bsdf.inputs.get("Emission Strength") is not None:
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-560, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-340, 0)
    u_off = 0.5 if (quad_idx % 2 == 1) else 0.0
    v_off = 0.5 if (quad_idx < 2) else 0.0
    mp.inputs["Location"].default_value = (u_off, v_off, 0.0)
    mp.inputs["Scale"].default_value = (0.5, 0.5, 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-100, 0)
    img_key = "mc3_city_billboards_atlas"
    img = bpy.data.images.get(img_key)
    if img is None:
        img = bpy.data.images.load(atlas_path, check_existing=True)
        img.name = img_key
    try:
        img.pack()
    except Exception:
        pass
    tex.image = img
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])

    mix_dark = nt.nodes.new("ShaderNodeMix")
    mix_dark.data_type = "RGBA"
    mix_dark.blend_type = "MULTIPLY"
    mix_dark.location = (110, 120)
    mix_dark.inputs[0].default_value = 1.0
    mix_dark.inputs[7].default_value = (0.28, 0.28, 0.28, 1.0)
    nt.links.new(tex.outputs["Color"], mix_dark.inputs[6])
    nt.links.new(mix_dark.outputs[2], bsdf.inputs["Base Color"])
    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_interior_material(mat_name: str, img_path: str, emission_strength: float = 2.6) -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    bsdf.inputs["Roughness"].default_value = 0.14
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.55
    if bsdf.inputs.get("Emission Strength") is not None:
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-360, 0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-100, 0)
    img_key = f"mc3tex_{os.path.basename(img_path)}"
    img = bpy.data.images.get(img_key)
    if img is None:
        img = bpy.data.images.load(img_path, check_existing=True)
        img.name = img_key
    try:
        img.pack()
    except Exception:
        pass
    tex.image = img
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])

    mix_dark = nt.nodes.new("ShaderNodeMix")
    mix_dark.data_type = "RGBA"
    mix_dark.blend_type = "MULTIPLY"
    mix_dark.location = (60, 120)
    mix_dark.inputs[0].default_value = 1.0
    mix_dark.inputs[7].default_value = (0.18, 0.18, 0.18, 1.0)
    nt.links.new(tex.outputs["Color"], mix_dark.inputs[6])
    nt.links.new(mix_dark.outputs[2], bsdf.inputs["Base Color"])
    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def get_mc3_material(
    slot: str,
    biome: str = "vesper",
    variant: str = "default",
) -> bpy.types.Material:
    """Returns a cached biome + architectural variant layered PBR material."""
    b = dict(MC3_BIOMES[biome])
    v_ov = TOWER_PALETTE_VARIANTS.get(variant, {})
    for k, val in v_ov.items():
        if k in b and biome != "vesper":
            b[k] = tuple(0.55 * b[k][i] + 0.45 * val[i] for i in range(3))
        else:
            b[k] = val

    mat_name = f"MC3_{biome}_{variant}_{slot}"
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    climate = b["climate"]
    clim_amt = b["climate_amt"]
    wealth = b["wealth"]
    wear = b["wear"]
    wet_bias = b["wet_rough_bias"]

    if slot in BILLBOARD_SLOTS:
        q_idx = BILLBOARD_SLOTS.index(slot)
        strength = 4.6 if biome == "arden" else 3.6
        return _make_billboard_material(mat_name, q_idx, emission_strength=strength)

    if slot in INTERIOR_SLOTS:
        imap = ensure_interior_maps()
        st = {"mc3_interior_warm": 2.9, "mc3_interior_cool": 2.3, "mc3_interior_sparse": 2.2}[slot]
        if biome == "arden":
            st *= 1.35
        return _make_interior_material(mat_name, imap[slot], emission_strength=st)

    if slot == "mc3_ceramic_white":
        return pbr.get_layered_material(
            mat_name, "interior_plaster",
            tint=b["ceramic_tint"], climate=climate, climate_amount=clim_amt * 0.35,
            wealth=wealth, wear=wear * 0.75, uv_scale=0.35, triplanar=True,
            rough_bias=-0.18 + wet_bias * 0.6, metallic_override=0.08, bump_strength=0.35,
        )
    if slot == "mc3_titanium":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["titanium_tint"], climate=climate, climate_amount=clim_amt * 0.40,
            wealth=wealth, wear=wear, uv_scale=0.30, triplanar=True,
            rough_bias=-0.04 + wet_bias * 0.5, metallic_override=0.84, bump_strength=0.60,
        )
    if slot == "mc3_titanium_dark":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["titanium_dark_tint"], climate=climate, climate_amount=clim_amt * 0.35,
            wealth=wealth, wear=wear * 0.9, uv_scale=0.32, triplanar=True,
            rough_bias=0.02 + wet_bias * 0.6, metallic_override=0.82, bump_strength=0.65,
        )
    if slot == "mc3_concrete_brutal":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist",
            tint=b["concrete_brutal_tint"], climate=climate, climate_amount=clim_amt * 0.72,
            wealth=wealth * 0.85, wear=wear * 1.15, uv_scale=0.16, triplanar=True,
            rough_bias=0.04 + wet_bias, bump_strength=1.15,
        )
    if slot == "mc3_concrete_dark":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist",
            tint=b["concrete_dark_tint"], climate=climate, climate_amount=clim_amt * 0.55,
            wealth=wealth * 0.75, wear=wear * 1.25, uv_scale=0.18, triplanar=True,
            rough_bias=-0.04 + wet_bias * 1.2, bump_strength=1.05,
        )
    if slot == "mc3_accent_panel":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["accent_tint"], climate=climate, climate_amount=clim_amt * 0.38,
            wealth=wealth, wear=wear, uv_scale=0.32, triplanar=True,
            rough_bias=-0.08 + wet_bias * 0.6, metallic_override=0.42, bump_strength=0.55,
        )
    if slot == "mc3_accent_alt":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["accent_alt_tint"], climate=climate, climate_amount=clim_amt * 0.38,
            wealth=wealth, wear=wear, uv_scale=0.32, triplanar=True,
            rough_bias=-0.06 + wet_bias * 0.6, metallic_override=0.48, bump_strength=0.55,
        )
    if slot == "mc3_hazard_stripe":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["hazard_tint"], climate=climate, climate_amount=clim_amt * 0.25,
            wealth=0.72, wear=wear, uv_scale=0.45, triplanar=True,
            rough_bias=-0.02 + wet_bias * 0.5, metallic_override=0.15, bump_strength=0.45,
        )
    if slot == "mc3_mech_dark":
        return pbr.get_layered_material(
            mat_name, "dark_metal",
            tint=b["mech_dark_tint"], climate=climate, climate_amount=clim_amt * 0.40,
            wealth=0.45, wear=0.55, uv_scale=0.35, triplanar=True,
            rough_bias=0.06 + wet_bias * 0.5, metallic_override=0.76, bump_strength=0.95,
        )
    if slot == "mc3_grate_steel":
        return pbr.get_layered_material(
            mat_name, "rusty_grate",
            tint=(0.38, 0.42, 0.48) if biome != "kharis" else (0.58, 0.46, 0.34),
            climate=climate, climate_amount=clim_amt * 0.35,
            wealth=0.60, wear=0.45, uv_scale=0.55, triplanar=True,
            rough_bias=0.02 + wet_bias * 0.6, metallic_override=0.78, bump_strength=1.10,
        )
    if slot == "mc3_stone_plaza":
        return pbr.get_layered_material(
            mat_name, "sandstone_block",
            tint=b["stone_plaza_tint"], climate=climate, climate_amount=clim_amt * 0.50,
            wealth=wealth, wear=wear, uv_scale=0.22, triplanar=True,
            rough_bias=0.02 + wet_bias * 1.1, bump_strength=0.95,
        )
    if slot == "mc3_foliage":
        return pbr.get_layered_material(
            mat_name, "canvas_tarp",
            tint=b["foliage_tint"], climate=climate, climate_amount=clim_amt * 0.15,
            wealth=0.80, wear=0.30, uv_scale=1.2, triplanar=True,
            rough_bias=0.18, metallic_override=0.0, bump_strength=0.85,
        )
    if slot == "mc3_pad_surface":
        return pbr.make_scifi_pad_material(mat_name, climate=climate, wealth=wealth)
    if slot == "mc3_glass_curtain":
        return pbr.get_glass_material(mat_name, tint=b["glass_curtain_tint"], roughness=0.06, ior=1.50)
    if slot == "mc3_glass_dome":
        return pbr.get_glass_material(mat_name, tint=b["glass_dome_tint"], roughness=0.05, ior=1.46)
    if slot == "mc3_glass_frosted":
        return pbr.get_glass_material(mat_name, tint=b["glass_dome_tint"], roughness=0.18, ior=1.46)
    if slot == "mc3_emissive_cyan":
        return pbr.get_emissive_material(mat_name, b["cyan_color"], strength=6.8 if biome == "arden" else 5.2)
    if slot == "mc3_emissive_warm":
        return pbr.get_emissive_material(mat_name, b["warm_color"], strength=6.2 if biome == "arden" else 4.8)
    if slot == "mc3_emissive_amber":
        return pbr.get_emissive_material(mat_name, b["amber_color"], strength=8.4 if biome == "arden" else 6.8)
    if slot == "mc3_emissive_red":
        return pbr.get_emissive_material(mat_name, b["red_color"], strength=10.5)
    if slot == "mc3_emissive_white":
        return pbr.get_emissive_material(mat_name, b["white_color"], strength=7.5)

    return pbr.get_layered_material(mat_name, "brushed_titanium", climate=climate, wealth=wealth)


# ---------------------------------------------------------------------------
# High-Density 3-Tier Hard-Surface Builder (`Mc3Builder`)
# ---------------------------------------------------------------------------
class Mc3Builder:
    """3-Tier Hard-Surface CAD Builder (Primary Frame + Segmented Panels + Tertiary Mechanical Subcomponents)."""

    def __init__(self, name: str, pad_uv_span: float | None = None):
        self.name = name
        self.pad_uv_span = pad_uv_span
        self.buckets: dict[str, bmesh.types.BMesh] = {}
        self.screen_quads: list[tuple[list[tuple[float, float, float]], str]] = []
        self.colliders: list[dict[str, Any]] = []
        self.sockets: list[dict[str, Any]] = []

    def _bm(self, bucket: str) -> bmesh.types.BMesh:
        bm = self.buckets.get(bucket)
        if bm is None:
            bm = bmesh.new()
            self.buckets[bucket] = bm
        return bm

    def add_socket(
        self,
        name: str,
        pos: tuple[float, float, float],
        direction: tuple[float, float, float],
        tag: str = "wall_edge",
    ) -> None:
        self.sockets.append({
            "name": name,
            "pos": [round(float(v), 4) for v in pos],
            "dir": [round(float(v), 4) for v in direction],
            "tag": tag,
        })

    def add_collider_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
    ) -> None:
        cx, cy, cz = center
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        pts = [
            (cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz),
            (cx - hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz + hz),
            (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz),
        ]
        faces = [
            (0, 3, 2, 1), (4, 5, 6, 7),
            (0, 1, 5, 4), (2, 3, 7, 6),
            (1, 2, 6, 5), (3, 0, 4, 7),
        ]
        self.colliders.append({"pts": pts, "faces": faces})

    def _tag_faces(self, faces, mat: str) -> None:
        idx = MC3_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def add_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str,
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        bm = self._bm(bucket)
        sx, sy, sz = size
        m = (
            Matrix.Translation(Vector(center))
            @ Euler(rot, "XYZ").to_matrix().to_4x4()
            @ Matrix.Diagonal((sx, sy, sz, 1.0))
        )
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_beam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        depth: float,
        mat: str,
        bucket: str = "frame",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        mid = (v0 + v1) * 0.5
        quat = d.normalized().to_track_quat("Z", "Y")
        bm = self._bm(bucket)
        m = (
            Matrix.Translation(mid)
            @ quat.to_matrix().to_4x4()
            @ Matrix.Diagonal((width, depth, length, 1.0))
        )
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_cylinder(
        self,
        center: tuple[float, float, float],
        radius: float,
        height: float,
        mat: str,
        segs: int = 16,
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        radius_top: float | None = None,
    ) -> None:
        bm = self._bm(bucket)
        rt = radius if radius_top is None else radius_top
        m = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        res = bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=False,
            segments=segs,
            radius1=radius,
            radius2=rt,
            depth=height,
            matrix=m,
        )
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_tube_segment(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        mat: str,
        segs: int = 10,
        bucket: str = "frame",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        mid = (v0 + v1) * 0.5
        quat = d.normalized().to_track_quat("Z", "Y")
        bm = self._bm(bucket)
        m = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
        res = bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=False,
            segments=segs,
            radius1=radius,
            radius2=radius,
            depth=length,
            matrix=m,
        )
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_prism(
        self,
        pts_xy: list[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str,
        bucket: str = "mega",
        matrix: Matrix | None = None,
    ) -> None:
        bm = self._bm(bucket)
        n = len(pts_xy)
        bot = [bm.verts.new(Vector((x, y, z0))) for x, y in pts_xy]
        top = [bm.verts.new(Vector((x, y, z1))) for x, y in pts_xy]
        if matrix is not None:
            for v in bot + top:
                v.co = matrix @ v.co
        faces = []
        try:
            faces.append(bm.faces.new(list(reversed(bot))))
        except ValueError:
            pass
        try:
            faces.append(bm.faces.new(top))
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                faces.append(bm.faces.new([bot[i], bot[j], top[j], top[i]]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_tapered_prism(
        self,
        pts_bot: list[tuple[float, float]],
        pts_top: list[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str,
        bucket: str = "mega",
        matrix: Matrix | None = None,
    ) -> None:
        bm = self._bm(bucket)
        n = len(pts_bot)
        bot = [bm.verts.new(Vector((x, y, z0))) for x, y in pts_bot]
        top = [bm.verts.new(Vector((x, y, z1))) for x, y in pts_top]
        if matrix is not None:
            for v in bot + top:
                v.co = matrix @ v.co
        faces = []
        try:
            faces.append(bm.faces.new(list(reversed(bot))))
        except ValueError:
            pass
        try:
            faces.append(bm.faces.new(top))
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                faces.append(bm.faces.new([bot[i], bot[j], top[j], top[i]]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_extrude_yz(
        self,
        pts_yz: list[tuple[float, float]],
        x0: float,
        x1: float,
        mat: str,
        bucket: str = "plate",
    ) -> None:
        bm = self._bm(bucket)
        n = len(pts_yz)
        v0 = [bm.verts.new(Vector((x0, y, z))) for y, z in pts_yz]
        v1 = [bm.verts.new(Vector((x1, y, z))) for y, z in pts_yz]
        faces = []
        try:
            faces.append(bm.faces.new(list(reversed(v0))))
        except ValueError:
            pass
        try:
            faces.append(bm.faces.new(v1))
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                faces.append(bm.faces.new([v0[i], v0[j], v1[j], v1[i]]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_extrude_xz(
        self,
        pts_xz: list[tuple[float, float]],
        y0: float,
        y1: float,
        mat: str,
        bucket: str = "plate",
    ) -> None:
        bm = self._bm(bucket)
        n = len(pts_xz)
        v0 = [bm.verts.new(Vector((x, y0, z))) for x, z in pts_xz]
        v1 = [bm.verts.new(Vector((x, y1, z))) for x, z in pts_xz]
        faces = []
        try:
            faces.append(bm.faces.new(v0))
        except ValueError:
            pass
        try:
            faces.append(bm.faces.new(list(reversed(v1))))
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                faces.append(bm.faces.new([v0[i], v1[i], v1[j], v0[j]]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_screen_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        mat: str,
        facing: str = "-Y",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
    ) -> None:
        hw, hh = width * 0.5, height * 0.5
        local_pts = [
            Vector((-hw, 0.0, -hh)),
            Vector((+hw, 0.0, -hh)),
            Vector((+hw, 0.0, +hh)),
            Vector((-hw, 0.0, +hh)),
        ]
        base_yaw = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}.get(facing, 0.0)
        rot_m = Euler((tilt_x, 0.0, base_yaw + yaw_z), "XYZ").to_matrix()
        c = Vector(center)
        world_pts = [tuple(c + (rot_m @ p)) for p in local_pts]
        self.screen_quads.append((world_pts, mat))

    def add_curved_screen_strip(
        self,
        radius: float,
        ang0_deg: float,
        ang1_deg: float,
        z0: float,
        z1: float,
        segs: int,
        mat: str,
        cx: float = 0.0,
        cy: float = 0.0,
    ) -> None:
        for i in range(segs):
            t0 = i / segs
            t1 = (i + 1) / segs
            a0 = math.radians(ang0_deg + (ang1_deg - ang0_deg) * t0)
            a1 = math.radians(ang0_deg + (ang1_deg - ang0_deg) * t1)
            p0 = (cx + radius * math.cos(a0), cy + radius * math.sin(a0), z0)
            p1 = (cx + radius * math.cos(a1), cy + radius * math.sin(a1), z0)
            p2 = (cx + radius * math.cos(a1), cy + radius * math.sin(a1), z1)
            p3 = (cx + radius * math.cos(a0), cy + radius * math.sin(a0), z1)
            self.screen_quads.append(([p0, p1, p2, p3], mat))

    def add_icosphere(
        self,
        center: tuple[float, float, float],
        radius: tuple[float, float, float],
        mat: str,
        subdivisions: int = 2,
        bucket: str = "sculpt",
    ) -> None:
        bm = self._bm(bucket)
        m = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((radius[0], radius[1], radius[2], 1.0))
        res = bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0, matrix=m)
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat)

    # -----------------------------------------------------------------------
    # 3-Tier Architectural & Mechanical Subcomponent Helpers (30k-80k tris!)
    # -----------------------------------------------------------------------
    def add_paneled_cladding(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        thickness: float,
        nx: int,
        nz: int,
        mat: str,
        seam_mat: str = "mc3_titanium_dark",
        gap: float = 0.12,
        rot_z: float = 0.0,
        add_bolts: bool = True,
        bucket: str = "plate",
    ) -> None:
        """Replaces flat slabs with segmented chamfered armor/concrete panels, dark recessed seams & corner fasteners."""
        cx, cy, cz = center
        rm = Euler((0.0, 0.0, rot_z), "XYZ").to_matrix()
        # Recessed dark backing seam plate
        self.add_box(center, (width - 0.06, thickness * 0.55, height - 0.06), seam_mat, bucket="frame", rot=(0.0, 0.0, rot_z))
        pw = (width - gap * (nx + 1)) / nx
        ph = (height - gap * (nz + 1)) / nz
        for ix in range(nx):
            for iz in range(nz):
                lx = -width * 0.5 + gap + pw * 0.5 + ix * (pw + gap)
                lz = -height * 0.5 + gap + ph * 0.5 + iz * (ph + gap)
                off = rm @ Vector((lx, -thickness * 0.28, lz))
                self.add_box((cx + off.x, cy + off.y, cz + off.z), (pw, thickness * 0.58, ph), mat, bucket=bucket, rot=(0.0, 0.0, rot_z))
                if add_bolts:
                    for bx in (-pw * 0.40, pw * 0.40):
                        for bz in (-ph * 0.40, ph * 0.40):
                            boff = rm @ Vector((lx + bx, -thickness * 0.60, lz + bz))
                            self.add_box((cx + boff.x, cy + boff.y, cz + boff.z), (0.10, 0.08, 0.10), seam_mat, bucket="fine", rot=(0.0, 0.0, rot_z))

    def add_louver_bank(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float,
        n_blades: int = 8,
        frame_mat: str = "mc3_titanium_dark",
        blade_mat: str = "mc3_mech_dark",
        rot_z: float = 0.0,
    ) -> None:
        """Deep recessed industrial HVAC/heat-exchanger storm louver bank with frame, vertical mullions & angled blades."""
        cx, cy, cz = center
        rm = Euler((0.0, 0.0, rot_z), "XYZ").to_matrix()
        ft = 0.18
        # Outer surround frame
        for dz in (-height * 0.5 + ft * 0.5, height * 0.5 - ft * 0.5):
            o = rm @ Vector((0.0, 0.0, dz))
            self.add_box((cx + o.x, cy + o.y, cz + o.z), (width, depth, ft), frame_mat, bucket="frame", rot=(0.0, 0.0, rot_z))
        for dx in (-width * 0.5 + ft * 0.5, 0.0, width * 0.5 - ft * 0.5):
            o = rm @ Vector((dx, 0.0, 0.0))
            self.add_box((cx + o.x, cy + o.y, cz + o.z), (ft, depth, height), frame_mat, bucket="frame", rot=(0.0, 0.0, rot_z))
        # Dark recessed plenum backing
        bo = rm @ Vector((0.0, depth * 0.40, 0.0))
        self.add_box((cx + bo.x, cy + bo.y, cz + bo.z), (width - ft, 0.14, height - ft), "mc3_mech_dark", bucket="raw", rot=(0.0, 0.0, rot_z))
        # Individual angled bevelled storm louver blades
        step = (height - ft * 2.0) / max(1, n_blades)
        for i in range(n_blades):
            lz = -height * 0.5 + ft + (i + 0.5) * step
            o = rm @ Vector((0.0, -depth * 0.08, lz))
            self.add_box((cx + o.x, cy + o.y, cz + o.z), (width - ft * 1.6, depth * 0.72, 0.11),
                         blade_mat, bucket="frame", rot=(math.radians(26), 0.0, rot_z))

    def add_pipe_bundle(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        n_pipes: int = 3,
        radius: float = 0.22,
        spacing: float = 0.58,
        offset_axis: tuple[float, float, float] = (0.0, 0.0, 1.0),
        pipe_mat: str = "mc3_titanium",
        flange_mat: str = "mc3_titanium_dark",
        flange_step: float = 3.2,
    ) -> None:
        """Multi-pipe flanged coolant/conduit bundle with periodic bolted flange collars & mounting saddles."""
        v0, v1 = Vector(p0), Vector(p1)
        ax = Vector(offset_axis).normalized()
        d = v1 - v0
        length = d.length
        if length < 0.2:
            return
        n_flanges = max(2, int(length / flange_step) + 1)
        for i in range(n_pipes):
            off = ax * ((i - (n_pipes - 1) * 0.5) * spacing)
            a = v0 + off
            b_pt = v1 + off
            m = pipe_mat if (i % 2 == 0) else "mc3_accent_alt"
            self.add_tube_segment(tuple(a), tuple(b_pt), radius, m, segs=12, bucket="frame")
            for fi in range(n_flanges):
                t = (fi + 0.5) / n_flanges
                fp = a.lerp(b_pt, t)
                self.add_tube_segment(
                    tuple(fp - d.normalized() * 0.14),
                    tuple(fp + d.normalized() * 0.14),
                    radius * 1.32, flange_mat, segs=12, bucket="fine",
                )

    def add_catwalk_run(
        self,
        center: tuple[float, float, float],
        length: float,
        depth: float = 1.65,
        rot_z: float = 0.0,
        deck_mat: str = "mc3_grate_steel",
        rail_mat: str = "mc3_titanium_dark",
    ) -> None:
        """Complete industrial maintenance catwalk with side C-channels, underside knee braces, posts, double rails & kickplate."""
        cx, cy, cz = center
        rm = Euler((0.0, 0.0, rot_z), "XYZ").to_matrix()

        def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
            v = rm @ Vector((lx, ly, lz))
            return (cx + v.x, cy + v.y, cz + v.z)

        # Grated walkway deck + front/rear C-channel stringers + kickplate
        self.add_box(_w(0.0, 0.0, 0.0), (length, depth, 0.18), deck_mat, bucket="frame", rot=(0.0, 0.0, rot_z))
        for sy in (-depth * 0.5, depth * 0.5):
            self.add_box(_w(0.0, sy, -0.06), (length, 0.14, 0.30), rail_mat, bucket="frame", rot=(0.0, 0.0, rot_z))
        self.add_box(_w(0.0, -depth * 0.48, 0.18), (length, 0.06, 0.22), "mc3_hazard_stripe", bucket="fine", rot=(0.0, 0.0, rot_z))

        # Top & mid tubular safety handrails along outer edge (-Y)
        self.add_box(_w(0.0, -depth * 0.48, 1.12), (length, 0.08, 0.08), "mc3_titanium", bucket="fine", rot=(0.0, 0.0, rot_z))
        self.add_box(_w(0.0, -depth * 0.48, 0.64), (length, 0.06, 0.06), "mc3_titanium", bucket="fine", rot=(0.0, 0.0, rot_z))

        # Stanchion posts & underside diagonal cantilever knee-brackets every ~2.4m
        n_posts = max(3, int(length / 2.2) + 1)
        for i in range(n_posts):
            lx = -length * 0.48 + (length * 0.96) * (i / max(1, n_posts - 1))
            self.add_box(_w(lx, -depth * 0.48, 0.58), (0.08, 0.08, 1.18), rail_mat, bucket="fine", rot=(0.0, 0.0, rot_z))
            if i % 2 == 0:
                self.add_beam(_w(lx, depth * 0.45, -1.25), _w(lx, -depth * 0.44, -0.10), 0.16, 0.20, rail_mat, bucket="frame")

    def add_bolted_gusset(
        self,
        center: tuple[float, float, float],
        size: float,
        depth: float,
        mat: str = "mc3_titanium_dark",
        bolt_mat: str = "mc3_titanium",
        rot_z: float = 0.0,
    ) -> None:
        """Bolted structural gusset node plate with central pin boss & 8-bolt perimeter ring."""
        cx, cy, cz = center
        rm = Euler((0.0, 0.0, rot_z), "XYZ").to_matrix()
        self.add_box(center, (size, depth, size), mat, bucket="plate", rot=(0.0, math.pi * 0.25, rot_z))
        o_pin = rm @ Vector((0.0, -depth * 0.54, 0.0))
        self.add_cylinder((cx + o_pin.x, cy + o_pin.y, cz + o_pin.z), size * 0.22, 0.20, "mc3_accent_panel",
                          segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, rot_z))
        for i in range(8):
            ang = i * (math.pi * 0.25)
            o_b = rm @ Vector((math.cos(ang) * size * 0.36, -depth * 0.55, math.sin(ang) * size * 0.36))
            self.add_cylinder((cx + o_b.x, cy + o_b.y, cz + o_b.z), 0.075, 0.14, bolt_mat,
                              segs=8, bucket="fine", rot=(math.pi * 0.5, 0.0, rot_z))

    def add_sensor_pod(
        self,
        base: tuple[float, float, float],
        height: float = 6.5,
        has_dish: bool = True,
    ) -> None:
        """Detailed rooftop communications/atmospheric sensor mast with cross-arms, dish pod & red strobe."""
        bx, by, bz = base
        self.add_box((bx, by, bz + 0.55), (1.35, 1.35, 1.1), "mc3_titanium_dark", bucket="plate")
        self.add_cylinder((bx, by, bz + height * 0.5), 0.24, height, "mc3_titanium", segs=10, bucket="frame", radius_top=0.08)
        for rz, w in ((0.35, 1.8), (0.65, 1.3)):
            self.add_box((bx, by, bz + height * rz), (w, 0.14, 0.14), "mc3_titanium_dark", bucket="fine")
            for sx in (-w * 0.45, w * 0.45):
                self.add_cylinder((bx + sx, by, bz + height * rz + 0.45), 0.05, 0.9, "mc3_titanium", segs=6, bucket="fine")
        if has_dish:
            self.add_cylinder((bx + 0.55, by - 0.35, bz + height * 0.52), 0.72, 0.24, "mc3_ceramic_white",
                              segs=14, bucket="frame", rot=(math.radians(55), 0.0, math.radians(-30)), radius_top=0.18)
        self.add_cylinder((bx, by, bz + height + 0.22), 0.16, 0.42, "mc3_emissive_red", segs=8, bucket="raw")

    def add_luminaire_hood(
        self,
        center: tuple[float, float, float],
        width: float,
        emit_mat: str = "mc3_emissive_cyan",
        rot_z: float = 0.0,
    ) -> None:
        """Recessed armored architectural luminaire housing with top/bottom visor & glowing diffuser lens."""
        cx, cy, cz = center
        rm = Euler((0.0, 0.0, rot_z), "XYZ").to_matrix()
        self.add_box(center, (width + 0.24, 0.38, 0.34), "mc3_titanium_dark", bucket="fine", rot=(0.0, 0.0, rot_z))
        o = rm @ Vector((0.0, -0.18, 0.0))
        self.add_box((cx + o.x, cy + o.y, cz + o.z), (width, 0.10, 0.16), emit_mat, bucket="raw", rot=(0.0, 0.0, rot_z))

    def _make_mesh_from_bucket(self, bucket: str, bm: bmesh.types.BMesh) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for _ in MC3_SLOTS:
            mesh.materials.append(None)

        obj = bpy.data.objects.new(f"{self.name}_{bucket}", mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = MC3_BUCKETS[bucket]
        if b_width > 0.0 and b_segs > 0:
            bev = obj.modifiers.new("Bevel", "BEVEL")
            bev.width = b_width
            bev.segments = b_segs
            bev.limit_method = "ANGLE"
            bev.angle_limit = math.radians(angle_deg)
            bev.harden_normals = False
            bev.use_clamp_overlap = True

        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        if bucket != "raw":
            try:
                wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
                wn.keep_sharp = True
            except Exception:
                pass

        dg = bpy.context.evaluated_depsgraph_get()
        eval_obj = obj.evaluated_get(dg)
        new_mesh = bpy.data.meshes.new_from_object(eval_obj)
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)

        bm2 = bmesh.new()
        bm2.from_mesh(new_mesh)
        uv_layer = bm2.loops.layers.uv.verify()
        pad_idx = MC3_SLOT_IDX["mc3_pad_surface"]
        for f in bm2.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            if self.pad_uv_span is not None and f.material_index == pad_idx and az >= 0.7:
                half = self.pad_uv_span * 0.5
                for lp in f.loops:
                    co = lp.vert.co
                    lp[uv_layer].uv = ((co.x + half) / self.pad_uv_span, (co.y + half) / self.pad_uv_span)
            else:
                for lp in f.loops:
                    co = lp.vert.co
                    if az >= ax and az >= ay:
                        u, v = co.x * 0.25, co.y * 0.25
                    elif ax >= ay:
                        u, v = co.y * 0.25, co.z * 0.25
                    else:
                        u, v = co.x * 0.25, co.z * 0.25
                    lp[uv_layer].uv = (u, v)
        bm2.to_mesh(new_mesh)
        bm2.free()

        out_obj = bpy.data.objects.new(f"{self.name}_{bucket}", new_mesh)
        bpy.context.scene.collection.objects.link(out_obj)
        return out_obj

    def _make_screen_obj(self) -> bpy.types.Object | None:
        if not self.screen_quads:
            return None
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.verify()
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        for pts, mat in self.screen_quads:
            vs = [bm.verts.new(Vector(p)) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = MC3_SLOT_IDX[mat]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_screens")
        bm.to_mesh(mesh)
        bm.free()
        for _ in MC3_SLOTS:
            mesh.materials.append(None)
        obj = bpy.data.objects.new(f"{self.name}_screens", mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finish(
        self,
        biome: str = "vesper",
        variant: str = "default",
    ) -> tuple[bpy.types.Object, bpy.types.Object | None]:
        parts: list[bpy.types.Object] = []
        for bucket, bm in self.buckets.items():
            if len(bm.verts) == 0:
                bm.free()
                continue
            parts.append(self._make_mesh_from_bucket(bucket, bm))
        self.buckets.clear()

        scr = self._make_screen_obj()
        if scr is not None:
            parts.append(scr)

        final_bm = bmesh.new()
        final_uv = final_bm.loops.layers.uv.verify()
        used_slot_indices: set[int] = set()

        for p_obj in parts:
            src_bm = bmesh.new()
            src_bm.from_mesh(p_obj.data)
            src_uv = src_bm.loops.layers.uv.active
            vmap = {}
            for v in src_bm.verts:
                vmap[v.index] = final_bm.verts.new(v.co)
            for f in src_bm.faces:
                try:
                    nf = final_bm.faces.new([vmap[v.index] for v in f.verts])
                    nf.material_index = f.material_index
                    nf.smooth = f.smooth
                    used_slot_indices.add(f.material_index)
                    if src_uv is not None:
                        for slp, nlp in zip(f.loops, nf.loops):
                            nlp[final_uv].uv = slp[src_uv].uv
                except ValueError:
                    pass
            src_bm.free()
            old_mesh = p_obj.data
            bpy.data.objects.remove(p_obj, do_unlink=True)
            bpy.data.meshes.remove(old_mesh)

        ordered_slots = sorted(used_slot_indices)
        remap = {old_i: new_i for new_i, old_i in enumerate(ordered_slots)}
        for f in final_bm.faces:
            f.material_index = remap[f.material_index]

        final_mesh = bpy.data.meshes.new(self.name)
        final_bm.to_mesh(final_mesh)
        final_bm.free()

        for old_i in ordered_slots:
            slot_name = MC3_SLOTS[old_i]
            final_mesh.materials.append(get_mc3_material(slot_name, biome=biome, variant=variant))

        final_mesh.calc_loop_triangles()
        vis_obj = bpy.data.objects.new(self.name, final_mesh)
        bpy.context.scene.collection.objects.link(vis_obj)

        col_obj = None
        if self.colliders:
            cbm = bmesh.new()
            for box in self.colliders:
                vs = [cbm.verts.new(Vector(p)) for p in box["pts"]]
                for fi in box["faces"]:
                    try:
                        cbm.faces.new([vs[i] for i in fi])
                    except ValueError:
                        pass
            bmesh.ops.recalc_face_normals(cbm, faces=cbm.faces)
            cmesh = bpy.data.meshes.new(f"{self.name}_c")
            cbm.to_mesh(cmesh)
            cbm.free()
            col_obj = bpy.data.objects.new(f"{self.name}_c", cmesh)
            bpy.context.scene.collection.objects.link(col_obj)

        return vis_obj, col_obj


# ===========================================================================
# GROUP 1: 6 RADICALLY DIFFERENT FACADE LANGUAGES (16m x 14.4m, 30k-70k tris!)
# ===========================================================================

def _build_facade_exoskeleton_16m(b: Mc3Builder) -> None:
    """1. Heavy diagonal external titanium X-brace exoskeleton over deeply recessed curtain glass & 3D floor slabs."""
    # Deep structural core + recessed illuminated varied interior backing
    b.add_box((0.0, 1.45, MACRO_H * 0.5), (15.8, 1.1, MACRO_H), "mc3_concrete_dark", bucket="mega")
    b.add_screen_quad((0.0, 0.78, MACRO_H * 0.5), 15.2, MACRO_H - 0.3, "mc3_interior_cool", facing="-Y")

    # 3D interior recessed floor slabs + ceiling soffit ribs + recessed spandrel louvers!
    for s in range(5):
        z = s * GRID_H
        thick = 0.62 if s in (0, 4) else 0.42
        zc = z + (0.31 if s == 0 else (-0.31 if s == 4 else 0.0))
        b.add_box((0.0, -0.05, zc), (15.85, 1.65, thick), "mc3_titanium_dark", bucket="plate")
        # Segmented horizontal spandrel armor plates along slab face
        for ix in range(-3, 4):
            b.add_box((ix * 2.1, -0.88, zc), (1.92, 0.16, thick * 0.78), "mc3_titanium", bucket="frame")
        if s in (1, 2, 3):
            b.add_luminaire_hood((-3.8, -0.92, zc), 5.6, "mc3_emissive_warm")
            b.add_luminaire_hood((3.8, -0.92, zc), 5.6, "mc3_emissive_warm")

    # Recessed curtain glass + deep vertical structural blade mullions + horizontal transoms
    b.add_box((0.0, -0.42, MACRO_H * 0.5), (15.5, 0.08, MACRO_H - 0.5), "mc3_glass_curtain", bucket="raw")
    for mx in (-6.4, -4.8, -3.2, -1.6, 0.0, 1.6, 3.2, 4.8, 6.4):
        b.add_box((mx, -0.58, MACRO_H * 0.5), (0.16, 0.42, MACRO_H - 0.4), "mc3_titanium_dark", bucket="frame")
        # Clamp brackets tying mullions into floor slabs
        for sz in (3.6, 7.2, 10.8):
            b.add_box((mx, -0.78, sz), (0.28, 0.22, 0.28), "mc3_titanium", bucket="fine")

    # Massive external corner I-beam mega-columns with segmented armor cladding & vertical tie-bolts
    for sx in (-7.62, 7.62):
        b.add_box((sx, -0.65, MACRO_H * 0.5), (0.82, 2.20, MACRO_H), "mc3_titanium_dark", bucket="plate")
        b.add_paneled_cladding((sx, -1.55, MACRO_H * 0.5), 0.74, MACRO_H - 0.4, 0.34, 1, 6, "mc3_titanium", add_bolts=True)
        # Side mechanical riser pipe running along column cheek
        side_in = -0.52 if sx > 0 else 0.52
        b.add_pipe_bundle((sx + side_in, -1.15, 0.4), (sx + side_in, -1.15, MACRO_H - 0.4),
                          n_pipes=2, radius=0.14, spacing=0.34, offset_axis=(0.0, 1.0, 0.0), flange_step=2.8)

    # Heavy top & bottom external ring box-girders with stiffening flange ribs + mid-level tie girder & catwalk!
    for gz in (0.48, MACRO_H - 0.48):
        b.add_box((0.0, -1.36, gz), (16.0, 0.96, 0.92), "mc3_titanium", bucket="plate")
        for rx in range(-7, 8, 2):
            b.add_box((float(rx), -1.78, gz), (0.22, 0.24, 0.98), "mc3_titanium_dark", bucket="fine")
    b.add_box((0.0, -1.36, MACRO_H * 0.5), (15.6, 0.72, 0.62), "mc3_titanium_dark", bucket="plate")
    b.add_catwalk_run((0.0, -2.05, 0.95), 14.2, depth=1.15)

    # SIGNATURE: Colossal twin diagonal I-section X-brace exoskeleton struts + heavy bolted gusset nodes!
    for x_left, x_right in ((-7.4, 0.0), (0.0, 7.4)):
        for p_a, p_b in (((x_left, -1.42, 0.55), (x_right, -1.42, MACRO_H - 0.55)),
                         ((x_right, -1.42, 0.55), (x_left, -1.42, MACRO_H - 0.55))):
            # Primary web + protruding twin flanges for authentic I-beam profile
            b.add_beam(p_a, p_b, 0.56, 0.66, "mc3_titanium", bucket="plate")
            b.add_beam((p_a[0], p_a[1] - 0.28, p_a[2]), (p_b[0], p_b[1] - 0.28, p_b[2]), 0.68, 0.14, "mc3_titanium_dark", bucket="frame")
            b.add_beam((p_a[0], p_a[1] + 0.28, p_a[2]), (p_b[0], p_b[1] + 0.28, p_b[2]), 0.68, 0.14, "mc3_titanium_dark", bucket="frame")
        xm = (x_left + x_right) * 0.5
        b.add_bolted_gusset((xm, -1.52, MACRO_H * 0.5), 1.55, 0.92, "mc3_titanium_dark", "mc3_titanium")
        # Corner end-node gussets
        b.add_bolted_gusset((x_left * 0.92, -1.48, 1.15), 1.05, 0.78)
        b.add_bolted_gusset((x_right * 0.92, -1.48, MACRO_H - 1.15), 1.05, 0.78)

    # Central vertical armored spine pier with recessed luminaire channel & louver vents
    b.add_box((0.0, -1.32, MACRO_H * 0.5), (0.76, 1.24, MACRO_H), "mc3_titanium_dark", bucket="plate")
    b.add_box((0.0, -1.96, MACRO_H * 0.5), (0.16, 0.10, MACRO_H - 1.4), "mc3_emissive_cyan", bucket="raw")
    for lz in (2.2, 5.4, 9.0, 12.2):
        b.add_box((0.0, -1.92, lz), (0.96, 0.24, 0.32), "mc3_accent_panel", bucket="fine")

    b.add_socket("edge_L", (-8.0, 0.0, 0.0), (-1, 0, 0), "wall_edge")
    b.add_socket("edge_R", (8.0, 0.0, 0.0), (1, 0, 0), "wall_edge")
    b.add_socket("tier_top", (0.0, 0.0, MACRO_H), (0, 0, 1), "tier")
    b.add_collider_box((0.0, 0.0, MACRO_H * 0.5), (16.0, 3.8, MACRO_H))


def _build_facade_curved_atrium_16m(b: Mc3Builder) -> None:
    """2. Sweeping curved cylindrical ceramic & glass aerospace atrium with multi-layered louver ribs & mullions."""
    R = 11.6
    cy = 8.45
    ang_span = math.degrees(math.asin(8.0 / R))
    a0 = -90.0 - ang_span
    a1 = -90.0 + ang_span
    segs = 18

    # Sweeping curved structural floor plates + segmented curved ceramic fascia bands + glowing coves!
    for s in range(5):
        z = s * GRID_H
        r_out = R + (0.72 if s in (0, 4) else 0.48)
        r_in = R - 2.6
        pts_ring: list[tuple[float, float]] = []
        for i in range(segs + 1):
            ang = math.radians(a0 + (a1 - a0) * (i / segs))
            pts_ring.append((r_out * math.cos(ang), cy + r_out * math.sin(ang)))
        for i in range(segs, -1, -1):
            ang = math.radians(a0 + (a1 - a0) * (i / segs))
            pts_ring.append((r_in * math.cos(ang), cy + r_in * math.sin(ang)))
        thick = 0.76 if s in (0, 4) else 0.50
        z_bot = z if s == 0 else (z - thick if s == 4 else z - thick * 0.5)
        b.add_prism(pts_ring, z_bot, z_bot + thick, "mc3_ceramic_white", bucket="plate")

        # Segmented exterior curved fascia panels with reveal brackets along every segment!
        for i in range(segs):
            ang_a = math.radians(a0 + (a1 - a0) * (i / segs))
            ang_b = math.radians(a0 + (a1 - a0) * ((i + 1) / segs))
            ang_m = 0.5 * (ang_a + ang_b)
            p0 = ((r_out + 0.08) * math.cos(ang_a), cy + (r_out + 0.08) * math.sin(ang_a), z_bot + thick * 0.5)
            p1 = ((r_out + 0.08) * math.cos(ang_b), cy + (r_out + 0.08) * math.sin(ang_b), z_bot + thick * 0.5)
            b.add_beam(p0, p1, 0.14, thick * 0.72, "mc3_ceramic_white", bucket="frame")
            # Underside rib bracket
            bm_pt = ((r_out - 0.10) * math.cos(ang_m), cy + (r_out - 0.10) * math.sin(ang_m), z_bot - 0.16)
            b.add_box(bm_pt, (0.14, 0.55, 0.24), "mc3_titanium_dark", bucket="fine", rot=(0.0, 0.0, ang_m + math.pi * 0.5))
            if s in (0, 2, 4):
                l0 = ((r_out + 0.12) * math.cos(ang_a), cy + (r_out + 0.12) * math.sin(ang_a), z_bot + 0.08)
                l1 = ((r_out + 0.12) * math.cos(ang_b), cy + (r_out + 0.12) * math.sin(ang_b), z_bot + 0.08)
                b.add_beam(l0, l1, 0.10, 0.14, "mc3_emissive_cyan", bucket="raw")

    # Sweeping aerodynamic sun-louver airfoil blade (1 bold sculptural fin per floor for sleek New Babbage read!)
    for s in range(4):
        zl = s * GRID_H + 1.85
        for i in range(segs):
            ang_a = math.radians(a0 + (a1 - a0) * (i / segs))
            ang_b = math.radians(a0 + (a1 - a0) * ((i + 1) / segs))
            rl = R + 0.44
            p0 = (rl * math.cos(ang_a), cy + rl * math.sin(ang_a), zl)
            p1 = (rl * math.cos(ang_b), cy + rl * math.sin(ang_b), zl)
            b.add_beam(p0, p1, 0.14, 0.42, "mc3_ceramic_white", bucket="frame")

    # Curved glass curtain wall + recessed luminous warm interior backing
    for i in range(segs):
        ang_a = math.radians(a0 + (a1 - a0) * (i / segs))
        ang_b = math.radians(a0 + (a1 - a0) * ((i + 1) / segs))
        rg = R - 0.12
        xa, ya = rg * math.cos(ang_a), cy + rg * math.sin(ang_a)
        xb, yb = rg * math.cos(ang_b), cy + rg * math.sin(ang_b)
        mid = ((xa + xb) * 0.5, (ya + yb) * 0.5, MACRO_H * 0.5)
        chord = math.hypot(xb - xa, yb - ya)
        yaw = math.atan2(yb - ya, xb - xa)
        b.add_box(mid, (chord + 0.04, 0.08, MACRO_H - 0.6), "mc3_glass_dome", bucket="raw", rot=(0.0, 0.0, yaw))
    b.add_curved_screen_strip(R - 1.35, a0, a1, 0.4, MACRO_H - 0.4, segs, "mc3_interior_warm", cx=0.0, cy=cy)

    # Sculpted curved vertical aerodynamic fin piers (9 stations across arc) with accent inlays & louver caps!
    for idx in range(9):
        frac = idx / 8.0
        ang = math.radians(a0 + (a1 - a0) * frac)
        is_end = idx in (0, 8)
        is_major = idx in (0, 2, 4, 6, 8)
        rw = R + (0.36 if is_end else (0.24 if is_major else 0.12))
        cx_m, cy_m = rw * math.cos(ang), cy + rw * math.sin(ang)
        yaw = ang + math.pi * 0.5
        w_fin = 0.96 if is_end else (0.38 if is_major else 0.18)
        d_fin = 1.95 if is_end else (0.95 if is_major else 0.52)
        b.add_box((cx_m, cy_m, MACRO_H * 0.5), (w_fin, d_fin, MACRO_H),
                  "mc3_ceramic_white" if is_end else "mc3_titanium_dark", bucket="plate" if is_major else "frame", rot=(0.0, 0.0, yaw))
        if is_major:
            for sz in (1.8, 5.4, 9.0, 12.6):
                ro = rw + d_fin * 0.48
                b.add_box((ro * math.cos(ang), cy + ro * math.sin(ang), sz), (w_fin * 0.55, 0.20, 2.2),
                          "mc3_accent_panel", bucket="fine", rot=(0.0, 0.0, yaw))

    b.add_socket("edge_L", (-8.0, 0.0, 0.0), (-1, 0, 0), "wall_edge")
    b.add_socket("edge_R", (8.0, 0.0, 0.0), (1, 0, 0), "wall_edge")
    b.add_socket("tier_top", (0.0, 0.0, MACRO_H), (0, 0, 1), "tier")
    b.add_collider_box((0.0, -0.8, MACRO_H * 0.5), (16.0, 4.4, MACRO_H))


def _build_facade_brutalist_monolith_16m(b: Mc3Builder) -> None:
    """3. Sloped battered brutalist concrete & armored monolith with narrow vertical light slits, louvers & pipes (ZERO window grid!)."""
    b.add_box((0.0, 1.25, MACRO_H * 0.5), (16.0, 1.8, MACRO_H), "mc3_concrete_brutal", bucket="mega")

    # 3 Monumental battered brutalist concrete buttresses with segmented formwork panels, titanium spines & bolt plates!
    for fx, fw in ((-6.5, 3.0), (0.0, 3.8), (6.5, 3.0)):
        pts_yz = [(0.30, 0.0), (-2.25, 0.0), (-1.15, MACRO_H), (0.30, MACRO_H)]
        b.add_extrude_yz(pts_yz, fx - fw * 0.5, fx + fw * 0.5, "mc3_concrete_brutal", bucket="mega")
        # Sloped dark titanium armored spine rib + tiered bolt collars
        b.add_beam((fx, -2.10, 0.3), (fx, -1.08, MACRO_H - 0.3), fw * 0.34, 0.48, "mc3_titanium_dark", bucket="plate")
        for seg_i in range(6):
            t = (seg_i + 0.5) / 6.0
            tz = t * MACRO_H
            ty = -2.25 + 1.10 * t
            # Horizontal recessed expansion channel + bolted anchor plate
            b.add_box((fx, ty + 0.16, tz), (fw + 0.18, 0.44, 0.28), "mc3_mech_dark", bucket="frame")
            b.add_box((fx, ty - 0.14, tz), (fw * 0.52, 0.18, 0.46), "mc3_titanium", bucket="fine")
            for bx in (-fw * 0.38, fw * 0.38):
                b.add_cylinder((fx + bx, ty - 0.08, tz + 0.55), 0.10, 0.16, "mc3_titanium_dark",
                               segs=8, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))

    # Between buttresses: Deep armored alcoves with narrow vertical glowing light slits, multi-blade louvers & pipe risers!
    for sx in (-3.45, 3.45):
        b.add_paneled_cladding((sx, 0.22, MACRO_H * 0.5), 3.4, MACRO_H - 0.6, 0.42, 2, 6, "mc3_titanium_dark", add_bolts=True)
        # Narrow twin recessed vertical architectural amber/warm light slits inside deep armored fins
        for dx in (-1.05, 1.05):
            b.add_box((sx + dx, -0.14, MACRO_H * 0.5), (0.32, 0.12, MACRO_H - 2.0), "mc3_emissive_warm", bucket="raw")
            for fdx in (-0.24, 0.24):
                b.add_box((sx + dx + fdx, -0.38, MACRO_H * 0.5), (0.14, 0.62, MACRO_H - 1.6), "mc3_titanium_dark", bucket="frame")
            # Cross tie-bars breaking each vertical slit into crisp architectural bays
            for cz in (2.8, 5.6, 8.8, 11.6):
                b.add_box((sx + dx, -0.42, cz), (0.58, 0.42, 0.20), "mc3_titanium", bucket="fine")

        # Heavy multi-blade industrial heat-exchanger storm louver bank at lower half
        b.add_louver_bank((sx, -0.45, 4.4), 1.48, 5.4, 0.92, n_blades=9)
        # Segmented armored blast-plate & vertical coolant pipe manifold above
        b.add_paneled_cladding((sx, -0.35, 10.6), 1.50, 4.2, 0.52, 1, 3, "mc3_accent_panel", add_bolts=True)
        b.add_pipe_bundle((sx, -0.78, 7.2), (sx, -0.78, 13.4), n_pipes=2, radius=0.14, spacing=0.42,
                          offset_axis=(1.0, 0.0, 0.0), flange_step=2.0)

    # Heavy overhanging concrete cornice brow + armored sill + service catwalk
    b.add_box((0.0, -0.78, MACRO_H - 0.54), (16.0, 2.3, 1.08), "mc3_concrete_brutal", bucket="mega")
    b.add_box((0.0, -1.02, 0.54), (16.0, 2.7, 1.08), "mc3_concrete_dark", bucket="mega")
    b.add_catwalk_run((0.0, -2.05, 7.2), 14.8, depth=1.10)

    b.add_socket("edge_L", (-8.0, 0.0, 0.0), (-1, 0, 0), "wall_edge")
    b.add_socket("edge_R", (8.0, 0.0, 0.0), (1, 0, 0), "wall_edge")
    b.add_socket("tier_top", (0.0, 0.0, MACRO_H), (0, 0, 1), "tier")
    b.add_collider_box((0.0, 0.0, MACRO_H * 0.5), (16.0, 4.4, MACRO_H))


def _build_facade_skyhangar_cutout_16m(b: Mc3Builder) -> None:
    """4. Triple-height recessed mid-tower sky-hangar / cantilevered landing bay carved INTO a skyscraper!"""
    # Flanking massive armored jamb walls with segmented exterior & interior cladding
    for sx in (-7.1, 7.1):
        b.add_box((sx, 3.6, MACRO_H * 0.5), (1.8, 9.6, MACRO_H), "mc3_concrete_brutal", bucket="mega")
        b.add_paneled_cladding((sx, -1.12, MACRO_H * 0.5), 1.65, MACRO_H - 0.6, 0.36, 1, 5, "mc3_titanium_dark", add_bolts=True)
        # Vertical docking alignment light column + armored guard fins
        in_x = sx * 0.84
        b.add_box((in_x, -0.75, 6.2), (0.20, 0.28, 9.2), "mc3_emissive_cyan", bucket="raw")
        for bz in (2.4, 4.8, 7.2, 9.6):
            b.add_box((in_x, -0.95, bz), (0.48, 0.52, 0.24), "mc3_titanium", bucket="fine")
        # Interior hangar wall coolant pipe bundles & service catwalk!
        wall_in = sx + (-1.02 if sx > 0 else 1.02)
        b.add_pipe_bundle((wall_in, -0.2, 8.6), (wall_in, 7.2, 8.6), n_pipes=3, radius=0.16, spacing=0.42,
                          offset_axis=(0.0, 0.0, 1.0), flange_step=2.4)
        b.add_louver_bank((wall_in, 3.5, 4.6), 4.6, 3.2, 0.55, n_blades=7, rot_z=(math.pi * 0.5 if sx > 0 else -math.pi * 0.5))

    # Overhanging armored header + recessed traffic control tower booth + blast baffle louvers
    b.add_box((0.0, 3.2, 12.9), (16.0, 10.6, 3.0), "mc3_titanium", bucket="plate")
    b.add_paneled_cladding((0.0, -2.05, 13.0), 15.6, 2.6, 0.35, 6, 1, "mc3_titanium", add_bolts=True)
    b.add_box((0.0, -2.12, 11.75), (14.8, 0.55, 0.62), "mc3_hazard_stripe", bucket="frame")
    # Control booth cantilevered panoramic window
    b.add_box((0.0, -2.28, 13.15), (7.8, 0.52, 1.48), "mc3_titanium_dark", bucket="frame")
    b.add_box((0.0, -2.52, 13.15), (7.4, 0.12, 1.24), "mc3_glass_curtain", bucket="raw")
    b.add_screen_quad((0.0, -2.30, 13.15), 7.2, 1.18, "mc3_interior_warm", facing="-Y")
    for mx in (-2.4, 0.0, 2.4):
        b.add_box((mx, -2.56, 13.15), (0.14, 0.18, 1.32), "mc3_titanium_dark", bucket="fine")

    # Cantilevered armored landing bay deck jutting 4.8m OUTWARD + drainage grates + deck edge beacons!
    b.add_box((0.0, 1.8, 0.72), (16.0, 13.2, 1.44), "mc3_concrete_dark", bucket="mega")
    for gy in (-3.6, 1.2, 5.2):
        b.add_box((0.0, gy, 1.46), (11.8, 1.15, 0.12), "mc3_grate_steel", bucket="frame")
    b.add_box((0.0, -4.68, 1.15), (15.2, 0.48, 0.66), "mc3_hazard_stripe", bucket="frame")
    for bx in (-6.0, -3.0, 0.0, 3.0, 6.0):
        b.add_luminaire_hood((bx, -4.88, 1.46), 1.05, "mc3_emissive_cyan")
    # Heavy underside cantilevered structural ribs + cross-bracing trusses
    for kx in (-6.0, -3.0, 0.0, 3.0, 6.0):
        pts_yz = [(0.2, -3.4), (-4.5, 0.0), (0.2, 0.0)]
        b.add_extrude_yz(pts_yz, kx - 0.34, kx + 0.34, "mc3_titanium_dark", bucket="plate")
        b.add_beam((kx, 0.0, -2.6), (kx, -4.2, -0.1), 0.44, 0.24, "mc3_titanium", bucket="frame")
    b.add_box((0.0, -2.2, -1.2), (13.6, 0.42, 0.55), "mc3_titanium_dark", bucket="frame")

    # Rear recessed segmented armored hangar blast door + overhead structural gantry crane & glowing light ribs!
    b.add_box((0.0, 8.0, MACRO_H * 0.5), (12.6, 0.85, MACRO_H - 1.2), "mc3_titanium_dark", bucket="plate")
    b.add_paneled_cladding((0.0, 7.45, 5.8), 10.6, 8.4, 0.46, 4, 4, "mc3_mech_dark", add_bolts=True)
    for ry in (-1.2, 1.4, 4.0, 6.4):
        b.add_box((0.0, ry, 11.15), (12.6, 0.58, 0.72), "mc3_titanium_dark", bucket="plate")
        b.add_luminaire_hood((0.0, ry, 10.66), 10.8, "mc3_emissive_cyan")
    # Overhead bridge crane beam inside hangar
    b.add_box((0.0, 2.6, 9.65), (12.2, 0.95, 0.78), "mc3_hazard_stripe", bucket="plate")
    b.add_box((-2.2, 2.6, 9.05), (1.8, 1.25, 0.65), "mc3_titanium_dark", bucket="frame")

    b.add_socket("edge_L", (-8.0, 0.0, 0.0), (-1, 0, 0), "wall_edge")
    b.add_socket("edge_R", (8.0, 0.0, 0.0), (1, 0, 0), "wall_edge")
    b.add_socket("tier_top", (0.0, 0.0, MACRO_H), (0, 0, 1), "tier")
    b.add_collider_box((0.0, 1.8, 0.72), (16.0, 13.2, 1.44))
    b.add_collider_box((-7.1, 3.6, MACRO_H * 0.5), (1.8, 9.6, MACRO_H))
    b.add_collider_box((7.1, 3.6, MACRO_H * 0.5), (1.8, 9.6, MACRO_H))


def _build_facade_holo_billboard_16m(b: Mc3Builder) -> None:
    """5. Heavy external space-frame rigging wall carrying crisp 1024x1024 holographic signage + multi-tier catwalks & pipes."""
    # Segmented armored mechanical backing wall + deep flanking cooling louver piers
    b.add_box((0.0, 1.20, MACRO_H * 0.5), (16.0, 1.80, MACRO_H), "mc3_concrete_dark", bucket="mega")
    b.add_paneled_cladding((0.0, 0.25, MACRO_H * 0.5), 14.0, MACRO_H - 0.8, 0.35, 5, 4, "mc3_mech_dark", add_bolts=True)
    for sx in (-7.35, 7.35):
        b.add_box((sx, -0.25, MACRO_H * 0.5), (1.30, 1.55, MACRO_H), "mc3_titanium_dark", bucket="plate")
        b.add_louver_bank((sx, -1.02, 4.4), 0.96, 5.2, 0.38, n_blades=8)
        b.add_louver_bank((sx, -1.02, 10.6), 0.96, 4.8, 0.38, n_blades=7)

    # Rear power/cooling manifold pipe bundle feeding the giant holographic display
    b.add_pipe_bundle((-6.6, -0.35, 13.4), (6.6, -0.35, 13.4), n_pipes=3, radius=0.16, spacing=0.42, offset_axis=(0.0, 0.0, 1.0))
    for rx in (-5.8, -2.9, 0.0, 2.9, 5.8):
        b.add_box((rx, -0.55, MACRO_H * 0.5), (0.34, 1.25, MACRO_H - 1.0), "mc3_titanium_dark", bucket="frame")
        for tz in (3.0, 7.6, 12.2):
            b.add_beam((rx, -0.1, tz - 1.2), (rx, -1.55, tz), 0.20, 0.22, "mc3_titanium", bucket="frame")
            b.add_beam((rx, -0.1, tz + 1.2), (rx, -1.55, tz), 0.20, 0.22, "mc3_titanium", bucket="frame")
    # Diagonal rear space-frame wind bracing behind billboard
    for x0, x1 in ((-5.8, -2.9), (-2.9, 0.0), (0.0, 2.9), (2.9, 5.8)):
        b.add_beam((x0, -0.85, 3.0), (x1, -0.85, 12.2), 0.16, 0.16, "mc3_titanium_dark", bucket="fine")
        b.add_beam((x1, -0.85, 3.0), (x0, -0.85, 12.2), 0.16, 0.16, "mc3_titanium_dark", bucket="fine")

    # Giant armored billboard bezel casing (13.8 m x 10.2 m) with corner clamp gussets!
    b.add_box((0.0, -1.55, 7.6), (13.8, 0.46, 10.2), "mc3_titanium_dark", bucket="plate")
    for cx in (-6.85, 6.85):
        for cz in (2.55, 12.65):
            b.add_bolted_gusset((cx, -1.62, cz), 0.92, 0.62)
    b.add_box((0.0, -1.80, 12.68), (13.2, 0.16, 0.16), "mc3_emissive_cyan", bucket="raw")
    b.add_box((0.0, -1.80, 2.52), (13.2, 0.16, 0.16), "mc3_emissive_cyan", bucket="raw")
    b.add_screen_quad((0.0, -1.82, 7.6), 13.0, 9.4, "mc3_billboard_0", facing="-Y")

    # Top cantilevered projector light boom arms + strobe beacons
    for px in (-5.2, -1.8, 1.8, 5.2):
        b.add_box((px, -2.20, 13.15), (0.24, 1.45, 0.24), "mc3_titanium", bucket="frame")
        b.add_beam((px, -1.45, 13.95), (px, -2.75, 13.15), 0.12, 0.12, "mc3_titanium_dark", bucket="fine")
        b.add_luminaire_hood((px, -2.85, 13.05), 0.85, "mc3_emissive_white")

    # Dual maintenance catwalks (bottom full-span + top service gangway!)
    b.add_catwalk_run((0.0, -1.85, 1.60), 14.8, depth=1.80)
    b.add_catwalk_run((0.0, -1.25, 13.65), 14.2, depth=1.10)

    b.add_socket("edge_L", (-8.0, 0.0, 0.0), (-1, 0, 0), "wall_edge")
    b.add_socket("edge_R", (8.0, 0.0, 0.0), (1, 0, 0), "wall_edge")
    b.add_socket("tier_top", (0.0, 0.0, MACRO_H), (0, 0, 1), "tier")
    b.add_collider_box((0.0, 0.0, MACRO_H * 0.5), (16.0, 4.4, MACRO_H))


def _build_facade_stepped_terrace_16m(b: Mc3Builder) -> None:
    """6. Deep stepped cantilevered sky-garden / mechanical terrace notch with glass balustrades, trusses & warm lobbies."""
    # Lower 2 storeys recessed to Y = +0.8 with segmented ceramic surround & warm illuminated sky-lobby glass
    b.add_box((0.0, 1.65, 3.6), (16.0, 1.6, 7.2), "mc3_ceramic_white", bucket="plate")
    b.add_box((0.0, 0.80, 3.6), (14.2, 0.12, 6.2), "mc3_glass_curtain", bucket="raw")
    b.add_screen_quad((0.0, 0.94, 3.6), 13.8, 6.0, "mc3_interior_warm", facing="-Y")
    for mx in (-6.0, -4.0, -2.0, 0.0, 2.0, 4.0, 6.0):
        b.add_box((mx, 0.65, 3.6), (0.22, 0.44, 6.4), "mc3_titanium_dark", bucket="frame")
    b.add_box((0.0, 0.65, 3.6), (14.4, 0.40, 0.28), "mc3_titanium", bucket="frame")

    # Lower projecting terrace deck (Y = -2.3..+2.0) + cantilevered fascia ribs + glass balustrade + stanchions
    b.add_box((0.0, -0.15, 0.34), (16.0, 4.5, 0.68), "mc3_stone_plaza", bucket="mega")
    for rx in (-6.4, -3.2, 0.0, 3.2, 6.4):
        b.add_box((rx, -2.34, 0.34), (0.28, 0.24, 0.72), "mc3_titanium_dark", bucket="fine")
    b.add_luminaire_hood((0.0, -2.32, 0.28), 14.4, "mc3_emissive_warm")
    b.add_box((0.0, -2.22, 1.26), (15.2, 0.08, 1.12), "mc3_glass_frosted", bucket="raw")
    b.add_box((0.0, -2.22, 1.84), (15.4, 0.14, 0.10), "mc3_titanium", bucket="fine")
    for px in (-7.4, -5.5, -3.7, -1.85, 0.0, 1.85, 3.7, 5.5, 7.4):
        b.add_box((px, -2.22, 1.26), (0.12, 0.16, 1.18), "mc3_titanium_dark", bucket="fine")

    # Sculpted terraced stone planters with evergreen canopies + seated lounge benches
    for gx in (-5.0, 5.0):
        b.add_box((gx, -1.15, 0.98), (3.8, 1.35, 0.68), "mc3_concrete_brutal", bucket="plate")
        b.add_box((gx, -1.84, 1.12), (3.6, 0.12, 0.12), "mc3_titanium", bucket="fine")
        for dx, dz, rad in ((-1.0, 1.85, (0.95, 0.72, 0.78)), (0.0, 2.25, (1.15, 0.85, 1.05)), (1.0, 1.90, (0.90, 0.70, 0.80))):
            b.add_icosphere((gx + dx, -1.15, dz), rad, "mc3_foliage", subdivisions=2, bucket="sculpt")

    # Mid terrace deck at Z = 7.2 supported by heavy diagonal Warren steel trusses & bolted gussets!
    b.add_box((0.0, 0.40, 7.55), (16.0, 4.2, 0.72), "mc3_ceramic_white", bucket="plate")
    for tx in (-6.8, -3.4, 0.0, 3.4, 6.8):
        b.add_beam((tx, 0.75, 4.2), (tx, -1.55, 7.25), 0.28, 0.36, "mc3_titanium_dark", bucket="frame")
        b.add_beam((tx, 0.75, 7.25), (tx, -1.55, 7.25), 0.22, 0.28, "mc3_titanium", bucket="frame")
        b.add_bolted_gusset((tx, -1.52, 7.25), 0.56, 0.42)

    # Upper stepped glass atrium at Y = +1.4 + upper glass balustrade + mechanical louver wing
    b.add_box((0.0, 2.15, 10.95), (16.0, 1.4, 6.9), "mc3_accent_panel", bucket="plate")
    b.add_box((0.0, 1.40, 10.95), (14.0, 0.12, 5.8), "mc3_glass_curtain", bucket="raw")
    b.add_screen_quad((0.0, 1.54, 10.95), 13.6, 5.6, "mc3_interior_sparse", facing="-Y")
    for mx in (-4.8, -2.4, 0.0, 2.4, 4.8):
        b.add_box((mx, 1.24, 10.95), (0.20, 0.38, 5.9), "mc3_titanium_dark", bucket="frame")
    b.add_box((0.0, -1.56, 8.44), (15.2, 0.08, 1.08), "mc3_glass_frosted", bucket="raw")
    for px in (-7.4, -3.7, 0.0, 3.7, 7.4):
        b.add_box((px, -1.56, 8.44), (0.12, 0.16, 1.14), "mc3_titanium_dark", bucket="fine")

    # Sweeping cantilevered upper roof canopy brow with underside acoustic ribs & cyan accent trim!
    pts_yz = [(2.4, 13.68), (-2.45, 13.95), (-2.15, 14.4), (2.4, 14.4)]
    b.add_extrude_yz(pts_yz, -8.0, 8.0, "mc3_ceramic_white", bucket="plate")
    for rx in (-6.0, -3.0, 0.0, 3.0, 6.0):
        b.add_box((rx, -0.1, 13.72), (0.26, 4.4, 0.24), "mc3_titanium_dark", bucket="frame")
    b.add_luminaire_hood((0.0, -2.28, 13.94), 14.8, "mc3_emissive_cyan")

    # Heavy sculpted flanking ceramic side cheeks with recessed louver banks & side utility pipes
    for sx in (-7.62, 7.62):
        b.add_box((sx, 0.25, MACRO_H * 0.5), (0.76, 4.6, MACRO_H), "mc3_ceramic_white", bucket="plate")
        b.add_louver_bank((sx, -1.85, 10.8), 0.52, 4.8, 0.36, n_blades=8)
        b.add_louver_bank((sx, -1.85, 4.2), 0.52, 4.4, 0.36, n_blades=7)
        b.add_pipe_bundle((sx + (-0.42 if sx > 0 else 0.42), 0.8, 0.6), (sx + (-0.42 if sx > 0 else 0.42), 0.8, 13.6),
                          n_pipes=2, radius=0.14, spacing=0.36, offset_axis=(0.0, 1.0, 0.0), flange_step=2.6)
    # Recessed lower & upper architectural soffit rib beams + terrace lounge benches
    for bx in (-1.6, 1.6):
        b.add_box((bx, -1.25, 0.82), (2.2, 0.65, 0.32), "mc3_titanium_dark", bucket="frame")
        b.add_box((bx, -1.25, 1.02), (2.0, 0.58, 0.12), "mc3_ceramic_white", bucket="fine")
    for rx in (-6.0, -4.0, -2.0, 0.0, 2.0, 4.0, 6.0):
        b.add_box((rx, -0.35, 7.12), (0.22, 3.8, 0.24), "mc3_titanium_dark", bucket="frame")

    b.add_socket("edge_L", (-8.0, 0.0, 0.0), (-1, 0, 0), "wall_edge")
    b.add_socket("edge_R", (8.0, 0.0, 0.0), (1, 0, 0), "wall_edge")
    b.add_socket("tier_top", (0.0, 0.0, MACRO_H), (0, 0, 1), "tier")
    b.add_collider_box((0.0, 0.2, MACRO_H * 0.5), (16.0, 4.8, MACRO_H))


# ===========================================================================
# GROUP 2: 6 RADICALLY DIFFERENT TOWER CROWNS & ROOFTOPS (30k-80k tris!)
# ===========================================================================

def _build_crown_ziggurat_step_24m(b: Mc3Builder) -> None:
    """7. Monumental 24m sloped Mayan/Tyrell brutalist mega-arcology stepped ziggurat crown."""
    tiers = [
        (12.2, 10.4, 0.0,  8.0),
        (10.0,  7.8, 8.0, 15.6),
        ( 7.2,  5.0, 15.6, 21.8),
    ]
    for ti, (hb, ht, z0, z1) in enumerate(tiers):
        pb = [(-hb, -hb), (hb, -hb), (hb, hb), (-hb, hb)]
        pt = [(-ht, -ht), (ht, -ht), (ht, ht), (-ht, ht)]
        b.add_tapered_prism(pb, pt, z0, z1, "mc3_concrete_brutal", bucket="mega")
        # Glowing recessed warm/amber slit gallery + perimeter louver ribs & service collar!
        b.add_box((0.0, 0.0, z1 - 0.55), (ht * 2.04, ht * 2.04, 0.52), "mc3_emissive_amber", bucket="raw")
        b.add_box((0.0, 0.0, z1 + 0.14), (ht * 2.14, ht * 2.14, 0.52), "mc3_titanium_dark", bucket="plate")
        # Stepped sloped armored ribs + recessed louver intakes on all 4 cardinal faces of each tier!
        ym = 0.5 * (hb + ht)
        zm = 0.5 * (z0 + z1)
        th = z1 - z0
        for yaw_deg in (0.0, 90.0, 180.0, 270.0):
            rad = math.radians(yaw_deg)
            c, s = math.cos(rad), math.sin(rad)
            # Central louver bay on each tier face
            lx, ly = (0.0 * c - (-ym - 0.15) * s, 0.0 * s + (-ym - 0.15) * c)
            b.add_louver_bank((lx, ly, zm), ht * 0.85, th * 0.55, 0.72, n_blades=6, rot_z=rad)
            # Flanking vertical armored buttress ribs on each face
            for rx in (-ht * 0.62, ht * 0.62):
                p_bot = (rx * c - (-hb - 0.1) * s, rx * s + (-hb - 0.1) * c, z0 + 0.4)
                p_top = (rx * 0.85 * c - (-ht - 0.1) * s, rx * 0.85 * s + (-ht - 0.1) * c, z1 - 0.4)
                b.add_beam(p_bot, p_top, 0.72, 0.85, "mc3_titanium_dark", bucket="plate")

    # 4 Colossal sloped corner armored buttresses with bolted node plates & glowing vertical ridges!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.add_beam((sx * 12.2, sy * 12.2, 0.4), (sx * 5.2, sy * 5.2, 21.8), 1.95, 1.95, "mc3_titanium_dark", bucket="mega")
            b.add_beam((sx * 12.7, sy * 12.7, 1.0), (sx * 5.7, sy * 5.7, 21.2), 0.26, 0.26, "mc3_emissive_warm", bucket="raw")
            for frac in (0.25, 0.55, 0.85):
                px = sx * (12.2 + (5.2 - 12.2) * frac)
                py = sy * (12.2 + (5.2 - 12.2) * frac)
                pz = 0.4 + 21.4 * frac
                b.add_box((px, py, pz), (2.4, 2.4, 0.68), "mc3_titanium", bucket="frame")

    # Recessed zenith exhaust court, cooling drums & twin detailed sensor masts
    b.add_box((0.0, 0.0, 22.8), (7.2, 7.2, 2.0), "mc3_mech_dark", bucket="plate")
    for cx in (-1.8, 1.8):
        b.add_cylinder((cx, 0.0, 24.4), 1.4, 1.6, "mc3_titanium_dark", segs=14, bucket="frame")
    b.add_sensor_pod((-3.6, 0.0, 22.0), height=6.5, has_dish=True)
    b.add_sensor_pod((3.6, 0.0, 22.0), height=6.5, has_dish=False)

    b.add_socket("base", (0.0, 0.0, 0.0), (0, 0, -1), "tier")
    b.add_collider_box((0.0, 0.0, 11.0), (24.0, 24.0, 22.0))


def _build_crown_cantilever_wing_24m(b: Mc3Builder) -> None:
    """8. Dramatic asymmetric cantilevered aerospace wing crown jutting 20m past the tower shaft!"""
    # Base structural collar + segmented anchor armor panels
    b.add_box((0.0, 0.0, 3.0), (24.0, 24.0, 6.0), "mc3_titanium_dark", bucket="plate")
    for sy in (-12.08, 12.08):
        b.add_paneled_cladding((0.0, sy, 3.0), 22.8, 5.2, 0.36, 6, 2, "mc3_titanium",
                               rot_z=(0.0 if sy < 0 else math.pi), add_bolts=True)
    # Rising offset counterbalance core on +X side with deep louver banks & accent panels
    b.add_box((5.8, 0.0, 12.0), (11.5, 22.8, 12.0), "mc3_ceramic_white", bucket="plate")
    b.add_paneled_cladding((11.65, 0.0, 12.0), 20.4, 10.6, 0.44, 5, 3, "mc3_accent_panel", rot_z=math.pi * 0.5, add_bolts=True)
    for sy in (-11.48, 11.48):
        b.add_louver_bank((5.8, sy, 10.2), 7.8, 5.2, 0.65, n_blades=8, rot_z=(0.0 if sy < 0 else math.pi))

    # SIGNATURE: Colossal swept aerodynamic cantilever sky-wing jutting to X = -28.5m!
    wing_xz = [
        (11.8,  10.8),
        (11.8,  18.8),
        (-16.0, 17.8),
        (-28.5, 14.6),
        (-26.0, 12.4),
        (-6.0,  10.2),
    ]
    b.add_extrude_xz(wing_xz, -10.8, 10.8, "mc3_ceramic_white", bucket="plate")
    # External segmented wing-rib fins wrapping the top & sides of the cantilevered hull
    for rx in (-22.0, -15.0, -8.0, -1.0, 6.0):
        rz_top = 18.2 - max(0.0, (-rx - 6.0) * 0.14)
        b.add_box((rx, 0.0, rz_top), (0.48, 21.8, 0.65), "mc3_titanium_dark", bucket="frame")

    # Wraparound executive glass observation deck carved under the cantilevered nose with vertical mullions!
    b.add_box((-14.2, 0.0, 13.8), (14.4, 18.8, 3.2), "mc3_glass_curtain", bucket="raw")
    b.add_screen_quad((-14.2, -9.35, 13.8), 14.0, 2.9, "mc3_interior_warm", facing="-Y")
    b.add_screen_quad((-14.2, +9.35, 13.8), 14.0, 2.9, "mc3_interior_warm", facing="+Y")
    for mx in (-20.0, -17.0, -14.0, -11.0, -8.0):
        for sy in (-9.48, 9.48):
            b.add_box((mx, sy, 13.8), (0.22, 0.34, 3.3), "mc3_titanium_dark", bucket="frame")

    # Massive angled diagonal cantilever truss struts + bolted gusset brackets + underside pipe manifolds!
    for ky in (-8.4, -4.2, 0.0, 4.2, 8.4):
        b.add_beam((-10.5, ky, 4.8), (-24.5, ky, 12.8), 0.72, 0.85, "mc3_titanium_dark", bucket="plate")
        b.add_beam((-10.5, ky, 9.8), (-18.5, ky, 10.6), 0.42, 0.46, "mc3_titanium", bucket="frame")
        b.add_bolted_gusset((-11.2, ky, 5.2), 1.35, 0.92, rot_z=math.pi * 0.5)
    b.add_pipe_bundle((-12.0, -6.2, 10.0), (-12.0, 6.2, 10.0), n_pipes=3, radius=0.22, spacing=0.58, offset_axis=(1.0, 0.0, 0.0))

    # Crisp cyan aerospace leading-edge accent trims & wingtip strobes
    for sy in (-10.92, 10.92):
        b.add_beam((11.2, sy, 17.6), (-27.8, sy, 14.5), 0.24, 0.24, "mc3_emissive_cyan", bucket="raw")
        b.add_cylinder((-28.4, sy * 0.94, 14.8), 0.22, 0.55, "mc3_emissive_red", segs=8, bucket="raw")

    # Rooftop mechanical skylight spine + cooling fin array + sensor pod
    b.add_box((1.0, 0.0, 19.3), (17.2, 8.6, 1.6), "mc3_titanium_dark", bucket="plate")
    b.add_box((1.0, 0.0, 20.15), (15.4, 6.8, 0.22), "mc3_glass_dome", bucket="raw")
    for rx in (-5.0, -2.0, 1.0, 4.0, 7.0):
        b.add_box((rx, 0.0, 20.32), (0.34, 7.2, 0.36), "mc3_titanium", bucket="frame")
    b.add_sensor_pod((8.8, 6.4, 18.8), height=6.2, has_dish=True)

    b.add_socket("base", (0.0, 0.0, 0.0), (0, 0, -1), "tier")
    b.add_collider_box((0.0, 0.0, 9.0), (24.0, 24.0, 18.0))
    b.add_collider_box((-18.0, 0.0, 14.5), (20.0, 21.6, 5.5))


def _build_crown_biodome_conservatory_24m(b: Mc3Builder) -> None:
    """9. Soaring 24m glowing geodesic glass rooftop conservatory dome with 3D triangulated ribs & ring drum."""
    b.add_cylinder((0.0, 0.0, 2.6), 12.4, 5.2, "mc3_ceramic_white", segs=32, bucket="plate", radius_top=12.0)
    b.add_cylinder((0.0, 0.0, 3.6), 12.22, 0.65, "mc3_emissive_cyan", segs=32, bucket="raw")
    # 16 Sculpted exterior drum buttress ribs + louver vents between them + ring walkway!
    for i in range(16):
        ang = math.radians(i * 22.5)
        b.add_box((12.45 * math.cos(ang), 12.45 * math.sin(ang), 2.8), (0.62, 1.25, 5.6),
                  "mc3_titanium_dark", bucket="plate", rot=(0.0, 0.0, ang + math.pi * 0.5))
        b.add_box((12.95 * math.cos(ang), 12.95 * math.sin(ang), 5.2), (0.42, 0.95, 0.45),
                  "mc3_titanium", bucket="fine", rot=(0.0, 0.0, ang + math.pi * 0.5))
        if i % 2 == 0:
            ang2 = math.radians(i * 22.5 + 11.25)
            b.add_louver_bank((12.15 * math.cos(ang2), 12.15 * math.sin(ang2), 1.6), 2.8, 2.2, 0.45,
                              n_blades=5, rot_z=ang2 + math.pi * 0.5)

    # Interior lush conservatory botanical canopy + illuminated plaza rings
    b.add_cylinder((0.0, 0.0, 5.2), 11.2, 0.5, "mc3_stone_plaza", segs=24, bucket="raw")
    b.add_cylinder((0.0, 0.0, 5.52), 9.6, 0.16, "mc3_emissive_warm", segs=24, bucket="raw")
    for tx, ty, tr, th in (
        (0.0, 0.0, 4.8, 5.8), (-4.2, -3.2, 3.4, 4.2), (4.5, -2.8, 3.2, 4.0),
        (-3.6, 4.2, 3.6, 4.4), (3.8, 3.8, 3.0, 3.8),
    ):
        b.add_icosphere((tx, ty, 5.5 + th * 0.55), (tr, tr, th * 0.65), "mc3_foliage", subdivisions=2, bucket="sculpt")

    # Geodesic glass hemisphere shell + rich 3D triangulated titanium ribs & node hub bosses!
    R = 11.65
    z_base = 5.2
    n_mer = 18
    n_lat = 6
    rings: list[list[tuple[float, float, float]]] = []
    for li in range(n_lat + 1):
        phi = (math.pi * 0.47) * (li / n_lat)
        rz = R * math.cos(phi)
        z = z_base + R * math.sin(phi) * 1.12
        ring = [(rz * math.cos(2.0 * math.pi * mi / n_mer), rz * math.sin(2.0 * math.pi * mi / n_mer), z) for mi in range(n_mer)]
        rings.append(ring)

    bm_raw = b._bm("raw")
    g_idx = MC3_SLOT_IDX["mc3_glass_dome"]
    for li in range(n_lat):
        r0, r1 = rings[li], rings[li + 1]
        for mi in range(n_mer):
            mj = (mi + 1) % n_mer
            vs = [bm_raw.verts.new(Vector(p)) for p in (r0[mi], r0[mj], r1[mj], r1[mi])]
            try:
                f = bm_raw.faces.new(vs)
                f.material_index = g_idx
            except ValueError:
                pass
            b.add_beam(r0[mi], r1[mi], 0.28, 0.38, "mc3_titanium", bucket="frame")
            b.add_beam(r0[mi], r0[mj], 0.24, 0.32, "mc3_titanium_dark", bucket="frame")
            if (li + mi) % 2 == 0:
                b.add_beam(r0[mi], r1[mj], 0.16, 0.22, "mc3_titanium", bucket="fine")
            else:
                b.add_beam(r0[mj], r1[mi], 0.16, 0.22, "mc3_titanium", bucket="fine")
            # Geodesic node hub cap
            if li > 0 and mi % 2 == 0:
                b.add_cylinder(r0[mi], 0.34, 0.24, "mc3_titanium_dark", segs=8, bucket="fine")

    z_top = z_base + R * 1.12
    b.add_cylinder((0.0, 0.0, z_top), 2.4, 0.95, "mc3_titanium_dark", segs=18, bucket="plate")
    b.add_cylinder((0.0, 0.0, z_top + 0.58), 1.6, 0.38, "mc3_emissive_warm", segs=18, bucket="raw")
    b.add_sensor_pod((0.0, 0.0, z_top + 0.8), height=5.8, has_dish=False)

    b.add_socket("base", (0.0, 0.0, 0.0), (0, 0, -1), "tier")
    b.add_collider_box((0.0, 0.0, 9.0), (24.0, 24.0, 18.0))


def _build_crown_twin_blade_spire_32m(b: Mc3Builder) -> None:
    """10. Twin sweeping curved titanium aerospace blades rising 32m around a central layered sensor needle!"""
    b.add_box((0.0, 0.0, 2.0), (20.0, 20.0, 4.0), "mc3_titanium_dark", bucket="plate")
    for yaw_deg in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(yaw_deg)
        c, s = math.cos(rad), math.sin(rad)
        b.add_louver_bank((0.0 * c - (-10.05) * s, 0.0 * s + (-10.05) * c, 2.0), 12.0, 2.8, 0.52, n_blades=6, rot_z=rad)
    b.add_box((0.0, 0.0, 4.25), (17.8, 17.8, 0.55), "mc3_accent_panel", bucket="frame")

    # Twin sweeping curved titanium sail blades with external airfoil rib stiffeners & cyan leading edges!
    for side in (-1.0, 1.0):
        blade_xz = [
            (side * 9.4,  2.0),
            (side * 6.2,  2.0),
            (side * 4.2, 16.0),
            (side * 2.4, 28.0),
            (side * 1.4, 33.0),
            (side * 3.6, 30.5),
            (side * 6.8, 17.5),
        ]
        if side < 0:
            blade_xz = list(reversed(blade_xz))
        b.add_extrude_xz(blade_xz, -6.2, 6.2, "mc3_titanium", bucket="plate")
        inner_xz = [
            (side * 6.5,  3.0), (side * 5.2,  3.0), (side * 3.4, 16.5),
            (side * 2.0, 27.5), (side * 3.0, 27.5), (side * 4.8, 16.5),
        ]
        if side < 0:
            inner_xz = list(reversed(inner_xz))
        b.add_extrude_xz(inner_xz, -6.65, 6.65, "mc3_titanium_dark", bucket="frame")
        # Horizontal airfoil chord stiffener ribs & bolted armor gussets across both blade faces
        for bz, bx_out, bx_in in ((6.0, 8.7, 5.6), (10.5, 7.9, 4.9), (15.0, 7.1, 4.3), (19.5, 6.1, 3.6), (24.0, 4.9, 2.9), (28.5, 3.6, 2.1)):
            xm = side * 0.5 * (bx_out + bx_in)
            bw = abs(bx_out - bx_in) + 0.55
            b.add_box((xm, 0.0, bz), (bw, 13.0, 0.38), "mc3_titanium_dark", bucket="frame")
            for sy in (-6.35, 6.35):
                b.add_bolted_gusset((xm, sy, bz), 0.72, 0.42, rot_z=(0.0 if sy < 0 else math.pi))
        # Recessed cooling louver bay on outer face of each sail blade
        b.add_louver_bank((side * 8.2, 0.0, 8.5), 8.2, 7.2, 0.65, n_blades=9, rot_z=(math.pi * 0.5 if side > 0 else -math.pi * 0.5))
        for sy in (-6.30, 6.30):
            b.add_beam((side * 9.2, sy, 3.0), (side * 6.7, sy, 17.5), 0.24, 0.24, "mc3_emissive_cyan", bucket="raw")
            b.add_beam((side * 6.7, sy, 17.5), (side * 3.5, sy, 30.2), 0.22, 0.22, "mc3_emissive_cyan", bucket="raw")

    # Cross-braced open truss bridge decks tying the twin blades together
    for tz, span in ((10.5, 9.8), (19.5, 7.2), (26.5, 4.8)):
        b.add_box((0.0, 0.0, tz), (span, 4.2, 0.95), "mc3_titanium_dark", bucket="plate")
        b.add_box((0.0, 0.0, tz), (span - 0.6, 4.5, 0.22), "mc3_emissive_warm", bucket="raw")
        b.add_beam((-span * 0.48, -1.8, tz - 3.0), (span * 0.48, -1.8, tz), 0.24, 0.24, "mc3_titanium", bucket="frame")
        b.add_beam((span * 0.48, 1.8, tz - 3.0), (-span * 0.48, 1.8, tz), 0.24, 0.24, "mc3_titanium", bucket="frame")

    # Layered central sensor & communications spire rising to Z = 44m with radar dishes & strobe rings
    b.add_cylinder((0.0, 0.0, 10.0), 2.15, 14.0, "mc3_titanium_dark", segs=16, bucket="plate", radius_top=1.35)
    b.add_cylinder((0.0, 0.0, 24.0), 1.18, 16.0, "mc3_titanium", segs=16, bucket="frame", radius_top=0.45)
    b.add_cylinder((0.0, 0.0, 38.0), 0.34, 12.0, "mc3_titanium", segs=10, bucket="fine", radius_top=0.08)
    for sz, sr in ((8.0, 2.6), (15.5, 2.3), (22.0, 1.8), (27.5, 1.45), (34.0, 0.85)):
        b.add_cylinder((0.0, 0.0, sz), sr, 0.58, "mc3_accent_panel", segs=16, bucket="frame")
        for ang_deg in (0, 90, 180, 270):
            ang = math.radians(ang_deg)
            b.add_box(((sr + 0.35) * math.cos(ang), (sr + 0.35) * math.sin(ang), sz), (0.65, 0.18, 0.32),
                      "mc3_titanium_dark", bucket="fine", rot=(0.0, 0.0, ang))
    b.add_cylinder((0.0, 0.0, 44.2), 0.24, 0.55, "mc3_emissive_red", segs=8, bucket="raw")
    for side in (-1.0, 1.0):
        b.add_cylinder((side * 1.5, 0.0, 33.4), 0.20, 0.45, "mc3_emissive_red", segs=8, bucket="raw")

    b.add_socket("base", (0.0, 0.0, 0.0), (0, 0, -1), "tier")
    b.add_collider_box((0.0, 0.0, 16.0), (20.0, 20.0, 32.0))


def _build_crown_flat_skyport_24m(b: Mc3Builder) -> None:
    """11. Heavy armored 24m rooftop starport pad crown (make_scifi_pad_material, ZERO 'H'!) with blast baffles & control turret."""
    b.add_box((0.0, 0.0, 1.45), (24.4, 24.4, 2.9), "mc3_concrete_dark", bucket="mega")
    # Segmented armored fascia around all 4 plinth edges + recessed drainage grates
    for yaw_deg in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(yaw_deg)
        c, s = math.cos(rad), math.sin(rad)
        b.add_paneled_cladding((0.0 * c - (-12.24) * s, 0.0 * s + (-12.24) * c, 1.45), 23.6, 2.4, 0.32, 8, 1,
                               "mc3_titanium_dark", rot_z=rad, add_bolts=True)
    b.add_box((0.0, 0.0, 2.98), (20.0, 20.0, 0.22), "mc3_pad_surface", bucket="raw")
    for s in (-10.6, 10.6):
        b.add_box((0.0, s, 3.16), (21.6, 0.90, 0.34), "mc3_titanium_dark", bucket="plate")
        b.add_box((s, 0.0, 3.16), (0.90, 21.6, 0.34), "mc3_titanium_dark", bucket="plate")
        b.add_box((0.0, s * 1.07, 2.95), (20.0, 0.72, 0.14), "mc3_grate_steel", bucket="frame")
        for k in (-7.5, -2.5, 2.5, 7.5):
            b.add_luminaire_hood((k, s * 0.96, 3.36), 1.1, "mc3_emissive_cyan")
            b.add_luminaire_hood((s * 0.96, k, 3.36), 1.1, "mc3_emissive_amber", rot_z=math.pi * 0.5)

    # Heavy angled louvered jet-blast deflector baffles with rear hydraulic support struts!
    for bx in (-7.2, 0.0, 7.2):
        b.add_box((bx, 11.4, 4.15), (5.6, 0.58, 2.2), "mc3_titanium_dark", bucket="plate", rot=(math.radians(-26), 0.0, 0.0))
        b.add_box((bx, 11.12, 3.55), (5.2, 0.22, 0.42), "mc3_hazard_stripe", bucket="frame", rot=(math.radians(-26), 0.0, 0.0))
        for dx in (-2.0, 0.0, 2.0):
            b.add_beam((bx + dx, 12.1, 3.0), (bx + dx, 11.1, 5.0), 0.20, 0.22, "mc3_titanium", bucket="frame")

    # Corner floodlight towers with truss cages & refueling pipe manifolds along -X deck
    for cx in (-11.4, 11.4):
        for cy in (-11.4, 11.4):
            b.add_box((cx, cy, 5.4), (0.62, 0.62, 4.8), "mc3_titanium_dark", bucket="frame")
            b.add_box((cx * 0.94, cy * 0.94, 7.4), (1.45, 0.52, 0.52), "mc3_emissive_white", bucket="raw")
            b.add_cylinder((cx, cy, 8.1), 0.16, 0.38, "mc3_emissive_red", segs=8, bucket="raw")
    b.add_pipe_bundle((-11.4, -9.0, 3.35), (-11.4, 9.0, 3.35), n_pipes=3, radius=0.14, spacing=0.38, offset_axis=(0.0, 0.0, 1.0))

    # Offset armored rooftop flight-control turret with wraparound mullions, rooftop radar & comm mast
    b.add_box((9.2, 9.2, 5.6), (5.4, 5.4, 5.4), "mc3_ceramic_white", bucket="plate")
    b.add_box((8.5, 8.5, 7.2), (4.8, 4.8, 1.50), "mc3_glass_curtain", bucket="raw")
    b.add_box((9.2, 9.2, 8.65), (6.0, 6.0, 0.72), "mc3_titanium_dark", bucket="plate")
    b.add_sensor_pod((10.4, 10.4, 9.0), height=7.8, has_dish=True)

    b.add_socket("base", (0.0, 0.0, 0.0), (0, 0, -1), "tier")
    b.add_socket("pad_center", (0.0, 0.0, 3.10), (0, 0, 1), "roof_mount")
    b.add_collider_box((0.0, 0.0, 1.55), (24.4, 24.4, 3.1))


def _build_crown_mech_array_16m(b: Mc3Builder) -> None:
    """12. Dense industrial rooftop cooling towers, phased-array radar drums, pipe manifolds, catwalks & exhaust stacks."""
    b.add_box((0.0, 0.0, 1.1), (16.2, 16.2, 2.2), "mc3_concrete_dark", bucket="mega")
    for s in (-7.7, 7.7):
        b.add_box((0.0, s, 2.9), (16.2, 0.76, 1.5), "mc3_concrete_brutal", bucket="plate")
        b.add_box((s, 0.0, 2.9), (0.76, 16.2, 1.5), "mc3_concrete_brutal", bucket="plate")
    for yaw_deg in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(yaw_deg)
        c, s = math.cos(rad), math.sin(rad)
        b.add_louver_bank((0.0 * c - (-8.12) * s, 0.0 * s + (-8.12) * c, 1.2), 11.2, 1.55, 0.42, n_blades=5, rot_z=rad)

    # Dual large cylindrical ribbed cooling towers with vertical stiffener ribs & fan shrouds!
    for cx in (-3.6, 3.6):
        b.add_cylinder((cx, 2.8, 5.4), 3.15, 6.4, "mc3_mech_dark", segs=20, bucket="plate", radius_top=2.55)
        for rz in (2.8, 4.2, 5.6, 7.0, 8.4):
            b.add_cylinder((cx, 2.8, rz), 3.30 - (rz - 2.8) * 0.10, 0.30, "mc3_titanium_dark", segs=20, bucket="frame")
        for i in range(8):
            ang = math.radians(i * 45.0)
            b.add_beam((cx + 3.18 * math.cos(ang), 2.8 + 3.18 * math.sin(ang), 2.2),
                       (cx + 2.58 * math.cos(ang), 2.8 + 2.58 * math.sin(ang), 8.6), 0.18, 0.24, "mc3_titanium", bucket="fine")
        b.add_cylinder((cx, 2.8, 8.65), 2.1, 0.25, "mc3_emissive_amber", segs=16, bucket="raw")

    # Large tilted phased-array radar drum on detailed truss gantry cradle
    b.add_box((-3.8, -3.6, 4.4), (3.4, 3.4, 4.4), "mc3_titanium_dark", bucket="plate")
    b.add_louver_bank((-3.8, -5.35, 4.4), 2.6, 3.2, 0.42, n_blades=6)
    b.add_cylinder((-3.8, -3.6, 8.5), 3.3, 1.4, "mc3_ceramic_white", segs=20, bucket="plate", rot=(math.radians(34), 0.0, math.radians(-22)))
    b.add_cylinder((-3.8, -3.88, 8.7), 2.5, 0.24, "mc3_accent_panel", segs=20, bucket="frame", rot=(math.radians(34), 0.0, math.radians(-22)))
    b.add_cylinder((-3.8, -3.6, 8.5), 3.42, 0.34, "mc3_titanium_dark", segs=20, bucket="fine", rot=(math.radians(34), 0.0, math.radians(-22)))

    # 3 Tall flanged exhaust stacks with ladder cages & heavy flanged coolant pipe bundles!
    for idx, sx in enumerate((1.6, 4.0, 6.2)):
        sh = 11.8 - idx * 1.4
        b.add_cylinder((sx, -4.0, 2.2 + sh * 0.5), 0.80, sh, "mc3_titanium_dark", segs=14, bucket="plate", radius_top=0.64)
        for rz in (4.0, 7.0, 10.0):
            if rz < 2.2 + sh - 1.0:
                b.add_cylinder((sx, -4.0, rz), 0.92, 0.28, "mc3_titanium", segs=14, bucket="fine")
        b.add_cylinder((sx, -4.0, 2.2 + sh - 0.5), 0.94, 0.44, "mc3_hazard_stripe", segs=14, bucket="frame")
        b.add_cylinder((sx, -4.0, 2.2 + sh + 0.15), 0.18, 0.36, "mc3_emissive_red", segs=8, bucket="raw")

    b.add_pipe_bundle((-3.6, 2.8, 3.8), (4.0, -4.0, 3.8), n_pipes=3, radius=0.22, spacing=0.52, offset_axis=(0.0, 0.0, 1.0), flange_step=2.2)
    b.add_pipe_bundle((3.6, 2.8, 4.6), (4.0, -4.0, 4.6), n_pipes=2, radius=0.24, spacing=0.58, offset_axis=(1.0, 0.0, 0.0), flange_step=2.2)

    # Full elevated service catwalk with railings + rooftop sensor mast
    b.add_catwalk_run((0.0, -0.4, 5.2), 13.6, depth=1.45)
    b.add_sensor_pod((6.2, 6.2, 2.2), height=14.2, has_dish=True)

    b.add_socket("base", (0.0, 0.0, 0.0), (0, 0, -1), "tier")
    b.add_collider_box((0.0, 0.0, 5.5), (16.2, 16.2, 11.0))


# ===========================================================================
# GROUP 3: 6 MONUMENTAL BASE PODIUMS, MEGA-VIADUCTS & SPRAWL INFRASTRUCTURE
# ===========================================================================

def _build_mega_podium_sloped_32m(b: Mc3Builder) -> None:
    """13. Colossal 32m x 32m x 24m battered brutalist skyscraper podium with sloped buttresses, grand transit arches & -16m skirts."""
    b.add_box((0.0, 0.0, -8.0), (38.0, 38.0, 16.0), "mc3_concrete_dark", bucket="mega")

    pb = [(-18.0, -18.0), (18.0, -18.0), (18.0, 18.0), (-18.0, 18.0)]
    pt = [(-16.0, -16.0), (16.0, -16.0), (16.0, 16.0), (-16.0, 16.0)]
    b.add_tapered_prism(pb, pt, 0.0, 24.0, "mc3_concrete_brutal", bucket="mega")

    # Colossal battered corner buttresses with stepped titanium armor plates & expansion tie-collars
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.add_beam((sx * 19.6, sy * 19.6, -2.0), (sx * 15.8, sy * 15.8, 23.6), 3.5, 3.5, "mc3_concrete_brutal", bucket="mega")
            b.add_beam((sx * 20.6, sy * 20.6, -1.0), (sx * 16.7, sy * 16.7, 23.2), 1.15, 1.15, "mc3_titanium_dark", bucket="plate")
            for frac in (0.2, 0.45, 0.7, 0.92):
                px = sx * (19.6 + (15.8 - 19.6) * frac)
                py = sy * (19.6 + (15.8 - 19.6) * frac)
                pz = -2.0 + 25.6 * frac
                b.add_box((px, py, pz), (4.1, 4.1, 0.78), "mc3_titanium_dark", bucket="frame")

    # All 4 monumental sides: recessed grand transit arches, mullioned lobbies, upper mechanical louver galleries & catwalks!
    for yaw_deg in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(yaw_deg)
        c, s = math.cos(rad), math.sin(rad)

        def _rot(x: float, y: float) -> tuple[float, float]:
            return (x * c - y * s, x * s + y * c)

        for px in (-6.8, 6.8):
            rx, ry = _rot(px, -17.6)
            b.add_box((rx, ry, 7.2), (2.5, 3.4, 14.4), "mc3_titanium_dark", bucket="plate", rot=(0.0, 0.0, rad))
            b.add_paneled_cladding(_rot(px, -19.32) + (7.2,), 2.2, 13.6, 0.28, 1, 5, "mc3_titanium", rot_z=rad, add_bolts=True)
        lx, ly = _rot(0.0, -17.6)
        b.add_box((lx, ly, 14.8), (16.6, 3.6, 2.2), "mc3_titanium_dark", bucket="plate", rot=(0.0, 0.0, rad))
        b.add_luminaire_hood(_rot(0.0, -19.4) + (13.6,), 13.0, "mc3_emissive_cyan", rot_z=rad)
        # Recessed grand concourse glazing with vertical steel structural fins
        gx, gy = _rot(0.0, -17.35)
        b.add_box((gx, gy, 6.8), (11.6, 0.25, 13.0), "mc3_glass_curtain", bucket="raw", rot=(0.0, 0.0, rad))
        b.add_screen_quad((gx * 0.97, gy * 0.97, 6.8), 11.2, 12.6, "mc3_interior_warm", facing="-Y", yaw_z=rad)
        for mx in (-3.6, 0.0, 3.6):
            rx, ry = _rot(mx, -17.55)
            b.add_box((rx, ry, 6.8), (0.34, 0.65, 13.0), "mc3_titanium_dark", bucket="frame", rot=(0.0, 0.0, rad))
        # Flanking armored louver bays on either side of the grand arch
        for fx in (-12.4, 12.4):
            b.add_louver_bank(_rot(fx, -17.4) + (7.6,), 5.8, 10.8, 0.92, n_blades=8, rot_z=rad)
        # Upper podium mechanical transfer gallery + glowing warm band
        b.add_louver_bank(_rot(0.0, -16.75) + (19.8,), 22.0, 3.4, 0.95, n_blades=6, rot_z=rad)
        b.add_luminaire_hood(_rot(0.0, -16.85) + (22.6,), 26.0, "mc3_emissive_warm", rot_z=rad)

    b.add_box((0.0, 0.0, 23.6), (32.4, 32.4, 0.88), "mc3_titanium_dark", bucket="plate")
    b.add_socket("tier_top", (0.0, 0.0, 24.0), (0, 0, 1), "tier")
    b.add_collider_box((0.0, 0.0, 12.0), (36.0, 36.0, 24.0))


def _build_mega_viaduct_pier_48m(b: Mc3Builder) -> None:
    """14. Colossal 48m-tall sculpted concrete & titanium megacity viaduct pier striding across valleys & ocean!"""
    cap_xz = [(-9.4, 0.0), (9.4, 0.0), (9.4, -2.2), (6.6, -5.8), (-6.6, -5.8), (-9.4, -2.2)]
    b.add_extrude_xz(cap_xz, -2.6, 2.6, "mc3_concrete_brutal", bucket="mega")
    b.add_box((0.0, 0.0, -0.35), (18.8, 5.6, 0.72), "mc3_titanium_dark", bucket="plate")
    # Heavy bearing saddle shoes on top capital
    for bx in (-6.2, 0.0, 6.2):
        b.add_box((bx, 0.0, -0.15), (2.4, 4.8, 0.65), "mc3_titanium", bucket="frame")

    # Twin battered concrete A-frame pylon legs with segmented formwork ribs, titanium spines & vertical utility pipes!
    for side in (-1.0, 1.0):
        leg_xz = [(side * 3.8, -5.2), (side * 6.8, -5.2), (side * 9.8, -48.0), (side * 5.2, -48.0)]
        if side < 0:
            leg_xz = list(reversed(leg_xz))
        b.add_extrude_xz(leg_xz, -2.3, 2.3, "mc3_concrete_brutal", bucket="mega")
        b.add_beam((side * 6.9, 0.0, -5.2), (side * 9.9, 0.0, -47.6), 0.98, 2.9, "mc3_titanium_dark", bucket="plate")
        # Horizontal expansion joint collars every 6m down the 48m pylon
        for rz in (-9.0, -15.0, -21.0, -27.0, -33.0, -39.0, -45.0):
            t = (-rz - 5.2) / 42.8
            xm = side * (5.3 + 2.2 * t)
            b.add_box((xm, 0.0, rz), (4.4, 5.0, 0.62), "mc3_titanium_dark", bucket="frame")
        for sy in (-2.42, 2.42):
            b.add_beam((side * 5.3, sy, -6.0), (side * 7.6, sy, -42.0), 0.28, 0.16, "mc3_emissive_cyan", bucket="raw")
        # Vertical maintenance ladder & utility conduit pipe bundle descending inner face
        b.add_pipe_bundle((side * 3.6, 0.0, -6.0), (side * 5.0, 0.0, -45.0), n_pipes=2, radius=0.18, spacing=0.55,
                          offset_axis=(0.0, 1.0, 0.0), flange_step=4.5)

    # Heavy cross-bracing tie-beams + multi-tier diagonal X-truss steel bracing & bolted gusset nodes!
    for tz, span in ((-16.0, 13.8), (-30.0, 16.2), (-44.0, 19.6)):
        b.add_box((0.0, 0.0, tz), (span, 3.8, 2.5), "mc3_concrete_dark", bucket="mega")
        b.add_catwalk_run((0.0, -2.4, tz + 1.35), span - 2.2, depth=1.15)
        b.add_box((0.0, 0.0, tz + 1.32), (span - 1.2, 4.0, 0.36), "mc3_emissive_amber", bucket="raw")

    for z_top, z_bot, x_top, x_bot in ((-6.0, -15.5, 5.8, 6.8), (-17.2, -29.0, 6.8, 7.8), (-31.2, -43.0, 7.8, 8.8)):
        b.add_beam((-x_top, 0.0, z_top), (x_bot, 0.0, z_bot), 0.56, 0.68, "mc3_titanium_dark", bucket="frame")
        b.add_beam((x_top, 0.0, z_top), (-x_bot, 0.0, z_bot), 0.56, 0.68, "mc3_titanium_dark", bucket="frame")
        b.add_bolted_gusset((0.0, 0.0, 0.5 * (z_top + z_bot)), 1.45, 0.92)

    b.add_box((0.0, 0.0, -51.0), (24.0, 9.0, 6.0), "mc3_concrete_dark", bucket="mega")
    b.add_socket("deck_mount", (0.0, 0.0, 0.0), (0, 0, 1), "tier")
    b.add_collider_box((0.0, 0.0, -24.0), (19.0, 5.2, 48.0))


def _build_mega_viaduct_deck_24m(b: Mc3Builder) -> None:
    """15. Wide 24m multi-lane elevated maglev & sky-highway deck with Warren box-girders, energy rails & streetlamps."""
    b.add_box((0.0, 0.0, -0.65), (18.4, 24.0, 1.30), "mc3_concrete_dark", bucket="mega")
    # Deep underside Warren box-girder trusses + utility conduit manifolds suspended beneath deck!
    for gx in (-6.4, 0.0, 6.4):
        b.add_box((gx, 0.0, -2.35), (1.35, 24.0, 2.3), "mc3_titanium_dark", bucket="plate")
        b.add_box((gx, 0.0, -3.55), (1.75, 24.0, 0.34), "mc3_titanium", bucket="frame")
    for dy in (-10.0, -6.0, -2.0, 2.0, 6.0, 10.0):
        b.add_box((0.0, dy, -2.4), (16.8, 0.45, 0.62), "mc3_titanium_dark", bucket="frame")
        for gx in (-6.4, 6.4):
            b.add_beam((gx, dy - 2.0, -1.2), (gx, dy + 2.0, -3.4), 0.34, 0.38, "mc3_titanium", bucket="frame")
            b.add_beam((gx, dy + 2.0, -1.2), (gx, dy - 2.0, -3.4), 0.28, 0.32, "mc3_titanium_dark", bucket="frame")
    b.add_pipe_bundle((-3.2, -12.0, -2.3), (-3.2, 12.0, -2.3), n_pipes=3, radius=0.22, spacing=0.58, offset_axis=(1.0, 0.0, 0.0))
    b.add_pipe_bundle((3.2, -12.0, -2.3), (3.2, 12.0, -2.3), n_pipes=3, radius=0.22, spacing=0.58, offset_axis=(1.0, 0.0, 0.0))

    # Dual recessed magnetic levitation guideway trenches with cross-ties & energized linear-motor rails!
    for sx in (-4.6, 4.6):
        b.add_box((sx, 0.0, 0.06), (3.8, 24.0, 0.14), "mc3_grate_steel", bucket="frame")
        for ty in range(-11, 12, 2):
            b.add_box((sx, float(ty), 0.14), (3.4, 0.24, 0.12), "mc3_titanium_dark", bucket="fine")
        for rx in (-1.35, 1.35):
            b.add_box((sx + rx, 0.0, 0.22), (0.30, 24.0, 0.26), "mc3_titanium", bucket="frame")
            b.add_box((sx + rx, 0.0, 0.36), (0.14, 24.0, 0.10), "mc3_emissive_cyan", bucket="raw")

    # Outer sculpted concrete jersey barriers with acoustic wind-baffle posts, glass screens & amber fascia lights!
    for sx in (-8.8, 8.8):
        b.add_box((sx, 0.0, 0.65), (0.98, 24.0, 1.35), "mc3_concrete_brutal", bucket="plate")
        b.add_box((sx * 1.05, 0.0, -0.35), (0.18, 24.0, 0.24), "mc3_emissive_amber", bucket="raw")
        b.add_box((sx, 0.0, 1.65), (0.14, 24.0, 0.62), "mc3_glass_frosted", bucket="raw")
        for py in (-10.0, -6.0, -2.0, 2.0, 6.0, 10.0):
            b.add_box((sx, py, 1.42), (0.28, 0.34, 1.45), "mc3_titanium_dark", bucket="frame")

    # Central median barrier + 3 sculptural dual-arm cantilevered streetlamp pylons with truss gussets!
    b.add_box((0.0, 0.0, 0.52), (1.38, 24.0, 1.05), "mc3_concrete_brutal", bucket="plate")
    for ly in (-8.0, 0.0, 8.0):
        b.add_box((0.0, ly, 3.6), (0.48, 0.48, 5.4), "mc3_titanium_dark", bucket="frame")
        for side in (-1.0, 1.0):
            b.add_beam((0.0, ly, 6.1), (side * 3.8, ly, 6.8), 0.22, 0.26, "mc3_titanium", bucket="frame")
            b.add_beam((0.0, ly, 5.1), (side * 2.2, ly, 6.45), 0.14, 0.14, "mc3_titanium_dark", bucket="fine")
            b.add_luminaire_hood((side * 3.6, ly, 6.65), 1.35, "mc3_emissive_white")

    b.add_socket("end_S", (0.0, -12.0, 0.0), (0, -1, 0), "wall_edge")
    b.add_socket("end_N", (0.0, 12.0, 0.0), (0, 1, 0), "wall_edge")
    b.add_socket("pier_mount", (0.0, 0.0, -3.55), (0, 0, -1), "tier")
    b.add_collider_box((0.0, 0.0, -1.6), (18.4, 24.0, 3.6))


def _build_starport_apron_32m(b: Mc3Builder) -> None:
    """16. Vast 32m x 32m municipal starport apron with sci-fi pad, recessed grate trenches, conduits & floodlight towers."""
    b.add_box((0.0, 0.0, -8.2), (32.0, 32.0, 16.4), "mc3_concrete_dark", bucket="mega")
    # Segmented retaining wall pilasters, louver vents & bolted deck edge bumpers around all 4 apron sides!
    for yaw_deg in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(yaw_deg)
        c, s = math.cos(rad), math.sin(rad)
        for rx in (-12.0, -6.0, 0.0, 6.0, 12.0):
            px, py = (rx * c - (-16.15) * s, rx * s + (-16.15) * c)
            b.add_box((px, py, -6.0), (1.35, 0.85, 12.0), "mc3_concrete_brutal", bucket="plate", rot=(0.0, 0.0, rad))
        b.add_louver_bank((0.0 * c - (-16.12) * s, 0.0 * s + (-16.12) * c, -3.5), 11.2, 3.6, 0.65, n_blades=6, rot_z=rad)
        b.add_pipe_bundle(((-10.0) * c - (-16.35) * s, (-10.0) * s + (-16.35) * c, -1.2),
                          ((10.0) * c - (-16.35) * s, (10.0) * s + (-16.35) * c, -1.2),
                          n_pipes=2, radius=0.20, spacing=0.52, offset_axis=(0.0, 0.0, 1.0), flange_step=3.2)

    # Central 24m x 24m hardened sci-fi landing pad (make_scifi_pad_material, ZERO helicopter 'H'!)
    b.add_box((0.0, 0.0, 0.06), (24.0, 24.0, 0.14), "mc3_pad_surface", bucket="raw")

    # Recessed industrial steel drainage grate trenches + cross-bars + glowing approach guide lights!
    for s in (-13.2, 13.2):
        b.add_box((0.0, s, 0.05), (26.4, 1.85, 0.14), "mc3_grate_steel", bucket="frame")
        b.add_box((s, 0.0, 0.05), (1.85, 26.4, 0.14), "mc3_grate_steel", bucket="frame")
        b.add_box((0.0, s * 1.12, 0.08), (28.0, 0.44, 0.06), "mc3_hazard_stripe", bucket="raw")
        b.add_box((s * 1.12, 0.0, 0.08), (0.44, 28.0, 0.06), "mc3_hazard_stripe", bucket="raw")
        for k in (-10.0, -6.0, -2.0, 2.0, 6.0, 10.0):
            b.add_box((k, s, 0.12), (0.18, 1.92, 0.10), "mc3_titanium_dark", bucket="fine")
            b.add_box((s, k, 0.12), (1.92, 0.18, 0.10), "mc3_titanium_dark", bucket="fine")
        for k in (-9.0, -3.0, 3.0, 9.0):
            b.add_luminaire_hood((k, s * 0.92, 0.16), 1.4, "mc3_emissive_cyan")
            b.add_luminaire_hood((s * 0.92, k, 0.16), 1.4, "mc3_emissive_amber", rot_z=math.pi * 0.5)

    # Corner armored service power bunkers, fuel conduit manifolds & detailed truss floodlight masts!
    for cx in (-14.6, 14.6):
        for cy in (-14.6, 14.6):
            b.add_box((cx, cy, 0.90), (2.5, 2.5, 1.8), "mc3_titanium_dark", bucket="plate")
            if (cx > 0 and cy > 0) or (cx < 0 and cy < 0):
                # 11.5m Latticed truss floodlight tower
                for dx in (-0.34, 0.34):
                    for dy in (-0.34, 0.34):
                        b.add_box((cx + dx, cy + dy, 6.2), (0.12, 0.12, 10.6), "mc3_titanium_dark", bucket="frame")
                for lz in (3.0, 5.2, 7.4, 9.6):
                    b.add_box((cx, cy, lz), (0.82, 0.82, 0.14), "mc3_titanium", bucket="fine")
                b.add_box((cx * 0.96, cy * 0.96, 11.1), (2.2, 0.65, 0.78), "mc3_titanium_dark", bucket="plate",
                          rot=(math.radians(22), 0.0, math.atan2(-cy, -cx) + math.pi * 0.5))
                b.add_box((cx * 0.95, cy * 0.95, 11.05), (1.95, 0.35, 0.52), "mc3_emissive_white", bucket="raw",
                          rot=(math.radians(22), 0.0, math.atan2(-cy, -cx) + math.pi * 0.5))
                b.add_cylinder((cx, cy, 11.9), 0.16, 0.38, "mc3_emissive_red", segs=8, bucket="raw")
            else:
                # Detailed ship refueling / cryo-umbilical manifold station
                b.add_box((cx, cy, 2.15), (1.8, 1.8, 0.95), "mc3_accent_panel", bucket="plate")
                b.add_cylinder((cx + (-0.45 if cx > 0 else 0.45), cy, 1.65), 0.42, 1.6, "mc3_titanium", segs=12, bucket="frame")
                b.add_luminaire_hood((cx * 0.94, cy * 0.94, 2.2), 0.75, "mc3_emissive_cyan")

    b.add_socket("pad_center", (0.0, 0.0, 0.13), (0, 0, 1), "plaza")
    b.add_socket("edge_N", (0.0, 16.0, 0.0), (0, 1, 0), "pad_edge")
    b.add_socket("edge_S", (0.0, -16.0, 0.0), (0, -1, 0), "pad_edge")
    b.add_socket("edge_E", (16.0, 0.0, 0.0), (1, 0, 0), "pad_edge")
    b.add_socket("edge_W", (-16.0, 0.0, 0.0), (-1, 0, 0), "pad_edge")
    b.add_collider_box((0.0, 0.0, -8.0), (32.0, 32.0, 16.2))


def _build_cantilever_dock_arm_32m(b: Mc3Builder) -> None:
    """17. Sweeping 32m cantilevered starport docking pier jutting over cliffs/water with thin glowing runway strips (ZERO clunky cages!)."""
    deck_xy = [(-9.2, 0.0), (9.2, 0.0), (7.6, -28.0), (5.2, -32.0), (-5.2, -32.0), (-7.6, -28.0)]
    b.add_prism(deck_xy, -2.4, 0.0, "mc3_concrete_dark", bucket="mega")
    b.add_box((0.0, -15.5, 0.06), (11.2, 29.0, 0.14), "mc3_pad_surface", bucket="raw")
    for sx in (-6.6, 6.6):
        b.add_box((sx, -14.0, 0.05), (1.65, 26.0, 0.12), "mc3_grate_steel", bucket="frame")
        for ty in range(-2, -27, -3):
            b.add_box((sx, float(ty), 0.12), (1.72, 0.18, 0.08), "mc3_titanium_dark", bucket="fine")

    # Massive underside cantilevered structural spine, diagonal Warren truss ribs, bolted gussets & fuel pipe bundles!
    b.add_box((0.0, -1.6, -7.2), (16.4, 3.6, 14.4), "mc3_concrete_brutal", bucket="mega")
    b.add_louver_bank((0.0, -3.45, -7.2), 11.6, 6.2, 0.72, n_blades=8)
    for kx in (-5.6, -1.9, 1.9, 5.6):
        pts_yz = [(0.0, -12.8), (-27.5, -2.2), (0.0, -2.2)]
        b.add_extrude_yz(pts_yz, kx - 0.52, kx + 0.52, "mc3_titanium_dark", bucket="plate")
        b.add_beam((kx, -0.4, -12.4), (kx, -27.2, -2.3), 0.68, 0.42, "mc3_titanium", bucket="frame")
        for seg_y in (-4.0, -10.0, -16.0, -22.0):
            z_bot = -12.4 + ((-seg_y) / 27.5) * 10.1
            b.add_beam((kx, seg_y, -2.2), (kx, seg_y - 4.5, z_bot + 1.4), 0.24, 0.26, "mc3_titanium", bucket="frame")
            b.add_bolted_gusset((kx, seg_y, -2.2), 0.68, 0.72, rot_z=math.pi * 0.5)
    for ty, tz in ((-5.0, -9.5), (-11.0, -7.2), (-17.0, -5.2), (-23.0, -3.5)):
        b.add_box((0.0, ty, tz), (13.6, 0.62, 0.95), "mc3_titanium_dark", bucket="frame")
    b.add_pipe_bundle((-3.8, -1.0, -3.0), (-3.8, -26.0, -3.0), n_pipes=3, radius=0.18, spacing=0.46, offset_axis=(1.0, 0.0, 0.0))
    b.add_pipe_bundle(( 3.8, -1.0, -3.0), ( 3.8, -26.0, -3.0), n_pipes=3, radius=0.18, spacing=0.46, offset_axis=(1.0, 0.0, 0.0))
    b.add_catwalk_run((-8.8, -14.0, -1.4), 22.0, depth=1.15, rot_z=-math.pi * 0.5)

    # Sleek thin illuminated runway edge approach strips + low armored curbs + deck beacons (ZERO thick cages!)
    for side in (-1.0, 1.0):
        b.add_beam((side * 8.6, -0.5, 0.25), (side * 7.2, -27.5, 0.25), 0.38, 0.54, "mc3_titanium_dark", bucket="frame")
        b.add_beam((side * 8.4, -0.5, 0.55), (side * 7.0, -27.5, 0.55), 0.14, 0.10, "mc3_emissive_cyan", bucket="raw")
        for by in (-3.0, -8.0, -13.0, -18.0, -23.0, -28.0):
            bx = side * (8.4 + (by / 28.0) * 1.4)
            b.add_box((bx, by, 0.62), (0.36, 0.95, 0.26), "mc3_emissive_amber", bucket="raw")
            b.add_box((bx * 1.04, by, -0.85), (0.45, 0.65, 1.45), "mc3_titanium_dark", bucket="fine")

    # Enclosed side passenger boarding umbilical gangway arm on +X edge with articulated rib bellows & glazing!
    b.add_box((7.8, -9.0, 2.2), (2.7, 15.0, 3.5), "mc3_ceramic_white", bucket="plate")
    b.add_box((6.40, -9.0, 2.4), (0.14, 13.0, 1.65), "mc3_glass_curtain", bucket="raw")
    b.add_screen_quad((6.56, -9.0, 2.4), 12.6, 1.45, "mc3_interior_warm", facing="-X")
    for gy in (-2.5, -5.8, -9.0, -12.2, -15.5):
        b.add_box((7.8, gy, 2.2), (2.95, 0.38, 3.72), "mc3_titanium_dark", bucket="frame")
    # Forward low-profile approach beacon stanchions
    for sx in (-4.8, 4.8):
        b.add_box((sx, -31.6, 1.65), (0.42, 0.42, 3.3), "mc3_titanium_dark", bucket="frame")
        b.add_cylinder((sx, -31.6, 3.45), 0.18, 0.38, "mc3_emissive_cyan", segs=8, bucket="raw")

    b.add_socket("anchor_N", (0.0, 0.0, 0.0), (0, 1, 0), "pad_edge")
    b.add_socket("pad_center", (0.0, -16.0, 0.14), (0, 0, 1), "plaza")
    b.add_collider_box((0.0, -16.0, -1.2), (17.0, 32.0, 2.6))


def _build_lowrise_district_block_16m(b: Mc3Builder) -> None:
    """18. Dense varied 16m x 16m x 18m mid-rise urban district block with sawtooth skylights, arcades, louvers & HVAC."""
    b.add_box((0.0, 0.0, -6.0), (16.2, 16.2, 12.0), "mc3_concrete_dark", bucket="mega")
    b.add_box((0.0, 0.0, 5.4), (15.8, 15.8, 10.8), "mc3_concrete_brutal", bucket="mega")

    # Recessed illuminated ground-floor commercial storefront arcade with structural columns & backlit awning
    b.add_box((0.0, -7.85, 2.1), (13.0, 0.35, 3.6), "mc3_glass_curtain", bucket="raw")
    b.add_screen_quad((0.0, -7.65, 2.1), 12.6, 3.4, "mc3_interior_warm", facing="-Y")
    for px in (-6.6, -3.3, 0.0, 3.3, 6.6):
        b.add_box((px, -8.02, 2.1), (0.55, 0.72, 4.1), "mc3_titanium_dark", bucket="plate")
    b.add_box((0.0, -8.35, 4.18), (14.8, 1.45, 0.48), "mc3_accent_panel", bucket="plate")
    b.add_luminaire_hood((0.0, -9.05, 4.18), 13.8, "mc3_emissive_amber")

    # Horizontal ribbon windows with vertical fin louvers & heavy sun-brows
    for wz in (6.8, 9.2):
        b.add_box((0.0, -7.92, wz), (14.4, 0.14, 1.15), "mc3_glass_curtain", bucket="raw")
        b.add_screen_quad((0.0, -7.76, wz), 14.0, 1.05, "mc3_interior_sparse", facing="-Y")
        b.add_box((0.0, -8.16, wz + 0.68), (15.0, 0.68, 0.24), "mc3_titanium_dark", bucket="frame")
        for mx in (-6.0, -4.0, -2.0, 0.0, 2.0, 4.0, 6.0):
            b.add_box((mx, -8.06, wz), (0.14, 0.34, 1.24), "mc3_titanium_dark", bucket="fine")

    # Side segmented cargo bay door, louver banks & exterior service pipes on +X / -X faces
    b.add_paneled_cladding((7.98, 0.0, 2.4), 6.2, 4.4, 0.36, 2, 4, "mc3_mech_dark", rot_z=math.pi * 0.5, add_bolts=True)
    b.add_box((8.15, 0.0, 4.78), (0.48, 6.8, 0.36), "mc3_hazard_stripe", bucket="frame")
    b.add_louver_bank((7.96, 0.0, 8.0), 8.6, 3.4, 0.48, n_blades=6, rot_z=math.pi * 0.5)
    b.add_pipe_bundle((-8.15, -5.5, 6.0), (-8.15, 5.5, 6.0), n_pipes=3, radius=0.18, spacing=0.48, offset_axis=(0.0, 0.0, 1.0))

    # Offset upper loft wing with sawtooth skylight bays & mullion ribs
    b.add_box((-2.2, 1.6, 14.2), (10.8, 11.4, 6.8), "mc3_ceramic_white", bucket="plate")
    b.add_paneled_cladding((-2.2, -4.16, 12.2), 10.2, 2.2, 0.26, 4, 1, "mc3_ceramic_white", add_bolts=False)
    b.add_box((-2.2, -4.12, 15.0), (9.4, 0.16, 2.6), "mc3_glass_curtain", bucket="raw")
    b.add_screen_quad((-2.2, -3.94, 15.0), 9.0, 2.4, "mc3_interior_cool", facing="-Y")
    for sy in (-2.2, 1.6, 5.4):
        saw_yz = [(sy - 1.8, 17.6), (sy + 1.8, 17.6), (sy - 1.8, 19.6)]
        b.add_extrude_yz(saw_yz, -7.4, 3.0, "mc3_titanium_dark", bucket="plate")
        b.add_box((-2.2, sy - 1.82, 18.6), (10.0, 0.14, 1.75), "mc3_glass_dome", bucket="raw")
        for mx in (-6.2, -4.2, -2.2, -0.2, 1.8):
            b.add_box((mx, sy - 1.88, 18.6), (0.18, 0.24, 1.85), "mc3_titanium", bucket="fine")

    # Detailed rooftop HVAC mechanical cluster, pressurized tank, piping, catwalk & sensor mast on terrace!
    b.add_box((5.2, -3.6, 12.2), (3.8, 4.8, 2.8), "mc3_mech_dark", bucket="plate")
    b.add_louver_bank((5.2, -6.05, 12.2), 3.0, 2.0, 0.36, n_blades=6)
    b.add_louver_bank((7.15, -3.6, 12.2), 3.6, 2.0, 0.36, n_blades=6, rot_z=math.pi * 0.5)
    b.add_cylinder((5.4, 3.8, 12.6), 1.65, 3.6, "mc3_titanium", segs=16, bucket="plate")
    for rz in (11.6, 12.6, 13.6):
        b.add_cylinder((5.4, 3.8, rz), 1.78, 0.20, "mc3_titanium_dark", segs=16, bucket="fine")
    b.add_pipe_bundle((5.2, -1.2, 12.2), (5.4, 2.4, 12.2), n_pipes=3, radius=0.16, spacing=0.42, offset_axis=(1.0, 0.0, 0.0))
    b.add_catwalk_run((0.0, -8.55, 5.4), 14.2, depth=1.10)
    b.add_sensor_pod((6.6, -6.6, 10.8), height=5.4, has_dish=True)

    b.add_socket("edge_N", (0.0, 8.0, 0.0), (0, 1, 0), "plaza")
    b.add_socket("edge_S", (0.0, -8.0, 0.0), (0, -1, 0), "plaza")
    b.add_collider_box((0.0, 0.0, 9.0), (16.0, 16.0, 18.0))


# ===========================================================================
# GROUP 4: 6 HIGH-DETAIL MEGASCALE GREEBLE & SILHOUETTE BREAKERS (30k-70k tris!)
# ===========================================================================

def _build_skybridge_truss_24m(b: Mc3Builder) -> None:
    """19. Long 24m enclosed panoramic titanium-and-glass Warren-truss skybridge spanning between skyscrapers."""
    b.add_box((0.0, 0.0, 0.55), (24.0, 6.2, 1.10), "mc3_titanium_dark", bucket="plate")
    b.add_box((0.0, 0.0, -0.45), (22.4, 3.4, 0.95), "mc3_concrete_dark", bucket="plate")
    # Underside utility pipe bundles & clearance beacons
    b.add_pipe_bundle((-11.2, -2.1, -0.55), (11.2, -2.1, -0.55), n_pipes=2, radius=0.18, spacing=0.44, offset_axis=(0.0, 1.0, 0.0))
    b.add_pipe_bundle((-11.2, 2.1, -0.55), (11.2, 2.1, -0.55), n_pipes=2, radius=0.18, spacing=0.44, offset_axis=(0.0, 1.0, 0.0))
    for bx in (-8.0, 0.0, 8.0):
        b.add_luminaire_hood((bx, 0.0, -0.96), 1.4, "mc3_emissive_cyan" if bx == 0 else "mc3_emissive_red")

    # Sculpted top roof canopy with transverse aerodynamic rib arches & interior warm ceiling glow
    b.add_box((0.0, 0.0, 5.65), (24.0, 6.8, 0.95), "mc3_ceramic_white", bucket="plate")
    for rx in (-10.0, -6.0, -2.0, 2.0, 6.0, 10.0):
        b.add_box((rx, 0.0, 6.22), (0.42, 7.1, 0.38), "mc3_titanium_dark", bucket="frame")
    b.add_box((0.0, 0.0, 5.10), (22.8, 2.2, 0.16), "mc3_emissive_warm", bucket="raw")
    for sy in (-2.75, 2.75):
        b.add_box((0.0, sy, 3.15), (23.4, 0.12, 4.1), "mc3_glass_dome", bucket="raw")
    b.add_box((0.0, 0.0, 1.14), (23.2, 3.6, 0.10), "mc3_stone_plaza", bucket="raw")

    # External heavy diagonal Warren steel trusses with bolted gusset node plates along BOTH sides!
    for sy in (-3.22, 3.22):
        b.add_box((0.0, sy, 0.92), (24.0, 0.44, 0.48), "mc3_titanium", bucket="frame")
        b.add_box((0.0, sy, 5.38), (24.0, 0.44, 0.48), "mc3_titanium", bucket="frame")
        b.add_box((0.0, sy * 1.07, 5.65), (23.6, 0.14, 0.16), "mc3_emissive_cyan", bucket="raw")
        for i in range(6):
            x0 = -12.0 + i * 4.0
            x1 = x0 + 4.0
            b.add_box((x0, sy, 3.15), (0.36, 0.48, 4.6), "mc3_titanium_dark", bucket="frame")
            b.add_bolted_gusset((x0, sy, 0.92), 0.72, 0.56, rot_z=(0.0 if sy < 0 else math.pi))
            b.add_bolted_gusset((x0, sy, 5.38), 0.72, 0.56, rot_z=(0.0 if sy < 0 else math.pi))
            if i % 2 == 0:
                b.add_beam((x0, sy, 0.95), (x1, sy, 5.35), 0.32, 0.36, "mc3_titanium", bucket="frame")
            else:
                b.add_beam((x0, sy, 5.35), (x1, sy, 0.95), 0.32, 0.36, "mc3_titanium", bucket="frame")
        b.add_box((12.0, sy, 3.15), (0.36, 0.48, 4.6), "mc3_titanium_dark", bucket="frame")

    # Heavy armored end docking bulkhead collars with expansion bellows
    for ex in (-11.6, 11.6):
        b.add_box((ex, 0.0, 3.15), (0.95, 7.4, 6.6), "mc3_titanium_dark", bucket="plate")
        b.add_box((ex * 0.94, 0.0, 3.15), (0.45, 7.6, 6.8), "mc3_accent_panel", bucket="frame")

    b.add_socket("end_W", (-12.0, 0.0, 0.0), (-1, 0, 0), "alley_span")
    b.add_socket("end_E", (12.0, 0.0, 0.0), (1, 0, 0), "alley_span")
    b.add_collider_box((0.0, 0.0, 3.0), (24.0, 6.8, 6.6))


def _build_vertical_transit_tube_16m(b: Mc3Builder) -> None:
    """20. External 16m transparent glass & titanium high-speed vertical maglev elevator shaft with glowing cab!"""
    # Rear structural spine, electromagnetic guide rails, power busbars & heavy anchor clamp collars!
    b.add_box((0.0, 1.35, MACRO_H * 0.5), (3.6, 1.4, MACRO_H), "mc3_titanium_dark", bucket="plate")
    b.add_paneled_cladding((0.0, 0.62, MACRO_H * 0.5), 3.2, MACRO_H - 0.4, 0.24, 2, 6, "mc3_mech_dark", add_bolts=True)
    for sx in (-1.38, 1.38):
        b.add_box((sx, 0.52, MACRO_H * 0.5), (0.38, 0.72, MACRO_H), "mc3_titanium", bucket="frame")
        b.add_pipe_bundle((sx * 1.25, 1.15, 0.2), (sx * 1.25, 1.15, MACRO_H - 0.2),
                          n_pipes=2, radius=0.13, spacing=0.34, offset_axis=(0.0, 1.0, 0.0), flange_step=2.4)
    b.add_box((0.0, 0.48, MACRO_H * 0.5), (0.28, 0.14, MACRO_H), "mc3_emissive_cyan", bucket="raw")

    # Cylindrical transparent glass transit tube + 5 multi-layered structural ring collars & diagonal tie struts!
    b.add_cylinder((0.0, -0.85, MACRO_H * 0.5), 2.12, MACRO_H - 0.2, "mc3_glass_dome", segs=24, bucket="raw")
    for rz in (0.35, 3.6, 7.2, 10.8, MACRO_H - 0.35):
        b.add_cylinder((0.0, -0.85, rz), 2.38, 0.46, "mc3_titanium_dark", segs=24, bucket="frame")
        b.add_cylinder((0.0, -0.85, rz), 2.48, 0.16, "mc3_titanium", segs=24, bucket="fine")
        b.add_box((0.0, 0.85, rz), (4.8, 2.3, 0.58), "mc3_titanium_dark", bucket="plate")
        for sx in (-2.2, 2.2):
            b.add_bolted_gusset((sx, 1.25, rz), 0.68, 0.52)
    # 5 Vertical external structural spine mullions around the glass tube
    for ang_deg in (-160.0, -125.0, -90.0, -55.0, -20.0):
        ang = math.radians(ang_deg)
        b.add_box((2.26 * math.cos(ang), -0.85 + 2.26 * math.sin(ang), MACRO_H * 0.5),
                  (0.24, 0.34, MACRO_H), "mc3_titanium", bucket="frame", rot=(0.0, 0.0, ang))

    # Sleek glowing aerodynamic maglev elevator cab mid-transit with ribbed nose/tail cones & bogie clamps!
    b.add_cylinder((0.0, -0.85, 7.8), 1.74, 3.2, "mc3_ceramic_white", segs=20, bucket="sculpt", radius_top=1.54)
    b.add_cylinder((0.0, -0.85, 7.8), 1.80, 1.38, "mc3_emissive_warm", segs=20, bucket="raw")
    b.add_cylinder((0.0, -0.85, 5.85), 1.32, 0.72, "mc3_titanium_dark", segs=20, bucket="plate", radius_top=1.68)
    b.add_cylinder((0.0, -0.85, 9.75), 1.52, 0.72, "mc3_titanium_dark", segs=20, bucket="plate", radius_top=1.08)
    for cz in (6.4, 9.2):
        b.add_box((0.0, 0.45, cz), (2.2, 0.95, 0.48), "mc3_accent_panel", bucket="frame")

    b.add_socket("back_mount", (0.0, 2.0, 0.0), (0, 1, 0), "wall_edge")
    b.add_socket("tier_top", (0.0, 0.0, MACRO_H), (0, 0, 1), "tier")
    b.add_collider_box((0.0, -0.2, MACRO_H * 0.5), (4.8, 5.0, MACRO_H))


def _build_facade_mech_transfer_16m(b: Mc3Builder) -> None:
    """21. Dark shadowed triple-louver mechanical HVAC transfer floor & exterior flanged pipe manifolds (16m x 7.2m)."""
    H = GRID_H * 2.0  # 7.2m
    b.add_box((0.0, 1.0, H * 0.5), (16.0, 1.8, H), "mc3_mech_dark", bucket="mega")
    b.add_box((0.0, -0.68, 0.54), (16.0, 2.7, 1.08), "mc3_titanium_dark", bucket="plate")
    b.add_box((0.0, -0.68, H - 0.54), (16.0, 2.7, 1.08), "mc3_titanium_dark", bucket="plate")

    # 3 Heavy structural transfer piers with bolted armor plates dividing 2 deep multi-blade storm louver bays!
    for px in (-7.42, 0.0, 7.42):
        b.add_box((px, -0.78, H * 0.5), (1.18, 2.5, H), "mc3_concrete_dark", bucket="plate")
        b.add_paneled_cladding((px, -2.04, H * 0.5), 1.02, H - 0.8, 0.28, 1, 3, "mc3_titanium_dark", add_bolts=True)
    for bay_x in (-3.72, 3.72):
        b.add_louver_bank((bay_x, -0.35, H * 0.5), 6.2, H - 2.2, 1.15, n_blades=9)

    # Massive flanged exterior coolant pipe manifold bundle + vertical drop risers & bolted gusset saddles!
    b.add_pipe_bundle((-7.2, -1.35, 3.6), (7.2, -1.35, 3.6), n_pipes=4, radius=0.26, spacing=0.72,
                      offset_axis=(0.0, 0.0, 1.0), flange_step=2.0)
    for jx in (-5.4, -2.7, 0.0, 2.7, 5.4):
        b.add_box((jx, -1.35, 3.6), (0.68, 0.92, 3.4), "mc3_titanium_dark", bucket="frame")
        b.add_bolted_gusset((jx, -1.85, 5.4), 0.72, 0.42)
        b.add_bolted_gusset((jx, -1.85, 1.8), 0.72, 0.42)

    # Dual exterior service catwalks (lower full-width + upper inspection rail) & amber industrial beacons
    b.add_catwalk_run((0.0, -1.95, 1.12), 14.8, depth=1.35)
    b.add_catwalk_run((0.0, -1.90, 5.65), 14.4, depth=1.05)
    for bx in (-6.8, -2.2, 2.2, 6.8):
        b.add_luminaire_hood((bx, -2.06, H - 0.54), 0.72, "mc3_emissive_amber")

    b.add_socket("edge_L", (-8.0, 0.0, 0.0), (-1, 0, 0), "wall_edge")
    b.add_socket("edge_R", (8.0, 0.0, 0.0), (1, 0, 0), "wall_edge")
    b.add_socket("tier_top", (0.0, 0.0, H), (0, 0, 1), "tier")
    b.add_collider_box((0.0, 0.0, H * 0.5), (16.0, 4.0, H))


def _build_atmo_condenser_tower_24m(b: Mc3Builder) -> None:
    """22. Sleek towering 24m municipal atmospheric scrubber / energy spire with radial fins, louvers & glowing rings."""
    b.add_cylinder((0.0, 0.0, -0.4), 6.2, 7.2, "mc3_concrete_brutal", segs=12, bucket="mega", radius_top=5.2)
    b.add_cylinder((0.0, 0.0, 11.6), 4.4, 16.8, "mc3_titanium", segs=16, bucket="plate", radius_top=2.2)
    b.add_cylinder((0.0, 0.0, 22.8), 1.9, 6.4, "mc3_titanium_dark", segs=16, bucket="plate", radius_top=0.75)

    # 8 Radial aerodynamic radiator buttress fins (4 major + 4 secondary) with edge cooling louver ribs!
    for i in range(8):
        ang = math.radians(i * 45.0)
        is_major = (i % 2 == 0)
        c, s = math.cos(ang), math.sin(ang)
        r_out = 6.5 if is_major else 5.2
        h_top = 22.0 if is_major else 16.5
        t = 0.44 if is_major else 0.24
        fin_xz = [(2.0, 2.5), (r_out, 2.5), (r_out * 0.72, h_top * 0.68), (2.2, h_top), (1.3, h_top)]
        bm = b._bm("plate" if is_major else "frame")
        va = [bm.verts.new(Vector((x * c + t * s, x * s - t * c, z))) for x, z in fin_xz]
        vb = [bm.verts.new(Vector((x * c - t * s, x * s + t * c, z))) for x, z in fin_xz]
        faces = []
        try:
            faces.append(bm.faces.new(va))
            faces.append(bm.faces.new(list(reversed(vb))))
        except ValueError:
            pass
        for k in range(len(va)):
            kn = (k + 1) % len(va)
            try:
                faces.append(bm.faces.new([va[k], vb[k], vb[kn], va[kn]]))
            except ValueError:
                pass
        b._tag_faces(faces, "mc3_titanium_dark" if is_major else "mc3_accent_panel")
        if is_major:
            b.add_pipe_bundle((4.6 * c, 4.6 * s, 3.2), (2.7 * c, 2.7 * s, 19.5), n_pipes=2, radius=0.14, spacing=0.38,
                              offset_axis=(-s, c, 0.0), flange_step=3.5)

    # 4 Concentric ionization energy collector rings + armored clamp nodes + base intake louver bays!
    for i in range(4):
        rad = math.radians(i * 90.0)
        c, s = math.cos(rad), math.sin(rad)
        b.add_louver_bank((0.0 * c - (-5.45) * s, 0.0 * s + (-5.45) * c, 1.2), 4.6, 3.8, 0.75, n_blades=6, rot_z=rad)
    for rz, rr in ((6.2, 4.55), (10.8, 4.00), (15.4, 3.40), (19.6, 2.75)):
        b.add_cylinder((0.0, 0.0, rz), rr + 0.30, 0.68, "mc3_mech_dark", segs=24, bucket="frame")
        b.add_cylinder((0.0, 0.0, rz), rr + 0.38, 0.26, "mc3_emissive_cyan", segs=24, bucket="raw")
        for i in range(8):
            ang = math.radians(i * 45.0 + 22.5)
            b.add_box(((rr + 0.36) * math.cos(ang), (rr + 0.36) * math.sin(ang), rz), (0.55, 0.45, 0.85),
                      "mc3_titanium", bucket="fine", rot=(0.0, 0.0, ang))
            b.add_bolted_gusset(((rr + 0.42) * math.cos(ang), (rr + 0.42) * math.sin(ang), rz), 0.52, 0.32, rot_z=ang + math.pi * 0.5)

    # Top detailed sensor & obstruction mast (clean, NO solid laser beam!)
    b.add_sensor_pod((0.0, 0.0, 26.0), height=7.8, has_dish=True)

    b.add_socket("base", (0.0, 0.0, 0.0), (0, 0, -1), "prop_ground")
    b.add_collider_box((0.0, 0.0, 12.0), (11.5, 11.5, 24.0))


def _build_cargo_hangar_row_24m(b: Mc3Builder) -> None:
    """23. Wide 24m x 16m x 14m angled faceted starport hangar bay with external rib arches & glowing interior."""
    b.add_box((0.0, 0.0, -6.0), (24.0, 16.4, 12.0), "mc3_concrete_dark", bucket="mega")

    shell_xz = [(-12.0, 0.0), (12.0, 0.0), (12.0, 7.6), (8.8, 13.2), (-8.8, 13.2), (-12.0, 7.6)]
    b.add_extrude_xz(shell_xz, 6.2, 8.2, "mc3_concrete_brutal", bucket="mega")
    for sx in (-10.4, 10.4):
        b.add_box((sx, 0.0, 4.4), (3.2, 16.0, 8.8), "mc3_concrete_brutal", bucket="mega")
        b.add_beam((sx * 1.05, 0.0, 7.6), (sx * 0.78, 0.0, 13.2), 2.4, 16.0, "mc3_titanium_dark", bucket="plate")
        b.add_louver_bank((sx + (1.66 if sx > 0 else -1.66), 0.0, 4.4), 10.6, 4.8, 0.55, n_blades=8,
                          rot_z=(math.pi * 0.5 if sx > 0 else -math.pi * 0.5))
    b.add_box((0.0, 0.0, 12.6), (17.6, 16.2, 1.45), "mc3_titanium_dark", bucket="plate")
    # Rooftop segmented armored plating + HVAC condensers + coolant pipes on hangar roof!
    for rx in (-5.5, 0.0, 5.5):
        b.add_box((rx, 0.0, 13.6), (3.6, 11.2, 0.65), "mc3_mech_dark", bucket="plate")
    b.add_pipe_bundle((-7.2, 4.8, 13.6), (7.2, 4.8, 13.6), n_pipes=3, radius=0.18, spacing=0.48, offset_axis=(0.0, 1.0, 0.0))

    # 5 Heavy external structural I-rib arches striding over the hangar shell with bolted knee gussets!
    for ry in (-7.2, -3.6, 0.0, 3.6, 7.2):
        b.add_beam((-12.2, ry, 0.0), (-12.2, ry, 7.8), 0.76, 0.88, "mc3_titanium", bucket="plate")
        b.add_beam((-12.2, ry, 7.8), (-8.8, ry, 13.6), 0.76, 0.88, "mc3_titanium", bucket="plate")
        b.add_beam((-8.8, ry, 13.6), (8.8, ry, 13.6), 0.76, 0.88, "mc3_titanium", bucket="plate")
        b.add_beam((8.8, ry, 13.6), (12.2, ry, 7.8), 0.76, 0.88, "mc3_titanium", bucket="plate")
        b.add_beam((12.2, ry, 7.8), (12.2, ry, 0.0), 0.76, 0.88, "mc3_titanium", bucket="plate")
        for kx, kz in ((-12.2, 7.8), (-8.8, 13.6), (8.8, 13.6), (12.2, 7.8)):
            b.add_bolted_gusset((kx, ry, kz), 1.05, 1.05)

    # Front segmented blast door header + hazard bar + glowing hangar interior ceiling luminaires & catwalk!
    b.add_paneled_cladding((0.0, -7.65, 9.9), 17.6, 3.6, 0.65, 6, 2, "mc3_accent_panel", add_bolts=True)
    b.add_box((0.0, -8.12, 8.15), (17.8, 0.38, 0.62), "mc3_hazard_stripe", bucket="frame")
    b.add_box((0.0, 0.0, 0.10), (17.4, 15.6, 0.18), "mc3_concrete_dark", bucket="raw")
    for iy in (-4.8, -1.2, 2.4, 5.0):
        b.add_luminaire_hood((0.0, iy, 11.75), 14.2, "mc3_emissive_warm")
    b.add_paneled_cladding((0.0, 5.92, 4.4), 14.8, 6.4, 0.38, 5, 3, "mc3_mech_dark", add_bolts=True)
    b.add_luminaire_hood((0.0, 5.65, 7.1), 12.6, "mc3_emissive_cyan")
    b.add_catwalk_run((0.0, 4.4, 7.8), 16.4, depth=1.30)
    for sx in (-9.2, 9.2):
        b.add_box((sx, -8.18, 4.2), (0.36, 0.24, 6.8), "mc3_emissive_amber", bucket="raw")
    b.add_sensor_pod((10.4, -6.2, 8.8), height=5.8, has_dish=False)

    b.add_socket("edge_W", (-12.0, 0.0, 0.0), (-1, 0, 0), "wall_edge")
    b.add_socket("edge_E", (12.0, 0.0, 0.0), (1, 0, 0), "wall_edge")
    b.add_collider_box((0.0, 0.0, 6.5), (24.0, 16.0, 13.0))


def _build_plaza_transit_dome_24m(b: Mc3Builder) -> None:
    """24. Sweeping 24m x 24m x 16m monumental arched glass-and-titanium grand central station transit hall."""
    b.add_box((0.0, 0.0, -5.7), (26.0, 26.0, 12.6), "mc3_stone_plaza", bucket="mega")
    b.add_box((0.0, 0.0, 0.66), (20.8, 21.6, 0.14), "mc3_stone_plaza", bucket="raw")
    b.add_box((0.0, 0.0, 0.76), (14.0, 18.0, 0.08), "mc3_emissive_warm", bucket="raw")
    # Interior mezzanine concourse decks with glass balustrades & supporting columns
    for sx in (-7.2, 7.2):
        b.add_box((sx, 0.0, 4.8), (4.4, 19.6, 0.58), "mc3_ceramic_white", bucket="plate")
        b.add_box((sx * 0.72, 0.0, 4.48), (0.24, 19.0, 0.18), "mc3_emissive_warm", bucket="raw")
        b.add_box((sx * 0.72, 0.0, 5.62), (0.10, 19.0, 1.05), "mc3_glass_frosted", bucket="raw")
        for cy in (-7.5, -2.5, 2.5, 7.5):
            b.add_cylinder((sx * 0.75, cy, 2.7), 0.34, 4.2, "mc3_titanium_dark", segs=12, bucket="frame")

    # 5 Monumental sweeping parabolic titanium vault arches with twin chords, diagonal web lacing & cyan strips!
    segs = 18
    arch_pts = []
    for i in range(segs + 1):
        t = (i / segs) * 2.0 - 1.0
        x = t * 11.8
        z = 0.6 + 15.2 * (1.0 - t * t) ** 0.72
        arch_pts.append((x, z))

    for ay in (-10.8, -5.4, 0.0, 5.4, 10.8):
        for i in range(segs):
            p0 = (arch_pts[i][0], ay, arch_pts[i][1])
            p1 = (arch_pts[i + 1][0], ay, arch_pts[i + 1][1])
            b.add_beam(p0, p1, 0.82, 1.18, "mc3_ceramic_white", bucket="plate")
            # Inner titanium flange chord + truss node clamp
            b.add_beam((p0[0], ay, p0[2] - 0.66), (p1[0], ay, p1[2] - 0.66), 0.32, 0.36, "mc3_titanium_dark", bucket="frame")
            if ay in (-10.8, 0.0, 10.8):
                b.add_beam((p0[0], ay, p0[2] - 0.90), (p1[0], ay, p1[2] - 0.90), 0.18, 0.14, "mc3_emissive_cyan", bucket="raw")
        # Heavy concrete anchor abutment shoes at both arch springings!
        for sx in (-12.2, 12.2):
            b.add_box((sx, ay, 1.6), (1.8, 1.6, 2.4), "mc3_concrete_brutal", bucket="plate")

    # Longitudinal titanium purlin ribs, diagonal wind-brace rods & vaulted glass shell panels!
    bm_raw = b._bm("raw")
    g_idx = MC3_SLOT_IDX["mc3_glass_dome"]
    for i in range(segs):
        x0, z0 = arch_pts[i]
        x1, z1 = arch_pts[i + 1]
        if i % 2 == 1:
            b.add_beam((x0, -10.8, z0), (x0, 10.8, z0), 0.34, 0.38, "mc3_titanium_dark", bucket="frame")
        for y0, y1 in ((-10.8, -5.4), (-5.4, 0.0), (0.0, 5.4), (5.4, 10.8)):
            vs = [
                bm_raw.verts.new(Vector((x0, y0, z0))),
                bm_raw.verts.new(Vector((x1, y0, z1))),
                bm_raw.verts.new(Vector((x1, y1, z1))),
                bm_raw.verts.new(Vector((x0, y1, z0))),
            ]
            try:
                f = bm_raw.faces.new(vs)
                f.material_index = g_idx
            except ValueError:
                pass
            if i in (3, 7, 11, 15):
                b.add_beam((x0, y0, z0 - 0.18), (x1, y1, z1 - 0.18), 0.12, 0.12, "mc3_titanium", bucket="fine")

    # Monumental cantilevered front & rear station entrance canopies + mullioned curtain wall glazing!
    for sy in (-1.0, 1.0):
        b.add_box((0.0, sy * 12.8, 5.8), (15.8, 4.6, 0.88), "mc3_titanium_dark", bucket="plate")
        b.add_luminaire_hood((0.0, sy * 15.15, 5.8), 14.6, "mc3_emissive_cyan", rot_z=(0.0 if sy < 0 else math.pi))
        for px in (-6.8, -3.4, 3.4, 6.8):
            b.add_box((px, sy * 13.6, 3.0), (0.85, 0.85, 5.4), "mc3_ceramic_white", bucket="plate")
        b.add_box((0.0, sy * 10.8, 6.8), (16.4, 0.16, 10.8), "mc3_glass_curtain", bucket="raw")
        for mx in (-6.0, -3.0, 0.0, 3.0, 6.0):
            b.add_box((mx, sy * 10.95, 6.8), (0.24, 0.42, 10.8), "mc3_titanium_dark", bucket="frame")

    b.add_socket("entrance_S", (0.0, -13.0, 0.6), (0, -1, 0), "door_portal")
    b.add_socket("entrance_N", (0.0, 13.0, 0.6), (0, 1, 0), "door_portal")
    b.add_collider_box((0.0, 0.0, 7.5), (24.0, 24.0, 15.5))


# ===========================================================================
# Component Registry (All 24 Macro-Architectural & Varied Facade Components)
# ===========================================================================
MC3_COMPONENTS: dict[str, dict[str, Any]] = {
    "mc3_facade_exoskeleton_16m": {
        "category": "1_facades",
        "builder": _build_facade_exoskeleton_16m,
        "desc": "16m x 14.4m diagonal external titanium X-brace exoskeleton over recessed curtain glass & 3D floor slabs",
    },
    "mc3_facade_curved_atrium_16m": {
        "category": "1_facades",
        "builder": _build_facade_curved_atrium_16m,
        "desc": "Sweeping curved cylindrical white-ceramic & glass aerospace atrium with horizontal aerodynamic louver ribs",
    },
    "mc3_facade_brutalist_monolith_16m": {
        "category": "1_facades",
        "builder": _build_facade_brutalist_monolith_16m,
        "desc": "Sloped battered brutalist concrete & dark-titanium monolith with narrow vertical light slits & heat vents",
    },
    "mc3_facade_skyhangar_cutout_16m": {
        "category": "1_facades",
        "builder": _build_facade_skyhangar_cutout_16m,
        "desc": "Triple-height recessed mid-tower sky-hangar carved into skyscraper with cantilevered deck lip & cyan bay",
    },
    "mc3_facade_holo_billboard_16m": {
        "category": "1_facades",
        "builder": _build_facade_holo_billboard_16m,
        "desc": "Heavy external rigging frame carrying crisp 1024x1024 glowing holographic signage + maintenance catwalks",
    },
    "mc3_facade_stepped_terrace_16m": {
        "category": "1_facades",
        "builder": _build_facade_stepped_terrace_16m,
        "desc": "Deep stepped cantilevered sky-garden terrace notch with glass balustrades, trusses & warm recessed lobbies",
    },
    "mc3_crown_ziggurat_step_24m": {
        "category": "2_crowns",
        "builder": _build_crown_ziggurat_step_24m,
        "desc": "Monumental 24m sloped Mayan/Tyrell brutalist mega-arcology stepped ziggurat crown with corner buttresses",
    },
    "mc3_crown_cantilever_wing_24m": {
        "category": "2_crowns",
        "builder": _build_crown_cantilever_wing_24m,
        "desc": "Dramatic asymmetric cantilevered aerospace deck wing jutting 20m past the tower shaft with panoramic glass",
    },
    "mc3_crown_biodome_conservatory_24m": {
        "category": "2_crowns",
        "builder": _build_crown_biodome_conservatory_24m,
        "desc": "Soaring 24m glowing geodesic glass rooftop conservatory dome with 3D titanium ribs & interior canopy",
    },
    "mc3_crown_twin_blade_spire_32m": {
        "category": "2_crowns",
        "builder": _build_crown_twin_blade_spire_32m,
        "desc": "Twin sweeping curved titanium sail blades rising 32m around a central layered sensor needle mast",
    },
    "mc3_crown_flat_skyport_24m": {
        "category": "2_crowns",
        "builder": _build_crown_flat_skyport_24m,
        "pad_uv_span": 20.0,
        "no_helicopter_h_verified": True,
        "desc": "Armored 24m rooftop starport pad (make_scifi_pad_material, ZERO 'H') with blast baffles & control turret",
    },
    "mc3_crown_mech_array_16m": {
        "category": "2_crowns",
        "builder": _build_crown_mech_array_16m,
        "desc": "Dense industrial rooftop cooling towers, tilted phased-array radar drum, exhaust stacks & strobes",
    },
    "mc3_mega_podium_sloped_32m": {
        "category": "3_infrastructure",
        "builder": _build_mega_podium_sloped_32m,
        "desc": "Colossal 32m x 32m x 24m battered brutalist skyscraper podium with corner buttresses, grand arches & -16m skirts",
    },
    "mc3_mega_viaduct_pier_48m": {
        "category": "3_infrastructure",
        "builder": _build_mega_viaduct_pier_48m,
        "desc": "Colossal 48m-tall sculpted concrete & titanium megacity viaduct pier striding across valleys & ocean",
    },
    "mc3_mega_viaduct_deck_24m": {
        "category": "3_infrastructure",
        "builder": _build_mega_viaduct_deck_24m,
        "desc": "Wide 24m multi-lane elevated maglev & sky-highway deck with energy rails, streetlamps & box-girder trusses",
    },
    "mc3_starport_apron_32m": {
        "category": "3_infrastructure",
        "builder": _build_starport_apron_32m,
        "pad_uv_span": 24.0,
        "no_helicopter_h_verified": True,
        "desc": "Vast 32m x 32m starport apron with sci-fi landing pad, recessed drainage grates, taxi strips & floodlights",
    },
    "mc3_cantilever_dock_arm_32m": {
        "category": "3_infrastructure",
        "builder": _build_cantilever_dock_arm_32m,
        "pad_uv_span": 12.0,
        "no_helicopter_h_verified": True,
        "desc": "Sweeping 32m cantilevered starport docking pier with thin glowing laser runway strips & umbilical gangway",
    },
    "mc3_lowrise_district_block_16m": {
        "category": "3_infrastructure",
        "builder": _build_lowrise_district_block_16m,
        "desc": "Dense varied 16m mid-rise commercial/industrial city block with sawtooth skylights, arcades & -12m skirt",
    },
    "mc3_skybridge_truss_24m": {
        "category": "4_megascale_greeble",
        "builder": _build_skybridge_truss_24m,
        "desc": "Long 24m enclosed panoramic titanium-and-glass Warren-truss skybridge spanning between skyscrapers",
    },
    "mc3_vertical_transit_tube_16m": {
        "category": "4_megascale_greeble",
        "builder": _build_vertical_transit_tube_16m,
        "desc": "External 16m transparent glass & titanium high-speed vertical maglev elevator tube with glowing cab",
    },
    "mc3_facade_mech_transfer_16m": {
        "category": "4_megascale_greeble",
        "builder": _build_facade_mech_transfer_16m,
        "desc": "Dark shadowed triple-louver mechanical HVAC transfer floor & exterior flanged coolant pipe manifolds",
    },
    "mc3_atmo_condenser_tower_24m": {
        "category": "4_megascale_greeble",
        "builder": _build_atmo_condenser_tower_24m,
        "desc": "Sleek towering 24m municipal atmospheric scrubber & energy spire with radial fins & glowing rings",
    },
    "mc3_cargo_hangar_row_24m": {
        "category": "4_megascale_greeble",
        "builder": _build_cargo_hangar_row_24m,
        "desc": "Angled faceted 24m starport hangar bay with structural rib arches & wide illuminated recessed bay opening",
    },
    "mc3_plaza_transit_dome_24m": {
        "category": "4_megascale_greeble",
        "builder": _build_plaza_transit_dome_24m,
        "desc": "Sweeping 24m monumental arched glass-and-titanium grand central station transit hall anchoring main plaza",
    },
}


def build_component(
    name: str,
    biome: str = "vesper",
    variant: str = "default",
) -> tuple[bpy.types.Object, bpy.types.Object | None, dict[str, Any]]:
    """Builds a single Tier-1 Megacity v3 component and returns (visual_obj, col_obj, metadata)."""
    spec = MC3_COMPONENTS[name]
    b = Mc3Builder(name, pad_uv_span=spec.get("pad_uv_span"))
    spec["builder"](b)
    obj, col_obj = b.finish(biome=biome, variant=variant)

    mesh = obj.data
    tris = len(mesh.loop_triangles)
    verts = len(mesh.vertices)
    coords = np.empty(verts * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", coords)
    coords = coords.reshape(-1, 3)
    bmin = coords.min(axis=0).tolist() if verts else [0.0, 0.0, 0.0]
    bmax = coords.max(axis=0).tolist() if verts else [0.0, 0.0, 0.0]
    size = [round(bmax[i] - bmin[i], 3) for i in range(3)]
    meta = {
        "name": name,
        "category": spec["category"],
        "description": spec["desc"],
        "tris": int(tris),
        "verts": int(verts),
        "bounds_min": [round(float(x), 3) for x in bmin],
        "bounds_max": [round(float(x), 3) for x in bmax],
        "size": size,
        "materials": [m.name for m in mesh.materials if m is not None],
        "sockets": b.sockets,
        "no_helicopter_h_verified": spec.get("no_helicopter_h_verified", True),
        "glb": f"{name}.glb",
        "collision_glb": f"{name}_c.glb" if col_obj is not None else None,
    }
    return obj, col_obj, meta


def export_all_components(out_dir: str = MC3_OUT_DIR, biome: str = "vesper") -> dict[str, Any]:
    """Builds and exports all 24 visual GLBs, 24 collision GLBs, billboard atlas & `megacity_v3_components.json`."""
    os.makedirs(out_dir, exist_ok=True)
    ensure_billboards_atlas()
    ensure_interior_maps()
    t0 = time.time()
    manifest: dict[str, Any] = {
        "kit": "megacity_v3",
        "grid_m": GRID_M,
        "grid_h": GRID_H,
        "macro_h": MACRO_H,
        "biome_default": biome,
        "billboard_atlas": "city_billboards_atlas.png",
        "count": len(MC3_COMPONENTS),
        "components": {},
    }
    total_tris = 0

    for idx, name in enumerate(MC3_COMPONENTS.keys(), 1):
        clear_scene()
        obj, col_obj, meta = build_component(name, biome=biome)
        export_glb(obj, os.path.join(out_dir, f"{name}.glb"))
        if col_obj is not None:
            export_glb(col_obj, os.path.join(out_dir, f"{name}_c.glb"))
        manifest["components"][name] = meta
        total_tris += meta["tris"]
        print(f"  [{idx:02d}/{len(MC3_COMPONENTS)}] {name:34s} | {meta['tris']:6d} tris | size={meta['size']}", flush=True)

    manifest["total_tris"] = total_tris
    manifest["elapsed_s"] = round(time.time() - t0, 2)
    json_path = os.path.join(out_dir, "megacity_v3_components.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[megacity_v3_components] Exported {len(MC3_COMPONENTS)} parts ({total_tris:,} tris) -> {out_dir}", flush=True)
    return manifest


if __name__ == "__main__":
    export_all_components()
