"""AAA High-Density Sherman-Scale Military Citadel v3 Kit (`military_v3`).

26 Ultra-Detailed Nanite-Class Modular Components (target 450,000-700,000 unique tris,
15,000-40,000+ tris per hero part) on SpaceGame's Universal `4m / 8m / 16m / 24m` Grid
(Z storey = 3.6 m, soaring hangar vault = 14.4 m).

Every single structural component is engineered with 3 visible tiers of real geometry:
  - Tier A (Macro Load-Bearing Skeleton): Sloped chamfered titanium/concrete megacolumns,
    heavy cantilevered Warren/Pratt I-beam diagonal trusses, deeply stepped bulkheads.
  - Tier B (Secondary Recessed Armor & Mechanical Bays): Recessed bevelled cladding panels
    with dark panel gaps, multi-vane HVAC exhaust louvers, armored hangar blast shutters,
    maintenance catwalk balconies with stanchions & railings, external conduit channels.
  - Tier C (Tertiary Micro-Engineering Detail): Bolted flange plates & fastener rows,
    curved Bezier hydraulic/fuel pipe bundles with clamps, telescopic hydraulic pistons,
    caged floodlight housings, parabolic comms dishes & lattice masts, tie-down pits.

Strict Quality Mandates:
  - ZERO blocky placeholder ships, trucks, or robot crewmen! (Real sculpted 171k-tri
    Wyvern gunships are imported in `military_v3_composer.py` from `ship_v4/ship.glb`.)
  - ZERO helicopter 'H' pads (`make_scifi_pad_material()`).
  - ZERO diamond-plate on smooth architectural armor or seats (`mc3_grate` strictly
    isolated to recessed drainage/exhaust grates & catwalk decks; seats use `canvas_tarp`).
  - ZERO blank white monitor screens (crisp 1024x512 PIL/numpy UI textures on explicit UVs).
  - Watertight (>= 0.50 m) Epic-guide navigable interior shells.

Categories (26 parts):
  1. Megastructure Decks, Viaducts, Hangars & Towers (12 parts):
     - mc3_viaduct_pier_60m
     - mc3_cantilever_deck_16m
     - mc3_cantilever_nose_16m
     - mc3_capital_pad_24m
     - mc3_hangar_trench_arch_24m
     - mc3_hangar_roof_truss_24m
     - mc3_control_monolith_48m
     - mc3_garrison_block_16m
     - mc3_angled_hangar_bay_24m
     - mc3_armored_skybridge_16m
     - mc3_laser_approach_emitter
     - mc3_skybeam_emitter_tower
  2. Orbital Defense Weapons, Cryo-Fuel & Heavy Deck Engineering (4 parts):
     - mc3_orbital_railgun_turret
     - mc3_fuel_coolant_farm_16m
     - mc3_blast_deflector_16m
     - mc3_deck_gantry_flood_mast
  3. Soaring Navigable 14.4m Hangar & Two-Tier War Room Interiors (10 parts):
     - mc3_int_hangar_vault_rib_16m
     - mc3_int_hangar_wall_8m
     - mc3_int_blast_gate_16m
     - mc3_int_catwalk_stair_8m
     - mc3_int_deck_floor_8m
     - mc3_int_cove_ceiling_8m
     - mc3_int_warroom_viewport_8m
     - mc3_int_fleet_holo_table
     - mc3_int_tactical_console
     - mc3_int_armory_corridor_4m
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
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import GRID_H, GRID_M, PROJECT, clear_scene, export_glb  # noqa: E402

MC3_MIL_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "military_v3")
MC3_UI_TACTICAL_PATH = os.path.join(MC3_MIL_OUT_DIR, "citadel_v3_ui.png")
MC3_UI_OPS_PATH = os.path.join(MC3_MIL_OUT_DIR, "citadel_v3_ops_ui.png")
MC3_UI_SLITS_PATH = os.path.join(MC3_MIL_OUT_DIR, "citadel_v3_tower_slits.png")

# Bevel buckets: (bevel_width_m, segments, angle_deg)
MC3_MIL_BUCKETS: dict[str, tuple[float, int, float]] = {
    "mega":   (0.075, 2, 24.0),  # Colossal 60m viaduct legs, 24m hangar buttresses, barbette bases
    "chunky": (0.034, 2, 24.0),  # Tower monolith shafts, garrison frames, blast gates, deck curbs
    "plate":  (0.015, 2, 24.0),  # Recessed composite armor panels, console shells, interior bays
    "frame":  (0.007, 1, 26.0),  # Steel I-beams, Warren trusses, mullions, catwalk rails, stanchions
    "fine":   (0.003, 1, 30.0),  # Bolts, flanges, louvers, pipe clamps, pistons, floodlight cages
    "sculpt": (0.0,   0, 58.0),  # Smooth radomes, cryo spheres, ergonomic seat cushions, pipes
    "raw":    (0.0,   0, 32.0),  # Glass panes, pad tarmac, laser beams, hologram wireframes, lenses
    "screen": (0.0,   0, 32.0),  # Explicit [0..1] UV tactical UI screens
}

# Semantic material slots (ZERO diamond-plate on armor or seats!)
MC3_MIL_SLOTS: list[str] = [
    "mc3_armor_dark",         # Wet dark charcoal-slate titanium — primary military stealth armor
    "mc3_armor_slate",        # Satin medium gunmetal titanium — chamfered ribs, cladding, turrets
    "mc3_steel_truss",        # Dark structural carbon steel — Warren I-beam trusses, gantries, cranes
    "mc3_concrete",           # Monolithic dark brutalist slate concrete — 60m viaduct piers & plinths
    "mc3_hull_plated",        # Weathered painted naval aerospace hull plating
    "mc3_deck_wet",           # Wet-slate reflective carrier flight deck — catches cyan/red/amber reflections
    "mc3_mech_recess",        # Deep shadowed industrial dark steel — panel gaps, louver chambers, bolts
    "mc3_chrome_piston",      # Bright polished hydraulic piston rods & induction coil accents
    "mc3_hazard_amber",       # Crisp tactical aerospace amber/ochre hazard striping & deck markings
    "mc3_grate",              # Industrial steel grating — STRICTLY recessed grates & catwalk decks ONLY!
    "mc3_composite_seat",     # Matte dark woven composite (`canvas_tarp`, metallic=0) for chairs!
    "mc3_int_wall",           # Satin dark naval-slate interior bulkhead armor
    "mc3_int_floor",          # Satin dark reflective interior structural deck floor
    "mc3_cable_black",        # Matte armored conduit & hydraulic hose jacketing
    "mc3_pad_surface",        # Sci-fi landing pad via `make_scifi_pad_material()` (ZERO helicopter 'H'!)
    "mc3_glass",              # Crystal-clear architectural armored glazing (Shadow-Ray Transparent bypass)
    "mc3_glass_dark",         # Tinted dark architectural glass (holo projector well, armor vitrines)
    "mc3_emissive_cyan",      # Crisp cyan hangar strips, cove accents, beacon collars
    "mc3_emissive_white",     # Bright cool-white floodlight lamp lenses
    "mc3_emissive_red",       # Aviation warning strobes & tactical red edge markers
    "mc3_emissive_amber",     # Warm amber runway pucks, blast-gate clearance bars, console lights
    "mc3_emissive_warm",      # Soft warm-white architectural task/concourse cove lighting
    "mc3_laser_red",          # Razor-thin high-intensity red laser runway guide line
    "mc3_laser_cyan",         # Razor-thin high-intensity cyan laser runway guide line
    "mc3_ribbon_red",         # Ultra-subtle low-opacity translucent red holographic light-ribbon
    "mc3_ribbon_cyan",        # Ultra-subtle low-opacity translucent cyan holographic light-ribbon
    "mc3_skybeam_core",       # Subtle translucent atmospheric vertical skybeam core
    "mc3_skybeam_haze",       # Gossamer outer atmospheric skybeam glow
    "mc3_holo_cyan",          # Crisp translucent glowing cyan hologram wireframe
    "mc3_holo_amber",         # Crisp translucent glowing amber hologram trajectory rings
    "mc3_holo_red",           # Crisp translucent glowing red hologram threat arcs
    "mc3_screen_tactical",    # Crisp 1024x512 PIL/numpy military tactical radar & fleet C2 UI
    "mc3_screen_ops",         # Crisp 1024x512 flight-deck approach & hangar ops UI
    "mc3_tower_slit_lit",     # Crisp 512x512 illuminated command-tower interior window slit texture
]
MC3_MIL_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(MC3_MIL_SLOTS)}
SCREEN_SLOTS: set[str] = {
    "mc3_screen_tactical",
    "mc3_screen_ops",
    "mc3_tower_slit_lit",
}

# 3 Planetary Military Citadel Biomes (exact same 26 meshes -> 3 radically distinct worlds!)
MC3_MIL_BIOMES: dict[str, dict[str, Any]] = {
    "vesper": {
        "display_name": "Bastion Sherman — Vesper Cloud-Gorge Fleet Base",
        "planet": "Vesper",
        "climate": "arctic",
        "climate_ext": 0.24,
        "climate_int": 0.0,
        "wealth": 0.88,
        "wear": 0.24,
        "armor_dark_tint":   (0.19, 0.22, 0.26),
        "armor_slate_tint":  (0.35, 0.39, 0.45),
        "steel_truss_tint":  (0.15, 0.17, 0.20),
        "concrete_tint":     (0.28, 0.31, 0.35),
        "hull_plated_tint":  (0.22, 0.26, 0.31),
        "deck_wet_tint":     (0.12, 0.14, 0.17),
        "mech_recess_tint":  (0.08, 0.09, 0.11),
        "hazard_tint":       (0.95, 0.56, 0.08),
        "int_wall_tint":     (0.32, 0.36, 0.42),
        "int_floor_tint":    (0.14, 0.17, 0.21),
        "seat_tint":         (0.12, 0.14, 0.17),
        "glass_tint":        (0.58, 0.78, 0.88),
        "cyan_color":        (0.12, 0.88, 1.00),
        "white_color":       (0.90, 0.96, 1.00),
        "skybeam_color":     (0.68, 0.92, 1.00),
        "red_color":         (1.00, 0.10, 0.06),
        "amber_color":       (1.00, 0.54, 0.10),
        "warm_color":        (1.00, 0.84, 0.62),
        "wet_rough_bias":    -0.34,
    },
    "pelagos": {
        "display_name": "Trident Bastion — Pelagos Stormy Ocean Naval Citadel",
        "planet": "Pelagos",
        "climate": "temperate",
        "climate_ext": 0.26,
        "climate_int": 0.0,
        "wealth": 0.84,
        "wear": 0.36,
        "armor_dark_tint":   (0.13, 0.19, 0.25),
        "armor_slate_tint":  (0.26, 0.35, 0.43),
        "steel_truss_tint":  (0.11, 0.16, 0.21),
        "concrete_tint":     (0.20, 0.26, 0.31),
        "hull_plated_tint":  (0.16, 0.27, 0.35),
        "deck_wet_tint":     (0.09, 0.13, 0.17),
        "mech_recess_tint":  (0.06, 0.09, 0.12),
        "hazard_tint":       (0.96, 0.64, 0.10),
        "int_wall_tint":     (0.26, 0.33, 0.40),
        "int_floor_tint":    (0.11, 0.15, 0.19),
        "seat_tint":         (0.10, 0.13, 0.16),
        "glass_tint":        (0.42, 0.82, 0.94),
        "cyan_color":        (0.06, 0.94, 1.00),
        "white_color":       (0.84, 0.96, 1.00),
        "skybeam_color":     (0.36, 0.92, 1.00),
        "red_color":         (1.00, 0.20, 0.08),
        "amber_color":       (1.00, 0.62, 0.14),
        "warm_color":        (0.96, 0.88, 0.72),
        "wet_rough_bias":    -0.42,
    },
    "cinder": {
        "display_name": "Crucible Citadel — Cinder Volcanic Obsidian Fleet Fortress",
        "planet": "Cinder",
        "climate": "volcanic",
        "climate_ext": 0.40,
        "climate_int": 0.0,
        "wealth": 0.78,
        "wear": 0.44,
        "armor_dark_tint":   (0.11, 0.11, 0.13),
        "armor_slate_tint":  (0.24, 0.22, 0.21),
        "steel_truss_tint":  (0.10, 0.09, 0.10),
        "concrete_tint":     (0.15, 0.14, 0.15),
        "hull_plated_tint":  (0.22, 0.16, 0.14),
        "deck_wet_tint":     (0.09, 0.08, 0.09),
        "mech_recess_tint":  (0.06, 0.05, 0.06),
        "hazard_tint":       (1.00, 0.46, 0.06),
        "int_wall_tint":     (0.24, 0.22, 0.23),
        "int_floor_tint":    (0.11, 0.10, 0.11),
        "seat_tint":         (0.11, 0.10, 0.10),
        "glass_tint":        (0.84, 0.56, 0.34),
        "cyan_color":        (1.00, 0.54, 0.12),   # Fiery amber-gold floods on Cinder!
        "white_color":       (1.00, 0.82, 0.54),
        "skybeam_color":     (1.00, 0.60, 0.22),
        "red_color":         (1.00, 0.16, 0.04),
        "amber_color":       (1.00, 0.46, 0.06),
        "warm_color":        (1.00, 0.72, 0.36),
        "wet_rough_bias":    -0.22,
    },
}


# ==============================================================================================
# 1. Crisp Tactical Radar, Flight-Ops & Command-Slit UI Texture Generator
# ==============================================================================================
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
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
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
    "%": ["11001", "11010", "00010", "00100", "01000", "01011", "10011"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    "[": ["01110", "01000", "01000", "01000", "01000", "01000", "01110"],
    "]": ["01110", "00010", "00010", "00010", "00010", "00010", "01110"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
}


def _save_png_rgb(path: str, rgb: np.ndarray) -> None:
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


def _draw_rect(img: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int]) -> None:
    h, w, _ = img.shape
    xa, xb = max(0, min(x0, x1)), min(w, max(x0, x1))
    ya, yb = max(0, min(y0, y1)), min(h, max(y0, y1))
    if xb > xa and yb > ya:
        img[ya:yb, xa:xb] = col


def _draw_outline(img: np.ndarray, x0: int, y0: int, x1: int, y1: int, t: int, col: tuple[int, int, int]) -> None:
    _draw_rect(img, x0, y0, x1, y0 + t, col)
    _draw_rect(img, x0, y1 - t, x1, y1, col)
    _draw_rect(img, x0, y0, x0 + t, y1, col)
    _draw_rect(img, x1 - t, y0, x1, y1, col)


def _draw_line(img: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int], thick: int = 2) -> None:
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    xs = np.linspace(x0, x1, steps + 1).astype(int)
    ys = np.linspace(y0, y1, steps + 1).astype(int)
    r = max(0, thick // 2)
    h, w, _ = img.shape
    for x, y in zip(xs, ys):
        ya, yb = max(0, y - r), min(h, y + r + 1)
        xa, xb = max(0, x - r), min(w, x + r + 1)
        img[ya:yb, xa:xb] = col


def draw_txt(img: np.ndarray, text: str, x0: int, y0: int, scale: int, col: tuple[int, int, int]) -> None:
    h, w, _ = img.shape
    cx = x0
    for ch in text.upper():
        glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    px = cx + gx * scale
                    py = y0 + gy * scale
                    if 0 <= py < h and 0 <= px < w:
                        img[py:min(h, py + scale), px:min(w, px + scale)] = col
        cx += 6 * scale


def ensure_military_v3_ui_textures() -> dict[str, str]:
    """Generates crisp 1024x512 military tactical radar, flight-ops & tower-slit PNG textures."""
    os.makedirs(MC3_MIL_OUT_DIR, exist_ok=True)
    bg = (6, 12, 19)
    panel = (10, 20, 32)
    grid_c = (18, 42, 62)
    cyan = (40, 226, 255)
    cyan_dim = (22, 114, 144)
    amber = (255, 166, 40)
    red = (255, 52, 42)
    green = (56, 240, 134)
    white = (226, 240, 250)

    # 1. citadel_v3_ui.png (1024x512) — War Room Orbital Tactical Radar & Fleet Telemetry
    img = np.full((512, 1024, 3), bg, dtype=np.uint8)
    for gx in range(0, 1024, 32):
        _draw_rect(img, gx, 0, gx + 1, 512, (11, 22, 34))
    for gy in range(0, 512, 32):
        _draw_rect(img, 0, gy, 1024, gy + 1, (11, 22, 34))
    _draw_outline(img, 6, 6, 1018, 506, 3, cyan_dim)
    _draw_rect(img, 12, 12, 1012, 62, (14, 32, 50))
    _draw_rect(img, 12, 62, 1012, 65, cyan)
    draw_txt(img, "BASTION SHERMAN // FLEET C2 TACTICAL GRID", 26, 26, 3, cyan)
    _draw_rect(img, 816, 18, 1002, 54, (64, 16, 16))
    _draw_outline(img, 816, 18, 1002, 54, 2, red)
    draw_txt(img, "COND RED", 834, 28, 3, red)

    # Left Panel: Circular Sector Radar
    _draw_rect(img, 18, 76, 408, 494, panel)
    _draw_outline(img, 18, 76, 408, 494, 2, cyan_dim)
    draw_txt(img, "VESPER GORGE AIRSPACE // 500KM", 28, 86, 2, amber)
    yy, xx = np.mgrid[0:512, 0:1024]
    cx, cy = 212.0, 294.0
    rr = np.hypot(xx - cx, yy - cy)
    ang = np.arctan2(yy - cy, xx - cx)
    sweep_a = -0.64
    diff = (sweep_a - ang) % (2.0 * math.pi)
    in_sweep = (rr <= 168.0) & (diff < 0.78)
    fade = np.clip(1.0 - diff / 0.78, 0.0, 1.0)
    img[in_sweep, 0] = np.clip(img[in_sweep, 0] + (fade[in_sweep] * 18).astype(np.uint8), 0, 255)
    img[in_sweep, 1] = np.clip(img[in_sweep, 1] + (fade[in_sweep] * 116).astype(np.uint8), 0, 255)
    img[in_sweep, 2] = np.clip(img[in_sweep, 2] + (fade[in_sweep] * 142).astype(np.uint8), 0, 255)
    for rad in (42, 84, 126, 168):
        ring = (rr >= rad - 1.4) & (rr <= rad + 1.4)
        img[ring] = cyan_dim if rad < 168 else cyan
    _draw_rect(img, 42, 293, 382, 295, grid_c)
    _draw_rect(img, 211, 124, 213, 464, grid_c)
    _draw_line(img, 212, 294, int(212 + 168 * math.cos(sweep_a)), int(294 + 168 * math.sin(sweep_a)), cyan, 3)
    for bx, by, bc, tag in (
        (254, 232, cyan, "WYV-01"),
        (164, 246, green, "WYV-02"),
        (286, 344, amber, "WYV-03"),
        (134, 356, red, "HOSTILE-1"),
        (316, 212, red, "HOSTILE-2"),
        (206, 178, cyan, "CAP-07"),
    ):
        _draw_rect(img, bx - 5, by - 5, bx + 5, by + 5, bc)
        _draw_outline(img, bx - 9, by - 9, bx + 9, by + 9, 1, bc)
        draw_txt(img, tag, bx + 11, by - 6, 1, bc)

    # Center Panel: Railguns & Shield Telemetry
    _draw_rect(img, 422, 76, 738, 304, panel)
    _draw_outline(img, 422, 76, 738, 304, 2, cyan_dim)
    draw_txt(img, "ORBITAL DEFENSE BATTERIES", 434, 86, 2, cyan)
    for idx, (label, frac, col) in enumerate((
        ("RG-01 WEST",  0.96, cyan),
        ("RG-02 EAST",  0.91, cyan),
        ("RG-03 RIDGE", 0.98, green),
        ("RG-04 NORTH", 0.86, amber),
        ("LASER ILS",   0.94, cyan),
        ("REACTOR C3",  0.78, red),
    )):
        y = 118 + idx * 29
        draw_txt(img, label, 434, y + 3, 2, white)
        bx0, bx1 = 594, 724
        _draw_outline(img, bx0, y, bx1, y + 18, 1, cyan_dim)
        _draw_rect(img, bx0 + 2, y + 2, bx0 + 2 + int((bx1 - bx0 - 4) * frac), y + 16, col)

    # Bottom-Center Panel: Atmospheric Wind Shear Waveform
    _draw_rect(img, 422, 316, 738, 494, panel)
    _draw_outline(img, 422, 316, 738, 494, 2, cyan_dim)
    draw_txt(img, "GORGE SHEAR // 28KT NW", 434, 326, 2, amber)
    prev = None
    for i in range(60):
        px = 434 + i * 5
        py = int(418 + 34 * math.sin(i * 0.25) * math.cos(i * 0.08) + 12 * math.sin(i * 0.72))
        if prev is not None:
            _draw_line(img, prev[0], prev[1], px, py, cyan, 2)
        prev = (px, py)
    _draw_rect(img, 434, 418, 726, 419, grid_c)

    # Right Panel: Active Flight Decks & Hangar Roster
    _draw_rect(img, 750, 76, 1006, 494, panel)
    _draw_outline(img, 750, 76, 1006, 494, 2, cyan_dim)
    draw_txt(img, "CANTILEVER ARMS", 762, 86, 2, cyan)
    for idx, (line, col) in enumerate((
        ("ARM-A1: WYV-01 HOT", green),
        ("ARM-A2: CLEAR", cyan),
        ("TRENCH: BAY-01 OPEN", amber),
        ("ARM-B1: WYV-02 ARM", cyan),
        ("ARM-B2: LASER LOCK", red),
        ("PAD-01: FUELING", amber),
        ("PAD-02: STANDBY", white),
        ("HANGAR: WYV-03 DOCK", green),
        ("CRANE:  BAY-04 LOCK", cyan),
        ("SKYBM:  SYNC 99.4%", cyan),
    )):
        draw_txt(img, line, 762, 118 + idx * 24, 1, col)
    # Runway laser mini-diagram
    _draw_rect(img, 764, 366, 992, 480, (8, 16, 24))
    _draw_outline(img, 764, 366, 992, 480, 1, cyan_dim)
    _draw_line(img, 796, 470, 864, 380, red, 2)
    _draw_line(img, 960, 470, 892, 380, red, 2)
    _draw_line(img, 818, 470, 870, 380, cyan, 2)
    _draw_line(img, 938, 470, 886, 380, cyan, 2)
    for ry in range(392, 468, 15):
        frac = (ry - 380) / 90.0
        hw = int(14 + frac * 52)
        _draw_rect(img, 878 - hw, ry, 878 + hw, ry + 2, amber)
    _save_png_rgb(MC3_UI_TACTICAL_PATH, img)

    # 2. citadel_v3_ops_ui.png (1024x512) — Hangar & Approach Telemetry Screen
    ops = np.full((512, 1024, 3), bg, dtype=np.uint8)
    _draw_outline(ops, 8, 8, 1016, 504, 3, amber)
    _draw_rect(ops, 14, 14, 1010, 68, (36, 24, 10))
    _draw_rect(ops, 14, 68, 1010, 72, amber)
    draw_txt(ops, "SHERMAN FLIGHT OPS // APPROACH LASER CONTROL", 28, 28, 3, amber)
    for i, (cid, pad, status, col) in enumerate((
        ("WYV-01 VANGUARD", "ARM-01", "ARMED / READY", green),
        ("WYV-02 SPECTRE",  "TRENCH", "FINAL LASER",   cyan),
        ("WYV-03 AEGIS",    "BAY-01", "DOCKED / FUEL", amber),
        ("CV-04 VALKYRIE",  "PAD-02", "HOLDING 8KM",   white),
        ("TR-09 ATLAS",     "ARM-03", "CARGO UNLOAD",  cyan),
        ("CAP-12 RAPTOR",   "ORBIT",  "INTERCEPT",     red),
    )):
        y = 92 + i * 64
        _draw_rect(ops, 24, y, 1000, y + 52, panel)
        _draw_outline(ops, 24, y, 1000, y + 52, 1, cyan_dim)
        draw_txt(ops, cid, 40, y + 16, 3, white)
        draw_txt(ops, pad, 440, y + 16, 3, amber)
        draw_txt(ops, status, 640, y + 16, 3, col)
    _save_png_rgb(MC3_UI_OPS_PATH, ops)

    # 3. citadel_v3_tower_slits.png (512x512) — Illuminated Control Monolith Slit Interiors
    slit = np.full((512, 512, 3), (8, 14, 22), dtype=np.uint8)
    for row in range(6):
        y0 = 16 + row * 82
        _draw_rect(slit, 10, y0, 502, y0 + 58, (14, 26, 38))
        for col_i in range(8):
            x0 = 18 + col_i * 60
            seed = (row * 13 + col_i * 7) % 11
            if seed in (0, 2, 5, 8):
                c = (52, 194, 232) if seed != 5 else (246, 166, 62)
                _draw_rect(slit, x0, y0 + 10, x0 + 42, y0 + 42, c)
                _draw_rect(slit, x0 + 4, y0 + 18, x0 + 38, y0 + 21, (14, 28, 40))
                _draw_rect(slit, x0 + 4, y0 + 28, x0 + 28, y0 + 31, (14, 28, 40))
            elif seed in (3, 7):
                _draw_rect(slit, x0, y0 + 26, x0 + 40, y0 + 44, (24, 58, 76))
    _save_png_rgb(MC3_UI_SLITS_PATH, slit)

    return {
        "mc3_screen_tactical": MC3_UI_TACTICAL_PATH,
        "mc3_screen_ops": MC3_UI_OPS_PATH,
        "mc3_tower_slit_lit": MC3_UI_SLITS_PATH,
    }


# ==============================================================================================
# 2. Layered PBR, Shadow-Bypass Glass, Razor-Thin Laser & Translucent Hologram Materials
# ==============================================================================================
def _make_shadow_bypass_glass(
    mat_name: str,
    tint: tuple[float, float, float] = (0.58, 0.78, 0.88),
    roughness: float = 0.05,
    trans_alpha: float = 0.88,
) -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (
        min(1.0, tint[0] * 0.40 + 0.60),
        min(1.0, tint[1] * 0.40 + 0.60),
        min(1.0, tint[2] * 0.40 + 0.60),
        1.0,
    )
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*tint, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = 1.48
    if bsdf.inputs.get("Transmission Weight") is not None:
        bsdf.inputs["Transmission Weight"].default_value = trans_alpha
    if bsdf.inputs.get("Alpha") is not None:
        bsdf.inputs["Alpha"].default_value = 0.24
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_textured_screen_mat(mat_name: str, img_path: str, strength: float = 2.4) -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.14
    bsdf.inputs["Metallic"].default_value = 0.05
    if bsdf.inputs.get("Emission Strength") is not None:
        bsdf.inputs["Emission Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tex = nt.nodes.new("ShaderNodeTexImage")
    key = f"mc3_mil_tex_{os.path.basename(img_path)}"
    img = bpy.data.images.get(key)
    if img is None:
        img = bpy.data.images.load(img_path, check_existing=True)
        img.name = key
    try:
        img.pack()
    except Exception:
        pass
    tex.image = img
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])
    mix_d = nt.nodes.new("ShaderNodeMix")
    mix_d.data_type = "RGBA"
    mix_d.blend_type = "MULTIPLY"
    mix_d.inputs[0].default_value = 1.0
    mix_d.inputs[7].default_value = (0.20, 0.20, 0.20, 1.0)
    nt.links.new(tex.outputs["Color"], mix_d.inputs[6])
    nt.links.new(mix_d.outputs[2], bsdf.inputs["Base Color"])
    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_translucent_emissive_mat(
    mat_name: str,
    rgb: tuple[float, float, float],
    strength: float = 5.0,
    opacity: float = 0.25,
) -> bpy.types.Material:
    """Translucent shadowless glow shader (ideal for subtle skybeams, light ribbons & holograms)."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    mix_vis.inputs["Fac"].default_value = opacity
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(transp.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_vis.inputs[2])
    # Never cast solid shadows from holographic ribbons or skybeams!
    mix_shad = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_shad.inputs["Fac"])
    nt.links.new(mix_vis.outputs["Shader"], mix_shad.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_shad.inputs[2])
    nt.links.new(mix_shad.outputs["Shader"], out.inputs["Surface"])
    return mat


def get_mc3_mil_material(slot: str, biome: str = "vesper", interior: bool = False) -> bpy.types.Material:
    """Returns a cached layered PBR material for the military_v3 citadel kit."""
    b = MC3_MIL_BIOMES[biome]
    tag = "int" if interior else "ext"
    mat_name = f"MC3M_{biome}_{tag}_{slot}"
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    climate = b["climate"]
    clim_amt = b["climate_int"] if interior else b["climate_ext"]
    wealth = 0.92 if interior else b["wealth"]
    wear = 0.14 if interior else b["wear"]

    if slot in SCREEN_SLOTS:
        tex_map = ensure_military_v3_ui_textures()
        str_map = {
            "mc3_screen_tactical": 2.4,
            "mc3_screen_ops":      2.2,
            "mc3_tower_slit_lit":  2.6,
        }
        return _make_textured_screen_mat(mat_name, tex_map[slot], strength=str_map[slot])

    if slot == "mc3_armor_dark":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["armor_dark_tint"], climate=climate, climate_amount=clim_amt * 0.40,
            wealth=wealth, wear=wear, uv_scale=0.55, triplanar=True,
            rough_bias=0.02, metallic_override=0.86, bump_strength=0.48,
        )
    if slot == "mc3_armor_slate":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["armor_slate_tint"], climate=climate, climate_amount=clim_amt * 0.45,
            wealth=wealth, wear=wear, uv_scale=0.60, triplanar=True,
            rough_bias=-0.05, metallic_override=0.88, bump_strength=0.52,
        )
    if slot == "mc3_steel_truss":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["steel_truss_tint"], climate=climate, climate_amount=clim_amt * 0.25,
            wealth=wealth * 0.85, wear=wear * 1.15, uv_scale=0.85, triplanar=True,
            rough_bias=-0.04, metallic_override=0.90, bump_strength=0.45,
        )
    if slot == "mc3_concrete":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist",
            tint=b["concrete_tint"], climate=climate, climate_amount=clim_amt * 0.72,
            wealth=wealth * 0.85, wear=wear * 1.10, uv_scale=0.25, triplanar=True,
            rough_bias=0.04, bump_strength=1.15,
        )
    if slot == "mc3_hull_plated":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["hull_plated_tint"], climate=climate, climate_amount=clim_amt * 0.50,
            wealth=wealth * 0.90, wear=wear * 1.05, uv_scale=0.55, triplanar=True,
            rough_bias=0.0, metallic_override=0.62, bump_strength=0.66,
        )
    if slot == "mc3_deck_wet":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist",
            tint=b["deck_wet_tint"], climate=climate, climate_amount=clim_amt * 0.18,
            wealth=0.86, wear=wear, uv_scale=0.38, triplanar=True,
            rough_bias=b["wet_rough_bias"], metallic_override=0.22, bump_strength=0.60,
        )
    if slot == "mc3_mech_recess":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["mech_recess_tint"], climate=climate, climate_amount=0.0,
            wealth=0.75, wear=wear * 1.2, uv_scale=1.10, triplanar=True,
            rough_bias=0.10, metallic_override=0.82, bump_strength=0.42,
        )
    if slot == "mc3_chrome_piston":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=(0.76, 0.80, 0.86), climate=climate, climate_amount=0.0,
            wealth=0.96, wear=0.08, uv_scale=1.20, triplanar=True,
            rough_bias=-0.28, metallic_override=0.96, bump_strength=0.20,
        )
    if slot == "mc3_hazard_amber":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["hazard_tint"], climate=climate, climate_amount=clim_amt * 0.15,
            wealth=0.88, wear=wear * 0.70, uv_scale=0.80, triplanar=True,
            rough_bias=0.04, metallic_override=0.14, bump_strength=0.42,
        )
    if slot == "mc3_grate":
        # Strictly recessed floor/exhaust grates & catwalk decks ONLY!
        return pbr.get_layered_material(
            mat_name, "rusty_grate",
            tint=(0.32, 0.36, 0.40), climate=climate, climate_amount=clim_amt * 0.15,
            wealth=wealth, wear=wear, uv_scale=1.20, triplanar=True,
            rough_bias=-0.04, metallic_override=0.88, bump_strength=1.10,
        )
    if slot == "mc3_composite_seat":
        # Strictly matte dark woven composite (`canvas_tarp`, metallic=0) — ZERO diamond-plate!
        return pbr.get_layered_material(
            mat_name, "canvas_tarp",
            tint=b["seat_tint"], climate=climate, climate_amount=0.0,
            wealth=0.94, wear=0.10, uv_scale=2.4, triplanar=True,
            rough_bias=0.22, metallic_override=0.0, bump_strength=0.32,
        )
    if slot == "mc3_int_wall":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["int_wall_tint"], climate=climate, climate_amount=0.0,
            wealth=0.92, wear=0.14, uv_scale=0.65, triplanar=True,
            rough_bias=0.04, metallic_override=0.76, bump_strength=0.40,
        )
    if slot == "mc3_int_floor":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist",
            tint=b["int_floor_tint"], climate=climate, climate_amount=0.0,
            wealth=0.92, wear=0.16, uv_scale=0.45, triplanar=True,
            rough_bias=-0.26, metallic_override=0.20, bump_strength=0.44,
        )
    if slot == "mc3_cable_black":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=(0.07, 0.08, 0.10), climate=climate, climate_amount=0.0,
            wealth=0.80, wear=0.25, uv_scale=1.6, triplanar=True,
            rough_bias=0.26, metallic_override=0.18, bump_strength=0.35,
        )
    if slot == "mc3_pad_surface":
        return pbr.make_scifi_pad_material(mat_name, climate=climate, wealth=wealth)
    if slot == "mc3_glass":
        return _make_shadow_bypass_glass(mat_name, tint=b["glass_tint"], roughness=0.04, trans_alpha=0.88)
    if slot == "mc3_glass_dark":
        return _make_shadow_bypass_glass(mat_name, tint=(0.14, 0.22, 0.28), roughness=0.08, trans_alpha=0.62)
    if slot == "mc3_emissive_cyan":
        return pbr.get_emissive_material(mat_name, b["cyan_color"], strength=10.5)
    if slot == "mc3_emissive_white":
        return pbr.get_emissive_material(mat_name, b["white_color"], strength=18.0)
    if slot == "mc3_emissive_red":
        return pbr.get_emissive_material(mat_name, b["red_color"], strength=14.0)
    if slot == "mc3_emissive_amber":
        return pbr.get_emissive_material(mat_name, b["amber_color"], strength=11.0)
    if slot == "mc3_emissive_warm":
        return pbr.get_emissive_material(mat_name, b["warm_color"], strength=8.5)
    if slot == "mc3_laser_red":
        return pbr.get_emissive_material(mat_name, b["red_color"], strength=24.0)
    if slot == "mc3_laser_cyan":
        return pbr.get_emissive_material(mat_name, b["cyan_color"], strength=22.0)
    if slot == "mc3_ribbon_red":
        return _make_translucent_emissive_mat(mat_name, b["red_color"], strength=2.2, opacity=0.075)
    if slot == "mc3_ribbon_cyan":
        return _make_translucent_emissive_mat(mat_name, b["cyan_color"], strength=2.0, opacity=0.065)
    if slot == "mc3_skybeam_core":
        return _make_translucent_emissive_mat(mat_name, b["skybeam_color"], strength=3.4, opacity=0.14)
    if slot == "mc3_skybeam_haze":
        return _make_translucent_emissive_mat(mat_name, b["skybeam_color"], strength=1.5, opacity=0.032)
    if slot == "mc3_holo_cyan":
        return _make_translucent_emissive_mat(mat_name, b["cyan_color"], strength=7.5, opacity=0.62)
    if slot == "mc3_holo_amber":
        return _make_translucent_emissive_mat(mat_name, b["amber_color"], strength=7.0, opacity=0.58)
    if slot == "mc3_holo_red":
        return _make_translucent_emissive_mat(mat_name, b["red_color"], strength=8.0, opacity=0.66)

    return pbr.get_layered_material(mat_name, "brushed_titanium", tint=b["armor_dark_tint"], climate=climate)


