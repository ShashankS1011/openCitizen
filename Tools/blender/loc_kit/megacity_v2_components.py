"""AAA High-Poly Nanite-Tier Core Megacity v2 & Epic-Guide Sci-Fi Interiors Kit (`megacity_v2`).

30 High-Poly Tier-1 Modular Components on SpaceGame's Universal `4.0 m x 3.6 m` / `8.0 m` Grid,
delivering Coruscant / New Babbage 3-tier verticality + Epic Developer Community Guide-grade
navigable modular sci-fi interiors (multi-step bevels, WeightedNormal modifiers, seam-covering
structural rib pillars at every 4.0m joint, recessed ceiling light coves, watertight >= 0.35m
Lumen-safe shells, crisp patterned UI/neon displays, and real scanned layered PBR shaders).

Categories (30 parts):
  1. Undercity & Lower-Tier Infrastructure (7 parts — Wealth 0.25):
     - mc_under_megacolumn_8m
     - mc_under_alley_wall_4m
     - mc_under_conduit_bridge_8m
     - mc_under_kiosk_stall_4m
     - mc_under_grate_walkway_4m
     - mc_under_exhaust_fan_4m
     - mc_under_transit_arch_8m
  2. Mid-Tier Civic Plaza, Transit & Skyport (7 parts — Wealth 0.65):
     - mc_plaza_deck_8m
     - mc_skywalk_bridge_8m
     - mc_maglev_viaduct_8m
     - mc_civic_stair_wide_8m
     - mc_skyport_pad_12m
     - mc_lobby_portal_8m
     - mc_holo_totem_pylon
  3. Upper-Tier High-Poly Tower Facades & Crowns (7 parts — Wealth 0.90):
     - mc_tower_curtain_bay_4m
     - mc_tower_louver_bay_4m
     - mc_tower_corner_fin_4m
     - mc_tower_balcony_bay_4m
     - mc_tower_mech_belt_4m
     - mc_tower_crown_fin_8m
     - mc_tower_spire_mast
  4. Epic-Guide Modular Navigable Sci-Fi Interiors (9 parts — Wealth 0.90, >= 0.35m shells):
     - mc_int_seam_rib_pillar
     - mc_int_corridor_wall_4m
     - mc_int_bulkhead_door_4m
     - mc_int_cove_ceiling_4m
     - mc_int_deck_floor_4m
     - mc_int_atrium_arch_8m
     - mc_int_mezzanine_stair_4m
     - mc_int_checkin_terminal
     - mc_int_lounge_pod_4m

Shared PBR Interface:
  Uses `Tools/blender/loc_kit/pbr_materials.py`:
    - get_layered_material
    - get_emissive_material
    - get_glass_material
    - make_scifi_pad_material
"""

from __future__ import annotations

import json
import math
import os
import struct
import sys
import time
import zlib
from typing import Any, Callable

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

MC_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "megacity_v2")
MC_TEX_DIR = os.path.join(MC_OUT_DIR, "textures")

# Bevel bucket definitions: (bevel_width_m, segments, angle_deg)
MC_BUCKETS: dict[str, tuple[float, int, float]] = {
    "chunky": (0.032, 3, 24.0),  # Brutalist megacolumns, concrete plinths, plaza decks, viaduct piers
    "plate":  (0.015, 3, 24.0),  # Aerospace titanium cladding, interior wall bays, door frames, crowns
    "frame":  (0.008, 2, 26.0),  # Mullions, trusses, louvers, handrails, light cove trims, brackets
    "fine":   (0.0035, 1, 30.0), # Bolts, clamps, switches, keypads, grate bars, nozzles
    "sculpt": (0.0,   0, 62.0),  # Cushions, indoor foliage, aerodynamic smooth shells
    "cable":  (0.0,   0, 58.0),  # Sagging Bezier wire bundles, curved conduit hoses
    "raw":    (0.0,   0, 32.0),  # Glass panes, pad tarmac deck, flat emissive lenses
    "screen": (0.0,   0, 32.0),  # Explicit [0..1] UV patterned UI displays, neon signs, office interiors
}

# Semantic material slots
MC_SLOTS: list[str] = [
    "mc_titanium",           # Sleek brushed aerospace/civic titanium cladding
    "mc_titanium_dark",      # Dark anodized titanium / gunmetal structural ribs & mullions
    "mc_concrete",           # Architectural poured concrete / megacolumns
    "mc_concrete_wet",       # Damp darkened undercity concrete street & footings
    "mc_stone_plaza",        # Carved architectural stone plaza pavers & civic steps
    "mc_painted_accent",     # Civic accent enamel cladding (glacier-blue slate / desert bronze-terracotta)
    "mc_hazard_amber",       # High-vis safety amber/yellow stripes & curb trims
    "mc_grate",              # Industrial steel walkway & floor conduit grating
    "mc_corrugated",         # Undercity roller shutters, kiosk awnings & vent hoods
    "mc_int_wall_panel",     # Clean matte-satin Epic-guide interior wall composite armor
    "mc_int_floor_deck",     # Satin composite & dark-slate interior concourse flooring
    "mc_fabric_seat",        # Matte woven architectural upholstery fabric (ZERO metallic!)
    "mc_wood_trim",          # Warm architectural timber accents (lounge tables, atrium inlays)
    "mc_foliage",            # Rich botanical indoor/terrace planter greenery
    "mc_cable_black",        # Armored dark conduit & sagging cable jacketing
    "mc_pad_surface",        # Hardened sci-fi landing pad (make_scifi_pad_material, ZERO 'H'!)
    "mc_glass_arch",         # Physically based architectural glazing (Shadow Ray transparent bypass!)
    "mc_glass_frosted",      # Satin frosted interior/balustrade architectural glass
    "mc_emissive_cyan",      # Civic cyan accent light strips, maglev rails, holo rims
    "mc_emissive_warm",      # Warm 3200K architectural cove & interior ceiling lighting
    "mc_emissive_amber",     # Undercity sodium-amber street lamps, steam glow & step strips
    "mc_emissive_magenta",   # Undercity cyberpunk neon magenta accents
    "mc_emissive_red",       # Aviation obstruction strobes & warning indicators
    "mc_emissive_green",     # Security clearance & bulkhead open status bezels
    "mc_screen_flightboard", # Crisp patterned 1024x512 Skyport Departures UI display
    "mc_screen_security",    # Crisp patterned 512x512 Security Bio-Scanner UI display
    "mc_sign_neon_cyan",     # Crisp patterned 512x1024 Vertical Neon Transit Blade Sign
    "mc_sign_neon_alt",      # Crisp patterned 512x1024 Alternate Neon Magenta/Amber Blade Sign
    "mc_sign_neon_kiosk",    # Crisp patterned 1024x512 Undercity Noodle/Data Kiosk Menu Sign
    "mc_tower_office_lit",   # Crisp patterned 512x512 Inhabited Skyscraper Office Backdrop
]
MC_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(MC_SLOTS)}
SCREEN_SLOTS: set[str] = {
    "mc_screen_flightboard",
    "mc_screen_security",
    "mc_sign_neon_cyan",
    "mc_sign_neon_alt",
    "mc_sign_neon_kiosk",
    "mc_tower_office_lit",
}

# Multi-biome planetary Megacity themes (same 30 high-poly meshes -> distinct worlds!)
MC_BIOMES: dict[str, dict[str, Any]] = {
    "vesper": {
        "display_name": "Vesper New Highspire — Arctic Alpine Megacity",
        "planet": "Vesper",
        "climate": "arctic",
        "climate_ext": 0.56,
        "climate_under": 0.16,
        "climate_int": 0.02,
        "titanium_tint": (0.80, 0.86, 0.92),
        "titanium_dark_tint": (0.18, 0.22, 0.28),
        "concrete_tint": (0.58, 0.63, 0.69),
        "concrete_wet_tint": (0.24, 0.27, 0.32),
        "stone_plaza_tint": (0.64, 0.68, 0.74),
        "accent_tint": (0.16, 0.34, 0.50),       # Deep alpine civic steel-blue
        "hazard_tint": (0.96, 0.66, 0.12),
        "corrugated_tint": (0.36, 0.40, 0.46),
        "int_wall_tint": (0.82, 0.85, 0.88),     # Clean architectural off-white/ice composite
        "int_floor_tint": (0.30, 0.34, 0.39),    # Satin cool charcoal concourse deck
        "fabric_tint": (0.16, 0.26, 0.42),       # Tailored deep navy-slate upholstery fabric
        "wood_tint": (0.52, 0.36, 0.22),         # Warm Nordic oak/walnut contrast
        "foliage_tint": (0.14, 0.36, 0.18),
        "glass_tint": (0.66, 0.84, 0.94),
        "cyan_color": (0.14, 0.86, 1.00),
        "warm_color": (1.00, 0.84, 0.62),
        "amber_color": (1.00, 0.54, 0.12),
        "magenta_color": (1.00, 0.16, 0.62),
        "red_color": (1.00, 0.14, 0.08),
        "green_color": (0.14, 0.96, 0.48),
    },
    "kharis": {
        "display_name": "Kharis Sunreach — Arid Desert Megacity",
        "planet": "Kharis",
        "climate": "arid",
        "climate_ext": 0.44,
        "climate_under": 0.34,
        "climate_int": 0.05,
        "titanium_tint": (0.96, 0.78, 0.52),     # Warm golden champagne-bronze anodized titanium
        "titanium_dark_tint": (0.44, 0.30, 0.20),# Rich oiled sunreach desert bronze
        "concrete_tint": (0.94, 0.76, 0.54),     # Sun-baked warm sandstone/travertine concrete
        "concrete_wet_tint": (0.58, 0.44, 0.30),
        "stone_plaza_tint": (0.96, 0.80, 0.56),  # Warm carved desert sandstone terrace stone
        "accent_tint": (0.82, 0.38, 0.18),       # Sunreach terracotta-copper enamel
        "hazard_tint": (0.98, 0.68, 0.14),
        "corrugated_tint": (0.72, 0.50, 0.34),
        "int_wall_tint": (0.94, 0.86, 0.74),     # Warm limestone-ivory composite
        "int_floor_tint": (0.58, 0.48, 0.36),    # Honed desert sandstone floor
        "fabric_tint": (0.68, 0.26, 0.16),       # Warm woven terracotta upholstery
        "wood_tint": (0.48, 0.30, 0.16),
        "foliage_tint": (0.24, 0.44, 0.18),
        "glass_tint": (0.42, 0.80, 0.78),        # Desert oasis turquoise architectural glass
        "cyan_color": (0.14, 0.88, 0.80),        # Desert turquoise accent
        "warm_color": (1.00, 0.82, 0.46),
        "amber_color": (1.00, 0.58, 0.14),
        "magenta_color": (0.98, 0.30, 0.40),
        "red_color": (1.00, 0.18, 0.08),
        "green_color": (0.22, 0.94, 0.46),
    },
}

# Tier wealth & wear presets matching the 3 vertical layers
TIER_PROFILES: dict[str, tuple[float, float]] = {
    "undercity": (0.25, 0.72),
    "mid":       (0.65, 0.34),
    "upper":     (0.90, 0.14),
    "interior":  (0.90, 0.12),
}


# ---------------------------------------------------------------------------
# Crisp 5x7 Bitmap Font + Pure-Python PNG Generator for Procedural UI/Neon Maps
# (Guarantees ZERO blank white rectangles on any display, kiosk, or skyscraper!)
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
}


