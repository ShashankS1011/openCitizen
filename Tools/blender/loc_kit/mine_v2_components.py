"""AAA High-Concept Sci-Fi Deep-Core Mega-Mine & Plasma-Bore Excavation Complex Kit (`mine_v2`).

28 Monumental High-Poly Tier-1 Modular Components on SpaceGame's Universal
`4.0 m x 3.6 m` / `8.0 m` / `16.0 m` Grid (Star Citizen Levski + Dune + Mustafar/Kessel):
  - ZERO 20th-century coal-mine cliches (NO wooden lagging planks, NO hand-pushed mine carts!)
  - ZERO blank white monitors (crisp 1024x512 PIL geological/plasma-bore telemetry UI texture!)
  - ZERO diamond-plate on seats or smooth armor (sleek dark gunmetal `brushed_titanium`,
    matte composite seats, `rusty_grate` strictly on recessed floor grates!)
  - ZERO helicopter 'H' on landing pads (`make_scifi_pad_material()` + flush 3D 'PAD 01')
  - 100% navigable & watertight >= 0.45 m interior shells!

Categories (28 parts):
  1. Monumental Cliff-Embedded Exterior & Cantilevered Mega-Deck (8 parts):
     - mn2_cliff_mega_portal_16m
     - mn2_cantilever_mega_deck_16m
     - mn2_cliff_scifi_pad_24m
     - mn2_cliff_buttress_wall_8m
     - mn2_magrail_ore_tube_12m
     - mn2_cliff_heat_radiator_12m
     - mn2_cliff_rock_face_16m
     - mn2_hauler_scale_silhouette
  2. High-Concept Pressurized Excavation Tunnels & 16m Mega-Cavern (12 parts):
     - mn2_tunnel_titanium_arch_4m
     - mn2_tunnel_junction_8m
     - mn2_tunnel_blast_bulkhead_4m
     - mn2_cavern_mega_rib_16m
     - mn2_cavern_rock_wall_8m
     - mn2_plasma_bore_emitter_rig
     - mn2_bore_shaft_collar_16m
     - mn2_sky_catwalk_span_8m
     - mn2_cavern_stair_tower_4m
     - mn2_control_bridge_overlook_8m
     - mn2_bore_console_bank
     - mn2_cavern_gantry_crane_16m
  3. High-Concept Mining Tech & Storytelling Props (8 parts):
     - mn2_mag_ore_capsule
     - mn2_laser_cutter_drone
     - mn2_core_sample_analyzer
     - mn2_cryo_coolant_manifold
     - mn2_eva_rig_bay_4m
     - mn2_seismic_beacon_tripod
     - mn2_ore_hopper_silo_8m
     - mn2_armored_cargo_pallet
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

MINE_V2_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "mine_v2")
TELEMETRY_UI_PATH = os.path.join(MINE_V2_OUT_DIR, "bore_telemetry_ui.png")

# Bevel buckets: (bevel_width_m, segments, sharp_angle_deg)
MN2_BUCKETS: dict[str, tuple[float, int, float]] = {
    "rock":   (0.0,    0, 62.0),  # Multi-octave sculpted stratified rock (smooth shaded)
    "cable":  (0.0,    0, 56.0),  # Bezier coolant/plasma umbilicals & EVA suits
    "chunky": (0.042,  2, 24.0),  # Brutalist concrete monoliths, mega-deck girders, portal ribs
    "plate":  (0.018,  2, 24.0),  # Sleek faceted dark titanium armor, hull cladding, blast doors
    "frame":  (0.009,  1, 26.0),  # Trusses, catwalk stringers, crane lattices, handrails, mullions
    "fine":   (0.004,  1, 30.0),  # Bolts, valves, actuators, sensor lenses, deck crew details
    "raw":    (0.0,    0, 32.0),  # Glass panes, emissive strips, plasma beam, pad tarmac
    "screen": (0.0,    0, 32.0),  # Explicit [0..1] UV PIL telemetry screens
}

# Semantic material slots (ZERO weathered_wood! ZERO diamond-plate dark_metal on smooth armor/seats!)
MN2_SLOTS: list[str] = [
    "mn2_cliff_rock",           # Multi-octave sculpted exterior cliff rock
    "mn2_cavern_rock",          # Sculpted interior cavern & tunnel blasted rock
    "mn2_concrete_monolith",    # Brutalist poured concrete retaining walls & shaft collars
    "mn2_titanium_dark",        # Sleek dark gunmetal brushed_titanium (0.26, 0.29, 0.34)
    "mn2_titanium_satin",       # Lighter brushed_titanium trim, collars & ribs
    "mn2_industrial_ochre",     # Weathered industrial ochre/amber painted_steel armor
    "mn2_hazard_orange",        # Signal orange-amber painted_steel machinery & gantry accents
    "mn2_grate_recessed",       # rusty_grate STRICTLY on recessed floor/catwalk grates!
    "mn2_composite_seat",       # Matte dark composite/fabric for ergonomic seats & consoles (NO metal!)
    "mn2_chrome_piston",        # Polished hydraulic rods, optical lenses & cryo fittings
    "mn2_cable_insulated",      # Matte ribbed dark-charcoal insulated plasma/coolant hoses
    "mn2_eva_thermal_gold",     # Gold thermal shield foil & EVA helmet visor tint
    "mn2_pad_surface",          # make_scifi_pad_material() (ZERO helicopter 'H'!)
    "mn2_glass_bridge",         # Physically based canted bridge & catwalk glass (Shadow Ray bypass)
    "mn2_ui_telemetry",         # Crisp 1024x512 PIL bore_telemetry_ui.png display (ZERO white boxes!)
    "mn2_emissive_plasma",      # Blazing Plasma-Bore core laser beam!
    "mn2_emissive_plasma_aura", # Outer plasma sheath / magnetic containment rings
    "mn2_emissive_radiator",    # Incandescent cliffside geothermal heat-radiator fins
    "mn2_emissive_amber",       # Industrial amber approach beacons, warning rails & work floods
    "mn2_emissive_warm",        # Warm architectural interior cove & floodlight lenses
    "mn2_emissive_cyan",        # High-concept cyan guidance lanes, induction rings & scanners
    "mn2_emissive_red",         # Aviation obstruction strobes & seismic laser scan line
    "mn2_emissive_green",       # Airlock pressure clearance & EVA bay ready indicators
]
MN2_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(MN2_SLOTS)}
EXPLICIT_UV_SLOTS: set[int] = {
    MN2_SLOT_IDX["mn2_ui_telemetry"],
    MN2_SLOT_IDX["mn2_pad_surface"],
}

# 3 Monumental Planetary Biomes (Exact same 28 meshes -> 3 dramatic worlds!)
MN2_BIOMES: dict[str, dict[str, Any]] = {
    "cinder": {
        "display_name": "Cinder Deep-Core Plasma Excavation Complex",
        "planet": "Cinder",
        "climate": "volcanic",
        "climate_ext": 0.44,
        "climate_int": 0.14,
        "wealth": 0.58,
        "wear": 0.48,
        "rock_base": "cliff_rock",
        "rock_tint_ext": (0.21, 0.19, 0.22),
        "rock_tint_int": (0.18, 0.17, 0.20),
        "concrete_tint": (0.30, 0.30, 0.32),
        "ti_dark_tint": (0.26, 0.29, 0.34),
        "ti_satin_tint": (0.58, 0.62, 0.68),
        "ochre_tint": (0.90, 0.54, 0.10),
        "orange_tint": (0.92, 0.28, 0.05),
        "grate_tint": (0.36, 0.39, 0.43),
        "seat_tint": (0.11, 0.13, 0.16),
        "glass_tint": (0.64, 0.80, 0.88),
        "plasma_color": (1.00, 0.56, 0.12),
        "plasma_aura_color": (1.00, 0.28, 0.04),
        "plasma_strength": 32.0,
        "radiator_color": (1.00, 0.30, 0.04),
        "radiator_strength": 16.0,
        "amber_color": (1.00, 0.54, 0.10),
        "warm_color": (1.00, 0.84, 0.58),
        "cyan_color": (0.14, 0.84, 1.00),
        "red_color": (1.00, 0.12, 0.05),
        "green_color": (0.16, 0.96, 0.48),
    },
    "kharis": {
        "display_name": "Kharis Red-Sandstone Mega-Canyon Excavation",
        "planet": "Kharis",
        "climate": "arid",
        "climate_ext": 0.52,
        "climate_int": 0.18,
        "wealth": 0.52,
        "wear": 0.58,
        "rock_base": "red_cliff_rock",
        "rock_tint_ext": (0.88, 0.44, 0.24),
        "rock_tint_int": (0.64, 0.34, 0.20),
        "concrete_tint": (0.76, 0.62, 0.46),
        "ti_dark_tint": (0.34, 0.29, 0.26),
        "ti_satin_tint": (0.72, 0.60, 0.48),
        "ochre_tint": (0.94, 0.60, 0.14),
        "orange_tint": (0.86, 0.32, 0.10),
        "grate_tint": (0.48, 0.38, 0.32),
        "seat_tint": (0.18, 0.14, 0.12),
        "glass_tint": (0.52, 0.82, 0.78),
        "plasma_color": (1.00, 0.66, 0.16),
        "plasma_aura_color": (0.20, 0.90, 0.82),
        "plasma_strength": 28.0,
        "radiator_color": (1.00, 0.44, 0.08),
        "radiator_strength": 15.0,
        "amber_color": (1.00, 0.62, 0.16),
        "warm_color": (1.00, 0.86, 0.60),
        "cyan_color": (0.16, 0.90, 0.84),
        "red_color": (1.00, 0.16, 0.06),
        "green_color": (0.20, 0.94, 0.46),
    },
    "hale": {
        "display_name": "Hale Glacial Ice-Core Deep-Bore Complex",
        "planet": "Hale",
        "climate": "arctic",
        "climate_ext": 0.76,
        "climate_int": 0.16,
        "wealth": 0.66,
        "wear": 0.36,
        "rock_base": "cliff_rock",
        "rock_tint_ext": (0.46, 0.58, 0.72),
        "rock_tint_int": (0.26, 0.35, 0.48),
        "concrete_tint": (0.64, 0.72, 0.82),
        "ti_dark_tint": (0.22, 0.28, 0.38),
        "ti_satin_tint": (0.68, 0.78, 0.88),
        "ochre_tint": (0.94, 0.48, 0.10),
        "orange_tint": (0.96, 0.34, 0.08),
        "grate_tint": (0.36, 0.44, 0.54),
        "seat_tint": (0.10, 0.14, 0.20),
        "glass_tint": (0.62, 0.88, 1.00),
        "plasma_color": (0.26, 0.90, 1.00),      # Blazing ice-core cyan plasma bore beam!
        "plasma_aura_color": (0.10, 0.64, 1.00),
        "plasma_strength": 32.0,
        "radiator_color": (0.22, 0.84, 1.00),    # Cryo-thermal blue-cyan glacial radiator fins!
        "radiator_strength": 15.0,
        "amber_color": (1.00, 0.60, 0.14),
        "warm_color": (0.92, 0.96, 1.00),
        "cyan_color": (0.18, 0.92, 1.00),
        "red_color": (1.00, 0.16, 0.10),
        "green_color": (0.16, 0.98, 0.62),
    },
}


# ---------------------------------------------------------------------------
# Crisp 5x7 Bitmap Font + 1024x512 PIL Geological / Plasma-Bore Telemetry UI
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
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "%": ["11001", "11010", "00100", "01000", "10110", "00110", "00000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
}


def _draw_ui_text(img: np.ndarray, text: str, x0: int, y0: int, scale: int, col: tuple[int, int, int]) -> None:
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


def _draw_frame(img: np.ndarray, x0: int, y0: int, x1: int, y1: int, t: int, col: tuple[int, int, int]) -> None:
    _draw_rect(img, x0, y0, x1, y0 + t, col)
    _draw_rect(img, x0, y1 - t, x1, y1, col)
    _draw_rect(img, x0, y0, x0 + t, y1, col)
    _draw_rect(img, x1 - t, y0, x1, y1, col)


def _write_png_rgb(path: str, rgb: np.ndarray) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        from PIL import Image
        Image.fromarray(rgb, mode="RGB").save(path, format="PNG")
        return
    except Exception:
        pass
    h, w, _ = rgb.shape
    raw_rows = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))

    def _chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", zlib.compress(raw_rows, 6)) + _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def ensure_bore_telemetry_ui(path: str = TELEMETRY_UI_PATH) -> str:
    """Generates a razor-sharp 1024x512 PIL geological & plasma-bore telemetry UI texture.

    Mapped onto every control bridge console, core analyzer, seismic tripod & blast-door keypad.
    Guarantees ZERO blank white rectangles!
    """
    if os.path.exists(path):
        return path

    w, h = 1024, 512
    img = np.full((h, w, 3), (8, 13, 20), dtype=np.uint8)

    cyan = (36, 220, 255)
    cyan_dim = (18, 72, 96)
    amber = (255, 148, 28)
    orange = (255, 86, 22)
    green = (46, 240, 128)
    pale = (224, 240, 252)

    # Subtle tactical background grid
    img[::32, :, :] = np.clip(img[::32, :, :].astype(np.int32) + np.array([6, 18, 26]), 0, 255).astype(np.uint8)
    img[:, ::32, :] = np.clip(img[:, ::32, :].astype(np.int32) + np.array([6, 18, 26]), 0, 255).astype(np.uint8)

    # Outer bezel & top header banner
    _draw_frame(img, 8, 8, w - 8, h - 8, 3, cyan)
    _draw_rect(img, 14, 14, w - 14, 58, (14, 30, 44))
    _draw_rect(img, 14, 56, w - 14, 60, amber)
    _draw_ui_text(img, "DEEP-CORE PLASMA BORE TELEMETRY // SHAFT 01", 26, 26, 2, pale)
    _draw_rect(img, 760, 22, 872, 48, (18, 74, 42))
    _draw_ui_text(img, "ACTIVE", 778, 28, 2, green)
    _draw_rect(img, 884, 22, 1002, 48, (88, 38, 10))
    _draw_ui_text(img, "4.82 GW", 894, 28, 2, amber)

    # --- LEFT PANEL (X=22..344, Y=74..494): Geological Strata & Vertical Plasma Bore Cross-Section ---
    _draw_frame(img, 22, 74, 344, 494, 2, cyan_dim)
    _draw_rect(img, 24, 76, 342, 102, (14, 26, 38))
    _draw_ui_text(img, "CRUST STRATA // BORE DEPTH", 34, 83, 2, cyan)

    # Curved geological strata bands + deep-core magma layer at bottom
    yy, xx = np.mgrid[108:488, 30:336]
    # Wavy rock strata contours
    wave = 14.0 * np.sin(xx * 0.028) + 7.0 * np.cos(xx * 0.072 + 1.2)
    z_band = yy + wave
    strata_patch = np.zeros((380, 306, 3), dtype=np.uint8)
    strata_patch[:, :] = (16, 24, 34)
    strata_patch[z_band > 190] = (24, 34, 44)
    strata_patch[z_band > 270] = (38, 34, 30)
    strata_patch[z_band > 345] = (62, 34, 20)
    strata_patch[z_band > 410] = (128, 44, 14)
    strata_patch[z_band > 450] = (224, 96, 20)
    # Crisp topographic contour lines
    for level in (160, 190, 230, 270, 310, 345, 380, 410, 445):
        mask = np.abs(z_band - level) < 1.6
        strata_patch[mask] = cyan if level < 350 else amber
    # Vertical plasma bore shaft cutout & glowing plasma beam right down center (cx=153)
    dx_shaft = np.abs((xx - 30) - 153)
    strata_patch[dx_shaft < 24] = (10, 14, 22)
    strata_patch[(dx_shaft >= 22) & (dx_shaft <= 26)] = cyan
    strata_patch[dx_shaft < 10] = (255, 118, 24)
    strata_patch[dx_shaft < 4] = (255, 240, 200)
    # Focusing ring tick marks along shaft
    for ry in (30, 95, 160, 225, 290, 345):
        strata_patch[ry - 2:ry + 2, 120:186] = amber
    img[108:488, 30:336] = strata_patch
    _draw_ui_text(img, "DEPTH: -2840M", 38, 466, 2, pale)

    # --- CENTER PANEL (X=358..690, Y=74..494): Plasma Emitter Ring Polar Radar + Harmonic Waveforms ---
    _draw_frame(img, 358, 74, 690, 318, 2, cyan_dim)
    _draw_rect(img, 360, 76, 688, 102, (14, 26, 38))
    _draw_ui_text(img, "EMITTER MAGNETIC LOCK", 372, 83, 2, cyan)
    # Polar emitter containment rings
    cx_p, cy_p = 524, 210
    py_g, px_g = np.mgrid[106:314, 364:684]
    dist = np.hypot(px_g - cx_p, py_g - cy_p)
    polar = img[106:314, 364:684].copy()
    polar[dist < 86] = (12, 22, 34)
    for r, col in ((86, cyan), (62, cyan_dim), (42, amber), (20, orange)):
        polar[np.abs(dist - r) < 2.2] = col
    polar[dist < 11] = (255, 232, 180)
    # Crosshairs + 4 clamp sector arcs
    polar[abs(py_g - cy_p) <= 1] = cyan_dim
    polar[abs(px_g - cx_p) <= 1] = cyan_dim
    img[106:314, 364:684] = polar
    _draw_ui_text(img, "LOCK 99.4%", 374, 292, 2, green)
    _draw_ui_text(img, "FLUX 14.2T", 566, 292, 2, amber)

    # Bottom Center: Live Seismic & Plasma Harmonic Oscilloscope
    _draw_frame(img, 358, 330, 690, 494, 2, cyan_dim)
    _draw_rect(img, 360, 332, 688, 356, (14, 26, 38))
    _draw_ui_text(img, "SEISMIC HARMONICS", 372, 338, 2, amber)
    for x in range(368, 680):
        t = (x - 368) / 312.0
        y1 = int(420 + 34.0 * math.sin(t * 8.0 * math.pi) * math.cos(t * 2.2 * math.pi))
        y2 = int(424 + 22.0 * math.sin(t * 14.0 * math.pi + 0.9))
        img[max(362, y1 - 2):min(488, y1 + 3), x] = cyan
        img[max(362, y2 - 2):min(488, y2 + 3), x] = amber

    # --- RIGHT PANEL (X=704..1002, Y=74..494): Thermal Load Bars, Ore Yield & Cryo Coolant ---
    _draw_frame(img, 704, 74, 1002, 494, 2, cyan_dim)
    _draw_rect(img, 706, 76, 1000, 102, (14, 26, 38))
    _draw_ui_text(img, "CORE / CRYO STATUS", 718, 83, 2, cyan)

    metrics = [
        ("BORE CORE", 0.88, orange),
        ("CRYO LOOP", 0.76, cyan),
        ("RADIATORS", 0.92, amber),
        ("MAG RAIL ", 0.68, green),
        ("SEISMIC  ", 0.42, cyan),
        ("ORE YIELD", 0.84, green),
    ]
    for i, (lbl, frac, col) in enumerate(metrics):
        by = 118 + i * 58
        _draw_ui_text(img, lbl, 718, by, 2, pale)
        _draw_ui_text(img, f"{int(frac * 100)}%", 936, by, 2, col)
        _draw_rect(img, 718, by + 22, 988, by + 40, (18, 28, 40))
        bw = int(266 * frac)
        _draw_rect(img, 720, by + 24, 720 + bw, by + 38, col)
        # Segmented ticks inside bar
        for sx in range(740, 986, 22):
            _draw_rect(img, sx, by + 24, sx + 2, by + 38, (8, 13, 20))

    # Crisp OLED scanline texture modulation
    img[::3, :, :] = (img[::3, :, :].astype(np.float32) * 0.88).astype(np.uint8)
    _write_png_rgb(path, img)
    return path


def _make_telemetry_material(mat_name: str, emission_strength: float = 2.8) -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    ui_path = ensure_bore_telemetry_ui()
    img_key = "MN2_bore_telemetry_ui"
    img = bpy.data.images.get(img_key)
    if img is None:
        img = bpy.data.images.load(ui_path, check_existing=True)
        img.name = img_key
    try:
        img.colorspace_settings.name = "sRGB"
    except Exception:
        pass
    try:
        img.pack()
    except Exception:
        pass

    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (200, 0)
    bsdf.inputs["Roughness"].default_value = 0.14
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.55

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-460, 0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-160, 0)
    tex.image = img
    tex.extension = "CLIP"

    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = float(emission_strength)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_plasma_aura_material(mat_name: str, color: tuple[float, float, float], strength: float = 12.0) -> bpy.types.Material:
    """Translucent additive-like plasma sheath around the blazing vertical bore core."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    add_sh = nt.nodes.new("ShaderNodeAddShader")
    add_sh.location = (380, 0)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (80, 120)
    transp.inputs["Color"].default_value = (0.95, 0.95, 0.95, 1.0)

    em = nt.nodes.new("ShaderNodeEmission")
    em.location = (80, -100)
    em.inputs["Color"].default_value = (*color, 1.0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-360, -120)
    lw.inputs["Blend"].default_value = 0.45
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.location = (-160, -120)
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])

    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.location = (-10, -120)
    mul.inputs[1].default_value = float(strength)
    nt.links.new(inv.outputs["Value"], mul.inputs[0])
    nt.links.new(mul.outputs["Value"], em.inputs["Strength"])

    nt.links.new(transp.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    nt.links.new(add_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def get_mn2_material(slot: str, biome: str = "cinder", interior: bool = False) -> bpy.types.Material:
    """Returns a cached biome-layered PBR material built strictly via `loc_kit.pbr_materials`."""
    b = MN2_BIOMES[biome]
    scope = "int" if interior else "ext"
    mat_name = f"MN2_{biome}_{scope}_{slot}"
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    climate = b["climate"]
    clim_amt = b["climate_int"] if interior else b["climate_ext"]
    wealth = b["wealth"]
    wear = b["wear"]

    if slot == "mn2_cliff_rock":
        return pbr.get_layered_material(
            mat_name, b["rock_base"], tint=b["rock_tint_ext"],
            climate=climate, climate_amount=clim_amt, wealth=wealth * 0.6, wear=wear + 0.1,
            uv_scale=0.22, triplanar=True, rough_bias=0.14, bump_strength=1.50,
        )
    if slot == "mn2_cavern_rock":
        return pbr.get_layered_material(
            mat_name, b["rock_base"], tint=b["rock_tint_int"],
            climate=climate, climate_amount=b["climate_int"], wealth=wealth * 0.55, wear=wear + 0.12,
            uv_scale=0.30, triplanar=True, rough_bias=0.12, bump_strength=1.45,
        )
    if slot == "mn2_concrete_monolith":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist", tint=b["concrete_tint"],
            climate=climate, climate_amount=clim_amt * 0.85, wealth=wealth, wear=wear,
            uv_scale=0.30, triplanar=True, rough_bias=0.10, bump_strength=1.15,
        )
    if slot == "mn2_titanium_dark":
        # Sleek dark gunmetal brushed_titanium (0.26, 0.29, 0.34) — ZERO diamond-plate dark_metal!
        return pbr.get_layered_material(
            mat_name, "brushed_titanium", tint=b["ti_dark_tint"],
            climate=climate, climate_amount=clim_amt * 0.50, wealth=wealth, wear=wear * 0.85,
            uv_scale=0.55, triplanar=True, rough_bias=0.06, metallic_override=0.84, bump_strength=0.65,
        )
    if slot == "mn2_titanium_satin":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium", tint=b["ti_satin_tint"],
            climate=climate, climate_amount=clim_amt * 0.42, wealth=min(1.0, wealth + 0.12), wear=wear * 0.72,
            uv_scale=0.62, triplanar=True, rough_bias=-0.02, metallic_override=0.86, bump_strength=0.55,
        )
    if slot == "mn2_industrial_ochre":
        return pbr.get_layered_material(
            mat_name, "painted_steel", tint=b["ochre_tint"],
            climate=climate, climate_amount=clim_amt * 0.50, wealth=min(1.0, wealth + 0.14), wear=wear * 0.90,
            uv_scale=0.55, triplanar=True, rough_bias=0.05, metallic_override=0.22, bump_strength=0.75,
        )
    if slot == "mn2_hazard_orange":
        return pbr.get_layered_material(
            mat_name, "painted_steel", tint=b["orange_tint"],
            climate=climate, climate_amount=clim_amt * 0.45, wealth=min(1.0, wealth + 0.14), wear=wear * 0.85,
            uv_scale=0.58, triplanar=True, rough_bias=0.06, metallic_override=0.20, bump_strength=0.75,
        )
    if slot == "mn2_grate_recessed":
        # Strictly used ONLY on recessed floor & sky-catwalk grates!
        return pbr.get_layered_material(
            mat_name, "rusty_grate", tint=b["grate_tint"],
            climate=climate, climate_amount=clim_amt * 0.45, wealth=wealth, wear=wear,
            uv_scale=0.90, triplanar=True, rough_bias=0.04, metallic_override=0.78, bump_strength=1.15,
        )
    if slot == "mn2_composite_seat":
        # Matte dark ergonomic composite/fabric (ZERO diamond-plate, ZERO metal!)
        return pbr.get_layered_material(
            mat_name, "canvas_tarp", tint=b["seat_tint"],
            climate=climate, climate_amount=0.0, wealth=0.80, wear=0.20,
            uv_scale=2.0, triplanar=True, rough_bias=0.26, metallic_override=0.0, bump_strength=0.45,
        )
    if slot == "mn2_chrome_piston":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium", tint=(0.88, 0.90, 0.94),
            climate=climate, climate_amount=0.04, wealth=0.92, wear=0.12,
            uv_scale=1.0, triplanar=True, rough_bias=-0.16, metallic_override=0.95, bump_strength=0.25,
        )
    if slot == "mn2_cable_insulated":
        # Smooth dark rubber/polymer conduit (using interior_plaster base for zero diamond-plate!)
        return pbr.get_layered_material(
            mat_name, "interior_plaster", tint=(0.08, 0.09, 0.10),
            climate=climate, climate_amount=clim_amt * 0.20, wealth=0.65, wear=0.35,
            uv_scale=1.2, triplanar=True, rough_bias=0.12, metallic_override=0.06, bump_strength=0.35,
        )
    if slot == "mn2_eva_thermal_gold":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium", tint=(0.98, 0.72, 0.16),
            climate=climate, climate_amount=0.02, wealth=0.90, wear=0.18,
            uv_scale=1.4, triplanar=True, rough_bias=-0.12, metallic_override=0.94, bump_strength=0.85,
        )
    if slot == "mn2_pad_surface":
        return pbr.make_scifi_pad_material(mat_name, climate=climate, wealth=wealth)
    if slot == "mn2_glass_bridge":
        return pbr.get_glass_material(mat_name, tint=b["glass_tint"], roughness=0.025, ior=1.45)
    if slot == "mn2_ui_telemetry":
        return _make_telemetry_material(mat_name, emission_strength=3.0)
    if slot == "mn2_emissive_plasma":
        return pbr.get_emissive_material(mat_name, b["plasma_color"], strength=b["plasma_strength"])
    if slot == "mn2_emissive_plasma_aura":
        return _make_plasma_aura_material(mat_name, b["plasma_aura_color"], strength=9.5)
    if slot == "mn2_emissive_radiator":
        return pbr.get_emissive_material(mat_name, b["radiator_color"], strength=b["radiator_strength"])
    if slot == "mn2_emissive_amber":
        return pbr.get_emissive_material(mat_name, b["amber_color"], strength=11.0)
    if slot == "mn2_emissive_warm":
        return pbr.get_emissive_material(mat_name, b["warm_color"], strength=8.5)
    if slot == "mn2_emissive_cyan":
        return pbr.get_emissive_material(mat_name, b["cyan_color"], strength=10.0)
    if slot == "mn2_emissive_red":
        return pbr.get_emissive_material(mat_name, b["red_color"], strength=13.0)
    if slot == "mn2_emissive_green":
        return pbr.get_emissive_material(mat_name, b["green_color"], strength=8.5)
    raise KeyError(f"Unknown mine_v2 slot: {slot!r}")