def remap_mesh_materials_for_biome(mesh: bpy.types.Mesh, biome: str, interior: bool = False) -> None:
    """Swaps every MC3M material slot on a mesh to a target planetary biome in place."""
    for i, mat in enumerate(mesh.materials):
        if mat is None:
            continue
        for slot in MC3_MIL_SLOTS:
            if mat.name.endswith(f"_{slot}") or mat.name == slot:
                mesh.materials[i] = get_mc3_mil_material(slot, biome=biome, interior=interior)
                break


# ==============================================================================================
# 3. High-Performance O(1) Subcomponent Collector (`_CitadelBuilder`)
# ==============================================================================================
def _oct_pts(r: float, cx: float = 0.0, cy: float = 0.0, phase_deg: float = 22.5) -> list[tuple[float, float]]:
    ph = math.radians(phase_deg)
    return [(cx + r * math.cos(ph + k * math.pi / 4.0), cy + r * math.sin(ph + k * math.pi / 4.0)) for k in range(8)]


def _chamfer_rect(hw: float, hd: float, c: float, cx: float = 0.0, cy: float = 0.0) -> list[tuple[float, float]]:
    c = min(c, hw * 0.48, hd * 0.48)
    return [
        (cx - hw + c, cy - hd), (cx + hw - c, cy - hd),
        (cx + hw, cy - hd + c), (cx + hw, cy + hd - c),
        (cx + hw - c, cy + hd), (cx - hw + c, cy + hd),
        (cx - hw, cy + hd - c), (cx - hw, cy - hd + c),
    ]