def _write_png_rgb(path: str, rgb: np.ndarray) -> None:
    """Writes a HxWx3 uint8 numpy array to a valid PNG file with zero external dependencies."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    h, w, _ = rgb.shape
    raw_rows = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))

    def _chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(raw_rows, level=6))
        + _chunk(b"IEND", b"")
    )
    with open(path, "wb") as f:
        f.write(png)


def _draw_txt(img: np.ndarray, text: str, x0: int, y0: int, scale: int, col: tuple[int, int, int]) -> None:
    h, w, _ = img.shape
    cx = x0
    c = np.array(col, dtype=np.uint8)
    for ch in text.upper():
        glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    px0, py0 = cx + gx * scale, y0 + gy * scale
                    px1, py1 = px0 + scale, py0 + scale
                    if px1 > 0 and py1 > 0 and px0 < w and py0 < h:
                        img[max(0, py0):min(h, py1), max(0, px0):min(w, px1)] = c
        cx += 6 * scale


def _draw_rect(img: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int]) -> None:
    h, w, _ = img.shape
    img[max(0, y0):min(h, y1), max(0, x0):min(w, x1)] = np.array(col, dtype=np.uint8)


def _draw_box_outline(img: np.ndarray, x0: int, y0: int, x1: int, y1: int, t: int, col: tuple[int, int, int]) -> None:
    _draw_rect(img, x0, y0, x1, y0 + t, col)
    _draw_rect(img, x0, y1 - t, x1, y1, col)
    _draw_rect(img, x0, y0, x0 + t, y1, col)
    _draw_rect(img, x1 - t, y0, x1, y1, col)


def _ensure_procedural_screen_textures(biome: str = "vesper") -> dict[str, str]:
    """Generates crisp procedural UI displays, neon signage & lit office interior textures."""
    os.makedirs(MC_TEX_DIR, exist_ok=True)
    paths: dict[str, str] = {}
    is_kharis = (biome == "kharis")
    accent = (48, 224, 212) if is_kharis else (38, 206, 255)
    amber = (255, 168, 42)
    magenta = (255, 62, 168) if not is_kharis else (255, 96, 62)
    green = (48, 238, 128)
    bg_dark = (14, 18, 26) if not is_kharis else (24, 18, 16)

    # 1. Skyport Departures Flight Board (1024x512)
    p_fb = os.path.join(MC_TEX_DIR, f"mc_flightboard_{biome}.png")
    if not os.path.exists(p_fb):
        img = np.full((512, 1024, 3), bg_dark, dtype=np.uint8)
        # Subtle scanlines & HUD grid
        img[::4, :, :] = np.clip(img[::4, :, :].astype(np.int32) + 5, 0, 255).astype(np.uint8)
        _draw_box_outline(img, 10, 10, 1014, 502, 4, accent)
        _draw_rect(img, 14, 14, 1010, 76, (22, 34, 48) if not is_kharis else (44, 30, 22))
        title = "SUNREACH ORBITAL // DEPARTURES" if is_kharis else "HIGHSPIRE SKYPORT // DEPARTURES"
        _draw_txt(img, title, 34, 32, 4, (236, 246, 255))
        _draw_rect(img, 14, 76, 1010, 82, accent)
        _draw_txt(img, "FLT     DESTINATION       PAD    STATUS", 34, 96, 3, (148, 182, 204))
        _draw_rect(img, 24, 124, 1000, 127, (42, 62, 82))
        rows = [
            ("CG-104", "ORBITAL RING 01", "P01", "BOARDING", amber),
            ("VG-218", "KHARIS SUNREACH", "P02", "ON TIME ", green),
            ("SC-409", "ARDEN PRIME    ", "P03", "ON TIME ", green),
            ("HX-772", "CINDER FOUNDRY ", "P04", "FUELING ", accent),
            ("NX-890", "DEEPGATE RELAY ", "P01", "FINAL   ", amber),
            ("TR-305", "VESPER CITADEL ", "P05", "ON TIME ", green),
            ("AF-512", "LAGRANGE HUB 4 ", "P02", "DELAYED ", magenta),
        ]
        for idx, (flt, dest, pad, st, scol) in enumerate(rows):
            ry = 142 + idx * 48
            if idx % 2 == 0:
                _draw_rect(img, 24, ry - 6, 1000, ry + 34, (20, 28, 38) if not is_kharis else (34, 24, 20))
            _draw_txt(img, flt, 34, ry + 4, 3, accent)
            _draw_txt(img, dest, 180, ry + 4, 3, (226, 236, 244))
            _draw_txt(img, pad, 565, ry + 4, 3, (240, 210, 130))
            _draw_rect(img, 695, ry, 975, ry + 28, (int(scol[0]*0.22), int(scol[1]*0.22), int(scol[2]*0.22)))
            _draw_box_outline(img, 695, ry, 975, ry + 28, 2, scol)
            _draw_txt(img, st, 712, ry + 4, 3, scol)
        _write_png_rgb(p_fb, img)
    paths["mc_screen_flightboard"] = p_fb

    # 2. Security Bio-Scanner Display (512x512)
    p_sec = os.path.join(MC_TEX_DIR, f"mc_security_{biome}.png")
    if not os.path.exists(p_sec):
        img = np.full((512, 512, 3), (10, 20, 26), dtype=np.uint8)
        img[::4, :, :] = np.clip(img[::4, :, :].astype(np.int32) + 6, 0, 255).astype(np.uint8)
        _draw_box_outline(img, 10, 10, 502, 502, 4, accent)
        _draw_rect(img, 14, 14, 498, 66, (18, 40, 52))
        _draw_txt(img, "SEC-GATE 04 // SCAN", 28, 28, 3, (230, 248, 255))
        # Concentric targeting scan rings
        yy, xx = np.mgrid[0:512, 0:512]
        rr = np.hypot(xx - 165.0, yy - 256.0)
        for rad, thick, col in ((112, 3, accent), (82, 2, (28, 120, 140)), (48, 3, green)):
            m = np.abs(rr - rad) <= thick
            img[m] = col
        # Crosshair lines
        _draw_rect(img, 45, 255, 285, 257, (32, 130, 150))
        _draw_rect(img, 164, 136, 166, 376, (32, 130, 150))
        # Stylized scan figure bars
        _draw_rect(img, 148, 185, 182, 212, green)
        _draw_rect(img, 136, 218, 194, 286, accent)
        _draw_rect(img, 142, 292, 162, 344, accent)
        _draw_rect(img, 168, 292, 188, 344, accent)
        # Telemetry bar graph on right
        _draw_txt(img, "BIO-ID: OK", 304, 102, 2, green)
        _draw_txt(img, "MAG-CHK: 0", 304, 132, 2, accent)
        _draw_txt(img, "RAD-LVL: LO", 304, 162, 2, accent)
        bar_vals = [72, 94, 58, 86, 110, 64, 92, 78]
        for bi, bv in enumerate(bar_vals):
            bx = 308 + bi * 22
            _draw_rect(img, bx, 340 - bv, bx + 14, 340, accent if bi % 2 == 0 else green)
        _draw_rect(img, 28, 412, 484, 476, (14, 62, 38))
        _draw_box_outline(img, 28, 412, 484, 476, 3, green)
        _draw_txt(img, "CLEARANCE GRANTED", 68, 434, 3, green)
        _write_png_rgb(p_sec, img)
    paths["mc_screen_security"] = p_sec

    # 3. Vertical Neon Transit / Undercity Blade Sign (512x1024)
    p_nc = os.path.join(MC_TEX_DIR, f"mc_neon_cyan_{biome}.png")
    if not os.path.exists(p_nc):
        img = np.full((1024, 512, 3), (12, 14, 20), dtype=np.uint8)
        _draw_box_outline(img, 14, 14, 498, 1010, 8, accent)
        _draw_box_outline(img, 30, 30, 482, 994, 3, magenta)
        # Geometric diamond emblem at top
        yy, xx = np.mgrid[0:1024, 0:512]
        d = np.abs(xx - 256) + np.abs(yy - 160)
        img[(d >= 76) & (d <= 92)] = accent
        img[(d >= 40) & (d <= 54)] = magenta
        # Stacked vertical sci-fi district lettering
        _draw_rect(img, 48, 280, 464, 294, accent)
        _draw_txt(img, "SEC-07", 86, 326, 9, accent)
        _draw_rect(img, 48, 418, 464, 428, magenta)
        _draw_txt(img, "LOWER", 112, 468, 9, (242, 248, 255))
        _draw_txt(img, "LEVEL", 112, 560, 9, (242, 248, 255))
        _draw_txt(img, "TRANSIT", 64, 668, 8, amber)
        _draw_rect(img, 48, 760, 464, 770, accent)
        # Directional chevron bars at bottom
        for k in range(3):
            cy = 815 + k * 52
            _draw_rect(img, 110, cy, 402, cy + 16, accent if k != 1 else amber)
        _write_png_rgb(p_nc, img)
    paths["mc_sign_neon_cyan"] = p_nc

    # 3b. Alternate Vertical Neon Sign (512x1024 — Magenta/Amber Cyber-Repair / Market!)
    p_na = os.path.join(MC_TEX_DIR, f"mc_neon_alt_{biome}.png")
    if not os.path.exists(p_na):
        img = np.full((1024, 512, 3), (18, 10, 18), dtype=np.uint8)
        _draw_box_outline(img, 14, 14, 498, 1010, 8, magenta)
        _draw_box_outline(img, 30, 30, 482, 994, 3, amber)
        # Circular tech emblem at top
        yy, xx = np.mgrid[0:1024, 0:512]
        rr = np.hypot(xx - 256.0, yy - 165.0)
        img[(rr >= 68) & (rr <= 86)] = amber
        img[(rr >= 32) & (rr <= 46)] = accent
        _draw_rect(img, 175, 158, 337, 172, magenta)
        _draw_rect(img, 48, 286, 464, 298, amber)
        _draw_txt(img, "CYBER", 104, 342, 9, magenta)
        _draw_txt(img, "TECH", 128, 444, 9, (248, 242, 232))
        _draw_rect(img, 48, 540, 464, 550, accent)
        _draw_txt(img, "DROID", 104, 594, 9, amber)
        _draw_txt(img, "REPAIR", 78, 696, 8, accent)
        _draw_rect(img, 48, 790, 464, 800, magenta)
        _draw_txt(img, "OPEN 24H", 62, 856, 7, amber)
        _write_png_rgb(p_na, img)
    paths["mc_sign_neon_alt"] = p_na

    # 4. Undercity Noodle / Data-Broker Kiosk Menu Sign (1024x512)
    p_nk = os.path.join(MC_TEX_DIR, f"mc_neon_kiosk_{biome}.png")
    if not os.path.exists(p_nk):
        img = np.full((512, 1024, 3), (18, 10, 16), dtype=np.uint8)
        _draw_box_outline(img, 12, 12, 1012, 500, 7, magenta)
        _draw_box_outline(img, 26, 26, 998, 486, 3, amber)
        _draw_rect(img, 36, 36, 988, 134, (44, 14, 30))
        _draw_txt(img, "KAI-NOODLE & DATA", 68, 60, 7, amber)
        _draw_rect(img, 36, 146, 988, 154, accent)
        # Left stylized steam bowl icon
        yy, xx = np.mgrid[0:512, 0:1024]
        rb = np.hypot((xx - 190.0) * 0.72, yy - 315.0)
        img[(rb <= 96) & (yy >= 315)] = magenta
        img[(rb <= 78) & (yy >= 325)] = (26, 12, 20)
        _draw_rect(img, 96, 304, 284, 322, amber)
        # Chopsticks + steam waves
        for sx in (148, 190, 232):
            _draw_rect(img, sx, 205, sx + 10, 288, accent)
        # Menu rows on right
        items = [
            ("SYNTH RAMEN   14CR", amber),
            ("SPICE BROTH   18CR", (245, 240, 230)),
            ("DATA SHARD    45CR", accent),
            ("STIM BREW     09CR", magenta),
        ]
        for idx, (line, col) in enumerate(items):
            _draw_txt(img, line, 340, 192 + idx * 68, 5, col)
        _write_png_rgb(p_nk, img)
    paths["mc_sign_neon_kiosk"] = p_nk

    # 5. Realistic Multi-Storey Skyscraper Office Interior Backdrop (512x512)
    p_off = os.path.join(MC_TEX_DIR, f"mc_office_lit_{biome}.png")
    if not os.path.exists(p_off):
        img = np.full((512, 512, 3), (12, 16, 22), dtype=np.uint8)
        rng = np.random.default_rng(42 if not is_kharis else 77)
        # 2 floor levels x 4 office bays with realistic ceiling light strips, blinds & varied warmth
        for row in range(2):
            y0 = row * 256
            # Dark structural slab band at top/bottom of each floor
            _draw_rect(img, 0, y0, 512, y0 + 28, (8, 10, 14))
            _draw_rect(img, 0, y0 + 236, 512, y0 + 256, (8, 10, 14))
            for col_i in range(4):
                x0 = col_i * 128
                lit = rng.random() > 0.28
                if lit:
                    warm = rng.random() > 0.35
                    if warm:
                        base_c = (155, 118, 72) if not is_kharis else (178, 132, 74)
                        ceil_c = (255, 224, 168)
                    else:
                        base_c = (82, 126, 158) if not is_kharis else (92, 146, 148)
                        ceil_c = (196, 238, 255)
                    # Vertical gradient brighter near ceiling, darker at floor desk level
                    for py in range(y0 + 30, y0 + 234):
                        t = (py - (y0 + 30)) / 204.0
                        fade = max(0.28, 1.0 - 0.62 * t)
                        c = tuple(int(v * fade) for v in base_c)
                        img[py, x0 + 6:x0 + 122] = c
                    # Crisp recessed ceiling linear luminaire
                    _draw_rect(img, x0 + 18, y0 + 38, x0 + 110, y0 + 54, ceil_c)
                    # Subtle office desk silhouette near bottom
                    _draw_rect(img, x0 + 14, y0 + 176, x0 + 114, y0 + 234, (22, 26, 32))
                    # Partial Venetian blinds at top on some windows
                    if rng.random() > 0.55:
                        for by in range(y0 + 32, y0 + 96, 8):
                            _draw_rect(img, x0 + 6, by, x0 + 122, by + 4, (26, 30, 38))
                else:
                    _draw_rect(img, x0 + 6, y0 + 30, x0 + 122, y0 + 234, (16, 22, 30))
                # Vertical interior partition mullion
                _draw_rect(img, x0, y0, x0 + 6, y0 + 256, (6, 8, 12))
                _draw_rect(img, x0 + 122, y0, x0 + 128, y0 + 256, (6, 8, 12))
        _write_png_rgb(p_off, img)
    paths["mc_tower_office_lit"] = p_off

    return paths


def _make_textured_emissive_material(
    mat_name: str,
    img_path: str,
    emission_strength: float = 3.2,
    roughness: float = 0.18,
    base_dark_mult: float = 0.25,
) -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (240, 0)
    bsdf.inputs["Roughness"].default_value = roughness
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45
    if bsdf.inputs.get("Emission Strength") is not None:
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-440, 0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-180, 0)
    img_key = f"mctex_{os.path.basename(img_path)}"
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

    # Multiply base color slightly so dark parts of glass display read crisp & glossy
    mix_dark = nt.nodes.new("ShaderNodeMix")
    mix_dark.data_type = "RGBA"
    mix_dark.blend_type = "MULTIPLY"
    mix_dark.location = (30, 120)
    mix_dark.inputs[0].default_value = 1.0
    mix_dark.inputs[7].default_value = (base_dark_mult, base_dark_mult, base_dark_mult, 1.0)
    nt.links.new(tex.outputs["Color"], mix_dark.inputs[6])
    nt.links.new(mix_dark.outputs[2], bsdf.inputs["Base Color"])
    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def get_mc_material(
    slot: str,
    biome: str = "vesper",
    tier: str = "upper",
) -> bpy.types.Material:
    """Returns a cached biome + tier layered PBR material built via `loc_kit.pbr_materials`."""
    b = MC_BIOMES[biome]
    wealth, wear = TIER_PROFILES.get(tier, (0.85, 0.20))
    mat_name = f"MC_{biome}_{tier}_{slot}"
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    climate = b["climate"]
    if tier == "interior":
        clim_amt = b["climate_int"]
    elif tier == "undercity":
        clim_amt = b["climate_under"]
    else:
        clim_amt = b["climate_ext"]

    if slot in SCREEN_SLOTS:
        tex_paths = _ensure_procedural_screen_textures(biome=biome)
        strength_map = {
            "mc_screen_flightboard": 1.85,
            "mc_screen_security":    2.10,
            "mc_sign_neon_cyan":     4.20,
            "mc_sign_neon_alt":      4.40,
            "mc_sign_neon_kiosk":    4.20,
            "mc_tower_office_lit":   3.20,
        }
        return _make_textured_emissive_material(
            mat_name, tex_paths[slot],
            emission_strength=strength_map[slot],
            roughness=0.14,
        )

    if slot == "mc_titanium":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["titanium_tint"], climate=climate, climate_amount=clim_amt * 0.55,
            wealth=wealth, wear=wear, uv_scale=0.65, triplanar=True,
            rough_bias=-0.02, metallic_override=0.86, bump_strength=0.68,
        )
    if slot == "mc_titanium_dark":
        # Sleek dark anodized brushed titanium for upper/mid/interior (NO diamond-plate in interiors!)
        # Keep rugged dark_metal tread texture ONLY for gritty undercity!
        dark_base = "dark_metal" if tier == "undercity" else "brushed_titanium"
        return pbr.get_layered_material(
            mat_name, dark_base,
            tint=b["titanium_dark_tint"], climate=climate, climate_amount=clim_amt * 0.45,
            wealth=wealth, wear=wear, uv_scale=0.72, triplanar=True,
            rough_bias=0.04 if tier != "undercity" else 0.02,
            metallic_override=0.82,
            bump_strength=0.52 if tier != "undercity" else 0.85,
        )
    if slot == "mc_concrete":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist",
            tint=b["concrete_tint"], climate=climate, climate_amount=clim_amt * 0.85,
            wealth=wealth, wear=wear, uv_scale=0.36, triplanar=True,
            rough_bias=0.08, bump_strength=1.18,
        )
    if slot == "mc_concrete_wet":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist",
            tint=b["concrete_wet_tint"], climate=climate, climate_amount=clim_amt * 0.35,
            wealth=min(wealth, 0.30), wear=max(wear, 0.65), uv_scale=0.44, triplanar=True,
            rough_bias=-0.26, bump_strength=1.12,
        )
    if slot == "mc_stone_plaza":
        return pbr.get_layered_material(
            mat_name, "sandstone_block",
            tint=b["stone_plaza_tint"], climate=climate, climate_amount=clim_amt * 0.78,
            wealth=wealth, wear=wear, uv_scale=0.45, triplanar=True,
            rough_bias=0.05, bump_strength=1.02,
        )
    if slot == "mc_painted_accent":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["accent_tint"], climate=climate, climate_amount=clim_amt * 0.50,
            wealth=min(1.0, wealth + 0.08), wear=wear * 0.85, uv_scale=0.60, triplanar=True,
            rough_bias=0.04, metallic_override=0.38, bump_strength=0.72,
        )
    if slot == "mc_hazard_amber":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["hazard_tint"], climate=climate, climate_amount=clim_amt * 0.30,
            wealth=0.78, wear=wear * 0.80, uv_scale=0.70, triplanar=True,
            rough_bias=0.10, metallic_override=0.12, bump_strength=0.65,
        )
    if slot == "mc_grate":
        return pbr.get_layered_material(
            mat_name, "rusty_grate",
            tint=(0.46, 0.49, 0.52), climate=climate, climate_amount=clim_amt * 0.35,
            wealth=wealth, wear=wear, uv_scale=1.05, triplanar=True,
            rough_bias=0.0, metallic_override=0.84, bump_strength=1.18,
        )
    if slot == "mc_corrugated":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["corrugated_tint"], climate=climate, climate_amount=clim_amt * 0.45,
            wealth=min(wealth, 0.45), wear=max(wear, 0.55), uv_scale=0.72, triplanar=True,
            rough_bias=0.06, metallic_override=0.68, bump_strength=1.08,
        )
    if slot == "mc_int_wall_panel":
        return pbr.get_layered_material(
            mat_name, "interior_plaster",
            tint=b["int_wall_tint"], climate=climate, climate_amount=0.0,
            wealth=0.92, wear=0.12, uv_scale=0.58, triplanar=True,
            rough_bias=-0.06, metallic_override=0.08, bump_strength=0.38,
        )
    if slot == "mc_int_floor_deck":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist",
            tint=b["int_floor_tint"], climate=climate, climate_amount=0.0,
            wealth=0.92, wear=0.16, uv_scale=0.62, triplanar=True,
            rough_bias=-0.18, metallic_override=0.16, bump_strength=0.45,
        )
    if slot == "mc_fabric_seat":
        # Tailored matte woven upholstery fabric — strictly ZERO metallic, NO diamond plate!
        return pbr.get_layered_material(
            mat_name, "canvas_tarp",
            tint=b["fabric_tint"], climate=climate, climate_amount=0.0,
            wealth=0.92, wear=0.10, uv_scale=2.2, triplanar=True,
            rough_bias=0.16, metallic_override=0.0, bump_strength=0.42,
        )
    if slot == "mc_wood_trim":
        return pbr.get_layered_material(
            mat_name, "weathered_wood",
            tint=b["wood_tint"], climate=climate, climate_amount=0.02,
            wealth=0.90, wear=0.15, uv_scale=0.85, triplanar=True,
            rough_bias=-0.10, metallic_override=0.0, bump_strength=0.55,
        )
    if slot == "mc_foliage":
        return pbr.get_layered_material(
            mat_name, "canvas_tarp",
            tint=b["foliage_tint"], climate=climate, climate_amount=0.0,
            wealth=0.90, wear=0.08, uv_scale=1.6, triplanar=True,
            rough_bias=0.02, metallic_override=0.0, bump_strength=0.45,
        )
    if slot == "mc_cable_black":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=(0.07, 0.08, 0.10), climate=climate, climate_amount=clim_amt * 0.15,
            wealth=0.85, wear=wear * 0.4, uv_scale=1.2, triplanar=True,
            rough_bias=0.30, metallic_override=0.12, bump_strength=0.32,
        )
    if slot == "mc_pad_surface":
        return pbr.make_scifi_pad_material(mat_name, climate=climate, wealth=0.68)
    if slot == "mc_glass_arch":
        return pbr.get_glass_material(mat_name, tint=b["glass_tint"], roughness=0.05, ior=1.48)
    if slot == "mc_glass_frosted":
        return pbr.get_glass_material(mat_name, tint=b["glass_tint"], roughness=0.20, ior=1.46)
    if slot == "mc_emissive_cyan":
        return pbr.get_emissive_material(mat_name, b["cyan_color"], strength=3.8 if tier == "interior" else 5.4)
    if slot == "mc_emissive_warm":
        return pbr.get_emissive_material(mat_name, b["warm_color"], strength=4.2 if tier == "interior" else 5.2)
    if slot == "mc_emissive_amber":
        return pbr.get_emissive_material(mat_name, b["amber_color"], strength=7.2)
    if slot == "mc_emissive_magenta":
        return pbr.get_emissive_material(mat_name, b["magenta_color"], strength=8.0)
    if slot == "mc_emissive_red":
        return pbr.get_emissive_material(mat_name, b["red_color"], strength=9.5)
    if slot == "mc_emissive_green":
        return pbr.get_emissive_material(mat_name, b["green_color"], strength=5.8)

    return pbr.get_layered_material(mat_name, "brushed_titanium", climate=climate, wealth=wealth)


# ---------------------------------------------------------------------------
# High-Poly Nanite-Tier McBuilder (Hard-Surface CAD + WeightedNormal + UV Quads)
# ---------------------------------------------------------------------------
class McBuilder:
    """High-poly hard-surface CAD architectural builder with multi-step bevels & explicit screen UVs."""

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
        idx = MC_SLOT_IDX[mat]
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
        """Adds an upright explicit [0..1] UV quad for crisp UI screens, neon signs & office glazing."""
        hw, hh = width * 0.5, height * 0.5
        # Default local quad faces -Y: bottom-left (-hw, 0, -hh) -> bottom-right (+hw, 0, -hh) -> top-right -> top-left
        local_pts = [
            Vector((-hw, 0.0, -hh)),
            Vector((+hw, 0.0, -hh)),
            Vector((+hw, 0.0, +hh)),
            Vector((-hw, 0.0, +hh)),
        ]
        base_yaw = {
            "-Y": 0.0,
            "+Y": math.pi,
            "+X": math.pi * 0.5,
            "-X": -math.pi * 0.5,
        }.get(facing, 0.0)
        rot_m = Euler((tilt_x, 0.0, base_yaw + yaw_z), "XYZ").to_matrix()
        c = Vector(center)
        world_pts = [tuple(c + (rot_m @ p)) for p in local_pts]
        self.screen_quads.append((world_pts, mat))

    def add_prism(
        self,
        pts_xy: list[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str,
        bucket: str = "chunky",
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
        bucket: str = "chunky",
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

    def add_cyl(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        r0: float,
        r1: float | None = None,
        mat: str = "mc_titanium_dark",
        bucket: str = "frame",
        segs: int = 16,
        cap: bool = True,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        length = axis.length
        if length < 1e-5:
            return
        if r1 is None:
            r1 = r0
        mid = (v0 + v1) * 0.5
        quat = Vector((0.0, 0.0, 1.0)).rotation_difference(axis.normalized())
        m = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
        bm = self._bm(bucket)
        res = bmesh.ops.create_cone(
            bm, cap_ends=cap, cap_tris=False, segments=segs,
            radius1=r0, radius2=r1, depth=length, matrix=m,
        )
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_oct_ring(
        self,
        cx: float,
        cy: float,
        r_outer: float,
        r_inner: float,
        z0: float,
        z1: float,
        mat: str,
        bucket: str = "plate",
        segs: int = 8,
        phase_deg: float = 22.5,
    ) -> None:
        """Builds a solid closed polygonal ring (for octagonal bezels, vents, pad curbs)."""
        bm = self._bm(bucket)
        phase = math.radians(phase_deg)
        o_bot, o_top, i_bot, i_top = [], [], [], []
        for s in range(segs):
            a = phase + 2.0 * math.pi * s / segs
            ca, sa = math.cos(a), math.sin(a)
            o_bot.append(bm.verts.new(Vector((cx + ca * r_outer, cy + sa * r_outer, z0))))
            o_top.append(bm.verts.new(Vector((cx + ca * r_outer, cy + sa * r_outer, z1))))
            i_bot.append(bm.verts.new(Vector((cx + ca * r_inner, cy + sa * r_inner, z0))))
            i_top.append(bm.verts.new(Vector((cx + ca * r_inner, cy + sa * r_inner, z1))))
        faces = []
        for s in range(segs):
            sn = (s + 1) % segs
            for quad in (
                [o_bot[s], o_bot[sn], o_top[sn], o_top[s]],
                [i_bot[sn], i_bot[s], i_top[s], i_top[sn]],
                [o_top[s], o_top[sn], i_top[sn], i_top[s]],
                [i_bot[s], i_bot[sn], o_bot[sn], o_bot[s]],
            ):
                try:
                    faces.append(bm.faces.new(quad))
                except ValueError:
                    pass
        self._tag_faces(faces, mat)

    def add_pipe_flanged(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        mat: str = "mc_titanium_dark",
        flange_mat: str = "mc_titanium",
        flanges: int = 3,
        segs: int = 14,
    ) -> None:
        self.add_cyl(p0, p1, radius, radius, mat=mat, bucket="frame", segs=segs)
        v0, v1 = Vector(p0), Vector(p1)
        u = (v1 - v0).normalized()
        for k in range(flanges):
            t = (k + 0.5) / max(flanges, 1)
            c = v0.lerp(v1, t)
            self.add_cyl(
                tuple(c - u * 0.032), tuple(c + u * 0.032),
                radius * 1.32, radius * 1.32, mat=flange_mat, bucket="fine", segs=segs,
            )

    def add_bolt_row(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        count: int,
        normal: tuple[float, float, float],
        radius: float = 0.018,
        height: float = 0.016,
        mat: str = "mc_titanium_dark",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        n = Vector(normal).normalized()
        for i in range(count):
            t = 0.5 if count == 1 else i / (count - 1)
            c = v0.lerp(v1, t)
            self.add_cyl(tuple(c), tuple(c + n * height), radius, radius, mat=mat, bucket="fine", segs=6)

    def add_tube_path(
        self,
        points: list[Vector],
        radius: float,
        mat: str,
        bucket: str = "cable",
        radial_segs: int = 8,
        cap_ends: bool = True,
    ) -> None:
        if len(points) < 2:
            return
        bm = self._bm(bucket)
        rings = []
        prev_n = None
        for i, p in enumerate(points):
            if i == 0:
                t = (points[1] - points[0]).normalized()
            elif i == len(points) - 1:
                t = (points[-1] - points[-2]).normalized()
            else:
                t = (points[i + 1] - points[i - 1]).normalized()
            if t.length < 1e-6:
                continue
            if prev_n is None:
                ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.9 else Vector((1.0, 0.0, 0.0))
                n = t.cross(ref).normalized()
            else:
                n = prev_n - t * prev_n.dot(t)
                if n.length < 1e-5:
                    ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.9 else Vector((1.0, 0.0, 0.0))
                    n = t.cross(ref).normalized()
                else:
                    n.normalize()
            b = t.cross(n).normalized()
            prev_n = n
            ring = []
            for s in range(radial_segs):
                ang = (2.0 * math.pi * s) / radial_segs
                ring.append(bm.verts.new(p + (n * math.cos(ang) + b * math.sin(ang)) * radius))
            rings.append(ring)

        faces = []
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for s in range(radial_segs):
                sn = (s + 1) % radial_segs
                try:
                    faces.append(bm.faces.new([r0[s], r0[sn], r1[sn], r1[s]]))
                except ValueError:
                    pass
        if cap_ends and len(rings) >= 2:
            try:
                faces.append(bm.faces.new(list(reversed(rings[0]))))
                faces.append(bm.faces.new(rings[-1]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_sagging_cables(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        sag: float = 0.35,
        strands: int = 3,
        radius: float = 0.024,
        mats: tuple[str, ...] = ("mc_cable_black", "mc_titanium_dark", "mc_hazard_amber"),
        segs: int = 16,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        chord = v1 - v0
        side = chord.cross(Vector((0.0, 0.0, 1.0)))
        side = side.normalized() if side.length > 1e-4 else Vector((0.0, 1.0, 0.0))
        for k in range(strands):
            frac = k - (strands - 1) * 0.5
            off = side * (frac * radius * 2.5)
            pts = []
            for i in range(segs + 1):
                t = i / segs
                p = v0.lerp(v1, t) + off
                p.z -= 4.0 * sag * (1.0 + 0.16 * k) * t * (1.0 - t)
                pts.append(p)
            self.add_tube_path(pts, radius=radius, mat=mats[k % len(mats)], bucket="cable", radial_segs=8)

    def add_louver_bank(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float = 0.12,
        blades: int = 8,
        facing_y: float = -1.0,
        mat_blade: str = "mc_titanium",
        mat_frame: str = "mc_titanium_dark",
    ) -> None:
        cx, cy, cz = center
        t = 0.045
        # Surround frame
        self.add_box((cx, cy, cz + height * 0.5 - t * 0.5), (width, depth, t), mat=mat_frame, bucket="frame")
        self.add_box((cx, cy, cz - height * 0.5 + t * 0.5), (width, depth, t), mat=mat_frame, bucket="frame")
        self.add_box((cx - width * 0.5 + t * 0.5, cy, cz), (t, depth, height), mat=mat_frame, bucket="frame")
        self.add_box((cx + width * 0.5 - t * 0.5, cy, cz), (t, depth, height), mat=mat_frame, bucket="frame")
        # Angled blades
        inner_h = height - 2.0 * t
        for i in range(blades):
            bz = (cz - inner_h * 0.5) + (i + 0.5) * (inner_h / blades)
            pitch = 0.52 * (1.0 if facing_y < 0 else -1.0)
            self.add_box((cx, cy, bz), (width - 2.0 * t, depth * 0.92, 0.022), mat=mat_blade, bucket="fine", rot=(pitch, 0.0, 0.0))

    def add_grate_panel(
        self,
        center: tuple[float, float, float],
        size_xy: tuple[float, float],
        thickness: float = 0.04,
        bars_x: int = 10,
        bars_y: int = 4,
        mat: str = "mc_grate",
    ) -> None:
        cx, cy, cz = center
        sx, sy = size_xy
        # Outer steel curb frame
        ft = 0.035
        self.add_box((cx, cy - sy * 0.5 + ft * 0.5, cz), (sx, ft, thickness), mat="mc_titanium_dark", bucket="fine")
        self.add_box((cx, cy + sy * 0.5 - ft * 0.5, cz), (sx, ft, thickness), mat="mc_titanium_dark", bucket="fine")
        self.add_box((cx - sx * 0.5 + ft * 0.5, cy, cz), (ft, sy, thickness), mat="mc_titanium_dark", bucket="fine")
        self.add_box((cx + sx * 0.5 - ft * 0.5, cy, cz), (ft, sy, thickness), mat="mc_titanium_dark", bucket="fine")
        # Backing plate recessed underneath so no void shows
        self.add_box((cx, cy, cz - thickness * 0.65), (sx - 0.02, sy - 0.02, 0.015), mat="mc_concrete_wet", bucket="raw")
        # Transverse & longitudinal grate bars
        for i in range(bars_x):
            bx = cx - (sx - 0.12) * 0.5 + (i / max(bars_x - 1, 1)) * (sx - 0.12)
            self.add_box((bx, cy, cz), (0.018, sy - 2 * ft, thickness * 0.85), mat=mat, bucket="fine")
        for j in range(bars_y):
            by = cy - (sy - 0.12) * 0.5 + (j / max(bars_y - 1, 1)) * (sy - 0.12)
            self.add_box((cx, by, cz + 0.004), (sx - 2 * ft, 0.014, thickness * 0.62), mat=mat, bucket="fine")

    def add_stencil_text(
        self,
        text: str,
        origin_xy: tuple[float, float],
        z_top: float,
        pixel_m: float = 0.09,
        mat: str = "mc_hazard_amber",
    ) -> None:
        ox, oy = origin_xy
        cx = ox
        for ch in text.upper():
            glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == "1":
                        px = cx + gx * pixel_m
                        py = oy - gy * pixel_m
                        self.add_box((px, py, z_top + 0.005), (pixel_m * 0.94, pixel_m * 0.94, 0.010), mat=mat, bucket="raw")
            cx += 6.2 * pixel_m

    def add_sculpted_planter_foliage(
        self,
        center: tuple[float, float, float],
        radius: float = 0.55,
        height: float = 0.85,
        fronds: int = 14,
    ) -> None:
        """Builds a sleek modern indoor architectural foliage cluster (arched sculptural fronds)."""
        cx, cy, cz = center
        bm = self._bm("sculpt")
        for k in range(fronds):
            ang = (2.0 * math.pi * k) / fronds + (0.28 if k % 2 else 0.0)
            tilt = 0.25 + 0.42 * (k % 3) / 2.0
            flen = height * (0.68 + 0.34 * ((k * 37) % 10) / 10.0)
            fw = 0.095 + 0.04 * (k % 2)
            ca, sa = math.cos(ang), math.sin(ang)
            r_dir = Vector((ca, sa, 0.0))
            t_dir = Vector((-sa, ca, 0.0))
            rings = []
            segs = 6
            for i in range(segs + 1):
                t = i / segs
                arch_r = radius * 0.16 + flen * math.sin(tilt) * (t ** 0.88)
                arch_z = flen * math.cos(tilt * 0.72) * t - 0.22 * flen * (t ** 2.3)
                w_here = fw * math.sin(t * math.pi) * (1.0 - 0.18 * t) + 0.008
                spine = Vector((cx, cy, cz)) + r_dir * arch_r + Vector((0.0, 0.0, arch_z))
                vL = bm.verts.new(spine - t_dir * w_here)
                vM = bm.verts.new(spine + Vector((0.0, 0.0, 0.015 * math.sin(t * math.pi))))
                vR = bm.verts.new(spine + t_dir * w_here)
                rings.append((vL, vM, vR))
            faces = []
            for i in range(segs):
                aL, aM, aR = rings[i]
                bL, bM, bR = rings[i + 1]
                for q in ([aL, aM, bM, bL], [aM, aR, bR, bM]):
                    try:
                        faces.append(bm.faces.new(q))
                    except ValueError:
                        pass
            self._tag_faces(faces, "mc_foliage")

    # -- Finalization: Bevels, Weighted Normals, Explicit Screen UVs, Pad UVs, Wear, Collision --
    def _apply_mod(self, obj, mod_type: str, **kwargs) -> None:
        mod = obj.modifiers.new(name=mod_type, type=mod_type)
        for k, v in kwargs.items():
            setattr(mod, k, v)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    def _project_uvs(self, mesh: bpy.types.Mesh) -> None:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        uv_layer = bm.loops.layers.uv.verify()
        pad_mat_indices = {
            i for i, m in enumerate(mesh.materials)
            if m is not None and m.name.endswith("mc_pad_surface")
        }
        screen_mat_indices = {
            i for i, m in enumerate(mesh.materials)
            if m is not None and any(m.name.endswith(s) for s in SCREEN_SLOTS)
        }
        pad_span = self.pad_uv_span or 12.0
        pad_half = pad_span * 0.5

        for f in bm.faces:
            if f.material_index in screen_mat_indices:
                # Preserve exact [0..1] screen/sign UV coordinates written by screen bucket!
                continue
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            if f.material_index in pad_mat_indices and az >= ax and az >= ay:
                for l in f.loops:
                    c = l.vert.co
                    l[uv_layer].uv = ((c.x + pad_half) / pad_span, (c.y + pad_half) / pad_span)
            else:
                for l in f.loops:
                    c = l.vert.co
                    if az >= ax and az >= ay:
                        l[uv_layer].uv = (c.x, c.y)
                    elif ax >= ay:
                        l[uv_layer].uv = (c.y * (1.0 if n.x >= 0 else -1.0), c.z)
                    else:
                        l[uv_layer].uv = (c.x * (1.0 if n.y >= 0 else -1.0), c.z)
        bm.to_mesh(mesh)
        bm.free()

    def _bake_wear_fast(self, mesh: bpy.types.Mesh) -> None:
        n_verts = len(mesh.vertices)
        if n_verts == 0:
            return
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        wear_r = np.zeros(n_verts, dtype=np.float32)
        wear_g = np.zeros(n_verts, dtype=np.float32)
        for v in bm.verts:
            convex = 0.0
            concave = 0.0
            for e in v.link_edges:
                if len(e.link_faces) == 2:
                    f0, f1 = e.link_faces[0], e.link_faces[1]
                    dot_n = max(-1.0, min(1.0, f0.normal.dot(f1.normal)))
                    if dot_n < 0.96:
                        ang = math.acos(dot_n)
                        delta = f1.calc_center_median() - f0.calc_center_median()
                        val = min(1.0, (ang - 0.25) / 1.1)
                        if f0.normal.dot(delta) < 0.0:
                            if val > convex:
                                convex = val
                        else:
                            if val > concave:
                                concave = val
            z_grime = max(0.0, 1.0 - abs(v.co.z) / 0.50) * 0.35
            wear_r[v.index] = convex
            wear_g[v.index] = min(1.0, max(concave, z_grime))
        bm.free()

        col_attr = mesh.color_attributes.get("Wear")
        if col_attr is None:
            col_attr = mesh.color_attributes.new("Wear", "BYTE_COLOR", "CORNER")
        n_loops = len(mesh.loops)
        loop_verts = np.empty(n_loops, dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", loop_verts)
        rgba = np.ones((n_loops, 4), dtype=np.float32)
        rgba[:, 0] = wear_r[loop_verts]
        rgba[:, 1] = wear_g[loop_verts]
        rgba[:, 2] = 0.0
        col_attr.data.foreach_set("color", rgba.reshape(-1))

    def finish(
        self,
        biome: str = "vesper",
        tier: str = "upper",
    ) -> tuple[bpy.types.Object, bpy.types.Object | None]:
        bucket_objs = []
        mats = [get_mc_material(s, biome=biome, tier=tier) for s in MC_SLOTS]

        # Build dedicated explicit-UV screen mesh if any screen_quads exist
        if self.screen_quads:
            sbm = bmesh.new()
            uv_layer = sbm.loops.layers.uv.verify()
            uv_coords = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
            for pts, mat in self.screen_quads:
                vs = [sbm.verts.new(Vector(p)) for p in pts]
                try:
                    f = sbm.faces.new(vs)
                    f.material_index = MC_SLOT_IDX[mat]
                    for l, uv in zip(f.loops, uv_coords):
                        l[uv_layer].uv = uv
                except ValueError:
                    pass
            smesh = bpy.data.meshes.new(f"{self.name}_screen")
            sbm.to_mesh(smesh)
            sbm.free()
            for m in mats:
                smesh.materials.append(m)
            sobj = bpy.data.objects.new(smesh.name, smesh)
            bpy.context.scene.collection.objects.link(sobj)
            bucket_objs.append(sobj)

        for kind, bm in sorted(self.buckets.items()):
            if len(bm.verts) == 0:
                bm.free()
                continue
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            mesh = bpy.data.meshes.new(f"{self.name}_{kind}")
            bm.to_mesh(mesh)
            bm.free()
            for m in mats:
                mesh.materials.append(m)
            obj = bpy.data.objects.new(mesh.name, mesh)
            bpy.context.scene.collection.objects.link(obj)

            width, segs, angle = MC_BUCKETS[kind]
            if width > 0.0:
                self._apply_mod(
                    obj, "BEVEL",
                    width=width, segments=segs, limit_method="ANGLE",
                    angle_limit=math.radians(angle), use_clamp_overlap=True, harden_normals=False,
                )
            obj.data.shade_smooth()
            if kind not in ("sculpt", "cable", "screen"):
                try:
                    obj.data.set_sharp_from_angle(angle=math.radians(angle if width == 0.0 else max(angle, 44.0)))
                except Exception:
                    pass
                self._apply_mod(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=65, mode="FACE_AREA")
            bucket_objs.append(obj)

        self.buckets.clear()
        self.screen_quads.clear()
        if not bucket_objs:
            raise RuntimeError(f"McBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()
        obj = bpy.context.view_layer.objects.active
        obj.name = self.name
        obj.data.name = self.name
        bpy.ops.object.material_slot_remove_unused()

        self._project_uvs(obj.data)
        self._bake_wear_fast(obj.data)
        obj.data.calc_loop_triangles()

        col_obj = None
        if self.colliders:
            cbm = bmesh.new()
            for col in self.colliders:
                cverts = [cbm.verts.new(Vector(p)) for p in col["pts"]]
                for fidx in col["faces"]:
                    try:
                        cbm.faces.new([cverts[i] for i in fidx])
                    except ValueError:
                        pass
            bmesh.ops.recalc_face_normals(cbm, faces=cbm.faces)
            cmesh = bpy.data.meshes.new(f"{self.name}_c")
            cbm.to_mesh(cmesh)
            cbm.free()
            col_obj = bpy.data.objects.new(f"{self.name}_c", cmesh)
            bpy.context.scene.collection.objects.link(col_obj)

        return obj, col_obj


# ===========================================================================
# CATEGORY 1: Undercity & Lower-Tier Infrastructure (7 parts — Wealth 0.25)
# ===========================================================================

def _oct_pts(r: float, cham: float | None = None) -> list[tuple[float, float]]:
    c = r * 0.42 if cham is None else cham
    k = r - c
    return [
        (-k, -r), (+k, -r), (+r, -k), (+r, +k),
        (+k, +r), (-k, +r), (-r, +k), (-r, -k),
    ]


def _build_under_megacolumn_8m(b: McBuilder) -> None:
    """Massive chamfered brutalist concrete & titanium superstructure column w/ bolted collars, pipes & warning strips."""
    # Deep -4.0m concrete burial foundation skirt
    b.add_prism(_oct_pts(1.62, 0.50), -4.0, 0.0, mat="mc_concrete_wet", bucket="chunky")
    # Flared armored concrete plinth (Z = 0.0..1.4)
    b.add_tapered_prism(_oct_pts(1.56, 0.48), _oct_pts(1.26, 0.40), 0.0, 1.40, mat="mc_concrete_wet", bucket="chunky")
    # Main 8.0m vertical superstructure shaft (Z = 1.40..8.00)
    b.add_prism(_oct_pts(1.20, 0.38), 1.40, 8.00, mat="mc_concrete", bucket="chunky")
    # Upper flared capital corbel supporting mid-tier city slab (Z = 7.10..8.00)
    b.add_tapered_prism(_oct_pts(1.24, 0.38), _oct_pts(1.68, 0.52), 7.10, 8.00, mat="mc_concrete", bucket="chunky")

    # 4 heavy bolted steel collar bands wrapping the megacolumn shaft
    for zc in (1.45, 3.60, 5.75, 7.20):
        b.add_oct_ring(0.0, 0.0, 1.32, 1.16, zc - 0.16, zc + 0.16, mat="mc_titanium_dark", bucket="plate", segs=8)
        for ang_deg in range(0, 360, 45):
            a = math.radians(ang_deg)
            p = (math.cos(a) * 1.32, math.sin(a) * 1.32, zc)
            b.add_bolt_row(
                (p[0], p[1], zc - 0.08), (p[0], p[1], zc + 0.08), 2,
                normal=(math.cos(a), math.sin(a), 0.0), radius=0.024, height=0.025,
            )

    # 4 corner structural titanium I-beam ribs climbing the chamfered corners
    for ang_deg in (45, 135, 225, 315):
        a = math.radians(ang_deg)
        ca, sa = math.cos(a), math.sin(a)
        b.add_box((ca * 1.18, sa * 1.18, 4.40), (0.34, 0.24, 6.20), mat="mc_titanium_dark", bucket="plate", rot=(0, 0, a))
        b.add_box((ca * 1.30, sa * 1.30, 4.40), (0.14, 0.30, 6.10), mat="mc_titanium", bucket="frame", rot=(0, 0, a))

    # Vertical industrial drainage & pressurized coolant pipe clusters on 2 opposite faces
    for sx in (-1.0, 1.0):
        for dy, r in ((-0.36, 0.095), (-0.12, 0.068), (+0.16, 0.082), (+0.38, 0.055)):
            px = sx * 1.34
            b.add_pipe_flanged((px, dy, 0.15), (px, dy, 7.65), radius=r, mat="mc_titanium_dark", flange_mat="mc_titanium", flanges=5, segs=12)
        # Mounting pipe clamp brackets
        for zb in (1.9, 3.3, 4.9, 6.4):
            b.add_box((sx * 1.28, 0.0, zb), (0.20, 0.96, 0.08), mat="mc_titanium", bucket="frame")

    # Amber high-vis warning bumper bands around base + glowing sector lightbox panels on +/-Y faces
    for sy in (-1.0, 1.0):
        b.add_box((0.0, sy * 1.46, 0.62), (1.16, 0.08, 0.24), mat="mc_hazard_amber", bucket="frame")
        b.add_box((0.0, sy * 1.24, 2.55), (0.84, 0.14, 0.56), mat="mc_titanium_dark", bucket="plate")
        b.add_box((0.0, sy * 1.31, 2.55), (0.68, 0.04, 0.10), mat="mc_emissive_amber", bucket="raw")
        b.add_box((0.0, sy * 1.31, 2.74), (0.68, 0.04, 0.08), mat="mc_emissive_cyan", bucket="raw")
        # Utility junction box + sagging hose on lower shaft
        b.add_box((0.46, sy * 1.26, 1.92), (0.34, 0.18, 0.44), mat="mc_corrugated", bucket="plate")
        b.add_sagging_cables(
            (0.46, sy * 1.32, 1.72), (-0.42, sy * 1.32, 1.56),
            sag=0.18, strands=2, radius=0.020, mats=("mc_cable_black", "mc_hazard_amber"),
        )

    b.add_collider_box((0.0, 0.0, 4.0), (2.7, 2.7, 8.0))
    b.add_socket("top_tier", (0.0, 0.0, 8.0), (0.0, 0.0, 1.0), "tier")
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")


def _build_under_alley_wall_4m(b: McBuilder) -> None:
    """Deep boolean-recessed lower-city facade wall w/ armored roller shutter, vent grilles, conduits & vertical neon sign."""
    # Watertight thick concrete backing core (Y in [0.05, 0.48], X in [-2.0, +2.0], Z in [-0.4, 3.6])
    b.add_box((0.0, 0.26, 1.60), (4.0, 0.44, 4.0), mat="mc_concrete", bucket="chunky")
    # Wet darkened base curb plinth
    b.add_box((0.0, -0.06, 0.24), (4.0, 0.56, 0.48), mat="mc_concrete_wet", bucket="chunky")
    # Heavy concrete side pilasters framing the recessed bay
    for sx in (-1.0, 1.0):
        b.add_box((sx * 1.82, -0.14, 1.80), (0.36, 0.48, 3.60), mat="mc_concrete", bucket="chunky")
        b.add_box((sx * 1.66, -0.26, 1.80), (0.08, 0.26, 3.44), mat="mc_titanium_dark", bucket="frame")
    # Upper concrete lintel overhang + drip visor
    b.add_box((0.0, -0.18, 3.34), (4.0, 0.54, 0.52), mat="mc_concrete", bucket="chunky")
    b.add_box((0.0, -0.46, 3.04), (3.88, 0.34, 0.09), mat="mc_titanium_dark", bucket="plate", rot=(0.14, 0.0, 0.0))

    # Deep recessed left bay: Armored Corrugated Roller Shutter (X in [-1.52, +0.36], Z in [0.0, 2.55])
    b.add_box((-0.58, -0.10, 2.66), (1.98, 0.36, 0.28), mat="mc_titanium_dark", bucket="plate")  # Shutter drum housing
    for side_x in (-1.52, +0.36):
        b.add_box((side_x, -0.06, 1.30), (0.12, 0.26, 2.60), mat="mc_titanium_dark", bucket="frame")
    # 16 ribbed interlocking steel shutter slats
    for i in range(16):
        sz = 0.14 + i * 0.15
        b.add_box((-0.58, 0.01, sz), (1.76, 0.055, 0.125), mat="mc_corrugated", bucket="plate")
        b.add_box((-0.58, -0.018, sz + 0.05), (1.74, 0.018, 0.022), mat="mc_titanium_dark", bucket="fine")
    # Bottom heavy latch bar + amber hazard stripe
    b.add_box((-0.58, -0.03, 0.10), (1.78, 0.09, 0.14), mat="mc_hazard_amber", bucket="frame")

    # Right recessed utility bay (X in [0.58, 1.56]): Armored louver vent + electrical breaker box
    b.add_louver_bank((1.06, -0.02, 2.18), width=0.92, height=0.86, depth=0.14, blades=7, mat_blade="mc_titanium", mat_frame="mc_titanium_dark")
    # Industrial meter / breaker cabinet + keypad + indicator LEDs
    b.add_box((1.06, -0.10, 1.18), (0.68, 0.22, 0.78), mat="mc_titanium_dark", bucket="plate")
    b.add_box((1.06, -0.22, 1.18), (0.58, 0.03, 0.68), mat="mc_corrugated", bucket="frame")
    b.add_box((0.92, -0.24, 1.38), (0.12, 0.02, 0.04), mat="mc_emissive_amber", bucket="raw")
    b.add_box((1.20, -0.24, 1.38), (0.06, 0.02, 0.04), mat="mc_emissive_green", bucket="raw")

    # Exposed horizontal & vertical utility conduits + sagging wires across the upper lintel
    for zc, r in ((2.94, 0.044), (2.80, 0.032)):
        b.add_pipe_flanged((-1.95, -0.24, zc), (1.95, -0.24, zc), radius=r, mat="mc_titanium_dark", flanges=4, segs=10)
    b.add_pipe_flanged((1.48, -0.14, 0.45), (1.48, -0.14, 2.94), radius=0.038, mat="mc_titanium_dark", flanges=3, segs=10)
    b.add_sagging_cables((-1.78, -0.34, 3.10), (1.78, -0.34, 3.06), sag=0.18, strands=2, radius=0.018)

    # Bold cantilevered Vertical Glowing Neon Blade Sign (X = +1.55, projecting out into alley toward -Y!)
    # Double-sided crisp procedural neon sign (`mc_sign_neon_cyan`) framed in dark steel with mounting struts!
    for zs in (1.45, 2.75):
        b.add_box((1.62, -0.42, zs), (0.08, 0.56, 0.08), mat="mc_titanium_dark", bucket="frame")
    b.add_box((1.62, -0.78, 2.15), (0.10, 0.86, 1.84), mat="mc_titanium_dark", bucket="plate")
    # Crisp UV-mapped vertical neon graphics on BOTH +X (Cyan Transit) and -X (Magenta/Amber Cyber-Repair) faces!
    b.add_screen_quad((1.566, -0.78, 2.15), width=0.76, height=1.70, mat="mc_sign_neon_alt", facing="-X")
    b.add_screen_quad((1.674, -0.78, 2.15), width=0.76, height=1.70, mat="mc_sign_neon_cyan", facing="+X")
    # Outer neon rim tube along front edge of blade sign
    b.add_cyl((1.62, -1.23, 1.25), (1.62, -1.23, 3.05), 0.022, 0.022, mat="mc_emissive_magenta", bucket="raw", segs=10)

    # Wall-mounted caged sodium-amber alley sconce light
    b.add_box((-0.58, -0.32, 2.86), (0.52, 0.22, 0.16), mat="mc_titanium_dark", bucket="frame")
    b.add_box((-0.58, -0.34, 2.77), (0.44, 0.14, 0.04), mat="mc_emissive_amber", bucket="raw")

    b.add_collider_box((0.0, 0.10, 1.80), (4.0, 0.72, 3.60))
    b.add_socket("edge_w", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("edge_e", (+2.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("top_tier", (0.0, 0.0, 3.6), (0.0, 0.0, 1.0), "tier")


def _build_under_conduit_bridge_8m(b: McBuilder) -> None:
    """Overhead 8m alleyway utility gantry w/ Warren truss, thick flanged pipes, sagging Bezier wires & hanging lamps."""
    # End heavy bolted wall-anchor gusset plates at X = -4.0 and +4.0
    for sx in (-1.0, 1.0):
        b.add_box((sx * 3.90, 0.0, 0.72), (0.20, 1.64, 1.56), mat="mc_titanium_dark", bucket="plate")
        b.add_bolt_row((sx * 3.80, -0.68, 0.18), (sx * 3.80, -0.68, 1.28), 4, normal=(-sx, 0, 0), radius=0.024)
        b.add_bolt_row((sx * 3.80, +0.68, 0.18), (sx * 3.80, +0.68, 1.28), 4, normal=(-sx, 0, 0), radius=0.024)

    # Twin Warren steel truss side girders (Y = -0.68 and +0.68, Z = 0.18..1.28)
    for sy in (-0.68, +0.68):
        b.add_box((0.0, sy, 0.22), (7.80, 0.11, 0.12), mat="mc_titanium_dark", bucket="frame")
        b.add_box((0.0, sy, 1.24), (7.80, 0.11, 0.12), mat="mc_titanium_dark", bucket="frame")
        for i in range(8):
            x0 = -3.70 + i * (7.40 / 8.0)
            x1 = x0 + (7.40 / 8.0)
            b.add_cyl((x0, sy, 0.22), (x0, sy, 1.24), 0.036, 0.036, mat="mc_titanium_dark", bucket="frame", segs=8)
            if i % 2 == 0:
                b.add_cyl((x0, sy, 0.22), (x1, sy, 1.24), 0.030, 0.030, mat="mc_titanium", bucket="frame", segs=8)
            else:
                b.add_cyl((x0, sy, 1.24), (x1, sy, 0.22), 0.030, 0.030, mat="mc_titanium", bucket="frame", segs=8)

    # Transverse cross-beams + perforated steel cable tray deck
    for x in (-3.2, -1.6, 0.0, +1.6, +3.2):
        b.add_box((x, 0.0, 0.22), (0.12, 1.48, 0.10), mat="mc_titanium_dark", bucket="frame")
        b.add_box((x, 0.0, 1.24), (0.10, 1.44, 0.08), mat="mc_titanium_dark", bucket="frame")
    b.add_grate_panel((0.0, 0.0, 0.30), (7.50, 1.24), thickness=0.04, bars_x=18, bars_y=4, mat="mc_grate")

    # 4 heavy insulated overhead coolant/steam pipes with bolted collar flanges
    pipe_specs = [
        (-0.40, 0.88, 0.16, "mc_corrugated", "mc_titanium_dark"),
        (-0.04, 0.96, 0.19, "mc_titanium_dark", "mc_hazard_amber"),
        (+0.32, 0.82, 0.13, "mc_titanium", "mc_titanium_dark"),
        (+0.50, 0.56, 0.09, "mc_painted_accent", "mc_titanium"),
    ]
    for py, pz, r, mp, mf in pipe_specs:
        b.add_pipe_flanged((-3.84, py, pz), (3.84, py, pz), radius=r, mat=mp, flange_mat=mf, flanges=7, segs=14)

    # 6 lush sagging Bezier cable/hose bundles draping realistically underneath the gantry!
    b.add_sagging_cables((-3.75, -0.52, 0.16), (3.75, -0.52, 0.16), sag=0.58, strands=3, radius=0.026, mats=("mc_cable_black", "mc_titanium_dark", "mc_hazard_amber"))
    b.add_sagging_cables((-3.75, +0.46, 0.16), (3.75, +0.46, 0.16), sag=0.44, strands=3, radius=0.022, mats=("mc_cable_black", "mc_cable_black", "mc_titanium_dark"))
    # Central mid-span pressure junction manifold box
    b.add_box((0.0, -0.78, 0.72), (0.96, 0.24, 0.62), mat="mc_titanium_dark", bucket="plate")
    b.add_box((0.0, -0.91, 0.86), (0.78, 0.03, 0.10), mat="mc_emissive_cyan", bucket="raw")

    # 2 suspended caged alley street lamps hanging cleanly beneath the bridge
    for lx, lmat in ((-1.85, "mc_emissive_amber"), (+1.85, "mc_emissive_cyan")):
        b.add_cyl((lx, 0.0, 0.18), (lx, 0.0, -0.32), 0.028, 0.028, mat="mc_titanium_dark", bucket="frame", segs=8)
        b.add_box((lx, 0.0, -0.36), (0.76, 0.34, 0.14), mat="mc_titanium_dark", bucket="plate")
        b.add_box((lx, 0.0, -0.44), (0.64, 0.24, 0.05), mat=lmat, bucket="raw")
        # Protective lamp cage bars
        for gx in (-0.28, -0.10, +0.10, +0.28):
            b.add_box((lx + gx, 0.0, -0.47), (0.018, 0.28, 0.02), mat="mc_titanium_dark", bucket="fine")

    b.add_collider_box((0.0, 0.0, 0.74), (8.0, 1.64, 1.56))
    b.add_socket("span_w", (-4.0, 0.0, 0.72), (-1.0, 0.0, 0.0), "alley_span")
    b.add_socket("span_e", (+4.0, 0.0, 0.72), (+1.0, 0.0, 0.0), "alley_span")


def _build_under_kiosk_stall_4m(b: McBuilder) -> None:
    """Neon-lit undercity noodle/data-broker kiosk w/ corrugated awning, crisp menu board, stools & steam vent."""
    # Base wet-concrete & steel floor plinth
    b.add_box((0.0, 0.0, 0.08), (3.88, 2.50, 0.16), mat="mc_concrete_wet", bucket="chunky")
    # Main kiosk armored steel booth rear + side walls (open serving window facing -Y!)
    b.add_box((0.0, 0.96, 1.58), (3.60, 0.28, 2.96), mat="mc_titanium_dark", bucket="plate")
    for sx in (-1.0, 1.0):
        b.add_box((sx * 1.72, 0.22, 1.58), (0.24, 1.72, 2.96), mat="mc_corrugated", bucket="plate")
        # Corner structural pipes
        b.add_cyl((sx * 1.74, -0.62, 0.14), (sx * 1.74, -0.62, 3.04), 0.058, 0.058, mat="mc_titanium", bucket="frame", segs=12)
    # Lower front counter skirt + chamfered brushed-titanium serving bar (Z = 0.08..1.08)
    b.add_box((0.0, -0.58, 0.54), (3.32, 0.42, 0.92), mat="mc_titanium_dark", bucket="plate")
    b.add_box((0.0, -0.72, 1.04), (3.56, 0.72, 0.08), mat="mc_titanium", bucket="plate")
    # Warm under-counter neon glow strip
    b.add_box((0.0, -0.82, 0.96), (3.24, 0.04, 0.05), mat="mc_emissive_amber", bucket="raw")
    b.add_box((0.0, -0.80, 0.18), (3.24, 0.04, 0.05), mat="mc_emissive_magenta", bucket="raw")

    # Interior kitchen details: glowing steam broth vat, stacked bowls, datapad terminal, hanging shelves
    b.add_box((0.0, 0.68, 1.00), (3.18, 0.56, 0.10), mat="mc_titanium", bucket="plate")
    b.add_cyl((-0.78, 0.58, 1.04), (-0.78, 0.58, 1.44), 0.24, 0.26, mat="mc_titanium", bucket="plate", segs=16)
    b.add_cyl((-0.78, 0.58, 1.44), (-0.78, 0.58, 1.47), 0.22, 0.22, mat="mc_emissive_amber", bucket="raw", segs=14)
    # Overhead stainless exhaust hood & roof duct stack
    b.add_tapered_prism(
        [(-1.2, 0.15), (+0.2, 0.15), (+0.2, 0.85), (-1.2, 0.85)],
        [(-0.9, 0.35), (-0.1, 0.35), (-0.1, 0.75), (-0.9, 0.75)],
        2.12, 2.75, mat="mc_titanium", bucket="plate",
    )
    b.add_cyl((-0.50, 0.55, 2.72), (-0.50, 0.55, 3.45), 0.22, 0.22, mat="mc_titanium_dark", bucket="frame", segs=14)
    b.add_louver_bank((0.95, 0.82, 2.15), width=1.10, height=0.58, depth=0.14, blades=5)

    # Stacked serving bowls & glowing data-broker terminal on serving counter
    for bx in (-0.95, -0.35, +0.25):
        b.add_cyl((bx, -0.68, 1.08), (bx, -0.68, 1.18), 0.07, 0.11, mat="mc_painted_accent", bucket="fine", segs=12)
    b.add_box((1.05, -0.64, 1.24), (0.44, 0.26, 0.28), mat="mc_titanium_dark", bucket="plate", rot=(0.24, 0.0, -0.25))
    b.add_screen_quad((1.02, -0.775, 1.26), width=0.38, height=0.22, mat="mc_screen_security", facing="-Y", tilt_x=0.24, yaw_z=-0.25)

    # Overhanging sloped corrugated metal rain awning + glowing underside task light
    b.add_box((0.0, -0.66, 2.66), (3.92, 1.88, 0.14), mat="mc_titanium_dark", bucket="plate", rot=(0.18, 0.0, 0.0))
    for i in range(13):
        rx = -1.80 + i * 0.30
        b.add_box((rx, -0.66, 2.74), (0.14, 1.84, 0.06), mat="mc_corrugated", bucket="frame", rot=(0.18, 0.0, 0.0))
    # Awning diagonal support struts
    for sx in (-1.66, +1.66):
        b.add_cyl((sx, -0.62, 2.02), (sx, -1.42, 2.50), 0.032, 0.032, mat="mc_titanium", bucket="frame", segs=10)
    # Warm work-light bar under awning
    b.add_box((0.0, -0.62, 2.48), (2.90, 0.16, 0.05), mat="mc_emissive_warm", bucket="raw")

    # Hero Crisp Neon Menu Board mounted atop front awning fascia (`mc_sign_neon_kiosk`!)
    b.add_box((0.0, -1.46, 3.04), (3.24, 0.16, 0.96), mat="mc_titanium_dark", bucket="plate")
    b.add_screen_quad((0.0, -1.546, 3.04), width=3.08, height=0.84, mat="mc_sign_neon_kiosk", facing="-Y")
    # Glowing cyan/magenta neon tube accents framing awning corners
    b.add_cyl((-1.82, -1.56, 2.44), (+1.82, -1.56, 2.44), 0.020, 0.020, mat="mc_emissive_cyan", bucket="raw", segs=8)

    # 3 Bolted chrome-and-upholstered bar stools in front of counter (matte fabric seats!)
    for sx in (-1.05, 0.0, +1.05):
        b.add_cyl((sx, -1.24, 0.08), (sx, -1.24, 0.14), 0.18, 0.16, mat="mc_titanium_dark", bucket="frame", segs=14)
        b.add_cyl((sx, -1.24, 0.14), (sx, -1.24, 0.72), 0.036, 0.036, mat="mc_titanium", bucket="frame", segs=12)
        b.add_oct_ring(sx, -1.24, 0.19, 0.165, 0.30, 0.325, mat="mc_titanium", bucket="fine", segs=14)
        b.add_cyl((sx, -1.24, 0.72), (sx, -1.24, 0.80), 0.21, 0.20, mat="mc_fabric_seat", bucket="sculpt", segs=18)

    b.add_collider_box((0.0, 0.0, 1.65), (3.9, 2.8, 3.3))
    b.add_socket("ground", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")


def _build_under_grate_walkway_4m(b: McBuilder) -> None:
    """Wet dark concrete & recessed industrial steel grating street deck w/ curbs & glowing bollard lights."""
    # Deep watertight wet-concrete street slab (X, Y in [-2.0, +2.0], Z in [-0.45, 0.0])
    b.add_box((0.0, 0.0, -0.24), (4.0, 4.0, 0.44), mat="mc_concrete_wet", bucket="chunky")
    # Recessed storm-drain trench along center X axis (Y in [-0.72, +0.72])
    b.add_box((0.0, -1.36, -0.02), (4.0, 1.28, 0.06), mat="mc_concrete_wet", bucket="plate")
    b.add_box((0.0, +1.36, -0.02), (4.0, 1.28, 0.06), mat="mc_concrete_wet", bucket="plate")
    # 2 side-by-side high-detail multi-bar industrial steel grates flush at Z = 0.0
    for gx in (-1.0, +1.0):
        b.add_grate_panel((gx, 0.0, -0.01), (1.94, 1.38), thickness=0.045, bars_x=10, bars_y=5, mat="mc_grate")
    # Raised bevelled sidewalk curb ONLY along outer edge Y = +1.80 (leaving Y = -2.0 flush for wide 8m double-lane streets!)
    b.add_box((0.0, +1.80, 0.07), (4.0, 0.40, 0.14), mat="mc_concrete", bucket="chunky")
    b.add_box((0.0, +1.59, 0.08), (3.92, 0.045, 0.05), mat="mc_hazard_amber", bucket="fine")
    # Center-lane recessed tactile guidance strip along Y = -1.94 (flush, zero obstruction!)
    b.add_box((0.0, -1.94, 0.004), (3.96, 0.08, 0.012), mat="mc_titanium_dark", bucket="fine")
    for dx in (-1.2, +1.2):
        b.add_box((dx, +1.56, 0.02), (0.42, 0.08, 0.05), mat="mc_titanium_dark", bucket="fine")
    # 2 Armored illuminated street bollards along the outer sidewalk curb ONLY (zero center-street clutter!)
    for bx in (-1.65, +1.65):
        b.add_cyl((bx, +1.78, 0.12), (bx, +1.78, 0.88), 0.095, 0.080, mat="mc_titanium_dark", bucket="plate", segs=14)
        b.add_cyl((bx, +1.78, 0.68), (bx, +1.78, 0.78), 0.088, 0.088, mat="mc_emissive_amber", bucket="raw", segs=12)
        b.add_cyl((bx, +1.78, 0.88), (bx, +1.78, 0.94), 0.088, 0.062, mat="mc_titanium", bucket="plate", segs=12)

    b.add_collider_box((0.0, 0.0, -0.22), (4.0, 4.0, 0.44))
    b.add_socket("edge_w", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "plaza")
    b.add_socket("edge_e", (+2.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "plaza")


def _build_under_exhaust_fan_4m(b: McBuilder) -> None:
    """Recessed massive industrial city-level atmospheric heat-exchanger vent bay w/ 9-blade turbine & warm steam glow."""
    # Thick watertight outer concrete surround housing (Z in [0.0, 3.6], Y in [-0.28, +0.62])
    b.add_box((0.0, 0.56, 1.80), (4.0, 0.18, 3.60), mat="mc_titanium_dark", bucket="chunky")  # Back plenum wall
    # Top, bottom, left, right massive bevelled concrete frame walls around the 2.7m recessed turbine pit
    b.add_box((0.0, 0.08, 0.28), (4.0, 0.82, 0.56), mat="mc_concrete_wet", bucket="chunky")
    b.add_box((0.0, 0.08, 3.32), (4.0, 0.82, 0.56), mat="mc_concrete", bucket="chunky")
    b.add_box((-1.68, 0.08, 1.80), (0.64, 0.82, 2.52), mat="mc_concrete", bucket="chunky")
    b.add_box((+1.68, 0.08, 1.80), (0.64, 0.82, 2.52), mat="mc_concrete", bucket="chunky")

    # Warm amber backlit steam chamber wall behind fan blades!
    b.add_box((0.0, 0.44, 1.80), (2.56, 0.04, 2.40), mat="mc_emissive_amber", bucket="raw")

    # Bolted octagonal steel cowling ring framing the 2.48m diameter turbine shroud
    rot_x90 = Matrix.Translation(Vector((0.0, 0.12, 1.80))) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    # Build octagonal duct ring via segments around (0, y, 1.80)
    r_out, r_in = 1.38, 1.18
    for s in range(12):
        a0 = 2.0 * math.pi * s / 12
        a1 = 2.0 * math.pi * (s + 1) / 12
        am = 0.5 * (a0 + a1)
        seg_len = 2.0 * r_out * math.sin(math.pi / 12) + 0.04
        cx = math.cos(am) * (0.5 * (r_out + r_in))
        cz = 1.80 + math.sin(am) * (0.5 * (r_out + r_in))
        b.add_box((cx, 0.06, cz), (seg_len, 0.52, r_out - r_in), mat="mc_titanium_dark", bucket="plate", rot=(0.0, -am + math.pi * 0.5, 0.0))

    # Central heavy motor hub + 4 radial stator struts + 9 pitched industrial fan blades!
    b.add_cyl((0.0, -0.02, 1.80), (0.0, 0.44, 1.80), 0.34, 0.38, mat="mc_titanium_dark", bucket="plate", segs=18)
    b.add_cyl((0.0, -0.08, 1.80), (0.0, -0.01, 1.80), 0.24, 0.32, mat="mc_hazard_amber", bucket="plate", segs=16)
    for k in range(4):
        ang = math.radians(45 + k * 90)
        p1 = (math.cos(ang) * 1.24, 0.06, 1.80 + math.sin(ang) * 1.24)
        b.add_cyl((0.0, 0.06, 1.80), p1, 0.052, 0.046, mat="mc_titanium_dark", bucket="frame", segs=10)
    for k in range(9):
        ang = 2.0 * math.pi * k / 9.0
        # Rotated pitched airfoil blade
        rm = Matrix.Translation(Vector((0.0, 0.22, 1.80))) @ Matrix.Rotation(ang, 4, "Y") @ Matrix.Rotation(0.46, 4, "X")
        bm = b._bm("plate")
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=rm @ Matrix.Translation(Vector((0.72, 0.0, 0.0))) @ Matrix.Diagonal((0.86, 0.036, 0.26, 1.0)))
        verts = set(res["verts"])
        b._tag_faces([f for f in bm.faces if all(v in verts for v in f.verts)], "mc_titanium")

    # Armored horizontal exterior blast louvers + protective cross-bars at Y = -0.26
    for i in range(9):
        lz = 0.66 + i * 0.285
        b.add_box((0.0, -0.24, lz), (2.72, 0.16, 0.036), mat="mc_titanium_dark", bucket="frame", rot=(0.38, 0.0, 0.0))
    for gx in (-0.88, 0.0, +0.88):
        b.add_box((gx, -0.32, 1.80), (0.048, 0.06, 2.58), mat="mc_titanium", bucket="frame")

    # Top caution stripe + glowing red/amber rotating warning beacon + side steam pipe
    b.add_box((0.0, -0.34, 3.16), (3.40, 0.05, 0.12), mat="mc_hazard_amber", bucket="frame")
    b.add_cyl((1.58, -0.38, 3.18), (1.58, -0.38, 3.40), 0.065, 0.058, mat="mc_emissive_amber", bucket="raw", segs=12)
    b.add_pipe_flanged((-1.78, -0.36, 0.25), (-1.78, -0.36, 3.45), radius=0.075, mat="mc_corrugated", flanges=4)

    b.add_collider_box((0.0, 0.16, 1.80), (4.0, 0.92, 3.60))
    b.add_socket("edge_w", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("edge_e", (+2.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")


def _build_under_transit_arch_8m(b: McBuilder) -> None:
    """Heavy 8m brutalist concrete-and-steel lower-city pedestrian/rail underpass archway (6.2m x 4.4m clear)."""
    # Deep -4.0m concrete burial footings on both sides
    for sx in (-1.0, 1.0):
        b.add_box((sx * 3.45, 0.0, -2.0), (1.16, 2.30, 4.0), mat="mc_concrete_wet", bucket="chunky")
    # Left & right monumental chamfered piers + angled haunch arch crown (extruded along Y in [-1.10, +1.10])
    arch_pts = [
        (-4.00, 0.00), (-3.05, 0.00), (-3.05, 3.20), (-2.15, 4.40),
        (+2.15, 4.40), (+3.05, 3.20), (+3.05, 0.00), (+4.00, 0.00),
        (+4.00, 5.40), (-4.00, 5.40),
    ]
    b.add_extrude_xz(arch_pts, -1.05, +1.05, mat="mc_concrete", bucket="chunky")
    # Wet lower concrete bumper plinths on both inner pier bases
    for sx in (-1.0, 1.0):
        b.add_box((sx * 3.00, 0.0, 0.36), (0.28, 2.28, 0.72), mat="mc_concrete_wet", bucket="chunky")
        b.add_box((sx * 2.86, 0.0, 0.56), (0.04, 2.18, 0.14), mat="mc_hazard_amber", bucket="fine")

    # 3 Heavy bolted steel arch reinforcement ribs lining the soffit & front/back facades
    for ry in (-1.08, 0.0, +1.08):
        # Vertical legs + diagonal haunches + top soffit beam
        for sx in (-1.0, 1.0):
            b.add_box((sx * 3.00, ry, 1.62), (0.18, 0.22, 3.20), mat="mc_titanium_dark", bucket="plate")
            b.add_cyl((sx * 3.00, ry, 3.16), (sx * 2.12, ry, 4.38), 0.13, 0.13, mat="mc_titanium_dark", bucket="plate", segs=8)
        b.add_box((0.0, ry, 4.38), (4.38, 0.22, 0.20), mat="mc_titanium_dark", bucket="plate")
        b.add_bolt_row((-1.90, ry, 4.30), (+1.90, ry, 4.30), 8, normal=(0, 0, -1), radius=0.022)

    # Recessed under-arch warm sodium & cyan guidance light strips
    for ly in (-0.54, +0.54):
        b.add_box((0.0, ly, 4.34), (3.60, 0.12, 0.06), mat="mc_emissive_amber", bucket="raw")
    for fy in (-1.12, +1.12):
        b.add_box((0.0, fy, 4.86), (4.80, 0.08, 0.10), mat="mc_emissive_cyan", bucket="raw")
        # Overhead utility conduit crossing arch fascia
        b.add_pipe_flanged((-3.85, fy * 1.05, 5.14), (3.85, fy * 1.05, 5.14), radius=0.065, mat="mc_titanium_dark", flanges=6)

    b.add_collider_box((-3.52, 0.0, 2.70), (0.96, 2.20, 5.40))
    b.add_collider_box((+3.52, 0.0, 2.70), (0.96, 2.20, 5.40))
    b.add_collider_box((0.0, 0.0, 4.90), (8.0, 2.20, 1.00))
    b.add_socket("pass_s", (0.0, -1.1, 0.0), (0.0, -1.0, 0.0), "door_portal")
    b.add_socket("pass_n", (0.0, +1.1, 0.0), (0.0, +1.0, 0.0), "door_portal")


# ===========================================================================
# CATEGORY 2: Mid-Tier Civic Plaza, Transit & Skyport (7 parts — Wealth 0.65)
# ===========================================================================

def _build_plaza_deck_8m(b: McBuilder) -> None:
    """Tiered 8m architectural stone & titanium plaza tile w/ linear LED edge strips & -4.0m burial skirt."""
    # Deep -4.0m concrete retaining burial foundation skirt
    b.add_box((0.0, 0.0, -2.18), (7.92, 7.92, 3.64), mat="mc_concrete", bucket="chunky")
    # Perimeter structural buttress ribs along skirt sides
    for side in (-3.96, +3.96):
        for off in (-2.6, 0.0, +2.6):
            b.add_box((off, side, -2.0), (0.42, 0.24, 3.60), mat="mc_titanium_dark", bucket="chunky")
            b.add_box((side, off, -2.0), (0.24, 0.42, 3.60), mat="mc_titanium_dark", bucket="chunky")
    # Upper cantilevered architectural stone/titanium plaza deck slab (Z = -0.36..0.0)
    b.add_box((0.0, 0.0, -0.18), (8.00, 8.00, 0.36), mat="mc_titanium_dark", bucket="chunky")
    # 4x4 inlaid chamfered architectural stone terrace pavers flush at Z = 0.0
    for ix in range(4):
        for iy in range(4):
            px = -2.92 + ix * 1.946
            py = -2.92 + iy * 1.946
            is_center = (ix in (1, 2) and iy in (1, 2))
            mat = "mc_titanium" if is_center else "mc_stone_plaza"
            b.add_box((px, py, -0.025), (1.86, 1.86, 0.06), mat=mat, bucket="plate")
    # Recessed perimeter titanium drainage channels + glowing linear cyan architectural edge strips
    for s in (-3.84, +3.84):
        b.add_box((0.0, s, -0.01), (7.40, 0.14, 0.04), mat="mc_titanium", bucket="frame")
        b.add_box((s, 0.0, -0.01), (0.14, 7.40, 0.04), mat="mc_titanium", bucket="frame")
        b.add_box((0.0, s * 0.96, 0.002), (6.60, 0.04, 0.02), mat="mc_emissive_cyan", bucket="raw")
        b.add_box((s * 0.96, 0.0, 0.002), (0.04, 6.60, 0.02), mat="mc_emissive_cyan", bucket="raw")
    # Subtle corner drain grates
    for sx in (-3.55, +3.55):
        for sy in (-3.55, +3.55):
            b.add_grate_panel((sx, sy, -0.005), (0.48, 0.48), thickness=0.03, bars_x=5, bars_y=3, mat="mc_grate")

    b.add_collider_box((0.0, 0.0, -2.0), (8.0, 8.0, 4.0))
    for n, p, d in (
        ("plaza_n", (0, 4, 0), (0, 1, 0)), ("plaza_s", (0, -4, 0), (0, -1, 0)),
        ("plaza_e", (4, 0, 0), (1, 0, 0)), ("plaza_w", (-4, 0, 0), (-1, 0, 0)),
    ):
        b.add_socket(n, p, d, "plaza")


def _build_skywalk_bridge_8m(b: McBuilder) -> None:
    """Sleek 8m chamfered glass-and-titanium pedestrian skybridge w/ ceiling ribs, handrails & belly guide light."""
    # Sculpted aerodynamic tapered titanium belly keel (Z = -0.68..0.0, X in [-4.0, +4.0])
    keel_prof = [(-2.05, 0.0), (+2.05, 0.0), (+1.68, -0.44), (+0.86, -0.66), (-0.86, -0.66), (-1.68, -0.44)]
    b.add_extrude_yz(keel_prof, -4.0, +4.0, mat="mc_titanium_dark", bucket="plate")
    # Exterior sculpted belly cladding panels + central glowing cyan underside guide spine
    b.add_box((0.0, 0.0, -0.68), (7.80, 0.18, 0.06), mat="mc_emissive_cyan", bucket="raw")
    # Interior walkable composite floor deck with inlaid edge accent strips
    b.add_box((0.0, 0.0, -0.02), (8.0, 3.84, 0.08), mat="mc_int_floor_deck", bucket="plate")
    for sy in (-1.62, +1.62):
        b.add_box((0.0, sy, 0.025), (7.92, 0.05, 0.018), mat="mc_emissive_warm", bucket="raw")

    # 5 Sweeping chamfered portal structural arch ribs at X = -3.85, -1.92, 0.0, +1.92, +3.85
    for rx in (-3.86, -1.93, 0.0, +1.93, +3.86):
        # Twin angled outer titanium arch legs + chamfered top header beam
        rib_prof = [
            (-2.02, -0.10), (-1.78, -0.10), (-1.78, 2.75), (-1.18, 3.42),
            (+1.18, 3.42), (+1.78, 2.75), (+1.78, -0.10), (+2.02, -0.10),
            (+2.12, 2.86), (+1.32, 3.72), (-1.32, 3.72), (-2.12, 2.86),
        ]
        b.add_extrude_yz(rib_prof, rx - 0.13, rx + 0.13, mat="mc_titanium", bucket="plate")
        # Dark anodized accent trim inset on rib
        b.add_box((rx, 0.0, 3.74), (0.30, 2.48, 0.12), mat="mc_titanium_dark", bucket="frame")

    # Longitudinal top roof spine + recessed warm indirect ceiling cove light
    b.add_box((0.0, 0.0, 3.62), (8.0, 2.40, 0.22), mat="mc_titanium_dark", bucket="plate")
    b.add_box((0.0, 0.0, 3.46), (7.60, 1.48, 0.08), mat="mc_int_wall_panel", bucket="plate")
    for sy in (-0.82, +0.82):
        b.add_box((0.0, sy, 3.47), (7.60, 0.08, 0.04), mat="mc_emissive_warm", bucket="raw")

    # Panoramic architectural glass side walls + horizontal mullions + interior handrails
    for sy in (-1.0, 1.0):
        # Low solid titanium curb knee-wall
        b.add_box((0.0, sy * 1.92, 0.28), (8.0, 0.16, 0.56), mat="mc_titanium", bucket="plate")
        # Glass side pane + angled upper skylight glass
        b.add_box((0.0, sy * 1.90, 1.66), (7.72, 0.036, 2.22), mat="mc_glass_arch", bucket="raw")
        b.add_box((0.0, sy * 1.54, 3.16), (7.72, 0.036, 0.92), mat="mc_glass_arch", bucket="raw", rot=(sy * 0.72, 0.0, 0.0))
        # Mid-height exterior mullion bar
        b.add_box((0.0, sy * 1.96, 1.56), (7.86, 0.07, 0.07), mat="mc_titanium_dark", bucket="frame")
        # Interior brushed-titanium tubular handrail + stanchion brackets
        b.add_cyl((-3.92, sy * 1.72, 1.02), (3.92, sy * 1.72, 1.02), 0.026, 0.026, mat="mc_titanium", bucket="frame", segs=10)
        for bx in (-3.0, -1.0, +1.0, +3.0):
            b.add_cyl((bx, sy * 1.88, 1.02), (bx, sy * 1.72, 1.02), 0.016, 0.016, mat="mc_titanium_dark", bucket="fine", segs=8)

    b.add_collider_box((0.0, 0.0, -0.34), (8.0, 4.0, 0.68))
    b.add_collider_box((0.0, -1.94, 1.80), (8.0, 0.18, 3.60))
    b.add_collider_box((0.0, +1.94, 1.80), (8.0, 0.18, 3.60))
    b.add_socket("bridge_w", (-4.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "alley_span")
    b.add_socket("bridge_e", (+4.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "alley_span")


def _build_maglev_viaduct_8m(b: McBuilder) -> None:
    """Elevated 8m high-speed maglev transit viaduct on sculpted Y-flared pylon w/ EM guide rails & blue strips."""
    # Deep -4.0m concrete pier foundation footing
    b.add_prism(_oct_pts(1.32, 0.42), -4.0, 0.0, mat="mc_concrete", bucket="chunky")
    # Sculpted tapered Y-flared concrete & titanium viaduct pylon rising Z = 0.0..4.85
    b.add_tapered_prism(
        [(-1.05, -0.95), (+1.05, -0.95), (+1.05, +0.95), (-1.05, +0.95)],
        [(-0.76, -0.68), (+0.76, -0.68), (+0.76, +0.68), (-0.76, +0.68)],
        0.0, 3.40, mat="mc_concrete", bucket="chunky",
    )
    b.add_tapered_prism(
        [(-0.76, -0.68), (+0.76, -0.68), (+0.76, +0.68), (-0.76, +0.68)],
        [(-1.10, -2.05), (+1.10, -2.05), (+1.10, +2.05), (-1.10, +2.05)],
        3.40, 4.88, mat="mc_concrete", bucket="chunky",
    )
    # Brushed-titanium pylon spine ribs & recessed vertical cyan status light
    for sx in (-1.0, 1.0):
        b.add_box((sx * 0.88, 0.0, 2.20), (0.18, 0.72, 4.20), mat="mc_titanium", bucket="plate")
    for sy in (-1.0, 1.0):
        b.add_box((0.0, sy * 0.86, 1.85), (0.14, 0.08, 2.80), mat="mc_emissive_cyan", bucket="raw")

    # Aerodynamic trapezoidal guideway box-girder deck (X in [-4.0, +4.0], Z in [4.78, 5.72])
    deck_prof = [(-1.55, 4.78), (+1.55, 4.78), (+2.24, 5.42), (+2.24, 5.72), (-2.24, 5.72), (-2.24, 5.42)]
    b.add_extrude_yz(deck_prof, -4.0, +4.0, mat="mc_concrete", bucket="chunky")
    # Sleek titanium outer fascia skirts + glowing electric-cyan active-track status strips
    for sy in (-1.0, 1.0):
        b.add_box((0.0, sy * 2.26, 5.62), (8.0, 0.14, 0.42), mat="mc_titanium", bucket="plate")
        b.add_box((0.0, sy * 2.34, 5.56), (7.92, 0.04, 0.08), mat="mc_emissive_cyan", bucket="raw")
        # Low angled acoustic glass barrier along viaduct edges
        b.add_box((0.0, sy * 2.14, 6.18), (7.76, 0.04, 0.76), mat="mc_glass_arch", bucket="raw", rot=(sy * -0.14, 0.0, 0.0))
        for px in (-3.6, -1.8, 0.0, +1.8, +3.6):
            b.add_box((px, sy * 2.14, 6.14), (0.09, 0.10, 0.84), mat="mc_titanium_dark", bucket="frame", rot=(sy * -0.14, 0.0, 0.0))

    # Twin electromagnetic levitation guide rails + central linear-induction stator coil pads!
    for sy in (-0.98, +0.98):
        b.add_box((0.0, sy, 5.86), (8.0, 0.34, 0.28), mat="mc_titanium_dark", bucket="plate")
        b.add_box((0.0, sy, 6.02), (8.0, 0.22, 0.06), mat="mc_titanium", bucket="frame")
        b.add_box((0.0, sy * 0.78, 5.92), (7.92, 0.04, 0.06), mat="mc_emissive_cyan", bucket="raw")
    # 12 sequential linear-induction propulsion coils along track centerline
    for i in range(12):
        cx = -3.66 + i * (7.32 / 11.0)
        b.add_box((cx, 0.0, 5.77), (0.44, 0.78, 0.09), mat="mc_painted_accent", bucket="frame")
        b.add_box((cx, 0.0, 5.825), (0.36, 0.12, 0.025), mat="mc_emissive_cyan", bucket="raw")

    # Side grated maintenance catwalk + structural rib brackets under deck
    for x in (-3.2, -1.6, +1.6, +3.2):
        b.add_box((x, 0.0, 4.92), (0.24, 3.80, 0.32), mat="mc_titanium_dark", bucket="plate")

    b.add_collider_box((0.0, 0.0, 2.40), (2.2, 2.2, 4.8))
    b.add_collider_box((0.0, 0.0, 5.35), (8.0, 4.5, 1.1))
    b.add_socket("track_w", (-4.0, 0.0, 5.72), (-1.0, 0.0, 0.0), "alley_span")
    b.add_socket("track_e", (+4.0, 0.0, 5.72), (+1.0, 0.0, 0.0), "alley_span")


def _build_civic_stair_wide_8m(b: McBuilder) -> None:
    """Monumental 8m bevelled stone-and-glass tiered plaza staircase rising 3.6m w/ lit risers & balustrades."""
    # Deep -4.0m concrete retaining skirt beneath stair footprint
    b.add_box((0.0, 0.0, -2.0), (8.0, 4.0, 4.0), mat="mc_concrete", bucket="chunky")
    # Sloped solid concrete under-carriage ramp supporting the 18 monumental steps
    ramp_pts = [(-2.0, 0.0), (+2.0, 0.0), (+2.0, 3.60), (-2.0, 0.20)]
    b.add_extrude_yz(ramp_pts, -3.96, +3.96, mat="mc_concrete", bucket="chunky")

    # 18 bevelled architectural stone steps with recessed warm LED nosing strips every 3rd step
    n_steps = 18
    dy = 4.0 / n_steps
    dz = GRID_H / n_steps
    for i in range(n_steps):
        y0 = -2.0 + i * dy
        z1 = (i + 1) * dz
        b.add_box((0.0, y0 + dy * 0.52, z1 - dz * 0.48), (7.56, dy + 0.04, dz * 0.96), mat="mc_stone_plaza", bucket="plate")
        # Brushed titanium anti-slip nosing strip
        b.add_box((0.0, y0 + 0.02, z1 - 0.015), (7.52, 0.055, 0.025), mat="mc_titanium", bucket="fine")
        if i % 3 == 1:
            b.add_box((0.0, y0 + 0.005, z1 - 0.055), (7.30, 0.025, 0.028), mat="mc_emissive_warm", bucket="raw")

    # Central sculptural stepped divider spine & twin outer cheek stringers + glass balustrades!
    for sx in (-3.84, 0.0, +3.84):
        w_wall = 0.34 if sx != 0.0 else 0.42
        stringer_pts = [(-2.0, 0.0), (+2.0, 0.0), (+2.0, 3.92), (-2.0, 0.34)]
        b.add_extrude_yz(stringer_pts, sx - w_wall * 0.5, sx + w_wall * 0.5, mat="mc_titanium", bucket="plate")
        # Sloped architectural glass balustrade panel + brushed-titanium top handrail
        pitch = math.atan2(GRID_H, 4.0)
        diag_len = math.hypot(4.0, GRID_H)
        b.add_box((sx, 0.0, 2.38), (0.04, diag_len - 0.16, 0.92), mat="mc_glass_arch", bucket="raw", rot=(pitch, 0.0, 0.0))
        b.add_cyl((sx, -1.96, 1.06), (sx, +1.96, 4.66), 0.036, 0.036, mat="mc_titanium", bucket="frame", segs=12)
        b.add_cyl((sx, -1.96, 0.88), (sx, +1.96, 4.48), 0.018, 0.018, mat="mc_emissive_cyan", bucket="raw", segs=8)
        for k in range(5):
            t = k / 4.0
            py = -1.92 + t * 3.84
            pz = 0.28 + t * GRID_H
            b.add_box((sx, py, pz + 0.42), (0.09, 0.09, 0.84), mat="mc_titanium_dark", bucket="frame")

    b.add_collider_box((0.0, 0.0, 1.60), (8.0, 4.0, 3.20))
    b.add_socket("stair_bottom", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "stair_bottom")
    b.add_socket("stair_top", (0.0, +2.0, GRID_H), (0.0, +1.0, 0.0), "stair_top")


def _build_skyport_pad_12m(b: McBuilder) -> None:
    """Cantilevered 12m high-tech civic starport landing deck using make_scifi_pad_material() (PAD 01, ZERO 'H'!)."""
    # Deep cantilevered structural belly pylon & radial support trusses down to Z = -4.0
    b.add_prism(_oct_pts(2.80, 0.85), -4.0, -0.75, mat="mc_concrete", bucket="chunky")
    b.add_tapered_prism(_oct_pts(2.90, 0.88), _oct_pts(5.85, 1.75), -1.65, -0.45, mat="mc_titanium_dark", bucket="chunky")
    # 8 Heavy cantilevered radial diagonal steel struts bracing the pad rim
    for k in range(8):
        a = math.radians(22.5 + k * 45.0)
        ca, sa = math.cos(a), math.sin(a)
        b.add_cyl((ca * 2.40, sa * 2.40, -3.40), (ca * 5.65, sa * 5.65, -0.42), 0.24, 0.18, mat="mc_titanium_dark", bucket="plate", segs=10)
        b.add_box((ca * 5.75, sa * 5.75, -0.26), (0.68, 0.68, 0.48), mat="mc_titanium", bucket="plate", rot=(0, 0, a))

    # Main 12m x 12m octagonal-bevelled landing tarmac deck (`mc_pad_surface` -> exact [0..1] UVs via pad_uv_span=12.0!)
    b.add_prism(_oct_pts(5.96, 1.68), -0.46, 0.0, mat="mc_pad_surface", bucket="raw")
    # Raised chamfered brushed-titanium octagonal outer landing curb ring
    b.add_oct_ring(0.0, 0.0, 6.26, 5.78, -0.48, 0.16, mat="mc_titanium", bucket="chunky", segs=8, phase_deg=22.5)
    # Recessed inner cyan perimeter landing-zone guidance ring
    b.add_oct_ring(0.0, 0.0, 5.72, 5.58, -0.01, 0.022, mat="mc_emissive_cyan", bucket="raw", segs=8, phase_deg=22.5)

    # Central recessed thruster exhaust blast grate ring
    b.add_oct_ring(0.0, 0.0, 1.62, 1.44, -0.02, 0.035, mat="mc_titanium_dark", bucket="frame", segs=8, phase_deg=22.5)
    b.add_grate_panel((0.0, 0.0, 0.012), (2.40, 2.40), thickness=0.03, bars_x=10, bars_y=10, mat="mc_grate")

    # Crisp 3D flush "PAD 01" stencil near South approach edge (STRICTLY ZERO helicopter 'H'!)
    b.add_stencil_text("PAD 01", (-1.55, -3.55), z_top=0.002, pixel_m=0.092, mat="mc_hazard_amber")

    # 4 Corner Elevated Landing Guidance Beacon Pylons + Approach Strobes
    for idx, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        bx, by = sx * 4.95, sy * 4.95
        b.add_box((bx, by, 0.28), (0.62, 0.62, 0.56), mat="mc_titanium_dark", bucket="plate")
        b.add_cyl((bx, by, 0.56), (bx, by, 1.62), 0.12, 0.08, mat="mc_titanium", bucket="frame", segs=12)
        b.add_cyl((bx, by, 1.46), (bx, by, 1.72), 0.13, 0.13, mat=("mc_emissive_cyan" if idx < 2 else "mc_emissive_amber"), bucket="raw", segs=12)
        b.add_cyl((bx, by, 1.72), (bx, by, 1.80), 0.14, 0.06, mat="mc_titanium_dark", bucket="plate", segs=12)

    # Angled folding blast-deflector safety rails along North, East & West edges (leaving South open for boarding!)
    for bx, by, yaw in ((0.0, 5.95, 0.0), (-5.95, 0.0, math.pi * 0.5), (+5.95, 0.0, -math.pi * 0.5)):
        for off in (-2.4, -0.8, +0.8, +2.4):
            rm = Matrix.Rotation(yaw, 3, "Z")
            pos = Vector((bx, by, 0.52)) + rm @ Vector((off, 0.0, 0.0))
            b.add_box(tuple(pos), (1.36, 0.08, 0.72), mat="mc_titanium_dark", bucket="plate", rot=(0.28, 0.0, yaw))
            pos_h = Vector((bx, by, 0.84)) + rm @ Vector((off, -0.10, 0.0))
            b.add_box(tuple(pos_h), (1.30, 0.04, 0.08), mat="mc_hazard_amber", bucket="fine", rot=(0.28, 0.0, yaw))

    # Side aerospace fuel & data umbilical service pedestal on West edge
    b.add_box((-5.20, -1.80, 0.68), (0.64, 0.96, 1.36), mat="mc_painted_accent", bucket="plate")
    b.add_box((-4.86, -1.80, 0.98), (0.04, 0.42, 0.24), mat="mc_emissive_green", bucket="raw")
    b.add_sagging_cables((-5.00, -1.42, 0.92), (-4.72, -2.18, 0.65), sag=0.22, strands=2, radius=0.024)

    b.add_collider_box((0.0, 0.0, -0.25), (12.4, 12.4, 0.50))
    b.add_socket("pad_s", (0.0, -6.0, 0.0), (0.0, -1.0, 0.0), "pad_edge")
    b.add_socket("pad_n", (0.0, +6.0, 0.0), (0.0, +1.0, 0.0), "pad_edge")
    b.add_socket("pad_e", (+6.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "pad_edge")
    b.add_socket("pad_w", (-6.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "pad_edge")


def _build_lobby_portal_8m(b: McBuilder) -> None:
    """Dramatic double-height 7.2m chamfered titanium & glass starport/tower entrance archway (4.4m x 3.4m open!)."""
    # Sweeping double-height outer titanium & concrete portal frame (X in [-4.0, +4.0], Z in [0.0, 7.2])
    for sx in (-1.0, 1.0):
        # Outer monumental chamfered pylon pier
        b.add_box((sx * 3.42, 0.0, 3.60), (1.16, 1.18, 7.20), mat="mc_titanium", bucket="chunky")
        b.add_box((sx * 2.86, -0.44, 3.60), (0.28, 0.58, 7.20), mat="mc_titanium_dark", bucket="plate")
        # Vertical architectural light groove along portal jambs
        b.add_box((sx * 2.74, -0.62, 3.60), (0.06, 0.06, 6.80), mat="mc_emissive_cyan", bucket="raw")
        # Open sliding glass entrance doors tucked cleanly into side pockets (clear 4.40m x 3.40m passage!)
        b.add_box((sx * 2.42, 0.0, 1.72), (0.58, 0.08, 3.36), mat="mc_glass_arch", bucket="raw")
        b.add_box((sx * 2.42, 0.0, 3.38), (0.64, 0.14, 0.10), mat="mc_titanium_dark", bucket="frame")
        b.add_box((sx * 2.42, 0.0, 0.08), (0.64, 0.14, 0.12), mat="mc_titanium_dark", bucket="frame")
        b.add_cyl((sx * 2.18, -0.09, 1.05), (sx * 2.18, -0.09, 1.75), 0.022, 0.022, mat="mc_titanium", bucket="fine", segs=10)

    # Grand mid-height structural lintel beam & deep cantilevered aerodynamic rain canopy at Z = 3.55..4.05!
    b.add_box((0.0, -0.18, 3.72), (7.80, 1.54, 0.52), mat="mc_titanium_dark", bucket="plate")
    canopy_pts = [(-0.40, 3.52), (-2.35, 3.68), (-2.42, 3.92), (-0.40, 4.06)]
    b.add_extrude_yz(canopy_pts, -3.76, +3.76, mat="mc_titanium", bucket="plate")
    # Warm recessed downlight coffers under the cantilevered canopy
    for lx in (-2.2, -0.75, +0.75, +2.2):
        b.add_box((lx, -1.45, 3.58), (0.86, 0.36, 0.04), mat="mc_emissive_warm", bucket="raw")
    # Glowing cyan canopy nose accent strip
    b.add_box((0.0, -2.42, 3.80), (7.40, 0.05, 0.07), mat="mc_emissive_cyan", bucket="raw")

    # Upper double-height crown beam (Z = 6.72..7.20) + full panoramic transom curtain glazing (Z = 3.96..6.76)!
    b.add_box((0.0, 0.0, 6.96), (8.0, 1.24, 0.48), mat="mc_titanium", bucket="chunky")
    b.add_box((0.0, 0.0, 5.36), (5.64, 0.06, 2.76), mat="mc_glass_arch", bucket="raw")
    # Sculpted vertical & horizontal transom mullions
    for mx in (-1.88, -0.62, +0.62, +1.88):
        b.add_box((mx, -0.08, 5.36), (0.12, 0.28, 2.78), mat="mc_titanium_dark", bucket="frame")
    b.add_box((0.0, -0.08, 5.36), (5.72, 0.24, 0.12), mat="mc_titanium_dark", bucket="frame")
    # Backlit civic skyport banner bar above canopy (`mc_screen_flightboard`)
    b.add_box((0.0, -2.28, 4.24), (3.88, 0.18, 0.64), mat="mc_titanium_dark", bucket="plate")
    b.add_screen_quad((0.0, -2.376, 4.24), width=3.70, height=0.52, mat="mc_screen_flightboard", facing="-Y")

    # Flush threshold mat strip
    b.add_box((0.0, 0.0, 0.015), (4.50, 1.10, 0.03), mat="mc_grate", bucket="fine")

    b.add_collider_box((-3.42, 0.0, 3.60), (1.16, 1.20, 7.20))
    b.add_collider_box((+3.42, 0.0, 3.60), (1.16, 1.20, 7.20))
    b.add_collider_box((0.0, 0.0, 5.40), (8.0, 1.20, 3.60))
    b.add_socket("portal_ext", (0.0, -0.6, 0.0), (0.0, -1.0, 0.0), "door_portal")
    b.add_socket("portal_int", (0.0, +0.6, 0.0), (0.0, +1.0, 0.0), "door_portal")


def _build_holo_totem_pylon(b: McBuilder) -> None:
    """Sleek architectural transit waypoint monolith w/ vertical glowing patterned display blades & base bench."""
    # Sculpted curved stone/concrete base plinth + integrated bench seating (matte fabric pad!)
    b.add_prism(_oct_pts(1.06, 0.34), 0.0, 0.42, mat="mc_stone_plaza", bucket="chunky")
    b.add_box((0.0, -0.74, 0.48), (1.36, 0.48, 0.10), mat="mc_fabric_seat", bucket="sculpt")
    b.add_box((0.0, +0.74, 0.48), (1.36, 0.48, 0.10), mat="mc_fabric_seat", bucket="sculpt")
    b.add_oct_ring(0.0, 0.0, 1.08, 1.02, 0.03, 0.07, mat="mc_emissive_cyan", bucket="raw", segs=8)

    # Tapered aerodynamic brushed-titanium & dark-slate stele monolith rising Z = 0.42..4.55
    b.add_tapered_prism(
        [(-0.52, -0.34), (+0.52, -0.34), (+0.62, 0.0), (+0.52, +0.34), (-0.52, +0.34), (-0.62, 0.0)],
        [(-0.34, -0.22), (+0.34, -0.22), (+0.42, 0.0), (+0.34, +0.22), (-0.34, +0.22), (-0.42, 0.0)],
        0.42, 4.45, mat="mc_titanium_dark", bucket="plate",
    )
    # Brushed-titanium side wing fins + vertical glowing cyan spine channels
    for sx in (-1.0, 1.0):
        wing_pts = [(sx * 0.46, 0.48), (sx * 0.72, 0.92), (sx * 0.56, 4.35), (sx * 0.34, 4.58)]
        b.add_extrude_xz(wing_pts, -0.14, +0.14, mat="mc_titanium", bucket="plate")
        b.add_box((sx * 0.62, 0.0, 2.55), (0.04, 0.06, 3.25), mat="mc_emissive_cyan", bucket="raw", rot=(0.0, sx * -0.05, 0.0))

    # Dual-sided crisp vertical patterned holographic transit displays (Flightboard + Bio/Transit map — NOT repeating alley sign!)
    for sy, face, smat in ((-1.0, "-Y", "mc_screen_security"), (+1.0, "+Y", "mc_sign_neon_cyan")):
        b.add_box((0.0, sy * 0.30, 2.38), (0.76, 0.08, 2.48), mat="mc_titanium_dark", bucket="frame")
        b.add_screen_quad((0.0, sy * 0.345, 2.86), width=0.66, height=0.88, mat=smat, facing=face)
        b.add_screen_quad((0.0, sy * 0.345, 1.88), width=0.66, height=0.88, mat="mc_screen_flightboard", facing=face)
        b.add_bolt_row((-0.34, sy * 0.34, 1.24), (+0.34, sy * 0.34, 1.24), 5, normal=(0, sy, 0), radius=0.015)

    # Sleek weather & comm sensor crown cap w/ dual telemetry arms
    b.add_oct_ring(0.0, 0.0, 0.44, 0.36, 4.38, 4.50, mat="mc_titanium", bucket="frame", segs=12)
    b.add_cyl((0.0, 0.0, 4.45), (0.0, 0.0, 4.88), 0.04, 0.025, mat="mc_titanium", bucket="fine", segs=12)
    b.add_cyl((-0.42, 0.0, 4.68), (+0.42, 0.0, 4.68), 0.018, 0.018, mat="mc_titanium_dark", bucket="fine", segs=8)
    b.add_cyl((0.0, 0.0, 4.86), (0.0, 0.0, 4.96), 0.05, 0.05, mat="mc_emissive_cyan", bucket="raw", segs=12)

    b.add_collider_box((0.0, 0.0, 2.40), (1.8, 1.8, 4.8))
    b.add_socket("ground", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")


# ===========================================================================
# CATEGORY 3: Upper-Tier High-Poly Tower Facades & Crowns (7 parts — Wealth 0.90)
# ===========================================================================

def _build_tower_curtain_bay_4m(b: McBuilder) -> None:
    """Deep-recessed multi-storey glass curtain wall w/ bevelled titanium vertical fins, slab depth & lit office backs."""
    # Structural opaque floor/ceiling slab spandrel beams (watertight back at Y = +0.42)
    b.add_box((0.0, 0.42, 1.80), (4.0, 0.14, 3.60), mat="mc_concrete", bucket="chunky")
    b.add_box((0.0, 0.02, 0.22), (4.0, 0.72, 0.44), mat="mc_titanium", bucket="plate")
    b.add_box((0.0, 0.02, 3.38), (4.0, 0.72, 0.44), mat="mc_titanium", bucket="plate")
    # Recessed horizontal shadow reveal channels on spandrel
    b.add_box((0.0, -0.34, 0.36), (3.92, 0.06, 0.06), mat="mc_titanium_dark", bucket="frame")
    b.add_box((0.0, -0.34, 3.24), (3.92, 0.06, 0.06), mat="mc_titanium_dark", bucket="frame")

    # Deep protruding chamfered vertical brushed-titanium blade fins (X = -1.92, 0.0, +1.92)
    for fx, w_fin, depth_y in ((-1.90, 0.20, -0.58), (0.0, 0.16, -0.46), (+1.90, 0.20, -0.58)):
        fin_pts = [(+0.28, 0.0), (depth_y, 0.08), (depth_y, 3.52), (+0.28, 3.60)]
        b.add_extrude_yz(fin_pts, fx - w_fin * 0.5, fx + w_fin * 0.5, mat="mc_titanium", bucket="plate")
        b.add_box((fx, depth_y - 0.02, 1.80), (w_fin * 0.45, 0.04, 3.36), mat="mc_titanium_dark", bucket="fine")
    # Secondary slim intermediate mullions at X = -0.95, +0.95
    for mx in (-0.95, +0.95):
        b.add_box((mx, -0.14, 1.80), (0.075, 0.26, 2.76), mat="mc_titanium_dark", bucket="frame")
    # Horizontal transom bar
    b.add_box((0.0, -0.16, 2.48), (3.72, 0.20, 0.09), mat="mc_titanium_dark", bucket="frame")

    # Recessed architectural glass curtain panes (Y = -0.06) + structural tie brackets & bolted fin plates
    for fx in (-1.90, 0.0, +1.90):
        b.add_bolt_row((fx, -0.59, 0.42), (fx, -0.59, 3.18), 5, normal=(0, -1, 0), radius=0.016)
    for mx in (-0.95, +0.95):
        for bz in (0.65, 1.55, 2.48):
            b.add_box((mx, -0.18, bz), (0.14, 0.12, 0.08), mat="mc_titanium", bucket="fine")
    b.add_box((0.0, -0.06, 1.80), (3.76, 0.04, 2.74), mat="mc_glass_arch", bucket="raw")
    # Authentic recessed 3D inhabited office backdrop (`mc_tower_office_lit` at Y = +0.32!)
    b.add_screen_quad((0.0, 0.32, 1.80), width=3.68, height=2.70, mat="mc_tower_office_lit", facing="-Y")
    # Subtle exterior vertical cyan accent pinstripe on outer fin edge
    b.add_box((-1.90, -0.60, 1.80), (0.03, 0.02, 3.10), mat="mc_emissive_cyan", bucket="raw")

    b.add_collider_box((0.0, 0.04, 1.80), (4.0, 0.88, 3.60))
    b.add_socket("edge_w", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("edge_e", (+2.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("top_tier", (0.0, 0.0, 3.6), (0.0, 0.0, 1.0), "tier")


def _build_tower_louver_bay_4m(b: McBuilder) -> None:
    """Chamfered horizontal aerodynamic sun-louver facade module w/ recessed mechanical vents & edge accent light."""
    # Watertight recessed composite/concrete facade core
    b.add_box((0.0, 0.24, 1.80), (4.0, 0.44, 3.60), mat="mc_concrete", bucket="chunky")
    # Recessed dark glazed/shadow plenum behind the louvers
    b.add_box((0.0, 0.01, 1.80), (3.52, 0.06, 3.04), mat="mc_titanium_dark", bucket="plate")
    b.add_screen_quad((0.0, -0.025, 1.80), width=3.40, height=2.92, mat="mc_tower_office_lit", facing="-Y")

    # Side sculpted aerodynamic cheek fins framing the louver bay
    for sx in (-1.0, 1.0):
        cheek_pts = [(+0.20, 0.0), (-0.56, 0.14), (-0.56, 3.46), (+0.20, 3.60)]
        b.add_extrude_yz(cheek_pts, sx * 1.86 - 0.14, sx * 1.86 + 0.14, mat="mc_titanium", bucket="plate")
        # Vertical stainless louver tie-rods
        b.add_cyl((sx * 1.15, -0.34, 0.22), (sx * 1.15, -0.34, 3.38), 0.022, 0.022, mat="mc_titanium_dark", bucket="fine", segs=8)

    # Top & bottom chamfered overhang spandrels
    b.add_box((0.0, -0.18, 0.18), (4.0, 0.52, 0.36), mat="mc_painted_accent", bucket="plate")
    b.add_box((0.0, -0.18, 3.42), (4.0, 0.52, 0.36), mat="mc_painted_accent", bucket="plate")

    # 9 sculpted airfoil-angled horizontal sun-louver blades projecting toward -Y!
    for i in range(9):
        lz = 0.50 + i * 0.325
        b.add_box((0.0, -0.28, lz), (3.58, 0.36, 0.048), mat="mc_titanium", bucket="plate", rot=(0.24, 0.0, 0.0))
        b.add_box((0.0, -0.45, lz - 0.04), (3.56, 0.03, 0.03), mat="mc_titanium_dark", bucket="fine")

    # Warm architectural indirect accent strip tucked beneath upper spandrel lip
    b.add_box((0.0, -0.38, 3.22), (3.44, 0.04, 0.04), mat="mc_emissive_warm", bucket="raw")

    b.add_collider_box((0.0, 0.0, 1.80), (4.0, 0.90, 3.60))
    b.add_socket("edge_w", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("edge_e", (+2.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("top_tier", (0.0, 0.0, 3.6), (0.0, 0.0, 1.0), "tier")


def _build_tower_corner_fin_4m(b: McBuilder) -> None:
    """Sculpted curved/chamfered structural corner fin pier w/ weighted normals, vertical accent light & bolted seams."""
    # Fits cleanly at tower corners joining a -Y facade (+X edge) and -X facade (+Y edge)!
    # Curved aerodynamic outer corner nose pointing toward (-X, -Y) diagonal
    pts = [
        (+0.48, +0.48), (-0.42, +0.48), (-0.72, +0.18), (-0.86, -0.22),
        (-0.82, -0.58), (-0.58, -0.82), (-0.22, -0.86), (+0.18, -0.72), (+0.48, -0.42),
    ]
    b.add_prism(pts, 0.0, 3.60, mat="mc_titanium", bucket="plate")
    # Inner concrete structural core backing
    b.add_box((0.24, 0.24, 1.80), (0.72, 0.72, 3.60), mat="mc_concrete", bucket="chunky")

    # Deep protruding diagonal aerodynamic spine fin blade projecting toward (-1, -1)
    fin_pts = [
        (-0.56, -0.56), (-1.18, -1.04), (-1.04, -1.18), (-0.56, -0.56),
    ]
    # Build clean 4-vertex blade fin prism
    b.add_prism(
        [(-0.48, -0.68), (-1.18, -1.08), (-1.08, -1.18), (-0.68, -0.48)],
        0.04, 3.56, mat="mc_titanium_dark", bucket="plate",
    )
    # Recessed glowing cyan/warm vertical architectural light channel running down the corner fin nose!
    b.add_prism(
        [(-1.08, -1.14), (-1.20, -1.16), (-1.16, -1.20), (-1.14, -1.08)],
        0.08, 3.52, mat="mc_emissive_cyan", bucket="raw",
    )

    # Horizontal bolted cladding seam bands at Z = 0.24, 1.80, 3.36
    for zb in (0.24, 1.80, 3.36):
        b.add_prism(
            [(x * 1.04, y * 1.04) for x, y in pts],
            zb - 0.055, zb + 0.055, mat="mc_titanium_dark", bucket="frame",
        )
    # Fastener bolt columns on curved faces
    for a_deg in (200, 250):
        a = math.radians(a_deg)
        px, py = math.cos(a) * 0.84, math.sin(a) * 0.84
        b.add_bolt_row((px, py, 0.45), (px, py, 3.15), 6, normal=(math.cos(a), math.sin(a), 0.0), radius=0.018)

    b.add_collider_box((-0.15, -0.15, 1.80), (1.7, 1.7, 3.60))
    b.add_socket("top_tier", (0.0, 0.0, 3.6), (0.0, 0.0, 1.0), "tier")


def _build_tower_balcony_bay_4m(b: McBuilder) -> None:
    """Recessed high-rise sky-terrace module w/ glass parapet, cantilevered canopy, planter & warm interior spill."""
    # Deep watertight rear room wall (Y = +0.72) + side cheek wing walls (X = +/-1.86)
    b.add_box((0.0, 0.78, 1.80), (4.0, 0.24, 3.60), mat="mc_concrete", bucket="chunky")
    for sx in (-1.0, 1.0):
        b.add_box((sx * 1.86, 0.06, 1.80), (0.28, 1.62, 3.60), mat="mc_titanium", bucket="plate")
    # Recessed warm interior room sliding glass terrace doors + warm glowing interior backdrop
    b.add_screen_quad((0.0, 0.64, 1.62), width=3.26, height=2.56, mat="mc_tower_office_lit", facing="-Y")
    b.add_box((0.0, 0.56, 1.62), (3.44, 0.04, 2.66), mat="mc_glass_arch", bucket="raw")
    for mx in (-1.12, 0.0, +1.12):
        b.add_box((mx, 0.54, 1.62), (0.08, 0.14, 2.68), mat="mc_titanium_dark", bucket="frame")

    # Cantilevered chamfered titanium terrace floor slab projecting to Y = -0.92
    slab_pts = [(+0.88, 0.0), (-0.92, 0.04), (-0.98, 0.26), (+0.88, 0.30)]
    b.add_extrude_yz(slab_pts, -2.0, +2.0, mat="mc_titanium", bucket="plate")
    # Warm timber deck inlay slats on walkable balcony floor
    for iy in range(6):
        by = -0.72 + iy * 0.22
        b.add_box((0.0, by, 0.315), (3.44, 0.18, 0.03), mat="mc_wood_trim", bucket="frame")

    # Sleek frameless tinted-glass balcony parapet + brushed-titanium cap handrail
    b.add_box((0.0, -0.88, 0.86), (3.58, 0.04, 1.06), mat="mc_glass_arch", bucket="raw")
    b.add_box((0.0, -0.88, 1.40), (3.66, 0.08, 0.06), mat="mc_titanium", bucket="frame")
    for px in (-1.68, -0.56, +0.56, +1.68):
        b.add_box((px, -0.88, 0.44), (0.07, 0.09, 0.30), mat="mc_titanium_dark", bucket="fine")

    # Cantilevered overhead shade canopy with slatted sun louvers & warm soffit strip light
    b.add_box((0.0, -0.04, 3.44), (4.0, 1.84, 0.32), mat="mc_titanium", bucket="plate")
    for ly in (-0.82, -0.56, -0.30, -0.04):
        b.add_box((0.0, ly, 3.28), (3.46, 0.09, 0.07), mat="mc_titanium_dark", bucket="frame")
    b.add_box((0.0, 0.38, 3.26), (3.10, 0.08, 0.04), mat="mc_emissive_warm", bucket="raw")

    # Corner architectural planter trough with lush alpine/desert terrace foliage!
    b.add_box((1.24, -0.44, 0.56), (0.88, 0.62, 0.48), mat="mc_stone_plaza", bucket="plate")
    b.add_sculpted_planter_foliage((1.24, -0.44, 0.78), radius=0.38, height=0.72, fronds=12)

    b.add_collider_box((0.0, 0.0, 1.80), (4.0, 1.8, 3.60))
    b.add_socket("edge_w", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("edge_e", (+2.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("top_tier", (0.0, 0.0, 3.6), (0.0, 0.0, 1.0), "tier")


def _build_tower_mech_belt_4m(b: McBuilder) -> None:
    """Heavy dark-metal mechanical/HVAC transfer floor band w/ deep turbine louvers, pipes & maintenance catwalk."""
    # Deep recessed dark-metal structural core
    b.add_box((0.0, 0.32, 1.80), (4.0, 0.42, 3.60), mat="mc_titanium_dark", bucket="chunky")
    # Heavy top & bottom transfer-floor steel box girders
    b.add_box((0.0, -0.14, 0.24), (4.0, 0.74, 0.48), mat="mc_titanium_dark", bucket="chunky")
    b.add_box((0.0, -0.14, 3.36), (4.0, 0.74, 0.48), mat="mc_titanium_dark", bucket="chunky")
    # Vertical structural stanchion piers
    for sx in (-1.88, 0.0, +1.88):
        b.add_box((sx, -0.22, 1.80), (0.24, 0.56, 2.76), mat="mc_titanium_dark", bucket="plate")

    # Twin deep banks of heavy angled HVAC storm louvers
    for lx in (-0.94, +0.94):
        b.add_louver_bank((lx, 0.02, 2.02), width=1.56, height=1.96, depth=0.22, blades=10, mat_blade="mc_titanium_dark", mat_frame="mc_titanium")

    # Exposed horizontal pressurized coolant manifold pipes & vertical condenser tanks
    b.add_pipe_flanged((-1.92, -0.34, 2.98), (1.92, -0.34, 2.98), radius=0.09, mat="mc_corrugated", flange_mat="mc_titanium", flanges=5)
    b.add_pipe_flanged((-1.92, -0.30, 0.86), (1.92, -0.30, 0.86), radius=0.07, mat="mc_titanium", flange_mat="mc_titanium_dark", flanges=5)
    for cx in (-1.38, +1.38):
        b.add_cyl((cx, -0.24, 0.62), (cx, -0.24, 1.66), 0.18, 0.18, mat="mc_painted_accent", bucket="plate", segs=14)

    # Cantilevered grated steel maintenance catwalk + safety handrail along lower transfer band
    b.add_grate_panel((0.0, -0.68, 0.44), (3.92, 0.64), thickness=0.04, bars_x=14, bars_y=3, mat="mc_grate")
    b.add_cyl((-1.96, -0.98, 1.38), (1.96, -0.98, 1.38), 0.024, 0.024, mat="mc_hazard_amber", bucket="frame", segs=8)
    b.add_cyl((-1.96, -0.98, 0.92), (1.96, -0.98, 0.92), 0.018, 0.018, mat="mc_titanium_dark", bucket="frame", segs=8)
    for px in (-1.86, -0.62, +0.62, +1.86):
        b.add_cyl((px, -0.98, 0.44), (px, -0.98, 1.40), 0.024, 0.024, mat="mc_titanium_dark", bucket="frame", segs=8)

    # Amber service indicator lamps
    for ax in (-1.88, +1.88):
        b.add_box((ax, -0.52, 3.22), (0.14, 0.06, 0.10), mat="mc_emissive_amber", bucket="raw")

    b.add_collider_box((0.0, -0.15, 1.80), (4.0, 1.25, 3.60))
    b.add_socket("edge_w", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("edge_e", (+2.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("top_tier", (0.0, 0.0, 3.6), (0.0, 0.0, 1.0), "tier")


def _build_tower_crown_fin_8m(b: McBuilder) -> None:
    """Swept 8m sculpted aerodynamic titanium spire crown fin (9.6m tall) w/ beacon spine & angled skylight glazing."""
    # Rooftop mechanical/structural crown base plinth (8.0m x 4.4m x 1.2m)
    b.add_box((0.0, 0.0, 0.60), (8.0, 4.40, 1.20), mat="mc_titanium_dark", bucket="chunky")
    b.add_box((0.0, 0.25, 1.95), (5.80, 3.20, 1.80), mat="mc_concrete", bucket="chunky")

    # Twin dramatic sweeping aerodynamic upward-tapering titanium wing fins (Z = 0.0..9.60!)
    for sx in (-1.0, 1.0):
        fin_pts = [
            (sx * 3.92, 0.00), (sx * 2.58, 0.00), (sx * 1.42, 6.20),
            (sx * 0.84, 9.60), (sx * 1.68, 9.10), (sx * 3.12, 5.40),
        ]
        b.add_extrude_xz(fin_pts, -2.10, +2.10, mat="mc_titanium", bucket="plate")
        # Inner dark-anodized structural reveal rib
        rib_pts = [
            (sx * 2.66, 0.80), (sx * 2.34, 0.80), (sx * 1.18, 6.40),
            (sx * 0.72, 9.35), (sx * 0.96, 9.45), (sx * 1.56, 6.25),
        ]
        b.add_extrude_xz(rib_pts, -2.18, +2.18, mat="mc_titanium_dark", bucket="plate")
        # Sweeping vertical glowing cyan architectural beacon spine along outer leading edge!
        b.add_cyl((sx * 3.74, -2.14, 0.60), (sx * 1.58, -2.14, 8.95), 0.075, 0.045, mat="mc_emissive_cyan", bucket="raw", segs=10)
        b.add_cyl((sx * 3.74, +2.14, 0.60), (sx * 1.58, +2.14, 8.95), 0.075, 0.045, mat="mc_emissive_cyan", bucket="raw", segs=10)

    # Sloped central architectural penthouse skylight glazing + horizontal sky-louver ribs
    b.add_tapered_prism(
        [(-2.50, -1.78), (+2.50, -1.78), (+2.50, +1.78), (-2.50, +1.78)],
        [(-1.25, -1.15), (+1.25, -1.15), (+1.25, +1.15), (-1.25, +1.15)],
        1.10, 6.60, mat="mc_glass_arch", bucket="raw",
    )
    # Recessed lit warm sky-atrium core inside glazing
    b.add_tapered_prism(
        [(-2.22, -1.48), (+2.22, -1.48), (+2.22, +1.48), (-2.22, +1.48)],
        [(-1.05, -0.92), (+1.05, -0.92), (+1.05, +0.92), (-1.05, +0.92)],
        1.30, 6.10, mat="mc_emissive_warm", bucket="raw",
    )
    # 7 horizontal aerodynamic crown louvers spanning between the twin swept fins
    for i in range(7):
        t = i / 6.0
        lz = 2.0 + t * 5.8
        span_x = 5.10 * (1.0 - 0.56 * t)
        depth_y = 3.75 * (1.0 - 0.34 * t)
        b.add_box((0.0, 0.0, lz), (span_x, depth_y, 0.14), mat="mc_titanium_dark", bucket="plate")
    # Aviation peak beacon bar
    b.add_box((0.0, 0.0, 9.10), (2.20, 0.42, 0.38), mat="mc_titanium", bucket="plate")
    b.add_cyl((0.0, 0.0, 9.28), (0.0, 0.0, 9.72), 0.10, 0.08, mat="mc_emissive_red", bucket="raw", segs=12)

    b.add_collider_box((0.0, 0.0, 4.60), (7.8, 4.4, 9.2))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "roof_mount")
    b.add_socket("spire_mount", (0.0, 0.0, 9.30), (0.0, 0.0, 1.0), "roof_mount")


def _build_tower_spire_mast(b: McBuilder) -> None:
    """High-detail 14m communications & atmospheric sensor spire mast w/ dish pods & red/cyan aviation strobes."""
    # Octagonal armored rooftop transmitter plinth & equipment cabinets (Z = 0.0..1.80)
    b.add_prism(_oct_pts(1.32, 0.40), 0.0, 1.15, mat="mc_titanium_dark", bucket="chunky")
    b.add_tapered_prism(_oct_pts(1.18, 0.36), _oct_pts(0.62, 0.20), 1.15, 2.35, mat="mc_titanium", bucket="plate")
    for ang_deg in (0, 90, 180, 270):
        a = math.radians(ang_deg)
        b.add_box((math.cos(a) * 1.16, math.sin(a) * 1.16, 0.62), (0.56, 0.42, 0.94), mat="mc_painted_accent", bucket="plate", rot=(0, 0, a))

    # Tapered aerodynamic fluted spire shaft (Z = 2.20..14.00)
    b.add_cyl((0.0, 0.0, 2.20), (0.0, 0.0, 9.20), 0.38, 0.16, mat="mc_titanium", bucket="plate", segs=16)
    b.add_cyl((0.0, 0.0, 9.20), (0.0, 0.0, 14.00), 0.16, 0.045, mat="mc_titanium_dark", bucket="frame", segs=12)
    # 4 vertical aerodynamic stabilizer ribs + lattice bracing rings
    for ang_deg in (0, 90, 180, 270):
        a = math.radians(ang_deg)
        ca, sa = math.cos(a), math.sin(a)
        b.add_cyl((ca * 0.72, sa * 0.72, 1.25), (ca * 0.24, sa * 0.24, 8.60), 0.045, 0.028, mat="mc_titanium_dark", bucket="frame", segs=8)
    for zc, rad in ((3.6, 0.62), (5.6, 0.50), (7.6, 0.40), (9.8, 0.28), (11.8, 0.20)):
        b.add_oct_ring(0.0, 0.0, rad, rad - 0.09, zc - 0.09, zc + 0.09, mat="mc_titanium_dark", bucket="frame", segs=8)

    # 3 Cantilevered parabolic microwave/comm dish pods staggered around the spire
    for zd, ang_deg, dr in ((4.6, 30, 0.68), (6.5, 160, 0.56), (8.3, 275, 0.48)):
        a = math.radians(ang_deg)
        ca, sa = math.cos(a), math.sin(a)
        b.add_cyl((ca * 0.25, sa * 0.25, zd), (ca * 0.92, sa * 0.92, zd), 0.055, 0.045, mat="mc_titanium_dark", bucket="frame", segs=10)
        # Parabolic dish bowl & feed horn facing radially outward
        p_dish0 = (ca * 0.90, sa * 0.90, zd)
        p_dish1 = (ca * 1.12, sa * 1.12, zd)
        p_horn = (ca * 1.38, sa * 1.38, zd)
        b.add_cyl(p_dish0, p_dish1, dr * 0.25, dr, mat="mc_titanium", bucket="plate", segs=18)
        b.add_cyl(p_dish0, p_horn, 0.032, 0.018, mat="mc_titanium_dark", bucket="fine", segs=8)
        b.add_cyl(p_horn, (ca * 1.44, sa * 1.44, zd), 0.055, 0.035, mat="mc_emissive_cyan", bucket="raw", segs=10)

    # Atmospheric anemometer cross-arms + glowing red & cyan aviation strobes!
    for za in (10.6, 12.4):
        b.add_cyl((-0.95, 0.0, za), (+0.95, 0.0, za), 0.022, 0.022, mat="mc_titanium", bucket="fine", segs=8)
        b.add_cyl((0.0, -0.95, za), (0.0, +0.95, za), 0.022, 0.022, mat="mc_titanium", bucket="fine", segs=8)
    b.add_cyl((0.0, 0.0, 9.10), (0.0, 0.0, 9.48), 0.22, 0.22, mat="mc_emissive_cyan", bucket="raw", segs=14)
    b.add_cyl((0.0, 0.0, 13.72), (0.0, 0.0, 14.15), 0.11, 0.08, mat="mc_emissive_red", bucket="raw", segs=12)

    b.add_collider_box((0.0, 0.0, 7.0), (2.4, 2.4, 14.0))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "roof_mount")


# ===========================================================================
# CATEGORY 4: Epic-Guide Modular Navigable Sci-Fi Interiors (9 parts — >= 0.35m shells!)
# ===========================================================================

def _build_int_seam_rib_pillar(b: McBuilder) -> None:
    """Dedicated hard-surface chamfered structural rib pillar placed at every 4.0m joint to hide tile seams!"""
    # Centered at (0,0), Z in [0.0, 3.60], straddles adjacent 4.0m wall panels (X in [-0.24, +0.24], Y in [-0.22, +0.26])
    # Heavy bolted base kick-plinth (Z = 0.0..0.46)
    base_pts = [(-0.26, +0.24), (+0.26, +0.24), (+0.26, -0.14), (+0.16, -0.26), (-0.16, -0.26), (-0.26, -0.14)]
    b.add_prism(base_pts, 0.0, 0.46, mat="mc_titanium_dark", bucket="plate")
    b.add_bolt_row((-0.12, -0.26, 0.14), (+0.12, -0.26, 0.14), 3, normal=(0, -1, 0), radius=0.016)

    # Main chamfered structural titanium rib column (Z = 0.46..3.16)
    col_pts = [(-0.22, +0.24), (+0.22, +0.24), (+0.22, -0.10), (+0.13, -0.20), (-0.13, -0.20), (-0.22, -0.10)]
    b.add_prism(col_pts, 0.46, 3.16, mat="mc_titanium", bucket="plate")

    # Stepped angled upper corbel haunch joining cleanly into the cove ceiling ribs (Z = 3.12..3.60)
    top_pts = [(-0.25, +0.24), (+0.25, +0.24), (+0.25, -0.18), (+0.16, -0.30), (-0.16, -0.30), (-0.25, -0.18)]
    b.add_tapered_prism(col_pts, top_pts, 3.12, 3.60, mat="mc_titanium_dark", bucket="plate")

    # Recessed vertical architectural light channel down the front nose (-Y) with slim dark bezel ribs
    b.add_box((0.0, -0.205, 1.80), (0.09, 0.035, 2.52), mat="mc_titanium_dark", bucket="frame")
    b.add_box((0.0, -0.215, 1.80), (0.042, 0.02, 2.40), mat="mc_emissive_cyan", bucket="raw")
    # Horizontal precision CAD notch collars & structural bolt lines at Z = 0.85, 1.80, 2.75
    for zn in (0.85, 1.80, 2.75):
        b.add_box((0.0, -0.02, zn), (0.48, 0.48, 0.07), mat="mc_titanium_dark", bucket="frame")
        b.add_box((0.0, -0.225, zn), (0.14, 0.04, 0.05), mat="mc_painted_accent", bucket="fine")
        for sx in (-1.0, 1.0):
            b.add_bolt_row((sx * 0.22, -0.08, zn - 0.16), (sx * 0.22, -0.08, zn + 0.16), 3, normal=(sx, 0, 0), radius=0.014)

    b.add_collider_box((0.0, 0.0, 1.80), (0.50, 0.50, 3.60))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "interior_floor")
    b.add_socket("top", (0.0, 0.0, 3.6), (0.0, 0.0, 1.0), "tier")


def _build_int_corridor_wall_4m(b: McBuilder) -> None:
    """Epic-guide boolean-recessed sci-fi wall bay (>= 0.42m watertight Lumen shell!): layered armor, hatch, cable chase, floor cove & vent."""
    # Watertight solid Lumen-safe opaque backing shell (X in [-2.0, +2.0], Y in [+0.20, +0.44], Z in [0.0, 3.60])
    # Corridor-facing plane sits at Y = 0.0 so placing North at Y=+2.0 and South at Y=-2.0 yields >= 3.84m clear width!
    b.add_box((0.0, 0.32, 1.80), (4.0, 0.26, 3.60), mat="mc_titanium_dark", bucket="chunky")

    # Recessed inner bay backing plate (Y = +0.16..+0.24)
    b.add_box((0.0, 0.18, 1.80), (3.88, 0.08, 3.40), mat="mc_titanium_dark", bucket="plate")

    # Lower angled kick-plinth with recessed floor cove light channel (Z = 0.0..0.42)
    kick_pts = [(+0.24, 0.0), (-0.06, 0.0), (-0.06, 0.16), (+0.04, 0.24), (+0.04, 0.36), (-0.04, 0.42), (+0.24, 0.42)]
    b.add_extrude_yz(kick_pts, -2.0, +2.0, mat="mc_titanium_dark", bucket="plate")
    b.add_box((0.0, 0.025, 0.28), (3.62, 0.03, 0.055), mat="mc_emissive_warm", bucket="raw")

    # Upper angled cornice bulkhead with recessed HVAC intake louver vent (Z = 2.86..3.60)
    top_pts = [(+0.24, 2.86), (+0.04, 2.86), (-0.06, 3.04), (-0.06, 3.60), (+0.24, 3.60)]
    b.add_extrude_yz(top_pts, -2.0, +2.0, mat="mc_titanium", bucket="plate")
    # Recessed horizontal acoustic/HVAC louver vent slot in upper cornice
    b.add_louver_bank((0.0, 0.04, 3.22), width=2.84, height=0.28, depth=0.14, blades=4, mat_blade="mc_titanium_dark", mat_frame="mc_titanium")

    # Side stepped chamfered bay cheek jambs framing the recessed Epic-guide CAD wall bay
    for sx in (-1.0, 1.0):
        b.add_box((sx * 1.86, 0.08, 1.66), (0.28, 0.28, 2.52), mat="mc_titanium", bucket="plate")
        b.add_box((sx * 1.70, 0.11, 1.66), (0.08, 0.18, 2.40), mat="mc_painted_accent", bucket="frame")

    # Main Sculpted Multi-Tier Angled Composite Wall Armor Panels (2 recessed hero bays separated by center service spine)
    # Left & Right faceted bevelled composite wall armor cassettes (clean matte-satin off-white/ivory!)
    for sx in (-1.0, 1.0):
        bx = sx * 0.92
        # Outer chamfered octagon-cornered armor plate
        b.add_box((bx, 0.09, 2.18), (1.36, 0.14, 1.12), mat="mc_int_wall_panel", bucket="plate")
        # Inset secondary precision CAD armor sub-plate with deep reveal shadow gap
        b.add_box((bx, 0.03, 2.18), (1.16, 0.06, 0.88), mat="mc_int_wall_panel", bucket="plate")
        # Horizontal civic accent pinstripe
        b.add_box((bx, 0.002, 1.88), (1.14, 0.02, 0.065), mat="mc_painted_accent", bucket="fine")
        # Lower angled knee-panel armor plate (Z = 0.48..1.28)
        b.add_box((bx, 0.08, 0.88), (1.36, 0.12, 0.72), mat="mc_int_wall_panel", bucket="plate", rot=(-0.06, 0.0, 0.0))
        b.add_bolt_row((bx - 0.56, 0.005, 1.18), (bx + 0.56, 0.005, 1.18), 4, normal=(0, -1, 0), radius=0.014)

    # Exposed horizontal recessed cable/conduit chase running between upper & lower armor bays (Z = 1.30..1.58)!
    b.add_box((0.0, 0.14, 1.44), (3.44, 0.08, 0.28), mat="mc_titanium_dark", bucket="frame")
    for zc, r, cm in ((1.38, 0.026, "mc_titanium"), (1.46, 0.022, "mc_cable_black"), (1.52, 0.016, "mc_painted_accent")):
        b.add_pipe_flanged((-1.68, 0.09, zc), (1.68, 0.09, zc), radius=r, mat=cm, flange_mat="mc_titanium_dark", flanges=5, segs=10)
    # Protective clear/slotted chase trim brackets every 0.85m
    for bx in (-1.28, -0.42, +0.42, +1.28):
        b.add_box((bx, 0.05, 1.44), (0.09, 0.07, 0.30), mat="mc_titanium", bucket="fine")

    # Central vertical recessed maintenance access hatch & glowing status diagnostic strip (X = 0.0)
    b.add_box((0.0, 0.08, 1.80), (0.42, 0.14, 2.38), mat="mc_titanium_dark", bucket="plate")
    b.add_box((0.0, 0.02, 2.18), (0.30, 0.05, 0.92), mat="mc_titanium", bucket="plate")
    b.add_box((0.0, -0.01, 2.52), (0.18, 0.02, 0.045), mat="mc_emissive_cyan", bucket="raw")
    b.add_box((0.0, -0.01, 1.98), (0.12, 0.04, 0.14), mat="mc_titanium_dark", bucket="fine")  # Recessed pull latch

    b.add_collider_box((0.0, 0.22, 1.80), (4.0, 0.44, 3.60))
    b.add_socket("edge_w", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("edge_e", (+2.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("top_tier", (0.0, 0.0, 3.6), (0.0, 0.0, 1.0), "tier")


def _build_int_bulkhead_door_4m(b: McBuilder) -> None:
    """Sculpted chamfered octagonal sci-fi sliding bulkhead doorway (2.30m x 2.70m clear!) w/ pockets, status bezel & keypad."""
    # Watertight >= 0.44m thick bulkhead partition wall around clear octagonal doorway (X in [-1.15, +1.15], Z in [0.0, 2.70])
    frame_pts = [
        (-2.00, 0.00), (-1.15, 0.00), (-1.15, 2.30), (-0.78, 2.70),
        (+0.78, 2.70), (+1.15, 2.30), (+1.15, 0.00), (+2.00, 0.00),
        (+2.00, 3.60), (-2.00, 3.60),
    ]
    b.add_extrude_xz(frame_pts, -0.22, +0.22, mat="mc_titanium", bucket="plate")
    # Outer architectural armor cladding plates on both faces of the bulkhead wall
    for sy in (-1.0, 1.0):
        for sx in (-1.0, 1.0):
            b.add_box((sx * 1.62, sy * 0.23, 1.80), (0.68, 0.05, 3.36), mat="mc_int_wall_panel", bucket="plate")
        b.add_box((0.0, sy * 0.23, 3.18), (2.46, 0.05, 0.72), mat="mc_int_wall_panel", bucket="plate")

    # Deep chamfered dark-titanium octagonal doorway bezel sleeve lining BOTH front & back jambs!
    for sx in (-1.0, 1.0):
        b.add_box((sx * 1.18, 0.0, 1.15), (0.14, 0.52, 2.30), mat="mc_titanium_dark", bucket="plate")
        # Angled 45-deg upper corner chamfer ribs
        b.add_cyl((sx * 1.18, -0.22, 2.28), (sx * 0.76, -0.22, 2.72), 0.08, 0.08, mat="mc_titanium_dark", bucket="plate", segs=8)
        b.add_cyl((sx * 1.18, +0.22, 2.28), (sx * 0.76, +0.22, 2.72), 0.08, 0.08, mat="mc_titanium_dark", bucket="plate", segs=8)
    b.add_box((0.0, 0.0, 2.74), (1.68, 0.54, 0.16), mat="mc_titanium_dark", bucket="plate")

    # Parted OPEN double-leaf armored sliding bulkhead doors peeking visibly from recessed side pockets!
    # Clear opening between leaf edges = 2.24m (>= 2.2m!) x 2.66m (>= 2.6m!)
    for sx in (-1.0, 1.0):
        b.add_box((sx * 1.32, 0.0, 1.34), (0.40, 0.12, 2.62), mat="mc_titanium_dark", bucket="plate")
        b.add_box((sx * 1.13, 0.0, 1.34), (0.045, 0.14, 2.58), mat="mc_hazard_amber", bucket="fine")
        b.add_box((sx * 1.24, -0.07, 1.34), (0.14, 0.03, 1.85), mat="mc_painted_accent", bucket="frame")
        b.add_box((sx * 1.24, +0.07, 1.34), (0.14, 0.03, 1.85), mat="mc_painted_accent", bucket="frame")

    # Overhead status light bezel (glowing green = OPEN / CLEAR) + recessed biometric access keypads on both sides!
    for sy, face in ((-1.0, "-Y"), (+1.0, "+Y")):
        b.add_box((0.0, sy * 0.27, 2.94), (0.96, 0.08, 0.16), mat="mc_titanium_dark", bucket="frame")
        b.add_box((0.0, sy * 0.315, 2.94), (0.76, 0.02, 0.075), mat="mc_emissive_green", bucket="raw")
        # Biometric access keypad console on right jamb
        kx = 1.48 * (-sy)
        b.add_box((kx, sy * 0.28, 1.34), (0.24, 0.08, 0.38), mat="mc_titanium_dark", bucket="frame")
        b.add_screen_quad((kx, sy * 0.325, 1.38), width=0.18, height=0.22, mat="mc_screen_security", facing=face)
        b.add_box((kx, sy * 0.325, 1.21), (0.14, 0.02, 0.03), mat="mc_emissive_cyan", bucket="raw")

    # Flush recessed floor door-track threshold plate
    b.add_box((0.0, 0.0, 0.012), (2.40, 0.44, 0.024), mat="mc_grate", bucket="fine")

    b.add_collider_box((-1.58, 0.0, 1.80), (0.84, 0.48, 3.60))
    b.add_collider_box((+1.58, 0.0, 1.80), (0.84, 0.48, 3.60))
    b.add_collider_box((0.0, 0.0, 3.15), (4.0, 0.48, 0.90))
    b.add_socket("door_s", (0.0, -0.22, 0.0), (0.0, -1.0, 0.0), "door_portal")
    b.add_socket("door_n", (0.0, +0.22, 0.0), (0.0, +1.0, 0.0), "door_portal")


def _build_int_cove_ceiling_4m(b: McBuilder) -> None:
    """Deep recessed architectural light-cove ceiling module w/ acoustic ribs, cross-beams & >= 0.36m watertight shell!"""
    # Snaps at Z = 3.60 (storey height); local Z in [-0.18, +0.42] -> headroom = 3.42m (>= 3.4m!), watertight plenum cap!
    # Solid watertight upper roof plenum slab (Z = +0.16..+0.42)
    b.add_box((0.0, 0.0, 0.30), (4.0, 4.0, 0.28), mat="mc_concrete", bucket="chunky")
    # Recessed bright satin cove vault ceiling soffit (Z = +0.12)
    b.add_box((0.0, 0.0, 0.14), (3.76, 3.76, 0.06), mat="mc_int_wall_panel", bucket="plate")

    # Perimeter deep chamfered structural ceiling cross-beams (Z = -0.18..+0.16)
    for sx in (-1.84, +1.84):
        b.add_box((sx, 0.0, -0.01), (0.32, 4.0, 0.34), mat="mc_titanium_dark", bucket="plate")
    for sy in (-1.84, +1.84):
        b.add_box((0.0, sy, -0.01), (4.0, 0.32, 0.34), mat="mc_titanium_dark", bucket="plate")

    # Sculpted chamfered recessed cove valance ledges hiding indirect warm & cool architectural light strips!
    for sy in (-1.42, +1.42):
        b.add_box((0.0, sy, -0.07), (3.44, 0.44, 0.14), mat="mc_titanium", bucket="plate")
        # Indirect glowing warm cove strip shining into the vaulted recess
        b.add_box((0.0, sy * 0.85, 0.03), (3.24, 0.08, 0.045), mat="mc_emissive_warm", bucket="raw")
        # Crisp slim cyan linear edge accent along bottom lip of valance
        b.add_box((0.0, sy * 0.90, -0.145), (3.20, 0.035, 0.02), mat="mc_emissive_cyan", bucket="raw")

    # 7 Recessed chamfered acoustic ceiling baffle ribs spanning across the central light cove vault
    for i in range(7):
        rx = -1.44 + i * 0.48
        b.add_box((rx, 0.0, 0.04), (0.11, 2.28, 0.16), mat="mc_titanium", bucket="frame")
        b.add_box((rx, 0.0, -0.045), (0.06, 2.22, 0.03), mat="mc_titanium_dark", bucket="fine")
    # Overhead hidden HVAC trunk duct & twin sprinkler/sensor pods inside the recess
    b.add_box((0.0, 0.0, 0.10), (3.60, 0.54, 0.10), mat="mc_titanium_dark", bucket="frame")
    for px in (-0.96, +0.96):
        b.add_cyl((px, 0.0, -0.05), (px, 0.0, -0.12), 0.065, 0.045, mat="mc_titanium_dark", bucket="fine", segs=12)
        b.add_cyl((px, 0.0, -0.12), (px, 0.0, -0.135), 0.035, 0.035, mat="mc_emissive_warm", bucket="raw", segs=10)

    b.add_collider_box((0.0, 0.0, 0.14), (4.0, 4.0, 0.56))
    b.add_socket("ceil_center", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "tier")


def _build_int_deck_floor_4m(b: McBuilder) -> None:
    """Satin brushed composite & inlaid recessed conduit-grate walkway floor w/ crisp bevelled seams (>= 0.40m slab)."""
    # Watertight Lumen-safe structural floor slab (Z in [-0.42, -0.04])
    b.add_box((0.0, 0.0, -0.23), (4.0, 4.0, 0.38), mat="mc_concrete", bucket="chunky")
    # Center sculpted bevelled composite corridor runner tiles (Y in [-0.94, +0.94])
    for ix in (-1.0, +1.0):
        b.add_box((ix * 0.99, 0.0, -0.02), (1.92, 1.84, 0.05), mat="mc_int_floor_deck", bucket="plate")
        # Precision dark titanium seam inlay strip
        b.add_box((ix * 0.99, 0.0, 0.002), (1.82, 0.06, 0.012), mat="mc_titanium_dark", bucket="fine")
    # Outer walkway border tiles (Y = +/-1.62)
    for sy in (-1.62, +1.62):
        for ix in (-1.0, +1.0):
            b.add_box((ix * 0.99, sy, -0.02), (1.92, 0.72, 0.05), mat="mc_titanium", bucket="plate")
    # Twin recessed inlaid industrial conduit-grate walkway channels (Y = -1.10 and +1.10) with glowing sub-conduits!
    for sy in (-1.10, +1.10):
        b.add_box((0.0, sy, -0.06), (3.92, 0.34, 0.04), mat="mc_titanium_dark", bucket="raw")
        b.add_cyl((-1.96, sy, -0.042), (+1.96, sy, -0.042), 0.022, 0.022, mat="mc_emissive_cyan", bucket="raw", segs=8)
        for gx in (-1.0, +1.0):
            b.add_grate_panel((gx, sy, -0.012), (1.94, 0.34), thickness=0.026, bars_x=12, bars_y=2, mat="mc_grate")

    b.add_collider_box((0.0, 0.0, -0.21), (4.0, 4.0, 0.42))
    for n, p, d in (
        ("fl_n", (0, 2, 0), (0, 1, 0)), ("fl_s", (0, -2, 0), (0, -1, 0)),
        ("fl_e", (2, 0, 0), (1, 0, 0)), ("fl_w", (-2, 0, 0), (-1, 0, 0)),
    ):
        b.add_socket(n, p, d, "interior_floor")


def _build_int_atrium_arch_8m(b: McBuilder) -> None:
    """Sweeping double-height 7.2m vaulted starport concourse arch rib spanning 8m wide lobbies w/ linear cove lights!"""
    # Spans X in [-4.0, +4.0], Y in [-2.0, +2.0] (4.0m concourse bay pitch), Z in [0.0, 7.60] (clear vault ~6.85m!)
    # Sculpted vaulted arch cross-section extruded for Twin Primary Ribs at Y = -1.82 and +1.82
    arch_outer = [
        (-4.00, 0.00), (-3.44, 0.00), (-3.32, 3.80), (-2.68, 5.55),
        (-1.42, 6.58), (+1.42, 6.58), (+2.68, 5.55), (+3.32, 3.80),
        (+3.44, 0.00), (+4.00, 0.00),
        (+4.00, 7.56), (-4.00, 7.56),
    ]
    for ry in (-1.80, +1.80):
        b.add_extrude_xz(arch_outer, ry - 0.20, ry + 0.20, mat="mc_titanium", bucket="plate")
        # Inner stepped dark-titanium reveal flange + glowing warm linear arch cove strip!
        for sx in (-1.0, 1.0):
            b.add_box((sx * 3.42, ry, 1.90), (0.16, 0.48, 3.80), mat="mc_titanium_dark", bucket="plate")
            b.add_cyl((sx * 3.30, ry, 3.76), (sx * 2.66, ry, 5.52), 0.11, 0.11, mat="mc_titanium_dark", bucket="frame", segs=8)
            b.add_cyl((sx * 2.66, ry, 5.52), (sx * 1.40, ry, 6.56), 0.11, 0.11, mat="mc_titanium_dark", bucket="frame", segs=8)
            # Continuous warm indirect cove light tracing the underside of the vault rib!
            b.add_cyl((sx * 3.24, ry, 3.82), (sx * 2.60, ry, 5.46), 0.036, 0.036, mat="mc_emissive_warm", bucket="raw", segs=8)
            b.add_cyl((sx * 2.60, ry, 5.46), (sx * 1.38, ry, 6.48), 0.036, 0.036, mat="mc_emissive_warm", bucket="raw", segs=8)
        b.add_box((0.0, ry, 6.54), (2.82, 0.46, 0.16), mat="mc_titanium_dark", bucket="frame")

    # Vaulted ceiling deck between ribs: side acoustic timber/composite coffers + central panoramic skylight!
    for sx in (-1.0, 1.0):
        # Upper sloped vault soffit shell (watertight!)
        b.add_box((sx * 2.52, 0.0, 6.32), (2.36, 4.0, 0.36), mat="mc_int_wall_panel", bucket="plate", rot=(0.0, sx * 0.56, 0.0))
        # Warm architectural wood acoustic slats along vault haunches
        for k in range(5):
            ax = sx * (1.82 + k * 0.32)
            az = 6.56 - k * 0.21
            b.add_box((ax, 0.0, az), (0.12, 3.36, 0.08), mat="mc_wood_trim", bucket="frame", rot=(0.0, sx * 0.56, 0.0))
        # Longitudinal glowing warm cove channel bordering central skylight
        b.add_box((sx * 1.44, 0.0, 6.66), (0.10, 3.56, 0.06), mat="mc_emissive_warm", bucket="raw")
        # Slim recessed architectural cyan inlay bezel on pier (crisp, zero white clipping!)
        b.add_box((sx * 3.36, 0.0, 1.80), (0.05, 0.14, 3.16), mat="mc_titanium_dark", bucket="frame")
        b.add_box((sx * 3.33, 0.0, 1.80), (0.025, 0.045, 2.98), mat="mc_emissive_cyan", bucket="raw")
        # Structural bolted haunch collar brackets at pier-to-arch springline (Z = 3.72)
        b.add_box((sx * 3.44, -1.80, 3.72), (0.34, 0.56, 0.24), mat="mc_titanium_dark", bucket="frame")
        b.add_box((sx * 3.44, +1.80, 3.72), (0.34, 0.56, 0.24), mat="mc_titanium_dark", bucket="frame")
        b.add_bolt_row((sx * 3.25, -1.96, 3.72), (sx * 3.25, -1.64, 3.72), 3, normal=(-sx, 0, 0), radius=0.018)
        b.add_bolt_row((sx * 3.25, +1.64, 3.72), (sx * 3.25, +1.96, 3.72), 3, normal=(-sx, 0, 0), radius=0.018)

    # Central dramatic architectural skylight glass bay (lets real golden/arctic daylight pour into the Starport Atrium!)
    b.add_box((0.0, 0.0, 7.24), (2.92, 3.96, 0.06), mat="mc_glass_arch", bucket="raw")
    for ly in (-0.92, 0.0, +0.92):
        b.add_box((0.0, ly, 7.12), (2.92, 0.11, 0.22), mat="mc_titanium_dark", bucket="frame")
    for lx in (-0.72, +0.72):
        b.add_box((lx, 0.0, 7.14), (0.09, 3.96, 0.18), mat="mc_titanium_dark", bucket="frame")

    b.add_collider_box((-3.72, 0.0, 3.60), (0.56, 4.0, 7.20))
    b.add_collider_box((+3.72, 0.0, 3.60), (0.56, 4.0, 7.20))
    b.add_collider_box((0.0, 0.0, 7.20), (8.0, 4.0, 0.72))
    b.add_socket("bay_s", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "interior_floor")
    b.add_socket("bay_n", (0.0, +2.0, 0.0), (0.0, +1.0, 0.0), "interior_floor")


def _build_int_mezzanine_stair_4m(b: McBuilder) -> None:
    """Sleek brushed-titanium & glass interior stair flight + upper mezzanine balcony gallery connecting Z=0 -> Z=3.6m!"""
    # X in [-2.0, +2.0], Y in [-2.0, +2.0]: Stair occupies X in [-1.85, +0.15] climbing from Y=-2.0 (Z=0) to Y=+2.0 (Z=3.6)!
    # Adjacent cantilevered glass mezzanine observation gallery deck sits at X in [+0.15, +2.0], Y in [-2.0, +2.0], Z = 3.60!
    # Twin sculpted brushed-titanium mono-stringer spine beams supporting the floating stair treads
    pitch = math.atan2(GRID_H, 4.0)
    diag_len = math.hypot(4.0, GRID_H)
    for sx in (-1.45, -0.25):
        b.add_box((sx, 0.0, 1.66), (0.16, diag_len, 0.28), mat="mc_titanium_dark", bucket="plate", rot=(pitch, 0.0, 0.0))
    # 16 sculpted floating brushed-titanium & anti-slip composite treads with warm under-tread LED strips!
    n_steps = 16
    dy = 4.0 / n_steps
    dz = GRID_H / n_steps
    for i in range(n_steps):
        sy = -2.0 + (i + 0.5) * dy
        sz = (i + 1) * dz - 0.035
        b.add_box((-0.85, sy, sz), (1.84, dy + 0.06, 0.075), mat="mc_int_floor_deck", bucket="plate")
        b.add_box((-0.85, sy - dy * 0.45, sz - 0.042), (1.66, 0.025, 0.02), mat="mc_emissive_warm", bucket="raw")
        b.add_box((-0.85, sy - dy * 0.48, sz + 0.032), (1.80, 0.035, 0.015), mat="mc_titanium", bucket="fine")

    # Sleek architectural glass balustrades & tubular titanium handrails along both sides of the stair flight
    for sx in (-1.80, +0.10):
        b.add_box((sx, 0.0, 2.34), (0.036, diag_len - 0.10, 0.96), mat="mc_glass_arch", bucket="raw", rot=(pitch, 0.0, 0.0))
        b.add_cyl((sx, -1.96, 1.04), (sx, +1.96, 4.64), 0.030, 0.030, mat="mc_titanium", bucket="frame", segs=12)
        for k in range(5):
            t = k / 4.0
            py = -1.90 + t * 3.80
            pz = 0.20 + t * GRID_H
            b.add_box((sx, py, pz + 0.44), (0.06, 0.06, 0.88), mat="mc_titanium_dark", bucket="fine")

    # Upper Mezzanine Observation Gallery Deck (X in [+0.12, +2.00], Y in [-2.0, +2.0], Z = 3.24..3.60)
    b.add_box((1.06, 0.0, 3.42), (1.88, 4.0, 0.36), mat="mc_titanium", bucket="plate")
    b.add_box((1.06, 0.0, 3.59), (1.82, 3.92, 0.04), mat="mc_int_floor_deck", bucket="plate")
    # Warm indirect light cove recessed under mezzanine deck fascia
    b.add_box((0.14, 0.0, 3.28), (0.06, 3.84, 0.05), mat="mc_emissive_warm", bucket="raw")
    # Sculpted brushed-titanium support column under front mezzanine corner
    b.add_cyl((1.72, -1.72, 0.0), (1.72, -1.72, 3.28), 0.14, 0.14, mat="mc_titanium_dark", bucket="plate", segs=14)
    b.add_cyl((1.72, +1.72, 0.0), (1.72, +1.72, 3.28), 0.14, 0.14, mat="mc_titanium_dark", bucket="plate", segs=14)

    # Frameless Glass Mezzanine Gallery Railing along South edge (Y = -1.94) & West stair opening edge (X = +0.16)
    b.add_box((1.08, -1.94, 4.14), (1.84, 0.036, 1.04), mat="mc_glass_arch", bucket="raw")
    b.add_cyl((0.14, -1.94, 4.68), (2.00, -1.94, 4.68), 0.030, 0.030, mat="mc_titanium", bucket="frame", segs=12)
    b.add_box((0.16, 0.0, 4.14), (0.036, 3.88, 1.04), mat="mc_glass_arch", bucket="raw")
    b.add_cyl((0.16, -1.94, 4.68), (0.16, +1.94, 4.68), 0.030, 0.030, mat="mc_titanium", bucket="frame", segs=12)
    for px, py in ((0.16, -1.94), (1.08, -1.94), (1.96, -1.94), (0.16, 0.0), (0.16, 1.94)):
        b.add_box((px, py, 4.12), (0.065, 0.065, 1.06), mat="mc_titanium_dark", bucket="fine")

    b.add_collider_box((-0.85, 0.0, 1.65), (1.95, 4.0, 3.30))
    b.add_collider_box((+1.06, 0.0, 3.42), (1.88, 4.0, 0.36))
    b.add_socket("stair_bottom", (-0.85, -2.0, 0.0), (0.0, -1.0, 0.0), "stair_bottom")
    b.add_socket("stair_top", (-0.85, +2.0, GRID_H), (0.0, +1.0, 0.0), "stair_top")


def _build_int_checkin_terminal(b: McBuilder) -> None:
    """Hero curved starport check-in / security desk w/ 3 crisp patterned flight-board displays & scanner gate arch!"""
    # Left Hero Curved Check-In Reception Counter (X in [-2.35, +0.45], Y in [-0.95, +0.65], Z in [0.0, 1.12])
    # Sculpted curved 7-segment architectural white-composite & warm-wood desk arc
    n_arc = 6
    r_in, r_out = 0.95, 1.52
    cx_arc, cy_arc = -0.95, 0.65
    for i in range(n_arc):
        a0 = math.radians(205 + i * (130.0 / n_arc))
        a1 = math.radians(205 + (i + 1) * (130.0 / n_arc))
        pts_seg = [
            (cx_arc + math.cos(a0) * r_in,  cy_arc + math.sin(a0) * r_in),
            (cx_arc + math.cos(a1) * r_in,  cy_arc + math.sin(a1) * r_in),
            (cx_arc + math.cos(a1) * r_out, cy_arc + math.sin(a1) * r_out),
            (cx_arc + math.cos(a0) * r_out, cy_arc + math.sin(a0) * r_out),
        ]
        b.add_prism(pts_seg, 0.08, 1.02, mat="mc_int_wall_panel", bucket="plate")
        # Warm recessed floor toe-kick glow strip under counter!
        pts_kick = [
            (cx_arc + math.cos(a0) * (r_out - 0.14), cy_arc + math.sin(a0) * (r_out - 0.14)),
            (cx_arc + math.cos(a1) * (r_out - 0.14), cy_arc + math.sin(a1) * (r_out - 0.14)),
            (cx_arc + math.cos(a1) * (r_out - 0.04), cy_arc + math.sin(a1) * (r_out - 0.04)),
            (cx_arc + math.cos(a0) * (r_out - 0.04), cy_arc + math.sin(a0) * (r_out - 0.04)),
        ]
        b.add_prism(pts_kick, 0.02, 0.08, mat="mc_emissive_cyan", bucket="raw")
        # Sleek overhanging dark titanium & warm wood countertop cap
        pts_top = [
            (cx_arc + math.cos(a0) * (r_in - 0.06),  cy_arc + math.sin(a0) * (r_in - 0.06)),
            (cx_arc + math.cos(a1) * (r_in - 0.06),  cy_arc + math.sin(a1) * (r_in - 0.06)),
            (cx_arc + math.cos(a1) * (r_out + 0.08), cy_arc + math.sin(a1) * (r_out + 0.08)),
            (cx_arc + math.cos(a0) * (r_out + 0.08), cy_arc + math.sin(a0) * (r_out + 0.08)),
        ]
        b.add_prism(pts_top, 1.02, 1.09, mat="mc_wood_trim", bucket="plate")

    # Rear curved architectural feature monolith & 3 Crisp Patterned Flight-Board Displays (NEVER blank white!)
    b.add_box((-0.95, 0.88, 1.48), (2.96, 0.24, 2.96), mat="mc_titanium_dark", bucket="plate")
    b.add_box((-0.95, 0.74, 2.74), (2.78, 0.10, 0.07), mat="mc_emissive_cyan", bucket="raw")
    # Center wide Hero Departures Flight Board (`mc_screen_flightboard`) + 2 angled flanking terminal displays!
    b.add_box((-0.95, 0.73, 2.10), (1.76, 0.08, 0.92), mat="mc_titanium", bucket="frame")
    b.add_screen_quad((-0.95, 0.686, 2.10), width=1.66, height=0.82, mat="mc_screen_flightboard", facing="-Y")
    for sx, yaw in ((-1.0, 0.26), (+1.0, -0.26)):
        mx = -0.95 + sx * 1.18
        b.add_box((mx, 0.56, 2.02), (0.68, 0.07, 0.76), mat="mc_titanium", bucket="frame", rot=(0.0, 0.0, yaw))
        b.add_screen_quad((mx - sx * 0.015, 0.518, 2.02), width=0.60, height=0.66, mat="mc_screen_security", facing="-Y", yaw_z=yaw)

    # 2 Operator Check-In Workstations on the curved counter + upholstered operator stool (matte fabric!)
    for ox, oy, oyaw in ((-1.42, -0.42, 0.30), (-0.48, -0.42, -0.30)):
        b.add_box((ox, oy, 1.24), (0.48, 0.05, 0.30), mat="mc_titanium_dark", bucket="frame", rot=(-0.28, 0.0, oyaw))
        b.add_screen_quad((ox, oy + 0.032, 1.25), width=0.42, height=0.24, mat="mc_screen_flightboard", facing="+Y", tilt_x=-0.28, yaw_z=oyaw)
        b.add_box((ox, oy - 0.12, 1.11), (0.36, 0.18, 0.03), mat="mc_titanium_dark", bucket="fine", rot=(0.0, 0.0, oyaw))
    # Upholstered operator swivel chair behind counter
    b.add_cyl((-0.95, 0.22, 0.02), (-0.95, 0.22, 0.52), 0.24, 0.04, mat="mc_titanium_dark", bucket="frame", segs=12)
    b.add_box((-0.95, 0.22, 0.56), (0.48, 0.46, 0.10), mat="mc_fabric_seat", bucket="sculpt")
    b.add_box((-0.95, 0.42, 0.86), (0.46, 0.09, 0.52), mat="mc_fabric_seat", bucket="sculpt", rot=(-0.12, 0.0, 0.0))

    # Integrated Sleek Architectural Security Scanner Portal Arch on the Right (X in [+0.85, +2.65], 1.50m x 2.55m clear!)
    arch_x = 1.75
    b.add_box((arch_x, 0.0, 0.02), (1.96, 1.10, 0.04), mat="mc_grate", bucket="fine")
    for sx in (-1.0, 1.0):
        px = arch_x + sx * 0.86
        b.add_box((px, 0.0, 1.38), (0.24, 0.82, 2.76), mat="mc_titanium", bucket="plate")
        b.add_box((px - sx * 0.13, 0.0, 1.38), (0.04, 0.52, 2.38), mat="mc_glass_frosted", bucket="raw")
        b.add_box((px - sx * 0.12, -0.36, 1.38), (0.04, 0.04, 2.40), mat="mc_emissive_cyan", bucket="raw")
    # Angled scanner arch crown header + glowing green clearance ring
    b.add_box((arch_x, 0.0, 2.74), (2.02, 0.86, 0.24), mat="mc_titanium_dark", bucket="plate")
    b.add_box((arch_x, -0.44, 2.74), (1.32, 0.04, 0.08), mat="mc_emissive_green", bucket="raw")
    # Standing security telemetry readout podium beside scanner arch
    b.add_box((arch_x + 1.12, -0.45, 0.62), (0.34, 0.34, 1.24), mat="mc_titanium_dark", bucket="plate")
    b.add_box((arch_x + 1.12, -0.48, 1.34), (0.56, 0.07, 0.56), mat="mc_titanium", bucket="frame", rot=(0.24, 0.0, -0.25))
    b.add_screen_quad((arch_x + 1.10, -0.525, 1.35), width=0.48, height=0.48, mat="mc_screen_security", facing="-Y", tilt_x=0.24, yaw_z=-0.25)

    b.add_collider_box((-0.95, 0.0, 1.40), (3.0, 2.0, 2.8))
    b.add_collider_box((arch_x - 0.86, 0.0, 1.38), (0.26, 0.85, 2.76))
    b.add_collider_box((arch_x + 0.86, 0.0, 1.38), (0.26, 0.85, 2.76))
    b.add_socket("ground", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")


def _build_int_lounge_pod_4m(b: McBuilder) -> None:
    """Sleek modern curved civic seating pod w/ matte fabric cushions, wood/stone table, planter & warm base glow!"""
    # Sculpted octagonal brushed-titanium low plinth platform with warm indirect perimeter floor glow!
    b.add_prism(_oct_pts(1.88, 0.62), 0.04, 0.14, mat="mc_titanium", bucket="plate")
    b.add_oct_ring(0.0, 0.0, 1.84, 1.76, 0.005, 0.045, mat="mc_emissive_warm", bucket="raw", segs=8)

    # C-curved modern civic sofa segments wrapping South-West / North / East sides (100% matte fabric cushions!)
    # 7 segmented curved sofa bays around R = 1.18..1.72, leaving South entry open (-125 deg .. -55 deg open)
    angles = [math.radians(-40 + i * 37.0) for i in range(8)]
    for i in range(len(angles) - 1):
        a0, a1 = angles[i], angles[i + 1]
        am = 0.5 * (a0 + a1)
        ca, sa = math.cos(am), math.sin(am)
        # Sculpted brushed-titanium curved outer shell frame
        p_frame = [
            (math.cos(a0) * 1.12, math.sin(a0) * 1.12),
            (math.cos(a1) * 1.12, math.sin(a1) * 1.12),
            (math.cos(a1) * 1.78, math.sin(a1) * 1.78),
            (math.cos(a0) * 1.78, math.sin(a0) * 1.78),
        ]
        b.add_prism(p_frame, 0.14, 0.38, mat="mc_wood_trim", bucket="plate")
        # Outer sculpted backrest shell (Z = 0.36..0.94)
        p_back_shell = [
            (math.cos(a0) * 1.62, math.sin(a0) * 1.62),
            (math.cos(a1) * 1.62, math.sin(a1) * 1.62),
            (math.cos(a1) * 1.80, math.sin(a1) * 1.80),
            (math.cos(a0) * 1.80, math.sin(a0) * 1.80),
        ]
        b.add_prism(p_back_shell, 0.14, 0.92, mat="mc_int_wall_panel", bucket="plate")
        # Plush tailored matte woven upholstery seat cushion (`mc_fabric_seat` — ZERO steel/diamond-plate!)
        p_seat = [
            (math.cos(a0) * 1.14, math.sin(a0) * 1.14),
            (math.cos(a1) * 1.14, math.sin(a1) * 1.14),
            (math.cos(a1) * 1.62, math.sin(a1) * 1.62),
            (math.cos(a0) * 1.62, math.sin(a0) * 1.62),
        ]
        b.add_prism(p_seat, 0.38, 0.54, mat="mc_fabric_seat", bucket="sculpt")
        # Plush ergonomic backrest fabric bolster cushion
        p_back_cush = [
            (math.cos(a0) * 1.48, math.sin(a0) * 1.48),
            (math.cos(a1) * 1.48, math.sin(a1) * 1.48),
            (math.cos(a1) * 1.63, math.sin(a1) * 1.63),
            (math.cos(a0) * 1.63, math.sin(a0) * 1.63),
        ]
        b.add_prism(p_back_cush, 0.52, 0.88, mat="mc_fabric_seat", bucket="sculpt")
        # Subtle wood armrest divider every 2 seats
        if i in (0, 3, 6):
            b.add_box((ca * 1.42, sa * 1.42, 0.62), (0.50, 0.08, 0.24), mat="mc_wood_trim", bucket="frame", rot=(0, 0, am))

    # Central Sculptural Low Architectural Coffee Table (warm timber top + dark titanium pedestal + glowing coasters)
    b.add_cyl((0.0, -0.18, 0.14), (0.0, -0.18, 0.44), 0.28, 0.20, mat="mc_titanium_dark", bucket="plate", segs=18)
    b.add_cyl((0.0, -0.18, 0.44), (0.0, -0.18, 0.50), 0.68, 0.66, mat="mc_wood_trim", bucket="plate", segs=24)
    b.add_oct_ring(0.0, -0.18, 0.68, 0.64, 0.44, 0.48, mat="mc_titanium", bucket="fine", segs=24)
    # Sleek glowing passenger datapad resting on the coffee table
    b.add_box((-0.22, -0.26, 0.515), (0.24, 0.16, 0.018), mat="mc_titanium_dark", bucket="fine", rot=(0, 0, 0.32))
    b.add_box((-0.22, -0.26, 0.526), (0.20, 0.12, 0.005), mat="mc_emissive_cyan", bucket="raw", rot=(0, 0, 0.32))

    # Integrated Sculpted Architectural Planter Pod tucked behind the North curve of the lounge with lush indoor foliage!
    b.add_cyl((0.0, 1.38, 0.14), (0.0, 1.38, 0.96), 0.56, 0.62, mat="mc_stone_plaza", bucket="plate", segs=16)
    b.add_oct_ring(0.0, 1.38, 0.63, 0.58, 0.92, 0.98, mat="mc_titanium", bucket="fine", segs=16)
    b.add_sculpted_planter_foliage((0.0, 1.38, 0.92), radius=0.52, height=1.18, fronds=16)

    b.add_collider_box((0.0, 0.0, 0.50), (3.7, 3.7, 1.0))
    b.add_socket("ground", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")


# ===========================================================================
# Component Registry (All 30 High-Poly Nanite Tier-1 Parts)
# ===========================================================================
MC_COMPONENTS: dict[str, dict[str, Any]] = {
    # Category 1: Undercity & Lower-Tier Infrastructure (7 parts)
    "mc_under_megacolumn_8m": {
        "category": "1_undercity",
        "tier": "undercity",
        "builder": _build_under_megacolumn_8m,
        "desc": "Massive 8m chamfered brutalist concrete & titanium superstructure column w/ bolted collars & pipes",
    },
    "mc_under_alley_wall_4m": {
        "category": "1_undercity",
        "tier": "undercity",
        "builder": _build_under_alley_wall_4m,
        "desc": "Deep recessed lower-city facade wall w/ armored roller shutter, vent louvers, conduits & neon blade sign",
    },
    "mc_under_conduit_bridge_8m": {
        "category": "1_undercity",
        "tier": "undercity",
        "builder": _build_under_conduit_bridge_8m,
        "desc": "Overhead 8m Warren-truss utility gantry w/ flanged pipes, sagging Bezier cable bundles & alley lamps",
    },
    "mc_under_kiosk_stall_4m": {
        "category": "1_undercity",
        "tier": "undercity",
        "builder": _build_under_kiosk_stall_4m,
        "desc": "Neon-lit undercity noodle & data-broker kiosk w/ awning, crisp holographic menu, stools & steam vent",
    },
    "mc_under_grate_walkway_4m": {
        "category": "1_undercity",
        "tier": "undercity",
        "builder": _build_under_grate_walkway_4m,
        "desc": "Wet dark concrete & recessed industrial steel grating street deck w/ curbs & glowing bollards",
    },
    "mc_under_exhaust_fan_4m": {
        "category": "1_undercity",
        "tier": "undercity",
        "builder": _build_under_exhaust_fan_4m,
        "desc": "Deep recessed industrial city atmospheric heat-exchanger turbine fan w/ louvers & warm steam glow",
    },
    "mc_under_transit_arch_8m": {
        "category": "1_undercity",
        "tier": "undercity",
        "builder": _build_under_transit_arch_8m,
        "desc": "Heavy 8m brutalist concrete-and-steel lower-city pedestrian/rail underpass archway (6.2m x 4.4m clear)",
        "navigable_portal": {"width": 6.20, "height": 4.40},
    },

    # Category 2: Mid-Tier Civic Plaza, Transit & Skyport (7 parts)
    "mc_plaza_deck_8m": {
        "category": "2_mid_plaza_transit",
        "tier": "mid",
        "builder": _build_plaza_deck_8m,
        "desc": "Tiered 8m stone & titanium civic plaza tile w/ linear cyan LED edge strips & -4.0m burial skirt",
    },
    "mc_skywalk_bridge_8m": {
        "category": "2_mid_plaza_transit",
        "tier": "mid",
        "builder": _build_skywalk_bridge_8m,
        "desc": "Sleek 8m chamfered glass-and-titanium elevated pedestrian skybridge w/ ceiling ribs & belly guide strip",
    },
    "mc_maglev_viaduct_8m": {
        "category": "2_mid_plaza_transit",
        "tier": "mid",
        "builder": _build_maglev_viaduct_8m,
        "desc": "Elevated 8m high-speed maglev transit viaduct on Y-flared pylon w/ EM rails & active status strips",
    },
    "mc_civic_stair_wide_8m": {
        "category": "2_mid_plaza_transit",
        "tier": "mid",
        "builder": _build_civic_stair_wide_8m,
        "desc": "Monumental 8m bevelled stone-and-glass tiered plaza staircase rising 3.6m w/ lit risers & balustrades",
    },
    "mc_skyport_pad_12m": {
        "category": "2_mid_plaza_transit",
        "tier": "mid",
        "builder": _build_skyport_pad_12m,
        "pad_uv_span": 12.0,
        "no_helicopter_h_verified": True,
        "desc": "Cantilevered 12m sci-fi civic starport landing pad (make_scifi_pad_material, PAD 01, ZERO 'H'!)",
    },
    "mc_lobby_portal_8m": {
        "category": "2_mid_plaza_transit",
        "tier": "mid",
        "builder": _build_lobby_portal_8m,
        "navigable_portal": {"width": 4.40, "height": 3.40},
        "desc": "Dramatic double-height 7.2m chamfered titanium & glass starport/tower entrance archway (4.4m x 3.4m open)",
    },
    "mc_holo_totem_pylon": {
        "category": "2_mid_plaza_transit",
        "tier": "mid",
        "builder": _build_holo_totem_pylon,
        "desc": "Sleek architectural transit waypoint monolith w/ vertical glowing display blades & fabric bench base",
    },

    # Category 3: Upper-Tier High-Poly Tower Facades & Crowns (7 parts)
    "mc_tower_curtain_bay_4m": {
        "category": "3_upper_towers",
        "tier": "upper",
        "builder": _build_tower_curtain_bay_4m,
        "desc": "Deep-recessed high-rise glass curtain wall w/ bevelled titanium blade fins & lit office interior depth",
    },
    "mc_tower_louver_bay_4m": {
        "category": "3_upper_towers",
        "tier": "upper",
        "builder": _build_tower_louver_bay_4m,
        "desc": "Chamfered horizontal aerodynamic sun-louver facade bay w/ recessed vents & warm indirect spandrel light",
    },
    "mc_tower_corner_fin_4m": {
        "category": "3_upper_towers",
        "tier": "upper",
        "builder": _build_tower_corner_fin_4m,
        "desc": "Sculpted curved/chamfered structural corner fin pier w/ weighted normals & vertical accent light channel",
    },
    "mc_tower_balcony_bay_4m": {
        "category": "3_upper_towers",
        "tier": "upper",
        "builder": _build_tower_balcony_bay_4m,
        "desc": "Recessed high-rise sky-terrace module w/ glass parapet, slatted canopy, planter & warm interior spill",
    },
    "mc_tower_mech_belt_4m": {
        "category": "3_upper_towers",
        "tier": "upper",
        "builder": _build_tower_mech_belt_4m,
        "desc": "Heavy dark-metal mechanical/HVAC transfer floor band w/ deep storm louvers, manifolds & catwalk",
    },
    "mc_tower_crown_fin_8m": {
        "category": "3_upper_towers",
        "tier": "upper",
        "builder": _build_tower_crown_fin_8m,
        "desc": "Swept 8m sculpted aerodynamic titanium skyscraper spire crown fin w/ beacon spine & angled skylight",
    },
    "mc_tower_spire_mast": {
        "category": "3_upper_towers",
        "tier": "upper",
        "builder": _build_tower_spire_mast,
        "desc": "High-detail 14m communications & atmospheric sensor spire mast w/ dish pods & red/cyan aviation strobes",
    },

    # Category 4: Epic-Guide Modular Navigable Sci-Fi Interiors (9 parts — >= 0.35m watertight shells!)
    "mc_int_seam_rib_pillar": {
        "category": "4_scifi_interiors",
        "tier": "interior",
        "builder": _build_int_seam_rib_pillar,
        "desc": "Dedicated hard-surface chamfered structural rib pillar covering every 4.0m interior tile seam w/ light strip",
    },
    "mc_int_corridor_wall_4m": {
        "category": "4_scifi_interiors",
        "tier": "interior",
        "builder": _build_int_corridor_wall_4m,
        "desc": "Epic-guide recessed sci-fi wall bay (>=0.42m shell): layered armor, hatch, cable chase, floor cove & vent",
    },
    "mc_int_bulkhead_door_4m": {
        "category": "4_scifi_interiors",
        "tier": "interior",
        "builder": _build_int_bulkhead_door_4m,
        "navigable_portal": {"width": 2.24, "height": 2.66},
        "desc": "Sculpted chamfered octagonal sliding bulkhead doorway (2.24m x 2.66m clear!) w/ pockets, status & keypad",
    },
    "mc_int_cove_ceiling_4m": {
        "category": "4_scifi_interiors",
        "tier": "interior",
        "builder": _build_int_cove_ceiling_4m,
        "desc": "Deep recessed architectural light-cove ceiling w/ acoustic ribs, cross-beams & >=0.36m watertight plenum",
    },
    "mc_int_deck_floor_4m": {
        "category": "4_scifi_interiors",
        "tier": "interior",
        "builder": _build_int_deck_floor_4m,
        "desc": "Satin composite & inlaid recessed conduit-grate walkway floor w/ glowing sub-conduits (>=0.40m slab)",
    },
    "mc_int_atrium_arch_8m": {
        "category": "4_scifi_interiors",
        "tier": "interior",
        "builder": _build_int_atrium_arch_8m,
        "desc": "Sweeping double-height 7.2m vaulted starport concourse arch rib spanning 8m lobbies w/ skylight & coves",
    },
    "mc_int_mezzanine_stair_4m": {
        "category": "4_scifi_interiors",
        "tier": "interior",
        "builder": _build_int_mezzanine_stair_4m,
        "desc": "Sleek brushed-titanium & glass interior stair flight + upper glass mezzanine observation balcony (3.6m rise)",
    },
    "mc_int_checkin_terminal": {
        "category": "4_scifi_interiors",
        "tier": "interior",
        "builder": _build_int_checkin_terminal,
        "desc": "Hero curved starport check-in desk w/ 3 crisp patterned flight-board displays & security scanner gate arch",
    },
    "mc_int_lounge_pod_4m": {
        "category": "4_scifi_interiors",
        "tier": "interior",
        "builder": _build_int_lounge_pod_4m,
        "desc": "Sleek curved civic seating pod w/ matte fabric cushions, timber table, indoor planter & warm base glow",
    },
}


def build_component(
    name: str,
    biome: str = "vesper",
    tier: str | None = None,
) -> tuple[bpy.types.Object, bpy.types.Object | None, dict[str, Any]]:
    """Builds a single Tier-1 Megacity v2 component and returns (visual_obj, col_obj, metadata)."""
    spec = MC_COMPONENTS[name]
    use_tier = spec["tier"] if tier is None else tier
    b = McBuilder(name, pad_uv_span=spec.get("pad_uv_span"))
    spec["builder"](b)
    obj, col_obj = b.finish(biome=biome, tier=use_tier)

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
        "tier_default": spec["tier"],
        "description": spec["desc"],
        "tris": int(tris),
        "verts": int(verts),
        "bounds_min": [round(float(x), 3) for x in bmin],
        "bounds_max": [round(float(x), 3) for x in bmax],
        "size": size,
        "materials": [m.name for m in mesh.materials if m is not None],
        "sockets": b.sockets,
        "navigable_portal": spec.get("navigable_portal"),
        "no_helicopter_h_verified": spec.get("no_helicopter_h_verified", True),
        "glb": f"{name}.glb",
        "collision_glb": f"{name}_c.glb" if col_obj is not None else None,
    }
    return obj, col_obj, meta


def export_all_components(out_dir: str = MC_OUT_DIR, biome: str = "vesper") -> dict[str, Any]:
    """Builds and exports all 30 visual GLBs, collision GLBs, and `megacity_v2_components.json`."""
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    manifest: dict[str, Any] = {
        "kit": "megacity_v2",
        "grid_m": GRID_M,
        "grid_h": GRID_H,
        "biome_default": biome,
        "count": len(MC_COMPONENTS),
        "components": {},
    }
    total_tris = 0

    for idx, name in enumerate(MC_COMPONENTS.keys(), 1):
        clear_scene()
        obj, col_obj, meta = build_component(name, biome=biome)
        export_glb(obj, os.path.join(out_dir, f"{name}.glb"))
        if col_obj is not None:
            export_glb(col_obj, os.path.join(out_dir, f"{name}_c.glb"))
        manifest["components"][name] = meta
        total_tris += meta["tris"]
        print(f"  [{idx:02d}/{len(MC_COMPONENTS)}] {name:30s} | {meta['tris']:6d} tris | size={meta['size']}", flush=True)

    manifest["total_tris"] = total_tris
    manifest["elapsed_s"] = round(time.time() - t0, 2)
    json_path = os.path.join(out_dir, "megacity_v2_components.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[megacity_v2_components] Exported {len(MC_COMPONENTS)} parts ({total_tris:,} tris) -> {out_dir}", flush=True)
    return manifest


if __name__ == "__main__":
    export_all_components()