# ---------------------------------------------------------------------------
# Multi-Octave Stratified & Ridged Fractured Rock Noise
# ---------------------------------------------------------------------------
def _hash3(ix: np.ndarray, iy: np.ndarray, iz: np.ndarray, seed: int) -> np.ndarray:
    n = (
        ix * np.int64(374761393)
        + iy * np.int64(668265263)
        + iz * np.int64(2147483647)
        + np.int64(seed * 1274126177)
    ) & np.int64(0xFFFFFFFF)
    n = (n ^ (n >> 13)) * np.int64(1274126177) & np.int64(0xFFFFFFFF)
    n = n ^ (n >> 16)
    return n.astype(np.float64) / 4294967295.0


def _value_noise_3d(x: np.ndarray, y: np.ndarray, z: np.ndarray, seed: int) -> np.ndarray:
    ix = np.floor(x).astype(np.int64)
    iy = np.floor(y).astype(np.int64)
    iz = np.floor(z).astype(np.int64)
    fx = x - ix
    fy = y - iy
    fz = z - iz
    ux = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)
    uy = fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0)
    uz = fz * fz * fz * (fz * (fz * 6.0 - 15.0) + 10.0)

    c000 = _hash3(ix,     iy,     iz,     seed)
    c100 = _hash3(ix + 1, iy,     iz,     seed)
    c010 = _hash3(ix,     iy + 1, iz,     seed)
    c110 = _hash3(ix + 1, iy + 1, iz,     seed)
    c001 = _hash3(ix,     iy,     iz + 1, seed)
    c101 = _hash3(ix + 1, iy,     iz + 1, seed)
    c011 = _hash3(ix,     iy + 1, iz + 1, seed)
    c111 = _hash3(ix + 1, iy + 1, iz + 1, seed)

    c00 = c000 + (c100 - c000) * ux
    c10 = c010 + (c110 - c010) * ux
    c01 = c001 + (c101 - c001) * ux
    c11 = c011 + (c111 - c011) * ux
    c0 = c00 + (c10 - c00) * uy
    c1 = c01 + (c11 - c01) * uy
    return c0 + (c1 - c0) * uz


def eval_rock_noise(
    pts: np.ndarray,
    seed: int = 17,
    scale: float = 0.35,
    strata_weight: float = 0.42,
    ridge_weight: float = 0.48,
    crag_weight: float = 0.24,
) -> np.ndarray:
    """Evaluates multi-octave stratified + ridged fractured canyon/volcanic rock displacement."""
    x = pts[:, 0] * scale
    y = pts[:, 1] * scale
    z = pts[:, 2] * scale

    wx = _value_noise_3d(x * 0.55 + 3.1, y * 0.55, z * 0.55, seed + 1) * 1.4 - 0.7
    wy = _value_noise_3d(x * 0.55, y * 0.55 + 5.7, z * 0.55, seed + 2) * 1.4 - 0.7
    wz = _value_noise_3d(x * 0.55, y * 0.55, z * 0.55 + 9.3, seed + 3) * 0.9 - 0.45

    # Stratified rock bedding ledges
    sz = (z + wz * 0.65) * 2.1 + 0.35 * wx
    strata = np.tanh(np.sin(sz * math.pi) * 2.4)

    # Ridged multifractal fracture planes
    n1 = _value_noise_3d(x + wx, y + wy, z + wz, seed + 10)
    r1 = ((1.0 - np.abs(n1 * 2.0 - 1.0)) ** 1.75) * 2.0 - 1.0
    n2 = _value_noise_3d(x * 2.15 + 11.2, y * 2.15 + 4.3, z * 2.15, seed + 20)
    r2 = ((1.0 - np.abs(n2 * 2.0 - 1.0)) ** 1.85) * 2.0 - 1.0

    # High-frequency crags
    n3 = _value_noise_3d(x * 4.4 + 2.7, y * 4.4 + 8.1, z * 4.4 + 1.9, seed + 30) * 2.0 - 1.0
    n4 = _value_noise_3d(x * 8.8 + 6.4, y * 8.8 + 1.2, z * 8.8 + 5.3, seed + 40) * 2.0 - 1.0

    out = strata_weight * strata + ridge_weight * (0.68 * r1 + 0.32 * r2) + crag_weight * (0.65 * n3 + 0.35 * n4)
    return np.clip(out, -1.25, 1.25)