class _CitadelBuilder:
    """Fast O(1)-tagging multi-bucket BMesh builder with Tier A/B/C engineering subcomponent macros."""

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

    def _tag_verts_faces(self, verts: list, mat: str) -> None:
        idx = MC3_MIL_SLOT_IDX[mat]
        seen = set()
        for v in verts:
            for f in v.link_faces:
                if f not in seen:
                    seen.add(f)
                    f.material_index = idx

    def _tag_faces(self, faces: list, mat: str) -> None:
        idx = MC3_MIL_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def add_socket(self, name: str, pos: tuple[float, float, float], direction: tuple[float, float, float], tag: str = "wall_edge") -> None:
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

    # ---------- Primitive Builders (O(1) face tagging!) ----------
    def add_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str,
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        bm = self._bm(bucket)
        m = (
            Matrix.Translation(Vector(center))
            @ Euler(rot, "XYZ").to_matrix().to_4x4()
            @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        )
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        self._tag_verts_faces(res["verts"], mat)

    def add_beam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        w: float,
        h: float,
        mat: str,
        bucket: str = "frame",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        length = axis.length
        if length < 1e-5:
            return
        mid = (v0 + v1) * 0.5
        quat = Vector((0.0, 0.0, 1.0)).rotation_difference(axis.normalized())
        m = Matrix.Translation(mid) @ quat.to_matrix().to_4x4() @ Matrix.Diagonal((w, h, length, 1.0))
        bm = self._bm(bucket)
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        self._tag_verts_faces(res["verts"], mat)

    def add_cyl(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        r0: float,
        r1: float | None = None,
        mat: str = "mc3_armor_dark",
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
        self._tag_verts_faces(res["verts"], mat)

    def add_sphere(
        self,
        center: tuple[float, float, float],
        radius: float,
        mat: str,
        bucket: str = "sculpt",
        u_segs: int = 24,
        v_segs: int = 14,
        scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
    ) -> None:
        bm = self._bm(bucket)
        m = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        res = bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=radius, matrix=m)
        self._tag_verts_faces(res["verts"], mat)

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
        for loop in (list(reversed(bot)), top):
            try:
                faces.append(bm.faces.new(loop))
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
        bot_xy: list[tuple[float, float]],
        top_xy: list[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str,
        bucket: str = "chunky",
    ) -> None:
        bm = self._bm(bucket)
        n = len(bot_xy)
        bot = [bm.verts.new(Vector((x, y, z0))) for x, y in bot_xy]
        top = [bm.verts.new(Vector((x, y, z1))) for x, y in top_xy]
        faces = []
        for loop in (list(reversed(bot)), top):
            try:
                faces.append(bm.faces.new(loop))
            except ValueError:
                pass
        for i in range(n):
            j = (i + 1) % n
            try:
                faces.append(bm.faces.new([bot[i], bot[j], top[j], top[i]]))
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
        for loop in (v0, list(reversed(v1))):
            try:
                faces.append(bm.faces.new(loop))
            except ValueError:
                pass
        for i in range(n):
            j = (i + 1) % n
            try:
                faces.append(bm.faces.new([v0[i], v1[i], v1[j], v0[j]]))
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
        for loop in (list(reversed(v0)), v1):
            try:
                faces.append(bm.faces.new(loop))
            except ValueError:
                pass
        for i in range(n):
            j = (i + 1) % n
            try:
                faces.append(bm.faces.new([v0[i], v0[j], v1[j], v1[i]]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_ring(
        self,
        cx: float,
        cy: float,
        r_outer: float,
        r_inner: float,
        z0: float,
        z1: float,
        mat: str,
        bucket: str = "plate",
        segs: int = 16,
        phase_deg: float = 0.0,
    ) -> None:
        bm = self._bm(bucket)
        ph = math.radians(phase_deg)
        ob, ot, ib, it = [], [], [], []
        for s in range(segs):
            a = ph + 2.0 * math.pi * s / segs
            ca, sa = math.cos(a), math.sin(a)
            ob.append(bm.verts.new(Vector((cx + ca * r_outer, cy + sa * r_outer, z0))))
            ot.append(bm.verts.new(Vector((cx + ca * r_outer, cy + sa * r_outer, z1))))
            ib.append(bm.verts.new(Vector((cx + ca * r_inner, cy + sa * r_inner, z0))))
            it.append(bm.verts.new(Vector((cx + ca * r_inner, cy + sa * r_inner, z1))))
        faces = []
        for s in range(segs):
            sn = (s + 1) % segs
            for quad in (
                [ob[s], ob[sn], ot[sn], ot[s]],
                [ib[sn], ib[s], it[s], it[sn]],
                [ot[s], ot[sn], it[sn], it[s]],
                [ib[s], ib[sn], ob[sn], ob[s]],
            ):
                try:
                    faces.append(bm.faces.new(quad))
                except ValueError:
                    pass
        self._tag_faces(faces, mat)

    def add_tube_path(
        self,
        pts: list[tuple[float, float, float]],
        radius: float,
        mat: str = "mc3_cable_black",
        bucket: str = "sculpt",
        segs: int = 12,
    ) -> None:
        """Sweeps a smooth cylindrical tube along a 3D polyline."""
        if len(pts) < 2:
            return
        bm = self._bm(bucket)
        vecs = [Vector(p) for p in pts]
        rings = []
        for i, p in enumerate(vecs):
            if i == 0:
                t = (vecs[1] - vecs[0]).normalized()
            elif i == len(vecs) - 1:
                t = (vecs[-1] - vecs[-2]).normalized()
            else:
                t = (vecs[i + 1] - vecs[i - 1]).normalized()
            if t.length < 1e-6:
                t = Vector((0.0, 0.0, 1.0))
            ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.9 else Vector((1.0, 0.0, 0.0))
            u = t.cross(ref).normalized()
            v = t.cross(u).normalized()
            ring = []
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                ring.append(bm.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * radius))
            rings.append(ring)
        faces = []
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for s in range(segs):
                sn = (s + 1) % segs
                try:
                    faces.append(bm.faces.new([r0[s], r0[sn], r1[sn], r1[s]]))
                except ValueError:
                    pass
        try:
            faces.append(bm.faces.new(list(reversed(rings[0]))))
            faces.append(bm.faces.new(rings[-1]))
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
        self.screen_quads.append(([tuple(c + (rot_m @ p)) for p in local_pts], mat))

    # ==========================================================================================
    # Tier A / B / C High-Density Mechanical & Architectural Subcomponent Macros!
    # ==========================================================================================
    def add_i_beam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        depth: float = 0.42,
        flange_w: float = 0.28,
        mat: str = "mc3_steel_truss",
        up_hint: tuple[float, float, float] = (0.0, 0.0, 1.0),
        stiffeners: int = 0,
    ) -> None:
        """True 3-piece steel I-beam (web + top/bottom flanges + optional web stiffener plates)."""
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        L = axis.length
        if L < 1e-4:
            return
        t = axis.normalized()
        up = Vector(up_hint)
        if abs(t.dot(up)) > 0.94:
            up = Vector((1.0, 0.0, 0.0))
        side = t.cross(up).normalized()
        up = side.cross(t).normalized()
        rot_m = Matrix((side, up, t)).transposed().to_4x4()
        mid = (v0 + v1) * 0.5

        tf = max(0.03, depth * 0.16)
        tw = max(0.025, flange_w * 0.22)
        bm = self._bm("frame")
        for off_u, sx, sy in (
            (0.0, tw, depth - tf),
            (+(depth - tf) * 0.5, flange_w, tf),
            (-(depth - tf) * 0.5, flange_w, tf),
        ):
            m = Matrix.Translation(mid + up * off_u) @ rot_m @ Matrix.Diagonal((sx, sy, L, 1.0))
            res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
            self._tag_verts_faces(res["verts"], mat)
        if stiffeners > 0:
            bm_f = self._bm("fine")
            for k in range(stiffeners):
                frac = (k + 1) / (stiffeners + 1)
                sp = v0.lerp(v1, frac)
                m = Matrix.Translation(sp) @ rot_m @ Matrix.Diagonal((flange_w * 0.92, depth - tf * 1.8, 0.035, 1.0))
                res = bmesh.ops.create_cube(bm_f, size=1.0, matrix=m)
                self._tag_verts_faces(res["verts"], "mc3_mech_recess")

    def add_warren_truss(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        depth: float,
        width: float,
        n_bays: int,
        mat_chord: str = "mc3_steel_truss",
        mat_diag: str = "mc3_armor_dark",
        mat_gusset: str = "mc3_armor_slate",
        taper_end_depth: float | None = None,
        add_bolts: bool = True,
    ) -> None:
        """Colossal 3D Warren steel truss girder (top/bottom chords, diagonals, verticals, gussets & bolts)."""
        v0, v1 = Vector(p0), Vector(p1)
        span = v1 - v0
        L = span.length
        if L < 0.2 or n_bays < 1:
            return
        t = span.normalized()
        up = Vector((0.0, 0.0, 1.0))
        side = t.cross(up).normalized()
        d1 = taper_end_depth if taper_end_depth is not None else depth

        def pt_top(f: float, s_sign: float) -> tuple[float, float, float]:
            p = v0.lerp(v1, f) + side * (s_sign * width * 0.5)
            return (p.x, p.y, p.z)

        def pt_bot(f: float, s_sign: float) -> tuple[float, float, float]:
            d = depth * (1.0 - f) + d1 * f
            p = v0.lerp(v1, f) + side * (s_sign * width * 0.5) - up * d
            return (p.x, p.y, p.z)

        chord_sz = max(0.14, min(0.38, width * 0.34))
        diag_sz = chord_sz * 0.68
        # Top and bottom longitudinal I-beam chords on both sides
        for s in (-1.0, 1.0):
            self.add_i_beam(pt_top(0.0, s), pt_top(1.0, s), depth=chord_sz * 1.2, flange_w=chord_sz, mat=mat_chord)
            self.add_i_beam(pt_bot(0.0, s), pt_bot(1.0, s), depth=chord_sz * 1.2, flange_w=chord_sz, mat=mat_chord)

        # Bays: verticals, Warren diagonals, lateral cross-bracing, gusset plates & bolt heads!
        for i in range(n_bays + 1):
            f = i / n_bays
            # Vertical posts + lateral tie beams
            for s in (-1.0, 1.0):
                self.add_beam(pt_top(f, s), pt_bot(f, s), diag_sz, diag_sz, mat=mat_chord, bucket="frame")
                # Gusset plate + bolts at top and bottom node
                for node in (pt_top(f, s), pt_bot(f, s)):
                    nv = Vector(node)
                    self.add_box(tuple(nv), (chord_sz * 1.55, chord_sz * 1.55, chord_sz * 1.35), mat=mat_gusset, bucket="fine")
                    if add_bolts:
                        for bo in (-0.36, 0.36):
                            bp = nv + t * (bo * chord_sz) + side * (s * chord_sz * 0.58)
                            self.add_cyl(
                                tuple(bp - side * 0.02), tuple(bp + side * 0.045),
                                chord_sz * 0.14, chord_sz * 0.14, mat="mc3_mech_recess", bucket="fine", segs=6,
                            )
            # Transverse struts connecting left & right chords
            self.add_beam(pt_top(f, -1.0), pt_top(f, 1.0), diag_sz * 0.85, diag_sz * 0.85, mat=mat_diag, bucket="frame")
            self.add_beam(pt_bot(f, -1.0), pt_bot(f, 1.0), diag_sz * 0.85, diag_sz * 0.85, mat=mat_diag, bucket="frame")

            if i < n_bays:
                fn = (i + 1) / n_bays
                for s in (-1.0, 1.0):
                    if i % 2 == 0:
                        self.add_beam(pt_top(f, s), pt_bot(fn, s), diag_sz, diag_sz, mat=mat_diag, bucket="frame")
                    else:
                        self.add_beam(pt_bot(f, s), pt_top(fn, s), diag_sz, diag_sz, mat=mat_diag, bucket="frame")
                # Bottom plan diagonal X-brace
                self.add_beam(pt_bot(f, -1.0), pt_bot(fn, 1.0), diag_sz * 0.65, diag_sz * 0.65, mat=mat_diag, bucket="frame")

    def add_recessed_armor_bay(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float = 0.28,
        facing: str = "-Y",
        mat_frame: str = "mc3_armor_dark",
        mat_panel: str = "mc3_armor_slate",
        n_panels_x: int = 2,
        n_panels_z: int = 2,
        add_bolts: bool = True,
        accent_bar: str | None = None,
    ) -> None:
        """Tier B/C recessed bevelled cladding bay with dark panel-gap backing & corner bolts."""
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        rm = Euler((0.0, 0.0, rot_z), "XYZ").to_matrix()
        c = Vector(center)

        def loc(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
            return tuple(c + (rm @ Vector((lx, ly, lz))))

        # Dark recessed backplate
        self.add_box(loc(0.0, depth * 0.30, 0.0), (width - 0.14, depth * 0.40, height - 0.14), mat="mc3_mech_recess", bucket="plate", rot=(0.0, 0.0, rot_z))
        # Outer stepped surround frame
        ft = max(0.08, min(0.18, min(width, height) * 0.07))
        self.add_box(loc(0.0, 0.0, +height * 0.5 - ft * 0.5), (width, depth, ft), mat=mat_frame, bucket="chunky", rot=(0.0, 0.0, rot_z))
        self.add_box(loc(0.0, 0.0, -height * 0.5 + ft * 0.5), (width, depth, ft), mat=mat_frame, bucket="chunky", rot=(0.0, 0.0, rot_z))
        self.add_box(loc(-width * 0.5 + ft * 0.5, 0.0, 0.0), (ft, depth, height - 2 * ft), mat=mat_frame, bucket="chunky", rot=(0.0, 0.0, rot_z))
        self.add_box(loc(+width * 0.5 - ft * 0.5, 0.0, 0.0), (ft, depth, height - 2 * ft), mat=mat_frame, bucket="chunky", rot=(0.0, 0.0, rot_z))

        # Recessed bevelled sub-panels separated by crisp dark panel gaps
        gap = 0.055
        iw = width - 2.0 * ft - gap * (n_panels_x + 1)
        ih = height - 2.0 * ft - gap * (n_panels_z + 1)
        pw = iw / max(n_panels_x, 1)
        ph = ih / max(n_panels_z, 1)
        for ix in range(n_panels_x):
            for iz in range(n_panels_z):
                px = -width * 0.5 + ft + gap + (ix + 0.5) * pw + ix * gap
                pz = -height * 0.5 + ft + gap + (iz + 0.5) * ph + iz * gap
                self.add_box(loc(px, -depth * 0.04, pz), (pw, depth * 0.34, ph), mat=mat_panel, bucket="plate", rot=(0.0, 0.0, rot_z))
                # Inner step trim rib
                self.add_box(loc(px, -depth * 0.16, pz), (pw * 0.72, depth * 0.14, ph * 0.58), mat=mat_frame, bucket="frame", rot=(0.0, 0.0, rot_z))
                if add_bolts:
                    for bx in (-0.38, 0.38):
                        for bz in (-0.38, 0.38):
                            bp = loc(px + bx * pw, -depth * 0.24, pz + bz * ph)
                            self.add_box(bp, (0.045, 0.04, 0.045), mat="mc3_mech_recess", bucket="fine", rot=(0.0, 0.0, rot_z))
        if accent_bar:
            self.add_box(loc(0.0, -depth * 0.36, +height * 0.5 - ft * 1.15), (width - 2.4 * ft, 0.05, 0.09), mat=accent_bar, bucket="raw", rot=(0.0, 0.0, rot_z))

    def add_hvac_louver_unit(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float = 0.32,
        facing: str = "-Y",
        n_vanes: int = 8,
    ) -> None:
        """Tier B/C recessed multi-vane HVAC exhaust louver housing with shroud & bolts."""
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        rm = Euler((0.0, 0.0, rot_z), "XYZ").to_matrix()
        c = Vector(center)

        def loc(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
            return tuple(c + (rm @ Vector((lx, ly, lz))))

        t = max(0.06, min(0.11, width * 0.05))
        # Dark recessed interior plenum
        self.add_box(loc(0.0, depth * 0.34, 0.0), (width - 2 * t, depth * 0.32, height - 2 * t), mat="mc3_mech_recess", bucket="raw", rot=(0.0, 0.0, rot_z))
        # Outer bolted shroud frame
        self.add_box(loc(0.0, 0.0, +height * 0.5 - t * 0.5), (width, depth, t), mat="mc3_armor_dark", bucket="frame", rot=(0.0, 0.0, rot_z))
        self.add_box(loc(0.0, 0.0, -height * 0.5 + t * 0.5), (width, depth, t), mat="mc3_armor_dark", bucket="frame", rot=(0.0, 0.0, rot_z))
        self.add_box(loc(-width * 0.5 + t * 0.5, 0.0, 0.0), (t, depth, height - 2 * t), mat="mc3_armor_dark", bucket="frame", rot=(0.0, 0.0, rot_z))
        self.add_box(loc(+width * 0.5 - t * 0.5, 0.0, 0.0), (t, depth, height - 2 * t), mat="mc3_armor_dark", bucket="frame", rot=(0.0, 0.0, rot_z))
        # Center vertical mullion
        self.add_box(loc(0.0, -depth * 0.08, 0.0), (t * 0.75, depth * 0.75, height - 2 * t), mat="mc3_steel_truss", bucket="frame", rot=(0.0, 0.0, rot_z))
        # Angled louver vanes
        ih = height - 2 * t
        for i in range(n_vanes):
            vz = -ih * 0.5 + (i + 0.5) * (ih / n_vanes)
            self.add_box(loc(0.0, -depth * 0.06, vz), (width - 2.1 * t, depth * 0.68, 0.028), mat="mc3_armor_slate", bucket="fine", rot=(0.52, 0.0, rot_z))
        # Shroud flange bolts
        for sx in (-1.0, 1.0):
            for sz in (-0.42, 0.0, 0.42):
                self.add_box(loc(sx * (width * 0.5 - t * 0.5), -depth * 0.52, sz * height), (0.04, 0.035, 0.04), mat="mc3_chrome_piston", bucket="fine", rot=(0.0, 0.0, rot_z))

    def add_pipe_bundle(
        self,
        pts: list[tuple[float, float, float]],
        n_pipes: int = 3,
        pipe_r: float = 0.075,
        spacing: float = 0.20,
        offset_dir: tuple[float, float, float] = (1.0, 0.0, 0.0),
        mat_pipe: str = "mc3_steel_truss",
        mat_clamp: str = "mc3_armor_slate",
        n_clamps: int = 4,
    ) -> None:
        """Tier C parallel hydraulic/fuel pipe bundle with bolted pipe-clamp brackets."""
        od = Vector(offset_dir).normalized()
        for k in range(n_pipes):
            off = od * ((k - (n_pipes - 1) * 0.5) * spacing)
            r = pipe_r * (1.0 if k % 2 == 0 else 0.78)
            p_list = [tuple(Vector(p) + off) for p in pts]
            self.add_tube_path(p_list, r, mat=mat_pipe if k != 1 else "mc3_cable_black", bucket="sculpt", segs=10)
        # Bolted clamp collars along segments
        if len(pts) >= 2 and n_clamps > 0:
            total_span = (n_pipes - 1) * spacing + pipe_r * 3.4
            for seg_i in range(len(pts) - 1):
                a, b = Vector(pts[seg_i]), Vector(pts[seg_i + 1])
                axis = b - a
                if axis.length < 0.4:
                    continue
                clamps_here = max(1, n_clamps // max(len(pts) - 1, 1))
                for c_i in range(clamps_here):
                    frac = (c_i + 0.5) / clamps_here
                    cp = a.lerp(b, frac)
                    u = axis.normalized()
                    w_vec = u.cross(od)
                    if w_vec.length < 1e-4:
                        w_vec = Vector((0.0, 1.0, 0.0))
                    w_vec.normalize()
                    # Clamp bracket bar spanning all pipes
                    p_l = cp - od * (total_span * 0.5)
                    p_r = cp + od * (total_span * 0.5)
                    self.add_beam(tuple(p_l), tuple(p_r), pipe_r * 2.6, 0.09, mat=mat_clamp, bucket="fine")
                    # Clamp rings around each pipe
                    for k in range(n_pipes):
                        off = od * ((k - (n_pipes - 1) * 0.5) * spacing)
                        pc = cp + off
                        self.add_cyl(tuple(pc - u * 0.045), tuple(pc + u * 0.045), pipe_r * 1.32, pipe_r * 1.32, mat=mat_clamp, bucket="fine", segs=10)

    def add_hydraulic_piston(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        r_cyl: float = 0.14,
        r_rod: float = 0.085,
        mat_cyl: str = "mc3_armor_dark",
    ) -> None:
        """Tier C telescopic hydraulic actuator with clevis mounts, collar seals & chrome rod."""
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        L = axis.length
        if L < 0.1:
            return
        u = axis.normalized()
        mid = v0.lerp(v1, 0.56)
        # Base clevis & flange
        self.add_cyl(tuple(v0), tuple(v0 + u * (L * 0.08)), r_cyl * 1.45, r_cyl * 1.45, mat="mc3_armor_slate", bucket="fine", segs=12)
        # Main hydraulic cylinder barrel
        self.add_cyl(tuple(v0 + u * (L * 0.06)), tuple(mid), r_cyl, r_cyl, mat=mat_cyl, bucket="frame", segs=14)
        # Stepped gland seal collar
        self.add_cyl(tuple(mid - u * 0.08), tuple(mid + u * 0.08), r_cyl * 1.24, r_cyl * 1.24, mat="mc3_hazard_amber", bucket="fine", segs=14)
        # Polished chrome piston rod
        self.add_cyl(tuple(mid), tuple(v1 - u * (L * 0.06)), r_rod, r_rod, mat="mc3_chrome_piston", bucket="sculpt", segs=14)
        # Top clevis lug
        self.add_cyl(tuple(v1 - u * (L * 0.08)), tuple(v1), r_cyl * 1.25, r_cyl * 1.25, mat="mc3_armor_slate", bucket="fine", segs=12)

    def add_catwalk_run(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float = 1.4,
        rail_left: bool = True,
        rail_right: bool = True,
        brackets: bool = True,
    ) -> None:
        """Tier B/C steel maintenance catwalk with I-beam side stringers, grate deck, stanchions & double handrails."""
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        L = axis.length
        if L < 0.4:
            return
        t = axis.normalized()
        up = Vector((0.0, 0.0, 1.0))
        side = t.cross(up).normalized()
        hw = width * 0.5
        mid = (v0 + v1) * 0.5
        rot_z = math.atan2(t.y, t.x)

        # Side steel stringer beams
        for s in (-1.0, 1.0):
            a = v0 + side * (s * hw)
            b = v1 + side * (s * hw)
            self.add_beam(tuple(a), tuple(b), 0.10, 0.18, mat="mc3_steel_truss", bucket="frame")
        # Recessed grate deck
        self.add_box(tuple(mid), (L, width - 0.14, 0.07), mat="mc3_grate", bucket="raw", rot=(0.0, 0.0, rot_z))
        # Transverse floor cross-ribs every ~1.2m
        n_ribs = max(2, int(L / 1.25))
        for i in range(n_ribs + 1):
            f = i / n_ribs
            c = v0.lerp(v1, f)
            self.add_beam(tuple(c - side * hw), tuple(c + side * hw), 0.07, 0.11, mat="mc3_steel_truss", bucket="fine")
            if brackets and i % 2 == 0:
                self.add_beam(tuple(c - side * hw - up * 0.85), tuple(c + side * (hw * 0.85) - up * 0.08), 0.10, 0.12, mat="mc3_steel_truss", bucket="frame")

        # Stanchions, kickplates & double handrails
        n_posts = max(2, int(L / 1.6))
        for side_flag, s in ((rail_left, -1.0), (rail_right, 1.0)):
            if not side_flag:
                continue
            # Top & mid rails + toe kickplate
            for rz, r_rad in ((1.08, 0.032), (0.58, 0.024)):
                self.add_cyl(
                    tuple(v0 + side * (s * hw) + up * rz),
                    tuple(v1 + side * (s * hw) + up * rz),
                    r_rad, r_rad, mat="mc3_armor_slate", bucket="fine", segs=8,
                )
            self.add_beam(
                tuple(v0 + side * (s * hw) + up * 0.14),
                tuple(v1 + side * (s * hw) + up * 0.14),
                0.03, 0.14, mat="mc3_hazard_amber", bucket="fine",
            )
            for i in range(n_posts + 1):
                f = i / n_posts
                base = v0.lerp(v1, f) + side * (s * hw)
                self.add_beam(tuple(base), tuple(base + up * 1.12), 0.055, 0.055, mat="mc3_steel_truss", bucket="fine")

    def add_floodlight_cage(
        self,
        pos: tuple[float, float, float],
        yaw: float = 0.0,
        pitch: float = -0.35,
        count: int = 2,
        scale: float = 1.0,
        lens_mat: str = "mc3_emissive_white",
    ) -> None:
        """Tier C multi-lamp articulated floodlight array with louver hood, heat-sink fins & cage."""
        c = Vector(pos)
        rm = Euler((pitch, 0.0, yaw), "XYZ").to_matrix()

        def loc(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
            return tuple(c + (rm @ Vector((lx * scale, ly * scale, lz * scale))))

        # Mounting yoke crossbar
        span = (count * 0.68 + 0.18) * scale
        self.add_box(loc(0.0, 0.18, 0.0), (span, 0.12 * scale, 0.12 * scale), mat="mc3_steel_truss", bucket="frame", rot=(pitch, 0.0, yaw))
        for k in range(count):
            ox = (k - (count - 1) * 0.5) * 0.68
            # Lamp housing body
            self.add_box(loc(ox, 0.0, 0.0), (0.56 * scale, 0.34 * scale, 0.36 * scale), mat="mc3_armor_dark", bucket="frame", rot=(pitch, 0.0, yaw))
            # Glowing recessed optical lens
            self.add_box(loc(ox, -0.17, 0.0), (0.46 * scale, 0.04 * scale, 0.26 * scale), mat=lens_mat, bucket="raw", rot=(pitch, 0.0, yaw))
            # Glare louver hood (top & sides)
            self.add_box(loc(ox, -0.24, +0.18), (0.56 * scale, 0.18 * scale, 0.035 * scale), mat="mc3_armor_slate", bucket="fine", rot=(pitch, 0.0, yaw))
            self.add_box(loc(ox, -0.24, -0.18), (0.56 * scale, 0.18 * scale, 0.035 * scale), mat="mc3_armor_slate", bucket="fine", rot=(pitch, 0.0, yaw))
            # Rear cooling heat-sink fins
            for f_i in range(4):
                fx = ox - 0.18 + f_i * 0.12
                self.add_box(loc(fx, 0.20, 0.0), (0.025 * scale, 0.10 * scale, 0.30 * scale), mat="mc3_mech_recess", bucket="fine", rot=(pitch, 0.0, yaw))

    def add_comms_mast(self, base_pos: tuple[float, float, float], height: float = 9.0, dish_yaw: float = 0.4) -> None:
        """Tier C aerospace lattice comms mast with parabolic dish, feedhorn, whip dipoles & strobe."""
        bx, by, bz = base_pos
        # Heavy bolted base plate
        self.add_prism(_oct_pts(0.62, bx, by), bz, bz + 0.32, mat="mc3_armor_dark", bucket="frame")
        # 3-leg tapered lattice mast
        r0, r1 = 0.42, 0.12
        n_tiers = max(4, int(height / 1.4))
        legs_prev = None
        for ti in range(n_tiers + 1):
            frac = ti / n_tiers
            r = r0 * (1.0 - frac) + r1 * frac
            z = bz + 0.30 + frac * (height * 0.72)
            pts = [(bx + r * math.cos(k * 2.0 * math.pi / 3.0), by + r * math.sin(k * 2.0 * math.pi / 3.0), z) for k in range(3)]
            for k in range(3):
                self.add_cyl(pts[k], pts[(k + 1) % 3], 0.035, 0.035, mat="mc3_steel_truss", bucket="fine", segs=6)
            if legs_prev is not None:
                for k in range(3):
                    self.add_cyl(legs_prev[k], pts[k], 0.048, 0.042, mat="mc3_steel_truss", bucket="fine", segs=8)
                    self.add_cyl(legs_prev[k], pts[(k + 1) % 3], 0.026, 0.026, mat="mc3_armor_slate", bucket="fine", segs=6)
            legs_prev = pts
        # Upper whip spire + dipole crossbars + red aviation strobe
        z_mid = bz + 0.30 + height * 0.72
        z_top = bz + height
        self.add_cyl((bx, by, z_mid), (bx, by, z_top), 0.085, 0.028, mat="mc3_armor_slate", bucket="fine", segs=10)
        for dz in (0.35, 0.65):
            zc = z_mid + (z_top - z_mid) * dz
            self.add_cyl((bx - 0.72, by, zc), (bx + 0.72, by, zc), 0.022, 0.022, mat="mc3_chrome_piston", bucket="fine", segs=6)
            self.add_cyl((bx, by - 0.72, zc), (bx, by + 0.72, zc), 0.022, 0.022, mat="mc3_chrome_piston", bucket="fine", segs=6)
        self.add_sphere((bx, by, z_top + 0.14), 0.13, mat="mc3_emissive_red", bucket="raw", u_segs=12, v_segs=8)

        # Parabolic microwave dish mounted mid-mast
        dz_dish = bz + height * 0.48
        dx, dy = math.cos(dish_yaw), math.sin(dish_yaw)
        dc = Vector((bx + dx * 0.65, by + dy * 0.65, dz_dish))
        self.add_cyl((bx, by, dz_dish), tuple(dc), 0.09, 0.09, mat="mc3_armor_dark", bucket="fine", segs=8)
        # Stepped dish reflector + feedhorn tripod
        self.add_cyl(tuple(dc - Vector((dx, dy, 0.0)) * 0.08), tuple(dc + Vector((dx, dy, 0.0)) * 0.14), 0.35, 1.05, mat="mc3_armor_slate", bucket="frame", segs=16)
        self.add_cyl(tuple(dc + Vector((dx, dy, 0.0)) * 0.12), tuple(dc + Vector((dx, dy, 0.0)) * 0.22), 1.05, 1.12, mat="mc3_armor_dark", bucket="fine", segs=16)
        tip = dc + Vector((dx, dy, 0.0)) * 0.88
        self.add_sphere(tuple(tip), 0.14, mat="mc3_mech_recess", bucket="sculpt", u_segs=10, v_segs=8)
        for s_ang in (0.0, 2.094, 4.188):
            rim_off = Vector((-dy * math.cos(s_ang), dx * math.cos(s_ang), math.sin(s_ang))) * 0.88
            self.add_cyl(tuple(dc + Vector((dx, dy, 0.0)) * 0.16 + rim_off), tuple(tip), 0.024, 0.024, mat="mc3_chrome_piston", bucket="fine", segs=6)

    def add_tiedown_pit(self, cx: float, cy: float, z: float) -> None:
        """Tier C recessed carrier deck ship tie-down pit with cross-pin & perimeter bolts."""
        self.add_box((cx, cy, z + 0.025), (0.86, 0.86, 0.05), mat="mc3_armor_dark", bucket="fine")
        self.add_box((cx, cy, z + 0.032), (0.62, 0.62, 0.04), mat="mc3_mech_recess", bucket="raw")
        self.add_cyl((cx - 0.26, cy, z + 0.042), (cx + 0.26, cy, z + 0.042), 0.045, 0.045, mat="mc3_chrome_piston", bucket="fine", segs=8)
        self.add_cyl((cx, cy - 0.26, z + 0.042), (cx, cy + 0.26, z + 0.042), 0.045, 0.045, mat="mc3_chrome_piston", bucket="fine", segs=8)
        for sx in (-0.36, 0.36):
            for sy in (-0.36, 0.36):
                self.add_box((cx + sx, cy + sy, z + 0.055), (0.06, 0.06, 0.03), mat="mc3_hazard_amber", bucket="fine")

    def add_bolted_flange_ring(self, cx: float, cy: float, z: float, r_in: float, r_out: float, h: float = 0.22, n_bolts: int = 12) -> None:
        """Tier C heavy bolted structural collar flange with ring of hex bolt heads."""
        self.add_ring(cx, cy, r_out, r_in, z, z + h, mat="mc3_armor_slate", bucket="frame", segs=max(12, n_bolts))
        r_mid = (r_in + r_out) * 0.52
        for k in range(n_bolts):
            a = 2.0 * math.pi * k / n_bolts
            bx, by = cx + r_mid * math.cos(a), cy + r_mid * math.sin(a)
            self.add_cyl((bx, by, z + h - 0.01), (bx, by, z + h + 0.075), 0.065, 0.065, mat="mc3_mech_recess", bucket="fine", segs=6)

    # ---------- Finalize, Bevel, Weighted Normals, UVs & Collision ----------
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
            if m is not None and m.name.endswith("mc3_pad_surface")
        }
        screen_mat_indices = {
            i for i, m in enumerate(mesh.materials)
            if m is not None and any(m.name.endswith(s) for s in SCREEN_SLOTS)
        }
        pad_span = self.pad_uv_span or 24.0
        pad_half = pad_span * 0.5
        for f in bm.faces:
            if f.material_index in screen_mat_indices:
                continue
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            if f.material_index in pad_mat_indices and az >= ax and az >= ay:
                for lp in f.loops:
                    c = lp.vert.co
                    lp[uv_layer].uv = ((c.x + pad_half) / pad_span, (c.y + pad_half) / pad_span)
            elif az >= ax and az >= ay:
                for lp in f.loops:
                    c = lp.vert.co
                    lp[uv_layer].uv = (c.x * 0.25, c.y * 0.25)
            elif ax >= ay:
                for lp in f.loops:
                    c = lp.vert.co
                    lp[uv_layer].uv = (c.y * 0.25, c.z * 0.25)
            else:
                for lp in f.loops:
                    c = lp.vert.co
                    lp[uv_layer].uv = (c.x * 0.25, c.z * 0.25)
        bm.to_mesh(mesh)
        bm.free()

    def finalize(self, biome: str = "vesper", interior: bool = False) -> tuple[bpy.types.Object, bpy.types.Object | None, dict[str, Any]]:
        mats = [get_mc3_mil_material(slot, biome=biome, interior=interior) for slot in MC3_MIL_SLOTS]
        temp_objs: list[bpy.types.Object] = []

        if self.screen_quads:
            bm_sc = bmesh.new()
            uv_layer = bm_sc.loops.layers.uv.verify()
            uv_corners = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
            for pts, mat_slot in self.screen_quads:
                verts = [bm_sc.verts.new(Vector(p)) for p in pts]
                try:
                    f = bm_sc.faces.new(verts)
                    f.material_index = MC3_MIL_SLOT_IDX[mat_slot]
                    for lp, uv in zip(f.loops, uv_corners):
                        lp[uv_layer].uv = uv
                except ValueError:
                    pass
            mesh_sc = bpy.data.meshes.new(f"{self.name}_screen")
            bm_sc.to_mesh(mesh_sc)
            bm_sc.free()
            for m in mats:
                mesh_sc.materials.append(m)
            obj_sc = bpy.data.objects.new(f"{self.name}_screen", mesh_sc)
            bpy.context.collection.objects.link(obj_sc)
            temp_objs.append(obj_sc)

        for bucket_name, bm in self.buckets.items():
            if len(bm.verts) == 0:
                bm.free()
                continue
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
            mesh = bpy.data.meshes.new(f"{self.name}_{bucket_name}")
            bm.to_mesh(mesh)
            bm.free()
            for m in mats:
                mesh.materials.append(m)
            obj = bpy.data.objects.new(f"{self.name}_{bucket_name}", mesh)
            bpy.context.collection.objects.link(obj)

            bw, segs, ang = MC3_MIL_BUCKETS.get(bucket_name, (0.0, 0, 32.0))
            if bw > 0.0 and segs > 0:
                try:
                    self._apply_mod(
                        obj, "BEVEL",
                        width=bw,
                        segments=segs,
                        limit_method="ANGLE",
                        angle_limit=math.radians(ang),
                        miter_outer="MITER_ARC",
                        harden_normals=False,
                        use_clamp_overlap=True,
                    )
                except Exception:
                    pass
            try:
                mesh = obj.data
                mesh.shade_smooth()
                mesh.set_sharp_from_angle(angle=math.radians(ang if bw == 0.0 else max(ang, 42.0)))
                self._apply_mod(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=65, mode="FACE_AREA")
            except Exception:
                pass
            temp_objs.append(obj)

        if not temp_objs:
            empty_m = bpy.data.meshes.new(self.name)
            main_obj = bpy.data.objects.new(self.name, empty_m)
            bpy.context.collection.objects.link(main_obj)
        elif len(temp_objs) == 1:
            main_obj = temp_objs[0]
            main_obj.name = self.name
            main_obj.data.name = self.name
        else:
            bpy.ops.object.select_all(action="DESELECT")
            for o in temp_objs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = temp_objs[0]
            bpy.ops.object.join()
            main_obj = bpy.context.view_layer.objects.active
            main_obj.name = self.name
            main_obj.data.name = self.name

        # Prune unused material slots cleanly (restore remapped polygon material_index AFTER clear!)
        mesh = main_obj.data
        used_idx = sorted({p.material_index for p in mesh.polygons})
        remap = {old_i: new_i for new_i, old_i in enumerate(used_idx)}
        new_mats = [mesh.materials[i] for i in used_idx if i < len(mesh.materials)]
        remapped_indices = [remap.get(p.material_index, 0) for p in mesh.polygons]
        mesh.materials.clear()
        for m in new_mats:
            mesh.materials.append(m)
        if remapped_indices:
            mesh.polygons.foreach_set("material_index", remapped_indices)

        self._project_uvs(mesh)
        mesh.update()
        mesh.calc_loop_triangles()
        tris = len(mesh.loop_triangles)
        verts = len(mesh.vertices)
        if verts > 0:
            xs = [v.co.x for v in mesh.vertices]
            ys = [v.co.y for v in mesh.vertices]
            zs = [v.co.z for v in mesh.vertices]
            bmin = [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)]
            bmax = [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)]
        else:
            bmin, bmax = [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]

        # Build collision mesh object
        col_obj = None
        if self.colliders:
            bm_c = bmesh.new()
            for cdef in self.colliders:
                vs = [bm_c.verts.new(Vector(p)) for p in cdef["pts"]]
                for fidx in cdef["faces"]:
                    try:
                        bm_c.faces.new([vs[k] for k in fidx])
                    except ValueError:
                        pass
            bmesh.ops.recalc_face_normals(bm_c, faces=list(bm_c.faces))
            cmesh = bpy.data.meshes.new(f"{self.name}_c")
            bm_c.to_mesh(cmesh)
            bm_c.free()
            col_obj = bpy.data.objects.new(f"{self.name}_c", cmesh)
            bpy.context.collection.objects.link(col_obj)

        meta = {
            "name": self.name,
            "tris": tris,
            "verts": verts,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size": [round(bmax[k] - bmin[k], 3) for k in range(3)],
            "materials": [m.name for m in mesh.materials if m is not None],
            "sockets": self.sockets,
            "has_collision": col_obj is not None,
        }
        return main_obj, col_obj, meta


# ==============================================================================================
# Wave 6J AAA Tier-3 Bridge (`_CitadelBuilder` <-> `tier3_detail_lib.py`)
# Heavy Tactical Military Garrison Palette — ZERO translucent mc3_glass*!
# ==============================================================================================

MC3_TIER3_PALETTE: dict[str, str] = {
    "hull": "mc3_armor_slate",
    "gunmetal": "mc3_armor_dark",
    "frame": "mc3_steel_truss",
    "dark": "mc3_mech_recess",
    "chrome": "mc3_chrome_piston",
    "brass": "mc3_hazard_amber",
    "copper": "mc3_hull_plated",
    "rubber": "mc3_cable_black",
    "fabric": "mc3_composite_seat",
    "wood": "mc3_int_wall",
    "concrete": "mc3_concrete",
    "grate": "mc3_grate",
    "ceramic": "mc3_int_wall",
    "accent": "mc3_hazard_amber",
    "accent_red": "mc3_emissive_red",
    "accent_blue": "mc3_hull_plated",
    "hazard": "mc3_hazard_amber",
    "emi_cyan": "mc3_emissive_cyan",
    "emi_amber": "mc3_emissive_amber",
    "emi_warm": "mc3_emissive_warm",
    "emi_red": "mc3_emissive_red",
    "emi_green": "mc3_emissive_cyan",
    "ui_screen": "mc3_screen_tactical",
    "signage": "mc3_screen_ops",
}

_MC3_BUCKET_MAP: dict[str, str] = {
    "mega": "mega",
    "heavy": "chunky",
    "chunky": "chunky",
    "plate": "plate",
    "mech": "frame",
    "frame": "frame",
    "fine": "fine",
    "smooth": "sculpt",
    "sculpt": "sculpt",
    "raw": "raw",
    "screen": "screen",
}


class _CitadelTier3Bridge:
    """Translates `tier3_detail_lib.Tier3Adapter` CAD primitives onto `_CitadelBuilder` with a 4x4 transform stack."""

    def __init__(self, b: _CitadelBuilder) -> None:
        self.b = b
        self.slots = list(MC3_MIL_SLOTS)
        self._stack: list[Matrix] = [Matrix.Identity(4)]

    @property
    def _xf(self) -> Matrix:
        return self._stack[-1]

    @staticmethod
    def _bkt(bucket: str) -> str:
        return _MC3_BUCKET_MAP.get(bucket, "fine")

    @staticmethod
    def _mat4(mat4: Any) -> Matrix:
        if isinstance(mat4, Matrix):
            return mat4
        rows = getattr(mat4, "_m", None)
        if rows is not None:
            return Matrix(rows)
        return Matrix(mat4)

    def push_xform(self, mat4: Any) -> None:
        self._stack.append(self._xf @ self._mat4(mat4))

    def push_tr(
        self,
        pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float = 1.0,
    ) -> None:
        m = Matrix.Translation(Vector(pos))
        if rot != (0.0, 0.0, 0.0):
            m = m @ Euler(rot, "XYZ").to_matrix().to_4x4()
        if abs(scale - 1.0) > 1e-6:
            m = m @ Matrix.Diagonal((scale, scale, scale, 1.0))
        self._stack.append(self._xf @ m)

    def pop_xform(self) -> None:
        if len(self._stack) > 1:
            self._stack.pop()

    def _world_tr(
        self,
        center: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> tuple[Matrix, Vector, Vector, tuple[float, float, float]]:
        lm = Matrix.Translation(Vector(center))
        if rot != (0.0, 0.0, 0.0):
            lm = lm @ Euler(rot, "XYZ").to_matrix().to_4x4()
        wm = self._xf @ lm
        pos = wm.to_translation()
        scl = wm.to_scale()
        eul = wm.to_euler("XYZ")
        return wm, pos, scl, (float(eul.x), float(eul.y), float(eul.z))

    def box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str = "mc3_armor_dark",
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        _, pos, scl, er = self._world_tr(center, rot)
        self.b.add_box(
            (float(pos.x), float(pos.y), float(pos.z)),
            (abs(float(size[0] * scl.x)), abs(float(size[1] * scl.y)), abs(float(size[2] * scl.z))),
            mat=mat,
            bucket=self._bkt(bucket),
            rot=er,
        )

    def chamfer_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        cut: float = 0.02,
        mat: str = "mc3_armor_dark",
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        axis: str = "Z",
    ) -> None:
        self.box(center, size, mat=mat, bucket=bucket, rot=rot)

    def extrude_poly(
        self,
        pts_2d: list[tuple[float, float]],
        depth: float,
        axis: str = "Y",
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "mc3_armor_dark",
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        if not pts_2d:
            return
        us = [p[0] for p in pts_2d]
        vs = [p[1] for p in pts_2d]
        cu, cv = 0.5 * (min(us) + max(us)), 0.5 * (min(vs) + max(vs))
        su, sv = max(0.006, max(us) - min(us)), max(0.006, max(vs) - min(vs))
        ax = axis.upper()
        self.push_tr(center, rot)
        if ax == "X":
            self.box((0.0, cu, cv), (depth, su, sv), mat=mat, bucket=bucket)
        elif ax == "Y":
            self.box((cu, 0.0, cv), (su, depth, sv), mat=mat, bucket=bucket)
        else:
            self.box((cu, cv, 0.0), (su, sv, depth), mat=mat, bucket=bucket)
        self.pop_xform()

    def cylinder(
        self,
        center: tuple[float, float, float],
        radius: float,
        height: float,
        mat: str = "mc3_armor_dark",
        segs: int = 14,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        r_top: float | None = None,
        cap_ends: bool = True,
    ) -> None:
        wm, _, scl, _ = self._world_tr(center, rot)
        p0 = wm @ Vector((0.0, 0.0, -height * 0.5))
        p1 = wm @ Vector((0.0, 0.0, +height * 0.5))
        s_xy = 0.5 * (abs(float(scl.x)) + abs(float(scl.y)))
        r0 = max(0.002, float(radius) * s_xy)
        r1 = max(0.002, float(r_top if r_top is not None else radius) * s_xy)
        self.b.add_cyl(
            (float(p0.x), float(p0.y), float(p0.z)),
            (float(p1.x), float(p1.y), float(p1.z)),
            r0, r1, mat=mat, bucket=self._bkt(bucket), segs=max(6, min(20, int(segs))), cap=cap_ends,
        )

    def sphere(
        self,
        center: tuple[float, float, float],
        radius: Any,
        mat: str = "mc3_armor_dark",
        u_segs: int = 12,
        v_segs: int = 8,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        _, pos, scl, _ = self._world_tr(center, rot)
        if isinstance(radius, (tuple, list)):
            rx, ry, rz = float(radius[0]), float(radius[1]), float(radius[2])
        else:
            rx = ry = rz = float(radius)
        self.b.add_sphere(
            (float(pos.x), float(pos.y), float(pos.z)),
            1.0,
            mat=mat,
            bucket=self._bkt(bucket),
            u_segs=max(8, min(18, int(u_segs))),
            v_segs=max(6, min(12, int(v_segs))),
            scale=(max(0.002, abs(rx * float(scl.x))), max(0.002, abs(ry * float(scl.y))), max(0.002, abs(rz * float(scl.z)))),
        )

    def beam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        depth: float,
        mat: str = "mc3_steel_truss",
        bucket: str = "mech",
    ) -> None:
        wp0 = self._xf @ Vector(p0)
        wp1 = self._xf @ Vector(p1)
        scl = self._xf.to_scale()
        s_avg = (abs(float(scl.x)) + abs(float(scl.y)) + abs(float(scl.z))) / 3.0
        self.b.add_beam(
            (float(wp0.x), float(wp0.y), float(wp0.z)),
            (float(wp1.x), float(wp1.y), float(wp1.z)),
            max(0.004, float(width) * s_avg),
            max(0.004, float(depth) * s_avg),
            mat=mat,
            bucket=self._bkt(bucket),
        )

    def pipe_path(
        self,
        pts: list[tuple[float, float, float]],
        radius: float,
        mat: str = "mc3_steel_truss",
        segs: int = 8,
        bucket: str = "smooth",
    ) -> None:
        if len(pts) < 2:
            return
        scl = self._xf.to_scale()
        s_avg = (abs(float(scl.x)) + abs(float(scl.y)) + abs(float(scl.z))) / 3.0
        wpts = []
        for p in pts:
            wp = self._xf @ Vector(p)
            wpts.append((float(wp.x), float(wp.y), float(wp.z)))
        self.b.add_tube_path(wpts, max(0.003, float(radius) * s_avg), mat=mat, bucket=self._bkt(bucket), segs=max(6, min(14, int(segs))))

    def screen_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        mat: str = "mc3_screen_tactical",
        facing: str = "-Y",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        uv_rect: tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0),
    ) -> None:
        _, pos, scl, er = self._world_tr(center, rot)
        self.b.add_screen_quad(
            (float(pos.x), float(pos.y), float(pos.z)),
            max(0.02, abs(float(width * scl.x))),
            max(0.02, abs(float(height * scl.z))),
            mat=mat,
            facing=facing,
            tilt_x=er[0],
            yaw_z=er[2],
        )

    def tube(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        mat: str = "mc3_steel_truss",
        segs: int = 12,
        bucket: str = "smooth",
        r1: float | None = None,
    ) -> None:
        wp0 = self._xf @ Vector(p0)
        wp1 = self._xf @ Vector(p1)
        scl = self._xf.to_scale()
        s_avg = (abs(float(scl.x)) + abs(float(scl.y)) + abs(float(scl.z))) / 3.0
        r0 = max(0.002, float(radius) * s_avg)
        r_end = max(0.002, float(r1 if r1 is not None else radius) * s_avg)
        self.b.add_cyl(
            (float(wp0.x), float(wp0.y), float(wp0.z)),
            (float(wp1.x), float(wp1.y), float(wp1.z)),
            r0,
            r_end,
            mat=mat,
            bucket=self._bkt(bucket),
            segs=max(6, min(16, int(segs))),
            cap=True,
        )

    def ring(
        self,
        center: tuple[float, float, float],
        r_out: float,
        r_in: float,
        height: float,
        mat: str = "mc3_armor_slate",
        segs: int = 16,
        bucket: str = "mech",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        major_r = 0.5 * (float(r_out) + float(r_in))
        minor_r = max(0.004, 0.5 * max(abs(float(r_out) - float(r_in)), float(height) * 0.5))
        self.torus(center, major_r, minor_r, mat=mat, major_segs=segs, minor_segs=8, bucket=bucket, rot=rot)

    def sweep_polyline(
        self,
        pts: list[Any],
        radius: float = 0.02,
        ring_segs: int = 8,
        mat: str = "mc3_cable_black",
        bucket: str = "smooth",
        cap_ends: bool = True,
    ) -> None:
        raw_pts = [(float(p[0]), float(p[1]), float(p[2])) for p in pts]
        self.pipe_path(raw_pts, radius=radius, mat=mat, segs=ring_segs, bucket=bucket)

    def torus(
        self,
        center: tuple[float, float, float],
        major_r: float,
        minor_r: float,
        mat: str = "mc3_armor_slate",
        major_segs: int = 16,
        minor_segs: int = 8,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.torus_ring(
            center,
            major_r,
            minor_r,
            mat=mat,
            major_segs=major_segs,
            minor_segs=minor_segs,
            rot=rot,
            bucket=bucket,
        )

    def torus_ring(
        self,
        center: tuple[float, float, float],
        major_r: float,
        minor_r: float,
        mat: str = "mc3_armor_slate",
        major_segs: int = 16,
        minor_segs: int = 8,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        bucket: str = "smooth",
    ) -> None:
        n = max(8, min(20, int(major_segs)))
        self.push_tr(center, rot)
        pts = [
            (major_r * math.cos(2.0 * math.pi * i / n), major_r * math.sin(2.0 * math.pi * i / n), 0.0)
            for i in range(n + 1)
        ]
        self.pipe_path(pts, minor_r, mat=mat, segs=max(6, min(10, int(minor_segs))), bucket=bucket)
        self.pop_xform()

    def lathe(
        self,
        profile_rz: list[tuple[float, float]],
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        segs: int = 16,
        mat: str = "mc3_armor_slate",
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        closed: bool = True,
    ) -> None:
        if len(profile_rz) < 2:
            return
        self.push_tr(center, rot)
        for i in range(len(profile_rz) - 1):
            r0, z0 = profile_rz[i]
            r1, z1 = profile_rz[i + 1]
            h = abs(z1 - z0)
            if h < 1e-4:
                continue
            self.cylinder(
                (0.0, 0.0, 0.5 * (z0 + z1)),
                max(0.002, r0),
                h,
                mat=mat,
                segs=segs,
                bucket=bucket,
                r_top=max(0.002, r1),
                cap_ends=closed and (i == 0 or i == len(profile_rz) - 2),
            )
        self.pop_xform()

    def contoured_cushion(
        self,
        center: tuple[float, float, float],
        width: float,
        depth: float,
        thick: float,
        bolster_h: float = 0.026,
        curve_y: float = 0.018,
        nx: int = 8,
        ny: int = 8,
        mat: str = "mc3_armor_dark",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.box(center, (width, depth, thick + bolster_h), mat=mat, bucket="smooth", rot=rot)

    def rib_array(
        self,
        center: tuple[float, float, float],
        span_axis: str,
        span_len: float,
        count: int,
        rib_size: tuple[float, float, float],
        mat: str = "mc3_armor_slate",
        bucket: str = "fine",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        if count <= 0:
            return
        ax = span_axis.upper()
        self.push_tr(center, rot)
        for i in range(count):
            off = 0.0 if count == 1 else (-0.5 * span_len + span_len * i / (count - 1))
            pos = (off, 0.0, 0.0) if ax == "X" else ((0.0, off, 0.0) if ax == "Y" else (0.0, 0.0, off))
            self.box(pos, rib_size, mat=mat, bucket=bucket)
        self.pop_xform()

    def rivet_row(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        count: int,
        radius: float = 0.014,
        depth: float = 0.012,
        normal_axis: str = "Y",
        mat: str = "mc3_chrome_piston",
        bucket: str = "fine",
    ) -> None:
        if count <= 0:
            return
        ax = normal_axis.upper()
        rot = (math.pi * 0.5, 0.0, 0.0) if ax == "Y" else ((0.0, math.pi * 0.5, 0.0) if ax == "X" else (0.0, 0.0, 0.0))
        for i in range(count):
            t = 0.5 if count == 1 else i / (count - 1)
            px = p0[0] + (p1[0] - p0[0]) * t
            py = p0[1] + (p1[1] - p0[1]) * t
            pz = p0[2] + (p1[2] - p0[2]) * t
            self.cylinder((px, py, pz), radius, depth, mat=mat, segs=6, bucket=bucket, rot=rot)

    def bolt_grid(
        self,
        center: tuple[float, float, float],
        span_u: float,
        span_v: float,
        nu: int,
        nv: int,
        normal_axis: str = "Y",
        radius: float = 0.016,
        mat: str = "mc3_chrome_piston",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        ax = normal_axis.upper()
        b_rot = (math.pi * 0.5, 0.0, 0.0) if ax == "Y" else ((0.0, math.pi * 0.5, 0.0) if ax == "X" else (0.0, 0.0, 0.0))
        self.push_tr(center, rot)
        for iu in range(max(1, nu)):
            u = 0.0 if nu <= 1 else (-0.5 * span_u + span_u * iu / (nu - 1))
            for iv in range(max(1, nv)):
                v = 0.0 if nv <= 1 else (-0.5 * span_v + span_v * iv / (nv - 1))
                pos = (0.0, u, v) if ax == "X" else ((u, 0.0, v) if ax == "Y" else (u, v, 0.0))
                self.cylinder(pos, radius, radius * 0.9, mat=mat, segs=6, bucket="fine", rot=b_rot)
        self.pop_xform()


def _mc3_t3(b: _CitadelBuilder) -> t3.Tier3Adapter:
    return t3.Tier3Adapter(_CitadelTier3Bridge(b), palette=MC3_TIER3_PALETTE)


# ==============================================================================================
# 4. CATEGORY 1 — Megastructure Decks, Viaducts, Hangars & Towers (12 Hero Parts)
# ==============================================================================================

def build_viaduct_pier_60m(biome: str = "vesper", *, builder: Any = None):
    """Colossal 60m brutalist concrete-and-steel viaduct pier (Z=-60..0) with 4 splayed buttress legs,
    6 catwalk ring-collar decks, diagonal steel X-bracing bays, vertical riser pipe bundles & beacons."""
    b = builder if builder is not None else _CitadelBuilder("mc3_viaduct_pier_60m")
    # 4 splayed chamfered concrete buttress legs from Z=-60 up to Z=-3.2
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            # Lower wider splayed section (-60..-24) and upper straighter (-24..-3.2)
            for z0, z1, r_b, r_t, off_b, off_t in (
                (-60.0, -28.0, 2.35, 1.85, 4.40, 3.45),
                (-28.0, -3.2,  1.85, 1.55, 3.45, 2.85),
            ):
                b.add_tapered_prism(
                    _chamfer_rect(r_b, r_b, 0.55, sx * off_b, sy * off_b),
                    _chamfer_rect(r_t, r_t, 0.42, sx * off_t, sy * off_t),
                    z0, z1, mat="mc3_concrete", bucket="mega",
                )
            # Outer vertical titanium armored exo-spine on each leg
            b.add_beam((sx * 5.65, sy * 5.65, -58.0), (sx * 4.05, sy * 4.05, -3.5), 0.72, 0.72, mat="mc3_armor_dark", bucket="chunky")

    # Central reinforced core utility shaft
    b.add_tapered_prism(_oct_pts(2.85), _oct_pts(2.25), -60.0, -3.0, mat="mc3_armor_dark", bucket="mega")

    # 6 structural transfer collar decks with diagonal steel X-bracing, bolted flanges & catwalks
    collar_zs = (-54.0, -45.0, -36.0, -27.0, -18.0, -9.0)
    for idx, zc in enumerate(collar_zs):
        frac = (zc + 60.0) / 57.0
        span = 4.40 * (1.0 - frac) + 2.85 * frac
        # Heavy concrete & titanium ring transfer collar
        b.add_prism(_chamfer_rect(span + 2.1, span + 2.1, 1.2), zc - 0.85, zc + 0.85, mat="mc3_armor_dark", bucket="chunky")
        b.add_prism(_chamfer_rect(span + 2.35, span + 2.35, 1.3), zc - 0.35, zc + 0.35, mat="mc3_armor_slate", bucket="plate")
        b.add_bolted_flange_ring(0.0, 0.0, zc + 0.85, span * 0.55, span * 0.85, h=0.25, n_bolts=16)

        # Recessed louver exhaust vents on 4 cardinal faces of every collar
        for face_s, (fx, fy) in (("-Y", (0.0, -(span + 2.1))), ("+Y", (0.0, span + 2.1)), ("-X", (-(span + 2.1), 0.0)), ("+X", (span + 2.1, 0.0))):
            b.add_hvac_louver_unit((fx, fy, zc), 2.8, 1.15, depth=0.35, facing=face_s, n_vanes=5)
            # Subtle amber/cyan obstruction beacon on each face
            bm_mat = "mc3_emissive_amber" if idx % 2 == 0 else "mc3_emissive_cyan"
            b.add_box((fx * 1.03, fy * 1.03, zc + 0.65), (0.95 if fx == 0 else 0.14, 0.14 if fx == 0 else 0.95, 0.16), mat=bm_mat, bucket="raw")

        # Maintenance catwalk balcony on upper 3 collars
        if idx >= 3:
            cw = span + 2.85
            b.add_catwalk_run((-cw, -cw, zc + 0.88), (+cw, -cw, zc + 0.88), width=1.1, rail_left=True, rail_right=False, brackets=True)
            b.add_catwalk_run((+cw, +cw, zc + 0.88), (-cw, +cw, zc + 0.88), width=1.1, rail_left=True, rail_right=False, brackets=True)

        # Heavy steel diagonal X-bracing between this collar and the next collar above
        if idx < len(collar_zs) - 1:
            zn = collar_zs[idx + 1]
            fn = (zn + 60.0) / 57.0
            sp_n = 4.40 * (1.0 - fn) + 2.85 * fn
            for s in (-1.0, 1.0):
                # Front/back faces X-braces
                b.add_i_beam((-span, s * span, zc + 0.8), (+sp_n, s * sp_n, zn - 0.8), depth=0.42, flange_w=0.28, mat="mc3_steel_truss")
                b.add_i_beam((+span, s * span, zc + 0.8), (-sp_n, s * sp_n, zn - 0.8), depth=0.42, flange_w=0.28, mat="mc3_steel_truss")
                # Left/right faces X-braces
                b.add_i_beam((s * span, -span, zc + 0.8), (s * sp_n, +sp_n, zn - 0.8), depth=0.42, flange_w=0.28, mat="mc3_steel_truss")
                b.add_i_beam((s * span, +span, zc + 0.8), (s * sp_n, -sp_n, zn - 0.8), depth=0.42, flange_w=0.28, mat="mc3_steel_truss")

    # 2 full-height external armored hydraulic/fuel riser pipe bundles clamped down the pier
    for s in (-1.0, 1.0):
        b.add_pipe_bundle(
            [(s * 4.9, 0.0, -56.0), (s * 4.2, 0.0, -32.0), (s * 3.55, 0.0, -4.0)],
            n_pipes=4, pipe_r=0.14, spacing=0.38, offset_dir=(0.0, 1.0, 0.0), n_clamps=12,
        )

    # Massive upper capital truss-saddle deck seat (Z=-3.6..0.0)
    b.add_tapered_prism(_chamfer_rect(4.6, 4.6, 0.85), _chamfer_rect(7.6, 7.6, 1.3), -3.6, -0.75, mat="mc3_armor_dark", bucket="mega")
    b.add_prism(_chamfer_rect(7.8, 7.8, 1.3), -0.75, 0.0, mat="mc3_armor_slate", bucket="chunky")
    for s in (-1.0, 1.0):
        b.add_i_beam((-7.2, s * 3.8, -0.85), (+7.2, s * 3.8, -0.85), depth=0.65, flange_w=0.42, mat="mc3_steel_truss", stiffeners=4)
        b.add_i_beam((s * 3.8, -7.2, -0.85), (s * 3.8, +7.2, -0.85), depth=0.65, flange_w=0.42, mat="mc3_steel_truss", stiffeners=4)
    # 4 corner upward-aimed under-deck floodlight cages
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.add_floodlight_cage((sx * 5.2, sy * 5.2, -2.6), yaw=math.atan2(sy, sx) + math.pi * 0.5, pitch=0.35, count=2, scale=1.25)

    # Wave 6J Tier-3: Pier reactive armor skirts, junction cabinets & Fresnel aviation beacons (-60m skirt preserved!)
    tb = _mc3_t3(b)
    for zc, span in ((-18.0, 3.30), (-9.0, 3.00)):
        for ox in (-1.2, 0.0, 1.2):
            t3.add_ballistic_reactive_armor_tile(tb, center=(ox, -(span + 2.28), zc), width=1.05, height=0.92, thick=0.14, palette=MC3_TIER3_PALETTE)
            t3.add_ballistic_reactive_armor_tile(tb, center=(ox, +(span + 2.28), zc), width=1.05, height=0.92, thick=0.14, rot=(0.0, 0.0, math.pi), palette=MC3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(-4.1, -5.2, -8.8), width=0.72, height=0.96, depth=0.30, palette=MC3_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(5.4, -5.4, -8.0), radius=0.18, height=0.38, emitter_mat="emi_red", palette=MC3_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(-5.4, 5.4, -8.0), radius=0.18, height=0.38, emitter_mat="emi_amber", palette=MC3_TIER3_PALETTE)

    b.add_collider_box((0.0, 0.0, -30.0), (11.0, 11.0, 60.0))
    b.add_socket("deck_mount", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "tier")
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=False)


def build_cantilever_deck_16m(biome: str = "vesper", *, builder: Any = None):
    """ICONIC STAR CITIZEN REF #2 PIECE! 16m x 16m cantilevered wet-slate flight deck with
    4 colossal 5.8m-deep Warren steel diagonal under-deck trusses, suspended hydraulic pipe bundles,
    under-deck inspection catwalk, recessed deck drainage grates & 8 ship tie-down pits!"""
    b = builder if builder is not None else _CitadelBuilder("mc3_cantilever_deck_16m")
    # Tier A: Top wet-slate cantilevered flight-deck structural slab (Z=-0.95..0.0)
    b.add_box((0.0, 0.0, -0.52), (16.0, 16.0, 0.90), mat="mc3_armor_dark", bucket="mega")
    # Recessed wet-slate surface panels with dark expansion seams (4x4 grid)
    for ix in range(4):
        for iy in range(4):
            px = -5.92 + ix * 3.95
            py = -5.92 + iy * 3.95
            b.add_box((px, py, -0.05), (3.80, 3.80, 0.10), mat="mc3_deck_wet", bucket="plate")

    # Twin recessed longitudinal steel drainage grate channels
    for gx in (-5.2, 5.2):
        b.add_box((gx, 0.0, -0.06), (0.95, 15.6, 0.08), mat="mc3_mech_recess", bucket="raw")
        b.add_box((gx, 0.0, -0.025), (0.82, 15.5, 0.05), mat="mc3_grate", bucket="raw")
        # Hazard-amber curb edges beside grate channels
        b.add_box((gx - 0.54, 0.0, -0.015), (0.12, 15.6, 0.04), mat="mc3_hazard_amber", bucket="fine")
        b.add_box((gx + 0.54, 0.0, -0.015), (0.12, 15.6, 0.04), mat="mc3_hazard_amber", bucket="fine")

    # 8 recessed carrier ship tie-down pits
    for tx in (-2.8, 2.8):
        for ty in (-6.0, -2.0, 2.0, 6.0):
            b.add_tiedown_pit(tx, ty, 0.0)

    # Heavy chamfered deck-edge armored fascia girders on X = +-8.0 with recessed runway LEDs & vents
    for sx in (-1.0, 1.0):
        ex = sx * 8.05
        b.add_box((ex, 0.0, -0.45), (0.62, 16.0, 1.05), mat="mc3_armor_slate", bucket="chunky")
        b.add_box((ex + sx * 0.25, 0.0, +0.06), (0.36, 15.9, 0.14), mat="mc3_hazard_amber", bucket="frame")
        # Recessed deck-edge safety stanchions + low cable rail
        for py in (-7.2, -4.8, -2.4, 0.0, 2.4, 4.8, 7.2):
            b.add_box((ex + sx * 0.36, py, -0.35), (0.28, 0.38, 0.85), mat="mc3_armor_dark", bucket="frame")
            b.add_box((ex + sx * 0.10, py, +0.18), (0.16, 0.24, 0.18), mat="mc3_emissive_amber" if abs(py) > 3.0 else "mc3_emissive_cyan", bucket="raw")
        # Side exhaust louvers along deck skirt
        for ly in (-4.8, 0.0, 4.8):
            b.add_hvac_louver_unit((ex + sx * 0.28, ly, -0.52), 2.8, 0.62, depth=0.22, facing="+X" if sx > 0 else "-X", n_vanes=4)

    # TIER A HERO FEATURE: 4 colossal 5.8m-deep Warren diagonal steel under-deck trusses!
    for tx in (-6.6, -2.2, 2.2, 6.6):
        b.add_warren_truss(
            (tx, -7.8, -1.0), (tx, +7.8, -1.0),
            depth=5.4, width=0.92, n_bays=5,
            mat_chord="mc3_steel_truss", mat_diag="mc3_armor_dark", mat_gusset="mc3_armor_slate",
            add_bolts=True,
        )
    # Transverse heavy I-beam cross-girders tying all 4 trusses together at top & bottom chords
    for gy in (-6.4, 0.0, 6.4):
        b.add_i_beam((-7.6, gy, -1.15), (+7.6, gy, -1.15), depth=0.58, flange_w=0.38, mat="mc3_steel_truss", stiffeners=6)
        b.add_i_beam((-7.2, gy, -6.35), (+7.2, gy, -6.35), depth=0.46, flange_w=0.32, mat="mc3_steel_truss", stiffeners=4)
    # Lateral diagonal wind-bracing X-struts across the under-deck truss belly
    b.add_beam((-6.6, -6.4, -6.35), (+6.6, +6.4, -6.35), 0.24, 0.24, mat="mc3_armor_dark", bucket="frame")
    b.add_beam((+6.6, -6.4, -6.35), (-6.6, +6.4, -6.35), 0.24, 0.24, mat="mc3_armor_dark", bucket="frame")

    # Tier B/C: Under-deck maintenance inspection catwalk & suspended hydraulic/fuel pipe bundles!
    b.add_catwalk_run((0.0, -7.9, -5.85), (0.0, +7.9, -5.85), width=1.65, rail_left=True, rail_right=True, brackets=False)
    for px in (-4.4, 4.4):
        b.add_pipe_bundle(
            [(px, -7.9, -2.4), (px, 0.0, -2.4), (px, +7.9, -2.4)],
            n_pipes=4, pipe_r=0.13, spacing=0.34, offset_dir=(1.0, 0.0, 0.0), n_clamps=6,
        )
    # Under-deck recessed cyan work lights illuminating the steel trusses dramatically!
    for wy in (-4.0, 4.0):
        b.add_floodlight_cage((-4.4, wy, -1.55), yaw=0.0, pitch=-1.1, count=2, scale=0.95, lens_mat="mc3_emissive_cyan")
        b.add_floodlight_cage((+4.4, wy, -1.55), yaw=math.pi, pitch=-1.1, count=2, scale=0.95, lens_mat="mc3_emissive_cyan")

    # Wave 6J Tier-3: Flush carrier deck tie-down rings, deck-edge Fresnel markers & under-deck flanged manifold (top flight deck Z=0.0 flat & unobstructed!)
    tb = _mc3_t3(b)
    for tx in (-2.8, 2.8):
        for ty in (-4.0, 4.0):
            t3.add_tie_down_d_ring_recess(tb, center=(tx, ty, 0.01), size=0.32, palette=MC3_TIER3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_fresnel_strobe_beacon(tb, center=(sx * 8.15, -6.0, 0.16), radius=0.11, height=0.24, emitter_mat="emi_amber", palette=MC3_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(tb, center=(sx * 8.15, +6.0, 0.16), radius=0.11, height=0.24, emitter_mat="emi_cyan", palette=MC3_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(tb, center=(-4.4, 0.0, -3.4), pipe_r=0.14, bend_r=0.32, bolt_count=8, palette=MC3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(1.15, 0.0, -5.25), width=0.58, height=0.76, depth=0.26, rot=(0.0, 0.0, -math.pi * 0.5), palette=MC3_TIER3_PALETTE)

    b.add_collider_box((0.0, 0.0, -0.5), (16.2, 16.0, 1.0))
    b.add_socket("deck_n", (0.0, 8.0, 0.0), (0.0, 1.0, 0.0), "pad_edge")
    b.add_socket("deck_s", (0.0, -8.0, 0.0), (0.0, -1.0, 0.0), "pad_edge")
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=False)


def build_cantilever_nose_16m(biome: str = "vesper", *, builder: Any = None):
    """16m x 16m cantilevered carrier flight-deck prow / end-cap with dramatically tapered
    diagonal steel under-trusses, optical approach light bar, twin sensor pods & under-prow radome."""
    b = builder if builder is not None else _CitadelBuilder("mc3_cantilever_nose_16m")
    # Chamfered carrier deck prow slab (extends forward toward -Y)
    prow_pts = [(-8.0, 8.0), (8.0, 8.0), (8.0, -3.2), (5.4, -8.0), (-5.4, -8.0), (-8.0, -3.2)]
    b.add_prism(prow_pts, -0.92, 0.0, mat="mc3_armor_dark", bucket="mega")
    inner_pts = [(-7.2, 7.6), (7.2, 7.6), (7.2, -2.9), (4.8, -7.2), (-4.8, -7.2), (-7.2, -2.9)]
    b.add_prism(inner_pts, -0.05, 0.02, mat="mc3_deck_wet", bucket="plate")
    # Hazard-amber chevron apron trim at prow nose
    b.add_box((0.0, -7.45, 0.04), (9.4, 0.72, 0.05), mat="mc3_hazard_amber", bucket="fine")
    for k in range(5):
        b.add_box((-3.6 + k * 1.8, -7.95, -0.18), (0.82, 0.22, 0.24), mat="mc3_emissive_amber" if k != 2 else "mc3_emissive_red", bucket="raw")

    # 6 deck tie-down pits + grated exhaust vents
    for tx in (-3.2, 0.0, 3.2):
        for ty in (-2.5, 3.5):
            b.add_tiedown_pit(tx, ty, 0.02)
    b.add_box((0.0, -5.2, -0.02), (6.4, 1.4, 0.06), mat="mc3_grate", bucket="raw")

    # 4 tapered Warren steel under-deck trusses sweeping up from depth=5.4m at Y=+8 to 1.4m at Y=-7.2!
    for tx, y_end in ((-6.4, -3.2), (-2.2, -7.4), (2.2, -7.4), (6.4, -3.2)):
        b.add_warren_truss(
            (tx, 7.8, -0.95), (tx, y_end, -0.95),
            depth=5.4, width=0.88, n_bays=4, taper_end_depth=1.25,
            mat_chord="mc3_steel_truss", mat_diag="mc3_armor_dark", mat_gusset="mc3_armor_slate",
            add_bolts=True,
        )
    # Transverse girders & under-prow armored surveillance radome
    b.add_i_beam((-6.8, 2.2, -4.4), (6.8, 2.2, -4.4), depth=0.48, flange_w=0.34, mat="mc3_steel_truss", stiffeners=4)
    b.add_i_beam((-4.4, -3.4, -2.9), (4.4, -3.4, -2.9), depth=0.42, flange_w=0.28, mat="mc3_steel_truss", stiffeners=2)
    b.add_cyl((0.0, -3.6, -1.0), (0.0, -3.6, -3.1), 1.45, 1.15, mat="mc3_armor_dark", bucket="chunky", segs=16)
    b.add_bolted_flange_ring(0.0, -3.6, -3.15, 0.9, 1.55, h=0.20, n_bolts=14)
    b.add_sphere((0.0, -3.6, -3.35), 1.25, mat="mc3_armor_slate", bucket="sculpt", u_segs=24, v_segs=14, scale=(1.0, 1.0, 0.72))

    # Twin forward armored optical-landing sensor pods + protruding ILS guide rail
    for sx in (-1.0, 1.0):
        b.add_box((sx * 6.4, -5.8, -0.35), (1.35, 2.6, 1.15), mat="mc3_armor_slate", bucket="chunky")
        b.add_hvac_louver_unit((sx * 7.08, -5.8, -0.35), 1.8, 0.72, depth=0.22, facing="+X" if sx > 0 else "-X", n_vanes=4)
        b.add_floodlight_cage((sx * 6.2, -7.2, 0.45), yaw=0.0, pitch=-0.12, count=2, scale=0.9, lens_mat="mc3_emissive_cyan")
        # Protruding nose antenna needles
        b.add_cyl((sx * 5.0, -7.8, -0.35), (sx * 5.0, -10.8, -0.35), 0.11, 0.03, mat="mc3_steel_truss", bucket="fine", segs=10)
        b.add_sphere((sx * 5.0, -10.9, -0.35), 0.11, mat="mc3_emissive_red", bucket="raw", u_segs=10, v_segs=8)
    # Pipe bundles under prow
    b.add_pipe_bundle([(-3.8, 7.6, -2.2), (-3.8, -2.6, -1.8), (3.8, -2.6, -1.8), (3.8, 7.6, -2.2)], n_pipes=3, pipe_r=0.11, spacing=0.28, offset_dir=(0.0, 0.0, 1.0), n_clamps=6)

    # Wave 6J Tier-3: Prow deck tie-down D-rings, sensor-pod reactive armor, approach Fresnel beacons & under-prow junction
    tb = _mc3_t3(b)
    for tx in (-3.2, 3.2):
        t3.add_tie_down_d_ring_recess(tb, center=(tx, 0.5, 0.03), size=0.30, palette=MC3_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(tb, center=(tx * 1.45, -7.65, 0.14), radius=0.12, height=0.26, emitter_mat="emi_red" if tx < 0 else "emi_cyan", palette=MC3_TIER3_PALETTE)
    for ox in (-1.6, 0.0, 1.6):
        t3.add_ballistic_reactive_armor_tile(tb, center=(ox, -7.95, -0.52), width=1.15, height=0.58, thick=0.12, palette=MC3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(-6.4, -4.4, -0.35), width=0.72, height=0.64, depth=0.22, palette=MC3_TIER3_PALETTE)

    b.add_collider_box((0.0, 0.0, -0.5), (16.0, 16.0, 1.0))
    b.add_socket("deck_attach", (0.0, 8.0, 0.0), (0.0, 1.0, 0.0), "pad_edge")
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=False)


def build_capital_pad_24m(biome: str = "vesper", *, builder: Any = None):
    """24m x 24m octagonal elevated capital landing pad (ZERO helicopter 'H'!) with scifi pad tarmac,
    4 stepped blast-curb corners with articulated floodlights, perimeter exhaust grates, fuel umbilicals
    & under-pad diagonal steel truss skirt."""
    b = builder if builder is not None else _CitadelBuilder("mc3_capital_pad_24m", pad_uv_span=24.0)
    # Heavy octagonal structural concrete-and-titanium base + scifi pad tarmac deck
    b.add_prism(_oct_pts(13.2), -1.45, -0.10, mat="mc3_armor_dark", bucket="mega")
    b.add_prism(_oct_pts(12.2), -0.10, 0.0, mat="mc3_pad_surface", bucket="raw")
    # Concentric recessed steel exhaust grate ring around central blast core
    b.add_ring(0.0, 0.0, 5.2, 4.1, -0.05, 0.015, mat="mc3_grate", bucket="raw", segs=24)
    b.add_ring(0.0, 0.0, 5.42, 5.18, -0.02, 0.05, mat="mc3_hazard_amber", bucket="frame", segs=24)
    b.add_ring(0.0, 0.0, 4.12, 3.88, -0.02, 0.05, mat="mc3_armor_slate", bucket="frame", segs=24)

    # 8 recessed ship tie-down pits around pad ring
    for k in range(8):
        a = math.radians(22.5 + k * 45.0)
        b.add_tiedown_pit(7.6 * math.cos(a), 7.6 * math.sin(a), 0.0)

    # 4 corner blast-curb armored pylons with floodlight cages, comms boxes, hydraulic deck chocks & umbilical hoses
    for k in range(4):
        a = math.radians(45.0 + k * 90.0)
        ca, sa = math.cos(a), math.sin(a)
        px, py = ca * 10.6, sa * 10.6
        b.add_prism(_oct_pts(1.55, px, py), -0.2, 1.35, mat="mc3_armor_dark", bucket="chunky")
        b.add_prism(_oct_pts(1.25, px, py), 1.35, 1.65, mat="mc3_armor_slate", bucket="plate")
        b.add_bolted_flange_ring(px, py, 1.65, 0.55, 1.15, h=0.14, n_bolts=8)
        # Articulated floodlight mast aiming inward across pad
        b.add_cyl((px, py, 1.75), (px - ca * 0.35, py - sa * 0.35, 3.85), 0.16, 0.12, mat="mc3_steel_truss", bucket="frame", segs=10)
        b.add_floodlight_cage((px - ca * 0.42, py - sa * 0.42, 3.92), yaw=a + math.pi * 0.5, pitch=-0.38, count=2, scale=0.88)
        b.add_sphere((px - ca * 0.35, py - sa * 0.35, 4.35), 0.11, mat="mc3_emissive_red", bucket="raw", u_segs=10, v_segs=8)
        # Fuel umbilical manifold box & curved black hoses
        ux, uy = ca * 9.1, sa * 9.1
        b.add_box((ux, uy, 0.55), (0.95, 0.95, 1.10), mat="mc3_hull_plated", bucket="plate", rot=(0.0, 0.0, a))
        b.add_pipe_bundle(
            [(ux, uy, 0.85), (ux - ca * 0.65, uy - sa * 0.65, 0.55), (ux - ca * 1.1, uy - sa * 1.1, 0.12)],
            n_pipes=2, pipe_r=0.065, spacing=0.18, offset_dir=(-sa, ca, 0.0), n_clamps=2,
        )

    # Perimeter stepped light-beacons & recessed side louver vents
    for k in range(8):
        a = math.radians(k * 45.0)
        ca, sa = math.cos(a), math.sin(a)
        b.add_box((ca * 11.4, sa * 11.4, 0.10), (1.8, 0.38, 0.22), mat="mc3_armor_slate", bucket="frame", rot=(0.0, 0.0, a + math.pi * 0.5))
        b.add_box((ca * 11.15, sa * 11.15, 0.18), (1.35, 0.14, 0.12), mat="mc3_emissive_cyan" if k % 2 == 0 else "mc3_emissive_amber", bucket="raw", rot=(0.0, 0.0, a + math.pi * 0.5))
        # Under-pad radial cantilevered Warren steel support trusses!
        b.add_warren_truss(
            (ca * 3.8, sa * 3.8, -1.45), (ca * 12.2, sa * 12.2, -1.45),
            depth=3.4, width=0.68, n_bays=3, taper_end_depth=1.1,
            mat_chord="mc3_steel_truss", mat_diag="mc3_armor_dark", mat_gusset="mc3_armor_slate",
            add_bolts=False,
        )

    # Wave 6J Tier-3: Pad perimeter tie-down D-rings, corner Fresnel approach beacons, fuel valve manifolds & junction boxes (center deck 100% flat!)
    tb = _mc3_t3(b)
    for k in range(4):
        a = math.radians(45.0 + k * 90.0)
        ca, sa = math.cos(a), math.sin(a)
        t3.add_tie_down_d_ring_recess(tb, center=(ca * 8.6, sa * 8.6, 0.015), size=0.34, palette=MC3_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(tb, center=(ca * 10.6, sa * 10.6, 1.82), radius=0.16, height=0.32, emitter_mat="emi_amber" if k % 2 == 0 else "emi_cyan", palette=MC3_TIER3_PALETTE)
        t3.add_rotary_handwheel_valve(tb, center=(ca * 9.1, sa * 9.1, 1.15), radius=0.14, spokes=5, stem_h=0.14, wheel_mat="accent", palette=MC3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(0.0, -11.4, 0.42), width=0.92, height=0.58, depth=0.26, palette=MC3_TIER3_PALETTE)

    b.add_collider_box((0.0, 0.0, -0.75), (24.0, 24.0, 1.5))
    b.add_socket("pad_center", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "prop_ground")
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=False)


def build_hangar_trench_arch_24m(biome: str = "vesper", *, builder: Any = None):
    """Monumental 24m-wide x 16.2m-tall exterior Capital Hangar Portal Arch with splayed armored
    buttress piers, recessed cladding & HVAC louver towers, cantilevered deep-truss brow header,
    retracted shutter doors, catwalk bridge & 8 caged floodlights!"""
    b = builder if builder is not None else _CitadelBuilder("mc3_hangar_trench_arch_24m")
    # Tier A: Twin colossal splayed armored buttress piers (X = +-10.8m, Y = -4.5..4.5, Z = 0..16.2)
    for sx in (-1.0, 1.0):
        b.add_extrude_xz(
            [(sx * 13.8, 0.0), (sx * 12.6, 16.2), (sx * 8.4, 16.2), (sx * 8.4, 11.8), (sx * 9.4, 10.6), (sx * 9.4, 0.0)],
            -4.4, 4.4, mat="mc3_armor_dark", bucket="mega",
        )
        # Concrete foundation plinths
        b.add_box((sx * 11.6, 0.0, 1.1), (4.8, 9.2, 2.2), mat="mc3_concrete", bucket="mega")
        # Outer vertical armored I-beam exo-ribs
        for ry in (-3.6, 0.0, 3.6):
            b.add_i_beam((sx * 13.55, ry, 0.4), (sx * 12.55, ry, 16.0), depth=0.65, flange_w=0.42, mat="mc3_steel_truss", stiffeners=4)
        # Recessed composite armor cladding bays + HVAC louvers on front & rear faces
        for fy, face_s in ((-4.45, "-Y"), (4.45, "+Y")):
            b.add_recessed_armor_bay((sx * 11.2, fy, 5.4), 3.2, 5.2, depth=0.34, facing=face_s, n_panels_x=2, n_panels_z=3, accent_bar="mc3_emissive_amber")
            b.add_hvac_louver_unit((sx * 11.1, fy, 10.8), 3.0, 3.2, depth=0.36, facing=face_s, n_vanes=7)
        # Inner portal armored jamb guides & clearance beacons
        b.add_box((sx * 9.25, 0.0, 5.4), (0.48, 8.6, 10.6), mat="mc3_armor_slate", bucket="chunky")
        for bz in (2.2, 5.4, 8.6):
            b.add_box((sx * 8.98, -4.15, bz), (0.14, 0.22, 1.6), mat="mc3_emissive_amber", bucket="raw")
        # Hydraulic blast-shutter vertical guide pipe bundles inside jambs
        b.add_pipe_bundle(
            [(sx * 8.95, -2.6, 0.5), (sx * 8.95, -2.6, 11.2)],
            n_pipes=3, pipe_r=0.10, spacing=0.26, offset_dir=(0.0, 1.0, 0.0), n_clamps=5,
        )

    # Tier A/B: Monumental cantilevered deep-truss brow header spanning X=-12.8..+12.8, Z=11.4..16.4
    b.add_box((0.0, 0.0, 14.4), (25.6, 8.8, 3.8), mat="mc3_armor_dark", bucket="mega")
    b.add_box((0.0, -4.65, 13.8), (24.4, 1.15, 2.8), mat="mc3_armor_slate", bucket="chunky")
    # Front cantilevered Warren steel space-truss brow overhanging Y=-5.2..-8.4!
    b.add_warren_truss((-11.6, -6.4, 15.6), (+11.6, -6.4, 15.6), depth=2.6, width=1.8, n_bays=7, add_bolts=True)
    # Recessed header blast shutter teeth (partially retracted) + cyan portal containment strip
    b.add_box((0.0, -3.4, 12.15), (17.8, 0.85, 1.25), mat="mc3_hull_plated", bucket="chunky")
    for kx in range(-7, 8, 2):
        b.add_box((kx * 1.1, -3.92, 12.15), (0.85, 0.22, 1.05), mat="mc3_armor_slate", bucket="frame")
    b.add_box((0.0, -4.95, 12.45), (18.4, 0.18, 0.28), mat="mc3_emissive_cyan", bucket="raw")
    b.add_box((0.0, -4.95, 15.45), (22.4, 0.22, 0.22), mat="mc3_hazard_amber", bucket="frame")

    # Elevated maintenance catwalk across front brow + 8 caged high-bay floodlights
    b.add_catwalk_run((-11.4, -5.6, 12.85), (+11.4, -5.6, 12.85), width=1.15, rail_left=True, rail_right=False, brackets=True)
    for fx in (-7.2, -2.4, 2.4, 7.2):
        b.add_floodlight_cage((fx, -6.8, 12.65), yaw=0.0, pitch=-0.52, count=2, scale=1.05)

    # Rooftop HVAC condenser modules & twin tactical sensor pods
    for rx in (-6.5, 0.0, 6.5):
        b.add_box((rx, 0.4, 17.15), (4.4, 5.2, 1.75), mat="mc3_hull_plated", bucket="chunky")
        b.add_hvac_louver_unit((rx, -2.25, 17.15), 3.6, 1.25, depth=0.28, facing="-Y", n_vanes=5)
    b.add_comms_mast((-10.8, 1.8, 16.3), height=6.4, dish_yaw=-1.2)
    b.add_comms_mast((+10.8, 1.8, 16.3), height=5.2, dish_yaw=-1.9)

    # Wave 6J Tier-3: Pier reactive armor skirts, jamb keypad access terminals, brow Fresnel beacons & junction boxes (18.8m portal opening 100% clear!)
    tb = _mc3_t3(b)
    for sx in (-1.0, 1.0):
        for ox in (-0.9, 0.9):
            t3.add_ballistic_reactive_armor_tile(tb, center=(sx * 11.4 + ox, -4.62, 1.85), width=1.15, height=1.10, thick=0.14, palette=MC3_TIER3_PALETTE)
        t3.add_keypad_access_terminal(tb, center=(sx * 9.85, -4.55, 1.55), width=0.26, height=0.38, depth=0.075, palette=MC3_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(tb, center=(sx * 11.6, -4.85, 16.35), radius=0.22, height=0.44, emitter_mat="emi_red", palette=MC3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(-10.2, -4.60, 13.8), width=1.10, height=0.95, depth=0.30, palette=MC3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(+10.2, -4.60, 13.8), width=1.10, height=0.95, depth=0.30, palette=MC3_TIER3_PALETTE)

    b.add_collider_box((-11.2, 0.0, 8.0), (4.8, 9.0, 16.0))
    b.add_collider_box((+11.2, 0.0, 8.0), (4.8, 9.0, 16.0))
    b.add_collider_box((0.0, 0.0, 14.4), (25.6, 9.0, 3.8))
    b.add_socket("portal_s", (0.0, -4.5, 0.0), (0.0, -1.0, 0.0), "door_portal")
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=False)


def build_hangar_roof_truss_24m(biome: str = "vesper", *, builder: Any = None):
    """HERO REF #2 OVERHEAD PIECE! 24m x 16m cantilevered hangar roof canopy with dense 3D Warren
    steel space-frame trusses, corrugated armor roof above, suspended double-girder gantry crane
    with motorized hoist trolley, ducted HVAC trunking & 10 caged high-bay floodlights!"""
    b = builder if builder is not None else _CitadelBuilder("mc3_hangar_roof_truss_24m")
    # Origin at roof underside Z = 0.0 (designed to sit at Z = 13.5..17.5 above a flight deck or hangar!)
    # Upper armor roof decking (Z = 2.6..3.6)
    b.add_box((0.0, 0.0, 3.25), (24.0, 16.0, 0.72), mat="mc3_armor_dark", bucket="mega")
    for ix in range(-5, 6):
        b.add_box((ix * 2.15, 0.0, 3.68), (0.48, 15.8, 0.28), mat="mc3_armor_slate", bucket="frame")

    # 3 colossal parallel 24m-span Warren steel roof trusses (Y = -6.2, 0.0, +6.2)
    for ty in (-6.2, 0.0, 6.2):
        b.add_warren_truss((-11.8, ty, 2.85), (+11.8, ty, 2.85), depth=2.65, width=1.10, n_bays=8, add_bolts=True)

    # 4 longitudinal purlin I-beams connecting the trusses
    for px in (-9.6, -3.2, 3.2, 9.6):
        b.add_i_beam((px, -7.8, 2.65), (px, +7.8, 2.65), depth=0.45, flange_w=0.30, mat="mc3_steel_truss", stiffeners=4)
        b.add_i_beam((px, -7.8, 0.25), (px, +7.8, 0.25), depth=0.36, flange_w=0.24, mat="mc3_steel_truss", stiffeners=2)

    # Suspended heavy double-girder traveling gantry crane bridge (at Y = -1.6, Z = -1.4..+0.2)
    b.add_warren_truss((-11.4, -1.6, 0.15), (+11.4, -1.6, 0.15), depth=1.45, width=1.35, n_bays=10, mat_chord="mc3_hazard_amber", mat_diag="mc3_steel_truss", add_bolts=False)
    # Motorized gantry hoist carriage + articulated hydraulic manipulator/winch drums at X = 2.8
    cx_t = 2.8
    b.add_box((cx_t, -1.6, -1.65), (3.4, 2.4, 1.25), mat="mc3_armor_dark", bucket="chunky")
    b.add_box((cx_t, -1.6, -1.15), (3.6, 2.6, 0.28), mat="mc3_hazard_amber", bucket="frame")
    for sx in (-1.0, 1.0):
        b.add_cyl((cx_t + sx * 0.95, -2.55, -1.75), (cx_t + sx * 0.95, -0.65, -1.75), 0.42, 0.42, mat="mc3_armor_slate", bucket="frame", segs=16)
        b.add_hydraulic_piston((cx_t + sx * 1.15, -1.6, -2.1), (cx_t + sx * 0.72, -1.6, -3.95), r_cyl=0.14, r_rod=0.085)
    # Hoist grapple spreader bar
    b.add_box((cx_t, -1.6, -4.15), (2.4, 0.85, 0.35), mat="mc3_hazard_amber", bucket="frame")
    b.add_box((cx_t, -1.6, -4.45), (1.8, 0.45, 0.25), mat="mc3_steel_truss", bucket="fine")

    # Overhead armored HVAC duct trunking & hydraulic pipe bundles running through the truss depth
    for dy in (-3.2, 3.2):
        b.add_box((0.0, dy, 1.45), (23.2, 1.15, 0.95), mat="mc3_hull_plated", bucket="plate")
        for vx in (-8.0, -3.0, 3.0, 8.0):
            b.add_hvac_louver_unit((vx, dy - 0.60, 1.45), 1.8, 0.65, depth=0.18, facing="-Y", n_vanes=4)
        b.add_pipe_bundle([(-11.6, dy + 0.85, 1.05), (0.0, dy + 0.85, 1.05), (+11.6, dy + 0.85, 1.05)], n_pipes=3, pipe_r=0.095, spacing=0.24, offset_dir=(0.0, 0.0, 1.0), n_clamps=8)

    # 10 high-bay caged floodlights mounted beneath the lower truss chords
    for fx in (-8.8, -4.4, 0.0, 4.4, 8.8):
        for fy in (-6.2, 6.2):
            b.add_floodlight_cage((fx, fy, -0.22), yaw=0.0, pitch=-1.45, count=2, scale=0.92)

    # Wave 6J Tier-3: Crane trolley junction box, Fresnel warning strobes, roof flanged coolant manifold & braided hoist umbilical
    tb = _mc3_t3(b)
    t3.add_cable_gland_junction_box(tb, center=(cx_t, -2.88, -1.65), width=0.88, height=0.68, depth=0.24, palette=MC3_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(cx_t - 1.5, -1.6, -0.92), radius=0.14, height=0.28, emitter_mat="emi_amber", palette=MC3_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(cx_t + 1.5, -1.6, -0.92), radius=0.14, height=0.28, emitter_mat="emi_amber", palette=MC3_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(tb, center=(0.0, 0.0, 2.25), pipe_r=0.13, bend_r=0.30, bolt_count=8, palette=MC3_TIER3_PALETTE)
    t3.add_braided_hose_loom(
        tb,
        p0=(-2.4, -1.6, 0.20),
        p1=(-0.8, -1.6, -0.55),
        p2=(0.6, -1.6, -1.05),
        p3=(cx_t - 1.2, -1.6, -1.35),
        radius=0.032,
        strands=2,
        palette=MC3_TIER3_PALETTE,
    )

    b.add_collider_box((0.0, 0.0, 1.8), (24.0, 16.0, 3.6))
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=False)


def build_control_monolith_48m(biome: str = "vesper", *, builder: Any = None):
    """Towering 48m brutalist aerospace flight-control monolith tower: sloped faceted shaft,
    6 tiers of recessed armor bays & dark panel gaps, external conduit elevator spine,
    mid-tower catwalk ring, double-tier cantilevered panoramic armored ATC cab,
    phased-array radome & twin lattice comms masts!"""
    b = builder if builder is not None else _CitadelBuilder("mc3_control_monolith_48m")
    # Tier A: Sloped reinforced-concrete plinth (Z = 0..8) + tapered faceted titanium monolith shaft (Z = 8..34)
    b.add_tapered_prism(_chamfer_rect(8.6, 8.6, 2.0), _chamfer_rect(6.8, 6.8, 1.5), 0.0, 8.0, mat="mc3_concrete", bucket="mega")
    b.add_tapered_prism(_chamfer_rect(6.6, 6.6, 1.4), _chamfer_rect(5.2, 5.2, 1.1), 8.0, 34.0, mat="mc3_armor_dark", bucket="mega")

    # 4 corner sloped armored exoskeleton buttress ribs up the full shaft
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.add_beam((sx * 7.8, sy * 7.8, 0.2), (sx * 5.15, sy * 5.15, 34.2), 1.15, 1.15, mat="mc3_armor_slate", bucket="chunky")
            b.add_beam((sx * 8.15, sy * 8.15, 0.5), (sx * 5.45, sy * 5.45, 34.0), 0.26, 0.26, mat="mc3_emissive_cyan", bucket="raw")

    # 5 tiers of recessed armor cladding bays, HVAC louvers & bolted flange collars along the shaft
    for ti, zt in enumerate((10.5, 15.5, 20.5, 25.5, 30.5)):
        frac = (zt - 8.0) / 26.0
        hw = 6.6 * (1.0 - frac) + 5.2 * frac
        b.add_prism(_chamfer_rect(hw + 0.42, hw + 0.42, 1.2), zt - 2.35, zt - 1.95, mat="mc3_armor_slate", bucket="frame")
        for face_s, (fx, fy) in (("-Y", (0.0, -hw)), ("+Y", (0.0, hw)), ("-X", (-hw, 0.0)), ("+X", (hw, 0.0))):
            if ti % 2 == 0:
                b.add_recessed_armor_bay((fx, fy, zt), hw * 1.12, 3.6, depth=0.36, facing=face_s, n_panels_x=2, n_panels_z=2, accent_bar="mc3_emissive_cyan" if ti == 2 else None)
            else:
                b.add_hvac_louver_unit((fx, fy, zt), hw * 0.96, 2.8, depth=0.38, facing=face_s, n_vanes=7)

    # External vertical armored conduit & elevator riser spine on +Y flank with pipe bundles
    b.add_box((0.0, 6.25, 17.5), (2.8, 1.6, 33.0), mat="mc3_hull_plated", bucket="chunky")
    b.add_pipe_bundle([(-1.75, 6.4, 1.0), (-1.45, 5.7, 33.5)], n_pipes=3, pipe_r=0.12, spacing=0.30, offset_dir=(0.0, 1.0, 0.0), n_clamps=10)
    b.add_pipe_bundle([(+1.75, 6.4, 1.0), (+1.45, 5.7, 33.5)], n_pipes=3, pipe_r=0.12, spacing=0.30, offset_dir=(0.0, 1.0, 0.0), n_clamps=10)

    # Mid-tower catwalk observation ring at Z = 22.8
    cw = 6.85
    for p0, p1 in (((-cw, -cw, 22.8), (cw, -cw, 22.8)), ((cw, -cw, 22.8), (cw, cw, 22.8)), ((cw, cw, 22.8), (-cw, cw, 22.8)), ((-cw, cw, 22.8), (-cw, -cw, 22.8))):
        b.add_catwalk_run(p0, p1, width=1.15, rail_left=False, rail_right=True, brackets=True)

    # TIER A/B HERO CROWN: Double-tier cantilevered panoramic armored glass ATC Command Cab (Z = 34.0..44.2)
    # Under-cab steel cantilever brackets (8 radial Warren-style knee braces!)
    for k in range(8):
        a = math.radians(22.5 + k * 45.0)
        ca, sa = math.cos(a), math.sin(a)
        b.add_i_beam((ca * 4.8, sa * 4.8, 30.8), (ca * 8.6, sa * 8.6, 34.6), depth=0.52, flange_w=0.32, mat="mc3_steel_truss")
        b.add_beam((ca * 5.2, sa * 5.2, 33.8), (ca * 8.4, sa * 8.4, 34.4), 0.24, 0.24, mat="mc3_armor_dark", bucket="frame")

    # Lower ATC deck floor & exterior perimeter catwalk (Z = 34.0..35.4)
    b.add_tapered_prism(_oct_pts(6.8), _oct_pts(9.2), 33.8, 35.4, mat="mc3_armor_dark", bucket="mega")
    b.add_prism(_oct_pts(9.55), 35.3, 35.65, mat="mc3_armor_slate", bucket="chunky")

    # Lower & Upper canted panoramic armored glass tiers with illuminated command-slit interiors & heavy mullions!
    for z_bot, z_top, r_bot, r_top in ((35.65, 38.6, 8.2, 8.9), (39.6, 42.6, 8.6, 9.4)):
        # Inner illuminated command slit core (mapped with crisp citadel_v3_tower_slits.png!)
        for k in range(8):
            a = math.radians(k * 45.0)
            ca, sa = math.cos(a), math.sin(a)
            b.add_screen_quad(
                (ca * (r_bot - 0.85), sa * (r_bot - 0.85), (z_bot + z_top) * 0.5),
                width=r_bot * 0.72, height=(z_top - z_bot) * 0.86,
                mat="mc3_tower_slit_lit", facing="-Y", yaw_z=a + math.pi * 0.5,
            )
        # Recessed opaque dark titanium embrasure sill & brow collars (ZERO translucent mc3_glass! Keeps mc3_tower_slit_lit unobstructed!)
        b.add_ring(0.0, 0.0, r_bot + 0.08, r_bot - 0.32, z_bot, z_bot + 0.28, mat="mc3_mech_recess", bucket="frame", segs=8, phase_deg=22.5)
        b.add_ring(0.0, 0.0, r_top + 0.08, r_top - 0.34, z_top - 0.30, z_top, mat="mc3_armor_dark", bucket="frame", segs=8, phase_deg=22.5)
        # 16 angled titanium mullions around the cab perimeter
        for k in range(16):
            a = math.radians(k * 22.5)
            ca, sa = math.cos(a), math.sin(a)
            b.add_beam((ca * r_bot, sa * r_bot, z_bot), (ca * r_top, sa * r_top, z_top), 0.28, 0.42, mat="mc3_armor_dark", bucket="frame")
    # Mid-cab dividing slab & roof brow visor
    b.add_prism(_oct_pts(9.35), 38.55, 39.65, mat="mc3_armor_dark", bucket="chunky")
    b.add_prism(_oct_pts(9.55), 38.95, 39.20, mat="mc3_emissive_cyan", bucket="raw")
    b.add_tapered_prism(_oct_pts(9.8), _oct_pts(8.2), 42.55, 44.4, mat="mc3_armor_dark", bucket="mega")
    b.add_prism(_oct_pts(8.6), 44.35, 44.8, mat="mc3_armor_slate", bucket="chunky")

    # Roof Phased-Array Radome + Twin Lattice Comms Masts + Rooftop HVAC
    b.add_cyl((0.0, 0.0, 44.8), (0.0, 0.0, 46.2), 2.55, 2.30, mat="mc3_armor_dark", bucket="chunky", segs=16)
    b.add_bolted_flange_ring(0.0, 0.0, 46.2, 1.9, 2.55, h=0.22, n_bolts=16)
    b.add_sphere((0.0, 0.0, 47.4), 2.25, mat="mc3_armor_slate", bucket="sculpt", u_segs=28, v_segs=16, scale=(1.0, 1.0, 0.85))
    b.add_comms_mast((-4.4, 2.4, 44.7), height=11.5, dish_yaw=-0.8)
    b.add_comms_mast((+4.4, -2.2, 44.7), height=8.8, dish_yaw=2.2)

    # Wave 6J Tier-3: Monolith plinth reactive armor skirts, keypad entry port, cab Fresnel aviation beacons & rooftop junction
    tb = _mc3_t3(b)
    for face_rot, (rx, ry) in ((0.0, (0.0, -7.85)), (math.pi, (0.0, 7.85)), (math.pi * 0.5, (7.85, 0.0)), (-math.pi * 0.5, (-7.85, 0.0))):
        t3.add_ballistic_reactive_armor_tile(tb, center=(rx, ry, 3.6), width=2.2, height=1.6, thick=0.16, rot=(0.0, 0.0, face_rot), palette=MC3_TIER3_PALETTE)
    t3.add_keypad_access_terminal(tb, center=(-3.6, -7.95, 1.55), width=0.26, height=0.38, depth=0.075, palette=MC3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(3.6, -7.95, 1.85), width=0.96, height=1.12, depth=0.30, palette=MC3_TIER3_PALETTE)
    for k in range(4):
        a = math.radians(45.0 + k * 90.0)
        t3.add_fresnel_strobe_beacon(tb, center=(8.2 * math.cos(a), 8.2 * math.sin(a), 44.85), radius=0.20, height=0.42, emitter_mat="emi_red", palette=MC3_TIER3_PALETTE)

    b.add_collider_box((0.0, 0.0, 24.0), (16.0, 16.0, 48.0))
    b.add_socket("skybridge_e", (5.8, 0.0, 22.8), (1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("skybridge_w", (-5.8, 0.0, 22.8), (-1.0, 0.0, 0.0), "wall_edge")
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=False)


def build_garrison_block_16m(biome: str = "vesper", *, builder: Any = None):
    """16m x 16m x 14.4m multi-tier military garrison & bunker command block with battered concrete
    plinth, 4 corner exoskeleton columns, recessed cladding bays, illuminated bunker slits,
    external catwalk balcony, rooftop HVAC condensers & comms mast."""
    b = builder if builder is not None else _CitadelBuilder("mc3_garrison_block_16m")
    # Tier A: Battered brutalist concrete base plinth (Z = 0..3.6) + main armored bunker core (Z = 3.6..13.8)
    b.add_tapered_prism(_chamfer_rect(8.4, 8.4, 1.4), _chamfer_rect(7.7, 7.7, 1.2), 0.0, 3.6, mat="mc3_concrete", bucket="mega")
    b.add_prism(_chamfer_rect(7.6, 7.6, 1.1), 3.6, 13.8, mat="mc3_armor_dark", bucket="mega")
    # Stepped parapet roof crown (Z = 13.8..14.6)
    b.add_prism(_chamfer_rect(8.0, 8.0, 1.2), 13.6, 14.5, mat="mc3_armor_slate", bucket="chunky")

    # 4 corner heavy exoskeleton columns with bolted flange transfer collars
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.add_box((sx * 7.35, sy * 7.35, 7.2), (1.75, 1.75, 14.2), mat="mc3_armor_slate", bucket="chunky")
            for cz in (3.6, 7.4, 11.2):
                b.add_box((sx * 7.45, sy * 7.45, cz), (2.05, 2.05, 0.42), mat="mc3_steel_truss", bucket="frame")

    # All 4 facades: recessed composite armor bays + HVAC louvers + armored slit glazing
    for face_s, (fx, fy) in (("-Y", (0.0, -7.65)), ("+Y", (0.0, 7.65)), ("-X", (-7.65, 0.0)), ("+X", (7.65, 0.0))):
        b.add_recessed_armor_bay((fx, fy, 6.2), 10.8, 4.4, depth=0.40, facing=face_s, n_panels_x=3, n_panels_z=2, accent_bar="mc3_hazard_amber")
        b.add_hvac_louver_unit((fx, fy, 11.2), 4.6, 2.4, depth=0.38, facing=face_s, n_vanes=6)
        # Illuminated armored slit observation window strip (uses tower_slit texture, ZERO blank white!)
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[face_s]
        b.add_screen_quad((fx * 1.005, fy * 1.005, 9.25), 9.6, 0.95, mat="mc3_tower_slit_lit", facing=face_s)
        # Armored window mullions over the slit
        rm = Euler((0.0, 0.0, rot_z), "XYZ").to_matrix()
        for mx in (-3.6, -1.8, 0.0, 1.8, 3.6):
            mp = Vector((fx, fy, 9.25)) + (rm @ Vector((mx, -0.08, 0.0)))
            b.add_box(tuple(mp), (0.24, 0.24, 1.15), mat="mc3_armor_dark", bucket="frame", rot=(0.0, 0.0, rot_z))

    # External side maintenance catwalk + vertical conduit pipe bundle
    b.add_catwalk_run((-7.2, -8.35, 3.85), (7.2, -8.35, 3.85), width=1.25, rail_left=True, rail_right=False, brackets=True)
    b.add_pipe_bundle([(8.0, -3.2, 0.4), (8.0, -3.2, 13.8), (6.5, -3.2, 14.8)], n_pipes=3, pipe_r=0.11, spacing=0.28, offset_dir=(0.0, 1.0, 0.0), n_clamps=6)

    # Rooftop HVAC condenser chillers, pipe manifolds, armored hatch & comms mast
    for rx in (-3.6, 3.6):
        b.add_box((rx, -2.4, 15.65), (4.6, 3.8, 2.1), mat="mc3_hull_plated", bucket="chunky")
        b.add_hvac_louver_unit((rx, -4.35, 15.65), 3.8, 1.4, depth=0.25, facing="-Y", n_vanes=5)
        b.add_cyl((rx - 1.1, -2.4, 16.7), (rx - 1.1, -2.4, 17.35), 0.72, 0.72, mat="mc3_steel_truss", bucket="frame", segs=14)
        b.add_cyl((rx + 1.1, -2.4, 16.7), (rx + 1.1, -2.4, 17.35), 0.72, 0.72, mat="mc3_steel_truss", bucket="frame", segs=14)
    b.add_pipe_bundle([(-3.6, 0.5, 15.2), (3.6, 0.5, 15.2), (3.6, 3.8, 15.2)], n_pipes=3, pipe_r=0.12, spacing=0.30, offset_dir=(0.0, 0.0, 1.0), n_clamps=5)
    b.add_comms_mast((-4.8, 4.4, 14.5), height=7.8, dish_yaw=-0.9)
    b.add_floodlight_cage((0.0, -8.15, 13.8), yaw=0.0, pitch=-0.45, count=2, scale=1.0)

    # Wave 6J Tier-3: Garrison reactive armor plinth skirts, keypad access box, roof flanged coolant manifold & corner Fresnel beacons
    tb = _mc3_t3(b)
    for face_rot, (rx, ry) in ((0.0, (0.0, -8.08)), (math.pi, (0.0, 8.08)), (math.pi * 0.5, (8.08, 0.0)), (-math.pi * 0.5, (-8.08, 0.0))):
        t3.add_ballistic_reactive_armor_tile(tb, center=(rx, ry, 1.85), width=2.4, height=1.4, thick=0.14, rot=(0.0, 0.0, face_rot), palette=MC3_TIER3_PALETTE)
    t3.add_keypad_access_terminal(tb, center=(-4.6, -8.12, 1.55), width=0.24, height=0.36, depth=0.070, palette=MC3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(4.6, -8.12, 1.85), width=0.88, height=1.05, depth=0.28, palette=MC3_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(tb, center=(0.0, 2.2, 14.95), pipe_r=0.14, bend_r=0.32, bolt_count=8, palette=MC3_TIER3_PALETTE)
    for sx in (-7.2, 7.2):
        t3.add_fresnel_strobe_beacon(tb, center=(sx, -7.2, 14.55), radius=0.16, height=0.34, emitter_mat="emi_amber", palette=MC3_TIER3_PALETTE)

    b.add_collider_box((0.0, 0.0, 7.2), (16.2, 16.2, 14.4))
    b.add_socket("roof", (0.0, 0.0, 14.4), (0.0, 0.0, 1.0), "tier")
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=False)


def build_angled_hangar_bay_24m(biome: str = "vesper", *, builder: Any = None):
    """24m x 20m x 14.4m exterior angled squadron hangar bay (for lining Sherman's vast terraced apron
    with 12+ distinct hangar bays!): chamfered trapezoidal shell, structural I-beam exo-ribs,
    partially open armored blast shutters with hydraulic rams, HVAC towers & catwalk brow."""
    b = builder if builder is not None else _CitadelBuilder("mc3_angled_hangar_bay_24m")
    # Tier A: Trapezoidal chamfered armored hangar vault shell (X=-12..12, Y=-10..10, Z=0..14.4)
    shell_outer = [(-12.0, 0.0), (-12.0, 9.6), (-8.4, 14.2), (8.4, 14.2), (12.0, 9.6), (12.0, 0.0)]
    # Rear closed bulkhead wall (Y=8.2..10.0)
    b.add_extrude_xz(shell_outer, 8.2, 10.0, mat="mc3_armor_dark", bucket="mega")
    # Left & right thick armored side walls + angled upper haunches (leaving 17.6m x 10.6m open bay!)
    for sx in (-1.0, 1.0):
        b.add_extrude_xz(
            [(sx * 12.0, 0.0), (sx * 12.0, 9.6), (sx * 8.4, 14.2), (sx * 7.2, 14.2), (sx * 8.8, 10.4), (sx * 8.8, 0.0)],
            -10.0, 8.4, mat="mc3_armor_dark", bucket="mega",
        )
        # Side recessed armor cladding bays & HVAC louvers
        for ry in (-5.2, 1.2, 6.4):
            b.add_recessed_armor_bay((sx * 12.05, ry, 4.8), 4.8, 6.4, depth=0.36, facing="+X" if sx > 0 else "-X", n_panels_x=2, n_panels_z=3)
    # Thick roof slab spanning the vault
    b.add_box((0.0, -0.8, 13.5), (17.4, 18.6, 1.55), mat="mc3_armor_dark", bucket="mega")

    # 5 massive exterior chamfered steel I-beam exo-ribs straddling the hangar shell!
    for ry in (-9.4, -4.7, 0.0, 4.7, 9.4):
        for sx in (-1.0, 1.0):
            b.add_i_beam((sx * 12.45, ry, 0.2), (sx * 12.45, ry, 9.6), depth=0.68, flange_w=0.44, mat="mc3_steel_truss", stiffeners=3)
            b.add_i_beam((sx * 12.45, ry, 9.6), (sx * 8.5, ry, 14.55), depth=0.68, flange_w=0.44, mat="mc3_steel_truss", stiffeners=2)
        b.add_i_beam((-8.6, ry, 14.55), (+8.6, ry, 14.55), depth=0.68, flange_w=0.44, mat="mc3_steel_truss", stiffeners=4)

    # Interior dark wet-slate hangar floor + illuminated interior side strips so open bays glow with depth!
    b.add_box((0.0, -0.8, 0.08), (18.2, 18.4, 0.16), mat="mc3_deck_wet", bucket="plate")
    b.add_box((0.0, -8.5, 11.8), (17.2, 0.55, 1.45), mat="mc3_armor_slate", bucket="chunky")
    b.add_box((0.0, -9.85, 11.2), (17.4, 0.18, 0.24), mat="mc3_emissive_cyan", bucket="raw")
    for sx in (-1.0, 1.0):
        # Partially retracted heavy interlocking armored blast shutters with hydraulic drive pistons!
        b.add_box((sx * 6.8, -9.2, 5.4), (4.2, 0.65, 10.6), mat="mc3_hull_plated", bucket="chunky")
        b.add_box((sx * 5.0, -9.55, 5.4), (0.36, 0.24, 10.4), mat="mc3_hazard_amber", bucket="frame")
        for pz in (2.4, 5.4, 8.4):
            b.add_hydraulic_piston((sx * 9.0, -9.35, pz), (sx * 7.2, -9.35, pz), r_cyl=0.16, r_rod=0.095)
        # Warm interior hangar bay strip lights for dramatic depth in wide aerial shots!
        b.add_box((sx * 8.65, 0.0, 7.8), (0.18, 16.0, 0.35), mat="mc3_emissive_warm", bucket="raw")
    # Overhead interior light bars
    for ly in (-5.0, 0.0, 5.0):
        b.add_box((0.0, ly, 12.62), (12.0, 0.55, 0.14), mat="mc3_emissive_white", bucket="raw")

    # Front catwalk balcony across header + 6 floodlight cages + rooftop HVAC exhaust banks
    b.add_catwalk_run((-8.8, -10.55, 11.95), (+8.8, -10.55, 11.95), width=1.05, rail_left=True, rail_right=False, brackets=True)
    for fx in (-6.0, 0.0, 6.0):
        b.add_floodlight_cage((fx, -10.4, 13.4), yaw=0.0, pitch=-0.42, count=2, scale=1.0)
    for rx in (-4.4, 4.4):
        b.add_box((rx, 1.5, 15.2), (4.8, 8.4, 1.5), mat="mc3_hull_plated", bucket="chunky")
        b.add_hvac_louver_unit((rx, -2.75, 15.2), 3.8, 1.05, depth=0.25, facing="-Y", n_vanes=4)
    b.add_pipe_bundle([(-8.8, -8.5, 14.8), (-8.8, 8.5, 14.8)], n_pipes=3, pipe_r=0.12, spacing=0.30, offset_dir=(1.0, 0.0, 0.0), n_clamps=6)

    # Wave 6J Tier-3: Hangar flank reactive armor, blast-door keypad controls, interior tie-down D-rings & brow Fresnel beacons (17.6m hangar mouth 100% open!)
    tb = _mc3_t3(b)
    for sx in (-1.0, 1.0):
        t3.add_ballistic_reactive_armor_tile(tb, center=(sx * 10.6, -10.08, 2.2), width=1.8, height=1.5, thick=0.14, palette=MC3_TIER3_PALETTE)
        t3.add_keypad_access_terminal(tb, center=(sx * 9.35, -10.10, 1.55), width=0.24, height=0.36, depth=0.070, palette=MC3_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(tb, center=(sx * 8.4, -10.1, 14.62), radius=0.18, height=0.38, emitter_mat="emi_amber", palette=MC3_TIER3_PALETTE)
        for ty in (-5.0, 2.0):
            t3.add_tie_down_d_ring_recess(tb, center=(sx * 6.0, ty, 0.17), size=0.32, palette=MC3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(-10.8, -10.08, 5.2), width=0.95, height=1.05, depth=0.28, palette=MC3_TIER3_PALETTE)

    b.add_collider_box((-10.4, 0.0, 7.2), (3.4, 20.0, 14.4))
    b.add_collider_box((+10.4, 0.0, 7.2), (3.4, 20.0, 14.4))
    b.add_collider_box((0.0, 0.0, 13.5), (24.0, 20.0, 2.0))
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=False)


def build_armored_skybridge_16m(biome: str = "vesper", *, builder: Any = None):
    """16m-span elevated armored command skywalk (bridging twin 48m control monoliths):
    deep bottom Warren steel truss spine, canted armored observation slits with bolted titanium mullions,
    exterior hydraulic pipe channels & rooftop sensor deck."""
    b = builder if builder is not None else _CitadelBuilder("mc3_armored_skybridge_16m")
    # Tier A: Deep Warren steel under-bridge truss spine (X = -8..8, Z = -2.8..-0.2)
    b.add_warren_truss((-7.9, 0.0, -0.25), (+7.9, 0.0, -0.25), depth=2.45, width=3.4, n_bays=6, add_bolts=True)
    # Armored floor & roof hull shells (Z = -0.35..0.15 and Z = 3.65..4.35)
    b.add_box((0.0, 0.0, -0.10), (16.0, 4.6, 0.55), mat="mc3_armor_dark", bucket="mega")
    b.add_box((0.0, 0.0, 4.02), (16.0, 4.8, 0.72), mat="mc3_armor_dark", bucket="mega")
    b.add_box((0.0, 0.0, 4.46), (15.6, 3.6, 0.24), mat="mc3_armor_slate", bucket="plate")
    # Interior satin floor & glowing recessed ceiling light cove
    b.add_box((0.0, 0.0, 0.20), (15.8, 3.8, 0.08), mat="mc3_int_floor", bucket="plate")
    b.add_box((0.0, 0.0, 3.62), (14.8, 0.85, 0.10), mat="mc3_emissive_cyan", bucket="raw")

    # Canted armored observation embrasure walls on +-Y (ZERO translucent mc3_glass!) + 9 heavy bolted external portal frames!
    for sy in (-1.0, 1.0):
        # Armored lower/upper blast spandrels + illuminated observation slit strip (keeps interior corridor 100% open & walkable!)
        b.add_box((0.0, sy * 2.15, 0.92), (15.6, 0.14, 0.72), mat="mc3_mech_recess", bucket="plate", rot=(sy * 0.10, 0.0, 0.0))
        b.add_box((0.0, sy * 2.12, 3.22), (15.6, 0.14, 0.62), mat="mc3_armor_dark", bucket="plate", rot=(sy * 0.10, 0.0, 0.0))
        b.add_screen_quad((0.0, sy * 2.14, 2.05), 14.8, 1.15, mat="mc3_tower_slit_lit", facing="-Y" if sy < 0 else "+Y")
        b.add_box((0.0, sy * 2.38, 0.45), (15.8, 0.36, 0.75), mat="mc3_armor_slate", bucket="chunky")
        b.add_box((0.0, sy * 2.48, 3.72), (15.8, 0.34, 0.42), mat="mc3_armor_slate", bucket="chunky")
        b.add_box((0.0, sy * 2.52, 0.22), (15.2, 0.10, 0.14), mat="mc3_emissive_cyan", bucket="raw")
        # External armored hydraulic conduit pipe bundle along lower flank
        b.add_pipe_bundle([(-7.8, sy * 2.68, -0.35), (0.0, sy * 2.68, -0.35), (+7.8, sy * 2.68, -0.35)], n_pipes=3, pipe_r=0.075, spacing=0.19, offset_dir=(0.0, 0.0, 1.0), n_clamps=6)
    for ix in range(-4, 5):
        px = ix * 1.92
        for sy in (-1.0, 1.0):
            b.add_beam((px, sy * 2.32, 0.15), (px, sy * 2.12, 3.75), 0.32, 0.38, mat="mc3_armor_dark", bucket="frame")
        b.add_i_beam((px, -2.35, 4.42), (px, +2.35, 4.42), depth=0.28, flange_w=0.22, mat="mc3_steel_truss")

    # Rooftop HVAC vents & aviation beacons
    for rx in (-4.8, 0.0, 4.8):
        b.add_box((rx, 0.0, 4.92), (2.4, 2.2, 0.75), mat="mc3_hull_plated", bucket="plate")
        b.add_hvac_louver_unit((rx, -1.12, 4.92), 1.8, 0.48, depth=0.18, facing="-Y", n_vanes=3)
    b.add_sphere((0.0, 0.0, 5.55), 0.16, mat="mc3_emissive_red", bucket="raw", u_segs=12, v_segs=8)

    # Wave 6J Tier-3: External reactive armor spandrel panels, rooftop Fresnel beacons & flanged conduit run (interior walkway 100% clear!)
    tb = _mc3_t3(b)
    for sy in (-1.0, 1.0):
        for ox in (-2.0, 0.0, 2.0):
            t3.add_ballistic_reactive_armor_tile(tb, center=(ox, sy * 2.52, 0.46), width=1.4, height=0.52, thick=0.10, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi), palette=MC3_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(0.0, 0.0, 5.55), radius=0.16, height=0.32, emitter_mat="emi_red", palette=MC3_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(tb, center=(0.0, 1.65, 4.65), pipe_r=0.095, bend_r=0.22, bolt_count=6, palette=MC3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(-7.0, -2.52, 1.25), width=0.62, height=0.72, depth=0.20, palette=MC3_TIER3_PALETTE)

    b.add_collider_box((0.0, 0.0, 1.8), (16.0, 4.8, 4.8))
    b.add_socket("end_w", (-8.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("end_e", (8.0, 0.0, 0.0), (1.0, 0.0, 0.0), "wall_edge")
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=False)


def build_laser_approach_emitter(biome: str = "vesper", *, builder: Any = None):
    """FIXES CLUNKY HOOPS! Sleek, ultra-detailed deck-edge armored laser projector pylon projecting
    RAZOR-THIN (0.045m) glowing red & cyan runway guide lasers + ultra-subtle low-opacity
    translucent light-ribbon guide strips (matching Star Citizen Sherman Outpost Reference #1!)."""
    b = builder if builder is not None else _CitadelBuilder("mc3_laser_approach_emitter")
    # Tier A/B: Heavy bolted octagonal deck-edge armored emitter pylon (3.4m tall)
    b.add_prism(_oct_pts(1.35), 0.0, 0.45, mat="mc3_concrete", bucket="chunky")
    b.add_bolted_flange_ring(0.0, 0.0, 0.45, 0.75, 1.25, h=0.18, n_bolts=12)
    b.add_tapered_prism(_chamfer_rect(0.95, 1.15, 0.25), _chamfer_rect(0.68, 0.88, 0.18), 0.62, 2.65, mat="mc3_armor_dark", bucket="chunky")
    # Recessed side cooling louvers & hydraulic elevation cylinders
    for sx in (-1.0, 1.0):
        b.add_hvac_louver_unit((sx * 0.82, 0.0, 1.65), 1.15, 1.10, depth=0.22, facing="+X" if sx > 0 else "-X", n_vanes=6)
        b.add_hydraulic_piston((sx * 0.88, 0.45, 0.65), (sx * 0.78, -0.15, 2.85), r_cyl=0.09, r_rod=0.055)
    # Articulated gimballing dual-aperture optical laser projector head (aiming along -Y)
    b.add_box((0.0, -0.15, 3.05), (1.42, 1.55, 0.88), mat="mc3_armor_slate", bucket="plate")
    b.add_box((0.0, 0.68, 3.05), (1.18, 0.35, 0.72), mat="mc3_mech_recess", bucket="fine")
    # Heat-sink cooling fins on rear & top of projector head
    for kx in range(-5, 6):
        b.add_box((kx * 0.11, 0.05, 3.55), (0.032, 1.25, 0.18), mat="mc3_steel_truss", bucket="fine")
    # Dual optical collimating lens barrels (outer red, inner cyan)
    for lx, l_mat in ((-0.42, "mc3_emissive_red"), (+0.42, "mc3_emissive_cyan")):
        b.add_cyl((lx, -0.88, 3.05), (lx, -1.35, 3.05), 0.24, 0.20, mat="mc3_steel_truss", bucket="frame", segs=16)
        b.add_cyl((lx, -1.34, 3.05), (lx, -1.42, 3.05), 0.16, 0.16, mat=l_mat, bucket="raw", segs=16)
    # Power conduit bundle entering rear base + top ILS strobe antenna
    b.add_pipe_bundle([(0.0, 1.4, 0.12), (0.0, 0.95, 0.95), (0.0, 0.65, 2.75)], n_pipes=3, pipe_r=0.055, spacing=0.14, offset_dir=(1.0, 0.0, 0.0), n_clamps=4)
    b.add_cyl((0.0, 0.25, 3.65), (0.0, 0.25, 5.10), 0.055, 0.022, mat="mc3_chrome_piston", bucket="fine", segs=8)
    b.add_sphere((0.0, 0.25, 5.18), 0.095, mat="mc3_emissive_red", bucket="raw", u_segs=10, v_segs=8)

    # RAZOR-THIN (0.045m) GLOWING RED & CYAN LASER RUNWAY APPROACH BEAMS + SUBTLE TRANSLUCENT RIBBONS!
    # Projects 88m forward along -Y from the solid deck-edge pylon — ZERO floating mid-air pylons!
    beam_len = 88.0
    # Outer razor-thin red laser line + faint translucent vertical light-ribbon strip
    b.add_cyl((-0.42, -1.42, 3.05), (-0.42, -1.42 - beam_len, 3.05), 0.044, 0.036, mat="mc3_laser_red", bucket="raw", segs=8)
    b.add_cyl((-0.42, -1.42, 1.35), (-0.42, -1.42 - beam_len, 1.35), 0.032, 0.026, mat="mc3_laser_red", bucket="raw", segs=8)
    b.add_box((-0.42, -1.42 - beam_len * 0.5, 2.20), (0.015, beam_len, 1.65), mat="mc3_ribbon_red", bucket="raw")
    # Inner razor-thin cyan laser line + subtle translucent light-ribbon
    b.add_cyl((+0.42, -1.42, 2.55), (+0.42, -1.42 - beam_len, 2.55), 0.038, 0.030, mat="mc3_laser_cyan", bucket="raw", segs=8)
    b.add_box((+0.42, -1.42 - beam_len * 0.5, 1.95), (0.014, beam_len, 1.15), mat="mc3_ribbon_cyan", bucket="raw")
    # Delicate razor-thin floating holographic distance tick-markers every 12m (ZERO clunky hoops!)
    for ty in (12.0, 24.0, 36.0, 48.0, 60.0, 72.0, 84.0):
        b.add_cyl((-0.42, -1.42 - ty, 1.35), (-0.42, -1.42 - ty, 3.25), 0.028, 0.028, mat="mc3_laser_red", bucket="raw", segs=6)
        b.add_cyl((-0.42, -1.42 - ty, 3.05), (+0.42, -1.42 - ty, 2.55), 0.024, 0.024, mat="mc3_laser_cyan", bucket="raw", segs=6)

    # Wave 6J Tier-3: Emitter calibration keypad, cooling radiator fins, braided power loom & top Fresnel strobe
    tb = _mc3_t3(b)
    t3.add_keypad_access_terminal(tb, center=(0.0, 1.12, 1.48), width=0.20, height=0.30, depth=0.058, rot=(0.0, 0.0, math.pi), palette=MC3_TIER3_PALETTE)
    t3.add_cooling_fin_heatsink_block(tb, center=(0.0, 0.0, 3.58), width=0.95, depth=0.95, height=0.18, fin_count=10, palette=MC3_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(0.0, 0.25, 5.18), radius=0.10, height=0.22, emitter_mat="emi_red", palette=MC3_TIER3_PALETTE)
    t3.add_braided_hose_loom(
        tb,
        p0=(-0.65, 1.10, 0.55),
        p1=(-0.72, 0.82, 1.35),
        p2=(-0.64, 0.62, 2.15),
        p3=(-0.52, 0.45, 2.78),
        radius=0.024,
        strands=2,
        palette=MC3_TIER3_PALETTE,
    )

    b.add_collider_box((0.0, 0.0, 1.8), (2.4, 2.4, 3.6))
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=False)


def build_skybeam_emitter_tower(biome: str = "vesper", *, builder: Any = None):
    """24m orbital-uplink / atmospheric guidance spire with octagonal brutalist pedestal,
    4 cooling-fin radiator pylons, collimator rings, catwalk collar & SUBTLE slender translucent
    atmospheric skybeam (NO thick cartoon lightsaber!)."""
    b = builder if builder is not None else _CitadelBuilder("mc3_skybeam_emitter_tower")
    # Tier A: Heavy octagonal concrete & titanium base pedestal (Z = 0..7.2)
    b.add_tapered_prism(_oct_pts(5.8), _oct_pts(4.4), 0.0, 5.2, mat="mc3_concrete", bucket="mega")
    b.add_prism(_oct_pts(4.6), 5.2, 6.8, mat="mc3_armor_dark", bucket="chunky")
    b.add_bolted_flange_ring(0.0, 0.0, 6.8, 2.8, 4.4, h=0.30, n_bolts=20)
    # Central collimator core barrel (Z = 6.8..21.5)
    b.add_cyl((0.0, 0.0, 6.8), (0.0, 0.0, 21.2), 1.95, 1.25, mat="mc3_armor_dark", bucket="chunky", segs=16)

    # 4 massive splayed cooling-fin radiator buttress pylons with hydraulic stabilizers & pipe manifolds
    for k in range(4):
        a = math.radians(45.0 + k * 90.0)
        ca, sa = math.cos(a), math.sin(a)
        b.add_beam((ca * 4.9, sa * 4.9, 1.2), (ca * 2.15, sa * 2.15, 22.8), 1.10, 1.35, mat="mc3_armor_slate", bucket="chunky")
        b.add_beam((ca * 5.25, sa * 5.25, 1.6), (ca * 2.45, sa * 2.45, 22.4), 0.20, 0.24, mat="mc3_emissive_cyan", bucket="raw")
        b.add_hydraulic_piston((ca * 5.6, sa * 5.6, 5.2), (ca * 3.1, sa * 3.1, 12.6), r_cyl=0.22, r_rod=0.13)
        # Radiator heat-sink fin stack along each pylon
        for fi in range(7):
            fz = 8.2 + fi * 1.85
            r_f = 3.85 - fi * 0.24
            b.add_box((ca * r_f, sa * r_f, fz), (1.35, 0.14, 0.72), mat="mc3_steel_truss", bucket="fine", rot=(0.0, 0.0, a))
        # External vertical cryogenic coolant pipe bundle
        b.add_pipe_bundle([(ca * 3.6, sa * 3.6, 5.2), (ca * 2.4, sa * 2.4, 18.0)], n_pipes=3, pipe_r=0.10, spacing=0.24, offset_dir=(-sa, ca, 0.0), n_clamps=5)

    # 5 stepped focusing-ring emitter cages + mid-height service catwalk collar
    for ri, rz in enumerate((10.5, 13.5, 16.5, 19.5, 22.4)):
        rr = 3.2 - ri * 0.22
        b.add_ring(0.0, 0.0, rr + 0.35, rr - 0.15, rz - 0.32, rz + 0.32, mat="mc3_armor_slate", bucket="frame", segs=16)
        b.add_ring(0.0, 0.0, rr - 0.12, rr - 0.26, rz - 0.12, rz + 0.12, mat="mc3_emissive_cyan", bucket="raw", segs=16)
    cw = 4.65
    for p0, p1 in (((-cw, -cw, 7.1), (cw, -cw, 7.1)), ((cw, -cw, 7.1), (cw, cw, 7.1)), ((cw, cw, 7.1), (-cw, cw, 7.1)), ((-cw, cw, 7.1), (-cw, -cw, 7.1))):
        b.add_catwalk_run(p0, p1, width=1.05, rail_left=False, rail_right=True, brackets=False)

    # Recessed side HVAC louvers on octagonal pedestal
    for k in range(4):
        face_s = ("-Y", "+X", "+Y", "-X")[k]
        fx, fy = ((0.0, -4.6), (4.6, 0.0), (0.0, 4.6), (-4.6, 0.0))[k]
        b.add_hvac_louver_unit((fx, fy, 3.2), 2.8, 2.2, depth=0.35, facing=face_s, n_vanes=6)

    # SUBTLE, SLENDER TRANSLUCENT ATMOSPHERIC SKYBEAM (0.48m core + 1.35m gossamer haze -> Z = 165m!)
    b.add_cyl((0.0, 0.0, 21.0), (0.0, 0.0, 165.0), 0.42, 0.65, mat="mc3_skybeam_core", bucket="raw", segs=14, cap=False)
    b.add_cyl((0.0, 0.0, 21.0), (0.0, 0.0, 165.0), 1.15, 2.10, mat="mc3_skybeam_haze", bucket="raw", segs=14, cap=False)

    # Wave 6J Tier-3: Emitter pedestal control junction, keypad, optical collimator lens & Fresnel beacons
    tb = _mc3_t3(b)
    t3.add_holo_projector_emitter_lens(tb, center=(0.0, 0.0, 21.35), radius=1.05, height=0.28, palette=MC3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(-2.85, -4.65, 2.2), width=0.88, height=1.05, depth=0.28, palette=MC3_TIER3_PALETTE)
    t3.add_keypad_access_terminal(tb, center=(2.45, -4.65, 1.55), width=0.24, height=0.36, depth=0.070, palette=MC3_TIER3_PALETTE)
    for k in range(4):
        a = math.radians(45.0 + k * 90.0)
        t3.add_fresnel_strobe_beacon(tb, center=(2.45 * math.cos(a), 2.45 * math.sin(a), 22.85), radius=0.18, height=0.38, emitter_mat="emi_cyan", palette=MC3_TIER3_PALETTE)

    b.add_collider_box((0.0, 0.0, 12.0), (10.0, 10.0, 24.0))
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=False)


# ==============================================================================================
# 5. CATEGORY 2 — Orbital Defense Weapons, Fuel & Heavy Deck Engineering (4 Parts)
# ==============================================================================================

def build_orbital_railgun_turret(biome: str = "vesper", *, builder: Any = None):
    """Monumental 14m naval orbital-defense twin railgun battery: sloped octagonal barbette with
    catwalk & bolted hatches, slewing armored turret with capacitor louvers, hydraulic elevation
    rams, twin 16m accelerator rails lined with 18 stepped induction coils & targeting radome!"""
    b = builder if builder is not None else _CitadelBuilder("mc3_orbital_railgun_turret")
    # Tier A: Sloped octagonal armored concrete-and-titanium barbette (Z = 0..4.6)
    b.add_tapered_prism(_oct_pts(6.8), _oct_pts(5.6), 0.0, 4.2, mat="mc3_concrete", bucket="mega")
    b.add_prism(_oct_pts(5.85), 4.2, 4.75, mat="mc3_armor_dark", bucket="chunky")
    b.add_bolted_flange_ring(0.0, 0.0, 4.75, 4.1, 5.45, h=0.32, n_bolts=24)
    # Recessed blast hatches & louvers around barbette
    for face_s, (fx, fy) in (("-Y", (0.0, -5.8)), ("+Y", (0.0, 5.8)), ("-X", (-5.8, 0.0)), ("+X", (5.8, 0.0))):
        b.add_hvac_louver_unit((fx, fy, 2.3), 2.8, 1.85, depth=0.34, facing=face_s, n_vanes=6)
    # Perimeter service catwalk around barbette top
    cw = 5.6
    b.add_catwalk_run((-cw, -cw, 4.6), (cw, -cw, 4.6), width=1.0, rail_left=True, rail_right=False, brackets=True)
    b.add_catwalk_run((cw, cw, 4.6), (-cw, cw, 4.6), width=1.0, rail_left=True, rail_right=False, brackets=True)

    # Slewing armored turret citadel housing (Z = 5.05..9.6)
    turret_bot = [(-4.2, -4.4), (4.2, -4.4), (4.8, 0.8), (3.8, 5.2), (-3.8, 5.2), (-4.8, 0.8)]
    turret_top = [(-3.4, -3.6), (3.4, -3.6), (3.9, 0.6), (3.1, 4.4), (-3.1, 4.4), (-3.9, 0.6)]
    b.add_tapered_prism(turret_bot, turret_top, 5.05, 9.45, mat="mc3_armor_dark", bucket="mega")
    # Side armored cheek capacitor pods with recessed radiator louvers & cooling pipes
    for sx in (-1.0, 1.0):
        b.add_box((sx * 4.55, 1.2, 7.1), (1.35, 5.8, 3.1), mat="mc3_armor_slate", bucket="chunky")
        b.add_hvac_louver_unit((sx * 5.26, 1.2, 7.1), 4.6, 2.1, depth=0.28, facing="+X" if sx > 0 else "-X", n_vanes=7)
        b.add_box((sx * 5.28, -0.6, 8.35), (0.14, 1.8, 0.22), mat="mc3_emissive_cyan", bucket="raw")
        b.add_pipe_bundle([(sx * 4.3, 4.2, 6.2), (sx * 3.8, 5.4, 6.2), (sx * 2.2, 5.4, 6.8)], n_pipes=3, pipe_r=0.095, spacing=0.24, offset_dir=(0.0, 0.0, 1.0), n_clamps=4)
    # Rear turret ammunition/capacitor bustle & targeting radar dome
    b.add_box((0.0, 5.0, 7.4), (5.6, 1.8, 2.8), mat="mc3_hull_plated", bucket="chunky")
    b.add_recessed_armor_bay((0.0, 5.95, 7.4), 4.6, 2.2, depth=0.28, facing="+Y", n_panels_x=3, n_panels_z=1)
    b.add_cyl((2.1, 2.2, 9.4), (2.1, 2.2, 10.6), 1.15, 0.95, mat="mc3_armor_slate", bucket="frame", segs=14)
    b.add_sphere((2.1, 2.2, 11.15), 1.02, mat="mc3_armor_slate", bucket="sculpt", u_segs=20, v_segs=12, scale=(1.0, 1.0, 0.78))
    b.add_comms_mast((-2.4, 3.2, 9.4), height=4.4, dish_yaw=-1.6)

    # TWIN 16m ELECTROMAGNETIC RAILGUN BARRELS (elevated 36° toward -Y!)
    elev = math.radians(36.0)
    dir_v = Vector((0.0, -math.cos(elev), math.sin(elev)))
    up_v = Vector((0.0, math.sin(elev), math.cos(elev)))
    pivot_y, pivot_z = -1.8, 7.5
    # Armored gun trunnion cradle & twin heavy hydraulic elevation rams
    b.add_box((0.0, pivot_y, pivot_z), (4.6, 2.6, 2.2), mat="mc3_steel_truss", bucket="chunky")
    for sx in (-1.0, 1.0):
        b.add_hydraulic_piston((sx * 2.35, -3.6, 5.35), (sx * 2.35, -4.4, 8.2), r_cyl=0.26, r_rod=0.16)
        bx = sx * 1.18
        p_start = Vector((bx, pivot_y, pivot_z))
        p_end = p_start + dir_v * 15.8
        # Upper and lower heavy accelerator rails + glowing plasma guide channel between them
        b.add_i_beam(tuple(p_start + up_v * 0.42), tuple(p_end + up_v * 0.42), depth=0.34, flange_w=0.42, mat="mc3_armor_slate", up_hint=tuple(up_v))
        b.add_i_beam(tuple(p_start - up_v * 0.42), tuple(p_end - up_v * 0.42), depth=0.34, flange_w=0.42, mat="mc3_armor_slate", up_hint=tuple(up_v))
        b.add_beam(tuple(p_start + dir_v * 1.6), tuple(p_end - dir_v * 0.4), 0.16, 0.22, mat="mc3_emissive_cyan", bucket="raw")
        # 14 stepped induction coil jackets & copper/chrome bus bars along each barrel!
        for ci in range(14):
            dist = 2.0 + ci * 0.96
            cp = p_start + dir_v * dist
            b.add_box(tuple(cp), (0.86, 0.34, 1.24), mat="mc3_armor_dark" if ci % 2 == 0 else "mc3_steel_truss", bucket="fine", rot=(elev, 0.0, 0.0))
            if ci % 3 == 0:
                b.add_box(tuple(cp + up_v * 0.66), (0.58, 0.26, 0.16), mat="mc3_chrome_piston", bucket="fine", rot=(elev, 0.0, 0.0))
        # Heavy slotted muzzle brake shroud
        mp = p_end - dir_v * 0.55
        b.add_box(tuple(mp), (1.05, 1.35, 1.48), mat="mc3_armor_dark", bucket="frame", rot=(elev, 0.0, 0.0))
        b.add_box(tuple(p_end), (0.88, 0.24, 1.18), mat="mc3_hazard_amber", bucket="fine", rot=(elev, 0.0, 0.0))

    # Wave 6J Tier-3: Barbette reactive armor plates, turret cheek capacitors, keypad entry hatch & Fresnel beacons
    tb = _mc3_t3(b)
    for sx in (-1.0, 1.0):
        t3.add_ballistic_reactive_armor_tile(tb, center=(sx * 4.75, -1.6, 7.1), width=2.2, height=1.6, thick=0.14, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5), palette=MC3_TIER3_PALETTE)
        t3.add_cooling_fin_heatsink_block(tb, center=(sx * 3.1, 4.95, 8.92), width=1.6, depth=1.1, height=0.22, fin_count=8, palette=MC3_TIER3_PALETTE)
    t3.add_keypad_access_terminal(tb, center=(-2.8, -5.85, 1.55), width=0.24, height=0.36, depth=0.070, palette=MC3_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(-3.6, 5.2, 9.55), radius=0.18, height=0.38, emitter_mat="emi_red", palette=MC3_TIER3_PALETTE)

    b.add_collider_box((0.0, 0.0, 6.0), (13.6, 13.6, 12.0))
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=False)


def build_fuel_coolant_farm_16m(biome: str = "vesper", *, builder: Any = None):
    """16m x 16m heavy cryogenic fleet fuel & reactor coolant tank farm: reinforced concrete bund,
    2 massive horizontal ribbed cryo-tanks on steel I-beam saddles, overhead pipe-bridge manifold,
    curved Bezier pipe bundles, pressure-relief stacks, catwalk & vaporizer fin towers!"""
    b = builder if builder is not None else _CitadelBuilder("mc3_fuel_coolant_farm_16m")
    # Tier A: Concrete containment bund wall & recessed steel grated drainage basin (16m x 16m)
    b.add_box((0.0, 0.0, 0.35), (16.0, 16.0, 0.70), mat="mc3_concrete", bucket="mega")
    b.add_box((0.0, 0.0, 0.72), (14.4, 14.4, 0.08), mat="mc3_grate", bucket="raw")
    for sx in (-1.0, 1.0):
        b.add_box((sx * 7.65, 0.0, 1.10), (0.72, 16.0, 0.90), mat="mc3_concrete", bucket="chunky")
        b.add_box((0.0, sx * 7.65, 1.10), (16.0, 0.72, 0.90), mat="mc3_concrete", bucket="chunky")
        b.add_box((sx * 7.65, 0.0, 1.58), (0.76, 15.6, 0.12), mat="mc3_hazard_amber", bucket="fine")

    # 2 massive horizontal pressurized cryogenic fuel cylinders (X = -3.8 and +3.8, Y = -5.6..+5.6, Z = 4.2)
    for tx in (-3.8, 3.8):
        # 3 heavy concrete & steel I-beam cradle saddles per tank
        for sy in (-3.8, 0.0, 3.8):
            b.add_box((tx, sy, 1.75), (4.6, 0.95, 2.2), mat="mc3_concrete", bucket="chunky")
            b.add_i_beam((tx - 2.4, sy, 2.95), (tx + 2.4, sy, 2.95), depth=0.45, flange_w=0.35, mat="mc3_steel_truss")
        # Main pressurized horizontal vessel + hemispherical end domes
        b.add_cyl((tx, -4.4, 4.45), (tx, 4.4, 4.45), 2.35, 2.35, mat="mc3_hull_plated", bucket="sculpt", segs=28)
        b.add_sphere((tx, -4.4, 4.45), 2.35, mat="mc3_armor_slate", bucket="sculpt", u_segs=24, v_segs=14, scale=(1.0, 0.65, 1.0))
        b.add_sphere((tx, +4.4, 4.45), 2.35, mat="mc3_armor_slate", bucket="sculpt", u_segs=24, v_segs=14, scale=(1.0, 0.65, 1.0))
        # 5 heavy bolted circumferential reinforcing rings + glowing cryo-level sight strip
        for ry in (-3.8, -1.9, 0.0, 1.9, 3.8):
            b.add_cyl((tx, ry - 0.16, 4.45), (tx, ry + 0.16, 4.45), 2.52, 2.52, mat="mc3_armor_dark", bucket="frame", segs=24)
            for k in range(12):
                a = 2.0 * math.pi * k / 12
                bx, bz = tx + 2.55 * math.cos(a), 4.45 + 2.55 * math.sin(a)
                b.add_box((bx, ry, bz), (0.09, 0.36, 0.09), mat="mc3_mech_recess", bucket="fine")
        b.add_box((tx + (2.42 if tx > 0 else -2.42), 0.0, 4.45), (0.10, 5.8, 0.24), mat="mc3_emissive_cyan", bucket="raw")
        # Top pressure-relief valve domes & vertical vent stacks
        for vy in (-2.2, 2.2):
            b.add_cyl((tx, vy, 6.65), (tx, vy, 7.65), 0.45, 0.35, mat="mc3_armor_slate", bucket="frame", segs=12)
            b.add_bolted_flange_ring(tx, vy, 7.55, 0.25, 0.55, h=0.14, n_bolts=8)

    # Elevated steel Warren truss pipe-bridge & central inspection catwalk (Z = 7.4)
    b.add_catwalk_run((0.0, -7.2, 6.8), (0.0, +7.2, 6.8), width=1.65, rail_left=True, rail_right=True, brackets=False)
    for py in (-5.8, 0.0, 5.8):
        b.add_i_beam((0.0, py, 0.7), (0.0, py, 6.8), depth=0.38, flange_w=0.28, mat="mc3_steel_truss")
        b.add_i_beam((-6.8, py, 8.6), (+6.8, py, 8.6), depth=0.42, flange_w=0.28, mat="mc3_steel_truss")
    for sx in (-1.0, 1.0):
        b.add_i_beam((sx * 6.8, -5.8, 0.7), (sx * 6.8, -5.8, 8.8), depth=0.40, flange_w=0.30, mat="mc3_steel_truss")
        b.add_i_beam((sx * 6.8, +5.8, 0.7), (sx * 6.8, +5.8, 8.8), depth=0.40, flange_w=0.30, mat="mc3_steel_truss")

    # Sweeping Bezier-style overhead manifold pipe bundles connecting both tanks & rear vaporizer stacks!
    b.add_pipe_bundle([(-3.8, -2.2, 7.6), (-3.8, -2.2, 8.9), (3.8, -2.2, 8.9), (3.8, -2.2, 7.6)], n_pipes=3, pipe_r=0.13, spacing=0.32, offset_dir=(0.0, 1.0, 0.0), n_clamps=6)
    b.add_pipe_bundle([(-3.8, +2.2, 7.6), (-3.8, +2.2, 8.9), (3.8, +2.2, 8.9), (3.8, +2.2, 7.6)], n_pipes=3, pipe_r=0.13, spacing=0.32, offset_dir=(0.0, 1.0, 0.0), n_clamps=6)
    b.add_pipe_bundle([(0.0, -5.8, 8.9), (0.0, 5.8, 8.9), (0.0, 7.2, 6.5), (0.0, 7.2, 1.2)], n_pipes=4, pipe_r=0.12, spacing=0.28, offset_dir=(1.0, 0.0, 0.0), n_clamps=8)

    # Twin tall vertical vaporizer fin stacks at rear corners (Z = 0.7..12.8)
    for vx in (-6.2, 6.2):
        b.add_cyl((vx, 6.2, 0.7), (vx, 6.2, 12.6), 0.72, 0.58, mat="mc3_armor_dark", bucket="frame", segs=16)
        b.add_bolted_flange_ring(vx, 6.2, 4.2, 0.60, 0.95, h=0.20, n_bolts=10)
        b.add_bolted_flange_ring(vx, 6.2, 8.4, 0.56, 0.90, h=0.20, n_bolts=10)
        for k in range(8):
            a = k * math.pi / 4.0
            b.add_box((vx + 0.85 * math.cos(a), 6.2 + 0.85 * math.sin(a), 6.4), (0.45, 0.06, 9.8), mat="mc3_armor_slate", bucket="fine", rot=(0.0, 0.0, a))
        b.add_sphere((vx, 6.2, 12.95), 0.14, mat="mc3_emissive_amber", bucket="raw", u_segs=10, v_segs=8)

    # Wave 6J Tier-3: Cryo tank pressure handwheels, flanged transfer manifold, pump junction box & Fresnel hazard beacons
    tb = _mc3_t3(b)
    for tx in (-3.8, 3.8):
        t3.add_rotary_handwheel_valve(tb, center=(tx, -6.15, 4.45), radius=0.22, spokes=5, stem_h=0.20, wheel_mat="accent", palette=MC3_TIER3_PALETTE)
        t3.add_flanged_pipe_elbow_manifold(tb, center=(tx, -5.85, 3.45), pipe_r=0.14, bend_r=0.32, bolt_count=8, palette=MC3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(0.0, -7.85, 1.45), width=0.96, height=0.88, depth=0.28, palette=MC3_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(-6.2, 6.2, 12.95), radius=0.18, height=0.38, emitter_mat="emi_amber", palette=MC3_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(+6.2, 6.2, 12.95), radius=0.18, height=0.38, emitter_mat="emi_amber", palette=MC3_TIER3_PALETTE)

    b.add_collider_box((0.0, 0.0, 5.0), (16.0, 16.0, 10.0))
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=False)


def build_blast_deflector_16m(biome: str = "vesper", *, builder: Any = None):
    """16m-wide carrier jet-blast deflector shield: 6 independent angled louvered titanium blast
    panels with rear stiffener ribs, 12 heavy telescopic hydraulic tilt pistons anchored in concrete
    pit pockets, rear manifold cooling pipework & perimeter hazard-amber curbing!"""
    b = builder if builder is not None else _CitadelBuilder("mc3_blast_deflector_16m")
    # Concrete base pit & perimeter hazard-amber deck frame (16m x 6.4m)
    b.add_box((0.0, 0.0, 0.22), (16.0, 6.4, 0.44), mat="mc3_armor_dark", bucket="chunky")
    b.add_box((0.0, -3.05, 0.46), (16.0, 0.34, 0.14), mat="mc3_hazard_amber", bucket="frame")
    b.add_box((0.0, +3.05, 0.46), (16.0, 0.34, 0.14), mat="mc3_hazard_amber", bucket="frame")
    b.add_box((0.0, 0.4, 0.45), (15.0, 4.8, 0.06), mat="mc3_grate", bucket="raw")

    # 6 independent angled louvered titanium blast panels (tilted 50° facing -Y)
    tilt = math.radians(50.0)
    panel_w = 2.42
    for i in range(6):
        px = -6.45 + i * 2.58
        # Heavy hinge pillow blocks at front lip
        for hx in (-0.95, 0.95):
            b.add_box((px + hx, -2.25, 0.65), (0.36, 0.62, 0.58), mat="mc3_steel_truss", bucket="frame")
            b.add_cyl((px + hx - 0.22, -2.25, 0.72), (px + hx + 0.22, -2.25, 0.72), 0.13, 0.13, mat="mc3_chrome_piston", bucket="fine", segs=12)
        # Main angled armor blast leaf
        cy, cz = -0.55, 2.35
        b.add_box((px, cy, cz), (panel_w, 0.34, 4.65), mat="mc3_hull_plated", bucket="plate", rot=(-tilt, 0.0, 0.0))
        # Front thermal deflection ribs & recessed cooling slots
        for ri in range(6):
            off = -1.85 + ri * 0.74
            ry = cy - off * math.sin(tilt) - 0.18 * math.cos(tilt)
            rz = cz + off * math.cos(tilt) - 0.18 * math.sin(tilt)
            b.add_box((px, ry, rz), (panel_w - 0.18, 0.12, 0.24), mat="mc3_armor_slate", bucket="fine", rot=(-tilt, 0.0, 0.0))
        # Rear vertical I-beam stiffeners & 2 heavy telescopic hydraulic tilt pistons per leaf (= 12 pistons!)
        for hx in (-0.78, 0.78):
            b.add_box((px + hx, cy + 0.26 * math.cos(tilt), cz + 0.26 * math.sin(tilt)), (0.18, 0.32, 4.2), mat="mc3_steel_truss", bucket="frame", rot=(-tilt, 0.0, 0.0))
            b.add_hydraulic_piston((px + hx, 2.25, 0.55), (px + hx, 0.25, 3.35), r_cyl=0.14, r_rod=0.085)

    # Rear hydraulic pressure distribution manifold pipe bundle + end warning beacons
    b.add_pipe_bundle([(-7.4, 2.55, 0.85), (0.0, 2.55, 0.85), (+7.4, 2.55, 0.85)], n_pipes=3, pipe_r=0.085, spacing=0.22, offset_dir=(0.0, 0.0, 1.0), n_clamps=8)
    for sx in (-1.0, 1.0):
        b.add_box((sx * 7.8, -2.5, 1.25), (0.48, 0.58, 1.75), mat="mc3_armor_dark", bucket="frame")
        b.add_sphere((sx * 7.8, -2.5, 2.25), 0.15, mat="mc3_emissive_amber", bucket="raw", u_segs=10, v_segs=8)

    # Wave 6J Tier-3: Hydraulic control junction, rear flanged manifold with handwheel valves & Fresnel warning beacons
    tb = _mc3_t3(b)
    t3.add_flanged_pipe_elbow_manifold(tb, center=(0.0, 2.55, 1.35), pipe_r=0.10, bend_r=0.24, bolt_count=6, palette=MC3_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(tb, center=(-3.6, 2.72, 1.35), radius=0.14, spokes=5, stem_h=0.14, wheel_mat="accent", palette=MC3_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(tb, center=(+3.6, 2.72, 1.35), radius=0.14, spokes=5, stem_h=0.14, wheel_mat="accent", palette=MC3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(0.0, 2.72, 1.15), width=0.82, height=0.74, depth=0.24, rot=(0.0, 0.0, math.pi), palette=MC3_TIER3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_fresnel_strobe_beacon(tb, center=(sx * 7.8, -2.5, 2.28), radius=0.14, height=0.30, emitter_mat="emi_amber", palette=MC3_TIER3_PALETTE)

    b.add_collider_box((0.0, 0.0, 2.2), (16.0, 6.4, 4.4))
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=False)


def build_deck_gantry_flood_mast(biome: str = "vesper", *, builder: Any = None):
    """14m-tall articulated cantilevered carrier deck floodlight & tactical sensor tower:
    bolted octagonal plinth, tapered steel Warren lattice mast, mid-height service platform with
    railing & ladder, twin curved floodlight boom holding 6 caged LED housings & ILS radar dish!"""
    b = builder if builder is not None else _CitadelBuilder("mc3_deck_gantry_flood_mast")
    # Heavy bolted armored plinth & power junction cabinet (Z = 0..2.2)
    b.add_prism(_oct_pts(1.55), 0.0, 0.55, mat="mc3_concrete", bucket="chunky")
    b.add_bolted_flange_ring(0.0, 0.0, 0.55, 0.85, 1.45, h=0.20, n_bolts=12)
    b.add_tapered_prism(_chamfer_rect(1.05, 1.05, 0.25), _chamfer_rect(0.78, 0.78, 0.18), 0.72, 2.4, mat="mc3_armor_dark", bucket="chunky")
    b.add_hvac_louver_unit((0.0, -0.94, 1.55), 1.1, 1.0, depth=0.20, facing="-Y", n_vanes=5)
    b.add_box((0.0, 0.92, 1.45), (1.05, 0.42, 1.15), mat="mc3_hull_plated", bucket="plate")

    # 4-leg tapered steel lattice mast from Z = 2.4 up to Z = 13.6
    n_tiers = 8
    prev_pts = None
    for ti in range(n_tiers + 1):
        f = ti / n_tiers
        r = 0.68 * (1.0 - f) + 0.34 * f
        z = 2.4 + f * 11.2
        pts = [(-r, -r, z), (r, -r, z), (r, r, z), (-r, r, z)]
        for k in range(4):
            b.add_beam(pts[k], pts[(k + 1) % 4], 0.075, 0.075, mat="mc3_steel_truss", bucket="fine")
        if prev_pts is not None:
            for k in range(4):
                b.add_beam(prev_pts[k], pts[k], 0.11, 0.11, mat="mc3_steel_truss", bucket="frame")
                b.add_beam(prev_pts[k], pts[(k + 1) % 4], 0.055, 0.055, mat="mc3_armor_slate", bucket="fine")
        prev_pts = pts

    # Vertical service ladder & armored power conduit bundle climbing the +Y face
    for lx in (-0.24, 0.24):
        b.add_cyl((lx, 0.78, 0.8), (lx, 0.56, 9.6), 0.028, 0.028, mat="mc3_armor_slate", bucket="fine", segs=6)
    for rz in range(24):
        z = 1.1 + rz * 0.36
        y = 0.78 - (z - 0.8) * 0.025
        b.add_cyl((-0.24, y, z), (0.24, y, z), 0.018, 0.018, mat="mc3_chrome_piston", bucket="fine", segs=6)
    b.add_pipe_bundle([(-0.85, 0.0, 0.8), (-0.52, 0.0, 12.8)], n_pipes=3, pipe_r=0.048, spacing=0.12, offset_dir=(0.0, 1.0, 0.0), n_clamps=7)

    # Mid-height service catwalk platform at Z = 9.2
    b.add_catwalk_run((-1.35, 0.0, 9.2), (1.35, 0.0, 9.2), width=2.2, rail_left=True, rail_right=True, brackets=False)

    # Cantilevered forward floodlight gantry head (Z = 13.4..14.4) holding 6 detailed caged LED housings!
    b.add_warren_truss((0.0, 0.6, 13.8), (0.0, -3.2, 13.8), depth=0.72, width=0.68, n_bays=3, add_bolts=False)
    b.add_box((0.0, -3.2, 13.65), (4.6, 0.52, 0.34), mat="mc3_armor_dark", bucket="frame")
    b.add_floodlight_cage((-1.45, -3.45, 13.45), yaw=0.0, pitch=-0.48, count=2, scale=0.95)
    b.add_floodlight_cage((0.0,   -3.45, 13.45), yaw=0.0, pitch=-0.48, count=2, scale=0.95)
    b.add_floodlight_cage((+1.45, -3.45, 13.45), yaw=0.0, pitch=-0.48, count=2, scale=0.95)
    # Top weather/ILS comms mast & red aviation strobe
    b.add_comms_mast((0.0, 0.1, 13.9), height=4.4, dish_yaw=-1.57)

    # Wave 6J Tier-3: Base control junction, keypad lockout, braided mast power loom & boom Fresnel strobes
    tb = _mc3_t3(b)
    t3.add_cable_gland_junction_box(tb, center=(0.0, 1.14, 1.45), width=0.72, height=0.82, depth=0.22, rot=(0.0, 0.0, math.pi), palette=MC3_TIER3_PALETTE)
    t3.add_keypad_access_terminal(tb, center=(1.02, 0.0, 1.42), width=0.20, height=0.30, depth=0.058, rot=(0.0, 0.0, math.pi * 0.5), palette=MC3_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(-2.15, -3.2, 13.92), radius=0.12, height=0.26, emitter_mat="emi_red", palette=MC3_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(+2.15, -3.2, 13.92), radius=0.12, height=0.26, emitter_mat="emi_red", palette=MC3_TIER3_PALETTE)
    t3.add_braided_hose_loom(
        tb,
        p0=(0.78, 0.12, 2.2),
        p1=(0.68, 0.12, 6.0),
        p2=(0.56, -0.18, 9.8),
        p3=(0.45, -0.45, 13.4),
        radius=0.026,
        strands=2,
        palette=MC3_TIER3_PALETTE,
    )

    b.add_collider_box((0.0, 0.0, 7.2), (2.8, 2.8, 14.4))
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=False)


# ==============================================================================================
# 6. CATEGORY 3 — Soaring Navigable 14.4m Hangar & War Room Interiors (10 Parts, >= 0.50m!)
# ==============================================================================================

def build_int_hangar_vault_rib_16m(biome: str = "vesper", *, builder: Any = None):
    """Soaring 16m-span x 14.4m-tall watertight hangar vault structural arch rib (0.95m deep):
    sloped box-girder steel legs with bolted gusset flanges, arched overhead Warren truss beam,
    recessed cyan/warm linear light coves, clamped vertical hydraulic pipe bundles & crane brackets!"""
    b = builder if builder is not None else _CitadelBuilder("mc3_int_hangar_vault_rib_16m")
    # Tier A: Twin colossal sloped box-girder vault legs (X = +-8.0m, Z = 0..14.4m)
    for sx in (-1.0, 1.0):
        b.add_extrude_xz(
            [(sx * 8.65, 0.0), (sx * 8.65, 14.4), (sx * 6.55, 14.4), (sx * 6.55, 11.4), (sx * 7.55, 10.0), (sx * 7.55, 0.0)],
            -0.55, 0.55, mat="mc3_int_wall", bucket="chunky",
        )
        # Inner steel I-beam structural spine + bolted gusset plates at Z = 0, 3.6, 7.2, 10.6
        b.add_i_beam((sx * 7.45, 0.0, 0.2), (sx * 7.45, 0.0, 10.2), depth=0.62, flange_w=0.48, mat="mc3_steel_truss", stiffeners=6)
        for gz in (0.35, 3.6, 7.2, 10.2):
            b.add_box((sx * 7.42, 0.0, gz), (0.95, 1.24, 0.34), mat="mc3_armor_slate", bucket="frame")
            for by in (-0.44, 0.44):
                for bx in (-0.30, 0.30):
                    b.add_box((sx * 7.42 + bx, by, gz + 0.20), (0.06, 0.06, 0.05), mat="mc3_chrome_piston", bucket="fine")
        # Heavy crane-rail corbel bracket at Z = 10.4
        b.add_extrude_xz([(sx * 7.55, 9.6), (sx * 7.55, 10.8), (sx * 6.25, 10.8), (sx * 6.25, 10.35)], -0.48, 0.48, mat="mc3_armor_dark", bucket="chunky")
        b.add_box((sx * 6.55, 0.0, 10.95), (0.38, 1.15, 0.26), mat="mc3_hazard_amber", bucket="frame")
        # Recessed vertical cyan light cove along inner column edge
        b.add_box((sx * 7.20, -0.56, 5.2), (0.12, 0.08, 7.6), mat="mc3_emissive_cyan", bucket="raw")
        b.add_box((sx * 7.20, +0.56, 5.2), (0.12, 0.08, 7.6), mat="mc3_emissive_cyan", bucket="raw")
        # Clamped vertical hydraulic & fuel riser pipe bundle running inside the leg recess
        b.add_pipe_bundle([(sx * 7.82, -0.78, 0.2), (sx * 7.82, -0.78, 10.4), (sx * 6.8, -0.78, 12.2)], n_pipes=3, pipe_r=0.075, spacing=0.19, offset_dir=(0.0, 1.0, 0.0), n_clamps=7)

    # Tier A/B: Overhead soaring Warren steel vault truss spanning X = -7.2..+7.2 at Z = 12.2..14.3!
    b.add_warren_truss((-7.2, 0.0, 14.2), (+7.2, 0.0, 14.2), depth=2.15, width=0.95, n_bays=7, add_bolts=True)
    # Angled haunch knee braces joining columns to overhead truss
    for sx in (-1.0, 1.0):
        b.add_i_beam((sx * 7.35, 0.0, 10.0), (sx * 4.6, 0.0, 12.15), depth=0.45, flange_w=0.34, mat="mc3_steel_truss", stiffeners=3)
    # Suspended downward caged high-bay hangar floodlights under truss
    for fx in (-4.4, 0.0, 4.4):
        b.add_floodlight_cage((fx, 0.0, 11.75), yaw=0.0, pitch=-1.52, count=2, scale=0.88, lens_mat="mc3_emissive_white")
    # Overhead hydraulic/HVAC trunk pipes running across the truss
    b.add_pipe_bundle([(-7.0, 0.65, 13.1), (0.0, 0.65, 13.1), (+7.0, 0.65, 13.1)], n_pipes=3, pipe_r=0.085, spacing=0.22, offset_dir=(0.0, 0.0, 1.0), n_clamps=6)

    # Wave 6J Tier-3: Vault leg hydraulic shock-mounts, service junction boxes & crane-rail Fresnel beacons (14.5m clear bay span untouched!)
    tb = _mc3_t3(b)
    for sx in (-1.0, 1.0):
        t3.add_cable_gland_junction_box(tb, center=(sx * 7.25, 0.0, 1.85), width=0.64, height=0.80, depth=0.26, rot=(0.0, 0.0, -math.pi * 0.5 if sx > 0 else math.pi * 0.5), palette=MC3_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(tb, center=(sx * 6.55, 0.0, 11.15), radius=0.13, height=0.28, emitter_mat="emi_amber", palette=MC3_TIER3_PALETTE)
        t3.add_rotary_handwheel_valve(tb, center=(sx * 7.65, -0.78, 1.45), radius=0.12, spokes=5, stem_h=0.12, wheel_mat="accent", palette=MC3_TIER3_PALETTE)

    b.add_collider_box((-7.9, 0.0, 7.2), (1.4, 1.2, 14.4))
    b.add_collider_box((+7.9, 0.0, 7.2), (1.4, 1.2, 14.4))
    b.add_collider_box((0.0, 0.0, 13.2), (16.8, 1.2, 2.4))
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=True)


def build_int_hangar_wall_8m(biome: str = "vesper", *, builder: Any = None):
    """8m-wide x 14.4m-tall watertight (0.65m thick) hangar side bulkhead: lower recessed ordnance
    & service alcoves, mid-level multi-vane HVAC exhaust louvers & hydraulic manifolds, illuminated
    ops telemetry display (`citadel_v3_ops_ui.png`), upper acoustic baffles & recessed light coves!"""
    b = builder if builder is not None else _CitadelBuilder("mc3_int_hangar_wall_8m")
    # Watertight solid outer backing wall shell (Y = 0.0..0.65, X = -4..4, Z = 0..14.4)
    b.add_box((0.0, 0.34, 7.2), (8.0, 0.68, 14.4), mat="mc3_int_wall", bucket="chunky")
    # Heavy vertical structural bay divider pilasters at X = +-3.82 and horizontal floor/gallery stringers
    for sx in (-1.0, 1.0):
        b.add_box((sx * 3.80, -0.14, 7.2), (0.48, 0.56, 14.4), mat="mc3_armor_dark", bucket="chunky")
        b.add_box((sx * 3.56, -0.32, 5.4), (0.08, 0.08, 8.6), mat="mc3_emissive_cyan", bucket="raw")
    for hz in (0.28, 3.95, 8.15, 11.95, 14.15):
        b.add_box((0.0, -0.12, hz), (8.0, 0.52, 0.36), mat="mc3_armor_slate", bucket="frame")

    # Lower Tier (Z = 0.5..3.8): Left recessed ops telemetry bay + Right recessed equipment/manifold alcove
    b.add_recessed_armor_bay((-1.75, -0.02, 2.15), 3.3, 3.1, depth=0.34, facing="-Y", mat_frame="mc3_armor_dark", mat_panel="mc3_int_wall", n_panels_x=2, n_panels_z=2)
    # Recessed framed Flight-Ops Telemetry Screen (crisp citadel_v3_ops_ui.png — ZERO blank white!)
    b.add_box((-1.75, -0.18, 2.15), (2.45, 0.16, 1.38), mat="mc3_armor_dark", bucket="frame")
    b.add_screen_quad((-1.75, -0.27, 2.15), 2.22, 1.16, mat="mc3_screen_ops", facing="-Y")
    # Right lower hydraulic pump/manifold service bay with valves & clamped pipes
    b.add_recessed_armor_bay((+1.75, -0.02, 2.15), 3.3, 3.1, depth=0.34, facing="-Y", mat_frame="mc3_armor_dark", mat_panel="mc3_mech_recess", n_panels_x=1, n_panels_z=1, add_bolts=False)
    b.add_pipe_bundle([(0.45, -0.22, 0.55), (0.45, -0.22, 3.65), (3.15, -0.22, 3.65), (3.15, -0.22, 0.55)], n_pipes=3, pipe_r=0.065, spacing=0.17, offset_dir=(1.0, 0.0, 0.0), n_clamps=6)
    for vx in (1.15, 1.85, 2.55):
        b.add_cyl((vx, -0.05, 1.65), (vx, -0.35, 1.65), 0.18, 0.18, mat="mc3_hazard_amber", bucket="fine", segs=12)
        b.add_box((vx, -0.24, 2.65), (0.42, 0.24, 0.52), mat="mc3_armor_slate", bucket="fine")

    # Mid Tier (Z = 4.2..7.9): Twin heavy multi-vane HVAC exhaust louvers + warm linear architectural cove
    b.add_hvac_louver_unit((-1.75, -0.06, 6.05), 3.1, 2.75, depth=0.36, facing="-Y", n_vanes=8)
    b.add_hvac_louver_unit((+1.75, -0.06, 6.05), 3.1, 2.75, depth=0.36, facing="-Y", n_vanes=8)
    b.add_box((0.0, -0.32, 4.18), (6.8, 0.10, 0.14), mat="mc3_emissive_warm", bucket="raw")

    # Upper Tier (Z = 8.4..13.9): Deeply recessed composite armor acoustic bays + overhead pipe run + wall flood sconces
    b.add_recessed_armor_bay((0.0, -0.04, 10.05), 6.8, 3.2, depth=0.36, facing="-Y", mat_frame="mc3_armor_dark", mat_panel="mc3_armor_slate", n_panels_x=4, n_panels_z=2, accent_bar="mc3_emissive_amber")
    b.add_pipe_bundle([(-3.95, -0.26, 12.65), (0.0, -0.26, 12.65), (+3.95, -0.26, 12.65)], n_pipes=4, pipe_r=0.075, spacing=0.19, offset_dir=(0.0, 0.0, 1.0), n_clamps=6)
    for fx in (-2.2, 2.2):
        b.add_floodlight_cage((fx, -0.44, 11.45), yaw=0.0, pitch=-0.62, count=2, scale=0.72, lens_mat="mc3_emissive_warm")

    # Floor baseboard hazard trim
    b.add_box((0.0, -0.24, 0.12), (7.6, 0.18, 0.24), mat="mc3_hazard_amber", bucket="frame")

    # Wave 6J Tier-3: Bulkhead hydraulic handwheel valves, keypad access port, toggle bank & junction box
    tb = _mc3_t3(b)
    for vx in (1.15, 1.85, 2.55):
        t3.add_rotary_handwheel_valve(tb, center=(vx, -0.36, 1.65), radius=0.14, spokes=5, stem_h=0.14, wheel_mat="accent", palette=MC3_TIER3_PALETTE)
    t3.add_keypad_access_terminal(tb, center=(-3.25, -0.28, 1.48), width=0.20, height=0.30, depth=0.058, palette=MC3_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(tb, center=(-1.75, -0.28, 1.28), width=0.44, height=0.26, cols=6, rows=1, palette=MC3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(0.0, -0.26, 2.85), width=0.58, height=0.68, depth=0.18, palette=MC3_TIER3_PALETTE)

    b.add_collider_box((0.0, 0.34, 7.2), (8.0, 0.68, 14.4))
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=True)


def build_int_blast_gate_16m(biome: str = "vesper", *, builder: Any = None):
    """Monumental 16m-wide x 14.4m-tall parted armored hangar blast gate (fully navigable!):
    thick chamfered bulkhead surround (1.1m deep), twin heavy interlocking armored door leaves
    retracted partway open with locking teeth, overhead worm-gear drive & 4 heavy hydraulic rams!"""
    b = builder if builder is not None else _CitadelBuilder("mc3_int_blast_gate_16m")
    # Watertight surround frame (X = -8..8, Y = -0.55..0.55, Z = 0..14.4, portal opening 10.8m wide x 9.8m tall!)
    for sx in (-1.0, 1.0):
        b.add_box((sx * 6.75, 0.0, 7.2), (2.7, 1.15, 14.4), mat="mc3_int_wall", bucket="mega")
        b.add_recessed_armor_bay((sx * 6.75, -0.60, 4.8), 2.1, 7.8, depth=0.30, facing="-Y", n_panels_x=1, n_panels_z=4, accent_bar="mc3_emissive_amber")
        # Retracted heavy interlocking armored blast door leaf (protruding 1.6m into the portal on each side)
        b.add_box((sx * 4.65, 0.0, 4.9), (2.2, 0.68, 9.6), mat="mc3_hull_plated", bucket="chunky")
        b.add_box((sx * 3.60, 0.0, 4.9), (0.28, 0.74, 9.5), mat="mc3_hazard_amber", bucket="frame")
        # Interlocking titanium locking pins & recessed blast ribs along door edge
        for pz in (1.4, 3.2, 5.0, 6.8, 8.6):
            b.add_box((sx * 4.75, -0.38, pz), (1.75, 0.16, 0.55), mat="mc3_armor_slate", bucket="frame")
            b.add_cyl((sx * 3.72, 0.0, pz), (sx * 3.35, 0.0, pz), 0.12, 0.10, mat="mc3_chrome_piston", bucket="fine", segs=12)
        # Twin heavy horizontal hydraulic drive rams per door leaf!
        for pz in (2.8, 7.0):
            b.add_hydraulic_piston((sx * 7.6, -0.78, pz), (sx * 4.2, -0.78, pz), r_cyl=0.20, r_rod=0.12)

    # Massive overhead blast-gate header & worm-gear drive housing (Z = 9.8..14.4)
    b.add_box((0.0, 0.0, 12.1), (16.0, 1.25, 4.6), mat="mc3_int_wall", bucket="mega")
    b.add_box((0.0, -0.68, 10.45), (12.6, 0.42, 1.15), mat="mc3_armor_dark", bucket="chunky")
    b.add_box((0.0, -0.92, 10.12), (11.2, 0.14, 0.24), mat="mc3_emissive_cyan", bucket="raw")
    # Overhead heavy actuator gearbox, rotary drive shaft & louver cooling vents
    b.add_cyl((-6.2, -0.82, 12.4), (+6.2, -0.82, 12.4), 0.22, 0.22, mat="mc3_chrome_piston", bucket="sculpt", segs=14)
    for gx in (-4.8, 0.0, 4.8):
        b.add_box((gx, -0.80, 12.4), (1.85, 0.85, 1.45), mat="mc3_armor_slate", bucket="chunky")
        b.add_hvac_louver_unit((gx, -1.25, 12.4), 1.35, 0.95, depth=0.18, facing="-Y", n_vanes=5)
    # Recessed steel floor guide track grate
    b.add_box((0.0, 0.0, 0.03), (11.2, 1.15, 0.06), mat="mc3_grate", bucket="raw")
    b.add_box((0.0, -0.66, 0.04), (11.4, 0.18, 0.05), mat="mc3_hazard_amber", bucket="fine")
    b.add_box((0.0, +0.66, 0.04), (11.4, 0.18, 0.05), mat="mc3_hazard_amber", bucket="fine")

    # Wave 6J Tier-3: Blast-gate keypad access terminals, hydraulic override handwheels & header Fresnel strobes (clear portal X in [-3.2, +3.2], Z in [0.1, 9.6] 100% open!)
    tb = _mc3_t3(b)
    for sx in (-1.0, 1.0):
        t3.add_keypad_access_terminal(tb, center=(sx * 6.55, -0.82, 1.55), width=0.24, height=0.36, depth=0.070, palette=MC3_TIER3_PALETTE)
        t3.add_rotary_handwheel_valve(tb, center=(sx * 7.25, -0.82, 2.25), radius=0.18, spokes=5, stem_h=0.16, wheel_mat="accent", palette=MC3_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(tb, center=(sx * 5.8, -0.96, 10.65), radius=0.16, height=0.34, emitter_mat="emi_amber", palette=MC3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(-2.6, -1.02, 12.4), width=0.92, height=0.82, depth=0.24, palette=MC3_TIER3_PALETTE)

    b.add_collider_box((-6.2, 0.0, 7.2), (3.8, 1.3, 14.4))
    b.add_collider_box((+6.2, 0.0, 7.2), (3.8, 1.3, 14.4))
    b.add_collider_box((0.0, 0.0, 12.1), (16.0, 1.3, 4.6))
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=True)


def build_int_catwalk_stair_8m(biome: str = "vesper", *, builder: Any = None):
    """8m-long elevated hangar/war-room observation catwalk & navigable staircase (3.6m rise):
    heavy steel I-beam cantilevers with bolted wall plates, recessed steel grate deck, individual
    anti-slip stair treads, double-bar handrails, safety kickplates & underslung conduit trays!"""
    b = builder if builder is not None else _CitadelBuilder("mc3_int_catwalk_stair_8m")
    # Upper gallery deck spanning Y = 0..4.0, X = 0..2.2 at Z = 3.6
    b.add_catwalk_run((1.1, 0.0, 3.6), (1.1, 4.0, 3.6), width=2.2, rail_left=True, rail_right=False, brackets=False)
    # Heavy wall-anchored steel I-beam cantilever brackets supporting the deck at Z = 3.6
    for by in (0.35, 2.0, 3.65):
        b.add_box((2.22, by, 2.75), (0.14, 0.56, 2.15), mat="mc3_armor_slate", bucket="frame")
        b.add_i_beam((0.05, by, 3.45), (2.20, by, 3.45), depth=0.28, flange_w=0.20, mat="mc3_steel_truss")
        b.add_i_beam((0.35, by, 3.35), (2.20, by, 1.85), depth=0.24, flange_w=0.18, mat="mc3_steel_truss")
        # Bolted anchor plate fasteners
        for bz in (1.95, 2.75, 3.55):
            b.add_box((2.12, by - 0.18, bz), (0.06, 0.06, 0.06), mat="mc3_chrome_piston", bucket="fine")
            b.add_box((2.12, by + 0.18, bz), (0.06, 0.06, 0.06), mat="mc3_chrome_piston", bucket="fine")

    # Navigable flight of 15 individual bolted stair treads from Y = -4.0, Z = 0.0 up to Y = 0.0, Z = 3.6!
    n_steps = 15
    for s_x in (0.12, 2.08):
        b.add_i_beam((s_x, -4.0, 0.05), (s_x, 0.0, 3.60), depth=0.28, flange_w=0.16, mat="mc3_steel_truss")
    for k in range(n_steps):
        frac = (k + 0.5) / n_steps
        sy = -4.0 + frac * 4.0
        sz = frac * 3.6
        b.add_box((1.10, sy, sz), (1.92, 0.30, 0.065), mat="mc3_grate", bucket="frame")
        b.add_box((1.10, sy - 0.135, sz + 0.015), (1.90, 0.045, 0.05), mat="mc3_hazard_amber", bucket="fine")
        # Subtle under-tread LED strip every 3rd step
        if k % 3 == 0:
            b.add_box((1.10, sy - 0.14, sz - 0.045), (1.45, 0.03, 0.035), mat="mc3_emissive_cyan", bucket="raw")

    # Continuous sloped stair handrails & vertical stanchions along X = 0.08 (open side)
    for rz, rad in ((1.08, 0.032), (0.58, 0.024)):
        b.add_cyl((0.08, -4.0, rz), (0.08, 0.0, 3.6 + rz), rad, rad, mat="mc3_armor_slate", bucket="fine", segs=8)
    for k in range(6):
        f = k / 5.0
        py = -4.0 + f * 4.0
        pz = f * 3.6
        b.add_beam((0.08, py, pz), (0.08, py, pz + 1.12), 0.055, 0.055, mat="mc3_steel_truss", bucket="fine")

    # Underslung armored conduit pipe bundle & downward LED bar under the landing deck
    b.add_pipe_bundle([(0.65, 0.2, 3.15), (0.65, 3.8, 3.15)], n_pipes=3, pipe_r=0.055, spacing=0.14, offset_dir=(1.0, 0.0, 0.0), n_clamps=4)
    b.add_box((1.25, 2.0, 3.22), (0.18, 3.2, 0.08), mat="mc3_emissive_warm", bucket="raw")

    # Wave 6J Tier-3: Under-landing flanged conduit manifold, safety stanchion Fresnel beacons & wall-mount junction box (stairs & landing 100% clear!)
    tb = _mc3_t3(b)
    t3.add_cable_gland_junction_box(tb, center=(1.85, 2.0, 2.65), width=0.48, height=0.54, depth=0.20, rot=(0.0, 0.0, -math.pi * 0.5), palette=MC3_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(0.08, -3.95, 1.16), radius=0.065, height=0.16, emitter_mat="emi_amber", palette=MC3_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(0.08, 0.0, 4.76), radius=0.065, height=0.16, emitter_mat="emi_cyan", palette=MC3_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(tb, center=(1.62, 2.0, 3.12), pipe_r=0.052, bend_r=0.14, bolt_count=6, palette=MC3_TIER3_PALETTE)

    b.add_collider_box((1.1, 2.0, 3.5), (2.2, 4.0, 0.25))
    b.add_collider_box((1.1, -2.0, 1.8), (2.2, 4.0, 3.6))
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=True)


def build_int_deck_floor_8m(biome: str = "vesper", *, builder: Any = None):
    """8m x 8m watertight (0.55m thick) satin-slate hangar/war-room structural deck tile:
    bevelled armor deck plates, twin recessed steel drainage trenches (`mc3_grate` strictly recessed),
    4 recessed ship tie-down padeyes, amber guide strips & structural I-beam sub-frame!"""
    b = builder if builder is not None else _CitadelBuilder("mc3_int_deck_floor_8m")
    # Solid watertight sub-slab (Z = -0.55..-0.06)
    b.add_box((0.0, 0.0, -0.32), (8.0, 8.0, 0.48), mat="mc3_armor_dark", bucket="chunky")
    # Bevelled satin-slate interior deck panels with crisp expansion seams
    for ix, (px, sx) in enumerate(((-3.0, 1.85), (0.0, 2.85), (+3.0, 1.85))):
        for iy in (-2.0, 2.0):
            b.add_box((px, iy, -0.04), (sx, 3.86, 0.08), mat="mc3_int_floor", bucket="plate")
    # Twin recessed steel floor-grate cable/drainage trenches at X = +-1.76 (strictly recessed!)
    for gx in (-1.76, 1.76):
        b.add_box((gx, 0.0, -0.08), (0.62, 7.96, 0.08), mat="mc3_mech_recess", bucket="raw")
        b.add_box((gx, 0.0, -0.03), (0.52, 7.92, 0.05), mat="mc3_grate", bucket="raw")
        # Physical steel grate cross-bars for true close-up geometric crispness!
        for gy in range(-7, 8):
            b.add_box((gx, gy * 0.52, -0.012), (0.50, 0.045, 0.035), mat="mc3_steel_truss", bucket="fine")
        # Hazard-amber curb strips framing the trench
        b.add_box((gx - 0.31, 0.0, -0.008), (0.065, 7.96, 0.025), mat="mc3_hazard_amber", bucket="fine")
        b.add_box((gx + 0.31, 0.0, -0.008), (0.065, 7.96, 0.025), mat="mc3_hazard_amber", bucket="fine")
        # Recessed sub-floor coolant pipes visible through grate edge
        b.add_cyl((gx - 0.12, -3.95, -0.10), (gx - 0.12, 3.95, -0.10), 0.055, 0.055, mat="mc3_armor_slate", bucket="sculpt", segs=8)
        b.add_cyl((gx + 0.12, -3.95, -0.10), (gx + 0.12, 3.95, -0.10), 0.055, 0.055, mat="mc3_cable_black", bucket="sculpt", segs=8)

    # 4 recessed tie-down pits + bolted panel corners
    for tx in (-3.0, 3.0):
        for ty in (-2.0, 2.0):
            b.add_tiedown_pit(tx, ty, 0.0)
    # Recessed centerline runway amber LED pucks
    for ly in (-3.0, -1.0, 1.0, 3.0):
        b.add_box((0.0, ly, 0.005), (0.14, 0.62, 0.025), mat="mc3_emissive_amber", bucket="raw")

    # Wave 6J Tier-3: Flush hangar tie-down D-rings & sub-grate flanged coolant elbows (floor surface Z=0.0 100% flat & walkable!)
    tb = _mc3_t3(b)
    for tx in (-3.0, 3.0):
        for ty in (-3.2, 3.2):
            t3.add_tie_down_d_ring_recess(tb, center=(tx, ty, 0.005), size=0.22, palette=MC3_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(tb, center=(-1.76, 0.0, -0.10), pipe_r=0.048, bend_r=0.12, bolt_count=6, palette=MC3_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(tb, center=(+1.76, 0.0, -0.10), pipe_r=0.048, bend_r=0.12, bolt_count=6, palette=MC3_TIER3_PALETTE)

    b.add_collider_box((0.0, 0.0, -0.28), (8.0, 8.0, 0.56))
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=True)


def build_int_cove_ceiling_8m(biome: str = "vesper", *, builder: Any = None):
    """8m x 8m watertight (0.72m thick) architectural bulkhead ceiling: deeply coffered I-beam ribs,
    recessed multi-bar linear cyan/warm light coves with protective diffuser louvers, overhead armored
    HVAC duct trunking, suspended pipe runs & fire-suppression sprinkler heads!"""
    b = builder if builder is not None else _CitadelBuilder("mc3_int_cove_ceiling_8m")
    # Solid watertight upper roof slab (Z = 0.25..0.75)
    b.add_box((0.0, 0.0, 0.52), (8.0, 8.0, 0.50), mat="mc3_armor_dark", bucket="chunky")
    # Coffered primary perimeter & cruciform steel I-beam ribs (Z = -0.35..0.28)
    for px in (-3.80, 0.0, 3.80):
        b.add_i_beam((px, -3.95, 0.02), (px, +3.95, 0.02), depth=0.52, flange_w=0.34, mat="mc3_int_wall", stiffeners=4)
    for py in (-3.80, 0.0, 3.80):
        b.add_i_beam((-3.95, py, 0.02), (+3.95, py, 0.02), depth=0.52, flange_w=0.34, mat="mc3_int_wall", stiffeners=4)

    # 4 recessed illuminated ceiling coffers with diffuser louver fins & cyan/warm glow strips
    for cx in (-1.9, 1.9):
        for cy in (-1.9, 1.9):
            b.add_box((cx, cy, 0.24), (3.15, 3.15, 0.06), mat="mc3_mech_recess", bucket="raw")
            # Recessed linear light bars inside coffer
            for oy in (-0.85, 0.0, 0.85):
                b.add_box((cx, cy + oy, 0.18), (2.75, 0.34, 0.06), mat="mc3_emissive_white" if oy == 0.0 else "mc3_emissive_cyan", bucket="raw")
            # Protective aluminum glare baffle fins across the light coffer
            for ox in (-1.1, -0.55, 0.0, 0.55, 1.1):
                b.add_box((cx + ox, cy, 0.05), (0.045, 2.95, 0.18), mat="mc3_armor_slate", bucket="fine")

    # Suspended armored pipe bundle & HVAC ducting along the central spine
    b.add_pipe_bundle([(-3.95, -0.55, -0.26), (3.95, -0.55, -0.26)], n_pipes=3, pipe_r=0.06, spacing=0.16, offset_dir=(0.0, 1.0, 0.0), n_clamps=5)
    b.add_pipe_bundle([(-3.95, +0.55, -0.26), (3.95, +0.55, -0.26)], n_pipes=2, pipe_r=0.065, spacing=0.18, offset_dir=(0.0, 1.0, 0.0), n_clamps=5)
    # 4 corner fire-suppression sprinkler nozzles & sensor domes
    for sx in (-2.8, 2.8):
        for sy in (-2.8, 2.8):
            b.add_cyl((sx, sy, 0.22), (sx, sy, -0.14), 0.08, 0.05, mat="mc3_chrome_piston", bucket="fine", segs=10)
            b.add_sphere((sx, sy, -0.16), 0.06, mat="mc3_emissive_amber", bucket="raw", u_segs=8, v_segs=6)

    # Wave 6J Tier-3: Coffered overhead flanged coolant manifold, shutoff handwheel & ceiling status beacons
    tb = _mc3_t3(b)
    t3.add_flanged_pipe_elbow_manifold(tb, center=(0.0, 0.0, -0.22), pipe_r=0.058, bend_r=0.15, bolt_count=6, palette=MC3_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(tb, center=(0.0, -0.55, -0.24), radius=0.10, spokes=5, stem_h=0.10, wheel_mat="accent", palette=MC3_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(0.0, 0.0, -0.26), radius=0.09, height=0.18, emitter_mat="emi_cyan", palette=MC3_TIER3_PALETTE)

    b.add_collider_box((0.0, 0.0, 0.35), (8.0, 8.0, 0.72))
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=True)


def build_int_warroom_viewport_8m(biome: str = "vesper", *, builder: Any = None):
    """8m-wide x 7.2m-tall canted (11 deg) panoramic armored War Room observation window wall:
    deep slanted titanium primary mullions with bolted flange caps, horizontal transom girders,
    recessed base radiator louvers & floor conduit trench, upper light cove & armored blast shutters!"""
    b = builder if builder is not None else _CitadelBuilder("mc3_int_warroom_viewport_8m")
    # Watertight concrete/titanium lower knee wall (Z = 0..1.05, Y = -0.35..0.55)
    b.add_box((0.0, 0.12, 0.52), (8.0, 0.88, 1.04), mat="mc3_int_wall", bucket="chunky")
    b.add_box((0.0, -0.34, 1.05), (8.0, 0.36, 0.14), mat="mc3_armor_slate", bucket="frame")
    # Recessed lower perimeter HVAC defroster louver vents & cyan floor strip
    for lx in (-2.4, 0.0, 2.4):
        b.add_hvac_louver_unit((lx, -0.34, 0.52), 1.85, 0.54, depth=0.20, facing="-Y", n_vanes=4)
    b.add_box((0.0, -0.38, 0.12), (7.6, 0.08, 0.10), mat="mc3_emissive_cyan", bucket="raw")

    # Massive upper canted header lintel with recessed glare-shield light cove (Z = 6.35..7.20)
    b.add_box((0.0, 0.78, 6.78), (8.0, 1.05, 0.86), mat="mc3_int_wall", bucket="chunky")
    b.add_box((0.0, 0.24, 6.34), (7.8, 0.14, 0.16), mat="mc3_emissive_cyan", bucket="raw")
    # Canted open panoramic armored embrasure viewport (ZERO translucent mc3_glass! Recessed blast-shutter tracks & HUD edge bars!)
    cant = math.atan2(1.00, 5.30)
    b.add_box((0.0, 0.08, 1.24), (7.65, 0.16, 0.22), mat="mc3_armor_dark", bucket="frame", rot=(-cant, 0.0, 0.0))
    b.add_box((0.0, 1.00, 6.16), (7.65, 0.18, 0.28), mat="mc3_armor_dark", bucket="frame", rot=(-cant, 0.0, 0.0))
    b.add_box((0.0, 0.14, 1.38), (7.50, 0.05, 0.05), mat="mc3_emissive_cyan", bucket="raw", rot=(-cant, 0.0, 0.0))

    # 4 heavy canted titanium structural mullions (X = -3.82, -1.28, +1.28, +3.82) with bolted flange plates!
    for mx in (-3.82, -1.28, 1.28, 3.82):
        w_m = 0.44 if abs(mx) > 2.5 else 0.28
        b.add_i_beam((mx, 0.02, 0.95), (mx, 1.02, 6.45), depth=0.58, flange_w=w_m, mat="mc3_armor_dark", up_hint=(0.0, 1.0, 0.0), stiffeners=4)
        # Bolted gusset shoes at sill & lintel
        for mz, my in ((1.10, 0.04), (6.28, 0.98)):
            b.add_box((mx, my - 0.12, mz), (w_m + 0.18, 0.42, 0.26), mat="mc3_armor_slate", bucket="frame")
            for bx in (-w_m * 0.42, w_m * 0.42):
                b.add_box((mx + bx, my - 0.34, mz), (0.05, 0.05, 0.05), mat="mc3_chrome_piston", bucket="fine")
        # Vertical armored defroster pipe along outer mullions
        if abs(mx) > 2.5:
            b.add_pipe_bundle([(mx * 0.92, -0.18, 1.05), (mx * 0.92, 0.80, 6.35)], n_pipes=2, pipe_r=0.045, spacing=0.12, offset_dir=(1.0, 0.0, 0.0), n_clamps=5)

    # Horizontal canted transom tie-beam at Z = 4.65
    b.add_i_beam((-3.95, 0.72, 4.65), (+3.95, 0.72, 4.65), depth=0.22, flange_w=0.38, mat="mc3_armor_slate", up_hint=(0.0, 1.0, 0.0))

    # Wave 6J Tier-3: Blast-shutter hydraulic rams on outer mullions, sill toggle control bank & corner junction box
    tb = _mc3_t3(b)
    for sx in (-1.0, 1.0):
        t3.add_telescoping_hydraulic_piston(tb, p0=(sx * 3.56, 0.04, 1.18), p1=(sx * 3.56, 0.34, 2.75), barrel_r=0.065, palette=MC3_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(tb, center=(0.0, -0.34, 1.14), width=0.44, height=0.22, cols=6, rows=1, palette=MC3_TIER3_PALETTE)
    t3.add_keypad_access_terminal(tb, center=(-3.45, -0.36, 0.68), width=0.18, height=0.26, depth=0.052, palette=MC3_TIER3_PALETTE)

    b.add_collider_box((0.0, 0.45, 3.6), (8.0, 1.1, 7.2))
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=True)


def build_int_fleet_holo_table(biome: str = "vesper", *, builder: Any = None):
    """Hero 6.4m-diameter octagonal sunken Citadel Command Holo-Theatre Table:
    stepped chamfered podium with lit step risers, 8 angled operator sub-consoles with crisp
    patterned `citadel_v3_ui.png` screens, recessed dark-titanium optical emitter well with 16 lenses,
    and an INTRICATE WIREFRAME 3D HOLOGRAPHIC THEATRE PROJECTION (gorge topography grid, orbital
    trajectory rings & miniature carrier/squadron icons — NEVER a blown-out solid white disk!)."""
    b = builder if builder is not None else _CitadelBuilder("mc3_int_fleet_holo_table")
    # Tier A: Stepped octagonal armored command dais (Z = 0..0.38) + heavy octagonal table chassis (Z = 0.38..1.05)
    b.add_prism(_oct_pts(3.65), 0.0, 0.18, mat="mc3_armor_dark", bucket="chunky")
    b.add_ring(0.0, 0.0, 3.67, 3.63, 0.14, 0.175, mat="mc3_holo_cyan", bucket="raw", segs=8, phase_deg=22.5)
    b.add_prism(_oct_pts(3.15), 0.18, 0.36, mat="mc3_int_floor", bucket="plate")
    b.add_tapered_prism(_oct_pts(2.45), _oct_pts(2.75), 0.36, 1.02, mat="mc3_armor_dark", bucket="chunky")
    # Outer beveled rim ring surrounding the recessed optical projection well (r_inner=1.78, r_outer=2.78)
    b.add_ring(0.0, 0.0, 2.78, 1.78, 0.94, 1.12, mat="mc3_armor_slate", bucket="plate", segs=8, phase_deg=22.5)
    b.add_ring(0.0, 0.0, 1.82, 1.77, 1.08, 1.13, mat="mc3_holo_cyan", bucket="raw", segs=16)

    # Recessed dark optical emitter pit (Z = 0.56..0.98) — dark anodized emitter collar over 16 precision emitter lenses (ZERO translucent mc3_glass_dark!)
    b.add_prism(_oct_pts(1.80), 0.52, 0.62, mat="mc3_mech_recess", bucket="plate")
    b.add_ring(0.0, 0.0, 1.76, 1.48, 0.90, 0.96, mat="mc3_mech_recess", bucket="frame", segs=16)
    # Central multi-ring optical projector turret inside the pit
    b.add_cyl((0.0, 0.0, 0.62), (0.0, 0.0, 0.92), 0.48, 0.36, mat="mc3_armor_slate", bucket="frame", segs=16)
    b.add_ring(0.0, 0.0, 0.34, 0.22, 0.90, 0.94, mat="mc3_emissive_cyan", bucket="raw", segs=16)
    for k in range(16):
        a = 2.0 * math.pi * k / 16
        lx, ly = 1.25 * math.cos(a), 1.25 * math.sin(a)
        b.add_cyl((lx, ly, 0.62), (lx, ly, 0.88), 0.12, 0.08, mat="mc3_armor_slate", bucket="fine", segs=10)
        b.add_cyl((lx, ly, 0.87), (lx, ly, 0.91), 0.06, 0.06, mat="mc3_emissive_cyan" if k % 2 == 0 else "mc3_emissive_amber", bucket="raw", segs=10)

    # 8 angled perimeter operator sub-consoles with crisp patterned UI screens & tactile switch banks!
    for k in range(8):
        a = math.radians(k * 45.0)
        ca, sa = math.cos(a), math.sin(a)
        px, py = ca * 2.28, sa * 2.28
        b.add_box((px, py, 1.16), (1.12, 0.44, 0.14), mat="mc3_armor_dark", bucket="frame", rot=(0.36, 0.0, a + math.pi * 0.5))
        b.add_screen_quad((ca * 2.30, sa * 2.30, 1.24), 0.92, 0.34, mat="mc3_screen_tactical" if k % 2 == 0 else "mc3_screen_ops", facing="-Y", tilt_x=0.36, yaw_z=a + math.pi * 0.5)
        # Side cooling louver under each console flank
        b.add_hvac_louver_unit((ca * 2.52, sa * 2.52, 0.68), 0.95, 0.42, depth=0.14, facing="-Y" if k == 6 else ("+Y" if k == 2 else ("+X" if k == 0 else "-X")), n_vanes=3) if k in (0, 2, 4, 6) else None

    # INTRICATE WIREFRAME 3D HOLOGRAPHIC PROJECTION (Z = 1.15..2.65) — crisp glowing lines, ZERO white blob!
    # 1. Wireframe alpine canyon / citadel terrain contour grid (7x7 translucent glowing cyan wireframe!)
    grid_n = 7
    span_g = 2.10
    pts_grid = []
    for ix in range(grid_n):
        row = []
        for iy in range(grid_n):
            gx = -span_g * 0.5 + ix * (span_g / (grid_n - 1))
            gy = -span_g * 0.5 + iy * (span_g / (grid_n - 1))
            # Sculpted canyon gorge + central plateau elevation profile
            r2 = gx * gx + gy * gy
            gz = 1.28 + 0.32 * math.exp(-r2 * 1.4) + 0.24 * max(0.0, abs(gx) - 0.55) + 0.12 * math.sin(gx * 3.1) * math.cos(gy * 2.7)
            row.append((gx, gy, gz))
        pts_grid.append(row)
    for ix in range(grid_n):
        for iy in range(grid_n):
            if ix < grid_n - 1:
                b.add_cyl(pts_grid[ix][iy], pts_grid[ix + 1][iy], 0.011, 0.011, mat="mc3_holo_cyan", bucket="raw", segs=6)
            if iy < grid_n - 1:
                b.add_cyl(pts_grid[ix][iy], pts_grid[ix][iy + 1], 0.011, 0.011, mat="mc3_holo_cyan", bucket="raw", segs=6)

    # 2. Concentric razor-thin holographic orbital range rings & vertical elevation tick stalks
    for rad, rz, hmat in ((1.55, 1.52, "mc3_holo_cyan"), (1.22, 1.88, "mc3_holo_amber"), (0.86, 2.24, "mc3_holo_red"), (0.48, 2.48, "mc3_holo_cyan")):
        b.add_ring(0.0, 0.0, rad + 0.018, rad - 0.018, rz - 0.014, rz + 0.014, mat=hmat, bucket="raw", segs=36)
    # 3. Delicate holographic orbital threat arcs & miniature tactical fleet markers
    for k in range(6):
        a = math.radians(k * 60.0 + 18.0)
        ca, sa = math.cos(a), math.sin(a)
        r_m = 0.65 + (k % 3) * 0.34
        mz = 1.65 + (k % 3) * 0.32
        hmat = "mc3_holo_red" if k in (1, 4) else ("mc3_holo_amber" if k == 2 else "mc3_holo_cyan")
        # Vertical telemetry stalk down to terrain grid
        b.add_cyl((ca * r_m, sa * r_m, 1.15), (ca * r_m, sa * r_m, mz), 0.009, 0.009, mat=hmat, bucket="raw", segs=6)
        # Sleek arrowhead tactical ship marker icon
        b.add_prism([(ca * r_m, sa * r_m + 0.14), (ca * r_m + 0.09, sa * r_m - 0.09), (ca * r_m - 0.09, sa * r_m - 0.09)], mz - 0.02, mz + 0.025, mat=hmat, bucket="raw")
        # Curved orbital intercept arc
        arc_pts = []
        for s in range(9):
            f = s / 8.0
            aa = a + f * 0.85
            ar = r_m * (1.0 - f * 0.45)
            az = mz + math.sin(f * math.pi) * 0.42
            arc_pts.append((ar * math.cos(aa), ar * math.sin(aa), az))
        b.add_tube_path(arc_pts, 0.010, mat=hmat, bucket="raw", segs=6)

    # Wave 6J Tier-3: Central precision optical holo-projector lens, cardinal tactical toggle banks & base junction box
    tb = _mc3_t3(b)
    t3.add_holo_projector_emitter_lens(tb, center=(0.0, 0.0, 0.92), radius=0.42, height=0.16, palette=MC3_TIER3_PALETTE)
    for k in range(4):
        a = math.radians(45.0 + k * 90.0)
        t3.add_industrial_toggle_breaker_panel(tb, center=(2.32 * math.cos(a), 2.32 * math.sin(a), 1.15), width=0.34, height=0.20, cols=4, rows=1, rot=(0.28, 0.0, a + math.pi * 0.5), palette=MC3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(0.0, -2.58, 0.66), width=0.62, height=0.40, depth=0.16, palette=MC3_TIER3_PALETTE)

    b.add_collider_box((0.0, 0.0, 0.6), (6.4, 6.4, 1.2))
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=True)


def build_int_tactical_console(biome: str = "vesper", *, builder: Any = None):
    """Dual-operator aerospace flight-control & tactical command desk + ergonomic sculpted command
    chair: sloped titanium chassis, triple angled ultra-wide monitors with crisp UI textures
    (ZERO blank white screens!), illuminated keyboard/throttle/HOTAS, rear louvers & woven composite
    seat cushions (`canvas_tarp`, metallic=0 — ZERO diamond-plate!)."""
    b = builder if builder is not None else _CitadelBuilder("mc3_int_tactical_console")
    # Tier A/B: Sculpted chamfered dual-pedestal titanium command desk (X = -1.75..1.75, Y = -0.55..0.55, Z = 0..0.88)
    for sx in (-1.0, 1.0):
        b.add_extrude_yz([(-0.48, 0.0), (0.48, 0.0), (0.52, 0.84), (-0.36, 0.84)], sx * 1.48 - 0.28, sx * 1.48 + 0.28, mat="mc3_armor_dark", bucket="chunky")
        b.add_hvac_louver_unit((sx * 1.78, 0.02, 0.44), 0.72, 0.56, depth=0.14, facing="+X" if sx > 0 else "-X", n_vanes=5)
    # Main cantilevered desk surface & angled keyboard wrist bolster
    b.add_box((0.0, 0.04, 0.84), (3.45, 0.96, 0.11), mat="mc3_armor_slate", bucket="plate")
    b.add_box((0.0, -0.42, 0.86), (3.15, 0.16, 0.08), mat="mc3_composite_seat", bucket="plate")
    # Rear equipment cabinet with recessed cooling louvers & floor cable conduit bundle
    b.add_box((0.0, 0.34, 0.42), (2.45, 0.38, 0.78), mat="mc3_armor_dark", bucket="plate")
    b.add_hvac_louver_unit((0.0, 0.54, 0.42), 2.1, 0.56, depth=0.12, facing="+Y", n_vanes=5)
    b.add_pipe_bundle([(-0.8, 0.58, 0.12), (-0.8, 0.58, 0.72), (0.8, 0.58, 0.72), (0.8, 0.58, 0.12)], n_pipes=3, pipe_r=0.032, spacing=0.08, offset_dir=(1.0, 0.0, 0.0), n_clamps=4)
    # Under-desk subtle cyan ambient strip
    b.add_box((0.0, -0.32, 0.76), (2.6, 0.04, 0.04), mat="mc3_emissive_cyan", bucket="raw")

    # Illuminated tactile keyboard, twin flight throttle levers & status indicator strips
    b.add_box((0.0, -0.14, 0.92), (0.96, 0.30, 0.04), mat="mc3_mech_recess", bucket="fine", rot=(0.12, 0.0, 0.0))
    for kx in range(-6, 7):
        b.add_box((kx * 0.068, -0.14, 0.945), (0.046, 0.22, 0.018), mat="mc3_armor_slate", bucket="fine", rot=(0.12, 0.0, 0.0))
    # Left throttle quadrant & right tactical joystick
    b.add_box((-0.78, -0.14, 0.93), (0.28, 0.32, 0.08), mat="mc3_armor_dark", bucket="fine")
    b.add_cyl((-0.78, -0.12, 0.96), (-0.78, -0.18, 1.12), 0.025, 0.025, mat="mc3_chrome_piston", bucket="fine", segs=8)
    b.add_box((-0.78, -0.18, 1.14), (0.18, 0.08, 0.07), mat="mc3_composite_seat", bucket="fine")
    b.add_box((+0.78, -0.14, 0.93), (0.26, 0.26, 0.08), mat="mc3_armor_dark", bucket="fine")
    b.add_cyl((+0.78, -0.14, 0.96), (+0.80, -0.16, 1.16), 0.024, 0.032, mat="mc3_composite_seat", bucket="fine", segs=10)

    # TRIPLE ANGLED ULTRA-WIDE ARMORED MONITORS on articulated steel arms (crisp UI textures!)
    monitor_specs = (
        (-1.12, 0.14, 1.38, 1.06, 0.62,  0.32, "mc3_screen_ops"),
        (0.0,   0.26, 1.42, 1.32, 0.70,  0.0,  "mc3_screen_tactical"),
        (+1.12, 0.14, 1.38, 1.06, 0.62, -0.32, "mc3_screen_ops"),
    )
    for mx, my, mz, mw, mh, yaw, smat in monitor_specs:
        # Articulated monitor support strut
        b.add_cyl((mx * 0.72, my + 0.12, 0.88), (mx, my + 0.06, mz), 0.048, 0.040, mat="mc3_steel_truss", bucket="fine", segs=10)
        # Bevelled armored monitor bezel chassis
        b.add_box((mx, my, mz), (mw + 0.10, 0.08, mh + 0.10), mat="mc3_armor_dark", bucket="frame", rot=(-0.10, 0.0, yaw))
        # Crisp [0..1] UV tactical UI display quad slightly proud of front bezel
        rm = Euler((-0.10, 0.0, yaw), "XYZ").to_matrix()
        sc_pos = Vector((mx, my, mz)) + (rm @ Vector((0.0, -0.046, 0.0)))
        b.add_screen_quad(tuple(sc_pos), mw, mh, mat=smat, facing="-Y", tilt_x=-0.10, yaw_z=yaw)
        # Top status LED bar on bezel
        led_pos = Vector((mx, my, mz)) + (rm @ Vector((0.0, -0.04, mh * 0.5 + 0.025)))
        b.add_box(tuple(led_pos), (mw * 0.45, 0.03, 0.025), mat="mc3_emissive_amber" if yaw != 0.0 else "mc3_emissive_cyan", bucket="raw", rot=(-0.10, 0.0, yaw))

    # ERGONOMIC SCULPTED COMMAND CHAIR at Y = -1.05 (matte `mc3_composite_seat` — ZERO diamond-plate!)
    cy = -1.08
    # 5-star brushed aluminum caster base + pneumatic gas column
    b.add_cyl((0.0, cy, 0.12), (0.0, cy, 0.46), 0.055, 0.048, mat="mc3_chrome_piston", bucket="sculpt", segs=14)
    for k in range(5):
        a = 2.0 * math.pi * k / 5.0
        lx, ly = 0.34 * math.cos(a), cy + 0.34 * math.sin(a)
        b.add_beam((0.0, cy, 0.15), (lx, ly, 0.08), 0.055, 0.045, mat="mc3_armor_slate", bucket="fine")
        b.add_cyl((lx, ly - 0.03, 0.04), (lx, ly + 0.03, 0.04), 0.038, 0.038, mat="mc3_cable_black", bucket="sculpt", segs=10)
    # Sculpted contoured seat pan, ergonomic backrest, side bolsters & headrest (ALL `mc3_composite_seat`)
    b.add_box((0.0, cy, 0.47), (0.58, 0.54, 0.06), mat="mc3_armor_dark", bucket="frame")
    b.add_box((0.0, cy + 0.01, 0.52), (0.56, 0.52, 0.085), mat="mc3_composite_seat", bucket="plate")
    b.add_box((0.0, cy - 0.28, 0.86), (0.54, 0.075, 0.68), mat="mc3_armor_dark", bucket="frame", rot=(-0.16, 0.0, 0.0))
    b.add_box((0.0, cy - 0.23, 0.86), (0.48, 0.085, 0.60), mat="mc3_composite_seat", bucket="plate", rot=(-0.16, 0.0, 0.0))
    b.add_box((0.0, cy - 0.30, 1.26), (0.32, 0.095, 0.20), mat="mc3_composite_seat", bucket="plate", rot=(-0.12, 0.0, 0.0))
    # Contoured padded armrests
    for sx in (-1.0, 1.0):
        b.add_beam((sx * 0.30, cy - 0.04, 0.48), (sx * 0.32, cy - 0.04, 0.70), 0.045, 0.055, mat="mc3_armor_slate", bucket="fine")
        b.add_box((sx * 0.32, cy + 0.02, 0.72), (0.09, 0.36, 0.048), mat="mc3_composite_seat", bucket="plate")

    # Wave 6J Tier-3: Console toggle switch banks, tactical keypad & rear braided data harness
    tb = _mc3_t3(b)
    t3.add_industrial_toggle_breaker_panel(tb, center=(-1.28, -0.14, 0.92), width=0.34, height=0.20, cols=5, rows=1, rot=(0.14, 0.0, 0.0), palette=MC3_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(tb, center=(+1.28, -0.14, 0.92), width=0.34, height=0.20, cols=5, rows=1, rot=(0.14, 0.0, 0.0), palette=MC3_TIER3_PALETTE)
    t3.add_keypad_access_terminal(tb, center=(-1.42, -0.44, 0.56), width=0.14, height=0.22, depth=0.044, palette=MC3_TIER3_PALETTE)
    t3.add_braided_hose_loom(
        tb,
        p0=(-1.12, 0.42, 0.16),
        p1=(-0.42, 0.48, 0.52),
        p2=(0.42, 0.48, 0.52),
        p3=(1.12, 0.42, 0.16),
        radius=0.016,
        strands=2,
        palette=MC3_TIER3_PALETTE,
    )

    b.add_collider_box((0.0, -0.25, 0.85), (3.5, 2.2, 1.7))
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=True)


def build_int_armory_corridor_4m(biome: str = "vesper", *, builder: Any = None):
    """4m-wide x 4.2m-tall watertight (0.60m thick) military armory & briefing bulkhead wall:
    chamfered structural rib framing, recessed illuminated tactical gear & helmet vault behind
    armored security grill bars, carbine rack silhouettes, recessed status terminal & clamped conduit chase!"""
    b = builder if builder is not None else _CitadelBuilder("mc3_int_armory_corridor_4m")
    # Solid watertight rear wall (X = -2..2, Y = 0.0..0.60, Z = 0..4.2)
    b.add_box((0.0, 0.32, 2.1), (4.0, 0.64, 4.2), mat="mc3_int_wall", bucket="chunky")
    # Heavy outer vertical seam-covering structural pilasters + top/bottom soffit headers
    for sx in (-1.0, 1.0):
        b.add_box((sx * 1.84, -0.14, 2.1), (0.36, 0.56, 4.2), mat="mc3_armor_dark", bucket="chunky")
        b.add_box((sx * 1.66, -0.34, 2.1), (0.07, 0.07, 3.4), mat="mc3_emissive_cyan", bucket="raw")
    b.add_box((0.0, -0.14, 0.24), (4.0, 0.54, 0.48), mat="mc3_armor_slate", bucket="frame")
    b.add_box((0.0, -0.14, 3.92), (4.0, 0.56, 0.56), mat="mc3_armor_slate", bucket="frame")

    # Left Recessed Illuminated Tactical Armory Locker Vault (X = -1.55..+0.42, Z = 0.55..3.55)
    b.add_box((-0.56, -0.02, 2.05), (2.05, 0.42, 3.05), mat="mc3_mech_recess", bucket="plate")
    b.add_box((-0.56, -0.14, 3.48), (1.88, 0.14, 0.08), mat="mc3_emissive_warm", bucket="raw")
    # 3 steel shelves + tactical ballistic helmets & armor plate carriers + 4 carbine silhouettes
    for sz in (1.25, 2.55):
        b.add_box((-0.56, -0.08, sz), (1.92, 0.34, 0.06), mat="mc3_armor_slate", bucket="frame")
    for hx in (-1.15, -0.56, 0.02):
        # Sculpted tactical flight helmet dome + illuminated cyan HUD visor (ZERO translucent mc3_glass_dark!)
        b.add_sphere((hx, -0.08, 2.86), 0.18, mat="mc3_armor_slate", bucket="sculpt", u_segs=16, v_segs=10)
        b.add_box((hx, -0.22, 2.84), (0.24, 0.08, 0.12), mat="mc3_emissive_cyan", bucket="raw")
        # Lower tactical gear crates
        b.add_box((hx, -0.08, 0.88), (0.48, 0.30, 0.44), mat="mc3_hull_plated", bucket="plate")
    # 4 vertical sci-fi pulse carbine silhouettes mounted on the center rack
    for rx in (-1.22, -0.78, -0.34, 0.10):
        b.add_box((rx, -0.06, 1.92), (0.09, 0.12, 0.96), mat="mc3_armor_dark", bucket="fine")
        b.add_cyl((rx, -0.08, 2.15), (rx, -0.08, 2.48), 0.025, 0.025, mat="mc3_chrome_piston", bucket="fine", segs=8)
        b.add_box((rx, -0.12, 1.82), (0.06, 0.14, 0.22), mat="mc3_hazard_amber", bucket="fine")
    # Open armored chrome security grill bars & heavy locking crossbar (ZERO translucent mc3_glass!)
    for gx in (-1.42, -1.08, -0.74, -0.40, -0.06, 0.28):
        b.add_cyl((gx, -0.28, 0.60), (gx, -0.28, 3.48), 0.014, 0.014, mat="mc3_chrome_piston", bucket="fine", segs=8)
    for gz in (1.28, 2.56):
        b.add_box((-0.56, -0.28, gz), (1.94, 0.04, 0.06), mat="mc3_armor_dark", bucket="frame")

    # Right Side: Recessed Wall Tactical Status Terminal (`citadel_v3_ui.png`) + HVAC Louver + Vertical Pipe Chase!
    b.add_box((1.08, -0.14, 2.25), (0.98, 0.18, 0.72), mat="mc3_armor_dark", bucket="frame")
    b.add_screen_quad((1.08, -0.24, 2.25), 0.84, 0.56, mat="mc3_screen_tactical", facing="-Y")
    b.add_hvac_louver_unit((1.08, -0.08, 1.15), 0.94, 0.86, depth=0.22, facing="-Y", n_vanes=5)
    b.add_pipe_bundle([(1.08, -0.22, 2.75), (1.08, -0.22, 3.65)], n_pipes=3, pipe_r=0.045, spacing=0.12, offset_dir=(1.0, 0.0, 0.0), n_clamps=3)

    # Wave 6J Tier-3: Armory locker keypad lock, toggle bank, overhead junction & security beacon
    tb = _mc3_t3(b)
    t3.add_keypad_access_terminal(tb, center=(0.48, -0.24, 1.56), width=0.16, height=0.24, depth=0.048, palette=MC3_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(tb, center=(1.08, -0.22, 1.76), width=0.34, height=0.20, cols=4, rows=1, palette=MC3_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(tb, center=(1.08, -0.20, 3.28), width=0.48, height=0.38, depth=0.14, palette=MC3_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(tb, center=(-0.56, -0.32, 3.68), radius=0.06, height=0.14, emitter_mat="emi_amber", palette=MC3_TIER3_PALETTE)

    b.add_collider_box((0.0, 0.30, 2.1), (4.0, 0.64, 4.2))
    if builder is not None:
        return b
    return b.finalize(biome=biome, interior=True)


# ==============================================================================================
# 7. Canonical Component Registry (26 Ultra-Detailed Nanite Parts) & GLB Exporter
# ==============================================================================================
MC3_MIL_COMPONENTS: dict[str, dict[str, Any]] = {
    # Category 1: Megastructure Decks, Viaducts, Hangars & Towers (12 parts)
    "mc3_viaduct_pier_60m":        {"builder": build_viaduct_pier_60m,        "cat": "1_megastructure", "interior": False},
    "mc3_cantilever_deck_16m":     {"builder": build_cantilever_deck_16m,     "cat": "1_megastructure", "interior": False},
    "mc3_cantilever_nose_16m":     {"builder": build_cantilever_nose_16m,     "cat": "1_megastructure", "interior": False},
    "mc3_capital_pad_24m":         {"builder": build_capital_pad_24m,         "cat": "1_megastructure", "interior": False},
    "mc3_hangar_trench_arch_24m":  {"builder": build_hangar_trench_arch_24m,  "cat": "1_megastructure", "interior": False},
    "mc3_hangar_roof_truss_24m":   {"builder": build_hangar_roof_truss_24m,   "cat": "1_megastructure", "interior": False},
    "mc3_control_monolith_48m":    {"builder": build_control_monolith_48m,    "cat": "1_megastructure", "interior": False},
    "mc3_garrison_block_16m":      {"builder": build_garrison_block_16m,      "cat": "1_megastructure", "interior": False},
    "mc3_angled_hangar_bay_24m":   {"builder": build_angled_hangar_bay_24m,   "cat": "1_megastructure", "interior": False},
    "mc3_armored_skybridge_16m":   {"builder": build_armored_skybridge_16m,   "cat": "1_megastructure", "interior": False},
    "mc3_laser_approach_emitter":  {"builder": build_laser_approach_emitter,  "cat": "1_megastructure", "interior": False},
    "mc3_skybeam_emitter_tower":   {"builder": build_skybeam_emitter_tower,   "cat": "1_megastructure", "interior": False},
    # Category 2: Orbital Defense Weapons, Cryo-Fuel & Heavy Deck Engineering (4 parts)
    "mc3_orbital_railgun_turret":  {"builder": build_orbital_railgun_turret,  "cat": "2_weapons_eng",   "interior": False},
    "mc3_fuel_coolant_farm_16m":   {"builder": build_fuel_coolant_farm_16m,   "cat": "2_weapons_eng",   "interior": False},
    "mc3_blast_deflector_16m":     {"builder": build_blast_deflector_16m,     "cat": "2_weapons_eng",   "interior": False},
    "mc3_deck_gantry_flood_mast":  {"builder": build_deck_gantry_flood_mast,  "cat": "2_weapons_eng",   "interior": False},
    # Category 3: Soaring Navigable 14.4m Hangar & Two-Tier War Room Interiors (10 parts)
    "mc3_int_hangar_vault_rib_16m":{"builder": build_int_hangar_vault_rib_16m,"cat": "3_interiors",     "interior": True},
    "mc3_int_hangar_wall_8m":      {"builder": build_int_hangar_wall_8m,      "cat": "3_interiors",     "interior": True},
    "mc3_int_blast_gate_16m":      {"builder": build_int_blast_gate_16m,      "cat": "3_interiors",     "interior": True},
    "mc3_int_catwalk_stair_8m":    {"builder": build_int_catwalk_stair_8m,    "cat": "3_interiors",     "interior": True},
    "mc3_int_deck_floor_8m":       {"builder": build_int_deck_floor_8m,       "cat": "3_interiors",     "interior": True},
    "mc3_int_cove_ceiling_8m":     {"builder": build_int_cove_ceiling_8m,     "cat": "3_interiors",     "interior": True},
    "mc3_int_warroom_viewport_8m": {"builder": build_int_warroom_viewport_8m, "cat": "3_interiors",     "interior": True},
    "mc3_int_fleet_holo_table":    {"builder": build_int_fleet_holo_table,    "cat": "3_interiors",     "interior": True},
    "mc3_int_tactical_console":    {"builder": build_int_tactical_console,    "cat": "3_interiors",     "interior": True},
    "mc3_int_armory_corridor_4m":  {"builder": build_int_armory_corridor_4m,  "cat": "3_interiors",     "interior": True},
}


def build_component(name: str, biome: str = "vesper"):
    spec = MC3_MIL_COMPONENTS[name]
    return spec["builder"](biome=biome)


def export_all_components(out_dir: str = MC3_MIL_OUT_DIR, biome: str = "vesper") -> dict[str, Any]:
    """Builds and exports all 26 ultra-detailed visual + collision GLBs & JSON manifest."""
    os.makedirs(out_dir, exist_ok=True)
    ensure_military_v3_ui_textures()
    t0 = time.time()
    records: list[dict[str, Any]] = []
    total_tris = 0
    total_verts = 0

    for idx, (name, spec) in enumerate(MC3_MIL_COMPONENTS.items(), start=1):
        clear_scene()
        t_part = time.time()
        main_obj, col_obj, meta = spec["builder"](biome=biome)
        vis_path = os.path.join(out_dir, f"{name}.glb")
        export_glb(main_obj, vis_path)
        col_path = None
        if col_obj is not None:
            col_path = os.path.join(out_dir, f"{name}_c.glb")
            export_glb(col_obj, col_path)
        meta["category"] = spec["cat"]
        meta["interior"] = spec["interior"]
        meta["mesh_file"] = f"{name}.glb"
        meta["collision_file"] = f"{name}_c.glb" if col_path else None
        records.append(meta)
        total_tris += meta["tris"]
        total_verts += meta["verts"]
        print(
            f"[military_v3] ({idx:02d}/{len(MC3_MIL_COMPONENTS)}) {name:30s} "
            f"| tris={meta['tris']:6,d} | size={meta['size']} | {time.time() - t_part:.2f}s",
            flush=True,
        )

    manifest = {
        "kit": "military_v3",
        "biome_default": biome,
        "component_count": len(records),
        "total_unique_tris": total_tris,
        "total_unique_verts": total_verts,
        "elapsed_s": round(time.time() - t0, 2),
        "components": records,
    }
    mpath = os.path.join(out_dir, "military_v3_components.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(
        f"[military_v3] Exported {len(records)} parts | TOTAL UNIQUE TRIS = {total_tris:,d} "
        f"| elapsed={manifest['elapsed_s']:.1f}s -> {mpath}",
        flush=True,
    )
    return manifest


if __name__ == "__main__":
    export_all_components()