# ---------------------------------------------------------------------------
# High-Poly Nanite-Tier MineV2Builder
# ---------------------------------------------------------------------------
class MineV2Builder:
    """High-concept sci-fi architectural + sculpted rock + Bezier conduit builder."""

    def __init__(self, name: str):
        self.name = name
        self.buckets: dict[str, bmesh.types.BMesh] = {}
        self.colliders: list[dict[str, Any]] = []
        self.sockets: list[dict[str, Any]] = []

    def _bm(self, bucket: str) -> bmesh.types.BMesh:
        bm = self.buckets.get(bucket)
        if bm is None:
            bm = bmesh.new()
            self.buckets[bucket] = bm
        return bm

    def add_socket(self, name: str, pos: tuple[float, float, float], direction: tuple[float, float, float], tag: str = "snap") -> None:
        self.sockets.append({
            "name": name,
            "pos": [round(float(v), 4) for v in pos],
            "dir": [round(float(v), 4) for v in direction],
            "tag": tag,
        })

    def add_collider_box(self, center: tuple[float, float, float], size: tuple[float, float, float]) -> None:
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
        idx = MN2_SLOT_IDX[mat]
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
        m = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((sx, sy, sz, 1.0))
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        vset = set(res["verts"])
        faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_uv_quad(
        self,
        p00: tuple[float, float, float],
        p10: tuple[float, float, float],
        p11: tuple[float, float, float],
        p01: tuple[float, float, float],
        mat: str = "mn2_ui_telemetry",
        bucket: str = "screen",
        uv00: tuple[float, float] = (0.0, 0.0),
        uv10: tuple[float, float] = (1.0, 0.0),
        uv11: tuple[float, float] = (1.0, 1.0),
        uv01: tuple[float, float] = (0.0, 1.0),
    ) -> None:
        """Creates an explicit [0..1] UV quad for telemetry displays or sci-fi landing pads."""
        bm = self._bm(bucket)
        uv_layer = bm.loops.layers.uv.verify()
        v0 = bm.verts.new(Vector(p00))
        v1 = bm.verts.new(Vector(p10))
        v2 = bm.verts.new(Vector(p11))
        v3 = bm.verts.new(Vector(p01))
        f = bm.faces.new([v0, v1, v2, v3])
        f.material_index = MN2_SLOT_IDX[mat]
        for loop, uv in zip(f.loops, (uv00, uv10, uv11, uv01)):
            loop[uv_layer].uv = uv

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

    def add_cyl(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        r0: float,
        r1: float | None = None,
        mat: str = "mn2_titanium_dark",
        bucket: str = "frame",
        segs: int = 16,
        cap: bool = True,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        L = axis.length
        if L < 1e-5:
            return
        if r1 is None:
            r1 = r0
        mid = (v0 + v1) * 0.5
        quat = Vector((0.0, 0.0, 1.0)).rotation_difference(axis.normalized())
        m = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
        bm = self._bm(bucket)
        res = bmesh.ops.create_cone(
            bm, cap_ends=cap, cap_tris=False, segments=segs,
            radius1=r0, radius2=r1, depth=L, matrix=m,
        )
        vset = set(res["verts"])
        faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_strut(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        w: float,
        h: float | None = None,
        mat: str = "mn2_titanium_dark",
        bucket: str = "frame",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        L = axis.length
        if L < 1e-5:
            return
        if h is None:
            h = w
        mid = (v0 + v1) * 0.5
        quat = Vector((0.0, 0.0, 1.0)).rotation_difference(axis.normalized())
        m = Matrix.Translation(mid) @ quat.to_matrix().to_4x4() @ Matrix.Diagonal((w, h, L, 1.0))
        bm = self._bm(bucket)
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        vset = set(res["verts"])
        faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_ring(
        self,
        center: tuple[float, float, float],
        r_in: float,
        r_out: float,
        height: float,
        mat: str = "mn2_titanium_dark",
        bucket: str = "plate",
        segs: int = 24,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Builds a solid closed annular ring / collar (ideal for bore shaft & plasma emitter rings)."""
        bm = self._bm(bucket)
        m = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        hz = height * 0.5
        in_b, in_t, out_b, out_t = [], [], [], []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            ca, sa = math.cos(ang), math.sin(ang)
            in_b.append(bm.verts.new(m @ Vector((r_in * ca, r_in * sa, -hz))))
            in_t.append(bm.verts.new(m @ Vector((r_in * ca, r_in * sa, +hz))))
            out_b.append(bm.verts.new(m @ Vector((r_out * ca, r_out * sa, -hz))))
            out_t.append(bm.verts.new(m @ Vector((r_out * ca, r_out * sa, +hz))))
        faces = []
        for s in range(segs):
            sn = (s + 1) % segs
            faces.append(bm.faces.new([out_b[s], out_b[sn], out_t[sn], out_t[s]]))
            faces.append(bm.faces.new([in_b[sn], in_b[s], in_t[s], in_t[sn]]))
            faces.append(bm.faces.new([in_t[s], out_t[s], out_t[sn], in_t[sn]]))
            faces.append(bm.faces.new([out_b[s], in_b[s], in_b[sn], out_b[sn]]))
        self._tag_faces(faces, mat)

    def add_ibeam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        depth: float = 0.36,
        flange_w: float = 0.24,
        web_t: float = 0.045,
        flange_t: float = 0.048,
        up_hint: tuple[float, float, float] = (0.0, 0.0, 1.0),
        mat: str = "mn2_titanium_dark",
        bucket: str = "plate",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 1e-5:
            return
        z_ax = d.normalized()
        up = Vector(up_hint)
        if abs(z_ax.dot(up.normalized())) > 0.96:
            up = Vector((1.0, 0.0, 0.0)) if abs(z_ax.x) < 0.8 else Vector((0.0, 1.0, 0.0))
        x_ax = up.cross(z_ax).normalized()
        y_ax = z_ax.cross(x_ax).normalized()
        mid = (v0 + v1) * 0.5
        rot_m = Matrix((
            (x_ax.x, y_ax.x, z_ax.x, 0.0),
            (x_ax.y, y_ax.y, z_ax.y, 0.0),
            (x_ax.z, y_ax.z, z_ax.z, 0.0),
            (0.0,    0.0,    0.0,    1.0),
        ))
        bm = self._bm(bucket)
        web_h = max(0.03, depth - 2.0 * flange_t)
        parts = [
            (Vector((0.0, 0.0, 0.0)), (web_t, web_h, L)),
            (Vector((0.0, +(depth - flange_t) * 0.5, 0.0)), (flange_w, flange_t, L)),
            (Vector((0.0, -(depth - flange_t) * 0.5, 0.0)), (flange_w, flange_t, L)),
        ]
        for off, sz in parts:
            m = Matrix.Translation(mid + (rot_m @ off)) @ rot_m @ Matrix.Diagonal((sz[0], sz[1], sz[2], 1.0))
            res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
            vset = set(res["verts"])
            faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
            self._tag_faces(faces, mat)

    def add_hydraulic_ram(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        cyl_r: float = 0.12,
        rod_r: float = 0.068,
        mat_cyl: str = "mn2_industrial_ochre",
        mat_rod: str = "mn2_chrome_piston",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 0.08:
            return
        u = d.normalized()
        mid = v0 + u * (L * 0.56)
        self.add_cyl(tuple(v0), tuple(v0 + u * 0.12), cyl_r * 1.2, cyl_r * 1.2, mat="mn2_titanium_dark", bucket="frame", segs=12)
        self.add_cyl(tuple(v0 + u * 0.08), tuple(mid), cyl_r, cyl_r, mat=mat_cyl, bucket="plate", segs=14)
        self.add_cyl(tuple(mid), tuple(mid + u * 0.08), cyl_r * 1.18, cyl_r * 1.10, mat="mn2_titanium_satin", bucket="frame", segs=14)
        self.add_cyl(tuple(mid + u * 0.05), tuple(v1 - u * 0.08), rod_r, rod_r, mat=mat_rod, bucket="frame", segs=12)
        self.add_cyl(tuple(v1 - u * 0.12), tuple(v1), cyl_r * 1.05, cyl_r * 1.05, mat="mn2_titanium_dark", bucket="frame", segs=12)

    def add_tube_path(
        self,
        points: list[Vector],
        radius: float,
        mat: str,
        bucket: str = "cable",
        radial_segs: int = 10,
        corrugate_amp: float = 0.0,
        corrugate_freq: float = 0.0,
        cap_ends: bool = True,
    ) -> None:
        if len(points) < 2:
            return
        bm = self._bm(bucket)
        rings = []
        cum_dist = 0.0
        prev_n = None
        for i, p in enumerate(points):
            if i > 0:
                cum_dist += (p - points[i - 1]).length
            if i == 0:
                t = (points[1] - points[0]).normalized()
            elif i == len(points) - 1:
                t = (points[-1] - points[-2]).normalized()
            else:
                t = (points[i + 1] - points[i - 1]).normalized()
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
            r = radius + (corrugate_amp * math.sin(cum_dist * corrugate_freq * 2.0 * math.pi) if corrugate_amp > 0 else 0.0)
            ring = [bm.verts.new(p + (n * math.cos(2.0 * math.pi * s / radial_segs) + b * math.sin(2.0 * math.pi * s / radial_segs)) * r) for s in range(radial_segs)]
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
        if cap_ends:
            try:
                faces.append(bm.faces.new(list(reversed(rings[0]))))
                faces.append(bm.faces.new(rings[-1]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_sagging_hose(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        sag: float = 0.45,
        radius: float = 0.09,
        mat: str = "mn2_cable_insulated",
        segs: int = 16,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        pts = []
        for i in range(segs + 1):
            t = i / segs
            p = v0.lerp(v1, t)
            p.z -= 4.0 * sag * t * (1.0 - t)
            pts.append(p)
        self.add_tube_path(pts, radius=radius, mat=mat, bucket="cable", radial_segs=10, corrugate_amp=radius * 0.08, corrugate_freq=5.5)

    def add_handrail(
        self,
        pts: list[tuple[float, float, float]],
        height: float = 1.08,
        glass: bool = True,
        led_mat: str | None = "mn2_emissive_amber",
    ) -> None:
        vecs = [Vector(p) for p in pts]
        for i in range(len(vecs) - 1):
            a, b = vecs[i], vecs[i + 1]
            L = (b - a).length
            if L < 0.05:
                continue
            yaw = math.atan2(b.y - a.y, b.x - a.x)
            mid = (a + b) * 0.5
            # Top sleek gunmetal rail + mid rail + toe kickplate
            self.add_box(tuple(mid + Vector((0, 0, height))), (L, 0.065, 0.045), mat="mn2_titanium_satin", bucket="frame", rot=(0, 0, yaw))
            self.add_box(tuple(mid + Vector((0, 0, 0.08))), (L, 0.045, 0.14), mat="mn2_titanium_dark", bucket="frame", rot=(0, 0, yaw))
            if led_mat:
                self.add_box(tuple(mid + Vector((0, 0, height - 0.036))), (L - 0.08, 0.025, 0.022), mat=led_mat, bucket="raw", rot=(0, 0, yaw))
            if glass:
                self.add_box(tuple(mid + Vector((0, 0, height * 0.54))), (L - 0.08, 0.022, height * 0.72), mat="mn2_glass_bridge", bucket="raw", rot=(0, 0, yaw))
            else:
                self.add_cyl(tuple(a + Vector((0, 0, height * 0.52))), tuple(b + Vector((0, 0, height * 0.52))), 0.020, 0.020, mat="mn2_industrial_ochre", bucket="frame", segs=8)
            n_posts = max(2, int(math.ceil(L / 1.8)) + 1)
            for k in range(n_posts):
                if i > 0 and k == 0:
                    continue
                p = a.lerp(b, k / (n_posts - 1))
                self.add_box(tuple(p + Vector((0, 0, height * 0.5))), (0.065, 0.065, height), mat="mn2_titanium_dark", bucket="frame", rot=(0, 0, yaw))

    def add_stencil_text(
        self,
        text: str,
        center: tuple[float, float, float],
        pixel_size: float = 0.22,
        thickness: float = 0.020,
        mat: str = "mn2_industrial_ochre",
        rot_z: float = 0.0,
    ) -> None:
        txt = text.upper()
        total_w = len(txt) * 6 * pixel_size - pixel_size
        total_h = 7 * pixel_size
        cx, cy, cz = center
        rot_m = Matrix.Rotation(rot_z, 4, "Z")
        for ci, ch in enumerate(txt):
            glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == "1":
                        lx = -total_w * 0.5 + (ci * 6 + gx + 0.5) * pixel_size
                        ly = +total_h * 0.5 - (gy + 0.5) * pixel_size
                        v = rot_m @ Vector((lx, ly, 0.0))
                        self.add_box((cx + v.x, cy + v.y, cz + thickness * 0.5), (pixel_size * 0.96, pixel_size * 0.96, thickness), mat=mat, bucket="raw", rot=(0, 0, rot_z))

    def add_sculpted_rock_slab(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z0: float,
        z1: float,
        nx: int = 24,
        ny: int = 5,
        nz: int = 24,
        disp_front: float = 1.25,
        disp_back: float = 0.35,
        disp_side: float = 0.35,
        seed: int = 11,
        scale: float = 0.22,
        mat: str = "mn2_cliff_rock",
        feather_edges: bool = True,
        rot_z: float = 0.0,
        origin_xy: tuple[float, float] = (0.0, 0.0),
    ) -> None:
        """Creates a watertight high-poly sculpted cliff/cavern rock wall slab with dramatic stratification."""
        bm = self._bm("rock")
        xs = np.linspace(x0, x1, nx + 1)
        ys = np.linspace(y0, y1, ny + 1)
        zs = np.linspace(z0, z1, nz + 1)
        vmap: dict[tuple[int, int, int], bmesh.types.BMVert] = {}

        def get_v(ix: int, iy: int, iz: int) -> bmesh.types.BMVert:
            key = (ix, iy, iz)
            v = vmap.get(key)
            if v is None:
                v = bm.verts.new(Vector((float(xs[ix]), float(ys[iy]), float(zs[iz]))))
                vmap[key] = v
            return v

        faces = []
        for ix in range(nx):
            for iz in range(nz):
                faces.append(bm.faces.new([get_v(ix, 0, iz), get_v(ix + 1, 0, iz), get_v(ix + 1, 0, iz + 1), get_v(ix, 0, iz + 1)]))
                faces.append(bm.faces.new([get_v(ix + 1, ny, iz), get_v(ix, ny, iz), get_v(ix, ny, iz + 1), get_v(ix + 1, ny, iz + 1)]))
        for ix in range(nx):
            for iy in range(ny):
                faces.append(bm.faces.new([get_v(ix, iy + 1, 0), get_v(ix + 1, iy + 1, 0), get_v(ix + 1, iy, 0), get_v(ix, iy, 0)]))
                faces.append(bm.faces.new([get_v(ix, iy, nz), get_v(ix + 1, iy, nz), get_v(ix + 1, iy + 1, nz), get_v(ix, iy + 1, nz)]))
        for iy in range(ny):
            for iz in range(nz):
                faces.append(bm.faces.new([get_v(0, iy + 1, iz), get_v(0, iy, iz), get_v(0, iy, iz + 1), get_v(0, iy + 1, iz + 1)]))
                faces.append(bm.faces.new([get_v(nx, iy, iz), get_v(nx, iy + 1, iz), get_v(nx, iy + 1, iz + 1), get_v(nx, iy, iz + 1)]))

        keys = list(vmap.keys())
        verts = [vmap[k] for k in keys]
        pts = np.array([[v.co.x, v.co.y, v.co.z] for v in verts], dtype=np.float64)
        nv_arr = eval_rock_noise(pts, seed=seed, scale=scale)
        ns_arr = eval_rock_noise(pts + 17.3, seed=seed + 7, scale=scale * 1.15)
        rot_m = Matrix.Rotation(rot_z, 4, "Z")
        ox, oy = origin_xy

        for (ix, iy, iz), v, nv, ns in zip(keys, verts, nv_arr, ns_arr):
            fx, fz = ix / nx, iz / nz
            env = (0.28 + 0.72 * min(1.0, min(fx, 1.0 - fx) * 5.0) * min(1.0, min(fz, 1.0 - fz) * 5.0)) if feather_edges else 1.0
            dx, dy, dz = 0.0, 0.0, 0.0
            if iy == 0:
                dy = -disp_front * (0.42 + 0.58 * float(nv)) * env - 0.25 * (1.0 - fz) * env
                dz = 0.16 * float(ns) * env
            elif iy == ny:
                dy = disp_back * float(nv) * env
            if ix == 0:
                dx = -disp_side * max(0.0, float(ns)) * (0.35 if feather_edges else 1.0)
            elif ix == nx:
                dx = disp_side * max(0.0, float(ns)) * (0.35 if feather_edges else 1.0)
            if iz == nz:
                dz += disp_side * 1.2 * float(nv) * env
            p = Vector((v.co.x + dx, v.co.y + dy, v.co.z + dz))
            if rot_z != 0.0 or ox != 0.0 or oy != 0.0:
                p = (rot_m @ p) + Vector((ox, oy, 0.0))
            v.co = p
        self._tag_faces(faces, mat)

    def add_sculpted_vault_shell(
        self,
        y0: float,
        y1: float,
        half_w: float,
        leg_h: float,
        arch_r: float,
        wall_thick: float = 0.85,
        nu: int = 32,
        nv: int = 16,
        disp_in: float = 0.22,
        disp_out: float = 0.55,
        seed: int = 31,
        mat: str = "mn2_cavern_rock",
        leg_z_start: float = -0.40,
        open_sides: bool = False,
    ) -> None:
        """Builds a thick watertight sculpted rock arch/vault shell (used for tunnels & 16m mega-cavern!)."""
        bm = self._bm("rock")
        prof_pts: list[tuple[float, float]] = []
        prof_nrm: list[tuple[float, float]] = []

        if not open_sides:
            # Left vertical wall -> curved arch -> right vertical wall
            n_leg = max(4, nu // 5)
            n_arc = max(12, nu - 2 * n_leg)
            for i in range(n_leg):
                z = leg_z_start + (leg_h - leg_z_start) * (i / n_leg)
                prof_pts.append((-half_w, z))
                prof_nrm.append((-1.0, 0.0))
            for i in range(n_arc + 1):
                ang = math.pi - (math.pi * i) / n_arc
                prof_pts.append((half_w * math.cos(ang), leg_h + arch_r * math.sin(ang)))
                prof_nrm.append((math.cos(ang), math.sin(ang)))
            for i in range(1, n_leg + 1):
                z = leg_h - (leg_h - leg_z_start) * (i / n_leg)
                prof_pts.append((half_w, z))
                prof_nrm.append((1.0, 0.0))
        else:
            # Pure upper ceiling vault spanning from left shoulder to right shoulder
            for i in range(nu + 1):
                ang = math.pi - (math.pi * i) / nu
                prof_pts.append((half_w * math.cos(ang), leg_h + arch_r * math.sin(ang)))
                prof_nrm.append((math.cos(ang), math.sin(ang)))

        n_p = len(prof_pts)
        ys = np.linspace(y0, y1, nv + 1)
        pts_in = []
        pts_out = []
        for (px, pz), (nx_v, nz_v) in zip(prof_pts, prof_nrm):
            for y in ys:
                pts_in.append((px, float(y), pz))
                pts_out.append((px + nx_v * wall_thick, float(y), pz + nz_v * wall_thick))

        scale = 0.62 if half_w < 4.0 else 0.24
        d_in = eval_rock_noise(np.array(pts_in, dtype=np.float64), seed=seed, scale=scale)
        d_out = eval_rock_noise(np.array(pts_out, dtype=np.float64), seed=seed + 13, scale=scale * 0.8)

        in_v = [[None] * (nv + 1) for _ in range(n_p)]
        out_v = [[None] * (nv + 1) for _ in range(n_p)]
        k = 0
        for ip in range(n_p):
            nx_v, nz_v = prof_nrm[ip]
            for iv in range(nv + 1):
                fy = iv / nv
                # Keep y0/y1 snap seams flush so adjacent bays join seamlessly without cracks
                seam_env = 0.25 + 0.75 * min(1.0, min(fy, 1.0 - fy) * 8.0)
                px, py, pz = pts_in[k]
                # Push rock gently outward (never encroaching into clear titanium arch!)
                off_in = disp_in * (0.35 + 0.65 * max(0.0, float(d_in[k]))) * seam_env
                in_v[ip][iv] = bm.verts.new(Vector((px + nx_v * off_in, py, pz + nz_v * off_in)))

                ox, oy, oz = pts_out[k]
                off_out = disp_out * (0.45 + 0.55 * float(d_out[k]))
                out_v[ip][iv] = bm.verts.new(Vector((ox + nx_v * off_out, oy, oz + nz_v * off_out)))
                k += 1

        faces = []
        for ip in range(n_p - 1):
            for iv in range(nv):
                faces.append(bm.faces.new([in_v[ip][iv], in_v[ip][iv + 1], in_v[ip + 1][iv + 1], in_v[ip + 1][iv]]))
                faces.append(bm.faces.new([out_v[ip][iv], out_v[ip + 1][iv], out_v[ip + 1][iv + 1], out_v[ip][iv + 1]]))
        # End caps at y0 and y1
        for ip in range(n_p - 1):
            faces.append(bm.faces.new([in_v[ip][0], in_v[ip + 1][0], out_v[ip + 1][0], out_v[ip][0]]))
            faces.append(bm.faces.new([in_v[ip + 1][nv], in_v[ip][nv], out_v[ip][nv], out_v[ip + 1][nv]]))
        # Foot/shoulder caps
        for iv in range(nv):
            faces.append(bm.faces.new([in_v[0][iv + 1], in_v[0][iv], out_v[0][iv], out_v[0][iv + 1]]))
            faces.append(bm.faces.new([in_v[-1][iv], in_v[-1][iv + 1], out_v[-1][iv + 1], out_v[-1][iv]]))
        self._tag_faces(faces, mat)

    def _apply_mod(self, obj, mod_type: str, **kwargs) -> None:
        mod = obj.modifiers.new(name=mod_type, type=mod_type)
        for k, v in kwargs.items():
            setattr(mod, k, v)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    def _project_box_uvs_preserve_screens(self, mesh: bpy.types.Mesh) -> None:
        """Box-projects 1m = 1 UV on architectural faces while preserving explicit [0..1] UVs on UI screens & landing pads."""
        bm = bmesh.new()
        bm.from_mesh(mesh)
        uv_layer = bm.loops.layers.uv.verify()
        for f in bm.faces:
            if f.material_index in EXPLICIT_UV_SLOTS:
                continue
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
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

    def add_bolt_row(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        count: int,
        normal: tuple[float, float, float],
        radius: float = 0.045,
        height: float = 0.04,
        mat: str = "mn2_titanium_satin",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        n = Vector(normal).normalized()
        for i in range(count):
            t = 0.5 if count == 1 else i / (count - 1)
            c = v0.lerp(v1, t)
            self.add_cyl(tuple(c), tuple(c + n * height), radius, radius, mat=mat, bucket="fine", segs=6)

    def add_truss_web(
        self,
        a0: tuple[float, float, float],
        a1: tuple[float, float, float],
        b0: tuple[float, float, float],
        b1: tuple[float, float, float],
        bays: int = 6,
        thickness: float = 0.14,
        mat: str = "mn2_titanium_satin",
    ) -> None:
        """Builds a crisp triangulated Warren/X steel truss web between two 3D chord lines."""
        va0, va1 = Vector(a0), Vector(a1)
        vb0, vb1 = Vector(b0), Vector(b1)
        for i in range(bays):
            t0 = i / bays
            t1 = (i + 1) / bays
            pa0, pa1 = va0.lerp(va1, t0), va0.lerp(va1, t1)
            pb0, pb1 = vb0.lerp(vb1, t0), vb0.lerp(vb1, t1)
            self.add_strut(tuple(pa0), tuple(pb1), thickness, thickness, mat=mat, bucket="frame")
            self.add_strut(tuple(pb0), tuple(pa1), thickness, thickness, mat=mat, bucket="frame")
            self.add_strut(tuple(pa0), tuple(pb0), thickness * 0.9, thickness * 0.9, mat="mn2_titanium_dark", bucket="frame")

    def add_pipe_bundle(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        offset_dir: tuple[float, float, float] = (1.0, 0.0, 0.0),
        count: int = 3,
        spacing: float = 0.28,
        radius: float = 0.10,
        mats: tuple[str, ...] = ("mn2_titanium_satin", "mn2_industrial_ochre", "mn2_titanium_dark"),
        clamps: int = 4,
    ) -> None:
        """Runs a multi-pipe industrial conduit bundle with bolted bracket clamps & flange rings."""
        v0, v1 = Vector(p0), Vector(p1)
        od = Vector(offset_dir).normalized()
        for k in range(count):
            frac = k - (count - 1) * 0.5
            off = od * (frac * spacing)
            self.add_cyl(tuple(v0 + off), tuple(v1 + off), radius, radius, mat=mats[k % len(mats)], bucket="frame", segs=10)
        for c in range(clamps):
            t = (c + 0.5) / clamps
            mid = v0.lerp(v1, t)
            span = (count - 1) * spacing + radius * 3.2
            self.add_box(tuple(mid), (span if abs(od.x) > 0.5 else radius * 2.8, span if abs(od.y) > 0.5 else radius * 2.8, span if abs(od.z) > 0.5 else radius * 2.8), mat="mn2_titanium_dark", bucket="fine")

    def add_caged_floodlight(
        self,
        pos: tuple[float, float, float],
        facing: tuple[float, float, float] = (0.0, -1.0, -0.4),
        mat_em: str = "mn2_emissive_warm",
        scale: float = 1.0,
    ) -> None:
        c = Vector(pos)
        n = Vector(facing).normalized()
        q = Vector((0.0, 0.0, 1.0)).rotation_difference(n)
        rx = q @ Vector((1.0, 0.0, 0.0))
        ry = q @ Vector((0.0, 1.0, 0.0))
        self.add_cyl(tuple(c), tuple(c + n * (0.14 * scale)), 0.24 * scale, 0.20 * scale, mat="mn2_titanium_dark", bucket="frame", segs=10)
        self.add_cyl(tuple(c + n * (0.12 * scale)), tuple(c + n * (0.28 * scale)), 0.17 * scale, 0.14 * scale, mat=mat_em, bucket="raw", segs=10)
        self.add_ring(tuple(c + n * (0.29 * scale)), 0.16 * scale, 0.20 * scale, 0.04 * scale, mat="mn2_industrial_ochre", bucket="fine", segs=10)
        for k in range(4):
            ang = k * math.pi * 0.5 + math.pi * 0.25
            off = (rx * math.cos(ang) + ry * math.sin(ang)) * (0.19 * scale)
            self.add_cyl(tuple(c + n * (0.10 * scale) + off), tuple(c + n * (0.30 * scale) + off), 0.015 * scale, 0.015 * scale, mat="mn2_titanium_satin", bucket="fine", segs=6)

    def finish(self, biome: str = "cinder", interior: bool = False) -> tuple[bpy.types.Object, bpy.types.Object | None]:
        bucket_objs = []
        mats = [get_mn2_material(s, biome=biome, interior=interior) for s in MN2_SLOTS]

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

            width, segs, angle = MN2_BUCKETS[kind]
            if width > 0.0:
                self._apply_mod(
                    obj, "BEVEL",
                    width=width, segments=segs, limit_method="ANGLE",
                    angle_limit=math.radians(angle), use_clamp_overlap=True, harden_normals=False,
                )
            obj.data.shade_smooth()
            if kind not in ("rock", "cable"):
                obj.data.set_sharp_from_angle(angle=math.radians(angle if width == 0.0 else max(angle, 44.0)))
                self._apply_mod(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=65, mode="FACE_AREA")
            bucket_objs.append(obj)

        self.buckets.clear()
        if not bucket_objs:
            raise RuntimeError(f"MineV2Builder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()
        vis_obj = bpy.context.view_layer.objects.active
        vis_obj.name = self.name
        vis_obj.data.name = f"SM_{self.name}"
        self._project_box_uvs_preserve_screens(vis_obj.data)

        col_obj = None
        if self.colliders:
            cbm = bmesh.new()
            for cspec in self.colliders:
                cverts = [cbm.verts.new(Vector(p)) for p in cspec["pts"]]
                for fidx in cspec["faces"]:
                    try:
                        cbm.faces.new([cverts[i] for i in fidx])
                    except ValueError:
                        pass
            bmesh.ops.recalc_face_normals(cbm, faces=cbm.faces)
            cmesh = bpy.data.meshes.new(f"UCX_{self.name}")
            cbm.to_mesh(cmesh)
            cbm.free()
            col_obj = bpy.data.objects.new(f"{self.name}_c", cmesh)
            bpy.context.scene.collection.objects.link(col_obj)
        return vis_obj, col_obj


# ===========================================================================
# CATEGORY 1: MONUMENTAL CLIFF-EMBEDDED EXTERIOR & CANTILEVERED MEGA-DECK (8)
# ===========================================================================

def build_cliff_mega_portal_16m(b: MineV2Builder) -> None:
    """Colossal 16m wide x 14m tall rock-cut titanium blast-tunnel mouth with upper command visor."""
    # Flanking sculpted volcanic/canyon cliff rock collars (leaving huge central 10m x 11m opening!)
    b.add_sculpted_rock_slab(-9.8, -5.2, -1.8, 4.4, -6.0, 15.2, nx=18, ny=5, nz=24, disp_front=1.4, seed=101, scale=0.22, mat="mn2_cliff_rock", feather_edges=False)
    b.add_sculpted_rock_slab(5.2, 9.8, -1.8, 4.4, -6.0, 15.2, nx=18, ny=5, nz=24, disp_front=1.4, seed=107, scale=0.22, mat="mn2_cliff_rock", feather_edges=False)
    b.add_sculpted_rock_slab(-9.5, 9.5, -1.2, 4.8, 12.6, 17.0, nx=24, ny=5, nz=10, disp_front=1.35, seed=113, scale=0.22, mat="mn2_cliff_rock", feather_edges=False)

    # Massive brutalist concrete & faceted dark-titanium battered portal piers (-6m foundation skirt!)
    for sx in (-1.0, 1.0):
        b.add_box((sx * 6.4, -0.6, 4.0), (2.8, 5.2, 20.0), mat="mn2_concrete_monolith", bucket="chunky")
        # Angled forward-raking armored titanium blast buttress fin
        b.add_strut((sx * 6.4, -3.4, -5.5), (sx * 5.6, -2.0, 12.8), 1.45, 1.90, mat="mn2_titanium_dark", bucket="chunky")
        b.add_strut((sx * 5.3, -2.8, 0.0), (sx * 4.8, -2.4, 11.2), 0.72, 0.95, mat="mn2_industrial_ochre", bucket="plate")
        # Stacked glowing approach chevron indicator bars flanking the portal mouth!
        for iz in range(5):
            cz = 1.6 + iz * 1.95
            b.add_box((sx * 5.15, -3.28, cz), (0.34, 0.14, 0.78), mat="mn2_emissive_amber" if iz % 2 == 0 else "mn2_emissive_cyan", bucket="raw")
            b.add_box((sx * 5.45, -3.12, cz), (0.85, 0.32, 0.24), mat="mn2_titanium_satin", bucket="frame")

    # Sweeping chamfered octagonal dark-titanium blast-arch ribs (3 deep ribs at Y = -2.2, 0.0, +2.4)
    arch_pts = [(-5.4, 0.0), (-5.4, 7.6), (-3.0, 11.4), (3.0, 11.4), (5.4, 7.6), (5.4, 0.0)]
    for ry in (-2.2, -0.2, 1.8):
        for i in range(len(arch_pts) - 1):
            x0, z0 = arch_pts[i]
            x1, z1 = arch_pts[i + 1]
            b.add_ibeam((x0, ry, z0), (x1, ry, z1), depth=0.92, flange_w=0.68, web_t=0.14, flange_t=0.14, up_hint=(0, 1, 0), mat="mn2_titanium_dark", bucket="chunky")
        # Glowing cyan/amber interior arch rib strip
        b.add_box((0.0, ry - 0.15, 10.92), (5.6, 0.14, 0.14), mat="mn2_emissive_cyan", bucket="raw")

    # Massive overhanging portal brow & cantilevered Traffic-Control Visor Bunker (Z = 11.5..14.4 m)
    b.add_box((0.0, -1.8, 12.6), (13.4, 4.6, 2.4), mat="mn2_titanium_dark", bucket="chunky")
    b.add_box((0.0, -3.7, 13.0), (11.2, 1.4, 1.6), mat="mn2_titanium_satin", bucket="plate")
    # Canted panoramic control visor window glowing warmly over the tunnel mouth
    b.add_box((0.0, -4.35, 13.0), (8.6, 0.18, 0.92), mat="mn2_glass_bridge", bucket="raw", rot=(math.radians(-14), 0, 0))
    b.add_box((0.0, -3.95, 13.0), (8.2, 0.14, 0.72), mat="mn2_emissive_warm", bucket="raw")
    for mx in (-3.0, 0.0, 3.0):
        b.add_box((mx, -4.38, 13.0), (0.22, 0.28, 1.05), mat="mn2_titanium_dark", bucket="frame", rot=(math.radians(-14), 0, 0))
    # Aviation obstruction beacons crowning the visor roof
    for bx in (-5.8, 0.0, 5.8):
        b.add_cyl((bx, -3.6, 13.8), (bx, -3.6, 14.55), 0.14, 0.10, mat="mn2_titanium_dark", bucket="frame", segs=10)
        b.add_cyl((bx, -3.6, 14.55), (bx, -3.6, 14.88), 0.16, 0.14, mat="mn2_emissive_red", bucket="raw", segs=10)

    # Inner armored transition collar (Y = -2..+4) funneling into the 4m pressurized tunnel!
    b.add_box((0.0, 1.0, -0.35), (12.0, 6.4, 0.70), mat="mn2_concrete_monolith", bucket="chunky")
    b.add_box((0.0, 1.0, 0.01), (4.4, 6.2, 0.04), mat="mn2_grate_recessed", bucket="frame")
    for sx in (-1.0, 1.0):
        # Recessed armored blast-door cheek walls tapering smoothly from X=±5.2 to X=±2.4 at Y=+4.0
        b.add_box((sx * 3.8, 3.2, 5.6), (2.9, 1.8, 11.2), mat="mn2_titanium_dark", bucket="chunky")
        b.add_box((sx * 2.35, 3.2, 2.0), (0.45, 1.9, 4.0), mat="mn2_industrial_ochre", bucket="plate")
        # Floor approach LED rail strips leading straight into the tunnel
        b.add_box((sx * 1.95, 0.6, 0.03), (0.14, 6.0, 0.04), mat="mn2_emissive_cyan", bucket="raw")
    # Upper inner bulkhead sealing above the 4.2m tunnel opening at Y = +3.2
    b.add_box((0.0, 3.2, 7.6), (6.0, 1.8, 7.2), mat="mn2_titanium_dark", bucket="chunky")
    b.add_box((0.0, 2.25, 4.35), (5.2, 0.25, 0.45), mat="mn2_industrial_ochre", bucket="plate")
    b.add_box((0.0, 2.15, 4.65), (3.8, 0.14, 0.16), mat="mn2_emissive_amber", bucket="raw")

    # Overhead heavy ore-transfer gantry rail suspended inside the 14m portal crown
    b.add_ibeam((0.0, -3.5, 9.6), (0.0, 3.0, 9.6), depth=0.65, flange_w=0.42, mat="mn2_industrial_ochre", bucket="plate")
    b.add_box((0.0, -2.6, 9.1), (1.8, 1.6, 0.75), mat="mn2_titanium_dark", bucket="plate")
    b.add_box((0.0, -2.6, 8.62), (1.2, 0.8, 0.14), mat="mn2_emissive_warm", bucket="raw")

    # Layered Nanite Subcomponent Detailing: Hydraulic blast-gate rams, pipe bundles, bolted gussets, catwalk & caged floodlights!
    for sx in (-1.0, 1.0):
        b.add_hydraulic_ram((sx * 6.5, -2.6, 1.8), (sx * 5.2, -2.6, 5.2), cyl_r=0.22, rod_r=0.12)
        b.add_hydraulic_ram((sx * 6.5, -2.6, 6.2), (sx * 5.0, -2.6, 9.8), cyl_r=0.22, rod_r=0.12)
        b.add_pipe_bundle((sx * 6.8, -1.2, -4.0), (sx * 6.8, -1.2, 12.2), offset_dir=(0, 1, 0), count=3, spacing=0.38, radius=0.14, clamps=6)
        b.add_bolt_row((sx * 5.6, -3.15, 0.8), (sx * 5.6, -3.15, 11.4), 10, (0, -1, 0), radius=0.06, height=0.05)
        b.add_caged_floodlight((sx * 4.4, -3.6, 11.6), (0.0, -0.8, -0.6), scale=1.4)
        b.add_sagging_hose((sx * 5.4, -2.4, 10.6), (sx * 6.8, -2.2, 6.4), sag=0.85, radius=0.11)
    # Exterior cantilevered maintenance balcony & handrails along the upper command visor!
    b.add_box((0.0, -4.4, 11.95), (12.2, 1.4, 0.24), mat="mn2_grate_recessed", bucket="frame")
    b.add_handrail([(-5.9, -5.0, 12.05), (5.9, -5.0, 12.05)], height=1.05, glass=False, led_mat="mn2_emissive_amber")
    b.add_truss_web((-5.8, -4.6, 11.8), (5.8, -4.6, 11.8), (-5.8, -3.5, 10.8), (5.8, -3.5, 10.8), bays=8, thickness=0.12)

    b.add_collider_box((-6.4, 0.0, 6.0), (3.6, 6.0, 14.0))
    b.add_collider_box((6.4, 0.0, 6.0), (3.6, 6.0, 14.0))
    b.add_collider_box((0.0, 0.0, 12.5), (14.0, 5.0, 3.0))
    b.add_collider_box((0.0, 1.0, -0.35), (12.0, 6.4, 0.70))
    b.add_socket("tunnel_in", (0.0, 4.0, 0.0), (0.0, 1.0, 0.0), "portal")
    b.add_socket("apron_out", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "deck")


def build_cantilever_mega_deck_16m(b: MineV2Builder) -> None:
    """Massive cliff-anchored 16m x 16m steel-and-titanium flight apron on diagonal rock-bolted blast struts."""
    # Main armored flight deck slab (Z = -1.2..0.0)
    b.add_box((0.0, 0.0, -0.55), (16.0, 16.0, 1.10), mat="mn2_titanium_dark", bucket="chunky")
    # Raised lateral armored deck wings + central recessed heavy steel grate track
    for sx in (-1.0, 1.0):
        b.add_box((sx * 5.6, 0.0, -0.04), (4.8, 15.8, 0.12), mat="mn2_concrete_monolith", bucket="plate")
        b.add_box((sx * 7.82, 0.0, 0.38), (0.42, 16.0, 0.86), mat="mn2_titanium_satin", bucket="plate")
        b.add_box((sx * 7.55, 0.0, 0.12), (0.18, 15.6, 0.18), mat="mn2_industrial_ochre", bucket="frame")
        # Glowing cyan/amber holographic approach edge strips along the deck apron!
        for iy in range(-6, 7, 2):
            b.add_box((sx * 3.15, iy * 1.1, 0.03), (0.16, 1.15, 0.05), mat="mn2_emissive_cyan", bucket="raw")
            b.add_box((sx * 7.98, iy * 1.1, 0.52), (0.12, 0.65, 0.14), mat="mn2_emissive_amber", bucket="raw")
    b.add_box((0.0, 0.0, -0.02), (5.8, 15.8, 0.06), mat="mn2_grate_recessed", bucket="frame")

    # Colossal diagonal rock-anchored blast struts & underside truss lattice plunging -13m into cliff!
    for sx in (-6.2, -2.2, 2.2, 6.2):
        # Main diagonal compression mega-strut from front underside (-7.2, -1.1) back into cliff (+7.6, -12.5)
        b.add_strut((sx, -7.2, -1.0), (sx, 7.6, -12.4), 0.92, 1.18, mat="mn2_titanium_dark", bucket="chunky")
        # Secondary diagonal web brace
        b.add_strut((sx, -2.2, -1.0), (sx, 7.6, -7.8), 0.56, 0.68, mat="mn2_titanium_satin", bucket="plate")
        # Cliff anchor concrete/titanium shoe
        b.add_box((sx, 7.8, -12.4), (1.75, 1.60, 2.20), mat="mn2_concrete_monolith", bucket="chunky")
        # Hydraulic blast-shock absorber piston
        b.add_hydraulic_ram((sx, -5.2, -2.6), (sx, -1.5, -1.0), cyl_r=0.22, rod_r=0.12)

    # Transverse underside box-girders tying the 4 mega-struts together
    for gy, gz in ((-6.8, -1.45), (-2.0, -4.8), (2.8, -8.4)):
        b.add_ibeam((-7.6, gy, gz), (7.6, gy, gz), depth=0.95, flange_w=0.62, mat="mn2_titanium_dark", bucket="chunky")
        # Underside abyss navigation beacons
        for sx in (-6.8, 0.0, 6.8):
            b.add_cyl((sx, gy - 0.35, gz - 0.55), (sx, gy - 0.35, gz - 0.85), 0.16, 0.12, mat="mn2_emissive_amber", bucket="raw", segs=10)

    # Perimeter safety blast handrails on East & West edges
    b.add_handrail([(-7.6, -7.8, 0.0), (-7.6, 7.8, 0.0)], height=1.15, glass=True, led_mat="mn2_emissive_amber")
    b.add_handrail([(7.6, -7.8, 0.0), (7.6, 7.8, 0.0)], height=1.15, glass=True, led_mat="mn2_emissive_amber")

    # High-Poly Nanite Subcomponents: Underside triangulated truss webs, slung coolant pipe manifolds, service catwalk & deck bollards!
    for sx in (-6.2, -2.2, 2.2, 6.2):
        b.add_truss_web((sx, -6.8, -1.4), (sx, 6.8, -11.4), (sx, -2.0, -1.2), (sx, 7.2, -7.2), bays=6, thickness=0.16)
        b.add_bolt_row((sx - 0.35, -7.0, -1.1), (sx + 0.35, -7.0, -1.1), 4, (0, -1, 0), radius=0.055, height=0.04)
    b.add_pipe_bundle((-7.2, -7.6, -1.25), (-7.2, 7.6, -1.25), offset_dir=(1, 0, 0), count=3, spacing=0.34, radius=0.12, clamps=6)
    b.add_pipe_bundle((7.2, -7.6, -1.25), (7.2, 7.6, -1.25), offset_dir=(1, 0, 0), count=3, spacing=0.34, radius=0.12, clamps=6)
    for sx in (-6.8, 6.8):
        for by in (-6.0, -2.0, 2.0, 6.0):
            b.add_cyl((sx, by, 0.0), (sx, by, 0.55), 0.18, 0.14, mat="mn2_industrial_ochre", bucket="frame", segs=10)
            b.add_caged_floodlight((sx, by, -1.35), (sx * 0.1, -0.5, -0.8), scale=1.1)

    b.add_collider_box((0.0, 0.0, -0.55), (16.0, 16.0, 1.10))
    b.add_socket("back_portal", (0.0, 8.0, 0.0), (0.0, 1.0, 0.0), "deck")
    b.add_socket("front_pad", (0.0, -8.0, 0.0), (0.0, -1.0, 0.0), "deck")


def build_cliff_scifi_pad_24m(b: MineV2Builder) -> None:
    """Colossal 24m cantilevered sci-fi ore-freighter landing pad (ZERO 'H'!) with exhaust pit & holo guide rails."""
    # Octagonal chamfered 24m outer deck hull (Z = -1.6..0.0)
    r_pad = 12.0
    c_cut = 3.8
    oct_pts = [
        (-r_pad + c_cut, -r_pad), (r_pad - c_cut, -r_pad),
        (r_pad, -r_pad + c_cut), (r_pad, r_pad - c_cut),
        (r_pad - c_cut, r_pad), (-r_pad + c_cut, r_pad),
        (-r_pad, r_pad - c_cut), (-r_pad, -r_pad + c_cut),
    ]
    b.add_prism(oct_pts, -1.65, -0.06, mat="mn2_titanium_dark", bucket="chunky")
    # Faceted chamfered perimeter armor skirt & industrial ochre safety lip
    b.add_prism([(x * 1.02, y * 1.02) for x, y in oct_pts], -1.25, -0.25, mat="mn2_titanium_satin", bucket="plate")

    # Explicit [0..1] UV central 18m x 18m sci-fi tarmac pad surface (make_scifi_pad_material — ZERO 'H'!)
    b.add_uv_quad(
        (-9.0, -9.0, 0.0), (9.0, -9.0, 0.0), (9.0, 9.0, 0.0), (-9.0, 9.0, 0.0),
        mat="mn2_pad_surface", bucket="raw",
    )

    # Recessed central octagonal thruster exhaust pit & steel louver blast deflectors (flush at Z=-0.02..+0.02)
    b.add_ring((0.0, 0.0, -0.10), 2.8, 3.6, 0.24, mat="mn2_titanium_dark", bucket="plate", segs=8)
    b.add_ring((0.0, 0.0, 0.02), 3.45, 3.72, 0.06, mat="mn2_industrial_ochre", bucket="frame", segs=8)
    for k in range(-5, 6):
        lx = k * 0.48
        span = math.sqrt(max(0.1, 2.75 ** 2 - lx ** 2)) * 2.0
        b.add_box((lx, 0.0, -0.06), (0.14, span, 0.14), mat="mn2_titanium_satin", bucket="frame", rot=(0, math.radians(24), 0))
    # Subtle glowing thermal exhaust glow deep inside pit
    b.add_cyl((0.0, 0.0, -0.35), (0.0, 0.0, -0.22), 2.6, 2.6, mat="mn2_emissive_amber", bucket="raw", segs=8)

    # Flush 3D stencil text "PAD 01" (ZERO helicopter 'H'!)
    b.add_stencil_text("PAD 01", (0.0, -10.2, 0.0), pixel_size=0.22, thickness=0.025, mat="mn2_industrial_ochre")

    # Subtle Sleek Holographic Approach Guide Rails flanking East/West landing corridor (thin & refined, ZERO clunky neon cages!)
    for sx in (-1.0, 1.0):
        for py in (-9.6, -4.8, 0.0, 4.8, 9.6):
            # Sleek low-profile aerodynamic dark-titanium approach stanchion
            b.add_box((sx * 10.85, py, 0.42), (0.36, 0.48, 0.84), mat="mn2_titanium_dark", bucket="plate", rot=(0, sx * math.radians(18), 0))
            b.add_box((sx * 10.68, py, 0.88), (0.14, 0.14, 0.16), mat="mn2_emissive_amber", bucket="raw")
        # Razor-thin subtle holographic approach guide filaments (0.045m sleek strips!)
        b.add_box((sx * 10.64, 0.0, 0.68), (0.045, 19.6, 0.055), mat="mn2_emissive_cyan", bucket="raw")
        b.add_box((sx * 10.76, 0.0, 0.34), (0.038, 19.6, 0.038), mat="mn2_emissive_amber", bucket="raw")

    # Corner angled jet-blast deflector shields & floodlight masts
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            ang = math.atan2(-sy, -sx)
            b.add_box((sx * 9.8, sy * 9.8, 0.85), (3.6, 0.36, 1.75), mat="mn2_titanium_satin", bucket="plate", rot=(math.radians(24), 0, ang + math.pi * 0.5))
            # Tall perimeter floodlight beacon pylon
            b.add_cyl((sx * 11.1, sy * 8.4, 0.0), (sx * 11.1, sy * 8.4, 3.8), 0.16, 0.12, mat="mn2_titanium_dark", bucket="frame", segs=10)
            b.add_box((sx * 10.9, sy * 8.4, 3.85), (0.65, 0.85, 0.32), mat="mn2_titanium_satin", bucket="frame")
            b.add_box((sx * 10.72, sy * 8.4, 3.74), (0.45, 0.72, 0.12), mat="mn2_emissive_warm", bucket="raw")
            b.add_cyl((sx * 11.1, sy * 8.4, 4.0), (sx * 11.1, sy * 8.4, 4.35), 0.14, 0.10, mat="mn2_emissive_red", bucket="raw", segs=8)

    # Massive Cantilevered Underside Deep-Truss Support Matrix (Z = -1.6..-14.5 m)
    for sx in (-8.5, -3.2, 3.2, 8.5):
        # Sweeping diagonal cantilever beam angling back toward cliffside (+Y)
        b.add_strut((sx, -10.5, -1.5), (sx, 11.8, -14.2), 1.05, 1.35, mat="mn2_titanium_dark", bucket="chunky")
        b.add_strut((sx, -4.5, -1.5), (sx, 11.8, -8.8), 0.65, 0.78, mat="mn2_titanium_satin", bucket="plate")
        b.add_strut((sx, -10.5, -1.5), (sx, -4.5, -5.2), 0.55, 0.55, mat="mn2_industrial_ochre", bucket="frame")
    # Underside transverse stiffening ring beams + dense triangulated cantilever truss webs & refueling manifolds!
    for gy, gz in ((-9.0, -2.5), (0.0, -7.8), (8.5, -12.4)):
        b.add_ibeam((-10.2, gy, gz), (10.2, gy, gz), depth=1.15, flange_w=0.72, mat="mn2_titanium_dark", bucket="chunky")
    for sx in (-8.5, -3.2, 3.2, 8.5):
        b.add_truss_web((sx, -9.8, -1.8), (sx, 11.2, -13.6), (sx, -4.2, -1.6), (sx, 11.2, -8.4), bays=7, thickness=0.18)
        b.add_hydraulic_ram((sx, -7.8, -3.4), (sx, -4.0, -1.5), cyl_r=0.22, rod_r=0.12)
    b.add_pipe_bundle((-10.6, -8.5, -1.45), (-10.6, 8.5, -1.45), offset_dir=(1, 0, 0), count=3, spacing=0.36, radius=0.13, clamps=6)
    b.add_pipe_bundle((10.6, -8.5, -1.45), (10.6, 8.5, -1.45), offset_dir=(1, 0, 0), count=3, spacing=0.36, radius=0.13, clamps=6)
    for sx in (-1.0, 1.0):
        for py in (-8.0, -4.0, 0.0, 4.0, 8.0):
            b.add_bolt_row((sx * 11.4, py - 0.6, -0.35), (sx * 11.4, py + 0.6, -0.35), 4, (sx, 0, 0), radius=0.055, height=0.05)
    b.add_cyl((0.0, -11.4, -1.8), (0.0, -11.4, -2.4), 0.32, 0.22, mat="mn2_emissive_red", bucket="raw", segs=12)

    b.add_collider_box((0.0, 0.0, -0.82), (24.0, 24.0, 1.65))
    b.add_socket("back_apron", (0.0, 12.0, 0.0), (0.0, 1.0, 0.0), "deck")


def build_cliff_buttress_wall_8m(b: MineV2Builder) -> None:
    """Towering 8m wide x 14m tall battered brutalist concrete & titanium cliff retention megawall (-6m skirt)."""
    # Main battered concrete monolith body (Z = -6.0..+14.0)
    b.add_box((0.0, 1.4, 4.0), (8.0, 3.4, 20.0), mat="mn2_concrete_monolith", bucket="chunky")
    # Forward-sloping armored dark-titanium retention buttress ribs
    for sx in (-3.2, 0.0, 3.2):
        b.add_strut((sx, -1.6, -6.0), (sx, 0.2, 14.0), 1.05, 1.65, mat="mn2_titanium_dark", bucket="chunky")
        b.add_box((sx, -0.75, 4.0), (0.48, 0.45, 14.0), mat="mn2_titanium_satin", bucket="plate")
    # Armored mid-tier exhaust louver banks (2 levels: Z = 3.2 & Z = 9.4)
    for lz in (3.2, 9.4):
        for sx in (-1.6, 1.6):
            b.add_box((sx, -0.45, lz), (2.15, 0.65, 2.55), mat="mn2_titanium_dark", bucket="plate")
            for k in range(6):
                b.add_box((sx, -0.75, lz - 0.95 + k * 0.38), (1.82, 0.26, 0.14), mat="mn2_titanium_satin", bucket="frame", rot=(math.radians(28), 0, 0))
            # Subtle deep-core thermal vent glow inside exhaust bay
            b.add_box((sx, -0.58, lz), (1.72, 0.10, 2.15), mat="mn2_emissive_amber", bucket="raw")
    # Industrial ochre structural crown parapet + catwalk lip + beacons
    b.add_box((0.0, -0.2, 13.8), (8.0, 2.6, 0.75), mat="mn2_industrial_ochre", bucket="plate")
    for bx in (-3.2, 3.2):
        b.add_cyl((bx, -0.9, 14.2), (bx, -0.9, 14.8), 0.12, 0.10, mat="mn2_emissive_red", bucket="raw", segs=8)
    # Sculpted high-res rock embedding collar + exterior maintenance catwalk, vertical cryo-pipe risers & bolted diagonal braces!
    b.add_sculpted_rock_slab(-4.2, 4.2, 2.2, 4.4, -6.0, 14.5, nx=22, ny=4, nz=28, disp_front=0.85, seed=201, scale=0.25, mat="mn2_cliff_rock")
    b.add_box((0.0, -1.15, 6.4), (7.6, 1.35, 0.22), mat="mn2_grate_recessed", bucket="frame")
    b.add_handrail([(-3.7, -1.75, 6.5), (3.7, -1.75, 6.5)], height=1.05, glass=False, led_mat="mn2_emissive_amber")
    b.add_truss_web((-3.2, -1.5, 6.3), (3.2, -1.5, 6.3), (-3.2, -0.5, 4.8), (3.2, -0.5, 4.8), bays=6, thickness=0.11)
    b.add_pipe_bundle((-2.6, -1.05, -5.2), (-2.6, -0.2, 13.4), offset_dir=(1, 0, 0), count=3, spacing=0.26, radius=0.095, clamps=7)
    b.add_pipe_bundle((2.6, -1.05, -5.2), (2.6, -0.2, 13.4), offset_dir=(1, 0, 0), count=3, spacing=0.26, radius=0.095, clamps=7)
    for sx in (-3.2, 0.0, 3.2):
        b.add_bolt_row((sx, -1.2, -3.5), (sx, -0.1, 12.8), 10, (0, -1, 0), radius=0.055, height=0.045)
        b.add_caged_floodlight((sx, -1.55, 6.2), (0, -0.7, -0.7), scale=1.0)

    b.add_collider_box((0.0, 1.0, 4.0), (8.0, 4.0, 20.0))
    b.add_socket("left", (-4.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall")
    b.add_socket("right", (4.0, 0.0, 0.0), (1.0, 0.0, 0.0), "wall")


def build_magrail_ore_tube_12m(b: MineV2Builder) -> None:
    """Sleek elevated 12m electromagnetic ore-haulage tube on braced canyon piers with glowing induction rings."""
    # Main chamfered octagonal armored titanium ore-conduit spanning X in [-6.0, +6.0] at Z = 4.2 m
    tube_z = 4.2
    b.add_cyl((-6.0, 0.0, tube_z), (6.0, 0.0, tube_z), 1.32, 1.32, mat="mn2_titanium_dark", bucket="plate", segs=8)
    # Top & bottom armored spine rails
    b.add_box((0.0, 0.0, tube_z + 1.38), (12.0, 0.88, 0.34), mat="mn2_titanium_satin", bucket="plate")
    b.add_box((0.0, 0.0, tube_z - 1.38), (12.0, 1.25, 0.42), mat="mn2_industrial_ochre", bucket="plate")
    # Recessed transparent viewport slit along front & back showing glowing mag-rail track inside!
    for sy in (-1.0, 1.0):
        b.add_box((0.0, sy * 1.26, tube_z), (11.6, 0.10, 0.48), mat="mn2_glass_bridge", bucket="raw")
        b.add_box((0.0, sy * 1.12, tube_z), (11.6, 0.08, 0.16), mat="mn2_emissive_cyan", bucket="raw")

    # Heavy Armored Structural Rib Collars & Subtle Thin Recessed Induction Slits (breaks bright-ring repetition!)
    for ix in (-2, 0, 2):
        rx = ix * 2.4
        b.add_ring((rx, 0.0, tube_z), 1.30, 1.68, 0.56, mat="mn2_titanium_dark", bucket="plate", segs=12, rot=(0, math.pi * 0.5, 0))
        b.add_ring((rx, 0.0, tube_z), 1.44, 1.72, 0.16, mat="mn2_titanium_satin", bucket="frame", segs=12, rot=(0, math.pi * 0.5, 0))
        b.add_ring((rx, 0.0, tube_z), 1.66, 1.73, 0.055, mat="mn2_emissive_cyan" if ix == 0 else "mn2_emissive_amber", bucket="raw", segs=12, rot=(0, math.pi * 0.5, 0))
    # Parallel heavy exterior slurry & cryo-coolant pipes slung beneath the mag-rail conduit!
    for py, pr, pmat in ((-1.15, 0.22, "mn2_titanium_satin"), (+1.15, 0.20, "mn2_industrial_ochre")):
        b.add_cyl((-6.0, py, tube_z - 1.15), (6.0, py, tube_z - 1.15), pr, pr, mat=pmat, bucket="plate", segs=10)

    # Underside steel box-truss viaduct girder + twin heavy canyon support piers plunging to Z = -12m!
    b.add_ibeam((-6.0, -0.85, tube_z - 1.78), (6.0, -0.85, tube_z - 1.78), depth=0.52, flange_w=0.34, mat="mn2_titanium_dark", bucket="frame")
    b.add_ibeam((-6.0, +0.85, tube_z - 1.78), (6.0, +0.85, tube_z - 1.78), depth=0.52, flange_w=0.34, mat="mn2_titanium_dark", bucket="frame")
    for px in (-4.4, 4.4):
        # Twin angled A-frame pier legs plunging deep into canyon rock
        b.add_strut((px, -0.9, tube_z - 1.8), (px, -2.6, -12.0), 0.58, 0.68, mat="mn2_titanium_dark", bucket="chunky")
        b.add_strut((px, +0.9, tube_z - 1.8), (px, +2.6, -12.0), 0.58, 0.68, mat="mn2_titanium_dark", bucket="chunky")
        for cz in (-1.0, -5.0, -9.0):
            b.add_strut((px, -1.8, cz), (px, +1.8, cz), 0.34, 0.34, mat="mn2_titanium_satin", bucket="frame")
        b.add_box((px, 0.0, tube_z - 1.78), (1.15, 2.35, 0.68), mat="mn2_concrete_monolith", bucket="chunky")
        # Pier aviation warning light + triangulated pier cross-lattice bracing!
        b.add_truss_web((px, -0.95, tube_z - 2.0), (px, -2.5, -11.5), (px, 0.95, tube_z - 2.0), (px, 2.5, -11.5), bays=6, thickness=0.14)
        b.add_cyl((px, -1.4, tube_z + 1.5), (px, -1.4, tube_z + 1.85), 0.10, 0.08, mat="mn2_emissive_amber", bucket="raw", segs=8)
    # Triangulated underside viaduct box-truss & suspended service walkway + parallel pipe bundle!
    b.add_truss_web((-5.8, -0.85, tube_z - 1.65), (5.8, -0.85, tube_z - 1.65), (-5.8, -0.85, tube_z - 2.85), (5.8, -0.85, tube_z - 2.85), bays=6, thickness=0.11)
    b.add_truss_web((-5.8, +0.85, tube_z - 1.65), (5.8, +0.85, tube_z - 1.65), (-5.8, +0.85, tube_z - 2.85), (5.8, +0.85, tube_z - 2.85), bays=6, thickness=0.11)
    b.add_pipe_bundle((-6.0, 0.0, tube_z - 2.35), (6.0, 0.0, tube_z - 2.35), offset_dir=(0, 1, 0), count=3, spacing=0.34, radius=0.11, clamps=5)

    b.add_collider_box((0.0, 0.0, tube_z), (12.0, 3.4, 3.6))
    b.add_socket("tube_left", (-6.0, 0.0, tube_z), (-1.0, 0.0, 0.0), "magrail")
    b.add_socket("tube_right", (6.0, 0.0, tube_z), (1.0, 0.0, 0.0), "magrail")


def build_cliff_heat_radiator_12m(b: MineV2Builder) -> None:
    """Colossal 12m cantilevered glowing-fin deep-core geothermal heat-rejection radiator array."""
    # Cliff-mounted armored thermal collector bulkhead (Y = 0..+2.8, Z = -3..+7)
    b.add_box((0.0, 1.4, 2.0), (5.2, 2.8, 10.2), mat="mn2_concrete_monolith", bucket="chunky")
    b.add_box((0.0, 0.0, 2.0), (4.4, 0.9, 8.8), mat="mn2_titanium_dark", bucket="plate")
    # Twin colossal structural truss booms cantilevering 11.5m out over the canyon (-Y)!
    for sz in (-0.8, 4.8):
        b.add_ibeam((-1.3, 0.0, sz), (-1.3, -11.4, sz), depth=0.58, flange_w=0.42, mat="mn2_titanium_dark", bucket="plate")
        b.add_ibeam((+1.3, 0.0, sz), (+1.3, -11.4, sz), depth=0.58, flange_w=0.42, mat="mn2_titanium_dark", bucket="plate")
        # High-temp coolant header manifolds
        b.add_cyl((0.0, 0.4, sz), (0.0, -11.2, sz), 0.36, 0.30, mat="mn2_titanium_satin", bucket="plate", segs=14)
    # Heavy diagonal tension braces back to upper cliff anchor
    for sx in (-1.3, 1.3):
        b.add_strut((sx, -9.8, 4.8), (sx, 0.2, 8.8), 0.34, 0.34, mat="mn2_industrial_ochre", bucket="frame")
        b.add_strut((sx, -7.2, -0.8), (sx, 0.2, -4.6), 0.44, 0.44, mat="mn2_titanium_dark", bucket="plate")

    # 12 Parallel Glowing Geothermal Heat-Rejection Fin Vanes spanning between upper & lower booms!
    for i in range(12):
        fy = -1.2 - i * 0.88
        # Armored dark-titanium fin frame
        b.add_box((0.0, fy, 2.0), (3.6, 0.14, 5.2), mat="mn2_titanium_dark", bucket="frame")
        # Glowing incandescent inner thermal-rejection radiator core (blazing orange-red / glacial blue on Hale!)
        b.add_box((0.0, fy, 2.0), (3.15, 0.19, 4.55), mat="mn2_emissive_radiator", bucket="raw")
        # Horizontal cooling stiffener ribs across each fin
        for rz in (0.4, 2.0, 3.6):
            b.add_box((0.0, fy, rz), (3.75, 0.24, 0.14), mat="mn2_titanium_satin", bucket="frame")

    # Tip sensor pylon, triangulated side lattice booms, Bezier cryo-feeder loops & bolted fin clamp brackets!
    for sx in (-1.3, 1.3):
        b.add_truss_web((sx, -0.6, 4.8), (sx, -11.2, 4.8), (sx, -0.6, 5.8), (sx, -11.2, 5.5), bays=7, thickness=0.10)
        b.add_truss_web((sx, -0.6, -0.8), (sx, -11.2, -0.8), (sx, -0.6, -1.8), (sx, -11.2, -1.5), bays=7, thickness=0.10)
        b.add_sagging_hose((sx * 1.15, 0.2, 5.2), (sx * 1.15, -5.6, 4.8), sag=0.65, radius=0.12)
        b.add_sagging_hose((sx * 1.15, -5.6, 4.8), (sx * 1.15, -10.8, 4.8), sag=0.55, radius=0.11)
        b.add_pipe_bundle((sx * 1.7, 0.4, -2.5), (sx * 1.7, 0.4, 6.8), offset_dir=(0, 1, 0), count=3, spacing=0.28, radius=0.11, clamps=5)
    b.add_box((0.0, -11.55, 2.0), (2.9, 0.52, 6.2), mat="mn2_industrial_ochre", bucket="plate")
    b.add_cyl((0.0, -11.6, 5.2), (0.0, -11.6, 5.75), 0.14, 0.10, mat="mn2_emissive_red", bucket="raw", segs=8)

    b.add_collider_box((0.0, -5.0, 2.0), (4.6, 13.5, 9.0))
    b.add_socket("cliff_mount", (0.0, 2.0, 2.0), (0.0, 1.0, 0.0), "wall")


def build_cliff_rock_face_16m(b: MineV2Builder) -> None:
    """Monumental 16m wide x 20m tall high-poly sculpted stratified canyon/volcanic cliff module (-8m skirt)."""
    b.add_sculpted_rock_slab(
        -8.0, 8.0, -2.0, 6.5, -8.0, 20.0,
        nx=42, ny=6, nz=44, disp_front=3.0, disp_back=0.8, disp_side=0.75,
        seed=307, scale=0.14, mat="mn2_cliff_rock", feather_edges=False,
    )
    # Stepped lower talus shelf & angular overhanging crag buttress for rich asymmetric geology
    b.add_sculpted_rock_slab(
        -7.4, 1.8, -4.6, 1.2, -8.0, 9.5,
        nx=22, ny=5, nz=22, disp_front=2.1, disp_back=0.4, disp_side=0.55,
        seed=331, scale=0.19, mat="mn2_cliff_rock", feather_edges=False,
    )
    # Embedded deep-core rock-stabilizer steel anchor pylons & seismic conduit bolted into cliff strata
    for sx in (-4.8, 4.2):
        b.add_cyl((sx, -2.2, -4.0), (sx, -1.6, 14.5), 0.18, 0.16, mat="mn2_titanium_dark", bucket="frame", segs=10)
        for az in (-1.0, 4.0, 9.0, 14.0):
            b.add_box((sx, -2.0, az), (0.72, 0.45, 0.52), mat="mn2_titanium_satin", bucket="frame")
    b.add_collider_box((0.0, 2.0, 6.0), (16.0, 8.0, 26.0))
    b.add_socket("cliff_base", (0.0, 0.0, 0.0), (0.0, -1.0, 0.0), "cliff")


def build_hauler_scale_silhouette(b: MineV2Builder) -> None:
    """Monumental High-Poly Heavy Ore-Transfer Gantry & Pressurized Ship-Loading Umbilical Tower (16m tall!).

    Replaces any simplified ship silhouette with true AAA industrial flight-deck loading machinery
    designed to service our real 192.8k-tri sculpted `ironclad_miner.glb` on the cantilevered pad!
    """
    # Heavy anchored deck plinth & armored cryo-pump housing base (Z = 0.0..2.6m)
    b.add_box((0.0, 0.0, 0.45), (5.4, 8.6, 0.90), mat="mn2_concrete_monolith", bucket="chunky")
    b.add_box((0.0, 0.0, 1.75), (4.2, 6.8, 1.85), mat="mn2_titanium_dark", bucket="chunky")
    for sy in (-2.6, 2.6):
        b.add_cyl((-2.2, sy, 1.85), (2.2, sy, 1.85), 0.46, 0.46, mat="mn2_titanium_satin", bucket="plate", segs=14)
        b.add_box((2.18, sy, 1.85), (0.14, 0.95, 0.18), mat="mn2_emissive_cyan", bucket="raw")

    # Twin Towering Lattice Steel-and-Titanium Gantry Masts rising 14.5m above the flight deck!
    for sy in (-2.9, 2.9):
        for sx in (-1.45, 1.45):
            b.add_ibeam((sx, sy, 0.8), (sx * 0.85, sy, 14.5), depth=0.44, flange_w=0.34, mat="mn2_titanium_dark", bucket="plate")
        # Diagonal cross-bracing up both masts
        for iz in range(5):
            z0 = 1.6 + iz * 2.45
            z1 = z0 + 2.45
            b.add_strut((-1.35, sy, z0), (1.35, sy, z1), 0.16, 0.16, mat="mn2_industrial_ochre", bucket="frame")
            b.add_strut((1.35, sy, z0), (-1.35, sy, z1), 0.16, 0.16, mat="mn2_industrial_ochre", bucket="frame")
            b.add_strut((-1.35, sy, z1), (1.35, sy, z1), 0.18, 0.18, mat="mn2_titanium_satin", bucket="frame")

    # Elevated Operator Control Cab & Observation Platform perched at Z = 9.2m!
    b.add_box((-0.6, 0.0, 9.2), (3.8, 6.8, 0.45), mat="mn2_titanium_dark", bucket="plate")
    b.add_box((-0.6, 0.0, 9.45), (3.4, 6.4, 0.06), mat="mn2_grate_recessed", bucket="frame")
    b.add_box((0.2, 0.0, 10.65), (2.8, 3.6, 2.25), mat="mn2_titanium_dark", bucket="plate")
    b.add_box((-1.25, 0.0, 10.80), (0.12, 2.95, 1.25), mat="mn2_glass_bridge", bucket="raw", rot=(0, math.radians(-14), 0))
    b.add_box((-0.95, 0.0, 10.80), (0.12, 2.55, 0.85), mat="mn2_emissive_warm", bucket="raw")
    b.add_handrail([(-2.4, -3.2, 9.45), (-2.4, 3.2, 9.45)], height=1.08, glass=False, led_mat="mn2_emissive_amber")

    # Colossal Cantilevered Horizontal Ore-Transfer Boom Truss projecting 13.5m out over the docked mining ship (-X)!
    for sy in (-1.35, 1.35):
        b.add_ibeam((2.2, sy, 13.8), (-13.2, sy, 13.8), depth=0.68, flange_w=0.44, mat="mn2_industrial_ochre", bucket="chunky")
        b.add_ibeam((2.2, sy, 12.2), (-12.4, sy, 12.6), depth=0.42, flange_w=0.28, mat="mn2_titanium_dark", bucket="plate")
        for ix in range(6):
            x0 = 1.6 - ix * 2.35
            x1 = x0 - 2.35
            b.add_strut((x0, sy, 13.8), (x1, sy, 12.4), 0.16, 0.16, mat="mn2_titanium_satin", bucket="frame")
            b.add_strut((x0, sy, 12.4), (x1, sy, 13.8), 0.16, 0.16, mat="mn2_titanium_satin", bucket="frame")
        # Heavy tension stay cables from upper crown pinnacle (Z=16.8) down to boom tip
        b.add_cyl((0.0, sy * 1.15, 16.8), (-11.8, sy, 14.1), 0.08, 0.08, mat="mn2_titanium_satin", bucket="cable", segs=8)
    b.add_box((0.0, 0.0, 15.6), (2.2, 6.4, 2.4), mat="mn2_titanium_dark", bucket="chunky")
    for sy in (-2.8, 2.8):
        b.add_cyl((0.0, sy, 16.8), (0.0, sy, 17.6), 0.12, 0.10, mat="mn2_emissive_red", bucket="raw", segs=8)

    # Articulated Telescopic Pressurized Ore-Loading Chute + Dual Cryo-Fuel Umbilical Hoses hanging from boom!
    b.add_box((-8.4, 0.0, 12.6), (2.8, 3.2, 1.15), mat="mn2_titanium_dark", bucket="plate")
    b.add_cyl((-8.4, 0.0, 12.0), (-8.4, 0.0, 7.6), 0.62, 0.48, mat="mn2_titanium_satin", bucket="plate", segs=12)
    b.add_ring((-8.4, 0.0, 8.2), 0.46, 0.72, 0.24, mat="mn2_hazard_orange", bucket="frame", segs=12)
    b.add_ring((-8.4, 0.0, 7.65), 0.42, 0.56, 0.12, mat="mn2_emissive_cyan", bucket="raw", segs=12)
    # Dual drooping braided cryo-fuel umbilical hoses
    b.add_sagging_hose((-1.2, -1.2, 12.2), (-8.4, -0.75, 8.2), sag=1.6, radius=0.14)
    b.add_sagging_hose((-1.2, +1.2, 12.2), (-8.4, +0.75, 8.2), sag=1.6, radius=0.14)
    # High-intensity downward deck floodlight pods under the boom
    for fx in (-4.8, -11.4):
        b.add_box((fx, 0.0, 12.1), (1.15, 1.45, 0.28), mat="mn2_titanium_dark", bucket="frame")
        b.add_box((fx, 0.0, 11.94), (0.92, 1.18, 0.08), mat="mn2_emissive_warm", bucket="raw")

    b.add_collider_box((0.0, 0.0, 7.2), (5.4, 8.6, 14.4))
    b.add_collider_box((-6.0, 0.0, 13.0), (14.0, 3.4, 2.2))
    b.add_socket("deck_base", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "prop")


# ===========================================================================
# CATEGORY 2: HIGH-CONCEPT EXCAVATION TUNNELS & 16m PLASMA-BORE CAVERN (12)
# ===========================================================================

def _add_chamfered_titanium_tunnel_rib(b: MineV2Builder, y_pos: float, half_w: float = 2.28, leg_h: float = 2.45, crown_z: float = 4.05, rot_z: float = 0.0) -> None:
    """Sleek high-concept chamfered dark-titanium & satin rib arch bolted directly into rock (ZERO wood!)."""
    rm = Matrix.Rotation(rot_z, 4, "Z")

    def xf(x: float, y: float, z: float) -> tuple[float, float, float]:
        v = rm @ Vector((x, y, 0.0))
        return (v.x, v.y, z)

    y_hint = tuple(rm @ Vector((0.0, 1.0, 0.0)))
    # Chamfered octagonal high-concept rib profile (wide navigable 4.2m interior!)
    pts = [
        (-half_w, 0.0), (-half_w, leg_h), (-half_w * 0.62, crown_z - 0.35),
        (0.0, crown_z),
        (half_w * 0.62, crown_z - 0.35), (half_w, leg_h), (half_w, 0.0),
    ]
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        b.add_ibeam(xf(x0, y_pos, z0), xf(x1, y_pos, z1), depth=0.34, flange_w=0.28, web_t=0.05, flange_t=0.055, up_hint=y_hint, mat="mn2_titanium_dark", bucket="plate")
        # Inner brushed titanium accent flange collar
        mx, mz = (x0 + x1) * 0.5, (z0 + z1) * 0.5
        b.add_box(xf(mx * 0.94, y_pos, mz * 0.98), (0.14, 0.34, 0.24), mat="mn2_titanium_satin", bucket="frame", rot=(0, 0, rot_z))
    # Heavy bolted base shoes & industrial ochre shoulder gussets
    for sx in (-1.0, 1.0):
        b.add_box(xf(sx * half_w, y_pos, 0.14), (0.48, 0.44, 0.28), mat="mn2_titanium_satin", bucket="frame", rot=(0, 0, rot_z))
        b.add_box(xf(sx * (half_w - 0.10), y_pos, leg_h), (0.36, 0.38, 0.44), mat="mn2_industrial_ochre", bucket="frame", rot=(0, 0, rot_z))
    # Recessed ceiling warm/cyan LED light bar integrated cleanly under crown rib
    b.add_box(xf(0.0, y_pos, crown_z - 0.20), (1.35, 0.16, 0.08), mat="mn2_emissive_warm", bucket="raw", rot=(0, 0, rot_z))


def build_tunnel_titanium_arch_4m(b: MineV2Builder) -> None:
    """High-concept 4m chamfered dark-titanium & sculpted-rock excavation tunnel (ZERO timber planks!)."""
    # Thick watertight (>= 0.65m) sculpted blasted rock shell (open Y = -2..+2)
    b.add_sculpted_vault_shell(-2.0, 2.0, half_w=2.55, leg_h=2.55, arch_r=1.85, wall_thick=0.75, nu=28, nv=14, disp_in=0.16, disp_out=0.40, seed=401, mat="mn2_cavern_rock")

    # Armored watertight subfloor + recessed central utility grate + twin glowing cyan floor guide rails!
    b.add_box((0.0, 0.0, -0.30), (5.6, 4.0, 0.60), mat="mn2_concrete_monolith", bucket="chunky")
    b.add_box((0.0, 0.0, -0.02), (1.85, 4.0, 0.05), mat="mn2_grate_recessed", bucket="frame")
    for sx in (-1.0, 1.0):
        # Sleek angled dark-titanium lower bulkhead kick-panels (keeps rock exposed cleanly above Z = 1.05m!)
        b.add_box((sx * 2.22, 0.0, 0.52), (0.32, 4.0, 1.04), mat="mn2_titanium_dark", bucket="plate")
        b.add_box((sx * 2.02, 0.0, 0.96), (0.14, 3.92, 0.14), mat="mn2_titanium_satin", bucket="frame")
        # Glowing recessed cyan floor guidance strips (high-concept sci-fi!)
        b.add_box((sx * 1.15, 0.0, 0.01), (0.09, 3.96, 0.03), mat="mn2_emissive_cyan", bucket="raw")
        b.add_box((sx * 1.56, 0.0, -0.01), (0.72, 4.0, 0.04), mat="mn2_titanium_dark", bucket="plate")

    # Twin heavy chamfered dark-titanium structural ribs at Y = -1.75 & +1.75
    _add_chamfered_titanium_tunnel_rib(b, -1.75)
    _add_chamfered_titanium_tunnel_rib(b, +1.75)

    # Overhead pressurized plasma/coolant twin heavy pipes & armored cryo-conduit duct
    b.add_cyl((-1.15, -2.0, 3.55), (-1.15, 2.0, 3.55), 0.18, 0.18, mat="mn2_titanium_satin", bucket="plate", segs=12)
    b.add_cyl((-0.72, -2.0, 3.68), (-0.72, 2.0, 3.68), 0.13, 0.13, mat="mn2_industrial_ochre", bucket="plate", segs=12)
    b.add_cyl((+1.10, -2.0, 3.50), (+1.10, 2.0, 3.50), 0.22, 0.22, mat="mn2_titanium_dark", bucket="plate", segs=12)
    # Pipe clamp hangers & wall-mounted amber work-cove strip
    for cy in (-1.0, 1.0):
        b.add_box((-0.94, cy, 3.62), (0.75, 0.14, 0.34), mat="mn2_titanium_dark", bucket="frame")
        b.add_box((+1.10, cy, 3.50), (0.52, 0.14, 0.52), mat="mn2_titanium_satin", bucket="frame")
    # Recessed side cove accent lighting illuminating the raw blasted rock behind the titanium ribs!
    for sx in (-1.0, 1.0):
        b.add_box((sx * 1.98, 0.0, 1.12), (0.06, 2.8, 0.08), mat="mn2_emissive_amber", bucket="raw")

    b.add_collider_box((0.0, 0.0, -0.30), (5.6, 4.0, 0.60))
    b.add_collider_box((-2.55, 0.0, 2.2), (0.7, 4.0, 4.4))
    b.add_collider_box((2.55, 0.0, 2.2), (0.7, 4.0, 4.4))
    b.add_collider_box((0.0, 0.0, 4.4), (5.6, 4.0, 0.8))
    b.add_socket("south", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "tunnel")
    b.add_socket("north", (0.0, 2.0, 0.0), (0.0, 1.0, 0.0), "tunnel")


def build_tunnel_junction_8m(b: MineV2Builder) -> None:
    """Wide 8m x 8m reinforced octagonal subterranean tunnel hub with overhead signage gantry & blasted rock dome."""
    # Solid watertight armored floor (8m x 8m)
    b.add_box((0.0, 0.0, -0.32), (8.4, 8.4, 0.64), mat="mn2_concrete_monolith", bucket="chunky")
    # Octagonal recessed floor grate hub & intersecting cyan floor guidance lanes
    b.add_ring((0.0, 0.0, 0.0), 0.05, 2.6, 0.04, mat="mn2_grate_recessed", bucket="frame", segs=8)
    b.add_ring((0.0, 0.0, 0.01), 2.55, 2.75, 0.05, mat="mn2_emissive_cyan", bucket="raw", segs=8)
    for sx in (-1.15, 1.15):
        b.add_box((sx, 0.0, 0.01), (0.09, 7.9, 0.03), mat="mn2_emissive_cyan", bucket="raw")
        b.add_box((0.0, sx, 0.01), (7.9, 0.09, 0.03), mat="mn2_emissive_cyan", bucket="raw")

    # 4 Massive Corner Armored Titanium Blast-Buttress Columns (leaving 4 wide 4.4m portals N/S/E/W!)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.add_box((sx * 3.15, sy * 3.15, 2.45), (1.9, 1.9, 5.2), mat="mn2_titanium_dark", bucket="chunky")
            b.add_box((sx * 2.55, sy * 2.55, 2.35), (0.72, 0.72, 4.7), mat="mn2_titanium_satin", bucket="plate", rot=(0, 0, math.pi * 0.25))
            b.add_box((sx * 2.28, sy * 2.28, 1.95), (0.14, 0.14, 2.4), mat="mn2_emissive_amber", bucket="raw", rot=(0, 0, math.pi * 0.25))
            # Outer rock jacket sealing corners
            b.add_sculpted_rock_slab(
                sx * 3.2 - 1.2, sx * 3.2 + 1.2, sy * 3.2 - 1.2, sy * 3.2 + 1.2, -0.4, 5.8,
                nx=6, ny=4, nz=10, disp_front=0.35, seed=420 + int((sx + 2) * 3 + sy), scale=0.45, mat="mn2_cavern_rock",
            )

    # 4 Portal Header Beams + Overhead Radial Titanium Ceiling Truss Dome + Blasted Rock Cap
    for ang in (0.0, math.pi * 0.5, math.pi, -math.pi * 0.5):
        rm = Matrix.Rotation(ang, 4, "Z")
        p_hdr = rm @ Vector((0.0, 3.85, 4.15))
        b.add_box(tuple(p_hdr), (4.6, 0.55, 0.55), mat="mn2_titanium_dark", bucket="plate", rot=(0, 0, ang))
        b.add_ibeam(tuple(rm @ Vector((-2.4, 2.4, 4.2))), tuple(rm @ Vector((0.0, 0.0, 4.95))), depth=0.32, flange_w=0.24, mat="mn2_titanium_satin", bucket="plate")

    # Central Suspended Octagonal Directional Signage & Telemetry Gantry Ring (Z = 3.55..4.10m — clears 3.4m headroom!)
    b.add_ring((0.0, 0.0, 3.85), 1.45, 1.85, 0.52, mat="mn2_titanium_dark", bucket="plate", segs=8)
    b.add_ring((0.0, 0.0, 3.60), 1.52, 1.78, 0.10, mat="mn2_emissive_warm", bucket="raw", segs=8)
    for ang in (0.0, math.pi * 0.5, math.pi, -math.pi * 0.5):
        rm = Matrix.Rotation(ang, 4, "Z")
        p_sign = rm @ Vector((0.0, -1.88, 3.85))
        b.add_box(tuple(p_sign), (1.15, 0.08, 0.34), mat="mn2_industrial_ochre", bucket="frame", rot=(0, 0, ang))
        b.add_box(tuple(rm @ Vector((0.0, -1.94, 3.85))), (0.85, 0.04, 0.14), mat="mn2_emissive_cyan", bucket="raw", rot=(0, 0, ang))

    # Watertight sculpted rock ceiling dome sealing the entire 8m x 8m hub above Z = 4.9m
    b.add_sculpted_rock_slab(-4.6, 4.6, -4.6, 4.6, 4.85, 6.4, nx=16, ny=16, nz=4, disp_front=0.3, disp_back=0.3, seed=445, scale=0.35, mat="mn2_cavern_rock")

    b.add_collider_box((0.0, 0.0, -0.32), (8.4, 8.4, 0.64))
    b.add_collider_box((0.0, 0.0, 5.4), (8.4, 8.4, 1.2))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.add_collider_box((sx * 3.15, sy * 3.15, 2.45), (1.9, 1.9, 5.2))
    b.add_socket("south", (0.0, -4.0, 0.0), (0.0, -1.0, 0.0), "tunnel")
    b.add_socket("north", (0.0, 4.0, 0.0), (0.0, 1.0, 0.0), "tunnel")
    b.add_socket("west", (-4.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "tunnel")
    b.add_socket("east", (4.0, 0.0, 0.0), (1.0, 0.0, 0.0), "tunnel")


def build_tunnel_blast_bulkhead_4m(b: MineV2Builder) -> None:
    """Massive chamfered octagonal hydraulic mine pressure door in navigable OPEN position (2.8m x 3.1m clear!)."""
    # Watertight sculpted rock collar around the 4m bulkhead bay
    b.add_sculpted_vault_shell(-2.0, 2.0, half_w=2.55, leg_h=2.55, arch_r=1.85, wall_thick=0.75, nu=26, nv=12, disp_in=0.14, disp_out=0.35, seed=461, mat="mn2_cavern_rock")
    b.add_box((0.0, 0.0, -0.30), (5.6, 4.0, 0.60), mat="mn2_concrete_monolith", bucket="chunky")
    b.add_box((0.0, 0.0, -0.01), (2.75, 4.0, 0.05), mat="mn2_grate_recessed", bucket="frame")

    # Massive 0.85m-thick Armored Titanium & Ochre Bulkhead Wall Frame (clear opening X in [-1.42, +1.42], Z in [0.0, 3.12]!)
    for sx in (-1.0, 1.0):
        b.add_box((sx * 2.05, 0.0, 2.15), (1.22, 0.92, 4.30), mat="mn2_titanium_dark", bucket="chunky")
        # Angled octagonal corner gussets framing the doorway cleanly (keeping 2.8m x 3.1m clear!)
        b.add_box((sx * 1.48, 0.0, 3.18), (0.55, 0.98, 0.55), mat="mn2_industrial_ochre", bucket="plate", rot=(0, sx * math.radians(45), 0))
        # Retracted heavy armored blast-door leaf visible tucked into pocket!
        b.add_box((sx * 1.62, 0.0, 1.55), (0.36, 0.34, 3.05), mat="mn2_titanium_satin", bucket="plate")
        b.add_box((sx * 1.44, 0.0, 1.55), (0.08, 0.38, 2.80), mat="mn2_hazard_orange", bucket="frame")
        # Twin heavy hydraulic actuator rams driving the blast leaves
        for rz in (0.85, 2.45):
            b.add_hydraulic_ram((sx * 2.38, -0.56, rz), (sx * 1.52, -0.56, rz), cyl_r=0.09, rod_r=0.05)
            b.add_hydraulic_ram((sx * 2.38, +0.56, rz), (sx * 1.52, +0.56, rz), cyl_r=0.09, rod_r=0.05)
        # Biometric telemetry keypad panel on front/back faces with crisp bore_telemetry_ui screen!
        for sy in (-1.0, 1.0):
            b.add_box((sx * 1.85, sy * 0.52, 1.38), (0.48, 0.14, 0.64), mat="mn2_titanium_satin", bucket="frame")
            if sy < 0:
                b.add_uv_quad(
                    (sx * 1.85 - 0.18, -0.60, 1.18), (sx * 1.85 + 0.18, -0.60, 1.18),
                    (sx * 1.85 + 0.18, -0.60, 1.58), (sx * 1.85 - 0.18, -0.60, 1.58),
                    mat="mn2_ui_telemetry", bucket="screen",
                )
            else:
                b.add_uv_quad(
                    (sx * 1.85 + 0.18, 0.60, 1.18), (sx * 1.85 - 0.18, 0.60, 1.18),
                    (sx * 1.85 - 0.18, 0.60, 1.58), (sx * 1.85 + 0.18, 0.60, 1.58),
                    mat="mn2_ui_telemetry", bucket="screen",
                )
            # Green pressurized clearance indicator & amber overhead clearance strobe
            b.add_box((sx * 1.85, sy * 0.58, 1.76), (0.34, 0.08, 0.10), mat="mn2_emissive_green", bucket="raw")
            b.add_cyl((sx * 1.45, sy * 0.54, 3.42), (sx * 1.45, sy * 0.54, 3.62), 0.09, 0.08, mat="mn2_emissive_amber", bucket="raw", segs=10)

    # Heavy Armored Lintel Bulkhead above doorway (Z = 3.16..4.45m)
    b.add_box((0.0, 0.0, 3.80), (5.2, 0.92, 1.28), mat="mn2_titanium_dark", bucket="chunky")
    for sy in (-0.48, 0.48):
        b.add_box((0.0, sy, 3.28), (2.7, 0.10, 0.18), mat="mn2_industrial_ochre", bucket="frame")
        b.add_box((0.0, sy * 1.04, 3.48), (1.9, 0.06, 0.08), mat="mn2_emissive_cyan", bucket="raw")

    b.add_collider_box((0.0, 0.0, -0.30), (5.6, 4.0, 0.60))
    b.add_collider_box((-2.05, 0.0, 2.15), (1.22, 0.92, 4.30))
    b.add_collider_box((2.05, 0.0, 2.15), (1.22, 0.92, 4.30))
    b.add_collider_box((0.0, 0.0, 3.80), (5.2, 0.92, 1.28))
    b.add_socket("south", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "tunnel")
    b.add_socket("north", (0.0, 2.0, 0.0), (0.0, 1.0, 0.0), "tunnel")


def build_cavern_mega_rib_16m(b: MineV2Builder) -> None:
    """SOARING 16m wide x 16m tall curved/faceted dark-titanium vault rib arch bolted into sculpted cave rock!"""
    # Thick watertight high-poly sculpted cavern ceiling rock vault (X in [-10.2, +10.2], Z = 9.2..18.2m!)
    b.add_sculpted_vault_shell(
        -2.0, 2.0, half_w=9.8, leg_h=9.6, arch_r=7.2, wall_thick=1.6,
        nu=48, nv=14, disp_in=0.48, disp_out=0.85, seed=503, mat="mn2_cavern_rock", open_sides=True,
    )

    # Sweeping Monumental Dark-Titanium Faceted Vault Rib Arch (X = ±9.4, rising to Z = 16.2m!)
    arch_pts = [
        (-9.5, 0.0), (-9.5, 9.4), (-7.8, 13.0), (-4.4, 15.4),
        (0.0, 16.2),
        (4.4, 15.4), (7.8, 13.0), (9.5, 9.4), (9.5, 0.0),
    ]
    for i in range(len(arch_pts) - 1):
        x0, z0 = arch_pts[i]
        x1, z1 = arch_pts[i + 1]
        b.add_ibeam((x0, 0.0, z0), (x1, 0.0, z1), depth=1.15, flange_w=0.86, web_t=0.16, flange_t=0.16, up_hint=(0, 1, 0), mat="mn2_titanium_dark", bucket="chunky")
        # Satin titanium bolted joint gusset plates & glowing architectural accent nodes
        b.add_box((x1, 0.0, z1), (0.82, 1.02, 0.82), mat="mn2_titanium_satin", bucket="plate")
        if 1 <= i <= 6:
            mx, mz = (x0 + x1) * 0.5, (z0 + z1) * 0.5
            # Rock-anchor stabilization struts pinned outward into the jagged cave roof
            nx, nz = mx / max(1.0, math.hypot(mx, mz - 9.0)), (mz - 9.0) / max(1.0, math.hypot(mx, mz - 9.0))
            b.add_cyl((mx, 0.0, mz), (mx + nx * 1.4, 0.0, mz + nz * 1.4), 0.16, 0.16, mat="mn2_titanium_satin", bucket="frame", segs=10)

    # Longitudinal Roof Purlins connecting across the 4.0m bay (Y = -2..+2)
    for px, pz in ((-7.8, 13.0), (-4.4, 15.4), (0.0, 16.2), (4.4, 15.4), (7.8, 13.0)):
        b.add_ibeam((px, -2.0, pz), (px, 2.0, pz), depth=0.58, flange_w=0.38, mat="mn2_titanium_dark", bucket="plate")

    # Heavy Cantilevered Overhead Bridge-Crane Running Rails at Z = 12.2m (X = ±8.2m)!
    for sx in (-1.0, 1.0):
        # Bracket corbel anchored onto the vertical mega-rib column
        b.add_box((sx * 8.65, 0.0, 11.75), (1.65, 0.92, 0.85), mat="mn2_industrial_ochre", bucket="plate")
        b.add_strut((sx * 9.3, 0.0, 10.2), (sx * 8.15, 0.0, 11.65), 0.42, 0.48, mat="mn2_titanium_dark", bucket="plate")
        # Continuous crane rail girder running Y = -2.0..+2.0
        b.add_ibeam((sx * 8.15, -2.0, 12.15), (sx * 8.15, 2.0, 12.15), depth=0.52, flange_w=0.38, mat="mn2_titanium_satin", bucket="plate")
        # Glowing amber crane-rail safety strip
        b.add_box((sx * 7.88, 0.0, 12.15), (0.08, 3.8, 0.12), mat="mn2_emissive_amber", bucket="raw")
        # Vertical column glowing cyan telemetry strip
        b.add_box((sx * 8.85, 0.0, 5.2), (0.14, 0.22, 6.4), mat="mn2_emissive_cyan", bucket="raw")

    # Suspended High-Intensity Cavern Floodlight Pods + Overhead Cryo/Plasma Pipe Bundles & Bolted Rib Splice Gussets!
    for fx in (-3.6, 3.6):
        b.add_cyl((fx, 0.0, 15.4), (fx, 0.0, 14.3), 0.10, 0.10, mat="mn2_titanium_dark", bucket="frame", segs=8)
        b.add_box((fx, 0.0, 14.18), (1.65, 0.85, 0.34), mat="mn2_titanium_satin", bucket="plate")
        b.add_box((fx, 0.0, 13.98), (1.42, 0.66, 0.10), mat="mn2_emissive_warm", bucket="raw")
        b.add_caged_floodlight((fx, -0.55, 14.0), (0, -0.4, -0.9), scale=1.2)
    b.add_pipe_bundle((-6.6, -2.0, 13.5), (-6.6, 2.0, 13.5), offset_dir=(1, 0, 0), count=3, spacing=0.32, radius=0.12, clamps=3)
    b.add_pipe_bundle((6.6, -2.0, 13.5), (6.6, 2.0, 13.5), offset_dir=(1, 0, 0), count=3, spacing=0.32, radius=0.12, clamps=3)
    for sx in (-1.0, 1.0):
        b.add_bolt_row((sx * 9.0, -0.45, 1.2), (sx * 9.0, -0.45, 9.2), 8, (-sx, 0, 0), radius=0.06, height=0.05)

    b.add_collider_box((0.0, 0.0, 16.5), (20.0, 4.0, 1.8))
    b.add_collider_box((-9.5, 0.0, 6.0), (1.4, 4.0, 12.0))
    b.add_collider_box((9.5, 0.0, 6.0), (1.4, 4.0, 12.0))
    b.add_socket("south", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "cavern")
    b.add_socket("north", (0.0, 2.0, 0.0), (0.0, 1.0, 0.0), "cavern")


def build_cavern_rock_wall_8m(b: MineV2Builder) -> None:
    """Towering 8m wide x 16m tall high-poly sculpted fractured cavern rock wall laced with laser-stabilizer pylons & risers."""
    # Thick watertight high-poly sculpted rock wall (Z = -1.5..+17.5m, thickness >= 2.2m!)
    b.add_sculpted_rock_slab(
        -4.1, 4.1, 0.0, 2.6, -1.5, 17.5,
        nx=34, ny=5, nz=42, disp_front=1.05, disp_back=0.35, disp_side=0.25,
        seed=523, scale=0.24, mat="mn2_cavern_rock", feather_edges=True,
    )
    # Anchored vertical dark-titanium stabilizer pylons bolted straight into the cavern face
    for sx in (-3.2, 3.2):
        b.add_box((sx, -0.35, 8.0), (0.68, 0.85, 16.0), mat="mn2_titanium_dark", bucket="chunky")
        b.add_box((sx, -0.82, 8.0), (0.28, 0.18, 14.8), mat="mn2_titanium_satin", bucket="frame")
        # Laser-stabilizer emitter nodes at Z = 3.2, 8.4, 13.6
        for nz in (3.2, 8.4, 13.6):
            b.add_box((sx, -0.88, nz), (0.86, 0.44, 0.68), mat="mn2_industrial_ochre", bucket="plate")
            b.add_box((sx, -1.12, nz), (0.56, 0.08, 0.16), mat="mn2_emissive_cyan", bucket="raw")
    # Vertical high-pressure plasma-bore coolant conduit risers running up the rock face
    for rx, rrad, rmat in ((-1.2, 0.24, "mn2_titanium_satin"), (-0.55, 0.16, "mn2_industrial_ochre"), (1.15, 0.22, "mn2_titanium_dark")):
        b.add_cyl((rx, -0.58, -1.0), (rx, -0.58, 16.5), rrad, rrad, mat=rmat, bucket="plate", segs=12)
        for cz in (2.0, 6.0, 10.0, 14.0):
            b.add_box((rx, -0.45, cz), (rrad * 2.8, 0.55, 0.24), mat="mn2_titanium_dark", bucket="frame")
    # Subtle glowing geothermal/mineral fissure seam deep in the cavern rock
    b.add_box((0.45, -0.32, 6.2), (2.2, 0.18, 0.14), mat="mn2_emissive_plasma", bucket="raw", rot=(0, math.radians(18), 0))

    b.add_collider_box((0.0, 1.2, 8.0), (8.0, 2.6, 17.0))
    b.add_socket("left", (-4.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall")
    b.add_socket("right", (4.0, 0.0, 0.0), (1.0, 0.0, 0.0), "wall")


def build_plasma_bore_emitter_rig(b: MineV2Builder) -> None:
    """HERO CENTERPIECE: Monumental suspended multi-ring electromagnetic Plasma-Bore Laser Excavation Array!"""
    # 3 Massive Concentric Octagonal/Circular Accelerator Rings suspended from Z = +2.4 to +12.4m!
    ring_specs = [
        (10.6, 3.4, 4.6, 1.25, "mn2_titanium_dark", "mn2_emissive_cyan"),
        (6.8,  2.8, 4.1, 1.35, "mn2_titanium_satin", "mn2_emissive_amber"),
        (3.2,  2.2, 3.5, 1.45, "mn2_titanium_dark", "mn2_emissive_plasma"),
    ]
    for rz, rin, rout, rh, rmat, emat in ring_specs:
        b.add_ring((0.0, 0.0, rz), rin, rout, rh, mat=rmat, bucket="chunky", segs=16)
        b.add_ring((0.0, 0.0, rz), rin - 0.12, rin + 0.08, rh * 0.55, mat=emat, bucket="raw", segs=16)
        b.add_ring((0.0, 0.0, rz + rh * 0.52), rout - 0.35, rout + 0.14, 0.22, mat="mn2_industrial_ochre", bucket="plate", segs=16)
        # 8 Radial Magnetic Focusing Coil Pods around each ring!
        for k in range(8):
            ang = k * math.pi * 0.25
            ca, sa = math.cos(ang), math.sin(ang)
            b.add_box((ca * (rout + 0.35), sa * (rout + 0.35), rz), (0.95, 0.82, rh * 1.18), mat="mn2_titanium_dark", bucket="plate", rot=(0, 0, ang))
            b.add_box((ca * (rout + 0.84), sa * (rout + 0.84), rz), (0.18, 0.44, rh * 0.62), mat=emat, bucket="raw", rot=(0, 0, ang))
            # Inward focusing nozzle blade aimed at the central plasma laser!
            b.add_box((ca * (rin - 0.32), sa * (rin - 0.32), rz), (0.72, 0.34, 0.55), mat="mn2_titanium_satin", bucket="frame", rot=(0, 0, ang))

    # 4 Towering Articulated Hydraulic Suspension Pylons anchoring the Emitter Array up to the 16m cavern vault!
    for k in range(4):
        ang = k * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        # Vertical mega-spine connecting all 3 rings up to ceiling anchor (Z = 2.4..14.8m)
        b.add_strut((ca * 4.4, sa * 4.4, 2.4), (ca * 4.8, sa * 4.8, 14.6), 0.72, 0.72, mat="mn2_titanium_dark", bucket="chunky")
        b.add_strut((ca * 4.4, sa * 4.4, 11.2), (ca * 7.6, sa * 7.6, 14.6), 0.56, 0.56, mat="mn2_industrial_ochre", bucket="plate")
        # Hydraulic pitch dampers between upper & lower accelerator rings
        b.add_hydraulic_ram((ca * 4.1, sa * 4.1, 3.8), (ca * 4.2, sa * 4.2, 6.2), cyl_r=0.22, rod_r=0.12)
        b.add_hydraulic_ram((ca * 4.2, sa * 4.2, 7.5), (ca * 4.4, sa * 4.4, 10.0), cyl_r=0.22, rod_r=0.12)
        # Sweeping heavy braided cryo-coolant hoses looping between rings
        b.add_sagging_hose((ca * 4.9, sa * 4.9, 10.4), (ca * 4.6, sa * 4.6, 6.8), sag=0.45, radius=0.14)
        b.add_sagging_hose((ca * 4.5, sa * 4.5, 6.4), (ca * 4.0, sa * 4.0, 3.2), sag=0.38, radius=0.12)

    # Upper Plasma Core Generator Cap, Capacitor Crown, Radial Cooling Fins & Bolted Flange Collars (Z = 11.4..14.4m)
    b.add_cyl((0.0, 0.0, 11.4), (0.0, 0.0, 14.2), 2.4, 1.8, mat="mn2_titanium_dark", bucket="chunky", segs=16)
    b.add_cyl((0.0, 0.0, 10.8), (0.0, 0.0, 11.6), 1.65, 1.95, mat="mn2_industrial_ochre", bucket="plate", segs=16)
    for k in range(12):
        ang = k * math.pi / 6.0
        ca, sa = math.cos(ang), math.sin(ang)
        b.add_box((ca * 2.35, sa * 2.35, 12.8), (0.65, 0.14, 2.4), mat="mn2_titanium_satin", bucket="frame", rot=(0, 0, ang))
    for k in range(4):
        ang = k * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        b.add_truss_web((ca * 4.3, sa * 4.3, 3.4), (ca * 4.7, sa * 4.7, 13.8), (ca * 3.5, sa * 3.5, 3.4), (ca * 3.9, sa * 3.9, 13.8), bays=6, thickness=0.11)
        b.add_caged_floodlight((ca * 4.8, sa * 4.8, 10.2), (-ca * 0.5, -sa * 0.5, -0.85), scale=1.1)

    # === BLAZING VERTICAL PLASMA-BORE LASER BEAM (Z = +11.2m plunging straight down to Z = -18.5m!) ===
    # 1. Intense incandescent core laser column
    b.add_cyl((0.0, 0.0, -18.5), (0.0, 0.0, 11.2), 0.56, 0.44, mat="mn2_emissive_plasma", bucket="raw", segs=20)
    # 2. Translucent glowing outer plasma containment sheath (tapered cone flaring toward deep-core impact!)
    b.add_cyl((0.0, 0.0, -18.5), (0.0, 0.0, 11.0), 1.45, 0.92, mat="mn2_emissive_plasma_aura", bucket="raw", segs=24, cap=False)
    # 3. Pulsed plasma-wave energy focus rings along the beam shaft
    for bz in (-12.0, -7.5, -3.5, 0.5, 4.8, 8.6):
        b.add_ring((0.0, 0.0, bz), 0.78, 1.25, 0.24, mat="mn2_emissive_plasma_aura", bucket="raw", segs=20)
    # 4. Blazing deep-core molten impact flare disc deep down in the bore abyss (Z = -17.8m)
    b.add_cyl((0.0, 0.0, -18.2), (0.0, 0.0, -17.6), 3.9, 2.2, mat="mn2_emissive_plasma", bucket="raw", segs=20)

    b.add_collider_box((0.0, 0.0, 7.5), (9.5, 9.5, 11.5))
    b.add_socket("bore_center", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "bore")


def build_bore_shaft_collar_16m(b: MineV2Builder) -> None:
    """Massive 16m x 16m armored floor collar rimming the deep glowing 8.4m vertical excavation abyss!"""
    n_seg = 24
    r_in = 4.35
    # Heavy circular titanium & ochre collar rim
    b.add_ring((0.0, 0.0, -0.56), r_in, 5.45, 1.12, mat="mn2_titanium_dark", bucket="chunky", segs=n_seg)
    b.add_ring((0.0, 0.0, 0.04), r_in, 4.72, 0.14, mat="mn2_industrial_ochre", bucket="plate", segs=n_seg)
    b.add_ring((0.0, 0.0, 0.01), 4.72, 5.45, 0.06, mat="mn2_grate_recessed", bucket="frame", segs=n_seg)
    b.add_ring((0.0, 0.0, 0.12), r_in + 0.04, r_in + 0.18, 0.05, mat="mn2_emissive_amber", bucket="raw", segs=n_seg)

    # Seamless ZERO-Z-FIGHTING 24-sector walkable deck bridging circular collar (r=5.40) cleanly to square 16m x 16m perimeter!
    bm_d = b._bm("chunky")
    in_t, in_b, out_t, out_b = [], [], [], []
    for s in range(n_seg):
        ang = 2.0 * math.pi * s / n_seg
        ca, sa = math.cos(ang), math.sin(ang)
        # Project ray onto ±8.0m square outer boundary
        scale_sq = 8.0 / max(abs(ca), abs(sa), 1e-4)
        ox, oy = ca * scale_sq, sa * scale_sq
        ix, iy = ca * 5.40, sa * 5.40
        in_t.append(bm_d.verts.new(Vector((ix, iy, 0.0))))
        in_b.append(bm_d.verts.new(Vector((ix, iy, -1.10))))
        out_t.append(bm_d.verts.new(Vector((ox, oy, 0.0))))
        out_b.append(bm_d.verts.new(Vector((ox, oy, -1.10))))
    deck_faces = []
    for s in range(n_seg):
        sn = (s + 1) % n_seg
        deck_faces.append(bm_d.faces.new([in_t[s], out_t[s], out_t[sn], in_t[sn]]))
        deck_faces.append(bm_d.faces.new([out_b[s], in_b[s], in_b[sn], out_b[sn]]))
        deck_faces.append(bm_d.faces.new([out_b[s], out_b[sn], out_t[sn], out_t[s]]))
    b._tag_faces(deck_faces, "mn2_concrete_monolith")
    # Crisp flush corner floor utility grates slightly raised (+0.025m) so zero Z-fighting!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.add_box((sx * 6.0, sy * 6.0, 0.015), (2.5, 2.5, 0.03), mat="mn2_titanium_dark", bucket="frame")
            b.add_box((sx * 6.0, sy * 6.0, 0.032), (2.15, 2.15, 0.02), mat="mn2_grate_recessed", bucket="frame")

    # Deep Armored Vertical Bore Shaft Liner plunging from Z = -1.2 down to Z = -18.5m!
    # Segmented armored dark-titanium collar rings + glowing vertical thermal liner ribs + jagged rock walls
    for lz in (-3.2, -6.4, -9.6, -12.8, -16.0):
        b.add_ring((0.0, 0.0, lz), r_in + 0.10, r_in + 1.15, 1.65, mat="mn2_titanium_dark", bucket="chunky", segs=16)
        b.add_ring((0.0, 0.0, lz + 0.90), r_in + 0.05, r_in + 0.25, 0.14, mat="mn2_emissive_amber", bucket="raw", segs=16)
    # Continuous watertight dark rock liner shell enclosing the entire 18m deep bore pit!
    b.add_ring((0.0, 0.0, -9.8), r_in + 0.95, r_in + 2.4, 18.2, mat="mn2_cavern_rock", bucket="rock", segs=20)
    # Glowing molten/plasma floor disc at Z = -18.2m sealing the abyss bottom
    b.add_cyl((0.0, 0.0, -18.6), (0.0, 0.0, -18.1), r_in + 1.4, r_in + 1.4, mat="mn2_emissive_plasma", bucket="raw", segs=16)

    # 4 Radial Plasma-Coolant Injection Manifolds cantilevered over the shaft rim + Safety Perimeter Railings!
    for k in range(4):
        ang = k * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        b.add_box((ca * 5.2, sa * 5.2, 0.65), (2.4, 1.35, 1.30), mat="mn2_titanium_satin", bucket="plate", rot=(0, 0, ang))
        b.add_cyl((ca * 5.4, sa * 5.4, 0.85), (ca * 3.85, sa * 3.85, 0.35), 0.28, 0.22, mat="mn2_industrial_ochre", bucket="plate", segs=12)
        b.add_box((ca * 5.2, sa * 5.2, 1.38), (0.65, 0.65, 0.18), mat="mn2_emissive_cyan", bucket="raw", rot=(0, 0, ang))

    # Circular Glass & Titanium Safety Railing rimming the 4.55m radius pit (with 24 segments)
    rail_pts = [(4.62 * math.cos(2.0 * math.pi * i / 16), 4.62 * math.sin(2.0 * math.pi * i / 16), 0.08) for i in range(17)]
    b.add_handrail(rail_pts, height=1.08, glass=True, led_mat="mn2_emissive_amber")

    b.add_collider_box((-6.5, 0.0, -0.55), (3.0, 16.0, 1.10))
    b.add_collider_box((6.5, 0.0, -0.55), (3.0, 16.0, 1.10))
    b.add_collider_box((0.0, -6.5, -0.55), (10.0, 3.0, 1.10))
    b.add_collider_box((0.0, 6.5, -0.55), (10.0, 3.0, 1.10))
    b.add_socket("center_pit", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "bore")


def build_sky_catwalk_span_8m(b: MineV2Builder) -> None:
    """Dramatic 8m cantilevered perforated-grate steel-and-glass sky-bridge spanning the 16m cavern chasm."""
    # Main walkable deck (X in [-4.0, +4.0], Y in [-1.25, +1.25], Z = 0.0)
    b.add_box((0.0, 0.0, -0.14), (8.0, 2.50, 0.24), mat="mn2_titanium_dark", bucket="plate")
    b.add_box((0.0, 0.0, -0.01), (7.85, 1.82, 0.05), mat="mn2_grate_recessed", bucket="frame")
    # Deep Triangulated Underside Dark-Titanium Box-Truss Girder (Z = -0.24..-1.15m)
    for sy in (-1.12, 1.12):
        b.add_ibeam((-4.0, sy, -0.22), (4.0, sy, -0.22), depth=0.22, flange_w=0.16, mat="mn2_titanium_satin", bucket="frame")
        b.add_ibeam((-3.6, sy, -1.08), (3.6, sy, -1.08), depth=0.18, flange_w=0.14, mat="mn2_titanium_dark", bucket="frame")
        for i in range(4):
            x0 = -3.6 + i * 1.8
            x1 = x0 + 1.8
            b.add_strut((x0, sy, -0.22), (x1, sy, -1.08), 0.09, 0.09, mat="mn2_titanium_dark", bucket="frame")
            b.add_strut((x0, sy, -1.08), (x1, sy, -0.22), 0.09, 0.09, mat="mn2_titanium_dark", bucket="frame")
        # Continuous illuminated industrial safety LED strip along the bridge fascia!
        b.add_box((0.0, sy * 1.07, -0.14), (7.6, 0.05, 0.08), mat="mn2_emissive_cyan", bucket="raw")

    # End mounting collar plates & underside cable tray
    for sx in (-3.92, 3.92):
        b.add_box((sx, 0.0, -0.62), (0.22, 2.55, 1.15), mat="mn2_industrial_ochre", bucket="plate")
    b.add_cyl((-3.9, 0.0, -0.58), (3.9, 0.0, -0.58), 0.09, 0.09, mat="mn2_cable_insulated", bucket="cable", segs=8)

    # Architectural laminated glass & satin titanium balustrades with illuminated amber handrail strips!
    b.add_handrail([(-3.95, -1.16, 0.0), (3.95, -1.16, 0.0)], height=1.10, glass=True, led_mat="mn2_emissive_amber")
    b.add_handrail([(-3.95, +1.16, 0.0), (3.95, +1.16, 0.0)], height=1.10, glass=True, led_mat="mn2_emissive_amber")

    b.add_collider_box((0.0, 0.0, -0.14), (8.0, 2.50, 0.28))
    b.add_socket("west", (-4.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "catwalk")
    b.add_socket("east", (4.0, 0.0, 0.0), (1.0, 0.0, 0.0), "catwalk")


def build_cavern_stair_tower_4m(b: MineV2Builder) -> None:
    """Heavy industrial 4m armored staircase & glazed elevator shaft climbing cleanly 3.6m between cavern decks."""
    # Staircase climbing along +Y from Y = -2.0 (Z = 0.0) to Y = +2.0 (Z = 3.6m) on X in [-1.85, +0.05] (1.9m clear!)
    n_steps = 16
    rise = GRID_H / n_steps
    run = GRID_M / n_steps
    for i in range(n_steps):
        sy = -2.0 + (i + 0.5) * run
        sz = (i + 0.5) * rise
        b.add_box((-0.90, sy, sz), (1.82, run + 0.04, 0.08), mat="mn2_grate_recessed", bucket="frame")
        b.add_box((-0.90, sy - run * 0.48, sz + 0.02), (1.76, 0.03, 0.03), mat="mn2_emissive_amber", bucket="raw")
    # Heavy diagonal titanium stringers supporting the stair flight
    for sx in (-1.82, 0.02):
        b.add_ibeam((sx, -2.0, -0.15), (sx, 2.0, GRID_H - 0.15), depth=0.34, flange_w=0.20, mat="mn2_titanium_dark", bucket="plate")
    b.add_handrail([(-1.78, -2.0, 0.0), (-1.78, 2.0, GRID_H)], height=1.08, glass=True, led_mat="mn2_emissive_cyan")
    b.add_handrail([(0.0, -2.0, 0.0), (0.0, 2.0, GRID_H)], height=1.08, glass=False, led_mat=None)

    # Adjacent Glazed Industrial Vertical Lift Shaft (X in [+0.25, +2.0], Y in [-1.8, +1.8], Z = 0..4.2m)
    for lx in (0.30, 1.95):
        for ly in (-1.75, 1.75):
            b.add_box((lx, ly, 2.1), (0.18, 0.18, 4.2), mat="mn2_titanium_dark", bucket="frame")
    for lz in (0.12, 1.85, 3.60, 4.15):
        b.add_box((1.12, -1.75, lz), (1.75, 0.16, 0.16), mat="mn2_industrial_ochre", bucket="frame")
        b.add_box((1.12, +1.75, lz), (1.75, 0.16, 0.16), mat="mn2_industrial_ochre", bucket="frame")
        b.add_box((1.95, 0.0, lz), (0.16, 3.55, 0.16), mat="mn2_titanium_satin", bucket="frame")
    b.add_box((1.95, 0.0, 2.1), (0.04, 3.35, 3.6), mat="mn2_glass_bridge", bucket="raw")
    # Lift cab parked at mid-level with warm interior glow
    b.add_box((1.12, 0.0, 1.55), (1.42, 1.65, 2.25), mat="mn2_titanium_satin", bucket="plate")
    b.add_box((1.12, 0.0, 2.55), (1.20, 1.35, 0.12), mat="mn2_emissive_warm", bucket="raw")
    b.add_box((1.12, 0.0, 0.35), (1.50, 1.72, 0.18), mat="mn2_emissive_cyan", bucket="raw")

    b.add_collider_box((-0.90, 0.0, 1.8), (1.9, 4.0, 0.5))
    b.add_collider_box((1.12, 0.0, 2.1), (1.8, 3.6, 4.2))
    b.add_socket("stair_bottom", (-0.90, -2.0, 0.0), (0.0, -1.0, 0.0), "stair")
    b.add_socket("stair_top", (-0.90, 2.0, GRID_H), (0.0, 1.0, 0.0), "stair")


def build_control_bridge_overlook_8m(b: MineV2Builder) -> None:
    """Soaring 8m wide cantilevered panoramic canted-glass Deep-Core Bore Operations Control Bridge (>= 0.45m shells!).

    Default orientation: Panoramic canted viewport faces -X (straight out over the 16m Plasma-Bore Cavern!).
    Walkable interior deck: X in [-2.4, +2.6], Y in [-3.6, +3.6], Z = 0.0..3.85m; navigable rear entry at +X!
    """
    # 1. Heavy Cantilevered Floor Deck & Dramatic Diagonal Underside Blast Struts (Z = -3.8..0.0m)
    b.add_box((0.2, 0.0, -0.35), (5.8, 8.0, 0.70), mat="mn2_titanium_dark", bucket="chunky")
    # Raised anti-slip composite interior floor with central recessed utility grate
    b.add_box((0.4, 0.0, -0.02), (4.6, 7.2, 0.08), mat="mn2_titanium_satin", bucket="plate")
    b.add_box((0.8, 0.0, 0.01), (1.2, 6.8, 0.04), mat="mn2_grate_recessed", bucket="frame")
    # Glowing cyan deck edge guidance strip along the panoramic window apron
    b.add_box((-1.85, 0.0, 0.03), (0.10, 7.0, 0.04), mat="mn2_emissive_cyan", bucket="raw")

    # Massive angled underside cantilever support trusses anchoring bridge back into cavern wall (+X)!
    for sy in (-3.2, -1.1, 1.1, 3.2):
        b.add_strut((-2.4, sy, -0.55), (2.9, sy, -3.95), 0.56, 0.72, mat="mn2_titanium_dark", bucket="chunky")
        b.add_strut((-0.8, sy, -0.55), (2.9, sy, -2.55), 0.34, 0.42, mat="mn2_industrial_ochre", bucket="plate")
    b.add_box((-2.55, 0.0, -0.42), (0.48, 8.0, 0.88), mat="mn2_industrial_ochre", bucket="plate")
    b.add_box((-2.82, 0.0, -0.42), (0.08, 7.6, 0.16), mat="mn2_emissive_amber", bucket="raw")

    # 2. Forward Panoramic Canted Armored Glass Viewport (-X face, tilting outward 16 deg from Z=0.95 -> Z=3.75m!)
    # Low angled armored knee-wall apron (Z = 0.0..0.95m)
    b.add_box((-2.42, 0.0, 0.48), (0.46, 8.0, 0.96), mat="mn2_titanium_dark", bucket="chunky")
    b.add_box((-2.14, 0.0, 0.96), (0.36, 7.4, 0.14), mat="mn2_titanium_satin", bucket="plate")
    # Sweeping panoramic canted glass pane (Shadow Ray transparent bypass — crystal-clear view of Plasma Bore!)
    b.add_box((-2.72, 0.0, 2.32), (0.06, 7.2, 2.86), mat="mn2_glass_bridge", bucket="raw", rot=(0, math.radians(-15), 0))
    # Sleek structural canted titanium mullions framing 3 huge panoramic bays
    for my in (-3.68, -1.35, 1.35, 3.68):
        b.add_strut((-2.40, my, 0.88), (-3.12, my, 3.78), 0.24, 0.32, mat="mn2_titanium_dark", bucket="plate")
        b.add_strut((-2.34, my, 0.92), (-3.02, my, 3.72), 0.10, 0.12, mat="mn2_titanium_satin", bucket="frame")

    # 3. Overhanging Armored Command Bridge Roof Slab & Recessed Architectural Ceiling Coves (Z = 3.75..4.45m!)
    b.add_box((-0.1, 0.0, 4.10), (6.6, 8.2, 0.72), mat="mn2_titanium_dark", bucket="chunky")
    b.add_box((-3.32, 0.0, 4.02), (0.42, 8.2, 0.56), mat="mn2_titanium_satin", bucket="plate")
    # Interior ceiling structural titanium ribs + recessed warm-white & cyan light coves!
    for ry in (-3.2, -1.1, 1.1, 3.2):
        b.add_box((0.2, ry, 3.64), (5.4, 0.32, 0.24), mat="mn2_titanium_satin", bucket="plate")
    for ly in (-2.15, 0.0, 2.15):
        b.add_box((0.2, ly, 3.70), (3.8, 0.55, 0.08), mat="mn2_emissive_warm", bucket="raw")
    b.add_box((-1.95, 0.0, 3.68), (0.14, 7.0, 0.08), mat="mn2_emissive_cyan", bucket="raw")

    # 4. Watertight >= 0.48m End Bulkheads (North & South Y = ±3.8m) + Rear Entry Bulkhead (+X = +2.85m, open doorway!)
    for sy in (-1.0, 1.0):
        b.add_box((0.15, sy * 3.82, 1.92), (5.9, 0.52, 3.85), mat="mn2_titanium_dark", bucket="chunky")
        # Architectural horizontal brushed-titanium wall rib & wall-mounted telemetry display with dark bezel!
        b.add_box((0.2, sy * 3.54, 1.05), (4.8, 0.08, 0.14), mat="mn2_titanium_satin", bucket="frame")
        b.add_box((0.8, sy * 3.53, 1.92), (2.0, 0.10, 1.12), mat="mn2_titanium_dark", bucket="frame")
        if sy > 0:
            b.add_uv_quad((-0.12, 3.47, 1.44), (1.72, 3.47, 1.44), (1.72, 3.47, 2.40), (-0.12, 3.47, 2.40), mat="mn2_ui_telemetry", bucket="screen")
        else:
            b.add_uv_quad((1.72, -3.47, 1.44), (-0.12, -3.47, 1.44), (-0.12, -3.47, 2.40), (1.72, -3.47, 2.40), mat="mn2_ui_telemetry", bucket="screen")
    # Rear bulkhead (+X = 2.85) with wide 2.8m x 3.0m navigable doorway centered at Y = 0!
    for sy in (-1.0, 1.0):
        b.add_box((2.85, sy * 2.65, 1.92), (0.50, 2.35, 3.85), mat="mn2_titanium_dark", bucket="chunky")
    b.add_box((2.85, 0.0, 3.45), (0.52, 3.0, 0.85), mat="mn2_titanium_dark", bucket="chunky")
    b.add_box((2.58, 0.0, 3.08), (0.14, 2.8, 0.14), mat="mn2_emissive_green", bucket="raw")

    # Heavy cantilevered underside triangulated truss lattice + roof cooling condensers + exterior service conduits!
    for sy in (-3.2, 3.2):
        b.add_truss_web((-2.2, sy, -0.55), (2.8, sy, -3.75), (-0.7, sy, -0.55), (2.8, sy, -2.35), bays=5, thickness=0.11)
    b.add_pipe_bundle((-1.8, -3.6, 4.55), (2.4, -3.6, 4.55), offset_dir=(0, 1, 0), count=3, spacing=0.28, radius=0.09, clamps=4)
    b.add_pipe_bundle((-1.8, 3.6, 4.55), (2.4, 3.6, 4.55), offset_dir=(0, 1, 0), count=3, spacing=0.28, radius=0.09, clamps=4)
    for ry in (-2.4, 0.0, 2.4):
        b.add_box((0.6, ry, 4.78), (1.8, 1.25, 0.65), mat="mn2_titanium_satin", bucket="plate")
        b.add_caged_floodlight((-3.15, ry, 3.85), (-0.8, 0.0, -0.6), scale=0.95)
    b.add_bolt_row((-2.65, -3.4, -0.42), (-2.65, 3.4, -0.42), 12, (-1, 0, 0), radius=0.045, height=0.04)

    b.add_collider_box((0.2, 0.0, -0.35), (5.8, 8.0, 0.70))
    b.add_collider_box((-0.1, 0.0, 4.10), (6.6, 8.2, 0.72))
    b.add_collider_box((-2.6, 0.0, 1.9), (0.5, 8.0, 3.8))
    b.add_collider_box((0.15, -3.82, 1.92), (5.9, 0.52, 3.85))
    b.add_collider_box((0.15, +3.82, 1.92), (5.9, 0.52, 3.85))
    b.add_socket("rear_door", (3.1, 0.0, 0.0), (1.0, 0.0, 0.0), "door")
    b.add_socket("overlook", (-2.6, 0.0, 1.8), (-1.0, 0.0, 0.0), "view")


def build_bore_console_bank(b: MineV2Builder) -> None:
    """Curved 3.8m multi-screen geological/thermal bore-control workstation (PIL UI + matte composite seats!).

    Default orientation: Operator sits on +X facing -X (out the panoramic control bridge window!).
    """
    # Curved 3-segment dark-titanium console desk (center + 2 angled wings at ±24 deg)
    wing_specs = [
        (0.0,   0.0,   0.0,   1.48),
        (-0.24, -1.28, -0.40, 1.24),
        (-0.24, +1.28, +0.40, 1.24),
    ]
    for wx, wy, yaw, wlen in wing_specs:
        rm = Matrix.Rotation(yaw, 4, "Z")

        def wp(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
            v = rm @ Vector((lx, ly, lz))
            return (wx + v.x, wy + v.y, v.z)

        # Sleek angled pedestal base & dark titanium chassis
        b.add_box(wp(0.0, 0.0, 0.38), (0.76, wlen, 0.76), mat="mn2_titanium_dark", bucket="plate", rot=(0, 0, yaw))
        # Matte composite cantilevered keyboard/tactile control surface (ZERO diamond-plate!)
        b.add_box(wp(0.14, 0.0, 0.80), (0.68, wlen + 0.04, 0.09), mat="mn2_composite_seat", bucket="plate", rot=(0, math.radians(-10), yaw))
        # Backlit tactile control pad inlays & throttle lever
        b.add_box(wp(0.20, 0.0, 0.86), (0.32, wlen * 0.65, 0.03), mat="mn2_titanium_satin", bucket="fine", rot=(0, math.radians(-10), yaw))
        b.add_box(wp(0.24, -wlen * 0.22, 0.88), (0.14, 0.22, 0.02), mat="mn2_emissive_cyan", bucket="raw", rot=(0, math.radians(-10), yaw))
        b.add_box(wp(0.24, +wlen * 0.22, 0.88), (0.14, 0.22, 0.02), mat="mn2_emissive_amber", bucket="raw", rot=(0, math.radians(-10), yaw))

        # Crisp Angled Panoramic Monitor Housing & Explicit [0..1] UV PIL Telemetry Screen (ZERO clipping, ZERO white boxes!)
        b.add_box(wp(-0.24, 0.0, 1.18), (0.09, wlen - 0.06, 0.64), mat="mn2_titanium_dark", bucket="frame", rot=(0, math.radians(-18), yaw))
        b.add_box(wp(-0.22, 0.0, 0.86), (0.14, 0.22, 0.28), mat="mn2_titanium_satin", bucket="frame", rot=(0, 0, yaw))
        # Screen face facing +X (tilted back -18 deg to match bezel exactly, offset +0.06m proud of bezel!)
        sw = (wlen - 0.14) * 0.5
        sh = 0.275
        c18, s18 = math.cos(math.radians(18)), math.sin(math.radians(18))
        p00 = wp(-0.175 + sh * s18, -sw, 1.18 - sh * c18)
        p10 = wp(-0.175 + sh * s18, +sw, 1.18 - sh * c18)
        p11 = wp(-0.175 - sh * s18, +sw, 1.18 + sh * c18)
        p01 = wp(-0.175 - sh * s18, -sw, 1.18 + sh * c18)
        b.add_uv_quad(p00, p10, p11, p01, mat="mn2_ui_telemetry", bucket="screen")

        # Subtle lower toe-kick cyan accent strip
        b.add_box(wp(0.36, 0.0, 0.06), (0.04, wlen * 0.82, 0.04), mat="mn2_emissive_cyan", bucket="raw", rot=(0, 0, yaw))

    # 2 Sculpted Ergonomic Operator Chairs in MATTE DARK COMPOSITE (ZERO diamond-plate!)
    for cy, cyaw in ((-0.78, 0.14), (+0.78, -0.14)):
        cx = 1.05
        rm = Matrix.Rotation(cyaw, 4, "Z")

        def sp(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
            v = rm @ Vector((lx, ly, lz))
            return (cx + v.x, cy + v.y, v.z)

        # 5-star satin titanium base & pneumatic column
        b.add_cyl(sp(0, 0, 0.08), sp(0, 0, 0.44), 0.055, 0.045, mat="mn2_titanium_satin", bucket="frame", segs=10)
        for k in range(5):
            ang = k * 2.0 * math.pi / 5.0
            b.add_strut(sp(0, 0, 0.10), sp(0.32 * math.cos(ang), 0.32 * math.sin(ang), 0.04), 0.045, 0.045, mat="mn2_titanium_dark", bucket="frame")
        # Sculpted matte composite seat pan, contoured high backrest, lumbar bolster & headrest
        b.add_box(sp(0.0, 0.0, 0.48), (0.50, 0.52, 0.10), mat="mn2_composite_seat", bucket="plate", rot=(0, 0, cyaw))
        b.add_box(sp(0.24, 0.0, 0.84), (0.11, 0.48, 0.66), mat="mn2_composite_seat", bucket="plate", rot=(0, math.radians(10), cyaw))
        b.add_box(sp(0.30, 0.0, 1.24), (0.10, 0.30, 0.18), mat="mn2_composite_seat", bucket="plate", rot=(0, math.radians(8), cyaw))
        # Sleek dark titanium outer shell spine & side armrests
        b.add_box(sp(0.31, 0.0, 0.82), (0.04, 0.36, 0.58), mat="mn2_titanium_dark", bucket="frame", rot=(0, math.radians(10), cyaw))
        for sy in (-0.28, 0.28):
            b.add_box(sp(0.04, sy, 0.66), (0.36, 0.06, 0.04), mat="mn2_composite_seat", bucket="frame", rot=(0, 0, cyaw))
            b.add_box(sp(0.14, sy, 0.56), (0.05, 0.04, 0.18), mat="mn2_titanium_satin", bucket="frame", rot=(0, 0, cyaw))

    b.add_collider_box((0.25, 0.0, 0.72), (1.85, 3.85, 1.44))
    b.add_socket("floor_mount", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "prop")


def build_cavern_gantry_crane_16m(b: MineV2Builder) -> None:
    """COLOSSAL 16m-span overhead industrial extraction bridge crane with articulated grapple head & floodlight pods!"""
    # Twin Massive Ochre & Gunmetal Box-Girder Bridge Beams spanning X in [-8.2, +8.2] (rides on Z=12.2m rails!)
    for sy in (-1.05, 1.05):
        b.add_box((0.0, sy, 0.92), (16.4, 0.68, 1.12), mat="mn2_industrial_ochre", bucket="chunky")
        b.add_box((0.0, sy, 1.54), (16.2, 0.78, 0.16), mat="mn2_titanium_dark", bucket="plate")
        b.add_box((0.0, sy, 0.30), (16.2, 0.78, 0.16), mat="mn2_titanium_dark", bucket="plate")
        # Vertical structural stiffening web ribs every 2.0m
        for rx in range(-7, 8, 2):
            b.add_box((float(rx), sy, 0.92), (0.14, 0.78, 1.05), mat="mn2_titanium_dark", bucket="frame")
    # Overhead maintenance catwalk & handrails atop the 16m crane bridge
    b.add_box((0.0, 0.0, 1.58), (15.4, 1.35, 0.08), mat="mn2_grate_recessed", bucket="frame")
    b.add_handrail([(-7.4, -1.48, 1.58), (7.4, -1.48, 1.58)], height=1.0, glass=False, led_mat="mn2_emissive_amber")
    b.add_handrail([(-7.4, +1.48, 1.58), (7.4, +1.48, 1.58)], height=1.0, glass=False, led_mat=None)

    # Heavy End Bogie Rail Carriages riding cleanly on X = ±8.15m rails
    for sx in (-1.0, 1.0):
        b.add_box((sx * 8.15, 0.0, 0.42), (0.88, 3.65, 0.95), mat="mn2_titanium_dark", bucket="chunky")
        for wy in (-1.25, 1.25):
            b.add_cyl((sx * 7.8, wy, 0.08), (sx * 8.5, wy, 0.08), 0.34, 0.34, mat="mn2_titanium_satin", bucket="plate", segs=12)
        b.add_box((sx * 8.15, -1.88, 0.55), (0.34, 0.14, 0.34), mat="mn2_emissive_amber", bucket="raw")

    # Central Heavy Traveling Hoist Trolley & Articulated Multi-Claw Hydraulic Extraction Grapple Head!
    tx = -1.6
    b.add_box((tx, 0.0, 1.25), (3.4, 2.75, 1.05), mat="mn2_titanium_dark", bucket="chunky")
    b.add_cyl((tx, -0.85, 1.45), (tx, 0.85, 1.45), 0.55, 0.55, mat="mn2_titanium_satin", bucket="plate", segs=14)
    # Suspended heavy hoist block & 4 steel hoist cables dropping 3.6m below bridge
    for cx in (-0.85, 0.85):
        for cy in (-0.45, 0.45):
            b.add_cyl((tx + cx, cy, 0.75), (tx + cx * 0.75, cy * 0.75, -2.55), 0.032, 0.032, mat="mn2_titanium_satin", bucket="cable", segs=6)
    # Articulated Hydraulic 4-Claw Extraction Grapple Assembly (Z = -2.4..-4.6m)
    b.add_cyl((tx, 0.0, -2.25), (tx, 0.0, -3.15), 1.05, 0.85, mat="mn2_hazard_orange", bucket="plate", segs=12)
    b.add_ring((tx, 0.0, -2.70), 0.95, 1.18, 0.24, mat="mn2_titanium_dark", bucket="frame", segs=12)
    for k in range(4):
        ang = k * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        # Upper grapple arm flaring outward + lower heavy titanium claw curving inward
        b.add_strut((tx + ca * 0.85, sa * 0.85, -3.0), (tx + ca * 1.55, sa * 1.55, -3.85), 0.24, 0.28, mat="mn2_titanium_dark", bucket="plate")
        b.add_strut((tx + ca * 1.55, sa * 1.55, -3.85), (tx + ca * 0.78, sa * 0.78, -4.65), 0.22, 0.26, mat="mn2_industrial_ochre", bucket="plate")
        b.add_hydraulic_ram((tx + ca * 0.65, sa * 0.65, -2.45), (tx + ca * 1.35, sa * 1.35, -3.55), cyl_r=0.10, rod_r=0.055)

    # Twin Underside High-Intensity Floodlight Pods illuminating the Plasma Bore Cavern below!
    for fx in (-5.2, 4.8):
        b.add_box((fx, 0.0, 0.02), (1.35, 0.95, 0.34), mat="mn2_titanium_dark", bucket="plate")
        b.add_box((fx, 0.0, -0.16), (1.12, 0.76, 0.10), mat="mn2_emissive_warm", bucket="raw")

    b.add_collider_box((0.0, 0.0, 0.92), (16.4, 3.6, 1.6))
    b.add_socket("rail_left", (-8.15, 0.0, 0.0), (-1.0, 0.0, 0.0), "crane")
    b.add_socket("rail_right", (8.15, 0.0, 0.0), (1.0, 0.0, 0.0), "crane")


# ===========================================================================
# CATEGORY 3: HIGH-CONCEPT MINING TECH & STORYTELLING PROPS (8)
# ===========================================================================

def build_mag_ore_capsule(b: MineV2Builder) -> None:
    """Sleek armored hexagonal 3.4m electromagnetic ore-transport pod hovering on a mag-rail docking cradle."""
    # Ground/rail magnetic docking cradle (Z = 0.0..0.52m)
    b.add_box((0.0, 0.0, 0.14), (3.4, 1.65, 0.28), mat="mn2_titanium_dark", bucket="chunky")
    for sx in (-1.15, 1.15):
        b.add_box((sx, 0.0, 0.38), (0.48, 1.55, 0.26), mat="mn2_titanium_satin", bucket="plate")
        b.add_box((sx, 0.0, 0.52), (0.36, 1.15, 0.06), mat="mn2_emissive_cyan", bucket="raw")
    # Hovering Faceted Hexagonal Armored Ore Capsule (Z = 1.28m center — hovers cleanly above cradle!)
    cz = 1.28
    b.add_cyl((-1.55, 0.0, cz), (1.55, 0.0, cz), 0.78, 0.78, mat="mn2_titanium_dark", bucket="plate", segs=6)
    b.add_cyl((-0.95, 0.0, cz), (0.95, 0.0, cz), 0.84, 0.84, mat="mn2_industrial_ochre", bucket="plate", segs=6)
    # Twin glowing electromagnetic containment rings & end pressure airlock cones
    for rx in (-0.98, 0.0, 0.98):
        b.add_ring((rx, 0.0, cz), 0.80, 0.94, 0.18, mat="mn2_titanium_satin", bucket="frame", segs=12, rot=(0, math.pi * 0.5, 0))
        b.add_ring((rx, 0.0, cz), 0.90, 0.98, 0.07, mat="mn2_emissive_cyan" if rx != 0 else "mn2_emissive_amber", bucket="raw", segs=12, rot=(0, math.pi * 0.5, 0))
    for sx in (-1.0, 1.0):
        b.add_cyl((sx * 1.55, 0.0, cz), (sx * 1.92, 0.0, cz), 0.76, 0.42, mat="mn2_titanium_satin", bucket="plate", segs=6)
        b.add_cyl((sx * 1.90, 0.0, cz), (sx * 1.98, 0.0, cz), 0.26, 0.26, mat="mn2_emissive_amber", bucket="raw", segs=10)
    b.add_collider_box((0.0, 0.0, 1.05), (3.8, 1.8, 2.1))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "prop")


def build_laser_cutter_drone(b: MineV2Builder) -> None:
    """Articulated autonomous subterranean laser-excavation crawler/drone with glowing plasma cutter head."""
    # Twin heavy rugged armored crawler track pods
    for sx in (-0.68, 0.68):
        b.add_box((sx, 0.0, 0.28), (0.38, 1.95, 0.48), mat="mn2_titanium_dark", bucket="plate")
        for wy in (-0.75, 0.0, 0.75):
            b.add_cyl((sx - 0.22, wy, 0.26), (sx + 0.22, wy, 0.26), 0.24, 0.24, mat="mn2_titanium_satin", bucket="frame", segs=12)
        b.add_box((sx, 0.0, 0.54), (0.42, 1.65, 0.10), mat="mn2_industrial_ochre", bucket="frame")
    # Low-slung armored core chassis & battery pack
    b.add_box((0.0, 0.0, 0.64), (1.12, 1.65, 0.56), mat="mn2_titanium_dark", bucket="plate")
    b.add_box((0.0, -0.35, 0.96), (0.88, 0.92, 0.28), mat="mn2_industrial_ochre", bucket="plate")
    # Autonomous optical LIDAR turret head with glowing cyan scanner eye
    b.add_cyl((0.0, -0.45, 1.10), (0.0, -0.45, 1.48), 0.26, 0.22, mat="mn2_titanium_satin", bucket="plate", segs=12)
    b.add_box((0.0, -0.68, 1.32), (0.28, 0.12, 0.14), mat="mn2_emissive_cyan", bucket="raw")
    # Articulated robotic excavation boom arm terminating in a blazing plasma-cutter head!
    b.add_strut((0.0, 0.35, 0.92), (0.0, 0.92, 1.85), 0.22, 0.24, mat="mn2_titanium_satin", bucket="plate")
    b.add_hydraulic_ram((0.0, -0.05, 0.95), (0.0, 0.68, 1.55), cyl_r=0.075, rod_r=0.042)
    b.add_strut((0.0, 0.92, 1.85), (0.0, 1.78, 1.58), 0.18, 0.20, mat="mn2_industrial_ochre", bucket="plate")
    # Plasma cutter emitter barrel, cooling fins & glowing plasma torch tip!
    b.add_cyl((0.0, 1.72, 1.58), (0.0, 2.28, 1.45), 0.18, 0.12, mat="mn2_titanium_dark", bucket="plate", segs=12)
    for k in range(3):
        b.add_ring((0.0, 1.85 + k * 0.14, 1.55 - k * 0.03), 0.14, 0.24, 0.04, mat="mn2_titanium_satin", bucket="frame", segs=12, rot=(math.pi * 0.5, 0, 0))
    b.add_cyl((0.0, 2.26, 1.45), (0.0, 2.52, 1.39), 0.075, 0.025, mat="mn2_emissive_plasma", bucket="raw", segs=10)
    b.add_sagging_hose((0.35, 0.15, 0.88), (0.18, 1.65, 1.55), sag=0.22, radius=0.042)

    b.add_collider_box((0.0, 0.3, 0.95), (1.8, 2.8, 1.9))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "prop")


def build_core_sample_analyzer(b: MineV2Builder) -> None:
    """Illuminated holographic geological core-sample scanning pedestal with glowing mineral core & PIL telemetry screens."""
    # Octagonal armored pedestal base (Z = 0.0..0.95m)
    b.add_cyl((0.0, 0.0, 0.0), (0.0, 0.0, 0.22), 0.92, 0.85, mat="mn2_titanium_dark", bucket="chunky", segs=8)
    b.add_cyl((0.0, 0.0, 0.22), (0.0, 0.0, 0.92), 0.72, 0.68, mat="mn2_titanium_satin", bucket="plate", segs=8)
    b.add_ring((0.0, 0.0, 0.94), 0.56, 0.76, 0.12, mat="mn2_industrial_ochre", bucket="frame", segs=8)
    # Transparent cylindrical analysis containment chamber (Z = 0.98..2.22m)
    b.add_cyl((0.0, 0.0, 0.98), (0.0, 0.0, 2.22), 0.48, 0.48, mat="mn2_glass_bridge", bucket="raw", segs=18, cap=False)
    # Glowing layered geological mineral core sample cylinder suspended inside!
    b.add_cyl((0.0, 0.0, 1.12), (0.0, 0.0, 2.08), 0.16, 0.16, mat="mn2_cavern_rock", bucket="rock", segs=14)
    for gz in (1.28, 1.52, 1.78, 1.96):
        b.add_ring((0.0, 0.0, gz), 0.15, 0.20, 0.06, mat="mn2_emissive_plasma" if gz > 1.6 else "mn2_emissive_cyan", bucket="raw", segs=14)
    # Upper laser scanner crown + 4 vertical titanium stanchions
    b.add_cyl((0.0, 0.0, 2.22), (0.0, 0.0, 2.48), 0.66, 0.52, mat="mn2_titanium_dark", bucket="plate", segs=8)
    b.add_ring((0.0, 0.0, 2.20), 0.42, 0.54, 0.08, mat="mn2_emissive_cyan", bucket="raw", segs=16)
    for k in range(4):
        ang = k * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        b.add_cyl((ca * 0.62, sa * 0.62, 0.92), (ca * 0.58, sa * 0.58, 2.24), 0.045, 0.045, mat="mn2_titanium_dark", bucket="frame", segs=8)
    # Twin angled telemetry screens mapped cleanly to bore_telemetry_ui.png!
    for sy, rot_z in ((-0.76, 0.0), (+0.76, math.pi)):
        b.add_box((0.0, sy, 1.05), (0.76, 0.08, 0.44), mat="mn2_titanium_dark", bucket="frame", rot=(math.radians(-26 if sy < 0 else 26), 0, 0))
        if sy < 0:
            b.add_uv_quad((-0.34, sy - 0.08, 0.88), (0.34, sy - 0.08, 0.88), (0.34, sy + 0.02, 1.22), (-0.34, sy + 0.02, 1.22), mat="mn2_ui_telemetry", bucket="screen")
        else:
            b.add_uv_quad((0.34, sy + 0.08, 0.88), (-0.34, sy + 0.08, 0.88), (-0.34, sy - 0.02, 1.22), (0.34, sy - 0.02, 1.22), mat="mn2_ui_telemetry", bucket="screen")

    b.add_collider_box((0.0, 0.0, 1.24), (1.8, 1.8, 2.48))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "prop")


def build_cryo_coolant_manifold(b: MineV2Builder) -> None:
    """Heavy 3.2m ribbed plasma-bore liquid-coolant pump skid with Bezier hoses, gauges & glowing status strips."""
    # Heavy welded titanium pump skid frame
    b.add_box((0.0, 0.0, 0.14), (3.2, 1.65, 0.28), mat="mn2_titanium_dark", bucket="chunky")
    b.add_box((0.0, 0.0, 0.30), (3.0, 1.45, 0.05), mat="mn2_grate_recessed", bucket="frame")
    # Twin insulated horizontal cryo-coolant pressure tanks
    for sy in (-0.42, 0.42):
        b.add_cyl((-1.32, sy, 0.92), (1.15, sy, 0.92), 0.38, 0.38, mat="mn2_titanium_satin", bucket="plate", segs=16)
        b.add_cyl((1.15, sy, 0.92), (1.42, sy, 0.92), 0.38, 0.18, mat="mn2_industrial_ochre", bucket="plate", segs=16)
        b.add_cyl((-1.32, sy, 0.92), (-1.52, sy, 0.92), 0.38, 0.20, mat="mn2_titanium_dark", bucket="plate", segs=16)
        # Ribbed heat-exchanger cooling fins & glowing cyan cryo-level strip!
        for rx in (-0.95, -0.35, 0.25, 0.85):
            b.add_ring((rx, sy, 0.92), 0.37, 0.46, 0.08, mat="mn2_titanium_dark", bucket="frame", segs=14, rot=(0, math.pi * 0.5, 0))
        b.add_box((0.0, sy + (0.39 if sy > 0 else -0.39), 0.92), (1.75, 0.04, 0.08), mat="mn2_emissive_cyan", bucket="raw")
    # Vertical manifold pump tower & curved Bezier cryo-hoses
    b.add_box((-0.95, 0.0, 1.52), (0.75, 1.25, 0.72), mat="mn2_titanium_dark", bucket="plate")
    b.add_box((-0.95, -0.64, 1.55), (0.48, 0.06, 0.26), mat="mn2_emissive_amber", bucket="raw")
    b.add_sagging_hose((-0.95, -0.42, 1.85), (1.05, -0.42, 1.28), sag=0.28, radius=0.075)
    b.add_sagging_hose((-0.95, +0.42, 1.85), (1.05, +0.42, 1.28), sag=0.28, radius=0.075)
    # Protective overhead steel cage bars
    for sx in (-1.48, 1.48):
        b.add_cyl((sx, -0.76, 0.28), (sx, -0.76, 1.72), 0.045, 0.045, mat="mn2_industrial_ochre", bucket="frame", segs=8)
        b.add_cyl((sx, +0.76, 0.28), (sx, +0.76, 1.72), 0.045, 0.045, mat="mn2_industrial_ochre", bucket="frame", segs=8)
    b.add_cyl((-1.48, -0.76, 1.72), (1.48, -0.76, 1.72), 0.045, 0.045, mat="mn2_industrial_ochre", bucket="frame", segs=8)
    b.add_cyl((-1.48, +0.76, 1.72), (1.48, +0.76, 1.72), 0.045, 0.045, mat="mn2_industrial_ochre", bucket="frame", segs=8)

    b.add_collider_box((0.0, 0.0, 0.95), (3.2, 1.65, 1.9))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "prop")


def build_eva_rig_bay_4m(b: MineV2Builder) -> None:
    """4.0m armored industrial deep-core heat-shield EVA exo-rig locker & charging bay housing 2 thermal suits."""
    # Back bulkhead, roof canopy & 4 vertical stall dividers
    b.add_box((0.0, 0.52, 1.48), (4.0, 0.28, 2.96), mat="mn2_titanium_dark", bucket="chunky")
    b.add_box((0.0, 0.0, 2.86), (4.0, 1.32, 0.28), mat="mn2_titanium_satin", bucket="plate")
    b.add_box((0.0, 0.0, 0.08), (4.0, 1.32, 0.16), mat="mn2_titanium_dark", bucket="plate")
    for sx in (-1.92, -0.64, 0.64, 1.92):
        b.add_box((sx, 0.02, 1.48), (0.14, 1.24, 2.74), mat="mn2_titanium_dark", bucket="plate")
    # Overhead suit charging light bars & status strips
    for bx in (-1.28, 0.0, 1.28):
        b.add_box((bx, -0.58, 2.86), (1.05, 0.08, 0.10), mat="mn2_emissive_green" if bx != 0 else "mn2_emissive_amber", bucket="raw")
        b.add_box((bx, 0.0, 2.70), (0.95, 0.45, 0.06), mat="mn2_emissive_warm", bucket="raw")

    # 2 Sculpted Heavy Deep-Core Thermal EVA Exo-Suits docked in left & right bays!
    for sx in (-1.28, 1.28):
        # Armored boots & legs
        for lx in (-0.16, 0.16):
            b.add_cyl((sx + lx, 0.05, 0.16), (sx + lx, 0.05, 1.06), 0.11, 0.125, mat="mn2_titanium_satin", bucket="cable", segs=10)
        # Ribbed thermal chest armor & hazard orange shoulder pauldrons
        b.add_box((sx, 0.06, 1.45), (0.56, 0.34, 0.68), mat="mn2_hazard_orange", bucket="plate")
        b.add_box((sx, 0.28, 1.52), (0.44, 0.22, 0.56), mat="mn2_titanium_dark", bucket="plate")
        for side in (-1.0, 1.0):
            b.add_cyl((sx + side * 0.36, 0.04, 1.66), (sx + side * 0.42, -0.02, 1.08), 0.09, 0.075, mat="mn2_titanium_satin", bucket="cable", segs=8)
        # Heavy panoramic thermal-gold EVA helmet dome!
        b.add_cyl((sx, 0.05, 1.82), (sx, 0.05, 2.22), 0.21, 0.19, mat="mn2_titanium_satin", bucket="plate", segs=12)
        b.add_box((sx, -0.14, 2.02), (0.28, 0.12, 0.20), mat="mn2_eva_thermal_gold", bucket="plate")
    # Center bay: matte composite gear bench + diagnostic telemetry terminal
    b.add_box((0.0, -0.10, 0.48), (1.12, 0.62, 0.12), mat="mn2_composite_seat", bucket="plate")
    b.add_box((0.0, 0.32, 1.52), (0.98, 0.12, 0.58), mat="mn2_titanium_dark", bucket="frame")
    b.add_uv_quad((-0.44, 0.25, 1.28), (0.44, 0.25, 1.28), (0.44, 0.25, 1.76), (-0.44, 0.25, 1.76), mat="mn2_ui_telemetry", bucket="screen")

    b.add_collider_box((0.0, 0.0, 1.48), (4.0, 1.32, 2.96))
    b.add_socket("back", (0.0, 0.66, 0.0), (0.0, 1.0, 0.0), "wall_prop")


def build_seismic_beacon_tripod(b: MineV2Builder) -> None:
    """Sleek sci-fi laser-interferometer seismic survey tripod projecting a subtle red scan line onto rock."""
    # 3 Sleek splayed carbon-titanium tripod legs
    for k in range(3):
        ang = k * 2.0 * math.pi / 3.0 + math.pi / 6.0
        b.add_cyl((0.52 * math.cos(ang), 0.52 * math.sin(ang), 0.0), (0.08 * math.cos(ang), 0.08 * math.sin(ang), 1.18), 0.028, 0.022, mat="mn2_titanium_dark", bucket="frame", segs=8)
        b.add_cyl((0.52 * math.cos(ang), 0.52 * math.sin(ang), 0.0), (0.52 * math.cos(ang), 0.52 * math.sin(ang), 0.06), 0.055, 0.035, mat="mn2_industrial_ochre", bucket="fine", segs=8)
    # Central battery core & rotating gimbal interferometer head
    b.add_cyl((0.0, 0.0, 0.85), (0.0, 0.0, 1.32), 0.14, 0.11, mat="mn2_titanium_satin", bucket="plate", segs=12)
    b.add_box((0.0, 0.0, 1.48), (0.34, 0.38, 0.30), mat="mn2_industrial_ochre", bucket="plate")
    b.add_cyl((0.0, 0.18, 1.48), (0.0, 0.32, 1.48), 0.10, 0.09, mat="mn2_titanium_dark", bucket="frame", segs=12)
    b.add_cyl((0.0, 0.30, 1.48), (0.0, 0.34, 1.48), 0.065, 0.065, mat="mn2_emissive_red", bucket="raw", segs=10)
    # Crisp glowing thin red laser-interferometer scan ray projecting forward (+Y) onto tunnel/cavern rock!
    b.add_cyl((0.0, 0.34, 1.48), (0.0, 2.35, 1.56), 0.010, 0.016, mat="mn2_emissive_red", bucket="raw", segs=6)
    # Rear micro-telemetry screen mapped to bore_telemetry_ui.png
    b.add_uv_quad((0.12, -0.20, 1.38), (-0.12, -0.20, 1.38), (-0.12, -0.20, 1.58), (0.12, -0.20, 1.58), mat="mn2_ui_telemetry", bucket="screen")

    b.add_collider_box((0.0, 0.0, 0.82), (1.1, 1.1, 1.65))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "prop")


def build_ore_hopper_silo_8m(b: MineV2Builder) -> None:
    """Monumental 8m-tall high-tech faceted armored titanium ore-refining separator silo with glowing intake chutes."""
    # Heavy braced steel-and-concrete plinth frame (Z = 0.0..2.4m)
    for sx in (-2.1, 2.1):
        for sy in (-2.1, 2.1):
            b.add_box((sx, sy, 1.25), (0.62, 0.62, 2.50), mat="mn2_concrete_monolith", bucket="chunky")
            b.add_strut((sx, sy, 2.4), (sx * 0.65, sy * 0.65, 4.6), 0.38, 0.38, mat="mn2_titanium_dark", bucket="plate")
    # Lower conical magnetic discharge hopper (Z = 1.4..3.2m)
    b.add_cyl((0.0, 0.0, 1.45), (0.0, 0.0, 3.25), 0.95, 2.45, mat="mn2_titanium_dark", bucket="plate", segs=8)
    b.add_cyl((0.0, 0.0, 1.05), (0.0, 0.0, 1.48), 0.68, 0.92, mat="mn2_titanium_satin", bucket="frame", segs=8)
    # Towering Faceted Octagonal Main Separator Silo Drum (Z = 3.2..7.6m)
    b.add_cyl((0.0, 0.0, 3.25), (0.0, 0.0, 7.25), 2.55, 2.35, mat="mn2_titanium_dark", bucket="chunky", segs=8)
    b.add_cyl((0.0, 0.0, 4.25), (0.0, 0.0, 6.25), 2.66, 2.66, mat="mn2_industrial_ochre", bucket="plate", segs=8)
    # Ribbed electromagnetic separator rings & glowing status bands!
    for rz in (3.6, 5.2, 6.8):
        b.add_ring((0.0, 0.0, rz), 2.48, 2.88, 0.34, mat="mn2_titanium_satin", bucket="plate", segs=8)
        b.add_ring((0.0, 0.0, rz), 2.82, 2.94, 0.12, mat="mn2_emissive_amber" if rz < 6.0 else "mn2_emissive_cyan", bucket="raw", segs=8)
    # Upper intake crown, exhaust stack & glowing intake chute visor
    b.add_cyl((0.0, 0.0, 7.25), (0.0, 0.0, 8.25), 2.25, 1.45, mat="mn2_titanium_dark", bucket="plate", segs=8)
    b.add_box((0.0, -2.15, 7.45), (1.65, 1.45, 1.15), mat="mn2_titanium_satin", bucket="plate")
    b.add_box((0.0, -2.88, 7.45), (1.28, 0.12, 0.65), mat="mn2_emissive_amber", bucket="raw")
    b.add_cyl((1.1, 0.9, 7.6), (1.1, 0.9, 9.2), 0.32, 0.28, mat="mn2_titanium_satin", bucket="frame", segs=10)
    # Layered Silo Subcomponents: External service ladder, vertical slurry pipe bundles, rotary maintenance catwalk & truss legs!
    b.add_pipe_bundle((2.75, 0.0, 0.4), (2.75, 0.0, 7.5), offset_dir=(0, 1, 0), count=3, spacing=0.28, radius=0.10, clamps=5)
    b.add_pipe_bundle((-2.75, 0.0, 0.4), (-2.75, 0.0, 7.5), offset_dir=(0, 1, 0), count=3, spacing=0.28, radius=0.10, clamps=5)
    b.add_ring((0.0, 0.0, 7.35), 2.25, 3.05, 0.14, mat="mn2_grate_recessed", bucket="frame", segs=8)
    silo_rail = [(3.0 * math.cos(2.0 * math.pi * i / 8), 3.0 * math.sin(2.0 * math.pi * i / 8), 7.42) for i in range(9)]
    b.add_handrail(silo_rail, height=1.02, glass=False, led_mat="mn2_emissive_amber")
    for sx in (-2.1, 2.1):
        b.add_truss_web((sx, -2.1, 0.3), (sx, -2.1, 2.4), (sx, 2.1, 0.3), (sx, 2.1, 2.4), bays=4, thickness=0.12)
        b.add_bolt_row((sx, -2.42, 0.4), (sx, -2.42, 2.3), 5, (0, -1, 0), radius=0.045, height=0.04)

    b.add_collider_box((0.0, 0.0, 4.2), (5.4, 5.4, 8.4))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "prop")


def build_armored_cargo_pallet(b: MineV2Builder) -> None:
    """Standardized 2.4m x 1.8m magnetic ore-ingot containers, glowing plasma fuel cells & diagnostic chest."""
    # Heavy titanium mag-lift pallet skid
    b.add_box((0.0, 0.0, 0.12), (2.40, 1.80, 0.24), mat="mn2_titanium_dark", bucket="plate")
    b.add_box((0.0, 0.0, 0.25), (2.25, 1.65, 0.04), mat="mn2_grate_recessed", bucket="frame")
    # 2 Chamfered magnetic ore-ingot armored lockboxes (left side)
    for lz in (0.58, 1.18):
        b.add_box((-0.52, -0.20, lz), (1.12, 0.96, 0.54), mat="mn2_industrial_ochre" if lz < 0.9 else "mn2_titanium_satin", bucket="plate")
        b.add_box((-0.52, -0.69, lz), (0.85, 0.05, 0.10), mat="mn2_titanium_dark", bucket="frame")
        b.add_box((-0.10, -0.69, lz + 0.14), (0.14, 0.04, 0.06), mat="mn2_emissive_green", bucket="raw")
    # 3 Glowing Plasma Fuel-Cell Cylinders racked in protective titanium cage (right side)
    for cy in (-0.42, 0.0, 0.42):
        b.add_cyl((0.68, cy, 0.28), (0.68, cy, 1.34), 0.17, 0.17, mat="mn2_titanium_dark", bucket="plate", segs=12)
        b.add_cyl((0.68, cy, 0.46), (0.68, cy, 1.14), 0.185, 0.185, mat="mn2_emissive_cyan", bucket="raw", segs=12)
        b.add_ring((0.68, cy, 0.80), 0.17, 0.21, 0.08, mat="mn2_titanium_satin", bucket="frame", segs=12)
    # Front rugged diagnostic hardcase with small telemetry screen
    b.add_box((-0.38, 0.56, 0.52), (0.88, 0.48, 0.48), mat="mn2_titanium_dark", bucket="plate")
    b.add_uv_quad((-0.68, 0.81, 0.40), (-0.08, 0.81, 0.40), (-0.08, 0.81, 0.66), (-0.68, 0.81, 0.66), mat="mn2_ui_telemetry", bucket="screen")

    b.add_collider_box((0.0, 0.0, 0.75), (2.40, 1.80, 1.50))
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "prop")


# ===========================================================================
# REGISTRY OF ALL 28 MONUMENTAL HIGH-POLY TIER-1 COMPONENTS
# ===========================================================================
MN2_COMPONENTS: dict[str, dict[str, Any]] = {
    # 1. Monumental Cliff-Embedded Exterior & Cantilevered Mega-Deck (8 parts)
    "mn2_cliff_mega_portal_16m":    {"fn": build_cliff_mega_portal_16m,    "category": "1_exterior_megastructure", "interior": False},
    "mn2_cantilever_mega_deck_16m": {"fn": build_cantilever_mega_deck_16m, "category": "1_exterior_megastructure", "interior": False},
    "mn2_cliff_scifi_pad_24m":      {"fn": build_cliff_scifi_pad_24m,      "category": "1_exterior_megastructure", "interior": False},
    "mn2_cliff_buttress_wall_8m":   {"fn": build_cliff_buttress_wall_8m,   "category": "1_exterior_megastructure", "interior": False},
    "mn2_magrail_ore_tube_12m":     {"fn": build_magrail_ore_tube_12m,     "category": "1_exterior_megastructure", "interior": False},
    "mn2_cliff_heat_radiator_12m":  {"fn": build_cliff_heat_radiator_12m,  "category": "1_exterior_megastructure", "interior": False},
    "mn2_cliff_rock_face_16m":      {"fn": build_cliff_rock_face_16m,      "category": "1_exterior_megastructure", "interior": False},
    "mn2_hauler_scale_silhouette":  {"fn": build_hauler_scale_silhouette,  "category": "1_exterior_megastructure", "interior": False},

    # 2. High-Concept Pressurized Excavation Tunnels & 16m Mega-Cavern (12 parts)
    "mn2_tunnel_titanium_arch_4m":    {"fn": build_tunnel_titanium_arch_4m,    "category": "2_tunnels_and_megacavern", "interior": True},
    "mn2_tunnel_junction_8m":         {"fn": build_tunnel_junction_8m,         "category": "2_tunnels_and_megacavern", "interior": True},
    "mn2_tunnel_blast_bulkhead_4m":   {"fn": build_tunnel_blast_bulkhead_4m,   "category": "2_tunnels_and_megacavern", "interior": True},
    "mn2_cavern_mega_rib_16m":        {"fn": build_cavern_mega_rib_16m,        "category": "2_tunnels_and_megacavern", "interior": True},
    "mn2_cavern_rock_wall_8m":        {"fn": build_cavern_rock_wall_8m,        "category": "2_tunnels_and_megacavern", "interior": True},
    "mn2_plasma_bore_emitter_rig":    {"fn": build_plasma_bore_emitter_rig,    "category": "2_tunnels_and_megacavern", "interior": True},
    "mn2_bore_shaft_collar_16m":      {"fn": build_bore_shaft_collar_16m,      "category": "2_tunnels_and_megacavern", "interior": True},
    "mn2_sky_catwalk_span_8m":        {"fn": build_sky_catwalk_span_8m,        "category": "2_tunnels_and_megacavern", "interior": True},
    "mn2_cavern_stair_tower_4m":      {"fn": build_cavern_stair_tower_4m,      "category": "2_tunnels_and_megacavern", "interior": True},
    "mn2_control_bridge_overlook_8m": {"fn": build_control_bridge_overlook_8m, "category": "2_tunnels_and_megacavern", "interior": True},
    "mn2_bore_console_bank":          {"fn": build_bore_console_bank,          "category": "2_tunnels_and_megacavern", "interior": True},
    "mn2_cavern_gantry_crane_16m":    {"fn": build_cavern_gantry_crane_16m,    "category": "2_tunnels_and_megacavern", "interior": True},

    # 3. High-Concept Mining Tech & Storytelling Props (8 parts)
    "mn2_mag_ore_capsule":       {"fn": build_mag_ore_capsule,       "category": "3_scifi_mining_tech_props", "interior": True},
    "mn2_laser_cutter_drone":    {"fn": build_laser_cutter_drone,    "category": "3_scifi_mining_tech_props", "interior": True},
    "mn2_core_sample_analyzer":  {"fn": build_core_sample_analyzer,  "category": "3_scifi_mining_tech_props", "interior": True},
    "mn2_cryo_coolant_manifold": {"fn": build_cryo_coolant_manifold, "category": "3_scifi_mining_tech_props", "interior": True},
    "mn2_eva_rig_bay_4m":        {"fn": build_eva_rig_bay_4m,        "category": "3_scifi_mining_tech_props", "interior": True},
    "mn2_seismic_beacon_tripod": {"fn": build_seismic_beacon_tripod, "category": "3_scifi_mining_tech_props", "interior": True},
    "mn2_ore_hopper_silo_8m":    {"fn": build_ore_hopper_silo_8m,    "category": "3_scifi_mining_tech_props", "interior": False},
    "mn2_armored_cargo_pallet":  {"fn": build_armored_cargo_pallet,  "category": "3_scifi_mining_tech_props", "interior": True},
}


def build_component(name: str, biome: str = "cinder") -> tuple[bpy.types.Object, bpy.types.Object | None, dict[str, Any]]:
    spec = MN2_COMPONENTS[name]
    b = MineV2Builder(name)
    spec["fn"](b)
    vis_obj, col_obj = b.finish(biome=biome, interior=spec["interior"])

    mesh = vis_obj.data
    mesh.calc_loop_triangles()
    tris = len(mesh.loop_triangles)
    verts = len(mesh.vertices)
    coords = np.array([v.co for v in mesh.vertices], dtype=np.float64)
    bmin = coords.min(axis=0).tolist() if len(coords) else [0.0, 0.0, 0.0]
    bmax = coords.max(axis=0).tolist() if len(coords) else [0.0, 0.0, 0.0]

    meta = {
        "name": name,
        "category": spec["category"],
        "interior": spec["interior"],
        "tris": int(tris),
        "verts": int(verts),
        "bounds_min": [round(float(x), 4) for x in bmin],
        "bounds_max": [round(float(x), 4) for x in bmax],
        "sockets": b.sockets,
        "materials": MN2_SLOTS,
        "visual_glb": f"{name}.glb",
        "collision_glb": f"{name}_c.glb" if col_obj is not None else None,
    }
    return vis_obj, col_obj, meta


def export_all_components(out_dir: str = MINE_V2_OUT_DIR, biome: str = "cinder") -> dict[str, Any]:
    """Builds and exports all 28 visual GLBs + 28 collision GLBs + mine_v2_components.json."""
    os.makedirs(out_dir, exist_ok=True)
    ensure_bore_telemetry_ui(os.path.join(out_dir, "bore_telemetry_ui.png"))
    t0 = time.time()
    records: dict[str, Any] = {}
    total_tris = 0

    for idx, name in enumerate(MN2_COMPONENTS.keys(), start=1):
        clear_scene()
        vis_obj, col_obj, meta = build_component(name, biome=biome)
        vis_path = os.path.join(out_dir, f"{name}.glb")
        export_glb(vis_obj, vis_path)
        if col_obj is not None:
            col_path = os.path.join(out_dir, f"{name}_c.glb")
            export_glb(col_obj, col_path)
        records[name] = meta
        total_tris += meta["tris"]
        print(f"[mine_v2] ({idx:02d}/{len(MN2_COMPONENTS)}) Exported {name}.glb ({meta['tris']:,} tris)", flush=True)

    manifest = {
        "kit": "mine_v2",
        "version": "3.0-high-concept-scifi",
        "grid_m": GRID_M,
        "grid_h": GRID_H,
        "component_count": len(records),
        "total_tris": total_tris,
        "telemetry_ui_texture": "bore_telemetry_ui.png",
        "components": records,
    }
    manifest_path = os.path.join(out_dir, "mine_v2_components.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[mine_v2] Exported {len(records)} components ({total_tris:,} tris) in {time.time() - t0:.1f}s -> {manifest_path}", flush=True)
    return manifest


if __name__ == "__main__":
    export_all_components()
